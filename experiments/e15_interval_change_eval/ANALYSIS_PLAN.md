# e15: evaluation of the October 2026 change from 6-hour to 4-hour migrate runs

Written December 21, 2026, before any audit record from after the change has been extracted or read.
Authors of the plan: the paper's authors. The commit that adds this file, and the commit that adds
`predictions.json`, both precede the first post-change audit extraction; their hashes go in the paper.

## 1. The change

Between October 6 and October 20, 2026, the facility changed every migrate policy on its 17 HSM file
systems from runs 6 hours apart to runs 4 hours apart (`run [...] every 4 hours`; policy document of
December 8, 2026). A member of the facility's staff made the change
on the basis of the model and the August to September measurements. The model's 4-hour values for file system A
(exposure 2.446 h by volume, fraction copied 0.9696) had been computed before the change.
[Redacted for anonymous review on December 24, 2026: two phrases that would identify the authors. Nothing else in this
plan was changed.]

Evidence (e14): policy-log intervals median 6.24 h from July 29 to September 29 (4,012 intervals);
median 4.18 h from October 20 to December 21 (6,021 intervals); log complete from October 20.

## 2. What has been seen before this plan

- The post-change policy log: run times of all migrate policies (used here as the treatment schedule)
  and, for file system A only, the numbers of records submitted by its runs on October 6, 19, 20 and 21.
- No audit record dated after September 27, 2026 (the end of the first window).

## 3. Windows

- Pre-change window W1: August 28 to September 26, 2026 (UTC), the paper's observation period.
- Post-change window W3 (primary): October 21 to November 19, 2026 (UTC), 30 days, inside the complete
  part of the post-change log.
- W4 (secondary): November 20 to December 19, 2026 (UTC).

## 4. File systems

Primary: A, D, E, F, G, H, I (A, D, E, F, G, H, I), the seven file
systems whose W1 extracts are available for the predictions. A file system enters the evaluation only
if its audit logs cover every day of W3. B and C (B, C) and the other file systems are analysed
as exploratory if their logs are available; they have no registered prediction.

## 5. Predictions (from W1 only; `predict.py`, `predictions.json`)

For each primary file system, from its W1 lifecycles (the e10 lifecycles, rebuilt and checked as in
e13), the Kaplan-Meier survival curves by volume and by count, and the model of Section 5 with the
i.i.d.-interval form used in e12:

- `C_pre`, `V_pre`: equally spaced runs at the file system's mean interval in W1 (policy log).
- `C_post`, `V_post`: the file system's run intervals in W3 (policy log), i.i.d. form.
- Predicted exposure reduction `R_pred = V_pre / V_post`; predicted change in archive writes
  `dC_pred = C_post / C_pre - 1`.
- Pooled values weight each file system by its W1 bytes (or files). Intervals: 95%, bootstrap over
  directory trees stratified by file system, 400 replicates, seed 15.

## 6. Outcomes (from W3 audit records; computed after the predictions are committed)

Lifecycles of W3 with the e10 pipeline (`--t0 2026-10-21 --t1 2026-11-20`), on extracts made with the
same reducer, key file, prefix depth and exclusions as W1.

- O1 (realised): replay of the W3 lifecycles against the logged W3 runs (e12 method, birth cutoff
  as in e12): `C_act`, `V_act`.
- O2 (counterfactual on the same lifecycles): replay against equally spaced runs at the file
  system's W1 mean interval, averaged over 72 phases: `C_cf`, `V_cf`.
- Realised reduction `R_real = V_cf / V_act`; realised change in archive writes
  `dC_real = C_act / C_cf - 1`.
- O3 (model given the W3 workload): the model with the W3 survival curves at the W3 intervals,
  against O1.

## 7. Hypotheses and criteria (by volume primary, by count secondary; pooled primary)

- H1, prospective prediction of the exposure reduction: `|R_real / R_pred - 1| <= 0.10`.
- H2, archive writes: (a) `dC_real` lies within the 95% interval of `dC_pred`, or differs from it by
  less than 1 percentage point; (b) `dC_real < 3%`.
- H3, model under the new schedule: the 95% interval of `V_act / V_model(W3)` and of
  `C_act / C_model(W3)` lies within [0.95, 1.05].
- Each hypothesis is reported as met or not met, with the estimates and intervals, for the pooled
  result and for each file system. No result is excluded after the fact. Any deviation from this plan
  is recorded in this file, dated, before the result it affects is reported.

## 8. Secondary measures

- Files submitted per W3 run (policy log) against the model count prediction from the W3 curve.
- The same outcomes for W4.
- Read-before-deletion shares (e13 definitions) for W3, if the extracts include read closes.

