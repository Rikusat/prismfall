"""
PRISMFALL A-8 — ハザードのレビュー画像（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/render_hazard_review.py

出力: assets/hazards/HAZ_review.png（2種 + スケール感）
      assets/hazards/HAZ_CRYSTAL_SPIKE_review.png / HAZ_LASER_GRID_review.png
"""

import os

import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(REPO, "assets", "hazards")
COL = "PF_HAZARD_PREVIEW"

VIEW_COLORS = {
    "METAL_BODY": (0.10, 0.10, 0.12, 1.0),
    "METAL_SUB": (0.30, 0.30, 0.36, 1.0),
    "GLOW_CORE": (0.85, 0.12, 0.62, 1.0),
    "GLOW_LINE": (0.15, 0.75, 0.85, 1.0),
    "CRYSTAL_NODE": (0.55, 0.38, 0.95, 1.0),
}
for name, col in VIEW_COLORS.items():
    m = bpy.data.materials.get(name)
    if m:
        m.diffuse_color = col

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "MATERIAL"
scene.render.image_settings.file_format = "PNG"

cam_data = bpy.data.cameras.get("PF_REVIEW_CAM") or bpy.data.cameras.new("PF_REVIEW_CAM")
cam = bpy.data.objects.get("PF_REVIEW_CAM")
if cam is None:
    cam = bpy.data.objects.new("PF_REVIEW_CAM", cam_data)
    scene.collection.objects.link(cam)
scene.camera = cam

objs = [o for o in bpy.data.collections[COL].objects
        if o.type == "MESH" and o.name.startswith("HAZ_")]
hidden = []
for o in bpy.data.objects:
    if o.type == "MESH" and o not in objs and not o.hide_render:
        o.hide_render = True
        hidden.append(o)

out = []


def shoot(path, res):
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    out.append({"file": os.path.basename(path), "bytes": os.path.getsize(path)})


def frame(objects, off, res, path, lens=50.0):
    pts = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (lo + hi) / 2.0
    span = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
    cam_data.type = "PERSP"
    cam_data.lens = lens
    cam.location = c + Vector(off).normalized() * span * 1.6
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    shoot(path, res)


frame(objs, (-0.9, -1.3, 0.7), (2000, 900), os.path.join(OUT, "HAZ_review.png"))
for key in ("HAZ_CRYSTAL_SPIKE", "HAZ_LASER_GRID"):
    o = bpy.data.objects[key]
    others = [x for x in objs if x is not o]
    for x in others:
        x.hide_render = True
    frame([o], (-0.8, -1.2, 0.85), (1100, 1100), os.path.join(OUT, key + "_review.png"))
    for x in others:
        x.hide_render = False

for o in hidden:
    o.hide_render = False

result = {"outdir": OUT, "rendered": out}
