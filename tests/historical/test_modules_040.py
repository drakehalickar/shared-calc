import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
name = json.loads((root/"plugin.json").read_bytes())["name"]
script = root/"skills"/name/"scripts/shared_calc.py"


def run(request):
    p = subprocess.run([sys.executable,"-I","-B","-S",str(script)],
                       input=json.dumps(request).encode(), capture_output=True, timeout=5)
    assert p.returncode == 0 and not p.stderr
    return json.loads(p.stdout)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without optimization")
    tests = {
        "numerical": ({"numerical":{"op":"root","coeff":[-1,1],"bounds":[0,2],"digits":5,"max_iterations":8}},"estimate","1"),
        "base": ({"expression":"1/3+1/6"}, "value", "0.5"),
        "algebra": ({"algebra":{"domain":"Q","quadratic":[1,0,-1]}}, "roots", ["-1","1"]),
        "calculus": ({"symbolic":{"op":"definite","terms":[[1,1]],"bounds":[0,1]}}, "value","1/2"),
        "matrix": ({"symbolic":{"op":"inverse","a":[[2]]}}, "matrix",[["1/2"]])
    }
    expected = list(tests) if name == "shared-calc" else [name.removeprefix("shared-calc-")]
    assert run({"capabilities":True}) == dict(status="ok",version="0.4.0",
                                              modules={m:"0.4.0" for m in expected})
    for mod,(request,key,value) in tests.items():
        result = run(request)
        if mod in expected:
            assert result[key] == value
        else:
            assert result == dict(status="unsupported",reason="module_missing",module=mod)
    print(name, "capabilities and all five routes OK")
