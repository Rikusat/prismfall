# -*- coding: utf-8 -*-
"""β 夜 段 2（Ric 2026-11-26）: ランタン CC_HALO_LANTERN_01 の形と色を読む（読むだけ・原本も conform 済みも書かない）。
   出力 = <out>/lantern_views.png（前・横・下 の質感つきの画 + 光る所の切り出しの画）+ 標準出力の数の行:
     高さの帯ごとの幅・色（珠 = 琥珀の帯はどこか）/ 色相と彩度の分布（琥珀 = 色相 20〜50°・彩度の高い画素）/ 切り出しの式の候補ごとの「珠に入る面積・籠に漏れる面積」
   py -3 -X utf8 tools/look/beta/board/n2_lantern_read.py <out dir>"""
import colorsys
import io
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_kit_derive as KD  # noqa: E402

SRC = os.path.join(REPO, "assets", "ai_processed", "cc_kit", "CC_HALO_LANTERN_01_ai.glb")
OUT = sys.argv[1] if len(sys.argv) > 1 else "C:/xgear_tools/board/n2_lantern"
os.makedirs(OUT, exist_ok=True)


def glb(path):
    b = open(path, "rb").read()
    jl = struct.unpack_from("<I", b, 12)[0]
    js = json.loads(b[20:20 + jl].decode("utf-8"))
    off = 20 + jl
    bl = struct.unpack_from("<I", b, off)[0]
    return js, b[off + 8: off + 8 + bl]


def tex(js, bn, which):
    m = js["materials"][0]
    if which == "base":
        ti = m["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    elif which == "orm":
        ti = m["pbrMetallicRoughness"]["metallicRoughnessTexture"]["index"]
    else:
        ti = m["emissiveTexture"]["index"]
    im = js["images"][js["textures"][ti]["source"]]
    bv = js["bufferViews"][im["bufferView"]]
    return np.asarray(Image.open(io.BytesIO(bn[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]])).convert("RGB"), np.float32) / 255.0


