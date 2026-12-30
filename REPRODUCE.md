# Reproducing the main results

`./reproduce.sh` runs, from the released data alone, the analyses behind the main results of the paper. It needs
Python 3.10 or later with numpy, pandas, scipy and pyarrow (`pip install numpy pandas scipy pyarrow`) and about
8 GB of memory. The test suite (`python3 -m pytest`) passes under Python 3.10 and 3.13. On a machine with two cores it takes about an hour, most of it the bootstraps of Tables 4 and 6. The
outputs go to `reproduced/`. The script also writes the materialised lifecycle tables into `cache/` and
`experiments/e10_multi_fs/results_completed_links/` inside the repository, so run it in a copy if the tree must stay
unchanged. The committed outputs of the same scripts are in the `results*/` folders of each
experiment, so the two can be compared file by file. First-month outputs with the rule for hard links have `_links` in
their names; the registered test of the change (Table 6) uses the lifecycles without the rule (`data/lifecycles/oct_nov` and `data/lifecycles/nov_dec`).

| Step | Output | Values in the paper |
|---|---|---|
| Lifecycle tables written from `data/` | `experiments/e10_multi_fs/results_completed_links/`, `cache/` | 34.2 million lifecycles in the observation period, with the rule for hard links |
| Table 5, pooled over A to I (Section 7.3) | `reproduced/table5_pooled_A_to_I.txt` | hourly against 6-hour runs: exposure 3.39-fold lower by volume (3.43 by count), 2.75% more archive writes by volume. The 95% intervals of this row and of the pooled results in Section 7.3 resample directory trees and days of creation; they are in `experiments/e17_a3_blocks/results_links/w1.json` (`ci95.tree_day`). The other rows of Table 5 resample trees only |
| Figure 5, trade-off curves of A and D (Section 7.2) | `reproduced/tradeoff_ad_curves.csv`, `reproduced/tradeoff_ad_points.csv` | D at a 30-minute threshold: exposure 1.31 h with 6-hour runs, 0.98 h with 4-hour runs and 0.46 h with hourly runs, against bounds of 3.5, 2.5 and 1.0 h; identical to `experiments/e10_multi_fs/ninefs_links/` |
| Protection after the first or last close after writing, observation period (Section 7.3) | `reproduced/e20_tw_w1.json` (`summary`) | reduction by volume 3.39 (creation), 2.60 (first close), 1.95 (last close); by count 3.43, 3.37, 3.14 |
| Age from the access time (Section 7.1) | `reproduced/e20_w1.json` (`summary`) | exposure 0.67% higher with relatime and 2.0% higher with strict access time; reduction 3.34 becomes 3.32 |
| Copy times from the library-server logs (Sections 7.3, 8) | `reproduced/e19.json` | mean time by volume from selection to the first completed copy, over the selected versions with all three copies completed, 0.216 h before the change on A to I (`W1`, used in Section 7.3) and 0.189 h after it on A and D to I (`W3`) |
| Reductions to the first completed copy after the change, with the delay of versions that copied (earlier versions of Section 8; no longer in the paper; replaced by the next row) | `reproduced/pool7.json` (`change`) | creation 1.262, first close 1.239, last close 1.202; computed from the committed sums in `experiments/e20_atime_replay/results/w3_write_rules.json`. A projection: under each schedule, the mean delay times the fraction selected is added to the replayed exposure, also for selections whose copies all failed. With the mean over versions with at least one completed copy, the three values change by less than 0.001 |
| Time to the first completed copy of any version, and the change in exposure to that copy (abstract, Section 8) | `reproduced/failed_copies.json` | A and D to I: share of the selected data whose selected version had no completed copy 10.6% (`W1`) and 8.0% (`W3`); mean time from selection to the first completed copy of a later version 15.9 h and 7.2 h; of the other selected data 0.163 h and 0.189 h; over all selected data 1.81 h and 0.74 h, of which the data whose copies failed contributes 1.66 h and 0.57 h. With this time held at the value of one month and added to every selection in the replay of the first post-change month (files due at creation): reduction 1.174 (`W1` value) and 1.228 (`W3` value) |
| Bytes per day to the first tape copy (Section 6.2) | `reproduced/tape_w1.log`, `reproduced/tape_w3.log` | logged against predicted, A to I: 27.8 against 27.3 TB a day (observation period), 30.5 against 30.9 TB a day (first post-change month) |
| Registered test of the change to 4-hour runs, Table 6 (Section 8) | `reproduced/table6.txt`, `reproduced/e15/outcomes.json` | pooled over A and D to I: exposure reduction 1.289 by volume (1.222 to 1.341) and 1.175 by count; net increase in selected volume 0.66%; replay over model 1.047 for exposure and 1.002 for selected volume |
| Registered test of the change, second post-change month, Table 6 (Section 8) | `reproduced/table6_w4.txt`, `reproduced/e15_w4/outcomes.json` | pooled over A and D to I: exposure reduction 1.369 by volume (1.333 to 1.408) and 1.349 by count; net increase in selected volume 0.90%; replay over model 1.005 for exposure and 1.002 for selected volume |
| Widths of the H3 intervals if the model were exact (Section 8) | `reproduced/h3_width.csv` | by volume, H3 could pass in the first post-change month only on A (pooled re-centred interval 0.961 to 1.053); in the second, on A, D, I and pooled |
| Hourly projection with a longer copy delay (earlier versions of Section 7.3; no longer in the paper) | `reproduced/copy_delay_range.json` | with the time to the first copy 1.26 times longer under hourly runs: 2.1 TB (first-close rule) and 3.3 TB (last-close rule) without a completed copy |
| Comparison with the run-log benchmark, exploratory (Section 8): (a + p_pre/2) divided by the bound from the logged intervals, with no lifetimes or creation times | `reproduced/timing_vs_model.csv`, `.log` | file system D: benchmark 1.37 and 1.39, model 1.32 and 1.34, replay 1.22 and 1.34 (first and second post-change months) |
| Results by file system after the change (Figure 6) | `reproduced/change_by_fs.csv` | identical to `experiments/e21_review_checks/results/change_by_fs.csv` |
| Each file system left out of the pooled change results, exploratory (Section 8) | `reproduced/leave_one_out.csv`, `.json` | reduction by volume 1.26 to 1.32 (first post-change month) and 1.36 to 1.40 (second); D made up 86.7% of the net added archive volume in the first month, and without D the added volume was 0.097% (-0.13% to 0.38%); I made up 52.9% in the second month |
| All nine file systems pooled after the change, exploratory (Section 8) | `reproduced/nine_fs.csv`, `.json` | reduction by volume 1.317 (1.277 to 1.351) and 1.379 (1.336 to 1.420); added volume 1.10% (0.28% to 2.15%) and 2.44% (0.37% to 5.78%); B made up 76.3% of the net added volume in the second month |
| Follow-up and time origins of the copy-completion means (Section 8) | `reproduced/completion_followup.json` | queue from selection to the first request of a failed version 0.013 h and 0.011 h, which adds 0.0014 h and 0.0009 h to the means of 1.81 h and 0.74 h (Section 8); logs end 2.6 days after each period; 0.148% and 0.125% of the selected data with no completed copy of any version |
| Hourly and 2-hourly runs when each run takes 45 minutes (Section 7.3) | `reproduced/run_duration.json` | hourly 2.743-fold for 2.54% more archive writes; every 2 hours 2.027-fold; with 18-minute runs 3.080 and 2.166, the values of earlier versions |
| Files submitted in the first post-change month against the model, registered secondary measure computed on December 26 (Section 6.2) | `reproduced/w3_policy_count.json` | A and D to I: 10,382,186 submitted against 9,875,941 predicted; on single file systems 0.998 (F) to 1.289 (H) |
| Reads before deletion in the first post-change month, registered secondary measure computed on December 26 (Section 4.2) | committed `experiments/e21_review_checks/results/w3_reads/pooled_seven.json` (needs the raw extracts; `run_w3_reads.sh`) | within 30 minutes: 5.37% by count (0.76% to 15.8%), 5.11% by volume (1.47% to 12.0%); I 11.7%, E 13.0% by count |
| With `LINKS=1`: the same test with the rule for hard links (Section 8) | `reproduced/table6_links.txt` | exposure reduction 1.290 by volume (1.225 to 1.347) against 1.350 predicted; net increase in selected volume 0.53% against 0.59% |

