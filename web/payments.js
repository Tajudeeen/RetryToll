// The full audit stays separate from the visitor's simulated assignment.
function inspectStage(stage) {
  const count = { restored: 0, paused: 3, after: 5 }[stage];
  const event = evidence.cancellation;
  const out = document.getElementById("balances");
  out.replaceChildren();
  for (const button of document.querySelectorAll("#stages button")) {
    button.setAttribute("aria-pressed", String(button.value === stage));
    button.style.opacity = button.value === stage ? "1" : "0.72";
  }
  function line(parent, tag, value) {
    const el = document.createElement(tag);
    el.textContent = value;
    parent.append(el);
    return el;
  }
  const caption = {
    restored: "The worker stopped after the verifier received a hold. Cancellation released 1,000 shannons. Both balances stayed unchanged.",
    paused: "Two proposals and one test report cost 3,000 shannons. The second proposal reused the first report.",
    after: "Approval unlocked two more payments. The payer spent 5,000 shannons in total, with zero routing fees on these direct channels.",
  };
  line(out, "p", caption[stage]);
  if (!count) {
    const details = line(out, "details", "");
    line(details, "summary", "Cancelled invoice · Failed payment");
    line(details, "code", event.hash);
  }
  evidence[stage].forEach((c, i) => {
    const start = evidence.before[i];
    const received = c.receiver - start.receiver;
    const payments = evidence.receipts.slice(0, count).filter(r => r.provider === c.provider);
    const matched = received === start.payer - c.payer &&
      received === payments.reduce((n,r) => n + r.amount, 0);
    const card = line(out, "details", "");
    line(card, "summary", (i ? "Verifier" : "Model") + " · +" +
      received.toLocaleString("en-US") + " shannons · " +
      (matched ? "Balances match" : "Review discrepancy"));
    line(card, "p", "Payer " + start.payer + " → " + c.payer +
      "   /   Receiver " + start.receiver + " → " + c.receiver + " shannons");
    line(card, "p", "CKB funding output · Block " + c.height +
      " · " + c.capacity / 1e8 + " dev CKB capacity");
    line(card, "code", c.outpoint.tx_hash + " / " + c.outpoint.index);
    for (const r of payments) {
      line(card, "p", "Fiber · " + r.invoice + " / " + r.payer + " · " + r.amount + " shannons");
      line(card, "code", r.hash);
    }
  });
}
for (const [stage, title] of [["restored","Interrupted hold"], ["paused","At approval"], ["after","Completed repair"]]) {
  const button = document.createElement("button");
  button.textContent = title;
  button.value = stage;
  button.onclick = () => inspectStage(stage);
  document.getElementById("stages").append(button);
}
inspectStage("after");
const active = location.hash.slice(1);
if (/^[a-f0-9]{8}(?:[a-f0-9]{4})?$/i.test(active)) {
  document.querySelectorAll('a[href="/workspace/"]').forEach(a => a.href += "#" + active);
}
document.getElementById("splash").hidden = true;

