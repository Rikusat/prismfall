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
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Materials/MaterialInterface.h"
#include "XGearMine.h"
#include "XGearOrb.h"
#include "XGearParasite.h"
#include "XGearWarden.h"

using namespace XGearTuning;

// 不具合14 の検証治具: >0 = セッション t 秒で「プレイヤーを管轄 Guardian の懐へホールド →
// DebugForceAttack」を1回発火。windup→叩きつけ→執行（B-3）を決定論的にフレームへ収め、
// xgear.ShotSec のスクリーンショットで CC が演出の視認性を実見する。実プレイでは使わない。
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

FString AXGearF1GameMode::NextGearKey()
{
	// v9.2: 新機体 GM_PRISM_01（【暫定裁定】発光設計の基準機）を先頭に。既存 6 機は後続維持
	static const TCHAR* Roster[] = {TEXT("GM_PRISM_01"),
	                                TEXT("GM_EVO_01"), TEXT("GM_EVO_R01"), TEXT("GM_EVO_02"),
	                                TEXT("GM_EVO_R02"), TEXT("GM_EVO_03"), TEXT("GM_EVO_R03")};
	const FString K = Roster[RosterIdx % 7];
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
	for (int32 i = 0; i < 3; ++i)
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

void AXGearF1GameMode::NotifyMobKill(AXGearPawn* Killer, int32 DropCrystals)
{
	// docs/26 §3a「PE 撃破 = tier に比例」。tier の代理値 = drop 数（1〜6）
	// 【暫定裁定 V12-1】撃破の帰属は **最大ヘイト保持者**（削った者が取る = 蟲毒の漁夫の利と整合）
	if (!Killer || Killer->IsDying())
	{
		return;
	}
	Killer->AddScore(SCORE_MobPerDrop * FMath::Max(1, DropCrystals), TEXT("PE"));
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
void AXGearF1GameMode::SpawnOrbAt(const FVector& Loc, const FString& Tag)
{
	const FTransform TF(FRotator::ZeroRotator, Loc);
	if (AXGearOrb* O = GetWorld()->SpawnActorDeferred<AXGearOrb>(
			AXGearOrb::StaticClass(), TF, nullptr, nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
	{
		O->SpawnTag = Tag;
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
			SpawnOrbAt(L, TEXT("JUR"));
			++NOrb;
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
		SpawnOrbAt(Top + FVector(0.f, 0.f, 2.4f * M2CM), TEXT("TOWER"));
		++NOrb;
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
	       TEXT("[SESSION] 経済オブジェクト配置: オーブ %d 個（管轄+塔頂上）/ 機雷 %d 個（弦+管轄境界）"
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
			SpawnOrbAt(FVector(0.f, 0.f, 2.4f * M2CM), TEXT("CENTER"));
			UE_LOG(LogTemp, Warning, TEXT("[SESSION] 収束期: 中央にオーブを追加投下（餌を落とす）"));
		}
	}

	TickLaps(Dt);
}
