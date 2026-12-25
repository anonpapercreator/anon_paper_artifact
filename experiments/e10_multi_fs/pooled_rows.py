"""Pooled rows of Table 5 (tab:allfs): files, TB, deleted share, reduction, added writes, copied-then-deleted, model and log copies.
usage: python3 pooled_rows.py RESULTS_DIR POOLED_JSON FS... ; the intervals are those of POOLED_JSON (trees only)."""
import sys, json
R, PJ, FS = sys.argv[1], sys.argv[2], sys.argv[3:]
pred = {}
for line in open(f'{R}/pred_fs.log'):
    if line.split(' ')[0] in FS and '{' in line:
        k = line.split(' ')[0]; pred[k] = eval(line[line.index('{'):])
N = TB = D = 0
for f in FS:
    j = json.load(open(f'{R}/{f}_results.json'))
    N += j['lifecycles']; TB += j['TB_written']; D += j['status']['death'] + j['status']['reuse']
P = json.load(open(PJ))['bytes']; ci = P['ci95']
m = sum(pred[f]['pred_all'] for f in FS) / 1e6; lg = sum(pred[f]['submitted'] for f in FS) / 1e6
print(f"{N/1e6:.2f} & {TB:.1f} & {100*D/N:.1f} & {P['Vratio_1h']:.2f} ({ci['Vratio_1h'][0]:.2f}--{ci['Vratio_1h'][1]:.2f}) & "
      f"{P['Cinc_1h_pct']:.1f} ({ci['Cinc_1h_pct'][0]:.1f}--{ci['Cinc_1h_pct'][1]:.1f}) & {100*P['waste_28d']:.0f} ({100*ci['waste_28d'][0]:.0f}--{100*ci['waste_28d'][1]:.0f}) & {m:.2f} & {lg:.2f}")
