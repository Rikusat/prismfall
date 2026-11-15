# -*- coding: utf-8 -*-
"""性能の表（[PERFW2] = 30 秒の窓・小数つき）。py -3 perf_tbl3.py <ログの dir> <perf|pfperf> <t0> <t1> <基準の札,…> <札…>
   基準 = 繰り返しの札（, 区切り）= 平均を基準にし、最大 − 最小を繰り返しの幅として出す。差が幅の内 = 「差なし」"""
import re, sys, os, io
sys.stdout.reconfigure(encoding="utf-8")
D, pre, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
bases = sys.argv[5].split(",")
tags = sys.argv[6:]
P2 = re.compile(r"\[PERFW2\] t=(\d+) frames=(\d+) sec=([\d.]+) fps=([\d.]+) frame_ms=([\d.]+) game_ms=([\d.]+) render_ms=([\d.]+) gpu_ms=([\d.]+) h33=(\d+) h100=(\d+)")
def read(t):
    p = os.path.join(D, "%s_%s.log" % (pre, t))
    if not os.path.exists(p):
        return None
    rows = [[float(x) for x in m.groups()] for m in P2.finditer(io.open(p, encoding="utf-8", errors="replace").read())]
    w = [r for r in rows if t0 - 5 <= r[0] <= t1 + 5]
    if not w:
        return None
    ex = ""
    q = os.path.join(D, "%s_%s_exec.txt" % (pre, t))
    if os.path.exists(q):
        ex = io.open(q, encoding="utf-8").read().strip().replace("xgear.CCHud 0, xgear.CCRig 10", "").strip(", ")
    n = len(w)
    return dict(n=n, frame=sum(r[4] for r in w) / n, minfps=min(r[3] for r in w), gpu=sum(r[7] for r in w) / n, game=sum(r[5] for r in w) / n,
                render=sum(r[6] for r in w) / n, h33=sum(r[8] for r in w), h100=sum(r[9] for r in w), ex=ex or "（既定）")
B = [read(t) for t in bases]
assert all(B), "基準の札のログが無い"
avg = lambda k: sum(b[k] for b in B) / len(B)
wid = lambda k: max(b[k] for b in B) - min(b[k] for b in B)
print("基準 = %s の平均（n=%d）: frame %.2f ms・GPU %.2f・game %.2f ｜ 繰り返しの幅（最大 − 最小）= frame %.2f・GPU %.2f・game %.2f ｜ 最低 fps %s" % (
    ",".join(bases), len(B), avg("frame"), avg("gpu"), avg("game"), wid("frame"), wid("gpu"), wid("game"), " / ".join("%.1f" % b["minfps"] for b in B)))
print("| 札 | 足した cvar | 窓 | frame ms（差）| 最低 fps | GPU ms（差）| game ms（差）| >33 / >100 | 読み |")
for t in bases + tags:
    r = read(t)
    if r is None:
        print("| %s | 🔴 [PERFW2] が無い |" % t); continue
    dg, df = r["gpu"] - avg("gpu"), r["frame"] - avg("frame")
    rd = "基準" if t in bases else ("差なし（幅の内）" if (abs(dg) <= wid("gpu") and abs(df) <= wid("frame")) else ("軽い" if df < 0 else "重い"))
    print("| %s | %s | %d | %.2f（%+.2f）| %.1f | %.2f（%+.2f）| %.2f（%+.2f）| %d / %d | %s |" % (
        t, r["ex"], r["n"], r["frame"], df, r["minfps"], r["gpu"], dg, r["game"], r["game"] - avg("game"), r["h33"], r["h100"], rd))
