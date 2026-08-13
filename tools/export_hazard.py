"""
PRISMFALL A-8 — ハザード素体の glTF 書き出し（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/export_hazard.py

出力: assets/hazards/HAZ_*.glb
前提: tools/haz_hazard.py を先に実行して HAZ_* がある状態。
原点は底面 z=0。寸法は設計判断（provisional）を extras に刻む。
検証は tools/check_hazard_glb.py（ファイル直読み・独立再計算）。
"""

import os

import bpy

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUTDIR = os.path.join(REPO, "assets", "hazards")

os.makedirs(OUTDIR, exist_ok=True)
col = bpy.data.collections.get("PF_HAZARD_PREVIEW")
keys = sorted(o.name for o in col.objects
              if o.type == "MESH" and o.name.startswith("HAZ_")) if col else []

out = []
for key in keys:
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj = bpy.data.objects[key]
    keep = tuple(obj.location)
    obj.location = (0, 0, 0)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    path = os.path.join(OUTDIR, key + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True,
        export_apply=True, export_materials="EXPORT", export_extras=True,
        export_yup=True, export_cameras=False, export_lights=False,
        export_animations=False,
    )
    obj.select_set(False)
    obj.location = keep
    out.append({"key": key, "bytes": os.path.getsize(path)})

result = {"outdir": OUTDIR, "exported": out,
          "total_bytes": sum(o["bytes"] for o in out)}
