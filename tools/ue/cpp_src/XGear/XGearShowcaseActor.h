// XGearShowcaseActor — V-0 検品/巡回の展示体（AI 生成モデルの実スケール検品用）
//
// 2つのモードを1クラスで持つ（配置は 04_build_v0_field.py が行い、切替は XGearV0GameMode）:
//   bPatrol=false: Phase 2 整列検品（静止・足元にモデル ID 表示）
//   bPatrol=true : Phase 3 巡回（円周ウェイポイント等速・決定論的。NavMesh/知覚/追尾なし）
//
// コリジョン: 機体同士は Ignore（Ric 指定）。プレイヤーとの Clash 判定のみ有効 —
// スイープはオブジェクト型クエリ（ECC_Pawn）なので、応答が Ignore でも検出される。
// 位置は解析的（角度 = 開始角 + 速度/半径 × 経過時間）に決めるため積分発散・NaN の余地がない。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearPawn.h"   // FXGearClashParty
#include "XGearShowcaseActor.generated.h"

class UCapsuleComponent;
class UStaticMeshComponent;
class UTextRenderComponent;

UCLASS()
class XGEAR5_API AXGearShowcaseActor : public AActor
{
	GENERATED_BODY()

public:
	AXGearShowcaseActor();

	// 配置スクリプト（04_build_v0_field.py）が設定するプロパティ
	UPROPERTY(EditAnywhere, Category = "XGear")
	FString ModelKey;

	UPROPERTY(EditAnywhere, Category = "XGear")
	bool bPatrol = false;

	UPROPERTY(EditAnywhere, Category = "XGear", meta = (EditCondition = "bPatrol"))
	float PatrolRadiusM = 40.f;

	UPROPERTY(EditAnywhere, Category = "XGear", meta = (EditCondition = "bPatrol"))
	float PatrolStartAngleDeg = 0.f;

	// クラッシュ式の相手側因子（V-0 は検品用の既定値。docs/02 §2.1）
	UPROPERTY(EditAnywhere, Category = "XGear|Clash", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float FakeRPMn = 0.5f;

	// v8.1 設計変更3: 体当たり狩りの手応え（Mob が MobSpecs から設定。既定 1.0 = V-0 挙動不変）
	UPROPERTY(EditAnywhere, Category = "XGear|Clash", meta = (ClampMin = "0.8", ClampMax = "1.4"))
	float MobMassRel = 1.0f;

	UPROPERTY(EditAnywhere, Category = "XGear|Clash", meta = (ClampMin = "0.8", ClampMax = "1.2"))
	float MobEdgeSharpness = 1.0f;

	// ---- F-1 ポイントエネミー化（v6.0 / 既定 false = V-0 検品挙動は完全不変） ----
	UPROPERTY(EditAnywhere, Category = "XGear|F1")
	bool bDestructible = false;

	UPROPERTY(EditAnywhere, Category = "XGear|F1", meta = (ClampMin = "1.0"))
	float HealthMax = 200.f;

	UPROPERTY(EditAnywhere, Category = "XGear|F1", meta = (ClampMin = "0"))
	int32 DropCrystals = 2;              // 撃破時のクリスタル drop 数（価値勾配 = docs/16 §3.2）

	void TakeVSDamage(float HpAmount);   // 敗北クラッシュで削れ、0 で drop → F1EnemyRespawnSec 後に再出現

	FXGearClashParty MakeParty() const;

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UTextRenderComponent> Label;
	// TextRender は裏から見ると鏡文字になる（不具合3）→ 逆向きの2枚目でどの方向からも読めるようにする
	UPROPERTY(VisibleAnywhere) TObjectPtr<UTextRenderComponent> LabelBack;

private:
	float SpeedMps = 0.f;      // BeginPlay で XGearTuning::V0PatrolSpeedMps(ModelKey) から確定（直値禁止）
	float ElapsedSec = 0.f;
	float BaseZ = 0.f;
	float Health = 0.f;
	// 🔴 v62-16 ■3: 親のタイマーで表示が戻るとき、派生が位置/状態を戻すためのフック。
	//   既定は何もしない（従来挙動と同一）。
	virtual void OnShowcaseRespawn() {}
public:
	// v62-16 ■3 第2次: 診断用（親の再出現タイマーの実値）
	float GetShowcaseRespawnTimer() const { return RespawnTimer; }
protected:
	float RespawnTimer = 0.f;
};
