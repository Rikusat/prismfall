"""
PRISMFALL A-7 ステップ2 — 組み立て済みステージのレビュー画（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/render_stage_layout.py

前提: tools/stage_build.py を先に実行して PF_STAGE_* コレクションがある状態。
出力: assets/stages/STAGE_CRYSTAL_FACTORY_review.png
      assets/stages/STAGE_SHATTERED_PLAINS_review.png

■ 真上から見る
  レイアウト（3層構造・ワープ位置・ランプの方位）を判断するのが目的なので、
  斜め 65° ではなく**真上**にする。高低差は cavity と outline の陰影で読む。

■ マテリアルを触らない
  マスターマテリアルは他アセットと共有。Workbench + cavity で形だけ読ませる。
"""

import os

import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUTDIR = os.path.join(REPO, "assets", "stages")
STAGES = ["STAGE_CRYSTAL_FACTORY", "STAGE_SHATTERED_PLAINS"]
RES = 1400

out = []
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "SINGLE"
sh.single_color = (0.62, 0.62, 0.66)
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.show_object_outline = True
scene.display.render_aa = "8"
scene.world = scene.world or bpy.data.worlds.new("PF_REVIEW_WORLD")
scene.world.color = (0.045, 0.035, 0.070)
scene.render.resolution_x = RES
scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

cam_data = bpy.data.cameras.get("PF_TOP_CAM") or bpy.data.cameras.new("PF_TOP_CAM")
cam_data.type = "ORTHO"
cam = bpy.data.objects.get("PF_TOP_CAM")
if cam is None:
    cam = bpy.data.objects.new("PF_TOP_CAM", cam_data)
    scene.collection.objects.link(cam)
cam.data = cam_data
cam.rotation_euler = (0.0, 0.0, 0.0)      # 真上から見下ろす
scene.camera = cam

for key in STAGES:
    coll = bpy.data.collections.get("PF_" + key)
    if coll is None or not coll.objects:
        out.append({"key": key, "error": "collection missing - run tools/stage_build.py first"})
        continue
    targets = [o for o in coll.objects if o.type == "MESH"]

    xs, ys, zs = [], [], []
    for o in targets:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
    cx, cy = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5
    cam_data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.04
    cam_data.clip_start = 1.0
    cam_data.clip_end = 500.0
    cam.location = (cx, cy, max(zs) + 200.0)

    hidden = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o not in targets and not o.hide_render:
            o.hide_render = True
            hidden.append(o.name)

    path = os.path.join(OUTDIR, key + "_review.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

    for n in hidden:
        bpy.data.objects[n].hide_render = False

    out.append({"key": key, "wrote": os.path.basename(path),
                "bytes": os.path.getsize(path) if os.path.exists(path) else 0,
                "objects": len(targets), "ortho_scale": round(cam_data.ortho_scale, 2),
                "hidden": len(hidden)})

result = {"outdir": OUTDIR, "rendered": out}
