# Blender（裏で動かす・v01b）: README の「色の扱い」の手順を、そのまま Blender の中で組んで描く = 手順が画で効くかの確かめ。
# 値 = color_recipe.json（fit_blender.py の当てはめの結果を Muse 向けに書き直した物）。
# 組むもの: World（光 = W / カメラに見える空 = B を Light Path で分ける）・太陽・glTF の発光の倍率・結晶の Principled・ランタン（夜）・
#           Color Management（Filmic / High Contrast）・コンポジター（彩度 → 周辺減光の絵を掛ける → [Glare の Bloom]）。
# 使い方: blender -b --factory-startup --python bl_recipe_test.py -- <時刻,…> <見本,…> <bloom の組,…> [幅]
import bpy
import json
import math
import os
import sys
import time

EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
OUT = "C:/xgear_tools/map3d/out/bl_recipe"
os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TIMES = argv[0].split(",")
VIEWS = argv[1].split(",")
BLOOMS = argv[2].split(",") if len(argv) > 2 else ["none"]
RW = int(argv[3]) if len(argv) > 3 else 800
RH = RW * 9 // 16
R = json.load(open(EXP + "/sky/color_recipe.json", encoding="utf-8"))
cams = json.load(open(EXP + "/sky/ref_cameras.json", encoding="utf-8"))["views"]
t0 = time.time()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=EXP + "/scene/scene_all.gltf")


def tile_mat(name, img_path, rough_path, tile_m):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / tile_m, 1 / tile_m, 1.0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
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


def crystal_mat(name, surf):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in surf.items():
        b.inputs[k].default_value = (*v, 1.0) if isinstance(v, list) else v
    return m


T = R["tiles"]
m_plaza = tile_mat("XG_floor_plaza", EXP + "/" + T["plaza_arena_color"], EXP + "/" + T["roughness"], T["tile_m"])
m_road = tile_mat("XG_floor_road", EXP + "/" + T["road_color"], EXP + "/" + T["roughness"], T["tile_m"])
m_cry = crystal_mat("XG_crystal_field", R["crystal_surface"])
m_core = crystal_mat("XG_crystal_core", R["crystal_surface"])
GLOW_KEYS = tuple(R["glow_material_keys"])
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    for s in o.material_slots:
        if not s.material:
            continue
        n = s.material.name
        if any(x in n for x in ("ARENA_LB", "PLAZA_LB", "BASE_A_LB", "BASE_B_LB")):
            s.material = m_plaza
        elif "ROAD_LB" in n:
            s.material = m_road
        elif "CRYSTAL2" in n:
            s.material = m_cry
        elif "CORE2" in n or "SUBTREE" in n:
            s.material = m_core
emis = {"glow": [], "aemis": [], "unlit": []}
for m in bpy.data.materials:
    if not m.use_nodes or m.name.startswith("XG_"):
        continue
    gp = "glow" if any(k in m.name for k in GLOW_KEYS) else "aemis"
    for nd in m.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            emis[gp].append((nd, "Emission Strength", nd.inputs["Emission Strength"].default_value))
        elif nd.type in ("EMISSION", "BACKGROUND"):
            emis["unlit"].append((nd, "Strength", nd.inputs["Strength"].default_value))
lamps = [(o, o.data.energy) for o in bpy.data.objects if o.type == "LIGHT"]
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 16
sc.eevee.light_threshold = 1e-5      # 灯の届く距離を強さで切らない（既定 0.01 = 弱い灯ほど近くで切れる = 光ごとの画が線形に足せなくなる）
try:
    sc.eevee.shadow_pool_size = R.get("eevee_shadow_pool_size", "1024")       # 夜 = 点光源 40 + 太陽で既定（512 MB）があふれる（"Shadow buffer full"）= 1024 が上限
except Exception as e:  # noqa: BLE001
    print("shadow_pool_size", e)
sc.render.resolution_x, sc.render.resolution_y = RW, RH
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.color_depth = "8"
CM = R["color_management"]
sc.view_settings.view_transform = CM["view_transform"]
sc.view_settings.look = CM["look"]
sc.view_settings.exposure = CM["exposure"]
sc.view_settings.gamma = 1.0
sun_d = bpy.data.lights.new("XG_SUN", "SUN")
sun_d.angle = math.radians(R["sun_angle_deg"])
sun = bpy.data.objects.new("XG_SUN", sun_d)
sc.collection.objects.link(sun)
# World: Environment → Background（光）と Background（カメラ）を Light Path の Is Camera Ray で混ぜる
w = bpy.data.worlds.new("XG_WORLD")
sc.world = w
w.use_nodes = True
wt = w.node_tree
for n in list(wt.nodes):
    wt.nodes.remove(n)
