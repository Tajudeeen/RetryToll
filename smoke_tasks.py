"""Browser acceptance checks against a build served over localhost."""
import json
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM"),
                                         args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 360, "height": 810})
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(35000)
    page.goto(os.getenv("RETRYTOLL_URL", "http://127.0.0.1:8765"))
    page.get_by_role("link", name="Check your JSON").click()
    page.locator("#run").click()
    page.get_by_text("Approve 100 credits").click()
    assert "Passed" in page.locator("#output").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    with page.expect_download() as event:
        page.locator("#output").get_by_text("Export report", exact=False).click()
    report = event.value.path().read_text()
    assert "T-7" not in report and json.loads(report)["spent"] == 300
    page.locator("#edit").click()
    page.locator("#title").fill("Review batch")
    page.locator("#rows").fill('invalid\n{"a":1}')
    page.locator("#fields").fill("a")
    page.locator("#limit").fill("199")
    page.locator("#run").click()
    assert "Budget reached" in page.locator("#output").inner_text()
    page.reload()
    page.locator("#search").fill("batch")
    assert page.locator("#historyResults article").count() == 1
    page.set_viewport_size({"width": 1200, "height": 900})
    page.locator("#maxCalls").fill("1")
    page.locator("#run").click()
    assert "Check limit reached" in page.locator("#output").inner_text()
    assert not errors, errors
    browser.close()
    print("Custom checks, approval, caps, export and history passed")
