"""
10_build_f2.py — F-2 サーキット XGear_F2 の構築 v4 =「第2段」（docs/25 / UE エディタで実行・冪等）

v4（F-2 仕上げ / 不具合20・21 + 第2段前倒し）:
  ① 走行面 = **プロシージャル既定**（角丸正方形ループ + 弦2本 = 完全幾何保証・不具合20 根治。
     Ric 検収「プロシージャル走行面の方向性は確定」）。glb 候補は XG_F2_TRACK=B/C で温存
  ② 塔螺旋 = **不可視スムーズコリジョンリボン**（二層方式の局所適用 = 不具合21。
     見た目原本・当たりは移動平均で平滑化した帯。実測: 原本レーンは 35° 超 2 区間 + 0.86m 段差）
  ③ 第2段: SCN_EDGE_01 ×16 / LND_GATE_01 ×3（MI 紫補正）/ 管轄 nest3 + Guardian3 / PE /
     cry1 ランドマーク / クリスタル（塔の価値帯含む）/ ゾーンライト
走行検証 = 二種ボット（docs/25 §8d）: a 理想ライン（APMode 4）+ b 乱数変針（xgear.BotNoise 1）。
"""

import math
import os
import sys
import traceback

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
sys.path.insert(0, os.path.join(REPO, "tools"))
import check_tower_glb as twr                             # noqa: E402

LEVEL = "/Game/XGear/Maps/XGear_F2"
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
F2_DIR = "/Game/XGear/F2"
MAT_DIR = "/Game/XGear/Materials"
AI_ROOT = "/Game/XGear/AI"
GM_CLASS = "/Script/XGear5.XGearF1GameMode"
WARDEN_CLASS = "/Script/XGear5.XGearWarden"
MOB_CLASS = "/Script/XGear5.XGearMob"
PICKUP_CLASS = "/Script/XGear5.XGearPickup"
M2CM = 100.0

TRACK_CAND = os.environ.get("XG_F2_TRACK", "PROC").upper()   # PROC（既定）/ B / C
TRACK_GLBS = {
    "B": ("A_vast_futuristic_race_circuit_floor_plate_for_a_v_Prism_31_46542021.glb", "46542021"),
    "C": ("A_vast_futuristic_race_circuit_floor_plate_for_a_v_Prism_31_a5032942_lowpoly_off.glb",
          "A5032942"),
}
# ---- プロシージャルループ（docs/25 §3b 案B' 準拠 / 完全幾何保証） ----------------------
LOOP_A = 120.0        # 角丸正方形の内接半径（直線中心の距離）
LOOP_RC = 55.0        # 角の半径（§2: 攻めどころ帯）
LOOP_W = 40.0         # 本線幅（§3a）
CHORD_W = 25.0        # 弦幅（§3a）
NET_Z_M = -0.8        # 走路外の地面（段差 0.8m = 前方プローブで復帰可能 = 落ちても戻れる）
LAP_N_PROC = 28
TWR_GLB = os.path.join(REPO, "assets", "ai_processed", "TWR_SPIRAL_01_ai.glb")
TWR_S = 100.0
TWR_POS_M = (220.0, 0.0)      # 【暫定裁定】T-B = 東ストレート外のプラザ（走路と非干渉・降りて登る蟲毒）
TWR_LANE_TOP_Z = 58.0         # 案a: 価値帯 = 開空レーン終端
SCN_GLB = os.path.join(REPO, "assets", "ai_processed", "SCN_EDGE_01_ai.glb")
SCN_S = 80.0
SCN_N = 16
SCN_R = 175.0                 # 外縁配列半径（走路縁 140 + クリアランス > 12.7 = §4b）
GATE_GLB = os.path.join(REPO, "assets", "ai_processed", "LND_GATE_01_ai.glb")
GATES = [  # (label, x, y, yaw, S)  §4c 案イ: 弦入口 S85 ×2 + 北直線 S134 大門
    ("F2_GATE_CHORD_N", 0.0, 85.0, 90.0, 85.0),
    ("F2_GATE_CHORD_E", 85.0, 0.0, 0.0, 85.0),
    ("F2_GATE_NORTH", -45.0, 120.0, 0.0, 134.0),
]
JR = [  # (zone, nest x, nest y, key)  §5（EXECRATOR は raw 不在 → CORE_KEEPER 代替 =【暫定裁定】）
    ("A", 0.0, 120.0, "SEN_CORE_KEEPER"),      # 北直線
    ("B", 0.0, 0.0, "SEN_CRUSHER_WARDEN"),     # 中央交差点
    ("C", 205.0, 25.0, "SEN_VOID_LANCER"),     # 塔プラザ北西（巡回円 r30 が入口ランプに重ならない位置。
                                               #  管轄 70 はプラザ全域を覆う = リスク維持）
]
JR_RADIUS, GUARD_PATROL_R, GUARD_AGGRO_R = 70.0, 30.0, 45.0
ZONE_HUE = {"A": (1.0, 0.55, 0.10), "B": (0.10, 0.80, 1.0),
            "C": (1.0, 0.15, 0.70), "NEUTRAL": (0.45, 0.20, 0.95)}
PE_TIER = {"MON_CRYSTAL_SPIDER": (150.0, 1, 0.5), "MON_SHARD_GOLEM": (250.0, 2, 0.6),
           "MON_SHIELD_CRAB": (350.0, 3, 0.7), "MON_PRISM_SENTRY": (350.0, 3, 0.7),
           "MON_CRYSTAL_BEHEMOTH": (500.0, 4, 0.8), "MON_CRUSHER_TITAN": (800.0, 6, 0.9)}
PE_PLACEMENT = [  # (label, key, x, y)  走路を塞がない配置（プラザ + 内部ヴォイド）
    # 🔴 v25（Ric 指示「PE の数を増やして。光る球体があった分、充填して」）:
    #    オーブの定期湧き（管轄 2×3 + 塔頂上 + 収束中央 = 8 個）を廃止した分を PE で埋める。
    #    スコアは**大きさに比例**するので（SCORE_MobPerSpanM）、大物ほど狩る価値が高い。
    #    管轄内は高価値、という既存の勾配は維持する（塔プラザ = TITAN/BEHEMOTH 帯）。
    ("F2_PE_TWR_BEHE1", "MON_CRYSTAL_BEHEMOTH", 225.0, 55.0),
    ("F2_PE_TWR_CRAB1", "MON_SHIELD_CRAB", 215.0, -50.0),
    ("F2_PE_JA_GOLEM", "MON_SHARD_GOLEM", 12.0, 138.0),
    ("F2_PE_JA_SPIDER", "MON_CRYSTAL_SPIDER", -18.0, 132.0),
    ("F2_PE_JB_SENTRY", "MON_PRISM_SENTRY", 18.0, -22.0),
    ("F2_PE_JB_SPIDER", "MON_CRYSTAL_SPIDER", -25.0, 18.0),
    ("F2_PE_V_SW0", "MON_CRYSTAL_SPIDER", -62.0, -62.0),
    ("F2_PE_V_SE0", "MON_SHARD_GOLEM", 66.0, -58.0),
    ("F2_PE_V_NW0", "MON_CRYSTAL_SPIDER", -66.0, 58.0),
    ("F2_PE_V_N1", "MON_SHIELD_CRAB", 0.0, 70.0),
    ("F2_PE_TWR_TITAN", "MON_CRUSHER_TITAN", 245.0, 25.0),
    ("F2_PE_TWR_CRAB", "MON_SHIELD_CRAB", 240.0, -30.0),
    ("F2_PE_TWR_SENTRY", "MON_PRISM_SENTRY", 200.0, 40.0),
    ("F2_PE_TWR_GOLEM0", "MON_SHARD_GOLEM", 195.0, -45.0),
    ("F2_PE_TWR_GOLEM1", "MON_SHARD_GOLEM", 258.0, 55.0),
    ("F2_PE_V_NE0", "MON_CRYSTAL_SPIDER", 62.0, 62.0),
    ("F2_PE_V_NE1", "MON_CRYSTAL_SPIDER", 45.0, 78.0),
    ("F2_PE_V_SW0", "MON_CRYSTAL_SPIDER", -62.0, -62.0),
    ("F2_PE_V_SW1", "MON_CRYSTAL_SPIDER", -78.0, -45.0),
    ("F2_PE_V_C", "MON_CRYSTAL_BEHEMOTH", -60.0, 60.0),
]
CRY_GLB = os.path.join(REPO, "assets", "crystals", "ai3d", "cry1.glb")
CRY_RAW_H, CRY_LO_Z = 0.73, -0.365
# v11.2 タスク2（Ric 指示）: 逆さになっていた 2 基を**像**へ差し替える。
#   実測で特定 = NEST_A（ゾーンA 琥珀 = 写真 yellow_crystal_alt）/ NEST_B（ゾーンB シアン = 写真 blue_crystal_alt）。
#   像は raw 全高 0.980m・原点は bbox 中心（底から 50%）→ 全高 18m ならスケール 18.37・
#   接地 z = 地面 + 全高/2。世界観に対して異質（宗教的・有機的）= **Ric の意図的な選択**（docs/16 §8l）。
#   🔴 対応は**照明色の実測**で確定（見た目/ゾーン名では取り違える）:
#      NEST_A の光 = (R25 G140 B255) = **青** → 写真 blue_crystal_alt → 胸像
#      NEST_B の光 = (R255 G204 B25) = **黄** → 写真 yellow_crystal_alt → 祈り像
STATUE_GLB = {
    "NEST_A": ("LND_STATUE_BUST_01", os.path.join(REPO, "assets", "ai_processed",
                                                  "LND_STATUE_BUST_01.glb")),
    "NEST_B": ("LND_STATUE_PRAY_01", os.path.join(REPO, "assets", "ai_processed",
                                                  "LND_STATUE_PRAY_01.glb")),
}
STATUE_RAW_H = 0.980      # glb 実測（bbox Y）。原点は中心なので接地は +高さ/2
CRY_LANDMARKS = [  # (sid, x, y, 全高m, zone)
    ("HUB_W", -220.0, 0.0, 28.0, "NEUTRAL"),
    ("NEST_A", 35.0, 150.0, 18.0, "A"),
    ("NEST_B", 30.0, -30.0, 18.0, "B"),
    ("NEST_C", 250.0, 45.0, 18.0, "C"),
    ("NEU_NE", 80.0, 45.0, 14.0, "NEUTRAL"),
    ("NEU_SW", -45.0, -80.0, 14.0, "NEUTRAL"),
]
# v10.1: 周辺視認性（sun 2.4→2.7 / skylight 0.8→1.15。EV0 基準は不変）
# 🔴 v12 追加裁定（2026-08-17）: 太陽の向きの取り違えを是正した（roll/pitch/yaw の位置引数）。
#    正しく上から差すと全体が 1.7〜5.8 倍明るくなるため、**暗いステージ×発光体が主役**の基調を
#    保つよう sun / skylight / fog を再調整した（実測は docs/16 §8o）。
#    走行面（= 遊ぶ場所）は v11.2 と同値（×1.00）、空と遠景だけが少し読めるようになる。
# 🔴 v62-8 §3（Ric 裁定「絶対監視者」）: **月（太陽）相当のワールドライトを削除**。
#    狙い = 光源をガーディアンの視線ライトに集約し、「常に見られている」をステージの光で語る。
#    実装 = DirectionalLight は**アクタを残したまま強度 0**（= 削除と同義の見え）。
#      理由: 実行時 `xgear.SunLux 0.25` で**再ビルドなしに戻せる**（A/B が 1 コマンド）。
#      [FEAT] 世界照明 sun のログが 0.00lux を出す = 削除の機械証明。
#    🔴 SkyLight は**残す**（0.20）。これは「月」ではない —
#      方向を持たず画面に光源として写らない**環境光**であり、§3 の 🔴 必須条項
#      「王・PE・自機が全時間帯で読めること」の**床**である。ここを 0 にすると
#      自機（前照灯は前方を照らすので自分を照らさない）が読めなくなる。
#      ノブ = `xgear.SkyLight`（Ric が 1 コマンドで詰められる）。
SKY = dict(sun_intensity=0.0, sun_color=(0.78, 0.70, 1.00), sun_pitch=-18.0, sun_yaw=40.0,
           skylight_intensity=0.20, fog_density=0.007, fog_color=(0.10, 0.06, 0.24),
           fog_height_falloff=0.22, exposure_ev=1.0, bloom=1.5,
           exposure_ev_physical_fallback=10.5,
           # v11.2「海底の潜水艦」: 光条（light shaft）が見えるための土台。
           # 環境の明るさは変えない（extinction は霧の“濃さ”で、太陽光量ではない）
           # 🔴 v11.2 実測: ボリュメトリックフォグ ON は**遠景の輝度を 0.37 倍に食う**だけで、
           #    追走カメラ（光の進行方向を背後から見る構図）では光条が立たなかった。
           #    → **既定 OFF**。仕組みとノブ（xgear.VolFog）は残すので Ric が試せる。
           vol_fog=False, vol_extinction=0.6, vol_distance=13000.0,   # cm = 130m（前照灯 100m を包む）
           vol_scatter_dist=0.55,           # 前方散乱寄り = 光を覗き込むと光条が立つ
           vol_albedo=(0.80, 0.76, 1.00),   # 紫寄りの白（世界観）
           vol_near_fade=200.0)             # cm = 2m（自機の真上で霧が白飛びしない）
