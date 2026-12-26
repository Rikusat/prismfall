// XGearCCSkillsRi — RI1 段 2（DESIGN_ri1.md §14・§14.14 = 設計の監査の受け方）: 技 3 つ。🔴 サーバーだけ。
//   口 xgear.CCRi（規則が毎回り読み、GameState::RuleRi へ写す）: 1 オーバードライブ（アサルトの E）/ 2 回復の弾（サポートの Q・CCTune の 32 = Q が空いている時）/ 4 スローフィールド（ディフェンダーの F）
//   口 0 = このファイルの関数は呼ばれない（前の技のまま = 同じ種の試合が基準と文字まで同じ）。
//   書くのは規則だけ（N-1）: HP は ApplyDamage / Heal の口・旗は StatusBits・持ち主の計器は NetSkill・区画は GS->Fields。
//   運動の 2 欄（StakeSlowClk・StakeSlowPct）は運動の刻みが書く（床の上に居るかは刻みの時計で XGearCCStake::OnField = 両側で同じ）。
#include "XGearCCRules.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearCCCfg.h"
#include "XGearCCNet.h"
#include "XGearCCStake.h"
#include "XGearCCWall.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "CollisionQueryParams.h"
#include "Components/PrimitiveComponent.h"

using namespace XGearCC;

namespace
{
	// スキルの当たりの知らせ（xgear.CCSkillHitMsg = XGearCCSkills.cpp の口と同じ物を読む）
	bool RiHitMsg()
	{
		static IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCSkillHitMsg"));
		return !V || V->GetInt() != 0;
	}
	FVector RiAimDir(const AXGearCCPawn* P) { return FRotator(P->Move->SkAimPitchDeg, P->Move->SkAimYawDeg, 0.f).Vector(); }   // 刻みの中で留めた向き（XGearCCSkills.cpp の AimDirOf と同じ）
	FVector RiEye(const AXGearCCPawn* P) { return P->GetActorLocation() + FVector(0.f, 0.f, 60.f); }
	float RiAngleDeg(const FVector& Dir, const FVector& To)
	{
		return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Dir.GetSafeNormal(), To.GetSafeNormal()), -1.f, 1.f)));
	}
	XGearCCStake::FField RiStakeOf(const FXGearCCField& Fd)
	{
		XGearCCStake::FField F;
		F.Pos = FVector(Fd.Pos); F.Rm = Fd.R; F.StartTime = Fd.StartTime; F.EndTime = Fd.EndTime;
		return F;
	}
}

// 🔴 RI1 段 2b の計器（読むだけ）: オーバードライブ 1 回ごとに 2 行 = 効き目の終わり / 過熱の終わり。弾 = FireFrom を呼んだ数・押していた = 撃てる条件（左クリック・麻痺でない・拠点の外）が続いた秒
static FORCENOINLINE void OdWitness(AXGearCCPawn* P, float Tn, float Dt, bool bCan, int32 NShot, float T)
{
	FXGearCCSkillState& K = P->Sk;
	if (K.OdUntil != K.OdwUntil)
	{
		K.OdwUntil = K.OdUntil;
		const float S0 = K.OdUntil - Ri::OdSec;
		K.OdwPre = 0;
		for (int32 i = 0; i < FMath::Min(K.OdwShotN, 16); ++i) { if (K.OdwShotT[i] >= S0 - 1.f && K.OdwShotT[i] < S0) { ++K.OdwPre; } }
		K.OdwPreHold = FMath::Min(K.OdwHoldT, 1.f);
		K.OdwN[0] = K.OdwN[1] = 0; K.OdwHold[0] = K.OdwHold[1] = 0.f;
		K.OdwPh = (Tn < K.HeatUntil) ? 1 : 0;
	}
	K.OdwHoldT = bCan ? K.OdwHoldT + Dt : 0.f;
	for (int32 i = 0; i < NShot; ++i) { K.OdwShotT[K.OdwShotN % 16] = Tn; ++K.OdwShotN; }
	if (K.OdwPh == 0) { return; }
	if (K.OdwPh == 1 && Tn >= K.OdUntil)
	{
		K.OdwPh = 2;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f オーバードライブの弾 %s: 押す前の 1 秒 %d 発（撃ち続けていた %.2f 秒）→ 効き目の %.2f 秒に %d 発 = %.2f /秒（撃っていた %.2f 秒）｜ 前の技: 防御崩しの残り %.2f 秒・旗 16 %d"),
		       T, *P->GetName(), K.OdwPre, K.OdwPreHold, Ri::OdSec, K.OdwN[0], (K.OdwHold[0] > 0.01f) ? float(K.OdwN[0]) / K.OdwHold[0] : 0.f, K.OdwHold[0], FMath::Max(K.BreakBuffUntil - Tn, 0.f), (P->StatusBits & 16) ? 1 : 0);
	}
	if (K.OdwPh == 2 && Tn >= K.HeatUntil)
	{
		K.OdwPh = 0;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f 過熱の弾 %s: %.2f 秒に %d 発（左クリックを押していた %.2f 秒）・次に使えるまで あと %.2f 秒（押してから %.0f 秒）"),
		       T, *P->GetName(), Ri::HeatSec, K.OdwN[1], K.OdwHold[1], K.OdReadyAt - Tn, Ri::OdCdSec);
		return;
	}
	const int32 I = K.OdwPh - 1;
	K.OdwN[I] += NShot;
	if (bCan) { K.OdwHold[I] += Dt; }
}

