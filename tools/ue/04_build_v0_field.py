"""
04_build_v0_field.py — V-0 検証平面 F-0 の構築（Ric 指示 2026-08-15 / UE エディタで実行）

🔴 前提: cpp_src **v4** をビルドした後のエディタで実行すること
       （C++ クラス XGearShowcaseActor / XGearV0GameMode をレベルに配置するため。
        未ビルドだと load_class が失敗して冒頭で止まる）。

やること:
  ① /Game/XGear/Maps/XGear_V0 を Basic テンプレートから作成（再実行時は V0_ アクタを消して再構築 = 冪等）
  ② 200×200 m 床 + 10 m グリッドマテリアル（M_XGear_Grid を自作）+ 外周 20 m 不可視壁
  ③ Phase 2: 検品グリッド 4×4（20 m 間隔）に AI モデルを配置 + スケール参照体 8 m / 12 m
  ④ Phase 3: 巡回リング（40 m×8 体 / 80 m×12 体）に XGearShowcaseActor を配置
  ⑤ GameMode Override = XGearV0GameMode / PlayerStart を南端へ

⚠ 巡回速度はここには無い（機体クラス別 CFG = C++ XGearTuning.h。直値禁止の Ric 指定）。
  ここにあるのは配置ジオメトリの CFG のみ（XGearTuning.h の V0 定数と同値を保つこと）。
"""

import math

import unreal

# ---- CFG（配置ジオメトリ。XGearTuning.h の V0 定数と同値） ----------------------
LEVEL = "/Game/XGear/Maps/XGear_V0"
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
MAT_DIR = "/Game/XGear/Materials"
DST_ROOT = "/Game/XGear/AI"
GM_CLASS = "/Script/XGear5.XGearV0GameMode"        # ← モジュール名が XGear5 以外なら直す
SHOWCASE_CLASS = "/Script/XGear5.XGearShowcaseActor"

FIELD_M = 200.0        # 200×200 平面
GRID_M = 10.0          # グリッド線間隔
WALL_H_M = 20.0        # 不可視壁の高さ
INSPECT_SPACING_M = 20.0   # 検品 4×4 の間隔
REF_HEIGHTS_M = [8.0, 12.0]    # Guardian スケール参照体
RING_INNER = (40.0, 8)     # (半径 m, 体数)
RING_OUTER = (80.0, 12)
M2CM = 100.0

# 検品対象 = ai_processed 出荷済みの全キー（現有 13 種。追加されたらここに足す）
INSPECT_KEYS = [
    "MON_CRYSTAL_SPIDER", "MON_SHARD_GOLEM", "MON_SHIELD_CRAB", "MON_PRISM_SENTRY",
    "MON_CRYSTAL_BEHEMOTH", "MON_CRUSHER_TITAN", "MON_APEX_OVERLORD",
    "GM_EVO_01", "GM_EVO_02", "GM_EVO_03", "GM_EVO_R01", "GM_EVO_R02", "GM_EVO_R03",
    "SEN_CRUSHER_WARDEN",   # 2026-08-15 先行 conform（12.0 m）。14体目 → グリッドは 4×4 のまま
]
# 巡回の構成（EVO 6 + SENTRY を循環。TITAN=ボスは巡回に入れない = Ric の除外指定）
PATROL_CYCLE = ["GM_EVO_01", "GM_EVO_02", "GM_EVO_03",
                "GM_EVO_R01", "GM_EVO_R02", "GM_EVO_R03", "MON_PRISM_SENTRY"]

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning("=== 04_build_v0_field v3 START ===")

# ---- 🔴 不具合1対応: PIE 設定を Standalone / 1人へ強制 ---------------------------
# D-3 の「Play As Client / 2人」設定が残存していると、内部専用サーバが Server Default Map
# （Lvl_ThirdPerson）で起動して V-0 に入れない（実測 2026-08-15）。ここで毎回リセットする。
try:
    ps = unreal.get_default_object(unreal.LevelEditorPlaySettings)
    ps.set_editor_property("play_net_mode", unreal.PlayNetMode.PIE_STANDALONE)
    ps.set_editor_property("play_number_of_clients", 1)
    unreal.log("✅ PIE 設定を Standalone / 1人 に強制しました")
