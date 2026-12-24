/-
The first consequence of Proposition 5.1: raising `a` or `p` does not raise `C/ρ` and does not lower
`V/ρ`. Both are window averages, `C/ρ` of the nonincreasing `S` and `V/ρ` of the nondecreasing `G`.
-/
import MigrationTiming.Basic

open MeasureTheory intervalIntegral Set Filter Topology

noncomputable section

namespace MigrationTiming

/-- Window average `(1/p) ∫ₐ^{a+p} f`, written with `F t = ∫₀ᵗ f`. -/
def wavg (f : ℝ → ℝ) (a p : ℝ) : ℝ := ((∫ u in (0 : ℝ)..a + p, f u) - ∫ u in (0 : ℝ)..a, f u) / p

variable {f : ℝ → ℝ}

theorem hasDerivAt_F (hf : Continuous f) (t : ℝ) :
    HasDerivAt (fun t => ∫ u in (0 : ℝ)..t, f u) (f t) t :=
  (hf.integral_hasStrictDerivAt 0 t).hasDerivAt

/-- For `f` nonincreasing on `[0, ∞)`, the window average is nonincreasing in `a`. -/
theorem wavg_antitone_a (hf : Continuous f) (hanti : AntitoneOn f (Ici 0)) {p : ℝ}
    (hp0 : 0 < p) : AntitoneOn (fun a => wavg f a p) (Ici 0) := by
  have hd : ∀ a, HasDerivAt (fun a => wavg f a p) ((f (a + p) - f a) / p) a := fun a =>
    (((hasDerivAt_F hf (a + p)).comp_add_const a p).sub (hasDerivAt_F hf a)).div_const p
  refine antitoneOn_of_deriv_nonpos (convex_Ici 0)
    (fun x _ => (hd x).continuousAt.continuousWithinAt)
    (fun x _ => (hd x).differentiableAt.differentiableWithinAt) ?_
  rw [interior_Ici]
  intro a ha
  have ha' : (0 : ℝ) < a := ha
  rw [(hd a).deriv]
  have : f (a + p) ≤ f a :=
    hanti (show (0:ℝ) ≤ a from le_of_lt ha') (show (0:ℝ) ≤ a + p by linarith) (by linarith)
  exact div_nonpos_of_nonpos_of_nonneg (by linarith) hp0.le

/-- For `f` nonincreasing on `[0, ∞)` and `a ≥ 0`, the window average is nonincreasing in `p > 0`. -/
theorem wavg_antitone_p (hf : Continuous f) (hanti : AntitoneOn f (Ici 0)) {a : ℝ}
    (ha : 0 ≤ a) : AntitoneOn (fun p => wavg f a p) (Ioi 0) := by
  set F : ℝ → ℝ := fun t => ∫ u in (0 : ℝ)..t, f u
  have hd : ∀ p, p ≠ 0 → HasDerivAt (fun p => wavg f a p)
      ((f (a + p) * p - (F (a + p) - F a) * 1) / p ^ 2) p := fun p hp =>
    (((hasDerivAt_F hf (a + p)).comp_const_add a p).sub (hasDerivAt_const p (F a))
      |>.congr_deriv (by ring)).div (hasDerivAt_id p) hp
  refine antitoneOn_of_deriv_nonpos (convex_Ioi 0)
    (fun x hx => (hd x (ne_of_gt hx)).continuousAt.continuousWithinAt)
    (fun x hx => (hd x (ne_of_gt (interior_subset hx))).differentiableAt.differentiableWithinAt) ?_
  rw [interior_Ioi]
  intro p hp
  have hp' : (0 : ℝ) < p := hp
  rw [(hd p (ne_of_gt hp)).deriv]
  -- `F (a+p) - F a = ∫ₐ^{a+p} f ≥ p f (a+p)`
  have hint : p * f (a + p) ≤ F (a + p) - F a := by
    have e : F (a + p) - F a = ∫ u in a..a + p, f u :=
      integral_interval_sub_left (hf.intervalIntegrable _ _) (hf.intervalIntegrable _ _)
    rw [e]
    have := integral_mono_on (μ := volume) (show a ≤ a + p by linarith)
      (intervalIntegrable_const (c := f (a + p))) (hf.intervalIntegrable a (a + p))
      (fun x hx => hanti (show (0:ℝ) ≤ x by linarith [hx.1])
        (show (0:ℝ) ≤ a + p by linarith) hx.2)
    simpa using this
  exact div_nonpos_of_nonpos_of_nonneg (by nlinarith) (sq_nonneg _)

variable {S : ℝ → ℝ}

theorem C_eq_wavg (a p : ℝ) : (G S (a + p) - G S a) / p = wavg S a p := rfl

theorem V_eq_wavg (a p : ℝ) : (H S (a + p) - H S a) / p = wavg (G S) a p := rfl

/-- `C/ρ` does not rise with `a` (for `S` nonincreasing on `[0, ∞)`). -/
theorem C_antitone_a (hS : Continuous S) (hSa : AntitoneOn S (Ici 0)) {p : ℝ} (hp0 : 0 < p) :
    AntitoneOn (fun a => (G S (a + p) - G S a) / p) (Ici 0) :=
  wavg_antitone_a hS hSa hp0

/-- `C/ρ` does not rise with `p`. -/
theorem C_antitone_p (hS : Continuous S) (hSa : AntitoneOn S (Ici 0)) {a : ℝ} (ha : 0 ≤ a) :
    AntitoneOn (fun p => (G S (a + p) - G S a) / p) (Ioi 0) :=
  wavg_antitone_p hS hSa ha

/-- `G` is nondecreasing on `[0, ∞)` when `S ≥ 0` there. -/
theorem G_monotone (hS : Continuous S) (hS0 : ∀ t, 0 ≤ t → 0 ≤ S t) : MonotoneOn (G S) (Ici 0) := by
  intro x hx y hy hxy
  have e := G_sub hS x y
  have : 0 ≤ ∫ u in x..y, S u := integral_nonneg hxy fun u hu => hS0 u (le_trans hx hu.1)
  linarith

/-- `V/ρ` does not fall with `a`. -/
theorem V_monotone_a (hS : Continuous S) (hS0 : ∀ t, 0 ≤ t → 0 ≤ S t) {p : ℝ} (hp0 : 0 < p) :
    MonotoneOn (fun a => (H S (a + p) - H S a) / p) (Ici 0) := by
  have h := wavg_antitone_a (f := fun t => - G S t) (continuous_G hS).neg
    (fun x hx y hy hxy => neg_le_neg (G_monotone hS hS0 hx hy hxy)) hp0
  intro x hx y hy hxy
  have := h hx hy hxy
  simp only [wavg, intervalIntegral.integral_neg] at this
  simp only [H]
  have e : ∀ c b : ℝ, (-c - -b) / p = - ((c - b) / p) := fun c b => by ring
  rw [e, e] at this
  linarith

/-- `V/ρ` does not fall with `p`. -/
theorem V_monotone_p (hS : Continuous S) (hS0 : ∀ t, 0 ≤ t → 0 ≤ S t) {a : ℝ} (ha : 0 ≤ a) :
    MonotoneOn (fun p => (H S (a + p) - H S a) / p) (Ioi 0) := by
  have h := wavg_antitone_p (f := fun t => - G S t) (continuous_G hS).neg
    (fun x hx y hy hxy => neg_le_neg (G_monotone hS hS0 hx hy hxy)) ha
  intro x hx y hy hxy
  have := h hx hy hxy
  simp only [wavg, intervalIntegral.integral_neg] at this
  simp only [H]
  have e : ∀ c b q : ℝ, (-c - -b) / q = - ((c - b) / q) := fun c b q => by ring
  rw [e, e] at this
  linarith

end MigrationTiming
