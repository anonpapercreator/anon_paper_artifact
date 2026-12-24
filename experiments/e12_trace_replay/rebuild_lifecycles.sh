#!/bin/bash
# Rebuild the lifecycles of file systems B to I with the e10 pipeline (point estimates only).
# usage: rebuild_lifecycles.sh MULTI_FS_DIR OUT_DIR
#   MULTI_FS_DIR = the private data repository: lifetime_study/multi_fs ; OUT_DIR receives <FS>_lifecycles.parquet
set -u
SRC=$1; OUT=$2; PIPE=$(cd "$(dirname "$0")/../e10_multi_fs" && pwd)/pipeline.py
mkdir -p "$OUT"
for fs in B C D E F G H I; do
  FS=$(echo $fs | tr a-z A-Z); W=$(mktemp -d)
  tar -xf "$SRC/${fs}_audit_20260828_20260926.tar" -C "$W"
  (cd "$W" && sha256sum -c --quiet "$SRC/${fs}_manifest.sha256") || { echo "manifest check failed: $FS"; exit 1; }
  python3 -I "$PIPE" --in "$W" --fs "$FS" --out "$OUT" --reps 0
  rm -rf "$W"
done
