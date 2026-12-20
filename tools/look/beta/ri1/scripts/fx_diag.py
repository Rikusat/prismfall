# -*- coding: utf-8 -*-
"""RI1 段 1b: 粒の名指しの撮り（xgear.CCRiDemoFx を xgear.CCHudSeq で 無し ↔ 1 種 と切り替えたラン）を読む（UE なし）。
  画面の中央の窓（自機の上・出す点のまわり）で、「無し」の枚との画素の差を、段ごとに数える。段の頭 3.2 秒は捨てる（前の段の粒が残る）。
使い方: py -3 -X utf8 fx_diag.py <撮りの dir> [並べた画の出す先.jpg]"""
import io
import re
import subprocess
import sys
import os

import numpy as np
from PIL import Image

d = sys.argv[1]
TS = re.compile(r"^\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]")
NAMES = {0: "無し", 1: "X3Mote 昇る粒", 2: "HealMote 対照", 3: "X3Frost もや", 4: "X3Chip かけら", 5: "X3Shatter 砕け", 6: "X3JellyShard", 7: "X3Mist 漂うもや"}


def sec(line):
    m = TS.match(line)
    return None if not m else int(m.group(4)) * 3600 + int(m.group(5)) * 60 + int(m.group(6)) + int(m.group(7)) / 1000.0


seg, shots = [], []
for ln in io.open(d + "/ue.log", encoding="utf-8", errors="replace"):
    t = sec(ln)
    if t is None:
        continue
    m = re.search(r"\[CC-HUD-SEQ\] 実秒 [\d.]+ → xgear\.CCRiDemoFx (\d+)", ln)
    if m:
        seg.append((t, int(m.group(1))))
    m = re.search(r"\[CC-FLOW-RIG\] 枚 .*?(m_\d+)\.png", ln)
    if m:
        shots.append((t, m.group(1)))


def load(n):
    return np.asarray(Image.open("%s/%s.png" % (d, n)).convert("RGB"), dtype=np.float32)[250:640, 520:1400]


def frames(i):
    t0 = seg[i][0]
    t1 = seg[i + 1][0] if i + 1 < len(seg) else t0 + 6
    return [n for (t, n) in shots if t0 + 3.2 <= t < t1]


base = load(frames(2)[-1])   # 2 つ目の「無し」の段の最後の枚
print("窓 = 画面の中央（x 520〜1400・y 250〜640・343,200 画素）・差 = どれかの色が 16 以上 ｜ 比べる相手 = 「無し」の段の 1 枚")
items = []
for i, (t0, v) in enumerate(seg):
    fs = frames(i)
    if not fs:
        continue
    vals = [int((np.abs(load(n) - base).max(axis=2) >= 16).sum()) for n in fs]
    print("段 %2d %-18s 枚 %d ｜ 差の画素 中央値 %6d・最大 %6d" % (i, NAMES.get(v, str(v)), len(vals), int(np.median(vals)), max(vals)))
    if v != 0 or i == 2:
        best = fs[int(np.argmax(vals))]
        items.append("%s=%s/%s.png@0.25,0.18,0.75,0.74" % (NAMES.get(v, str(v)).replace(" ", "_"), d, best))
if len(sys.argv) > 2:
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(os.path.dirname(os.path.abspath(__file__)), "mk_sheet.py"), sys.argv[2], "4", "480"] + items, check=True)
