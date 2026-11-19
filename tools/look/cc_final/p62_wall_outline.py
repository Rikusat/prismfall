# -*- coding: utf-8 -*-
"""段 4 波 2: 結晶の壁の見え。半透明の白い面だけでは、白い場面（コアの内部）で溶けて読めなかった（枚 s4_script6c・9.5 秒）。
   直し: 節の縁（下の枠・上の枠・4 本の柱）を、置いた側のチームの色の線で描く（見えの器 = 区画の輪と同じ語彙）。面は薄く残す。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("	if (bWallPreview) { bSkillGeom = true; }\n",
     "	if (bWallPreview) { bSkillGeom = true; }\n"
     "	TArray<const AXGearCCWall*> WallsV;\n"
     "	for (TActorIterator<AXGearCCWall> Wt(W); Wt; ++Wt) { WallsV.Add(*Wt); }\n"
     "	if (WallsV.Num() > 0) { bSkillGeom = true; }\n"),
    ("	if (bWallPreview)\n	{\n",
     "	// 🔴 段 4 波 2: 結晶の壁の縁（置いた側の色の線）。前触れの間 = 床の枠だけ・生える 0.6 秒 = 下から伸びる\n"
     "	if (WallsV.Num() > 0)\n"
     "	{\n"
     "		const AXGearCCGameState* GSw = AXGearCCGameState::Get(W);\n"
     "		const float NowW = GSw ? GSw->Now() : W->GetTimeSeconds();\n"
     "		auto Line = [&](const FVector& La, const FVector& Lb, const FLinearColor& Lc)\n"
     "		{\n"
     "			const FVector Sd = FVector::CrossProduct((Lb - La).GetSafeNormal(), (CamP - Lb).GetSafeNormal()).GetSafeNormal() * 5.f;\n"
     "			Quad(La, Lb, Sd, Lc, Lc);\n"
     "		};\n"
     "		for (const AXGearCCWall* Wl : WallsV)\n"
     "		{\n"
     "			const float Gk = FMath::Clamp((NowW - (Wl->SolidTime - Skill::WallGrowSec)) / FMath::Max(Skill::WallGrowSec, 0.01f), 0.f, 1.f);\n"
     "			const FLinearColor Tw = XGearCCCfg::TeamColor(Wl->Team, LocalTeam);\n"
     "			const FLinearColor Cw2 = FLinearColor(Tw.R * 0.7f + 0.3f, Tw.G * 0.7f + 0.3f, Tw.B * 0.7f + 0.3f, 1.f) * 7.f;\n"
     "			const float Yr2 = FMath::DegreesToRadians(float(Wl->GetActorRotation().Yaw));\n"
     "			const FVector Rt2(-FMath::Sin(Yr2), FMath::Cos(Yr2), 0.f), Fw2(FMath::Cos(Yr2), FMath::Sin(Yr2), 0.f);\n"
     "			const FVector Hw2 = Rt2 * (Skill::WallNodeWM * 50.f), Ht2 = Fw2 * (Skill::WallThickM * 50.f), Up2(0.f, 0.f, FMath::Max(4.f, Skill::WallHeightM * 100.f * Gk));\n"
     "			for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)\n"
     "			{\n"
     "				if ((Wl->Mask & (1 << i)) == 0) { continue; }\n"
     "				const FVector Cn2 = Wl->GetActorLocation() + AXGearCCWall::NodeOffsetCm(i, float(Wl->GetActorRotation().Yaw)) + FVector(0.f, 0.f, 4.f);\n"
     "				const FVector P00 = Cn2 - Hw2 - Ht2, P01 = Cn2 + Hw2 - Ht2, P11 = Cn2 + Hw2 + Ht2, P10 = Cn2 - Hw2 + Ht2;\n"
     "				Line(P00, P01, Cw2); Line(P01, P11, Cw2); Line(P11, P10, Cw2); Line(P10, P00, Cw2);\n"
     "				if (Gk > 0.f)\n"
     "				{\n"
     "					Line(P00 + Up2, P01 + Up2, Cw2); Line(P01 + Up2, P11 + Up2, Cw2); Line(P11 + Up2, P10 + Up2, Cw2); Line(P10 + Up2, P00 + Up2, Cw2);\n"
     "					Line(P00, P00 + Up2, Cw2); Line(P01, P01 + Up2, Cw2); Line(P11, P11 + Up2, Cw2); Line(P10, P10 + Up2, Cw2);\n"
     "				}\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "	if (bWallPreview)\n	{\n"),
])
fix(os.path.join(X, "XGearCCWall.cpp"), [
    ("					M->SetScalarParameterValue(TEXT(\"EmissiveMul\"), 1.8f);\n					M->SetScalarParameterValue(TEXT(\"OpacityMul\"), 0.55f);\n",
     "					M->SetScalarParameterValue(TEXT(\"EmissiveMul\"), 2.4f);\n					M->SetScalarParameterValue(TEXT(\"OpacityMul\"), 0.32f);   // 面は薄く（縁の線 = 見えの器が描く）\n"),
])
print("ok p62")
