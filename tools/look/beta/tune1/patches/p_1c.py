# -*- coding: utf-8 -*-
# 段 1c（xgear.CCTune のビット 8）: オペレーターの奥の手 = 衛星攻撃（印の付いた敵とドローンが追う敵へ 9 発・対象 0 なら使えない・たまりは残る）
#   予告 = 今ある区画の種類 4（StartTime > 0 = 新しい形）。見えは仮（自分に効く物は赤・味方の物は自チームの色で薄く・内へ締まる輪）。台本 31。既定の xgear.CCTune = 43
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

# ---- Tuning.h ----
s = load("XGearCCTuning.h")
s = ins_after(s, "constexpr float PanelLifeSec = 36000.f;", [
    "// オペレーターの奥の手 = 衛星攻撃（ビット 8）。上書き: BarrageN・BarrageEndN・BarrageDamage・BarrageRM・BarrageWindupSec・BarrageGapSec・BarrageHitGapSec・BarrageLeadSec",
    "constexpr int32 BarrageN = 9, BarrageEndN = 12;                // 着弾の数（終盤 = 12）",
    "constexpr float BarrageGapSec = 0.3f, BarrageWindupSec = 1.3f; // 予告を 0.3 秒おきに 1 つ → 各 1.3 秒後に着弾",
    "constexpr float BarrageRM = 5.f, BarrageDamage = 280.f, BarrageEdgeK = 0.5f;   // 1 発: 半径・中心のダメージ・縁の倍率",
    "constexpr float BarrageHitGapSec = 0.6f;                       // 同じ相手には この秒に 1 回まで",
    "constexpr float BarrageLeadSec = 0.9f;                         // 同じ対象への 2・4・… 発目 = 進む向きへ先回り（速度 × この秒）",
    "constexpr float BarrageTopM = 15.f;                            // 予告の床から上この高さまでの機体に当たる（飛んでいる機体も）",
])
save("XGearCCTuning.h", s)

# ---- Pawn.h ----
s = load("XGearCCPawn.h")
s = ins_after(s, "float PanelUntil = 0.f;", ["float BarrageHitAt = -100.f;             // 🔴 docs/78 §5z-15: 衛星攻撃が最後に当たった時刻（同じ相手へ 0.6 秒に 1 回まで）"])
save("XGearCCPawn.h", s)

# ---- Cfg ----
s = load("XGearCCCfg.cpp")
s = sub_line(s, "static int32 GXGearCCTune = 35;", "static int32 GXGearCCTune = 35;", "static int32 GXGearCCTune = 43;")
s = sub_line(s, "static int32 GXGearCCTune = 43;", "段 1b: 32 サポートの付け替えと加速パネル", "段 1b: 32 サポートの付け替えと加速パネル / 段 1c: 8 衛星攻撃")
save("XGearCCCfg.cpp", s)

# ---- Rules.h ----
s = load("XGearCCRules.h")
s = ins_after(s, "int32 TunePanelsMade = 0, TunePanelRejects = 0, TunePanelSteps = 0, TunePanelDrops = 0;", [
    "// 🔴 docs/78 §5z-15: 衛星攻撃（オペレーターの奥の手・ビット 8）= 撃っている最中の束（サーバーだけ = 対象の一覧は配らない）",
    "struct FBarrage",
    "{",
    TAB + "TWeakObjectPtr<AXGearCCPawn> Owner;",
    TAB + "int32 Team = 0, Left = 0, Fired = 0;",
    TAB + "float NextT = 0.f;",
    TAB + "TArray<FVector> LastPos;          // 最後に分かっていた対象の位置（対象が居なくなったらここへ落とす）",
    TAB + "TMap<uint32, int32> PerTarget;    // 対象ごとの発数（偶数番 = 今の位置・奇数番 = 先回り）",
    "};",
    "TArray<FBarrage> Barrages;",
    "void BarrageTargets(const AXGearCCPawn* P, TArray<AXGearCCPawn*>& Out) const;",
    "void StartBarrage(AXGearCCPawn* P);",
    "void TickBarrages();",
    "int32 TuneBarrageCasts = 0, TuneBarrageNoTarget = 0, TuneBarrageStrikes = 0, TuneBarrageHits = 0, TuneBarrageGapSkips = 0, TuneBarrageLastPos = 0;   // 計器",
])
save("XGearCCRules.h", s)

