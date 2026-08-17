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
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/ExponentialHeightFog.h"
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
// v11.2: ボリュメトリックフォグ濃度の実機ノブ（光条の見え方 = 闇の深さと対）
static float GXGearVolFog = -1.f;
static FAutoConsoleVariableRef CVarXGearVolFog(
	TEXT("xgear.VolFog"), GXGearVolFog,
	TEXT("v11.2 ボリュメトリックフォグの extinction scale（負 = レベル既定のまま / 0 = 光条なし）"),
	ECVF_Default);

// v11.2: 走行モーション（run）の再生証明用。自機を Guardian の**正面 45m** に置いて固定する。
// 前方は即 aggro なので Guardian が **10m/s で正面から走って寄ってくる = 画面内に居続ける**。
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
	// 不具合16: v7.0 までの 0（無制限）は「HUD は 300s カウントダウン → 0 で何も起きない」を
	// 生んでいた。表示と実挙動を一致させ、終了画面（サマリ → Enter/Esc）へつなぐ。
	return F1SessionSec;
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
	UE_LOG(LogTemp, Warning, TEXT("⚠ このサマリを丸ごと CC へ（[LOOP]/[F1]/[WARDEN]/[B3] 生イベント行も添付歓迎）"));
}

void AXGearF1GameMode::AppendScreenSummary(TArray<FString>& Out) const
{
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
}
