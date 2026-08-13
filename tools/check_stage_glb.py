"""
PRISMFALL A-7 ステップ1 — MOD_*.glb をファイルから直接検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_stage_glb.py

**出荷物そのものを読む。** ビルダーの戻り値を信じない（ビルダーと検査を独立させる）。

glTF は Y-up。Blender(x, y, z) → glTF(x, z, −y) なので:
    幅   Blender X → glTF X
    高さ Blender Z → **glTF Y**      ← 接地・段差の判定はこの軸で見る
    奥行 Blender Y → glTF −Z

■ 🔴 検査に「設計意図そのもの」を入れる（CLAUDE.md §6 / docs/05 A-7.2）
  寸法と名前だけでなく、*その仕様が守られているか*を機械的に見る。

■ ⚠ ただし A-4.3 の教訓: **一律でない指標を全モジュールの合否に使わない。**
  原点の規約はモジュールで意味が違う:
      MOD_floor_tile → **上面** が z=0（歩行面が世界の基準）
      他の4種        → **底面** が z=0（床の上に立つ）
  通過可否は瓦礫、遮蔽性は遮蔽ブロックにだけ課す。全部に同じ物差しを当てると
  正しい成果物を落とす（FRAC_crystal_lo で実際に起きた）。

■ 🔴 未決パラメータに依存させない（docs/05 §7）
  `hover_height` は未決（docs/02 §9・候補 0.10–0.30 m）。
  「hover_height を超える段差は完全な壁」（docs/02 §1c.2）なので、
  瓦礫は候補**下限未満**、遮蔽は候補**上限超**であることを見る。
  こうすると未決値がどう決まっても判定が変わらない。
"""

import json
import math
import os
import struct

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "stages")
MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_LINE"]

# --- 他アセットからの確定値（引用。ここで決めない） -------------------------- #
MACHINE_HEIGHT = 0.35        # 機体 高さ（⑤モデルシート実測）
SWEEP_SPINNER = 1.5588       # GM_SPINNER スイープ円 直径（通れる最小幅の基準）
CRYS_L = 1.20                # CRYS_L 設置面（landmark の高さ）
GUARDIAN_H = 12.0            # SEN_CRUSHER_WARDEN 全高（v0.9.1）
DOME_APERTURE_RANGE = (0.25, 0.35)   # 中央開口の直径比（Q-8）
HOVER_LO, HOVER_HI = 0.10, 0.30   # **未決**の候補レンジ（docs/02 §9）

BUDGET = {
    "MOD_floor_tile": 200,
    "MOD_floor_tile_4m": 8000,
    "MOD_pillar": 1000,
    "MOD_pipe": 500,
    "MOD_rubble": 300,
    "MOD_cover_block": 800,
    "MOD_dome_shell": 8000,
}
TILE = 2.00
TILE4 = 4.00
TILE_THICK = 0.20
KEYS = list(BUDGET)
EPS = 1e-4


def read_glb(path):
    """JSON チャンクとバイナリチャンクの両方を読む。

    ドームの検査（開口比・法線の向き）は**頂点データそのもの**を見ないと確かめられない。
    accessor の min/max だけでは中央の穴は見えない（bbox は穴があっても変わらない）。
    """
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A, "first chunk is not JSON"
        js = json.loads(fh.read(length).decode("utf-8"))
        blob = b""
        head = fh.read(8)
        if len(head) == 8:
            blen, btype = struct.unpack("<II", head)
            if btype == 0x004E4942:
                blob = fh.read(blen)
        return js, version, blob


def read_vec3(g, blob, acc_idx):
    """VEC3/float の accessor を (x, y, z) のリストとして取り出す。"""
    acc = g["accessors"][acc_idx]
    bv = g["bufferViews"][acc["bufferView"]]
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride") or 12
    out = []
    for i in range(acc["count"]):
        off = base + i * stride
        out.append(struct.unpack_from("<fff", blob, off))
    return out


