"""Operator review of a scripted checkout repair on a disposable local devnet."""
import argparse
import json
from pathlib import Path
from bench import run
from coordinator import Coordinator


def review(job, cap, ask=input):
    # A recorded approval survives interruption. Never ask twice for the same fix.
    job.db.execute("CREATE TABLE IF NOT EXISTS decisions (name TEXT PRIMARY KEY)")
    approved = job.db.execute("SELECT 1 FROM decisions WHERE name='round-v1'").fetchone()
    result = run([1, 1, 3], True, cap, live=job, resume=bool(approved))
    if result["status"] != "paused":
        return result
    event = result["events"][-1]
    print(event["patch"])
    print("Repeated discrepancies in cents:", event["error_cents"])
    print("The second evaluation reused the first receipt.")
    print("Spent", result["spent"], "of", cap, "dev shannons")
    if result["spent"] + 2000 > cap:
        print("Insufficient budget for another patch and verification.")
        return result
    if ask("Try the rounding fix for up to 2000 more? [y/N] ").strip().lower() == "y":
        job.db.execute("INSERT OR IGNORE INTO decisions VALUES ('round-v1')")
        return run([1, 1, 3], True, cap, live=job, resume=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cap", type=int, default=4000)
    args = parser.parse_args()
    job = Coordinator("review.sqlite", args.cap)
    result = review(job, args.cap)
    print(result["status"], result["spent"], "dev shannons")
    Path("review.json").write_text(json.dumps(result, indent=2))
    if result["events"]:
        Path("review.patch").write_text(result["events"][-1]["patch"])
