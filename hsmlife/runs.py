"""Policy-run times from a policy log.

Each matching line gives one run of one file system's migration policy. The pattern is a regular expression with
the named groups 'time' (a timestamp that pandas can parse) and 'fs' (the file-system name); the default matches
DMF 7 policy-log lines such as
    2026-09-01 06:12:01,123 Policy A_migrate_policy submitted 1234 records
Times are converted to UTC epoch seconds by subtracting utc_offset (seconds), the local time of the log minus UTC.
Repeated lines for the same run (same file system and time) count once.
"""
import re
import numpy as np
import pandas as pd


def from_log(paths, pattern, utc_offset=0.0):
    rx = re.compile(pattern)
    runs = {}
    for p in [paths] if isinstance(paths, str) else paths:
        with open(p, errors="replace") as fh:
            for line in fh:
                m = rx.search(line)
                if m:
                    runs.setdefault(m.group("fs").upper(), set()).add(m.group("time"))
    out = {}
    for fs, ts in runs.items():
        t = (pd.to_datetime(pd.Series(sorted(ts))) - pd.Timestamp("1970-01-01")) / pd.Timedelta(seconds=1)
        out[fs] = np.unique(t.to_numpy() - utc_offset)
    return out