// ---- 1. オーバードライブ（アサルトの E）: 4 秒・主射撃の間隔 ÷ 1.5・切れた後 1.5 秒は主射撃だけ撃てない・再使用 14 秒（押した時から）----
void UXGearCCRules::TickOverdrive(AXGearCCPawn* P, bool bCan, uint8 Edge)
{
	if ((Edge & 2) == 0) { return; }
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	if (!bCan)
	{
		++RiOdRejects;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f オーバードライブ %s → 使えない（封印・麻痺・倒れている）"), T, *P->GetName());
		return;
	}
	if (Now() < K.OdReadyAt)
	{
		++RiOdRejects;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f オーバードライブ %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.OdReadyAt - Now());
		return;
	}
	K.OdUntil = Now() + Ri::OdSec;
	K.HeatUntil = K.OdUntil + Ri::HeatSec;
	K.OdReadyAt = Now() + Ri::OdCdSec;
	++RiOdStarts;
	P->NetSkill.UseE += 1;   // 使った（手元の音）
	UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f オーバードライブ %s（%.0f 秒・間隔 ÷ %.1f・過熱 %.1f 秒・再使用 %.0f 秒）"), T, *P->GetName(), Ri::OdSec, Ri::OdFireK, Ri::HeatSec, Ri::OdCdSec);
}

// 口 1 のアサルトの撃つ間隔（TickCombat の別の枝 = 前の式は 1 字も変えない）。数え方は前と同じ（押している間は余りを持ち越す・離している間は 1 発ぶんまで溜める）
void UXGearCCRules::TickOdFire(AXGearCCPawn* P, float Dt, bool bCan, const FWeapon& Wp)
{
	FXGearCCSkillState& K = P->Sk;
	const float Tn = Now();
	const bool bOd = Tn < K.OdUntil;
	const bool bHeat = !bOd && Tn < K.HeatUntil;
	const float Iv = bOd ? Wp.Interval / Ri::OdFireK : Wp.Interval;
	const bool bFire = bCan && !bHeat;
	if (bCan && bHeat) { RiHeatBlockSec += double(Dt); }   // 押していたのに過熱で撃てなかった秒
	P->FireCredit = bFire ? (P->FireCredit + Dt) : FMath::Min(P->FireCredit + Dt, Iv);
	int32 NShotW = 0;
	for (int32 Guard = 0; bFire && P->FireCredit >= Iv && Guard < 4; ++Guard)
	{
		P->FireCredit -= Iv;
		FireFrom(P);
		++NShotW;
		if (bOd) { RiOdShots += 1.0; }
	}
	OdWitness(P, Tn, Dt, bCan, NShotW, MatchT());   // 🔴 RI1 段 2b の計器
}

