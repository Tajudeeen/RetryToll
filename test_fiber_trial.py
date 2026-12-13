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
