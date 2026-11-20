// XGearCCCombat — 主射撃の弾（完成フェーズ 段 3・docs/89 §3）。UXGearCCRules の弾の部分 = 🔴 サーバーだけ（N-7: 当たりを決めるのはサーバー）。
//   弾は線の当たり（1 回りごとに「前の位置 → 今の位置」を掃く）。機体の箱 = 見た目どおり当たる（docs/89 §13.2）。味方の機体は通り抜ける（誤射なし）。
//   見せ弾（各クライアントの AXGearCCCombatView）は当たりもダメージも持たない。
#include "XGearCCRules.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearCCWall.h"
#include "XGearCCDrone.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

using namespace XGearCC;

void UXGearCCRules::FireFrom(AXGearCCPawn* P)
{
	const int32 WI = FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1);
	const FWeapon& W = Weapons[WI];
	const FRotator Base(P->Move->FirePitchDeg, P->Move->FireYawDeg, 0.f);
	const FVector Origin = P->MuzzleWorld(Base.Vector());
	if (P->MuzzleBlocked(Origin)) { return; }   // 🔴 砲口が壁の向こう = その発は出ない（壁越しに撃てない）
	P->LastFireT = Now();   // 🔴 段 5: 撃ったのは見える出来事（bot の目）
	for (int32 i = 0; i < W.Count; ++i)
	{
		FProj Pr;
		Pr.Owner = P;
		Pr.Team = P->Team;
		Pr.Weapon = WI;
		Pr.Pos = Origin;
		Pr.Dir = PelletDir(W, i, Base);
		Pr.Dir0 = Pr.Dir;
		Projs.Add(Pr);
		++ShotsFired;
	}
	P->MultiFire(Origin, Base.Vector(), uint8(WI));   // 見せ弾（全員・Unreliable）。散り方は表から両側で同じ式（PelletDir）
}

void UXGearCCRules::SplashAt(const FVector& At, const FProj& Pr, AXGearCCPawn* Direct)
{
	const FWeapon& W = Weapons[Pr.Weapon];
	if (W.SplashRM <= 0.f) { return; }
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* T = *It;
		if (T == Direct || T->bDead) { continue; }
		const bool bIn = FVector::Dist(T->GetActorLocation(), At) <= W.SplashRM * 100.f;
		if (bIn && T->Team == Pr.Team) { if (T == Pr.Owner.Get()) { ++FFSplashSelf; } else { ++FFSplashAlly; } }   // 🔴 [CC-FF] 誤射が起きうる場面（爆風の内の味方・撃った本人）
		if (T->Team == Pr.Team && FFTestMode() == 0) { continue; }   // 味方と撃った本人は爆風に入らない（xgear.CCFFTest 1 = 陰性対照で外す）
		if (bIn)
		{
			SetHitSource(At);   // 🔴 監査 段 6 b C-4: 当たりの源 = 爆風の中心
			const float D = ApplyDamage(T, W.Damage * W.SplashK, Pr.Owner.Get(), W.Name);
			if (D > 0.f && Pr.Owner.IsValid()) { Pr.Owner->ClientHit(T, D, T->bDead); }
		}
	}
}

