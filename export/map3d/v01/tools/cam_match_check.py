# -*- coding: utf-8 -*-
"""cam_match_check.py — Blender で ref_cameras.json の数のカメラから描いた画（Workbench）と、ゲームの本物の画の輪郭の重なり。
ずらし（±12 画素）ごとの輪郭の相関を出し、いちばん重なるずらしが (0, 0) かを確かめる。重ねた図を check/ へ。"""
import json
import os

import numpy as np
from PIL import Image

W = "C:/xgear_tools/map3d"
EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
os.makedirs(EXP + "/check", exist_ok=True)


def edges(path, size=(800, 450)):
    a = np.asarray(Image.open(path).convert("L").resize(size, Image.BILINEAR), dtype=float) / 255.0
    gx = np.zeros_like(a)
    gy = np.zeros_like(a)
    gx[:, 1:-1] = a[:, 2:] - a[:, :-2]
    gy[1:-1, :] = a[2:, :] - a[:-2, :]
    e = np.hypot(gx, gy)
    return (e - e.mean()) / (e.std() + 1e-9)


def corr(a, b, dx, dy):
    h, w = a.shape
    xa0, xb0 = max(0, dx), max(0, -dx)
    ya0, yb0 = max(0, dy), max(0, -dy)
    ww, hh = w - abs(dx), h - abs(dy)
    return float((a[ya0:ya0 + hh, xa0:xa0 + ww] * b[yb0:yb0 + hh, xb0:xb0 + ww]).mean())


rep = {}
for name in ("aerial_v3", "core_low", "halo_road_lookup", "island_aerial", "bridge_near"):
    game = EXP + "/sky/t0090_day/ref_game_%s_t0090_day.png" % name
    wb = W + "/out/bl_cam/wb_%s.png" % name
    G, B = edges(game), edges(wb)
    best, grid = None, {}
    for dy in range(-12, 13, 2):
        for dx in range(-12, 13, 2):
            c = corr(G, B, dx, dy)
            grid[(dx, dy)] = c
            if best is None or c > best[0]:
                best = (c, dx, dy)
    c0 = grid[(0, 0)]
    others = sorted(v for k, v in grid.items() if max(abs(k[0]), abs(k[1])) >= 6)
    rep[name] = {"corr_at_0": round(c0, 4), "best": {"corr": round(best[0], 4), "dx_px_at_800": best[1], "dy_px_at_800": best[2]},
                 "corr_median_shift_ge6px": round(float(np.median(others)), 4)}
    # 重ねた図: ゲームの画（暗く）+ Blender の輪郭（水色）
    g = np.asarray(Image.open(game).convert("RGB").resize((1200, 675)), dtype=float) * 0.55
    e = np.asarray(Image.open(wb).convert("L").resize((1200, 675)), dtype=float) / 255.0
    ex = np.zeros_like(e)
    ex[:, 1:-1] = np.abs(e[:, 2:] - e[:, :-2])
    ex[1:-1, :] += np.abs(e[2:, :] - e[:-2, :])
    m = np.clip(ex * 6.0, 0, 1)[..., None]
    o = g * (1 - m) + np.array([0, 255, 255]) * m
    Image.fromarray(o.astype(np.uint8)).save(EXP + "/check/camera_match_%s.png" % name, optimize=True)
    print(name, rep[name])
json.dump({"note": "Blender（ref_cameras.json の数・sensor_fit HORIZONTAL）で描いた Workbench の輪郭 ↔ ゲームの本物の画（昼）の輪郭。800×450 で、ずらし ±12 画素の相関。"
                   "best が (0, 0) = カメラの位置・向き・画角が合っている", "views": rep}, open(EXP + "/check/camera_match.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
