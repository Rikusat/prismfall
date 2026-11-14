# -*- coding: utf-8 -*-
"""性能の表（[PERFW] の 30 秒の窓）。使い方: py -3 perf_tbl2.py <perf|pfperf> <t0> <t1> <基準の札,…> <札…>   基準 = 繰り返しの札（, 区切り）= 平均を基準にし、幅（最大 − 最小）を出す"""
import re, sys, os, io
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__))
pre, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
bases = sys.argv[4].split(",")
tags = sys.argv[5:]
def read(t):
    p = os.path.join(D, "%s_%s.log" % (pre, t))
    rows = []
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        m = re.search(r"\[PERFW\] t=(\d+)s frame ([\d.]+)ms.(\d+) fps.\s*game ([\d.]+) / render ([\d.]+) / GPU ([\d.]+) / hitch>33ms (\d+) / >100ms (\d+)", ln)
        if m:
            rows.append([float(x) for x in m.groups()])
    w = [r for r in rows if t0 - 5 <= r[0] <= t1 + 5]
    if not w:
        return None
    ex = io.open(os.path.join(D, "%s_%s_exec.txt" % (pre, t)), encoding="utf-8").read().strip().replace("xgear.CCHud 0, xgear.CCRig 10", "").strip(", ") or "（既定）"
    return dict(n=len(w), frame=sum(r[1] for r in w) / len(w), minfps=min(r[2] for r in w), gpu=sum(r[5] for r in w) / len(w), gpumax=max(r[5] for r in w),
                game=sum(r[3] for r in w) / len(w), render=sum(r[4] for r in w) / len(w), h33=sum(r[6] for r in w), h100=sum(r[7] for r in w), ex=ex)
B = [read(t) for t in bases]
bg = sum(b["gpu"] for b in B) / len(B); bf = sum(b["frame"] for b in B) / len(B); bga = sum(b["game"] for b in B) / len(B); br = sum(b["render"] for b in B) / len(B)
wg = max(b["gpu"] for b in B) - min(b["gpu"] for b in B); wf = max(b["frame"] for b in B) - min(b["frame"] for b in B)
wga = max(b["game"] for b in B) - min(b["game"] for b in B); wr = max(b["render"] for b in B) - min(b["render"] for b in B)
print("基準 = %s の平均（n=%d）: frame %.2f ms・GPU %.2f・game %.2f・render %.2f ｜ 繰り返しの幅（最大 − 最小）= frame %.2f・GPU %.2f・game %.2f・render %.2f ｜ 最低 fps %s" % (
    ",".join(bases), len(B), bf, bg, bga, br, wf, wg, wga, wr, "/".join("%d" % b["minfps"] for b in B)))
print("| 札 | 足した cvar | 窓の本数 | frame ms（差）| 最低 fps | GPU ms（差）| game ms（差）| render ms（差）| hitch>33 / >100 | 読み |")
for t in bases + tags:
    r = read(t)
    if r is None:
        print("| %s | 🔴 [PERFW] が無い |" % t); continue
    dg, df = r["gpu"] - bg, r["frame"] - bf
    rd = "基準" if t in bases else ("差なし（幅の内）" if (abs(dg) <= wg and abs(df) <= wf) else ("軽い" if df < 0 else "重い"))
    print("| %s | %s | %d | %.2f（%+.2f）| %d | %.2f（%+.2f）| %.2f（%+.2f）| %.2f（%+.2f）| %d / %d | %s |" % (
        t, r["ex"], r["n"], r["frame"], df, r["minfps"], r["gpu"], dg, r["game"], r["game"] - bga, r["render"], r["render"] - br, r["h33"], r["h100"], rd))
