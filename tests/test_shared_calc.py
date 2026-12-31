import ast
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/shared-calc/scripts/shared_calc.py"
spec = importlib.util.spec_from_file_location("calc", SCRIPT)
calc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(calc)
ROW = dict(opening=12, received=2, issued=5, closing=9)


class Tests(unittest.TestCase):
    def test_exact(self):
        for expr, value in [("0.1+0,2", "0.3"), ("1/3+1/6", "0.5"),
                            ("−2×(3+4)÷3", "-14/3"), ("2+3*4", "14"),
                            ("8/4/2", "1"), ("1/3", "1/3")]:
            self.assertEqual(calc.calculate(expr), {"value": value})
        self.assertFalse(calc.calculate("1/3=0.333")["equal"])

    def test_equations(self):
        self.assertEqual(calc.calculate("5*x+3=2*x+2"), {"x": "-1/3", "both_sides": "4/3"})
        self.assertEqual(calc.calculate("11+х=9")["x"], "-2")
        self.assertEqual(calc.calculate("x=x")["solutions"], "infinite")
        self.assertEqual(calc.calculate("x=x+1")["solutions"], "none")

    def test_limits(self):
        for s in ["9"*18 + "." + "9"*9, "-"*95+"1", " "*255+"1"]:
            calc.calculate(s)
        for s in ["1"*19, "0.1234567890", "-"*96+"1", " "*256+"1", "", None,
                  "1/0", "1/x=2", "x*x=4", "2x=4", "(2", "1==2", "2**4", "print(3)"]:
            with self.subTest(s=s), self.assertRaises(ValueError):
                calc.calculate(s)

    def test_batch(self):
        for k, v in ROW.items():
            self.assertEqual(calc.balance({**ROW, k: None}),
                             dict(field=k, status="solved", value=str(v)))
        self.assertEqual(calc.balance(ROW)["status"], "balanced")
        self.assertEqual(calc.balance(dict(ROW, closing=10)),
                         dict(status="mismatch", expected="9", actual="10"))
        self.assertEqual(calc.balance(dict(ROW, opening=0, received=None))["value"], "14")
        high = dict(ROW, opening=10**18-1, issued=0, closing=None)
        self.assertEqual(calc.balance(high)["status"], "infeasible")
        self.assertEqual(calc.balance(dict(ROW, opening=20, received=None))["candidate"], "-6")
        self.assertEqual(len(calc.dispatch({"balances": [ROW]*64})), 64)

    def test_invalid_rows(self):
        bad = [{}, dict(ROW, extra=0), dict(ROW, issued=None, received=None)]
        bad.extend(dict(ROW, issued=v) for v in [True, -1, 10**18, "0", 1.5])
        for rows in [[], [ROW]*65, *[[ROW, v] for v in bad]]:
            with self.assertRaises(ValueError):
                calc.dispatch({"balances": rows})

    def test_runtime_source(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self.assertTrue({a.name for a in node.names} <= {"re", "json", "sys"})
            if isinstance(node, ast.ImportFrom):
                self.assertEqual(node.module, "fractions")
            if isinstance(node, (ast.Name, ast.Attribute)):
                name = node.id if isinstance(node, ast.Name) else node.attr
                self.assertNotIn(name, {"eval", "exec", "compile", "__import__", "open",
                                        "getattr", "globals", "locals", "breakpoint"})

    def test_cli(self):
        def run(data, code):
            p = subprocess.run([sys.executable, "-I", "-B", "-S", str(SCRIPT)],
                               input=data, cwd=tmp, capture_output=True, timeout=10)
            self.assertEqual((p.returncode, p.stderr), (code, b""))
            self.assertEqual(list(Path(tmp).iterdir()), [])
            return p.stdout

        with tempfile.TemporaryDirectory() as tmp:
            data = b'{"expression":"1/3"}'.ljust(16384)
            answer = run(data, 0)
            self.assertEqual(json.loads(answer), {"value": "1/3"})
            self.assertEqual(answer, run(data, 0))
            for raw in [data+b" ", b"\xff", b'{"expression":"PRIVATE_MARKER"}',
                        b'{"expression":"2","expression":"3"}', b'{"expression":NaN}',
                        b'{"expression":"2","other":1}', b'[]',
                        json.dumps({"balances": [ROW, {}]}).encode()]:
                output = run(raw, 2)
                self.assertEqual(set(json.loads(output)), {"error"})
                self.assertNotIn(b"PRIVATE_MARKER", output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
