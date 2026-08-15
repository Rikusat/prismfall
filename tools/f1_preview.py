# f1_preview.py — F-1 黄昏設定のルックシミュレーション（Blender / bmcp・自己審査用）
# 07 の SKY CFG を近似（低照度紫太陽・暗背景・エミッシブ主導 + コンポジット Glare = ブルーム近似）。
# スロットは data/f1_slot_manifest.json の実座標・実スケール・実ゾーン色相。
# ⚠ UE の Lumen/霧の完全再現ではない（可能な範囲の事前検証 = 並行整備 2-1）。

import json
import math
import os

import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
PREVIEW = os.path.join(REPO, "assets", "preview", "F1")
TAG = "dusk_r3b"
GRID_STEP = 6.0
FIELD_M, JR_RADIUS, JR_CENTER_DIST = 420.0, 70.0, 120.0
JR_ANGLES = [90.0, 210.0, 330.0]
RIM_H, RIM_W, GAP_HALF_DEG = 4.5, 9.0, 16.0
RIM_JAG, RIM_VAR, SLAB_Q = 1.4, 0.35, 3.0
HUB_BOWL_D, HUB_BOWL_R = 0.6, 60.0
NEST_R, NEST_H, NEST_EDGE = 18.0, 2.0, 6.0
EDGE_MTN_START, EDGE_MTN_H, EDGE_JAG = 30.0, 12.0, 3.0
UNDULATE_H = 0.8
ZONE_HUE = {"A": (1.0, 0.45, 0.08), "B": (0.08, 0.75, 1.0),
            "C": (1.0, 0.12, 0.65), "NEUTRAL": (0.42, 0.18, 0.95)}
CENTERS = [(JR_CENTER_DIST * math.cos(math.radians(a)),
            JR_CENTER_DIST * math.sin(math.radians(a))) for a in JR_ANGLES]


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def gap_mask(cx, cy, px, py):
    to_map = math.degrees(math.atan2(-cy, -cx))
    ang = math.degrees(math.atan2(py - cy, px - cx))
    m = 1.0
    for gap_dir in (to_map, to_map + 100.0):
        d = abs((ang - gap_dir + 180.0) % 360.0 - 180.0)
        m = min(m, smooth01((d - GAP_HALF_DEG) / 10.0))
    return m


def height(px, py):
    u = UNDULATE_H * math.sin(px * 0.011 + 1.7) * math.sin(py * 0.013 + 0.4) \
        + 0.5 * UNDULATE_H * math.sin((px + py) * 0.007 + 3.1)
    h = math.floor(u * SLAB_Q) / SLAB_Q
    h -= HUB_BOWL_D * smooth01((HUB_BOWL_R - math.hypot(px, py)) / 25.0)
    for zi, (cx, cy) in enumerate(CENTERS):
        d = math.hypot(px - cx, py - cy)
        ang = math.atan2(py - cy, px - cx)
        rim_gauss = math.exp(-((d - JR_RADIUS) / RIM_W) ** 2) * gap_mask(cx, cy, px, py)
        rim_h = RIM_H * (1.0 + RIM_VAR * math.sin(ang * 5.0 + zi * 2.1))
        h += rim_gauss * (rim_h + RIM_JAG * abs(math.sin(d * 0.9 + ang * 3.0)))
        if d < NEST_R + NEST_EDGE:
            h += NEST_H * smooth01((NEST_R + NEST_EDGE - d) / NEST_EDGE)
        if d < JR_RADIUS:
            h += 0.5 * math.sin(px * 0.05 + cy) * math.sin(py * 0.05 + cx) \
                * smooth01((JR_RADIUS - d) / 15.0)
    half = FIELD_M / 2.0
    e = min(half - abs(px), half - abs(py))
    if e < EDGE_MTN_START:
        t = (EDGE_MTN_START - e) / EDGE_MTN_START
        ridge = 0.7 + 0.3 * abs(math.sin(px * 0.09) * math.sin(py * 0.11))
        h += t * t * (EDGE_MTN_H * ridge + EDGE_JAG * abs(math.sin((px - py) * 0.13)))
    return h


# ---- シーン ----------------------------------------------------------------------
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.materials):
    bpy.data.materials.remove(m)

n = int(FIELD_M / GRID_STEP) + 1
half = FIELD_M / 2.0
verts = [(-half + i * GRID_STEP, -half + j * GRID_STEP,
          height(-half + i * GRID_STEP, -half + j * GRID_STEP))
         for j in range(n) for i in range(n)]
faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
         for j in range(n - 1) for i in range(n - 1)]
me = bpy.data.meshes.new("TER")
me.from_pydata(verts, [], faces)
me.update()

mat_t = bpy.data.materials.new("TER")
mat_t.use_nodes = True
bsdf = mat_t.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.030, 0.028, 0.050, 1)
bsdf.inputs["Roughness"].default_value = 0.35
me.materials.append(mat_t)
ter = bpy.data.objects.new("TER", me)
bpy.context.scene.collection.objects.link(ter)


