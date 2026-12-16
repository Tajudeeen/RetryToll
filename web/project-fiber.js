// The local request carries identifiers only. No USD value or client name leaves this page.
function renderFiber(){
  const place=$('fiber')
  place.replaceChildren()
  node(place,'div',p.sample?'Recorded Fiber replay':'Private Fiber devnet','kicker')
  node(place,'h2','Checkout verification')
  if(!t){node(place,'p','Select a task to attach a checkout verification run.');return}
  node(place,'p','Attach the fixed 1,111-test rounding suite to “'+t.name+'”. It tests the example checkout only. Dev shannons stay separate from your USD totals.','tiny')
  const panel=node(place,'div','','box'), actions=node(place,'div','','row')
  const add=(label,fn,primary=false)=>{
    const b=node(actions,'button',label,primary?'primary':'')
    b.onclick=fn
    return b
  }
  const f=t.fiber
  if(!f){
    node(panel,'h3','3,000 dev shannons maximum')
    node(panel,'p','Each delivered report costs 1,000, even when tests fail. Review after two reports.')
    if(p.sample){
      node(panel,'p','A 105¢ item with 10% off should cost 95¢. The old code charges 94¢. Replay the saved receipts without sending money.')
      add('Replay two reports',()=>commit(()=>{
        t.fiber={...labCapture,payments:labCapture.payments.slice(0,2),state:'review',source:'recorded'}
      }),true)
    }else{
      node(panel,'p','Requires a local CKB and Fiber lab. Downloading a request does not start payments.')
      add('Create devnet request',async()=>{
        const task=t
        if(await commit(()=>{
          t.fiber={request:{format:'retrytoll-fiber-1',cap:3000,project:p.id,task:t.id,operation:uid()},state:'issued'}
        })&&t===task)save('fiber-request',task.fiber.request)
      },true).disabled=temporary
    }
  }else if(f.state==='issued'){
    node(panel,'h3','Waiting for the local receipt')
    node(panel,'p','Start the private lab and review the third purchase in your terminal. Import fiber-receipt.json here. Keep this request until reconciled.')
    add('Import Fiber receipt',()=>$('fiberFile').click(),true)
    add('Download request again',()=>save('fiber-request',f.request))
  }else{
    const paid=sum(f.payments,r=>r.amount)
    node(panel,'h3',paid.toLocaleString('en-US')+' / 3,000 dev shannons paid')
    node(panel,'p',f.source==='recorded'?'Recorded lab payments · replay only':'Imported local file · unsigned, not independently verified','tiny')
    for(const r of f.payments){
      const details=node(panel,'details','')
      node(details,'summary',({down:'Round down',up:'Round up',nearest:'Nearest cent'})[r.mode]+' · '+r.failed+' failed · 1,000 paid')
      node(details,'p','Fiber payment hash · '+r.hash,'tiny')
    }
    const funding=node(panel,'details','')
    node(funding,'summary','CKB funding cell')
    node(funding,'p',f.funding.tx_hash+' / '+f.funding.index,'tiny')
    node(funding,'p','Fiber channel · '+f.channel,'tiny')
    if(f.state==='review'){
      node(panel,'p','The agent could not approve itself. Spend the last 1,000 on nearest-cent rounding?')
      add('Replay approval',()=>commit(()=>{f.state='passed';f.payments=labCapture.payments}),true)
      add('Stop replay',()=>commit(()=>{f.state='stopped'}))
    }else{
      node(panel,'p',f.state==='passed'?'All 1,111 tests passed on the third report.':'Stopped after two reports. 1,000 unspent. No passing fix.')
      if(f.state==='passed')tryCheckout(panel)
      if(p.sample)add('Restart replay',()=>commit(()=>{delete t.fiber}))
    }
  }
  node(place,'output','').id='fiberMessage'
  const links=node(place,'p','','tiny')
  node(links,'a','Inspect the lab evidence →').href='/payments/#agent-proof'
  node(place,'a','See both project runs ↗','tiny').href='https://github.com/Tajudeeen/RetryToll/blob/main/PROJECTS.md#end-to-end-evidence'
  if(!p.sample)node(place,'br','')
  if(!p.sample)node(place,'a','Set up the private lab ↗').href='https://github.com/Tajudeeen/RetryToll/blob/main/PROJECTS.md#fiber-checkout'
  const guide=node(place,'details','')
  node(guide,'summary','Check a formula from your coding agent')
  node(guide,'p','From the repository, run this local simulation. Change the formula to try another fix. Identical checks reuse the first report.','tiny')
  const command=node(guide,'code',"python -m api.proposals --job shop --check 'n*(100-p)//100'")
  command.style.overflowWrap='anywhere'
  node(guide,'p','Use n for cents and p for percent off. After two reports, only the operator can approve the third.','tiny')
  node(guide,'a','See MCP setup and payment evidence ↗').href='https://github.com/Tajudeeen/RetryToll/blob/main/PROPOSALS.md'
  $('fiberFile').onchange=importFiber
}

