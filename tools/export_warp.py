"""
PRISMFALL A-5 — ワープゲートの glTF 書き出し（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/export_warp.py

出力: assets/warp/WARP_gate_{bi,one,rand}.glb
前提: tools/warp_gate.py を先に実行して WARP_gate_* がある状態。

原点は**開口の中心の真下・地面レベル (x=0, y=0, z=0)**。
枠の軸は Y（機体は ±Y 方向に通過する）。検証は tools/check_warp_glb.py。
"""

import bpy
import os

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUTDIR = os.path.join(REPO, "assets", "warp")
KEYS = ["WARP_gate_bi", "WARP_gate_one", "WARP_gate_rand"]

os.makedirs(OUTDIR, exist_ok=True)
out = []

for key in KEYS:
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj = bpy.data.objects.get(key)
    if obj is None:
        out.append({"key": key, "error": "object missing - run tools/warp_gate.py first"})
        continue
    keep = tuple(obj.location)
    obj.location = (0, 0, 0)          # プレビュー用に並べた位置を持ち込まない
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    path = os.path.join(OUTDIR, key + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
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
