// XGearCCGameMode — CORE CONQUEST 専用の GameMode（Ric 裁定 2026-11-06 / REPORT_C1 §2.2 案）。
//
//   🔴 AXGearGameMode（計測のハーネスだけを持つ基底）から派生する。AXGearVSGameMode・AXGearF1GameMode を継がない
//      = PRISMFALL の規則（幕・王・PE・執行・EVO・経済）を 1 行も実行しない。機体クラスは AXGearCCPawn。
//   🔴 CC の真実源はこのクラスに 1 か所（docs/78 §5.2・§5.28）: コアの状態・ゲージ・得点・チーム色・役割の倍率・盤面の配置。
//      HUD・灯・機体は読むだけ。C-2 では制圧と得点は動かさない（入口だけ）。
//   盤面の配置は Content/XGear/Data/cc_*.txt（data/ の写し = 一方向工程）。param level がいまのマップと合うものを読む
//   = 盤面を足してもコードに名前を書かない（docs/65 §1.2）。
#pragma once

#include "CoreMinimal.h"
#include "XGearGameMode.h"
#include "XGearCCGameMode.generated.h"

class AXGearCCPawn;
class APointLight;
class AXGearShell;

UENUM()
enum class EXGearCCCore : uint8 { Neutral, CapturingA, CapturingB, OwnedA, OwnedB, Contested };

struct FXGearCCSite  { FString Name, Kind; FVector2D P = FVector2D::ZeroVector; int32 Team = -1; };
struct FXGearCCSpawn { int32 Team = 0; FVector2D P = FVector2D::ZeroVector; float YawDeg = 0.f; };
struct FXGearCCRoute { FString Name; int32 Team = 0; TArray<FVector2D> Pts; };

UCLASS()
class XGEAR5_API AXGearCCGameMode : public AXGearGameMode
{
	GENERATED_BODY()

public:
	AXGearCCGameMode();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual FString PerfSectionName() const override { return TEXT("cc"); }
	static AXGearCCGameMode* Get(const UWorld* W);

	// ════ 真実源（書くのはこのクラスだけ）════
	EXGearCCCore CoreState = EXGearCCCore::Neutral;
	float CaptureGauge = 0.f;         // 0..1（C-3）
	int32 Score[2] = { 0, 0 };        // C-3
	int32 PlayerTeam = 0;             // 自機のチーム（0 = A）。色は相対（自分のチーム = 青）
	FLinearColor TeamColor(int32 Team) const;
	FLinearColor CoreColor() const;   // コアの所有の灯の色（中立 = 無彩色）
	float CoreCd() const;             // コアの所有の灯の強さ cd（xgear.CCCoreCd・既定 = CoreLightLm）
	float BaseCd() const;             // 拠点の灯の強さ cd（xgear.CCBaseCd・既定 = BaseLightLm）
	float GlowMul() const;            // 機体の足元の灯の倍率（xgear.CCGlowMul・既定 1）
	float HeadMul() const;            // 機体の前照灯の倍率（xgear.CCHeadMul・既定 1）
	int32 BlueCandIdx() const;
	float MobilityEff(int32 RoleIdx) const;   // 圧縮後の機動の倍率
	float RoleVMax(int32 RoleIdx) const;
	float RoleAcc(int32 RoleIdx) const;
	float RoleOmega0(int32 RoleIdx) const;
	FString GearKeyForRole(int32 RoleIdx, bool* bOutSubstitute = nullptr);   // 役割 → 取込の鍵（資産が無い役割は ASSAULT で代用）
	bool GearYawFix(const FString& Key, float& OutYawFixDeg);
	static bool IdleFwdOn();

	// ════ 盤面の配置 ════
	void EnsureLayout();
	bool bLayoutLoaded = false;
	FString LayoutFile;
	TMap<FString, FString> Params;
	TArray<FXGearCCSite> Sites;
	TArray<FXGearCCSpawn> Spawns;
	TArray<FXGearCCRoute> Routes;
	float ZoneRM = 20.f, SpireRM = 5.f, PlazaRM = 44.f;
	FVector2D BoundsMin = FVector2D(-230.f, -120.f), BoundsMax = FVector2D(230.f, 120.f);
	static FVector MapToWorld(const FVector2D& P, float ZCm = 0.f) { return FVector(P.X * 100.f, -P.Y * 100.f, ZCm); }
	static FVector2D WorldToMap(const FVector& W) { return FVector2D(W.X / 100.f, -W.Y / 100.f); }
	static float MapYawToWorld(float YawDeg) { return -YawDeg; }

