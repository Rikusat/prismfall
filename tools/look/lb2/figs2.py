# -*- coding: utf-8 -*-
"""L-B 段 1・2 の書き出し: 固定 F2（v3）の 4 枚（見え・ジオメトリ・差分・前後）+ 走行の前後 + vA の前後。使い方: py -3 figs2.py <枚の dir> <出力の dir>
   状態: A = 既定（段 1 + 2）/ B1 = 段 1 だけ（xgear.LB 127）/ B2 = L-B の前（xgear.LB 0）/ B3 = ジオメトリ"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
d, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
def fr(n, s):
    c = [q for q in glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s))) if os.path.basename(q).split("_", 2)[2] == "%s_%s.png" % (n, s)]
    return Image.open(c[0]).convert("RGB")
try:
    font = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 26)
except OSError:
    font = ImageFont.load_default()
def lab(im, t):
    im = im.copy()
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, im.width, 40], fill=(12, 10, 24))
    dr.text((10, 5), t, fill=(255, 235, 170), font=font)
    return im
def row(ims):
    W = sum(i.width for i in ims)
    sh = Image.new("RGB", (W, ims[0].height))
    x = 0
    for i in ims:
        sh.paste(i, (x, 0)); x += i.width
    return sh
def col(ims):
    sh = Image.new("RGB", (ims[0].width, sum(i.height for i in ims)))
    y = 0
    for i in ims:
        sh.paste(i, (0, y)); y += i.height
    return sh
a, s1, z, g = fr("v3", "A"), fr("v3", "B1"), fr("v3", "B2"), fr("v3", "B3")
lab(a, "L-B 段 1 + 2（既定）— 固定 F2（v3）").save(os.path.join(out, "LB2_1_F2_look.jpg"), quality=90)
lab(g, "ジオメトリ（類の色）— 固定 F2（v3）").save(os.path.join(out, "LB2_2_F2_geometry.jpg"), quality=90)
df = np.abs(np.asarray(a).astype(np.int16) - np.asarray(z).astype(np.int16)).max(-1)
vis = np.zeros((df.shape[0], df.shape[1], 3), np.uint8)
vis[..., 0] = np.clip(df * 4, 0, 255); vis[..., 1] = np.clip(df * 2, 0, 255); vis[..., 2] = (np.asarray(z).mean(-1) * 0.35).astype(np.uint8)
lab(Image.fromarray(vis), "差分（L-B の前 ↔ 段 1 + 2・明るいほど違う・変わった画素 %.0f%%）" % (100.0 * (df > 12).mean())).save(os.path.join(out, "LB2_3_F2_diff.jpg"), quality=90)
h = lambda im: im.resize((im.width // 2, im.height // 2))
row([lab(h(z), "L-B の前（xgear.LB 0）"), lab(h(s1), "段 1 だけ（xgear.LB 127）"), lab(h(a), "段 1 + 2（既定）")]).save(os.path.join(out, "LB2_4_F2_before_after.jpg"), quality=90)
rows = []
for n, cap in (("d1", "走行: 出撃点"), ("d2m", "走行: 中央レーン"), ("osw", "走行: 外環の道")):
    rows.append(row([lab(h(fr(n, "B2")), cap + " — L-B の前"), lab(h(fr(n, "B1")), "段 1 だけ"), lab(h(fr(n, "A")), "段 1 + 2")]))
col(rows).save(os.path.join(out, "LB2_5_drive_before_after.jpg"), quality=88)
row([lab(h(fr("vA", "B2")), "vA — L-B の前"), lab(h(fr("vA", "B1")), "段 1 だけ"), lab(h(fr("vA", "A")), "段 1 + 2")]).save(os.path.join(out, "LB2_6_vA_before_after.jpg"), quality=90)
print("saved 6")
