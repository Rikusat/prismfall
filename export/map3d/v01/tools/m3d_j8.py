# -*- coding: utf-8 -*-
# J8（v01b・短い）: 見本の画のカメラ 5 か所 × 4 つの時刻 = ゲームの本物の画（CameraActor + HighResShot・HUD なし・1600×900）+ カメラの実際の変換を UE の中から読んで記録
import sys
sys.path.insert(0, "C:/xgear_tools/map3d/work")
import importlib
import os
import unreal
import m3d_lib as L
import m3d_jobs as J
importlib.reload(L)
importlib.reload(J)

OUT = J.OUTROOT + "/j8"
os.makedirs(OUT, exist_ok=True)
L.set_log(OUT + "/j8_log.txt")
L.log("J8 読み込み")
S = {"cams": {}}
TIMES = [(0, "t0000_morning"), (90, "t0090_day"), (180, "t0180_sunset"), (300, "t0300_night")]
# 盤面の m（x 東・y 北・z 上）・向き °（東 0・反時計回り）・俯角 °（+ = 見上げ）・水平の画角 °（16:9 の画では UE の FOV = 水平の画角 = J6 と撮る部品の縮尺の比べで測った）
VIEWS = [("aerial_v3", (-180.0, -390.0, 150.0), 65.2, -15.0, 75.0),       # v01 = 配置ファイルの框 v3
         ("core_low", (0.0, -120.0, 12.0), 90.0, -3.0, 70.0),               # v01 = 南の道の上 12 m からコアを見る
         ("halo_road_lookup", (0.0, -98.0, 1.8), 90.0, 15.0, 75.0),         # v01b = ハロー前の道の見上げ（南の道・輪から 20 m 外・目の高さ）
         ("island_aerial", (0.0, -260.0, 170.0), 90.0, -30.0, 75.0),        # v01b = 島の上空（南の上空から島の全体）
         ("bridge_near", (118.0, -160.0, 3.0), 49.5, 27.0, 75.0)]           # v01b = 可動橋の近く（南東の外の輪の道から SE の橋を見上げる）


def to_ue(p):
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)


def s_setup(world):
    J.neutral(world)
    L.console(world, "xgear.CCHud 0")
    L.console(world, "EnableCheats")
    L.console(world, "summon CameraActor")


def s_cam(world):
    cams = list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.CameraActor))
    S["cam"] = cams[0]
    cc = S["cam"].camera_component
    cc.set_editor_property("constrain_aspect_ratio", False)
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    pc.set_view_target_with_blend(S["cam"], 0.0)
    L.log("カメラ: %s・縦横の比の固定 %s・縦横の比 %s・画角の軸の上書き %s" % (S["cam"].get_name(), L.gp(cc, "constrain_aspect_ratio"), L.gp(cc, "aspect_ratio"),
                                                       L.gp(cc, "override_aspect_ratio_axis_constraint")))


def mk_view(t, key, v):
    name, p, yaw, pitch, fov = v

    def f(world):
        if name == VIEWS[0][0]:
            L.console(world, "xgear.CCSkyT %d" % t)
        c = S["cam"]
        c.set_actor_location(to_ue(p), False, False)
        c.set_actor_rotation(unreal.Rotator(pitch=pitch, yaw=-yaw, roll=0.0), False)
        c.camera_component.set_editor_property("field_of_view", fov)
    return f


def mk_shot(t, key, v):
    def f(world):
        c = S["cam"]
        cc = c.camera_component
        tf = cc.get_world_transform()
        S["cams"].setdefault(v[0], {"set": {"board_m": v[1], "yaw_board_deg": v[2], "pitch_deg": v[3], "hfov_deg": v[4]}})
        S["cams"][v[0]]["ue_component_world"] = L.xf(tf)
        S["cams"][v[0]]["ue_actor_world"] = L.xf(c.get_actor_transform())
        S["cams"][v[0]]["fov_read_back"] = float(L.gp(cc, "field_of_view"))
        L.console(world, "HighResShot 1600x900 filename=%s/ref_game_%s_%s.png" % (OUT, v[0], key))
    return f


steps = [(14.0, s_setup), (1.0, s_cam)]
for t, key in TIMES:
    for v in VIEWS:
        steps += [(0.5, mk_view(t, key, v)), (2.5 if v[0] == VIEWS[0][0] else 1.2, mk_shot(t, key, v))]
steps += [(2.5, lambda w: L.write_json(OUT + "/cams_ue.json", S["cams"])), (0.5, lambda w: None)]
st = L.Stepper(steps, hard_timeout=600)
st.start()
