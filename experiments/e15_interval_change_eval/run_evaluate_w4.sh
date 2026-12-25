#!/bin/bash
# e15 W4 outcomes (ANALYSIS_PLAN.md Amendment 2): merged extracts (W3 directories 2026-10-20..11-19, W4 directories
# 2026-11-20..12-19), records 2026-11-20 to 2026-12-20 UTC. Registered: O=results_w4_eval PRED=results_w4_pred.
# Amendment 3: HSM_LINKS=1 O=results_w4_eval_links PRED=results_w4_pred_links.
set -e
D=${D:-RAW_EXTRACTS/w4m}
L=data/policy_log
O=${O:-results_w4_eval}; PRED=${PRED:-results_w4_pred}
mkdir -p $O
for x in "A A A" "D D D" "E E E" "F F F" "G G G" \
         "H H H" "I I I" "B B B" "C C C"; do
  set -- $x
  python3 evaluate.py --fs $3 --label $2 --in $D/$1 --window w4 --p-pre-from predictions_amended.json \
     --plog $L/policy_log.txt --plog $L/policy_log_20260930_20261221.txt --out $O \
     > $O/$2_run.log 2>&1
  echo "$2 done $(date)"
done
python3 evaluate.py --pool --window w4 --out $O --pred $PRED/predictions.json --pred-orig $PRED/predictions.json > $O/pooled.log 2>&1
cat $O/pooled.log
