"""Load reduced audit records (the TSV files that `hsmlife reduce` writes) for one observation window.

Each line: t_epoch event key size nlink ext prefix node_class excluded atime mtime (tab-separated, optionally
gzip-compressed). Only CREATE, WCLOSE, UNLINK and RENAME records inside [t0, t1) are kept, records from
archive-system nodes (node_class D) are dropped, and exact duplicates (all loaded fields equal) are removed,
keeping the first in file order. The rules are those of experiments/e10_multi_fs/pipeline.load.
"""
import glob, gzip, os
import numpy as np
import pandas as pd

COLS = "t ev key size nlink ext prefix node excl atime mtime".split()
EVC = {"CREATE": 0, "WCLOSE": 1, "UNLINK": 2, "RENAME": 3}


def _hex64(s):
    """16-digit hex strings -> uint64; missing or '-' -> 0."""
    s = s.fillna("0").astype(str).to_numpy()
    return np.fromiter((int(k, 16) if k not in ("-", "") else 0 for k in s), dtype=np.uint64, count=len(s))


def files_in(path):
    if os.path.isdir(path):
        fs = sorted(glob.glob(os.path.join(path, "*.tsv.gz")) + glob.glob(os.path.join(path, "*.tsv")))
    else:
        fs = [path]
    if not fs:
        raise FileNotFoundError(f"no .tsv or .tsv.gz files in {path}")
    return fs


def load(path, t0, t1, drop_archive_nodes=True):
    """Return (arrays, n_duplicates_dropped, n_files, n_records_read). arrays: t, ev, key, size, nlink, prefix."""
    A = {k: [] for k in ("t", "ev", "key", "size", "nlink", "prefix")}
    nrec = 0
    fs = files_in(path)
    for f in fs:
        op = gzip.open if f.endswith(".gz") else open
        with op(f, "rt") as fh:
            x = pd.read_csv(fh, sep="\t", header=None, names=COLS, usecols=["t", "ev", "key", "size", "nlink", "prefix", "node"],
                            dtype={"t": float, "ev": str, "key": str, "size": float, "nlink": float, "prefix": str, "node": str},
                            na_values=["", "-"], keep_default_na=False, quoting=3)
        nrec += len(x)
        w = (x.t >= t0) & (x.t < t1) & x.ev.isin(list(EVC))
        if drop_archive_nodes:
            w &= x.node.fillna("U") != "D"
        x = x[w]
        if not len(x):
            continue
        A["t"].append(x.t.to_numpy())
        A["ev"].append(x.ev.map(EVC).to_numpy().astype(np.int8))
        A["key"].append(_hex64(x.key)); A["prefix"].append(_hex64(x.prefix))
        A["size"].append(x["size"].to_numpy().astype(np.float64)); A["nlink"].append(x.nlink.to_numpy().astype(np.float32))
    A = {k: np.concatenate(v) if v else np.array([]) for k, v in A.items()}
    n0 = len(A["t"])
    if n0 == 0:
        raise ValueError("no records of CREATE, WCLOSE, UNLINK or RENAME in the window")
    o = np.lexsort((A["prefix"], np.nan_to_num(A["nlink"], nan=-1), np.nan_to_num(A["size"], nan=-1),
                    A["ev"], A["t"], A["key"]))
    same = np.ones(n0 - 1, dtype=bool)
    for k in ("key", "t", "ev", "size", "nlink", "prefix"):
        a = A[k][o]
        eq = a[1:] == a[:-1]
        if a.dtype.kind == "f":
            eq |= np.isnan(a[1:]) & np.isnan(a[:-1])
        same &= eq
    keep = np.ones(n0, dtype=bool); keep[o[1:][same]] = False
    A = {k: v[keep] for k, v in A.items()}
    return A, int(n0 - keep.sum()), len(fs), nrec
