/-
Proposition 5.2 (choosing the age threshold), for `p > 0` and for `p = 0`.

`J a = c_w C + c_e V` with `C, V` from Proposition 5.1, `θ = c_e / c_w`, and
`A = {a ≥ 0 | h_p a ≤ θ}`.
(i)   an interior minimizer `a° > 0` of `J` over `a ≥ 0` satisfies `h_p a° = θ`;
(ii)  if `h_p` is nonincreasing on `[0, ∞)` and `A` is not empty, `inf A` minimizes `J`;
(iii) if `A` is empty, `J` is strictly decreasing on `[0, ∞)` and has no minimizer.
-/
import MigrationTiming.Basic

open MeasureTheory intervalIntegral Set Filter Topology

noncomputable section

namespace MigrationTiming

section Generic

/-! A function on `[0, ∞)` whose derivative is `m a * (θ - k a)` with `m a > 0`. -/

variable {J m k : ℝ → ℝ} {θ : ℝ}

theorem generic_i (hJ : ∀ a, 0 ≤ a → HasDerivAt J (m a * (θ - k a)) a)
    (hm : ∀ a, 0 ≤ a → 0 < m a) {a₀ : ℝ} (ha₀ : 0 < a₀) (hmin : IsMinOn J (Ici 0) a₀) :
    k a₀ = θ := by
  have hloc : IsLocalMin J a₀ := hmin.isLocalMin (Ici_mem_nhds ha₀)
  have h0 := hloc.hasDerivAt_eq_zero (hJ a₀ ha₀.le)
  have := hm a₀ ha₀.le
  rcases mul_eq_zero.1 h0 with h | h
  · linarith
  · linarith

private theorem contOn (hJ : ∀ a, 0 ≤ a → HasDerivAt J (m a * (θ - k a)) a) {s : Set ℝ}
    (hs : s ⊆ Ici 0) : ContinuousOn J s :=
  fun x hx => (hJ x (hs hx)).continuousAt.continuousWithinAt

theorem generic_ii (hJ : ∀ a, 0 ≤ a → HasDerivAt J (m a * (θ - k a)) a)
    (hm : ∀ a, 0 ≤ a → 0 < m a) (hk : AntitoneOn k (Ici 0))
    (hne : {a | 0 ≤ a ∧ k a ≤ θ}.Nonempty) :
    0 ≤ sInf {a | 0 ≤ a ∧ k a ≤ θ} ∧ IsMinOn J (Ici 0) (sInf {a | 0 ≤ a ∧ k a ≤ θ}) := by
  set A := {a | 0 ≤ a ∧ k a ≤ θ} with hA
  have hbdd : BddBelow A := ⟨0, fun x hx => hx.1⟩
  have h0 : 0 ≤ sInf A := le_csInf hne fun x hx => hx.1
  set â := sInf A
  refine ⟨h0, ?_⟩
  have hderiv : ∀ x, 0 ≤ x → deriv J x = m x * (θ - k x) := fun x hx => (hJ x hx).deriv
  -- `J` is nonincreasing on `[0, â]`
  have hleft : AntitoneOn J (Icc 0 â) := by
    refine antitoneOn_of_deriv_nonpos (convex_Icc 0 â)
      (contOn hJ fun x hx => hx.1) ?_ ?_
    · rw [interior_Icc]
      exact fun x hx => (hJ x hx.1.le).differentiableAt.differentiableWithinAt
    · rw [interior_Icc]
      intro x hx
      have hxA : x ∉ A := fun hxA => absurd (csInf_le hbdd hxA) (not_le.2 hx.2)
      have hkx : θ < k x := by
        by_contra hc
        exact hxA ⟨hx.1.le, not_lt.1 hc⟩
      rw [hderiv x hx.1.le]
      exact mul_nonpos_of_nonneg_of_nonpos (hm x hx.1.le).le (by linarith)
  -- `J` is nondecreasing on `[â, ∞)`
  have hright : MonotoneOn J (Ici â) := by
    refine monotoneOn_of_deriv_nonneg (convex_Ici â)
      (contOn hJ fun x hx => le_trans h0 hx) ?_ ?_
    · rw [interior_Ici]
      exact fun x hx => (hJ x (le_trans h0 hx.le)).differentiableAt.differentiableWithinAt
    · rw [interior_Ici]
      intro x hx
      obtain ⟨a', ha'A, ha'x⟩ := exists_lt_of_csInf_lt hne hx
      have hkx : k x ≤ θ :=
        le_trans (hk ha'A.1 (show (0 : ℝ) ≤ x from le_trans h0 hx.le) ha'x.le) ha'A.2
      rw [hderiv x (le_trans h0 hx.le)]
      exact mul_nonneg (hm x (le_trans h0 hx.le)).le (by linarith)
  intro a ha
  rcases le_total a â with h | h
  · exact hleft ⟨ha, h⟩ (right_mem_Icc.2 h0) h
  · exact hright (Set.self_mem_Ici) (show a ∈ Ici â from h) h

