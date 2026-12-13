# -*- coding: utf-8 -*-
"""tune9 段 2（docs/78 §5z-36）: もや（機体の写し）の前と後 = 撮る口 14 の同じ瞬間の 有り（hz_on・hz_on2）/ 無し（hz_off・hz_off2）。
   変わった画素 = 2 組とも（on−off と on2−off2 の両方）しきいを越える画素。床 = 同じ口の 2 枚（off−off2・on−on2）でしきいを越える画素（1 フレームの揺れ）。
   変わった画素を塊に分け、各塊の外枠と面積を出す。並べた画（有り | 無し）を塊の周りで切り出して JPG に。
   py -3 -X utf8 t9_haze.py <撮った dir> <出力 dir> [しきい = 10]"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
src, out = sys.argv[1], sys.argv[2]
th = int(sys.argv[3]) if len(sys.argv) > 3 else 10
os.makedirs(out, exist_ok=True)


def rd(n):
    p = os.path.join(src, n)
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16) if os.path.exists(p) else None


names = sorted({f[len("hz_on_"):-4] for f in os.listdir(src) if f.startswith("hz_on_") and f.endswith(".png")})
rows = []
for nm in names:
    on, off, on2, off2 = rd("hz_on_%s.png" % nm), rd("hz_off_%s.png" % nm), rd("hz_on2_%s.png" % nm), rd("hz_off2_%s.png" % nm)
    if any(x is None for x in (on, off, on2, off2)):
        print("🔴", nm, "4 枚がそろわない")
        continue
    d1 = np.abs(on - off).max(axis=2)
    d2 = np.abs(on2 - off2).max(axis=2)
    fl = np.maximum(np.abs(off - off2).max(axis=2), np.abs(on - on2).max(axis=2))
    ch = (d1 > th) & (d2 > th)
    nfl = int((fl > th).sum())
    lab, n = ndimage.label(ndimage.binary_dilation(ch, iterations=3))
    blobs = []
    for k in range(1, n + 1):
        m = (lab == k) & ch
        a = int(m.sum())
        if a < 30:
            continue
        ys, xs = np.nonzero(m)
        blobs.append((a, int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()), float(d1[m].mean())))
    blobs.sort(reverse=True)
    tot = int(ch.sum())
    rows.append((nm, tot, nfl, blobs))
    desc = " ・ ".join("%d 画素 x %d〜%d y %d〜%d（差の平均 %.0f）" % (a, x0, x1, y0, y1, md) for a, x0, y0, x1, y1, md in blobs[:4])
    print("%s: 変わった %d 画素（床 %d）｜ 塊 %d: %s" % (nm, tot, nfl, len(blobs), desc or "無し"))
    # 並べた画: 有り | 無し（全体を半分に）+ 大きい塊の周りの等倍の切り出し
    H, W = on.shape[:2]
    a_on = Image.fromarray(on.astype(np.uint8)); a_off = Image.fromarray(off.astype(np.uint8))
    half = (W // 2, H // 2)
    sheet = Image.new("RGB", (W, H // 2 + 28), (20, 20, 24))
    sheet.paste(a_on.resize(half), (0, 28)); sheet.paste(a_off.resize(half), (W // 2, 28))
    dr = ImageDraw.Draw(sheet)
    dr.text((8, 6), "%s  ON (xgear.CCFxStatusShell 1 = before)" % nm, fill=(255, 230, 120))
    dr.text((W // 2 + 8, 6), "OFF (xgear.CCFxStatusShell 0 = after)", fill=(160, 230, 255))
    for a, x0, y0, x1, y1, md in blobs[:4]:
        for ox in (0, W // 2):
            dr.rectangle([ox + x0 // 2 - 3, 28 + y0 // 2 - 3, ox + x1 // 2 + 3, 28 + y1 // 2 + 3], outline=(255, 60, 60))
    sheet.save(os.path.join(out, "hz_%s_full.jpg" % nm), quality=90)
    if blobs:
        a, x0, y0, x1, y1, md = blobs[0]
        mx, my = max(40, (x1 - x0) // 3), max(40, (y1 - y0) // 3)
        bx0, by0, bx1, by1 = max(0, x0 - mx), max(0, y0 - my), min(W, x1 + mx), min(H, y1 + my)
        c_on, c_off = a_on.crop((bx0, by0, bx1, by1)), a_off.crop((bx0, by0, bx1, by1))
        k = max(1, min(3, 560 // max(1, bx1 - bx0)))
        cw, chh = (bx1 - bx0) * k, (by1 - by0) * k
        cs = Image.new("RGB", (cw * 2 + 6, chh + 24), (20, 20, 24))
        cs.paste(c_on.resize((cw, chh), Image.NEAREST), (0, 24)); cs.paste(c_off.resize((cw, chh), Image.NEAREST), (cw + 6, 24))
        d2r = ImageDraw.Draw(cs)
        d2r.text((6, 5), "%s ON x%d" % (nm, k), fill=(255, 230, 120)); d2r.text((cw + 12, 5), "OFF", fill=(160, 230, 255))
        cs.save(os.path.join(out, "hz_%s_crop.jpg" % nm), quality=92)
with open(os.path.join(out, "haze_sum.txt"), "w", encoding="utf-8") as fh:
    for nm, tot, nfl, blobs in rows:
        fh.write("%s\t%d\t%d\t%d\t%s\n" % (nm, tot, nfl, len(blobs), ";".join("%d@%d,%d-%d,%d" % (a, x0, y0, x1, y1) for a, x0, y0, x1, y1, md in blobs[:6])))
print("出力", out, len(rows), "瞬間")
