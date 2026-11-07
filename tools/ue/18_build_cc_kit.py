# -*- coding: utf-8 -*-
"""
18_build_cc_kit.py — CORE CONQUEST の盤面を「設計の道具の形そのまま」で建てる（C-2N-B / 新盤面 = N1R の外環 + N2 のクレーター）

  一方向工程: tools/c2n/designer/<design>.py（真実源）→ tools/c2n/kit/export_ue.py
             → data/cc_<名前>.txt（配置 = C++ が読む）+ data/cc_<名前>.build.json（建材）+ glb（Saved/XGearGen/cc_kit/<名前>/）→ このスクリプト
  🔴 入力は建材の JSON（builder = kit）だけ。形は設計の道具が書いた glb をそのまま取り込む = 描いた絵と建てた物が同じ形（C-2N の罠の再発防止）。
  🔴 材は設計の材の表（MATS）の値をそのまま（描く値 = 発注の言葉 = UE の値・REPORT_C2N §12.3）。発光 = 色 × ek × MPC の EmisK（実行時に合わせられる）。
  🔴 点光は置かない（REPORT_C2N §7.9）。光 = 太陽（平行光・影あり）+ 空の光（実時間の取り込み）+ 霧 + 手動の露出。
  🔴 当たり: 走れる面の類と、走れる面の上・脇に立つ類（遮蔽・胸壁・コア・標）だけ = 複雑な当たり（坂が段にならない）。
     走れる面と当たりの類は Nanite を切る（docs/56 §5.122 = Nanite は間引いた代わりのメッシュで当たりを読む）。景色は Nanite。
  🔴 柵: 設計の絵には無い（道は空洞の上の土手道）。建材の fences = 見えない箱（機体だけを止める = 見通し〔Visibility〕とカメラは素通り）。
  🔴 PRISMFALL の住人（XGear* のアクタ）を 1 体も置かない。GameMode = XGearCCGameMode。盤面 A（17）には触らない。
"""
import glob
import json
import math
import os
import traceback

import unreal

VER = "C-2N-B"
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
MAT_DIR = "/Game/XGear/CC/KitMaterials"
MESH_ROOT = "/Game/XGear/CC/Kit"
GM_CLASS = "/Script/XGear5.XGearCCGameMode"
M2CM = 100.0
PFX = "CCK_"
CUBE_PATH = "/Engine/BasicShapes/Cube.Cube"
MPC_NAME = "MPC_XGearCCKit"
# 光の尺（UE の単位）: 太陽 SUN_LUX ルクス。発光の倍率 EmisK = 日向の水平面（反射率 18%）の輝度 ÷ 道具の L18（0.2080）
#   UE の L18 ≒ 0.18 × (太陽の水平面照度 + 空の水平面照度) / π。空 ≒ 太陽の法線照度 × 0.35（設計の仮定・REPORT_C2N §7）
SUN_LUX = 10.0
EXPOSURE_EV = -1.4     # 手動の露出（AutoExposureBias）。🔴 規則 = 真上の框の日向の道 L* 45 ± 3（設計の描画 47.2）を守る範囲で、描いた絵と類ごとに合わせた値
EMIS_CAL = 0.72       # 発光の尺の較正（単位の換算 = 材の表の値は変えない・1 つの倍率で全部の発光に掛ける = 類ごとに変えない）
SKY_INT = 2.5         # 空の光（SkyLight・実時間キャプチャ）の強さ。描いた絵は空の式が強い菫の環境光 = UE の物理の空だと日向が赤〜橙へ寄った（色相の差 道 41°）
SKY_LUM = 1.7         # 大気の空の明るさ（SkyAtmosphere の SkyLuminanceFactor）= 露出を下げても空を暗くしすぎない（空の光のキャプチャにも効く）
#   🔴 C-2N-B の較正（同じランの A/B × 3 回・6〜7 框・設計の描画の型抜きで類ごとに比べた = REPORT_C2NB §3.4）:
#     ① 太陽の色の写し忘れを直した後: EV 0 → 真上の道 60.8・類の差 道 +12.6 / 構造物 +7.1 / 発光 +15〜+20
#     ② EV −0.8・発光 ×0.6: 真上の道 47.4 ✅・道 +1.4 / 構造物 −5.8 / 遠景 −6.9 / 空 −6.8・🔴 色相の差 道 41° / 構造物 27°（日向が赤〜橙 = 設計は菫）
#     ③ 空の光 ×2.5・空の明るさ ×1.7・EV −1.2: 色相の差 道 14° / 構造物 9°（真上の道 50.9 = 規則の外）→ EV −1.4 で規則の内（見込み 47.7）・発光 ×1.2（= 0.72）
BLOOM = 1.0

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning(f"=== 18_build_cc_kit {VER} START ===")


