"""
24_build_cc_team_rim — CORE CONQUEST の機体の「チームの縁の光」の材を作る（完成フェーズ 段 7・K10 の F 軸「敵と味方を 1 秒で」）。

なぜ: 批評役 5 ラウンド続けて「機体の体にチームの色が無い（敵のアサルトが自機と同じ姿と色）= 頭上の印と枠が頼り」。
      体の材（Ric の資産）は触らない。メッシュの重ね描き（Overlay Material）で、輪郭だけをチームの色で光らせる。
作る物（/Game/XGear/Materials・git には入れない = 毎回ここから作る）:
  M_CC_TeamRim … 足し算（Additive）・光を受けない（Unlit）。
      色 = TeamColor × Intensity × 縁の強さ（1 − 法線とカメラの向きの内積）^RimPow
      近いほど薄い（NearFadeM〜NearFadeM×2 の間で 0 → 1）= 至近の滲み（docs/13 §19）を作らない
      遠いほど少し強い（FarBoost・40 m で最大）= 遠目の見分けを助ける
  値は C++（XGearCCPawn::ApplyTeamLook）が動的インスタンスに書く。切り替え = xgear.CCTeamRim（1 = 既定 / 0 = 前の形）。

🔴 0 件の ✅ を出さない: 材が作れなければ例外で落とす。
"""
import unreal

VER = "v6"   # p228: M_CC_AllySil（壁越しの味方の影）
DIR = "/Game/XGear/Materials"
NAME = "M_CC_TeamRim"

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary

# 入力: N（頂点の法線・世界）・V（カメラへの向き・世界）・Depth（画素の深さ cm）・TeamColor・Intensity・RimPow・NearFadeM・FarBoost
HLSL = """
float ndv = saturate(dot(normalize(N), normalize(V)));
float rim = pow(1.0 - ndv, max(RimPow, 0.5));
float dm = Depth / 100.0;
float nf = saturate((dm - NearFadeM) / max(NearFadeM, 0.1));
float far = 1.0 + FarBoost * saturate((dm - 10.0) / 30.0);
return TeamColor.rgb * (Intensity * rim * nf * far);
"""

SCALARS = [("Intensity", 1.2), ("RimPow", 2.5), ("NearFadeM", 4.0), ("FarBoost", 0.8)]