# ---- Skills.cpp ----
s = load("XGearCCSkills.cpp")
s = sub_line(s, "if (bCan && (Edge & 4) != 0 && (K.Ult >= 100.f || bFree))", "if (bCan && (Edge & 4) != 0 && (K.Ult >= 100.f || bFree))", "if ((RTune & 8) == 0 && bCan && (Edge & 4) != 0 && (K.Ult >= 100.f || bFree))")
s = ins_before(s, "if ((RTune & 8) == 0 && bCan && (Edge & 4) != 0 && (K.Ult >= 100.f || bFree))", [
    "if ((RTune & 8) != 0 && bCan && (Edge & 4) != 0 && K.Ult >= 100.f) { StartBarrage(P); }   // 🔴 docs/78 §5z-15: 衛星攻撃（対象が 0 なら使えない・たまりは残る）",
])
s = ins_before(s, "FieldOwners.Reset();", ["Barrages.Reset();"])
s = ins_before(s, "TickPanels();   // 🔴 docs/78 §5z-15: 加速パネルを踏んだ味方", ["TickBarrages();   // 🔴 docs/78 §5z-15: 衛星攻撃の予告を順に出す"])
# 着弾（区画 4 の終わり）: 新しい形 = StartTime > 0
s = ins_before(s, "AXGearCCPawn* Ow = FieldOwners.IsValidIndex(i) ? FieldOwners[i].Get() : nullptr;", [
    "const bool bBar = Fd.StartTime > 0.f;   // 🔴 docs/78 §5z-15: 衛星攻撃の 1 発（予告の始まりの時刻つき）",
    "const float BarDmg = XGearCCCfg::AltP(TEXT(\"BarrageDamage\"), Tune::BarrageDamage), BarGap = XGearCCCfg::AltP(TEXT(\"BarrageHitGapSec\"), Tune::BarrageHitGapSec);",
])
s = sub_line(s, "if (D2 > Fd.R || FMath::Abs(Dd.Z) > 600.f) { continue; }", "FMath::Abs(Dd.Z) > 600.f", "FMath::Abs(Dd.Z) > (bBar ? Tune::BarrageTopM * 100.f : 600.f)")
s = ins_after(s, "if (D2 > Fd.R || FMath::Abs(Dd.Z) > (bBar ? Tune::BarrageTopM * 100.f : 600.f)) { continue; }", [
    "if (bBar && Now() - T2->Sk.BarrageHitAt < BarGap - 0.05f) { ++TuneBarrageGapSkips; continue; }   // 同じ相手へ続けざまに入れない",
])
s = sub_line(s, "const float Dm = ApplyDamage(T2, Skill::RayDamage * FMath::Lerp(1.f, Skill::RayEdgeK, D2 / FMath::Max(Fd.R, 0.1f)), Ow, TEXT(\"サテライトレイ\"));",
             "const float Dm = ApplyDamage(", "const float Dm = bBar ? ApplyDamage(T2, BarDmg * FMath::Lerp(1.f, Tune::BarrageEdgeK, D2 / FMath::Max(Fd.R, 0.1f)), Ow, TEXT(\"衛星攻撃\")) : ApplyDamage(")
