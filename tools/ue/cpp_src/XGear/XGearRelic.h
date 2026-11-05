// XGearRelic — 🔴 v198 §1: RELIC（遺物コア）本体（docs/74 §2.1 / §4.1）
//
//   RELIC HUNT の象徴を PRISMFALL に先に出す。効能 = 取った機体を**即・段 3**（v197 の生存ゲージの入口 3 = GrantRelic）。
//   出現 = 通常時からフィールドのどこかにランダム・1 個ずつ・取られたら CFG 秒後に別の場所（王の刻も続く）。
//   取り方 = 機体が触れる（ネット不要）。段 3 の機体が触れたら何も起きない（残る）。
//   🔴 docs/65 §3.2 三原則: 出るときは生まれ（scale のイージング）・居る間は生きており（浮いてゆっくり回る・完全静止禁止）・
//      触れば応える（取得 = 消える遷移）。カットで置かない。
//   🔴 見え = 資産の色のまま（金）。UE 側で光の輪・台座・柱・実ライトを足さない（docs/13 §25z / 質感は v201）。
//   🔴 寸法はランタイム正規化（xgear.RelicSizeM / KING_01・ITEM と同法）。資産が無ければ**出さない**（黙って代替を置かない）。
//   Decor モード（v198 §2）= F-1 の尖塔の頂上の飾り（取れない・再出現しない・同じアクタ）。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearRelic.generated.h"

class UStaticMeshComponent;

UENUM()
enum class EXGearRelicMode : uint8
{
	Pickup,   // 本試合 / 確認部屋: 触れると段 3
	Decor,    // F-1 の尖塔: 飾り（取れない・静的な配置だが浮いて回る）
};

UCLASS()
class XGEAR5_API AXGearRelic : public AActor
{
	GENERATED_BODY()

public:
	AXGearRelic();
	virtual void Tick(float Dt) override;
	// メッシュ・寸法・生まれる遷移を始める。資産が無ければ false（= 出さない）
	bool Init(EXGearRelicMode M, int32 Id, const TCHAR* Why, const TCHAR* Note);
	void Vanish(const TCHAR* Why);   // 消える遷移 → Destroy
	void PlaceTipAt(float TipZCm);   // 🔴 v199 §3: メッシュの下端をこの高さに合わせる（尖塔の頂上に載せる）
	bool IsTakeable() const { return Mode == EXGearRelicMode::Pickup && Phase == EPhase::Live; }
	bool IsDecor() const { return Mode == EXGearRelicMode::Decor; }

	EXGearRelicMode Mode = EXGearRelicMode::Pickup;
	int32 RelicId = 0;
	FSimpleDelegate OnTaken;      // GameMode が再出現を予約する（アイテムと同じ運用）
	static int32 SpawnedTotal;    // 出現（Pickup）の通算（プロセス内）
	static int32 TakenTotal;      // 取得の通算（= 段 3 化の数と 1:1 であること）
	static int32 TakenOnBoard;    // 取得位置が盤面内（真下に走行面があった）
	static int32 DecorTotal;      // Decor の配置数

private:
	enum class EPhase : uint8 { Birth, Live, Death };
	EPhase Phase = EPhase::Birth;
	float PhaseT = 0.f;
	float LifeT = 0.f;
	float BaseZ = 0.f;
	float Scale1 = 1.f;   // 正規化後の等倍
	int32 MotStep = 0;    // 🔴 v199 §3: Pickup の動きの実測（1 回だけ）
	float MotYaw0 = 0.f, MotZ0 = 0.f;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	TMap<TWeakObjectPtr<AActor>, double> Stage3TouchLogAt;   // 段 3 の機体が触れたときの間引きログ
};
