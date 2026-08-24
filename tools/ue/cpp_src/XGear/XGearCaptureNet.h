// XGearCaptureNet.h — v35 電磁ネット（正典 = docs/36 §2。狩り = 捕獲 = 収入の動詞）
// 右クリックで射出。**PE のみ**捕獲（機体・Guardian・王には無効 = 素通り・陰性対照で機械証明）。
// 捕獲判定 = ネットサイズ ≥ PE の差し渡し（evo 連動）。サイズ不足は弾かれるだけ（ペナルティなし）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearCaptureNet.generated.h"

class UStaticMeshComponent;
class AXGearPawn;

// docs/36 §7: [NET] 検証の勘定（セッション終了時に LogVerification が吐く）
struct FNetStats
{
	int32 Fired = 0;
	int32 Captures = 0;          // 捕獲成立
	int32 SizeRefusals = 0;      // サイズ不足（成立と不足の両方を数える = §7）
	int32 CdRefusals = 0;        // CD 中の右クリック
	int32 PassThroughGear = 0;   // 陰性対照: 機体を素通りした edge 数
	int32 PassThroughGuard = 0;  // 陰性対照: Guardian を素通りした edge 数
	float ScoreSum = 0.f;        // 捕獲スコア合計（経済の連続性 §7 の分子）
	void Reset() { *this = FNetStats(); }
};

namespace XGearNet
{
	FNetStats& Stats();
	void LogVerification(float SessionSec);
	// スロット方式: registry = data/capture_nets.txt（STD_PROXY = 球プロキシ 0.5m。
	// NET_01_std.glb 到着後はコード変更なしで差し替え = docs/36 §2 アセット方針）。
	// 🔴 不具合39 規約: キャッシュは AddToRoot で GC 整合を取る（docs/34 §9）
	UStaticMesh* ResolveNetMesh(bool& bOutGlb);
}

UCLASS()
class AXGearCaptureNet : public AActor
{
	GENERATED_BODY()

public:
	AXGearCaptureNet();
	// Dir = 射出方向 / NetSizeM = このネットの捕獲上限（evo 連動 = 射手が渡す）
	void Init(AXGearPawn* InShooter, const FVector& Dir, const FLinearColor& InTint, float InNetSizeM);
	virtual void Tick(float Dt) override;
	FVector GetVelDir() const { return Vel.GetSafeNormal2D(); }   // v36 格子テストの実測用
	float GetLifeT() const { return LifeT; }

private:
	// v36（docs/37 §1b）: 網の展開シーケンス（射出スピン → 展開 0.15s → 包む 0.25s → 吸収/霧散）
	void StartDeploy(class AXGearMob* Target);
	void UpdateNetStrips(float WrapK);   // ワイヤ傘の端点更新（サイズ = 見た目 = 判定の三一致）
	void ResolveDeploy();                // 包み終わり = 捕獲 or 弾かれの実行
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Strips;   // 網の骨（エミッシブ・ワイヤ）
	TWeakObjectPtr<AXGearPawn> Shooter;
	TWeakObjectPtr<class AXGearMob> DeployTarget;
	FLinearColor Tint = FLinearColor::White;
	FVector Vel = FVector::ZeroVector;
	FVector DeployFw = FVector::ForwardVector;
	float NetSizeM = 0.f;
	float LifeT = 0.f;
	int32 Phase = 0;              // 0=飛行（スピン） 1=展開 2=包む
	float PhaseT = 0.f;
	bool bWillCapture = false;    // 判定はサイズで確定済み・実行は包み終わりに
	float MinPeDistM = 1e9f;      // 計器: PE への最接近（外れ弾の分布 = 刃の MinHomDist と同法）
	FString MinPeName;
	TSet<uint32> PassedGears;
	TSet<uint32> PassedGuards;
};
