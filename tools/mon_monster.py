"""
PRISMFALL A-6 — モンスター素体 ビルダー（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/mon_monster.py

仕様: docs/05_BlenderAssetSpec.md A-6 / 参照 concept/concept_04_catalog_monsters.png
このパスで作るのは**基準形3体**（SPIDER / MINION / BEHEMOTH）。
型が固まれば残り5体は派生で安く済む（Ric 承認済みの進め方）。

■ 共通モジュール（**これが A-6 全体の効率を決める**）
  torso()              胴体。多面体をつぶした結晶質の塊
  limb()               関節つきの脚/腕。テーパー角柱の連鎖
  crystal_cluster_on() **A-3 の結晶ロジックを再利用**して体表から結晶を生やす
  core()               弱点コア。**独立パーツ**として GLOW_CORE で分離（R-3）

  crystal_cluster_on() は A-3 (tools/gn_crystal.py) と**同じ比率**を使う:
      母数球半径 0.20·S / small 半径 0.110·S × 長さ 0.32·S / hero 0.070·S × 0.78·S
  → 「同じ世界の結晶」に見えることを、数値レベルで保証する。

■ マテリアル（**新規追加なし。既存7種で足りる**）
  METAL_BODY / METAL_SUB / GLOW_CORE / GLOW_LINE / CRYSTAL_NODE
  最後の CRYSTAL_NODE は A-3 と共有 = 結晶の質感が全アセットで揃う。
"""

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_CORE", "GLOW_LINE", "CRYSTAL_NODE"]
M_BODY, M_SUB, M_CORE, M_LINE, M_CRYS = range(5)
PREVIEW_COLLECTION = "PF_MONSTER_PREVIEW"

# --- スケール（設計判断 / 根拠は docs/05 A-6.1）--------------------------- #
#   機体 0.35m < 標準モンスター < SEN_EXECRATOR 2.30m 、ボスは SENTINEL を超えてよい。
#   ポイント値の序列とサイズの序列を一致させる（R-3: 強さは可視化）。
SPEC = {
    "MON_CRYSTAL_SPIDER":   dict(points=10,  height=0.55, span=1.00, budget=2000, kind="小型"),
    "MON_CORE_MINION":      dict(points=15,  height=0.90, span=0.62, budget=2000, kind="小型"),
    "MON_BLINK_WASP":       dict(points=20,  height=0.70, span=1.10, budget=2000, kind="小型"),
    # 🔴 v0.9.9 追加: 第6の型「放射結晶体」。本作初の**逃げる敵**（Neutral・Evasive）。
    #    予算 1,500（Ric 指定）。逃げる性質をシルエットで読ませる（build_harvester 参照）。
    "MON_CRYSTAL_HARVESTER": dict(points=25, height=1.20, span=1.20, budget=1500, kind="小型"),
    "MON_SHIELD_CRAB":      dict(points=35,  height=1.15, span=1.60, budget=5000, kind="中型"),
    "MON_SHARD_GOLEM":      dict(points=30,  height=1.60, span=1.15, budget=5000, kind="中型"),
    "MON_CRYSTAL_BEHEMOTH": dict(points=500, height=3.60, span=2.60, budget=15000, kind="ボス"),
    "MON_APEX_OVERLORD":    dict(points=2000, height=5.20, span=3.80, budget=15000, kind="ボス"),
}
# MON_ENERGY_ORB は **CRYS_S の geometry をそのまま流用**する（新規ゼロ）。
# 専用の .glb は作らない。DT_Monsters.geometry_id = CRYS_S で参照する。
# → 「拾得物 CRYS_S」「敵 ORB」「アイテム ITEM_ENERGY_CRYSTAL」が同一 geometry になるが、
#   区別は **UE のティント/VFX** で行う（docs/05 A-3.4 / A-6.5）。


# --- bmesh ヘルパ ---------------------------------------------------------- #

def _tag(bm, mat, fn):
    """fn() が作った面だけに material_index を付ける。

    🔴 **v0.9.9 改訂**: 旧方式「面の個数で境界を取る」（docs/05 A-5.5）は **Blender 5.1 では不健全**。
    bmesh は 2回目以降の create_* op で**面シーケンスを入れ替える**ことが実測で確認された
    （末尾追加ではない）。個数境界だと既存タグを上書きし、材質が誤配される。
    → **op の戻り値 `verts` から `link_faces` で直接たどる**。新規プリミティブの面は
    新規頂点のみで構成されるため、これが厳密に「作った面」になる。
    （⚠ `id(f)` の**保存**が禁止（GC で再利用）なのであって、生きた参照の即時使用は安全）
    """
    ret = fn()
    seen = set()
    for v in ret["verts"]:
        for f in v.link_faces:
            if f not in seen:
                f.material_index = mat
                seen.add(f)


