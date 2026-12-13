import unittest
from unittest.mock import patch
from coder import BASE, verify
from verifier import SUITE, serve, report, invoke


class VerifierTests(unittest.TestCase):
    def test_oracle_agreement(self):
        for expr in (BASE, "(n*(100-p)+50)//100", "0", "100*(100-p)//100"):
            self.assertEqual(report(expr), verify(expr))

    @patch("verifier.rpc")
    def test_hold(self, rpc):
        req = dict(expression=BASE, hash="h", suite=SUITE)
        for status, price in [("Paid", 1000), ("Cancelled", 1000), ("Received", 999)]:
            rpc.return_value = dict(status=status, invoice=dict(amount=hex(price)))
            with self.assertRaises(ValueError):
                serve(req)
        rpc.return_value = dict(status="Received", invoice=dict(amount="0x3e8"))
        self.assertEqual(serve(req)["result"], verify(BASE))
        rpc.assert_called_with(3, "get_invoice", payment_hash="h")

    @patch("verifier.subprocess.run")
    def test_wrong_binding(self, run):
        run.return_value.stdout = '{"hash":"another","result":{}}'
        with self.assertRaises(ValueError):
            invoke("h", BASE)
