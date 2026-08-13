"""
PRISMFALL A-7 ステップ1 — ステージ共通モジュールの glTF 書き出し（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/export_stage.py

出力: assets/stages/MOD_{floor_tile,pillar,pipe,rubble,cover_block}.glb
      assets/stages/STAGE_KIT.blend（作業ファイル）
前提: tools/stage_kit.py を先に実行して MOD_* がある状態。

■ 原点の規約（**モジュールで意味が違う**）
  MOD_floor_tile は **上面が z=0**（歩行面が世界の基準。厚みは下方向）。
  他の4種は **底面が z=0**（床の上に立つ / A-3 クリスタルと同じ）。
  → 検証は tools/check_stage_glb.py が種別ごとに見る。

■ レビュー用の参照オブジェクト（REF_*）は**書き出さない**。
  実スケール確認のために置いただけで、出荷物ではない。
"""

import os

import bpy

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUTDIR = os.path.join(REPO, "assets", "stages")
BLEND = os.path.join(OUTDIR, "STAGE_KIT.blend")
KEYS = ["MOD_floor_tile", "MOD_floor_tile_4m", "MOD_pillar", "MOD_pipe", "MOD_rubble",
        "MOD_cover_block", "MOD_dome_shell"]

os.makedirs(OUTDIR, exist_ok=True)
out = []

for key in KEYS:
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj = bpy.data.objects.get(key)
    if obj is None:
        out.append({"key": key, "error": "object missing - run tools/stage_kit.py first"})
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

# --- ステップ2: 組み立て済みステージ ---------------------------------------- #
# コレクション PF_<STAGE_KEY> の中身をまとめて1ファイルに書き出す。
# インスタンスはメッシュを共有しているので、glTF 側でも1メッシュを多数ノードが
# 参照する形になり、ファイルは配置数ほどには太らない。
STAGES = ["STAGE_CRYSTAL_FACTORY", "STAGE_SHATTERED_PLAINS"]
stage_out = []

for key in STAGES:
    coll = bpy.data.collections.get("PF_" + key)
    if coll is None or not coll.objects:
        stage_out.append({"key": key, "error": "collection missing - run tools/stage_build.py first"})
        continue
    for o in bpy.context.selected_objects:
        o.select_set(False)
    objs = [o for o in coll.objects if o.type == "MESH"]
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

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
    for o in objs:
        o.select_set(False)
    stage_out.append({"key": key, "nodes": len(objs), "bytes": os.path.getsize(path)})

bpy.ops.wm.save_as_mainfile(filepath=BLEND, copy=True)

result = {
    "outdir": OUTDIR,
    "modules": out,
    "stages": stage_out,
    "blend": BLEND,
    "blend_bytes": os.path.getsize(BLEND) if os.path.exists(BLEND) else 0,
    "total_bytes": sum(o.get("bytes", 0) for o in out + stage_out),
}
