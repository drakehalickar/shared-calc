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
