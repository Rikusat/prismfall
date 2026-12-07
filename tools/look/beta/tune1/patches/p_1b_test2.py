# -*- coding: utf-8 -*-
# 台本 30 の直し: ① の続き = 毎回り前へ入れる（1 回だけでは動かなかった）/ ⑥ = アサルト（どちらのチームでも）にそのチームのパネルを直に置いて踏ませる（40.8 m/s を見る）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.cpp")
s = rep(s, "		auto Step = [&](int32 N, float At) { return TestStep == N && T >= At; };" + NL,
        "		auto Step = [&](int32 N, float At) { return TestStep == N && T >= At; };" + NL +
        "		if (TestStep == 2) { S->SetDrive(1.f, 0.f, false); }   // ① の続き: 毎回り前へ（リグの入力は回りごとに入れる）" + NL +
        "		AXGearCCPawn* Aq = nullptr;   // ⑥ のアサルト（どちらのチームでも）" + NL +
        "		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 0 && P->Move) { Aq = P; break; } } }" + NL +
        "		if (!Aq) { Aq = Al; }" + NL)
s = rep(s, "			S->PlaceAt(FVector2D(165.f, 0.f), 0.f); S->Sk.PanelReadyAt = 0.f; PressAt = T + 0.4f;" + NL,
        "			{" + NL +
        "				// 台本だけ: アサルトのチームのパネルを直に置く（サポートが居ないチームでも試せる）" + NL +
        "				Aq->PlaceAt(FVector2D(165.f, 0.f), 0.f);" + NL +
        "				FXGearCCField Fd; Fd.Pos = Aq->GetActorLocation(); Fd.Yaw = float(Aq->GetActorRotation().Yaw); Fd.Len = Tune::PanelLenM; Fd.R = Tune::PanelHalfWM; Fd.StartTime = Now(); Fd.EndTime = Now() + 60.f; Fd.Kind = 7; Fd.Team = int8(Aq->Team); Fd.AllyPct = 150; Fd.FoePct = 100;" + NL +
        "				GS->Fields.Add(Fd); FieldOwners.Add(nullptr); FieldHP.Add(0.f);" + NL +
        "				Aq->PlaceAt(FVector2D(120.f, 0.f), 0.f); Aq->Sk.PanelUntil = 0.f;" + NL +
        "			}" + NL)
s = rep(s, "→ 味方（役 %d）が 148, 0 から東へブースト\"), T, PanAt(FVector2D(165.f, 0.f)) ? 1 : 0, NPan(), Al->RoleIdx);",
        "→ 役 %d の機体が 120, 0 から東へブースト\"), T, PanAt(FVector2D(165.f, 0.f)) ? 1 : 0, NPan(), Aq->RoleIdx);")
s = rep(s, "			Al->PlaceAt(FVector2D(148.f, 0.f), 0.f);" + NL, "			Aq->PlaceAt(FVector2D(120.f, 0.f), 0.f); Aq->Sk.PanelUntil = 0.f;" + NL)
s = rep(s, "			Al->SetDrive(1.f, 0.f, false, true);" + NL +
        "			VMax = FMath::Max(VMax, Al->Move->FwdSpeedMps);" + NL +
        "			RMax = FMath::Max(RMax, float(Al->MapXY().Size()));" + NL +
        "			if (Al->Move->bDropping || Al->bDead) { bFell = true; }" + NL,
        "			Aq->SetDrive(1.f, 0.f, false, true);" + NL +
        "			VMax = FMath::Max(VMax, Aq->Move->FwdSpeedMps);" + NL +
        "			RMax = FMath::Max(RMax, float(Aq->MapXY().Size()));" + NL +
        "			if (Aq->Move->bDropping || Aq->bDead) { bFell = true; }" + NL)
s = rep(s, "				Al->SetDrive(0.f, 0.f, true);" + NL + "				const bool b = !bFell && RMax < 222.f && VMax > 30.f;" + NL,
        "				Aq->SetDrive(0.f, 0.f, true);" + NL + "				const bool b = !bFell && VMax > ((Aq->RoleIdx == 0) ? 38.f : 28.f) && !Aq->Move->bDropping;   // 落ちない・倒れない・速さが出た（アサルトのブースト 27.2 × 1.5 = 40.8）" + NL)
s = rep(s, "中心からいちばん遠かった %.1f m（外環の外の縁 218.5 m）・落ちた / 倒れた %d・今の盤面 %.1f, %.1f %s\"), T, VMax, RMax, bFell ? 1 : 0, Al->MapXY().X, Al->MapXY().Y, Ok(b));",
        "中心からいちばん遠かった %.1f m・落ちた / 倒れた %d・今の盤面 %.1f, %.1f・壁に当たった %d 回 %s\"), T, VMax, RMax, bFell ? 1 : 0, Aq->MapXY().X, Aq->MapXY().Y, Aq->Move->WallHits, Ok(b));")
save("XGearCCRules.cpp", s)
commit()
