"""
PRISMFALL A-7 ステップ2 — STAGE_*.glb をファイルから直接検証（Blender 不要）

  uv run --isolated --no-project --python 3.12 python tools/check_stage_assembled.py

**ビルダーの戻り値を信じない。** 出荷される .glb のノード変換とメッシュ実寸だけから
報告項目を**独立に再計算**する。ビルダーと検査が同じ思い込みを共有しないため。

■ 🔴 検査3項目の再定義（v0.9.6 / HANDOFF §6.3・§6.7-4）
  レーングラフ方式は**レーン外を密に詰める**ので、旧定義
  「障害物どうしの最小距離」は `INTRA_GAP`(0.18〜0.30) を拾うだけになり、
  **必ず落ちる**うえに「通れるか」を何も表さない。要件は
  **「設計したレーンの上が通れるか」**なので、そこを測る定義に差し替える。

    | 優先 | 検査                | 定義                                                |
    |------|--------------------|-----------------------------------------------------|
    | 1    | lane_connectivity  | 床があり障害物に塞がれていないセルの4近傍連結で中核↔外周 |
    | 2    | longest_sight_line | <= 75 m（v0.9.6 / 40→48→75 と改訂・docs/09 §5.1a）    |
    | 3    | lane_min_width     | レーン中心線の法線方向に空いている帯 >= 2.40 m         |

  ★**レーンの「形」だけ `tools/stage_lanes.py` から読む**（形は仕様＝単一真実源）。
    **測り方はビルダーと共有しない**（ここで独立に実装する）。これが原則。

■ 🔴 参考値であって合否ではないもの
  - `no_facing_gates` … §6.1 のレーン仕様の範囲では**達成不能**と実測で確定
    （案A=門の半径ずらし / 案B=SWIRL 符号配列 とも原理的に無効。docs/05 A-7.2）。
    **達成できない検査を落ち続けさせない。** 値は監視のために出し続ける。
  - `clusters` … クラスタ方式（docs/09 §5.1）はレーングラフ方式に置き換わった。
    現行のビルダーはクラスタ id を振らないので、**存在を合否にしない**。

glTF は Y-up。Blender(x, y, z) -> glTF(x, z, -y) なので:
    水平面 = glTF の XZ、高さ = glTF の Y
    **Blender 座標に戻すには (bx, by) = (gx, -gz)**（レーン形状は Blender XY で定義されている）
    Blender の Z 回転 = glTF の Y 軸まわりの回転（四元数は (0, sin(a/2), 0, cos(a/2))）
"""

import json
import math
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDIR = os.path.join(REPO, "assets", "stages")
sys.path.insert(0, os.path.join(REPO, "tools"))
import stage_lanes as SL          # noqa: E402  レーンの**形**だけを借りる（測り方は借りない）

MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_LINE", "CRYSTAL_NODE", "WARP_SURFACE"]

HOVER_HEIGHT = 0.15
SWEEP_WORST = 2.1476
MIN_GAP = 2.40               # レーンの要件幅 = 🔴 TIER0 基準（A-3(b) 裁定で従来どおり維持）
# 🔴 A-3(b)（Ric 裁定 2026-08-14）: 進化した機体は主レーンしか通れない = 仕様（docs/09）。
#    主レーン（螺旋4本）だけは最大進化でも必ず通れることを機械的に担保する。
# 🔴 案B 改訂（Ric 裁定 2026-08-14）: EVO_03/R03 を 1.96→**1.90** に微調整し、
#    基準 = **EVO 最大スイープ円 ≈ 2.97 m + 余裕 0.10 = 3.07**（旧 0.30 → 0.10。
#    狭い通行は【仕様】— 大型機は主レーンをぎりぎりで通る緊張感があってよい =
#    A-3(b)「成長は機動の自由を代償にする」と整合）。
#    レーン拡幅でなくスケール側を調整した理由: ステージ再生成（4〜6手順・数時間 +
#    見通し75mの綱引きリスク）に対し conform は一発。主レーン幅 3.10 m は P1 検証済みの
#    確定値であり、動かすと通行検査群の再検証が連鎖する。
EVOLVED_MAIN_LANE = 3.07
TILE = 2.00
ARENA_R = 50.0
STAGE_BUDGET = 250000        # docs/05 §8.3（v0.9.2 改訂。旧 150,000 は直径 60 m 時代の値）
SIGHT_LINE_MAX = 75.0        # docs/09 §5.1a（v0.9.6。40→48→75 と3段階で改訂）
KEYS = ["STAGE_CRYSTAL_FACTORY", "STAGE_SHATTERED_PLAINS"]

