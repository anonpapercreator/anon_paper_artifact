"""Site settings. Read from a TOML file; every value has a default except the observation window.

Example (settings.toml):
    start = "2026-08-28"          # first UTC day of the observation window
    end = "2026-09-27"            # first UTC day after it
    age_threshold = "30m"         # the policy's age threshold a
    archive_node_pattern = "dmf"  # node names of the archive system (records left out of lifetimes)
    policy_log_pattern = '(?P<time>\\d{4}-\\d\\d-\\d\\d \\d\\d:\\d\\d:\\d\\d),\\d+ .*?[Pp]olicy (?P<fs>[A-Za-z0-9]+)_migrate_policy submitted'
    policy_log_utc_offset = "0h"  # local time of the policy log minus UTC
    prefix_depth = 2              # directory levels below the mount point that define a tree
    hard_links = false            # true: merge a hard link into the file it names (paper, Section 3.1)
"""
import re
from dataclasses import dataclass, field, fields

import pandas as pd

UNITS = {"s": 1.0, "m": 60.0, "min": 60.0, "h": 3600.0, "d": 86400.0, "w": 604800.0}

DEFAULT_POLICY_LOG_PATTERN = (r"(?P<time>\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*?[Pp]olicy '?(?P<fs>[A-Za-z0-9]+)"
                              r"_migrate_policy'? submitted (?:\d+|no) records")


def duration(x):
    """'30m', '6h', '1.5d', '90s' or a number of seconds -> seconds (float)."""
    if isinstance(x, (int, float)):
        return float(x)
    m = re.fullmatch(r"\s*([0-9]*\.?[0-9]+)\s*([a-z]*)\s*", str(x).lower())
    if not m or (m.group(2) or "s") not in UNITS:
        raise ValueError(f"not a duration: {x!r} (use s, m, h, d or w)")
    return float(m.group(1)) * UNITS[m.group(2) or "s"]


@dataclass
class Settings:
    start: str
    end: str
    age_threshold: float = 1800.0
    archive_node_pattern: str = "dmf"
    policy_log_pattern: str = DEFAULT_POLICY_LOG_PATTERN
    policy_log_utc_offset: float = 0.0
    prefix_depth: int = 2
    grid_step: float = 60.0
    hard_links: bool = False
    extra: dict = field(default_factory=dict)

    def __post_init__(self):
        self.age_threshold = duration(self.age_threshold)
        self.policy_log_utc_offset = duration(self.policy_log_utc_offset) if not str(self.policy_log_utc_offset).startswith("-") \
            else -duration(str(self.policy_log_utc_offset)[1:])
        self.grid_step = duration(self.grid_step)
        if self.t1 <= self.t0:
            raise ValueError("end must be after start")
        if self.t1 - self.t0 < 2 * 86400:
            raise ValueError("the observation window must be at least two days")
        re.compile(self.archive_node_pattern)
        p = re.compile(self.policy_log_pattern)
        if not {"time", "fs"} <= set(p.groupindex):
            raise ValueError("policy_log_pattern needs the named groups 'time' and 'fs'")

    @property
    def t0(self):
        return pd.Timestamp(self.start, tz="UTC").timestamp()

    @property
    def t1(self):
        return pd.Timestamp(self.end, tz="UTC").timestamp()

    @property
    def horizon(self):
        """Longest age that the window supports: one day less than its length."""
        return self.t1 - self.t0 - 86400.0

    @classmethod
    def from_toml(cls, path):
        try:
            import tomllib
        except ModuleNotFoundError:          # Python 3.10
            import tomli as tomllib
        with open(path, "rb") as f:
            d = tomllib.load(f)
        known = {f.name for f in fields(cls)} - {"extra"}
        unknown = set(d) - known
        if unknown:
            raise ValueError(f"unknown settings: {sorted(unknown)}")
        return cls(**d)
