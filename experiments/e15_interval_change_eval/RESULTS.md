# e15 results: the change from 6-hour to 4-hour runs (evaluated 22 Dec 2026)

Inputs: the W3 extracts (directories 2026-09-20 to 2026-11-19, records timed 2026-10-21 to 2026-11-20 UTC; data
repository commit 0b74d17), the two policy logs, and the registered predictions in `predictions_amended.json`
(primary, sha256 bb289c18...) and `predictions.json` (original, sha256 425a8c24...). These checksums are of the
files as registered in the authors' repository. Relabelling the file systems for this anonymous release changed the
files, whose released versions have sha256 eb8a7fd8... (`predictions_amended.json`) and 426a9ba3... (`predictions.json`).
Code: `evaluate.py` and `run_evaluate.sh` (registered analysis), `phase_sensitivity.py` and `run_phase.sh`
(exploratory, see below). Outputs: `results_eval/` and `results_phase/`.

## Check of the replay code

On I, the counterfactual replay (O2, equally spaced runs at 6.26 h, 72 phases) gives V = 3.426 h by volume and
2.813 h by count. The model with the same W3 curves at a constant 6.26 h gives 3.419 h and 2.814 h.
`phase_sensitivity.py` asserts that offset 0 reproduces O1 exactly on every file system.

## Registered outcomes (ANALYSIS_PLAN.md Section 7)

Pooled over the seven primary file systems (A, D to I), by volume (primary criterion):

| | Realised (95% interval) | Predicted, amended (95% interval) | Criterion | Met |
|---|---|---|---|---|
| R, exposure reduction | 1.289 (1.222, 1.341) | 1.350 (1.339, 1.358) | H1: relative error within 10% (here -4.5%) | yes |
| dC, added archive writes | 0.66% (0.02, 1.79) | 0.63% (0.32, 1.11) | H2a: inside the predicted interval or within 1 point | yes |
| dC | 0.66% | | H2b: below 3% | yes |
| V_act / V_model(W3) | 1.047 (1.009, 1.100) | | H3: both intervals inside [0.95, 1.05] | no |
| C_act / C_model(W3) | 1.002 (0.998, 1.006) | | H3 | (yes) |

By count (secondary): R 1.175 (0.991, 1.387) against 1.353, relative error -13.1%: H1 not met. dC 0.55%
(0.13, 1.17) against 0.73%: H2a and H2b met. V ratio 1.150 (0.975, 1.368): H3 not met.

The original predictions give the same relative errors to one decimal place (-4.5% by volume, -13.1% by count).

Per file system, by volume: H1 is met on A, D, E, F, G and H and not met on I (R 1.027 against 1.356). H2 is met on
A, E, F, G and H. D (dC 6.02%, interval 0.30 to 15.36%, against 2.00%) fails H2a and H2b. I (dC -0.60% against
+0.53%, predicted interval 0.05 to 1.77%, 1.13 points from the prediction) fails H2a and meets H2b. H3 is not
met on any primary file system by volume. The secondary window W4 (November 20 to December 19) named in the plan
has not been analysed. Full per-file-system values are in `results_eval/pooled.log` and
`results_eval/outcomes.json`.

Exploratory file systems (lookback gap stated in the plan): B, R 1.320 by volume, dC 0.58%; C, R 1.355, dC 1.99%.

## Exploratory analysis added after the outcomes were seen

This analysis is not in ANALYSIS_PLAN.md. The registered outcome O1 uses the one logged sequence of runs. O2 and
O3 average over the phase of the runs relative to file creation. `phase_sensitivity.py` shifts the logged run
sequence by 72 offsets spread evenly over one mean W3 interval and replays the same lifecycles. The directory-tree
bootstrap does not include the variation that this shift shows.

Pooled over the seven primary file systems (`results_phase/pooled_phase.json`):

- By volume: phase-averaged R 1.338 (relative error -0.9% against 1.350); phase-averaged V / V_model 1.009;
  dC 0.50%.
- By count: phase-averaged R 1.248 (-7.7%); V / V_model 1.083; dC 0.45%.

On D and I by volume, and on E by count, the logged run times gave the largest exposure of the 72 offsets.

The policy engine submitted no files on any file system from 05:57 to 13:25 UTC on 12 November
2026 (7.47 h). Each file system's longest W3 interval includes this pause (8.8 to 13.5 h; 1.2% to 1.9% of
the window). On E, 29.0% of the new files became due inside that interval, and on I, 26.6% became due inside
it. By volume these files held 0.24% (E) and 0.61% (I) of the data
(`results_phase/longest_gap_share.json`). The model assumes that file creation is independent of the run
intervals. The count results on E and I depart from that assumption. Cause of the pause (facility, 22 Dec 2026, from staff notes): the Cassandra cluster that holds the DMF
database was under high load. Staff stopped the policy engine and restarted the database nodes one at a time. The
Spark engine that runs the migrations had been stuck retrying jobs that failed on database timeouts. After the pause the technical
team changed Spark's tuning parameters. The run intervals did not change: across the nine file systems, the median
interval was 4.14 to 4.21 h from 21 October to the pause, 4.11 to 4.25 h from the end of the pause to 19 November,
and 4.14 to 4.20 h from 20 November to 21 December (policy log; 1,132, 381 and 1,588 intervals).

