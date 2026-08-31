#include "XGearPerf.h"

#include "Components/DecalComponent.h"
#include "Components/LightComponent.h"
#include "Components/LightComponentBase.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"

// ---------------------------------------------------------------- v53 マスターゲート
static int32 GXGearV53 = 1;
static FAutoConsoleVariableRef CVarXGearV53(
	TEXT("xgear.V53"), GXGearV53,
	TEXT("v53 一括ロールバック: 1=v53 の軽量化/演出（既定） / 0=v52 相当へ全戻し"), ECVF_Cheat);

bool XGearV53()
{
	return GXGearV53 != 0;
}

namespace XGearPerf
{
// ---------------------------------------------------------------- cvar
static int32 GPerfCat = 0;
static FAutoConsoleVariableRef CVarPerfCat(
	TEXT("xgear.PerfCat"), GPerfCat,
	TEXT("v53 §1a: 1 = カテゴリ別 A/B 帰属ハーネスを起動（計測専用・既定 0 = 何もしない）"),
	ECVF_Cheat);

static float GPerfCatStart = 60.f;
static FAutoConsoleVariableRef CVarPerfCatStart(
	TEXT("xgear.PerfCatStart"), GPerfCatStart,
	TEXT("v53 §1a: 帰属ハーネスの開始（実秒）。幕ごとの帰属は開始秒を変えて 2 ラン取る"), ECVF_Cheat);

static float GPerfCatSlot = 3.f;
static FAutoConsoleVariableRef CVarPerfCatSlot(
	TEXT("xgear.PerfCatSlot"), GPerfCatSlot,
	TEXT("v53 §1a: 1 スロットの秒数（OFF→ON の対を作る単位）"), ECVF_Cheat);

static int32 GPerfCatReps = 2;
static FAutoConsoleVariableRef CVarPerfCatReps(
	TEXT("xgear.PerfCatReps"), GPerfCatReps,
	TEXT("v53 §1a: カテゴリごとの対の反復回数"), ECVF_Cheat);

static int32 GPerfFloor = 1;
static FAutoConsoleVariableRef CVarPerfFloor(
	TEXT("xgear.PerfFloor"), GPerfFloor,
	TEXT("v53 §1a: 1 = 床（最悪フレーム）を文脈込みで常設記録（既定 1・実 RHI のみ）"), ECVF_Cheat);

// ---------------------------------------------------------------- カテゴリ表
// docs/52 §1a が名指しした 8 分類 + 火花/弾（v53 §4 が増やす側なので予算の基準線が要る）。
enum class ECompKind : uint8
{
	CVarOnly,      // 既存 cvar を 0 にするだけ（軌跡・視線）
	SkeletalAll,   // 全アクタの USkeletalMeshComponent
	LightsOf,      // 指定クラスのライト成分だけ
	AllCompsOf,    // 指定クラスの全 SceneComponent
	StaticActors,  // レベル配置の AStaticMeshActor（走路と景観）
	HudFlag,       // HUD の描画を止める
};

struct FCat
{
	const TCHAR* Name;
	ECompKind Kind;
	const TCHAR* CVarName;     // CVarOnly のとき
	const TCHAR* ClassNames;   // ';' 区切り（完全一致・A プレフィクス無しの UE 名）
};

static const FCat GCats[] = {
	{TEXT("スケルタル(Guardian+活性PE)"), ECompKind::SkeletalAll,  nullptr,                  TEXT("")},
	{TEXT("トレイル(Traffic HLSL)"),      ECompKind::CVarOnly,     TEXT("xgear.TrailFx"),    TEXT("")},
	{TEXT("視線デカール"),                ECompKind::CVarOnly,     TEXT("xgear.GuardianEye"), TEXT("")},
	{TEXT("PE階級発光(灯)"),              ECompKind::LightsOf,     nullptr,                  TEXT("XGearMob")},
	{TEXT("ドローン+バルーン+バブル"),    ECompKind::AllCompsOf,   nullptr,                  TEXT("XGearCaptureDrone;XGearCaptureNet")},
	{TEXT("アイテムのショーケース"),      ECompKind::AllCompsOf,   nullptr,                  TEXT("XGearItemPickup;XGearSemtex;XGearShowcaseActor;XGearTurfBall")},
	{TEXT("火花と弾"),                    ECompKind::AllCompsOf,   nullptr,                  TEXT("XGearShardBurst;XGearShotProj;XGearMashProj")},
	{TEXT("走路と景観"),                  ECompKind::StaticActors, nullptr,                  TEXT("")},
	{TEXT("HUD・UI"),                     ECompKind::HudFlag,      nullptr,                  TEXT("")},
};
static constexpr int32 NCat = UE_ARRAY_COUNT(GCats);

// ---------------------------------------------------------------- 状態
struct FPair
{
	double OffMs = 0.0, OnMs = 0.0;
	int64 OffN = 0, OnN = 0;
	double OffGpu = 0.0, OnGpu = 0.0;
	double OffGame = 0.0, OnGame = 0.0;
};

struct FCensus
{
	int32 Pawn = 0, Mob = 0, Skel = 0, Burst = 0, Proj = 0, Drone = 0, Item = 0, Static = 0;
	FString Brief() const
	{
		return FString::Printf(TEXT("機体%d PE%d スケルタル%d 火花%d 弾%d ドローン%d アイテム%d"),
		                       Pawn, Mob, Skel, Burst, Proj, Drone, Item);
	}
};

struct FFloorRec
{
	float T = 0.f;
	float Ms = 0.f;
	FString Section;
	FCensus Cx;
};

struct FSecAgg
{
	FString Name;
	int64 N = 0;
	double SumSec = 0.0;
	float WorstMs = 0.f;
	int32 Hist[32] = {};   // 2ms 刻み（0〜62ms）+ 最終ビン = 溢れ
};

static bool bArmed = false;
static double StartReal = -1.0;
static int32 CatIdx = 0, RepIdx = 0;
static bool bOffSlot = true;
static double SlotT = 0.0;
static bool bApplied = false;
static double ReapplyT = 0.0;
static bool bSkipSample = false;       // 再適用したフレームは標本から外す（適用コストを混ぜない）
static bool bHudSuppressed = false;
static FPair Pairs[NCat];
static TMap<TWeakObjectPtr<USceneComponent>, uint8> SavedVis;
static TMap<FString, int32> SavedCVar;
static TArray<FFloorRec> Floors;
static TArray<FSecAgg> Sections;
static FCensus Cx;
static double CensusT = 0.0;
static double FloorLogT = 0.0;
static bool bReported = false;

bool IsHudSuppressed()
{
	return bHudSuppressed;
}

// ---------------------------------------------------------------- ヘルパ
static bool ClassMatches(const AActor* A, const TCHAR* Names)
{
	if (!A || !Names || !*Names)
	{
		return false;
	}
	const FString Cls = A->GetClass()->GetName();
	FString Rest = Names;
	FString L, R;
	while (Rest.Split(TEXT(";"), &L, &R))
	{
		if (Cls == L)
		{
			return true;
		}
		Rest = R;
	}
	return Cls == Rest;
}

// 🔴 元の可視性を**記録して戻す**（一律 true 復帰は「本来隠れているもの」を復活させる）
static void HideComp(USceneComponent* C)
{
	if (!C || SavedVis.Contains(C))
	{
		return;
	}
	SavedVis.Add(C, C->GetVisibleFlag() ? 1 : 0);
	C->SetVisibility(false, false);
}

static void RestoreAll()
{
	for (const TPair<TWeakObjectPtr<USceneComponent>, uint8>& It : SavedVis)
	{
		if (USceneComponent* C = It.Key.Get())
		{
			C->SetVisibility(It.Value != 0, false);
		}
	}
	SavedVis.Reset();
	for (const TPair<FString, int32>& It : SavedCVar)
	{
		if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(*It.Key))
		{
			V->Set(It.Value, ECVF_SetByCode);
		}
	}
	SavedCVar.Reset();
	bHudSuppressed = false;
}

