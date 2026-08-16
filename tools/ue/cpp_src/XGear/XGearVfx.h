// XGearVfx — v8 動画準拠ビジュアル（docs/21 / xgear.VisualV8 ゲート・アセット最小依存）
//
//  AXGearShardBurst    : 執行/撃破の「結晶片の雲」（G-4）。ISM 1 draw + 点光源のコア閃。
//                        3段 = コア閃(0.15s) → 破片放射(急減速) → 滞留フェード(〜2s)。
//  UXGearTrailComponent: 速度光軌跡（G-7）。エミッシブ実メッシュのリボン = 鏡面床に映る
//                        （DrawDebug 線は反射に出ないため不採用 = docs/21 G-7 の要件）。
//
// マテリアルは 07_build_field.py が作る M_XG_Glow（GlowColor パラメータ）を soft-load。
// 見つからないマップ（VSlice/V0 等）では静かに無効化（挙動不変の保証）。

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GameFramework/Actor.h"
#include "XGearVfx.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;

UCLASS()
class XGEAR5_API AXGearShardBurst : public AActor
{
	GENERATED_BODY()

public:
	AXGearShardBurst();
	virtual void Tick(float DeltaSeconds) override;

	// 陣営色（自機=青 / 敵=赤 / Guardian 執行=被執行者の色）と体格スケール
	void Init(const FLinearColor& Color, float ScaleMul);

	// 便利スポーン（VisualV8 off / マテリアル不在なら何もしない）。戻り = 発火したか
	static bool SpawnBurst(UWorld* World, const FVector& Loc, const FLinearColor& Color,
	                       float ScaleMul = 1.f);

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Shards;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Flash;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mid;

	TArray<FVector> Vel;       // cm/s
	TArray<FRotator> SpinRate; // deg/s
	TArray<float> BaseScale;
	float LifeT = 0.f;
	float ScaleK = 1.f;
};

UCLASS(ClassGroup = (XGear))
class XGEAR5_API UXGearTrailComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UXGearTrailComponent();
	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType,
	                           FActorComponentTickFunction* ThisTickFunction) override;

	void SetTrailColor(const FLinearColor& Color);

private:
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Ribbon;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mid;

	TArray<double> BornAt;     // instance index → 発生時刻（リングバッファ）
	FVector LastP = FVector::ZeroVector;
	float AccT = 0.f;
	int32 Head = 0;
	bool bReady = false;
};

// v9.1 改善（Ric 指示）: 床のサイリウム粒 = 路面マーカー（エアライドの高速感の基準点）。
// 決定論リング配置・ゾーン色 4 層 ISM・接地トレース・弱発光（v8.1 光量基準）。VisualV8 ゲート。
UCLASS()
class XGEAR5_API AXGearGroundDots : public AActor
{
	GENERATED_BODY()

public:
	AXGearGroundDots();
	virtual void BeginPlay() override;

private:
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> DotLayers;   // ⚠ Layers は AActor 既存名
};

// 共有ヘルパ（Vfx 内部 + Pawn の underglow が使う）
UMaterialInstanceDynamic* XGearMakeGlowMid(UObject* Outer, const FLinearColor& Color, float GlowK);