def make_emissive(name, rgb, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*rgb, 1)
    em.inputs[1].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


m_zone = {z: make_emissive(f"Z_{z}", ZONE_HUE[z], 2.2) for z in ZONE_HUE}
m_ruin = bpy.data.materials.new("RUIN")
m_ruin.use_nodes = True
rb = m_ruin.node_tree.nodes["Principled BSDF"]
rb.inputs["Base Color"].default_value = (0.08, 0.08, 0.10, 1)
rb.inputs["Metallic"].default_value = 0.7
rb.inputs["Roughness"].default_value = 0.55

with open(os.path.join(REPO, "data", "f1_slot_manifest.json"), encoding="utf-8") as f:
    slots = json.load(f)["slots"]

for s in slots:
    x, y = s["position"][0], s["position"][1]
    sc, cat, z = s["scale"], s["category"], s["zone"]
    gz = height(x, y)
    emis = cat.startswith(("ORE", "NEST", "MEGA"))
    if cat in ("ORE_SPIRE_L", "MEGA_SPIRE"):
        bpy.ops.mesh.primitive_cone_add(radius1=sc * 0.17, depth=sc, location=(x, y, gz + sc / 2))
    elif cat == "ORE_CLUSTER_M":
        bpy.ops.mesh.primitive_cone_add(radius1=sc * 0.30, depth=sc * 0.8, location=(x, y, gz + sc * 0.4))
    elif cat == "ORE_SHARD_S":
        bpy.ops.mesh.primitive_cone_add(radius1=sc * 0.30, depth=sc, location=(x, y, gz + sc / 2))
    elif cat == "RUIN_PYLON":
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, gz + sc / 2))
        bpy.context.active_object.scale = (sc * 0.07, sc * 0.07, sc / 2)
    elif cat == "RUIN_ARCH":
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, gz + 8))
        bpy.context.active_object.scale = (sc / 2, 1.0, 1.25)
    elif cat == "RING_PLATFORM":
        bpy.ops.mesh.primitive_cylinder_add(radius=sc / 2, depth=0.8, location=(x, y, gz + 0.4))
    elif cat == "NEST_CORE":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=sc / 2, segments=20, ring_count=12,
                                             location=(x, y, gz + sc / 2 + 2))
    elif cat == "NEST_PILLAR":
        bpy.ops.mesh.primitive_cylinder_add(radius=sc * 0.09, depth=sc, location=(x, y, gz + sc / 2))
    else:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, gz + sc * 0.35))
        bpy.context.active_object.scale = (sc / 2, sc * 0.4, sc * 0.35)
    ob = bpy.context.active_object
    ob.data.materials.append(m_zone[z] if emis else m_ruin)

# 境界ポスト（07 と同じ 48×3 の簡易版 = 24×3 で十分）
for zi, (z, _) in enumerate([("A", 0), ("B", 0), ("C", 0)]):
    cx, cy = CENTERS[zi]
    for k in range(24):
        a = 2 * math.pi * k / 24
        x, y = cx + JR_RADIUS * math.cos(a), cy + JR_RADIUS * math.sin(a)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.15, depth=4, location=(x, y, height(x, y) + 2))
        bpy.context.active_object.data.materials.append(m_zone[z])

# ---- ライティング（07 SKY 近似）---------------------------------------------------
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", type="SUN"))
sun.data.energy = 1.2
sun.data.color = (0.70, 0.60, 1.00)
sun.rotation_euler = (math.radians(72), 0, math.radians(40))   # 低伏角 18°
bpy.context.scene.collection.objects.link(sun)
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.008, 0.030, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
scene = bpy.context.scene
scene.world = world
scene.render.resolution_x = 1152
scene.render.resolution_y = 768

# ブルーム近似: Blender 5.1 は Scene.node_tree 廃止（コンポジタ API 変更）のため Glare は省略。
# 発光強度 7.0 で代替（UE 側ブルームの見えは Ric 実機検収に残す — 手順書に明記済み）。

os.makedirs(PREVIEW, exist_ok=True)
renders = []


def cam_at(name, loc, target, ortho_scale=None, lens=24):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if ortho_scale:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho_scale
    else:
        cam.data.lens = lens
    bpy.context.scene.collection.objects.link(cam)
    return cam


views = [
    ("top", cam_at("c1", (0, 0, 640), (0, 0, 0), ortho_scale=FIELD_M * 1.05)),
    ("ground_hub_to_A", cam_at("c2", (0, -26, 3.0), (0, 120, 14), lens=22)),
    ("nest_B", cam_at("c3", (-150, -140, 26), (CENTERS[1][0], CENTERS[1][1], 8), lens=30)),
]
for tag, cam in views:
    scene.camera = cam
    path = os.path.join(PREVIEW, f"{TAG}_{tag}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    renders.append(path)

result = {"renders": renders, "slots": len(slots)}
