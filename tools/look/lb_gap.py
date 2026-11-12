# -*- coding: utf-8 -*-
"""L-B 段 0b（docs/80 §13.8・docs/82 §2）: 到達水準の参照（look_target_aaa_ref.png）と製品の框の「差の診断」の計器。

  🔴 読むのは水準（材の情報量 / 大気の層 / 光の段階と減衰 / 岩・石の形の密度 / 影の質 / 発光の芯）であって配色ではない
     = 指標はどれも輝度 L*（と発光の芯の環の彩度）だけで作る。色相は読まない（配色の差は数えない = Ric 2026-11-11）。
  🔴 参照は 1 枚（n = 1）・動画の圧縮を通った画面写し = 細かい模様は参照の側が損をする（差は控えめに出る）。合否の計器ではなく、何が足りないかの物差し。

  軸と指標（どれも「空と HUD を除いた面」で・高さ 900px に揃えてから）:
    M 材の情報量   M1 無地の面積 = 9×9 の窓の L* の標準偏差 < 0.8 の画素の割合（小さいほど良い）
                   M2 細かい模様の強さ = L* の高域（σ 1.5px の差分）の RMS / M3 中くらいの模様 = 帯域（σ 2〜8px）の RMS
    A 大気の層     A1 明暗の段 = ぼかした L*（σ 6px）を 10 刻みに分けて、面積 ≥ 4% の段の数（空も含める）
                   A2 輪郭の明暗差 = 強い輪郭（勾配の上位 3%）をまたぐ L* の差の中央値（層と層がどれだけ離れて見えるか）
                   A3 画面全体の L* の p2〜p98 の幅
    L 光の段階     L1 面の L* の p2 / p50 / p98 / L2 明暗の比（線形の輝度 p98 ÷ p2）/ L3 使っている明るさの帯（L* 20 刻み 5 帯のうち面積 ≥ 5% の数）
                   L4 なだらかな明るさの変化が見える面積（σ 12px の勾配が 0.04〜0.6 L*/px の画素の割合 = 光の減衰が面に出ている）
    R 岩・石の形   R1 輪郭の密度 = 勾配（σ 1px）> 3.0 L*/px の画素の割合（岩の領域・無ければ面全体）/ R2 空との境の線の凸凹 = 境の線の長さ ÷ 画面の幅
    S 影の質       S1 陰の面積 = まわり（σ 40px）の平均より 1 段（線形の輝度が半分）以上暗い画素の割合 / S2 その陰の深さ（段の中央値）
                   S3 接地の陰 = 暗い画素（まわりより 0.5 段以上暗い）のうち、細い帯（幅 ≤ 12px）の割合（すき間・足元の陰）
    E 発光の芯     E1 芯の面積 = HSV の V > 0.95 の画素の割合 / E2 芯の塊の数（100 万画素あたり・4 画素以上）
                   E3 芯のまわりの環（芯から 4〜16px）の明るさ ÷ 芯の明るさ（減衰）と環の彩度（色が残るか）

  使い方:
    py -3 -X utf8 tools/look/lb_gap.py --ref concept/ref/look_target/look_target_aaa_ref.png --frames <dir> --names va,vd --sfx A [--id-sfx B2] [--json out.json]
"""
import argparse
import glob
import json
import math
import os
import sys
from collections import deque

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
H_NORM = 900

# 参照の 1 枚（1911 × 1078 の画面写し）の除く領域（画面の割合 x0, y0, x1, y1）= ブラウザの帯・字幕・操作の帯・人物と機体
REF_EXCLUDE = [(0.385, 0.035, 0.61, 0.09), (0.39, 0.785, 0.61, 0.84), (0.0, 0.925, 1.0, 1.0), (0.46, 0.52, 0.80, 0.78), (0.385, 0.84, 0.44, 0.925)]
# 参照の空 = 手で引いた空との境の線（x, y の割合・左 → 右）より上で、暗い構造物（L* < 40）と遠くの巨大構造（多角形）でない画素
REF_SKYLINE = [(0.0, 0.235), (0.08, 0.20), (0.16, 0.19), (0.22, 0.21), (0.30, 0.24), (0.43, 0.24), (0.50, 0.23), (0.60, 0.22), (0.70, 0.23), (0.78, 0.24),
               (0.86, 0.23), (0.93, 0.22), (1.0, 0.19)]
