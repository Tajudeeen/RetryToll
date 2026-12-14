import unittest
from unittest.mock import patch
from coordinator import Coordinator, Blocked


class PaymentTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("funding.inspect_channel"))
        self.job = Coordinator(":memory:", 1000)

    @patch("coordinator.rpc", side_effect=TimeoutError)
    def test_uncertainty(self, rpc):
        with self.assertRaises(TimeoutError):
            self.job.purchase_once("one", 2, lambda: 1, 500)
        with self.assertRaises(Blocked):
            self.job.purchase_once("two", 3, lambda: 1, 500)
        with self.assertRaises(TimeoutError):
            self.job.purchase_once("one", 2, lambda: 1, 500)
        self.assertEqual(
            [c.args[1] for c in rpc.call_args_list], ["new_invoice", "get_invoice"]
        )

    @patch("coordinator.wait")
    @patch("coordinator.rpc")
    def test_cancel(self, rpc, wait):
        rpc.side_effect = [
            dict(invoice_address="test"),
            {},
            {},
            dict(status="Cancelled"),
            dict(status="Failed"),
        ]
        with self.assertRaises(Blocked):
            self.job.purchase_once("one", 2, lambda: None)
        self.assertTrue(self.job.reserve("next", 1000))

    @patch("coordinator.wait")
    @patch("coordinator.rpc")
    def test_cache(self, rpc, wait):
        rpc.side_effect = [
            dict(invoice_address="test"),
            {},
            {},
            dict(status="Paid"),
            dict(status="Success", fee="0x0"),
        ]
        x = self.job.purchase_once("one", 2, lambda: "report")
        self.assertEqual(x, self.job.purchase_once("one", 2, self.fail))
        with self.assertRaises(Blocked):
            self.job.purchase_once("one", 3, self.fail)
        self.assertEqual(rpc.call_count, 5)

    @patch("coordinator.wait")
    @patch("coordinator.rpc")
    def test_resume_saved_delivery(self,rpc,wait):
        rpc.side_effect=[dict(invoice_address="test"),{},TimeoutError()]
        with self.assertRaises(TimeoutError):
            self.job.purchase_once("verify",3,lambda:{"ok":True})
        original=self.job.db.execute("select hash from payments").fetchone()[0]
        rpc.side_effect=[dict(status="Received",invoice={"amount":"0x3e8"}),
                         dict(status="Inflight"),{},dict(status="Paid"),
                         dict(status="Success",fee="0x0")]
        self.assertEqual(self.job.purchase_once("verify",3,self.fail),(original,{"ok":True}))
        self.assertEqual(self.job.db.execute("select count(*) from settlement_keys").fetchone()[0],0)
        self.assertEqual(sum(c.args[1]=="send_payment" for c in rpc.call_args_list),1)

    @patch("coordinator.wait")
    @patch("coordinator.rpc")
    def test_changed_delivery_stays_blocked(self,rpc,wait):
        rpc.side_effect=[dict(invoice_address="test"),{},TimeoutError()]
        with self.assertRaises(TimeoutError):
            self.job.purchase_once("verify",3,lambda:{"ok":True})
        self.job.db.execute("update payments set output='{}'")
        rpc.side_effect=[dict(status="Received",invoice={"amount":"0x3e8"}),dict(status="Inflight")]
        with self.assertRaises(Blocked):
            self.job.reconcile("verify")
        self.assertFalse(self.job.reserve("next",1000))
