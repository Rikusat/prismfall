"""
PRISMFALL A-7 ステップ2 — STAGE_*.glb をファイルから直接検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_stage_assembled.py

**ビルダーの戻り値を信じない。** 出荷される .glb のノード変換とメッシュ実寸だけから
報告項目4件を**独立に再計算**する。ビルダーと検査が同じ思い込みを共有しないため。

glTF は Y-up。Blender(x, y, z) -> glTF(x, z, -y) なので:
    水平面 = glTF の XZ、高さ = glTF の Y
    Blender の Z 回転 = glTF の Y 軸まわりの回転（四元数は (0, sin(a/2), 0, cos(a/2))）

報告項目（HANDOFF §6.3）:
  1. 最狭通路幅   … 遮蔽物どうしの AABB 最小距離 >= GM_COREDRILL スイープ 2.1476
  2. 段差量        … 隣り合う床タイルの高さ差 < hover_height 0.15
  3. 合計 tris     … ノード単位で合算（インスタンスぶんを数える） <= 250,000
  4. ワープ平坦性  … 各ゲート足元の床タイルが同一高さか
"""

import json
import math
import os
import struct

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "stages")
MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_LINE", "CRYSTAL_NODE", "WARP_SURFACE"]

HOVER_HEIGHT = 0.15
SWEEP_WORST = 2.1476
TILE = 2.00
STAGE_BUDGET = 250000        # docs/05 §8.3（v0.9.2 改訂。旧 150,000 は直径 60 m 時代の値）
KEYS = ["STAGE_CRYSTAL_FACTORY", "STAGE_SHATTERED_PLAINS"]

FLOOR = "MOD_floor_tile"
BLOCKING = ("MOD_pillar", "MOD_pipe", "MOD_cover_block", "CRYS_L")
PASSABLE = ("MOD_rubble",)
WARPS = ("WARP_gate_bi", "WARP_gate_one", "WARP_gate_rand")


def read_glb_json(path):
    with open(path, "rb") as fh:
        magic, version, _ = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67, "not a GLB"
        length, ctype = struct.unpack("<II", fh.read(8))
        assert ctype == 0x4E4F534A, "first chunk is not JSON"
        return json.loads(fh.read(length).decode("utf-8")), version


def base_name(n):
    """glTF 側で .001 のような重複回避サフィックスが付いても素の名前に戻す。"""
    n = (n or "").split(".")[0]
    return n


