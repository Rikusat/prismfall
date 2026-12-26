// XGearCCCombat — 主射撃の弾（完成フェーズ 段 3・docs/89 §3）。UXGearCCRules の弾の部分 = 🔴 サーバーだけ（N-7: 当たりを決めるのはサーバー）。
//   弾は線の当たり（1 回りごとに「前の位置 → 今の位置」を掃く）。機体の箱 = 見た目どおり当たる（docs/89 §13.2）。味方の機体は通り抜ける（誤射なし）。
//   見せ弾（各クライアントの AXGearCCCombatView）は当たりもダメージも持たない。
#include "XGearCCRules.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearCCCfg.h"   // 段 7: 数の調整の倍率
#include "XGearCCBoard.h"   // 段 4 の計器: コアの区域の半径
#include "XGearCCWall.h"
#include "XGearCCDrone.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

using namespace XGearCC;

void UXGearCCRules::FireFrom(AXGearCCPawn* P)
{
	const int32 WI = FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1);
	const FWeapon& W = XGearCCCfg::WeaponOf(WI, RTune);   // 🔴 docs/78 §5z-15: 行はビットで選ぶ（0 = 前の表）
	const FRotator Base(P->Move->FirePitchDeg, P->Move->FireYawDeg, 0.f);
	const FVector Origin = P->MuzzleWorld(Base.Vector());
	if (P->MuzzleBlocked(Origin)) { return; }   // 🔴 砲口が壁の向こう = その発は出ない（壁越しに撃てない）
	P->LastFireT = Now();   // 🔴 段 5: 撃ったのは見える出来事（bot の目）
	// 🔴 docs/78 §5t: 右クリックの透明は撃つと解ける（離して押し直すまで入らない）。ミラージュの透明は解けない
	if ((R5t & 1) != 0 && P->RoleIdx == 4 && P->Sk.bCloakOn)
	{
		P->Sk.bCloakOn = false; P->Sk.bAltOn = false; P->Sk.bAltNeedRelease = true;
		++P->Sk.CloakBreaksFire; ++CloakFireBreaks;
		{ const float Ul = XGearCCCfg::AltP(TEXT("CloakUseLockSec"), XGearCC::Alt::CloakUseLockSec); if (Ul > 0.f) { P->Sk.CloakLockUntil = FMath::Max(P->Sk.CloakLockUntil, Now() + Ul); } }
		if (Now() >= P->Sk.MirageCloakUntil) { P->AltBits &= ~uint8(1); }
		if (AltLogN < 600) { ++AltLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] t=%.2f %s 透明 切（撃った）"), MatchT(), *P->GetName()); }
	}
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
	if (W.bFalloffAll) { ++TuneSgShots; }   // 🔴 docs/78 §5z-15 の計器
	P->MultiFire(Origin, Base.Vector(), uint8(WI));   // 見せ弾（全員・Unreliable）。散り方は表から両側で同じ式（PelletDir）
	if ((R5t & 2) != 0 && P->RoleIdx == 4 && !P->bIsDecoy) { FireDecoyShots(P, Base, Origin); }   // 🔴 docs/78 §5t: 本体が撃つと分身も撃つ
}

