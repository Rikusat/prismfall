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

# MON_ENERGY_ORB は CRYS_S 流用のため専用 glb を持たない（DT_Monsters.geometry_id = CRYS_S）
# `extent` = 最大差し渡しの基準値（R-3 の正典値）。**±10% を超えて逸脱したら落とす**。
#   🔴 v0.9.9 で追加した検査。WASP が設計 span 1.10 に対し実測 1.59（+45%）で出荷されており、
#   高さしか見ていなかった検査を素通りして 25P の序列窓を潰していた（黙って膨らむ事故の再発防止）。
# `evasive` = 逃げる敵（Neutral・Evasive）。結晶の後方偏在をシルエット検査する（HARVESTER のみ）。
SPEC = {
    "MON_CRYSTAL_SPIDER":    dict(height=0.55, budget=2000,  kind="小型", points=10,  extent=0.877),
    "MON_CORE_MINION":       dict(height=0.90, budget=2000,  kind="小型", points=15,  extent=0.90),
    "MON_BLINK_WASP":        dict(height=0.70, budget=2000,  kind="小型", points=20,  extent=1.10),
    "MON_CRYSTAL_HARVESTER": dict(height=1.20, budget=1500,  kind="小型", points=25,  extent=1.20,
                                  evasive=True),
    "MON_SHARD_GOLEM":       dict(height=1.60, budget=5000,  kind="中型", points=30,  extent=1.60),
    "MON_SHIELD_CRAB":       dict(height=1.15, budget=5000,  kind="中型", points=35,  extent=2.14),
    # 🔴 v1.1（Ric 裁定 2026-08-14）: この glb（3.6m 素体）は **MON_CRUSHER_TITAN(500P) の fallback**。
    #    ロースター上の MON_CRYSTAL_BEHEMOTH は 100P へ格変更され、素体未作成（fallback なし）。
    #    本検査はファイル（P1 素体）に対するもので、TITAN の代役として points=500 のまま検査する。
    "MON_CRYSTAL_BEHEMOTH":  dict(height=3.60, budget=15000, kind="ボス", points=500, extent=3.60),
    "MON_APEX_OVERLORD":     dict(height=5.20, budget=15000, kind="ボス", points=2000, extent=5.20),
}
EXTENT_TOL = 0.10               # 基準値からの許容逸脱（±10%）
ORB = ("MON_ENERGY_ORB", 5, 0.30)   # CRYS_S 流用（設置面 0.30 m）
# 参考: 機体 0.35 m / SEN_EXECRATOR 2.30 m / SEN_CRUSHER_WARDEN 2.80 m
MACHINE_H, EXECRATOR_H, WARDEN_H = 0.35, 2.30, 2.80


def read_glb(path):
    """JSON チャンクに加えて BIN チャンクも返す（結晶重心の独立再計算に使う）。"""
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


def crystal_centroid_rear(g, blob, mat_index):
    """CRYSTAL_NODE の頂点平均（重心）を BIN から独立に読み、**後方偏在量 [m]** を返す。

    Blender(x,y,z) -> glTF(x,z,-y) なので **Blender の後方 +Y は glTF の -Z**。
    後方偏在量 = -(glTF Z の平均)。正なら結晶が後方に偏っている。
    """
    sx = sz = n = 0.0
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
                x, _y, z = struct.unpack_from("<fff", blob, off + i * stride)
                sx += x
                sz += z
                n += 1
    return (-sz / n) if n else None


rows, failures = [], []
extents = [ORB]
for key, sp in SPEC.items():
    height, budget, kind, points = sp["height"], sp["budget"], sp["kind"], sp["points"]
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
        # ★ 差し渡しが基準値から黙って膨らんでいないか（v0.9.9 / WASP +45% 事故の再発防止）
        "extent_matches_record": abs(max(size) - sp["extent"]) <= EXTENT_TOL * sp["extent"],
        "extras_marks_provisional": extras.get("dims_status") == "provisional",
        "no_animations": "animations" not in g,
    }
    # ★ Evasive（逃げる敵）の造形意図: 結晶の重心が後方に偏っていること（R-3 / v0.9.9）。
    #   Blender の後方 +Y = glTF の -Z。頂点平均を BIN から独立に再計算する。
    rear = None
    if sp.get("evasive"):
        rear = crystal_centroid_rear(g, blob, MATERIALS.index("CRYSTAL_NODE"))
        checks["crystal_rear_bias"] = rear is not None and rear > 0.05
    bad = [k for k, v in checks.items() if not v]
    if bad:
        failures.append((key, bad))
    extents.append((key, points, max(size)))
    res = ("OK" if not bad else ",".join(bad))
    if rear is not None:
        res += "  rear_bias=%.3fm" % rear
    rows.append((key, kind, tall, size, tris, [per.get(i, 0) for i in range(5)],
                 os.path.getsize(path), res))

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