s = ins_after(s, "if (Ow && XGearCCSkillHitMsg()) { Ow->ClientHit(T2, Dm, T2->bDead); }   // P1 VFX 第 2 段", [
    "if (bBar) { T2->Sk.BarrageHitAt = Now(); ++TuneBarrageHits; }",
])
FN = '''// 🔴 docs/78 §5z-15・§5z-16: 衛星攻撃の対象 = 自チームの印が付いている敵（スキャン・ドローンの張り付き・分身を撃った印）+ 自チームのドローンが追っている敵。
//    敵対の効果の口（CanHarm）を通る = 拠点の安全地帯の中の敵は対象にならない。並びは機体の番号の順（毎回同じ）
void UXGearCCRules::BarrageTargets(const AXGearCCPawn* P, TArray<AXGearCCPawn*>& Out) const
{
	Out.Reset();
	if (!P) { return; }
	if (const AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(P->Team, 0, 1)].Get())
	{
		for (const FXGearCCMark& M : Ts->Marks)
		{
			AXGearCCPawn* C = M.Target;
			if (C && !C->bDead && Now() < M.EndTime && CanHarm(P, C)) { Out.AddUnique(C); }
		}
	}
	for (const TWeakObjectPtr<AXGearCCDrone>& Dw : Drones)
	{
		const AXGearCCDrone* D = Dw.Get();
		AXGearCCPawn* C = D ? D->Target.Get() : nullptr;
		if (D && int32(D->Team) == P->Team && C && !C->bDead && CanHarm(P, C)) { Out.AddUnique(C); }
	}
	Out.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.GetUniqueID() < B.GetUniqueID(); });
}

void UXGearCCRules::StartBarrage(AXGearCCPawn* P)
{
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	if (P->InOwnBaseZone()) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 衛星攻撃 %s → 出せない（自陣の拠点の区画の中）"), T, *P->GetName()); return; }
	TArray<AXGearCCPawn*> Tg;
	BarrageTargets(P, Tg);
	if (Tg.Num() == 0)
	{
		++TuneBarrageNoTarget;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 衛星攻撃 %s → 使えない（対象が 0 = 印の付いた敵もドローンが追う敵も居ない・たまりは残る %.0f）"), T, *P->GetName(), K.Ult);
		return;
	}
	const bool bEnd = (GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime) && XGearCCCfg::OperatorEndgame() != 0;
	K.Ult = 0.f;
	FBarrage B;
	B.Owner = P;
	B.Team = P->Team;
	B.Left = FMath::Clamp(FMath::RoundToInt(bEnd ? XGearCCCfg::AltP(TEXT("BarrageEndN"), float(Tune::BarrageEndN)) : XGearCCCfg::AltP(TEXT("BarrageN"), float(Tune::BarrageN))), 1, 24);
	B.NextT = Now();
	for (AXGearCCPawn* C : Tg) { B.LastPos.Add(C->GetActorLocation()); }
	Barrages.Add(B);
	++TuneBarrageCasts;
	P->NetSkill.UseF += 1;
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 衛星攻撃 %s（対象 %d 機・%d 発・予告 %.1f 秒・間 %.1f 秒%s）"), T, *P->GetName(), Tg.Num(), B.Left,
	       XGearCCCfg::AltP(TEXT("BarrageWindupSec"), Tune::BarrageWindupSec), XGearCCCfg::AltP(TEXT("BarrageGapSec"), Tune::BarrageGapSec), bEnd ? TEXT("・終盤") : TEXT(""));
}

// 予告を 0.3 秒おきに 1 つずつ。同じ対象への偶数番（1・3・…発目）= その瞬間の位置 / 奇数番 = 進む向きへ先回り。対象が居なくなったら残りは最後に分かっていた位置へ
void UXGearCCRules::TickBarrages()
{
	if (Barrages.Num() == 0 || !GS) { return; }
	const float Gap = FMath::Max(XGearCCCfg::AltP(TEXT("BarrageGapSec"), Tune::BarrageGapSec), 0.05f), Wind = FMath::Max(XGearCCCfg::AltP(TEXT("BarrageWindupSec"), Tune::BarrageWindupSec), 0.2f);
	const float Rm = XGearCCCfg::AltP(TEXT("BarrageRM"), Tune::BarrageRM), Lead = XGearCCCfg::AltP(TEXT("BarrageLeadSec"), Tune::BarrageLeadSec);
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCBarrageFloor), false);
	for (int32 i = Barrages.Num() - 1; i >= 0; --i)
	{
		FBarrage& B = Barrages[i];
		AXGearCCPawn* Ow = B.Owner.Get();
		for (int32 Guard = 0; B.Left > 0 && Now() >= B.NextT && Guard < 4; ++Guard)
		{
			TArray<AXGearCCPawn*> Tg;
			if (Ow) { BarrageTargets(Ow, Tg); }
			FVector At = FVector::ZeroVector, Base = FVector::ZeroVector;
			const TCHAR* How = TEXT("今の位置");
			if (Tg.Num() > 0)
			{
				AXGearCCPawn* T = Tg[B.Fired % Tg.Num()];
				int32& Cn = B.PerTarget.FindOrAdd(T->GetUniqueID());
				Base = T->GetActorLocation();
				At = Base;
				if ((Cn % 2) == 1 && T->Move) { At += FVector(T->Move->Velocity.X, T->Move->Velocity.Y, 0.f) * Lead; How = TEXT("先回り"); }
				++Cn;
				B.LastPos.Reset();
				for (AXGearCCPawn* C : Tg) { B.LastPos.Add(C->GetActorLocation()); }
			}
			else if (B.LastPos.Num() > 0) { At = B.LastPos[B.Fired % B.LastPos.Num()]; Base = At; How = TEXT("最後に分かっていた位置"); ++TuneBarrageLastPos; }
			else { B.Left = 0; break; }
			// 床へ下ろす（先回りの点に床が無ければ、対象の今の位置へ）
			FHitResult H;
			float FloorZ = float(Base.Z) - 60.f;
			if (GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0.f, 0.f, 200.f), At - FVector(0.f, 0.f, 3000.f), Obj, Q) && H.ImpactNormal.Z >= 0.5f) { FloorZ = float(H.ImpactPoint.Z); }
			else
			{
				At = Base;
				if (GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0.f, 0.f, 200.f), At - FVector(0.f, 0.f, 3000.f), Obj, Q) && H.ImpactNormal.Z >= 0.5f) { FloorZ = float(H.ImpactPoint.Z); }
			}
			FXGearCCField Fd;
			Fd.Pos = FVector(At.X, At.Y, FloorZ + 80.f);
			Fd.R = Rm;
			Fd.StartTime = Now();
			Fd.EndTime = Now() + Wind;
			Fd.Kind = 4;
			Fd.Team = int8(B.Team);
			GS->Fields.Add(Fd);
			GS->ForceNetUpdate();
			FieldOwners.Add(Ow);
			FieldHP.Add(0.f);
			++B.Fired; --B.Left; B.NextT += Gap;
			++TuneBarrageStrikes;
			const FVector2D Mp = UXGearCCBoard::WorldToMap(At);
			if (TuneBarrageStrikes <= 120) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 衛星攻撃の予告 %d 発目（%s・盤面 %.1f, %.1f・対象 %d 機・着弾 t=%.2f）"), MatchT(), B.Fired, How, Mp.X, Mp.Y, Tg.Num(), MatchT() + Wind); }
		}
		if (B.Left <= 0) { Barrages.RemoveAt(i); }
	}
}

'''
s = rep(s, "// 🔴 docs/78 §5z-15・§5z-16: サポートの Q = 加速パネル。使った時に自分も加速", FN + "// 🔴 docs/78 §5z-15・§5z-16: サポートの Q = 加速パネル。使った時に自分も加速")
s = ins_after(s, "[CC-TUNE] %s: 加速パネル 置いた %d・置けなかった %d", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] %s: 衛星攻撃 使った %d・対象なしで使えなかった %d・予告 %d 発（うち最後に分かっていた位置へ %d）・当たった %d・続けざまで外した %d\"), Why, TuneBarrageCasts, TuneBarrageNoTarget, TuneBarrageStrikes, TuneBarrageLastPos, TuneBarrageHits, TuneBarrageGapSkips);",
])
if '#include "XGearCCBoard.h"' not in s:
    s = rep(s, '#include "XGearCCExt.h"' + NL, '#include "XGearCCExt.h"' + NL + '#include "XGearCCBoard.h"' + NL)
