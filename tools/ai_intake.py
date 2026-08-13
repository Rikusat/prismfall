"""
PRISMFALL v1.0 — AI 生成 GLB の検品フロー ①〜⑤（Blender 内で実行 / docs/13 §4）

  1. 下の CONFIG を編集（input / target_key / Ric 確認状況）
  2. uv run --no-project python tools/bmcp.py tools/ai_intake.py
  3. 結果 dict を報告。confirmed=True のときだけ assets/ai_processed/ へ再エクスポート

🔴 規律（docs/13 §4）:
  - 原本（assets/ai_models/）は無加工。インポートして測るだけ。
  - 補正は **Transform のみ**（回転・スケール・平行移動）。メッシュ編集・リメッシュ・自動修正は禁止。
  - 検査 NG は修正せず報告して止まる。
  - ポリ数は**予算超過でも reject しない**（実測記録のみ / Nanite 前提）。
  - 対応 ID（target_key）は**見た目と docs/00 §5d の照合を Ric に確認してから確定**。
    確認前は confirmed=False のまま実測レポートだけを出す。

⚠ 本ツールは最初の実 GLB でシェイクダウンする v1。多メッシュ・スキン・アニメ付き等は
  実物を見てから対応を広げる（想定外構造は落とさず報告する）。
"""

import math
import os

import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"

# ============================ CONFIG（検品ごとに編集） ============================ #
CONFIG = {
    "input": "assets/ai_models/point_monster.glb",   # 原本（置かれたファイル名に合わせる）
    "target_key": "MON_CRYSTAL_HARVESTER",           # 対応させる既存 ID（Ric 確認前は仮）
    "target_height_m": 1.20,                          # 規約上の目標全高（manifest の height_m）
    "confirmed": False,                               # 🔴 Ric が対応 ID を確認したら True
    "rot_z_deg": 0.0,                                 # 前方を -Y に合わせる Z 回転（目視で決める）
    "material_map": {},                               # 例 {"Material.001": "CRYSTAL_NODE"}（スロット改名のみ）
}
# ============================================================================== #

MASTERS = ["METAL_BODY", "METAL_SUB", "GLOW_CORE", "GLOW_LINE",
           "BLADE_CRYSTAL", "CRYSTAL_NODE", "WARP_SURFACE"]
COLL = "PF_AI_INTAKE"


def _collection():
    c = bpy.data.collections.get(COLL)
    if c:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    else:
        c = bpy.data.collections.new(COLL)
        bpy.context.scene.collection.children.link(c)
    return c


def _emission_kind(mat):
    """Emission がテクスチャベイクか Material パラメータかを判定（Lumen 干渉の判断材料）。"""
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


# --- ① インポート ------------------------------------------------------------- #
src = os.path.join(REPO, CONFIG["input"])
assert os.path.exists(src), "input not found: " + src
coll = _collection()
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=src)
imported = [o for o in bpy.data.objects if o not in before]
for o in imported:
    for uc in o.users_collection:
        uc.objects.unlink(o)
    coll.objects.link(o)
mesh_objs = [o for o in imported if o.type == "MESH"]
assert mesh_objs, "no mesh objects in glb"

# --- ③ 実測（補正前） ---------------------------------------------------------- #
def world_bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi

lo0, hi0 = world_bounds(mesh_objs)
raw_size = [round(hi0[i] - lo0[i], 4) for i in range(3)]
tris = 0
uv_layers = set()
mats = []
for o in mesh_objs:
    me = o.data
    tris += sum(max(0, len(p.vertices) - 2) for p in me.polygons)
    for uv in me.uv_layers:
        uv_layers.add(uv.name)
    for m in me.materials:
        if m and m.name not in [x["name"] for x in mats]:
            imgs = sorted({n.image.name for n in m.node_tree.nodes
                           if m.use_nodes and n.type == "TEX_IMAGE" and n.image}) if m.use_nodes else []
            mats.append({"name": m.name, "emission": _emission_kind(m), "textures": imgs})