except Exception as e:  # noqa: BLE001  プロパティ未公開の環境では手動で（README_v0 §PIE リセット）
    unreal.log_warning(f"PIE 設定の自動変更に失敗: {e!r} → 手動で Net Mode=Play Standalone / Players=1 にすること")

# ---- ① レベル（冪等: 既存なら V0_ アクタを削除して再構築） ----------------------
if eal.does_asset_exist(LEVEL):
    les.load_level(LEVEL)
    removed = 0
    for a in list(eas.get_all_level_actors()):
        if a.get_actor_label().startswith("V0_"):
            eas.destroy_actor(a)
            removed += 1
    unreal.log(f"既存レベルを再構築（V0_ アクタ {removed} 体を削除）")
else:
    assert les.new_level_from_template(LEVEL, TEMPLATE), "テンプレートからのレベル作成に失敗"
    # テンプレートの小さな床は撤去（200m 床と z-fight するため）
    for a in list(eas.get_all_level_actors()):
        if a.get_actor_label() == "Floor":
            eas.destroy_actor(a)

# ---- ② グリッドマテリアル（10 m 線 / ワールド座標基準） -------------------------
grid_path = f"{MAT_DIR}/M_XGear_Grid"
if not eal.does_asset_exist(grid_path):
    mat = at.create_asset("M_XGear_Grid", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())

    def expr(klass, x, y):
        return mel.create_material_expression(mat, klass, x, y)

    wp = expr(unreal.MaterialExpressionWorldPosition, -1300, 0)
    mask = expr(unreal.MaterialExpressionComponentMask, -1150, 0)
    mask.set_editor_property("r", True); mask.set_editor_property("g", True)
    mask.set_editor_property("b", False); mask.set_editor_property("a", False)
    mel.connect_material_expressions(wp, "", mask, "")
    div = expr(unreal.MaterialExpressionDivide, -1000, 0)
    div.set_editor_property("const_b", GRID_M * M2CM)
    mel.connect_material_expressions(mask, "", div, "A")
    frac = expr(unreal.MaterialExpressionFrac, -870, 0)
    mel.connect_material_expressions(div, "", frac, "")
    sub5 = expr(unreal.MaterialExpressionSubtract, -740, 0)
    sub5.set_editor_property("const_b", 0.5)
    mel.connect_material_expressions(frac, "", sub5, "A")
    ab = expr(unreal.MaterialExpressionAbs, -610, 0)
    mel.connect_material_expressions(sub5, "", ab, "")
    # 線マスク: |frac-0.5| が 0.46 を超えたら 1（= セル境界の細線）。01 と同じランプ方式
    sub46 = expr(unreal.MaterialExpressionSubtract, -480, 0)
    sub46.set_editor_property("const_b", 0.46)
    mel.connect_material_expressions(ab, "", sub46, "A")
    mul = expr(unreal.MaterialExpressionMultiply, -350, 0)
    mul.set_editor_property("const_b", 60.0)
    mel.connect_material_expressions(sub46, "", mul, "A")
    clamp = expr(unreal.MaterialExpressionClamp, -220, 0)
    mel.connect_material_expressions(mul, "", clamp, "")
    mr = expr(unreal.MaterialExpressionComponentMask, -100, -60)
    mr.set_editor_property("r", True); mr.set_editor_property("g", False)
    mr.set_editor_property("b", False); mr.set_editor_property("a", False)
    mel.connect_material_expressions(clamp, "", mr, "")
    mg = expr(unreal.MaterialExpressionComponentMask, -100, 60)
    mg.set_editor_property("r", False); mg.set_editor_property("g", True)
    mg.set_editor_property("b", False); mg.set_editor_property("a", False)
    mel.connect_material_expressions(clamp, "", mg, "")
    mx = expr(unreal.MaterialExpressionMax, 20, 0)
    mel.connect_material_expressions(mr, "", mx, "A")
    mel.connect_material_expressions(mg, "", mx, "B")
    dark = expr(unreal.MaterialExpressionConstant3Vector, -100, -220)
    dark.set_editor_property("constant", unreal.LinearColor(0.02, 0.02, 0.04, 1.0))
    line = expr(unreal.MaterialExpressionConstant3Vector, -100, 200)
    line.set_editor_property("constant", unreal.LinearColor(0.35, 0.15, 0.9, 1.0))   # 紫主導（R-5）
    lerp = expr(unreal.MaterialExpressionLinearInterpolate, 160, 0)
    mel.connect_material_expressions(dark, "", lerp, "A")
    mel.connect_material_expressions(line, "", lerp, "B")
    mel.connect_material_expressions(mx, "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = expr(unreal.MaterialExpressionConstant, -100, 320)
    rough.set_editor_property("r", 0.7)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    eal.save_asset(grid_path)
    unreal.log("✅ M_XGear_Grid created")
grid_mat = eal.load_asset(grid_path)

# ---- ヘルパ ---------------------------------------------------------------------
PLANE = eal.load_asset("/Engine/BasicShapes/Plane")
CUBE = eal.load_asset("/Engine/BasicShapes/Cube")
CYL = eal.load_asset("/Engine/BasicShapes/Cylinder")

def spawn_smesh(label, mesh, loc, scale, material=None, hidden=False):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
    a.set_actor_label(label)
    a.static_mesh_component.set_static_mesh(mesh)
    a.set_actor_scale3d(unreal.Vector(*scale))
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    if material:
        a.static_mesh_component.set_material(0, material)
    if hidden:
        a.set_actor_hidden_in_game(True)   # 不可視だがコリジョンは残る = 不可視壁
    return a

def find_mesh(key):
    assets = eal.list_assets(f"{DST_ROOT}/{key}", recursive=True) or []
    for p in assets:
        if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh":
            return eal.load_asset(p)
    return None

# ---- ② 床と不可視壁 -------------------------------------------------------------
spawn_smesh("V0_Floor", PLANE, (0, 0, 0), (FIELD_M, FIELD_M, 1.0), material=grid_mat)
half = FIELD_M / 2.0 * M2CM
wz = WALL_H_M / 2.0 * M2CM
for label, loc, scale in [
    ("V0_Wall_N", (0,  half + 50, wz), (FIELD_M + 2, 1.0, WALL_H_M)),
    ("V0_Wall_S", (0, -half - 50, wz), (FIELD_M + 2, 1.0, WALL_H_M)),
    ("V0_Wall_E", ( half + 50, 0, wz), (1.0, FIELD_M + 2, WALL_H_M)),
    ("V0_Wall_W", (-half - 50, 0, wz), (1.0, FIELD_M + 2, WALL_H_M)),
]:
    spawn_smesh(label, CUBE, loc, scale, hidden=True)

# ---- ③④ ShowcaseActor 配置 -----------------------------------------------------
showcase_cls = unreal.load_class(None, SHOWCASE_CLASS)
assert showcase_cls, f"{SHOWCASE_CLASS} がロードできない — cpp_src v4 をビルドしてから実行すること"

def set_prop(actor, name, value):
    # bool の python 名は環境で 'patrol' / 'b_patrol' と揺れるため両対応
    try:
        actor.set_editor_property(name, value)
    except Exception:
        actor.set_editor_property("b_" + name, value)

report = {"placed": [], "missing": []}

def spawn_showcase(label, key, loc, patrol=False, radius_m=0.0, angle_deg=0.0):
    mesh = find_mesh(key)
    if not mesh:
        report["missing"].append(key)
        unreal.log_warning(f"SKIP {key}: StaticMesh 未インポート（02 を先に実行）")
        return None
    a = eas.spawn_actor_from_class(showcase_cls, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
    a.set_actor_label(label)
    a.set_editor_property("model_key", key)
    set_prop(a, "patrol", patrol)
    if patrol:
        a.set_editor_property("patrol_radius_m", radius_m)
        a.set_editor_property("patrol_start_angle_deg", angle_deg)
    a.get_editor_property("mesh").set_static_mesh(mesh)
    report["placed"].append(label)
    return a

Z = 100.0   # カプセル半高（メッシュ底面はコンポーネント側で -100 して接地）

# Phase 2: 検品グリッド（列数4固定・行は体数に応じて拡張。間隔 20m 維持 = Ric 指定）
sp = INSPECT_SPACING_M * M2CM
n_keys = len(INSPECT_KEYS)
rows = (n_keys + 3) // 4
grid_n = 0
for i, key in enumerate(INSPECT_KEYS):
    row, col = divmod(i, 4)
    loc = ((col - 1.5) * sp, (row - (rows - 1) / 2.0) * sp, Z)
    if spawn_showcase(f"V0_GRID_{key}", key, loc):
        grid_n += 1
unreal.log(f"検品グリッド: {grid_n} 体 / {4}×{rows}（{INSPECT_SPACING_M:.0f}m 間隔・"
           f"実寸 {3 * INSPECT_SPACING_M:.0f}×{(rows - 1) * INSPECT_SPACING_M:.0f} m）")

# スケール参照体（グリッドと同一視界内の東側）
for h, x_off in zip(REF_HEIGHTS_M, [-10.0, 10.0]):
    ref = spawn_smesh(f"V0_REF_{int(h)}m", CYL, (55.0 * M2CM, x_off * M2CM, h / 2.0 * M2CM),
                      (2.0, 2.0, h))
    t = eas.spawn_actor_from_class(unreal.TextRenderActor,
                                   unreal.Vector(55.0 * M2CM, x_off * M2CM - 250, 50),
                                   unreal.Rotator(0, -90, 0))
    t.set_actor_label(f"V0_REF_{int(h)}m_LABEL")
    t.text_render.set_text(f"REF {int(h)}m (Guardian)")
    t.text_render.set_world_size(150.0)

# Phase 3: 巡回リング（開始時は GameMode が Phase2 を適用して隠す）
n_patrol = 0
for radius_m, count in [RING_INNER, RING_OUTER]:
    ring_n = 0
    for i in range(count):
        ang = 360.0 * i / count
        key = PATROL_CYCLE[n_patrol % len(PATROL_CYCLE)]
        loc = (math.cos(math.radians(ang)) * radius_m * M2CM,
               math.sin(math.radians(ang)) * radius_m * M2CM, Z)
        if spawn_showcase(f"V0_PATROL_{int(radius_m)}m_{i:02d}_{key}", key, loc,
                          patrol=True, radius_m=radius_m, angle_deg=ang):
            ring_n += 1
        n_patrol += 1
    unreal.log(f"巡回リング {radius_m:.0f}m: {ring_n}/{count} 体 spawn")

# ---- ⑤ GameMode / PlayerStart ---------------------------------------------------
gm_cls = unreal.load_class(None, GM_CLASS)
assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src v4 をビルドしてから実行すること"
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
ws.set_editor_property("default_game_mode", gm_cls)

starts = eas.get_all_level_actors_of_class(unreal.PlayerStart)
if starts:
    starts[0].set_actor_location(unreal.Vector(0, -90.0 * M2CM, 150), False, False)
else:
    eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, -90.0 * M2CM, 150),
                               unreal.Rotator(0, 90, 0))

les.save_current_level()
unreal.log_warning("=== 04_build_v0_field v1 END ===")
unreal.log(f"配置 {len(report['placed'])} 体 / 欠品 {report['missing'] or 'なし'}")
unreal.log("次: PIE(1人・Standalone可) → Phase2 で検品スクショ → P キーで Phase3 → 5分稼働で HUD の NaNResets/frame を確認")
