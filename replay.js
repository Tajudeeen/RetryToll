// Standalone public build. No server, wallet or model access.
const saved = JSON.parse(localStorage.getItem("rt1") || "[]");
function publicJobs(path, init) {
  if (init) {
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
    if (action === "new") saved.unshift(job);
    if (action === "approve") job.approved = Date.now();
    saved.splice(30);
    localStorage.setItem("rt1", JSON.stringify(saved));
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
