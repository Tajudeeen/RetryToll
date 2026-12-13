"""Shared pages for local jobs and the static site."""
import json
from pathlib import Path
from audit import audit

ROOT = Path(__file__).resolve().parent


def payments(hosted=False):
    shell = (ROOT / "console.html").read_text()
    head = shell[:shell.index("<main>")].replace(
        "RetryToll · Agent spending controls", "Payments · RetryToll"
    ).replace('href="/workspace/" aria-current="page"', 'href="/workspace/"').replace(
        'href="/payments/"', 'href="/payments/" aria-current="page"'
    ).replace("Connecting…", "Recorded data")
    foot = shell[shell.index("<footer>"):shell.index('<template id="setup">')]
    raw = (ROOT / "evidence/settlement.json").read_text()
    audit(json.loads(raw))
    video = '<a href="/demo.mp4">Watch the earlier devnet recording ↗</a>' if hosted else ''
    body = """
<main>
<div class="workspaceHead">
<div class="eyebrow">Fiber Network · CKB devnet</div>
<h1>Payment history</h1>
<p>Explore the full recorded repair, independent of your workspace budget. Each provider used a separate CKB-funded channel. One developer operated all three nodes.</p></div>
<section id="proof">
<h2>Channel balances</h2>
<p>Choose a checkpoint, then expand a provider to see the funding output and individual Fiber receipts. Amounts show changes since the start of the run.</p>
<div id="stages" class="row"></div>
<div id="balances" aria-live="polite"></div>
<a href="/settlement.json" download>Download the payment record ↓</a>
</section>
<div class="row"><a id="back" href="/workspace/">← Back to workspace</a>""" + video + """</div>
</main>"""
    payload = raw.replace("<", "\\u003c")
    script = (ROOT / "payments.js").read_text()
    return head + body + foot + f"<script>const evidence={payload};\n{script}</script></html>"


def lab():
    shell = (ROOT / "console.html").read_text()
    head = shell[:shell.index("<main>")].replace(
        "RetryToll · Agent spending controls", "Custom tasks · RetryToll"
    ).replace('href="/workspace/" aria-current="page"', 'href="/workspace/"').replace(
        'href="/tasks/"', 'href="/tasks/" aria-current="page"'
    ).replace("Connecting…", "Local checks")
    foot = shell[shell.index("<footer>"):shell.index('<template id="setup">')]
    body = (ROOT / "lab.html").read_text()
    script = (ROOT / "lab.js").read_text()
    return head + body + foot + "<script>" + script + "</script></html>"
