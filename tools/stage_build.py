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

    # 中間層: 柱と配管の**クラスタ**で射線を切る（docs/09 §5.1）
    # 塊の中は密（通り抜け不可）、塊どうしは 2.40m 以上のレーンで隔てる。
    # 🔴 リングごとに方位を半ピッチずらす = レーンが放射状に一直線に通らない。
    for ring_i, (r_c, count) in enumerate(((13.5, 7), (17.5, 9), (20.5, 8))):
        for i in range(count):
            a = math.pi * 2 * (i + 0.5 * (ring_i % 2)) / count + 0.21 * ring_i
            cx, cy = r_c * math.cos(a), r_c * math.sin(a)
            n = st.rng.randint(*CLUSTER_N)
            keys = ["MOD_pillar" if (i + k) % 3 else "MOD_pipe" for k in range(n)]
            st.place_cluster(cx, cy, keys, spread=1.7)

    # 外周: 遮蔽が多い（弱い機体が隠れて回復できる / R-6）。ここもクラスタで置く。
    for ring_i, (r_c, count) in enumerate(((FACT_MID_R + 3.0, 10),
                                           (FACT_MID_R + 6.5, 12),
                                           (FACT_R - 2.0, 11))):
        for i in range(count):
            a = math.pi * 2 * (i + 0.5 * (ring_i % 2)) / count + 0.17 * ring_i
            cx, cy = r_c * math.cos(a), r_c * math.sin(a)
            n = st.rng.randint(*CLUSTER_N)
            st.place_cluster(cx, cy, ["MOD_cover_block"] * n, spread=1.5)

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

    # 中段: CRYS_L の**群生**を landmark 兼遮蔽に（既存 glb 流用・新規 geometry なし）
    # 荒野なので「林立」= まさに塊。均等に散らすと射線が切れない（docs/09 §5.1）。
    for ring_i, (r_c, count) in enumerate(((PL_MID_R[0] + 1.9, 8), (PL_MID_R[1] - 1.9, 7))):
        for i in range(count):
            a = math.pi * 2 * (i + 0.5 * (ring_i % 2)) / count + 0.19 * ring_i
            n = st.rng.randint(*CLUSTER_N)
            st.place_cluster(r_c * math.cos(a), r_c * math.sin(a), ["CRYS_L"] * n, spread=1.35)

    # 高台（外周相当）: 遮蔽が多い
    for ring_i, (r_c, count) in enumerate(((PL_OUT_R[0] + 1.9, 11), (PL_OUT_R[1] - 1.9, 12))):
        for i in range(count):
            a = math.pi * 2 * (i + 0.5 * (ring_i % 2)) / count + 0.15 * ring_i
            n = st.rng.randint(*CLUSTER_N)
            st.place_cluster(r_c * math.cos(a), r_c * math.sin(a),
                             ["MOD_cover_block"] * n, spread=1.5)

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
        s["lane_clears_worst_sweep"] and s["all_steps_traversable"]
        and s["within_stage_budget"] and s["all_warps_flat"] and s["no_required_loss"]
        for s in stages.values()
    ),
}
