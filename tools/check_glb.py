"""
PRISMFALL A-1 — 書き出した .glb を**ファイルそのもの**から検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_glb.py

Blender へ読み戻す検証はインポータの都合（名前の重複回避で BLADE_CRYSTAL.001 に
なる等）が混ざる。ここでは GLB の JSON チャンクを直接読み、
ノード名・メッシュ名・マテリアル名・POSITION の min/max を実測する。

glTF は Y-up。Blender(x, y, z) → glTF(x, z, -y) なので:
    幅   Blender X → glTF X
    厚み Blender Z → glTF Y
    長さ Blender Y → glTF -Z   （根元 z=0、先端 z=-Length）
"""

import json
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "blades")

L = {"L1": 0.20, "L2": 0.30, "L3": 0.40, "L4": 0.55}   # v0.8.1 再較正
T = {"T1": 0.02, "T2": 0.04, "T3": 0.06}
FA = {"F1": 4, "F2": 6, "F3": 8}
W_ROOT_RATIO = 0.45
TOL = 2e-4


def read_glb_json(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        if magic != 0x46546C67:
            raise ValueError("not a GLB: %s" % path)
        length, ctype = struct.unpack("<II", fh.read(8))
        if ctype != 0x4E4F534A:
            raise ValueError("first chunk is not JSON: %s" % path)
        return json.loads(fh.read(length).decode("utf-8")), version


def check(key, lk, tk, fk):
    path = os.path.join(INDIR, key + ".glb")
    if not os.path.exists(path):
        return {"key": key, "ok": False, "why": "missing file"}

    g, version = read_glb_json(path)
    mats = [m.get("name") for m in g.get("materials", [])]
    meshes = [m.get("name") for m in g.get("meshes", [])]
    nodes = [n.get("name") for n in g.get("nodes", [])]

    pos_min = pos_max = None
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            pos_min, pos_max = acc["min"], acc["max"]

    width = pos_max[0] - pos_min[0]
    thick = pos_max[1] - pos_min[1]
    length = pos_max[2] - pos_min[2]

    checks = {
        "gltf_version_2": version == 2,
        "single_mesh": len(meshes) == 1,
        "mesh_name_is_key": meshes == [key],
        "node_name_is_key": nodes == [key],
        "one_material": len(mats) == 1,
        "material_is_BLADE_CRYSTAL": mats == ["BLADE_CRYSTAL"],
        "width": abs(width - W_ROOT_RATIO * L[lk]) < TOL,
        "thickness": abs(thick - T[tk]) < TOL,
        "length": abs(length - L[lk]) < TOL,
        # 根元が原点: glTF では +Z 側の端が 0（Blender の y=0）
        "origin_at_root": abs(pos_max[2]) < 1e-5,
        "no_animations": "animations" not in g,
        "no_cameras": "cameras" not in g,
    }
    return {"key": key, "ok": all(checks.values()), "checks": checks,
            "bbox_gltf_xyz": [round(width, 5), round(thick, 5), round(length, 5)],
            "materials": mats, "meshes": meshes, "nodes": nodes,
            "bytes": os.path.getsize(path)}


rows = [check("BLADE_%s_%s_%s" % (lk, tk, fk), lk, tk, fk)
        for lk in ("L1", "L2", "L3", "L4")
        for tk in ("T1", "T2", "T3")
        for fk in ("F1", "F2", "F3")]

bad = [r for r in rows if not r["ok"]]
print("checked           : %d" % len(rows))
print("all ok            : %s" % (not bad))
print("total bytes       : %d" % sum(r.get("bytes", 0) for r in rows))
if bad:
    print("\nFAILURES (%d):" % len(bad))
    for r in bad[:10]:
        failed = [k for k, v in r.get("checks", {}).items() if not v]
        print("  %-18s %s  %s" % (r["key"], failed, r.get("why", "")))
else:
    for k in ("BLADE_L1_T1_F1", "BLADE_L3_T2_F2", "BLADE_L4_T3_F3"):
        r = next(x for x in rows if x["key"] == k)
        print("  %-18s bbox(w,t,l)=%s  mat=%s  %d bytes"
              % (k, r["bbox_gltf_xyz"], r["materials"], r["bytes"]))

sys.exit(1 if bad else 0)
