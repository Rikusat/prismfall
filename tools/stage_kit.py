"""
PRISMFALL A-7 ステップ1 — ステージ共通モジュール ビルダー（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/stage_kit.py

仕様: docs/05_BlenderAssetSpec.md A-7 / A-7.1 / A-7.2、予算 §8.3
配置設計: docs/09_LevelDesign.md（3層構造・ワープ配置・巡回者ルート）
出力対象: MOD_floor_tile / MOD_pillar / MOD_pipe / MOD_rubble / MOD_cover_block

■ 役割分担（CLAUDE.md §5）
  Blender は**環境素体のみ**。ライティング/反射/屈折/重力ギミックは UE。
  マテリアルは**スロット名だけ**（既存マスターマテリアルから選び、新規追加しない）。

■ 寸法の根拠（docs/05 A-7.1 / §7 較正ルール）
  ステージのモデルシートは存在しない。**画像から寸法を導出しない**（v0.7.1 の失敗の再来を避ける）。
  すべて**確定済みアセットの実測値との関係**から導く。使う確定値は次の6つ:

      機体 全幅(先端間)      1.35 m      （⑤モデルシート実測 / GM_SPINNER）
      機体 高さ              0.35 m      （同上）
      機体 スイープ円 直径   1.559 m     （GM_SPINNER。当たり判定で通れる幅）
      最悪スイープ円 直径    2.1476 m    （GM_COREDRILL + L4。docs/05 A-5.1）
      ワープ 枠の全高        2.9-3.0 m   （docs/05 A-5.1）
      CRYS_S/M/L 設置面      0.30/0.60/1.20 m （docs/05 A-3.1）

■ 🔴 未決パラメータに依存させない（前提と独立 / docs/05 §7）
  `hover_height` は **未決**（docs/02 §9「要 Ric 判断」・候補 **0.10-0.30 m**）。
  docs/02 §1c.2 は「**hover_height を超える段差は完全な壁**」と定めているので、
  瓦礫や遮蔽の「通れる/通れない」はこの未決値に左右されうる。
  そこで**候補レンジの外側に置いて、どの値に決まっても結論が変わらない**ようにした:

      MOD_rubble      最大高 0.08 m  <  候補下限 0.10  → **必ず通過できる**
      MOD_cover_block 高さ   1.10 m  >  候補上限 0.30  → **必ず壁**

  これで hover_height の決着を待たずに形状を確定できる。

■ 原点の規約（**モジュールで意味が違う。一律にしない** / A-4.3 の教訓）
  MOD_floor_tile は「**上面** が z=0」= 歩行面が世界の基準。厚みは下方向 z∈[-0.20, 0]。
  他の4種は「**底面** が z=0」= 床の上に立つ（A-3 クリスタルと同じ規約）。
  → ワープの開口下端 z=-0.05（docs/05 A-5.1）が歩行面のすぐ下に来て、地面レベル通過が成立する。

■ docs/09 が形状に効いた点
  - 床タイルは**継ぎ目なく敷ける**こと（ワープは平坦面にしか置けない / §2.2）。
    ピッチ 2.0 m ちょうどで、上面に段差を作らない（面取りは溝として見せる程度に留める）。
  - 中間層は「配管・柱が林立して射線が細かく切れる」（§5）→ pillar / pipe が射線を切る高さを持つ。
  - 中核は「開けている・遮蔽ほぼ無し」（§1）→ 中核は床タイルだけで構成できる。
  - 高低差（§6 SHATTERED_PLAINS）は**床タイルを別の z に敷いて**作る。段差モジュールは新設しない
    （予算表 §8.3 は5種で確定しているため。ステップ2で配置により表現する）。
"""

import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# --- マテリアル -------------------------------------------------------------- #
# 既存マスターマテリアルから3枠。**新規追加しない**（検査 no_material_beyond_masters）。
# ステージは「ネオン構造物に囲まれた人工アリーナ」（docs/00 §10）なので GLOW_LINE を持つ。
MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_LINE"]
M_BODY, M_SUB, M_LINE = range(3)

