"""Audit records read across all four extractions (W1 with lookback, W2, W3 with lookback, W4).
W1 to W3 totals come from e20_atime_replay/results/derived.json. W4 totals are summed from the
per-file reducer logs of the W4 extraction (<fs>/<fs>_<day>_<dir>.log, first line:
'files N, records read R, kept K, ..., elapsed E s'). Usage: record_counts.py <w4 dir> <out.json> <out.csv>"""
import sys, re, glob, os, json
w4, out_json, out_csv = sys.argv[1:4]
here = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(here, '..', 'e20_atime_replay', 'results', 'derived.json')))['audit_records']
rows = []
for f in sorted(glob.glob(os.path.join(w4, '*', '*.log'))):
    m = re.search(r'files (\d+), records read (\d+), kept (\d+).*elapsed (\d+)', open(f).readline())
    fs, day, tag = os.path.basename(f)[:-4].split('_')
    rows.append((fs, day, tag, int(m[1]), int(m[2]), int(m[3]), int(m[4])))
with open(out_csv, 'w') as o:
    o.write('fs,day,dir,files,read,kept,elapsed\n')
    for r in rows: o.write(','.join(map(str, r)) + '\n')
R = sum(r[4] for r in rows); K = sum(r[5] for r in rows); E = sum(r[6] for r in rows)
# W1 to W3, with duplicates, from the e20 summary of the extraction logs
read123 = sum(d['by_extraction_B'].values()) * 1e9
kept123 = d['kept_share'] * read123
elapsed123 = read123 / d['records_per_s_per_process']
res = {'w4_read_B': R / 1e9, 'w4_kept_share': K / R, 'w4_files': sum(r[3] for r in rows),
       'all_distinct_B': d['all_distinct_B'] + R / 1e9,   # W4 directories do not overlap W1 to W3
       'records_per_s_per_process': (read123 + R) / (elapsed123 + E),
       'kept_share': (kept123 + K) / (read123 + R)}
json.dump(res, open(out_json, 'w'), indent=1); print(res)