save("XGearCCSkills.cpp", s)

# ---- 見え（仮）----
s = load("XGearCCCombatView.cpp")
s = ins_after(s, "if (GSv->Now() >= Fd.EndTime) { continue; }   // 終わった区画は描かない（配り直しが届く前でも）", [
    "const float Dur4 = (Fd.StartTime > 0.f) ? FMath::Max(Fd.EndTime - Fd.StartTime, 0.1f) : Skill::RayWindupSec;   // 🔴 docs/78 §5z-15: 衛星攻撃の予告は自分の長さを持つ（StartTime > 0）",
])
s = sub_line(s, "const float Kt = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Skill::RayWindupSec, 0.f, 1.f);", "Skill::RayWindupSec", "Dur4")
s = sub_line(s, "if (bS2v && Fd.Kind == 4) { const float Kt2 = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Skill::RayWindupSec", "Skill::RayWindupSec", "Dur4")
s = sub_line(s, "const float GrowK = (Fd.Kind == 5) ? (0.35f + 0.65f * FMath::Sin(K5s * 3.14159265f))", "Skill::RayWindupSec", "Dur4")
s = ins_after(s, "if (bS2v && Fd.Kind == 4) { const float Kt2 = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Dur4", [
    "if (bS2v && Fd.Kind == 4 && Fd.StartTime > 0.f)",
    "{",
    TAB + "// 🔴 docs/78 §5z-15・§5z-16（仮の見え）: 衛星攻撃の予告 = 自分に効く物（相手のチームの物）は赤・味方の物は自チームの色で薄く",
    TAB + "const float Kt3 = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Dur4, 0.f, 1.f);",
    TAB + "if (int32(Fd.Team) != LocalTeam) { C = FLinearColor(1.f, 0.22f, 0.14f, 1.f) * (1.4f + 1.6f * Kt3); C.A = 0.55f + 0.35f * Kt3; }",
    TAB + "else { C = FLinearColor(Tcf.R, Tcf.G, Tcf.B, 1.f) * 0.9f; C.A = 0.22f; }",
    "}",
])
s = ins_before(s, "FVector Prev = Ct + FVector(Fd.R * 100.f, 0.f, 0.f);", [
    "if (Fd.Kind == 4 && Fd.StartTime > 0.f)",
    "{",
    TAB + "// 🔴 docs/78 §5z-15（仮の見え）: 内へ締まる輪 = 着弾の瞬間に中心で閉じる（あと何秒かが形で読める）",
    TAB + "const float Kc = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Dur4, 0.f, 1.f);",
    TAB + "const float Ri = Fd.R * 100.f * (1.f - Kc * Kc);",
    TAB + "FVector Pv = Ct + FVector(Ri, 0.f, 0.f);",
    TAB + "for (int32 k = 1; k <= 32; ++k)",
    TAB + "{",
    TAB + TAB + "const float A = 6.2831853f * float(k) / 32.f;",
    TAB + TAB + "const FVector Cu = Ct + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * Ri;",
    TAB + TAB + "Quad(Pv, Cu, FVector(0.f, 0.f, 7.f), C, C);",
    TAB + TAB + "Pv = Cu;",
    TAB + "}",
    "}",
])
save("XGearCCCombatView.cpp", s)
s = load("XGearCCCombatView.h")
s = sub_line(s, "struct FSkRay { FVector Pos = FVector::ZeroVector; float End = 0.f; bool bAlly = false; };", "bool bAlly = false; };", "bool bAlly = false; float Shake = 1.f; };   // Shake = 着弾の画面の揺れの倍率（衛星攻撃の 1 発は小さく）")
save("XGearCCCombatView.h", s)
s = load("XGearCCCombatView3.cpp")
s = sub_line(s, "FSkRay Ry; Ry.Pos = FloorUnder(W, P0); Ry.End = Fd.EndTime; Ry.bAlly = bAlly;", "Ry.bAlly = bAlly;", "Ry.bAlly = bAlly; Ry.Shake = (Fd.StartTime > 0.f) ? 0.35f : 1.f;   // 🔴 docs/78 §5z-15: 衛星攻撃は 9 発 = 1 発の揺れを小さく")
s = sub_line(s, "XGearCCFeel::NearBlast(W, SkRays[i].Pos, 40.f, 0.9f);", "40.f, 0.9f);", "40.f, 0.9f * SkRays[i].Shake);")
save("XGearCCCombatView3.cpp", s)