### Phase and trees together (added December 24, 2026, after review; not registered)

`phase_pooled.py` shifts the logged run sequences of the seven primary file systems together by 72 common offsets
over one mean W3 interval (4.26 h) and combines each offset with the 400 tree replicates of `evaluate.py` (same
draws, seed 15). It reads the released lifecycles. Results in `results_phase/pooled_phase_trees.json`:

- By volume: R at the logged phase 1.289 (tree-only interval 1.222 to 1.341, as registered); over the offsets
  1.284 to 1.366, mean 1.339; 4 of the 72 offsets give R at or below the logged value. With offsets and trees
  resampled together, the 95% interval is 1.256 to 1.416, which contains the prediction 1.350.
- By count: R at the logged phase 1.175, the lowest of the 72 offsets (mean 1.249); joint 95% interval 1.082 to
  1.415, which contains the prediction 1.353.

The shifts impose a uniform phase, which is assumption (A3), so this interval describes the variation that (A3)
allows; it does not test (A3).

## Interpretation

By volume, the registered prediction of the exposure reduction and of the added archive writes holds. The
realised reduction is 4.5% below the prediction. H3 failed by volume. On D and I, the logged run times gave the
largest exposure of the 72 phase offsets. Averaged over the offsets, the replay agrees with the model to within 1%.
The shifted runs impose a uniform phase, which is assumption (A3), so this agreement does not test (A3) and does not
explain the failure of H3 (ANALYSIS_PLAN.md, Note 1). By count, a single 7.5-hour pause of the policy engine
coincided with bursts of small files on E and I. The model assumes that file creation is independent of the runs,
and these results depart from that assumption.

## Exploratory: files created on 12 November left out (December 24, 2026)

`evaluate.py --exclude-birth-day 2026-11-12` on the released data with the registered pipeline and predictions
(`results_sens_nov12/` in the artifact). Pooled over A and D to I: by volume R 1.324 (1.254 to 1.375), H1 met;
dC 0.64% (0.04 to 1.68); V / V_model 1.020 (0.982 to 1.075), H3 failed. By count R 1.365 (1.271 to 1.435), H1 met.
On every file system the registered outcome of I is reproduced to 1e-12 without the exclusion (regression check).

## Amendment 3 outcomes: the rule for hard links (December 25, 2026)

Predictions and outcomes both with `HSM_LINKS=1` (`results_amended_links/`, `results_eval_links/`). Pooled over A
and D to I, by volume: R 1.290 (1.225 to 1.347) against R_pred 1.350, H1 met; dC 0.53% (-0.08 to 1.62) against
0.59%, H2 met; V / V_model 1.046 (1.005 to 1.096), H3 failed. By count: R 1.175 (0.998 to 1.384), H1 failed.
Per file system, only one test changes: on I the predicted dC falls from 0.53% to 0.07%, so H2a is met (realised
-0.60%). The registered outcomes (`results_eval/`) remain the primary result.

## Second registered window, W4 (December 25, 2026)

Amendment 2: records 2026-11-20 to 2026-12-20 UTC from the W3 extracts (directories 2026-10-20 to 11-19) and the
W4 extraction (directories 2026-11-20 to 12-19; data repository commit 650fe63, tar checksums equal to those on
the server). Coverage: user-node records on all 30 days on every file system (`w4_coverage.csv`; 0.0% to 17.1%
of the W4 records come from the lookback directories). Predictions: `results_w4_pred/` (sha 2dbacd29...,
committed 11:23 local time) and `results_w4_pred_links/` (sha 043e53b7..., 12:14 local time), both before the extraction was
read. Note 4 (parsing repair for two D files) was made before any outcome was computed.

Registered (`results_w4_eval/`), pooled over A and D to I, by volume: R 1.369 (1.333 to 1.408) against 1.377,
H1 met; dC 0.90% (0.14 to 1.99) against 0.66%, H2 met; V / V_model 1.005 (0.980 to 1.031) and
C / C_model 1.002 (0.999 to 1.007), H3 met. By count: R 1.349 (1.299 to 1.400) against 1.379, H1 met; dC 0.15%,
H2 met; V / V_model 1.020 (0.986 to 1.054), H3 failed. Per file system by volume: H1 met on all seven; H2 met on
five (E: 1.29% against 0.11%; I: 2.64% against 0.55%); H3 met on D only.

With the rule for hard links (`results_w4_eval_links/`): pooled by volume R 1.369 (1.327 to 1.407) against 1.378,
dC 0.90% against 0.62%, V / V_model 1.005 (0.979 to 1.030). Every H1 to H3 outcome, pooled and per file system,
is the same as the registered one.
