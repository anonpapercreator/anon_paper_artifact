#!/bin/bash
# Released (offline) audit log files written by user nodes, per file system and window.
# Metadata only. Same offline test as extract_audit.py: blocks < 2% of size.
# WINDOWS: semicolon-separated "START END" pairs (inclusive dates); FSLIST: file systems.
# Prints, per file system and window: days in the window, days with at least one audit file,
# user-node files and GB, and the files and GB that are offline (released to tape).
ROOT=${ROOT:-/gpfs}
WINDOWS=${WINDOWS:-"2026-08-28 2026-09-26;2026-07-29 2026-08-27"}
IFS=';' read -ra WL <<< "$WINDOWS"
for fs in ${FSLIST:-A B C D E F G H I}; do
  for w in "${WL[@]}"; do
    set -- $w; d=$1; e=$2
    ndays=$(( ($(date -ud "$e" +%s) - $(date -ud "$d" +%s)) / 86400 + 1 ))
    while [ "$(date -d "$d" +%s)" -le "$(date -d "$e" +%s)" ]; do
      for ad in "$ROOT/$fs"/AUDIT_SUBDIR/*_FSYS_*_audit; do
        dir="$ad/${d:0:4}/${d:5:2}/${d:8:2}"
        [ -d "$dir" ] && find "$dir" -maxdepth 1 -name 'auditLogFile*' ! -name '*dmf*' -printf "$1 $d %s %b\n"
      done
      d=$(date -d "$d +1 day" +%F)
    done | awk -v fs="$fs" -v nd="$ndays" '{n[$1]++; g[$1]+=$3; if (!seen[$1" "$2]++) days[$1]++}
        $3>0 && $4*512<0.02*$3 {o[$1]++; og[$1]+=$3}
        END {if (length(n)==0) printf "%-10s no audit files found\n", fs;
             for (w in n) printf "%-10s window %s  days %d/%d  user-node files %6d (%7.1f GB)  offline %6d (%7.1f GB)\n",
                                 fs, w, days[w], nd, n[w], g[w]/1e9, o[w], og[w]/1e9}'
  done
done
