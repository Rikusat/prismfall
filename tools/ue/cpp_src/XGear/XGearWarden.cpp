#include "XGearWarden.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "XGearF1GameMode.h"
#include "XGearGameMode.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVSGameMode.h"

using namespace XGearTuning;

extern int32 GXGearNaNResetCount;

// 🔴 設計変更2（Ric 所見 2026-08-16 / 蟲毒原理: 管轄は「入ると死ぬ場所」）:
// 1 = 管轄 Guardian の重撃は一撃執行（既定）。0 = 従来の 250 ダメージ + floor 生存へ戻す。
// 即死許容の条件（docs/02 §2b.2 v7.1）= 回避手段が複数（windup 1.2s 予告 / 隙 3.0s / 管轄外へ逃走）
// かつ予告が視認可能であること。理不尽と判明したら xgear.GuardianOneShot 0 で即時に戻せる。
// 適用は Guardian 重撃のみ — PE（Mob）の攻撃・機体同士の CLASH は不変（pvp_damage_floor 維持）。
static int32 GXGearGuardianOneShot = 1;
static FAutoConsoleVariableRef CVarXGearGuardianOneShot(
	TEXT("xgear.GuardianOneShot"), GXGearGuardianOneShot,
	TEXT("1 = territorial guardian heavy hit executes outright (default), 0 = legacy 250 dmg + floor"));

AXGearWarden::AXGearWarden()
{
	PrimaryActorTick.bCanEverTick = true;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->SetCapsuleSize(300.f, 600.f);                       // 12m 体の概形（判定は距離ベース）
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Capsule->SetCollisionObjectType(ECC_WorldDynamic);
	Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);      // 物理押し合いなし（執行は距離判定）
	SetRootComponent(Capsule);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Capsule);
	Mesh->SetRelativeLocation(FVector(0.f, 0.f, -600.f));        // モデル原点（底面）を接地側へ
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
}

// F-1 の per-instance 上書き（0 = VSlice 既定 = XGearTuning 定数）
float AXGearWarden::PatrolR() const { return PatrolRadiusM > 0.f ? PatrolRadiusM : WardenPatrolRadiusM; }
float AXGearWarden::AggroR() const { return AggroRangeM > 0.f ? AggroRangeM : WardenAggroRangeM; }
float AXGearWarden::JurisdictionR() const { return JurisdictionRadiusM > 0.f ? JurisdictionRadiusM : 1e9f; }

void AXGearWarden::BeginPlay()
{
	Super::BeginPlay();
	BaseZ = GetActorLocation().Z;
	const FVector D = GetActorLocation() - PatrolCenter;
	PatrolAngleRad = FMath::Atan2(D.Y, D.X);
	// 🔴 不具合12 検収: 管轄中心の突合材料（07 のログと座標一致を確認する）
	UE_LOG(LogTemp, Warning,
	       TEXT("[WARDEN] ACTIVE %s nest=(%.0f, %.0f)m patrolR=%.0fm chase=%.1fm/s territorial=%s jurisdictionR=%.0fm"),
	       *GetName(), PatrolCenter.X / M2CM, PatrolCenter.Y / M2CM, PatrolR(), WardenChaseMps,
	       bTerritorial ? TEXT("true") : TEXT("false"), JurisdictionRadiusM);
}

AXGearPawn* AXGearWarden::FindTarget() const
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P || P->IsImmune() || P->IsDying() || P->bSessionFrozen)   // 凍結中は狙わない（不具合16 終了画面）
	{
		return nullptr;
	}
	if (bTerritorial)
	{
		// F-1: 管轄内なら非失速者にも aggro（docs/16 §3.2。攻撃は重撃 — 執行は VULNERABLE のみ）。
		// 🔴 不具合12 修正: 旧実装は「Warden との距離 ≤ AggroR」も要求していたため、巡回位相が
		// 遠い側だと侵入に無反応だった（Warden_0/2 の症状）。管轄 = Guardian の縄張りなのだから
		// **侵入判定は巣との距離のみ**で成立させる（Warden は歩いて向かう）。AggroR は非管轄用に残す。
		const float DistNest = FVector::Dist2D(P->GetActorLocation(), PatrolCenter) / M2CM;
		return DistNest <= JurisdictionR() ? P : nullptr;
	}
	return P->IsVulnerable() ? P : nullptr;
}

