"""e15: outcomes of the October 2026 interval change (ANALYSIS_PLAN.md Sections 6 and 7, amendment 1).

usage:
  python3 evaluate.py --fs A --label A --in W3_EXTRACT_DIR --p-pre-from predictions_amended.json \
      --plog OLD_LOG --plog NEW_LOG --out OUTDIR [--reps 400] [--seed 15]
  python3 evaluate.py --fs A --label A --release data/lifecycles/oct_nov/A.parquet --p-pre-from ... (as above)
      (--release reads the released post-change lifecycles instead of the raw W3 extract)
  python3 evaluate.py --pool --out OUTDIR --pred predictions_amended.json [--pred-orig predictions.json]

Per file system, from the W3 extract (directories 2026-09-20 to 2026-11-19, records timed in W3 only):
  O1  replay of the W3 lifecycles against the logged W3 runs: C_act, V_act
  O2  replay of the same lifecycles against equally spaced runs at the file system's W1 mean
      interval (from the registered predictions), averaged over 72 phases: C_cf, V_cf
  O3  the model (Section 5, i.i.d.-interval form) with the W3 Kaplan-Meier curves at the W3
      intervals: C_mod, V_mod
O1 and O2 include files that users created at least 7 hours before the window ended and at least 30 minutes
before the last logged run. Note 6 of ANALYSIS_PLAN.md explains how this differs from e12.
Bootstrap: multinomial over directory trees within each file system (stratified by file system
when pooled), replay and model paired, 400 replicates, seed 15.
"""
import argparse, glob, json, os, re, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e10_multi_fs'))
sys.path.insert(0, os.path.join(HERE, '..', 'e13_lifecycle_classes'))
sys.path.insert(0, HERE)
import pipeline as P          # noqa: E402
import classes as C13         # noqa: E402
from predict import runs_from_logs, model, A_THR, H, W1, WINDOWS   # noqa: E402  (same model code as the predictions)

T0 = pd.Timestamp('2026-10-21').timestamp(); T1 = pd.Timestamp('2026-11-20').timestamp()
P.T0, P.T1 = T0, T1                     # the e10 loader and lifecycle code read these
NPHASE = 72


def six(pid, NP, b, copied, u):
    """Per-tree sums: bytes, bytes copied, byte-seconds unprotected, files, files copied, file-seconds."""
    return np.vstack([np.bincount(pid, b, NP), np.bincount(pid, b * copied, NP), np.bincount(pid, b * u, NP),
                      np.bincount(pid, None, NP).astype(float), np.bincount(pid, copied.astype(float), NP),
                      np.bincount(pid, u, NP)])


def fr(x):
    """C and V (hours) by volume and by count from the six sums."""
    return np.array([x[1] / x[0], x[2] / x[0] / H, x[4] / x[3], x[5] / x[3] / H])


