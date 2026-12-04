# -*- coding: utf-8 -*-
"""素材の回: x2_meshes.py のメッシュを UE なしで下見する（形と外形だけ・材は見ない）。
   py -3 -X utf8 tools/vfx/x2_mesh_preview.py <出力の png> <名前[,名前…]> [--cam x,y,z] [--at x,y,z] [--fov 60] [--size 900x600]
   名前に Wall = 壁の 5 節を並べて 1 枚に。面 = 薄い青・線の重み（盾 = UV0.x・結晶 = 辺までの距離）で白い線を描く。"""
import math
import runpy
import sys
import os

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
XM = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "x2_meshes.py"))
S = XM["STRIDE"]


def arg(name, dflt):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else dflt


out = sys.argv[1]
names = sys.argv[2].split(",")
W, H = (int(x) for x in arg("--size", "900x600").split("x"))
cam = np.array([float(x) for x in arg("--cam", "-700,0,260").split(",")])
at = np.array([float(x) for x in arg("--at", "200,0,80").split(",")])
fov = float(arg("--fov", "60"))
ALL = XM["build_all"]()

tris = []   # (p[3x3], attr[3x(lineweight)], kind)
for nm in names:
    if nm == "Wall":
        for i in range(5):
            m = ALL["Wall_%d" % i]
            off = np.array([0.0, (i - 2) * 280.0, 0.0])
            v = np.array(m.v).reshape(-1, S)
            for k in range(0, len(m.t), 3):
                ids = m.t[k:k + 3]
                tris.append((v[ids, 0:3] + off, v[ids][:, [6, 7, 8]], 1))
    else:
        m = ALL[nm]
        v = np.array(m.v).reshape(-1, S)
        kind = 1 if nm.startswith(("Wall", "Crystal")) else 0
        for k in range(0, len(m.t), 3):
            ids = m.t[k:k + 3]
            tris.append((v[ids, 0:3], v[ids][:, [6, 7, 8]], kind))

fw = at - cam; fw /= np.linalg.norm(fw)
rt = np.cross(np.array([0, 0, 1.0]), fw); rt /= np.linalg.norm(rt)
up = np.cross(fw, rt)
f = (W / 2) / math.tan(math.radians(fov) / 2)


def proj(p):
    d = p - cam
    z = d @ fw
    return np.array([W / 2 + f * (d @ rt) / z, H / 2 - f * (d @ up) / z, z])


img = np.zeros((H, W, 3), np.float32)
img[:] = (0.05, 0.06, 0.12)
order = sorted(range(len(tris)), key=lambda i: -np.linalg.norm(tris[i][0].mean(axis=0) - cam))
L = np.array([-0.4, 0.5, 0.75]); L /= np.linalg.norm(L)
for i in order:
    P, A, kind = tris[i]
    q = np.array([proj(p) for p in P])
    if (q[:, 2] <= 5).any():
        continue
    n = np.cross(P[1] - P[0], P[2] - P[0]); n /= (np.linalg.norm(n) or 1)
    sh = 0.35 + 0.65 * abs(n @ L)
    x0, x1 = int(max(0, math.floor(q[:, 0].min()))), int(min(W - 1, math.ceil(q[:, 0].max())))
    y0, y1 = int(max(0, math.floor(q[:, 1].min()))), int(min(H - 1, math.ceil(q[:, 1].max())))
    if x1 < x0 or y1 < y0:
        continue
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    den = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
    if abs(den) < 1e-9:
        continue
    b0 = ((q[1, 1] - q[2, 1]) * (xs - q[2, 0]) + (q[2, 0] - q[1, 0]) * (ys - q[2, 1])) / den
    b1 = ((q[2, 1] - q[0, 1]) * (xs - q[2, 0]) + (q[0, 0] - q[2, 0]) * (ys - q[2, 1])) / den
    b2 = 1 - b0 - b1
    inside = (b0 >= 0) & (b1 >= 0) & (b2 >= 0)
    if not inside.any():
        continue
    if kind == 1:
        # 辺までの距離 cm（3 つの最小）
        d0 = b0 * A[0, 0]; d1 = b1 * A[1, 1]; d2 = b2 * A[2, 2]
        dist = np.minimum(np.minimum(d0, d1), d2)
        line = np.clip(1.0 - dist / 3.0, 0, 1)
    else:
        lw = b0 * A[0, 0] + b1 * A[1, 0] + b2 * A[2, 0]
        line = np.clip((lw - 0.55) / 0.35, 0, 1)
    face = np.array([0.20, 0.45, 0.95]) * sh
    a_face = 0.30
    sub = img[y0:y1 + 1, x0:x1 + 1]
    col = face[None, None, :] * (1 - line[..., None]) + np.array([0.9, 0.97, 1.0])[None, None, :] * line[..., None]
    al = (a_face + (1 - a_face) * line)[..., None] * inside[..., None]
    sub[:] = sub * (1 - al) + col * al
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(out)
print("ok", out, len(tris), "面")
