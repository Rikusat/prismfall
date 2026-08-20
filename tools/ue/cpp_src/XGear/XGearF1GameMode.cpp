#include "XGearF1GameMode.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "XGearBotBrain.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/SkyLightComponent.h"
#include "Engine/PointLight.h"   // v29 執行閃光
#include "Materials/MaterialInstanceConstant.h"   // v29 開扉: 実 MI からテクスチャを読む
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/PointLight.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Engine/Texture.h"
#include "Engine/StaticMeshActor.h"
#include "Materials/MaterialInterface.h"
#include "XGearMine.h"
#include "XGearOrb.h"
#include "XGearParasite.h"
#include "XGearMob.h"
#include "XGearTendril.h"
#include "XGearWarden.h"

using namespace XGearTuning;

// 不具合14 の検証治具: >0 = セッション t 秒で「プレイヤーを管轄 Guardian の懐へホールド →
// DebugForceAttack」を1回発火。windup→叩きつけ→執行（B-3）を決定論的にフレームへ収め、
// xgear.ShotSec のスクリーンショットで CC が演出の視認性を実見する。実プレイでは使わない。
// v27 §4.1b-5: 一定間隔で最寄り Guardian に強制攻撃（HoldAt なし = **脱出可能な**予告を量産して較正）
static float GXGearForceAttackLoop = 0.f;
static FAutoConsoleVariableRef CVarXGearForceAttackLoop(
	TEXT("xgear.ForceAttackLoop"), GXGearForceAttackLoop,
	TEXT("v27 較正リグ: この秒間隔で最寄り Guardian が player に強制攻撃（0=無効）"), ECVF_Cheat);
static float GXGearForceAttackSec = 0.f;
static FAutoConsoleVariableRef CVarXGearForceAttackSec(
	TEXT("xgear.ForceAttackSec"), GXGearForceAttackSec,
	TEXT(">0 = at session t, hold player near a territorial guardian and force its attack (lookdev rig)"));

// lookdev 汎用ホールド: "実秒;x_m;y_m;yaw_deg;hold秒" — 指定地点へテレポートして向きを固定
//（RING_ARCH 等の配置検品を無人スクショで行うための治具。実プレイでは使わない）
// v12: 照明の実機ノブ（Ric が「明るすぎる/暗すぎる」を数値で言えるように）
//   🔴 追加裁定（2026-08-17）で太陽の向きを是正した。以後の明るさ調整はこの 3 ノブで行う。
static float GXGearSunPitch = -999.f;
static FAutoConsoleVariableRef CVarXGearSunPitch(
	TEXT("xgear.SunPitch"), GXGearSunPitch,
	TEXT("v12 太陽の俯角[deg]（負 = 上から差す。-999 = レベル既定のまま）"), ECVF_Default);
static float GXGearSunLux = -1.f;
static FAutoConsoleVariableRef CVarXGearSunLux(
	TEXT("xgear.SunLux"), GXGearSunLux,
	TEXT("v12 太陽の強度（負 = レベル既定のまま / 0 = 消灯）"), ECVF_Default);
static float GXGearSkyLight = -1.f;
static FAutoConsoleVariableRef CVarXGearSkyLight(
	TEXT("xgear.SkyLight"), GXGearSkyLight,
	TEXT("v12 スカイライト強度（負 = レベル既定のまま / 0 = 環境光なし）"), ECVF_Default);
static float GXGearExposureEV = -999.f;
static FAutoConsoleVariableRef CVarXGearExposureEV(
	TEXT("xgear.ExposureEV"), GXGearExposureEV,
	TEXT("v12 手動露出の EV バイアス（-999 = レベル既定のまま。小さい = 暗い）"), ECVF_Default);

// v11.2: ボリュメトリックフォグ濃度の実機ノブ（光条の見え方 = 闇の深さと対）
static float GXGearVolFog = -1.f;
static FAutoConsoleVariableRef CVarXGearVolFog(
	TEXT("xgear.VolFog"), GXGearVolFog,
	TEXT("v11.2 ボリュメトリックフォグの extinction scale（負 = レベル既定のまま / 0 = 光条なし）"),
	ECVF_Default);

// v11.2: 走行モーション（run）の再生証明用。自機を Guardian の**正面 45m** に置いて固定する。
// 前方は即 aggro なので Guardian が **10m/s で正面から走って寄ってくる = 画面内に居続ける**。
// v13: 寄生の**移転**を決定論的に起こす治具（付着 → 接触 → 移転 の連鎖を無人で証明する）
static float GXGearUpsetTest = 0.f;
static FAutoConsoleVariableRef CVarXGearUpsetTest(
	TEXT("xgear.UpsetTest"), GXGearUpsetTest,
	TEXT("v14 下剋上リグ: この秒数で最寄りの徘徊機体に大量スコアを与え、自機を隣接させて衝突させる"),
	ECVF_Default);
static float GXGearBlackoutTest = 0.f;
static FAutoConsoleVariableRef CVarXGearBlackoutTest(
	TEXT("xgear.BlackoutTest"), GXGearBlackoutTest,
	TEXT("v14 停電リグ: この秒数で停電を即時発火する（8 分待たずに検証するため / 0 = 無効）"),
	ECVF_Default);
static float GXGearParaTest = 0.f;
static FAutoConsoleVariableRef CVarXGearParaTest(
	TEXT("xgear.ParaTest"), GXGearParaTest,
	TEXT("v13 寄生移転リグ: この秒数で自機に寄生を付け、最寄りの徘徊機体の直前へ置く（0 = 無効）"),
	ECVF_Default);

static float GXGearChaseTest = 0.f;
static FAutoConsoleVariableRef CVarXGearChaseTest(
	TEXT("xgear.ChaseTest"), GXGearChaseTest,
	TEXT("v11.2 走行検証リグ: この秒数で自機を Guardian の正面 45m へ置いて固定（0 = 無効）"),
	ECVF_Default);

static float GXGearRearTest = 0.f;
static FAutoConsoleVariableRef CVarXGearRearTest(
	TEXT("xgear.RearTest"), GXGearRearTest,
	TEXT("v11.2 背後接近リグ: この秒数で自機を Guardian の**真後ろ 12m**へ置いて固定する"
	     "（背後知覚 → 振り返り → 感知 の順をログで証明する治具。0 = 無効）"),
	ECVF_Default);

static FString GXGearHoldAt;
static FAutoConsoleVariableRef CVarXGearHoldAt(
	TEXT("xgear.HoldAt"), GXGearHoldAt,
	TEXT("lookdev rig: 'realSec;x_m;y_m;yawDeg;holdSec' teleport+face for placement screenshots"));

// v9.1 検収リグ: >0 = N 回連続で強制執行→リスポーンを繰り返す（不具合18/19 の無人検収。
// [SPAWN] snap ログ ×N と各機体のスクショ（xgear.ShotSec 併用）で 10/10 地上・水平を機械判定）
static int32 GXGearRespawnTest = 0;
static FAutoConsoleVariableRef CVarXGearRespawnTest(
	TEXT("xgear.RespawnTest"), GXGearRespawnTest,
	TEXT(">0 = kill+respawn the player N times (spawn-Z / mesh-tilt acceptance rig)"));

// F-2: スポーンリング半径（m）。F-1=90（中立リング）/ F-2 サーキット=リング道上（ready が設定）
static float GXGearSpawnRingM = 90.f;
static FAutoConsoleVariableRef CVarXGearSpawnRingM(
	TEXT("xgear.SpawnRingM"), GXGearSpawnRingM,
	TEXT("spawn ring radius in meters (F-1 neutral ring 90 / F-2 circuit road radius)"));

extern int32 GXGearNaNResetCount;
extern int32 GXGearHndBurstCount;
extern int32 GXGearHndDashCount;
extern int32 GXGearHndBounceCount;
extern float GXGearHndGrindSec;

AXGearF1GameMode* AXGearF1GameMode::Get(UWorld* World)
{
	return World ? Cast<AXGearF1GameMode>(World->GetAuthGameMode()) : nullptr;
}

// 🔴 v17 検収リグ: 機体を固定する（-1 = 従来どおり spawn ごとに巡回）。
//    見た目の版間比較（xgear_visual_regress.py）は主要光源が同じでないと成立しない。
int32 GXGearPinGearKey = -1;
static FAutoConsoleVariableRef CVarXGearPinGearKey(
	TEXT("xgear.PinGearKey"), GXGearPinGearKey,
	TEXT("rig only: >=0 pins the player gear to Roster[n] (visual regression needs a fixed light source), -1 = rotate"));

// v18 タスク4: 扉 案D の技術検証リグ（>0 の秒に 1 度だけプロキシ 2 枚を出す）
// v18 検証リグ: 王を早く始める / 触手を濃くする（**実プレイの既定は不変**）。
//    8 分待たずに検証でき、通路保証 8m を**限界まで追い込める**ようにするため。
static float GXGearKingTestSec = 0.f;   // >0 = この秒から王を始める（触手/視線）
static float GXGearKingDensity = 1.f;   // 触手の目標本数の倍率
static FAutoConsoleVariableRef CVarXGearKingTestSec(
	TEXT("xgear.KingTestSec"), GXGearKingTestSec,
	TEXT("rig only: start the King at this session second (0 = design value)"));
static FAutoConsoleVariableRef CVarXGearKingDensity(
	TEXT("xgear.KingDensity"), GXGearKingDensity,
	TEXT("rig only: multiply the tendril target count (stress the 8m lane guarantee)"));

// v25: 注視の yaw 補正。受領テクスチャは**単一の虹彩ではなく眼が多数散る**意匠と判明したため
//    正面の概念が無い（掃引 0/180 で見え方が変わらないことを実測）。既定 0 = 補正なし。
static float GXGearEyeYawFix = 0.f;
static FAutoConsoleVariableRef CVarXGearEyeYawFix(
	TEXT("xgear.EyeYawFix"), GXGearEyeYawFix,
	TEXT("目の注視 yaw 補正（度）。受領アセットの虹彩軸に合わせる。既定 180"));

// v25: 目の灯の強さ倍率（露出で虹彩が飛んでいないかの切り分け用）。既定 1.0
static float GXGearEyeLitMul = 1.f;
static FAutoConsoleVariableRef CVarXGearEyeLitMul(
	TEXT("xgear.EyeLitMul"), GXGearEyeLitMul,
	TEXT("目の灯の倍率（1.0 = 設計値）。虹彩が白飛びしていないかの切り分け"));

// ---- v30 不具合32: 重い要素の個別 OFF（二分探索の計測スイッチ + Ric 応急用 / F2 コンソール）----
// 🔴 全て既定 ON（1）= 出荷の見た目は不変。0 は「切り分け」と「修正版が出るまでの応急」の両用。
static int32 GXGearExecFlash = 1;
static FAutoConsoleVariableRef CVarXGearExecFlash(
	TEXT("xgear.ExecFlash"), GXGearExecFlash,
	TEXT("v30: 1=執行の閃光+白柱（既定）/ 0=OFF（応急。オーブのドロップ・スコアは不変）"));
static int32 GXGearKingGateFx = 1;
static FAutoConsoleVariableRef CVarXGearKingGateFx(
	TEXT("xgear.KingGateFx"), GXGearKingGateFx,
	TEXT("v30: 1=天の扉+目+灯（既定）/ 0=OFF（未出現なら出さない・出現済みは隠す。1 に戻せば再表示）"));
static int32 GXGearKingPillars = 1;
static FAutoConsoleVariableRef CVarXGearKingPillars(
	TEXT("xgear.KingPillars"), GXGearKingPillars,
	TEXT("v30: 1=王の柱（既定）/ 0=新規生成を停止（既存は寿命 <=12s で退去）"));
static int32 GXGearKingPulse = 1;
static FAutoConsoleVariableRef CVarXGearKingPulse(
	TEXT("xgear.KingPulse"), GXGearKingPulse,
	TEXT("v30: 1=管轄光の脈動+半径拡大（既定）/ 0=OFF（基準の強度・半径 24m へ戻す）"));

static float GXGearGateTest = 0.f;
static FAutoConsoleVariableRef CVarXGearGateTest(
	TEXT("xgear.GateTest"), GXGearGateTest,
	TEXT("rig only: spawn the two masked-half proxies at this session second (0 = off)"));

FString AXGearF1GameMode::NextGearKey()
{
	// v9.2: 新機体 GM_PRISM_01（【暫定裁定】発光設計の基準機）を先頭に。既存 6 機は後続維持
	static const TCHAR* Roster[] = {TEXT("GM_PRISM_01"),
	                                TEXT("GM_EVO_01"), TEXT("GM_EVO_R01"), TEXT("GM_EVO_02"),
	                                TEXT("GM_EVO_R02"), TEXT("GM_EVO_03"), TEXT("GM_EVO_R03")};
	// 🔴 v17: 検収リグ用に**機体を固定できる**ようにする（xgear.PinGearKey / 既定 -1 = 従来の巡回）。
	//    理由（実測 2026-08-19）: `xgear_visual_regress.py` は同一構図の版間比較で退行を見る道具だが、
	//    機体が spawn ごとに変わると**主要光源の色と強さが変わる**ため、基準と現在で
	//    平均輝度が 0.37 倍になり **🔴 が出続ける = 偽陽性**になっていた（基準は橙機、比較時は青白機）。
	//    CLAUDE.md §6「落ち続ける検査を放置すると検査全体が信用されなくなる」に該当するので、
	//    **検査が成立する条件（機体固定）を作れるようにする**。実プレイの既定挙動は変えない。
	extern int32 GXGearPinGearKey;
	if (GXGearPinGearKey >= 0)
	{
		return Roster[GXGearPinGearKey % UE_ARRAY_COUNT(Roster)];
	}
	const FString K = Roster[RosterIdx % UE_ARRAY_COUNT(Roster)];
	++RosterIdx;
	return K;
}

FVector AXGearF1GameMode::PickSpawnPoint()
{
	// v9.2 不具合18-2: 中立リング r=90 の候補 12 方位から「デッキ面ヒット + 周囲 4 点もデッキ」
	//（= 大型オブジェクト非干渉・平場）を満たす最初の点を選ぶ。全滅時は南 (0,-90)
	static const float Az[12] = {270, 300, 240, 330, 210, 0, 180, 30, 150, 60, 120, 90};
	FCollisionQueryParams P(SCENE_QUERY_STAT(F1SpawnPick), false);
	auto DeckZ = [&](float Xcm, float Ycm, float* OutZ) -> bool
	{
		FCollisionQueryParams Q = P;
		const FVector From(Xcm, Ycm, SpawnGroundTraceM * M2CM);
		const FVector To = From - FVector(0, 0, 2.f * SpawnGroundTraceM * M2CM);
		for (int32 It = 0; It < 6; ++It)
		{
			FHitResult Hit;
			if (!GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Q))
			{
				return false;
			}
			AActor* HA = Hit.GetActor();
			if (HA && HA->ActorHasTag(FName(TEXT("XG_DECK"))))
			{
				*OutZ = Hit.ImpactPoint.Z;
				return true;
			}
			if (!HA)
			{
				return false;
			}
			Q.AddIgnoredActor(HA);
		}
		return false;
	};
	const float RingM = FMath::Max(10.f, GXGearSpawnRingM);
	for (float A : Az)
	{
		const float X = RingM * FMath::Cos(FMath::DegreesToRadians(A)) * M2CM;
		const float Y = RingM * FMath::Sin(FMath::DegreesToRadians(A)) * M2CM;
		float Z = 0.f;
		bool bOK = DeckZ(X, Y, &Z);
		for (int32 k = 0; bOK && k < 4; ++k)   // 周囲 ±4m の 4 点もデッキ = 平場・非干渉
		{
			const float Ox = (k % 2 ? 4.f : -4.f) * M2CM * (k < 2 ? 1.f : 0.f);
			const float Oy = (k % 2 ? 4.f : -4.f) * M2CM * (k >= 2 ? 1.f : 0.f);
			float Z2 = 0.f;
			bOK = DeckZ(X + Ox, Y + Oy, &Z2) && FMath::Abs(Z2 - Z) < 250.f;
		}
		if (bOK)
		{
			UE_LOG(LogTemp, Log, TEXT("[SPAWN] リング候補採用 方位 %.0f°（r=%.0fm / デッキ+平場）"),
			       A, RingM);
			return FVector(X, Y, Z + 200.f);
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("[SPAWN] リング候補全滅 → 南 (0,-%.0f) フォールバック"), RingM);
	return FVector(0.f, -RingM * M2CM, 500.f);
}

