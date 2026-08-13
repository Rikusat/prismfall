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
MIN_GAP = 2.40               # **クラスタ間**の最小すき間 = レーン幅。SWEEP_WORST に 11.7% の余裕
INTRA_GAP = 0.30             # クラスタ**内部**。密でよい（通り抜けられなくてよい / docs/09 §5.1）
CLUSTER_N = (3, 5)           # 1クラスタあたりの障害物数
TILE = 2.00                  # 床タイルのピッチ
RAMP_STEP = 0.125            # ランプ1タイルあたりの上げ幅（< HOVER_HEIGHT）
STAGE_BUDGET = 250000        # docs/05 §8.3（v0.9.2 改訂。旧 150,000 は直径 60 m 時代の値）

# --- すり鉢ドームのアリーナ寸法（v0.9.2 / Ric 確定）------------------------- #
# ドーム底面直径 120 m に両ステージを合わせる。有効プレイ領域は直径 100 m。
DOME_BASE_D = 120.0          # MOD_dome_shell の底面直径（スケール 1.0 で使う）
ARENA_R = 50.0               # 有効プレイ領域の半径（直径 100 m）。外周とドーム内壁の間に余白
#
# 🔴 傾斜の上限はタイルピッチと hover_height で決まる（設計判断ではなく制約）:
#     angle = atan(RAMP_STEP / TILE)。RAMP_STEP <= hover_height(0.15) でないと段が「壁」になる。
#     TILE=2.0 のとき **最大 atan(0.15/2.0) = 4.29°**。docs/10 の 3〜8° の上側は到達できない。
#     RAMP_STEP=0.14 → **4.00°**（hover 0.15 に 7% の余裕を残す）
SLOPE_STEP = 0.14
#
# 半径の帯（すべて 3層構造 docs/09 §1 に対応）
BOWL = [
    ("CORE",   0.0,  14.0, "flat",  2),   # 中核: 低い・開けている（粗いタイルで可）
    ("SLOPE1", 14.0, 24.0, "slope", 1),   # 傾斜帯（2 m タイル。角度を保つため粗くしない）
    ("MID",    24.0, 34.0, "flat",  2),   # 中間: 主戦場（4 m タイルで粗く）
    ("SLOPE2", 34.0, 42.0, "slope", 1),
    ("OUTER",  42.0, ARENA_R, "flat", 2), # 外周: 高い・遮蔽多い
]

