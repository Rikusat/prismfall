# -*- coding: utf-8 -*-
"""RI1 段 2 の 1-b: 壁（Q）の新しい形を既定にした版（e1）の HUD の画素の基準の枚を、覆いを掛けない生の画素で比べる（UE なし・読むだけ）。
  比べる組 = ① e1 ↔ 登録した基準の枚 ② 段 1d の最後のビルド d9 ↔ 基準の枚（= 前の版でも同じだけ揺れる = 揺れの床）③ e1 ↔ d9（既定を替えた前と後）
  変わった画素 = どれかの色の差 > 24（xgear_cc_hudfreeze.py と同じ閾値）。覆い（自機・床の光の揺れ）を掛けないので、揺れの画素も数に入る。
使い方: py -3 -X utf8 hud_raw_s2.py"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BASE = r"C:\UE\XGear5\Saved\Screenshots\XGearCCHudBaseline"
NEW = {"day": r"C:\xgear_tools\ri1s2\shot_e1day", "night": r"C:\xgear_tools\ri1s2\shot_e1night", "resp": r"C:\xgear_tools\ri1s2\shot_e1resp"}
OLD = {"day": r"C:\xgear_tools\ri1s1d\shot_d9day", "night": r"C:\xgear_tools\ri1s1d\shot_d9night", "resp": r"C:\xgear_tools\ri1s1d\shot_d9resp"}
TH = 24
meta = json.load(open(os.path.join(BASE, "cc_hud_freeze.json"), encoding="utf-8"))


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)


def ndiff(a, b):
    return int((np.abs(a - b).max(axis=2) > TH).sum())


def shot(d, sc):
    c = [f for f in os.listdir(d) if f.startswith(sc + "_s_") and f.endswith(".png")]
    return os.path.join(d, sorted(c)[0]) if c else None


rows = []
for g in ("day", "night", "resp"):
    for sc in [s.split("/", 1)[1] for s in meta["scenes"] if s.startswith(g + "/")]:
        b = os.path.join(BASE, "%s_%s.png" % (g, sc))
        n, o = shot(NEW[g], sc), shot(OLD[g], sc)
        if not (os.path.exists(b) and n and o):
            rows.append((g, sc, None, None, None))
            continue
        B, N, O = load(b), load(n), load(o)
        rows.append((g, sc, ndiff(N, B), ndiff(O, B), ndiff(N, O)))
tot = B.shape[0] * B.shape[1]
print("[HUD-RAW] 覆いなしの生の画素（色の差 > %d）・1 枚 = %d 画素" % (TH, tot))
print("場面 | e1 ↔ 基準 | d9 ↔ 基準（前の版の揺れ）| e1 ↔ d9（既定を替えた前と後）")
for g, sc, a, b, c in rows:
    print("%s/%s | %s | %s | %s" % (g, sc, a, b, c))
ok = [r for r in rows if r[2] is not None]
print("[HUD-RAW] 場面 %d ・ e1 ↔ d9 の最大 = %d 画素（%.4f %%）・e1 ↔ 基準の最大 = %d・d9 ↔ 基準の最大 = %d" % (
    len(ok), max(r[4] for r in ok), 100.0 * max(r[4] for r in ok) / tot, max(r[2] for r in ok), max(r[3] for r in ok)))