APawn* AXGearF1GameMode::SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer,
                                                                    const FTransform& SpawnTransform)
{
	// v9.2: PlayerStart の位置に依存せず、非干渉スポーンリングから開始
	FTransform T = SpawnTransform;
	T.SetLocation(PickSpawnPoint());
	APawn* P = Super::SpawnDefaultPawnAtTransform_Implementation(NewPlayer, T);
	if (AXGearPawn* G = Cast<AXGearPawn>(P))
	{
		G->ApplyGearScale(V9GearScale);        // 【V9-3】×1.5（判定も比例）
		G->GearModelKey = NextGearKey();       // ロースター初号機（SetupVisualV8 が適用）
		UE_LOG(LogTemp, Log, TEXT("[V9] player spawn scale=%.2f model=%s"),
		       V9GearScale, *G->GearModelKey);
	}
	return P;
}

float AXGearF1GameMode::SessionLimitSec() const
{
	// v12（docs/26 §7a Q2）: 8 分 = 収集 4:00 / 圧縮 2:00 / 収束 2:00。すべて CFG
	return SES_TotalSec;
}

void AXGearF1GameMode::BeginPlay()
{
	Super::BeginPlay();   // VS の ACTIVE バナー + 追尾機 0 体（ChaserCount override）

	UE_LOG(LogTemp, Warning, TEXT("=== XGearF1GameMode ACTIVE === roamBots=%d session=%.0fs（v7.1: 終了画面あり / F-1 計測系）"),
	       F1RoamBotCount, F1SessionSec);

	// （v9.2: 床サイリウムは撤去 — 発光は機体側へ = 機体ライト方針・docs/16）

	// ソロモード機体（暫定解釈 = フィールド生息の AI 機体群 / docs 矛盾時は [F]揺らぎ 報告済み）
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	for (int32 i = 0; i < F1RoamBotCount; ++i)
	{
		const float Ang = 2.f * PI * i / FMath::Max(1, F1RoamBotCount) + 0.5f;
		const FVector Loc = FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.f)
			* F1RoamRadiusM * 0.6f * M2CM + FVector(0.f, 0.f, 150.f);
		AXGearPawn* Bot = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(), Loc,
		                                                     FRotator::ZeroRotator, SP);
		if (!Bot)
		{
			continue;
		}
		Bot->bCanPickup = true;        // COLLECT の実体（docs/19 §7）— VSlice 追尾機は false のまま
		Bot->ApplyGearScale(V9GearScale);   // v9: 敵機体も ×1.5（動画の同型シルエット）
		UXGearBotBrain* Brain = NewObject<UXGearBotBrain>(Bot, TEXT("RoamBrain"));
		Brain->bChasePlayer = false;   // 追尾圧は Guardian の役割（HUNT は §7 の条件付き接近のみ）
		// v7.0: docs/19 §7 エージェント化（COLLECT/HUNT/FLEE + 性格 2猛/2中/2臆病）
		Brain->bAgentMode = true;
		Brain->Aggression = AgentPersona[i % 6][0];
		Brain->Greed = AgentPersona[i % 6][1];
		Brain->Caution = AgentPersona[i % 6][2];
		Brain->RegisterComponent();
		Brain->InitBot(i, 4242, FVector::ZeroVector, F1RoamRadiusM);
		UE_LOG(LogTemp, Log, TEXT("[MOB] agent#%d persona 猛=%.2f 欲=%.2f 臆=%.2f"),
		       i, Brain->Aggression, Brain->Greed, Brain->Caution);
	}
}

FString AXGearF1GameMode::CurrentZone() const
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* P = PC ? PC->GetPawn() : nullptr;
	if (!P)
	{
		return TEXT("N");
	}
	static const TCHAR* Names[] = {TEXT("A"), TEXT("B"), TEXT("C")};
	const float Angles[] = {90.f, 210.f, 330.f};   // XGearTuning F1 節 / f1_slots.py と同値
	// 不具合30 の横展開: 本数を**配列から算出**する（ゾーンを足しても壊れない）
	static_assert(UE_ARRAY_COUNT(Names) == UE_ARRAY_COUNT(Angles), "ゾーン名と角度の本数が一致しない");
	for (int32 i = 0; i < UE_ARRAY_COUNT(Names); ++i)
	{
		const FVector C(F1JrCenterDistM * FMath::Cos(FMath::DegreesToRadians(Angles[i])) * M2CM,
		                F1JrCenterDistM * FMath::Sin(FMath::DegreesToRadians(Angles[i])) * M2CM, 0.f);
		if (FVector::Dist2D(P->GetActorLocation(), C) / M2CM <= F1JrRadiusM)
		{
			return Names[i];
		}
	}
	return TEXT("N");
}

void AXGearF1GameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);   // SessionT 積算 + 60s 中間サマリ + 終了画面（不具合16）
	if (bSessionEnded)
	{
		return;   // 終了画面中はゾーン集計を止める（表示中のサマリと数字がズレないように）
	}

	// ---- lookdev 汎用ホールド（配置検品用スクショ治具） ----
	if (!GXGearHoldAt.IsEmpty() && !bHoldAtDone)
	{
		if (HoldAtStartReal < 0.0)
		{
			HoldAtStartReal = FPlatformTime::Seconds();
		}
		TArray<FString> Pt;
		GXGearHoldAt.Replace(TEXT("\""), TEXT("")).ParseIntoArray(Pt, TEXT(";"), true);
		if (Pt.Num() >= 4 && FPlatformTime::Seconds() - HoldAtStartReal >= FCString::Atof(*Pt[0]))
		{
			bHoldAtDone = true;
			APlayerController* HPC = GetWorld()->GetFirstPlayerController();
			if (AXGearPawn* HP = HPC ? Cast<AXGearPawn>(HPC->GetPawn()) : nullptr)
			{
				const float Hold = Pt.Num() >= 5 ? FCString::Atof(*Pt[4]) : 8.f;
				HP->SetActorRotation(FRotator(0.f, FCString::Atof(*Pt[3]), 0.f));
				HP->DebugHoldAt(FVector(FCString::Atof(*Pt[1]) * M2CM,
				                        FCString::Atof(*Pt[2]) * M2CM, 300.f), Hold);
			}
		}
	}

	TickSessionV12(DeltaSeconds);   // v12: フェーズ / 弦封鎖 / 管轄拡大 / ラップ
	TickBlackout(DeltaSeconds);     // v14 C-1: 停電（フェーズ遷移の演出として統合）
	TickKing(DeltaSeconds);         // v18 王: 触手（管轄拡大の身体）+ 視線（常に 1 位を追う）
	TickGateKing(DeltaSeconds);     // v20 王: 天の扉（案B = 割れて消える）
	TickEye(DeltaSeconds);          // v25 王: 目（扉の奥に現れ 1 位を注視）
	TickPulse(DeltaSeconds);        // v20 王: 管轄の床が呼吸する（M-2）
	TickThrall(DeltaSeconds);       // v21 王: 終盤に PE/徘徊機体が取り込まれる（M-3）
	// ---- 不具合27 要求4: **退行の常設検知**（「気づいたら戻っていた」を二度と起こさない）----
	//   起動から一定秒後に全機体を走査し、初期プロキシのまま残っている個体が居たら 🔴 で落とす。
	//   🔴 これは「動くこと」ではなく「**以前と同じ見た目であること**」の検査である。
	if (!bProxyAudited && SessionTime() > 8.f)
	{
		bProxyAudited = true;
		int32 NAll = 0, NProxy = 0;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			++NAll;
			if (It->IsProxyMesh())
			{
				++NProxy;
				It->LogGearState(TEXT("退行監査"));
			}
		}
		if (NProxy > 0)
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[GEAR] 🔴🔴 退行監査 NG: %d/%d 機が**初期プロキシ（回転する平板）のまま**")
			       TEXT(" — 不具合27 の再発。上の [GEAR] 行を CC へ"),
			       NProxy, NAll);
		}
		else
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[GEAR] 退行監査 OK: %d 機すべてが実メッシュ（初期プロキシ 0）"), NAll);
		}
	}

	// ---- v12 照明ノブ（太陽の向き・強度・露出。値が変わった時だけ流す） ------------------
	if (GXGearSunPitch > -998.f && !FMath::IsNearlyEqual(GXGearSunPitch, AppliedSunPitch, 0.01f))
	{
		AppliedSunPitch = GXGearSunPitch;
		for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
		{
			const FRotator R = It->GetActorRotation();
			It->SetActorRotation(FRotator(GXGearSunPitch, R.Yaw, R.Roll));
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK] 太陽の俯角 %.1f° を適用"), GXGearSunPitch);
	}
	if (GXGearSunLux >= 0.f && !FMath::IsNearlyEqual(GXGearSunLux, AppliedSunLux, 0.001f))
	{
		AppliedSunLux = GXGearSunLux;
		for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
		{
			if (UDirectionalLightComponent* DC =
				Cast<UDirectionalLightComponent>(It->GetLightComponent()))
			{
				DC->SetIntensity(GXGearSunLux);
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK] 太陽の強度 %.2f を適用"), GXGearSunLux);
	}
	if (GXGearSkyLight >= 0.f && !FMath::IsNearlyEqual(GXGearSkyLight, AppliedSkyLight, 0.001f))
	{
		AppliedSkyLight = GXGearSkyLight;
		for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It)
		{
			if (USkyLightComponent* SC = It->GetLightComponent())
			{
				SC->SetIntensity(GXGearSkyLight);
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK] スカイライト %.2f を適用"), GXGearSkyLight);
	}
	if (GXGearExposureEV > -998.f && !FMath::IsNearlyEqual(GXGearExposureEV, AppliedEV, 0.01f))
	{
		AppliedEV = GXGearExposureEV;
		for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It)
		{
			It->Settings.bOverride_AutoExposureBias = true;
			It->Settings.AutoExposureBias = GXGearExposureEV;
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK] 露出 EV %.2f を適用"), GXGearExposureEV);
	}

	// ---- v11.2 フォグ濃度ノブ（値が変わった時だけレベルのフォグへ流す） ------------------
	if (GXGearVolFog >= 0.f && !FMath::IsNearlyEqual(GXGearVolFog, AppliedVolFog, 0.01f))
	{
		AppliedVolFog = GXGearVolFog;
		int32 NFog = 0;
		for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It)
		{
			if (UExponentialHeightFogComponent* FC = It->GetComponent())
			{
				FC->SetVolumetricFog(GXGearVolFog > 0.f);
				FC->SetVolumetricFogExtinctionScale(GXGearVolFog);
				++NFog;
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK] ボリュメトリックフォグ extinction=%.2f を %d 個へ適用"),
		       GXGearVolFog, NFog);
	}

	// ---- v14 下剋上リグ（格上を作って自機にぶつけさせる = D-2 の機械証明） -----------------
	if (GXGearUpsetTest > 0.f && !bUpsetTestDone && SessionTime() >= GXGearUpsetTest)
	{
		bUpsetTestDone = true;
		APlayerController* UPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* UP = UPC ? Cast<AXGearPawn>(UPC->GetPawn()) : nullptr;
		AXGearPawn* Rich = nullptr;
		float BestD = 1e18f;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It && UP; ++It)
		{
			if (*It == UP || It->IsDying())
			{
				continue;
			}
			const float D = FVector::Dist2D(It->GetActorLocation(), UP->GetActorLocation());
			if (D < BestD) { BestD = D; Rich = *It; }
		}
		if (UP && Rich)
		{
			// 「格上」を作る: 相手のスコアを自機より明確に高くする（下剋上の成立条件）
			Rich->Score = UP->Score + 500.f;
			// 相手の RPMn を削って、衝突後に失速（VULNERABLE）へ落ちやすくする
			Rich->RPMn = FMath::Min(Rich->RPMn, 0.20f);
			const FVector To = Rich->GetActorLocation()
				+ (UP->GetActorLocation() - Rich->GetActorLocation()).GetSafeNormal2D() * 200.f;
			UP->DebugHoldAt(FVector(To.X, To.Y, Rich->GetActorLocation().Z), 8.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[SCORE] リグ: %s を格上に設定（スコア %.0f / 自機 %.0f）→ 2.0m 手前へ配置"),
			       *Rich->GetName(), Rich->Score, UP->Score);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[SCORE] リグ: 対象なし（自機 %s / 相手 %s）"),
			       UP ? TEXT("あり") : TEXT("なし"), Rich ? TEXT("あり") : TEXT("なし"));
		}
	}
	// ---- v14 停電リグ（8 分待たずに [BLACKOUT] を発火させる） ------------------------------
	if (GXGearBlackoutTest > 0.f && BlackoutT < 0.f && BlackoutRecT <= 0.f
	    && BlackoutCount == 0 && SessionTime() >= GXGearBlackoutTest)
	{
		BlackoutT = BLK_DurSec;
		++BlackoutCount;
		UE_LOG(LogTemp, Warning, TEXT("[BLACKOUT] リグ発火 t=%.0fs（%.0fs 間）"),
		       SessionTime(), BLK_DurSec);
		ApplyBlackout(0.f);
	}
	// ---- v13 寄生移転リグ（自機に寄生 → 徘徊機体へ接触させる） --------------------------
	if (GXGearParaTest > 0.f && !bParaTestDone && SessionTime() >= GXGearParaTest)
	{
		bParaTestDone = true;
		APlayerController* PPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* PP = PPC ? Cast<AXGearPawn>(PPC->GetPawn()) : nullptr;
		AXGearPawn* Near = nullptr;
		float BestD = 1e18f;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It && PP; ++It)
		{
			if (*It == PP || It->IsDying())
			{
				continue;
			}
			const float D = FVector::Dist2D(It->GetActorLocation(), PP->GetActorLocation());
			if (D < BestD)
			{
				BestD = D;
				Near = *It;
			}
		}
		if (PP && Near)
		{
			PP->AttachParasite(TEXT("リグ"));
			const FVector To = Near->GetActorLocation()
				+ (PP->GetActorLocation() - Near->GetActorLocation()).GetSafeNormal2D() * 260.f;
			PP->DebugHoldAt(FVector(To.X, To.Y, Near->GetActorLocation().Z), 6.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[PARA] リグ: 自機に寄生を付け %s の 2.6m 手前へ配置（接触 → 移転を待つ）"),
			       *Near->GetName());
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[PARA] 🔴 リグ不成立（対象の徘徊機体が見つからない）"));
		}
	}

	// ---- v11.2 走行検証リグ（正面 45m に固定 → Guardian が走って寄ってくる） --------------
	if (GXGearChaseTest > 0.f && !bChaseTestDone && SessionTime() >= GXGearChaseTest)
	{
		bChaseTestDone = true;
		APlayerController* CPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* CP = CPC ? Cast<AXGearPawn>(CPC->GetPawn()) : nullptr;
		AXGearWarden* CW = nullptr;
		float CBest = 1e18f;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It && CP; ++It)
		{
			const float D = FVector::Dist2D(It->GetActorLocation(), CP->GetActorLocation());
			if (D < CBest)
			{
				CBest = D;
				CW = *It;
			}
		}
		if (CW && CP)
		{
			const FVector Front = CW->GetActorLocation() + CW->GetActorForwardVector() * (45.f * M2CM);
			const FVector Look = CW->GetActorLocation() - Front;
			CP->SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(FMath::Atan2(Look.Y, Look.X)), 0.f));
			CP->DebugHoldAt(FVector(Front.X, Front.Y, Front.Z), 14.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[CHASETEST] %s の正面 45m へ自機を配置（14s 固定）— 期待: 即 aggro → run で接近"),
			       *CW->GetName());
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[CHASETEST] 🔴 Guardian か自機が見つからない"));
		}
	}

	// ---- v11.2 背後接近リグ（docs/24 §8 の検証治具） ------------------------------------
	if (GXGearRearTest > 0.f && !bRearTestDone && SessionTime() >= GXGearRearTest)
	{
		bRearTestDone = true;
		AXGearWarden* Near = nullptr;
		float BestD = 1e18f;
		APlayerController* RPC2 = GetWorld()->GetFirstPlayerController();
		AXGearPawn* RP2 = RPC2 ? Cast<AXGearPawn>(RPC2->GetPawn()) : nullptr;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (!RP2)
			{
				break;
			}
			const float D = FVector::Dist2D(It->GetActorLocation(), RP2->GetActorLocation());
			if (D < BestD)
			{
				BestD = D;
				Near = *It;
			}
		}
		if (Near && RP2)
		{
			const FVector Behind = Near->GetActorLocation()
				- Near->GetActorForwardVector() * (12.f * M2CM);
			const FVector Look = Near->GetActorLocation() - Behind;
			RP2->SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(FMath::Atan2(Look.Y, Look.X)), 0.f));
			RP2->DebugHoldAt(FVector(Behind.X, Behind.Y, Behind.Z), 8.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[REARTEST] %s の真後ろ 12m へ自機を配置（Guardian yaw=%.0f° / 8s 固定）"
			            " — 期待順序: 背後感知 → 振り返り → 感知"),
			       *Near->GetName(), Near->GetActorRotation().Yaw);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[REARTEST] 🔴 Guardian か自機が見つからない → リグ不成立"));
		}
	}

	// ---- v9.1 検収リグ: N 回連続 執行→リスポーン（不具合18/19。4.5s 間隔 = B-3 2s + 余白） ----
	if (GXGearRespawnTest > 0 && RespawnTestDone < GXGearRespawnTest)
	{
		RespawnTestT += DeltaSeconds;
		if (RespawnTestT >= 4.5f && SessionTime() > 5.f)
		{
			RespawnTestT = 0.f;
			APlayerController* RPC = GetWorld()->GetFirstPlayerController();
			if (AXGearPawn* RP = RPC ? Cast<AXGearPawn>(RPC->GetPawn()) : nullptr)
			{
				// 免疫/死亡中はカウントせず待つ（v9.1 初回リグは空振りを数えて 7/10 になった — 実測修正）
				if (!RP->IsDying() && !RP->IsImmune())
				{
					++RespawnTestDone;
					UE_LOG(LogTemp, Warning, TEXT("[RESPAWNTEST] %d/%d 強制執行 → リスポーン検証"),
					       RespawnTestDone, GXGearRespawnTest);
					RP->ExecuteKill(nullptr);
					if (RespawnTestDone >= GXGearRespawnTest)
					{
						UE_LOG(LogTemp, Warning,
						       TEXT("[RESPAWNTEST] 完了 — [SPAWN] snap の『地上=OK』%d 件を確認せよ"),
						       GXGearRespawnTest + 1);
					}
				}
			}
		}
	}

	// ---- 不具合14 検証治具: 指定秒で Guardian の一連の攻撃演出を強制発火（1回だけ） ----
	// 🔴 実秒計時（xgear.ShotSec / SmokeSec と同じ時計）。セッション秒はロードヒッチで
	// 実秒から 10s 級に遅れ、スクショと噛み合わなかった（2026-08-16 lookdev 実測）。
	if (GXGearForceAttackSec > 0.f && ForceStartReal < 0.0)
	{
		ForceStartReal = FPlatformTime::Seconds();
	}
	if (GXGearForceAttackSec > 0.f && !bForceAttackDone
		&& FPlatformTime::Seconds() - ForceStartReal >= GXGearForceAttackSec)
	{
		bForceAttackDone = true;
		APlayerController* FPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* FP = FPC ? Cast<AXGearPawn>(FPC->GetPawn()) : nullptr;
		AXGearWarden* FW = nullptr;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (It->bTerritorial)
			{
				FW = *It;
				break;
			}
		}
		if (FP && FW)
		{
			// Guardian の 5m 手前（攻撃範囲 7m 内）にホールド。windup + 執行確認まで動かさない
			const FVector Loc = FW->GetActorLocation() + FW->GetActorForwardVector().GetSafeNormal2D()
				* 5.f * M2CM + FVector(0.f, 0.f, 100.f);
			FP->DebugHoldAt(Loc, WardenWindupSec + 4.f);
			FW->DebugForceAttack(FP);
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("[SHOT] ForceAttack 失敗（player=%s warden=%s）"),
			       FP ? TEXT("ok") : TEXT("なし"), FW ? TEXT("ok") : TEXT("なし"));
		}
	}

	// v27 較正リグ本体: HoldAt を**しない**（ForceAttackSec 版は位置固定 = 必中で、脱出率が測れない）
	if (GXGearForceAttackLoop > 0.f)
	{
		static double NextForceLoopT = -1.0;
		const double NowR = FPlatformTime::Seconds();
		if (NextForceLoopT < 0.0)
		{
			NextForceLoopT = NowR + GXGearForceAttackLoop;
		}
		if (NowR >= NextForceLoopT)
		{
			NextForceLoopT = NowR + GXGearForceAttackLoop;
			APlayerController* LPC = GetWorld()->GetFirstPlayerController();
			AXGearPawn* LP = LPC ? Cast<AXGearPawn>(LPC->GetPawn()) : nullptr;
			AXGearWarden* LW = nullptr;
			float BestD = 1e9f;
			for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
			{
				if (!LP)
				{
					break;
				}
				const float D = FVector::Dist2D(It->GetActorLocation(), LP->GetActorLocation());
				if (D < BestD)
				{
					BestD = D;
					LW = *It;
				}
			}
			if (LP && LW && !LP->IsDying())
			{
				LW->DebugForceAttack(LP);
			}
		}
	}

	const FString Z = CurrentZone();
	ZoneTimeSec.FindOrAdd(Z) += DeltaSeconds;
	if (Z != LastZone)
	{
		if (Z != TEXT("N"))
		{
			int32& N = ZoneEnter.FindOrAdd(Z);
			++N;
			UE_LOG(LogTemp, Log, TEXT("[F1] zone_enter zone=%s n=%d t=%.1f"), *Z, N, SessionTime());
		}
		LastZone = Z;
	}
}