// 🔴 docs/78 §5t（Ric 2026-11-24）: 本体が撃つと分身も撃つ = 分身ごとに、本物の狙う点（砲口から撃つ向きへ射程まで・当たる物があればそこ）へ向けて同じ武器を 1 回。
//    弾のダメージ = 本物 × CloneShotK・持ち主 = 本物（成績・奥の手・当たりの知らせ）・砲口と見せ弾と「撃った」の出来事 = 分身・巻き戻しなし
void UXGearCCRules::FireDecoyShots(AXGearCCPawn* P, const FRotator& Base, const FVector& Origin)
{
	const int32 WI = FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1);
	const FWeapon& W = XGearCCCfg::WeaponOf(WI, RTune);
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	Obj.AddObjectTypesToQuery(ECC_Pawn);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCDecoyAim), false);
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Team == P->Team) { Q.AddIgnoredActor(*It); } }
	FHitResult H;
	const FVector End = Origin + Base.Vector() * (W.RangeM * 100.f);
	const FVector AimPt = GetWorld()->LineTraceSingleByObjectType(H, Origin, End, Obj, Q) ? FVector(H.ImpactPoint) : End;
	const float K = XGearCCCfg::CloneShotKOf(RTune, false);   // 🔴 tune2
	for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
	{
		AXGearCCPawn* D = Dw.Get();
		if (!D || D->DecoyOf.Get() != P || D->IsActorBeingDestroyed() || D->bDead || !D->Move) { continue; }
		if ((RTune & 16) != 0 && D->DecoyTarget.IsValid()) { continue; }   // 🔴 docs/78 §5z-15: 自分の的を持つ分身は自分で撃つ（本体に合わせて撃つのは的が無い分身だけ）
		FVector Dir = AimPt - D->GetActorLocation();
		if (!Dir.Normalize()) { continue; }
		const FVector Od = D->MuzzleWorld(Dir);
		if (D->MuzzleBlocked(Od)) { continue; }
		const FRotator Bd = (AimPt - Od).GetSafeNormal().Rotation();
		D->LastFireT = Now();
		for (int32 i = 0; i < W.Count; ++i)
		{
			FProj Pr;
			Pr.Owner = P;
			Pr.Team = P->Team;
			Pr.Weapon = WI;
			Pr.Pos = Od;
			Pr.Dir = PelletDir(W, i, Bd);
			Pr.Dir0 = Pr.Dir;
			Pr.DmgK = ((RTune & 16) != 0 && D->bDecoyUlt) ? XGearCCCfg::CloneShotKOf(RTune, true) : K;   // 🔴 docs/78 §5z-15: 奥の手の分身 × 0.6
			Pr.bNoRewind = true;
			Projs.Add(Pr);
			++CloneShots;
		}
		D->MultiFire(Od, Bd.Vector(), uint8(WI));
	}
}

// 🔴 段 7（docs/90 K3・数の調整）: 主射撃のダメージの役ごとの倍率。出どころ = ロールを 1 つ抜いた編成の総当たり 40 試合（bot）:
//   抜いたチームの勝ち = アサルト 19%・オペレーター 31%・ディフェンダー 44%・サポート 75%・ジャマー 81% = アサルトが強すぎ・サポートとジャマーが弱い。
//   xgear.CCBalance 1 = この表（既定は下の値を見る）/ 0 = 倍率なし（段 5 の数のまま）。🔴 bot で測った偏り = Ric が遊んでから直す数。
//   🔴 監査 段 7 a L-2: 表 = XGearCCTuning.h の BalanceDamageK・切り替え = XGearCCCfg（xgear.CCBalance）・ロール選択の火力の棒も同じ倍率を読む
static float BalDmgK(int32 Weapon) { return XGearCCCfg::BalDmgK(Weapon); }
// 🔴 docs/78 §5z-15: 距離の減り（機体への直撃と同じ式）。重散弾（bFalloffAll）は壁・天蓋・ドローンにも掛ける
static float XGearCCFalloffK(const FWeapon& Wp, float DistM)
{
	return (Wp.FalloffFromM > 0.f && DistM > Wp.FalloffFromM) ? FMath::Lerp(1.f, Wp.FalloffK, FMath::Clamp((DistM - Wp.FalloffFromM) / FMath::Max(Wp.RangeM - Wp.FalloffFromM, 0.1f), 0.f, 1.f)) : 1.f;
}
static int32 GXGearCCSkipDying = 1;
static FAutoConsoleVariableRef CVarXGearCCSkipDying(TEXT("xgear.CCSkipDying"), GXGearCCSkipDying,
	TEXT("CC 監査 段 7 a L-3: 同じ回りで消えた機体（分身）を、誘導の的・巻き戻しの箱から外す。1 = 既定 / 0 = 前の作り（陰性対照）"));

