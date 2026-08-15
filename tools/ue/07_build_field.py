"""
07_build_field.py — F-1 ソロフィールド XGear_F1 の構築（docs/16 / UE エディタで実行・冪等）

🔴 前提: cpp_src **v6.1 以降** ビルド済み / 02 で SEN_CORE_KEEPER・SEN_VOID_LANCER インポート済み /
       tools/f1_slots.py 実行済み（data/f1_slot_manifest.json）/ STAGE_F1_TERRAIN.glb あり。

やること: ①地形インポート ②ゾーン色相マテリアル（琥珀金/シアン/マゼンタ/紫） ③スロットプロキシ
  （manifest 駆動・タグ = slot_id） ④境界マーカー ⑤Guardian 3体（管轄 CFG） ⑥ポイントエネミー
  （価値勾配・破壊可能） ⑦クリスタル ⑧不可視壁/PlayerStart/GameMode → カウント検証 → 保存。
接地は高さ関数の決定論ミラー（tools/f1_terrain.py と同式）— トレース API 不使用 = 実行時リスクなし。

v2（v7.0 / docs/19）: ⑥ の PE を XGearMob（FSM AI）でスポーン（cpp v7.0 必須）。
  配置帯を巣中心 20〜50m に濃縮（docs/16 価値勾配 + v7 Task D）。
  ハブ→ゾーン A の初回体験導線（SPIDER 3 + クリスタル 4 のパンくず）を追加。
  MON_SHARD_HOUND は再 conform 裁定待ちのため配置しない（裁定後にここへ pack 配置を足す）。
"""

import json
import math
import os
import traceback

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
LEVEL = "/Game/XGear/Maps/XGear_F1"
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
F1_DIR = "/Game/XGear/F1"
MAT_DIR = "/Game/XGear/Materials"
AI_ROOT = "/Game/XGear/AI"
GM_CLASS = "/Script/XGear5.XGearF1GameMode"
WARDEN_CLASS = "/Script/XGear5.XGearWarden"
SHOWCASE_CLASS = "/Script/XGear5.XGearShowcaseActor"
MOB_CLASS = "/Script/XGear5.XGearMob"          # v2: PE は FSM AI（docs/19）
PICKUP_CLASS = "/Script/XGear5.XGearPickup"
M2CM = 100.0

# ---- CFG（XGearTuning.h F1 節 / tools/f1_terrain.py / docs/16 と同値を保つ） -------
FIELD_M = 420.0
WALL_H_M = 20.0
JR_RADIUS = 70.0
JR_CENTER_DIST = 120.0
JR = [("A", 90.0, "SEN_CRUSHER_WARDEN"), ("B", 210.0, "SEN_CORE_KEEPER"), ("C", 330.0, "SEN_VOID_LANCER")]
# 不具合14: 空・光の第3周 = UE 実光学で再設計（docs/16 §2b v3）。
# 旧 v2（sun 0.6 lux + 手動露出 EV 0.4）は物理カメラ既定（≈EV10 = 昼光の測光）と組み合わさり
# 約9段アンダー → 画面全体がほぼ黒（Ric 実走 2026-08-16 =「暗すぎて遊べない」）。
# v3 の要点: ①手動露出の基準を EV0 へ（apply_physical_camera_exposure=False）
#           ②太陽 3.5 lux（薄明帯）+ SkyLight 1.2 で輪郭を出す ③霧を 0.020 へ（murk 軽減）
# ディストピアの暗さは「低彩度・紫主導・低い太陽・シルエット霧」で保つ（明度でなく色と構図で暗くする）。
# 検証 = xgear_ready.py --lookdev（実 RHI スクショを CC が実見）。ノブ = xgear.ExposureEV / xgear.Gamma。
SKY = dict(sun_intensity=3.5, sun_color=(0.78, 0.70, 1.00), sun_pitch=-18.0, sun_yaw=40.0,
           skylight_intensity=1.2, fog_density=0.020, fog_color=(0.22, 0.14, 0.45),
           fog_height_falloff=0.22, exposure_ev=1.0, bloom=1.5,
           # apply_physical=False が設定不能だった場合の自己修復値（物理カメラ ≈EV10 を打ち消す）
           exposure_ev_physical_fallback=10.5)
NEST_R, NEST_H, NEST_EDGE = 18.0, 2.0, 6.0
RIM_H, RIM_W, GAP_HALF_DEG = 4.5, 9.0, 16.0
RIM_JAG, RIM_VAR, SLAB_Q = 1.4, 0.35, 3.0
HUB_BOWL_D, HUB_BOWL_R = 0.6, 60.0
EDGE_MTN_START, EDGE_MTN_H, EDGE_JAG = 30.0, 12.0, 3.0
UNDULATE_H = 0.8
GUARD_PATROL_R, GUARD_AGGRO_R = 30.0, 45.0
BOUNDARY_POSTS = 48              # 管轄境界マーカー本数/管轄
ZONE_HUE = {"A": (1.0, 0.55, 0.10), "B": (0.10, 0.80, 1.0),
            "C": (1.0, 0.15, 0.70), "NEUTRAL": (0.45, 0.20, 0.95)}
