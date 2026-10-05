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

	// ================= 🔴 v62-12 §4（Ric 裁定）: 射撃で落として拾う =================
	//   真因（診断）= 退役でも湧き停止でもなかった。**在るが読めない**。
	//   実測 = census「加速 2/2・ネット 2/2」/ [ITEM-MAP]「走路上・可視=1」で**全時間帯に在った**。
	//   しかし箱は **0.5m・z=30cm**、v62-8 の暗さ（太陽 0）では地面の小箱は見つけられない。
	//   `可視=` は**コンポーネントの可視フラグ**であって「Ric に見つけられるか」ではない
	//   （docs/56 類型B / §1f = 欠陥の定義に一致する量を測っていなかった）。
	//   → 是正 = **空中に出して的にする**。空を背景にすれば silhouette が立ち、
	//     「撃つ → 落ちる → 拾う」という**能動的な関与**が要る = 見つける以前に気づく。
	void MakeAirborne(float GroundZ);
	void AttachBalloon();   // v76: 空中出現の的（PE と同じ作法）          // 空中の的として出す
	bool IsAirborne() const { return AirState == EAirState::Hover; }
	bool IsFalling() const { return AirState == EAirState::Fall; }
	// ショットが当たった = 落下開始（当たったら true。既に落下/接地なら false）
	bool NotifyShotDown();
	FVector AirHitCenter() const;              // 空中判定の中心（被弾判定に使う）
	static float AirHitRadiusCm();
	FSimpleDelegate OnItemPicked;   // GameMode が再湧き 50s を予約（セムテックスと同じ運用）

private:
	EXGearItemKind ItemKind = EXGearItemKind::Boost;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Case;        // 透明なガラス箱（共通）
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> GreenLight;  // 下からの緑（共通・緑=拾得）
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Silhouette;         // 中身（種類の区別）
	float Spin = 0.f;
	bool bCaseMidPending = false;   // v47 §7: ショーケース材の初回 Tick 適用
	UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> CaseBars;   // v47 §3a: 12 エッジ枠
	// 🔴 v76 不合格②（Ric 裁定）: 空中出現したアイテムには**必ずバルーンを付ける**。
	//   PE（捕獲ドローン）と**同じ作法**: 本体の上に浮かぶ球 = 所在と撃墜の的。
	//   欠けると「撃つ → 落ちる → 拾う」の入口が塞がる（docs/39 §2a と同型）。
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Balloon = nullptr;
	float T = 0.f;
	// 🔴 v62-12 §4: 空中 → 落下 → 接地 の 3 状態（Ground = 従来どおり接触で拾える）
	enum class EAirState : uint8 { Ground, Hover, Fall };
	EAirState AirState = EAirState::Ground;
	float AltLogT = 0.f;   // v86 §1: 高度 census の間引き
	float TargetGroundZ = 0.f;   // 落下の着地面
	float GroundSinceT = -1.f;   // 接地した時刻（寿命の起点）
	float HoverPhase = 0.f;
};
