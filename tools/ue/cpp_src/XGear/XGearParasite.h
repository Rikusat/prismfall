// XGearParasite — E-1「まとわりつく敵」（v13 / docs/27 §E-1・実装順 E-3 → E-2 → **E-1**）
//
// 蟲毒評価 ★★★「呪いの経済」: 寄生は**押し付け合える**負債であり、
//   ① 拾った者は速度を失い ② **光って目立ち**（= Guardian と他者に見つかる）
//   ③ 相手にぶつければ手放せる。**運び屋**（わざと拾って敵に押し付ける）が戦術になる。
//
// 🔴 死の経路は執行のみ = 不変。寄生は**失速へ押す圧**であって殺す装置ではない
//    （消滅時の小ダメージも HP 下限 1 を割らない）。
// 対象: プレイヤー + 徘徊機体。**PE（Mob）には付かない**
//    （PE は「狩る対象」であって駆け引きの相手ではない = docs/27 の見解を採用）。
// 見た目: 参考画像1（蜂型）は後日。それまでエンジン球 + 専用発光材のプロキシ（スロット方式）。
//    【提案 V13-1】将来アセットは docs/00 の未生成 WASP 枠と統合し **MON_PARASITE_WASP** とする。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearParasite.generated.h"

class UPointLightComponent;
class USphereComponent;
class UStaticMeshComponent;

UCLASS()
class XGEAR5_API AXGearParasite : public AActor
{
	GENERATED_BODY()

public:
	AXGearParasite();

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;
	virtual void NotifyActorBeginOverlap(AActor* OtherActor) override;

	UPROPERTY(EditAnywhere, Category = "XGear")
	FString SpawnTag = TEXT("FIELD");

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> Sphere;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Glow;
	// v46.1 球体禁止法: トゲ 14 本（球として読めない輪郭）
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Spikes;

private:
	float RespawnTimer = 0.f;
	float Phase = 0.f;
	FVector HomeLoc = FVector::ZeroVector;
	void SetParasiteActive(bool bActive);
};
