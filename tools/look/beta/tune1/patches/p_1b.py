# -*- coding: utf-8 -*-
# 段 1b（xgear.CCTune のビット 32）: サポート = 右クリック リペアビーム / Q 加速パネル（区画の種類 7）/ 道は出ない。
#   + 味方の体力の棒（手元・xgear.CCHudAllyHP）+ bot の最小の対応。既定の xgear.CCTune = 35
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

# ---- Tuning.h ----
s = load("XGearCCTuning.h")
s = ins_after(s, "constexpr float BotSgCloseM = 14.f;", [
    "// サポートの Q = 加速パネル（ビット 32・区画の種類 7）。上書き: PanelK・PanelSec・PanelCdSec・PanelKickMps",
    "constexpr float PanelLenM = 6.f, PanelHalfWM = 3.f;            // 6 m × 6 m（向き = 置いた時の機首・枠の線 = 判定の形）",
    "constexpr float PanelK = 1.5f, PanelSec = 3.f;                 // 踏んだ味方: 速さの頭打ち × 1.5 を 3 秒",
    "constexpr float PanelKickMps = 14.f, PanelKickSec = 0.35f;     // 入りの蹴り = 機首の向きへ押す（今ある「外からの押し」の器）",
    "constexpr float PanelCdSec = 120.f;                            // 再使用",
    "constexpr int32 PanelMax = 3;                                  // チームで 3 枚まで（4 枚目で 1 枚目が消える）",
    "constexpr float PanelTopM = 2.5f;                              // パネルの高さから上下この内の機体だけが踏める（飛んでいる機体は踏めない）",
    "constexpr float PanelCoreRM = 31.f;                            // コアの内部（この半径の内）には置けない（Ric 2026-12-07）",
    "constexpr float PanelLifeSec = 36000.f;                        // 試合の終わりまで残る（区画の終わりの時刻 = 置いた時刻 + これ）",
])
save("XGearCCTuning.h", s)

# ---- Pawn.h（スキルの状態）----
s = load("XGearCCPawn.h")
s = ins_after(s, "float RoadReadyAt = 0.f;", [
    "float PanelReadyAt = 0.f;                 // 🔴 docs/78 §5z-15: サポート: 加速パネルの再使用が明ける時刻",
    "float PanelUntil = 0.f;                   // 🔴 docs/78 §5z-15: 加速パネルを踏んだ加速の終わり（どの役も・分身も）",
])
save("XGearCCPawn.h", s)

# ---- Rules.h ----
s = load("XGearCCRules.h")
s = ins_after(s, "void LogTune(const TCHAR* Why);", [
    "void TryPlacePanel(AXGearCCPawn* P, bool bCan);   // 🔴 docs/78 §5z-15: サポートの Q = 加速パネル（区画の種類 7）",
    "void TickPanels();                                // 踏んだ味方（と分身）に加速",
    "int32 TunePanelsMade = 0, TunePanelRejects = 0, TunePanelSteps = 0, TunePanelDrops = 0;   // 計器: 置いた・置けなかった・踏まれた回数・4 枚目で消えた",
])
save("XGearCCRules.h", s)

# ---- Cfg（既定）----
s = load("XGearCCCfg.cpp")
s = sub_line(s, "static int32 GXGearCCTune = 3;", "static int32 GXGearCCTune = 3;   // 🔴 段 1a: 1 重散弾 + 2 アサルトの威力",
             "static int32 GXGearCCTune = 35;   // 🔴 段 1a: 1 重散弾 + 2 アサルトの威力 / 段 1b: 32 サポートの付け替えと加速パネル")
save("XGearCCCfg.cpp", s)

