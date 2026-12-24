#!/bin/bash
# Registered outcomes of the change to 4-hour runs (Table 6 of the paper) from the released data.
# Run from the repository root. About 30 minutes and 2 GB of memory on two cores.
# Writes experiments/e15_interval_change_eval/results_release/; compare outcomes.json with results_eval/outcomes.json.
set -e
E=experiments/e15_interval_change_eval
L=data/policy_log
O=${O:-$E/results_release}
REPS=${REPS:-400}
mkdir -p $O
for f in A D E F G H I B C; do
  python3 $E/evaluate.py --fs $f --label $f --release data/lifecycles/oct_nov/$f.parquet \
     --p-pre-from $E/predictions_amended.json --plog $L/policy_log.txt \
     --plog $L/policy_log_20260930_20261221.txt --out $O --reps $REPS > $O/${f}_run.log 2>&1
  echo "$f done $(date -u)"
done
python3 $E/evaluate.py --pool --out $O --pred $E/predictions_amended.json \
   --pred-orig $E/predictions.json > $O/pooled.log 2>&1
cat $O/pooled.log
