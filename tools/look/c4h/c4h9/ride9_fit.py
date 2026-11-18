# -*- coding: utf-8 -*-
"""C-4H 段 9: 大きさの掃引（run_ride9.sh sweep）の読み = ride_size.py の行（--ref AS）から、アサルトと画面の面積がそろう値を内挿する。
   決まり（測る前に書いた・2026-11-19）: 面積の比（÷ アサルト）を、框 rb・rc の平均で、ln(比) を ln(倍率) の直線で 2 点から内挿 → 比 = 1 の倍率。
     DEFENDER・SUPPORT = 船体の倍率（RoleHullK）/ JAMMER・OPERATOR = アームの倍率（RoleCamK）。「そろった」= 框 rb・rc で ±3% の内（table のランで確かめる）
   + 陰性対照: 船体の倍率だけ違う状態（同じカメラ）の隠した枚どうしの差 = 0 に近いこと（D1:h と D2:h・S1:h と S2:h）
   py -3 -X utf8 ride9_fit.py <枚の dir> <ride_size の出力（--ref AS）> KD1 KD2 KS1 KS2 CJ1 CJ2 CO1 CO2"""
import math
import os
import re
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d, txt = sys.argv[1], sys.argv[2]
KD1, KD2, KS1, KS2, CJ1, CJ2, CO1, CO2 = (float(x) for x in sys.argv[3:11])
cur = None
area = {}
row = re.compile(r"^\s+(\w+)\s+幅\s+(\d+) px（\s*([+-][\d.]+)%）・高さ\s+(\d+) px（\s*([+-][\d.]+)%）・面積\s+(\d+) px（\s*([+-][\d.]+)%）")
for ln in open(txt, encoding="utf-8"):
    m = re.match(r"^== 框 (\w+)・しきい値 (\d+)", ln)
    if m:
        cur = m.group(1)
        continue
    m = row.match(ln)
    if m and cur:
        area[(cur, m.group(1))] = (int(m.group(2)), int(m.group(4)), int(m.group(6)))
frames = ("rb", "rc")


def ratio(nm, k):     # k = 0 幅 / 1 高さ / 2 面積（÷ AS・框 rb・rc の平均）
    v = [area[(f, nm)][k] / area[(f, "AS")][k] for f in frames if (f, nm) in area and (f, "AS") in area]
    return sum(v) / len(v) if v else float("nan")


out = []
out.append("決まり = 面積の比（÷ アサルト・框 rb・rc の平均）の ln を ln(倍率) の直線で 2 点から内挿 → 比 1 の倍率")
res = {}
for nm1, nm2, x1, x2, what in (("D1", "D2", KD1, KD2, "DEFENDER 船体の倍率"), ("S1", "S2", KS1, KS2, "SUPPORT 船体の倍率"),
                               ("J1", "J2", CJ1, CJ2, "JAMMER アームの倍率"), ("O1", "O2", CO1, CO2, "OPERATOR アームの倍率")):
    a1, a2 = ratio(nm1, 2), ratio(nm2, 2)
    p = (math.log(a2) - math.log(a1)) / (math.log(x2) - math.log(x1))
    xs = math.exp(math.log(x1) - math.log(a1) / p)
    w = [ratio(n, 0) for n in (nm1, nm2)]
    h = [ratio(n, 1) for n in (nm1, nm2)]
    lw = np.interp(math.log(xs), [math.log(x1), math.log(x2)], [math.log(w[0]), math.log(w[1])])
    lh = np.interp(math.log(xs), [math.log(x1), math.log(x2)], [math.log(h[0]), math.log(h[1])])
    res[what] = xs
    out.append("%s: %.3f → 面積 ×%.3f / %.3f → ×%.3f（指数 %.2f）⇒ 比 1 = **%.3f**（そのとき 幅 ×%.3f・高さ ×%.3f の見込み）" % (
        what, x1, a1, x2, a2, p, xs, math.exp(lw), math.exp(lh)))


def hid_diff(a_, b_, thr=24):
    fa = Image.open(a_).convert("RGB")
    fb = Image.open(b_).convert("RGB")
    A = np.asarray(fa, np.int16)
    B = np.asarray(fb, np.int16)
    return int((np.abs(A - B).max(2) > thr).sum())


states = open(os.path.join(d, "states.txt"), encoding="utf-8").read().strip().split(",")
idx = {s: i for i, s in enumerate(states)}
fl = sorted(f for f in os.listdir(d) if f.startswith("frame_") and f.endswith(".png"))


def shot(fr, i):
    suf = "_A.png" if i == 0 else "_B%d.png" % i
    c = [f for f in fl if ("_%s_" % fr) in f and f.endswith(suf)]
    return os.path.join(d, c[0]) if c else None


out.append("陰性対照（船体の倍率だけ違う = 同じカメラ・隠した枚どうしの差 px・しきい値 24）:")
for fr in ("ra", "rb", "rc"):
    parts = []
    for s1, s2 in (("D1:h", "D2:h"), ("S1:h", "S2:h")):
        a_, b_ = shot(fr, idx[s1]), shot(fr, idx[s2])
        parts.append("%s↔%s %s" % (s1, s2, hid_diff(a_, b_) if a_ and b_ else "枚が無い"))
    out.append("  框 %s: %s" % (fr, "・".join(parts)))
t = "\n".join(out)
print(t)
open(os.path.join(os.path.dirname(txt), "ride9_fit.txt"), "w", encoding="utf-8").write(t + "\n")
