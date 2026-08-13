"""
PRISMFALL A-6 — モンスターのレビュー画像を描画（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/render_monster_review.py

出力: assets/monsters/MON_review.png                     … 全ロースター横並び（ポイント順）
      assets/monsters/MON_CRYSTAL_HARVESTER_review.png   … 後方 3/4（尾と尾側コアの確認用）
      assets/monsters/MON_CRYSTAL_HARVESTER_front.png    … 前方 3/4（前殻の確認用）

前提: tools/mon_monster.py 実行済み（PF_MONSTER_PREVIEW にポイント順で並んでいる）。
Workbench 描画。マテリアルの viewport 色は確認用で、正典の質感は UE 側（CLAUDE.md §5）。
"""

import os

import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(REPO, "assets", "monsters")
COL = "PF_MONSTER_PREVIEW"

# 確認用の viewport 色（レア色ではない。GLOW_CORE=紫系・GLOW_LINE=シアンは docs/00 §4 の系統に合わせる）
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
        if o.type == "MESH" and o.name.startswith("MON_")]
# モンスター以外（ステージ・ワープ等のプレビュー残骸）は全ショットで隠す
hidden = []
for o in bpy.data.objects:
    if o.type == "MESH" and o not in objs and not o.hide_render:
        o.hide_render = True
        hidden.append(o)
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
center = (lo + hi) / 2.0

out = []


def shoot(path, res):
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    out.append({"file": os.path.basename(path), "bytes": os.path.getsize(path)})


# 1) ロースター全景（正面 = -Y から。ポイント順の横並び）
w, h = hi.x - lo.x, hi.z - lo.z
cam_data.type = "ORTHO"
cam_data.ortho_scale = max(w * 1.06, h * 1.06 * (2400 / 760))
cam.location = (center.x, lo.y - 12.0, center.z)
cam.rotation_euler = (1.5707963, 0.0, 0.0)
shoot(os.path.join(OUT, "MON_review.png"), (2400, 760))

# 2) HARVESTER 単体（後方 3/4 と前方 3/4）。他の個体は写り込むので一時的に隠す
hv = bpy.data.objects["MON_CRYSTAL_HARVESTER"]
for o in objs:
    o.hide_render = o is not hv
hp = [hv.matrix_world @ Vector(c) for c in hv.bound_box]
hc = sum(hp, Vector()) / 8.0
cam_data.type = "PERSP"
cam_data.lens = 60.0
for path, off in (
    (os.path.join(OUT, "MON_CRYSTAL_HARVESTER_review.png"), Vector((1.35, 1.85, 1.05))),
    (os.path.join(OUT, "MON_CRYSTAL_HARVESTER_front.png"), Vector((-1.35, -1.85, 0.95))),
):
    cam.location = hc + off
    cam.rotation_euler = (hc - cam.location).to_track_quat("-Z", "Y").to_euler()
    shoot(path, (1100, 1100))
for o in objs:
    o.hide_render = False
for o in hidden:
    o.hide_render = False

result = {"outdir": OUT, "rendered": out}
