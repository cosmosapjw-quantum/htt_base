"""R5 exact computational prototype; real rational data only.

This file constructs/checks finite moment certificates. It is not a native
solver, does not alter input arrays, and does not establish a continuum law.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import sympy as s


def exact_binary(value):
    """Interpret a finite native binary float exactly, never via decimal text."""
    x = float(value)
    if not np.isfinite(x):
        raise ValueError("finite binary floating value required")
    q = Fraction.from_float(x)
    return s.Rational(q.numerator, q.denominator)


def psd_exact(matrix):
    """Decisive real rational PSD elimination with an exact negative witness."""
    a = s.Matrix(matrix)
    n = a.rows
    if a.cols != n or a != a.T or any(x.is_Rational is not True for x in a):
        raise ValueError("real symmetric rational matrix required")
    if not n:
        return {"psd": True, "rank": 0, "basis": []}
    for i in range(n):
        if a[i, i] < 0:
            v = s.eye(n)[:, i]
            return {"psd": False, "vector": v, "quadratic": a[i, i]}
        if a[i, i] == 0:
            for j in range(n):
                if a[i, j] != 0:
                    v = s.zeros(n, 1)
                    v[i] = 1
                    v[j] = -a[i, j] / (1 + abs(a[j, j]))
                    q = (v.T * a * v)[0]
                    assert q < 0
                    return {"psd": False, "vector": v, "quadratic": q}
    choices = [i for i in range(n) if a[i, i] > 0]
    if not choices:
        assert a == s.zeros(n)
        return {"psd": True, "rank": 0, "basis": []}
    pivot = choices[0]
    rest = [i for i in range(n) if i != pivot]
    diagonal = a[pivot, pivot]
    b = a.extract(rest, [pivot])
    schur = a.extract(rest, rest) - b * b.T / diagonal
    sub = psd_exact(schur)
    if sub["psd"]:
        return {"psd": True, "rank": 1 + sub["rank"],
                "basis": [pivot] + [rest[i] for i in sub["basis"]]}
    v = s.zeros(n, 1)
    v[pivot] = -(b.T * sub["vector"])[0] / diagonal
    for i, j in enumerate(rest):
        v[j] = sub["vector"][i]
    q = (v.T * a * v)[0]
    assert q == sub["quadratic"] and q < 0
    return {"psd": False, "vector": v, "quadratic": q}


def checked_sequence(sequence):
    m = [s.Matrix(x) for x in sequence]
    if len(m) < 3 or len(m) % 2 != 1:
        raise ValueError("moments through a positive even degree required")
    p = m[0].rows
    if not p or any(x.shape != (p, p) or x != x.T or
                    any(v.is_Rational is not True for v in x) for x in m):
        raise ValueError("same-size real symmetric rational moments required")
    return m, p, (len(m) - 1) // 2


def hankel(moments, degree, shift=0):
    return s.BlockMatrix([[moments[i+j+shift] for j in range(degree+1)]
                          for i in range(degree+1)]).as_explicit()


def solve_range(a, b):
    try:
        x, parameters = a.gauss_jordan_solve(b)
    except ValueError:
        for vector in a.nullspace():
            if vector.T * b != s.zeros(1, b.cols):
                return {"soluble": False, "kernel_vector": vector,
                        "range_obstruction": vector.T * b}
        raise AssertionError("inconsistent symmetric system without a null witness")
    x = x.xreplace({v: s.Integer(0) for v in parameters})
    assert a*x == b
    return {"soluble": True, "solution": x}


def rational_operator(m, next_moment, hcheck):
    p, d = m[0].rows, (len(m)-1)//2
    h, j = hankel(m, d), hankel(m+[next_moment], d, 1)
    indices = hcheck["basis"]
    if not indices:
        assert h == j == s.zeros(h.rows)
        return {"rank": 0, "G": s.zeros(0), "T": s.zeros(0),
                "V": s.zeros(0, p), "all_supplied_moments_exact": True}
    g = h.extract(indices, indices)
    c = g.inv() * h.extract(indices, range(h.cols))
    t = g.inv() * j.extract(indices, indices)
    v = c[:, :p]
    assert h == c.T*g*c and j == c.T*g*t*c
    assert g*t == t.T*g
    assert all(v.T*g*t**k*v == moment for k, moment in enumerate(m+[next_moment]))
    return {"rank": len(indices), "G": g, "T": t, "V": v,
            "basis_indices": indices, "all_supplied_moments_exact": True}


def hamburger_exact(sequence):
    m, p, d = checked_sequence(sequence)
    h = hankel(m, d)
    hcheck = psd_exact(h)
    if not hcheck["psd"]:
        return {"status": "infeasible_exact", "failure": "Hankel_not_PSD",
                "negative_witness": hcheck}
    low, shifted = hankel(m, d-1), hankel(m, d-1, 2)
    for v in low.nullspace():
        if shifted*v != s.zeros(shifted.rows, 1):
            return {"status": "infeasible_exact", "failure": "shift_kernel_incompatible",
                    "kernel_vector": v, "shifted_kernel_image": shifted*v}
    # Construct a symmetric extension independently of the low/shifted criterion.
    upper_pairs = [(i, j) for i in range(p) for j in range(i, p)]
    unknowns = s.symbols(f"x0:{len(upper_pairs)}")
    x = s.zeros(p)
    for (i, j), variable in zip(upper_pairs, unknowns):
        x[i, j] = x[j, i] = variable
    j = hankel(m+[x], d, 1)
    equations = [entry for vector in h.nullspace() for entry in j*vector]
    if equations:
        aa, bb = s.linear_eq_to_matrix(equations, unknowns)
        solutions = s.linsolve((aa, bb), unknowns)
        assert solutions is not s.EmptySet and bool(solutions)
        solution = next(iter(solutions))
    else:
        solution = unknowns
    free = set().union(*(item.free_symbols for item in solution))
    replacement = {variable: item.xreplace({v: s.Integer(0) for v in free})
                   for variable, item in zip(unknowns, solution)}
    x = x.xreplace(replacement)
    return {"status": "feasible_exact", "support": "real_line",
            "next_moment": x, "operator": rational_operator(m, x, hcheck),
            "full_carrier_status": "not_established"}


def hausdorff_exact(sequence, a, b, support_authority):
    m, p, d = checked_sequence(sequence)
    a, b = s.Rational(a), s.Rational(b)
    if not isinstance(support_authority, str) or not support_authority.strip():
        raise ValueError("explicit support authority required")
    if a > b:
        raise ValueError("ordered interval required")
    hcheck = psd_exact(hankel(m, d))
    if not hcheck["psd"]:
        return {"status": "infeasible_exact", "failure": "Hankel_not_PSD",
                "negative_witness": hcheck}
    if a == b:
        if any(moment != a**k*m[0] for k, moment in enumerate(m)):
            return {"status": "infeasible_exact", "failure": "collapsed_interval_mismatch"}
        x = a**(2*d+1)*m[0]
        return {"status": "feasible_exact", "lower": x, "upper": x,
                "next_moment": x, "operator": rational_operator(m, x, hcheck)}
    amin = s.BlockMatrix([[m[i+j+1]-a*m[i+j] for j in range(d)]
                         for i in range(d)]).as_explicit()
    aplus = s.BlockMatrix([[b*m[i+j]-m[i+j+1] for j in range(d)]
                          for i in range(d)]).as_explicit()
    bmin = s.Matrix.vstack(*[m[i+d+1]-a*m[i+d] for i in range(d)])
    bplus = s.Matrix.vstack(*[b*m[i+d]-m[i+d+1] for i in range(d)])
    solved = []
    for name, aa, bb in (("lower", amin, bmin), ("upper", aplus, bplus)):
        check = psd_exact(aa)
        if not check["psd"]:
            return {"status": "infeasible_exact", "failure": name+"_leading_not_PSD",
                    "negative_witness": check}
        solution = solve_range(aa, bb)
        if not solution["soluble"]:
            return {"status": "infeasible_exact", "failure": name+"_range_failure",
                    "range_witness": solution}
        solved.append(solution["solution"])
    lower = a*m[2*d] + bmin.T*solved[0]
    upper = b*m[2*d] - bplus.T*solved[1]
    check = psd_exact(upper-lower)
    if not check["psd"]:
        return {"status": "infeasible_exact", "failure": "empty_M7_interval",
                "lower": lower, "upper": upper, "negative_witness": check}
    x = (lower+upper)/2
    h, j = hankel(m, d), hankel(m+[x], d, 1)
    assert psd_exact(j-a*h)["psd"] and psd_exact(b*h-j)["psd"]
    return {"status": "feasible_exact", "lower": lower, "upper": upper,
            "next_moment": x, "operator": rational_operator(m, x, hcheck),
            "support_authority": support_authority, "full_carrier_status": "not_established"}


def portable(obj):
    if isinstance(obj, s.MatrixBase):
        return [[str(obj[i,j]) for j in range(obj.cols)] for i in range(obj.rows)]
    if isinstance(obj, s.Basic):
        return str(obj)
    if isinstance(obj, dict):
        return {k: portable(v) for k,v in obj.items()}
    if isinstance(obj, (list,tuple)):
        return [portable(v) for v in obj]
    return obj


def fixtures():
    out = {}
    uniform = [s.Matrix([[s.Rational(1,k+1)]]) for k in range(7)]
    out["uniform_interval"] = hausdorff_exact(uniform, 0, 1, "exact uniform fixture")
    assert out["uniform_interval"]["lower"] == s.Matrix([[s.Rational(153,1225)]])
    assert out["uniform_interval"]["upper"] == s.Matrix([[s.Rational(613,4900)]])
    out["uniform_hamburger"] = hamburger_exact(uniform)
    bad = [s.Matrix([[int(k in (0,6))]]) for k in range(7)]
    out["gram_only_failure"] = hamburger_exact(bad)
    assert out["gram_only_failure"]["failure"] == "shift_kernel_incompatible"
    out["gram_only_interval_failure"] = hausdorff_exact(bad, -1, 2, "counterexample test interval")
    assert out["gram_only_interval_failure"]["status"] == "infeasible_exact"
    atoms = [s.Matrix([1,0]), s.Matrix([s.Rational(1,2),s.Rational(1,2)]), s.Matrix([0,1])]
    nodes = [-1,0,2]
    m = [sum((u**k*v*v.T for u,v in zip(nodes,atoms)),s.zeros(2)) for k in range(8)]
    out["singular_noncommuting"] = hausdorff_exact(m[:7], -1, 2, "declared three-atom fixture")
    assert out["singular_noncommuting"]["lower"] == m[7] == out["singular_noncommuting"]["upper"]
    assert out["singular_noncommuting"]["operator"]["rank"] == 3
    out["singular_hamburger"] = hamburger_exact(m[:7])
    out["zero_measure"] = hamburger_exact([s.zeros(2) for _ in range(7)])
    assert out["zero_measure"]["operator"]["rank"] == 0
    collapsed = [s.Rational(1,3)**k*s.eye(2) for k in range(7)]
    out["collapsed_interval"] = hausdorff_exact(collapsed, s.Rational(1,3), s.Rational(1,3), "exact one-atom fixture")
    tiny = psd_exact(s.diag(1,-s.Rational(1,2**200)))
    assert not tiny["psd"] and tiny["quadratic"] < 0
    out["tiny_negative_unclipped"] = tiny
    rejected = False
    try:
        hausdorff_exact(uniform, 0, 1, "")
    except ValueError:
        rejected = True
    assert rejected
    out["missing_support_authority_rejected"] = True
    return out


def native_selected(path):
    source = json.loads(Path(path).read_text())
    out = []
    pairs = ((0,0),(1,1),(2,2),(0,1),(0,2),(1,2))
    for row in source["selected_rows"]:
        m = []
        for raw in row["raw_native_hex"]:
            matrix = s.zeros(3)
            for (i,j), value in zip(pairs,raw):
                matrix[i,j] = matrix[j,i] = exact_binary(float.fromhex(value))
            m.append(matrix)
        direct = hamburger_exact(m)
        outward = np.array([float.fromhex(x) for x in row["outward_hex"]])
        phi = np.arctan2(outward[1],outward[0])
        az = np.array([-np.sin(phi),np.cos(phi),0.0])
        mer = np.cross(az,outward)
        float_basis = np.column_stack((mer,az))
        e = s.Matrix([[exact_binary(x) for x in line] for line in float_basis])
        reduced = [e.T*matrix*e for matrix in m]
        projected = hamburger_exact(reduced)
        out.append({"job":row["job"],"ray":row["ray"],
                    "source_fields_sha256":row["source_fields_sha256"],
                    "full3D":direct,"reduced_screen":projected,
                    "exact_screen_basis":e,
                    "reduced_identity":"exact rational E.T @ raw_native @ E; no intermediate rounding",
                    "native_support_status":"not_supplied",
                    "native_same_witness_B3B4_status":"not_established"})
    return {"selected_rays":len(out),"jobs":len(set(r["job"] for r in out)),
            "input_sha256":hashlib.sha256(Path(path).read_bytes()).hexdigest(),"rows":out,
            "scope":"only the named 14 selected rays; exact stored tuples; no continuum error bound"}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--native-input",type=Path)
    args=parser.parse_args()
    start=time.perf_counter()
    result={"schema":"htt.r152.moment_theory_prototype.1","fixtures":fixtures(),
            "arithmetic":"exact rational SymPy; native inputs use Fraction.from_float",
            "sympy_version":s.__version__,"numpy_version":np.__version__,"native_jobs_executed":0}
    if args.native_input:
        result["native_selected"]=native_selected(args.native_input)
    result["wall_seconds"]=time.perf_counter()-start
    result["source_sha256"]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.output.write_text(json.dumps(portable(result),indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    print(json.dumps({"fixtures":len(result["fixtures"]),"native_selected_rows":result.get("native_selected",{}).get("selected_rays",0),"wall_seconds":result["wall_seconds"]}))


if __name__=="__main__":
    main()