bool AXGearWarden::TargetLost(AXGearPawn* T, float DistM) const
{
	if (!T || T->IsImmune() || T->IsDying() || T->bSessionFrozen)
	{
		return true;
	}
	if (bTerritorial)
	{
		// 境界 deaggro: 対象が管轄外へ出たら追わない（境界ダンス・釣り出しの土台）
		const float DistNest = FVector::Dist2D(T->GetActorLocation(), PatrolCenter) / M2CM;
		return DistNest > JurisdictionR() || DistM > WardenDeaggroRangeM;
	}
	return !T->IsVulnerable() || DistM > WardenDeaggroRangeM;
}

void AXGearWarden::SetState(EWardenState NewState)
{
	if (State == NewState)
	{
		return;
	}
	State = NewState;
	StateTimer = 0.f;
	static const TCHAR* Names[] = {TEXT("PATROL"), TEXT("DETECT"), TEXT("CHASE"), TEXT("ATTACK"), TEXT("RECOVER")};
	UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s state=%s"), *GetName(), Names[static_cast<int32>(NewState)]);
}

void AXGearWarden::MoveTowards(const FVector& TargetLoc, float SpeedMps, float Dt)
{
	FVector Dir = TargetLoc - GetActorLocation();
	Dir.Z = 0.f;
	const FVector Step = Dir.GetSafeNormal() * SpeedMps * M2CM * Dt;   // 操舵の積分（NaN ゲート対象）
	FVector NewLoc = GetActorLocation() + Step;
	NewLoc.Z = BaseZ;
	SetActorLocation(NewLoc);
	if (!Dir.IsNearlyZero())
	{
		SetActorRotation(FRotator(0.f, Dir.Rotation().Yaw, 0.f));
	}
}

void AXGearWarden::GuardAgainstNaN()
{
	const FVector L = GetActorLocation();
	if (L.ContainsNaN() || L.SizeSquared2D() > FMath::Square(2000.f * M2CM))
	{
		++GXGearNaNResetCount;
		UE_LOG(LogTemp, Warning, TEXT("[WARDEN] NaN/逸脱を検知しリセット loc=%s (累計 %d)"),
		       *L.ToString(), GXGearNaNResetCount);
		SetActorLocation(PatrolCenter + FVector(PatrolR() * M2CM, 0.f, BaseZ));
		SetState(EWardenState::Patrol);
	}
}

