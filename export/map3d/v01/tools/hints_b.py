# -*- coding: utf-8 -*-
# v01b: blender_hints.json の world_strength と sky_mean_hdr を、撮り直した全周の画（SKYLB 入り）で出し直す。
# 決め方（v01b で定義を固定）= 上半球で「見えの画（sky_*_look.png を線形へ）の輝度の中央値 ÷ HDR（sky_*.exr）の輝度の中央値」。
# = Blender の Standard・露出 0 で、World の強さにこの数を入れると、空の明るさ（中央値）が UE の見えの画に合う（トーンの曲線は入らない近似）。
import json
import sys
import numpy as np
sys.path.append("C:/xgear_tools/map3d/pylib")
import OpenEXR
from PIL import Image
EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
LW = np.array([0.2126, 0.7152, 0.0722])
def exr(p):
    ch = OpenEXR.File(p).channels()
    return (ch["RGB"].pixels if "RGB" in ch else np.dstack([ch[c].pixels for c in "RGB"])).astype(float)[..., :3]
def s2l(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
p = EXP + "/sky/blender_hints.json"
H = json.load(open(p, encoding="utf-8"))
for k, d in H["times"].items():
    h = exr(EXP + "/sky/%s/sky_%s.exr" % (k, k))
    lk = s2l(np.asarray(Image.open(EXP + "/sky/%s/sky_%s_look.png" % (k, k)).convert("RGB"), float) / 255)
    up = slice(0, h.shape[0] // 2)
    Lh, Ll = (h @ LW)[up], (lk @ LW)[up]
    old = (d["world_strength"], d["sky_mean_hdr"])
    d["world_strength"] = round(float(np.median(Ll) / np.median(Lh)), 4)
    d["sky_mean_hdr"] = round(float(Lh.mean()), 4)
    print(k, "world_strength %.4f → %.4f ・ sky_mean_hdr %.4f → %.4f" % (old[0], d["world_strength"], old[1], d["sky_mean_hdr"]))
H["note"] = H["note"].replace("world_strength = 全周の画（EXR）に掛ける数（UE の見えの画 sky_*_look.png の明るさに合わせた中央値）",
                              "world_strength = 全周の画（EXR）に掛ける数 = 上半球で『見えの画 sky_*_look.png（線形）の輝度の中央値 ÷ EXR の輝度の中央値』（v01b で空の層の球 SKYLB を入れて撮り直し・定義を固定）。sky_mean_hdr = 上半球の EXR の輝度の平均")
json.dump(H, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