async function importFiber(event){
  const file=event.target.files[0], task=t, f=t?.fiber
  event.target.value=''
  if(!file||f?.state!=='issued')return
  const hash=s=>typeof s==='string'&&/^0x[0-9a-f]{64}$/.test(s)
  try{
    if(file.size>16384)throw Error()
    const {request,payments,state,funding,channel}=JSON.parse(await file.text())
    if(task!==t||f!==t.fiber||!Object.keys(f.request).every(k=>request[k]===f.request[k])||
       !['passed','stopped'].includes(state)||!Array.isArray(payments)||
       payments.length!==(state==='passed'?3:2)||!hash(channel)||!hash(funding.tx_hash)||
       typeof funding.index!=='string'||!/^0x[0-9a-f]{1,8}$/.test(funding.index))throw Error()
    const seen=new Set(projects.flatMap(x=>x.tasks.flatMap(y=>(y.fiber?.payments||[]).map(r=>r.hash))))
    const clean=payments.map((r,i)=>{
      const {mode,amount,fee,payer,invoice,failed,hash:id}=r
      if(!hash(id)||seen.has(id)||labCapture.payments.some(x=>x.hash===id)||
         mode!==labCapture.payments[i].mode||failed!==labCapture.payments[i].failed||
         amount!==1000||fee!==0||invoice!=='Paid'||payer!=='Success')throw Error()
      seen.add(id)
      return {mode,amount,fee,payer,invoice,failed,hash:id}
    })
    await commit(()=>{t.fiber={request:f.request,payments:clean,state,source:'local file',channel,
      funding:{tx_hash:funding.tx_hash,index:funding.index}}})
  }catch{
    $('fiberMessage').textContent='Receipt mismatched, duplicated or incomplete. Check your local ledger. No new payment was requested.'
  }
}

// Local illustration of the same rounding rule. No provider request or charge.
function tryCheckout(panel){
  const box=node(panel,'div','','box')
  node(box,'h3','Try the fix on your own price')
  node(box,'p','Local calculation · no payment','tiny')
  const fields=node(box,'div','','row')
  function field(title,value,max){
    const label=node(fields,'label',title)
    const input=node(label,'input','')
    Object.assign(input,{type:'number',value,min:0,max,step:1,required:true})
    input.oninput=update
    return input
  }
  const cents=field('Price in cents',105,99999999)
  const percent=field('Discount (%)',10,100)
  const result=node(box,'p','')
  result.setAttribute('aria-live','polite')
  function update(){
    if(!cents.validity.valid||!percent.validity.valid){
      result.textContent='Enter whole cents from 0 to 99,999,999 and a whole discount from 0 to 100%.'
      return
    }
    const amount=cents.valueAsNumber*(100-percent.valueAsNumber)
    const old=Math.floor(amount/100),fixed=Math.floor((amount+50)/100)
    result.textContent='Before: '+old+'¢ · Fixed: '+fixed+'¢. '+(old===fixed?'Both methods agree here.':'The old code dropped a cent.')
  }
  update()
  const download=node(box,'a','Download checkout.py ↓')
  download.download='checkout.py'
  download.href='data:text/plain;charset=utf-8,'+encodeURIComponent(
    'def checkout(n, p):\n    """Return discounted cents. n is whole cents and p is a whole percent from 0 to 100."""\n    return (n * (100 - p) + 50) // 100\n')
}
