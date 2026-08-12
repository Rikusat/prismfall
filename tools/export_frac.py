"""
PRISMFALL A-4 — 破砕プリセットの glTF 書き出し（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/export_frac.py

出力: assets/fracture/FRAC_{blade,crystal}_{lo,hi}.glb
  1ファイルに**全破片を別ノードとして**入れる（Niagara が1枚ずつメッシュとして使う）。
  破片は元の位置のまま = **t=0 で元形状に組み上がる**。飛散は UE 側のアニメーション。

前提: tools/frac_preset.py を先に実行して FRAC_* がある状態。
検証は tools/check_frac_glb.py（Blender 不要・ファイル直読み）。
"""

import bpy
import os

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUTDIR = os.path.join(REPO, "assets", "fracture")
KEYS = ["FRAC_blade_lo", "FRAC_blade_hi", "FRAC_crystal_lo", "FRAC_crystal_hi"]

os.makedirs(OUTDIR, exist_ok=True)
col = bpy.data.collections["PF_FRAC_PREVIEW"]
out = []

for key in KEYS:
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ps = [o for o in col.objects if o.name.startswith(key + "_")]
    keep = [(o, tuple(o.location)) for o in ps]
    for o in ps:
        o.location = (0, 0, 0)          # プレビュー用の並べ位置を持ち込まない
        o.select_set(True)
    if ps:
        bpy.context.view_layer.objects.active = ps[0]

    path = os.path.join(OUTDIR, key + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True,
        export_apply=True, export_materials="EXPORT", export_extras=True,
        export_yup=True, export_cameras=False, export_lights=False,
        export_animations=False,
    )
    for o, loc in keep:
        o.select_set(False)
        o.location = loc
    out.append({"key": key, "pieces": len(ps), "bytes": os.path.getsize(path)})

result = {"outdir": OUTDIR, "exported": out,
          "total_bytes": sum(o["bytes"] for o in out)}
