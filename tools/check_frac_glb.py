"""
PRISMFALL A-4 — FRAC_*.glb をファイルから直接検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_frac_glb.py

**検査には A-4 の設計意図そのものを入れる**（docs/05 A-5.5 / A-6 で確立した方式）:

  ① 破片が全て三角形か            … ref_fracture.jpg の視覚言語
  ② lo と hi の破片数に明確な差があるか … 遠景軽量 vs キル演出
  ③ 破片群が元形状の bbox を再現するか  … t=0 で元の形に組み上がる
  ④ 破片1個が軽量か                … Niagara メッシュパーティクル（数百個描画される）
  ⑤ 退化した薄片が無いか            … 紙のような破片は z-fighting と法線の破綻を起こす

⚠ 「破片が薄片か」を**絶対値で検査してはいけない**（一度そう書いて誤りだと分かった）。
   薄さは破砕の質ではなく**元形状の性質**:
       BLADE_L3_T2_F2 は板（薄さ 0.100）→ 破片も板になる（0.26–0.32）
       CRYS_M は塊    （薄さ 0.700）→ 破片も相応に塊になる（0.41–0.53）
   板を切れば板、塊を切れば塊であって、後者が「破砕として劣る」わけではない。
   よって薄さは**情報として出す**に留め、合否は「退化していないこと」だけを見る。
"""

import json
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "fracture")
MAX_TRIS_PER_PIECE = 60
LO_HI_MIN_RATIO = 2.5

# key: (元アセットの bbox[m], マテリアル)
SRC_BBOX = {
    "blade": [0.18, 0.04, 0.40],        # BLADE_L3_T2_F2 (glTF は Y-up: 幅/厚み/長さ)
    "crystal": [0.50478, 0.42003, 0.6],  # CRYS_M (glTF: X / 高さ / Z)
}
MAT = {"blade": "BLADE_CRYSTAL", "crystal": "CRYSTAL_NODE"}
KEYS = ["FRAC_blade_lo", "FRAC_blade_hi", "FRAC_crystal_lo", "FRAC_crystal_hi"]


def read_glb_json(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A, "first chunk is not JSON"
        return json.loads(fh.read(length).decode("utf-8")), version


rows, failures, counts = [], [], {}
for key in KEYS:
    src = "blade" if "blade" in key else "crystal"
    path = os.path.join(INDIR, key + ".glb")
    if not os.path.exists(path):
        failures.append((key, "file missing"))
        continue

    g, version = read_glb_json(path)
    mats = [m.get("name") for m in g.get("materials", [])]
    meshes = g.get("meshes", [])
    lo = [1e9] * 3
    hi = [-1e9] * 3
    per_piece, flats, all_tri = [], [], True
    for mesh in meshes:
        mt = 0
        plo, phi = [1e9] * 3, [-1e9] * 3
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4:      # 4 = TRIANGLES
                all_tri = False
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            for i in range(3):
                lo[i] = min(lo[i], acc["min"][i]); hi[i] = max(hi[i], acc["max"][i])
                plo[i] = min(plo[i], acc["min"][i]); phi[i] = max(phi[i], acc["max"][i])
            if "indices" in prim:
                mt += g["accessors"][prim["indices"]]["count"] // 3
        per_piece.append(mt)
        d = sorted(phi[i] - plo[i] for i in range(3))
        flats.append((d[0] / d[2]) if d[2] > 1e-9 else 1.0)

    union = [hi[i] - lo[i] for i in range(3)]
    tgt = SRC_BBOX[src]
    flats.sort()
    med_flat = flats[len(flats) // 2] if flats else 1.0
    counts[key] = len(meshes)

    checks = {
        "gltf2": version == 2,
        "material_matches_source": mats == [MAT[src]],
        "all_faces_triangular": all_tri,
        "bbox_reproduces_source": all(abs(a - b) <= max(2e-3, b * 0.02)
                                      for a, b in zip(union, tgt)),
        "piece_light_enough": max(per_piece) <= MAX_TRIS_PER_PIECE,
        # 退化した紙のような破片が無いこと（z-fighting / 法線破綻の防止）
        "no_degenerate_slivers": min(flats) >= 0.02,
        "no_animations": "animations" not in g,
    }
    bad = [k for k, v in checks.items() if not v]
    if bad:
        failures.append((key, bad))
    ds = sorted(tgt)
    src_flat = ds[0] / ds[2]
    rows.append((key, len(meshes), sum(per_piece), max(per_piece),
                 round(sum(per_piece) / max(1, len(meshes)), 1), round(med_flat, 3),
                 union, os.path.getsize(path), "OK" if not bad else ",".join(bad),
                 round(src_flat, 3)))

print("%-18s %7s %7s %8s %8s %7s %7s %-22s %8s  %s" % (
    "fracture", "破片数", "総tris", "max/個", "平均/個", "薄さ", "元の薄さ",
    "union bbox", "bytes", "result"))
for r in rows:
    print("%-18s %7d %7d %8d %8.1f %7.3f %7.3f (%5.3f,%5.3f,%5.3f) %8d  %s"
          % (r[0], r[1], r[2], r[3], r[4], r[5], r[9], r[6][0], r[6][1], r[6][2], r[7], r[8]))
print("\n  ※ 薄さ = 最小辺/最大辺。**合否には使わない**（元形状の性質であって破砕の質ではない）。")

print("\n=== lo / hi の差（遠景軽量 vs キル演出）===")
gap_ok = True
for src in ("blade", "crystal"):
    a, b = counts.get("FRAC_%s_lo" % src, 0), counts.get("FRAC_%s_hi" % src, 0)
    ratio = b / max(1, a)
    ok = ratio >= LO_HI_MIN_RATIO
    gap_ok = gap_ok and ok
    print("  %-8s lo=%2d  hi=%2d  ratio=%.2f  (要 >= %.1f)  %s"
          % (src, a, b, ratio, LO_HI_MIN_RATIO, "OK" if ok else "FAIL"))

print("\n破片1個の上限 : %d tris (Niagara メッシュパーティクル用)" % MAX_TRIS_PER_PIECE)
print("total bytes   : %d" % sum(r[7] for r in rows))
print("\nALL OK" if not failures and gap_ok else "\nFAILED: %s%s"
      % (failures, "" if gap_ok else " + lo/hi gap"))
sys.exit(1 if (failures or not gap_ok) else 0)
