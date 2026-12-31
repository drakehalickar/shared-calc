import json
import math
import subprocess
import sys
import unittest
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / "skills/shared-calc/scripts/shared_calc.py"
api = run_path(str(script))


def solve(**job):
    return api["dispatch"]({"algebra": job})


def poly(coeffs, domain="Q"):
    return solve(quadratic=coeffs, domain=domain)


def linear(rows, domain="Q", names=None):
    return solve(vars=["x", "y"] if names is None else names, rows=rows, domain=domain)


class Algebra(unittest.TestCase):
    def test_power(self):
        self.assertEqual(solve(base="-2/3", exponent=3)["value"], "-8/27")
        self.assertEqual(solve(base=0, exponent=32)["value"], "0")
        self.assertEqual(solve(base=-4, exponent=0)["value"], "1")
        self.assertEqual(solve(base=2, exponent=32)["value"], "4294967296")
        self.assertEqual(solve(base=999999999999, exponent=32)["reason"], "size_limit")

    def test_roots(self):
        self.assertEqual(poly([0, 0, 0], "N0")["status"], "all")
        self.assertEqual(poly([0, 0, 1])["status"], "no_solution")
        self.assertEqual(poly([0, -2, 1])["roots"], ["1/2"])
        self.assertEqual(poly([-1, 4, -4])["roots"], ["2"])
        self.assertEqual(poly([1, 0, 1], "R")["status"], "no_solution")
        self.assertEqual(poly(["1/2", 0, -2], "N0")["roots"], ["2"])
        self.assertEqual(poly([2, 3, -2], "Z")["roots"], ["-2"])
        self.assertEqual(poly([2, 3, -2], "N0")["status"], "no_solution")

    def test_surd(self):
        for domain in ("Q", "Z", "N0"):
            self.assertEqual(poly([2,-2,-1], domain)["status"], "no_solution")
        self.assertEqual(poly([2,-2,-1], "R")["roots"],
                         [dict(center="1/2", sign=s, radicand="3/4") for s in (-1,1)])
        for n in [0, 1, 2, 10**48-1, 10**48, 10**48+1]:
            self.assertEqual(api["square_floor"](n), math.isqrt(n))

    def test_factored_reference(self):
        for a, b in product(range(-8, 9), repeat=2):
            # (2x-a)(3x-b)
            roots = poly([6, -2*b-3*a, a*b])["roots"]
            self.assertEqual(list(map(F, roots)), sorted({F(a,2), F(b,3)}))

    def test_unique(self):
        self.assertEqual(linear([[0,1,2],[2,1,3],[4,2,6]])["solution"], ["1/2","2"])
        self.assertEqual(linear([[1,1,1,6],[2,-1,1,3],[1,0,-1,-2]],
                                "Z", ["a","b","c"])["solution"], ["1","2","3"])
        self.assertEqual(linear([["1/3",0,1],[0,-1,1]], "N0")["status"], "no_solution")
        self.assertEqual(linear([[2,0,1],[0,1,1]], "Z")["status"], "no_solution")

    def test_determinant_reference(self):
        for a,b,c,d in product(range(-2,3), repeat=4):
            det = a*d-b*c
            if det:
                x = linear([[a,b,3],[c,d,-2]])["solution"]
                self.assertEqual(list(map(F,x)), [F(3*d+2*b,det), F(-2*a-3*c,det)])

    def test_family(self):
        result = linear([[0,1,2,3],[0,-2,-4,-6]], "R", ["x","y","z"])
        self.assertEqual(result["status"], "infinite")
        self.assertEqual(result["point"], ["0","3","0"])
        self.assertEqual(result["basis"], [["1","0","0"],["0","-2","1"]])
        self.assertEqual(linear([[0,0,0]])["status"], "infinite")
        self.assertEqual(linear([[1,1,3],[2,2,7]])["status"], "no_solution")
        self.assertEqual(linear([[0,0,1]], "Z")["status"], "no_solution")
        for dom in ("N0","Z"):
            self.assertEqual(linear([[2,2,1]], dom)["status"], "unsupported")
        self.assertEqual(poly([1,0,1], "C")["reason"], "domain")
        self.assertEqual(solve(domain="Q", rows=[[1,1,2]], vars=["x","y"],
                               constraints=["x>1"])["reason"], "constraints")

    def test_reject_false_candidates(self):
        env = api["algebra"].__globals__
        # Force a false double root by corrupting the rational constructor
        # only when the radical is converted from two integer arguments.
        def corrupt(*args):
            return F(0) if len(args) == 2 else F(*args)
        with patch.dict(env, F=corrupt):
            self.assertEqual(poly([1,0,-1])["reason"], "verification_failed")
        with patch.dict(env, bounded=lambda x: F(0)):
            self.assertEqual(linear([[1,0,1],[0,1,2]])["reason"], "verification_failed")

    def test_bounds(self):
        names = list("abcdefgh")
        rows = [[int(i==j) for j in range(8)]+[i] for i in range(8)]
        self.assertEqual(linear(rows+rows[:4], "N0", names)["solution"], list("01234567"))
        for bad in [(rows+rows[:5],names), ([[0]*10],list("abcdefghi")),
                    ([[1,1,2]],["x","x"]), ([[1,1,2]],["x","y*z"]), ([],["x"]),
                    ([[1,2]],["x","y"])]:
            with self.assertRaises(ValueError):
                linear(bad[0],names=bad[1])

    def test_cli(self):
        def run(job, code=0):
            p = subprocess.run([sys.executable,"-I","-B","-S",str(script)],
                               input=json.dumps({"algebra":job}).encode(),
                               capture_output=True,timeout=5)
            self.assertEqual((p.returncode,p.stderr),(code,b""))
            return json.loads(p.stdout)
        self.assertEqual(run(dict(domain="Q",vars=["a","b"],rows=[[1,1,5],[1,-1,1]]))
                         ["solution"], ["3","2"])
        self.assertEqual(run(dict(domain="R",quadratic=[1,0,-2]))["roots"][0]["radicand"],"2")
        self.assertEqual(run(dict(base="-1/2",exponent=2))["value"],"1/4")
        for bad in [dict(base=0,exponent=0), dict(base=True,exponent=2),
                    dict(base=2,exponent=True), dict(base=2,exponent=-1),
                    dict(base=2,exponent=33), dict(base=10**12,exponent=1),
                    dict(base="1/0",exponent=1), dict(base=1.2,exponent=1),
                    dict(domain="Q",quadratic=[1,2]),
                    dict(domain="Q",vars=["x"],rows=[["x*x",3]]),
                    dict(domain="R",quadratic=[1,"__import__('os')",2])]:
            self.assertEqual(set(run(bad,2)),{"error"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
