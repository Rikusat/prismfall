# -*- coding: utf-8 -*-
"""C-4H 段 6: 偶奇の検査の取りこぼしの確かめ（相手の網が閉じていないと中の頂点を数え漏れる）= 葉が水道橋を渡る所（r 60〜100）の E8 肋の下面と、
   水道橋・受けの資産（kind beam・s2_halo・halo_pier・rail・s5_stone・s4_cpier）の縦のすき間（読むだけ・軽い測り方）:
   肋の頂点を水平 0.25m の格子に落として格子ごとの肋の最も低い z → 相手の資産の頂点のうち、肋の格子に入る物の z と比べる（すき間 = 肋の底 − 相手の点・負 = 相手が肋の底より上 = 食い合いの候補）。
   py -3 -X utf8 near6.py <影の根> <前の build.json（try0b）>"""
import contextlib, io, json, math, os, sys
SH, BJ = sys.argv[1], sys.argv[2]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (os.path.join(SH, "tools", "c2n", "kit"), os.path.join(SH, "tools", "c2n", "designer"), os.path.join(SH, "tools")):
    sys.path.insert(0, p)
os.environ.setdefault("C2P_FAST", "1")
import numpy as np  # noqa: E402
import export_ue as EU  # noqa: E402
import cc_stage5 as S5  # noqa: E402
import cc_stage6 as S6  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):
    B = EU.load_design(os.path.join(SH, "tools", "c2n", "designer", "design_c2p.py"))
r5 = S5.build(B)
res = S6.build(B, r5)
J = json.load(io.open(BJ, encoding="utf-8"))
G = 0.25
cells = {}
for i in res["instances"]:
    if i["key"] != S6.KEY_RIB:
        continue
    W = S5.world_tris(i).reshape(-1, 3)
    if not (60.0 <= math.hypot(W[:, 0].mean(), W[:, 1].mean()) <= 100.0):
        continue
    for (ix, iy), z in zip(map(tuple, np.floor(W[:, :2] / G).astype(int)), W[:, 2]):
        if (ix, iy) not in cells or z < cells[(ix, iy)][0]:
            cells[(ix, iy)] = (float(z), i["name"])
print("葉が水道橋を渡る所の肋の格子 %d（0.25m）" % len(cells))
kinds = ("beam", "s2_halo", "halo_pier", "rail", "s5_stone", "s4_cpier")
xs = [k[0] for k in cells]
ys = [k[1] for k in cells]
box = (min(xs) * G - 1, max(xs) * G + 1, min(ys) * G - 1, max(ys) * G + 1)
best = {}
for o in J["instances"]:
    if o["kind"] not in kinds:
        continue
    if not (box[0] - 30 <= o["x"] <= box[1] + 30 and box[2] - 30 <= o["y"] <= box[3] + 30):
        continue
    W = S5.world_tris(o).reshape(-1, 3)
    m = (W[:, 0] >= box[0]) & (W[:, 0] <= box[1]) & (W[:, 1] >= box[2]) & (W[:, 1] <= box[3])
    for (x, y, z) in W[m]:
        c = cells.get((int(math.floor(x / G)), int(math.floor(y / G))))
        if c is None:
            continue
        gap = c[0] - z
        k = (o["kind"], o["key"])
        if k not in best or gap < best[k][0]:
            best[k] = (gap, c[1], float(z), c[0])
for (kind, key), (gap, nm, zo, zr) in sorted(best.items(), key=lambda kv: kv[1][0]):
    print("   %-10s %-26s 肋の下に入る相手の頂点の最小のすき間 %+.2fm（%s の底 z %.2f・相手の頂点 z %.2f）%s" % (kind, key, gap, nm, zr, zo, "🔴 相手が肋の底より上" if gap < 0 else "✅"))
if not best:
    print("   肋の足跡の真下に水道橋・受けの資産の頂点は無い")
