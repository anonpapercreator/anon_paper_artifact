"""e13: reads during the life of short-lived files . Implements ANALYSIS_PLAN.md.

Step 1 rebuilds the e10 lifecycles from the non-RCLOSE records of a --reads extract and
checks them against the e10 results for the same file system. Step 2 assigns read closes
to lifecycles and classifies observed deaths at ages up to 28 days as R0 (no read close
during the life) or R1 (at least one).

usage: python3 classes.py --in DIR_WITH_TSV_GZ --fs NAME --e10 E10_RESULTS_JSON --out OUTDIR
"""
import argparse, glob, gzip, json, os, sys, time
import numpy as np, pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'e10_multi_fs'))
import pipeline as P   # e10: lifecycles(), KM, metrics(), _hex64, COLS, T0/T1

EVC = {'CREATE': 0, 'WCLOSE': 1, 'UNLINK': 2, 'RENAME': 3, 'RCLOSE': 4}   # e10 codes; others -1
DAY, M = 86400, 60
AGE_BINS = [(0, 30 * M, 'lt30m'), (30 * M, DAY, '30m_1d'), (DAY, 28 * DAY, '1d_28d')]


def load(d):
    """The e10 loader with RCLOSE kept (code 4) and the node class added.
    Duplicate removal is the e10 rule (all loaded fields equal); records of different
    event types never collide, so the non-RCLOSE rows are exactly the e10 rows.
    The extension is kept only for CREATE records (returned separately) to limit memory."""
    import pyarrow.csv as pc, pyarrow as pa, pyarrow.compute as pcc
    fs = sorted(glob.glob(os.path.join(d, '*.tsv.gz')))
    ro = pc.ReadOptions(column_names=P.COLS); po = pc.ParseOptions(delimiter='\t', quote_char=False)
    co = pc.ConvertOptions(include_columns=['t', 'ev', 'key', 'size', 'nlink', 'ext', 'prefix', 'node'],
                           column_types={'t': pa.float64(), 'ev': pa.string(), 'key': pa.string(),
                                         'size': pa.float64(), 'nlink': pa.float32(), 'ext': pa.string(),
                                         'prefix': pa.string(), 'node': pa.string()},
                           null_values=['', '-'], strings_can_be_null=True)
    A = {k: [] for k in ('t', 'ev', 'key', 'size', 'nlink', 'prefix', 'node')}; X = []; nrec = 0
    for f in fs:
        if os.path.getsize(f) <= 64:
            with gzip.open(f, 'rb') as g:
                if not g.read(1): continue
        x = pc.read_csv(f, read_options=ro, parse_options=po, convert_options=co); nrec += x.num_rows
        t = x['t'].to_numpy(zero_copy_only=False); w = (t >= P.T0) & (t < P.T1)
        if not w.any(): continue
        x = x.filter(pa.array(w))
        de = x['ev'].fill_null('').dictionary_encode().combine_chunks()
        lut = np.array([EVC.get(v, -1) for v in de.dictionary.to_pylist()], dtype=np.int8)
        ev = lut[de.indices.to_numpy(zero_copy_only=False)]
        A['t'].append(x['t'].to_numpy(zero_copy_only=False)); A['ev'].append(ev)
        A['key'].append(P._hex64(x['key'])); A['prefix'].append(P._hex64(x['prefix']))
        A['size'].append(x['size'].to_numpy(zero_copy_only=False).astype(np.float64))
        A['nlink'].append(x['nlink'].to_numpy(zero_copy_only=False).astype(np.float32))
        A['node'].append(pcc.fill_null(pcc.equal(x['node'], 'U'), False).to_numpy(zero_copy_only=False))
        c = ev == 0
        if c.any():
            xc = x.filter(pa.array(c))
            X.append(pd.DataFrame({'key': P._hex64(xc['key']), 'tc': xc['t'].to_numpy(zero_copy_only=False),
                                   'ext': xc['ext'].fill_null('-').to_pylist()}))
    A = {k: np.concatenate(v) for k, v in A.items()}
    n0 = len(A['t'])
    o = np.lexsort((A['prefix'], np.nan_to_num(A['nlink'], nan=-1), np.nan_to_num(A['size'], nan=-1),
                    A['ev'], A['t'], A['key']))
    same = np.ones(n0 - 1, dtype=bool)
    for k in ('key', 't', 'ev', 'size', 'nlink', 'prefix'):
        a = A[k][o]; eq = a[1:] == a[:-1]
        if a.dtype.kind == 'f': eq |= np.isnan(a[1:]) & np.isnan(a[:-1])
        same &= eq
    keep = np.ones(n0, dtype=bool); keep[o[1:][same]] = False; del o, same
    dropped_by_ev = {int(e): int(c) for e, c in zip(*np.unique(A['ev'][~keep], return_counts=True))}
    for k in list(A): A[k] = A[k][keep]
    A['create_ext'] = pd.concat(X, ignore_index=True).drop_duplicates(['key', 'tc']) if X else None
    return A, dropped_by_ev, len(fs), nrec


