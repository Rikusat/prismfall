# -*- coding: utf-8 -*-
"""sky_post.py — J4 の面 6 枚（UE の撮る部品・画角 90°）から、Blender の World に使える全周の画（equirectangular）を作る。UE なし。
向き（Blender の Environment Texture の既定の写し方）: 画の横 u（左 0 → 右 1）の真ん中 u = 0.5 = Blender の +X = 東・u = 0.25 = +Y = 北・u = 0.75 = −Y = 南・両端 = −X = 西（太陽の側）。
  画の縦: 上の端 = 真上・下の端 = 真下・真ん中の行 = 地平。
  Blender の向き d_b → UE の向き d_ue = (x_b, −y_b, z_b)（位置と同じ鏡映）。
面の画素 → 向き: UE の FRotationMatrix（前 X・右 Y・上 Z）。画の右 = 右の軸・画の上 = 上の軸（画角 90° の正方形）。
"""
import json
import math
import os
import sys

import numpy as np

sys.path.append("C:/xgear_tools/map3d/pylib")
import OpenEXR  # noqa: E402
from PIL import Image  # noqa: E402

W = "C:/xgear_tools/map3d"
REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
DST = REPO + "/export/map3d/v01/sky"
CUBE = [("px", 0.0, 0.0), ("nx", 0.0, 180.0), ("py", 0.0, 90.0), ("ny", 0.0, -90.0), ("pz", 90.0, 0.0), ("nz", -90.0, 0.0)]
TIMES = ["t0000_morning", "t0090_day", "t0180_sunset", "t0300_night"]
EW, EH = 2048, 1024


def rot_axes(pitch, yaw, roll=0.0):
    p, y, r = map(math.radians, (pitch, yaw, roll))
    SP, CP, SY, CY, SR, CR = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    X = np.array([CP * CY, CP * SY, SP])
    Y = np.array([SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP])
    Z = np.array([-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP])
    return X, Y, Z


def read_face(path):
    if path.endswith(".exr"):
        f = OpenEXR.File(path)
        px = f.channels()["RGBA"].pixels if "RGBA" in f.channels() else np.dstack([f.channels()[c].pixels for c in "RGBA"])
        return px.astype(np.float32)
    im = np.asarray(Image.open(path).convert("RGBA"), dtype=np.float32) / 255.0
    return im


def equirect_dirs_ue():
    u = (np.arange(EW) + 0.5) / EW
    v = (np.arange(EH) + 0.5) / EH
    uu, vv = np.meshgrid(u, v)
    lon = (0.5 - uu) * 2 * math.pi          # Blender: u = 0.5 − atan2(y, x)/2π
    lat = (0.5 - vv) * math.pi               # 上の行 = +π/2
    xb = np.cos(lat) * np.cos(lon)
    yb = np.cos(lat) * np.sin(lon)
    zb = np.sin(lat)
    return np.stack([xb, -yb, zb], axis=-1)   # UE の向き


def stitch(faces):
    D = equirect_dirs_ue()
    out = np.zeros((EH, EW, faces[CUBE[0][0]].shape[2]), dtype=np.float32)
    best = np.full((EH, EW), -1e9)
    for nm, pitch, yaw in CUBE:
        F, R, U = rot_axes(pitch, yaw)
        img = faces[nm]
        h, w = img.shape[:2]
        df = D @ F
        x = (D @ R) / np.maximum(df, 1e-9)
        y = -(D @ U) / np.maximum(df, 1e-9)
        sel = (df > 0) & (np.abs(x) <= 1.0001) & (np.abs(y) <= 1.0001) & (df > best)
        best = np.where(sel, df, best)
        fx = np.clip((x + 1) / 2 * w - 0.5, 0, w - 1.0001)
        fy = np.clip((y + 1) / 2 * h - 0.5, 0, h - 1.0001)
        x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
        ax, ay = (fx - x0)[..., None], (fy - y0)[..., None]
        s = (img[y0, x0] * (1 - ax) * (1 - ay) + img[y0, x0 + 1] * ax * (1 - ay) + img[y0 + 1, x0] * (1 - ax) * ay + img[y0 + 1, x0 + 1] * ax * ay)
        out[sel] = s[sel]
    return out