# --- 確定値（他アセットからの引用。ここでは変更しない） ---------------------- #
MACHINE_WIDTH = 1.35        # 機体 全幅（先端間）
MACHINE_HEIGHT = 0.35       # 機体 高さ
SWEEP_SPINNER = 1.5588      # GM_SPINNER スイープ円 直径 = 通れる最小幅の基準
SWEEP_WORST = 2.1476        # GM_COREDRILL + L4
WARP_FRAME_H = 3.00         # ワープ枠 全高
CRYS_L = 1.20               # CRYS_L 設置面
HOVER_CANDIDATE = (0.10, 0.30)   # **未決**。この外側に逃がす

# --- モジュール寸法（上の確定値から導出） ------------------------------------ #
TILE = 2.00                 # 床タイル1辺。1タイル幅の通路 = 2.00 > 1.5588（余裕 28.3%）
TILE_THICK = 0.20           # スラブ厚。上面 z=0、下面 z=-0.20
PILLAR_H = WARP_FRAME_H     # 柱の高さ 3.00 m = ワープ枠と同じ「見上げる」帯
PILLAR_R = 0.40             # 六角柱の外接半径（全幅 0.80 m）
PIPE_LEN = TILE * 2         # 配管長 4.00 m = タイル2枚ぶん（グリッドに乗る）
PIPE_R = 0.25
PIPE_Z = CRYS_L             # 配管の芯高 1.20 m = CRYS_L と同じ帯（中間層の視線の高さ）
RUBBLE_SPAN = 1.20          # 瓦礫の差し渡し
RUBBLE_H = 0.08             # < 0.10（hover 候補下限）= 必ず通過できる
# --- MOD_floor_tile_4m（v0.9.2 追加 / 床の単価を下げる）---------------------- #
# 🔴 「4 m にする」だけでは tris は減らない。**1枚を軽く作る**ことで初めて単価が下がる。
#    MOD_floor_tile: 84 tris / 4 m2  = 21.0 tris/m2
#    MOD_floor_tile_4m: 36 tris / 16 m2 = 2.25 tris/m2  （約 9 分の 1）
#    外周・中間テラスに使う。**傾斜帯には使わない**（4 m ピッチだと同じ Δz で角度が半分に
#    なり 3° を割る。docs/05 §8.3b）。
TILE4 = 4.00
# --- MOD_dome_shell（v0.9.1 追加 / docs/10 I-2）------------------------------ #
# ドームは「壁がない・ドーム内壁が境界」を成立させる唯一の構造物。床タイルの流用では
# 曲面の内壁が作れず、閉じた空間の圧迫感が出ない（Ric 判断 / 2026-08-13）。
DOME_R = 60.0                # 底面**半径**（底面直径 120 m）。ステージごとに一様スケールして使う
DOME_H = 28.0                # 頂部の高さ。Guardian 12.0 m の 2.3 倍 ＝ 見上げる天蓋
DOME_APERTURE_RATIO = 0.30   # 中央開口の**直径比**（Q-8 採用 / 目安 0.25〜0.35）
DOME_SEG = 96                # 周方向の分割
DOME_RINGS = 14              # 母線方向の分割
DOME_RIB_EVERY = 8           # 何列ごとに発光リブにするか（**追加ジオメトリなし**・材質だけ変える）

COVER_W, COVER_D = 1.60, 0.80
COVER_H = 1.10              # > 0.30（hover 候補上限）= 必ず壁。機体高 0.35 の 3.1 倍

# --- 予算（docs/05 §8.3・Ric 確定） ------------------------------------------ #
BUDGET = {
    "MOD_floor_tile": 200,
    "MOD_pillar": 1000,
    "MOD_pipe": 500,
    "MOD_rubble": 300,
    "MOD_cover_block": 800,
    "MOD_floor_tile_4m": 8000,     # 上限は余裕を持たせるが**目標は 40 以下**（床の単価が全体を決める）
    "MOD_dome_shell": 8000,        # 単一で全体を覆う唯一の構造物。インスタンス数1（docs/05 §8.3）
}

PREVIEW_COLLECTION = "PF_STAGE_PREVIEW"


# --- bmesh ヘルパ（warp_gate.py / gm_machine.py と同じ型） -------------------- #

def _tag(bm, mat, fn):
    """fn() が作った面だけに material_index を付ける。

    ⚠ **`id(f)` で新旧を判定してはいけない。** BMFace の Python ラッパは GC されると
    `id` が再利用され、新しい面が古い `id` と衝突して material_index が付かないまま残る
    （A-2 / A-5 で実際に事故った。docs/05 A-5.5）。
    🔴 v0.9.9: 「個数で境界」も**不健全**と実測で確定（Blender 5.1 は 2回目以降の
    create_* op で面シーケンスを入れ替える）。正典は **link_faces 方式**（docs/05 A-5.5b）。
    """
    ret = fn()
    seen = set()
    for v in ret["verts"]:
        for f in v.link_faces:
            if f not in seen:
                f.material_index = mat
                seen.add(f)


