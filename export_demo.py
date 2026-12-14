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
html = Path("web/console.html").read_text().replace('fetch("/jobs"', 'publicJobs("/jobs"')
script = ("const evidence=" + raw.replace("<", "\\u003c") + ";\nconst finalPatch="
          + json.dumps(patch(d["attempts"][-1]["expression"])) + ";\n"
          + Path("web/replay.js").read_text())
html = html.replace('<script id="workspace-script">', '<script id="workspace-script">' + script, 1)
assert script in html and "fetch(" not in html and 'publicJobs("/jobs"' in html
from pages import lab, payments, projects, trial

for folder, page in [("projects", projects()), ("trial", trial()), ("tasks", lab()), ("workspace", html), ("payments", payments(hosted=True))]:
    (out / folder).mkdir(exist_ok=True)
    (out / folder / "index.html").write_text(page)
(out / "index.html").write_text(Path("web/landing.html").read_text())
(out / "retrytoll.svg").write_bytes(Path("web/retrytoll.svg").read_bytes())