PURPLE = (0.55, 0.20, 1.00)
MAGENTA = (0.75, 0.18, 0.95)
# 🔴 v62-8 §3: 装飾点光（ゲート 3 + ゾーン 3 + ランドマーク 6 = 12 灯）の強度。
#   「光源をガーディアンの視線ライトに集約」= これらは主役を降りる。
#   ただし**撤去はしない**: ランドマークは走路の道標であり、消すと現在地が読めなくなる
#   （§3 の 🔴 必須条項に触れる）。減光で「視線ライトが最も明るい」を成立させる。
#   撤去の可否は REPORT の [Q] で Ric へ（= C++ 側 V62L::LandmarkLm と同値を保つこと）。
LANDMARK_LM = 1200.0

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning(f"=== 10_build_f2 v4 START（第2段 / 走行面 = {TRACK_CAND}） ===")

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

    def glb_bounds(path):
        """glb の accessor min/max から bbox（ヘッダのみ・軽量）"""
        g, _b = twr.read_glb(path)
        lo = [1e9] * 3
        hi = [-1e9] * 3
        for mesh in g.get("meshes", []):
            for prim in mesh.get("primitives", []):
                acc = g["accessors"][prim["attributes"]["POSITION"]]
                for k in range(3):
                    lo[k] = min(lo[k], acc["min"][k])
                    hi[k] = max(hi[k], acc["max"][k])
        return lo, hi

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
            en = ns.get_editor_property("enabled")
            if nanite_off and en:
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
    scn_mesh = import_glb(SCN_GLB, "SCN_EDGE", nanite_off=False) if os.path.exists(SCN_GLB) else None
    gate_mesh = import_glb(GATE_GLB, "LND_GATE", nanite_off=False) if os.path.exists(GATE_GLB) else None
    cry_mesh = None
    for p in (eal.list_assets("/Game/XGear/F1", recursive=True) or []):
        if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh" and "CRY" in p.upper():
            cry_mesh = eal.load_asset(p)
            break
    if cry_mesh is None and os.path.exists(CRY_GLB):
        cry_mesh = import_glb(CRY_GLB, "CRY")
    statue_mesh = {}      # v11.2: 像（逆さクリスタルの差し替え先）
    for _sid, (_tok, _gp) in STATUE_GLB.items():
        if os.path.exists(_gp):
            statue_mesh[_sid] = import_glb(_gp, _tok, nanite_off=False)
        else:
            unreal.log_warning(f"[10] 🔴 像 glb が無い: {_gp} → {_sid} はクリスタルのまま")
    track_mesh = None
    if TRACK_CAND in TRACK_GLBS:
        fn, token = TRACK_GLBS[TRACK_CAND]
        track_mesh = import_glb(os.path.join(REPO, "assets", "ai_models", fn), token)
    prism_glb = os.path.join(REPO, "assets", "ai_processed", "GM_PRISM_01_ai.glb")
    if os.path.exists(prism_glb) and not eal.does_asset_exist(f"{AI_ROOT}/GM_PRISM_01"):
        import_glb(prism_glb, "GM_PRISM_01", dest=f"{AI_ROOT}/GM_PRISM_01", nanite_off=False)

    # ---- マテリアル -----------------------------------------------------------------
    def make_simple_mat(name, base_rgb, rough, metal=0.0, emis_rgb=None, emis_k=0.0):
        path = f"{MAT_DIR}/{name}"
        # 🔴 v46 §1（不具合52）: 旧実装は「存在したら早期 return」— **パラメータ改訂が永遠に反映されない**
        #   （M_XG_MineGlow emis 6.0→1.1 が効かず機雷がクリーム玉のまま = 14_import の SPRINTER と同病）。
        #   自コメントが「skip の罠と同型」と警告していた通りだった。→ 常に削除して作り直す
        #   （材は本関数が単一真実源。参照はパス経由なので再作成で追従する）
        if eal.does_asset_exist(path):
            eal.delete_asset(path)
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
        # 🔴 不具合25 の追加所見: Nanite メッシュに使う材は `used_with_nanite` が必要。
        #    無いと実走ログに「Default Material will be used in game」が出て**既定材に落ちる**。
        try:
            m.set_editor_property("used_with_nanite", True)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"{name}: used_with_nanite 設定不可 {e!r}")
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

    # ==== v50/v50.1 材（07 と同一実装の複製 = ready は単ファイル staged 実行のため共有 module 不可）====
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
float dcam = length(wpos - cam);
fade *= saturate((dcam - 150.0) / 250.0);
// 🔴 v53 §2: 寿命切れ・至近フェード中のセグメントは**7 本のループを回さずに抜ける**。
//   リングバッファ 48 枠のうち常時 1/3 は期限切れで、これまでは「加算 0 の絵」を
//   フルコストで塗っていた。見た目は完全に同一（fade=0 は元から真っ黒）。
//   v53K = 0（xgear.V53 0）のときは**旧経路そのまま**（一括ロールバックの契約を材でも守る）。
if (v53K > 0.5 && fade <= 0.002) { return float3(0, 0, 0); }
// 🔴 v53 §2: 反復回数を距離で段階化（docs/52 §2「HLSL の歩数」）。
//   60m 超ではストランド 7 本が画素以下に潰れて読めないので 3 本へ。
//   合計輝度は 7/N で正規化して明るさを保つ（暗くしない = 見えは変えない）。
int NS = (v53K > 0.5 && dcam > 6000.0) ? 3 : 7;
float NK = 7.0 / float(NS);
float su = U * 0.9 + scrollK * tm;
float3 col = float3(0, 0, 0);
for (int i = 0; i < NS; i++)
{
    float z = (float(i) + 0.5) / float(NS);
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
col = tanh(col * NK / 14.0);
return col * col * 6.0 * fade;
"""
    # v50.3: M_XG_Aura は**退役**（オーラ全撤去 = Ric 裁定。Traffic 軌跡が流体の正典）
    def make_custom_mat(name, hlsl, in_wires, scalar_defaults=(), vector_defaults=(), defines=None,
                        opaque_lit=False):
        """Custom HLSL 材。in_wires = [(input_name, expr_factory)]・常時 delete→create（skip-if-exists 病の禁止）

        opaque_lit=True（v53 火花）: 加算半透明ではなく**不透明・ライティングあり**で作る。
          火花の粒は「奥の物を透かす光板」ではなく**実体のある破片**として読ませたいので、
          既存の結晶片（M_XG_Glow = 不透明 + エミッシブ）と同じ描画モデルを保つ。
          変えるのは**色の時間変化**だけ（= 見た目の差分を火花の物理だけに閉じ込める）。
        """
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
        if not opaque_lit:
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

    def _vnormal(m, y):
        return mel.create_material_expression(m, unreal.MaterialExpressionVertexNormalWS, -700, y)

    def _camvec(m, y):
        return mel.create_material_expression(m, unreal.MaterialExpressionCameraVectorWS, -700, y)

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
         ("v53K", _sparam("V53K", 1.0)),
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

    # 🔴 v62-8 §1（docs/13 §25 円盤禁止法）: 大 PE の存在感を**足元の円盤から体積へ**移す材。
    #   旧実装は Cylinder を Z=0.05 に潰して地面に敷いていた（= 寝た発光楕円 = 本法の違反そのもの）。
    #   本材は **PE 自身のメッシュ形状**に ×1.02 で被せる薄い外殻に貼り、
    #   フレネル（縁で強い）× 高さ階調（下ほど濃い）× 斑 で「内側から滲む」を作る。
    #   - 面ではなく**立体の輪郭**なので、どの角度から見ても円盤にならない（構造的に適法）。
    #   - 加算・アンリット・**片面**（two_sided=False）+ 深度テスト有効 = 手前の殻だけが出る
    #     → 中身（原アセットのベイク意匠）が透けて残る = 「光が形を食わない」（§19）。
    #   - 級による振幅拡大は C++ が Gain を毎 Tick 流し込む（docs/58 §2b の「級で振幅拡大は維持」）。
    BLEED_HLSL = """
float3 N = normalize(nrm);
float3 V = normalize(camv);
float f = saturate(1.0 - saturate(dot(N, V)));
float rim = pow(f, max(rimK, 0.25));
// 階調: 下ほど濃く滲む（足元リングが伝えていた「地面との関係」を体積で置換）
float h = saturate((wpos.z - objp.z) / max(spanCm, 1.0) + 0.5);
float grad = 0.30 + 0.70 * pow(1.0 - h, 1.5);
// 斑: 面で均一に光らせない（平坦な白飛び = 円盤の質感になるのを避ける）
float mot = 0.82 + 0.18 * sin(wpos.z * 0.035 + tm * 1.6);
return tint.rgb * rim * grad * mot * gain;
"""
    m_bleed = make_custom_mat(
        "M_XG_Bleed", BLEED_HLSL,
        [("nrm", _vnormal), ("camv", _camvec), ("wpos", _wpos), ("objp", _objpos),
         ("tm", _time),
         ("tint", _vparam("GlowColor", (1.30, 1.05, 0.80, 1.0))),
         ("gain", _sparam("Gain", 0.55)),
         ("rimK", _sparam("RimK", 2.2)),
         ("spanCm", _sparam("SpanCm", 300.0))])
    # 片面（手前の殻のみ）= 裏面の加算で全体が膨らんで塊になるのを防ぐ
    m_bleed.set_editor_property("two_sided", False)
    mel.recompile_material(m_bleed)
    eal.save_asset(f"{MAT_DIR}/M_XG_Bleed")
    unreal.log("✅ v62-8 material: M_XG_Bleed（大 PE の内側から滲む発光 = 足元円盤の置換）")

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

    # 🔴 v53 §4a（docs/52）: 火花の**温度遷移**材。CPU で色を毎フレーム流し込むのではなく、
    #   **粒ごとの誕生時刻を材へ渡して GPU が冷やす**（= 同時多発しても CPU コストが増えない。
    #   §4c「火花は同時多発しうる」への構造的な答え）。
    #   PerInstanceCustomData: [0]=born [1]=lifeSec [2]=seed [3]=kind
    #     kind 0=火花（熱の色）/ 1=石片（マッシュ壁 = 熱くない破片）/ 2=接触閃光 /
    #          3=電弧（ネット捕獲）/ 4=膜片（バルーン破裂 = ゴムは熱を持たない）
    SPARK_HLSL = """
float age = max(tm - born, 0.0);
float f = saturate(age / max(lifeSec, 0.01));
// ちらつき: 火花は一定に光らない（seed で粒ごとに位相をずらす）
float flick = 0.72 + 0.38 * sin(seed * 91.7 + tm * 47.0);
float I = (1.0 - f) * (1.0 - f) * flick;
if (kind > 3.5)
{
    // 膜片（バルーン）: ゴム膜は熱を持たない。傘色のまま散って消える
    return tint.rgb * I * gain * 0.55;
}
if (kind > 2.5)
{
    // 電弧: 冷めない・高周波で明滅する青白
    float z = 0.5 + 0.5 * sin(seed * 51.0 + tm * 130.0);
    return tint.rgb * (0.35 + 1.65 * z) * (1.0 - f) * gain;
}
if (kind > 1.5)
{
    // 接触点の一瞬の閃光: 冷めずに一気に落ちる白熱（1〜2 frame）
    return float3(1.0, 0.97, 0.90) * (1.0 - f) * gain * 1.6;
}
if (kind > 0.5)
{
    // 石片: 熱を持たない。灰の岩肌がわずかに残光を受ける程度
    return lerp(float3(0.34, 0.32, 0.30), float3(0.62, 0.58, 0.54), 1.0 - f) * (0.25 + 0.75 * I) * 0.5;
}
// 温度の遷移: 白熱 → 橙 → 暗赤（前半で急に橙へ落ち、後半でゆっくり暗赤へ = 実際の冷却曲線寄り）
float3 hot  = float3(1.00, 0.95, 0.82);
float3 mid  = float3(1.00, 0.42, 0.08);
float3 cool = float3(0.30, 0.020, 0.004);
float3 heat = (f < 0.35) ? lerp(hot, mid, f / 0.35) : lerp(mid, cool, (f - 0.35) / 0.65);
float3 col = heat * I;
// 自機色は**芯にわずかに**混ぜる程度（光の言語と両立・熱の色が主 = docs/52 §4a）
col = lerp(col, tint.rgb * I * 1.2, tintK * (1.0 - f));
return col * gain;
"""
    make_custom_mat(
        "M_XG_Spark", SPARK_HLSL,
        [("born", _picd(0)), ("lifeSec", _picd(1)), ("seed", _picd(2)), ("kind", _picd(3)),
         ("tm", _time), ("tint", _vparam("SparkTint", (0.35, 0.55, 2.0, 1.0))),
         ("tintK", _sparam("TintK", 0.18)), ("gain", _sparam("Gain", 7.0))],
        opaque_lit=True)
    unreal.log("✅ v53 material: M_XG_Spark（火花の温度遷移 = 白熱→橙→暗赤 / 石片・閃光・電弧）")

    # v10 タスク5: 脱・全面鏡面（docs/16 役割表: 走路 = 反射は残すが金属鏡は卒業）
    # ⚠ make_simple_mat は名前冪等（既知罠）→ パラメータ変更は新アセット名で
    # ---- v10.1 設計変更8: 機体/個体の内部発光マスター材（彩度キー = slot 分離不可への解） -----
    # 全 AI glb は 1 マテリアル（実測）→ slot 分離は不可能。代替 = テクスチャ由来マスク:
    # 結晶/ジェム = 高彩度・金属 = 低彩度 → 彩度をキーに emissive を分離（メッシュ・テクスチャ無加工）。
    # ランタイムの強さは xgear.GearEmissiveMul（既定 3.0 = オーバー目 / Ric 指示）
    # v10.2 修正: 既定テクスチャ無し → Normal サンプラー不整合でコンパイル失敗していた（実測）
    # → 実テクスチャを既定に入れた新名の材へ差し替え（名前冪等の罠回避）
    proto_b = proto_o = proto_n = None
    for _mp in (eal.list_assets(AI_ROOT, recursive=True) or []):
        if eal.find_asset_data(_mp).asset_class_path.asset_name != "Texture2D":
            continue
        _nm = _mp.rsplit("/", 1)[-1].lower()
        if "emask" in _nm:
            continue
        if "normal" in _nm and proto_n is None:      # 🔴 "NormalGL" は "orm" を含む（真因）
            proto_n = eal.load_asset(_mp)
        elif "orm" in _nm and proto_o is None:
            proto_o = eal.load_asset(_mp)
        elif "color" in _nm and proto_b is None:
            proto_b = eal.load_asset(_mp)
    core_path = f"{MAT_DIR}/M_XG_GearCore4"
    if not eal.does_asset_exist(core_path) and proto_b is not None:
        cm = at.create_asset("M_XG_GearCore4", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        tb = mel.create_material_expression(cm, unreal.MaterialExpressionTextureSampleParameter2D, -900, -300)
        tb.set_editor_property("parameter_name", "BaseTex")
        tb.set_editor_property("texture", proto_b)
        mel.connect_material_property(tb, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        to = mel.create_material_expression(cm, unreal.MaterialExpressionTextureSampleParameter2D, -900, 0)
        to.set_editor_property("parameter_name", "ORMTex")
        if proto_o is not None:
            to.set_editor_property("texture", proto_o)
        try:
            to.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        except Exception:  # noqa: BLE001
            pass
        mel.connect_material_property(to, "G", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(to, "B", unreal.MaterialProperty.MP_METALLIC)
        # 法線は「設定 → 読み戻し検証 → 不一致なら非接続」（材の compile 失敗を構造的に防ぐ）
        tn = mel.create_material_expression(cm, unreal.MaterialExpressionTextureSampleParameter2D, -900, 300)
        tn.set_editor_property("parameter_name", "NormalTex")
        ok_n = False
        try:
            tn.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            if proto_n is not None:
                tn.set_editor_property("texture", proto_n)
            tn.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            ok_n = "NORMAL" in str(tn.get_editor_property("sampler_type")).upper()
        except Exception as ex:  # noqa: BLE001
            unreal.log_warning(f"[10] NormalTex 設定不可: {ex!r}")
        if ok_n:
            mel.connect_material_property(tn, "RGB", unreal.MaterialProperty.MP_NORMAL)
        else:
            unreal.log_warning("[10] 🔴 法線サンプラー不整合 → 法線は非接続で退避")
        mr = mel.create_material_expression(cm, unreal.MaterialExpressionComponentMask, -650, -420)
        mr.set_editor_property("r", True)
        mr.set_editor_property("g", False)
        mr.set_editor_property("b", False)
        mr.set_editor_property("a", False)
        mel.connect_material_expressions(tb, "RGB", mr, "")
        mg = mel.create_material_expression(cm, unreal.MaterialExpressionComponentMask, -650, -360)
        mg.set_editor_property("r", False)
        mg.set_editor_property("g", True)
        mg.set_editor_property("b", False)
        mg.set_editor_property("a", False)
        mel.connect_material_expressions(tb, "RGB", mg, "")
        mb = mel.create_material_expression(cm, unreal.MaterialExpressionComponentMask, -650, -300)
        mb.set_editor_property("r", False)
        mb.set_editor_property("g", False)
        mb.set_editor_property("b", True)
        mb.set_editor_property("a", False)
        mel.connect_material_expressions(tb, "RGB", mb, "")
        mx1 = mel.create_material_expression(cm, unreal.MaterialExpressionMax, -520, -400)
        mel.connect_material_expressions(mr, "", mx1, "A")
        mel.connect_material_expressions(mg, "", mx1, "B")
        mx2 = mel.create_material_expression(cm, unreal.MaterialExpressionMax, -440, -380)
        mel.connect_material_expressions(mx1, "", mx2, "A")
        mel.connect_material_expressions(mb, "", mx2, "B")
        mn1 = mel.create_material_expression(cm, unreal.MaterialExpressionMin, -520, -300)
        mel.connect_material_expressions(mr, "", mn1, "A")
        mel.connect_material_expressions(mg, "", mn1, "B")
        mn2 = mel.create_material_expression(cm, unreal.MaterialExpressionMin, -440, -280)
        mel.connect_material_expressions(mn1, "", mn2, "A")
        mel.connect_material_expressions(mb, "", mn2, "B")
        sub = mel.create_material_expression(cm, unreal.MaterialExpressionSubtract, -360, -340)
        mel.connect_material_expressions(mx2, "", sub, "A")
        mel.connect_material_expressions(mn2, "", sub, "B")
        th = mel.create_material_expression(cm, unreal.MaterialExpressionSubtract, -290, -340)
        th.set_editor_property("const_b", 0.18)
        mel.connect_material_expressions(sub, "", th, "A")
        gain = mel.create_material_expression(cm, unreal.MaterialExpressionMultiply, -220, -340)
        gain.set_editor_property("const_b", 4.0)
        mel.connect_material_expressions(th, "", gain, "A")
        clp = mel.create_material_expression(cm, unreal.MaterialExpressionClamp, -150, -340)
        mel.connect_material_expressions(gain, "", clp, "")
        em1 = mel.create_material_expression(cm, unreal.MaterialExpressionMultiply, -80, -400)
        mel.connect_material_expressions(tb, "RGB", em1, "A")
        mel.connect_material_expressions(clp, "", em1, "B")
        emul = mel.create_material_expression(cm, unreal.MaterialExpressionScalarParameter, -150, -480)
        emul.set_editor_property("parameter_name", "GearEmissiveMul")
        emul.set_editor_property("default_value", 3.0)
        em2 = mel.create_material_expression(cm, unreal.MaterialExpressionMultiply, -10, -420)
        mel.connect_material_expressions(em1, "", em2, "A")
        mel.connect_material_expressions(emul, "", em2, "B")
        mel.connect_material_property(em2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(cm)
        eal.save_asset(core_path)
        unreal.log_warning("[10] M_XG_GearCore 作成（彩度キー emissive = 設計変更8）")
    core_mat = eal.load_asset(core_path) if eal.does_asset_exist(core_path) else None

    # AI 配下の全 StaticMesh（機体/PE/Guardian）へ MIC を張り替え（色言語 = 各自ライトで維持）
    n_core = 0
    for mp in (eal.list_assets(AI_ROOT, recursive=True) or []):
        ad = eal.find_asset_data(mp)
        if ad.asset_class_path.asset_name != "StaticMesh":
            continue
        if "/GM_" in mp:
            continue   # v10.2: 機体は 11_reimport_gears の発光マスク材が担当（案D）
        mesh2 = eal.load_asset(mp)
        folder = mp.rsplit("/", 2)[0]
        base = orm = nrm = None
        for tp2 in (eal.list_assets(folder, recursive=True) or []):
            td = eal.find_asset_data(tp2)
            if td.asset_class_path.asset_name != "Texture2D":
                continue
            nm = tp2.rsplit("/", 1)[-1].lower()
            if "normal" in nm and nrm is None:      # 🔴 "NormalGL" は "orm" を含む（真因）
                nrm = eal.load_asset(tp2)
            elif "orm" in nm and orm is None:
                orm = eal.load_asset(tp2)
            elif "color" in nm and base is None:
                base = eal.load_asset(tp2)
        if not base:
            continue
        key_name = mp.rsplit("/", 1)[-1].split(".")[0]
        if core_mat is None:
            continue
        mi_path = f"{MAT_DIR}/MI_GearCore4_{key_name}"
        if eal.does_asset_exist(mi_path):
            mi = eal.load_asset(mi_path)
        else:
            mi = at.create_asset(f"MI_GearCore4_{key_name}", MAT_DIR,
                                 unreal.MaterialInstanceConstant,
                                 unreal.MaterialInstanceConstantFactoryNew())
            mi.set_editor_property("parent", core_mat)
            mel.set_material_instance_texture_parameter_value(mi, "BaseTex", base)
            if orm:
                mel.set_material_instance_texture_parameter_value(mi, "ORMTex", orm)
            if nrm:
                mel.set_material_instance_texture_parameter_value(mi, "NormalTex", nrm)
            eal.save_loaded_asset(mi)
        sm_arr = mesh2.get_editor_property("static_materials")
        if sm_arr:
            m0 = sm_arr[0]
            if m0.get_editor_property("material_interface") != mi:
                m0.set_editor_property("material_interface", mi)
                sm_arr[0] = m0
                mesh2.set_editor_property("static_materials", sm_arr)
                eal.save_loaded_asset(mesh2)
            n_core += 1
    unreal.log_warning(f"[10] 内部発光 MIC 張り替え {n_core} メッシュ（AI 配下・彩度キー）")

    # v10.2 段差視認性（原因 = アルベド 1% で光が返らない。実測: 静止時の床輝度 7.9/255）:
    # 走路 = 反射を残したまま**光が返る**明度へ / 低床 = マットで質感差 → 境界が読める
    # 🔴 L-B 段 3 の前半（Ric 2026-11-13・docs/80 §13 の帰結 = 仕組みを PRISMFALL へ写す・値はモード別）: 走路 = 単色の材 → 石の肌理（不揃いの敷石）+ 縁の発光の線の光の溜まり。
    #    量は MPC_XGearLook の LBFloor / LBPool（C++ = XGearLookLB::TickWorld が xgear.LB のビット 16 / 32 と XGearTuning::LB::PF から書く）。
    #    🔴 既定値 0 = 前の単色の材と同じ画（色 0.055 / 0.052 / 0.075・粗さ 0.28・金属 0.45 のまま）= TITLE・エディタ・C++ が書かない世界は前のまま。
    #    PRISMFALL 法との関係: 光の溜まりは発光の線（光源）の脇だけ = 光源の法則（docs/13 §25y）の内。床の筋・濡れた床は憲法 docs/80 §2 の 2.4・2.5 で解除済み。
    #    粗さは「床」（下限）を掛けない（C-94）= 平均 0.28 のまわりの斑（0.22〜0.36）と目地だけ。
    LB_TRACK_HLSL = r"""
float2 p = Pw.xy * 0.01;
float pw = length(fwidth(p));
float2 q = p / CellM;
float2 iq = floor(q);
float2 fq = frac(q);
float d1 = 9.0; float d2 = 9.0; float2 id = float2(0.0, 0.0);
for (int j = -1; j <= 1; j++)
{
    for (int i = -1; i <= 1; i++)
    {
        float2 g = float2(i, j);
        float2 c = iq + g;
        float2 o = frac(sin(float2(dot(c, float2(127.1, 311.7)), dot(c, float2(269.5, 183.3)))) * 43758.5453);
        float2 r = g + 0.15 + 0.7 * o - fq;
        float dd = dot(r, r);
        if (dd < d1) { d2 = d1; d1 = dd; id = c; }
        else if (dd < d2) { d2 = dd; }
    }
}
float edge = (sqrt(d2) - sqrt(d1)) * CellM * 0.5;
float wj = max(JointM, 0.75 * pw);
float joint = saturate(1.0 - edge / wj) * saturate(JointM / wj);
float h = frac(sin(dot(id, float2(12.9898, 78.233))) * 43758.5453);
float2 q3 = p / 0.5 + 31.7;
float2 i3 = floor(q3); float2 f3 = frac(q3); f3 = f3 * f3 * (3.0 - 2.0 * f3);
float a0 = frac(sin(dot(i3, float2(127.1, 311.7))) * 43758.5453);
float a1 = frac(sin(dot(i3 + float2(1, 0), float2(127.1, 311.7))) * 43758.5453);
float a2 = frac(sin(dot(i3 + float2(0, 1), float2(127.1, 311.7))) * 43758.5453);
float a3 = frac(sin(dot(i3 + float2(1, 1), float2(127.1, 311.7))) * 43758.5453);
float g1 = lerp(lerp(a0, a1, f3.x), lerp(a2, a3, f3.x), f3.y);
float det = (h - 0.5) + 0.6 * (g1 - 0.5) * saturate(0.5 / max(2.0 * pw, 1e-4));
float2 ap = abs(p);
float2 qq = ap - (LoopA - LoopRC);
float dl = length(max(qq, 0.0)) + min(max(qq.x, qq.y), 0.0) - LoopRC;
float eo = abs(abs(dl) - (LoopW * 0.5 - 0.5));
float ec = min(abs(ap.x - (ChordW * 0.5 - 0.5)), abs(ap.y - (ChordW * 0.5 - 0.5)));
float e = (abs(dl) <= LoopW * 0.5) ? eo : min(eo, ec);
float pool = exp(-e / PoolM) * step(0.5, Nw.z);      // 上を向く面だけ（走路の側面の全面が光った = pf1 の枚）
return float4(det, joint, pool, 0.0);
"""

    def make_lb_track_mat(name, base_rgb, rough, metal):
        path = f"{MAT_DIR}/{name}"
        if eal.does_asset_exist(path):
            if not eal.delete_asset(path):
                raise RuntimeError(f"🔴 {name}: 既存アセットを削除できません（UE の二重起動を確認）path={path}")
        m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if m is None:
            raise RuntimeError(f"🔴 {name}: create_asset が None")
        # MPC_XGearLook（16_build_look_roughness と共用）に LBFloor / LBPool を足す（無ければ作る・ほかのスカラは残す）
        mpc_path = f"{MAT_DIR}/MPC_XGearLook"
        if eal.does_asset_exist(mpc_path):
            mpc = eal.load_asset(mpc_path)
        else:
            mpc = at.create_asset("MPC_XGearLook", MAT_DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
        assert mpc, "MPC_XGearLook を作れない / 読めない"
        params = list(mpc.get_editor_property("scalar_parameters"))
        names = [str(q.get_editor_property("parameter_name")) for q in params]
        for pn in ("LBFloor", "LBPool"):
            if pn not in names:
                q = unreal.CollectionScalarParameter()
                q.set_editor_property("parameter_name", pn)
                q.set_editor_property("default_value", 0.0)
                params.append(q)
        mpc.set_editor_property("scalar_parameters", params)
        eal.save_asset(mpc_path, only_if_is_dirty=False)

        def ex(cls_, x, y):
            return mel.create_material_expression(m, cls_, x, y)

        def k1(v, x, y):
            e_ = ex(unreal.MaterialExpressionConstant, x, y)
            e_.set_editor_property("r", float(v))
            return e_

        def k3(v, x, y):
            e_ = ex(unreal.MaterialExpressionConstant3Vector, x, y)
            e_.set_editor_property("constant", unreal.LinearColor(v[0], v[1], v[2], 1.0))
            return e_

        def mp(pn, x, y):
            e_ = ex(unreal.MaterialExpressionCollectionParameter, x, y)
            e_.set_editor_property("collection", mpc)
            e_.set_editor_property("parameter_name", pn)
            return e_

        def op(cls_, a_, b_, x, y):
            e_ = ex(cls_, x, y)
            mel.connect_material_expressions(a_, "", e_, "A")
            mel.connect_material_expressions(b_, "", e_, "B")
            return e_

        def mask(src, ch, x, y):
            e_ = ex(unreal.MaterialExpressionComponentMask, x, y)
            for c_ in "rgba":
                e_.set_editor_property(c_, c_ == ch)
            mel.connect_material_expressions(src, "", e_, "")
            return e_

        def lerp(a_, b_, t_, x, y):
            e_ = ex(unreal.MaterialExpressionLinearInterpolate, x, y)
            mel.connect_material_expressions(a_, "", e_, "A")
            mel.connect_material_expressions(b_, "", e_, "B")
            mel.connect_material_expressions(t_, "", e_, "Alpha")
            return e_
        cu = ex(unreal.MaterialExpressionCustom, -1300, 0)
        cu.set_editor_property("code", LB_TRACK_HLSL)
        cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
        cu.set_editor_property("description", "LBTrack")
        wires = [("Pw", ex(unreal.MaterialExpressionWorldPosition, -1700, 0)), ("CellM", k1(2.4, -1700, 80)), ("JointM", k1(0.02, -1700, 140)),
                 ("LoopA", k1(LOOP_A, -1700, 200)), ("LoopRC", k1(LOOP_RC, -1700, 260)), ("LoopW", k1(LOOP_W, -1700, 320)), ("ChordW", k1(CHORD_W, -1700, 380)),
                 ("PoolM", k1(0.6, -1700, 440)), ("Nw", ex(unreal.MaterialExpressionVertexNormalWS, -1700, 500))]
        ins = []
        for nm, _e in wires:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", nm)
            ins.append(ci)
        cu.set_editor_property("inputs", ins)
        for nm, e_ in wires:
            if not mel.connect_material_expressions(e_, "", cu, nm):
                raise RuntimeError(f"🔴 {name}: 入力 {nm} がつながらない")
        det, joint, pool = mask(cu, "r", -1000, -80), mask(cu, "g", -1000, 0), mask(cu, "b", -1000, 80)
        kf, kp = mp("LBFloor", -1000, 200), mp("LBPool", -1000, 280)
        jk = op(unreal.MaterialExpressionMultiply, joint, kf, -820, 20)
        # 色 = 元の色 × (1 + 量 × 0.22 × 肌理) × lerp(1, 0.6, 目地 × 量)
        val = op(unreal.MaterialExpressionAdd, k1(1.0, -820, -200), op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, det, k1(0.22, -1000, -160), -900, -140), kf, -820, -140), -700, -180)
        col = op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, k3(base_rgb, -820, -300), val, -600, -240), lerp(k1(1.0, -700, -80), k1(0.6, -700, -40), jk, -600, -60), -460, -160)
        mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
        # 粗さ = 元の粗さ + 量 × 0.14 × 肌理（0.22〜0.36 の斑）・目地は 0.6 へ
        rr = op(unreal.MaterialExpressionAdd, k1(rough, -820, 380), op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, det, k1(0.14, -1000, 420), -900, 440), kf, -820, 440), -700, 400)
        mel.connect_material_property(lerp(rr, k1(0.6, -700, 480), jk, -600, 440), "", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(k1(metal, -600, 560), "", unreal.MaterialProperty.MP_METALLIC)
        # 光の溜まり = 縁の発光の線の色 × 量 × 0.06 × exp(−距離 ÷ 0.6m)・上を向く面だけ（pf1: 0.20・全面では側面が紫の帯になった）
        em = op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, k3([0.06 * v for v in PURPLE], -820, 640), pool, -700, 660), kp, -600, 680)
        mel.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        try:
            m.set_editor_property("used_with_nanite", True)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"{name}: used_with_nanite 設定不可 {e!r}")
        mel.recompile_material(m)
        eal.save_asset(path)
        unreal.log_warning(f"[F2] L-B 段 3: 走路の材 {name} = 石の肌理 + 光の溜まり（量 = MPC_XGearLook.LBFloor / LBPool・既定 0 = 前の単色の材と同じ画）")
        return m

    m_track = make_lb_track_mat("M_F2_TrackV102", (0.055, 0.052, 0.075), 0.28, 0.45)
    m_net = make_simple_mat("M_F2_NetV102", (0.030, 0.026, 0.044), 0.75, metal=0.08)
    m_ramp = make_simple_mat("M_F2_Ramp", (0.02, 0.02, 0.03), 0.3, emis_rgb=PURPLE, emis_k=1.2)
    m_edge = make_simple_mat("M_F2_EdgeLine", (0.02, 0.01, 0.04), 0.3,
                             emis_rgb=PURPLE, emis_k=2.2)
    # v12 進行・経済層のプロキシ材（参考画像が来たらメッシュ差し替えのみ = スロット方式）
    make_simple_mat("M_XG_OrbGlow", (0.02, 0.05, 0.07), 0.25, emis_rgb=(0.30, 0.95, 1.00), emis_k=9.0)
    make_simple_mat("M_XG_Pillar", (0.00, 0.00, 0.00), 0.9, emis_rgb=(0.35, 0.95, 1.00), emis_k=14.0)
    # 🔴 v46 §1: 機雷の弦ゲート個体が**至近ブルームでクリーム色の大玉**に化けていた（9度目の球体 =
    #   dada222333.JPG）。emis 6.0 は 2.7m 球には過剰 — 至近で形（球の輪郭・暗部）が読める強度へ。
    #   危険の遠距離告知は点光 3500lm が担う（役割分担 = 近くは形・遠くは光）。docs/13 §19。
    make_simple_mat("M_XG_MineGlow", (0.05, 0.02, 0.01), 0.35, emis_rgb=(1.00, 0.35, 0.10), emis_k=1.1)
    make_simple_mat("M_XG_ParaGlow", (0.03, 0.05, 0.01), 0.3, emis_rgb=(0.62, 1.00, 0.18), emis_k=7.0)
    make_simple_mat("M_XG_ChordWall", (0.02, 0.02, 0.03), 0.5, emis_rgb=(1.00, 0.12, 0.30), emis_k=3.0)
    m_zone = {z: make_simple_mat(f"M_F1_Ore2_{z}", (0.02, 0.02, 0.03), 0.3,
                                 emis_rgb=ZONE_HUE[z], emis_k=2.8) for z in ZONE_HUE}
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

    # ---- ①走行面: プロシージャル角丸正方形ループ + 弦2本（不具合20 根治） ---------------
    lap_pts_static = []
    if TRACK_CAND == "PROC":
        n_seg = 0
        # 直線 4 本（N/E/S/W。中心 z: 上面 = 0）
        L_st = 2 * (LOOP_A - LOOP_RC)
        for label, cx, cy, yaw in (("N", 0, LOOP_A, 0), ("S", 0, -LOOP_A, 0),
                                   ("E", LOOP_A, 0, 90), ("W", -LOOP_A, 0, 90)):
            spawn_prim(f"F2_TRK_ST_{label}", CUBE, (cx * M2CM, cy * M2CM, -0.30 * M2CM),
                       (L_st * 1.02, LOOP_W, 0.6) if yaw == 0 else (LOOP_W, L_st * 1.02, 0.6),
                       mat=m_track, tags=["XG_DECK"])
            n_seg += 1
        # 角アーク 4 つ（各 90° を 6 分割）
        cc = LOOP_A - LOOP_RC
        for qi, (sx, sy, th0) in enumerate(((1, 1, 0.0), (-1, 1, 90.0),
                                            (-1, -1, 180.0), (1, -1, 270.0))):
            for k in range(6):
                a0 = math.radians(th0 + k * 15.0 + 7.5)
                px = sx * cc + LOOP_RC * math.cos(a0)
                py = sy * cc + LOOP_RC * math.sin(a0)
                seg_len = 2 * LOOP_RC * math.sin(math.radians(7.5)) * 1.35 + 4.0
                yaw = math.degrees(a0) + 90.0
                spawn_prim(f"F2_TRK_C{qi}_{k}", CUBE, (px * M2CM, py * M2CM, -0.30 * M2CM),
                           (seg_len, LOOP_W, 0.6), mat=m_track, tags=["XG_DECK"],
                           rot=(0, yaw, 0))
                n_seg += 1
        # 弦 2 本（N-S / E-W・幅 25）
        spawn_prim("F2_TRK_CHORD_NS", CUBE, (0, 0, -0.31 * M2CM),
                   (CHORD_W, 2 * LOOP_A * 0.98, 0.6), mat=m_track, tags=["XG_DECK"])
        spawn_prim("F2_TRK_CHORD_EW", CUBE, (0, 0, -0.32 * M2CM),
                   (2 * LOOP_A * 0.98, CHORD_W, 0.6), mat=m_track, tags=["XG_DECK"])
        n_seg += 2
        # v10.2 エッジライン: **全周（直線 + 角アーク）の内外縁 + 弦の縁**を発光で示す。
        # 旧実装は 4 直線の外縁のみ = 角と弦の段差が無標示だった（Ric「段差が見えません」の一因）
        def loop_edge_points(off, n_arc=8):
            """中心線から法線方向 off だけ外にずらした周回点列（角丸正方形）"""
            cc = LOOP_A - LOOP_RC
            a = LOOP_A + off
            r = LOOP_RC + off
            pts = []
            pts.append((-cc, a))
            pts.append((cc, a))
            for k in range(1, n_arc + 1):     # NE 角 90°→0°
                th = math.radians(90 - 90 * k / n_arc)
                pts.append((cc + r * math.cos(th), cc + r * math.sin(th)))
            pts.append((a, -cc))
            for k in range(1, n_arc + 1):     # SE 角 0°→−90°
                th = math.radians(-90 * k / n_arc)
                pts.append((cc + r * math.cos(th), -cc + r * math.sin(th)))
            pts.append((-cc, -a))
            for k in range(1, n_arc + 1):     # SW 角 270°→180°
                th = math.radians(270 - 90 * k / n_arc)
                pts.append((-cc + r * math.cos(th), -cc + r * math.sin(th)))
            pts.append((-a, cc))
            for k in range(1, n_arc + 1):     # NW 角 180°→90°
                th = math.radians(180 - 90 * k / n_arc)
                pts.append((-cc + r * math.cos(th), cc + r * math.sin(th)))
            return pts

        n_edge = [0]   # モジュール直下スコープのため list で可変カウンタ（nonlocal 不可）

        def emit_edge(pts, tag, close=True):
            seq = pts + [pts[0]] if close else pts
            for i in range(len(seq) - 1):
                (x0, y0), (x1, y1) = seq[i], seq[i + 1]
                d = math.hypot(x1 - x0, y1 - y0)
                if d < 0.2:
                    continue
                spawn_prim(f"F2_TRK_EDGE_{tag}_{n_edge[0]:03d}", CUBE,
                           ((x0 + x1) * 0.5 * M2CM, (y0 + y1) * 0.5 * M2CM, 0.06 * M2CM),
                           (d * 1.02, 0.6, 0.12), mat=m_edge,
                           rot=(0, math.degrees(math.atan2(y1 - y0, x1 - x0)), 0))
                n_edge[0] += 1

        emit_edge(loop_edge_points(LOOP_W / 2 - 0.5), "OUT")     # 外縁
        emit_edge(loop_edge_points(-(LOOP_W / 2 - 0.5)), "IN")   # 内縁（内側も −0.8m の段差）
        # 弦の縁（ループ内側の区間だけ = 走路上の二重線を避ける）
        y_in = LOOP_A - LOOP_W / 2 - 1.0
        for sx in (1, -1):
            emit_edge([(sx * (CHORD_W / 2 - 0.5), -y_in), (sx * (CHORD_W / 2 - 0.5), y_in)],
                      "CHNS", close=False)
            emit_edge([(-y_in, sx * (CHORD_W / 2 - 0.5)), (y_in, sx * (CHORD_W / 2 - 0.5))],
                      "CHEW", close=False)
        unreal.log(f"✅ エッジライン {n_edge[0]} 本（全周内外 + 弦 = 段差の位置を光で示す / v10.2）")
        report["track_segments"] = n_seg
        unreal.log(f"✅ 走行面 = プロシージャル（角丸正方形 a={LOOP_A:.0f} Rc={LOOP_RC:.0f} "
                   f"幅{LOOP_W:.0f} + 弦{CHORD_W:.0f}×2 = 周回 ~865m・完全幾何 = 不具合20 根治）")
        # ラップ線 = 経路の解析パラメータ化（スキャン不要・欠測ゼロ）
        per = 4 * L_st + 2 * math.pi * LOOP_RC
        step = per / LAP_N_PROC
        # 経路: 北直線西端から時計回りに距離 s → 座標
        segs = []   # (長さ, 種別, データ)
        segs.append((L_st, "st", (-(LOOP_A - LOOP_RC), LOOP_A, 1, 0)))       # N: 西→東
        segs.append((math.pi / 2 * LOOP_RC, "arc", (cc, cc, 90.0, -1)))       # NE 角: 90°→0°
        segs.append((L_st, "st", (LOOP_A, LOOP_A - LOOP_RC, 0, -1)))          # E: 北→南
        segs.append((math.pi / 2 * LOOP_RC, "arc", (cc, -cc, 0.0, -1)))       # SE 角
        segs.append((L_st, "st", (LOOP_A - LOOP_RC, -LOOP_A, -1, 0)))         # S: 東→西
        segs.append((math.pi / 2 * LOOP_RC, "arc", (-cc, -cc, 270.0, -1)))    # SW 角
        segs.append((L_st, "st", (-LOOP_A, -(LOOP_A - LOOP_RC), 0, 1)))       # W: 南→北
        segs.append((math.pi / 2 * LOOP_RC, "arc", (-cc, cc, 180.0, -1)))     # NW 角
        s_acc = 0.0
        for i in range(LAP_N_PROC):
            s = i * step
            t = s
            for ln, kind, d in segs:
                if t <= ln:
                    if kind == "st":
                        x0, y0, dx, dy = d
                        lap_pts_static.append((x0 + dx * t, y0 + dy * t))
                    else:
                        ax, ay, a0deg, sgn = d
                        adeg = a0deg + sgn * math.degrees(t / LOOP_RC)
                        lap_pts_static.append((ax + LOOP_RC * math.cos(math.radians(adeg)),
                                               ay + LOOP_RC * math.sin(math.radians(adeg))))
                    break
                t -= ln
        report["track"] = "PROC"
    road_z = 0.0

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
                          # 🔴 v11.2: unreal.Color の位置引数は (b, g, r, a) = R/B が入れ替わる
                          ("light_color", unreal.Color(r=int(SKY["sun_color"][0] * 255),
                                                       g=int(SKY["sun_color"][1] * 255),
                                                       b=int(SKY["sun_color"][2] * 255), a=255)),
                          ("contact_shadow_length", 0.06)], "Sun")
            # 🔴 v12 追加裁定（2026-08-17）: ここも位置引数の取り違えで **roll に pitch・pitch に yaw**
            #    が入っていた（sun_pitch -18° が効かず pitch +40° = 下から上を照らしていた）。
            #    「バグで偶然できた光環境を仕様にしない」= Ric 裁定 → キーワード指定に是正。
            a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=SKY["sun_pitch"],
                                                yaw=SKY["sun_yaw"]), False)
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
                           unreal.LinearColor(*SKY["fog_color"], 1.0)),
                          # v11.2: 光条の土台（ライト側の VolumetricScatteringIntensity と対）
                          # 🔴 実測（UE5.7）: プロパティ名は `enable_volumetric_fog`。
                          #    `volumetric_fog` は存在せず silent に無視されていた
                          ("enable_volumetric_fog", SKY["vol_fog"]),
                          ("volumetric_fog_extinction_scale", SKY["vol_extinction"]),
                          ("volumetric_fog_distance", SKY["vol_distance"]),
                          ("volumetric_fog_scattering_distribution", SKY["vol_scatter_dist"]),
                          ("volumetric_fog_albedo",
                           unreal.Color(r=int(SKY["vol_albedo"][0] * 255),
                                        g=int(SKY["vol_albedo"][1] * 255),
                                        b=int(SKY["vol_albedo"][2] * 255), a=255)),
                          ("volumetric_fog_near_fade_in_distance", SKY["vol_near_fade"])], "Fog")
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
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src v9.2-f2b をビルドしてから実行"
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    if starts:
        starts[0].set_actor_location(unreal.Vector(0, -90 * M2CM, 300), False, False)
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, -90 * M2CM, 300),
                                   # v11.2: 同じ取り違え（真上を向く PlayerStart）→ yaw に修正
                                   unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0))
    PLANE_M = 760.0
    half = PLANE_M / 2.0 * M2CM
    for label, loc, scale in [
        ("F2_Wall_N", (0,  half, 2000), (PLANE_M + 2, 1.0, 40.0)),
        ("F2_Wall_S", (0, -half, 2000), (PLANE_M + 2, 1.0, 40.0)),
        ("F2_Wall_E", ( half, 0, 2000), (1.0, PLANE_M + 2, 40.0)),
        ("F2_Wall_W", (-half, 0, 2000), (1.0, PLANE_M + 2, 40.0)),
    ]:
        spawn_prim(label, CUBE, loc, scale, hidden=True, tags=["XG_WALL"])
    spawn_prim("F2_TRACK_NET", CUBE, (0, 0, (NET_Z_M - 0.3) * M2CM), (PLANE_M, PLANE_M, 0.6),
               mat=m_net, tags=["XG_DECK"])

    # ---- トレース/リロード ------------------------------------------------------------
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

    # ---- ②塔 T-B（東プラザ）+ 螺旋の不可視スムーズリボン（不具合21） -------------------
    dish_z = NET_Z_M
    wps_local, meta = twr.waypoints_for_build(TWR_GLB, TWR_S)
    n_tongue = 4 if len(wps_local) > 8 else 1
    tw = eas.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(TWR_POS_M[0] * M2CM, TWR_POS_M[1] * M2CM,
                      (dish_z - meta["lo_h"] * TWR_S) * M2CM),
        unreal.Rotator(0, 0, 0))
    tw.set_actor_label("F2_TWR_SPIRAL_01")
    tw.static_mesh_component.set_static_mesh(twr_mesh)
    tw.set_actor_scale3d(unreal.Vector(TWR_S, TWR_S, TWR_S))
    tw.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    unreal.log(f"✅ TWR_SPIRAL_01 = T-B ({TWR_POS_M[0]:.0f}, {TWR_POS_M[1]:.0f}) プラザ z={dish_z:.1f}m")
    reload_level()

    # 写像投票（実トレース）
    MAPPINGS = {"+x+y": (1, 1), "+x-y": (1, -1), "-x+y": (-1, 1), "-x-y": (-1, -1)}
    sample = [w for w in wps_local if 12.0 < w[0] <= TWR_LANE_TOP_Z][::4][:20]
    votes = {}
    for name, (sx, sy) in MAPPINGS.items():
        nv = 0
        for z, xp, yp in sample:
            hz = bracket_trace_z(TWR_POS_M[0] + sx * xp, TWR_POS_M[1] + sy * yp, dish_z + z)
            if hz is not None and abs(hz - (dish_z + z)) < 4.0:
                nv += 1
        votes[name] = nv
    best = max(votes, key=votes.get)
    unreal.log_warning(f"[10] 写像投票 {votes} → 採用 {best}")
    SX, SY = MAPPINGS[best]

    def to_world(xp, yp):
        return TWR_POS_M[0] + SX * xp, TWR_POS_M[1] + SY * yp

    # 螺旋リボン: 本螺旋チェイン全点 → z を移動平均（窓5）で平滑化 → 不可視スラブ列
    # 実測（docs/25 §8e）: 原本レーンは >35° が 2 区間・単区間段差 0.86m = 人間入力では停止する
    chains = twr.strand_chains(twr.analyze(TWR_GLB), TWR_S)
    main_ch = max(chains, key=lambda c: c[-1][0] - c[0][0])
    main_ch = [c for c in main_ch if c[0] <= TWR_LANE_TOP_Z + 2.0]
    zs = [c[0] for c in main_ch]
    zs_s = []
    for i in range(len(zs)):
        w0 = max(0, i - 2)
        w1 = min(len(zs), i + 3)
        zs_s.append(sum(zs[w0:w1]) / (w1 - w0))
    n_rib = 0
    rib_max_pitch = 0.0
    RIB_W = 8.0     # 幅 8m（蛇行ノイズの振れ幅を吸収。5.5 では横落ちが実測で発生）
    for i in range(len(main_ch) - 1):
        za, xa, ya = zs_s[i], *to_world(main_ch[i][1], main_ch[i][2])
        zb, xb, yb = zs_s[i + 1], *to_world(main_ch[i + 1][1], main_ch[i + 1][2])
        run = math.hypot(xb - xa, yb - ya)
        if run < 0.3:
            continue
        pitchd = math.degrees(math.atan2(zb - za, run))
        yawd = math.degrees(math.atan2(yb - ya, xb - xa))
        rib_max_pitch = max(rib_max_pitch, abs(pitchd))
        seg_l = math.hypot(run, zb - za)
        spawn_prim(f"F2_RIB_{n_rib:03d}", CUBE,
                   ((xa + xb) * 0.5 * M2CM, (ya + yb) * 0.5 * M2CM,
                    (dish_z + (za + zb) * 0.5 + 0.35 - 0.125) * M2CM),
                   (seg_l * 1.3, RIB_W, 0.25), mat=None, hidden=True,
                   rot=(pitchd, yawd, 0))
        # 不可視エッジレール（横落ち防止の手すり = 実プレイヤーの登坂も安定させる）。
        # ⚠ 最初の 4 分節はレールなし = 橋からの側面進入口（レールが入口を塞いだ実測への対策）
        if i >= 4:
            pdx, pdy = -(yb - ya) / run, (xb - xa) / run
            for sgn in (1.0, -1.0):
                spawn_prim(f"F2_RIBRAIL_{n_rib:03d}_{'L' if sgn > 0 else 'R'}", CUBE,
                           ((((xa + xb) * 0.5) + sgn * pdx * RIB_W * 0.5) * M2CM,
                            (((ya + yb) * 0.5) + sgn * pdy * RIB_W * 0.5) * M2CM,
                            (dish_z + (za + zb) * 0.5 + 0.35 + 0.35) * M2CM),
                           (seg_l * 1.3, 0.3, 0.7), mat=None, hidden=True,
                           rot=(pitchd, yawd, 0))
        n_rib += 1
    report["ribbon"] = n_rib
    unreal.log_warning(f"[10] 螺旋スムーズリボン {n_rib} 分節 幅{RIB_W:.0f}m + エッジレール"
                       f"（移動平均窓5・最大勾配 {rib_max_pitch:.1f}° ≤35 / 不可視二層）")

    # 進入スロープ 2 基 + 塔マーカー（従来どおり・リボン上を通る）
    s_start_l = wps_local[n_tongue]
    tongue = min(wps_local[:n_tongue],
                 key=lambda w: math.hypot(w[1] - s_start_l[1], w[2] - s_start_l[2]))
    tz, txp, typ = tongue
    twx, twy = to_world(txp, typ)
    ccx, ccy = to_world(meta["center"][0], meta["center"][1])
    odx, ody = twx - ccx, twy - ccy
    olen = math.hypot(odx, ody) or 1.0
    odx, ody = odx / olen, ody / olen
    pitch = math.degrees(math.atan2(tz, 9.0))
    spawn_prim("F2_RAMP_ENTRY", CUBE,
               ((twx + odx * 4.5) * M2CM, (twy + ody * 4.5) * M2CM,
                (dish_z + tz * 0.5 - 0.15) * M2CM),
               (9.0 * 1.15, 10.0, 0.3), mat=m_ramp,
               rot=(-pitch, math.degrees(math.atan2(ody, odx)), 0))
    tex, tey = twx, twy
    ssx, ssy = to_world(s_start_l[1], s_start_l[2])
    b_run = math.hypot(ssx - tex, ssy - tey)
    b_rise = s_start_l[0] - tz
    b_pitch = math.degrees(math.atan2(b_rise, b_run))
    b_yaw = math.degrees(math.atan2(ssy - tey, ssx - tex))
    b_len = math.hypot(b_run, b_rise)
    # 橋は 10m 幅 + 不可視サイドレール（実測: 蛇行で橋の途中から滑落 → 橋下で立ち往生した）
    spawn_prim("F2_RAMP_TERRACE", CUBE,
               ((tex + ssx) * 0.5 * M2CM, (tey + ssy) * 0.5 * M2CM,
                (dish_z + (tz + s_start_l[0]) * 0.5 - 0.15) * M2CM),
               (b_len * 1.08, 10.0, 0.3), mat=m_ramp, rot=(b_pitch, b_yaw, 0))
    # レールは橋の 25%〜100% 区間のみ（全長だとランプ→橋の合流点に横棒として垂れて塞ぐ実測）
    bpx, bpy = -(ssy - tey) / (b_run or 1.0), (ssx - tex) / (b_run or 1.0)
    rc_t = 0.625
    for sgn in (1.0, -1.0):
        spawn_prim(f"F2_RAMP_RAIL_{'L' if sgn > 0 else 'R'}", CUBE,
                   ((tex + (ssx - tex) * rc_t + sgn * bpx * 5.0) * M2CM,
                    (tey + (ssy - tey) * rc_t + sgn * bpy * 5.0) * M2CM,
                    (dish_z + tz + b_rise * rc_t + 0.45) * M2CM),
                   (b_len * 0.75, 0.3, 0.9), mat=None, hidden=True,
                   rot=(b_pitch, b_yaw, 0))
    # 進入路: スポーン（弦上）→ 塔基部を南から迂回 → 舌部（直進ボットが基部 footprint を
    # 貫通してスタックした実測への対策 = 迂回 WP 2 点を前置）
    approach = [(0.0, 150.0, -55.0, True),
                (0.0, TWR_POS_M[0] + 30.0, -70.0, True),
                (0.0, twx + odx * 25.0, twy + ody * 25.0, True),
                (tz * 0.4, twx + odx * 8.0, twy + ody * 8.0, False)]
    tongue_wps = [(tz, tex, tey, False)]
    bridge_wps = [(tz + b_rise * k / 7.0, tex + (ssx - tex) * k / 7.0,
                   tey + (ssy - tey) * k / 7.0, False) for k in range(1, 7)]
    spiral_wps = [(z, *to_world(xp, yp), True) for z, xp, yp in wps_local[n_tongue:-1]
                  if z <= TWR_LANE_TOP_Z]
    all_wps = approach + tongue_wps + bridge_wps + spiral_wps
    baked = 0
    for i, (z, wx, wy, do_refine) in enumerate(all_wps):
        zz = dish_z + z
        if do_refine:
            hz = bracket_trace_z(wx, wy, zz)
            if hz is not None:
                zz = hz
        tp = eas.spawn_actor_from_class(unreal.TargetPoint,
                                        unreal.Vector(wx * M2CM, wy * M2CM, (zz + 1.0) * M2CM),
                                        unreal.Rotator(0, 0, 0))
        tp.set_actor_hidden_in_game(True)   # v10 タスク3: マーカーの矢印スプライトを非表示
        tp.set_actor_label(f"F2_TWRWP_{i:03d}")
        tp.set_editor_property("tags", [unreal.Name("XG_TWRWP"), unreal.Name(f"I_{i}")])
        baked += 1
    report["twrwp"] = baked

    # ---- ラップマーカー（PROC = 解析座標そのまま / glb = 従来スキャンは温存不要のため省略）---
    for i, (x, y) in enumerate(lap_pts_static):
        tp = eas.spawn_actor_from_class(unreal.TargetPoint,
                                        unreal.Vector(x * M2CM, y * M2CM, 1.0 * M2CM),
                                        unreal.Rotator(0, 0, 0))
        tp.set_actor_hidden_in_game(True)   # v10 タスク3
        tp.set_actor_label(f"F2_LAPWP_{i:03d}")
        tp.set_editor_property("tags", [unreal.Name("XG_LAPWP"), unreal.Name(f"I_{i}")])
    report["lapwp"] = len(lap_pts_static)

    # ---- ③第2段: SCN 外縁配列 --------------------------------------------------------
    n_scn = 0
    if scn_mesh:
        for i in range(SCN_N):
            ang = 2 * math.pi * i / SCN_N + math.pi / SCN_N
            # 塔方位（東 0°）±30° は欠番 = 塔プラザへの回廊（SCN 柵が塔を塞いだ実測への対策。
            # 開口はゲート的に読める = 景観の門戸）
            adeg = (math.degrees(ang) + 180.0) % 360.0 - 180.0
            if abs(adeg) < 30.0:
                continue
            x, y = SCN_R * math.cos(ang), SCN_R * math.sin(ang)
            yaw = math.degrees(ang) + 180.0 + (4.0 if i % 2 == 0 else -4.0)  # 前面を走路へ・決定論の揺らぎ
            a = eas.spawn_actor_from_class(unreal.StaticMeshActor,
                                           unreal.Vector(x * M2CM, y * M2CM, NET_Z_M * M2CM),
                                           unreal.Rotator(roll=0, pitch=0, yaw=yaw))
            a.set_actor_label(f"F2_SCN_{i:02d}")
            a.static_mesh_component.set_static_mesh(scn_mesh)
            a.set_actor_scale3d(unreal.Vector(SCN_S, SCN_S, SCN_S))
            a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
            n_scn += 1
    report["scn"] = n_scn

    # ---- ③第2段: GATE ×3（MI 紫マゼンタ補正 = メッシュ無加工） ------------------------
    n_gate = 0
    gate_mi = None
    if gate_mesh:
        glo, ghi = glb_bounds(GATE_GLB)
        gate_bottom = glo[1]          # glTF y-min → UE z-min
        # 元マテリアル → MIC 子を作って baseColorFactor を紫マゼンタへ（§4c / §7z-4）
        try:
            src_mat = None
            for p in (eal.list_assets(F2_DIR, recursive=True) or []):
                ad = eal.find_asset_data(p)
                if ad.asset_class_path.asset_name in ("Material", "MaterialInstanceConstant") \
                        and "LND_GATE" in p.upper():
                    src_mat = eal.load_asset(p)
                    break
            if src_mat:
                mi_path = f"{MAT_DIR}/MI_F2_Gate_Magenta"
                if eal.does_asset_exist(mi_path):
                    gate_mi = eal.load_asset(mi_path)
                else:
                    gate_mi = at.create_asset("MI_F2_Gate_Magenta", MAT_DIR,
                                              unreal.MaterialInstanceConstant,
                                              unreal.MaterialInstanceConstantFactoryNew())
                    gate_mi.set_editor_property("parent", src_mat)
                    ok_p = False
                    for pname in ("baseColorFactor", "Base Color Factor", "BaseColor",
                                  "base_color_factor", "Color"):
                        try:
                            mel.set_material_instance_vector_parameter_value(
                                gate_mi, pname, unreal.LinearColor(*MAGENTA, 1.0))
                            ok_p = True
                            unreal.log(f"✅ GATE MI 紫補正 param='{pname}'")
                            break
                        except Exception:  # noqa: BLE001
                            continue
                    if not ok_p:
                        unreal.log_warning("[10] GATE MI: baseColor パラメータ名が一致せず — "
                                           "紫ライトのみで表現（実見で判定）")
                    eal.save_loaded_asset(gate_mi)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"[10] GATE MI 作成失敗: {e!r} — 紫ライトのみ")
        for label, gx, gy, gyaw, gS in GATES:
            a = eas.spawn_actor_from_class(
                unreal.StaticMeshActor,
                unreal.Vector(gx * M2CM, gy * M2CM, (road_z - gate_bottom * gS) * M2CM),
                unreal.Rotator(roll=0, pitch=0, yaw=gyaw))
            a.set_actor_label(label)
            a.static_mesh_component.set_static_mesh(gate_mesh)
            a.set_actor_scale3d(unreal.Vector(gS, gS, gS))
            a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
            if gate_mi:
                a.static_mesh_component.set_material(0, gate_mi)
            li = eas.spawn_actor_from_class(unreal.PointLight,
                                            unreal.Vector(gx * M2CM, gy * M2CM,
                                                          (road_z + 0.35 * gS) * M2CM),
                                            unreal.Rotator(0, 0, 0))
            li.set_actor_label(label + "_light")
            lc = li.get_editor_property("point_light_component")
            try_props(lc, [("intensity", LANDMARK_LM),   # v62-8 §3: 4000 → 1200（視線ライトへ集約）
                           ("light_color", unreal.Color(r=int(MAGENTA[0] * 255), g=int(MAGENTA[1] * 255),
                                        b=int(MAGENTA[2] * 255), a=255)),
                           ("attenuation_radius", 4500.0), ("cast_shadows", False)], label)
            n_gate += 1
    report["gates"] = n_gate

    # ---- ③第2段: 管轄 nest + Guardian ×3 --------------------------------------------
    def find_mesh(key):
        for p in (eal.list_assets(AI_ROOT, recursive=True) or []):
            if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh" \
                    and key.upper() in p.upper():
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

    warden_cls = unreal.load_class(None, WARDEN_CLASS)
    n_guard = 0
    for z, nx, ny, key in JR:
        mesh = find_mesh(key)
        if not mesh:
            unreal.log_warning(f"🔴 {key} 未インポート（02 実行済みプロジェクトが前提）— Guardian {z} スキップ")
            continue
        gz = trace_z(nx + GUARD_PATROL_R, ny)
        gz = gz if gz is not None else road_z
        w = eas.spawn_actor_from_class(
            warden_cls, unreal.Vector((nx + GUARD_PATROL_R) * M2CM, ny * M2CM, (gz + 6.15) * M2CM),
            unreal.Rotator(0, 0, 0))
        w.set_actor_label(f"F2_GUARDIAN_{z}_{key}")
        w.get_editor_property("mesh").set_static_mesh(mesh)
        set_prop(w, ["model_key"], key, key)   # v11: スケルタル資産の在処（/Game/XGear/AI/<KEY>/skel）
        set_prop(w, ["patrol_center"], unreal.Vector(nx * M2CM, ny * M2CM, 0), key)
        set_prop(w, ["territorial", "b_territorial"], True, key)
        set_prop(w, ["jurisdiction_radius_m"], JR_RADIUS, key)
        set_prop(w, ["patrol_radius_m"], GUARD_PATROL_R, key)
        set_prop(w, ["aggro_range_m"], GUARD_AGGRO_R, key)
        hue = ZONE_HUE[z]
        li = eas.spawn_actor_from_class(unreal.PointLight,
                                        unreal.Vector(nx * M2CM, ny * M2CM, (road_z + 8) * M2CM),
                                        unreal.Rotator(0, 0, 0))
        li.set_actor_label(f"F2_ZONE_{z}_light")
        lc = li.get_editor_property("point_light_component")
        try_props(lc, [("intensity", LANDMARK_LM),   # v62-8 §3: 4000 → 1200（視線ライトへ集約）
                       ("light_color", unreal.Color(r=int(hue[0] * 255), g=int(hue[1] * 255),
                                        b=int(hue[2] * 255), a=255)),
                       ("attenuation_radius", 2400.0), ("cast_shadows", False)], z)
        n_guard += 1
    report["guardians"] = n_guard

    # ---- ③第2段: PE + cry1 + クリスタル ----------------------------------------------
    mob_cls = unreal.load_class(None, MOB_CLASS)
    n_pe = 0
    for label, key, px, py in PE_PLACEMENT:
        mesh = find_mesh(key)
        if not mesh:
            continue
        hp, drop, rpmn = PE_TIER[key]
        gz = trace_z(px, py)
        gz = gz if gz is not None else NET_Z_M
        e = eas.spawn_actor_from_class(mob_cls, unreal.Vector(px * M2CM, py * M2CM, (gz + 1.0) * M2CM),
                                       # v11.2: 同じ取り違えで PE も pitch が振られていた（実行時に
                                       # 向きを上書きするため目立たなかった）→ yaw に修正
                                       unreal.Rotator(roll=0.0, pitch=0.0,
                                                      yaw=(px * 7 + py * 13) % 360))
        e.set_actor_label(label)
        e.set_editor_property("model_key", key)
        e.get_editor_property("mesh").set_static_mesh(mesh)
        set_prop(e, ["destructible", "b_destructible"], True, key)
        set_prop(e, ["health_max"], hp, key)
        set_prop(e, ["drop_crystals"], drop, key)
        set_prop(e, ["fake_rp_mn", "fake_rpmn"], rpmn, key)
        n_pe += 1
    report["point_enemies"] = n_pe

    n_cry = 0
    n_statue = 0
    if cry_mesh:
        for sid, cx2, cy2, h_m, zone in CRY_LANDMARKS:
            # 🔴 v11.2 真因修正: `unreal.Rotator(0, yaw, 0)` は **yaw が pitch に入る**
            #    （位置引数は roll, pitch, yaw）。6 基すべてが傾き、うち 3 基が逆さだった。
            #    → キーワード指定に統一する（docs/16 §8l に罠として記録）
            yaw_deg = (cx2 * 11 + cy2 * 3) % 360
            rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_deg)
            gz = trace_z(cx2, cy2)
            gz = gz if gz is not None else NET_Z_M
            use_statue = sid in statue_mesh
            if use_statue:
                # 像: 原点が bbox 中心 → 接地は 地面 + 全高/2。大きさはクリスタルと同程度（同じ h_m）
                k = h_m / STATUE_RAW_H
                az = gz + h_m * 0.5
            else:
                k = h_m / CRY_RAW_H
                az = gz - 0.15 - CRY_LO_Z * k
            a = eas.spawn_actor_from_class(unreal.StaticMeshActor,
                                           unreal.Vector(cx2 * M2CM, cy2 * M2CM, az * M2CM), rot)
            a.set_actor_label(f"F2_SLOT_{sid}")
            a.static_mesh_component.set_static_mesh(statue_mesh[sid] if use_statue else cry_mesh)
            a.set_actor_scale3d(unreal.Vector(k, k, k))
            if use_statue:
                n_statue += 1
                unreal.log_warning(
                    f"[10] 差し替え {sid}: 逆さクリスタル → 像 {STATUE_GLB[sid][0]}"
                    f"（全高 {h_m:.1f}m / scale {k:.2f} / 接地 z={az:.1f}m / yaw {yaw_deg:.0f}°）")
            a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
            a.set_editor_property("tags", [unreal.Name("F2_SLOT"), unreal.Name(sid)])
            hue = ZONE_HUE.get(zone, ZONE_HUE["NEUTRAL"])
            li = eas.spawn_actor_from_class(unreal.PointLight,
                                            unreal.Vector(cx2 * M2CM, cy2 * M2CM, (gz + 6) * M2CM),
                                            unreal.Rotator(0, 0, 0))
            li.set_actor_label(f"F2_SLOT_{sid}_light")
            lc = li.get_editor_property("point_light_component")
            try_props(lc, [("intensity", LANDMARK_LM),   # v62-8 §3: 4000 → 1200（視線ライトへ集約）
                           ("light_color", unreal.Color(r=int(hue[0] * 255), g=int(hue[1] * 255),
                                        b=int(hue[2] * 255), a=255)),
                           ("attenuation_radius", 2400.0), ("cast_shadows", False)], sid)
            n_cry += 1
    report["cry_landmarks"] = n_cry
    report["statues"] = n_statue

    # 🔴 v45.1（Ric 裁定 2026-08-28 案B）: レベル配置クリスタル（LOOP + CHORD 3 + TWRTOP 3 = 75）
    #   を全廃。フィールド拾得物 = セムテックス + 承認済みアイテム枠のみ（灰球 = v45 §2 の正体）。
    #   再構築時の F2_* 全削除で旧 F2_CRY_* も消える（0 の機械証明は [FEAT] census 側）。
    report["crystals"] = 0

    # ---- v10 タスク6: 塔を Nanite 化（描画二層 = 見た目 Nanite / 当たりはリボン+ランプ+ネット。
    #      マーカー・投票・リボンは実面で焼き付け済みのため、最後に切り替える） ---------------
    try:
        ns = twr_mesh.get_editor_property("nanite_settings")
        if not ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", True)
            unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)                 .set_nanite_settings(twr_mesh, ns, True)
            eal.save_loaded_asset(twr_mesh)
            unreal.log_warning("[10] 塔 1.95M tris を Nanite 化（トレースは fallback + リボンで成立）")
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"[10] 塔 Nanite 化失敗: {e!r}")

    # ---- v10 タスク6: 配置ライトの距離カリング -----------------------------------------
    n_cull = 0
    for a in list(eas.get_all_level_actors()):
        if not a.get_actor_label().startswith("F2_"):
            continue
        try:
            lc = a.get_editor_property("point_light_component")
        except Exception:  # noqa: BLE001
            continue
        try:
            lc.set_editor_property("max_draw_distance", 35000.0)     # 350m
            lc.set_editor_property("max_distance_fade_range", 6000.0)
            n_cull += 1
        except Exception:  # noqa: BLE001
            pass
    unreal.log_warning(f"[10] ライト距離カリング {n_cull} 灯（350m + fade 60m）")

    # ---- カウント検証 ---------------------------------------------------------------
    unreal.log_warning("=== 10 カウント検証（v4 / manifest 3.2 と同値） ===")
    # ---- v14 C-1 停電: 環境発光へ **一括タグ付け**（XG_ENVLIGHT）-------------------------
    # 🔴 停電で消えるのは「場の光」だけ。**機体の光・前照灯・封鎖壁は消さない**
    #    （見えない壁は理不尽 = docs/26「閉じ込め即死の禁止」の精神）。
    # 個々の spawn 箇所にタグを撒くのではなく、**構築の最後に一度だけ**掃く = 撒き漏れが構造的に起きない。
    n_env = 0
    for a in (eas.get_all_level_actors() or []):
        try:
            lbl = a.get_actor_label()
        except Exception:  # noqa: BLE001
            continue
        cls = a.get_class().get_name()
        is_env_light = cls in ("PointLight", "SpotLight", "RectLight")
        is_edge = lbl.startswith("F2_TRK_EDGE_")
        if not (is_env_light or is_edge):
            continue
        tags = [str(x) for x in (a.get_editor_property("tags") or [])]
        if "XG_ENVLIGHT" not in tags:
            tags.append("XG_ENVLIGHT")
            a.set_editor_property("tags", [unreal.Name(x) for x in tags])
        n_env += 1
    report["envlight"] = n_env
    unreal.log_warning(f"[10] v14 停電対象に XG_ENVLIGHT を付与: {n_env} 体"
                       "（環境ライト + 走路エッジライン / 封鎖壁と機体光は対象外）")

    # 🔴 v26: 期待値は**表の行数から出す**。リテラルで持つと、表を増やしたときに
    #    片方だけ更新されて検査が嘘になる。実際に v25 で `PE_PLACEMENT` を 10 → 20 へ
    #    増やしたのに期待値が 10 のまま残り、**以後の 10_build_f2 は毎回 FAIL していた**
    #    （v26 の冷ランで発覚 = `--skip-content` を付けたランでは踏めない経路）。
    #    docs/13 §13「固定長ハードコードの同型事故」の適用。
    #    ⚠ 同語反復ではない: 配置ループは `if not mesh: continue` で黙って飛ばすので、
    #      「計画した数（表の行数）＝ 実際に置けた数」の突合は依然として意味を持つ。
    want = dict(track_segments=30, lapwp=LAP_N_PROC, scn=14,
                gates=len(GATES), guardians=3,
                point_enemies=len(PE_PLACEMENT), cry_landmarks=len(CRY_LANDMARKS))
    # scn 14 = 16 − 塔回廊欠番 2 ／ guardians 3 = 管轄数（nest は関数内で構成）
    ok_all = True
    for k2, wv in want.items():
        got = report.get(k2, 0)
        ok = got == wv
        ok_all = ok_all and ok
        unreal.log(f"{k2}: {got}/{wv} {'OK' if ok else '🔴 NG'}")
    unreal.log(f"twrwp: {report['twrwp']} / ribbon: {report['ribbon']} / crystals: {report['crystals']}"
               f" / envlight: {report.get('envlight', 0)}")
    if report.get("envlight", 0) < 50:
        unreal.log_error(f"🔴 XG_ENVLIGHT が {report.get('envlight', 0)} 体しかない"
                         "（エッジライン数百 + 環境ライト十数体が期待値）— 停電が効かない")
    if not ok_all:
        unreal.log_error("🔴 カウント不一致あり — 上の NG 行を CC へ")

except Exception:  # noqa: BLE001
    build_error = traceback.format_exc()
    unreal.log_error("🔴 構築中に例外（保存は実行される）:\n" + build_error)
finally:
    les.save_current_level()
    if build_error:
        unreal.log_error("=== 10_build_f2 v4 END（🔴 例外あり — トレースバックを CC へ） ===")
    else:
        unreal.log_warning("=== 10_build_f2 v4 END（正常終了・保存済み） ===")
        unreal.log("次: ready --field f2 --lookdev --lap-bot --bot-noise で二種検証（docs/25 §8d）")