def box(bm, mat, pos, size, rot=(0.0, 0.0, 0.0)):
    m = (Matrix.Translation(pos)
         @ Euler(rot, "XYZ").to_matrix().to_4x4()
         @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    _tag(bm, mat, lambda: bmesh.ops.create_cube(bm, size=1.0, matrix=m))


def cyl(bm, mat, pos, radius, depth, seg=12, rot=(0.0, 0.0, 0.0)):
    m = (Matrix.Translation(pos) @ Euler(rot, "XYZ").to_matrix().to_4x4())
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=seg,
        radius1=radius, radius2=radius, depth=depth, matrix=m))


def prism(bm, mat, pos, radius, depth, sides=6, rot=(0.0, 0.0, 0.0)):
    cyl(bm, mat, pos, radius, depth, seg=sides, rot=rot)


def shard(bm, mat, pos, radius, height, rot=(0.0, 0.0, 0.0), sides=3):
    """低ポリの角錐。瓦礫の破片・発光チップに使う（sides=3 で 4 面）。"""
    m = (Matrix.Translation(pos) @ Euler(rot, "XYZ").to_matrix().to_4x4())
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=sides,
        radius1=radius, radius2=0.0, depth=height, matrix=m))


# --- 各モジュール ------------------------------------------------------------ #

def build_floor_tile(bm):
    """2.0 m 角のスラブ。**上面 z=0**。継ぎ目なく敷ける（ワープを置ける平坦面）。

    上面には段差を作らない。パネル線は GLOW_LINE の細板を**上面と面一より僅かに下**に
    埋めて表現する（出っ張らせると敷き詰めた時に段差になる）。
    """
    h = TILE * 0.5
    # 本体スラブ z ∈ [-0.20, 0]
    box(bm, M_BODY, (0, 0, -TILE_THICK * 0.5), (TILE, TILE, TILE_THICK))
    # 縁の見切り（METAL_SUB）。上面より 0.01 下げて敷き詰め時の段差を避ける
    rim_w, rim_t = 0.10, 0.03
    for sx, sy, w, d in (
        (0, h - rim_w * 0.5, TILE, rim_w),
        (0, -(h - rim_w * 0.5), TILE, rim_w),
        (h - rim_w * 0.5, 0, rim_w, TILE - rim_w * 2),
        (-(h - rim_w * 0.5), 0, rim_w, TILE - rim_w * 2),
    ):
        box(bm, M_SUB, (sx, sy, -0.01 - rim_t * 0.5), (w, d, rim_t))
    # パネル線（GLOW_LINE）。十字に走らせる。上面より僅かに下
    lw, lt = 0.05, 0.02
    box(bm, M_LINE, (0, 0, -0.005 - lt * 0.5), (TILE - rim_w * 2, lw, lt))
    box(bm, M_LINE, (0, 0, -0.005 - lt * 0.5), (lw, TILE - rim_w * 2, lt))


def build_pillar(bm):
    """六角柱 3.00 m。**底面 z=0**。中間層で射線を切る構造物（docs/09 §5）。"""
    body_h = PILLAR_H - 0.30          # 上下のフランジぶんを引く
    prism(bm, M_BODY, (0, 0, 0.15 + body_h * 0.5), PILLAR_R, body_h, sides=6)
    # 上下フランジ（METAL_SUB）
    prism(bm, M_SUB, (0, 0, 0.075), PILLAR_R * 1.25, 0.15, sides=6)
    prism(bm, M_SUB, (0, 0, PILLAR_H - 0.075), PILLAR_R * 1.25, 0.15, sides=6)
    # 中間のリング（構造感）
    prism(bm, M_SUB, (0, 0, PILLAR_H * 0.55), PILLAR_R * 1.12, 0.12, sides=6)
    # 発光溝（GLOW_LINE）: 六角の3面に縦のライン
    for i in range(3):
        a = math.pi * 2 * i / 3 + math.pi / 6
        box(bm, M_LINE,
            (math.cos(a) * PILLAR_R * 0.99, math.sin(a) * PILLAR_R * 0.99, PILLAR_H * 0.5),
            (0.06, 0.06, body_h * 0.8), rot=(0, 0, a))


