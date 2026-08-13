"""
PRISMFALL v1.0 — assets/ai_processed/*.glb をファイルから直接検証（Blender 不要 / docs/13 §3）

  uv run --isolated --no-project --python 3.12 python tools/check_ai_glb.py

AI アセットに適用するのは**整合検査のみ**（造形意図の検査は適用しない / docs/13 §3）:
  合否: 命名（{既存ID}_ai）/ スケール・原点（底面 z=0・XY 中心）/ サイズ序列 = R-3（size_band）
  報告のみ（reject しない）: tris 実測 / 非多様体エッジ / 退化面 / マテリアル名の一覧

🔴 検査 NG は修正せず報告して止まる（規律は従来どおり）。
"""

import json
import math
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "ai_processed")
MANIFEST = os.path.join(REPO, "data", "asset_manifest.json")
MASTERS = ["METAL_BODY", "METAL_SUB", "GLOW_CORE", "GLOW_LINE",
           "BLADE_CRYSTAL", "CRYSTAL_NODE", "WARP_SURFACE"]


def read_glb(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A
        gjson = json.loads(fh.read(length).decode("utf-8"))
        blob = b""
        head = fh.read(8)
        if len(head) == 8:
            length, ctype = struct.unpack("<II", head)
            if ctype == 0x004E4942:
                blob = fh.read(length)
        return gjson, version, blob


def mesh_integrity(g, blob):
    """非多様体エッジ・退化面を BIN から検出（🔴 報告のみ。修正しない / docs/13 §3）。"""
    non_manifold = degenerate = tri_total = 0
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if "indices" not in prim:
                continue
            pa = g["accessors"][prim["attributes"]["POSITION"]]
            pv = g["bufferViews"][pa["bufferView"]]
            poff = pv.get("byteOffset", 0) + pa.get("byteOffset", 0)
            pstride = pv.get("byteStride", 12)
            ia = g["accessors"][prim["indices"]]
            iv = g["bufferViews"][ia["bufferView"]]
            ioff = iv.get("byteOffset", 0) + ia.get("byteOffset", 0)
            fmt = {5121: "B", 5123: "H", 5125: "I"}[ia["componentType"]]
            isize = struct.calcsize(fmt)
            idx = [struct.unpack_from("<" + fmt, blob, ioff + k * isize)[0]
                   for k in range(ia["count"])]
            edges = {}
            for t in range(0, len(idx), 3):
                a, b, c = idx[t], idx[t + 1], idx[t + 2]
                tri_total += 1
                pts = []
                for i in (a, b, c):
                    pts.append(struct.unpack_from("<fff", blob, poff + i * pstride))
                ux = [pts[1][k] - pts[0][k] for k in range(3)]
                vx = [pts[2][k] - pts[0][k] for k in range(3)]
                cr = (ux[1] * vx[2] - ux[2] * vx[1], ux[2] * vx[0] - ux[0] * vx[2],
                      ux[0] * vx[1] - ux[1] * vx[0])
                if math.sqrt(sum(c * c for c in cr)) < 1e-12:
                    degenerate += 1
                for e in ((a, b), (b, c), (c, a)):
                    k = (min(e), max(e))
                    edges[k] = edges.get(k, 0) + 1
            non_manifold += sum(1 for v in edges.values() if v != 2)
    return {"tris": tri_total, "non_manifold_edges": non_manifold, "degenerate_tris": degenerate}


mani = json.load(open(MANIFEST, encoding="utf-8"))
mon_lib = {e["key"]: e for e in mani["monsters"]["library"]}

files = sorted(f for f in os.listdir(INDIR) if f.endswith(".glb")) if os.path.isdir(INDIR) else []
if not files:
    print("assets/ai_processed/ に glb なし（検品済み AI アセットが未投入）")
    sys.exit(0)

failures = []
for fn in files:
    key_ai = fn[:-4]
    base = key_ai[:-3] if key_ai.endswith("_ai") else None
    g, version, blob = read_glb(os.path.join(INDIR, fn))
    mats = [m.get("name") for m in g.get("materials", [])]
    lo = hi = None
    for mesh in g.get("meshes", []):
        for prim in mesh.get("primitives", []):
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            lo = acc["min"] if lo is None else [min(a, b) for a, b in zip(lo, acc["min"])]
            hi = acc["max"] if hi is None else [max(a, b) for a, b in zip(hi, acc["max"])]
    size = [hi[i] - lo[i] for i in range(3)]
    tall = size[1]                                     # glTF Y-up
    integ = mesh_integrity(g, blob)

    checks = {
        "gltf2": version == 2,
        "named_ai_suffix": key_ai.endswith("_ai"),
        "maps_to_known_id": base in mon_lib or (base or "").split("_")[0] in
                            ("GM", "MON", "CRYS", "HAZ", "WARP", "STAGE", "SEN", "ITEM"),
        "base_at_origin": abs(lo[1]) < 1e-4,
        "xy_centered": abs((lo[0] + hi[0]) / 2.0) < 0.02 * max(size) and
                       abs((lo[2] + hi[2]) / 2.0) < 0.02 * max(size),
        "no_animations": "animations" not in g,
        "materials_named": all(bool(m) for m in mats),
    }
    # R-3: 対応するモンスターなら序列（size_band）を manifest の隣接実測値と照合
    #   🔴 v1.1: **同点（同ポイント）の2種は同一帯の例外**（Ric 裁定 2026-08-14 / 35P の
    #   SHIELD_CRAB と PRISM_SENTRY が並立）。異なるポイント間は従来どおり単調、
    #   同点どうしは **互いの差し渡しが ±10% 以内**（同じ帯にいること）を要求する。
    if base in mon_lib:
        me = mon_lib[base]
        pts_me = me["points"]
        ext = max(size)
        neigh = sorted(((e["points"], e.get("max_extent_m")) for e in mon_lib.values()
                        if e.get("max_extent_m") and e["key"] != base), key=lambda t: t[0])
        lo_b = max((x for p, x in neigh if p < pts_me), default=0.0)
        hi_b = min((x for p, x in neigh if p > pts_me), default=float("inf"))
        ties = [x for p, x in neigh if p == pts_me]
        checks["size_band_r3"] = lo_b - 1e-6 <= ext <= hi_b + 1e-6
        if ties:
            checks["same_point_same_band"] = all(abs(ext - t) <= 0.10 * t for t in ties)
        band = (round(lo_b, 3), None if hi_b == float("inf") else round(hi_b, 3),
                ["tie@%dP=%.3f" % (pts_me, t) for t in ties])
    else:
        band = None

    bad = [k for k, v in checks.items() if not v]
    if bad:
        failures.append((fn, bad))
    print("%-34s size=(%.3f, %.3f, %.3f)  %s" % (fn, size[0], tall, size[2],
          "OK" if not bad else "NG " + ",".join(bad)))
    print("   [報告のみ] tris=%d  non_manifold_edges=%d  degenerate_tris=%d" %
          (integ["tris"], integ["non_manifold_edges"], integ["degenerate_tris"]))
    print("   materials: %s%s" % (mats, "" if all(m in MASTERS for m in mats)
                                  else "   ⚠ マスター外の名あり（対応付けを検品で決める）"))
    if band:
        print("   R-3 band : %s <= %.3f <= %s   %s" % (band[0], max(size), band[1],
              " ".join(band[2]) if band[2] else ""))

print("\nALL OK" if not failures else "\nFAILED: %s" % failures)
sys.exit(1 if failures else 0)
