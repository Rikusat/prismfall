"""
PRISMFALL v1.1 — ゲーム画面 忠実再現シーン（Blender 内で実行 / Ric 指示 2026-08-14）

  uv run --no-project python tools/bmcp.py --timeout 480 tools/gameview_scene.py

🔴 **新規シーンをゼロから構築**（read_homefile で全消去 → 必要物のみ import）。
   含めるのは: STAGE_CRYSTAL_FACTORY / AI 版ロースター6体 / GM_SPINNER（ブレード3枚装着・hover 0.15）。
   tripo_node 残骸・Cube・旧プレビューは存在しない状態から始まる。
🔴 AI モデルの形状変更禁止（配置 = Transform のみ）。.blend は gitignore 済みの assets/preview/ へ。

カメラ = ゲーム画角: 機体後方 65° 見下ろし・プレイ距離（docs/00 §1 確定視点）。
対峙ショットは SPINNER を各個体の手前へ移動して撮る（Transform のみ）。
"""

import math
import os
import time

import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(REPO, "assets", "preview")
os.makedirs(OUT, exist_ok=True)
t0 = time.time()

# --- ゼロから --------------------------------------------------------------- #
bpy.ops.wm.read_homefile(use_empty=True)
scene = bpy.context.scene
coll = bpy.data.collections.new("PF_GAMEVIEW")
scene.collection.children.link(coll)


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, path))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for uc in o.users_collection:
            uc.objects.unlink(o)
        coll.objects.link(o)
    return new


def roots(objs):
    return [o for o in objs if o.parent not in objs]


timing = {}
t = time.time()
import_glb("assets/stages/STAGE_CRYSTAL_FACTORY.glb")
timing["stage_import_s"] = round(time.time() - t, 1)

# --- GM_SPINNER + ブレード3枚（L3/T2/F2・ソケット半径 0.38・120°等角） --------- #
t = time.time()
HOVER = 0.15
spinner_objs = import_glb("assets/machines/GM_SPINNER.glb")
SPINNER_POS = [0.0, -8.0, HOVER]
for o in roots(spinner_objs):
    o.location = tuple(SPINNER_POS)

blade_srcs = import_glb("assets/blades/BLADE_L3_T2_F2.glb")
# ブレードの長軸を実測して外向きに置く（形状は変更しない。向き・位置のみ）
bo = [o for o in blade_srcs if o.type == "MESH"][0]
dims = list(bo.dimensions)
long_axis = dims.index(max(dims))
blade_z = 0.175                       # ハブ中段（機体高 0.35 の半分）
SOCKET_R = 0.38
blades = [bo]
for i in range(2):
    cp = bo.copy()                    # オブジェクト複製（メッシュは共有 = 形状不変）
    coll.objects.link(cp)
    blades.append(cp)
for i, b in enumerate(blades):
    a = 2.0 * math.pi * i / 3.0 + math.pi / 2.0      # 1枚目を +Y（後方）へ
    # 長軸→放射方向に向ける回転（長軸が X なら a、Y なら a-90°）
    rz = a if long_axis == 0 else a - math.pi / 2.0 if long_axis == 1 else a
    b.rotation_euler = (0.0, 0.0, rz)
    b.location = (SPINNER_POS[0] + SOCKET_R * math.cos(a),
                  SPINNER_POS[1] + SOCKET_R * math.sin(a), SPINNER_POS[2] + blade_z)

def move_spinner(x, y, z, face_deg):
    for o in roots(spinner_objs):
        o.location = (x, y, z)
        o.rotation_euler = (0.0, 0.0, math.radians(face_deg))
    for i, b in enumerate(blades):
        a = 2.0 * math.pi * i / 3.0 + math.pi / 2.0 + math.radians(face_deg)
        rz = a if long_axis == 0 else a - math.pi / 2.0
        b.rotation_euler = (0.0, 0.0, rz)
        b.location = (x + SOCKET_R * math.cos(a), y + SOCKET_R * math.sin(a), z + blade_z)
    bpy.context.view_layer.update()


# --- 機体進化ライン TIER1〜3（v1.2 / 中核北側に横並び・hover 0.15） ----------- #
for i, key in enumerate(("GM_EVO_01", "GM_EVO_02", "GM_EVO_03")):
    objs = import_glb("assets/ai_processed/" + key + "_ai.glb")
    for o in roots(objs):
        o.location = (-5.8 + 2.2 * (i + 1), -3.0, HOVER)   # 主線（青）の列・中核西側
# 派生線（赤系統・v1.3）: 主線の手前にもう1列（系統比較用）
for i, key in enumerate(("GM_EVO_R01", "GM_EVO_R02", "GM_EVO_R03")):
    objs = import_glb("assets/ai_processed/" + key + "_ai.glb")
    for o in roots(objs):
        o.location = (-5.8 + 2.2 * (i + 1), -5.4, HOVER)

