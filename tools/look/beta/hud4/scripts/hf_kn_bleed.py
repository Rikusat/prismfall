# -*- coding: utf-8 -*-
"""HUD4f（網の監査 HUD4f の U-1）: 撃破の知らせ・倒された時の札の「はみ出し」を画素で数える。
  変わった画素 = 札あり − 札なし（時間を止めた同じ瞬間・札なしの枚 2 枚のどちらとも違う画素だけ = 世界のちらつきを数えない）。
  数える窓 = 板の箱の和を横 60・縦 12 画素ふくらませた所（板より 26 画素下の世界の揺れ〔kn_enter・kn_rep の y 668〜680・差 13〜24〕を数えない）。形 = その枚の [CC-HUD4-RECT]（xgear.CCHud4RectLog 2）の kill_notice の板（すりガラス = 板の形の絵を 3 つ割りで置く）と線の切れ（UV つき）の和を 2 画素ふくらませた所。
  はみ出し = 形の外で変わった画素（3 画素以上の塊）。証人 = 形の内で変わった画素。陰性対照 = xgear.CCHudAuditBad 64（板の右の外の赤い四角）が名指しで落ちる事。
  使い方: py -3 -X utf8 kn_bleed.py <撮影の dir> <札なし 1> <札なし 2> <札あり（RectLog の順）,…>"""
import re
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

D, OFF1, OFF2 = sys.argv[1], sys.argv[2], sys.argv[3]
ONS = sys.argv[4].split(",")
G = "C:/Users/佐藤　陸/prismfall/prismfall/assets/ui/core_conquest/_game/"
MASK = np.asarray(Image.open(G + "T_CC_H4_kill_notice_mask.png").convert("RGBA"))[..., 3] / 255.0
LINE = np.asarray(Image.open(G + "T_CC_H4_kill_notice.png").convert("RGBA"))[..., 3] / 255.0
TH, TW = MASK.shape
CAP = 70.0
RE = re.compile(r"形 (\d+) 絵 (H4_kill_notice\S*) 絵2 \S+ 位置 ([\d.\-]+) ([\d.\-]+) 大きさ ([\d.]+) ([\d.]+) 割り ([\d.]+) [\d.]+ ([\d.]+) [\d.]+ 鏡 \d 切り ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)")

frames, cur = [], []
for l in open(D + "/ue.log", encoding="utf-8", errors="replace"):
    if "[CC-HUD4-RECT]" not in l:
        continue
    if "このフレームの終わり" in l:
        frames.append(cur)
        cur = []
        continue
    m = RE.search(l)
    if m:
        cur.append(m.groups())
frames = [f for f in frames if f]
picked = frames[0::2]   # 札ありの項目ごとに 2 フレーム（同じ瞬間）= 1 フレーム目
if len(picked) < len(ONS):
    print("🔴 RECT の組が足りない: %d 組 / 項目 %d" % (len(picked), len(ONS)))


def lum(p):
    a = np.asarray(Image.open("%s/%s_s_1_start.png" % (D, p)).convert("RGB")).astype(float)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def shape(rects, Hs, Ws):
    S = np.zeros((Hs, Ws), bool)
    for (kind, tex, x, y, w, h, ml, mr, u0, v0, u1, v1) in rects:
        x, y, w, h = float(x), float(y), float(w), float(h)
        u0, v0, u1, v1 = float(u0), float(v0), float(u1), float(v1)
        X0, X1, Y0, Y1 = int(np.floor(x)), int(np.ceil(x + w)), int(np.floor(y)), int(np.ceil(y + h))
        ys, xs = np.mgrid[max(0, Y0):min(Hs, Y1), max(0, X0):min(Ws, X1)]
        if xs.size == 0:
            continue
        ky = h / TH
        v = np.clip(((ys + 0.5 - y) / ky).astype(int), 0, TH - 1)
        if kind == "9":   # すりガラス = 板の形の絵を 3 つ割り（左右の端 70 画素は伸ばさない）
            dx = xs + 0.5 - x
            cl = CAP * ky
            mid = max(1e-3, w - 2 * cl)
            u = np.where(dx < cl, dx / ky, np.where(dx > w - cl, TW - (w - dx) / ky, CAP + (dx - cl) * (TW - 2 * CAP) / mid))
            A = MASK[v, np.clip(u.astype(int), 0, TW - 1)]
        else:             # 線の切れ = 絵の UV の [u0, u1)
            u = (u0 + (xs + 0.5 - x) / w * (u1 - u0)) * TW
            A = LINE[v, np.clip(u.astype(int), 0, TW - 1)]
        S[ys, xs] |= A > 0.02
    return ndimage.binary_dilation(S, iterations=2)


L1, L2 = lum(OFF1), lum(OFF2)
print("枚 | 形の内で変わった画素（証人）| 形の外で変わった画素 | うち 3 画素以上の塊 | 外の差の合計 | 判定")
for i, on in enumerate(ONS):
    Lo = lum(on)
    rects = picked[i] if i < len(picked) else []
    S = shape(rects, Lo.shape[0], Lo.shape[1])
    ch = (np.abs(Lo - L1) > 10) & (np.abs(Lo - L2) > 10)
    inside = int((ch & S).sum())
    W = np.zeros_like(S)   # 数える窓 = 板の箱の和を横 60・縦 12 画素ふくらませた所（板の縁のはみ出しを数える。遠くの HUD の実時間の動き〔印の脈など〕は時間を止めても揺れる = 数えない）
    for (kind, tex, x, y, w, h, *_r) in rects:
        x, y, w, h = float(x), float(y), float(w), float(h)
        W[max(0, int(y) - 12):int(y + h) + 12, max(0, int(x) - 60):int(x + w) + 60] = True
    out = ch & ~S & W
    lab, n = ndimage.label(out)
    big = np.zeros_like(out)
    if n:
        sz = ndimage.sum(out, lab, range(1, n + 1))
        for k, s in enumerate(sz, 1):
            if s >= 3:
                big |= lab == k
    tot = float(np.abs(Lo - L1)[big].sum())
    ok = inside > 0 and int(big.sum()) == 0
    print("%s | %d | %d | %d | %.0f | %s（RECT %d 本）" % (on, inside, int(out.sum()), int(big.sum()), tot, "✅" if ok else "❌", len(rects)))
