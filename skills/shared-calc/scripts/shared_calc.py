"""Exact arithmetic with a bounded parser. Run with Python 3.10+."""
import json
import re
import sys
from fractions import Fraction as F


def number(value):
    if type(value) not in (str, int) or not re.fullmatch(r"[+-]?[0-9]{1,18}(?:[.,][0-9]{1,9})?", str(value)):
        raise ValueError("Invalid number (18 digits plus up to 9 fractional digits)")
    return F(str(value).replace(",", "."))


def fmt(n):
    n = F(n)
    if n.denominator == 1:
        return str(n.numerator)
    for k in range(1, 25):
        if 10**k % n.denominator == 0:
            s = str(abs(n.numerator) * (10**k // n.denominator)).zfill(k+1)
            return ("-" if n < 0 else "") + s[:-k] + "." + s[-k:]
    return str(n)


def _check(ok):
    if not ok:
        raise ArithmeticError("Substitution failed")


def calculate(expression):
    """Arithmetic and one linear equation. Each term is an exact pair ax+b."""
    if not isinstance(expression,str) or not 1 <= len(expression) <= 256:
        raise ValueError("Expression length must be 1 to 256")
    text = expression.lower().translate(str.maketrans("х×÷−", "x*/-"))
    tokens = re.findall(r"[0-9]+(?:[.,][0-9]+)?|[^\s]", text)
    if len(tokens)>96 or tokens.count("=")>1:
        raise ValueError("Expression exceeds limits")
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else ""

    def parse(priority=0):
        nonlocal pos
        token = peek()
        pos += 1
        if token == "(":
            a,b = parse()
            if peek() != ")":
                raise ValueError("Unmatched parentheses")
            pos += 1
        elif token in ("-","+"):
            a,b = parse(3)
            if token == "-":
                a,b = -a,-b
        elif token == "x":
            a,b = F(1),F(0)
        else:
            a,b = F(0),number(token)
        while True:
            op = peek()
            level = {"+":1,"-":1,"*":2,"/":2}.get(op, 0)
            if level <= priority:
                return a,b
            pos += 1
            c,d = parse(level)
            if op == "+":
                a,b = a+c,b+d
            elif op == "-":
                a,b = a-c,b-d
            elif op == "*":
                if a and c:
                    raise ValueError("Only linear equations are supported")
                a,b = a*d+b*c,b*d
            else:
                if c or not d:
                    raise ValueError("Divisor must be a nonzero constant")
                a,b = a/d,b/d

    a,b = parse()
    if not peek() and "x" not in tokens:
        return {"value":fmt(b)}
    if peek() != "=":
        raise ValueError("Expected a linear equation or explicit multiplication")
    pos += 1
    c,d = parse()
    if pos != len(tokens):
        raise ValueError("Unexpected trailing input")
    if "x" not in tokens:
        return {"equal": b == d, "left": fmt(b), "right": fmt(d)}
    if a == c:
        return {"solutions": "infinite" if b == d else "none"}
    x = (d-b)/(a-c)
    _check(a*x+b == c*x+d)
    return {"x":fmt(x),"both_sides":fmt(a*x+b)}


FIELDS = ("opening", "received", "issued", "closing")


def balance(row):
    if type(row) is not dict or set(row) != set(FIELDS):
        raise ValueError("Expected opening, received, issued, closing")
    values = [row[key] for key in FIELDS]
    missing = [i for i, v in enumerate(values) if v is None]
    if len(missing) > 1:
        raise ValueError("At most one missing quantity")
    if any(v is not None and (type(v) is not int or not 0 <= v < 10**18)
           for v in values):
        raise ValueError("Expected nonnegative integers of at most 18 digits")
    a, b, c, d = ("x" if v is None else str(v) for v in values)
    expression = f"{a}+{b}-{c}={d}"
    result = calculate(expression)
    if missing:
        field = FIELDS[missing[0]]
        candidate = int(result["x"])
        if not 0 <= candidate < 10**18:
            return {"field": field, "status": "infeasible", "candidate": str(candidate)}
        return {"field": field, "status": "solved", "value": str(candidate)}
    return {"status": "balanced" if result["equal"] else "mismatch",
            "expected": result["left"], "actual": result["right"]}


def dispatch(request):
    if type(request) is not dict:
        raise ValueError("Expected one JSON object")
    if set(request) == {"expression"}:
        return calculate(request["expression"])
    if set(request) == {"balances"}:
        rows = request["balances"]
        if type(rows) is not list or not 1 <= len(rows) <= 64:
            raise ValueError("Expected 1 to 64 rows")
        return [balance(row) for row in rows]
    raise ValueError("Use exactly one key: expression or balances")


def distinct(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate key")
    return obj


def reject(_):
    raise ValueError("Use integer counts and quote arithmetic expressions")


def main():
    data = sys.stdin.buffer.read(16385)
    try:
        if len(data) > 16384:
            raise ValueError("Input exceeds 16384 bytes")
        try:
            request = json.loads(data.decode("utf-8-sig"), object_pairs_hook=distinct,
                                 parse_float=reject, parse_constant=reject)
        except (UnicodeError, json.JSONDecodeError, RecursionError, ValueError):
            raise ValueError("Invalid UTF-8 JSON, duplicate key or unsupported number") from None
        result = dispatch(request)
    except (ValueError, ArithmeticError, RecursionError):
        # Never echo the original input or Python exception details.
        print('{"error":"Invalid or unsupported input. Check syntax, bounds and units."}')
        return 2
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
