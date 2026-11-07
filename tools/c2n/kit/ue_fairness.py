# -*- coding: utf-8 -*-
"""C-2N-B: 建てた盤面の光の公平（陣営の明るさの差）を UE の框で測る。

  青の框 <名前> と赤の写しの框 <名前>R（y → −y の写し = 同じ構図の鏡）の組ごとに:
    - 平均の明るさ L*（空とチーム色の型抜きを除く = 設計の描画の型抜き <框>__sky.png・<框>__team.png を使う）の差 %
    - 赤の框を左右反転して重ねたときの L* の差の平均（flip MAD）
    - 構造物の面（<框>__struct.png）の L* p10（日の当たらない面が読めるか ≥ 20）
  🔴 型抜きは設計の描画のもの = 同じ框なら UE の框にも重なる（ue_vs_design.py の形の一致で先に確かめる）。
  使い方: py -3 -X utf8 tools/c2n/kit/ue_fairness.py --ue <框の dir> --design <設計の render dir> --pairs d1,d2,d3,d2m,d3m,d4,d5,d6,d7 [--suffix ""]
"""
import argparse
import glob
import json
import os

import numpy as np
from PIL import Image, ImageFilter


def _L(rgb):
    c = rgb.astype(np.float32) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    Y = c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
    f = np.where(Y > 0.008856, np.cbrt(Y), 7.787 * Y + 16.0 / 116.0)
    return 116 * f - 16


def _mask(path, size, grow=5):
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert("L").resize(size, Image.NEAREST)
    if grow:
        im = im.filter(ImageFilter.MaxFilter(grow))
    return np.asarray(im) > 127


def _frame(ue, name, sfx):
    c = sorted(glob.glob(os.path.join(ue, "frame_*_%s%s.png" % (name, sfx))))
    return c[0] if c else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ue", required=True)
    ap.add_argument("--design", required=True)
    ap.add_argument("--pairs", default="d1,d2,d3,d2m,d3m,d4,d5,d6,d7")
    ap.add_argument("--suffix", default="")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    out = {}
    for n in [s.strip() for s in a.pairs.split(",") if s.strip()]:
        pa, pb = _frame(a.ue, n, a.suffix), _frame(a.ue, n + "R", a.suffix)
        if not (pa and pb):
            out[n] = {"missing": True}
            print("[FAIR] %s 🔴 枚が欠けている（%s / %sR）" % (n, n, n))
            continue
        A = np.asarray(Image.open(pa).convert("RGB")); B = np.asarray(Image.open(pb).convert("RGB"))
        size = (A.shape[1], A.shape[0])
        LA, LB = _L(A), _L(B)
        keepA = np.ones(LA.shape, bool); keepB = np.ones(LB.shape, bool)
        for cls in ("sky", "team"):
            ma, mb = _mask(os.path.join(a.design, "%s__%s.png" % (n, cls)), size), _mask(os.path.join(a.design, "%sR__%s.png" % (n, cls)), size)
            if ma is not None:
                keepA &= ~ma
            if mb is not None:
                keepB &= ~mb
        la, lb = float(LA[keepA].mean()), float(LB[keepB].mean())
        flip = float(np.abs(LA - LB[:, ::-1]).mean())
        r = {"LA": la, "LB": lb, "diff_pct": 100.0 * (lb - la) / max(la, 1e-6), "flip_mad": flip}
        for side, L, nm in (("A", LA, n), ("B", LB, n + "R")):
            ms = _mask(os.path.join(a.design, "%s__struct.png" % nm), size, grow=0)
            if ms is not None:
                ms = np.asarray(Image.fromarray((ms * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))) > 127
                if ms.sum() > 50:
                    r["struct_p10_" + side] = float(np.percentile(L[ms], 10))
        out[n] = r
        print("[FAIR] %s 青 L* %.1f / 赤 %.1f = 差 %+.2f%% ｜ 反転して重ねた差 %.2f ｜ 構造物の面 p10 青 %s / 赤 %s" % (
            n, la, lb, r["diff_pct"], flip, ("%.1f" % r["struct_p10_A"]) if "struct_p10_A" in r else "—",
            ("%.1f" % r["struct_p10_B"]) if "struct_p10_B" in r else "—"))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
