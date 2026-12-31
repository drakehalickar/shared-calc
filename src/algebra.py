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



ALGEBRA_VERSION = "0.3.1"
