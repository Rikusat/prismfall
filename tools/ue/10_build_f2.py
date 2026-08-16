"""
10_build_f2.py — F-2 サーキット XGear_F2 の構築 v1（docs/25 / UE エディタで実行・冪等）

v1 = **テストベッド**: TRK_CIRCUIT_01（Text-to-3D 走行面）が届くまでは
  ①プロシージャル平面（500m・完全フラット・XG_DECK）を走行面の代役にし、
  ②TWR_SPIRAL_01（受領済み塔）を配置して **登坂実証**（docs/25 §6e）を先に済ませる。
走行面 glb 到着時は ①を差し替えるだけ（分離原則 = docs/25 §0 の保険そのもの）。

配置の自己検証: glb→UE の軸写像を仮定しない。検品モジュール（tools/check_tower_glb.py）の
ウェイポイントを 4 通りの写像で実トレースし、**多数決で当たった写像を採用**してマーカーを焼く。
🔴 前提: cpp_src F-2 対応（APMode 3 / XGear_F2 ゲート）ビルド済み / TWR_SPIRAL_01_ai.glb あり。
"""

import math
import os
import sys
import traceback

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
sys.path.insert(0, os.path.join(REPO, "tools"))
import check_tower_glb as twr                             # noqa: E402  検品 = 単一実装を共用

LEVEL = "/Game/XGear/Maps/XGear_F2"
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
F2_DIR = "/Game/XGear/F2"
MAT_DIR = "/Game/XGear/Materials"
AI_ROOT = "/Game/XGear/AI"
GM_CLASS = "/Script/XGear5.XGearF1GameMode"               # セッション/スポーンリング/ロースターを流用
M2CM = 100.0

TWR_GLB = os.path.join(REPO, "assets", "ai_processed", "TWR_SPIRAL_01_ai.glb")
TWR_S = 100.0                                             # 【暫定裁定】docs/25 §6b（レーン p25 ≥ 5.06m）
TWR_POS_M = (120.0, 0.0)                                  # テストベッド位置（スポーンリング r=90 の外）
PLANE_M = 500.0                                           # 代役走行面（完全フラット）
SKY = dict(sun_intensity=2.4, sun_color=(0.78, 0.70, 1.00), sun_pitch=-18.0, sun_yaw=40.0,
           skylight_intensity=0.8, fog_density=0.011, fog_color=(0.10, 0.06, 0.24),
           fog_height_falloff=0.22, exposure_ev=1.0, bloom=1.5,
           exposure_ev_physical_fallback=10.5)            # F-1.5 100点検収の SKY v4 を継承
