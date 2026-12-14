import unittest
from unittest.mock import patch

from coordinator import Coordinator, Blocked
from recover_hold import recover


class Recovery(unittest.TestCase):
    def setUp(self):
        self.job = Coordinator(":memory:", 2000)
        self.db = self.job.db
        self.db.execute("INSERT INTO ops VALUES('a',1000,'unknown')")
        self.db.execute("INSERT INTO payments VALUES('a',2,'h',NULL)")
        self.received = dict(status="Received", invoice=dict(amount="0x3e8"))

    @patch("recover_hold.wait", side_effect=TimeoutError)
    @patch("recover_hold.rpc")
    def test_timeout_after_cancel_then_restart(self, rpc, wait):
        rpc.side_effect = [self.received, {}, dict(self.received, status="Cancelled"),
                           dict(status="Cancelled")]
        with self.assertRaises(TimeoutError):
            recover(self.db, "h")
        self.assertFalse(self.job.reserve("next", 1000))
        wait.side_effect = None
        wait.return_value = dict(status="Failed")
        self.assertEqual(recover(self.db, "h")["released"], 1000)
        self.assertTrue(self.job.reserve("next", 2000))
        with self.assertRaises(Blocked):
            recover(self.db, "h")
        self.assertEqual([c.args[1] for c in rpc.call_args_list].count("cancel_invoice"), 1)

    @patch("recover_hold.rpc")
    def test_no_cancel_after_delivery_or_wrong_amount(self, rpc):
        rpc.return_value = dict(self.received, invoice=dict(amount="0x1"))
        with self.assertRaises(Blocked):
            recover(self.db, "h")
        self.db.execute("UPDATE payments SET output='{}'")
        with self.assertRaises(Blocked):
            recover(self.db, "h")
        self.assertEqual(rpc.call_count, 1)
        self.assertFalse(self.job.reserve("next", 1000))
