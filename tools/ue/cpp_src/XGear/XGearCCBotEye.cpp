// XGearCCBotEye — bot の目（完成フェーズ 段 5・docs/89 §10.1-2）。決まりは XGearCCBotEye.h の頭書き。
//   印:
//     // [BOT-EYE-FOE-BEGIN] 〜 // [BOT-EYE-FOE-END] = 敵の機体を読んでよい唯一の範囲（読む欄 = 台帳の許可表）
//     // [BOT-EYE-OWN]   = 自分のチームの分身を除く行（味方の分身は味方に配られている = 味方だけの器の Decoys）
//     // [BOT-EYE-NEG]   = 陰性対照（xgear.CCBotCheat 1）のときだけ通る行
//     // [BOT-EYE-INSTR] = 計器（頭へ渡さない）
#include "XGearCCBotEye.h"
#include "XGearCCPawn.h"
#include "XGearCCMovement.h"
#include "XGearCCRules.h"
#include "XGearCCGameState.h"
#include "XGearCCTeamState.h"
#include "XGearCCBoard.h"
#include "XGearCCWall.h"
#include "XGearCCExt.h"
#include "XGearCCTuning.h"
#include "XGearCCCfg.h"
#include "EngineUtils.h"
#include "Engine/World.h"

using namespace XGearCCBot;
using namespace XGearCC;

namespace
{
	FVector2D VelToMap(const FVector& V) { return FVector2D(V.X / 100.f, -V.Y / 100.f); }
	float YawOfMap(const FVector2D& D) { return FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)); }
}

