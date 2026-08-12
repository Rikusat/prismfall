"""
PRISMFALL A-3 — クリスタルの glTF 書き出し（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/export_crystal.py

出力: assets/crystals/CRYS_{S,M,L}.glb
前提: tools/gn_crystal.py を先に実行して CRYS_* がある状態。

原点は**底面 z=0**（地面に置く拾得物なので、座標そのままで配置できる）。
検証は tools/check_crystal_glb.py（Blender 不要・ファイル直読み）で行う。
"""

import bpy
import os

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUTDIR = os.path.join(REPO, "assets", "crystals")
KEYS = ["CRYS_S", "CRYS_M", "CRYS_L"]

os.makedirs(OUTDIR, exist_ok=True)
out = []

for key in KEYS:
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj = bpy.data.objects.get(key)
    if obj is None:
        out.append({"key": key, "error": "object missing - run tools/gn_crystal.py first"})
        continue
    # 書き出し時は原点に戻す（プレビュー用に並べた location を持ち込まない）
    keep = tuple(obj.location)
    obj.location = (0, 0, 0)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    path = os.path.join(OUTDIR, key + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,          # GN をベイクして書き出す
        export_materials="EXPORT",
        export_extras=True,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
    )
    obj.select_set(False)
    obj.location = keep
    out.append({"key": key, "bytes": os.path.getsize(path)})

result = {"outdir": OUTDIR, "exported": out,
          "total_bytes": sum(o.get("bytes", 0) for o in out)}
