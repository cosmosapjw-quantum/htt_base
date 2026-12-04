import Mathlib.LinearAlgebra.Matrix.Rank
import Mathlib.LinearAlgebra.Matrix.Determinant.Basic
import Mathlib.LinearAlgebra.Matrix.Notation
import Mathlib.Data.Real.Basic
import Mathlib.Tactic

namespace R177
noncomputable section

/-- First cyclic diagonal entry of the scaled spatial Ricci tensor. -/
def ric (x y z t : ℝ) : ℝ := ((x+t)^2 - ((y+t)-(z+t))^2)/2

def scalar (x y z t : ℝ) : ℝ := ric x y z t + ric y z x t + ric z x y t

def stf (x y z t : ℝ) : ℝ := ric x y z t - scalar x y z t/3

def normSq (x y z : ℝ) : ℝ := x^2 + y^2 + z^2

theorem A1 (x y t : ℝ) :
    let z := -x-y
    scalar x y z t = -normSq x y z + 3*t^2/2 ∧
    stf x y z t = 2*(x^2 - normSq x y z/3) + t*x ∧
    stf y z x t = 2*(y^2 - normSq x y z/3) + t*y ∧
    stf z x y t = 2*(z^2 - normSq x y z/3) + t*z := by
  dsimp [stf, scalar, ric, normSq]
  exact ⟨by ring, by ring, by ring, by ring⟩

abbrev V3 := ℝ × ℝ × ℝ

def cross (u v : V3) : V3 :=
  (u.2.1 * v.2.2 - u.2.2 * v.2.1,
   u.2.2 * v.1 - u.1 * v.2.2, u.1 * v.2.1 - u.2.1 * v.1)

def diagAct (x y z t : ℝ) (k : V3) : V3 :=
  ((x+t)*k.1, (y+t)*k.2.1, (z+t)*k.2.2)

theorem A2_cross (x y z t : ℝ) (k : V3) :
    cross k (diagAct x y z t k) = cross k (diagAct x y z 0 k) := by
  simp only [cross, diagAct, Prod.mk.injEq]
  exact ⟨by ring, by ring, by ring⟩

def cod (a n₂ n₃ : ℝ) : Matrix (Fin 2) (Fin 2) ℝ := !![-3*a, -n₃; n₂, -3*a]

theorem A2_det (a n₂ n₃ : ℝ) :
    (cod a n₂ n₃).det = 9*a^2 + n₂*n₃ := by
  simp [cod, Matrix.det_fin_two]
  ring

theorem A2_exceptional (a n₂ n₃ : ℝ) (ha : 0 < a) (h : a^2 = -(n₂*n₃)/9) :
    (cod a n₂ n₃).det = 0 ∧ (cod a n₂ n₃) 0 0 ≠ 0 ∧
    (cod a n₂ n₃).rank = 1 ∧ Matrix.vecMul ![n₂, 3*a] (cod a n₂ n₃) = 0 := by
  let M := cod a n₂ n₃
  have h00 : M 0 0 ≠ 0 := by change -3*a ≠ 0; positivity
  have hcol : M.col 0 ≠ 0 := by
    intro hz
    exact h00 (congrFun hz 0)
  have hdep : M.col 1 = (n₃/(3*a)) • M.col 0 := by
    funext i
    fin_cases i
    · change -n₃ = n₃/(3*a)*(-3*a)
      field_simp
    · change -3*a = n₃/(3*a)*n₂
      field_simp
      nlinarith [h]
  have hspan : Submodule.span ℝ (Set.range M.col) = Submodule.span ℝ {M.col 0} := by
    apply le_antisymm
    · apply Submodule.span_le.mpr
      rintro _ ⟨j, rfl⟩
      fin_cases j
      · exact Submodule.subset_span (Set.mem_singleton _)
      · change M.col (1 : Fin 2) ∈ Submodule.span ℝ {M.col 0}
        rw [hdep]
        exact Submodule.smul_mem _ _ (Submodule.subset_span (Set.mem_singleton _))
    · apply Submodule.span_mono
      rintro _ (rfl : _ = _)
      exact ⟨0, rfl⟩
  refine ⟨?_, h00, ?_, ?_⟩
  · rw [A2_det]; nlinarith [h]
  · change M.rank = 1
    rw [Matrix.rank_eq_finrank_span_cols, hspan, finrank_span_singleton hcol]
  · funext i
    fin_cases i <;> simp [Matrix.vecMul, dotProduct, Fin.sum_univ_two, cod] <;> nlinarith [h]

