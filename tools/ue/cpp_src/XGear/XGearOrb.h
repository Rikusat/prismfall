// XGearOrb — ENERGY_ORB → 🔴 v38 §3「残骸粒（デブリ）」へ改修（docs/38 §3）
//
// 🔴 **オーブが進化の唯一の経路**（スコア閾値進化 G-1 は破棄）。役割 = スコアは順位 / 粒は強さ。
// v38 §3「巨大光球の完全撤廃」: 見た目を **現行オーブの小型化**（4.3m 球 → 0.18m 粒）にし、
//   取得を**吸着**（DEBRIS_PickupRM に入ると自機へ吸い寄せられて回収）へ変更。
//   スティール（v32）は粒では**廃止**（奪い合いは「散らばった山を誰が先に掃除するか」の競争へ）。
//   1 粒の進化寄与は小さく、**山を掃除すると旧オーブ 1 個ぶんと同等**（総価値 = 旧オーブ数 = 経済連続）。
// 配置（GameMode が生成）: 執行ドロップ（DROP）/ オーブ雨（RAIN）。中立地帯には湧かない。
//   全域告知は執行閃光 + 白柱（GameMode 側 = §3 で維持）/ RAIN は Announce() の光柱 1 本。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearOrb.generated.h"

class UPointLightComponent;
class USphereComponent;
class UStaticMeshComponent;

UCLASS()
class XGEAR5_API AXGearOrb : public AActor
{
	GENERATED_BODY()

public:
	AXGearOrb();

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;

	// ---- 🔴 v55 §2a（docs/54・不具合59）: 粒の接地 ----------------------------------
	//   Ric「空中に浮いている」。実装を読んだら**重力も接地も無かった** —
	//   生成された Z のまま、拾われるまで空中で自転し続ける。
	//   v47 §3-2 と同型の是正 = **実バウンズ底面**で地面に着け、埋没も浮遊も 0 にする。
	//   （原点が中心のメッシュも底面のメッシュも同じ規則で着く = 資産が変わっても壊れない）
	float GroundZAt(float X, float Y, FVector* OutNormal = nullptr) const;
	float GroundOffsetCm() const;
	// 検査用: 底面と地面の差[cm]（+ = 浮いている / − = 埋まっている）
	float GroundGapCm() const;
	bool IsSettled() const { return bSettled; }
	float AgeSec() const { return Age; }   // 落下中を「欠陥」と数えないための齢

	// 散布の初速（執行点から飛散 → 転がって停止 の物理感）
	void LaunchScatter(const FVector& Vel);
	// v56 §3: 個体の見かけの大きさ[m]（執行された機体の evo で決まる）。
	//   BeginPlay より**前**に入れる必要があるので SpawnActorDeferred の間に設定する。
	float SizeM = 0.f;   // 0 = 既定（DEBRIS_RadiusM）
	float VisualSizeM() const;   // 実際に使われている見かけの大きさ[m]

	// 生成側（GameMode）が付ける区分。ログと配置意図の突合用
	UPROPERTY(EditAnywhere, Category = "XGear")
	FString SpawnTag = TEXT("DROP");     // DROP（執行ドロップ）/ RAIN（オーブ雨）

	// 🔴 v25: 執行ドロップは**寿命**を持つ（永続だと戦場が散らかる）。0 = 無期限（従来の配置）
	UPROPERTY(EditAnywhere, Category = "XGear")
	float LifeSec = 0.f;

	// 🔴 v25: **拾われたら消える**（復活しない）。粒は常に one-shot（v38 §3）
	UPROPERTY(EditAnywhere, Category = "XGear")
	bool bOneShot = true;

	// 🔴 v121 §4: 自機への最接近距離（取りこぼしの計測）
	float NearestPlayerM = 1e9f;

private:
	FVector FallVel = FVector::ZeroVector;   // 落下・跳ねの速度
	bool bSettled = false;                   // 静止したか
	bool bLaidDown = false;                  // 静止時の据え付け済みか
	float VarSpin = 0.f, VarPitch = 0.f;     // §2b 個体ごとの向きのばらつき
	float SettleT = 0.f;
	float Age = 0.f;
	float OrbLitT = 0.f;   // v62-16 ■9: 実ライト判定の間引き
	float ResettleT = 0.f;   // v57: 静止後の接地再検査（支えが消えた粒の自己修復）

public:

	// 🔴 v38 §3: この粒の進化寄与（orb-unit）。執行ドロップは総価値 = 旧オーブ数 / 粒数 = 小数。
	//   RAIN・リグは既定 1.0（旧オーブ 1 個ぶん）。経済の連続性は「山の総価値」で担保する。
	void SetWorth(float W) { OrbWorth = W; }

	void Announce();                    // 光の柱（RAIN の出現告知。DROP は執行白柱が担う）
	// v14: 徘徊機体も粒を狙う（= 奪い合いが成立）。**未クレームのときだけ**狙わせる（先着で claim）
	bool IsOrbActive() const { return !HomingTo.IsValid(); }
	// v14 C-1 停電: 発光を落とす/戻す（機体の光だけが残る 10 秒）
	void SetEnvLightDim(float K);

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> Sphere;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Pillar;   // 光の柱（RAIN 告知のみ）
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Glow;     // v38: 既定オフ（粒は emissive）

private:
	float EnvDimK = 1.f;   // 停電の減光係数（1 = 通常）
	float PillarTimer = 0.f;
	float Spin = 0.f;
	float OrbWorth = 1.f;
	// v38 §3 吸着取得: PickupRM に入った最初の 1 機を claim → 吸い寄せ → CollectRM で回収
	TWeakObjectPtr<class AXGearPawn> HomingTo;
	void Collect(class AXGearPawn* P);
};
