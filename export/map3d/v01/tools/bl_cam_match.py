# Blender（裏で動かす・v01b）: scene_all.gltf を読み、ref_cameras.json の Blender の数でカメラを置いて Workbench で描く（輪郭の突き合わせ用）。
# ref_cameras.gltf も取り込み、取り込んだカメラの画角と向きが JSON と同じかを書く。
import bpy
import json
import math
import sys
import time

EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
OUT = "C:/xgear_tools/map3d/out/bl_cam"
import os
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
t0 = time.time()
bpy.ops.import_scene.gltf(filepath=EXP + "/scene/scene_all.gltf")
bpy.ops.import_scene.gltf(filepath=EXP + "/sky/ref_cameras.gltf")
cams = json.load(open(EXP + "/sky/ref_cameras.json", encoding="utf-8"))["views"]
rep = {"import_sec": round(time.time() - t0, 1), "gltf_cameras": {}}
for o in bpy.data.objects:
    if o.type == "CAMERA" and o.name.startswith("REFCAM_"):
        n = o.name[len("REFCAM_"):]
        d = o.data
        ax = 2 * math.atan((d.sensor_width / 2) / d.lens) if d.sensor_fit != "VERTICAL" else None
        rep["gltf_cameras"][n] = {"loc": [round(v, 3) for v in o.matrix_world.translation], "euler_deg": [round(math.degrees(v), 3) for v in o.matrix_world.to_euler("XYZ")],
                                  "sensor_fit": d.sensor_fit, "lens": round(d.lens, 4), "sensor_width": d.sensor_width, "angle_x_deg": round(math.degrees(d.angle_x), 4)}
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "MATERIAL"
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
cd = bpy.data.cameras.new("MATCH")
cam = bpy.data.objects.new("MATCH", cd)
sc.collection.objects.link(cam)
sc.camera = cam
for name, v in cams.items():
    b = v["blender"]
    cam.location = b["location_m"]
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = [math.radians(x) for x in b["rotation_euler_xyz_deg"]]
    cd.sensor_fit = "HORIZONTAL"
    cd.sensor_width = b["sensor_width_mm"]
    cd.lens = b["lens_mm"]
    cd.clip_start = 0.1
    cd.clip_end = 20000.0
    sc.render.filepath = "%s/wb_%s.png" % (OUT, name)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    rep.setdefault("render_sec", {})[name] = round(time.time() - t, 1)
print("BLCAM " + json.dumps(rep))
