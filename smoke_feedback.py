"""Exercise the production-only consent flow against local fixtures, never the public survey."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

origin = "https://retrytoll.vercel.app"
sent = []


def intercept(route):
    request = route.request
    if request.url == origin + "/trial/":
        return route.fulfill(body=Path("dist/trial/index.html").read_text(), content_type="text/html")
    if request.url == origin + "/backend/v1/feedback":
        sent.append(request.post_data_json)
        return route.fulfill(status=201, json={"recorded": True})
    return route.abort()


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 360, "height": 800}, service_workers="block")
    page.set_default_timeout(5000)
    page.route("**/*", intercept)
    page.goto(origin + "/trial/#no-match")
    page.click("#execute")
    assert "cannot fix" in page.inner_text("#signalText")
    assert page.inner_text("#status")=="Invalid target"
    page.click("#research summary")
    answers = dict(role="agency", overrun="no", intent="current")
    for name, value in answers.items():
        page.select_option("#"+name, value=value)
    assert not sent
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.click("#sendFeedback")
    page.locator("#feedback").wait_for(state="hidden")
    assert sent == [answers]
    def project_page(route):
        return route.fulfill(body=Path('dist/projects/index.html').read_text(),content_type='text/html')

    page.route(origin+'/projects/',project_page)
    page.goto(origin+'/projects/')
    assert page.is_hidden('#research')
    page.get_by_role('button',name='Stop here').click()
    page.click('#research summary')
    for name,value in answers.items():
        page.select_option('#'+name,value=value)
    assert len(sent)==1
    page.click('#sendFeedback')
    page.locator('#feedback').wait_for(state='hidden')
    assert sent==[answers, answers]
    browser.close()
