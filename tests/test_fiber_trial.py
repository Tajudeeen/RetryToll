import json
from pathlib import Path
import unittest

from api.fiber_audit import audit


class TrialAudit(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(Path("evidence/agent-fiber.json").read_text())

    def test_evidence(self):
        self.assertIn("3,000",audit(self.record))

    def test_extra_debit(self):
        self.record["after"]["payer"] -= 1
        with self.assertRaises(ValueError):
            audit(self.record)

    def test_wrong_approval(self):
        self.record["completion"]["report"]["calls"][2]["decision"] = "automatic"
        with self.assertRaises(ValueError):
            audit(self.record)

    def test_wrong_result(self):
        self.record["receipts"][0]["failed"] = 0
        with self.assertRaises(ValueError):
            audit(self.record)

    def test_inconsistent_policy(self):
        for field,value in [("max_calls",1),("review_after",3)]:
            for stage in ("review","completion"):
                self.record[stage]["report"][field]=value
            with self.assertRaises(ValueError):
                audit(self.record)
            self.setUp()

    def test_operation_binding(self):
        from copy import deepcopy
        for key,value in [("tool","other"),("digest","0"*64),("started",0),
                          ("payment",self.record["receipts"][0]["hash"])]:
            record=deepcopy(self.record)
            record["completion"]["report"]["calls"][2][key]=value
            with self.assertRaises(ValueError):
                audit(record)

    def test_recovery(self):
        from api.fiber_audit import audit_recovery
        data=json.loads(Path("evidence/agent-recovery.json").read_text())
        audit_recovery(data)
        data["report"]["held"]=1000
        with self.assertRaises(ValueError):
            audit_recovery(data)
