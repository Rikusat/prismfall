"""
PRISMFALL A-2 — ギアマシン ビルダー（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/gm_machine.py

仕様: docs/05_BlenderAssetSpec.md A-2 / docs/00_ArtDirection.md §5b-1
出典: concept/modelsheet/machines/GM_SPINNER_modelsheet.png

  全幅(先端間) = √3 × R_tip        R_tip = socket_radius + L
  スイープ円直径 = 2 × R_tip        ← 当たり判定はこちら (docs/02 §1c.2)
  ※「直径」という語は使わない (docs/05 §7)

構成:
  build_hub()          … **共通モジュール**。6機体すべてで流用する中央ハブ
  RIMS["GM_SPINNER"]   … 機体固有の外周輪郭。残り5機体はここに関数を足すだけ

反重力浮遊なので接地脚は作らない。底面は BOTTOM 図に準拠（推進ポッド列）。
原点は機体の**垂直中心**（z ∈ [-h/2, +h/2]）。ソケットは z=0 平面上に並ぶ。
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

# --- 確定値 (docs/00 §5b-1.1b) -------------------------------------------- #
MATERIALS = ["METAL_BODY", "METAL_SUB", "GLOW_CORE", "GLOW_LINE", "BLADE_CRYSTAL"]
M_BODY, M_SUB, M_CORE, M_LINE, M_CRYS = range(5)

L3 = 0.40                      # 較正基準ブレード長
SPEC = {
    "GM_SPINNER": {
        "overall_width": 1.35,     # 全幅(先端間) = √3 × R_tip
        "height": 0.35,
        "socket_radius": 0.38,
        "hub_radius": 0.30,        # 歯車ディスクの外周
        "core_radius": 0.075,
        "pod_count": 12,           # 推進ユニット (反重力フィールド発生ポッド)
        "socket_angles": (90.0, 210.0, 330.0),
    },
}
PREVIEW_COLLECTION = "PF_MACHINE_PREVIEW"


# --- bmesh ヘルパ ---------------------------------------------------------- #

def _tag(bm, mat_idx, fn):
    """fn() が作った面だけに material_index を付ける。"""
    before = {f.index for f in bm.faces} if bm.faces else set()
    before_ids = set(map(id, bm.faces))
    fn()
    for f in bm.faces:
        if id(f) not in before_ids:
            f.material_index = mat_idx
    del before


def cyl(bm, mat, r, depth, z=0.0, seg=48, r2=None):
    _tag(bm, mat, lambda: bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=seg,
        radius1=r, radius2=r if r2 is None else r2, depth=depth,
        matrix=Matrix.Translation((0.0, 0.0, z))))


def box(bm, mat, pos, size, rot_z=0.0):
    m = (Matrix.Translation(pos)
         @ Matrix.Rotation(rot_z, 4, "Z")
         @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    _tag(bm, mat, lambda: bmesh.ops.create_cube(bm, size=1.0, matrix=m))


def crystal(bm, mat, r, z, zscale=1.0):
    m = Matrix.Translation((0.0, 0.0, z)) @ Matrix.Diagonal((1.0, 1.0, zscale, 1.0))
    _tag(bm, mat, lambda: bmesh.ops.create_icosphere(
        bm, subdivisions=0, radius=r, matrix=m))


def ring_of(count, radius, z=0.0, phase=0.0):
    """半径 radius の円周上に count 個の (位置, 角度) を返す。"""
    out = []
    for i in range(count):
        a = phase + 2.0 * math.pi * i / count
        out.append(((radius * math.cos(a), radius * math.sin(a), z), a))
    return out


# --- 共通モジュール: 中央ハブ ------------------------------------------------ #

def build_hub(bm, p):
    """6機体で流用する中央ハブ。機体差は外周輪郭とハブ装飾で出す（docs/05 A-2）。

    返り値は (最小z, 最大z) — 機体高の検算用。
    """
    h = p["height"]
    hr = p["hub_radius"]
    top = h * 0.5          # +0.175
    bot = -h * 0.5         # -0.175

    # 底面プレート（接地脚は作らない。反重力浮遊なので底は平ら）
    cyl(bm, M_BODY, r=hr * 0.85, depth=0.06, z=bot + 0.03)

    # 主リム（歯車ディスク）
    cyl(bm, M_BODY, r=hr, depth=0.13, z=0.0)
    # リムの溝ライン（発光）
    cyl(bm, M_LINE, r=hr + 0.005, depth=0.022, z=0.0, seg=48)

    # 推進ユニット: 外周のポッド列 + 下面の発光エミッタ
    for pos, ang in ring_of(p["pod_count"], hr * 0.96, z=-0.02):
        box(bm, M_SUB, pos, (0.055, 0.065, 0.105), rot_z=ang)
    for pos, _ in ring_of(p["pod_count"], hr * 0.96, z=-0.076):
        m = Matrix.Translation(pos)
        _tag(bm, M_LINE, lambda mm=m: bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12,
            radius1=0.020, radius2=0.020, depth=0.012, matrix=mm))

    # 上部リング + コア台座
    cyl(bm, M_SUB, r=hr * 0.67, depth=0.20, z=0.02, seg=36)
    cyl(bm, M_SUB, r=0.105, depth=0.05, z=0.055, seg=24)

    # コアユニット（発光結晶）。頂点が機体の最高点 = +h/2 になるよう配置
    cr = p["core_radius"]
    zs = 1.25
    crystal(bm, M_CORE, r=cr, z=top - cr * zs, zscale=zs)
    return bot, top


# --- 機体固有: 外周輪郭 ------------------------------------------------------ #

def rim_spinner(bm, p):
    """GM_SPINNER (ASSAULT): 円盤ギア + 左右対称ブレード。素直な三方向の輪郭。"""
    sr = p["socket_radius"]
    for deg in p["socket_angles"]:
        a = math.radians(deg)
        # ソケットアーム: ハブ外周 → ソケット面 (外端がちょうど sr)
        arm_len = 0.12
        arm_r = sr - arm_len * 0.5
        box(bm, M_BODY, (arm_r * math.cos(a), arm_r * math.sin(a), 0.0),
            (arm_len, 0.115, 0.105), rot_z=a)
        # カラー（装着部の外装）
        col_r = sr - 0.032
        box(bm, M_SUB, (col_r * math.cos(a), col_r * math.sin(a), 0.0),
            (0.05, 0.135, 0.125), rot_z=a)
        # マグネティックロックの結晶パッド（ブレードが噛む面）
        pad_r = sr - 0.0055
        box(bm, M_CRYS, (pad_r * math.cos(a), pad_r * math.sin(a), 0.0),
            (0.011, 0.075, 0.05), rot_z=a)


RIMS = {"GM_SPINNER": rim_spinner}


# --- 組み立て --------------------------------------------------------------- #

def _materials():
    out = []
    for n in MATERIALS:
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
        out.append(m)
    return out


def _collection():
    c = bpy.data.collections.get(PREVIEW_COLLECTION)
    if c is None:
        c = bpy.data.collections.new(PREVIEW_COLLECTION)
        bpy.context.scene.collection.children.link(c)
    return c


def build_machine(key):
    p = SPEC[key]
    for name in (key,) + tuple("SOCKET_BLADE_%02d" % (i + 1) for i in range(3)):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
    for me in list(bpy.data.meshes):
        if (me.name == key or me.name.startswith(key + ".")) and me.users == 0:
            bpy.data.meshes.remove(me)

    bm = bmesh.new()
    zmin, zmax = build_hub(bm, p)
    RIMS[key](bm, p)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)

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
    _collection().objects.link(obj)

    # UE Socket 用の空オブジェクト。+Y がブレードの外向きと一致する
    sockets = []
    for i, deg in enumerate(p["socket_angles"]):
        a = math.radians(deg)
        e = bpy.data.objects.new("SOCKET_BLADE_%02d" % (i + 1), None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = 0.08
        e.location = (p["socket_radius"] * math.cos(a), p["socket_radius"] * math.sin(a), 0.0)
        e.rotation_euler = (0.0, 0.0, a - math.pi * 0.5)   # local +Y -> 外向き
        e.parent = obj
        _collection().objects.link(e)
        sockets.append(e)
    return obj, sockets, p, (zmin, zmax)


def mount_blade(blade_key, socket, name):
    """A-1 の書き出し済み glb を読み込み、ソケットへ装着する。"""
    import os
    path = os.path.join(r"C:\Users\佐藤　陸\prismfall\prismfall", "assets", "blades", blade_key + ".glb")
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=path)
    new = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
    meshes = [o for o in new if o.type == "MESH"]
    for o in new:
        if o not in meshes:
            bpy.data.objects.remove(o, do_unlink=True)
    b = meshes[0]
    b.name = name
    for c in list(b.users_collection):
        c.objects.unlink(b)
    _collection().objects.link(b)
    b.parent = socket
    b.matrix_parent_inverse = Matrix.Identity(4)
    b.location = (0, 0, 0)
    b.rotation_euler = (0, 0, 0)
    b.scale = (1, 1, 1)
    return b


def world_bbox(objs):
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
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return {
        "x": [round(min(xs), 5), round(max(xs), 5)],
        "y": [round(min(ys), 5), round(max(ys), 5)],
        "z": [round(min(zs), 5), round(max(zs), 5)],
        "size": [round(max(xs) - min(xs), 5), round(max(ys) - min(ys), 5), round(max(zs) - min(zs), 5)],
        "max_radius_xy": round(max((p.x ** 2 + p.y ** 2) ** 0.5 for p in pts), 5),
    }


# --------------------------------------------------------------------------- #

KEY = "GM_SPINNER"
obj, sockets, p, (zmin, zmax) = build_machine(KEY)

bare = world_bbox([obj])

blades = [mount_blade("BLADE_L3_T2_F2", s, "PREVIEW_BLADE_%02d" % (i + 1))
          for i, s in enumerate(sockets)]
armed = world_bbox([obj] + blades)

S3 = math.sqrt(3.0)
r_tip = p["socket_radius"] + L3
result = {
    "machine": KEY,
    "materials": [m.name for m in obj.data.materials],
    "tris": sum(max(0, len(f.vertices) - 2) for f in obj.data.polygons),
    "verts": len(obj.data.vertices),
    "bare": bare,
    "sockets": [{"name": s.name,
                 "loc": [round(v, 5) for v in s.location],
                 "radius": round((s.location.x ** 2 + s.location.y ** 2) ** 0.5, 5),
                 "rot_z_deg": round(math.degrees(s.rotation_euler.z), 3)} for s in sockets],
    "armed_with_L3": armed,
    "checks": {
        "height_is_0.35": abs(bare["size"][2] - p["height"]) < 1e-4,
        # 装着面（アームの外側の平面）は r = socket_radius ちょうど。ただし矩形なので
        # その「角」は数 mm だけ外側に出る。幾何的に正しい形なので許容幅を持たせる。
        "bare_body_within_socket_radius": bare["max_radius_xy"] <= p["socket_radius"] + 0.006,
        "bare_max_radius_xy": round(bare["max_radius_xy"], 5),
        "socket_radius_exact": all(abs((s.location.x ** 2 + s.location.y ** 2) ** 0.5 - p["socket_radius"]) < 1e-6
                                   for s in sockets),
        "armed_tip_radius": round(armed["max_radius_xy"], 5),
        "armed_tip_radius_expected": round(r_tip, 5),
        "armed_tip_ok": abs(armed["max_radius_xy"] - r_tip) < 1e-3,
        "overall_width_measured": round(armed["size"][0], 5),
        "overall_width_expected": round(S3 * r_tip, 5),
        "overall_width_ok": abs(armed["size"][0] - S3 * r_tip) < 2e-3,
        "spec_overall_width": p["overall_width"],
        "sweep_diameter": round(2 * r_tip, 5),
        "materials_5_in_order": [m.name for m in obj.data.materials] == MATERIALS,
    },
}