static void ApplyOff(UWorld* World, const FCat& Cat)
{
	switch (Cat.Kind)
	{
	case ECompKind::CVarOnly:
		if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Cat.CVarName))
		{
			if (!SavedCVar.Contains(Cat.CVarName))
			{
				SavedCVar.Add(Cat.CVarName, V->GetInt());
			}
			V->Set(0, ECVF_SetByCode);
		}
		break;
	case ECompKind::HudFlag:
		bHudSuppressed = true;
		break;
	case ECompKind::SkeletalAll:
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			TInlineComponentArray<USkeletalMeshComponent*> Cs(*It);
			for (USkeletalMeshComponent* C : Cs)
			{
				HideComp(C);
			}
		}
		break;
	case ECompKind::LightsOf:
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			if (!ClassMatches(*It, Cat.ClassNames))
			{
				continue;
			}
			TInlineComponentArray<ULightComponentBase*> Cs(*It);
			for (ULightComponentBase* C : Cs)
			{
				HideComp(C);
			}
		}
		break;
	case ECompKind::AllCompsOf:
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			if (!ClassMatches(*It, Cat.ClassNames))
			{
				continue;
			}
			TInlineComponentArray<USceneComponent*> Cs(*It);
			for (USceneComponent* C : Cs)
			{
				HideComp(C);
			}
		}
		break;
	case ECompKind::StaticActors:
		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			TInlineComponentArray<UPrimitiveComponent*> Cs(*It);
			for (UPrimitiveComponent* C : Cs)
			{
				HideComp(C);
			}
		}
		break;
	}
}

