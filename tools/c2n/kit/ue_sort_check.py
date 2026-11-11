# -*- coding: utf-8 -*-
"""C-2N-G: 半透明の結晶のソートの破綻を数で出す（建てた枚から・計測の材 = 18 の make_depth_id_mats）。

  同じ框の 2 枚: 不透明の計測（xgear.CCCrystalLook 3 = IDO）= 画素ごとに「最も手前の結晶の面」の奥行きを色に焼く /
                半透明の計測（look 4 = IDT・不透明度 1）= 「最後に描かれた結晶の面」の奥行き（(b) と同じ並びで描かれる）。
  色 = (frac(奥行き cm ÷ 300), frac(奥行き ÷ 5000), 類 = 群生 0 / コア 0.15)。後処理・トーンマッパ・ブルーム・AA を切って撮る（露出の倍率は残る = R・G の差で読む）。
  結晶の画素 = 不透明の枚で B がほぼ 0（群生）か 類の値（コア）。破綻 = 両方の枚が結晶で、R か G が閾値より違う（= 最後に描かれた面 ≠ 最も手前の面 = 裏が見える）。
  🔴 R の周期 3m = 奥行きの差 3m の倍数はすれ違う（確率 1.2cm ÷ 300cm）= G（周期 50m）も見る。

  使い方: py -3 -X utf8 tools/c2n/kit/ue_sort_check.py --dir <框の dir> --opaque B4 --trans B5 [--trans2 B6] --names xcp,xcr,... [--thr 0.4%] [--json out.json]
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
from PIL import Image


def fr(d, name, sfx):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (name, sfx))))
    return c[0] if c else None


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int32)


def classify(img, core_b_lo=20, core_b_hi=110):
    """結晶の画素 = B ≈ 0（群生）/ B ≈ 類の値（コア）。空・霧・床は B が高い（菫〜白）= 結晶でない"""
    b = img[..., 2]
    # 🔴 後処理を切った枚の空は黒（0, 0, 0）= B ≤ 6 だけでは群生に数えてしまう → R か G が立っている画素だけ（奥行きの色 = 0 になるのは 150m の倍数だけ）
    crys = (b <= 6) & ((img[..., 0] > 2) | (img[..., 1] > 2))
    core = (b >= core_b_lo) & (b <= core_b_hi)
    return crys, core


def compare(o, t, tol=6):
    """同じ画素で R か G が tol より違う = 奥行きが違う（破綻）"""
    dr = np.abs(o[..., 0] - t[..., 0])
    dg = np.abs(o[..., 1] - t[..., 1])
    return (dr > tol) | (dg > tol)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--opaque", required=True, help="不透明の計測の枚の接尾（例 B4）")
    ap.add_argument("--trans", required=True, help="半透明の計測の枚の接尾（例 B5 = 三角形ソート入）")
    ap.add_argument("--trans2", default="", help="もう 1 つの半透明の計測（例 B6 = ソート切 = 固定の並び）")
    ap.add_argument("--names", required=True)
    ap.add_argument("--thr", type=float, default=0.4, help="框を「破綻あり」と数える閾値（結晶の画素に対する % ）")
    ap.add_argument("--tol", type=int, default=6)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    names = [n for n in a.names.replace(",", " ").split() if n]
    rows = []
    for nm in names:
        po, pt = fr(a.dir, nm, a.opaque), fr(a.dir, nm, a.trans)
        if not po or not pt:
            rows.append({"frame": nm, "missing": True})
            continue
        o, t = load(po), load(pt)
        crys_o, core_o = classify(o)
        crys_t, core_t = classify(t)
        bad = compare(o, t, a.tol)
        row = {"frame": nm}
        for lab, mo, mt in (("outer", crys_o, crys_t), ("core", core_o, core_t)):
            both = mo & mt
            n_px = int(mo.sum())
            n_bad = int((bad & both).sum())
            # 片方だけ結晶（半透明では別の類が最後に描かれた = 類が入れ替わった画素）も破綻に数える
            n_swap = int((mo & ~mt).sum())
            row[lab] = {"px": n_px, "bad": n_bad, "swap": n_swap, "pct": (100.0 * (n_bad + n_swap) / n_px) if n_px else 0.0}
        if a.trans2:
            pt2 = fr(a.dir, nm, a.trans2)
            if pt2:
                t2 = load(pt2)
                crys_t2, core_t2 = classify(t2)
                bad2 = compare(o, t2, a.tol)
                for lab, mo, mt in (("outer", crys_o, crys_t2), ("core", core_o, core_t2)):
                    both = mo & mt
                    n_px = int(mo.sum())
                    n_bad = int((bad2 & both).sum())
                    n_swap = int((mo & ~mt).sum())
                    row[lab + "_fixed"] = {"px": n_px, "bad": n_bad, "swap": n_swap, "pct": (100.0 * (n_bad + n_swap) / n_px) if n_px else 0.0}
        rows.append(row)
    n_fr = 0
    for lab in ("outer", "core", "outer_fixed", "core_fixed"):
        rs = [r for r in rows if lab in r]
        if not rs:
            continue
        n_bad_fr = sum(1 for r in rs if r[lab]["pct"] > a.thr)
        n_px = sum(r[lab]["px"] for r in rs)
        n_bad = sum(r[lab]["bad"] + r[lab]["swap"] for r in rs)
        print("[SORT] %s: 框 %d のうち破綻 > %.1f%% の框 %d ｜ 結晶の画素 %s・破綻の画素 %s（%.2f%%）"
              % (lab, len(rs), a.thr, n_bad_fr, format(n_px, ","), format(n_bad, ","), (100.0 * n_bad / n_px) if n_px else 0.0))
        n_fr = max(n_fr, len(rs))
    for r in rows:
        if r.get("missing"):
            print("  %s: 🔴 枚が無い" % r["frame"])
            continue
        parts = []
        for lab in ("outer", "core", "outer_fixed", "core_fixed"):
            if lab in r:
                parts.append("%s %s px / 破綻 %s (%.2f%%)" % (lab, format(r[lab]["px"], ","), format(r[lab]["bad"] + r[lab]["swap"], ","), r[lab]["pct"]))
        print("  %s: %s" % (r["frame"], " ｜ ".join(parts)))
    if a.json:
        json.dump({"rows": rows, "thr": a.thr, "tol": a.tol}, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
