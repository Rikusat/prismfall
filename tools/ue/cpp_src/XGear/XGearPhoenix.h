// XGearPhoenix.h — 🔴 v64a: 不死鳥の**羽ばたき（手続き）**。
//
// 🔴 本版は**検証用の表示まで**。ゲーム内には召喚しない（役割は docs/62 で起案予定）。
// 🔴 接地しないので、狐で問題になった「接地足の滑り」は原理的に起きない。
//
// 翼の特定は**名前の決め打ちをしない**（Tripo の自動リグは無名骨 `bone_N` が多い）:
//   ① 各骨の**参照ポーズの world 位置**を見て、**左右（体の横方向）に最も広がる枝**を翼とする
//   ② 羽ばたきの軸は狐と同じ**自己較正**で決める
//      （各軸に +12° 入れて、翼端が**上下**にどれだけ動くかを実測）
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearPhoenix.generated.h"

UCLASS()
class XGEAR5_API AXGearPhoenix : public AActor
{
	GENERATED_BODY()

public:
	AXGearPhoenix();
	virtual void Tick(float Dt) override;

protected:
	float DiagT = 0.f;   // v65 C-34: 描画診断の間引き
	virtual void BeginPlay() override;

	// 🔴 v67b C-34: メッシュを根にしない（根だと原点ずれを相対で吸収できない）
	UPROPERTY() TObjectPtr<class USceneComponent> Root = nullptr;
	UPROPERTY() TObjectPtr<class UPoseableMeshComponent> Skel = nullptr;
	// 🔴 v66 陰性対照: **経路**を切り替えるためのもう 1 本（LUNA が使っている通常の経路）。
	//   `xgear.PhxComp 1` のときだけ使う。資産は `xgear.PhxAsset` で切り替える。
	//   これで「資産 × 経路」の 4 象限が 1 つのアクタで埋まる。
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> ProxySM = nullptr;  // v69 逆向き対照
	UPROPERTY() TObjectPtr<class USkeletalMeshComponent> SkelStd = nullptr;

	struct FWing
	{
		FName Root;                 // 羽ばたきで回す骨（翼の付け根）
		FName Tip;                  // 翼端（較正と検証に使う）
		float Side = 1.f;           // +1 = 右 / -1 = 左
		int32 AxisIdx = 0;          // 0=Pitch / 1=Yaw / 2=Roll
		float AxisSign = 1.f;
		FRotator RefRot = FRotator::ZeroRotator;
		FVector LastTipW = FVector::ZeroVector;
		bool bHadTip = false;
	};
	TArray<FWing> Wings;

	float FlapPhase = 0.f;
	float LogT = 0.f;
	float TipTravelSum = 0.f; int32 TipN = 0; float TipMax = 0.f;

	// 🔴 v71 / docs/62 §2: 監視鴉の役割（索敵 = 光で所在を暴く。ダメージ・デバフなし）
public:
	void BeginRole(class AXGearPawn* InOwner);   // 取得で召喚 → 上空 25m を旋回

	// 🔴 v123 / docs/66 §4「発動中の状態が読めること（残り時間・対象・終了）」。
	//   状態は protected なので**読み取り専用の窓**だけを開ける（挙動は触らない）。
	bool  PracActive() const { return bRoleActive; }
	class AXGearPawn* PracMaster() const { return Master.Get(); }
	class AXGearPawn* PracTarget() const { return Target.Get(); }
	float PracRoleT()  const { return RoleT; }
	float PracLitSec() const { return LitSec; }
protected:
	void TickRole(float Dt);
	void EndRole(const TCHAR* Why);              // 枝の終了条件（標的喪失/持続切れ/召喚者消滅）
	bool bRoleActive = false;
	float RoleT = 0.f;          // 経過（持続 20s）
	float OrbitPhase = 0.f;     // 旋回角
	float LitSec = 0.f;         // 照射のべ秒（実測）
	float LitLogT = 0.f;
	TWeakObjectPtr<class AXGearPawn> Master;
	TWeakObjectPtr<class AXGearPawn> Target;     // 同時照射は 1 体
	UPROPERTY() TObjectPtr<class USpotLightComponent> Spot = nullptr;

	void SetupWings();
	void TickFlap(float Dt);
};
