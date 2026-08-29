// XGearItemPickup — 🔴 v44 §6 拾得アイテム（加速・ネット / 正典 = docs/44 §6）
//
// 視覚文法 = セムテックスで確立した「ガラス箱 + 下からの緑光 + ゆっくり回転」の**統一文法**（§6a）。
// 中身のシルエットだけで種類を区別する（箱と光は共通）:
//   加速 = 前向きの矢羽（Cone×2 のプロキシ） / ネット = 小さな鉄球三つ組（Sphere×3・NET_BALL 流用の意匠）
// 効果（§6b・CFG）: 加速 = 最高速 +15%/20s（速度 pt 換算 +2 相当）/ ネット = Lv +1/20s（上限 3 を超えない）。
// 補完の設計: 大ギア（遅い）が加速で追撃・逃走を立て、小ギア（網弱）がネットで大物に手が届く =
// **機体則（§5）の弱点をフィールドの判断で一時的に埋める**。
// スタック（docs/31 §2.1 追記）: 自己強化バフ = 同種は残時間更新・異種は併存。ログ [ITEM]。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearItemPickup.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;

UENUM()
enum class EXGearItemKind : uint8
{
	Boost,   // 加速（矢羽）
	Net,     // ネット Lv +1（鉄球三つ組）
	Mash,    // 🔴 v48 §4: マッシュ（保持アイテム = セムテックスと同じ保持枠・G で射出）
};

UCLASS()
class XGEAR5_API AXGearItemPickup : public AActor
{
	GENERATED_BODY()

public:
	AXGearItemPickup();
	virtual void Tick(float Dt) override;
	void SetKind(EXGearItemKind K);
	EXGearItemKind Kind() const { return ItemKind; }
	FSimpleDelegate OnItemPicked;   // GameMode が再湧き 50s を予約（セムテックスと同じ運用）

private:
	EXGearItemKind ItemKind = EXGearItemKind::Boost;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Case;        // 透明なガラス箱（共通）
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> GreenLight;  // 下からの緑（共通・緑=拾得）
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Silhouette;         // 中身（種類の区別）
	float Spin = 0.f;
	bool bCaseMidPending = false;   // v47 §7: ショーケース材の初回 Tick 適用
	UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> CaseBars;   // v47 §3a: 12 エッジ枠
	float T = 0.f;
};
