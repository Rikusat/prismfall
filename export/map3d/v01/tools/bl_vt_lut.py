# Blender（裏で動かす・v01b・GPU を使わない）: Blender の見えの変換（View Transform + Look）を 3 次元の表（33³・入力は log2 の格子）として取り出す。
# 入力 = 線形（シーンの線形 = Rec.709）の色 → Blender の「Save as Render」で書いた sRGB の値（0〜1）。表は out/bl_vt/<名>.npy（33,33,33,3）。
import bpy
import json
import os

import numpy as np

OUT = "C:/xgear_tools/map3d/out/bl_vt"
os.makedirs(OUT, exist_ok=True)
N = 33
LO, HI = -12.0, 8.0          # log2 の範囲（2^-12 ≈ 0.00024 〜 256）
g = 2.0 ** np.linspace(LO, HI, N)
r_i, g_i, b_i = np.meshgrid(np.arange(N), np.arange(N), np.arange(N), indexing="ij")
cols = np.stack([g[r_i], g[g_i], g[b_i]], axis=-1).reshape(-1, 3)        # 並び = r が一番遅い
W, H = N * N, N
sc = bpy.context.scene
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.color_depth = "16"
vs = sc.view_settings
import re


def enum_names(obj, prop):
    """動的な列挙は bl_rna で空になる = わざと違う値を入れて、誤りの文に並ぶ名前を読む。"""
    try:
        setattr(obj, prop, "__xg_invalid__")
    except TypeError as e:
        m = re.search(r"not found in \((.*)\)", str(e))
        if m:
            return re.findall(r"'([^']*)'", m.group(1))
    return []


avail = {}
for vt in enum_names(vs, "view_transform"):
    try:
        vs.view_transform = vt
    except Exception:  # noqa: BLE001
        continue
    avail[vt] = enum_names(vs, "look")
print("VT_AVAILABLE " + json.dumps(avail))
cands = []
for vt in ("Standard", "Khronos PBR Neutral", "AgX", "Filmic", "ACES 1.3", "ACES 2.0"):
    if vt not in avail:
        continue
    for lk in avail[vt]:
        low = lk.lower()
        if lk == "None" or any(k in low for k in ("punchy", "medium high", "high contrast", "base contrast", "medium contrast")) and "very" not in low:
            cands.append((vt, lk))
img = bpy.data.images.new("xg_lut", W, H, float_buffer=True, alpha=True)
img.colorspace_settings.name = "Linear Rec.709"
px = np.ones((H, W, 4), dtype=np.float32)
flat = cols.reshape(N, N, N, 3)                       # [r, g, b]
for b in range(N):
    for gg in range(N):
        px[b, gg * N:(gg + 1) * N, :3] = flat[:, gg, b, :]          # x = g*N + r ・ y = b
img.pixels.foreach_set(px.ravel())
rep = {}
for vt, lk in cands:
    vs.view_transform = vt
    vs.look = lk
    vs.exposure = 0.0
    vs.gamma = 1.0
    vs.use_curve_mapping = False
    name = (vt + "__" + lk).replace(" ", "_").replace("-", "")
    p = "%s/%s.png" % (OUT, name)
    img.save_render(p, scene=sc)
    im = bpy.data.images.load(p)
    im.colorspace_settings.name = "Non-Color"
    a = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[..., :3]
    lut = np.zeros((N, N, N, 3), dtype=np.float32)
    for b in range(N):
        for gg in range(N):
            lut[:, gg, b, :] = a[b, gg * N:(gg + 1) * N, :]
    np.save("%s/%s.npy" % (OUT, name), lut)
    bpy.data.images.remove(im)
    mid = lut[int((np.log2(0.18) - LO) / (HI - LO) * (N - 1) + 0.5)][int((np.log2(0.18) - LO) / (HI - LO) * (N - 1) + 0.5)][int((np.log2(0.18) - LO) / (HI - LO) * (N - 1) + 0.5)]
    rep[name] = {"view_transform": vt, "look": lk, "gray_0.18_near": [round(float(x), 4) for x in mid], "max": round(float(lut.max()), 4)}
json.dump({"lo": LO, "hi": HI, "n": N, "luts": rep, "available": avail}, open(OUT + "/luts.json", "w"), indent=1)
print("BLVT " + json.dumps(rep))
