#!/bin/bash
# e13 on the completed first month: first-month directories with reads (reads_w1) plus the July 29 to August 27
# directories (no read closes). Lifecycles must equal e10 results_completed (step 1 of classes.py).
set -e
D=RAW_EXTRACTS/w1_completed; E=../e10_multi_fs/results_completed; O=results_completed; mkdir -p $O
for x in "A A" "D D" "E E" "F F" "G G" "H H" "I I"; do
  set -- $x
  python3 classes.py --in $D/$1 --fs $1 --e10 $E/$2_results.json --out $O > $O/$1_run.log 2>&1
  echo "$1 done $(date)"; head -2 $O/$1_run.log
done
python3 pooled.py --fs A D E F G H I --res $O --out $O/pooled_seven.json > $O/pooled_seven.log 2>&1
echo pooled done
