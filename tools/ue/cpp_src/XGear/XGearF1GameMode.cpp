#include "XGearF1GameMode.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "XGearBotBrain.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

extern int32 GXGearNaNResetCount;
extern int32 GXGearHndBurstCount;
extern int32 GXGearHndDashCount;
extern int32 GXGearHndBounceCount;
extern float GXGearHndGrindSec;

AXGearF1GameMode* AXGearF1GameMode::Get(UWorld* World)
{
	return World ? Cast<AXGearF1GameMode>(World->GetAuthGameMode()) : nullptr;
}

void AXGearF1GameMode::BeginPlay()
{
	Super::BeginPlay();   // VS の ACTIVE バナー + 追尾機 0 体（ChaserCount override）

	UE_LOG(LogTemp, Warning, TEXT("=== XGearF1GameMode ACTIVE === roamBots=%d（セッション無制限 / F-1 計測系）"),
	       F1RoamBotCount);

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
	Super::Tick(DeltaSeconds);   // SessionT 積算 + 60s 中間サマリ（LogSummary は本クラス版）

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

void AXGearF1GameMode::NotifyHeavy(bool bHit, bool bTargetInCombat)
{
	if (bHit)
	{
		++HeavyHit;
		if (bTargetInCombat)
		{
			++HeavyHitInCombat;
		}
	}
	else
	{
		++HeavyMiss;
	}
	UE_LOG(LogTemp, Log, TEXT("[F1] heavy %s inCombat=%s (hit=%d miss=%d)"),
	       bHit ? TEXT("HIT") : TEXT("MISS"), bTargetInCombat ? TEXT("yes") : TEXT("no"), HeavyHit, HeavyMiss);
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
	UE_LOG(LogTemp, Warning, TEXT("F1-3 重撃: 命中 %d / 空振り %d（回避成立率 %s）| 命中のうち複合交戦中 %d（🧪 中核指標）"),
	       HeavyHit, HeavyMiss,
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
