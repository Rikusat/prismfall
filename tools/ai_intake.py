"""
PRISMFALL v1.1 — AI 生成 GLB の検品フロー ①〜⑤（Blender 内で実行 / docs/13 §4）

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
JOBS = [
    dict(
        input="ChatGPT_Image_2026814_00_59_41_Crystal_encrusted_robotic_creature_with_purple_acc_Prism_31_c6f872ae.glb",
        key="MON_CRUSHER_TITAN",
        target=("height", 3.60),      # 500P ボス帯 = 旧 BEHEMOTH 帯 3.6 m を継承（Ric 裁定 v1.1）
        # 🔴 Tripo 生成は前方が +X（レンダで目視確定）。-90° で規約の前方 -Y に合わせる
        rot_z_deg=-90.0,
        confirmed=True,
    ),
    dict(
        input="ChatGPT_Image_2026813_02_16_24_Glowing_purple_crystalline_object_with_sharp_edges_Prism_31_ab85545f.glb",
        key="MON_PRISM_SENTRY",
        target=("max_extent", 2.14),  # 35P 帯 = SHIELD_CRAB と同一帯 2.14 m（最大差し渡し）
        rot_z_deg=-90.0,              # 🔴 Tripo 前方 +X → 規約 -Y（レンダで目視確定）
        confirmed=True,               # 対応 ID は Ric 命名済み。Shaded の質感判定は別途（docs/13）
        note="Shaded 生成（意図せず）。UE 採否は Ric 判定待ち — 検品と登録は実施する",
    ),
]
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

    exported = None
    if job["confirmed"] and all(checks.values()):
        # 🔴 Transform を**頂点へ焼き込む**（他の全アセットと同じ「メッシュ実寸 = 最終寸法」規約に揃える。
        #    焼かないとノード変換として残り、独立検査（accessor 実寸）と UE 側の期待からズレる。
        #    これは docs/13 の許可範囲 = Transform 補正の確定であり、メッシュ編集ではない）
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in mesh_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = mesh_objs[0]
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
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
        # レビュー用に残す: 検品後の姿を別コレクション名で保持（次ジョブで消えないように）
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