void AXGearF1GameMode::NotifyHeavy(bool bHit, bool bTargetInCombat, bool bOneShotKill)
{
	if (bHit)
	{
		++HeavyHit;
		if (bTargetInCombat)
		{
			++HeavyHitInCombat;
		}
		if (bOneShotKill)
		{
			++OneShotKills;   // v7.1 設計変更2: 回避成立率（F1-3）の分母は共通のまま内訳を持つ
		}
	}
	else
	{
		++HeavyMiss;
	}
	UE_LOG(LogTemp, Log, TEXT("[F1] heavy %s inCombat=%s oneShot=%s (hit=%d miss=%d oneshot=%d)"),
	       bHit ? TEXT("HIT") : TEXT("MISS"), bTargetInCombat ? TEXT("yes") : TEXT("no"),
	       bOneShotKill ? TEXT("yes") : TEXT("no"), HeavyHit, HeavyMiss, OneShotKills);
}

void AXGearF1GameMode::NotifyBoundaryDeaggro()
{
	++BoundaryDeaggro;
	UE_LOG(LogTemp, Log, TEXT("[F1] boundary_deaggro n=%d（釣り出し成立）"), BoundaryDeaggro);
}

void AXGearF1GameMode::RecordEvent(const FString& Event)
{
	Super::RecordEvent(Event);
	if (Event == TEXT("CRYSTAL"))
	{
		ZoneCrystal.FindOrAdd(CurrentZone()) += 1;
	}
	else if (Event == TEXT("MOB_KILL"))
	{
		++MobKills;
	}
}

void AXGearF1GameMode::LogSummary(bool /*bFinal*/)
{
	// 不具合9: VSlice の L-1〜L-8 は出さない。F-1 専用指標のみ（60 秒ごと）
	const float TA = ZoneTimeSec.FindRef(TEXT("A"));
	const float TB = ZoneTimeSec.FindRef(TEXT("B"));
	const float TC = ZoneTimeSec.FindRef(TEXT("C"));
	const float TN = ZoneTimeSec.FindRef(TEXT("N"));
	const float TJr = TA + TB + TC;
	const int32 Att = HeavyHit + HeavyMiss;

	UE_LOG(LogTemp, Warning, TEXT("===== [F1] 中間サマリ t=%.0fs ====="), SessionTime());
	UE_LOG(LogTemp, Warning, TEXT("F1-1 管轄侵入: A=%d B=%d C=%d"),
	       ZoneEnter.FindRef(TEXT("A")), ZoneEnter.FindRef(TEXT("B")), ZoneEnter.FindRef(TEXT("C")));
	UE_LOG(LogTemp, Warning, TEXT("F1-2 滞在秒: A=%.0f B=%.0f C=%.0f 中立=%.0f | 中立:管轄 = %.0f%% : %.0f%%"),
	       TA, TB, TC, TN,
	       (TN + TJr) > 0 ? TN / (TN + TJr) * 100.f : 0.f,
	       (TN + TJr) > 0 ? TJr / (TN + TJr) * 100.f : 0.f);
	UE_LOG(LogTemp, Warning, TEXT("F1-3 重撃: 命中 %d（うち一撃執行 %d）/ 空振り %d（回避成立率 %s）| 命中のうち複合交戦中 %d（🧪 中核指標）"),
	       HeavyHit, OneShotKills, HeavyMiss,
	       Att > 0 ? *FString::Printf(TEXT("%.0f%%"), 100.f * HeavyMiss / Att) : TEXT("N/A"),
	       HeavyHitInCombat);
	UE_LOG(LogTemp, Warning, TEXT("F1-4 境界 deaggro: %d 回（釣り出し指標）"), BoundaryDeaggro);
	UE_LOG(LogTemp, Warning, TEXT("F1-5 クリスタル: A=%d B=%d C=%d 中立=%d"),
	       ZoneCrystal.FindRef(TEXT("A")), ZoneCrystal.FindRef(TEXT("B")),
	       ZoneCrystal.FindRef(TEXT("C")), ZoneCrystal.FindRef(TEXT("N")));
	UE_LOG(LogTemp, Warning, TEXT("F1-6 NaNResets: %d（0 が条件）"), GXGearNaNResetCount);
	// v7.0: ハンドリング/AI の要約（Task D — [HND]/[MOB] の集計行）
	int32 AgCollect = 0, AgHunt = 0, AgFlee = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (const UXGearBotBrain* Br = It->FindComponentByClass<UXGearBotBrain>())
		{
			if (Br->bAgentMode)
			{
				const int32 S = Br->GetAgentState();
				(S == 1 ? AgHunt : (S == 2 ? AgFlee : AgCollect))++;
			}
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("F1-7 [HND] burst=%d dash=%d 壁反発=%d 研ぎ=%.0fs（プレイヤー+機体合算）"),
	       GXGearHndBurstCount, GXGearHndDashCount, GXGearHndBounceCount, GXGearHndGrindSec);
	UE_LOG(LogTemp, Warning, TEXT("F1-8 [MOB] PE撃破=%d | 機体状態 COLLECT=%d HUNT=%d FLEE=%d"),
	       MobKills, AgCollect, AgHunt, AgFlee);
	// 参考帯（暫定 / docs/16 §8b — 貼り付け1回で判定できるよう帯をサマリに同梱）
	UE_LOG(LogTemp, Warning,
	       TEXT("参考帯: F1-1 侵入≥3/5分 | F1-2 中立:管轄 ≈ 40:60 | F1-3 回避 40〜70%% かつ")
	       TEXT("「命中のうち複合交戦中」比率 ≥50%%（🧪 中核 = 単独では避けられ、交戦中に刺さる） | F1-4 ≥1"));
	// v15 タスク1-2: 検収ブロックをログにも出す（tools/xgear_log.py が拾って自動レポート化する）
	{
		TArray<FString> Acc;
		AppendAcceptanceReport(Acc);
		for (const FString& L : Acc)
		{
			UE_LOG(LogTemp, Warning, TEXT("[ACCEPT] %s"), *L);
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("⚠ このサマリを丸ごと CC へ（[LOOP]/[F1]/[WARDEN]/[B3] 生イベント行も添付歓迎）"));
}

void AXGearF1GameMode::NoteAgentHunt(const TCHAR* Arch, bool bVsPlayer)
{
	// v15 検収: 「どの性格の個体が、何回、自分を狙いに来たか」= archetype が実際に分離して
	//   行動したかの機械証明。読める相手になっているかは最終的に Ric の体感だが、
	//   **行動が分離しているか自体は数字で先に判定できる**（要求 1-3）。
	HuntByArch.FindOrAdd(FString(Arch))++;
	if (bVsPlayer)
	{
		HuntVsPlayerByArch.FindOrAdd(FString(Arch))++;
	}
}

void AXGearF1GameMode::AppendAcceptanceReport(TArray<FString>& Out) const
{
	// 🔴 v15 タスク1: Ric が 8 分プレイ中に 7 項目を意識しなくて済むようにする。
	//    プレイ中は「面白いか」だけを見てもらい、**実績は終わってから見せる**。
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;
	}
	Out.Add(TEXT("──────── 検収項目の実績（気づかなくても起きていたこと） ────────"));
	Out.Add(FString::Printf(
		TEXT("A-1 消灯: %d 回 / 計 %.1fs / 見つかった %d 回（%s）"),
		P->StealthUses, P->StealthSecTotal, P->StealthSpottedN,
		P->StealthUses == 0 ? TEXT("🔴 未使用 = C キー") : TEXT("使用あり")));
	Out.Add(FString::Printf(
		TEXT("D-2 下剋上: %d 回（失速させた %d 回中）/ 得点 %.0f（通常の失速 %.0f）"),
		P->UpsetCount, P->StallCredits, P->ScoreFromUpset, P->ScoreFromStall));
	Out.Add(FString::Printf(
		TEXT("C-1 停電: %d 回 / 暗転中に スコア +%.0f・消灯 %d 回・交戦 %d 回"),
		BlackoutCount, P->BlkScoreGain, P->BlkStealthUses, P->BlkClashes));
	Out.Add(FString::Printf(
		TEXT("E-1 寄生: 憑かれた %d 回 / 押し付けた %d 回"),
		P->ParasiteCarried, P->ParasitePushed));
	FString Arch;
	for (const TPair<FString, int32>& Kv : HuntByArch)
	{
		Arch += FString::Printf(TEXT("%s %d回(自機 %d) "), *Kv.Key, Kv.Value,
		                        HuntVsPlayerByArch.FindRef(Kv.Key));
	}
	Out.Add(FString::Printf(TEXT("徘徊機体の狩り: %s"),
	                        Arch.IsEmpty() ? TEXT("（HUNT なし）") : *Arch));
	Out.Add(FString::Printf(TEXT("執行された %d 回（失速中 %d / 非失速の一撃 %d）"),
	                        P->ExecutedN, P->ExecutedWhileVuln, P->ExecutedN - P->ExecutedWhileVuln));
}

void AXGearF1GameMode::AppendScreenSummary(TArray<FString>& Out) const
{
	// v12: リザルト内訳（docs/26 §7a Q3 = スコアアタックの決着画面）
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (AXGearPawn* P = Cast<AXGearPawn>(PC->GetPawn()))
		{
			Out.Add(FString::Printf(TEXT("最終スコア %.0f（%d / %d 位）  EVO %d  オーブ通算 %d 個"),
			                        P->Score, RankOf(P), RankTotal(), P->EvoStage, P->OrbTotal));
			Out.Add(FString::Printf(
				TEXT("内訳 PE %.0f / クリスタル %.0f / オーブ %.0f / 周回 %.0f（%d 周） / シャード %.0f"),
				P->ScoreFromMob, P->ScoreFromCrystal, P->ScoreFromOrb, P->ScoreFromLap,
				P->LapsDone(), P->ScoreFromShard));
			Out.Add(FString::Printf(TEXT("執行による損失 %.0f  /  最終フェーズ %s（管轄 ×%.2f）"),
			                        P->ScoreLost, *PhaseName(), XGearGetJurisdictionMul()));
		}
	}

	// 終了画面（不具合16）: F-1 指標の要約。ログの中間/最終サマリと同じ数字を短く出す
	Out.Add(FString::Printf(TEXT("管轄侵入 A=%d B=%d C=%d / 境界deaggro（釣り出し）%d"),
	                        ZoneEnter.FindRef(TEXT("A")), ZoneEnter.FindRef(TEXT("B")),
	                        ZoneEnter.FindRef(TEXT("C")), BoundaryDeaggro));
	Out.Add(FString::Printf(TEXT("重撃: 命中 %d（一撃執行 %d）/ 空振り %d"),
	                        HeavyHit, OneShotKills, HeavyMiss));
	Out.Add(FString::Printf(TEXT("クリスタル %d（A=%d B=%d C=%d 中立=%d）/ PE撃破 %d"),
	                        CountOf(TEXT("CRYSTAL")),
	                        ZoneCrystal.FindRef(TEXT("A")), ZoneCrystal.FindRef(TEXT("B")),
	                        ZoneCrystal.FindRef(TEXT("C")), ZoneCrystal.FindRef(TEXT("N")), MobKills));
	AppendAcceptanceReport(Out);   // v15: 検収項目の実績を終了画面へ
}

// ===================== v12 進行・経済層の実装（docs/26 §7a）==============================