static void UpdateCensus(UWorld* World)
{
	FCensus N;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		const FString C = It->GetClass()->GetName();
		if (C == TEXT("XGearPawn")) { ++N.Pawn; }
		else if (C == TEXT("XGearMob")) { ++N.Mob; }
		else if (C == TEXT("XGearShardBurst")) { ++N.Burst; }
		else if (C == TEXT("XGearShotProj") || C == TEXT("XGearMashProj")) { ++N.Proj; }
		else if (C == TEXT("XGearCaptureDrone")) { ++N.Drone; }
		else if (C == TEXT("XGearItemPickup") || C == TEXT("XGearSemtex")) { ++N.Item; }
		else if (C == TEXT("StaticMeshActor")) { ++N.Static; }
		TInlineComponentArray<USkeletalMeshComponent*> Sk(*It);
		for (USkeletalMeshComponent* S : Sk)
		{
			if (S->GetSkeletalMeshAsset() && S->IsVisible())
			{
				++N.Skel;
			}
		}
	}
	Cx = N;
}

static FSecAgg& SecFor(const TCHAR* Name)
{
	for (FSecAgg& S : Sections)
	{
		if (S.Name == Name)
		{
			return S;
		}
	}
	FSecAgg S;
	S.Name = Name;
	Sections.Add(S);
	return Sections.Last();
}

