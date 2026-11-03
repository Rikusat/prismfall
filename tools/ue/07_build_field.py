"""
07_build_field.py — F-1 ソロフィールド XGear_F1 の構築 v3（docs/23 / UE エディタで実行・冪等）

🔴 前提: cpp_src **v9.0 以降** ビルド済み / 02 で Guardian・PE インポート済み /
       tools/f1_slots.py v2 実行済み（manifest 2.0.0）/ assets/field/field.glb・assets/crystals/ai3d/cry1.glb あり。

v3（v9 フィールド刷新 = docs/23）:
  ①フィールド = **field.glb**（円形多重リングアリーナ・直径 420m =【暫定裁定 V9-1】scale 428.57）
  ②接地 = **エディタ内ライントレース**（旧 ground_m 解析ミラーは地形削除に伴い廃止）
  ③スロット = CRY_LANDMARK のみ（cry1.glb ×6 = 中央祭壇 48m / 巣 30m×3 / 中立 20m×2）
  ④グラウンディング（docs/23 §5）= 接地トレース + 埋め込み 0.15m + コンタクトシャドウ
  ⑤ゾーン色ポイントライト（巣）/ 境界ポスト・PE・クリスタル・壁・GameMode は従来を新地形へ再マップ

🔴 v197 §1b（Ric 裁定「完全に坂を無くし、完全に平坦に。外形は変えない」）:
  建材を **平坦版 assets/ai_processed/field/field_f1_flat.glb**（tools/f1_flatten_field.py の出力・走行面 = z 0・
  XY と索引はバイト同一・壁と尖塔は残る）に切り替えた。原本 assets/quarantine/field_f1_bozu/field.glb は消さない。
  戻す = 環境変数 XG_F1_FIELD=orig で原本から構築（一方向工程の逆は「原本で建て直す」）。
  🔴 平坦版が無ければ**止まる**（黙って原本へ落ちない = docs/13 §16.5。ready --field f1 が先に生成する）。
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
MOB_CLASS = "/Script/XGear5.XGearMob"
PICKUP_CLASS = "/Script/XGear5.XGearPickup"
M2CM = 100.0

# ---- CFG（XGearTuning.h F1 節 / docs/16・23 と同値を保つ） --------------------------
FIELD_M = 420.0
WALL_H_M = 20.0
JR_RADIUS = 70.0
JR_CENTER_DIST = 120.0
JR = [("A", 90.0, "SEN_CRUSHER_WARDEN"), ("B", 210.0, "SEN_CORE_KEEPER"), ("C", 330.0, "SEN_VOID_LANCER")]
# 【暫定裁定 V9-1 改】420m = **プレイアブル円盤（デッキ）の直径**基準。
# 実測: デッキ円は raw 短軸 0.77m に内接（長軸 0.98m はスポーク橋込み）→ scale = 420/0.77 ≈ 545.5。
# footprint = 420 × 534m（橋は不可視壁 ±210m の外へ続く = 演出）・全高 ≈ 120m（リム塔 = 超構造物帯）。
FIELD_GLB_RAW_M = 0.77
FIELD_SCALE = FIELD_M / FIELD_GLB_RAW_M            # ≈ 545.5（アクタ uniform scale）
CRY_GLB_RAW_H_M = 0.73                             # cry1.glb の raw 高さ（実測）
CRY_GLB_LO_Z_M = -0.365                            # 同 中心→底
EMBED_M = 0.15                                     # グラウンディング: 設置物の埋め込み（docs/23 §5-1）
# 空・光 v4（v9.1 床可読性 = Ric 録画 + 設計ディレクター映像所見: プレイ視点で床が薄紫一色に白飛び）
# 白味の主因 = 霧のインスキャッタ加算（薄紫）+ 太陽/空の面照度。→ 霧を暗く薄く・光を絞り、
# 「暗い床 + 光の粒（GroundDots）+ 反射」の三層で v8 検収時の画へ戻す（before/after = lookdev）。
# EV1.0 / bloom / EV0 基準（v7.1 不具合14 の骨格）は不変。
SKY = dict(sun_intensity=2.4, sun_color=(0.78, 0.70, 1.00), sun_pitch=-18.0, sun_yaw=40.0,
           skylight_intensity=0.8, fog_density=0.011, fog_color=(0.10, 0.06, 0.24),
           fog_height_falloff=0.22, exposure_ev=1.0, bloom=1.5,
           exposure_ev_physical_fallback=10.5)
GUARD_PATROL_R, GUARD_AGGRO_R = 30.0, 45.0
BOUNDARY_POSTS = 48
ZONE_HUE = {"A": (1.0, 0.55, 0.10), "B": (0.10, 0.80, 1.0),
            "C": (1.0, 0.15, 0.70), "NEUTRAL": (0.45, 0.20, 0.95)}
PE_TIER = {"MON_CRYSTAL_SPIDER": (150.0, 1, 0.5), "MON_SHARD_GOLEM": (250.0, 2, 0.6),
           "MON_SHIELD_CRAB": (350.0, 3, 0.7), "MON_PRISM_SENTRY": (350.0, 3, 0.7),
           "MON_CRYSTAL_BEHEMOTH": (500.0, 4, 0.8), "MON_CRUSHER_TITAN": (800.0, 6, 0.9)}
PE_PLACEMENT = [
    ("nest", "MON_CRUSHER_TITAN", 1),
    ("inner", "MON_CRYSTAL_BEHEMOTH", 1), ("inner", "MON_SHIELD_CRAB", 1), ("inner", "MON_PRISM_SENTRY", 1),
    ("outer", "MON_SHARD_GOLEM", 2), ("outer", "MON_CRYSTAL_SPIDER", 2),
]
PE_NEUTRAL = [("MON_CRYSTAL_SPIDER", 3)]
CRY = {"nest": 6, "inner": 8, "outer": 8, "neutral": 10}

CENTERS = {z: (JR_CENTER_DIST * math.cos(math.radians(a)),
               JR_CENTER_DIST * math.sin(math.radians(a))) for z, a, _ in JR}

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning("=== 07_build_field v3 START（field.glb / docs/23） ===")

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
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

    # ---- アセットインポート（field / cry1。冪等 = 既存があれば再利用） ----------------
    def import_glb(src_path, want_token, dest=F1_DIR, nanite_off=True, exact_name=None):
        # 🔴 v197: exact_name = アセット名の完全一致で既存を探す（"FIELD" が field_f1_flat にも当たるのを防ぐ）
        def _match(p):
            if exact_name is not None:
                return p.rsplit("/", 1)[-1].split(".")[-1].upper() == exact_name.upper()
            return want_token in p.upper()
        existing = [p for p in (eal.list_assets(dest, recursive=True) or [])
                    if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh"
                    and _match(p)]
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
                        and _match(p)]
        assert existing, f"{want_token} StaticMesh のインポートに失敗"
        unreal.log(f"[07] {want_token}: 使うメッシュ = {existing[0]}")
        m = eal.load_asset(existing[0])
        # 🔴 罠（v9 実測）: UE5.7 は高ポリ glb を **自動で Nanite 化**し、complex トレースが
        # 一切当たらなくなる（配置・接地・移動 GroundZ 全滅）。トレース対象は無効化する
        #（機体メッシュ等トレース非対象は nanite_off=False で Nanite のまま = 描画効率優先）。
        try:
            ns = m.get_editor_property("nanite_settings")
            if nanite_off and ns.get_editor_property("enabled"):
                ns.set_editor_property("enabled", False)
                unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) \
                    .set_nanite_settings(m, ns, True)
                unreal.log_warning(f"{want_token}: 自動 Nanite を無効化（complex トレース優先 = docs/23 §6）")
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"🔴 {want_token} Nanite 設定失敗: {e!r}")
        # 不具合11 の流儀: 移動トレース（GroundZ）と接地を complex-as-simple で統一
        try:
            bs = m.get_editor_property("body_setup")
            bs.set_editor_property("collision_trace_flag",
                                   unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"🔴 {want_token} コリジョン設定失敗: {e!r}")
        eal.save_loaded_asset(m)
        # v9 質感: 8K テクスチャはストリーミング枯渇で遠景が白茶ける（必須メモリ 4.5GB 実測）
        # → 4K にクランプ（見た目の劣化は遠景では不可視・プールに収まり常時解像）
        try:
            for tp in (eal.list_assets(F1_DIR, recursive=True) or []):
                tad = eal.find_asset_data(tp)
                if tad.asset_class_path.asset_name == "Texture2D" and want_token in tp.upper():
                    t = eal.load_asset(tp)
                    if t.get_editor_property("max_texture_size") != 4096:
                        t.set_editor_property("max_texture_size", 4096)
                        eal.save_loaded_asset(t)
                        unreal.log_warning(f"{want_token}: テクスチャ 4K クランプ {tp}")
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"{want_token} テクスチャクランプ失敗: {e!r}")
        return m

    # 🔴 v50.1 不具合57: field.glb はボツ判定済み → assets/quarantine/field_f1_bozu/ へ隔離。
    #   本スクリプトは考古用（--field f1 明示時のみ）。正典 = 10_build_f2（XGear_F2）。
    # ══════ 🔴 v197 §1b: 建材 = 平坦版（走行面 z 0）。原本は消さない / 無ければ止まる ══════
    _orig_glb = os.path.join(REPO, "assets", "quarantine", "field_f1_bozu", "field.glb")
    _flat_glb = os.path.join(REPO, "assets", "ai_processed", "field", "field_f1_flat.glb")
    if os.environ.get("XG_F1_FIELD", "flat") == "orig":
        unreal.log_warning("🔴 XG_F1_FIELD=orig: 平坦化**前**の原本 field.glb で構築する（v197 以前の地形へ戻す経路）")
        field_mesh = import_glb(_orig_glb, "FIELD", exact_name="field")
        field_src = "orig(field.glb)"
    else:
        assert os.path.exists(_flat_glb), (
            f"🔴 平坦版が無い: {_flat_glb} → `py -3 tools/f1_flatten_field.py` を先に実行"
            "（ready --field f1 は自動で回す / 原本へ黙って落ちない）")
        field_mesh = import_glb(_flat_glb, "FIELD_F1_FLAT", exact_name="field_f1_flat")
        field_src = "flat(field_f1_flat.glb / v197 §1b)"
    unreal.log_warning(f"[07] F1_TERRAIN の建材 = {field_src}")
    cry_mesh = import_glb(os.path.join(REPO, "assets", "crystals", "ai3d", "cry1.glb"), "CRY")
    # v9.2 新機体 GM_PRISM_01（【暫定裁定】発光設計の基準機。Pawn の soft-load 規約パスへ。
    # トレース非対象 = Nanite 維持で描画効率優先。conform 係数は C++ GearMeshScaleMul）
    prism_glb = os.path.join(REPO, "assets", "ai_processed", "GM_PRISM_01_ai.glb")
    if os.path.exists(prism_glb):
        import_glb(prism_glb, "GM_PRISM_01", dest=f"{AI_ROOT}/GM_PRISM_01", nanite_off=False)
        unreal.log("✅ GM_PRISM_01 インポート（ロースター先頭・機体ライト基準機）")
    else:
        unreal.log_warning("GM_PRISM_01_ai.glb 不在 — ロースターは既存 6 機で回る（fallback）")

    # ---- 接地ライントレース（先に定義 = デッキ整地プローブでも使う） -------------------
    # ⚠ HitResult の Python アクセサは版差がある（get_editor_property が通らない実測）→ 多段フォールバック
    def _hit_z(hit):
        try:
            return float(hit.get_editor_property("impact_point").z)
        except Exception:  # noqa: BLE001
            pass
        try:
            vecs = [v for v in hit.to_tuple() if hasattr(v, "z") and hasattr(v, "x")]
            if vecs:  # (…, location, impact_point, normal, …) → 2つ目 = impact_point
                return float(vecs[1].z if len(vecs) > 1 else vecs[0].z)
        except Exception:  # noqa: BLE001
            pass
        return None

    def ground_z_cm(x_m, y_m, default_cm=3000.0):
        s = unreal.Vector(x_m * M2CM, y_m * M2CM, 30000.0)
        e = unreal.Vector(x_m * M2CM, y_m * M2CM, -30000.0)
        hit = unreal.SystemLibrary.line_trace_single(
            world, s, e, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [],
            unreal.DrawDebugTrace.NONE, True)
        if hit:
            z = _hit_z(hit)
            if z is not None:
                return z
        return default_cm

    # ---- フィールド配置（V9-1 改: デッキ円 420m / デッキ面 = z0） ----------------------
    # デッキ面はオフライン頂点実測で **glb 中心（raw y≈0.003）** と確定（scratch deck_measure）
    # → アクタを z=0 に置くだけでデッキ ≈ z0。ランタイム接地系（ホバー 10m・Mob 8m トレース）と整合。
    fa = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    fa.set_actor_label("F1_TERRAIN")        # ラベルは互換のため踏襲（実体 = field.glb / v197 以降は平坦版）
    fa.static_mesh_component.set_static_mesh(field_mesh)
    fa.set_actor_scale3d(unreal.Vector(FIELD_SCALE, FIELD_SCALE, FIELD_SCALE))
    fa.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    # v9.2 不具合18-2: デッキ面の明示タグ（SnapToGroundTop はこのタグの面にのみスナップ）
    fa.set_editor_property("tags", [unreal.Name("XG_DECK")])
    unreal.log(f"✅ field.glb 配置 scale={FIELD_SCALE:.1f}（デッキ円 {FIELD_M:.0f}m / デッキ面 z≈0 / "
               f"tris≈1.84M・Nanite 無し = 完全コリジョン優先）")

    # 🔴 罠（v9 実測）: **同一実行内でスポーンした直後のアクタにはエディタ物理がまだ載らず、
    # ライントレースが全滅する**（保存→再ロード後は当たる）。ここで一度 保存 → 再ロードして
    # 以後の配置トレースを成立させる（92_fix 検証で確立したパターン）。
    les.save_current_level()
    les.load_level(LEVEL)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    z_check = ground_z_cm(60, 0, None)
    unreal.log_warning(f"[07] 再ロード後の検証トレース (60,0)m → "
                       f"{f'{z_check:.0f}cm' if z_check is not None else 'miss'}"
                       + ("" if z_check is not None else "（コリジョン不成立 — CC へ）"))

    # グラウンディング（docs/23 §5-4）: field 材の roughness を鏡面帯へ（名前が版で違うので試行）
    try:
        mats = field_mesh.get_editor_property("static_materials")
        if mats:
            mi = mats[0].get_editor_property("material_interface")
            done = False
            if isinstance(mi, unreal.MaterialInstanceConstant):
                for pname in ("roughnessFactor", "Roughness Factor", "roughness", "Roughness"):
                    try:
                        mel.set_material_instance_scalar_parameter_value(mi, pname, 0.12)
                        eal.save_loaded_asset(mi)
                        done = True
                        unreal.log(f"✅ field 材 roughness → 0.12（param '{pname}'・鏡面文法の維持）")
                        break
                    except Exception:  # noqa: BLE001
                        continue
            if not done:
                unreal.log_warning("field 材の roughness 上書きは不可（テクスチャ直結の可能性）— 実見で判定")
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"field 材調整スキップ: {e!r}")

    # ---- GameMode / PlayerStart（docs/23: 南スポーク橋の付け根から入場） --------------
    gm_cls = unreal.load_class(None, GM_CLASS)
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src v9 をビルドしてから実行"
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    sx, sy = 0.0, -170.0
    start_z = ground_z_cm(sx, sy) + 150
    if starts:
        starts[0].set_actor_location(unreal.Vector(sx * M2CM, sy * M2CM, start_z), False, False)
        starts[0].set_actor_rotation(unreal.Rotator(0, 90, 0), False)
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(sx * M2CM, sy * M2CM, start_z),
                                   unreal.Rotator(0, 90, 0))
    unreal.log("✅ GameMode = XGearF1GameMode / PlayerStart = 南スポーク (0,-170) → 中央へ入場")

    # ---- マテリアル（ゾーン発光 = v8.1 光量基準 / v8 Glow 材） -------------------------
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

    # v8: GlowColor パラメータ材（軌跡/破砕）— ISM 使用フラグ必須（灰色化バグの既知修正）
    glow_path = f"{MAT_DIR}/M_XG_Glow"
    if eal.does_asset_exist(glow_path):
        gm = eal.load_asset(glow_path)
        if not gm.get_editor_property("used_with_instanced_static_meshes"):
            gm.set_editor_property("used_with_instanced_static_meshes", True)
            mel.recompile_material(gm)
            eal.save_asset(glow_path)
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
    # ---- 🔴 v50: Traffic 軌跡材 + Coronal オーラ材（Custom HLSL・**常時再作成** = 編集が必ず届く）----
    # 参考 = assets/reference/shaders/traffic_ref.glsl（@Xor「Traffic」/ Ric 提供）。
    # 2D 移植: U=進行（PerInstanceCustomData0=経路距離 + 加齢スクロール）/ V=幅。遠近項 per は移植しない。
    TRAFFIC_HLSL = """
