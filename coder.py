"""A constrained checkout repair model. No model text is ever executed."""

import ast
import json
import operator
import re
import urllib.request
from decimal import Decimal, ROUND_HALF_UP

BASE = "n*(100-p)//100"
OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.FloorDiv: operator.floordiv,
}


def formula(text):
    if len(text) > 120 or not re.fullmatch(r"[np0-9+*/() -]+", text):
        raise ValueError("Expected arithmetic only")
    try:
        root = ast.parse(text.strip(), mode="eval").body
    except SyntaxError as exc:
        raise ValueError("Malformed expression") from exc
    if len(list(ast.walk(root))) > 40:
        raise ValueError("Formula too complex")

    def calculate(node, values):
        if isinstance(node, ast.Name) and node.id in values:
            return values[node.id]
        if (
            isinstance(node, ast.Constant)
            and type(node.value) is int
            and node.value <= 10000
        ):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            a = calculate(node.left, values)
            b = calculate(node.right, values)
            if isinstance(node.op, ast.FloorDiv) and (
                not isinstance(node.right, ast.Constant) or b <= 0
            ):
                raise ValueError("Division requires a positive constant")
            return OPS[type(node.op)](a, b)
        raise ValueError("Unsupported operation")

    calculate(root, {"n": 1, "p": 1})
    return lambda n, p: calculate(root, {"n": n, "p": p})


def verify(text):
    fn = formula(text)
    failures = []
    total = 0
    for n in (101, 1234, 99, 450, 15, 345, 0, 1, 50, 9999, 1000001):
        for p in range(101):
            expected = int(
                (Decimal(n) * (100 - p) / 100).to_integral_value(rounding=ROUND_HALF_UP)
            )
            actual = fn(n, p)
            total += 1
            if actual != expected:
                failures.append([n, p, expected, actual])
    return dict(total=total, failed=len(failures), examples=failures[:3])


def prompt(previous, report, attempt):
    hint = (
        ""
        if attempt == 0
        else "Use the identity round_half_up(x / d) = (x + d // 2) // d. Apply it to the full discounted numerator."
    )
    return f"""<|im_start|>system
You repair Python integer arithmetic. Return exactly one expression.<|im_end|>
<|im_start|>user
Fix checkout(n,p). n is cents, p is percent off (0 to 100).
Round the FINAL discounted price to the nearest cent with half cents rounded up.
Buggy expression: {previous}
Failed cases [n,p,expected,actual]: {report['examples']}
Only use n, p, integers, +, -, *, // and parentheses. {hint}<|im_end|>
<|im_start|>assistant
def checkout(n,p):
    return """


def propose(request):
    payload = dict(
        prompt=request,
        temperature=0,
        seed=7,
        n_predict=48,
        stop=["\n", "<|im_end|>", "```"],
        cache_prompt=False,
    )
    if request == guided_prompt():
        payload["grammar"] = "root ::= [0-9] [0-9]?"
    req = urllib.request.Request(
        "http://127.0.0.1:8089/completion",
        json.dumps(payload).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=45) as res:
        text = json.load(res)["content"].strip()
    formula(text)
    return text


def guided_prompt():
    return """<|im_start|>user
In Python, round a nonnegative integer numerator divided by 100 to the nearest integer, half up. Add half of the denominator before floor division. What integer constant should I add? Reply with one number.<|im_end|>
<|im_start|>assistant
The integer constant is """
