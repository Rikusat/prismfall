# -*- coding: utf-8 -*-
"""HUD4i: 基準の枚と 1 本のランの場面を比べて、覆いの外で変わった塊の場所（箱）を出し、箱ごとに 基準 / ラン / 差 を 4 倍で並べる。
  使い方: py -3 -X utf8 where_diff.py <組 day|night|resp> <ランの置き場> <出す置き場> [場面...]
"""
import os
import sys
import glob
import numpy as np
from PIL import Image
from scipy import ndimage

BASE = "C:/UE/XGear5/Saved/Screenshots/XGearCCHudBaseline"
TH, COMP = 24, 16


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def main():
    grp, run, out = sys.argv[1], sys.argv[2], sys.argv[3]
    only = sys.argv[4:]
    os.makedirs(out, exist_ok=True)
    for pb in sorted(glob.glob(os.path.join(run, "*_s_1_start.png"))):
        scene = os.path.basename(pb).replace("_s_1_start.png", "")
        if scene.startswith("sl_w") or (only and scene not in only):
            continue
        pa = os.path.join(BASE, "%s_%s.png" % (grp, scene))
        pm = os.path.join(BASE, "mask_%s_%s.png" % (grp, scene))
        if not os.path.exists(pa):
            continue
        A, B = load(pa), load(pb)
        mk = (np.asarray(Image.open(pm).convert("L")) > 0) if os.path.exists(pm) else np.zeros(A.shape[:2], bool)
        ch = (np.abs(A - B).max(axis=2) > TH) & ~mk
        lab, n = ndimage.label(ch, structure=np.ones((3, 3), bool))
        tot = 0
        boxes = []
        for i, sl in enumerate(ndimage.find_objects(lab)):
            sz = int((lab[sl] == i + 1).sum())
            if sz >= COMP:
                tot += sz
                boxes.append((sz, sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
        boxes.sort(reverse=True)
        print("%s/%s: 覆いの外の塊の和 %d・塊 %d 個" % (grp, scene, tot, len(boxes)))
        for sz, x0, y0, x1, y1 in boxes[:12]:
            print("    %4d 画素  箱 (%d,%d)-(%d,%d)" % (sz, x0, y0, x1, y1))
        if not boxes:
            continue
        # まとめの箱（全部の塊を含む・余白 24）
        x0 = max(0, min(b[1] for b in boxes) - 24); y0 = max(0, min(b[2] for b in boxes) - 24)
        x1 = min(A.shape[1], max(b[3] for b in boxes) + 24); y1 = min(A.shape[0], max(b[4] for b in boxes) + 24)
        if (x1 - x0) > 480 or (y1 - y0) > 270:
            sz, bx0, by0, bx1, by1 = boxes[0]
            x0, y0, x1, y1 = max(0, bx0 - 40), max(0, by0 - 40), min(A.shape[1], bx1 + 40), min(A.shape[0], by1 + 40)
        k = 4
        w, h = x1 - x0, y1 - y0
        v = B[y0:y1, x0:x1].astype("uint8").copy() // 3
        v[ch[y0:y1, x0:x1]] = (255, 0, 255)
        v[mk[y0:y1, x0:x1] & ~ch[y0:y1, x0:x1]] //= 2
        sh = Image.new("RGB", (w * k * 3 + 20, h * k), (30, 30, 30))
        for j, im in enumerate((A[y0:y1, x0:x1].astype("uint8"), B[y0:y1, x0:x1].astype("uint8"), v)):
            sh.paste(Image.fromarray(im).resize((w * k, h * k), Image.NEAREST), (j * (w * k + 10), 0))
        if sh.size[0] > 1900:
            sh = sh.resize((1900, int(sh.size[1] * 1900 / sh.size[0])), Image.NEAREST)
        sh.save(os.path.join(out, "where_%s_%s.png" % (grp, scene)))
        print("    画 = where_%s_%s.png（箱 %d,%d-%d,%d・左 基準 / 中 ラン / 右 差）" % (grp, scene, x0, y0, x1, y1))


if __name__ == "__main__":
    main()
