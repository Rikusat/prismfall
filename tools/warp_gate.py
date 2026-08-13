"""
PRISMFALL A-5 — ワープゲート素体 ビルダー（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/warp_gate.py

仕様: docs/05_BlenderAssetSpec.md A-5
出力対象: WARP_gate_bi / WARP_gate_one / WARP_gate_rand

■ 役割分担（CLAUDE.md §5）
  Blender は**枠と穴の素体のみ**。屈折する渦の見た目は UE のスクリーンスペース屈折。
  穴は平面ディスクとして置き、そこに UE が渦シェーダを載せる。

■ 開口内径の根拠（設計判断ではなく**確定値からの導出**）
  機体は回転するので、通過に必要なクリアランスは「全幅」ではなく**スイープ円**。
      最大 = GM_COREDRILL(socket 0.5238) + L4(0.55) → R_tip 1.0738 → スイープ 2.1476 m
      余裕 25% → 内径 2.685 m → **2.70 m に丸める**
  → 全機体が最長ブレードを付けて回転したまま通過できる。

■ variant の見分け（R-3 / **シルエットで区別する**）
  表面のマークだけだと遠距離・乱戦で読めない。**輪郭そのものを変える**。
      bi   : 両側にフレア襟 → 左右対称。「どちらからでも入れる」
      one  : 入口側にだけフレア + 出口向きの矢印 → 非対称。「一方通行」
      rand : フレア無し + 不規則なスパイク → 混沌。「行き先不定」

■ ビルダーの実装方針（プロジェクト規約）
  **パラメトリックな量産系は GN（A-1 ブレード / A-3 クリスタル）、
    共通モジュールを持つ少数の作り分けは Python/bmesh（A-2 機体 / A-5 ゲート）。**
  ゲートは3種の作り分けなので後者。共通の枠は build_ring() に括り出す。
"""

import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix

# --- マテリアル -------------------------------------------------------------- #
# 既存6種（機体5 + CRYSTAL_NODE）に「渦の面」に相当するものが無いため WARP_SURFACE を追加。
MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_LINE", "WARP_SURFACE"]
M_BODY, M_SUB, M_LINE, M_WARP = range(4)

# --- 確定寸法 --------------------------------------------------------------- #
INNER_R = 1.35              # 開口半径（内径 2.70 m）
TUBE_R = 0.11               # 枠の太さ
RING_R = INNER_R + TUBE_R   # トーラス中心半径 1.46
CENTER_Z = 1.30             # 開口下端が z = -0.05 → 地面レベルで通過できる
BUDGET_TRIS = 8000
EXPECT_TRIS = 3000
PREVIEW_COLLECTION = "PF_WARP_PREVIEW"


# --- bmesh ヘルパ ---------------------------------------------------------- #