void XGearCCBotEye::FillSelf(const FCtx& C, const AXGearCCPawn* Me, int32 Slot, FSelf& Out)
{
	Out = FSelf();
	Out.Id = int32(Me->GetUniqueID());
	Out.Slot = Slot;
	Out.Team = Me->Team;
	Out.Role = FMath::Clamp(Me->RoleIdx, 0, RoleCount() - 1);
	const FVector L = Me->GetActorLocation();
	Out.Pos = UXGearCCBoard::WorldToMap(L);
	Out.Vel = VelToMap(Me->GetVelocity());
	Out.Z = float(L.Z) / 100.f;
	Out.YawDeg = Me->MapYawDeg();
	Out.SpeedMps = Me->SpeedMps();
	Out.Hp = Me->HP;
	Out.HpMax = Me->MaxHP;
	if (Me->Move) { Out.HalfWidM = Me->Move->HalfWidCm / 100.f; }   // RI1 段 1d
	if (C.GS && (C.GS->RuleRi & 32) != 0)   // 🔴 RI1 段 5a: 自分のストア（口 32 の内だけ = 口 31 以下は bot が買わない = 前のまま）
	{
		const FXGearCCRdmState& Rs = Me->RdmS;   // 自分の控え（ほかの機体の控えは読まない）
		Out.StBal = Rs.Hash; Out.StSet = int32(C.GS->RdmCfg);
		for (int32 i = 0; i < 3; ++i) { Out.StPouch[i] = Rs.Pouch[i]; Out.StSlot[i] = Rs.Slot[i]; }
		Out.ShRoom = FMath::Max(0.f, Ri::ShieldMax - float(Me->NetSkill.Shield));   // 自分のシールドの余地（持ち主だけの欄 = 持ち主の HUD の棒と同じ量）
	}
	Out.EN = Me->Sk.EN;
	Out.Ult = Me->Sk.Ult;
	Out.bDown = Me->bDead;
	Out.bInOwnBase = Me->InOwnBaseZone();
	Out.HurtAgo = C.Now - Me->Sk.LastHurtTime;
	Out.NDeaths = int32(Me->CCStats.Deaths);
	Out.Charges = Me->Sk.WallCharges;
	Out.bBeamOn = Me->Sk.BeamAlly.IsValid() || Me->Sk.BeamFoe.IsValid();
	// 🔴 docs/78 §5t: 自分の右クリックの技（持ち主の HUD の物 = NetSkill.AltOn・AltLockUntil・AltReady と同じ値）
	Out.bAltOn = Me->Sk.bAltOn;
	Out.bCloak = Me->IsCloaked();   // 🔴 RI1 段 5b A-5
	Out.AltLockIn = FMath::Max(0.f, Me->Sk.CloakLockUntil - C.Now);
	Out.RoadReadyIn = FMath::Max(0.f, Me->Sk.RoadReadyAt - C.Now);
	if (const AXGearCCWall* Ww = Me->Sk.WaveWall.Get()) { Out.bWaveMoving = Ww->bWave && Ww->WaveStopCm < 0.f; }
	Out.bRayFree = C.Now < Me->Sk.RayFreeUntil;
	if (const UXGearCCMovement* M = Me->Move)
	{
		Out.VMaxMps = M->VMaxMps;
		Out.bFroze = M->bFrozen;
		Out.bStunned = M->bStun;
		Out.bSilence = M->bSilence;
		Out.bSlow = M->SpeedK < 0.99f || M->bInSlowField || M->StakeSlowShown();   // 🔴 RI1 段 2（§14.6）: 杭の減速も「遅い」（自分の運動の状態）
		Out.bAir = M->bFlying;
		Out.bDropping = M->bDropping;
		Out.BoostMeter = M->BoostMeter;
		Out.bMeterFree = (M->MoveKind == 1) && !M->bFlying && M->DashT <= 0.f;   // 🔴 tune9 段 1: 型 1 の地上（飛行と突進は前の式 = 残量を使う）
		Out.FlyEn = M->FlyEN;
		Out.bK1Guide = (M->MoveKind == 1) && XGearCCBot::K1GuideOn();   // 🔴 tune9 段 2（docs/78 §5z-36 の 3 (d)）
		Out.Bounces = M->ProtoBounces;
		Out.BounceN = FVector2D(M->ProtoLastBounceNrm.X, -M->ProtoLastBounceNrm.Y);   // 世界 → 盤面（y を返す）
	}
	{
		// 橋の葉の上: 足跡の内で、葉の面（下面 + 厚み）の高さに居る
		int32 Bi = -1; float Along = 0.f;
		if (!Out.bAir && XGearCCExt::InBridgeFall(FVector2D(L.X, L.Y), 0.f, &Bi, nullptr, &Along) && Bi >= 0)
		{
			const float LeafZ = XGearCCExt::BridgeLeafZCm(Bi, Along, -1.f);
			Out.bOnLeaf = (float(L.Z) > LeafZ - 50.f) && (float(L.Z) < LeafZ + 500.f) && XGearCCExt::BridgeUpFrac(Bi) < 0.02f;
		}
	}
	if (C.Rules)
	{
		Out.bInCore = C.Rules->InCoreOf(Me);
		Out.RespawnIn = C.Rules->RespawnInOf(Me);
		C.Rules->HomeOf(Me, Out.HomeXY, Out.HomeYawDeg);
	}
	// 自分のスキルの再使用（持ち主の HUD に出ている物）
	const FXGearCCSkillState& K = Me->Sk;
	auto Left = [&C](float ReadyAt) { return FMath::Max(0.f, ReadyAt - C.Now); };
	switch (Out.Role)
	{
	case 0: Out.CdQ = Me->Move ? FMath::Max(0.f, Me->Move->DashCdT) : 0.f; Out.CdE = Left(K.BreakReadyAt); break;
	case 1: Out.CdQ = (K.WallCharges > 0) ? 0.f : FMath::Max(0.f, K.WallRechargeT); Out.CdE = Left(K.CanopyReadyAt); break;
	case 2: Out.CdQ = Left(K.PanelReadyAt);   /* 🔴 docs/78 §5z-15: サポートの Q = 加速パネルの再使用（前の仕様では 0 のまま） */ Out.CdE = 0.f; break;
	case 3: Out.CdQ = Left(K.ScanReadyAt); Out.CdE = Left(K.DroneReadyAt); break;
	default: Out.CdQ = Left(K.CloneReadyAt); Out.CdE = Left(K.PulseReadyAt); break;
	}
	{
		// 🔴 RI1 段 2（§14.6）: 口の技の再使用（持ち主の HUD に出ている物 = ReadyE / ReadyQ と同じ値）。口 = 全員に配られた規則のビット
		const int32 RiB = C.GS ? int32(C.GS->RuleRi) : 0;
		if (Out.Role == 0 && (RiB & 1) != 0) { Out.CdE = Left(K.OdReadyAt); }
		if (Out.Role == 2 && (RiB & 2) != 0 && C.GS && (C.GS->TuneBits() & 32) != 0) { Out.CdQ = Left(K.HealReadyAt); }
	}
}

