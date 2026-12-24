/-
Proposition 5.3 (periodic runs against a fixed delay) and the remark after it.

If `S > 0` is differentiable with hazard `h > 0` nonincreasing on `[0, ∞)`, then for every `(a, p)`
with `p > 0` there is a delay `d ∈ [a, a+p]` with the same archive write rate
(`S d = E[S(D)]`) and no greater unprotected volume (`G d ≤ E[G(D)]`), for `D = a + pU`.
The remark: the same holds for any random delay `D` with values in a bounded interval of `[0, ∞)`.

The proof here uses the tangent-line form of Jensen's inequality,
`G t ≥ G d - (S t - S d) / h(d)` for all `t ≥ 0`, which is the convexity of `G ∘ S⁻¹` used in the
paper written without the inverse function.
-/
import MigrationTiming.Basic
import MigrationTiming.WindowHazard

open MeasureTheory intervalIntegral Set Filter Topology

noncomputable section

namespace MigrationTiming

variable {S : ℝ → ℝ}

theorem S_antitone (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t)
    (hhz : ∀ t, 0 ≤ t → 0 < hz S t) : AntitoneOn S (Ici 0) := by
  refine antitoneOn_of_deriv_nonpos (convex_Ici 0) hS.continuous.continuousOn
    (fun x _ => (hS x).differentiableWithinAt) ?_
  rw [interior_Ici]
  intro x hx
  rw [deriv_eq_neg_hz_mul hpos (le_of_lt hx)]
  nlinarith [hpos x (le_of_lt hx), hhz x (le_of_lt hx)]

/-- Tangent-line inequality: `G d - (S t - S d) / h(d) ≤ G t` for all `t, d ≥ 0`. -/
theorem tangent_le (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t)
    (hhz : ∀ t, 0 ≤ t → 0 < hz S t) (hanti : AntitoneOn (hz S) (Ici 0)) {d t : ℝ}
    (hd : 0 ≤ d) (ht : 0 ≤ t) : G S d - (S t - S d) / hz S d ≤ G S t := by
  have hzd := hhz d hd
  set ψ : ℝ → ℝ := fun x => G S x - G S d + (S x - S d) / hz S d with hψ
  have hder : ∀ x, HasDerivAt ψ (S x + deriv S x / hz S d) x := fun x =>
    (((hasDerivAt_G hS.continuous x).sub (hasDerivAt_const x (G S d))).add
      (((hS x).hasDerivAt.sub (hasDerivAt_const x (S d))).div_const (hz S d))).congr_deriv
      (by ring)
  have hψd : ψ d = 0 := by simp [hψ]
  have hsign : ∀ x, 0 ≤ x → S x + deriv S x / hz S d = S x * (hz S d - hz S x) / hz S d := by
    intro x hx
    rw [deriv_eq_neg_hz_mul hpos hx]
    field_simp
    ring
  suffices 0 ≤ ψ t by
    simp only [hψ] at this
    linarith
  rcases le_total d t with h | h
  · -- on `[d, ∞)` the derivative is nonnegative
    have hm : MonotoneOn ψ (Ici d) := by
      refine monotoneOn_of_deriv_nonneg (convex_Ici d)
        (fun x _ => (hder x).continuousAt.continuousWithinAt)
        (fun x _ => (hder x).differentiableAt.differentiableWithinAt) ?_
      rw [interior_Ici]
      intro x hx
      have hx0 : 0 ≤ x := le_trans hd (le_of_lt hx)
      rw [(hder x).deriv, hsign x hx0]
      have : hz S x ≤ hz S d := hanti (show (0:ℝ) ≤ d from hd) (show (0:ℝ) ≤ x from hx0) hx.le
      exact div_nonneg (mul_nonneg (hpos x hx0).le (by linarith)) hzd.le
    have := hm (Set.self_mem_Ici) (show t ∈ Ici d from h) h
    linarith
  · -- on `[0, d]` the derivative is nonpositive
    have hm : AntitoneOn ψ (Icc 0 d) := by
      refine antitoneOn_of_deriv_nonpos (convex_Icc 0 d)
        (fun x _ => (hder x).continuousAt.continuousWithinAt)
        (fun x _ => (hder x).differentiableAt.differentiableWithinAt) ?_
      rw [interior_Icc]
      intro x hx
      have hx0 : 0 ≤ x := le_of_lt hx.1
      rw [(hder x).deriv, hsign x hx0]
      have : hz S d ≤ hz S x := hanti (show (0:ℝ) ≤ x from hx0) (show (0:ℝ) ≤ d from hd) hx.2.le
      exact div_nonpos_of_nonpos_of_nonneg
        (mul_nonpos_of_nonneg_of_nonpos (hpos x hx0).le (by linarith)) hzd.le
    have := hm ⟨ht, h⟩ (right_mem_Icc.2 hd) h
    linarith

