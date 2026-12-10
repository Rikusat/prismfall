# -*- coding: utf-8 -*-
"""27_build_cc_dark.py — tune6（Ric 2026-12-11 03:04・docs/78 §5z-31・docs/80 §13.24）: コアを囲む電光の輪の材と、終盤の暗闇の稲光の材。
   UE のエディタの Python で回す（tools/look/beta/tune6/scripts/dark_assets.sh = 1 本 1 ジョブ）。🔴 18（盤面の建て直し）は回さない = 盤面の資産・レベルは変えない。
   作る物（/Game/XGear/CC/Sky/ の下だけ）:
     M_CC_NeonRing    加算の半透明・無灯火。輪の軸のまわりの太い管（殻 = 設計の類 NEON_A / NEON_B）に、視線と輪の軸の最短の距離で
                      「白く飛んだ細い芯 + 濃い色の鞘 + 色のにじみ + 裾」を描く。色と形の値は C++（AXGearCCBoardView）が動的な材へ配る。
                      輪の中心・半径・殻の半径も C++ が部品の見えの範囲から配る（焼いた定数を持たない = 設計を変えても材は作り直さない）。
     MPC_XGearCCDark  稲光の値の入れ物（C++ が書く）。
     M_CC_Lightning   加算の半透明・無灯火・両面。空の球の内側に、地平線の彼方の稲光（青と赤の 2 本が交わる）と雲の底の照り返しを描く。
   もう在れば、消さずに中身だけ入れ替える（材 = 中のノードを消して組み直す）。"""
import traceback

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
DIR = "/Game/XGear/CC/Sky"
KIT_MPC = "/Game/XGear/CC/KitMaterials/MPC_XGearCCKit"
VER = "v1"

NEON_HLSL = r"""
float3 V = normalize(Pw - Cam);
float2 dxy = Pw.xy - RC.xy;
float2 rad = dxy / max(length(dxy), 1.0);
float3 Ax = float3(RC.xy + rad * RR, RC.z);
float3 T = float3(-rad.y, rad.x, 0.0);
float3 Cx = cross(V, T);
float cl = max(length(Cx), 0.05);
float d = abs(dot(Pw - Ax, Cx)) / cl;
float shell = max(Dim.x, 0.05) * 100.0;
float core = max(Dim.y, 0.01) * 100.0;
float s = saturate(d / shell);
float win = saturate((0.94 - s) / 0.94);
win = win * win * (3.0 - 2.0 * win);
float dist = length(Pw - Cam);
float sc = max(core, dist * PixK);
float ct = exp(-(d * d) / (sc * sc)) * sqrt(core / sc);
float sw = sc * max(SheathW, 1.0);
float st = exp(-(d * d) / (sw * sw)) * sqrt(core / sc);
float hw = max(HaloW, 0.02);
float hl = exp(-(s * s) / (hw * hw));
float tl = pow(1.0 - s, max(Dim.z, 0.5));
float thick = min(1.0 / cl, 2.2);
float mm = 0.0;
if (Hold >= 0.0) { mm = saturate(Hold); }
else if (Site > -0.5) { mm = saturate((Site < 0.5) ? Mix.x : ((Site < 1.5) ? Mix.y : Mix.z)); }
else if (WobF > 0.0) { mm = 0.5 - 0.5 * cos(6.2831853 * Tm * WobF); }
float3 col = (mm < 0.5) ? lerp(A.rgb, Mid.rgb, mm * 2.0) : lerp(Mid.rgb, B.rgb, mm * 2.0 - 1.0);
float I = max(max(col.r, col.g), max(col.b, 1e-4));
float3 hue = col / I;
float3 hot = saturate(hue * 0.30 + 0.74) * I;
return (hot * (Shape.x * ct) + col * (SheathK * st + Shape.y * hl + Shape.z * tl)) * (win * thick);
"""


def _ex(m, cls_, x, y, **props):
    e = mel.create_material_expression(m, cls_, x, y)
    for k_, v_ in props.items():
        e.set_editor_property(k_, v_)
    return e


