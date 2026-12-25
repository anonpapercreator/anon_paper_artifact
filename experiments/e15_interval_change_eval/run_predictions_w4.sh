#!/bin/bash
# Predictions for W4 (ANALYSIS_PLAN.md Amendment 2): W1 curves, W4 run intervals. Run with O=results_w4_pred WIN=w4.
set -e
mkdir -p "${O:-results_amended}"
D=RAW_EXTRACTS/w1_completed
L=data/policy_log
E=../e10_multi_fs/results
O=${O:-results_amended}; WIN=${WIN:-w3}
for x in "A A A A" "D D D D" "E E E E" "F F F F" \
         "G G G G" "H H H H" "I I I I"; do
  set -- $x
  python3 predict.py --fs $3 --label $2 --in $D/$1 --e10 $E/$4_results.json \
     --plog $L/policy_log.txt --plog $L/policy_log_20260930_20261221.txt --out $O --window $WIN --completed \
     > $O/$2_run.log 2>&1
  echo "$2 done $(date)"
done
python3 predict.py --pool --out $O > $O/pooled.log 2>&1
cat $O/pooled.log
