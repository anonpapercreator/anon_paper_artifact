/-
The analytic steps of Proposition 5.1 (closed forms).

The paper's proof has three analytic steps, checked here:
* averaging over the uniform phase `U` turns `S(a+pU)` and `G(a+pU)` into window averages;
* `E[min(L, d)] = ∫₀ᵈ P(L > u) du = G d` for a nonnegative lifetime `L` with `S u = P(L > u)`;
* the limits as `p → 0` (fundamental theorem of calculus).
The modelling steps (A1)–(A6), the independence of `L` and `D`, and Little's law are not formalised.
-/
import MigrationTiming.Basic

open MeasureTheory intervalIntegral Set Filter Topology

noncomputable section

namespace MigrationTiming

variable {S : ℝ → ℝ}

/-- `E_U[S(a + pU)] = (G (a+p) - G a)/p` for `U` uniform on `[0,1]`. -/
theorem avg_S (hS : Continuous S) (a : ℝ) {p : ℝ} (hp0 : p ≠ 0) :
    ∫ u in (0 : ℝ)..1, S (a + p * u) = (G S (a + p) - G S a) / p := by
  have h := intervalIntegral.integral_comp_mul_add (a := 0) (b := 1) S hp0 a
  simp only [mul_zero, zero_add, mul_one] at h
  rw [show (fun u => S (a + p * u)) = fun u => S (p * u + a) from funext fun u => by ring_nf,
    h, G_sub hS, add_comm p a, smul_eq_mul, inv_mul_eq_div]

/-- `E_U[G(a + pU)] = (H (a+p) - H a)/p` for `U` uniform on `[0,1]`. -/
theorem avg_G (hS : Continuous S) (a : ℝ) {p : ℝ} (hp0 : p ≠ 0) :
    ∫ u in (0 : ℝ)..1, G S (a + p * u) = (H S (a + p) - H S a) / p := by
  have h := intervalIntegral.integral_comp_mul_add (a := 0) (b := 1) (G S) hp0 a
  simp only [mul_zero, zero_add, mul_one] at h
  rw [show (fun u => G S (a + p * u)) = fun u => G S (p * u + a) from funext fun u => by ring_nf,
    h, H_sub hS, add_comm p a, smul_eq_mul, inv_mul_eq_div]

/-- As `p → 0`, `(G (a+p) - G a)/p → S a`. -/
theorem limit_C (hS : Continuous S) (a : ℝ) :
    Tendsto (fun p => (G S (a + p) - G S a) / p) (𝓝[≠] 0) (𝓝 (S a)) := by
  have h := (hasDerivAt_iff_tendsto_slope_zero.1 (hasDerivAt_G hS a))
  refine h.congr fun t => ?_
  simp [smul_eq_mul, div_eq_inv_mul]

/-- As `p → 0`, `(H (a+p) - H a)/p → G a`. -/
theorem limit_V (hS : Continuous S) (a : ℝ) :
    Tendsto (fun p => (H S (a + p) - H S a) / p) (𝓝[≠] 0) (𝓝 (G S a)) := by
  have h := (hasDerivAt_iff_tendsto_slope_zero.1 (hasDerivAt_H hS a))
  refine h.congr fun t => ?_
  simp [smul_eq_mul, div_eq_inv_mul]

/-- `E[min(L, d)] = ∫₀ᵈ P(L > u) du` for a nonnegative random lifetime `L` and `d ≥ 0`. With
`S u = P(L > u)` the right side is `G d`. -/
theorem expected_min {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω} [IsProbabilityMeasure μ]
    {L : Ω → ℝ} (hLm : Measurable L) (hL0 : ∀ ω, 0 ≤ L ω) {d : ℝ} (hd : 0 ≤ d) :
    ∫ ω, min (L ω) d ∂μ = ∫ u in (0 : ℝ)..d, μ.real {ω | u < L ω} := by
  have hmeas : Measurable fun ω => min (L ω) d := hLm.min measurable_const
  have hint : Integrable (fun ω => min (L ω) d) μ := by
    refine Integrable.mono' (integrable_const d) hmeas.aestronglyMeasurable
      (Eventually.of_forall fun ω => ?_)
    rw [Real.norm_eq_abs, abs_of_nonneg (le_min (hL0 ω) hd)]
    exact min_le_right _ _
  rw [hint.integral_eq_integral_meas_lt (Eventually.of_forall fun ω => le_min (hL0 ω) hd)]
  -- the integrand equals `μ.real {u < L}` on `(0, d)` and vanishes for `u ≥ d`
  have hfun : ∀ u ∈ Ioi (0 : ℝ), μ.real {ω | u < min (L ω) d} =
      (Ioo 0 d).indicator (fun u => μ.real {ω | u < L ω}) u := by
    intro u hu
    by_cases h : u < d
    · rw [indicator_of_mem (show u ∈ Ioo (0 : ℝ) d from ⟨hu, h⟩)]
      congr 1; ext ω; simp [lt_min_iff, h]
    · rw [indicator_of_notMem (show u ∉ Ioo (0 : ℝ) d from fun hm => h hm.2)]
      have : {ω | u < min (L ω) d} = ∅ := by
        ext ω
        simp only [mem_empty_iff_false, iff_false]
        intro hlt
        exact h (lt_of_lt_of_le hlt (min_le_right _ _))
      rw [this]
      simp
  rw [setIntegral_congr_fun measurableSet_Ioi hfun, setIntegral_indicator measurableSet_Ioo,
    inter_eq_right.2 Ioo_subset_Ioi_self, ← integral_Ioc_eq_integral_Ioo,
    intervalIntegral.integral_of_le hd]

end MigrationTiming
