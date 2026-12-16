import csv
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import uuid

import checkout_bench
from api.project_fiber import run, receipt, validate


class ProjectFiberTests(TestCase):
    def setUp(self):
        self.request = dict(format="retrytoll-fiber-1",cap=3000,
                            **{k:str(uuid.uuid4()) for k in ("project","task","operation")})
        self.capture = json.loads(Path("evidence/agent-fiber.json").read_text())

    def test_exact_cap_and_payload(self):
        for delta in [dict(cap=2999),dict(cap=3000.0),dict(operation="../file"),dict(code="x")]:
            with self.assertRaises(ValueError):
                validate(dict(self.request,**delta))

    def test_single_use_and_reconciliation(self):
        with TemporaryDirectory() as root:
            def fixture(path,scripted,record_stop):
                self.assertFalse(scripted)
                self.assertTrue(record_stop)
                return self.capture
            result = json.loads(run(self.request,Path(root),fixture).read_text())
            self.assertEqual(result["request"],self.request)
            self.assertEqual(result["state"],"passed")
            with self.assertRaises(FileExistsError):
                run(self.request,Path(root),self.fail)
            self.capture["after"]["receiver"] -= 1
            with self.assertRaises(ValueError):
                receipt(self.request,self.capture)

    def test_uncertain_job_does_not_retry(self):
        def timeout(*args,**kwargs):
            raise TimeoutError
        with TemporaryDirectory() as root:
            with self.assertRaises(TimeoutError):
                run(self.request,Path(root),timeout)
            with self.assertRaises(FileExistsError):
                run(self.request,Path(root),self.fail)

    def test_stop_needs_two_matching_payments(self):
        d = self.capture
        d.update(stopped=True,after=deepcopy(d["paused"]),receipts=d["receipts"][:2],completion=None)
        self.assertEqual(receipt(self.request,d)["state"],"stopped")
        d["receipts"][1]["hash"]=d["receipts"][0]["hash"]
        with self.assertRaises(ValueError):
            receipt(self.request,d)

    def test_frozen_results(self):
        observed=checkout_bench.evaluate()
        self.assertEqual(len(observed),150)
        with open("benchmark/results.csv") as f:
            self.assertEqual(list(csv.DictReader(f)),[{k:str(v) for k,v in row.items()} for row in observed])

    def test_browser_devnet_evidence(self):
        pair=json.loads(Path("evidence/project-fiber.json").read_text())
        approval,rejection=pair
        self.assertEqual(approval["capture"]["after"],rejection["capture"]["before"])
        self.assertEqual(len({r["receipt"]["request"]["project"] for r in pair}),1)
        for key in ("task","operation"):
            self.assertEqual(len({r["receipt"]["request"][key] for r in pair}),2)
        hashes=[]
        for item,expected in zip(pair,["passed","stopped"]):
            result=item["receipt"]
            self.assertEqual(result["state"],expected)
            self.assertEqual(receipt(result["request"],item["capture"]),result)
            hashes.extend(p["hash"] for p in result["payments"])
        self.assertEqual(len(set(hashes)),5)
