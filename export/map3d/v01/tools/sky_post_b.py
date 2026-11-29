# -*- coding: utf-8 -*-
"""sky_post_b.py — v01b: J9 で撮り直した面（空の層の球 SKYLB を入れた）から全周の画を作り直す + 地平線の溶け方の全周（env）。
写し方は sky_post.py と同じ（Blender の World の既定 = 画の真ん中 = +X = 東）。v01 の sky_*.exr・*_look.png・*_noclouds.exr・clouds_* を差し替える。"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, "C:/xgear_tools/map3d/work")
sys.path.append("C:/xgear_tools/map3d/pylib")
import sky_post as SP  # noqa: E402
from PIL import Image  # noqa: E402

W = "C:/xgear_tools/map3d"
DST = SP.DST
rep = {}
for key in SP.TIMES:
    src = W + "/out/j9/" + key
    dst = DST + "/" + key
    look = json.load(open(W + "/out/j4/%s/look_values.json" % key, encoding="utf-8"))
    r = {}
    face = lambda tag, ext: {nm: SP.read_face("%s/%s_%s.%s" % (src, tag, nm, ext)) for nm, _, _ in SP.CUBE}
    sky = SP.stitch(face("sky_hdr", "exr"))
    SP.write_exr(dst + "/sky_%s.exr" % key, sky[..., :3])
    nocl = SP.stitch(face("sky_noclouds_hdr", "exr"))
    look_png = SP.stitch(face("sky_look", "png"))
    Image.fromarray(np.clip(look_png[..., :3] * 255 + 0.5, 0, 255).astype(np.uint8)).save(dst + "/sky_%s_look.png" % key, optimize=True)
    diff = float(np.abs(sky[..., :3] - nocl[..., :3]).mean() / max(1e-6, float(nocl[..., :3].mean())))
    r["clouds_rel_diff"] = round(diff, 5)
    for old in ("sky_%s_noclouds.exr" % key, "clouds_%s_premult.exr" % key, "clouds_%s_look.png" % key):
        if os.path.exists(os.path.join(dst, old)):
            os.remove(os.path.join(dst, old))
    if diff > 0.002 and os.path.exists("%s/cloud_only_hdr_px.exr" % src):
        SP.write_exr(dst + "/sky_%s_noclouds.exr" % key, nocl[..., :3])
        co = SP.stitch(face("cloud_only_hdr", "exr"))[..., :3]
        wts = np.array([0.2126, 0.7152, 0.0722])
        ls, lw, lo = nocl[..., :3] @ wts, sky[..., :3] @ wts, co @ wts
        a = np.clip((lo + ls - lw) / np.maximum(ls, 1e-4), 0.0, 1.0)
        a[lo < 1e-5] = 0.0
        SP.write_exr(dst + "/clouds_%s_premult.exr" % key, co, a)
        Image.fromarray(np.clip(np.dstack([np.clip(look_png[..., :3], 0, 1), a]) * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA").save(dst + "/clouds_%s_look.png" % key, optimize=True)
        r["cloud_cover_mean"] = round(float(a[: SP.EH // 2].mean()), 4)
    env = SP.stitch(face("env_hdr", "exr"))
    SP.write_exr(dst + "/env_%s.exr" % key, env[..., :3])
    env_look = SP.stitch(face("env_look", "png"))
    Image.fromarray(np.clip(env_look[..., :3] * 255 + 0.5, 0, 255).astype(np.uint8)).save(dst + "/env_%s_look.png" % key, optimize=True)
    r["sun_check"] = SP.sun_check(sky, look)
    old_sky = None
    r["files"] = {fn: os.path.getsize(os.path.join(dst, fn)) for fn in sorted(os.listdir(dst)) if fn.endswith((".exr", ".png")) and not fn.startswith("ref_")}
    rep[key] = r
    print(key, json.dumps({k: v for k, v in r.items() if k != "files"}, ensure_ascii=False), {k: round(v / 1e6, 2) for k, v in r["files"].items()})
json.dump(rep, open(DST + "/sky_post_report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
