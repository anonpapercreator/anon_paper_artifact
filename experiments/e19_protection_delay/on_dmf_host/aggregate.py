#!/usr/bin/env python3
"""e19: per-object protection times from extract_ls.py output, aggregated to a small histogram.
Object = (mount, fileId, version) for file copies (fsType gpfs), or the object key for packed objects (posix).
For each object: first PutFile start; end of its first successful copy; end of its last successful copy, and the
number of distinct copy groups (t1a, t1b, zerowatt) with a successful copy.
Output rows: kind, mount, first-start minute (UTC epoch / 60), minutes from first start to first copy, minutes to
last copy, number of groups, objects, bytes. No paths, uids, gids or file IDs are written.
usage: aggregate.py IN.tsv.gz OUT.tsv.gz"""
import sys, gzip, datetime as dt, collections
inp, out = sys.argv[1:3]
def ep(s):   # '2026-08-29 02:52:12.330991+00:00' -> epoch seconds
    return dt.datetime.fromisoformat(s).timestamp()
O = {}
with gzip.open(inp, 'rt') as f:
    h = f.readline().rstrip('\n').split('\t'); ix = {c: i for i, c in enumerate(h)}
    for line in f:
        r = line.rstrip('\n').split('\t')
        if r[ix['status']] != 'ok' and r[ix['status']] != 'pending' and not r[ix['status']].startswith('fail'): continue
        kind = 'file' if r[ix['fsType']] == 'gpfs' else 'pack'
        k = (r[ix['mount']], r[ix['fileId']], r[ix['version']]) if kind == 'file' else ('', r[ix['key']], '')
        g = r[ix['volGrp']]; g = 'zw' if g.startswith('vg') else g
        st = ep(r[ix['start']])
        o = O.get(k)
        if o is None:
            o = O[k] = [kind, st, None, None, set(), int(r[ix['length']] or 0)]
        o[1] = min(o[1], st)
        if r[ix['status']] == 'ok' and r[ix['end']]:
            e = ep(r[ix['end']])
            o[2] = e if o[2] is None else min(o[2], e); o[3] = e if o[3] is None else max(o[3], e); o[4].add(g)
H = collections.Counter(); B = collections.Counter()
for (mount, _, _), (kind, st, e1, e3, gs, ln) in O.items():
    m1 = '' if e1 is None else int((e1 - st) // 60); m3 = '' if e3 is None else int((e3 - st) // 60)
    key = (kind, mount, int(st // 60), m1, m3, len(gs))
    H[key] += 1; B[key] += ln
with gzip.open(out, 'wt') as o:
    o.write('kind\tmount\tstart_min\tmin_to_first\tmin_to_last\tngroups\tobjects\tbytes\n')
    for k in sorted(H, key=lambda x: (x[0], x[1], x[2])):
        o.write('\t'.join(map(str, k)) + f'\t{H[k]}\t{B[k]}\n')
print('objects', len(O), 'rows', len(H))
