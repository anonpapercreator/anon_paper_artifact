#!/usr/bin/env python3
"""
check_reads_extract.py -- verify a --reads re-extraction against an earlier extract.

For every day file in OLD_DIR, the file of the same name in NEW_DIR, with its RCLOSE
records removed, must equal the old file record for record and in the same order.
Records appended to an audit file after the earlier extraction ran can appear in the
middle of a day file, because a day file concatenates several audit files and an audit
file of a quiet node can stay open for weeks. Such records are accepted wherever they
appear if every one of them is timed at or after --cutoff (epoch s). The old records
must still appear in the same order with nothing missing. Anything else is reported as
a mismatch, with the first differing old and new records.

Standard library only (Python >= 3.6). Reads gzip TSV files written by extract_audit.py
(column 1 t_epoch, column 2 event).

  python3 check_reads_extract.py OLD_DIR NEW_DIR --cutoff 1759230000
"""
import argparse, glob, gzip, os, sys


def lines(path):
    with gzip.open(path, "rt") as fh:
        for ln in fh:
            yield ln.rstrip("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old_dir")
    ap.add_argument("new_dir")
    ap.add_argument("--cutoff", type=float, required=True,
                    help="epoch s; records after the old extract may only be timed at or after this")
    a = ap.parse_args()

    olds = sorted(glob.glob(os.path.join(a.old_dir, "*.tsv.gz")))
    news = {os.path.basename(p) for p in glob.glob(os.path.join(a.new_dir, "*.tsv.gz"))}
    bad = 0
    tot = {"old": 0, "same": 0, "rclose": 0, "inserted": 0}
    for p in olds:
        name = os.path.basename(p)
        if name not in news:
            print("MISSING  %s" % name); bad += 1; continue
        news.discard(name)
        it_old = lines(p)
        n_old = n_same = n_rc = n_app = 0
        status = "OK"
        min_app = None
        pending_old = next(it_old, None)
        for ln in lines(os.path.join(a.new_dir, name)):
            f = ln.split("\t", 2)
            if len(f) > 1 and f[1] == "RCLOSE":
                n_rc += 1; continue
            if pending_old is not None and ln == pending_old:
                n_same += 1; pending_old = next(it_old, None); continue
            # not the next old record: accepted only as a record written after the old extract
            t = float(f[0])
            if t < a.cutoff:
                status = ("MISMATCH at old record %d: old [%s] new [%s]"
                          % (n_same + 1, (pending_old or "")[:60], ln[:60]))
                break
            n_app += 1
            min_app = t if min_app is None else min(min_app, t)
        if status == "OK" and pending_old is not None:
            status = "NEW FILE SHORTER THAN OLD"
        n_old = n_same + (0 if pending_old is None else 1 + sum(1 for _ in it_old))
        tot["old"] += n_old; tot["same"] += n_same; tot["rclose"] += n_rc; tot["inserted"] += n_app
        if status != "OK":
            bad += 1
        extra = "" if not n_app else "  inserted %d (earliest t=%.0f)" % (n_app, min_app)
        print("%-8s %s  old %d  matched %d  rclose %d%s" % ("OK" if status == "OK" else "FAIL",
              name, n_old, n_same, n_rc, extra) + ("" if status == "OK" else "  " + status))
    for name in sorted(news):
        print("EXTRA    %s (no file of that name in the old extract)" % name)
    print("TOTAL old %d matched %d rclose %d inserted %d; files failing %d, extra files %d"
          % (tot["old"], tot["same"], tot["rclose"], tot["inserted"], bad, len(news)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
