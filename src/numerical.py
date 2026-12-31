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