// ---------------------------------------------------------------- Tick
void Tick(UWorld* World, float DeltaSeconds, const TCHAR* Section)
{
	static const bool bNoRHI = FParse::Param(FCommandLine::Get(), TEXT("nullrhi"));
	if (!World || bNoRHI || DeltaSeconds <= 0.f)
	{
		return;   // -nullrhi では描画時間が意味を持たない（測っても嘘になる）
	}
	if (StartReal < 0.0)
	{
		StartReal = FPlatformTime::Seconds();
	}
	const double El = FPlatformTime::Seconds() - StartReal;
	const float Ms = DeltaSeconds * 1000.f;
	const double GpuMs = FPlatformTime::ToMilliseconds(GGPUFrameTime);
	const double GameMs = FPlatformTime::ToMilliseconds(GGameThreadTime);

	// ---- 区間別（幕）集計: 平均でなく**分布**を持つ（床は平均に映らない）--------------
	{
		FSecAgg& S = SecFor(Section);
		++S.N;
		S.SumSec += DeltaSeconds;
		S.WorstMs = FMath::Max(S.WorstMs, Ms);
		const int32 Bin = FMath::Clamp(int32(Ms / 2.f), 0, 31);
		++S.Hist[Bin];
	}

	// ---- 床の発生条件 -----------------------------------------------------------------
	if (GPerfFloor != 0)
	{
		CensusT += DeltaSeconds;
		if (CensusT >= 1.0)
		{
			CensusT = 0.0;
			UpdateCensus(World);   // 1s に 1 回だけ（床の記録時に**その瞬間の文脈**を添えるため）
		}
		// 🔴 Ric の**手動実走**にも出す（[PERFW] を常設にしたのと同じ理由 = 検収時に床が判る）。
		//   スモーク終端の Report は手動ランでは呼ばれないので、60s ごとに途中経過を 1 行。
		FloorLogT += DeltaSeconds;
		if (FloorLogT >= 60.0 && Floors.Num() > 0)
		{
			FloorLogT = 0.0;
			UE_LOG(LogTemp, Warning,
			       TEXT("[PERFFLOOR] 途中経過 t=%.0fs 最悪 %.1fms（%.0f fps）@ t=%.1fs 区間 %s / %s"),
			       El, Floors[0].Ms, 1000.f / FMath::Max(Floors[0].Ms, 0.001f), Floors[0].T,
			       *Floors[0].Section, *Floors[0].Cx.Brief());
		}
		if (El > 8.0 && (Floors.Num() < 8 || Ms > Floors.Last().Ms))
		{
			FFloorRec R;
			R.T = float(El);
			R.Ms = Ms;
			R.Section = Section;
			R.Cx = Cx;
			Floors.Add(R);
			Floors.Sort([](const FFloorRec& A, const FFloorRec& B) { return A.Ms > B.Ms; });
			if (Floors.Num() > 8)
			{
				Floors.SetNum(8);
			}
		}
	}

	// ---- カテゴリ別 A/B ---------------------------------------------------------------
	if (GPerfCat == 0)
	{
		return;
	}
	if (!bArmed)
	{
		if (El < GPerfCatStart)
		{
			return;
		}
		bArmed = true;
		SlotT = 0.0;
		bApplied = false;
		UE_LOG(LogTemp, Warning,
		       TEXT("[PERFCAT] 開始 t=%.0fs / %d カテゴリ × 対 %d 回 × %.1fs = 所要 %.0fs"),
		       El, NCat, GPerfCatReps, GPerfCatSlot, NCat * GPerfCatReps * GPerfCatSlot * 2.f);
	}
	if (CatIdx >= NCat)
	{
		return;
	}

	if (!bApplied)
	{
		bApplied = true;
		ReapplyT = 0.0;
		if (bOffSlot)
		{
			ApplyOff(World, GCats[CatIdx]);
		}
		else
		{
			RestoreAll();
		}
		bSkipSample = true;   // 適用フレームは標本外
	}
	else if (bOffSlot)
	{
		// 途中で湧いた個体も OFF に含める（0.5s ごと・そのフレームは標本外 = 適用コストを混ぜない）
		ReapplyT += DeltaSeconds;
		if (ReapplyT >= 0.5)
		{
			ReapplyT = 0.0;
			ApplyOff(World, GCats[CatIdx]);
			bSkipSample = true;
		}
	}

	SlotT += DeltaSeconds;
	// 切替直後 0.5s は捨てる（レンダーステート更新の一過性コストは「カテゴリの費用」ではない）
	if (!bSkipSample && SlotT >= 0.5)
	{
		FPair& P = Pairs[CatIdx];
		if (bOffSlot) { P.OffMs += Ms; P.OffGpu += GpuMs; P.OffGame += GameMs; ++P.OffN; }
		else          { P.OnMs  += Ms; P.OnGpu  += GpuMs; P.OnGame  += GameMs; ++P.OnN; }
	}
	bSkipSample = false;

	if (SlotT >= GPerfCatSlot)
	{
		SlotT = 0.0;
		bApplied = false;
		if (!bOffSlot)
		{
			// ON スロットの終わり = 1 対の完了
			++RepIdx;
			if (RepIdx >= GPerfCatReps)
			{
				const FPair& P = Pairs[CatIdx];
				const double On = P.OnN ? P.OnMs / P.OnN : 0.0;
				const double Off = P.OffN ? P.OffMs / P.OffN : 0.0;
				const double OnG = P.OnN ? P.OnGpu / P.OnN : 0.0;
				const double OffG = P.OffN ? P.OffGpu / P.OffN : 0.0;
				const double OnC = P.OnN ? P.OnGame / P.OnN : 0.0;
				const double OffC = P.OffN ? P.OffGame / P.OffN : 0.0;
				UE_LOG(LogTemp, Warning,
				       TEXT("[PERFCAT] %s: ON %.2fms / OFF %.2fms / Δ %+.2fms"
				            "（GPU %+.2f / game %+.2f・標本 on=%lld off=%lld・区間 %s）"),
				       GCats[CatIdx].Name, On, Off, On - Off, OnG - OffG, OnC - OffC,
				       P.OnN, P.OffN, Section);
				++CatIdx;
				RepIdx = 0;
				if (CatIdx >= NCat)
				{
					UE_LOG(LogTemp, Warning, TEXT("[PERFCAT] 全カテゴリ完了 t=%.0fs"), El);
				}
			}
		}
		bOffSlot = !bOffSlot;
	}
}

