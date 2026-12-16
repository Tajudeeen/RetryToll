"""Browser test for the local decision and counterfactual."""
import os
import json
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM"),args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":360,"height":800})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(5000)
    page.goto(os.getenv("RETRYTOLL_URL","http://127.0.0.1:8765"))
    page.get_by_text("Run your own tests").click()
    page.click("#execute")
    assert page.inner_text("#status") == "Review"
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert "different" in page.inner_text("#signalTitle")
    page.click("#remember")
    page.reload()
    page.click("#resumeTrial")
    assert page.inner_text("#status") == "Review"
    page.click("#forget")
    page.click("#stopTrial")
    assert "missed" in page.inner_text("#compare")
    page.click("#execute")
    page.click("#approveTrial")
    assert "Same cost" in page.inner_text("#compare")
    with page.expect_download() as event:
        page.click("#trialExport")
    report = json.loads(event.value.path().read_text())
    assert report["phase"]=="Passed" and report["automatic"]["spent"]==300
    page.click("#contrast")
    page.wait_for_function("document.querySelector('#scenario').selectedIndex===2")
    page.click("#execute")
    assert "cannot fix" in page.inner_text("#signalText")
    assert page.inner_text("#total").startswith("0 /")
    assert "avoided 300" in page.inner_text("#compare")
    page.select_option("#scenario",index=3)
    page.click("#execute")
    assert page.inner_text("#status")=="Budget reached"
    page.fill("#cases","100,101,10")
    page.click("#execute")
    assert "Row 1" in page.inner_text("#validation")
    page.set_viewport_size({"width":1280,"height":900})
    page.select_option("#scenario",index=1)
    page.click("#execute")
    assert page.inner_text("#status")=="Passed"
    page.click("#integrate summary")
    if os.getenv("PILOT_RUN"):
        page.set_input_files("#loadRun", os.environ["PILOT_RUN"])
        page.get_by_text("Totals agree.",exact=False).wait_for(state="attached")
    page.set_input_files("#loadRun",dict(name="bad.json",mimeType="application/json",buffer=b'{}'))
    page.get_by_text("Invalid or inconsistent",exact=False).wait_for()
    page.goto(os.getenv("RETRYTOLL_URL","http://127.0.0.1:8765")+"/payments/")
    assert "2,000 spent" in page.inner_text("#agentDeltas")
    page.get_by_text("After restart",exact=True).click()
    assert "3,000 received" in page.inner_text("#agentDeltas")
    assert "1,000 spent · 0 reserved · 2,000 available" in page.inner_text("#recoveredTotals")
    with page.expect_download() as downloaded:
        page.click("#saveRecovery")
    assert json.loads(downloaded.value.path().read_text())["payments"][0][2]=="cancelled"
    page.click("#verifyCapture")
    assert "Matched 5,000" in page.inner_text("#auditResult")
    page.click("#mismatch")
    assert "Verifier balance mismatch" in page.inner_text("#auditResult")
    page.set_input_files("#auditFile","evidence/http-provider.json")
    page.get_by_text("Local file · Matched",exact=False).wait_for()
    page.get_by_text("Compare costs", exact=True).click()
    for outcome in ("both","missed"):
        page.select_option("#matched",value=outcome)
        for field,value in zip(["baseline","reviewed","minutes","rate"],["20","12","5","60"]):
            page.fill("#"+field,value)
        page.click("#recordPair")
    with page.expect_download() as event:
        page.click("#savePilot")
    study = json.loads(event.value.path().read_text())["summary"]
    assert study["netForMatchedSuccesses"]==3 and study["counts"]["missed"]==1
    assert not errors, errors
    browser.close()
    print("New run, review, missed fix, stop, budget, export and report checks passed")
