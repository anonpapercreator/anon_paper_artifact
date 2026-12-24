# e17: test of (A3), intervals over trees and creation days, and the delay before copy

Unregistered analyses requested by the internal review of December 23, 2026. Code: `experiments/e17_a3_blocks`
(`build_w3.py`, `analyse_w1.py`, `analyse_w3.py`, `check_w1.py`, `check_w3.py`). W1 is August 28 to September 26, 2026
(completed with the 31-day lookback, file systems A to I). W3 is October 21 to November 19, 2026 (A, D to I pooled, as registered in e15).

## Reproduction of the published values

The W1 pooled exposure reduction from hourly runs (3.381) and the added archive writes (2.963%) equal `e10_multi_fs/results_completed/pooled_nine.json`.
With the same seed, the tree-only intervals (3.31 to 3.44 and 1.56% to 4.49%) equal the published intervals. The W3 replay, the model and the first ten
tree-only replicates per file system equal the e15 outputs to a relative difference below 1e-13. Two separate scripts (`check_w1.py`, `check_w3.py`,
pandas `merge_asof`, per-file weights) reproduce the pooled wait ratios, the W1 tree x day interval of the wait ratio and the delay percentiles to 1e-14.

## Intervals over directory trees and creation days

Each replicate weights a file by the multinomial count of its directory tree times the count of its creation day (Owen 2007, pigeonhole bootstrap).
The tree draws are those of e10 (seed 11) and e15 (seed 15). The day draws use seeds 1101 and 1501 (single days) and 1103 and 1503 (circular blocks of 3 days).
400 replicates each.

| Estimate | Point | Trees only | Trees x days | Trees x 3-day blocks |
|---|---|---|---|---|
| W1 pooled A-I: exposure reduction from hourly runs, by volume | 3.381 | 3.311 to 3.442 | 3.294 to 3.447 | 3.295 to 3.445 |
| W1 pooled A-I: added archive writes from hourly runs (%), by volume | 2.963 | 1.559 to 4.490 | 1.133 to 5.024 | 1.256 to 5.093 |
| W1 pooled A-I: exposure reduction from hourly runs, by count | 3.426 | 3.381 to 3.457 | 3.357 to 3.463 | 3.354 to 3.462 |
| W1 pooled A-I: added archive writes from hourly runs (%), by count | 1.649 | 0.862 to 2.749 | 0.713 to 3.525 | 0.741 to 3.293 |
| W1 pooled A-I: mean wait / E[P^2]/(2E[P]), by volume | 1.016 | 0.996 to 1.036 | 0.971 to 1.061 | 0.974 to 1.056 |
| W1 pooled A-I: mean wait / E[P^2]/(2E[P]), by count | 0.993 | 0.951 to 1.044 | 0.908 to 1.073 | 0.924 to 1.082 |
| W3 pooled A,D-I: realized reduction (H1), by volume | 1.289 | 1.222 to 1.341 | 1.177 to 1.388 | 1.179 to 1.378 |
| W3 pooled A,D-I: added archive writes (H2, %), by volume | 0.656 | 0.023 to 1.787 | -0.046 to 2.049 | -0.016 to 1.987 |
| W3 pooled A,D-I: V replay / model (H3), by volume | 1.047 | 1.009 to 1.100 | 0.975 to 1.142 | 0.982 to 1.151 |
| W3 pooled A,D-I: C replay / model (H3), by volume | 1.002 | 0.998 to 1.006 | 0.997 to 1.008 | 0.997 to 1.008 |
| W3 pooled A,D-I: mean wait / E[P^2]/(2E[P]), by volume | 1.055 | 1.006 to 1.115 | 0.969 to 1.178 | 0.975 to 1.191 |
| W3 pooled A,D-I: realized reduction (H1), by count | 1.175 | 0.991 to 1.387 | 0.850 to 1.458 | 0.842 to 1.469 |
| W3 pooled A,D-I: V replay / model (H3), by count | 1.150 | 0.975 to 1.368 | 0.926 to 1.595 | 0.920 to 1.607 |
| W3 pooled A,D-I: mean wait / E[P^2]/(2E[P]), by count | 1.163 | 0.939 to 1.432 | 0.874 to 1.682 | 0.875 to 1.718 |

