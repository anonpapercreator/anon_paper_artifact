# e19 scripts run on the DMF admin node (admin-node-2, the authors' account, December 23, 2026)

`extract_ls.py` reads the archived DMF 7.11 library-server logs (`/dmf/spool/archive/admin-node-{1,2}/ls.*.log-*.gz`)
and writes one row per tape-copy request (PutFile): start and end times, status, mount point, DMF file ID, version,
length, bytes moved, volume group and object key. It never writes paths, uids or gids, which the logs contain. It stops
if free space on `/` would fall below 150 GB or its output would exceed 5 GB. It ran under `nice -n 19 ionice -c3`.

`aggregate.py` reduces that output to a histogram per file system and minute of the first copy start, with the minutes
to the first and to the last successful copy and the number of copy groups (tape copy 1 `t1a`, tape copy 2 `t1b`,
ZeroWatt `vgN_j0x`). Only the aggregates (`agg_full_w1.tsv.gz`, `agg_full_w3.tsv.gz`) left the host. The row-level
extracts stay on the host, because DMF file IDs could be linked back to paths there.

`run_full.sh` ran both for W1 (log days August 25 to September 29, 2026) and W3 (October 18 to November 22, 2026).

The library server that writes `t1b` ran on the second admin node until September 14, 2026 and on the first afterwards, so the scripts read
the archives of both hosts. Request completions without a logged start are recall (GetFile) completions, because the
extraction keeps only PutFile starts (checked on one day: 102,442 PutFile starts, all matched).

The versions here are the ones that produced the results. After the run, `extract_ls.py` gained an optional list of
library-server ids and `aggregate.py` accepted several inputs (checked: duplicate input rows leave the aggregate
unchanged); neither change was used for the results.

Check of objects with fewer than three successful copies (run on the host): on I in W3, 41 objects of 17.25 TB had
every copy attempt fail with 0x80C1000E (file modification time mismatch); on F in W1, 204 objects of 24.11 TB.
These are large files modified after selection, which DMF copies later as new versions.
