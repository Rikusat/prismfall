// XGearPickup — 縦切り V1 の拾得物（クリスタル / コア・シャード）
//
// 🔴 v45.1（Ric 裁定 2026-08-28 案B）: **クリスタルは全廃**（レベル配置 75 + 撃破/道場/
//   ショーケース drop の全スポーン源を撤去。フィールド拾得物 = セムテックス + 承認済み
//   アイテム枠のみ）。クラスと bShard=false 分岐は**シャードの器として存続**（撤去の
//   機械証明 = t=10 拾得物ゲート + 球 census が「クリスタル 0」を毎回主張する）。
// クリスタル: HP+40 / Energy+15 / RPMn+0.05 / スコア+5（docs/02 §9 crystal_*）。取得後 20s で再出現。
// シャード  : Q-E 凍結中の drop 読み替え（docs/15 §3・Ric 承認）。Energy+20 / スコア+5。
//             性能移転なし（R-2 安全側）。blade_decay_sec 15s で自然消滅。
// メッシュはエンジン球（アセットスコープを GM_EVO_01 + WARDEN の2つに固定するため = Ric 指定）。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearPickup.generated.h"

class USphereComponent;
class UStaticMeshComponent;

UCLASS()
class XGEAR5_API AXGearPickup : public AActor
{
	GENERATED_BODY()

public:
	AXGearPickup();

	UPROPERTY(EditAnywhere, Category = "XGear")
	bool bShard = false;    // false=クリスタル / true=コア・シャード

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;
	virtual void NotifyActorBeginOverlap(AActor* OtherActor) override;

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> Sphere;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;

private:
	float RespawnTimer = 0.f;   // クリスタル: 取得後の再出現待ち
	float LifeTimer = 0.f;      // シャード: 消滅までの残り
	void SetPickupActive(bool bActive);
};
