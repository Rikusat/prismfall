# -*- coding: utf-8 -*-
"""p153 — 段 6 c: Niagara の試し（段 a）= モジュールを足して、効果の層 XGearCCVfx を「撃った所・止まった所」へ繋ぐ（xgear.CCFxLook 2 のときだけ）。
   py -3 -X utf8 tools/look/cc_final/p153_vfx_spike.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
SRC = os.path.join(REPO, "tools", "ue", "cpp_src")
X = os.path.join(SRC, "XGear")


def patch(path, reps):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in reps:
        if s.count(a) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (os.path.basename(path), s.count(a), a[:90]))
    for a, b in reps:
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(path, "wb").write(s.encode("utf-8"))
    print("ok", os.path.basename(path))


def main():
    cv = os.path.join(X, "XGearCCCombatView.cpp")
    if "XGearCCVfx.h" in open(cv, encoding="utf-8").read():
        print("もう当たっている")
        return 0
    patch(os.path.join(SRC, "XGear5.Build.cs"), [
        ("\t\t\t\"ProceduralMeshComponent\"\n\t\t});\n",
         "\t\t\t\"ProceduralMeshComponent\",\n"
         "\t\t\t// 🔴 完成フェーズ 段 6 c（docs/92 §6・Ric 2026-11-21）: CORE CONQUEST の効果（撃つ・当たる・倒す・スキル）= Niagara\n"
         "\t\t\t\"Niagara\"\n\t\t});\n"),
    ])
    patch(cv, [
        ("#include \"XGearCCCombatView.h\"\n", "#include \"XGearCCCombatView.h\"\n#include \"XGearCCVfx.h\"   // 🔴 段 6 c: Niagara の効果の層\n"),
        ("\tconst FRotator Base = BaseDir.Rotation();\n\tconst bool bLocal = Shooter && Shooter->IsLocallyControlled();\n",
         "\tconst FRotator Base = BaseDir.Rotation();\n\tconst bool bLocal = Shooter && Shooter->IsLocallyControlled();\n"
         "\tif (Shooter && XGearCCVfx::On(GetWorld())) { XGearCCVfx::Muzzle(GetWorld(), Origin, BaseDir, Shooter->Team, XGearCCCfg::LocalTeam(GetWorld()), WI, 0.f); }   // 🔴 段 6 c: 砲口の光\n"),
        ("\t\t\tFc.Pos = B2; Fc.Team = T.Team; Fc.R = 60.f;\n\t\t\tFlashes.Add(Fc);\n",
         "\t\t\tFc.Pos = B2; Fc.Team = T.Team; Fc.R = 60.f;\n"
         "\t\t\tif (XGearCCVfx::On(W)) { XGearCCVfx::Hit(W, B2, -T.Dir, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, false, 0.f); } else\n"
         "\t\t\tFlashes.Add(Fc);\n"),
        ("\t\t\tF.R = (Wp.SplashRM > 0.f) ? Wp.SplashRM * 100.f : (P ? 70.f : 40.f);\n\t\t\tFlashes.Add(F);\n",
         "\t\t\tF.R = (Wp.SplashRM > 0.f) ? Wp.SplashRM * 100.f : (P ? 70.f : 40.f);\n"
         "\t\t\tif (XGearCCVfx::On(W)) { XGearCCVfx::Hit(W, Hit.ImpactPoint, Hit.ImpactNormal, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, P != nullptr, Wp.SplashRM); } else\n"
         "\t\t\tFlashes.Add(F);\n"),
        ("void AXGearCCCombatView::Tick(float DeltaSeconds)\n{\n",
         "void AXGearCCCombatView::Tick(float DeltaSeconds)\n{\n\tXGearCCVfx::LogStat(GetWorld(), 10.f);   // 🔴 段 6 c: [CC-VFX]\n"),
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