REF_FAR_STRUCT = [(0.24, 0.05), (0.30, 0.03), (0.345, 0.0), (0.36, 0.0), (0.40, 0.04), (0.465, 0.06), (0.46, 0.14), (0.42, 0.22), (0.36, 0.27), (0.31, 0.26), (0.27, 0.18)]
GEOM_ORDER = ["MARKER", "ROAD", "PLAZA", "GRASS", "CLIFF", "BRIDGE", "PIER", "WALL", "COVER", "TRIM", "GLOW_W", "GLOW_A", "GLOW_B", "CRYSTAL", "CORE", "CRADLE",
              "BASE_A", "BASE_B", "SUB", "RELAY", "RES", "ROCK", "RIDGE1", "RIDGE2", "RIDGE3", "CLOUD", "WATER", "ARENA", "ZONE", "MARK", "MARK2"]
GROUPS = {"床": ["ROAD", "PLAZA", "ARENA", "BASE_A", "BASE_B"], "手続きの構造物": ["WALL", "COVER", "TRIM", "BRIDGE", "PIER", "CRADLE", "SUB", "RELAY", "RES", "MARKER"],
          "結晶とコア": ["CRYSTAL", "CORE"], "遠景（手続き）": ["RIDGE1", "RIDGE2", "RIDGE3", "ROCK", "CLIFF", "GRASS"], "霧・雲": ["CLOUD", "WATER"],
          "光の線・輪": ["GLOW_W", "GLOW_A", "GLOW_B", "ZONE", "MARK", "MARK2"]}


