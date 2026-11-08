# -*- coding: utf-8 -*-
"""C-2N-D: 縁の岩の苔の色を框の中で測る（Ric 指摘「苔の橙が鮮やかすぎる」・相手チームの赤と紛れないこと = 色の距離を数で）。

  同じランの A/B（tools/look の作法 = 画素の A/B は同じランの中で）:
    岩の型 = 印 ROCK の枚（xgear.CCKitMark ROCK = 縁の岩の資産 + 柱の岩）/ 赤の型 = 印 GLOW_B:BASE_B の枚（相手チームの赤の光と陣地）
    見えの枚 = 苔の状態ごと（例: 前 = 苔を落とさない B3・後 = 表の既定 A・より落とす B2）
  岩の画素のうち「暖色の画素」（Lab の色相 20〜100°・彩度 C ≥ 8 = 苔と暖かい日向）の割合・彩度の分布、
  相手チームの赤（赤の型の画素の中央値の Lab）との ΔE2000（暖色の画素の平均の色 / 最も赤に近い 5%）。
  py -3 -X utf8 tools/look/cc_moss_check.py <ランの dir> --states 前=B3,後=A,強=B2 --rock B9 --red B10 [--frames osw,ose,gw,ge,v3] [--json out]
"""
import argparse
import glob
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")


def frame(d, name, sfx):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (name, sfx))))
    return c[0] if c else None


def mark_mask(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.int16)
    return (a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 90)


def srgb_to_lab(rgb):
    c = rgb.astype(np.float64) / 255.0
    l = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    X = 0.4124 * l[..., 0] + 0.3576 * l[..., 1] + 0.1805 * l[..., 2]
    Y = 0.2126 * l[..., 0] + 0.7152 * l[..., 1] + 0.0722 * l[..., 2]
    Z = 0.0193 * l[..., 0] + 0.1192 * l[..., 1] + 0.9505 * l[..., 2]

    def f(t):
        return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    fx, fy, fz = f(X / 0.95047), f(Y), f(Z / 1.08883)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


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


