// XGearCaptureDrone — 🔴 v39 §2 捕獲ドローンとバルーン（正典 = docs/39 §2）
//
// 捕獲成立で PE の上に出現し、網で PE を吊って一緒に上昇する（浮上ロジックは Mob 側 = docs/38 §4）。
// ドローン上部の**バルーンだけが被弾点**（本体は撃っても無効 = 狙う技術の要求）。
// ショットがバルーンに命中 → 破裂 → Mob->KnockDownLevitation（PE 落下・中立化）→ ドローン消滅。
// Mob が 25m 到達で得点確定 → 浮上終了 → ドローンは光になって消える。
// 色 = 捕獲者の機体色 / ネット Lv で意匠（リング数）が段階変化 = 空を見れば相手の Lv が読める。
// アセット: 本体 = DRONE_01_std.glb（Ric 生成予定・到着まで engine プロキシ）。網・バルーン・光は UE 側。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearCaptureDrone.generated.h"

class UStaticMeshComponent;
class AXGearMob;
class AXGearPawn;

UCLASS()
class AXGearCaptureDrone : public AActor
{
	GENERATED_BODY()

public:
	AXGearCaptureDrone();
	virtual void Tick(float Dt) override;

	// Held = 吊る PE / Owner = 捕獲者（色・ネット Lv の出所）
	void Setup(AXGearMob* InHeld, AXGearPawn* InOwner);
	// ショットが**バルーン**に当たったときの当たり判定用（本体は無効）
	FVector GetBalloonLoc() const;
	float BalloonHitRM() const;
	// 🔴 v49 §6 シールドポッド（docs/49）: バルーン被弾を TURF_ShieldHits 発まで無効化。
	//   「シールドを剥がす → バルーンを撃つ」の二段駆け引き（傘は全員に見える = 自機色）
	void AttachShield(class AXGearTurfBall* Pod);
	bool HasShield() const { return ShieldHits > 0; }
	FVector GetHeldLoc() const;   // v51 §2: 吊られた PE の位置（ポッド吸着先・バブル中心）
	int32 ShieldHits = 0;
	float ShieldT = 0.f;
	TWeakObjectPtr<class AXGearTurfBall> ShieldPod;
	// v51 §2（docs/50）: 吊られた PE を包む**正球**バブル（球面 UV 乱流・自機色・おせんべい禁止）
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Bubble;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> BubbleMid;
	// 🔴 v55 §3（docs/54）: 残数を**色で読ませる**（R-3「強さは可視化」の情報版）。
	//   撃つ側も守る側も「あと何発か」を知る手段が無かったのが、
	//   「1 発で割れる」という体感の真因だった（数は元から 2 発あった）。
	int32 ShieldMax = 0;
	float ShieldFlashT = 0.f;   // 被弾の波紋（一瞬の衝撃波）
	FVector BubbleScale = FVector::OneVector;   // 波紋で膨らませる基準スケール
	void RefreshShieldVisual();
	static const TCHAR* ShieldTierName(int32 Left);
	void EndShieldVisual();
	bool IsBalloonLive() const { return bActive && !bBalloonBurst; }
	class AXGearPawn* GetOwnerPawn() const { return Owner.Get(); }   // v49 §6: E の吸着先判定
	// バルーン破裂 → PE を落とす（撃墜）。妨害者に得点は入らない（Mob 側の帰属クリアが担う）
	void BurstBalloon(AXGearPawn* By);
	// 🔴 v43 §5-1: bot の撃ち落とし判断用（自分の獲物は撃たない = 所有者の同定）
	AXGearPawn* DroneOwner() const { return Owner.Get(); }
	// registry スロット（DRONE_01_std）。glb 到着まで STD_PROXY = engine メッシュ
	static UStaticMesh* ResolveDroneMesh(bool& bOutGlb);

private:
	// v62-16 ■3: 吊り先が生きているか（孤児ドローンの検出）
public:
	bool HasLiveHeld() const;
	// ══════ 🔴 v180 §1: 色の読みを測るための**置き物モード** ══════
	//   吊る PE が無いと Tick が即 Despawn するので、測定の間だけ追従と消滅を止める。
	//   🔴 **色の経路には一切触らない**（Tint も材も `Setup()` の製品経路のまま）。
	//      測っている量そのものに別の駆動源を作らない（docs/56 類型A）。
	bool bColorRig = false;
	FVector GetBalloonWorld() const { return GetActorLocation() + FVector(0, 0, BalloonZCm); }
	FLinearColor ColorRigTint() const { return Tint; }
protected:
	TWeakObjectPtr<AXGearMob> Held;
	TWeakObjectPtr<AXGearPawn> Owner;
	FLinearColor Tint = FLinearColor(0.3f, 0.7f, 1.f);
	int32 NetLv = 1;
	bool bActive = false;
	bool bBalloonBurst = false;
	float Spin = 0.f;
	// v40 §4: バルーンのアンカー Z（cm）。glb ソケットに依存せず**実測した本体上面 + 半径**で
	// 規約算出（円盤マウント上に載る / 個体差に強い = ネット球の三球編隊と同流儀）。
	// 見た目（Balloon コンポーネント）と判定（GetBalloonLoc）の両方がこの一値を使う = 三一致。
	float BalloonZCm = 0.f;

	UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;      // 本体（被弾無効）
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Balloon;   // 上部の的（唯一の被弾点）
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Hook;      // 吊り網（本体→PE の光条）
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Rings;            // Lv 意匠（リング数 = Lv）
	void Despawn(bool bScored);
};