// ---- 2. 回復の弾（サポートの Q）----
// 照準から 15° の内でいちばん照準に近い味方（60 m の内・見通しは見ない = 壁越し可・分身・自分・倒れた味方は除く）
AXGearCCPawn* UXGearCCRules::PickHealLock(AXGearCCPawn* P) const
{
	UWorld* W = GetWorld();
	if (!W || !P || !P->Move) { return nullptr; }
	const FVector Dir = RiAimDir(P), Eye = RiEye(P);
	AXGearCCPawn* Best = nullptr;
	float BestAng = Ri::HealConeDeg;
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* T = *It;
		if (T == P || T->bDead || T->bIsDecoy || T->Team != P->Team || T->MaxHP <= 0.f) { continue; }
		const FVector To = RiEye(T) - Eye;
		if (To.Size() > Ri::HealRangeM * 100.f) { continue; }
		const float A = RiAngleDeg(Dir, To);
		if (A <= BestAng) { BestAng = A; Best = T; }
	}
	return Best;
}

// Q を押している間 = 毎回りロックを選び直す（持ち主だけの NetSkill.QLock へ）/ 離した刻み（SkillEdge の 16）= 前の回りまでに持っていたロックで撃つ（選び直さない）
//   🔴 「押している」= 運動の刻みが最後に使った押し（bPrevSkQ）= 押した・離した瞬間の印（SkillEdge）と同じ刻みの数。フレームの生の bSkillQ で見ない
//      （規則の前にキーを書く台本では、生の値が 1 フレーム先に変わる = 離した印が届く前にロックが消えて、離しても撃たなかった = 台本 71 を書く時に見つけた）
//   押した印と離した印が同じ回りに来た（押してすぐ離した）= 前の回りのロックが無い = 出ない・再使用も始まらない（§14.14 問い 5-8）
void UXGearCCRules::TickHealShot(AXGearCCPawn* P, bool bCan, uint8 Edge)
{
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	const bool bHeld = P->Move->bPrevSkQ;   // 刻みの側の押し（SkillEdge と同じ刻みの数）
	if ((Edge & 1) != 0 && (!bCan || Now() < K.HealReadyAt))
	{
		++RiHealRejects;
		if (!bCan) { UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f 回復の弾 %s → 使えない（封印・麻痺・倒れている）"), T, *P->GetName()); }
		else { UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f 回復の弾 %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.HealReadyAt - Now()); }
	}
	if ((Edge & 16) != 0)
	{
		AXGearCCPawn* L = K.QLock.Get();   // 前の回りまでのロック（この回りで選び直さない）
		K.QLock = nullptr;
		if (!bCan || Now() < K.HealReadyAt)
		{
			if (L) { UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f 回復の弾 %s → 離した時に使えない（封印・麻痺・倒れている）= 出ない（再使用も始まらない）"), T, *P->GetName()); }
			return;   // 押した時に退けた（ログ済み）・押している間に封印された
		}
		if (!L || L->bDead || L->bIsDecoy)
		{
			++RiHealNoLock;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f 回復の弾 %s → ロック無し = 出ない（再使用も始まらない）"), T, *P->GetName());
			return;
		}
		const float DistCm = float(FVector::Dist(P->GetActorLocation(), L->GetActorLocation()));
		const float Mps = FMath::Max(XGearCCCfg::AltP(TEXT("RiHealMps"), Ri::HealMps), 1.f);   // 【始】
		const float Dur = FMath::Clamp(DistCm / (Mps * 100.f), Ri::HealMinSec, Ri::HealMaxSec);
		FXGearCCRiHealShot S;
		S.From = P; S.To = L; S.T0 = Now(); S.Dur = Dur;
		RiHealShots.Add(S);
		P->HealTo = L;
		P->HealT0 = S.T0;
		P->HealDur = Dur;
		P->HealSeq = uint8(P->HealSeq + 1);
		K.HealReadyAt = Now() + Ri::HealCdSec;
		P->NetSkill.UseQ += 1;   // 使った（手元の音）
		++RiHealFired;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f 回復の弾 %s → %s（%.1f m・飛ぶ %.2f 秒・届く t=%.2f）"), T, *P->GetName(), *L->GetName(), DistCm / 100.f, Dur, T + Dur);
		return;
	}
	if (bCan && !P->bDead && Now() >= K.HealReadyAt && bHeld) { K.QLock = PickHealLock(P); }
	else if (K.QLock.IsValid()) { K.QLock = nullptr; }   // 押していない・使えない・再使用中 = ロックを持たない
}

// 飛んでいる回復の弾（規則の一覧 = 撃った人の生死・役と関係なく届く）。届く時刻 = 撃った時刻 + 飛ぶ秒（全員の画面と同じ数）
void UXGearCCRules::TickHealShots()
{
	for (int32 i = 0; i < RiHealShots.Num(); )
	{
		const FXGearCCRiHealShot S = RiHealShots[i];
		AXGearCCPawn* To = S.To.Get();
		if (!To || !IsValid(To) || To->IsActorBeingDestroyed() || To->bDead)
		{
			++RiHealLost;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f 回復の弾が消えた（届く前に相手が倒れた・回復 0・再使用は戻らない）"), MatchT());
			RiHealShots.RemoveAt(i);
			continue;
		}
		if (Now() < S.T0 + S.Dur) { ++i; continue; }
		AXGearCCPawn* From = S.From.Get();
		const float Done = Heal(To, Ri::HealAmount, From);
		++RiHealHits;
		RiHealDone += double(Done);
		if (From) { From->HealHitSeq = uint8(From->HealHitSeq + 1); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f 回復の弾が届いた %s（回復 %.0f・飛んだ %.2f 秒）"), MatchT(), *To->GetName(), Done, Now() - S.T0);
		RiHealShots.RemoveAt(i);
	}
}

// ---- 3. スローフィールド（ディフェンダーの F・奥の手）----
void UXGearCCRules::TickSlowFieldF(AXGearCCPawn* P, bool bCan, uint8 Edge)
{
	FXGearCCSkillState& K = P->Sk;
	if (!(bCan && (Edge & 4) != 0 && K.Ult >= 100.f)) { return; }
	const float T = MatchT();
	auto Reject = [&](const TCHAR* Why)
	{
		++RiSlowRejects;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f スローフィールド %s → 出せない（%s・奥の手は減らさない）"), T, *P->GetName(), Why);
	};
	if (P->InOwnBaseZone()) { Reject(TEXT("自陣の拠点の区画の中")); return; }
	if (P->Move->bFlying || P->Move->bDropping) { Reject(TEXT("飛んでいる・降下中")); return; }
	for (int32 i = 0; i < GS->Fields.Num(); ++i)
	{
		if (GS->Fields[i].Kind == 8 && FieldOwners.IsValidIndex(i) && FieldOwners[i].Get() == P) { Reject(TEXT("自分の場が残っている")); return; }
	}
	UWorld* W = GetWorld();
	FCollisionObjectQueryParams ObjS;
	ObjS.AddObjectTypesToQuery(ECC_WorldStatic);
	ObjS.AddObjectTypesToQuery(ECC_WorldDynamic);
	const FVector Here = P->GetActorLocation();
	const float DownCm = P->Move->HalfHeightCm + Ri::SlowFloorProbeM * 100.f;
	FHitResult H;
	if (!W->LineTraceSingleByObjectType(H, Here + FVector(0.f, 0.f, 50.f), Here - FVector(0.f, 0.f, DownCm), ObjS, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCRiFloor), false, P)))
	{
		Reject(TEXT("床が無い（下へ 4 m）"));
		return;
	}
	if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { Reject(TEXT("床が動く物（橋・壁・落とし口）")); return; }
	FXGearCCField Fd;
	Fd.Pos = FVector(FMath::RoundToFloat(H.ImpactPoint.X), FMath::RoundToFloat(H.ImpactPoint.Y), FMath::RoundToFloat(H.ImpactPoint.Z));   // 🔴 監査 問い 3 ②: 整数 cm = 配った値（FVector_NetQuantize）と同じ数 = 両側の XGearCCStake::Where が同じ
	Fd.R = Ri::SlowRM;
	Fd.Yaw = float(FMath::RoundToInt(FRotator::ClampAxis(P->GetActorRotation().Yaw)));
	Fd.StartTime = Now();
	Fd.EndTime = Now() + FMath::Max(XGearCCCfg::AltP(TEXT("RiSlowSec"), Ri::SlowSec), 1.5f);        // 【始】
	Fd.Len = FMath::Max(XGearCCCfg::AltP(TEXT("RiSlowHoldSec"), Ri::SlowHoldSec), 0.f);             // 【始】離れた後も遅い秒
	const int32 Pct = FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT("RiSlowPct"), Ri::SlowPct)), 10, 100);   // 【始】
	Fd.AllyPct = uint8(Pct);
	Fd.FoePct = uint8(Pct);
	Fd.Kind = 8;
	Fd.Team = int8(P->Team);
	GS->Fields.Add(Fd);
	FieldOwners.Add(P);
	FieldHP.Add(0.f);
	K.Ult = 0.f;
	P->NetSkill.SlowOwnEnd = Fd.EndTime;   // 本人の除外（機体が運動へ入れる時に、この終わりの時刻の自チームの場を飛ばす = 両側で同じ）
	P->NetSkill.UseF += 1;                 // 使った（手元の音）
	++RiSlowPlaced;
	UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f スローフィールド %s（r %.0f m・%.1f 秒・× %.2f・離れて %.1f 秒・床 %.0f,%.0f,%.0f・向き %.0f）"),
	       T, *P->GetName(), Fd.R, Fd.EndTime - Fd.StartTime, float(Pct) / 100.f, Fd.Len, Fd.Pos.X, Fd.Pos.Y, Fd.Pos.Z, Fd.Yaw);
}