# ---- Skills.cpp ----
s = load("XGearCCSkills.cpp")
s = sub_line(s, "const bool bQDown = bCan && (Edge & 1) != 0 && K.EN > 0.f;", "const bool bQDown = bCan && (Edge & 1) != 0 && K.EN > 0.f;", "const bool bQDown = bCan && bBeamEdge && K.EN > 0.f;")
s = ins_before(s, "const bool bQDown = bCan && bBeamEdge && K.EN > 0.f;", [
    "// 🔴 docs/78 §5z-15（xgear.CCTune のビット 32）: リペアビームの鍵 = 右クリック（中身はそのまま）・Q = 加速パネル",
    "const bool bT32 = (RTune & 32) != 0;",
    "const bool bBeamKey = bT32 ? P->Move->bSkillAlt : P->Move->bSkillQ;",
    "const bool bBeamEdge = bT32 ? ((Edge & 8) != 0) : ((Edge & 1) != 0);",
])
s = sub_line(s, "const bool bQ = bCan && (P->Move->bSkillQ || bQDown) && K.EN > 0.f", "(P->Move->bSkillQ || bQDown)", "(bBeamKey || bQDown)")
s = sub_line(s, "P->NetSkill.UseQ += 1;   // 🔴 段 6: 使った（手元の音）", "P->NetSkill.UseQ += 1;", "if (bT32) { P->NetSkill.UseAlt += 1; } else { P->NetSkill.UseQ += 1; }", nth=0)
s = ins_before(s, "// ---- 特性 自己修復: 5 秒被弾が無ければ 25 HP/s ----", [
    "// ---- 🔴 docs/78 §5z-15: Q = 加速パネル（押した瞬間）----",
    "if (bT32 && (Edge & 1) != 0) { TryPlacePanel(P, bCan); }",
])
s = ins_before(s, "// ---- サポート: マジックディメンション（追い風の道）= 押した瞬間 ----", [
    "if ((RTune & 32) != 0) { return; }   // 🔴 docs/78 §5z-15: 右クリック = リペアビーム（TickSupport が持つ）= 道は出ない",
])
s = ins_before(s, "// ---- 4. 集めた効果を、運動の状態（両側で同じ刻みを踏む）と、見えの欄と、持ち主の計器へ ----", [
    "TickPanels();   // 🔴 docs/78 §5z-15: 加速パネルを踏んだ味方",
    "const float PanelKNow = XGearCCCfg::AltP(TEXT(\"PanelK\"), Tune::PanelK);",
])
s = ins_after(s, "P->Move->SpeedK = float(FMath::RoundToInt(K.SlowKTick * (K.bSpeedBuffTick ? Skill::RepairSpeedK : 1.f)", [
    "if (Now() < K.PanelUntil) { P->Move->SpeedK = float(FMath::RoundToInt(P->Move->SpeedK * PanelKNow * 100.f)) / 100.f; }   // 🔴 docs/78 §5z-15: 加速パネル（枝で掛ける = 前の式は変えない）",
])
s = ins_after(s, "P->NetSkill.Charges = uint8(FMath::Clamp(K.WallCharges, 0, 255));", [
    "if (P->RoleIdx == 2 && (RTune & 32) != 0)   // 🔴 docs/78 §5z-15: サポート = 置いてあるチームのパネルの枚数（持ち主の計器）",
    "{",
    TAB + "int32 Np = 0;",
    TAB + "for (const FXGearCCField& Fp : GS->Fields) { if (Fp.Kind == 7 && int32(Fp.Team) == P->Team) { ++Np; } }",
    TAB + "P->NetSkill.Charges = uint8(Np);",
    "}",
])
s = ins_before(s, "default: P->NetSkill.ReadyQ = 0.f; P->NetSkill.ReadyE = 0.f; break;", [
    "case 2: P->NetSkill.ReadyQ = ((RTune & 32) != 0) ? K.PanelReadyAt : 0.f; P->NetSkill.ReadyE = 0.f; break;   // 🔴 docs/78 §5z-15: Q = 加速パネルの再使用",
])
s = ins_after(s, "P->Sk.CloneReadyAt = Old.CloneReadyAt; P->Sk.PulseReadyAt = Old.PulseReadyAt;", [
    "P->Sk.PanelReadyAt = Old.PanelReadyAt;   // 🔴 docs/78 §5z-15",
])
FN = '''// 🔴 docs/78 §5z-15・§5z-16: サポートの Q = 加速パネル。使った時に自分も加速（置いた場所の上に居る = TickPanels が同じ回りで踏んだ扱いにする）
void UXGearCCRules::TryPlacePanel(AXGearCCPawn* P, bool bCan)
{
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	if (!bCan || !P->Move || !GS) { return; }
	if (Now() < K.PanelReadyAt) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.PanelReadyAt - Now()); return; }
	const FVector L = P->GetActorLocation();
	const TCHAR* Why = nullptr;
	if (P->Move->bDropping || P->Move->bFlying) { Why = TEXT("落下中・飛行中"); }
	else if (P->MapXY().Size() <= Tune::PanelCoreRM) { Why = TEXT("コアの内部"); }
	else if (XGearCCExt::InBridgeFall(FVector2D(L.X, L.Y), 300.f)) { Why = TEXT("可動橋・橋の倒れる先"); }
	else
	{
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCPanelFloor), false, P);
		if (!GetWorld()->LineTraceSingleByChannel(H, L, L - FVector(0.f, 0.f, 400.f), ECC_Visibility, Q)) { Why = TEXT("下に床が無い"); }
		else if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { Why = TEXT("動く物の上"); }
	}
	if (Why)
	{
		++TunePanelRejects;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル %s → 置けない（%s）"), T, *P->GetName(), Why);
		return;
	}
	// チームで 3 枚まで = いちばん古い 1 枚が消える
	int32 N = 0, Oldest = INDEX_NONE;
	float OldT = 1e30f;
	for (int32 i = 0; i < GS->Fields.Num(); ++i)
	{
		const FXGearCCField& Fo = GS->Fields[i];
		if (Fo.Kind != 7 || int32(Fo.Team) != P->Team) { continue; }
		++N;
		if (Fo.StartTime < OldT) { OldT = Fo.StartTime; Oldest = i; }
	}
	if (N >= Tune::PanelMax && Oldest != INDEX_NONE)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル: %d 枚目 = いちばん古い 1 枚が消えた"), T, N + 1);
		RemoveField(Oldest);
		++TunePanelDrops;
	}
	FXGearCCField Fd;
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
	K.PanelReadyAt = Now() + XGearCCCfg::AltP(TEXT("PanelCdSec"), Tune::PanelCdSec);
	++TunePanelsMade;
	P->NetSkill.UseQ += 1;
	const FVector2D Mp = P->MapXY();
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル %s（盤面 %.1f, %.1f・向き %.0f°・%.0f × %.0f m・チームの枚数 %d）"), T, *P->GetName(), Mp.X, Mp.Y, Fd.Yaw, Fd.Len, Fd.R * 2.f, FMath::Min(N + 1, Tune::PanelMax));
}

// 🔴 docs/78 §5z-15: 加速パネルを踏んだ味方（どの役も・分身も = 分身だけ加速しないと見分けが付く）。敵には何も起きない。飛んでいる・落ちている機体は踏めない
void UXGearCCRules::TickPanels()
{
	if ((RTune & 32) == 0 || !GS) { return; }
	bool bAny = false;
	for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7) { bAny = true; break; } }
	if (!bAny) { return; }
	const float PSec = XGearCCCfg::AltP(TEXT("PanelSec"), Tune::PanelSec), KickV = XGearCCCfg::AltP(TEXT("PanelKickMps"), Tune::PanelKickMps);
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (!P->Move || P->bDead || P->MaxHP <= 0.f || P->Move->bFlying || P->Move->bDropping) { continue; }
		const FVector L = P->GetActorLocation();
		for (const FXGearCCField& Fd : GS->Fields)
		{
			if (Fd.Kind != 7 || int32(Fd.Team) != P->Team) { continue; }
			const FVector D = L - FVector(Fd.Pos);
			if (FMath::Abs(D.Z) > Tune::PanelTopM * 100.f) { continue; }
			const float Yr = FMath::DegreesToRadians(Fd.Yaw), Cy = FMath::Cos(Yr), Sy = FMath::Sin(Yr);
			const float Fx = float(D.X) * Cy + float(D.Y) * Sy, Fy = -float(D.X) * Sy + float(D.Y) * Cy;
			if (FMath::Abs(Fx) > Fd.Len * 50.f || FMath::Abs(Fy) > Fd.R * 100.f) { continue; }
			const bool bNew = Now() >= P->Sk.PanelUntil;
			P->Sk.PanelUntil = Now() + PSec;
			if (bNew)
			{
				++TunePanelSteps;
				// 入りの蹴り = 機首の向きへ押す（今ある器・押された数の計器は進めない = 「押された」の見えを出さない）
				const FVector2D Dn = FVector2D(P->GetActorForwardVector()).GetSafeNormal();
				P->Move->ExtVX = float(Dn.X) * KickV * 100.f; P->Move->ExtVY = float(Dn.Y) * KickV * 100.f; P->Move->ExtT = Tune::PanelKickSec; P->Move->ExtT0 = Tune::PanelKickSec;
				if (TunePanelSteps <= 60 && !P->bIsDecoy) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネルを踏んだ %s（速さの頭打ち × %.2f を %.1f 秒）"), MatchT(), *P->GetName(), float(Fd.AllyPct) / 100.f, PSec); }
			}
			break;
		}
	}
}

'''
s = rep(s, "// 🔴 docs/78 §5z-15・§5z-16: 機体とスキルの調整の計器（試合の終わりに 1 行）" + NL, FN + "// 🔴 docs/78 §5z-15・§5z-16: 機体とスキルの調整の計器（試合の終わりに 1 行）" + NL)
s = ins_after(s, "Why, RTune, As.Damage, Sg.Name, Sg.Count, Sg.Damage, Sg.Interval", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] %s: 加速パネル 置いた %d・置けなかった %d・4 枚目で消えた %d・踏まれた %d 回\"), Why, TunePanelsMade, TunePanelRejects, TunePanelDrops, TunePanelSteps);",
], rel=-1)
save("XGearCCSkills.cpp", s)

