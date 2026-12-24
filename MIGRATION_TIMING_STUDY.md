# Migration timing study: code, data and results

This file describes the additions for the paper on file lifetimes and migration timing on HSM file systems. The
earlier lifetime-study material (`LIFETIME_STUDY.md`, experiments e07 to e11) is unchanged. File systems are labelled
A to L as in the paper (M to Q for file systems outside the study). All times in the released data and policy logs are
UTC.

## Released data (`data/`)

- `data/lifecycles/aug_sep/<L>.parquet`: one row per file created from August 28 to September 26, 2026 on file
  systems A to L (34.8 million lifecycles), with the creation time, the deletion or censoring time, the size, the
  directory tree (an index), and for A to I the first and last close after writing. `data/README.md` gives the
  columns.
- `data/reads/aug_sep/<L>.parquet`: the user read closes inside each lifecycle, file systems A and D to I.
- `data/lifecycles/oct_nov/<L>.parquet`: files created from October 21 to November 19, 2026 (after the change to
  4-hour runs), file systems A to I.
- `data/policy_log/`: the policy-run submissions of all file systems, July 29 to September 29 and September 30 to
  December 21, 2026, and the run polls of September 28 (`SHA256SUMS`).

Paths, user and group identities, node names and inode numbers are not in the data. Directory trees are indices of
keyed hashes and cannot be linked across files. The raw audit extracts and the library-server logs stay at the
facility. The library-server results are released as aggregates without file identifiers
(`experiments/e19_protection_delay/results/`).

## Running the analyses

From the repository root:

    pip install numpy pandas scipy pyarrow
    python3 tools/lifecycle_release.py materialise

`./reproduce.sh` runs these two steps and the main analyses below, and writes their outputs to `reproduced/`
(`REPRODUCE.md` gives the values that the paper reports and the run time).

This writes the lifecycle files that the analysis scripts read (`experiments/e10_multi_fs/results_completed/`,
`cache/e17/`, `cache/e20/`). Scripts that run on the released data, with the paper sections that use them:

| Script | Paper |
|---|---|
| `experiments/e10_multi_fs/pooled.py`, `pooled_extra.py` | Table 5, pooled results (Section 7.3) |
| `experiments/e10_multi_fs/ninefs_sweeps.py` | Figure 4 and the exposure of each file system against the bound (Section 7.2) |
| `experiments/e12_trace_replay/replay_multi.py` | Replay of the logged runs (Section 6.1) |
| `experiments/e17_a3_blocks/analyse_w1.py`, `analyse_w3.py` | Tests of (A3), intervals over trees and days (Sections 3, 7.3, 7.5) |
| `experiments/e19_protection_delay/analyse.py`, `tape_vs_replay.py`, `tape_vs_replay_w3.py` | Copy times; bytes written per day before and after the change (Sections 6.2, 7.5) |
| `experiments/e20_atime_replay/replay.py` | Age measured from the access time (Section 7.2) |
| `experiments/e20_atime_replay/replay_tw.py`, `pool7.py` | Protection after the last write (Sections 7.3, 7.5) |
| `experiments/e15_interval_change_eval/run_evaluate_release.sh` (`evaluate.py --release`) | Registered test of the change, Table 6 (Section 7.5) |
| `experiments/e15_interval_change_eval/phase_pooled.py` | Interval of the change over run phase and trees, not registered (Section 7.5) |

Scripts that rebuild lifecycles from the raw audit extracts (`build*.py`, `e13`, `e15/predict.py`,
`e15/evaluate.py` without `--release`, `e20/w3_write_rules.py`) document the method but need the private extracts
(`RAW_EXTRACTS`). Their
outputs are included (`results*/`, `*.json`, `*.log`). The registered analysis plan of the change to 4-hour runs, with
its dated notes, is `experiments/e15_interval_change_eval/ANALYSIS_PLAN.md`.

The folder `hsmlife/` holds the same tools as an installable package with a command line, settings and tests, for
use at another site (`hsmlife/README.md`).

The proof of the window-hazard lemma referred to in Section 5 is `docs/lemma_window_hazard.md`.
The folder `lean/` holds Lean 4 proofs, checked with Mathlib, of the analytic steps of the results in Section 5;
`lean/README.md` lists the Lean theorem for each result and the modelling steps that the proofs do not cover.

## Experiments added

| Experiment | Content |
|---|---|
| e08 `completed/` | File system A, first month with the 31-day lookback: Table 4, survival and hazard figures |
| e10 `results_completed/` | Twelve file systems, first month with the lookback (Table 5) |
| e12 | Replay of the logged policy runs on the recorded lifecycles |
| e13 | Reads before deletion (registered plan, `ANALYSIS_PLAN.md`) |
| e14 | Run intervals before and after the change to 4-hour runs |
| e15 | Registered evaluation of the change (plan, predictions, outcomes, phase analysis) |
| e16 | Recomputation of the first month with the lookback |
| e17 | Unregistered tests of (A3), two-way bootstrap, delay tail |
| e18 | Unregistered checks of the read shares |
| e19 | Copy times and copy failures from the library-server logs (scripts that ran on the archive host in `on_dmf_host/`) |
| e20 | Replays with age from the access time and with protection after the last write |
