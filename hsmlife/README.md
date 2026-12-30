# hsmlife: file lifetimes and migration timing for your own HSM file systems

`hsmlife` measures how long new files live on an HSM file system and evaluates the timing of a migration policy
(age threshold `a`, run interval `p`): the fraction of written data that the policy copies to archive, and the
exposure, the mean time that written data spends without an archival copy. It is the code behind the paper's
results, packaged so that another site can run it on its own records.

## Install

```
pip install .            # from the repository root; Python 3.10 or later
hsmlife --help
```

The package needs numpy, pandas and pyarrow (and tomli on Python 3.10). The reducer (`hsmlife reduce`) uses only
the Python standard library, so it can also run as a single file (`hsmlife/reduce_audit.py`) on a storage server
that has no scientific Python.

## Try it first

```
hsmlife example --out example_run
```

This writes synthetic Storage Scale audit logs with a known survival curve (Poisson arrivals, 60% of files
deleted after an exponential lifetime with a mean of 2 hours), a DMF-style policy log and a settings file, and
runs every stage. `example_run/summary.json` compares the estimated survival curve, the closed forms and the
replay with the values from the true curve. It takes a few seconds.

## Run it on your site

1. **Settings.** Write `settings.toml`:
   ```
   start = "2026-08-28"           # first UTC day of the observation window
   end = "2026-09-27"             # first UTC day after it (30 days)
   age_threshold = "30m"          # your policy's age threshold
   archive_node_pattern = "dmf"   # regular expression for the node names of your archive system
   policy_log_utc_offset = "0h"   # local time of your policy log minus UTC
   # policy_log_pattern = '...'   # a regular expression with named groups 'time' and 'fs' (default: DMF 7)
   ```
2. **Reduce the audit logs** on a machine that can read them (paths, user ids and node names are replaced by
   keyed hashes before anything is written; keep the key file on that machine):
   ```
   hsmlife reduce --audit-dir /path/to/.audit_log/FS_audit --fs FSNAME --start 2026-08-20 --end 2026-09-26 \
       --key-file ~/.audit_hash_key --archive-node-pattern dmf --out records/FS.tsv.gz
   ```
   Start a few days before the window: Storage Scale stores each audit file under the day on which it was opened,
   so records of the window can lie in older files. The reducer never reads an audit file whose data has been
   released to tape.
3. **Lifecycles:** `hsmlife lifecycles --settings settings.toml --records records --out FS.parquet`.
   Add `--hard-links` (or `hard_links = true` in the settings) to apply the paper's rule for hard links
   (Section 3.1): a second name of a file that is still alive is merged into that file instead of being counted as
   a new file. Without the rule, the second name's bytes are counted twice. The paper's registered analysis of the
   first post-change month used the default (off); its Section 8 reports both variants.
4. **Survival curves:** `hsmlife survival --settings settings.toml --lifecycles FS.parquet --out FS_survival.csv`
5. **Evaluate policies in closed form:** `hsmlife evaluate --settings settings.toml --lifecycles FS.parquet --p 6h --p 1h`
   prints, for each run interval, the fraction copied and the exposure by volume and by count, and the bound
   `a + p/2` (Section 5 of the paper).
   `survival`, `evaluate` and `replay` also read the released tables in `data/lifecycles/` directly, for example
   `hsmlife evaluate --settings settings.toml --lifecycles data/lifecycles/aug_sep/A.parquet --p 6h --p 1h`.
6. **Check against your logged runs:** `hsmlife replay --settings settings.toml --lifecycles FS.parquet
   --policy-log policy.log --fs FSNAME --p 1h` replays the logged runs, and runs every 1 h averaged over phases,
   on the recorded lifecycles, and prints the model's values for the same intervals.

## What each stage assumes

- A lifecycle starts at a CREATE record inside the window. A deletion is an UNLINK with link count 1; a file
  that disappears without one is detected when its inode is reused and is then dated between its last record and
  the reuse. Deletions that leave neither are counted as survivals, so deleted data is underestimated.
- The model and the bound assume that new files become due at random points of the run schedule (assumption A3
  of the paper). A run log gives only the lengths of the intervals. If a job writes files at a fixed time before
  each run, the mean wait can be much shorter or much longer than the bound. Check A3 with a sample of creation
  times: compare `hsmlife replay`'s logged result with the model.
- `hsmlife survival` gives Kaplan-Meier curves without intervals. The paper's 95% intervals come from a cluster
  bootstrap over second-level directory trees, implemented in the experiment scripts
  (`experiments/e08_production_lifetimes/waste_ci.py`, `experiments/e10_multi_fs/pipeline.py` and `pooled.py`,
  `experiments/e15_interval_change_eval/predict.py` and `evaluate.py`), not in this package.
- Run intervals shorter than ten steps of the survival grid (`grid_step`, default 60 s) give inaccurate closed
  forms; `hsmlife evaluate` warns about them.
- A file counts as protected when the run that selects it takes place (A4). Measure the time to a completed
  copy from your archive system's logs.

## Tests

`python3 -m pytest tests/test_hsmlife.py tools/production_extract` runs the tests of every stage, a comparison
with the scripts that produced the paper's results, the end-to-end example, and, when the released data are
present, a check that the package reproduces Table 4 of the paper for file system A.
