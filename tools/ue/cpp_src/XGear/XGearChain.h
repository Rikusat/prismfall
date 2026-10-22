#pragma once
// 🔴 v106 / docs/63 §3.1 改訂: **這い寄る鎖**（CHAIN_01）— キルストリーク最上段（19pt）。
//
//   召喚で**地を這い**、最も近い敵機へ追尾する。命中すると絡みつき、
//   🔴 **移動のみ不可（射撃は可）**。完全な無力化にしない = 撃てる余地を残す
//   （死の経路は**執行のみ**であり、抵抗の余地を残すのが本作の原則）。
//
//   🔴 **地を這うので段差・障害物で追尾に失敗することがある。これは欠陥ではなく性格**
//      （狐が追突に失敗するのと同型）。失敗を 0 にしようとしない。
//   🔴 **鎖は執行しない。** 拘束された機体の執行は既存の経路（他機による）のみ。
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearChain.generated.h"

class AXGearPawn;
class UStaticMeshComponent;
class UPointLightComponent;

UCLASS()
class XGEAR5_API AXGearChain : public AActor
{
	GENERATED_BODY()
public:
	AXGearChain();
	virtual void Tick(float Dt) override;
	void Setup(AXGearPawn* InOwner);

	// 🔴 v123 / docs/66 §4「発動中の状態が読めること（残り時間・対象・終了）」。
	//   状態は protected なので**読み取り専用の窓**だけを開ける（挙動は触らない）。
	AXGearPawn* PracSummoner() const { return Summoner.Get(); }
	AXGearPawn* PracTarget()   const { return Target.Get(); }
	float PracLifeT()  const { return LifeT; }
	float PracBoundT() const { return BoundT; }

	// 🔴 docs/43 §5a: **各行動枝に終了条件を持つ**。
	//   Seek  → 拘束成立 / 標的喪失 / 追跡超過
	//   Bound → 拘束の持続切れ（= 1 回で退去）
	//   Patrol→ 寿命切れ / 新しい標的を見つけたら Seek へ
	enum class EBranch : uint8 { Seek, Bound, Patrol };
	static const TCHAR* BranchName(EBranch B);

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Body = nullptr;
	UPROPERTY() TObjectPtr<UPointLightComponent> Lamp = nullptr;
	// 🔴 v107 §1: **節の継ぎ目に沿って並べる点光**（テクスチャは塗り替えない）。
	//   這うと光の列が波打ち、動きが遠くから読める。
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Segs;
	UPROPERTY() TWeakObjectPtr<AXGearPawn> Summoner;   // AActor::Owner と衝突するので改名
	UPROPERTY() TWeakObjectPtr<AXGearPawn> Target;

	EBranch Branch = EBranch::Seek;
	float LifeT = 0.f;        // 寿命
	float ChaseT = 0.f;       // 現在の標的を追っている時間
	float BoundT = 0.f;       // 拘束の残り
	float TravelM = 0.f;      // 🔴 **進んだ距離**（うねりの位相はこれで進める = 滑らない）
	float LogT = 0.f;
	bool  bDidBind = false;

	void Retire(const TCHAR* Why);
	void SetBranch(EBranch B, const TCHAR* Why);
	AXGearPawn* FindTarget() const;
};