float U = distM + uv.x * segLen;
float V = uv.y * 2.0 - 1.0;
float age = max(tm - born, 0.0);
float fade = saturate(1.0 - age / lifeSec);
fade *= fade;
// 至近カメラフェード: 段差を降りた直後の自機リボンが眼前で光板化するのを殺す（1.5〜4m）
fade *= saturate((length(wpos - cam) - 150.0) / 250.0);
float su = U * 0.9 + scrollK * tm;
float3 col = float3(0, 0, 0);
for (int i = 0; i < 7; i++)
{
    float z = (float(i) + 0.5) / 7.0;
    float shift = 0.62 * cos(z * 10.0);
    float c1 = cos(su * 0.5 + z * 6.28);
    float c2 = cos(su * 0.3 + z * 2.4);
    float wave = c1 / (0.5 + 0.4 * abs(c1)) + c2 / (0.5 + 0.4 * abs(c2));
    float x = V - shift - wave * 0.16;   // 参考並置で振幅を寄せた（滑らかな流れ優先）
    float l = sin(U * 0.55 + z * 10.0 + dashSpd * tm * sign(shift));
    float dash = exp(min(l, -l / 0.3 / (1.0 + 4.0 * x * x)));
    float ln = 1.0 / (abs(x) * 22.0 + 0.09);
    float wsel = tanh(shift * 10.0) * 0.5 + 0.5;
    float3 sc = lerp(tint.rgb, float3(1.0, 1.0, 0.9), wsel * 0.75);
    col += dash * ln * sc;
}
col = tanh(col / 14.0);
return col * col * 6.0 * fade;
"""
    # v50.3: M_XG_Aura は**退役**（オーラ全撤去 = Ric 裁定。Traffic 軌跡が流体の正典）
    def make_custom_mat(name, hlsl, in_wires, scalar_defaults=(), vector_defaults=(), defines=None):
        """Custom HLSL 材。in_wires = [(input_name, expr_factory)]・常時 delete→create（skip-if-exists 病の禁止）"""
        path = f"{MAT_DIR}/{name}"
        if eal.does_asset_exist(path):
            if not eal.delete_asset(path):
                # 🔴 v55.1: 削除できない = 誰かが掴んでいる（UE の二重起動が最有力）。
                #   ここで止めないと create_asset が None を返し、**使う場所まで None が伝播して**
                #   `'NoneType' has no attribute 'set_editor_property'` で落ちる。
                #   スタックはマテリアル生成を指すので、原因（衝突）に辿り着けない。
                raise RuntimeError(
                    f"🔴 {name}: 既存アセットを削除できません（誰かが掴んでいます）。"
                    " UE が二重に起動していないか確認してください（docs/13 §23 / 実行ロック）。"
                    f" path={path}")
        m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if m is None:
            # 🔴 silent None の禁止: 「作れなかった」をその場で言う。
            raise RuntimeError(
                f"🔴 {name}: create_asset が None を返しました（作成できていません）。"
                " 既存アセットのロック / パス不正 / ファクトリ失敗のいずれか。"
                " UE の二重起動を最初に疑うこと（docs/13 §23）。"
                f" path={path}")
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        m.set_editor_property("two_sided", True)
        m.set_editor_property("used_with_instanced_static_meshes", True)
        cu = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -420, 0)
        cu.set_editor_property("code", hlsl)
        cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        # ⚠ UE の additional_defines は #ifdef ガード付きで発行されるため**関数型マクロ名は不可**
        #   （「Expected end of line in #ifdef」実測）。ヘルパはインライン展開で書く。
        if defines:
            dl = []
            for dn, dv in defines:
                d = unreal.CustomDefine()
                d.set_editor_property("define_name", dn)
                d.set_editor_property("define_value", dv)
                dl.append(d)
            cu.set_editor_property("additional_defines", dl)
        ins = []
        exprs = []
        y = -320
        for in_name, factory in in_wires:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", in_name)
            ins.append(ci)
            exprs.append(factory(m, y))
            y += 90
        cu.set_editor_property("inputs", ins)
        for (in_name, _f), ex in zip(in_wires, exprs):
            mel.connect_material_expressions(ex, "", cu, in_name)
        for pn, dv in scalar_defaults:
            pass  # ScalarParameter は factory 側で生成済み（既定値も factory）
        for pn, dv in vector_defaults:
            pass
        mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(m)
        eal.save_asset(path)
        return m

    def _texcoord(m, y):
        e = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -700, y)
        return e

    def _picd(idx):
        def f(m, y):
            e = mel.create_material_expression(m, unreal.MaterialExpressionPerInstanceCustomData, -700, y)
            e.set_editor_property("data_index", idx)
            return e
        return f

    def _time(m, y):
        return mel.create_material_expression(m, unreal.MaterialExpressionTime, -700, y)

    def _vparam(pname, default):
        def f(m, y):
            e = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, y)
            e.set_editor_property("parameter_name", pname)
            e.set_editor_property("default_value", unreal.LinearColor(*default))
            return e
        return f

    def _sparam(pname, default):
        def f(m, y):
            e = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, y)
            e.set_editor_property("parameter_name", pname)
            e.set_editor_property("default_value", default)
            return e
        return f

    def _wpos(m, y):
        return mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -700, y)

    def _campos(m, y):
        return mel.create_material_expression(m, unreal.MaterialExpressionCameraPositionWS, -700, y)

    def _objpos(m, y):
        return mel.create_material_expression(m, unreal.MaterialExpressionObjectPositionWS, -700, y)

    make_custom_mat(
        "M_XG_Traffic", TRAFFIC_HLSL,
        [("uv", _texcoord), ("distM", _picd(0)), ("born", _picd(1)), ("segLen", _picd(2)),
         ("tm", _time), ("tint", _vparam("TrailTint", (0.35, 0.55, 2.0, 1.0))),
         ("scrollK", _sparam("ScrollK", 2.2)), ("dashSpd", _sparam("DashSpd", 6.0)),
         ("lifeSec", _sparam("LifeSec", 1.6)),
         ("wpos", _wpos), ("cam", _campos)],
        [], [])
    unreal.log("✅ v50 materials: M_XG_Traffic / M_XG_Aura（Custom HLSL・常時再作成）")

    # ---- 🔴 v50.1: 視線デカール材（スポット 3 灯の置換 = 60fps 回復の主レバー）----
    # v50.2（Ric「過剰」）: ミニフォーカス — 判定境界（r=1 = AggroR）は**細い縁環として残し**（R-3 =
    # 見た目=判定の輪郭は不変）、内部の面光量を絞る（明部 = 中心コア r<0.45 のみ・面積 ≈55% 減・強度 ≈半減）
    GAZE_HLSL = """
