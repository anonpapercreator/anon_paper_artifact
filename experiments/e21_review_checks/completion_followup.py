"""e21: follow-up and time origins of the completion analysis (Section 8, protection at completed copies).

For A and D to I in the observation period (W1) and the first post-change month (W3), from the library-server
aggregates of e19:
  - the mean time from selection to the first copy request (byte-weighted), for selected versions with a completed
    copy and for those whose copies all failed. For a later version, failed_copies.py measures T from the failed
    version's first request, so this queue time is left out of T for those data;
  - the mean T of failed_copies.py with that queue time added to the later versions, and the difference;
  - the share of selected data with no completed copy of any version, and the follow-up that the logs give it:
    hours from the end of its first-request hour to the end of the last log day read (run_full.sh: September 29
    and November 22, 2026, local days at UTC+10), minimum, byte-weighted mean and maximum.

usage: python3 experiments/e21_review_checks/completion_followup.py OUT_JSON      (from the repository root)
"""
import importlib, json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(EXP, 'e19_protection_delay')); an = importlib.import_module('analyse')
U = os.path.join(EXP, 'e19_protection_delay', 'results'); POOL7 = list('ADEFGHI')
LOG_END = {'W1': pd.Timestamp('2026-09-29 14:00').timestamp(), 'W3': pd.Timestamp('2026-11-22 14:00').timestamp()}
res = {}
for w, agg, ver in (('W1', 'agg_full_w1.tsv.gz', 'ver_w1.tsv.gz'), ('W3', 'agg_full_w3.tsv.gz', 'ver_w3.tsv.gz')):
    F, _ = an.load(os.path.join(U, agg), w); F = F[F.lab.isin(POOL7)]; t0, t1 = an.WIN[w]
    ok = F.ngroups > 0; sel = float(F.bytes.sum()); good = float(F.bytes[ok].sum())
    d1 = float(np.average(F.d1_h[ok], weights=F.bytes[ok]))
    V = pd.read_csv(os.path.join(U, ver), sep='\t', dtype={'mount': str})
    V['lab'] = V.mount.str.replace('/gpfs/', '', regex=False).str.upper().map(an.LAB)
    V = V[V.lab.isin(POOL7) & (V.start_hour * 3600 >= t0) & (V.start_hour * 3600 < t1)]
    later = V[V.outcome != 'none']; none = V[V.outcome == 'none']; Lb = float(later.bytes.sum())
    tl = float(np.average(later.h_to_first.astype(float) + .5, weights=later.bytes))
    q_ok = float(np.average(F.q_h[ok], weights=F.bytes[ok])); q_fail = float(np.average(F.q_h[~ok], weights=F.bytes[~ok]))
    T = (d1 * good + tl * Lb) / (good + Lb); Tq = (d1 * good + (tl + q_fail) * Lb) / (good + Lb)
    fu = (LOG_END[w] - (none.start_hour * 3600 + 3600)) / 3600.0
    res[w] = {'window_utc': [str(pd.Timestamp(t0, unit='s')), str(pd.Timestamp(t1, unit='s'))],
              'last_log_day_end_utc': str(pd.Timestamp(LOG_END[w], unit='s')),
              'queue_to_first_request_h': {'completed_selected_version': q_ok, 'failed_selected_version': q_fail},
              'T_mean_h': T, 'T_mean_with_failed_queue_h': Tq, 'difference_h': Tq - T,
              'share_no_completed_copy_any_version': float(none.bytes.sum()) / sel,
              'followup_of_those_h': {'min': float(fu.min()), 'byte_weighted_mean': float(np.average(fu, weights=none.bytes)),
                                      'max': float(fu.max())}}
json.dump(res, open(sys.argv[1], 'w'), indent=1); print(json.dumps(res, indent=1))
