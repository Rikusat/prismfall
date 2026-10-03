// XGearCrownbearer.h — 🔴 v73 / docs/62 §3「冠持ち（CROWNBEARER）」
//
// 王と同系の結晶意匠を持つ、**王の冠を運ぶ従者**。寸法 6m（王 16m の従属を寸法で示す）。
// 🔴 **倒さない。剥ぎ取る**（§3.3）— 冠の欠片 3 つを射撃で落とし、ネット捕獲で回収する。
//   死の経路 = 執行のみ は不変（冠持ちは誰も殺さず、誰にも殺されない）。
// 出現 2:00 / 退去 3:00（60s）。3 つすべて剥がされると時間前でも退去する。
// 🔴 出現中は**雑魚 PE のみ**退去する。ガーディアンと Luna は残る（監視者は常在・§3.4）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearCrownbearer.generated.h"

class AXGearKingOrb;

UCLASS()
class XGEAR5_API AXGearCrownbearer : public AActor
{
	GENERATED_BODY()

public:
	AXGearCrownbearer();

	// アリーナ中央の地面を渡して出現させる（王と同じ作法）
	static AXGearCrownbearer* Spawn(UWorld* W, const FVector& CenterGround);

	virtual void Tick(float Dt) override;

	FVector BodyLoc() const { return GetActorLocation(); }
	int32 LiveShardCount() const;
	// ショットが欠片に当たったか（XGearShotProj が全冠持ちを走査して呼ぶ）
	bool TryShootShard(const FVector& A, const FVector& B, AActor* Shooter);
	// bot の狙撃用: From に最も近い生存欠片。無ければ false（🔴「撃てるのは Ric だけ」にしない）
	bool NearestShardLoc(const FVector& From, FVector& OutLoc) const;
	// 欠片が割れた → 落下して**金L 級**の捕獲 Mob になる（宝珠 → 金XL の既存経路を流用・§3.5）
	void OnShardBroken(AXGearKingOrb* Shard);
	// 🔴 v75 §2: bot が欠片へ撃った**試行**を数える（率の分母）
	void NoteShotAttempt() { ++ShotN; }

protected:
	virtual void BeginPlay() override;
	void SpawnShards();
	void Retire(const TCHAR* Why);

	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Body = nullptr;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> BodyMid = nullptr;
	UPROPERTY() TObjectPtr<class UPointLightComponent> Lit = nullptr;
	UPROPERTY() TArray<TObjectPtr<AXGearKingOrb>> Shards;

	FVector CenterGroundW = FVector::ZeroVector;
	float LifeT = 0.f;
	int32 ShardsBroken = 0;
	// 🔴 v75 §2: 率を論じる前に**分母**を持つ（docs/56 = v74 の教訓）
	int32 ShotN = 0;       // 欠片へ向けて撃たれた回数（試行）
	int32 HitN = 0;        // うち命中した回数
	int32 ContestN = 0;    // 同じ欠片を別の機体が続けて撃った回数（競合）
	TWeakObjectPtr<AXGearKingOrb> LastHitShard;
	TWeakObjectPtr<AActor> LastHitBy;
	bool bRetired = false;
	float LogT = 0.f;
};
