# -*- coding: utf-8 -*-
"""C-2N: 仮の形（glb）を Blender の画面の外で描く。
   blender -b --factory-startup --python bl_render.py -- <manifest.json> <出力フォルダ> [--cams a,b] [--masks] [--res 1600x900] [--samples 32]"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
man_path, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
opt = {"cams": None, "masks": False, "res": (1600, 900), "samples": 32, "mask_res": (800, 450)}
i = 2
while i < len(argv):
    if argv[i] == "--cams":
        opt["cams"] = argv[i + 1].split(","); i += 2
    elif argv[i] == "--masks":
        opt["masks"] = True; i += 1
    elif argv[i] == "--res":
        w, h = argv[i + 1].split("x"); opt["res"] = (int(w), int(h)); i += 2
    elif argv[i] == "--samples":
        opt["samples"] = int(argv[i + 1]); i += 2
    else:
        i += 1
man = json.load(open(man_path, encoding="utf-8"))
os.makedirs(out, exist_ok=True)
LOOK = man.get("look") or {}

# ---- 材の類の見え（仮の形 = 形と配置を読むための色。質感の目標ではない）----
DEF = {
    "FLOOR":   dict(base=(0.20, 0.19, 0.25), rough=0.45, metal=0.15),
    "ROAD":    dict(base=(0.34, 0.33, 0.40), rough=0.35, metal=0.25),
    "PLAZA":   dict(base=(0.30, 0.29, 0.37), rough=0.3, metal=0.3),
    "GRASS":   dict(base=(0.13, 0.19, 0.09), rough=0.9, metal=0.0),
    "CLIFF":   dict(base=(0.30, 0.27, 0.33), rough=0.85, metal=0.0),
    "BRIDGE":  dict(base=(0.38, 0.37, 0.45), rough=0.4, metal=0.3),
    "PIER":    dict(base=(0.30, 0.28, 0.35), rough=0.6, metal=0.1),
    "WALL":    dict(base=(0.32, 0.30, 0.38), rough=0.5, metal=0.25),
    "COVER":   dict(base=(0.30, 0.28, 0.37), rough=0.5, metal=0.25),
    "TRIM":    dict(base=(0.45, 0.44, 0.52), rough=0.35, metal=0.5),
    "GLOW_W":  dict(base=(0.0, 0.0, 0.0), emis=(0.75, 0.85, 1.0), ek=4.0),
    "GLOW_A":  dict(base=(0.0, 0.0, 0.0), emis=(0.15, 0.45, 1.0), ek=6.0),
    "GLOW_B":  dict(base=(0.0, 0.0, 0.0), emis=(1.0, 0.15, 0.3), ek=6.0),
    "GLOW_V":  dict(base=(0.0, 0.0, 0.0), emis=(0.62, 0.30, 1.0), ek=5.0),
    "CRYSTAL": dict(base=(0.40, 0.25, 0.70), rough=0.15, metal=0.0, emis=(0.55, 0.30, 1.0), ek=0.7),
    "CORE":    dict(base=(0.30, 0.42, 0.95), rough=0.1, metal=0.0, emis=(0.35, 0.50, 1.0), ek=0.8),
    "CRADLE":  dict(base=(0.42, 0.41, 0.50), rough=0.4, metal=0.55),
    "RELIC":   dict(base=(0.9, 0.7, 0.3), rough=0.25, metal=1.0, emis=(1.0, 0.75, 0.35), ek=2.0),
    "BASE_A":  dict(base=(0.15, 0.25, 0.50), rough=0.3, metal=0.4, emis=(0.15, 0.45, 1.0), ek=1.6),
    "BASE_B":  dict(base=(0.50, 0.12, 0.18), rough=0.3, metal=0.4, emis=(1.0, 0.15, 0.3), ek=1.6),
    "SUB":     dict(base=(0.36, 0.33, 0.45), rough=0.35, metal=0.4, emis=(0.6, 0.5, 1.0), ek=1.5),
    "RELAY":   dict(base=(0.36, 0.33, 0.45), rough=0.35, metal=0.4, emis=(0.4, 0.8, 1.0), ek=1.5),
    "RES":     dict(base=(0.34, 0.33, 0.40), rough=0.4, metal=0.3, emis=(0.4, 1.0, 0.85), ek=1.5),
    "ROCK":    dict(base=(0.34, 0.30, 0.36), rough=0.9, metal=0.0),
    "RIDGE1":  dict(base=(0.30, 0.27, 0.36), rough=0.95, metal=0.0),
    "RIDGE2":  dict(base=(0.38, 0.35, 0.46), rough=0.95, metal=0.0),
    "RIDGE3":  dict(base=(0.46, 0.43, 0.56), rough=0.95, metal=0.0),
    "CLOUD":   dict(base=(0.86, 0.84, 0.92), rough=1.0, metal=0.0, cloud=True),
    "WATER":   dict(base=(0.75, 0.85, 1.0), rough=0.2, metal=0.0, emis=(0.7, 0.85, 1.0), ek=0.6),
    # C-2N-B: 設計の材の表（LOOK["mats"]）が必ず上書きする。ここは表に無いときの落ち先（闘技場の床 = PLAZA と同じ値）
    "ARENA":   dict(base=(0.30, 0.29, 0.37), rough=0.3, metal=0.3),
    "ZONE":    dict(base=(0.0, 0.0, 0.0), emis=(0.75, 0.85, 1.0), ek=3.0),
    "MARK":    dict(base=(0.0, 0.0, 0.0), emis=(0.75, 0.85, 1.0), ek=3.0),
    "MARK2":   dict(base=(0.0, 0.0, 0.0), emis=(0.75, 0.85, 1.0), ek=3.0),
}
for k, v in (LOOK.get("mats") or {}).items():
    DEF.setdefault(k, {}).update({kk: (tuple(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()})


def mat_pbr(name, d):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    out_n = nt.nodes.get("Material Output")
    b.inputs["Base Color"].default_value = (*d.get("base", (0.2, 0.2, 0.2)), 1.0)
    b.inputs["Roughness"].default_value = d.get("rough", 0.5)
    b.inputs["Metallic"].default_value = d.get("metal", 0.0)
    if d.get("emis"):
        b.inputs["Emission Color"].default_value = (*d["emis"], 1.0)
        b.inputs["Emission Strength"].default_value = d.get("ek", 1.0)
    if d.get("cloud"):
        # 雲海: 世界の位置の雑音で明暗の斑（上から見て雲の形が読める）
        tcn = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = LOOK.get("cloud_scale", 0.0035)
        nz.inputs["Detail"].default_value = 6.0
        nz.inputs["Roughness"].default_value = 0.62
        nt.links.new(tcn.outputs["Object"], nz.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position = 0.38
        cr.color_ramp.elements[0].color = (*LOOK.get("cloud_lo", (0.48, 0.45, 0.60)), 1.0)
        cr.color_ramp.elements[1].position = 0.70
        cr.color_ramp.elements[1].color = (*LOOK.get("cloud_hi", (0.95, 0.93, 0.98)), 1.0)
        nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
        nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    fd = LOOK.get("fog_density", 0.0)
    if fd > 0 and out_n is not None:
        # 距離の霧: f = min(fog_max, 1 − exp(−fog_density × max(0, 距離 − fog_start)))。体積は使わない（雑音が出た）
        cam = nt.nodes.new("ShaderNodeCameraData")
        sub = nt.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
        sub.inputs[1].default_value = LOOK.get("fog_start", 30.0)
        nt.links.new(cam.outputs["View Distance"], sub.inputs[0])
        mx0 = nt.nodes.new("ShaderNodeMath"); mx0.operation = "MAXIMUM"; mx0.inputs[1].default_value = 0.0
        nt.links.new(sub.outputs["Value"], mx0.inputs[0])
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = -fd
        nt.links.new(mx0.outputs["Value"], mul.inputs[0])
        ex = nt.nodes.new("ShaderNodeMath"); ex.operation = "EXPONENT"
        nt.links.new(mul.outputs["Value"], ex.inputs[0])
        one = nt.nodes.new("ShaderNodeMath"); one.operation = "SUBTRACT"; one.inputs[0].default_value = 1.0
        nt.links.new(ex.outputs["Value"], one.inputs[1])
        cap = nt.nodes.new("ShaderNodeMath"); cap.operation = "MINIMUM"; cap.inputs[1].default_value = LOOK.get("fog_max", 0.92)
        nt.links.new(one.outputs["Value"], cap.inputs[0])
        fe = nt.nodes.new("ShaderNodeEmission")
        fe.inputs["Color"].default_value = (*LOOK.get("fog_color", (0.72, 0.66, 0.88)), 1.0)
        fe.inputs["Strength"].default_value = LOOK.get("fog_strength", 1.0)
        ms = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(cap.outputs["Value"], ms.inputs["Fac"])
        nt.links.new(b.outputs["BSDF"], ms.inputs[1])
        nt.links.new(fe.outputs["Emission"], ms.inputs[2])
        for l in list(nt.links):
            if l.to_node == out_n and l.to_socket.name == "Surface":
                nt.links.remove(l)
        nt.links.new(ms.outputs["Shader"], out_n.inputs["Surface"])
    return m


def mat_emis(name, rgb, k=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*rgb, 1.0)
    e.inputs["Strength"].default_value = k
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs["Emission"], o.inputs["Surface"])
    return m


# ---- 場面を空にして取り込む ----
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
sc = bpy.context.scene
objs = {}
log = []
for g in man["glbs"]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=g["path"])
    new = [o for o in bpy.data.objects if o not in before]
    objs[g["cls"]] = [o for o in new if o.type == "MESH"]
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)

# 軸の検査（印の四面体: 盤面の座標 (97〜103, 197〜203, 30〜33) に来るはず）
mk = objs.pop("MARKER", [])
ok_axis = False
if mk:
    vs = [mk[0].matrix_world @ v.co for v in mk[0].data.vertices]
    mn = [min(v[k] for v in vs) for k in range(3)]
    mx = [max(v[k] for v in vs) for k in range(3)]
    want_mn, want_mx = (97.0, 197.0, 30.0), (103.0, 203.0, 33.0)
    ok_axis = all(abs(mn[k] - want_mn[k]) < 0.05 and abs(mx[k] - want_mx[k]) < 0.05 for k in range(3))
    log.append("[C2N-BL] 軸の印 min %s max %s → %s" % ([round(v, 2) for v in mn], [round(v, 2) for v in mx], "✅ (x, y, z) のまま" if ok_axis else "🔴 写像が違う"))
    for o in mk:
        bpy.data.objects.remove(o, do_unlink=True)
if not ok_axis:
    print("\n".join(log))
    raise SystemExit("🔴 軸の検査に落ちた = 描かない")

# 🔴 C-2N-D: 置く物の見えの類（PX_<種類>_<類> / PXA_<種類>_<類>）。設計の絵 = 手続き生成の仮の形（資産は描かない）:
#    PXA_* = 資産のときだけの手続きの形（柱の石の台・門の足）→ 描かない
#    当たりの類の PX_* = 元の類に同じ形が在る（写し）→ 描かない（重なる）
#    当たりでない類から取り出した PX_*（ハローの橋脚・縁の岩）→ 元の類へ戻す（材と型抜きが元の類のまま）
KEEP_IN_CLASS = {"COVER", "WALL", "CORE", "CRADLE", "SUB", "RELAY", "RES", "TRIM",     # c2n_kit.WALK_EXTRA
                 "FLOOR", "ROAD", "PLAZA", "ARENA", "BASE_A", "BASE_B"}                 # c2n_kit.DECK_CLASSES
for c in [k for k in objs if k.startswith(("PX_", "PXA_"))]:
    src = next((k for k in sorted(DEF, key=len, reverse=True) if c.endswith("_" + k)), None)
    if src is not None and not c.startswith("PXA_") and src not in KEEP_IN_CLASS:
        objs.setdefault(src, []).extend(objs.pop(c))
        log.append("[C2N-BL] 置く物の見えの類 %s → 類 %s へ戻した" % (c, src))
    else:
        for o in objs.pop(c):
            bpy.data.objects.remove(o, do_unlink=True)
        log.append("[C2N-BL] 置く物の見えの類 %s は描かない（%s）" % (c, "元の類が不明 🔴" if src is None else ("資産のときだけの形" if c.startswith("PXA_") else "当たりの類の写し")))

MATS = {c: mat_pbr("C2N_" + c, DEF.get(c, {})) for c in objs}
for c, lst in objs.items():
    for o in lst:
        o.data.materials.clear()
        o.data.materials.append(MATS[c])

# ---- 空・太陽・灯（体積の霧は使わない = 走行の框で縞の雑音が出た。霧は材の側で距離から混ぜる）----
W = bpy.data.worlds.new("C2N_World")
sc.world = W
W.use_nodes = True
wn = W.node_tree
for n in list(wn.nodes):
    wn.nodes.remove(n)
az, el = math.radians(LOOK.get("sun_az", 135.0)), math.radians(LOOK.get("sun_el", 20.0))
sd = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
tc = wn.nodes.new("ShaderNodeTexCoord")
sep = wn.nodes.new("ShaderNodeSeparateXYZ")
wn.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
dh = wn.nodes.new("ShaderNodeVectorMath"); dh.operation = "DOT_PRODUCT"
dh.inputs[1].default_value = Vector((math.cos(az), math.sin(az), 0.0))
wn.links.new(tc.outputs["Generated"], dh.inputs[0])
mr = wn.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = -1.0
mr.inputs["From Max"].default_value = 1.0
wn.links.new(dh.outputs["Value"], mr.inputs["Value"])
hmix = wn.nodes.new("ShaderNodeMix"); hmix.data_type = "RGBA"
wn.links.new(mr.outputs["Result"], hmix.inputs["Factor"])
hmix.inputs["A"].default_value = (*LOOK.get("sky_horizon_anti", LOOK.get("sky_horizon", (0.55, 0.50, 0.72))), 1.0)
hmix.inputs["B"].default_value = (*LOOK.get("sky_horizon_sun", LOOK.get("sky_horizon", (0.95, 0.80, 0.70))), 1.0)
zr = wn.nodes.new("ShaderNodeMapRange")
zr.inputs["From Min"].default_value = 0.0
zr.inputs["From Max"].default_value = LOOK.get("sky_grad_top", 0.45)
wn.links.new(sep.outputs["Z"], zr.inputs["Value"])
zmix = wn.nodes.new("ShaderNodeMix"); zmix.data_type = "RGBA"
wn.links.new(zr.outputs["Result"], zmix.inputs["Factor"])
wn.links.new(hmix.outputs["Result"], zmix.inputs["A"])
zmix.inputs["B"].default_value = (*LOOK.get("sky_zenith", (0.20, 0.22, 0.48)), 1.0)
dot = wn.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
dot.inputs[1].default_value = sd
wn.links.new(tc.outputs["Generated"], dot.inputs[0])
clamp = wn.nodes.new("ShaderNodeClamp")
wn.links.new(dot.outputs["Value"], clamp.inputs["Value"])
pw = wn.nodes.new("ShaderNodeMath"); pw.operation = "POWER"
pw.inputs[1].default_value = LOOK.get("sun_glow_pow", 8.0)
wn.links.new(clamp.outputs["Result"], pw.inputs[0])
gk = wn.nodes.new("ShaderNodeMath"); gk.operation = "MULTIPLY"
gk.inputs[1].default_value = LOOK.get("sun_glow_k", 1.2)
wn.links.new(pw.outputs["Value"], gk.inputs[0])
mix = wn.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "ADD"
wn.links.new(gk.outputs["Value"], mix.inputs["Factor"])
wn.links.new(zmix.outputs["Result"], mix.inputs["A"])
mix.inputs["B"].default_value = (*LOOK.get("sun_glow", (1.0, 0.82, 0.62)), 1.0)
below = wn.nodes.new("ShaderNodeMath"); below.operation = "LESS_THAN"; below.inputs[1].default_value = 0.0
wn.links.new(sep.outputs["Z"], below.inputs[0])
bmix = wn.nodes.new("ShaderNodeMix"); bmix.data_type = "RGBA"
wn.links.new(below.outputs["Value"], bmix.inputs["Factor"])
wn.links.new(mix.outputs["Result"], bmix.inputs["A"])
wn.links.new(hmix.outputs["Result"], bmix.inputs["B"])
bg = wn.nodes.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = LOOK.get("sky_strength", 1.0)
wn.links.new(bmix.outputs["Result"], bg.inputs["Color"])
wo = wn.nodes.new("ShaderNodeOutputWorld")
wn.links.new(bg.outputs["Background"], wo.inputs["Surface"])
vol = None

bpy.ops.object.light_add(type="SUN")
sun = bpy.context.object
sun.data.energy = LOOK.get("sun_strength", 3.0)
sun.data.color = LOOK.get("sun_color", (1.0, 0.86, 0.72))
sun.data.angle = math.radians(2.0)
sun.rotation_mode = "QUATERNION"
sun.rotation_quaternion = sd.to_track_quat("Z", "Y")
for L in man.get("lights", []):
    bpy.ops.object.light_add(type="POINT", location=(L["x"], L["y"], L["z"]))
    o = bpy.context.object
    o.data.energy = L["w"]
    o.data.color = L["rgb"]
    o.data.shadow_soft_size = 0.5
    if L.get("shadow") is False and hasattr(o.data, "use_shadow"):   # C-2N A/B: 影なしの点光（UE で建てる値）
        o.data.use_shadow = False
    if L.get("r", 0) > 0 and hasattr(o.data, "use_custom_distance"):
        o.data.use_custom_distance = True
        o.data.cutoff_distance = L["r"]

# ---- 描画の設定 ----
sc.render.engine = "BLENDER_EEVEE"
ev = sc.eevee
for k, v in (("taa_render_samples", opt["samples"]), ("volumetric_end", 9000.0), ("volumetric_start", 0.5),
             ("volumetric_tile_size", "8"), ("volumetric_samples", 64), ("use_shadows", True)):
    try:
        setattr(ev, k, v)
    except Exception:
        pass


def set_view(standard):
    try:
        sc.view_settings.view_transform = "Standard" if standard else "AgX"
        sc.view_settings.look = "None"
        if not standard:
            for lk in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Punchy", "Punchy"):
                try:
                    sc.view_settings.look = lk
                    break
                except Exception:
                    continue
        sc.view_settings.exposure = 0.0 if standard else LOOK.get("exposure", 0.0)
    except Exception as e:
        log.append("view: %s" % e)


def make_cam(c):
    cd = bpy.data.cameras.new(c["name"])
    ob = bpy.data.objects.new(c["name"], cd)
    sc.collection.objects.link(ob)
    ob.location = c["loc"]
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (math.radians(90.0 + c["pitch"]), 0.0, math.radians(c["yaw"] - 90.0))
    cd.sensor_fit = "HORIZONTAL"
    if c.get("ortho"):
        cd.type = "ORTHO"
        cd.ortho_scale = c["ortho"]
    else:
        cd.angle = math.radians(c["hfov"])
    cd.clip_start, cd.clip_end = 0.1, 30000.0
    return ob


cams = [c for c in man["cams"] if (opt["cams"] is None or c["name"] in opt["cams"])]
set_view(False)
sc.render.image_settings.file_format = "PNG"
for c in cams:
    ob = make_cam(c)
    sc.camera = ob
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = opt["res"][0], opt["res"][1], 100
    sc.render.filepath = os.path.join(out, c["name"] + ".png")
    bpy.ops.render.render(write_still=True)
    log.append("[C2N-BL] 描いた %s" % c["name"])

# ---- 型抜き（走行の框だけ）: コア / 遠景 / 空 を白・ほかを黒 ----
if opt["masks"]:
    set_view(True)
    K = mat_emis("C2N_MASK_K", (0.0, 0.0, 0.0), 0.0)
    Wm = mat_emis("C2N_MASK_W", (1.0, 1.0, 1.0), 1.0)
    groups = {"core": {"CORE", "CRADLE", "RELIC"}, "far": {"RIDGE1", "RIDGE2", "RIDGE3", "CLOUD", "ROCK", "WATER"}, "sky": set(),
              "team": {"BASE_A", "BASE_B", "GLOW_A", "GLOW_B"}, "crystal": {"CRYSTAL", "GLOW_V"},
              # C-2N-B: 闘技場の床（ARENA）も道の類に入れる = 真上の框の露出の計器（道の L* 45 ± 3）の母集団を前の版（闘技場の床 = PLAZA）と揃える
              "road": {"ROAD", "PLAZA", "FLOOR", "ARENA"},
              # C-2N 直し 2（CC）: 構造物の面（遮蔽・胸壁・口の柱・水道橋・橋脚・空洞の内壁・コアの台）= 日の当たらない面が読めるか（敵対的レビュー n1）
              "struct": {"COVER", "WALL", "TRIM", "BRIDGE", "PIER", "CLIFF", "CRADLE"}}
    # C-2N-B（設計役）: 外周から中心が見えるか = 闘技場の床 / 制圧の光（床の光の線 + 高い印）/ 床の光の線だけ / 高い印だけ
    if any(c in objs for c in ("ARENA", "ZONE", "MARK", "MARK2")):
        groups.update({"arena": {"ARENA"}, "zone": {"ZONE", "MARK", "MARK2"}, "zline": {"ZONE"}, "mark": {"MARK", "MARK2"},
                       "markA": {"MARK"}, "markB": {"MARK2"}})    # 争奪 = 区画の偶数（MARK）/ 奇数（MARK2）を別々に測る
    if vol is not None:
        for l in list(wn.links):
            if l.to_socket == wo.inputs["Volume"]:
                wn.links.remove(l)
    for ob in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        ob.hide_render = True
    sc.eevee.taa_render_samples = 1
    for c in [c for c in cams if c["kind"] == "drive" or c["name"] == "top"]:
        ob = make_cam(c)
        sc.camera = ob
        sc.render.resolution_x, sc.render.resolution_y = opt["mask_res"]
        for gname, gset in groups.items():
            for cls, lst in objs.items():
                for o in lst:
                    o.data.materials.clear()
                    o.data.materials.append(Wm if cls in gset else K)
            bg.inputs["Strength"].default_value = 1.0
            for l in list(wn.links):
                if l.to_socket == bg.inputs["Color"]:
                    wn.links.remove(l)
            bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0) if gname == "sky" else (0.0, 0.0, 0.0, 1.0)
            sc.render.filepath = os.path.join(out, "%s__%s.png" % (c["name"], gname))
            bpy.ops.render.render(write_still=True)
        log.append("[C2N-BL] 型抜き %s（%s）" % (c["name"], " / ".join(groups)))
print("\n".join(log))
json.dump({"log": log, "axis_ok": ok_axis}, open(os.path.join(out, "render_log.json"), "w", encoding="utf-8"), ensure_ascii=False)
