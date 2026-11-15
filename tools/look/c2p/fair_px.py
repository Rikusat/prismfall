# -*- coding: utf-8 -*-
"""C-2P 段 1: 光の公平（青の側 ↔ 赤の側）を UE の框の画素で確かめる。

  盤面 B は陣営の鏡映 = y（南 = 青・北 = 赤）。框 X と、その鏡映の框 XR（カメラの y と向きを反転）は、
  形と光が y で鏡映なら「左右を反転した同じ絵」になる。
  影の深さ = 同じランの中の A/B（影あり ↔ ShowFlag.DynamicShadows 0）で、影を切ると L* がどれだけ明るくなるか（ΔL*）。
    → ΔL* が 4 を超える画素の割合・10 を超える画素の割合（分布の 2 点）と ΔL* の平均を、青の框と赤の框で比べる。
  🔴 しきい値を 1 つ（6）にすると、明るい床の薄い影（ΔL* ≈ 6 の広い面）で割合が 7〜11 ポイント振れた（框 xn_chute。4 と 10 では 0.5 ポイントの内）
     = 1 点で読まない（明るさは分布の 2 点で読む）。
  🔴 機体・陣営の色（拠点の青 / 赤）・仮の形の縞（世界の座標の斜めの縞）は鏡映でない = L* だけを比べ、差の大きい框は名指しする（平均でならさない）。

  py -3 -X utf8 tools/look/c2p/fair_px.py <框の dir> --pairs a:aR,b:bR --self gw --self-v xcoreT --lit A --unlit B1 [--tag 倒れた姿] [--json out.json]
     --self = 自分自身が鏡映の軸の上にある框（左右を反転した自分と比べる = 差は必ず 0・影の一致だけを見る）/ --self-v = 真上の框（下半分と上半分）
"""
import argparse
import glob
import io
import json
import os
import sys

import numpy as np
from PIL import Image

T_LO, T_HI = 4.0, 10.0


def lab_l(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float64) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    return np.where(y > 0.008856, 116.0 * np.cbrt(y) - 16.0, 903.3 * y)


def f(d, name, sfx):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (name, sfx))))
    c = [x for x in c if os.path.basename(x).split("_", 2)[2] == "%s_%s.png" % (name, sfx)]
    return c[0] if c else None


def one(d, name, lit, unlit):
    pl, pu = f(d, name, lit), f(d, name, unlit)
    if not pl or not pu:
        return None
    L, U = lab_l(pl), lab_l(pu)
    return {"L": L, "dl": U - L, "shadow": (U - L) > 6.0}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--pairs", default="")
    ap.add_argument("--self", dest="selfh", default="")
    ap.add_argument("--self-v", dest="selfv", default="")
    ap.add_argument("--lit", default="A")
    ap.add_argument("--unlit", default="B1")
    ap.add_argument("--tag", default="")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    rows = []
    print("== 光の公平（%s・影あり = %s / 影なし = %s・影の深さ ΔL* = 影を切ると明るくなる量）==" % (a.tag, a.lit, a.unlit))
    print("| 框（青の側 / 赤の側）| ΔL* > %.0f の割合 青 / 赤 %% | 差 | ΔL* > %.0f の割合 青 / 赤 %% | 差 | ΔL* の平均 青 / 赤 | 差 | L* の平均 青 / 赤 | 差 | 反転して重ねた |ΔL*| の平均 |" % (T_LO, T_HI))
    print("|---|---|---|---|---|---|---|---|---|---|")

    def cmp(nm, A, B, flip, kind):
        Bl = flip(B["L"])
        lo_a, lo_b = (A["dl"] > T_LO).mean() * 100, (B["dl"] > T_LO).mean() * 100
        hi_a, hi_b = (A["dl"] > T_HI).mean() * 100, (B["dl"] > T_HI).mean() * 100
        ma, mb = A["dl"].mean(), B["dl"].mean()
        dl = np.abs(A["L"] - Bl)
        r = dict(name=nm, kind=kind, lo_a=lo_a, lo_b=lo_b, d_lo=lo_a - lo_b, hi_a=hi_a, hi_b=hi_b, d_hi=hi_a - hi_b, dl_a=ma, dl_b=mb, d_dl=ma - mb,
                 l_a=A["L"].mean(), l_b=B["L"].mean(), d_l=A["L"].mean() - B["L"].mean(), absdl_mean=dl.mean(),
                 sh6_a=A["shadow"].mean() * 100, sh6_b=B["shadow"].mean() * 100)
        rows.append(r)
        print("| %s | %.2f / %.2f | %+.2f | %.2f / %.2f | %+.2f | %.2f / %.2f | %+.2f | %.2f / %.2f | %+.2f | %.2f |" % (
            nm, lo_a, lo_b, r["d_lo"], hi_a, hi_b, r["d_hi"], ma, mb, r["d_dl"], r["l_a"], r["l_b"], r["d_l"], r["absdl_mean"]))

    for pr in [x for x in a.pairs.split(",") if x]:
        na, nb = pr.split(":")
        A, B = one(a.dir, na, a.lit, a.unlit), one(a.dir, nb, a.lit, a.unlit)
        if A is None or B is None:
            print("| %s / %s | 框が無い |" % (na, nb))
            continue
        cmp("%s / %s" % (na, nb), A, B, lambda x: x[:, ::-1], "pair")
    for nm in [x for x in a.selfv.split(",") if x]:
        A = one(a.dir, nm, a.lit, a.unlit)
        if A is None:
            print("| %s | 框が無い |" % nm)
            continue
        h = A["L"].shape[0] // 2
        top = {k: v[:h] for k, v in A.items()}
        bot = {k: v[-h:] for k, v in A.items()}
        cmp("%s（下半分 = 青 / 上半分 = 赤）" % nm, bot, top, lambda x: x[::-1, :], "self-v")
    if rows:
        wl = max(rows, key=lambda r: abs(r["d_lo"]))
        wh = max(rows, key=lambda r: abs(r["d_hi"]))
        wm = max(rows, key=lambda r: abs(r["d_dl"]))
        wL = max(rows, key=lambda r: abs(r["d_l"]))
        print("差の最大（青 − 赤）: ΔL* > %.0f の割合 %+.2f ポイント（%s）・ΔL* > %.0f の割合 %+.2f ポイント（%s）・ΔL* の平均 %+.2f（%s）・L* の平均 %+.2f（%s）" % (
            T_LO, wl["d_lo"], wl["name"], T_HI, wh["d_hi"], wh["name"], wm["d_dl"], wm["name"], wL["d_l"], wL["name"]))
        w6 = max(rows, key=lambda r: abs(r["sh6_a"] - r["sh6_b"]))
        print("（参考・しきい値 1 つ = ΔL* > 6 の割合の差の最大 %+.2f ポイント = %s。🔴 1 点のしきい値は薄い影の広い面で振れる = 合否に使わない）" % (w6["sh6_a"] - w6["sh6_b"], w6["name"]))
    if a.json:
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(rows, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
