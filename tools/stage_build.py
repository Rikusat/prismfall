"""
PRISMFALL A-7 ステップ2 — 2ステージの組み立て（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/stage_build.py

仕様: HANDOFF §6 / docs/09_LevelDesign.md / 予算 docs/05 §8.3
出力対象: STAGE_CRYSTAL_FACTORY / STAGE_SHATTERED_PLAINS

■ ステップ2は「配置だけ」（HANDOFF §6）
  共通モジュール5種は Ric 承認済み。**形は一切変えない。**
  新規 geometry を作らず、**書き出し済みの .glb を読み戻して**インスタンス配置する
  （A-4 で確立した原則: ビルダー内で作り直すと出荷物とズレる）。
  メッシュは**リンク複製で共有**するので、100個置いても .blend / .glb は太らない。

■ 3層構造（docs/09 §1）を「空間で」表現する
      外周 OUTER … 遮蔽が多い。弱い機体が隠れて回復できる（R-6）
      中間 MID   … 主戦場。柱と配管で射線が細かく切れる
      中核 CORE  … 開けている。遮蔽ほぼ無し＝逃げ場がないから争奪になる

■ 高低差は「床タイルを別の z に敷いて」作る（ステップ1で確定した方針）
  段差モジュールは新設しない。SHATTERED_PLAINS は 低地 / 中段 / 高台 の3段。
  🔴 **段の高さ 1.00 m は hover_height 0.15 を超えるので「完全な壁」**（docs/02 §1c.2）。
     よって段の間は**必ずランプで繋ぐ**。ランプは 1 タイルあたり **0.125 m**（< 0.15）ずつ
     上げるので、どの段差もなめらかに通過できる。
  🔴 ランプは**限られた方位にしか置かない**。それ以外の遷移帯は**床を張らない＝谷**にする。
     「降りる経路が限られる」（docs/09 §6）を、穴を開けることで表現する。
     SHATTERED "PLAINS"（砕けた平原）の名にも合う。

■ ワープは平坦面のみ（docs/09 §2.2）
  開口下端 z = −0.05 は歩行面のすぐ下を通る前提。段差やランプの上に置くと破綻する。
  設置後に**周囲のタイルが同一 z か実測して**検証する（報告項目4）。

■ 決定論
  乱数は固定シードの random.Random のみ。同じシードなら常に同じステージになる
  （Fable2 決定論 / 再現テストのため）。
"""

import math
import os
import random

import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SRC_COLLECTION = "PF_STAGE_SRC"
SEED = 20260813

# --- 確定値（他アセットからの引用） ----------------------------------------- #
HOVER_HEIGHT = 0.15          # docs/02 §1c.4（Ric 確定）
SWEEP_WORST = 2.1476         # GM_COREDRILL + L4（docs/05 A-5.1）= 通路の最低要件
MIN_GAP = 2.40               # 障害物どうしの最小すき間。SWEEP_WORST に 11.7% の余裕
TILE = 2.00                  # 床タイルのピッチ
RAMP_STEP = 0.125            # ランプ1タイルあたりの上げ幅（< HOVER_HEIGHT）
STAGE_BUDGET = 150000        # docs/05 §8.3

SRC = {
    "MOD_floor_tile": "stages/MOD_floor_tile.glb",
    "MOD_pillar": "stages/MOD_pillar.glb",
    "MOD_pipe": "stages/MOD_pipe.glb",
    "MOD_rubble": "stages/MOD_rubble.glb",
    "MOD_cover_block": "stages/MOD_cover_block.glb",
    "CRYS_L": "crystals/CRYS_L.glb",
    "WARP_gate_bi": "warp/WARP_gate_bi.glb",
    "WARP_gate_one": "warp/WARP_gate_one.glb",
    "WARP_gate_rand": "warp/WARP_gate_rand.glb",
}


# --- ソース読み込み（書き出し済み glb をそのまま使う） ---------------------- #

