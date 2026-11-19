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
#include "XGearCCTuning.h"
#include "XGearCCGameMode.generated.h"

class AXGearCCPawn;
class APointLight;
class AXGearShell;
class UStaticMeshComponent;
class UMaterialInterface;

UENUM()
enum class EXGearCCCore : uint8 { Neutral, CapturingA, CapturingB, OwnedA, OwnedB, Contested };

struct FXGearCCSite  { FString Name, Kind; FVector2D P = FVector2D::ZeroVector; int32 Team = -1; };
struct FXGearCCSpawn { int32 Team = 0; FVector2D P = FVector2D::ZeroVector; float YawDeg = 0.f; };
struct FXGearCCRoute { FString Name; int32 Team = 0; TArray<FVector2D> Pts; };
struct FXGearCCFrame { FString Name, Kind; FVector2D P = FVector2D::ZeroVector; float ZM = 0.f, YawDeg = 0.f, PitchDeg = 0.f, Fov = 0.f, OrthoM = 0.f; };   // OrthoM > 0 = 平行投影の幅 m（設計の top）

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
	// 🔴 C-4H（Ric 2026-11-16・docs/84）: 挙動の組・エイムの組（xgear.CCRide / CCHand / CCAim）。0 = C-4H の前
	int32 HandIdx() const;
	int32 AimIdx() const;
	const XGearCC::FHandSet& Hand() const;
	const XGearCC::FAimSet& Aim() const;
	int32 AimSensStep() const;
	float AimSensDeg() const;         // マウスの 1 カウントあたりの角 °（組の値 × 感度の段。xgear.CCAimSens で直に上書き）
	float AimTauSec() const;          // 照準の追従の時定数 s
	void FillMove(int32 RoleIdx, class UXGearCCMovement* M) const;   // 役割と挙動の組から決まる数を全部 M へ書く
	static bool RigBoostOn();         // xgear.CCRigBoost（リグの機体がブーストを使う）
	// 🔴 C-4H 段 2（Ric 2026-11-17）: Shift = 自由アングル（進行方向を固定 + 全方向エイム）
	int32 FreeLookToggle() const;     // 0 = 押している間（既定）/ 1 = 切り替え
	int32 FreeLookReturn() const;     // 0 = すぐ / 1 = なめらか（既定）/ 2 = 船体がその向きへ向き直る
	int32 FreeLookNums() const;       // 0 = 保持の組（エイム 2）の数（既定）/ 1 = 今のエイムの組と同じ数
	float FreeLookYawLimit() const;   // 左右の範囲（船首から）。180 = 全方向
	float FreeLookReturnTau() const;  // なめらかに戻る時定数 s
	const XGearCC::FAimSet& FreeLookSet() const;
	float FreeLookSens() const;
	float FreeLookTau() const;
	static const TCHAR* FreeLookReturnName(int32 R);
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
	TArray<FXGearCCFrame> Frames;    // 批評役に渡す框（配置ファイルの frame 行・xgear.CCRig 8 で撮る）
	TArray<FXGearCCRoute> Loops;     // C-2N-B: 周回の道（配置ファイルの loop 行・閉じた折れ線・書いた物のまま = 写しを作らない）
	bool bMirrorY = false;           // C-2N-B: param team_mirror = y（陣営の写し = y → −y）。既定 = x（盤面 A = 東西）
	float FallZM = -3.f;             // C-2N-B: param fall_z（これより下 = 落ちた）
	float ZoneRM = 20.f, SpireRM = 5.f, PlazaRM = 44.f;
	FVector2D BoundsMin = FVector2D(-230.f, -120.f), BoundsMax = FVector2D(230.f, 120.f);
	static FVector MapToWorld(const FVector2D& P, float ZCm = 0.f) { return FVector(P.X * 100.f, -P.Y * 100.f, ZCm); }
	static FVector2D WorldToMap(const FVector& W) { return FVector2D(W.X / 100.f, -W.Y / 100.f); }
	static float MapYawToWorld(float YawDeg) { return -YawDeg; }

	AXGearCCPawn* PlayerPawn() const;
	bool IsKitBoard() const;          // 新盤面（param builder kit）= L-A（docs/80）を掛ける盤面。盤面 A には掛けない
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
	int32 LastScenery = -999;          // C-2R: 盤面の外の物の群れ（xgear.CCScenery）を最後に配った値
	void ApplyScenery(int32 Mask);     // タグ CC_SCN_RIM / CC_SCN_FAR / CC_SCN_CLOUD の群れを出し入れする（灯も同じ群れのタグで）
	int32 LastFloorLook = -999;
	void ApplyCCMPC(const TCHAR* Why);      // C-2R Round 2: MPC_XGearCC へ表 / cvar の値を書き、読み戻して [CC-MPC]
	void ApplyZoneLine();                   // 縁の線（CC_ZONELINE1 = R1 / CC_ZONELINE2 = 立てた帯）
	void ApplyCoreLightShape();             // コアの灯の影・光源半径
	void ApplyBlockLid();                   // 塊の蓋（CC_LID_IN = 1 / CC_LID_OUT = 2 / CC_LIDPROBE = 4）
	FString LastR2Key;                      // 上の cvar の組を最後に配った値（文字列で比べる）
	bool bCoreReadback = false;
	double CoreReadbackAt = 0.0;
	float BuiltSecondFog = -1.f;       // 17 が建てた霧の第 2 層の密度（起動時に読む）
	float LastCloudFog = -999.f;
	void ApplyCloudFog();              // 霧の第 2 層 = 雲海のビット（4）と xgear.CCCloudFog に連動
	// C-2N-B: 盤面の光（太陽・空の光・霧・大気）を確認部屋で部品ごとに切る口（xgear.CCKit*）。最初に読んだ値 = 建てた値
	void ApplyKitLook();
	FString LastKitLookKey;
	int32 LastKitParts = -999;          // xgear.CCKitParts（新盤面の部品の見え）
	// 🔴 C-2N-D: 盤面の資産 ↔ 仮の形（xgear.CCKitAsset）。見えの規則は 1 か所 = 群れ（CCScenery）・部品（CCKitParts）・資産のビットを全部見る
	int32 LastKitAsset = -999;
	bool ShowKitActor(const AActor* A) const;
	void ApplyKitAssets();
	void ApplySubTree();                // 🔴 C-4H 段 7: サブ拠点の結晶の樹（xgear.CCSubTree）
	int32 LastSubTree = -999;
	int32 LastIsleState = -999;         // 🔴 C-4H 段 7: xgear.CCIsleState（中州の状態の色の見本）
	int32 LastIsleBody = -999;          // 🔴 C-4H 段 7（D-5）: xgear.CCIsleBody
	void ApplyCamPillars();             // 🔴 C-4H 段 8: カメラだけを止める見えない柱（xgear.CCCamPillar）
	int32 LastCamPillar = -999;
	bool bCamPillarsTried = false;
	TArray<TWeakObjectPtr<class AStaticMeshActor>> CamPillars;
	TArray<FVector2D> CamPillarSite;
	TArray<FVector2D> CamPillarZ;       // 台座の上面 z・柱の頂 z（cm）
	int32 LastSight = 0;                // C-2N-D: xgear.CCSight（射線の検算 = 値が変わるたびに 1 回）
	int32 LastShade = 0;                // 🔴 C-2P: xgear.CCShade（光の公平の計器 = 値が変わるたびに 1 回）
	void ProbeShade();
	bool bFrameExtraAdded = false;      // C-2N-D: xgear.CCFrameExtra を Frames へ足した（1 回だけ）
	void ProbeSight();
	void ProbeWall();                   // 🔴 C-2N-G: 腰壁の検算 = 壁の面に当たる線（床 +0.5m）は止まり、壁の上（床 +1.5m）を越える線は通る（箱ごと）
	TSet<int32> SightDone;              // C-2N-G: xgear.CCSight の値ごとに 1 回だけ（框の A/B の往復で繰り返さない）
	int32 LastCrystalLook = -999, LastCrystalSort = -999, LastCrystalDup = -999;   // 🔴 C-2N-G: xgear.CCCrystalLook / CCCrystalSort / CCCrystalDup
	FString LastKitMark = TEXT("<init>");   // xgear.CCKitMark（類を印の材へ）
	int32 LastMarkState = -999, LastKitSDF = -999;   // xgear.CCMarkState / CCKitSDF
	int32 LastLAGenMats = -1;                        // L-A: xgear.LA / LAParam の世代（変わったら材を配り直す）
	int32 LastLBGenMats = -1;                        // L-B: xgear.LB / LBParam の世代（変わったら材と見えを配り直す）
	float BuiltSunContact = -1.f;                    // L-B ビット 2: 太陽の接地の陰の建てた値
	float BuiltSkyMinOcc = -1.f;                     // L-B ビット 2: 空の光の遮蔽の下限の建てた値
	// 🔴 L-B ビット 4（大気）/ 8（空の層）: 18 が置いた雲の層 v2（CCK_LB_MIST）・前の霧の面（CCK_SLOT_MIST）・空の層の球（CCK_LB_SKY）
	bool bLBAtmosCached = false;
	TArray<TWeakObjectPtr<AActor>> LBMistActors;
	TArray<float> LBMistBuiltZ;
	TWeakObjectPtr<AActor> LBMistOrig, LBSkyActor;
	TArray<TWeakObjectPtr<AActor>> LB2Actors;        // L-B 段 2: タグ CCK_LB2_* / CCK_LB2X_* のアクタ
	FString LastLBAtmosKey = TEXT("<init>");
	float BuiltSecondFall = -1.f, BuiltSecondOffset = 0.f;
	int32 BuiltShaftOn = -1;
	float BuiltShaftScale = 0.f;
	TMap<TObjectPtr<class ULightComponent>, float> LBLightBuilt;   // L-B の灯（根・コア）の建てた強さ
	void ApplyLBRender();                            // L-B ビット 2: VSM・距離場の陰のコンソール変数を毎フレーム確かめる（框の A/B のコマンドが書き換えても戻す）
	// 🔴 L-B 段 1: 結晶の見せ方の有効値（xgear.CCCrystalLook を明示 = その値 / 既定 −1 = L-B の結晶のビットが入なら 5 = v2・切なら 18 が焼いたタグ = 1 = (a)）
	int32 CrystalLookEff() const;
	mutable int32 CrystalLookDefTag = -2;            // 18 が焼いたタグ CCK_CRYSTALLOOK_n（−2 = まだ読んでいない）
	UPROPERTY(Transient) TMap<FString, TObjectPtr<class UMaterialInstanceDynamic>> SubTreeMIDs;   // 🔴 C-4H 段 7（D-5）: 樹の類ごとの状態（State）
	UPROPERTY(Transient) TMap<TObjectPtr<UMaterialInterface>, TObjectPtr<class UMaterialInstanceDynamic>> GemMIDs;   // CORE2 の状態（State・PulseHold）
	float LastCoreScale = -999.f;                    // L-A §0: xgear.CCCoreScale（測る口）
	int32 LastKitGeom = -999;                        // L-A §3: xgear.CCKitGeom（ジオメトリ表示の枚）
	UPROPERTY(Transient) TMap<FString, TObjectPtr<class UMaterialInstanceDynamic>> GeomMIDs;
	void ApplyCoreScale();
	void ApplyKitMaterials();
	TMap<TObjectPtr<UStaticMeshComponent>, bool> KitSdfOrig;
	TMap<TObjectPtr<AActor>, bool> KitBuiltHidden;   // 大気・空の雲の建てた隠れ（xgear.CCKitAtmos -1 = これに戻す）
	TMap<TObjectPtr<UStaticMeshComponent>, TArray<TObjectPtr<UMaterialInterface>>> KitMarkOrig;
	// 🔴 L-A で見つけた落ち方（ラン 1 = 框 23 で ACCESS_VIOLATION 0x0）: KitMarkOrig は UPROPERTY でない = 印の材へ差し替えた間に元の材が GC で回収され、
	//    戻すときにぶら下がりを踏んだ（C-2N-B からの潜在不具合・ランが長くなって表に出た）→ 元の材をここで GC から守る
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInterface>> KitOrigKeep;
	// C-2N-C: コアの材（基の材 = 不透明 (b) / 半透明 (a)）ごとの動的な材 = 材のスカラ State に xgear.CCMarkState を書く（GC から守る = UPROPERTY）
	UPROPERTY(Transient) TMap<TObjectPtr<UMaterialInterface>, TObjectPtr<class UMaterialInstanceDynamic>> CoreMIDs;
	int32 LastCoreLook = -999;          // xgear.CCCoreLook（0 不透明 + 縁 + 内側の光 / 1 本物の半透明）
	float LastCorePulse = -999.f;       // xgear.CCCorePulse（争奪の脈打ちを端で止める = 測る口）
	bool bKitBuiltRead = false;
	float BuiltSunLux = -1.f, BuiltSkyInt = -1.f, BuiltFogDensity = -1.f, BuiltEV = -99.f, BuiltEmisK = -1.f, BuiltSkyLum = -1.f;
	FLinearColor BuiltSunColor = FLinearColor::White;
	// L-A（docs/80 §13.5 夕暮れ）: 建てた値（最初に読んだ値）= ビットを切ったときの戻す先
	FRotator BuiltSunRot = FRotator::ZeroRotator;
	float BuiltSunSpec = -1.f;          // L-A §1（C-168）: 太陽の SpecularScale の建てた値
	float BuiltMieScale = -1.f, BuiltMieAniso = -1.f, BuiltFogStart = -1.f, BuiltFogDirExp = -1.f, BuiltFogDirStart = -1.f;
	FLinearColor BuiltMieColor = FLinearColor::White, BuiltFogInscat = FLinearColor::White, BuiltFogDirLum = FLinearColor::Black;
	float LastLampSpec = -999.f, LastSiteSpec = -999.f, LastCoreSpec = -999.f;
	void ApplyLightSpecs(const TCHAR* Why);   // C-2R 提案 1: 道標・サブ拠点・コアの灯の SpecularScale を配り、部品から読み戻して [CC-LIGHTS] に印字
	float LampSpec() const;
	float SiteSpec() const;
	float CoreSpec() const;
	void ApplyFloorLook(int32 Look);   // タグ CC_FLOOR の床の材: 0 = M_CC_Floor（C-2）/ 1 = M_CC_FloorV2（C-2R）
	void RunAbCmds(bool bA, int32 BState = 0);   // 框の A/B のとき、A / B の状態へ切り替えるコマンド（xgear.CCFrameABCmdA / B・| 区切り。B は || で複数の状態）
	int32 AbStateCount() const;        // B の状態の数（|| 区切り・最低 1）
	float LastMobK = -99.f;
	bool bKeyLatch[16] = { false };
	FString LastRideKey;              // 🔴 C-4H: 挙動の組・エイムの組を最後に印字した値
	void LogHandTable(const TCHAR* Why);
	UPROPERTY(Transient) TObjectPtr<class UXGearCCMovement> ScratchMove;   // 表の印字用（式を 1 か所から読むための置き場。どの機体にも付いていない）
	bool RigWantBoost(const TArray<FVector2D>& Pts, int32 Seg, bool bLoop, AXGearCCPawn* P, float ErrDeg) const;
	float RigLookScale(const AXGearCCPawn* P) const;
	// ---- 🔴 C-4H 段 3: 落とし口の入り方の行列（段 17・盤面 B・xgear.CCRig 17）----
	void TickHatchRig(float Dt, AXGearCCPawn* P);
	struct FHatchTrial
	{
		FString Name;
		FVector2D Start = FVector2D::ZeroVector;
		float StartYaw = 0.f, StartZ = 0.f, VTgt = 99.f;
		TArray<FVector2D> Way;
		bool bBoost = false, bExpectDrop = true, bKeys = false, bHKey = false;
		int32 Hatch = -1;
		FString Code;                 // ASCII の札（xgear.CCHatchRigOnly で絞る）
		float LipMin = 0.f, LipMax = 999.f;   // 縁を越えたときの速さの帯（外れ = 未測定）
	};
	TArray<FHatchTrial> HatchTrials;
	int32 HatchTi = 0, HatchWay = 0, HatchPhase = 0, HatchDrop0 = 0, HatchFall0 = 0, HatchWall0 = 0, HatchOk = 0, HatchNg = 0, HatchNa = 0, HatchBridge0 = -1, HatchLip0 = 0;
	float HatchT = 0.f, HatchVMax = 0.f, HatchVLip = 0.f, HatchSupT = 0.f, HatchEscT = -1.f;
	FString HatchBad;
	int32 HatchKeyIdx = 0, HatchKeyPend = -1;   // 🔴 段 3: H キー（落とし口の練習）= 次の口・置くのを待っている口
	int32 HatchKeyNoop = 0, KeyHatchNoop0 = 0;  // 落とし口が無い盤面で H を受けて何もしなかった回数（実キーのリグの証人）
	float HatchKeyPendT = 0.f;
	FVector2D KeyPos0 = FVector2D::ZeroVector;
	float HatchCamLogT = 0.f, HatchFallT0 = -1.f, HatchLandT0 = -1.f;
	int32 HatchShotMask = 0;
	int32 HatchBad0 = 0, HatchRet0 = 0, HatchFirstHatch = -1;   // 🔴 C-4H 段 6: 試しの始めの 🔴 の降下の数・戻った数 / 最初の着地の落とし口
	bool bHatchPendSeen = false; float HatchRetT = -1.f;        // 🔴 C-4H 段 6: この試しで保留を見た / 保留が閉じてからの秒
	// ---- エイムのリグ（段 14）----
	void TickAimRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0);
	int32 AimStep = 0, AimOk = 0, AimNg = 0;
	float AimT = 0.f;
	double AimInj = 0.0, AimIn0 = 0.0;
	float AimA0 = 0.f, AimA1 = 0.f, AimMaxAbs = 0.f, AimLastFastT = 0.f, AimPrevRel = 0.f, AimHull0 = 0.f, AimView0 = 0.f, AimHullAcc = 0.f, AimViewAcc = 0.f, AimPrevHull = 0.f, AimPrevView = 0.f;
	FString AimBad;
	void AimInject(const FKey& Axis, double Counts, float Dt);
	// 🔴 C-4H 段 2: エイムのリグの自由アングルの段・照準へ舵の芯の段
	int32 AimSub = 0, AimFlickPass = 0, AimSaved[4] = { -1, -1, -1, -1 }, AimSavedNums = -1;
	double AimInjY = 0.0;
	float AimHull0b = 0.f, AimRetRel0 = 0.f, AimRetHull = 0.f, AimRel1 = 0.f, AimSnapT = -1.f;
	float AimFlickTarget = 0.f, AimFlickOver = 0.f, AimFlickSettle = -1.f, AimFlickEst = 0.f, AimFlickV = 0.f, AimFlickBase = 0.f;
	bool AimOn[3] = { false, false, false }, AimOff[3] = { false, false, false };
	int32 AimWall0 = 0; float AimRetRate = 0.f; bool AimRetDuring = false;   // 🔴 段 2 p23: 走る段の壁・離した直後の舵の利き
	// ---- ブーストの計器のリグ（段 16）----
	void TickBoostRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0);
	float BoostT0 = 0.f, BoostT1 = 0.f, BoostT2 = 0.f, BoostMeterAtPress = 0.f;
	int32 BoostStarts0 = 0, BoostOk = 0, BoostNg = 0, BoostStartsAtPress = 0;
	bool bBoostPressDone = false;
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
	int64 RigStep0 = 0;   // 🔴 完成フェーズ 段 1: 最高速の窓の始めの刻みの番号（刻みの時間で割る）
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
	float RigRT = 0.f, RigWSlip = 0.f;                    // 段 3 の設計の半径（横すべり込み）とそのときの舵の利き
	float RigVT = 0.f, RigWT = 0.f, RigYawAcc = 0.f;      // 🔴 C-4H: 段 3・4 の狙う速さと舵の利き・段 2 の向きの変化の積み上げ
	int32 RigBoostN0 = 0; float RigBoostS0 = 0.f;         // 段 5: 経路の始めのブーストの数
	// ---- 坂の周回（段 10・C-2N-B）: 全機を loop 行の周回へ載せて xgear.CCSlopeSec 秒走らせ、stall・落下・坂の上の速さと旋回を数える ----
	void TickSlopeRig(float Dt);
	void BuildCoreLoops(TArray<FXGearCCRoute>& Out) const;   // 🔴 C-4H 段 15: コアの内部の周回（通り抜け 6 + 内部の円 4）を配置ファイルの数から作る
	TArray<FXGearCCRoute> LoopsSaved;
	bool bCoreLoopsOn = false;
	float CoreSecSaved = 180.f, CoreFloorZM = 0.f;
	void TickEdgeRig(float Dt);    // 🔴 C-2P 段 12: 外環の縁へ角度を付けて当てる（止まり方・落下 0）
	UPROPERTY() TArray<TObjectPtr<AXGearCCPawn>> SlopePawns;
	TArray<int32> SlopeLoop, SlopeSeg;
	TArray<int32> SlopeAdv, SlopeStuck;     // 進んだ区間の数（周回 = ÷ 区間数）/ 8 秒以上 区間が進まなかった回数（回っている・引っかかっている）
	TArray<float> SlopeLastAdvT;
	TArray<bool> SlopeStuckOn;
	TArray<float> SlopeDist;                // 🔴 C-2P: 周回の始めからの水平の道のり m（落とし口の降下の行に使う）
	TArray<FVector2D> SlopePrevXY;
	TArray<int32> SlopeDropSeen;
	int32 SlopeBridgeWas = -1;              // 2 回目（段 13）の前の xgear.CCBridge
	bool bSlopeBridgeArmed = false;         // 2 回目: 橋を倒す指示を出した（0.5 秒待ってから機体を置く）
	FString LastKitHide;                    // 🔴 C-2P: xgear.CCKitHide（費用の帰属の計器）
	TArray<TWeakObjectPtr<AActor>> KitHidden;
	bool bRouteArriveEnd = false;           // 🔴 C-2P: param route_arrive = end → 経路の到達 = 終点から 3m の内（無ければ前のまま = 原点から zone_r の内）
	int32 RigBridgeWas = -1, RigDrop0 = 0;  // 橋の経路（bridge_core）の前の xgear.CCBridge・降下の数
	float SlopeLogT = 0.f;
	bool LoopFollow(AXGearCCPawn* P, const FXGearCCRoute& L, int32& Seg, float LookM = -1.f);
	float RouteLookM() const;          // 経路の到達（段 5）の先読み m（新盤面 = 6m・盤面 A = 9m）   // LookM < 0 = RigLookaheadM
	// ---- 実キーの経路のリグ（段 7）----
	void TickKeyRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0);
	// ---- 框の撮影（段 8・C-2R）----
	void TickFrameRig(float Dt, AXGearCCPawn* P);
	int32 ShotPendingFrames = -1;      // 🔴 L-A: 撮影を要求した後、撮れたのを確かめるまで状態を切り替えない（-1 = 待っていない）
	int32 FrameAbIdx = 0;              // 同じランの中の A/B（xgear.CCFrameAB）: 框 1 枚につき A → B → A の何枚目か
	int32 FrameIdx = 0;
	UPROPERTY() TObjectPtr<class ACameraActor> FrameCam;
	void KeyInject(const FKey& K, bool bDown);
	int32 KeyStep = 0, KeyOk = 0, KeyNg = 0;
	float KeyT = 0.f;
	bool bKeyHeld = false;
	int32 KeyEdges[16] = { 0 };       // 確認部屋のキーの立ち上がりを数える（1 回の押下で 1 回）
	int32 KeyEdge0 = 0, KeyRole0 = 0, KeyCore0 = 0;
	int32 KeyRide0[4] = { -1, -1, -1, -1 }, KeyHand0 = 0, KeyAim0 = 0, KeySens0 = 0;   // 🔴 C-4H
	float KeyYaw0 = 0.f; int32 KeyWall0 = 0;   // 🔴 段 2 p23: 段の始めの向き・壁（自由アングルの行の証人）
	int32 KeyFL0[3] = { -1, -1, -1 }, KeyFLTog0 = 0, KeyFLRet0 = 0, KeyFLNum0 = 0;      // 🔴 C-4H 段 2: 自由アングルの設定（終わりに戻す・キーの効き目）
	FString KeyBad;
	FVector2D WalkMin = FVector2D(1e9f, 1e9f), WalkMax = FVector2D(-1e9f, -1e9f);
};
