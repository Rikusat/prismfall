#include "XGearBotBrain.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "XGearPawn.h"
#include "XGearPickup.h"
#include "XGearTuning.h"

using namespace XGearTuning;

static int32 GXGearBotWorstCase = 0;   // 1 = 全員常時スピンアップ⇄ブレーキ（最悪ケース / Ric 指定条件）
static FAutoConsoleVariableRef CVarXGearBotWorstCase(
	TEXT("xgear.BotWorstCase"), GXGearBotWorstCase,
	TEXT("1 = all bots alternate spinup/brake constantly (worst-case RPMn churn, energy cheat)"));

UXGearBotBrain::UXGearBotBrain()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UXGearBotBrain::InitBot(int32 BotIndex, int32 Seed, const FVector& InCenter, float RadiusM)
{
	Rand.Initialize(Seed + BotIndex);   // シード固定 = 同一挙動で同期方式を A/B 比較できる
	Center = InCenter;
	RadiusCm = RadiusM * M2CM;
	PickNextTarget();
	ActionTimer = Rand.FRandRange(0.2f, 1.0f);
}

void UXGearBotBrain::PickNextTarget()
{
	const float Ang = Rand.FRandRange(0.f, 2.f * PI);
	const float R = RadiusCm * FMath::Sqrt(Rand.FRand());   // 円内一様
	Target = Center + FVector(FMath::Cos(Ang) * R, FMath::Sin(Ang) * R, 0.f);
}

void UXGearBotBrain::PickNextAction(bool bWorstCase)
{
	if (bWorstCase)
	{
		// 常時スピンアップ⇄ブレーキ交互（RPMn の量子化値が最速で振れる合成条件）
		bSpin = !bSpin;
		bBrake = !bSpin;
		ActionTimer = 0.7f;
		return;
	}
	const float Roll = Rand.FRand();
	bSpin = (Roll < 0.35f);
	bBrake = (!bSpin && Roll < 0.55f);
	ActionTimer = Rand.FRandRange(1.0f, 3.0f);
}

