"""End-to-end example on synthetic Storage Scale audit logs with a known survival curve.

The generator writes audit files in the layout and JSON format of Storage Scale file-audit logging
(<root>/YYYY/MM/DD/auditLogFile_*), a DMF-style policy log and a settings file, then runs every stage:
reduce -> lifecycles -> survival -> evaluate -> replay. Files arrive as a Poisson process. A fraction q of them is
deleted after an exponential lifetime with mean mu; the rest outlive the window. Sizes are independent of
lifetimes, so the survival curve by volume and by count is S(t) = 1 - q (1 - exp(-t/mu)). The output compares
the estimated curve, the closed forms and the replay with the values from the true curve.

The generator also writes the records that the tools must handle: closes from an archive-system node (dropped),
unlinks of a second link (not deletions), files replaced by a rename with no unlink (deletion inferred from inode
reuse), and repeated records (duplicates).
"""
import json, os
import numpy as np
import pandas as pd

from . import config, lifecycles, model, records, reduce_audit, replay, runs as runs_mod, survival


def _ts(t):
    return pd.Timestamp(t, unit="s", tz="UTC").strftime("%Y-%m-%d_%H:%M:%S.%f") + "+0000"


def generate(root, start="2026-01-01", days=10, rate_per_h=40.0, q=0.6, mu_h=2.0, p_h=6.0, p_rename=0.1, seed=1):
    rng = np.random.default_rng(seed)
    t0 = pd.Timestamp(start, tz="UTC").timestamp(); t1 = t0 + days * 86400
    n = rng.poisson(rate_per_h * days * 24)
    tc = np.sort(rng.uniform(t0, t1, n))
    size = np.exp(rng.normal(16, 2, n)).astype(np.int64) + 1
    dies = rng.random(n) < q
    life = np.where(dies, rng.exponential(mu_h * 3600, n), np.inf)
    kind = np.where(rng.random(n) < p_rename, "rename", "unlink")     # how a deleted file disappears
    recs = []
    inode = 1000; next_gen = {}
    free_inodes = []                                                   # inodes freed by a rename-over, for reuse
    for i in range(n):
        ready = [j for j, (fi, ft) in enumerate(free_inodes) if ft < tc[i]]
        if ready and rng.random() < 0.5:
            ino = free_inodes.pop(ready[0])[0]                          # same inode and generation: reuse
        else:
            inode += 1; ino = inode
        path = f"/gpfs/fsx/proj{rng.integers(1, 6)}/sub{rng.integers(1, 4)}/run{i}.dat"
        base = dict(fsName="fsx", inode=str(ino), inodeGeneration="1", path=path, nodeName="cn001")
        recs.append(dict(base, event="CREATE", eventTime=_ts(tc[i]), fileSize="0", linkCount="1"))
        tw = tc[i] + min(rng.uniform(1, 30), 0.5 * life[i])             # the write close precedes any deletion
        recs.append(dict(base, event="CLOSE", eventTime=_ts(tw), fileSize=str(size[i]), linkCount="1",
                         bytesWritten=str(size[i]), bytesRead="0"))
        if rng.random() < 0.05:                                         # a temporary name unlinked: link count 2
            recs.append(dict(base, event="UNLINK", eventTime=_ts(tw + 1), fileSize=str(size[i]), linkCount="2"))
        if rng.random() < 0.05:                                         # an archive-node write close (a recall)
            recs.append(dict(base, nodeName="dmf-mover01", event="CLOSE", eventTime=_ts(tw + 600), fileSize=str(size[i]),
                             linkCount="1", bytesWritten=str(size[i]), bytesRead="0"))
        td = tc[i] + life[i]
        if td < t1:
            if kind[i] == "unlink":
                recs.append(dict(base, event="UNLINK", eventTime=_ts(td), fileSize=str(size[i]), linkCount="1"))
            else:
                free_inodes.append((ino, td))                           # no record: deletion seen only at reuse
    for r in rng.choice(len(recs), len(recs) // 50, replace=False):    # duplicated records
        recs.append(dict(recs[r]))
    by_day = {}
    for r in recs:
        by_day.setdefault(r["eventTime"][:10], []).append(r)
    for day, rs in by_day.items():
        d = os.path.join(root, "audit", day[:4], day[5:7], day[8:10]); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "auditLogFile_fsx_" + day), "w") as fh:
            for r in rs:
                fh.write(json.dumps(r) + "\n")
    phase = rng.uniform(0, p_h * 3600)
    rt = np.arange(t0 - 2 * p_h * 3600 + phase, t1 + 2 * p_h * 3600, p_h * 3600)
    with open(os.path.join(root, "policy.log"), "w") as fh:
        for t in rt:
            s = pd.Timestamp(t, unit="s", tz="UTC").strftime("%Y-%m-%d %H:%M:%S")
            fh.write(f"{s},000 Policy FSX_migrate_policy submitted {rng.integers(0, 5000)} records\n")
    end = (pd.Timestamp(start) + pd.Timedelta(days=days)).strftime("%Y-%m-%d")
    with open(os.path.join(root, "settings.toml"), "w") as fh:
        fh.write(f'start = "{start}"\nend = "{end}"\nage_threshold = "30m"\narchive_node_pattern = "dmf"\n')
    truth = dict(q=q, mu_h=mu_h, p_h=p_h, files=int(n))
    return truth