FString AXGearF1GameMode::PhaseName() const
{
	switch (CurPhase)
	{
	case ESesPhase::Gather:   return TEXT("収集期");
	case ESesPhase::Compress: return TEXT("圧縮期");
	default:                  return TEXT("収束期");
	}
}

bool AXGearF1GameMode::IsInAnyJurisdiction(const FVector& LocCm) const
{
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (It->bTerritorial && FVector::Dist2D(LocCm, It->PatrolCenter) / M2CM <= It->JurisdictionR())
		{
			return true;
		}
	}
	return false;
}

int32 AXGearF1GameMode::RankTotal() const
{
	int32 N = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (*It)
		{
			++N;   // 🔴 終了画面では全 Pawn が凍結されるため、凍結を除外すると順位が 1/1 になる
		}
	}
	return FMath::Max(1, N);
}

int32 AXGearF1GameMode::RankOf(const AXGearPawn* P) const
{
	if (!P)
	{
		return 0;
	}
	int32 Rank = 1;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (*It && *It != P && It->Score > P->Score)
		{
			++Rank;
		}
	}
	return Rank;
}

// ================= v18 王（THE KING）第1段（正典 docs/30）==============================
// 走行面（角丸正方形）の中心線までの距離 [m]。角丸長方形の符号付き距離の標準形。
float AXGearF1GameMode::LaneOffsetM(const FVector& LocCm) const
{
	const float b = F2_LoopA - F2_LoopRc;
	const float qx = FMath::Abs(LocCm.X / M2CM) - b;
	const float qy = FMath::Abs(LocCm.Y / M2CM) - b;
	const float outside = FVector2D(FMath::Max(qx, 0.f), FMath::Max(qy, 0.f)).Size();
	const float inside = FMath::Min(FMath::Max(qx, qy), 0.f);
	return FMath::Abs(outside + inside - F2_LoopRc);
}

// 🔴 通路保証（docs/30 §4.3 / docs/26「閉じ込め即死の禁止」の水平展開）
//    候補地点で**本線を横断する断面**を 1m 刻みで走査し、致死状態の触手 + 候補で塞がれない
//    最長の連続自由区間を返す。これが KING_LaneMinM(8m) を下回る配置は棄却する。
float AXGearF1GameMode::LaneFreeGapM(const FVector& CandCm, const AXGearTendril* Ignore) const
{
	if (LaneOffsetM(CandCm) > KING_LaneHalfM + KING_TendrilRM)
	{
		return 999.f;   // 走路の外 = 通行を塞ぎようがない
	}
	// 断面の向き = 中心線からの法線（LaneOffset の勾配を数値微分）
	const float H = 100.f;
	const float Gx = LaneOffsetM(CandCm + FVector(H, 0, 0)) - LaneOffsetM(CandCm - FVector(H, 0, 0));
	const float Gy = LaneOffsetM(CandCm + FVector(0, H, 0)) - LaneOffsetM(CandCm - FVector(0, H, 0));
	FVector2D N(Gx, Gy);
	if (N.IsNearlyZero())
	{
		N = FVector2D(1.f, 0.f);
	}
	N.Normalize();
	TArray<FVector> Blockers;
	for (TActorIterator<AXGearTendril> It(GetWorld()); It; ++It)
	{
		if (*It != Ignore && It->IsLethal())
		{
			Blockers.Add(It->GetActorLocation());
		}
	}
	int32 Best = 0, Run = 0;
	for (int32 i = -int32(KING_LaneHalfM); i <= int32(KING_LaneHalfM); ++i)
	{
		const FVector S = CandCm + FVector(N.X, N.Y, 0.f) * float(i) * M2CM;
		// 🔴 走路の外は「通行できる」ではない。候補から ±20m 走査すると走路外まで数え、
		//    自由幅を**過大評価**する（= 8m 保証が甘くなる）。走路外は塞がれている扱いにする。
		bool bBlocked = (LaneOffsetM(S) > KING_LaneHalfM)
			|| (FVector::Dist2D(S, CandCm) / M2CM <= KING_TendrilRM);   // 走路外 or 候補自身
		for (const FVector& B : Blockers)
		{
			if (!bBlocked && FVector::Dist2D(S, B) / M2CM <= KING_TendrilRM)
			{
				bBlocked = true;
			}
		}
		Run = bBlocked ? 0 : Run + 1;
		Best = FMath::Max(Best, Run);
	}
	return float(Best);
}

// 🔴 「壺が閉じる」を数値にする（Ric 要求）: 本線（角丸正方形の帯）の**可通行面積**を実測する。
//    弧長 S で中心線上の点と法線を返し、横断方向に走査して塞がれていないセルを数える。
static void LoopPointAt(float S, FVector2D& P, FVector2D& N)
{
	using namespace XGearTuning;
	const float b = F2_LoopA - F2_LoopRc;       // 直線半長
	const float Ls = 2.f * b;                   // 直線 1 本の長さ
	const float La = 0.5f * PI * F2_LoopRc;     // 角 1 つの弧長
	const float Total = 4.f * (Ls + La);
	S = FMath::Fmod(FMath::Fmod(S, Total) + Total, Total);
	// 東直線 → 北東角 → 北直線 → 北西角 → 西直線 → 南西角 → 南直線 → 南東角
	const float Cx[4] = { b,  -b, -b,  b };     // 角の中心（NE, NW, SW, SE）
    const float Cy[4] = { b,   b, -b, -b };
	for (int32 i = 0; i < 4; ++i)
	{
		// 直線部（i=0: 東 x=+A, y: -b→+b / 反時計回り）
		if (S < Ls)
		{
			const float t = -b + S;
			switch (i)
			{
			case 0: P = FVector2D(F2_LoopA, t);  N = FVector2D(1, 0);  break;
			case 1: P = FVector2D(-t, F2_LoopA); N = FVector2D(0, 1);  break;
			case 2: P = FVector2D(-F2_LoopA, -t); N = FVector2D(-1, 0); break;
			default: P = FVector2D(t, -F2_LoopA); N = FVector2D(0, -1); break;
			}
			return;
		}
		S -= Ls;
		if (S < La)
		{
			const float a0 = -PI * 0.5f + i * (PI * 0.5f) + PI * 0.5f;   // 各角の開始角
			const float a = a0 + (S / La) * (PI * 0.5f);
			P = FVector2D(Cx[i] + F2_LoopRc * FMath::Cos(a), Cy[i] + F2_LoopRc * FMath::Sin(a));
			N = FVector2D(FMath::Cos(a), FMath::Sin(a));
			return;
		}
		S -= La;
	}
	P = FVector2D(F2_LoopA, 0.f);
	N = FVector2D(1.f, 0.f);
}

bool AXGearF1GameMode::TrySpawnTendril()
{
	// 生成位置 = **管轄拡大の帯**（境界から広がるぶん = 拡大の身体）
	TArray<AXGearWarden*> Ws;
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (It->bTerritorial)
		{
			Ws.Add(*It);
		}
	}
	if (Ws.Num() == 0)
	{
		return false;
	}
	AXGearWarden* W = Ws[FMath::RandHelper(Ws.Num())];
	const float RBase = W->JurisdictionRadiusM;
	const float RNow = W->JurisdictionR();
	const bool bWide = (RNow > RBase * 1.02f);
	const float RLo = bWide ? RBase : RBase * 0.94f;
	const float RHi = bWide ? RNow : RBase * 1.06f;
	FVector Cand;
	if (bGazeActive && FMath::FRand() < KING_GazeBias && !GazeLoc.IsNearlyZero())
	{
		// 視線の下は触手が濃い（docs/30 §3.2 = **1 位の周囲が最も危険になる**）
		const float A = FMath::FRandRange(0.f, 2.f * PI);
		const float R = FMath::FRandRange(0.f, KING_GazeRM) * M2CM;
		Cand = FVector(GazeLoc.X + R * FMath::Cos(A), GazeLoc.Y + R * FMath::Sin(A), 0.f);
	}
	else
	{
		const float A = FMath::FRandRange(0.f, 2.f * PI);
		const float R = FMath::FRandRange(RLo, RHi) * M2CM;
		Cand = FVector(W->PatrolCenter.X + R * FMath::Cos(A),
		               W->PatrolCenter.Y + R * FMath::Sin(A), 0.f);
	}

	// 🔴 規則①: 機体から 12m 以内には生えない（K-0.2 = 足元から生えて即死しない）
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (*It && !It->IsDying()
			&& FVector::Dist2D(It->GetActorLocation(), Cand) / M2CM < KING_NoSpawnM)
		{
			++KingRejectNear;
			return false;
		}
	}
	// 🔴 規則②: 通路幅 8m を保証（閉じ込め即死の禁止）
	const float Gap = LaneFreeGapM(Cand, nullptr);
	if (Gap < KING_LaneMinM)
	{
		++KingRejectLane;
		return false;
	}
	FHitResult Hit;
	FCollisionQueryParams QP(SCENE_QUERY_STAT(KingTendril), false);
	const float GZ = GetWorld()->LineTraceSingleByChannel(
		Hit, FVector(Cand.X, Cand.Y, 6000.f), FVector(Cand.X, Cand.Y, -6000.f), ECC_Visibility, QP)
		? Hit.ImpactPoint.Z : 0.f;
	// 🔴 v18 実測で判明した設計の穴（正直に記録）:
	//    点在する触手では**盤面が変わらない**。実測 = 密度 ×4 でも可通行 **99.9%**。
	//    幹 1 本が塞ぐのは π·2.2² ≈ 15m²、走行面は 34,623m² なので 16 本でも 0.7% にしかならない。
	//    「壺が閉じる」は**面積ではなく走行線が脅かされるか**で決まる。
	//    → 一定確率で **本線を横断する壁**として生やし、**通れる隙間を必ず 1 つ残す**。
	//      docs/30 §4.3「格子＋通路保証」の実装形であり、8m 保証と両立する。
	// 🔴 v23 実測の是正: 候補は管轄の帯（円）から選ぶので**大半が走路の外**に落ち、
	//    壁になれる候補が少なかった（制約断面 1〜2/120 = 走行線がほとんど脅かされない）。
	//    → **壁にするときは候補を本線の上へ寄せる**（弧長からコース中心線を直接引く）。
	//    柱そのものは従来どおり管轄の帯にも生える（管轄拡大の身体という意味は維持）。
	bool bWantWall = (FMath::FRand() < KING_WallChance);
	if (bWantWall)
	{
		FVector2D LC, LN;
		const float Perim2 = 4.f * (2.f * (F2_LoopA - F2_LoopRc)) + 2.f * PI * F2_LoopRc;
		LoopPointAt(FMath::FRandRange(0.f, Perim2), LC, LN);
		const FVector OnLoop(LC.X * M2CM, LC.Y * M2CM, 0.f);
		// 管轄の圧である以上、どれかの管轄に属する位置に限る（無関係な場所には生えない）
		bool bInJur = false;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (It->bTerritorial
				&& FVector::Dist2D(OnLoop, It->PatrolCenter) / M2CM <= It->JurisdictionR())
			{
				bInJur = true;
				break;
			}
		}
		if (bInJur)
		{
			Cand = OnLoop;
		}
		else
		{
			bWantWall = false;
		}
	}
	if (bWantWall && LaneOffsetM(Cand) <= KING_LaneHalfM)
	{
		const float H2 = 100.f;
		const float gx = LaneOffsetM(Cand + FVector(H2, 0, 0)) - LaneOffsetM(Cand - FVector(H2, 0, 0));
		const float gy = LaneOffsetM(Cand + FVector(0, H2, 0)) - LaneOffsetM(Cand - FVector(0, H2, 0));
		FVector2D Nw(gx, gy);
		if (!Nw.IsNearlyZero())
		{
			Nw.Normalize();
			const float GapC = FMath::FRandRange(-KING_LaneHalfM * 0.55f, KING_LaneHalfM * 0.55f);
			const float GapH = KING_LaneMinM * 0.5f + KING_TendrilRM;   // 8m を必ず残す
			int32 Made = 0;
			for (float off = -KING_LaneHalfM; off <= KING_LaneHalfM; off += KING_TendrilRM * 1.7f)
			{
				if (FMath::Abs(off - GapC) < GapH)
				{
					continue;   // ここが「通れる隙間」
				}
				const FVector Pw = Cand + FVector(Nw.X, Nw.Y, 0.f) * off * M2CM;
				bool bNear = false;
				for (TActorIterator<AXGearPawn> It2(GetWorld()); It2; ++It2)
				{
					if (*It2 && !It2->IsDying()
						&& FVector::Dist2D(It2->GetActorLocation(), Pw) / M2CM < KING_NoSpawnM)
					{
						bNear = true;
						break;
					}
				}
				if (bNear)
				{
					continue;   // 12m 規則は壁でも例外にしない
				}
				FHitResult H3;
				FCollisionQueryParams Q3(SCENE_QUERY_STAT(KingWall), false);
				const float Z3 = GetWorld()->LineTraceSingleByChannel(
					H3, FVector(Pw.X, Pw.Y, 6000.f), FVector(Pw.X, Pw.Y, -6000.f), ECC_Visibility, Q3)
					? H3.ImpactPoint.Z : 0.f;
				const FTransform Xw(FVector(Pw.X, Pw.Y, Z3));
				if (AXGearTendril* Tw = GetWorld()->SpawnActorDeferred<AXGearTendril>(
						AXGearTendril::StaticClass(), Xw, nullptr, nullptr,
						ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
				{
					Tw->SpawnTag = TEXT("WALL");
					Tw->FinishSpawning(Xw);
					++KingSpawned;
					++Made;
				}
			}
			if (Made > 0)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[KING] 壁 生成: 幹 %d 本を本線横断に並べ、隙間 %.0fm を 1 つ残した（走行線を脅かす）"),
				       Made, GapH * 2.f);
				return true;
			}
		}
	}
	const FTransform Xf(FVector(Cand.X, Cand.Y, GZ));
	if (AXGearTendril* T = GetWorld()->SpawnActorDeferred<AXGearTendril>(
			AXGearTendril::StaticClass(), Xf, nullptr, nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
	{
		T->SpawnTag = W->ModelKey.IsEmpty() ? FString(TEXT("JUR")) : W->ModelKey;
		T->FinishSpawning(Xf);
		++KingSpawned;
		LastMinGapM = FMath::Min(LastMinGapM, Gap);
		return true;
	}
	return false;
}

void AXGearF1GameMode::TickKing(float Dt)
{
	const float Rem = SessionRemaining();
	if (Rem < 0.f)
	{
		return;
	}
	const float T = SES_TotalSec - Rem;

	// ---- 視線（docs/30 §4.2 / §3.2 の核）: **常に 1 位を追う** ----------------------
	const float GazeAt = (GXGearKingTestSec > 0.f) ? GXGearKingTestSec + 6.f : KING_GazeStartSec;
	const float TendAt = (GXGearKingTestSec > 0.f) ? GXGearKingTestSec : KING_TendrilStartSec;
	if (T >= GazeAt)
	{
		if (!bGazeActive)
		{
			bGazeActive = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 視線 開始（t=%.0fs）— 王は全員を等しく襲わない。**常に 1 位を襲う**"), T);
		}
		TArray<FRankRow> Rows;
		GetRanking(Rows, nullptr);
		AXGearPawn* Top = Rows.Num() > 0 ? const_cast<AXGearPawn*>(Rows[0].Pawn) : nullptr;
		// ヒステリシス: 1 位で居続けた者だけが標的になる（順位のばたつきで視線が飛ばない）
		if (Top != GazeCand.Get())
		{
			GazeCand = Top;
			GazeCandT = 0.f;
		}
		else
		{
			GazeCandT += Dt;
		}
		if (Top && GazeCandT >= KING_GazeSwitchSec && Top != GazeTarget.Get())
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 視線 乗り換え → %s（1 位 / スコア %.0f）旧 %s"),
			       *Top->GetName(), Rows[0].Score,
			       GazeTarget.IsValid() ? *GazeTarget->GetName() : TEXT("なし"));
			GazeTarget = Top;
		}
		if (AXGearPawn* G = GazeTarget.Get())
		{
			if (GazeLoc.IsNearlyZero())
			{
				GazeLoc = G->GetActorLocation();
			}
			// 追尾は機体より遅い = **振り切れる**（回避可能性の担保）
			const FVector To = G->GetActorLocation() - GazeLoc;
			const float Step = KING_GazeFollowMps * M2CM * Dt;
			GazeLoc += (To.Size2D() <= Step) ? FVector(To.X, To.Y, 0.f)
			                                 : To.GetSafeNormal2D() * Step;
			GazeLoc.Z = G->GetActorLocation().Z;
			// 製品テレグラフ（Guardian の予測リングと同じ例外扱い = CLAUDE.md §8）
			DrawDebugCircle(GetWorld(), GazeLoc + FVector(0, 0, 12.f), KING_GazeRM * M2CM, 40,
			                FColor(255, 190, 60), false, -1.f, 0, 6.f,
			                FVector(1, 0, 0), FVector(0, 1, 0), false);
		}
	}

	// ---- 触手（docs/30 §4.3）----------------------------------------------------
	if (T < TendAt)
	{
		return;
	}
	LiveTendrils = 0;
	for (TActorIterator<AXGearTendril> It(GetWorld()); It; ++It)
	{
		++LiveTendrils;
	}
	const float Perim = 4.f * (2.f * (F2_LoopA - F2_LoopRc)) + 2.f * PI * F2_LoopRc;
	const float AreaM2 = Perim * F2_LoopW;
	const float K = FMath::Clamp((T - TendAt) / FMath::Max(SES_TotalSec - TendAt, 1.f), 0.f, 1.f);
	const float Dens = FMath::Lerp(KING_Density0, KING_Density1, K);
	const int32 Target = FMath::Min(int32(Dens * AreaM2 / 100.f * GXGearKingDensity), KING_MaxTendrils);

	KingSpawnT += Dt;
	if (KingSpawnT >= 1.f / KING_SpawnTryHz)
	{
		KingSpawnT = 0.f;
		// v30: xgear.KingPillars 0 = 新規生成を止める（既存は StandSec <=12s で自然退去）
		if (GXGearKingPillars != 0 && LiveTendrils < Target)
		{
			TrySpawnTendril();
		}
	}
	KingLogT += Dt;
	// ---- 可通行面積の実測（Ric 要求「壺が閉じるを数値化」）----------------------
	//    本線を弧長 120 分割 × 横断 41 点で走査し、致死触手に塞がれないセルを数える。
	//    併せて**各断面の最狭通路**を出し、8m 保証が実際に守られているかを機械判定する。
	// 🔴 v30 不具合32: 120 断面 ×41 点 ×柱数（最大 ≈47 万距離判定）を 1 フレームでやると、
	//    柱が増えた後半に**5 秒ごとの >33ms ヒッチ**になる（[PERFW] 実測 = 収束期の窓で
	//    hitch33 6〜10/30s ≈ 5s 周期）。→ **15 断面/フレームの 8 フレーム分割スイープ**へ。
	//    柱は動かないので分割による指標の意味変化なし（5s 周期の計測である事実も不変）。
	if (KingLogT >= 5.f && KingSweepIdx < 0)
	{
		KingLogT = 0.f;
		KingSweepIdx = 0;
		KingSwLethal.Reset();
		for (TActorIterator<AXGearTendril> It(GetWorld()); It; ++It)
		{
			if (It->IsLethal())
			{
				KingSwLethal.Add(It->GetActorLocation());
			}
		}
		KingSwFree = KingSwTotal = KingSwNarrow = KingSwForced = KingSwConstrained = 0;
		KingSwDetourSum = KingSwMaxDetour = 0.f;
		KingSwWorstGap = 999.f;
	}
	if (KingSweepIdx >= 0)
	{
		const int32 NS = 120, NL = 41;
		const int32 SweepEnd = FMath::Min(KingSweepIdx + 15, NS);
		for (int32 si = KingSweepIdx; si < SweepEnd; ++si)
		{
			FVector2D C, N;
			LoopPointAt(Perim * si / NS, C, N);
			int32 Run = 0, Best = 0, BestStart = 0, RunStart = 0;
			for (int32 li = 0; li < NL; ++li)
			{
				const float off = -KING_LaneHalfM + li * (2.f * KING_LaneHalfM / (NL - 1));
				const FVector S(( C.X + N.X * off) * M2CM, (C.Y + N.Y * off) * M2CM, 0.f);
				bool bB = false;
				for (const FVector& B : KingSwLethal)
				{
					if (FVector::Dist2D(S, B) / M2CM <= KING_TendrilRM) { bB = true; break; }
				}
				++KingSwTotal;
				if (!bB)
				{
					if (Run == 0) { RunStart = li; }
					++KingSwFree;
					++Run;
					if (Run > Best) { Best = Run; BestStart = RunStart; }
				}
				else { Run = 0; }
			}
			const float GapM = Best * (2.f * KING_LaneHalfM / (NL - 1));
			KingSwWorstGap = FMath::Min(KingSwWorstGap, GapM);
			if (GapM < KING_LaneMinM) { ++KingSwNarrow; }
			// 🔴 v23: 圧の主指標 = **迂回距離**（走行線＝中心線から、通れる隙間までの横ずれ）。
			//    可通行面積は感度が無い（v18 の教訓）。「本線をそのまま走れるか」を測る。
			const float GapCtr = -KING_LaneHalfM
				+ (BestStart + (Best - 1) * 0.5f) * (2.f * KING_LaneHalfM / (NL - 1));
			// 🔴 v23 実測の是正: 全断面で平均すると**柱の無い 118/120 に希釈されて 0.0m** になった
			//    （v18「可通行面積が動かない」と同じ罠）。**制約を受けた断面だけ**で測る。
			if (GapM < F2_LoopW - 2.f)      // その断面に柱がある
			{
				KingSwDetourSum += FMath::Abs(GapCtr);
				++KingSwConstrained;
				KingSwMaxDetour = FMath::Max(KingSwMaxDetour, FMath::Abs(GapCtr));
			}
			if (FMath::Abs(GapCtr) > 6.f) { ++KingSwForced; }
		}
		KingSweepIdx = SweepEnd;
		if (KingSweepIdx >= NS)
		{
			KingSweepIdx = -1;
			const float PassK = KingSwTotal > 0 ? float(KingSwFree) / float(KingSwTotal) : 1.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] t=%.0fs 柱 %d/%d 本（密度 %.3f/100m²）累計 %d / 棄却 近%d・通路%d / "
			            "**最狭通路 %.1fm / 制約断面 %d/%d（%.0f%%）迂回 平均%.1fm 最大%.1fm** / "
			            "8m 未満 %d / 可通行 %.1f%% / 管轄 ×%.2f / 視線 %s"),
			       T, LiveTendrils, Target, Dens, KingSpawned, KingRejectNear, KingRejectLane,
			       KingSwWorstGap, KingSwConstrained, NS,
			       float(KingSwConstrained) / float(FMath::Max(NS, 1)) * 100.f,
			       KingSwDetourSum / float(FMath::Max(KingSwConstrained, 1)), KingSwMaxDetour,
			       KingSwNarrow, PassK * 100.f, JurMulNow,
			       GazeTarget.IsValid() ? *GazeTarget->GetName() : TEXT("なし"));
			LastMinGapM = KingSwWorstGap;
		}
	}
}

