// XGearCCWall — 結晶の壁（完成フェーズ 段 4 波 2・docs/89 §4.2 ディフェンダー Q ★）。
//   サーバーが置く・全員に配る。節 5 枚（1 枚 = 幅 2.8 × 厚さ 1.2 × 高さ 5 m）。当たり = WorldStatic（機体・弾・見通しが止まる）。
//   配る物 = 位置と向き（出すときに 1 回）・固まる時刻・崩れる時刻・節の生死 5 ビット・節の HP の段（見え）。
//   当たりの入り切り = サーバーの時刻。クライアントの自機はサーバーより先を踏んでいる分（控えの数 × 刻み）だけ早く固める。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearCCWall.generated.h"

class AXGearCCPawn;
class UBoxComponent;
class UStaticMeshComponent;

UCLASS()
class AXGearCCWall : public AActor
{
	GENERATED_BODY()
public:
	AXGearCCWall();
	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	static constexpr int32 NodeN = 5;
	UPROPERTY(Replicated) float SolidTime = 0.f;   // 固まるサーバーの時刻（置いた時刻 + 前触れ 0.4 + 生える 0.6）
	UPROPERTY(Replicated) float EndTime = 0.f;     // 崩れるサーバーの時刻
	UPROPERTY(Replicated) uint8 Mask = 31;         // 節の生死（ビット i = 節 i が在る）
	UPROPERTY(Replicated) uint8 Hp8[5];            // 節の HP の段（0〜255 = 見え）
	UPROPERTY(Replicated) int8 Team = 0;           // 置いた側（味方の弾は止まるが削らない）

	// ---- サーバーの側 ----
	float NodeHP[5];
	bool bMaskDecided = false;                     // 生え始め（固まる 0.6 秒前）に、機体と重なる節を落とした
	void ServerInit(int32 InTeam, float InSolidTime, float InEndTime, uint8 InMask);
	float DamageNode(const UPrimitiveComponent* Comp, float Amount, int32 FromTeam, bool& bOutBroke);   // 削った量を返す

	// 置き場（サーバーと、手元の下見が同じ関数を使う）。Aim = 撃つ向き（世界のヨー・ピッチ）。置けない = false
	static bool FindPlace(UWorld* W, const AXGearCCPawn* P, float AimYawDeg, float AimPitchDeg, bool bVertical, FVector& OutCenter, float& OutYawDeg, uint8& OutMask);
	static FVector NodeOffsetCm(int32 i, float YawDeg);   // 節 i の中心（壁の中心から・床の高さ）

private:
	UPROPERTY() TArray<TObjectPtr<UBoxComponent>> Boxes;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Slabs;
	int32 SolidState[5] = { -1, -1, -1, -1, -1 };
	bool bMatInit = false;
};
