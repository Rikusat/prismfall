# -*- coding: utf-8 -*-
# J5（本番・10 分以内）: 真上の床の色（base color・正射影）とゲームの色の画 + 4 つの時刻でゲームの本物の画（HighResShot・HUD なし）と撮る部品の画を同じカメラで並べる
import sys
sys.path.insert(0, "C:/xgear_tools/map3d/work")
import importlib
import os
import unreal
import m3d_lib as L
import m3d_jobs as J
importlib.reload(L)
importlib.reload(J)

OUT = J.OUTROOT + "/j5"
os.makedirs(OUT, exist_ok=True)
L.set_log(OUT + "/j5_log.txt")
L.log("J5 読み込み")
S = {"cams": {}}
SC = unreal.SceneCaptureSource
TOP_ROT = unreal.Rotator(pitch=-90.0, yaw=-90.0, roll=0.0)   # 真下を向き、画の上 = 北（UE の −Y）・右 = 東（UE の +X）
TOP_Z = 30000.0                                              # 300 m（立った橋の先 178 m より上）
NOFOG = [("Fog", False), ("VolumetricFog", False), ("Atmosphere", False)]
TIMES = [(0, "t0000_morning"), (90, "t0090_day"), (180, "t0180_sunset"), (300, "t0300_night")]


def sky_actors(world):
    out = []
    for a in J.all_actors(world):
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        c = a.static_mesh_component
        mp = L.path_of(L.gp(c, "static_mesh")) or ""
        mats = [L.path_of(m) or "" for m in c.get_materials()]
        if "SkySphere" in mp or any("M_CC_SkyCloud" in m for m in mats):
            out.append(a)
    return out


def s_setup(world):
    J.neutral(world)
    L.console(world, "xgear.CCHud 0")
    L.console(world, "xgear.CCSkyT 90")
    J.summon_capture(world)


def s_top(world):
    a = J.find_capture(world)
    S["cap"] = a
    cam = J.player_camera(world)
    pp = cam.post_process_settings if cam is not None else None
    hide = sky_actors(world)
    loc = unreal.Vector(0, 0, TOP_Z)
    J.shoot(world, a, SC.SCS_BASE_COLOR, False, (4096, 4096), OUT + "/top_basecolor_500m.png", TOP_ROT, loc, ortho_w=50000.0, hide=hide, flags=NOFOG)
    J.shoot(world, a, SC.SCS_FINAL_COLOR_LDR, False, (2048, 2048), OUT + "/top_game_500m.png", TOP_ROT, loc, ortho_w=50000.0, hide=hide, flags=NOFOG, pp=pp)
    J.shoot(world, a, SC.SCS_FINAL_COLOR_LDR, False, (2048, 2048), OUT + "/top_game_1800m.png", TOP_ROT, loc, ortho_w=180000.0, hide=hide, flags=NOFOG, pp=pp)
    L.write_json(OUT + "/top_frames.json", {"rotation_ue": {"pitch": -90.0, "yaw": -90.0, "roll": 0.0}, "image_up": "北（盤面 +y・UE −Y）", "image_right": "東（盤面 +x・UE +X）",
                                           "center_board_m": [0.0, 0.0], "camera_z_m": TOP_Z / 100.0, "flags_off": [k for k, v in NOFOG],
                                           "hidden": [x.get_name() for x in hide], "sky_t_sec": 90,
                                           "frames": {"top_basecolor_500m.png": {"px": 4096, "width_m": 500.0}, "top_game_500m.png": {"px": 2048, "width_m": 500.0},
                                                      "top_game_1800m.png": {"px": 2048, "width_m": 1800.0}}})
    L.log("真上を撮った（床の色 4096²・ゲームの色 2048² × 2）")


def mk_time(t, key):
    def f(world):
        L.console(world, "xgear.CCSkyT %d" % t)
    return f


def mk_pair(t, key):
    def f(world):
        cam = J.player_camera(world)
        if cam is None:
            L.log("🔴 機体のカメラが無い")
            return
        tf = cam.get_world_transform()
        fov = float(L.gp(cam, "field_of_view", 90.0))
        S["cams"][key] = {"xf": L.xf(tf), "fov_deg": fov}
        rot = tf.rotation.rotator()
        J.shoot(world, S["cap"], SC.SCS_FINAL_COLOR_LDR, False, (1600, 900), "%s/pair_capture_%s.png" % (OUT, key),
                unreal.Rotator(pitch=rot.pitch, yaw=rot.yaw, roll=rot.roll), tf.translation, fov=fov, pp=cam.post_process_settings)
        L.console(world, "HighResShot 1600x900 filename=%s/pair_game_%s.png" % (OUT, key))
        L.log("並べる画 %s: カメラ %s・画角 %.1f" % (key, L.vec(tf.translation), fov))
    return f


steps = [(14.0, s_setup), (3.0, s_top)]
for t, key in TIMES:
    steps += [(0.5, mk_time(t, key)), (3.0, mk_pair(t, key))]
steps += [(2.5, lambda w: L.write_json(OUT + "/pair_cams.json", S["cams"])), (0.5, lambda w: None)]
st = L.Stepper(steps, hard_timeout=600)
st.start()