theorem generic_iii (hJ : ∀ a, 0 ≤ a → HasDerivAt J (m a * (θ - k a)) a)
    (hm : ∀ a, 0 ≤ a → 0 < m a) (hempty : {a | 0 ≤ a ∧ k a ≤ θ} = ∅) :
    StrictAntiOn J (Ici 0) ∧ ∀ a₀, 0 ≤ a₀ → ¬ IsMinOn J (Ici 0) a₀ := by
  have hk : ∀ x, 0 ≤ x → θ < k x := by
    intro x hx
    by_contra hc
    have : x ∈ ({a | 0 ≤ a ∧ k a ≤ θ} : Set ℝ) := ⟨hx, not_lt.1 hc⟩
    rw [hempty] at this
    exact this
  have hanti : StrictAntiOn J (Ici 0) := by
    refine strictAntiOn_of_deriv_neg (convex_Ici 0) (contOn hJ fun x hx => hx) ?_
    rw [interior_Ici]
    intro x hx
    rw [(hJ x (le_of_lt hx)).deriv]
    exact mul_neg_of_pos_of_neg (hm x (le_of_lt hx)) (by linarith [hk x (le_of_lt hx)])
  refine ⟨hanti, fun a₀ ha₀ hmin => ?_⟩
  have h1 := hmin (show a₀ + 1 ∈ Ici (0 : ℝ) from by simp only [mem_Ici]; linarith)
  have h2 := hanti (show a₀ ∈ Ici (0 : ℝ) from ha₀)
    (show a₀ + 1 ∈ Ici (0 : ℝ) from by simp only [mem_Ici]; linarith) (by linarith)
  exact absurd h1 (not_le.2 h2)

end Generic

section Periodic

variable {S : ℝ → ℝ}

/-- The weighted cost `J = c_w C + c_e V` for periodic runs with interval `p > 0`. -/
def Jp (S : ℝ → ℝ) (ρ cw ce p a : ℝ) : ℝ :=
  cw * (ρ * (G S (a + p) - G S a) / p) + ce * (ρ * (H S (a + p) - H S a) / p)

theorem hasDerivAt_Jp (hS : Continuous S) (hpos : ∀ t, 0 ≤ t → 0 < S t) {ρ cw ce p : ℝ}
    (hcw : 0 < cw) (hp0 : 0 < p) {a : ℝ} (ha : 0 ≤ a) :
    HasDerivAt (Jp S ρ cw ce p)
      ((ρ * cw * (G S (a + p) - G S a) / p) * (ce / cw - hp S p a)) a := by
  have hΔ := G_window_pos hS hpos ha hp0
  have hGa : HasDerivAt (fun x => G S (x + p)) (S (a + p)) a :=
    (hasDerivAt_G hS (a + p)).comp_add_const a p
  have hHa : HasDerivAt (fun x => H S (x + p)) (G S (a + p)) a :=
    (hasDerivAt_H hS (a + p)).comp_add_const a p
  have h := (((hGa.sub (hasDerivAt_G hS a)).const_mul ρ).div_const p |>.const_mul cw).add
    (((hHa.sub (hasDerivAt_H hS a)).const_mul ρ).div_const p |>.const_mul ce)
  refine h.congr_deriv ?_
  unfold hp
  field_simp
  ring

theorem prop_hazard_i (hS : Continuous S) (hpos : ∀ t, 0 ≤ t → 0 < S t) {ρ cw ce p : ℝ}
    (hρ : 0 < ρ) (hcw : 0 < cw) (hp0 : 0 < p) {a₀ : ℝ} (ha₀ : 0 < a₀)
    (hmin : IsMinOn (Jp S ρ cw ce p) (Ici 0) a₀) : hp S p a₀ = ce / cw :=
  generic_i (fun a ha => hasDerivAt_Jp hS hpos hcw hp0 ha)
    (fun a ha => by have := G_window_pos hS hpos ha hp0; positivity) ha₀ hmin

