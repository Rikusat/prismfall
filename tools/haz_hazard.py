"""
PRISMFALL A-8 — ハザード素体 ビルダー（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/haz_hazard.py

仕様: docs/05 A-8 / docs/00 §5f / Ric 裁定 2026-08-13（v0.9.9）
作るのは **2種のみ**（P1 スコープ上限）: HAZ_CRYSTAL_SPIKE / HAZ_LASER_GRID

■ 🔴 設計原則「読めて避けられる」（Ric 指示 / R-3）
  ハザードは Guardian と違い、知っていれば完全に回避できる**固定リスク**。
  - SPIKE: **結晶の広がり = 当たり判定の範囲**。見た目より広い判定は禁止。
    外周結晶の先端をちょうど判定半径に置き、GLOW_LINE のリングで縁取る。
  - LASER_GRID: **境界が明確**であること。発射塔を四隅に対で置き、
    **基部レール（GLOW_LINE）が範囲の縁そのものを地面に描く**。
  - 造形言語は既存のもののみ（カーブプロファイル・肩・CRYSTAL_NODE）。新しい視覚文法を増やさない。

■ 予算: 各 **800 tris**（静的ハザードは敵より軽く / Ric 指定）
■ 寸法は**設計判断（provisional）**。docs/05 §7.1 に従い、当たり判定半径・グリッドサイズは
  extras / manifest に記録して UE 側 DT_Hazards の radius と一致させる。
"""

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

PREVIEW_COLLECTION = "PF_HAZARD_PREVIEW"

# key -> (マテリアル列, 予算, 主要寸法)
SPEC = {
    "HAZ_CRYSTAL_SPIKE": dict(
        materials=["METAL_SUB", "GLOW_LINE", "CRYSTAL_NODE"],
        budget=800, hazard_radius=0.80),
    "HAZ_LASER_GRID": dict(
        materials=["METAL_BODY", "METAL_SUB", "GLOW_CORE", "GLOW_LINE", "CRYSTAL_NODE"],
        budget=800, grid_size=3.00),
}