def _dir_matrix(pos, direction):
    d = Vector(direction)
    if d.length < 1e-9:
        d = Vector((0.0, 0.0, 1.0))
    return Matrix.Translation(pos) @ d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()


def prism(bm, mat, pos, direction, r_base, r_top, length, sides=6):
    """テーパー角柱。根元が pos、direction 方向へ length 伸びる。"""
    m = _dir_matrix(pos, direction) @ Matrix.Translation((0.0, 0.0, length * 0.5))
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=sides,
        radius1=r_base, radius2=r_top, depth=length, matrix=m))


def poly_blob(bm, mat, pos, radius, scale=(1.0, 1.0, 1.0), subdiv=1):
    """多面体の塊。胴体・頭・コアの素。低ポリなので結晶質に見える。"""
    m = Matrix.Translation(pos) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    _tag(bm, mat, lambda: bmesh.ops.create_icosphere(
        bm, subdivisions=subdiv, radius=radius, matrix=m))


# --- 共通モジュール --------------------------------------------------------- #

def torso(bm, pos, radius, scale, subdiv=1, plates=0, plate_mat=M_SUB):
    """胴体。必要なら装甲板を巻く。"""
    poly_blob(bm, M_BODY, pos, radius, scale, subdiv)
    for i in range(plates):
        a = 2.0 * math.pi * i / max(1, plates)
        rr = radius * 0.92
        p = (pos[0] + rr * math.cos(a) * scale[0], pos[1] + rr * math.sin(a) * scale[1], pos[2])
        prism(bm, plate_mat, p, (math.cos(a), math.sin(a), 0.15),
              radius * 0.26, radius * 0.16, radius * 0.30, sides=4)


def limb(bm, mat, base, direction, length, thickness, joints=3, taper=0.62, bend=0.45):
    """関節つきの手足。テーパー角柱を折れ角つきで連鎖させる。

    脚も腕も同じ関数で作る（bend と direction で性格を変える）。
    """
    p = Vector(base)
    d = Vector(direction).normalized()
    seg = length / joints
    r = thickness
    for i in range(joints):
        prism(bm, mat, tuple(p), tuple(d), r, r * taper, seg, sides=6)
        p = p + d * seg
        r *= taper
        # 関節ごとに下（-Z）へ折る = 生物的なシルエットになる
        axis = Vector((-d.y, d.x, 0.0))
        if axis.length < 1e-6:
            axis = Vector((1.0, 0.0, 0.0))
        d = (Matrix.Rotation(bend, 4, axis.normalized()) @ d).normalized()
    return tuple(p)


def crystal_cluster_on(bm, center, S, small=18, hero=3, seed=1, up=(0, 0, 1), spread=1.0):
    """体表から結晶を生やす。**A-3 (tools/gn_crystal.py) と同じ比率を使う。**

        母数球半径 0.20·S / small 半径 0.110·S × 長さ 0.32·S / hero 0.070·S × 0.78·S

    `up` 側に偏らせる（A-3 が上半球だけに撒くのと同じ理由 = 体内側に生やさない）。
    """
    rng = random.Random(seed)
    upv = Vector(up).normalized()
    base_r = 0.20 * S
    n = small + hero
    made = 0
    # フィボナッチ球で均等に方向を取り、up 側だけ残す
    ga = math.pi * (3.0 - math.sqrt(5.0))
    i = 0
    while made < n and i < n * 6:
        t = (i + 0.5) / (n * 1.9)
        z = 1.0 - 2.0 * t
        r_xy = math.sqrt(max(0.0, 1.0 - z * z))
        a = ga * i
        d = Vector((math.cos(a) * r_xy, math.sin(a) * r_xy, z))
        i += 1
        if d.dot(upv) < -0.25:
            continue
        d = (d + upv * (spread - 1.0) * 0.5).normalized()
        is_hero = made >= small
        rb = (0.070 if is_hero else 0.110) * S
        ln = (0.78 if is_hero else 0.32) * S * rng.uniform(0.75, 1.25)
        root = Vector(center) + d * (base_r - 0.30 * ln)
        prism(bm, M_CRYS, tuple(root), tuple(d), rb, 0.0, ln, sides=6)
        made += 1


