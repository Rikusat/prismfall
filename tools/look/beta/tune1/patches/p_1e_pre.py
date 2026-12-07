# -*- coding: utf-8 -*-
# 網の道具の指摘（N-1 n1_server_only_writes）: 台本 30 が区画の連れの並び（FieldOwners・FieldHP）を XGearCCRules.cpp で直に書いていた
#   → パネルを足す口を XGearCCSkills.cpp に 1 つ（AddPanel）= 規則の置き方と台本が同じ口を通る
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.h")
s = ins_after(s, "void TickPanels();", ["void AddPanel(int32 Team, const FVector& Pos, float YawDeg, float LifeSec, AXGearCCPawn* Owner);   // 区画の種類 7 を 1 枚足す（区画の連れの並びも一緒に = 書くのは XGearCCSkills.cpp だけ）"])
save("XGearCCRules.h", s)

s = load("XGearCCSkills.cpp")
OLD = '''	FXGearCCField Fd;
	Fd.Pos = L;
	Fd.Yaw = float(P->GetActorRotation().Yaw);
	Fd.Len = Tune::PanelLenM;
	Fd.R = Tune::PanelHalfWM;
	Fd.StartTime = Now();
	Fd.EndTime = Now() + Tune::PanelLifeSec;
	Fd.Kind = 7;
	Fd.Team = int8(P->Team);
	Fd.AllyPct = uint8(FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT("PanelK"), Tune::PanelK) * 100.f), 1, 250));
	Fd.FoePct = 100;
	GS->Fields.Add(Fd);
	GS->ForceNetUpdate();
	FieldOwners.Add(P);
	FieldHP.Add(0.f);
	K.PanelReadyAt'''
NEW = '''	AddPanel(P->Team, L, float(P->GetActorRotation().Yaw), Tune::PanelLifeSec, P);
	K.PanelReadyAt'''
s = rep(s, OLD, NEW)
s = rep(s, "Mp.X, Mp.Y, Fd.Yaw, Fd.Len, Fd.R * 2.f, FMath::Min(N + 1, Tune::PanelMax));", "Mp.X, Mp.Y, float(P->GetActorRotation().Yaw), Tune::PanelLenM, Tune::PanelHalfWM * 2.f, FMath::Min(N + 1, Tune::PanelMax));")
FN = '''// 🔴 docs/78 §5z-15: 加速パネル（区画の種類 7）を 1 枚足す。区画の連れの並び（FieldOwners・FieldHP）も一緒に足す = 書く所はこのファイルだけ（網の線 N-1）
void UXGearCCRules::AddPanel(int32 Team, const FVector& Pos, float YawDeg, float LifeSec, AXGearCCPawn* Owner)
{
	if (!GS) { return; }
	FXGearCCField Fd;
	Fd.Pos = Pos;
	Fd.Yaw = YawDeg;
	Fd.Len = Tune::PanelLenM;
	Fd.R = Tune::PanelHalfWM;
	Fd.StartTime = Now();
	Fd.EndTime = Now() + LifeSec;
	Fd.Kind = 7;
	Fd.Team = int8(Team);
	Fd.AllyPct = uint8(FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT("PanelK"), Tune::PanelK) * 100.f), 1, 250));
	Fd.FoePct = 100;
	GS->Fields.Add(Fd);
	GS->ForceNetUpdate();
	FieldOwners.Add(Owner);
	FieldHP.Add(0.f);
}

'''
s = rep(s, "// 🔴 docs/78 §5z-15・§5z-16: サポートの Q = 加速パネル。使った時に自分も加速", FN + "// 🔴 docs/78 §5z-15・§5z-16: サポートの Q = 加速パネル。使った時に自分も加速")
save("XGearCCSkills.cpp", s)

s = load("XGearCCRules.cpp")
OLD2 = '''				FXGearCCField Fd; Fd.Pos = Aq->GetActorLocation(); Fd.Yaw = float(Aq->GetActorRotation().Yaw); Fd.Len = Tune::PanelLenM; Fd.R = Tune::PanelHalfWM; Fd.StartTime = Now(); Fd.EndTime = Now() + 60.f; Fd.Kind = 7; Fd.Team = int8(Aq->Team); Fd.AllyPct = 150; Fd.FoePct = 100;
				GS->Fields.Add(Fd); FieldOwners.Add(nullptr); FieldHP.Add(0.f);
'''
s = rep(s, OLD2, "				AddPanel(Aq->Team, Aq->GetActorLocation(), float(Aq->GetActorRotation().Yaw), 60.f, nullptr);" + NL)
save("XGearCCRules.cpp", s)
commit()
