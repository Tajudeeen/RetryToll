import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from api.fiber_trial import LabService, POLICY, recover_trial
from sdk.retrytoll import Task, Stopped
from coordinator import Blocked
from coder import verify


class LabAccounting(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.agent = LabService(self.root/"agent.sqlite", "x"*64)
        self.agent.authorized = "test"
        with self.agent.connection() as db:
            db.execute("INSERT INTO policies VALUES(?,?,?)",("test",json.dumps(POLICY),"disabled"))
        self.gate = self.enterContext(Task(self.agent.path,"test",cap=3000,
            max_calls=3,review_after=2,unit=self.agent.unit))
        self.enterContext(patch("funding.inspect_channel"))
        self.enterContext(patch("coordinator.wait"))
        self.rpc = self.enterContext(patch("coordinator.rpc"))
        self.verifier = self.enterContext(patch("verifier.invoke"))

    def dispatch(self,mode):
        return self.gate.call(mode,"checkout-v1",mode,1000,
                              lambda m:self.agent.check_mode("test",m,POLICY))

    def test_confirmed_cancellation_releases_both_ledgers(self):
        self.rpc.side_effect = [dict(invoice_address="test"),{},{},
                                dict(status="Cancelled"),dict(status="Failed")]
        self.verifier.side_effect = ValueError()
        with self.assertRaisesRegex(Stopped,"released"):
            self.dispatch("down")
        self.assertEqual(self.gate.report()["held"],0)
        self.assertEqual(self.gate.report()["available"],3000)
        with sqlite3.connect(self.root/"fiber.sqlite") as db:
            self.assertEqual(db.execute("SELECT state FROM ops").fetchone()[0],"cancelled")
        self.rpc.side_effect=[dict(invoice_address="next"),{},{},
                              dict(status="Paid"),dict(status="Success",fee="0x0")]
        self.verifier.side_effect=lambda h,expr:verify(expr)
        self.dispatch("up")
        self.assertEqual(self.gate.report()["spent"],1000)

    def test_ambiguous_stays_held_until_original_settles(self):
        self.verifier.side_effect=lambda h,expr:verify(expr)
        self.rpc.side_effect=[dict(invoice_address="test"),{},TimeoutError()]
        with self.assertRaises(Stopped):
            self.dispatch("down")
        with self.assertRaises(Stopped):
            self.dispatch("up")
        self.rpc.side_effect=[dict(status="Received",invoice={"amount":"0x3e8"}),dict(status="Created")]
        with self.assertRaises(Blocked):
            recover_trial(self.root)
        self.assertEqual(self.gate.report()["held"],1000)
        self.rpc.side_effect=[dict(status="Received",invoice={"amount":"0x3e8"}),
                              dict(status="Inflight"),{},dict(status="Paid"),
                              dict(status="Success",fee="0x0")]
        report=recover_trial(self.root)
        self.assertEqual(report["held"],0)
        self.assertEqual(report["spent"],1000)
        self.assertEqual(self.dispatch("down")["failed"],500)
        self.assertEqual(report,recover_trial(self.root))
        self.assertEqual(sum(c.args[1]=="send_payment" for c in self.rpc.call_args_list),1)
