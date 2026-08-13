"""
PRISMFALL A-7 — MOD_dome_shell のレビュー画（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/render_dome_review.py

前提: tools/stage_kit.py を先に実行して MOD_dome_shell がある状態。
出力: assets/stages/MOD_dome_shell_review.png

■ スケール参照を必ず入れる
  底面直径 120 m のドームに対し、機体 1.35 m は点にしかならない。
  **Guardian 12.0 m**（`SEN_CRUSHER_WARDEN` / v0.9.1）の高さの角柱を立てて対比させる。
  これがないと「大きい」以上のことが読めない。
  ※ 参照用オブジェクトは**書き出さない**（出荷物ではない）。

■ マテリアルを触らない
  マスターマテリアルは他アセットと共有。Workbench + cavity で形だけ読ませる。
"""

import math
import os

import bmesh
import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(REPO, "assets", "stages", "MOD_dome_shell_review.png")
KEY = "MOD_dome_shell"
GUARDIAN_H = 12.0
COLLECTION = "PF_STAGE_PREVIEW"

dome = bpy.data.objects.get(KEY)
if dome is None:
    result = {"error": "MOD_dome_shell not built; run tools/stage_kit.py first"}
else:
    coll = bpy.data.collections.get(COLLECTION)
    R = dome.dimensions.x * 0.5

    # --- スケール参照（Guardian 12.0 m の角柱を数本） -----------------------
    for n in list(bpy.data.objects):
        if n.name.startswith("REF_guardian"):
            bpy.data.objects.remove(n, do_unlink=True)
    refs = []
    for i, rr in enumerate((0.0, R * 0.45, R * 0.85)):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        me = bpy.data.meshes.new(f"REF_guardian_{i}")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"REF_guardian_{i}", me)
        o.scale = (3.0, 3.0, GUARDIAN_H)
        o.location = (rr, 0.0, GUARDIAN_H * 0.5)
        coll.objects.link(o)
        refs.append(o)

    targets = [dome] + refs

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "SINGLE"
    sh.single_color = (0.62, 0.62, 0.66)
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.show_object_outline = True
    # 🔴 裏面カリングを**有効**にする。法線が内向きなので、外から見ると手前の壁が
    #    カリングされて抜け、**内壁と内部のスケール参照が見える**（内壁シェルの正しい見せ方）。
    #    無効だと外皮が見えるだけで、内側の構造もドームの深さも読めない。
    sh.show_backface_culling = True
    scene.display.render_aa = "8"
    scene.world = scene.world or bpy.data.worlds.new("PF_REVIEW_WORLD")
    scene.world.color = (0.045, 0.035, 0.070)
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.image_settings.file_format = "PNG"

    cam_data = bpy.data.cameras.get("PF_DOME_CAM") or bpy.data.cameras.new("PF_DOME_CAM")
    cam_data.type = "ORTHO"
    cam = bpy.data.objects.get("PF_DOME_CAM")
    if cam is None:
        cam = bpy.data.objects.new("PF_DOME_CAM", cam_data)
        scene.collection.objects.link(cam)
    cam.data = cam_data

    # 断面が読めるよう、やや上から見下ろす斜め視点
    RX, RZ = 1.20, 0.35
    from mathutils import Euler
    rot = Euler((RX, 0.0, RZ), "XYZ")
    Rm = rot.to_matrix()
    fwd = Rm @ Vector((0.0, 0.0, -1.0))
    right = Rm @ Vector((1.0, 0.0, 0.0))
    up = Rm @ Vector((0.0, 1.0, 0.0))

    corners = []
    for o in targets:
        for c in o.bound_box:
            corners.append(o.matrix_world @ Vector(c))
    center = sum(corners, Vector((0, 0, 0))) / len(corners)
    us = [(p - center).dot(right) for p in corners]
    vs = [(p - center).dot(up) for p in corners]
    ds = [(p - center).dot(fwd) for p in corners]
    center = center + right * ((min(us) + max(us)) * 0.5) + up * ((min(vs) + max(vs)) * 0.5)
    cam_data.ortho_scale = max((max(us) - min(us)) * 1.06,
                               (max(vs) - min(vs)) * 1.06 * 1600 / 900)
    cam_data.clip_start, cam_data.clip_end = 1.0, 2000.0
    cam.rotation_euler = rot
    cam.location = center - fwd * (abs(min(ds)) + 400.0)
    scene.camera = cam

    hidden = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o not in targets and not o.hide_render:
            o.hide_render = True
            hidden.append(o.name)

    scene.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    for n in hidden:
        bpy.data.objects[n].hide_render = False

    result = {
        "wrote": OUT,
        "bytes": os.path.getsize(OUT) if os.path.exists(OUT) else 0,
        "dome_base_diameter_m": round(dome.dimensions.x, 3),
        "dome_height_m": round(dome.dimensions.z, 3),
        "guardian_ref_h_m": GUARDIAN_H,
        "ortho_scale": round(cam_data.ortho_scale, 2),
    }
