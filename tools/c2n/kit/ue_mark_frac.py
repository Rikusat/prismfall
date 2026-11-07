# -*- coding: utf-8 -*-
"""C-2N-B: 建てた盤面で「ある類が画面の何 % に写るか」を数える（xgear.CCKitMark の同じランの A/B）。

  A = 元の材 / B = その類だけ印の材（光を受けないマゼンタ）。同じ框・同じラン（docs/56: 画素の A/B は同じランの中で）。
  写っている画素 = A と B で色が大きく違い（ΔE > 20）、かつ B の画素がマゼンタ寄り（色相 300〜340°・彩度 > 30）。
  🔴 陰性対照: A と A2（戻した枚）の間で同じ判定をした画素の割合を必ず並べる（0 に近くなければ判定が動いている物を拾っている）。

  使い方: py -3 -X utf8 tools/c2n/kit/ue_mark_frac.py <框の dir> <框の名前,…> [--a _A --b _B --a2 _A2]
"""
import argparse
import glob
import json
import os

import numpy as np
from PIL import Image


def _lab(rgb):
    c = rgb.astype(np.float32) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    X = c[..., 0] * 0.4124 + c[..., 1] * 0.3576 + c[..., 2] * 0.1805
    Y = c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
    Z = c[..., 0] * 0.0193 + c[..., 1] * 0.1192 + c[..., 2] * 0.9505

    def f(t):
        return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16.0 / 116.0)
    fx, fy, fz = f(X / 0.9505), f(Y), f(Z / 1.089)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def marked(pa, pb):
    A = _lab(np.asarray(Image.open(pa).convert("RGB")))
    B = _lab(np.asarray(Image.open(pb).convert("RGB")))
    dE = np.linalg.norm(A - B, axis=-1)
    h = (np.degrees(np.arctan2(B[..., 2], B[..., 1])) + 360.0) % 360.0
    C = np.hypot(B[..., 1], B[..., 2])
    return (dE > 20.0) & (h > 300.0) & (h < 345.0) & (C > 30.0)


def one(d, name, sa, sb, sa2):
    def f(sfx):
        c = sorted(glob.glob(os.path.join(d, "frame_*_%s%s.png" % (name, sfx))))
        return c[0] if c else None
    pa, pb, pa2 = f(sa), f(sb), f(sa2)
    if not (pa and pb):
        return {"missing": True}
    m = marked(pa, pb)
    H, W = m.shape
    out = {"frac": float(m.mean()), "px": int(m.sum()), "W": W, "H": H}
    if m.any():
        ys, xs = np.nonzero(m)
        out["bbox_pct"] = [round(100 * xs.min() / W), round(100 * xs.max() / W), round(100 * ys.min() / H), round(100 * ys.max() / H)]
    if pa2:
        out["neg_frac"] = float(marked(pa, pa2).mean())   # 陰性対照（A ↔ A2 = 印なし同士）
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("frames")
    ap.add_argument("--a", default="_A")
    ap.add_argument("--b", default="_B")
    ap.add_argument("--a2", default="_A2")
    ap.add_argument("--json", default="")
    x = ap.parse_args()
    res = {}
    for n in [s.strip() for s in x.frames.split(",") if s.strip()]:
        r = one(x.dir, n, x.a, x.b, x.a2)
        res[n] = r
        if r.get("missing"):
            print("[MARK] %s 🔴 枚が欠けている" % n)
        else:
            print("[MARK] %s 写る %.2f%%（%d px）%s ｜ 陰性対照（A↔A2）%.3f%%" % (
                n, 100 * r["frac"], r["px"], (" 範囲 左右 %d〜%d%% / 上から %d〜%d%%" % tuple(r["bbox_pct"])) if "bbox_pct" in r else "",
                100 * r.get("neg_frac", float("nan"))))
    if x.json:
        with open(x.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