def write_exr(path, rgb, alpha=None):
    ch = {"R": rgb[..., 0].astype(np.float16), "G": rgb[..., 1].astype(np.float16), "B": rgb[..., 2].astype(np.float16)}
    if alpha is not None:
        ch["A"] = alpha.astype(np.float16)
    hdr = {"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}
    with OpenEXR.File(hdr, ch) as f:
        f.write(path)


def sun_check(sky, look):
    """いちばん明るい点の向き（Blender の盤面の向き）と、光の値の表の太陽の向き（光が来る方 = 太陽の回転の前の向きの逆）の角の差。"""
    lum = sky[..., :3] @ np.array([0.2126, 0.7152, 0.0722])
    j, i = np.unravel_index(np.argmax(lum), lum.shape)
    D = equirect_dirs_ue()
    d_img = D[j, i]
    p, y, r = look["sun"]["ue_rot_pitch_yaw_roll"]
    fwd, _, _ = rot_axes(p, y, r)
    to_sun = -fwd
    ang = math.degrees(math.acos(max(-1, min(1, float(np.dot(d_img, to_sun) / np.linalg.norm(d_img))))))
    return {"brightest_px": [int(i), int(j)], "brightest_dir_ue": [round(float(x), 4) for x in d_img], "sun_dir_ue": [round(float(x), 4) for x in to_sun],
            "angle_err_deg": round(ang, 2), "sun_elevation_deg": round(math.degrees(math.asin(to_sun[2])), 2)}


def main():
    rep = {}
    for key in TIMES:
        src = W + "/out/j4/" + key
        dst = DST + "/" + key
        os.makedirs(dst, exist_ok=True)
        look = json.load(open(src + "/look_values.json", encoding="utf-8"))
        r = {}
        sky = stitch({nm: read_face("%s/sky_hdr_%s.exr" % (src, nm)) for nm, _, _ in CUBE})
        write_exr(dst + "/sky_%s.exr" % key, sky[..., :3])
        nocl = stitch({nm: read_face("%s/sky_noclouds_hdr_%s.exr" % (src, nm)) for nm, _, _ in CUBE})
        look_png = stitch({nm: read_face("%s/sky_look_%s.png" % (src, nm)) for nm, _, _ in CUBE})
        Image.fromarray(np.clip(look_png[..., :3] * 255 + 0.5, 0, 255).astype(np.uint8)).save(dst + "/sky_%s_look.png" % key, optimize=True)
        diff = float(np.abs(sky[..., :3] - nocl[..., :3]).mean() / max(1e-6, float(nocl[..., :3].mean())))
        r["clouds_rel_diff"] = round(diff, 5)
        if diff > 0.002:
            write_exr(dst + "/sky_%s_noclouds.exr" % key, nocl[..., :3])
            co = stitch({nm: read_face("%s/cloud_only_hdr_%s.exr" % (src, nm)) for nm, _, _ in CUBE})[..., :3]
            # 透けの度合い: C_with = C_cloud·a + C_sky·(1 − a)・C_only = C_cloud·a（黒の上）→ a = (C_only + C_sky − C_with) / C_sky（明るさで）
            wts = np.array([0.2126, 0.7152, 0.0722])
            ls, lw, lo = nocl[..., :3] @ wts, sky[..., :3] @ wts, co @ wts
            a = np.clip((lo + ls - lw) / np.maximum(ls, 1e-4), 0.0, 1.0)
            a[lo < 1e-5] = 0.0
            write_exr(dst + "/clouds_%s_premult.exr" % key, co, a)
            rgba = np.dstack([np.clip(look_png[..., :3], 0, 1), a])
            Image.fromarray(np.clip(rgba * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA").save(dst + "/clouds_%s_look.png" % key, optimize=True)
            r["cloud_cover_mean"] = round(float(a[: EH // 2].mean()), 4)
        r["sun_check"] = sun_check(sky, look)
        r["files"] = {fn: os.path.getsize(os.path.join(dst, fn)) for fn in sorted(os.listdir(dst))}
        rep[key] = r
        print(key, json.dumps({k: v for k, v in r.items() if k != "files"}, ensure_ascii=False), {k: round(v / 1e6, 2) for k, v in r["files"].items()})
    json.dump(rep, open(W + "/out/j4/sky_post_report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
