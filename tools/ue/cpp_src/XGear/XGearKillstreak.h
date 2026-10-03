// XGearKillstreak.h — 🔴 v63（docs/60 §1）: 執行報酬（キルストリーク）の拾得物
//
// 設計（docs/60 §1.1〜1.2 / Ric 裁定）:
//   ・**執行するたびに Debris と一緒に 1 個落ちる**（種別は 50:50 で抽選）
//   ・**得ると自動的に発動する**。発動操作は無い（拾った瞬間に効く）
//   ・取得は**接触**（Debris と同じ作法）。[Q]1 初期 = **誰でも拾える**
//   ・光: 種別ごとの色で発光し、**実ライトで周囲の地面を照らす**（docs/13 §25y 光源の法則）。
//         円盤メッシュ・幾何形の光は不可（§25 / §25z）
//   ・意匠は後日 Ric が生成する。到着まではプロキシ
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearKillstreak.generated.h"

class AXGearPawn;

// 種別
// 🔴 v71 / docs/62 §1.1: **「2 種から抽選」は廃止**。装備枠 1 つから落ちる。
//   索敵枠として不死鳥を追加（4WayGun=面制圧 / Foxhound=追尾 / Phoenix=索敵 = 役割が重ならない）
UENUM()
enum class EXGearKsKind : uint8
{
	FourWayGun,   // §1.3 四方向自動小銃（赤）
	Foxhound,     // §1.4 自立型実行マシン（橙）
	Phoenix,      // 🔴 v71 docs/62 §2 監視鴉（索敵 = 光で所在を暴く。ダメージ・デバフなし）
};

UCLASS()
class XGEAR5_API AXGearKillstreak : public AActor
{
	GENERATED_BODY()

public:
	AXGearKillstreak();
	virtual void Tick(float Dt) override;

	// 執行地点に落とす。Kind は呼び出し側が抽選する（帳簿を 1 箇所に集めるため）
	void Setup(EXGearKsKind InKind);

	EXGearKsKind Kind = EXGearKsKind::FourWayGun;

	static const TCHAR* KindName(EXGearKsKind K);

protected:
	virtual void BeginPlay() override;

	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Body = nullptr;
	// 🔴 種別の色で**地面を照らす**実ライト（発光メッシュだけで済ませない = 光源の法則）
	UPROPERTY() TObjectPtr<class UPointLightComponent> Light = nullptr;

	float LifeT = 0.f;
	float Spin = 0.f;
	bool  bTaken = false;
};
