# -*- coding: utf-8 -*-
"""
17_build_cc_basin.py — CORE CONQUEST の盤面を手続き生成する（C-2 / 盤面 A = 平坦・並行 3 レーン）

  一方向工程: data/cc_<名前>.txt（真実源）→ tools/cc_layout.py --emit → data/cc_<名前>.build.json（生成物）→ このスクリプト
  🔴 入力は生成物の JSON だけ。配置の数をここに書かない（盤面を足す = 配置ファイルを足す）。data/cc_*.build.json を全部建てる。
  🔴 PRISMFALL の住人（XGearWarden / XGearMob / XGearPickup）を 1 体も置かない。GameMode = XGearCCGameMode。
     10_build_f2.py は Warden と Mob をレベルに置く（:1367-1410）= CC のレベルに無いことが保証の一部（REPORT_C1 §2.2 ④）。
  🔴 資産（炉座・遮蔽・標・結晶）は Ric が生成中 = 届くまでは手続き生成の仮の形（箱と柱。球・円盤は使わない）。
     当たり（箱）は配置ファイルの寸法そのもの。資産が届いたら見た目だけ差し替える（当たりは変えない = R-3）。
  空・霧・露出は 10_build_f2.py と同じ値（世界の見え = 全モード共通）。材は /Game/XGear/CC/Materials/M_CC_*（F-2 の材に触らない）。

  ついでに機体を測る: /Game/XGear/AI/CC_* のメッシュの頂点から機首の向きを出し、Content/XGear/Data/cc_gears.gen.txt に書く
  （C++ の機体が読む。取込のあとの UE の中の向きを、推測でなく実測で渡す）。
"""
import glob
import json
import math
import os
import traceback

import unreal

VER = "C-2"
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
MAT_DIR = "/Game/XGear/CC/Materials"
AI_ROOT = "/Game/XGear/AI"
GM_CLASS = "/Script/XGear5.XGearCCGameMode"
M2CM = 100.0
PFX = "CC_"

# 空・霧・露出 = 10_build_f2.py の SKY と同じ値（世界の見え）。太陽 0・環境光 0.20・手動露出 EV 1.0
SKY = dict(sun_intensity=0.0, skylight_intensity=0.20, fog_density=0.007, fog_color=(0.10, 0.06, 0.24),
           fog_height_falloff=0.22, exposure_ev=1.0, bloom=1.5, exposure_ev_physical_fallback=10.5)
NEUTRAL = (0.85, 0.88, 1.00)
LAMP_CD = 300.0        # 道標の灯（無彩色・弱い）。カンデラ。1,200（F-2 の道標と同じ量）は高さ 7m だと床の照り返しが白飛びした = 実写で確認
LAMP_RADIUS_M = 22.0
ZONE_LINE_N = 72       # 制圧エリアの縁の線（細い線 = docs/13 §25.1 の対象外）
RELIC_H_M = 8.0        # コアの芯（RELIC_01）の高さ

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning(f"=== 17_build_cc_basin {VER} START ===")


def make_simple_mat(name, base_rgb, rough, metal=0.0, emis_rgb=None, emis_k=0.0):
    """単色の材（10_build_f2.py の make_simple_mat と同じ作り。毎回作り直す = 値の改訂が必ず反映される）"""
    path = f"{MAT_DIR}/{name}"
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
    if emis_rgb:
        e = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 250)
        e.set_editor_property("constant", unreal.LinearColor(emis_rgb[0] * emis_k, emis_rgb[1] * emis_k,
                                                            emis_rgb[2] * emis_k, 1.0))
        mel.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# ════ C-2R Round 2: MPC_XGearCC（材の値を実行時に C++ が書く = 真実源は XGearCCTuning.h の 1 か所）════
CC_MPC_NAME = "MPC_XGearCC"
CC_MPC_PATH = f"{MAT_DIR}/{CC_MPC_NAME}"
# 既定 = 表の値（エディタで開いたときの見え）。実行時は C++（AXGearCCGameMode::ApplyCCMPC）が表 / cvar から書き直す
CC_MPC_DEFAULTS = {"ZoneAlbedo": 0.07, "ZoneLineEmis": 0.04, "CradleRough": 0.80, "CradleTint": 0.5, "RockTop": 0.60, "LidAlbedo": 0.70}


def ensure_cc_mpc():
    if eal.does_asset_exist(CC_MPC_PATH):
        mpc = eal.load_asset(CC_MPC_PATH)
    else:
        mpc = at.create_asset(CC_MPC_NAME, MAT_DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    assert mpc, "MPC を作れない: " + CC_MPC_PATH
    params = []
    for nm, dv in CC_MPC_DEFAULTS.items():
        p = unreal.CollectionScalarParameter()
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", float(dv))
        params.append(p)
    mpc.set_editor_property("scalar_parameters", params)
    eal.save_asset(CC_MPC_PATH, only_if_is_dirty=False)
    back = {str(p.get_editor_property("parameter_name")): round(float(p.get_editor_property("default_value")), 3)
            for p in mpc.get_editor_property("scalar_parameters")}
    assert back == {k: round(v, 3) for k, v in CC_MPC_DEFAULTS.items()}, f"🔴 MPC の読み戻しが違う: {back}"
    unreal.log_warning(f"[CC-MPC] {CC_MPC_PATH}: {back}")
    return mpc


def mpc_param(m, mpc, name, x, y):
    cp = mel.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, x, y)
    cp.set_editor_property("collection", mpc)
    cp.set_editor_property("parameter_name", name)
    return cp


