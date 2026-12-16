"""Generate the v1 synthetic checkout corpus without executing any policies."""
import json
from pathlib import Path

def corpus():
    tasks = []
    for group, cap in enumerate([400, 400, 400, 300, 299, 99]):
        n = 100 * (group + 1)
        down = [n+9, 10, 9*n//10+8]
        up = [n+5, 10, 9*n//10+5]
        for kind, rows, goal in [
            ("floor", [down], "down"),
            ("ceiling", [[n+9,10,down[2]+1]], "up"),
            ("nearest", [down,up], "nearest"),
            ("outside", [[n+5,10,up[2]-2]], None),
            ("inconsistent", [[n+9,10,down[2]+1],[n+5,10,up[2]-1]], None),
        ]:
            tasks.append(dict(id=f"{group+1}-{kind}",cases=rows,cap=cap,solution=goal))
    return tasks

if __name__ == "__main__":
    Path(__file__).with_name("tasks.json").write_text(json.dumps(corpus(),indent=2)+"\n")
