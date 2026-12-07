# -*- coding: utf-8 -*-
# 段 1d（xgear.CCTune のビット 16）: ジャマーの分身 = 動きは本体を真似る・撃つのは自律（自チームに見えている敵だけを狙う）/ 奥の手の間 本体は主射撃を撃てない（E は使える）/ 奥の手の分身の弾 × 0.6
#   台本 32・台本 31 の線の直し。既定の xgear.CCTune = 59
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

# ---- Tuning.h ----
s = load("XGearCCTuning.h")
s = ins_after(s, "constexpr float BarrageTopM = 15.f;", [
    "// ジャマーの分身（ビット 16）: 動き = 本体を真似る / 撃つ = 自律。上書き: CloneUltShotK（通常の分身は前からの CloneShotK）",
    "constexpr float CloneUltShotK = 0.6f;                          // 奥の手の分身の弾 = 本物 × 0.6（通常の分身 × 0.5 より少し高い）",
    "constexpr float ClonePickSec = 0.5f, CloneSeeSec = 0.3f;       // 的を選び直す間隔・的を見てから撃ち始めるまで",
    "constexpr float CloneAimDps = 200.f, CloneAimNoiseDeg = 1.8f, CloneLeadK = 0.85f;   // 狙いを回す速さ・揺れ・偏差（bot の「普通」と同じ数）",
    "constexpr float CloneYawRefDps = 150.f;                        // 本体の向きの変わる速さ ÷ これ = 分身の舵（+ 分身ごとの偏り）",
])
save("XGearCCTuning.h", s)

# ---- Pawn.h ----
s = load("XGearCCPawn.h")
s = ins_after(s, "TWeakObjectPtr<AXGearCCPawn> DecoyOf;", [
    "// 🔴 docs/78 §5z-15（ビット 16）: 分身の動きと自律の射撃（サーバーだけ・配らない）",
    "float DecoySteer = 0.f;                    // 生まれた時の舵の偏り（本体の舵に足す）",
    "bool bDecoyUlt = false;                    // 奥の手の分身（弾 × 0.6）",
    "TWeakObjectPtr<AXGearCCPawn> DecoyTarget;  // 今の的（自チームに見えている敵のうち、この分身から見通しが通るいちばん近い機体）",
    "float DecoyPickT = 0.f, DecoyFireCredit = 0.f, DecoyAimYaw = 0.f, DecoyAimPitch = 0.f, DecoySeenT = 0.f;",
], nth=0)
save("XGearCCPawn.h", s)

# ---- Cfg ----
s = load("XGearCCCfg.cpp")
s = sub_line(s, "static int32 GXGearCCTune = 43;", "static int32 GXGearCCTune = 43;", "static int32 GXGearCCTune = 59;")
s = sub_line(s, "static int32 GXGearCCTune = 59;", "段 1c: 8 衛星攻撃", "段 1c: 8 衛星攻撃 / 段 1d: 16 ジャマーの分身")
save("XGearCCCfg.cpp", s)

# ---- Rules.h ----
s = load("XGearCCRules.h")
s = ins_after(s, "void TickBarrages();", [
    "void DecoyAct(AXGearCCPawn* D, AXGearCCPawn* Of, float Dt);   // 🔴 docs/78 §5z-15（ビット 16）: 分身 = 動きは本体を真似る・撃つのは自律",
    "int64 TuneCloneAutoShots = 0; int32 TuneCloneTargets = 0, TuneMirageNoFireTicks = 0;   // 計器: 自律で撃った粒・的を持った回数・奥の手の間に本体の射撃を止めた回り",
])
save("XGearCCRules.h", s)

# ---- Skills.cpp ----
s = load("XGearCCSkills.cpp")
s = ins_after(s, "D->SetDrive(1.f, Steer, false);", ["D->DecoySteer = Steer; D->DecoyAimYaw = float(Of->GetActorRotation().Yaw);   // 🔴 docs/78 §5z-15: 舵の偏り・狙いの始まり"])
s = sub_line(s, "SpawnDecoy(P, Sg * Skill::CloneSteer * (0.20f + 0.35f * Rk), Sg * (3.f + 2.5f * Rk));",
             "SpawnDecoy(P, Sg * Skill::CloneSteer * (0.20f + 0.35f * Rk), Sg * (3.f + 2.5f * Rk));",
             "if (AXGearCCPawn* Du = SpawnDecoy(P, Sg * Skill::CloneSteer * (0.20f + 0.35f * Rk), Sg * (3.f + 2.5f * Rk))) { Du->bDecoyUlt = true; }")
