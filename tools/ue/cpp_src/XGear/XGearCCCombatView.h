// XGearCCCombatView — 見せ弾（完成フェーズ 段 3・docs/86 N-7）。各クライアントの手元だけ（複製しない）。
//   🔴 当たりもダメージも持たない。線の当たりは「どこで消えるか」と「手元では当たって見えたか」（T3 の数）のためだけ。
//   描き方 = 1 枚の手続きメッシュに、弾ごとにカメラへ向いた細長い四角（光る材 M_XG_VertexEmissive）= 灯を足さない（軽さ）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearCCCombatView.generated.h"

class AXGearCCPawn;
class UProceduralMeshComponent;
class UMaterialInstanceDynamic;

UCLASS()
class XGEAR5_API AXGearCCCombatView : public AActor
{
	GENERATED_BODY()

public:
	AXGearCCCombatView();
	virtual void Tick(float DeltaSeconds) override;
	static AXGearCCCombatView* Get(UWorld* W);   // 無ければ生む（描かないサーバーでは生まない = nullptr）
	void AddShot(AXGearCCPawn* Shooter, const FVector& Origin, const FVector& BaseDir, int32 Weapon);
	int64 LocalShots = 0, LocalHits = 0;         // 手元の自機の見せ弾: 撃った数・敵の機体に当たって見えた数（T3）

private:
	struct FTracer { FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; int32 Weapon = 0, Team = 0; bool bLocalOwn = false; TWeakObjectPtr<AXGearCCPawn> Shooter; };
	struct FFlash { FVector Pos = FVector::ZeroVector; float T = 0.f; int32 Team = 0; float R = 60.f; };
	TArray<FTracer> Tracers;
	TArray<FFlash> Flashes;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Mesh;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mid;
	bool bHadGeom = false;
	// 🔴 段 6 c: 状態の効果を出した時刻（機体ごと）・もう効果を出した区画（位置と終わりの時刻の鍵）
	TMap<TWeakObjectPtr<AXGearCCPawn>, float> VfxStatusNext;
	TSet<uint32> VfxSeenFields;
	int32 VfxFoeSeenN = 0, VfxFoeHiddenN = 0, VfxFoeHiddenShownN = 0, VfxFoeSkippedN = 0;   // 監査 段 6 c B-1 の計器
	float VfxLosLogT = -99.f;
	TArray<TArray<FVector>> BridgeMarkPts;   // 🔴 段 6（17 項の 17）: 倒れてくる先の床の印の点（橋ごと・1 回だけ作る）
	bool bBridgeMarkBuilt = false, bBridgeMarkLogged = false;
};
