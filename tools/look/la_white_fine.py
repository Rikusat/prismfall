# -*- coding: utf-8 -*-
"""L-A §1: 白い小さな塊（L* > 95・彩度 < 6・2〜40 画素）の出どころを類の型抜きで細かく分ける（la_white_src の「床ほか」を割る）。

  型抜き = 同じランの印（ue_mark_frac.marked）。塊の代表点が乗る型抜きで振り分ける（重なりは上の行が優先）:
    発光の芯（コア・結晶・輪 B・制圧の線）> 白い光の線と輪 A（GLOW_W）> 構造物 > 走る面（ROAD・PLAZA・ARENA）> 陣地（BASE・チームの光）> 地形と水 > 空と機体（どの類にも乗らない）
  使い方: py -3 -X utf8 tools/look/la_white_fine.py <框の dir> --states A,B1,A2 [ラン 8 の並び = 既定]
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "c2n", "kit"))
from ue_mark_frac import _lab, marked  # noqa: E402
from la_white_src import blobs  # noqa: E402

ORDER = [("発光の芯", "B7", 7), ("白い光の線と輪A", "B3", 5), ("構造物", "B8", 3), ("走る面", "B4", 3), ("陣地", "B5", 3), ("地形と水", "B6", 3)]


def f(d, n, s):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s))))
    return c[0] if c else None


def dil(m, k):
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) > 127


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--frames", default="d1,d3m,d6,m2,gw,ge,osw,ose")
    ap.add_argument("--states", default="A,B1,A2")
    ap.add_argument("--off", default="B2")
    ap.add_argument("--all", default="B9")
    a = ap.parse_args()
    tot = {}
    for fn in [x for x in a.frames.split(",") if x]:
        p0 = f(a.dir, fn, a.off)
        if not p0:
            continue
        masks = [(nm, dil(marked(p0, f(a.dir, fn, s)), k)) for nm, s, k in ORDER]
        anyk = dil(marked(p0, f(a.dir, fn, a.all)), 3)
        row = []
        for st in [x for x in a.states.split(",") if x]:
            lab = _lab(np.asarray(Image.open(f(a.dir, fn, st)).convert("RGB")))
            L, C = lab[..., 0], np.hypot(lab[..., 1], lab[..., 2])
            cnt = {nm: 0 for nm, _, _ in ORDER}
            cnt["空と機体"] = 0
            for pts in blobs((L > 95) & (C < 6)):
                y, x = pts[len(pts) // 2]
                for nm, m in masks:
                    if m[y, x]:
                        cnt[nm] += 1
                        break
                else:
                    cnt["空と機体" if not anyk[y, x] else "地形と水"] += 1
            # 🔴 照り返しの面積（大きさを問わない）= 2〜40 画素の塊だけを数えると、広い照り返しの円盤（> 40 画素）は見えない（狭めた検査 = docs/56 §5.149）
            fm = [m for nm, m in masks if nm == "走る面"][0]
            cnt["走る面の白い面積"] = int(((L > 95) & (C < 6) & fm).sum())
            for k, v in cnt.items():
                tot.setdefault(st, {}).setdefault(k, 0)
                tot[st][k] += v
            row.append("%s %d（%s）" % (st, sum(cnt.values()), "・".join("%s %d" % (k, v) for k, v in cnt.items() if v)))
        print("[LA-WHITE-FINE] %-4s %s" % (fn, " ｜ ".join(row)))
    for st, c in tot.items():
        print("[LA-WHITE-FINE] 合計 %s = %d ｜ %s" % (st, sum(c.values()), " / ".join("%s %d" % (k, v) for k, v in c.items())))


if __name__ == "__main__":
    main()