# ---- 見え（仮）: 区画の種類 7 = 四角の縁 + 前を指す山形 ----
s = load("XGearCCCombatView.cpp")
s = ins_before(s, "if (Fd.Kind == 6)", [
    "// 🔴 docs/78 §5z-15: 加速パネル（仮の見え = 段 2 で作る）= 四角の縁（判定の形）+ 前を指す山形 2 つ。置いた側の色・敵のパネルは薄く",
    "if (Fd.Kind == 7)",
    "{",
    TAB + "const bool bMineP = int32(Fd.Team) == LocalTeam;",
    TAB + "FLinearColor Cp = FLinearColor(Tcf.R * 0.8f + 0.1f, Tcf.G * 0.8f + 0.1f, Tcf.B * 0.8f + 0.1f, 1.f) * (bMineP ? 2.0f : 1.0f);",
    TAB + "Cp.A = bMineP ? 0.60f : 0.28f;",
    TAB + "const float Yp = FMath::DegreesToRadians(Fd.Yaw);",
    TAB + "const FVector Dp(FMath::Cos(Yp), FMath::Sin(Yp), 0.f), Pp(-Dp.Y, Dp.X, 0.f);",
    TAB + "const FVector Cn = FVector(Fd.Pos) - FVector(0.f, 0.f, 45.f);",
    TAB + "const float Hl = Fd.Len * 50.f, Hwp = Fd.R * 100.f;",
    TAB + "const FVector UpP(0.f, 0.f, 8.f);",
    TAB + "Quad(Cn - Dp * Hl + Pp * Hwp, Cn + Dp * Hl + Pp * Hwp, UpP, Cp, Cp);",
    TAB + "Quad(Cn - Dp * Hl - Pp * Hwp, Cn + Dp * Hl - Pp * Hwp, UpP, Cp, Cp);",
    TAB + "Quad(Cn - Dp * Hl - Pp * Hwp, Cn - Dp * Hl + Pp * Hwp, UpP, Cp, Cp);",
    TAB + "Quad(Cn + Dp * Hl - Pp * Hwp, Cn + Dp * Hl + Pp * Hwp, UpP, Cp, Cp);",
    TAB + "const float Php = FMath::Frac(W->GetTimeSeconds() * 1.2f);",
    TAB + "for (int32 c = 0; c < 2; ++c)",
    TAB + "{",
    TAB + TAB + "const float Ac = -Hl * 0.6f + Hl * 0.9f * FMath::Frac(Php + 0.5f * float(c));",
    TAB + TAB + "const FVector Tip = Cn + Dp * (Ac + Hl * 0.35f);",
    TAB + TAB + "Quad(Cn + Dp * Ac + Pp * (Hwp * 0.6f), Tip, UpP, Cp, Cp);",
    TAB + TAB + "Quad(Cn + Dp * Ac - Pp * (Hwp * 0.6f), Tip, UpP, Cp, Cp);",
    TAB + "}",
    TAB + "continue;",
    "}",
])
save("XGearCCCombatView.cpp", s)

