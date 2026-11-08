#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cc_kit_texstats.py — C-2N-D: 資産の基本色のテクスチャを数える（材の値の元・苔の色と相手チームの赤の色の距離）。

  ① 基本色の平均（線形 RGB）= 材の表の色へ合わせる倍率の元（UE の材: 基本色 = 表の色 × テクスチャ ÷ この平均）
  ② 縁の岩: 苔の重み w = saturate((R − B − T0) / (T1 − T0))（線形・UE の材と同じ式）→ 苔の面積・苔の平均の色
     苔を落とした色: --tint（線形の色）を渡す = UE の材の苔の式（色相を表の MOSS へ・輝度はテクスチャのまま）/ 渡さない = 輝度へ寄せる比較用。→ 相手チームの赤（GLOW_B の発光 = 線形 1.0, 0.10, 0.25）との色の距離 ΔE2000
     🔴 テクスチャの空間の数（参考）。判定は框の中の同じ画素で見る = tools/look/cc_moss_check.py（夕暮れの光と L-A の色で色相が動く・docs/56 §5.150）
  py -3 -X utf8 tools/cc_kit_texstats.py [--sat 0.35 --val 0.70 --t0 0.03 --t1 0.12] [--json 出力]
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc_kit_intake as KI  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TEAM_RED_LIN = (1.0, 0.10, 0.25)     # design_default.MATS["GLOW_B"]["emis"]（相手チームの赤）
TEAM_BLUE_LIN = (0.10, 0.35, 1.0)    # GLOW_A


def srgb_to_lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def lin_to_lab(rgb):
    r, g, b = rgb
    X = 0.4124 * r + 0.3576 * g + 0.1805 * b
    Y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    Z = 0.0193 * r + 0.1192 * g + 0.9505 * b
    Xn, Yn, Zn = 0.95047, 1.0, 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(X / Xn), f(Y / Yn), f(Z / Zn)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def de2000(l1, l2):
    L1, a1, b1 = l1
    L2, a2, b2 = l2
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    if C1p * C2p == 0:
        dh = 0
    elif dh > 180:
        dh -= 360
    elif dh < -180:
        dh += 360
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hs = h1p + h2p
    hbp = hs if C1p * C2p == 0 else ((hs + 360) / 2 if abs(h1p - h2p) > 180 and hs < 360 else ((hs - 360) / 2 if abs(h1p - h2p) > 180 else hs / 2))
    T = (1 - 0.17 * math.cos(math.radians(hbp - 30)) + 0.24 * math.cos(math.radians(2 * hbp)) + 0.32 * math.cos(math.radians(3 * hbp + 6))
         - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    dth = 30 * math.exp(-(((hbp - 275) / 25) ** 2))
    RC = 2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    SL = 1 + 0.015 * (Lbp - 50) ** 2 / math.sqrt(20 + (Lbp - 50) ** 2)
    SC, SH = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
    RT = -math.sin(math.radians(2 * dth)) * RC
    return math.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2 + RT * (dCp / SC) * (dHp / SH))


