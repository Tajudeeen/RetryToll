"""Exercise the static export, route contract and release allowlist."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest


class DeploymentTests(unittest.TestCase):
    def test_public_files(self):
        config = tomllib.loads(Path("netlify.toml").read_text())
        self.assertEqual(config["build"]["command"], "python export_demo.py dist")
        self.assertEqual(config["build"]["publish"], "dist")
        self.assertEqual(config["redirects"][0]["from"], "/demo.mp4")
        with tempfile.TemporaryDirectory() as root:
            subprocess.run([sys.executable, "export_demo.py", root], check=True)
            dest = Path(root)
            self.assertEqual({str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file()},
                             {"index.html", "projects/index.html", "workspace/index.html", "payments/index.html",
                              "trial/index.html", "tasks/index.html", "retrytoll.svg", "settlement.json"})
            for file in dest.rglob("*.html"):
                self.assertNotIn("RETRYTOLL_OPERATOR_TOKEN", file.read_text())
                self.assertNotIn('fetch("/jobs"', file.read_text())
            self.assertEqual(json.loads((dest/"settlement.json").read_text()),
                             json.loads(Path("evidence/settlement.json").read_text()))

    def test_backend_image(self):
        config = tomllib.loads(Path("railway.toml").read_text())
        self.assertEqual(config["deploy"]["healthcheckPath"], "/health")
        self.assertEqual(config["deploy"]["numReplicas"], 1)
        contents = Path(config["build"]["dockerfilePath"]).read_text().splitlines()
        sources = {s.split()[1] for s in contents if s.startswith("COPY ")}
        self.assertEqual(sources, {"api/requirements.txt", "api/service.py", "sdk/retrytoll.py"})
        self.assertIn("api.service:create_app()", json.loads(contents[-1][4:])[-1])

    def test_vercel_static_release(self):
        config=json.loads(Path("vercel.json").read_text())
        self.assertEqual(config["buildCommand"],"python3 export_demo.py dist")
        self.assertEqual(config["outputDirectory"],"dist")
        redirect=config["redirects"][0]
        self.assertEqual(redirect["source"],"/demo.mp4")
        self.assertFalse(redirect["permanent"])
        self.assertTrue(redirect["destination"].startswith("https://retrytoll.sharpcucumber512.chatgpt.site/"))
        headers={h["key"]:h["value"] for h in config["headers"][0]["headers"]}
        expected=tomllib.loads(Path("netlify.toml").read_text())["headers"][0]["values"]
        expected["Content-Security-Policy"]=expected["Content-Security-Policy"].replace("connect-src 'none'", "connect-src 'self'")
        self.assertEqual(headers,expected)
        self.assertEqual(config["rewrites"], [
            {"source":"/backend/"+path,"destination":"https://retrytoll-api-production.up.railway.app/"+path}
            for path in ("health","v1/preview","v1/feedback")])
        from pages import payments
        self.assertIn('href="'+redirect["destination"]+'"',payments(hosted=True))