# ポイントエネミー（価値勾配 = docs/16 §3.2。tier: HP/drop/FakeRPMn）
PE_TIER = {"MON_CRYSTAL_SPIDER": (150.0, 1, 0.5), "MON_SHARD_GOLEM": (250.0, 2, 0.6),
           "MON_SHIELD_CRAB": (350.0, 3, 0.7), "MON_PRISM_SENTRY": (350.0, 3, 0.7),
           "MON_CRYSTAL_BEHEMOTH": (500.0, 4, 0.8), "MON_CRUSHER_TITAN": (800.0, 6, 0.9)}
PE_PLACEMENT = [  # (ring, key, count)  ring: nest/inner/outer
    ("nest", "MON_CRUSHER_TITAN", 1),
    ("inner", "MON_CRYSTAL_BEHEMOTH", 1), ("inner", "MON_SHIELD_CRAB", 1), ("inner", "MON_PRISM_SENTRY", 1),
    ("outer", "MON_SHARD_GOLEM", 2), ("outer", "MON_CRYSTAL_SPIDER", 2),
]
PE_NEUTRAL = [("MON_CRYSTAL_SPIDER", 3)]
CRY = {"nest": 6, "inner": 8, "outer": 8, "neutral": 10}   # クリスタル数（価値勾配）

CENTERS = {z: (JR_CENTER_DIST * math.cos(math.radians(a)),
               JR_CENTER_DIST * math.sin(math.radians(a))) for z, a, _ in JR}


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def gap_mask(cx, cy, px, py):
    to_map = math.degrees(math.atan2(-cy, -cx))
    ang = math.degrees(math.atan2(py - cy, px - cx))
    m = 1.0
    for gap_dir in (to_map, to_map + 100.0):
        d = abs((ang - gap_dir + 180.0) % 360.0 - 180.0)
        m = min(m, smooth01((d - GAP_HALF_DEG) / 10.0))
    return m


def ground_m(px, py):
    """tools/f1_terrain.py の height() と同式（決定論ミラー・m 単位）"""
    u = UNDULATE_H * math.sin(px * 0.011 + 1.7) * math.sin(py * 0.013 + 0.4) \
        + 0.5 * UNDULATE_H * math.sin((px + py) * 0.007 + 3.1)
    h = math.floor(u * SLAB_Q) / SLAB_Q
    r0 = math.hypot(px, py)
    h -= HUB_BOWL_D * smooth01((HUB_BOWL_R - r0) / 25.0)
    for zi, (cx, cy) in enumerate(CENTERS.values()):
        d = math.hypot(px - cx, py - cy)
        ang = math.atan2(py - cy, px - cx)
        rim_gauss = math.exp(-((d - JR_RADIUS) / RIM_W) ** 2) * gap_mask(cx, cy, px, py)
        rim_h = RIM_H * (1.0 + RIM_VAR * math.sin(ang * 5.0 + zi * 2.1))
        h += rim_gauss * (rim_h + RIM_JAG * abs(math.sin(d * 0.9 + ang * 3.0)))
        if d < NEST_R + NEST_EDGE:
            h += NEST_H * smooth01((NEST_R + NEST_EDGE - d) / NEST_EDGE)
        if d < JR_RADIUS:
            h += 0.5 * math.sin(px * 0.05 + cy) * math.sin(py * 0.05 + cx) \
                * smooth01((JR_RADIUS - d) / 15.0)
    half = FIELD_M / 2.0
    e = min(half - abs(px), half - abs(py))
    if e < EDGE_MTN_START:
        t = (EDGE_MTN_START - e) / EDGE_MTN_START
        ridge = 0.7 + 0.3 * abs(math.sin(px * 0.09) * math.sin(py * 0.11))
        h += t * t * (EDGE_MTN_H * ridge + EDGE_JAG * abs(math.sin((px - py) * 0.13)))
    return h


les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning("=== 07_build_field v2 START ===")

if eal.does_asset_exist(LEVEL):
    les.load_level(LEVEL)
    removed = 0
    for a in list(eas.get_all_level_actors()):
        if a.get_actor_label().startswith("F1_"):
            eas.destroy_actor(a)
            removed += 1
    unreal.log(f"既存レベルを再構築（F1_ アクタ {removed} 体を削除）")
else:
    assert les.new_level_from_template(LEVEL, TEMPLATE), "テンプレートからのレベル作成に失敗"
    for a in list(eas.get_all_level_actors()):
        if a.get_actor_label() == "Floor":
            eas.destroy_actor(a)

try:
    ps = unreal.get_default_object(unreal.LevelEditorPlaySettings)
    ps.set_editor_property("play_net_mode", unreal.PlayNetMode.PIE_STANDALONE)
    ps.set_editor_property("play_number_of_clients", 1)