def run(out, seed=1, **kw):
    """Generate the synthetic site in `out` and run every stage. Returns a summary dict (also out/summary.json)."""
    os.makedirs(out, exist_ok=True)
    truth = generate(out, seed=seed, **kw)
    S_cfg = config.Settings.from_toml(os.path.join(out, "settings.toml"))
    day0 = pd.Timestamp(S_cfg.start); day1 = pd.Timestamp(S_cfg.end)
    red = os.path.join(out, "reduced"); os.makedirs(red, exist_ok=True)
    key = os.path.join(out, "example.key")
    with open(key, "wb") as fh:
        fh.write(b"example-key-not-secret")
    reduce_audit.main(["--audit-dir", os.path.join(out, "audit"), "--fs", "fsx", "--start", day0.strftime("%Y-%m-%d"),
                       "--end", day1.strftime("%Y-%m-%d"), "--key-file", key, "--archive-node-pattern", S_cfg.archive_node_pattern,
                       "--out", os.path.join(red, "fsx.tsv.gz")])
    A, ndup, _, _ = records.load(red, S_cfg.t0, S_cfg.t1)
    L = lifecycles.build(A, S_cfg.t1)
    ages = survival.grid(S_cfg.horizon, S_cfg.grid_step)
    Sb, Sc = survival.from_lifecycles(L, ages)
    S_true = 1 - truth["q"] * (1 - np.exp(-ages / (truth["mu_h"] * 3600)))
    a = S_cfg.age_threshold; p = truth["p_h"] * 3600
    R = runs_mod.from_log(os.path.join(out, "policy.log"), S_cfg.policy_log_pattern, S_cfg.policy_log_utc_offset)["FSX"]
    win = R[(R >= S_cfg.t0) & (R < S_cfg.t1)]
    cut = replay.birth_cutoff(R, S_cfg.t1, a, margin=p)
    out_d = {"truth": truth, "lifecycles": int(len(L)), "status": L.status.value_counts().to_dict(),
             "duplicates_dropped": ndup,
             "max_abs_error_S_bytes": float(np.abs(Sb - S_true).max()), "max_abs_error_S_count": float(np.abs(Sc - S_true).max())}
    for name, S in (("true", S_true), ("estimated_bytes", Sb), ("estimated_count", Sc)):
        C6, V6 = model.costs(S, ages, a, p); C1, V1 = model.costs(S, ages, a, 3600.0)
        out_d[f"model_{name}"] = {"C_6h": C6, "V_6h_h": V6 / 3600, "V_1h_h": V1 / 3600, "reduction_1h": V6 / V1,
                                  "added_writes_pct": 100 * (C1 / C6 - 1)}
    out_d["bound_6h_h"] = model.bound(a, p) / 3600
    rp = replay.replay(L, R, a, cut)
    out_d["replay_logged_runs"] = {"C_bytes": rp["C_bytes"], "V_bytes_h": rp["V_bytes_s"] / 3600,
                                   "C_count": rp["C_count"], "V_count_h": rp["V_count_s"] / 3600, "files": rp["files"]}
    Cm, Vm = model.costs(Sb, ages, a, np.diff(win))
    out_d["model_logged_intervals_bytes"] = {"C": Cm, "V_h": Vm / 3600}
    Cm, Vm = model.costs(Sc, ages, a, np.diff(win))
    out_d["model_logged_intervals_count"] = {"C": Cm, "V_h": Vm / 3600}
    with open(os.path.join(out, "summary.json"), "w") as fh:
        json.dump(out_d, fh, indent=1, default=float)
    return out_d