	AXGearCCPawn* PlayerPawn() const;
	void RefreshLooks();              // チーム色の候補が変わった → 灯と機体へ配る

protected:
	virtual void OnSmokeEnd() override;
	virtual void LogRuleVerification(float SmokeSec) override;   // PRISMFALL の規則の検証行は CC では出さない

private:
	void FirstTick();
	void SpawnSiteLights();
	void SpawnDummies();
	void TickPracticeKeys(float Dt);
	void SetColorRow(bool bOn);
	void TickRig(float Dt);
	void RigGrid();
	void LogBoot();
	bool bFirstTickDone = false;
	bool bGearSumLogged = false;
	void LogGearSum(const TCHAR* When);
	UPROPERTY() TObjectPtr<AXGearShell> ShellActor;
	UPROPERTY() TArray<TObjectPtr<APointLight>> SiteLights;
	TArray<FString> SiteLightKinds;   // SiteLights と同じ並び（core / baseA / baseB / site）
	UPROPERTY() TArray<TObjectPtr<AXGearCCPawn>> Dummies;
	UPROPERTY() TArray<TObjectPtr<AActor>> ColorRowActors;
	TMap<FString, float> GearYawFixMap;
	bool bGearInfoLoaded = false;
	TSet<FString> GearKeysHave;
	int32 LastBlue = -99, LastCoreOwner = -99, LastRole = -99;
	float LastCoreCd = -99.f, LastBaseCd = -99.f, LastGlowMul = -99.f, LastHeadMul = -99.f;
	float LastMobK = -99.f;
	bool bKeyLatch[10] = { false };
	bool bColorRow = false;
	TArray<FString> ColorNames;       // 色見本の標本（名前・床の点・灯の色）= 撮った枚から色を読む窓の位置をログに出す
	TArray<FVector> ColorPts;
	TArray<FLinearColor> ColorCols;
	float ColorLogT = 0.f;
	double StartReal = -1.0;

	// ---- 計測リグ（xgear.CCRig）----
	int32 RigStep = -1;       // 実行中の段（-1 = 止まっている）
	int32 RigSub = 0;         // 段の中の番号（役割・経路）
	int32 RigPhase = 0;
	float RigT = 0.f;
	float RigLogT = 0.f;
	FVector2D RigP0 = FVector2D::ZeroVector;
	float RigYaw0 = 0.f, RigBody0 = 0.f, RigVMaxSeen = 0.f, RigT95 = -1.f;
	FVector2D RigPrevP = FVector2D::ZeroVector;
	float RigPrevYaw = 0.f, RigPrevT = 0.f;
	int32 RigWall0 = 0;
	TArray<int32> RigQueue;
	bool bRigArmed = false;
	void RigBegin(int32 Step);
	void RigNext();
	bool RigFollow(AXGearCCPawn* P, const FXGearCCRoute& R, float Dt);
	int32 RigSeg = 0;
	float RigDist = 0.f, RigAccV = 0.f, RigAccVT = 0.f, RigAccW = 0.f, RigMaxW = 0.f;
	int32 RigAccN = 0;
	// ---- 実キーの経路のリグ（段 7）----
	void TickKeyRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0);
	void KeyInject(const FKey& K, bool bDown);
	int32 KeyStep = 0, KeyOk = 0, KeyNg = 0;
	float KeyT = 0.f;
	bool bKeyHeld = false;
	int32 KeyEdges[10] = { 0 };       // 確認部屋のキーの立ち上がりを数える（1 回の押下で 1 回）
	int32 KeyEdge0 = 0, KeyRole0 = 0, KeyCore0 = 0;
	FString KeyBad;
	FVector2D WalkMin = FVector2D(1e9f, 1e9f), WalkMax = FVector2D(-1e9f, -1e9f);
};