def try_props(obj, pairs, label):
    for nm, v in pairs:
        try:
            obj.set_editor_property(nm, v)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"{label}.{nm} 設定不可: {e!r}")


def ue_xyz(x, y, z_m):
    """盤面の座標（m・x 東・y 北）→ UE（cm）。X = x / Y = −y"""
    return unreal.Vector(x * M2CM, -y * M2CM, z_m * M2CM)


def ensure_mpc(emis_k):
    path = f"{MAT_DIR}/{MPC_NAME}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mpc = at.create_asset(MPC_NAME, MAT_DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    p = unreal.CollectionScalarParameter()
    p.set_editor_property("parameter_name", "EmisK")
    p.set_editor_property("default_value", float(emis_k))
    mpc.set_editor_property("scalar_parameters", [p])
    eal.save_asset(path)
    return mpc


def make_mat(name, c, mpc):
    """材の表の 1 行 → 単色の材（毎回作り直す）。発光 = 色 × ek × MPC.EmisK"""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    base = c.get("base") or [0.4, 0.4, 0.45]
    k = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, -200)
    k.set_editor_property("constant", unreal.LinearColor(base[0], base[1], base[2], 1.0))
    mel.connect_material_property(k, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 0)
    r.set_editor_property("r", float(c.get("rough") if c.get("rough") is not None else 0.6))
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mt = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 100)
    mt.set_editor_property("r", float(c.get("metal") or 0.0))
    mel.connect_material_property(mt, "", unreal.MaterialProperty.MP_METALLIC)
    sp = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 180)
    sp.set_editor_property("r", 0.4)       # Specular 0.4（REPORT_C2N §3b.1・§9 = 白い点の照り返しを出さない）
    mel.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    if c.get("emis") and c.get("ek"):
        e = c["emis"]
        ek = float(c["ek"])
        col = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -800, 300)
        col.set_editor_property("constant", unreal.LinearColor(e[0] * ek, e[1] * ek, e[2] * ek, 1.0))
        cp = mel.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, -800, 420)
        cp.set_editor_property("collection", mpc)
        cp.set_editor_property("parameter_name", "EmisK")
        mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -500, 340)
        mel.connect_material_expressions(col, "", mul, "A")
        mel.connect_material_expressions(cp, "", mul, "B")
        mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_mark_mat():
    """印の材（C-2N-B）: 光を受けない一色（マゼンタ）。xgear.CCKitMark <類> が同じランの A/B で差し替え、
       画面に写っている画素だけを数える（外環から沈んだ広場の床・制圧の光が何 % 写るか = 建てた物で測る）。"""
    name = "M_CCK_MARK"
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    k = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 0)
    k.set_editor_property("constant", unreal.LinearColor(4.0, 0.0, 4.0, 1.0))
    mel.connect_material_property(k, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def points(mesh, min_n=1):
    try:
        smd = mesh.get_static_mesh_description(0)
        out = []
        for i in range(smd.get_vertex_count()):
            vid = unreal.VertexID()
            vid.set_editor_property("id_value", i)
            p = smd.get_vertex_position(vid)
            out.append((p.x, p.y, p.z))
        if len(out) >= min_n:
            return out
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"[18] 頂点を読めない: {e!r}")
    return None


def import_glb(glb, dest, nanite, complex_collision):
    for q in (eal.list_assets(dest, recursive=True) or []):
        eal.delete_asset(q)
    task = unreal.AssetImportTask()
    task.filename = glb
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    at.import_asset_tasks([task])
    found = [q for q in (eal.list_assets(dest, recursive=True) or [])
             if eal.find_asset_data(q).asset_class_path.asset_name == "StaticMesh"]
    assert found, f"🔴 取り込みに失敗（{glb}）"
    m = eal.load_asset(found[0])
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    ns = m.get_editor_property("nanite_settings")
    if bool(ns.get_editor_property("enabled")) != bool(nanite):
        ns.set_editor_property("enabled", bool(nanite))
        sms.set_nanite_settings(m, ns, True)
    if complex_collision:
        bs = m.get_editor_property("body_setup")
        if bs:
            bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(m)
    return m


