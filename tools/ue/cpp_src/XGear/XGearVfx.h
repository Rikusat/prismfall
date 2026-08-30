// XGearVfx — v8 動画準拠ビジュアル（docs/21 / xgear.VisualV8 ゲート・アセット最小依存）
//
//  AXGearShardBurst    : 執行/撃破の「結晶片の雲」（G-4）。ISM 1 draw + 点光源のコア閃。
//                        3段 = コア閃(0.15s) → 破片放射(急減速) → 滞留フェード(〜2s)。
//  UXGearTrailComponent: 速度光軌跡（G-7）。エミッシブ実メッシュのリボン = 鏡面床に映る
//                        （DrawDebug 線は反射に出ないため不採用 = docs/21 G-7 の要件）。
//
// マテリアルは 07_build_field.py が作る M_XG_Glow（GlowColor パラメータ）を soft-load。
// 見つからないマップ（VSlice/V0 等）では静かに無効化（挙動不変の保証）。

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GameFramework/Actor.h"
#include "XGearVfx.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;

UCLASS()
class XGEAR5_API AXGearShardBurst : public AActor
{
	GENERATED_BODY()

public:
	AXGearShardBurst();
	virtual void Tick(float DeltaSeconds) override;

	// 陣営色（自機=青 / 敵=赤 / Guardian 執行=被執行者の色）と体格スケール
	// v43 §6c: ConeDir 指定で**円錐散布**（衝突法線方向へ散る火花）。nullptr = 従来の全球（既存呼び出し不変）。
	//   CountMul = 量の段階（相対速度 3 段 = docs/43 §6c）。新規ライトは足さない（v30 規約 = 既存 Flash のみ）。
	void Init(const FLinearColor& Color, float ScaleMul, const FVector* ConeDir = nullptr,
	          float ConeHalfDeg = 35.f, float CountMul = 1.f);

	// 便利スポーン（VisualV8 off / マテリアル不在なら何もしない）。戻り = 発火したか
	static bool SpawnBurst(UWorld* World, const FVector& Loc, const FLinearColor& Color,
	                       float ScaleMul = 1.f, const FVector* ConeDir = nullptr,
	                       float ConeHalfDeg = 35.f, float CountMul = 1.f);

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Shards;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Flash;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mid;

	TArray<FVector> Vel;       // cm/s
	TArray<FRotator> SpinRate; // deg/s
	TArray<float> BaseScale;
	float LifeT = 0.f;
	float ScaleK = 1.f;
	float FlashK = 1.f;   // v39 §0c: Flash 点光の強度係数（小破片ほど閃も小さく = マズル抑制）
};

UCLASS(ClassGroup = (XGear))
class XGEAR5_API UXGearTrailComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UXGearTrailComponent();
	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType,
	                           FActorComponentTickFunction* ThisTickFunction) override;

	void SetTrailColor(const FLinearColor& Color);
	// v9.2 不具合19-2 系: テレポート/リスポーン時に軌跡を切る（跨ぎセグメント = 縦積み柱の根絶）
	void ResetTrail();
	// v14 A-1 消灯: 軌跡も消える（UActorComponent なので内部の Ribbon を隠す）
	void SetTrailHidden(bool bHidden);

private:
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Ribbon;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mid;

	TArray<double> BornAt;     // instance index → 発生時刻（リングバッファ）
	float PathDistM = 0.f;     // v50: 経路累積距離[m] = Traffic の U 連続性（材 CustomData0）
	FVector LastP = FVector::ZeroVector;
	float AccT = 0.f;
	int32 Head = 0;
	bool bReady = false;
};

// 🔴 v50.3: 機体オーラ（v50 導入 → v50.2 帯型再設計 → **v50.3 全撤去** = Ric 裁定）。
//   球殻ドーム・回転帯の 2 案とも視覚不合格。教訓 =「纏わせるより、流す — 流体の言語は軌跡が担う」。
//   Traffic 軌跡（UXGearTrailComponent）が流体表現の正典（xgear.TrailFx 1 恒久既定 = docs/16）。

// （v9.2: 床サイリウム AXGearGroundDots は撤去 — Ric 指示で「機体ライト」方針へ転換 = docs/16）

// 共有ヘルパ（Vfx 内部 + Pawn の underglow が使う）
UMaterialInstanceDynamic* XGearMakeGlowMid(UObject* Outer, const FLinearColor& Color, float GlowK);
// 🔴 v47 §3a: 透明ショーケース = **12 本のエッジ桟**（不透明材では「透明な箱」が作れない事の解 =
//   面を持たない枠。中身は構造的に見える・エッジのみ薄発光）。Span[m] の立方枠を Parent 直下に生成。
// 🔴 v52（v51 [F] 承認済み）: スケルタルの**距離別更新間引き（URO）を強める**。
//   v51 実測 = スケルタル 3 体で game スレッド +2〜4ms（56〜61fps 帯際）。活性 PE の rig が
//   加わると更に効くため、非描画・遠距離の更新率を明示的に落とす（見た目は補間が保つ）。
XGEAR5_API void XGearApplyUro(class USkeletalMeshComponent* SkelComp, const TCHAR* Who);

XGEAR5_API void XGearBuildShowcaseFrame(AActor* Owner, USceneComponent* Parent, float SpanM,
                                        const FLinearColor& EdgeColor, float EdgeGlow,
                                        TArray<TObjectPtr<UStaticMeshComponent>>& OutBars);
