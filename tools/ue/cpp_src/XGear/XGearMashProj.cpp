// XGearMashProj — v48 §4 マッシュ弾（docs/48）
#include "XGearMashProj.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

namespace
{
// ITEM_MASH_01 uasset（02 KEYS 登録済み・v48）。無ければ赤白プロキシで続行（[MASH] ログで機械判別）
UStaticMesh* ResolveMashMesh()
{
	static bool bLoaded = false;
	static UStaticMesh* Cached = nullptr;
	if (bLoaded)
	{
		return Cached;
	}
	bLoaded = true;
	const TCHAR* P = TEXT("/Game/XGear/AI/ITEM_MASH_01/ITEM_MASH_01_ai/StaticMeshes/"
	                      "ITEM_MASH_01_ai.ITEM_MASH_01_ai");
	if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, P))
	{
		SM->AddToRoot();   // 不具合39 規約: プロセス寿命キャッシュは GC ルート固定
		const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
		UE_LOG(LogTemp, Warning,
		       TEXT("[MASH] glb 弾体 ITEM_MASH_01 uasset 実測 資産寸=(%.2f, %.2f, %.2f)m → "
		            "ランタイム正規化 %.2fm（原色維持 = 赤/白が識別色・無彩色規約の対象外）"),
		       Span.X, Span.Y, Span.Z, V48::MashSpanM);
		Cached = SM;
		return SM;
	}
	UE_LOG(LogTemp, Warning, TEXT("[MASH] glb なし → 赤白プロキシで続行（02 の取込を確認）"));
	return nullptr;
}
}   // namespace

AXGearMashProj::AXGearMashProj()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	SetRootComponent(Body);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Body->SetStaticMesh(Cube.Object);
	}
}

void AXGearMashProj::Init(AXGearPawn* InShooter, const FVector& Dir)
{
	Shooter = InShooter;
	Vel = Dir.GetSafeNormal() * V48::MashProjMps * M2CM;
	LifeMax = V48::MashRangeM / FMath::Max(1.f, V48::MashProjMps);
	if (UStaticMesh* SM = ResolveMashMesh())
	{
		Body->SetStaticMesh(SM);
	}
	else if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(
			this, FLinearColor(1.5f, 0.12f, 0.10f), 0.8f))
	{
		Body->SetMaterial(0, Mid);   // プロキシ = 赤ブロック（識別色。glb は原色のまま）
	}
	const FVector Span = Body->GetStaticMesh()
		? FVector(Body->GetStaticMesh()->GetBounds().BoxExtent * 2.f / M2CM) : FVector(1.f);
	const float MaxAxis = FMath::Max3(Span.X, Span.Y, Span.Z);
	Body->SetWorldScale3D(FVector(V48::MashSpanM / FMath::Max(0.01f, MaxAxis)));
}

void AXGearMashProj::Tick(float Dt)
{
	Super::Tick(Dt);
	LifeT += Dt;
	// 直進 + 回転（赤白が飛んでいるのが読める = §2b.2 の視認可能）
	SetActorLocation(GetActorLocation() + Vel * Dt);
	Body->AddLocalRotation(FRotator(0.f, 620.f * Dt, 260.f * Dt));
	// 命中 = 機体のみ（PE/Guardian/王/ドローンは対象外 = クラス走査が構造的に保証）
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P == Shooter.Get() || P->IsDying())
		{
			continue;
		}
		if (FVector::Dist(P->GetActorLocation(), GetActorLocation()) / M2CM <= V48::MashHitRM)
		{
			P->ApplyMash(Vel.GetSafeNormal(),
			             Shooter.IsValid() ? *Shooter->GetName() : TEXT("?"));
			AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
			                             FLinearColor(1.5f, 0.25f, 0.2f), 0.8f);
			Destroy();
			return;
		}
	}
	if (LifeT >= LifeMax)
	{
		// 射程限界 = 小さな赤白の散り（射程が見える = 射程花火の文法）
		AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
		                             FLinearColor(1.2f, 0.4f, 0.35f), 0.35f);
		Destroy();
	}
}