def _custom(m, code, out_type, desc, wires, x, y):
    cu = _ex(m, unreal.MaterialExpressionCustom, x, y)
    cu.set_editor_property("code", code)
    cu.set_editor_property("output_type", out_type)
    cu.set_editor_property("description", desc)
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        assert mel.connect_material_expressions(e, "", cu, nm), f"🔴 {desc}: 入力 {nm} がつながらない"
    return cu


def _mat(name):
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        assert m is not None, f"🔴 材を読めない: {path}"
        mel.delete_all_material_expressions(m)   # 中のノードだけ消して組み直す（在る資産を消して作り直さない）
    else:
        m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    assert m is not None, f"🔴 材を作れない: {path}"
    return m, path


def _mul(m, a, b, x, y):
    e = _ex(m, unreal.MaterialExpressionMultiply, x, y)
    assert mel.connect_material_expressions(a, "", e, "A") and mel.connect_material_expressions(b, "", e, "B"), "🔴 掛け算がつながらない"
    return e


def make_neon_mat(kit_mpc):
    m, path = _mat("M_CC_NeonRing")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", False)
    V = unreal.MaterialExpressionVectorParameter
    S = unreal.MaterialExpressionScalarParameter

    def vp(name, y, dv):
        return _ex(m, V, -1500, y, parameter_name=name, default_value=unreal.LinearColor(*dv))

    def sp(name, y, dv):
        return _ex(m, S, -1500, y, parameter_name=name, default_value=float(dv))

    def cp(name, y):
        e = _ex(m, unreal.MaterialExpressionCollectionParameter, -1500, y)
        e.set_editor_property("collection", kit_mpc)
        e.set_editor_property("parameter_name", name)
        return e

    wires = [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1500, -900)), ("Cam", _ex(m, unreal.MaterialExpressionCameraPositionWS, -1500, -820)),
             ("RC", vp("NeonRC", -740, (0.0, 0.0, 1200.0, 1.0))), ("RR", sp("NeonR", -560, 4200.0)),
             ("Dim", vp("NeonDim", -480, (2.4, 0.20, 2.2, 1.0))), ("PixK", sp("NeonPixK", -300, 0.0009)),
             ("Shape", vp("NeonShape", -220, (14.0, 3.2, 0.9, 1.0))), ("HaloW", sp("NeonHaloW", -40, 0.30)),
             ("SheathK", sp("NeonSheathK", 40, 9.0)), ("SheathW", sp("NeonSheathW", 120, 2.6)),
             ("A", vp("NeonA", 200, (0.28, 0.29, 0.30, 1.0))), ("Mid", vp("NeonMid", 380, (0.28, 0.29, 0.30, 1.0))), ("B", vp("NeonB", 560, (0.28, 0.29, 0.30, 1.0))),
             ("Site", sp("NeonSite", 740, -1.0)), ("Hold", sp("NeonHold", 820, -1.0)), ("WobF", sp("NeonWobF", 900, 0.0)),
             ("Mix", cp("GlowMix", 980)), ("Tm", _ex(m, unreal.MaterialExpressionTime, -1500, 1060))]
    cu = _custom(m, NEON_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, "CCNeonRing", wires, -800, 0)
    out = _mul(m, _mul(m, cu, cp("EmisK", 1140), -500, 100), sp("NeonGain", 1220, 1.0), -300, 100)
    assert mel.connect_material_property(out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR), "🔴 電光の輪の材: 発光がつながらない"
    assert mel.connect_material_property(_ex(m, unreal.MaterialExpressionConstant, -300, 300, r=1.0), "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


try:
    _kit = eal.load_asset(KIT_MPC)
    assert _kit is not None, f"🔴 盤面の材の表が無い: {KIT_MPC}（content 18 を先に）"
    make_neon_mat(_kit)
    unreal.log_warning(f"[CC-DARK] 作った {VER}: {DIR}/M_CC_NeonRing（加算の半透明・無灯火・芯 + 鞘 + にじみ + 裾）")
    unreal.log_warning(f"=== 27_build_cc_dark {VER} END（正常終了・保存済み）===")
except Exception:  # noqa: BLE001
    unreal.log_error("🔴 27_build_cc_dark 失敗:\n" + traceback.format_exc())
    raise
