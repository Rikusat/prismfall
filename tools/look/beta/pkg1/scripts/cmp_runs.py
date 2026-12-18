# -*- coding: utf-8 -*-
"""PKG1: 撮るリグの 2 本（置き場 2 つ）を場面ごとに比べる。基準の道具（xgear_cc_hudfreeze.py）と同じ数え方（差 > 24・塊 ≥ 16 画素の和）。
  使い方: py -3 -X utf8 cmp_runs.py <置き場 A> <置き場 B> [--rect x0,y0,x1,y1 名前]... [--sheet <出す png> --scene <場面>]
  出す物: 場面ごとに 全画面の塊の和・基準の覆いの外の塊の和・名指しの四角の中の変わった画素。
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


def blobs(m):
    lab, n = ndimage.label(m, structure=np.ones((3, 3), bool))
    if n == 0:
        return 0, 0, 0
    sz = ndimage.sum(m, lab, range(1, n + 1))
    big = sz[sz >= COMP]
    return int(big.sum()), int(big.max()) if big.size else 0, int(big.size)


def mask_for(scene):
    for g in ("day", "night", "resp"):
        p = os.path.join(BASE, "mask_%s_%s.png" % (g, scene))
        if os.path.exists(p):
            return np.asarray(Image.open(p).convert("L")) > 0
    return None


def main():
    a, b = sys.argv[1], sys.argv[2]
    rects = []
    args = sys.argv[3:]
    sheet = scene_s = None
    i = 0
    while i < len(args):
        if args[i] == "--rect":
            rects.append((tuple(int(v) for v in args[i + 1].split(",")), args[i + 2])); i += 3
        elif args[i] == "--sheet":
            sheet = args[i + 1]; i += 2
        elif args[i] == "--scene":
            scene_s = args[i + 1]; i += 2
        else:
            i += 1
    names = sorted(os.path.basename(p) for p in glob.glob(os.path.join(a, "*_s_1_start.png")))
    tot = 0
    for nm in names:
        pb = os.path.join(b, nm)
        if not os.path.exists(pb):
            print("  — %s: B に無い" % nm); continue
        scene = nm.replace("_s_1_start.png", "")
        if scene.startswith("sl_w"):
            continue
        A, B = load(os.path.join(a, nm)), load(pb)
        if A.shape != B.shape:
            print("  🔴 %s: 大きさが違う %s / %s" % (scene, A.shape, B.shape)); continue
        ch = np.abs(A - B).max(axis=2) > TH
        s_all = blobs(ch)
        mk = mask_for(scene)
        s_out = blobs(ch & ~mk) if mk is not None else (-1, -1, -1)
        extra = ""
        for (x0, y0, x1, y1), rn in rects:
            extra += " ｜ %s の中 %d 画素" % (rn, int(ch[y0:y1, x0:x1].sum()))
        tot += s_all[0]
        print("  %s %-12s 全画面の塊の和 %6d（最大 %5d・数 %3d）｜ 基準の覆いの外 %s%s" % ("✅" if s_all[0] == 0 else "・", scene, s_all[0], s_all[1], s_all[2], ("%5d" % s_out[0]) if s_out[0] >= 0 else "（覆い無し）", extra))
        if sheet and scene == scene_s:
            v = np.zeros(A.shape, "uint8"); v[ch] = (255, 0, 255)
            w, h = A.shape[1], A.shape[0]
            sh = Image.new("RGB", (w * 3 + 20, h), (30, 30, 30))
            sh.paste(Image.fromarray(A.astype("uint8")), (0, 0)); sh.paste(Image.fromarray(B.astype("uint8")), (w + 10, 0)); sh.paste(Image.fromarray(v), (2 * w + 20, 0))
            sh.resize((1900, int(h * 1900 / sh.size[0])), Image.LANCZOS).save(sheet)
    print("[CMP] %s と %s: 全場面の塊の和の合計 %d" % (os.path.basename(a.rstrip("/\\")), os.path.basename(b.rstrip("/\\")), tot))


if __name__ == "__main__":
    main()