def first_ext(A, L):
    """Extension at the CREATE of each lifecycle (key, tc)."""
    E = A['create_ext']
    if E is None: return np.full(len(L), '-', dtype=object)
    return L[['key', 'tc']].merge(E, on=['key', 'tc'], how='left')['ext'].fillna('-').to_numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='inp', required=True); ap.add_argument('--fs', required=True)
    ap.add_argument('--e10', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--reps', type=int, default=400); ap.add_argument('--seed', type=int, default=13)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    A, dropped, nfiles, nrec = load(a.inp)
    rc = A['ev'] == 4
    R = pd.DataFrame({'key': A['key'][rc], 't': A['t'][rc], 'user': A['node'][rc]})
    del A['node']
    nonrc = {}
    for k in ('t', 'key', 'ev', 'size', 'nlink', 'prefix'):   # one column at a time to limit peak memory
        nonrc[k] = A.pop(k)[~rc]
    del rc
    L = P.lifecycles(nonrc); del nonrc

    # ---- step 1: the lifecycles must equal e10 -------------------------------------------
    e10 = json.load(open(a.e10))
    E = (L.status != 'censored').to_numpy().astype(float); b = L.bytes.to_numpy()
    kh = P.KM(L.T_hi.to_numpy(), E)
    chk = {'lifecycles': [int(len(L)), e10['lifecycles']],
           'status': [{k: int(v) for k, v in L.status.value_counts().items()}, e10['status']],
           'TB_written': [float(b.sum() / 1e12), e10['TB_written']],
           'duplicates_dropped_non_rclose': [int(sum(v for e, v in dropped.items() if e != 4)),
                                             e10['duplicate_records_dropped_in_window']]}
    for wn, w in (('bytes', b), ('count', np.ones(len(L)))):
        m = P.metrics(kh.S(w), e10['peff_h'])
        for k in ('Vratio_1h', 'Cinc_1h_pct', 'waste_28d', 'S_28d'):
            chk[f'{wn}.{k}'] = [m[k], e10[wn][k]]
    ok = all((abs(x - y) <= 1e-9 * max(1, abs(y))) if isinstance(x, float) else x == y for x, y in chk.values())
    print('step 1 (lifecycles equal e10):', 'PASS' if ok else 'FAIL')
    for k, v in chk.items(): print('  ', k, v)
    if not ok: sys.exit('lifecycles differ from e10: stop')

    # ---- step 2: assign read closes to lifecycles -----------------------------------------
    L['end'] = np.where(L.status == 'death', L.td, np.where(L.status == 'reuse', L.tlast, P.T1))
    L['lid'] = np.arange(len(L))
    Ru = R[R.user].sort_values('t', kind='mergesort'); Ls = L[['key', 'tc', 'end', 'lid']].sort_values('tc', kind='mergesort')
    J = pd.merge_asof(Ru, Ls, left_on='t', right_on='tc', by='key', direction='backward', allow_exact_matches=False)
    J = J[J.lid.notna() & (J.t < J.end)]
    lid = J.lid.astype(np.int64).to_numpy()
    nread = np.bincount(lid, minlength=len(L))
    tfirst = np.full(len(L), np.nan); tlastr = np.full(len(L), np.nan)
    g = J.groupby('lid').t; tfirst[g.min().index.astype(int)] = g.min().to_numpy(); tlastr[g.max().index.astype(int)] = g.max().to_numpy()
    L['nread'] = nread; L['tfirst_read'] = tfirst; L['tlast_read'] = tlastr
    L['ext'] = first_ext(A, L); del A
    rstat = {'rclose_in_window': int(len(R)), 'rclose_user_nodes': int(R.user.sum()),
             'rclose_assigned_to_a_lifecycle': int(len(J)),
             'rclose_unassigned_share': float(1 - len(J) / max(1, R.user.sum()))}

    # ---- step 3: classes of observed deaths at ages up to 28 days -------------------------
    D = L[(L.status == 'death') & ((L.td - L.tc) <= 28 * DAY)].copy()
    D['age'] = D.td - D.tc; D['R1'] = D.nread > 0
    pid_all = np.unique(D.prefix.to_numpy(), return_inverse=True)[1].ravel(); NP = pid_all.max() + 1
    def shares(w, mask_bins):
        out = {}
        for lo, hi, nm in [(0, 28 * DAY, 'all')] + AGE_BINS:
            m = (D.age > lo) & (D.age <= hi) if nm != 'lt30m' else (D.age <= hi)
            if nm == 'all': m = D.age <= hi
            ww = w * m.to_numpy()
            out[nm] = float((ww * D.R1.to_numpy()).sum() / ww.sum()) if ww.sum() > 0 else None
        return out
    res = {'fs': a.fs, 'input_files': nfiles, 'records_in_files': int(nrec), 'reads': rstat,
           'deaths_le_28d': int(len(D)), 'TB_deleted_le_28d': float(D.bytes.sum() / 1e12),
           'deaths_by_age_bin': {nm: int(((D.age > lo) & (D.age <= hi)).sum() if nm != 'lt30m' else (D.age <= hi).sum())
                                 for lo, hi, nm in AGE_BINS}}
    one = np.ones(len(D)); by = D.bytes.to_numpy()
    res['R1_share'] = {'count': shares(one, True), 'bytes': shares(by, True)}
    rng = np.random.default_rng(a.seed); B = {'count': [], 'bytes': []}
    for r in range(a.reps):
        mm = rng.multinomial(NP, np.full(NP, 1 / NP))[pid_all].astype(float)
        B['count'].append(shares(mm, True)); B['bytes'].append(shares(mm * by, True))
    res['R1_share_ci95'] = {wn: {nm: [float(np.nanpercentile([x[nm] if x[nm] is not None else np.nan for x in B[wn]], q)) for q in (2.5, 97.5)]
                                 for nm in B[wn][0]} for wn in B}
    R1 = D[D.R1]
    res['R1_reads_per_file'] = {'1': int((R1.nread == 1).sum()), '2-9': int(((R1.nread >= 2) & (R1.nread <= 9)).sum()),
                                '10+': int((R1.nread >= 10).sum())}
    q = lambda x: {p: float(np.percentile(x, p)) for p in (10, 25, 50, 75, 90)} if len(x) else None
    res['R1_hours_birth_to_first_read'] = q((R1.tfirst_read - R1.tc).to_numpy() / 3600)
    res['R1_hours_last_read_to_deletion'] = q((R1.td - R1.tlast_read).to_numpy() / 3600)
    for cls, sub in (('R0', D[~D.R1]), ('R1', R1)):
        ex = sub.groupby('ext').bytes.agg(['sum', 'size']).sort_values('sum', ascending=False)
        res[f'{cls}_top_ext_by_bytes'] = [[str(i), float(r['sum'] / max(1, sub.bytes.sum())), int(r['size'])] for i, r in ex.head(8).iterrows()]
        tr = sub.groupby('prefix').bytes.sum().sort_values(ascending=False)
        res[f'{cls}_top5_trees_share_bytes'] = float(tr.head(5).sum() / max(1, tr.sum()))
    res['reps'] = a.reps; res['seed'] = a.seed; res['step1'] = chk; res['elapsed_s'] = round(time.time() - t0, 1)
    D[['key', 'tc', 'td', 'bytes', 'prefix', 'nread', 'tfirst_read', 'tlast_read', 'ext']].to_parquet(
        os.path.join(a.out, f'{a.fs}_deaths_le28d.parquet'))
    json.dump(res, open(os.path.join(a.out, f'{a.fs}_classes.json'), 'w'), indent=1, default=float)
    print(json.dumps({k: res[k] for k in ('fs', 'deaths_le_28d', 'TB_deleted_le_28d', 'reads', 'R1_share', 'R1_share_ci95')}, indent=1))


if __name__ == '__main__':
    main()
