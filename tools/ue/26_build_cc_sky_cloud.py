# -*- coding: utf-8 -*-
"""26_build_cc_sky_cloud.py — β 空の流れ（Ric 2026-11-27・docs/80 §13.23・docs/83 §13.18）: 空に貼る軽い雲の材と、その値の入れ物（MPC）。
   UE のエディタの Python で回す（tools/look/beta/board/sky_assets.sh = 1 本 1 ジョブ）。🔴 18（盤面の建て直し）は回さない = 盤面の資産・レベルは変えない。
   作る物（/Game/XGear/CC/Sky/ の下だけ）:
     MPC_XGearCCSky   値の入れ物。実行時に C++（AXGearCCBoardView::ApplySkyFlow）が書く:
                        CloudA = (量 0〜1・模様の細かさ・縁のやわらかさ・不透明度) / CloudB = (流れ x・流れ y・光の当たりの強さ・地平で薄れる高さ)
                        CloudC = (細かい縁の強さ・細かい縁の細かさ・量 0 のしきい値・量 1 のしきい値)
                        CloudLit = 明るい側の色（場の線形・露出の分は C++ が掛ける）/ CloudShade = 暗い側の色
     M_CC_SkyCloud    半透明・無灯火・両面。空の球（半径 29.5 km・C++ が実行時に置く）の内側に、雑音の雲を描く:
                        平らな層への投影（地平へ向かって詰まる）・量 = しきい値・太陽の側へずらした雑音との差で縁を明るく・厚い所を暗く・時間でゆっくり流す。
                        立体の雲（VolumetricCloud = GPU +3.7 ms）の代わり = 雑音 9 回 / 画素（空の画素だけ・量 0 のときは 0 回）。
   もう在れば、消さずに中身だけ入れ替える（MPC = 値の一覧を書き直す / 材 = 中のノードを消して組み直す）。"""
import traceback

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
DIR = "/Game/XGear/CC/Sky"
MPC_NAME = "MPC_XGearCCSky"
MAT_NAME = "M_CC_SkyCloud"
VER = "v2"

CLOUD_HLSL = r"""
struct FCl
{
    float h2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
    float vn(float2 p)
    {
        float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(h2(i), h2(i + float2(1, 0)), f.x), lerp(h2(i + float2(0, 1)), h2(i + float2(1, 1)), f.x), f.y);
    }
    float fbm(float2 p)
    {
        float a = 0.5; float s = 0.0;
        for (int i = 0; i < 4; i++) { s += a * vn(p); p = p * 2.03 + 17.3; a *= 0.5; }
        return s / 0.9375;
    }
    float fbm3(float2 p)
    {
        float a = 0.5; float s = 0.0;
        for (int i = 0; i < 3; i++) { s += a * vn(p); p = p * 2.11 + 9.7; a *= 0.5; }
        return s / 0.875;
    }
};
FCl C;
float3 d = normalize(Pw - CamP);
float z = d.z;
float Amt = saturate(CloudA.x);
float4 R = float4(0.0, 0.0, 0.0, 0.0);
if (Amt > 0.002 && z > 0.01)
{
    // 平らな雲の層への投影（地平へ向かって詰まる）+ ゆっくり流す。大きな塊（4 段の雑音）に、細かい縁（3 段・少し速く流す）を足す
    float2 p = d.xy / (z + 0.22) * CloudA.y + Tm * CloudB.xy;
    float b = C.fbm(p);
    float dt = C.fbm3(p * CloudC.y + 11.3 + Tm * CloudB.xy * 1.7);
    float n = b + (dt - 0.5) * CloudC.x;
    float thr = lerp(CloudC.z, CloudC.w, Amt);
    float cov = smoothstep(thr, thr + max(CloudA.z, 0.01), n);
    if (cov > 0.001)
    {
        float3 sd = normalize(SunD);
        float2 sh = sd.xy / max(length(sd.xy), 1e-3);
        // 太陽の側へ少しずらした所の濃さとの差 = 太陽の側の縁が明るい / 厚い所（芯）は影
        float bS = C.fbm(p + sh * 0.16);
        float lit = saturate(0.5 + (b - bS) * CloudB.z);
        float core = smoothstep(thr, thr + 0.24, n);
        float su = saturate(dot(d, sd));
        float k = saturate(0.30 + 0.70 * lit - 0.28 * core + 0.35 * su * su * su);
        float3 col = lerp(CloudShade.rgb, CloudLit.rgb, k);
        float a = cov * smoothstep(0.01, max(CloudB.w, 0.02), z) * saturate(CloudA.w);
        R = float4(col, a);
    }
}
return R;
"""