def ex(m, cls, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    if e is None:
        raise RuntimeError(f"🔴 式を作れない: {cls}")
    return e


def main():
    unreal.log_warning(f"=== 24_build_cc_team_rim {VER} START ===")
    if not eal.does_directory_exist(DIR):
        eal.make_directory(DIR)
    path = f"{DIR}/{NAME}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(NAME, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    cu = ex(m, unreal.MaterialExpressionCustom, -600, 0)
    cu.set_editor_property("code", HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("description", "CCTeamRim")
    wires = [("N", ex(m, unreal.MaterialExpressionVertexNormalWS, -1100, -300)),
             ("V", ex(m, unreal.MaterialExpressionCameraVectorWS, -1100, -200)),
             ("Depth", ex(m, unreal.MaterialExpressionPixelDepth, -1100, -100))]
    y = 0
    for nm, dv in SCALARS:
        p = ex(m, unreal.MaterialExpressionScalarParameter, -1100, y)
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", float(dv))
        wires.append((nm, p))
        y += 90
    tc = ex(m, unreal.MaterialExpressionVectorParameter, -1100, y)
    tc.set_editor_property("parameter_name", "TeamColor")
    tc.set_editor_property("default_value", unreal.LinearColor(0.2, 0.55, 1.0, 1.0))
    wires.append(("TeamColor", tc))
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 入力 {nm} がつながらない")
    if not mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("🔴 色の出力がつながらない")
    mel.recompile_material(m)
    if not eal.save_asset(path):
        raise RuntimeError("🔴 保存できない")
    unreal.log_warning(f"=== 24_build_cc_team_rim {VER} END（正常終了・保存済み・{path}）===")


# ── docs/93 P1 3 つ目（p219）: 半透明の色の膜 + 濃い縁（xgear.CCFxP1 のビット 4）
TINT_NAME = "M_CC_TeamTint"
TINT_COMMON = """
float ndv = saturate(dot(normalize(N), normalize(V)));
float rim = pow(1.0 - ndv, max(RimPow, 0.5));
float dm = Depth / 100.0;
float nf = NearFadeM > 0.01 ? saturate((dm - NearFadeM) / NearFadeM) : 1.0;
float far = 1.0 + FarBoost * saturate((dm - 10.0) / 30.0);
"""
TINT_E = TINT_COMMON + """
float3 t3 = TeamColor.rgb * TeamColor.rgb * TeamColor.rgb;
float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));
return sat * (Glow * (0.55 + rim * 1.3));
"""
TINT_O = TINT_COMMON + """
return saturate((Wash + rim * RimOp) * Intensity * nf * far);
"""
TINT_SCALARS = [("Intensity", 1.0), ("RimPow", 2.2), ("NearFadeM", 1.5), ("FarBoost", 0.6), ("Glow", 7.0), ("Wash", 0.34), ("RimOp", 1.0)]


def build_tint():
    path = f"{DIR}/{TINT_NAME}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(TINT_NAME, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    src = {"N": ex(m, unreal.MaterialExpressionVertexNormalWS, -1100, -300),
           "V": ex(m, unreal.MaterialExpressionCameraVectorWS, -1100, -200),
           "Depth": ex(m, unreal.MaterialExpressionPixelDepth, -1100, -100)}
    y = 0
    for nm, dv in TINT_SCALARS:
        p = ex(m, unreal.MaterialExpressionScalarParameter, -1100, y)
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", float(dv))
        src[nm] = p
        y += 90
    tc = ex(m, unreal.MaterialExpressionVectorParameter, -1100, y)
    tc.set_editor_property("parameter_name", "TeamColor")
    tc.set_editor_property("default_value", unreal.LinearColor(0.2, 0.55, 1.0, 1.0))
    src["TeamColor"] = tc

    def node(code, out_type, names, yy, desc):
        cu = ex(m, unreal.MaterialExpressionCustom, -600, yy)
        cu.set_editor_property("code", code)
        cu.set_editor_property("output_type", out_type)
        cu.set_editor_property("description", desc)
        ins = []
        for nm in names:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", nm)
            ins.append(ci)
        cu.set_editor_property("inputs", ins)
        for nm in names:
            if not mel.connect_material_expressions(src[nm], "", cu, nm):
                raise RuntimeError(f"🔴 {TINT_NAME}: 入力 {nm} がつながらない")
        return cu

    ce = node(TINT_E, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "V", "Depth", "RimPow", "NearFadeM", "FarBoost", "TeamColor", "Glow"], 0, "CCTeamTintE")
    co = node(TINT_O, unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["N", "V", "Depth", "RimPow", "NearFadeM", "FarBoost", "Wash", "RimOp", "Intensity"], 400, "CCTeamTintO")
    # p222: 殻の部品で描く = 法線の向きへ少し押し出す（体の面と重ならない）
    push = ex(m, unreal.MaterialExpressionConstant, -700, 760)
    push.set_editor_property("r", 0.8)
    wpo = ex(m, unreal.MaterialExpressionMultiply, -500, 700)
    if not mel.connect_material_expressions(src["N"], "", wpo, "A") or not mel.connect_material_expressions(push, "", wpo, "B"):
        raise RuntimeError(f"🔴 {TINT_NAME}: 押し出しの式がつながらない")
    if not mel.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        raise RuntimeError(f"🔴 {TINT_NAME}: 押し出しの出力がつながらない")
    if not mel.connect_material_property(ce, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR) or not mel.connect_material_property(co, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {TINT_NAME}: 出力がつながらない")
    mel.recompile_material(m)
    if not eal.save_asset(path):
        raise RuntimeError(f"🔴 {TINT_NAME}: 保存できない")
    unreal.log_warning(f"=== 24_build_cc_team_rim {VER}: {TINT_NAME} を作った（{path}）===")


# ── p228（Ric 2026-11-23・docs/78 §5p-3）: 壁越しの味方 = 機体の影（チームの色で塗った機体の形）
#    半透明・光を受けない・深さの検査なし（壁の向こうでも描く）。画素ごとの門 = 「その画素の手前の物（SceneDepth）が、機体の手前の端より近い」ときだけ塗る:
#      手前の物までの視線の上の距離 = SceneDepth × |画素 − カメラ| ÷ PixelDepth / 機体の手前の端 = |ObjPos − カメラ| − Radius（C++ が毎フレーム書く = 体の箱の張り出し）
#    🔴 画素の自分の深さとは比べない（機体の向こう側の面が、こちら側の面で「隠れている」と数えられる）。
SIL_NAME = "M_CC_AllySil"
SIL_E = """
float3 t3 = TeamColor.rgb * TeamColor.rgb * TeamColor.rgb;
float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));
return sat * Glow;
"""
SIL_O = """
float3 toP = Pw - CamP;
float tOcc = ScnDepth * length(toP) / max(PixDepth, 1.0);
float nearT = length(ObjPos.rgb - CamP) - Radius;
float tPawn = CustD.r * length(toP) / max(PixDepth, 1.0);
float pawnFront = step(abs(tPawn - tOcc), max(0.004 * tOcc, 8.0));
return saturate(Opacity) * saturate((nearT - tOcc) / 6.0) * (1.0 - pawnFront);
"""
SIL_SCALARS = [("Opacity", 0.55), ("Glow", 5.0), ("Radius", 0.0)]


def build_sil():
    path = f"{DIR}/{SIL_NAME}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(SIL_NAME, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    got = None
    for prop in ("disable_depth_test", "b_disable_depth_test"):
        try:
            m.set_editor_property(prop, True)
            got = bool(m.get_editor_property(prop))
            break
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"[24_build_cc_team_rim] {SIL_NAME}: 属性 {prop} は無い（{e}）")
    if got is not True:
        raise RuntimeError(f"🔴 {SIL_NAME}: 深さの検査なし（bDisableDepthTest）を立てられない = 壁越しに描けない（読み戻し {got}）")
    src = {"Pw": ex(m, unreal.MaterialExpressionWorldPosition, -1100, -400),
           "CamP": ex(m, unreal.MaterialExpressionCameraPositionWS, -1100, -300),
           "ScnDepth": ex(m, unreal.MaterialExpressionSceneDepth, -1100, -200),
           "PixDepth": ex(m, unreal.MaterialExpressionPixelDepth, -1100, -100)}
    # p231: 機体の胴体だけが描く深さ（CustomDepth）= その画素のいちばん手前の不透明な物が機体なら塗らない（手前の敵・自機を覆わない）
    cd = ex(m, unreal.MaterialExpressionSceneTexture, -1100, -500)
    cd.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_CUSTOM_DEPTH)
    src["CustD"] = cd
    y = 0
    for nm, dv in SIL_SCALARS:
        p = ex(m, unreal.MaterialExpressionScalarParameter, -1100, y)
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", float(dv))
        src[nm] = p
        y += 90
    for nm, dv in (("TeamColor", (0.2, 0.55, 1.0, 1.0)), ("ObjPos", (0.0, 0.0, 0.0, 0.0))):
        v = ex(m, unreal.MaterialExpressionVectorParameter, -1100, y)
        v.set_editor_property("parameter_name", nm)
        v.set_editor_property("default_value", unreal.LinearColor(*dv))
        src[nm] = v
        y += 200

    def node(code, out_type, names, yy, desc):
        cu = ex(m, unreal.MaterialExpressionCustom, -600, yy)
        cu.set_editor_property("code", code)
        cu.set_editor_property("output_type", out_type)
        cu.set_editor_property("description", desc)
        ins = []
        for nm in names:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", nm)
            ins.append(ci)
        cu.set_editor_property("inputs", ins)
        for nm in names:
            if not mel.connect_material_expressions(src[nm], "", cu, nm):
                raise RuntimeError(f"🔴 {SIL_NAME}: 入力 {nm} がつながらない")
        return cu

    ce = node(SIL_E, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["TeamColor", "Glow"], 0, "CCAllySilE")
    co = node(SIL_O, unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["Pw", "CamP", "ScnDepth", "PixDepth", "ObjPos", "Radius", "Opacity", "CustD"], 400, "CCAllySilO")
    if not mel.connect_material_property(ce, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR) or not mel.connect_material_property(co, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {SIL_NAME}: 出力がつながらない")
    mel.recompile_material(m)
    if not eal.save_asset(path):
        raise RuntimeError(f"🔴 {SIL_NAME}: 保存できない")
    unreal.log_warning(f"=== 24_build_cc_team_rim {VER}: {SIL_NAME} を作った（{path}・深さの検査なし {got}・半透明・光を受けない）===")


build_sil()
build_tint()
main()