# ---- 音（仮）: 予告の音は 1.2 秒に 1 回まで・遅れは区画の始まりから ----
s = load("XGearCCSoundWorld.cpp")
s = ins_after(s, "TSet<uint32> GSeenFields;", ["float GBarrWarnT = -100.f;   // 🔴 docs/78 §5z-15: 衛星攻撃の予告の音を最後に鳴らした時刻（9 発ぶんを重ねない）"])
s = sub_line(s, "const float Late = FMath::Clamp(SNow - (Fd.EndTime - XGearCC::Skill::RayWindupSec), 0.f, XGearCC::Skill::RayWindupSec - 0.1f);",
             "const float Late = FMath::Clamp(SNow - (Fd.EndTime - XGearCC::Skill::RayWindupSec), 0.f, XGearCC::Skill::RayWindupSec - 0.1f);",
             "const bool bBarS = Fd.StartTime > 0.f;   /* 🔴 docs/78 §5z-15: 衛星攻撃の 1 発 */ const float Late = bBarS ? FMath::Clamp(SNow - Fd.StartTime, 0.f, 1.0f) : FMath::Clamp(SNow - (Fd.EndTime - XGearCC::Skill::RayWindupSec), 0.f, XGearCC::Skill::RayWindupSec - 0.1f);")
