#!/bin/bash
# e15 outcomes (ANALYSIS_PLAN.md Sections 6 and 7, amendment 1). Primary: A, D to I. Exploratory: B, C.
set -e
D=RAW_EXTRACTS/w3
L=data/policy_log
O=${O:-results_eval}
mkdir -p $O
for x in "A A A" "D D D" "E E E" "F F F" "G G G" \
         "H H H" "I I I" "B B B" "C C C"; do
  set -- $x
  python3 evaluate.py --fs $3 --label $2 --in $D/$1 --p-pre-from predictions_amended.json \
     --plog $L/policy_log.txt --plog $L/policy_log_20260930_20261221.txt --out $O \
     > $O/$2_run.log 2>&1
  echo "$2 done $(date)"
done
python3 evaluate.py --pool --out $O --pred predictions_amended.json --pred-orig predictions.json > $O/pooled.log 2>&1
cat $O/pooled.log