Point estimates agree with the committed results to within rounding error (relative differences below 1e-11). For
Table 6 the bootstrap intervals also agree to within 1e-10, because the released tree indices keep the order of the
private tree hashes. For Table 5 they agree to within resampling noise, because the first-month resampling draws the
(file system, tree) pairs in a different order.

Not reproducible from the release: the reduction of the raw audit logs to lifecycles, the extraction from the
library-server logs, and the post-change replays with protection after a write close (`w3_write_rules.py`), because
the release holds write-close times for the observation period only. These steps need the facility's raw records. Their scripts are included, and their outputs are committed (`MIGRATION_TIMING_STUDY.md`).

Run `pip install -r requirements.txt pytest` and then `python3 -m pytest -q`. In our check, 228 simulator tests
and 18 `hsmlife` tests passed. The suite skipped four tests.

The Lean proofs of Section 5 are checked separately: see `lean/README.md` (`lake exe cache get`, then `lake build`).

### Table 6 cutoff check

From the repository root, run `python3 experiments/e21_review_checks/table6_cutoff_check.py`.
The check uses the stored e15 sums and replays only the additional files that the e12 rule admits.
It writes the results to the terminal and leaves the original outputs intact. With either rule the
pooled ratios round to 1.29 and 1.37, and net selected volume rises by 0.66% and 0.90%.
Note 6 in [the analysis plan](experiments/e15_interval_change_eval/ANALYSIS_PLAN.md) gives the bounds
for incomplete follow-up. This check covers point estimates only.

## Which results read committed files

- First post-change month in Table 6: the replay runs on the released lifecycles and run log; the predictions are read from `experiments/e15_interval_change_eval/predictions_amended.json` (and `results_amended_links/` with `LINKS=1`).
- Second post-change month in Table 6: the replay runs on the released lifecycles (`data/lifecycles/nov_dec`, and `nov_dec_links` with `LINKS=1`) and run log; the predictions are read from `experiments/e15_interval_change_eval/results_w4_pred/predictions.json` (and `results_w4_pred_links/`). Compare with the committed `results_w4_eval/outcomes.json` (and `results_w4_eval_links/`).
- H3 widths and the run-log benchmark read `outcomes.json` of both months and the two prediction files.
- Reductions to the first completed copy after the change combine committed replay sums (`experiments/e20_atime_replay/results/`) with copy delays from the library-server aggregates.
