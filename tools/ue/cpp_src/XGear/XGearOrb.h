// XGearOrb — ENERGY_ORB（v12 / docs/27 E-3・docs/26 §7a Q4 =【案X】）
//
// 🔴 **オーブが進化の唯一の経路**（スコア閾値進化 G-1 は破棄）。
//    「強くなりたければオーブの湧く危険地帯へ行け」= 蟲毒。スコア = 順位 / オーブ = 強さ、と役割分離。
// 配置（GameMode が生成）: 管轄内 / 塔頂上（開空帯 60m 超）/ 収束期は中央に追加湧き。
//    **中立地帯には湧かない** = 危険地帯へ行く動機の物理化。
// 出現時: 光の柱で全体へ位置告知（壺に餌を落とす演出）。
// 見た目: 参考画像3（円環コア）は後日。それまでエンジン球 + 発光材のプロキシ（スロット方式）。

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
	virtual void NotifyActorBeginOverlap(AActor* OtherActor) override;

	// 生成側（GameMode）が付ける区分。ログと配置意図の突合用
	UPROPERTY(EditAnywhere, Category = "XGear")
	FString SpawnTag = TEXT("JUR");     // JUR / TOWER / CENTER / **DROP**（v25: 執行ドロップ）

	// 🔴 v25: 執行ドロップは**寿命**を持つ（永続だと戦場が散らかる）。0 = 無期限（従来の配置）
	UPROPERTY(EditAnywhere, Category = "XGear")
	float LifeSec = 0.f;

	// 🔴 v25: **拾われたら消える**（復活しない）。旧来の定期湧きだけが respawn を持っていた。
	//    実測で SEED/DROP も 30s で復活しており、「オーブは執行のドロップのみ」が
	//    成立していなかった（= 定期供給が裏口から残っていた）。
	UPROPERTY(EditAnywhere, Category = "XGear")
	bool bOneShot = false;

	void Announce();                    // 光の柱（出現告知）を出す
	// v14: 徘徊機体もオーブを狙う（= 奪い合いが成立する）ため、活性を外から問える必要がある
	bool IsOrbActive() const { return RespawnTimer <= 0.f; }
	// v14 C-1 停電: 光柱・発光を落とす/戻す（機体の光だけが残る 10 秒）
	void SetEnvLightDim(float K);

	// ---- v32 §2 スティール（docs/32）: 拾いかけ状態 ----
	// 接触即取得を廃し、吸収 0.8s（STEAL_AbsorbSec）を要する。吸収中に**他機体の Clash** を
	// 受けると衝突ベクトル方向へ弾かれ、再び中立になる（デスボックス現場の小競り合い）。
	bool IsAbsorbing() const { return Absorber.IsValid(); }
	class AXGearPawn* AbsorberPawn() const;
	int32 EjectCount() const { return EjectN; }

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> Sphere;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Pillar;   // 光の柱
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Thread;   // v32: 光の糸（吸収の可視化）
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Glow;

private:
	float RespawnTimer = 0.f;
	float EnvDimK = 1.f;   // 停電の減光係数（1 = 通常）
	float PillarTimer = 0.f;
	float Spin = 0.f;
	void SetOrbActive(bool bActive);
	// ---- v32 §2 スティール ----
	TWeakObjectPtr<class AXGearPawn> Absorber;
	float AbsorbT = 0.f;
	float AbsorbStartWorldT = -1.f;
	int32 EjectN = 0;              // 弾かれた回数（お手玉防止 = 吸収時間の短縮 =【暫定裁定 V32-1】）
	float AbsorbNeedSec() const;
	void StartAbsorb(class AXGearPawn* P);
	void CancelAbsorb(const TCHAR* Why);
	void FinishAbsorb();
	void EjectFrom(class AXGearPawn* P);
	void UpdateThread(class AXGearPawn* P);
};
