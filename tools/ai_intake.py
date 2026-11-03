"""
PRISMFALL v1.1 — AI 生成 GLB の検品フロー ①〜⑤（Blender 内で実行 / docs/13 §4）

🔴 **v190 の注意書き — これは機体の取込経路では「ない」。**
   本ファイルは Blender 内で動く**開発初期の検品道具**で、`xgear_ready.py` からは
   **一度も呼ばれていない**（ready の工程に Blender 依存は 0 件 = v190 で確認）。
   機体（prismfall_gears 配下）の取込は **Blender 不要**の経路を通る:
     conform_static_front.py → conform_gear_axis.py → gen_emissive_mask.py
       → ue/02_import_ai_assets.py → ue/11_reimport_gears.py
   v190 で CC がこの docstring を読んで「取込には Blender が要る」と**誤って結論**し、
   1 版ぶん足止めした。同じ誤りを繰り返さないための注記（docs/56 §5.80）。

  uv run --no-project python tools/bmcp.py tools/ai_intake.py

JOBS を編集して実行。confirmed=True のジョブだけ assets/ai_processed/{key}_ai.glb へ再エクスポート。

🔴 規律（docs/13 §4）:
  - 原本（assets/ai_models/）は無加工。インポートして測るだけ。
  - 補正は **Transform のみ**（回転・スケール・平行移動）。メッシュ編集・リメッシュ・自動修正は禁止。
  - ポリ数は**予算超過でも reject しない**（実測記録のみ / Nanite 前提）。
  - 検査 NG は修正せず報告して止まる。
"""

import math
import os

import bpy
from mathutils import Matrix, Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
AI_DIR = os.path.join(REPO, "assets", "ai_models")

# ============================ JOBS（検品ごとに編集） ============================ #
# 🔴 SEN_CRUSHER_WARDEN 先行 conform（Ric 裁定 2026-08-15 / guradian/22_28_08 = 推定承認済み）。
#    設計寸法 = **全高 12.0 m**（docs/00 §5g.2 の確定値・v0.9.1 上方修正。Guardian 帯 8〜12 の上限側 =
#    「範囲制圧・極高攻撃力」の重量級という §2b/§5g.2 の役割区分に一致。EXECRATOR=8.0 が高速軽量側）。
# 過去の JOBS（EVO 6体 1.55/1.76/1.90 ほか）は git 履歴参照。
# F-1 Guardian 第3体（差し戻し再棚卸し 2026-08-16 / guradian/04_32_03 = トークン確定対応）。
# EXECRATOR 非該当（正典シート = 細身多刃の浮遊体 vs 本体 = ハルバード重装ナイト → 別系統）。
# 暫定キー SEN_VOID_LANCER・全高 9.0（帯 8〜12 内・WARDEN12/KEEPER10 との序列差）。
JOBS = [
    dict(input="ChatGPT_Image_2026815_04_32_03_Armored_figure_with_purple_accents_and_spear_Prism_31_320441b8.glb",
         key="SEN_VOID_LANCER", target=("height", 9.0), rot_z_deg=-90.0, confirmed=True),
]
# 🚪 準備済み（Ric 裁定待ち・実行禁止 = 並行整備タスクの不可侵事項）:
# MON_SHARD_HOUND の再 conform 2.0m（docs/16 §3.1 R1-2 の提案）。裁定が出たら↑の JOBS を
# 下の1行に差し替えて `uv run --no-project python tools/bmcp.py tools/ai_intake.py --timeout 480`:
# JOBS = [dict(input="ChatGPT_Image_2026814_02_04_50_Crystal_embedded_beast_with_glowing_features_Prism_31_c6491a82.glb",
#              key="MON_SHARD_HOUND", target=("max_extent", 2.0), rot_z_deg=-90.0, confirmed=True)]
# ============================================================================== #

COLL = "PF_AI_INTAKE"


def _collection():
    c = bpy.data.collections.get(COLL)
    if c is None:
        c = bpy.data.collections.new(COLL)
        bpy.context.scene.collection.children.link(c)
    return c


