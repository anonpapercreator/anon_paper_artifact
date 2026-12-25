"""e15: registered predictions for the October 2026 change from 6-hour to 4-hour runs.
Implements Section 5 of ANALYSIS_PLAN.md. Uses W1 (August 28 to September 26, 2026) data only.

usage:
  python3 predict.py --fs A --label A --in DIR_WITH_W1_TSV_GZ --e10 E10_RESULTS_JSON \
      --plog OLD_LOG --plog NEW_LOG --out OUTDIR [--reps 400] [--seed 15]
  python3 predict.py --pool --out OUTDIR          (after all file systems)

Per file system: rebuilds the e10 lifecycles from the non-RCLOSE records (the e13 loader), checks
them against e10, estimates the Kaplan-Meier curves by volume and by count, and evaluates the model
(Section 5, i.i.d.-interval form as in e12) at
  pre:  equally spaced runs at the mean W1 interval of this file system (policy log);
  post: the W3 intervals of this file system (policy log, October 21 to November 19, 2026, UTC).
Bootstrap: multinomial over directory trees within the file system (stratified by file system
when pooled), 400 replicates.
"""
import argparse, glob, json, os, re, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e10_multi_fs'))
sys.path.insert(0, os.path.join(HERE, '..', 'e13_lifecycle_classes'))
import pipeline as P          # noqa: E402  e10: lifecycles, KM, GRID, DX, T0/T1 (W1)
import classes as C13         # noqa: E402  e13: loader that keeps RCLOSE separately

A_THR = 30 * 60.0
H = 3600.0
LOG_OFFSET = 0               # the released policy logs are UTC
W1 = (pd.Timestamp('2026-08-28').timestamp(), pd.Timestamp('2026-09-27').timestamp())
W3 = (pd.Timestamp('2026-10-21').timestamp(), pd.Timestamp('2026-11-20').timestamp())
W4 = (pd.Timestamp('2026-11-20').timestamp(), pd.Timestamp('2026-12-20').timestamp())   # Amendment 2
WINDOWS = {'w3': W3, 'w4': W4}
PAT1 = re.compile(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*?[Pp]olicy '?([A-Za-z0-9]+)_migrate_policy'? submitted (\d+|no) records")
PAT2 = re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*"policy_name":"([A-Za-z0-9]+)_migrate_policy".*No records submitted')


def runs_from_logs(paths, fs):
    t = set()
    for p in paths:
        for line in open(p, errors='replace'):
            m = PAT1.search(line) or PAT2.search(line)
            if m and m.group(2).upper() == fs.upper():
                t.add(pd.Timestamp(m.group(1)).timestamp() - LOG_OFFSET)
    return np.array(sorted(t))


def model(S, Pint):
    """Section 5, i.i.d. intervals: C = E[G(a+P)-G(a)]/E[P], V = E[H(a+P)-H(a)]/E[P] (hours)."""
    G = np.r_[0, np.cumsum((S[1:] + S[:-1]) / 2 * P.DX)]
    Hh = np.r_[0, np.cumsum((G[1:] + G[:-1]) / 2 * P.DX)]
    Pint = np.atleast_1d(np.asarray(Pint, dtype=float))
    c = (np.interp(A_THR + Pint, P.GRID, G) - np.interp(A_THR, P.GRID, G)).mean() / Pint.mean()
    v = (np.interp(A_THR + Pint, P.GRID, Hh) - np.interp(A_THR, P.GRID, Hh)).mean() / Pint.mean() / H
    return float(c), float(v)


def one_fs(a):
    t0 = time.time()
    R = runs_from_logs(a.plog, a.fs)
    r1 = R[(R >= W1[0]) & (R < W1[1])]; p_pre = float(np.diff(r1).mean())
    WP = WINDOWS[a.window]
    r3 = R[(R >= WP[0]) & (R < WP[1])]; P_post = np.diff(r3)
    assert len(P_post) > 100, f'{a.fs}: too few {a.window} runs'
    assert P_post.max() < P.HOR - A_THR, 'interval beyond the survival horizon'

    A, dropped, nfiles, nrec = C13.load(a.inp)
    rc = A['ev'] == 4
    nonrc = {k: A.pop(k)[~rc] for k in ('t', 'key', 'ev', 'size', 'nlink', 'prefix')}
    del A, rc
    L = P.lifecycles(nonrc); del nonrc
    e10 = json.load(open(a.e10))
    if not a.completed:   # W1 directories only: must equal e10 exactly
        assert len(L) == e10['lifecycles'], 'lifecycles differ from e10'
        assert abs(L.bytes.sum() / 1e12 - e10['TB_written']) < 1e-9 * e10['TB_written'], 'bytes differ from e10'

    E = (L.status != 'censored').to_numpy().astype(float); b = L.bytes.to_numpy().astype(float)
    kh = P.KM(L.T_hi.to_numpy(), E)
    pid = np.unique(L.prefix.to_numpy(), return_inverse=True)[1].ravel(); NP = int(pid.max() + 1)

    def evalw(w):
        S = kh.S(w)
        cpre, vpre = model(S, [p_pre]); cpost, vpost = model(S, P_post)
        return [cpre, vpre, cpost, vpost, float(w.sum())]

    point = {'bytes': evalw(b), 'count': evalw(np.ones(len(L)))}
    # check against e10 at the same schedule: equal 6 h and equal 1 h
    S_b = kh.S(b)
    chk = model(S_b, [6 * H])[1] / model(S_b, [1 * H])[1]
    if not a.completed:
        assert abs(chk - e10['bytes']['Vratio_1h']) < 1e-9, f'model check failed: {chk} vs {e10["bytes"]["Vratio_1h"]}'

    rng = np.random.default_rng(a.seed); reps = {'bytes': [], 'count': []}
    for r in range(a.reps):
        mm = rng.multinomial(NP, np.full(NP, 1 / NP))[pid].astype(float)
        reps['bytes'].append(evalw(mm * b)); reps['count'].append(evalw(mm))
    os.makedirs(a.out, exist_ok=True)
    np.savez(os.path.join(a.out, f'{a.label}_reps.npz'), bytes=np.array(reps['bytes']), count=np.array(reps['count']))
    out = {'label': a.label, 'fs': a.fs, 'lifecycles': int(len(L)), 'TB_written_W1': float(b.sum() / 1e12),
           'W1_runs': int(len(r1)), 'p_pre_h': p_pre / H, 'post_window': a.window,
           f'{a.window.upper()}_runs': int(len(r3)),
           f'{a.window.upper()}_mean_interval_h': float(P_post.mean() / H),
           f'{a.window.upper()}_mean_wait_h': float((P_post ** 2).mean() / (2 * P_post.mean()) / H),
           'directory_trees': NP, 'reps': a.reps, 'seed': a.seed, 'completed_W1': bool(a.completed)}
    for wn in ('bytes', 'count'):
        cpre, vpre, cpost, vpost, _ = point[wn]; X = np.array(reps[wn])
        Rr = X[:, 1] / X[:, 3]; dC = 100 * (X[:, 2] / X[:, 0] - 1)
        out[wn] = {'C_pre': cpre, 'V_pre_h': vpre, 'C_post': cpost, 'V_post_h': vpost,
                   'R_pred': vpre / vpost, 'dC_pred_pct': 100 * (cpost / cpre - 1),
                   'R_pred_ci95': [float(np.percentile(Rr, 2.5)), float(np.percentile(Rr, 97.5))],
                   'dC_pred_pct_ci95': [float(np.percentile(dC, 2.5)), float(np.percentile(dC, 97.5))]}
    out['elapsed_s'] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(a.out, f'{a.label}_predictions.json'), 'w'), indent=1)
    print(json.dumps(out, indent=1))