env = wt.nodes.new("ShaderNodeTexEnvironment")
bg_l = wt.nodes.new("ShaderNodeBackground")
bg_c = wt.nodes.new("ShaderNodeBackground")
lp = wt.nodes.new("ShaderNodeLightPath")
mix = wt.nodes.new("ShaderNodeMixShader")
wo = wt.nodes.new("ShaderNodeOutputWorld")
wt.links.new(env.outputs["Color"], bg_l.inputs["Color"])
wt.links.new(env.outputs["Color"], bg_c.inputs["Color"])
wt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
wt.links.new(bg_l.outputs["Background"], mix.inputs[1])
wt.links.new(bg_c.outputs["Background"], mix.inputs[2])
wt.links.new(mix.outputs["Shader"], wo.inputs["Surface"])
cd = bpy.data.cameras.new("XG_CAM")
cam = bpy.data.objects.new("XG_CAM", cd)
sc.collection.objects.link(cam)
sc.camera = cam
# 周辺減光の絵（1/(1 + a·r²)²・r² = x² + (y·H/W)²・x, y = −1〜1）
VA = R["compositor"]["vignette_a"]
vimg = bpy.data.images.new("XG_vignette", RW, RH, float_buffer=True, alpha=False)
vimg.colorspace_settings.name = "Non-Color"
px = []
for yy in range(RH):
    ny = ((yy + 0.5) / RH * 2 - 1) * RH / RW
    for xx in range(RW):
        nx = (xx + 0.5) / RW * 2 - 1
        v = 1.0 / (1.0 + VA * (nx * nx + ny * ny)) ** 2
        px += (v, v, v, 1.0)
vimg.pixels.foreach_set(px)
# コンポジター（Blender 5.x = ノードの組）: Render Layers → [Glare（Bloom）] → Color Correction（彩度）→ 掛ける（周辺減光の絵）→ 出口
ng = bpy.data.node_groups.new("XG_comp", "CompositorNodeTree")
ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
sc.compositing_node_group = ng
rl = ng.nodes.new("CompositorNodeRLayers")
cc = ng.nodes.new("CompositorNodeColorCorrection")
cc.inputs[2].default_value = R["compositor"]["saturation"]          # 先頭の Saturation = Master
im = ng.nodes.new("CompositorNodeImage")
im.image = vimg
mul = ng.nodes.new("ShaderNodeMix")
mul.data_type = "RGBA"
mul.blend_type = "MULTIPLY"
mul.inputs["Factor"].default_value = 1.0
gl = ng.nodes.new("CompositorNodeGlare")
go = ng.nodes.new("NodeGroupOutput")
ng.links.new(cc.outputs["Image"], mul.inputs[6])
ng.links.new(im.outputs["Image"], mul.inputs[7])
ng.links.new(mul.outputs[2], go.inputs[0])


def set_bloom(b):
    """UE の順 = (場面 + Bloom) → 周辺減光 → 色の調整（彩度）→ トーンの曲線。Blender = Render Layers → [Glare] → Color Correction → 掛ける → 出口。"""
    for l in list(ng.links):
        if l.to_node in (cc, gl) and l.to_socket.name == "Image":
            ng.links.remove(l)
    if b == "none":
        ng.links.new(rl.outputs["Image"], cc.inputs["Image"])
        return
    cfg = R["compositor"]["bloom_variants"][b]
    gl.inputs["Type"].default_value = "Bloom"
    for k, v in cfg.items():
        gl.inputs[k].default_value = v
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], cc.inputs["Image"])


def set_cam(v):
    b = cams[v]["blender"]
    cam.location = b["location_m"]
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = [math.radians(x) for x in b["rotation_euler_xyz_deg"]]
    cd.sensor_fit = "HORIZONTAL"
    cd.sensor_width = 36.0
    cd.lens = b["lens_mm"]
    cd.clip_start, cd.clip_end = 0.1, 20000.0


rep = {"renders": {}, "lamp_energy_import_W": sorted(set(round(e, 4) for _, e in lamps))[:6]}
for key in TIMES:
    V = R["times"][key]
    env.image = bpy.data.images.load(EXP + "/" + V["world"]["image"], check_existing=True)
    bg_l.inputs["Strength"].default_value = V["world"]["strength_lighting"]
    bg_c.inputs["Strength"].default_value = V["world"]["strength_camera"]
    sun.rotation_euler = [math.radians(x) for x in V["sun"]["rotation_euler_deg"]]
    sun_d.color = V["sun"]["color_linear"]
    sun_d.energy = V["sun"]["strength_W_m2"]
    for grp, lst in emis.items():
        k = V["emission_multipliers"][grp]
        for nd, name, e in lst:
            nd.inputs[name].default_value = e * k
    for o, e in lamps:
        o.data.energy = e * V["lamp_multiplier"]
        o.hide_render = V["lamp_multiplier"] <= 0.0
    for m, c in ((m_cry, V["crystal_field_emission"]), (m_core, V["crystal_core_emission"])):
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = (*c["color"], 1.0)
        b.inputs["Emission Strength"].default_value = c["strength"]
    for v in VIEWS:
        set_cam(v)
        for bl in BLOOMS:
            set_bloom(bl)
            sc.render.filepath = "%s/%s_%s_%s.png" % (OUT, key, v, bl)
            t = time.time()
            bpy.ops.render.render(write_still=True)
            rep["renders"]["%s_%s_%s" % (key, v, bl)] = round(time.time() - t, 1)
    print("BLRECIPE_PROGRESS %s %.0f s" % (key, time.time() - t0), flush=True)
rep["total_sec"] = round(time.time() - t0, 1)
print("BLRECIPE " + json.dumps(rep))