FLOOR_PREFIX = "MOD_floor_tile"      # MOD_floor_tile と MOD_floor_tile_4m の両方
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
    return (n or "").split(".")[0]


class Grid:
    """障害物の占有判定（AABB / 粗いバケット索引）。Blender XY で持つ。"""

    def __init__(self, boxes, cell=4.0):
        self.cell, self.g = cell, {}
        for b in boxes:
            x, y, hx, hy = b
            for gx in range(int(math.floor((x - hx) / cell)), int(math.floor((x + hx) / cell)) + 1):
                for gy in range(int(math.floor((y - hy) / cell)), int(math.floor((y + hy) / cell)) + 1):
                    self.g.setdefault((gx, gy), []).append(b)

    def blocked(self, px, py):
        for (ox, oy, ohx, ohy) in self.g.get((int(math.floor(px / self.cell)),
                                              int(math.floor(py / self.cell))), ()):
            if abs(px - ox) <= ohx and abs(py - oy) <= ohy:
                return True
        return False


def load_stage(path):
    """出荷 glb から床・障害物・ゲートを**独立に**復元する（Blender XY 座標で）。"""
    g, version = read_glb_json(path)

    minfo = []
    for m in g.get("meshes", []):
        tris, lo, hi = 0, None, None
        for prim in m.get("primitives", []):
            acc = g["accessors"][prim["attributes"]["POSITION"]]
            lo = acc["min"] if lo is None else [min(a, b) for a, b in zip(lo, acc["min"])]
            hi = acc["max"] if hi is None else [max(a, b) for a, b in zip(hi, acc["max"])]
            if "indices" in prim:
                tris += g["accessors"][prim["indices"]]["count"] // 3
        minfo.append({"name": base_name(m.get("name")), "tris": tris, "lo": lo, "hi": hi})

    mats = sorted({base_name(m.get("name")) for m in g.get("materials", [])})
    total_tris, floor, obstacles, gates, counts, clusters = 0, {}, [], [], {}, set()

    for node in g.get("nodes", []):
        mi = node.get("mesh")
        if mi is None:
            continue
        info = minfo[mi]
        name = info["name"]
        total_tris += info["tris"]
        counts[name] = counts.get(name, 0) + 1

        t = node.get("translation", [0.0, 0.0, 0.0])
        s = node.get("scale", [1.0, 1.0, 1.0])
        q = node.get("rotation", [0.0, 0.0, 0.0, 1.0])        # x, y, z, w
        ang = 2.0 * math.atan2(q[1], q[3])                     # Y 軸まわり
        bx, by, hgt = t[0], -t[2], t[1]                        # -> Blender XY と高さ

        # メッシュ実寸の半径（glTF X / Z = 水平）。**名前から寸法を仮定しない。**
        hx = (info["hi"][0] - info["lo"][0]) * 0.5 * abs(s[0])
        hy = (info["hi"][2] - info["lo"][2]) * 0.5 * abs(s[2])

        if name.startswith(FLOOR_PREFIX):
            # 🔴 4 m タイル（MOD_floor_tile_4m）は**細セル 2×2 を覆う**。
            #    覆っているセルを**実寸から**求める（ビルダーの +0.5 規約を仮定しない）。
            #    旧実装は `name == "MOD_floor_tile"` だけを見ていたため、粗いタイルが
            #    床マップから丸ごと抜け、段差・ワープ足元の判定が**穴だらけの床**の上で
            #    行われていた（＝黙って甘くなる検査）。
            #    2 m タイル: 中心 ix*TILE / 半径 1.0 -> ceil(ix-0.5)=ix, floor(ix+0.5)=ix = 1 セル
            #    4 m タイル: 中心 (ix+0.5)*TILE / 半径 2.0 -> ix .. ix+1            = 2 セル
            i0 = int(math.ceil((bx - hx) / TILE - 1e-6))
            i1 = int(math.floor((bx + hx) / TILE + 1e-6))
            j0 = int(math.ceil((by - hy) / TILE - 1e-6))
            j1 = int(math.floor((by + hy) / TILE + 1e-6))
            for ix in range(i0, i1 + 1):
                for iy in range(j0, j1 + 1):
                    floor[(ix, iy)] = round(hgt, 4)
        elif name in BLOCKING:
            c, sn = abs(math.cos(ang)), abs(math.sin(ang))
            cid = (node.get("extras") or {}).get("cluster", -1)
            if cid >= 0:
                clusters.add(cid)
            obstacles.append((bx, by, hx * c + hy * sn, hx * sn + hy * c))
        elif name in WARPS:
            gates.append((name, bx, by))

    return {"version": version, "mats": mats, "tris": total_tris, "floor": floor,
            "obstacles": obstacles, "gates": gates, "counts": counts,
            "clusters": len(clusters)}