PURPLE = (0.55, 0.20, 1.00)                               # 塔アクセント（機体ライト方針の紫）

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning("=== 10_build_f2 v1 START（テストベッド + 塔登坂実証 / docs/25） ===")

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

    # ---- 検品モジュールからウェイポイント（glb ローカル planar m / z = 接地基準 m） ----
    wps_local, meta = twr.waypoints_for_build(TWR_GLB, TWR_S)
    assert wps_local, "検品モジュールがウェイポイントを返さない（glb を確認）"
    unreal.log(f"[10] 検品: 塔高 {meta['height']:.1f}m 頂上 {meta['top_disc_h']:.1f}m "
               f"WP {len(wps_local)} 点 chains={meta['chains']}")

    # ---- インポート（07 の流儀: Nanite 無効 = complex トレース / 4K クランプ） ----------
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
    # 機体（PRISM）はロースター先頭 = ソフトロード規約パス。無ければ既存 6 機で回る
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

    # M_XG_Glow（軌跡/破砕/機体ライトの前提材。07 と同一定義 = 冪等）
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

    m_track = make_simple_mat("M_F2_TrackTest", (0.008, 0.008, 0.011), 0.10, metal=0.6)
    m_ramp = make_simple_mat("M_F2_Ramp", (0.02, 0.02, 0.03), 0.3,
                             emis_rgb=PURPLE, emis_k=1.2)

    CUBE = eal.load_asset("/Engine/BasicShapes/Cube")

    def spawn_prim(label, mesh, loc, scale, mat=None, hidden=False, tags=None, rot=None):
        # rot = (pitch, yaw, roll)。⚠ unreal.Rotator の位置引数順は (roll, pitch, yaw) で
        # 直感と食い違う既知罠 → キーワード引数で明示する（傾斜スロープで顕在化する）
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

    # ---- ①代役走行面（完全フラット・上面 z=0・XG_DECK） ------------------------------
    spawn_prim("F2_TRACK_TEST", CUBE, (0, 0, -0.30 * M2CM), (PLANE_M, PLANE_M, 0.6),
               mat=m_track, tags=["XG_DECK"])
    unreal.log(f"✅ 代役走行面 {PLANE_M:.0f}m 平面（完全フラット / XG_DECK / TRK_CIRCUIT_01 到着で差し替え）")

    # ---- ②塔配置（bbox 底 = z0） -----------------------------------------------------
    twr_z_cm = -meta["lo_h"] * TWR_S * M2CM     # glb 底(lo_h<0) を接地
    ta = eas.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(TWR_POS_M[0] * M2CM, TWR_POS_M[1] * M2CM, twr_z_cm),
        unreal.Rotator(0, 0, 0))
    ta.set_actor_label("F2_TWR_SPIRAL_01")
    ta.static_mesh_component.set_static_mesh(twr_mesh)
    ta.set_actor_scale3d(unreal.Vector(TWR_S, TWR_S, TWR_S))
    ta.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    unreal.log(f"✅ TWR_SPIRAL_01 配置 ({TWR_POS_M[0]:.0f}, {TWR_POS_M[1]:.0f})m "
               f"S={TWR_S:.0f}（高さ {meta['height']:.0f}m / 頂上 {meta['top_disc_h']:.0f}m）")

    # ---- 空・光（SKY v4 = F-1.5 100点検収の継承） -------------------------------------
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

    # ---- GameMode / PlayerStart -----------------------------------------------------
    gm_cls = unreal.load_class(None, GM_CLASS)
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src F-2 対応をビルドしてから実行"
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    if starts:
        starts[0].set_actor_location(unreal.Vector(0, -90 * M2CM, 150), False, False)
        starts[0].set_actor_rotation(unreal.Rotator(0, 90, 0), False)
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, -90 * M2CM, 150),
                                   unreal.Rotator(0, 90, 0))

    # ---- 不可視壁 -------------------------------------------------------------------
    half = PLANE_M / 2.0 * M2CM
    for label, loc, scale in [
        ("F2_Wall_N", (0,  half, 1000), (PLANE_M + 2, 1.0, 20.0)),
        ("F2_Wall_S", (0, -half, 1000), (PLANE_M + 2, 1.0, 20.0)),
        ("F2_Wall_E", ( half, 0, 1000), (1.0, PLANE_M + 2, 20.0)),
        ("F2_Wall_W", (-half, 0, 1000), (1.0, PLANE_M + 2, 20.0)),
    ]:
        spawn_prim(label, CUBE, loc, scale, hidden=True, tags=["XG_WALL"])

    # 🔴 罠（v9 実測）: 同一実行内スポーンのアクタは物理未成立でトレース全滅
    # → 保存 → 再ロードしてから写像判定・マーカー焼き・接地系を実行する
    les.save_current_level()
    les.load_level(LEVEL)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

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

    def bracket_trace_z(x_m, y_m, z_m, half_win_m=8.0):
        """期待高さ ±8m の短いトレース（上巻きの影に入らない = docs/25 §6e）"""
        sv = unreal.Vector(x_m * M2CM, y_m * M2CM, (z_m + half_win_m) * M2CM)
        ev2 = unreal.Vector(x_m * M2CM, y_m * M2CM, (z_m - half_win_m) * M2CM)
        hit = unreal.SystemLibrary.line_trace_single(
            world, sv, ev2, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [],
            unreal.DrawDebugTrace.NONE, True)
        if hit:
            z = _hit_z(hit)
            if z is not None:
                return z / M2CM
        return None

    z_deck = bracket_trace_z(0, -60, 0, 5)
    unreal.log_warning(f"[10] 再ロード後トレース: 平面 (0,-60) → "
                       f"{'%.2fm' % z_deck if z_deck is not None else 'miss（コリジョン不成立 — CC へ）'}")

    # ---- 写像の自己検証（4 通り × 高所 WP サンプル 20 点の多数決） --------------------
    #     glb planar (x_p, y_p) → UE world への符号写像を実トレースで決める（仮定しない）
    MAPPINGS = {"+x+y": (1, 1), "+x-y": (1, -1), "-x+y": (-1, 1), "-x-y": (-1, -1)}
    sample = [w for w in wps_local if w[0] > 12.0][::4][:20]   # 基壇帯を避けた高所から等間引き
    votes = {}
    for name, (sx, sy) in MAPPINGS.items():
        n = 0
        for z, xp, yp in sample:
            wx, wy = TWR_POS_M[0] + sx * xp, TWR_POS_M[1] + sy * yp
            hz = bracket_trace_z(wx, wy, z)
            if hz is not None and abs(hz - z) < 4.0:
                n += 1
        votes[name] = n
    best = max(votes, key=votes.get)
    unreal.log_warning(f"[10] 写像投票 {votes} → 採用 {best}"
                       + ("" if votes[best] >= len(sample) * 0.6 else
                          "（🔴 過半に届かず — レーン検出とズレの可能性・CC へ）"))
    SX, SY = MAPPINGS[best]

    def to_world(xp, yp):
        return TWR_POS_M[0] + SX * xp, TWR_POS_M[1] + SY * yp

    # ---- 接続スロープ（docs/25 §6c: 原本無加工 = 別メッシュで段差吸収） ----------------
    # プローブ第3ラン実測: 舌部 4 点（θ ビンクラスタ）は互いに走行連続でない → 巡回させず、
    # **橋の起点になる 1 点（螺旋開始に最も近い舌部点）だけ**を経由する
    n_tongue = 4 if len(wps_local) > 8 else 1
    s_start_l = wps_local[n_tongue]           # 本螺旋の開始点（glb ローカル）
    tongue = min(wps_local[:n_tongue],
                 key=lambda w: math.hypot(w[1] - s_start_l[1], w[2] - s_start_l[2]))
    tz, txp, typ = tongue
    twx, twy = to_world(txp, typ)
    ccx, ccy = to_world(meta["center"][0], meta["center"][1])
    odx, ody = twx - ccx, twy - ccy
    olen = math.hypot(odx, ody) or 1.0
    odx, ody = odx / olen, ody / olen         # 塔軸 → 舌部の外向き単位ベクトル
    ramp_len, ramp_w = 9.0, 6.0
    pitch = math.degrees(math.atan2(tz, ramp_len))
    rcx, rcy = twx + odx * ramp_len * 0.5, twy + ody * ramp_len * 0.5
    yaw = math.degrees(math.atan2(ody, odx))
    # +X(外向き) 側が接地・舌部側が高い = nose down（UE pitch は +で機首上げ → 負値）
    spawn_prim("F2_RAMP_ENTRY", CUBE, (rcx * M2CM, rcy * M2CM, (tz * 0.5 - 0.15) * M2CM),
               (ramp_len / 1.0 * 1.15, ramp_w, 0.3), mat=m_ramp,
               rot=(-pitch, yaw, 0))
    unreal.log(f"✅ 接続スロープ ({rcx:.1f}, {rcy:.1f}) yaw={yaw:.0f}° pitch={pitch:.1f}° "
               f"（舌部 z={tz:.1f}m へ / 別メッシュ = 検品規律維持）")

    # ---- 第2接続スロープ: 舌部 → 螺旋開始（基壇テラス帯 1.6→8.9m の吸収） --------------
    # プローブ第2ラン実測: 検品のプラトー除外でこの区間の WP が欠落し、直線ショートカットが
    # テラス竪壁（riser ~1.04m > 走行可能勾配の持ち上げ上限）に刺さる → 橋で吸収（docs/25 §6c）
    s_start = s_start_l
    t_end = tongue
    tex, tey = twx, twy
    ssx, ssy = to_world(s_start[1], s_start[2])
    b_run = math.hypot(ssx - tex, ssy - tey)
    b_rise = s_start[0] - t_end[0]
    b_pitch = math.degrees(math.atan2(b_rise, b_run))
    b_len = math.hypot(b_run, b_rise)
    b_yaw = math.degrees(math.atan2(ssy - tey, ssx - tex))   # +X = 高い側（螺旋開始）へ
    spawn_prim("F2_RAMP_TERRACE", CUBE,
               ((tex + ssx) * 0.5 * M2CM, (tey + ssy) * 0.5 * M2CM,
                ((t_end[0] + s_start[0]) * 0.5 - 0.15) * M2CM),
               (b_len / 1.0 * 1.08, 6.0, 0.3), mat=m_ramp, rot=(b_pitch, b_yaw, 0))
    unreal.log(f"✅ 第2スロープ（テラス帯の橋）: 舌部 z={t_end[0]:.1f} → 螺旋 z={s_start[0]:.1f} "
               f"run={b_run:.1f}m pitch={b_pitch:.1f}°（走行可能 ≤35° 内 / 別メッシュ = 検品規律維持）")

    # ---- 登坂マーカー（XG_TWRWP + I_n。C++ APMode 3 が追従） --------------------------
    #     進入補助 2 点 + 舌部 + 橋の補間 6 点（トレース補正なし = 橋は同一実行内で物理未成立）+
    #     本螺旋 + 頂上。橋区間以外は実トレースで高さ補正（±8m ブラケット）
    # 第3スロープ: 螺旋終端（実測 74.5m）→ 頂上円盤（76.2m）の最終段差も橋で吸収
    last_sp = wps_local[-2]                    # 螺旋レーンの最終点（[-1] は頂上中心）
    lex, ley = to_world(last_sp[1], last_sp[2])
    cdx, cdy = ccx - lex, ccy - ley
    cln = math.hypot(cdx, cdy) or 1.0
    cdx, cdy = cdx / cln, cdy / cln            # レーン終端 → 塔中心の単位ベクトル
    top_h = meta["top_disc_h"]
    r3_run = 9.0
    r3_pitch = math.degrees(math.atan2(top_h + 0.3 - last_sp[0], r3_run))
    r3_yaw = math.degrees(math.atan2(cdy, cdx))
    spawn_prim("F2_RAMP_TOP", CUBE,
               ((lex + cdx * r3_run * 0.5) * M2CM, (ley + cdy * r3_run * 0.5) * M2CM,
                ((last_sp[0] + top_h + 0.3) * 0.5 - 0.15) * M2CM),
               (r3_run * 1.15, 6.0, 0.3), mat=m_ramp, rot=(r3_pitch, r3_yaw, 0))
    unreal.log(f"✅ 第3スロープ（頂上段差）: 螺旋終端 z={last_sp[0]:.1f} → 円盤 z={top_h:.1f} "
               f"pitch={r3_pitch:.1f}°")

    # ----【暫定裁定 F2-5】外付け螺旋ランプ: 開空レーン終端（z≈58）→ 開空最終点（z≈73.5） ----
    # ヘッドルーム実測（オフライン down-face 解析）: 原本レーンの z 62〜72 は天蓋下 0.3〜0.7m の
    # 溝 = どのスケールでも機体侵入不能（装飾チャネル）。z 73.5/74.5 の終端 2 点だけ開空。
    # → Ric 指示 b「段差は別メッシュのスロープで吸収」の一般化として、リブの外側を巻く
    #   外付け螺旋ランプ 1 本で開空終端へ接続する（原本無加工・撤去可能な独立メッシュ群）。
    HELIX_Z0 = 58.0
    lane_open = [w for w in wps_local[n_tongue:-1] if w[0] <= HELIX_Z0]
    open_top = [w for w in wps_local[n_tongue:-1] if w[0] > 72.5]
    hx_start = lane_open[-1]
    hx_end = open_top[0] if open_top else wps_local[-2]
    hsx, hsy = to_world(hx_start[1], hx_start[2])
    hex_, hey = to_world(hx_end[1], hx_end[2])
    th0 = math.atan2(hsy - ccy, hsx - ccx)
    th1 = math.atan2(hey - ccy, hex_ - ccx)
    r0 = math.hypot(hsx - ccx, hsy - ccy)
    r1 = math.hypot(hex_ - ccx, hey - ccy)
    dth = (th1 - th0 + math.pi) % (2 * math.pi) - math.pi
    rise_h = hx_end[0] - hx_start[0]
    # 弧長が足りず急勾配になるなら 1 周足して緩める（目標勾配 ≤ 0.25）
    while abs(dth) * max((r0 + r1) * 0.5, 1.0) < rise_h / 0.25:
        dth += 2 * math.pi if dth >= 0 else -2 * math.pi
    arc_len = abs(dth) * (r0 + r1) * 0.5
    n_seg = max(8, int(arc_len / 4.5))
    hx_pts = []
    for k in range(n_seg + 1):
        t = k / n_seg
        r = (1 - t) * r0 + t * r1 + 2.5 * math.sin(math.pi * t)   # リブ帯の外へ膨らむ
        th = th0 + dth * t
        hx_pts.append((hx_start[0] + rise_h * t,
                       ccx + r * math.cos(th), ccy + r * math.sin(th)))
    n_hx = 0
    for a, b in zip(hx_pts, hx_pts[1:]):
        run = math.hypot(b[1] - a[1], b[2] - a[2])
        ln3 = math.hypot(run, b[0] - a[0])
        pw = math.degrees(math.atan2(b[0] - a[0], run))
        yw = math.degrees(math.atan2(b[2] - a[2], b[1] - a[1]))
        spawn_prim(f"F2_HELIX_{n_hx:02d}", CUBE,
                   ((a[1] + b[1]) * 0.5 * M2CM, (a[2] + b[2]) * 0.5 * M2CM,
                    ((a[0] + b[0]) * 0.5 - 0.15) * M2CM),
                   (ln3 / 1.0 * 1.25, 6.0, 0.3), mat=m_ramp, rot=(pw, yw, 0))
        n_hx += 1
    unreal.log_warning(f"[10] 外付け螺旋ランプ {n_hx} 分節（z {hx_start[0]:.1f}→{hx_end[0]:.1f} / "
                       f"弧 {arc_len:.0f}m / 勾配 {rise_h / max(arc_len, 1):.2f} / F2-5）")

    # （自動ブリッジは撤去 — 第6〜10ラン比較で「wedge 群が挟み込みポケットを作り
    #   wp46/wp59 スタックの原因になっていた」ことが確定。開空レーン z≤58 は
    #   前方プローブ + 実レーンのみで無停止通過できる = 第6ランで実証済み）

    approach = [(0.0, twx + odx * 25.0, twy + ody * 25.0, True),
                (tz * 0.4, twx + odx * 8.0, twy + ody * 8.0, True)]
    tongue_wps = [(t_end[0], tex, tey, False)]   # 橋起点の 1 点のみ（舌部巡回はしない）
    bridge_wps = [(t_end[0] + b_rise * k / 7.0, tex + (ssx - tex) * k / 7.0,
                   tey + (ssy - tey) * k / 7.0, False) for k in range(1, 7)]
    spiral_wps = [(z, *to_world(xp, yp), True) for z, xp, yp in wps_local[n_tongue:-1]
                  if z <= HELIX_Z0]
    helix_wps = [(z, x, y, False) for z, x, y in hx_pts[1:]]     # ランプ上 = 解析 z のまま
    tail_wps = [(z, *to_world(xp, yp), True) for z, xp, yp in wps_local[n_tongue:-1]
                if z > 72.5 and (z, xp, yp) != hx_end]
    ramp3_wps = [(last_sp[0] + (top_h + 0.3 - last_sp[0]) * k / 3.0,
                  lex + cdx * r3_run * k / 3.0, ley + cdy * r3_run * k / 3.0, False)
                 for k in range(1, 3)]
    top_wp = [(wps_local[-1][0], *to_world(wps_local[-1][1], wps_local[-1][2]), True)]
    all_wps = approach + tongue_wps + bridge_wps + spiral_wps + helix_wps \
        + tail_wps + ramp3_wps + top_wp
    baked, refined = 0, 0
    for i, (z, wx, wy, do_refine) in enumerate(all_wps):
        if do_refine:
            hz = bracket_trace_z(wx, wy, z)
            if hz is not None:
                z = hz
                refined += 1
        tp = eas.spawn_actor_from_class(unreal.TargetPoint,
                                        unreal.Vector(wx * M2CM, wy * M2CM, (z + 1.0) * M2CM),
                                        unreal.Rotator(0, 0, 0))
        tp.set_actor_label(f"F2_TWRWP_{i:03d}")
        tp.set_editor_property("tags", [unreal.Name("XG_TWRWP"), unreal.Name(f"I_{i}")])
        baked += 1
    report["twrwp"] = baked
    report["twrwp_refined"] = refined
    unreal.log_warning(f"[10] 登坂マーカー {baked} 点（トレース補正 {refined} / 橋補間 {len(bridge_wps)}"
                       + ("" if refined >= (baked - len(bridge_wps)) * 0.7
                          else " — 🔴 補正率 7 割未満・CC へ") + "）")

    # ---- 塔アクセントライト（機体ライト方針の紫 = 発光 ch 無し glb の映え） ------------
    for i, hz_m in enumerate((20.0, 45.0, 70.0)):
        li = eas.spawn_actor_from_class(
            unreal.PointLight,
            unreal.Vector(ccx * M2CM, ccy * M2CM, hz_m * M2CM), unreal.Rotator(0, 0, 0))
        li.set_actor_label(f"F2_TWR_LIGHT_{i}")
        lc = li.get_editor_property("point_light_component")
        try_props(lc, [("intensity", 9000.0),
                       ("light_color", unreal.Color(int(PURPLE[0] * 255), int(PURPLE[1] * 255),
                                                    int(PURPLE[2] * 255), 255)),
                       ("attenuation_radius", 3000.0), ("cast_shadows", False)], f"TWRL{i}")
    li = eas.spawn_actor_from_class(
        unreal.PointLight,
        unreal.Vector(ccx * M2CM, ccy * M2CM, (meta["top_disc_h"] + 6.0) * M2CM),
        unreal.Rotator(0, 0, 0))
    li.set_actor_label("F2_TWR_LIGHT_TOP")
    lc = li.get_editor_property("point_light_component")
    try_props(lc, [("intensity", 14000.0),
                   ("light_color", unreal.Color(int(PURPLE[0] * 255), int(PURPLE[1] * 255),
                                                int(PURPLE[2] * 255), 255)),
                   ("attenuation_radius", 5000.0), ("cast_shadows", False)], "TWRLTOP")

    # ---- カウント検証 ---------------------------------------------------------------
    unreal.log_warning("=== 10 カウント検証 ===")
    # 期待数は経路組み立ての合計と一致すること（bake ループの取りこぼし検知）
    n_wp_expect = len(all_wps)
    ok = report["twrwp"] == n_wp_expect
    unreal.log(f"twrwp: {report['twrwp']}/{n_wp_expect} {'OK' if ok else '🔴 NG'} / "
               f"トレース補正 {report['twrwp_refined']} / 写像 {best} {votes[best]}/{len(sample)}")
    if not ok:
        unreal.log_error("🔴 マーカー数不一致 — CC へ")

except Exception:  # noqa: BLE001
    build_error = traceback.format_exc()
    unreal.log_error("🔴 構築中に例外（保存は実行される）:\n" + build_error)
finally:
    les.save_current_level()
    if build_error:
        unreal.log_error("=== 10_build_f2 v1 END（🔴 例外あり — トレースバックを CC へ） ===")
    else:
        unreal.log_warning("=== 10_build_f2 v1 END（正常終了・保存済み） ===")
        unreal.log("次: ready --field f2 --lookdev --tower-bot で登坂実証（[TOWERBOT] ログ + スクショ）")
