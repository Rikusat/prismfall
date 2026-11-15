#include "XGearShowcaseActor.h"
#include "XGearGTProbe.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "XGearGameMode.h"
#include "XGearPickup.h"
#include "XGearTuning.h"
#include "XGearV0GameMode.h"

using namespace XGearTuning;

AXGearShowcaseActor::AXGearShowcaseActor()
{
	PrimaryActorTick.bCanEverTick = true;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->SetCapsuleSize(100.f, 100.f);
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Capsule->SetCollisionObjectType(ECC_Pawn);                       // プレイヤーのスイープに載る
	Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);          // 機体同士/物理押し合いは Ignore（Ric 指定）
	SetRootComponent(Capsule);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Capsule);
	Mesh->SetRelativeLocation(FVector(0.f, 0.f, -100.f));            // モデル原点（底面）を接地させる
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Label = CreateDefaultSubobject<UTextRenderComponent>(TEXT("Label"));
	Label->SetupAttachment(Capsule);
	Label->SetRelativeLocation(FVector(0.f, -150.f, -80.f));         // 足元・南向き
	Label->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	Label->SetWorldSize(120.f);
	Label->SetHorizontalAlignment(EHTA_Center);
	Label->SetTextRenderColor(FColor::Cyan);

	LabelBack = CreateDefaultSubobject<UTextRenderComponent>(TEXT("LabelBack"));
	LabelBack->SetupAttachment(Capsule);
	LabelBack->SetRelativeLocation(FVector(0.f, -148.f, -80.f));     // 2cm ずらして z-fight 回避
	LabelBack->SetRelativeRotation(FRotator(0.f, 90.f, 0.f));        // 北向き（反対面）
	LabelBack->SetWorldSize(120.f);
	LabelBack->SetHorizontalAlignment(EHTA_Center);
	LabelBack->SetTextRenderColor(FColor::Cyan);
}

void AXGearShowcaseActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Label->SetText(FText::FromString(ModelKey));
	LabelBack->SetText(FText::FromString(ModelKey));
}

void AXGearShowcaseActor::BeginPlay()
{
	Super::BeginPlay();
	SpeedMps = V0PatrolSpeedMps(ModelKey);   // 速度は機体クラス別 CFG（XGearTuning / 直値禁止）
	Label->SetText(FText::FromString(ModelKey));
	LabelBack->SetText(FText::FromString(ModelKey));
	// v8（docs/21 G-6/G-8）: 動画準拠モードでは頭上の検品ラベルを消す（役割は HUD ネームプレートへ。
	// V-0 検品マップは VisualV8 off なので従来どおり表示）
	if (AXGearGameMode::VisualV8Enabled(GetWorld()))
	{
		Label->SetHiddenInGame(true);
		LabelBack->SetHiddenInGame(true);
	}
	BaseZ = GetActorLocation().Z;
	ElapsedSec = 0.f;
	Health = HealthMax;

	// 🔴 不具合1対応の番人（v6.1 = 不具合9: **V-0 マップ限定**に修正 — F-1 では Showcase を
	// ポイントエネミーとして使うため、マップ名で発火条件を絞る）
	static TWeakObjectPtr<UWorld> CheckedWorld;
	if (CheckedWorld.Get() != GetWorld() && GetWorld()->GetMapName().Contains(TEXT("XGear_V0")))
	{
		CheckedWorld = GetWorld();
		AGameModeBase* GM = GetWorld()->GetAuthGameMode();
		if (!GM || !GM->IsA(AXGearV0GameMode::StaticClass()))
		{
			UE_LOG(LogTemp, Error,
			       TEXT("🔴 XGearV0: GameMode が XGearV0GameMode ではありません (actual=%s / map=%s)。")
			       TEXT("PIE の Net Mode=Play Standalone / Players=1 を確認（README_v0 §PIE リセット）"),
			       GM ? *GM->GetClass()->GetName() : TEXT("None"), *GetWorld()->GetMapName());
		}
	}
}

FXGearClashParty AXGearShowcaseActor::MakeParty() const
{
	FXGearClashParty P;
	P.RPMn = FakeRPMn;
	P.MassRel = MobMassRel;             // v8.1: 個体の重さ（既定 1.0 = 旧挙動）
	P.EdgeSharpness = MobEdgeSharpness; // v8.1: 個体の鋭さ（同上）
	P.SpinDir = 1;
	P.Location = GetActorLocation();
	P.Forward = GetActorForwardVector();
	return P;
}

void AXGearShowcaseActor::TakeVSDamage(float HpAmount)
{
	if (!bDestructible || Health <= 0.f)
	{
		return;
	}
	Health -= HpAmount;
	UE_LOG(LogTemp, Log, TEXT("[DMG] 適用 enemy=%s(%s) dmg=%.0f Health 残 %.0f"),
	       *GetName(), *ModelKey, HpAmount, Health);
	if (Health <= 0.f)
	{
		// 🔴 v45.1（Ric 裁定 案B）: 撃破クリスタル drop を撤去（docs/16 §3.2 の旧経路。
		//   選択画面ライブ小窓にも灰球を出さない）→ 再出現のみ
		SetActorHiddenInGame(true);
		SetActorEnableCollision(false);
		RespawnTimer = F1EnemyRespawnSec;
		SetActorTickEnabled(true);   // 静止型でも再出現タイマーは回す
		UE_LOG(LogTemp, Log, TEXT("[F1] 撃破 %s → crystal x%d / respawn %.0fs"),
		       *ModelKey, DropCrystals, F1EnemyRespawnSec);
	}
}

void AXGearShowcaseActor::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("ShowcaseActor.Tick");
	Super::Tick(DeltaSeconds);

	if (RespawnTimer > 0.f)
	{
		RespawnTimer -= DeltaSeconds;
		if (RespawnTimer <= 0.f)
		{
			Health = HealthMax;
			UE_LOG(LogTemp, Warning, TEXT("[CAP-AIR] 解除元=親RespawnTimer %s"), *GetName());
			SetActorHiddenInGame(false);
			SetActorEnableCollision(true);
			// 🔴 v62-16 ■3: **位置と状態を戻さずに表示だけ戻していた**（捕獲 PE の空中残留の真因）。
			//   AXGearMob は独自の FSM と SpawnLoc を持つのに、親のこのタイマーが
			//   「得点した 25m の空中」でそのまま可視に戻していた（状態は Dead のまま）。
			//   派生に復帰処理を委ねる（既定は何もしない = 他の showcase の挙動は不変）。
			OnShowcaseRespawn();
		}
		return;
	}

	if (!bPatrol || PatrolRadiusM <= 0.f)
	{
		return;
	}

	// 円周ウェイポイント等速・決定論的: 角度 = 開始角 + (速度/半径)×経過時間。
	// 位置を毎回解析的に求めるので積分誤差も NaN 経路もない（§4-17 の教訓の適用）。
	ElapsedSec += DeltaSeconds;
	const float AngleRad = FMath::DegreesToRadians(PatrolStartAngleDeg)
		+ (SpeedMps / PatrolRadiusM) * ElapsedSec;
	const float RCm = PatrolRadiusM * M2CM;
	SetActorLocation(FVector(FMath::Cos(AngleRad) * RCm, FMath::Sin(AngleRad) * RCm, BaseZ));
	// 向きは進行方向（接線）
	SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(AngleRad) + 90.f, 0.f));
}
