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



MATRIX_VERSION = "0.3.1"
