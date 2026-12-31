import json
import subprocess
import sys
import unittest
from decimal import Decimal, localcontext, ROUND_HALF_EVEN
from fractions import Fraction as F
from pathlib import Path
from runpy import run_path

folder = Path(__file__).resolve().parents[1]
name = json.loads((folder/"plugin.json").read_bytes())["name"]
script = folder/"skills"/name/"scripts/shared_calc.py"
api = run_path(str(script))
base = dict(op="root",coeff=[-2,0,1],bounds=[1,2],digits=6,max_iterations=40)


def ask(**kw):
    return api["dispatch"]({"numerical":dict(base,**kw)})


def area(**kw):
    job = dict(op="integrate",coeff=[0,0,0,0,1],bounds=[0,1],digits=6,max_evaluations=129)
    return api["dispatch"]({"numerical":dict(job,**kw)})


class Precision(unittest.TestCase):
    def check_bound(self,r):
        d = r["display"]
        self.assertEqual(r["result_kind"],"approximate")
        self.assertEqual(r["bound_kind"],"guaranteed")
        y = F(d["text"])
        err = abs(y-F(r["estimate"]))
        self.assertEqual(err,F(d["rounding_error"]))
        total = F(r["error_bound"])+err
        self.assertEqual(total,F(d["total_error_bound"]))
        self.assertEqual(d["tolerance_certified"],total<=F(r["absolute_tolerance"]))
        self.assertLessEqual(err,F(1,2*10**d["decimal_places"]))
        return y,total

    def test_roots(self):
        for k in (2,3):
            for places in (0,2,6,12,18):
                r = ask(coeff=[-2]+[0]*(k-1)+[1],decimal_places=places,digits=10)
                y,e = self.check_bound(r)
                self.assertLessEqual((y-e)**k,2)
                self.assertGreaterEqual((y+e)**k,2)
                self.assertEqual(r["method"],"bisection")

    def test_negative(self):
        r = ask(coeff=[2,0,0,1],bounds=[-2,-1])
        y,e = self.check_bound(r)
        self.assertLessEqual((y-e)**3,-2)
        self.assertGreaterEqual((y+e)**3,-2)
        self.assertEqual(r["display"]["decimal_places"],8)

    def test_quartic(self):
        for a,b in [(0,1),(1,0),(-2,1)]:
            for places in (0,6,8,18):
                r = area(bounds=[a,b],decimal_places=places)
                y,e = self.check_bound(r)
                self.assertLessEqual(abs(y-F(b**5-a**5,5)),e)
                self.assertEqual(r["method"],"composite_simpson")
        self.assertFalse(area(decimal_places=5)["display"]["tolerance_certified"])
        boundary = area(decimal_places=6)["display"]
        self.assertEqual(boundary["total_error_bound"], "1/1000000")
        self.assertTrue(boundary["tolerance_certified"])
        self.assertTrue(area()["display"]["tolerance_certified"])

    def test_half_even(self):
        with localcontext() as ctx:
            ctx.prec = 90
            ctx.rounding = ROUND_HALF_EVEN
            for p in (0,1,2,10,18):
                for i in (-25,-15,-5,-1,1,5,15,25,10**35+1):
                    v = F(i,2*10**p)
                    d = Decimal(v.numerator)/Decimal(v.denominator)
                    expected = d.quantize(Decimal(1).scaleb(-p))
                    if not expected:
                        expected = abs(expected)
                    self.assertEqual(api["half_even_text"](v,p),format(expected,"f"))
        self.assertEqual(api["half_even_text"](F(1,3),6),"0.333333")
        for sign in (-1,1):
            r = ask(coeff=[-sign,3],bounds=[0,1] if sign==1 else [-1,0],
                    max_iterations=1,decimal_places=0)
            self.assertEqual(r["display"]["text"],"0")
            self.check_bound(r)

    def test_exact(self):
        for r in (area(coeff=[0,0,1],decimal_places=0),
                  ask(coeff=[-1,3],bounds=["1/3",2],decimal_places=1)):
            self.assertEqual(r["result_kind"],"exact")
            self.assertEqual(r["estimate"],"1/3")
            self.assertNotIn("display",r)
        self.assertEqual(area(bounds=[0,0])["estimate"],"0")

    def test_no_false_guarantee(self):
        for r,status in [(ask(max_iterations=1),"max_iterations"),
                         (area(max_evaluations=3),"max_evaluations")]:
            self.assertEqual(r["status"],status)
            self.check_bound(r)
            self.assertFalse(r["display"]["tolerance_certified"])
        for r in (ask(coeff=[1,0,1]),ask(op="unknown"),ask(op="exec")):
            self.assertNotIn("error_bound",r)
            self.assertNotIn("display",r)
        r = ask(coeff=["-1/1000000000","3/1000000000"],bounds=[0,1],max_iterations=1)
        self.assertLess(F(r["residual"]),F(r["absolute_tolerance"]))
        self.assertFalse(r["display"]["tolerance_certified"])

    def test_cli(self):
        for changes in [dict(decimal_places=-1),dict(decimal_places=19),dict(decimal_places=True),
                        dict(decimal_places="2"),dict(digits=0),dict(digits=11),{}]:
            p = subprocess.run([sys.executable,"-I","-B","-S",str(script)],capture_output=True,
                               input=json.dumps({"numerical":dict(base,**changes)}).encode(),timeout=5)
            self.assertEqual(p.returncode,2 if changes else 0)
            if not changes:
                self.check_bound(json.loads(p.stdout))


if __name__ == "__main__":
    unittest.main(verbosity=2)

