# -*- coding: utf-8 -*-
"""Blender（画面の外）で参照動画から框を抜く + EEVEE で 1 枚描けるかの下見。
   blender -b --factory-startup --python bl_video_frames.py -- <mp4> <出力フォルダ>"""
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
mp4, out = argv[0], argv[1]
os.makedirs(out, exist_ok=True)

# ---- 1. 動画の框（VSE で描く）----
sc = bpy.context.scene
sc.sequence_editor_create()
se = sc.sequence_editor
strips = se.strips if hasattr(se, "strips") else se.sequences
st = strips.new_movie(name="ref", filepath=mp4, channel=1, frame_start=1)
fps = st.fps if hasattr(st, "fps") else 24.0
n = st.frame_final_duration
el = st.elements[0] if len(st.elements) else None
w = el.orig_width if el else 1280
h = el.orig_height if el else 720
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
sc.render.use_sequencer = True
sc.render.image_settings.file_format = "PNG"
sc.frame_start, sc.frame_end = 1, n
print("[VID] 框の数 %d・fps %.2f・寸法 %d x %d" % (n, fps, w, h))
done = []
for k in range(0, 10):
    t = 0.5 * k
    f = 1 + int(round(t * fps))
    if f > n:
        break
    sc.frame_set(f)
    sc.render.filepath = os.path.join(out, "look_target_t%03.1fs.png" % t)
    bpy.ops.render.render(write_still=True)
    done.append(f)
print("[VID] 抜いた框 %s" % done)

# ---- 2. EEVEE の下見（立方体 1 つ）----
bpy.ops.scene.new(type="NEW")
s2 = bpy.context.scene
s2.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE_NEXT"
s2.render.resolution_x, s2.render.resolution_y = 320, 180
bpy.ops.mesh.primitive_cube_add(size=2)
bpy.ops.object.camera_add(location=(6, -6, 4), rotation=(1.1, 0, 0.78))
s2.camera = bpy.context.object
bpy.ops.object.light_add(type="SUN", location=(0, 0, 10))
s2.render.filepath = os.path.join(out, "eevee_test.png")
bpy.ops.render.render(write_still=True)
print("[VID] EEVEE engine=%s 描けた %s" % (s2.render.engine, os.path.exists(s2.render.filepath)))
