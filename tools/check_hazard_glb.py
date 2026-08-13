"""
PRISMFALL A-8 — HAZ_*.glb をファイルから直接検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_hazard_glb.py

ビルダーの戻り値を信じない。**出荷 glb の BIN チャンクから頂点を読み、独立に再計算**する。

■ 設計意図の検査（Ric 指示 2026-08-13 / v0.9.9 = 「読めて避けられる」）
  SPIKE:
    visual_equals_hitbox … 当たり判定想定半径（extras）と結晶群の外接半径が一致（±5%）
    hitbox_not_wider    … 判定が見た目より広いのは**禁止**
    ring_marks_hitbox   … GLOW_LINE の縁取りリングが判定半径の位置にある
  LASER_GRID:
    boundary_ring_exists / boundary_is_low / boundary_traces_grid
                        … 基部レール（GLOW_LINE）が低く・グリッドの縁そのものを描く
    emitters_4corners   … GLOW_CORE レンズが4隅に対で存在し、中心対称
  共通:
    above_hover         … hover_height 0.15 を超える（超えないと機体が素通り / docs/09 §5.1b）
"""

import json
import math
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "hazards")
HOVER = 0.15

# 期待値（設計判断 / provisional）。マテリアル列は key ごとに違う（SPIKE は GLOW_CORE を持たない）
SPEC = {
    "HAZ_CRYSTAL_SPIKE": dict(
        materials=["METAL_SUB", "GLOW_LINE", "CRYSTAL_NODE"],
        budget=800, hazard_radius=0.80, height=0.88),
    "HAZ_LASER_GRID": dict(
        materials=["METAL_BODY", "METAL_SUB", "GLOW_CORE", "GLOW_LINE", "CRYSTAL_NODE"],
        budget=800, grid_size=3.00, height=1.64),
}


