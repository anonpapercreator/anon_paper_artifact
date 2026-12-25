# Reproducing the main results

`./reproduce.sh` runs, from the released data alone, the analyses behind the main results of the paper. It needs
Python 3.10 or later with numpy, pandas, scipy and pyarrow (`pip install numpy pandas scipy pyarrow`) and about
8 GB of memory. On a machine with two cores it takes about 40 minutes, most of it the bootstraps of Tables 5 and 6. The
outputs go to `reproduced/`. The committed outputs of the same scripts are in the `results*/` folders of each
experiment, so the two can be compared file by file. First-month outputs with the rule for hard links have `_links` in
their names; the registered test of the change (Table 6) uses the lifecycles without the rule (`data/lifecycles/oct_nov`).

| Step | Output | Values in the paper |
|---|---|---|
| Lifecycle tables written from `data/` | `experiments/e10_multi_fs/results_completed_links/`, `cache/` | 34.2 million lifecycles in the first month, with the rule for hard links |
| Table 5, pooled over A to I (Section 7.3) | `reproduced/table5_pooled_A_to_I.txt` | hourly against 6-hour runs: exposure 3.39-fold lower by volume (3.43 by count), 2.75% more archive writes by volume |
| Protection after the first or last close after writing, first month (Section 7.3) | `reproduced/e20_tw_w1.json` (`summary`) | reduction by volume 3.39 (creation), 2.60 (first close), 1.95 (last close); by count 3.43, 3.37, 3.14 |
| Age from the access time (Section 7.2) | `reproduced/e20_w1.json` (`summary`) | exposure 0.67% higher with relatime and 2.0% higher with strict access time; reduction 3.34 becomes 3.32 |
| Copy times from the library-server logs (Section 7.5) | `reproduced/e19.json` | mean time from selection to the first completed copy 0.216 h before the change on A to I (`W1`) and 0.189 h after it on A and D to I (`W3`). The paper compares the two months on the same file systems, A and D to I: 0.16 h and 0.19 h (`experiments/e20_atime_replay/results/pool7.json`) |
| Reductions to the first completed copy after the change (Section 7.5) | `reproduced/pool7.json` (`change`) | creation 1.262, first close 1.239, last close 1.202; computed from the committed sums in `experiments/e20_atime_replay/results/w3_write_rules.json` |
| Bytes per day to the first tape copy (Section 6.2) | `reproduced/tape_w1.log`, `reproduced/tape_w3.log` | logged against predicted, A to I: 27.8 against 27.3 TB a day (first month), 30.5 against 30.9 TB a day (month after the change) |
| Registered test of the change to 4-hour runs, Table 6 (Section 7.5) | `reproduced/table6.txt`, `reproduced/e15/outcomes.json` | pooled over A and D to I: exposure reduction 1.289 by volume (1.222 to 1.341) and 1.175 by count; added writes 0.66%; replay over model 1.047 for exposure and 1.002 for writes |
| With `LINKS=1`: the same test with the rule for hard links (Section 7.5) | `reproduced/table6_links.txt` | exposure reduction 1.290 by volume (1.225 to 1.347) against 1.350 predicted; added writes 0.53% against 0.59% |

Point estimates agree with the committed results to within rounding error (relative differences below 1e-11). For
Table 6 the bootstrap intervals also agree to within 1e-10, because the released tree indices keep the order of the
private tree hashes. For Table 5 they agree to within resampling noise, because the first-month resampling draws the
(file system, tree) pairs in a different order.

Not reproducible from the release: the reduction of the raw audit logs to lifecycles, the extraction from the
library-server logs, and the post-change replays with protection after a write close (`w3_write_rules.py`), because
the release holds write-close times for the first month only. These steps need the facility's raw records. Their scripts are included, and their outputs are committed (`MIGRATION_TIMING_STUDY.md`).

The tests: `pip install -r requirements.txt pytest`, then `python3 -m pytest -q` (242 tests pass and 4 are skipped, in
about a minute: 228 of the simulator and 14 of the `hsmlife` tools).

The Lean proofs of Section 5 are checked separately: see `lean/README.md` (`lake exe cache get`, then `lake build`).
