// XGearShotProj.h — v34「ブレードシュート」→ v35「押し出す銃」→ 🔴 v38「ショット」へ改名
//（docs/38 §0 = 用語分離。ここは**射撃**。「ブレード」= 機体刃の近接 = docs/38 §6 = 別物）。
// 妨害の動詞: 対機体 = **命中で射線方向へノックバック**（HP・RPM とも削らない = 純粋な位置武器）。
// **PE には無効**（着弾で弾が消滅・効果なし）。Guardian/王/turf も無効。誘導は廃止（カーソルが主）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearShotProj.generated.h"

class UStaticMeshComponent;
class AXGearPawn;

// docs/36 §7: [SHOT] 検証の勘定（セッション終了時に LogVerification が吐く）
struct FShotStats
{
	int32 Fired = 0;
	int32 GearHits = 0;          // 対機体 命中（ノックバック適用）
	int32 MeleeHits = 0;         // v36: 近接帯（≤12m）の命中 = 全力 KB + チップ小
	float ChipSum = 0.f;         // v36: 適用チップ合計（設計 = MeleeHits × SHOT_MeleeRpmChip の検算）
	int32 PEVoidHits = 0;        // PE 着弾（弾消滅・効果なし = 陰性対照）
	int32 Shootdowns = 0;        // v38 §4: 浮上中 PE の撃墜（網が裂け中立化 = 妨害者に得点なし）
	int32 DryRefusals = 0;       // 失速圏（RPMn<0.35）の射出拒否
	int32 PassThroughGuard = 0;  // 陰性対照: Guardian を素通りした edge 数
	float RpmSpent = 0.f;        // 消費 RPMn 合計（設計値検算。evo 弾倉倍率を織り込む）
	float RpmCostExpected = 0.f; // 発射時点の設計コスト積算（evo で単価が変わるため積む）
	float KbSumMps = 0.f;        // ノックバック実測の総和（平均 = KbSumMps / GearHits）
	float KbDirDotSum = 0.f;     // 射線方向との cos の総和（方向の機械証明）
	void Reset() { *this = FShotStats(); }
};

namespace XGearShot
{
	FShotStats& Stats();
	void LogVerification(float SessionSec);
	// スロット方式: registry = data/blade_shots.txt（BLADE_01 受け入れ済み glb を継続使用 = docs/36 §1）
	UStaticMesh* ResolveShotMesh(bool& bOutGlb);
	// 🔴 v62 B-0: 1=エネルギー弾（既定）/ 0=BLADE_01（A/B）。ゲート（§1a）と弾体で共有。
	int32 ShotEnergyMode();
}

UCLASS()
class AXGearShotProj : public AActor
{
	GENERATED_BODY()

public:
	AXGearShotProj();
	// Dir = 射出方向（カーソル照準 = 射手が解決して渡す。v35 で誘導パラメータは廃止）
	void Init(AXGearPawn* InShooter, const FVector& Dir, const FLinearColor& InTint);

	// 🔴 v63（docs/60 §1.3）: 4WayGun の弾。命中時に**麻痺だけ**を与える（KB も HP も無し）。
	//   対象は**他の機体のみ**（PE・Guardian・王には無効 = 初期）。自分には当たらない
	//   （下の対機体ループが Shooter を除外しているので構造で保証される）。
	bool bKillstreakParalyze = false;
	// 🔴 v83 §2: **発射源の種別**（0=通常射撃 / 1=4WayGun / 2=セントリー）。
	//   既存の射撃の挙動は変えない — **印を足すだけ**。
	//   これで「何が何を落としたか」を種別ごとに計上できる（合算で隠さない = docs/56 §1f）。
	int32 SrcKind = 0;
	static const TCHAR* SrcName(int32 K);
	virtual void Tick(float Dt) override;
	// v37 不具合40 横展開: 計器も 3D（GetSafeNormal2D は仰角を捨てる = 実弾道 pitch が常に 0 に
	// 見え、修正の検証すら盲る。producer/期待/計器の三者から平面化を同時に消すこと）
	FVector GetVelDir() const { return Vel.GetSafeNormal(); }
	float GetLifeT() const { return LifeT; }

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Tracer = nullptr;   // 🔴 v62 B-0: 短い曳光（エネルギー弾）
	TWeakObjectPtr<AXGearPawn> Shooter;
	FLinearColor Tint = FLinearColor::White;
	FVector Vel = FVector::ZeroVector;
	float LifeT = 0.f;
	bool bHoldScaled = false;    // v62 §1a: ShotHold 拡大を 1 度だけ
	TSet<uint32> PassedGuards;   // 陰性対照の edge 検知（1 体 1 回）
};
