#!/usr/bin/env python3
"""e19: one row per tape copy request (PutFile) from the archived DMF library-server logs.
Read-only on the logs. Writes one gzip TSV. Paths, uids and gids are never written.
usage: extract_ls.py FIRST_DAY LAST_DAY OUT.tsv.gz   (days YYYY-MM-DD, local log days, inclusive)
A day's log is in the archive file dated the following day (rotation at 00:01)."""
import sys, os, gzip, glob, json, shutil, datetime as dt
ARCHS = ['/dmf/spool/archive/admin-node-1', '/dmf/spool/archive/admin-node-2']   # library servers run on either host
MIN_FREE = 150e9      # stop if the root file system would have less than 150 GB free
MAX_OUT = 5e9         # stop if the output exceeds 5 GB
d0, d1, out = dt.date.fromisoformat(sys.argv[1]), dt.date.fromisoformat(sys.argv[2]), sys.argv[3]
days = [(d0 + dt.timedelta(n + 1)).strftime('%Y%m%d') for n in range((d1 - d0).days + 1)]
ids = sorted({os.path.basename(p).split('.')[1] for A in ARCHS for p in glob.glob(f'{A}/ls.*.log-*.gz')})
def guard():
    if shutil.disk_usage('/').free < MIN_FREE: sys.exit('stop: free space on / below 150 GB')
    if os.path.exists(out) and os.path.getsize(out) > MAX_OUT: sys.exit('stop: output above 5 GB')
cols = ['ls', 'start', 'end', 'status', 'mount', 'fileId', 'version', 'length', 'bytesMoved', 'volGrp', 'jobId', 'fsType', 'key', 'objectId', 'packId']
n_rows = 0; n_orphan = 0
with gzip.open(out, 'wt', compresslevel=6) as o:
    o.write('\t'.join(cols) + '\n')
    for lid in ids:
        pend = {}; nfile = 0
        for f in [f'{A}/ls.{lid}.log-{day}.gz' for day in days for A in ARCHS]:
            if not os.path.exists(f): continue
            guard(); nfile += 1
            with gzip.open(f, 'rt', errors='replace') as g:
                for line in g:
                    if 'Request Started' in line:
                        if '"PutFile"' not in line: continue
                        ts = line[:32]; j = line.split('JobId=', 1)[1].split(',', 1)[0]
                        r = json.loads(line.split('request=', 1)[1])
                        pend[j] = (ts, r.get('mountPoint', ''), r.get('fileId', ''), str(r.get('version', '')),
                                   str(r.get('length', '')), r.get('volGrp', ''), r.get('fsType', ''), r.get('key', ''),
                                   str(r.get('objectId', '')), str(r.get('packId', '')))
                    elif 'Request Completed' in line or 'Request Failed' in line:
                        j = line.split('JobId=', 1)[1].split(',', 1)[0]
                        s = pend.pop(j, None)
                        if s is None: n_orphan += 1; continue
                        try: resp = json.loads(line.split('response=', 1)[1])
                        except Exception: resp = {}
                        st = 'ok' if 'Request Completed' in line else 'fail:' + line.split('ERROR', 1)[1].split()[0]
                        o.write('\t'.join([lid[:8], s[0], line[:32], st, s[1], s[2], s[3], s[4],
                                           str(resp.get('bytesMoved', '')), s[5] or resp.get('volGrp', ''), j] + list(s[6:])) + '\n')
                        n_rows += 1
        for j, s in pend.items():
            o.write('\t'.join([lid[:8], s[0], '', 'pending', s[1], s[2], s[3], s[4], '', s[5], j] + list(s[6:])) + '\n'); n_rows += 1
        print(lid[:8], 'files', nfile, 'rows so far', n_rows, 'completions without a start', n_orphan, flush=True)
print('done', out, os.path.getsize(out), 'bytes; free on /', shutil.disk_usage('/').free // 10**9, 'GB')