def _ex(m, cls_, x, y, **props):
    e = mel.create_material_expression(m, cls_, x, y)
    for k_, v_ in props.items():
        e.set_editor_property(k_, v_)
    return e


def _mask(m, src, x, y, **ch):
    e = _ex(m, unreal.MaterialExpressionComponentMask, x, y, r=ch.get("r", False), g=ch.get("g", False), b=ch.get("b", False), a=ch.get("a", False))
    assert mel.connect_material_expressions(src, "", e, ""), "🔴 マスクがつながらない"
    return e


def ensure_mpc():
    path = f"{DIR}/{MPC_NAME}"
    # 🔴 在る資産は消さずに中身だけ入れ替える（同じ名前を消して作り直すと、画面なしの起動では「もう在る」で作れない = 実走 2026-11-27）
    mpc = eal.load_asset(path) if eal.does_asset_exist(path) else at.create_asset(MPC_NAME, DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    assert mpc is not None, "🔴 MPC を作れない / 読めない"
    vs = []
    for nm, dv in (("CloudA", (0.0, 1.6, 0.10, 0.92)), ("CloudB", (0.004, 0.0015, 2.2, 0.12)),
                   ("CloudC", (0.34, 3.7, 0.74, 0.40)),
                   ("CloudLit", (1.0, 1.0, 1.0, 1.0)), ("CloudShade", (0.5, 0.5, 0.6, 1.0))):
        v = unreal.CollectionVectorParameter()
        v.set_editor_property("parameter_name", nm)
        v.set_editor_property("default_value", unreal.LinearColor(*dv))
        vs.append(v)
    mpc.set_editor_property("vector_parameters", vs)
    eal.save_asset(path)
    return mpc


def make_cloud_mat(mpc):
    path = f"{DIR}/{MAT_NAME}"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
        assert m is not None, "🔴 材を読めない"
        mel.delete_all_material_expressions(m)   # 中のノードだけ消して組み直す
    else:
        m = at.create_asset(MAT_NAME, DIR, unreal.Material, unreal.MaterialFactoryNew())
    assert m is not None, "🔴 材を作れない"
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    for nm, v in (("use_translucency_vertex_fog", False), ("apply_cloud_fogging", False)):
        try:
            m.set_editor_property(nm, v)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"[CC-SKYCLOUD] {nm} 設定不可: {e!r}")
    cu = _ex(m, unreal.MaterialExpressionCustom, -900, 0)
    cu.set_editor_property("code", CLOUD_HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cu.set_editor_property("description", "CCSkyCloud")

    def cp(name, y):
        e = _ex(m, unreal.MaterialExpressionCollectionParameter, -1500, y)
        e.set_editor_property("collection", mpc)
        e.set_editor_property("parameter_name", name)
        return e

    wires = [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1500, 0)), ("CamP", _ex(m, unreal.MaterialExpressionCameraPositionWS, -1500, 80)),
             ("SunD", _ex(m, unreal.MaterialExpressionSkyAtmosphereLightDirection, -1500, 160, light_index=0)),
             ("Tm", _ex(m, unreal.MaterialExpressionTime, -1500, 240)),
             ("CloudA", cp("CloudA", 320)), ("CloudB", cp("CloudB", 400)), ("CloudC", cp("CloudC", 440)), ("CloudLit", cp("CloudLit", 480)), ("CloudShade", cp("CloudShade", 560))]
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        assert mel.connect_material_expressions(e, "", cu, nm), f"🔴 軽い雲の材: 入力 {nm} がつながらない"
    assert mel.connect_material_property(_mask(m, cu, -500, -40, r=True, g=True, b=True), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    assert mel.connect_material_property(_mask(m, cu, -500, 80, a=True), "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


try:
    _mpc = ensure_mpc()
    _m = make_cloud_mat(_mpc)
    unreal.log_warning(f"[CC-SKYCLOUD] 作った {VER}: {DIR}/{MPC_NAME}（ベクトルの値 5 つ）・{DIR}/{MAT_NAME}（半透明・無灯火・両面・雑音 11 回 / 画素・雲の無い画素は 7 回）")
    unreal.log_warning(f"=== 26_build_cc_sky_cloud {VER} END（正常終了・保存済み）===")
except Exception:  # noqa: BLE001
    unreal.log_error("🔴 26_build_cc_sky_cloud 失敗:\n" + traceback.format_exc())
    raise
