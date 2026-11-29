# -*- coding: utf-8 -*-
# J6（本番・短い）: 時刻ごとの見本の画 = ゲームの本物の画（カメラを置いて HighResShot・HUD なし）。空中 v3 と、コアを見る低い画
import sys
sys.path.insert(0, "C:/xgear_tools/map3d/work")
import importlib
import os
import unreal
import m3d_lib as L
import m3d_jobs as J
importlib.reload(L)
importlib.reload(J)

OUT = J.OUTROOT + "/j6"
os.makedirs(OUT, exist_ok=True)
L.set_log(OUT + "/j6_log.txt")
L.log("J6 読み込み")
S = {}
TIMES = [(0, "t0000_morning"), (90, "t0090_day"), (180, "t0180_sunset"), (300, "t0300_night")]
# 盤面の m（x 東・y 北・z 上）・向き °（東 0・反時計回り）・俯角 °・水平の画角 °
VIEWS = [("aerial_v3", (-180.0, -390.0, 150.0), 65.2, -15.0, 75.0),     # 配置ファイルの框 v3
         ("core_low", (0.0, -120.0, 12.0), 90.0, -3.0, 70.0)]             # 南の道の上 12 m からコアを見る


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
    L.log("カメラ: %s" % S["cam"].get_name())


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
        L.console(world, "HighResShot 1600x900 filename=%s/ref_%s_%s.png" % (OUT, v[0], key))
    return f


steps = [(14.0, s_setup), (1.0, s_cam)]
for t, key in TIMES:
    for v in VIEWS:
        steps += [(0.5, mk_view(t, key, v)), (2.5 if v[0] == VIEWS[0][0] else 1.0, mk_shot(t, key, v))]
steps += [(2.5, lambda w: L.write_json(OUT + "/views.json", {"views": [{"name": n, "board_m": p, "yaw_board_deg": y, "pitch_deg": pi, "hfov_deg": f} for n, p, y, pi, f in VIEWS],
                                                                  "note": "ゲームの本物の画（xgear.CCHud 0・DisableAllScreenMessages・1600×900）"})), (0.5, lambda w: None)]
st = L.Stepper(steps, hard_timeout=600)
st.start()