bool AXGearF1GameMode::IsGazedBy(const AXGearPawn* P) const
{
	return bGazeActive && P && GazeTarget.Get() == P;
}

// ---- v18 タスク4: 扉 案D の技術検証（`xgear.GateTest 1`）--------------------------------
// 🔴 検証したいのは 1 点だけ: **同一メッシュを 2 インスタンス置き、マテリアルの位置マスクで
//    左右を出し分けて、離せば両開きに見えるか**。メッシュは 1 頂点も触らない（docs/13 §4）。
//    ここで動くことが確認できれば、扉本体（KING_GATE_01）に同じ手を当てるだけで済む。
// ================= v29 天の扉 = **開扉**（Ric 裁定 2026-08-20 / docs/30 §23）================
// 🔴 destroyed ではなく **opened**: 扉は残り続け、開口部から目が覗く =「王は扉の向こうに居る」。
//    案D（1 メッシュ + 左右マスク ×2 インスタンス）を再採用。v19 の残課題 2 点の解:
//    ① 彫刻が出ない → **実 MI からテクスチャパラメータを読んでマスク MID へ注入**（v10.3 の教訓 =
//       コンポーネント側 SetMaterial は既に踏襲）② 中央隙間 → **常に少し開いている**（Ajar 3.5m ×2 =
//       奥の目の光が漏れる）演出で吸収。マスク材が使えない場合は 🔴 を出して**片開きスライド**へ退避。
void AXGearF1GameMode::TickGateKing(float Dt)
{
	const float Rem = SessionRemaining();
	if (Rem < 0.f)
	{
		return;
	}
	// ---- v30 不具合32: 扉+目+灯の個別 OFF（未出現なら出さない・出現済みは隠す/戻す）----
	//    ライトはアクタの子コンポーネント（扉の灯 3 基 / EyeGlow）なので、アクタの hidden で
	//    照明ごと消える。1 へ戻せばその場で再表示（Ric が体感の A/B を自分で取れる）。
	if (GXGearKingGateFx == 0)
	{
		if (!bKingFxHidden)
		{
			bKingFxHidden = true;
			for (AActor* KA : {GateActor.Get(), GateActorR.Get(), EyeActor.Get()})
			{
				if (KA)
				{
					KA->SetActorHiddenInGame(true);
				}
			}
			if (UPointLightComponent* L = EyeGlow.Get())
			{
				L->SetVisibility(false);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 扉/目/灯 OFF（xgear.KingGateFx 0 — 1 で再表示。出現前なら出さない）"));
		}
		return;
	}
	if (bKingFxHidden)
	{
		bKingFxHidden = false;
		for (AActor* KA : {GateActor.Get(), GateActorR.Get(), EyeActor.Get()})
		{
			if (KA)
			{
				KA->SetActorHiddenInGame(false);
			}
		}
		if (UPointLightComponent* L = EyeGlow.Get())
		{
			L->SetVisibility(true);
		}
		if (AActor* AR2 = GateActorR.Get())
		{
			AR2->SetActorHiddenInGame(!bGateMasked);   // 退避（片開き）中の右半分は隠したまま
		}
		UE_LOG(LogTemp, Warning, TEXT("[KING] 扉/目/灯 再表示（xgear.KingGateFx 1）"));
	}
	const float T = SES_TotalSec - Rem;
	const float AppearAt = (GXGearKingTestSec > 0.f) ? GXGearKingTestSec : KING_GateAppearSec;
	const float SeamAt = AppearAt + (KING_GateSeamSec - KING_GateAppearSec);

	// ---- 段階1: 天に現れる（無音・当たり判定なし・移動に一切干渉しない）----
	if (GateStage == 0 && T >= AppearAt)
	{
		UStaticMesh* Gate = nullptr;
		TArray<FAssetData> Found;
		if (IAssetRegistry* AR = IAssetRegistry::Get())
		{
			AR->GetAssetsByPath(FName(TEXT("/Game/XGear/AI/KING_GATE_01")), Found, true);
		}
		UMaterialInterface* MI = nullptr;
		for (const FAssetData& A : Found)
		{
			if (!Gate && A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh")))
			{
				Gate = Cast<UStaticMesh>(A.GetAsset());
			}
			if (!MI && A.AssetClassPath.GetAssetName() == FName(TEXT("MaterialInstanceConstant")))
			{
				MI = Cast<UMaterialInterface>(A.GetAsset());
			}
		}
		GateStage = 4;   // 資産が無ければ以後何もしない（探し続けない）
		if (!Gate)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 扉: KING_GATE_01 が未インポート → 02_import_ai_assets.py。今回は出さない"));
			return;
		}
		const FVector Loc(KING_GateDistM * M2CM, 0.f, KING_GateSkyZM * M2CM);
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AStaticMeshActor* A = GetWorld()->SpawnActor<AStaticMeshActor>(
			AStaticMeshActor::StaticClass(), Loc, FRotator(0.f, -90.f, 0.f), SP);
		// 🔴 conform（Y −90°）で彫刻面は規約の前方 −Y に載っている。中央広場（−X 側）へ
		//    向けるには Yaw −90°。実測: Yaw 180 では**側面（薄い板）しか見えなかった**
		if (!A)
		{
			return;
		}
		A->SetMobility(EComponentMobility::Movable);
		UStaticMeshComponent* M = A->GetStaticMeshComponent();
		M->SetStaticMesh(Gate);
		// 実測 raw 全高 0.980 → 120m（docs/30 §4.1c の等倍 ×122.45）
		M->SetWorldScale3D(FVector(KING_GateHeightM2 / 0.980f));
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 移動に干渉しない（§4.1）
		M->SetCastShadow(false);
		if (MI)
		{
			M->SetMaterial(0, MI);   // 🔴 v10.3 の教訓: 材は**コンポーネント側**で差す
		}
		// 🔴 v25 実見の是正: 扉は**太陽光でしか見えていなかった**。停電と同時に出す設計にした
		//    途端、太陽 0 の 10 秒間は**真っ暗で何も無いのと同じ**になる（撮影で確認）。
		//    → 自前の灯を 3 基、面の手前に置く。XG_ENVLIGHT を付けない = 停電の減光対象外。
		//
		// 🔴 盤面を明るくしないことを**測定ではなく構造で**保証する（ライティングチャンネル）。
		//    初版は「地上まで 180m あるので到達半径 180m なら届かない」と書いたが、**誤り**だった
		//    （最下段の灯は z=139m にあり、半径 180m は地面に届く）。画素統計で確かめようとしたが
		//    陽性対照（柱を 3 倍に増やす）でも指標が動かず、**検出力が無い検査**だと判った。
		//    → 灯は **ch2 のみ**、扉は **ch0+ch2**。他の一切を照らせない = 演出のために公平性を売らない。
		M->SetLightingChannels(true, false, true);
		for (int32 i = 0; i < 3; ++i)
		{
			UPointLightComponent* GL = NewObject<UPointLightComponent>(
				A, *FString::Printf(TEXT("GateLit%d"), i));
			if (!GL)
			{
				continue;
			}
			GL->SetupAttachment(M);
			GL->SetUsingAbsoluteLocation(true);   // 親のスケール（×122）を相対位置に掛けさせない
			GL->RegisterComponent();
			GL->SetWorldLocation(Loc + FVector(-KING_GateLightOffM * M2CM, 0.f,
			                                   (float(i) - 1.f) * KING_GateHeightM2 * 0.34f * M2CM));
			GL->SetIntensity(KING_GateLightLm);
			GL->SetAttenuationRadius(KING_GateLightRM * M2CM);
			GL->SetLightColor(FLinearColor(0.70f, 0.30f, 1.0f).ToFColor(true));
			GL->SetCastShadows(false);
			GL->SetLightingChannels(false, false, true);   // 🔴 扉だけを照らす（盤面に漏れない）
		}
		// ---- v29 開扉: 2 枚目（右半分）+ 左右マスク MID。テクスチャは実 MI から注入 ----
		AStaticMeshActor* A2 = GetWorld()->SpawnActor<AStaticMeshActor>(
			AStaticMeshActor::StaticClass(), Loc, FRotator(0.f, -90.f, 0.f), SP);
		UMaterialInterface* MaskBase = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_KingGateMask.M_KingGateMask"));
		bool bMasked = false;
		if (A2)
		{
			A2->SetMobility(EComponentMobility::Movable);
			UStaticMeshComponent* M2 = A2->GetStaticMeshComponent();
			M2->SetStaticMesh(Gate);
			M2->SetWorldScale3D(FVector(KING_GateHeightM2 / 0.980f));
			M2->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			M2->SetCastShadow(false);
			M2->SetLightingChannels(true, false, true);
			if (MaskBase)
			{
				UMaterialInstanceDynamic* MidL = UMaterialInstanceDynamic::Create(MaskBase, this);
				UMaterialInstanceDynamic* MidR = UMaterialInstanceDynamic::Create(MaskBase, this);
				UTexture* TexB = nullptr;
				UTexture* TexN = nullptr;
				if (UMaterialInstanceConstant* MIC = Cast<UMaterialInstanceConstant>(MI))
				{
					MIC->GetTextureParameterValue(
						FHashedMaterialParameterInfo(TEXT("BaseColorTex")), TexB);
					MIC->GetTextureParameterValue(
						FHashedMaterialParameterInfo(TEXT("NormalTex")), TexN);
				}
				for (UMaterialInstanceDynamic* Mid : { MidL, MidR })
				{
					if (!Mid)
					{
						continue;
					}
					if (TexB)
					{
						Mid->SetTextureParameterValue(TEXT("BaseColorTex"), TexB);
					}
					if (TexN)
					{
						Mid->SetTextureParameterValue(TEXT("NormalTex"), TexN);
					}
					Mid->SetScalarParameterValue(TEXT("Roughness"), 0.90f);
					Mid->SetScalarParameterValue(TEXT("Metallic"), 0.f);
					Mid->SetScalarParameterValue(TEXT("MaskCenter"), 0.f);
				}
				if (MidL && MidR)
				{
					MidL->SetScalarParameterValue(TEXT("MaskDir"), -1.f);
					MidR->SetScalarParameterValue(TEXT("MaskDir"), +1.f);
					M->SetMaterial(0, MidL);
					M2->SetMaterial(0, MidR);
					bMasked = true;
				}
			}
			if (!bMasked)
			{
				// 🔴 退避: マスク不成立 → 右半分は非表示・単扉の片開きスライド（開いたことは伝わる）
				UE_LOG(LogTemp, Error,
				       TEXT("[KING] 🔴 マスク材が使えない（M_KingGateMask/テクスチャ）→ 片開きスライドへ退避"));
				A2->SetActorHiddenInGame(true);
				if (MI)
				{
					M2->SetMaterial(0, MI);
				}
			}
			// Ajar: 常に少し開いている（奥の目の光が漏れる）
			A->SetActorLocation(Loc + FVector(0.f, -KING_GateAjarM * M2CM, 0.f));
			A2->SetActorLocation(Loc + FVector(0.f, +KING_GateAjarM * M2CM, 0.f));
		}
		GateActor = A;
		GateActorR = A2;
		bGateMasked = bMasked;
		GateStage = 1;
		GateT = 0.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 扉 出現: 天 z=%.0fm 全高 %.0fm mat=%s 自前の灯 3 基（%.0f lm / 半径 %.0fm）"
		            "— 当たり判定なし・停電の減光対象外（暗転中でも見える）"),
		       KING_GateSkyZM, KING_GateHeightM2, MI ? *MI->GetName() : TEXT("既定"),
		       KING_GateLightLm, KING_GateLightRM);
		return;
	}
	if (GateStage == 1 && T >= SeamAt)
	{
		GateStage = 2;
		GateT = 0.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 扉 予告: 中央の縦シームが光る（%.1fs）— **開く合図**"), KING_GateSeamDur);
	}
	// ---- 段階2: シームが光る（可読性のための予告。扉は無害なので §2b.2 の要件外）----
	if (GateStage == 2)
	{
		GateT += Dt;
		if (AActor* A = GateActor.Get())
		{
			const float K = FMath::Clamp(GateT / KING_GateSeamDur, 0.f, 1.f);
			const FVector C = A->GetActorLocation();
			// 縦シームの光（製品テレグラフ = Guardian の予測リングと同じ例外扱い）
			DrawDebugLine(GetWorld(), C - FVector(0, 0, KING_GateHeightM2 * 0.5f * M2CM),
			              C + FVector(0, 0, KING_GateHeightM2 * 0.5f * M2CM),
			              FColor(190, 80, 255), false, -1.f, 0, 6.f + 18.f * K);
		}
		if (GateT >= KING_GateSeamDur)
		{
			GateStage = 3;
			GateT = 0.f;
			// ---- v29 段階3: **開扉**（割れない。目は開きながら奥に現れる）----
			SpawnKingEye();
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 🔴 扉 開扉開始（%.1fs / 片側 %.0fm%s）— 開口部から**目**が覗く。"
			            "以後 t=%.0fs から視線が 1 位を追う"),
			       KING_GateOpenSec, KING_GateOpenM,
			       bGateMasked ? TEXT("") : TEXT("・退避 = 片開き"), KING_GazeStartSec);
		}
	}
	// ---- v29 段階3: 開扉アニメ（destroyed ではなく opened = 扉は残り続ける）----
	if (GateStage == 3)
	{
		GateT += Dt;
		const float K = FMath::Clamp(GateT / KING_GateOpenSec, 0.f, 1.f);
		const float Ease = 1.f - FMath::Square(1.f - K);   // ease-out（重い石扉の減速）
		const float OffCm = (KING_GateAjarM + (KING_GateOpenM - KING_GateAjarM) * Ease) * M2CM;
		const FVector Base(KING_GateDistM * M2CM, 0.f, KING_GateSkyZM * M2CM);
		if (AActor* AL = GateActor.Get())
		{
			AL->SetActorLocation(Base + FVector(0.f, -OffCm, 0.f));
		}
		if (AActor* AR = GateActorR.Get())
		{
			AR->SetActorLocation(Base + FVector(0.f, +OffCm, 0.f));
		}
		if (K >= 1.f)
		{
			GateStage = 4;
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 扉 開扉完了（開口 %.0fm）— 扉は残り続け、**王は扉の向こうに居る**"),
			       2.f * KING_GateOpenM);
		}
	}
}