# --- ② Transform のみで規約へ補正 ---------------------------------------------- #
#   親 Empty を作らず、各オブジェクトの Transform を直接いじる（原点=接地中心 / 目標全高 / 前方-Y）
root = imported[0] if len(imported) == 1 else None
scale_k = CONFIG["target_height_m"] / max(1e-9, raw_size[2])
for o in imported:
    if o.parent in imported:
        continue                       # 子はルートの変換に追随
    o.rotation_euler.rotate_axis("Z", math.radians(CONFIG["rot_z_deg"]))
    o.scale = tuple(s * scale_k for s in o.scale)
bpy.context.view_layer.update()
lo1, hi1 = world_bounds(mesh_objs)
center = ((lo1.x + hi1.x) / 2.0, (lo1.y + hi1.y) / 2.0)
for o in imported:
    if o.parent in imported:
        continue
    o.location.x -= center[0]
    o.location.y -= center[1]
    o.location.z -= lo1.z
bpy.context.view_layer.update()
lo2, hi2 = world_bounds(mesh_objs)
size = [round(hi2[i] - lo2[i], 4) for i in range(3)]

# スロット改名（CONFIG 指定分のみ。メッシュには触らない）
renamed = {}
for old, new in CONFIG["material_map"].items():
    m = bpy.data.materials.get(old)
    if m and new in MASTERS:
        m.name = new
        renamed[old] = new
slot_names = sorted({m.name for o in mesh_objs for m in o.data.materials if m})
slots_ok = all(n in MASTERS for n in slot_names)

# --- ④ dims / size_band ------------------------------------------------------- #
MACHINE_H, EXECRATOR_H = 0.35, 2.30
checks = {
    "height_matches_target": abs(size[2] - CONFIG["target_height_m"]) < 0.02 * CONFIG["target_height_m"],
    "base_at_z0": abs(lo2.z) < 1e-4,
    "xy_centered": abs((lo2.x + hi2.x) / 2.0) < 1e-4 and abs((lo2.y + hi2.y) / 2.0) < 1e-4,
    "size_band": MACHINE_H < size[2] < EXECRATOR_H,      # 標準モンスター帯（対象が別種別なら読み替え）
    "material_slots_in_masters": slots_ok,
}

# --- ⑤ 再エクスポート（Ric 確認済みのときだけ） --------------------------------- #
exported = None
if CONFIG["confirmed"] and all(checks.values()):
    outdir = os.path.join(REPO, "assets", "ai_processed")
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, CONFIG["target_key"] + "_ai.glb")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in imported:
        o.select_set(True)
        o["source"] = "ai_generated"
        o["ai_source_file"] = CONFIG["input"]
        o["dims_status"] = "ai_conformed"
    bpy.context.view_layer.objects.active = imported[0]
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", use_selection=True,
        export_apply=True, export_materials="EXPORT", export_extras=True,
        export_yup=True, export_cameras=False, export_lights=False,
        export_animations=False)
    exported = {"path": out, "bytes": os.path.getsize(out)}
    for o in imported:
        o.select_set(False)

result = {
    "input": CONFIG["input"],
    "proposed_key": CONFIG["target_key"] + "_ai",
    "confirmed": CONFIG["confirmed"],
    "objects": len(imported), "mesh_objects": len(mesh_objs),
    "raw_size_m": raw_size,                     # 補正前（AI 生成の素のスケール）
    "scale_factor_applied": round(scale_k, 5),
    "conformed_size_m": size,
    "tris_measured": tris,                      # 🔴 予算超過でも reject しない（記録のみ）
    "uv_layers": sorted(uv_layers),
    "materials": mats,                          # emission: baked_texture / material_param / none
    "slot_names": slot_names, "slots_renamed": renamed,
    "checks": checks,
    "exported": exported,
    "note": "checks NG or confirmed=False の場合は ai_processed へ出していない（報告のみ）",
}
