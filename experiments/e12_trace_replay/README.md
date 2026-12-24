# E12: trace replay of the migration policy on file systems A to I (December 2, 2026)

Compares the model with the event-level
records, checks creation times relative to policy runs (assumption A3), and provides a check that,
unlike the simulator, does not share the model's assumptions (A1) and (A3).

## Method

For each file created in the window, the copy time is the first policy run at or after the file
reaches the age threshold (a = 30 min). The file is copied if it still exists at that run. It is
unprotected from creation until the earlier of deletion and copy. Births after
min(T1 - a - 6 h, last run in the window - a) are excluded, so every copy time lies inside the audit
window and every included file's outcome is observed. No survival estimate or censoring correction
is used. The replay does not use A1 (constant rate) or A3 (uniform, independent phase). The
assumptions left are A2, A4, A5 and A6.

Schedules for each file system:
- ACT: the actual run times of that file system in the anonymised UTC policy log.
- SYN6: equally spaced runs every 6 h, 72 phase offsets 5 min apart.
- SYN1: equally spaced runs every 1 h, 60 phase offsets 1 min apart.

Model: the Kaplan-Meier curve of each file system (e08/e10 estimator, all window-born
lifecycles). ACT is compared with the i.i.d.-interval form of Section III-C, using that file
system's measured intervals. The pooled model is the per-file-system model weighted by replayed
bytes (or files).

Phase check: U = (copy - due) / (the run interval that contains the due time). A3 gives E[U] = 1/2
and a mean wait of E[P^2]/(2E[P]).

Bootstrap: one multinomial resample of all (file system, directory tree) clusters per replicate,
as in e10/pooled.py. Replay and model are paired. 400 replicates, seed 12.

## Files

- `replay.py`: file system A only (first run, `e12_replay.json`). Its birth cutoff is 10.5 h before
  the window end, against 6.5 h in `replay_multi.py`. The two runs agree within 0.2%.
- `replay_multi.py`: file systems A to I and the pooled result (`e12_replay_all.json`, about 24 min).
- `rebuild_lifecycles.sh`: rebuilds the lifecycles of B to I from the checksummed audit tars with
  `e10_multi_fs/pipeline.py --reps 0`. For A, use `e08_production_lifetimes` (load.py, life.py, boot.py).
- `pooled_periods.py`: model results for 6, 2 and 1 h runs, pooled by bytes (`pooled_periods.json`).
- `check_bruteforce.py`: an independent scalar implementation on a random sample of 200,000 files of A
  (`check_bruteforce_output.txt`).

Run:
```
python3 -I replay_multi.py policy_log.txt e12_replay_all.json A=lifecycles_p.parquet B=B_lifecycles.parquet \
  C=C_lifecycles.parquet D=D_lifecycles.parquet E=E_lifecycles.parquet F=F_lifecycles.parquet \
  G=G_lifecycles.parquet H=H_lifecycles.parquet I=I_lifecycles.parquet
```
Labels: A A, B B, C C, D D, E E, F F, G G, H H, I I.

## Validation

- The rebuilt lifecycles of B to I reproduce the committed `e10_multi_fs/results` exactly in the
  lifecycle counts, the bytes written, the directory trees and every point metric. The only
  differences are Veff and Ceff, because `--peff` was left at its default.
- A reproduces the 5,245,883 e08 lifecycles.
- The scalar loop and the vectorised code agree to 1e-13 on the same sample.
- For each file system, the run count, the mean and maximum intervals and E[P^2]/(2E[P]) match
  Section V-G and `plog_window.json`.
- The phase-averaged replays (SYN6, SYN1) reproduce the closed forms to within 0.25% on every file
  system, and to within 0.03% for the pooled result. This check confirms the code and the closed
  forms on the production arrival process. It is not an independent test of A3.
- `pooled_periods.py` reproduces the paper's pooled 6 h and 1 h results (2.94 to 0.87 h, 3.38-fold,
  +3.0%).

## Results (pooled over A to I, 31.97 M files, 969.7 TB)

Actual schedule, ratio of replay to model, with 95% intervals:
- Copied fraction by volume: 0.998 (0.993 to 1.001).
- Exposure by volume: 1.012 (0.993 to 1.032).
- Copied fraction by count: 0.997 (0.988 to 1.002).
- Exposure by count: 0.994 (0.947 to 1.044).

On single file systems, by volume, the ratio for the copied fraction lies between 0.987 and 1.008.
The ratio for exposure lies between 0.992 and 1.109.

Hourly runs against the actual schedule: replay 3.55-fold (3.45 to 3.65) less exposure for 3.4%
(1.8 to 5.3) more archive writes. The model gives 3.51-fold.

Phase: mean U is 0.509 (0.499 to 0.520) by volume and 0.498 (0.474 to 0.523) by count. The mean wait
is 3.19 h by volume, against 3.14 h under A3. On single file systems, mean U by volume lies between
0.499 and 0.569. By count, it lies between 0.433 (E) and 0.604 (H).

Model, pooled: 2 h runs give 2.28-fold less exposure for 2.3% more archive writes, and the mean
unprotected volume falls from 3.96 TB to 1.74 TB.

## Extra results (`review_extra.py`, `review_extra.json`)

- Parallel engine. Runs are scheduled from their end, so an 18-minute run (the longest single
  run recorded) makes the hourly interval 78 minutes. Pooled over A to I and compared with p = 6 h,
  this gives 2.95-fold less exposure for 2.8% more archive writes by volume. With 15-minute runs,
  the result is 3.01-fold for 2.9% more writes. The 6 h baseline excludes run time, so these ratios
  are conservative.
- Weighting. On all 12 file systems, hourly runs reduce exposure 2.83 to 3.50-fold by volume
  and 3.20 to 3.50-fold by count (e10 results). On E (E), 42.6% of new files survive a day,
  against 97.0% of the volume.

### Statistics behind the parallel-engine figures (added December 3, 2026)

- 18 min is the MAXIMUM single-run duration in the 8.6-hour job recording of Section V-G (range 1 to
  18 min, most 8 to 17 min, sampled about once a minute). The calculation applies this maximum to
  every run, so its reductions are lower bounds for runs of the recorded lengths.
- 59 min is the MEDIAN pass duration (first to last submission, 218 passes). The 90th percentile is 125 min.
- Exposures are MEAN times unprotected (V/rho), weighted by volume and pooled by bytes written.
- Like-for-like comparison (the same run time added to the 6 h baseline), pooled over A to I, by volume:
  - 1 h + 18 min against 6 h + 18 min: 3.07-fold (3.06 h to 1.00 h), +2.9% archive writes.
  - 1 h + 15 min against 6 h + 15 min: 3.12-fold, +3.0%.
  - 2 h + 18 min against 6 h + 18 min: 2.16-fold, +2.2%.
- The earlier figure of 2.95-fold compared 1 h + 18 min with 6 h and no run time. That baseline is inconsistent, and the figure is superseded.
