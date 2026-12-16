"""Shared pages for local jobs and the static site."""
import json
from pathlib import Path
from audit import audit

ROOT = Path(__file__).resolve().parent


def payments(hosted=False):
    shell = (ROOT / "web/console.html").read_text()
    head = shell[:shell.index("<main>")].replace(
        "RetryToll · Agent spending controls", "Payments · RetryToll"
    ).replace('href="/workspace/" aria-current="page"', 'href="/workspace/"').replace(
        'href="/payments/"', 'href="/payments/" aria-current="page"'
    ).replace("Connecting…", "Recorded data")
    foot = shell[shell.index("<footer>"):shell.index('<template id="setup">')]
    raw = (ROOT / "evidence/settlement.json").read_text()
    audit(json.loads(raw))
    video = '<a href="https://retrytoll.sharpcucumber512.chatgpt.site/demo.mp4">Watch the earlier devnet recording ↗</a>' if hosted else ''
    body = """
<main>
<div class="workspaceHead">
<div class="eyebrow">Fiber Network · CKB devnet</div>
<h1>Payment history</h1>
<p>Explore the full recorded repair, independent of your workspace budget. Each provider used a separate CKB-funded channel. One developer operated all three nodes.</p></div>
<p><a href="#agent-proof">Agent payments ↓</a> · <a href="#recovery">Interrupted payments ↓</a></p>
<section id="proof">
<h2>Channel balances</h2>
<p>Choose a checkpoint, then expand a provider to see the funding output and individual Fiber receipts. Amounts show changes since the start of the run.</p>
<div id="stages" class="row"></div>
<div id="balances" aria-live="polite"></div>
<a href="/settlement.json" download>Download the payment record ↓</a>
</section>
<section><h2>Reconcile the payment record</h2>
<p>Match the five transfers against both ends of the CKB-funded channels. Check the recorded run, try a one-shannon discrepancy or load a lab export. These checks cannot authenticate private nodes.</p>
<div class="row"><button class="primary" id="verifyCapture">Check balances</button><button id="mismatch">Try a discrepancy</button></div>
<p id="auditResult" role="status" style="margin:16px 0;font-weight:600"></p>
<label>Check a settlement.json file locally <input style="max-width:100%" id="auditFile" type="file" accept=".json"></label></section>
<div class="row"><a id="back" href="/workspace/">← Back to workspace</a>""" + video + """</div>
</main>"""
    payload = raw.replace("<", "\\u003c")
    from api.fiber_audit import audit as audit_agent, audit_recovery
    recovery=(ROOT / "evidence/agent-recovery.json").read_text()
    audit_recovery(json.loads(recovery))
    agent = (ROOT / "evidence/agent-fiber.json").read_text()
    audit_agent(json.loads(agent))
    body = body.replace("</main>", (ROOT / "web/agent_panel.html").read_text() + "</main>")
    script = ("const agentCapture=" + agent.replace("<", "\\u003c") + ";\n"
              + "const recoveryCapture=" + recovery.replace("<", "\u003c") + ";\n"
              + (ROOT / "web/payments.js").read_text())
    return head + body + foot + f"<script>const evidence={payload};\n{script}</script></html>"


def lab():
    shell = (ROOT / "web/console.html").read_text()
    head = shell[:shell.index("<main>")].replace(
        "RetryToll · Agent spending controls", "Custom tasks · RetryToll"
    ).replace('href="/workspace/" aria-current="page"', 'href="/workspace/"').replace(
        'href="/tasks/"', 'href="/tasks/" aria-current="page"'
    ).replace("Connecting…", "Local checks")
    foot = shell[shell.index("<footer>"):shell.index('<template id="setup">')]
    body = (ROOT / "web/lab.html").read_text()
    script = (ROOT / "web/lab.js").read_text()
    return head + body + foot + "<script>" + script + "</script></html>"


def trial():
    shell = (ROOT / "web/console.html").read_text()
    head = shell[:shell.index("<main>")].replace(
        "RetryToll · Agent spending controls", "Checkout tests · RetryToll"
    ).replace('href="/workspace/" aria-current="page"', 'href="/workspace/"').replace(
        'href="/trial/"', 'href="/trial/" aria-current="page"'
    ).replace("Connecting…", "Simulated credits")
    foot = shell[shell.index("<footer>"):shell.index('<template id="setup">')]
    body = (ROOT / "web/trial.html").read_text().replace("<!--feedback-->", (ROOT/"web/feedback.html").read_text())
    script = (ROOT / "web/trial.js").read_text().replace("/*feedback*/", (ROOT/"web/feedback.js").read_text())
    return head + body + foot + "<script>" + script + "</script></html>"


def projects():
    page = (ROOT / "web/projects.html").read_text()
    page = page.replace("<!--feedback-->", (ROOT/"web/feedback.html").read_text())
    script = (ROOT / "web/projects.js").read_text()
    script += "\n{const el = $;\n" + (ROOT/"web/feedback.js").read_text() + "\n}"
    from api.fiber_audit import audit as audit_agent
    capture = json.loads((ROOT / "evidence/agent-fiber.json").read_text())
    audit_agent(capture)
    payload = json.dumps(dict(payments=capture["receipts"], channel=capture["before"]["channel"],
                              funding=capture["before"]["outpoint"])).replace("<", "\\u003c")
    fiber = (ROOT / "web/project-fiber.js").read_text()
    return page.replace("/*PROJECTS*/", "const labCapture="+payload+";\n"+fiber+"\n"+script)
