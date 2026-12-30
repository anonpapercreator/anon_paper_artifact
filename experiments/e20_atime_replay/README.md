# e20: replay with age measured from the access time (unregistered)

Requested by the second internal review (December 23, 2026). The production policy measures age from the access
time (paper Section 7.1), and a read sets a later access time. The e12/e17 replay measures age from creation.

`build.py` rebuilds the first-month (W1) lifecycles of the seven file systems with reads (A, D to I) exactly as e18
(checked against the e18 tables on every file system: row count, bytes, creation times and read counts) and saves the
time of each user read close that falls inside a lifecycle. `replay.py` replays three access-time variants against the
logged runs and against synthetic runs every 6 h and every 1 h (12 phases each):

- `create`: no access-time update (the e12 replay; reproduces e12's A value 3.6288 h by volume exactly);
- `strict`: every user read close sets the access time;
- `relatime`: the first read after creation sets it, and a later read only 24 h or more after the last update.

The facility's file systems use Storage Scale `-S relatime` (`mmlsfs all -S -Y` on the DMF admin node, December 23,
2026: every HSM file system). Rewrites after a read, which would also allow an update under relatime, are ignored, as
in assumption (A6).

Results (`results/e20_w1.json`, `results/e20_w1.log`), pooled over the seven file systems:

| Variant | Exposure, logged runs, h (volume) | (count) | Reduction 6 h / 1 h (volume) | (count) | Added writes % (volume) | (count) |
|---|---|---|---|---|---|---|
| create | 2.7705 | 2.7510 | 3.3398 | 3.3918 | 2.496 | 2.612 |
| relatime | 2.7940 | 2.7909 | 3.3176 | 3.3378 | 2.494 | 2.341 |
| strict | 2.8259 | 2.8129 | 3.3159 | 3.3217 | 2.494 | 2.343 |

Under relatime, exposure under the logged runs rises by 0.8% by volume (1.5% by count); if every read set the
access time, by 2.0% (2.3%). No selection falls after the end of the window, where reads are not observed.

Limits: read closes in audit files opened before the window were not extracted with reads (e18 E3 bounds them); reads
that end without a close are not recorded.

## Files that change after selection (build_tw.py, replay_tw.py, derived.py)

The library-server logs (e19) show that 6.9% of the data selected in the observation period, and 8.0% after the change, had
no completed copy of the selected version: every copy failed with 0x80C1000E (modification time mismatch). On A to I in the
first month, a later version of 95.5% of those bytes reached three copies; the later version's first copy completed a
mean of 14.1 h (median 7.5 h) after the failed version's first copy attempt. After the change (A, D to I), 96.2% reached
three copies, with the first copy 7.2 h (5.5 h) after the attempt (e19 `versions.py`, `results/ver_w1.tsv.gz`,
`results/ver_w3.tsv.gz`). On matching pools, see `pool7.py` below.

`build_tw.py` gives each first-month lifecycle of A to I its first and last close after writing (row order and values
checked against the e10 lifecycles). `replay_tw.py` replays with a run protecting a file only if the run is at or after
the file's first close after writing (`write1`, a lower bound on the effect) or its last one (`write`, an upper bound,
which also delays files rewritten after a completed copy). Check: the share of copied bytes whose close after writing
falls after the selecting logged run is 4.4% (first close) and 8.0% (last close), against 6.9% measured in the
library-server logs.

Pooled over A to I, by volume (`results/e20_tw_w1.json`, `results/derived.json`):

| Rule | Reduction 6 h / 1 h | Unprotected TB, 6 h / 1 h | Same, to first completed copy | Reduction to first copy | 6 h / 4 h | By count |
|---|---|---|---|---|---|---|
| create | 3.38 | 4.08 / 1.21 | 4.33 / 1.46 | 2.96 | 1.39 | 3.43 |
| write1 | 2.60 | 4.66 / 1.79 | 4.90 / 2.05 | 2.39 | 1.32 | 3.37 |
| write | 1.95 | 5.85 / 3.00 | 6.09 / 3.25 | 1.87 | 1.24 | 3.14 |

The first completed copy adds the measured 0.216 h (mean over the selected versions with three completed copies, first
month) times the fraction copied, assumed the same after hourly runs and also given to selections whose copies all
failed, so these columns are projections. Under the first-close and last-close rules, a file becomes due when it has
reached the age threshold and the chosen close has occurred; the next run after that selects it. Added archive writes stay 2.9% to 3.0% by volume.

`derived.py` also gives the audit-record counts (16.3 billion distinct records in all extractions; 8.64 billion for the
first month with its lookback; 3.08 billion for the second month; reducer 61,000 records per second per process) and the
bound prediction of the 4-hour change (1.364 against the model's 1.350).

## The change to 4-hour runs with the write rules (w3_write_rules.py) and matching pools (pool7.py)

`w3_write_rules.py` repeats the e15 replay of the post-change month (A, D to I; logged runs against the first-month
mean interval at 72 phases) with the three rules; rule `create` reproduces the registered realized reduction on every
file system. `pool7.py` recomputes the e19 copy times on A and D to I in both months (e19/analyse.py pooled the first
month over A to I, so its R_third_copy of 1.256 mixed pools; the paper now uses 1.21).

Pooled over A and D to I (`results/w3_write_rules.json`, `results/pool7.json`):

| Rule | Realized reduction at selection | To first completed copy | To third copy |
|---|---|---|---|
| create | 1.289 | 1.262 | 1.208 |
| write1 | 1.261 | 1.239 | 1.193 |
| write | 1.219 | 1.202 | 1.166 |

First month, A and D to I: selection to first copy 0.163 h, to third copy 0.442 h (days interval 0.328 to 0.552), no
completed copy of the selected version for 10.6% of the selected data; 97.7% of those bytes reached three copies in a
later version, a mean of 16.3 h after the first failed attempt. Post-change month: 0.189 h, 0.556 h (0.323 to 0.835),
8.0%, 96.2%, 9.2 h.

Storage Scale settings on the DMF admin node (read-only, December 23, 2026): `-S relatime` on every HSM file system,
`atimeDeferredSeconds 86400`.
