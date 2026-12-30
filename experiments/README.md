# Experiments

| Folder | Paper | Content |
|---|---|---|
| `e01_mm1_baseline` to `e06_sota_flash` | not used | Earlier simulator experiments, described below |
| `e07_interval_model_validation` | not used | Earlier comparison of the model with the simulator, replaced by e11 (`NOTE.md`) |
| `e08_production_lifetimes` | Sections 3, 4, 7.2 | File system A: lifecycles, survival and hazard (Figures 3 and 4), policy alternatives (Table 4) |
| `e09_policy_log` | Sections 6.2, 7.3 | Policy log: run intervals, files submitted, run durations from the job polls |
| `e10_multi_fs` | Sections 3, 4, 7 | Twelve file systems: Table 5, Figure 5, the earlier month |
| `e11_model_sim_sweep` | Section 6.3 | Closed forms against the DESCASSI simulator |
| `e12_trace_replay` | Section 6.1 | Replay of the logged policy runs |
| `e13_lifecycle_classes` | Section 4.2 | Reads before deletion (Table 2), with its plan |
| `e14_interval_change` | Sections 7.3, 8 | Run intervals before and after the change to 4-hour runs |
| `e15_interval_change_eval` | Section 8 | Registered evaluation of the change: plan, predictions, outcomes (Table 6, Figure 6) |
| `e16_first_month_lookback` | Section 3.1 | Recomputation of the observation period with the earlier audit files |
| `e17_a3_blocks` | Sections 3.1, 7.3, 8 | Tests of (A3), intervals over trees and days |
| `e18_reads_checks` | Section 4.2 | Checks of the read shares |
| `e19_protection_delay` | Sections 6.2, 8 | Copy times, failed copies and bytes written to tape, from the library-server logs |
| `e20_atime_replay` | Sections 7.1, 7.3, 8 | Age from the access time; protection after a write close |
| `e21_review_checks` | Sections 4.2, 6.2, 7.3, 8 | Further checks, including the H3 widths and the run-log benchmark |
| `e22_hard_links` | Sections 3.1, 8 | The rule for hard links |

`../MIGRATION_TIMING_STUDY.md` describes e08 to e22 in more detail, and `../REPRODUCE.md` lists the ones that
`../reproduce.sh` reruns from the released data.

# Earlier simulator experiments (E1 to E6)

E1 to E4 are described below. E5 and E6 run the simulator on synthetic workloads modelled on IOR and on the FLASH and LAMMPS applications. The paper
does not use E1 to E7.

## Quick Start

```bash
# E1: M/M/1 analytical baseline (30 replications)
bash experiments/e01_mm1_baseline/run.sh

# E2: Trace calibration validation
bash experiments/e02_trace_calibration/run.sh

# E3: Policy sweep (12 values x 10 replications)
python experiments/e03_policy_sweep/run_sweep.py

# E4: Phase-adaptive vs static comparison
python experiments/e04_adaptive_vs_static/run_comparison.py
```

## Experiment Summaries

### E1 — M/M/1 Analytical Baseline
**Purpose:** Verify DESCASSI queueing mechanics against closed-form M/M/1.
**Config:** Poisson arrivals (λ=0.8), exponential service (μ=1.0), single server.
**Duration:** 3,600s per replication, 600s warmup, 30 replications.
**Validation:** Theoretical ρ=0.8, Wq=4.0s. Target: simulated Wq within ±5%.

### E2 — Trace Calibration Validation
**Purpose:** Validate calibrated parameters against production DMF 7 trace.
**Config:** Trace replay mode, 42,438 events, calibrated parameters.
**Duration:** Full trace replay (~60,000s), 1 replication (trace is deterministic).
**Validation:** KS distance between simulated and observed recall latency CDFs.

### E3 — Policy Sweep (τ*)
**Purpose:** Demonstrate existence of finite optimal archive interval.
**Config:** Synthetic workload, weights (wp,wm,wr)=(1.0,0.5,0.8).
**Parameters:** τ ∈ [100,500,1000,1800,3600,7200,14400,28800,43200,57600,72000,86400]s.
**Duration:** 3,600s per replication, 600s warmup, 10 replications per τ.
**Output:** J(τ) curve with 95% CI error bars.

### E4 — Phase-Adaptive vs Static
**Purpose:** Demonstrate CTMC-driven adaptive policy outperforms static threshold.
**Config:** Synthetic workload with 15-minute COMPUTE↔CHECKPOINT phase transitions.
**Duration:** 3,600s per replication, 600s warmup, 10 replications per policy.
**Metrics:** Mean queue wait, tape cartridge writes, peak data-at-risk.

## Data Management

All results are stored in per-experiment `results/` subdirectories:
- `simulation_report.json` — Full KPI report with 95% CIs
- `kpi_summary.csv` — Flat CSV for analysis
- `replication_results.jsonl` — Per-replication raw data

## Reproducibility

- All experiments use fixed RNG seeds (seed=42 + replication offset).
- Config files are self-contained YAML (no external dependencies beyond the trace).
- Exact regeneration commands are documented above.
- Result files include metadata: timestamp, config hash, simulator version.

## Environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py validate-config --config config/default_config.yaml
```
