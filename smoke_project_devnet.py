"""Opt-in browser -> local development payments -> browser test. No production endpoints."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import sys
from playwright.sync_api import sync_playwright
from api.project_fiber import ROOT, receipt


def main():
    if sys.argv[1:] != ["--devnet"]:
        raise SystemExit("Pass --devnet only inside the isolated development lab")
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        page = browser.new_page(viewport={"width":1280,"height":920})
        page.route("**/*",lambda route:route.fulfill(body=Path("dist/projects/index.html").read_text(),
                   content_type="text/html") if route.request.url=="http://127.0.0.1/projects/" else route.abort())
        page.goto("http://127.0.0.1/projects/")
        def form(**fields):
            for name, value in fields.items():
                page.fill(f'#form [name="{name}"]', value)
            page.click("#submit")
            page.wait_for_selector("#modal",state="hidden")
        page.click("#new")
        form(name="Devnet test",value="500",other="200",budget="50")
        for decision, amount in [("approve",3000),("reject",2000)]:
            page.click("#add")
            form(name="Checkout "+decision,limit="10")
            with page.expect_download() as job:
                page.get_by_text("Create devnet request",exact=True).click()
            request_file = Path(tmp)/"fiber-request.json"
            job.value.save_as(request_file)
            request=json.loads(request_file.read_text())
            subprocess.run([sys.executable,"-m","api.project_fiber",str(request_file),"--devnet"],
                           input=decision+"\n",text=True,check=True,timeout=240)
            folder=ROOT/request["operation"]
            capture=json.loads((folder/"capture.json").read_text())
            page.set_input_files("#fiberFile",folder/"fiber-receipt.json")
            page.get_by_text("Imported local file",exact=False).wait_for(timeout=5000)
            with page.expect_download() as report:
                page.click("#export")
            data=json.loads(report.value.path().read_text())
            linked=data["project"]["tasks"][-1]["fiber"]
            assert linked["request"]==request and linked["payments"]==receipt(request,capture)["payments"]
            assert sum(r["amount"] for r in linked["payments"])==amount
            assert data["summary"]["paid"]==0 and data["summary"]["profit"]==300000000
            print(f"{decision}: confirmed {amount} dev shannons in exported project")
        browser.close()


if __name__=="__main__":
    main()
