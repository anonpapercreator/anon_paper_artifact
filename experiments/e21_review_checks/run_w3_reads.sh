#!/bin/bash
# e21: W3 read-before-deletion shares (registered secondary measure 2 of e15). A and D to I, pooled with e13 pooled.py.
set -e
cd "$(dirname "$0")"
D=${W3:-RAW_EXTRACTS/w3}; E15=../e15_interval_change_eval/results_eval; O=results/w3_reads
mkdir -p $O
for x in "A A" "D D" "E E" "F F" "G G" "H H" "I I"; do
  set -- $x
  python3 w3_reads.py $D/$1 $2 $E15/$2_outcomes.json $O > $O/$2_run.log 2>&1
  tail -1 $O/$2_run.log
done
python3 ../e13_lifecycle_classes/pooled.py --fs A D E F G H I --res $O --out $O/pooled_seven.json > $O/pooled.log 2>&1
cat $O/pooled.log
