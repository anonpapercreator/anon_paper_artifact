# Production extraction tools

Reduce IBM Storage Scale file audit logs to de-identified file-lifetime records.
The reducer writes the tab-separated columns that the lifetime pipeline
(`experiments/e10_multi_fs/pipeline.py`) and the reads analysis
(`experiments/e13_lifecycle_classes`) read:

    t_epoch  event  key  size  nlink  ext  prefix  node_class  excluded  atime  mtime

| Tool | Source | Status |
|---|---|---|
| `extract_audit.py` | IBM Storage Scale file audit logs (JSON) | Used for all results in the paper: 12 production file systems, two months. |

Other files: `run_multi_fs.sh` drives `extract_audit.py` over several file
systems; `offline_user_logs.sh` lists audit logs whose data an HSM has released
(reading them would recall them from tape); `check_reads_extract.py` checks that
an extract with reads contains every record of an earlier extract without reads.
