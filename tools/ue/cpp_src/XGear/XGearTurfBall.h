// XGearTurfBall.h — v28 打ち上げ球 = **縄張りシステム**（正典 = docs/31 v2 / Ric 裁定 2026-08-20）
//
// 🔴 v28 改訂（Ric 裁定 6 件）:
//  1. **PE は攻撃対象から除外**（gears only）。球は PE 狩場の確保に使うもの —
//     狩場を守る装置が獲物を撃ってはならない。D-4（Guardian 除外）は不変。
//  2. **縄張りと通行料**: range 内の非貢献者の機体はレーザーを受ける。
//     侵入者は**自球を打ち上げてそらせる**。
//  3. **増長**: レーザーを吸収した球（decoy）は縄張り球に合体し**段階 +1**
//     （威力・デバフ・範囲・高度が上昇）。
//  4. **貢献者免疫**: 増長に携わった機体はその縄張り球のレーザーを受けない
//     （🔴 **インスタンス単位**。寿命で消えて再打ち上げ = 白紙）。
//  5. **高度 = 告知**: 段階に応じて上昇。遠くから縄張りの存在と格が読める。
//  6. 意図 = スピード持ちの「ノーリスク乱入 → PE 横取り」の是正。
//     デバフ → Guardian 執行 → ドロップ奪い合い（**創発**であり機械的な死刑ではない）。
//
// 不変: 死の経路 = 執行のみ（レーザーは HP を 1 も削らない）/ D-2 消灯はターゲット外
// （= 対価を払わない唯一の侵入手段として**保護**）/ 貢献者同士の Clash に球は介入しない。
//
// 命名（docs/31 §0.2）: [TURF] / TURF_* / AXGearTurfBall（強化オーブ [ORB]/AXGearOrb と別物）。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearTurfBall.generated.h"

class AXGearPawn;
class UStaticMeshComponent;
class UPointLightComponent;

enum class ETurfPrim : uint8
{
	Slow,    // 速度低下。スタック = 最強 1 本のみ（D-3・寄生と min 合成）
	Blind,   // 視界不良。プレイヤー = PP / ボット = 視認距離 ×mul
};

struct FTurfEffect
{
	ETurfPrim Prim = ETurfPrim::Slow;
	float A = 1.f;      // 段階が上書きする（stages 列）。sec はこちらが持つ
	float Sec = 3.f;
};

// v28: 段階（docs/31 v2 §2）。registry の stages 列 = `slow,blind,range,height,beam / …`
struct FTurfStage
{
	float SlowMul = 0.70f;
	float BlindMul = 0.40f;
	float RangeM = 20.f;
	float HeightM = 6.f;
	float BeamScale = 1.f;
};

struct FTurfDef
{
	FString Id;
	FString Display;
	FString Mesh;        // turf_ball/ 内のファイル名 or STD_PROXY
	FString Anchor;      // fixed（D-1 = Ric 裁定待ちの既定）/ follow（将来枠）
	TArray<FTurfEffect> Effects;   // sec の単一真実源（mul は stages が上書き）
	float RangeM = 20.f;           // stage1 の既定（stages 列が無い旧形式の互換）
	float ArmSec = 3.f;
	float LifeSec = 15.f;
	float FireInterval = 2.f;
	FString Targeting;   // nearest
	float Hp = 0.f;
	FString TintSource;  // owner_gear
	TArray<FTurfStage> Stages;     // v28。最低 1 段（loader が保証）
};

// 検証の勘定（docs/31 v2 §8）。判断した所で数える = デバイス/描画に依存しない。
struct FTurfStats
{
	int32 Launched = 0;
	int32 FiredAtGears = 0;      // 機体への照射
	int32 Intrusions = 0;        // 侵入検知（非貢献者が range に入った edge）
	int32 Diverts = 0;           // そらし（decoy を機体より優先した回数）
	int32 Absorbs = 0;           // 吸収・合体（= 段階上昇の試行）
	int32 MaxStageReached = 1;   // 到達した最大段階
	int32 ImmuneSkips = 0;       // 貢献者を撃たなかった edge
	int32 StealthSkipped = 0;    // D-2（消灯中の非貢献者を撃たなかった scan）
	int32 FiredAtPE = 0;         // v33 §5: PE への照射（SLOW のみ）— 陽性対照の分子
	int32 PEInRangeScans = 0;    // 範囲内に PE がいた scan 数 = 分母（v28 陰性対照 → v33 陽性対照）
	int32 HpViolations = 0;      // 🔴 0 が条件（殺さない）
	int32 D3StackChecks = 0;
	int32 D3StackViolations = 0;
	void Reset() { *this = FTurfStats(); }
};

