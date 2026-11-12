# -*- coding: utf-8 -*-
"""暗い東の框（d3m・d3mR）の暗い側の画素を類ごとに数える: 状態ごとに、L* < 閾値 の画素の類の内訳と、類ごとの p10"""
import glob, os, sys
import numpy as np
sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import lb_gap as G
d, id_sfx, states = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
thr = float(sys.argv[4]) if len(sys.argv) > 4 else 40.0
names = ["SKY"] + list(G.GEOM_ORDER)
idx = {c: i + 1 for i, c in enumerate(G.GEOM_ORDER)}
TEAM = [idx[c] for c in ("BASE_A", "BASE_B", "GLOW_A", "GLOW_B")]
def fr(n, s):
    c = glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s)))
    return c[0] if len(c) == 1 else None
for n in ("d3m", "d3mR"):
    ip = fr(n, id_sfx)
    for s in states:
        p = fr(n, s)
        rgb, valid = G.load(p)
        cm = G.class_map(ip, (rgb.shape[1], rgb.shape[0]))
        L, _ = G.lstar(rgb)
        keep = (cm != 0) & ~np.isin(cm, TEAM)
        keep[int(0.62 * L.shape[0]):, int(0.25 * L.shape[1]):int(0.75 * L.shape[1])] = False
        tot = keep.sum()
        dk = keep & (L < thr)
        out = []
        for ci in np.unique(cm[keep]):
            m = keep & (cm == ci)
            out.append((int((dk & m).sum()), names[ci], m.sum() / tot, float(np.percentile(L[m], 10)), float(np.percentile(L[m], 50))))
        out.sort(reverse=True)
        print("%s %s p10 %.1f ｜ L*<%.0f = %.1f%% ｜ " % (n, s, np.percentile(L[keep], 10), thr, 100.0 * dk.sum() / tot)
              + " ・ ".join("%s 暗 %.1f%%（面積 %.0f%%・p10 %.0f・p50 %.0f）" % (nm, 100.0 * k / tot, 100 * a, p1, p5) for k, nm, a, p1, p5 in out[:7]))
