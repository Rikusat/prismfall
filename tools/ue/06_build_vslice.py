"""
06_build_vslice.py — 縦切り V1 レベル XGear_VSlice の構築（docs/15 / UE エディタで実行）

🔴 前提: cpp_src **v5** をビルド済みであること（XGearVSGameMode / XGearWarden / XGearPickup を配置するため）。
構成: F-0 と同じ床/グリッド/不可視壁 + WARDEN 1体（巡回リング 60m）+ クラッシュダミー 5 + クリスタル 12。
04 v4 の教訓適用: try/finally で必ず保存 / 使用 API は棚卸し済みのもののみ（04 末尾コメント参照）。
"""

import math
import traceback

import unreal

LEVEL = "/Game/XGear/Maps/XGear_VSlice"
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
MAT_DIR = "/Game/XGear/Materials"
GM_CLASS = "/Script/XGear5.XGearVSGameMode"
WARDEN_CLASS = "/Script/XGear5.XGearWarden"
DUMMY_CLASS = "/Script/XGear5.XGearClashDummy"
PICKUP_CLASS = "/Script/XGear5.XGearPickup"
WARDEN_MESH_DIR = "/Game/XGear/AI/SEN_CRUSHER_WARDEN"

FIELD_M = 200.0
GRID_M = 10.0
WALL_H_M = 20.0
WARDEN_RING_M = 60.0        # XGearTuning.WardenPatrolRadiusM と同値
DUMMY_RING_M = 25.0
DUMMY_COUNT = 5             # docs/15 §4（要調整枠）
CRYSTAL_COUNT = 12          # docs/15 §4（要調整枠）
M2CM = 100.0

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary

unreal.log_warning("=== 06_build_vslice v2 START ===")

# レベル（冪等: VS_ アクタを消して再構築）
if eal.does_asset_exist(LEVEL):
    les.load_level(LEVEL)
    removed = 0
    for a in list(eas.get_all_level_actors()):
        if a.get_actor_label().startswith("VS_"):
            eas.destroy_actor(a)
            removed += 1
    unreal.log(f"既存レベルを再構築（VS_ アクタ {removed} 体を削除）")
else:
    assert les.new_level_from_template(LEVEL, TEMPLATE), "テンプレートからのレベル作成に失敗"
    for a in list(eas.get_all_level_actors()):
        if a.get_actor_label() == "Floor":
            eas.destroy_actor(a)

# PIE を Standalone / 1人へ（実行実績あり）
try:
    ps = unreal.get_default_object(unreal.LevelEditorPlaySettings)
    ps.set_editor_property("play_net_mode", unreal.PlayNetMode.PIE_STANDALONE)
    ps.set_editor_property("play_number_of_clients", 1)
    unreal.log("✅ PIE 設定を Standalone / 1人 に強制しました")
except Exception as e:  # noqa: BLE001
    unreal.log_warning(f"PIE 設定の自動変更に失敗: {e!r} → 手動で設定")