// ---------------------------------------------------------------- Report
void Report(UWorld* World)
{
	if (bReported)
	{
		return;
	}
	bReported = true;
	RestoreAll();   // 途中終了でも世界を元へ戻す

	// 区間別の分布（p50/p95 と床）
	for (const FSecAgg& S : Sections)
	{
		if (S.N <= 0)
		{
			continue;
		}
		int64 Acc = 0;
		float P50 = 0.f, P95 = 0.f, P99 = 0.f;
		for (int32 i = 0; i < 32; ++i)
		{
			Acc += S.Hist[i];
			const float Edge = float(i + 1) * 2.f;
			if (P50 == 0.f && Acc >= S.N / 2) { P50 = Edge; }
			if (P95 == 0.f && Acc >= (S.N * 95) / 100) { P95 = Edge; }
			if (P99 == 0.f && Acc >= (S.N * 99) / 100) { P99 = Edge; }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PERFACT] 区間 %s: %lld frame / 平均 %.2fms (%.0f fps) / p50 ≤%.0f / p95 ≤%.0f"
		            " / p99 ≤%.0f / 床 %.1fms (%.0f fps)"),
		       *S.Name, S.N, S.SumSec / S.N * 1000.0, S.N / S.SumSec, P50, P95, P99,
		       S.WorstMs, 1000.f / FMath::Max(S.WorstMs, 0.001f));
	}
	// 床の発生条件
	for (int32 i = 0; i < Floors.Num(); ++i)
	{
		const FFloorRec& R = Floors[i];
		UE_LOG(LogTemp, Warning,
		       TEXT("[PERFFLOOR] #%d t=%.1fs %.1fms (%.0f fps) 区間 %s / %s"),
		       i + 1, R.T, R.Ms, 1000.f / FMath::Max(R.Ms, 0.001f), *R.Section, *R.Cx.Brief());
	}
	if (Floors.Num() > 0)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[PERFFLOOR] 床の最悪 = %.1fms（%.0f fps）/ 8 件の文脈を上に列挙"
		            "（中央値ではなく床で判定する = docs/52 §2）"),
		       Floors[0].Ms, 1000.f / FMath::Max(Floors[0].Ms, 0.001f));
	}
	(void)World;
}
}   // namespace XGearPerf