// 区画の種類 8 の周回（サーバーだけ・🔴 段 2b = docs/100 §12.3）: 場の床の上に居る敵の機体（CanHarm を通る物）へ
//   突き出しの瞬間（効き始めの最初の周回）= 全員に 150 を 1 回（印 = 場の側の FieldHP・サーバーだけ・天蓋の種類だけが読む欄 = 種類 8 では「150 を出した」）/ その後 = 毎秒 40（動いていても止まっていても同じ）。後から入った敵は 150 を受けない
void UXGearCCRules::TickStakeField(int32 Index, float Dt)
{
	if (!GS || !GS->Fields.IsValidIndex(Index)) { return; }
	const FXGearCCField Fd = GS->Fields[Index];   // 写し（ApplyDamage の中で配列が動いても読まない）
	const float Tn = Now();
	if (Tn >= Fd.EndTime || Tn - Fd.StartTime < XGearCCStake::EffectSec) { return; }
	AXGearCCPawn* Ow = FieldOwners.IsValidIndex(Index) ? FieldOwners[Index].Get() : nullptr;
	const XGearCCStake::FField F = RiStakeOf(Fd);
	const bool bBurst = FieldHP.IsValidIndex(Index) && FieldHP[Index] <= 0.f;
	if (bBurst) { FieldHP[Index] = 1.f; }
	int32 NBurst = 0;
	const float Dps = FMath::Max(XGearCCCfg::AltP(TEXT("RiSlowDps"), Ri::SlowDps), 0.f);   // 【始】
	auto Flush = [&](AXGearCCPawn* E, bool bForce)
	{
		FXGearCCSkillState& KE = E->Sk;
		if (KE.StakeDmgPend <= 0.f || (!bForce && Tn - KE.StakeMsgAt < Ri::SlowHitMsgSec)) { return; }
		if (AXGearCCPawn* Fm = KE.StakeDmgFrom.Get()) { if (RiHitMsg()) { Fm->ClientHit(E, KE.StakeDmgPend, E->bDead); } }
		KE.StakeDmgPend = 0.f;
		KE.StakeMsgAt = Tn;
	};
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* E = *It;
		if (E->bDead || !E->Move || int32(Fd.Team) == E->Team) { continue; }
		if (Ow ? !CanHarm(Ow, E) : E->InOwnBaseZone()) { continue; }   // 敵対の効果の口（自陣の拠点の区画の中には効かない）
		const XGearCCStake::EAt At = XGearCCStake::Where(F, E->GetActorLocation(), E->Move->HalfHeightCm, E->Move->bFlying || E->Move->bDropping, Tn);
		if (At != XGearCCStake::EAt::On)
		{
			if (At == XGearCCStake::EAt::Air) { RiFieldAirSec += double(Dt); }          // 計器: 円の内だが宙に居て外した（飛行・降下）
			else if (At == XGearCCStake::EAt::Height) { RiFieldHighSec += double(Dt); }  // 計器: 円の内だが床の高さの外（上の階・下の階・坂）
			Flush(E, false);
			continue;
		}
		FXGearCCSkillState& KE = E->Sk;
		if (bBurst)
		{
			KE.StakeBurstAt = Tn;
			SetHitSource(FVector(Fd.Pos));   // 当たりの源 = 場の真ん中
			const float Dm = ApplyDamage(E, Ri::SlowBurstDamage, Ow, TEXT("スローフィールド"));
			++NBurst;
			++RiBurstHits;
			RiBurstDmg += double(Dm);
			if (Ow && Dm > 0.f && RiHitMsg()) { Ow->ClientHit(E, Dm, E->bDead); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f スローフィールドの突き出し %s（%.0f）"), MatchT(), *E->GetName(), Dm);
			if (!IsValid(E) || E->IsActorBeingDestroyed() || E->bDead) { continue; }   // 影分身は割れた・倒れた
		}
		if (Dps <= 0.f) { continue; }
		SetHitSource(FVector(Fd.Pos));
		const float Dm = ApplyDamage(E, Dps * Dt, Ow, TEXT("スローフィールド"));
		++RiDotTicks;
		RiDotDmg += double(Dm);
		if (!IsValid(E) || E->IsActorBeingDestroyed()) { continue; }
		if (Dm > 0.f) { KE.StakeDmgPend += Dm; KE.StakeDmgFrom = Ow; }
		Flush(E, E->bDead);
	}
	if (bBurst) { UE_LOG(LogTemp, Warning, TEXT("[CC-RI] t=%.2f スローフィールドが突き出した（置いて %.2f 秒・床の上の敵 %d 機に 150）"), MatchT(), Tn - Fd.StartTime, NBurst); }
}

