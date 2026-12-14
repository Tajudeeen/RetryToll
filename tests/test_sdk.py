from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from sdk.retrytoll import Task, Stopped


class PolicyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "tasks.db"

    def task(self, cap=300):
        return Task(self.path, "workflow", cap=cap, max_calls=3, review_after=2)

    def test_cache_and_binding(self):
        with self.task() as task:
            task.call("a", "check", 1, 100, str)
        with self.task() as task:
            self.assertEqual(task.call("a", "check", 1, 100, self.fail), "1")
            for tool, data, price in [("x", 1, 100), ("check", 2, 100), ("check", 1, 10)]:
                with self.assertRaises(Stopped):
                    task.call("a", tool, data, price, self.fail)
        with self.assertRaises(ValueError):
            self.task(400)

    def test_approval_and_limit(self):
        with self.task() as task:
            for i in "ab":
                task.call(i,"check",1,50,str)
            with self.assertRaisesRegex(Stopped, "approval"):
                task.call("c","check",1,50,self.fail,approved="yes")
            task.call("c","check",1,50,str,approved=True)
            with self.assertRaisesRegex(Stopped,"limit"):
                task.call("d","check",1,50,self.fail,approved=True)
            self.assertEqual(task.report()["available"],150)

    def test_uncertain(self):
        with self.task() as task:
            with self.assertRaises(ZeroDivisionError):
                task.call("a","check",0,100,lambda n: 1/n)
        with self.task() as task:
            self.assertEqual(task.report()["held"],100)
            with self.assertRaises(Stopped):
                task.call("b","check",1,100,self.fail)
            task.reconcile("a",charged=True)
            with self.assertRaises(Stopped):
                task.call("a","check",0,100,self.fail)
            with self.assertRaisesRegex(Stopped,"Budget"):
                task.call("b","check",1,201,self.fail,approved=True)
            self.assertEqual(task.report()["available"],200)

    def test_race(self):
        with self.task():
            pass
        def run(i):
            with self.task() as task:
                try:
                    task.call(str(i),"check",i,200,str)
                    return 1
                except Stopped:
                    return 0
        with ThreadPoolExecutor(5) as workers:
            self.assertEqual(sum(workers.map(run, range(10))),1)

    def test_bad_cost(self):
        with self.task() as task:
            for price in (0, -1, True, 0.2, 2**60):
                with self.assertRaises(ValueError):
                    task.call("a","check",1,price,self.fail)

    def test_pending_quote_cannot_change_after_restart(self):
        with self.task() as job:
            for operation in ("a", "b"):
                job.call(operation, "check", 1, 50, str)
            with self.assertRaises(Stopped):
                job.call("c", "check", 2, 100, self.fail, require_request=True)
        with self.task() as job:
            for provider, price in [("check", 101), ("other", 100)]:
                with self.assertRaisesRegex(Stopped, "match"):
                    job.call("c", provider, 2, price, self.fail, approved=True, require_request=True)
            self.assertEqual(job.report()["spent"], 100)
            self.assertEqual(job.call("c", "check", 2, 100, str, approved=True, require_request=True), "2")
            self.assertEqual(job.report()["spent"], 200)
