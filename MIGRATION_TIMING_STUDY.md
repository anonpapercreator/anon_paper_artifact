# Migration timing study: code, data and results

This file maps the paper to the code, data and results in this repository. `README.md` gives a shorter overview by
section. File systems are labelled
A to L as in the paper (M to Q for file systems outside the study). All times in the released data and policy logs are
UTC.

## Released data (`data/`)

- `data/lifecycles/aug_sep/<L>.parquet`: one row per file created from August 28 to September 26, 2026 on file
  systems A to L (34.2 million lifecycles, with the rule for hard links of paper Section 3.1), with the creation time, the deletion or censoring time, the size, the
  directory tree (an index), and for A to I the first and last close after writing. `data/README.md` gives the
  columns.
- `data/reads/aug_sep/<L>.parquet`: the user read closes inside each lifecycle, file systems A and D to I.
- `data/lifecycles/oct_nov/<L>.parquet`: files created from October 21 to November 19, 2026 (after the change to
  4-hour runs), file systems A to I, without the rule for hard links, as in the registered evaluation (Table 6).
    `data/lifecycles/oct_nov_links/` holds the same month with the rule.
- `data/lifecycles/nov_dec/<L>.parquet` and `data/lifecycles/nov_dec_links/`: the second post-change month, files
  created from November 20 to December 19, 2026, file systems A to I, without and with the rule for hard links.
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

This writes the lifecycle files that the analysis scripts read (`experiments/e10_multi_fs/results_completed_links/`,
`cache/e17/`, `cache/e17_links/`, `cache/e20/`). Scripts that run on the released data, with the paper sections that use them:

| Script | Paper |
|---|---|
| `experiments/e10_multi_fs/pooled.py`, `pooled_extra.py` | Table 5, pooled results (Section 7.3) |
| `experiments/e12_trace_replay/replay_multi.py` | Replay of the logged runs (Section 6.1) |
| `experiments/e17_a3_blocks/analyse_w1.py`, `analyse_w3.py` | Tests of (A3), intervals over trees and days (Sections 3, 7.3, 8) |
| `experiments/e19_protection_delay/analyse.py`, `tape_vs_replay.py` | Copy times, bytes written per day (Sections 6.2, 8) |
| `experiments/e20_atime_replay/replay.py` | Age measured from the access time (Section 7.1) |
| `experiments/e20_atime_replay/replay_tw.py`, `pool7.py` | Protection after the last write (Sections 7.3, 8) |

Scripts that rebuild lifecycles from the raw audit extracts (`build*.py`, `e13`, `e15/predict.py`,
`e15/evaluate.py`, `e20/w3_write_rules.py`) document the method but need the private extracts (`RAW_EXTRACTS`). Their
outputs are included (`results*/`, `*.json`, `*.log`). The registered analysis plan of the change to 4-hour runs, with
its dated notes, is `experiments/e15_interval_change_eval/ANALYSIS_PLAN.md`.

The proof of the window-hazard lemma referred to in Section 5 is `docs/lemma_window_hazard.md`.

## Experiments

| Experiment | Content |
|---|---|

| e08 `completed_links/` | File system A, observation period (August 28 to September 26) with the 31-day lookback and the rule for hard links: Table 4 (`table4.py`), survival and hazard figures; `completed/` without the rule |
| e09 | Policy log, July 29 to September 29: run intervals and files submitted (`plog.py`, `pred.py`; the per-file-system versions are `e10_multi_fs/plog_window.py` and `pred_fs.py`); run durations and gaps between runs from the job polls of September 28 (`poll_runs.py`) (Sections 6.2, 7.3) |
| e10 `results_completed_links/` | Twelve file systems, observation period with the lookback and the rule for hard links (Table 5, `pooled_rows.py`; Figure 5, `tradeoff_ad.py`, output in `ninefs_links/tradeoff_ad_*.csv`); `results_completed/` without the rule; `results_w2_links/` the earlier month (July 29 to August 27) |
| e11 | Comparison of the closed forms with the DESCASSI simulator: plan with its amendment (`PLAN.md`), the cohort estimator (`run_cohort.py`, `analyze_cohort.py`) and results (`RESULTS.md`) (Section 6.3). e07 is an earlier comparison that e11 replaces |
| e12 | Replay of the logged policy runs on the recorded lifecycles (Section 6.1) |
| e13 | Reads before deletion (registered plan, `ANALYSIS_PLAN.md`) |
| e14 | Run intervals before and after the change to 4-hour runs |
| e15 | Registered evaluation of the change (plan, predictions, outcomes, phase analysis); `results_w4_eval*/`, the second registered month (Amendment 2), from the reduced audit records, which are not released |
| e16 | Recomputation of the observation period with the lookback |
| e17 | Unregistered tests of (A3), two-way bootstrap, delay tail |
| e18 | Unregistered checks of the read shares |
| e19 | Copy times and copy failures from the library-server logs (scripts that ran on the archive host in `on_dmf_host/`) |
| e20 | Replays with age from the access time and with protection after the last write (`*_links*` with the rule for hard links) |
| e21 | Checks of the inferred deletions on F and of failed copies in (A4); audit-record counts (`record_counts.py`); widths of the H3 intervals if the model were exact, from the registered bootstrap replicates (`h3_width.py`, Section 8); hourly projection with a longer copy delay (`copy_delay_range.py`, Section 7.3); comparison of the model with a timing benchmark, exploratory (`timing_vs_model.py`, Section 8) |
| e22 | The rule for hard links: comparison with the first-month results without it (`compare_e10.py`, `table5.py`) |