def core(bm, x, z, front_y, radius, housing=True):
    """弱点コア。**独立パーツ**として GLOW_CORE で分離する（R-3）。

    ⚠ `front_y` には**胴体の前面 Y**を渡すこと。胴体の中心に置くとコアが body に
    埋まって外から見えなくなる（実際にそうなっていた）。コアは前面から
    **半分ほど突き出す**位置に置き、周囲を暗いハウジングで囲んで発光を際立たせる。
    """
    cy = front_y + radius * 0.45          # 前面より外へ（-Y が前方）
    if housing:                            # 暗い縁 = 発光のコントラストを作る
        for i in range(10):
            a = 2.0 * math.pi * i / 10
            p = (x + radius * 1.5 * math.cos(a), front_y + radius * 0.25,
                 z + radius * 1.5 * math.sin(a))
            prism(bm, M_SUB, p, (math.cos(a), -0.55, math.sin(a)),
                  radius * 0.34, radius * 0.22, radius * 0.62, sides=4)
    poly_blob(bm, M_CORE, (x, cy, z), radius, (1.0, 0.85, 1.12), subdiv=1)
    for i in range(8):                     # 発光リング
        a = 2.0 * math.pi * i / 8
        p = (x + radius * 1.18 * math.cos(a), cy - radius * 0.10,
             z + radius * 1.18 * math.sin(a))
        prism(bm, M_LINE, p, (math.cos(a), -0.2, math.sin(a)),
              radius * 0.15, radius * 0.09, radius * 0.40, sides=4)


# --- 基準形3体 -------------------------------------------------------------- #

def build_spider(bm, p):
    """多脚型の基準（10P / 高さ 0.55 m / 脚幅 1.00 m）。低く這う機敏なシルエット。"""
    h, span = p["height"], p["span"]
    body_z = h * 0.60
    br = h * 0.32
    tsc = (1.25, 1.55, 0.72)
    torso(bm, (0, 0, body_z), br, tsc, subdiv=1, plates=6)
    # 8脚: 前後に4対。胴の側面から出て地面へ届く
    reach = span * 0.5
    for side in (-1, 1):
        for k, fy in enumerate((0.62, 0.24, -0.20, -0.58)):
            base = (side * br * 1.05, fy * br * 1.5, body_z)
            out = (side * 0.85, fy * 0.45, -0.30)
            limb(bm, M_SUB, base, out, reach * 1.05, h * 0.055,
                 joints=3, taper=0.66, bend=0.52)
    # 弱点コア: 胴体前面に露出（-Y が前方）
    core(bm, 0.0, body_z + h * 0.03, -br * tsc[1], h * 0.15)
    # 背中の結晶
    crystal_cluster_on(bm, (0, -br * 0.15, body_z + br * 0.45), S=h * 0.85,
                       small=16, hero=3, seed=11, up=(0, -0.25, 1))


def build_minion(bm, p):
    """小型人型の基準（15P / 高さ 0.90 m）。群れで出る。直立シルエット。"""
    h = p["height"]
    hip, chest, head = h * 0.42, h * 0.66, h * 0.86
    tr, tsc = h * 0.19, (1.0, 0.72, 1.25)
    torso(bm, (0, 0, chest), tr, tsc, subdiv=1, plates=5)
    poly_blob(bm, M_BODY, (0, 0, hip), h * 0.13, (1.0, 0.8, 0.85), subdiv=1)
    poly_blob(bm, M_SUB, (0, 0, head), h * 0.095, (0.9, 0.9, 1.1), subdiv=1)
    # 脚2本（外へ開かず真下）
    for side in (-1, 1):
        limb(bm, M_SUB, (side * h * 0.085, 0, hip - h * 0.02), (side * 0.18, 0, -1.0),
             h * 0.42, h * 0.045, joints=2, taper=0.78, bend=0.12)
    # 腕2本（やや前方へ）
    for side in (-1, 1):
        limb(bm, M_SUB, (side * h * 0.17, 0, chest + h * 0.05), (side * 0.62, 0.25, -0.72),
             h * 0.40, h * 0.038, joints=3, taper=0.70, bend=0.30)
    # 弱点コア: 胸の正面（最も読みやすい位置）
    core(bm, 0.0, chest, -tr * tsc[1], h * 0.105)
    # 肩から背へ結晶（頭を覆いすぎないよう後方寄りに）
    crystal_cluster_on(bm, (0, h * 0.09, chest + h * 0.11), S=h * 0.58,
                       small=14, hero=3, seed=23, up=(0, 0.55, 0.9))