s = ins_after(s, "if (!D->bDecoyRepChecked && Now() - D->DecoyBornAt >= 0.3f) { D->bDecoyRepChecked = true; CompareDecoyRep(D, Of); }", [
    "if ((RTune & 16) != 0) { DecoyAct(D, Of, GetWorld()->GetDeltaSeconds()); }   // 🔴 docs/78 §5z-15: 真似る・自律で撃つ",
])
FN = '''// 🔴 docs/78 §5z-15・§5z-16（ビット 16）: 分身の動きと射撃。全部サーバーの決め（配る物は前と同じ = 姿と「撃った」の出来事だけ = 敵から見て本物と同じ）
//    動き = 本体の入力を写す（スロットル・ブレーキ・ブースト）+ 舵 = 本体の向きの変わる速さ + 分身ごとの偏り
//    撃つ = 自チームに見えている敵（味方だけの器 Spotted = 地図に出ている敵と同じ）のうち、この分身から見通しが通り射程の内でいちばん近い機体を自分で狙う。
//         🔴 見えていない敵は狙わない = 分身の向きで隠れた敵の位置を教えない。乱数は使わない（揺れ = 時刻と機体の番号の波）
void UXGearCCRules::DecoyAct(AXGearCCPawn* D, AXGearCCPawn* Of, float Dt)
{
	if (!D || !Of || !D->Move || !Of->Move || D->bDead) { return; }
	const float Thr = (FMath::Abs(Of->Move->Throttle) > 0.05f) ? Of->Move->Throttle : ((Of->Move->FwdSpeedMps > 1.f) ? 0.4f : 0.f);
	D->SetDrive(Thr, FMath::Clamp(Of->Move->YawRateDeg / Tune::CloneYawRefDps + D->DecoySteer, -1.f, 1.f), Of->Move->bBrake, Of->Move->bBoost);
	const int32 WI = FMath::Clamp(Of->RoleIdx, 0, RoleCount() - 1);
	const FWeapon& W = XGearCCCfg::WeaponOf(WI, RTune);
	D->DecoyPickT -= Dt;
	if (D->DecoyPickT <= 0.f)
	{
		D->DecoyPickT = Tune::ClonePickSec;
		AXGearCCPawn* Best = nullptr;
		float BestD = W.RangeM * 100.f;
		if (const AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(Of->Team, 0, 1)].Get())
		{
			for (const TObjectPtr<AXGearCCPawn>& Cp : Ts->Spotted)
			{
				AXGearCCPawn* C = Cp.Get();
				if (!C || C->bDead || C->IsActorBeingDestroyed() || !CanHarm(Of, C)) { continue; }
				const float Dd = float(FVector::Dist(EyeOf(C), EyeOf(D)));
				if (Dd >= BestD || !HasLos(GetWorld(), D, C)) { continue; }
				Best = C; BestD = Dd;
			}
		}
		if (Best != D->DecoyTarget.Get()) { D->DecoyTarget = Best; D->DecoySeenT = 0.f; if (Best) { ++TuneCloneTargets; } }
	}
	AXGearCCPawn* Tg = D->DecoyTarget.Get();
	if (!Tg || Tg->bDead || Tg->IsActorBeingDestroyed())
	{
		D->DecoyTarget = nullptr;
		D->DecoyFireCredit = FMath::Min(D->DecoyFireCredit + Dt, W.Interval);
		return;
	}
	D->DecoySeenT += Dt;
	const FVector From = EyeOf(D);
	const float Dist0 = float(FVector::Dist(EyeOf(Tg), From));
	const FVector Vel = Tg->Move ? FVector(Tg->Move->Velocity) : FVector::ZeroVector;
	const FVector Aim = EyeOf(Tg) + Vel * (Dist0 / FMath::Max(W.SpeedMps * 100.f, 1.f) * Tune::CloneLeadK);
	FRotator Want = (Aim - From).Rotation();
	const float Ph = Now() * 2.3f + float(D->GetUniqueID() % 97);
	Want.Yaw += Tune::CloneAimNoiseDeg * FMath::Sin(Ph);
	Want.Pitch += 0.5f * Tune::CloneAimNoiseDeg * FMath::Sin(Ph * 1.37f);
	D->DecoyAimYaw = FMath::FixedTurn(D->DecoyAimYaw, float(Want.Yaw), Tune::CloneAimDps * Dt);
	D->DecoyAimPitch = FMath::FInterpConstantTo(D->DecoyAimPitch, float(Want.Pitch), Dt, Tune::CloneAimDps);
	const float Off = FMath::Abs(FRotator::NormalizeAxis(float(Want.Yaw) - D->DecoyAimYaw));
	const float Tol = FMath::Max(2.5f, FMath::RadiansToDegrees(FMath::Atan(220.f / FMath::Max(Dist0, 1.f))) + Tune::CloneAimNoiseDeg);
	const bool bCanFire = D->DecoySeenT >= Tune::CloneSeeSec && Off <= Tol && Dist0 <= W.RangeM * 100.f && !D->InOwnBaseZone();
	D->DecoyFireCredit = bCanFire ? (D->DecoyFireCredit + Dt) : FMath::Min(D->DecoyFireCredit + Dt, W.Interval);
	if (!bCanFire || D->DecoyFireCredit < W.Interval) { return; }
	D->DecoyFireCredit -= W.Interval;
	const FRotator Bd(D->DecoyAimPitch, D->DecoyAimYaw, 0.f);
	const FVector Od = D->MuzzleWorld(Bd.Vector());
	if (D->MuzzleBlocked(Od)) { return; }
	const float K = D->bDecoyUlt ? XGearCCCfg::AltP(TEXT("CloneUltShotK"), Tune::CloneUltShotK) : XGearCCCfg::AltP(TEXT("CloneShotK"), Alt::CloneShotK);
	D->LastFireT = Now();
	for (int32 i = 0; i < W.Count; ++i)
	{
		FProj Pr;
		Pr.Owner = Of;
		Pr.Team = Of->Team;
		Pr.Weapon = WI;
		Pr.Pos = Od;
		Pr.Dir = PelletDir(W, i, Bd);
		Pr.Dir0 = Pr.Dir;
		Pr.DmgK = K;
		Pr.bNoRewind = true;
		Projs.Add(Pr);
		++CloneShots; ++TuneCloneAutoShots;
	}
	D->MultiFire(Od, Bd.Vector(), uint8(WI));
}

'''
s = rep(s, "void UXGearCCRules::TickDecoys()" + NL, FN + "void UXGearCCRules::TickDecoys()" + NL)
s = ins_after(s, "[CC-TUNE] %s: 衛星攻撃 使った %d", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] %s: 分身 自律で撃った %lld 粒・的を持った %d 回 ｜ 奥の手の間に本体の射撃を止めた回り %d\"), Why, TuneCloneAutoShots, TuneCloneTargets, TuneMirageNoFireTicks);",
])
save("XGearCCSkills.cpp", s)