# ---- HUD の枠 ----
s = load("XGearCCHUDLook.cpp")
s = ins_after(s, "const int32 NSl = bAlt5 ? 4 : 3;", ["const bool bT32h = G5t && (G5t->TuneBits() & 32) != 0;   // 🔴 docs/78 §5z-15: サポート = 右クリック リペアビーム・Q 加速パネル"])
s = sub_line(s, "const bool bOn = Me->NetSkill.AltOn != 0 || (Ri == 3 && Me->Move && Me->Move->bFlying);",
             "(Ri == 3 && Me->Move && Me->Move->bFlying);", "(Ri == 3 && Me->Move && Me->Move->bFlying) || (Ri == 2 && bT32h && Me->BeamAlly != nullptr);")
s = sub_line(s, "const bool bReadyA = !Me->bDead", "(Ri == 2 ? (EnNow >= Alt::RoadEnCost && Me->NetSkill.AltReady <= Now) : EnNow > 1.f);",
             "((Ri == 2 && !bT32h) ? (EnNow >= Alt::RoadEnCost && Me->NetSkill.AltReady <= Now) : EnNow > 1.f);")
s = sub_line(s, "const FString ArtA = FString::Printf", "(Ri == 2 ? 49 : 50))));", "(Ri == 2 ? (bT32h ? 27 : 49) : 50))));   // 🔴 docs/78 §5z-15: サポートの右クリック = リペアビームの絵 U27")
s = sub_line(s, "const FString ArtId = FString::Printf(TEXT(\"U%d\"), 21 + Ri * 3 + k);", "const FString ArtId = FString::Printf(TEXT(\"U%d\"), 21 + Ri * 3 + k);",
             "const FString ArtId = (Ri == 2 && k == 0 && bT32h) ? FString(TEXT(\"U49\")) : FString::Printf(TEXT(\"U%d\"), 21 + Ri * 3 + k);   // 🔴 docs/78 §5z-15: サポートの Q = 加速パネル（絵は U49）")