def build_behemoth(bm, p):
    """ボス素体の基準（B-01 / 500P / 高さ 3.60 m）。**見上げる存在**。

    B-02 / B-03 はこの形のキットバッシュ派生で作る（docs/05 A-6）。
    """
    h, span = p["height"], p["span"]
    hip, chest, crown = h * 0.46, h * 0.70, h * 0.90
    tr, tsc = h * 0.20, (1.5, 1.0, 1.15)
    torso(bm, (0, 0, chest), tr, tsc, subdiv=2, plates=10)
    poly_blob(bm, M_BODY, (0, 0, hip), h * 0.17, (1.35, 1.05, 0.9), subdiv=2)
    poly_blob(bm, M_SUB, (0, 0, crown), h * 0.10, (1.15, 1.0, 0.95), subdiv=1)
    # 太い2脚（地面まで）
    for side in (-1, 1):
        limb(bm, M_BODY, (side * h * 0.115, 0, hip - h * 0.03), (side * 0.22, 0, -1.0),
             h * 0.46, h * 0.070, joints=3, taper=0.80, bend=0.16)
    # 長い2腕（威圧的に外へ張る。地面近くまで届かせて「圧」を出す）
    for side in (-1, 1):
        limb(bm, M_BODY, (side * h * 0.27, 0, chest + h * 0.06),
             (side * 0.72, 0.14, -0.62), span * 0.56, h * 0.062,
             joints=4, taper=0.80, bend=0.24)
    # 弱点コア: 胸に**大きく**露出。見上げる角度から見える位置に置く（ボス戦の焦点）
    core(bm, 0.0, chest - h * 0.01, -tr * tsc[1], h * 0.115)
    # 結晶を厚く盛る（ボスの「格」はここで出す）
    crystal_cluster_on(bm, (0, h * 0.06, crown - h * 0.03), S=h * 0.52,
                       small=22, hero=5, seed=41, up=(0, 0.2, 1))
    crystal_cluster_on(bm, (0, h * 0.10, chest + h * 0.06), S=h * 0.46,
                       small=20, hero=4, seed=42, up=(0, 0.55, 0.85))
    for side in (-1, 1):
        crystal_cluster_on(bm, (side * h * 0.20, 0, chest + h * 0.09), S=h * 0.34,
                           small=12, hero=3, seed=50 + side, up=(side * 0.6, 0, 1))


def wing(bm, mat, base, direction, length, chord, thickness):
    """薄い羽。飛行型の識別子。低ポリの平板（結晶質の翼）。"""
    d = Vector(direction).normalized()
    m = (_dir_matrix(base, d) @ Matrix.Translation((0.0, 0.0, length * 0.5))
         @ Matrix.Diagonal((chord, thickness, length, 1.0)))
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=4,
        radius1=0.62, radius2=0.16, depth=1.0, matrix=m))


def build_wasp(bm, p):
    """飛行型の基準（20P / 全高 0.70 m / 翼幅 1.10 m）。SPIDER の胴を流用して羽を足す。

    ⚠ **原点は他アセットと同じく底面 z=0**（浮遊高さはメッシュに焼かない）。
    「Blender は形、UE は挙動」（CLAUDE.md §5）に従い、浮遊高さは
    UE の spawn パラメータで持つ。ここで焼くと配置規約が飛行型だけ例外になる。
    """
    h, span = p["height"], p["span"]
    thorax_z = h * 0.60
    tr, tsc = h * 0.24, (0.95, 1.45, 0.80)
    torso(bm, (0, 0, thorax_z), tr, tsc, subdiv=1, plates=5)          # 胸部（SPIDER の胴と同型）
    poly_blob(bm, M_BODY, (0, tr * 1.45, thorax_z - h * 0.04), h * 0.17,
              (0.85, 1.5, 0.78), subdiv=1)                            # 腹部
    # 4枚の羽（上下2対）— 飛行型の識別子
    # 🔴 v0.9.9 是正: 旧値 (0.52, 0.40) では実測差し渡しが **1.59 m** になり、
    #    設計 span 1.10 を **+45% 逸脱**していた（当時の検査は高さしか見ておらず素通り）。
    #    これが HARVESTER(25P) の序列窓を潰したため、仕様値へ是正（Ric 裁定 2026-08-13）。
    #    翼長を縮め、実測差し渡し ≈ 1.10 に合わせる。`extent_matches_record` 検査で再発を防ぐ。
    for side in (-1, 1):
        for k, (lift, ln) in enumerate(((0.55, 0.20), (0.22, 0.15))):
            wing(bm, M_CRYS, (side * tr * 0.85, -h * 0.02 + k * h * 0.10, thorax_z + h * 0.10),
                 (side * 0.92, 0.22, lift), span * ln, h * 0.24, h * 0.020)
    # 短い6脚（畳んでいる = 地に降りない生き物）
    for side in (-1, 1):
        for fy in (0.45, 0.05, -0.35):
            limb(bm, M_SUB, (side * tr * 0.75, fy * tr, thorax_z - h * 0.06),
                 (side * 0.55, fy * 0.5, -0.85), h * 0.24, h * 0.030,
                 joints=2, taper=0.66, bend=0.55)
    core(bm, 0.0, thorax_z, -tr * tsc[1], h * 0.105)
    crystal_cluster_on(bm, (0, tr * 0.2, thorax_z + tr * 0.55), S=h * 0.60,
                       small=12, hero=3, seed=61, up=(0, 0.2, 1))


