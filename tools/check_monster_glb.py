"""
PRISMFALL A-6 — MON_*.glb をファイルから直接検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_monster_glb.py

見るのは寸法だけではない。**マテリアルごとの tris を数えて分布を検査する**
（名前が揃っていても面が正しく振られているとは限らない / docs/05 A-5.5）。

特にこの3つは A-6 の設計意図そのもの:
  ・GLOW_CORE  … 弱点コアが独立パーツとして存在するか（R-3）
  ・CRYSTAL_NODE … 体表から結晶が生えているか（世界観の共通言語）
  ・両者が全体を占拠していないか（誤配の検知）
"""

import json
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "monsters")
MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_CORE", "GLOW_LINE", "CRYSTAL_NODE"]
M_CORE, M_CRYS = 2, 4

# key: (目標全高[m], tris 予算, 種別, ポイント値)
# MON_ENERGY_ORB は CRYS_S 流用のため専用 glb を持たない（DT_Monsters.geometry_id = CRYS_S）
SPEC = {
    "MON_CRYSTAL_SPIDER":   (0.55, 2000, "小型", 10),
    "MON_CORE_MINION":      (0.90, 2000, "小型", 15),
    "MON_BLINK_WASP":       (0.70, 2000, "小型", 20),
    "MON_SHARD_GOLEM":      (1.60, 5000, "中型", 30),
    "MON_SHIELD_CRAB":      (1.15, 5000, "中型", 35),
    "MON_CRYSTAL_BEHEMOTH": (3.60, 15000, "ボス", 500),
    "MON_APEX_OVERLORD":    (5.20, 15000, "ボス", 2000),
}
ORB = ("MON_ENERGY_ORB", 5, 0.30)   # CRYS_S 流用（設置面 0.30 m）
# 参考: 機体 0.35 m / SEN_EXECRATOR 2.30 m / SEN_CRUSHER_WARDEN 2.80 m
MACHINE_H, EXECRATOR_H, WARDEN_H = 0.35, 2.30, 2.80


def read_glb_json(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A, "first chunk is not JSON"
        return json.loads(fh.read(length).decode("utf-8")), version


rows, failures = [], []
extents = [ORB]
for key, (height, budget, kind, points) in SPEC.items():
    path = os.path.join(INDIR, key + ".glb")
    if not os.path.exists(path):
        failures.append((key, "file missing"))
        continue

    g, version = read_glb_json(path)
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
    tall = size[1]                      # glTF は Y-up なので Y が全高

    checks = {
        "gltf2": version == 2,
        "mesh_name_is_key": meshes == [key],
        "materials_5_in_order": mats == MATERIALS,
        "every_material_has_faces": all(per.get(i, 0) > 0 for i in range(len(MATERIALS))),
        "height": abs(tall - height) < 2e-3,
        "base_at_origin": abs(lo[1]) < 1e-5,
        "within_budget": tris <= budget,
        # ★ 設計意図の検査
        "has_weak_core": per.get(M_CORE, 0) > 0,
        "core_not_dominant": per.get(M_CORE, 0) <= 0.25 * max(1, tris),
        "has_crystal_growth": per.get(M_CRYS, 0) > 0.08 * max(1, tris),
        # ★ スケール帯: 標準は機体より大きく SENTINEL より小さい。ボスは超えてよい
        "size_band": (MACHINE_H < tall < EXECRATOR_H) if kind != "ボス" else (tall > WARDEN_H),
        "extras_marks_provisional": extras.get("dims_status") == "provisional",
        "no_animations": "animations" not in g,
    }
    bad = [k for k, v in checks.items() if not v]
    if bad:
        failures.append((key, bad))
    extents.append((key, points, max(size)))
    rows.append((key, kind, tall, size, tris, [per.get(i, 0) for i in range(5)],
                 os.path.getsize(path), "OK" if not bad else ",".join(bad)))

print("スケール基準: 機体 %.2f m / SEN_EXECRATOR %.2f m / SEN_CRUSHER_WARDEN %.2f m\n"
      % (MACHINE_H, EXECRATOR_H, WARDEN_H))
print("%-22s %-5s %7s %-22s %6s %-26s %8s  %s"
      % ("monster", "種別", "全高", "bbox(X,Y,Z)", "tris", "tris/material", "bytes", "result"))
for k, kind, tall, s, t, per, b, res in rows:
    print("%-22s %-5s %7.3f (%5.2f,%5.2f,%5.2f) %6d %-26s %8d  %s"
          % (k, kind, tall, s[0], s[1], s[2], t, str(per), b, res))
print("\n  ※ tris/material の順は %s" % MATERIALS)

# --- ★ R-3 の全体検査: サイズ序列とポイント序列が一致するか
#   比較は **高さではなく最大差し渡し**。飛行型は翼で、甲殻型は横に広いので、
#   高さだけで測ると WASP(20P)<MINION(15P)、CRAB(35P)<GOLEM(30P) と逆転して見える。
#   画面上の「存在感」は最大差し渡しで決まるため、そちらが正しい指標。
extents.sort(key=lambda t: t[1])
mono = all(extents[i][2] <= extents[i + 1][2] + 1e-6 for i in range(len(extents) - 1))
print("\n=== R-3 サイズ序列 = ポイント序列（指標: 最大差し渡し） ===")
print("%-24s %6s %14s" % ("monster", "P", "最大差し渡し"))
for k, p, e in extents:
    print("%-24s %6d %12.3f m%s" % (k, p, e, "   ← CRYS_S 流用" if k == ORB[0] else ""))
print("monotonic: %s" % mono)

print("\ntotal bytes : %d" % sum(r[6] for r in rows))
print("\nALL OK" if not failures and mono else "\nFAILED: %s%s"
      % (failures, "" if mono else " + size order not monotonic"))
sys.exit(1 if (failures or not mono) else 0)
