"""
10_build_f2.py — F-2 サーキット XGear_F2 の構築 v3 =「第1段」（docs/25 §8 / UE エディタで実行・冪等）

第1段: **走行面 = Text-to-3D 候補（環境変数 XG_F2_TRACK = B / C / PLANE）** + 塔 TWR_SPIRAL_01
（T-B 1基・適応配置）+ ラップマーカー。第2段（次タスク）= F-1 確定資産の移設。

自己検証（v3 / 全て実トレース基準・仮定を置かない）:
  - 水平化回転は **±両符号を実際に置いて外周 z 分散が小さい方を採用**（UE 左手系の符号罠対策）
  - 道面 z は配置後に放射測定（road_z）。ラップ線 = 各 θ の「リム外縁 − 25m」（円形/三角形 両対応）
  - 塔は内部 8 候補から平場を選ぶ適応配置。glb→UE 写像は 4 通り投票（従来どおり）
裁定反映: §6-13【案a 確定】= 塔経路は開空レーン終端（z≈58 価値帯）まで。スロープ2基のみ。
"""

import math
import os
import sys
import traceback

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
sys.path.insert(0, os.path.join(REPO, "tools"))
import check_field_flat as flat                           # noqa: E402
import check_tower_glb as twr                             # noqa: E402

LEVEL = "/Game/XGear/Maps/XGear_F2"
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
F2_DIR = "/Game/XGear/F2"
MAT_DIR = "/Game/XGear/Materials"
AI_ROOT = "/Game/XGear/AI"
GM_CLASS = "/Script/XGear5.XGearF1GameMode"
M2CM = 100.0

TRACK_CAND = os.environ.get("XG_F2_TRACK", "C").upper()   # B / C / PLANE
TRACK_GLBS = {
    "B": ("A_vast_futuristic_race_circuit_floor_plate_for_a_v_Prism_31_46542021.glb", "46542021"),
    "C": ("A_vast_futuristic_race_circuit_floor_plate_for_a_v_Prism_31_a5032942_lowpoly_off.glb",
          "A5032942"),
}
TRACK_S = 450.0                                           # docs/25 §7①
LAP_N = 24
LAP_RIM_IN_M = 25.0                                       # ラップ線 = リム外縁からの内側オフセット
TWR_GLB = os.path.join(REPO, "assets", "ai_processed", "TWR_SPIRAL_01_ai.glb")
TWR_S = 100.0                                             # 【暫定裁定 F2-1】
TWR_LANE_TOP_Z = 58.0                                     # 案a: 価値帯 = 開空レーン終端
PLANE_M = 700.0
NET_Z_M = -25.0
SKY = dict(sun_intensity=2.4, sun_color=(0.78, 0.70, 1.00), sun_pitch=-18.0, sun_yaw=40.0,
           skylight_intensity=0.8, fog_density=0.011, fog_color=(0.10, 0.06, 0.24),
           fog_height_falloff=0.22, exposure_ev=1.0, bloom=1.5,
           exposure_ev_physical_fallback=10.5)
PURPLE = (0.55, 0.20, 1.00)

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning(f"=== 10_build_f2 v3 START（第1段 / 走行面候補 = {TRACK_CAND}） ===")

if eal.does_asset_exist(LEVEL):
    les.load_level(LEVEL)
    removed = 0
    for a in list(eas.get_all_level_actors()):
        if a.get_actor_label().startswith("F2_"):
            eas.destroy_actor(a)
            removed += 1
    unreal.log(f"既存レベルを再構築（F2_ アクタ {removed} 体を削除）")
else:
    assert les.new_level_from_template(LEVEL, TEMPLATE), "テンプレートからのレベル作成に失敗"
    for a in list(eas.get_all_level_actors()):
        if a.get_actor_label() == "Floor":
            eas.destroy_actor(a)