namespace XGearTurf
{
	FTurfStats& Stats();
	const TArray<FTurfDef>& Registry(bool& bOutValid);
	void LogVerification(float SessionSec);
}

UCLASS()
class XGEAR5_API AXGearTurfBall : public AActor
{
	GENERATED_BODY()

public:
	AXGearTurfBall();
	virtual void Tick(float Dt) override;

	// v37: LaunchDir/LaunchRM = 前方低伸射出（docs/31 §0g。Zero/0 = 従来の在地真上 = リグ互換）
	void Setup(AXGearPawn* InOwner, const FTurfDef& InDef,
	           const FVector& LaunchDir = FVector::ZeroVector, float LaunchRM = 0.f);
	// 🔴 v49 §6 転生（docs/49）: シールドポッド — 自分の浮上ドローンへ吸着し傘を展開。
	//   設定されると旧 FSM（縄張り）へは進まない（縄張り機能は全廃 = docs/31 v6）
	void SetShieldTarget(class AXGearCaptureDrone* D);
	// 🔴 v62-12 §5（Ric 裁定 = 盗みの応酬）: 射出者の真下に置き、横取りに来た機体へ反撃する個体にする。
	//   🔴 死の経路 = 執行のみ は不変 — 反撃は **HP を削らない**（押し出しと減速だけ）。
	void MakeStealGuard(class AXGearPawn* Master);
	// 🔴 v62-14 §3（Ric 裁定 = 縄張りの共犯関係）: 同じ縄張り内で射出された個体を**吸収**し、
	//   攻撃機構を備えた強化 turfball になる。吸収できたら true（呼び手は新個体を捨てる）。
	//   🔴 死の経路 = 執行のみ は不変（強化しても HP は削らない）。
	bool TryAbsorb(class AXGearTurfBall* Incoming);
	bool IsFused() const { return FuseStage > 0; }
	// v62-14 §3: ドローン随伴のシールドポッドか（縄張りではないので融合の host にしない）
	bool IsShieldPod() const { return SeekDrone.IsValid() || bPodAttached; }
	float GuardRangeM() const;   // 反撃半径（通常 / 強化で変わる = 値の出口を 1 本にする）
	void PodFizzle(const TCHAR* Why);
	void TickShieldPod(float Dt);
	TWeakObjectPtr<class AXGearCaptureDrone> SeekDrone;
	bool bPodAttached = false;

	// v28 縄張り API
	int32 CurStage() const { return Stage; }
	float StageRangeM() const;
	bool IsContributor(const AActor* A) const;
	AXGearPawn* GetOwnerPawn() const { return OwnerPawn.Get(); }
	// 🔴 v45 §6（docs/31 v5「私有化」）: 段階成長 = 時間 + **主の捕獲数**の単純式。捕獲側から通知される
	void NoteOwnerCapture() { ++OwnerCaps; }
	int32 OwnerCaptureCount() const { return OwnerCaps; }
	bool IsConsumable() const;            // decoy として食べられる状態か
	void NotifyConsumedInto(AXGearTurfBall* Territory);   // 合体で消滅（所有者の枠を解放）

	enum class EPhase : uint8 { Glide, Ascend, Arming, Armed, Firing, Expire };   // v37: Glide = 前方低伸

private:
	struct FPick
	{
		AActor* Target = nullptr;
		bool bDecoy = false;
		int32 GearsInRange = 0;
	};
	FPick PickTarget();                   // v28: decoy 最優先 → 非貢献者の機体。PE は列挙しない
	void Fire(AActor* T);
	void ApplyStage(const TCHAR* Why);    // 段階の反映（範囲・高度目標・光量）+ ログ
	const FTurfStage& St() const;

