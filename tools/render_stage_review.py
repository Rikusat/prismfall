"""
PRISMFALL A-7 — ステージ共通モジュールのレビュー画像を描く（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/render_stage_review.py

前提: tools/stage_kit.py を先に実行して PF_STAGE_PREVIEW に MOD_* がある状態。
出力: assets/stages/MOD_review.png

■ なぜスクリプトにするか
  他アセットの *_review.png はその場限りの手順で作られていて再現手順が残っていない
  （Fable3「ビルド手順が記憶にしか存在しない」はアンチパターン）。A-7 からは残す。

■ マテリアルを触らない
  マスターマテリアルは中身が空のスロット名だけで、他アセットと**共有**している。
  ここで diffuse_color 等を設定すると他アセットの見え方まで変わるので、
  **Workbench + studio ライティング + cavity** で形だけを読ませる（データを一切変更しない）。

■ 実スケール比較
  GM_SPINNER.glb（全幅 1.35 m・唯一の実測確定機体）を並べて置く。
  モジュールの大きさは「機体と比べてどうか」でしか判断できないため。
"""

import os

import bpy

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(REPO, "assets", "stages", "MOD_review.png")
MACHINE_GLB = os.path.join(REPO, "assets", "machines", "GM_SPINNER.glb")
COLLECTION = "PF_STAGE_PREVIEW"
REF_NAME = "REF_GM_SPINNER_scale"
KEYS = ["MOD_floor_tile", "MOD_pillar", "MOD_pipe", "MOD_rubble", "MOD_cover_block"]

missing = [k for k in KEYS if bpy.data.objects.get(k) is None]
if missing:
    result = {"error": "modules not built; run tools/stage_kit.py first", "missing": missing}
else:
    coll = bpy.data.collections.get(COLLECTION)

    # --- 実スケール参照 ------------------------------------------------------
    # ⚠ GM_SPINNER.glb は**ブレード非装着のハブ単体（差し渡し 0.73 m）**。
    #   全幅 1.35 m / スイープ円 1.5588 m は**ブレードを付けた状態**の値なので、
    #   ハブだけ置いても通路幅の根拠は読めない。
    #   そこで「床タイル1枚 + スイープ円 1.5588 + 機体」を組んで関係を見せる。
    REF_X = -3.6
    SWEEP_D = 1.5588              # GM_SPINNER スイープ円 直径（docs/05 A-5.1）
    for n in (REF_NAME, "REF_tile", "REF_sweep_circle"):
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    # 参照用の床タイル（MOD_floor_tile の複製 = 同じ形であることが保証される）
    src = bpy.data.objects["MOD_floor_tile"]
    ref_tile = src.copy()
    ref_tile.data = src.data          # メッシュは共有（複製しない）
    ref_tile.name = "REF_tile"
    ref_tile.location = (REF_X, 0.0, 0.0)
    coll.objects.link(ref_tile)

    # スイープ円（当たり判定で通れる幅）を床面に薄く敷く
    circ_mesh = bpy.data.meshes.new("REF_sweep_circle")
    bm_c = __import__("bmesh").new()
    __import__("bmesh").ops.create_cone(
        bm_c, cap_ends=True, cap_tris=False, segments=48,
        radius1=SWEEP_D * 0.5, radius2=SWEEP_D * 0.5, depth=0.012,
        matrix=__import__("mathutils").Matrix.Translation((0, 0, 0)))
    bm_c.to_mesh(circ_mesh)
    bm_c.free()
    ref_circ = bpy.data.objects.new("REF_sweep_circle", circ_mesh)
    ref_circ.location = (REF_X, 0.0, 0.012)
    coll.objects.link(ref_circ)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=MACHINE_GLB)
    imported = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    ref = None
    for i, o in enumerate(imported):
        if i == 0:
            o.name = REF_NAME
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
            # 機体の底面をスイープ円のすぐ上に載せる
            zmin = min((o.matrix_world @ __import__("mathutils").Vector(c)).z for c in o.bound_box)
            o.location = (REF_X, 0.0, 0.03 - zmin)
            ref = o
        else:
            bpy.data.objects.remove(o, do_unlink=True)

    targets = [bpy.data.objects[k] for k in KEYS] + [ref_tile, ref_circ]
    if ref:
        targets.append(ref)

    # --- カメラ: 向きを先に固定し、**射影して実測**してから合わせる ----------
    # 前提から導いた値を前提で検算しない（docs/05 §7）。ここでは
    # 「bbox 8隅をカメラ空間へ射影した実測」だけでセンタリングとスケールを決める。
    from mathutils import Euler, Vector

    RX, RZ = 1.1345, 0.3316          # 65° 見下ろし / 19° 振り（docs/00 の視点に寄せる）
    rot = Euler((RX, 0.0, RZ), "XYZ")
    R = rot.to_matrix()
    fwd = R @ Vector((0.0, 0.0, -1.0))     # カメラの視線方向
    right = R @ Vector((1.0, 0.0, 0.0))
    up = R @ Vector((0.0, 1.0, 0.0))

    corners = []
    for o in targets:
        for c in o.bound_box:
            corners.append(o.matrix_world @ Vector(c))
    center = sum(corners, Vector((0, 0, 0))) / len(corners)

    us = [(p - center).dot(right) for p in corners]
    vs = [(p - center).dot(up) for p in corners]
    ds = [(p - center).dot(fwd) for p in corners]
    # 射影後の中心ズレを打ち消す（これをやらないと端が見切れる）
    center = center + right * ((min(us) + max(us)) * 0.5) + up * ((min(vs) + max(vs)) * 0.5)

    res_x, res_y = 1800, 900
    need_u = (max(us) - min(us)) * 1.06
    need_v = (max(vs) - min(vs)) * 1.06
    # ORTHO の ortho_scale は**長辺**に対応する
    ortho = max(need_u, need_v * res_x / res_y)

    cam_data = bpy.data.cameras.get("PF_REVIEW_CAM") or bpy.data.cameras.new("PF_REVIEW_CAM")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho
    cam_data.clip_start = 0.1
    cam_data.clip_end = max(400.0, (max(ds) - min(ds)) * 4 + 200.0)
    cam = bpy.data.objects.get("PF_REVIEW_CAM")
    if cam is None:
        cam = bpy.data.objects.new("PF_REVIEW_CAM", cam_data)
        bpy.context.scene.collection.objects.link(cam)
    cam.data = cam_data
    cam.rotation_euler = rot
    cam.location = center - fwd * (abs(min(ds)) + 100.0)
    bpy.context.scene.camera = cam

    # --- Workbench で形だけ読ませる（マテリアルを一切触らない） --------------
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "SINGLE"
    shading.single_color = (0.62, 0.62, 0.66)
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.show_object_outline = True
    scene.display.render_aa = "8"
    scene.render.film_transparent = False
    scene.world = scene.world or bpy.data.worlds.new("PF_REVIEW_WORLD")
    scene.world.color = (0.045, 0.035, 0.070)   # 紫寄りの暗い背景（docs/00 §11）

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = OUT

    # レビュー対象だけを写す
    hidden = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o not in targets and not o.hide_render:
            o.hide_render = True
            hidden.append(o.name)

    bpy.ops.render.render(write_still=True)

    for n in hidden:
        bpy.data.objects[n].hide_render = False

    result = {
        "wrote": OUT,
        "exists": os.path.exists(OUT),
        "bytes": os.path.getsize(OUT) if os.path.exists(OUT) else 0,
        "framed": [o.name for o in targets],
        "hidden_count": len(hidden),
        "ortho_scale": round(cam_data.ortho_scale, 3),
    }
