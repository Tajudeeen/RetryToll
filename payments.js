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
