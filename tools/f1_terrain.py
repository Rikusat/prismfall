# f1_terrain.py — F-1 地形ブロックアウト生成（Blender / bmcp 経由・決定論・docs/16 準拠）
#
# 参照ダイジェスト（docs/16 §0）の地形言語をトレースする:
#   中立 = 疎（緩起伏 ±1 m）/ 管轄 = 縁リッジ 3〜6 m + 入口ギャップ / 巣 = 台地 +2 m /
#   外周 = 山胸壁 8〜15 m（Kling v1_03 の廃墟平原 + 外周壁面化の構図）。
# 直値ゼロ: 幾何は下の CFG のみ（docs/16 §1 と同値）。乱数不使用（全て決定論の調和関数）。
# 出力: assets/stages/STAGE_F1_TERRAIN.glb + 俯瞰/斜俯瞰レンダ（自己レビュー用）。

import math
import os

import bpy
from mathutils import Vector

# ---- CFG（docs/16 §1 と同値を保つ） ----------------------------------------------
FIELD_M = 420.0
GRID_STEP = 3.0                 # 頂点間隔 m（141×141 ≈ 2万頂点）
JR_RADIUS = 70.0                # 管轄半径
JR_CENTER_DIST = 120.0
JR_ANGLES = [90.0, 210.0, 330.0]
RIM_H = 4.5                     # 縁リッジ高（帯 3〜6 の中庸）
RIM_W = 9.0                     # リッジのガウス幅
GAP_HALF_DEG = 16.0             # 入口ギャップ半角（各管轄2口: 中心向き + 接線向き）
NEST_R = 18.0
NEST_H = 2.0
NEST_EDGE = 6.0
EDGE_MTN_START = 30.0           # 外周山の立ち上がり幅
EDGE_MTN_H = 12.0               # 帯 8〜15 の中庸
UNDULATE_H = 0.8                # 中立の緩起伏（±1 m 未満）
# ---- r2 追加（自己レビュー1周目の是正 / 参照 = 鉱石の鋭さ・亀裂スラブ・崩れた遺構） -----
RIM_JAG = 1.4                   # リッジ上の高周波ギザ（結晶質の鋭さ）
RIM_VAR = 0.35                  # リッジ高の方位変調（±35% = 崩れた遺構感）
SLAB_Q = 3.0                    # 中立起伏の段差量子化（1/3 m 刻み = 亀裂スラブ）
HUB_BOWL_D = 0.6                # 中央ハブの浅い窪み（「家」の読み）
HUB_BOWL_R = 60.0
EDGE_JAG = 3.0                  # 外周山の結晶ギザ
OUT = r"C:\Users\佐藤　陸\prismfall\prismfall\assets\stages\STAGE_F1_TERRAIN.glb"
PREVIEW_DIR = r"C:\Users\佐藤　陸\prismfall\prismfall\assets\preview\F1"
RENDER_TAG = "r2"               # レビュー周回タグ（r1→r2 で上書きしない）

CENTERS = [(JR_CENTER_DIST * math.cos(math.radians(a)),
            JR_CENTER_DIST * math.sin(math.radians(a))) for a in JR_ANGLES]


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def gap_mask(cx, cy, px, py):
    """入口ギャップ: 管轄中心から見た方位が「マップ中心向き」±GAP と「接線向き(+90°)」±GAP で
    リッジを 0 に落とす（0=ギャップ, 1=リッジ有効）"""
    to_map = math.degrees(math.atan2(-cy, -cx))          # 管轄中心 → マップ中心
    ang = math.degrees(math.atan2(py - cy, px - cx))
    m = 1.0
    for gap_dir in (to_map, to_map + 100.0):             # 2口目はやや接線寄り
        d = abs((ang - gap_dir + 180.0) % 360.0 - 180.0)
        m = min(m, smooth01((d - GAP_HALF_DEG) / 10.0))
    return m


