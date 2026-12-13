"""Use a real Python compiler in an isolated subprocess. Never execute the input."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from retrytoll import Task, Stopped


def check(source):
    if not isinstance(source, str) or len(source) > 10000:
        raise ValueError("Expected a small Python snippet")
    child = subprocess.run([sys.executable, "-I", "-c",
        "import sys; compile(sys.stdin.read(), 'proposal.py', 'exec')"],
        input=source, text=True, capture_output=True, timeout=4)
    return {"valid": child.returncode == 0}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d, Task(
            Path(d)/"task.db", "syntax-repair", cap=300, max_calls=3,
            review_after=2, unit="example credits") as task:
        for index, proposal in enumerate(["def f(", "def f():", "def f(): return 1"]):
            args = (str(index), "python-syntax", proposal, 100, check)
            try:
                result = task.call(*args)
            except Stopped as e:
                if str(e) != "Operator approval required" or input("Spend 100 more? [y/N] ") != "y":
                    break
                result = task.call(*args, approved=True)
            if result["valid"]:
                break
        print(json.dumps(task.report(), indent=2))
