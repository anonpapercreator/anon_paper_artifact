# e16: first month (28 Aug to 26 Sep 2026) recomputed with the 31-day lookback (22 Dec 2026)

## Reason

Storage Scale stores each audit file under the day on which it was opened, and an audit file can stay open
for weeks. The first-month extract read only the directories 2026-08-28 to 2026-09-26, so it missed records
timed in the month but written into audit files opened earlier. The July 29 to August 27 extracts
(`the private data repository: lifetime_study/multi_fs_w2/`) hold those audit files for 11 of the 12 file systems.
C (C) has no lookback: its July to August extract exists only as five parts that are not in the repository.

## Inputs

- First month: `lifetime_study/multi_fs/*_audit_20260828_20260926.tar` (12 tars, manifests checked).
- Lookback: `lifetime_study/multi_fs_w2/*_audit_20260729_20260827.tar` (11 file systems, manifests checked).
- Completed directories: `RAW_EXTRACTS/w1c/<fs>` = links to both sets of day files. The loaders keep only
  records timed in [2026-08-28, 2026-09-27) and drop exact duplicates (e10), as before.
- Reads: `RAW_EXTRACTS/w1_completed/<FS>` = first-month extracts with reads (`multi_fs_reads`) plus the
  lookback files, which hold no read closes.

## Runs (all in the cloud workspace)

| Step | Script | Output |
|---|---|---|
| e10, 12 file systems | `e10_multi_fs/run_completed.sh` | `e10_multi_fs/results_completed/*_results.json` |
| e10 pooled and tables | `e10_multi_fs/run_completed_pooled.sh` (pooled bootstraps rerun alone after an out-of-memory kill) | `results_completed/pooled_*.json`, `pred_fs.json`, `summary_table.json` |
| e08, file system A | `e08_production_lifetimes/completed/run_completed.sh` | `completed/*.json`, `*.csv`, `log_*.txt` |
| e12 replay, A to I | `e12_trace_replay/run_completed.sh` | `e12_replay_all_completed.json` |
| e13 reads, A and D to I | `e13_lifecycle_classes/run_completed.sh` | `e13_lifecycle_classes/results_completed/` |
| In-window record counts | cell in this session | `e10_multi_fs/results_completed/in_window_records.json` |
| W3 share of records in lookback directories, by event | cell in this session | `w3_lookback_share_by_event.json` |

The e08 copies are unchanged except `load.py` (keeps rows in the window at read time, to bound memory) and
`surv_csv.py` (writes `lifetime_survival_paper.csv` locally). `e08_production_lifetimes/w1only/` reruns
`load`, `life`, `boot`, `a2`, `ts_age` and `mtime_check2` on the first-month directories alone to confirm which
script produced each Section 3 number.

## Audit records read (Table 1, abstract)

Summed from the extraction logs (`<fs>_<day>_<dir>.log`, field "records read") in each tar: first-month
directories 5,574.8 M (A 294.3 M), lookback directories 3,077.6 M (A 554.3 M). The first-month extraction also
read some directories of August 21 to 27 that the lookback extraction read, so the distinct total is 8,639 M
(A 848.6 M; `e20_atime_replay/results/derived.json`).

## Checks

- C (C), whose input did not change, reproduces all 64 stored e10 values exactly.
- The e08 lifecycles of A (5,320,017) equal the e10 lifecycles; e13 step 1 passes on all seven file systems.
- The e10 scripts reproduce the old Table 5 pooled rows and e13 reproduces the old Table 3 exactly from the old
  result files, which confirms the source of each paper number.
- `w1only`: 79,190 unlinks with link count 2 after a create; mtime more than 30 min before creation for 39.1% of
  files (12.3% of volume); 32.5% of deleted files with mtime a day or more before creation. These are the old
  paper values.

## Effect on the paper (paper commit after 4f41689; full list in `paper_text_changes.csv`)

- Records in the period: 126.2 M, of which 0.6% lie in lookback directories (I: 9.9%). Lifecycles 34.83 M
  (was 34.53 M), 1,035.6 TB (was 1,007.9 TB). Largest changes: I (+12.8% lifecycles, 25.0 to 31.6 TB),
  G (36.6 to 41.7 TB), E, H.
- Headline results move by at most a few units in the last reported digit: pooled exposure reduction 3.38-fold
  (unchanged), added writes 3.0% (unchanged), unprotected volume 4.1 TB (was 4.0 TB) to 1.2 TB; A 3.45-fold
  (was 3.44); deleted within a day 25% of data (was 26%).
- Policy log (Section 6.2): with the completed lifecycles the all-files prediction rises, and the logged count is
  0.3% to 2.9% below it on A, B, C and I (before: only C). It still exceeds the non-empty prediction on all ten
  file systems. Total logged 29.1 M against 29.0 M predicted (before 28.7 M).
- Price ratio (Section 7.2): the jump in the best threshold is now from 61 to 10 minutes between theta 0.18 and
  0.19 per day (was 41 to 7 minutes between 0.19 and 0.20).
- Reads: the lookback adds no read closes. In W3, 0.6% of read closes (0.0% to 3.1% per file system) lay in
  lookback directories; the paper states this. Table 3 changes by at most 2.5 points in a per-file-system cell (H by volume); the pooled share read of data deleted at 1 to 28 days falls from 59.9% to 56.0%.

## Independent check (22 Dec 2026)

A separate agent without this session's context recomputed more than 60 paper numbers from the result files,
including all pooled rows and every per-file-system row of Table 5, Table 3 and Table 4. One mismatch: the
added archive writes of 15-minute runs on A were 2.6% (old value); the completed value is 2.5% (fixed). It also
noted that "does not exceed 4.0%" was false for I (4.007%); the text now says "below 4.1%".

## Corrections of earlier text found during the recomputation

- "At equal exposure, the curves for p = 15 min, 1 h and 6 h lie within 1.5 percentage points of p = 0": over
  the whole frontier the volume curves differ by up to 1.77 points (old) and 1.71 (new). For exposures up to a
  day the maximum is 1.24 (count) and 0.70 (volume). The text now says "of up to a day ... within 1.3 points".
- Section 6.1 said the model predicts a 3.51-fold reduction; the old value was 3.505 (3.50). The new value is 3.508
  (3.51), so the text stands.

## Not recomputed

- The simulator comparison (Section 6.3) uses the old survival curve of A for both the model and the simulator.
- The second month (July 29 to August 27) has the same gap; the paper now states that its earlier audit files were
  not read.
