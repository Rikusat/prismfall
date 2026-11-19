# -*- coding: utf-8 -*-
"""C-4H 段 9（相談役「縮めた分のカメラは式でなくエンジンの数で」）: run_ride9.sh table のログの [CC-FRAME]（カメラの位置 = PlayerCameraManager）から、
   ロールごとのカメラの床からの高さを読む。① 基底（ピッチ −8°・乗っている状態 v）② いちばん高い所（下へ照準 −45° + ブースト全開のアーム + 0.4 m・壁で止まらない = 状態 C*）。
   式（2 通り目）: 注視点 = 床 + 浮き 0.15 + 半高 + 0.45（縮めた船体は「倍率の前の半高」まで持ち上げる = ApplyCameraCfg・大きくした船体は今の半高）・カメラ = 注視点 + アーム × sin(−ピッチ)
   床の高さ = 框の z（ra 0.07・rb 0.07・rc 0.05 = 設計のその点の床）。樹の帯の上 = 床 + 5.3 m（C-347 = 探りの球 0.14 + 近い面 0.10 = 0.24 m が要る）
   py -3 -X utf8 cam_top9.py <table のランの dir> <ジャマーのアームの倍率> [オペレーターのアームの倍率 = 1.0]"""
import math
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = sys.argv[1]
CJ = float(sys.argv[2])
CO = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
FLOOR = {"ra": 0.07, "rb": 0.07, "rc": 0.05}
BAND_TOP, NEED = 5.3, 0.24
# 倍率の前の船体（段 8 の [CC-GEAR] ÷ 段 8 の倍率）と表の倍率（段 9）・アームの max（[CC-CAM]）
ROLE = {  # 名前: (倍率の前の半高 m, 今の倍率, 倍率の前の高さ m, アームの max m, アームの倍率)
    "AS": (0.43, 0.84, 0.86, 2.04, 1.0), "DF": (1.69 / 0.98 / 2, 0.687, 1.69 / 0.98, 3.20, 1.0), "SP": (1.11 / 0.905 / 2, 0.768, 1.11 / 0.905, 2.42, 1.0),
    "OP": (0.63, 1.0, 1.26, 3.20, CO), "JM": (0.81 / 1.054 / 2, 1.054, 0.81 / 1.054, 3.04, CJ)}
states = open(os.path.join(d, "states.txt"), encoding="utf-8").read().strip().split(",")
names = [s.split(":")[0] for s in states]
pat = re.compile(r"\[CC-FRAME\] 框 \d+/\d+ name=(\w+) kind=chase file=frame_\d+_\w+_(A2|A|B\d+)\.png ｜ cam map=\(([-\d.]+),([-\d.]+),([-\d.]+)\) yaw=([-\d.]+) pitch=([-\d.]+)")
cam = {}
for ln in open(os.path.join(d, "XGear5.log"), encoding="utf-8", errors="replace"):
    m = pat.search(ln)
    if not m:
        continue
    fr, suf = m.group(1), m.group(2)
    i = 0 if suf == "A" else (len(states) if suf == "A2" else int(suf[1:]))
    nm = names[i] if i < len(names) else "A2"
    cam[(fr, nm)] = (float(m.group(5)), float(m.group(7)))


def pivot(r):
    ph, k, h0, _m, _c = ROLE[r]
    half_now = h0 * k / 2
    return 0.15 + max(ph, half_now) + 0.45


out = ["カメラの床からの高さ（[CC-FRAME] のカメラ z − 框の床 z）と式（注視点 + アーム × sin）。樹の帯の上 = 床 + 5.3 m・要る余裕 0.24 m（C-347）",
       "役割 | 基底 −8°: 実測 ra / rb / rc（式）| いちばん高い所 −45° + ブースト: 実測 ra / rb / rc（式）| ピッチの実測 | 帯 5.3 m との余裕（実測の最大）"]
worst = None
for r in ("AS", "DF", "SP", "OP", "JM"):
    _ph, _k, _h0, M, ck = ROLE[r]
    arm = 1.5 * ck * M
    zb = pivot(r) + arm * math.sin(math.radians(8.0))
    zt = pivot(r) + (arm + 0.4) * math.sin(math.radians(45.0))
    base = [cam.get((f, r)) for f in ("ra", "rb", "rc")]
    top = [cam.get((f, "C" + r)) for f in ("ra", "rb", "rc")]
    bz = [(c[0] - FLOOR[f]) if c else float("nan") for c, f in zip(base, ("ra", "rb", "rc"))]
    tz = [(c[0] - FLOOR[f]) if c else float("nan") for c, f in zip(top, ("ra", "rb", "rc"))]
    tp = sorted(set("%.1f" % c[1] for c in top if c))
    mx = max(z for z in tz if z == z) if any(z == z for z in tz) else float("nan")
    marg = BAND_TOP - mx
    if worst is None or marg < worst[1]:
        worst = (r, marg, mx)
    out.append("%s | %s（%.2f）| %s（%.2f）| %s° | %+.2f m%s" % (
        r, " / ".join("%.2f" % z for z in bz), zb, " / ".join("%.2f" % z for z in tz), zt, "・".join(tp), marg,
        "（🔴 0.24 m を割る）" if marg < NEED else ""))
out.append("いちばん高いカメラ = %s %.2f m・帯 5.3 m との余裕 %+.2f m（要る 0.24 m）" % (worst[0], worst[2], worst[1]))
t = "\n".join(out)
print(t)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cam_top9.txt"), "w", encoding="utf-8").write(t + "\n")