s = sub_line(s, "if (Me->RoleIdx == 1 && k == 0 && !Me->bDead)   // 壁の残りの回数", "if (Me->RoleIdx == 1 && k == 0 && !Me->bDead)",
             "if (((Me->RoleIdx == 1) || (Me->RoleIdx == 2 && bT32h)) && k == 0 && !Me->bDead)")
s = sub_line(s, "const FString Cs = FString::Printf(TEXT(\"×%d\"), int32(Me->NetSkill.Charges));", "const FString Cs = FString::Printf(TEXT(\"×%d\"), int32(Me->NetSkill.Charges));",
             "const FString Cs = (Me->RoleIdx == 2) ? FString::Printf(TEXT(\"%d/%d\"), int32(Me->NetSkill.Charges), XGearCC::Tune::PanelMax) : FString::Printf(TEXT(\"×%d\"), int32(Me->NetSkill.Charges));   // 🔴 docs/78 §5z-15: サポート = 置いてあるパネルの枚数")
save("XGearCCHUDLook.cpp", s)

# ---- HUD の音・味方の体力 ----
s = load("XGearCCHUD.cpp")
s = ins_before(s, "auto Skill = [&](int32 Slot)", [
    "const AXGearCCGameState* GsTune = AXGearCCGameState::Get(GetWorld());",
    "const bool bT32s = GsTune && (GsTune->TuneBits() & 32) != 0;   // 🔴 docs/78 §5z-15: サポートの鍵の付け替え（音も入れ替える・加速パネルの音は仮 = 道の音）",
])
s = sub_line(s, "if (Slot == 0) { Own(EId::BeamRepair, 1.f, FOld::Same()); }", "if (Slot == 0) { Own(EId::BeamRepair, 1.f, FOld::Same()); }",
             "if (Slot == 0) { if (bT32s) { Own(EId::Road, 1.f, FOld::None()); } else { Own(EId::BeamRepair, 1.f, FOld::Same()); } }")
