"""
PRISMFALL A-2 — ギアマシン ビルダー（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/gm_machine.py            # 全6機体
  uv run --no-project python tools/bmcp.py tools/gm_machine.py            # ONLY を編集すれば1機だけ

仕様: docs/05_BlenderAssetSpec.md A-2 / docs/00_ArtDirection.md §5b-1
出典: concept/modelsheet/machines/GM_SPINNER_modelsheet.png（SPINNER のみ実測）

  全幅(先端間) = √3 × R_tip        R_tip = socket_radius + L
  スイープ円直径 = 2 × R_tip        ← 当たり判定はこちら (docs/02 §1c.2)
  ※「直径」という語は使わない (docs/05 §7)

■ 設計の要点 ─────────────────────────────────────────────
  build_hub()   … **6機体すべてで流用する中央ハブ**
  build_mount() … **6機体すべてで流用するブレード装着部**（3枠120°等角）
  RIMS[key]     … 機体固有の外周輪郭。**ここだけが機体差**

  外周輪郭は lobed_prism() の一般形で書く:

      r(θ) = r_edge + (r_vertex − r_edge) · ((cos(lobes·(θ−phase)) + 1) / 2) ^ sharpness

    lobes=0 → 真円（RINGBLADE） / 3 → 三角（SPINNER・TRIEDGE）
    lobes=4 → X字（CROSSGEAR）      / 6 → 星型（STARBLADE）
    sharpness>1 で尖鋭、<1 で鈍重。**対称数を変えるだけで全機体に応用できる。**

■ 寸法のハードコード禁止 ──────────────────────────────────
  すべての座標は `socket_radius` と `height` からの**比率**で書く。
  モデルシート受領時は SPEC の数値を差し替えて再ビルドするだけで済む
  （輪郭に実数を焼き込むと作り直しになる）。

■ 暫定寸法の扱い ────────────────────────────────────────
  GM_SPINNER 以外はモデルシート未受領の**暫定値**。
  書き出し時に glTF の extras へ dims_status を刻み、ファイルが独り歩きしても
  「確定値」と誤読されないようにする。
"""

import math

import bmesh
import bpy
from mathutils import Matrix

# --- 確定値 (docs/00 §5b-1.1b) -------------------------------------------- #
MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_CORE", "GLOW_LINE", "BLADE_CRYSTAL"]
M_BODY, M_SUB, M_CORE, M_LINE, M_CRYS = range(5)

L3 = 0.40                       # 較正基準ブレード長
S3 = math.sqrt(3.0)
SOCKET_ANGLES = (90.0, 210.0, 330.0)    # 全機体3枠120°等角（不変）
REF_H = 0.35                    # z レイアウトの基準高さ（SPINNER）
PREVIEW_COLLECTION = "PF_MACHINE_PREVIEW"

# overall_width と height だけが機体ごとの入力。socket_radius は導出する。
SPEC = {
    "GM_SPINNER":   dict(cls="ASSAULT",     width=1.35, height=0.35, dims="confirmed",
                         lobes=3, sharp=1.0,  edge=0.88, hub=0.79),
    "GM_TRIEDGE":   dict(cls="ASSASSIN",    width=1.15, height=0.30, dims="provisional",
                         lobes=3, sharp=2.6,  edge=0.72, hub=0.74),
    "GM_RINGBLADE": dict(cls="DEFENDER",    width=1.55, height=0.40, dims="provisional",
                         lobes=0, sharp=1.0,  edge=1.00, hub=0.70),
    "GM_CROSSGEAR":     dict(cls="ALL_ROUNDER", width=1.35, height=0.35, dims="provisional",
                         lobes=4, sharp=1.6,  edge=0.74, hub=0.72),
    "GM_STARBLADE": dict(cls="ARTILLERY",   width=1.45, height=0.32, dims="provisional",
                         lobes=6, sharp=1.9,  edge=0.76, hub=0.70),
    "GM_COREDRILL": dict(cls="DESTROYER",   width=1.60, height=0.45, dims="provisional",
                         lobes=3, sharp=0.55, edge=0.90, hub=0.82),
}