s = sub_line(s, "if (SinceOwn(EId::RayWarn) > 1.5f) { Play(EId::RayWarn, 1.f, &P, FOld::None(), Late); ++GNField; }",
             "if (SinceOwn(EId::RayWarn) > 1.5f) {", "if (bBarS) { if (SNow - GBarrWarnT > 1.2f || SNow < GBarrWarnT) { GBarrWarnT = SNow; Play(EId::RayWarn, 0.8f, &P, FOld::None(), Late); ++GNField; } } else if (SinceOwn(EId::RayWarn) > 1.5f) {")
save("XGearCCSoundWorld.cpp", s)

# ---- HUD: 対象なし = F の枠を暗く・「—」・押すと「使えない」の音 ----
s = load("XGearCCHUD.cpp")
s = ins_before(s, "static int32 GXGearCCHudAllyHP = 1;", [
    "// 🔴 docs/78 §5z-15: 衛星攻撃の対象が在るか（手元で分かる物だけ = 味方に届いている印・自チームのドローン）。決めるのはサーバー",
    "bool XGearCCHudBarrageTarget(const UWorld* W, int32 Team, float Now)",
    "{",
    TAB + "if (const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(W, Team))",
    TAB + "{",
    TAB + TAB + "for (const FXGearCCMark& M : Ts->Marks) { if (M.Target && !M.Target->bDead && Now < M.EndTime) { return true; } }",
    TAB + "}",
    TAB + "for (TActorIterator<AXGearCCDrone> It(W); It; ++It) { if (int32(It->Team) == Team) { return true; } }",
    TAB + "return false;",
    "}",
])
if '#include "XGearCCDrone.h"' not in s:
    s = ins_after(s, '#include "XGearCCHUD.h"', ['#include "XGearCCDrone.h"   // 🔴 docs/78 §5z-15: 衛星攻撃の対象（自チームのドローン）'], nth=0)