The time blocks widen every interval. The W3 interval of the realized reduction (1.177 to 1.388) contains the registered prediction of 1.350. The W3 interval of
the ratio of V to the model (0.975 to 1.142) extends beyond 1.05, so H3 also fails with this bootstrap. The registered outcomes remain those of e15.

## Test of (A3)

Under (A3), the mean wait of a due byte for the next run equals E[P^2]/(2E[P]) of the logged intervals, so the ratio of the two is 1.
Pooled by volume, the ratio is 1.016 in W1 (trees x days: 0.971 to 1.061)
and 1.055 in W3 (0.969 to 1.178).
In W3 the ratio of the replayed exposure to the model by volume (1.047) is close to the wait ratio (1.055). When creation days are resampled, both intervals
contain 1. The largest wait ratio by volume on a single file system is on I in W3 (1.342).

For each file system and window, the length of an interval P_k was correlated (Spearman) with the records submitted at its start and with the bytes created in the
preceding interval. The null distribution comes from 1,000 circular shifts of the covariate series. Over 36 tests, |rho| is at most 0.184 and the smallest
Holm-adjusted p-value is 0.324 (W3, B, bytes created).

| Window | File system | Wait ratio, volume | Wait ratio, count | rho, records | rho, bytes created |
|---|---|---|---|---|---|
| W1 | D | 1.007 | 1.009 | 0.033 | -0.097 |
| W1 | F | 1.006 | 0.943 | -0.066 | 0.113 |
| W1 | E | 1.020 | 0.863 | 0.093 | 0.030 |
| W1 | G | 1.070 | 0.945 | 0.041 | 0.065 |
| W1 | A | 1.028 | 0.969 | -0.111 | -0.009 |
| W1 | I | 1.048 | 1.008 | -0.125 | -0.029 |
| W1 | H | 1.109 | 1.202 | -0.011 | -0.051 |
| W1 | B | 1.001 | 0.989 | -0.049 | -0.011 |
| W1 | C | 1.003 | 0.995 | -0.171 | -0.121 |
| W3 | A | 1.023 | 1.006 | 0.108 | 0.075 |
| W3 | D | 1.033 | 1.010 | 0.023 | 0.038 |
| W3 | E | 0.958 | 1.956 | 0.028 | -0.046 |
| W3 | F | 1.099 | 1.026 | 0.004 | 0.041 |
| W3 | G | 1.124 | 0.789 | 0.002 | 0.068 |
| W3 | H | 1.034 | 1.079 | -0.050 | 0.054 |
| W3 | I | 1.342 | 1.296 | -0.073 | 0.149 |
| W3 | B | 1.027 | 1.060 | 0.070 | 0.184 |
| W3 | C | 0.987 | 1.004 | 0.059 | 0.014 |

## Delay from creation to selection, and unprotected volume

Volume-weighted percentiles over copied data, with selection as the end of exposure (A4). The unprotected volume is the sum over files in each minute
from the second day of the window to the earliest birth cutoff.

| Schedule | p50 (h) | p95 (h) | p99 (h) | max (h) | Unprotected, mean (TB) | Unprotected, p95 (TB) |
|---|---|---|---|---|---|---|
| W1 logged runs, A-I | 3.74 | 6.44 | 6.69 | 9.87 | 4.31 | 13.01 |
| W1 hourly runs (60 phases), A-I | 1.00 | 1.45 | 1.49 | 1.50 | 1.22 | 3.66 |
| W3 logged runs, A,D-I | 2.71 | 4.55 | 7.58 | 13.94 | 1.61 | 5.36 |

## Limits

The windows have 30 days, so the day-level bootstrap captures dependence over days and not over weeks. The load test uses intervals between logged submissions,
because run durations exist only for 8.6 hours of polling. The delay ends at selection; the time to the tape write needs the DMF completion records.