def world_bounds(objs):
    pts = [o.matrix_world @ Vector(cc) for o in objs for cc in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def _emission_kind(mat):
    if not mat or not mat.use_nodes:
        return "none"
    for node in mat.node_tree.nodes:
        sockets = []
        if node.type == "EMISSION":
            sockets = [node.inputs.get("Color")]
        elif node.type == "BSDF_PRINCIPLED":
            emi = node.inputs.get("Emission Color") or node.inputs.get("Emission")
            stre = node.inputs.get("Emission Strength")
            if stre is not None and not stre.is_linked and stre.default_value <= 0.0:
                continue
            sockets = [emi]
        for s in sockets:
            if s is None:
                continue
            if s.is_linked:
                up = s.links[0].from_node
                return "baked_texture" if up.type == "TEX_IMAGE" else "material_param"
            v = getattr(s, "default_value", None)
            if v is not None and len(v) >= 3 and max(v[:3]) > 0.0:
                return "material_param"
    return "none"


coll = _collection()
results = []
for job in JOBS:
    # 前回分を掃除
    for o in list(coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    src = os.path.join(AI_DIR, job["input"])
    assert os.path.exists(src), "input not found: " + src
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=src)
    imported = [o for o in bpy.data.objects if o not in before]
    for o in imported:
        for uc in o.users_collection:
            uc.objects.unlink(o)
        coll.objects.link(o)
    mesh_objs = [o for o in imported if o.type == "MESH"]

    # 実測（補正前）
    lo0, hi0 = world_bounds(mesh_objs)
    raw = [round(hi0[i] - lo0[i], 4) for i in range(3)]
    tris = 0
    mats = []
    uvs = set()
    for o in mesh_objs:
        me = o.data
        tris += sum(max(0, len(p.vertices) - 2) for p in me.polygons)
        for uv in me.uv_layers:
            uvs.add(uv.name)
        for m in me.materials:
            if m and m.name not in [x["name"] for x in mats]:
                imgs = sorted({n.image.name for n in m.node_tree.nodes
                               if m.use_nodes and n.type == "TEX_IMAGE" and n.image})
                mats.append({"name": m.name, "emission": _emission_kind(m), "textures": imgs})

    # ② Transform のみで規約へ補正（目標寸法・接地・XY中心・前方 -Y）
    metric, tval = job["target"]
    cur = raw[2] if metric == "height" else max(raw)
    k = tval / max(1e-9, cur)
    roots = [o for o in imported if o.parent not in imported]
    # 🔴 回転は**ワールド Z**で掛ける。インポータが根に既存回転（X+90 等）を付けるため、
    #    rotation_euler.rotate_axis("Z") はローカル Z（=ワールド Y 相当）に効いてしまう（実測で発覚）。
    rot = Matrix.Rotation(math.radians(job["rot_z_deg"]), 4, "Z")
    for o in roots:
        o.matrix_world = rot @ o.matrix_world
        o.scale = tuple(s * k for s in o.scale)
    bpy.context.view_layer.update()
    lo1, hi1 = world_bounds(mesh_objs)
    cx, cy = (lo1.x + hi1.x) / 2.0, (lo1.y + hi1.y) / 2.0
    for o in roots:
        o.location.x -= cx
        o.location.y -= cy
        o.location.z -= lo1.z
    bpy.context.view_layer.update()
    lo2, hi2 = world_bounds(mesh_objs)
    size = [round(hi2[i] - lo2[i], 4) for i in range(3)]

    checks = {
        "target_conformed": abs((size[2] if metric == "height" else max(size)) - tval) < 0.02 * tval,
        "base_at_z0": abs(lo2.z) < 1e-4,
        "xy_centered": abs(lo2.x + hi2.x) < 1e-3 and abs(lo2.y + hi2.y) < 1e-3,
        "single_mesh_no_anim": len(mesh_objs) >= 1 and not any(o.animation_data for o in imported),
    }

    # 🔴 Transform を**頂点へ焼き込む**（他の全アセットと同じ「メッシュ実寸 = 最終寸法」規約に揃える。
    #    焼かないとノード変換として残り、独立検査（accessor 実寸）と UE 側の期待からズレる。
    #    これは docs/13 の許可範囲 = Transform 補正の確定であり、メッシュ編集ではない）
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    exported = None
    if job["confirmed"] and all(checks.values()):
        outdir = os.path.join(REPO, "assets", "ai_processed")
        os.makedirs(outdir, exist_ok=True)
        out = os.path.join(outdir, job["key"] + "_ai.glb")
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in imported:
            o.select_set(True)
            o["source"] = "ai_generated"
            o["ai_source_file"] = "assets/ai_models/" + job["input"]
            o["dims_status"] = "ai_conformed"
        bpy.context.view_layer.objects.active = imported[0]
        bpy.ops.export_scene.gltf(
            filepath=out, export_format="GLB", use_selection=True,
            export_apply=True, export_materials="EXPORT", export_extras=True,
            export_yup=True, export_cameras=False, export_lights=False,
            export_animations=False)
        exported = {"path": "assets/ai_processed/" + job["key"] + "_ai.glb",
                    "bytes": os.path.getsize(out)}
        for o in imported:
            o.select_set(False)

    # レビュー/プレビュー配置用に残す（未確定ジョブも残す。次ジョブの掃除で消えないように）
    keep = bpy.data.collections.get("PF_AI_" + job["key"]) or bpy.data.collections.new("PF_AI_" + job["key"])
    if keep.name not in [c.name for c in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(keep)
    for o in list(coll.objects):
        coll.objects.unlink(o)
        keep.objects.link(o)

    results.append({
        "key": job["key"], "input": job["input"], "note": job.get("note"),
        "raw_size_m": raw, "scale_factor": round(k, 5), "conformed_size_m": size,
        "tris_measured": tris, "uv_layers": sorted(uvs),
        "materials": mats, "checks": checks, "exported": exported,
    })

result = {"jobs": results}
