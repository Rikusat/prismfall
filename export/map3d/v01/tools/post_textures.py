# -*- coding: utf-8 -*-
"""post_textures.py — J3 で UE が書いた元の絵（4096² RGBA）を、枝の materials/textures/ へ（5 MiB 以下）。
- 色（Color）と ORM = ゲームの中の大きさ 2048²・RGB（透明が無い）・最大の圧縮。5 MiB を越えたら 1024²（記録する）
- 法線（NormalGL）= glTF の層に同じ絵（2048²・glTF の向きへ直した物）が在る → 指すだけ（同じ物を二重に入れない）
- 表の絵 CRYSTAB = そのまま
"""
import glob
import json
import os
import re

from PIL import Image

W = "C:/xgear_tools/map3d"
REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
DST = REPO + "/export/map3d/v01/materials/textures"
LIMIT = 5 * 1024 * 1024 - 64 * 1024
os.makedirs(DST, exist_ok=True)
idx = json.load(open(W + "/out/j3/materials_index.json", encoding="utf-8"))
names = json.load(open(W + "/out/j3/textures_index.json", encoding="utf-8"))["names"]
gltf_normals = {}
for f in glob.glob(REPO + "/export/map3d/v01/scene/*/NormalGL_*.png"):
    uid = re.search(r"NormalGL_([0-9a-f\-]+)\.png", f).group(1)
    gltf_normals.setdefault(uid, os.path.relpath(f, REPO + "/export/map3d/v01").replace("\\", "/"))
out = {}
for p in sorted(idx["textures"]):
    parts = p.split("/")
    leaf = parts[-1].split(".")[0]
    kind = leaf.split("_")[0]
    src = W + "/out/j3/textures/" + names[p]
    rec = {"ue_path": p, "used_by": idx["textures"][p]}
    if kind == "NormalGL":
        uid = leaf.split("_", 1)[1]
        rec.update({"kind": "法線（OpenGL の向き = glTF と同じ）", "file": gltf_normals.get(uid), "note": "glTF の層に入っている同じ絵を指す（2048²・UE の glTF の書き出しが向きを glTF へ合わせた物）"})
        out[p] = rec
        continue
    if kind == "CRYSTAB":
        fn = "CRYSTAB.png"
        im = Image.open(src)
        im.save(os.path.join(DST, fn), optimize=True, compress_level=9)
        rec.update({"kind": "結晶の面の表（データの絵・1 本 1 行・UV1.y = 行）", "file": "materials/textures/" + fn, "size": list(im.size), "mode": im.mode})
        out[p] = rec
        continue
    asset = parts[5] if len(parts) > 6 and parts[4] == "KitAssets" else parts[-3]
    fn = "%s__%s.png" % (asset, kind)
    im = Image.open(src)
    im.load()
    w0 = im.size
    if im.mode == "RGBA" and im.getchannel("A").getextrema() == (255, 255):
        im = im.convert("RGB")
    size = 2048
    while True:
        im2 = im.resize((size, size), Image.LANCZOS) if im.size != (size, size) else im
        im2.save(os.path.join(DST, fn), optimize=True, compress_level=9)
        if os.path.getsize(os.path.join(DST, fn)) <= LIMIT or size <= 256:
            break
        size //= 2
    rec.update({"kind": {"Color": "色（base color の元）", "ORM": "ORM（R = 隠れ・G = 粗さ・B = 金属）"}.get(kind, kind),
                "file": "materials/textures/" + fn, "size": [size, size], "source_size": list(w0), "mode": im2.mode,
                "bytes": os.path.getsize(os.path.join(DST, fn)), "note": "ゲームの中の大きさ 2048²" if size == 2048 else "🔶 5 MiB に収めるため %d² に縮めた（元 %d²・ゲームの中 2048²）" % (size, w0[0])})
    out[p] = rec
json.dump({"note": "材が使う元の絵（UE の資産の道 → 枝の中のファイル）。元の glb（3D AI Studio）は GitHub に無い = ここが唯一の写し", "textures": out},
          open(W + "/out/j3/textures_map.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sizes = [v.get("bytes", 0) for v in out.values()]
small = [v["file"] for v in out.values() if "🔶" in v.get("note", "")]
missing = [k for k, v in out.items() if not v.get("file")]
print("絵 %d・書いた %d（%.1f MB）・縮めた %d・指す先が無い %d" % (len(out), sum(1 for s in sizes if s), sum(sizes) / 1e6, len(small), len(missing)))
for m in missing[:5]:
    print("  無い:", m)
