#!/bin/bash
# Replay on the completed first month (28 Aug to 26 Sep with the 31-day lookback). A uses the e10 lifecycles,
# which reproduce the e08 lifecycles on the uncompleted input (e10 README).
R=../e10_multi_fs/results_completed; LOG=data/policy_log/policy_log.txt
python3 -I replay_multi.py $LOG e12_replay_all_completed.json A=$R/A_lifecycles.parquet B=$R/B_lifecycles.parquet \
  C=$R/C_lifecycles.parquet D=$R/D_lifecycles.parquet E=$R/E_lifecycles.parquet F=$R/F_lifecycles.parquet \
  G=$R/G_lifecycles.parquet H=$R/H_lifecycles.parquet I=$R/I_lifecycles.parquet > e12_replay_all_completed.log 2>&1