def build_golem(bm, p):
    """中型の基準（30P / 高さ 1.60 m）。MINION を中型化し、**弱点コアを大きく可視化**する。

    manifest の仕様「弱点コア可視」を満たすため、コア半径を MINION より相対的に大きくし、
    胸を前へ突き出してコアが遮られないようにする。
    """
    h = p["height"]
    hip, chest, head = h * 0.40, h * 0.64, h * 0.86
    tr, tsc = h * 0.21, (1.20, 0.82, 1.15)
    torso(bm, (0, 0, chest), tr, tsc, subdiv=2, plates=8)
    poly_blob(bm, M_BODY, (0, 0, hip), h * 0.17, (1.15, 0.9, 0.9), subdiv=1)
    poly_blob(bm, M_SUB, (0, 0, head), h * 0.085, (0.95, 0.95, 1.05), subdiv=1)
    for side in (-1, 1):
        limb(bm, M_BODY, (side * h * 0.105, 0, hip - h * 0.02), (side * 0.20, 0, -1.0),
             h * 0.40, h * 0.058, joints=2, taper=0.80, bend=0.14)
    for side in (-1, 1):
        limb(bm, M_BODY, (side * h * 0.20, 0, chest + h * 0.05), (side * 0.72, 0.20, -0.66),
             h * 0.46, h * 0.050, joints=3, taper=0.76, bend=0.28)
    # ★ 弱点コア: MINION(h*0.105) より相対的に大きい h*0.125。中型の「教材」役
    core(bm, 0.0, chest, -tr * tsc[1], h * 0.125)
    crystal_cluster_on(bm, (0, h * 0.08, chest + h * 0.12), S=h * 0.66,
                       small=18, hero=4, seed=71, up=(0, 0.5, 0.9))
    for side in (-1, 1):
        crystal_cluster_on(bm, (side * h * 0.17, 0, chest + h * 0.08), S=h * 0.34,
                           small=8, hero=2, seed=75 + side, up=(side * 0.7, 0, 0.8))


def build_crab(bm, p):
    """装甲/甲殻型の基準（35P / 高さ 1.15 m / 幅 1.60 m）。SPIDER に甲殻を被せる。

    ⚠ **甲殻は正面からコアを隠す。** これは仕様として成立する（R-3 と両立する）:
      「正面耐性↑ = AngleFactor の教材」（manifest）を形で表しているため。
      **弱点は消えていない — 側面と上面からは露出している。**
      「正面はダメ、回り込め」という情報がシルエットだけで読めるのが狙い。
    """
    h, span = p["height"], p["span"]
    body_z = h * 0.46
    br = h * 0.30
    tsc = (1.55, 1.30, 0.72)
    torso(bm, (0, 0, body_z), br, tsc, subdiv=1, plates=6)
    # 甲殻: 上と正面を覆う大きなドーム。側面と後方は開いている
    poly_blob(bm, M_SUB, (0, -br * 0.30, body_z + h * 0.10), br * 1.28,
              (1.30, 1.15, 0.62), subdiv=2)
    # 正面のシールド板（さらに正面を厚くする）
    for k, sx in enumerate((-0.55, 0.0, 0.55)):
        prism(bm, M_SUB, (sx * br * 1.5, -br * 1.42, body_z + h * 0.04), (0, -1, 0.18),
              br * 0.42, br * 0.30, br * 0.34, sides=6)
    # 6脚（横に広く張る）
    for side in (-1, 1):
        for fy in (0.55, 0.05, -0.50):
            limb(bm, M_SUB, (side * br * 1.35, fy * br * 1.2, body_z - h * 0.02),
                 (side * 0.95, fy * 0.35, -0.42), span * 0.36, h * 0.042,
                 joints=3, taper=0.70, bend=0.42)
    # ★ 弱点コア: **側面**に露出（正面は甲殻で覆われている）
    #   ⚠ 甲殻の横幅（br*1.28*1.30 ≒ br*1.66）より**外側**に出すこと。
    #     内側に置くと殻に隠れて側面からも見えず、R-3 を満たさない（実際にそうなっていた）。
    for side in (-1, 1):
        core(bm, side * br * 1.92, body_z - h * 0.01, 0.0, h * 0.095, housing=True)
    crystal_cluster_on(bm, (0, br * 0.35, body_z + br * 0.75), S=h * 0.58,
                       small=14, hero=3, seed=81, up=(0, 0.35, 1))