void UXGearBotBrain::TickAgent(AXGearPawn* P, float Dt)
{
	// docs/19 §7: COLLECT / HUNT / FLEE + 性格（aggression/greed/caution）
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* Player = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	const FVector MyLoc = P->GetActorLocation();

	// 管轄中心（F-1 幾何 = XGearTuning F1 節と同値）
	auto InJurisdiction = [&](const FVector& Loc)
	{
		const float Angles[] = {90.f, 210.f, 330.f};
		for (float A : Angles)
		{
			const FVector C(F1JrCenterDistM * FMath::Cos(FMath::DegreesToRadians(A)) * M2CM,
			                F1JrCenterDistM * FMath::Sin(FMath::DegreesToRadians(A)) * M2CM, 0.f);
			if (FVector::Dist2D(Loc, C) / M2CM <= F1JrRadiusM)
			{
				return true;
			}
		}
		return false;
	};

	// 状態判定（1s ごと・性格反映）
	DecideT -= Dt;
	if (DecideT <= 0.f)
	{
		DecideT = 1.f;
		const int32 Prev = AgentState;
		if (P->HPn() < FMath::Max(AGENT_FleeHpn, Caution * 0.5f) || P->IsVulnerable())
		{
			AgentState = 2;   // FLEE
		}
		else if (Player && !Player->IsDying() && !Player->IsImmune())
		{
			const float DistM = FVector::Dist2D(Player->GetActorLocation(), MyLoc) / M2CM;
			const bool bCanHunt = P->RPMn >= AGENT_HuntRpmMin && DistM < AGENT_HuntR
				&& Player->HPn() < P->HPn() + AGENT_HuntHpMargin
				&& !InJurisdiction(Player->GetActorLocation());   // 管轄内では追わない（自分が危ない）
			float Prob = Aggression;
			if (Player->IsVulnerable())
			{
				Prob = FMath::Min(1.f, Prob * AGENT_VulnHuntMul);   // 失速者に群がる（蟲毒）
			}
			AgentState = (bCanHunt && Rand.FRand() < Prob) ? 1 : 0;
		}
		else
		{
			AgentState = 0;
		}
		if (AgentState != Prev)
		{
			static const TCHAR* N[] = {TEXT("COLLECT"), TEXT("HUNT"), TEXT("FLEE")};
			UE_LOG(LogTemp, Log, TEXT("[MOB] agent %s %s→%s"), *P->GetName(), N[Prev], N[AgentState]);
		}
	}

	// 目標決定
	FVector Goal = MyLoc + P->GetActorForwardVector() * 500.f;
	bool bCharge = false;
	if (AgentState == 1 && Player)
	{
		// HUNT: 側面 ±60° から接近。射程 3m で Spin Burst
		const FVector Away = (MyLoc - Player->GetActorLocation()).GetSafeNormal2D();
		Goal = Player->GetActorLocation()
			+ Away.RotateAngleAxis(AGENT_ApproachAngle, FVector::UpVector) * 150.f;
		bCharge = P->RPMn < 0.9f;
		if (FVector::Dist2D(Player->GetActorLocation(), MyLoc) / M2CM < AGENT_BurstRange)
		{
			if (P->TryBurst())
			{
				UE_LOG(LogTemp, Log, TEXT("[MOB] agent %s HUNT Burst!"), *P->GetName());
			}
		}
	}
	else
	{
		// COLLECT / FLEE: 最寄りクリスタルへ（FLEE は管轄外優先）
		float Best = 1e18f;
		for (TActorIterator<AXGearPickup> It(GetWorld()); It; ++It)
		{
			if (It->IsHidden())
			{
				continue;
			}
			float D = FVector::Dist2D(It->GetActorLocation(), MyLoc);
			if (AgentState == 2 && InJurisdiction(It->GetActorLocation()))
			{
				D *= 4.f;   // FLEE: 管轄内の獲物は避ける
			}
			if (D < Best)
			{
				Best = D;
				Goal = It->GetActorLocation();
			}
		}
		bCharge = (AgentState == 2 && P->RPMn < 0.6f);   // FLEE 中は失速圏から抜ける
	}
	FVector To = Goal - MyLoc;
	To.Z = 0.f;
	P->SetBotDrive(To.GetSafeNormal(), bCharge || bSpin, bBrake);
}

void UXGearBotBrain::TickComponent(float DeltaTime, ELevelTick TickType,
                                   FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	AXGearPawn* P = Cast<AXGearPawn>(GetOwner());
	if (!P || !P->HasAuthority())
	{
		return;
	}

	if (bAgentMode)
	{
		// 性格アクション（回転バースト）は共通ロジックを流用しつつエージェント判断で駆動
		ActionTimer -= DeltaTime;
		if (ActionTimer <= 0.f)
		{
			PickNextAction(false);
		}
		TickAgent(P, DeltaTime);
		return;
	}

	const bool bWorstCase = GXGearBotWorstCase != 0;

	ActionTimer -= DeltaTime;
	if (ActionTimer <= 0.f)
	{
		PickNextAction(bWorstCase);
	}

	if (bWorstCase)
	{
		P->Energy = EnergyMax;   // 計測専用チート（Energy 枯渇で churn が止まるのを防ぐ）
	}

	// 追尾モード: 目標 = プレイヤー機（居なければ徘徊にフォールバック）
	if (bChasePlayer)
	{
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (APawn* PlayerPawn = PC->GetPawn())
			{
				Target = PlayerPawn->GetActorLocation();
			}
		}
	}

	FVector To = Target - P->GetActorLocation();
	To.Z = 0.f;
	if (!bChasePlayer && To.SizeSquared() < FMath::Square(1.5f * M2CM))
	{
		PickNextTarget();
		To = Target - P->GetActorLocation();
		To.Z = 0.f;
	}

	P->SetBotDrive(To.GetSafeNormal(), bSpin, bBrake);
}
