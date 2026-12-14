"""Optional end-to-end browser test. Use a disposable local lab or replay server."""

from playwright.sync_api import sync_playwright
import json, os

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"),
        args=["--no-sandbox"],
    )
    page = b.new_page(viewport={"width": 390, "height": 844})
    page.on("pageerror", lambda e: print(str(e), flush=True))
    page.goto(os.environ.get("RETRYTOLL_URL", "http://127.0.0.1:8765"))
    page.set_default_timeout(45000)
    page.locator("#pause").click()
    assert page.locator("#state").inner_text() == "Paused"
    page.locator("#approve").click()
    assert page.locator("#spent").text_content() == "5,000"
    page.locator("#reset").click()
    page.get_by_text("Try a repair", exact=False).click()
    page.locator("#cap").fill("6000")
    page.locator("#start").click()
    page.locator("[data-act=leave]").click()
    page.get_by_text("1 awaiting approval · 0 interrupted", exact=True).wait_for()
    page.locator("#history").select_option(index=1)
    page.locator("[data-act=approve]").click()
    page.locator("[data-act=patch]").wait_for()
    page.reload()
    page.locator("[data-act=patch]").wait_for()
    original = page.url
    page.get_by_text("Payments",exact=True).click()
    page.get_by_text("Interrupted hold",exact=True).click()
    page.get_by_text("At approval",exact=True).click()
    page.locator("#back").click()
    assert page.url == original
    page.locator("[data-act=patch]").wait_for()
    for action in ("report", "patch"):
        with page.expect_download() as d:
            page.locator("[data-act=" + action + "]").click()
        raw = d.value.path().read_text()
        if action == "report":
            report = json.loads(raw)
            assert report["paid"] == 5000 and len(report["receipts"]) == 5
            print(report["mode"], report["id"], report["status"], flush=True)
        else:
            assert "50" in raw
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.set_viewport_size({"width": 1200, "height": 900})
    if os.getenv("SCREENSHOT"):
        page.screenshot(path=os.environ["SCREENSHOT"])
    page.locator("#history").select_option(index=0)
    page.locator("#cap").fill("2000")
    page.locator("#start").click()
    page.get_by_text("Budget reached", exact=True).wait_for()
    print("cap passed")
    b.close()