s = sub_line(s, "if (k == 2) { bDeny |= Sk.Ult < 100; }", "if (k == 2) { bDeny |= Sk.Ult < 100; }",
             "if (k == 2) { bDeny |= Sk.Ult < 100; if (Me->RoleIdx == 3 && GsTune && (GsTune->TuneBits() & 8) != 0 && !XGearCCHudBarrageTarget(GetWorld(), Me->Team, SNow)) { bDeny = true; } }   // 🔴 docs/78 §5z-15: 対象なし = 使えない")
save("XGearCCHUD.cpp", s)
s = load("XGearCCHUDLook.cpp")
s = ins_after(s, "const bool bT32h = G5t && (G5t->TuneBits() & 32) != 0;", [
    "extern bool XGearCCHudBarrageTarget(const UWorld* W, int32 Team, float Now);",
    "const bool bNoTgt = (Ri0 == 3) && G5t && (G5t->TuneBits() & 8) != 0 && !Me->bDead && !XGearCCHudBarrageTarget(GetWorld(), Me->Team, Now);   // 🔴 docs/78 §5z-15: 衛星攻撃の対象なし",
])
s = sub_line(s, "const bool bNoTgt = (Ri0 == 3)", "(Ri0 == 3)", "(FMath::Clamp(int32(Me->RoleIdx), 0, 4) == 3)")
s = sub_line(s, "const bool bUltReady = (k == 2 && Me->NetSkill.Ult >= 100);", "(k == 2 && Me->NetSkill.Ult >= 100);", "(k == 2 && Me->NetSkill.Ult >= 100 && !bNoTgt);", nth=1)
s = sub_line(s, "else if (k == 2) { bReady = bUltReady; CdK = float(Me->NetSkill.Ult) / 100.f;", "else if (k == 2) { bReady = bUltReady;",
             "else if (k == 2 && bNoTgt && Me->NetSkill.Ult >= 100) { Why = TEXT(\"—\"); WhyC = FLinearColor(0.62f, 0.66f, 0.74f); }   /* 🔴 docs/78 §5z-15: たまりは満・対象なし = 使えない */ else if (k == 2) { bReady = bUltReady;", nth=1)
s = sub_line(s, "const float Dim = (Me->bDead || (Me->StatusBits & 5)) ? 0.75f :", "const float Dim = (Me->bDead || (Me->StatusBits & 5)) ? 0.75f :", "const float Dim = (Me->bDead || (Me->StatusBits & 5)) ? 0.75f : (k == 2 && bNoTgt && Me->NetSkill.Ult >= 100) ? 0.55f :")
save("XGearCCHUDLook.cpp", s)

# ---- bot（最小の対応）: 新しい奥の手は狙わない = 印の付いた敵が居れば押す ----
s = load("XGearCCBotBrain.cpp")
s = sub_line(s, "if (M.RayPhase == 0 && (Me.Ult >= 100.f || Me.bRayFree) && M.GapT <= 0.f && !Me.bInOwnBase)", "if (M.RayPhase == 0 &&", "if (!bT8 && M.RayPhase == 0 &&")
s = ins_before(s, "if (!bT8 && M.RayPhase == 0 &&", [
    "// 🔴 docs/78 §5z-15: 衛星攻撃（ビット 8）= 対象はサーバーが決める（印の付いた敵・ドローンが追う敵）。bot は狙わない = 印の付いた敵が見えていれば押す",
    "const bool bT8 = (W.BitsTune & 8) != 0;",
    "if (bT8)",
    "{",
    TAB + "M.RayPhase = 0;",
    TAB + "bool bMk = false;",
    TAB + "for (const FFoe& F : V.Foes) { if (F.bMarked) { bMk = true; break; } }",
    TAB + "if (Me.Ult >= 100.f && bMk && M.GapT <= 0.f && !Me.bInOwnBase) { Press(M.PF, M); }",
    "}",
])
save("XGearCCBotBrain.cpp", s)