def make_zone_floor_mat(name, mpc, tint, rough):
    """制圧エリアの板: 基色 = MPC ZoneAlbedo × tint（拡散・非金属）"""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    a = mpc_param(m, mpc, "ZoneAlbedo", -800, -150)
    t = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -800, -50)
    t.set_editor_property("constant", unreal.LinearColor(*tint, 1.0))
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -550, -100)
    mel.connect_material_expressions(a, "", mul, "A")
    mel.connect_material_expressions(t, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -550, 50)
    r.set_editor_property("r", rough)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_band_mat(name, mpc, col):
    """立てた帯: 発光 = col × MPC ZoneLineEmis × (1 − |法線の z|) = 側面だけ光る（上面・底は 0 = 真上から写らない）"""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    bc = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, -300)
    bc.set_editor_property("constant", unreal.LinearColor(0.02, 0.02, 0.03, 1.0))
    mel.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    nw = mel.create_material_expression(m, unreal.MaterialExpressionVertexNormalWS, -1100, 0)
    mk = mel.create_material_expression(m, unreal.MaterialExpressionComponentMask, -950, 0)
    try_props(mk, [("r", False), ("g", False), ("b", True), ("a", False)], name)
    mel.connect_material_expressions(nw, "", mk, "")
    ab = mel.create_material_expression(m, unreal.MaterialExpressionAbs, -820, 0)
    mel.connect_material_expressions(mk, "", ab, "")
    om = mel.create_material_expression(m, unreal.MaterialExpressionOneMinus, -700, 0)
    mel.connect_material_expressions(ab, "", om, "")
    k = mpc_param(m, mpc, "ZoneLineEmis", -820, 120)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -820, 220)
    c.set_editor_property("constant", unreal.LinearColor(*col, 1.0))
    m1 = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -560, 60)
    mel.connect_material_expressions(om, "", m1, "A")
    mel.connect_material_expressions(k, "", m1, "B")
    m2 = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 120)
    mel.connect_material_expressions(m1, "", m2, "A")
    mel.connect_material_expressions(c, "", m2, "B")
    mel.connect_material_property(m2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_mpc_rough_mat(name, mpc, base_rgb, metal, rough_param, tint_param=None):
    """粗さを MPC から読む単色の材（炉座の台）。tint_param があれば基色 × MPC の値"""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -700, -200)
    c.set_editor_property("constant", unreal.LinearColor(*base_rgb, 1.0))
    if tint_param:
        tp = mpc_param(m, mpc, tint_param, -700, -80)
        mu = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -500, -150)
        mel.connect_material_expressions(c, "", mu, "A")
        mel.connect_material_expressions(tp, "", mu, "B")
        mel.connect_material_property(mu, "", unreal.MaterialProperty.MP_BASE_COLOR)
    else:
        mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mt = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 0)
    mt.set_editor_property("r", metal)
    mel.connect_material_property(mt, "", unreal.MaterialProperty.MP_METALLIC)
    r = mpc_param(m, mpc, rough_param, -500, 100)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_probe_mat(name, albedo):
    """試し板（灰・粗さ 0.9・非金属・Specular 0.35）"""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, -200)
    c.set_editor_property("constant", unreal.LinearColor(albedo, albedo, albedo, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 0)
    r.set_editor_property("r", 0.9)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    sp = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 100)
    sp.set_editor_property("r", 0.35)
    mel.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def no_capture(a, label):
    """盤面の外の物と同じく、空の光と反射の取り込みに入れない・影なし"""
    try_props(a.static_mesh_component, [("cast_shadow", False), ("visible_in_real_time_sky_captures", False),
                                        ("visible_in_reflection_captures", False)], label)


def make_rock_mat(name, base_rgb, rough, cover_rgb, z0_m, z1_m):
    """C-2R 提案 2: 縁の岩の材。世界の高さ z0 → z1（m・下向き）で基色を雲の色へ寄せる = 裾と雲海の交わりの線を消す（足元の雲かぶり）"""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    wp = mel.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -1100, 0)
    mk = mel.create_material_expression(m, unreal.MaterialExpressionComponentMask, -900, 0)
    try_props(mk, [("r", False), ("g", False), ("b", True), ("a", False)], name)
    mel.connect_material_expressions(wp, "", mk, "")
    sub = mel.create_material_expression(m, unreal.MaterialExpressionSubtract, -750, 0)
    sub.set_editor_property("const_b", z0_m * M2CM)
    mel.connect_material_expressions(mk, "", sub, "A")
    div = mel.create_material_expression(m, unreal.MaterialExpressionDivide, -600, 0)
    div.set_editor_property("const_b", (z1_m - z0_m) * M2CM)
    mel.connect_material_expressions(sub, "", div, "A")
    sat = mel.create_material_expression(m, unreal.MaterialExpressionSaturate, -450, 0)
    mel.connect_material_expressions(div, "", sat, "")
    c0 = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -450, -250)
    c0.set_editor_property("constant", unreal.LinearColor(*base_rgb, 1.0))
    c1 = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -450, -120)
    c1.set_editor_property("constant", unreal.LinearColor(*cover_rgb, 1.0))
    lerp = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -250, -150)
    mel.connect_material_expressions(c0, "", lerp, "A")
    mel.connect_material_expressions(c1, "", lerp, "B")
    mel.connect_material_expressions(sat, "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -250, 50)
    r.set_editor_property("r", rough)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_cloud_mat2(name, col_lo, col_hi, scale1, scale2, mix2, s0, s1, rough, spec):
    """C-2R 提案 3: 雲海の材 = 光を受ける材（発光なし・unlit にしない）。世界座標のノイズ 2 段（うねり + 細部）を混ぜ、
       smoothstep(s0, s1) 相当（(n − s0)/(s1 − s0) を saturate）で col_lo → col_hi。雲の頭が明るく谷が暗い"""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    n1 = mel.create_material_expression(m, unreal.MaterialExpressionNoise, -1100, -100)
    try_props(n1, [("scale", float(scale1)), ("levels", 3), ("output_min", 0.0), ("output_max", 1.0), ("turbulence", False), ("quality", 1)], name)
    n2 = mel.create_material_expression(m, unreal.MaterialExpressionNoise, -1100, 150)
    try_props(n2, [("scale", float(scale2)), ("levels", 2), ("output_min", 0.0), ("output_max", 1.0), ("turbulence", False), ("quality", 1)], name)
    mix = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -850, 0)
    mix.set_editor_property("const_alpha", float(mix2))
    mel.connect_material_expressions(n1, "", mix, "A")
    mel.connect_material_expressions(n2, "", mix, "B")
    sub = mel.create_material_expression(m, unreal.MaterialExpressionSubtract, -700, 0)
    sub.set_editor_property("const_b", float(s0))
    mel.connect_material_expressions(mix, "", sub, "A")
    div = mel.create_material_expression(m, unreal.MaterialExpressionDivide, -560, 0)
    div.set_editor_property("const_b", float(s1 - s0))
    mel.connect_material_expressions(sub, "", div, "A")
    sat = mel.create_material_expression(m, unreal.MaterialExpressionSaturate, -430, 0)
    mel.connect_material_expressions(div, "", sat, "")
    c0 = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -430, -250)
    c0.set_editor_property("constant", unreal.LinearColor(*col_lo, 1.0))
    c1 = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -430, -120)
    c1.set_editor_property("constant", unreal.LinearColor(*col_hi, 1.0))
    lerp = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -250, -150)
    mel.connect_material_expressions(c0, "", lerp, "A")
    mel.connect_material_expressions(c1, "", lerp, "B")
    mel.connect_material_expressions(sat, "", lerp, "Alpha")
    mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -250, 50)
    r.set_editor_property("r", rough)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    sp = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -250, 130)
    sp.set_editor_property("r", spec)
    mel.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_cloud_mat(name, col_lo, col_hi, scale, levels, ek, unlit=True, rough=1.0, opacity=None):
    """雲の面の材（C-2R）: 世界座標のノイズで 2 色を混ぜる。unlit = 自分の明るさ（霧と同じ扱いの大気の色）/ 太陽が入ったら lit へ"""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if unlit:
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    if opacity is not None:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    n = mel.create_material_expression(m, unreal.MaterialExpressionNoise, -900, 0)
    try_props(n, [("scale", float(scale)), ("levels", int(levels)), ("output_min", 0.0), ("output_max", 1.0),
                  ("turbulence", True), ("quality", 1)], name)
    lo = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -900, -250)
    lo.set_editor_property("constant", unreal.LinearColor(*col_lo, 1.0))
    hi = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -900, -120)
    hi.set_editor_property("constant", unreal.LinearColor(*col_hi, 1.0))
    lerp = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -600, -150)
    mel.connect_material_expressions(lo, "", lerp, "A")
    mel.connect_material_expressions(hi, "", lerp, "B")
    mel.connect_material_expressions(n, "", lerp, "Alpha")
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, -150)
    mul.set_editor_property("const_b", float(ek))
    mel.connect_material_expressions(lerp, "", mul, "A")
    if unlit:
        mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        mel.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
        rr = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 50)
        rr.set_editor_property("r", rough)
        mel.connect_material_property(rr, "", unreal.MaterialProperty.MP_ROUGHNESS)
        if ek > 0:
            mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if opacity is not None:
        op = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 150)
        op.set_editor_property("r", float(opacity))
        mel.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def try_props(obj, pairs, label):
    for nm, v in pairs:
        try:
            obj.set_editor_property(nm, v)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"{label}.{nm} 設定不可: {e!r}")