float2 q = (uv - 0.5) * 2.0;
float r = length(q);
if (r > 1.0) { return float3(0, 0, 0); }
float2 d = q / max(r, 0.001);
float mask = smoothstep(halfCos - 0.04, halfCos + 0.04, d.y);
float core = saturate(1.0 - r / 0.45);
core = core * core * (0.9 + 0.25 * sin(r * 40.0 - tm * 2.2));
float edge = smoothstep(0.93, 0.985, r) * (1.0 - smoothstep(0.985, 1.0, r));
float sect = smoothstep(halfCos - 0.05, halfCos - 0.012, d.y)
           * (1.0 - smoothstep(halfCos + 0.012, halfCos + 0.05, d.y));
float body = 0.06 * (1.0 - smoothstep(0.0, 0.95, r));
return tint.rgb * mask * (core + body + edge * 0.85) * 1.5
     + tint.rgb * sect * 0.5;
"""
    m_gz = make_custom_mat(
        "M_XG_GazeDecal", GAZE_HLSL,
        [("uv", _texcoord), ("tm", _time),
         ("tint", _vparam("GazeTint", (0.62, 0.36, 1.0, 1.0))),
         ("halfCos", _sparam("HalfCos", 0.5))])
    m_gz.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m_gz.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mel.recompile_material(m_gz)
    eal.save_asset(f"{MAT_DIR}/M_XG_GazeDecal")
    unreal.log("✅ v50.1 material: M_XG_GazeDecal（視線コーンのデカール化）")

    # v51 §2（docs/50）: シールドバブル材 — Coronal の転生先。球面 UV 上で sin オクターブ乱流を
    # 2D に流す（レイマーチ不要）。吊られた PE を包む**正球**（おせんべい禁止 = スケールは C++ が等方で保証）
    BUBBLE_HLSL = """
