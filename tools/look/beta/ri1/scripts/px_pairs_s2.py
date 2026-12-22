# -*- coding: utf-8 -*-
"""RI1 段 2: 技 3 つの新しい見えの「切 / 入」の画素（UE なし・枚を読むだけ）。CLAUDE.md §8「見えの機能は画素で確かめる」。
  撮り方（12-22 に直した）= 確認部屋の台本 75 + 時刻のキー + 撮る口 17（時間を止めた同じ瞬間に、項目ごとに xgear.CCRiLook を置いて撮る）。
    🔴 撮る口 17 は 1 本のランで 1 回だけ（XGearCCGameMode.cpp:1480 = 口 16 と同じ扱い）。前の書き方（xgear.CCShotEvery 1 で毎秒 1 組）は
       試合 1 秒の 1 組しか撮れず、その時は技が何も出ていない（12-22 の px0 で分かった）。
    → xgear.CCHudSeq で xgear.CCShotPair を 0 → 17 へ実秒で切り替え、技の最中の 1 瞬間だけを撮る:
       xgear.CCHudSeqVar xgear.CCShotPair, xgear.CCHudSeqSec <秒>, xgear.CCHudSeq 0:17（秒 = HUD が描き始めてからの実秒。試合 0 秒 ≈ 2.9 実秒）
       切り替えた直後のフレームで撮る（名前 <項目>_s_1_start.png = 試合の始めの名前が口 0 の間に使われずに残っているため）。
       TSR と距離場の陰のずらしをそろえる（xgear.CCShotJitter 3, xgear.CCShotJitterDF 1 = 段 1d の mk_list_s1d.py と同じ）。
    項目 = on（15）・off（0）・on2（15 = 同じ見えをもう 1 枚）・f（1 霜）・k（2 ロックの印）・g（4 金の縁と秒）・h（8 過熱の輪）
  🔴 時間を止めても枚ごとに揺れる物がある（杭の場の白い縁の線は太さと切れ目が変わる・床の模様の縁がちらつく = 同じ見え 15 の sl_w2 と on でも違う）。
     画面全体の差の % はこの揺れで決まってしまう（12-22 の px0d: 過熱の輪が出ていない瞬間に h − off 0.11 % = 床に散った揺れ）。
  → 見えごとの「印」で数える: 見え X の画素 = X の枚も on の枚も off と 8 以上違い、かつ on と on2・sl_w2 と on・ほかの見えの項目と off の差が 4 未満。
     = 「その見えのビットが入った枚だけで変わり、同じ状態の枚どうしでは変わらない」画素（揺れはどの枚でも変わるので落ちる）。
     霜（自機は OwnK 0.5 = 不透明度 0.16 の薄い床の輪）は 24 の線では数えられない = この印で数える（px0d で H の足元の楕円 1,269 画素）。
  判定（--expect に出るはずの見え・--absent に出ないはずの見え = 陰性対照）:
     ノイズ = 出ないはずの見えの印の最大（1 以上）。出るはずの見え = 印 ≥ max(300, ノイズ × 10) で「描いている」。出ないはずの見え = 印 < 300 で「描いていない」。
     位置は印の画（sig_<項目>.png = off を暗くして印を赤で）を目で見て確かめる。
使い方: py -3 -X utf8 px_pairs_s2.py <撮った dir> --expect f,g --absent h,k [--tail s_1_start] [--out <judge.txt>]"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ap = argparse.ArgumentParser()
ap.add_argument("dir")
ap.add_argument("--expect", default="")
ap.add_argument("--absent", default="")
ap.add_argument("--tail", default="s_1_start")
ap.add_argument("--out", default="")
A = ap.parse_args()
d = A.dir
NAMES = {"f": "霜（1）", "k": "ロックの印（2）", "g": "金の縁と秒（4）", "h": "過熱の輪（8）"}
T, t = 8, 4


def path(it):
    return os.path.join(d, "%s_%s.png" % (it, A.tail))


fr = {}
for it in ["sl_w2", "on", "off", "on2", "f", "k", "g", "h"]:
    if os.path.exists(path(it)):
        fr[it] = np.asarray(Image.open(path(it)).convert("RGB"), dtype=np.int16)
for need in ["off", "on", "on2"]:
    if need not in fr:
        print("🔴 %s の枚が無い: %s" % (need, path(need)))
        sys.exit(1)


def D(a, b):
    return np.abs(fr[a] - fr[b]).max(axis=2)


h, w = fr["off"].shape[:2]
print("参考（画面全体・24 以上）: on − off %.3f %% ・ on − on2 %.3f %%（同じ見え = 揺れ）" % (100.0 * (D("on", "off") >= 24).mean(), 100.0 * (D("on", "on2") >= 24).mean()))
items = [it for it in ["f", "k", "g", "h"] if it in fr]
res = {}
for it in items:
    m = (D(it, "off") >= T) & (D("on", "off") >= T) & (D("on", "on2") < t)
    if "sl_w2" in fr:
        m &= D("sl_w2", "on") < t
    for o in items:
        if o != it:
            m &= D(o, "off") < t
    n = int(m.sum())
    box = "—"
    if n:
        ys, xs = np.where(m)
        box = "%.2f,%.2f〜%.2f,%.2f（重心 %.2f,%.2f）" % (xs.min() / w, ys.min() / h, xs.max() / w, ys.max() / h, xs.mean() / w, ys.mean() / h)
    v = (fr["off"] * 0.35).astype(np.uint8)
    v[m] = [255, 40, 40]
    Image.fromarray(v).save(os.path.join(d, "sig_%s.png" % it))
    res[it] = n
    print("  %s %-12s ｜ 印の画素 %6d ｜ 箱 %s" % (it, NAMES[it], n, box))
exp = [x for x in A.expect.split(",") if x]
ab = [x for x in A.absent.split(",") if x]
miss = [x for x in exp + ab if x not in res]
if miss:
    print("🔴 項目の枚が無い: %s" % ",".join(miss))
    sys.exit(1)
noise = max([res[x] for x in ab] + [1])
bad = []
parts = []
for x in exp:
    ok = res[x] >= max(300, noise * 10)
    parts.append("%s %d %s" % (NAMES[x], res[x], "描いている" if ok else "🔴 描いていない"))
    bad += [] if ok else [x]
for x in ab:
    ok = res[x] < 300
    parts.append("%s %d（出ないはず）%s" % (NAMES[x], res[x], "描いていない" if ok else "🔴 描いている"))
    bad += [] if ok else [x]
line = "%s [PX-S2] %s ｜ ノイズ（出ないはずの最大）%d ｜ %s" % ("✅" if not bad else "🔴", os.path.basename(d.rstrip("/\\")), noise, " ・ ".join(parts))
print(line)
if A.out:
    with open(A.out, "w", encoding="utf-8", newline="\n") as fo:
        fo.write(line + "\n")
sys.exit(0 if not bad else 2)
