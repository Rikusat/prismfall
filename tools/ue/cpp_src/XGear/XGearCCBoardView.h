// XGearCCBoardView — CORE CONQUEST の手元の盤面の見え（完成フェーズ 段 1 ④-2・docs/86 §2）。
//   拠点の点光・盤面の資産の出し入れ・材・結晶・樹・光・霧・カメラの柱を当てる。複製しない（bReplicates = false）= 各々の手元で当てる。
//   🔴 GameMode を読まない: 盤面の表 = UXGearCCBoard・設定 = XGearCCCfg と下の cvar・規則の真実 = AXGearCCGameState。
//   この段では生むのも呼ぶのも規則の側（自分の Tick は切ってある）= 1 フレームの中の順番を前と同じに保つ。
//   中身は規則の側のクラスから移した物（関数の本体・cvar の名前と既定と説明・ログの文はそのまま）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearCCTuning.h"
#include "XGearCCBoard.h"
#include "XGearCCBoardView.generated.h"

class APointLight;
class UStaticMeshComponent;
class UMaterialInterface;

UCLASS()
class XGEAR5_API AXGearCCBoardView : public AActor
{
	GENERATED_BODY()

public:
	AXGearCCBoardView();
	// 🔴 完成フェーズ 段 1 ④-3: GameMode の無い世界（クライアント）では自分で立って自分で回る（AXGearCCGameState::BeginPlay が生んで SetSelfDrive）
	virtual void Tick(float DeltaSeconds) override;
	void SetSelfDrive();
	bool bSelfDrive = false, bSelfInit = false;

	// ---- 規則の側が呼ぶ口（この段）。Tick の中の 5 つの区間 = 前の Tick の並びのまま（間に規則の側の処理〔自機の戻し・役割・色見本・計器・框のカメラ〕が挟まる）----
	void InitView();                      // BeginPlay: 拠点の点光（前の SpawnSiteLights の位置）
	void BeginView();                     // 初回 Tick: 控え → RefreshLooks → ApplyLightSpecs … ApplyBlockLid → 控え（前の FirstTick の位置）
	void TickViewHide(float Dt);          // xgear.CCKitHide
	void TickViewColors(float Dt);        // チーム色の候補・コアの灯・灯の量 → RefreshLooks
	void TickViewScenery(float Dt);       // 群れ・資産・サブ拠点の樹とカメラの柱
	void TickViewMats(float Dt);          // 灯の Specular・霧・L-B の描画・材・コアの縮尺・部品
	void TickViewLook(float Dt);          // 盤面の光・R2 の組・コアの灯の読み戻し・床の材

	// ---- 前の GameMode の転送の口（中身は Board / Cfg = 移した関数の本体を書き換えないため）----
	UXGearCCBoard& Brd() const;
	static FVector MapToWorld(const FVector2D& P, float ZCm = 0.f) { return UXGearCCBoard::MapToWorld(P, ZCm); }
	bool IsKitBoard() const;
	FLinearColor TeamColor(int32 Team) const;   // 相対色: 自機のチーム（XGearCCCfg::LocalTeam）= 青の候補
	float GlowMul() const;
	float HeadMul() const;
	int32 BlueCandIdx() const;
	mutable UXGearCCBoard* BoardPtr = nullptr;
	bool bFirstTickDone = false;          // BeginView が立てる（移した条件の bFirstTickDone && … をそのまま読む）
	int32 LBGenNow = -1;                  // TickViewMats が XGearLookLB::Poll() した値（TickViewLook が使う）