float u = uv.x * 6.28318;
float v = uv.y * 3.14159;
float t2 = tm * flowSpd;
float a = 1.0;
float tb = 0.0;
float2 pp = float2(u * 2.0 - t2, v * 2.6 + 0.35 * t2);
for (int o = 0; o < 4; o++)
{
    tb += a * sin(pp.x + sin(pp.y * 1.4));
    pp = pp * 1.9 + float2(1.7, 3.1);
    a *= 0.55;
}
float wisp = pow(saturate(0.5 + 0.5 * tb), 3.0);
float pole = sin(v);
float3 col = tint.rgb * (0.10 + 1.5 * wisp) * (0.35 + 0.65 * pole);
return tanh(col * 1.2) * 0.55;
"""
    make_custom_mat(
        "M_XG_Bubble", BUBBLE_HLSL,
        [("uv", _texcoord), ("tm", _time),
         ("tint", _vparam("BubbleTint", (0.35, 0.55, 2.0, 1.0))),
         ("flowSpd", _sparam("FlowSpd", 2.2))])
    unreal.log("✅ v51 material: M_XG_Bubble（PE を包む正球バブル）")

    # 🔴 v55 §1c-2（docs/54）: 王の視線の**光条**。
    #   眼から地上へ届く柔らかいコーン。1 位を追って地面を舐める。
    #   🔴 これは**告知**であって判定ではない（Guardian の視線コーン＝捕食判定とは別物）。
    #     混同を避けるため色で分ける = 王は琥珀〜金 / Guardian は紫・捕捉赤。
    #   加算・アンリット・両面（make_custom_mat の既定）= 光の柱として重なり、蓋を隠さない。
    #   🔴 §2.1「恐怖・演出のために公平性を売らない」: 1 位が見上げたとき画面を白く飛ばさないよう、
    #     既定の強さは**盤面が読める**範囲に抑える（実写で確認する）。
    KING_SHAFT_HLSL = """
