"""Command line: hsmlife {reduce, lifecycles, survival, evaluate, replay, example}.

  hsmlife reduce --audit-dir DIR --fs NAME --start D --end D --key-file K --out records.tsv.gz [--archive-node-pattern RE]
  hsmlife lifecycles --settings settings.toml --records DIR_OR_FILE --out lifecycles.parquet
  hsmlife survival --settings settings.toml --lifecycles lifecycles.parquet --out survival.csv
  hsmlife evaluate --settings settings.toml --lifecycles lifecycles.parquet --p 6h --p 1h [--a 30m]
  hsmlife replay --settings settings.toml --lifecycles lifecycles.parquet --policy-log LOG --fs NAME [--p 1h]
  hsmlife example [--out DIR]   (default ./hsmlife_example)
"""
import argparse, json, sys
import numpy as np
import pandas as pd

from . import config, lifecycles, model, records, reduce_audit, replay, runs as runs_mod, survival


def _settings(a):
    return config.Settings.from_toml(a.settings)


def _read_lifecycles(path):
    """Read a lifecycle table written by `hsmlife lifecycles`, or a released table (data/README.md)."""
    L = pd.read_parquet(path)
    if "life_hi_us" in L.columns:  # released schema: integer microseconds and status codes 0, 1, 2
        tc = L.t_create_us.to_numpy() / 1e6
        R = pd.DataFrame({"tc": tc, "T_hi": L.life_hi_us.to_numpy() / 1e6})
        R["T_lo"] = L.life_lo_us.to_numpy() / 1e6 if "life_lo_us" in L.columns else R.T_hi
        R["status"] = pd.Categorical.from_codes(L.status.to_numpy().astype(int), categories=["death", "reuse", "censored"])
        R["bytes"] = L.bytes.to_numpy().astype(float)
        R["prefix"] = L.tree.to_numpy()
        return R
    L["status"] = pd.Categorical(L.status.astype(str), categories=["death", "reuse", "censored"])
    return L


def cmd_lifecycles(a):
    S = _settings(a)
    A, ndup, nfiles, nrec = records.load(a.records, S.t0, S.t1)
    L = lifecycles.build(A, S.t1, hard_links=S.hard_links or a.hard_links)
    L.to_parquet(a.out, index=False)
    print(json.dumps({"files_read": nfiles, "records_read": nrec, "duplicates_dropped": ndup, "lifecycles": len(L),
                      "status": L.status.value_counts().to_dict(), "TB_written": float(L.bytes.sum() / 1e12)}))


def cmd_survival(a):
    S = _settings(a); L = _read_lifecycles(a.lifecycles)
    ages = survival.grid(S.horizon, S.grid_step)
    Sb, Sc = survival.from_lifecycles(L, ages)
    D = pd.DataFrame({"age_s": ages, "S_count": Sc})
    if Sb is None:
        print("file sizes are missing: writing the survival curve by count only")
    else:
        D.insert(1, "S_bytes", Sb)
    D.to_csv(a.out, index=False)
    print(f"wrote {a.out}: {len(ages)} ages up to {S.horizon / 86400:.0f} days")


def cmd_evaluate(a):
    S = _settings(a); L = _read_lifecycles(a.lifecycles)
    ages = survival.grid(S.horizon, S.grid_step)
    Sb, Sc = survival.from_lifecycles(L, ages)
    age = config.duration(a.a) if a.a else S.age_threshold
    rows = []
    for p in a.p:
        ps = config.duration(p)
        if ps < 10 * S.grid_step:
            print(f"warning: run interval {p} is less than ten steps of the survival grid ({S.grid_step:g} s); "
                  "set grid_step smaller in the settings for an accurate result", file=sys.stderr)
        Cb, Vb = model.costs(Sb, ages, age, ps) if Sb is not None else (np.nan, np.nan)
        Cc, Vc = model.costs(Sc, ages, age, ps)
        rows.append({"a_h": age / 3600, "p_h": ps / 3600, "copied_bytes": Cb, "exposure_bytes_h": Vb / 3600,
                     "copied_count": Cc, "exposure_count_h": Vc / 3600, "bound_h": model.bound(age, ps) / 3600})
    T = pd.DataFrame(rows)
    print(T.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    if a.out:
        T.to_csv(a.out, index=False)


def cmd_replay(a):
    S = _settings(a); L = _read_lifecycles(a.lifecycles)
    R = runs_mod.from_log(a.policy_log, S.policy_log_pattern, S.policy_log_utc_offset)
    if a.fs.upper() not in R:
        sys.exit(f"no runs for {a.fs} in the policy log; found {sorted(R)}")
    R = R[a.fs.upper()]
    win = R[(R >= S.t0) & (R < S.t1)]
    if len(win) < 2:
        sys.exit("fewer than two runs inside the window")
    margin = max(6 * 3600.0, max((config.duration(p) for p in a.p), default=0.0), np.diff(win).max())
    cut = replay.birth_cutoff(R, S.t1, S.age_threshold, margin)
    out = {"logged": replay.replay(L, R, S.age_threshold, cut)}
    ages = survival.grid(S.horizon, S.grid_step)
    Sb, Sc = survival.from_lifecycles(L, ages)
    Cb, Vb = model.costs(Sb, ages, S.age_threshold, np.diff(win)) if Sb is not None else (np.nan, np.nan)
    Cc, Vc = model.costs(Sc, ages, S.age_threshold, np.diff(win))
    out["model_logged_intervals"] = {"C_bytes": Cb, "V_bytes_s": Vb, "C_count": Cc, "V_count_s": Vc}
    out["bound_s"] = model.bound(S.age_threshold, np.diff(win))
    for p in a.p:
        out[f"every_{p}"] = replay.replay_periodic(L, S.t0, S.t1, S.age_threshold, config.duration(p), cut)
    print(json.dumps(out, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="hsmlife", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("reduce", help="reduce Storage Scale audit logs (options: hsmlife reduce --help)", add_help=False)
    p = sub.add_parser("lifecycles"); p.add_argument("--settings", required=True); p.add_argument("--records", required=True); p.add_argument("--out", required=True)
    p.add_argument("--hard-links", action="store_true", help="merge a hard link into the file it names (paper, Section 3.1)")
    p = sub.add_parser("survival"); p.add_argument("--settings", required=True); p.add_argument("--lifecycles", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("evaluate"); p.add_argument("--settings", required=True); p.add_argument("--lifecycles", required=True)
    p.add_argument("--p", action="append", required=True, help="run interval, e.g. 6h (repeatable)"); p.add_argument("--a"); p.add_argument("--out")
    p = sub.add_parser("replay"); p.add_argument("--settings", required=True); p.add_argument("--lifecycles", required=True)
    p.add_argument("--policy-log", action="append", required=True); p.add_argument("--fs", required=True)
    p.add_argument("--p", action="append", default=[], help="also replay runs every p, averaged over phases (repeatable)")
    p = sub.add_parser("example"); p.add_argument("--out", default="hsmlife_example"); p.add_argument("--seed", type=int, default=1)
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["reduce"]:
        rest = argv[1:]
        rest = rest[1:] if rest[:1] == ["--"] else rest
        return reduce_audit.main(rest) or 0
    a = ap.parse_args(argv)
    if a.cmd == "example":
        from . import example
        print(json.dumps(example.run(a.out, seed=a.seed), indent=1, default=float))
        return 0
    {"lifecycles": cmd_lifecycles, "survival": cmd_survival, "evaluate": cmd_evaluate, "replay": cmd_replay}[a.cmd](a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
