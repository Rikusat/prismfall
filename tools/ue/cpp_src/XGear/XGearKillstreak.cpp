// XGearKillstreak.cpp — 🔴 v63（docs/60 §1.1〜1.2）
#include "XGearKillstreak.h"
#include "XGearGTProbe.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "UObject/ConstructorHelpers.h"

#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

const TCHAR* AXGearKillstreak::KindName(EXGearKsKind K)
{
	return (K == EXGearKsKind::FourWayGun) ? TEXT("4WayGun") : TEXT("フォックスハウンド");
}

AXGearKillstreak::AXGearKillstreak()
{
	PrimaryActorTick.bCanEverTick = true;

	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("KsBody"));
	SetRootComponent(Body);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 取得は距離判定（Debris と同法）
	Body->SetCastShadow(false);

	// 🔴 光源の法則（docs/13 §25y）: 発光メッシュだけにしない。**実ライトで地面を照らす**。
	//   円盤メッシュ（§25）・幾何形の光（§25z）は使わない。
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("KsLight"));
	Light->SetupAttachment(Body);
	Light->SetRelativeLocation(FVector(0.f, 0.f, 40.f));
	Light->SetCastShadows(false);
}

void AXGearKillstreak::Setup(EXGearKsKind InKind)
{
	Kind = InKind;
	// docs/60 §1.2 初期色: 4WayGun = 赤 / フォックスハウンド = 橙（最終は Ric が決める）
	const FColor C = (Kind == EXGearKsKind::FourWayGun) ? FColor(255, 60, 45) : FColor(255, 150, 40);
	const float Lm = (Kind == EXGearKsKind::FourWayGun) ? V63::KS_Light4WayLm : V63::KS_LightFoxLm;
	if (Light)
	{
		Light->SetLightColor(C);
		Light->SetIntensity(Lm);
		Light->SetAttenuationRadius(V63::KS_LightRM * M2CM);
	}
	if (Body)
	{
		// プロキシ（意匠は後日 Ric 生成）。差し渡しを CFG の 0.5m 級へ正規化する
		const FVector Ext = Body->Bounds.BoxExtent;
		const float Span = FMath::Max(FMath::Max(Ext.X, Ext.Y), Ext.Z) * 2.f / M2CM;
		if (Span > 0.01f)
		{
			Body->SetWorldScale3D(FVector(V63::KS_BodySpanM / Span));
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[KS] 落下 %s（色 %s / %.0flm 半径 %.0fm = 実ライトで地面を照らす / 寿命 %.0fs）"
	            " at (%.0f,%.0f)m"),
	       KindName(Kind), (Kind == EXGearKsKind::FourWayGun) ? TEXT("赤") : TEXT("橙"),
	       Lm, V63::KS_LightRM, V63::KS_GroundLifeSec,
	       GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM);
}

void AXGearKillstreak::BeginPlay()
{
	Super::BeginPlay();
	if (Body && !Body->GetStaticMesh())
	{
		// プロキシ（engine の基本形）。意匠が来たらここを差し替える
		if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
		{
			Body->SetStaticMesh(M);
			const FVector Ext = M->GetBounds().BoxExtent;
			const float Span = FMath::Max(FMath::Max(Ext.X, Ext.Y), Ext.Z) * 2.f / M2CM;
			if (Span > 0.01f)
			{
				Body->SetWorldScale3D(FVector(V63::KS_BodySpanM / Span));
			}
		}
	}
}

void AXGearKillstreak::Tick(float Dt)
{
	XGEAR_GT_SCOPE("Killstreak.Tick");
	Super::Tick(Dt);
	if (bTaken)
	{
		return;
	}
	LifeT += Dt;
	Spin += Dt * 90.f;
	SetActorRotation(FRotator(0.f, Spin, 0.f));

	// ---- 取得（接触 = 距離判定。Debris と同じ作法 / [Q]1 初期 = 誰でも拾える）----
	AXGearPawn* Taker = nullptr;
	float BestD = V63::KS_PickupRM;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsDying())
		{
			continue;
		}
		const float D = FVector::Dist(P->GetActorLocation(), GetActorLocation()) / M2CM;
		if (D <= BestD)
		{
			BestD = D;
			Taker = P;
		}
	}
	if (Taker)
	{
		bTaken = true;
		// 🔴 docs/60 §1.1: **得ると自動的に発動する**。発動操作は無い。
		Taker->GrantKillstreak(Kind);
		UE_LOG(LogTemp, Warning, TEXT("[KS] 取得 → %s が %s を取得 = **即時発動**（%.1fm）"),
		       *Taker->GetName(), KindName(Kind), BestD);
		Destroy();
		return;
	}

	if (LifeT >= V63::KS_GroundLifeSec)
	{
		UE_LOG(LogTemp, Log, TEXT("[KS] 消滅 %s（%.0fs 未取得）"), KindName(Kind), LifeT);
		Destroy();
	}
}
