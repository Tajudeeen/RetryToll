(() => {
const el = id => document.getElementById(id)
const modes = ['down','up','nearest'], offsets = [0,99,50]
const examples = ['109,10,98\n105,10,95','101,50,50','101,50,49','109,10,98\n105,10,95']
let rows, cap, calls, phase
function reset() {
  rows = []; cap = Number(el('budget').value); calls = []; phase = 'Ready'
  if (!Number.isSafeInteger(cap) || cap < 1 || cap > 1000000) cap = 0
  el('commands').textContent = 'python -m pip install -r api/agent_requirements.txt\npython -m api.pilot --cases cases.json --cap '+(cap||300)+' --out run.json'
  el('validation').textContent = ''
  render()
}
function example() {
  const index = el('scenario').selectedIndex
  if(index<4) {
    el('cases').value = examples[index]
    el('budget').value = index===3 ? 199 : 300
  }
  reset()
}
function prepare() {
  reset()
  const tests = el('cases').value.trim().split(/\r?\n/)
  const seen = new Set()
  if(!cap || tests.length>200) {
    el('validation').textContent='Use a whole budget from 1 to 1,000,000 and at most 200 rows.'
    return false
  }
  for(const line of tests) {
    const parts=line.split(',').map(x=>x.trim())
    const [n,p,y]=parts.map(Number), key=n+','+p
    if(parts.length!==3 || parts.some(x=>!/^\d+$/.test(x)) || n>1e9 || p>100 || y>n || seen.has(key)) {
      el('validation').textContent='Row '+(rows.length+1)+' needs a unique price and discount pair. Use whole numbers, a price up to one billion, 0–100% off and an expected amount between zero and the price.'
      return false
    }
    rows.push([n,p,y]); seen.add(key)
  }
  return true
}
function check(i) {
  const failed=rows.filter(([n,p,y])=>Math.floor((n*(100-p)+offsets[i])/100)!==y)
  return {mode:modes[i],failed:failed.length,total:rows.length,cost:100}
}
function advance() {
  while(calls.length<3) {
    if((calls.length+1)*100>cap){phase='Budget reached';break}
    const run=check(calls.length)
    calls.push(run)
    if(!run.failed){phase='Passed';break}
    if(calls.length===2){phase=cap>=300?'Review':'Budget reached';break}
    if(calls.length===3)phase='No match'
  }
  render()
  el('decision').focus({preventScroll:true})
  if(innerWidth<=700) el('decision').scrollIntoView({block:'start'})
}
function baseline() {
  let spent=0
  for(let i=0;i<3 && spent+100<=cap;i++){
    spent+=100
    if(!check(i).failed)return {spent,passed:true}
  }
  return {spent,passed:false}
}
// A rounding rule can never escape the floor/ceiling interval.
function explain(){
  const conflict=rows.find(([n,p,y])=>{
    const exact=n*(100-p)
    return y<Math.floor(exact/100)||y>Math.ceil(exact/100)
  })
  el('signal').dataset.blocked=String(!!conflict)
  el('signalTitle').textContent=conflict?'Check the brief before paying again':'The failures are different'
  if(conflict){
    const [n,p,y]=conflict, exact=n*(100-p)/100
    el('signalText').textContent='Row '+(rows.indexOf(conflict)+1)+' expects '+y+' cents. The discounted price is '+exact+' cents. Rounding can only give '+Math.floor(exact)+' to '+Math.ceil(exact)+' cents. Another rounding rule cannot fix this row.'
  }else{
    const first=offset=>1+rows.findIndex(([n,p,y])=>Math.floor((n*(100-p)+offset)/100)!==y)
    el('signalText').textContent='Rounding down misses row '+first(0)+'. Rounding up misses row '+first(99)+'. Each expected price is within rounding range. Nearest-cent rounding might still fail.'
  }
}
function render() {
  const spent=calls.length*100, pending=phase==='Review', passed=phase==='Passed'
  el('status').textContent=phase
  el('total').textContent=spent+' / '+cap
  el('fill').style.width=(cap?spent/cap*100:0)+'%'
  el('available').textContent=(cap-spent)+' available · '+calls.length+' checks'
  el('trail').replaceChildren()
  calls.forEach((c,i)=>{
    const item=document.createElement('article')
    item.innerHTML='<div class="row"><b>0'+(i+1)+' · '+['Round down','Round up','Nearest cent'][i]+'</b><b>100 credits</b></div><small>'+c.failed+' of '+c.total+' tests failed · '+(i<2?'Automatic':'Approved')+'</small>'
    el('trail').append(item)
  })
  const descriptions={
    Ready:['Ready for a new run','The first two checks can run automatically within your budget. Each rule is tried once.'],
    Review:['Try the nearest cent?','Both rules failed. Approval spends exactly 100 more credits, leaving '+(cap-300)+'. The result may still fail.'],
    Passed:['All supplied tests passed','The Python fix covers your examples. Check other boundary cases before using it.'],
    'No match':['No rule passed','Check your expected prices or investigate a different discount policy.'],
    'Budget reached':['Next check blocked','The next test costs 100 credits. Edit the budget to start a new run.'],
    Stopped:['Stopped by reviewer','The final rule was skipped. No passing fix was delivered.']
  }
  ;[el('action').textContent,el('detail').textContent]=descriptions[phase]
  el('choices').hidden=!pending
  el('signal').hidden=el('hold').hidden=!pending
  if(pending)explain()
  el('research').hidden=location.hostname!=='retrytoll.vercel.app'||pending||phase==='Ready'
  el('saveState').textContent=''
  const impossible=rows.some(([n,p,y])=>y<Math.floor(n*(100-p)/100)||y>Math.ceil(n*(100-p)/100))
  el('contrast').href=impossible?'#review':'#no-match'
  el('contrast').textContent=impossible?'Try a repair that needs the last check →':'Try a repair no rule can fix →'
  el('outcomes').hidden=pending || phase==='Ready'
  el('patchTrial').hidden=!passed
  if(!el('outcomes').hidden){
    const auto=baseline()
    el('compare').textContent='Same rules and cap. '+auto.spent+' credits, '+(auto.passed?'passed':'unfinished')+'. '+(auto.passed!==passed?'Stopping missed a working fix.':auto.spent===spent?'Same cost and outcome.':'You avoided '+(auto.spent-spent)+' credits. Neither run passed.')
  }
}
function save(name,data){
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([data],{type:'text/plain'}))
  link.download=name; link.click(); setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
el('scenario').onchange=example
for(const id of ['cases','budget'])el(id).oninput=()=>{el('scenario').selectedIndex=4;reset()}
el('execute').onclick=()=>{if(prepare())advance()}
el('approveTrial').onclick=()=>{if(phase==='Review')advance()}
el('stopTrial').onclick=()=>{if(phase==='Review'){phase='Stopped';render()}}
el('trialExport').onclick=()=>save('review.json',JSON.stringify({unit:'simulated credits',phase,cap,calls,automatic:baseline()},null,2))
el('saveCases').onclick=()=>{if(rows.length && phase!=='Ready' || prepare()){save('cases.json',JSON.stringify(rows));el('integrate').open=true}}
el('patchTrial').onclick=()=>save('checkout.py','def discounted_cents(price, percent):\n    return (price * (100 - percent) + '+offsets[calls.length-1]+') // 100\n')
el('loadRun').onchange=async e=>{
  const out=el('imported'), file=e.target.files[0]
  try {
    if(!file || file.size>65536)throw Error()
    const {report:r}=JSON.parse(await file.text())
    if(r.max_calls!==3||r.review_after!==2||r.unit!=='simulated credits'||!Number.isSafeInteger(r.cap)||r.cap<1||r.cap>1e6||
       !Array.isArray(r.calls)||r.calls.length>3||r.spent!==100*r.calls.length||
       r.held!==0||r.available!==r.cap-r.spent||r.available<0||
       !r.calls.every((c,i)=>c.operation===modes[i] && c.tool==='checkout-v1' && c.cost===100 &&
         c.state==='completed' && c.decision===(i===2?'approved':'automatic')))throw Error()
    for(const [i,c] of r.calls.entries()){
      const raw=new TextEncoder().encode(JSON.stringify(modes[i]))
      const bytes=await crypto.subtle.digest('SHA-256',raw)
      const digest=[...new Uint8Array(bytes)].map(x=>x.toString(16).padStart(2,'0')).join('')
      if(digest!==c.digest||!Number.isSafeInteger(c.started)||c.started<0||
        (i>0&&c.started<r.calls[i-1].started))throw Error()
    }
    if(!Array.isArray(r.reviews)||r.reviews.length>1)throw Error()
    const pending=r.reviews[0]
    if(r.calls.length===3&&(!pending||pending.status!=='approved'||pending.digest!==r.calls[2].digest))throw Error()
    if(pending&&(pending.operation!=='nearest'||pending.tool!=='checkout-v1'||pending.cost!==100||
       r.calls.length<2||!Number.isSafeInteger(pending.requested)||pending.requested<r.calls[1].started||
       (r.calls.length===2&&!['pending','rejected'].includes(pending.status))||
       (r.calls.length===3&&pending.requested>r.calls[2].started)))throw Error()
    out.textContent='Imported record · '+r.spent+' of '+r.cap+' credits spent. '+r.calls.map(c=>c.operation+' ('+c.decision+')').join(', ')+'. Totals agree. Origin unverified.'+(r.reviews?.length?' Review status · '+String(r.reviews.at(-1).status):'')
  }catch{out.textContent='Invalid or inconsistent pilot report. Choose a run.json from the local agent.'}
}
const key='retrytoll-review-v1'
function savedReview(){
  const raw=localStorage.getItem(key)
  if(!raw)return null
  const d=JSON.parse(raw)
  if(!Number.isSafeInteger(d.cap)||d.cap<300||d.cap>1000000||
     !Array.isArray(d.rows)||!d.rows.length||d.rows.length>200||
     !d.rows.every(r=>Array.isArray(r)&&r.length===3&&r.every(Number.isSafeInteger)))throw Error()
  return d
}
function showSaved(){
  try{
    const d=savedReview()
    el('savedBox').hidden=!d
    if(d)el('savedInfo').textContent='Saved snapshot · '+d.rows.length+' tests · 200 of '+d.cap+' credits used'
  }catch{el('saveState').textContent='Saved review unavailable. You can still run tests here.'}
}
el('remember').onclick=()=>{
  if(phase!=='Review')return
  try{
    if(localStorage.getItem(key)&&!confirm('Replace the saved review on this device?'))return
    localStorage.setItem(key,JSON.stringify({cap,rows}))
    showSaved()
    el('saveState').textContent='Saved. Resume here after a reload to repeat the local checks.'
  }catch{el('saveState').textContent='Browser storage unavailable. Use Save tests instead.'}
}
el('forget').onclick=()=>{
  try{localStorage.removeItem(key);showSaved();el('saveState').textContent='Saved review cleared.'}
  catch{el('saveState').textContent='Could not clear browser storage.'}
}
el('resumeTrial').onclick=()=>{
  try{
    const d=savedReview()
    if(!d)throw Error()
    el('cases').value=d.rows.map(r=>r.join(',')).join('\n')
    el('scenario').selectedIndex=4
    el('budget').value=d.cap
    if(prepare())advance()
  }catch{el('saveState').textContent='Cannot resume this snapshot. Try a new run.'}
}
el('feedback').onsubmit=async event=>{
  event.preventDefault()
  const button=el('sendFeedback')
  if(button.disabled)return
  button.disabled=true
  el('thanks').textContent='Sending…'
  try{
    const answers=Object.fromEntries(['role','overrun','intent'].map(id=>[id,el(id).value]))
    const response=await fetch('/backend/v1/feedback',{method:'POST',credentials:'omit',redirect:'error',
      headers:{'Content-Type':'application/json'},body:JSON.stringify(answers),signal:AbortSignal.timeout(30000)})
    if(response.status!==201||!(await response.json()).recorded)throw Error()
    el('feedback').hidden=true
    el('thanks').textContent='Thanks. Your answers have been counted.'
  }catch{el('thanks').textContent='No confirmation received. Your run is unaffected.';button.disabled=false}
}
function choose(){
  const index=['#review','#first','#no-match','#cap'].indexOf(location.hash)
  if(index<0)return
  el('scenario').selectedIndex=index
  example()
  el('scenario').scrollIntoView({block:'center'})
}
window.addEventListener('hashchange',choose)
el('contrast').onclick=event=>{
  if(location.hash===el('contrast').hash){event.preventDefault();choose()}
}
example()
choose()
showSaved()
if(location.hash==="#integrate")el("integrate").open=true
})()