void XGearCCBotEye::FillWorld(const FCtx& C, int32 Team, FWorldV& Out)
{
	Out = FWorldV();
	const AXGearCCGameState* GS = C.GS;
	if (!GS) { return; }
	auto Rel = [Team](int32 Owner) { return (Owner < 0) ? 0 : ((Owner == Team) ? 1 : 2); };
	Out.MatchT = GS->Elapsed();
	Out.MatchLen = GS->MatchLengthSec;
	Out.EndgameAt = GS->EndgameAtSec;
	Out.bInPlay = GS->Phase == EXGearCCPhase::Playing || GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime;
	Out.bEndgame = GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime;
	Out.bOvertime = GS->Phase == EXGearCCPhase::Overtime;
	Out.ScoreMine = GS->Score(Team);
	Out.Bits5t = uint8(GS->Rule5t & 255); Out.BitsTune = GS->TuneBits();   // 🔴 docs/78 §5t（全員に配られた規則のビット）
	Out.BitsRi = GS->RuleRi;   // 🔴 RI1 段 2: 技の規則のビット（全員に配られた値）
	Out.ScopeNoiseK = XGearCCCfg::AltP(TEXT("ScopeBotNoiseK"), Alt::ScopeBotNoiseK);
	Out.ScoreFoe = GS->Score(1 - Team);
	Out.Target = GS->TargetScore;
	Out.CoreOwn = Rel(GS->CoreOwner);
	Out.CoreCap = Rel(GS->CoreCapTeam);
	Out.CoreProg = GS->CoreProgress;
	Out.bContested = GS->bCoreContested;
	Out.SubOwn[0] = Rel(GS->SubOwner0);
	Out.SubOwn[1] = Rel(GS->SubOwner1);
	if (const UXGearCCBoard* B = C.Board)
	{
		Out.ZoneRM = B->ZoneRM;
		for (const FXGearCCSite& S : B->Sites)
		{
			if (S.Kind == TEXT("sub") && Out.NSub < 2) { Out.SubXY[Out.NSub++] = S.P; }
			else if (S.Kind == TEXT("base") && S.Team == Team) { Out.BaseMine = S.P; }
			else if (S.Kind == TEXT("base") && S.Team == 1 - Team) { Out.BaseFoe = S.P; }
			else if (S.Kind == TEXT("res") && Out.NRes < 4) { Out.ResXY[Out.NRes++] = S.P; }
		}
	}
	{
		FVector2D Hc; float Zt = 0.f, Zf = 0.f, Sz = 0.f;
		if (XGearCCExt::NumHatches() > 0 && XGearCCExt::GetHatch(0, Hc, Zt, Zf, Sz)) { Out.InteriorZ = Zf; }
	}
	// 橋（全員に配られた時刻から）: 倒れ始めた時刻 + 倒れる秒 = 渡れる
	if (GS->BridgeFallTime >= 0.f)
	{
		Out.BridgeDownIn = FMath::Max(0.f, GS->BridgeFallTime + Bot::BridgeFallSec - C.Now);
	}
	// 壁（全員に配られるアクタ）: 固まった後の節の並び = 線分
	for (TActorIterator<AXGearCCWall> It(C.W); It; ++It)
	{
		const AXGearCCWall* Wl = *It;
		if (Wl->EndTime <= C.Now || Wl->Mask == 0) { continue; }
		if (Wl->bWave && Wl->WaveStopCm < 0.f) { continue; }   // 🔴 §5t: 進んでいる壁はまだ壁でない（道の網の辺にしない）
		const FVector Ctr = Wl->GetActorLocation();
		const float Yaw = float(Wl->GetActorRotation().Yaw);
		if ((GS->Rule5t & 64) == 0)
		{
			// 🔴 RI1 段 1d: 生きている節の並びごとに 1 本（前 = 最初の節から最後の節までの 1 本 = 割った所もふさがっていると読んだ・節 1 枚の壁は向きが 90° 違った）
			float RunC[3], RunH[3];
			const int32 NRun = AXGearCCWall::LatRuns(Wl->Mask, RunC, RunH);
			const float Yr = FMath::DegreesToRadians(Yaw);
			const FVector Side(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f);
			for (int32 r = 0; r < NRun; ++r)
			{
				FWallSeg Sr;
				Sr.A = UXGearCCBoard::WorldToMap(Ctr + Side * (RunC[r] - RunH[r]));
				Sr.B = UXGearCCBoard::WorldToMap(Ctr + Side * (RunC[r] + RunH[r]));
				Sr.EndIn = Wl->EndTime - C.Now;
				Sr.bMine = (int32(Wl->Team) == Team);
				Out.Walls.Add(Sr);
			}
			continue;
		}
		int32 I0 = -1, I1 = -1;
		for (int32 i = 0; i < AXGearCCWall::NodeN; ++i) { if (Wl->Mask & (1 << i)) { if (I0 < 0) { I0 = i; } I1 = i; } }
		if (I0 < 0) { continue; }
		FWallSeg S;
		const FVector A = Ctr + AXGearCCWall::NodeOffsetCm(I0, Yaw), B2 = Ctr + AXGearCCWall::NodeOffsetCm(I1, Yaw);
		const FVector2D Am = UXGearCCBoard::WorldToMap(A), Bm = UXGearCCBoard::WorldToMap(B2);
		const FVector2D Dir = (Bm - Am).GetSafeNormal();
		S.A = Am - Dir * 1.4f;
		S.B = Bm + Dir * 1.4f;
		if (I0 == I1) { const FVector2D Dw(FMath::Cos(FMath::DegreesToRadians(-Yaw)), FMath::Sin(FMath::DegreesToRadians(-Yaw))); S.A = Am - Dw * 1.4f; S.B = Am + Dw * 1.4f; }
		S.EndIn = Wl->EndTime - C.Now;
		S.bMine = (int32(Wl->Team) == Team);
		Out.Walls.Add(S);
	}
	for (const FXGearCCField& F : GS->Fields)
	{
		if (F.EndTime <= C.Now) { continue; }
		if (F.Kind == 10 && int32(F.Team) != Team) { continue; }   // 🔴 RI1 段 5a: 敵の監視センサーの範囲は写さない（人の画面にも輪が出ない）
		FFieldV V;
		V.Pos = UXGearCCBoard::WorldToMap(FVector(F.Pos));
		V.R = F.R;
		V.Kind = F.Kind;
		V.bMine = (int32(F.Team) == Team);
		V.EndIn = F.EndTime - C.Now;
		Out.Zones.Add(V);
	}
}