except Exception as e:  # noqa: BLE001
    unreal.log_warning(f"PIE 設定の自動変更に失敗: {e!r}")

build_error = None
report = {}
try:
    # ---- GameMode / PlayerStart（中立ハブ = 中央） --------------------------------
    gm_cls = unreal.load_class(None, GM_CLASS)
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src v6.0 をビルドしてから実行"
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    hub_z = ground_m(0, 0) * M2CM + 150
    if starts:
        starts[0].set_actor_location(unreal.Vector(0, 0, hub_z), False, False)
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, 0, hub_z), unreal.Rotator(0, 90, 0))
    unreal.log("✅ GameMode = XGearF1GameMode / PlayerStart = 中立ハブ (0,0)")

    # ---- 地形インポート ------------------------------------------------------------
    terrain_glb = os.path.join(REPO, "assets", "stages", "STAGE_F1_TERRAIN.glb")
    assert os.path.exists(terrain_glb), "STAGE_F1_TERRAIN.glb が無い — tools/f1_terrain.py を先に実行"
    existing = eal.list_assets(F1_DIR, recursive=True) or []
    t_meshes = [p for p in existing if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh"
                and "TERRAIN" in p.upper()]
    if not t_meshes:
        task = unreal.AssetImportTask()
        task.filename = terrain_glb
        task.destination_path = F1_DIR
        task.automated = True
        task.save = True
        task.replace_existing = True
        at.import_asset_tasks([task])
        existing = eal.list_assets(F1_DIR, recursive=True) or []
        t_meshes = [p for p in existing if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh"]
    assert t_meshes, "地形 StaticMesh のインポートに失敗"
    terrain_mesh = eal.load_asset(t_meshes[0])

    # 🔴 不具合11: glTF インポートの既定はコリジョンなし → 移動側の下方トレース（GroundZ）が
    # 地形に当たらず、起伏部で機体がめり込んでいた。complex-as-simple で移動系と接地を統一する。
    try:
        bs = terrain_mesh.get_editor_property("body_setup")
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(terrain_mesh)
        unreal.log("✅ 地形コリジョン = complex-as-simple（不具合11 対応・移動トレースが地形に乗る）")
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"🔴 地形コリジョン設定失敗: {e!r} — めり込み再発時はこの行を CC へ")

    # ---- マテリアル（地形 / 遺構 / ゾーン発光 ×4） --------------------------------
    def make_simple_mat(name, base_rgb, rough, metal=0.0, emis_rgb=None, emis_k=0.0):
        path = f"{MAT_DIR}/{name}"
        if eal.does_asset_exist(path):
            return eal.load_asset(path)
        m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, -200)
        c.set_editor_property("constant", unreal.LinearColor(*base_rgb, 1.0))
        mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
        r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 0)
        r.set_editor_property("r", rough)
        mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
        mt = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 100)
        mt.set_editor_property("r", metal)
        mel.connect_material_property(mt, "", unreal.MaterialProperty.MP_METALLIC)
        if emis_rgb:
            e = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 250)
            e.set_editor_property("constant", unreal.LinearColor(emis_rgb[0] * emis_k, emis_rgb[1] * emis_k,
                                                                emis_rgb[2] * emis_k, 1.0))
            mel.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(m)
        eal.save_asset(path)
        return m

    # v8（docs/21 G-1）: 黒鏡面床。動画の「結晶・アーチ・機体軌跡が映り込む」の土台。
    # ⚠ make_simple_mat は名前で冪等 = パラメータ変更が既存アセットに効かないため、改版は新名で行う
    #（旧 M_F1_Terrain は残置 = 参照切れなし。roughness 0.35 → 0.08 / Lumen 反射でエミッシブが映る）
    m_terrain = make_simple_mat("M_F1_TerrainMirror", (0.018, 0.017, 0.032), 0.08)
    # v8: GlowColor パラメータ付きエミッシブ材（C++ の軌跡/破砕/コア閃が MID で色を差す）
    # 🔴 ISM（InstancedStaticMesh）で使うため used_with_instanced_static_meshes=True が必須。
    #    無いと「Default Material will be used」で灰色化する（2026-08-16 lookdev 実測）。
    glow_path = f"{MAT_DIR}/M_XG_Glow"
    if eal.does_asset_exist(glow_path):
        gm = eal.load_asset(glow_path)
        if not gm.get_editor_property("used_with_instanced_static_meshes"):
            gm.set_editor_property("used_with_instanced_static_meshes", True)
            mel.recompile_material(gm)
            eal.save_asset(glow_path)
            unreal.log_warning("M_XG_Glow に ISM 使用フラグを追付与（灰色化バグの修正）")
    else:
        gm = at.create_asset("M_XG_Glow", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        gm.set_editor_property("used_with_instanced_static_meshes", True)
        gb = mel.create_material_expression(gm, unreal.MaterialExpressionConstant3Vector, -500, -200)
        gb.set_editor_property("constant", unreal.LinearColor(0.01, 0.01, 0.012, 1.0))
        mel.connect_material_property(gb, "", unreal.MaterialProperty.MP_BASE_COLOR)
        gr = mel.create_material_expression(gm, unreal.MaterialExpressionConstant, -500, 0)
        gr.set_editor_property("r", 0.4)
        mel.connect_material_property(gr, "", unreal.MaterialProperty.MP_ROUGHNESS)
        gv = mel.create_material_expression(gm, unreal.MaterialExpressionVectorParameter, -500, 250)
        gv.set_editor_property("parameter_name", "GlowColor")
        gv.set_editor_property("default_value", unreal.LinearColor(2.0, 2.0, 2.5, 1.0))
        mel.connect_material_property(gv, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(gm)
        eal.save_asset(glow_path)
        unreal.log("✅ M_XG_Glow（GlowColor パラメータ材 = v8 軌跡/破砕の共有材）を作成")
    m_ruin = make_simple_mat("M_F1_Ruin", (0.08, 0.08, 0.10), 0.55, metal=0.7)
    # v8.1（Ric 追加要望）: 発光の光量を下げる（5.0 → 2.8 ≈ −44%。眩しさを取り「読める」は維持 —
    # lookdev before/after で実見）。⚠ make_simple_mat は名前で冪等のため改版は新名 Ore2 で行う
    m_zone = {z: make_simple_mat(f"M_F1_Ore2_{z}", (0.02, 0.02, 0.03), 0.3,
                                 emis_rgb=ZONE_HUE[z], emis_k=2.8) for z in ZONE_HUE}

    ta = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    ta.set_actor_label("F1_TERRAIN")
    ta.static_mesh_component.set_static_mesh(terrain_mesh)
    ta.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    ta.static_mesh_component.set_material(0, m_terrain)

    # ---- 不具合10: 空・光の再設計（鉱石ディストピアの夜 = docs/16 §2b） ----------------
    def try_props(obj, pairs, label):
        for nm, v in pairs:
            try:
                obj.set_editor_property(nm, v)
            except Exception as e:  # noqa: BLE001
                unreal.log_warning(f"{label}.{nm} 設定不可: {e!r}")

    for a in list(eas.get_all_level_actors()):
        cls = a.get_class().get_name()
        if cls == "VolumetricCloud":
            eas.destroy_actor(a)      # 白雲はコンセプトと正反対 → 撤去
        elif cls == "DirectionalLight":
            c = a.get_editor_property("light_component")
            try_props(c, [("intensity", SKY["sun_intensity"]),
                          ("light_color", unreal.Color(int(SKY["sun_color"][0] * 255),
                                                       int(SKY["sun_color"][1] * 255),
                                                       int(SKY["sun_color"][2] * 255), 255))], "Sun")
            a.set_actor_rotation(unreal.Rotator(SKY["sun_pitch"], SKY["sun_yaw"], 0), False)
        elif cls == "SkyLight":
            c = a.get_editor_property("light_component")
            try_props(c, [("intensity", SKY["skylight_intensity"])], "SkyLight")
            try:
                c.recapture_sky()   # 不具合14: 太陽を動かした後の空を取り直す（旧キャプチャ = 真昼の残骸対策）
            except Exception as e:  # noqa: BLE001
                unreal.log_warning(f"SkyLight recapture 不可: {e!r}")
        elif cls == "ExponentialHeightFog":
            c = a.get_editor_property("component")
            try_props(c, [("fog_density", SKY["fog_density"]),
                          ("fog_height_falloff", SKY["fog_height_falloff"]),
                          ("fog_inscattering_luminance",
                           unreal.LinearColor(*SKY["fog_color"], 1.0))], "Fog")
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    ppv.set_actor_label("F1_PPV")
    ppv.set_editor_property("unbound", True)
    s = ppv.settings
    s.override_auto_exposure_method = True
    s.auto_exposure_method = unreal.AutoExposureMethod.AEM_MANUAL
    s.override_auto_exposure_bias = True
    s.override_bloom_intensity = True
    s.bloom_intensity = SKY["bloom"]
    # 🔴 不具合14 の核: 手動露出の基準を物理カメラ（≈EV10 = 昼光測光）から EV0 へ切り替える。
    # ここが効かないと 3.5 lux の薄明シーンは何段バイアスしても実質真っ黒のまま。
    ev = SKY["exposure_ev"]
    try:
        s.override_auto_exposure_apply_physical_camera_exposure = True
        s.auto_exposure_apply_physical_camera_exposure = False
    except Exception as e:  # noqa: BLE001 — プロパティ名が版で違う場合は EV 側で打ち消す（自己修復）
        ev = SKY["exposure_ev_physical_fallback"]
        unreal.log_warning(f"apply_physical_camera_exposure 設定不可（{e!r}）→ EV {ev} で代替")
    s.auto_exposure_bias = ev
    ppv.settings = s
    unreal.log(f"✅ 空・光 v3（UE 実光学再設計）: sun {SKY['sun_intensity']}lux / sky {SKY['skylight_intensity']}"
               f" / fog {SKY['fog_density']} / EV {ev}（EV0 基準）/ bloom {SKY['bloom']}")

    PLANE = eal.load_asset("/Engine/BasicShapes/Plane")
    CUBE = eal.load_asset("/Engine/BasicShapes/Cube")
    CYL = eal.load_asset("/Engine/BasicShapes/Cylinder")
    CONE = eal.load_asset("/Engine/BasicShapes/Cone")
    SPHERE = eal.load_asset("/Engine/BasicShapes/Sphere")

    def spawn_prim(label, mesh, loc, scale, mat=None, yaw=0.0, hidden=False, tags=None, rot=None):
        r = unreal.Rotator(*rot) if rot else unreal.Rotator(0, yaw, 0)
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), r)
        a.set_actor_label(label)
        a.static_mesh_component.set_static_mesh(mesh)
        a.set_actor_scale3d(unreal.Vector(*scale))
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        if mat:
            a.static_mesh_component.set_material(0, mat)
        if hidden:
            a.set_actor_hidden_in_game(True)
        if tags:
            a.set_editor_property("tags", [unreal.Name(t) for t in tags])
        return a

    # ---- スロットプロキシ（manifest 駆動） ----------------------------------------
    with open(os.path.join(REPO, "data", "f1_slot_manifest.json"), encoding="utf-8") as f:
        slot_manifest = json.load(f)
    spawned = {}
    for s in slot_manifest["slots"]:
        cat, sid, z = s["category"], s["slot_id"], s["zone"]
        x, y = s["position"][0], s["position"][1]
        sc = s["scale"]
        gz = ground_m(x, y) * M2CM
        mat = m_zone[z] if cat.startswith(("ORE", "NEST", "MEGA", "CRYSTAL")) else m_ruin
        if cat in ("ORE_SPIRE_L",):
            spec = (CONE, (sc * 0.35, sc * 0.35, sc), gz)
        elif cat == "ORE_CLUSTER_M":
            spec = (CONE, (sc * 0.55, sc * 0.55, sc * 0.8), gz)
        elif cat == "ORE_SHARD_S":
            spec = (CONE, (sc * 0.6, sc * 0.6, sc), gz)
        elif cat == "RUIN_PYLON":
            spec = (CUBE, (sc * 0.14, sc * 0.14, sc), gz)
        elif cat == "MEGA_SPIRE":
            spec = (CONE, (sc * 0.30, sc * 0.30, sc), gz)     # 不具合10: 見上げる超構造物
        elif cat == "NEST_PILLAR":
            spec = (CYL, (sc * 0.18, sc * 0.18, sc), gz)      # 不具合10: 巣の垂直モノリス
        elif cat == "RUIN_ARCH":
            spec = (CUBE, (sc, 2.0, 2.5), gz + 8.0 * M2CM)   # 梁のみの簡易アーチ（遺構断片）
        elif cat == "RING_PLATFORM":
            spec = (CYL, (sc, sc, 0.8), gz)
        elif cat == "NEST_CORE":
            spec = (SPHERE, (sc, sc, sc), gz + (sc / 2.0 + 2.0) * M2CM)
        elif cat == "RING_ARCH":
            # v8（docs/21 G-9）: 縦円環をセグメント分割で近似（動画の巨大トーラス門）。
            # 下側 80° は開ける（通行可能な門 — 判定は各セグメントの単純コリジョンのまま）
            ring_r = sc / 2.0
            yaw_rad = math.radians(s["rotation_yaw"])
            perp = (math.cos(yaw_rad + math.pi / 2.0), math.sin(yaw_rad + math.pi / 2.0))
            n_seg = 12
            seg_len = 2.0 * math.pi * ring_r / 16.0
            for si in range(n_seg):
                t_deg = -50.0 + (280.0 * si / (n_seg - 1))     # -50°〜230°（下 80° 開口）
                t = math.radians(t_deg)
                px = x + ring_r * math.cos(t) * perp[0]
                py = y + ring_r * math.cos(t) * perp[1]
                pz = gz + (ring_r * math.sin(t) + ring_r * 0.15) * M2CM
                # 1/3 を紫発光セグメントに（夜間で門が読める + 床反射に環が映る = 動画の内周発光の近似）
                seg_mat = m_zone["NEUTRAL"] if si % 3 == 0 else m_ruin
                spawn_prim(f"F1_SLOT_{sid}_seg{si:02d}", CUBE,
                           (px * M2CM, py * M2CM, pz),
                           (seg_len, 1.4, 2.0), mat=seg_mat,
                           rot=(t_deg, s["rotation_yaw"] + 90.0, 0.0),
                           tags=["F1_SLOT", sid, cat, z])
            # 内周の結晶の歯（動画: トーラス内周に紫結晶）= 発光アクセント 6 点
            for si in range(6):
                t = math.radians(-30.0 + 260.0 * si / 5.0)
                px = x + (ring_r * 0.86) * math.cos(t) * perp[0]
                py = y + (ring_r * 0.86) * math.cos(t) * perp[1]
                pz = gz + ((ring_r * 0.86) * math.sin(t) + ring_r * 0.15) * M2CM
                spawn_prim(f"F1_SLOT_{sid}_gem{si}", CONE,
                           (px * M2CM, py * M2CM, pz), (1.2, 1.2, 2.2), mat=m_zone["NEUTRAL"],
                           rot=(math.degrees(t) + 180.0, s["rotation_yaw"] + 90.0, 0.0),
                           tags=["F1_SLOT", sid, cat, z])
            spawned[cat] = spawned.get(cat, 0) + 1
            continue
        elif cat == "TIER_PLATFORM":
            # v8: 多層高架（3 段の円盤スタック + 縁の発光リング代わりの小結晶）
            for ti in range(3):
                rr = sc * (1.0 - 0.22 * ti)
                spawn_prim(f"F1_SLOT_{sid}_t{ti}", CYL,
                           (x * M2CM, y * M2CM, gz + (2.5 + 5.5 * ti) * M2CM),
                           (rr, rr, 0.9), mat=m_ruin, yaw=s["rotation_yaw"],
                           tags=["F1_SLOT", sid, cat, z])
            spawn_prim(f"F1_SLOT_{sid}_gem", CONE,
                       (x * M2CM, y * M2CM, gz + 15.5 * M2CM),
                       (2.0, 2.0, 5.0), mat=m_zone[z if z in ZONE_HUE else "NEUTRAL"],
                       tags=["F1_SLOT", sid, cat, z])
            spawned[cat] = spawned.get(cat, 0) + 1
            continue
        elif cat == "CRYSTAL_SPIRE_TALL":
            spec = (CONE, (sc * 0.12, sc * 0.12, sc), gz)    # 細長 = 動画のスカイライン言語
        else:  # DEBRIS_PILE
            spec = (CUBE, (sc, sc * 0.8, sc * 0.7), gz)
        mesh, scale, zpos = spec
        spawn_prim(f"F1_SLOT_{sid}", mesh, (x * M2CM, y * M2CM, zpos), scale, mat=mat,
                   yaw=s["rotation_yaw"], tags=["F1_SLOT", sid, cat, z])
        spawned[cat] = spawned.get(cat, 0) + 1
    report["slots"] = spawned

    # ---- 管轄境界マーカー ----------------------------------------------------------
    for z, a_deg, _key in JR:
        cx, cy = CENTERS[z]
        for k in range(BOUNDARY_POSTS):
            ang = 2 * math.pi * k / BOUNDARY_POSTS
            x, y = cx + JR_RADIUS * math.cos(ang), cy + JR_RADIUS * math.sin(ang)
            gz = ground_m(x, y) * M2CM
            spawn_prim(f"F1_BND_{z}_{k:02d}", CYL, (x * M2CM, y * M2CM, gz + 200),
                       (0.25, 0.25, 4.0), mat=m_zone[z])
    report["boundary_posts"] = BOUNDARY_POSTS * 3

    # ---- Guardian 3体 --------------------------------------------------------------
    warden_cls = unreal.load_class(None, WARDEN_CLASS)
    assert warden_cls, f"{WARDEN_CLASS} がロードできない"

    def find_mesh(key):
        for p in eal.list_assets(f"{AI_ROOT}/{key}", recursive=True) or []:
            if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh":
                return eal.load_asset(p)
        return None

    def set_prop(actor, names, value, label):
        for nm in names:
            try:
                actor.set_editor_property(nm, value)
                return True
            except Exception:
                continue
        unreal.log_warning(f"{label}: {names[0]} 設定不可（🔴 CC へ報告）")
        return False

    n_guard = 0
    for z, a_deg, key in JR:
        cx, cy = CENTERS[z]
        mesh = find_mesh(key)
        if not mesh:
            unreal.log_error(f"🔴 {key} が未インポート — 02 を先に実行（Guardian {z} をスキップ）")
            continue
        gz = ground_m(cx + GUARD_PATROL_R, cy) * M2CM
        w = eas.spawn_actor_from_class(warden_cls,
                                       unreal.Vector((cx + GUARD_PATROL_R) * M2CM, cy * M2CM, gz + 615),
                                       unreal.Rotator(0, 0, 0))
        w.set_actor_label(f"F1_GUARDIAN_{z}_{key}")
        # 不具合12 検収: C++ 側 [WARDEN] ACTIVE の nest=(x,y) とこの行の一致を突合する
        unreal.log(f"[07] Guardian {z} {key} nest=({cx:.0f}, {cy:.0f})m jurisdiction={JR_RADIUS:.0f}m")
        w.get_editor_property("mesh").set_static_mesh(mesh)
        set_prop(w, ["patrol_center"], unreal.Vector(cx * M2CM, cy * M2CM, 0), key)
        set_prop(w, ["territorial", "b_territorial"], True, key)
        set_prop(w, ["jurisdiction_radius_m"], JR_RADIUS, key)
        set_prop(w, ["patrol_radius_m"], GUARD_PATROL_R, key)
        set_prop(w, ["aggro_range_m"], GUARD_AGGRO_R, key)
        n_guard += 1
    report["guardians"] = n_guard

    # ---- ポイントエネミー（価値勾配・破壊可能 / v2 = XGearMob AI） -------------------
    showcase_cls = unreal.load_class(None, MOB_CLASS)
    assert showcase_cls, f"{MOB_CLASS} がロードできない — cpp_src v7.0 をビルドしてから実行"
    import hashlib

    def h01(s):
        return int.from_bytes(hashlib.md5(s.encode()).digest()[:4], "little") / 0xFFFFFFFF

    # v2: 20〜50m 帯へ濃縮（inner+outer が帯内。nest は巣直近の高価値）— docs/16 §3.2 + v7 Task D
    RING_R = {"nest": (6.0, 16.0), "inner": (20.0, 34.0), "outer": (36.0, 50.0)}
    n_pe = 0
    for z, a_deg, _k in JR:
        cx, cy = CENTERS[z]
        for ring, key, count in PE_PLACEMENT:
            for i in range(count):
                lo, hi = RING_R[ring]
                r = lo + (hi - lo) * h01(f"{z}{ring}{key}{i}r")
                ang = 2 * math.pi * h01(f"{z}{ring}{key}{i}a")
                x, y = cx + r * math.cos(ang), cy + r * math.sin(ang)
                mesh = find_mesh(key)
                if not mesh:
                    unreal.log_warning(f"SKIP PE {key}: 未インポート")
                    continue
                hp, drop, rpmn = PE_TIER[key]
                gz = ground_m(x, y) * M2CM
                e = eas.spawn_actor_from_class(showcase_cls, unreal.Vector(x * M2CM, y * M2CM, gz + 100),
                                               unreal.Rotator(0, 360 * h01(f"{z}{key}{i}y"), 0))
                e.set_actor_label(f"F1_PE_{z}_{ring}_{key}_{i}")
                e.set_editor_property("model_key", key)
                e.get_editor_property("mesh").set_static_mesh(mesh)
                set_prop(e, ["destructible", "b_destructible"], True, key)
                set_prop(e, ["health_max"], hp, key)
                set_prop(e, ["drop_crystals"], drop, key)
                set_prop(e, ["fake_rp_mn", "fake_rpmn"], rpmn, key)
                n_pe += 1
    for key, count in PE_NEUTRAL:
        for i in range(count):
            ang = 2 * math.pi * (i / count) + 0.8
            x, y = 90.0 * math.cos(ang), 90.0 * math.sin(ang)
            mesh = find_mesh(key)
            if not mesh:
                continue
            hp, drop, rpmn = PE_TIER[key]
            gz = ground_m(x, y) * M2CM
            e = eas.spawn_actor_from_class(showcase_cls, unreal.Vector(x * M2CM, y * M2CM, gz + 100),
                                           unreal.Rotator(0, 0, 0))
            e.set_actor_label(f"F1_PE_N_{key}_{i}")
            e.set_editor_property("model_key", key)
            e.get_editor_property("mesh").set_static_mesh(mesh)
            set_prop(e, ["destructible", "b_destructible"], True, key)
            set_prop(e, ["health_max"], hp, key)
            set_prop(e, ["drop_crystals"], drop, key)
            n_pe += 1
    report["point_enemies"] = n_pe

    # ---- 初回体験導線（v2 / docs/16 §4: スポーンから A 管轄へ視認可能な価値の点線） -----
    n_bc = 0
    bc_dir = math.radians(90.0)                    # ゾーン A の方位（+Y）
    for j, r in enumerate((25.0, 40.0, 55.0)):     # A 境界 = ハブから 50m → 手前〜跨ぎ
        x, y = r * math.cos(bc_dir) + 6.0 * (j % 2 - 0.5) * 2, r * math.sin(bc_dir)
        mesh = find_mesh("MON_CRYSTAL_SPIDER")
        if not mesh:
            break
        hp, drop, rpmn = PE_TIER["MON_CRYSTAL_SPIDER"]
        gz = ground_m(x, y) * M2CM
        e = eas.spawn_actor_from_class(showcase_cls, unreal.Vector(x * M2CM, y * M2CM, gz + 100),
                                       unreal.Rotator(0, 270, 0))
        e.set_actor_label(f"F1_PE_BC_SPIDER_{j}")
        e.set_editor_property("model_key", "MON_CRYSTAL_SPIDER")
        e.get_editor_property("mesh").set_static_mesh(mesh)
        set_prop(e, ["destructible", "b_destructible"], True, "BC_SPIDER")
        set_prop(e, ["health_max"], hp, "BC_SPIDER")
        set_prop(e, ["drop_crystals"], drop, "BC_SPIDER")
        n_bc += 1
    report["breadcrumb_pe"] = n_bc

    # ---- クリスタル（価値勾配） -----------------------------------------------------
    pickup_cls = unreal.load_class(None, PICKUP_CLASS)
    assert pickup_cls, f"{PICKUP_CLASS} がロードできない"
    n_cry = 0
    for z, a_deg, _k in JR:
        cx, cy = CENTERS[z]
        for ring, count in (("nest", CRY["nest"]), ("inner", CRY["inner"]), ("outer", CRY["outer"])):
            lo, hi = RING_R[ring]
            for i in range(count):
                r = lo + (hi - lo) * h01(f"cry{z}{ring}{i}r")
                ang = 2 * math.pi * h01(f"cry{z}{ring}{i}a")
                x, y = cx + r * math.cos(ang), cy + r * math.sin(ang)
                gz = ground_m(x, y) * M2CM
                c = eas.spawn_actor_from_class(pickup_cls, unreal.Vector(x * M2CM, y * M2CM, gz + 90),
                                               unreal.Rotator(0, 0, 0))
                c.set_actor_label(f"F1_CRY_{z}_{ring}_{i}")
                n_cry += 1
    for i in range(CRY["neutral"]):
        ang = 2 * math.pi * i / CRY["neutral"] + 0.4
        r = 70 + 100 * h01(f"cryN{i}")
        x, y = r * math.cos(ang), r * math.sin(ang)
        if any(math.hypot(x - CENTERS[z][0], y - CENTERS[z][1]) < JR_RADIUS + 4 for z in CENTERS):
            continue
        gz = ground_m(x, y) * M2CM
        c = eas.spawn_actor_from_class(pickup_cls, unreal.Vector(x * M2CM, y * M2CM, gz + 90),
                                       unreal.Rotator(0, 0, 0))
        c.set_actor_label(f"F1_CRY_N_{i}")
        n_cry += 1
    # 初回体験導線のクリスタル（v2: PE パンくずの間を埋める点線 — スポーン正面 +Y）
    for j, r in enumerate((15.0, 30.0, 45.0, 58.0)):
        x, y = 3.0 * (j % 2 - 0.5) * 2, r
        gz = ground_m(x, y) * M2CM
        c = eas.spawn_actor_from_class(pickup_cls, unreal.Vector(x * M2CM, y * M2CM, gz + 90),
                                       unreal.Rotator(0, 0, 0))
        c.set_actor_label(f"F1_CRY_BC_{j}")
        n_cry += 1
    report["crystals"] = n_cry

    # ---- 不可視壁 -------------------------------------------------------------------
    half = FIELD_M / 2.0 * M2CM
    wz = WALL_H_M / 2.0 * M2CM
    for label, loc, scale in [
        ("F1_Wall_N", (0,  half + 50, wz), (FIELD_M + 2, 1.0, WALL_H_M)),
        ("F1_Wall_S", (0, -half - 50, wz), (FIELD_M + 2, 1.0, WALL_H_M)),
        ("F1_Wall_E", ( half + 50, 0, wz), (1.0, FIELD_M + 2, WALL_H_M)),
        ("F1_Wall_W", (-half - 50, 0, wz), (1.0, FIELD_M + 2, WALL_H_M)),
    ]:
        spawn_prim(label, CUBE, loc, scale, hidden=True)

    # ---- カウント検証（機械判定 / Phase 6） ----------------------------------------
    unreal.log_warning("=== 07 カウント検証 ===")
    want = slot_manifest["_meta"]["counts"]
    ok_all = True
    for cat, w_n in want.items():
        got = spawned.get(cat, 0)
        ok = got == w_n
        ok_all = ok_all and ok
        unreal.log(f"slot {cat}: {got}/{w_n} {'OK' if ok else '🔴 NG'}")
    unreal.log(f"guardians: {report['guardians']}/3 {'OK' if report['guardians'] == 3 else '🔴 NG'}")
    unreal.log(f"point_enemies: {report['point_enemies']}（+導線 {report.get('breadcrumb_pe', 0)}） / "
               f"crystals: {report['crystals']} / boundary_posts: {report['boundary_posts']}")
    if not ok_all or report["guardians"] != 3:
        unreal.log_error("🔴 カウント不一致あり — 上の NG 行を CC へ")

except Exception:  # noqa: BLE001
    build_error = traceback.format_exc()
    unreal.log_error("🔴 構築中に例外（保存は実行される）:\n" + build_error)
finally:
    les.save_current_level()
    if build_error:
        unreal.log_error("=== 07_build_field v2 END（🔴 例外あり — トレースバックを CC へ） ===")
    else:
        unreal.log_warning("=== 07_build_field v2 END（正常終了・保存済み） ===")
        unreal.log("次: PIE → タグ v7.0 / XGearF1GameMode ACTIVE / [WARDEN] ACTIVE ×3 を確認 → 探索")