	// ---- 規則の側から移した宣言（元の並び・元の行のまま）----
	FLinearColor CoreColor() const;   // コアの所有の灯の色（中立 = 無彩色）
	float CoreCd() const;             // コアの所有の灯の強さ cd（xgear.CCCoreCd・既定 = CoreLightLm）
	float BaseCd() const;             // 拠点の灯の強さ cd（xgear.CCBaseCd・既定 = BaseLightLm）
	void RefreshLooks();              // チーム色の候補が変わった → 灯と機体へ配る
	void SpawnSiteLights();
	UPROPERTY() TArray<TObjectPtr<APointLight>> SiteLights;
	TArray<FString> SiteLightKinds;   // SiteLights と同じ並び（core / baseA / baseB / site）
	int32 LastBlue = -99, LastCoreOwner = -99;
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
	// 🔴 β の盤面の見えの直し（p227・xgear.CCBoardV2）: 雲海・山の影絵・渓谷・結晶の内側の光・試合の状態の配線・PV 用の水
	struct FCCGlow { FLinearColor A = FLinearColor::White, B = FLinearColor::White; int32 State = 0; bool bWobble = false;
	                 FLinearColor Mid = FLinearColor::White; int32 Site = -1; bool bANeutral = false; bool bMidSet = false; int32 TeamA = -1, TeamB = -1; };   // p253: Mid = 間の色・Site = 混ぜ具合を読む場所（−1 = 時間の正弦）   // State 0 中立 / 1 自分の側 / 2 相手 / 3 争奪
	void TickBoardV2();
	// p253（Ric 2026-11-23・docs/78 §5r = docs/83 §13.11）: 制圧中の色の揺れ = 位相を積んで混ぜ具合を材の表へ（場所 0 コア・1 / 2 サブ拠点）
	void TickGlowMix();
	int32 RingStateEff() const;
	FCCGlow SiteGlow(int32 Site, int32 OwnT, int32 CapT) const;
	float GlowPhase[3] = { 0.f, 0.f, 0.f };
	float GlowMixNow[3] = { 0.f, 0.f, 0.f };
	float GlowWrapT[3] = { 0.f, 0.f, 0.f };
	int32 GlowTbCap[3] = { -1, -1, -1 };    // 制圧している側（変わったら覚え直す）
	int32 GlowTbFrom[3] = { -1, -1, -1 };   // 制圧が始まった時の持ち主（−1 = 無制圧から）
	TWeakObjectPtr<class UMaterialParameterCollection> KitMpcW;
	void ApplyCanyon();
	void ApplyRidgeFar();   // p248: 遠い山塊を外へ・低く（xgear.CCRidgeFar）/ 🔴 β: 遠景の山を隠す（xgear.CCRidgeHide）
	TMap<TWeakObjectPtr<AActor>, FTransform> RidgeFarBase;   // 18 が置いた時の姿（切れば戻す）
	void ApplyMesaFar();    // 🔴 β（docs/80 13.20 ④）: 近い台地を外へ・大きさ（xgear.CCMesaFar）
	TMap<TWeakObjectPtr<AActor>, FTransform> MesaFarBase;    // 18 が置いた時の姿（切れば戻す）
	void ApplyPv();
	int32 CoreMarkEff() const;
	FCCGlow CoreGlow() const;
	// 🔴 tune6 段 2（docs/78 §5z-31）: コアを囲む電光の輪。CoreGlowRaw = 前の読み（持ち主・取り合いの 3 色）/ CoreGlow = 結晶へ配る物（輪が入の間は中立のまま）
	FCCGlow CoreGlowRaw() const;
	bool CoreRingOn() const;
	FLinearColor RingTeamCol(int32 Team) const;
	void RingCols(int32 Ring, FLinearColor& A, FLinearColor& Mid, FLinearColor& B, float& Site, bool& bWob) const;
	float RingNightK() const;
	void TickCoreRing();
	UPROPERTY(Transient) TMap<FString, TObjectPtr<class UMaterialInstanceDynamic>> NeonMIDs;   // 殻の類（NEON_A・NEON_B）ごとの動的な材
	TArray<TWeakObjectPtr<class ULightComponent>> CoreLightsW;   // コアの染める灯（前から在る灯）
	bool bCoreLightsRead = false;
	mutable int32 NeonHave = -1;                                // 盤面に殻の類が在るか（−1 = まだ見ていない）
	FLinearColor RingLightLast = FLinearColor(-1.f, -1.f, -1.f);
	float RingGainLast = -1.f;
	// 🔴 tune6 段 3（docs/80 §13.24）: 終盤の暗闇と地平線の稲光（XGearCCDark.h）
	void ApplyDark(float T);            // 空の流れが配った夜の値に暗闇の層を掛ける（ApplySkyFlow の最後）
	void TickDark();                    // 毎フレーム: 稲光（空の球の材・空の光の一瞬の持ち上げ・音へ渡す口）
	bool DarkClock(float& OutTau, float& OutSkyT) const;   // 稲光の時計（暗くなり始めからの実時間の秒）
	void EnsureBoltSphere();
	float DarkNow = 0.f;                // 今の暗闇の重み（0 = 掛かっていない）
	float DarkKeyBase = -1.f;           // 暗闇の中の埋めの光（真上から・色なし）の強さ（稲光の一瞬の持ち上げの基）
	int32 DarkLogKey = -1;
	int32 DarkPulseKey = -1;            // 音へ渡した最後の山（稲光の番号 × 4 + 山）
	bool bBoltLit = false, bBoltTried = false;
	double DarkRiseW = -10.0;           // 稲光の明るさを最後に上げた世界の時刻（点滅の守り = 表示の側）
	float DarkEnvShown = 0.f;           // 表示している稲光の明るさ
	float DarkFlashK = 1.f;             // 稲光の間の空の光の倍率（空の流れが配り直した回にも掛け直す = 10 Hz の瞬きを作らない）
	TWeakObjectPtr<AActor> BoltActor;   // 稲光を描く空の球
	FCCGlow SubGlow(const FVector& WorldPos) const;
	FLinearColor GlowTeam(int32 Team) const;
	void SetGlowParams(class UMaterialInstanceDynamic* MID, const FCCGlow& G, int32 PrevState, bool bTree, const FVector& HeartPos, float HeartRadM) const;
	FString LastBoardV2Key = TEXT("<init>");
	FString LastLiveKey = TEXT("<init>");
	bool bLiveOnlyPass = false;   // p244: 試合の状態だけが変わった回 = 状態を読む類だけ回す
	int32 NLivePass = 0;
	TArray<TWeakObjectPtr<AActor>> PvActors;
	TMap<TObjectPtr<UStaticMeshComponent>, TObjectPtr<UMaterialInterface>> LBMistBuiltMat;
	UPROPERTY(Transient) TArray<TObjectPtr<class UMaterialInstanceDynamic>> PvMIDs;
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
	// 🔴 夜（Ric 2026-11-26・docs/80 §13.21）: 夕暮れ（基の値 = ApplyKitLook・TickBoardV2 が配った値）の上に、夜の係数で掛ける。基が配り直されたら掛け直す（bNightDirty）
	void TickNight();                    // 毎フレーム（TickViewLook の最後）: 夜の係数を試合の時計から読み、変わった分だけ配る
	void ApplyNight(float N);
	void CaptureNightBase();             // ApplyKitLook の最後 = 部品が基の値を持っている瞬間に読む
	float NightWant(float* OutTStd = nullptr) const;
	float NightApplied = 0.f;
	bool bNightDirty = true, bNightBase = false, bNightOwnedRead = false;
	int32 NightLogStep = -99, NightLastKitAsset = -999;
	FString LastNightCvarKey;
	float NBSunLux = 0.f, NBSkyInt = 0.f, NBMie = 0.f, NBEV = 0.f, NBEmisK = 1.f, NBStarK = 1.f;
	FLinearColor NBSunCol = FLinearColor::White, NBSkyCol = FLinearColor::White, NBFogIn = FLinearColor::Black, NBFogDir = FLinearColor::Black, NBSkyLum = FLinearColor::White;
	FLinearColor NBDisk = FLinearColor::White, NBGemSunCol = FLinearColor::White, NBGemPar2 = FLinearColor::White, NBCSeaLit = FLinearColor::White, NBCSeaShade = FLinearColor::White;
	bool bNBCSea = false;
	FLinearColor NBSkyColBuilt = FLinearColor::White;   // 空の光の建てた色（朝の 1 組を切ったときに戻す先・docs/83 §13.17）
	// 🔴 空の流れ（Ric 2026-11-27・docs/80 §13.23・docs/83 §13.18）: 朝 → 昼 → 夕焼け → 夜。昼 = 上の基の値（NB*）・朝と夕焼け = 基への上書き・夜 = 基 × 夜の係数。
	//    流れている間は ApplyNight の代わりに ApplySkyFlow が配る。切る（xgear.CCSkyFlow 0・xgear.CCNightT ≥ 0・xgear.CCMorning 1・試合の外）= 前の仕組みのまま
	bool SkyFlowWant(float& OutT) const;     // 流すか + 流れの時刻（8:00 の試合の秒）
	void ApplySkyFlow(float T);
	bool bSkyFlowWas = false;
	float SkyApplied = -999.f;
	float SkySunElApplied = -999.f;      // 最後に部品へ配った太陽の仰角（刻みで配る = 毎フレーム回すと影の作り直しで GPU +1.65 ms）
	int32 SkyLastKey = 0, SkyLogStep = -99;
	FRotator NBSunRot = FRotator::ZeroRotator;
	float NBFogDensity = 0.f, NBSkyK = 1.f, NBCirrus = 1.f;
	FLinearColor NBCSeaA = FLinearColor::White;
	// 空に貼る軽い雲（docs/83 §13.18）: 実行時に置く空の球（半径 29.5 km・当たり無し・材 M_CC_SkyCloud）。資産が無ければ置かない（代わりを置かない）
	void EnsureSkyCloud();
	void SetSkyCloud(float Amount, const FLinearColor& LitScene, const FLinearColor& ShadeScene);   // 量 0 = 球を隠す
	TWeakObjectPtr<AActor> SkyCloudActor;
	bool bSkyCloudTried = false;
	float SkyCloudAmt = -1.f;
	TMap<TObjectPtr<class ULightComponent>, float> NightLampBuilt;   // 段 2: ランタンの点の光の建てた強さ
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
	FString LastKitHide;                    // 🔴 C-2P: xgear.CCKitHide（費用の帰属の計器）
	TArray<TWeakObjectPtr<AActor>> KitHidden;
};

// 規則の側（確認部屋のキー・計器・框のリグ）がまだ読み書きする見えの cvar の変数（定義 = XGearCCBoardView.cpp）
extern int32 GXGearCCCoreOwner;
extern int32 GXGearCCScenery;
extern int32 GXGearCCKitAsset;