/-- Proposition 5.3 for periodic runs, `D = a + pU` with `U` uniform on `[0, 1]`. -/
theorem prop_fixed_delay (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t)
    (hhz : ∀ t, 0 ≤ t → 0 < hz S t) (hanti : AntitoneOn (hz S) (Ici 0)) {a p : ℝ}
    (ha : 0 ≤ a) (hp0 : 0 < p) :
    ∃ d ∈ Icc a (a + p), S d = (G S (a + p) - G S a) / p ∧
      G S d ≤ (H S (a + p) - H S a) / p := by
  have hSc := hS.continuous
  have hSa := S_antitone hS hpos hhz
  -- the window average of `S` lies between `S (a+p)` and `S a`
  have hlo : p * S (a + p) ≤ G S (a + p) - G S a := by
    rw [G_sub hSc]
    have := integral_mono_on (μ := volume) (show a ≤ a + p by linarith)
      (intervalIntegrable_const (c := S (a + p))) (hSc.intervalIntegrable a (a + p))
      (fun x hx => hSa (show (0:ℝ) ≤ x by linarith [hx.1]) (show (0:ℝ) ≤ a + p by linarith) hx.2)
    simpa using this
  have hhi : G S (a + p) - G S a ≤ p * S a := by
    rw [G_sub hSc]
    have := integral_mono_on (μ := volume) (show a ≤ a + p by linarith)
      (hSc.intervalIntegrable a (a + p)) (intervalIntegrable_const (c := S a))
      (fun x hx => hSa (show (0:ℝ) ≤ a from ha) (show (0:ℝ) ≤ x by linarith [hx.1]) hx.1)
    simpa using this
  set m := (G S (a + p) - G S a) / p with hm
  have hmI : m ∈ Icc (S (a + p)) (S a) := by
    constructor
    · rw [hm, le_div_iff₀ hp0]; linarith
    · rw [hm, div_le_iff₀ hp0]; linarith
  obtain ⟨d, hdI, hdS⟩ := intermediate_value_Icc' (show a ≤ a + p by linarith)
    hSc.continuousOn hmI
  refine ⟨d, hdI, hdS, ?_⟩
  have hd0 : 0 ≤ d := le_trans ha hdI.1
  -- integrate the tangent-line inequality over the window
  have hint : ∫ t in a..a + p, (G S d - (S t - S d) / hz S d) ≤ ∫ t in a..a + p, G S t :=
    integral_mono_on (show a ≤ a + p by linarith)
      ((continuous_const.sub ((hSc.sub continuous_const).div_const _)).intervalIntegrable _ _)
      ((continuous_G hSc).intervalIntegrable _ _)
      (fun t ht => tangent_le hS hpos hhz hanti hd0 (by linarith [ht.1]))
  have hlin : ∫ t in a..a + p, (G S d - (S t - S d) / hz S d) =
      p * G S d - ((G S (a + p) - G S a) - p * S d) / hz S d := by
    have hf : (fun t => G S d - (S t - S d) / hz S d) =
        fun t => (G S d + S d / hz S d) - (hz S d)⁻¹ * S t := funext fun t => by ring
    rw [hf, intervalIntegral.integral_sub intervalIntegrable_const
        ((hSc.intervalIntegrable _ _).const_mul _), intervalIntegral.integral_const,
      intervalIntegral.integral_const_mul, ← G_sub hSc, smul_eq_mul]
    have := (hhz d hd0).ne'
    field_simp
    ring
  rw [hlin, ← H_sub hSc] at hint
  have hpm : p * S d = G S (a + p) - G S a := by rw [hdS, hm]; field_simp
  rw [hpm, sub_self, zero_div, sub_zero] at hint
  rw [le_div_iff₀ hp0]
  linarith