// 旗（全員）: 128 = 場の上か、出て 2 秒の内で遅い（その機体の運動の状態から = 分身も自分の運動から同じ式）/ 256 = オーバードライブ中 / 512 = 過熱中。倒れている間は立てない
uint16 UXGearCCRules::RiStatusBits(const AXGearCCPawn* P) const
{
	if (!P || P->bDead) { return 0; }
	const FXGearCCSkillState& K = P->Sk;
	uint16 B = 0;
	if (P->Move && P->Move->StakeSlowShown()) { B |= 128; }   // 🔴 実装の監査の気づき: 効いている時だけ（自陣の拠点の中は運動が遅くならない = 旗も立てない）
	if (Now() < K.OdUntil) { B |= 256; }
	else if (Now() < K.HeatUntil) { B |= 512; }
	return B;
}

// 持ち主の器（変わり目だけ書く）: オーバードライブの終わり・過熱の終わり・ロックの相手・再使用の残り（ReadyE / ReadyQ を口の技で書き直す）
void UXGearCCRules::RiNetSkill(AXGearCCPawn* P)
{
	const FXGearCCSkillState& K = P->Sk;
	if (P->NetSkill.OdUntil != K.OdUntil) { P->NetSkill.OdUntil = K.OdUntil; }
	if (P->NetSkill.HeatUntil != K.HeatUntil) { P->NetSkill.HeatUntil = K.HeatUntil; }
	AXGearCCPawn* L = K.QLock.Get();
	if (P->NetSkill.QLock != L) { P->NetSkill.QLock = L; }
	if (P->RoleIdx == 0 && (RRi & 1) != 0) { P->NetSkill.ReadyE = K.OdReadyAt; }
	if (P->RoleIdx == 2 && (RRi & 2) != 0 && (RTune & 32) != 0) { P->NetSkill.ReadyQ = K.HealReadyAt; }
}