s = sub_line(s, "case 2: if (Sk.UseAlt != SndPrevUseAlt) { Own(EId::Road, 1.f, FOld::None()); } break;", "{ Own(EId::Road, 1.f, FOld::None()); } break;",
             "{ if (bT32s) { Own(EId::BeamRepair, 1.f, FOld::Same()); } else { Own(EId::Road, 1.f, FOld::None()); } } break;")
s = sub_line(s, "else if (Me->RoleIdx == 2) { bDeny |= Sk.EN < 5; }", "else if (Me->RoleIdx == 2) { bDeny |= Sk.EN < 5; }",
             "else if (Me->RoleIdx == 2 && !(bT32s && k == 0)) { bDeny |= Sk.EN < 5; }   // 🔴 docs/78 §5z-15: サポートの Q = 加速パネル = 下の再使用の枝で決める")
s = ins_before(s, "static int32 GXGearCCHudAllyLook = 1;", [
    "static int32 GXGearCCHudAllyHP = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHudAllyHP(TEXT(\"xgear.CCHudAllyHP\"), GXGearCCHudAllyHP,",
    TAB + "TEXT(\"CC docs/78 §5z-15（Ric 2026-12-07）: 味方の体力の棒を機体の上の札の所に出す。1 = 既定 = サポートに乗っている人にだけ / 2 = 全員 / 0 = 出さない（前の見え）。60 m の内は壁越しでも棒だけ出す。読む値 = 味方だけに届いている体力（TeamState::AllyHP）\"));",
    "static int32 GXGearCCHudAllyHPN = 0;   // 計器: 描いた棒の延べの数",
])
s = sub_line(s, "if (LosA <= 0) { ++LookAllyHiddenN; continue; }", "if (LosA <= 0) { ++LookAllyHiddenN; continue; }", "if (LosA <= 0) /*HPBAR*/")
s = ins_after(s, "if (LosA <= 0) /*HPBAR*/", [
    "{",
    TAB + "++LookAllyHiddenN;",
    TAB + "if (HpA >= 0.f && DistM <= 60.f)",
    TAB + "{",
    TAB + TAB + "const FVector SpH = Project(Top);",
    TAB + TAB + "if (SpH.Z > 0.f && SpH.X >= 0.f && SpH.X <= W && SpH.Y >= 0.f && SpH.Y <= H) { AllyHpBar(float(SpH.X), float(SpH.Y)); }",
    TAB + "}",
    TAB + "continue;",
    "}",
])
s = ins_before(s, "if (LosA <= 0) /*HPBAR*/", [
    "// 🔴 docs/78 §5z-15（Ric 2026-12-07）: 味方の体力の棒（サポートに乗っている人にだけ・60 m の内は壁越しでも棒だけ）",
    "const bool bHpShow = (GXGearCCHudAllyHP == 2) || (GXGearCCHudAllyHP == 1 && Me->RoleIdx == 2);",
    "const float HpA = (bHpShow && TsH) ? float(TsH->FindHP(Ot)) : -1.f;",
    "auto AllyHpBar = [&](float Bxc, float Byt)",
    "{",
    TAB + "if (HpA < 0.f || Ot->MaxHP <= 0.f) { return; }",
    TAB + "const float Kh = FMath::Clamp(HpA / Ot->MaxHP, 0.f, 1.f);",
    TAB + "const float Bw = H * 0.052f, Bh = H * 0.0065f, Bx = Bxc - Bw * 0.5f;",
    TAB + "const FLinearColor Cf = (Kh > 0.5f) ? FLinearColor(0.90f, 0.96f, 1.f, 0.95f) : ((Kh > 0.25f) ? FLinearColor(1.f, 0.78f, 0.28f, 0.95f) : FLinearColor(1.f, 0.36f, 0.30f, 0.95f));",
    TAB + "DrawRect(FLinearColor(0.f, 0.f, 0.03f, 0.60f), Bx - 1.f, Byt - 1.f, Bw + 2.f, Bh + 2.f);",
    TAB + "DrawRect(Cf, Bx, Byt, Bw * Kh, Bh);",
    TAB + "if (Kh <= 0.5f)",
    TAB + "{",
    TAB + TAB + "// 半分を切った味方 = 棒の横で「＋」が脈打つ（誰を治すかが読める）",
    TAB + TAB + "const float Pk = 0.55f + 0.45f * FMath::Sin(GetWorld()->GetTimeSeconds() * 6.f);",
    TAB + TAB + "const float Ps = Bh * 1.5f, Px = Bx + Bw + Ps * 1.2f, Py = Byt + Bh * 0.5f;",
    TAB + TAB + "const FLinearColor Cg(0.35f, 0.95f, 0.55f, 0.55f + 0.40f * Pk);",
    TAB + TAB + "DrawRect(Cg, Px - Ps, Py - Ps * 0.28f, Ps * 2.f, Ps * 0.56f);",
    TAB + TAB + "DrawRect(Cg, Px - Ps * 0.28f, Py - Ps, Ps * 0.56f, Ps * 2.f);",
    TAB + "}",
    TAB + "++GXGearCCHudAllyHPN;",
    "};",
])
s = sub_line(s, "if (LosA <= 0) /*HPBAR*/", " /*HPBAR*/", "")
s = ins_before(s, "++LookAllyNameN;", ["AllyHpBar(Xc, Yt + H * 0.004f);   // 🔴 docs/78 §5z-15: 札のすぐ下（船体の上の辺との間）"])
save("XGearCCHUD.cpp", s)

