# Artifact of "Using File Lifetimes to Set Migration Intervals in Production HPC Storage"

This repository holds the tools, data, analysis code and proofs behind the paper. The paper measures how long new
files live on the HSM file systems of a research computing facility. It models how the age threshold and the run
interval of a migration policy set two costs: the exposure of new data (the mean time that written data spends
without an archival copy) and the archive writes. It then evaluates a production change from 6-hour to 4-hour
policy runs against predictions that were committed before the analysis.

## Where to start

| To | Read or run | Needs |
|---|---|---|
| Recompute the paper's results from the released data | `REPRODUCE.md`, then `./reproduce.sh` | Python 3.10 or later, numpy, pandas, scipy, pyarrow; about 8 GB of memory and an hour on two cores |
| Find the code and the output behind a section, table or figure | `MIGRATION_TIMING_STUDY.md` | |
| Run the measurements on another site's audit logs | `hsmlife/README.md`: `pip install .`, then `hsmlife example --out DIR` | a few seconds for the synthetic example |
| Use the released lifecycles, read times and policy logs | `data/README.md` | |
| Check the proofs of Section 5 | `lean/README.md`: `lake exe cache get`, then `lake build` | about one minute after the Mathlib download (about 5 GB) |
| Read the registered plan of the change to 4-hour runs | `experiments/e15_interval_change_eval/ANALYSIS_PLAN.md` | |

## Paper sections and folders

| Paper | Folders |
|---|---|
| Section 3, tools and data | `tools/production_extract/` (reducer of Storage Scale audit logs, as run at the facility), `hsmlife/` (the same tools as one package), `tools/lifecycle_release.py` (loader of the released data), `data/` |
| Section 4, use of the file systems | `experiments/e08_production_lifetimes/`, `e10_multi_fs/`, `e13_lifecycle_classes/` (reads before deletion), `e18_reads_checks/`, `e21_review_checks/` |
| Section 5, model | `models/interval_model.py`, `lean/`, `docs/lemma_window_hazard.md` |
| Section 6, validation | `e12_trace_replay/` (6.1), `e09_policy_log/` and `e19_protection_delay/` (6.2), `e11_model_sim_sweep/` and the simulator (6.3) |
| Section 7, the production policy and its alternatives | `e08_production_lifetimes/` (Table 4), `e10_multi_fs/` (Table 5, Figure 5), `e20_atime_replay/`, `e09_policy_log/`, `e14_interval_change/`, `e21_review_checks/` |
| Section 8, the change to 4-hour runs | `e15_interval_change_eval/` (Table 6, plan, predictions, outcomes), `e14_interval_change/`, `e17_a3_blocks/`, `e19_protection_delay/`, `e20_atime_replay/`, `e21_review_checks/`, `e22_hard_links/` |
| Appendix A | `reproduce.sh`, `REPRODUCE.md` |

`MIGRATION_TIMING_STUDY.md` lists the scripts in each folder and the results that they produce.

## The package and the study scripts

The package `hsmlife` and the study scripts in `experiments/` compute the same lifecycles, survival curves, closed
forms and replays. They differ in two ways:

- **Rule for hard links** (Section 3.1). The study scripts apply it when the environment variable `HSM_LINKS=1` is set,
  in `experiments/e10_multi_fs/pipeline.py`, `experiments/e08_production_lifetimes/completed_links/life.py` and
  `experiments/e20_atime_replay/build.py`. The package applies it with `hsmlife lifecycles --hard-links` or
  `hard_links = true` in its settings. Both default to the rule of the registered plan of the first post-change
  month, which counts a second name as a new file. `data/` releases the post-change lifecycles with and without the
  rule, and `tests/test_hsmlife.py` checks the package against `pipeline.py` on a five-event example.
- **Intervals.** The cluster bootstrap over second-level directory trees is implemented only in the study scripts:
  `experiments/e08_production_lifetimes/waste_ci.py`, `experiments/e10_multi_fs/pipeline.py` and `pooled.py`, and
  `experiments/e15_interval_change_eval/predict.py` and `evaluate.py`. The package gives point estimates.

The registered plan of the change and its amendments are in `experiments/e15_interval_change_eval/ANALYSIS_PLAN.md`.

## Repository layout

The repository holds two pieces of software.

The migration-timing study:

- `experiments/e08_*` to `experiments/e22_*`: analysis code, committed outputs and the recorded analysis plans;
- `hsmlife/`, `tools/`, `data/`, `lean/`, `models/interval_model.py`, `docs/lemma_window_hazard.md`;
- `reproduce.sh`, `REPRODUCE.md`, `MIGRATION_TIMING_STUDY.md`.

DESCASSI, the discrete-event simulator of HSM that Section 6.3 uses to check the closed forms:

- `main.py`, `components/`, `tiers/`, `policies/`, `workload/`, `config/`, `core/`, `stats/`, `db/`, `cli/`,
  `analytics/`, `validation/`, `slurm/`, `migrations/`, `results/` and the other modules in `models/`;
- the manual, quick start, specification and mathematical model in `docs/simulator/`;
- `experiments/e01_*` to `experiments/e07_*`: earlier simulator experiments that the paper does not use. e07 is
  an earlier comparison of the model with the simulator, which e11 replaces.

`tests/` holds the tests of both. With the packages in `requirements.txt`, `pytest` runs 246 tests and skips 4.

## Licence

The code is licensed under the BSD 3-Clause License (`LICENSE`). The released data in `data/` are licensed under
CC BY 4.0 (`data/LICENSE`).