void UXGearCCRules::LogRi(const TCHAR* Why)
{
	UE_LOG(LogTemp, Warning, TEXT("[CC-RI] %s t=%.2f 口 %d ｜ オーバードライブ 使った %d・退けた %d・その間の弾 %.0f・過熱で撃てなかった %.1f 秒 ｜ 回復の弾 撃った %d・届いた %d（回復 %.0f）・消えた %d・ロック無し %d・退けた %d ｜ スローフィールド 置いた %d・出せない %d・突き出し %d 回（%.0f）・毎秒 40 の回り %d（%.0f）・場に乗った %d 回（乗り始め・本物の機体）・遅くなった %d 回・遅かった機体の秒 %.1f（分身 %.1f は別）・円の内だが外した秒 宙 %.1f / 高さ %.1f"),
	       Why, MatchT(), RRi, RiOdStarts, RiOdRejects, RiOdShots, RiHeatBlockSec, RiHealFired, RiHealHits, RiHealDone, RiHealLost, RiHealNoLock, RiHealRejects,
	       RiSlowPlaced, RiSlowRejects, RiBurstHits, RiBurstDmg, RiDotTicks, RiDotDmg, RiStakeTouchN, RiSlowOnN, RiStakeSlowSec, RiStakeSlowSecDecoy, RiFieldAirSec, RiFieldHighSec);
}

