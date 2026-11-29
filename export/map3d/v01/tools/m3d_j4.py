# -*- coding: utf-8 -*-
# J4（本番・10 分以内）: 空と光の 4 つ（朝 0・昼 90・夕焼け 180・夜 300 秒 = 8:00 の試合の秒・xgear.CCSkyT で固定）
#   全周の面 6 枚（空だけ: HDR = シーンの色 / 見え = ゲームの色の仕上げ込み）・雲なし・雲だけ（雲のある時刻）・値の表・空中の見本の画・夜の光の層
import sys
sys.path.insert(0, "C:/xgear_tools/map3d/work")
import importlib
import os
import unreal
import m3d_lib as L
import m3d_jobs as J
importlib.reload(L)
importlib.reload(J)

OUT = J.OUTROOT + "/j4"
os.makedirs(OUT, exist_ok=True)
L.set_log(OUT + "/j4_log.txt")
L.log("J4 読み込み")
S = {}
TIMES = [(0, "t0000_morning"), (90, "t0090_day"), (180, "t0180_sunset"), (300, "t0300_night")]
SC = unreal.SceneCaptureSource
CAP_Z = 2000.0      # 全周の中心 = コアの上 20 m


def find_sky(world):
    sky, cloud = [], []
    for a in J.all_actors(world):
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        c = a.static_mesh_component
        mp = L.path_of(L.gp(c, "static_mesh")) or ""
        mats = [L.path_of(m) or "" for m in c.get_materials()]
        if "SkySphere" in mp:
            sky.append(a)
        elif any("M_CC_SkyCloud" in m for m in mats):
            cloud.append(a)
    return sky, cloud


def comp_props(c, keys):
    return L.props(c, keys)


def look_values(world, key):
    d = {"sky_t_sec": key, "game_time": L.game_time(world), "mpc": J.mpc_values(world)}
    for a in J.all_actors(world):
        cn = a.get_class().get_name()
        if cn == "DirectionalLight":
            c = a.light_component
            r = a.get_actor_rotation()
            d["sun"] = {"ue_rot_pitch_yaw_roll": L.rot(r), "props": comp_props(c, L.LIGHT_KEYS + ("atmosphere_sun_disk_color_scale",)),
                        "board_elevation_deg": round(-r.pitch, 3), "board_azimuth_note": "UE のヨー → 盤面の向き = −ヨー（東 0・反時計回り）。光が来る向きは逆（向きの反対）"}
        elif cn == "SkyLight":
            d["sky_light"] = comp_props(a.light_component, L.LIGHT_KEYS)
        elif cn == "ExponentialHeightFog":
            d["fog"] = comp_props(a.component, L.FOG_KEYS)
        elif cn == "SkyAtmosphere":
            d["atmosphere"] = comp_props(a.get_component() if hasattr(a, "get_component") else a.root_component, L.ATMO_KEYS)
        elif cn == "PostProcessVolume":
            s = a.settings
            d["ppv"] = {k: L.to_jsonable(getattr(s, k)) for k in ("auto_exposure_method", "auto_exposure_bias", "auto_exposure_apply_physical_camera_exposure",
                                                                   "color_saturation", "color_contrast", "color_gain", "white_temp", "bloom_intensity") if hasattr(s, k)}
        elif cn == "PointLight":
            tags = J.tags_of(a)
            k = next((t for t in tags if t in ("CCK_LANTERN_LIGHT", "CCK_LB_ROOTLIGHT", "CCK_LB_CORELIGHT")), "other")
            c = a.light_component
            d.setdefault("point_lights", {}).setdefault(k, []).append({"name": a.get_name(), "loc_ue_cm": L.vec(a.get_actor_location()),
                                                                     "visible": bool(c.is_visible()), "props": comp_props(c, ("intensity", "light_color", "attenuation_radius", "intensity_units", "source_radius", "use_temperature", "temperature"))})
    cam = J.player_camera(world)
    if cam is not None:
        pp = cam.post_process_settings
        ov = {}
        for k in dir(pp):
            if k.startswith("override_") and getattr(pp, k) is True:
                name = k[len("override_"):]
                if hasattr(pp, name):
                    ov[name] = L.to_jsonable(getattr(pp, name))
        d["camera_post_process_overrides"] = ov
    return d


def capture_set(world, a, tdir, sky, cloud, pp, tag, flags=None, show=None):
    for nm, pitch, yaw in J.CUBE:
        J.shoot(world, a, SC.SCS_SCENE_COLOR_HDR, True, (1024, 1024), "%s/%s_%s.exr" % (tdir, tag, nm), unreal.Rotator(pitch=pitch, yaw=yaw, roll=0.0),
                unreal.Vector(0, 0, CAP_Z), show_only=show, flags=flags)


