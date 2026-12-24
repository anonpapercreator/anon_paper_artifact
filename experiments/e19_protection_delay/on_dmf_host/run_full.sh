#!/bin/bash
# e19 full extraction: W1 and W3 with 3 days before (starts) and 3 days after (completions), then aggregation.
cd ~/e19_ls
for w in "w1 2026-08-25 2026-09-29" "w3 2026-10-18 2026-11-22"; do
  set -- $w
  nice -n 19 ionice -c3 python3 extract_ls.py $2 $3 full_$1.tsv.gz > full_$1.log 2>&1 || { echo "extract $1 failed"; exit 1; }
  nice -n 19 python3 aggregate.py full_$1.tsv.gz agg_full_$1.tsv.gz >> full_$1.log 2>&1 || { echo "aggregate $1 failed"; exit 1; }
  echo "$1 done $(date)"; df -h / | tail -1
done
