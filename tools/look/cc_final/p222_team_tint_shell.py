# -*- coding: utf-8 -*-
"""p222 — 機体の色の膜（xgear.CCFxP1 のビット 4）を、重ね描き（Overlay Material）でなく「同じメッシュの殻の部品」で描く。
   🔴 測った事（C:/xgear_tools/vfx/chk/t3_check.jpg = 近い距離・同じランで 切 / 入 / 強さ 2.5 / 色の膜）: 4 つの見えが同じ = 重ね描きは 1 画素も描かれていない。
      = 段 7 の「チームの縁の光」（M_CC_TeamRim）は、ログの「付けた」でしか確かめておらず、枚の上では一度も見えていなかった（docs/56 類型 B = 在る ≠ 見える）。
      機体のメッシュは Nanite（tools/ue/02_import_ai_assets.py）= 重ね描きが効かない。半透明の材を付けた別の部品は描かれる（倒れた姿の写し・当たりの写しが実例）。
   直す事: 色の膜のときは、体と同じメッシュの部品（TeamShell・当たり無し・影無し・体に付く）に材を付ける。材は法線の向きへ 0.8 cm 押し出す（体の面と重ならない）。
           前の縁の光（ビット 4 なし）の道は触らない（= 既定の見えは変えない）。
   py -3 -X utf8 tools/look/cc_final/p222_team_tint_shell.py"""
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
    t = rep(t, 'VER = "v3"', 'VER = "v4"', "24")
    t = rep(t, '    if not mel.connect_material_property(ce, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR) or not mel.connect_material_property(co, "", unreal.MaterialProperty.MP_OPACITY):\n',
            '    # p222: 殻の部品で描く = 法線の向きへ少し押し出す（体の面と重ならない）\n'
            '    push = ex(m, unreal.MaterialExpressionConstant, -700, 760)\n'
            '    push.set_editor_property("r", 0.8)\n'
            '    wpo = ex(m, unreal.MaterialExpressionMultiply, -500, 700)\n'
            '    if not mel.connect_material_expressions(src["N"], "", wpo, "A") or not mel.connect_material_expressions(push, "", wpo, "B"):\n'
            '        raise RuntimeError(f"🔴 {TINT_NAME}: 押し出しの式がつながらない")\n'
            '    if not mel.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):\n'
            '        raise RuntimeError(f"🔴 {TINT_NAME}: 押し出しの出力がつながらない")\n'
            '    if not mel.connect_material_property(ce, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR) or not mel.connect_material_property(co, "", unreal.MaterialProperty.MP_OPACITY):\n', "24")

    pc = os.path.join(X, "XGearCCPawn.cpp")
    crlf_c, c = load(pc)
    c = rep(c, "\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Intensity\"), FMath::Clamp(GXGearCCTeamRimK, 0.f, 2.5f) / (Tint ? 1.2f : 1.f));",
            "\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Intensity\"), FMath::Clamp(GXGearCCTeamRimK, 0.f, 2.5f) / (Tint ? 1.2f : 1.f));", "Pawn")
    a = "\t\t\tBody->SetOverlayMaterial(TeamRimMID);\n\t\t}\n\t\telse\n\t\t{\n\t\t\tBody->SetOverlayMaterial(nullptr);\n\t\t}\n"
    b = ("\t\t\tif (Tint)\n\t\t\t{\n"
         "\t\t\t\t// p222: 色の膜 = 体と同じメッシュの殻の部品に付ける（機体は Nanite = 重ね描きは描かれない。測った = t3_check.jpg）\n"
         "\t\t\t\tif (!TeamShell)\n\t\t\t\t{\n"
         "\t\t\t\t\tTeamShell = NewObject<UStaticMeshComponent>(this);\n"
         "\t\t\t\t\tTeamShell->SetupAttachment(Body);\n"
         "\t\t\t\t\tTeamShell->SetCollisionEnabled(ECollisionEnabled::NoCollision);\n"
         "\t\t\t\t\tTeamShell->SetGenerateOverlapEvents(false);\n"
         "\t\t\t\t\tTeamShell->SetCastShadow(false);\n"
         "\t\t\t\t\tTeamShell->SetCanEverAffectNavigation(false);\n"
         "\t\t\t\t\tTeamShell->RegisterComponent();\n"
         "\t\t\t\t}\n"
         "\t\t\t\tif (TeamShell->GetStaticMesh() != Body->GetStaticMesh()) { TeamShell->SetStaticMesh(Body->GetStaticMesh()); }\n"
         "\t\t\t\tfor (int32 mi = 0; mi < TeamShell->GetNumMaterials(); ++mi) { TeamShell->SetMaterial(mi, TeamRimMID); }\n"
         "\t\t\t\tTeamShell->SetVisibility(Body->IsVisible());\n"
         "\t\t\t\tBody->SetOverlayMaterial(nullptr);\n"
         "\t\t\t}\n\t\t\telse\n\t\t\t{\n"
         "\t\t\t\tif (TeamShell) { TeamShell->SetVisibility(false); }\n"
         "\t\t\t\tBody->SetOverlayMaterial(TeamRimMID);\n"
         "\t\t\t}\n\t\t}\n\t\telse\n\t\t{\n"
         "\t\t\tif (TeamShell) { TeamShell->SetVisibility(false); }\n"
         "\t\t\tBody->SetOverlayMaterial(nullptr);\n\t\t}\n")
    c = rep(c, a, b, "Pawn")
    c = rep(c, "\tif (bLookApplied && (WantTeamRim() != bTeamRimOn || ((XGearCCCfg::FxP1() & 4) != 0) != bTeamTintOn)) { ApplyTeamLook(); }",
            "\tif (bLookApplied && (WantTeamRim() != bTeamRimOn || ((XGearCCCfg::FxP1() & 4) != 0) != bTeamTintOn\n"
            "\t                     || (TeamShell && bTeamTintOn && Body && TeamShell->GetStaticMesh() != Body->GetStaticMesh()))) { ApplyTeamLook(); }   // p222: 体のメッシュが替わったら殻も替える", "Pawn")
    ph = os.path.join(X, "XGearCCPawn.h")
    crlf_h, h = load(ph)
    h = rep(h, "\tbool bTeamTintOn = false;", "\tUPROPERTY() TObjectPtr<class UStaticMeshComponent> TeamShell;   // p222: 色の膜を描く殻（体と同じメッシュ・当たり無し）\n\tbool bTeamTintOn = false;", "Pawn.h")

    for p, crlf, body in ((pc, crlf_c, c), (ph, crlf_h, h)):
        if crlf:
            body = body.replace("\n", "\r\n")
        open(p, "wb").write(body.encode("utf-8"))
        print("ok", os.path.basename(p))
    io.open(P24, "w", encoding="utf-8", newline="\n").write(t)
    print("ok 24 → v4")
    return 0


if __name__ == "__main__":
    sys.exit(main())