def build_pipe(bm):
    """水平配管 4.00 m を芯高 1.20 m に通し、支柱2本で接地。**底面 z=0**。

    芯高 1.20 m は機体高 0.35 の上を通し、CRYS_L と同じ帯に置く（中間層の視線の高さ）。
    """
    # 本管（X 方向に伸ばす → Y 軸まわりに 90°）
    cyl(bm, M_BODY, (0, 0, PIPE_Z), PIPE_R, PIPE_LEN, seg=12, rot=(0, math.pi * 0.5, 0))
    # 継手フランジ 2枚
    for x in (-PIPE_LEN * 0.28, PIPE_LEN * 0.28):
        cyl(bm, M_SUB, (x, 0, PIPE_Z), PIPE_R * 1.3, 0.10, seg=12, rot=(0, math.pi * 0.5, 0))
    # 支柱2本（接地）
    leg_h = PIPE_Z - PIPE_R
    for x in (-PIPE_LEN * 0.35, PIPE_LEN * 0.35):
        box(bm, M_SUB, (x, 0, leg_h * 0.5), (0.14, 0.14, leg_h))
        box(bm, M_SUB, (x, 0, 0.03), (0.34, 0.34, 0.06))          # 接地プレート
    # 発光ライン（管の上面に沿う）
    box(bm, M_LINE, (0, 0, PIPE_Z + PIPE_R * 0.98), (PIPE_LEN * 0.9, 0.05, 0.02))


def build_rubble(bm):
    """散乱した瓦礫。**底面 z=0 / 最大高 0.08 m**。

    hover_height 候補下限 0.10 を下回るので、**未決値がどう決まっても必ず通過できる**。
    遮蔽の役目は MOD_cover_block が持つ。ここは「壊れた場所」を語る装飾。
    """
    # 低い破片を放射状に散らす（決定論: 角度と係数を式で出す。乱数は使わない）
    n = 11
    for i in range(n):
        a = math.pi * 2 * i / n
        r = RUBBLE_SPAN * 0.5 * (0.30 + 0.70 * ((i * 7) % n) / (n - 1))
        hgt = RUBBLE_H * (0.45 + 0.55 * ((i * 5) % n) / (n - 1))
        rad = 0.10 + 0.06 * ((i * 3) % n) / (n - 1)
        shard(bm, M_BODY if i % 3 else M_SUB,
              (math.cos(a) * r, math.sin(a) * r, hgt * 0.5),
              rad, hgt, rot=(0, 0, a), sides=3)
    # 発光チップ（割れたクリスタル片）
    for i in range(3):
        a = math.pi * 2 * i / 3 + 0.4
        shard(bm, M_LINE, (math.cos(a) * 0.22, math.sin(a) * 0.22, 0.02),
              0.045, 0.04, rot=(0, 0, a), sides=3)


def build_cover_block(bm):
    """遮蔽ブロック 1.60 x 0.80 x **1.10 m**。**底面 z=0**。

    高さ 1.10 は hover_height 候補上限 0.30 を大きく超える = **必ず壁**。
    機体高 0.35 の 3.1 倍なので機体が隠れ、ビームの射線を切る（docs/00 §12b）。
    CRYS_M 0.60 より高く CRYS_L 1.20 より低い = クリスタルが landmark として勝つ序列を壊さない。
    """
    box(bm, M_BODY, (0, 0, COVER_H * 0.5), (COVER_W, COVER_D, COVER_H))
    # 基部と天板（METAL_SUB）
    box(bm, M_SUB, (0, 0, 0.06), (COVER_W * 1.06, COVER_D * 1.10, 0.12))
    box(bm, M_SUB, (0, 0, COVER_H - 0.05), (COVER_W * 1.03, COVER_D * 1.06, 0.10))
    # 側面のリブ
    for sx in (-COVER_W * 0.30, COVER_W * 0.30):
        box(bm, M_SUB, (sx, 0, COVER_H * 0.55), (0.10, COVER_D * 1.03, COVER_H * 0.7))
    # 発光ライン（水平・両面）
    for sy in (-COVER_D * 0.51, COVER_D * 0.51):
        box(bm, M_LINE, (0, sy, COVER_H * 0.72), (COVER_W * 0.72, 0.03, 0.05))


