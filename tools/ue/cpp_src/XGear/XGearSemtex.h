// XGearSemtex.h — v35 セムテックス（正典 = docs/35。拾得式ボムと転倒 = 番狂わせの動詞）
// 湧き（明滅・無彩色）→ 拾得 → G 長押し照準（放物線 15〜40m）→ 投擲（投擲者色）→
// 着地と同時に爆発 → 半径内の**機体のみ**転倒 FLIP 2.5s（HP は 1 も削らない = 場所が殺す文法）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearSemtex.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class AXGearPawn;

// docs/35 §6: [SMTX] 検証の勘定
struct FSmtxStats
{
	int32 Spawned = 0;
	int32 Picked = 0;
	int32 Thrown = 0;
	int32 Exploded = 0;
	int32 Flips = 0;          // 転倒させた機体数（自爆含む）
	int32 SelfFlips = 0;      // 自爆（公平則の実証）
	int32 EmptyThrows = 0;    // 保持 0 の G（陰性対照 = 投擲できない）
	int32 ContactDet = 0;     // v47 §3b: 保持中の接触起爆（相手転倒・自分無傷・消費の帳簿）
	void Reset() { *this = FSmtxStats(); }
};

namespace XGearSmtx
{
	FSmtxStats& Stats();
	void LogVerification(float SessionSec);
	UStaticMesh* ResolveSmtxMesh();   // SEMTEX_01_std uasset（無ければ球プロキシ）。AddToRoot 規約
	FVector& LastBlastCenter();       // リグの境界判定は**実爆心**からの距離で測る（計器の独立）
}

// フィールドの拾得物（明滅 = 拾えるもの / docs/16 §2d-3 の第三リズム・無彩色）
UCLASS()
class AXGearSemtexPickup : public AActor
{
	GENERATED_BODY()

public:
	AXGearSemtexPickup();
	virtual void Tick(float Dt) override;
	FSimpleDelegate OnSemtexPicked;   // GameMode が再湧き 50s を予約する（docs/35 §1）

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Blink;
	// 🔴 v42 §4: アイテム化（透明箱 + 緑の下光 + 回転 = アイテムの視覚文法・緑=拾得 docs/16）
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Case;   // 透明なガラス箱
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> GreenLight;   // 下からの緑ライト
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> CaseMid = nullptr;
	UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> CaseBars;   // v47 §3a: 12 エッジ枠
	// 🔴 v62-9 [Q]8: 「本体が内部から発光し継ぎ目・亀裂から漏れる」（docs/55 §7）の実体。
	//   本体は**原マテリアル保持**（ベイクの継ぎ目・亀裂を出す）にし、漏れる光はこの外殻が担う。
	//   v62-8 まで一様エミッシブで塗り潰していたため「無地の蛍光黄緑の球」に見えていた。
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Bleed = nullptr;
	float T = 0.f;
	float Spin = 0.f;
};

// 投擲後の弾体（放物線・投擲者色の光 = 誰が・どこへ、が読める / docs/35 §2 可読性）
UCLASS()
class AXGearSemtexProj : public AActor
{
	GENERATED_BODY()

public:
	AXGearSemtexProj();
	void Init(AXGearPawn* InThrower, const FVector& Dir2D, float RangeM);
	virtual void Tick(float Dt) override;

private:
	void Explode();
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
	TWeakObjectPtr<AXGearPawn> Thrower;
	FLinearColor Tint = FLinearColor::White;
	FVector Vel = FVector::ZeroVector;
	float FlightRemain = 0.f;     // 予測残り秒（着地マーカーの発火に使う）
	float FlightT = 0.f;          // 実測滞空（爆発時に予測と突合 = 計器）
	bool bMarkerOut = false;
	// 🔴 v63（docs/60 §2）: 着地点の予兆は **実ライトで地面を照らす**。
	//   円盤デカール・幾何形は不可（docs/13 §25 / §25z）。
	UPROPERTY() TObjectPtr<class USpotLightComponent> LandMark = nullptr;
	FVector LandPredict = FVector::ZeroVector;
	float GroundZCm = 0.f;
	float ThrowZ0Cm = 0.f;        // v62 §1c: 投擲原点 Z（深追い防止のクランプ基準）
	// v45 §3b 時限爆発
	bool bLanded = false;
	float FuseT = 0.f;
	float BlinkPhase = 0.f;
};
