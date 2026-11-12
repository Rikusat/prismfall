# -*- coding: utf-8 -*-
"""Blender（背景）: 原本の glb を 1 体ずつ読み、テクスチャ色の Workbench で 3/4 の向きから 1 枚（形とテクスチャを見るだけ・原本は書き換えない）。
   blender -b -P bl_peek.py -- <出力 dir> <glb> [<glb> ...]"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out_dir, files = argv[0], argv[1:]
os.makedirs(out_dir, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "TEXTURE"
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.show_shadows = True
    sc.render.resolution_x, sc.render.resolution_y = 800, 520
    sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.05, 0.05, 0.08)
    sc.view_settings.view_transform = "Standard"
    return sc


for f in files:
    sc = reset()
    bpy.ops.import_scene.gltf(filepath=f)
    objs = [o for o in sc.objects if o.type == "MESH"]
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    ctr = (lo + hi) / 2
    rad = (hi - lo).length / 2
    cam_d = bpy.data.cameras.new("c")
    cam_d.lens = 60
    cam = bpy.data.objects.new("c", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    # 長手を横に見る 3/4（方位 35°・仰角 22°）
    ext = hi - lo
    az = math.radians(35.0 if ext.x >= ext.y else 125.0)
    el = math.radians(22.0)
    dist = rad / math.tan(math.radians(13.0))
    cam.location = ctr + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
    name = os.path.splitext(os.path.basename(f))[0]
    sc.render.filepath = os.path.join(out_dir, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("[PEEK]", name, "ext", tuple(round(v, 3) for v in ext))
