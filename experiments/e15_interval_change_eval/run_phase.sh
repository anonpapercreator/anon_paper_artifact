#!/bin/bash
# e15 exploratory phase sensitivity (phase_sensitivity.py), after run_evaluate.sh.
set -e
D=RAW_EXTRACTS/w3
L=data/policy_log
for x in "A A A" "D D D" "E E E" "F F F" "G G G" \
         "H H H" "I I I" "B B B" "C C C"; do
  set -- $x
  python3 phase_sensitivity.py --fs $3 --label $2 --in $D/$1 --p-pre-from predictions_amended.json \
     --plog $L/policy_log.txt --plog $L/policy_log_20260930_20261221.txt \
     --eval-dir results_eval --out results_phase > results_phase_$2.log 2>&1
  echo "$2 done $(date)"
done
mkdir -p results_phase && mv results_phase_*.log results_phase/
