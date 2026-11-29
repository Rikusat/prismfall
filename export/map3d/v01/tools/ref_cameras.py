# -*- coding: utf-8 -*-
"""ref_cameras.py — 見本の画のカメラ（v01b）。UE の中で読んだカメラの部品の世界の変換（J8）→ UE・盤面・glTF・Blender の数と、カメラだけの glTF。
UE のカメラ: 前 = +X・右 = +Y・上 = +Z（左手系）。16:9 の画では UE の FOV の値 = 水平の画角（J6 の画と撮る部品の画の縮尺の比べで測った = 1.0 で一致）。
glTF のカメラ: −Z を見る・+Y が上。Blender のカメラ: −Z を見る・+Y が上（取り込んだ後の世界 = 盤面の m）。"""
import json
import math
import os
import shutil

import numpy as np

W = "C:/xgear_tools/map3d"
EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
IMG_W, IMG_H = 1600, 900
cams = json.load(open(W + "/out/j8/cams_ue.json", encoding="utf-8"))
KEYS = ["t0000_morning", "t0090_day", "t0180_sunset", "t0300_night"]
NOTE_VIEW = {"aerial_v3": "v01 の見本（配置ファイルの框 v3 = 南西の空中から島を見る）",
             "core_low": "v01 の見本（南の道の上 12 m からコアと光の輪を見る）",
             "halo_road_lookup": "v01b: ハロー前の道の見上げ（南の道・ハローの輪から 20 m 外・目の高さ 1.8 m・15° 見上げる）",
             "island_aerial": "v01b: 島の上空（南の上空 170 m から島の全体を 30° 見下ろす）",
             "bridge_near": "v01b: 可動橋の近く（南東の外の輪の道から、立った SE の橋と塔を 27° 見上げる）"}


