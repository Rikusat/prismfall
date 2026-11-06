# -*- coding: utf-8 -*-
# 側面の道の露出を位置（弧の t）ごとに: どの中央レーンの点から見えるか（中央レーンの y の範囲を 3 つに分ける）
import math, sys
sys.argv = ["x"]
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    import n1_sight as s
m = s.m
C = m.FC; a0, a1 = m.FA0, m.FA1
pts = []
n = 40
for k in range(n + 1):
    t = k / n
    # 青の西の道: 拠点側 P1 = 角 a1（227.1°）→ 衛星 P2 = 角 a0（192.6°）。t = 拠点からの割合
    a = a1 + (a0 - a1) * t
    pts.append((t, (C[0] + m.FR * math.cos(math.radians(a)), C[1] + m.FR * math.sin(math.radians(a)))))
segs = {"拠点寄り y −174〜−150": [(x, y) for (x, y) in s.lane_pts_B if -176 <= y <= -150],
        "中ほど y −150〜−116": [(x, y) for (x, y) in s.lane_pts_B if -150 < y <= -116],
        "中継寄り y −116〜−46": [(x, y) for (x, y) in s.lane_pts_B if -116 < y <= -46]}
row = []
for t, p in pts:
    vis = {k: any(math.hypot(p[0]-q[0], p[1]-q[1]) <= 66 and s.clear(p, q) for q in v) for k, v in segs.items()}
    row.append((t, vis))
for k in segs:
    mid = [v[k] for t, v in row if 0.15 <= t <= 0.85]
    allp = [v[k] for t, v in row]
    print(f"青の西の道 × 中央レーン {k}: 道の中ほど（t 0.15〜0.85）の {100*sum(mid)/len(mid):5.1f}% が見える ｜ 全体 {100*sum(allp)/len(allp):5.1f}%")
anym = [any(v.values()) for t, v in row if 0.15 <= t <= 0.85]
print(f"いずれかから: 中ほど {100*sum(anym)/len(anym):.1f}%")
print("t ごと（○ = 中央レーンのどこかから見える）: " + "".join("○" if any(v.values()) else "・" for t, v in row))