def mk_time(t, key):
    def f(world):
        L.console(world, "xgear.CCSkyT %d" % t)
        L.console(world, "xgear.CCSkyCloud 1")
    return f


def mk_shoot(t, key):
    def f(world):
        a = S["cap"]
        tdir = OUT + "/" + key
        os.makedirs(tdir, exist_ok=True)
        L.console(world, "xgear.CCLookDump m3d_%s" % key)
        sky, cloud = find_sky(world)
        S.setdefault("sky_actors", {})[key] = {"sky": [x.get_name() for x in sky], "cloud": [x.get_name() for x in cloud]}
        cam = J.player_camera(world)
        pp = cam.post_process_settings if cam is not None else None
        show = sky + cloud
        capture_set(world, a, tdir, sky, cloud, pp, "sky_hdr", show=show)
        for nm, pitch, yaw in J.CUBE:
            J.shoot(world, a, SC.SCS_FINAL_COLOR_LDR, False, (1024, 1024), "%s/sky_look_%s.png" % (tdir, nm), unreal.Rotator(pitch=pitch, yaw=yaw, roll=0.0),
                    unreal.Vector(0, 0, CAP_Z), show_only=show, pp=pp)
        if cloud:
            capture_set(world, a, tdir, sky, cloud, pp, "cloud_only_hdr", flags=[("Atmosphere", False), ("Fog", False), ("VolumetricFog", False)], show=cloud)
        # 空中の見本（框 v3 = 盤面 (-180,-390,150) m・向き 65.2°・俯角 15°・画角 75°）と、出撃点の高さから（框 d1 = 盤面 (0,-184)・向き 90°）
        J.shoot(world, a, SC.SCS_FINAL_COLOR_LDR, False, (1600, 900), "%s/ref_aerial_v3.png" % tdir, unreal.Rotator(pitch=-15.0, yaw=-65.2, roll=0.0),
                unreal.Vector(-18000, 39000, 15000), fov=75.0, pp=pp)
        J.shoot(world, a, SC.SCS_FINAL_COLOR_LDR, False, (1600, 900), "%s/ref_spawn_d1.png" % tdir, unreal.Rotator(pitch=-8.0, yaw=-90.0, roll=0.0),
                unreal.Vector(0, 18400, 450), fov=88.0, pp=pp)
        S.setdefault("look", {})[key] = look_values(world, t)
        L.write_json("%s/look_values.json" % tdir, S["look"][key])
        L.log("空 %s: 撮った・空の球 %d・雲の球 %d" % (key, len(sky), len(cloud)))
        if cloud:
            L.console(world, "xgear.CCSkyCloud 0")
    return f


def mk_noclouds(t, key):
    def f(world):
        sky, cloud = find_sky(world)
        if not S["sky_actors"][key]["cloud"]:
            return
        tdir = OUT + "/" + key
        capture_set(world, S["cap"], tdir, sky, cloud, None, "sky_noclouds_hdr", show=sky)
        L.console(world, "xgear.CCSkyCloud 1")
        L.log("空 %s: 雲なしを撮った（雲の球の見え %s）" % (key, [x.is_hidden_ed() if hasattr(x, "is_hidden_ed") else L.gp(x, "hidden") for x in cloud]))
    return f


def s_setup(world):
    r = unreal.Rotator(1.0, 2.0, 3.0)
    L.log("Rotator(1,2,3) を位置で渡すと: pitch %.1f・yaw %.1f・roll %.1f（UE の Python の並び = roll, pitch, yaw か）" % (r.pitch, r.yaw, r.roll))
    J.neutral(world)
    J.summon_capture(world)


def s_find(world):
    S["cap"] = J.find_capture(world)
    L.log("撮る部品: %s" % S["cap"])


def s_lights(world):
    lay, skipped = J.gather(world)
    J.export_layer(world, OUT + "/L10_lights", "L10_lights", lay.get("lights", []), lights=True)


steps = [(14.0, s_setup), (1.0, s_find)]
for t, key in TIMES:
    steps += [(0.5, mk_time(t, key)), (2.5, mk_shoot(t, key)), (2.0, mk_noclouds(t, key))]
steps += [(0.5, s_lights), (1.0, lambda w: L.write_json(OUT + "/sky_actors.json", S.get("sky_actors", {}))), (0.5, lambda w: None)]
st = L.Stepper(steps, hard_timeout=600)
st.start()