def height(px, py):
    # 中立の緩起伏は段差量子化して「亀裂スラブ」化（参照: concept_02 の割れ舗装）
    u = UNDULATE_H * math.sin(px * 0.011 + 1.7) * math.sin(py * 0.013 + 0.4) \
        + 0.5 * UNDULATE_H * math.sin((px + py) * 0.007 + 3.1)
    h = math.floor(u * SLAB_Q) / SLAB_Q
    # 中央ハブの浅い窪み
    r0 = math.hypot(px, py)
    h -= HUB_BOWL_D * smooth01((HUB_BOWL_R - r0) / 25.0)
    for zi, (cx, cy) in enumerate(CENTERS):
        d = math.hypot(px - cx, py - cy)
        ang = math.atan2(py - cy, px - cx)
        rim_gauss = math.exp(-((d - JR_RADIUS) / RIM_W) ** 2) * gap_mask(cx, cy, px, py)
        # リッジ: 方位変調（崩れた遺構）+ 高周波ギザ（結晶の鋭さ）
        rim_h = RIM_H * (1.0 + RIM_VAR * math.sin(ang * 5.0 + zi * 2.1))
        h += rim_gauss * (rim_h + RIM_JAG * abs(math.sin(d * 0.9 + ang * 3.0)))
        # 巣の台地
        if d < NEST_R + NEST_EDGE:
            h += NEST_H * smooth01((NEST_R + NEST_EDGE - d) / NEST_EDGE)
        # 管轄内の岩性うねり（密度感・中立より粗い）
        if d < JR_RADIUS:
            h += 0.5 * math.sin(px * 0.05 + cy) * math.sin(py * 0.05 + cx) \
                * smooth01((JR_RADIUS - d) / 15.0)
    # 外周山胸壁: 結晶山脈（額縁にならないよう方位・ギザ変調）
    half = FIELD_M / 2.0
    e = min(half - abs(px), half - abs(py))
    if e < EDGE_MTN_START:
        t = (EDGE_MTN_START - e) / EDGE_MTN_START
        ridge = 0.7 + 0.3 * abs(math.sin(px * 0.09) * math.sin(py * 0.11))
        h += t * t * (EDGE_MTN_H * ridge + EDGE_JAG * abs(math.sin((px - py) * 0.13)))
    return h


# ---- シーン初期化 ----------------------------------------------------------------
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

n = int(FIELD_M / GRID_STEP) + 1
half = FIELD_M / 2.0
verts = []
for j in range(n):
    for i in range(n):
        x = -half + i * GRID_STEP
        y = -half + j * GRID_STEP
        verts.append((x, y, height(x, y)))
faces = []
for j in range(n - 1):
    for i in range(n - 1):
        a = j * n + i
        faces.append((a, a + 1, a + n + 1, a + n))

me = bpy.data.meshes.new("STAGE_F1_TERRAIN")
me.from_pydata(verts, [], faces)
me.update()
mat = bpy.data.materials.new("F1_TERRAIN")
me.materials.append(mat)
ob = bpy.data.objects.new("STAGE_F1_TERRAIN", me)
bpy.context.scene.collection.objects.link(ob)

zmin = min(v[2] for v in verts)
zmax = max(v[2] for v in verts)

# ---- レンダ（自己レビュー用: 俯瞰 + 斜俯瞰） --------------------------------------
os.makedirs(PREVIEW_DIR, exist_ok=True)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", type="SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(55), 0, math.radians(30))
bpy.context.scene.collection.objects.link(sun)
scene = bpy.context.scene
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
scene.render.film_transparent = False
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.015, 0.05, 1)
scene.world = world

renders = []
cam_specs = [
    ("top", (0, 0, 620), (0, 0, 0), True),
    ("oblique", (-250, -320, 170), (math.radians(64), 0, math.radians(-38)), False),
]
for tag, loc, rot, ortho in cam_specs:
    cam = bpy.data.objects.new(f"Cam_{tag}", bpy.data.cameras.new(tag))
    cam.location = loc
    cam.rotation_euler = rot
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = FIELD_M * 1.08
    else:
        cam.data.lens = 24
    bpy.context.scene.collection.objects.link(cam)
    scene.camera = cam
    path = os.path.join(PREVIEW_DIR, f"blockout_{RENDER_TAG}_{tag}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    renders.append(path)

# ---- エクスポート -----------------------------------------------------------------
for o in bpy.context.selected_objects:
    o.select_set(False)
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True,
                          export_apply=True, export_yup=True, export_materials="EXPORT",
                          export_cameras=False, export_lights=False, export_animations=False)

result = {
    "verts": len(verts), "tris": len(faces) * 2,
    "z_range_m": [round(zmin, 2), round(zmax, 2)],
    "glb": OUT, "renders": renders,
    "cfg": {"field": FIELD_M, "jr_radius": JR_RADIUS, "rim_h": RIM_H,
            "nest_h": NEST_H, "edge_mtn_h": EDGE_MTN_H},
}
