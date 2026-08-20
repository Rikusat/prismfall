// XGearGearOrb.h — v27 打ち上げ球 GEAR_ORB（正典 = docs/31 / Ric 指示 2026-08-20）
//
// 🔴 命名（docs/31 §0.2）: 強化オーブ = ENERGY_ORB / [ORB] / AXGearOrb（既存・執行ドロップ）。
//    打ち上げ球 = GEAR_ORB / **[GORB]** / AXGearGearOrb（本ファイル）。定数は GORB_*。
//    衝突なしを実装前に確認済み（[GORB]・GEAR_ORB・GORB_ はコード全域で未使用だった）。
//
// 設計の核（docs/31）:
//  - FSM: LAUNCH → ASCEND → ARMING(3.0s) → ARMED ⇄ FIRING(windup 0.4s) → EXPIRE
//  - 🔴 **HP ダメージを一切与えない**（死の経路 = 執行のみ）。効果はデバフのみ（SLOW/BLIND）
//  - レジストリ = data/gear_orbs.txt（guardian_motions.txt 方式。**C++ に球名を書かない**）
//  - 色 = 所有者の機体ライト色をランタイム注入（メッシュは無彩色 = 1 メッシュが全機体を兼ねる）
//  - D-1 固定アンカー / D-2 消灯中はターゲット外 / キー=G — **3 件とも Ric 裁定待ち**（docs/31 §10。
//    既定値として実装し、一言で変えられる形にしてある）

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearGearOrb.generated.h"

class AXGearPawn;
class UStaticMeshComponent;
class UPointLightComponent;

// 効果プリミティブ（docs/31 §2）。新しい球 = 組合せ + パラメータ（データのみ）。
// 新プリミティブの追加だけが C++ 変更（稀）。
enum class EGorbPrim : uint8
{
	Slow,    // 速度低下（mul, sec）。スタック = 最強 1 本のみ（D-3）
	Blind,   // 視界不良（mul, sec）。プレイヤー = PP / ボット = 視認距離 ×mul。時間はリフレッシュ
};

struct FGorbEffect
{
	EGorbPrim Prim = EGorbPrim::Slow;
	float A = 1.f;      // SLOW: 速度倍率 / BLIND: 視認距離倍率
	float Sec = 3.f;
};

struct FGorbDef
{
	FString Id;          // ORB_STD 等（重複 = 🔴）
	FString Display;
	FString Mesh;        // gear_orb/ 内のファイル名 or STD_PROXY
	FString Anchor;      // fixed（基本実装）/ follow（将来枠 = スキーマのみ）
	TArray<FGorbEffect> Effects;
	float RangeM = 20.f;
	float ArmSec = 3.f;
	float LifeSec = 15.f;
	float FireInterval = 2.f;
	FString Targeting;   // nearest（基本実装）
	float Hp = 0.f;      // 0 = 破壊不能（将来枠）
	FString TintSource;  // owner_gear
};

// 検証の勘定（docs/31 §8）。音（XGearAudio）と同じ思想 = 判断した所で数え、デバイスに依存しない。
struct FGorbStats
{
	int32 Launched = 0;
	int32 Fired = 0;
	int32 HpViolations = 0;      // 🔴 0 でなければ「殺さない」が破れている
	int32 StealthSkipped = 0;    // D-2: 範囲内だが消灯中でスキップした回数（0 件主張の分母）
	int32 D3StackChecks = 0;     // 寄生と同時付与を観測した回数
	int32 D3StackViolations = 0; // 🔴 乗算になっていた回数（0 が条件）
	void Reset() { *this = FGorbStats(); }
};

namespace XGearGorb
{
	FGorbStats& Stats();
	// レジストリ（単一真実源 = Content/XGear/Data/gear_orbs.txt。env XG_GORB_REGISTRY で差し替え =
	// 陰性対照用）。bValid=false なら GORB は**うるさく**無効（silent pass にしない）。
	const TArray<FGorbDef>& Registry(bool& bOutValid);
	void LogVerification(float SessionSec);   // セッション終了時（GameMode から）
}

UCLASS()
class XGEAR5_API AXGearGearOrb : public AActor
{
	GENERATED_BODY()

public:
	AXGearGearOrb();
	virtual void Tick(float Dt) override;
	virtual void BeginPlay() override;

	// 所有者と定義を受け取って稼働開始（色 = 所有者の機体ライト色をここで注入）
	void Setup(AXGearPawn* InOwner, const FGorbDef& InDef);

	enum class EPhase : uint8 { Ascend, Arming, Armed, Firing, Expire };

private:
	AActor* PickTarget() const;              // nearest。🔴 Guardian は**列挙すらしない**（D-4 = 構造的除外）
	void Fire(AActor* T);                    // 効果適用（HP には一切触れない）+ ビーム演出
	void SetGlow(float K);

	TWeakObjectPtr<AXGearPawn> OwnerPawn;
	FGorbDef Def;
	FLinearColor Tint = FLinearColor(0.7f, 0.3f, 1.f);
	EPhase Phase = EPhase::Ascend;
	float PhaseT = 0.f;
	float LifeT = 0.f;
	float FireCdT = 0.f;
	float ScanT = 0.f;
	float BeamT = 0.f;
	float TargetZCm = 0.f;
	TWeakObjectPtr<AActor> FireTarget;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Beam;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Light;
};