rows, failures = [], []
for key in KEYS:
    path = os.path.join(INDIR, key + ".glb")
    if not os.path.exists(path):
        failures.append((key, "file missing"))
        continue
    g, version = read_glb_json(path)

    # メッシュごとの tris と局所 bbox
    minfo = []
    for m in g.get("meshes", []):
        tris = 0
        lo = hi = None
        for prim in m.get("primitives", []):
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            lo = acc["min"] if lo is None else [min(a, b) for a, b in zip(lo, acc["min"])]
            hi = acc["max"] if hi is None else [max(a, b) for a, b in zip(hi, acc["max"])]
            if "indices" in prim:
                tris += g["accessors"][prim["indices"]]["count"] // 3
        minfo.append({"name": base_name(m.get("name")), "tris": tris, "lo": lo, "hi": hi})

    mats = sorted({base_name(m.get("name")) for m in g.get("materials", [])})

    total_tris = 0
    floor = {}          # (ix, iz) -> height
    obstacles = []      # (x, z, hx, hz)
    gates = []          # (name, x, z)
    counts = {}

    for node in g.get("nodes", []):
        mi = node.get("mesh")
        if mi is None:
            continue
        info = minfo[mi]
        name = info["name"]
        total_tris += info["tris"]
        counts[name] = counts.get(name, 0) + 1

        t = node.get("translation", [0.0, 0.0, 0.0])
        q = node.get("rotation", [0.0, 0.0, 0.0, 1.0])       # x, y, z, w
        ang = 2.0 * math.atan2(q[1], q[3])                    # Y 軸まわり
        x, hgt, z = t[0], t[1], t[2]

        if name == FLOOR:
            floor[(int(round(x / TILE)), int(round(z / TILE)))] = round(hgt, 4)
        elif name in BLOCKING:
            hx = (info["hi"][0] - info["lo"][0]) * 0.5
            hz = (info["hi"][2] - info["lo"][2]) * 0.5
            c, s = abs(math.cos(ang)), abs(math.sin(ang))
            cid = (node.get("extras") or {}).get("cluster", -1)
            obstacles.append((x, z, hx * c + hz * s, hx * s + hz * c, cid))
        elif name in WARPS:
            gates.append((name, x, z))

    # 1. レーン幅 = **異なるクラスタ**に属する障害物どうしの最小距離。
    #    クラスタ内部のすき間は意図的に狭いので合否に混ぜない（docs/09 §5.1 / A-4.3 の教訓）。
    narrowest, intra_min = None, None
    for i in range(len(obstacles)):
        xi, zi, hxi, hzi, ci = obstacles[i]
        for j in range(i + 1, len(obstacles)):
            xj, zj, hxj, hzj, cj = obstacles[j]
            dx = max(0.0, abs(xi - xj) - (hxi + hxj))
            dz = max(0.0, abs(zi - zj) - (hzi + hzj))
            d = math.hypot(dx, dz)
            if ci >= 0 and ci == cj:
                if intra_min is None or d < intra_min:
                    intra_min = d
            elif narrowest is None or d < narrowest:
                narrowest = d
    clusters = len({o[4] for o in obstacles if o[4] >= 0})

    # 2. 段差量（隣接タイルの高さ差）
    steps = []
    for (ix, iz), h in floor.items():
        for dx, dz in ((1, 0), (0, 1)):
            nh = floor.get((ix + dx, iz + dz))
            if nh is not None:
                steps.append(abs(nh - h))
    max_step = max(steps) if steps else 0.0
    levels = sorted(set(floor.values()))

    # 4. ワープ足元の平坦性
    gate_rows, flat_all = [], True
    n = int(math.ceil(1.8 / TILE))
    for gname, gx, gz in gates:
        ix0, iz0 = int(round(gx / TILE)), int(round(gz / TILE))
        hs, missing = set(), 0
        for ix in range(ix0 - n, ix0 + n + 1):
            for iz in range(iz0 - n, iz0 + n + 1):
                if math.hypot(ix * TILE - gx, iz * TILE - gz) > 1.8:
                    continue
                h = floor.get((ix, iz))
                if h is None:
                    missing += 1
                else:
                    hs.add(h)
        ok = (len(hs) == 1 and missing == 0)
        flat_all &= ok
        gate_rows.append((gname, round(gx, 2), round(gz, 2), sorted(hs), missing, ok))

    checks = {
        "gltf2": version == 2,
        "materials_within_masters": all(m in MATERIALS for m in mats),
        "has_floor": len(floor) > 0,
        "lane_clears_worst_sweep": narrowest is not None and narrowest >= SWEEP_WORST,
        "uses_clusters": clusters > 0,
        "all_steps_traversable": max_step < HOVER_HEIGHT,
        "within_stage_budget": total_tris <= STAGE_BUDGET,
        "all_warps_flat": flat_all and len(gates) > 0,
        "one_way_has_entry_and_exit": counts.get("WARP_gate_one", 0) >= 2,
    }
    for nme, ok in checks.items():
        if not ok:
            failures.append((key, nme))

    rows.append({
        "key": key, "tris": total_tris, "tiles": len(floor),
        "nodes": sum(counts.values()), "narrowest": narrowest,
        "max_step": max_step, "levels": levels, "gates": gate_rows,
        "intra": intra_min, "clusters": clusters,
        "counts": counts, "mats": mats, "checks": checks,
        "bytes": os.path.getsize(path),
    })

# --- 出力 ------------------------------------------------------------------- #
print(f"A-7 step2 - assembled stages  ({len(rows)}/{len(KEYS)} files)\n")
for r in rows:
    print(f"=== {r['key']}")
    print(f"  nodes / tiles      : {r['nodes']} / {r['tiles']}")
    print(f"  total tris         : {r['tris']:,} / {STAGE_BUDGET:,}"
          f"   ({r['tris'] * 100 // STAGE_BUDGET}% of budget)")
    print(f"  lane width         : {r['narrowest']:.4f} m   (need >= {SWEEP_WORST} = COREDRILL sweep)")
    print(f"  clusters           : {r['clusters']}   intra-cluster min {r['intra']:.4f} m (dense by design)")
    print(f"  max adjacent step  : {r['max_step']:.4f} m   (need < {HOVER_HEIGHT} = hover_height)")
    print(f"  floor levels       : {len(r['levels'])}  span {max(r['levels']) - min(r['levels']):.3f} m")
    print(f"  materials          : {r['mats']}")
    print(f"  instances          : {r['counts']}")
    print("  warp footing:")
    for gname, gx, gz, hs, missing, ok in r["gates"]:
        print(f"     {gname:<16} at ({gx:>7.2f},{gz:>7.2f})  levels={hs} missing={missing}  "
              f"{'FLAT' if ok else 'NOT FLAT'}")
    bad = [k for k, v in r["checks"].items() if not v]
    print(f"  checks             : {'ALL OK' if not bad else 'NG ' + ', '.join(bad)}")
    print(f"  bytes              : {r['bytes']:,}\n")

if failures:
    print(f"FAIL {len(failures)}:")
    for k, n in failures:
        print(f"  {k}: {n}")
    raise SystemExit(1)
print("ALL PASS")
