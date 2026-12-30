# Released data

## Lifecycle tables (`lifecycles/<period>/<L>.parquet`, zstd)

One row per file created in the period, sorted by creation time.

| Column | Type | Meaning |
|---|---|---|
| `t_create_us` | int64 | creation time (create record), UTC, microseconds since 1970-01-01 |
| `life_hi_us` | int64 | microseconds from creation to the recorded deletion (status 0), to the next create on the same inode (status 1), or to the end of the period (status 2) |
| `life_lo_us` | int64 | status 1: microseconds to the last recorded event of the file; otherwise equal to `life_hi_us` (`aug_sep` only) |
| `status` | int8 | 0 deletion recorded (unlink with link count 1), 1 deletion inferred from inode reuse, 2 present at the end of the period |
| `bytes` | int64 | largest size recorded |
| `tree` | int32 | second-level directory tree: rank of its keyed hash within this file |
| `first_write_us`, `last_write_us` | int64, nullable | first and last close after writing, microseconds after creation (`aug_sep`, A to I) |
| `n_read` | int32, nullable | user read closes between creation and the end of the lifecycle (`aug_sep`, A and D to I) |

Periods: `aug_sep` (August 28 to September 26, 2026, A to L), `oct_nov` (October 21 to November 19, 2026, A to I) and
`nov_dec` (November 20 to December 19, 2026, A to I; audit records to December 20 UTC, as in the registered evaluation).

Rule for hard links (paper Section 3.1): when a program adds a hard link to a file and then unlinks the first name,
the audit log shows a second create on the same inode. `aug_sep`, `oct_nov_links` and `nov_dec_links` treat that create as a new name
of the same file. `oct_nov` and `nov_dec` omit the rule, as in the registered evaluation of the change (Table 6), so that the
registered outcomes can be reproduced.

## Read tables (`reads/aug_sep/<L>.parquet`)

| Column | Type | Meaning |
|---|---|---|
| `row` | int32 | row of the lifecycle table |
| `offset_us` | int64 | time of a close after reading on a user node, microseconds after creation |

## Policy logs (`policy_log/`)

One line per policy submission: `<UTC time> Policy <L>_<kind>_policy submitted <N|no> records`. Host names, job
identifiers, file-system identifiers and policies not tied to one file system are removed.

Two kinds of policy appear. `<L>_migrate_policy` is the migration policy whose runs the analyses replay: it copies
the data of files older than 30 minutes (by access time) to archival media. `<L>_putm_policy` appears only in
`policy_log.txt` (July to September), where each file system ran it about every 73 hours, including runs that
submitted no records. `policy_log_20260930_20261221.txt` holds migration runs only. The policy runs `dmf put -m`, which updates the DMF database records of files
that already have archival copies (offline or dual-state files) and copies no file data (HPE, DMF 7 Administrator
Guide, part 007-6485-020, section "dmf put"). The analyses ignore it, as they ignore the 19 lines of `<L>_freespace_policy` (free-space management) in `policy_log.txt`. A run that submits no
records is often logged twice within a second, and the analyses count such a pair as one run. The migration policy of J
submitted no records in any of its 241 runs from July 28 to September 29 (115 of them in the observation period); it
first submitted records on October 21.

`tools/lifecycle_release.py` loads a lifecycle table with the column names used by the analysis code.
