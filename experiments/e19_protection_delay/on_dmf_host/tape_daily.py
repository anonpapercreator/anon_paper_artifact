#!/usr/bin/env python3
"""e19 follow-up: bytes written per day by successful copy requests (PutFile), from the row-level extract of
extract_ls.py. Output: one row per UTC day of completion, mount point ('' for packed objects), copy group (t1a, t1b,
zw) and kind (file or pack): copies, bytes moved, object bytes. No paths, uids, gids or file IDs are written.
usage: tape_daily.py IN.tsv.gz OUT.tsv.gz"""
import sys, gzip, datetime as dt, collections
inp, out = sys.argv[1:3]
N = collections.Counter(); BM = collections.Counter(); BL = collections.Counter()
with gzip.open(inp, 'rt') as f:
    h = f.readline().rstrip('\n').split('\t'); ix = {c: i for i, c in enumerate(h)}
    for line in f:
        r = line.rstrip('\n').split('\t')
        if r[ix['status']] != 'ok' or not r[ix['end']]: continue
        day = dt.datetime.fromisoformat(r[ix['end']]).astimezone(dt.timezone.utc).strftime('%Y-%m-%d')
        kind = 'file' if r[ix['fsType']] == 'gpfs' else 'pack'
        g = r[ix['volGrp']]; g = 'zw' if g.startswith('vg') else g
        k = (day, r[ix['mount']] if kind == 'file' else '', g, kind)
        N[k] += 1; BM[k] += int(r[ix['bytesMoved']] or 0); BL[k] += int(r[ix['length']] or 0)
with gzip.open(out, 'wt') as o:
    o.write('day\tmount\tgroup\tkind\tcopies\tbytes_moved\tbytes_length\n')
    for k in sorted(N):
        o.write('\t'.join(k) + f'\t{N[k]}\t{BM[k]}\t{BL[k]}\n')
print('rows', len(N))
