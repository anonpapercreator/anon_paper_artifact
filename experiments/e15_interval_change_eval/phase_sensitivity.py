"""e15, exploratory (not in ANALYSIS_PLAN.md; added after the first outcome was seen on 22 Dec 2026).

The registered outcome O1 replays the W3 lifecycles against the one logged sequence of W3 runs. The
counterfactual O2 and the model O3 both average over the phase of the runs relative to file creation.
This script measures how much O1 depends on that phase. It shifts the whole logged run sequence by an
offset d (the intervals, including any long gap, are kept) and replays the same lifecycles, for 72
offsets evenly spaced over [0, mean W3 interval). The mean over offsets is the realised schedule with
the phase averaged out; the spread over offsets is the variation that a different phase alone would
have produced. The directory-tree bootstrap of evaluate.py does not include this variation.

usage: python3 phase_sensitivity.py --fs I --label I --in W3_DIR --p-pre-from predictions_amended.json \
         --plog OLD --plog NEW --eval-dir results_eval --out results_phase
"""
import argparse, json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import evaluate as E          # noqa: E402  (sets the W3 window in the e10 module)
P, C13 = E.P, E.C13
NOFF = 72


def main(a):
    ev = json.load(open(os.path.join(a.eval_dir, f'{a.label}_outcomes.json')))
    R = E.runs_from_logs(a.plog, a.fs)
    win = R[(R >= E.T0) & (R < E.T1)]; pbar = float(np.diff(win).mean())
    A, _, _, _ = C13.load(a.inp); rc = A['ev'] == 4
    L = P.lifecycles({k: A.pop(k)[~rc] for k in ('t', 'key', 'ev', 'size', 'nlink', 'prefix')}); del A
    b_all = L.bytes.to_numpy().astype(float); st = L.status.astype(str).to_numpy()
    cut = min(E.T1 - E.A_THR - 6.5 * E.H, win.max() - E.A_THR)
    tc_all = L.tc.to_numpy(); inc = tc_all <= cut
    tc = tc_all[inc]; b = b_all[inc]
    death = np.where(st[inc] == 'censored', np.inf, tc + L.T_hi.to_numpy()[inc]); del L
    due = tc + E.A_THR

    def replay(Rs):
        k = np.searchsorted(Rs, due, side='left'); c = Rs[k]
        assert k.min() >= 1
        cp = death > c; u = np.minimum(death, c) - tc
        return np.array([(b * cp).sum() / b.sum(), (b * u).sum() / b.sum() / E.H, cp.mean(), u.mean() / E.H])

    base = replay(R)
    chk = np.array([ev['act']['C_bytes'], ev['act']['V_h_bytes'], ev['act']['C_count'], ev['act']['V_h_count']])
    assert np.allclose(base, chk, rtol=1e-9), (base, chk)          # offset 0 reproduces O1
    sh = np.array([replay(R - d) for d in np.arange(NOFF) * pbar / NOFF])   # earlier runs = later phase
    cf = ev['cf']
    out = {'label': a.label, 'fs': a.fs, 'offsets': NOFF, 'mean_W3_interval_h': pbar / E.H}
    for j, (wn, cn, vn) in enumerate([('bytes', 'C_bytes', 'V_h_bytes'), ('count', 'C_count', 'V_h_count')]):
        Cs, Vs = sh[:, 2 * j], sh[:, 2 * j + 1]
        out[wn] = {'V_act_h': float(base[2 * j + 1]), 'V_shift_mean_h': float(Vs.mean()),
                   'V_shift_p2.5_p97.5_h': [float(np.percentile(Vs, 2.5)), float(np.percentile(Vs, 97.5))],
                   'share_of_offsets_with_V_at_least_V_act': float((Vs >= base[2 * j + 1]).mean()),
                   'C_act': float(base[2 * j]), 'C_shift_mean': float(Cs.mean()),
                   'R_phase_averaged': float(cf[vn] / Vs.mean()),
                   'R_range_over_offsets': [float(cf[vn] / Vs.max()), float(cf[vn] / Vs.min())],
                   'dC_phase_averaged_pct': float(100 * (Cs.mean() / cf[cn] - 1)),
                   'V_shift_mean_over_model': float(Vs.mean() / ev['model_W3'][vn])}
    os.makedirs(a.out, exist_ok=True)
    json.dump(out, open(os.path.join(a.out, f'{a.label}_phase.json'), 'w'), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for x in ('--fs', '--label', '--p-pre-from', '--eval-dir', '--out'):
        ap.add_argument(x, required=True)
    ap.add_argument('--in', dest='inp', required=True); ap.add_argument('--plog', action='append', default=[])
    main(ap.parse_args())
