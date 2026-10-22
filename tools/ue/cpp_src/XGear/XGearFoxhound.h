// XGearFoxhound.h — 🔴 v63（docs/60 §1.4）: 自立型実行マシン「フォックスハウンド」
//
// 行動は優先順（各枝は docs/43 §5a に従い**終了条件を持つ**）:
//   1. 近くの機体（召喚者以外）へ超高速で追突 → 相手はひっくり返る（既存 flip を流用）
//      終了条件: 追突成立 / 標的喪失 / 追跡が FOX_ChaseMaxSec を超過
//   2. 近くの PE を自動で捕獲（既存のネット捕獲経路。**得点は召喚者へ**）
//      終了条件: 捕獲成立 / 標的喪失 / FOX_CaptureMaxS 超過
//   3. 標的が無ければ召喚者の周囲を巡回
//
// 🔴 死の経路は不変: **狐は執行しない**（HP を削らない。倒れた機体を執行できるのは既存の経路のみ）
// 🔴 識別: 資産に発光線が無いので、**機体色の実ライトで足元を照らす**（1 体 1 灯）。
//    円盤メッシュ・幾何形の光は不可（docs/13 §25 / §25z）
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearFoxhound.generated.h"

class AXGearPawn;
class AXGearMob;

UCLASS()
class XGEAR5_API AXGearFoxhound : public AActor
{
	GENERATED_BODY()

public:
	AXGearFoxhound();
	virtual void Tick(float Dt) override;

	void Setup(AXGearPawn* InOwner);

	// 枝（ログと検証で名前を出すため公開）
	enum class EBranch : uint8 { Ram, Capture, Patrol };
	static const TCHAR* BranchName(EBranch B);

	// 🔴 v123 / docs/66 §4「発動中の状態が読めること（残り時間・対象・終了）」。
	//   状態は protected なので**読み取り専用の窓**だけを開ける（挙動は触らない）。
	class AXGearPawn* PracMaster() const { return Master.Get(); }
	float   PracLifeT()  const { return LifeT; }
	EBranch PracBranch() const { return Branch; }
	int32   PracRams()   const { return Rams; }

protected:
	float DiagT = 0.f;   // v65 C-34: 描画診断の間引き
	virtual void BeginPlay() override;

	// 🔴 v63a: **手続き姿勢制御には `UPoseableMeshComponent` を使う。**
	//   `USkeletalMeshComponent` には `SetBoneTransformByName` が無く、
	//   AnimBP 無しで骨を直接動かす正規の経路がこれ（v63a のビルドで実際に踏んだ）。
	UPROPERTY() TObjectPtr<class UPoseableMeshComponent> Skel = nullptr;
	// 🔴 v69: 根は**素の SceneComponent**（不死鳥と同じ）。Proxy は子へ降ろした。
	UPROPERTY() TObjectPtr<class USceneComponent> Root = nullptr;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Proxy = nullptr;
	// 🔴 召喚者の識別 = 機体色で足元を照らす実ライト（真下向きスポット）
	UPROPERTY() TObjectPtr<class USpotLightComponent> OwnerLight = nullptr;

	TWeakObjectPtr<AXGearPawn> Master;
	TWeakObjectPtr<AXGearPawn> RamTarget;
	TWeakObjectPtr<AXGearMob>  CapTarget;

	EBranch Branch = EBranch::Patrol;
	float LifeT = 0.f;
	float BranchT = 0.f;       // 現在の枝の経過（終了条件の分母）
	float ParkLogT = 0.f;      // v68 C-30: 固定撮影リグの framing ログ間引き
	int32 Rams = 0;
	float PatrolPhase = 0.f;
	float SpeedMps = 0.f;      // 召喚時に解決（機体の最高速 × FOX_SpeedMul）

	void ResolveSpeed();   // v63: 速度を毎 tick 解決（失速中の 0 固定を防ぐ）

	// 🔴 v63a: **手続き歩容**（クリップを使わない）。
	//   位相は**進んだ距離**で進める → どの速度でも接地足の対地速度が 0 になる（構造で保証）。
	void TickGait(float Dt);
	void SetupGaitBones();
	struct FLeg
	{
		FName Hip;        // Limb_0（股/肩）= 振る骨
		FName Foot;       // 末端（接地する骨）
		float Phase = 0.f;
		float LegLenCm = 30.f;
		FRotator RefHipRot = FRotator::ZeroRotator;
		// 🔴 v63a: **軸を決め打ちしない。**リグの規約は資産ごとに違うので、
		//   「どの軸をどちら向きに回すと足が前後に動くか」を起動時に**実測して較正**する。
		int32 AxisIdx = 0;      // 0=Pitch / 1=Yaw / 2=Roll
		float AxisSign = 1.f;
		float DegPerCm = 0.f;   // 1cm の前後移動に必要な角度（実測）
		FVector LastFootW = FVector::ZeroVector;
		bool bHadFoot = false;
		bool bWasStance = false;   // v63a: 遊脚→接地の不連続を滑りに数えない
	};
	TArray<FLeg> Legs;
	// 🔴 v63b: gallop（滞空相のある歩容）。歩幅ではなく**可動域**を持つ。
	float ReachCm = 30.f;       // 最も厳しい脚の前後可動域
	float GaitPhase = 0.f;      // 周期位相（時間で進む。滞空相があるため）
	float LastHz = 0.f; float LastDuty = 0.f; float StanceSec = 0.f;
	float TravelM = 0.f;         // 走行距離（位相の分母）
	float GaitLogT = 0.f;
	// 検証: 接地中の足の対地速度（0 に近いほど滑っていない）
	float SlipSum = 0.f; int32 SlipN = 0; float SlipMax = 0.f;
	void SetBranch(EBranch B, const TCHAR* Why);
	void Retire(const TCHAR* Why);
	float StepToward(const FVector& Tgt, float Dt);   // 戻り = 到達距離[m]
};
