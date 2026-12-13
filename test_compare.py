import unittest

from compare import automatic, check_log, compare, recording


class Comparison(unittest.TestCase):
    def test_evidence_and_control(self):
        self.assertEqual(compare(), {
            "automatic": ("passed", 6000),
            "automatic with cache": ("passed", 5000),
            "paused": ("paused", 3000),
            "repaired": ("passed", 5000),
        })

    def test_same_cap_rule(self):
        self.assertEqual(automatic(recording, True, 4999), ("budget", 3000))
        self.assertEqual(automatic(recording, False, 5000), ("budget", 4000))

    def test_duplicate_or_wrong_provider(self):
        h = "0x" + "ab" * 32
        row = (2, h, 1000, "paid")
        line = f"2 {h} 1000 Paid / Success"
        with self.assertRaises(ValueError):
            check_log([row, row], [line, line])
        with self.assertRaises(ValueError):
            check_log([row], [f"3 {h} 1000 Paid / Success"])