def build_apex(bm, p):
    """最終ボス B-04（2000P / 高さ 5.20 m）。BEHEMOTH の別格化。

    BEHEMOTH 3.60 m を **1.44 倍**超える。腕を4本に増やし、結晶を最も厚く盛る。
    終盤の焦点なので「格が違う」ことがシルエットだけで分かること。
    """
    h, span = p["height"], p["span"]
    hip, chest, crown = h * 0.44, h * 0.68, h * 0.90
    tr, tsc = h * 0.20, (1.55, 1.0, 1.20)
    torso(bm, (0, 0, chest), tr, tsc, subdiv=2, plates=12)
    poly_blob(bm, M_BODY, (0, 0, hip), h * 0.175, (1.40, 1.05, 0.92), subdiv=2)
    poly_blob(bm, M_SUB, (0, 0, crown), h * 0.105, (1.15, 1.0, 1.0), subdiv=2)
    for side in (-1, 1):
        limb(bm, M_BODY, (side * h * 0.115, 0, hip - h * 0.03), (side * 0.24, 0, -1.0),
             h * 0.44, h * 0.072, joints=3, taper=0.82, bend=0.15)
    # ★ 腕4本（上下2対）= BEHEMOTH との決定的な差
    for side in (-1, 1):
        for k, (zz, dz, ln) in enumerate(((0.09, -0.55, 0.58), (-0.02, -0.30, 0.46))):
            limb(bm, M_BODY, (side * h * 0.27, 0, chest + h * zz),
                 (side * 0.78, 0.12, dz), span * ln, h * (0.062 - k * 0.012),
                 joints=4, taper=0.80, bend=0.22)
    core(bm, 0.0, chest - h * 0.01, -tr * tsc[1], h * 0.125)
    crystal_cluster_on(bm, (0, h * 0.06, crown), S=h * 0.62, small=26, hero=7, seed=91, up=(0, 0.15, 1))
    crystal_cluster_on(bm, (0, h * 0.11, chest + h * 0.07), S=h * 0.50,
                       small=22, hero=5, seed=92, up=(0, 0.55, 0.85))
    for side in (-1, 1):
        crystal_cluster_on(bm, (side * h * 0.21, 0, chest + h * 0.11), S=h * 0.40,
                           small=14, hero=4, seed=95 + side, up=(side * 0.65, 0, 0.9))
        crystal_cluster_on(bm, (side * h * 0.14, 0, hip + h * 0.05), S=h * 0.28,
                           small=8, hero=2, seed=97 + side, up=(side * 0.7, 0, 0.5))


