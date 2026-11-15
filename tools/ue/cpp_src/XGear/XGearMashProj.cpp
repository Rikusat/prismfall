// XGearMashProj — v48 §4 マッシュ弾 → 🔴 v51 §1（docs/50）**巨大壁の射出**へ改訂
//   「巨大壁（横 = 機体 3 個分・縦 = 2.5 個分）で相手を押しのけ、邪魔を排除する」
//   弾体 = ITEM_MASH_02（石像 = §6b 受け入れ）を壁スケール 4.0×3.4m へ。
//   進路上の**全機体**を押しのける（複数同時 = 面の排除・壁は貫通して飛び続ける）。
//   PE/Guardian/王/ドローンはすり抜け（クラス走査が構造的に保証）。
//   §6b 夜間視認: 石像は暗色 → **エッジ発光バー**（自機色 tint）で「夜に壁が読める」。
#include "XGearMashProj.h"
#include "XGearGTProbe.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

namespace
{
// ITEM_MASH_02 uasset（02 KEYS v51 更新済み）。無ければプロキシ壁で続行（[MASH] ログで機械判別）
UStaticMesh* ResolveMashMesh()
{
	static bool bLoaded = false;
	static UStaticMesh* Cached = nullptr;
	if (bLoaded)
	{
		return Cached;
	}
	bLoaded = true;
	const TCHAR* P = TEXT("/Game/XGear/AI/ITEM_MASH_02/ITEM_MASH_02_ai/StaticMeshes/"
	                      "ITEM_MASH_02_ai.ITEM_MASH_02_ai");
	if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, P))
	{
		SM->AddToRoot();   // 不具合39 規約: プロセス寿命キャッシュは GC ルート固定
		const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
		UE_LOG(LogTemp, Warning,
		       TEXT("[MASH] 壁弾体 ITEM_MASH_02（石像）実測 資産寸=(%.2f, %.2f, %.2f)m → "
		            "壁スケール %.1f×%.1fm（機体比 %.2f×%.2f = 3×2.5 設計 = docs/50 §1 の機械検証）"),
		       Span.X, Span.Y, Span.Z, V51::WallWM, V51::WallHM,
		       V51::WallWM / 1.35f, V51::WallHM / 1.35f);
		Cached = SM;
		return SM;
	}
	UE_LOG(LogTemp, Warning, TEXT("[MASH] glb なし → プロキシ壁で続行（02 の取込を確認）"));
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
	// 🔴 v163 §1: **壁が実際に生まれた**地点で数える（呼べた、ではない）。
	if (InShooter) { ++InShooter->KsEffectTally[1]; }
	Shooter = InShooter;
	const FVector D2 = Dir.GetSafeNormal2D();
	Vel = D2 * V51::WallMps * M2CM;
	LifeMax = V51::WallRangeM / FMath::Max(1.f, V51::WallMps);
	SetActorRotation(D2.Rotation());   // ローカル X = 進行 / Y = 横 / Z = 縦（薄い面が正面）
	if (UStaticMesh* SM = ResolveMashMesh())
	{
		Body->SetStaticMesh(SM);
	}
	const FVector Span = Body->GetStaticMesh()
		? FVector(Body->GetStaticMesh()->GetBounds().BoxExtent * 2.f / M2CM) : FVector(1.f);
	// 石像の実軸（X=奥行 0.25 / Y=幅 0.81 / Z=高 0.98 実測）→ 壁寸法へ軸別スケール
	Body->SetWorldScale3D(FVector(
		FMath::Clamp(0.9f / FMath::Max(0.01f, Span.X), 0.5f, 4.f),   // 奥行 ≈0.9m（量感）
		V51::WallWM / FMath::Max(0.01f, Span.Y),
		V51::WallHM / FMath::Max(0.01f, Span.Z)));
	// §6b 夜間視認: 壁の縁 4 本のエッジ発光バー（新規ライトなし = v30 規律・自機系の青 tint）
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, FLinearColor(0.35f, 0.55f, 2.0f), 2.6f);
	if (Cube && Mid)
	{
		const float HW = V51::WallWM * 0.5f * M2CM;
		const float HH = V51::WallHM * 0.5f * M2CM;
		const struct { FVector Pos; FVector Scale; } Bars[4] = {
			{FVector(0.f, 0.f,  HH), FVector(0.06f, V51::WallWM, 0.05f)},
			{FVector(0.f, 0.f, -HH), FVector(0.06f, V51::WallWM, 0.05f)},
			{FVector(0.f,  HW, 0.f), FVector(0.06f, 0.05f, V51::WallHM)},
			{FVector(0.f, -HW, 0.f), FVector(0.06f, 0.05f, V51::WallHM)},
		};
		for (int32 i = 0; i < 4; ++i)
		{
			UStaticMeshComponent* B = NewObject<UStaticMeshComponent>(this);
			B->SetupAttachment(GetRootComponent());
			B->RegisterComponent();
			B->SetStaticMesh(Cube);
			B->SetMaterial(0, Mid);
			B->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			B->SetCastShadow(false);
			// 石像の軸別スケールに歪まされない: 位置・スケールとも絶対系で置き、毎 Tick 追従は
			// 親 transform（回転・移動）に任せる → 相対位置 = 親スケールで割った値
			B->SetUsingAbsoluteScale(true);
			B->SetWorldScale3D(Bars[i].Scale);
			const FVector PS = Body->GetComponentScale();
			B->SetRelativeLocation(FVector(Bars[i].Pos.X / FMath::Max(0.01f, PS.X),
			                               Bars[i].Pos.Y / FMath::Max(0.01f, PS.Y),
			                               Bars[i].Pos.Z / FMath::Max(0.01f, PS.Z)));
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[MASH] 壁射出 %s: %.1f×%.1fm / %.0fm/s / 射程 %.0fm（複数機押しのけ = 面の排除）"),
	       Shooter.IsValid() ? *Shooter->GetName() : TEXT("?"),
	       V51::WallWM, V51::WallHM, V51::WallMps, V51::WallRangeM);
}