def q2m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def m2q(m):
    """回転の行列 → 四元数 (x, y, z, w)。"""
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        w, x, y, z = 0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        w, x, y, z = (m[2, 1] - m[1, 2]) / s, 0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        w, x, y, z = (m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        w, x, y, z = (m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s
    q = np.array([x, y, z, w])
    return q / np.linalg.norm(q)


def euler_xyz(m):
    """Blender の rotation_euler（'XYZ' = Rz·Ry·Rx）。"""
    sy = -m[2, 0]
    b = math.asin(max(-1.0, min(1.0, sy)))
    if abs(math.cos(b)) > 1e-6:
        a = math.atan2(m[2, 1], m[2, 2])
        g = math.atan2(m[1, 0], m[0, 0])
    else:
        a = math.atan2(-m[1, 2], m[1, 1])
        g = 0.0
    return a, b, g


def rx(a):
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def ry(a):
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def rz(a):
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


rows = {}
gl_nodes, gl_cams = [], []
for name, c in cams.items():
    xf = c["ue_component_world"]
    loc = np.array(xf["loc"])
    R = q2m(xf["quat_xyzw"])                  # 列 = UE の前・右・上
    F, Rt, U = R[:, 0], R[:, 1], R[:, 2]
    hfov = c["fov_read_back"]
    vfov = math.degrees(2 * math.atan(math.tan(math.radians(hfov) / 2) * IMG_H / IMG_W))
    M = np.diag([1.0, -1.0, 1.0])
    Fb, Rb, Ub = M @ F, M @ Rt, M @ U
    Cb = np.stack([Rb, Ub, -Fb], axis=1)      # Blender のカメラの行列（列 = カメラの X 右・Y 上・Z 後ろ）
    assert abs(np.linalg.det(Cb) - 1) < 1e-4
    a, b, g = euler_xyz(Cb)
    assert np.allclose(rz(g) @ ry(b) @ rx(a), Cb, atol=1e-5)
    qb = m2q(Cb)
    conv = lambda v: np.array([v[0], v[2], v[1]])   # UE の向き → glTF の向き
    Cg = np.stack([conv(Rt), conv(U), -conv(F)], axis=1)
    assert abs(np.linalg.det(Cg) - 1) < 1e-4
    qg = m2q(Cg)
    lens = 18.0 / math.tan(math.radians(hfov) / 2)
    tgt = loc + F * 10000.0
    rows[name] = {
        "note": NOTE_VIEW.get(name, ""),
        "images": {k: "sky/%s/ref_game_%s_%s.png" % (k, name, k) for k in KEYS},
        "image_px": [IMG_W, IMG_H], "aspect": round(IMG_W / IMG_H, 6),
        "hfov_deg": round(hfov, 4), "vfov_deg": round(vfov, 4),
        "ue": {"location_cm": [round(v, 3) for v in loc.tolist()], "rotation_pitch_yaw_roll_deg": xf["rot_pyr"], "quat_xyzw": xf["quat_xyzw"],
               "camera_fov_deg": hfov, "forward": [round(v, 6) for v in F.tolist()], "up": [round(v, 6) for v in U.tolist()],
               "note": "CameraActor の CameraComponent（縦横の比の固定 なし・画 1600×900・HUD なし・HighResShot）"},
        "board_m": {"location": [round(loc[0] / 100, 4), round(-loc[1] / 100, 4), round(loc[2] / 100, 4)], "yaw_deg": c["set"]["yaw_board_deg"], "pitch_deg": c["set"]["pitch_deg"]},
        "gltf": {"translation_m": [round(loc[0] / 100, 4), round(loc[2] / 100, 4), round(loc[1] / 100, 4)], "rotation_xyzw": [round(v, 7) for v in qg.tolist()],
                 "yfov_rad": round(math.radians(vfov), 7), "aspectRatio": round(IMG_W / IMG_H, 6)},
        "blender": {"location_m": [round(loc[0] / 100, 4), round(-loc[1] / 100, 4), round(loc[2] / 100, 4)],
                    "rotation_euler_xyz_deg": [round(math.degrees(v), 4) for v in (a, b, g)], "rotation_quaternion_wxyz": [round(v, 7) for v in (qb[3], qb[0], qb[1], qb[2])],
                    "sensor_fit": "HORIZONTAL", "sensor_width_mm": 36.0, "lens_mm": round(lens, 4), "angle_x_deg": round(hfov, 4),
                    "resolution": [IMG_W, IMG_H], "look_at_m": [round(tgt[0] / 100, 3), round(-tgt[1] / 100, 3), round(tgt[2] / 100, 3)]},
    }
    gl_cams.append({"type": "perspective", "name": name, "perspective": {"yfov": math.radians(vfov), "aspectRatio": IMG_W / IMG_H, "znear": 0.1, "zfar": 20000.0}})
    gl_nodes.append({"name": "REFCAM_" + name, "camera": len(gl_cams) - 1, "translation": rows[name]["gltf"]["translation_m"], "rotation": rows[name]["gltf"]["rotation_xyzw"]})
out = {"note": "見本の画（sky/<時刻>/ref_game_<名前>_<時刻>.png）を撮ったカメラ（v01b）。ゲームの本物の画（CameraActor + HighResShot・HUD なし・1600×900）。"
               "UE の数は UE の中で読んだカメラの部品の世界の変換。Blender の数 = 取り込んだ後の世界（盤面の m・x 東・y 北・z 上）で、カメラの sensor_fit = HORIZONTAL・sensor_width 36 mm・lens_mm を入れれば同じ画角。"
               "glTF = ref_cameras.gltf（カメラだけの glTF・Blender で取り込める）",
       "fov_rule": "画は 16:9。UE のカメラの FOV の値 = 水平の画角（測った: 同じ位置と向きの撮る部品の画〔水平 75°〕とゲームの画が縮尺 1.0 で重なる）。縦の画角 = 2·atan(tan(水平/2)·9/16)",
       "views": rows}
json.dump(out, open(EXP + "/sky/ref_cameras.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
g = {"asset": {"version": "2.0", "generator": "X-GEAR map3d ref_cameras.py（見本の画のカメラ・v01b）"}, "scene": 0,
     "scenes": [{"name": "ref_cameras", "nodes": list(range(len(gl_nodes)))}], "nodes": gl_nodes, "cameras": gl_cams}
json.dump(g, open(EXP + "/sky/ref_cameras.gltf", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k in KEYS:
    for name in rows:
        src = "%s/out/j8/ref_game_%s_%s.png" % (W, name, k)
        dst = "%s/sky/%s/ref_game_%s_%s.png" % (EXP, k, name, k)
        if name in ("aerial_v3", "core_low"):
            continue          # v01 の画のまま（J8 で撮り直した画は確かめ用）
        shutil.copy2(src, dst)
print(json.dumps({k: {"blender_loc": v["blender"]["location_m"], "euler": v["blender"]["rotation_euler_xyz_deg"], "lens": v["blender"]["lens_mm"], "hfov": v["hfov_deg"]} for k, v in rows.items()}, ensure_ascii=False, indent=0))