def pool(a):
    files = sorted(glob.glob(os.path.join(a.out, '*_predictions.json')))
    per = [json.load(open(f)) for f in files]
    out = {'file_systems': [p['label'] for p in per], 'per_fs': {p['label']: p for p in per}}
    for wn in ('bytes', 'count'):
        X = [np.load(os.path.join(a.out, f"{p['label']}_reps.npz"))[wn] for p in per]   # reps x [Cpre,Vpre,Cpost,Vpost,w]
        def agg(cols):   # weighted by the (resampled) W1 bytes or files of each file system
            w = np.stack([x[:, 4] for x in cols], 1)
            return lambda j: (np.stack([x[:, j] for x in cols], 1) * w).sum(1) / w.sum(1)
        f = agg(X)
        Cpre, Vpre, Cpost, Vpost = f(0), f(1), f(2), f(3)
        pt = [[p[wn][k] for k in ('C_pre', 'V_pre_h', 'C_post', 'V_post_h')] for p in per]
        wpt = np.array([p['TB_written_W1'] if wn == 'bytes' else p['lifecycles'] for p in per], dtype=float)
        ptc = (np.array(pt) * wpt[:, None]).sum(0) / wpt.sum()
        Rr = Vpre / Vpost; dC = 100 * (Cpost / Cpre - 1)
        out[wn] = {'C_pre': ptc[0], 'V_pre_h': ptc[1], 'C_post': ptc[2], 'V_post_h': ptc[3],
                   'R_pred': ptc[1] / ptc[3], 'dC_pred_pct': 100 * (ptc[2] / ptc[0] - 1),
                   'R_pred_ci95': [float(np.percentile(Rr, 2.5)), float(np.percentile(Rr, 97.5))],
                   'dC_pred_pct_ci95': [float(np.percentile(dC, 2.5)), float(np.percentile(dC, 97.5))]}
    json.dump(out, open(os.path.join(a.out, 'predictions.json'), 'w'), indent=1)
    for wn in ('bytes', 'count'):
        o = out[wn]
        print(wn, 'pooled: V %.3f -> %.3f h, R_pred %.3f %s, dC_pred %.2f%% %s' % (
            o['V_pre_h'], o['V_post_h'], o['R_pred'], np.round(o['R_pred_ci95'], 3),
            o['dC_pred_pct'], np.round(o['dC_pred_pct_ci95'], 2)))
    for p in per:
        wk = p.get('post_window', 'w3').upper()
        print(p['label'], 'p_pre %.2f h, %s mean %.2f h;' % (p['p_pre_h'], wk, p[wk + '_mean_interval_h']),
              'bytes R %.3f dC %.2f%%;' % (p['bytes']['R_pred'], p['bytes']['dC_pred_pct']),
              'count R %.3f dC %.2f%%' % (p['count']['R_pred'], p['count']['dC_pred_pct']))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--fs'); ap.add_argument('--label'); ap.add_argument('--in', dest='inp')
    ap.add_argument('--e10'); ap.add_argument('--plog', action='append', default=[])
    ap.add_argument('--out', required=True); ap.add_argument('--reps', type=int, default=400)
    ap.add_argument('--seed', type=int, default=15); ap.add_argument('--pool', action='store_true')
    ap.add_argument('--window', choices=('w3', 'w4'), default='w3', help='post-change window of the run intervals (w4: Amendment 2)')
    ap.add_argument('--completed', action='store_true',
                    help='input includes W2-directory records timed in W1 (amendment 1); skips the e10 equality checks')
    a = ap.parse_args()
    pool(a) if a.pool else one_fs(a)
