# Lifetime study: where each result is produced

| Paper section | Directory | Main scripts |
|---|---|---|
| Model (closed forms, hazard rule) | `models/` | `interval_model.py` |
| Comparison of model and simulator (Section 6.3) | `experiments/e11_model_sim_sweep/` | `run_cohort.py`, `analyze_cohort.py`; plan in `PLAN.md`, results in `RESULTS.md` |
| Earlier comparison, superseded by e11 | `experiments/e07_interval_model_validation/` | see its `NOTE.md` |
| Production file lifetimes, policy alternatives (file system A) | `experiments/e08_production_lifetimes/` | see its README |
| Twelve file systems, second month | `experiments/e10_multi_fs/` | `pipeline.py`, `pooled.py`, `pred_fs.py` |
| Run intervals and the policy engine | `experiments/e09_policy_log/` | `plog.py`, `poll_runs.py` |
| Audit-log reduction | `tools/production_extract/` | `extract_audit.py`, `run_multi_fs.sh` |

Released data: `data/lifecycles/` and `data/reads/` (anonymised lifecycles and read times) and `data/policy_log/`
(policy logs and run polls, UTC, file systems labelled as in the paper); see `data/README.md`. The raw audit
records stay at the operating facility. `MIGRATION_TIMING_STUDY.md` maps each result of the paper to its script.