build_error = None
try:
    # GameMode / PlayerStart（先頭側 = 04 v4 の教訓）
    gm_cls = unreal.load_class(None, GM_CLASS)
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src v5 をビルドしてから実行すること"
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    if starts:
        starts[0].set_actor_location(unreal.Vector(0, -70.0 * M2CM, 150), False, False)
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, -70.0 * M2CM, 150),
                                   unreal.Rotator(0, 90, 0))
    unreal.log("✅ GameMode = XGearVSGameMode / PlayerStart (0, -70m)")

    # 床 + グリッド材（04 で生成済みの M_XGear_Grid を再利用）+ 不可視壁
    grid_mat = eal.load_asset(f"{MAT_DIR}/M_XGear_Grid")
    assert grid_mat, "M_XGear_Grid が無い — 04_build_v0_field.py を先に一度実行すること"
    PLANE = eal.load_asset("/Engine/BasicShapes/Plane")
    CUBE = eal.load_asset("/Engine/BasicShapes/Cube")

    def spawn_smesh(label, mesh, loc, scale, material=None, hidden=False):
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
        a.set_actor_label(label)
        a.static_mesh_component.set_static_mesh(mesh)
        a.set_actor_scale3d(unreal.Vector(*scale))
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        if material:
            a.static_mesh_component.set_material(0, material)
        if hidden:
            a.set_actor_hidden_in_game(True)
        return a

    spawn_smesh("VS_Floor", PLANE, (0, 0, 0), (FIELD_M, FIELD_M, 1.0), material=grid_mat)
    half = FIELD_M / 2.0 * M2CM
    wz = WALL_H_M / 2.0 * M2CM
    for label, loc, scale in [
        ("VS_Wall_N", (0,  half + 50, wz), (FIELD_M + 2, 1.0, WALL_H_M)),
        ("VS_Wall_S", (0, -half - 50, wz), (FIELD_M + 2, 1.0, WALL_H_M)),
        ("VS_Wall_E", ( half + 50, 0, wz), (1.0, FIELD_M + 2, WALL_H_M)),
        ("VS_Wall_W", (-half - 50, 0, wz), (1.0, FIELD_M + 2, WALL_H_M)),
    ]:
        spawn_smesh(label, CUBE, loc, scale, hidden=True)

    # 柱④: WARDEN（conform 済み 12m メッシュ / 巡回リング 60m 上に配置）
    warden_cls = unreal.load_class(None, WARDEN_CLASS)
    assert warden_cls, f"{WARDEN_CLASS} がロードできない"
    warden_mesh = None
    for p in eal.list_assets(WARDEN_MESH_DIR, recursive=True) or []:
        if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh":
            warden_mesh = eal.load_asset(p)
            break
    assert warden_mesh, f"{WARDEN_MESH_DIR} に StaticMesh が無い — 02_import_ai_assets.py を先に実行すること"
    w = eas.spawn_actor_from_class(warden_cls, unreal.Vector(WARDEN_RING_M * M2CM, 0, 615),
                                   unreal.Rotator(0, 90, 0))
    w.set_actor_label("VS_WARDEN")
    w.get_editor_property("mesh").set_static_mesh(warden_mesh)
    unreal.log("✅ SEN_CRUSHER_WARDEN 配置（巡回 60m リング）")

    # 柱②の相手: v2（第2回対応・Ric 要求）= 弱ダミー3（RPMn 0.75）+ 強ダミー2（0.95・HP400・Edge1.2）。
    # 追尾機2体は C++（XGearVSGameMode.BeginPlay）がスポーンする（Python からコンポーネント付与不可のため）。
    # 値は XGearTuning.h の VSDummy* / VSChaser* と同値を保つこと（CFG ノブの單一真実源は Tuning 側）。
    dummy_cls = unreal.load_class(None, DUMMY_CLASS)
    assert dummy_cls, f"{DUMMY_CLASS} がロードできない"

    def set_dummy_prop(actor, names, value, label):
        for n in names:
            try:
                actor.set_editor_property(n, value)
                return True
            except Exception:
                continue
        unreal.log_warning(f"{label}: {names[0]} 設定不可 → 既定値のまま（🔴 この行が出たら CC へ報告）")
        return False

    DUMMIES = [
        ("VS_DUMMY_W0", 0.75, 200.0, 1.0),   # 弱×3 = VSDummyRpmnWeak
        ("VS_DUMMY_W1", 0.75, 200.0, 1.0),
        ("VS_DUMMY_W2", 0.75, 200.0, 1.0),
        ("VS_DUMMY_S0", 0.95, 400.0, 1.2),   # 強×2 = VSDummyRpmnStrong/HealthStrong/EdgeStrong
        ("VS_DUMMY_S1", 0.95, 400.0, 1.2),
    ]
    for i, (label, rpmn, hp, edge) in enumerate(DUMMIES):
        ang = 2 * math.pi * i / len(DUMMIES) + 0.3
        loc = unreal.Vector(math.cos(ang) * DUMMY_RING_M * M2CM,
                            math.sin(ang) * DUMMY_RING_M * M2CM, 100)
        d = eas.spawn_actor_from_class(dummy_cls, loc, unreal.Rotator(0, 0, 0))
        d.set_actor_label(label)
        set_dummy_prop(d, ["fake_rp_mn", "fake_rpmn"], rpmn, label)
        set_dummy_prop(d, ["health_max"], hp, label)
        set_dummy_prop(d, ["edge_sharpness"], edge, label)
    unreal.log(f"✅ ダミー {len(DUMMIES)} 体（弱3 RPMn0.75 / 強2 RPMn0.95 HP400 Edge1.2・リング {DUMMY_RING_M:.0f}m）")

    # クリスタル 12（決定論スキャッタ: リング 15/25/35/45m × 3方位）
    pickup_cls = unreal.load_class(None, PICKUP_CLASS)
    assert pickup_cls, f"{PICKUP_CLASS} がロードできない"
    n = 0
    for ri, radius in enumerate([15.0, 25.0, 35.0, 45.0]):
        for k in range(3):
            ang = 2 * math.pi * (k / 3.0) + ri * 0.5
            loc = unreal.Vector(math.cos(ang) * radius * M2CM, math.sin(ang) * radius * M2CM, 90)
            c = eas.spawn_actor_from_class(pickup_cls, loc, unreal.Rotator(0, 0, 0))
            c.set_actor_label(f"VS_CRYSTAL_{n}")
            n += 1
    unreal.log(f"✅ クリスタル {n} 個")

except Exception:  # noqa: BLE001
    build_error = traceback.format_exc()
    unreal.log_error("🔴 構築中に例外（保存は実行される）:\n" + build_error)
finally:
    les.save_current_level()
    if build_error:
        unreal.log_error("=== 06_build_vslice v1 END（🔴 例外あり — トレースバックを CC へ） ===")
    else:
        unreal.log_warning("=== 06_build_vslice v1 END（正常終了・保存済み） ===")
        unreal.log("次: PIE → HUD タグ v5 確認 → 5分プレイ → [LOOP] 最終サマリを丸ごと CC へ")
