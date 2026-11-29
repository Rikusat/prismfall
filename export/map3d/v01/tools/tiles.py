# -*- coding: utf-8 -*-
"""tiles.py — 位置で描く材（UE の HLSL）を、継ぎ目の無い繰り返しの絵（タイル）へ写す（v01b）。UE なし・numpy。
もとの式 = materials/graphs/M_CCK_halo_b_PLAZA_LB.json（LBFloor）・M_CCK_halo_b_PIER_LBS.json / CLIFF_LBS.json（LBStone）。MPC の値は試合の時刻で変わらない（測った）。
🔴 ゲームの床は同心の輪（コアのまわりの帯）に石板を並べる。タイルは同じ寸法で輪を「まっすぐに伸ばした」形 = 帯 2.0 m（輪の向き）× 石板 3.0 m（輪に沿う向き）。
🔴 繰り返すために、雑音の格子の大きさだけタイルに合わせて少し丸めた（例 7 m → 6 m）。丸めた値は tiles.json に書く。
🔴 UE の床と石は法線の絵を使っていない（平ら）。法線のタイルは目地を少し凹ませた目安（Blender の Normal Map の強さ 0 = ゲームと同じ）。"""
import json
import os

import numpy as np
from PIL import Image

EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
DST = EXP + "/materials/tiles"
os.makedirs(DST, exist_ok=True)
LIMIT = 5 * 1024 * 1024 - 64 * 1024
MPC = {"LBFloorGain": 1.2, "LBFloorGrain": 1.6, "LBPuddleThr": 0.5884, "LBWetDark": 0.86, "LBStone": 1.0}


def frac(v):
    return v - np.floor(v)


def h2(ix, iy):
    return frac(np.sin(ix * 127.1 + iy * 311.7) * 43758.5453)


def h1(v, k):
    return frac(np.sin(v * k) * 43758.5453)


def vn(x, y, cell, nx, ny, off=0.0):
    """周期のある値の雑音（格子 cell m・nx × ny 升で繰り返す）。HLSL の vn と同じ形（smoothstep の補間）。"""
    qx, qy = x / cell, y / cell
    ix, iy = np.floor(qx), np.floor(qy)
    fx, fy = qx - ix, qy - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    i0, i1 = np.mod(ix, nx) + off, np.mod(ix + 1, nx) + off
    j0, j1 = np.mod(iy, ny) + off, np.mod(iy + 1, ny) + off
    a, b, c, d = h2(i0, j0), h2(i1, j0), h2(i0, j1), h2(i1, j1)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def sat(v):
    return np.clip(v, 0.0, 1.0)


def smoothstep(e0, e1, x):
    t = sat((x - e0) / (e1 - e0))
    return t * t * (3 - 2 * t)


def grid(w_m, h_m, px_w, px_h):
    s = w_m / px_w
    x = (np.arange(px_w) + 0.5) * s
    y = h_m - (np.arange(px_h) + 0.5) * s          # 画の上 = y の大きい方
    return np.meshgrid(x, y), s


def to_srgb8(lin):
    lin = np.clip(lin, 0, 1)
    s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)