def build_floor_tile_4m(bm):
    """4.0 m 角の粗い床タイル。**上面 z=0**（`MOD_floor_tile` と同じ原点規約）。

    🔴 **軽さが仕様**。床がステージ予算の 67% を占めていたのを下げるためのモジュールなので、
    ディテールを載せない。密度は**枚数**ではなく細かい方のタイル（2 m）を使う帯で作る。
        MOD_floor_tile    84 tris / 4 m2  = 21.00 tris/m2
        MOD_floor_tile_4m 36 tris / 16 m2 =  2.25 tris/m2
    ⚠ 傾斜帯には使わない（角度が半分になり 3° を割る）。
    """
    box(bm, M_BODY, (0, 0, -TILE_THICK * 0.5), (TILE4, TILE4, TILE_THICK))
    # 縁の見切り1本と発光ライン1本だけ。上面より下げて敷き詰め時の段差を避ける
    # ⚠ 上面(z=0)より**出さない**。中心 z と厚みの半分を足した値が 0 以下になること。
    #    最初 -0.012/厚0.03（頂点 +0.003）で walking_surface_at_z0 が落ちた。
    box(bm, M_SUB, (0, TILE4 * 0.5 - 0.10, -0.030), (TILE4, 0.20, 0.03))    # 頂点 -0.015
    box(bm, M_LINE, (0, 0, -0.020), (TILE4 - 0.4, 0.08, 0.02))              # 頂点 -0.010


def build_dome_shell(bm):
    """ドーム天蓋の**内壁のみ**。中央に大きな開口部を持つ扁平ドーム（docs/10 I-2 / Q-8）。

    - **内壁だけ**を張る（外側は不要）。**法線は内向き**＝内側から見える。
    - 断面は扁平楕円体 ``z = H * sqrt(1 - (r/R)^2)``。r=R で z=0（底面リム）。
    - 中央開口は ``r <= R * ratio/2`` を張らないことで作る。
      **開口の縁が遠景に見え、中核に光が落ちる**構図（Q-8 の狙い）。
    - 追加ジオメトリなしで3スロットを使う: 最下段リング=METAL_SUB（接地バンド）、
      DOME_RIB_EVERY 列ごと=GLOW_LINE（発光リブ）、残り=METAL_BODY。
    """
    # 🔴 ratio は**直径比**。開口半径 = R * ratio（= 直径 2R*ratio）。
    #    ここで 0.5 を掛けると半分になる（実際に比 0.15 で出荷しかけ、glb 側の検査が捕まえた）。
    r_ap = DOME_R * DOME_APERTURE_RATIO             # 開口**半径**
    grid = []
    for j in range(DOME_RINGS + 1):
        t = j / DOME_RINGS                          # 0=底面リム → 1=開口の縁
        r = DOME_R + (r_ap - DOME_R) * t
        z = DOME_H * math.sqrt(max(0.0, 1.0 - (r / DOME_R) ** 2))
        row = [bm.verts.new((r * math.cos(2 * math.pi * i / DOME_SEG),
                             r * math.sin(2 * math.pi * i / DOME_SEG), z))
               for i in range(DOME_SEG)]
        grid.append(row)
    bm.verts.ensure_lookup_table()

    made = []
    for j in range(DOME_RINGS):
        for i in range(DOME_SEG):
            i2 = (i + 1) % DOME_SEG
            f = bm.faces.new((grid[j][i], grid[j][i2], grid[j + 1][i2], grid[j + 1][i]))
            f.material_index = (M_SUB if j == 0
                                else M_LINE if i % DOME_RIB_EVERY == 0
                                else M_BODY)
            made.append(f)

    # 🔴 法線の内向き化は **build() の recalc_face_normals の後**で行う（_orient_inward）。
    #    ここで反転しても recalc に上書きされる。実際にそれで検査が落ちた。


BUILDERS = {
    "MOD_floor_tile": build_floor_tile,
    "MOD_pillar": build_pillar,
    "MOD_pipe": build_pipe,
    "MOD_rubble": build_rubble,
    "MOD_cover_block": build_cover_block,
    "MOD_floor_tile_4m": build_floor_tile_4m,
    "MOD_dome_shell": build_dome_shell,
}