def build_one(js_path):
    js = json.load(open(js_path, encoding="utf-8"))
    level, name = js["level"], js["name"]
    rep = {"name": name}
    if eal.does_asset_exist(level):
        les.load_level(level)
        removed = 0
        for a in list(eas.get_all_level_actors()):
            if a.get_actor_label().startswith(PFX):
                eas.destroy_actor(a)
                removed += 1
        unreal.log(f"既存レベルを再構築（{PFX} アクタ {removed} 体を削除）: {level}")
    else:
        assert les.new_level_from_template(level, TEMPLATE), "テンプレートからのレベル作成に失敗"
        for a in list(eas.get_all_level_actors()):
            if a.get_actor_label() == "Floor":
                eas.destroy_actor(a)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

    # ---- 材（設計の材の表）と発光の尺 ----
    el = math.radians(float(js["look"].get("sun_el", 32.0)))
    l18 = 0.18 * (SUN_LUX * math.sin(el) + 0.35 * SUN_LUX) / math.pi
    emis_k = l18 / 0.2080 * EMIS_CAL
    mpc = ensure_mpc(emis_k)
    make_mark_mat()   # 印の材（xgear.CCKitMark）
    # 制圧の光の状態の材（C-2N-B・確認部屋の見本 xgear.CCMarkState）= 青 / 赤 × 高い印 / 床の線。値 = 設計の STATE_COL・STATE_EK・ZONE_EK（材の表と同じ作法 = 色 × ek × EmisK）
    n_state = 0
    for st, v in (js.get("states") or {}).items():
        for kind, ek in (("MARK", v["mark_ek"]), ("ZONE", v["zone_ek"])):
            make_mat(f"M_CCK_{name}_ST_{st.upper()}_{kind}", {"base": [0.0, 0.0, 0.0], "emis": v["emis"], "ek": ek, "rough": 1.0, "metal": 0.0}, mpc)
            n_state += 1
    rep["state_mats"] = n_state
    gen = js["gen_dir"]
    n_mesh = n_col = n_tri = 0
    for cls, c in sorted(js["classes"].items()):
        glb = os.path.join(gen, c["file"])
        assert os.path.exists(glb), f"🔴 glb が無い: {glb}（export_ue.py --build を先に）"
        m = import_glb(glb, f"{MESH_ROOT}/{name}/{cls}", c["nanite"], c["collide"])
        if cls == "MARKER":
            # 🔴 glTF → UE の軸の写像を推測で終えない: 印（盤面の座標 marker）の頂点が (x, −y, z)·100 に来ていること
            P = points(m)
            assert P, "🔴 印の頂点を読めない = 軸を検査できない"
            mx, my, mz = js["marker"]
            cx = sum(p[0] for p in P) / len(P); cy = sum(p[1] for p in P) / len(P); cz = sum(p[2] for p in P) / len(P)
            ok = abs(cx - mx * M2CM) < 500 and abs(cy + my * M2CM) < 500 and abs(cz - mz * M2CM) < 500
            unreal.log_warning(f"[CC-KIT] 軸: 印の重心 UE ({cx:.0f}, {cy:.0f}, {cz:.0f}) cm ｜ 期待 ({mx * M2CM:.0f}, {-my * M2CM:.0f}, {mz * M2CM:.0f}) ｜ "
                               f"{'✅ 写像 = (x, −y, z)' if ok else '🔴 軸が合わない'}")
            assert ok, "🔴 glTF → UE の軸の写像が想定と違う"
            continue
        mat = make_mat(f"M_CCK_{name}_{cls}", c, mpc)
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        a.set_actor_label(f"{PFX}{cls}")
        smc = a.static_mesh_component
        smc.set_static_mesh(m)
        smc.set_mobility(unreal.ComponentMobility.STATIC)
        smc.set_material(0, mat)
        try_props(smc, [("cast_shadow", bool(c["shadow"])),
                        # 🔴 C-2N-B: 類ごとにまとめた形は盤面いっぱいに広い = 距離場が粗く、柱の頭に黒い帯・床板の下に黒いしみ・すすが出た
                        #    （敵対的レビュー §4・同じランの A/B = xgear.CCKitSDF 0 で消えた）→ 距離場の照明に入れない（xgear.CCKitSDF 1 で戻せる）
                        ("affect_distance_field_lighting", False)], cls)
        if c["collide"]:
            smc.set_collision_profile_name("BlockAll")
            n_col += 1
        else:
            a.set_actor_enable_collision(False)
        tags = [unreal.Name("CC_KIT"), unreal.Name(c["tag"]), unreal.Name("CCK_CLS_" + cls)]   # 類の印 = xgear.CCKitMark が類ごとに印の材へ差し替える
        if c["walk"]:
            tags.append(unreal.Name("XG_DECK"))
        if c["tag"].startswith("CC_SCN_"):
            tags.append(unreal.Name("CC_SCN"))
        a.set_editor_property("tags", tags)
        n_mesh += 1
        n_tri += int(c["tris"])
    rep["meshes"], rep["collide"], rep["tris"] = n_mesh, n_col, n_tri

    # ---- 柵（見えない箱 = 機体だけを止める）----
    cube = eal.load_asset(CUBE_PATH)
    for k, f in enumerate(js["fences"]):
        zc = (f["z0"] + f["z1"]) / 2
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(f["cx"], f["cy"], zc),
                                       unreal.Rotator(roll=0.0, pitch=0.0, yaw=-f["yaw"]))
        a.set_actor_label(f"{PFX}FENCE_{k:04d}")
        smc = a.static_mesh_component
        smc.set_static_mesh(cube)
        smc.set_mobility(unreal.ComponentMobility.STATIC)
        a.set_actor_scale3d(unreal.Vector(f["len"], f["thick"], f["z1"] - f["z0"]))
        smc.set_collision_profile_name("BlockAll")
        smc.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_IGNORE)
        smc.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
        try_props(smc, [("cast_shadow", False)], "fence")
        a.set_actor_hidden_in_game(True)
        smc.set_visibility(False)
        a.set_editor_property("tags", [unreal.Name("CC_KIT"), unreal.Name("CC_FENCE")])
    rep["fences"] = len(js["fences"])

    # ---- 空・太陽・霧・露出（設計の空と光 = REPORT_C2N §7。点光は置かない）----
    lk = js["look"]
    az = math.radians(float(lk.get("sun_az", 180.0)))       # 盤面の方位（x 東 = 0・反時計回り）。光の進む向き = 太陽の反対
    sun_rot = unreal.Rotator(roll=0.0, pitch=-float(lk.get("sun_el", 32.0)),
                             yaw=math.degrees(math.atan2(math.sin(az), -math.cos(az))))
    sc = lk.get("sun_color", [1.0, 0.82, 0.73])
    # 🔴 C-2N-B: 設計の表の色は線形（Blender の灯の色 = 線形）。UE の灯の色は sRGB の FColor で持つ = 線形 → sRGB に直してから 0〜255 に。
    #    （直す前は線形の数をそのまま sRGB のバイトに入れていた = UE の太陽が線形 1.000,0.638,0.491 = 描いた色 1.0,0.82,0.73 より赤い。
    #     [CC-KITLOOK] の読み戻しで見つけた = 描く値 = 発注の言葉 = UE の値 の破れ）
    def _srgb8(v):
        v = max(0.0, min(1.0, float(v)))
        s_ = 12.92 * v if v <= 0.0031308 else 1.055 * (v ** (1.0 / 2.4)) - 0.055
        return int(round(max(0.0, min(1.0, s_)) * 255))
    for a in list(eas.get_all_level_actors()):
        cls = a.get_class().get_name()
        if cls == "DirectionalLight":
            a.set_actor_rotation(sun_rot, False)
            try_props(a.get_editor_property("light_component"),
                      [("intensity", SUN_LUX), ("light_color", unreal.Color(r=_srgb8(sc[0]), g=_srgb8(sc[1]), b=_srgb8(sc[2]), a=255)),
                       ("cast_shadows", True), ("atmosphere_sun_light", True)], "Sun")
        elif cls == "SkyLight":
            c = a.get_editor_property("light_component")
            try_props(c, [("intensity", SKY_INT), ("real_time_capture", True)], "SkyLight")
        elif cls == "VolumetricCloud":
            # 🔴 C-2N-B: 空の雲（テンプレートの体積雲）は描いた空に無い = 合格の天候の絵（晴れた菫の靄 + 下の雲海）と違う（敵対的レビュー 1-3「曇天」）
            #    → ゲームの中で隠す（消さない = xgear.CCKitAtmos 3 で戻せる）。🔴 校正のための一時的な除外ではない（雲は日向の色の偏りの原因ではなかった = REPORT_C2NB §3.4）
            a.set_actor_hidden_in_game(True)
            rep["sky_cloud_hidden"] = rep.get("sky_cloud_hidden", 0) + 1
        elif cls == "SkyAtmosphere":
            for sa in a.get_components_by_class(unreal.SkyAtmosphereComponent):
                try_props(sa, [("sky_luminance_factor", unreal.LinearColor(SKY_LUM, SKY_LUM, SKY_LUM, 1.0))], "SkyAtmosphere")
        elif cls == "ExponentialHeightFog":
            fc = lk.get("fog_color", [0.6, 0.57, 0.8])
            try_props(a.get_editor_property("component"),
                      [("fog_density", 10.0 * float(lk.get("fog_density", 0.00022))), ("fog_height_falloff", 0.0167),
                       ("fog_inscattering_luminance", unreal.LinearColor(fc[0], fc[1], fc[2], 1.0)),
                       ("start_distance", float(lk.get("fog_start", 80.0)) * M2CM),
                       ("fog_max_opacity", float(lk.get("fog_max", 0.85))), ("enable_volumetric_fog", False)], "Fog")
        elif cls == "PostProcessVolume" and a.get_actor_label().startswith(PFX):
            eas.destroy_actor(a)
    if not rep.get("sky_cloud_hidden"):
        # 前の建て直し（C-2N-B の途中）で雲のアクタを消していた = 置き直して隠す（戻せる形にそろえる）
        vc = eas.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        vc.set_actor_hidden_in_game(True)
        rep["sky_cloud_hidden"] = 1
        rep["sky_cloud_respawned"] = 1
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    ppv.set_actor_label(PFX + "PPV")
    ppv.set_editor_property("unbound", True)
    s = ppv.settings
    s.override_auto_exposure_method = True
    s.auto_exposure_method = unreal.AutoExposureMethod.AEM_MANUAL
    s.override_auto_exposure_bias = True
    s.override_bloom_intensity = True
    s.bloom_intensity = BLOOM
    try:
        s.override_auto_exposure_apply_physical_camera_exposure = True
        s.auto_exposure_apply_physical_camera_exposure = False
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"apply_physical_camera_exposure 設定不可（{e!r}）")
    s.auto_exposure_bias = EXPOSURE_EV
    ppv.settings = s

    # ---- GameMode / PlayerStart（青の 1 番機の出撃点）----
    gm_cls = unreal.load_class(None, GM_CLASS)
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src をビルドしてから実行"
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)
    sp = js["spawn_a"]
    loc = ue_xyz(sp["x"], sp["y"], sp["z"] + 1.5)
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=-sp["yaw"])
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    if starts:
        starts[0].set_actor_location_and_rotation(loc, rot, False, False)
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, loc, rot)

    # ---- 🔴 PRISMFALL の住人が居ないこと ----
    bad = {}
    n_all = 0
    for a in eas.get_all_level_actors():
        n_all += 1
        cn = a.get_class().get_name()
        if cn.startswith("XGear"):
            bad[cn] = bad.get(cn, 0) + 1
    assert not bad, f"🔴 CC のレベルに XGear* のアクタが置かれている: {bad}"
    les.save_current_level()
    unreal.log_warning(f"[18] {level}: 形 {n_mesh} 類（計 {n_tri} 三角形・当たり {n_col} 類）・柵 {rep['fences']} 枚 ｜ 太陽 {SUN_LUX} lx・"
                       f"方位 {lk.get('sun_az')}°・仰角 {lk.get('sun_el')}° ｜ 発光の尺 EmisK {emis_k:.3f}（L18 {l18:.3f}）｜ 露出 EV {EXPOSURE_EV} ｜ "
                       f"全アクタ {n_all} ｜ XGear* のアクタ 0 体 ✅ ｜ 点光 0 ｜ GameMode = {GM_CLASS}")
    return rep


def main():
    paths = []
    for p in sorted(glob.glob(os.path.join(REPO, "data", "cc_*.build.json"))):
        try:
            if json.load(open(p, encoding="utf-8")).get("builder") == "kit":
                paths.append(p)
        except Exception:  # noqa: BLE001
            pass
    assert paths, "🔴 builder = kit の建材（data/cc_*.build.json）が無い — export_ue.py --build を先に"
    for p in paths:
        build_one(p)
    unreal.log_warning(f"=== 18_build_cc_kit {VER} END（正常終了・保存済み・{len(paths)} 盤面）===")


try:
    main()
except Exception:  # noqa: BLE001
    unreal.log_error("🔴 18_build_cc_kit 失敗:\n" + traceback.format_exc())
    raise