def normal_from_height(H, s, w_m, h_m):
    dx = (np.roll(H, -1, axis=1) - np.roll(H, 1, axis=1)) / (2 * s)
    dy = (np.roll(H, 1, axis=0) - np.roll(H, -1, axis=0)) / (2 * s)     # 行が下がる = y が減る → 上向きの勾配
    n = np.dstack([-dx, -dy, np.ones_like(H)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)              # OpenGL（緑 = 上）= Blender の Normal Map の既定


def save(img, name, mode=None):
    p = os.path.join(DST, name)
    im = Image.fromarray(img, mode) if mode else Image.fromarray(img)
    im.save(p, optimize=True, compress_level=9)
    return {"file": "materials/tiles/" + name, "px": list(im.size), "bytes": os.path.getsize(p)}


def floor_tile(px=2048):
    T = 12.0
    (x, y), s = grid(T, T, px, px)
    BandM, SlabM, JointM, Grain = 2.0, 3.0, 0.018, MPC["LBFloorGrain"]
    nb = int(T / BandM)
    band = np.mod(np.floor(y / BandM), nb)
    u = x / SlabM + 0.5 * np.mod(band, 2.0)
    k = np.mod(np.floor(u), T / SlabM)
    fu = frac(u)
    dt = np.minimum(fu, 1 - fu) * SlabM
    fr = frac(y / BandM)
    dr = np.minimum(fr, 1 - fr) * BandM
    w = max(JointM, 0.75 * s)
    joint = sat(1 - np.minimum(dt, dr) / w) * min(1.0, JointM / w)
    h = h1(band * 127.1 + k * 311.7, 1.0)
    # 雑音 4 段（格子をタイルに合わせて丸めた: 7→6 m・2.7→3 m・0.45→0.444 m・0.11→0.110 m）
    n1 = vn(x, y, T / 2, 2, 2, 0.0)
    n2 = vn(x, y, T / 4, 4, 4, 13.0)
    g1 = vn(x, y, T / 27, 27, 27, 31.0)
    g2 = vn(x, y, T / 109, 109, 109, 7.0)
    pn = 0.65 * n1 + 0.35 * n2
    band2 = np.mod(np.floor(y / (0.5 * BandM)), 2 * nb)
    u2 = x / (0.5 * SlabM) + 0.5 * np.mod(band2, 2.0) + 0.25 * np.mod(band, 2.0)
    fu2 = frac(u2)
    dt2 = np.minimum(fu2, 1 - fu2) * 0.5 * SlabM
    fr2 = frac(y / (0.5 * BandM))
    dr2 = np.minimum(fr2, 1 - fr2) * 0.5 * BandM
    w2 = max(0.6 * JointM, 0.75 * s)
    joint2 = sat(1 - np.minimum(dt2, dr2) / w2) * min(1.0, 0.6 * JointM / w2)
    joint = np.maximum(joint, 0.45 * joint2 * min(1.0, Grain))
    h = h + 0.35 * min(1.0, Grain) * (h1(band2 * 57.3 + np.mod(np.floor(u2), 2 * T / SlabM) * 131.9, 1.0) - 0.5)
    dj = np.minimum(dt, dr)
    dirt = sat(1 - dj / 0.22)
    wear = sat(dj / 0.9)
    det = 1.1 * (pn - 0.5) + 0.8 * (g1 - 0.5) + 0.6 * (g2 - 0.5) * min(1.0, 0.11 / max(2 * s, 1e-4)) - 0.9 * dirt * dirt + 0.25 * wear
    h = h + Grain * det
    pud = smoothstep(MPC["LBPuddleThr"] - 0.04, MPC["LBPuddleThr"] + 0.04, pn)
    jw = joint * (1 - pud)
    val = (0.94 + 0.12 * h) * (1 + (MPC["LBWetDark"] - 1) * pud) * (1 + (0.55 - 1) * jw) * MPC["LBFloorGain"]
    rough = sat((0.35 + 0.15 * h) * (1 - pud) + (0.1 + 0.1 * h) * pud)
    rough = sat(rough * (1 - jw) + 0.7 * jw)
    H = -0.010 * joint + 0.0015 * (h1(band * 127.1 + k * 311.7, 1.0) - 0.5) + 0.0008 * (g2 - 0.5) + 0.0012 * (g1 - 0.5)
    rep = {"tile_m": [T, T], "m_per_px": round(s, 6), "joint": {"band_m": BandM, "slab_m": SlabM, "joint_width_m": JointM,
                                                             "fine_band_m": BandM / 2, "fine_slab_m": SlabM / 2, "fine_joint_width_m": 0.6 * JointM},
           "noise_cells_m": {"7→": T / 2, "2.7→": T / 4, "0.45→": round(T / 27, 4), "0.11→": round(T / 109, 4)}, "puddle_cover": round(float(pud.mean()), 4)}
    files = {}
    for nm, base in (("floor_plaza_arena", (0.1205, 0.1358, 0.2191)), ("floor_road", (0.1702, 0.1919, 0.3094))):
        col = np.dstack([val * c for c in base])
        files[nm + "_color.png"] = save(to_srgb8(col), nm + "_color.png")
        files[nm + "_color.png"]["base_color_linear"] = base
    files["floor_roughness.png"] = save((rough * 255 + 0.5).astype(np.uint8), "floor_roughness.png", "L")
    files["floor_normal.png"] = save(normal_from_height(H, s, T, T), "floor_normal.png")
    files["floor_value.png"] = save((sat(val / 2.0) * 255 + 0.5).astype(np.uint8), "floor_value.png", "L")
    rep["files"] = files
    rep["value_png_scale"] = "floor_value.png = 明るさの倍率 / 2（線形・8 ビット）。色 = 元の色（線形）× 2 × floor_value"
    return rep


def masonry_tile(px=2048, base=(0.4, 0.38, 0.45), name="masonry_pier"):
    Wm, Hm = 5.0, 4.4                       # 石 1.25 m × 4・段 0.55 m × 8
    ph = int(round(px * Hm / Wm))
    (u, z), s = grid(Wm, Hm, px, ph)
    Course, Block = 0.55, 1.25
    row = np.mod(np.floor(z / Course), 8)
    uu = u / Block + 0.5 * np.mod(row, 2.0) + 0.37 * h1(row, 91.7)
    blk = np.mod(np.floor(uu), 4)
    fz, fum = frac(z / Course), frac(uu)
    djm = np.minimum(np.minimum(fz, 1 - fz) * Course, np.minimum(fum, 1 - fum) * Block)
    wjm = max(0.016, 0.75 * s)
    jm = sat(1 - djm / wjm) * min(1.0, 0.016 / wjm)
    hm = h1(blk * 127.1 + row * 311.7, 1.0)
    val = (1 + 0.30 * (hm - 0.5)) * (1 + (0.55 - 1) * jm)
    rough = 0.7 + (0.95 - 0.7) * jm
    H = -0.012 * jm + 0.003 * (hm - 0.5)
    files = {name + "_color.png": save(to_srgb8(np.dstack([val * c for c in base])), name + "_color.png"),
             name + "_roughness.png": save((sat(rough) * 255 + 0.5).astype(np.uint8), name + "_roughness.png", "L"),
             name + "_normal.png": save(normal_from_height(H, s, Wm, Hm), name + "_normal.png")}
    files[name + "_color.png"]["base_color_linear"] = base
    return {"tile_m": [Wm, Hm], "m_per_px": round(s, 6), "joint": {"course_m": Course, "block_m": Block, "joint_width_m": 0.016,
                                                                "row_offset": "段ごとに 0.5 石 + 0.37 × 乱数 石 ずらす"}, "files": files}


def cliff_tile(px=2048, base=(0.36, 0.33, 0.39)):
    Wm, Hm = 12.0, 9.6                      # 層 2.4 m × 4
    ph = int(round(px * Hm / Wm))
    (u, z), s = grid(Wm, Hm, px, ph)
    Course = 2.4
    w1 = vn(u, np.zeros_like(u), Wm, 1, 1, 3.0) * 0.9          # 11 m のうねり → 12 m（45 m のうねりは入れていない = 大きすぎて繰り返せない）
    v = (z + w1) / Course
    rw = np.mod(np.floor(v), 4)
    f = frac(v)
    hr = h1(rw, 78.233)
    th = 0.05 + 0.07 * frac(hr * 7.31)
    ledge = smoothstep(th, 0.0, f)
    fine = 0.5 + 0.5 * np.sin(v * 25.13 + 3.0 * vn(u, np.zeros_like(u), Wm / 2, 2, 1, 5.0))
    streak = vn(u, z * (Wm / 2) / Hm, Wm / 2, 2, 1, 9.0)        # 縦の浸食の筋（5 m × 18 m → 6 m × 9.6 m）
    val = (1 + 0.20 * (hr - 0.5) + 0.06 * (fine - 0.5) + 0.12 * (streak - 0.5)) * (1 + (0.55 - 1) * ledge)
    rough = 0.9 + 0.05 * ledge
    H = -0.04 * ledge + 0.004 * (fine - 0.5)
    files = {"cliff_layers_color.png": save(to_srgb8(np.dstack([val * c for c in base])), "cliff_layers_color.png"),
             "cliff_layers_roughness.png": save((sat(rough) * 255 + 0.5).astype(np.uint8), "cliff_layers_roughness.png", "L"),
             "cliff_layers_normal.png": save(normal_from_height(H, s, Wm, Hm), "cliff_layers_normal.png")}
    files["cliff_layers_color.png"]["base_color_linear"] = base
    return {"tile_m": [Wm, Hm], "m_per_px": round(s, 6), "layers": {"course_m": Course, "undulation": "11 m のうねり ±0.9 m（12 m に丸めた）・45 m のうねり ±3 m は入れていない"},
            "files": files}


if __name__ == "__main__":
    out = {"note": __doc__, "mpc_constants": MPC, "floor": floor_tile(), "masonry_pier": masonry_tile(), "cliff": cliff_tile()}
    json.dump(out, open(DST + "/tiles.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    big = [(k2, v2["bytes"]) for t in ("floor", "masonry_pier", "cliff") for k2, v2 in out[t]["files"].items() if v2["bytes"] > LIMIT]
    print(json.dumps({t: {k2: (v2["px"], round(v2["bytes"] / 1e6, 2)) for k2, v2 in out[t]["files"].items()} for t in ("floor", "masonry_pier", "cliff")}, ensure_ascii=False, indent=0))
    print("puddle cover", out["floor"]["puddle_cover"], "over 5MiB:", big)