// ════ 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 D-4・D-5）: 置く物（区画の種類 9 = ノイズビーコン / 10 = 監視センサー）════
//   Pos = 置いた機体の足元の床（整数 cm）・R = 効きの半径 m・StartTime = 置いた時刻・EndTime = 寿命・Team = 置いた側。連れの並び FieldOwners = 本人・FieldHP = 耐久。
//   1 人 1 つ = 同じ本人の同じ種類が在れば先に消す。置いた本人が倒れても残る。寿命は在る区画の片付け（EndTime）のまま
void UXGearCCRules::RdmPlaceField(AXGearCCPawn* P, int32 Kind, float RM, float LifeSec, float HP, bool bKeepOld)
{
	if (!P || !GS || (Kind != 9 && Kind != 10) || !GetWorld()) { return; }
	const int32 Ix = (Kind == 9) ? 0 : 1;
	if (!bKeepOld)
	{
		for (int32 i = GS->Fields.Num() - 1; i >= 0; --i)
		{
			if (int32(GS->Fields[i].Kind) == Kind && FieldOwners.IsValidIndex(i) && FieldOwners[i].Get() == P) { RemoveField(i); ++RdmDepReplaced[Ix]; }
		}
	}
	const FVector Here = P->GetActorLocation();
	FVector Fl = Here - FVector(0.f, 0.f, P->Move ? P->Move->HalfHeightCm : 60.f);
	FHitResult H;
	if (GetWorld()->LineTraceSingleByChannel(H, Here, Here - FVector(0.f, 0.f, 400.f), ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCRdmFloor), false, P))) { Fl = H.ImpactPoint; }
	FXGearCCField Fd;
	Fd.Pos = FVector(FMath::RoundToFloat(Fl.X), FMath::RoundToFloat(Fl.Y), FMath::RoundToFloat(Fl.Z));
	Fd.R = RM;
	Fd.Yaw = float(FMath::RoundToInt(FRotator::ClampAxis(P->GetActorRotation().Yaw)));
	Fd.StartTime = Now();
	Fd.EndTime = Now() + FMath::Max(LifeSec, 1.f);
	Fd.Kind = uint8(Kind);
	Fd.Team = int8(P->Team);
	GS->Fields.Add(Fd);
	GS->ForceNetUpdate();
	FieldOwners.Add(P);
	FieldHP.Add(HP);
	++RdmDepPlaced[Ix];
	const FVector2D Mp = P->MapXY();
	UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: %s を置いた（盤面 %.1f, %.1f・r %.0f m・%.0f 秒・耐久 %.0f・チーム %d）"), MatchT(), *P->NameTag, Kind == 9 ? TEXT("ノイズビーコン") : TEXT("監視センサー"), Mp.X, Mp.Y, RM, LifeSec, HP, P->Team);
}