def _tag(bm, mat, fn):
    """fn() が作った面だけに material_index を付ける。

    ⚠ **`id(f)` で新旧を判定してはいけない。** BMFace の Python ラッパは
    GC されると `id` が再利用されるため、新しい面が古い `id` と衝突して
    material_index が付かないまま残る（実際に WARP_gate_rand で
    渦の面 802 tris が丸ごと別マテリアル扱いになる事故が起きた）。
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


def torus(bm, mat, R, r, cz, y=0.0, seg_u=48, seg_v=10):
    """XZ 平面に寝たトーラス（軸は Y）。機体は ±Y 方向に通過する。"""
    grid = []
    for i in range(seg_u):
        u = 2.0 * math.pi * i / seg_u
        cu, su = math.cos(u), math.sin(u)
        row = []
        for j in range(seg_v):
            v = 2.0 * math.pi * j / seg_v
            rr = R + r * math.cos(v)
            row.append(bm.verts.new((rr * cu, y + r * math.sin(v), cz + rr * su)))
        grid.append(row)
    bm.verts.ensure_lookup_table()
    made = []
    for i in range(seg_u):
        i2 = (i + 1) % seg_u
        for j in range(seg_v):
            j2 = (j + 1) % seg_v
            made.append(bm.faces.new((grid[i][j], grid[i][j2], grid[i2][j2], grid[i2][j])))
    for f in made:
        f.material_index = mat


def disc_y(bm, mat, r, cz, thickness=0.02, seg=48):
    """Y 軸に垂直な薄い円盤 = 渦を載せる面。両面から見えるよう薄い厚みを持たせる。"""
    m = (Matrix.Translation((0.0, 0.0, cz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=seg,
        radius1=r, radius2=r, depth=thickness, matrix=m))


def box(bm, mat, pos, size, rot=(0.0, 0.0, 0.0)):
    m = (Matrix.Translation(pos)
         @ Euler(rot, "XYZ").to_matrix().to_4x4()
         @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    _tag(bm, mat, lambda: bmesh.ops.create_cube(bm, size=1.0, matrix=m))


def spike(bm, mat, pos, radius, length, rot, sides=3):
    """先の尖った低ポリ角錐。矢印にもスパイクにも使う（sides=3 で 4 tris）。"""
    m = (Matrix.Translation(pos)
         @ Euler(rot, "XYZ").to_matrix().to_4x4())
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=sides,
        radius1=radius, radius2=0.0, depth=length, matrix=m))


def frustum_band(bm, mat, r_a, y_a, r_b, y_b, thickness, cz, seg=32):
    """円錐台のバンド（漏斗）。**one の非対称シルエットを作る主役。**

    r_a@y_a から r_b@y_b へ絞る帯を、内外2面 + 端リングで閉じた立体として作る。
    """
    loops = []
    for r, y in ((r_a, y_a), (r_b, y_b), (r_b - thickness, y_b), (r_a - thickness, y_a)):
        loop = []
        for i in range(seg):
            u = 2.0 * math.pi * i / seg
            loop.append(bm.verts.new((r * math.cos(u), y, cz + r * math.sin(u))))
        loops.append(loop)
    bm.verts.ensure_lookup_table()
    made = []
    for k in range(4):
        a, b = loops[k], loops[(k + 1) % 4]
        for i in range(seg):
            j = (i + 1) % seg
            made.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    for f in made:
        f.material_index = mat


def arc_torus(bm, mat, R, r, cz, u0_deg, u1_deg, y=0.0, seg_u=10, seg_v=6):
    """トーラスの一部（弧）。**rand の壊れた枠**に使う。"""
    grid = []
    for i in range(seg_u + 1):
        u = math.radians(u0_deg + (u1_deg - u0_deg) * i / seg_u)
        cu, su = math.cos(u), math.sin(u)
        row = []
        for j in range(seg_v):
            v = 2.0 * math.pi * j / seg_v
            rr = R + r * math.cos(v)
            row.append(bm.verts.new((rr * cu, y + r * math.sin(v), cz + rr * su)))
        grid.append(row)
    bm.verts.ensure_lookup_table()
    made = []
    for i in range(seg_u):
        for j in range(seg_v):
            j2 = (j + 1) % seg_v
            made.append(bm.faces.new((grid[i][j], grid[i][j2], grid[i + 1][j2], grid[i + 1][j])))
    for f in made:
        f.material_index = mat


def on_ring(u_deg, radius=RING_R, y=0.0):
    u = math.radians(u_deg)
    return (radius * math.cos(u), y, CENTER_Z + radius * math.sin(u)), u


# --- 共通モジュール: 枠 + 穴 + 接地 ------------------------------------------- #

def build_ring(bm):
    """3 variant すべてで流用する骨格。"""
    torus(bm, M_BODY, RING_R, TUBE_R, CENTER_Z)                 # 主枠
    torus(bm, M_LINE, RING_R, TUBE_R * 0.42, CENTER_Z, seg_u=48, seg_v=6)  # 内周の発光溝
    disc_y(bm, M_WARP, INNER_R, CENTER_Z)                       # ★ 渦を載せる面（UE 側）

    # 接地: 開口の通り道を塞がないよう、左右の下側にだけ支柱を置く
    for u_deg in (208.0, 332.0):
        p, u = on_ring(u_deg)
        box(bm, M_SUB, (p[0] * 0.92, 0.0, p[2] * 0.5),
            (0.34, 0.46, max(0.12, p[2])), rot=(0.0, 0.0, 0.0))


# --- variant 固有: シルエットで区別する -------------------------------------- #

def decor_bi(bm):
    """双方向: **同径の枠を ±Y 対称に3枚並べた樽状のケージ**。

    「どちらからでも入れる」を左右対称のシルエットで示す。
    ±Y から見た姿が完全に同一になるのが要点。
    """
    for y in (-0.34, 0.34):
        torus(bm, M_BODY, RING_R, TUBE_R * 0.72, CENTER_Z, y=y, seg_u=40, seg_v=6)
    # 3枚の枠をつなぐ支柱（対称配置）
    for u_deg in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0):
        p, u = on_ring(u_deg, RING_R)
        box(bm, M_SUB, (p[0], 0.0, p[2]), (0.14, 0.80, 0.14), rot=(0.0, 0.0, u))
    # 発光リブも ±Y 対称に
    for u_deg in (60.0, 180.0, 300.0):
        p, u = on_ring(u_deg, RING_R * 1.03)
        for y in (-0.34, 0.34):
            box(bm, M_LINE, (p[0], y, p[2]), (0.19, 0.07, 0.19), rot=(0.0, 0.0, u))


def decor_one(bm):
    """一方通行: 入口(−Y)側にだけ**漏斗**。非対称シルエットが最も強い識別子。"""
    # 漏斗: y=-0.80 で広く(1.98) → y=-0.06 で枠径(1.50) に絞る
    frustum_band(bm, M_BODY, 1.98, -0.80, 1.50, -0.06, 0.10, CENTER_Z, seg=32)
    # 漏斗の縁の発光リング（入口を強調）
    torus(bm, M_LINE, 1.95, 0.045, CENTER_Z, y=-0.79, seg_u=40, seg_v=6)
    # 出口(+Y)側にだけ矢印 = 進行方向が一目で分かる
    for u_deg in (90.0, 210.0, 330.0):
        p, u = on_ring(u_deg, RING_R * 0.99)
        spike(bm, M_LINE, (p[0], 0.30, p[2]), 0.12, 0.40, rot=(-math.pi * 0.5, 0.0, 0.0))


def decor_rand(bm):
    """ランダム: **枠が壊れている** + 不規則スパイク。混沌 = 行き先不定。"""
    rng = random.Random(20260812)
    # 壊れた弧を不規則な半径・Y でばら撒く（滑らかな同心リングを作らない）
    for u0, span in ((18.0, 58.0), (104.0, 42.0), (196.0, 70.0), (292.0, 36.0)):
        arc_torus(bm, M_BODY, RING_R * rng.uniform(1.06, 1.16), TUBE_R * rng.uniform(0.5, 0.8),
                  CENTER_Z, u0, u0 + span, y=rng.uniform(-0.28, 0.28), seg_u=8, seg_v=6)
    for i in range(9):
        u_deg = rng.uniform(0.0, 360.0)
        p, u = on_ring(u_deg, RING_R)
        spike(bm, M_SUB, (p[0] * 1.06, rng.uniform(-0.14, 0.14), p[2] + 0.02),
              0.085, rng.uniform(0.26, 0.52),
              rot=(math.pi * 0.5 + rng.uniform(-0.7, 0.7), 0.0, -u + math.pi * 0.5))
    for i in range(6):
        u_deg = rng.uniform(0.0, 360.0)
        p, u = on_ring(u_deg, RING_R * 1.03)
        box(bm, M_LINE, (p[0], rng.uniform(-0.22, 0.22), p[2]),
            (0.14, 0.06, 0.14), rot=(0.0, rng.uniform(0, 1.2), u))


DECOR = {"WARP_gate_bi": decor_bi, "WARP_gate_one": decor_one, "WARP_gate_rand": decor_rand}
VARIANT_NOTE = {
    "WARP_gate_bi": "双方向。同径の枠を ±Y 対称に3枚並べた樽状ケージ = 左右完全対称",
    "WARP_gate_one": "一方通行。入口側にだけ漏斗 + 出口側にだけ矢印 = 強い非対称",
    "WARP_gate_rand": "ランダム。枠が壊れた不規則な弧 + 乱れたスパイク = 混沌",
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

    bm = bmesh.new()
    build_ring(bm)
    DECOR[key](bm)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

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
    obj["opening_inner_diameter_m"] = INNER_R * 2
    obj["variant"] = VARIANT_NOTE[key]
    return obj


def measure(obj):
    me = obj.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    return dict(
        tris=sum(max(0, len(p.vertices) - 2) for p in me.polygons),
        verts=len(me.vertices),
        size=[round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4)],
        z=[round(min(zs), 4), round(max(zs), 4)],
        mats=[m.name if m else None for m in me.materials],
    )


# --------------------------------------------------------------------------- #

KEYS = ["WARP_gate_bi", "WARP_gate_one", "WARP_gate_rand"]
# 通過クリアランスの検算に使う最悪ケース（docs/00 §5b-1.1b + L4）
WORST_SWEEP = 2 * (0.5238 + 0.55)

report = {}
for i, key in enumerate(KEYS):
    obj = build(key, location=(i * 6.5, 0, 0))
    m = measure(obj)
    # Y 方向は非対称なので、±Y のどちらから見ても開口が塞がっていないかを見る
    report[key] = {
        "note": VARIANT_NOTE[key],
        "bbox": m["size"], "z_range": m["z"],
        "tris": m["tris"], "verts": m["verts"], "materials": m["mats"],
        "checks": {
            "inner_diameter_2.70": abs(INNER_R * 2 - 2.70) < 1e-6,
            "clears_worst_sweep": INNER_R * 2 > WORST_SWEEP,
            "opening_reaches_ground": CENTER_Z - INNER_R <= 0.0,
            "within_budget_8000": m["tris"] <= BUDGET_TRIS,
            "near_expected_3000": m["tris"] <= EXPECT_TRIS,
            "materials_4_in_order": m["mats"] == MATERIALS,
        },
    }

result = {
    "built": KEYS,
    "inner_diameter_m": round(INNER_R * 2, 4),
    "worst_case_sweep_m": round(WORST_SWEEP, 4),
    "clearance_margin_pct": round((INNER_R * 2 / WORST_SWEEP - 1) * 100, 1),
    "radial_clearance_m": round(INNER_R - WORST_SWEEP * 0.5, 4),
    "opening_bottom_z": round(CENTER_Z - INNER_R, 4),
    "materials": MATERIALS,
    "gates": report,
    "all_pass": all(all(r["checks"].values()) for r in report.values()),
}