// ================= v21 M-3 取り込まれた者（裁定 K-9c）================================
// 🔴 グローバルは 1 つだけ（徘徊機体側から読むため）。既定 OFF = 実プレイの序盤は不変。
static bool GXGearThrallActive = false;
XGEAR5_API bool XGearIsThrallActive() { return GXGearThrallActive; }
// 陰性対照（docs/13 §12.1 ①）: 0 にすると取り込みが起きない。
// 「接近率」が動かないことを示せば、指標が取り込みを測っていることの証明になる。
static int32 GXGearKingThrall = 1;
static FAutoConsoleVariableRef CVarXGearKingThrall(
	TEXT("xgear.KingThrall"), GXGearKingThrall,
	TEXT("1 = enable the thrall conversion (default), 0 = negative control (metric must stay ~50%)"));

void AXGearF1GameMode::TickThrall(float Dt)
{
	const float Rem = SessionRemaining();
	if (Rem < 0.f)
	{
		return;
	}
	const float T = SES_TotalSec - Rem;
	const float At = (GXGearKingTestSec > 0.f) ? GXGearKingTestSec + 12.f : KING_ThrallSec;

	if (GXGearKingThrall != 0 && !bThrallFired && T >= At)
	{
		bThrallFired = true;
		GXGearThrallActive = true;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (It->MobState != EMobState::Dead)
			{
				It->MakeThrall();
				++ThrallCount;
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 🔴 取り込み 発動（t=%.0fs）: PE %d 体が変質 / 徘徊機体は FLEE を捨てて HUNT 固定。"
		            "**逃げ回っていたものが逃げなくなる** = 狩る側と狩られる側が反転する"), T, ThrallCount);
	}

	// ---- 機械検証（docs/13 §12 の 4 条件）------------------------------------------
	//  指標 = **PE のうち「自機へ近づいた」割合**。無作為なら ~50%、取り込み後は高くなる。
	//  ③上下限: 50% 付近が下限（変化なし）/ **ちょうど 100% は出来すぎとして疑う**
	//  ④感度: 取り込み前後で実際に動く（A/B は xgear.KingThrall 0 で取る）
	ThrallLogT += Dt;
	if (ThrallLogT < 5.f)
	{
		return;
	}
	ThrallLogT = 0.f;
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;   // ②偽陽性を出さない: 測れないときは報告しない
	}
	// 🔴 指標の是正（docs/13 §12 ④）: 初版は「自機との距離が縮んだか」で測ったが、
	//    **自機の移動速度に汚染される**（自機が 20m/s で逃げれば、向かってきていても距離は開く）。
	//    実測でも変質後に 0% や 40% が出た。→ **意図を測る**: 個体の移動方向が自機を向いているか。
	int32 N = 0, Toward = 0, Thralls = 0;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (!M || M->MobState == EMobState::Dead)
		{
			continue;
		}
		if (M->IsThrall())
		{
			++Thralls;
		}
		const FVector Now = M->GetActorLocation();
		if (const FVector* Prev = ThrallPrevLoc.Find(M))
		{
			const FVector Step = Now - *Prev;
			if (Step.Size2D() > 30.f)   // 静止している個体は判定に入れない（②偽陽性を出さない）
			{
				++N;
				const FVector To = P->GetActorLocation() - Now;
				if (FVector::DotProduct(Step.GetSafeNormal2D(), To.GetSafeNormal2D()) > 0.5f)
				{
					++Toward;   // 進行方向が自機の方向と 60° 以内
				}
			}
		}
		ThrallPrevLoc.Add(M, Now);
	}
	if (N > 0)
	{
		const float K = float(Toward) / float(N) * 100.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 取り込み検証 t=%.0fs 変質 %d 体 / **自機を向いて移動 %.0f%%**（%d/%d）"
		            " — 無作為なら ~30%%（60° 扇）/ 陰性対照 = xgear.KingThrall 0"),
		       T, Thralls, K, Toward, N);
	}
}

// ================= v25 王の目（docs/30 §4.2）=========================================
// 🔴 扉が割れた**その奥**に現れる（段階設計: 扉 → 割れる → 目が覗く）。
//    受領アセットは 1 メッシュ（瞳の分離なし）なので、**眼球ごと回して注視**する。
void AXGearF1GameMode::SpawnKingEye()
{
	if (bEyeSpawned)
	{
		return;
	}
	bEyeSpawned = true;
	UStaticMesh* EM = nullptr;
	UMaterialInterface* EMat = nullptr;
	TArray<FAssetData> Found;
	if (IAssetRegistry* AR = IAssetRegistry::Get())
	{
		AR->GetAssetsByPath(FName(TEXT("/Game/XGear/AI/KING_EYE_01")), Found, true);
	}
	for (const FAssetData& A : Found)
	{
		if (!EM && A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh")))
		{
			EM = Cast<UStaticMesh>(A.GetAsset());
		}
		if (!EMat && A.AssetClassPath.GetAssetName() == FName(TEXT("MaterialInstanceConstant")))
		{
			EMat = Cast<UMaterialInterface>(A.GetAsset());
		}
	}
	if (!EM)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 目: KING_EYE_01 が未インポート → 02_import_ai_assets.py。今回は出さない"));
		return;
	}
	// 扉があった位置の**奥**（さらに遠く・高く）= 「隔たりの向こうから覗く」
	const FVector Loc(KING_GateDistM * 1.25f * M2CM, 0.f, KING_GateSkyZM * 1.05f * M2CM);
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AStaticMeshActor* A = GetWorld()->SpawnActor<AStaticMeshActor>(
		AStaticMeshActor::StaticClass(), Loc, FRotator(0.f, 180.f, 0.f), SP);
	if (!A)
	{
		return;
	}
	A->SetMobility(EComponentMobility::Movable);
	UStaticMeshComponent* M = A->GetStaticMeshComponent();
	M->SetStaticMesh(EM);
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 干渉しない（合図であって機構ではない）
	M->SetCastShadow(false);
	M->SetLightingChannels(true, false, true);   // ch2 = 目の灯だけが届く専用チャンネル（扉と同じ流儀）
	if (EMat)
	{
		M->SetMaterial(0, EMat);   // v10.3 の教訓: 材はコンポーネント側で
	}
	if (UPointLightComponent* L = NewObject<UPointLightComponent>(A, TEXT("EyeGlow")))
	{
		L->SetupAttachment(M);
		// 🔴 v25 実見の是正: 灯を**球の中心**に置いていたため外面が照らされず、
		//    「鈍い灰色の球」に見えていた（撮影で確認）。手前に出して面を起こす。
		//    絶対位置にするのは、注視の旋回（SetActorRotation）で灯まで回さないため。
		L->SetUsingAbsoluteLocation(true);
		L->RegisterComponent();
		L->SetWorldLocation(Loc - FVector(KING_EyeLightOffM * M2CM, 0.f, 0.f));
		L->SetIntensity(KING_EyeGlowLm * GXGearEyeLitMul);
		// v30 不具合32: ×4（=1320m）→ 幾何で必要十分な 330m（ch2 = 目しか照らさないので見た目不変）
		L->SetAttenuationRadius(KING_EyeLightRM * M2CM);
		L->SetLightColor(FLinearColor(0.75f, 0.25f, 1.0f).ToFColor(true));
		L->SetCastShadows(false);
		L->SetLightingChannels(false, false, true);   // 🔴 目だけを照らす（盤面に漏れない）
		EyeGlow = L;
	}
	EyeActor = A;
	EyeT = 0.f;
	UE_LOG(LogTemp, Warning,
	       TEXT("[KING] 🔴 目 出現: 扉の奥 (%.0f,%.0f,%.0f)m 差し渡し %.0fm — 開眼 %.1fs "
	            "mat=%s 灯 %.2e lm（×%.2f）"),
	       Loc.X / M2CM, Loc.Y / M2CM, Loc.Z / M2CM, KING_EyeSpanM, KING_EyeOpenDur,
	       EMat ? *EMat->GetName() : TEXT("🔴 既定（MI が見つからない）"),
	       KING_EyeGlowLm * GXGearEyeLitMul, GXGearEyeLitMul);
}

void AXGearF1GameMode::TickEye(float Dt)
{
	AActor* A = EyeActor.Get();
	if (!A || bKingFxHidden)   // v30: OFF 中は注視・明滅の更新も止める（隠れた灯を毎フレーム触らない）
	{
		return;
	}
	EyeT += Dt;
	// 開眼 = スケールで開く（0 → 実寸）。raw 差し渡し 0.9787 → KING_EyeSpanM
	const float K = FMath::Clamp(EyeT / KING_EyeOpenDur, 0.f, 1.f);
	const float S = (KING_EyeSpanM / 0.9787f) * FMath::InterpEaseOut(0.05f, 1.f, K, 2.f);
	A->GetRootComponent()->SetWorldScale3D(FVector(S));
	// 🔴 注視 = **眼球ごと回す**（瞳が分離していないため）。視線の標的 = 1 位（K-2）
	const AXGearPawn* G = GazeTarget.Get();
	const FVector Look = G ? G->GetActorLocation() : FVector::ZeroVector;
	const FVector To = Look - A->GetActorLocation();
	if (To.SizeSquared() > 1.f)
	{
		// 🔴 `To.Rotation()` はメッシュの **+X** を標的へ向ける。虹彩がどの軸を向いているかは
		//    受領アセット次第で、実測しないと判らない（v25 の実見では**のっぺりした裏面**が見えた）。
		//    → 補正 yaw を CVar にして掃引で決める。docs/13 §4「向きは Transform で直す」の範囲。
		FRotator Want = To.Rotation();
		Want.Yaw += GXGearEyeYawFix;
		A->SetActorRotation(FMath::RInterpConstantTo(A->GetActorRotation(), Want, Dt,
		                                             KING_EyeTurnDeg));
	}
	if (UPointLightComponent* L = EyeGlow.Get())
	{
		// 王の呼吸（M-2 と同じ周期）で明滅 = 同じ存在の一部に見せる
		const float Ph = FMath::Sin(2.f * PI * GetWorld()->GetTimeSeconds() / KING_PulseSec);
		L->SetIntensity(KING_EyeGlowLm * K * (0.75f + 0.25f * Ph));
	}
	if (K >= 1.f && !bEyeLogged)
	{
		bEyeLogged = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 目 開眼 完了 — 以後 1 位を注視し続ける（旋回 %.0f°/s = ゆっくり見る）"),
		       KING_EyeTurnDeg);
	}
}

