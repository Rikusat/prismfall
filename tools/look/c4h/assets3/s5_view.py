# -*- coding: utf-8 -*-
"""C-4H 段 4: 置いた可動橋の部品を描いて向きを確かめる（UE を使わない・画は scratch へ）。
   資産 = 試しの書き出しの build.json の s5_* のインスタンス（cc_stage5.world_tris = 18 と同じ写像）・薄い灰
   比べ = 設計の箱（bridge_probe.json: 仮の形の箱・葉 BR_SE_LEAF / LEAFV の obox）= 葉は紺・仮の形は赤の線（外形）
   py -3 -X utf8 s5_view.py <影の根> <build.json> <bridge_probe.json> <出力 dir>"""
import io, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
SH, BJ, PRB, OUT = sys.argv[1:5]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(SH, "tools", "c2n", "kit"), os.path.join(SH, "tools")):
    sys.path.insert(0, p)
sys.path.insert(0, HERE)
import cc_stage5 as S5  # noqa: E402
import glbview as V  # noqa: E402
os.makedirs(OUT, exist_ok=True)
J = json.load(io.open(BJ, encoding="utf-8"))
pr = json.load(io.open(PRB, encoding="utf-8"))
inst = [i for i in J["instances"] if i["kind"].startswith("s5_")]
print("s5 instances", len(inst))


def box_tris_obox(c, u, v, w, h):
    c, u, v, w = (np.array(x) for x in (c, u, v, w))
    pts = {}
    for su in (-1, 1):
        for sv in (-1, 1):
            for sw in (-1, 1):
                pts[(su, sv, sw)] = c + su * h[0] * u + sv * h[1] * v + sw * h[2] * w
    q = [((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)),
         ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)),
         ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)), ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1))]
    out = []
    for a, b, cc, d in q:
        out += [(pts[a], pts[b], pts[cc]), (pts[a], pts[cc], pts[d])]
    return out


def box_tris_yaw(b):
    yaw = math.radians(b["yaw"])
    u, v = (math.cos(yaw), math.sin(yaw), 0.0), (-math.sin(yaw), math.cos(yaw), 0.0)
    return box_tris_obox((b["x"], b["y"], b["z"] + b["H"] / 2), u, v, (0, 0, 1), (b["L"] / 2, b["T"] / 2, b["H"] / 2))


def mesh_of(tris_list, col):
    P = np.concatenate([np.array(t, float).reshape(-1, 3) for t in tris_list])
    T = np.arange(len(P)).reshape(-1, 3)
    return P, T, np.tile(np.array(col, float), (len(T), 1))


parts = []
for i in inst:
    W = S5.world_tris(i)
    parts.append(mesh_of([W.reshape(-1, 3, 3)], (0.85, 0.85, 0.82)))
leaf = [o for o in pr["obox"] if o["cls"] in ("BR_SE_LEAF", "BR_SE_LEAFV", "BR_SE_BAR")]
parts.append(mesh_of([box_tris_obox(o["c"], o["u"], o["v"], o["w"], o["h"]) for o in leaf], (0.20, 0.30, 0.65)))
feet = [b for b in pr["boxes"] if b["base"].startswith(("tb_tower_foot_SE", "tb_apron_pier_SE"))]
parts.append(mesh_of([box_tris_yaw(b) for b in feet], (0.45, 0.40, 0.35)))
P = np.concatenate([p[0] for p in parts])
off = np.cumsum([0] + [len(p[0]) for p in parts[:-1]])
T = np.concatenate([p[1] + o for p, o in zip(parts, off)])
C = np.concatenate([p[2] for p in parts])
# glbview は glTF の座標（Y 上）を前提 = 盤面 (x, y, z) → (x, z, −y)
G = {"P": np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1), "T": T, "UV": np.zeros((len(P), 2))}


def render_col(G, d, up, center, half, size=900):
    img, zb, tid, _ = V.render(G, d, up, size=size, center=center, half=half, tex=False)
    hit = tid >= 0
    out = np.zeros_like(img, dtype=np.float64)
    out[:] = np.array([30, 30, 45]) / 255.0
    sh = img[..., 0] / 255.0 / 0.8          # glbview の灰 0.8 × 陰影
    out[hit] = C[tid[hit]] * sh[hit][:, None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


# SE 橋の軸の点（設計）
br = [b for b in pr["bridges"] if b["name"] == "SE"][0]
pv = np.array(br["pivot"])
ang = math.radians(br["ang"])
rh = np.array([math.cos(ang), math.sin(ang), 0])
th_ = np.array([-math.sin(ang), math.cos(ang), 0])
cen = pv + rh * 3 + np.array([0, 0, 12])
cg = (cen[0], cen[2], -cen[1])
views = [("SE_top", (0, -1, 0), (rh[0], 0, -rh[1]), cg, 30), ("SE_side_from_outer_lateral", (-th_[0], -0.15, th_[1]), (0, 1, 0), cg, 32),
         ("SE_from_ring", (-rh[0], -0.25, rh[1]), (0, 1, 0), cg, 32), ("SE_3q", (-rh[0] - th_[0], -0.6, rh[1] + th_[1]), (0, 1, 0), cg, 34)]
tiles = []
for nm, d, up, c_, h_ in views:
    im = render_col(G, d, up, c_, h_)
    ImageDraw.Draw(im).text((6, 6), nm, fill=(255, 255, 0))
    tiles.append(im)
sad = [b for b in pr["boxes"] if b["base"] == "tb_saddle_SE"][0]
cs_ = (sad["x"], sad["z"] + 2, -sad["y"])
im = render_col(G, (-th_[0] * 0.3 - rh[0], -0.35, th_[1] * 0.3 + rh[1]), (0, 1, 0), cs_, 9)
ImageDraw.Draw(im).text((6, 6), "SE_saddle (leaf above)", fill=(255, 255, 0))
tiles.append(im)
sheet = Image.new("RGB", (900 * 3, 900 * 2))
for k, t in enumerate(tiles):
    sheet.paste(t, ((k % 3) * 900, (k // 3) * 900))
sheet.save(os.path.join(OUT, "s5_placed_SE.png"))
print("->", os.path.join(OUT, "s5_placed_SE.png"))