def one_fs(a):
    t_start = time.time()
    R = runs_from_logs(a.plog, a.fs)
    per_fs = json.load(open(a.p_pre_from))['per_fs']
    if a.label in per_fs:
        p_pre = per_fs[a.label]['p_pre_h'] * H
    else:                         # exploratory file systems: the mean W1 interval, computed as in predict.py
        r1 = R[(R >= W1[0]) & (R < W1[1])]; p_pre = float(np.diff(r1).mean())
    win = R[(R >= T0) & (R < T1)]; P_win = np.diff(win)
    assert R.min() < T0 - 12 * H, 'no run well before W3'

    if a.release:                 # released lifecycles (data/lifecycles/oct_nov), built from the same extract
        sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
        from lifecycle_release import load as load_release
        L = load_release(a.release); dropped, nrec, n_rclose = {}, None, None
    else:
        A, dropped, nfiles, nrec = C13.load(a.inp)
        rc = A['ev'] == 4; n_rclose = int(rc.sum())
        L = P.lifecycles({k: A.pop(k)[~rc] for k in ('t', 'key', 'ev', 'size', 'nlink', 'prefix')}); del A
    n_all = len(L)
    pid_all = pd.factorize(L.prefix, sort=True)[0].astype(np.int64); NP = int(pid_all.max() + 1)
    b_all = L.bytes.to_numpy().astype(float); st_all = L.status.astype(str).to_numpy()
    E_all = (st_all != 'censored').astype(float)

    cut = min(T1 - A_THR - 6.5 * H, win.max() - A_THR)        # every included file is due before the last run
    tc_all = L.tc.to_numpy(); inc = tc_all <= cut
    if a.exclude_birth_day:       # exploratory (Amendment 2, item 5): drop files created on one UTC day
        d0 = pd.Timestamp(a.exclude_birth_day).timestamp()
        inc &= ~((tc_all >= d0) & (tc_all < d0 + 86400))
    tc = tc_all[inc]; b = b_all[inc]; pid = pid_all[inc]
    death = np.where(st_all[inc] == 'censored', np.inf, tc + L.T_hi.to_numpy()[inc])
    due = tc + A_THR

    def replay(Rs):
        k = np.searchsorted(Rs, due, side='left'); c = Rs[k]
        assert k.min() >= 1 and c.max() <= T1
        copied = death > c
        return six(pid, NP, b, copied, np.minimum(death, c) - tc)

    S_act = replay(R)
    S_cf = 0
    for phi in np.arange(NPHASE) * p_pre / NPHASE:
        S_cf = S_cf + replay(np.arange(T0 - 3 * p_pre + phi, T1 + 3 * p_pre, p_pre))
    S_cf = S_cf / NPHASE

    kh = P.KM(L.T_hi.to_numpy(), E_all); del L

    def mod(wf):
        Sb, Sc = kh.S(wf * b_all), kh.S(wf)
        Cb, Vb = model(Sb, P_win); Cc, Vc = model(Sc, P_win)
        return np.array([Cb, Vb, Cc, Vc])

    point_mod = mod(np.ones(n_all))
    rng = np.random.default_rng(a.seed)
    reps_act, reps_cf, reps_mod = [], [], []
    for r in range(a.reps):
        w = rng.multinomial(NP, np.full(NP, 1 / NP)).astype(float)
        reps_act.append(S_act @ w); reps_cf.append(S_cf @ w); reps_mod.append(mod(w[pid_all]))
    os.makedirs(a.out, exist_ok=True)
    np.savez(os.path.join(a.out, f'{a.label}_reps.npz'), act=np.array(reps_act), cf=np.array(reps_cf),
             mod=np.array(reps_mod), act_point=S_act.sum(1), cf_point=S_cf.sum(1), mod_point=point_mod)
    oa, oc = fr(S_act.sum(1)), fr(S_cf.sum(1))
    out = {'label': a.label, 'fs': a.fs, 'records_loaded': None if nrec is None else int(nrec), 'duplicates_dropped_by_event': {str(k): int(v) for k, v in dropped.items()},
           'rclose_in_window': n_rclose, 'lifecycles': int(n_all), 'replayed': int(inc.sum()),
           'TB_replayed': float(b.sum() / 1e12), 'birth_cutoff_utc': str(pd.Timestamp(cut, unit='s')),
           'W3_runs': int(len(win)), 'W3_mean_interval_h': float(P_win.mean() / H), 'p_pre_h': p_pre / H,
           'window': a.window, 'excluded_birth_day': a.exclude_birth_day,
           'directory_trees': NP, 'reps': a.reps, 'seed': a.seed,
           'act': dict(zip(['C_bytes', 'V_h_bytes', 'C_count', 'V_h_count'], map(float, oa))),
           'cf': dict(zip(['C_bytes', 'V_h_bytes', 'C_count', 'V_h_count'], map(float, oc))),
           'model_W3': dict(zip(['C_bytes', 'V_h_bytes', 'C_count', 'V_h_count'], map(float, point_mod))),
           'elapsed_s': round(time.time() - t_start, 1)}
    json.dump(out, open(os.path.join(a.out, f'{a.label}_outcomes.json'), 'w'), indent=1)
    print(json.dumps(out, indent=1), flush=True)


def ci(x):
    return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]


