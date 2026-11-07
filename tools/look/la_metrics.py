# -*- coding: utf-8 -*-
"""L-A（docs/80 §5 = L-0）: 見えの目標の数。参照動画の框と製品の框を同じ計器・同じ型抜きで測る。

  型抜き = data/look/la_masks.json（HUD・Kling のロゴ = 除く / 自機 = 床の計器から除く）。座標は画面の割合 = 解像度に依らない。
  指標（框ごと → 框の分布の中央値と幅）:
    ① 輝度 L* の p5 / p50 / p95
    ② 色相（HSV・30° 刻み）の彩度加重ヒストグラム・主色 3 つ（シアン / 菫 / マゼンタ = la_masks の main_hues）の割合
    ③ ブルームの広がり = 発光の芯（L* > 90）のまわりの環の明るさが、芯のすぐ外と背景の中間まで落ちる距離（px・高さ 720 に換算）・その内の面積 ÷ 芯の面積・環の彩度
    ④ 床の映り込み率 = 床の帯（自機と HUD を除く）で、主色の色相・S > 0.35・V > 0.30 の画素の割合
    ⑤ 白い小さな塊 = L* > 95・彩度 C < 6 の 2〜40 画素の塊の数（100 万画素あたり）。🔴 発光の芯の小さな白も数える（参照動画では照り返しと分けられない）
     = 製品の「照り返し」は v201 の A/B（xgear.LookSpecK）で別に見る
    ⑥ 空気遠近 = 上 1/3 の L* の平均 − 下 1/3 の平均（正 = 遠いほど明るい）
  🔴 参照動画は AI 生成 = 框ごとに形がぶれる → 1 枚に合わせず分布で比べる（docs/80 §5）。
  使い方: py -3 -X utf8 tools/look/la_metrics.py <框の dir or file …> [--glob "frame_*.png"] [--json out.json] [--label 名前]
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

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MASKS = json.load(open(os.path.join(REPO, "data", "look", "la_masks.json"), encoding="utf-8"))


def srgb_to_lab(rgb):
    c = rgb.astype(np.float32) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    X = c[..., 0] * 0.4124 + c[..., 1] * 0.3576 + c[..., 2] * 0.1805
    Y = c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
    Z = c[..., 0] * 0.0193 + c[..., 1] * 0.1192 + c[..., 2] * 0.9505

    def f(t):
        return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16.0 / 116.0)
    fx, fy, fz = f(X / 0.9505), f(Y), f(Z / 1.089)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def hsv(rgb):
    c = rgb.astype(np.float32) / 255.0
    mx, mn = c.max(-1), c.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    nz = d > 1e-6
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    h[rm] = (60 * ((g[rm] - b[rm]) / d[rm])) % 360
    h[gm] = 60 * ((b[gm] - r[gm]) / d[gm]) + 120
    h[bm] = 60 * ((r[bm] - g[bm]) / d[bm]) + 240
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def rect_mask(H, W, rects, inside=True):
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in rects:
        m[int(y0 * H):int(math.ceil(y1 * H)), int(x0 * W):int(math.ceil(x1 * W))] = True
    return m if inside else ~m


def dilate(m):
    o = m.copy()
    o[1:, :] |= m[:-1, :]
    o[:-1, :] |= m[1:, :]
    o[:, 1:] |= m[:, :-1]
    o[:, :-1] |= m[:, 1:]
    o[1:, 1:] |= m[:-1, :-1]
    o[:-1, :-1] |= m[1:, 1:]
    o[1:, :-1] |= m[:-1, 1:]
    o[:-1, 1:] |= m[1:, :-1]
    return o


def blobs(mask, lo=2, hi=40):
    H, W = mask.shape
    seen = np.zeros_like(mask)
    n = 0
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        q = deque([(y, x)])
        seen[y, x] = True
        k = 0
        while q:
            cy, cx = q.popleft()
            k += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        if lo <= k <= hi:
            n += 1
    return n


def in_bands(h, bands):
    m = np.zeros(h.shape, bool)
    for lo, hi in bands:
        m |= (h >= lo) & (h <= hi)
    return m


def measure(path, maxr=60, invalid=None, use_hud_rects=True):
    """invalid = 除く画素（True）の配列（例: PRISMFALL の HUD = 枚の並びで動かない画素）。use_hud_rects = 参照動画の HUD の矩形を使うか"""
    rgb = np.asarray(Image.open(path).convert("RGB"))
    H, W = rgb.shape[:2]
    valid = rect_mask(H, W, MASKS["hud"].values(), inside=False) if use_hud_rects else np.ones((H, W), bool)
    if invalid is not None:
        valid &= ~invalid
    lab = srgb_to_lab(rgb)
    L = lab[..., 0]
    C = np.hypot(lab[..., 1], lab[..., 2])
    h, s, v = hsv(rgb)
    out = {"file": os.path.basename(path), "W": W, "H": H}
    Lv = L[valid]
    out["L_p5"], out["L_p50"], out["L_p95"] = [round(float(np.percentile(Lv, q)), 1) for q in (5, 50, 95)]
    # ② 色相の彩度加重（暗い画素は除く）
    use = valid & (v > 0.15)
    w = s[use]
    hh = h[use]
    hist = np.zeros(12)
    for k in range(12):
        hist[k] = w[(hh >= 30 * k) & (hh < 30 * (k + 1))].sum()
    tot = max(1e-6, hist.sum())
    out["hue_hist"] = [round(float(x / tot), 3) for x in hist]
    mh = MASKS["main_hues"]
    for name, (lo, hi) in mh.items():
        out["hue_" + name] = round(float(w[(hh >= lo) & (hh < hi)].sum() / tot), 3)      # 半開区間 = 境界の二重計上なし
    out["hue_main3"] = round(sum(out["hue_" + n] for n in mh), 3)
    out["sat_mean"] = round(float(s[use].mean()), 3) if use.any() else 0.0
    # ③ ブルームの広がり = 発光の芯（L* > 90）のまわりの環の明るさ（V の平均）が、芯のすぐ外（距離 1）と背景（V の 30 百分位）の中間まで落ちる距離
    #    + その内の環の彩度の平均（色付きのブルームか = 白い光の暈か）。🔴 1 回目は「色のある明るい画素が環の半分以上」の連続で測り、
    #    芯のすぐ外が白っぽい（参照動画）ので距離 1 で切れて 0 になった
    core = valid & (L > 90)
    ncore = int(core.sum())
    spread = 0
    ring_px = 0
    ring_sat = []
    if ncore >= 20:
        vbg = float(np.percentile(v[valid], 30))
        cur = core.copy()
        v1 = None
        for d in range(1, maxr + 1):
            nxt = dilate(cur)
            ring = nxt & ~cur & valid
            if not ring.any():
                break
            vm = float(v[ring].mean())
            if v1 is None:
                v1 = vm
            if vm < vbg + 0.5 * (v1 - vbg):
                break
            spread = d
            ring_px += int(ring.sum())
            ring_sat.append(float(s[ring].mean()))
            cur = nxt
    out["bloom_core_px_per_mpx"] = round(ncore / (H * W) * 1e6, 1)
    out["bloom_spread_px720"] = round(spread * 720.0 / H, 1)
    out["bloom_area_ratio"] = round(ring_px / max(1, ncore), 2)
    out["bloom_ring_sat"] = round(float(np.mean(ring_sat)), 3) if ring_sat else 0.0
    # ④ 床の映り込み率
    fb = MASKS["floor_band"]
    floor = valid & rect_mask(H, W, [fb]) & ~rect_mask(H, W, [MASKS["own_machine"]])
    refl = floor & (s > 0.35) & (v > 0.30) & in_bands(h, mh.values())
    out["floor_refl"] = round(float(refl.sum()) / max(1, int(floor.sum())), 3)
    # ⑤ 白い照り返し
    white = valid & (L > 95) & (C < 6)
    out["white_blobs_per_mpx"] = round(blobs(white) / (H * W) * 1e6, 1)
    # ⑥ 空気遠近
    top = valid & rect_mask(H, W, [[0, 0, 1, 1 / 3]])
    bot = valid & rect_mask(H, W, [[0, 2 / 3, 1, 1]])
    out["aerial_dL"] = round(float(L[top].mean() - L[bot].mean()), 1)
    return out


KEYS = ["L_p5", "L_p50", "L_p95", "hue_cyan_blue", "hue_blue_indigo", "hue_violet_magenta", "hue_main3", "sat_mean",
        "bloom_core_px_per_mpx", "bloom_spread_px720", "bloom_area_ratio", "bloom_ring_sat", "floor_refl", "white_blobs_per_mpx", "aerial_dL"]


def summarize(rows):
    s = {}
    for k in KEYS:
        xs = [r[k] for r in rows]
        s[k] = {"med": round(float(np.median(xs)), 3), "lo": round(float(np.percentile(xs, 25)), 3), "hi": round(float(np.percentile(xs, 75)), 3)}
    return s


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--glob", default="*.png")
    ap.add_argument("--json", default="")
    ap.add_argument("--label", default="")
    a = ap.parse_args()
    files = []
    for p in a.paths:
        files += sorted(glob.glob(os.path.join(p, a.glob))) if os.path.isdir(p) else [p]
    rows = [measure(f) for f in files]
    summ = summarize(rows)
    print("[LA-METRICS] %s 框 %d 枚" % (a.label, len(rows)))
    for k in KEYS:
        print("  %-22s 中央値 %8.3f（25〜75%% %8.3f〜%8.3f）" % (k, summ[k]["med"], summ[k]["lo"], summ[k]["hi"]))
    if a.json:
        json.dump({"label": a.label, "frames": rows, "summary": summ}, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