def build_harvester(bm, p):
    """第6の型「放射結晶体」（25P / 全高 1.2 m / 予算 1,500）。本作初の**逃げる敵**。

    🔴 R-3: **逃げる性質がシルエットで読める**こと（Ric 指示 2026-08-13）:
      1. 結晶を**後方(+Y)へ彗星の尾のように流す** → 移動方向が形で分かる
      2. **弱点コアは尾側(+Y)に露出** → 「追う→追いつく→背後を取る」の報酬構造と造形が一致
      3. 前方(-Y)は**短い結晶の殻** → 正面からは通りにくい印象（判定は DT 側・視覚言語として）

    ⚠ **軸の規約**: このプロジェクトは **-Y が前方**（core() の規約 / 既存7体すべて同じ）。
      よって「後方偏在」= **結晶重心の Y が正**。裁定の例示「重心 Y < −0.05」は
      前方=-Y の規約では **Y > +0.05** に対応する（意図=後方偏在が正典。軸符号は規約に従う）。
      検査 `crystal_rear_bias` はこの向きで判定する。
    """
    h = p["height"]
    bz = h * 0.46
    br = h * 0.155
    # 胴体: 前後にやや伸びた結晶質の核（装甲板なし = 生き物ではなく「結晶の群れ」感）
    torso(bm, (0, 0, bz), br, (1.00, 1.30, 0.92), subdiv=1, plates=0)
    # 前方の殻: 短く密な結晶で覆う（hero なし = 前は「刺さらない」印象）
    crystal_cluster_on(bm, (0, -br * 0.70, bz), S=h * 0.26,
                       small=10, hero=0, seed=131, up=(0, -1.0, 0.30))
    # クレスト: 頂部の結晶（後傾）。全高 1.2 の背丈をここで作る =
    # 尾を水平に寝かせても height 正規化で全体が膨らまないようにする
    crystal_cluster_on(bm, (0, br * 0.45, bz + br * 0.85), S=h * 0.50,
                       small=6, hero=2, seed=134, up=(0, 0.50, 0.87), spread=1.3)
    # 尾: 後方(+Y)へほぼ水平に流す（彗星の尾）。spread で後方に**絞る**
    # （絞らないと半球いっぱいに散って横幅が出る = 彗星ではなくウニに見える）
    crystal_cluster_on(bm, (0, br * 0.55, bz + h * 0.02), S=h * 0.46,
                       small=8, hero=3, seed=132, up=(0, 0.88, 0.30), spread=1.7)
    crystal_cluster_on(bm, (0, br * 1.05, bz + h * 0.04), S=h * 0.34,
                       small=6, hero=2, seed=133, up=(0, 0.96, 0.16), spread=1.7)
    # 下面の推進スパイク（前下がり = 進行方向の補強。小さく安い）
    for side in (-1, 1):
        for fy in (0.2, -0.3):
            prism(bm, M_SUB, (side * br * 0.55, fy * br, bz - br * 0.75),
                  (side * 0.25, -0.35, -0.9), h * 0.035, 0.0, h * 0.16, sides=4)
    # ★ 弱点コア: **尾側(+Y)・尾の付け根の下**に露出。尾は上後方へ流れるので
    #   後方から見ると尾の下にコアが見える = 追いついた者が背後から撃てる。
    #   （core() は -Y 前面用に符号が固定されているため、ここで +Y 向きに展開する）
    r = h * 0.095
    cz = bz - h * 0.05
    surf_y = br * 1.30                       # 胴体後面
    cy = surf_y - r * 0.45                   # 後面から半分突き出す（core() の鏡像）
    for i in range(8):                       # 暗いハウジング = 発光のコントラスト
        a = 2.0 * math.pi * i / 8
        pp = (r * 1.5 * math.cos(a), surf_y - r * 0.25, cz + r * 1.5 * math.sin(a))
        prism(bm, M_SUB, pp, (math.cos(a), 0.55, math.sin(a)),
              r * 0.34, r * 0.22, r * 0.62, sides=4)
    poly_blob(bm, M_CORE, (0.0, cy + r * 0.90, cz), r, (1.0, 1.12, 0.85), subdiv=1)
    for i in range(8):                       # 発光リング
        a = 2.0 * math.pi * i / 8
        pp = (r * 1.18 * math.cos(a), cy + r * 0.10, cz + r * 1.18 * math.sin(a))
        prism(bm, M_LINE, pp, (math.cos(a), 0.2, math.sin(a)),
              r * 0.15, r * 0.09, r * 0.40, sides=4)


BUILDERS = {
    "MON_CRYSTAL_SPIDER": build_spider,
    "MON_CORE_MINION": build_minion,
    "MON_BLINK_WASP": build_wasp,
    "MON_CRYSTAL_HARVESTER": build_harvester,
    "MON_SHIELD_CRAB": build_crab,
    "MON_SHARD_GOLEM": build_golem,
    "MON_CRYSTAL_BEHEMOTH": build_behemoth,
    "MON_APEX_OVERLORD": build_apex,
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
    p = SPEC[key]
    old = bpy.data.objects.get(key)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    for me in list(bpy.data.meshes):
        if (me.name == key or me.name.startswith(key + ".")) and me.users == 0:
            bpy.data.meshes.remove(me)

    bm = bmesh.new()
    BUILDERS[key](bm, p)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # 足が地面を突き抜けている分を持ち上げ、底面を z=0 に合わせる
    zmin = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -zmin))
    # 目標全高にスケール（手足の伸び方で誤差が出るため最後に正規化する）
    zmax = max(v.co.z for v in bm.verts)
    if zmax > 1e-9:
        k = p["height"] / zmax
        bmesh.ops.scale(bm, verts=bm.verts, vec=(k, k, k))

    mesh = bpy.data.meshes.new(key)
    mesh.name = key
    bm.to_mesh(mesh)
    bm.free()
    for m in _materials():
        mesh.materials.append(m)
    for poly in mesh.polygons:
        poly.use_smooth = False

    obj = bpy.data.objects.new(key, mesh)
    obj.name = key
    obj.location = location
    _collection().objects.link(obj)
    obj["points"] = p["points"]
    obj["height_m"] = p["height"]
    obj["kind"] = p["kind"]
    obj["dims_status"] = "provisional"
    obj["source"] = "PROVISIONAL - scale is a design decision (docs/05 A-6.1), not measured"
    return obj, p


def measure(obj):
    me = obj.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    per = {}
    csum, cn = Vector((0.0, 0.0, 0.0)), 0
    for poly in me.polygons:
        t = max(0, len(poly.vertices) - 2)
        per[poly.material_index] = per.get(poly.material_index, 0) + t
        # 結晶（CRYSTAL_NODE）の重心 = 頂点平均。後方偏在（Evasive の造形意図）の検査に使う
        if poly.material_index == M_CRYS:
            for vi in poly.vertices:
                csum += me.vertices[vi].co
                cn += 1
    return dict(
        tris=sum(per.values()), verts=len(me.vertices),
        size=[round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4)],
        z=[round(min(zs), 4), round(max(zs), 4)],
        per_material=[per.get(i, 0) for i in range(len(MATERIALS))],
        crystal_centroid=[round(c, 4) for c in (csum / cn)] if cn else None,
    )