def pool(a):
    pred = json.load(open(a.pred)); pred_o = json.load(open(a.pred_orig)) if a.pred_orig else None
    per = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(a.out, '*_outcomes.json')))]
    allab = [p['label'] for p in per]
    labels = [l for l in allab if l in pred['per_fs']]          # primary: pooled over these only
    explo = [l for l in allab if l not in pred['per_fs']]
    Z = {p['label']: np.load(os.path.join(a.out, f"{p['label']}_reps.npz")) for p in per}

    def metrics(act, cf, mods, wb, wc):
        """act, cf: six-sum vectors (or reps x 6); mods: list of model 4-vectors per file system (or reps x 4)."""
        A_, C_ = fr(act.T), fr(cf.T)
        M = np.array(mods)                        # fs x 4 (x reps)
        mb = np.array(wb); mc = np.array(wc)
        Mp = np.array([(M[:, 0] * mb).sum(0) / mb.sum(0), (M[:, 1] * mb).sum(0) / mb.sum(0),
                       (M[:, 2] * mc).sum(0) / mc.sum(0), (M[:, 3] * mc).sum(0) / mc.sum(0)])
        out = {}
        for wn, jC, jV in (('bytes', 0, 1), ('count', 2, 3)):
            out[wn] = {'R_real': C_[jV] / A_[jV], 'dC_real_pct': 100 * (A_[jC] / C_[jC] - 1),
                       'V_act_over_model': A_[jV] / Mp[jV], 'C_act_over_model': A_[jC] / Mp[jC],
                       'V_act_h': A_[jV], 'V_cf_h': C_[jV], 'C_act': A_[jC], 'C_cf': C_[jC],
                       'V_model_h': Mp[jV], 'C_model': Mp[jC]}
        return out

    def unit(ls, point):
        if point:
            act = sum(Z[l]['act_point'] for l in ls); cf = sum(Z[l]['cf_point'] for l in ls)
            mods = [Z[l]['mod_point'] for l in ls]
            wb = [Z[l]['act_point'][0] for l in ls]; wc = [Z[l]['act_point'][3] for l in ls]
        else:
            act = sum(Z[l]['act'] for l in ls); cf = sum(Z[l]['cf'] for l in ls)
            mods = [Z[l]['mod'].T for l in ls]
            wb = [Z[l]['act'][:, 0] for l in ls]; wc = [Z[l]['act'][:, 3] for l in ls]
        return metrics(act, cf, mods, wb, wc)

    def predicted(src, u, wn):
        p = src[wn] if u == 'pooled' else src['per_fs'][u][wn]
        return p

    res = {'units': {}}
    for u, ls in [(l, [l]) for l in labels + explo] + [('pooled', labels)]:
        pt, bs = unit(ls, True), unit(ls, False)
        d = {}
        for wn in ('bytes', 'count'):
            pr = predicted(pred, u, wn) if (u == 'pooled' or u in pred['per_fs']) else None
            e = {k: float(v) for k, v in pt[wn].items()}
            e.update({k + '_ci95': ci(bs[wn][k]) for k in ('R_real', 'dC_real_pct', 'V_act_over_model', 'C_act_over_model')})
            if pr is not None:
                e['R_pred'] = pr['R_pred']; e['R_pred_ci95'] = pr['R_pred_ci95']
                e['dC_pred_pct'] = pr['dC_pred_pct']; e['dC_pred_pct_ci95'] = pr['dC_pred_pct_ci95']
                e['H1_rel_error'] = e['R_real'] / pr['R_pred'] - 1
                e['H1_met'] = bool(abs(e['H1_rel_error']) <= 0.10)
                lo, hi = pr['dC_pred_pct_ci95']
                e['H2a_met'] = bool((lo <= e['dC_real_pct'] <= hi) or abs(e['dC_real_pct'] - pr['dC_pred_pct']) < 1.0)
                e['H2b_met'] = bool(e['dC_real_pct'] < 3.0)
                if pred_o is not None:
                    po = predicted(pred_o, u, wn)
                    e['R_pred_original'] = po['R_pred']; e['dC_pred_pct_original'] = po['dC_pred_pct']
                    e['H1_rel_error_original'] = e['R_real'] / po['R_pred'] - 1
            e['H3_met'] = bool(all(0.95 <= x <= 1.05 for x in e['V_act_over_model_ci95'] + e['C_act_over_model_ci95']))
            d[wn] = e
        res['units'][u] = d
    res['primary_units'] = labels; res['exploratory_units'] = explo
    json.dump(res, open(os.path.join(a.out, 'outcomes.json'), 'w'), indent=1)
    for u in labels + ['pooled'] + explo:
        for wn in ('bytes', 'count'):
            e = res['units'][u][wn]
            print('%-6s %-5s R_real %.3f %s  R_pred %.3f  H1 %s | dC_real %.2f%% %s  dC_pred %.2f%%  H2a %s H2b %s | '
                  'V/model %.3f %s  C/model %.3f %s  H3 %s' % (
                      u, wn, e['R_real'], np.round(e['R_real_ci95'], 3), e.get('R_pred', np.nan), e.get('H1_met'),
                      e['dC_real_pct'], np.round(e['dC_real_pct_ci95'], 2), e.get('dC_pred_pct', np.nan),
                      e.get('H2a_met'), e.get('H2b_met'), e['V_act_over_model'], np.round(e['V_act_over_model_ci95'], 3),
                      e['C_act_over_model'], np.round(e['C_act_over_model_ci95'], 3), e['H3_met']))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--fs'); ap.add_argument('--label'); ap.add_argument('--in', dest='inp'); ap.add_argument('--release')
    ap.add_argument('--p-pre-from'); ap.add_argument('--plog', action='append', default=[])
    ap.add_argument('--out', required=True); ap.add_argument('--reps', type=int, default=400)
    ap.add_argument('--seed', type=int, default=15); ap.add_argument('--pool', action='store_true')
    ap.add_argument('--pred'); ap.add_argument('--pred-orig')
    ap.add_argument('--window', choices=('w3', 'w4'), default='w3', help='w4: Amendment 2 (records 2026-11-20 to 2026-12-20 UTC)')
    ap.add_argument('--exclude-birth-day', help='exploratory: drop files created on this UTC day (YYYY-MM-DD)')
    a = ap.parse_args()
    T0, T1 = WINDOWS[a.window]; P.T0, P.T1 = T0, T1   # the W3 values unless --window w4
    pool(a) if a.pool else one_fs(a)