rows, failures = [], []
dome_info = None
for key in KEYS:
    path = os.path.join(INDIR, key + ".glb")
    if not os.path.exists(path):
        failures.append((key, "file missing"))
        continue

    g, version, blob = read_glb(path)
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
    height = size[1]          # glTF Y = 高さ
    y_lo, y_hi = lo[1], hi[1]

    checks = {
        "gltf2": version == 2,
        "single_mesh": len(meshes) == 1,
        "mesh_name_is_key": meshes == [key],
        "materials_3_in_order": mats == MATERIALS,
        # ★ スロット名が揃っていても面が振られているとは限らない（A-5.5 の実例）
        "every_material_has_faces": all(per_mat.get(i, 0) > 0 for i in range(len(MATERIALS))),
        "within_budget": tris <= BUDGET[key],
        "marked_provisional": extras.get("dims_status") == "provisional",
    }

    # --- 種別ごとの意図検査（一律にしない） --------------------------------
    if key == "MOD_floor_tile_4m":
        checks["walking_surface_at_y0"] = abs(y_hi) < EPS
        checks["tile_4m_square"] = abs(size[0] - TILE4) < EPS and abs(size[2] - TILE4) < EPS
        # 🔴 単価が本体。2 m タイル(21.0 tris/m2)より一桁軽いこと
        checks["cheap_per_area"] = (tris / (TILE4 * TILE4)) < 5.0
    elif key == "MOD_floor_tile":
        checks["walking_surface_at_y0"] = abs(y_hi) < EPS       # 上面が z=0
        checks["thickness_below_surface"] = abs(y_lo + TILE_THICK) < EPS
        checks["tile_2m_square"] = abs(size[0] - TILE) < EPS and abs(size[2] - TILE) < EPS
        # 1タイル幅の通路が機体のスイープ円を通せる
        checks["pitch_clears_sweep"] = TILE > SWEEP_SPINNER
    elif key != "MOD_floor_tile_4m":
        checks["base_at_y0"] = abs(y_lo) < EPS                  # 底面が z=0

    if key == "MOD_rubble":
        # 未決の hover_height がどの値でも通過できる
        checks["passable_under_any_hover"] = height < HOVER_LO
    if key == "MOD_cover_block":
        checks["wall_under_any_hover"] = height > HOVER_HI      # どの値でも壁
        checks["hides_machine"] = height > MACHINE_HEIGHT       # 機体が隠れる
        checks["below_crystal_landmark"] = height < CRYS_L      # landmark 序列を壊さない
    if key == "MOD_dome_shell":
        # glTF は Y-up。ドームの軸は Y、水平半径は hypot(x, z)。
        pos, nor = [], []
        for mesh in g.get("meshes", []):
            for prim in mesh.get("primitives", []):
                pos += read_vec3(g, blob, prim["attributes"]["POSITION"])
                if "NORMAL" in prim["attributes"]:
                    nor += read_vec3(g, blob, prim["attributes"]["NORMAL"])
        radii = [math.hypot(p[0], p[2]) for p in pos]
        r_out, r_in = max(radii), min(radii)
        ratio = (r_in * 2) / (r_out * 2)
        # 内部の代表点から見て法線が表を向いているか（内側から見える＝内向き）
        inside = (0.0, height * 0.35, 0.0)
        bad = 0
        for p, n in zip(pos, nor):
            d = sum(n[k] * (inside[k] - p[k]) for k in range(3))
            if d < 0:
                bad += 1
        checks["dome_has_aperture"] = r_in > 1.0
        checks["dome_aperture_ratio_in_range"] = DOME_APERTURE_RANGE[0] <= ratio <= DOME_APERTURE_RANGE[1]
        checks["dome_normals_inward"] = (len(nor) > 0 and bad == 0)
        checks["dome_apex_above_guardian"] = height > GUARDIAN_H * 1.5
        dome_info = {"outer_d": round(r_out * 2, 3), "aperture_d": round(r_in * 2, 3),
                     "ratio": round(ratio, 4), "normals_bad": bad, "verts": len(pos)}
    if key in ("MOD_pillar", "MOD_pipe"):
        # 中間層で射線を切る（機体の倍以上の高さに構造がある / docs/09 §5）
        checks["blocks_line_of_sight"] = y_hi > MACHINE_HEIGHT * 2

    rows.append({
        "dome": dome_info,
        "key": key,
        "tris": tris,
        "budget": BUDGET[key],
        "size_xyz": [round(v, 4) for v in size],
        "y_range": [round(y_lo, 4), round(y_hi, 4)],
        "per_mat": {MATERIALS[i]: per_mat.get(i, 0) for i in range(len(MATERIALS))},
        "checks": checks,
        "bytes": os.path.getsize(path),
    })
    for name, ok in checks.items():
        if not ok:
            failures.append((key, name))

# --- 出力 ------------------------------------------------------------------- #
print(f"A-7 step1 - stage kit modules  ({len(rows)}/{len(KEYS)} files)\n")
hdr = f"{'module':<18}{'tris':>6}{'/bud':>7}  {'W x H x D (m)':<24}{'y_range':<18}{'bytes':>8}"
print(hdr)
print("-" * len(hdr))
for r in rows:
    w, h, d = r["size_xyz"]
    print(f"{r['key']:<18}{r['tris']:>6}{r['budget']:>7}  "
          f"{f'{w:.3f} x {h:.3f} x {d:.3f}':<24}"
          f"{str(r['y_range']):<18}{r['bytes']:>8}")

print("\ntris / material")
for r in rows:
    print(f"  {r['key']:<18}" + "  ".join(f"{k}={v}" for k, v in r["per_mat"].items()))

print("\nintent checks")
for r in rows:
    extra = [k for k in r["checks"] if k not in (
        "gltf2", "single_mesh", "mesh_name_is_key", "materials_3_in_order",
        "every_material_has_faces", "within_budget", "marked_provisional")]
    print(f"  {r['key']:<18}" + "  ".join(f"{k}={'OK' if r['checks'][k] else 'NG'}" for k in extra))

d = next((r["dome"] for r in rows if r["dome"]), None)
if d:
    print()
    print("dome_shell (binary-level check)")
    print("  outer diameter : %.3f m" % d["outer_d"])
    print("  aperture diam  : %.3f m  (ratio %.4f / need 0.25-0.35)" % (d["aperture_d"], d["ratio"]))
    print("  normals inward : %d bad / %d verts" % (d["normals_bad"], d["verts"]))

total = sum(r["tris"] for r in rows)
print(f"\ntotal tris (6 modules) : {total}")
print(f"stage budget (assembled): 150000  -> a stage can hold ~{150000 // max(1, total // len(rows))} module instances")

if failures:
    print(f"\nFAIL {len(failures)}:")
    for k, n in failures:
        print(f"  {k}: {n}")
    raise SystemExit(1)
print("\nALL PASS")
