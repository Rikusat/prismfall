# -*- coding: utf-8 -*-
import re, sys, os, io
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__))
tags = sys.argv[1:]
print("| 札 | 足した cvar | 窓 t=60〜180s の本数 | frame ms 平均 | 最低 fps（窓の最悪）| GPU ms 平均 | GPU ms 最大 | game ms | hitch>33 / >100 |")
base = None
for t in tags:
    p = os.path.join(D, "perf_%s.log" % t)
    rows = []
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        m = re.search(r"\[PERFW\] t=(\d+)s frame ([\d.]+)ms.(\d+) fps.s*game ([\d.]+) / render ([\d.]+) / GPU ([\d.]+) / hitch>33ms (\d+) / >100ms (\d+)", ln)
        if m:
            rows.append([float(x) for x in m.groups()])
    w = [r for r in rows if 55 <= r[0] <= 185]
    ex = io.open(os.path.join(D, "perf_%s_exec.txt" % t), encoding="utf-8").read().strip().replace("xgear.CCHud 0, xgear.CCRig 10", "").strip(", ") or "（既定）"
    f = sum(r[1] for r in w) / len(w); g = sum(r[5] for r in w) / len(w)
    if base is None: base = g
    print("| %s | %s | %d | %.2f | %d | %.2f（%+.2f）| %.1f | %.1f | %d / %d |" % (t, ex, len(w), f, min(r[2] for r in w), g, g - base, max(r[5] for r in w), sum(r[3] for r in w) / len(w), sum(r[6] for r in w), sum(r[7] for r in w)))
