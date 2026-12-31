import json
import subprocess
import sys
import unittest
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills/shared-calc/scripts/shared_calc.py"
api = run_path(str(SCRIPT))


def ask(op, **data):
    return api["dispatch"]({"symbolic": dict(op=op, **data)})


class Symbolic(unittest.TestCase):
    def test_normalize(self):
        terms = [[0,1],[1,3],[1,-3],[2,"1/3"],[2,"1/6"],[5,0]]
        self.assertEqual(ask("normalize",terms=terms)["terms"], [[2,"1/2"],[0,"1"]])
        self.assertEqual(ask("normalize",terms=[])["terms"], [])

    def test_calculus(self):
        t = [[3,4],[1,-2],[0,"1/2"]]
        self.assertEqual(ask("derivative",terms=t)["terms"], [[2,"12"],[0,"-2"]])
        self.assertEqual(ask("derivative",terms=[[0,9]])["terms"], [])
        self.assertEqual(ask("integral",terms=t),
                         dict(status="ok",terms=[[4,"1"],[2,"-1"],[1,"1/2"]],constant="+C"))
        self.assertEqual(ask("integral",terms=[]),dict(status="ok",terms=[],constant="+C"))

    def test_bounds(self):
        for lo,hi,v in [(-1,2,"3"),(2,-1,"-3"),(2,2,"0"),("1/2",1,"7/24")]:
            self.assertEqual(ask("definite",terms=[[2,1]],bounds=[lo,hi])["value"],v)

    def test_simpson_reference(self):
        # Simpson integration is exact for cubics.
        for a,b,c,d in product(range(-1,2),repeat=4):
            def f(x):
                return a*x**3+b*x**2+c*x+d
            target = (f(-2)+4*f(F(-1,2))+f(1))/2
            got = ask("definite",terms=[[3,a],[2,b],[1,c],[0,d]],bounds=[-2,1])
            self.assertEqual(F(got["value"]),target)

    def test_rectangular(self):
        self.assertEqual(ask("add",a=[["1/2",3]],b=[["1/3",-3]])["matrix"],[["5/6","0"]])
        p = ask("multiply",a=[[1,2,3],[4,5,6]],b=[[1,0],[0,1],[2,-1]])
        self.assertEqual(p["matrix"],[["7","-1"],["16","-1"]])

    def test_determinant_and_inverse(self):
        for a,b,c,d in product(range(-2,3), repeat=4):
            m = [[a,b],[c,d]]
            det = a*d-b*c
            self.assertEqual(ask("determinant",a=m)["value"],str(det))
            inv = ask("inverse",a=m)
            if det:
                expected = [[str(F(x,det)) for x in r] for r in [[d,-b],[-c,a]]]
                self.assertEqual(inv["matrix"],expected)
            else:
                self.assertEqual(inv,dict(status="singular"))
        self.assertEqual(ask("determinant",a=[[0,1,2],[1,3,0],[0,0,5]])["value"],"-5")
        self.assertEqual(ask("inverse",a=[["-2/3"]])["matrix"],[["-3/2"]])

    def test_reject_false_results(self):
        env = api["symbolic"].__globals__
        with patch.dict(env,primitive=lambda _: {1:F(3)}):
            self.assertEqual(ask("integral",terms=[[0,4]])["status"],"verification_failed")
        with patch.dict(env,reduce_square=lambda *args: (1,[[F(2)]])):
            self.assertEqual(ask("inverse",a=[[1]])["status"],"verification_failed")
        with patch.dict(env,product=lambda a,b: [[F(1)]] if a==[[2]] else [[F(0)]]):
            self.assertEqual(ask("inverse",a=[[2]])["status"],"verification_failed")

    def test_limits(self):
        self.assertEqual(ask("integral",terms=[[32,1]]*64)["terms"],[[33,"64/33"]])
        self.assertEqual(ask("definite",terms=[[32,1]],bounds=[0,999999999999])["reason"],
                         "size_limit")
        eye = [[int(i==j) for j in range(6)] for i in range(6)]
        self.assertEqual(ask("inverse",a=eye)["matrix"],[list(map(str,r)) for r in eye])
        for terms in [[[0,1]]*65, [[33,1]], [[-1,1]], [[True,1]], [[1,10**12]], [[1,"1/0"]]]:
            with self.assertRaises(ValueError):
                ask("normalize",terms=terms)
        for m in [[],[[]],[[1],[2,3]],[[0]*7]*7,[[1,2]],[[False]]]:
            with self.assertRaises(ValueError):
                ask("inverse",a=m)
        for op in ("add","multiply"):
            with self.assertRaises(ValueError):
                ask(op,a=[[1,2]],b=[[1]])

    def test_cli(self):
        def run(job,code=0):
            p = subprocess.run([sys.executable,"-I","-B","-S",str(SCRIPT)],
                               input=json.dumps({"symbolic":job}).encode(),capture_output=True,timeout=5)
            self.assertEqual((p.returncode,p.stderr),(code,b""))
            return json.loads(p.stdout)
        self.assertEqual(run(dict(op="eval"))["status"],"forbidden")
        self.assertEqual(run(dict(op="sin"))["status"],"unsupported")
        self.assertEqual(run(dict(op="inverse",a=[[0]]))["status"],"singular")
        self.assertEqual(run(dict(op="definite",terms=[[1,1]],bounds=[0,1]))["value"],"1/2")
        for job in [dict(op="__import__('os')"),dict(op="add",a=[[1]],b=[["print(1)"]]),
                    dict(op="integral",terms=[[1,2]],extra=1),dict(op="definite",terms=[],bounds=[0])]:
            self.assertEqual(set(run(job,2)),{"error"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
