'use strict'
const $=id=>document.getElementById(id), key='retrytoll.projects.1', uid=()=>crypto.randomUUID()
const unit=1000000, now=()=>new Date().toISOString()
const usd=n=>(n/unit).toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:6})
function money(raw,positive=false){
  if(!/^\d{1,7}(\.\d{1,6})?$/.test(raw))throw Error('Use a dollar amount up to 9,999,999 with at most six decimal places.')
  const [whole,frac='']=raw.split('.'), n=Number(whole)*unit+Number(frac.padEnd(6,'0'))
  if(positive&&!n)throw Error('Enter an amount greater than zero.')
  return n
}
const sum=(items,fn)=>items.reduce((a,x)=>a+fn(x),0)
const spent=t=>sum(t.log,e=>e.cost),held=t=>t.pending?.issued?t.pending.amount:0
function example(){
  const tasks=['Authentication','Payment integration','Deployment repair','Database optimisation'].map((name,i)=>({
    name,id:uid(),limit:[8,12,25,5][i]*unit,done:i!==2,
    log:[[6],[9],[3,4,3,4],[3]][i].map((n,j)=>({cost:n*unit,source:'Example',outcome:i!==2?'Passed':['Build failed','Missing config','Timeout','Timeout'][j]}))
  }))
  tasks[2].pending={amount:4500000,id:uid(),model:'Example model'}
  return {name:'E-commerce website',sample:true,id:uid(),value:500*unit,other:200*unit,budget:50*unit,tasks}
}
let raw=null,projects,p,t,temporary=false
try{raw=localStorage.getItem(key);projects=raw?JSON.parse(raw):[example()];if(!projects?.[0]?.tasks)throw Error()}
catch{projects=[example()];temporary=true}
const showVerification=location.hash==='#verify'
p=showVerification||location.hash==='#sample'?projects[0]:projects.find(x=>x.id===location.hash.slice(1))||projects.at(-1);t=showVerification&&p.tasks[1]||p.tasks.find(x=>x.pending)||p.tasks[0]
function stats(){
  const paid=sum(p.tasks,spent),reserved=sum(p.tasks,held)
  return {paid,reserved,left:p.budget-paid-reserved,profit:p.value-p.other-paid}
}
function node(parent,tag,label,cls=''){
  const el=document.createElement(tag);el.textContent=label;el.className=cls;parent.append(el);return el
}
function button(label,fn,primary=false){
  const b=node($('actions'),'button',label,primary?'primary':'');b.onclick=fn;return b
}
function save(name,data){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
  a.download=name+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
function notice(msg){$('note').textContent=temporary?'Storage unavailable. Changes are temporary. '+msg:msg}
async function commit(fn,message=''){
  const current=p,taskRef=t,version=raw,wasEmpty=!t
  const apply=()=>{
    if(current!==p||taskRef!==t||version!==raw)throw Error('Selection changed. Review again.')
    if(!temporary&&localStorage.getItem(key)!==raw)throw Error('Another tab changed your projects. Reload before editing.')
    const prev=JSON.stringify(projects),pid=p.id,tid=t?.id
    try{
      fn()
      const next=JSON.stringify(projects)
      if(!temporary)localStorage.setItem(key,next)
      raw=next
    }catch(e){
      projects=JSON.parse(prev);p=projects.find(x=>x.id===pid);t=p.tasks.find(x=>x.id===tid)
      throw e
    }
  }
  try{
    if(navigator.locks)await navigator.locks.request(key,apply);else apply()
    $('modal').close();notice(message);render();if(wasEmpty&&t&&innerWidth<=800)$('decision').scrollIntoView();return true
  }catch(e){if($('modal').open)$('error').textContent=e.message;else notice(e.message);return false}
}
function form(title,fields,submit,fn){
  $('formTitle').textContent=title;$('fields').replaceChildren();$('error').textContent='';$('submit').textContent=submit
  for(const [id,label,value='',type='text'] of fields){
    const holder=node($('fields'),'label',label),el=node(holder,'input','')
    el.name=id;el.value=value;el.required=true;el.maxLength=80
    if(type==='usd')el.inputMode='decimal'
  }
  $('form').onsubmit=async e=>{
    e.preventDefault();if($('submit').disabled)return
    const data=Object.fromEntries(new FormData(e.target))
    for(const k of Object.keys(data))if(!(data[k]=data[k].trim())){$('error').textContent='Complete each field.';return}
    try{$('submit').disabled=true;await fn(data)}catch(err){$('error').textContent=err.message}finally{$('submit').disabled=false}
  }
  $('modal').showModal()
}
$('cancel').onclick=()=>$('modal').close()
function project(edit){
  const v=edit?p:{}
  form(edit?'Edit project':'Create a client project',[
    ['name','Project name',v.name],['value','Fixed contract fee ($)',edit?v.value/unit:'','usd'],
    ['other','Other expected costs, including labour ($)',edit?v.other/unit:'0','usd'],
    ['budget','Total AI budget ($)',edit?v.budget/unit:'','usd']
  ],edit?'Save changes':'Create project',d=>commit(()=>{
    const values={name:d.name,value:money(d.value,true),other:money(d.other),budget:money(d.budget,true)}
    if(edit){
      if(values.budget<sum(p.tasks,x=>x.limit))throw Error('Reduce task allocations before lowering the project budget.')
      Object.assign(p,values)
    }else{p={...values,id:uid(),tasks:[],sample:false};projects.push(p);t=null}
  }))
}
$('new').onclick=()=>project(false);$('edit').onclick=()=>project(true)
$('choice').onchange=e=>{p=projects.find(x=>x.id===e.target.value);t=p.tasks.find(x=>x.pending)||p.tasks[0];notice('');render()}
$('export').onclick=()=>save('retrytoll-project',{unit:'micro-USD',exported:now(),project:p,summary:stats()})
function task(edit){
  const room=p.budget-sum(p.tasks,x=>x.limit)+(edit?t.limit:0)
  form(edit?'Edit task':'Add a task',[['name','Task name',edit?t.name:''],['limit','Task budget ($) · '+usd(room)+' unallocated',edit?t.limit/unit:'','usd']], 'Save task',d=>commit(()=>{
    const limit=money(d.limit,true)
    if(limit>room)throw Error('The total allocation would exceed your project budget.')
    if(edit&&limit<spent(t)+held(t))throw Error('This task already has more committed.')
    if(edit)Object.assign(t,{name:d.name,limit})
    else{t={id:uid(),name:d.name,limit,done:false,log:[]};p.tasks.push(t)}
  }))
}
$('add').onclick=()=>task(false)
function plan(){
  form('Review the next call',[['model','Model ID, e.g. openai/gpt-4o-mini',t.pending?.model],['amount','Estimated cost ($)',t.pending?t.pending.amount/unit:'','usd']], 'Check budget',d=>commit(()=>{
    t.pending={model:d.model,id:uid(),amount:money(d.amount,true)}
  }))
}
function record(pending=false){
  form(pending?'Reconcile this call':'Log a previous charge',[['cost','Actual charge ($)','','usd'],['outcome','Result or short error, without client data']], 'Record charge',d=>commit(()=>{
    t.log.push({cost:money(d.cost),outcome:d.outcome,at:now(),source:'Manual',...(pending?{operation:t.pending.id,model:t.pending.model}:{})})
    if(pending)t.pending=null
  }))
}
function allowed(){return t.pending.amount<=Math.min(stats().left,t.limit-spent(t))}
function download(){
  save('allowance',{format:'retrytoll-call-1',project:p.id,task:t.id,operation:t.pending.id,model:t.pending.model,estimate:t.pending.amount})
}
async function issue(){
  const target=t
  if(!allowed()||t.pending.issued)return
  if(!/^[\w.-]+\/[\w.:-]+$/.test(t.pending.model)){notice('Enter an OpenRouter model ID in provider/model format.');return}
  if(await commit(()=>{t.pending.issued=now()},'Estimate reserved. Run the adapter locally and import the receipt.') && t===target)download()
}
$('file').onchange=async e=>{
  const f=e.target.files[0];e.target.value=''
  if(!f)return
  const id=t?.pending?.id
  try{
    if(f.size>8192)throw Error()
    const r=JSON.parse(await f.text()),q=t?.pending
    if(!q?.issued||q.id!==id||r.format!=='retrytoll-receipt-1'||r.operation!==id||r.project!==p.id||
       r.task!==t.id||r.model!==q.model||r.estimate!==q.amount||!Number.isSafeInteger(r.cost)||r.cost<0||
       r.cost>9999999999999||typeof r.generation!=='string'||!r.generation.length||r.generation.length>160||
       projects.some(x=>x.tasks.some(y=>y.log.some(z=>z.generation===r.generation))))throw Error()
    await commit(()=>{
      t.log.push({operation:id,at:now(),cost:r.cost,model:r.model,generation:r.generation,source:'OpenRouter file · unverified',outcome:'Response received'})
      t.pending=null
    },r.cost>q.amount?'Charge exceeded the estimate. The actual cost has been recorded.':'Receipt imported. Check the result before completing the task.')
  }catch{notice('Receipt invalid, previously used or unrelated to this allowance. No charge recorded.')}
}
function render(){
  if(!temporary && raw && location.hash!=='#'+p.id){try{history.replaceState(null,'','#'+p.id)}catch{ /* sandboxed embed */ }}
  document.querySelector('.grid').classList.toggle('has-task',!!t)
  const {left,profit,paid,reserved}=stats()
  $('choice').replaceChildren(...projects.map(x=>new Option((x.sample?'Sample · ':'')+x.name,x.id,false,x===p)))
  $('heading').textContent=p.name
  $('summary').textContent=(p.sample?'Sample for a freelance developer · ':'')+usd(p.value)+' contract · '+usd(p.other)+' other costs · '+usd(p.budget)+' AI budget'
  const totals=$('totals');totals.replaceChildren()
  for(const [label,value] of [['Spent on AI',paid],['Reserved',reserved],['AI budget left',left],['Estimated profit¹',profit]]){
    const cell=node(totals,'div','');node(cell,'small',label);const amount=node(cell,'strong',usd(value))
    if(value<0)amount.style.color='#ffb599'
  }
  const meter=node(totals,'div','','meter'),bar=node(meter,'div','','bar')
  for(const n of [paid,reserved])node(bar,'i','').style.width=Math.min(100,n/p.budget*100)+'%'
  const row=node(meter,'div','','row')
  node(row,'small',left<0?'Over budget by '+usd(-left):usd(left)+' available after reservations')
  node(row,'small','¹ '+(100*profit/p.value).toFixed(1)+'% margin so far · '+usd(profit-reserved)+' if reservations are spent')
  const unused=p.budget-sum(p.tasks,x=>x.limit)
  $('allocation').textContent=unused?usd(unused)+' available to allocate. Select a task to review its costs.':'Fully allocated. Edit a task limit to free up budget.'
  $('add').disabled=unused<=0
  const list=$('tasks');list.replaceChildren()
  if(!p.tasks.length)node(list,'p','Start with a deliverable such as “Repair checkout”.')
  for(const x of p.tasks){
    const b=node(list,'button','','task');b.setAttribute('aria-pressed',String(x===t))
    node(b,'span',x.name);node(b,'span',usd(spent(x)))
    node(b,'small',held(x)?'Reserved':x.pending?'Review requested':x.done?'Complete':x.stopped?'Stopped':'Active')
    node(b,'small',usd(x.limit)+' limit')
    b.onclick=()=>{t=x;notice('');render();$('decision').focus({preventScroll:true});if(innerWidth<=800)$('decision').scrollIntoView()}
  }
  const detail=$('detail'),ledger=$('ledger')
  for(const box of [detail,ledger,$('actions')])box.replaceChildren()
  $('stage').textContent=t?.pending?'Spending decision':'Task details'
  $('research').hidden=location.hostname!=='retrytoll.vercel.app'||!t||
    !(t.stopped||t.fiber?.payments?.length===3||t.fiber?.state==='stopped'||t.log.some(r=>r.at))
  renderFiber()
  $('taskName').textContent=t?.name||'No task selected'
  if(!t){node(detail,'p','Allocate part of the AI budget to a task. You can log existing charges or review a new call.');return}
  const q=t.pending,room=t.limit-spent(t)-held(t)
  node(detail,'p',usd(room)+' remaining on this task · '+t.log.length+' charges')
  if(room<0)node(detail,'p','Task over budget. Further calls are blocked.','warn')
  const recent=t.log.slice(-2)
  if(recent.length===2&&recent[0].outcome===recent[1].outcome&& !['Passed','Response received'].includes(recent[0].outcome))
    node(detail,'p','Last two attempts · '+usd(sum(recent,e=>e.cost))+' spent. Both returned “'+recent[0].outcome+'”. '+(p.sample&&recent[0].outcome==='Timeout'?'Check the deployment logs before paying for another fix.':'Check the result before trying again.'),'box warn')
  if(q){
    const box=node(detail,'div','','box')
    node(box,'h3',q.model+' · '+usd(q.amount))
    node(box,'p',q.issued?'Reserved. Import a receipt or reconcile the actual charge.':allowed()?
      'This call would use '+(q.amount/left*100).toFixed(1)+'% of the remaining AI budget. Projected profit after commitments: '+usd(profit-reserved-q.amount)+'.':
      'Blocked. This estimate exceeds the task or project allowance.')
    if(q.issued){
      button('Import receipt',()=>$('file').click(),true);button('Download again',download)
      button('Reconcile manually',()=>record(true))
      node(detail,'p','Reconcile only after confirming the provider charge. A zero entry releases the reservation. Discard any unused allowance file.','tiny')
    }else{
      if(p.sample)button('Simulate approval',()=>commit(()=>{
        t.log.push({cost:q.amount,source:'Example',outcome:'Simulated call',at:now()});t.pending=null
      }),true).disabled=!allowed()
      else{
        node(detail,'p','Approval downloads a local allowance. Only running the adapter can contact OpenRouter and incur charges.','tiny')
        button('Approve & download',issue,true).disabled=!allowed()||temporary
      }
      if(!p.sample)button('Log actual cost instead',()=>record(true))
      button('Stop here',()=>commit(()=>{t.stopped=true;t.pending=null}))
      button('Change estimate',plan)
    }
  }else if(t.done||t.stopped){
    node(detail,'p',t.done?'Task completed.':'Stopped. No additional spending recorded.')
    button('Reopen task',()=>commit(()=>{t.done=t.stopped=false}))
  }else{
    button('Plan next call',plan,true).disabled=Math.min(left,room)<=0
    button('Log charge',()=>record());button('Mark complete',()=>commit(()=>{t.done=true}))
  }
  button('Edit task',()=>task(true))
  if(p.sample)button('Reset sample',()=>commit(()=>{const i=projects.indexOf(p);projects[i]=p=example();t=p.tasks[2]}))
  if(t.log.length)node(ledger,'h3','Charge history').style.margin='20px 0 6px'
  for(const entry of [...t.log].reverse()){
    const a=node(ledger,'article','');node(a,'b',usd(entry.cost)+' · '+entry.outcome)
    node(a,'p',entry.source+(entry.model?' · '+entry.model:'')+(entry.at?' · '+new Date(entry.at).toLocaleString():''),'tiny')
  }
}
notice('');render()
if(showVerification)$('fiber').scrollIntoView()