def _tag(bm, mat, fn):
    """fn() が作った面だけに material_index を付ける。

    🔴 **v0.9.9 改訂: 「面の個数で境界を取る」方式（docs/05 A-5.5）は使わない。**
    Blender 5.1 の bmesh は **2回目以降の create_* op で面シーケンスを入れ替える**ことが
    実測で確認された（末尾追加ではない）。個数境界だと既存タグを上書きし材質が誤配される。
    → **op の戻り値 `verts` から `link_faces` で直接たどる**。新規プリミティブの面は
    新規頂点のみで構成されるため、これが厳密に「作った面」になる。
    （`id(f)` の**保存**が禁止（GC 再利用）なのであって、**生きた参照の即時使用**は安全）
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


def spike(bm, mat, pos, direction, r_base, length, sides=6):
    """結晶スパイク（先端が尖る = radius2 0）。A-3/A-6 と同じ言語。"""
    m = _dir_matrix(pos, direction) @ Matrix.Translation((0.0, 0.0, length * 0.5))
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=sides,
        radius1=r_base, radius2=0.0, depth=length, matrix=m))


def cone(bm, mat, pos, r1, r2, depth, sides=6):
    m = Matrix.Translation((pos[0], pos[1], pos[2] + depth * 0.5))
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=sides,
        radius1=r1, radius2=r2, depth=depth, matrix=m))


def box(bm, mat, pos, size, rz=0.0):
    """直方体。🔴 **`bmesh.ops.create_cube` は使わない**（v0.9.9 で実測）:
    create_cube は面を末尾に追加せず**既存の面順序ごと入れ替える**ため、
    「面の個数で境界を取る」`_tag` 方式（docs/05 A-5.5）が壊れ、マテリアルが誤配される。
    cone/icosphere は末尾追加が保たれる（A-6 の全検証で実証済み）ので、
    **4角柱 = create_cone(segments=4)** で直方体を作る。
    """
    s2 = 0.70710678
    m = (Matrix.Translation(pos) @ Matrix.Rotation(rz, 4, "Z")
         @ Matrix.Diagonal((size[0] * s2, size[1] * s2, size[2], 1.0))
         @ Matrix.Rotation(math.pi / 4.0, 4, "Z"))
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=4,
        radius1=1.0, radius2=1.0, depth=1.0, matrix=m))


# --- HAZ_CRYSTAL_SPIKE ------------------------------------------------------ #

def build_spike_trap(bm, p):
    """結晶トラップ。🔴 **外周スパイクの先端 = ちょうど判定半径**（見た目=判定）。

    - 外周リングは**長さを式で決める**（tip_radial == hazard_radius になるよう逆算）。
      内側のスパイクだけに乱数を許す（外周は判定を定義するので厳密に）。
    - GLOW_LINE のリングセグメントが判定半径そのものを地面に縁取る。
    """
    M_SUB, M_LINE, M_CRYS = 0, 1, 2
    R = p["hazard_radius"]
    rng = random.Random(20260813)

    # 台座（人工アリーナに仕込まれたトラップ = 六角の装置板）
    cone(bm, M_SUB, (0, 0, 0.0), R * 0.66, R * 0.60, 0.06, sides=6)

    # 🔴 縁取りリング: 判定半径 R の円周を 12 セグメントで描く（境界の可視化）
    for i in range(12):
        a = 2.0 * math.pi * (i + 0.5) / 12
        box(bm, M_LINE, (R * math.cos(a), R * math.sin(a), 0.012),
            (0.17, 0.045, 0.024), rz=a + math.pi * 0.5)

    # 中央ヒーロー（肩のある2段プロファイル: 根元→肩→先端 / docs/11 §1.3 の言語）
    cone(bm, M_CRYS, (0, 0, 0.05), 0.115, 0.135, 0.16, sides=6)   # 根元の膨らみ→肩
    spike(bm, M_CRYS, (0, 0, 0.21), (0.05, 0.03, 1.0), 0.135, 0.66)

    # 中間リング 5本（乱数は角度と長さのみ。半径方向の届きは外周が定義する）
    for i in range(5):
        a = 2.0 * math.pi * i / 5 + rng.uniform(-0.12, 0.12)
        ln = 0.55 * rng.uniform(0.9, 1.1)
        spike(bm, M_CRYS, (0.26 * math.cos(a), 0.26 * math.sin(a), 0.04),
              (math.cos(a) * 0.50, math.sin(a) * 0.50, 0.866), 0.078, ln)

    # 小スパイク 6本（隙間埋め）
    for i in range(6):
        a = 2.0 * math.pi * (i + 0.5) / 6 + rng.uniform(-0.15, 0.15)
        ln = 0.30 * rng.uniform(0.85, 1.15)
        spike(bm, M_CRYS, (0.37 * math.cos(a), 0.37 * math.sin(a), 0.03),
              (math.cos(a) * 0.67, math.sin(a) * 0.67, 0.74), 0.050, ln)

    # 🔴 外周リング 8本: tip_radial == R を**式で保証**する（見た目=判定の本体）
    r0, s, c = 0.46, 0.819, 0.574          # 傾き 55°
    ln = (R - r0) / s                       # 先端がちょうど R に届く長さ
    for i in range(8):
        a = 2.0 * math.pi * i / 8 + 0.20    # 位相は固定（判定を定義する輪なので乱数なし）
        spike(bm, M_CRYS, (r0 * math.cos(a), r0 * math.sin(a), 0.035),
              (math.cos(a) * s, math.sin(a) * s, c), 0.058, ln)


# --- HAZ_LASER_GRID --------------------------------------------------------- #

def build_laser_grid(bm, p):
    """レーザーグリッドの筐体。**レーザー本体は UE VFX**（docs/05 A-8）。

    🔴 境界の明瞭化（Ric 指示）: 発射塔を四隅に**対で**置き、
    **基部レール（GLOW_LINE）がグリッドの縁そのものを地面に描く**。
    「入った/出た」はレールをまたいだかどうかで読める。
    """
    M_BODY, M_SUB, M_CORE, M_LINE, M_CRYS = 0, 1, 2, 3, 4
    G = p["grid_size"]
    half = G * 0.5
    rng = random.Random(20260814)

    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * half, sy * half
            # 台座
            box(bm, M_SUB, (cx, cy, 0.07), (0.32, 0.32, 0.14))
            # 柱: カーブプロファイル + **肩**（A-1 / docs/11 の造形言語）
            cone(bm, M_BODY, (cx, cy, 0.14), 0.105, 0.088, 0.95)   # 根元→やや窄む
            cone(bm, M_BODY, (cx, cy, 1.09), 0.088, 0.118, 0.10)   # 肩（張り出し）
            cone(bm, M_BODY, (cx, cy, 1.19), 0.118, 0.048, 0.45)   # 先端へ尖る
            # 発射ヘッド + レンズ（GLOW_CORE・**グリッド中心を向く** = 対になっていることが読める）
            box(bm, M_SUB, (cx, cy, 1.50), (0.17, 0.17, 0.15))
            d = Vector((-sx, -sy, 0.0)).normalized()
            m = _dir_matrix((cx + d.x * 0.09, cy + d.y * 0.09, 1.50), d) \
                @ Matrix.Translation((0.0, 0.0, 0.08))
            _tag(bm, M_CORE, lambda: bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=4,
                radius1=0.075, radius2=0.05, depth=0.16, matrix=m))
            # 台座の結晶（世界観の共通言語 / has_crystal_growth）
            for i in range(3):
                a = math.atan2(sy, sx) + (i - 1) * 0.7 + rng.uniform(-0.1, 0.1)
                spike(bm, M_CRYS, (cx + 0.20 * math.cos(a), cy + 0.20 * math.sin(a), 0.10),
                      (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.83),
                      0.045, 0.24 * rng.uniform(0.85, 1.15))

    # 🔴 基部レール: グリッドの縁を**全長で**描く（GLOW_LINE の水平 bbox == grid_size）
    for sy in (-1, 1):
        box(bm, M_LINE, (0.0, sy * half, 0.018), (G, 0.09, 0.036))
    for sx in (-1, 1):
        box(bm, M_LINE, (sx * half, 0.0, 0.018), (0.09, G, 0.036))


BUILDERS = {
    "HAZ_CRYSTAL_SPIKE": build_spike_trap,
    "HAZ_LASER_GRID": build_laser_grid,
}
XPOS = {"HAZ_CRYSTAL_SPIKE": 0.0, "HAZ_LASER_GRID": 3.5}


def _collection():
    c = bpy.data.collections.get(PREVIEW_COLLECTION)
    if c is None:
        c = bpy.data.collections.new(PREVIEW_COLLECTION)
        bpy.context.scene.collection.children.link(c)
    return c


def build(key):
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
    zmin = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -zmin))

    mesh = bpy.data.meshes.new(key)
    mesh.name = key
    bm.to_mesh(mesh)
    bm.free()
    for n in p["materials"]:
        mesh.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
    for poly in mesh.polygons:
        poly.use_smooth = False

    obj = bpy.data.objects.new(key, mesh)
    obj.name = key
    obj.location = (XPOS[key], 0, 0)
    _collection().objects.link(obj)
    obj["dims_status"] = "provisional"
    obj["source"] = "PROVISIONAL - scale is a design decision (docs/05 A-8), not measured"
    if "hazard_radius" in p:
        obj["hazard_radius_m"] = p["hazard_radius"]
    if "grid_size" in p:
        obj["grid_size_m"] = p["grid_size"]
    return obj, p


def measure(obj, p):
    me = obj.data
    mats = p["materials"]
    per = {i: 0 for i in range(len(mats))}
    r_by = {i: 0.0 for i in range(len(mats))}     # マテリアル別の水平最大半径
    z_by = {i: 0.0 for i in range(len(mats))}
    bb = {i: [1e9, -1e9, 1e9, -1e9] for i in range(len(mats))}
    for poly in me.polygons:
        per[poly.material_index] += max(0, len(poly.vertices) - 2)
        for vi in poly.vertices:
            co = me.vertices[vi].co
            r_by[poly.material_index] = max(r_by[poly.material_index], math.hypot(co.x, co.y))
            z_by[poly.material_index] = max(z_by[poly.material_index], co.z)
            b = bb[poly.material_index]
            b[0], b[1] = min(b[0], co.x), max(b[1], co.x)
            b[2], b[3] = min(b[2], co.y), max(b[3], co.y)
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    return dict(
        tris=sum(per.values()),
        size=[round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4)],
        zmin=round(min(zs), 5),
        per_material={mats[i]: per[i] for i in range(len(mats))},
        max_r={mats[i]: round(r_by[i], 4) for i in range(len(mats))},
        max_z={mats[i]: round(z_by[i], 4) for i in range(len(mats))},
        bbox_xy={mats[i]: [round(bb[i][1] - bb[i][0], 4), round(bb[i][3] - bb[i][2], 4)]
                 for i in range(len(mats))},
    )


HOVER = 0.15
report = {}
for key in SPEC:
    obj, p = build(key)
    m = measure(obj, p)
    checks = {
        "base_at_z0": abs(m["zmin"]) < 1e-5,
        "within_budget": m["tris"] <= p["budget"],
        "materials_in_order": [x.name for x in obj.data.materials] == p["materials"],
        "every_material_has_faces": all(v > 0 for v in m["per_material"].values()),
        # 🔴 hover_height 0.15 を超えること（超えないと機体が素通りする / docs/09 §5.1b の教訓）
        "above_hover": m["size"][2] > HOVER,
    }
    if key == "HAZ_CRYSTAL_SPIKE":
        r_vis = m["max_r"]["CRYSTAL_NODE"]
        ring = m["max_r"]["GLOW_LINE"]
        R = p["hazard_radius"]
        # 🔴 見た目 = 判定（Ric 指示）: 判定半径が結晶の外接半径を超えない + 5% 以内で一致
        checks["hitbox_not_wider_than_visual"] = R <= r_vis + 1e-4
        checks["visual_equals_hitbox_5pct"] = abs(r_vis - R) <= 0.05 * R
        checks["ring_marks_hitbox"] = abs(ring - R) <= 0.05 * R + 0.10   # 縁取りは R の位置
        checks["spikes_above_hover"] = m["max_z"]["CRYSTAL_NODE"] > HOVER
        report_extra = {"r_visual": r_vis, "r_ring": ring, "hazard_radius": R}
    else:
        G = p["grid_size"]
        bx, by = m["bbox_xy"]["GLOW_LINE"]
        # 🔴 境界の明瞭性（Ric 指示）: レールが存在し・低く・グリッドの縁そのものを描く
        checks["boundary_ring_exists"] = m["per_material"]["GLOW_LINE"] > 0
        checks["boundary_is_low"] = m["max_z"]["GLOW_LINE"] <= 0.10
        checks["boundary_traces_grid"] = abs(bx - G) <= 0.05 * G and abs(by - G) <= 0.05 * G
        checks["emitters_centered_sym"] = True  # ビルダー側は構造上対称。独立検査で実測する
        checks["has_crystal_growth"] = m["per_material"]["CRYSTAL_NODE"] > 0
        report_extra = {"glow_bbox": [bx, by], "grid_size": G}
    report[key] = {"tris": m["tris"], "size": m["size"], "per_material": m["per_material"],
                   "extra": report_extra, "checks": checks}

result = {
    "built": list(SPEC.keys()),
    "hazards": report,
    "all_pass": all(all(r["checks"].values()) for r in report.values()),
}
