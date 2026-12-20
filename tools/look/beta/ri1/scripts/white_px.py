# -*- coding: utf-8 -*-
"""RI1 段 1c: 「白い筋の大きさ」を画素で数える（UE なし）。
  杭: 同じランの「杭なしの枚」との差で杭の画素を決め（どれかの色が 24 以上違う）、その中で白っぽい画素（彩度 < 0.18 かつ 明るさ > 205）の割合を出す。
  壁: 壁の窓の中で白っぽい画素の割合を出す（口 0 と 口 1 の同じ場面）。
  自機の窓: 足元から見たコマで、自機の窓（画面の下の中央）の中の、杭ありと杭なしの差の画素の割合（杭が自機を隠していないか）。
使い方: py -3 -X utf8 white_px.py"""
import numpy as np
from PIL import Image

import sys

R = "C:/xgear_tools/ri1s1c/"
FC = sys.argv[1] if len(sys.argv) > 1 else "FC"   # 場の対の撮りの札（第 2 ラウンド = FCr）


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)


def white(a):
    mx, mn = a.max(axis=2), a.min(axis=2)
    return ((mx - mn) / np.maximum(mx, 1) < 0.18) & (mx > 205)


def fc(n):
    return load(R + "shot_%s/%s_s_1_start.png" % (FC, n))


print("== 杭の白っぽい画素の割合（杭の画素の中・昼・赤・同じラン）")
for lab, new, old, base in (("足元 2.00 秒", "sf200", "so200", "ns160"), ("足元 5.00 秒", "sf500", "so500", "ns160"), ("16 m 前 5.00 秒", "fw500", "fo500", "nw160")):
    b = fc(base)
    out = []
    for nm in (new, old):
        a = fc(nm)
        m = np.abs(a - b).max(axis=2) >= 24
        m[int(a.shape[0] * 0.78):, :] = False                       # HUD の下の帯を除く
        m[:int(a.shape[0] * 0.14), :] = False
        out.append((white(a) & m).sum() * 100.0 / max(m.sum(), 1))
        out.append(m.mean() * 100.0)
    print("  %-14s 段 1c: 白 %.1f %%（杭の画素 = 画面の %.1f %%）｜ 段 1b: 白 %.1f %%（%.1f %%）" % (lab, out[0], out[1], out[2], out[3]))

print("== 壁（Q）の白っぽい画素の割合（壁の窓 x 0.36〜0.64・y 0.27〜0.48）")
for lab, nm in (("口 0（今）", "m_006"), ("口 1（細い筋）", "m_008"), ("口 0（戻した）", "m_010")):
    a = load(R + "shot_w1/%s.png" % nm)
    h, w = a.shape[:2]
    c = a[int(h * 0.27):int(h * 0.48), int(w * 0.36):int(w * 0.64)]
    print("  %-12s 白 %.1f %%" % (lab, white(c).mean() * 100.0))

print("== 自機の窓（x 0.40〜0.60・y 0.56〜0.80）の、杭あり − 杭なしの差の画素（足元 1.60 秒）")
b = fc("ns160")
h, w = b.shape[:2]
win = (slice(int(h * 0.56), int(h * 0.80)), slice(int(w * 0.40), int(w * 0.60)))
for lab, nm in (("段 1c", "sf160"), ("段 1b", "so160")):
    d = np.abs(fc(nm)[win] - b[win]).max(axis=2)
    print("  %s: 変わった画素 %.1f %%・強く変わった %.1f %%" % (lab, (d >= 24).mean() * 100, (d >= 64).mean() * 100))
