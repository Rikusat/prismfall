# -*- coding: utf-8 -*-
"""RI1 段 1: 実時間の撮り（xgear.CCHudSeq で口 xgear.CCRiDemoNeg を段ごとに切り替えたラン）の枚を、段ごと・出してからの秒ごとに選ぶ（UE なし）。
  場（f）= 場を出した段と枚の段が同じ枚だけ（段をまたいだ場は除く）。弾（h）も同じ。
使い方: py -3 -X utf8 strip_pick.py <撮りの dir> <f|h> <秒,秒,…>   → 行 = 段 口の値 目当ての秒 枚の名前 実の秒
        py -3 -X utf8 strip_pick.py <撮りの dir> diff <f|h> <秒,秒,…> <x0,y0,x1,y1>   → 窓の中の画素の差（段 0 ↔ 段 2 = 同じ口の揺れの床 / 段 0 ↔ 段 1 = 粒の有無 / 段 0 ↔ 段 3 = 層の有無）"""
import io
import re
import sys

import numpy as np
from PIL import Image

d = sys.argv[1]
log = io.open(d + "/ue.log", encoding="utf-8", errors="replace").read().splitlines()
TS = re.compile(r"^\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]")


def sec(line):
    m = TS.match(line)
    return None if not m else int(m.group(3)) * 86400 + int(m.group(4)) * 3600 + int(m.group(5)) * 60 + int(m.group(6)) + int(m.group(7)) / 1000.0


ev = {"f": [], "h": []}
neg, shots = [], []
for ln in log:
    t = sec(ln)
    if t is None:
        continue
    if "[CC-X3] スローフィールドの見え" in ln:
        ev["f"].append(t)
    elif "[CC-X3] 回復の弾の見え" in ln:
        ev["h"].append(t)
    elif "[CC-HUD-SEQ]" in ln:
        m = re.search(r"xgear\.CCRiDemo(?:Neg|Old) (\d)", ln)   # 段 1b: 切り替える口が xgear.CCRiDemoOld のランも読む
        if m:
            neg.append((t, int(m.group(1))))
    else:
        m = re.search(r"\[CC-FLOW-RIG\] 枚 .*?(m_\d+)\.png", ln)
        if m:
            shots.append((t, m.group(1)))


def seg_of(t):
    s = -1
    for i, (tt, v) in enumerate(neg):
        if tt <= t:
            s = i
    return s


def pick(kind, want):
    out = {}
    for seg in range(len(neg)):
        for w in want:
            best = None
            for t, name in shots:
                e = None
                for x in ev[kind]:
                    if x <= t:
                        e = x
                if e is None or seg_of(t) != seg or seg_of(e) != seg:
                    continue
                a = t - e
                if best is None or abs(a - w) < abs(best[1] - w):
                    best = (name, a)
            if best and abs(best[1] - w) <= 0.25:
                out[(seg, w)] = best
    return out


if sys.argv[2] != "diff":
    want = [float(v) for v in sys.argv[3].split(",")]
    for (seg, w), (name, a) in sorted(pick(sys.argv[2], want).items()):
        print("%d %d %.2f %s %.2f" % (seg, neg[seg][1], w, name, a))
else:
    kind = sys.argv[3]
    want = [float(v) for v in sys.argv[4].split(",")]
    x0, y0, x1, y1 = (float(v) for v in sys.argv[5].split(","))
    pk = pick(kind, want)

    def load(name):
        a = np.asarray(Image.open("%s/%s.png" % (d, name)).convert("RGB"), dtype=np.float32)
        h, w = a.shape[:2]
        return a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]

    def dif(a, b):
        return float((np.abs(a - b).max(axis=2) >= 24).mean() * 100)

    print("窓 x %.2f〜%.2f・y %.2f〜%.2f ｜ 差 = どれかの色が 24 以上違う画素の割合（%%）" % (x0, x1, y0, y1))
    print("秒 ｜ 段 0 ↔ 段 2（同じ口 = 揺れの床）｜ 段 0 ↔ 段 1（口 %d）｜ 段 0 ↔ 段 3（口 %d）" % (neg[1][1], neg[3][1] if len(neg) > 3 else -1))
    for w in want:
        if (0, w) not in pk:
            continue
        a0 = load(pk[(0, w)][0])
        row = ["%.2f" % w]
        for s in (2, 1, 3):
            row.append("-" if (s, w) not in pk else "%.2f（%s・%.2f 秒）" % (dif(a0, load(pk[(s, w)][0])), pk[(s, w)][0], pk[(s, w)][1]))
        print(" ｜ ".join(row))
