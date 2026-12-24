#!/usr/bin/env python3
"""e19 follow-up: what happened to file versions with no successful copy.
Reads the row-level extract of extract_ls.py (one row per PutFile request). Per object (mount, fileId, version):
first start, ok copy groups, first and last ok end, length, set of failure codes. For each version of a file with
no successful copy, finds the next version of the same file (by first start) with at least one successful copy and
reports the hours from the failed version's first start to that version's first and last successful copy, and its
number of copy groups. Output: a histogram (no paths, uids, gids or file IDs):
  mount, failed first-start hour (UTC epoch / 3600), main failure code, outcome, hours to first copy (floor),
  hours to last copy (floor), groups of the later version, objects, bytes of the failed version.
outcome: later3 (a later version has three groups), later12 (one or two), none (no later version copied in the log).
usage: versions.py IN.tsv.gz OUT.tsv.gz"""
import sys, gzip, datetime as dt, collections
inp, out = sys.argv[1:3]
ep = lambda s: dt.datetime.fromisoformat(s).timestamp()
O = {}
with gzip.open(inp, 'rt') as f:
    h = f.readline().rstrip('\n').split('\t'); ix = {c: i for i, c in enumerate(h)}
    for line in f:
        r = line.rstrip('\n').split('\t')
        if r[ix['fsType']] != 'gpfs': continue
        st = r[ix['status']]
        if st != 'ok' and st != 'pending' and not st.startswith('fail'): continue
        k = (r[ix['mount']], r[ix['fileId']], r[ix['version']])
        o = O.get(k)
        s = ep(r[ix['start']])
        if o is None:
            o = O[k] = [s, None, None, set(), int(r[ix['length']] or 0), collections.Counter()]
        o[0] = min(o[0], s)
        if st == 'ok' and r[ix['end']]:
            e = ep(r[ix['end']]); o[1] = e if o[1] is None else min(o[1], e); o[2] = e if o[2] is None else max(o[2], e)
            g = r[ix['volGrp']]; o[3].add('zw' if g.startswith('vg') else g)
        elif st.startswith('fail'):
            o[5][st] += 1
F = collections.defaultdict(list)
for (m, fid, v), o in O.items():
    F[(m, fid)].append(o)
del O
H = collections.Counter(); B = collections.Counter(); nfail = 0
for (m, fid), vs in F.items():
    if all(len(o[3]) > 0 for o in vs): continue
    vs.sort(key=lambda o: o[0])
    for i, o in enumerate(vs):
        if len(o[3]) > 0: continue
        nfail += 1
        code = o[5].most_common(1)[0][0] if o[5] else 'pending'
        nxt = next((x for x in vs[i + 1:] if len(x[3]) > 0), None)
        if nxt is None:
            key = (m, int(o[0] // 3600), code, 'none', '', '', 0)
        else:
            key = (m, int(o[0] // 3600), code, 'later3' if len(nxt[3]) == 3 else 'later12',
                   int((nxt[1] - o[0]) // 3600), int((nxt[2] - o[0]) // 3600), len(nxt[3]))
        H[key] += 1; B[key] += o[4]
with gzip.open(out, 'wt') as g:
    g.write('mount\tstart_hour\tcode\toutcome\th_to_first\th_to_last\tgroups_later\tobjects\tbytes\n')
    for k in sorted(H):
        g.write('\t'.join(map(str, k)) + f'\t{H[k]}\t{B[k]}\n')
print('files', len(F), 'failed versions', nfail, 'rows', len(H))