def base_image(path):
    js, bn, _ = KI.read_glb(path)
    mats = js.get("materials", [])
    bct = mats[0].get("pbrMetallicRoughness", {}).get("baseColorTexture", {}).get("index") if mats else None
    src = js["textures"][bct]["source"] if bct is not None else 0
    im = js["images"][src]
    bv = js["bufferViews"][im["bufferView"]]
    data = bn[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
    return Image.open(io.BytesIO(data)).convert("RGB")


def moss_weight(lin, t0, t1):
    return np.clip((lin[..., 0] - lin[..., 2] - t0) / (t1 - t0), 0.0, 1.0)


def tone_moss(lin, w, sat, val, tint=None):
    """苔を落とす（UE の材と同じ式）。tint = None → 輝度へ寄せて彩度 × sat。tint = 線形の色 → その色相（表の「低彩度の黄土・オリーブ」）へ
       寄せる: 目標 = tint ÷ 輝度(tint) × 輝度(c) を彩度 × sat で灰へ寄せる。明るさ × val"""
    Y = (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])[..., None]
    if tint is None:
        adj = (lin + (Y - lin) * (1.0 - sat)) * val
    else:
        t = np.asarray(tint, dtype=np.float64)
        ty = 0.2126 * t[0] + 0.7152 * t[1] + 0.0722 * t[2]
        tgt = t / ty * Y
        adj = (Y + (tgt - Y) * sat) * val
    return lin + (adj - lin) * w[..., None]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sat", type=float, default=0.35)
    ap.add_argument("--val", type=float, default=0.70)
    ap.add_argument("--t0", type=float, default=0.03)
    ap.add_argument("--t1", type=float, default=0.12)
    ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--tint", default="", help="苔を寄せる色（線形 r,g,b）。空 = 輝度へ寄せる")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    red_lab = lin_to_lab(TEAM_RED_LIN)
    out = {}
    print("[CCKIT-TEX] 相手チームの赤 = 線形 %s → Lab (%.1f, %.1f, %.1f)・色相 %.1f° ｜ 苔の式 w = saturate((R − B − %.3f) / %.3f)・落とす = %s・彩度 ×%.2f・明るさ ×%.2f"
          % (TEAM_RED_LIN, red_lab[0], red_lab[1], red_lab[2], math.degrees(math.atan2(red_lab[2], red_lab[1])) % 360, a.t0, a.t1 - a.t0,
             ("色 %s へ寄せる" % a.tint) if a.tint else "輝度へ寄せる", a.sat, a.val))
    for r in KI.registry():
        p = os.path.join(KI.OUT_SUB, r["key"] + "_ai.glb")
        if not os.path.exists(p):
            p = r["path"]
        im = base_image(p).resize((a.size, a.size), Image.BILINEAR)
        lin = srgb_to_lin(np.asarray(im, dtype=np.float64) / 255.0)
        mean = lin.reshape(-1, 3).mean(axis=0)
        row = {"group": r["group"], "mean_lin": [round(float(v), 5) for v in mean]}
        line = "  %-20s 平均（線形）%.3f, %.3f, %.3f" % (r["key"], mean[0], mean[1], mean[2])
        if r["group"] == "rock":
            w = moss_weight(lin, a.t0, a.t1)
            cov = float(w.mean())
            m = w > 0.5
            if m.any():
                moss = lin[m].mean(axis=0)
                toned = tone_moss(lin, w, a.sat, a.val, [float(v) for v in a.tint.split(",")] if a.tint else None)
                moss2 = toned[m].mean(axis=0)
                d1 = de2000(lin_to_lab(moss), red_lab)
                d2 = de2000(lin_to_lab(moss2), red_lab)
                # 苔の画素ひとつずつの距離（最も赤に近い 5% = 紛れやすい画素）
                labs1 = [lin_to_lab(tuple(v)) for v in lin[m][:: max(1, m.sum() // 4000)]]
                labs2 = [lin_to_lab(tuple(v)) for v in toned[m][:: max(1, m.sum() // 4000)]]
                p5_1 = float(np.percentile([de2000(l, red_lab) for l in labs1], 5))
                p5_2 = float(np.percentile([de2000(l, red_lab) for l in labs2], 5))
                mean2 = toned.reshape(-1, 3).mean(axis=0)
                row.update({"moss_cov": round(cov, 4), "moss_mean_lin": [round(float(v), 4) for v in moss], "moss_toned_lin": [round(float(v), 4) for v in moss2],
                            "de_red_mean": [round(d1, 1), round(d2, 1)], "de_red_p5": [round(p5_1, 1), round(p5_2, 1)],
                            "mean_toned_lin": [round(float(v), 5) for v in mean2]})
                h1 = math.degrees(math.atan2(lin_to_lab(moss)[2], lin_to_lab(moss)[1])) % 360
                h2 = math.degrees(math.atan2(lin_to_lab(moss2)[2], lin_to_lab(moss2)[1])) % 360
                c1 = math.hypot(*lin_to_lab(moss)[1:]); c2 = math.hypot(*lin_to_lab(moss2)[1:])
                row.update({"moss_hue": [round(h1, 1), round(h2, 1)], "moss_chroma": [round(c1, 1), round(c2, 1)]})
                line += (" ｜ 苔 %.1f%%（w > 0.5 の画素 %.1f%%）・苔の平均 線形 %.3f,%.3f,%.3f → 落とした後 %.3f,%.3f,%.3f ｜ 赤との ΔE2000 平均の色 %.1f → %.1f・最も近い 5%% %.1f → %.1f"
                         % (100 * cov, 100 * m.mean(), moss[0], moss[1], moss[2], moss2[0], moss2[1], moss2[2], d1, d2, p5_1, p5_2))
        out[r["key"]] = row
        print(line)
    if a.json:
        with io.open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"params": vars(a), "assets": out}, fh, ensure_ascii=False, indent=1)
        print("[CCKIT-TEX] → %s" % a.json)


if __name__ == "__main__":
    main()
