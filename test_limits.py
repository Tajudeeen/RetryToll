"""Boundary sweep with the recorded proposals, real verifier and simulated money."""
import unittest
from pathlib import Path
import tempfile
from unittest.mock import patch
from workspace import Replay
from agent import repair


class Boundary(unittest.TestCase):
    @patch('workspace.time.sleep')
    @patch('builtins.print')
    def test_spending_thresholds(self, *_):
        for cap, status, paid in [
            (1999,'budget',0),(2000,'budget',2000),(3999,'budget',2000),
            (4000,'budget',3000),(4999,'budget',3000),(5000,'passed',5000),
            (5001,'passed',5000),(6000,'passed',5000)
        ]:
            with self.subTest(cap=cap), tempfile.TemporaryDirectory() as d:
                path = Path(d)/'job.sqlite'
                first = repair(Replay(path,cap),ask=lambda _: 'n')
                if cap>=5000:
                    self.assertEqual((first['status'],first['paid']),('paused',3000))
                second = repair(Replay(path,cap),ask=lambda _: 'y')
                self.assertEqual((second['status'],second['paid']),(status,paid))
                self.assertLessEqual(paid,cap)
                self.assertEqual(second,repair(Replay(path,cap),ask=self.fail))
