#!/bin/bash
# First month (28 Aug to 26 Sep 2026) with the 31-day lookback: first-month directories plus the
# July 29 to August 27 directories; pipeline.py keeps records timed in the first month only.
# C (C) has no lookback (its July to August extract is not in the repository) and must reproduce results/.
set -e
D=RAW_EXTRACTS/w1c; O=results_completed; mkdir -p $O
for x in "A A" "B B" "C C" "D D" "E E" "F F" \
         "G G" "H H" "I I" "J J" "K K" "L L"; do
  set -- $x
  P=$(python3 -c "import json;print(json.load(open('results/$2_results.json'))['peff_h'])")
  python3 pipeline.py --in $D/$1 --fs $2 --out $O --peff $P > $O/$2_run.log 2>&1
  echo "$2 done $(date)"
done
