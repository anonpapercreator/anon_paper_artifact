#!/bin/bash
# e08 analyses of A on the completed first month. Scripts are unchanged copies of ../*.py except load.py
# (window filter at read time) and surv_csv.py (writes lifetime_survival_paper.csv here).
set -e
for s in load life boot km haz paper_numbers headline_ci waste_ci sweeps policy rule rule2 hazfig surv_csv peff dropk mtime_check mtime_check2 ts_age chk; do
  echo "== $s $(date)"; python3 $s.py > log_$s.txt 2>&1 || { echo "FAILED $s"; tail -5 log_$s.txt; }
done