// ================= v20 M-2 脈打つ床（裁定 K-9b）======================================
// 🔴 管轄はこれまで**不可視の円**でしかなかった。管轄光を呼吸させ、**到達半径を実 JurisdictionR()
//    に追従**させることで、収束期の ×2.8 が「脈打つ光がじわじわ広がってくる」になる。
//    ⚠ 走行面マテリアルの頂点変位（設計の本命）は content 再ビルドを要するため v21 以降。
//       本実装は**光による近似**であり、docs/30 §15.2 の代替であることを明記する。
void AXGearF1GameMode::TickPulse(float Dt)
{
	const float Rem = SessionRemaining();
	if (Rem < 0.f)
	{
		return;
	}
	const float T = SES_TotalSec - Rem;
	const float StartAt = (GXGearKingTestSec > 0.f) ? GXGearKingTestSec : KING_PulseStartSec;
	if (T < StartAt)
	{
		return;
	}
	if (!bPulseInit)
	{
		bPulseInit = true;
		// 管轄中心の近くにある点光源 = 10_build_f2.py が置いた F2_ZONE_*_light
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (!It->bTerritorial)
			{
				continue;
			}
			UPointLightComponent* Best = nullptr;
			float BestD = 1e9f;
			for (TActorIterator<APointLight> Li(GetWorld()); Li; ++Li)
			{
				const float D = FVector::Dist2D(Li->GetActorLocation(), It->PatrolCenter) / M2CM;
				if (D < BestD && D < 20.f)
				{
					BestD = D;
					Best = Li->PointLightComponent;
				}
			}
			if (Best)
			{
				ZoneLights.Add(Best);
				ZoneLightBase.Add(Best->Intensity);
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 脈動 開始: 管轄光 %d 基（周期 %.1fs / 振幅 ±%.0f%% / "
		            "到達半径は実 JurisdictionR に追従）"),
		       ZoneLights.Num(), KING_PulseSec, KING_PulseAmp * 100.f);
	}
	// ---- v30 不具合32: 脈動+半径拡大の個別 OFF（基準の強度・半径 24m へ戻す）----
	if (GXGearKingPulse == 0)
	{
		if (!bPulseOff)
		{
			bPulseOff = true;
			int32 j = 0;
			for (TWeakObjectPtr<UPointLightComponent>& L : ZoneLights)
			{
				if (UPointLightComponent* P = L.Get())
				{
					P->SetIntensity(ZoneLightBase[j]);
					P->SetAttenuationRadius(24.f * M2CM);
				}
				++j;
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 脈動 OFF（xgear.KingPulse 0 — 半径 24m/基準強度へ復帰。1 で再開）"));
		}
		return;
	}
	bPulseOff = false;
	const float Ph = FMath::Sin(2.f * PI * T / KING_PulseSec);
	// 🔴 到達半径を管轄に追従させる = 収束期の ×2.8 が**床の上で見える**。
	// v30 不具合32: ①上限 KING_PulseRadCapM（旧 196m ×3 灯 = 面積 67 倍の GPU 消費）
	// ②2m 刻みで量子化 — SetAttenuationRadius は**ライトプロキシ再生成**なので、収束期の
	//   連続ランプ中に毎フレーム呼ぶと描画スレッドを毎フレーム churn していた（後半悪化の構造）
	const float WantRM = FMath::Floor(
		FMath::Min(FMath::Max(24.f, 70.f * JurMulNow), KING_PulseRadCapM) / 2.f) * 2.f;
	int32 i = 0;
	for (TWeakObjectPtr<UPointLightComponent>& L : ZoneLights)
	{
		if (UPointLightComponent* P = L.Get())
		{
			P->SetIntensity(ZoneLightBase[i] * (1.f + KING_PulseAmp * Ph));
			P->SetAttenuationRadius(WantRM * M2CM);   // 量子化済み = 値が変わった時だけ実仕事
		}
		++i;
	}
}

// ---- v17 UI（docs/16 §9）: HUD が読むための窓口 ---------------------------------------
void AXGearF1GameMode::GetRanking(TArray<FRankRow>& Out, const AXGearPawn* Self) const
{
	Out.Reset();
	// 🔴 母集団は AXGearPawn のみ = **Guardian（AXGearWarden）は構造的に入らない**（Ric 裁定）
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (AXGearPawn* P = *It)
		{
			FRankRow R;
			R.Pawn = P;
			R.Score = P->Score;
			R.bSelf = (P == Self);
			Out.Add(R);
		}
	}
	Out.Sort([](const FRankRow& A, const FRankRow& B) { return A.Score > B.Score; });
	for (int32 i = 0; i < Out.Num(); ++i)
	{
		Out[i].Rank = i + 1;
	}
}

bool AXGearF1GameMode::NextSessionEvent(FString& OutName, float& OutSec) const
{
	const float Rem = SessionRemaining();
	if (Rem < 0.f)
	{
		return false;
	}
	const float T = SES_TotalSec - Rem;   // 経過秒
	struct FEv { const TCHAR* Name; float At; };
	const FEv Evs[] = {
		{ TEXT("弦1 封鎖"), SES_Chord1Sec },
		{ TEXT("弦2 封鎖"), SES_Chord2Sec },
		{ TEXT("収束期"),   SES_ConvergeFrom },
	};
	float Best = 1e9f;
	const TCHAR* BestName = nullptr;
	for (const FEv& E : Evs)
	{
		const float D = E.At - T;
		if (D > 0.f && D < Best)
		{
			Best = D;
			BestName = E.Name;
		}
	}
	if (!BestName || Best > SES_CloseWarnSec)
	{
		return false;   // 予告は 30s 前から（docs/26 §8 SES_CloseWarnSec）= 情報を出しすぎない
	}
	OutName = BestName;
	OutSec = Best;
	return true;
}

void AXGearF1GameMode::NotifyMobKill(AXGearPawn* Killer, int32 DropCrystals, bool bThrall,
                                    const FString& MobKey)
{
	// docs/26 §3a「PE 撃破 = tier に比例」。tier の代理値 = drop 数（1〜6）
	// 【暫定裁定 V12-1】撃破の帰属は **最大ヘイト保持者**（削った者が取る = 蟲毒の漁夫の利と整合）
	if (!Killer || Killer->IsDying())
	{
		return;
	}
	// v21 M-3: 取り込まれた個体は ×KING_ThrallScoreMul（怖いが美味い = 近づく理由を作る）
	// 🔴 v25（Ric 裁定）: **PE は大きさによってスコアが変わる**。tier の代理値ではなく
	//    **差し渡し[m] × SCORE_MobPerSpanM** で決める（「大きいほど高得点」が直感と一致する）。
	//    強化 → 大物を狩れる → スコア、の因果がここで閉じる。
	const float Span = MobSpanM(MobKey);
	const float Pts = Span * SCORE_MobPerSpanM * (bThrall ? KING_ThrallScoreMul : 1.f);
	UE_LOG(LogTemp, Log, TEXT("[SCORE] PE 撃破 %s 差し渡し %.2fm → %.0f 点%s"),
	       *MobKey, Span, Pts, bThrall ? TEXT("（取込 ×2）") : TEXT(""));
	Killer->AddScore(Pts, bThrall ? TEXT("PE(取込)") : TEXT("PE"));
}

void AXGearF1GameMode::SpawnChordWalls(int32 Idx, bool bBlocking)
{
	// Idx 0 = 南北の弦（x≈0 を Y 方向に走る）/ Idx 1 = 東西の弦（y≈0 を X 方向に走る）
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	UMaterialInterface* WallMat = LoadObject<UMaterialInterface>(
		nullptr, TEXT("/Game/XGear/Materials/M_XG_ChordWall.M_XG_ChordWall"));
	for (int32 S = 0; S < 2; ++S)
	{
		const float Sign = (S == 0) ? 1.f : -1.f;
		const FVector Loc = (Idx == 0)
			? FVector(0.f, Sign * CHORD_GateAtM * M2CM, CHORD_WallHM * 0.5f * M2CM)
			: FVector(Sign * CHORD_GateAtM * M2CM, 0.f, CHORD_WallHM * 0.5f * M2CM);
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AStaticMeshActor* W = GetWorld()->SpawnActor<AStaticMeshActor>(
			AStaticMeshActor::StaticClass(), Loc, FRotator::ZeroRotator, SP);
		if (!W)
		{
			continue;
		}
		UStaticMeshComponent* MC = W->GetStaticMeshComponent();
		MC->SetMobility(EComponentMobility::Movable);
		if (Cube)
		{
			MC->SetStaticMesh(Cube);
		}
		if (WallMat)
		{
			MC->SetMaterial(0, WallMat);
		}
		// 予告中は薄い板（当たらない）→ 封鎖時に厚く + ブロック
		const float ThickM = bBlocking ? 1.6f : 0.5f;
		const FVector Scale = (Idx == 0)
			? FVector(CHORD_HalfWM * 2.f / 1.f, ThickM, CHORD_WallHM)
			: FVector(ThickM, CHORD_HalfWM * 2.f / 1.f, CHORD_WallHM);
		MC->SetWorldScale3D(Scale);
		MC->SetCollisionEnabled(bBlocking ? ECollisionEnabled::QueryAndPhysics
		                                  : ECollisionEnabled::NoCollision);
		W->Tags.Add(FName(TEXT("XG_WALL")));
		// 発光警告（30 秒前から光り、封鎖後は点灯し続ける）
		UPointLightComponent* L = NewObject<UPointLightComponent>(W, TEXT("WarnLight"));
		L->SetupAttachment(MC);
		L->RegisterComponent();
		L->SetRelativeLocation(FVector(0.f, 0.f, 0.6f));
		L->SetIntensity(bBlocking ? 9000.f : 5000.f);
		L->SetAttenuationRadius(30.f * M2CM);
		L->SetLightColor(FLinearColor(1.0f, 0.12f, 0.30f).ToFColor(true));
		L->SetCastShadows(false);
		ChordWalls[Idx].Add(W);
	}
}

void AXGearF1GameMode::CloseChord(int32 Idx)
{
	// 予告用の薄板を捨て、ブロックする壁へ置き換える
	for (TWeakObjectPtr<AActor>& W : ChordWalls[Idx])
	{
		if (W.IsValid())
		{
			W->Destroy();
		}
	}
	ChordWalls[Idx].Empty();
	SpawnChordWalls(Idx, true);
	bChordClosed[Idx] = true;

	// 🔴 閉じ込め即死の禁止（Ric 指示）: 封鎖時に弦内に居た機体は外周側へ押し出す
	int32 NPush = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsDying())
		{
			continue;
		}
		const FVector L = P->GetActorLocation();
		const float Along = (Idx == 0) ? L.Y / M2CM : L.X / M2CM;
		const float Across = (Idx == 0) ? L.X / M2CM : L.Y / M2CM;
		if (FMath::Abs(Across) > CHORD_HalfWM || FMath::Abs(Along) > CHORD_GateAtM)
		{
			continue;   // 弦の外
		}
		const float Sign = (Along >= 0.f) ? 1.f : -1.f;
		const FVector To = (Idx == 0)
			? FVector(L.X, Sign * CHORD_PushToM * M2CM, L.Z)
			: FVector(Sign * CHORD_PushToM * M2CM, L.Y, L.Z);
		P->SetActorLocation(To, false, nullptr, ETeleportType::TeleportPhysics);
		const FVector Dir = (Idx == 0) ? FVector(0.f, Sign, 0.f) : FVector(Sign, 0.f, 0.f);
		P->ApplyClashKnockback(Dir, CHORD_PushMps);
		++NPush;
		UE_LOG(LogTemp, Warning,
		       TEXT("[SESSION] 押し出し %s（弦%d 内に居た → 外周 %.0fm へ / 閉じ込め即死は禁止）"),
		       *P->GetName(), Idx + 1, CHORD_PushToM);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[SESSION] 弦%d 封鎖（%s / 壁 %d 枚・押し出し %d 体）t=%.0fs"),
	       Idx + 1, Idx == 0 ? TEXT("南北") : TEXT("東西"), ChordWalls[Idx].Num(), NPush,
	       SessionTime());
}

