from ledger import Ledger
import tempfile, unittest, concurrent.futures


class Checks(unittest.TestCase):
    def test_race(self):
        with tempfile.TemporaryDirectory() as d:
            path = d + "/job"
            l = Ledger(path, 10)
            with concurrent.futures.ThreadPoolExecutor(6) as pool:
                results = list(
                    pool.map(lambda k: Ledger(path, 10).reserve(str(k), 5), range(12))
                )
            self.assertEqual(sum(results), 2)
            self.assertFalse(l.reserve("extra", 1))

    def test_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            path = d + "/job"
            l = Ledger(path, 10)
            self.assertTrue(l.reserve("step", 6))
            self.assertTrue(l.resolve("step", "unknown"))
            l = Ledger(path, 10)
            self.assertFalse(l.reserve("next", 1))
            self.assertTrue(l.resolve("step", "cancelled"))
            self.assertTrue(l.reserve("next", 10))
            self.assertTrue(l.resolve("next", "paid"))
            self.assertFalse(l.resolve("next", "cancelled"))
            self.assertFalse(l.reserve("next", 10))
            self.assertFalse(l.reserve("other", 1))
            with self.assertRaises(ValueError):
                Ledger(path, 11)
