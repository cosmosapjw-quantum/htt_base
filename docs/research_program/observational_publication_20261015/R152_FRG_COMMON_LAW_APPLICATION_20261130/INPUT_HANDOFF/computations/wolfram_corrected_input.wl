(* Input supplied in the corrected exact Wolfram evaluation.
   The zero-degree polynomial monomial is the constant 1, including at j=0. *)
Module[{zz, poly, coeff, mass, momentdiff},
  poly = Expand[(zz - 1)^7 (zz - 8) (zz - 16)];
  coeff = CoefficientList[poly, zz];
  mass = Total[Map[Max[#, 0] &, coeff]];
  momentdiff = Prepend[
    Table[Sum[coeff[[j + 1]] j^k, {j, 0, 9}]/mass, {k, 1, 6}],
    Total[coeff]/mass
  ];
  <|
    "degreeZeroUsesConstantMonomialOne" -> True,
    "momentDifferences0to6DivLogPowers" -> momentdiff,
    "mass" -> mass,
    "H1Difference" -> (poly /. zz -> 2)/mass,
    "H3Difference" -> (poly /. zz -> 8)/mass,
    "H4Difference" -> (poly /. zz -> 16)/mass
  |>
]
