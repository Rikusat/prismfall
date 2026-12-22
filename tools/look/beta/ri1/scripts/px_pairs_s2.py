# -*- coding: utf-8 -*-
"""RI1 段 2: 技 3 つの新しい見えの「切 / 入」の画素（UE なし・枚を読むだけ）。CLAUDE.md §8「見えの機能は画素で確かめる」。
  撮り方（12-22 に直した）= 確認部屋の台本 75 + 時刻のキー + 撮る口 17（時間を止めた同じ瞬間に、項目ごとに xgear.CCRiLook を置いて撮る）。
    🔴 撮る口 17 は 1 本のランで 1 回だけ（XGearCCGameMode.cpp:1480 = 口 16 と同じ扱い）。前の書き方（xgear.CCShotEvery 1 で毎秒 1 組）は
       試合 1 秒の 1 組しか撮れず、その時は技が何も出ていない（12-22 の px0 で分かった）。
    → xgear.CCHudSeq で xgear.CCShotPair を 0 → 17 へ実秒で切り替え、技の最中の 1 瞬間だけを撮る:
       xgear.CCHudSeqVar xgear.CCShotPair, xgear.CCHudSeqSec <秒>, xgear.CCHudSeq 0:17（秒 = HUD が描き始めてからの実秒。試合 0 秒 ≈ 2.8 実秒）
       切り替えた直後のフレームで撮る（名前 <項目>_s_1_start.png = 試合の始めの名前が口 0 の間に使われずに残っているため）。
    項目 = on（15）・off（0）・on2（15 = 同じ見えをもう 1 枚 = 床 = 陰性対照）・f（1 霜）・g（4 金の縁と秒）・h（8 過熱の輪）・k（2 ロックの印）
  読む物 = 項目ごとに off との差の画素（どれかの色が 24 以上違う）の割合（%）・箱（画面の割合）・重心。on − on2 = 床。
  判定 = 見えの項目の差 > max(床 × 10, 0.01 %) で「描いている」。位置は差の画（diff_<項目>.png = off を暗くして差を赤で重ね、箱の周りを切り出す）を目で見て確かめる。
使い方: py -3 -X utf8 px_pairs_s2.py <撮った dir> [<名前の後ろ（既定 s_1_start）>]"""
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = sys.argv[1]
tail = sys.argv[2] if len(sys.argv) > 2 else "s_1_start"
NAMES = {"on": "全部（15）", "on2": "全部をもう 1 枚（15）= 床", "f": "霜（1）", "k": "ロックの印（2）", "g": "金の縁と秒（4）", "h": "過熱の輪（8）"}


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)


offp = os.path.join(d, "off_%s.png" % tail)
if not os.path.exists(offp):
    print("🔴 off の枚が無い: %s" % offp)
    sys.exit(1)
off = load(offp)
h, w, _ = off.shape
res = {}
for it in ["on", "f", "k", "g", "h"]:
    p = os.path.join(d, "%s_%s.png" % (it, tail))
    if not os.path.exists(p):
        continue
    a = load(p)
    if a.shape != off.shape:
        print("  %s ｜ 🔴 大きさが違う %s / %s" % (it, a.shape, off.shape))
        continue
    mask = (np.abs(a - off) >= 24).any(axis=2)
    frac = 100.0 * mask.mean()
    box = cen = "—"
    if mask.any():
        ys, xs = np.where(mask)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max(), ys.max()
        box = "%.2f,%.2f〜%.2f,%.2f" % (x0 / w, y0 / h, x1 / w, y1 / h)
        cen = "%.2f,%.2f" % (xs.mean() / w, ys.mean() / h)
        if True:
            m = 40
            cx0, cy0, cx1, cy1 = max(0, x0 - m), max(0, y0 - m), min(w, x1 + m + 1), min(h, y1 + m + 1)
            vis = (off.astype(np.float32) * 0.45).astype(np.uint8)
            vis2 = np.asarray(Image.open(p).convert("RGB")).copy()
            out = np.where(mask[..., None], vis2, vis)
            edge = mask & ~np.roll(mask, 1, axis=0)
            out[edge] = [255, 0, 0]
            Image.fromarray(out[cy0:cy1, cx0:cx1].astype(np.uint8)).save(os.path.join(d, "diff_%s.png" % it))
    res[it] = frac
    print("  %-4s %-22s ｜ off との差 %7.3f %% ｜ 箱 %-22s ｜ 重心 %s" % (it, NAMES[it], frac, box, cen))
p1, p2 = os.path.join(d, "on_%s.png" % tail), os.path.join(d, "on2_%s.png" % tail)
if not (os.path.exists(p1) and os.path.exists(p2)):
    print("🔴 on か on2（床）が無い = 判定しない")
    sys.exit(1)
floor = 100.0 * (np.abs(load(p1) - load(p2)) >= 24).any(axis=2).mean()
print("  床   on − on2（同じ見えの 2 枚）  ｜ 差 %7.3f %%" % floor)
line = "床（on − on2）%.3f %%" % floor
bad = []
for it in ["f", "k", "g", "h", "on"]:
    if it in res:
        ok = res[it] > max(floor * 10.0, 0.01)
        line += " ｜ %s %.3f %% %s" % (NAMES[it], res[it], "描いている" if ok else "描いていない")
        if not ok:
            bad.append(it)
print(("✅ " if not bad else "⚠ ") + line)
