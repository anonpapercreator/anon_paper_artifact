/-
Bound (3) of the paper: `V/ρ ≤ a + p/2`, with equality if and only if `S = 1` on `[0, a+p]`,
and the bound for random intervals between runs, `V/ρ ≤ a + E[P²]/(2 E[P])`.
-/
import MigrationTiming.Basic

open MeasureTheory intervalIntegral Set

noncomputable section

namespace MigrationTiming

variable {S : ℝ → ℝ}

/-- `H (a+q) - H a ≤ a q + q²/2` for `a, q ≥ 0`. -/
theorem H_window_le (hS : Continuous S) (hle : ∀ t, 0 ≤ t → S t ≤ 1) {a q : ℝ}
    (ha : 0 ≤ a) (hq : 0 ≤ q) : H S (a + q) - H S a ≤ a * q + q ^ 2 / 2 := by
  rw [H_sub hS]
  have h1 : ∫ u in a..a + q, G S u ≤ ∫ u in a..a + q, u :=
    integral_mono_on (by linarith) ((continuous_G hS).intervalIntegrable _ _)
      (continuous_id.intervalIntegrable _ _) fun x hx => G_le_self hS hle (by linarith [hx.1])
  rw [integral_id] at h1
  nlinarith [h1]

/-- Bound (3): `V/ρ = (H (a+p) - H a)/p ≤ a + p/2`. -/
theorem exposure_bound (hS : Continuous S) (hle : ∀ t, 0 ≤ t → S t ≤ 1) {a p : ℝ}
    (ha : 0 ≤ a) (hp0 : 0 < p) : (H S (a + p) - H S a) / p ≤ a + p / 2 := by
  rw [div_le_iff₀ hp0]
  nlinarith [H_window_le hS hle ha hp0.le]

/-- If `S < 1` at some age in `[0, a+p]`, bound (3) is strict. -/
theorem exposure_bound_strict (hS : Continuous S) (hle : ∀ t, 0 ≤ t → S t ≤ 1) {a p : ℝ}
    (ha : 0 ≤ a) (hp0 : 0 < p) {t₀ : ℝ} (ht₀ : t₀ ∈ Icc 0 (a + p)) (hlt : S t₀ < 1) :
    (H S (a + p) - H S a) / p < a + p / 2 := by
  -- first, `G (a+p) < a+p`
  have hGlt : G S (a + p) < a + p := by
    have : ∫ u in (0 : ℝ)..a + p, S u < ∫ _u in (0 : ℝ)..a + p, (1 : ℝ) :=
      integral_lt_integral_of_continuousOn_of_le_of_exists_lt (by linarith) hS.continuousOn
        continuousOn_const (fun x hx => hle x hx.1.le) ⟨t₀, ht₀, hlt⟩
    simpa [G] using this
  -- then the window integral of `G` is below that of the identity
  have h2 : ∫ u in a..a + p, G S u < ∫ u in a..a + p, u :=
    integral_lt_integral_of_continuousOn_of_le_of_exists_lt (by linarith)
      (continuous_G hS).continuousOn continuous_id.continuousOn
      (fun x hx => G_le_self hS hle (by linarith [hx.1]))
      ⟨a + p, ⟨by linarith, le_rfl⟩, hGlt⟩
  rw [integral_id, ← H_sub hS] at h2
  rw [div_lt_iff₀ hp0]
  nlinarith [h2]

