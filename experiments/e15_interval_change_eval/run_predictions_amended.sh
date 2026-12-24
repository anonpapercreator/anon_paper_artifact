#!/bin/bash
# Registered predictions (ANALYSIS_PLAN.md Section 5) for the seven primary file systems.
set -e
D=RAW_EXTRACTS/w1_completed
L=data/policy_log
E=../e10_multi_fs/results
O=results_amended
for x in "A A A A" "D D D D" "E E E E" "F F F F" \
         "G G G G" "H H H H" "I I I I"; do
  set -- $x
  python3 predict.py --fs $3 --label $2 --in $D/$1 --e10 $E/$4_results.json \
     --plog $L/policy_log.txt --plog $L/policy_log_20260930_20261221.txt --out $O --completed \
     > $O/$2_run.log 2>&1
  echo "$2 done $(date)"
done
python3 predict.py --pool --out $O > $O/pooled.log 2>&1
cat $O/pooled.log
