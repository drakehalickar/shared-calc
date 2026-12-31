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


def require(condition):
    if not condition:
        raise ValueError("Invalid algebra input")


def scalar(v):
    if type(v) is int:
        require(abs(v) < 10**12)
        return F(v)
    require(type(v) is str and re.fullmatch(r"-?[0-9]{1,12}(?:/[0-9]{1,12})?", v))
    return F(v)


def bounded(q):
    if max(q.numerator.bit_length(), q.denominator.bit_length()) > 1024:
        raise OverflowError("Size limit")
    return q


def square_floor(n):
    low, high = 0, 1 << ((n.bit_length()+1)//2)
    while high-low > 1:
        mid = (low+high)//2
        if mid*mid <= n:
            low = mid
        else:
            high = mid
    return low


def allowed(x, domain):
    return domain in ("Q", "R") or (x.denominator == 1 and (domain == "Z" or x >= 0))


def quadratic(coeffs, domain):
    require(type(coeffs) is list and len(coeffs) == 3)
    a, b, c = map(scalar, coeffs)
    if not a:
        if not b:
            return {"status": "no_solution" if c else "all"}
        candidates = [-c/b]
    else:
        center = -b/(2*a)
        d = center*center - c/a
        if d < 0:
            return {"status": "no_solution"}
        p, q = square_floor(d.numerator), square_floor(d.denominator)
        if p*p != d.numerator or q*q != d.denominator:
            if domain != "R":
                return {"status": "no_solution"}
            roots = []
            for sign in (-1, 1):
                # Substitute center + sign*sqrt(d) in the original polynomial.
                _check(a*(center**2 + sign**2*d) + b*center + c == 0)
                _check((2*a*center + b)*sign == 0)
                roots.append(dict(center=str(center), sign=sign, radicand=str(d)))
            return dict(status="finite", roots=roots)
        candidates = sorted({center-F(p,q), center+F(p,q)})
    roots = []
    for x in candidates:
        _check(a*x*x + b*x + c == 0)
        if allowed(x, domain):
            roots.append(str(x))
    return dict(status="finite", roots=roots) if roots else {"status": "no_solution"}


def system(names, rows, domain):
    require(type(names) is list and 1 <= len(names) <= 8)
    require(all(type(v) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,15}", v)
                for v in names) and len(set(names)) == len(names))
    n = len(names)
    require(type(rows) is list and 1 <= len(rows) <= 12)
    require(all(type(r) is list and len(r) == n+1 for r in rows))
    original = [list(map(scalar, r)) for r in rows]
    matrix = [r[:] for r in original]
    pivots = []
    for j in range(n):
        k = len(pivots)
        i = next((i for i in range(k, len(matrix)) if matrix[i][j]), None)
        if i is None:
            continue
        matrix[i], matrix[k] = matrix[k], matrix[i]
        pivot = matrix[k][j]
        matrix[k] = [bounded(v/pivot) for v in matrix[k]]
        for i, row in enumerate(matrix):
            if i != k and row[j]:
                matrix[i] = [bounded(u-row[j]*v) for u, v in zip(row, matrix[k])]
        pivots.append(j)
    if any(not any(r[:-1]) and r[-1] for r in matrix):
        return {"status": "no_solution"}
    free = [j for j in range(n) if j not in pivots]
    if free and domain in ("Z", "N0"):
        return dict(status="unsupported", reason="integer_family")

    def vector(parameter=None):
        x = [F(0)]*n
        if parameter is not None:
            x[parameter] = F(1)
        for i, j in enumerate(pivots):
            x[j] = matrix[i][-1] if parameter is None else -matrix[i][parameter]
        for row in original:
            rhs = row[-1] if parameter is None else 0
            _check(sum(t*v for t,v in zip(row[:-1], x)) == rhs)
        return x

    point = vector()
    if not all(allowed(v, domain) for v in point):
        return {"status": "no_solution"}
    if not free:
        return dict(status="unique", solution=list(map(str, point)))
    return dict(status="infinite", point=list(map(str, point)),
                basis=[list(map(str, vector(j))) for j in free])


def algebra(job):
    require(type(job) is dict)
    if set(job) == {"base", "exponent"}:
        x, k = scalar(job["base"]), job["exponent"]
        require(type(k) is int and 0 <= k <= 32 and (x or k))
        return dict(status="value", value=str(bounded(x**k)))
    if "constraints" in job:
        return dict(status="unsupported", reason="constraints")
    require(set(job) in ({"domain", "quadratic"}, {"domain", "vars", "rows"}))
    domain = job["domain"]
    require(type(domain) is str and re.fullmatch("[A-Za-z0-9_]{1,16}", domain))
    if domain not in ("R", "Q", "Z", "N0"):
        return dict(status="unsupported", reason="domain")
    if "quadratic" in job:
        result = quadratic(job["quadratic"], domain)
    else:
        result = system(job["vars"], job["rows"], domain)
        result["vars"] = job["vars"]
    return dict(result, domain=domain)


def dispatch(request):
    if type(request) is dict and set(request) == {"algebra"}:
        try:
            return algebra(request["algebra"])
        except OverflowError:
            return dict(status="unsupported", reason="size_limit")
        except ArithmeticError as exc:
            if isinstance(exc, ZeroDivisionError):
                raise ValueError("Zero denominator") from None
            return dict(status="unsupported", reason="verification_failed")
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