def ue_xyz(x, y, z_m):
    """盤面の座標（m・x 東・y 北）→ UE（cm）。X = x / Y = −y（上から見て図と同じ向き）"""
    return unreal.Vector(x * M2CM, -y * M2CM, z_m * M2CM)


def spawn_box(label, mesh, x, y, z_m, scale, yaw_map=0.0, mat=None, hidden=False, tags=None, collide=True):
    # ⚠ unreal.Rotator の位置引数は (roll, pitch, yaw)。キーワードで渡す
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(x, y, z_m),
                                   unreal.Rotator(roll=0.0, pitch=0.0, yaw=-yaw_map))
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
    if not collide:
        a.set_actor_enable_collision(False)
    return a


# ════ C-2R: 盤面の外の仮の形（配置ファイルの scenery 行 → tools/cc_scenery_gen.py → glb → 取り込み）════
#   🔴 仮の形。最終の資産は Ric が生成する（REPORT_C2R の発注表）。届いたら見た目だけ差し替える。
#   🔴 当たりを持たせない・走れる面の外だけ = 経路と数は変わらない（tools/cc_layout.py --numbers が基準線と一致）。
#   群れのタグ: CC_SCN_RIM（縁の岩と結晶と灯）/ CC_SCN_FAR（遠景の山並み）/ CC_SCN_CLOUD（雲海）= xgear.CCScenery で出し入れ（C++）
SCN_DIR = "/Game/XGear/CC/Scenery"
SCN_PAD_M = 14.0          # 床の板の張り出し（下の FLOOR と同じ値）


def scn_gen_dir():
    d = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "XGearGen", "cc")
    os.makedirs(d, exist_ok=True)
    return d


def import_scn_mesh(glb, token):
    """生成した glb を取り込む（毎回消して作り直す = 値の改訂が必ず反映される）"""
    dest = f"{SCN_DIR}/{token}"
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
    assert found, f"🔴 {token} の取り込みに失敗（{glb}）"
    m = eal.load_asset(found[0])
    # 🔴 Nanite を切る（取り込みは既定で Nanite = 頂点を読むと間引いた代わりのメッシュが返り、軸の検査の印が消える = C-2R で実際に起きた）
    ns = m.get_editor_property("nanite_settings")
    if ns.get_editor_property("enabled"):
        ns.set_editor_property("enabled", False)
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(m, ns, True)
    eal.save_loaded_asset(m)
    return m


def check_scn_axes(mesh, token, marker_xy, marker_z):
    """🔴 glTF → UE の軸の写像を推測で終えない: 最も低い頂点（雲の下の印）が盤面の座標 (x, −y, z)·100 に来ていること"""
    P = mesh_points(mesh)
    assert P, f"🔴 {token}: 頂点を読めない = 軸を検査できない"
    lo = min(P, key=lambda q: q[2])
    ex, ey, ez = marker_xy[0] * M2CM, -marker_xy[1] * M2CM, marker_z * M2CM
    ok = abs(lo[0] - ex) < 50 and abs(lo[1] - ey) < 50 and abs(lo[2] - ez) < 50
    unreal.log_warning(f"[CC-SCN] {token}: 印の頂点 UE ({lo[0]:.0f}, {lo[1]:.0f}, {lo[2]:.0f}) cm ｜ 期待 ({ex:.0f}, {ey:.0f}, {ez:.0f}) ｜ "
                       f"{'✅ 軸の写像 = (x, −y, z)' if ok else '🔴 軸が合わない'}")
    assert ok, f"🔴 {token}: glTF → UE の軸の写像が想定と違う（印 {lo} / 期待 {(ex, ey, ez)}）"


def spawn_scn(label, mesh, mat, tag):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label(label)
    smc = a.static_mesh_component
    smc.set_static_mesh(mesh)
    smc.set_mobility(unreal.ComponentMobility.STATIC)
    if mat:
        smc.set_material(0, mat)
    a.set_actor_enable_collision(False)
    # 🔴 空の光（実時間の取り込み）と反射の取り込みに入れない = 盤面の環境光を変えない（design_r1 §3-d）
    try_props(smc, [("cast_shadow", False), ("visible_in_real_time_sky_captures", False),
                    ("visible_in_reflection_captures", False)], label)
    a.set_editor_property("tags", [unreal.Name(tag), unreal.Name("CC_SCN")])
    return a


