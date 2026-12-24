/-
Definitions shared by all files.

`S : ℝ → ℝ` is the fraction of written bytes still present at age `t` (the survival curve).
The paper uses `S` on `[0, ∞)`. Here `S` is a function on `ℝ`; only its values on `[0, ∞)` enter the
statements, and the hypotheses on positivity and on the hazard are stated on `[0, ∞)` only.
-/
import Mathlib

open MeasureTheory intervalIntegral Set

noncomputable section

namespace MigrationTiming

/-- `G t = ∫₀ᵗ S`, the mean time on disk up to age `t`. -/
def G (S : ℝ → ℝ) (t : ℝ) : ℝ := ∫ u in (0 : ℝ)..t, S u

/-- `H t = ∫₀ᵗ G`. -/
def H (S : ℝ → ℝ) (t : ℝ) : ℝ := ∫ u in (0 : ℝ)..t, G S u

/-- Window hazard `h_p(a) = (S a - S (a+p)) / (G (a+p) - G a)` (paper, equation for `h_p`). -/
def hp (S : ℝ → ℝ) (p a : ℝ) : ℝ := (S a - S (a + p)) / (G S (a + p) - G S a)

/-- Hazard `h t = - S'(t) / S(t)`. -/
def hz (S : ℝ → ℝ) (t : ℝ) : ℝ := - deriv S t / S t

variable {S : ℝ → ℝ}

theorem hasDerivAt_G (hS : Continuous S) (t : ℝ) : HasDerivAt (G S) (S t) t :=
  (hS.integral_hasStrictDerivAt 0 t).hasDerivAt

theorem continuous_G (hS : Continuous S) : Continuous (G S) :=
  continuous_iff_continuousAt.2 fun t => (hasDerivAt_G hS t).continuousAt

theorem hasDerivAt_H (hS : Continuous S) (t : ℝ) : HasDerivAt (H S) (G S t) t :=
  ((continuous_G hS).integral_hasStrictDerivAt 0 t).hasDerivAt

theorem continuous_H (hS : Continuous S) : Continuous (H S) :=
  continuous_iff_continuousAt.2 fun t => (hasDerivAt_H hS t).continuousAt

/-- `G b - G a = ∫ₐᵇ S`. -/
theorem G_sub (hS : Continuous S) (a b : ℝ) : G S b - G S a = ∫ u in a..b, S u := by
  unfold G
  exact integral_interval_sub_left (hS.intervalIntegrable _ _) (hS.intervalIntegrable _ _)

/-- `H b - H a = ∫ₐᵇ G`. -/
theorem H_sub (hS : Continuous S) (a b : ℝ) : H S b - H S a = ∫ u in a..b, G S u := by
  unfold H
  exact integral_interval_sub_left ((continuous_G hS).intervalIntegrable _ _)
    ((continuous_G hS).intervalIntegrable _ _)

/-- The window integral of `S` is positive when `S > 0` on `[0, ∞)`. -/
theorem G_window_pos (hS : Continuous S) (hpos : ∀ t, 0 ≤ t → 0 < S t) {a p : ℝ}
    (ha : 0 ≤ a) (hp0 : 0 < p) : 0 < G S (a + p) - G S a := by
  rw [G_sub hS]
  refine intervalIntegral_pos_of_pos_on (hS.intervalIntegrable _ _) ?_ (by linarith)
  intro x hx
  exact hpos x (by linarith [hx.1])

/-- `G t ≤ t` for `t ≥ 0` when `S ≤ 1` on `[0, ∞)`. -/
theorem G_le_self (hS : Continuous S) (hle : ∀ t, 0 ≤ t → S t ≤ 1) {t : ℝ} (ht : 0 ≤ t) :
    G S t ≤ t := by
  have h1 : G S t ≤ ∫ _u in (0 : ℝ)..t, (1 : ℝ) := by
    unfold G
    exact integral_mono_on ht (hS.intervalIntegrable _ _) intervalIntegrable_const
      fun x hx => hle x hx.1
  simpa using h1

end MigrationTiming