void UXGearCCRules::TickCombat(float Dt)
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	// ---- 撃つ（間隔はサーバーの時計。押している間、表の間隔で）----
	TArray<AActor*> TeamActors[2];
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		TeamActors[FMath::Clamp(P->Team, 0, 1)].Add(P);
		if (P->bDead || !P->Move || P->Move->bFrozen) { P->FireCredit = 0.f; continue; }
		const FWeapon& Wp = Weapons[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];
		// 🔴 監査 D-1: 押している間は余りを持ち越す（前は撃つたびに 0 に切っていた = 間隔がサーバーの回りの倍数に切り上がり 8 /s が 7.45 /s）。離している間は 1 発ぶんまで溜める
		const bool bCan = P->Move->bFire && !P->Move->bStun && !P->InOwnBaseZone();   // 拠点の区画の中からは撃てない（docs/89 §13.4-15・見せ弾と同じ関数）
		P->FireCredit = bCan ? (P->FireCredit + Dt) : FMath::Min(P->FireCredit + Dt, Wp.Interval);
		for (int32 Guard = 0; bCan && P->FireCredit >= Wp.Interval && Guard < 4; ++Guard)
		{
			P->FireCredit -= Wp.Interval;
			FireFrom(P);
		}
	}
	// ---- 飛ばす ----
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
	Obj.AddObjectTypesToQuery(ECC_Pawn);
	for (int32 i = Projs.Num() - 1; i >= 0; --i)
	{
		FProj& Pr = Projs[i];
		const FWeapon& Wp = Weapons[Pr.Weapon];
		if (Wp.HomingDegPerSec > 0.f)
		{
			// 緩い誘導: 発射の向きから HomingConeDeg の内で、いちばん向きの近い敵へ、1 秒に HomingDegPerSec まで曲がる
			float BestCos = FMath::Cos(FMath::DegreesToRadians(Wp.HomingConeDeg));
			FVector Want = FVector::ZeroVector;
			for (AActor* E : TeamActors[1 - FMath::Clamp(Pr.Team, 0, 1)])
			{
				const AXGearCCPawn* T = Cast<AXGearCCPawn>(E);
				if (!T || T->bDead) { continue; }
				const FVector To = (T->GetActorLocation() - Pr.Pos).GetSafeNormal();
				const float C = FVector::DotProduct(To, Pr.Dir0);
				if (C > BestCos) { BestCos = C; Want = To; }
			}
			if (!Want.IsZero())
			{
				const float MaxRad = FMath::DegreesToRadians(Wp.HomingDegPerSec) * Dt;
				const float Ang = FMath::Acos(FMath::Clamp(FVector::DotProduct(Pr.Dir, Want), -1.f, 1.f));
				Pr.Dir = (Ang <= MaxRad) ? Want : FMath::Lerp(Pr.Dir, Want, MaxRad / FMath::Max(Ang, 1e-4f)).GetSafeNormal();
			}
		}
		const float Step = Wp.SpeedMps * 100.f * Dt;
		const FVector A = Pr.Pos, B = Pr.Pos + Pr.Dir * Step;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCProj), false);
		if (FFTestMode() == 0) { Q.AddIgnoredActors(TeamActors[FMath::Clamp(Pr.Team, 0, 1)]); }   // 味方（と自分）は通り抜ける
		else if (Pr.Owner.IsValid()) { Q.AddIgnoredActor(Pr.Owner.Get()); }   // 🔴 誤射の試し（陰性対照）: 味方にも当たる（撃った本人の砲口には当たらない）
		FHitResult Hit;
		bool bGone = false;
		// 🔴 段 4 波 2: 結晶の天蓋（区画の種類 3）= 外から入る敵の弾だけを球の面で止める
		FVector B2 = B;
		int32 CanopyIdx = INDEX_NONE;
		for (int32 f = 0; f < GS->Fields.Num(); ++f)
		{
			const FXGearCCField& Fd = GS->Fields[f];
			if (Fd.Kind != 3 || int32(Fd.Team) == Pr.Team) { continue; }
			const FVector Cc(Fd.Pos);
			const float Rc = Fd.R * 100.f;
			const FVector Mv = A - Cc, Dv = B2 - A;
			const float Cq = float(Mv.SizeSquared()) - Rc * Rc;
			if (Cq <= 0.f) { continue; }   // 中から撃った弾は止めない
			const float Aq = float(Dv.SizeSquared()), Bq = float(FVector::DotProduct(Mv, Dv));
			const float Disc = Bq * Bq - Aq * Cq;
			if (Aq < 1.f || Disc < 0.f) { continue; }
			const float Tq = (-Bq - FMath::Sqrt(Disc)) / Aq;
			if (Tq >= 0.f && Tq <= 1.f) { B2 = A + Dv * Tq; CanopyIdx = f; }
		}
		// 🔴 [CC-FF] 誤射が起きうる場面: この発の道に味方の機体（撃った本人を除く）が居た = 通り抜けた（1 発に 1 回だけ数える）
		if (!Pr.bFFPath)
		{
			for (AActor* Aa : TeamActors[FMath::Clamp(Pr.Team, 0, 1)])
			{
				const AXGearCCPawn* Al = Cast<AXGearCCPawn>(Aa);
				if (!Al || Al == Pr.Owner.Get() || Al->bDead || !Al->Hull) { continue; }
				const FVector Ex = Al->Hull->GetScaledBoxExtent();
				if (FMath::PointDistToSegment(Al->Hull->GetComponentLocation(), A, B2) <= 0.5f * float(Ex.X + Ex.Y)) { Pr.bFFPath = true; ++FFPathAlly; break; }
			}
		}
		if (W->LineTraceSingleByObjectType(Hit, A, B2, Obj, Q))
		{
			AXGearCCPawn* T = Cast<AXGearCCPawn>(Hit.GetActor());
			if (T && !T->bDead)
			{
				const float Dist = Pr.Travel + float(FVector::Dist(A, Hit.ImpactPoint)) / 100.f;
				const float K = (Wp.FalloffFromM > 0.f && Dist > Wp.FalloffFromM) ? FMath::Lerp(1.f, Wp.FalloffK, FMath::Clamp((Dist - Wp.FalloffFromM) / FMath::Max(Wp.RangeM - Wp.FalloffFromM, 0.1f), 0.f, 1.f)) : 1.f;
				// 🔴 段 4 波 3: 終盤の過負荷（オペレーターの主射撃 +40%・相が終盤から後）
				const float OverK = (Pr.Owner.IsValid() && Pr.Owner->RoleIdx == 3 && (GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime)) ? Skill::OverloadK : 1.f;
				SetHitSource(A);   // 🔴 監査 段 6 b C-4: 当たりの源 = 弾の来た所（この刻みの始まりの位置）
				const float D = ApplyDamage(T, Wp.Damage * K * OverK, Pr.Owner.Get(), Wp.Name);
				if (D > 0.f)
				{
					++ShotsHit;
					if (Pr.Owner.IsValid() && Now() < Pr.Owner->Sk.BreakBuffUntil) { T->Sk.ArmorBreakUntil = Now() + Skill::BreakSec; }   // 🔴 段 4 波 4: アーマーブレイクの弾が当たった = 破甲 4 秒
					if (Pr.Owner.IsValid()) { Pr.Owner->ClientHit(T, D, T->bDead); }
				}
			}
			if (AXGearCCDrone* Dr = Cast<AXGearCCDrone>(Hit.GetActor()))
			{
				// 🔴 段 4 波 3: 追尾ドローン（敵の弾だけ削る・HP 150）
				if (int32(Dr->Team) != Pr.Team)
				{
					Dr->HP -= Wp.Damage;
					if (Dr->HP <= 0.f)
					{
						++DronesDown;
						UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 追尾ドローンが落とされた"), MatchT());
						Dr->Destroy();
					}
				}
			}
			if (AXGearCCWall* Wl = Cast<AXGearCCWall>(Hit.GetActor()))
			{
				// 🔴 段 4 波 2: 結晶の壁の節（敵の弾だけ削る・味方の弾は止まるだけ）
				bool bBroke = false;
				const float Dw = Wl->DamageNode(Hit.GetComponent(), Wp.Damage, Pr.Team, bBroke);
				if (Dw > 0.f) { ++WallHits; WallDamage += Dw; }
				if (bBroke) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁の節が割れた（残りの節のビット %d）"), MatchT(), int32(Wl->Mask)); }
			}
			SplashAt(Hit.ImpactPoint, Pr, T);
			bGone = true;
		}
		else if (CanopyIdx != INDEX_NONE)
		{
			++CanopyHits;
			if (FieldHP.IsValidIndex(CanopyIdx))
			{
				FieldHP[CanopyIdx] -= Wp.Damage;
				if (FieldHP[CanopyIdx] <= 0.f)
				{
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の天蓋が割れた"), MatchT());
					RemoveField(CanopyIdx);   // 区画を書くのはスキルのファイルだけ（監査の道具の見張り）
				}
			}
			bGone = true;
		}
		else
		{
			Pr.Pos = B;
			Pr.Travel += Step / 100.f;
			if (Pr.Travel >= Wp.RangeM) { bGone = true; }
			if (InBase(1 - FMath::Clamp(Pr.Team, 0, 1), FVector2D(float(B.X) / 100.f, -float(B.Y) / 100.f))) { bGone = true; }   // 🔴 相手の拠点の区画に入った弾は消える（中に効かない）
		}
		if (bGone) { Projs.RemoveAtSwap(i); }
	}
}
