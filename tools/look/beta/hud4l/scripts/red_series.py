# -*- coding: utf-8 -*-
"""HUD4l 手順 4（併せて）: red_list.py の撮り（色を赤へ替えてから 3・7・11・… コマ後の枚が並ぶ）を読む。
  ① HUD あり（r00・r02・…）と HUD なし（h01・h03・…）の各枚と、いちばん後の枚の差（色の差 > 24 の画素の数 = 基準の道具と同じ閾値）
  ② 「前の基準と今の基準で変わった所」（覆いの外・red_prevnew.py と同じ画素）の色の平均が、コマとともにどう動くか
  ③ 1 本目の枚（3 コマ後）と前の基準・いちばん後の枚（67 コマ後）と今の基準の差（同じ撮り方なら近いはず）
  使い方: py -3 -X utf8 red_series.py <撮った置き場> <day|night> [<出す jpg>]"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools")
import xgear_cc_hudfreeze as hf  # noqa: E402

d, g = sys.argv[1], sys.argv[2]
jpg = sys.argv[3] if len(sys.argv) > 3 else ""
sc = "day_hud_red" if g == "day" else "night_kill_red"
PREV = r"C:\xgear_tools\hud4k\baseline_prev"
prev = hf.load(os.path.join(PREV, sc + ".png"))
now = hf.load(os.path.join(hf.BASE_DIR, sc + ".png"))
M = np.asarray(Image.open(os.path.join(hf.BASE_DIR, "mask_" + sc + ".png")).convert("L")) > 127
LINE = hf.changed(prev, now) & ~M          # 前の基準と今の基準で変わった画素（覆いの外）
print("%s: 前の基準と今の基準で変わった画素（覆いの外）= %d 個" % (sc, int(LINE.sum())))


def shot(name):
    p = hf.shot(d, name)
    return hf.load(p) if p else None


names = ["r%02d" % k for k in range(0, 18, 2)] + ["h%02d" % k for k in range(1, 18, 2)]
frames = {n: 3 + 4 * int(n[1:]) for n in names}
ims = {n: shot(n) for n in names}
miss = [n for n in names if ims[n] is None]
if miss:
    print("🔴 枚が無い:", miss)
lastr, lasth = ims["r16"], ims["h17"]
print("コマ（替えてから）｜ 枚 ｜ いちばん後の枚との差（> 24 の画素・覆いの外 / 全部）｜ 変わった所の色の平均 (R,G,B)")
rows = []
for n in sorted(names, key=lambda x: frames[x]):
    a = ims[n]
    if a is None:
        continue
    ref = lastr if n[0] == "r" else lasth
    ch_out = int((hf.changed(a, ref) & ~M).sum())
    ch_all = int(hf.changed(a, ref).sum())
    c = a[LINE].mean(0) if LINE.any() else np.zeros(3)
    rows.append((frames[n], n, ch_out, ch_all, c))
    print("%3d コマ ｜ %s（HUD %s）｜ %6d / %6d ｜ (%5.1f, %5.1f, %5.1f)" % (frames[n], n, "あり" if n[0] == "r" else "なし", ch_out, ch_all, c[0], c[1], c[2]))
for lab, a, b in (("3 コマ後の枚（r00） と 前の基準", ims["r00"], prev), ("67 コマ後の枚（r16） と 今の基準", ims["r16"], now), ("3 コマ後の枚（r00） と 今の基準", ims["r00"], now)):
    if a is None:
        continue
    r = hf.compare(b, a, M)
    print("%s ｜ 覆いの外 = 塊の和 %d・最大 %d・数 %d ｜ 変わった画素 %d" % (lab, r["sum"], r["max"], r["n"], int((hf.changed(a, b) & ~M).sum())))
pb, pn = prev[LINE].mean(0), now[LINE].mean(0)
print("参考: 変わった所の色の平均 = 前の基準 (%.1f, %.1f, %.1f) / 今の基準 (%.1f, %.1f, %.1f)" % (pb[0], pb[1], pb[2], pn[0], pn[1], pn[2]))
if jpg and LINE.any():
    ys, xs = np.where(LINE)
    x0, x1 = max(0, xs.min() - 60), min(1920, xs.max() + 60)
    y0, y1 = max(0, ys.min() - 40), min(1080, ys.max() + 40)
    pick = [n for n in ("r00", "h01", "r02", "r04", "r08", "r16") if ims.get(n) is not None]
    F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
    sc_ = 2
    cw, chh = (x1 - x0) * sc_, (y1 - y0) * sc_
    sheet = Image.new("RGB", (cw, (chh + 28) * (len(pick) + 2)), (16, 16, 20))
    dr = ImageDraw.Draw(sheet)
    lst = [("前の基準（HUD4j まで）", prev)] + [("%s = 替えて %d コマ後（HUD %s）" % (n, frames[n], "あり" if n[0] == "r" else "なし"), ims[n]) for n in pick] + [("今の基準（HUD4k）", now)]
    for i, (t, a) in enumerate(lst):
        im = Image.fromarray(a[y0:y1, x0:x1].astype(np.uint8)).resize((cw, chh), Image.NEAREST)
        sheet.paste(im, (0, i * (chh + 28) + 28))
        dr.text((6, i * (chh + 28) + 4), t, fill=(235, 235, 235), font=F)
    sheet.save(jpg, quality=90)
    print("画 =", jpg, "（切り出し x %d〜%d・y %d〜%d・2 倍）" % (x0, x1, y0, y1))