void UXGearCCRules::SplashAt(const FVector& At, const FProj& Pr, AXGearCCPawn* Direct)
{
	const FWeapon& W = XGearCCCfg::WeaponOf(Pr.Weapon, RTune);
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
			const float D = ApplyDamage(T, (Pr.DmgK != 1.f) ? W.Damage * W.SplashK * BalDmgK(Pr.Weapon) * Pr.DmgK : W.Damage * W.SplashK * BalDmgK(Pr.Weapon), Pr.Owner.Get(), W.Name);
			if (D > 0.f && Pr.Owner.IsValid()) { Pr.Owner->ClientHit(T, D, T->bDead); }
		}
	}
}

// 🔴 段 5（docs/86 §5 の逃げ道）: 弾の巻き戻し
static int32 GXGearCCRewind = -1;
static FAutoConsoleVariableRef CVarXGearCCRewind(TEXT("xgear.CCRewind"), GXGearCCRewind,
	TEXT("CC 弾の巻き戻し（完成フェーズ 段 5・docs/86 §5）: -1 = 武器の表（既定）/ 0 = 切（陰性対照 = 入れる前）/ 1 = 全部の武器。離れた人の弾だけ（bot と親の機械の人は遅れが無い = 0）"));

float UXGearCCRules::RewindSecOf(const AXGearCCPawn* Owner, int32 Weapon) const
{
	if (!Owner || GXGearCCRewind == 0 || !Owner->IsPlayerControlled() || Owner->IsLocallyControlled()) { return 0.f; }
	if (GXGearCCRewind < 0 && !RewindWeapon[FMath::Clamp(Weapon, 0, RoleCount() - 1)]) { return 0.f; }
	const APlayerState* PS = Owner->GetPlayerState();
	const float PingS = PS ? PS->GetPingInMilliseconds() / 1000.f : 0.f;
	return FMath::Clamp(PingS + RewindInterpSec + RewindBufSec, 0.f, RewindMaxSec);
}