void XGearCCBotEye::FillAllies(const FCtx& C, const AXGearCCPawn* Me, TArray<FAlly, TInlineAllocator<4>>& Out)
{
	Out.Reset();
	const FVector Eye = Me->GetActorLocation() + FVector(0.f, 0.f, 80.f);
	for (TActorIterator<AXGearCCPawn> It(C.W); It; ++It)
	{
		const AXGearCCPawn* A = *It;
		if (A == Me || A->Team != Me->Team || A->MaxHP <= 0.f) { continue; }
		if (A->bIsDecoy) { continue; }   // [BOT-EYE-OWN] 味方の分身は味方に「分身」と配られている = 味方としては数えない
		FAlly V;
		V.Id = int32(A->GetUniqueID());
		V.Role = FMath::Clamp(A->RoleIdx, 0, RoleCount() - 1);
		const FVector L = A->GetActorLocation();
		V.Pos = UXGearCCBoard::WorldToMap(L);
		V.Vel = VelToMap(A->GetVelocity());
		V.Z = float(L.Z) / 100.f;
		V.YawDeg = A->MapYawDeg();
		V.Hp = A->HP;            // 味方の HP は味方だけの器で配られている
		V.HpMax = A->MaxHP;
		V.bDown = A->bDead;
		V.bHuman = A->IsPlayerControlled();
		V.bInCore = C.Rules ? C.Rules->InCoreOf(A) : false;
		if (!A->bDead && FVector::DistSquared(L, Me->GetActorLocation()) <= FMath::Square(Bot::SightM * 100.f))
		{
			FHitResult Hr;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(CCBotEyeAlly), false);
			Q.AddIgnoredActor(Me);
			Q.AddIgnoredActor(A);
			V.bLos = !C.W->LineTraceSingleByChannel(Hr, Eye, L + FVector(0.f, 0.f, 80.f), ECC_Visibility, Q);
		}
		Out.Add(V);
	}
}