void AXGearWarden::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Dt = FMath::Min(DeltaSeconds, MaxSimDt);   // D-3 安定化パターン
	StateTimer += Dt;

	AXGearPawn* Candidate = FindTarget();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* Player = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	const float DistM = Player ? FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) / M2CM : 1e9f;
	const float MyDistNest = FVector::Dist2D(GetActorLocation(), PatrolCenter) / M2CM;

	// 不具合12: 2秒ごとの距離デバッグ（プレイヤー座標との突合を機械可能に）
	DebugLogTimer += Dt;
	if (DebugLogTimer >= 2.f && Player)
	{
		DebugLogTimer = 0.f;
		const float PDistNest = FVector::Dist2D(Player->GetActorLocation(), PatrolCenter) / M2CM;
		UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s dbg state=%d 自機→巣=%.0fm 自機→Warden=%.0fm 管轄内=%s"),
		       *GetName(), static_cast<int32>(State), PDistNest, DistM,
		       PDistNest <= JurisdictionR() ? TEXT("YES") : TEXT("no"));
	}

	switch (State)
	{
	case EWardenState::Patrol:
	{
		if (MyDistNest > PatrolR() + 8.f)
		{
			// リーシュ帰還: 巣へ歩いて戻る（解析リングへの瞬間スナップをしない）
			MoveTowards(PatrolCenter, WardenChaseMps * 0.8f, Dt);
			const FVector D = GetActorLocation() - PatrolCenter;
			PatrolAngleRad = FMath::Atan2(D.Y, D.X);
		}
		else
		{
			// 固定リング巡回（§2b.6 / 解析位置 = 積分なし）
			PatrolAngleRad += (WardenPatrolMps / PatrolR()) * Dt;
			const FVector P = PatrolCenter + FVector(FMath::Cos(PatrolAngleRad), FMath::Sin(PatrolAngleRad), 0.f)
				* PatrolR() * M2CM;
			SetActorLocation(FVector(P.X, P.Y, BaseZ));
			SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(PatrolAngleRad) + 90.f, 0.f));
		}
		if (Candidate && DistM < AggroR())
		{
			Target = Candidate;
			SetState(EWardenState::Detect);
		}
		break;
	}
	case EWardenState::Detect:
	{
		AXGearPawn* T = Target.Get();
		if (TargetLost(T, DistM))
		{
			SetState(EWardenState::Patrol);
			break;
		}
		// R-3 テレグラフ: 索敵ビーム（§2b.2 DETECT）
		DrawDebugLine(GetWorld(), GetActorLocation() + FVector(0, 0, 600.f),
		              T->GetActorLocation(), FColor::Red, false, -1.f, 0, 8.f);
		if (StateTimer >= WardenDetectSec)
		{
			SetState(EWardenState::Chase);
		}
		break;
	}
	case EWardenState::Chase:
	{
		AXGearPawn* T = Target.Get();
		// 境界 deaggro（対象が管轄外へ）= 釣り出し指標としてカウント（不具合9 F-1 計測）
		if (bTerritorial && T)
		{
			const float TDistNest = FVector::Dist2D(T->GetActorLocation(), PatrolCenter) / M2CM;
			if (TDistNest > JurisdictionR())
			{
				UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s 境界 deaggro（対象が管轄外へ = 釣り出し成立）"), *GetName());
				if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
				{
					F1->NotifyBoundaryDeaggro();
				}
				SetState(EWardenState::Patrol);
				break;
			}
		}
		if (TargetLost(T, DistM))
		{
			SetState(EWardenState::Patrol);
			break;
		}
		// 🔴 自分自身のリーシュ: 管轄境界を越えてまで追わない（F-1）
		if (bTerritorial && MyDistNest > JurisdictionR())
		{
			UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s 境界リーシュ → 帰還"), *GetName());
			SetState(EWardenState::Patrol);
			break;
		}
		MoveTowards(T->GetActorLocation(), WardenChaseMps, Dt);   // 🔴 調整枠の本体（裁定3・凍結）
		if (FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM < WardenAttackRangeM)
		{
			SetState(EWardenState::Attack);
		}
		break;
	}
	case EWardenState::Attack:
	{
		// windup 1.2s = 回避窓（§2b.2）。打撃範囲を予告表示（R-3: 段階的に強めるの最終段）
		DrawDebugCylinder(GetWorld(), FVector(GetActorLocation().X, GetActorLocation().Y, 5.f),
		                  FVector(GetActorLocation().X, GetActorLocation().Y, 50.f),
		                  WardenAttackRangeM * M2CM, 32, FColor::Red, false, -1.f, 0, 6.f);
		// B-3 v2: 「ハンマーが見える」— windup 中は 12m 体全体が振りかぶる（リフト）→ 命中時に叩きつけ
		const float Raise = WardenSlamLiftCm * FMath::Clamp(StateTimer / WardenWindupSec, 0.f, 1.f);
		Mesh->SetRelativeLocation(FVector(0.f, 0.f, -600.f + Raise));
		if (StateTimer < 0.05f)
		{
			UE_LOG(LogTemp, Warning, TEXT("[B3] 要素①発火: 振りかぶり開始（リフト %.0fcm / windup %.1fs）"),
			       WardenSlamLiftCm, WardenWindupSec);
		}
		if (StateTimer >= WardenWindupSec)
		{
			Mesh->SetRelativeLocation(FVector(0.f, 0.f, -600.f));   // 叩きつけ（即座に落とす）
			// 衝撃球（デバッグ球）は v8 極小モードでは出さない — 役割は結晶片バースト（G-4）が引き継ぐ。
			// windup の赤リング（回避の要 = R-3）は ATTACK 中に常時描画のまま不変
			if (!AXGearGameMode::VisualV8Enabled(GetWorld()) || AXGearGameMode::DebugHudEnabled())
			{
				DrawDebugSphere(GetWorld(), GetActorLocation() + FVector(0, 0, 50.f),
				                WardenAttackRangeM * M2CM, 24, FColor::Red, false, ExecSlamRingSec, 0, 10.f);
				DrawDebugSphere(GetWorld(), GetActorLocation() + FVector(0, 0, 50.f),
				                WardenAttackRangeM * M2CM * 0.55f, 20, FColor::Orange, false,
				                ExecSlamRingSec, 0, 8.f);
			}
			UE_LOG(LogTemp, Warning, TEXT("[B3] 要素②発火: 叩きつけ + 衝撃球（半径 %.0fm / 表示 %.1fs）"),
			       WardenAttackRangeM, ExecSlamRingSec);
			AXGearPawn* T = Target.Get();
			const bool bInRange = T && !T->IsImmune() && !T->IsDying()
				&& FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM < WardenAttackRangeM * 1.2f;
			if (bInRange && T->IsVulnerable())
			{
				UE_LOG(LogTemp, Warning, TEXT("[WARDEN] %s ATTACK 命中 → 執行"), *GetName());
				T->ExecuteKill(this);
			}
			else if (bInRange && bTerritorial)
			{
				const bool bInCombat = T->IsInCombat();   // 複合交戦中の被弾か（Ric 所見の中核指標）
				if (GXGearGuardianOneShot)
				{
					// 設計変更2: 重撃 = 一撃執行（管轄 = 死地）。死の経路が「Guardian の執行のみ」で
					// あることは不変 — 執行の条件が VULNERABLE から「重撃被弾」へ広がっただけ。
					UE_LOG(LogTemp, Warning,
					       TEXT("[WARDEN] %s 重撃 → 一撃執行（GuardianOneShot / 回避3重: windup%.1fs・隙%.1fs・境界deaggro）"),
					       *GetName(), WardenWindupSec, FMath::Max(WardenRecoverSec, F1GuardHeavyCdSec));
					if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
					{
						F1->NotifyHeavy(true, bInCombat, /*bOneShotKill=*/true);
					}
					T->ExecuteKill(this);
				}
				else
				{
					// fallback（cvar 0）: 従来の重撃 250 + floor 生存（失速への圧）
					UE_LOG(LogTemp, Warning, TEXT("[WARDEN] %s 重撃 %.0f（非失速 → 失速への圧）"),
					       *GetName(), F1GuardHeavyHitHp);
					T->TakeClashDamage(F1GuardHeavyHitHp);
					const FVector Away = (T->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
					T->ApplyClashKnockback(Away, F1GuardHeavyKbMps);
					if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
					{
						F1->NotifyHeavy(true, bInCombat);
					}
				}
			}
			else
			{
				UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s ATTACK 空振り（回避成功）"), *GetName());
				if (AXGearF1GameMode* F1 = bTerritorial ? AXGearF1GameMode::Get(GetWorld()) : nullptr)
				{
					F1->NotifyHeavy(false, false);
				}
			}
			SetState(EWardenState::Recover);
		}
		break;
	}
	case EWardenState::Recover:
	{
		const float RecoverSec = bTerritorial ? FMath::Max(WardenRecoverSec, F1GuardHeavyCdSec)
		                                      : WardenRecoverSec;
		if (StateTimer >= RecoverSec)
		{
			const FVector D = GetActorLocation() - PatrolCenter;
			PatrolAngleRad = FMath::Atan2(D.Y, D.X);
			SetState(EWardenState::Patrol);
		}
		break;
	}
	}

	// プレイヤー側の回復条件（§2b.4「Guardian 非 aggro 時のみ」）へ状態を供給（複数 Warden 対応 = 集合管理）
	if (Player)
	{
		Player->SetChasedByWarden(this, State != EWardenState::Patrol && Target.Get() == Player);
	}

	GuardAgainstNaN();
}

void AXGearWarden::DebugForceAttack(AXGearPawn* T)
{
	if (!T)
	{
		return;
	}
	Target = T;
	SetState(EWardenState::Attack);
	UE_LOG(LogTemp, Warning, TEXT("[SHOT] %s DebugForceAttack → ATTACK（windup %.1fs から一連の演出を発火）"),
	       *GetName(), WardenWindupSec);
}
