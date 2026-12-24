# Lean proofs of the results in Section 5

This folder holds Lean 4 proofs, checked with the Mathlib library, of the analytic content of the
results in Section 5 of the paper (the lifetime model of migration timing).

## Checking the proofs

Lean 4.37.1 and Mathlib v4.37.1 (pinned in `lean-toolchain` and `lakefile.toml`).

    curl https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -sSf | sh
    lake exe cache get        # prebuilt Mathlib, about 5 GB
    lake build                # checks every proof with the Lean kernel
    lake env lean Axioms.lean # lists the axioms that each result depends on

`lake build` finishes without errors or warnings about missing proofs. `Axioms.lean` reports, for every
result below, only the three standard axioms of Lean's logic (`propext`, `Classical.choice`,
`Quot.sound`). No result depends on `sorryAx`, so no proof step is left unproved.

## What is checked

`S` is the survival curve, `G t = ∫₀ᵗ S`, `H t = ∫₀ᵗ G`, `h = -S'/S` is the hazard (`hz`), and
`h_p` is the window hazard (`hp`). The definitions are in `MigrationTiming/Basic.lean`.

| Paper | Lean theorem | File |
|---|---|---|
| Prop. 5.1, average over the uniform run phase: `E[S(a+pU)] = (G(a+p) - G(a))/p` and `E[G(a+pU)] = (H(a+p) - H(a))/p` | `avg_S`, `avg_G` | `ClosedForm.lean` |
| Prop. 5.1, `E[min(L,d)] = ∫₀ᵈ P(L>u) du = G(d)` | `expected_min` | `ClosedForm.lean` |
| Prop. 5.1, limits as `p → 0` | `limit_C`, `limit_V` | `ClosedForm.lean` |
| First consequence of Prop. 5.1: raising `a` or `p` does not raise `C` and does not lower `V` | `C_antitone_a`, `C_antitone_p`, `V_monotone_a`, `V_monotone_p` | `Monotonicity.lean` |
| Bound (3), `V/ρ ≤ a + p/2`, with equality if and only if `S = 1` on `[0, a+p]` | `exposure_bound`, `exposure_bound_eq_iff` | `Bound.lean` |
| Bound for random intervals between runs, `V/ρ ≤ a + E[P²]/(2E[P])` | `exposure_bound_random` | `Bound.lean` |
| Prop. 5.2 (i) to (iii), `p > 0` | `prop_hazard_i`, `prop_hazard_ii`, `prop_hazard_iii` | `AgeThreshold.lean` |
| Prop. 5.2 (i) to (iii), `p = 0` | `prop_hazard0_i`, `prop_hazard0_ii`, `prop_hazard0_iii` | `AgeThreshold.lean` |
| Statement after Prop. 5.2: if `h` is nonincreasing, so is `h_p` | `window_hazard_antitone` | `WindowHazard.lean` |
| Prop. 5.3, `D = a + pU` | `prop_fixed_delay` | `FixedDelay.lean` |
| Remark after Prop. 5.3: any random delay `D` with values in a bounded interval | `prop_fixed_delay_general` | `FixedDelay.lean` |

## What is not checked

The formal statements take `S` as given. The steps that lead from assumptions (A1) to (A6) to the
closed forms are not formalised:
- the independence of a lifetime `L` and its delay `D`, and the resulting expression
  `P(L > D) = E[S(D)]`;
- Little's law, which turns the mean unprotected time per byte into the time-averaged unprotected volume;
- the length-biased sampling that gives `C` and `V` for random intervals `P` between runs;
- the bound on the effect of copy time in assumption (A4).

`exposure_bound_random` starts from the expression for `V` with random intervals and checks the bound.
The remark after Proposition 5.3 is checked for delays `D` with values in a bounded interval, which covers every
delay that a policy with finite `a` and bounded run intervals produces.

All results assume that `S` is continuous (and, where stated, differentiable). The paper applies the closed forms
to Kaplan–Meier estimates, which are step functions. That case is not formalised.

## Differences from the paper's statements

- `S` is a function on all real numbers. Only its values on `[0, ∞)` enter the results, and the
  hypotheses on positivity and on the hazard are stated on `[0, ∞)`. Where a result needs `S` to be
  differentiable, a survival curve that is differentiable on `[0, ∞)` extends to a differentiable
  function on all real numbers by the tangent line at 0.
- Bound (3) and its equality case assume that `S` is continuous with `S ≤ 1`. Under continuity, the
  paper's condition "`S = 1` on `[0, a+p)`" is the same as "`S = 1` on `[0, a+p]`".
- The monotonicity of `V`, and the bound for random intervals, also use `S ≥ 0`.
- Proposition 5.3 is proved with the tangent-line form of Jensen's inequality,
  `G(t) ≥ G(d) - (S(t) - S(d))/h(d)` for all `t ≥ 0`. This inequality states the convexity of
  `G ∘ S⁻¹` that the paper's proof uses, without the inverse function.
- In Proposition 5.2, `J` is minimized over `a ≥ 0`, as in the paper, and `θ = c_e/c_w`.

A reader who wants to confirm that the Lean statements say what the paper says should read the
statements (the lines that begin with `theorem`) and the definitions in `Basic.lean`. The proofs
themselves need no reading, because the Lean kernel checks them.