# ---- Combat.cpp ----
s = load("XGearCCCombat.cpp")
s = sub_line(s, "const bool bCan = P->Move->bFire && !P->Move->bStun && !P->InOwnBaseZone();", "const bool bCan = P->Move->bFire && !P->Move->bStun && !P->InOwnBaseZone();",
             "const bool bMirNoFire = (RTune & 16) != 0 && P->RoleIdx == 4 && !P->bIsDecoy && Now() < P->Sk.MirageCloakUntil;   /* 🔴 docs/78 §5z-15: 奥の手の間 本体は主射撃を撃てない（E は使える） */ if (bMirNoFire && P->Move->bFire) { ++TuneMirageNoFireTicks; } const bool bCan = P->Move->bFire && !P->Move->bStun && !P->InOwnBaseZone() && !bMirNoFire;")
s = ins_after(s, "if (!D || D->DecoyOf.Get() != P || D->IsActorBeingDestroyed() || D->bDead || !D->Move) { continue; }", [
    "if ((RTune & 16) != 0 && D->DecoyTarget.IsValid()) { continue; }   // 🔴 docs/78 §5z-15: 自分の的を持つ分身は自分で撃つ（本体に合わせて撃つのは的が無い分身だけ）",
])
s = sub_line(s, "Pr.DmgK = K;", "Pr.DmgK = K;", "Pr.DmgK = ((RTune & 16) != 0 && D->bDecoyUlt) ? XGearCCCfg::AltP(TEXT(\"CloneUltShotK\"), Tune::CloneUltShotK) : K;   // 🔴 docs/78 §5z-15: 奥の手の分身 × 0.6")
save("XGearCCCombat.cpp", s)

