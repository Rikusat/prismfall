# -*- coding: utf-8 -*-
"""HUD4g: リスポーンの画面のロールの印の組と秒読みの輪の組の間を画素で測る（時間を止めた同じ瞬間・同じランの枚）。
  印の組の一番下 = 下げ 300 の枚（輪の組は窓の外）で、真ん中の列（x 950〜970）の明るさが地（一番下のすぐ下 4〜20 行の中央値）より閾値を越える最後の行（窓 = 行 480〜600）
  輪の組の一番上 = 下げ d の枚と下げ 300 の枚の差（色のどれか > 閾値）の最初の行（窓 = 行 470〜720・列 860〜1060。印の組は 2 枚で同じ = 差に出ない）
  間 = 輪の組の一番上 − 印の組の一番下 − 1（空いた行の数）。閾値 = 24（ゲートの比べと同じ）と 8（薄い縁も数える）
  使い方: py -3 resp_gap.py <dir> <倍率 K（1080p = 1）> <下げの並び> [時刻の並び]"""
import sys
import numpy as np
from PIL import Image
D, K = sys.argv[1], float(sys.argv[2])
DYS = sys.argv[3].split(",")
MOM = sys.argv[4].split(",") if len(sys.argv) > 4 else ["r600", "r500", "r490", "r475", "r074", "r000", "rsh"]
LBL = {"r600": "残り 6.00", "r500": "残り 5.00（広がる瞬間）", "r490": "残り 4.90", "r475": "残り 4.75（外の輪が最大）", "r074": "残り 0.74", "r000": "残り 0.00", "rsh": "出撃の後 0.33 秒（縮み）"}


def L(n):
    return np.asarray(Image.open("%s/%s_s_1_start.png" % (D, n)).convert("RGB")).astype(int)


def rows(y0, y1):
    return int(round(y0 * K)), int(round(y1 * K))


cx = lambda x: int(round(1920 * K / 2 + (x - 960) * K))
print("| 瞬間 | 印の組の一番下（行・>24 / >8）| " + " | ".join("下げ %s: 輪の組の一番上 >24 / >8 ・ 間 >24 / >8" % d for d in DYS) + " |")
mins = {d: [99, 99] for d in DYS}
for m in MOM:
    B = L("%s_d300" % m)
    g = B.max(axis=2)
    ya, yb = rows(480, 600)
    col = g[:, cx(950):cx(970) + 1].max(axis=1)
    # 地 = 強い閾値で見つけた一番下のすぐ下（4〜20 行下）の中央値（暗い板の明るさは下へ向けて 64 → 82 と緩く上がる = 遠くの地で比べると地を印と数える）
    hit24 = [y for y in range(ya, yb) if col[y] > float(np.median(col[ya:yb])) + 24]
    m24 = max(hit24) if hit24 else ya
    bg = float(np.median(col[m24 + int(4 * K):m24 + int(20 * K)]))
    mb = {}
    for th in (24, 8):
        hit = [y for y in range(ya, m24 + int(20 * K)) if col[y] > bg + th]
        mb[th] = max(hit) if hit else -1
    cells = []
    for d in DYS:
        A = L("%s_d%s" % (m, d))
        diff = np.abs(A - B).max(axis=2)
        r0, r1 = rows(470, 720)
        win = diff[r0:r1, cx(860):cx(1060) + 1]
        tops = {}
        for th in (24, 8):
            hit = np.nonzero((win > th).any(axis=1))[0]
            tops[th] = int(hit[0]) + r0 if hit.size else -1
        g24, g8 = tops[24] - mb[24] - 1, tops[8] - mb[8] - 1
        mins[d][0] = min(mins[d][0], g24); mins[d][1] = min(mins[d][1], g8)
        cells.append("%d / %d ・ **%d** / %d" % (tops[24], tops[8], g24, g8))
    print("| %s | %d / %d（地 %.0f）| %s |" % (LBL.get(m, m), mb[24], mb[8], bg, " | ".join(cells)))
print("最小の間: " + " ・ ".join("下げ %s = %d（>24）/ %d（>8）" % (d, v[0], v[1]) for d, v in mins.items()) + "（画面の画素・倍率 %.3f = 1080p に直すと ÷%.3f）" % (K, K))
