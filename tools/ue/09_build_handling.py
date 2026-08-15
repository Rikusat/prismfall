"""
09_build_handling.py — ハンドリング検証マップ XGear_Handling の構築（docs/18 §10 / UE エディタで実行・冪等）

🔴 前提: cpp_src v7.0 ビルド済み。アセット不要（BasicShapes のみ）— 02/07 と独立に実行できる。

レイアウト（すべて実メートル / L 字コリドー）:
  ・平地 400×400（F-0 相当の平坦基準面）
  ・直線コリドー 200m（幅 30m・壁高 4m）→ 東端で 90° 左折（L 字・幅 45m）
  ・ピラースラローム 5 本（x=60..100 交互 y=±4）
  ・旋回半径リファレンス円（直径 20m・非コリジョンのマーカー柱 24 本・中心 (20,0)）
  ・PlayerStart (-20,0) 東向き / GameMode = XGearGameMode（VS 計測系なし）

使い方（無人ベンチ / A-3）:
  UnrealEditor.exe XGear5.uproject /Game/XGear/Maps/XGear_Handling -game -nullrhi -unattended
    -ExecCmds="xgear.HandlingV2 1, xgear.AutoPilot 1, xgear.HndBench 1, xgear.HndBenchMv 1, xgear.SmokeSec 100"
  → ログの [BENCH] 行を tools/xgear_bench_check.py が docs/18 の理論値と突合する。
"""

import math
import traceback

import unreal

LEVEL = "/Game/XGear/Maps/XGear_Handling"
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
GM_CLASS = "/Script/XGear5.XGearGameMode"
M2CM = 100.0

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary

unreal.log_warning("=== 09_build_handling v1 START ===")

if eal.does_asset_exist(LEVEL):
    les.load_level(LEVEL)
    removed = 0
    for a in list(eas.get_all_level_actors()):
        if a.get_actor_label().startswith("HND_"):
            eas.destroy_actor(a)
            removed += 1
    unreal.log(f"既存レベルを再構築（HND_ アクタ {removed} 体を削除）")
else:
    assert les.new_level_from_template(LEVEL, TEMPLATE), "テンプレートからのレベル作成に失敗"
    for a in list(eas.get_all_level_actors()):
        if a.get_actor_label() == "Floor":
            eas.destroy_actor(a)

build_error = None
try:
    gm_cls = unreal.load_class(None, GM_CLASS)
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src v7.0 をビルドしてから実行"
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)

    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    start_loc = unreal.Vector(-20 * M2CM, 0, 120)
    if starts:
        starts[0].set_actor_location(start_loc, False, False)
        starts[0].set_actor_rotation(unreal.Rotator(0, 0, 0), False)   # 東向き（+X = コリドー軸）
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, start_loc, unreal.Rotator(0, 0, 0))

    PLANE = eal.load_asset("/Engine/BasicShapes/Plane")
    CUBE = eal.load_asset("/Engine/BasicShapes/Cube")
    CYL = eal.load_asset("/Engine/BasicShapes/Cylinder")

    def spawn(label, mesh, loc_m, scale_m, yaw=0.0, collide=True):
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor,
                                       unreal.Vector(loc_m[0] * M2CM, loc_m[1] * M2CM, loc_m[2] * M2CM),
                                       unreal.Rotator(0, yaw, 0))
        a.set_actor_label(label)
        a.static_mesh_component.set_static_mesh(mesh)
        a.set_actor_scale3d(unreal.Vector(*scale_m))
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        if not collide:
            a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        return a

    # 平坦基準面（Plane は 1m 角 → 400m 角へ）
    spawn("HND_Floor", PLANE, (70, 0, 0), (400, 400, 1))

    # コリドー壁（壁反発 e_n / 壁研ぎの実測面。docs/18 §5 — 入射 <25° で研ぎ）
    WALL_H = 4.0
    wz = WALL_H / 2.0
    walls = [
        ("HND_Wall_S",       (70, -15, wz), (200, 1, WALL_H)),   # 南壁 x -30..170
        ("HND_Wall_N",       (50, 15, wz), (160, 1, WALL_H)),    # 北壁 x -30..130（L 折れ口まで）
        ("HND_Wall_E",       (175, 52.5, wz), (1, 135, WALL_H)),  # 東外壁 y -15..120（90° 突き当たり）
        ("HND_Wall_Corner",  (130, 67.5, wz), (1, 105, WALL_H)),  # L 内壁 y 15..120
        ("HND_Wall_Back",    (-30, 0, wz), (1, 30, WALL_H)),     # スポーン背面
        ("HND_Wall_LEnd",    (152.5, 120, wz), (45, 1, WALL_H)),  # L 分岐の突き当たり
    ]
    for label, loc, sc in walls:
        spawn(label, CUBE, loc, sc)

    # ピラースラローム（回頭 ω と減速結合の体感 + 衝突ログ）
    n_pillar = 0
    for i, x in enumerate((60, 70, 80, 90, 100)):
        y = 4.0 if i % 2 == 0 else -4.0
        spawn(f"HND_Pillar_{i}", CYL, (x, y, 2.0), (1.6, 1.6, 4.0))
        n_pillar += 1

    # 旋回半径リファレンス（直径 20m の円 = docs/18 §10 turn 計測の目視基準。非コリジョン）
    for k in range(24):
        ang = 2 * math.pi * k / 24
        x, y = 20 + 10 * math.cos(ang), 10 * math.sin(ang)
        spawn(f"HND_Ring_{k:02d}", CYL, (x, y, 0.15), (0.15, 0.15, 0.3), collide=False)

    unreal.log_warning("=== 09 検証 ===")
    unreal.log(f"walls: {len(walls)}/6 / pillars: {n_pillar}/5 / ring: 24 / GameMode=XGearGameMode")

except Exception:  # noqa: BLE001
    build_error = traceback.format_exc()
    unreal.log_error("🔴 構築中に例外（保存は実行される）:\n" + build_error)
finally:
    les.save_current_level()
    if build_error:
        unreal.log_error("=== 09_build_handling v1 END（🔴 例外あり — トレースバックを CC へ） ===")
    else:
        unreal.log_warning("=== 09_build_handling v1 END（正常終了・保存済み） ===")
        unreal.log("次: xgear_ready.py --smoke --map XGear_Handling → xgear_bench_check.py")