NOTE = {
    "MOD_floor_tile": "2.0m角スラブ。上面z=0。継ぎ目なく敷ける=ワープを置ける平坦面",
    "MOD_pillar": "六角柱3.0m。ワープ枠と同じ帯。中間層で射線を切る",
    "MOD_pipe": "水平配管4.0m/芯高1.20m。中間層の視線を切る",
    "MOD_rubble": "低い瓦礫。最大高0.08m<hover下限0.10 = 必ず通過できる装飾",
    "MOD_cover_block": "遮蔽1.60x0.80x1.10m。>hover上限0.30 = 必ず壁。機体高の3.1倍",
    "MOD_floor_tile_4m": "粗い床タイル4.0m角。上面z=0。36tris/16m2=2.25tris/m2。傾斜帯には使わない",
    "MOD_dome_shell": "ドーム天蓋の内壁のみ。底面直径120m/高さ28m/中央開口30%。法線は内向き",
}


# --- 組み立て --------------------------------------------------------------- #

def _materials():
    return [bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in MATERIALS]


def _collection():
    c = bpy.data.collections.get(PREVIEW_COLLECTION)
    if c is None:
        c = bpy.data.collections.new(PREVIEW_COLLECTION)
        bpy.context.scene.collection.children.link(c)
    return c


def build(key, location=(0, 0, 0)):
    old = bpy.data.objects.get(key)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    for me in list(bpy.data.meshes):
        if (me.name == key or me.name.startswith(key + ".")) and me.users == 0:
            bpy.data.meshes.remove(me)
    # ⚠ stage_build.py が glb から読み戻したメッシュが同名で居座ると、新しいメッシュに
    #    `.001` が付いて出荷物のメッシュ名がキーと一致しなくなる（検査 mesh_name_is_key が落ちた）。
    #    使用中で消せないものは**名前だけ退避**して、キー名を空けておく。
    stale = bpy.data.meshes.get(key)
    if stale is not None:
        stale.name = key + "_stale"

    bm = bmesh.new()
    BUILDERS[key](bm)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if key == "MOD_dome_shell":
        _orient_inward(bm)          # ⚠ recalc の**後**でないと上書きされる

    mesh = bpy.data.meshes.new(key)
    mesh.name = key
    bm.to_mesh(mesh)
    bm.free()
    for m in _materials():
        mesh.materials.append(m)
    for p in mesh.polygons:
        p.use_smooth = False

    obj = bpy.data.objects.new(key, mesh)
    obj.name = key
    obj.location = location
    _collection().objects.link(obj)
    obj["note"] = NOTE[key]
    obj["dims_status"] = "provisional"
    obj["source"] = "derived from confirmed asset dims (docs/05 A-7.1); no modelsheet exists"
    return obj


def _orient_inward(bm):
    """開いたシェルの法線を**内向き**に揃える。

    `recalc_face_normals` は閉じていない形状では向きが定まらない（外向きにされる）。
    ドームは**内側から見る**ものなので、内部の代表点を基準に実測して必要なら反転する。
    """
    bm.normal_update()
    inside = Vector((0.0, 0.0, DOME_H * 0.35))
    faces = list(bm.faces)
    outward = sum(1 for f in faces if f.normal.dot(inside - f.calc_center_median()) < 0)
    if outward > len(faces) * 0.5:
        bmesh.ops.reverse_faces(bm, faces=faces)
        bm.normal_update()


def _dome_normals_inward(obj):
    """全ポリゴンの法線がドーム内部を向いているか実測する（ビルダー側の保証）。"""
    me = obj.data
    inside = Vector((0.0, 0.0, DOME_H * 0.35))
    bad = 0
    for p in me.polygons:
        if p.normal.dot(inside - p.center) < 0:
            bad += 1
    return bad == 0


def measure(obj):
    me = obj.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    per_mat = {}
    for p in me.polygons:
        name = me.materials[p.material_index].name if me.materials else "?"
        per_mat[name] = per_mat.get(name, 0) + max(0, len(p.vertices) - 2)
    return dict(
        tris=sum(max(0, len(p.vertices) - 2) for p in me.polygons),
        verts=len(me.vertices),
        size=[round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4)],
        z=[round(min(zs), 4), round(max(zs), 4)],
        mats=[m.name if m else None for m in me.materials],
        per_mat={k: per_mat.get(k, 0) for k in MATERIALS},
    )


# --------------------------------------------------------------------------- #