// 🔴 実測: SpawnActor は **BeginPlay をその場で走らせる**ため、後から SpawnTag を代入しても
//    ログには既定値が出る（v12 初回ランで JURBOUND が CHORD と記録された）。
//    → SpawnActorDeferred で **タグを設定してから FinishSpawning** する。
void AXGearF1GameMode::SpawnOrbAt(const FVector& Loc, const FString& Tag, float LifeSec)
{
	const FTransform TF(FRotator::ZeroRotator, Loc);
	if (AXGearOrb* O = GetWorld()->SpawnActorDeferred<AXGearOrb>(
			AXGearOrb::StaticClass(), TF, nullptr, nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
	{
		O->SpawnTag = Tag;
		O->LifeSec = LifeSec;
		// v25: 定期湧きは廃止したので、残る全てのオーブは**一度きり**
		O->bOneShot = (Tag == TEXT("DROP") || Tag == TEXT("SEED"));
		O->FinishSpawning(TF);
	}
}

void AXGearF1GameMode::SpawnMineAt(const FVector& Loc, const FString& Tag)
{
	const FTransform TF(FRotator::ZeroRotator, Loc);
	if (AXGearMine* M = GetWorld()->SpawnActorDeferred<AXGearMine>(
			AXGearMine::StaticClass(), TF, nullptr, nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
	{
		M->SpawnTag = Tag;
		M->FinishSpawning(TF);
	}
}

// 🔴 v25 経済の再設計（Ric 指示）: オーブは**執行のドロップ**。定期湧きは廃止した。
//    設計意図 = 「強化したければ誰かが執行された現場へ行くしかない。
//    執行が起きた場所には Guardian が居る = 死体に近づくと自分も死ぬ」（docs/27 §2c の完成形）
void AXGearF1GameMode::DropOrbsAt(const FVector& Loc, int32 EvoStage, const TCHAR* Why)
{
	// v29 改訂4: 40〜50% へ削減（evo 比例は維持・係数半減）。evo1=1 / evo2=1 / evo3=2（旧 2/3/4）
	const int32 N = ORB_DropBase
		+ FMath::FloorToInt(ORB_DropPerEvoF * FMath::Max(0, EvoStage - 1));
	for (int32 i = 0; i < N; ++i)
	{
		const float A = 2.f * PI * i / FMath::Max(N, 1);
		const float R = ORB_DropSpreadM * M2CM * (i == 0 ? 0.f : 1.f);
		SpawnOrbAt(FVector(Loc.X + R * FMath::Cos(A), Loc.Y + R * FMath::Sin(A),
		                   Loc.Z + 2.4f * M2CM), TEXT("DROP"), ORB_DropLifeSec);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[ORB] 🔴 執行ドロップ %d 個（%s / evo%d / 寿命 %.0fs）at (%.0f,%.0f)m "
	            "— 拾いに行くと執行の現場へ入ることになる"),
	       N, Why, EvoStage, ORB_DropLifeSec, Loc.X / M2CM, Loc.Y / M2CM);

	// ---- v29 改訂4: 執行の閃光（Ric「フィールド全体へ場所を知らしめ、機体が群がることを誘導」）----
	// 🔴 白 = デスボックスの言語（turf ball の**自機色・細い定常柱**とは 色/太さ/持続 で差別化 = docs/16）。
	//    全員に等しく見える情報 = §2.1「世界の側を変える」に属し、計器は嘘をつかない。
	// v30: xgear.ExecFlash 0 で閃光+白柱を出さない（不具合32 の切り分け/応急。経済は不変）
	if (GXGearExecFlash != 0)
	{
		FActorSpawnParameters FSP;
		FSP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (APointLight* FL = GetWorld()->SpawnActor<APointLight>(
			APointLight::StaticClass(), Loc + FVector(0, 0, 800.f), FRotator::ZeroRotator, FSP))
		{
			FL->SetMobility(EComponentMobility::Movable);
			if (UPointLightComponent* PC2 = FL->PointLightComponent)
			{
				PC2->SetIntensity(EXEC_FlashLm);
				PC2->SetAttenuationRadius(EXEC_FlashRM * M2CM);
				PC2->SetLightColor(FColor(255, 244, 235));
				PC2->SetCastShadows(false);
			}
			FL->SetLifeSpan(EXEC_FlashSec);
		}
		if (AStaticMeshActor* Col = GetWorld()->SpawnActor<AStaticMeshActor>(
			AStaticMeshActor::StaticClass(), Loc + FVector(0, 0, EXEC_ColumnHM * 0.5f * M2CM),
			FRotator::ZeroRotator, FSP))
		{
			Col->SetMobility(EComponentMobility::Movable);
			UStaticMeshComponent* CM = Col->GetStaticMeshComponent();
			if (UStaticMesh* Cyl = LoadObject<UStaticMesh>(
				nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
			{
				CM->SetStaticMesh(Cyl);
			}
			CM->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			CM->SetWorldScale3D(FVector(1.8f, 1.8f, EXEC_ColumnHM));
			if (UMaterialInstanceDynamic* WMid = XGearMakeGlowMid(
				Col, FLinearColor(1.f, 0.96f, 0.92f), 3.2f))
			{
				CM->SetMaterial(0, WMid);
			}
			Col->SetLifeSpan(EXEC_ColumnSec);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[ORB] 執行閃光 at (%.0f,%.0f)m（%.1e lm / 半径 %.0fm %.1fs → 白柱 %.0fm %.1fs）"),
		       Loc.X / M2CM, Loc.Y / M2CM, EXEC_FlashLm, EXEC_FlashRM, EXEC_FlashSec,
		       EXEC_ColumnHM, EXEC_ColumnSec);
	}
}

void AXGearF1GameMode::SpawnEconomy()
{
	bEconomySpawned = true;
	int32 NOrb = 0, NMine = 0;
	// ① 管轄内（中立には湧かない = 危険地帯へ行く動機の物理化 / docs/27 E-3）
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (!It->bTerritorial)
		{
			continue;
		}
		const FVector C = It->PatrolCenter;
		for (int32 k = 0; k < 2; ++k)
		{
			const float Ang = (k == 0) ? 0.6f : 3.6f;
			const FVector L(C.X + FMath::Cos(Ang) * ORB_JurInsetM * M2CM,
			                C.Y + FMath::Sin(Ang) * ORB_JurInsetM * M2CM,
			                C.Z + 2.2f * M2CM);
			// 🔴 v25: 管轄内の定期湧きは**廃止**（Ric「球体が多すぎてステージの雰囲気を崩す」）。
			//    オーブは執行のドロップのみ = DropOrbsAt()。
			//    ただし**開始時の最小配置だけ残す**（執行が起きるまで進化経路がゼロになるのを防ぐ保険）。
			if (SeedOrbs < ORB_SeedCount)
			{
				++SeedOrbs;
				SpawnOrbAt(L, TEXT("SEED"), 0.f);
				++NOrb;   // 🔴 実際に置いた時だけ数える（置かないのに数えると検収ログが嘘をつく）
			}
		}
		// 管轄境界の機雷（境界を跨ぐ瞬間が最も危ない = 蟲毒）
		for (int32 k = 0; k < 3; ++k)
		{
			const float Ang = 1.0f + k * 2.1f;
			const float R = It->JurisdictionR() * 0.98f;
			SpawnMineAt(FVector(C.X + FMath::Cos(Ang) * R * M2CM,
			                    C.Y + FMath::Sin(Ang) * R * M2CM, C.Z + 1.2f * M2CM),
			            TEXT("JURBOUND"));
			++NMine;
		}
	}
	// ② 塔頂上（開空帯 60m 超 = 登坂コミットの対価）。塔の航路点タグから最高点を採る
	FVector Top(0.f, 0.f, -1.f);
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(FName(TEXT("XG_TWRWP"))) && It->GetActorLocation().Z > Top.Z)
		{
			Top = It->GetActorLocation();
		}
	}
	if (Top.Z > SCORE_TowerTopM * 0.5f * M2CM)
	{
		// v25: 塔頂上の定期湧きも廃止（同上）— 置かないので数えない
	}
	// ③ 弦の出入口付近の機雷（封鎖前の近道はうまいが危ない）
	for (int32 i = 0; i < 2; ++i)
	{
		for (int32 s = 0; s < 2; ++s)
		{
			const float Sign = (s == 0) ? 1.f : -1.f;
			const FVector L = (i == 0)
				? FVector(0.f, Sign * (CHORD_GateAtM - 8.f) * M2CM, 1.2f * M2CM)
				: FVector(Sign * (CHORD_GateAtM - 8.f) * M2CM, 0.f, 1.2f * M2CM);
			SpawnMineAt(L, TEXT("CHORD"));
			++NMine;
		}
	}
	// ④ 寄生（E-1）: **外周ループ上**に置く = 走っていると拾ってしまう（避けるか担ぐかの選択）
	int32 NPara = 0;
	for (int32 i = 0; i < PARA_FieldCount; ++i)
	{
		const float Ang = (2.f * PI * i) / FMath::Max(1, PARA_FieldCount) + 0.4f;
		const float R = 118.f;
		const FTransform TF(FRotator::ZeroRotator,
		                    FVector(FMath::Cos(Ang) * R * M2CM, FMath::Sin(Ang) * R * M2CM, 2.0f * M2CM));
		if (AXGearParasite* PA = GetWorld()->SpawnActorDeferred<AXGearParasite>(
				AXGearParasite::StaticClass(), TF, nullptr, nullptr,
				ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
		{
			PA->SpawnTag = TEXT("LOOP");
			PA->FinishSpawning(TF);
			++NPara;
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[SESSION] 経済オブジェクト配置: オーブ %d 個（**開始時の最小配置のみ**"
	            "／定期湧きは廃止・以後は執行のドロップ）/ 機雷 %d 個（弦+管轄境界）"
	            "/ 寄生 %d 個（外周ループ）"),
	       NOrb, NMine, NPara);
}

void AXGearF1GameMode::TickLaps(float Dt)
{
	// ラップボーナス（docs/26 §3c の副次採用）: 原点まわりの角度を累積し 1 周ごとに加点
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsDying())
		{
			continue;
		}
		const FVector L = P->GetActorLocation();
		if (FVector(L.X, L.Y, 0.f).Size() / M2CM < 60.f)
		{
			continue;   // 中央付近は角度が暴れるので数えない
		}
		const float Ang = FMath::Atan2(L.Y, L.X);
		float* Prev = LapAngle.Find(P);
		if (!Prev)
		{
			LapAngle.Add(P, Ang);
			P->LapAccum = 0.f;
			continue;
		}
		float D = Ang - *Prev;
		while (D > PI) { D -= 2.f * PI; }
		while (D < -PI) { D += 2.f * PI; }
		*Prev = Ang;
		P->LapAccum += D;
		if (FMath::Abs(P->LapAccum) >= 2.f * PI)
		{
			P->LapAccum = 0.f;
			P->AddLap();          // Pawn 側でカウント + ラップボーナス（[SCORE] ログ込み）
		}
	}
}


// ===== v14 C-1 停電（docs/27 §C-1）=====================================================
// フィールドの光が 10 秒消え、**機体の光だけが残る**。誰がどこに居るかが機体光だけで読める世界。
// 🔴 消さないもの: 機体の発光・前照灯・**封鎖壁**（見えない壁は理不尽 = 閉じ込め即死の禁止の精神）。
// 🔴 発火はフェーズ遷移そのものではなく **+BLK_DelaySec**。壁が閉じるのを先に見せてから暗くする。
void AXGearF1GameMode::ApplyBlackout(float K)
{
	K = FMath::Clamp(K, 0.f, 1.f);
	if (FMath::IsNearlyEqual(K, AppliedBlkK, 0.005f))
	{
		return;
	}
	AppliedBlkK = K;
	int32 NLight = 0, NMesh = 0, NOrb = 0, NMine = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* A = *It;
		if (!A->Tags.Contains(FName(TEXT("XG_ENVLIGHT"))))
		{
			continue;
		}
		if (ULightComponent* LC = A->FindComponentByClass<ULightComponent>())
		{
			if (BlkBaseLux.FindOrAdd(A, -1.f) < 0.f)
			{
				BlkBaseLux[A] = LC->Intensity;   // 初回に素の強度を控える（戻すときの真値）
			}
			LC->SetIntensity(BlkBaseLux[A] * K);
			++NLight;
		}
		else
		{
			A->SetActorHiddenInGame(K <= 0.02f);   // 走路エッジライン等の発光メッシュ
			++NMesh;
		}
	}
	for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
	{
		It->SetEnvLightDim(K);
		++NOrb;
	}
	for (TActorIterator<AXGearMine> It(GetWorld()); It; ++It)
	{
		It->SetEnvLightDim(K);
		++NMine;
	}
	// 環境光（太陽・スカイライト）も落とす。フォグは残す = 機体光の光条が際立つ
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
	{
		if (UDirectionalLightComponent* DC = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			if (BlkSunLux < 0.f) { BlkSunLux = DC->Intensity; }
			DC->SetIntensity(BlkSunLux * K);
		}
	}
	for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It)
	{
		if (USkyLightComponent* SC = It->GetLightComponent())
		{
			if (BlkSkyLux < 0.f) { BlkSkyLux = SC->Intensity; }
			SC->SetIntensity(BlkSkyLux * K);
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[BLACKOUT] 減光 ×%.2f を適用（環境ライト %d / 発光メッシュ %d / オーブ %d / 機雷 %d "
	            TEXT("/ 太陽 %.2f→%.2f）— 機体光・前照灯・封鎖壁は対象外")),
	       K, NLight, NMesh, NOrb, NMine, BlkSunLux, BlkSunLux * K);
}

void AXGearF1GameMode::TickBlackout(float Dt)
{
	const float T = SessionTime();
	// 発火判定（フェーズ遷移 + 遅延）
	const float At[2] = {BLK_At1Sec + BLK_DelaySec, BLK_At2Sec + BLK_DelaySec};
	if (BlackoutIdx < 2 && BlackoutT < 0.f && BlackoutRecT <= 0.f && T >= At[BlackoutIdx])
	{
		BlackoutT = BLK_DurSec;
		++BlackoutCount;
		UE_LOG(LogTemp, Warning,
		       TEXT("[BLACKOUT] 第%d回 開始 t=%.0fs（%s の開始 +%.0fs / %.0fs 間）"
		            TEXT(" — 場の光が消える。残るのは機体の光だけ")),
		       BlackoutIdx + 1, T, BlackoutIdx == 0 ? TEXT("圧縮期") : TEXT("収束期"),
		       BLK_DelaySec, BLK_DurSec);
		++BlackoutIdx;
		// v15 検収: 停電中に自機が何をしたかを差分で拾う（計測のみ）
		if (APlayerController* BPC = GetWorld()->GetFirstPlayerController())
		{
			if (AXGearPawn* BP = Cast<AXGearPawn>(BPC->GetPawn()))
			{
				BlkScore0 = BP->Score;
				BlkStealth0 = BP->StealthUses;
			}
		}
		ApplyBlackout(0.f);
		return;
	}
	if (BlackoutT >= 0.f)
	{
		BlackoutT -= Dt;
		if (BlackoutT <= 0.f)
		{
			BlackoutT = -1.f;
			BlackoutRecT = BLK_RecoverSec;
			if (APlayerController* BPC = GetWorld()->GetFirstPlayerController())
			{
				if (AXGearPawn* BP = Cast<AXGearPawn>(BPC->GetPawn()); BP && BlkScore0 >= 0.f)
				{
					BP->BlkScoreGain += FMath::Max(0.f, BP->Score - BlkScore0);
					BP->BlkStealthUses += (BP->StealthUses - BlkStealth0);
					UE_LOG(LogTemp, Warning,
					       TEXT("[BLACKOUT] 暗転中の自機: スコア +%.0f / 消灯 %d 回 / 交戦 %d 回"),
					       BP->Score - BlkScore0, BP->StealthUses - BlkStealth0, BP->BlkClashes);
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[BLACKOUT] 復帰開始（%.1fs かけて点滅しながら戻る）"),
			       BLK_RecoverSec);
		}
		return;
	}
	if (BlackoutRecT > 0.f)
	{
		BlackoutRecT = FMath::Max(0.f, BlackoutRecT - Dt);
		const float U = 1.f - BlackoutRecT / BLK_RecoverSec;          // 0→1
		// 点滅しながら戻る: 立ち上がりに矩形のちらつきを重ねる（蛍光灯の再点灯）
		const float Flicker = (U < 0.75f && FMath::Fmod(U * 9.f, 1.f) < 0.45f) ? 0.f : 1.f;
		ApplyBlackout(U * U * Flicker);
		if (BlackoutRecT <= 0.f)
		{
			// 🔴 最終復帰は**許容差を跨がせない**。ApplyBlackout は差が 0.005 未満だと早期 return する
			//    ため、点滅の最後が ×0.9989 だと **0.1% 暗いまま固定される**（読み戻しで実測して発覚）。
			//    「ほぼ戻った」は戻っていない = silent cap。適用済み値を無効化して必ず 1.0 を流す。
			AppliedBlkK = -1.f;
			ApplyBlackout(1.f);
			// 🔴 **読み戻し検証**: 「戻したつもり」を排除する。実際の強度の総和を、
			//    停電前に控えた素の総和と突き合わせる（画素統計は構図と露出に汚染されるため、
			//    復帰の可否はこちらを一次証拠とする / v14 で実際に画素が偽陽性を出した）
			float SumNow = 0.f, SumBase = 0.f;
			int32 NChk = 0, NHidden = 0;
			for (TActorIterator<AActor> It(GetWorld()); It; ++It)
			{
				if (!It->Tags.Contains(FName(TEXT("XG_ENVLIGHT"))))
				{
					continue;
				}
				if (ULightComponent* LC = It->FindComponentByClass<ULightComponent>())
				{
					if (const float* B = BlkBaseLux.Find(*It))
					{
						SumNow += LC->Intensity;
						SumBase += *B;
						++NChk;
					}
				}
				else if (It->IsHidden())
				{
					++NHidden;
				}
			}
			const float Ratio = (SumBase > 0.f) ? SumNow / SumBase : -1.f;
			const bool bOk = (Ratio > 0.99f && Ratio < 1.01f) && NHidden == 0;
			// ⚠ UE_LOG の verbosity はリテラルしか取れない（変数は C2816）→ 分岐で書く
			if (bOk)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[BLACKOUT] 復帰完了（通算 %d 回）— 読み戻し: 環境ライト %d 灯 ")
				       TEXT("%.1f/%.1f lm = **×%.4f** / 未復帰の発光メッシュ %d 体 → OK"),
				       BlackoutCount, NChk, SumNow, SumBase, Ratio, NHidden);
			}
			else
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[BLACKOUT] 🔴 復帰が不完全（通算 %d 回）— 環境ライト %d 灯 ")
				       TEXT("%.1f/%.1f lm = ×%.4f / 未復帰の発光メッシュ %d 体"),
				       BlackoutCount, NChk, SumNow, SumBase, Ratio, NHidden);
			}
		}
	}
}

void AXGearF1GameMode::TickSessionV12(float Dt)
{
	if (IsSessionEnded())
	{
		return;
	}
	const float T = SessionTime();

	if (!bEconomySpawned && T > 1.5f)
	{
		SpawnEconomy();   // Warden の配置が済んでから（BeginPlay 直後は巣が未確定）
	}

	// ---- フェーズ遷移（[SESSION] で機械証明）----
	const ESesPhase Want = (T < SES_GatherEndSec) ? ESesPhase::Gather
		: (T < SES_CompressEndSec ? ESesPhase::Compress : ESesPhase::Converge);
	if (Want != CurPhase)
	{
		const FString PrevName = PhaseName();
		CurPhase = Want;
		UE_LOG(LogTemp, Warning,
		       TEXT("[SESSION] フェーズ → %s（t=%.0fs / 全 %.0fs）%s"),
		       *PhaseName(), T, SES_TotalSec,
		       CurPhase == ESesPhase::Converge ? TEXT("スコア ×2.0・管轄拡大 開始") : TEXT(""));
		// v15 検収（計測のみ）: フェーズ別のスコア推移。「どのフェーズで稼いだ試合か」を後から読む
		if (APlayerController* SPC = GetWorld()->GetFirstPlayerController())
		{
			if (AXGearPawn* SP = Cast<AXGearPawn>(SPC->GetPawn()))
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[ACCEPT] フェーズ区切り %s 終了時 自機スコア %.0f（この区間 +%.0f / EVO %d）"),
				       *PrevName, SP->Score, SP->Score - PhaseScore0, SP->EvoStage);
				PhaseScore0 = SP->Score;
			}
		}
	}

	// ---- 弦の封鎖（予告 → 封鎖）----
	const float CloseAt[2] = {SES_Chord1Sec, SES_Chord2Sec};
	for (int32 i = 0; i < 2; ++i)
	{
		if (!bChordWarned[i] && T >= CloseAt[i] - SES_CloseWarnSec)
		{
			bChordWarned[i] = true;
			SpawnChordWalls(i, false);
			UE_LOG(LogTemp, Warning,
			       TEXT("[SESSION] 弦%d 封鎖予告（%.0fs 後 / 発光警告 %d 枚）t=%.0fs"),
			       i + 1, SES_CloseWarnSec, ChordWalls[i].Num(), T);
		}
		if (!bChordClosed[i] && T >= CloseAt[i])
		{
			CloseChord(i);
		}
	}

	// ---- 収束期: 管轄半径の線形拡大（中立地帯の消滅）----
	const float K = FMath::Clamp((T - SES_ConvergeFrom) / FMath::Max(1.f, SES_ConvergeTo - SES_ConvergeFrom),
	                             0.f, 1.f);
	const float WantMul = FMath::Lerp(1.f, JUR_ConvergeMul, K);
	XGearSetJurisdictionMul(WantMul);
	if (WantMul > 1.001f)
	{
		JurMulNow = WantMul;
		ConvergeLogT += Dt;
		if (ConvergeLogT >= 10.f)
		{
			ConvergeLogT = 0.f;
			float R0 = 0.f;
			for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
			{
				if (It->bTerritorial)
				{
					R0 = It->JurisdictionR();
					break;
				}
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[GRD] 管轄拡大 ×%.2f（t=%.0fs / 実効半径 %.0fm）— 中立地帯が痩せる"),
			       WantMul, T, R0);
		}
		// 収束期の中央オーブ（1 回だけ / 追加湧き = 逆転の火種）
		if (!bCenterOrbSpawned && CurPhase == ESesPhase::Converge)
		{
			bCenterOrbSpawned = true;
			// v25: 収束期の中央湧きも廃止（オーブは執行のドロップのみ）
			UE_LOG(LogTemp, Warning, TEXT("[SESSION] 収束期: 中央にオーブを追加投下（餌を落とす）"));
		}
	}

	TickLaps(Dt);
}