# ---- 台本 31 ----
s = load("XGearCCRules.cpp")
T31 = r'''	if (GXGearCCRuleTest == 31 && InPlay())
	{
		// 台本 31（docs/78 §5z-15・衛星攻撃）: O = オペレーターの bot・F1 = 相手（止まったまま）・F2 = 相手（東へ走り続ける）
		AXGearCCPawn* O = nullptr; AXGearCCPawn* F1 = nullptr; AXGearCCPawn* F2 = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 3 && P->Move) { O = P; break; } } }
		if (O) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != O->Team && P->Move) { if (!F1) { F1 = P; } else if (!F2) { F2 = P; } } } } }
		if (!O || !F1 || !F2)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 31: オペレーターの bot と相手 2 機がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressAt = -1.f, Hp1 = 0.f, Hp2 = 0.f; static int32 No0 = 0, St0 = 0, Hit0 = 0;
		O->Move->bSkillF = (PressAt >= 0.f && T >= PressAt && T < PressAt + 0.15f);
		O->Move->bSkillQ = false; O->Move->bSkillE = false; O->Move->bSkillAlt = false;
		O->SetDrive(0.f, 0.f, true); F1->SetDrive(0.f, 0.f, true);
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		auto N4 = [&]() { int32 N = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 4) { ++N; } } return N; };
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			O->PlaceAt(FVector2D(95.f, 0.f), 0.f); F1->PlaceAt(FVector2D(125.f, 0.f), 0.f); F2->PlaceAt(FVector2D(112.f, 0.f), 0.f);
			F2->SetDrive(0.f, 0.f, true);
			O->Sk.Ult = 100.f; PressAt = T + 0.5f; No0 = TuneBarrageNoTarget;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 31: 置いた（オペレーター %s・相手 %s〔止まる〕・%s〔走る〕）・ビット %d・印なしで F を押す"), T, *O->GetName(), *F1->GetName(), *F2->GetName(), RTune);
		}
		else if (TestStep == 1 && T >= 4.5f)
		{
			++TestStep;
			const bool b = TuneBarrageNoTarget == No0 + 1 && O->Sk.Ult >= 100.f && N4() == 0 && TuneBarrageCasts == 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 31 ① 対象 0 = 使えない: 使えなかった +%d・たまり %.0f・予告の区画 %d・使った %d %s"), T, TuneBarrageNoTarget - No0, O->Sk.Ult, N4(), TuneBarrageCasts, Ok(b));
			MarkFor(O->Team, F1, 12.f, true); MarkFor(O->Team, F2, 12.f, true);
			Hp1 = F1->HP; Hp2 = F2->HP; St0 = TuneBarrageStrikes; Hit0 = TuneBarrageHits;
			PressAt = T + 0.5f;
		}
		else if (TestStep == 2)
		{
			if (T >= 5.0f) { F2->SetDrive(1.f, 0.f, false); } else { F2->SetDrive(0.f, 0.f, true); }
			if (T >= 11.5f)
			{
				++TestStep;
				F2->SetDrive(0.f, 0.f, true);
				const int32 Ns = TuneBarrageStrikes - St0;
				const bool b = TuneBarrageCasts == 1 && O->Sk.Ult < 30.f && Ns == Tune::BarrageN && (Hp1 - F1->HP) >= Tune::BarrageDamage * 2.f && N4() == 0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 31 ② 印を付けて F: 使った %d・たまり %.0f・予告 %d 発（表 %d）・当たった +%d・続けざまで外した %d ｜ 止まっていた相手が受けた %.0f・走っていた相手が受けた %.0f（速さ %.1f m/s）・残っている予告 %d %s"), T,
				       TuneBarrageCasts, O->Sk.Ult, Ns, Tune::BarrageN, TuneBarrageHits - Hit0, TuneBarrageGapSkips, Hp1 - F1->HP, Hp2 - F2->HP, F2->Move->FwdSpeedMps, N4(), Ok(b));
			}
		}
		return true;
	}
'''
s = rep(s, "	return false;" + NL + "}" + NL + NL + "void UXGearCCRules::TickTest()", T31 + "	return false;" + NL + "}" + NL + NL + "void UXGearCCRules::TickTest()")
save("XGearCCRules.cpp", s)
commit()
