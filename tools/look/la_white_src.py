# -*- coding: utf-8 -*-
"""L-A: 白い小さな塊（L* > 95・彩度 C < 6・2〜40 画素 = la_metrics ⑤）の出どころを、同じランの型抜きで分ける。

  Ric の裁定「白い照り返しを出さない」の確かめ = 白い塊が「照り返し（床・構造物の鏡面の点）」か「発光の芯（コア・結晶・光の輪）」かを名指しする。
  型抜き = 同じランの印の状態（tools/c2n/kit/ue_mark_frac.marked）: コア / 結晶 / 光の輪 B / 構造物 / 全部（= 空の型抜き）。床 = 全部 − 他の印 − 空（走る面ほか）。
  使い方: py -3 -X utf8 tools/look/la_white_src.py <框の dir> --frames d1,d6,ge,... --states A,B1 --off B7 --core B11 --crystal B12 --ring B13 --struct B8 --all B9
"""
import argparse
import glob
import os
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "c2n", "kit"))
from ue_mark_frac import _lab, marked  # noqa: E402


def f(d, n, s):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s))))
    return c[0] if c else None


def dil(m, k=5):
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) > 127


def blobs(mask, lo=2, hi=40):
    H, W = mask.shape
    seen = np.zeros_like(mask)
    out = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        q = deque([(y, x)])
        seen[y, x] = True
        pts = []
        while q:
            cy, cx = q.popleft()
            pts.append((cy, cx))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        if lo <= len(pts) <= hi:
            out.append(pts)
    return out


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:   # 呼び出し側が出力を写しているとき（la_c168）
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--frames", default="d1,d2m,d3m,d6,m2,gw,ge,osw,ose")
    ap.add_argument("--states", default="A,B1")
    ap.add_argument("--off", default="B7")
    ap.add_argument("--core", default="B11")
    ap.add_argument("--crystal", default="B12")
    ap.add_argument("--ring", default="B13")
    ap.add_argument("--struct", default="B8")
    ap.add_argument("--all", default="B9")
    a = ap.parse_args()
    tot = {}
    for fn in [x for x in a.frames.split(",") if x]:
        p0 = f(a.dir, fn, a.off)
        if not p0:
            continue
        m = {k: marked(p0, f(a.dir, fn, getattr(a, k))) for k in ("core", "crystal", "ring", "struct", "all")}
        glow = dil(m["core"] | m["crystal"] | m["ring"], 7)
        struct = dil(m["struct"], 3) & ~glow
        sky = ~dil(m["all"], 3)
        floor = ~glow & ~struct & ~sky
        row = []
        for st in [x for x in a.states.split(",") if x]:
            lab = _lab(np.asarray(Image.open(f(a.dir, fn, st)).convert("RGB")))
            L, C = lab[..., 0], np.hypot(lab[..., 1], lab[..., 2])
            bl = blobs((L > 95) & (C < 6))
            cnt = {"発光（コア・結晶・輪）": 0, "構造物": 0, "床ほか": 0, "空": 0}
            for pts in bl:
                y, x = pts[len(pts) // 2]
                k = "発光（コア・結晶・輪）" if glow[y, x] else "構造物" if struct[y, x] else "空" if sky[y, x] else "床ほか"
                cnt[k] += 1
            for k, v in cnt.items():
                tot.setdefault(st, {}).setdefault(k, 0)
                tot[st][k] += v
            row.append("%s %d（%s）" % (st, len(bl), "・".join("%s %d" % (k, v) for k, v in cnt.items())))
        print("[LA-WHITE] %-4s %s" % (fn, " ｜ ".join(row)))
    for st, c in tot.items():
        print("[LA-WHITE] 合計 %s = %d ｜ %s" % (st, sum(c.values()), "・".join("%s %d" % (k, v) for k, v in c.items())))


if __name__ == "__main__":
    main()
