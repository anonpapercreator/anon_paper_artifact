# e17: test of (A3), intervals over trees and creation days, delay before copy

Unregistered analyses requested by the internal review (December 23, 2026). Results and their description:
`results/REPORT.md`; tables `results/block_bootstrap.csv`, `results/a3_tests.csv`, `results/copy_delay_tail.csv`;
full outputs `results/w1.json`, `results/w3.json`; checks `results/check_w1.log`, `results/check_w3.log`.

Run order (about 2 hours on 2 cores, 7 GB of memory):

    python3 build_w3.py CACHE                      # W3 lifecycles of A to I, as e15/evaluate.py builds them
    python3 analyse_w3.py results/w3.json CACHE    # e15 reproduction, A3 test, load test, bootstrap, tail (W3)
    python3 analyse_w1.py results/w1.json CACHE    # e10/e12 reproduction, A3 test, load test, bootstrap, tail (W1)
    python3 check_w1.py results/w1.json            # independent recomputation of selected values
    python3 check_w3.py results/w3.json CACHE

The W1 lifecycles are read from `../e10_multi_fs/results_completed` and the W3 lifecycles from `cache/e17`, both written
from the released data by `tools/lifecycle_release.py materialise`. The policy logs are the released copies in
`data/policy_log`, in UTC. The raw W3 extracts stay at the facility.
