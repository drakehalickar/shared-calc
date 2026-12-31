"""Exact arithmetic with a bounded parser. Run with Python 3.10+."""
import json
import re
import sys
from fractions import Fraction as F


def _check(ok):
    if not ok:
        raise ArithmeticError("Substitution failed")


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


def distinct(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate key")
    return obj


def reject(_):
    raise ValueError("Use integer counts and quote arithmetic expressions")



CORE_VERSION = "0.4.1"


# Module: base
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



BASE_VERSION = "0.4.1"


# Module: algebra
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



ALGEBRA_VERSION = "0.4.1"


# Module: calculus
def derivative(poly):
    return {k-1: bounded(k*v) for k,v in poly.items() if k}


def primitive(poly):
    return {k+1: bounded(v/(k+1)) for k,v in poly.items()}


def at(poly, x):
    value = F(0)
    for k in range(max(poly, default=-1), -1, -1):
        value = bounded(bounded(value*x) + poly.get(k, 0))
    return value


def polynomial(job, op):
    keys = {"op", "terms"}
    if op == "definite":
        keys.add("bounds")
    require(set(job) == keys)
    terms = job["terms"]
    require(type(terms) is list and len(terms) <= 64)
    poly = {}
    for pair in terms:
        require(type(pair) is list and len(pair) == 2)
        k, v = pair
        require(type(k) is int and 0 <= k <= 32)
        poly[k] = bounded(poly.get(k, 0) + scalar(v))
    poly = {k:v for k,v in poly.items() if v}
    result = dict(status="ok")
    if op == "derivative":
        poly = derivative(poly)
    elif op in ("integral", "definite"):
        if op == "definite":
            limits = job["bounds"]
            require(type(limits) is list and len(limits) == 2)
            lo, hi = map(scalar, limits)
        anti = primitive(poly)
        _check(derivative(anti) == poly)
        if op == "definite":
            value = F(0) if lo == hi else bounded(at(anti, hi)-at(anti, lo))
            return dict(status="ok", value=str(value))
        result["constant"] = "+C"
        poly = anti
    result["terms"] = [[k,str(poly[k])] for k in sorted(poly, reverse=True)]
    return result



CALCULUS_VERSION = "0.4.1"


# Module: matrix
def read_matrix(rows):
    require(type(rows) is list and 1 <= len(rows) <= 6)
    require(all(type(r) is list and 1 <= len(r) == len(rows[0]) <= 6 for r in rows))
    return [list(map(scalar, r)) for r in rows]


def product(a, b):
    require(len(a[0]) == len(b))

    def dot(row, col):
        total = F(0)
        for x,y in zip(row, col):
            total = bounded(total + bounded(x*y))
        return total

    return [[dot(r,c) for c in zip(*b)] for r in a]


def reduce_square(a, unit, invert):
    m = [r + (u if invert else []) for r,u in zip(a, unit)]
    det = F(1)
    for j in range(len(a)):
        i = next((i for i in range(j, len(a)) if m[i][j]), None)
        if i is None:
            return F(0), None
        if i != j:
            m[j], m[i] = m[i], m[j]
            det = -det
        pivot = m[j][j]
        det = bounded(det*pivot)
        m[j] = [bounded(v/pivot) for v in m[j]]
        for i,row in enumerate(m):
            if i != j and row[j]:
                m[i] = [bounded(x-bounded(row[j]*y)) for x,y in zip(row,m[j])]
    return det, [r[len(a):] for r in m] if invert else None


def matrix(job, op):
    binary = op in ("add", "multiply")
    require(set(job) == ({"op","a","b"} if binary else {"op","a"}))
    a = read_matrix(job["a"])
    n = len(a)
    if binary:
        b = read_matrix(job["b"])
        if op == "multiply":
            out = product(a,b)
        else:
            require(n == len(b) and len(a[0]) == len(b[0]))
            out = [[bounded(x+y) for x,y in zip(r,s)] for r,s in zip(a,b)]
    else:
        require(n == len(a[0]))
        unit = [[F(i == j) for j in range(n)] for i in range(n)]
        det, out = reduce_square(a, unit, op == "inverse")
        if op == "determinant":
            return dict(status="ok", value=str(det))
        if not det:
            return dict(status="singular")
        _check(product(a,out) == unit)
        _check(product(out,a) == unit)
    return dict(status="ok", matrix=[list(map(str,r)) for r in out])



MATRIX_VERSION = "0.4.1"


# Module: numerical
NUMERICAL_VERSION = "0.4.1"


def sample(coeff, x):
    y = F(0)
    for c in reversed(coeff):
        y = bounded(bounded(y*x)+c)
    return y


def bisect_one(coeff, a, b, tol, budget):
    require(a <= b)
    left, right = sample(coeff,a), sample(coeff,b)

    def answer(status, x, residual, steps):
        exact = status == "exact"
        return dict(status=status, estimate=str(x), residual=str(abs(residual)),
                    interval=[str(x),str(x)] if exact else [str(a),str(b)],
                    error_bound="0" if exact else str((b-a)/2),
                    iterations=steps, evaluations=steps+2)

    if not left:
        return answer("exact", a, left, 0)
    if not right:
        return answer("exact", b, right, 0)
    if (left < 0) == (right < 0):
        return dict(status="not_bracketed", iterations=0, evaluations=2)
    for i in range(1,budget+1):
        x = (a+b)/2
        y = sample(coeff,x)
        if not y:
            return answer("exact", x, y, i)
        if (b-a)/2 <= tol:
            return answer("converged", x, y, i)
        if i == budget:
            return answer("max_iterations", x, y, i)
        if (y < 0) == (left < 0):
            a, left = x, y
        else:
            b, right = x, y


def simpson(coeff, a, b, tol, budget):
    if a == b:
        return dict(status="exact", estimate="0", error_bound="0", evaluations=0, panels=0)
    radius = max(abs(a),abs(b))
    fourth = F(0)
    for k in range(4,len(coeff)):
        fourth = bounded(fourth + abs(coeff[k])*k*(k-1)*(k-2)*(k-3)*radius**(k-4))
    # Composite Simpson bound with an even number of equal subintervals.
    scale = bounded(abs(b-a)**5*fourth/180)
    n = 2
    while n+3 <= budget and scale > tol*n**4:
        n += 2
    error = bounded(scale/n**4)
    h = (b-a)/n
    total = F(0)
    for i in range(n+1):
        weight = 1 if i in (0,n) else (4 if i%2 else 2)
        total = bounded(total + bounded(weight*sample(coeff,a+i*h)))
    status = "exact" if not error else ("converged" if error <= tol else "max_evaluations")
    return dict(status=status, estimate=str(bounded(total*h/3)), error_bound=str(error),
                evaluations=n+1, panels=n)


def numerical_method(job):
    require(type(job) is dict)
    op = job.get("op")
    require(type(op) is str and re.fullmatch("[a-z_]{1,32}",op))
    if op in ("eval","exec","shell","import","compile","open"):
        return dict(status="forbidden")
    if op not in ("root","integrate"):
        return dict(status="unsupported", reason="operation")
    key = "max_iterations" if op == "root" else "max_evaluations"
    require(set(job) == {"op","coeff","bounds","digits",key})
    c, limits = job["coeff"], job["bounds"]
    require(type(c) is list and 1 <= len(c) <= 9)
    require(type(limits) is list and len(limits) == 2)
    coeff = list(map(scalar,c))
    a,b = map(scalar,limits)
    digits, budget = job["digits"], job[key]
    require(type(digits) is int and 1 <= digits <= 10 and type(budget) is int)
    tol = F(1,10**digits)
    if op == "root":
        require(1 <= budget <= 80)
        return bisect_one(coeff,a,b,tol,budget)
    require(3 <= budget <= 1025)
    return simpson(coeff,a,b,tol,budget)


def half_even_text(value, places):
    scale = 10**places
    q, r = divmod(abs(value.numerator)*scale, value.denominator)
    if 2*r > value.denominator or (2*r == value.denominator and q % 2):
        q += 1
    sign = "-" if value < 0 and q else ""
    whole, part = divmod(q,scale)
    return sign + str(whole) + (f".{part:0{places}d}" if places else "")


def numerical(job):
    require(type(job) is dict)
    args = job.copy()
    if "decimal_places" in args:
        places = args.pop("decimal_places")
        require(type(places) is int and 0 <= places <= 18)
    else:
        places = None
    result = numerical_method(args)
    if "estimate" not in result:
        return result
    tol = F(1,10**args["digits"])
    method = "bisection" if args["op"] == "root" else "composite_simpson"
    exact = result["status"] == "exact"
    result.update(method=method, result_kind="exact" if exact else "approximate",
                  absolute_tolerance=str(tol), bound_kind="guaranteed")
    if exact:
        return result
    x = F(result["estimate"])
    error = F(result["error_bound"])
    if places is None:
        places = args["digits"] + 2
    text = half_even_text(x,places)
    delta = abs(F(text)-x)
    total = error + delta
    result["display"] = dict(text=text, rounding="half_even", decimal_places=places,
                             rounding_error=str(delta), total_error_bound=str(total),
                             tolerance_certified=total <= tol)
    return result


RELEASE = "0.4.1"
MODULES = {"base": BASE_VERSION, "algebra": ALGEBRA_VERSION, "calculus": CALCULUS_VERSION, "matrix": MATRIX_VERSION, "numerical": NUMERICAL_VERSION}


def dispatch(request):
    require(type(request) is dict and len(request) == 1)
    key, job = next(iter(request.items()))
    if CORE_VERSION != RELEASE or any(v != RELEASE for v in MODULES.values()):
        return dict(status="unsupported", reason="version_mismatch")
    if key == "capabilities":
        require(job is True)
        return dict(status="ok", version=CORE_VERSION, modules=MODULES)
    if key in ("expression", "balances"):
        name = "base"
    elif key == "numerical":
        name = "numerical"
    elif key == "algebra":
        name = "algebra"
    elif key == "symbolic":
        require(type(job) is dict)
        op = job.get("op")
        require(type(op) is str and re.fullmatch("[a-z_]{1,32}", op))
        if op in ("eval", "exec", "import", "shell", "open", "compile"):
            return dict(status="forbidden")
        if op in ("normalize", "derivative", "integral", "definite"):
            name = "calculus"
        elif op in ("add", "multiply", "determinant", "inverse"):
            name = "matrix"
        else:
            return dict(status="unsupported", reason="operation")
    else:
        raise ValueError("Unknown request")
    if name not in MODULES:
        return dict(status="unsupported", reason="module_missing", module=name)
    try:
        if key == "expression":
            return calculate(job)
        if key == "balances":
            require(type(job) is list and 1 <= len(job) <= 64)
            return [balance(row) for row in job]
        if name == "algebra":
            return algebra(job)
        if name == "calculus":
            return polynomial(job, op)
        if name == "matrix":
            return matrix(job, op)
        if name == "numerical":
            return numerical(job)
        raise ValueError("Invalid route")
    except OverflowError:
        return dict(status="unsupported", reason="size_limit")
    except ZeroDivisionError:
        raise ValueError("Zero denominator") from None
    except ArithmeticError:
        if name == "base":
            raise
        if name == "algebra":
            return dict(status="unsupported", reason="verification_failed")
        return dict(status="verification_failed")


def symbolic(job):
    return dispatch({"symbolic": job})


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