theorem prop_hazard_ii (hS : Continuous S) (hpos : ∀ t, 0 ≤ t → 0 < S t) {ρ cw ce p : ℝ}
    (hρ : 0 < ρ) (hcw : 0 < cw) (hp0 : 0 < p) (hanti : AntitoneOn (hp S p) (Ici 0))
    (hne : {a | 0 ≤ a ∧ hp S p a ≤ ce / cw}.Nonempty) :
    IsMinOn (Jp S ρ cw ce p) (Ici 0) (sInf {a | 0 ≤ a ∧ hp S p a ≤ ce / cw}) :=
  (generic_ii (fun a ha => hasDerivAt_Jp hS hpos hcw hp0 ha)
    (fun a ha => by have := G_window_pos hS hpos ha hp0; positivity) hanti hne).2

theorem prop_hazard_iii (hS : Continuous S) (hpos : ∀ t, 0 ≤ t → 0 < S t) {ρ cw ce p : ℝ}
    (hρ : 0 < ρ) (hcw : 0 < cw) (hp0 : 0 < p)
    (hempty : {a | 0 ≤ a ∧ hp S p a ≤ ce / cw} = ∅) :
    StrictAntiOn (Jp S ρ cw ce p) (Ici 0) ∧
      ∀ a₀, 0 ≤ a₀ → ¬ IsMinOn (Jp S ρ cw ce p) (Ici 0) a₀ :=
  generic_iii (fun a ha => hasDerivAt_Jp hS hpos hcw hp0 ha)
    (fun a ha => by have := G_window_pos hS hpos ha hp0; positivity) hempty

end Periodic

section Continuous

variable {S : ℝ → ℝ}

/-- The weighted cost for `p = 0` (each file copied at age exactly `a`): `C = ρ S a`, `V = ρ G a`. -/
def J0 (S : ℝ → ℝ) (ρ cw ce a : ℝ) : ℝ := cw * (ρ * S a) + ce * (ρ * G S a)

theorem hasDerivAt_J0 (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t) {ρ cw ce : ℝ}
    (hcw : 0 < cw) {a : ℝ} (ha : 0 ≤ a) :
    HasDerivAt (J0 S ρ cw ce) ((ρ * cw * S a) * (ce / cw - hz S a)) a := by
  have hSa := hpos a ha
  have h := (((hS a).hasDerivAt.const_mul ρ).const_mul cw).add
    (((hasDerivAt_G hS.continuous a).const_mul ρ).const_mul ce)
  refine h.congr_deriv ?_
  unfold hz
  field_simp
  ring

theorem prop_hazard0_i (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t) {ρ cw ce : ℝ}
    (hρ : 0 < ρ) (hcw : 0 < cw) {a₀ : ℝ} (ha₀ : 0 < a₀)
    (hmin : IsMinOn (J0 S ρ cw ce) (Ici 0) a₀) : hz S a₀ = ce / cw :=
  generic_i (fun a ha => hasDerivAt_J0 hS hpos hcw ha)
    (fun a ha => by have := hpos a ha; positivity) ha₀ hmin

theorem prop_hazard0_ii (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t) {ρ cw ce : ℝ}
    (hρ : 0 < ρ) (hcw : 0 < cw) (hanti : AntitoneOn (hz S) (Ici 0))
    (hne : {a | 0 ≤ a ∧ hz S a ≤ ce / cw}.Nonempty) :
    IsMinOn (J0 S ρ cw ce) (Ici 0) (sInf {a | 0 ≤ a ∧ hz S a ≤ ce / cw}) :=
  (generic_ii (fun a ha => hasDerivAt_J0 hS hpos hcw ha)
    (fun a ha => by have := hpos a ha; positivity) hanti hne).2

theorem prop_hazard0_iii (hS : Differentiable ℝ S) (hpos : ∀ t, 0 ≤ t → 0 < S t) {ρ cw ce : ℝ}
    (hρ : 0 < ρ) (hcw : 0 < cw) (hempty : {a | 0 ≤ a ∧ hz S a ≤ ce / cw} = ∅) :
    StrictAntiOn (J0 S ρ cw ce) (Ici 0) ∧
      ∀ a₀, 0 ≤ a₀ → ¬ IsMinOn (J0 S ρ cw ce) (Ici 0) a₀ :=
  generic_iii (fun a ha => hasDerivAt_J0 hS hpos hcw ha)
    (fun a ha => by have := hpos a ha; positivity) hempty

end Continuous

end MigrationTiming
