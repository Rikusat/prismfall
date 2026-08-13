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
import sys

import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"

# レーンの形は tools/stage_lanes.py が**単一真実源**（bpy 非依存なので Blender 内でも読める）。
# ここにレーンの角度・半径を書き写さない（書き写した瞬間に二重定義になる / HANDOFF §6.7-1）。
if os.path.join(REPO, "tools") not in sys.path:
    sys.path.insert(0, os.path.join(REPO, "tools"))
import stage_lanes as SL          # noqa: E402
# 🔴 Blender は一度きりのプロセスなので `import` はモジュールキャッシュを返す。
#    stage_lanes を編集しても**再読込しないと古いレーンで組み上がる**（実際に発生し、
#    SWIRL と符号配列を変えたのに旧値の門方位が報告された）。毎回明示的に再読込する。
import importlib                    # noqa: E402
importlib.reload(SL)
SRC_COLLECTION = "PF_STAGE_SRC"
SEED = 20260813

# --- 確定値（他アセットからの引用） ----------------------------------------- #
HOVER_HEIGHT = 0.15          # docs/02 §1c.4（Ric 確定）
SWEEP_WORST = 2.1476         # GM_COREDRILL + L4（docs/05 A-5.1）= 通路の最低要件
MIN_GAP = 2.40               # **クラスタ間**の最小すき間 = レーン幅。SWEEP_WORST に 11.7% の余裕
INTRA_GAP = 0.30             # クラスタ**内部**。密でよい（通り抜けられなくてよい / docs/09 §5.1）
CLUSTER_N = (3, 5)           # 1クラスタあたりの障害物数

# 🔴 **高さが hover_height 未満のモジュールは遮蔽にならない**（v0.9.6 / 実測で発覚）。
#    `MOD_rubble` は**高さ 0.080 m** で hover_height 0.15 を下回る＝機体は浮いて素通りする。
#    移動も止めないし、ビームの射線も切らない。**装飾であって遮蔽ではない。**
#    旧実装は `try_place` の `blocks` 既定値が True だったため、瓦礫 147 個を
#    「遮蔽」として数えており、`longest_sight_line` が **67.5 m と過少報告**されていた
#    （出荷 glb からの独立再計算では **79.0 m**）。FACTORY は瓦礫ゼロなので一致し、
#    **PLAINS だけがズレた**ことで発覚した。★ここを集合で持ち、置く側で書き忘れられないようにする。
PASSABLE_MODULES = {"MOD_rubble"}
TILE = 2.00                  # 床タイルのピッチ
RAMP_STEP = 0.125            # ランプ1タイルあたりの上げ幅（< HOVER_HEIGHT）
STAGE_BUDGET = 250000        # docs/05 §8.3（v0.9.2 改訂。旧 150,000 は直径 60 m 時代の値）