def e : ℝ := 11/16

/-- The fixed source Y contributes the same additive term for every t. -/
def pressure (x y z t : ℝ) : ℝ := e/3 - stf x y z (5/2) + stf x y z t

def p₁ := pressure (-3) 1 2
def p₂ := pressure 1 2 (-3)
def p₃ := pressure 2 (-3) 1

def feasible (t : ℝ) : Prop := 0 ≤ p₁ t ∧ 0 ≤ p₂ t ∧ 0 ≤ p₃ t

def radial (t : ℝ) : ℝ :=
  max 0 (-3 * min ((p₁ t - e/3)/e) (min ((p₂ t - e/3)/e) ((p₃ t - e/3)/e)))

theorem A3_geometry :
    scalar (-3) 1 2 (5/2) = -37/8 ∧ scalar (-3) 1 2 (-5/2) = -37/8 ∧
    (-3 + 5/2 : ℝ) < 0 ∧ (0 : ℝ) < 1+5/2 ∧ (0 : ℝ) < 2+5/2 ∧
    (-3-5/2 : ℝ) < 0 ∧ (1-5/2 : ℝ) < 0 ∧ (2-5/2 : ℝ) < 0 ∧
    stf (-3) 1 2 (5/2) - stf (-3) 1 2 (-5/2) = 5*(-3) ∧
    stf 1 2 (-3) (5/2) - stf 1 2 (-3) (-5/2) = 5*1 ∧
    stf 2 (-3) 1 (5/2) - stf 2 (-3) 1 (-5/2) = 5*2 := by
  norm_num [stf, scalar, ric]

theorem A3_pressures (t : ℝ) :
    p₁ t = 11/48 - 3*(t-5/2) ∧ p₂ t = 11/48 + (t-5/2) ∧
    p₃ t = 11/48 + 2*(t-5/2) := by
  dsimp [p₁,p₂,p₃,pressure,e,stf,scalar,ric]
  exact ⟨by ring, by ring, by ring⟩

theorem A3_trace (t : ℝ) : p₁ t + p₂ t + p₃ t = e := by
  obtain ⟨h₁,h₂,h₃⟩ := A3_pressures t
  rw [h₁,h₂,h₃,e]
  ring

theorem A3_interval (t : ℝ) : feasible t ↔ 229/96 ≤ t ∧ t ≤ 371/144 := by
  obtain ⟨h₁,h₂,h₃⟩ := A3_pressures t
  rw [feasible,h₁,h₂,h₃]
  constructor
  · rintro ⟨u,v,w⟩
    exact ⟨by linarith, by linarith⟩
  · rintro ⟨l,u⟩
    exact ⟨by linarith, by linarith, by linarith⟩

theorem A3_endpoints :
    p₁ (5/2) = e/3 ∧ p₂ (5/2) = e/3 ∧ p₃ (5/2) = e/3 ∧
    p₁ (-5/2) = 731/48 ∧ p₂ (-5/2) = -229/48 ∧ p₃ (-5/2) = -469/48 ∧
    radial (5/2) = 0 ∧ radial (-5/2) = 480/11 := by
  norm_num [radial,p₁,p₂,p₃,pressure,e,stf,scalar,ric,min_def,max_def]

theorem A3_only_positive (t : ℝ) :
    (scalar (-3) 1 2 t + 6 = 2*e ∧ feasible t) ↔ t = 5/2 := by
  rw [A3_interval]
  constructor
  · rintro ⟨g,lo,hi⟩
    dsimp [scalar,ric,e] at g
    have hprod : (t-5/2)*(t+5/2) = 0 := by nlinarith [g]
    rcases mul_eq_zero.mp hprod with h | h <;> linarith
  · rintro rfl
    norm_num [scalar,ric,e]

theorem A4 :
    0 < e ∧ scalar (-3) 1 2 (5/2) + 6 = 2*e ∧ scalar (-3) 1 2 (-5/2) + 6 = 2*e := by
  norm_num [e,scalar,ric]

end
end R177