## Amendment 1 (December 21, 2026, 21:55 local time; before any W3 audit record is extracted or read)

Finding that prompts it. An audit log file is stored under the directory of the day on which the file
was opened, and a file stays open for days to weeks (record-weighted: 49% to 96% of records lie more
than a day after the directory date; up to 55 days). The reducer reads the directories of the window
only, so records written during the window into files opened before it are missed. Measured on W1 with
the W2 extracts (directories July 29 to August 27): missed CREATE records 0.0% (F) to 1.6% (H) and
11.4% (I); TB written in W1 rises by 0% (F) to 26% (I). The exposure reduction from hourly runs changes
by at most 0.01; the fraction copied then deleted within 28 days changes by up to 2.8 percentage
points (H, by volume). Files opened more than 31 days before W1 and still open remain unmeasured.

Changes to this plan:
1. W3 extraction reads the directories from 2026-09-20 to 2026-11-19 (a 31-day lookback, as for the
   completed W1); the pipeline keeps records timed in W3 only. W4 likewise with a 31-day lookback.
2. The coverage criterion of Section 4 is applied to record times: a file system enters the
   evaluation if its W3 extract has user-node records on every day of W3. Directory days without
   audit files (E 29/30, H 28/30 in the residency check) do not by themselves exclude a file
   system, because records of those days may lie in files opened earlier.
3. Predictions are recomputed from the completed W1 (W1 directories plus W2-directory records timed
   in W1) and committed as `predictions_amended.json` before any W3 audit record is read. Both the
   original and the amended predictions are reported; the amended predictions are primary because
   W3 is extracted by the same method.

## Note 1 (December 23, 2026, local time; after the registered outcomes were computed)

This note records an analysis that this plan did not register. It changes no hypothesis, criterion or
prediction above.

After `evaluate.py` gave the registered outcomes (commit 6018616, December 22, 2026), we wrote
`phase_sensitivity.py`. The script shifts the logged W3 run sequence by 72 offsets that are spread evenly
over one mean W3 interval, and it replays the same lifecycles at each offset. We wrote the script because
H3 failed by volume and because the logged run times gave the largest exposure of the 72 offsets on D and
I. The choice of 72 offsets and the decision to average over them were made after we had seen the
registered outcomes.

The results of this analysis are exploratory. They are reported separately from the registered outcomes,
in `RESULTS.md` and `results_phase/`, and in Section 7.5 of the paper as an unregistered
analysis. The shifted run sequences place file creation at a uniform phase relative to the runs, which is
assumption (A3). The phase-averaged ratio of replay to model therefore does not test (A3), and it does not
replace H3. The registered result for H3 remains a failure.

## Note 2 (December 23, 2026, local time; after the registered outcomes were computed)

This note records three further analyses that this plan did not register. They change no hypothesis, criterion,
prediction or registered outcome. Code and results: `experiments/e17_a3_blocks`.

1. A direct test of (A3): the volume- and count-weighted mean wait of due data for the next logged run, divided by
   E[P^2]/(2E[P]) of the logged W3 intervals, per file system and pooled over A and D to I; and Spearman correlations
   of each interval with the records submitted at its start and with the bytes created before it, with p-values from
   circular shifts and a Holm adjustment over 36 tests (W1 and W3, nine file systems).
2. Intervals from a two-way bootstrap that resamples the days of file creation together with the directory trees
   (Owen 2007), paired with the tree draws of Section 7 (seed 15). The registered intervals remain the tree-only ones.
3. The volume-weighted percentiles of the delay from creation to selection, and of the unprotected volume over time.

## Note 3 (December 23, 2026, local time; after the registered outcomes were computed)

The following analyses were not registered. They change no hypothesis, criterion, prediction or registered outcome.
Code and results: `experiments/e19_protection_delay` (versions.py) and `experiments/e20_atime_replay`.

1. The time from selection to the first and to the third completed copy, from the DMF library-server logs, and the
   outcome of selected file versions that had no completed copy (all failed with 0x80C1000E, the file having changed
   after selection).
2. First-month replays (A to I) in which a run protects a file only after its first or its last close after writing,
   and (A and D to I) in which reads postpone selection under the file systems' relatime rule.
3. Reason B and C had no registered prediction (recorded December 23, 2026): when the plan was written, the first-window
   user-node audit logs of B and C, which hold their read closes, were offline on tape (project runbook of the reads
   extraction, December 20 to 21, 2026), so their first-month extracts with reads were not available.

## Amendment 2 (December 25, 2026, 11:04 local time; before any W4 audit record is extracted or read)

