"""
PRISMFALL v1.1 — AI版5体 + GM_SPINNER のステージ配置プレビュー（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/preview_stage_ai.py

🔴 一時シーン（出荷物ではない）: ステージ・既存アセットは変更しない。配置のみ。
   AI モデルの形状変更禁止（配置 = location のみ）。
出力: assets/preview/STAGE_AI_PREVIEW_*.png（65°見下ろし・水平 ほか）
      assets/preview/STAGE_AI_PREVIEW.blend（copy 保存）

配置（docs/09 の層原則）: ボスは中核 / エリート・中型は中間 / 小型は外周。
比較用に GM_SPINNER（全幅1.35m・hover 0.15）を中核の TITAN 脇に置く（R-3 検証）。
"""

import os
import time

import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(REPO, "assets", "preview")
os.makedirs(OUT, exist_ok=True)
t0 = time.time()

PREV = "PF_PREVIEW"
prev = bpy.data.collections.get(PREV)
if prev:
    for o in list(prev.objects):
        bpy.data.objects.remove(o, do_unlink=True)
else:
    prev = bpy.data.collections.new(PREV)
    bpy.context.scene.collection.children.link(prev)


def import_into(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, path))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for uc in o.users_collection:
            uc.objects.unlink(o)
        prev.objects.link(o)
    return new


timing = {}
t = time.time()
import_into("assets/stages/STAGE_SHATTERED_PLAINS.glb")
timing["stage_import_s"] = round(time.time() - t, 1)

# GM_SPINNER（機体 1.35m。ホバー高 0.15 を z に足す = ゲーム内の浮遊状態）
t = time.time()
spinner = import_into("assets/machines/GM_SPINNER.glb")
for o in spinner:
    if o.parent not in spinner:
        o.location = (-2.4, 1.8, 0.15)

# AI 5体（対応表最終確定 2026-08-14）: PF_AI_* コレクションから移す（無ければ ai_processed から読む）
# 🔴 35P の SENTRY と CRAB は**隣接配置**（検証⑤: SENTRY が 35P に見えるか、同点の CRAB と直接比較）
PLACE = {
    "MON_CRUSHER_TITAN": (2.0, -2.0, 0.0),        # 500P ボス → 中核（z=0）
    "MON_CRYSTAL_BEHEMOTH": (20.0, 20.0, 0.7),    # 100P エリート → 中間（z=0.7）
    "MON_PRISM_SENTRY": (-26.0, 12.0, 0.7),       # 35P → 中間
    "MON_SHIELD_CRAB": (-21.5, 9.0, 0.7),         # 35P → 中間（SENTRY の隣・同点比較）
    "MON_SHARD_GOLEM": (-24.0, -18.0, 0.7),       # 30P → 中間
}
for key, loc in PLACE.items():
    keep = bpy.data.collections.get("PF_AI_" + key)
    objs = [o for o in keep.objects] if keep else None
    if not objs:
        objs = import_into("assets/ai_processed/" + key + "_ai.glb")
    for o in objs:
        if o.parent not in objs:
            o.location = loc
        if o.name not in [x.name for x in prev.objects]:
            for uc in o.users_collection:
                uc.objects.unlink(o)
            prev.objects.link(o)
timing["models_ready_s"] = round(time.time() - t, 1)

# プレビュー対象以外は全て非表示（PF_MONSTER/HAZARD 等のプレビュー残骸を写さない）
keep_names = {o.name for o in prev.objects}
for o in bpy.data.objects:
    if o.type == "MESH":
        o.hide_render = o.name not in keep_names

# --- レンダ ------------------------------------------------------------------ #
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "TEXTURE"     # AI 版はテクスチャ / ステージは灰色のまま = 比較目的
scene.render.image_settings.file_format = "PNG"
cam_data = bpy.data.cameras.get("PF_REVIEW_CAM") or bpy.data.cameras.new("PF_REVIEW_CAM")
cam = bpy.data.objects.get("PF_REVIEW_CAM")
if cam is None:
    cam = bpy.data.objects.new("PF_REVIEW_CAM", cam_data)
    scene.collection.objects.link(cam)
scene.camera = cam
cam_data.type = "PERSP"

renders = []


def shoot(name, loc, target, lens=42.0, res=(1600, 1000)):
    cam_data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = res
    p = os.path.join(OUT, "STAGE_AI_PREVIEW_" + name + ".png")
    scene.render.filepath = p
    t = time.time()
    bpy.ops.render.render(write_still=True)
    renders.append({"file": os.path.basename(p), "sec": round(time.time() - t, 1)})


import math
def cam65(target, hdist, azim_deg):
    a = math.radians(azim_deg)
    z = hdist * math.tan(math.radians(65.0))       # 🔴 docs 確定の約65°見下ろし
    return (target[0] + hdist * math.sin(a), target[1] - hdist * math.cos(a), target[2] + z)

# 1) 65° 見下ろし・中核クローズ（TITAN vs GM_SPINNER = R-3 の格の検証）
shoot("65deg_core", cam65((0.0, -0.2, 0.0), 11.5, 12), (0.0, -0.2, 1.4), lens=38)
# 2) 65° 見下ろし・広域（中核〜中間。5体すべてが入る）
shoot("65deg_wide", cam65((0.0, 2.0, 0.4), 30.0, 0), (0.0, 2.0, 0.8), lens=35)
# 3) 水平アングル（中核を横から。序列のシルエット比較）
shoot("horizontal_core", (9.0, -9.5, 1.3), (-1.5, 1.0, 1.5), lens=45)
# 4) 🔴 65° 見下ろし・35P ペア（SENTRY vs CRAB 同点比較 = 検証③⑤）
shoot("65deg_35P_pair", cam65((-23.7, 10.5, 0.7), 6.5, 35), (-23.7, 10.5, 1.7), lens=42)
# 5) 水平・35P ペア（造形密度の格の読み比べ）
shoot("horizontal_35P_pair", (-23.0, 3.0, 1.9), (-23.8, 11.0, 1.9), lens=45)

timing["total_s"] = round(time.time() - t0, 1)

# 一時シーンの分離保存（現ファイルはそのまま / copy=True）
blend = os.path.join(OUT, "STAGE_AI_PREVIEW.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)

result = {"renders": renders, "timing": timing,
          "blend": "assets/preview/STAGE_AI_PREVIEW.blend",
          "blend_mb": round(os.path.getsize(blend) / 1048576, 1)}