def de2000_v(L1, red):
    """ΔE2000（画素の配列 N×3 と 1 色）= de2000 と同じ式をまとめて"""
    L2, a2, b2 = red
    L1_, a1, b1 = L1[:, 0], L1[:, 1], L1[:, 2]
    C1, C2 = np.hypot(a1, b1), math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1_, C2p - C1p
    dh = h2p - h1p
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(C1p * C2p == 0, 0, dh)
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lbp, Cbp = (L1_ + L2) / 2, (C1p + C2p) / 2
    hs = h1p + h2p
    hbp = np.where(np.abs(h1p - h2p) > 180, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2), hs / 2)
    hbp = np.where(C1p * C2p == 0, hs, hbp)
    T = (1 - 0.17 * np.cos(np.radians(hbp - 30)) + 0.24 * np.cos(np.radians(2 * hbp)) + 0.32 * np.cos(np.radians(3 * hbp + 6))
         - 0.20 * np.cos(np.radians(4 * hbp - 63)))
    dth = 30 * np.exp(-(((hbp - 275) / 25) ** 2))
    RC = 2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    SL = 1 + 0.015 * (Lbp - 50) ** 2 / np.sqrt(20 + (Lbp - 50) ** 2)
    SC, SH = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
    RT = -np.sin(np.radians(2 * dth)) * RC
    return np.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2 + RT * (dCp / SC) * (dHp / SH))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--states", default="前=B3,後=A,強=B2")
    ap.add_argument("--rock", default="B9")
    ap.add_argument("--red", default="B10")
    ap.add_argument("--red-look", default="A")
    ap.add_argument("--frames", default="osw,ose,gw,ge,v3,d6")
    ap.add_argument("--moss-c", type=float, default=55.0, help="「前」の枚で苔とみなす彩度の下限（茶の石を除く）")
    ap.add_argument("--base-rock", default="", help="基準（手続きの岩）の型の枚（例 B8）")
    ap.add_argument("--base-look", default="", help="基準の見えの枚（例 B1）")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    states = [kv.split("=") for kv in a.states.split(",")]
    # 相手チームの赤 = 全框の赤の型の画素（見えの枚 A）の中央値
    reds = []
    for fr in a.frames.split(","):
        pm, pl = frame(a.run, fr, a.red), frame(a.run, fr, a.red_look)
        if pm and pl:
            m = mark_mask(pm)
            if m.sum() >= 50:
                reds.append(srgb_to_lab(np.asarray(Image.open(pl).convert("RGB")))[m])
    if not reds:
        print("[CC-MOSS] 🔴 赤の型の画素が無い（印 %s の枚）= 色の距離を測れない" % a.red)
        return 1
    red = np.median(np.concatenate(reds), axis=0)
    print("[CC-MOSS] 相手チームの赤（框の中・印 %s の画素の中央値）Lab (%.1f, %.1f, %.1f)・色相 %.0f°・彩度 %.0f"
          % (a.red, red[0], red[1], red[2], math.degrees(math.atan2(red[2], red[1])) % 360, math.hypot(red[1], red[2])))
    out = {"red_lab": [float(v) for v in red], "states": {}}
    for lab_name, sfx in states:
        rows, allwarm = [], []
        for fr in a.frames.split(","):
            pm, pl = frame(a.run, fr, a.rock), frame(a.run, fr, sfx)
            if not pm or not pl:
                continue
            m = mark_mask(pm)
            if m.sum() < 200:
                continue
            L = srgb_to_lab(np.asarray(Image.open(pl).convert("RGB")))[m]
            C = np.hypot(L[:, 1], L[:, 2])
            h = np.degrees(np.arctan2(L[:, 2], L[:, 1])) % 360
            warm = (h >= 20) & (h <= 100) & (C >= 8)
            rows.append((fr, int(m.sum()), float(warm.mean()), float(np.percentile(C[warm], 95)) if warm.any() else 0.0))
            if warm.any():
                allwarm.append(L[warm])
        if not rows:
            continue
        W = np.concatenate(allwarm) if allwarm else np.zeros((0, 3))
        if len(W):
            mean = W.mean(axis=0)
            d_mean = de2000(tuple(mean), tuple(red))
            sub = W[:: max(1, len(W) // 4000)]
            ds = np.array([de2000(tuple(v), tuple(red)) for v in sub])
            p5 = float(np.percentile(ds, 5))
            cw = np.hypot(W[:, 1], W[:, 2])
            hm = math.degrees(math.atan2(mean[2], mean[1])) % 360
        else:
            mean, d_mean, p5, cw, hm = np.zeros(3), float("nan"), float("nan"), np.zeros(1), float("nan")
        frac = sum(r[1] * r[2] for r in rows) / max(1, sum(r[1] for r in rows))
        out["states"][lab_name] = {"sfx": sfx, "warm_frac": frac, "warm_chroma_p50": float(np.median(cw)), "warm_chroma_p95": float(np.percentile(cw, 95)),
                                   "warm_hue_mean": hm, "de_red_mean": d_mean, "de_red_p5": p5, "frames": rows}
        print("  %s（%s）: 岩の画素のうち暖色 %.1f%%・暖色の彩度 中央 %.1f / p95 %.1f・色相 %.0f° ｜ 相手の赤との ΔE2000 平均の色 %.1f・最も近い 5%% %.1f ｜ 框 %s"
              % (lab_name, sfx, 100 * frac, float(np.median(cw)), float(np.percentile(cw, 95)), hm, d_mean, p5,
                 " ".join("%s(%d画素 %.0f%%)" % (r[0], r[1], 100 * r[2]) for r in rows)))
    # 🔴 同じ画素で比べる（形は同じ = 材だけが違う）: 「前」の枚で苔に見える画素（色相 20〜100°・彩度 ≥ 20 = 鮮やかな苔）を決め、
    #    その画素が各状態でどんな色か（彩度・色相・相手の赤との ΔE2000・紛れやすい画素 = ΔE < 20 の割合）
    base_sfx = states[0][1]
    sel = {}
    for fr in a.frames.split(","):
        pm, pb = frame(a.run, fr, a.rock), frame(a.run, fr, base_sfx)
        if not pm or not pb:
            continue
        m = mark_mask(pm)
        Lb = srgb_to_lab(np.asarray(Image.open(pb).convert("RGB")))
        C = np.hypot(Lb[..., 1], Lb[..., 2])
        h = np.degrees(np.arctan2(Lb[..., 2], Lb[..., 1])) % 360
        sel[fr] = m & (h >= 20) & (h <= 100) & (C >= a.moss_c)
    n_sel = sum(int(v.sum()) for v in sel.values())
    print("[CC-MOSS] 同じ画素で比べる: 「%s」の枚で鮮やかな苔に見える画素（岩の型の内・色相 20〜100°・彩度 ≥ %.0f = 苔の橙。茶の石は彩度が低い）= %d 画素（%s）"
          % (states[0][0], a.moss_c, n_sel, " ".join("%s %d" % (k, int(v.sum())) for k, v in sel.items())))
    out["matched"] = {}
    for lab_name, sfx in states:
        Ls = []
        for fr, mm in sel.items():
            pl = frame(a.run, fr, sfx)
            if pl and mm.any():
                Ls.append(srgb_to_lab(np.asarray(Image.open(pl).convert("RGB")))[mm])
        if not Ls:
            continue
        L = np.concatenate(Ls)
        C = np.hypot(L[:, 1], L[:, 2])
        hm = math.degrees(math.atan2(L[:, 2].mean(), L[:, 1].mean())) % 360
        de = de2000_v(L, tuple(red))
        r = {"chroma_p50": float(np.median(C)), "chroma_p95": float(np.percentile(C, 95)), "hue_mean": hm, "L_p50": float(np.median(L[:, 0])),
             "de_p50": float(np.median(de)), "de_p5": float(np.percentile(de, 5)), "lt20": float((de < 20).mean()), "lt25": float((de < 25).mean())}
        out["matched"][lab_name] = r
        print("  %s（%s）: 彩度 中央 %.1f / p95 %.1f・色相 %.0f°・L* 中央 %.1f ｜ 相手の赤との ΔE2000 中央 %.1f・p5 %.1f ｜ 紛れやすい画素（ΔE < 20）%.1f%%・（< 25）%.1f%%"
              % (lab_name, sfx, r["chroma_p50"], r["chroma_p95"], hm, r["L_p50"], r["de_p50"], r["de_p5"], 100 * r["lt20"], 100 * r["lt25"]))
    # 🔴 紛れやすさ（岩の画素全部）: 相手の赤の色相 ±30° かつ 彩度 ≥ 赤の 0.6 倍（= 鮮やかな赤〜桃）/ ΔE2000 < 10（ほぼ同じ色）
    #    ΔE2000 = 20 は「はっきり別の色」= 紛れの判定に使わない（鮮やかな赤 C 61 と 低彩度の桃灰 C 17 でも ΔE ≈ 20 になる）
    rh = math.degrees(math.atan2(red[2], red[1])) % 360
    rc = math.hypot(red[1], red[2])

    def conf(L):
        C = np.hypot(L[:, 1], L[:, 2])
        h = np.degrees(np.arctan2(L[:, 2], L[:, 1])) % 360
        dh = np.abs(((h - rh + 180) % 360) - 180)
        return float(((dh <= 30) & (C >= 0.6 * rc)).mean()), float((de2000_v(L, tuple(red)) < 10).mean())
    out["confusable"] = {}
    rows = list(states)
    if a.base_rock and a.base_look:
        rows = [("手続きの岩（基準・合格した見え）", a.base_look)] + rows
    for lab_name, sfx in rows:
        Ls = []
        for fr in a.frames.split(","):
            pm = frame(a.run, fr, a.base_rock if sfx == a.base_look and a.base_rock else a.rock)
            pl = frame(a.run, fr, sfx)
            if pm and pl:
                m = mark_mask(pm)
                if m.sum() >= 200:
                    Ls.append(srgb_to_lab(np.asarray(Image.open(pl).convert("RGB")))[m])
        if not Ls:
            continue
        L = np.concatenate(Ls)
        c1, c2 = conf(L)
        Cm = float(np.median(np.hypot(L[:, 1], L[:, 2])))
        out["confusable"][lab_name] = {"red_like": c1, "de_lt10": c2, "chroma_p50": Cm, "n": int(len(L))}
        print("  紛れやすさ %s（%s）: 岩の画素 %d・彩度 中央 %.1f ｜ 赤に見える画素（色相 ±30°・彩度 ≥ %.0f）%.2f%%・ほぼ同じ色（ΔE < 10）%.2f%%"
              % (lab_name, sfx, len(L), Cm, 0.6 * rc, 100 * c1, 100 * c2))
    if a.json:
        json.dump(out, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