def build_scenery(js, rep):
    """配置ファイルの scenery 行を建てる。戻り = 1 行の要約"""
    import sys as _sys
    if os.path.join(REPO, "tools") not in _sys.path:
        _sys.path.insert(0, os.path.join(REPO, "tools"))
    import importlib
    import cc_scenery_gen as G
    importlib.reload(G)
    rows = js.get("scenery") or []
    if not rows:
        return "盤面の外: 行なし"
    gd = scn_gen_dir()
    x0, x1, y0, y1 = js["bounds"]
    slab = (x0 - SCN_PAD_M, x1 + SCN_PAD_M, y0 - SCN_PAD_M, y1 + SCN_PAD_M)
    mats = {}
    for r in rows:
        if r["type"] == "mat":
            q = r["p"]
            emis = q.get("emis")
            mats[r["name"]] = make_simple_mat(r["name"], tuple(q["base"]), float(q["rough"]), float(q.get("metal", 0.0)),
                                              tuple(emis) if emis else None, float(q.get("ek", 0.0)))
        elif r["type"] == "mat_rock":
            q = r["p"]
            mats[r["name"]] = make_rock_mat(r["name"], tuple(q["base"]), float(q["rough"]), tuple(q["cover"]), float(q["z0"]), float(q["z1"]))
    out = []
    tris = 0
    n_light = 0
    rim_rows = {}
    for r in rows:
        if r["type"] == "rim_row":
            rim_rows.setdefault(r["name"], []).append({k: (tuple(v) if isinstance(v, list) else v) for k, v in r["p"].items()})
    for r in rows:
        t, nm, q = r["type"], r["name"], r["p"]
        if t in ("mat", "rim_row"):
            continue
        mk = (slab[1] + 70.0, slab[3] + 50.0)   # 印 = 北東の角の外・雲の下（x > 0・y > 0 = UE では X > 0・Y < 0）
        if t == "ring":
            m = G.ridge_ring(nm, float(q.get("cx", 0)), float(q.get("cy", 0)), float(q["r_in"]), float(q["r_out"]), float(q["base_z"]),
                             float(q["peak_lo"]), float(q["peak_hi"]), int(q["n_theta"]), int(q["n_r"]), int(q["seed"]),
                             float(q.get("freq", 6.0)), int(q.get("octaves", 5)), marker=False)
            m.add_marker(mk[0], mk[1], float(q["base_z"]) - 60.0)
            mz, tag = float(q["base_z"]) - 60.0, "CC_SCN_FAR"
        elif t == "rim":
            m, n = G.rim_rocks(nm, slab, rim_rows.get(nm, []), float(q["z_bot"]), float(q.get("corner_r", 30)), int(q["seed"]))
            m.add_marker(mk[0], mk[1], float(q["z_bot"]) - 60.0)
            mz, tag = float(q["z_bot"]) - 60.0, "CC_SCN_RIM"
            out.append(f"{nm} 岩 {n} 塊")
        elif t == "crystals":
            m, spots = G.rim_crystals(nm, slab, float(q["spacing"]), tuple(q["offset"]), float(q.get("corner_r", 30)), int(q["n_per"]),
                                      tuple(q["h"]), float(q["spread"]), float(q.get("z", 0.0)), int(q["seed"]), float(q.get("skip", 0.0)))
            m.add_marker(mk[0], mk[1], float(q.get("z", 0.0)) - 120.0)
            mz, tag = float(q.get("z", 0.0)) - 120.0, "CC_SCN_RIM"
            col = q.get("light_col", [0.62, 0.42, 1.0])
            for k, (sx, sy, top) in enumerate(spots):
                li = eas.spawn_actor_from_class(unreal.PointLight, ue_xyz(sx, sy, float(q.get("light_h", 4.0))), unreal.Rotator(0, 0, 0))
                li.set_actor_label(f"{PFX}SCN_{nm}_LIGHT_{k:02d}")
                lc = li.get_editor_property("point_light_component")
                try_props(lc, [("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", float(q.get("light_cd", 300.0))),
                               ("light_color", unreal.Color(r=int(col[0] * 255), g=int(col[1] * 255), b=int(col[2] * 255), a=255)),
                               ("attenuation_radius", float(q.get("light_r", 20.0)) * M2CM), ("cast_shadows", False)], nm)
                li.set_editor_property("tags", [unreal.Name(tag), unreal.Name("CC_SCN")])
                n_light += 1
            out.append(f"{nm} 群れ {len(spots)}・灯 {len(spots)}（{q.get('light_cd', 300)}cd・半径 {q.get('light_r', 20)}m）")
        elif t == "ring2":
            m, info = G.ridge_ring2(nm, float(q["r_in"]), float(q["r_out"]), float(q["base_z"]), float(q["peak_lo"]), float(q["peak_hi"]),
                                    int(q["n_theta"]), int(q["n_r"]), int(q["seed"]), float(q.get("freq", 5.0)), int(q.get("octaves", 5)),
                                    (0.0, 180.0), float(q.get("notch_in", 22.0)), float(q.get("notch_out", 45.0)), float(q.get("notch_min", 0.1)))
            m.add_marker(mk[0], mk[1], float(q["base_z"]) - 60.0)
            mz, tag = float(q["base_z"]) - 60.0, "CC_SCN_FAR"
            out.append(f"{nm} 稜線 中央値 {info['ridge_med']}m（{info['ridge_min']}〜{info['ridge_max']}）")
        elif t == "rim2":
            rules = {k: (tuple(v) if isinstance(v, list) else v) for k, v in q.items()
                     if k in ("base_back_y", "base_back_top", "corner_x", "corner_y", "corner_top", "ew_top", "top_cap", "corner_cap",
                              "edges", "inner_min")}
            m, cnt, _tops = G.rim_build(nm, slab, rim_rows.get(nm, []), float(q.get("corner_r", 30)), int(q["seed"]), rules)
            sp_txt = ""
            if int(q.get("spires", 0)):
                sp = G.corner_spires(m, slab, float(q.get("corner_r", 30)), tuple(q["spire_offset"]), tuple(q["spire_top"]),
                                     tuple(q["spire_w"]), tuple(q["spire_d"]), float(q["spire_bot"]), int(q["spire_seed"]))
                sp_txt = f"・四隅の尖岩 {len(sp)} 基（高さ {', '.join(str(v[2]) for v in sp)}m）"
            zb = min(float(rw["z_bot"]) for rw in rim_rows.get(nm, [{"z_bot": -60}]))
            m.add_marker(mk[0], mk[1], zb - 60.0)
            mz, tag = zb - 60.0, "CC_SCN_" + str(q.get("group", "RIM"))
            n_all = sum(v for v in cnt.values() if v > 0)
            n_cap = -sum(v for v in cnt.values() if v < 0)
            out.append(f"{nm} 塊 {n_all}（区画 { {k: v for k, v in cnt.items() if v > 0} }・上限で切った {n_cap}）{sp_txt}")
        elif t == "crystals2":
            rules = {k: (tuple(v) if isinstance(v, list) else v) for k, v in q.items()
                     if k in ("base_back_y", "base_back_top", "corner_x", "corner_y", "corner_top")}
            walk_box = (x0, x1, y0, y1)
            for kk in ("exclude_ns_x", "exclude_ew_y", "tip_cap", "corner_tip_cap", "axis_min", "ped_top_lo", "ped_top_hi", "ped_bot",
                       "r_lo", "r_hi", "light_min"):
                if kk in q:
                    rules[kk] = q[kk]
            mc_, mp_, lights, rec, bad = G.crystals_build(nm, slab, walk_box, float(q["spacing"]), tuple(q["offset"]), float(q.get("corner_r", 30)),
                                                          tuple(int(v) for v in q["n_per"]), tuple(q["h"]), tuple(q["h_corner"]), int(q["seed"]), rules)
            ctag = "CC_SCN_" + str(q.get("group", "RIM"))
            # 🔴 規則（灯 ≥ 届く半径 + 6m だけ走れる面から離す・扇の縦横比・灯と軸の距離）を外れたら止める
            assert not bad, f"🔴 {nm}: 結晶の群れの規則を外れた（灯が走れる面に近い / 扇・距離）: {bad}"
            col = q.get("light_col", [0.85, 0.55, 1.0])
            for k, (sx, sy, sz) in enumerate(lights):
                li = eas.spawn_actor_from_class(unreal.PointLight, ue_xyz(sx, sy, sz), unreal.Rotator(0, 0, 0))
                li.set_actor_label(f"{PFX}SCN_{nm}_LIGHT_{k:02d}")
                lc = li.get_editor_property("point_light_component")
                try_props(lc, [("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", float(q.get("light_cd", 15.0))),
                               ("light_color", unreal.Color(r=int(col[0] * 255), g=int(col[1] * 255), b=int(col[2] * 255), a=255)),
                               ("attenuation_radius", float(q.get("light_r", 8.0)) * M2CM), ("cast_shadows", False),
                               ("specular_scale", float(q.get("light_spec", 0.3)))], nm)
                li.set_editor_property("tags", [unreal.Name(ctag), unreal.Name("CC_SCN")])
                n_light += 1
            # 台座の岩（根元を埋める）は別のメッシュ = 岩の材
            pglb = os.path.join(gd, nm + "_PED.glb")
            mp_.add_marker(mk[0], mk[1], -8.0 - 60.0)
            pinfo = mp_.write_glb(pglb)
            pmesh = import_scn_mesh(pglb, nm + "_PED")
            check_scn_axes(pmesh, nm + "_PED", mk, -8.0 - 60.0)
            spawn_scn(f"{PFX}SCN_{nm}_PED", pmesh, mats.get(q.get("ped_mat", "")), ctag)
            tris += pinfo["tris"]
            m = mc_
            m.add_marker(mk[0], mk[1], -8.0 - 120.0)
            mz, tag = -8.0 - 120.0, ctag
            asp = [r_["aspect"] for r_ in rec]
            dmn = [r_["light_axis_min_m"] for r_ in rec]
            dbx = [r_["light_box_m"] for r_ in rec]
            out.append(f"{nm} 群れ {len(rec)}（扇の縦横比 {min(asp):.2f}〜{max(asp):.2f}・灯と軸 ≥ {min(dmn):.2f}m・灯と走れる面 ≥ {min(dbx):.1f}m）"
                       f"・灯 {len(lights)}（{q.get('light_cd', 15)}cd・半径 {q.get('light_r', 8)}m・spec {q.get('light_spec', 0.3)}）")
        elif t == "cloud2":
            cm = make_cloud_mat2("M_CC_Scn" + nm, tuple(q["col_lo"]), tuple(q["col_hi"]), float(q["scale1"]), float(q["scale2"]),
                                 float(q.get("mix2", 0.35)), float(q.get("s0", 0.35)), float(q.get("s1", 0.75)),
                                 float(q.get("rough", 1.0)), float(q.get("spec", 0.2)))
            plane = eal.load_asset("/Engine/BasicShapes/Plane")
            sz = float(q["size"])
            a_ = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(float(q.get("cx", 0)), float(q.get("cy", 0)), float(q["z"])),
                                            unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            a_.set_actor_label(f"{PFX}SCN_{nm}")
            a_.static_mesh_component.set_static_mesh(plane)
            a_.set_actor_scale3d(unreal.Vector(sz, sz, 1.0))
            a_.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
            a_.static_mesh_component.set_material(0, cm)
            a_.set_actor_enable_collision(False)
            try_props(a_.static_mesh_component, [("cast_shadow", False), ("visible_in_real_time_sky_captures", False),
                                                 ("visible_in_reflection_captures", False)], nm)
            a_.set_editor_property("tags", [unreal.Name("CC_SCN_CLOUD"), unreal.Name("CC_SCN")])
            out.append(f"{nm} 雲海 z={q['z']}m・{sz:.0f}m 四方（光を受ける材・発光なし）")
            unreal.log_warning(f"[CC-SCN] cloud2 {nm}: z {q['z']} m・{sz:.0f} m 四方 ｜ 色 {q['col_lo']}〜{q['col_hi']}・ノイズ {q['scale1']} / {q['scale2']}・"
                               f"rough {q.get('rough', 1.0)}・spec {q.get('spec', 0.2)}・発光なし ｜ CC_SCN_CLOUD")
            continue
        elif t == "fog2":
            # 霧の第 2 層（雲の上面 z の帯だけ濃い）。🔴 霧のアクタの高さは推測せず読む（第 2 層の高さはアクタからのずらし）
            fogs = [a_ for a_ in eas.get_all_level_actors() if a_.get_class().get_name() == "ExponentialHeightFog"]
            assert len(fogs) == 1, f"🔴 霧のアクタが {len(fogs)} 体（1 体のはず）"
            fz = fogs[0].get_actor_location().z
            fc = fogs[0].get_editor_property("component")
            sd = unreal.ExponentialHeightFogData()
            sd.set_editor_property("fog_density", float(q["density"]))
            sd.set_editor_property("fog_height_falloff", float(q["falloff"]))
            sd.set_editor_property("fog_height_offset", float(q["z"]) * M2CM - fz)
            fc.set_editor_property("second_fog_data", sd)
            got = fc.get_editor_property("second_fog_data")
            out.append(f"{nm} 霧の第 2 層 密度 {got.get_editor_property('fog_density')}・減衰 {got.get_editor_property('fog_height_falloff')}・"
                       f"ずらし {got.get_editor_property('fog_height_offset'):.0f}cm（霧のアクタ z {fz:.0f}cm → 第 2 層の基準 {q['z']}m）")
            fogs[0].set_editor_property("tags", [unreal.Name("CC_FOG")])
            continue
        elif t == "cloud":
            # 雲の面（エンジンの Plane = 1m 四方・法線 +Z を広げる）。材は世界座標のノイズ（make_cloud_mat）
            cm = make_cloud_mat("M_CC_Scn" + nm, tuple(q["col_lo"]), tuple(q["col_hi"]), float(q["scale"]), int(q.get("levels", 5)),
                                float(q.get("ek", 1.0)), unlit=bool(int(q.get("unlit", 1))), rough=float(q.get("rough", 1.0)),
                                opacity=(float(q["opacity"]) if "opacity" in q else None))
            plane = eal.load_asset("/Engine/BasicShapes/Plane")
            sz = float(q["size"])
            a_ = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(float(q.get("cx", 0)), float(q.get("cy", 0)), float(q["z"])),
                                            unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            a_.set_actor_label(f"{PFX}SCN_{nm}")
            a_.static_mesh_component.set_static_mesh(plane)
            a_.set_actor_scale3d(unreal.Vector(sz, sz, 1.0))
            a_.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
            a_.static_mesh_component.set_material(0, cm)
            a_.set_actor_enable_collision(False)
            try_props(a_.static_mesh_component, [("cast_shadow", False)], nm)
            a_.set_editor_property("tags", [unreal.Name("CC_SCN_CLOUD"), unreal.Name("CC_SCN")])
            out.append(f"{nm} 雲の面 z={q['z']}m・{sz:.0f}m 四方")
            unreal.log_warning(f"[CC-SCN] cloud {nm}: z {q['z']} m・{sz:.0f} m 四方 ｜ 色 {q['col_lo']}〜{q['col_hi']}・ノイズ {q['scale']}・ek {q.get('ek', 1.0)}・unlit {q.get('unlit', 1)} ｜ CC_SCN_CLOUD")
            continue
        else:
            continue
        glb = os.path.join(gd, nm + ".glb")
        info = m.write_glb(glb)
        mesh = import_scn_mesh(glb, nm)
        check_scn_axes(mesh, nm, mk, mz)
        spawn_scn(f"{PFX}SCN_{nm}", mesh, mats.get(q.get("mat", "")), tag)
        tris += info["tris"]
        b = info["bounds_map"]
        unreal.log_warning(f"[CC-SCN] {t} {nm}: tris {info['tris']} ｜ 範囲 x {b[0]:.0f}〜{b[1]:.0f}・y {b[2]:.0f}〜{b[3]:.0f}・z {b[4]:.0f}〜{b[5]:.0f} m ｜ 材 {q.get('mat', '-')} ｜ {tag}")
    rep["scenery"] = f"盤面の外: {' / '.join(out)} ｜ 計 tris {tris}・灯 {n_light}"
    return rep["scenery"]