build_error = None
report = {}
try:
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

    def import_glb(src_path, want_token, dest=F2_DIR, nanite_off=True):
        existing = [p for p in (eal.list_assets(dest, recursive=True) or [])
                    if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh"
                    and want_token in p.upper()]
        if not existing:
            assert os.path.exists(src_path), f"{src_path} が無い"
            task = unreal.AssetImportTask()
            task.filename = src_path
            task.destination_path = dest
            task.automated = True
            task.save = True
            task.replace_existing = True
            at.import_asset_tasks([task])
            existing = [p for p in (eal.list_assets(dest, recursive=True) or [])
                        if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh"
                        and want_token in p.upper()]
        assert existing, f"{want_token} StaticMesh のインポートに失敗"
        m = eal.load_asset(existing[0])
        try:
            ns = m.get_editor_property("nanite_settings")
            if nanite_off and ns.get_editor_property("enabled"):
                ns.set_editor_property("enabled", False)
                unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) \
                    .set_nanite_settings(m, ns, True)
                unreal.log_warning(f"{want_token}: 自動 Nanite を無効化（トレース優先）")
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"🔴 {want_token} Nanite 設定失敗: {e!r}")
        try:
            bs = m.get_editor_property("body_setup")
            bs.set_editor_property("collision_trace_flag",
                                   unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"🔴 {want_token} コリジョン設定失敗: {e!r}")
        eal.save_loaded_asset(m)
        try:
            for tp in (eal.list_assets(dest, recursive=True) or []):
                tad = eal.find_asset_data(tp)
                if tad.asset_class_path.asset_name == "Texture2D" and want_token in tp.upper():
                    t = eal.load_asset(tp)
                    if t.get_editor_property("max_texture_size") != 4096:
                        t.set_editor_property("max_texture_size", 4096)
                        eal.save_loaded_asset(t)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"{want_token} テクスチャクランプ失敗: {e!r}")
        return m

    twr_mesh = import_glb(TWR_GLB, "TWR_SPIRAL")
    track_mesh = None
    track_glb_path = None
    if TRACK_CAND in TRACK_GLBS:
        fn, token = TRACK_GLBS[TRACK_CAND]
        track_glb_path = os.path.join(REPO, "assets", "ai_models", fn)
        track_mesh = import_glb(track_glb_path, token)
    prism_glb = os.path.join(REPO, "assets", "ai_processed", "GM_PRISM_01_ai.glb")
    if os.path.exists(prism_glb) and not eal.does_asset_exist(f"{AI_ROOT}/GM_PRISM_01"):
        import_glb(prism_glb, "GM_PRISM_01", dest=f"{AI_ROOT}/GM_PRISM_01", nanite_off=False)

    # ---- マテリアル -----------------------------------------------------------------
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

    glow_path = f"{MAT_DIR}/M_XG_Glow"
    if eal.does_asset_exist(glow_path):
        gmat = eal.load_asset(glow_path)
        if not gmat.get_editor_property("used_with_instanced_static_meshes"):
            gmat.set_editor_property("used_with_instanced_static_meshes", True)
            mel.recompile_material(gmat)
            eal.save_asset(glow_path)
    else:
        gmat = at.create_asset("M_XG_Glow", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        gmat.set_editor_property("used_with_instanced_static_meshes", True)
        gb = mel.create_material_expression(gmat, unreal.MaterialExpressionConstant3Vector, -500, -200)
        gb.set_editor_property("constant", unreal.LinearColor(0.01, 0.01, 0.012, 1.0))
        mel.connect_material_property(gb, "", unreal.MaterialProperty.MP_BASE_COLOR)
        gr = mel.create_material_expression(gmat, unreal.MaterialExpressionConstant, -500, 0)
        gr.set_editor_property("r", 0.4)
        mel.connect_material_property(gr, "", unreal.MaterialProperty.MP_ROUGHNESS)
        gv = mel.create_material_expression(gmat, unreal.MaterialExpressionVectorParameter, -500, 250)
        gv.set_editor_property("parameter_name", "GlowColor")
        gv.set_editor_property("default_value", unreal.LinearColor(2.0, 2.0, 2.5, 1.0))
        mel.connect_material_property(gv, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(gmat)
        eal.save_asset(glow_path)

    m_net = make_simple_mat("M_F2_TrackTest", (0.008, 0.008, 0.011), 0.10, metal=0.6)
    m_ramp = make_simple_mat("M_F2_Ramp", (0.02, 0.02, 0.03), 0.3, emis_rgb=PURPLE, emis_k=1.2)
    CUBE = eal.load_asset("/Engine/BasicShapes/Cube")

    def spawn_prim(label, mesh, loc, scale, mat=None, hidden=False, tags=None, rot=None):
        # rot = (pitch, yaw, roll)。⚠ unreal.Rotator 位置引数順 = (roll, pitch, yaw) の既知罠
        r = (unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]) if rot
             else unreal.Rotator(0, 0, 0))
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

    # ---- 空・光 / GameMode / 壁 / ネット ---------------------------------------------
    def try_props(obj, pairs, label):
        for nm, v in pairs:
            try:
                obj.set_editor_property(nm, v)
            except Exception as e:  # noqa: BLE001
                unreal.log_warning(f"{label}.{nm} 設定不可: {e!r}")

    for a in list(eas.get_all_level_actors()):
        cls = a.get_class().get_name()
        if cls == "VolumetricCloud":
            eas.destroy_actor(a)
        elif cls == "DirectionalLight":
            c = a.get_editor_property("light_component")
            try_props(c, [("intensity", SKY["sun_intensity"]),
                          ("light_color", unreal.Color(int(SKY["sun_color"][0] * 255),
                                                       int(SKY["sun_color"][1] * 255),
                                                       int(SKY["sun_color"][2] * 255), 255)),
                          ("contact_shadow_length", 0.06)], "Sun")
            a.set_actor_rotation(unreal.Rotator(SKY["sun_pitch"], SKY["sun_yaw"], 0), False)
        elif cls == "SkyLight":
            c = a.get_editor_property("light_component")
            try_props(c, [("intensity", SKY["skylight_intensity"])], "SkyLight")
            try:
                c.recapture_sky()
            except Exception as e:  # noqa: BLE001
                unreal.log_warning(f"SkyLight recapture 不可: {e!r}")
        elif cls == "ExponentialHeightFog":
            c = a.get_editor_property("component")
            try_props(c, [("fog_density", SKY["fog_density"]),
                          ("fog_height_falloff", SKY["fog_height_falloff"]),
                          ("fog_inscattering_luminance",
                           unreal.LinearColor(*SKY["fog_color"], 1.0))], "Fog")
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0),
                                     unreal.Rotator(0, 0, 0))
    ppv.set_actor_label("F2_PPV")
    ppv.set_editor_property("unbound", True)
    s = ppv.settings
    s.override_auto_exposure_method = True
    s.auto_exposure_method = unreal.AutoExposureMethod.AEM_MANUAL
    s.override_auto_exposure_bias = True
    s.override_bloom_intensity = True
    s.bloom_intensity = SKY["bloom"]
    ev = SKY["exposure_ev"]
    try:
        s.override_auto_exposure_apply_physical_camera_exposure = True
        s.auto_exposure_apply_physical_camera_exposure = False
    except Exception as e:  # noqa: BLE001
        ev = SKY["exposure_ev_physical_fallback"]
        unreal.log_warning(f"apply_physical_camera_exposure 設定不可（{e!r}）→ EV {ev}")
    s.auto_exposure_bias = ev
    ppv.settings = s

    gm_cls = unreal.load_class(None, GM_CLASS)
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src F-2 v2 をビルドしてから実行"
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    if starts:
        starts[0].set_actor_location(unreal.Vector(0, -200 * M2CM, 300), False, False)
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, -200 * M2CM, 300),
                                   unreal.Rotator(0, 90, 0))
    half = PLANE_M / 2.0 * M2CM
    for label, loc, scale in [
        ("F2_Wall_N", (0,  half, 2000), (PLANE_M + 2, 1.0, 40.0)),
        ("F2_Wall_S", (0, -half, 2000), (PLANE_M + 2, 1.0, 40.0)),
        ("F2_Wall_E", ( half, 0, 2000), (1.0, PLANE_M + 2, 40.0)),
        ("F2_Wall_W", (-half, 0, 2000), (1.0, PLANE_M + 2, 40.0)),
    ]:
        spawn_prim(label, CUBE, loc, scale, hidden=True, tags=["XG_WALL"])
    net_z = NET_Z_M if track_mesh else 0.0
    spawn_prim("F2_TRACK_NET", CUBE, (0, 0, (net_z - 0.3) * M2CM), (PLANE_M, PLANE_M, 0.6),
               mat=m_net, tags=["XG_DECK"])

    # ---- トレースユーティリティ ------------------------------------------------------
    def _hit_z(hit):
        try:
            return float(hit.get_editor_property("impact_point").z)
        except Exception:  # noqa: BLE001
            pass
        try:
            vecs = [v for v in hit.to_tuple() if hasattr(v, "z") and hasattr(v, "x")]
            if vecs:
                return float(vecs[1].z if len(vecs) > 1 else vecs[0].z)
        except Exception:  # noqa: BLE001
            pass
        return None

    def trace_z(x_m, y_m, z_hi_m=400.0, z_lo_m=-60.0):
        hit = unreal.SystemLibrary.line_trace_single(
            world, unreal.Vector(x_m * M2CM, y_m * M2CM, z_hi_m * M2CM),
            unreal.Vector(x_m * M2CM, y_m * M2CM, z_lo_m * M2CM),
            unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [],
            unreal.DrawDebugTrace.NONE, True)
        if hit:
            z = _hit_z(hit)
            if z is not None:
                return z / M2CM
        return None

    def bracket_trace_z(x_m, y_m, z_m, half_win_m=8.0):
        return trace_z(x_m, y_m, z_m + half_win_m, z_m - half_win_m)

    def reload_level():
        global world
        les.save_current_level()
        les.load_level(LEVEL)
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

    def scan_spread(n_th=8, r_lo=100.0, r_hi=250.0, dr=15.0):
        """外周帯の最上面 z サンプル。返り値 = (サンプル list, IQR)"""
        zs = []
        for k in range(n_th):
            th = 2 * math.pi * k / n_th
            r = r_lo
            while r <= r_hi:
                z = trace_z(r * math.cos(th), r * math.sin(th))
                if z is not None and z > net_z + 2.0:      # ネットは除外
                    zs.append(z)
                r += dr
        if len(zs) < 8:
            return zs, 1e9
        s2 = sorted(zs)
        return zs, s2[3 * len(s2) // 4] - s2[len(s2) // 4]

    # ---- ①走行面（回転符号 ± を実測で選ぶ） ------------------------------------------
    track_actor = None
    road_z = 0.0
    if track_mesh:
        sc = flat.score(track_glb_path, S=TRACK_S, stride_tri=2, quiet=True)
        n = sc["n_dom"]
        n_ue = unreal.Vector(n[0], n[2], n[1]).normal()
        axis = unreal.Vector.cross(n_ue, unreal.Vector(0, 0, 1))
        ang = math.degrees(math.acos(max(-1.0, min(1.0, n_ue.z))))
        cands = []
        if axis.length() < 1e-6 or ang < 0.5:
            cands = [unreal.Rotator(0, 0, 0)]
        else:
            an = axis.normal()
            for sgn in (1.0, -1.0):
                s2 = math.sin(math.radians(sgn * ang) / 2)
                q = unreal.Quat(an.x * s2, an.y * s2, an.z * s2,
                                math.cos(math.radians(sgn * ang) / 2))
                cands.append(q.rotator())
        track_actor = eas.spawn_actor_from_class(unreal.StaticMeshActor,
                                                 unreal.Vector(0, 0, 0), cands[0])
        track_actor.set_actor_label("F2_TRACK_CAND_" + TRACK_CAND)
        track_actor.static_mesh_component.set_static_mesh(track_mesh)
        track_actor.set_actor_scale3d(unreal.Vector(TRACK_S, TRACK_S, TRACK_S))
        track_actor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        track_actor.set_editor_property("tags", [unreal.Name("XG_DECK")])
        best_rot, best_iqr = cands[0], None
        for ri, rot in enumerate(cands):
            track_actor.set_actor_rotation(rot, False)
            reload_level()
            track_actor = next(a for a in eas.get_all_level_actors()
                               if a.get_actor_label() == "F2_TRACK_CAND_" + TRACK_CAND)
            _zs, iqr = scan_spread()
            unreal.log_warning(f"[10] 回転候補{ri}（符号 {'+' if ri == 0 else '-'}）: "
                               f"外周 z IQR = {iqr:.1f}m（小さいほど水平）")
            if best_iqr is None or iqr < best_iqr:
                best_rot, best_iqr = rot, iqr
        track_actor.set_actor_rotation(best_rot, False)
        reload_level()
        track_actor = next(a for a in eas.get_all_level_actors()
                           if a.get_actor_label() == "F2_TRACK_CAND_" + TRACK_CAND)
        zs, _ = scan_spread(n_th=12)
        zs.sort()
        road_z = zs[len(zs) // 2] if zs else 0.0
        unreal.log(f"✅ 走行面 = 候補{TRACK_CAND} S={TRACK_S:.0f} 水平化 {sc['tilt_deg']:.1f}° "
                   f"(IQR {best_iqr:.1f}m) 道面 z 中央 = {road_z:.1f}m"
                   f"（機械: >2° {sc['a2']:.0f}%% z-RMS {sc['zrms']:.2f}m → 第二段実走で判定）")
        report["track"] = TRACK_CAND
    else:
        road_z = 0.0
        unreal.log("✅ 走行面 = 保険プロシージャル平面（TRACK_CAND=PLANE）")
        reload_level()

    # ---- ②塔 T-B 適応配置（road_z 近傍の平場を内部から探す） --------------------------
    twr_pos = None
    for cx, cy in ((60, 0), (0, 110), (0, -110), (110, 0), (-110, 0),
                   (75, 75), (-75, 75), (75, -75), (-75, -75)):
        z0 = trace_z(cx, cy)
        if z0 is None or z0 < net_z + 2.0 or z0 > road_z + 8.0:
            continue
        ok = True
        for ox, oy in ((30, 0), (-30, 0), (0, 30), (0, -30)):
            z1 = trace_z(cx + ox, cy + oy)
            if z1 is None or abs(z1 - z0) > 8.0:
                ok = False
                break
        if ok:
            twr_pos = (float(cx), float(cy), z0)
            break
    if twr_pos is None:
        twr_pos = (0.0, 420.0, net_z)      # 全滅時: 走路外のネット上（隔離・ログで報告）
        unreal.log_warning("[10] 🔴 塔の内部平場が見つからず → 走路外 (0,420) へ隔離配置")
    wps_local, meta = twr.waypoints_for_build(TWR_GLB, TWR_S)
    n_tongue = 4 if len(wps_local) > 8 else 1
    dish_z = twr_pos[2]
    tw = eas.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(twr_pos[0] * M2CM, twr_pos[1] * M2CM,
                      (dish_z - meta["lo_h"] * TWR_S) * M2CM),
        unreal.Rotator(0, 0, 0))
    tw.set_actor_label("F2_TWR_SPIRAL_01")
    tw.static_mesh_component.set_static_mesh(twr_mesh)
    tw.set_actor_scale3d(unreal.Vector(TWR_S, TWR_S, TWR_S))
    tw.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    unreal.log(f"✅ TWR_SPIRAL_01 = T-B ({twr_pos[0]:.0f}, {twr_pos[1]:.0f}) 接地 z={dish_z:.1f}m "
               f"（案a: 価値帯 = z≈{TWR_LANE_TOP_Z:.0f}m）")
    reload_level()

    # ---- 写像投票 → スロープ2基 + 塔マーカー（z ≤ 58） --------------------------------
    TWX, TWY = twr_pos[0], twr_pos[1]
    MAPPINGS = {"+x+y": (1, 1), "+x-y": (1, -1), "-x+y": (-1, 1), "-x-y": (-1, -1)}
    sample = [w for w in wps_local if 12.0 < w[0] <= TWR_LANE_TOP_Z][::4][:20]
    votes = {}
    for name, (sx, sy) in MAPPINGS.items():
        nvote = 0
        for z, xp, yp in sample:
            hz = bracket_trace_z(TWX + sx * xp, TWY + sy * yp, dish_z + z)
            if hz is not None and abs(hz - (dish_z + z)) < 4.0:
                nvote += 1
        votes[name] = nvote
    best = max(votes, key=votes.get)
    unreal.log_warning(f"[10] 写像投票 {votes} → 採用 {best}")
    SX, SY = MAPPINGS[best]

    def to_world(xp, yp):
        return TWX + SX * xp, TWY + SY * yp

    s_start_l = wps_local[n_tongue]
    tongue = min(wps_local[:n_tongue],
                 key=lambda w: math.hypot(w[1] - s_start_l[1], w[2] - s_start_l[2]))
    tz, txp, typ = tongue
    twx, twy = to_world(txp, typ)
    ccx, ccy = to_world(meta["center"][0], meta["center"][1])
    odx, ody = twx - ccx, twy - ccy
    olen = math.hypot(odx, ody) or 1.0
    odx, ody = odx / olen, ody / olen
    ramp_len = 9.0
    pitch = math.degrees(math.atan2(tz, ramp_len))
    spawn_prim("F2_RAMP_ENTRY", CUBE,
               ((twx + odx * ramp_len * 0.5) * M2CM, (twy + ody * ramp_len * 0.5) * M2CM,
                (dish_z + tz * 0.5 - 0.15) * M2CM),
               (ramp_len * 1.15, 6.0, 0.3), mat=m_ramp,
               rot=(-pitch, math.degrees(math.atan2(ody, odx)), 0))
    tex, tey = twx, twy
    ssx, ssy = to_world(s_start_l[1], s_start_l[2])
    b_run = math.hypot(ssx - tex, ssy - tey)
    b_rise = s_start_l[0] - tz
    b_pitch = math.degrees(math.atan2(b_rise, b_run))
    spawn_prim("F2_RAMP_TERRACE", CUBE,
               ((tex + ssx) * 0.5 * M2CM, (tey + ssy) * 0.5 * M2CM,
                (dish_z + (tz + s_start_l[0]) * 0.5 - 0.15) * M2CM),
               (math.hypot(b_run, b_rise) * 1.08, 6.0, 0.3), mat=m_ramp,
               rot=(b_pitch, math.degrees(math.atan2(ssy - tey, ssx - tex)), 0))
    approach = [(0.0, twx + odx * 25.0, twy + ody * 25.0, True),
                (tz * 0.4, twx + odx * 8.0, twy + ody * 8.0, False)]
    tongue_wps = [(tz, tex, tey, False)]
    bridge_wps = [(tz + b_rise * k / 7.0, tex + (ssx - tex) * k / 7.0,
                   tey + (ssy - tey) * k / 7.0, False) for k in range(1, 7)]
    spiral_wps = [(z, *to_world(xp, yp), True) for z, xp, yp in wps_local[n_tongue:-1]
                  if z <= TWR_LANE_TOP_Z]
    all_wps = approach + tongue_wps + bridge_wps + spiral_wps
    baked = refined = 0
    for i, (z, wx, wy, do_refine) in enumerate(all_wps):
        zz = dish_z + z
        if do_refine:
            hz = bracket_trace_z(wx, wy, zz)
            if hz is not None:
                zz = hz
                refined += 1
        tp = eas.spawn_actor_from_class(unreal.TargetPoint,
                                        unreal.Vector(wx * M2CM, wy * M2CM, (zz + 1.0) * M2CM),
                                        unreal.Rotator(0, 0, 0))
        tp.set_actor_label(f"F2_TWRWP_{i:03d}")
        tp.set_editor_property("tags", [unreal.Name("XG_TWRWP"), unreal.Name(f"I_{i}")])
        baked += 1
    report["twrwp"] = baked

    # ---- ラップマーカー: 各 θ で「滑らかな帯」を探索（v3.1 / C 実走で確立） ------------
    # リム−25m の幾何オフセットは実レーンを外れうる（C = レーン外は粗い充填地形で膠着した実測）。
    # → r プロファイルを 3m 刻みで走査し、局所 z 変動 < 1.2m が 15m 以上連続する帯（= 走行レーン）
    #   のうち最も外側のものの中心を採る。見つからない θ はリム−25m にフォールバック（ログ）。
    lap_pts = []
    for k in range(LAP_N):
        th = 2 * math.pi * k / LAP_N
        prof = []
        r = 60.0
        while r <= 256.0:
            z = trace_z(r * math.cos(th), r * math.sin(th))
            prof.append((r, z))
            r += 3.0
        # 有効サンプル（道面高さ帯）だけで粗さ = 隣接差
        bands = []
        cur = []
        for i in range(1, len(prof) - 1):
            r0, z0 = prof[i]
            ok = (z0 is not None and abs(z0 - road_z) <= 14.0
                  and prof[i - 1][1] is not None and prof[i + 1][1] is not None
                  and abs(z0 - prof[i - 1][1]) < 1.2 and abs(prof[i + 1][1] - z0) < 1.2)
            if ok:
                cur.append((r0, z0))
            else:
                if len(cur) >= 5:
                    bands.append(cur)
                cur = []
        if len(cur) >= 5:
            bands.append(cur)
        if bands:
            band = bands[-1]                    # 最も外側の滑らか帯 = 周回レーン
            lr, lz = band[len(band) // 2]
            lap_pts.append((lr, lr * math.cos(th), lr * math.sin(th), lz))
        else:
            rim_r = None
            r = 256.0
            while r >= 60.0:
                z = trace_z(r * math.cos(th), r * math.sin(th))
                if z is not None and abs(z - road_z) <= 14.0:
                    rim_r = r
                    break
                r -= 4.0
            if rim_r is None:
                unreal.log_warning(f"[10] 🔴 ラップ測定: θ={math.degrees(th):.0f}° で道面なし")
                continue
            lr = max(40.0, rim_r - LAP_RIM_IN_M)
            z = trace_z(lr * math.cos(th), lr * math.sin(th))
            unreal.log_warning(f"[10] ラップ θ={math.degrees(th):.0f}°: 滑らか帯なし → リム−25m")
            lap_pts.append((lr, lr * math.cos(th), lr * math.sin(th),
                            z if z is not None else road_z))
    for i, (lr, x, y, z) in enumerate(lap_pts):
        tp = eas.spawn_actor_from_class(unreal.TargetPoint,
                                        unreal.Vector(x * M2CM, y * M2CM, (z + 1.0) * M2CM),
                                        unreal.Rotator(0, 0, 0))
        tp.set_actor_label(f"F2_LAPWP_{i:03d}")
        tp.set_editor_property("tags", [unreal.Name("XG_LAPWP"), unreal.Name(f"I_{i}")])
    report["lapwp"] = len(lap_pts)
    if lap_pts:
        rs = sorted(p[0] for p in lap_pts)
        unreal.log_warning(f"[10] ラップマーカー {len(lap_pts)}/{LAP_N} 点 "
                           f"r={rs[0]:.0f}〜{rs[-1]:.0f}m（中央 {rs[len(rs) // 2]:.0f}） "
                           f"road_z={road_z:.1f}m"
                           + ("" if len(lap_pts) >= LAP_N - 1 else " — 🔴 欠測多数・CC へ"))

    # ---- 塔アクセントライト ----------------------------------------------------------
    for i, hz_m in enumerate((20.0, 45.0, 62.0)):
        li = eas.spawn_actor_from_class(
            unreal.PointLight,
            unreal.Vector(ccx * M2CM, ccy * M2CM, (dish_z + hz_m) * M2CM), unreal.Rotator(0, 0, 0))
        li.set_actor_label(f"F2_TWR_LIGHT_{i}")
        lc = li.get_editor_property("point_light_component")
        try_props(lc, [("intensity", 9000.0),
                       ("light_color", unreal.Color(int(PURPLE[0] * 255), int(PURPLE[1] * 255),
                                                    int(PURPLE[2] * 255), 255)),
                       ("attenuation_radius", 3000.0), ("cast_shadows", False)], f"TWRL{i}")

    # ---- カウント検証 ---------------------------------------------------------------
    unreal.log_warning("=== 10 カウント検証 ===")
    ok_wp = report["twrwp"] == len(all_wps)
    ok_lap = report["lapwp"] >= LAP_N - 1
    unreal.log(f"twrwp: {report['twrwp']}/{len(all_wps)} {'OK' if ok_wp else '🔴 NG'} / "
               f"lapwp: {report['lapwp']}/{LAP_N} {'OK' if ok_lap else '🔴 NG'} / "
               f"track={TRACK_CAND} road_z={road_z:.1f}m")
    if not (ok_wp and ok_lap):
        unreal.log_error("🔴 マーカー数不一致 — CC へ")

except Exception:  # noqa: BLE001
    build_error = traceback.format_exc()
    unreal.log_error("🔴 構築中に例外（保存は実行される）:\n" + build_error)
finally:
    les.save_current_level()
    if build_error:
        unreal.log_error("=== 10_build_f2 v3 END（🔴 例外あり — トレースバックを CC へ） ===")
    else:
        unreal.log_warning("=== 10_build_f2 v3 END（正常終了・保存済み） ===")
        unreal.log("次: ready --field f2 --skip-content --lookdev --lap-bot --spawn-ring <ラップ中央r>")