# ---- Pawn.cpp（手元の見せ弾）----
s = load("XGearCCPawn.cpp")
s = sub_line(s, "const bool bCanFire = Move->bFire && !Move->bStun && !InOwnBaseZone();", "const bool bCanFire = Move->bFire && !Move->bStun && !InOwnBaseZone();",
             "const bool bMirNoFire = (RoleIdx == 4) && (XGearCCCfg::TuneOf(GetWorld()) & 16) != 0 && (AltBits & 1) != 0 && NetSkill.AltOn == 0;   /* 🔴 docs/78 §5z-15: 奥の手の間（透明・右クリックは効いていない）= 手元でも撃たない（サーバーと同じ） */ const bool bCanFire = Move->bFire && !Move->bStun && !InOwnBaseZone() && !bMirNoFire;")
save("XGearCCPawn.cpp", s)

# ---- HUD: 照準の下に「撃てない」の短い棒（仮）----
s = load("XGearCCHUD.cpp")
s = ins_before(s, "// ---- 照準の周り: 被弾の向き（持ち主だけの HitFrom・1 秒）----", [
    "// 🔴 docs/78 §5z-15（仮の見え）: ジャマーの奥の手の間 = 主射撃を撃てない = 照準の下に短い棒 2 本",
    "if (Me && Me->RoleIdx == 4 && !Me->bDead && (XGearCCCfg::TuneOf(GetWorld()) & 16) != 0 && (Me->AltBits & 1) != 0 && Me->NetSkill.AltOn == 0)",
    "{",
    TAB + "const float Cw = float(Canvas->SizeX), Ch = float(Canvas->SizeY);",
    TAB + "const FLinearColor Cn(1.f, 0.66f, 0.90f, 0.85f);",
    TAB + "DrawRect(Cn, Cw * 0.5f - Ch * 0.022f, Ch * 0.5f + Ch * 0.030f, Ch * 0.016f, Ch * 0.004f);",
    TAB + "DrawRect(Cn, Cw * 0.5f + Ch * 0.006f, Ch * 0.5f + Ch * 0.030f, Ch * 0.016f, Ch * 0.004f);",
    "}",
])
save("XGearCCHUD.cpp", s)

