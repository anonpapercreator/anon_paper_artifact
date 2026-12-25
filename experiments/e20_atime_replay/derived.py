"""e20 step 5: derived numbers for the paper (second internal review, December 23, 2026). Reads only result files.

 1. Audit records read and reducer throughput, from the extraction logs inside the audit tars.
 2. Selected file versions with no completed copy (e19 aggregates) and what happened to them (e19 versions.py
    output ver_w1/ver_w3: the next version of the same file with a completed copy).
 3. Pooled A-I exposure and unprotected volume under the create, first-close and last-close rules (replay_tw.py),
    with the measured time from selection to the first completed copy of copied versions added by (A4).
 4. The bound a + E[P^2]/(2E[P]) prediction of the 4-hour change, pooled by first-month bytes.

usage: python3 derived.py OUT_JSON
"""
import glob, json, os, re, sys, tarfile, importlib
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.join(HERE, '..')
DATA = 'RAW_EXTRACTS'
sys.path.insert(0, os.path.join(EXP, 'e19_protection_delay')); an = importlib.import_module('analyse')
out = {}

# 1. extraction logs
rx = re.compile(r'files (\d+), records read (\d+), kept (\d+).*elapsed (\d+) s'); rows = []
for sub in ('multi_fs', 'multi_fs_w2', 'multi_fs_w3'):
    for p in sorted(glob.glob(f'{DATA}/{sub}/*.tar')):
        if os.path.getsize(p) < 1000: continue
        with tarfile.open(p) as t:
            for m in t.getmembers():
                if not m.name.endswith('.log'): continue
                b = os.path.basename(m.name)[:-4].split('_'); mm = rx.search(t.extractfile(m).read().decode(errors='replace'))
                rows.append(dict(window=sub, fs=b[0], day=b[1], dir=b[-1], read=int(mm[2]), kept=int(mm[3]), elapsed=int(mm[4])))
L = pd.DataFrame(rows); k = ['fs', 'day', 'dir']
idx = {w: L[L.window == w].set_index(k).read for w in ('multi_fs', 'multi_fs_w2', 'multi_fs_w3')}
pre = pd.concat([idx['multi_fs'], idx['multi_fs_w2']]); allr = pd.concat([pre, idx['multi_fs_w3']])
out['audit_records'] = {'by_extraction_B': (L.groupby('window').read.sum() / 1e9).to_dict(),
                        'first_month_with_lookback_distinct_B': float(pre[~pre.index.duplicated()].sum() / 1e9),
                        'all_distinct_B': float(allr[~allr.index.duplicated()].sum() / 1e9),
                        'records_per_s_per_process': float(L.read.sum() / L.elapsed.sum()), 'kept_share': float(L.kept.sum() / L.read.sum())}

# 2. versions with no completed copy
LAB = an.LAB; END = {'W1': pd.Timestamp('2026-09-29 14:00', tz='UTC').timestamp(),
                     'W3': pd.Timestamp('2026-11-22 14:00', tz='UTC').timestamp()}
for w, agg, ver in (('W1', 'agg_full_w1.tsv.gz', 'ver_w1.tsv.gz'), ('W3', 'agg_full_w3.tsv.gz', 'ver_w3.tsv.gz')):
    R = os.path.join(EXP, 'e19_protection_delay', 'results')
    F, _ = an.load(os.path.join(R, agg), w); pool = an.POOL[w]; F = F[F.lab.isin(pool)]; t0, t1 = an.WIN[w]
    V = pd.read_csv(os.path.join(R, ver), sep='\t', dtype={'mount': str})
    V['lab'] = V.mount.str.replace('/gpfs/', '', regex=False).str.upper().map(LAB)
    V = V[V.lab.isin(pool) & (V.start_hour * 3600 >= t0) & (V.start_hour * 3600 < t1)]
    tb = F.bytes.sum(); later = V[V.outcome != 'none']; x = later.h_to_first.astype(float) + 0.5; wgt = later.bytes.astype(float)
    o = np.argsort(x.to_numpy()); cw = np.cumsum(wgt.to_numpy()[o]) / wgt.sum()
    ok = F[F.ngroups >= 1]; none = V[V.outcome == 'none']
    s1 = (ok.bytes * ok.d1_h).sum() + (later.bytes * x).sum() + (none.bytes * (END[w] - (none.start_hour * 3600 + 1800)) / 3600).sum()
    out[f'versions_{w}'] = {'share_selected_bytes_no_copy': float(F.bytes[F.ngroups == 0].sum() / tb),
                            'share_selected_files_no_copy': float(F.objects[F.ngroups == 0].sum() / F.objects.sum()),
                            'TB_no_copy': float(V.bytes.sum() / 1e12), 'codes': V.groupby('code').bytes.sum().div(V.bytes.sum()).to_dict(),
                            'outcome_share_bytes': V.groupby('outcome').bytes.sum().div(V.bytes.sum()).to_dict(),
                            'h_to_later_first_copy_mean': float(np.average(x, weights=wgt)), 'p50': float(x.to_numpy()[o][np.searchsorted(cw, .5)]),
                            'mean_h_selection_to_first_copy_all_selected': float(s1 / (ok.bytes.sum() + V.bytes.sum())),
                            'mean_h_selection_to_first_copy_copied_versions': float(np.average(F[F.ngroups == 3].d1_h, weights=F[F.ngroups == 3].bytes))}

# 3. write rules
S = json.load(open(os.environ.get('E20_TW', os.path.join(HERE, 'results', 'e20_tw_w1.json'))))['summary']; T1 = out['versions_W1']['mean_h_selection_to_first_copy_copied_versions']
out['write_rules'] = {}
for r in ('create', 'write1', 'write'):
    s = S[r]; rate = s['TB_per_h']; v6, v1, v4 = s['V_p6_h_bytes'], s['V_p1_h_bytes'], s['V_p4_h_bytes']; c6, c1 = s['C_p6_bytes'], s['C_p1_bytes']
    out['write_rules'][r] = {'fold_selection': v6 / v1, 'TB_6h': v6 * rate, 'TB_1h': v1 * rate, 'fold_6h_4h': v6 / v4,
                             'TB_6h_first_copy': (v6 + c6 * T1) * rate, 'TB_1h_first_copy': (v1 + c1 * T1) * rate,
                             'fold_first_copy': (v6 + c6 * T1) / (v1 + c1 * T1), 'fold_count': s['reduction_p6_p1_count'],
                             'added_writes_pct_bytes': s['added_writes_pct_bytes']}
out['write_rules']['check_share_copied_bytes_written_after_selection'] = {'first_close': S['check_pooled_share_copied_bytes_first_close_after_selection'],
                                                                         'last_close': S['check_pooled_share_copied_bytes_written_after_selection'],
                                                                         'library_logs_W1': out['versions_W1']['share_selected_bytes_no_copy']}

# 4. bound prediction of the change
P = json.load(open(os.path.join(EXP, 'e15_interval_change_eval', 'predictions_amended.json')))
num = sum(u['TB_written_W1'] * (0.5 + u['p_pre_h'] / 2) for u in P['per_fs'].values())
den = sum(u['TB_written_W1'] * (0.5 + u['W3_mean_wait_h']) for u in P['per_fs'].values())
out['bound_change'] = {'bound_ratio': num / den, 'model_ratio': P['bytes']['R_pred'], 'bound_over_model': num / den / P['bytes']['R_pred']}
json.dump(out, open(sys.argv[1], 'w'), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
