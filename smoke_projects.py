"""Exercise the project decision and receipt import without contacting a provider."""
import json
import os
from playwright.sync_api import sync_playwright


def submit(**fields):
    for name, value in fields.items():
        page.fill(f'#form [name="{name}"]', value)
    page.click('#submit')
    page.wait_for_selector('#modal', state='hidden')


def action(name):
    return page.get_by_role('button', name=name, exact=True)


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM"), args=["--no-sandbox"])
    for width in [1360, 360]:
        page = browser.new_page(viewport=dict(width=width, height=920))
        page.set_default_timeout(4500)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(os.getenv("RETRYTOLL_URL", "http://127.0.0.1:8765"))
        page.get_by_text("Check a checkout fix with Fiber receipts", exact=False).click()
        page.wait_for_selector("#fiber")
        assert "Payment integration" in page.inner_text("#fiber")
        page.goto(os.getenv("RETRYTOLL_URL", "http://127.0.0.1:8765"))
        page.get_by_text("Review a $500 job").click()
        page.wait_for_selector('#taskName')
        assert '$268.00' in page.inner_text('#totals')
        assert '$263.50' in page.inner_text('#detail')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if os.getenv('CAPTURE'):
            page.screenshot(path=f'/tmp/project{width}.png')
        action('Replay two reports').click()
        assert '2,000 / 3,000' in page.inner_text('#fiber')
        action('Stop replay').click()
        assert '1,000 unspent' in page.inner_text('#fiber')
        action('Restart replay').click()
        action('Replay two reports').click()
        action('Replay approval').click()
        page.get_by_text('All 1,111 tests passed', exact=False).wait_for()
        assert '$32.00' in page.inner_text('#totals')
        assert 'Before: 94¢ · Fixed: 95¢' in page.inner_text('#fiber')
        page.get_by_label('Price in cents').fill('109')
        assert 'Before: 98¢ · Fixed: 98¢' in page.inner_text('#fiber')
        page.get_by_label('Discount (%)').fill('101')
        assert 'Enter whole cents' in page.inner_text('#fiber')
        with page.expect_download() as download:
            page.get_by_text('Download checkout.py', exact=False).click()
        assert 'return (n * (100 - p) + 50) // 100' in download.value.path().read_text()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        action('Stop here').click()
        action('Reopen task').wait_for()
        assert '$32.00' in page.inner_text('#totals')
        action('Reset sample').click()
        action('Simulate approval').click()
        page.get_by_text('$36.50', exact=True).wait_for()
        page.click('#new')
        submit(name='Pilot', value='100', other='25', budget='5')
        page.click('#add')
        submit(name='Checkout', limit='1')
        with page.expect_download() as job:
            action('Create devnet request').click()
        request = json.loads(job.value.path().read_text())
        from api.project_fiber import receipt
        from pathlib import Path
        capture = json.loads(Path('evidence/agent-fiber.json').read_text())
        def send_fiber():
            data = receipt(request,capture)
            page.set_input_files('#fiberFile',dict(name='test.json',mimeType='application/json',
                                                  buffer=json.dumps(data).encode()))
        send_fiber()
        page.locator('#fiberMessage').get_by_text('Receipt mismatched',exact=False).wait_for()
        for i,r in enumerate(capture['receipts']):
            new='0x'+str(i+1)*64
            r['hash']=new
            capture['completion']['report']['calls'][i]['payment']=new
            if i<2:
                capture['review']['report']['calls'][i]['payment']=new
            else:
                capture['completion']['result']['payment']=new
        send_fiber()
        page.get_by_text('All 1,111 tests passed',exact=False).wait_for()
        page.reload()
        assert '3,000 / 3,000' in page.inner_text('#fiber')
        with page.expect_download() as report:
            page.click('#export')
        exported=json.loads(report.value.path().read_text())
        assert len(exported['project']['tasks'][0]['fiber']['payments'])==3
        assert exported['summary']['paid']==0
        action('Log charge').click()
        submit(cost='0.75', outcome='Timeout')
        action('Plan next call').click()
        submit(model='demo/test', amount='0.26')
        assert action('Approve & download').is_disabled()
        action('Change estimate').click()
        submit(model='demo/test', amount='0.2')
        with page.expect_download() as dl:
            action('Approve & download').click()
        allowance = json.loads(dl.value.path().read_text())
        assert allowance['estimate'] == 200000
        page.reload()
        assert page.inner_text('#heading') == 'Pilot'
        assert '$4.05' in page.inner_text('#totals')

        def upload(data):
            page.set_input_files('#file', dict(name='receipt.json', mimeType='application/json',
                                               buffer=json.dumps(data).encode()))

        receipt = dict(allowance, format='retrytoll-receipt-1', generation='gen-test', cost=100000)
        upload(dict(receipt, model='wrong/model'))
        page.get_by_text('Receipt invalid', exact=False).wait_for()
        assert '$4.05' in page.inner_text('#totals')
        upload(receipt)
        action('Plan next call').wait_for()
        assert '$4.15' in page.inner_text('#totals')
        action('Plan next call').click()
        submit(model='demo/test', amount='0.15')
        with page.expect_download() as dl:
            action('Approve & download').click()
        second = json.loads(dl.value.path().read_text())
        upload(dict(receipt, operation=second['operation'], estimate=150000))
        page.get_by_text('Receipt invalid', exact=False).wait_for()
        upload(dict(receipt, operation=second['operation'], estimate=150000, generation='gen-2', cost=160000))
        page.get_by_text('Task over budget', exact=False).wait_for()
        assert action('Plan next call').is_disabled()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert not errors, errors
        page.close()
    browser.close()
