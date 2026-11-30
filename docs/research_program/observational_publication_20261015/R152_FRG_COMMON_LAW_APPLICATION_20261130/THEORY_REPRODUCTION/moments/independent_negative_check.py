"""Reproduce the already-executed R152 direct Fraction witness check.

The original check ran as an inline Python script. This preserves its arithmetic,
iteration order and report structure; only file-path binding is parameterized.
It imports no SymPy and executes no native HTT job.
"""
from fractions import Fraction
from pathlib import Path
import argparse
import json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path(__file__).resolve().parent
    parser.add_argument("--inputs", type=Path, default=base / "SELECTED_NATIVE_INPUTS.json")
    parser.add_argument("--results", type=Path, default=base / "PROTOTYPE_RESULTS.json")
    parser.add_argument("--output", type=Path, default=base / "INDEPENDENT_NEGATIVE_CHECK.json")
    args = parser.parse_args()
    inputs = json.loads(args.inputs.read_text())
    results = json.loads(args.results.read_text())
    pairs = ((0,0),(1,1),(2,2),(0,1),(0,2),(1,2))
    records = []
    for source, row in zip(inputs["selected_rows"], results["native_selected"]["rows"]):
        assert (source["job"],source["ray"]) == (row["job"],row["ray"])
        m = []
        for raw in source["raw_native_hex"]:
            mat = [[Fraction(0) for _ in range(3)] for _ in range(3)]
            for (a,b), x in zip(pairs,raw):
                mat[a][b] = mat[b][a] = Fraction.from_float(float.fromhex(x))
            m.append(mat)
        witness = row["full3D"]["negative_witness"]
        v = [Fraction(x[0]) for x in witness["vector"]]
        q = sum((v[3*i+a] * m[i+j][a][b] * v[3*j+b]
                 for i in range(4) for j in range(4)
                 for a in range(3) for b in range(3)), Fraction(0))
        expected = Fraction(witness["quadratic"])
        assert q == expected and q < 0
        norm = sum((x*x for x in v), Fraction(0))
        degree = max(i//3 for i,x in enumerate(v) if x)
        records.append({
            "job": source["job"], "ray": source["ray"],
            "direct_fraction_evaluation_equals_saved": True,
            "sign": -1, "degree": degree,
            "coefficient_norm_scaled_quadratic_approx": float(q/norm),
        })
        print(source["job"], source["ray"], "degree", degree, "q/norm", float(q/norm))
    args.output.write_text(json.dumps({
        "method": "direct fractions.Fraction 7x3x3 polynomial evaluation from native hex; no SymPy imported",
        "count": len(records), "all_passed": True, "records": records,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