def read_glb(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A, "first chunk is not JSON"
        gjson = json.loads(fh.read(length).decode("utf-8"))
        blob = b""
        head = fh.read(8)
        if len(head) == 8:
            length, ctype = struct.unpack("<II", head)
            if ctype == 0x004E4942:
                blob = fh.read(length)
        return gjson, version, blob


def verts_of_material(g, blob, mat_index):
    """指定マテリアルのプリミティブの頂点列 (x, y_up, z) を BIN から独立に読む。"""
    out = []
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if prim.get("material") != mat_index:
                continue
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            assert acc["componentType"] == 5126 and acc["type"] == "VEC3"
            bv = g["bufferViews"][acc["bufferView"]]
            off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            stride = bv.get("byteStride", 12)
            for i in range(acc["count"]):
                out.append(struct.unpack_from("<fff", blob, off + i * stride))
    return out


rows, failures = [], []
for key, sp in SPEC.items():
    path = os.path.join(INDIR, key + ".glb")
    if not os.path.exists(path):
        failures.append((key, "file missing"))
        continue

    g, version, blob = read_glb(path)
    mats = [m.get("name") for m in g.get("materials", [])]
    meshes = [m.get("name") for m in g.get("meshes", [])]
    extras = (g["nodes"][0].get("extras") or {}) if g.get("nodes") else {}

    lo = hi = None
    per = {}
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            lo = acc["min"] if lo is None else [min(a, b) for a, b in zip(lo, acc["min"])]
            hi = acc["max"] if hi is None else [max(a, b) for a, b in zip(hi, acc["max"])]
            if "indices" in prim:
                t = g["accessors"][prim["indices"]]["count"] // 3
                per[prim.get("material")] = per.get(prim.get("material"), 0) + t
    size = [hi[i] - lo[i] for i in range(3)]
    tris = sum(per.values())
    tall = size[1]                       # glTF Y-up

    def m_idx(name):
        return mats.index(name) if name in mats else -1

    checks = {
        "gltf2": version == 2,
        "mesh_name_is_key": meshes == [key],
        "materials_in_order": mats == sp["materials"],
        "every_material_has_faces": all(per.get(i, 0) > 0 for i in range(len(sp["materials"]))),
        "height": abs(tall - sp["height"]) < 0.05 * sp["height"],
        "base_at_origin": abs(lo[1]) < 1e-5,
        "within_budget": tris <= sp["budget"],
        "above_hover": tall > HOVER,
        "extras_marks_provisional": extras.get("dims_status") == "provisional",
        "no_animations": "animations" not in g,
    }

    detail = {}
    if key == "HAZ_CRYSTAL_SPIKE":
        R = extras.get("hazard_radius_m")
        cvs = verts_of_material(g, blob, m_idx("CRYSTAL_NODE"))
        lvs = verts_of_material(g, blob, m_idx("GLOW_LINE"))
        r_vis = max(math.hypot(x, -z) for x, _y, z in cvs)     # 水平半径（Blender xy = glTF x,-z）
        r_ring = max(math.hypot(x, -z) for x, _y, z in lvs)
        z_crys = max(y for _x, y, _z in cvs)
        checks["extras_has_hazard_radius"] = isinstance(R, (int, float))
        if checks["extras_has_hazard_radius"]:
            checks["hitbox_not_wider_than_visual"] = R <= r_vis + 1e-4
            checks["visual_equals_hitbox_5pct"] = abs(r_vis - R) <= 0.05 * R
            checks["ring_marks_hitbox"] = abs(r_ring - R) <= 0.05 * R + 0.10
        checks["spikes_above_hover"] = z_crys > HOVER
        detail = {"hazard_radius": R, "r_visual": round(r_vis, 4), "r_ring": round(r_ring, 4)}
    else:
        G = extras.get("grid_size_m")
        lvs = verts_of_material(g, blob, m_idx("GLOW_LINE"))
        evs = verts_of_material(g, blob, m_idx("GLOW_CORE"))
        bx = max(x for x, _y, _z in lvs) - min(x for x, _y, _z in lvs)
        bz = max(z for _x, _y, z in lvs) - min(z for _x, _y, z in lvs)
        rail_h = max(y for _x, y, _z in lvs)
        ex_c = sum(x for x, _y, _z in evs) / len(evs)
        ez_c = sum(z for _x, _y, z in evs) / len(evs)
        # レンズが4隅にあるか: 4象限すべてに GLOW_CORE 頂点が存在する
        quads = {(x > 0, -z > 0) for x, _y, z in evs}
        checks["extras_has_grid_size"] = isinstance(G, (int, float))
        if checks["extras_has_grid_size"]:
            checks["boundary_ring_exists"] = len(lvs) > 0
            checks["boundary_is_low"] = rail_h <= 0.10
            checks["boundary_traces_grid"] = abs(bx - G) <= 0.05 * G and abs(bz - G) <= 0.05 * G
        checks["emitters_4corners"] = len(quads) == 4
        checks["emitters_centered_sym"] = abs(ex_c) < 0.05 and abs(ez_c) < 0.05
        detail = {"grid_size": G, "glow_bbox": [round(bx, 3), round(bz, 3)],
                  "rail_height": round(rail_h, 3)}

    bad = [k for k, v in checks.items() if not v]
    if bad:
        failures.append((key, bad))
    rows.append((key, tall, size, tris,
                 {sp["materials"][i]: per.get(i, 0) for i in range(len(sp["materials"]))},
                 detail, os.path.getsize(path), "OK" if not bad else ",".join(bad)))

print("hover_height 基準: %.2f m（これ以下は機体が素通りする = 遮蔽にも脅威にもならない）\n" % HOVER)
for key, tall, size, tris, per, detail, b, res in rows:
    print("%-18s h=%.3f bbox=(%.2f,%.2f,%.2f) tris=%d  %s" % (key, tall, size[0], size[1], size[2], tris, res))
    print("   tris/material: %s" % per)
    print("   detail       : %s  bytes=%d" % (detail, b))

print("\nALL OK" if not failures else "\nFAILED: %s" % failures)
sys.exit(1 if failures else 0)
