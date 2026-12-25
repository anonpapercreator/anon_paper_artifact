#!/bin/bash
# Reproduce the main results of the migration-timing study from the released data.
# Needs Python 3.10 or later with numpy, pandas, scipy and pyarrow; about 8 GB of memory.
# Outputs go to reproduced/; REPRODUCE.md lists the values that the paper reports.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}; O=reproduced; E=experiments; mkdir -p "$O"
step() { echo "== $(date -u +%H:%M:%S) $1"; }
step "materialise the lifecycle tables";            $PY tools/lifecycle_release.py materialise
step "Table 5, pooled (Section 7.3)";              $PY $E/e10_multi_fs/pooled.py $E/e10_multi_fs/results_completed --exclude J K L --tag repro_nine | tee "$O/table5_pooled_A_to_I.txt"
step "write rules, first month (Sections 7.3, 7.5)"; $PY $E/e20_atime_replay/replay_tw.py cache/e20 "$O/e20_tw_w1.json" > "$O/e20_tw_w1.log"
step "age from access time (Section 7.2)";         $PY $E/e20_atime_replay/replay.py cache/e20 "$O/e20_w1.json" > "$O/e20_w1.log"
step "copy times (Section 7.5)";                   $PY $E/e19_protection_delay/analyse.py $E/e19_protection_delay/results/agg_full_w1.tsv.gz $E/e19_protection_delay/results/agg_full_w3.tsv.gz "$O/e19.json" "$O/e19_delays.csv" > "$O/e19.log"
step "first-copy ratios after the change, from committed sums (Section 7.5)"; $PY $E/e20_atime_replay/pool7.py "$O/pool7.json" > "$O/pool7.log"
step "bytes per day, first month (Section 6.2)";   $PY $E/e19_protection_delay/tape_vs_replay.py $E/e19_protection_delay/results/tape_w1.tsv.gz "$O/tape_vs_replay_w1.csv" | tee "$O/tape_w1.log"
step "bytes per day, month after the change (Section 6.2)"; $PY $E/e19_protection_delay/tape_vs_replay_w3.py $E/e19_protection_delay/results/tape_w3.tsv.gz "$O/tape_vs_replay_w3.csv" | tee "$O/tape_w3.log"
step "registered test of the change, Table 6 (Section 7.5)"; O="$O/e15" bash $E/e15_interval_change_eval/run_evaluate_release.sh | tee "$O/table6.txt"
step "done"