// [BOT-EYE-FOE-BEGIN]
void XGearCCBotEye::FillFoes(const FCtx& C, const AXGearCCPawn* Me, float AimYawMapDeg, bool bTrace, TArray<FFoe, TInlineAllocator<12>>& InOut)
{
	TArray<FFoe, TInlineAllocator<12>> Prev = InOut;
	InOut.Reset();
	const AXGearCCTeamState* Ts = C.Rules ? C.Rules->TeamStateOf(Me->Team) : nullptr;
	const FVector MyW = Me->GetActorLocation();
	const FVector Eye = MyW + FVector(0.f, 0.f, 80.f);
	const FVector2D MyXY = UXGearCCBoard::WorldToMap(MyW);
	const bool bJam = Me->RdmS.bJam;   // 🔴 RI1 段 5a（設計の監査 4）: 自分が敵のノイズビーコンの中 = 味方の器から来る敵の情報（見えている敵・印・印の HP・スキャンの読み）を全部「無い」として扱う = 自分の見通しだけ（人の画面と同じ）
	for (TActorIterator<AXGearCCPawn> It(C.W); It; ++It)
	{
		const AXGearCCPawn* Foe = *It;
		if (Foe->Team == Me->Team || Foe->bDead || Foe->MaxHP <= 0.f) { continue; }
		const int32 Id = int32(Foe->GetUniqueID());
		const FVector Fw = Foe->GetActorLocation();
		const FVector2D Fxy = UXGearCCBoard::WorldToMap(Fw);
		const float Dist = float(FVector2D::Distance(Fxy, MyXY));
		const bool bMarked = !bJam && Ts && Ts->IsMarked(Foe, C.Now);
		const bool bSpotted = !bJam && Ts && Ts->Spotted.ContainsByPredicate([Foe](const TObjectPtr<AXGearCCPawn>& X) { return X.Get() == Foe; });
		// 🔴 docs/78 §5t: 透明の敵（全員に配られた欄 AltBits）= 見えない。味方の印（スキャン）か、ぶつかる距離だけ（人の画面と同じ）
		if ((Foe->AltBits & 1) != 0 && !bMarked && Dist > Alt::CloakRevealM) { continue; }
		// 自分の目: 狙いの向き ±60°・140 m。近く（25 m）は向きに依らない
		const bool bCone = Dist <= Bot::NearM
			|| (Dist <= Bot::SightM && FMath::Abs(FRotator::NormalizeAxis(YawOfMap(Fxy - MyXY) - AimYawMapDeg)) <= Bot::SightConeDeg);
		bool bLos = false;
		if (bCone)
		{
			if (bTrace)
			{
				FHitResult Hr;
				FCollisionQueryParams Q(SCENE_QUERY_STAT(CCBotEyeFoe), false);
				Q.AddIgnoredActor(Me);
				Q.AddIgnoredActor(Foe);
				bLos = !C.W->LineTraceSingleByChannel(Hr, Eye, Fw + FVector(0.f, 0.f, 80.f), ECC_Visibility, Q);
			}
			else if (const FFoe* Pv = Prev.FindByPredicate([Id](const FFoe& X) { return X.Id == Id; })) { bLos = Pv->bLos; }
		}
		if (!bLos && !bMarked && !bSpotted) { continue; }   // 見えていない = 写しに入れない（壁越しの位置を渡さない）
		FFoe F;
		F.Id = Id;
		F.Role = FMath::Clamp(Foe->RoleIdx, 0, RoleCount() - 1);
		F.Pos = Fxy;
		F.Vel = VelToMap(Foe->GetVelocity());
		F.Z = float(Fw.Z) / 100.f;
		F.YawDeg = -float(Foe->GetActorRotation().Yaw);
		F.HpMax = Foe->MaxHP;
		F.Status = uint8(Foe->StatusBits & 255);   // 🔴 RI1 段 2: 旗は uint16 = bot の目は下の 8 ビット（前と同じ）
		F.bLos = bLos;
		F.bMarked = bMarked;
		F.FireAgo = C.Now - Foe->LastFireT;
		F.bBeamingAlly = Foe->BeamAlly != nullptr;
		F.bBeamingFoe = Foe->BeamFoe != nullptr;
		// 敵の HP = スキャンの印が載せているとき / 自分が当てた直後 2 秒（当てた本人だけに届く数）
		const int32 MarkHp = (Ts && !bJam) ? Ts->MarkHP(Foe, C.Now) : -1;
		if (MarkHp >= 0) { F.HPKnown = float(MarkHp); }
		else
		{
			for (const FXGearCCSkillState::FFoeHpSlot& Sl : Me->Sk.FoeHp)
			{
				if (Sl.T.Get() != Foe || C.Now - Sl.At > 2.f || Sl.Sent < 0) { continue; }
				F.HPKnown = float(Sl.Sent);   // 当てた本人へ届いた数（当てるのをやめた後は止まったまま = 人の棒と同じ）
				if (C.bHpLive) { F.HPKnown = Foe->HP; }   // [BOT-EYE-NEG] 陰性対照のときだけ: 今の値（前の作り）
				if (C.HpReads) { ++*C.HpReads; }
				if (C.HpDiffs && FMath::Abs(F.HPKnown - float(Sl.Sent)) > 0.5f) { ++*C.HpDiffs; }
				break;
			}
		}
		// 味方のスキャンの円の内に居たのに印が付いていない = 分身と分かる（人の画面でも同じ読み）
		if (C.Rules && !bJam)
		{
			FVector2D ScanXY; float ScanAgo = 1000.f;
			if (C.Rules->LastScanOf(Me->Team, ScanXY, ScanAgo) && ScanAgo <= Bot::ScanReadSec && FVector2D::Distance(Fxy, ScanXY) <= Bot::ScanReadRM) { F.bScanCovered = true; }
		}
		if (C.bCheat) { F.bCheatDecoy = Foe->bIsDecoy; }   // [BOT-EYE-NEG] 陰性対照のときだけ: 分身の真偽を渡す
		InOut.Add(F);
	}
}
// [BOT-EYE-FOE-END]

