# Blender（裏で動かす・v01b）: 色の扱いの確かめ用に、見本のカメラから場面を「光ごと」に分けて描く（Eevee・線形の EXR・背景は透明）。
#   world = 空の全周の画（World 強さ 1）の光だけ
#   sun   = 太陽だけ（強さ 1 W/m²・色 = その時刻の太陽の色・向き = blender_hints）
#   glow  = 光の線と印（定数の発光・glTF の強さのまま）/ aemis = ほかの焼いた発光の絵（資産の縁の光を平らに焼いた物）/ unlit = 雲海・霧の層（unlit の板）
#   crys  = 結晶（CRYSTAL2・SUBTREE = 藤色 / CORE2 = 白）の発光だけ（強さ 1）
#   lamp  = 夜のランタンの点光源だけ（glTF の強さのまま）
#   mask  = Workbench の物の色（床 = 赤・結晶 = 緑・コアと中州の樹 = 水色・雲海と霧 = 黄・光の線 = 赤紫・ほか = 青・空 = 黒）
# 床（盤面・円い台・道・拠点）には materials/tiles の床のタイルを、世界の XY で 12 m ごとに貼る。
# 使い方: blender -b --factory-startup --python bl_color_test.py -- <時刻,…> <見本,…> [幅]
import bpy
import json
import math
import os
import sys
import time

EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
OUT = "C:/xgear_tools/map3d/out/bl_color"
os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TIMES = argv[0].split(",") if argv else ["t0000_morning"]
VIEWS = argv[1].split(",") if len(argv) > 1 else ["core_low"]
RW = int(argv[2]) if len(argv) > 2 else 800
RH = RW * 9 // 16
t0 = time.time()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=EXP + "/scene/scene_all.gltf")
t_imp = time.time() - t0
cams = json.load(open(EXP + "/sky/ref_cameras.json", encoding="utf-8"))["views"]
tl = json.load(open(EXP + "/sky/timeline.json", encoding="utf-8"))
hints = json.load(open(EXP + "/sky/blender_hints.json", encoding="utf-8"))["times"]


def srgb8_to_lin(c):
    out = []
    for v in c[:3]:
        v = v / 255.0
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return out


