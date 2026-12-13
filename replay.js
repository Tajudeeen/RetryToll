// Standalone public build. No server, wallet or model access.
let saved = [], temporary = false;
function temporaryHistory(){
  temporary = true;
  document.getElementById("storageNote").textContent =
    "History is unavailable. This replay lasts until you leave the page. Download the report before leaving.";
}
function restore(){
  if(temporary)return;
  try{
    const stored = JSON.parse(localStorage.getItem("rt2") || "[]");
    if(!Array.isArray(stored))throw Error();
    saved = stored.filter(j=>j && typeof j.id==="string" && /^[a-f0-9]{8}$/.test(j.id)
      && j.mode==="replay" && Number.isSafeInteger(j.cap) && j.cap>=2000 && j.cap<=6000
      && Number.isSafeInteger(j.started) && (j.approved===undefined ||
      (Number.isSafeInteger(j.approved)&&j.approved>=j.started))).slice(0,30);
  }catch{temporaryHistory()}
}
restore();
window.addEventListener("storage",e=>{if(e.key==="rt2"||e.key===null)restore()});
function publicJobs(path, init) {
  if (init) {
    restore();
    const { id, cap, action } = JSON.parse(init.body);
    const job =
      action === "new"
        ? {
            id: crypto.randomUUID().slice(0, 8),
            mode: "replay",
            cap,
            started: Date.now(),
          }
        : saved.find((j) => j.id === id);
    if (!job || !["new","approve"].includes(action) ||
        !Number.isSafeInteger(job.cap) || job.cap<2000 || job.cap>6000)
      return Response.json({error:"Invalid replay request"},{status:400});
    if (action === "new") saved.unshift(job);
    if (action === "approve" && !job.approved) job.approved = Date.now();
    saved.splice(30);
    if(!temporary)try{localStorage.setItem("rt2", JSON.stringify(saved))}catch{temporaryHistory()}
    return Response.json({ id: job.id });
  }
  return Response.json({
    mode: "replay",
    jobs: saved.map(({ id, mode, cap, started, approved }) => {
      const j = {
        id,
        mode,
        cap,
        paid: 0,
        held: 0,
        receipts: [],
        attempts: [],
        status: "running",
      };
      for (const [index, t] of evidence.attempts.entries()) {
        if (cap - j.paid < 2000) {
          j.status = "budget";
          break;
        }
        if (index === 2 && !approved) {
          j.status = "paused";
          break;
        }
        const elapsed =
          Date.now() - (index === 2 ? approved : started + index * 1800);
        if (elapsed < 0) break;
        for (const [provider, hash] of [
          [2, t.model],
          [3, t.tests],
        ]) {
          if (j.receipts.some((r) => r.hash === hash)) continue;
          const settled = elapsed >= (provider === 2 ? 700 : 1500);
          j.receipts.push({
            provider,
            hash,
            amount: 1000,
            state: settled ? "paid" : "unknown",
          });
          if (!settled) {
            j.held = 1000;
            return j;
          }
          j.paid += 1000;
        }
        j.attempts.push(t);
        if (!t.failed) {
          j.status = "passed";
          j.patch = finalPatch;
        }
      }
      return j;
    }),
  });
}