def mesh_points(mesh):
    """メッシュの頂点（UE のローカル座標 cm）。取れなければ None"""
    try:
        res = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, 0)
        verts = res[0]
        if verts and len(verts) > 100:
            return [(v.x, v.y, v.z) for v in verts]
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"[17] ProceduralMeshLibrary で頂点を取れない: {e!r}")
    try:
        smd = mesh.get_static_mesh_description(0)
        n = smd.get_vertex_count()
        out = []
        for i in range(n):
            vid = unreal.VertexID()
            vid.set_editor_property("id_value", i)
            p = smd.get_vertex_position(vid)
            out.append((p.x, p.y, p.z))
        if len(out) > 100:
            return out
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"[17] StaticMeshDescription で頂点を取れない: {e!r}")
    return None


def measure_gear(mesh):
    """機首の向き（UE のローカル）を形から出す。tools/cc_gear_intake.py と同じ測り方（左右対称の面 → 長手 → 細く低い端）"""
    P = mesh_points(mesh)
    bb = mesh.get_bounding_box()
    ext = ((bb.max.x - bb.min.x), (bb.max.y - bb.min.y), (bb.max.z - bb.min.z))
    if not P:
        return None, ext
    cx, cy = (bb.max.x + bb.min.x) / 2, (bb.max.y + bb.min.y) / 2
    Q = [(p[0] - cx, p[1] - cy, p[2]) for p in P]
    n = 64
    half = max(ext[0], ext[1]) / 2 * 1.02
    occ = set((min(n - 1, max(0, int((x / half * 0.5 + 0.5) * n))), min(n - 1, max(0, int((y / half * 0.5 + 0.5) * n))))
              for x, y, _z in Q)
    mx = set((n - 1 - u, v) for u, v in occ)
    my = set((u, n - 1 - v) for u, v in occ)
    sx = len(occ & mx) / max(1, len(occ | mx))      # 面 X = 0 で鏡映 → 一致するなら長手 = Y
    sy = len(occ & my) / max(1, len(occ | my))      # 面 Y = 0 で鏡映 → 一致するなら長手 = X
    ax = 1 if sx >= sy else 0
    other = 0 if ax == 1 else 1
    L = ext[ax]

    def end(side):
        E = [q for q in Q if (q[ax] <= -L / 2 + 0.15 * L if side < 0 else q[ax] >= L / 2 - 0.15 * L)]
        if not E:
            return 1e9
        return (max(e[other] for e in E) - min(e[other] for e in E)) * (max(e[2] for e in E) - min(e[2] for e in E))

    am, ap = end(-1), end(+1)
    nose = ("+" if ap < am else "-") + "XY"[ax]
    ratio = max(am, ap) / max(min(am, ap), 1e-9)
    return {"nose": nose, "ratio": ratio, "sym_x": sx, "sym_y": sy, "n": len(Q)}, ext