# --- 検査1: 連結性（優先1・袋小路は見通しより重い） -------------------------- #

def lane_connectivity(st, grid, cellsize=SL.GRID):
    """床があり障害物に塞がれていないセルの4近傍連結で、中核 ↔ 外周を判定する。

    **レーン中心線の理屈ではなく、実際に置かれた物込みで通れるか**を見る。
    """
    floor = st["floor"]

    def has_floor(px, py):
        return (int(round(px / TILE)), int(round(py / TILE))) in floor

    n = int(math.ceil(ARENA_R / cellsize))
    free = set()
    for ix in range(-n, n + 1):
        x = (ix + 0.5) * cellsize
        for iy in range(-n, n + 1):
            y = (iy + 0.5) * cellsize
            if math.hypot(x, y) > ARENA_R or not has_floor(x, y) or grid.blocked(x, y):
                continue
            free.add((ix, iy))
    rr = lambda c: math.hypot((c[0] + 0.5) * cellsize, (c[1] + 0.5) * cellsize)
    starts = [c for c in free if rr(c) <= 6.0]
    goals = set(c for c in free if rr(c) >= ARENA_R - 2.0)
    seen, stack = set(starts), list(starts)
    while stack:
        ix, iy = stack.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = (ix + dx, iy + dy)
            if c in free and c not in seen:
                seen.add(c)
                stack.append(c)
    reached = seen & goals
    return {"core_to_outer": bool(reached), "free_cells": len(free),
            "reachable_from_core": len(seen), "goal_cells": len(goals),
            "reached_goal_cells": len(reached),
            "unreachable_free_cells": len(free) - len(seen)}


# --- 検査2: 最長見通し（優先2） --------------------------------------------- #

