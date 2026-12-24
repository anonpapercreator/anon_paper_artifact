# e18: checks of the e13 read shares (unregistered)

Requested by the internal review of December 23, 2026. `build.py` rebuilds the first-month lifecycles of the seven
e13 file systems with their read closes (deaths at ages up to 28 days equal the e13 parquet on every file system).
`analyse.py` reproduces the e13 pooled shares and intervals exactly (estimator E0) and adds:

- the bands 30 min to 6.5 h and 6.5 h to 1 day (6.5 h is the age threshold plus the 6-hour run interval);
- E1, a Horvitz-Thompson correction for deaths that the end of the window cuts off;
- E2, inferred deletions (inode reuse within 28 days) added, with the age taken as T_hi or T_lo;
- E3, an upper bound for read closes in audit files opened before the window, which were not extracted with reads.

Results: `results/reads_checks.csv`, `results/reads_checks.json`, `results/analyse.log`.

Pooled share read, files deleted within 30 minutes, by count: E0 0.46% (0.26 to 1.09), E1 0.46%, E2 0.36% to 0.37%,
E3 0.47%. Data deleted between 30 minutes and 6.5 hours, by volume: E0 1.05% (0.47 to 2.86).
