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
    "MON_CRYSTAL_BEHEMOTH": dict(points=500, height=3.60, span=2.60, budget=15000, kind="ボス"),
}


# --- bmesh ヘルパ ---------------------------------------------------------- #

def _tag(bm, mat, fn):
    """fn() が作った面だけに material_index を付ける。

    ⚠ **`id(f)` で新旧を判定してはいけない**（GC で id が再利用され誤配される）。
    bmesh は面を末尾に追加するので個数で境界を取る。詳細は docs/05 A-5.5。
    """
    bm.faces.ensure_lookup_table()
    n = len(bm.faces)
    fn()
    bm.faces.ensure_lookup_table()
    for i in range(n, len(bm.faces)):
        bm.faces[i].material_index = mat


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


BUILDERS = {
    "MON_CRYSTAL_SPIDER": build_spider,
    "MON_CORE_MINION": build_minion,
    "MON_CRYSTAL_BEHEMOTH": build_behemoth,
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
    for poly in me.polygons:
        t = max(0, len(poly.vertices) - 2)
        per[poly.material_index] = per.get(poly.material_index, 0) + t
    return dict(
        tris=sum(per.values()), verts=len(me.vertices),
        size=[round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4)],
        z=[round(min(zs), 4), round(max(zs), 4)],
        per_material=[per.get(i, 0) for i in range(len(MATERIALS))],
    )


# --------------------------------------------------------------------------- #

KEYS = ["MON_CRYSTAL_SPIDER", "MON_CORE_MINION", "MON_CRYSTAL_BEHEMOTH"]
XPOS = {"MON_CRYSTAL_SPIDER": 0.0, "MON_CORE_MINION": 1.9, "MON_CRYSTAL_BEHEMOTH": 4.6}

report = {}
for key in KEYS:
    obj, p = build(key, location=(XPOS[key], 0, 0))
    m = measure(obj)
    report[key] = {
        "points": p["points"], "kind": p["kind"],
        "target_height": p["height"], "measured": m["size"], "z": m["z"],
        "tris": m["tris"], "verts": m["verts"],
        "per_material": m["per_material"],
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

result = {
    "built": KEYS,
    "materials": MATERIALS,
    "scale_context": {
        "machine_height_m": 0.35, "machine_width_m": 1.35,
        "SEN_EXECRATOR_m": 2.30, "SEN_CRUSHER_WARDEN_m": 2.80,
    },
    "monsters": report,
    "all_pass": all(all(r["checks"].values()) for r in report.values()),
}