Context. W4 was named in Sections 3 and 8 as a secondary window but was not analysed when the W3 outcomes
were reported (December 22). This amendment fixes how W4 is evaluated. It is written after the W3 outcomes
were seen; it changes nothing for W3.

1. Window. Records timed from 2026-11-20 00:00 to 2026-12-20 00:00 UTC (the W3 convention for t0 and t1).
2. Extracts, with the 31-day lookback of Amendment 1 (directories 2026-10-20 to 2026-12-19):
   - directories 2026-10-20 to 2026-11-19: the W3 extracts (data repository commit 0b74d17). The reducer
     keeps every record of each audit file whatever its time, and these extracts were written from
     2026-12-21 22:19 to 2026-12-22 10:07 UTC (file times in the tars), after the end of W4;
   - directories 2026-11-20 to 2026-12-19: a new extraction on the same host with the same reducer,
     key file, prefix depth, exclusions and `--reads` as W3.
   Records timed in W4 are kept, and a record that appears in both extracts is counted once.
3. Predictions. Section 5 with the W4 intervals of the policy log as the post-change intervals
   (`predict.py --window w4`, output `results_w4_pred/`), from W1 only, computed and committed before the
   new extraction is read.
4. Outcomes and criteria. O1 to O3 and H1 to H3 as in Sections 6 and 7, with W4 in place of W3, for the
   seven primary file systems and pooled; B and C exploratory. Coverage: user-node records on every day of W4.
   W4 results are secondary and are reported in full whatever they show.
5. Not registered. A sensitivity analysis of W3 that drops files created on November 12, 2026 (UTC), when
   the policy engine submitted nothing for 7.5 hours, is exploratory.
   Correction (December 25, 2026, before any W4 audit record is read): item 2 first gave the latest record
   time as the reason the W3 extracts cover W4. On D and F the latest records are earlier
   (December 17 and November 19) because their audit files closed earlier. The reason is the time of
   extraction, as item 2 now states.

## Amendment 3 (December 25, 2026, 11:32 local time; before any W4 audit record is extracted or read)

Finding. A program that writes a file under a temporary name and then adds its final name as a hard link produces,
on the same inode, CREATE, WCLOSE, CREATE (the link) and UNLINK of the temporary name at link count 2. The lifecycle
code of e10 treats the second CREATE as inode reuse: it ends the first lifecycle as an inferred deletion and starts a
new one. On F in W1, 414,288 inodes show this pattern, about 19 TB of written data is counted twice, and the first
copy is counted as deleted within a second. Exposure ratios between policies should change little, because the false
lifecycle is never copied and has almost no exposure. Written volume and the shares of data deleted are inflated.

Rule (pipeline.merge_links, environment variable HSM_LINKS=1). A lifecycle whose inode shows an unlink at link
count 2 or more, and whose predecessor on the same inode has no recorded deletion, continues the predecessor's file:
the two are merged, with the creation time and tree of the first, the end of the last and the largest size. A link
count of 2 at an unlink shows that the earlier file still had a name.

Reporting.
1. The W3 outcomes of December 22 (rule off) stand as registered and are reported as such.
2. Predictions and outcomes are recomputed with the rule for W3 and W4. W4 predictions with the rule are computed
   from W1 and committed before the W4 extraction is read. H1 to H3 are evaluated both ways for W3 and W4.
3. Every other number in the paper is recomputed with the rule. The paper states which W3 numbers are the registered
   ones.

## Note 4 (December 25, 2026, 22:30 local time; after the W4 extracts were received, before any W4 outcome was computed)

Two W4 audit files of D (directories 2026-11-21 and 2026-11-26) each hold one UNLINK record of a file
whose name ends in a carriage return. The extension field (column 6) of that record then holds a carriage
return, which Arrow's CSV reader takes as a line end, so `load` stopped with a parse error on D. The loaders
(`e10_multi_fs/pipeline.read_extract`, used by `pipeline.load` and `e13 classes.load`) now retry a file that
Arrow rejects with carriage returns replaced by spaces and print a note. The analyses never read the extension
field, a file that parses at the first try is read unchanged, and no W1, W2 or W3 file needed the retry, so no
earlier result changes. This is a parsing repair; it changes no registered choice.

## Note 5 (December 27, 2026, local time; clarifications only)

1. Section 1. On December 27, 2026, the staff member who made the change confirmed their account to the authors.
   Before the change they had seen the observation-period measurements (new data on A waited about 3.4 h for
   selection at 6-hour runs, most new data survived until a run selected it, and 4-hour runs would add less than
   1% to archive writes) and the model's values for A at 4-hour and 2-hour runs. They judged from these results that
   more frequent runs were worthwhile and would add little tape traffic. They chose 4 hours over shorter intervals
   because the facility uses whole-hour intervals that divide 24 hours and because the policy engine runs migration
   policies one at a time. Section 8 of the paper reports this account.