	TWeakObjectPtr<AXGearPawn> OwnerPawn;
	FTurfDef Def;
	FLinearColor Tint = FLinearColor(0.7f, 0.3f, 1.f);
	EPhase Phase = EPhase::Ascend;
	int32 Stage = 1;
	int32 OwnerCaps = 0;      // v45 §6: 主の捕獲数（段階成長の分子）
	float AliveSec = 0.f;              // v45 §6: 成長時間
	// 🔴 v62-12 §5: 盗みの応酬（護衛球）
	bool bStealGuard = false;
	float GuardCdT = 0.f;
	TWeakObjectPtr<class AXGearPawn> GuardMaster;
	int32 GuardHits = 0;
	// v62-14 §3: 融合
	int32 FuseStage = 0;        // 0 = 通常 / 1..FuseMaxStage = 強化
	float FuseFlashT = 0.f;     // 吸収の閃光（読み取りの合図）
	void TickStealGuard(float Dt);
	TSet<uint32> Contributors;            // 🔴 インスタンス単位（アクタと共に消える）
	TSet<uint32> SeenInside;              // 侵入検知の edge 用
	TSet<uint32> SeenImmune;              // 免疫スキップの edge 用
	float PhaseT = 0.f;
	float LifeT = 0.f;
	float LifeSecEff = 15.f;              // LifeSec × xgear.TurfLifeMul（リグ専用ノブ）
	float LightIEff = 800.f;              // v33 §1c: CFG/CVar 解決後の PointLight 強度（tick が参照）
	// v33 §6: 回転レーザー（照射毎に軸を確定し、BeamT の間だけ端点を軸まわりに歳差させる）
	FVector BeamA = FVector::ZeroVector;
	FVector BeamB = FVector::ZeroVector;
	float BeamThickK = 0.12f;
	float BeamSpinT = 0.f;
	void DrawBeamTo(const FVector& TargetLoc, float ThickK);
	void UpdateBeamFx(float Dt);
	float FireCdT = 0.f;
	float ScanT = 0.f;
	float BeamT = 0.f;
	float BaseZCm = 0.f;                  // 打ち上げ地点の z（段階高度の基準）
	FVector GlideVelCms = FVector::ZeroVector;   // v37 前方低伸の速度（cm/s）
	float GlideRemCm = 0.f;               // v37 低伸の残距離（壁短縮済み）
	TWeakObjectPtr<AActor> FireTarget;
	bool bBeingConsumed = false;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Beam;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Light;
	// 🔴 v62-18 §2(a): **縄張りの範囲を地面の光で読ませる**（Ric 裁定）。
	//   条件を緩める前に、まず「どこまでが自分の範囲か」を画面で読めるようにする。
	//   真下向きスポットで**実際に床を照らす**（発光円盤メッシュは §25 違反なので使わない）。
	//   色は所有者の機体色 = 「誰の縄張りか」が光で読める。
	UPROPERTY() TObjectPtr<class USpotLightComponent> RangeLight;
	// v29 改訂2: 高度を下げた分の遠方告知 = **細い光柱**（段階で長く・強く）。
	// 🔴 デスボックスの閃光（白・一瞬→太柱短時間）と混同しない差別化 = 自機色・細・定常（docs/16）
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Pillar;
	// v29.1: glb 機では**内部コア**が tint を担う（外殻の PBR 無彩色は保つ = docs/31 §4/§6）
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Core;
	// 🔴 v42 §5: 縄張り範囲の**地面の光の環（輪郭）**（見た目=判定・段階で広がる・自機色 / 非貢献者には警告色）。
	//   塗りつぶしディスクは視界を埋めるので**点線リング**（外周に小片を並べる = 走行を妨げない・薄い）。
	//   絶対位置で地面（BaseZCm）に置き、半径 = StageRangeM。ローカルプレイヤーの貢献者状態で色を変える。
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UInstancedStaticMeshComponent> RingISM;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> RingMid = nullptr;
};