namespace
{
	// 線分（箱の座標）と箱（±E）の交わり。OutT = 入る所（0〜1）
	bool SegBox(const FVector& A, const FVector& B, const FVector& E, float& OutT)
	{
		float T0 = 0.f, T1 = 1.f;
		const FVector D = B - A;
		for (int32 k = 0; k < 3; ++k)
		{
			const float a = float(A[k]), d = float(D[k]), e = float(E[k]);
			if (FMath::Abs(d) < 1e-6f) { if (a < -e || a > e) { return false; } continue; }
			float t0 = (-e - a) / d, t1 = (e - a) / d;
			if (t0 > t1) { Swap(t0, t1); }
			T0 = FMath::Max(T0, t0); T1 = FMath::Min(T1, t1);
			if (T0 > T1) { return false; }
		}
		OutT = T0;
		return true;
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
		const FWeapon& Wp = XGearCCCfg::WeaponOf(P->RoleIdx, RTune);
		// 🔴 監査 D-1: 押している間は余りを持ち越す（前は撃つたびに 0 に切っていた = 間隔がサーバーの回りの倍数に切り上がり 8 /s が 7.45 /s）。離している間は 1 発ぶんまで溜める
		const bool bMirNoFire = (RTune & 16) != 0 && P->RoleIdx == 4 && !P->bIsDecoy && Now() < P->Sk.MirageCloakUntil;   /* 🔴 docs/78 §5z-15: 奥の手の間 本体は主射撃を撃てない（E は使える） */ if (bMirNoFire && P->Move->bFire) { ++TuneMirageNoFireTicks; } const bool bCan = P->Move->bFire && !P->Move->bStun && !P->InOwnBaseZone() && !bMirNoFire;   // 拠点の区画の中からは撃てない（docs/89 §13.4-15・見せ弾と同じ関数）
		if ((RRi & 1) != 0 && P->RoleIdx == 0 && !P->bIsDecoy) { TickOdFire(P, Dt, bCan, Wp); continue; }   // 🔴 RI1 段 2（§14.2）: 口 1 のアサルトだけ別の枝（前の式は 1 字も変えない）
		P->FireCredit = bCan ? (P->FireCredit + Dt) : FMath::Min(P->FireCredit + Dt, Wp.Interval);
		for (int32 Guard = 0; bCan && P->FireCredit >= Wp.Interval && Guard < 4; ++Guard)
		{
			P->FireCredit -= Wp.Interval;
			FireFrom(P);
		}
	}
	// ---- 巻き戻しの控え: 全機の船体の姿（今）を足し、古い物を落とす ----
	const float NowT = Now();
	for (int32 t = 0; t < 2; ++t)
	{
		for (AActor* Aa : TeamActors[t])
		{
			AXGearCCPawn* Pp = Cast<AXGearCCPawn>(Aa);
			if (!Pp || !Pp->Hull || (GXGearCCSkipDying != 0 && Pp->IsActorBeingDestroyed())) { continue; }
			AXGearCCPawn::FCCRew Sn;
			Sn.T = NowT; Sn.P = Pp->Hull->GetComponentLocation(); Sn.Q = Pp->Hull->GetComponentQuat();
			Pp->Rew.Add(Sn);
			int32 Cut = 0;
			while (Cut < Pp->Rew.Num() - 1 && NowT - Pp->Rew[Cut].T > RewindKeepSec) { ++Cut; }
			if (Cut > 0) { Pp->Rew.RemoveAt(0, Cut, EAllowShrinking::No); }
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
		const FWeapon& Wp = XGearCCCfg::WeaponOf(Pr.Weapon, RTune);
		const float RewSec = Pr.bNoRewind ? 0.f : RewindSecOf(Pr.Owner.Get(), Pr.Weapon);   // 🔴 §5t: 分身の弾は巻き戻さない
		if (Wp.HomingDegPerSec > 0.f)
		{
			// 緩い誘導: 発射の向きから HomingConeDeg の内で、いちばん向きの近い敵へ、1 秒に HomingDegPerSec まで曲がる
			float BestCos = FMath::Cos(FMath::DegreesToRadians(Wp.HomingConeDeg));
			FVector Want = FVector::ZeroVector;
			for (AActor* E : TeamActors[1 - FMath::Clamp(Pr.Team, 0, 1)])
			{
				const AXGearCCPawn* T = Cast<AXGearCCPawn>(E);
				if (!T || T->bDead) { continue; }
				if (T->IsCloaked()) { continue; }   // 🔴 §5t: 透明の敵へは誘導しない（見えない）
				if (T->IsActorBeingDestroyed()) { if (GXGearCCSkipDying != 0) { ++DyingSkipped; continue; } ++DyingKept; }   // 🔴 監査 段 7 a L-3: 同じ回りで消えた分身を的にしない
				FVector Tp = T->GetActorLocation();
				if (RewSec > 0.f) { FQuat Tq; T->RewAt(NowT - RewSec, Tp, Tq); }
				const FVector To = (Tp - Pr.Pos).GetSafeNormal();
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
		// 🔴 段 5: 離れた人の弾 = 敵の機体は巻き戻した姿の箱で見る（世界の線からは外す）
		if (RewSec > 0.f) { Q.AddIgnoredActors(TeamActors[1 - FMath::Clamp(Pr.Team, 0, 1)]); }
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
		// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 D-4）: 置く物（ノイズビーコン・監視センサー）= 敵チームの弾だけが小さい球で止まる（天蓋より手前なら天蓋には当たらない）
		const int32 DeployIdx = ((RRi & 32) != 0) ? RdmDeployBallHit(A, B2, Pr.Team) : INDEX_NONE;
		if (DeployIdx != INDEX_NONE) { CanopyIdx = INDEX_NONE; }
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
		bool bHitAny = W->LineTraceSingleByObjectType(Hit, A, B2, Obj, Q);
		AXGearCCPawn* RewT = nullptr;
		if (RewSec > 0.f)
		{
			++RewShots;
			float BestT = bHitAny ? FMath::Clamp(Hit.Time, 0.f, 1.f) : 1.f;
			for (AActor* Ea : TeamActors[1 - FMath::Clamp(Pr.Team, 0, 1)])
			{
				AXGearCCPawn* Et = Cast<AXGearCCPawn>(Ea);
				if (!Et || Et->bDead || !Et->Hull) { continue; }
				if (Et->IsActorBeingDestroyed()) { if (GXGearCCSkipDying != 0) { ++DyingSkipped; ++DyingSkippedRew; continue; } ++DyingKept; ++DyingKeptRew; }   // 🔴 監査 段 7 a L-3: 消えた分身の過去の箱に当てない
				FVector Pp; FQuat Qq;
				if (!Et->RewAt(NowT - RewSec, Pp, Qq)) { continue; }
				float Tt = 0.f;
				if (SegBox(Qq.UnrotateVector(A - Pp), Qq.UnrotateVector(B2 - Pp), Et->Hull->GetScaledBoxExtent(), Tt) && Tt <= BestT) { BestT = Tt; RewT = Et; }
			}
			if (RewT)
			{
				Hit = FHitResult();
				Hit.ImpactPoint = A + (B2 - A) * BestT;
				Hit.Time = BestT;
				bHitAny = true;
				++RewHits;
			}
			RewLastSec = RewSec;
			if (const APlayerState* PSr = Pr.Owner.IsValid() ? Pr.Owner->GetPlayerState() : nullptr) { RewLastPingMs = PSr->GetPingInMilliseconds(); }
		}
		if (bHitAny)
		{
			AXGearCCPawn* T = RewT ? RewT : Cast<AXGearCCPawn>(Hit.GetActor());
			if (T && !T->bDead)
			{
				const float Dist = Pr.Travel + float(FVector::Dist(A, Hit.ImpactPoint)) / 100.f;
				const float K = (Wp.FalloffFromM > 0.f && Dist > Wp.FalloffFromM) ? FMath::Lerp(1.f, Wp.FalloffK, FMath::Clamp((Dist - Wp.FalloffFromM) / FMath::Max(Wp.RangeM - Wp.FalloffFromM, 0.1f), 0.f, 1.f)) : 1.f;
				// 🔴 段 4 波 3: 終盤の過負荷（オペレーターの主射撃 +40%・相が終盤から後）
				const float OverK = (Pr.Owner.IsValid() && Pr.Owner->RoleIdx == 3 && (GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime) && XGearCCCfg::OperatorEndgame() != 0) ? Skill::OverloadK : 1.f;
				SetHitSource(A);   // 🔴 監査 段 6 b C-4: 当たりの源 = 弾の来た所（この刻みの始まりの位置）
				float Amt = Wp.Damage * K * OverK * BalDmgK(Pr.Weapon);
				if (Wp.bFalloffAll) { ++TuneSgHits[(Dist < 10.f) ? 0 : ((Dist < 20.f) ? 1 : ((Dist < 30.f) ? 2 : 3))]; TuneSgDamage += Amt; }   // 🔴 docs/78 §5z-15 の計器（当たった距離の帯）
				{
					// 🔴 docs/78 §5z-17 段 4 の計器（数えるだけ）: コアの区域の中に居る相手への主射撃
					const UXGearCCBoard* Bz = UXGearCCBoard::Get(GetWorld());
					const bool bInCore = Bz && T->MapXY().Size() <= Bz->ZoneRM;
					const int32 Ro = (Pr.Owner.IsValid() && Pr.DmgK == 1.f) ? FMath::Clamp(int32(Pr.Owner->RoleIdx), 0, 4) : -1;
					if (Ro >= 0) { TuneWpnDmg[Ro] += Amt; if (bInCore) { TuneCoreDmg[Ro] += Amt; } }
					if (Wp.bFalloffAll && bInCore) { ++TuneSgCoreHits[(Dist < 10.f) ? 0 : 1]; TuneSgCoreDamage += Amt; }
				}
				if (Pr.DmgK != 1.f) { Amt *= Pr.DmgK; }   // 🔴 §5t: 分身の弾（/fp:fast = 前の式に掛け算を足さない）
				const float D = ApplyDamage(T, Amt, Pr.Owner.Get(), Wp.Name);
				if (D > 0.f)
				{
					++ShotsHit;
					if (Pr.DmgK < 0.999f) { ++CloneHits; CloneDamage += D; }   // 🔴 §5t の計器
					if (Pr.Owner.IsValid() && Now() < Pr.Owner->Sk.BreakBuffUntil) { T->Sk.ArmorBreakUntil = Now() + Skill::BreakSec; }   // 🔴 段 4 波 4: アーマーブレイクの弾が当たった = 破甲 4 秒
					if (Pr.Owner.IsValid()) { Pr.Owner->ClientHit(T, D, T->bDead); }
				}
			}
			if (AXGearCCDrone* Dr = Cast<AXGearCCDrone>(Hit.GetActor()))
			{
				// 🔴 段 4 波 3: 追尾ドローン（敵の弾だけ削る・HP 150）
				if (int32(Dr->Team) != Pr.Team)
				{
					if (Wp.bFalloffAll) { Dr->HP -= Wp.Damage * BalDmgK(Pr.Weapon) * XGearCCFalloffK(Wp, Pr.Travel + float(FVector::Dist(A, Hit.ImpactPoint)) / 100.f); } else
					Dr->HP -= (Pr.DmgK != 1.f) ? Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK : Wp.Damage * BalDmgK(Pr.Weapon);   // 段 7 L-2: 主射撃のダメージ全部に同じ倍率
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
				const float Dw = Wp.bFalloffAll ? Wl->DamageNode(Hit.GetComponent(), Wp.Damage * BalDmgK(Pr.Weapon) * XGearCCFalloffK(Wp, Pr.Travel + float(FVector::Dist(A, Hit.ImpactPoint)) / 100.f), Pr.Team, bBroke)
				                 : Wl->DamageNode(Hit.GetComponent(), (Pr.DmgK != 1.f) ? Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK : Wp.Damage * BalDmgK(Pr.Weapon), Pr.Team, bBroke);
				if (Wp.bFalloffAll && Dw > 0.f) { TuneSgWallDamage += Dw; }
				if (Dw > 0.f) { ++WallHits; WallDamage += Dw; }
				if (bBroke) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁の節が割れた（残りの節のビット %d）"), MatchT(), int32(Wl->Mask)); }
			}
			SplashAt(Hit.ImpactPoint, Pr, T);
			bGone = true;
		}
		else if (DeployIdx != INDEX_NONE)
		{
			// 削る量 = 天蓋と同じ式（分身の弾の倍率もそのまま = 置く物だけの見分けを足さない）
			RdmDeployDamage(DeployIdx, Wp.bFalloffAll ? Wp.Damage * BalDmgK(Pr.Weapon) * XGearCCFalloffK(Wp, Pr.Travel) : ((Pr.DmgK != 1.f) ? Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK : Wp.Damage * BalDmgK(Pr.Weapon)));
			bGone = true;
		}
		else if (CanopyIdx != INDEX_NONE)
		{
			++CanopyHits;
			if (FieldHP.IsValidIndex(CanopyIdx))
			{
				if (Wp.bFalloffAll) { const float Dc = Wp.Damage * BalDmgK(Pr.Weapon) * XGearCCFalloffK(Wp, Pr.Travel); FieldHP[CanopyIdx] -= Dc; TuneSgWallDamage += Dc; } else
				FieldHP[CanopyIdx] -= (Pr.DmgK != 1.f) ? Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK : Wp.Damage * BalDmgK(Pr.Weapon);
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
	RewLogT += Dt;
	if (RewLogT >= 10.f)
	{
		RewLogT = 0.f;
		if (RewShots > 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-REW] t=%.2f 弾の巻き戻し: 見た弾の刻み %lld・巻き戻した姿に当たった %lld ｜ 最後の持ち主: 測った遅れ（エンジンの ping）%.0f ms → 巻き戻し %.0f ms（= ping + 補間 %.0f + 溜め %.0f・上限 %.0f）｜ xgear.CCRewind %d"),
		                         MatchT(), RewShots, RewHits, RewLastPingMs, RewLastSec * 1000.f, RewindInterpSec * 1000.f, RewindBufSec * 1000.f, RewindMaxSec * 1000.f, GXGearCCRewind); }
	}
}
