"""
PRISMFALL A-3 — CRYS_*.glb をファイルから直接検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_crystal_glb.py

Blender へ読み戻すとインポータの都合（マテリアル名の重複回避、空スロット等）が
混ざるので、**GLB の JSON チャンクを直接読む**。ファイルの中身はこちらが正。

glTF は Y-up。Blender(x, y, z) → glTF(x, z, −y) なので:
    高さ  Blender Z → glTF Y   （底面 y=0、頂点 y=height）
    設置面 Blender XY → glTF XZ
"""

import json
import math
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "crystals")
MAT = "CRYSTAL_NODE"
BUDGET_TRIS = 1500

# key: (設置面の最大差し渡し[m], 高さ[m])
SPEC = {
    "CRYS_S": (0.300, 0.210),
    "CRYS_M": (0.600, 0.420),
    "CRYS_L": (1.200, 0.829),
}
TOL = 2e-3


def read_glb_json(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A, "first chunk is not JSON"
        return json.loads(fh.read(length).decode("utf-8")), version


rows, failures = [], []
for key, (footprint, height) in SPEC.items():
    path = os.path.join(INDIR, key + ".glb")
    if not os.path.exists(path):
        failures.append((key, "file missing"))
        continue

    g, version = read_glb_json(path)
    mats = [m.get("name") for m in g.get("materials", [])]
    meshes = [m.get("name") for m in g.get("meshes", [])]
    nodes = [n.get("name") for n in g.get("nodes", [])]

    lo = hi = None
    tris = 0
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            lo = acc["min"] if lo is None else [min(a, b) for a, b in zip(lo, acc["min"])]
            hi = acc["max"] if hi is None else [max(a, b) for a, b in zip(hi, acc["max"])]
            if "indices" in prim:
                tris += g["accessors"][prim["indices"]]["count"] // 3
    size = [hi[i] - lo[i] for i in range(3)]
    fp = max(size[0], size[2])          # glTF は Y-up なので設置面は XZ

    checks = {
        "gltf2": version == 2,
        "single_mesh": len(meshes) == 1,
        "mesh_name_is_key": meshes == [key],
        "node_name_is_key": nodes == [key],
        # ★ Blender 側には GN プリミティブ由来の空スロットが残るが、
        #   glTF には実際に使われているマテリアルしか出ない = 1枠になるはず
        "one_material": mats == [MAT],
        "footprint": abs(fp - footprint) < TOL,
        "height": abs(size[1] - height) < TOL,
        "base_at_origin": abs(lo[1]) < 1e-5,
        "within_budget": tris <= BUDGET_TRIS,
        "no_animations": "animations" not in g,
    }
    bad = [k for k, v in checks.items() if not v]
    if bad:
        failures.append((key, bad))
    rows.append((key, fp, size[1], tris, mats, os.path.getsize(path),
                 "OK" if not bad else ",".join(bad)))

print("%-9s %10s %8s %7s  %-18s %8s  %s" % (
    "crystal", "設置面[m]", "高さ[m]", "tris", "materials", "bytes", "result"))
for r in rows:
    print("%-9s %10.4f %8.4f %7d  %-18s %8d  %s" % (r[0], r[1], r[2], r[3], ",".join(r[4]), r[5], r[6]))

print("\nbudget      : %d tris / asset" % BUDGET_TRIS)
print("total bytes : %d" % sum(r[5] for r in rows))
print("\nALL OK" if not failures else "\nFAILED: %s" % failures)
sys.exit(1 if failures else 0)