# ---- 台本 31 の線の直し・台本 32 ----
s = load("XGearCCRules.cpp")
s = rep(s, "const bool b = TuneBarrageCasts == 1 && O->Sk.Ult < 30.f && Ns == Tune::BarrageN", "const bool b = TuneBarrageCasts == 1 && O->Sk.Ult < 60.f && Ns == Tune::BarrageN")
T32 = r'''	if (GXGearCCRuleTest == 32 && InPlay())
	{
		// 台本 32（docs/78 §5z-15・ジャマーの分身）: J = ジャマーの bot・E1 = 相手（20 m 先・止まったまま）
		AXGearCCPawn* J = nullptr; AXGearCCPawn* E1 = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 4 && P->Move) { J = P; break; } } }
		if (J) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != J->Team && P->Move && P->RoleIdx == 1) { E1 = P; break; } } } }
		if (J && !E1) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != J->Team && P->Move) { E1 = P; break; } } } }
		if (!J || !E1)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 32: ジャマーの bot と相手がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressQ = -1.f, PressF = -1.f, Hp0 = 0.f, LastFire0 = 0.f, VDecoyRun = 0.f, VDecoyStop = 0.f; static int64 Auto0 = 0; static int32 NoFire0 = 0, Mir0 = 0;
		J->Move->bSkillQ = (PressQ >= 0.f && T >= PressQ && T < PressQ + 0.15f);
		J->Move->bSkillF = (PressF >= 0.f && T >= PressF && T < PressF + 0.15f);
		J->Move->bSkillE = false; J->Move->bSkillAlt = false;
		E1->SetDrive(0.f, 0.f, true);
		E1->HP = FMath::Max(E1->HP, 600.f);   // 台本の間に倒れないように（分身の弾の当たりは受けた量で数える）
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		auto DecoySpeed = [&]() { float V = 0.f; int32 N = 0; for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && Dw->DecoyOf.Get() == J && Dw->Move) { V += FMath::Abs(Dw->Move->FwdSpeedMps); ++N; } } return N ? V / float(N) : -1.f; };
		auto NDecoy = [&]() { int32 N = 0; for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && Dw->DecoyOf.Get() == J) { ++N; } } return N; };
		const bool bFireHeld = (TestStep >= 5 && TestStep <= 7);
		J->Move->bFire = bFireHeld;
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			J->PlaceAt(FVector2D(95.f, 0.f), 0.f); E1->PlaceAt(FVector2D(116.f, 0.f), 180.f);
			J->SetDrive(0.f, 0.f, true);
			J->Sk.CloneReadyAt = 0.f; PressQ = T + 1.0f;   // 1 秒待つ = 相手が「見えている敵」の器に入る（0.25 秒ごと）
			Hp0 = E1->HP; Auto0 = TuneCloneAutoShots;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32: 置いた（ジャマー %s 盤面 95, 0・相手 %s〔役 %d〕21 m 先）・ビット %d"), T, *J->GetName(), *E1->GetName(), E1->RoleIdx, RTune);
		}
		else if (TestStep == 1)
		{
			// 4.2〜5.6 秒: 本体は前へ → 分身も進む / 5.6〜7.4 秒: 本体はブレーキ → 分身も止まる（本体は一度も撃たない）
			if (T >= 4.3f && T < 5.6f) { J->SetDrive(1.f, 0.f, false); VDecoyRun = FMath::Max(VDecoyRun, DecoySpeed()); }
			else { J->SetDrive(0.f, 0.f, true); }
			if (T >= 7.4f) { ++TestStep; VDecoyStop = DecoySpeed(); }
		}
		else if (TestStep == 2 && T >= 9.5f)
		{
			++TestStep;
			const int64 dA = TuneCloneAutoShots - Auto0;
			const bool b = dA > 0 && (Hp0 - E1->HP) > 0.f && VDecoyRun > 4.f && VDecoyStop >= 0.f && VDecoyStop < 3.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ① Q の分身（本体は撃っていない）: 自律で撃った %lld 粒・相手が受けた %.0f ｜ 真似る: 本体が進む間の分身の速さ %.1f m/s・本体が止まった後 %.1f m/s（−1 = 分身がもう居ない）%s"), T, dA, Hp0 - E1->HP, VDecoyRun, VDecoyStop, Ok(b));
		}
		else if (TestStep == 3 && T >= 14.5f)
		{
			// Q の分身（6 秒）が消えた後に奥の手
			++TestStep;
			J->PlaceAt(FVector2D(95.f, 0.f), 0.f); J->SetDrive(0.f, 0.f, true);
			J->Sk.Ult = 100.f; PressF = T + 0.3f;
			Hp0 = E1->HP; Auto0 = TuneCloneAutoShots; NoFire0 = TuneMirageNoFireTicks; Mir0 = MirageCasts;
		}
		else if (TestStep == 4 && T >= 15.3f)
		{
			++TestStep;
			LastFire0 = J->LastFireT;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ② の用意: ミラージュ +%d・分身 %d 体・ここから本体は射撃を押し続ける"), T, MirageCasts - Mir0, NDecoy());
		}
		else if (TestStep == 5 && T >= 19.5f)
		{
			++TestStep;
			const int64 dA = TuneCloneAutoShots - Auto0;
			const bool b = (MirageCasts - Mir0) == 1 && J->LastFireT == LastFire0 && (TuneMirageNoFireTicks - NoFire0) > 0 && dA > 0 && (Hp0 - E1->HP) > 0.f && (J->AltBits & 1) != 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ② 奥の手の間: 本体が撃った %d（0 = 撃てない）・射撃を止めた回り +%d・本体は透明のまま %d ｜ 分身が自律で撃った %lld 粒・相手が受けた %.0f %s"), T,
			       (J->LastFireT == LastFire0) ? 0 : 1, TuneMirageNoFireTicks - NoFire0, int32(J->AltBits & 1), dA, Hp0 - E1->HP, Ok(b));
		}
		else if (TestStep == 6 && T >= 23.0f)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ③ 奥の手が終わった後（射撃は押したまま）: 本体が撃った %d（1 = 撃てる）・透明 %d %s"), T, (J->LastFireT > LastFire0) ? 1 : 0, int32(J->AltBits & 1), Ok(J->LastFireT > LastFire0 && (J->AltBits & 1) == 0));
		}
		return true;
	}
'''
s = rep(s, "	return false;" + NL + "}" + NL + NL + "void UXGearCCRules::TickTest()", T32 + "	return false;" + NL + "}" + NL + NL + "void UXGearCCRules::TickTest()")
save("XGearCCRules.cpp", s)
commit()
