"""Build a static replay from the audited devnet run."""
import json
import sys
from pathlib import Path
from agent import patch
from audit import audit

out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
raw = Path("evidence/settlement.json").read_text()
d = json.loads(raw)
audit(d)
(out / "settlement.json").write_text(raw)
html = Path("console.html").read_text().replace('fetch("/jobs"', 'publicJobs("/jobs"')
script = ("const evidence=" + raw.replace("<", "\\u003c") + ";\nconst finalPatch="
          + json.dumps(patch(d["attempts"][-1]["expression"])) + ";\n"
          + Path("replay.js").read_text())
html = html.replace("<script>", "<script>" + script, 1).replace(
    '<div id="auditMount"></div>', '''
    <details id="proof"><summary><strong>Inspect Fiber payments and CKB funding</strong> · Private devnet</summary>
      <p>This shows the full recorded run, separate from your simulated budget. The builder controls all three nodes. Each channel has a live funding cell on the local CKB chain at capture time. The individual payments happened off-chain.</p>
      <div id="stages" class="row"></div>
      <div id="balances" aria-live="polite"></div>
      <a href="./settlement.json" download>Download funding cells, balances and receipts ↓</a>
    </details>
    <a href="./demo.mp4">Watch the earlier devnet recording ↗</a>''')
assert "fetch(" not in html and 'publicJobs("/jobs"' in html
(out / "index.html").write_text(html)
