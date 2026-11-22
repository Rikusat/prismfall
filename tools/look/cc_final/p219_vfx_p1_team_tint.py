# -*- coding: utf-8 -*-
"""p219 — docs/93 P1（VFX）3 つ目 = 機体の色分け（xgear.CCFxP1 のビット 4）。
   今 = 足し算の縁の光（M_CC_TeamRim・自機には付けない）。批評役（完成フェーズ 7 ラウンド + P1 5 ラウンド）の残り:
     「機体の体にチームの色が無い」「手前の自機の翼がマゼンタで青の側に見えない」「白い結晶の前で青が白へ抜ける」
   作る物（ビット 4 が立っているときだけ・体の材 = Ric の資産は触らない = 重ね描きのまま）:
     M_CC_TeamTint = 半透明（足し算でない）・チームの濃い色。体の全面に薄い色の膜（Wash）+ 輪郭に濃い縁（白い盤面の上でも色が残る = docs/92 §6.6）
     自機にも付ける（近くで薄れない・膜は薄く）= 自分がどちらのチームかが機体で読める
   戻す = xgear.CCFxP1 のビット 4 を落とす（3）= 前の縁の光のまま。
   py -3 -X utf8 tools/look/cc_final/p219_vfx_p1_team_tint.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
P24 = os.path.join(REPO, "tools", "ue", "24_build_cc_team_rim.py")


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:90]))
    return s.replace(a, b)


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def main():
    t = io.open(P24, encoding="utf-8").read()
    t = rep(t, 'VER = "v1"', 'VER = "v2"', "24")
    t = rep(t, "\n\nmain()\n", '''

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
TINT_SCALARS = [("Intensity", 1.0), ("RimPow", 2.2), ("NearFadeM", 1.5), ("FarBoost", 0.6), ("Glow", 3.0), ("Wash", 0.20), ("RimOp", 0.85)]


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
    if not mel.connect_material_property(ce, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR) or not mel.connect_material_property(co, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {TINT_NAME}: 出力がつながらない")
    mel.recompile_material(m)
    if not eal.save_asset(path):
        raise RuntimeError(f"🔴 {TINT_NAME}: 保存できない")
    unreal.log_warning(f"=== 24_build_cc_team_rim {VER}: {TINT_NAME} を作った（{path}）===")


build_tint()
main()
''', "24")

    pc = os.path.join(X, "XGearCCPawn.cpp")
    crlf_c, c = load(pc)
    c = rep(c, "static int32 GXGearCCCamCollide = 1;\n",
            "// docs/93 P1 3 つ目（p219）: 半透明の色の膜 + 濃い縁（xgear.CCFxP1 のビット 4）。無ければ前の縁の光へ落ちる\n"
            "static UMaterialInterface* XGearCCTeamTintMat()\n{\n"
            "\tstatic TWeakObjectPtr<UMaterialInterface> Cache;\n\tstatic bool bTried = false;\n"
            "\tif (!Cache.IsValid() && !bTried)\n\t{\n\t\tbTried = true;\n"
            "\t\tCache = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/Materials/M_CC_TeamTint.M_CC_TeamTint\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
            "\t\tif (Cache.IsValid()) { Cache->AddToRoot(); }\n"
            "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-LOOK] チームの色の膜の材: %s\"), Cache.IsValid() ? TEXT(\"読めた（/Game/XGear/Materials/M_CC_TeamTint）\") : TEXT(\"無い = 前の縁の光のまま（content の工程 24 を回す）\"));\n"
            "\t}\n\treturn Cache.Get();\n}\n\n"
            "static int32 GXGearCCCamCollide = 1;\n", "Pawn")
    c = rep(c, "\tbTeamRimOn = WantTeamRim();\n\tif (Body && GetNetMode() != NM_DedicatedServer)\n\t{\n\t\tUMaterialInterface* Rim = bTeamRimOn ? XGearCCTeamRimMat() : nullptr;\n",
            "\tbTeamRimOn = WantTeamRim();\n\tbTeamTintOn = (XGearCCCfg::FxP1() & 4) != 0;\n\tif (Body && GetNetMode() != NM_DedicatedServer)\n\t{\n"
            "\t\tUMaterialInterface* Tint = (bTeamRimOn && bTeamTintOn) ? XGearCCTeamTintMat() : nullptr;   // p219: 色の膜（半透明）。無ければ前の縁の光\n"
            "\t\tconst bool bMine = IsLocallyControlled();\n"
            "\t\tUMaterialInterface* Rim = Tint ? Tint : ((bTeamRimOn && !bMine) ? XGearCCTeamRimMat() : nullptr);\n", "Pawn")
    c = rep(c, "\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Intensity\"), FMath::Clamp(GXGearCCTeamRimK, 0.f, 2.5f));",
            "\t\t\tif (Tint)\n\t\t\t{\n"
            "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Wash\"), bMine ? 0.10f : 0.20f);          // 自機 = 膜は薄く（Ric の資産の色を残す）\n"
            "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"NearFadeM\"), bMine ? 0.f : 1.5f);      // 自機 = 近くで薄れない\n"
            "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"RimOp\"), bMine ? 0.70f : 0.85f);\n"
            "\t\t\t}\n"
            "\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Intensity\"), FMath::Clamp(GXGearCCTeamRimK, 0.f, 2.5f) / (Tint ? 1.2f : 1.f));   // 色の膜 = 既定 1.2 を 1 に読む", "Pawn")
    c = rep(c, "\treturn GXGearCCTeamRim != 0 && XGearCCCfg::FxLook() >= 2 && !IsLocallyControlled() && GetNetMode() != NM_DedicatedServer;\n",
            "\t// p219: 色の膜（ビット 4）のときは自機にも付ける\n"
            "\treturn GXGearCCTeamRim != 0 && XGearCCCfg::FxLook() >= 2 && (!IsLocallyControlled() || (XGearCCCfg::FxP1() & 4) != 0) && GetNetMode() != NM_DedicatedServer;\n", "Pawn")
    c = rep(c, "\tif (bLookApplied && WantTeamRim() != bTeamRimOn) { ApplyTeamLook(); }",
            "\tif (bLookApplied && (WantTeamRim() != bTeamRimOn || ((XGearCCCfg::FxP1() & 4) != 0) != bTeamTintOn)) { ApplyTeamLook(); }", "Pawn")
    ph = os.path.join(X, "XGearCCPawn.h")
    crlf_h, h = load(ph)
    h = rep(h, "\tbool bTeamRimOn = false;\n", "\tbool bTeamRimOn = false;\n\tbool bTeamTintOn = false;   // p219: 色の膜（xgear.CCFxP1 のビット 4）を当てたか\n", "Pawn.h")

    for p, crlf, body in ((pc, crlf_c, c), (ph, crlf_h, h)):
        if crlf:
            body = body.replace("\n", "\r\n")
        open(p, "wb").write(body.encode("utf-8"))
        print("ok", os.path.basename(p))
    io.open(P24, "w", encoding="utf-8", newline="\n").write(t)
    print("ok 24 → v2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