def longest_sight_line(st, grid, step=0.5, angles=36, offsets=201):
    """障害物に遮られない直線の最長長さ。床がある区間だけを数える。

    ★走査の粗さ自体が結果を作る。5°刻み・0.5 m 間隔（ビルダー側と同じ細かさ）まで
      細かくしないと、幅 3 m の通路をまたいで**通り越してしまう**。
    """
    floor = st["floor"]
    if not st["obstacles"] or not floor:
        return 0.0, None

    def has_floor(px, py):
        return (int(round(px / TILE)), int(round(py / TILE))) in floor

    R = max(max(abs(ix), abs(iy)) for ix, iy in floor) * TILE + TILE
    longest, where = 0.0, None
    for ai in range(angles):
        a = math.pi * ai / angles
        ca, sa = math.cos(a), math.sin(a)
        for oi in range(offsets):
            off = -R + 2 * R * oi / (offsets - 1)
            run, t, sx, sy = 0.0, -R, 0.0, 0.0
            while t <= R:
                px, py = ca * t - sa * off, sa * t + ca * off
                if not has_floor(px, py) or grid.blocked(px, py):
                    run = 0.0
                else:
                    if run == 0.0:
                        sx, sy = px, py
                    run += step
                    if run > longest:
                        longest = run
                        where = (round(math.degrees(a), 1), (round(sx, 1), round(sy, 1)),
                                 (round(px, 1), round(py, 1)))
                t += step
    return longest, where


# --- 検査3: レーン実効幅（優先3） -------------------------------------------- #