# --- AI ロースター6体（docs/09: 小型=外周 / 中型=中間 / ボス=中核） ------------ #
SENTRY_FLOAT = 0.35                   # 🔴 提案値: 浮遊体の設置高（機体 hover 0.15 の体格比スケール）
PLACE = {
    "MON_CRUSHER_TITAN": (1.5, 1.5, 0.0),          # 500P → 中核（z=0）
    "MON_CRYSTAL_BEHEMOTH": (18.0, 22.0, 0.7),     # 100P → 中間（z=0.7）
    "MON_PRISM_SENTRY": (-24.0, 14.0, 0.7 + SENTRY_FLOAT),   # 35P 浮遊体 → 中間
    "MON_SHIELD_CRAB": (-20.0, 10.0, 0.7),         # 35P → 中間（SENTRY の隣）
    "MON_SHARD_GOLEM": (-18.0, -16.0, 0.7),        # 30P → 中間
    "MON_CRYSTAL_SPIDER": (30.0, -30.0, 1.26),     # 10P → 外周（z=1.26）
}
for key, loc in PLACE.items():
    objs = import_glb("assets/ai_processed/" + key + "_ai.glb")
    for o in roots(objs):
        o.location = loc
timing["models_ready_s"] = round(time.time() - t, 1)

# --- レンダ設定 -------------------------------------------------------------- #
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "TEXTURE"
scene.render.image_settings.file_format = "PNG"
cam_data = bpy.data.cameras.new("PF_GAME_CAM")
cam = bpy.data.objects.new("PF_GAME_CAM", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.type = "PERSP"
renders = []


def shoot(name, loc, target, lens=38.0, res=(1600, 900)):
    cam_data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = res
    p = os.path.join(OUT, "gameview_" + name + ".png")
    scene.render.filepath = p
    t = time.time()
    bpy.ops.render.render(write_still=True)
    renders.append({"file": os.path.basename(p), "sec": round(time.time() - t, 1)})


def game_cam(spinner_xyz, look_ahead=3.2, cam_dist=5.5, face_deg=0.0):
    """機体後方 65° 見下ろし・プレイ距離（機体が画面下段中央・前方の敵が上段に入る MOBA 構図）。"""
    a = math.radians(face_deg)
    fx, fy = -math.sin(a), -math.cos(a)          # 前方ベクトル（-Y 基準を Z 回転）
    z = cam_dist * math.tan(math.radians(65.0))
    loc = (spinner_xyz[0] - fx * cam_dist, spinner_xyz[1] - fy * cam_dist, spinner_xyz[2] + z)
    tgt = (spinner_xyz[0] + fx * look_ahead, spinner_xyz[1] + fy * look_ahead, spinner_xyz[2])
    return loc, tgt


# 1) メイン: 中核広場・前方 6m に TITAN（プレイヤーが実際に見る画）
move_spinner(1.5, -4.5, HOVER, 180.0)            # TITAN へ向く（前方 = +Y）
loc, tgt = game_cam((1.5, -4.5, HOVER), face_deg=180.0)
shoot("main_vs_titan", loc, tgt)
# 2) 対峙: BEHEMOTH（中間・エリート・前方 5m）
move_spinner(18.0, 17.0, 0.7 + HOVER, 180.0)
loc, tgt = game_cam((18.0, 17.0, 0.7 + HOVER), face_deg=180.0)
shoot("vs_behemoth", loc, tgt)
# 3) 対峙: 35P ペア（SENTRY 浮遊 + CRAB 接地を同一フレームに）
move_spinner(-22.0, 6.5, 0.7 + HOVER, 180.0)
loc, tgt = game_cam((-22.0, 6.5, 0.7 + HOVER), look_ahead=4.5, cam_dist=6.0, face_deg=180.0)
shoot("vs_35P_pair", loc, tgt)
# 4) 対峙: GOLEM（30P・前方 4.5m。GOLEM は機体の -Y 側なので前方 = 既定の -Y = face 0°）
move_spinner(-18.0, -11.5, 0.7 + HOVER, 0.0)
loc, tgt = game_cam((-18.0, -11.5, 0.7 + HOVER), face_deg=0.0)
shoot("vs_golem", loc, tgt)
# 5) 対峙: SPIDER（10P 雑魚・外周・前方 3.5m・face 0°）
move_spinner(30.0, -26.5, 1.26 + HOVER, 0.0)
loc, tgt = game_cam((30.0, -26.5, 1.26 + HOVER), look_ahead=2.5, cam_dist=5.0, face_deg=0.0)
shoot("vs_spider", loc, tgt)

# 6) 🔴 機体進化ライン（EVO_00=SPINNER と EVO_01〜03 を同一フレームに / R-3「見た目の進化=強さ」検証）
move_spinner(-5.8, -3.0, HOVER, 0.0)             # 列の左端 = EVO_00
loc, tgt = game_cam((-2.5, -3.0, HOVER), look_ahead=0.0, cam_dist=5.0, face_deg=180.0)
shoot("evolution_line", loc, tgt, lens=40)
# 7) 🔴 系統比較（v1.3）: 主線（青・奥列）と派生線（赤・手前列）を同一フレームに —
#    「色の分岐が画面で読めるか」の検証（R-3 新視覚文法: 色 = 方向性）
loc, tgt = game_cam((-2.5, -4.2, HOVER), look_ahead=0.0, cam_dist=6.5, face_deg=180.0)
shoot("branch_comparison", loc, tgt, lens=38)

timing["total_s"] = round(time.time() - t0, 1)
blend = os.path.join(OUT, "GAMEVIEW.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)

result = {"renders": renders, "timing": timing,
          "objects_in_scene": len(bpy.data.objects),
          "blend": "assets/preview/GAMEVIEW.blend（gitignore 対象）",
          "blend_mb": round(os.path.getsize(blend) / 1048576, 1)}
