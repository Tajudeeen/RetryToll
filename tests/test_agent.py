import tempfile
import unittest
from unittest.mock import patch

from agent import repair
from coder import formula, verify, BASE
from coordinator import Coordinator


class AgentTests(unittest.TestCase):
    def test_limits(self):
        for bad in [
            "n**2",
            "p / 2",
            "n//p",
            "n//0",
            "n+10001",
            "(n",
            "n.test",
            "p(n)",
            "n" * 121,
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                formula(bad)

    def test_oracle(self):
        self.assertGreater(verify(BASE)["failed"], 0)
        self.assertEqual(verify("(n*(100-p)+50)//100")["failed"], 0)

    def test_no_money(self):
        self.assertEqual(
            repair(Coordinator(":memory:", 1999), self.fail, self.fail)["status"],
            "budget",
        )

    @patch("coordinator.wait")
    @patch("coordinator.rpc")
    def test_resume(self, rpc, wait):
        self.enterContext(patch("funding.inspect_channel"))
        self.enterContext(patch("verifier.invoke", side_effect=lambda h, x: verify(x)))
        def reply(i, method, **kwargs):
            return {
                "new_invoice": dict(invoice_address="fixture"),
                "get_invoice": dict(status="Paid"),
                "get_payment": dict(status="Success", fee="0x0"),
            }.get(method, {})

        rpc.side_effect = reply
        with tempfile.TemporaryDirectory() as folder:

            def job():
                return Coordinator(folder + "/agent.sqlite", 5000)

            paused = repair(job(), lambda _: "n", lambda _: BASE)
            self.assertEqual((paused["status"], paused["paid"]), ("paused", 3000))
            done = repair(job(), lambda _: "y", lambda _: "50")
            self.assertEqual((done["status"], done["paid"]), ("passed", 5000))
            self.assertEqual(repair(job(), self.fail, self.fail), done)
            self.assertEqual(
                sum(c.args[1] == "send_payment" for c in rpc.call_args_list), 5
            )