SRC = {
    "MOD_floor_tile": "stages/MOD_floor_tile.glb",
    "MOD_pillar": "stages/MOD_pillar.glb",
    "MOD_pipe": "stages/MOD_pipe.glb",
    "MOD_rubble": "stages/MOD_rubble.glb",
    "MOD_cover_block": "stages/MOD_cover_block.glb",
    "MOD_dome_shell": "stages/MOD_dome_shell.glb",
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
        self.clusters = []       # 塊の記録（docs/09 §5.1）
        self.cluster_seq = 0

        name = "PF_" + key
        old = bpy.data.collections.get(name)
        if old:
            for o in list(old.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(old)
        self.coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(self.coll)

    # -- 低レベル配置 --------------------------------------------------------
    def _spawn(self, key, loc, rz=0.0, scale=1.0):
        s = self.src[key]
        obj = bpy.data.objects.new(f"{self.key}_{key}_{len(self.placed):04d}", s["mesh"])
        obj.location = loc
        obj.rotation_euler = (0.0, 0.0, rz)
        if scale != 1.0:
            # 床タイルは**水平方向だけ**拡大する。厚み(Z)を拡大すると段差になる。
            obj.scale = (scale, scale, 1.0)
        self.coll.objects.link(obj)
        self.placed.append({"key": key, "loc": loc, "rz": rz, "tris": s["tris"], "scale": scale})
        return obj

    def _rot_half(self, key, rz):
        hx, hy = self.src[key]["half"]
        c, s = abs(math.cos(rz)), abs(math.sin(rz))
        return hx * c + hy * s, hx * s + hy * c

    def _gap_to_placed(self, x, y, hx, hy, cid):
        """(他クラスタとの最小すき間, 同一クラスタ内の最小すき間) を返す。

        クラスタ内は密でよく、クラスタ間だけがレーン幅を決める（docs/09 §5.1）。
        """
        inter, intra = 1e9, 1e9
        for (ox, oy, ohx, ohy, _b, ocid) in self.obstacles:
            dx = max(0.0, abs(x - ox) - (hx + ohx))
            dy = max(0.0, abs(y - oy) - (hy + ohy))
            g = math.hypot(dx, dy)
            if cid is not None and ocid == cid:
                intra = min(intra, g)
            else:
                inter = min(inter, g)
        return inter, intra

    def try_place(self, key, x, y, rz=0.0, blocks=True, clearance=MIN_GAP, required=False, cluster=None):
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
        inter, intra = self._gap_to_placed(x, y, hx, hy, cluster)
        if inter < clearance or intra < INTRA_GAP:
            self.rejected.append({"key": key, "at": [round(x, 2), round(y, 2)],
                                  "reason": f"inter {inter:.2f}<{clearance} or intra {intra:.2f}<{INTRA_GAP}",
                                  "required": required})
            return None
        self.obstacles.append((x, y, hx, hy, blocks, cluster))
        obj = self._spawn(key, (x, y, z), rz)
        # クラスタ ID を glTF extras に載せる。検査側が「レーン幅(クラスタ間)」と
        # 「クラスタ内部の詰まり」を区別できるようにするため（docs/09 §5.1）。
        obj["cluster"] = -1 if cluster is None else cluster
        obj["blocks"] = bool(blocks)
        return obj

    def place_cluster(self, cx, cy, keys, spread=1.5):
        """障害物を1つの塊として置く（docs/09 §5.1）。塊の中は密、塊どうしはレーンで隔てる。"""
        cid = self.cluster_seq
        self.cluster_seq += 1
        placed = 0
        phase = self.rng.uniform(0, math.pi * 2)
        for i, key in enumerate(keys):
            a = phase + math.pi * 2 * i / max(1, len(keys))
            r = spread * (0.55 + 0.45 * self.rng.random())
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            rot = math.atan2(y - cy, x - cx) + math.pi * 0.5
            if self.try_place(key, x, y, rot, cluster=cid):
                placed += 1
        if placed:
            self.clusters.append({"at": [round(cx, 2), round(cy, 2)], "n": placed})
        return placed

    # -- 床 ------------------------------------------------------------------
    def lay_tile(self, ix, iy, z):
        if (ix, iy) in self.floor:
            return
        self.floor[(ix, iy)] = z
        self._spawn("MOD_floor_tile", (ix * TILE, iy * TILE, z))

    def lay_tile_coarse(self, ix, iy, z, band=None):
        """2x2 の細セルを **1枚の 4 m タイル**で覆う（外周ほど粗くてよい / Ric 指示）。

        高さの記録は**細グリッド(2 m)のまま**にして、`floor_z()` の解像度を落とさない。
        タイル数だけが 1/4 になる ＝ 予算対策。⚠ 傾斜帯には使わない
        （4 m ピッチだと同じ Δz でも角度が半分になり 3° を割る）。
        """
        if any((ix + dx, iy + dy) in self.floor for dx in (0, 1) for dy in (0, 1)):
            return False
        if band is not None:
            # 🔴 帯の境界をまたぐ粗いタイルを置かない。またぐと隣の傾斜帯のセルまで
            #    同じ z で塗ってしまい、**2段ぶん(0.28 m)の段差＝壁**ができる。
            #    実際にこれで max_adjacent_step が 0.28 になり検査が落ちた。
            r0, r1 = band
            for dx in (0, 1):
                for dy in (0, 1):
                    rr = math.hypot((ix + dx) * TILE, (iy + dy) * TILE)
                    if not (r0 <= rr < r1) or rr > ARENA_R:
                        return False
        for dx in (0, 1):
            for dy in (0, 1):
                self.floor[(ix + dx, iy + dy)] = z
        self._spawn("MOD_floor_tile",
                    ((ix + 0.5) * TILE, (iy + 0.5) * TILE, z), scale=2.0)
        return True

    def lay_bowl(self):
        """すり鉢を敷く。**リングごとに平坦テラス + 短い傾斜帯**（Ric 確定 / docs/10 I-2）。

        タイルを傾けない。傾斜帯は Δz = SLOPE_STEP ずつ上がる階段で、
        1段が hover_height 未満なので**なめらかに通過できる**。
        戻り値は各帯の実測（テラスの z / 傾斜角）。
        """
        n = int(ARENA_R / TILE) + 2
        z_at = {}                      # 帯名 -> 代表 z
        z = 0.0
        for name, r0, r1, kind, coarse in BOWL:
            z_at[name] = z
            if kind == "slope":
                z += SLOPE_STEP * round((r1 - r0) / TILE)
        z = 0.0
        for name, r0, r1, kind, coarse in BOWL:
            step = 1 if coarse == 1 else 2
            lo = -(n // step) * step - step
            for ix in range(lo, n + step, step):
                for iy in range(lo, n + step, step):
                    if coarse == 1:
                        x, y = ix * TILE, iy * TILE
                    else:
                        x, y = (ix + 0.5) * TILE, (iy + 0.5) * TILE
                    r = math.hypot(x, y)
                    if not (r0 <= r < r1) or r > ARENA_R:
                        continue
                    if kind == "slope":
                        zz = z + SLOPE_STEP * round((r - r0) / TILE)
                        self.lay_tile(ix, iy, round(zz, 4))
                    elif coarse == 1:
                        self.lay_tile(ix, iy, round(z, 4))
                    else:
                        # 粗いタイルで覆えないところ（帯の縁）は細かいタイルで埋める。
                        # 埋めないと床に穴が空く。
                        if not self.lay_tile_coarse(ix, iy, round(z, 4), band=(r0, r1)):
                            for dx in (0, 1):
                                for dy in (0, 1):
                                    rr = math.hypot((ix + dx) * TILE, (iy + dy) * TILE)
                                    if r0 <= rr < r1 and rr <= ARENA_R:
                                        self.lay_tile(ix + dx, iy + dy, round(z, 4))
            if kind == "slope":
                z += SLOPE_STEP * round((r1 - r0) / TILE)
        self.bowl_z = z_at
        return z_at

    def place_dome(self):
        """天蓋を被せる。スケール 1.0（底面直径 120 m を素のまま使う / Ric 確定）。"""
        obj = self._spawn("MOD_dome_shell", (0.0, 0.0, self.floor.get((0, 0), 0.0)))
        self.obstacles.append((0.0, 0.0, 0.0, 0.0, False, None))  # 遮蔽ではない
        return obj

    def terrace_report(self):
        """テラスの平坦性と傾斜角を**実測**する（報告項目）。"""
        out = []
        for name, r0, r1, kind, coarse in BOWL:
            zs = [z for (ix, iy), z in self.floor.items()
                  if r0 <= math.hypot(ix * TILE, iy * TILE) < r1]
            if not zs:
                continue
            row = {"band": name, "r": [r0, r1], "kind": kind,
                   "levels": sorted(set(round(v, 4) for v in zs)), "tiles": len(zs)}
            if kind == "flat":
                row["is_flat"] = len(row["levels"]) == 1
            else:
                row["step_m"] = SLOPE_STEP
                row["angle_deg"] = round(math.degrees(math.atan2(SLOPE_STEP, TILE)), 3)
                row["traversable"] = SLOPE_STEP < HOVER_HEIGHT
            out.append(row)
        return out

    def floor_z(self, x, y):
        return self.floor.get((int(round(x / TILE)), int(round(y / TILE))))

    # -- 計測（報告項目 1/2/3/4） -------------------------------------------
    def measure(self):
        blocking = [o for o in self.obstacles if o[4]]
        # レーン幅 = **異なるクラスタ**に属する障害物どうしの最小距離。
        # クラスタ内部のすき間は意図的に狭いので合否に混ぜない（docs/09 §5.1 / A-4.3 の教訓）。
        narrowest, pair, intra_min = None, None, None
        for i in range(len(blocking)):
            xi, yi, hxi, hyi, _, ci = blocking[i]
            for j in range(i + 1, len(blocking)):
                xj, yj, hxj, hyj, _, cj = blocking[j]
                dx = max(0.0, abs(xi - xj) - (hxi + hxj))
                dy = max(0.0, abs(yi - yj) - (hyi + hyj))
                g = math.hypot(dx, dy)
                if ci is not None and ci == cj:
                    if intra_min is None or g < intra_min:
                        intra_min = g
                elif narrowest is None or g < narrowest:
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
            "lane_width_m": None if narrowest is None else round(narrowest, 4),
            "intra_cluster_min_m": None if intra_min is None else round(intra_min, 4),
            "clusters": len(self.clusters),
            "longest_sight_line_m": round(self.longest_sight_line(), 2),
            "narrowest_pair": pair,
            "lane_clears_worst_sweep": (narrowest is not None and narrowest >= SWEEP_WORST),
            "max_adjacent_step_m": round(max_step, 4),
            "all_steps_traversable": max_step < HOVER_HEIGHT,
            "distinct_floor_levels": tiers,
            "elevation_span_m": round(max(tiers) - min(tiers), 4) if tiers else 0.0,
            "tiles": len(self.floor),
            "instances": len(self.placed),
            "total_tris": tris,
            "within_stage_budget": tris <= STAGE_BUDGET,
        }

    def longest_sight_line(self, step=0.5, angles=18, offsets=41):
        """障害物に遮られない**直線の最長長さ**を実測する（docs/09 §5.1）。

        長い直線はビームの射線になり ARTILLERY が一方的に強くなる。
        レーンを曲げられているかを、主張ではなく数字で確かめるための指標。
        アリーナ全体を覆う平行線束を各方位で走査し、床がある区間のうち
        障害物に当たらずに連続した最長区間を返す。
        """
        blocking = [o for o in self.obstacles if o[4]]
        if not blocking or not self.floor:
            return 0.0
        # 粗いグリッドに入れて走査を軽くする
        cell = 4.0
        grid = {}
        for (x, y, hx, hy, _b, _c) in blocking:
            for gx in range(int((x - hx) // cell), int((x + hx) // cell) + 1):
                for gy in range(int((y - hy) // cell), int((y + hy) // cell) + 1):
                    grid.setdefault((gx, gy), []).append((x, y, hx, hy))
        xs = [ix * TILE for (ix, _iy) in self.floor]
        ys = [iy * TILE for (_ix, iy) in self.floor]
        R = max(max(map(abs, xs)), max(map(abs, ys))) + TILE

        def blocked(px, py):
            for (ox, oy, ohx, ohy) in grid.get((int(px // cell), int(py // cell)), ()):
                if abs(px - ox) <= ohx and abs(py - oy) <= ohy:
                    return True
            return False

        longest = 0.0
        for ai in range(angles):
            a = math.pi * ai / angles
            ca, sa = math.cos(a), math.sin(a)
            for oi in range(offsets):
                off = -R + 2 * R * oi / (offsets - 1)
                run = 0.0
                t = -R
                while t <= R:
                    px = ca * t - sa * off
                    py = sa * t + ca * off
                    if self.floor_z(px, py) is None or blocked(px, py):
                        run = 0.0
                    else:
                        run += step
                        if run > longest:
                            longest = run
                    t += step
        return longest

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


# --- 共通: すり鉢アリーナ ---------------------------------------------------- #
# v0.9.2: 両ステージともドーム底面直径 120 m / 有効プレイ領域 直径 100 m に統一する。
# 3層構造（docs/09 §1）は BOWL の帯にそのまま対応する:
#     CORE=中核（低い・開けている） / MID=中間（主戦場） / OUTER=外周（高い・遮蔽多い）

def _ring_clusters(st, r_c, count, keys_for, spread, phase=0.0, jitter=2.2):
    """半径 r_c のリング上にクラスタを count 個置く。

    🔴 **半径にジッタを入れる**のが要点。きれいな同心リングにすると、
    リングとリングの間に**周方向の直線レーン**が残り、そこが長い射線になる
    （実測: 障害物を 203→253 に増やしても最長見通しが 77→80.5 m と下がらなかった。
    増やす方向ではなく、**レーンの直線性を壊す**方向が正しい）。
    方位のずらし（phase）だけでは放射方向の直線しか崩せない。
    """
    for i in range(count):
        a = math.pi * 2 * (i + phase) / count
        r = r_c + st.rng.uniform(-jitter, jitter)
        cx, cy = r * math.cos(a), r * math.sin(a)
        n = st.rng.randint(*CLUSTER_N)
        st.place_cluster(cx, cy, keys_for(i, n), spread=spread)


def _scatter_rubble(st, n, r_lo, r_hi):
    for i in range(n):
        a = st.rng.uniform(0, math.pi * 2)
        r = st.rng.uniform(r_lo, r_hi)
        st.try_place("MOD_rubble", r * math.cos(a), r * math.sin(a),
                     st.rng.uniform(0, math.pi * 2), blocks=False, clearance=0.0)


def build_factory(src):
    """人工構造物・中央 objective 型。すり鉢の底が中核。"""
    st = Stage("STAGE_CRYSTAL_FACTORY", src)
    st.lay_bowl()

    # ワープ（**平坦テラスの上だけ**。傾斜帯には置かない / docs/09 §2.2）
    z = st.bowl_z
    mid_r, out_r = 29.0, 46.0
    warps = [("WARP_gate_bi", mid_r, a) for a in (0.35, 2.44, 4.54)]
    warps += [("WARP_gate_one", out_r, -1.0), ("WARP_gate_one", 6.0, 2.4)]
    warps += [("WARP_gate_rand", mid_r, 1.1), ("WARP_gate_rand", mid_r, 3.9)]
    for key, r, a in warps:
        st.try_place(key, r * math.cos(a), r * math.sin(a), a + math.pi * 0.5,
                     blocks=False, clearance=3.2, required=True)

    # 🔴 傾斜帯にも障害物を置く。ここを空けると中核を貫く長い直線が残る
    #    （最初の実測で 91.5 m。CORE は開けたままにするので、その前後で切るしかない）。
    for k, (r_c, cnt) in enumerate(((15.5, 9), (18.0, 11), (20.5, 12), (23.0, 13))):
        _ring_clusters(st, r_c, cnt,
                       lambda i, n: ["MOD_pillar"] * n,
                       1.5, phase=0.5 * (k % 2) + 0.13 * k)

    # 中間テラス: 柱と配管のクラスタで射線を切る
    for k, (r_c, cnt) in enumerate(((25.0, 14), (27.5, 15), (30.0, 16), (32.5, 16))):
        _ring_clusters(st, r_c, cnt,
                       lambda i, n: ["MOD_pillar" if (i + q) % 3 else "MOD_pipe" for q in range(n)],
                       1.7, phase=0.5 * (k % 2) + 0.11 * k)

    for k, (r_c, cnt) in enumerate(((34.8, 17), (37.2, 18), (39.6, 19), (41.8, 19))):
        _ring_clusters(st, r_c, cnt, lambda i, n: ["MOD_cover_block"] * n,
                       1.5, phase=0.5 * (k % 2) + 0.07 * k)

    # 外周テラス: 遮蔽が多い（R-6 の回復地帯）
    for k, (r_c, cnt) in enumerate(((43.5, 20), (46.0, 21), (48.5, 20))):
        _ring_clusters(st, r_c, cnt, lambda i, n: ["MOD_cover_block"] * n,
                       1.5, phase=0.5 * (k % 2) + 0.09 * k)

    _scatter_rubble(st, 45, 5.0, ARENA_R - 1.5)
    st.place_dome()
    return st


def build_plains(src):
    """自然地形。すり鉢は同じ。中間テラスの遮蔽を CRYS_L の群生が担う。"""
    st = Stage("STAGE_SHATTERED_PLAINS", src)
    st.lay_bowl()

    mid_r, out_r = 29.0, 46.0
    warps = [("WARP_gate_bi", mid_r, 0.9), ("WARP_gate_bi", mid_r, 4.0)]
    warps += [("WARP_gate_one", out_r, 3.1), ("WARP_gate_one", 6.5, 0.2)]
    warps += [("WARP_gate_rand", mid_r, 2.5)]
    for key, r, a in warps:
        st.try_place(key, r * math.cos(a), r * math.sin(a), a + math.pi * 0.5,
                     blocks=False, clearance=3.2, required=True)

    # 🔴 傾斜帯にも障害物（中核を貫く直線を切るため）
    for k, (r_c, cnt) in enumerate(((16.5, 8), (20.0, 10), (22.5, 11))):
        _ring_clusters(st, r_c, cnt, lambda i, n: ["MOD_cover_block"] * n,
                       1.5, phase=0.5 * (k % 2) + 0.13 * k)

    # 中間テラス: CRYS_L の群生（既存 glb 流用・新規 geometry なし）
    # ⚠ CRYS_L は 1,010 tris と重い。群生を絞らないと 150,000 を超える
    #    （最初の実測で 159,602 tris・43体）。塊の数を減らして密度で見せる。
    for k, (r_c, cnt) in enumerate(((27.0, 6), (32.0, 7))):
        _ring_clusters(st, r_c, cnt, lambda i, n: ["CRYS_L"] * n,
                       1.35, phase=0.5 * (k % 2) + 0.13 * k)
    for k, (r_c, cnt) in enumerate(((25.0, 12), (28.5, 13), (32.0, 13))):
        _ring_clusters(st, r_c, cnt, lambda i, n: ["MOD_cover_block"] * n,
                       1.5, phase=0.5 * (k % 2) + 0.17 * k)

    for k, (r_c, cnt) in enumerate(((35.2, 15), (38.5, 16), (41.5, 16))):
        _ring_clusters(st, r_c, cnt, lambda i, n: ["MOD_cover_block"] * n,
                       1.5, phase=0.5 * (k % 2) + 0.07 * k)

    # 外周テラス（高台相当）: 遮蔽
    for k, (r_c, cnt) in enumerate(((43.8, 17), (46.8, 18), (49.0, 16))):
        _ring_clusters(st, r_c, cnt, lambda i, n: ["MOD_cover_block"] * n,
                       1.5, phase=0.5 * (k % 2) + 0.1 * k)

    _scatter_rubble(st, 35, 4.0, ARENA_R - 1.5)
    st.place_dome()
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
    m["terraces"] = st.terrace_report()
    m["bowl_levels"] = st.bowl_z
    m["all_terraces_flat"] = all(t.get("is_flat", True) for t in m["terraces"])
    m["all_slopes_in_range"] = all(3.0 <= t["angle_deg"] <= 4.3 and t["traversable"]
                                   for t in m["terraces"] if t["kind"] == "slope")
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
        s["lane_clears_worst_sweep"] and s["all_steps_traversable"]
        and s["within_stage_budget"] and s["all_warps_flat"] and s["no_required_loss"]
        and s["all_terraces_flat"] and s["all_slopes_in_range"]
        for s in stages.values()
    ),
}