/-- Equality in bound (3) holds if and only if `S = 1` on `[0, a+p]`. -/
theorem exposure_bound_eq_iff (hS : Continuous S) (hle : ∀ t, 0 ≤ t → S t ≤ 1) {a p : ℝ}
    (ha : 0 ≤ a) (hp0 : 0 < p) :
    (H S (a + p) - H S a) / p = a + p / 2 ↔ ∀ t ∈ Icc 0 (a + p), S t = 1 := by
  constructor
  · intro heq t ht
    by_contra hne
    have hlt : S t < 1 := lt_of_le_of_ne (hle t ht.1) hne
    exact (exposure_bound_strict hS hle ha hp0 ht hlt).ne heq
  · intro h1
    have hG : ∀ u ∈ Icc a (a + p), G S u = u := by
      intro u hu
      have : ∫ x in (0 : ℝ)..u, S x = ∫ _x in (0 : ℝ)..u, (1 : ℝ) := by
        refine integral_congr fun x hx => ?_
        rw [uIcc_of_le (by linarith [hu.1])] at hx
        exact h1 x ⟨hx.1, by linarith [hx.2, hu.2]⟩
      simpa [G] using this
    have : ∫ u in a..a + p, G S u = ∫ u in a..a + p, u := by
      refine integral_congr fun x hx => ?_
      rw [uIcc_of_le (by linarith)] at hx
      exact hG x hx
    rw [H_sub hS, this, integral_id]
    field_simp
    ring

/-- The bound for random intervals between runs: if `P ≥ 0` has finite mean and variance and
`E[P] > 0`, then `E[H (a+P) - H a] / E[P] ≤ a + E[P²]/(2 E[P])`. -/
theorem exposure_bound_random {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] (hS : Continuous S) (hS0 : ∀ t, 0 ≤ t → 0 ≤ S t)
    (hle : ∀ t, 0 ≤ t → S t ≤ 1) {a : ℝ}
    (ha : 0 ≤ a) {P : Ω → ℝ} (hPm : Measurable P) (hP0 : ∀ ω, 0 ≤ P ω)
    (hPi : Integrable P μ) (hP2 : Integrable (fun ω => P ω ^ 2) μ) (hEP : 0 < ∫ ω, P ω ∂μ) :
    (∫ ω, (H S (a + P ω) - H S a) ∂μ) / (∫ ω, P ω ∂μ) ≤
      a + (∫ ω, P ω ^ 2 ∂μ) / (2 * ∫ ω, P ω ∂μ) := by
  have hbd : ∀ ω, H S (a + P ω) - H S a ≤ a * P ω + P ω ^ 2 / 2 := fun ω =>
    H_window_le hS hle ha (hP0 ω)
  have hnn : ∀ ω, 0 ≤ H S (a + P ω) - H S a := by
    intro ω
    rw [H_sub hS]
    refine integral_nonneg (by linarith [hP0 ω]) fun x hx => ?_
    unfold G
    exact integral_nonneg (by linarith [hx.1]) fun y hy => hS0 y hy.1
  have hBi : Integrable (fun ω => a * P ω + P ω ^ 2 / 2) μ :=
    (hPi.const_mul a).add (hP2.div_const 2)
  have hmeas : AEStronglyMeasurable (fun ω => H S (a + P ω) - H S a) μ :=
    (((continuous_H hS).measurable.comp (measurable_const.add hPm)).sub
      measurable_const).aestronglyMeasurable
  have hHi : Integrable (fun ω => H S (a + P ω) - H S a) μ := by
    refine Integrable.mono' hBi hmeas (Filter.Eventually.of_forall fun ω => ?_)
    rw [Real.norm_eq_abs, abs_of_nonneg (hnn ω)]
    exact hbd ω
  have hint : ∫ ω, (H S (a + P ω) - H S a) ∂μ ≤ ∫ ω, (a * P ω + P ω ^ 2 / 2) ∂μ :=
    integral_mono hHi hBi hbd
  rw [MeasureTheory.integral_add (hPi.const_mul a) (hP2.div_const 2), MeasureTheory.integral_const_mul,
    MeasureTheory.integral_div] at hint
  rw [div_le_iff₀ hEP]
  have : (∫ ω, P ω ^ 2 ∂μ) / (2 * ∫ ω, P ω ∂μ) * (∫ ω, P ω ∂μ) = (∫ ω, P ω ^ 2 ∂μ) / 2 := by
    field_simp
  nlinarith [this]

end MigrationTiming
