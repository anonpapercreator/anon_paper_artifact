# e13: reads during the life of short-lived files. Analysis plan

Written 20 December 2026, before any read-close (RCLOSE) record has been analysed.
Purpose: describe what happens to files that are deleted within 28 days of creation,
for the paper (answer to the question whether short-lived data is used before deletion).

## Data
- Reduced audit extracts made with `extract_audit.py --reads` (d511ee1) and
  `run_multi_fs.sh` with `EXTRA_ARGS=--reads` (04c8295), first window
  2026-08-28 to 2026-09-26 UTC, same hash key as the multi_fs extracts.
- Each extract must first pass `check_reads_extract.py` (441ee22) against the multi_fs
  extract of the same file system. A passed on 20 December 2026.
- File systems: A A, D D, E E, F F, G G, H H, I I.
  B B and C C are included only if their released logs are recalled and extracted.

## Lifecycles
- Lifecycles are built exactly as in e10 `pipeline.py` from the non-RCLOSE records:
  window-born files, death = UNLINK with link count 1, inode reuse as interval-censored,
  right censoring at the window end. The lifecycle set must equal the e10 set.
- A read close belongs to a lifecycle if it has the lifecycle's key, node class U and a
  time t with birth < t < end, where end is the death time, the start of the reuse
  interval, or the censoring time.

## Classes (primary, exhaustive and exclusive)
For each lifecycle that ends in an observed death at age d <= 28 days:
- R0, deleted unread: no read close during the life.
- R1, read then deleted: at least one read close during the life.

## Secondary measures (descriptive)
- Number of read closes per R1 file: 1, 2 to 9, 10 or more.
- Time from birth to the first read close; time from the last read close to deletion.
- Rewritten after a read: any WCLOSE later than the first read close.
- Read before copy: a read close at age below a + P, with a = 30 min and P = the logged
  run interval. Reported for all lifecycles, as a measure of how often a read resets the
  access time before the production policy would copy the file (assumption A5).

## Strata and weights
- Deletion age: below 30 min (deleted before the production copy point), 30 min to 1 day,
  1 to 28 days.
- Every share is reported by count and by bytes (maximum size during the life), per
  file system and pooled over the file systems analysed.
- File type class (extension) and the five largest directory trees by deleted bytes are
  reported for R0 and R1 separately.

## Uncertainty
- 95% intervals from a cluster bootstrap over directory trees (depth-2 prefixes),
  400 replicates, seed 13, as in e08 and e10. Pooled intervals resample (file system,
  tree) clusters.

## Known limits, stated in advance
- A read is a close with bytes read > 0 and bytes written = 0. A read and write in the
  same open counts as a write. Reads through memory mapping that close without a read
  count are missed. R0 is therefore an upper bound.
- Reads by any user-node process count, including system tools such as backup or
  antivirus scans, if any run on user nodes. DMF-node logs are excluded, so DMF's reads
  for copying to tape do not count.
- Reads are seen only for files born and read inside the window, so the classes apply to
  deaths observed in the window.

No result from this plan will be reported selectively. Any change to the plan after the
data are examined will be recorded below with its date and reason.

## Amendments

- 2026-12-21 (amendment 1, after the A results were seen): added two sensitivity
  analyses to the pooled results, because on A one directory tree held 62% of the
  deleted bytes. (a) Shares after removing the 1, 5 and 10 trees with the most deleted
  bytes, as in the e08 and e10 concentration checks. (b) Shares with each file system
  left out in turn. The primary estimates and intervals are unchanged. The loader was
  also changed to keep extensions only for CREATE records, to fit D in memory;
  the A output is identical to the first version in every field.

## Note (December 23, 2026): unregistered checks in e18

After the e13 results were reported, `experiments/e18_reads_checks` added analyses that this plan did not register:
the bands 30 minutes to 6.5 hours and 6.5 hours to 1 day, a correction for deaths cut off by the end of the window,
the inclusion of deletions inferred from inode reuse, and a bound for read closes in audit files opened before the
window. They change no result of this plan.
