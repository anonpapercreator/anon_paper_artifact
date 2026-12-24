#!/bin/bash
# Pooled and summary results for the completed first month (run after run_completed.sh).
set -e
cd "$(dirname "$0")"
R=results_completed; LOG=../../data/policy_log/policy_log.txt
python3 table.py $R > $R/table.log
python3 pred_fs.py $R $LOG 2026-08-28 2026-09-27 0 > $R/pred_fs.log
python3 pooled_extra.py $R > $R/pooled_extra_all.log
python3 pooled_extra.py $R J K L > $R/pooled_extra_nine.log
python3 pooled.py $R --tag all > $R/pooled_all.log
python3 pooled.py $R --exclude J K L --tag nine > $R/pooled_nine.log
python3 pooled.py $R --exclude C J K L --tag eight_w1 > $R/pooled_eight_w1.log