# --------------------------------------------------------------------------- #

#  P1 で作る素体は8体（+ MON_ENERGY_ORB は CRYS_S 流用でここでは作らない）。
KEYS = ["MON_CRYSTAL_SPIDER", "MON_CORE_MINION", "MON_BLINK_WASP", "MON_CRYSTAL_HARVESTER",
        "MON_SHIELD_CRAB", "MON_SHARD_GOLEM", "MON_CRYSTAL_BEHEMOTH", "MON_APEX_OVERLORD"]
#  ポイント順に左から並べる（サイズ序列 = ポイント序列 の検証がしやすい）
XPOS = {"MON_CRYSTAL_SPIDER": 0.0, "MON_CORE_MINION": 1.5, "MON_BLINK_WASP": 3.0,
        "MON_CRYSTAL_HARVESTER": 4.4, "MON_SHARD_GOLEM": 5.9, "MON_SHIELD_CRAB": 8.0,
        "MON_CRYSTAL_BEHEMOTH": 10.8, "MON_APEX_OVERLORD": 15.0}

report = {}
for key in KEYS:
    obj, p = build(key, location=(XPOS[key], 0, 0))
    m = measure(obj)
    report[key] = {
        "points": p["points"], "kind": p["kind"],
        "target_height": p["height"], "measured": m["size"], "z": m["z"],
        "tris": m["tris"], "verts": m["verts"],
        "per_material": m["per_material"],
        "crystal_centroid": m["crystal_centroid"],
        "checks": {
            "height_exact": abs(m["size"][2] - p["height"]) < 1e-3,
            "base_at_z0": abs(m["z"][0]) < 1e-5,
            "within_budget": m["tris"] <= p["budget"],
            "materials_5_in_order": [x.name for x in obj.data.materials] == MATERIALS,
            "every_material_has_faces": all(v > 0 for v in m["per_material"]),
            # 弱点コアは独立パーツだが、全体の一部に留まること（誤配検知）
            "core_share_ok": m["per_material"][2] <= 0.25 * max(1, m["tris"]),
            # 結晶が体表にちゃんと生えていること（世界観の共通言語）
            "has_crystal_growth": m["per_material"][4] > 0.10 * max(1, m["tris"]),
        },
    }
    # 🔴 Evasive（逃げる敵）の造形意図検査: 結晶の重心が**後方(+Y)** に偏っていること。
    #    「後方偏在」が正典（Ric 裁定 2026-08-13）。-Y が前方の規約なので Y > +0.05 が合格。
    if key == "MON_CRYSTAL_HARVESTER":
        report[key]["checks"]["crystal_rear_bias"] = (
            m["crystal_centroid"] is not None and m["crystal_centroid"][1] > 0.05)

# --- ★ R-3 の全体検査: 「強さは可視化」= サイズ序列とポイント序列が一致すること
#
#   ⚠ 比較に使うのは **高さではなく最大差し渡し（bbox の最大辺）**。
#      飛行型は翼で横に広く、甲殻型は横に広い。高さだけで測ると
#      WASP(20P) < MINION(15P)、CRAB(35P) < GOLEM(30P) と序列が逆転して見えるが、
#      **画面上の「存在感」は最大差し渡しで決まる**ので、そちらが正しい指標。
ORB_EXTENT = 0.30      # MON_ENERGY_ORB は CRYS_S 流用（設置面 0.30 m）
order = [("MON_ENERGY_ORB", 5, ORB_EXTENT)]
order += [(k, report[k]["points"], max(report[k]["measured"])) for k in KEYS]
order.sort(key=lambda t: t[1])
monotonic = all(order[i][2] <= order[i + 1][2] + 1e-6 for i in range(len(order) - 1))

result = {
    "built": KEYS,
    "materials": MATERIALS,
    "scale_context": {
        "machine_height_m": 0.35, "machine_width_m": 1.35,
        "SEN_EXECRATOR_m": 2.30, "SEN_CRUSHER_WARDEN_m": 2.80,
    },
    "monsters": report,
    "r3_size_order": {
        "metric": "max bbox extent (not height)",
        "rows": [{"key": k, "points": p, "extent": round(e, 3)} for k, p, e in order],
        "monotonic_with_points": monotonic,
    },
    "all_pass": all(all(r["checks"].values()) for r in report.values()) and monotonic,
}
