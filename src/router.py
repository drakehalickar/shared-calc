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
        # ROUTES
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