void AXGearMashProj::Tick(float Dt)
{
	XGEAR_GT_SCOPE("MashProj.Tick");
	Super::Tick(Dt);
	LifeT += Dt;
	SetActorLocation(GetActorLocation() + Vel * Dt);
	// v51 §1: 壁の矩形に入った**全機体**を押しのけ、壁は貫通して飛び続ける（複数同時）。
	//   PE/Guardian/王/ドローン/バルーンはクラス走査の対象外 = すり抜けの構造保証
	const FVector Fw = Vel.GetSafeNormal();
	int32 NPushed = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P == Shooter.Get() || P->IsDying() || Pushed.Contains(P))
		{
			continue;
		}
		const FVector Rel = P->GetActorLocation() - GetActorLocation();
		const float AlongM = FVector::DotProduct(Rel, Fw) / M2CM;
		const FVector LatV = Rel - Fw * FVector::DotProduct(Rel, Fw);
		const float LatYM = FVector(LatV.X, LatV.Y, 0.f).Size() / M2CM;
		const float LatZM = FMath::Abs(Rel.Z) / M2CM;
		if (FMath::Abs(AlongM) <= 1.2f && LatYM <= V51::WallWM * 0.5f + 0.7f
		    && LatZM <= V51::WallHM * 0.5f + 0.5f)
		{
			P->ApplyMash(Fw, Shooter.IsValid() ? *Shooter->GetName() : TEXT("?"));
			Pushed.Add(P);
			++NPushed;
			// v53 §4b: 石像壁の着弾は**石片**が散る（火花ではない = 材が語る素材の違い）
			AXGearShardBurst::SpawnBurst(GetWorld(), P->GetActorLocation(),
			                             FLinearColor(0.9f, 0.9f, 1.2f), 0.6f, nullptr, 35.f, 1.f,
			                             EXGearSparkKind::Stone);
		}
	}
	if (NPushed > 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[MASH] 壁が %d 機を押しのけ（累計 %d / 壁は貫通続行）"),
		       NPushed, Pushed.Num());
	}
	if (LifeT >= LifeMax)
	{
		AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
		                             FLinearColor(0.8f, 0.8f, 1.0f), 0.6f, nullptr, 35.f, 1.f,
		                             EXGearSparkKind::Stone);
		UE_LOG(LogTemp, Log, TEXT("[MASH] 壁消滅（射程 %.0fm 到達・押しのけ計 %d 機）"),
		       V51::WallRangeM, Pushed.Num());
		Destroy();
	}
}
