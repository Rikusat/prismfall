// XGearLunaMater — v57 §3: ルナ・マータ（正典 = docs/57）
//
// 🔴 設計の核（Ric）=「一人では逃げられない」。
//   王の視線（MARKED）と対になる**執行者の実体**。空中を泳いで標的を追い、
//   猶予が尽きたら降下して執行する。なすりつけが成功すると**消えずに新標的へ泳ぐ**。
//
// 位置づけ:
//   - 死の経路 = 執行のみ（不変）。ルナ・マータは Guardian と**同格の執行者**。
//   - 追跡は管轄に縛られない（Guardian との差 = 王の直臣であって番人ではない）。
//   - 速度は標的の最高速より**わずかに遅い**（V57::LunaSpeedK = 0.92）。
//     振り切れないが、走り続ければ距離は保てる = **なすりつけ先を探す時間が作れる**。
//     ここが §2b.2 の回避可能性の担保（luna_reach_check の検算前提と同じ値系）。
//
// 状態機械（時刻ではなく状態で進む = v56 の教訓）:
//   Approach（泳いで追う・高度 6〜12m）
//     → Dive（猶予切れ: 降下・swim を 2.4 倍速で回す = 専用モーション無しの突進表現）
//     → 執行（LunaDiveRM 到達で ExecuteKill）→ Leave（上昇して退去・消滅）
//   なすりつけ → SetQuarry(新標的) で Approach へ戻る（消えない）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearLunaMater.generated.h"

class USkeletalMeshComponent;
class UPointLightComponent;
class AXGearPawn;

UENUM()
enum class ELunaState : uint8
{
	Approach,   // 泳いで追う
	Dive,       // 猶予切れ → 降下（執行の突進）
	Leave,      // 執行後の退去
};

UCLASS()
class XGEAR5_API AXGearLunaMater : public AActor
{
	GENERATED_BODY()

public:
	AXGearLunaMater();

	// MARKED の発生側（GameMode）が呼ぶ。既存が居れば standings を保って乗り換える。
	static AXGearLunaMater* Summon(UWorld* W, AXGearPawn* Quarry);

	void SetQuarry(AXGearPawn* NewQuarry, const TCHAR* Why);   // なすりつけ = 消えずに乗り換え
	void BeginDive();                                          // 猶予切れ（GameMode が命じる）
	void Dismiss(const TCHAR* Why);                            // 標的消滅などの後始末
	AXGearPawn* Quarry() const { return QuarryPawn.Get(); }
	bool IsDiving() const { return State == ELunaState::Dive; }
	// Approach 以外（Dive/Leave）は自分で完結する = 外から Dismiss しない
	bool IsBusy() const { return State != ELunaState::Approach; }

	virtual void Tick(float Dt) override;

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Skel = nullptr;
	UPROPERTY() TObjectPtr<UPointLightComponent> EyeLit = nullptr;
	TWeakObjectPtr<AXGearPawn> QuarryPawn;
	ELunaState State = ELunaState::Approach;
	float AltPhase = 0.f;     // 高度のゆらぎ（6〜12m の間を漂う）
	float LeaveT = 0.f;
	float LunaSeeT = 0.f;     // v60 §2 [FEAT] Luna 可視の実描画検査の間隔
	bool bAssetOk = false;    // SK/anim が載ったか（[LUNA] 実在ゲートが読む）
};
