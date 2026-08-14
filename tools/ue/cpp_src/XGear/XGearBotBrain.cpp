#include "XGearBotBrain.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "XGearPawn.h"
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

void UXGearBotBrain::TickComponent(float DeltaTime, ELevelTick TickType,
                                   FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	AXGearPawn* P = Cast<AXGearPawn>(GetOwner());
	if (!P || !P->HasAuthority())
	{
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