# 🔴 最長見通しの合否基準（docs/09 §5.1 / §5.1a・**v0.9.6 で 48→75 に改訂**）。
#    40 → 48 → 75 と3段階で改訂した。40 と 48 は**目標値の側が幾何を無視していた**（Ric 明言）:
#      40 … 中核 28 ＋ 縁 6×2 = 40 ちょうど＝余裕ゼロの理論値
#      48 … 中核を貫く線は**構造的に消せない**（案A・案B とも原理的に無効と実測で確定）
#      75 … アリーナ直径 100 m の 75%。端から端は依然断てるのでビームは無制限にならない
#    中核を潰して数値を作らない（docs/09 §1.1 の役割分化が優先）。
SIGHT_LINE_MAX = 75.0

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
    "MOD_floor_tile_4m": "stages/MOD_floor_tile_4m.glb",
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
        self.footings = []       # ワープ足元に張ったタイルの記録
        self._obidx = {}         # 障害物の空間ハッシュ（密充填で O(n^2) を避ける）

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

    # 障害物の空間ハッシュ。レーングラフ方式は**レーン外を密に詰める**ので個数が桁違いに増え
    # （旧: 数百 → 新: 数千）、全数走査の O(n^2) では現実的な時間で終わらない。
    _BUCKET = 4.0

    def _bucket_add(self, i, x, y, hx, hy):
        b = self._BUCKET
        for gx in range(int(math.floor((x - hx) / b)), int(math.floor((x + hx) / b)) + 1):
            for gy in range(int(math.floor((y - hy) / b)), int(math.floor((y + hy) / b)) + 1):
                self._obidx.setdefault((gx, gy), []).append(i)

    def _nearby(self, x, y, hx, hy, reach):
        b = self._BUCKET
        lo_x = int(math.floor((x - hx - reach) / b))
        hi_x = int(math.floor((x + hx + reach) / b))
        lo_y = int(math.floor((y - hy - reach) / b))
        hi_y = int(math.floor((y + hy + reach) / b))
        seen = set()
        for gx in range(lo_x, hi_x + 1):
            for gy in range(lo_y, hi_y + 1):
                for i in self._obidx.get((gx, gy), ()):
                    if i not in seen:
                        seen.add(i)
                        yield self.obstacles[i]

    def _gap_to_placed(self, x, y, hx, hy, cid, reach=None):
        """(他クラスタとの最小すき間, 同一クラスタ内の最小すき間) を返す。

        クラスタ内は密でよく、クラスタ間だけがレーン幅を決める（docs/09 §5.1）。
        ★近傍バケットだけを見る。`reach` より遠い障害物は最小値に影響しないので、
          「見なかったこと」にはならない（打ち切りではなく**存在しないことの証明**）。
        """
        inter, intra = 1e9, 1e9
        reach = MIN_GAP * 1.5 if reach is None else reach
        for (ox, oy, ohx, ohy, _b, ocid) in self._nearby(x, y, hx, hy, reach):
            dx = max(0.0, abs(x - ox) - (hx + ohx))
            dy = max(0.0, abs(y - oy) - (hy + ohy))
            g = math.hypot(dx, dy)
            if cid is not None and ocid == cid:
                intra = min(intra, g)
            else:
                inter = min(inter, g)
        return inter, intra

    def try_place(self, key, x, y, rz=0.0, blocks=None, clearance=MIN_GAP, required=False, cluster=None):
        """すき間が足りなければ**置かない**。これで最狭通路幅を設計段階で保証する。

        `required=True` のものが落ちたら **result に必ず出す**。
        ワープのように「1個でも欠けたら設計が成立しない」ものを黙って捨てないため
        （実際に一方通行ゲートの入口が静かに落ちて、出口だけの片道が成立しない状態になった）。
        """
        # 🔴 既定を **キーから解決**する（v0.9.6）。`blocks=None` のまま `bool(None)` を
        #    通すと**全障害物が非遮蔽**になり、`_blocker_grid` が空 → 連結性・レーン幅・
        #    被覆・見通しが**そろって「合格」になる**（見通しは 0.0 m と出る）。
        #    silent cap ではなく **silent pass**＝より危険な壊れ方なので、ここで必ず潰す。
        if blocks is None:
            blocks = key not in PASSABLE_MODULES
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
        self._bucket_add(len(self.obstacles), x, y, hx, hy)
        self.obstacles.append((x, y, hx, hy, blocks, cluster))
        obj = self._spawn(key, (x, y, z), rz)
        # クラスタ ID を glTF extras に載せる。検査側が「レーン幅(クラスタ間)」と
        # 「クラスタ内部の詰まり」を区別できるようにするため（docs/09 §5.1）。
        obj["cluster"] = -1 if cluster is None else cluster
        obj["blocks"] = bool(blocks)
        return obj

    def place_decor(self, key, x, y, rz=0.0):
        """🔴 **装飾**を置く（v0.9.6）。`self.obstacles` に登録しない。

        `PASSABLE_MODULES` は高さが `hover_height` 未満で、移動も射線も止めない。
        よって**クリアランスを消費させてはいけない**: 登録すると `_gap_to_placed` の
        `inter` を押し上げ、**本物の遮蔽が置けなくなる場所を装飾が占拠する**。
        実際これが PLAINS の外周充填の約半分を装飾で埋め、見通しを 79.0 m にしていた。
        レーン上に乗ってもよい（素通りできるので通行を妨げない）。
        """
        if self.floor_z(x, y) is None:
            return None
        obj = self._spawn(key, (x, y, self.floor_z(x, y)), rz)
        obj["cluster"] = -1
        obj["blocks"] = False
        return obj

    def scatter_decor(self, key, bands, pitch=3.6, jitter=0.6):
        """装飾を帯ごとに散らす。**遮蔽の配置が終わったあとに呼ぶ**（占拠しないので順序は自由だが、
        意図を明示するため後段に置く）。bands: [(r0, r1, density)]"""
        n = 0
        for (r0, r1, dens) in bands:
            step = pitch / max(1e-6, dens)
            k = int(math.ceil(r1 / step)) + 2
            for ix in range(-k, k + 1):
                for iy in range(-k, k + 1):
                    x = ix * step + (step * 0.5 if iy % 2 else 0.0) + self.rng.uniform(-jitter, jitter)
                    y = iy * step * 0.866 + self.rng.uniform(-jitter, jitter)
                    r = math.hypot(x, y)
                    if not (r0 <= r < r1) or r > ARENA_R - 1.0:
                        continue
                    if self.place_decor(key, x, y, self.rng.uniform(0, math.pi * 2)):
                        n += 1
        return n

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
        # 🔴 専用の 4 m モジュールを使う。2 m タイルを scale=2 で伸ばすと**同じ面積に 84 tris**
        #    かかり、床だけで予算の半分を食う（実測 1,202 枚 = 100,968 tris = 全体の 51%）。
        #    MOD_floor_tile_4m は 086c12a で追加済みだったのに**配線されていなかった**。
        self._spawn("MOD_floor_tile_4m", ((ix + 0.5) * TILE, (iy + 0.5) * TILE, z))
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

    def fill_floor_holes(self):
        """🔴 lay_bowl が帯の境界に残す**床の穴**を後段で埋める（Ric 裁定 A・2026-08-13）。

        `lay_bowl` 自体は触らない（テラス・傾斜・段差の検証をやり直さないため）。
        穴は「レーン脇に床が無い＝実効レーン幅が足りない」および
        「ゲート足元のタイル欠損＝all_warps_flat NG」として実測で現れていた。
        ★埋めた枚数を必ず返す。0 なら穴は無い / 多いなら lay_bowl 側の欠陥が深い
          （将来 B=根治 を判断するための材料 / docs/05 の【既知の欠陥】参照）。
        """
        n = int(ARENA_R / TILE) + 2
        added = 0
        for ix in range(-n, n + 1):
            for iy in range(-n, n + 1):
                if (ix, iy) in self.floor:
                    continue
                r = math.hypot(ix * TILE, iy * TILE)
                if r > ARENA_R:
                    continue
                for name, r0, r1, kind, _coarse in BOWL:
                    if r0 <= r < r1:
                        z = self.bowl_z[name]
                        if kind == "slope":
                            z += SLOPE_STEP * round((r - r0) / TILE)
                        self.lay_tile(ix, iy, round(z, 4))
                        added += 1
                        break
        self.holes_filled = added
        return added

    def rim_coverage(self, r0=SL.R_CORE, r1=20.0):
        """縁の帯の被覆率を実測する（目標 80% 以上 / Ric 指示）。

        レーンは通すべき空きなので、**レーン以外の面積に対する**被覆率を出す。
        """
        field = SL.lane_field()
        g = SL.GRID
        n = int(math.ceil(r1 / g))
        tot = lane = occ = 0
        bg, cell = self._blocker_grid()
        for ix in range(-n, n + 1):
            x = (ix + 0.5) * g
            for iy in range(-n, n + 1):
                y = (iy + 0.5) * g
                r = math.hypot(x, y)
                if not (r0 <= r < r1):
                    continue
                tot += 1
                if field.is_lane(x, y):
                    lane += 1
                elif self._is_blocked(x, y, bg, cell):
                    occ += 1
        fillable = tot - lane
        return {"band": [r0, r1], "cells": tot, "lane_cells": lane,
                "blocked_cells": occ, "fillable_cells": fillable,
                "coverage_pct": round(100.0 * occ / max(1, fillable), 1)}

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

    # -- ワープ設置面の保証（🔴 黙って落とさない / HANDOFF §6.7-4） -----------
    def ensure_footing(self, cx, cy, radius=1.8):
        """ゲート足元の床タイルを**必ず張る**。張れない理由があるなら**明示的に失敗させる**。

        旧実装はここを保証しておらず、帯の縁で 1〜3 枚が欠けたまま出荷され
        `all_warps_flat` が NG だった。欠けは「黙って落ちる」欠陥＝silent cap と同種なので、
        `required_rejected` と同格に扱う（戻り値の理由を呼び出し側が拾って必須失敗にする）。
        """
        n = int(math.ceil(radius / TILE))
        ix0, iy0 = int(round(cx / TILE)), int(round(cy / TILE))
        cells, zs = [], set()
        for ix in range(ix0 - n, ix0 + n + 1):
            for iy in range(iy0 - n, iy0 + n + 1):
                if math.hypot(ix * TILE - cx, iy * TILE - cy) > radius:
                    continue
                cells.append((ix, iy))
                if (ix, iy) in self.floor:
                    zs.add(round(self.floor[(ix, iy)], 4))
        if not zs:
            return "no floor at all under gate"
        if len(zs) > 1:
            # 傾斜帯やテラス境界にゲートを置いている＝設計側の誤り。埋めて誤魔化さない。
            return "footing spans %d levels %s (gate must sit on one terrace)" % (len(zs), sorted(zs))
        z = zs.pop()
        added = 0
        for c in cells:
            if c not in self.floor:
                self.lay_tile(c[0], c[1], z)
                added += 1
        self.footings.append({"at": [round(cx, 2), round(cy, 2)], "tiles_added": added, "z": z})
        return None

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
            # ⚠ 旧定義（障害物どうしの最小距離）は**合否に使わない**。レーン外を密に詰める
            #   新方式では INTRA_GAP を拾うだけで「通れるか」を表さないため、情報として残す。
            "min_obstacle_gap_m": None if narrowest is None else round(narrowest, 4),
            "intra_cluster_min_m": None if intra_min is None else round(intra_min, 4),
            "clusters": len(self.clusters),
            "longest_sight_line_m": round(self.longest_sight_line(), 2),
            "sight_worst": getattr(self, "sight_worst", None),   # (方位deg, 始点, 終点)
            "narrowest_pair": pair,
            "max_adjacent_step_m": round(max_step, 4),
            "all_steps_traversable": max_step < HOVER_HEIGHT,
            "distinct_floor_levels": tiers,
            "elevation_span_m": round(max(tiers) - min(tiers), 4) if tiers else 0.0,
            "tiles": len(self.floor),
            "instances": len(self.placed),
            "total_tris": tris,
            "within_stage_budget": tris <= STAGE_BUDGET,
        }

    def longest_sight_line(self, step=0.5, angles=36, offsets=201):
        """障害物に遮られない**直線の最長長さ**を実測する（docs/09 §5.1）。

        長い直線はビームの射線になり ARTILLERY が一方的に強くなる。
        レーンを曲げられているかを、主張ではなく数字で確かめるための指標。
        アリーナ全体を覆う平行線束を各方位で走査し、床がある区間のうち
        障害物に当たらずに連続した最長区間を返す。
        ★走査の粗さ自体が結果を作る: 旧既定(18方位/41本=2.5 m 間隔)では幅 3 m の通路を
          またいで**通り越してしまう**。5°刻み・0.5 m 間隔まで細かくして取りこぼしを消す。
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

        longest, where = 0.0, None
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
                        if run == 0.0:
                            sx, sy = px, py
                        run += step
                        if run > longest:
                            longest = run
                            where = (round(math.degrees(a), 1), (round(sx, 1), round(sy, 1)),
                                     (round(px, 1), round(py, 1)))
                    t += step
        self.sight_worst = where
        return longest

    # -- 検査3項目の再定義（HANDOFF §6.3・優先順位つき） ---------------------
    def _blocker_grid(self, cell=4.0):
        grid = {}
        for (x, y, hx, hy, b, _c) in self.obstacles:
            if not b:
                continue
            for gx in range(int((x - hx) // cell), int((x + hx) // cell) + 1):
                for gy in range(int((y - hy) // cell), int((y + hy) // cell) + 1):
                    grid.setdefault((gx, gy), []).append((x, y, hx, hy))
        return grid, cell

    def _is_blocked(self, px, py, grid=None, cell=4.0):
        if grid is None:
            grid, cell = self._blocker_grid()
        for (ox, oy, ohx, ohy) in grid.get((int(px // cell), int(py // cell)), ()):
            if abs(px - ox) <= ohx and abs(py - oy) <= ohy:
                return True
        return False

    def lane_connectivity(self, field, grid=SL.GRID):
        """🔴 優先1: 中核 ↔ 外周が**実際に通り抜けられるか**を、置いた障害物込みで見る。

        レーン中心線の理屈ではなく、**床があって障害物に塞がれていないセル**の
        4近傍連結で判定する（袋小路は I-2 違反であり見通しより重い）。
        """
        bg, cell = self._blocker_grid()
        n = int(math.ceil(ARENA_R / grid))
        free = set()
        for ix in range(-n, n + 1):
            x = (ix + 0.5) * grid
            for iy in range(-n, n + 1):
                y = (iy + 0.5) * grid
                if math.hypot(x, y) > ARENA_R:
                    continue
                if self.floor_z(x, y) is None:
                    continue
                if self._is_blocked(x, y, bg, cell):
                    continue
                free.add((ix, iy))
        rr = lambda c: math.hypot((c[0] + 0.5) * grid, (c[1] + 0.5) * grid)
        starts = [c for c in free if rr(c) <= 6.0]                 # 中核の内側から出発
        goals = set(c for c in free if rr(c) >= ARENA_R - 2.0)     # 外周に届くか
        seen, stack = set(starts), list(starts)
        while stack:
            ix, iy = stack.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c = (ix + dx, iy + dy)
                if c in free and c not in seen:
                    seen.add(c)
                    stack.append(c)
        reached = seen & goals
        return {
            "core_to_outer": bool(reached),
            "free_cells": len(free),
            "reachable_from_core": len(seen),
            "goal_cells": len(goals),
            "reached_goal_cells": len(reached),
            "unreachable_free_cells": len(free) - len(seen),
        }

    def lane_clear_width(self, field, step=None):
        """🔴 優先3: **設計したレーンの上で**実際に空いている幅を測る。

        旧定義（障害物どうしの最小距離）は、レーン外を密に詰める新方式では
        `INTRA_GAP` を拾ってしまい意味を成さない。**レーンが通れるか**が要件なので、
        レーン中心線の法線方向に「床があり障害物に塞がれていない」帯を実測する。
        """
        step = step or (SL.GRID / 2.0)
        bg, cell = self._blocker_grid()
        worst, ws, skipped = None, [], 0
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
                if self.floor_z(cx, cy) is None:
                    continue
                # 🔴 外周の縁で測らない。レーンは r=ARENA_R で終端するので、そこでの法線は
                #    半分がアリーナ外を向き、`no_floor` で必ず打ち切られる。実測でも最悪点は
                #    両ステージとも r≈49.7 の終端で、内側は障害物が正しく退いていた
                #    （レーン距離 2.262 ≧ keep_out 1.55）。
                #    「通路が存在しない外側」を壁と数えるのは計測の誤りなので域から外す。
                #    ★黙って除外しない: 何点外したかを skipped_edge として必ず出す。
                if math.hypot(cx, cy) > ARENA_R - field.keep_out:
                    skipped += 1
                    continue
                w, why = 0.0, []
                for sgn in (1.0, -1.0):
                    d = 0.0
                    stop = "limit"
                    while d < SL.LANE_W * 2.5:
                        px, py = cx + nx * sgn * (d + step), cy + ny * sgn * (d + step)
                        if self.floor_z(px, py) is None:
                            stop = "no_floor"
                            break
                        if self._is_blocked(px, py, bg, cell):
                            # ★原因特定: 誰が塞いだのか / その物はレーン中心線からどれだけ退いているか
                            near = min(self._nearby(px, py, 0.0, 0.0, 3.0),
                                       key=lambda o: math.hypot(o[0] - px, o[1] - py), default=None)
                            stop = "blocked"
                            if near:
                                why.append({"by_at": [round(near[0], 2), round(near[1], 2)],
                                            "half": [round(near[2], 2), round(near[3], 2)],
                                            "lane_dist_of_obstacle": round(field.dist(near[0], near[1]), 3),
                                            "side_d": round(d, 3)})
                            break
                        d += step
                    w += d
                    why.append({"side": sgn, "stop": stop, "d": round(d, 3)})
                ws.append(w)
                if worst is None or w < worst[0]:
                    worst = (w, pl["name"], (round(cx, 2), round(cy, 2)), why)
        return {
            "min_m": round(min(ws), 4) if ws else None,
            "mean_m": round(sum(ws) / len(ws), 4) if ws else None,
            "samples": len(ws),
            "worst_lane": worst[1] if worst else None,
            "worst_at": worst[2] if worst else None,
            "worst_why": worst[3] if worst else None,
            "skipped_edge_samples": skipped,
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


# --- 共通: すり鉢アリーナ ---------------------------------------------------- #
# v0.9.2: 両ステージともドーム底面直径 120 m / 有効プレイ領域 直径 100 m に統一する。
# 3層構造（docs/09 §1）は BOWL の帯にそのまま対応する:
#     CORE=中核（低い・開けている） / MID=中間（主戦場） / OUTER=外周（高い・遮蔽多い）

def _keep_back(field, hx, hy):
    """障害物をレーン中心線からどれだけ退かせるか。

    厳密な安全側は「AABB の対角 hypot(hx,hy)」だが、細長くない物までそれで退けると
    退きすぎる（実測: レーンが平均 7.0〜7.5 m と設計 3.10 m の 2 倍以上に広がり、
    その余分な空きが長い直線を作った）。
    角のはみ出し量 hypot-max が MARGIN 0.35 に収まるなら軸方向 max(hx,hy) で足り、
    収まらない細長い物（MOD_pipe 4.0x0.65 等）だけ対角で退かせる。
    ★退き量は仮定なので、実効幅は必ず `lane_clear_width` で実測して合否を取る。
    """
    m, d = max(hx, hy), math.hypot(hx, hy)
    return field.keep_out + (d if (d - m) > SL.MARGIN else m)


def _fill_offlane(st, field, bands, pitch=1.55, jitter=0.22):
    """🔴 レーングラフ方式の充填（HANDOFF §6.2）。

    **「隙間に置く」のではなく「レーン以外は原則ふさぐ」。**
    旧 `_ring_clusters` は「クラスタを散らして隙間をレーンにする」方式で、
    隙間の直線性を制御できず最長見通しが 90.5 m から下がらなかった。

    ★ここが方式変更の肝: **レーン外は密に詰める**（`INTRA_GAP` 相当）。
      レーン外にも `MIN_GAP` 2.40 を空けると、そこが**設計外の通路**になり
      旧方式と同じ失敗（どこにでもレーンが空く）に戻る。
      2.40 の通路は**設計したレーンの上にだけ**存在してよい。

    レーンを侵さない保証は `field.dist()` で取る。障害物の**足元全体**が
    レーン保護帯の外に出る位置しか採らない:
        dist(x, y) >= keep_out + (その向きでの footprint 半径)
    これで実効レーン幅は 2*keep_out = 3.10 m を下回らない（≧ 2.40 に余裕）。

    bands: [(r0, r1, keys, weight)] — 帯ごとに置くモジュールを変える
    """
    placed = 0
    for (r0, r1, keys, dens) in bands:
        step = pitch / max(1e-6, dens)
        # 🔴 y は step*0.866 刻みなので、x と同じ本数では **|y| が r1 に届かない**。
        #    実際に |y| > 46 の帯が丸ごと無充填になり、そこが長い直線になった（実測 67 m）。
        nx = int(math.ceil(r1 / step)) + 2
        ny = int(math.ceil(r1 / (step * 0.866))) + 2
        for ix in range(-nx, nx + 1):
            for iy in range(-ny, ny + 1):
                # 行ごとに半ピッチずらす（正方格子だと格子線そのものが直線に見える）
                x = ix * step + (step * 0.5 if iy % 2 else 0.0)
                y = iy * step * 0.866                      # 六方最密ふう
                x += st.rng.uniform(-jitter, jitter)
                y += st.rng.uniform(-jitter, jitter)
                r = math.hypot(x, y)
                if not (r0 <= r < r1) or r > ARENA_R - 1.0:
                    continue
                key = keys[st.rng.randrange(len(keys))]
                rz = st.rng.uniform(0, math.pi * 2)
                hx, hy = st._rot_half(key, rz)
                need = _keep_back(field, hx, hy)
                if field.dist(x, y, cap=need * 1.2) < need:
                    continue                                # レーン（＋余裕）に掛かる
                # レーン外は密に。クラスタ id は与えず「1個1クラスタ」にはしない＝
                # 隣どうしが壁になってよい（それが狙い）。
                if st.try_place(key, x, y, rz, clearance=0.18):
                    placed += 1
    return placed


# 🔴 案A（Ric 裁定 2026-08-13）: 対向ペアで門の半径をずらす。
#    spiral0/2 は内側寄り・外側寄りに分け、spiral1/3 は逆の組み合わせ。
#    ねらいは「対向する門が同一円周上に並ばない」こと。レーン仕様(§6.1)は不変。
GATE_R = {0: 15.0, 2: 19.0, 1: 19.0, 3: 15.0}
# 🔴 A' 復旧（Ric 裁定 2026-08-13）: 門の壁を撤去し、帯全体でレーンを開ける。
#    案A（門の半径ずらし）は **原理的に無効**であることが実測で確定したため（下記）。
#    レーンを塞いで見通しを稼ぐのは連結性・通行性を犠牲にした達成なので採らない。
#    ★この値を帯幅より大きくしておくと「レーン上は常に門」＝レーンを塞がない。
GATE_HALF_DEPTH = 99.0


def _rim_wall(st, field, r0=SL.R_CORE, r1=20.0, pitch=0.95):
    """🔴 中核の縁を「門つきの壁」にする（Ric 裁定 2026-08-13）。

    均一に詰めるのではなく、**主レーン4本が縁を横切る箇所だけを開口部（門）**にして、
    それ以外を `MOD_pipe` の**接線配置**で実質的な壁にする。

    なぜ点ではなく線か: `MOD_pillar` のような点状の物をいくら並べても AABB の面積被覆が
    頭打ちで、縁は 42% までしか埋まらなかった（実測）。`MOD_pipe` は 4.0x0.65 で
    **74 tris/m^2**（pillar は 133）と安く、1個で 4 m の壁になる。

    ねらい: **中核から外へ抜ける線は門を通るしかない**状態にする。
    門どうしが向かい合っていなければ、中核を貫いた線は反対側の壁で止まる。
    門の方位は `SL.spiral_theta_at()` が算出する（角度は書かない）。
    """
    placed = 0
    rings = max(1, int(round((r1 - r0) / pitch)))
    for k in range(rings):
        rr = r0 + (k + 0.5) * (r1 - r0) / rings
        # 接線方向に並べる。1個の長さ 4.0 m ぶんの角度ステップ
        seg = st.src["MOD_pipe"]["dims"][0]
        dth = (seg + 0.10) / rr
        cnt = max(6, int(2 * math.pi / dth))
        for i in range(cnt):
            a = i * 2 * math.pi / cnt
            x, y = rr * math.cos(a), rr * math.sin(a)
            rz = a + math.pi * 0.5                 # 長辺を接線方向へ
            hx, hy = st._rot_half("MOD_pipe", rz)
            on_lane = field.dist(x, y, cap=(field.keep_out + math.hypot(hx, hy)) * 1.2) < _keep_back(field, hx, hy)
            if on_lane:
                # レーンが通る位置。案A では**その主レーンに割り当てた半径のときだけ**開ける。
                near_i, near_d = None, 1e9
                for i in range(SL.N_SPIRAL):
                    th = SL.spiral_theta_at(i, rr)
                    d = abs(((a - th + math.pi) % (2 * math.pi)) - math.pi) * rr
                    if d < near_d:
                        near_i, near_d = i, d
                if near_i is not None and abs(rr - GATE_R[near_i]) <= GATE_HALF_DEPTH:
                    continue                       # ここが門
                # 門でない半径のレーン上 → 塞ぐ（＝案Aの「手前・奥は壁」）
                # ⚠ ここでレーンを塞ぐので lane_connectivity が壊れうる。必ず検査する。
            if st.try_place("MOD_pipe", x, y, rz, clearance=0.05):
                placed += 1
    return placed


def rim_gates(field, r0=SL.R_CORE, r1=20.0):
    """縁の門の方位を**算出**して返し、門どうしが向かい合っていないかを検査する。

    向かい合う門が1組でもあると、中核を貫いた直線が両側の門を抜けてしまう。
    判定: 帯の中央半径で、門の方位差が 180 度に近い（=直線が両方を通れる）組を探す。
    """
    # 案A: 門ごとに割り当てられた半径で方位を出す（同一円周に並ばないことを見る）
    gates = [{"spiral": i, "r": GATE_R[i],
              "deg": round(math.degrees(SL.spiral_theta_at(i, GATE_R[i])) % 360.0, 2)}
             for i in range(SL.N_SPIRAL)]
    rm = (r0 + r1) / 2.0
    half = math.degrees(math.atan2(field.keep_out, rm))
    facing = []
    for i in range(len(gates)):
        for j in range(i + 1, len(gates)):
            d = abs(gates[i]["deg"] - gates[j]["deg"]) % 360.0
            d = min(d, 360.0 - d)
            # 半径が違えば同一円周に並ばない。中心を通る直線が両方の門を抜けられるのは
            # 「方位差が 180 度に近い」ときで、半径差は直線の可否そのものは変えない
            # （中心を通る直線はどの半径でも通る）。★ここが案Aの成否の分かれ目。
            if abs(d - 180.0) <= 2 * half:
                facing.append({"a": gates[i]["spiral"], "b": gates[j]["spiral"],
                               "sep_deg": round(d, 2), "tol_deg": round(2 * half, 2)})
    return {"gates": gates, "gate_half_angle_deg": round(half, 2),
            "facing_pairs": facing, "no_facing_gates": not facing}



def build_factory(src):
    """人工構造物・中央 objective 型。すり鉢の底が中核。"""
    st = Stage("STAGE_CRYSTAL_FACTORY", src)
    st.lay_bowl()
    st.fill_floor_holes()      # 🔴 帯境界の穴を埋める（lay_bowl は非接触）

    # ワープ（**平坦テラスの上だけ**。傾斜帯には置かない / docs/09 §2.2）
    z = st.bowl_z
    mid_r, out_r = 29.0, 46.0
    warps = [("WARP_gate_bi", mid_r, a) for a in (0.35, 2.44, 4.54)]
    warps += [("WARP_gate_one", out_r, -1.0), ("WARP_gate_one", 6.0, 2.4)]
    warps += [("WARP_gate_rand", mid_r, 1.1), ("WARP_gate_rand", mid_r, 3.9)]
    for key, r, a in warps:
        wx, wy = r * math.cos(a), r * math.sin(a)
        err = st.ensure_footing(wx, wy)          # 🔴 足元の床を必ず張る（張れないなら必須失敗）
        if err:
            st.rejected.append({"key": key, "at": [round(wx, 2), round(wy, 2)],
                                "reason": "footing: " + err, "required": True})
            continue
        st.try_place(key, wx, wy, a + math.pi * 0.5, blocks=False, clearance=3.2, required=True)

    # 🔴 レーン以外を埋める（§6.2）。中核 r<=14 は「意図的な広場」なので触らない。
    field = SL.lane_field()
    st.rim_placed = _rim_wall(st, field)       # 縁 = 門つきの壁（MOD_pipe 接線配置）
    st.fill_placed = _fill_offlane(st, field, [
        (20.0, 24.0, ["MOD_pillar"], 1.05),
        (24.0, 34.0, ["MOD_pillar", "MOD_pipe", "MOD_cover_block"], 1.00),
        (34.0, 42.0, ["MOD_cover_block", "MOD_pillar"], 1.00),
        (42.0, ARENA_R, ["MOD_cover_block"], 1.00),
    ])
    st.place_dome()
    return st


def build_plains(src):
    """自然地形。すり鉢は同じ。中間テラスの遮蔽を CRYS_L の群生が担う。"""
    st = Stage("STAGE_SHATTERED_PLAINS", src)
    st.lay_bowl()
    st.fill_floor_holes()      # 🔴 帯境界の穴を埋める（lay_bowl は非接触）

    mid_r, out_r = 29.0, 46.0
    warps = [("WARP_gate_bi", mid_r, 0.9), ("WARP_gate_bi", mid_r, 4.0)]
    warps += [("WARP_gate_one", out_r, 3.1), ("WARP_gate_one", 6.5, 0.2)]
    warps += [("WARP_gate_rand", mid_r, 2.5)]
    for key, r, a in warps:
        wx, wy = r * math.cos(a), r * math.sin(a)
        err = st.ensure_footing(wx, wy)          # 🔴 足元の床を必ず張る（張れないなら必須失敗）
        if err:
            st.rejected.append({"key": key, "at": [round(wx, 2), round(wy, 2)],
                                "reason": "footing: " + err, "required": True})
            continue
        st.try_place(key, wx, wy, a + math.pi * 0.5, blocks=False, clearance=3.2, required=True)

    # 🔴 レーン以外を埋める（§6.2）。⚠ CRYS_L は 1,010 tris と重いので帯を絞る。
    field = SL.lane_field()
    st.rim_placed = _rim_wall(st, field)
    # 🔴 v0.9.6: 充填リストから `MOD_rubble` を外した。瓦礫は高さ 0.080 m で
    #    `hover_height` 0.15 未満＝**射線も移動も止めない装飾**なので、充填に混ぜると
    #    その帯の実効遮蔽密度が半減する。実測: 混在時 79.0 m（目標 75 超過）。
    #    見た目の「荒野らしさ」は下の `scatter_decor` で保つ（そちらは占拠しない）。
    st.fill_placed = _fill_offlane(st, field, [
        (20.0, 24.0, ["MOD_cover_block"], 1.05),
        (24.0, 27.0, ["MOD_cover_block"], 1.00),
        (27.0, 30.0, ["CRYS_L", "MOD_cover_block", "MOD_cover_block"], 1.00),
        (30.0, 34.0, ["MOD_cover_block"], 1.00),
        (34.0, 42.0, ["MOD_cover_block"], 1.00),
        (42.0, ARENA_R, ["MOD_cover_block"], 1.00),
    ])
    # 荒野の見た目は装飾で作る（遮蔽としては数えない / クリアランスも消費しない）
    st.decor_placed = st.scatter_decor("MOD_rubble", [(20.0, ARENA_R, 1.0)])
    st.place_dome()
    return st


# --------------------------------------------------------------------------- #

src = load_sources()
stages = {}
for builder in (build_factory, build_plains):
    st = builder(src)
    field = SL.lane_field()
    m = st.measure()
    # 🔴 検査3項目の再定義（HANDOFF §6.3・優先順位つき）
    m["lane_connectivity"] = st.lane_connectivity(field)
    m["lane_clear_width"] = st.lane_clear_width(field)
    m["check1_lane_connectivity"] = m["lane_connectivity"]["core_to_outer"]
    m["check2_sight_line_ok"] = m["longest_sight_line_m"] <= SIGHT_LINE_MAX
    m["check3_lane_min_width_ok"] = (m["lane_clear_width"]["min_m"] is not None
                                     and m["lane_clear_width"]["min_m"] >= MIN_GAP)
    m["lane_clears_worst_sweep"] = (m["lane_clear_width"]["min_m"] is not None
                                    and m["lane_clear_width"]["min_m"] >= SWEEP_WORST)
    m["floor_holes_filled"] = getattr(st, "holes_filled", None)
    m["rim_coverage"] = st.rim_coverage()
    # 🔴 `no_facing_gates` は**合否から外し、参考値として出力するだけ**（v0.9.6 / Ric 裁定）。
    #    §6.1 のレーン仕様の範囲では**達成不能**と実測で確定したため（案A=半径ずらし・
    #    案B=符号配列とも原理的に無効 / docs/05 A-7.2・docs/09 §5.1a）。
    #    **達成できない検査を落ち続けさせない。** 値は監視のために出し続ける。
    m["rim_gates_reference_only"] = rim_gates(field)
    m["obstacles_rim"] = getattr(st, "rim_placed", 0)
    m["obstacles_fill"] = getattr(st, "fill_placed", 0)
    # 🔴 装飾は**遮蔽ではない**ので障害物と別に数える（混ぜると遮蔽密度を誤認する。
    #    それが 79.0 m の原因だった）。予算は食うので数は必ず出す。
    m["decor_passable"] = getattr(st, "decor_placed", 0)
    m["warp_footings"] = st.footings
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
    "sight_line_max": SIGHT_LINE_MAX,
    # 🔴 優先順位（§6.3）: 1 lane_connectivity > 2 longest_sight_line<=75 > 3 lane_min_width>=2.40
    #    all_warps_flat は required_rejected と**同格の必須**（黙って落ちる欠陥を通さない）。
    #    ⚠ `no_facing_gates` は**この式に入れない**（達成不能と確定 / 参考値のみ）。
    "all_pass": all(
        s["check1_lane_connectivity"] and s["check2_sight_line_ok"] and s["check3_lane_min_width_ok"]
        and s["all_steps_traversable"] and s["within_stage_budget"]
        and s["all_warps_flat"] and s["no_required_loss"]
        and s["all_terraces_flat"] and s["all_slopes_in_range"]
        for s in stages.values()
    ),
    "checks_in_priority_order": {
        k: {"1_lane_connectivity": v["check1_lane_connectivity"],
            "2_sight_line_le_75": v["check2_sight_line_ok"],
            "3_lane_min_width_ge_2.40": v["check3_lane_min_width_ok"],
            "warps_flat(required)": v["all_warps_flat"],
            "no_required_loss": v["no_required_loss"],
            "budget": v["within_stage_budget"],
            "-- reference only --": {
                "no_facing_gates": v["rim_gates_reference_only"]["no_facing_gates"],
                "sight_line_m": v["longest_sight_line_m"]}}
        for k, v in stages.items()
    },
}