KEYS = ["MOD_floor_tile", "MOD_floor_tile_4m", "MOD_pillar", "MOD_pipe", "MOD_rubble",
        "MOD_cover_block", "MOD_dome_shell"]

report = {}
x = 0.0
for key in KEYS:
    obj = build(key, location=(x, 0, 0))
    x += 3.5 if key != "MOD_dome_shell" else 0.0
    m = measure(obj)

    # --- 検査 ---------------------------------------------------------------
    # ⚠ A-4.3 の教訓: **一律でない指標を全モジュールの合否に使わない。**
    #    原点の規約は floor_tile だけ「上面 z=0」、他は「底面 z=0」。
    #    通過可否・遮蔽は該当するモジュールにだけ課す。
    checks = {
        "within_budget": m["tris"] <= BUDGET[key],
        "materials_3_in_order": m["mats"] == MATERIALS,
        "all_slots_have_faces": all(v > 0 for v in m["per_mat"].values()),
    }
    if key == "MOD_floor_tile_4m":
        checks["walking_surface_at_z0"] = abs(m["z"][1]) < 1e-6
        checks["tile_4m_square"] = (abs(m["size"][0] - TILE4) < 1e-6
                                    and abs(m["size"][1] - TILE4) < 1e-6)
        # 🔴 単価が本体。2 m タイル(21.0 tris/m2)より**一桁軽い**こと
        checks["cheap_per_area"] = (m["tris"] / (TILE4 * TILE4)) < 5.0
    if key == "MOD_floor_tile":
        checks["walking_surface_at_z0"] = abs(m["z"][1]) < 1e-6
        checks["tile_pitch_clears_sweep"] = TILE > SWEEP_SPINNER
        checks["slab_thickness_0.20"] = abs(m["size"][2] - TILE_THICK) < 1e-6
        checks["square_footprint"] = abs(m["size"][0] - m["size"][1]) < 1e-6
    elif key != "MOD_floor_tile_4m":
        checks["base_at_z0"] = abs(m["z"][0]) < 1e-6
    if key == "MOD_rubble":
        # hover_height がどの候補値に決まっても通過できる
        checks["passable_under_any_hover"] = m["size"][2] < HOVER_CANDIDATE[0]
    if key == "MOD_cover_block":
        # どの候補値でも壁であり、かつ機体が隠れる
        checks["wall_under_any_hover"] = m["size"][2] > HOVER_CANDIDATE[1]
        checks["hides_machine"] = m["size"][2] > MACHINE_HEIGHT
        checks["below_crystal_landmark"] = m["size"][2] < CRYS_L
    if key == "MOD_dome_shell":
        r_ap = DOME_R * DOME_APERTURE_RATIO * 0.5
        checks["base_diameter_120m"] = abs(m["size"][0] - DOME_R * 2) < 1e-3
        checks["aperture_ratio_in_range"] = 0.25 <= DOME_APERTURE_RATIO <= 0.35
        checks["apex_above_guardian"] = m["z"][1] > 12.0 * 1.5     # Guardian 12.0m を見上げる
        checks["normals_inward"] = _dome_normals_inward(obj)
    if key in ("MOD_pillar", "MOD_pipe"):
        # 中間層で射線を切る（機体高より十分高い位置に構造がある）
        checks["blocks_line_of_sight"] = m["z"][1] > MACHINE_HEIGHT * 2

    report[key] = {
        "note": NOTE[key],
        "bbox": m["size"], "z_range": m["z"],
        "tris": m["tris"], "budget": BUDGET[key], "verts": m["verts"],
        "tris_per_material": m["per_mat"],
        "checks": checks,
    }

result = {
    "built": KEYS,
    "materials": MATERIALS,
    "anchors_used": {
        "machine_width_m": MACHINE_WIDTH,
        "machine_height_m": MACHINE_HEIGHT,
        "sweep_spinner_m": SWEEP_SPINNER,
        "sweep_worst_m": SWEEP_WORST,
        "warp_frame_height_m": WARP_FRAME_H,
        "crys_l_m": CRYS_L,
    },
    "hover_height_undecided_range": list(HOVER_CANDIDATE),
    "tile_pitch_m": TILE,
    "total_tris": sum(r["tris"] for r in report.values()),
    "modules": report,
    "all_pass": all(all(r["checks"].values()) for r in report.values()),
}
