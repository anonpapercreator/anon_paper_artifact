"""Tests of the hsmlife package: one or more per stage, a comparison with the scripts that produced the paper's
results, and an end-to-end run on synthetic audit logs with a known survival curve."""
import gzip, importlib.util, json, os, subprocess, sys

import numpy as np
import pandas as pd
import pytest

from hsmlife import config, lifecycles, model, records, reduce_audit, replay, runs, survival

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = 86400.0


def _module(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- settings
def test_durations():
    assert config.duration("30m") == 1800 and config.duration("6h") == 21600 and config.duration("1.5d") == 129600
    assert config.duration(42) == 42.0
    with pytest.raises(ValueError):
        config.duration("6 hours")


def test_settings_checks(tmp_path):
    f = tmp_path / "s.toml"
    f.write_text('start = "2026-01-01"\nend = "2026-01-11"\nage_threshold = "45m"\n')
    s = config.Settings.from_toml(f)
    assert s.age_threshold == 2700 and s.t1 - s.t0 == 10 * DAY and s.horizon == 9 * DAY
    f.write_text('start = "2026-01-01"\nend = "2026-01-11"\nbogus = 1\n')
    with pytest.raises(ValueError, match="unknown"):
        config.Settings.from_toml(f)
    with pytest.raises(ValueError, match="named groups"):
        config.Settings(start="2026-01-01", end="2026-01-11", policy_log_pattern=r"(\d+)")


# ---------------------------------------------------------------- reducer
def _audit(tmp_path, recs):
    d = tmp_path / "audit" / "2026" / "01" / "02"; d.mkdir(parents=True)
    (d / "auditLogFile_x").write_text("".join(json.dumps(r) + "\n" for r in recs))
    return str(tmp_path / "audit")


RECS = [dict(event="CREATE", fsName="fsx", inode="7", inodeGeneration="1", path="/gpfs/fsx/p1/s1/a.dat",
             nodeName="cn1", fileSize="0", linkCount="1", eventTime="2026-01-02_10:00:00.000000+0000"),
        dict(event="CLOSE", fsName="fsx", inode="7", inodeGeneration="1", path="/gpfs/fsx/p1/s1/a.dat",
             nodeName="cn1", fileSize="100", linkCount="1", bytesWritten="100", bytesRead="0",
             eventTime="2026-01-02_10:00:05.000000+0000"),
        dict(event="CLOSE", fsName="fsx", inode="7", inodeGeneration="1", path="/gpfs/fsx/p1/s1/a.dat",
             nodeName="DMF-mover2", fileSize="100", linkCount="1", bytesWritten="0", bytesRead="100",
             eventTime="2026-01-02_11:00:00.000000+0000"),
        dict(event="CLOSE", fsName="fsx", inode="7", inodeGeneration="1", path="/gpfs/fsx/p1/s1/a.dat",
             nodeName="cn2", fileSize="100", linkCount="1", bytesWritten="0", bytesRead="100",
             eventTime="2026-01-02_11:30:00.000000+0000"),
        dict(event="OPEN", fsName="fsx", inode="7", nodeName="cn2", eventTime="2026-01-02_11:29:00.000000+0000"),
        dict(event="UNLINK", fsName="fsx", inode="7", inodeGeneration="1", path="/gpfs/fsx/p1/s1/a.dat",
             nodeName="cn1", fileSize="100", linkCount="1", eventTime="2026-01-02_12:00:00.000000+0000"),
        dict(event="CREATE", fsName="other", inode="8", path="/gpfs/other/x", nodeName="cn1",
             fileSize="0", linkCount="1", eventTime="2026-01-02_10:00:00.000000+0000")]


def _reduce(tmp_path, extra=(), prog=None):
    key = tmp_path / "k"; key.write_bytes(b"k")
    out = tmp_path / ("r%d.tsv" % len(list(tmp_path.glob("r*.tsv"))))
    args = ["--audit-dir", _audit(tmp_path, RECS) if not (tmp_path / "audit").exists() else str(tmp_path / "audit"),
            "--fs", "fsx", "--start", "2026-01-01", "--end", "2026-01-03", "--key-file", str(key), "--out", str(out), *extra]
    (prog or reduce_audit.main)(args)
    return pd.read_csv(out, sep="\t", header=None, names=records.COLS, dtype=str, keep_default_na=False)


def test_reducer_events_nodes_and_privacy(tmp_path):
    x = _reduce(tmp_path)
    assert list(x.ev) == ["CREATE", "WCLOSE", "UNLINK"]                # read closes only with --reads; other fs dropped
    y = _reduce(tmp_path, ["--reads"])
    assert list(y.ev) == ["CREATE", "WCLOSE", "RCLOSE", "RCLOSE", "UNLINK"]
    assert list(y.node) == ["U", "U", "D", "U", "U"]                   # 'dmf' matched case-insensitively
    z = _reduce(tmp_path, ["--reads", "--archive-node-pattern", "^cn2$"])
    assert list(z.node) == ["U", "U", "U", "D", "U"]
    raw = "".join(open(f).read() for f in map(str, tmp_path.glob("r*.tsv")))
    assert "a.dat" not in raw and "p1" not in raw and "cn1" not in raw  # no path, name or node is written
    assert len(set(x.key)) == 1 and len(x.key[0]) == 16


def test_reducer_matches_production_script(tmp_path):
    prod = _module("tools/production_extract/extract_audit.py", "extract_audit_prod")
    a = _reduce(tmp_path, ["--reads"]); b = _reduce(tmp_path, ["--reads"], prog=lambda args: _run_prod(prod, args))
    pd.testing.assert_frame_equal(a, b)


def _run_prod(prod, args):
    old = sys.argv; sys.argv = ["extract_audit.py", *args]
    try:
        prod.main()
    finally:
        sys.argv = old


# ---------------------------------------------------------------- lifecycles
def _arrays(rows):
    t, ev, key, size, nl, pre = zip(*rows)
    return {"t": np.array(t, float), "ev": np.array(ev, np.int8), "key": np.array(key, np.uint64),
            "size": np.array(size, float), "nlink": np.array(nl, np.float32), "prefix": np.array(pre, np.uint64)}


def test_lifecycle_rules():
    t1 = 1000.0
    A = _arrays([(10, 0, 1, 0, 1, 5), (12, 1, 1, 50, 1, 5), (40, 2, 1, 50, 1, 5),       # key 1: death at age 30
                 (10, 0, 2, 0, 1, 6), (11, 1, 2, 9, 2, 6), (12, 2, 2, 9, 2, 6),          # key 2: unlink of a 2nd link
                 (20, 0, 3, 0, 1, 7), (25, 1, 3, 70, 1, 7), (300, 0, 3, 0, 1, 7),        # key 3: reused at 300
                 (5, 1, 4, 80, 1, 8)])                                                     # key 4: no create: dropped
    L = lifecycles.build(A, t1).sort_values(["key", "tc"]).reset_index(drop=True)
    assert len(L) == 4
    assert list(L.status.astype(str)) == ["death", "censored", "reuse", "censored"]
    assert list(L.T_hi) == [30, 990, 280, 700]
    assert L.T_lo[2] == 5 and list(L.bytes) == [50, 9, 70, 0]


def _five_events():
    # one inode: create, write close at 100 bytes, a second name, unlink at link count 2, unlink at link count 1
    return _arrays([(10, 0, 1, 0, 1, 5), (12, 1, 1, 100, 1, 5), (20, 0, 1, 0, 2, 5), (30, 2, 1, 100, 2, 5),
                    (40, 2, 1, 100, 1, 5)])


def test_hard_link_rule_five_events():
    off = lifecycles.build(_five_events(), 1000.0)
    assert len(off) == 2 and off.bytes.sum() == 200 and list(off.status.astype(str)) == ["reuse", "death"]
    on = lifecycles.build(_five_events(), 1000.0, hard_links=True)
    assert len(on) == 1 and on.bytes.sum() == 100
    assert on.status.astype(str).iloc[0] == "death" and on.T_hi.iloc[0] == 30 and on.tc.iloc[0] == 10


@pytest.mark.parametrize("links", [False, True])
def test_hard_link_rule_matches_paper_code(links):
    P = _module("experiments/e10_multi_fs/pipeline.py", "pipeline_e10_links"); P.T1 = 1000.0; P.LINKS = links
    a = lifecycles.build(_five_events(), 1000.0, hard_links=links); b = P.lifecycles(_five_events())
    pd.testing.assert_frame_equal(a.reset_index(drop=True), b.reset_index(drop=True), check_categorical=False,
                                  check_dtype=False)


def test_lifecycles_match_paper_code(tmp_path):
    from hsmlife import example
    example.generate(str(tmp_path), days=4, rate_per_h=20, seed=3)
    key = tmp_path / "k"; key.write_bytes(b"k")
    reduce_audit.main(["--audit-dir", str(tmp_path / "audit"), "--fs", "fsx", "--start", "2026-01-01", "--end", "2026-01-05",
                       "--key-file", str(key), "--out", str(tmp_path / "r.tsv.gz")])
    s = config.Settings(start="2026-01-01", end="2026-01-05")
    A, _, _, _ = records.load(str(tmp_path / "r.tsv.gz"), s.t0, s.t1)
    P = _module("experiments/e10_multi_fs/pipeline.py", "pipeline_e10"); P.T1 = s.t1
    a = lifecycles.build({k: v.copy() for k, v in A.items()}, s.t1); b = P.lifecycles({k: v.copy() for k, v in A.items()})
    pd.testing.assert_frame_equal(a.reset_index(drop=True), b.reset_index(drop=True), check_categorical=False)


def test_records_drop_duplicates_and_archive_nodes(tmp_path):
    f = tmp_path / "r.tsv.gz"
    with gzip.open(f, "wt") as fh:
        fh.write("10\tCREATE\t00000000000000aa\t0\t1\t-\t00000000000000bb\tU\t0\t\t\n" * 2)
        fh.write("20\tWCLOSE\t00000000000000aa\t5\t1\t-\t00000000000000bb\tD\t0\t\t\n")
        fh.write("30\tRCLOSE\t00000000000000aa\t5\t1\t-\t00000000000000bb\tU\t0\t\t\n")
    A, ndup, nf, nrec = records.load(str(f), 0, 100)
    assert (nrec, ndup, len(A["t"])) == (4, 1, 1)


# ---------------------------------------------------------------- survival and model
def test_km_against_exponential_and_missing_sizes():
    rng = np.random.default_rng(0); T = rng.exponential(3600, 200_000)
    ages = survival.grid(5 * 3600, 60)
    S = survival.KM(T, np.ones_like(T), ages).S()
    assert np.abs(S - np.exp(-ages / 3600)).max() < 0.005
    w = np.ones_like(T); w[3] = np.nan
    with pytest.raises(ValueError, match="missing file size"):
        survival.KM(T, np.ones_like(T), ages).S(w)


def test_closed_forms_exponential():
    lam = 1 / 7200.0; ages = survival.grid(3 * DAY, 10); S = np.exp(-lam * ages)
    G = lambda t: (1 - np.exp(-lam * t)) / lam
    H = lambda t: t / lam - (1 - np.exp(-lam * t)) / lam ** 2
    for a, p in ((1800, 21600), (0, 3600), (3600, 600)):
        C, V = model.costs(S, ages, a, p)
        assert C == pytest.approx((G(a + p) - G(a)) / p, rel=1e-5)
        assert V == pytest.approx((H(a + p) - H(a)) / p, rel=1e-5)
        assert V <= model.bound(a, p)
    C0, V0 = model.costs(S, ages, 1800, 0)
    assert C0 == pytest.approx(np.exp(-lam * 1800), rel=1e-6) and V0 == pytest.approx(G(1800), rel=1e-5)
    assert model.window_hazard(S, ages, 1800, 3600) == pytest.approx(lam, rel=1e-4)   # constant hazard
    with pytest.raises(ValueError):
        model.costs(S, ages, 1800, 4 * DAY)


def test_model_matches_paper_code():
    P = _module("experiments/e10_multi_fs/pipeline.py", "pipeline_e10b")
    S = np.exp(-P.GRID / 20000.0) * 0.6 + 0.4
    for a, p in ((1800, 21600), (1800, 3600), (1800, 0)):
        c1, v1 = P.CV(S, a, p); c2, v2 = model.costs(S, P.GRID, a, p)
        assert c1 == pytest.approx(c2, rel=1e-12) and v1 == pytest.approx(v2 / 3600, rel=1e-12)


def test_runs_parser(tmp_path):
    f = tmp_path / "p.log"
    f.write_text("2026-01-01 10:00:00,1 Policy A_migrate_policy submitted 5 records\n"
                 "2026-01-01 10:00:00,1 Policy A_migrate_policy submitted 5 records\n"
                 "2026-01-01 16:00:00,1 Policy A_migrate_policy submitted no records\n"
                 "2026-01-01 12:00:00,1 Policy A_putm_policy submitted 9 records\n")
    R = runs.from_log(str(f), config.DEFAULT_POLICY_LOG_PATTERN, utc_offset=3600)
    t = pd.Timestamp("2026-01-01 10:00:00", tz="UTC").timestamp()
    assert list(R) == ["A"] and list(R["A"]) == [t - 3600, t + 6 * 3600 - 3600]


# ---------------------------------------------------------------- replay and end to end
def test_replay_agrees_with_model_under_uniform_phase(tmp_path):
    from hsmlife import example
    out = example.run(str(tmp_path), seed=5, days=8, rate_per_h=60, p_rename=0.0)
    assert out["max_abs_error_S_count"] < 0.02
    r, mc, mb = out["replay_logged_runs"], out["model_logged_intervals_count"], out["model_logged_intervals_bytes"]
    assert r["V_count_h"] == pytest.approx(mc["V_h"], rel=0.02) and r["C_count"] == pytest.approx(mc["C"], rel=0.02)
    # by volume a few large files dominate (log-normal sizes), so the agreement is looser
    assert r["V_bytes_h"] == pytest.approx(mb["V_h"], rel=0.10) and r["C_bytes"] == pytest.approx(mb["C"], rel=0.10)
    t = out["model_true"]
    assert out["model_estimated_count"]["reduction_1h"] == pytest.approx(t["reduction_1h"], rel=0.03)
    assert t["V_6h_h"] <= out["bound_6h_h"]


def test_cli_end_to_end(tmp_path):
    from hsmlife import example, cli
    example.generate(str(tmp_path), days=6, rate_per_h=30, seed=2)
    key = tmp_path / "k"; key.write_bytes(b"k")
    st = str(tmp_path / "settings.toml")
    assert cli.main(["reduce", "--audit-dir", str(tmp_path / "audit"), "--fs", "fsx", "--start", "2026-01-01",
                     "--end", "2026-01-07", "--key-file", str(key), "--out", str(tmp_path / "r.tsv.gz")]) == 0
    assert cli.main(["lifecycles", "--settings", st, "--records", str(tmp_path / "r.tsv.gz"), "--out", str(tmp_path / "L.parquet")]) == 0
    assert cli.main(["survival", "--settings", st, "--lifecycles", str(tmp_path / "L.parquet"), "--out", str(tmp_path / "S.csv")]) == 0
    assert cli.main(["evaluate", "--settings", st, "--lifecycles", str(tmp_path / "L.parquet"), "--p", "6h", "--p", "1h",
                     "--out", str(tmp_path / "E.csv")]) == 0
    assert cli.main(["replay", "--settings", st, "--lifecycles", str(tmp_path / "L.parquet"),
                     "--policy-log", str(tmp_path / "policy.log"), "--fs", "fsx", "--p", "1h"]) == 0
    E = pd.read_csv(tmp_path / "E.csv")
    assert (E.exposure_bytes_h <= E.bound_h + 1e-9).all() and E.exposure_bytes_h.iloc[0] > E.exposure_bytes_h.iloc[1]


# ---------------------------------------------------------------- the released data (skipped if absent)
REL = os.path.join(ROOT, "data", "lifecycles", "aug_sep", "A.parquet")


@pytest.mark.skipif(not os.path.exists(REL), reason="released data not present")
def test_released_A_reproduces_table4():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from lifecycle_release import load
    L = load(REL)
    ages = survival.grid(29 * DAY, 60)
    Sb, _ = survival.from_lifecycles(L, ages)
    C6, V6 = model.costs(Sb, ages, 1800, 21600); C1, V1 = model.costs(Sb, ages, 1800, 3600)
    assert round(C6, 3) == 0.966 and round(V6 / 3600, 2) == 3.42 and round(V1 / 3600, 2) == 0.99
    assert round(V6 / V1, 2) == 3.45 and round(100 * (C1 / C6 - 1), 1) == 2.2


# ---------------------------------------------------------------- released tables
def test_cli_reads_released_schema(tmp_path):
    """`hsmlife survival` and `evaluate` accept a released lifecycle table (data/README.md) as well as their own."""
    from hsmlife import cli
    rel = pd.DataFrame({"t_create_us": np.array([0, 10, 20], dtype=np.int64) * 1_000_000,
                        "life_hi_us": np.array([60, 7200, 3600], dtype=np.int64) * 1_000_000,
                        "status": np.array([0, 2, 1], dtype=np.int8),
                        "bytes": np.array([100, 200, 300], dtype=np.int64),
                        "tree": np.array([0, 1, 1], dtype=np.int32),
                        "first_write_us": pd.array([1_000_000, None, 5_000_000], dtype="Int64"),
                        "last_write_us": pd.array([2_000_000, None, 5_000_000], dtype="Int64"),
                        "n_read": pd.array([0, None, 1], dtype="Int32")})
    f = tmp_path / "L.parquet"; rel.to_parquet(f)
    L = cli._read_lifecycles(str(f))
    assert list(L.status.astype(str)) == ["death", "censored", "reuse"]
    assert np.allclose(L.T_hi, [60, 7200, 3600]) and np.allclose(L.T_lo, L.T_hi) and np.allclose(L.tc, [0, 10, 20])
    ref = _module("tools/lifecycle_release.py", "lifecycle_release").load(str(f))
    for c in ("tc", "T_hi", "T_lo", "bytes"):
        assert np.allclose(L[c].to_numpy(dtype=float), ref[c].to_numpy(dtype=float))
    assert list(L.status.astype(str)) == list(ref.status.astype(str))
