# -*- coding: utf-8 -*-
# J9（v01b・10 分以内）: v01 で漏れていた物を足す
#   ① 盤面の下の霧の層 3 枚（MISTSEA_0/1/2・札 CCK_LB_MIST）= glTF の層 L11_mist
#   ② 空の層の球 SKYLB（半径 30 km・札 CCK_LB_SKY）を入れて空の全周の画を撮り直す（v01 は空の球と雲の球だけ = SKYLB が抜けていた）
#   ③ 地平線の溶け方の全周の画（空 + 雲海 + 霧の層・盤面と遠景は入れない・目の高さ）
#   ④ 霧の層と SKYLB の材の作り（材の表へ足す）
import sys
sys.path.insert(0, "C:/xgear_tools/map3d/work")
import importlib
import os
import unreal
import m3d_lib as L
import m3d_jobs as J
importlib.reload(L)
importlib.reload(J)

OUT = J.OUTROOT + "/j9"
os.makedirs(OUT + "/graphs", exist_ok=True)
L.set_log(OUT + "/j9_log.txt")
L.log("J9 読み込み")
S = {}
TIMES = [(0, "t0000_morning"), (90, "t0090_day"), (180, "t0180_sunset"), (300, "t0300_night")]
SC = unreal.SceneCaptureSource
MEL = unreal.MaterialEditingLibrary
src = open("C:/xgear_tools/map3d/work/m3d_j3.py", encoding="utf-8").read()
src = src.split("def s_setup(world):")[0].split("MEL = unreal.MaterialEditingLibrary")[1]
exec("MEL = unreal.MaterialEditingLibrary\n" + src)        # PROPS・NODE_PROPS・node_info・walk・flat_summary（J3 と同じ）


def by_tag(world, tag):
    return [a for a in J.all_actors(world) if tag in J.tags_of(a) and not L.gp(a, "hidden", False)]


def sky_actors(world):
    sky, lb, cloud = [], [], []
    for a in J.all_actors(world):
        if a.get_class().get_name() != "StaticMeshActor" or L.gp(a, "hidden", False):
            continue
        c = a.static_mesh_component
        mp = L.path_of(L.gp(c, "static_mesh")) or ""
        mats = [L.path_of(m) or "" for m in c.get_materials()]
        if "SkySphere" in mp:
            sky.append(a)
        elif "CCK_LB_SKY" in J.tags_of(a):
            lb.append(a)
        elif any("M_CC_SkyCloud" in m for m in mats):
            cloud.append(a)
    return sky, lb, cloud


def s_setup(world):
    J.neutral(world)
    J.prep_visibility(world)
    J.summon_capture(world)
    mist = by_tag(world, "CCK_LB_MIST")
    S["mist"] = mist
    L.log("霧の層: %s" % [(a.get_name(), J.tags_of(a)) for a in mist])
    J.export_layer(world, OUT + "/L11_mist", "L11_mist", mist)


def s_graphs(world):
    sky, lb, cloud = sky_actors(world)
    mats = {}
    for a in S["mist"] + lb:
        for m in a.static_mesh_component.get_materials():
            mats[L.path_of(m)] = m
    rows = {}
    for p, m in mats.items():
        L.mat_info(m)
        base = m.get_base_material()
        graph = {}
        for mp in PROPS:   # noqa: F821
            try:
                e = MEL.get_material_property_input_node(base, getattr(unreal.MaterialProperty, mp))
            except Exception:  # noqa: BLE001
                e = None
            if e is not None:
                graph[mp] = walk(base, e, 0, set())   # noqa: F821
        acc = {}
        for tr in graph.values():
            flat_summary(tr, acc)    # noqa: F821
        for k in ("mpc", "textures", "depends"):
            if k in acc:
                acc[k] = sorted(acc[k])
        row = {"path": p, "name": m.get_name(), "info": L.MATS.get(p, {}), "summary": acc,
               "used_textures": [L.path_of(x) for x in MEL.get_used_textures(m)]}
        rows[p] = row
        L.write_json("%s/graphs/%s.json" % (OUT, m.get_name()), dict(row, graph=graph))
    L.write_json(OUT + "/materials_j9.json", {"materials": rows, "sky_actors": {"sky": [a.get_name() for a in sky], "skylb": [a.get_name() for a in lb],
                                                                                "cloud": [a.get_name() for a in cloud]},
                                              "skylb_xf": [L.xf(a.get_actor_transform()) for a in lb], "errors": L.ERRS[-30:]})
    L.log("材の作り: %d（霧の層と SKYLB）" % len(rows))


def cube(world, a, tdir, tag, hdr, show, flags=None, z=2000.0, pp=None):
    for nm, pitch, yaw in J.CUBE:
        ext = "exr" if hdr else "png"
        J.shoot(world, a, SC.SCS_SCENE_COLOR_HDR if hdr else SC.SCS_FINAL_COLOR_LDR, hdr, (1024, 1024), "%s/%s_%s.%s" % (tdir, tag, nm, ext),
                unreal.Rotator(pitch=pitch, yaw=yaw, roll=0.0), unreal.Vector(0, 0, z), show_only=show, flags=flags, pp=pp)


def mk_time(t, key):
    def f(world):
        L.console(world, "xgear.CCSkyT %d" % t)
    return f


def mk_shoot(t, key):
    def f(world):
        a = J.find_capture(world)
        tdir = OUT + "/" + key
        os.makedirs(tdir, exist_ok=True)
        sky, lb, cloud = sky_actors(world)
        cam = J.player_camera(world)
        pp = cam.post_process_settings if cam is not None else None
        clouds_on = bool(cloud) and bool(L.gp(cloud[0], "hidden", False) is False)
        cube(world, a, tdir, "sky_hdr", True, sky + lb + cloud)
        cube(world, a, tdir, "sky_look", False, sky + lb + cloud, pp=pp)
        cube(world, a, tdir, "sky_noclouds_hdr", True, sky + lb)
        if cloud:
            cube(world, a, tdir, "cloud_only_hdr", True, cloud, flags=[("Atmosphere", False), ("Fog", False), ("VolumetricFog", False)])
        cloudsea = [x for x in J.all_actors(world) if "CCK_CLS_CLOUD" in J.tags_of(x)]
        env = sky + lb + cloud + cloudsea + S["mist"]
        cube(world, a, tdir, "env_hdr", True, env, z=200.0)
        cube(world, a, tdir, "env_look", False, env, z=200.0, pp=pp)
        L.log("空 %s: 撮った（空の球 %d・SKYLB %d・雲の球 %d・雲海 %d・霧の層 %d）" % (key, len(sky), len(lb), len(cloud), len(cloudsea), len(S["mist"])))
    return f


steps = [(14.0, s_setup), (0.5, s_graphs)]
for t, key in TIMES:
    steps += [(0.5, mk_time(t, key)), (2.5, mk_shoot(t, key))]
steps += [(0.5, lambda w: None)]
st = L.Stepper(steps, hard_timeout=600)
st.start()
