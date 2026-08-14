// XGearPawn — ギアマシン プロトタイプ（P2 D-1 スパイク）
//
// 検証対象（docs/02 §2.0 実装原則）:
//   ・クラッシュ判定 = サーバ側の水平カプセル + スイープ円（Chaos の剛体衝突に任せない）
//   ・回転はアニメーション表現、判定は数式解決、の分離
// 本スパイクはローカル1人（ネットワークなし）。判定はすべて本クラスの Tick 内数式に
// 閉じているため、ネットワーク化時はこの部分をサーバ実行に移すだけでよい構造にしてある。
//
// スコープ外（裁定どおり実装しない）: HP ダメージ適用・死亡・ブレード耐久/奪取・AI・ビーム。
// ClashPower と would-be HP ダメージは算出してログ/画面表示のみ。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "XGearPawn.generated.h"

class UCapsuleComponent;
class UStaticMeshComponent;
class USpringArmComponent;
class UCameraComponent;
class UXGearMovementComponent;

// クラッシュ当事者の式パラメータ（Pawn / ダミーを同じ式に載せるための共通形）
struct FXGearClashParty
{
	float RPMn = 0.f;
	float MassRel = 1.f;      // DT_Machines.mass 0.8–1.4
	float EdgeSharpness = 1.f;
	int32 SpinDir = 1;        // +1 CW / -1 CCW
	FVector Location = FVector::ZeroVector;
	FVector Forward = FVector::ForwardVector;
};

UCLASS()
class XGEAR5_API AXGearPawn : public APawn
{
	GENERATED_BODY()

public:
	AXGearPawn();

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;

	// ---- 機体パラメータ（docs/02 §1c.6 / §2.1。エディタで値域検証用に編集可） ----
	UPROPERTY(EditAnywhere, Category = "XGear|Body", meta = (ClampMin = "0.1"))
	float SocketRadiusM = 0.38f;              // v0.8.1 較正値

	UPROPERTY(EditAnywhere, Category = "XGear|Body", meta = (ClampMin = "0.1"))
	float BladeLengthM = 0.40f;               // L=0.40 → R_tip 0.78 → 全幅 √3×0.78 ≈ 1.35 m

	// 進化倍率（1.0 = TIER0 1.35m 基準。階段: 1.0 / 1.148 / 1.304 / 1.407 = 全幅比）
	UPROPERTY(EditAnywhere, Category = "XGear|Body", meta = (ClampMin = "0.5"))
	float EvolutionScale = 1.0f;

	UPROPERTY(EditAnywhere, Category = "XGear|Clash", meta = (ClampMin = "0.8", ClampMax = "1.4"))
	float MassRel = 1.0f;

	UPROPERTY(EditAnywhere, Category = "XGear|Clash", meta = (ClampMin = "0.8", ClampMax = "1.2"))
	float EdgeSharpness = 1.0f;

	// Cruise は DT_Machines 未定のため暫定値（docs/02 §1.1）
	UPROPERTY(EditAnywhere, Category = "XGear|Spin", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float Cruise = 0.70f;

	// スパイクでは HP を減らす攻撃がないため、§1.2b の HP→失速結合はこの擬似値で確認する
	UPROPERTY(EditAnywhere, Category = "XGear|Spin", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float HPn = 1.0f;

	UPROPERTY(EditAnywhere, Category = "XGear|Spin")
	int32 SpinDir = 1;

	// ---- ランタイム状態（§1.1） ----
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "XGear|State")
	float RPMn = 0.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "XGear|State")
	float Energy = 100.f;

	// 判定半径（m）= R_tip × evolution_scale（docs/02 §1c.6）
	float SweepRadiusM() const { return (SocketRadiusM + BladeLengthM) * EvolutionScale; }
	float CruiseEff() const;

	FXGearClashParty MakeParty() const;

	// 敗者側の適用（ノックバック + RPMn ロス。HP は適用しない = スコープ外）
	void ApplyClashLoss(float Delta, const FVector& KbDirection, float WinnerPower);
	void ApplyClashKnockback(const FVector& KbDirection, float SpeedMps);
	void NotifyClashResult(const FString& Text);   // 画面表示用（両当事者へ配る）

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> BladeMarker;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> SpringArm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UXGearMovementComponent> Movement;

	virtual void OnConstruction(const FTransform& Transform) override;

private:
	void PollInput(float Dt);            // キーポーリング（Enhanced Input のアセット設定を不要にする）
	void UpdateSpinAndEnergy(float Dt);  // §1.2 / §9 A-2
	void UpdateVisualSpin(float Dt);     // §2.0: 見た目だけの回転
	void UpdateFacing(float Dt);         // 向き = 最後の移動方向（§1c.5）
	void ResolveClashes();               // §2.0/§2.1: スイープ→数式解決
	void ResolveClashPair(AActor* Other, const FXGearClashParty& Mine, const FXGearClashParty& Theirs);
	void DrawDebug() const;

	FVector PrevLocation = FVector::ZeroVector;
	FVector MoveInputWorld = FVector::ZeroVector;
	float EnergyRegenTimer = 0.f;
	float SpinFlipTimer = 0.f;
	bool bBraking = false;
	bool bPrevDash = false;
	bool bPrevFlip = false;

	// 同一ペアの連続判定を抑止（毎 Tick 接触し続けるため）
	TMap<TWeakObjectPtr<AActor>, float> LastClashTime;

	// 画面表示用の直近クラッシュ結果
	FString LastClashText;
	float LastClashFlash = 0.f;

	void SpendEnergy(float Amount);
	static float AngleFactorOf(const FXGearClashParty& Attacker, const FXGearClashParty& Defender);
	static float PowerOf(const FXGearClashParty& Self, float AngleFactor, float SpinRelative);
};