/-- The remark after Proposition 5.3: the conclusion holds for any random delay `D` with values in
`[lo, hi] ⊆ [0, ∞)`. -/
theorem prop_fixed_delay_general {Ω : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    [IsProbabilityMeasure μ] (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t)
    (hhz : ∀ t, 0 ≤ t → 0 < hz S t) (hanti : AntitoneOn (hz S) (Ici 0)) {lo hi : ℝ}
    (hlo0 : 0 ≤ lo) {D : Ω → ℝ} (hDm : Measurable D) (hDI : ∀ ω, D ω ∈ Icc lo hi) :
    ∃ d ∈ Icc lo hi, S d = ∫ ω, S (D ω) ∂μ ∧ G S d ≤ ∫ ω, G S (D ω) ∂μ := by
  have hSc := hS.continuous
  have hSa := S_antitone hS hpos hhz
  have hle : lo ≤ hi := by
    obtain ⟨ω⟩ : Nonempty Ω := by
      by_contra h
      rw [not_nonempty_iff] at h
      have h1 := measure_univ (μ := μ)
      rw [Set.univ_eq_empty_iff.2 h, measure_empty] at h1
      exact zero_ne_one h1
    exact (hDI ω).1.trans (hDI ω).2
  -- integrability of bounded continuous functions of `D`
  have hbound : ∀ f : ℝ → ℝ, Continuous f → Integrable (fun ω => f (D ω)) μ := by
    intro f hf
    obtain ⟨C, hC⟩ := (isCompact_Icc (a := lo) (b := hi)).exists_bound_of_continuousOn
      hf.continuousOn
    exact Integrable.mono' (integrable_const C) (hf.measurable.comp hDm).aestronglyMeasurable
      (Eventually.of_forall fun ω => hC _ (hDI ω))
  have hiS := hbound S hSc
  have hiG := hbound (G S) (continuous_G hSc)
  set m := ∫ ω, S (D ω) ∂μ with hm
  have hmI : m ∈ Icc (S hi) (S lo) := by
    constructor
    · have := integral_mono (integrable_const (S hi)) hiS fun ω =>
        hSa (show (0:ℝ) ≤ D ω by linarith [(hDI ω).1]) (show (0:ℝ) ≤ hi by linarith) (hDI ω).2
      simpa using this
    · have := integral_mono hiS (integrable_const (S lo)) fun ω =>
        hSa (show (0:ℝ) ≤ lo from hlo0) (show (0:ℝ) ≤ D ω by linarith [(hDI ω).1]) (hDI ω).1
      simpa using this
  obtain ⟨d, hdI, hdS⟩ := intermediate_value_Icc' hle hSc.continuousOn hmI
  refine ⟨d, hdI, hdS, ?_⟩
  have hd0 : 0 ≤ d := le_trans hlo0 hdI.1
  have hf : (fun ω => G S d - (S (D ω) - S d) / hz S d) =
      fun ω => (G S d + S d / hz S d) - (hz S d)⁻¹ * S (D ω) := funext fun ω => by ring
  have hi1 : Integrable (fun ω => (G S d + S d / hz S d) - (hz S d)⁻¹ * S (D ω)) μ :=
    (integrable_const _).sub (hiS.const_mul _)
  have hint : ∫ ω, ((G S d + S d / hz S d) - (hz S d)⁻¹ * S (D ω)) ∂μ ≤ ∫ ω, G S (D ω) ∂μ :=
    integral_mono hi1 hiG fun ω => by
      have := tangent_le hS hpos hhz hanti hd0 (show 0 ≤ D ω by linarith [(hDI ω).1])
      have e : G S d - (S (D ω) - S d) / hz S d =
          (G S d + S d / hz S d) - (hz S d)⁻¹ * S (D ω) := congrFun hf ω
      linarith
  rw [MeasureTheory.integral_sub (integrable_const _) (hiS.const_mul _), MeasureTheory.integral_const,
    MeasureTheory.integral_const_mul, ← hm, ← hdS] at hint
  have := (hhz d hd0).ne'
  have e2 : (hz S d)⁻¹ * S d = S d / hz S d := by field_simp
  simp only [probReal_univ, one_smul] at hint
  linarith

end MigrationTiming
