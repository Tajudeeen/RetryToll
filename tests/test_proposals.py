from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from api.proposals import check
from sdk.retrytoll import Stopped

BUG = "n*(100-p)//100"
FIX = "(n*(100-p)+50)//100"


class Proposals(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_duplicate_and_bound_review(self):
        self.assertEqual(check(self.folder, BUG)["spent"], 1000)
        self.assertEqual(check(self.folder, "(n * (100-p)) // 100")["status"], "cached")
        check(self.folder, "n-n*p//100")
        self.assertEqual(check(self.folder, FIX)["reason"], "Operator approval required")
        self.assertEqual(check(self.folder, "n", approve=True)["status"], "stopped")
        self.assertEqual(check(self.folder, FIX, approve=True)["failed"], 0)
        self.assertEqual(check(self.folder, FIX)["spent"], 3000)

    def test_rejects_code_and_early_approval(self):
        for expr in ["open('x')", "n//p", "n**100", "n " * 100]:
            with self.assertRaises(ValueError):
                check(self.folder, expr)
        self.assertEqual(check(self.folder, FIX, approve=True)["spent"], 0)
        self.assertEqual(check(self.folder, FIX)["failed"], 0)
        with self.assertRaises(Stopped):
            check(self.folder, BUG)
        with self.assertRaises(ValueError):
            check(self.folder, FIX, devnet=True)

    @patch("api.proposals.purchase", side_effect=Stopped("Unknown payment"))
    def test_no_retry_after_uncertain_payment(self, purchase):
        for expr in [BUG, BUG, FIX]:
            self.assertEqual(check(self.folder, expr, devnet=True)["held"], 1000)
        purchase.assert_called_once()
