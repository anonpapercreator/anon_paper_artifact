/-
The lemma stated after Proposition 5.2: if the hazard `h` is nonincreasing on `[0, ∞)`, then so is the
window hazard `h_p` for every `p > 0`.
-/
import MigrationTiming.Basic

open MeasureTheory intervalIntegral Set Filter Topology

noncomputable section

namespace MigrationTiming

variable {S : ℝ → ℝ}

theorem deriv_eq_neg_hz_mul (hpos : ∀ t, 0 ≤ t → 0 < S t) {t : ℝ} (ht : 0 ≤ t) :
    deriv S t = - hz S t * S t := by
  unfold hz
  have := (hpos t ht).ne'
  field_simp

/-- `S a - S (a+p) ≤ h(a) (G (a+p) - G a)` when `h` is nonincreasing on `[0, ∞)`. -/
theorem window_le_left (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t)
    (hanti : AntitoneOn (hz S) (Ici 0)) {a p : ℝ} (ha : 0 ≤ a) (hp0 : 0 ≤ p) :
    S a - S (a + p) ≤ hz S a * (G S (a + p) - G S a) := by
  set φ : ℝ → ℝ := fun t => S a - S t - hz S a * (G S t - G S a) with hφ
  have hd : ∀ t, HasDerivAt φ (- deriv S t - hz S a * S t) t := fun t =>
    ((hasDerivAt_const t (S a)).sub (hS t).hasDerivAt).sub
      (((hasDerivAt_G hS.continuous t).sub (hasDerivAt_const t (G S a))).const_mul (hz S a))
      |>.congr_deriv (by ring)
  have hmono : AntitoneOn φ (Ici a) := by
    refine antitoneOn_of_deriv_nonpos (convex_Ici a)
      (fun x _ => (hd x).continuousAt.continuousWithinAt) ?_ ?_
    · exact fun x _ => (hd x).differentiableAt.differentiableWithinAt
    · rw [interior_Ici]
      intro x hx
      have hx0 : 0 ≤ x := le_trans ha (le_of_lt hx)
      rw [(hd x).deriv, deriv_eq_neg_hz_mul hpos hx0]
      have h1 : hz S x ≤ hz S a := hanti (show (0:ℝ) ≤ a from ha) (show (0:ℝ) ≤ x from hx0) hx.le
      nlinarith [hpos x hx0]
  have := hmono (show a ∈ Ici a from Set.self_mem_Ici) (show a + p ∈ Ici a from by
    simp only [mem_Ici]; linarith) (by linarith)
  simp only [hφ, sub_self, mul_zero] at this
  linarith

/-- `h(a+p) (G (a+p) - G a) ≤ S a - S (a+p)` when `h` is nonincreasing on `[0, ∞)`. -/
theorem window_ge_right (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t)
    (hanti : AntitoneOn (hz S) (Ici 0)) {a p : ℝ} (ha : 0 ≤ a) (hp0 : 0 ≤ p) :
    hz S (a + p) * (G S (a + p) - G S a) ≤ S a - S (a + p) := by
  set ψ : ℝ → ℝ := fun t => S a - S t - hz S (a + p) * (G S t - G S a) with hψ
  have hd : ∀ t, HasDerivAt ψ (- deriv S t - hz S (a + p) * S t) t := fun t =>
    ((hasDerivAt_const t (S a)).sub (hS t).hasDerivAt).sub
      (((hasDerivAt_G hS.continuous t).sub (hasDerivAt_const t (G S a))).const_mul (hz S (a + p)))
      |>.congr_deriv (by ring)
  have hmono : MonotoneOn ψ (Icc a (a + p)) := by
    refine monotoneOn_of_deriv_nonneg (convex_Icc a (a + p))
      (fun x _ => (hd x).continuousAt.continuousWithinAt) ?_ ?_
    · exact fun x _ => (hd x).differentiableAt.differentiableWithinAt
    · rw [interior_Icc]
      intro x hx
      have hx0 : 0 ≤ x := le_trans ha (le_of_lt hx.1)
      rw [(hd x).deriv, deriv_eq_neg_hz_mul hpos hx0]
      have h1 : hz S (a + p) ≤ hz S x :=
        hanti (show (0:ℝ) ≤ x from hx0) (show (0:ℝ) ≤ a + p by linarith) hx.2.le
      nlinarith [hpos x hx0]
  have := hmono (left_mem_Icc.2 (by linarith)) (right_mem_Icc.2 (by linarith)) (by linarith)
  simp only [hψ, sub_self, mul_zero] at this
  linarith