void UXGearCCRules::RdmDeployDamage(int32 Index, float Dmg)
{
	if (!GS || !GS->Fields.IsValidIndex(Index) || !FieldHP.IsValidIndex(Index)) { return; }
	const int32 Kind = int32(GS->Fields[Index].Kind);
	if (Kind != 9 && Kind != 10) { return; }
	++RdmDepHits;
	FieldHP[Index] -= Dmg;
	if (FieldHP[Index] <= 0.f)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s が弾で壊れた"), MatchT(), Kind == 9 ? TEXT("ノイズビーコン") : TEXT("監視センサー"));
		++RdmDepBroken[(Kind == 9) ? 0 : 1];
		RemoveField(Index);
	}
}

// ════ 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 D-2・J の 1・2）: 補修キット ════
bool UXGearCCRules::RdmKitSum(const AXGearCCPawn* P, float& OutHp, float& OutMax) const
{
	OutHp = 0.f; OutMax = 0.f;
	if (!P || !GS || !GetWorld()) { return false; }
	const float Tn = Now();
	bool bAny = false;
	for (TActorIterator<AXGearCCWall> It(GetWorld()); It; ++It)
	{
		if (It->KitOwner.Get() == P && !It->IsActorBeingDestroyed() && It->KitSum(Tn, OutHp, OutMax)) { bAny = true; }
	}
	for (int32 i = 0; i < GS->Fields.Num(); ++i)
	{
		const FXGearCCField& Fd = GS->Fields[i];
		if (Fd.Kind != 3 || !FieldOwners.IsValidIndex(i) || FieldOwners[i].Get() != P || !FieldHP.IsValidIndex(i) || Fd.EndTime - Tn < Rdm::KitMinLeftSec) { continue; }
		OutHp += FMath::Max(FieldHP[i], 0.f);
		OutMax += Skill::CanopyHP;
		bAny = true;
	}
	return bAny;
}

float UXGearCCRules::RdmKitApply(AXGearCCPawn* P, float AddSec, float MaxExtSec)
{
	if (!P || !GS || !GetWorld()) { return 0.f; }
	const float Tn = Now();
	float Got = 0.f, Sec = 0.f;
	int32 Nw = 0, Nd = 0;
	for (TActorIterator<AXGearCCWall> It(GetWorld()); It; ++It)
	{
		float Hh = 0.f, Mm = 0.f;
		if (It->KitOwner.Get() != P || It->IsActorBeingDestroyed() || !It->KitSum(Tn, Hh, Mm)) { continue; }
		float Add = 0.f;
		Got += It->ServerKitRepair(AddSec, MaxExtSec, Add);
		Sec += Add; ++Nw;
	}
	for (int32 i = 0; i < GS->Fields.Num(); ++i)
	{
		FXGearCCField& Fd = GS->Fields[i];
		if (Fd.Kind != 3 || !FieldOwners.IsValidIndex(i) || FieldOwners[i].Get() != P || !FieldHP.IsValidIndex(i) || Fd.EndTime - Tn < Rdm::KitMinLeftSec) { continue; }
		Got += FMath::Max(Skill::CanopyHP - FieldHP[i], 0.f);
		FieldHP[i] = Skill::CanopyHP;
		const float Add = FMath::Clamp(MaxExtSec - P->Sk.KitDomeExt, 0.f, AddSec);
		Fd.EndTime += Add;
		P->Sk.KitDomeExt += Add;
		Sec += Add; ++Nd;
	}
	if (Nd > 0) { GS->ForceNetUpdate(); }
	++RdmKitN; RdmKitWalls += Nw; RdmKitDomes += Nd; RdmKitHp += Got; RdmKitSecAdded += Sec;
	UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 補修キットが働いた（壁 %d・天蓋 %d・戻した耐久 %.0f・延ばした秒 %.1f）"), MatchT(), *P->NameTag, Nw, Nd, Got, Sec);
	return Got;
}
