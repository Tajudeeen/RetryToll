import unittest
import sqlite3
from review import review


class Fixture:
    def __init__(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.cache = {}

    def purchase_once(self, key, provider, work):
        if key not in self.cache:
            self.cache[key] = (key, work())
        return self.cache[key]


class ReviewTests(unittest.TestCase):
    def test_pause_resume_and_replay(self):
        job = Fixture()
        paused = review(job, 4000, lambda _: "")
        self.assertEqual((paused["status"], paused["spent"]), ("paused", 2000))
        self.assertEqual(len(job.cache), 2)
        done = review(job, 4000, lambda _: "y")
        self.assertEqual((done["status"], done["spent"]), ("passed", 4000))
        self.assertEqual(len(job.cache), 4)
        self.assertEqual(done, review(job, 4000, self.fail))

    def test_too_little_for_repair(self):
        self.assertEqual(review(Fixture(), 3999, self.fail)["status"], "paused")