# ---- bot（最小の対応）----
s = load("XGearCCBotEye.cpp")
s = sub_line(s, "case 2: Out.CdQ = 0.f; Out.CdE = 0.f; break;", "Out.CdQ = 0.f;", "Out.CdQ = Left(K.PanelReadyAt);   /* 🔴 docs/78 §5z-15: サポートの Q = 加速パネルの再使用（前の仕様では 0 のまま） */")
save("XGearCCBotEye.cpp", s)
s = load("XGearCCBotBrain.cpp")
s = ins_after(s, "const bool bAltB = (W.Bits5t & 9) == 9;", [
    "const bool bT32 = (W.BitsTune & 32) != 0;   // 🔴 docs/78 §5z-15: サポート = 右クリック リペアビーム・Q 加速パネル（鍵の付け替えは bot のビット 64 に依らない = 回復が止まらない）",
])
s = ins_after(s, "M.bHoldE = true; M.bHoldQ = false;", ["if (bT32) { M.bHoldAlt = false; }"])
s = ins_before(s, "if (bNeed && Me.EN > (M.bHoldQ ? 2.f : 25.f)) { M.bHoldQ = true; } else { M.bHoldQ = false; }", [
    "if (bT32) { M.bHoldQ = false; M.bHoldAlt = (bNeed && Me.EN > (M.bHoldAlt ? 2.f : 25.f)); }   // 🔴 docs/78 §5z-15: リペアビーム = 右クリックを押し続ける",
    "else",
])
s = sub_line(s, "if (bAltB && M.AltPhase == 0 && M.AltCdT <= 0.f && Me.RoadReadyIn <= 0.f", "if (bAltB && M.AltPhase == 0", "if (!bT32 && bAltB && M.AltPhase == 0")
s = ins_before(s, "if (!bT32 && bAltB && M.AltPhase == 0", [
    "// 🔴 docs/78 §5z-15: Q = 加速パネル（bot が使うビット 64）。段 1 の最小 = 自陣の拠点から 30〜140 m・コアの内部の外で、再使用が明けていれば置く（置き場の決まりは段 4）",
    "if (bT32 && (W.BitsTune & 64) != 0 && Me.CdQ <= 0.f && !Me.bInOwnBase && Me.Pos.Size() > W.ZoneRM + 6.f && Dist(Me.Pos, W.BaseMine) >= 30.f && Dist(Me.Pos, W.BaseMine) <= 140.f && M.GapT <= 0.f && !M.bHoldE) { Press(M.PQ, M); }",
])
save("XGearCCBotBrain.cpp", s)
commit()
