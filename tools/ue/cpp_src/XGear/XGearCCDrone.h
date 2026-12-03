// XGearCCDrone — 追尾ドローン（完成フェーズ 段 4 波 3・docs/89 §4.4 オペレーター E ★）。
//   サーバーが出して動かす（規則 = XGearCCSkills.cpp の TickDrones）。全員に配る（位置 = エンジンの動きの複製）。
//   当たり = WorldDynamic の球（機体は通り抜ける・弾の線は当たる = 撃てば落ちる）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearCCDrone.generated.h"

class AXGearCCPawn;
class USphereComponent;

UCLASS()
class AXGearCCDrone : public AActor
{
	GENERATED_BODY()
public:
	AXGearCCDrone();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(Replicated) int8 Team = 0;
	UPROPERTY(Replicated) bool bAttached = false;   // 張り付いている（見え）
	// ---- サーバーの側 ----
	TWeakObjectPtr<AXGearCCPawn> Owner0, Target;
	float HP = 150.f;
	float ChaseT = 0.f, AttachT = 0.f;
	float HitAcc = 0.f, HitAccT = 0.f;   // P1 VFX 第 2 段: 当たりの知らせ（持ち主へ）を 0.5 秒ごとにまとめて送る（サーバーだけ・複製しない）

	UPROPERTY() TObjectPtr<USphereComponent> Ball;
};