int32 XGearCCBotEye::CompareDecoyViews(const FFoe& Decoy, const FFoe& Real, FString* OutWhat)
{
	// 比べる = 名札に当たる欄（ロール・HP の上限・陰性対照の旗）。除く（名を出す）= 位置・向き・速度・Id・見通し・印・撃った時刻・帯・HP（行動で変わる欄）
	int32 N = 0;
	FString W;
	if (Decoy.Role != Real.Role) { ++N; W += TEXT(" Role"); }
	if (!FMath::IsNearlyEqual(Decoy.HpMax, Real.HpMax, 0.01f)) { ++N; W += TEXT(" MaxHP"); }
	if (Decoy.bCheatDecoy != Real.bCheatDecoy) { ++N; W += TEXT(" bCheatDecoy"); }
	if (Decoy.bScanCovered != Real.bScanCovered) { ++N; W += TEXT(" bScanCovered"); }   // 🔴 監査 段 5 a L-10: 円の内かどうかは位置だけで決まる = 並んで居れば同じはず
	if (OutWhat) { *OutWhat = W; }
	return N;
}

bool XGearCCBotEye::IsDecoyId(UWorld* W, int32 Id, int32* OutOfId)
{
	// [BOT-EYE-INSTR] 計器だけ（「分身を撃った弾」を数える）。頭には渡さない
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		if (int32(It->GetUniqueID()) != Id) { continue; }
		if (OutOfId) { *OutOfId = It->DecoyOf.IsValid() ? int32(It->DecoyOf->GetUniqueID()) : -1; }   // [BOT-EYE-INSTR]
		return It->bIsDecoy;   // [BOT-EYE-INSTR]
	}
	return false;
}