def load_sources():
    old = bpy.data.collections.get(SRC_COLLECTION)
    if old:
        for o in list(old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old)
    coll = bpy.data.collections.new(SRC_COLLECTION)
    bpy.context.scene.collection.children.link(coll)
    coll.hide_render = True

    info = {}
    for key, rel in SRC.items():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, "assets", *rel.split("/")))
        new = [o for o in set(bpy.data.objects) - before]
        meshes = [o for o in new if o.type == "MESH"]
        keep = meshes[0]
        keep.name = "SRC_" + key
        for c in list(keep.users_collection):
            c.objects.unlink(keep)
        coll.objects.link(keep)
        keep.location = (0, 0, 0)
        for o in new:
            if o is not keep:
                bpy.data.objects.remove(o, do_unlink=True)
        d = keep.dimensions
        tris = sum(max(0, len(p.vertices) - 2) for p in keep.data.polygons)
        info[key] = {
            "mesh": keep.data,
            "half": (d.x * 0.5, d.y * 0.5),      # XY 半径（footprint）
            "dims": (round(d.x, 4), round(d.y, 4), round(d.z, 4)),
            "tris": tris,
        }
    for o in coll.objects:
        o.hide_render = True
    return info


# --- 配置の器 --------------------------------------------------------------- #

class Stage:
    """1ステージぶんの配置。障害物は最小すき間を満たす時だけ受け付ける。"""

    def __init__(self, key, src):
        self.key = key
        self.src = src
        self.rng = random.Random(SEED)
        self.floor = {}          # (ix, iy) -> z   歩行面の高さ
        self.placed = []         # 配置物 dict
        self.obstacles = []      # (x, y, hx, hy, blocks)
        self.rejected = []       # 置けなかったもの。**黙って落とさない**（silent cap 禁止）

        name = "PF_" + key
        old = bpy.data.collections.get(name)
        if old:
            for o in list(old.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(old)
        self.coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(self.coll)

    # -- 低レベル配置 --------------------------------------------------------
    def _spawn(self, key, loc, rz=0.0):
        s = self.src[key]
        obj = bpy.data.objects.new(f"{self.key}_{key}_{len(self.placed):04d}", s["mesh"])
        obj.location = loc
        obj.rotation_euler = (0.0, 0.0, rz)
        self.coll.objects.link(obj)
        self.placed.append({"key": key, "loc": loc, "rz": rz, "tris": s["tris"]})
        return obj

    def _rot_half(self, key, rz):
        hx, hy = self.src[key]["half"]
        c, s = abs(math.cos(rz)), abs(math.sin(rz))
        return hx * c + hy * s, hx * s + hy * c

    def _gap_to_placed(self, x, y, hx, hy):
        best = 1e9
        for (ox, oy, ohx, ohy, _b) in self.obstacles:
            dx = max(0.0, abs(x - ox) - (hx + ohx))
            dy = max(0.0, abs(y - oy) - (hy + ohy))
            best = min(best, math.hypot(dx, dy))
        return best

    def try_place(self, key, x, y, rz=0.0, blocks=True, clearance=MIN_GAP, required=False):
        """すき間が足りなければ**置かない**。これで最狭通路幅を設計段階で保証する。

        `required=True` のものが落ちたら **result に必ず出す**。
        ワープのように「1個でも欠けたら設計が成立しない」ものを黙って捨てないため
        （実際に一方通行ゲートの入口が静かに落ちて、出口だけの片道が成立しない状態になった）。
        """
        z = self.floor_z(x, y)
        if z is None:
            self.rejected.append({"key": key, "at": [round(x, 2), round(y, 2)],
                                  "reason": "no floor", "required": required})
            return None
        hx, hy = self._rot_half(key, rz)
        gap = self._gap_to_placed(x, y, hx, hy)
        if gap < clearance:
            self.rejected.append({"key": key, "at": [round(x, 2), round(y, 2)],
                                  "reason": f"gap {gap:.3f} < {clearance}", "required": required})
            return None
        self.obstacles.append((x, y, hx, hy, blocks))
        return self._spawn(key, (x, y, z), rz)

    # -- 床 ------------------------------------------------------------------
    def lay_tile(self, ix, iy, z):
        if (ix, iy) in self.floor:
            return
        self.floor[(ix, iy)] = z
        self._spawn("MOD_floor_tile", (ix * TILE, iy * TILE, z))

    def floor_z(self, x, y):
        return self.floor.get((int(round(x / TILE)), int(round(y / TILE))))

    # -- 計測（報告項目 1/2/3/4） -------------------------------------------
    def measure(self):
        blocking = [o for o in self.obstacles if o[4]]
        narrowest, pair = None, None
        for i in range(len(blocking)):
            xi, yi, hxi, hyi, _ = blocking[i]
            for j in range(i + 1, len(blocking)):
                xj, yj, hxj, hyj, _ = blocking[j]
                dx = max(0.0, abs(xi - xj) - (hxi + hxj))
                dy = max(0.0, abs(yi - yj) - (hyi + hyj))
                g = math.hypot(dx, dy)
                if narrowest is None or g < narrowest:
                    narrowest, pair = g, (i, j)

        # 隣り合うタイル間の段差（歩行面の高さ差）を全部見る
        steps = []
        for (ix, iy), z in self.floor.items():
            for dx, dy in ((1, 0), (0, 1)):
                nz = self.floor.get((ix + dx, iy + dy))
                if nz is not None:
                    steps.append(abs(nz - z))
        max_step = max(steps) if steps else 0.0

        tiers = sorted(set(round(z, 4) for z in self.floor.values()))
        tris = sum(p["tris"] for p in self.placed)
        return {
            "narrowest_gap_m": None if narrowest is None else round(narrowest, 4),
            "narrowest_pair": pair,
            "clears_worst_sweep": (narrowest is not None and narrowest >= SWEEP_WORST),
            "max_adjacent_step_m": round(max_step, 4),
            "all_steps_traversable": max_step < HOVER_HEIGHT,
            "distinct_floor_levels": tiers,
            "elevation_span_m": round(max(tiers) - min(tiers), 4) if tiers else 0.0,
            "tiles": len(self.floor),
            "instances": len(self.placed),
            "total_tris": tris,
            "within_stage_budget": tris <= STAGE_BUDGET,
        }

    def warp_flatness(self, radius=1.8):
        """ワープ設置面が平坦か。開口の足元まわりのタイルが同一 z かを実測する。"""
        out = []
        n = int(math.ceil(radius / TILE))
        for p in self.placed:
            if not p["key"].startswith("WARP_"):
                continue
            cx, cy, _ = p["loc"]
            ix0, iy0 = int(round(cx / TILE)), int(round(cy / TILE))
            zs, missing = [], 0
            for ix in range(ix0 - n, ix0 + n + 1):
                for iy in range(iy0 - n, iy0 + n + 1):
                    if math.hypot(ix * TILE - cx, iy * TILE - cy) > radius:
                        continue
                    z = self.floor.get((ix, iy))
                    if z is None:
                        missing += 1
                    else:
                        zs.append(round(z, 4))
            out.append({
                "gate": p["key"],
                "at": [round(cx, 2), round(cy, 2)],
                "levels_under_gate": sorted(set(zs)),
                "missing_tiles": missing,
                "flat": len(set(zs)) == 1 and missing == 0,
            })
        return out


# --- STAGE_CRYSTAL_FACTORY -------------------------------------------------- #
# 人工構造物・中央 objective 型。全面フラット（高低差は工場の性格ではない）。
FACT_R = 30.0            # アリーナ半径
FACT_CORE_R = 10.0       # 中核（開けた円形広場）
FACT_MID_R = 21.0        # 中間（配管・柱が林立）

def build_factory(src):
    st = Stage("STAGE_CRYSTAL_FACTORY", src)
    n = int(FACT_R / TILE) + 1

    # 床: 円形アリーナ（フラット z=0）
    for ix in range(-n, n + 1):
        for iy in range(-n, n + 1):
            if math.hypot(ix * TILE, iy * TILE) <= FACT_R:
                st.lay_tile(ix, iy, 0.0)

    # ワープを先に置く（周囲を空けたいので優先度が高い / docs/09 §5）
    warps = []
    for i in range(3):                      # bi x3: 外周 <-> 中間 の境界に
        a = math.pi * 2 * i / 3 + 0.35
        warps.append(("WARP_gate_bi", (FACT_MID_R - 1.0) * math.cos(a),
                      (FACT_MID_R - 1.0) * math.sin(a), a + math.pi * 0.5))
    # 一方通行: 入口=外周 / 出口=中核（docs/09 §2.1）。**2つで1本の片道**なので両方必須。
    warps.append(("WARP_gate_one", (FACT_R - 4.0) * math.cos(-1.0),
                  (FACT_R - 4.0) * math.sin(-1.0), -1.0))          # 入口（外周）
    warps.append(("WARP_gate_one", 4.5 * math.cos(2.4), 4.5 * math.sin(2.4), 2.4))  # 出口（中核）
    for i in range(2):                      # rand x2: 中間に散在
        a = math.pi * 2 * i / 2 + 1.1
        r = (FACT_CORE_R + FACT_MID_R) * 0.5
        warps.append(("WARP_gate_rand", r * math.cos(a), r * math.sin(a), a))
    for key, x, y, rz in warps:
        st.try_place(key, x, y, rz, blocks=False, clearance=3.2, required=True)

    # 中間層: 柱と配管で射線を細かく切る（docs/09 §5「配管・柱が林立」）
    # 4.6m 格子を半ピッチずらして2周させ、密度を上げる。MIN_GAP が通路幅を守る。
    lat = 4.6
    m = int(FACT_MID_R / lat) + 2
    for off in (0.0, lat * 0.5):
        for ix in range(-m, m + 1):
            for iy in range(-m, m + 1):
                x, y = ix * lat + off, iy * lat + off
                r = math.hypot(x, y)
                if not (FACT_CORE_R + 1.5 <= r <= FACT_MID_R):
                    continue
                jx = st.rng.uniform(-0.6, 0.6)
                jy = st.rng.uniform(-0.6, 0.6)
                if (ix + iy) % 2 == 0:
                    st.try_place("MOD_pillar", x + jx, y + jy, st.rng.uniform(0, math.pi))
                else:
                    st.try_place("MOD_pipe", x + jx, y + jy,
                                 math.atan2(y, x) + math.pi * 0.5)  # 接線方向に走らせる

    # 外周: 遮蔽が多い（弱い機体が隠れて回復できる / R-6）
    ring = 4.4
    for i in range(64):
        a = math.pi * 2 * i / 64
        for r in (FACT_MID_R + 2.5, FACT_MID_R + 6.0, FACT_R - 1.6):
            x = r * math.cos(a) + st.rng.uniform(-1.2, 1.2)
            y = r * math.sin(a) + st.rng.uniform(-1.2, 1.2)
            if math.hypot(x, y) <= FACT_R - 1.0:
                st.try_place("MOD_cover_block", x, y, a + math.pi * 0.5)

    # 瓦礫（通過できる装飾）: 全層に散らす。通路幅の判定には関与しない
    for i in range(70):
        a = st.rng.uniform(0, math.pi * 2)
        r = st.rng.uniform(FACT_CORE_R * 0.35, FACT_R - 1.5)
        st.try_place("MOD_rubble", r * math.cos(a), r * math.sin(a),
                     st.rng.uniform(0, math.pi * 2), blocks=False, clearance=0.0)
    return st


# --- STAGE_SHATTERED_PLAINS ------------------------------------------------- #
# 自然地形・高低差が鍵。低地(中核) / 中段 / 高台(外周) の3段。
PL_CORE_R = 10.0         # 低地 z=0.0（中核: ボス / objective）
PL_BAND1 = (10.0, 26.0)  # 遷移帯1（ランプ以外は谷）
PL_MID_R = (26.0, 32.0)  # 中段 z=1.0
PL_BAND2 = (32.0, 48.0)  # 遷移帯2
PL_OUT_R = (48.0, 54.0)  # 高台 z=2.0
RAMPS_1 = [0.6, 2.7, 4.6]        # 遷移帯1 のランプ方位（3本）
RAMPS_2 = [1.5, 4.3]             # 遷移帯2 のランプ方位（2本・より限られる）
RAMP_HALF_W_M = 4.0              # ランプの半幅[m]。**角度ではなく実幅で固定する**
#   角度固定にすると外側ほど扇状に広がり、「降りる経路が限られる」(docs/09 §6) が
#   成立しない上にタイル数が爆発する。幅 8.0 m は COREDRILL スイープ 2.1476 の 3.7 倍。

def _in_ramp(a, r, centers, half_m):
    if r <= 0.01:
        return False
    for c in centers:
        d = abs((a - c + math.pi) % (math.pi * 2) - math.pi)
        if d * r <= half_m:          # 弧長[m] で判定
            return True
    return False

def build_plains(src):
    st = Stage("STAGE_SHATTERED_PLAINS", src)
    n = int(PL_OUT_R[1] / TILE) + 1

    for ix in range(-n, n + 1):
        for iy in range(-n, n + 1):
            x, y = ix * TILE, iy * TILE
            r, a = math.hypot(x, y), math.atan2(y, x)
            if r <= PL_CORE_R:
                st.lay_tile(ix, iy, 0.0)
            elif PL_BAND1[0] < r <= PL_BAND1[1]:
                # ランプの方位だけ床を張る。他は谷（＝降りる経路が限られる）
                if _in_ramp(a, r, RAMPS_1, RAMP_HALF_W_M):
                    step = int(round((r - PL_BAND1[0]) / TILE))
                    st.lay_tile(ix, iy, min(1.0, step * RAMP_STEP))
            elif PL_MID_R[0] < r <= PL_MID_R[1]:
                st.lay_tile(ix, iy, 1.0)
            elif PL_BAND2[0] < r <= PL_BAND2[1]:
                if _in_ramp(a, r, RAMPS_2, RAMP_HALF_W_M):
                    step = int(round((r - PL_BAND2[0]) / TILE))
                    st.lay_tile(ix, iy, min(2.0, 1.0 + step * RAMP_STEP))
            elif PL_OUT_R[0] < r <= PL_OUT_R[1]:
                st.lay_tile(ix, iy, 2.0)

    # ワープ: **平坦面のみ**（ランプ・段差の上に置かない / docs/09 §2.2）
    mid_r = (PL_MID_R[0] + PL_MID_R[1]) * 0.5
    out_r = (PL_OUT_R[0] + PL_OUT_R[1]) * 0.5
    warps = []
    for i, a in enumerate((0.0, math.pi)):                 # bi x2: 中段の平坦部
        aa = a + 0.9
        warps.append(("WARP_gate_bi", mid_r * math.cos(aa), mid_r * math.sin(aa), aa))
    warps.append(("WARP_gate_one", out_r * math.cos(3.1), out_r * math.sin(3.1), 3.1))   # 高台（入口）
    warps.append(("WARP_gate_one", 5.0 * math.cos(0.2), 5.0 * math.sin(0.2), 0.2))       # 低地（出口）
    warps.append(("WARP_gate_rand", mid_r * math.cos(2.5), mid_r * math.sin(2.5), 2.5))  # 中段
    for key, x, y, rz in warps:
        st.try_place(key, x, y, rz, blocks=False, clearance=3.2, required=True)

    # 中段: CRYS_L を林立させて landmark 兼遮蔽に（既存 glb 流用・新規 geometry なし）
    for i in range(26):
        a = math.pi * 2 * i / 26 + 0.13
        r = st.rng.uniform(PL_MID_R[0] + 1.6, PL_MID_R[1] - 1.6)
        st.try_place("CRYS_L", r * math.cos(a), r * math.sin(a), st.rng.uniform(0, math.pi * 2))

    # 高台（外周相当）: 遮蔽が多い
    for i in range(40):
        a = math.pi * 2 * i / 40
        for r in (PL_OUT_R[0] + 1.8, PL_OUT_R[1] - 1.8):
            st.try_place("MOD_cover_block", r * math.cos(a) + st.rng.uniform(-0.9, 0.9),
                         r * math.sin(a) + st.rng.uniform(-0.9, 0.9), a + math.pi * 0.5)

    # 低地（中核）は開けている: 遮蔽を置かない。瓦礫だけ散らす
    for i in range(60):
        a = st.rng.uniform(0, math.pi * 2)
        r = st.rng.uniform(1.5, PL_OUT_R[1] - 2.0)
        st.try_place("MOD_rubble", r * math.cos(a), r * math.sin(a),
                     st.rng.uniform(0, math.pi * 2), blocks=False, clearance=0.0)
    return st


# --------------------------------------------------------------------------- #

src = load_sources()
stages = {}
for builder in (build_factory, build_plains):
    st = builder(src)
    m = st.measure()
    m["warps"] = st.warp_flatness()
    m["all_warps_flat"] = all(w["flat"] for w in m["warps"])
    counts = {}
    for p in st.placed:
        counts[p["key"]] = counts.get(p["key"], 0) + 1
    m["instances_by_key"] = counts
    # 🔴 silent cap 禁止: 落としたものを必ず出す。必須のものが落ちていたら不合格。
    req_lost = [r for r in st.rejected if r["required"]]
    m["required_rejected"] = req_lost
    m["no_required_loss"] = not req_lost
    m["optional_rejected_count"] = len(st.rejected) - len(req_lost)
    stages[st.key] = m

result = {
    "seed": SEED,
    "source_dims": {k: v["dims"] for k, v in src.items()},
    "source_tris": {k: v["tris"] for k, v in src.items()},
    "constants": {
        "hover_height": HOVER_HEIGHT,
        "sweep_worst": SWEEP_WORST,
        "min_gap_enforced": MIN_GAP,
        "ramp_step": RAMP_STEP,
        "tile_pitch": TILE,
        "stage_budget": STAGE_BUDGET,
    },
    "stages": stages,
    "all_pass": all(
        s["clears_worst_sweep"] and s["all_steps_traversable"]
        and s["within_stage_budget"] and s["all_warps_flat"] and s["no_required_loss"]
        for s in stages.values()
    ),
}