// Reconcile the fixed five-payment lab scenario, without contacting a node.
function reconcile(d) {
  const demand=(ok, reason)=>{if(!ok)throw Error(reason)}
  const hash=h=>typeof h==='string' && /^0x[0-9a-f]{64}$/.test(h)
  const cancel=d.cancellation
  demand(hash(cancel.hash)&&cancel.invoice==='Cancelled'&&cancel.payer==='Failed'&&cancel.released===1000,'Hold mismatch')
  const [a,b,c]=d.attempts
  demand(d.attempts.length===3 && a.tests===b.tests && a.expression===b.expression,'Report reuse mismatch')
  const ids=[a.model,a.tests,b.model,c.model,c.tests]
  demand(new Set([...ids,cancel.hash]).size===6 && d.receipts.length===5,'Duplicate or missing transfer')
  d.receipts.forEach((r,i)=>{
    demand(hash(r.hash)&&r.hash===ids[i]&&r.provider===[2,3,2,2,3][i]&&r.amount===1000&&
      r.fee===0&&r.invoice==='Paid'&&r.payer==='Success','Receipt mismatch')
  })
  demand(['before','restored','paused','after'].every(k=>d[k].length===2) &&
    d.before[0].outpoint.tx_hash!==d.before[1].outpoint.tx_hash &&
    d.before[0].channel!==d.before[1].channel,'Funding mismatch')
  d.before.forEach((start,i)=>{
    demand(start.provider===i+2 && hash(start.genesis)&&start.genesis===d.before[0].genesis&&
      hash(start.channel)&&hash(start.outpoint.tx_hash)&&[start.payer,start.receiver,start.capacity].every(n=>Number.isSafeInteger(n)&&n>=0),'Invalid channel')
    for(const [stage,count] of [['restored',0],['paused',3],['after',5]]){
      const end=d[stage][i]
      const cost=d.receipts.slice(0,count).filter(r=>r.provider===start.provider).length*1000
      demand(['provider','genesis','channel','capacity','height','block'].every(k=>start[k]===end[k]) &&
        start.outpoint.tx_hash===end.outpoint.tx_hash&&start.outpoint.index===end.outpoint.index,'Funding changed')
      demand(end.payer>=0 && start.payer-end.payer===cost && end.receiver-start.receiver===cost,
        (i?'Verifier':'Model')+' balance mismatch at '+stage)
    }
  })
}
const auditMessage=document.getElementById('auditResult')
function inspectCapture(data,source) {
  try{
    reconcile(data)
    auditMessage.textContent=source+' · Matched 5,000 dev shannons across two channels. The cancelled hold moved zero.'
  }catch(error){
    const reason=error.constructor===Error?error.message:'Invalid record'
    auditMessage.textContent=source+' · Check failed. '+reason+'.'
  }
}
document.getElementById('verifyCapture').onclick=()=>inspectCapture(evidence,'Recorded run')
document.getElementById('mismatch').onclick=()=>{
  const copy=structuredClone(evidence)
  copy.after[1].receiver--
  inspectCapture(copy,'Modified copy')
}
document.getElementById('auditFile').onchange=async event=>{
  try{
    const file=event.target.files[0]
    if(!file || file.size>262144)throw Error()
    inspectCapture(JSON.parse(await file.text()),'Local file')
  }catch{auditMessage.textContent='Choose a settlement JSON file under 256 KiB.'}
}

function showAgent(count) {
  const record=agentCapture, start=record.before, end=count===2?record.paused:record.after
  const container=document.getElementById('agentDeltas')
  container.replaceChildren()
  const line=(parent,tag,content)=>{
    const node=document.createElement(tag)
    node.textContent=content
    parent.append(node)
    return node
  }
  for(const b of document.querySelectorAll('#checkpoints button')){
    b.setAttribute('aria-pressed',String(Number(b.value)===count))
    b.className=Number(b.value)===count?'primary':''
  }
  const title=line(container,'h3',(start.payer-end.payer).toLocaleString('en-US')+' spent · '+
    (end.receiver-start.receiver).toLocaleString('en-US')+' received')
  title.style.marginTop='18px'
  line(container,'p',count===2?'The third request paused. The server rejected the agent credential at the approval endpoint (HTTP 403).':'A scripted reviewer authorised nearest-cent rounding. Restarting the agent reused all three receipts without another charge.')
  for(const r of record.receipts.slice(0,count)){
    const row=line(container,'details','')
    line(row,'summary',({down:'Round down',up:'Round up',nearest:'Nearest cent'})[r.mode]+' · '+r.failed+' failed · '+r.invoice)
    line(row,'p',r.amount+' dev shannons · Fee '+r.fee+' · Payer status '+r.payer)
    line(row,'code',r.hash)
  }
  document.getElementById('cellInfo').textContent='Block '+start.height+' · '+start.capacity/1e8+' dev CKB capacity · same funding output throughout this run'
  document.getElementById('cellHash').textContent=start.outpoint.tx_hash+' / '+start.outpoint.index
}
for(const [n,title] of [[2,'At review'],[3,'After restart']]){
  const b=document.createElement('button')
  b.textContent=title; b.value=n; b.onclick=()=>showAgent(n)
  document.getElementById('checkpoints').append(b)
}
showAgent(2)
document.getElementById('downloadAgent').onclick=()=>{
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(agentCapture,null,2)],{type:'application/json'}))
  a.download='agent-fiber.json';a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
document.getElementById('cancelHash').textContent=recoveryCapture.payments[0][1]
document.getElementById('paidHash').textContent=recoveryCapture.payments[1][1]
const recovered=recoveryCapture.report
document.getElementById('recoveredTotals').textContent=
  recovered.spent.toLocaleString('en-US')+' spent · '+recovered.held+' reserved · '+
  recovered.available.toLocaleString('en-US')+' available in dev shannons'
document.getElementById('saveRecovery').onclick=()=>{
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(recoveryCapture,null,2)],{type:'application/json'}))
  a.download='agent-recovery.json';a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