def lin(rgb):
    c = rgb.astype(np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lstar(rgb):
    l = lin(rgb)
    Y = l[..., 0] * 0.2126 + l[..., 1] * 0.7152 + l[..., 2] * 0.0722
    return np.where(Y > 0.008856, 116.0 * np.cbrt(Y) - 16.0, 903.3 * Y), Y


def box(a, r):
    """半径 r の箱ぼかし（積分画像・端は縁の値で延ばす）"""
    if r <= 0:
        return a
    p = np.pad(a, r, mode="edge")
    c = np.cumsum(np.cumsum(p, 0, dtype=np.float64), 1)
    c = np.pad(c, ((1, 0), (1, 0)))
    k = 2 * r + 1
    H, W = a.shape
    s = c[k:k + H, k:k + W] - c[0:H, k:k + W] - c[k:k + H, 0:W] + c[0:H, 0:W]
    return (s / (k * k)).astype(np.float32)


def gauss(a, sigma):
    """ガウスぼかしの近似（箱 3 回）"""
    r = max(1, int(round(sigma * 0.98)))
    b = a
    for _ in range(3):
        b = box(b, r)
    return b


def mgauss(a, m, sigma):
    """型抜きつきのぼかし（除く画素を平均に入れない）"""
    w = gauss(m.astype(np.float32), sigma)
    return gauss(a * m, sigma) / np.maximum(w, 1e-4)


def components(mask, min_px=4):
    H, W = mask.shape
    seen = np.zeros_like(mask, bool)
    out = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        q = deque([(y0, x0)])
        seen[y0, x0] = True
        pts = []
        while q:
            y, x = q.popleft()
            pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    q.append((yy, xx))
        if len(pts) >= min_px:
            out.append(pts)
    return out


def class_map(path, size):
    im = Image.open(path).convert("RGB").resize(size, Image.NEAREST)
    l = lin(np.asarray(im))
    mx, mn = l.max(-1), l.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    r, g, b = l[..., 0], l[..., 1], l[..., 2]
    nz = d > 1e-6
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    h[rm] = (60 * ((g[rm] - b[rm]) / d[rm])) % 360
    h[gm] = 60 * ((b[gm] - r[gm]) / d[gm]) + 120
    h[bm] = 60 * ((r[bm] - g[bm]) / d[bm]) + 240
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    hues = np.array([((i + 1) * 11 % 32) / 32.0 * 360.0 for i in range(len(GEOM_ORDER))])
    dh = np.abs(((h[..., None] - hues[None, None, :]) + 180.0) % 360.0 - 180.0)
    k = dh.argmin(-1)
    ok = (s > 0.45) & (mx > 0.02) & (dh.min(-1) < 4.5)
    cm = np.where(ok, k + 1, 0).astype(np.int32)
    # 類の表に無い物（Ric の資産・仮の形 PX）= 番号 0 の色（色相 0°・明るさ 0.62）→ −1 / 何も無い（空）= 0
    asset = (~ok) & (s > 0.45) & (mx > 0.02) & (np.minimum(h, 360.0 - h) < 4.5)
    cm[asset] = -1
    return cm


def load(path, exclude=None):
    im = Image.open(path).convert("RGB")
    W0, H0 = im.size
    W = int(round(W0 * H_NORM / H0))
    im = im.resize((W, H_NORM), Image.LANCZOS)
    rgb = np.asarray(im)
    valid = np.ones((H_NORM, W), bool)
    for (x0, y0, x1, y1) in (exclude or []):
        valid[int(y0 * H_NORM):int(math.ceil(y1 * H_NORM)), int(x0 * W):int(math.ceil(x1 * W))] = False
    return rgb, valid


def sky_guess(L, valid):
    """空の見立て（類の枚が無い参照用）: 上の縁からつながる「明るく（L* > 58）・なだらか（9×9 の標準偏差 < 2.2）」な画素。
       画面の高さの 46% より下へは広げない（霧の海を空に数えない）"""
    sd = np.sqrt(np.maximum(box(L * L, 4) - box(L, 4) ** 2, 0))
    cand = (L > 58) & (sd < 2.2) & valid
    cand[int(0.46 * L.shape[0]):, :] = False
    H, W = L.shape
    sky = np.zeros_like(cand)
    q = deque()
    for x in range(W):
        if cand[0, x]:
            sky[0, x] = True
            q.append((0, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W and cand[yy, xx] and not sky[yy, xx]:
                sky[yy, xx] = True
                q.append((yy, xx))
    return sky


def ref_sky(L, valid):
    """参照の空（手で引いた線 + 暗い構造物と遠くの巨大構造を除く）"""
    from PIL import ImageDraw
    H, W = L.shape
    xs = np.arange(W) / float(W - 1)
    line = np.interp(xs, [p[0] for p in REF_SKYLINE], [p[1] for p in REF_SKYLINE]) * H
    sky = (np.arange(H)[:, None] < line[None, :]) & (L >= 40.0) & valid
    pm = Image.new("L", (W, H), 0)
    ImageDraw.Draw(pm).polygon([(x * W, y * H) for x, y in REF_FAR_STRUCT], fill=255)
    sky &= ~(np.asarray(pm) > 0)
    return sky


def metrics(rgb, valid, sky, region=None):
    """region = 岩の領域（R1 用・None = 面全体）"""
    L, Y = lstar(rgb)
    surf = valid & ~sky
    n = max(1, int(surf.sum()))
    out = {"surf_frac": float(surf.mean()), "sky_frac": float((sky & valid).mean())}
    # ---- M 材の情報量
    sd9 = np.sqrt(np.maximum(box(L * L, 4) - box(L, 4) ** 2, 0))
    out["M1_flat"] = float((sd9[surf] < 0.8).mean())
    hi = L - gauss(L, 1.5)
    out["M2_fine"] = float(np.sqrt((hi[surf] ** 2).mean()))
    mid = gauss(L, 2.0) - gauss(L, 8.0)
    out["M3_mid"] = float(np.sqrt((mid[surf] ** 2).mean()))
    # ---- A 大気の層
    Lb = gauss(L, 6.0)
    bins = np.clip((Lb[valid] / 10.0).astype(int), 0, 9)
    frac = np.bincount(bins, minlength=10) / float(valid.sum())
    out["A1_steps"] = int((frac >= 0.04).sum())
    out["A1_hist"] = [round(float(v), 3) for v in frac]
    g1 = gauss(L, 2.0)
    gx = np.zeros_like(g1)
    gy = np.zeros_like(g1)
    gx[:, 1:-1] = (g1[:, 2:] - g1[:, :-2]) / 2.0
    gy[1:-1, :] = (g1[2:, :] - g1[:-2, :]) / 2.0
    gm = np.hypot(gx, gy)
    thr = np.percentile(gm[valid], 97.0)
    edge = (gm >= thr) & valid
    # 輪郭をまたぐ差 = 輪郭の画素のまわり（半径 6px）の最大 − 最小 の近似 = ぼかしの前後の差の 2 倍ではなく、勾配 × 幅で見積もらず実測する
    mx_ = L.copy()
    mn_ = L.copy()
    for sh in (3, 6):
        for dy, dx in ((sh, 0), (-sh, 0), (0, sh), (0, -sh)):
            r_ = np.roll(np.roll(L, dy, 0), dx, 1)
            mx_ = np.maximum(mx_, r_)
            mn_ = np.minimum(mn_, r_)
    out["A2_edge_dL"] = float(np.median((mx_ - mn_)[edge]))
    out["A3_range"] = float(np.percentile(L[valid], 98) - np.percentile(L[valid], 2))
    # ---- L 光の段階
    p2, p50, p98 = (float(np.percentile(L[surf], q)) for q in (2, 50, 98))
    out["L1_p2"], out["L1_p50"], out["L1_p98"] = p2, p50, p98
    out["L1_p10"] = float(np.percentile(L[surf], 10))
    out["L2_ratio"] = float(np.percentile(Y[surf], 98) / max(1e-4, np.percentile(Y[surf], 2)))
    z = np.bincount(np.clip((L[surf] / 20.0).astype(int), 0, 4), minlength=5) / float(n)
    out["L3_zones"] = int((z >= 0.05).sum())
    out["L3_hist"] = [round(float(v), 3) for v in z]
    g12 = mgauss(L, surf, 12.0)
    hx = np.zeros_like(g12)
    hy = np.zeros_like(g12)
    hx[:, 1:-1] = (g12[:, 2:] - g12[:, :-2]) / 2.0
    hy[1:-1, :] = (g12[2:, :] - g12[:-2, :]) / 2.0
    hg = np.hypot(hx, hy)
    out["L4_falloff"] = float(((hg[surf] > 0.04) & (hg[surf] < 0.6)).mean())
    # ---- R 岩・石の形
    g0 = gauss(L, 1.0)
    ex = np.zeros_like(g0)
    ey = np.zeros_like(g0)
    ex[:, 1:-1] = (g0[:, 2:] - g0[:, :-2]) / 2.0
    ey[1:-1, :] = (g0[2:, :] - g0[:-2, :]) / 2.0
    eg = np.hypot(ex, ey)
    reg = surf if region is None else (region & valid)
    out["R1_edge"] = float((eg[reg] > 3.0).mean()) if reg.any() else None
    out["R1_px"] = int(reg.sum())
    # 空との境の線: 列ごとに「上から最初の空でない画素」の行 → 隣の列との差の絶対値の和 + 幅 = 線の長さ
    H, W = L.shape
    top = np.full(W, -1)
    ns = (~sky) & valid
    anyc = ns.any(0)
    top[anyc] = ns.argmax(0)[anyc]
    cols = np.nonzero(top >= 0)[0]
    if len(cols) > 8:
        t = top[cols].astype(np.float32)
        seg = np.diff(cols) == 1
        out["R2_skyline"] = float((np.abs(np.diff(t))[seg].sum() + seg.sum()) / max(1, seg.sum()))
    else:
        out["R2_skyline"] = None
    # ---- S 影の質
    loc = mgauss(Y, surf, 40.0)
    stops = np.log2(np.maximum(Y, 1e-4) / np.maximum(loc, 1e-4))
    sh1 = (stops <= -1.0) & surf
    out["S1_shadow_area"] = float(sh1.sum() / n)
    out["S2_shadow_depth"] = float(-np.median(stops[sh1])) if sh1.any() else 0.0
    dk = (stops <= -0.5) & surf
    # 細い帯 = 6px の箱で均した占有率が低い暗い画素（太い陰の中の画素は占有率が高い）
    occ = box(dk.astype(np.float32), 6)
    thin = dk & (occ < 0.45)
    out["S3_contact"] = float(thin.sum() / n)
    out["S_dark_half"] = float(dk.sum() / n)
    # ---- E 発光の芯
    V = rgb.max(-1).astype(np.float32) / 255.0
    mn = rgb.min(-1).astype(np.float32) / 255.0
    S_ = np.where(V > 1e-6, (V - mn) / np.maximum(V, 1e-6), 0)
    core = (V > 0.95) & surf
    out["E1_core_area"] = float(core.sum() / n)
    comps = components(core, 4)
    out["E2_cores_per_mp"] = float(len(comps) / (n / 1e6))
    if core.any():
        near = box(core.astype(np.float32), 4) > 0
        far = box(core.astype(np.float32), 16) > 0
        ring = far & ~near & surf & ~core
        if ring.any():
            out["E3_ring_over_core"] = float(Y[ring].mean() / max(1e-4, Y[core].mean()))
            out["E3_ring_sat"] = float(S_[ring].mean())
            out["E3_ring_px"] = int(ring.sum())
    return out


KEYS = [("M1_flat", "M1 無地の面積（小さいほど良い）", "%"), ("M2_fine", "M2 細かい模様の強さ（L* RMS）", "f2"), ("M3_mid", "M3 中くらいの模様（L* RMS）", "f2"),
        ("A1_steps", "A1 明暗の段の数（面積 ≥ 4%）", "d"), ("A2_edge_dL", "A2 輪郭をまたぐ明暗差（L*）", "f1"), ("A3_range", "A3 L* の幅 p2〜p98", "f1"),
        ("L1_p2", "L1 面の L* p2", "f1"), ("L1_p10", "L1 面の L* p10", "f1"), ("L1_p50", "L1 面の L* p50", "f1"), ("L1_p98", "L1 面の L* p98", "f1"),
        ("L2_ratio", "L2 明暗の比（線形 p98 ÷ p2）", "f1"), ("L3_zones", "L3 使っている明るさの帯（5 帯のうち）", "d"), ("L4_falloff", "L4 なだらかな明るさの変化が見える面積", "%"),
        ("R1_edge", "R1 輪郭の密度（岩の領域）", "%"), ("R2_skyline", "R2 空との境の線の凸凹（長さ ÷ 幅）", "f2"),
        ("S1_shadow_area", "S1 陰の面積（まわりより 1 段以上暗い）", "%"), ("S2_shadow_depth", "S2 陰の深さ（段）", "f2"), ("S3_contact", "S3 細い陰（すき間・足元）", "%"),
        ("E1_core_area", "E1 発光の芯の面積（V > 0.95）", "%2"), ("E2_cores_per_mp", "E2 芯の塊の数（/100 万画素）", "f1"),
        ("E3_ring_over_core", "E3 環の明るさ ÷ 芯", "f2"), ("E3_ring_sat", "E3 環の彩度", "f2")]


def fmt(v, kind):
    if v is None:
        return "—"
    if kind == "%":
        return "%.1f%%" % (100 * v)
    if kind == "%2":
        return "%.2f%%" % (100 * v)
    if kind == "d":
        return "%d" % v
    return ("%.2f" if kind == "f2" else "%.1f") % v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default=os.path.join(REPO, "concept", "ref", "look_target", "look_target_aaa_ref.png"))
    ap.add_argument("--frames", required=True)
    ap.add_argument("--names", required=True, help="框の名前（, 区切り）")
    ap.add_argument("--sfx", default="A", help="状態の接尾（, 区切りで複数 = 列が増える）")
    ap.add_argument("--id-sfx", default="B2", help="類の色の枚の接尾（型抜き）")
    ap.add_argument("--json", default="")
    ap.add_argument("--no-ref", action="store_true")
    a = ap.parse_args()
    cols = []
    if not a.no_ref:
        rgb, valid = load(a.ref, REF_EXCLUDE)
        L, _ = lstar(rgb)
        sky = ref_sky(L, valid)
        # 岩の領域（参照）= 手前の地面と左の岩場: 画面の下 40%（除く領域の外）
        reg = np.zeros_like(valid)
        reg[int(0.60 * H_NORM):, :] = True
        cols.append(("参照 aaa_ref", metrics(rgb, valid, sky, reg), {}))
    for sfx in a.sfx.split(","):
        for nm in a.names.split(","):
            c = sorted(glob.glob(os.path.join(a.frames, "frame_*_%s_%s.png" % (nm, sfx))))
            if not c:
                print("🔴 枚が無い: %s_%s" % (nm, sfx))
                continue
            rgb, valid = load(c[0])
            ci = sorted(glob.glob(os.path.join(a.frames, "frame_*_%s_%s.png" % (nm, a.id_sfx))))
            extra = {}
            if ci:
                cm = class_map(ci[0], (rgb.shape[1], rgb.shape[0]))
                sky = cm == 0
                idx = {c_: i + 1 for i, c_ in enumerate(GEOM_ORDER)}
                rock = (cm == -1) | np.isin(cm, [idx[c_] for c_ in GROUPS["遠景（手続き）"]])
                m = metrics(rgb, valid, sky, rock)
                # 類の群ごとの M1・M2（どの面が無地か）
                L, _ = lstar(rgb)
                sd9 = np.sqrt(np.maximum(box(L * L, 4) - box(L, 4) ** 2, 0))
                hi = L - gauss(L, 1.5)
                tot = float((cm != 0).sum())
                for gname, cl in list(GROUPS.items()) + [("表に無い類（Ric の資産・仮の形・柵・霧の面）", None)]:
                    g = (cm == -1) if cl is None else np.isin(cm, [idx[c_] for c_ in cl])
                    if g.sum() > 400:
                        extra[gname] = {"area": float(g.sum() / tot), "flat": float((sd9[g] < 0.8).mean()), "fine": float(np.sqrt((hi[g] ** 2).mean())),
                                        "L50": float(np.median(L[g]))}
            else:
                L, _ = lstar(rgb)
                sky = sky_guess(L, valid)
                m = metrics(rgb, valid, sky, None)
            cols.append(("%s_%s" % (nm, sfx), m, extra))
    print("| 指標 | " + " | ".join(c[0] for c in cols) + " |")
    print("|---|" + "---:|" * len(cols))
    for k, ja, kind in KEYS:
        print("| %s | %s |" % (ja, " | ".join(fmt(c[1].get(k), kind) for c in cols)))
    print("| 面（空と除く領域の外）の割合 / 空 | " + " | ".join("%.0f%% / %.0f%%" % (100 * c[1]["surf_frac"], 100 * c[1]["sky_frac"]) for c in cols) + " |")
    print("| A1 の内訳（L* 10 刻みの面積）| " + " | ".join(" ".join("%.0f" % (100 * v) for v in c[1]["A1_hist"]) for c in cols) + " |")
    print("| L3 の内訳（L* 20 刻み）| " + " | ".join(" ".join("%.0f" % (100 * v) for v in c[1]["L3_hist"]) for c in cols) + " |")
    for c in cols:
        if c[2]:
            print("\n[%s] 類の群ごと（面積 ÷ 物のある画素・無地の面積・細かい模様・L* 中央）:" % c[0])
            for g, v in sorted(c[2].items(), key=lambda kv: -kv[1]["area"]):
                print("   %-12s 面積 %4.1f%% ｜ 無地 %5.1f%% ｜ 細かい模様 %.2f ｜ L* %.0f" % (g, 100 * v["area"], 100 * v["flat"], v["fine"], v["L50"]))
    if a.json:
        json.dump([{"name": c[0], "m": c[1], "groups": c[2]} for c in cols], open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
