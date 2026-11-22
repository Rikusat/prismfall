# -*- coding: utf-8 -*-
"""p223 — 機体の色の膜（ビット 4）: p222 の枚（C:/xgear_tools/vfx/chk/t5_check.jpg）= 膜が濃すぎて機体が単色の玩具に見えた（Ric の機体の見えを潰す）。
   体の見えを残し、輪郭を主に色づける。候補を同じランで並べられるように、強さを口にする（どれも ECVF_Cheat・既定 = 選んだ値）:
     xgear.CCTeamTintWash（他機の膜の濃さ）・CCTeamTintWashMine（自機）・CCTeamTintGlow（色の明るさ）・CCTeamTintRimPow（縁の細さ）・CCTeamTintRimOp（縁の濃さ）
   py -3 -X utf8 tools/look/cc_final/p223_team_tint_tune.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:90]))
    return s.replace(a, b)


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def main():
    pc = os.path.join(X, "XGearCCPawn.cpp")
    crlf_c, c = load(pc)
    c = rep(c, "// docs/93 P1 3 つ目（p219）: 半透明の色の膜 + 濃い縁（xgear.CCFxP1 のビット 4）。無ければ前の縁の光へ落ちる\n",
            "// docs/93 P1 3 つ目（p223）: 色の膜の強さ（候補を同じランで並べる口・既定 = 選んだ値）\n"
            "static float GXGearCCTintWash = 0.10f, GXGearCCTintWashMine = 0.04f, GXGearCCTintGlow = 5.0f, GXGearCCTintRimPow = 2.6f, GXGearCCTintRimOp = 1.0f;\n"
            "static FAutoConsoleVariableRef CVarXGearCCTintWash(TEXT(\"xgear.CCTeamTintWash\"), GXGearCCTintWash, TEXT(\"CC docs/93 P1: 機体の色の膜の濃さ（他機・0〜1）\"), ECVF_Cheat);\n"
            "static FAutoConsoleVariableRef CVarXGearCCTintWashMine(TEXT(\"xgear.CCTeamTintWashMine\"), GXGearCCTintWashMine, TEXT(\"CC docs/93 P1: 機体の色の膜の濃さ（自機・0〜1）\"), ECVF_Cheat);\n"
            "static FAutoConsoleVariableRef CVarXGearCCTintGlow(TEXT(\"xgear.CCTeamTintGlow\"), GXGearCCTintGlow, TEXT(\"CC docs/93 P1: 機体の色の膜の色の明るさ\"), ECVF_Cheat);\n"
            "static FAutoConsoleVariableRef CVarXGearCCTintRimPow(TEXT(\"xgear.CCTeamTintRimPow\"), GXGearCCTintRimPow, TEXT(\"CC docs/93 P1: 機体の色の縁の細さ（大きいほど細い）\"), ECVF_Cheat);\n"
            "static FAutoConsoleVariableRef CVarXGearCCTintRimOp(TEXT(\"xgear.CCTeamTintRimOp\"), GXGearCCTintRimOp, TEXT(\"CC docs/93 P1: 機体の色の縁の濃さ（0〜1）\"), ECVF_Cheat);\n"
            "static float XGearCCTintKey() { return GXGearCCTintWash + GXGearCCTintWashMine * 7.f + GXGearCCTintGlow * 31.f + GXGearCCTintRimPow * 113.f + GXGearCCTintRimOp * 517.f; }\n"
            "// docs/93 P1 3 つ目（p219）: 半透明の色の膜 + 濃い縁（xgear.CCFxP1 のビット 4）。無ければ前の縁の光へ落ちる\n", "Pawn")
    c = rep(c, "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Wash\"), bMine ? 0.22f : 0.34f);          // 自機 = 膜は薄く（Ric の資産の色を残す）\n"
               "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"NearFadeM\"), bMine ? 0.f : 1.5f);      // 自機 = 近くで薄れない\n"
               "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"RimOp\"), bMine ? 0.90f : 1.00f);\n",
            "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Wash\"), FMath::Clamp(bMine ? GXGearCCTintWashMine : GXGearCCTintWash, 0.f, 1.f));   // 自機 = 膜は薄く（Ric の資産の色を残す）\n"
            "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"NearFadeM\"), bMine ? 0.f : 1.5f);      // 自機 = 近くで薄れない\n"
            "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"RimOp\"), FMath::Clamp(GXGearCCTintRimOp, 0.f, 1.f) * (bMine ? 0.9f : 1.f));\n"
            "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Glow\"), FMath::Clamp(GXGearCCTintGlow, 0.f, 12.f));\n"
            "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"RimPow\"), FMath::Clamp(GXGearCCTintRimPow, 0.5f, 8.f));\n"
            "\t\t\t\tTintKeySeen = XGearCCTintKey();\n", "Pawn")
    c = rep(c, "\t                     || (TeamShell && bTeamTintOn && Body && TeamShell->GetStaticMesh() != Body->GetStaticMesh()))) { ApplyTeamLook(); }",
            "\t                     || (TeamShell && bTeamTintOn && Body && TeamShell->GetStaticMesh() != Body->GetStaticMesh())\n"
            "\t                     || (bTeamTintOn && bTeamRimOn && TintKeySeen != XGearCCTintKey()))) { ApplyTeamLook(); }", "Pawn")
    ph = os.path.join(X, "XGearCCPawn.h")
    crlf_h, h = load(ph)
    h = rep(h, "\tbool bTeamTintOn = false;", "\tfloat TintKeySeen = -1.f;   // p223: 色の膜の強さの口が変わったら塗り直す\n\tbool bTeamTintOn = false;", "Pawn.h")
    for p, crlf, body in ((pc, crlf_c, c), (ph, crlf_h, h)):
        if crlf:
            body = body.replace("\n", "\r\n")
        open(p, "wb").write(body.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
