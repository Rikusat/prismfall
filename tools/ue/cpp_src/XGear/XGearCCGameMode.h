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
#include "XGearCCBoard.h"         // 🔴 完成フェーズ 段 1 ④-1: 盤面の表（FXGearCCSite など）は UXGearCCBoard
#include "XGearCCGameMode.generated.h"

class AXGearCCPawn;
class APointLight;
class AXGearShell;
class AXGearCCBoardView;
class UStaticMeshComponent;
class UMaterialInterface;

UENUM()
enum class EXGearCCCore : uint8 { Neutral, CapturingA, CapturingB, OwnedA, OwnedB, Contested };

UCLASS()
class XGEAR5_API AXGearCCGameMode : public AXGearGameMode
{
	GENERATED_BODY()

public:
	AXGearCCGameMode();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;   // 🔴 2026-11-25（監査役の弱い所 ②）: 撮るリグの途中で終わったら控えた cvar と時間を戻す
	virtual FString PerfSectionName() const override { return TEXT("cc"); }
	void VfxDo(const FString& What);   // docs/93 P1: 撮るリグ（xgear.CCVfxDo）= 製品の道で倒す・撃つ
	static AXGearCCGameMode* Get(const UWorld* W);

	// ════ 真実源（書くのはこのクラスだけ）════
	EXGearCCCore CoreState = EXGearCCCore::Neutral;
	float CaptureGauge = 0.f;         // 0..1（C-3）
	int32 Score[2] = { 0, 0 };        // C-3
	int32 PlayerTeam = 0;             // 自機のチーム（0 = A）。色 = 実際のチームの色（青のチームは GameState::BlueTeam・docs/100 §7.1）/ 口 xgear.CCTeamColorAbs 0 = 相対色（自分のチーム = 青）
	FLinearColor TeamColor(int32 Team) const;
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
	FString GearKeyForRole(int32 RoleIdx, bool* bOutSubstitute = nullptr);   // 転送 = UXGearCCBoard::GearKeyForRole
	static bool IdleFwdOn();

	// ════ 盤面の配置 = 🔴 完成フェーズ 段 1 ④-1: UXGearCCBoard（世界の部品・サーバーにもクライアントにも在る）へ移した。ここは読む口と転送だけ ════
	UXGearCCBoard& Brd() const;
	static FVector MapToWorld(const FVector2D& P, float ZCm = 0.f) { return UXGearCCBoard::MapToWorld(P, ZCm); }
	static FVector2D WorldToMap(const FVector& W) { return UXGearCCBoard::WorldToMap(W); }
	static float MapYawToWorld(float YawDeg) { return UXGearCCBoard::MapYawToWorld(YawDeg); }

