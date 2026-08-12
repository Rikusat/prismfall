"""
PRISMFALL A-5 — WARP_gate_*.glb をファイルから直接検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_warp_glb.py

**通過クリアランスの検算が主目的。**
機体は回転するので、必要なのは「全幅」ではなく**スイープ円**の直径。
最大ケース（GM_COREDRILL + L4）が開口内径に収まることをファイルの実寸から確かめる。

glTF は Y-up。Blender(x, y, z) → glTF(x, z, −y) なので:
    枠の面   Blender XZ → glTF XY   （開口は XY 平面に見える）
    通過方向 Blender Y  → glTF −Z
"""

import json
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "warp")
MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_LINE", "WARP_SURFACE"]
BUDGET_TRIS = 8000

INNER_D = 2.70                       # 開口内径（docs/05 A-5.1 で導出）
WORST_SWEEP = 2 * (0.5238 + 0.55)    # GM_COREDRILL + L4 = 2.1476 m
KEYS = ["WARP_gate_bi", "WARP_gate_one", "WARP_gate_rand"]


def read_glb_json(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A, "first chunk is not JSON"
        return json.loads(fh.read(length).decode("utf-8")), version


rows, failures = [], []
for key in KEYS:
    path = os.path.join(INDIR, key + ".glb")
    if not os.path.exists(path):
        failures.append((key, "file missing"))
        continue

    g, version = read_glb_json(path)
    mats = [m.get("name") for m in g.get("materials", [])]
    meshes = [m.get("name") for m in g.get("meshes", [])]
    extras = (g["nodes"][0].get("extras") or {}) if g.get("nodes") else {}

    lo = hi = None
    tris = 0
    per_mat = {}
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            lo = acc["min"] if lo is None else [min(a, b) for a, b in zip(lo, acc["min"])]
            hi = acc["max"] if hi is None else [max(a, b) for a, b in zip(hi, acc["max"])]
            if "indices" in prim:
                t = g["accessors"][prim["indices"]]["count"] // 3
                tris += t
                per_mat[prim.get("material")] = per_mat.get(prim.get("material"), 0) + t
    size = [hi[i] - lo[i] for i in range(3)]

    checks = {
        "gltf2": version == 2,
        "single_mesh": len(meshes) == 1,
        "mesh_name_is_key": meshes == [key],
        "materials_4_in_order": mats == MATERIALS,
        "has_warp_surface": "WARP_SURFACE" in mats,
        # ★ 4スロットすべてに実際の面があること。
        #   スロット名だけ揃っていても面が付いていない事故があるので個別に数える
        #   （id() ベースの面判定バグで渦の面 802 tris が失われた実例あり）
        "every_material_has_faces": all(per_mat.get(i, 0) > 0 for i in range(len(MATERIALS))),
        "within_budget": tris <= BUDGET_TRIS,
        # 枠の外形は開口内径より大きいはず（枠の太さ + 装飾ぶん）
        "frame_wider_than_opening": min(size[0], size[1]) > INNER_D,
        "extras_records_opening": abs((extras.get("opening_inner_diameter_m") or 0) - INNER_D) < 1e-6,
        "extras_records_variant": bool(extras.get("variant")),
        "no_animations": "animations" not in g,
    }
    bad = [k for k, v in checks.items() if not v]
    if bad:
        failures.append((key, bad))
    rows.append((key, size, tris, os.path.getsize(path), extras.get("variant", ""),
                 "OK" if not bad else ",".join(bad),
                 [per_mat.get(i, 0) for i in range(len(MATERIALS))]))

print("開口内径          : %.2f m" % INNER_D)
print("最悪スイープ円     : %.4f m  (GM_COREDRILL + L4)" % WORST_SWEEP)
print("余裕              : %.1f %%   半径クリアランス %.3f m"
      % ((INNER_D / WORST_SWEEP - 1) * 100, (INNER_D - WORST_SWEEP) / 2))
print("clears worst case : %s\n" % (INNER_D > WORST_SWEEP))

print("%-16s %-22s %7s %8s  %-28s %s" % ("gate", "bbox(X,Y,Z) glTF", "tris", "bytes",
                                         "tris/material", "result"))
for k, s, t, b, v, res, pm in rows:
    print("%-16s (%5.2f,%5.2f,%5.2f)     %7d %8d  %-28s %s"
          % (k, s[0], s[1], s[2], t, b, str(pm), res))
print("\n  ※ tris/material の順は %s" % MATERIALS)
for k, s, t, b, v, res, pm in rows:
    print("   %-16s %s" % (k, v))

print("\ntotal bytes : %d" % sum(r[3] for r in rows))
print("budget      : %d tris / asset" % BUDGET_TRIS)
print("\nALL OK" if not failures and INNER_D > WORST_SWEEP else "\nFAILED: %s" % failures)
sys.exit(1 if failures or INNER_D <= WORST_SWEEP else 0)
