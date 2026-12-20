# -*- coding: utf-8 -*-
"""RI1 段 1d: 見えの 切 / 入 の画素の差（UE なし・撮った枚だけ）。
  数え方 = 切の枚（off）と入の枚の間で、どれかの色が 24 以上違う画素の割合。
  🔴 時間を止めても、写っている 2 機の機体のギアは 2 枚の間で姿勢が違う（段 1c の同じ撮りでも全画面 0.80 %）
     = 切どうし（off ↔ off2）で違う画素は「揺れ」として除いて数える（決まり = 同じ枚どうしで揺れる画素は数えない）。
  床の窓（画面の高さ 0.60〜0.82）の切どうし = 揺れの床（段 1c と同じ窓）。白飛び = 3 色とも 250 以上の画素の割合。
  ロックの印の前と後 = 同じラン（shot_H2）の段 1c の弾（o）と段 1d の弾（h）。
  線: 場 ≥ 20 %・弾（1.65 秒以降）≥ 1 %・印 > 0.05 %・床の窓の切どうし ≤ 0.05 %・白飛びの切と入の差 ≤ 0.1 ポイント。
使い方: py -3 -X utf8 fxdiff_s1d.py  → 最後の行 [FXDIFF] ✅/🔴"""
import sys
import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = "C:/xgear_tools/ri1s1d/"


def L(d, n):
    return np.asarray(Image.open("%sshot_%s/%s_s_1_start.png" % (ROOT, d, n)).convert("RGB"), dtype=np.int16)


def diff(a, b):
    return np.abs(a - b).max(axis=2) >= 24


def white(a):
    return 100.0 * float(((a[..., 0] >= 250) & (a[..., 1] >= 250) & (a[..., 2] >= 250)).mean())


ok = True
rows = []
res = {}
for R, items, label in (("CF", ["s160", "s500", "f500", "e500"], "昼・赤"), ("CN", ["s160", "s500", "h060", "h165", "h260", "f500"], "夜・赤"),
                        ("CB", ["s160", "s500", "h035", "h165", "h260", "f500"], "昼・青")):
    o = L(R, "off"); o2 = L(R, "off2")
    shake = diff(o, o2)
    h = o.shape[0]
    floor = diff(o[int(0.60 * h):int(0.82 * h)], o2[int(0.60 * h):int(0.82 * h)])
    fl = 100.0 * float(floor.mean())
    parts = []
    for n in items:
        v = 100.0 * float((diff(o, L(R, n)) & ~shake).mean())
        res[(R, n)] = v
        parts.append("%s %.2f %%" % (n, v))
        if n.startswith("s") or n.startswith("f") or n.startswith("e"):
            ok &= v >= 20.0 if n.startswith("s") else v >= 10.0
        elif n in ("h035", "h060"):
            ok &= v > 0.05
        else:
            ok &= v >= 1.0
    wo, ws = white(o), white(L(R, "s500"))
    ok &= fl <= 0.05 and abs(ws - wo) <= 0.1
    rows.append("%s（揺れ %.2f %% を除く）: %s ｜ 床の窓の切どうし %.3f %% ｜ 白飛び 切 %.2f %%・入 %.2f %%" % (label, 100.0 * float(shake.mean()), "・".join(parts), fl, wo, ws))
# ロックの印の前と後（同じラン）
o = L("H2", "off"); shake = diff(o, L("H2", "off2"))
mk = []
ma, mb = [], []
for t in ("020", "035", "060"):
    a = 100.0 * float((diff(o, L("H2", "o" + t)) & ~shake).mean())
    b = 100.0 * float((diff(o, L("H2", "h" + t)) & ~shake).mean())
    ma.append(a); mb.append(b)
    mk.append("%s 秒 段 1c %.2f %% → 段 1d %.2f %%" % (t[0] + "." + t[1:], a, b))
    ok &= b < a
rows.append("ロックの印（同じラン shot_H2・揺れを除く）: " + "・".join(mk))
for r in rows:
    print("  " + r)
print("[FXDIFF] %s 見えの 切 / 入 ｜ 場（足元）%.1f〜%.1f %%・16 m 先 %.1f〜%.1f %%・弾 %.1f〜%.1f %%・ロックの印 %.2f〜%.2f %%（同じランの段 1c の印 %.2f〜%.2f %% → 段 1d %.2f〜%.2f %%）｜ 床の窓の切どうし ≤ 0.05 %% ｜ 白飛びは切と入で同じ" % (
    "✅" if ok else "🔴",
    min(v for (R, n), v in res.items() if n in ("s160", "s500")), max(v for (R, n), v in res.items() if n in ("s160", "s500")),
    min(v for (R, n), v in res.items() if n == "f500"), max(v for (R, n), v in res.items() if n == "f500"),
    min(v for (R, n), v in res.items() if n in ("h165", "h260")), max(v for (R, n), v in res.items() if n in ("h165", "h260")),
    min(v for (R, n), v in res.items() if n in ("h035", "h060")), max(v for (R, n), v in res.items() if n in ("h035", "h060")),
    min(ma), max(ma), min(mb), max(mb)))
