"""
P2 タスク4 — 検証レベル XGear_AssetGallery の構築（UE エディタの Python コンソールで実行）

前提: 02_import_ai_assets.py 完了。
やること:
  ① 新規レベル /Game/XGear/Maps/XGear_AssetGallery
  ② 全資産を size_band どおりのスケール・序列で一列配置（Blender gameview と同じ順）
     - モンスター列: SPIDER → GOLEM → SENTRY/CRAB → BEHEMOTH → TITAN → APEX（ポイント順・南列）
     - 機体進化列: 主線 EVO_01..03（青）と派生 R01..03（赤）を北列に2行
     - glb は実寸(m)で出荷済み・Import Scale 100 で cm 化されている前提 → actor scale は 1.0
  ③ 暗めの環境（結晶アリーナ想定）: SkyLight 微光 + 露出固定の PostProcessVolume
     → Emission が主光源になる画（Lumen 有効はプロジェクト設定側）

⚠ ライトの微調整（露出・SkyLight 強度）は目視で Ric 調整可。値は下の定数。
スクショ: 高解像度スクリーンショット（ビューポート左上メニュー）で出力し CC へ。
"""

import unreal

LEVEL = "/Game/XGear/Maps/XGear_AssetGallery"
DST_ROOT = "/Game/XGear/AI"
SKYLIGHT_INTENSITY = 0.15
EXPOSURE_EV = 0.0          # 固定露出（暗所で Emission を主光源に）

# (key, 表示ラベル用メモ)。南列 = Point Enemy をポイント順 / 北列 = 機体進化
MON_ROW = ["MON_CRYSTAL_SPIDER", "MON_SHARD_GOLEM", "MON_PRISM_SENTRY", "MON_SHIELD_CRAB",
           "MON_CRYSTAL_BEHEMOTH", "MON_CRUSHER_TITAN", "MON_APEX_OVERLORD"]
EVO_MAIN = ["GM_EVO_01", "GM_EVO_02", "GM_EVO_03"]
EVO_RED = ["GM_EVO_R01", "GM_EVO_R02", "GM_EVO_R03"]
# 参考: 差し渡し(m) — 間隔計算に使用
EXTENT = {"MON_CRYSTAL_SPIDER": 0.877, "MON_SHARD_GOLEM": 1.6, "MON_PRISM_SENTRY": 2.14,
          "MON_SHIELD_CRAB": 2.14, "MON_CRYSTAL_BEHEMOTH": 2.69, "MON_CRUSHER_TITAN": 4.49,
          "MON_APEX_OVERLORD": 20.35}

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary

les.new_level(LEVEL)

def find_mesh(key):
    for a in eal.list_assets(f"{DST_ROOT}/{key}", recursive=True):
        if eal.find_asset_data(a).asset_class_path.asset_name == "StaticMesh":
            return eal.load_asset(a)
    return None

def spawn(key, x_cm, y_cm):
    mesh = find_mesh(key)
    if not mesh:
        unreal.log_warning(f"SKIP {key}: StaticMesh 未インポート")
        return None
    actor = eas.spawn_actor_from_class(unreal.StaticMeshActor,
                                       unreal.Vector(x_cm, y_cm, 0.0), unreal.Rotator(0, 0, 0))
    actor.set_actor_label(key)
    actor.static_mesh_component.set_static_mesh(mesh)
    actor.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    return actor

# --- ② 配置（cm 単位。序列 = Blender gameview と同じ）------------------------- #
x = 0.0
for key in MON_ROW:
    half = EXTENT.get(key, 1.5) * 100.0 / 2.0
    x += half + 120.0
    spawn(key, x, 0.0)
    x += half
x = 0.0
for key in EVO_MAIN:
    x += 220.0
    spawn(key, x, 800.0)          # 北列・主線（青）
x = 0.0
for key in EVO_RED:
    x += 220.0
    spawn(key, x, 1050.0)         # 北列・派生（赤）

# --- ③ 暗環境: 床 + 微光 SkyLight + 露出固定 PPV ------------------------------ #
floor = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(2000, 500, 0), unreal.Rotator(0, 0, 0))
floor.set_actor_label("GalleryFloor")
plane = eal.load_asset("/Engine/BasicShapes/Plane")
floor.static_mesh_component.set_static_mesh(plane)
floor.set_actor_scale3d(unreal.Vector(120.0, 60.0, 1.0))

sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500), unreal.Rotator(0, 0, 0))
sky.set_actor_label("DimSky")
sky.light_component.set_intensity(SKYLIGHT_INTENSITY)

ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
ppv.set_editor_property("unbound", True)
s = ppv.settings
s.override_auto_exposure_method = True
s.auto_exposure_method = unreal.AutoExposureMethod.AEM_MANUAL
s.override_auto_exposure_bias = True
s.auto_exposure_bias = EXPOSURE_EV
ppv.settings = s

les.save_current_level()
unreal.log("✅ XGear_AssetGallery 構築完了。高解像度スクリーンショットを撮って CC へ。")
unreal.log("   確認観点: ①序列が読めるか ②Emission が主光源として床/隣接体に回り込むか（Lumen） ③SENTRY の二重照明感")
