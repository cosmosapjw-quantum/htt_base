"""C9 discriminators against the supplied C8 production copies.

Run from r152_code with PYTHONPATH=. python -B ../r152_review/reproduce_findings.py.
This writes only a review receipt; production code is not modified.
"""
import json
from pathlib import Path

import numpy as np
from htt.obsstat.law_completion import LawContext, FiniteLawRegion, ContextObservation, compatibility_radius
from htt.obsstat.law_diagram import FiniteLaw, ConditionalKernel, connection_error, total_variation

c = LawContext("L", "S")
p = FiniteLaw(("x",), ((0,),), np.array([1.0]), c)
k1 = ConditionalKernel(("x",), ("y",), ((0,),), ((0,), (1,)),
                       np.array([[1.0, 0.0]]), np.array([True]), c)
l1 = ConditionalKernel(("x",), ("y",), ((0,),), ((0,), (1,)),
                       np.array([[0.5, 0.5]]), np.array([True]), c)
k2 = ConditionalKernel(("y",), ("z",), ((0,),), ((0,), (1,)),
                       np.array([[1.0, 0.0]]), np.array([True]), c)
l2 = ConditionalKernel(("y",), ("z",), ((0,),), ((0,), (1,)),
                       np.array([[1.0, 0.0]]), np.array([True]), c)
claimed = connection_error(p, [k1, k2], [l1, l2])
try:
    l2.push(l1.push(p))
except ValueError as exc:
    actual_composition = {"status": "rejected", "reason": str(exc)}
else:
    actual_composition = {"status": "unexpectedly_accepted"}
l2_complete = ConditionalKernel(("y",), ("z",), ((0,), (1,)), ((0,), (1,)),
                               np.eye(2), np.array([True, True]), c)
completed_tv = total_variation(k2.push(k1.push(p)), l2_complete.push(l1.push(p)))
assert claimed["terminal_probability_bound"] == 0.0
assert actual_composition["status"] == "rejected"
assert completed_tv == 0.5

# p0+p1=1, p1=a, 0<=a<=1/5. An independent restriction of the base law.
region = FiniteLawRegion(
    ("p0", "p1"), c,
    np.array([[1.0, 1.0, 0.0], [0.0, 1.0, -1.0]]), np.array([1.0, 0.0]),
    np.zeros((0, 3)), np.array([]), ("all",), np.array([1.0]), (0, 0),
    auxiliary_upper_bounds=(0.2,),
)
observed = ContextObservation("identity-context", np.eye(2), np.array([0.0, 1.0]), 0.1, c.source_id)
radius = compatibility_radius(region, [observed])
base_maximum = region.linear_bounds([0.0, 1.0])["upper"]
assert base_maximum == 0.2
assert radius["minimum_relative_radius"] == 0.0
assert radius["witness"] == [0.0, 1.0]
assert 1.0 - base_maximum == 0.8

receipt = {
    "finding_1": {"returned_bound": claimed, "actual_comparison_chain": actual_composition,
                  "TV_after_permissible_missing_row_completion": completed_tv},
    "finding_2": {"base_p1_upper": base_maximum, "returned": radius,
                  "true_minimum_relative_radius": 8.0,
                  "derivation": "TV((1-p1,p1),(0,1))=1-p1>=4/5; divide by 1/10."},
}
Path(__file__).with_name("REPRO_RESULTS.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps(receipt, indent=2))
