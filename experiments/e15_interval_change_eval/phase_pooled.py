"""e15, exploratory (not registered; added December 24, 2026 after review): an interval for the realised
reduction of the change to 4-hour runs that includes the phase of the runs as well as the directory trees.

The registered realised reduction R = V_cf / V_act divides the phase-averaged counterfactual (runs every p_pre,
72 phases) by the exposure under the one logged sequence of W3 runs. Its registered interval resamples directory
trees only. Here the logged run sequences of all primary file systems are shifted together by a common offset d
(the policy engine serves all file systems, so one shift moves them all), for NOFF offsets spread evenly over
[0, mean W3 interval), and the W3 lifecycles are replayed against each shifted sequence. For each offset and each
tree replicate (the same multinomial draws as evaluate.py: seed 15, one draw per replicate per file system, in
the order of the file systems below) the pooled R and dC are computed. The joint distribution over offsets and
replicates treats the phase as uniform on [0, mean interval), which is assumption (A3) for the shift.

Inputs are the released post-change lifecycles (data/lifecycles/oct_nov), the released policy logs and the
committed results of evaluate.py (results_eval/*_reps.npz, for the counterfactual replicates).

usage (repository root):
  python3 experiments/e15_interval_change_eval/phase_pooled.py --out OUT.json [--reps 400] [--noff 72]
"""
import argparse, json, os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import evaluate as E                                   # noqa: E402  (window, six-sum layout, replay rules)
from lifecycle_release import load as load_release     # noqa: E402

H, A_THR, T0, T1 = E.H, E.A_THR, E.T0, E.T1


def per_fs(label, plogs, offsets, reps, seed, eval_dir):
    R = E.runs_from_logs(plogs, label)
    win = R[(R >= T0) & (R < T1)]
    L = load_release(os.path.join(ROOT, 'data', 'lifecycles', 'oct_nov', f'{label}.parquet'))
    pid_all = pd.factorize(L.prefix, sort=True)[0].astype(np.int64); NP = int(pid_all.max() + 1)
    st = L.status.astype(str).to_numpy(); tc_all = L.tc.to_numpy(); b_all = L.bytes.to_numpy().astype(float)
    cut = min(T1 - A_THR - 6.5 * H, win.max() - A_THR); inc = tc_all <= cut       # as evaluate.py
    tc = tc_all[inc]; b = b_all[inc]; pid = pid_all[inc]
    death = np.where(st[inc] == 'censored', np.inf, tc + L.T_hi.to_numpy()[inc]); due = tc + A_THR; del L

    def replay(Rs):
        k = np.searchsorted(Rs, due, side='left')
        assert k.min() >= 1 and k.max() < len(Rs)
        c = Rs[k]
        return E.six(pid, NP, b, death > c, np.minimum(death, c) - tc)

    Z = np.load(os.path.join(eval_dir, f'{label}_reps.npz'))
    S0 = replay(R)
    assert np.allclose(S0.sum(1), Z['act_point'], rtol=1e-9), 'offset 0 does not reproduce evaluate.py'
    SK = np.stack([replay(R - d) for d in offsets])                              # noff x 6 x NP
    point = SK.sum(2)
    out = np.empty((len(offsets), reps, 6))
    rng = np.random.default_rng(seed); CH = 25
    for r0 in range(0, reps, CH):
        W = np.stack([rng.multinomial(NP, np.full(NP, 1 / NP)) for _ in range(min(CH, reps - r0))], axis=1).astype(float)
        if r0 == 0:
            assert np.allclose(S0 @ W[:, 0], Z['act'][0], rtol=1e-9), 'replicate 0 does not match evaluate.py'
        out[:, r0:r0 + W.shape[1]] = (SK.reshape(-1, NP) @ W).reshape(len(offsets), 6, -1).transpose(0, 2, 1)
    del SK
    return {'point': point, 'reps': out, 'cf_point': Z['cf_point'], 'cf_reps': Z['cf'][:reps],
            'pbar': float(np.diff(win).mean())}


def summarise(act, cf):
    """act, cf: (..., 6) pooled six-sums. Returns R and dC (%) by volume and by count."""
    out = {}
    for wn, jb, jc, ju in (('bytes', 0, 1, 2), ('count', 3, 4, 5)):
        Va, Vc = act[..., ju] / act[..., jb], cf[..., ju] / cf[..., jb]
        Ca, Cc = act[..., jc] / act[..., jb], cf[..., jc] / cf[..., jb]
        out[wn] = (Vc / Va, 100 * (Ca / Cc - 1))
    return out


def main(a):
    t0 = time.time()
    E15 = HERE; L = os.path.join(ROOT, 'data', 'policy_log')
    plogs = [os.path.join(L, 'policy_log.txt'), os.path.join(L, 'policy_log_20260930_20261221.txt')]
    pred = json.load(open(os.path.join(E15, 'predictions_amended.json')))
    labels = list(pred['per_fs'])
    def mean_interval(l):
        R = E.runs_from_logs(plogs, l); w = R[(R >= T0) & (R < T1)]
        return np.diff(w).mean()
    pbar = float(np.mean([mean_interval(l) for l in labels]))
    offsets = np.arange(a.noff) * pbar / a.noff
    res = {l: per_fs(l, plogs, offsets, a.reps, a.seed, os.path.join(E15, 'results_eval')) for l in labels}
    act_p = sum(res[l]['point'] for l in labels); cf_p = sum(res[l]['cf_point'] for l in labels)
    act_r = sum(res[l]['reps'] for l in labels); cf_r = sum(res[l]['cf_reps'] for l in labels)
    sp = summarise(act_p, cf_p[None, :]); sr = summarise(act_r, cf_r[None, :, :])
    out = {'labels': labels, 'offsets': a.noff, 'mean_W3_interval_h': pbar / H, 'reps': a.reps, 'seed': a.seed}
    for wn in ('bytes', 'count'):
        Rp, dCp = sp[wn]; Rr, dCr = sr[wn]
        pr = pred[wn]
        out[wn] = {
            'R_logged_phase': float(Rp[0]),
            'R_over_offsets_mean': float(Rp.mean()), 'R_over_offsets_min_max': [float(Rp.min()), float(Rp.max())],
            'share_of_offsets_with_R_at_most_logged': float((Rp <= Rp[0]).mean()),
            'R_trees_and_phase_ci95': [float(np.percentile(Rr, 2.5)), float(np.percentile(Rr, 97.5))],
            'R_trees_only_logged_phase_ci95': [float(np.percentile(Rr[0], 2.5)), float(np.percentile(Rr[0], 97.5))],
            'dC_over_offsets_mean_pct': float(dCp.mean()),
            'dC_trees_and_phase_ci95_pct': [float(np.percentile(dCr, 2.5)), float(np.percentile(dCr, 97.5))],
            'R_pred': pr['R_pred'], 'R_pred_ci95': pr['R_pred_ci95'],
            'R_pred_within_trees_and_phase_ci95': bool(np.percentile(Rr, 2.5) <= pr['R_pred'] <= np.percentile(Rr, 97.5)),
            'H1_rel_error_at_offsets_mean': float(Rp.mean() / pr['R_pred'] - 1)}
    out['elapsed_s'] = round(time.time() - t0, 1)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, 'w'), indent=1); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True); ap.add_argument('--reps', type=int, default=400)
    ap.add_argument('--noff', type=int, default=72); ap.add_argument('--seed', type=int, default=15)
    main(ap.parse_args())