2. Note 1 refers to Section 7.5 of the paper. In the submitted paper, the phase analysis is in Section 8.
3. Amendment 2. Its header refers to the new W4 extraction. As its item 2 states, the W3 extracts that it reuses
   already held records timed in W4. No W4 outcome was computed before Amendment 3 and Note 4.

This note changes no hypothesis, criterion, prediction or outcome.

## Note 6 (December 30, 2026, after both analyses) — Table 6 replay cutoff

Section 6 refers to the cutoff in the e12 replay for multiple file systems
(`experiments/e12_trace_replay/replay_multi.py`). The implementation of O1 and O2 in
`evaluate.py` differs from that rule. We checked this difference after we had computed both months'
results. This note records the deviation retrospectively. The original plan, predictions,
criteria and results remain unchanged.

Both rules require a file to reach the 30-minute age threshold by the last logged migration run
on its file system. They also limit how late in the observation window a user can create a file.
The e12 script allows creation up to 6.5 hours before the window ends. Table 6 uses 7 hours.
Both limits include equality. We used the same files for both schedules within each file system
and month. The cutoff applies to the replays. The model in O3 uses the full month's survival curves.

The former mean intervals on the seven primary file systems ranged from 6.259 to 6.274 hours.
After a file reaches the age threshold, the e12 rule can leave just 6 hours until the window ends.
The 7-hour rule leaves at least 6.5 hours. The next run then falls within the window for all
72 offsets of the former schedule. The comparison establishes the effect of the extra half-hour.
We cannot infer the original reason for the change from the code.

### Retrospective sensitivity check

We retained the sums for the files in Table 6 and replayed the additional files that the e12 rule
admits. We used the seven primary file systems and the original treatment of hard links.
The shorter cutoff adds 25 files in W3 and 1,447 files in W4. In W4, at least one offset puts
the next run beyond the window for 383 files of positive size on A. Of these, 67 have censored
lifetimes. We calculated the two extremes under the study's lifecycle model. In the first case
each censored file disappears at the end of the window. In the second it survives until the
next run selects it.

| Month | Creation cutoff | Assumption for incomplete follow-up | Exposure ratio by volume | Net change in selected volume |
|---|---|---|---:|---:|
| W3 | 7 hours | Table 6 | 1.288872939 | 0.656281044% |
| W3 | 6.5 hours | Both extremes agree | 1.288858432 | 0.656256110% |
| W4 | 7 hours | Table 6 | 1.369236271 | 0.899529335% |
| W4 | 6.5 hours | Deletion at the end of the window | 1.369231536 | 0.899529218% |
| W4 | 6.5 hours | Survival until the next run | 1.369231539 | 0.899517832% |

The exposure ratio divides mean exposure under the former schedule by mean exposure under
the logged schedule. The percentage change uses the former schedule as the baseline.
Both pooled point estimates agree at the precision of Table 6 in each month. These bounds
describe incomplete follow-up. We did not recompute bootstrap intervals or repeat the
hypothesis tests with the shorter cutoff.

Run `python3 experiments/e21_review_checks/table6_cutoff_check.py` from the repository root.

## Note 7 (December 30, 2026, after both analyses) — Times of policy runs read to the second

`runs_from_logs` in `predict.py`, which `evaluate.py` uses for the logged schedule, reads each policy-log time to
the second and drops the milliseconds that the log records. A run can therefore appear up to one second early, and
a file that becomes due within that second then waits one more interval. A reviewer found this after both months
had been reported. This note records it retrospectively. The registered code, predictions, criteria and results
remain unchanged.

We replayed both months by volume with the registered code and with a copy that keeps the milliseconds
(`--reps 2`, point estimates only; seven primary file systems, original treatment of hard links).

| Month | Run times | Pooled exposure ratio | Pooled net change in selected volume | Change on G |
|---|---|---:|---:|---:|
| W3 | Registered (seconds) | 1.2889 | 0.656% | -0.051% |
| W3 | With milliseconds | 1.2888 | 0.656% | -0.051% |
| W4 | Registered (seconds) | 1.3692 | 0.900% | 0.411% |
| W4 | With milliseconds | 1.3692 | 0.887% | 0.254% |

The other file systems change by less than 0.002 percentage points. No hypothesis outcome changes: G still meets
H2 in W4 (its change differs from the prediction of 0.06% by less than 1 percentage point), and the pooled change
stays within the predicted interval.
