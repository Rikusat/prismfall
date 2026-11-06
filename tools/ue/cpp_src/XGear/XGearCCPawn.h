// XGearCCPawn — CORE CONQUEST 専用の機体（Ric 裁定 2026-11-06: PRISMFALL の規則が書かれたクラスを 1 つも実体化しない）。
//
//   🔴 AXGearPawn を継がない。回転（RPM）・胴体の自転・クラッシュの勝敗・執行・EVO・家族色・キルストリーク・ネット・ターフを
//      1 つも持たない（docs/78 §3.0 の ③）。持つのは: 当たり（船体の箱）/ 胴体（回らない）/ 足元の灯と前照灯（チーム色）/
//      舵の動き（UXGearCCMovement）/ カメラ / 入力 / リグとあとの bot のための操縦の口（SetDrive）。
//   HP・撃破・リスポーン・射撃・スキルは C-3 以降（本版では入れない）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "XGearCCPawn.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class UPointLightComponent;
class USpotLightComponent;
class UCameraComponent;
class UXGearSpringArm;
class UXGearCCMovement;

UCLASS()
class XGEAR5_API AXGearCCPawn : public APawn
{
	GENERATED_BODY()

public:
	AXGearCCPawn();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual UPawnMovementComponent* GetMovementComponent() const override;

	// ---- 設定（GameMode が書く。真実源は GameMode）----
	int32 Team = 0;                 // 0 = A / 1 = B
	int32 RoleIdx = 0;              // XGearCC::Roles の添字
	FString GearKey;                // 取込の鍵（例 CC_ASSAULT_01）。空 = 役割の名前から決める
	bool bHasColorOverride = false; // 色見本の列（チーム色の候補を並べる）
	FLinearColor ColorOverride = FLinearColor::White;

	void Configure(int32 InTeam, int32 InRole, const FString& InGearKey);
	void ApplyRole(int32 InRole);
	void ApplyGear(const FString& Key, bool bQuietIfMissing = false);   // bQuietIfMissing: 見つからなくても行を出さない（あとで再試行する）
	void ApplyTeamLook();           // 灯の色と強さを真実源から読み直す
	void SetHeadlightOn(bool bOn);  // 色見本を並べている間、列の外の機体の前照灯を消す（台に掛かるため）
	void ApplyCameraCfg();

	// ---- 操縦の口（リグ・あとの bot）。bRigDriven の間は入力を読まない ----
	bool bRigDriven = false;
	void SetDrive(float Throttle, float Steer, bool bBrake);
	void PlaceAt(const FVector2D& MapXY, float MapYawDeg);   // 盤面の座標（m・東 = 0°）へ置き直す

	// ---- 計器 ----
	FVector2D MapXY() const;        // 盤面の座標 m
	float MapYawDeg() const;        // 盤面の向き（東 = 0・反時計回り）
	float SpeedMps() const;
	float BodyRelYawDeg() const;    // 胴体が船体の箱に対して回っている角度（0 のまま = 自転していない）
	float HullLenM = 3.2f, HullWidM = 2.0f, HullHgtM = 0.84f;
	bool bGearLoaded = false;
	float GearYawFixDeg = 0.f;      // 取込メッシュの機首を +X へ向ける回転（content が測って cc_gears.txt に書く）

	UPROPERTY() TObjectPtr<UBoxComponent> Hull;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY() TObjectPtr<UPointLightComponent> UnderGlow;
	UPROPERTY() TObjectPtr<USpotLightComponent> Headlight;
	UPROPERTY() TObjectPtr<UXGearSpringArm> Arm;
	UPROPERTY() TObjectPtr<UCameraComponent> Cam;
	UPROPERTY() TObjectPtr<UXGearCCMovement> Move;

private:
	void PollInput(float Dt);
	bool IsFrozenByShell() const;
	void SnapToFloor();
	float LogT = 0.f;
	bool bLookApplied = false;
	int32 CamCfgSeen = -1;
	int32 LagHoldFrames = 0;       // 置き直しの直後はカメラの遅れを切る（遠くから滑って追い付かない）
	float GearRetryT = 0.f;        // 資産の形が見つかるまで再試行する（資産の登録簿が起動直後は答えない）
	int32 GearRetryLeft = 20;
};
