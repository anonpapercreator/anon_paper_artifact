"""Table 4 (policies on A) from policy_frontier.csv: fraction copied and hours unprotected, by volume and count."""
import sys, json, pandas as pd
d = sys.argv[1]
F = pd.read_csv(f"{d}/policy_frontier.csv")
rows = {"Production": (6, .5), "Hourly runs": (1, .5), "Runs every 15 min": (.25, .5), "Fixed delay": (0, .5),
        "Copy at once": (0, 0), "Age 1 day": (6, 24), "Age 7 days": (6, 168)}
out = {}
for k, (p, a) in rows.items():
    out[k] = {}
    for w in ("bytes", "count"):
        r = F[(F.weight == w) & ((F.p_h - p).abs() < 1e-3) & ((F.a_h - a).abs() < 1e-3)]
        assert len(r) == 1, (k, w, len(r))
        out[k][w] = [float(r.C_frac.iloc[0]), float(r.V_h.iloc[0])]
print(json.dumps(out))