def lane_clear_width(st, grid, field, step=None):
    """**設計したレーンの上で**実際に空いている幅を測る。

    レーン中心線の法線方向へ、床があり障害物に塞がれていない帯を走査する。
    🔴 外周端（r > ARENA_R - keep_out）は測らない。レーンは r=ARENA_R で終端するので
       法線の半分がアリーナ外を向き、必ず `no_floor` で打ち切られるため
       「通路が存在しない外側」を壁と数えてしまう。**除外数は必ず出す**（黙って外さない）。
    """
    step = step or (SL.GRID / 2.0)
    floor = st["floor"]

    def has_floor(px, py):
        return (int(round(px / TILE)), int(round(py / TILE))) in floor

    worst, ws, skipped = None, [], 0
    per_lane = {}                      # レーン別の最小幅（A-3(b) の主レーン検査に使う）
    for pl in field.polylines:
        pts = pl["pts"]
        for i in range(0, len(pts) - 1, max(1, (len(pts) - 1) // 120)):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy)
            if L <= 1e-9:
                continue
            nx, ny = -dy / L, dx / L
            cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
            if not has_floor(cx, cy):
                continue
            if math.hypot(cx, cy) > ARENA_R - field.keep_out:
                skipped += 1
                continue
            w, why = 0.0, []
            for sgn in (1.0, -1.0):
                d, stop = 0.0, "limit"
                while d < SL.LANE_W * 2.5:
                    px, py = cx + nx * sgn * (d + step), cy + ny * sgn * (d + step)
                    if not has_floor(px, py):
                        stop = "no_floor"
                        break
                    if grid.blocked(px, py):
                        stop = "blocked"
                        break
                    d += step
                w += d
                why.append({"side": sgn, "stop": stop, "d": round(d, 3)})
            ws.append(w)
            nm = pl["name"]
            if nm not in per_lane or w < per_lane[nm]:
                per_lane[nm] = w
            if worst is None or w < worst[0]:
                worst = (w, pl["name"], (round(cx, 2), round(cy, 2)), why)
    return {"min_m": round(min(ws), 4) if ws else None,
            "mean_m": round(sum(ws) / len(ws), 4) if ws else None,
            "samples": len(ws), "worst_lane": worst[1] if worst else None,
            "worst_at": worst[2] if worst else None,
            "worst_why": worst[3] if worst else None,
            "skipped_edge_samples": skipped,
            "per_lane_min": {k: round(v, 4) for k, v in sorted(per_lane.items())}}


# --- 参考値: 門の正対（合否ではない） ---------------------------------------- #

def rim_gates_reference(field, r_mid=17.0):
    """🔴 参考値のみ。§6.1 のレーン仕様では**達成不能**と確定している（docs/05 A-7.2）。"""
    th = [math.degrees(SL.spiral_theta_at(i, r_mid)) % 360.0 for i in range(SL.N_SPIRAL)]
    half = math.degrees(math.atan2(field.keep_out, r_mid))
    facing = []
    for i in range(len(th)):
        for j in range(i + 1, len(th)):
            d = abs(th[i] - th[j]) % 360.0
            d = min(d, 360.0 - d)
            if abs(d - 180.0) <= 2 * half:
                facing.append({"a": i, "b": j, "sep_deg": round(d, 2),
                               "off_180_deg": round(abs(d - 180.0), 2)})
    return {"gate_deg": [round(t, 2) for t in th], "gate_half_angle_deg": round(half, 2),
            "facing_pairs": facing, "no_facing_gates": not facing}


# --- 実行 -------------------------------------------------------------------- #

field = SL.lane_field()
rows, failures = [], []

for key in KEYS:
    path = os.path.join(INDIR, key + ".glb")
    if not os.path.exists(path):
        failures.append((key, "file missing"))
        continue
    st = load_stage(path)
    grid = Grid(st["obstacles"])
    floor = st["floor"]

    conn = lane_connectivity(st, grid)
    sight, sight_at = longest_sight_line(st, grid)
    width = lane_clear_width(st, grid, field)

    # 段差量（隣り合う床タイルの高さ差）
    steps = [abs(floor[(ix + dx, iy + dy)] - h)
             for (ix, iy), h in floor.items()
             for dx, dy in ((1, 0), (0, 1)) if (ix + dx, iy + dy) in floor]
    max_step = max(steps) if steps else 0.0
    levels = sorted(set(floor.values()))

    # ワープ足元の平坦性（required と同格。黙って落ちる欠陥を通さない）
    gate_rows, flat_all = [], True
    n = int(math.ceil(1.8 / TILE))
    for gname, gx, gy in st["gates"]:
        ix0, iy0 = int(round(gx / TILE)), int(round(gy / TILE))
        hs, missing = set(), 0
        for ix in range(ix0 - n, ix0 + n + 1):
            for iy in range(iy0 - n, iy0 + n + 1):
                if math.hypot(ix * TILE - gx, iy * TILE - gy) > 1.8:
                    continue
                h = floor.get((ix, iy))
                if h is None:
                    missing += 1
                else:
                    hs.add(h)
        ok = (len(hs) == 1 and missing == 0)
        flat_all &= ok
        gate_rows.append((gname, round(gx, 2), round(gy, 2), sorted(hs), missing, ok))

    checks = {
        "gltf2": st["version"] == 2,
        "materials_within_masters": all(m in MATERIALS for m in st["mats"]),
        "has_floor": len(floor) > 0,
        # 🔴 再定義した3項目（優先順位つき）
        "1_lane_connectivity": conn["core_to_outer"],
        "2_sight_line_le_75": sight <= SIGHT_LINE_MAX,
        "3_lane_min_width_ge_2.40": width["min_m"] is not None and width["min_m"] >= MIN_GAP,
        # 🔴 A-3(b) 新設: 主レーン（螺旋4本）は最大進化（EVO_03 + L4）でも通れること
        "main_lane_evolved_passable": all(
            v >= EVOLVED_MAIN_LANE for k, v in width["per_lane_min"].items()
            if k.startswith("spiral")),
        "lane_clears_worst_sweep": width["min_m"] is not None and width["min_m"] >= SWEEP_WORST,
        "all_steps_traversable": max_step < HOVER_HEIGHT,
        "within_stage_budget": st["tris"] <= STAGE_BUDGET,
        "all_warps_flat": flat_all and len(st["gates"]) > 0,
        "one_way_has_entry_and_exit": st["counts"].get("WARP_gate_one", 0) >= 2,
    }
    for nme, ok in checks.items():
        if not ok:
            failures.append((key, nme))

    rows.append({"key": key, "tris": st["tris"], "tiles": len(floor),
                 "nodes": sum(st["counts"].values()), "max_step": max_step, "levels": levels,
                 "gates": gate_rows, "clusters": st["clusters"], "counts": st["counts"],
                 "mats": st["mats"], "checks": checks, "conn": conn, "width": width,
                 "sight": sight, "sight_at": sight_at, "bytes": os.path.getsize(path)})

# --- 出力 ------------------------------------------------------------------- #
ref = rim_gates_reference(field)
print(f"A-7 step2 - assembled stages  ({len(rows)}/{len(KEYS)} files)")
print(f"  lane spec: SWIRL {SL.SWIRL} signs {tuple(int(s) for s in SL.SWIRL_SIGNS)} / "
      f"LANE_W {SL.LANE_W} + MARGIN {SL.MARGIN} -> keep_out {field.keep_out:.2f}\n")

for r in rows:
    w = r["width"]
    print(f"=== {r['key']}")
    print(f"  nodes / tiles      : {r['nodes']} / {r['tiles']}")
    print(f"  total tris         : {r['tris']:,} / {STAGE_BUDGET:,}"
          f"   ({r['tris'] * 100 // STAGE_BUDGET}% of budget)")
    print("  -- checks in priority order (HANDOFF 6.3) --")
    print(f"  1 lane connectivity: core_to_outer={r['conn']['core_to_outer']}  "
          f"free={r['conn']['free_cells']}  unreachable={r['conn']['unreachable_free_cells']}")
    print(f"  2 longest sight    : {r['sight']:.1f} m   (need <= {SIGHT_LINE_MAX})   at {r['sight_at']}")
    print(f"  3 lane min width   : {w['min_m']} m   (need >= {MIN_GAP}; sweep {SWEEP_WORST})"
          f"   mean {w['mean_m']}  samples {w['samples']}  edge-skipped {w['skipped_edge_samples']}")
    spir = {k: v for k, v in w["per_lane_min"].items() if k.startswith("spiral")}
    print(f"  main lanes (A-3b)  : need >= {EVOLVED_MAIN_LANE}  ->  {spir}")
    if w["min_m"] is not None and w["min_m"] < MIN_GAP:
        print(f"      worst on {w['worst_lane']} at {w['worst_at']}  why={w['worst_why']}")
    print(f"  max adjacent step  : {r['max_step']:.4f} m   (need < {HOVER_HEIGHT} = hover_height)")
    print(f"  floor levels       : {len(r['levels'])}  span {max(r['levels']) - min(r['levels']):.3f} m")
    print(f"  materials          : {r['mats']}")
    print(f"  instances          : {r['counts']}")
    print("  warp footing:")
    for gname, gx, gy, hs, missing, ok in r["gates"]:
        print(f"     {gname:<16} at ({gx:>7.2f},{gy:>7.2f})  levels={hs} missing={missing}  "
              f"{'FLAT' if ok else 'NOT FLAT'}")
    print(f"  [ref only] clusters={r['clusters']} (lane-graph method assigns none)")
    bad = [k for k, v in r["checks"].items() if not v]
    print(f"  checks             : {'ALL OK' if not bad else 'NG ' + ', '.join(bad)}")
    print(f"  bytes              : {r['bytes']:,}\n")

print("[reference only - NOT pass/fail] rim gate facing (unreachable within the 6.1 lane spec):")
print(f"   gate azimuths {ref['gate_deg']}  half-angle {ref['gate_half_angle_deg']} deg")
print(f"   no_facing_gates = {ref['no_facing_gates']}   facing={ref['facing_pairs']}")
print("   -> plan A (stagger gate radii) and plan B (SWIRL signs) are both proven "
      "impossible; see docs/05 A-7.2 / docs/09 5.1a\n")

if failures:
    print(f"FAIL {len(failures)}:")
    for k, n in failures:
        print(f"  {k}: {n}")
    raise SystemExit(1)
print("ALL PASS")
