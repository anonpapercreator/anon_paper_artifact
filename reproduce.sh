#!/bin/bash
# Reproduce the main results of the migration-timing study from the released data.
# Needs Python 3.10 or later with numpy, pandas, scipy and pyarrow; about 8 GB of memory.
# Outputs go to reproduced/; REPRODUCE.md lists the values that the paper reports.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}; O=reproduced; E=experiments; mkdir -p "$O"
# observation-period results use the rule for hard links (paper Section 3.1)
export E10_RES=$E/e10_multi_fs/results_completed_links E12_JSON=$E/e12_trace_replay/e12_replay_all_completed_links.json
step() { echo "== $(date -u +%H:%M:%S) $1"; }
step "materialise the lifecycle tables";            $PY tools/lifecycle_release.py materialise
step "Table 5, pooled (Section 7.3)";              $PY $E/e10_multi_fs/pooled.py $E/e10_multi_fs/results_completed_links --exclude J K L --tag repro_nine | tee "$O/table5_pooled_A_to_I.txt"
step "Figure 5, trade-off curves of A and D (Section 7.2)"; $PY $E/e10_multi_fs/tradeoff_ad.py "$O" > "$O/tradeoff_ad.log"
step "write rules, observation period (Sections 7.3, 8)"; $PY $E/e20_atime_replay/replay_tw.py cache/e20 "$O/e20_tw_w1.json" > "$O/e20_tw_w1.log"
step "age from access time (Section 7.1)";         $PY $E/e20_atime_replay/replay.py cache/e20 "$O/e20_w1.json" > "$O/e20_w1.log"
step "copy times (Section 8)";                   $PY $E/e19_protection_delay/analyse.py $E/e19_protection_delay/results/agg_full_w1.tsv.gz $E/e19_protection_delay/results/agg_full_w3.tsv.gz "$O/e19.json" "$O/e19_delays.csv" > "$O/e19.log"
step "first-copy ratios after the change, from committed sums (Section 8)"; $PY $E/e20_atime_replay/pool7.py "$O/pool7.json" > "$O/pool7.log"
step "bytes per day, observation period (Section 6.2)";   $PY $E/e19_protection_delay/tape_vs_replay.py $E/e19_protection_delay/results/tape_w1.tsv.gz "$O/tape_vs_replay_w1.csv" | tee "$O/tape_w1.log"
step "bytes per day, first post-change month (Section 6.2)"; $PY $E/e19_protection_delay/tape_vs_replay_w3.py $E/e19_protection_delay/results/tape_w3.tsv.gz "$O/tape_vs_replay_w3.csv" | tee "$O/tape_w3.log"
step "registered test of the change, Table 6 (Section 8)"; O="$O/e15" bash $E/e15_interval_change_eval/run_evaluate_release.sh | tee "$O/table6.txt"
step "registered test of the change, second post-change month, Table 6 (Section 8)"; O="$O/e15_w4" WIN=w4 SUB=nov_dec PRED=$E/e15_interval_change_eval/results_w4_pred/predictions.json PRED_ORIG=$E/e15_interval_change_eval/results_w4_pred/predictions.json bash $E/e15_interval_change_eval/run_evaluate_release.sh | tee "$O/table6_w4.txt"
step "widths of the H3 intervals under an exact model (Section 8)"; $PY $E/e21_review_checks/h3_width.py $E/e15_interval_change_eval "$O/h3_width.csv" > "$O/h3_width.log"
step "hourly projection with a longer copy delay (Section 7.3)"; $PY $E/e21_review_checks/copy_delay_range.py $E/e20_atime_replay/results "$O/copy_delay_range.json" > "$O/copy_delay_range.log"
step "comparison with the timing benchmark (Section 8)"; $PY $E/e21_review_checks/timing_vs_model.py $E/e15_interval_change_eval "$O/timing_vs_model.csv" > "$O/timing_vs_model.log"
step "results by file system after the change (Figure 6)"; $PY $E/e21_review_checks/change_by_fs.py $E/e15_interval_change_eval "$O/timing_vs_model.csv" "$O/change_by_fs.csv" > /dev/null
step "each file system left out of the pooled change results (Section 8)"; $PY $E/e21_review_checks/leave_one_out.py $E/e15_interval_change_eval "$O/leave_one_out.csv" "$O/leave_one_out.json" > /dev/null
step "all nine file systems pooled after the change (Section 8)"; $PY $E/e21_review_checks/nine_fs.py $E/e15_interval_change_eval "$O/nine_fs.csv" "$O/nine_fs.json" > /dev/null
step "follow-up and time origins of the copy-completion means (Section 8)"; $PY $E/e21_review_checks/completion_followup.py "$O/completion_followup.json" > /dev/null
step "exposure to the first completed copy of any version (Section 8)"; $PY $E/e21_review_checks/failed_copies.py "$O/failed_copies.json" > /dev/null
step "hourly and 2-hourly runs with 45-minute runs (Section 7.3)"; $PY $E/e21_review_checks/run_duration.py $E/e10_multi_fs/results_completed_links "$O/run_duration.json" > /dev/null
step "files submitted against the model, first post-change month (Section 6.2)"; $PY $E/e21_review_checks/w3_policy_count.py $E/e15_interval_change_eval/results_eval data/policy_log/policy_log_20260930_20261221.txt "$O/w3_policy_count.json" > /dev/null


if [ "${LINKS:-0}" = 1 ]; then
  step "test of the change with the rule for hard links (Section 8)"; O="$O/e15_links" SUB=oct_nov_links PRED=$E/e15_interval_change_eval/results_amended_links/predictions.json bash $E/e15_interval_change_eval/run_evaluate_release.sh | tee "$O/table6_links.txt"
  step "second post-change month with the rule for hard links (Section 8)"; O="$O/e15_w4_links" WIN=w4 SUB=nov_dec_links PRED=$E/e15_interval_change_eval/results_w4_pred_links/predictions.json PRED_ORIG=$E/e15_interval_change_eval/results_w4_pred_links/predictions.json bash $E/e15_interval_change_eval/run_evaluate_release.sh | tee "$O/table6_w4_links.txt"
fi
step "done"
