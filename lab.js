const get = id => document.getElementById(id);
const fmt = value => value.toLocaleString("en-US");
const storageKey = "retrytoll-custom-v1";
let historyRows = [], active, candidates, fields;
get("splash").hidden = true;
function line(parent,tag,text){
  const el=document.createElement(tag);
  el.textContent=text;
  parent.append(el);
  return el;
}
function action(parent,label,fn){
  const b=line(parent,"button",label);
  b.type="button";
  b.onclick=fn;
  return b;
}
function download(item){
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([JSON.stringify(item,null,2)],{type:"application/json"}));
  a.download="retrytoll-"+item.id+".json";
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1500);
}
function historyList(){
  const parent=get("historyResults");
  parent.replaceChildren();
  const q=get("search").value.trim().toLowerCase();
  for(const item of historyRows){
    if(!(item.name+" "+item.status).toLowerCase().includes(q))continue;
    const row=line(parent,"article","");
    line(row,"strong",item.name);
    line(row,"p",new Date(item.time).toLocaleString()+" · "+item.status+" · "+fmt(item.spent)+" credits");
    action(row,"Export report ↓",()=>download(item));
  }
  if(!parent.children.length) line(parent,"p",q?"No matches.":"No tasks yet.");
}
function save(){
  historyRows=[active,...historyRows.filter(x=>x.id!==active.id)].slice(0,30);
  try{localStorage.setItem(storageKey,JSON.stringify(historyRows))}
  catch{get("privacy").textContent="Browser storage is unavailable. Export a report before leaving."}
  historyList();
}
function result(source){
  let obj;
  try{obj=JSON.parse(source)}catch{return "Invalid JSON"}
  if(!obj||typeof obj!=="object"||Array.isArray(obj))return "Expected a JSON object";
  const count=fields.filter(k=>!Object.hasOwn(obj,k)||obj[k]===null||
    (typeof obj[k]==="string"&&!obj[k].trim())).length;
  return count ? count+" missing or empty field"+(count===1?"":"s") : "Valid";
}
function draw(){
  const box=get("output"),a=active;
  box.replaceChildren();
  line(box,"h2",a.status);
  line(box,"p",fmt(a.spent)+" of "+fmt(a.cap)+" credits used · "+fmt(a.cap-a.spent)+" left");
  const bar=line(box,"progress","");
  bar.max=a.cap;bar.value=a.spent;bar.setAttribute("aria-label","Credits used");
  a.calls.forEach((c,i)=>line(box,"article","Check "+(i+1)+" · "+c.result+" · "+fmt(c.cost)+" credits"));
  if(a.status==="Awaiting approval"){
    const n=a.calls.length;
    const approve=action(box,"Approve "+fmt(a.price)+" credits",()=>{
      if(a===active && a.status==="Awaiting approval" && a.calls.length===n)advance(true);
    });
    approve.className="primary";
    action(box,"End here",()=>{a.status="Stopped by reviewer";draw()});
  }
  action(box,"Export report ↓",()=>download(a));
  save();
}
function advance(approved){
  const a=active;
  while(true){
    const n=a.calls.length;
    if(n>=a.max){a.status="Check limit reached";break}
    if(n>=candidates.length){a.status="No more responses";break}
    if(a.spent+a.price>a.cap){a.status="Budget reached";break}
    if(n>=a.reviewAfter&&!approved){a.status="Awaiting approval";break}
    const start=performance.now(), verdict=result(candidates[n]);
    a.calls.push({result:verdict,cost:a.price,approved,elapsedMs:performance.now()-start});
    a.spent+=a.price;
    approved=false;
    if(verdict==="Valid"){a.status="Passed";break}
  }
  draw();
}
function lock(on){
  document.querySelectorAll("#create input,textarea").forEach(el=>el.disabled=on);
  get("edit").hidden=!on;get("run").hidden=on;
}
get("create").onsubmit=e=>{
  e.preventDefault();
  fields=[...new Set(get("fields").value.split(",").map(x=>x.trim()).filter(Boolean))];
  candidates=get("rows").value.split(/\r?\n/).filter(x=>x.trim());
  if(!get("title").value.trim()||!fields.length||!candidates.length||candidates.length>100){
    get("estimate").textContent="Use a name, at least one field and 1–100 responses.";
    return;
  }
  active={id:crypto.randomUUID(),name:get("title").value.trim(),time:Date.now(),unit:"simulated credits",
    cap:get("limit").valueAsNumber,price:get("price").valueAsNumber,max:get("maxCalls").valueAsNumber,
    reviewAfter:get("review").valueAsNumber,spent:0,calls:[]};
  lock(true);advance(false);
  if(innerWidth<701)get("output").scrollIntoView();
};
get("edit").onclick=()=>{
  if(active.status==="Awaiting approval"){active.status="Stopped by reviewer";save()}
  active=null;lock(false);get("output").textContent="Ready for the next task.";get("title").focus();
};
get("create").oninput=()=>{
  const n=Math.min(get("maxCalls").valueAsNumber,Math.floor(get("limit").valueAsNumber/get("price").valueAsNumber));
  get("estimate").textContent=Number.isFinite(n)&&n>=0?"Your policy allows up to "+n+" checks.":"Check the policy amounts.";
};
try{
  const list=JSON.parse(localStorage.getItem(storageKey)||"[]");
  if(Array.isArray(list))historyRows=list.filter(x=>x&&typeof x.name==="string"&&
    typeof x.status==="string"&&Number.isSafeInteger(x.spent)&&Number.isSafeInteger(x.time)).slice(0,30);
  historyRows=historyRows.map(x=>x.status==="Awaiting approval"?{...x,status:"Left paused"}:x);
}catch{get("privacy").textContent="History is unavailable. Export your results before leaving."}
get("search").oninput=historyList;
get("create").oninput();historyList();