def srgb2lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def main():
    js, bn = glb(SRC)
    P, N, UV, I, _ = KD._final_arrays(js, bn)
    T = tex(js, bn, "base")
    print("[LANTERN] 頂点 %d・三角形 %d・テクスチャ %d × %d ｜ 座標の範囲 X %.3f〜%.3f・Y %.3f〜%.3f・Z %.3f〜%.3f（glTF = Y 上）"
          % (len(P), len(I), T.shape[1], T.shape[0], P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max()))
    rng = np.random.default_rng(3)
    tri = P[I]
    ar = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    n = 900000
    idx = rng.choice(len(I), size=n, p=ar / ar.sum())
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    b0, b1, b2 = 1 - s, s * (1 - r2), s * r2
    ti = I[idx]
    pts = b0[:, None] * P[ti[:, 0]] + b1[:, None] * P[ti[:, 1]] + b2[:, None] * P[ti[:, 2]]
    uv = b0[:, None] * UV[ti[:, 0]] + b1[:, None] * UV[ti[:, 1]] + b2[:, None] * UV[ti[:, 2]]
    th, tw = T.shape[:2]
    col = T[np.clip((uv[:, 1] % 1.0) * th, 0, th - 1).astype(int), np.clip((uv[:, 0] % 1.0) * tw, 0, tw - 1).astype(int)]
    mx, mn = col.max(1), col.min(1)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
    hue = np.array([colorsys.rgb_to_hsv(*c)[0] * 360.0 for c in col[::40]])          # 間引いた標本の色相
    sat_s, val_s = sat[::40], mx[::40]
    H = P[:, 1].max() - P[:, 1].min()
    y0 = P[:, 1].min()
    hy = (pts[:, 1] - y0) / H
    rad = np.hypot(pts[:, 0] - (P[:, 0].min() + P[:, 0].max()) / 2, pts[:, 2] - (P[:, 2].min() + P[:, 2].max()) / 2)
    print("[LANTERN] 高さの帯（底 0 → 頂 1）ごと: 半径の p95・色の平均（sRGB）・彩度の平均・琥珀らしい画素（R > G > B・彩度 > 0.45・明るさ > 0.45）の割合")
    amber = (col[:, 0] > col[:, 1]) & (col[:, 1] > col[:, 2]) & (sat > 0.45) & (mx > 0.45)
    for k in range(20):
        m = (hy >= k / 20.0) & (hy < (k + 1) / 20.0)
        if m.sum() < 50:
            continue
        c = col[m].mean(0)
        print("  %.2f〜%.2f ｜ 半径 p95 %.3f・p50 %.3f ｜ 色 %.2f %.2f %.2f ｜ 彩度 %.2f ｜ 琥珀 %4.1f%% ｜ 面積の割合 %4.1f%%"
              % (k / 20.0, (k + 1) / 20.0, np.percentile(rad[m], 95), np.percentile(rad[m], 50), c[0], c[1], c[2], sat[m].mean(), amber[m].mean() * 100, m.mean() * 100))
    print("[LANTERN] 表面の全体: 琥珀らしい画素 %.1f%% ｜ 色相の分布（彩度 > 0.35 の標本・10° ごと）:" % (amber.mean() * 100))
    hs = hue[sat_s > 0.35]
    hist, _ = np.histogram(hs, bins=36, range=(0, 360))
    print("   " + " ".join("%d°:%d" % (i * 10, v) for i, v in enumerate(hist) if v > len(hs) * 0.01))
    # 切り出しの式の候補（材の中で計算できる形 = 色の差と明るさ）: mask = saturate((R − B − a) / w) × saturate((V − b) / w2)
    print("[LANTERN] 切り出しの式の候補: mask = saturate((R − B − a) × k) ｜ 珠（琥珀らしい画素）に入る平均・それ以外（籠）に漏れる平均・漏れ（> 0.1）の面積")
    lin = srgb2lin(col)
    for a_, k_ in ((0.20, 4.0), (0.30, 4.0), (0.35, 5.0), (0.40, 5.0), (0.45, 6.0)):
        mk = np.clip((col[:, 0] - col[:, 2] - a_) * k_, 0, 1)
        print("   a %.2f k %.1f ｜ 珠 %.2f ｜ 籠 %.3f ｜ 籠で 0.1 を越える %.1f%% ｜ 表面の全体の平均 %.3f" % (a_, k_, mk[amber].mean(), mk[~amber].mean(), (mk[~amber] > 0.1).mean() * 100, mk.mean()))
    # 画: 前（X-Y）・横（Z-Y）・下から（X-Z）の質感つき + 切り出し（a 0.35 k 5）
    def view(ax, ay, depth, sign, m_col):
        W_, H_ = 420, 760
        u0, u1 = pts[:, ax].min(), pts[:, ax].max()
        v0, v1 = pts[:, ay].min(), pts[:, ay].max()
        sc = min((W_ - 20) / (u1 - u0), (H_ - 20) / (v1 - v0))
        ix = np.clip(((pts[:, ax] - u0) * sc + 10).astype(int), 0, W_ - 1)
        iy = np.clip((H_ - 10 - (pts[:, ay] - v0) * sc).astype(int), 0, H_ - 1)
        order = np.argsort(sign * pts[:, depth])
        img = np.zeros((H_, W_, 3), np.float32) + 0.06
        img[iy[order], ix[order]] = m_col[order]
        return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    mk = np.clip((col[:, 0] - col[:, 2] - 0.35) * 5.0, 0, 1)
    glow = col * 0.25 + np.stack([mk * 1.0, mk * 0.62, mk * 0.18], 1)
    tiles = [view(0, 1, 2, 1.0, col), view(2, 1, 0, 1.0, col), view(0, 2, 1, -1.0, col), view(0, 1, 2, 1.0, glow), view(0, 2, 1, -1.0, glow)]
    sheet = Image.new("RGB", (sum(t.size[0] for t in tiles) + 8 * (len(tiles) - 1), max(t.size[1] for t in tiles)), (20, 20, 24))
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0))
        x += t.size[0] + 8
    sheet.save(os.path.join(OUT, "lantern_views.png"))
    print("[LANTERN] 画 %s/lantern_views.png（前・横・下から・切り出しの前・切り出しの下から）" % OUT)


main()