	AXGearCCPawn* PlayerPawn() const;
	bool IsKitBoard() const;          // 新盤面（param builder kit）= L-A（docs/80）を掛ける盤面。盤面 A には掛けない

protected:
	virtual void OnSmokeEnd() override;
	virtual void LogRuleVerification(float SmokeSec) override;   // PRISMFALL の規則の検証行は CC では出さない

private:
	void FirstTick();
	void SpawnDummies();
	void TickPracticeKeys(float Dt);
	// 🔴 HUD4 段 D（docs/94 §2.18）: 作戦会議（入力・時計・ロール・出撃）と実キーのリグ（xgear.CCMeetRig 1）
	void TickMeet(float Dt, int32 Click);
	void MeetTakeRole(int32 R, const TCHAR* Why);
	void MeetSyncMembers(float NowR);
	void TickMeetRig(float Dt);
	float MeetRigT = 0.f;
	int32 MeetRigStep = 0, MeetRigMoveI = -1;
	void TickStoreRig(float Dt);   // 🔴 HUD4 段 B: ストアのガワを実キーの経路で通す（xgear.CCStoreRig 1）
	float StoreRigT = -1.f, StoreRigLive = 0.f, StoreRigHeldUntil = -1.f;
	float StoreRigDeadAt = -1.f;   // 🔴 HUD4 段 C: xgear.CCStoreRig 2 = 自機が倒れた時刻（HUD4 が出てからの秒）
	int32 StoreRigKillN = 0;       // killme を試した回数
	int32 StoreRigStep = 0, StoreRigFire = 0, StoreRigAlt = 0, StoreRigOpenFrames = 0;
	FKey StoreRigHeld;
	// 🔴 段 6: CORE CONQUEST の導線（docs/89 §5・§8）= キーを読む・ロールを当てる（味方の bot が譲る）・試合を始める・リザルト
	void TickFlow(float Dt);
	// 🔴 段 6 ②: ロールの依頼（人どうしは被らない・人が優先 = bot が譲る）。🔴 RI1 段 5b A-7: 試合中の依頼は倒れていても退ける（前 = 試合中は倒れている間だけ）
	void TickRoleRequests();
	int32 RoleReqClosedN = 0;   // 🔴 RI1 段 5b A-7: 計器 = 試合中の人のロールの依頼を退けた回数
	// 🔴 監査 段 6 b C-1: 名前はログインの中で決める（PC の名前を全員へ配らない）・試合中の改名は退ける
	virtual FString InitNewPlayer(APlayerController* NewPlayerController, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal = TEXT("")) override;
	virtual void ChangeName(AController* Controller, const FString& NewName, bool bNameChange) override;
	bool bHudShotDone = false;   // xgear.CCHudShot
	int32 RoleSwapStep = 0;      // xgear.CCRoleSwapTest（docs/78 §5l-1）
	bool bJoinNoFree = false;    // 監査 段 6 c C-2
	bool bHitMoveInit = false;   // xgear.CCHitMoveTest（監査 段 6 c C-1）
	uint8 HitMoveSerial = 0;
	float HitMoveUntil = -1.f;
	float RoleSwapR0 = 0.f;
	int32 JoinSerial = 0;   // 入ってきた人の名札の番号（PLAYER n）
public:
	void RigRdmCmd(const TCHAR* Verb, const TArray<FString>& Args);   // 🔴 RI1 段 4: 試しの命令（xgear.CCRdmHash・CCRdmGive = 開発の版だけ働く）
	bool AssignRole(class AXGearCCPawn* P, int32 R, const TCHAR* Why, bool bForce);   // ロールの口（人の依頼・bot の乗り換え = 段 5 が同じ口を通す）
private:
	void StartFlowMatch(int32 R);
	void LeaveFlowToTitle(const TCHAR* Why);
	float FlowT = 0.f;
	float FlowRigUpAt = -1.f;
	FKey FlowRigKey;
	bool bFlowRigRoleDone = false, bFlowRigResultDone = false;
	bool bFlowRigReadyDone = false;   // 🔴 HUD4 段 D: 導線の台本 = 作戦会議の札のクリックの後に Space（準備完了）
	int32 FlowRigBotStep = 0;   // docs/93 P0-3: 台本（xgear.CCFlowRigBot）= bot の強さのキーを押した数
	bool bFlowRigFire = false, bFlowRigFireUp = false, bFlowRigQ = false;   // 台本: 試合の中の左クリックと Q
	bool bFlowRigTab = false, bFlowRigTabUp = false;   // 台本: 試合の中の Tab（得点表 = §5k-3）
	int32 FlowShotMask = 0;           // 台本の枚（1 ロール選択・2 秒読み・4 試合・8 リザルト・16 Tab・32 タイトル・64 試合の用意・128 設定）
	void FlowShot(const TCHAR* Name);
	// 🔴 Ric 2026-11-24（指示 9）: CORE CONQUEST の入口 = タイトル → 試合の用意 → ロール選択（xgear.CCFront 1）
	bool bFlowRigTitleDone = false, bFlowRigSetupDone = false, bFlowRigSetDone = false, bFlowRigSetClick = false, bFlowRigSetEsc = false;
	void GoFlowStage(int32 Stage, const TCHAR* Why);   // 段を替える（台本の押したままのキーを離し・段の時計を 0 へ）
	void ReloadCC(bool bPractice, const TCHAR* Why);   // 今の CC のマップを読み直す（到着 = タイトル / 確認部屋）
	double FrontMsAcc = 0.0; int32 FrontMsN = 0; bool bFrontMsLogged = false;   // タイトルの間の重さ（1 回だけ記録）
	float PracRigT = 0.f, PracRigEscAt = -1.f;   // 2026-11-24: 台本の寄り道（確認部屋で Esc を押すまでの時計・押した時刻）
	void SetColorRow(bool bOn);
	void TickRig(float Dt);
	void RigGrid();
	void LogBoot();
	bool bFirstTickDone = false;
	bool bGearSumLogged = false;
	void LogGearSum(const TCHAR* When);
	UPROPERTY() TObjectPtr<AXGearShell> ShellActor;
	UPROPERTY() TObjectPtr<class UXGearCCRules> Rules;   // 🔴 完成フェーズ 段 3: 規則（xgear.CCMatch 1 のときだけ動く）
	UPROPERTY() TObjectPtr<class UXGearCCBots> Bots;     // 🔴 完成フェーズ 段 5: bot を回す役（xgear.CCBots・導線の試合）
	int32 ShotEveryN = 0;                                // xgear.CCShotEvery（批評役に渡す枚）
	// 🔴 段 6 b: 同じ瞬間を 3 つの見えで撮る（xgear.CCShotPair）・出来事の枚（xgear.CCShotEvent）
	int32 ShotStep = 0, ShotMask = 0, ShotEvN[6] = { 0, 0, 0, 0, 0, 0 }, ShotPrevCv[6] = { 1, 1, 1, 1, 1, 1 }, ShotPrevFields = 0;
	float ShotPrevFire = -1.f;
	FString ShotName, ShotEvName;
	// 🔴 2026-11-25（監査役 2026-11-25 の弱い所 3 つ）: ① 口の番号は始めに覚える ② 戻す値は GameMode の持ち物 + EndPlay で戻す ③ 戻すときに優先度を上げたまま残さない
	int32 ShotMode = 0;                   // 始めた時の xgear.CCShotPair（途中で cvar を変えても別の枝へ落ちない）
	int32 ShotMenuDone = 0;               // xgear.CCShotMenus: 撮った画面（ビット）
	TArray<FString> ShotSavedName, ShotSavedVal;
	TArray<uint32> ShotSavedBy;           // 控えた時の優先度（ECVF_SetBy の値）
	float ShotPrevDil = 1.f;
	bool bShotFrozen = false;
	bool bShotRigNetWarned = false;     // 網の形で撮る口を退けた記録を 1 回だけ
	void ShotApply(const FString& Kv);     // "名前=値;名前=値" を置く（前の値と優先度を控える）
	void ShotRestore();                    // 控えた値へ戻す（元が Console より下 = Console の層を外す = Unset）
	float ShotEndT = 0.f, ShotLastEvT = -99.f, ShotEvDue = -1.f, ShotPrevKill = 0.f;
	uint8 ShotPrevSerial = 0; uint16 ShotPrevStatus = 0;   // 🔴 RI1 段 2: 旗は uint16
	bool bShotPrevDead = false, bShotEvInit = false;
	UPROPERTY() TObjectPtr<AXGearCCBoardView> View;   // 🔴 完成フェーズ 段 1 ④-2: 盤面の見えの適用（この段では GameMode が生んで呼ぶ）
	void PushStateToGameState();      // 規則の真実源 → AXGearCCGameState（View->TickView* の直前）
	UPROPERTY() TArray<TObjectPtr<AXGearCCPawn>> Dummies;
	UPROPERTY() TArray<TObjectPtr<AActor>> ColorRowActors;
	mutable UXGearCCBoard* BoardPtr = nullptr;   // Brd() が最初に引いた世界の盤面の表（持ち主は世界 = 写しではない）
	int32 LastScript = 0;      // 🔴 完成フェーズ 段 1: xgear.CCScript（台本）を最後に見た値
	float LastTimeK = 1.f;     // xgear.CCTimeK（時間の倍率）を最後に配った値
	int32 LastRole = -99;   // 🔴 ④-2: LastBlue・LastCoreOwner は AXGearCCBoardView
	int32 LastSight = 0;                // C-2N-D: xgear.CCSight（射線の検算 = 値が変わるたびに 1 回）
	int32 LastShade = 0;                // 🔴 C-2P: xgear.CCShade（光の公平の計器 = 値が変わるたびに 1 回）
	void ProbeShade();
	bool bFrameExtraAdded = false;      // C-2N-D: xgear.CCFrameExtra を Frames へ足した（1 回だけ）
	void ProbeSight();
	void ProbeWall();                   // 🔴 C-2N-G: 腰壁の検算 = 壁の面に当たる線（床 +0.5m）は止まり、壁の上（床 +1.5m）を越える線は通る（箱ごと）
	TSet<int32> SightDone;              // C-2N-G: xgear.CCSight の値ごとに 1 回だけ（框の A/B の往復で繰り返さない）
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
	FVector2D HatchEscDir = FVector2D::ZeroVector; float HatchEscFreeM = 0.f;   // 🔴 tune9 段 2: 型 1 の着地の後に抜ける向き（いちばん開いた向き・地図）・その向きの空き m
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
};
