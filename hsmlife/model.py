"""Closed forms of Section 5 of the paper (Proposition 5.1 and bound (3)).

With S the survival curve on an age grid, G(t) = int_0^t S and H(t) = int_0^t G:
  fixed run interval p > 0:   C/rho = (G(a+p) - G(a)) / p,    V/rho = (H(a+p) - H(a)) / p
  p = 0 (copy at age a):      C/rho = S(a),                    V/rho = G(a)
  i.i.d. intervals P:         C/rho = E[G(a+P) - G(a)] / E[P], V/rho = E[H(a+P) - H(a)] / E[P]
  bound:                      V/rho <= a + E[P^2] / (2 E[P])   (a + p/2 for a fixed p)
C/rho is the fraction of written data copied, V/rho the exposure (mean time a written byte is unprotected).
Integrals use the trapezoidal rule on the grid, as in the paper's code.
"""
import numpy as np


def _integrals(S, ages):
    dx = np.diff(ages)
    G = np.r_[0, np.cumsum((S[1:] + S[:-1]) / 2 * dx)]
    H = np.r_[0, np.cumsum((G[1:] + G[:-1]) / 2 * dx)]
    return G, H


def costs(S, ages, a, p):
    """(fraction copied, exposure in seconds) for age threshold a and run interval p (seconds; scalar or array of
    observed intervals, which are treated as i.i.d.)."""
    P = np.atleast_1d(np.asarray(p, dtype=float))
    if (P < 0).any() or (P.size > 1 and (P <= 0).any()):
        raise ValueError("run intervals must be positive")
    if a + P.max() > ages[-1]:
        raise ValueError(f"a + p = {(a + P.max()) / 3600:.1f} h exceeds the ages that the survival curve covers")
    G, H = _integrals(S, ages)
    f = lambda A, x: np.interp(x, ages, A)
    if P.size == 1 and P[0] == 0:
        return float(f(S, a)), float(f(G, a))
    return (float((f(G, a + P) - f(G, a)).mean() / P.mean()), float((f(H, a + P) - f(H, a)).mean() / P.mean()))


def bound(a, p):
    """Upper bound on the exposure (seconds): a + E[P^2] / (2 E[P])."""
    P = np.atleast_1d(np.asarray(p, dtype=float))
    return float(a + (P ** 2).mean() / (2 * P.mean())) if P.mean() > 0 else float(a)


def window_hazard(S, ages, a, p):
    """h_p(a) = (S(a) - S(a+p)) / (G(a+p) - G(a)) per second, Equation (4)."""
    G, _ = _integrals(S, ages)
    f = lambda A, x: np.interp(x, ages, A)
    return float((f(S, a) - f(S, a + p)) / (f(G, a + p) - f(G, a)))