def tile_mat(name, img_path, rough_path):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / 12.0, 1 / 12.0, 1.0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    tex.extension = "REPEAT"
    rt = nt.nodes.new("ShaderNodeTexImage")
    rt.image = bpy.data.images.load(rough_path, check_existing=True)
    rt.image.colorspace_settings.name = "Non-Color"
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], rt.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rt.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def crystal_mat(name, col):
    """UE の結晶の面の値のまま（M_CCK_halo_b_CRYSTAL2: Base (0.02, 0.015, 0.035)・Metallic 0・Specular 0・Roughness 0.6）+ 白い発光（色は当てはめで決める）。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.02, 0.015, 0.035, 1.0)
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Roughness"].default_value = 0.6
    b.inputs["Specular IOR Level"].default_value = 0.0
    b.inputs["Emission Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    b.inputs["Emission Strength"].default_value = 0.0
    return m


tiles = EXP + "/materials/tiles/"
m_plaza = tile_mat("XG_floor_plaza", tiles + "floor_plaza_arena_color.png", tiles + "floor_roughness.png")
m_road = tile_mat("XG_floor_road", tiles + "floor_road_color.png", tiles + "floor_roughness.png")
m_cry = crystal_mat("XG_crystal_field", (0.62, 0.52, 0.95))
m_core = crystal_mat("XG_crystal_core", (0.85, 0.86, 0.92))
cls = {}
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    n = o.name.split(".")[0]
    mats = [s.material.name if s.material else "" for s in o.material_slots]
    if any(x in m for m in mats for x in ("CLOUD_SEA", "MISTSEA")):
        cls[o.name] = "sea"
    elif any(x in m for m in mats for x in ("ARENA_LB", "PLAZA_LB", "BASE_A_LB", "BASE_B_LB")):
        cls[o.name] = "floor"
        for s in o.material_slots:
            if s.material and any(x in s.material.name for x in ("ARENA_LB", "PLAZA_LB", "BASE_A_LB", "BASE_B_LB")):
                s.material = m_plaza
    elif any("ROAD_LB" in m for m in mats):
        cls[o.name] = "floor"
        for s in o.material_slots:
            if s.material and "ROAD_LB" in s.material.name:
                s.material = m_road
    elif any("CRYSTAL2" in m for m in mats):
        cls[o.name] = "crys"
        for s in o.material_slots:
            s.material = m_cry
    elif any(x in m for m in mats for x in ("CORE2", "SUBTREE")):
        cls[o.name] = "core"
        for s in o.material_slots:
            s.material = m_core
    else:
        cls[o.name] = "other"
# 発光の欄を 3 つの組に分けて覚える
GLOW_KEYS = ("GLOW_", "_MARK", "_ZONE", "ISL_")
emis = {"glow": [], "aemis": [], "unlit": []}
for m in bpy.data.materials:
    if not m.use_nodes or m.name in ("XG_crystal_field", "XG_crystal_core"):
        continue
    grp_p = "glow" if any(k in m.name for k in GLOW_KEYS) else "aemis"
    for nd in m.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            emis[grp_p].append((nd, "Emission Strength", nd.inputs["Emission Strength"].default_value))
        elif nd.type in ("EMISSION", "BACKGROUND"):
            emis["unlit"].append((nd, "Strength", nd.inputs["Strength"].default_value))
for o in bpy.data.objects:
    if o.type == "MESH" and cls.get(o.name) == "other" and any(s.material and any(k in s.material.name for k in GLOW_KEYS) for s in o.material_slots):
        cls[o.name] = "glow"
lamps = [o for o in bpy.data.objects if o.type == "LIGHT"]
lamp_e = [(o, o.data.energy) for o in lamps]
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 16
sc.eevee.light_threshold = 1e-5      # 灯の届く距離を強さで切らない（既定 0.01 = 弱い灯ほど近くで切れる = 光ごとの画が線形に足せなくなる）
try:
    sc.eevee.shadow_pool_size = "1024"
except Exception:  # noqa: BLE001
    pass
sc.render.resolution_x, sc.render.resolution_y = RW, RH
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = "OPEN_EXR"
sc.render.image_settings.color_depth = "16"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0
sun_d = bpy.data.lights.new("XG_SUN", "SUN")
sun_d.angle = math.radians(0.7357)
sun = bpy.data.objects.new("XG_SUN", sun_d)
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("XG_WORLD")
sc.world = w
w.use_nodes = True
wt = w.node_tree
for n in list(wt.nodes):
    wt.nodes.remove(n)
env = wt.nodes.new("ShaderNodeTexEnvironment")
bg = wt.nodes.new("ShaderNodeBackground")
wo = wt.nodes.new("ShaderNodeOutputWorld")
wt.links.new(env.outputs["Color"], bg.inputs["Color"])
wt.links.new(bg.outputs["Background"], wo.inputs["Surface"])
cd = bpy.data.cameras.new("XG_CAM")
cam = bpy.data.objects.new("XG_CAM", cd)
sc.collection.objects.link(cam)
sc.camera = cam


def set_cam(v):
    b = cams[v]["blender"]
    cam.location = b["location_m"]
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = [math.radians(x) for x in b["rotation_euler_xyz_deg"]]
    cd.sensor_fit = "HORIZONTAL"
    cd.sensor_width = 36.0
    cd.lens = b["lens_mm"]
    cd.clip_start, cd.clip_end = 0.1, 20000.0


def setp(world_k, sun_k, lamp_k, emis_on, crys_k):
    bg.inputs["Strength"].default_value = world_k
    sun_d.energy = sun_k
    sun.hide_render = sun_k == 0.0
    for o, e in lamp_e:
        o.data.energy = e * lamp_k
        o.hide_render = lamp_k == 0.0
    for grp, lst in emis.items():
        for nd, key, e in lst:
            nd.inputs[key].default_value = e if emis_on == grp else 0.0
    for m in (m_cry, m_core):
        m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = crys_k


rep = {"import_sec": round(t_imp, 1), "res": [RW, RH], "classes": {k: sum(1 for v in cls.values() if v == k) for k in ("floor", "crys", "core", "sea", "glow", "other")},
       "lamps": len(lamps), "emis_nodes": {k: len(v) for k, v in emis.items()}, "renders": {}}
for key in TIMES:
    env.image = bpy.data.images.load(EXP + "/sky/%s/sky_%s.exr" % (key, key), check_existing=True)
    h = hints[key]
    sun.rotation_euler = [math.radians(x) for x in h["blender_sun_rotation_euler_deg"]]
    sun_d.color = srgb8_to_lin(tl["per_key_values"][key]["sun_color_srgb8"])
    for v in VIEWS:
        set_cam(v)
        passes = [("world", (1.0, 0.0, 0.0, "", 0.0)), ("sun", (0.0, 1.0, 0.0, "", 0.0)), ("glow", (0.0, 0.0, 0.0, "glow", 0.0)),
                  ("aemis", (0.0, 0.0, 0.0, "aemis", 0.0)), ("unlit", (0.0, 0.0, 0.0, "unlit", 0.0)), ("crys", (0.0, 0.0, 0.0, "", 1.0))]
        if key == "t0300_night":
            passes.append(("lamp", (0.0, 0.0, 1.0, "", 0.0)))
        for pn, args in passes:
            setp(*args)
            sc.render.filepath = "%s/%s_%s_%s.exr" % (OUT, key, v, pn)
            t = time.time()
            bpy.ops.render.render(write_still=True)
            rep["renders"]["%s_%s_%s" % (key, v, pn)] = round(time.time() - t, 1)
        print("BLCOLOR_PROGRESS %s %s %.0f s" % (key, v, time.time() - t0), flush=True)
# 物の色の面（Workbench）
sc.render.engine = "BLENDER_WORKBENCH"
sc.render.film_transparent = False
sc.display.shading.light = "FLAT"
sc.display.shading.color_type = "OBJECT"
sc.display.render_aa = "OFF"
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.color_depth = "8"
sc.view_settings.view_transform = "Standard"
col = {"floor": (1, 0, 0, 1), "crys": (0, 1, 0, 1), "core": (0, 1, 1, 1), "sea": (1, 1, 0, 1), "glow": (1, 0, 1, 1), "other": (0, 0, 1, 1)}
for o in bpy.data.objects:
    if o.type == "MESH":
        o.color = col[cls.get(o.name, "other")]
w.use_nodes = False
w.color = (0, 0, 0)
sc.display.shading.background_type = "WORLD"
for v in VIEWS:
    set_cam(v)
    sc.render.filepath = "%s/mask_%s.png" % (OUT, v)
    bpy.ops.render.render(write_still=True)
rep["total_sec"] = round(time.time() - t0, 1)
print("BLCOLOR " + json.dumps(rep))
