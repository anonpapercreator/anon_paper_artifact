# E14: change of the migrate-policy interval in October 2026

Finding (December 21, 2026). The DMF policy log shows migrate runs about 6.2 hours apart from July 29 to
October 6, 2026, and about 4.2 hours apart from October 20 to December 21, 2026, on all 17 file systems.
The policy document read on December 8, 2026 runs every migrate policy `every 4 hours`.

- July 29 to September 29: 4,012 intervals, median 6.24 h (as in the paper).
- October 20 06:00 to December 21: 6,021 intervals, median 4.18 h, mean 4.24 h, 5th to 95th
  percentile 4.06 to 4.50 h, maximum 13.5 h. A (A): 354 intervals, mean 4.24 h,
  mean wait E[P^2]/(2E[P]) = 2.15 h.
- Weekly submission counts after October 20 (about 680) match 17 policies at 4.18 h (683), so the log is
  complete from October 20. The last 6-hour interval is on October 6 (A 08:49, 6.37 h); the first
  4-hour intervals are on October 20 between 05:26 and 06:47 on every file system.
- No submission lines exist for October 1 to 5 and October 7 to 18. The first A submissions after the
  two gaps are small (61,032 records after 138 h; 859 after 303 h), compared with about 175,000 files
  created per day on A, so the runs probably continued and the log lines are missing. The change date is
  therefore known only to lie between October 6 and October 20.

Files: `intervals.py`, `weekly.txt` (output). Inputs are in the private data repository (private, raw).

## Engine cycles after the change (December 23, 2026)

Same definition as `e09_policy_log/plog.py` (submissions of all file systems clustered with gaps under 90 minutes;
cycles with at least 16 submissions). Before the change (July 29 to September 29): 218 cycles, median span 58.6 min,
90th percentile 125.0 min (reproduces e09). From October 20 to December 21: 331 cycles, median 60.5 min, 90th
percentile 110.3 min. Facility staff (a member of the facility's staff, December 23, 2026): Spark runs one migration policy at a time, a
configuration setting; the tape libraries can write for several file systems at once.
