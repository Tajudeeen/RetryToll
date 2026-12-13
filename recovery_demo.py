"""Run only inside dev.sh. Kill a child after settlement and replay its job."""

import os
import tempfile
from coordinator import Coordinator
from bench import run

with tempfile.TemporaryDirectory() as tmp:
    path = tmp + "/job.sqlite"
    child = os.fork()
    if child == 0:

        class Crash(Coordinator):
            def reconcile(self, key):
                os._exit(42)

        run([1, 2, 3], True, 6000, live=Crash(path, 6000))
        os._exit(1)
    assert os.waitpid(child, 0)[1] == 42 << 8
    job = Coordinator(path, 6000)
    (original,) = job.db.execute("SELECT hash FROM payments").fetchone()
    print("Interrupted after settlement", original)
    result = run([1, 2, 3], True, 6000, live=job)
    assert result["status"] == "passed" and result["events"][0]["2"] == original
    assert result == run([1, 2, 3], True, 6000, live=Coordinator(path, 6000))
    assert job.db.execute(
        "SELECT count(*),sum(amount) FROM ops WHERE state='paid'"
    ).fetchone() == (6, 6000)
    print("Recovered and replayed. Six paid operations, 6000 shannons.")