YAW_FIX = {"+X": 0.0, "+Y": -90.0, "-X": 180.0, "-Y": 90.0}   # 機首を +X へ向けるヨー（UE: +X → +Y が正）


def _front_by_eye():
    """🔴 C-4H 段 4: 機首を「目の側」で決めた機体の表（真実源 = tools/cc_gear_intake.py の FRONT_BY_EYE）。受け入れが目の側を glTF の +Z（= UE の +Y）へ回してある。
       読めなければ止める（黙って形の推定へ落ちない = 尾を前にして走らせない）"""
    import sys as _sys
    if os.path.join(REPO, "tools") not in _sys.path:
        _sys.path.insert(0, os.path.join(REPO, "tools"))
    import importlib
    import cc_gear_intake as _GI
    importlib.reload(_GI)
    return dict(_GI.FRONT_BY_EYE)


def build_one(js_path):
    js = json.load(open(js_path, encoding="utf-8"))
    level = js["level"]
    rep = {}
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

    m_floor = make_simple_mat("M_CC_Floor", (0.055, 0.052, 0.075), 0.28, metal=0.45)
    m_wall = make_simple_mat("M_CC_Wall", (0.030, 0.028, 0.042), 0.60, metal=0.20)
    m_cover = make_simple_mat("M_CC_Cover", (0.105, 0.100, 0.135), 0.50, metal=0.30)
    m_mark = make_simple_mat("M_CC_Mark", (0.130, 0.125, 0.160), 0.45, metal=0.40)
    m_rib = make_simple_mat("M_CC_CradleTemp", (0.060, 0.055, 0.080), 0.40, metal=0.55)
    m_line = make_simple_mat("M_CC_ZoneLine", (0.02, 0.02, 0.03), 0.3, emis_rgb=NEUTRAL, emis_k=1.6)
    # 制圧エリアの床 = 拡散の板（発光しない）。走る面（M_CC_Floor）は鏡に近く、当たった光が面として読めない
    #   （照り返しが光源の鏡像の位置に出る = 実写で確認）。コアの灯の届く範囲を床で読ませるため、ここだけ粗い非金属にする。
    #   🔴 光る面を貼るのではない（docs/13 §25.3: 光源が在る・縁は減衰でぼける・遮蔽で欠ける）。
    # 🔴 C-2R Round 2（1c）: 板の反射率は MPC ZoneAlbedo（R1 = 0.15 / 表 = XGearCCTuning.h ZoneAlbedo）。色見本の台も同じ材 = 連動
    mpc = ensure_cc_mpc()
    m_zone = make_zone_floor_mat("M_CC_ZoneFloor", mpc, (1.0, 1.0, 1.1), 0.80)
    m_band = make_band_mat("M_CC_ZoneLine2", mpc, NEUTRAL)
    m_cbase = make_mpc_rough_mat("M_CC_CradleBaseTemp", mpc, (0.060, 0.055, 0.080), 0.55, "CradleRough", "CradleTint")
    CUBE = eal.load_asset("/Engine/BasicShapes/Cube")
    CYL = eal.load_asset("/Engine/BasicShapes/Cylinder")
    P = js["params"]
    zone_r, spire_r, spire_h = float(P["zone_r"]), float(P["spire_r"]), float(P.get("spire_h", 18))
    x0, x1, y0, y1 = js["bounds"]

    # ---- 床（1 枚・上面 z = 0・XG_DECK）----
    pad = 14.0
    spawn_box(PFX + "FLOOR", CUBE, (x0 + x1) / 2, (y0 + y1) / 2, -0.30,
              ((x1 - x0) + 2 * pad, (y1 - y0) + 2 * pad, 0.6), mat=m_floor, tags=["XG_DECK"])
    # ---- 壁（境界の線分ごとの箱）----
    for i, w in enumerate(js["walls"]):
        spawn_box(f"{PFX}WALL_{i:03d}", CUBE, w["cx"], w["cy"], w["h"] / 2, (w["len"], w["thick"], w["h"]),
                  yaw_map=w["yaw"], mat=m_wall, tags=["XG_WALL"])
    rep["walls"] = len(js["walls"])
    # ---- 外周の保険（見えない壁）----
    for label, cx, cy, sx, sy in (("N", (x0 + x1) / 2, y1 + pad, (x1 - x0) + 2 * pad + 2, 1.0),
                                  ("S", (x0 + x1) / 2, y0 - pad, (x1 - x0) + 2 * pad + 2, 1.0),
                                  ("E", x1 + pad, (y0 + y1) / 2, 1.0, (y1 - y0) + 2 * pad + 2),
                                  ("W", x0 - pad, (y0 + y1) / 2, 1.0, (y1 - y0) + 2 * pad + 2)):
        spawn_box(f"{PFX}OUTER_{label}", CUBE, cx, cy, 10.0, (sx, sy, 20.0), hidden=True, tags=["XG_WALL"])
    # ---- 遮蔽 ----
    n_cov = 0
    for c in js["covers"]:
        if c["kind"] == "box":
            spawn_box(f"{PFX}COVER_{c['name']}", CUBE, c["cx"], c["cy"], c["h"] / 2, (c["len"], c["thick"], c["h"]),
                      yaw_map=c["yaw"], mat=m_cover, tags=["XG_COVER", "CC_ASSET_" + c["asset"]])
        else:
            # コアの炉座: 当たりは見えない円柱（半径 = spire_r）。見えは下の仮の肋（箱）
            spawn_box(f"{PFX}COVER_{c['name']}", CYL, c["cx"], c["cy"], c["h"] / 2, (2 * c["r"], 2 * c["r"], c["h"]),
                      hidden=True, tags=["XG_COVER", "CC_ASSET_" + c["asset"]])
        n_cov += 1
    rep["covers"] = n_cov
    # ---- コアの見え（資産が届くまでの仮 = 肋 5 本 + 台。球・円盤・輪ではない）+ 芯の RELIC ----
    core = [s for s in js["sites"] if s["kind"] == "core"][0]
    spawn_box(PFX + "CORE_BASE", CUBE, core["x"], core["y"], 0.6, (2 * spire_r * 0.92, 2 * spire_r * 0.92, 1.2),
              yaw_map=22.5, mat=m_cbase, collide=False)   # C-2R 1-d: 台だけ材を分ける（粗さ = MPC CradleRough）
    for k, hh in enumerate((spire_h, spire_h * 0.80, spire_h * 0.93, spire_h * 0.74, spire_h * 0.87)):
        a = math.radians(18 + 72 * k)
        spawn_box(f"{PFX}CORE_RIB_{k}", CUBE, core["x"] + spire_r * 0.78 * math.cos(a), core["y"] + spire_r * 0.78 * math.sin(a),
                  hh / 2, (1.5, 0.9, hh), yaw_map=math.degrees(a), mat=m_rib, collide=False)
    relic = None
    for p in (eal.list_assets(AI_ROOT + "/RELIC_01", recursive=True) or []):
        if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh":
            relic = eal.load_asset(p)
            break
    assert relic, "RELIC_01 のメッシュが無い（02_import_ai_assets の後に走らせる）"
    rb = relic.get_bounding_box()
    r_h = max(rb.max.z - rb.min.z, 1.0)
    r_s = RELIC_H_M * M2CM / r_h
    ra = eas.spawn_actor_from_class(unreal.StaticMeshActor,
                                    unreal.Vector(core["x"] * M2CM - (rb.max.x + rb.min.x) / 2 * r_s,
                                                  -core["y"] * M2CM - (rb.max.y + rb.min.y) / 2 * r_s,
                                                  3.0 * M2CM - rb.min.z * r_s),
                                    unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    ra.set_actor_label(PFX + "CORE_RELIC")
    ra.static_mesh_component.set_static_mesh(relic)
    ra.set_actor_scale3d(unreal.Vector(r_s, r_s, r_s))
    ra.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    ra.set_actor_enable_collision(False)
    # C-2R 1-b: コアの灯に影を付ける → RELIC は影なし（灯は RELIC の頂の 1m 上 = 自分の上面が下面を影にする。合格の見えを変えない）
    try_props(ra.static_mesh_component, [("cast_shadow", False)], "RELIC")
    rep["relic"] = f"RELIC_01 高さ {RELIC_H_M}m（等倍 ×{r_s:.2f}・影なし）"
    # ---- 制圧エリアの床（拡散の板・厚さ 2cm・当たりなし）----
    spawn_box(PFX + "ZONE_FLOOR", CYL, core["x"], core["y"], 0.01, (2 * zone_r, 2 * zone_r, 0.02), mat=m_zone, collide=False)
    # ---- 制圧エリアの縁（細い線。灯の届く範囲と同じ半径 = R-3）----
    seg = 2 * math.pi * zone_r / ZONE_LINE_N
    for k in range(ZONE_LINE_N):
        a = 2 * math.pi * (k + 0.5) / ZONE_LINE_N
        spawn_box(f"{PFX}ZONE_{k:02d}", CUBE, core["x"] + zone_r * math.cos(a), core["y"] + zone_r * math.sin(a), 0.02,
                  (seg * 1.03, 0.15, 0.05), yaw_map=math.degrees(a) + 90.0, mat=m_line, collide=False, tags=["CC_ZONELINE1"])
        # C-2R 1-a: 立てた帯（幅 3cm・高さ 8cm < 浮きの高さ 0.15m）。側面だけ光る（上から写らない）。xgear.CCZoneLine で旧い線と切替
        spawn_box(f"{PFX}ZONEB_{k:02d}", CUBE, core["x"] + zone_r * math.cos(a), core["y"] + zone_r * math.sin(a), 0.04,
                  (seg * 1.03, 0.03, 0.08), yaw_map=math.degrees(a) + 90.0, mat=m_band, collide=False, tags=["CC_ZONELINE2"])
    # ---- C-2R 3c の下見: 試し板 3 枚（16 × 30m・上面 8.03m・反射率 0.55 / 0.70 / 0.85）= 空の光だけで上を向いた面がどこまで明るいか ----
    for k, (cx_, alb) in enumerate(((-151.0, 0.55), (-134.0, 0.70), (-117.0, 0.85))):
        pm = make_probe_mat(f"M_CC_LidProbe{int(alb * 100)}", alb)
        a_ = spawn_box(f"{PFX}LIDPROBE_{k}", CUBE, cx_, -34.0, 8.03 - 0.05, (16.0, 30.0, 0.10), mat=pm, collide=False, tags=["CC_LIDPROBE"])
        no_capture(a_, f"LIDPROBE_{k}")
    rep["lidprobe"] = 3
    # ---- 標（資産が届くまでの仮 = 柱）----
    for mk in js["marks"]:
        spawn_box(f"{PFX}MARK_{mk['name']}", CUBE, mk["x"], mk["y"], mk["h"] / 2, (mk["w"], mk["w"], mk["h"]),
                  yaw_map=45.0, mat=m_mark, tags=["XG_COVER", "CC_ASSET_" + mk["asset"]])
    rep["marks"] = len(js["marks"])
    # ---- 道標の灯（無彩色・弱い）----
    for lp in js["lamps"]:
        li = eas.spawn_actor_from_class(unreal.PointLight, ue_xyz(lp["x"], lp["y"], lp["h"]), unreal.Rotator(0, 0, 0))
        li.set_actor_label(f"{PFX}LAMP_{lp['name']}")
        li.set_editor_property("tags", [unreal.Name("CC_LAMP")])   # C-2R 1c: C++ が SpecularScale を配る印（xgear.CCLampSpec）
        lc = li.get_editor_property("point_light_component")
        try_props(lc, [("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", LAMP_CD),
                       ("light_color", unreal.Color(r=int(NEUTRAL[0] * 255), g=int(NEUTRAL[1] * 255),
                                                    b=int(NEUTRAL[2] * 255), a=255)),
                       ("attenuation_radius", LAMP_RADIUS_M * M2CM), ("cast_shadows", False)], lp["name"])
    rep["lamps"] = len(js["lamps"])
    # ---- C-2R: 盤面の外の仮の形（配置ファイルの scenery 行）----
    unreal.log_warning("[CC-SCN] " + build_scenery(js, rep))

    # ---- 空・霧・露出（10_build_f2.py :985-1045 と同じ）----
    for a in list(eas.get_all_level_actors()):
        cls = a.get_class().get_name()
        if cls == "VolumetricCloud":
            eas.destroy_actor(a)
        elif cls == "DirectionalLight":
            try_props(a.get_editor_property("light_component"), [("intensity", SKY["sun_intensity"])], "Sun")
        elif cls == "SkyLight":
            c = a.get_editor_property("light_component")
            try_props(c, [("intensity", SKY["skylight_intensity"])], "SkyLight")
            try:
                c.recapture_sky()
            except Exception as e:  # noqa: BLE001
                unreal.log_warning(f"SkyLight recapture 不可: {e!r}")
        elif cls == "ExponentialHeightFog":
            try_props(a.get_editor_property("component"),
                      [("fog_density", SKY["fog_density"]), ("fog_height_falloff", SKY["fog_height_falloff"]),
                       ("fog_inscattering_luminance", unreal.LinearColor(*SKY["fog_color"], 1.0)),
                       ("enable_volumetric_fog", False)], "Fog")
        elif cls == "PostProcessVolume" and a.get_actor_label().startswith(PFX):
            eas.destroy_actor(a)
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    ppv.set_actor_label(PFX + "PPV")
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

    # ---- GameMode / PlayerStart（チーム A の 1 番機の出撃点）----
    gm_cls = unreal.load_class(None, GM_CLASS)
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src をビルドしてから実行"
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)
    sp = [q for q in js["spawns"] if q["team"] == "A"][0]
    loc = ue_xyz(sp["x"], sp["y"], 1.5)
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=-sp["yaw"])
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    if starts:
        starts[0].set_actor_location_and_rotation(loc, rot, False, False)
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, loc, rot)

    # ---- 🔴 PRISMFALL の住人が居ないこと（保証の一部）----
    bad = {}
    n_all = 0
    for a in eas.get_all_level_actors():
        n_all += 1
        cn = a.get_class().get_name()
        if cn.startswith("XGear"):
            bad[cn] = bad.get(cn, 0) + 1
    assert not bad, f"🔴 CC のレベルに XGear* のアクタが置かれている: {bad}"
    les.save_current_level()
    unreal.log_warning(f"[17] {level}: 壁 {rep['walls']} / 遮蔽 {rep['covers']} / 標 {rep['marks']} / 道標の灯 {rep['lamps']} / "
                       f"縁の線 {ZONE_LINE_N} / {rep['relic']} ｜ 全アクタ {n_all} ｜ XGear* のアクタ 0 体 ✅ ｜ GameMode = {GM_CLASS}")
    return rep


