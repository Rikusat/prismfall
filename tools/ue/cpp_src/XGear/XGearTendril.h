// XGearTendril — 王の触手（`KING_TENDRIL` / 正典 docs/30 §4.3）
//
// 🔴 設計の核（docs/30 K-0.3）: これは**新しい脅威ではなく、管轄拡大の可視的な身体**である。
//    収束期（360→480s / 管轄 ×2.8）はそれまで「不可視のパラメータが縮むだけ」で体感にならなかった。
//    触手は管轄境界から生え、拡大と同じ速度で外へ広がることで、**中立地帯が物理的に消える**。
//    足し算ではなく、既存ルールのレンダリングである（Ric 懸念「単にお邪魔虫が増えるだけ」への回答）。
//
// 🔴 死の経路は不変（docs/30 K-0.1）: 接触は **王による執行** = `ExecuteKill` を通す。
//    HP を削らない・新しい経済を作らない。Guardian は王の代理、王自身も執行者。
//
// 🔴 §2b.2（予告なき即死の禁止）は絶対（K-0.2）: 予告 **1.6s**（根の光 1.0 + 隆起 0.6）を必ず持ち、
//    さらに **機体から 12m 以内には生えない**。生成側の通路保証（幅 8m）は GameMode が担う。
//
// 見た目: アセット未生成のため**プロキシ（エンジンの円柱）**。発注仕様は docs/17 §5。
//    差し替えは `SetTendrilMesh()` 1 箇所（スロット方式）。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearTendril.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;

UENUM()
enum class ETendrilState : uint8
{
	Root,      // 予告① 地面に根の光（1.0s）
	Swell,     // 予告② 隆起（0.6s）
	Grow,      // 伸長（0.4s）— 半分を超えたら致死
	Stand,     // 直立（6.0s）— 致死
	Retract,   // 退去（0.8s）
};

UCLASS()
class XGEAR5_API AXGearTendril : public AActor
{
	GENERATED_BODY()

public:
	AXGearTendril();
	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;

	// 生成側（GameMode）が付ける来歴。ログの突合用（どの管轄の拡大で生えたか）
	UPROPERTY(EditAnywhere, Category = "XGear|King")
	FString SpawnTag = TEXT("JUR");

	// 現在の高さ比（0..1）。GameMode の通路判定は「致死になっている本」だけを障害物とみなす
	float HeightFrac() const;
	bool IsLethal() const;
	bool IsExpiring() const { return State == ETendrilState::Retract; }

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Glow;

	ETendrilState State = ETendrilState::Root;
	float StateT = 0.f;
	float BaseZ = 0.f;
	// v24: 受領アセット（根元原点）とプロキシ（中心原点）を切り替える
	bool bProxyMesh = true;
	float MeshScaleK = 1.f;
	float VarYaw = 0.f, VarScale = 1.f;   // 変種 1 種を決定論的に散らす
	UPROPERTY() TObjectPtr<class UPointLightComponent> RootFx = nullptr;
	bool bHitLogged = false;

	void SetState(ETendrilState S);
	void ApplyVisual();
};
