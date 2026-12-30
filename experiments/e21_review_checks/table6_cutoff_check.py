#!/usr/bin/env python3
"""Retrospective check of the Table 6 replay cutoff. No files are modified.

Run from the repository root. The script also accepts the root as an argument.
    python3 experiments/e21_review_checks/table6_cutoff_check.py

Use the artefact's Python environment. This check uses the seven primary file
systems and the original pipeline without the optional hard-link rule. It
retains e15's stored sums for the common population and replays only the files
that the e12 multi-file-system cutoff adds. The two endpoint calculations
bound the effect of incomplete follow-up under the study's lifecycle model.
They do not estimate sampling uncertainty or repeat the hypothesis tests.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pyarrow.parquet as pq


def check(root):
    study = root / "experiments" / "e15_interval_change_eval"
    sys.path.insert(0, str(study))
    from predict import A_THR, H, WINDOWS, runs_from_logs

    logs = sorted((root / "data" / "policy_log").glob("policy_log*.txt"))
    systems = "ADEFGHI"
    runs = {fs: runs_from_logs(logs, fs) for fs in systems}
    for window, folder, result in (("w3", "oct_nov", "results_eval"),
                                   ("w4", "nov_dec", "results_w4_eval")):
        start, end = WINDOWS[window]
        # Columns are selected bytes and byte-seconds until selection or deletion.
        logged, former, extra, early, late = np.zeros((5, 2))
        added = past = unresolved = 0
        print(f"\n{window.upper()}    files that e12 adds   beyond window*   censored*")
        for fs in systems:
            path = study / result
            info = json.loads((path / f"{fs}_outcomes.json").read_text())
            period = info["p_pre_h"] * H
            win = runs[fs][(runs[fs] >= start) & (runs[fs] < end)]
            cut7 = min(end - A_THR - 6.5 * H, win[-1] - A_THR)
            cut65 = min(end - A_THR - 6 * H, win[-1] - A_THR)
            if cut7 + A_THR + period > end:
                raise ValueError(f"Check former interval for {fs}")
            with np.load(path / f"{fs}_reps.npz") as z:
                logged += z["act_point"][1:3]
                former += z["cf_point"][1:3]

            data = root / "data" / "lifecycles" / folder / f"{fs}.parquet"
            table = pq.read_table(data, columns=["t_create_us", "life_hi_us", "bytes", "status"],
                                  filters=[("t_create_us", ">", int(cut7 * 1e6)),
                                           ("t_create_us", "<=", int(cut65 * 1e6))])
            tc = table["t_create_us"].to_numpy() / 1e6
            size = table["bytes"].to_numpy().astype(float)
            censored = table["status"].to_numpy() == 2
            death = np.where(censored, np.inf, tc + table["life_hi_us"].to_numpy() / 1e6)
            due = tc + A_THR
            hit = win[np.searchsorted(win, due)]
            extra += [size[hit < death].sum(), size @ (np.minimum(hit, death) - tc)]

            # Match evaluate.py's 72 offsets and its strict selection before death.
            # A censored file may disappear as soon as the window ends or survive
            # until the candidate run. Both cases give the same logged outcome.
            beyond = np.zeros(len(tc), dtype=bool)
            for offset in np.arange(72) * period / 72:
                grid = np.arange(start - 3 * period + offset, end + 3 * period, period)
                candidate = grid[np.searchsorted(grid, due)]
                beyond |= candidate > end
                for total, limit in ((early, np.where(censored, end, death)), (late, death)):
                    total += np.array([size[candidate < limit].sum(),
                                       size @ (np.minimum(candidate, limit) - tc)]) / 72
            n = np.count_nonzero(beyond & (size > 0))
            c = np.count_nonzero(beyond & (size > 0) & censored)
            print(f" {fs} {len(tc):20d} {n:19d} {c:12d}")
            added += len(tc)
            past += n
            unresolved += c
        print(f"all {added:20d} {past:19d} {unresolved:12d}")
        print("* Files of positive size for which at least one former run falls")
        print("  beyond the window. The last column counts the censored subset.")
        print("Pooled results by volume       wait ratio      net change (%)")
        reported = json.loads((study / result / "outcomes.json").read_text())["units"]["pooled"]["bytes"]
        for name, act, cf in (("e15, seven hours", logged, former),
                              ("e12, earliest deletion", logged + extra, former + early),
                              ("e12, survival to run", logged + extra, former + late)):
            ratio = cf[1] / act[1]
            change = 100 * (act[0] / cf[0] - 1)
            if name.startswith("e15"):
                np.testing.assert_allclose([ratio, change],
                                           [reported["R_real"], reported["dC_real_pct"]],
                                           rtol=1e-10, atol=1e-10)
            print(f"{name:27s} {ratio:13.9f} {change:18.9f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artefact", nargs="?", type=Path, default=Path.cwd())
    check(parser.parse_args().artefact.resolve())