float along = saturate(uv.y);
float body  = 0.30 + 0.70 * pow(1.0 - along, 1.3);
float foot  = pow(saturate(along), 6.0) * 0.55;
float shimmer = 0.88 + 0.12 * sin(uv.x * 16.0 + tm * 1.4);
return tint.rgb * (body + foot) * shimmer * strength;
"""
    make_custom_mat(
        "M_XG_KingShaft", KING_SHAFT_HLSL,
        [("uv", _texcoord), ("tm", _time),
         ("tint", _vparam("ShaftTint", (0.62, 0.40, 0.14, 1.0))),
         ("strength", _sparam("ShaftStrength", 0.30))])
    unreal.log("✅ v55 material: M_XG_KingShaft（王の視線の光条 = 告知）")

    m_zone = {z: make_simple_mat(f"M_F1_Ore2_{z}", (0.02, 0.02, 0.03), 0.3,
                                 emis_rgb=ZONE_HUE[z], emis_k=2.8) for z in ZONE_HUE}

    # 🔴 v47 §2（不具合53 の F1 側最終因）: field.glb のデッキは**低アルベド**で前照灯の受光が
    #   構造的に立たない（同一光量で F2 地面中央 4.05× vs F1 ≈1.0× を実測）。F2 は v10.2 で
    #   「走路アルベド ×5.5」により成立させた前例あり → F1 にも**受光デッキ層**を敷く
    #   （デッキ直上 2cm・暗い青灰 albedo 0.06 = 環境光下の見た目はほぼ不変・スポット受光だけ立つ。
    #   コリジョン無効 = 接地トレースは field.glb のまま）。見た目の微差は [F] で REPORT_v47 に実写併記。
    deck_mat = make_simple_mat("M_F1_DeckLit", (0.045, 0.05, 0.075), 0.55)
    CYL = eal.load_asset("/Engine/BasicShapes/Cylinder")
    dk = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 2.0),
                                    unreal.Rotator(0, 0, 0))
    dk.set_actor_label("F1_DECK_LIT")
    dk.static_mesh_component.set_static_mesh(CYL)
    dk.static_mesh_component.set_material(0, deck_mat)
    # Cylinder 原寸 = 直径 1m × 高さ 1m → デッキ円 420m × 板厚 0.04m
    dk.set_actor_scale3d(unreal.Vector(FIELD_M, FIELD_M, 0.0004))
    dk.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)

    # ---- 空・光（v7.1 確定 v3 値 + v9 コンタクトシャドウ = docs/23 §5-1） -------------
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
                          ("contact_shadow_length", 0.06)], "Sun")   # v9: 接地影（グラウンディング）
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
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    ppv.set_actor_label("F1_PPV")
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
        unreal.log_warning(f"apply_physical_camera_exposure 設定不可（{e!r}）→ EV {ev} で代替")
    s.auto_exposure_bias = ev
    ppv.settings = s
    unreal.log(f"✅ 空・光 v3 + 接地影（EV {ev} / bloom {SKY['bloom']} / ContactShadow 0.06）")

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

    # ---- スロット v2: CRY_LANDMARK（cry1.glb / manifest 2.0.0 駆動） -------------------
    with open(os.path.join(REPO, "data", "f1_slot_manifest.json"), encoding="utf-8") as f:
        slot_manifest = json.load(f)
    assert slot_manifest["_meta"]["version"].startswith("2."), \
        "manifest が v2 でない — tools/f1_slots.py（v2）を実行してから"
    spawned = {}
    for sslot in slot_manifest["slots"]:
        cat, sid, z = sslot["category"], sslot["slot_id"], sslot["zone"]
        x, y = sslot["position"][0], sslot["position"][1]
        target_h_m = sslot["scale"]
        k = (target_h_m * M2CM) / (CRY_GLB_RAW_H_M * M2CM)      # 目標全高 → uniform scale
        gz = ground_z_cm(x, y)
        # 底 = 地面 − 埋め込み（docs/23 §5-1 グラウンディング）
        az = gz - EMBED_M * M2CM - (CRY_GLB_LO_Z_M * M2CM) * k
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor,
                                       unreal.Vector(x * M2CM, y * M2CM, az),
                                       unreal.Rotator(0, sslot["rotation_yaw"], 0))
        a.set_actor_label(f"F1_SLOT_{sid}")
        a.static_mesh_component.set_static_mesh(cry_mesh)
        a.set_actor_scale3d(unreal.Vector(k, k, k))
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        a.set_editor_property("tags", [unreal.Name(t) for t in ("F1_SLOT", sid, cat, z)])
        # ゾーン色ポイントライト（巣・祭壇の足元 = 発光の統一は v8.1 光量基準）
        hue = ZONE_HUE.get(z, ZONE_HUE["NEUTRAL"])
        li = eas.spawn_actor_from_class(unreal.PointLight,
                                        unreal.Vector(x * M2CM, y * M2CM, gz + 600), unreal.Rotator(0, 0, 0))
        li.set_actor_label(f"F1_SLOT_{sid}_light")
        lc = li.get_editor_property("point_light_component")
        try_props(lc, [("intensity", 12000.0),
                       ("light_color", unreal.Color(int(hue[0] * 255), int(hue[1] * 255),
                                                    int(hue[2] * 255), 255)),
                       ("attenuation_radius", 3500.0), ("cast_shadows", False)], sid)
        spawned[cat] = spawned.get(cat, 0) + 1
    report["slots"] = spawned

    # ---- 管轄境界マーカー ----------------------------------------------------------
    for z, a_deg, _key in JR:
        cx, cy = CENTERS[z]
        for kx in range(BOUNDARY_POSTS):
            ang = 2 * math.pi * kx / BOUNDARY_POSTS
            x, y = cx + JR_RADIUS * math.cos(ang), cy + JR_RADIUS * math.sin(ang)
            gz = ground_z_cm(x, y)
            spawn_prim(f"F1_BND_{z}_{kx:02d}", CYL, (x * M2CM, y * M2CM, gz + 200 - EMBED_M * M2CM),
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
            except Exception:  # noqa: BLE001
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
        gz = ground_z_cm(cx + GUARD_PATROL_R, cy)
        w = eas.spawn_actor_from_class(warden_cls,
                                       unreal.Vector((cx + GUARD_PATROL_R) * M2CM, cy * M2CM, gz + 615),
                                       unreal.Rotator(0, 0, 0))
        w.set_actor_label(f"F1_GUARDIAN_{z}_{key}")
        unreal.log(f"[07] Guardian {z} {key} nest=({cx:.0f}, {cy:.0f})m jurisdiction={JR_RADIUS:.0f}m")
        w.get_editor_property("mesh").set_static_mesh(mesh)
        set_prop(w, ["patrol_center"], unreal.Vector(cx * M2CM, cy * M2CM, 0), key)
        set_prop(w, ["territorial", "b_territorial"], True, key)
        set_prop(w, ["jurisdiction_radius_m"], JR_RADIUS, key)
        set_prop(w, ["patrol_radius_m"], GUARD_PATROL_R, key)
        set_prop(w, ["aggro_range_m"], GUARD_AGGRO_R, key)
        n_guard += 1
    report["guardians"] = n_guard

    # ---- ポイントエネミー（価値勾配 / XGearMob） --------------------------------------
    showcase_cls = unreal.load_class(None, MOB_CLASS)
    assert showcase_cls, f"{MOB_CLASS} がロードできない"
    import hashlib

    def h01(sv):
        return int.from_bytes(hashlib.md5(sv.encode()).digest()[:4], "little") / 0xFFFFFFFF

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
                gz = ground_z_cm(x, y)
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
            gz = ground_z_cm(x, y)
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

    # ---- 初回体験導線（スポーン (0,-170) → 中央 → A への価値の点線） -------------------
    n_bc = 0
    mesh_sp = find_mesh("MON_CRYSTAL_SPIDER")
    for j, ry in enumerate((-130.0, -95.0, -60.0)):
        if not mesh_sp:
            break
        x, y = 6.0 * (j % 2 - 0.5) * 2, ry
        hp, drop, rpmn = PE_TIER["MON_CRYSTAL_SPIDER"]
        gz = ground_z_cm(x, y)
        e = eas.spawn_actor_from_class(showcase_cls, unreal.Vector(x * M2CM, y * M2CM, gz + 100),
                                       unreal.Rotator(0, 270, 0))
        e.set_actor_label(f"F1_PE_BC_SPIDER_{j}")
        e.set_editor_property("model_key", "MON_CRYSTAL_SPIDER")
        e.get_editor_property("mesh").set_static_mesh(mesh_sp)
        set_prop(e, ["destructible", "b_destructible"], True, "BC_SPIDER")
        set_prop(e, ["health_max"], hp, "BC_SPIDER")
        set_prop(e, ["drop_crystals"], drop, "BC_SPIDER")
        n_bc += 1
    report["breadcrumb_pe"] = n_bc

    # ---- クリスタル（価値勾配） -----------------------------------------------------
    # 🔴 v45.1（Ric 裁定 2026-08-28 案B）: レベル配置クリスタルを全廃。
    #   フィールド拾得物 = セムテックス + 承認済みアイテム枠のみ（灰球 = v45 §2 の正体）。
    #   収入/回復は捕獲得点 + 残骸粒 + 受動回復が担う（撤去前実測: agent 取得 0〜2 個/6分）。
    report["crystals"] = 0

    # ---- 不可視壁 -------------------------------------------------------------------
    half = FIELD_M / 2.0 * M2CM
    wz = WALL_H_M / 2.0 * M2CM
    for label, loc, scale in [
        ("F1_Wall_N", (0,  half + 50, wz), (FIELD_M + 2, 1.0, WALL_H_M)),
        ("F1_Wall_S", (0, -half - 50, wz), (FIELD_M + 2, 1.0, WALL_H_M)),
        ("F1_Wall_E", ( half + 50, 0, wz), (1.0, FIELD_M + 2, WALL_H_M)),
        ("F1_Wall_W", (-half - 50, 0, wz), (1.0, FIELD_M + 2, WALL_H_M)),
    ]:
        # v9.1 設計変更7: XG_WALL タグ = 境界壁だけクラス e_n（それ以外 = オブジェクト強反発 0.60）
        spawn_prim(label, CUBE, loc, scale, hidden=True, tags=["XG_WALL"])

    # ---- カウント検証（機械判定） ---------------------------------------------------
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
        unreal.log_error("=== 07_build_field v3 END（🔴 例外あり — トレースバックを CC へ） ===")
    else:
        unreal.log_warning("=== 07_build_field v3 END（正常終了・保存済み） ===")
        unreal.log("次: xgear_ready --lookdev で新フィールドを実見（入場導線・3巣 cry1・中央祭壇）")