/-- Lemma: if `h` is nonincreasing on `[0, ∞)`, then `h_p` is nonincreasing on `[0, ∞)`. -/
theorem window_hazard_antitone (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t)
    (hanti : AntitoneOn (hz S) (Ici 0)) {p : ℝ} (hp0 : 0 < p) : AntitoneOn (hp S p) (Ici 0) := by
  -- numerator `N` and denominator `D` of `h_p`
  have hN : ∀ a, HasDerivAt (fun x => S x - S (x + p)) (deriv S a - deriv S (a + p)) a :=
    fun a => (hS a).hasDerivAt.sub ((hS (a + p)).hasDerivAt.comp_add_const a p)
  have hD : ∀ a, HasDerivAt (fun x => G S (x + p) - G S x) (S (a + p) - S a) a :=
    fun a => ((hasDerivAt_G hS.continuous (a + p)).comp_add_const a p).sub
      (hasDerivAt_G hS.continuous a)
  have hDpos : ∀ a, 0 ≤ a → 0 < G S (a + p) - G S a := fun a ha =>
    G_window_pos hS.continuous hpos ha hp0
  have hdiv : ∀ a, 0 ≤ a → HasDerivAt (hp S p)
      (((deriv S a - deriv S (a + p)) * (G S (a + p) - G S a) -
        (S a - S (a + p)) * (S (a + p) - S a)) / (G S (a + p) - G S a) ^ 2) a :=
    fun a ha => (hN a).div (hD a) (hDpos a ha).ne'
  refine antitoneOn_of_deriv_nonpos (convex_Ici 0)
    (fun x hx => (hdiv x hx).continuousAt.continuousWithinAt) ?_ ?_
  · rw [interior_Ici]
    exact fun x hx => (hdiv x (le_of_lt hx)).differentiableAt.differentiableWithinAt
  · rw [interior_Ici]
    intro a ha
    have ha0 : (0 : ℝ) ≤ a := le_of_lt ha
    rw [(hdiv a ha0).deriv, deriv_eq_neg_hz_mul hpos ha0,
      deriv_eq_neg_hz_mul hpos (show 0 ≤ a + p by linarith)]
    apply div_nonpos_of_nonpos_of_nonneg _ (sq_nonneg _)
    have e1 := window_le_left hS hpos hanti ha0 hp0.le
    have e2 := window_ge_right hS hpos hanti ha0 hp0.le
    have s1 := hpos a ha0
    have s2 := hpos (a + p) (by linarith)
    have key : (-hz S a * S a - -hz S (a + p) * S (a + p)) * (G S (a + p) - G S a) -
        (S a - S (a + p)) * (S (a + p) - S a) =
        S (a + p) * (hz S (a + p) * (G S (a + p) - G S a) - (S a - S (a + p))) +
        S a * ((S a - S (a + p)) - hz S a * (G S (a + p) - G S a)) := by ring
    rw [key]
    have t1 : S (a + p) * (hz S (a + p) * (G S (a + p) - G S a) - (S a - S (a + p))) ≤ 0 :=
      mul_nonpos_of_nonneg_of_nonpos s2.le (by linarith)
    have t2 : S a * ((S a - S (a + p)) - hz S a * (G S (a + p) - G S a)) ≤ 0 :=
      mul_nonpos_of_nonneg_of_nonpos s1.le (by linarith)
    linarith

end MigrationTiming
