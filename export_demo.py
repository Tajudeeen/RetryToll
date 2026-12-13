"""Produce a standalone replay with only bundled, recorded test data."""
import json,sys
from pathlib import Path
out=Path(sys.argv[1])
out.mkdir(exist_ok=True,parents=True)
html=Path("console.html").read_text().replace('fetch("/jobs"', 'publicJobs("/jobs"')
script='const evidence='+Path('evidence/repaired.json').read_text()+';\nconst finalPatch='+json.dumps(Path('checkout.patch').read_text())+';\n'+Path('replay.js').read_text()
html=html.replace('<script>', '<script>'+script,1).replace('<div id="notice"', '''<p class="muted">Replay a recorded Qwen repair with simulated charges. Try 6,000 for the approval step or 2,000 to see the cap. History stays in this browser. <a href="./demo.mp4">Watch the live devnet run ↗</a></p><div id="notice"''')
assert 'fetch(' not in html and 'publicJobs("/jobs"' in html
(out/'index.html').write_text(html)