def measure_gears():
    """/Game/XGear/AI/CC_* の機体を測って Content/XGear/Data/cc_gears.gen.txt に書く"""
    rows, bad = [], []
    eye_tab = _front_by_eye()      # 🔴 C-4H 段 4
    keys = sorted({p.split("/")[4] for p in (eal.list_assets(AI_ROOT, recursive=True) or []) if p.startswith(AI_ROOT + "/CC_")})
    for key in keys:
        mesh = None
        for p in (eal.list_assets(f"{AI_ROOT}/{key}", recursive=True) or []):
            if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh":
                mesh = eal.load_asset(p)
                break
        if not mesh:
            continue
        m, ext = measure_gear(mesh)
        if not m:
            bad.append(f"{key}: 頂点を取れない")
            continue
        fix = YAW_FIX[m["nose"]]
        if (key[3:] if key.startswith("CC_") else key) in eye_tab:
            # 🔴 C-4H 段 4: 目の側で決めた機体 = 形の推定（細く低い端 = 尾）は使わない。両方を印字する
            m = dict(m, shape_nose=m["nose"], nose="+Y", by_eye=eye_tab[key[3:] if key.startswith("CC_") else key])
            fix = YAW_FIX["+Y"]
        rows.append((key, fix, ext, m))
        unreal.log_warning(f"[CC-GEAR-MEASURE] {key}: UE のローカルで 寸法 X {ext[0]:.1f} / Y {ext[1]:.1f} / Z {ext[2]:.1f} cm ｜ "
                           f"対称の一致率 面X=0 {m['sym_x']:.2f}・面Y=0 {m['sym_y']:.2f} ｜ 機首 = {m['nose']}"
                           f"{('（目の側 = cc_gear_intake.FRONT_BY_EYE・形の推定 ' + m['shape_nose'] + ' = 尾は使わない）') if m.get('by_eye') else ''}"
                           f"（両端の断面の比 {m['ratio']:.1f} 倍{'' if m['ratio'] >= 4 else ' = 🔴 差が小さい'}）→ 機首を +X へ向ける回転 {fix:+.0f}° ｜ 頂点 {m['n']}")
    assert rows, "🔴 CC の機体が 1 機も取り込まれていない（/Game/XGear/AI/CC_*）— tools/cc_gear_intake.py → 02_import_ai_assets"
    assert not bad, f"🔴 機体を測れない: {bad}"
    fixes = sorted({r[1] for r in rows})
    if len(fixes) > 1:
        # 受け入れ（cc_gear_intake）は全機の機首を glTF の +Z にそろえている。UE の中で割れたら、どちらかの判定が違う
        unreal.log_warning(f"[CC-GEAR-MEASURE] 🔴 機首の補正が機体ごとに違う（{fixes}）= 受け入れの判定と UE の中の判定が合っていない。確認部屋で前後を見る")
    out_dir = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), "XGear", "Data")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "cc_gears.gen.txt")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# 生成物（17_build_cc_basin.py が UE の中でメッシュを測って書く）。手で直さない\n")
        fh.write("# 鍵 | 機首を +X へ向ける回転° | 寸法 X cm | Y cm | Z cm | 機首（UE のローカル）| 両端の断面の比\n")
        for key, fix, ext, m in rows:
            fh.write(f"{key}|{fix:.0f}|{ext[0]:.1f}|{ext[1]:.1f}|{ext[2]:.1f}|{m['nose']}|{m['ratio']:.1f}\n")
    unreal.log_warning(f"[CC-GEAR-MEASURE] {len(rows)} 機 → {out}")
    return len(rows)


build_error = None
try:
    jsons = sorted(glob.glob(os.path.join(REPO, "data", "cc_*.build.json")))
    # 🔴 C-2N-B: builder = kit の建材は 18_build_cc_kit.py が建てる（ここでは建てない）
    jsons = [j for j in jsons if json.load(open(j, encoding="utf-8")).get("builder") != "kit"]
    assert jsons, "data/cc_*.build.json が無い（tools/cc_layout.py --emit を先に）"
    n_gear = measure_gears()
    for jp in jsons:
        build_one(jp)
except Exception:  # noqa: BLE001
    build_error = traceback.format_exc()
    unreal.log_error("🔴 構築中に例外:\n" + build_error)
finally:
    if build_error:
        unreal.log_error(f"=== 17_build_cc_basin {VER} END（🔴 例外あり — トレースバックを CC へ） ===")
    else:
        unreal.log_warning(f"=== 17_build_cc_basin {VER} END（正常終了・保存済み） ===")
