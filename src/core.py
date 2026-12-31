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
