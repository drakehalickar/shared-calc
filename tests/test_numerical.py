import json
import subprocess
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
NAME = json.loads((ROOT/"plugin.json").read_bytes())["name"]
SCRIPT = ROOT/"skills"/NAME/"scripts/shared_calc.py"
dispatch = run_path(str(SCRIPT))["dispatch"]


def root(c, ab, digits=8, steps=60):
    return dispatch(dict(numerical=dict(op="root",coeff=c,bounds=ab,digits=digits,max_iterations=steps)))


def area(c, ab, digits=5, cap=257):
    return dispatch(dict(numerical=dict(op="integrate",coeff=c,bounds=ab,digits=digits,max_evaluations=cap)))


class Numerical(unittest.TestCase):
    def test_brackets(self):
        for k in (2,3):
            r = root([-2]+[0]*(k-1)+[1],[1,2],10)
            a,b = map(F,r["interval"])
            x = F(r["estimate"])
            self.assertEqual(r["status"],"converged")
            self.assertLess(a**k,2)
            self.assertGreater(b**k,2)
            self.assertEqual((a+b)/2,x)
            self.assertEqual((b-a)/2,F(r["error_bound"]))
            self.assertLessEqual((b-a)/2,F(1,10**10))
            self.assertEqual(abs(x**k-2),F(r["residual"]))
            self.assertEqual(r["evaluations"],r["iterations"]+2)

    def test_exact(self):
        for ab in ([1,3],[-1,1],[1,1],[0,2]):
            r = root([-1,1],ab)
            self.assertEqual((r["status"],r["estimate"],r["error_bound"]),("exact","1","0"))
        self.assertEqual(root([0],[-2,2])["estimate"],"-2")
        self.assertEqual(root([0,-1,0,1],[-2,2])["estimate"],"0")

    def test_no_bracket(self):
        for c in ([-1,0,1],[0,0,1],[1,0,1]):
            self.assertEqual(root(c,[-2,2])["status"],"not_bracketed")

    def test_known(self):
        self.assertEqual(area([1,2,3,4],[0,1])["estimate"],"4")
        self.assertEqual(area([1],["-2/3","1/2"])["estimate"],"7/6")
        self.assertEqual(area([1],[2,2])["evaluations"],0)
        self.assertEqual(area([1],[2,2])["estimate"],"0")
        for ab,sign in [([0,1],1),([1,0],-1)]:
            r = area([0,0,0,0,1],ab,6)
            self.assertEqual(r["status"],"converged")
            self.assertEqual(abs(F(r["estimate"])-F(sign,5)),F(r["error_bound"]))

    def test_oracle(self):
        for k in range(9):
            c = [str(F((-1)**j,j+1)) for j in range(k+1)]
            for a,b in [(F(-1,2),F(3,4)),(F(1),F(-1))]:
                exact = sum(F(v)*(b**(i+1)-a**(i+1))/(i+1) for i,v in enumerate(c))
                r = area(c,[str(a),str(b)],5,513)
                self.assertIn(r["status"],("exact","converged"))
                self.assertLessEqual(abs(exact-F(r["estimate"])),F(r["error_bound"]))
                self.assertLessEqual(F(r["error_bound"]),F(1,100000))
                self.assertLessEqual(r["evaluations"],513)

    def test_budgets(self):
        r = root([-2,0,1],[1,2],10,1)
        self.assertEqual((r["status"],r["iterations"]),("max_iterations",1))
        for cap in (3,4,5,6):
            r = area([0,0,0,0,1],[0,1],10,cap)
            self.assertEqual(r["status"],"max_evaluations")
            self.assertLessEqual(r["evaluations"],cap)
            self.assertGreater(F(r["error_bound"]),F(1,10**10))
        self.assertEqual(area([1],[0,1],10,1025)["status"],"exact")
        for bad in (0,81,True):
            with self.assertRaises(ValueError):
                root([1],[0,1],1,bad)
        for bad in (2,1026,False):
            with self.assertRaises(ValueError):
                area([1],[0,1],1,bad)

    def test_cli(self):
        job = dict(op="root",coeff=[-2,0,1],bounds=[1,2],digits=6,max_iterations=40)
        def run(change,code):
            p = subprocess.run([sys.executable,"-I","-B","-S",str(SCRIPT)],
                               input=json.dumps({"numerical":{**job,**change}}).encode(),
                               capture_output=True,timeout=5)
            self.assertEqual((p.returncode,p.stderr),(code,b""))
            return json.loads(p.stdout)
        self.assertEqual(run({},0)["status"],"converged")
        self.assertEqual(run({"op":"exec"},0)["status"],"forbidden")
        self.assertEqual(run({"op":"tan"},0)["status"],"unsupported")
        for change in [dict(coeff=[]),dict(coeff=[1]*10),dict(coeff=[True]),dict(coeff=["1/0"]),
                       dict(coeff=["1/x"]),dict(bounds=[2,1]),dict(bounds=[0,1.5]),
                       dict(digits=11),dict(digits=0),dict(digits=True),dict(denominator=[0,1]),
                       dict(op="__import__('os')"),dict(coeff=["print(1)"])]:
            self.assertEqual(set(run(change,2)),{"error"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