def resolve(key):
    s = dict(SPEC[key])
    s["key"] = key
    s["socket_radius"] = round(s["width"] / S3 - L3, 4)
    s["hub_radius"] = s["socket_radius"] * s["hub"]
    s["r_edge"] = s["socket_radius"] * s["edge"]
    s["r_tip"] = s["socket_radius"] + L3
    return s


# --- bmesh ヘルパ ---------------------------------------------------------- #

def _tag(bm, mat, fn):
    """fn() が作った面だけに material_index を付ける。

    ⚠ **`id(f)` で新旧を判定してはいけない。** BMFace の Python ラッパは
    GC されると `id` が再利用されるため、新しい面が古い `id` と衝突して
    material_index が付かないまま残る（A-5 で実際に事故った）。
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


def cyl(bm, mat, r, depth, z=0.0, seg=48, r_top=None):
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=seg,
        radius1=r, radius2=r if r_top is None else r_top, depth=depth,
        matrix=Matrix.Translation((0.0, 0.0, z))))


def box(bm, mat, pos, size, rot_z=0.0):
    m = (Matrix.Translation(pos) @ Matrix.Rotation(rot_z, 4, "Z")
         @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    _tag(bm, mat, lambda: bmesh.ops.create_cube(bm, size=1.0, matrix=m))


def ring_of(count, radius, z=0.0, phase=0.0):
    out = []
    for i in range(count):
        a = phase + 2.0 * math.pi * i / count
        out.append(((radius * math.cos(a), radius * math.sin(a), z), a))
    return out


def lobed_prism(bm, mat, r_vertex, r_edge, depth, z, phase_deg,
                lobes=3, sharpness=1.0, seg=None):
    """外周輪郭の一般形。**対称数(lobes)を変えるだけで全機体に応用できる。**

        t = (cos(lobes·(θ − phase)) + 1) / 2          ∈ [0, 1]
        r = r_edge + (r_vertex − r_edge) · t^sharpness

    lobes=0 なら cos≡1 → t≡1 → 真円（RINGBLADE）。
    sharpness>1 で尖鋭（TRIEDGE）、<1 で鈍重（COREDRILL）。

    ⚠ 罠1: `r_edge` は必ず歯車ハブ半径より大きくすること。
       小さいとハブの円がシルエットを支配し、輪郭の対称性が見えない。
    ⚠ 罠2: 呼び出し側で **z を歯車より低く**すること。同じ高さだと
       半径の大きい輪郭が歯車を上から隠す。
    """
    if seg is None:
        seg = max(72, (lobes or 1) * 24)
    ph = math.radians(phase_deg)
    span = r_vertex - r_edge
    top, bot = [], []
    for i in range(seg):
        th = 2.0 * math.pi * i / seg
        t = (math.cos(lobes * (th - ph)) + 1.0) * 0.5
        r = r_edge + span * (t ** sharpness)
        x, y = r * math.cos(th), r * math.sin(th)
        top.append(bm.verts.new((x, y, z + depth * 0.5)))
        bot.append(bm.verts.new((x, y, z - depth * 0.5)))
    bm.verts.ensure_lookup_table()
    made = []
    for i in range(seg):
        j = (i + 1) % seg
        made.append(bm.faces.new((bot[i], bot[j], top[j], top[i])))
    made.append(bm.faces.new(top))
    made.append(bm.faces.new(bot[::-1]))
    for f in made:
        f.material_index = mat


# --- 共通モジュール1: 中央ハブ ------------------------------------------------ #

def build_hub(p):
    """6機体で流用する中央ハブ。z は height に比例させる（ハードコードしない）。

      −h/2 底面プレート ┃ 輪郭フレーム ┃ 歯車ディスク+ポッド ┃ 上部リング ┃ +h/2 コア頂点
    """
    def run(bm):
        h, hr = p["height"], p["hub_radius"]
        k = h / REF_H                      # 高さ比。SPINNER 基準の z レイアウトを伸縮
        bot, top = -h * 0.5, h * 0.5

        # 底面プレート（接地脚は作らない。反重力浮遊なので底は平ら）
        cyl(bm, M_BODY, r=hr * 0.85, depth=0.060 * k, z=bot + 0.030 * k)

        # 推進ユニット: 下面の発光エミッタ（フレームより下 = BOTTOM から見える）
        for pos, _ in ring_of(12, hr * 0.96, z=-0.100 * k):
            m = Matrix.Translation(pos)
            _tag(bm, M_LINE, lambda mm=m: bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=12,
                radius1=0.020, radius2=0.020, depth=0.012, matrix=mm))

        # 主リム（歯車ディスク）— 外周フレームより高く立ち上げる（罠2）
        cyl(bm, M_BODY, r=hr, depth=0.115 * k, z=0.030 * k)
        cyl(bm, M_LINE, r=hr + 0.005, depth=0.020 * k, z=0.030 * k, seg=48)

        # 推進ユニット: 歯車外周のポッド列
        for pos, ang in ring_of(12, hr * 0.96, z=0.030 * k):
            box(bm, M_SUB, pos, (0.055, 0.065, 0.100 * k), rot_z=ang)

        # 上部リング + コア台座
        cyl(bm, M_SUB, r=hr * 0.67, depth=0.150 * k, z=0.070 * k, seg=36)
        cyl(bm, M_SUB, r=hr * 0.35, depth=0.050 * k, z=0.115 * k, seg=24)

        # コアユニット（発光結晶）。頂点が機体の最高点 = +h/2
        cr, zs = hr * 0.25, 1.25
        m = Matrix.Translation((0.0, 0.0, top - cr * zs)) @ Matrix.Diagonal((1, 1, zs, 1))
        _tag(bm, M_CORE, lambda: bmesh.ops.create_icosphere(
            bm, subdivisions=0, radius=cr, matrix=m))
    return run


# --- 共通モジュール2: ブレード装着部 ------------------------------------------- #

def build_mount(p, boss=False):
    """6機体で流用する装着部。3枠120°等角・外端がちょうど socket_radius。

    boss=True で**ソケット直下に局所的な膨らみ**を足す。
    輪郭の対称数が3の倍数でない機体（CROSSGEAR の4回対称など）では、
    ソケットが輪郭の谷に落ちて「宙に浮いた」ように見えるため、これで支える。
    """
    def run(bm):
        sr, h = p["socket_radius"], p["height"]
        k = h / REF_H
        if boss:
            lobed_prism(bm, M_BODY, r_vertex=sr * 0.98, r_edge=p["r_edge"] * 0.995,
                        depth=0.080 * k, z=-0.050 * k, phase_deg=SOCKET_ANGLES[0],
                        lobes=3, sharpness=3.2)
        for deg in SOCKET_ANGLES:
            a = math.radians(deg)
            arm_len = sr * 0.316
            arm_r = sr - arm_len * 0.5
            box(bm, M_BODY, (arm_r * math.cos(a), arm_r * math.sin(a), 0.0),
                (arm_len, sr * 0.303, 0.105 * k), rot_z=a)
            col_r = sr * 0.916
            box(bm, M_SUB, (col_r * math.cos(a), col_r * math.sin(a), 0.0),
                (sr * 0.132, sr * 0.355, 0.125 * k), rot_z=a)
            # クイックロック機構（DETAIL UP「ブレード搭載部」）
            for s in (-1, 1):
                off = sr * 0.153
                lx = col_r * math.cos(a) - s * off * math.sin(a)
                ly = col_r * math.sin(a) + s * off * math.cos(a)
                box(bm, M_SUB, (lx, ly, 0.052 * k), (sr * 0.095, sr * 0.053, 0.026 * k), rot_z=a)
            # マグネティックロックの結晶パッド（ブレードが噛む面）
            pad_r = sr - sr * 0.0145
            box(bm, M_CRYS, (pad_r * math.cos(a), pad_r * math.sin(a), 0.0),
                (sr * 0.029, sr * 0.197, 0.050 * k), rot_z=a)
    return run


# --- 機体固有: 外周輪郭 ------------------------------------------------------ #
# 共通の骨: 輪郭フレーム + その上を走る発光エッジライン。lobes/sharp で機体差を出す。

def _frame(bm, p, lobes=None, sharp=None, depth=0.080, line=True):
    k = p["height"] / REF_H
    lobes = p["lobes"] if lobes is None else lobes
    sharp = p["sharp"] if sharp is None else sharp
    lobed_prism(bm, M_BODY, r_vertex=p["socket_radius"], r_edge=p["r_edge"],
                depth=depth * k, z=-0.050 * k, phase_deg=SOCKET_ANGLES[0],
                lobes=lobes, sharpness=sharp)
    if line:
        lobed_prism(bm, M_LINE, r_vertex=p["socket_radius"] + 0.003, r_edge=p["r_edge"] + 0.003,
                    depth=0.012 * k, z=(-0.050 + depth * 0.5) * k * 0.92,
                    phase_deg=SOCKET_ANGLES[0], lobes=lobes, sharpness=sharp)


def rim_spinner(bm, p):
    """ASSAULT: 円盤ギア + 素直な三角フレーム。バランス万能の基準形。"""
    _frame(bm, p)


def rim_triedge(bm, p):
    """ASSASSIN: 鋭い3回対称。SPINNER より尖鋭・薄い（sharp 2.6）。"""
    _frame(bm, p, depth=0.062)


def rim_ringblade(bm, p):
    """DEFENDER: 連続リング（lobes=0 = 真円）。厚い外周で受ける。"""
    _frame(bm, p, depth=0.115)
    # 外周をさらに厚く見せる二重リング
    k = p["height"] / REF_H
    cyl(bm, M_SUB, r=p["socket_radius"] * 0.93, depth=0.150 * k, z=-0.050 * k, seg=64)
    cyl(bm, M_LINE, r=p["socket_radius"] * 0.86, depth=0.170 * k, z=-0.050 * k, seg=64)


def rim_xgear(bm, p):
    """ALL_ROUNDER: 4回対称の X 字。**輪郭4 : ソケット3 で対称数が一致しない。**"""
    _frame(bm, p)


def rim_starblade(bm, p):
    """ARTILLERY: 6回対称の星型。6 は 3 の倍数なのでソケットは全て頂点に乗る。"""
    _frame(bm, p, depth=0.070)


def rim_coredrill(bm, p):
    """DESTROYER: 重厚な3回対称（sharp 0.55 = 鈍重）+ 中央ドリル突起。"""
    _frame(bm, p, depth=0.105)
    k, hr, h = p["height"] / REF_H, p["hub_radius"], p["height"]
    top = h * 0.5
    # 中央ドリル: 円錐 + 螺旋フィン3枚
    cyl(bm, M_SUB, r=hr * 0.42, depth=0.150 * k, z=0.100 * k, r_top=hr * 0.06, seg=24)
    for i in range(3):
        for j in range(3):
            a = math.radians(i * 120 + j * 26)
            zz = (0.045 + j * 0.048) * k
            rr = hr * (0.38 - j * 0.10)
            box(bm, M_SUB, (rr * math.cos(a), rr * math.sin(a), zz),
                (hr * 0.16, hr * 0.055, 0.030 * k), rot_z=a)
    # ドリル先端の結晶。**上端がちょうど +h/2 に来るように置く**（機体高を超えさせない）
    tip_d = 0.045 * k
    cyl(bm, M_CRYS, r=hr * 0.075, depth=tip_d, z=top - tip_d * 0.5, seg=12)


RIMS = {
    "GM_SPINNER": rim_spinner,
    "GM_TRIEDGE": rim_triedge,
    "GM_RINGBLADE": rim_ringblade,
    "GM_CROSSGEAR": rim_xgear,
    "GM_STARBLADE": rim_starblade,
    "GM_COREDRILL": rim_coredrill,
}
# 輪郭の対称数が3の倍数でない機体は、ソケット直下にボスを足して支える
NEEDS_BOSS = {k for k, s in SPEC.items() if s["lobes"] and s["lobes"] % 3 != 0}


# --- 組み立て --------------------------------------------------------------- #

def _materials():
    return [bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in MATERIALS]


def _collection():
    c = bpy.data.collections.get(PREVIEW_COLLECTION)
    if c is None:
        c = bpy.data.collections.new(PREVIEW_COLLECTION)
        bpy.context.scene.collection.children.link(c)
    return c


def build_machine(key, location=(0, 0, 0)):
    p = resolve(key)
    names = [key] + ["%s_SOCKET_%02d" % (key, i + 1) for i in range(3)]
    for n in names:
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if (me.name == key or me.name.startswith(key + ".")) and me.users == 0:
            bpy.data.meshes.remove(me)

    bm = bmesh.new()
    build_hub(p)(bm)
    RIMS[key](bm, p)
    build_mount(p, boss=key in NEEDS_BOSS)(bm)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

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
    # 暫定寸法であることをオブジェクトにも刻む（ファイルが独り歩きする事故を防ぐ）
    obj["dims_status"] = p["dims"]
    obj["overall_width_m"] = p["width"]
    obj["socket_radius_m"] = p["socket_radius"]
    obj["source"] = ("modelsheet measured" if p["dims"] == "confirmed"
                     else "PROVISIONAL - no modelsheet yet; overwrite with measured values")

    sockets = []
    for i, deg in enumerate(SOCKET_ANGLES):
        a = math.radians(deg)
        e = bpy.data.objects.new("%s_SOCKET_%02d" % (key, i + 1), None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = 0.08
        e.location = (p["socket_radius"] * math.cos(a), p["socket_radius"] * math.sin(a), 0.0)
        e.rotation_euler = (0.0, 0.0, a - math.pi * 0.5)
        e.parent = obj
        _collection().objects.link(e)
        sockets.append(e)
    return obj, sockets, p


def measure(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        try:
            mw = ev.matrix_world
            pts.extend([mw @ v.co for v in me.vertices])
        finally:
            ev.to_mesh_clear()
    xs = [q.x for q in pts]; ys = [q.y for q in pts]; zs = [q.z for q in pts]
    return dict(size=[round(max(xs) - min(xs), 5), round(max(ys) - min(ys), 5),
                      round(max(zs) - min(zs), 5)],
                z=[round(min(zs), 5), round(max(zs), 5)])


# --------------------------------------------------------------------------- #

ONLY = None            # 例: "GM_CROSSGEAR" にすると1機だけ
KEYS = [ONLY] if ONLY else list(SPEC)
SPACING = 2.0

report = {}
for i, key in enumerate(KEYS):
    obj, sockets, p = build_machine(key, location=((i % 3) * SPACING, -(i // 3) * SPACING, 0))
    bare = measure([obj])
    tris = sum(max(0, len(f.vertices) - 2) for f in obj.data.polygons)
    budget = 6000 if key == "GM_COREDRILL" else 5000
    # 輪郭の対称数とソケット(3枠)の整合: 各ソケット角での輪郭半径を調べる
    at_socket = []
    for deg in SOCKET_ANGLES:
        t = (math.cos(p["lobes"] * math.radians(deg - SOCKET_ANGLES[0])) + 1.0) * 0.5
        at_socket.append(round(p["r_edge"] + (p["socket_radius"] - p["r_edge"]) * (t ** p["sharp"]), 4))
    report[key] = {
        "class": p["cls"], "dims_status": p["dims"],
        "overall_width": p["width"], "height": p["height"],
        "socket_radius": p["socket_radius"], "r_tip": round(p["r_tip"], 4),
        "sweep_diameter": round(2 * p["r_tip"], 4),
        "lobes": p["lobes"], "sharpness": p["sharp"],
        "tris": tris, "verts": len(obj.data.vertices),
        "boss_added": key in NEEDS_BOSS,
        "outline_radius_at_sockets": at_socket,
        "socket_symmetry_ok": (p["lobes"] % 3 == 0) or (p["lobes"] == 0),
        "checks": {
            "height_ok": abs(bare["size"][2] - p["height"]) < 1e-4,
            "within_budget_8000": tris <= 8000,
            "within_target": tris <= budget,
            "materials_5": [m.name for m in obj.data.materials] == MATERIALS,
        },
    }

result = {
    "built": KEYS,
    "machines": report,
    "total_tris": sum(r["tris"] for r in report.values()),
    "all_checks_pass": all(all(r["checks"].values()) for r in report.values()),
    "symmetry_mismatch": [k for k, r in report.items() if not r["socket_symmetry_ok"]],
}
