"""Check the actual frozen and experimental temporal-median expressions and foreground paths."""
import argparse
import ast
from contextlib import nullcontext
from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys
from unittest.mock import patch
import warnings

import cv2
import numpy as np

VENDOR = Path("video_observer_offline060/vendor/P2_24")
MODULE = VENDOR / "if16_research/nominate.py"


def expression(repo):
    tree = ast.parse((repo / MODULE).read_bytes())
    function, = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "foreground"]
    assign, = [n for n in ast.walk(function) if isinstance(n, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == "bg" for t in n.targets)]
    return compile(ast.Expression(assign.value), "<frozen median expression>", "eval")


def eval_median(code, inputs):
    warps = [(image, None) for image in inputs]
    original = [img.tobytes() for img in inputs]
    stack = np.stack
    observed = []
    def own_stack(arrays):
        result = stack(arrays)
        assert result.flags.owndata and all(not np.shares_memory(result, a) for a in arrays)
        observed.append((result.shape, str(result.dtype)))
        return result
    with warnings.catch_warnings(record=True) as found, patch.object(np, "stack", own_stack):
        warnings.simplefilter("always")
        try:
            out = eval(code, {"np": np, "warps": warps})
            receipt = {"dtype": str(out.dtype), "sha256": sha256(out.tobytes()).hexdigest(),
                       "shape": out.shape}
        except (ValueError, TypeError) as error:
            receipt = {"error_type": type(error).__name__, "message": str(error)}
    assert original == [img.tobytes() for img in inputs]
    return receipt | {"stacks": observed, "warning_types": [type(w.message).__name__ for w in found]}


def numeric(base, candidate):
    base_code, cand_code = expression(base), expression(candidate)
    trials = {}
    rng = np.random.default_rng(80734)
    for dtype in (np.float32, np.float64, np.float16, np.uint8, np.int16):
        for count in range(1, 9):
            planes = rng.integers(0, 15, size=(count, 12, 19, 3)).astype(dtype)
            if np.issubdtype(dtype, np.floating):
                planes /= 15
            trials[f"{np.dtype(dtype).name}-{count}"] = list(planes)
    for count in (3, 4, 7, 8):
        special = np.array([0x00000000, 0x80000000, 0x7FC00011, 0x7FC00021,
                            0x7F800000, 0xFF800000, 0x00000001, 0x00800000], dtype=np.uint32)
        rng.shuffle(special)
        values = np.array([np.roll(special.view(np.float32),i) for i in range(count)]).reshape(count, 2, 2, 2)
        trials[f"float32_special_{count}"] = list(values)
    trials["empty"] = []
    trials["incompatible_shapes"] = [np.ones((3, 5),np.float32), np.ones((4, 5),np.float32)]
    report = {}
    for label, planes in trials.items():
        first, second = (eval_median(code, planes) for code in (base_code,cand_code))
        assert first == second, (label, first, second)
        report[label] = first
    return report


def foreground(repo):
    sys.path.insert(0, str(repo / VENDOR))
    nomination = importlib.import_module("if16_research.nominate")
    rng = np.random.default_rng(2511)
    cv2.setNumThreads(1)
    images = rng.integers(0,256,(10,48,64,3),dtype=np.uint8)
    frames = [{"rgb":p,"gray":cv2.cvtColor(p,cv2.COLOR_BGR2GRAY),"sharpness":20}
              for p in images]
    keys = [str(i) for i in range(len(frames))]
    original = images.tobytes()
    outputs = {}
    for mode, count in (("native",10),("no_registration",10),("few_neighbors",2),("mixed_registration",10),
                        ("quality_abstention",10)):
        attempt = 0
        def simulated_register(*_):
            nonlocal attempt
            attempt += 1
            if mode == "no_registration" or (mode == "mixed_registration" and attempt % 3 == 0):
                return None
            return np.array([[1,0,0],[0,1,0]],dtype=np.float32)
        scope = nullcontext() if mode == "native" else patch.object(nomination,"register", simulated_register)
        active = [r.copy() for r in frames[:count]]
        if mode == "quality_abstention":
            active[0]["sharpness"] = 0
        with scope:
            rows=nomination.foreground(active,keys[:count],nomination.RULES["local"])
        payload=json.dumps(rows,sort_keys=True,separators=(",",":")).encode()
        outputs[mode]={"digest":sha256(payload).hexdigest(),
                       "states":[r["state"] for r in rows],
                       "comparison_counts":[len(r["comparisons"]) for r in rows]}
    assert images.tobytes() == original
    return outputs


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("candidate",type=Path,nargs="?")
    args=p.parse_args()
    if args.candidate:
        print(json.dumps(numeric(args.base,args.candidate),indent=2))
    else:
        print(json.dumps(foreground(args.base),indent=2))


if __name__=="__main__":
    main()
