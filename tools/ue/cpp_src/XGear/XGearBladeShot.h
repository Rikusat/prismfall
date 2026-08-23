// XGearBladeShot.h — v34 ブレードシュート（正典 = docs/34）
// 「狩り」と「決闘」を別の動詞にする: 狩り = 射撃（本クラス）/ 決闘 = 体当たり（従来）。
// 刃は **PE 専用**（機体・Guardian・王・turf ball には無効 = すり抜け。陰性対照カウンタで機械証明）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearBladeShot.generated.h"

class UStaticMeshComponent;
class AXGearPawn;

// v34 §4: [BLADE] 検証の勘定（セッション終了時に LogVerification が吐く）
struct FBladeStats
{
	int32 Fired = 0;
	int32 Hits = 0;
	int32 Kills = 0;
	int32 DryRefusals = 0;       // 失速圏（RPMn<0.35）の射出拒否
	int32 PassThroughGear = 0;   // 陰性対照: 機体を素通りした edge 数（当てない、が仕様）
	int32 PassThroughGuard = 0;  // 陰性対照: Guardian を素通りした edge 数
	float RpmSpent = 0.f;        // 消費 RPMn 合計（設計値 = Fired × BLADE_RpmCost の検算）
	void Reset() { *this = FBladeStats(); }
};

namespace XGearBlade
{
	FBladeStats& Stats();
	void LogVerification(float SessionSec);
	// §1b スロット方式: 弾体メッシュの解決（registry = data/blade_shots.txt。
	// STD_PROXY ならプロキシ（エンジン Cone の細長シルエット）。glb 到着後はコード変更なしで差し替え）
	UStaticMesh* ResolveBladeMesh(bool& bOutGlb);
}

UCLASS()
class AXGearBladeShot : public AActor
{
	GENERATED_BODY()

public:
	AXGearBladeShot();
	// Dir = 射出方向（正規化）/ InHoming = ロック中のみ（緩誘導・PE のときだけ有効）
	void Init(AXGearPawn* InShooter, const FVector& Dir, const FLinearColor& InTint, AActor* InHoming);
	virtual void Tick(float Dt) override;

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
	TWeakObjectPtr<AXGearPawn> Shooter;
	TWeakObjectPtr<AActor> Homing;
	FLinearColor Tint = FLinearColor::White;
	FVector Vel = FVector::ZeroVector;
	float LifeT = 0.f;
	float MinHomDistM = 1e9f;   // 診断: 誘導対象への最接近（外れ弾の分布を実測する）
	TSet<uint32> PassedGears;    // 陰性対照の edge 検知（1 機 1 回）
	TSet<uint32> PassedGuards;
};
