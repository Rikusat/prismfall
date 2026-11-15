// XGearTurfBall.cpp — v28 縄張りシステム（正典 = docs/31 v2）
#include "XGearTurfBall.h"
#include "XGearGTProbe.h"

#include "XGearCaptureDrone.h"   // v49 §6 シールドポッド（転生）

#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"   // v62-18 §2(a): 範囲ライト
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"   // v42 §5: 範囲の点線リング
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"   // v38 §5 旗印バナー（エミッシブ・短寿命）
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Materials/MaterialInstanceDynamic.h"   // v33 §1c 外殻 Emissive の同一材 MID 調整
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearFlare.h"   // v32 §6 フレア（偽の光に騙される側）
#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

// リグ専用: 寿命倍率（検証連鎖 そらし→吸収→段階3→免疫 は ≈35s 必要で、出荷値 15s に収まらない。
// 🔴 出荷値は変えない — 寿命の適正は Ric 調整枠 = docs/31 v2 §9）
static float GXGearTurfLifeMul = 1.f;
static FAutoConsoleVariableRef CVarXGearTurfLifeMul(
	TEXT("xgear.TurfLifeMul"), GXGearTurfLifeMul,
	TEXT("v28 リグ: 縄張り球の寿命倍率（既定 1.0 = 出荷値。検証連鎖の実証用）"), ECVF_Cheat);

// v30 不具合32 + turf 高度検証: 光柱の個別 OFF。
// 「高く見える」の正体が球の高度でなく**柱**でないかを、柱だけ消して切り分けられる（Ric 応急兼用）
static int32 GXGearTurfPillar = 1;
static FAutoConsoleVariableRef CVarXGearTurfPillar(
	TEXT("xgear.TurfPillar"), GXGearTurfPillar,
	TEXT("v30: 1=縄張りの光柱（既定）/ 0=OFF（球本体・効果・範囲は不変。高度検証と応急用）"));
// 🔴 v38 §5（Ric 裁定 / docs/31 v4）: turf の PE 攻撃を**再び非適用**（v33 §5 解禁を撤回）。
//   経緯 = v28 除外 → v33 解禁（狩り効率装置）→ v38 再除外。捕獲が §4 で「輸送」になったため、
//   縄張りの価値は「浮上中の獲物を守る陣地」へ移る = PE を撃たなくても価値が立つ。
//   既定 0 = 機体のみ撃つ / 1 = v33 挙動（PE SLOW）へ戻す（可逆・検証の逆向き陰性対照に使う）。
static int32 GXGearTurfHitPE = 0;
static FAutoConsoleVariableRef CVarXGearTurfHitPE(
	TEXT("xgear.TurfHitPE"), GXGearTurfHitPE,
	TEXT("v38 §5: 0=turf は PE を撃たない（既定・docs/31 v4）/ 1=v33 の PE SLOW 解禁へ戻す"));

// v33 §1c 不具合36 診断: 見た目の 3 光源を個別に上書きして「ただの光る球」の犯人を切り分ける。
// -1 = CFG 値（TURF_CoreGlowK / TURF_LightI / TURF_ShellEmissK）を使う。判定確定後は CFG 側を直す。
static float GXGearTurfCoreGlow = -1.f;
static FAutoConsoleVariableRef CVarXGearTurfCoreGlow(
	TEXT("xgear.TurfCoreGlow"), GXGearTurfCoreGlow,
	TEXT("v33 §1c: 内部コアの発光係数（-1=CFG 3.2。A/B 実写用）"), ECVF_Cheat);
static float GXGearTurfLightI = -1.f;
static FAutoConsoleVariableRef CVarXGearTurfLightI(
	TEXT("xgear.TurfLightI"), GXGearTurfLightI,
	TEXT("v33 §1c: PointLight 強度（-1=CFG 800。A/B 実写用）"), ECVF_Cheat);
static float GXGearTurfShellEmiss = -1.f;
static FAutoConsoleVariableRef CVarXGearTurfShellEmiss(
	TEXT("xgear.TurfShellEmiss"), GXGearTurfShellEmiss,
	TEXT("v33 §1c: 外殻 EmissiveIntensity 上書き（-1=CFG=資産のまま。同一材のパラメータ調整で差し替えではない）"),
	ECVF_Cheat);

namespace XGearTurf
{
FTurfStats& Stats()
{
	static FTurfStats S;
	return S;
}

static bool GParsed = false;
static bool GValid = false;
static TArray<FTurfDef> GDefs;

static bool ParseEffects(const FString& Src, TArray<FTurfEffect>& Out, FString& Err)
{
	TArray<FString> Parts;
	Src.ParseIntoArray(Parts, TEXT("+"));
	for (FString P : Parts)
	{
		P = P.TrimStartAndEnd();
		int32 L, R;
		if (!P.FindChar(TEXT('('), L) || !P.FindLastChar(TEXT(')'), R) || R <= L)
		{
			Err = FString::Printf(TEXT("書式不正 '%s'（NAME(a,b) 形式でない）"), *P);
			return false;
		}
		const FString Name = P.Left(L).TrimStartAndEnd();
		TArray<FString> Args;
		P.Mid(L + 1, R - L - 1).ParseIntoArray(Args, TEXT(","));
		FTurfEffect E;
		if (Name == TEXT("SLOW"))
		{
			E.Prim = ETurfPrim::Slow;
		}
		else if (Name == TEXT("BLIND"))
		{
			E.Prim = ETurfPrim::Blind;
		}
		else
		{
			Err = FString::Printf(TEXT("未知のプリミティブ '%s'"), *Name);
			return false;
		}
		if (Args.Num() >= 1)
		{
			E.A = FCString::Atof(*Args[0]);
		}
		if (Args.Num() >= 2)
		{
			E.Sec = FCString::Atof(*Args[1]);
		}
		Out.Add(E);
	}
	if (Out.Num() == 0)
	{
		Err = TEXT("効果が 0 個");
		return false;
	}
	return true;
}

// v28: stages 列 = `slow,blind,range,height,beam / slow,…`（docs/31 v2 §5）
static bool ParseStages(const FString& Src, TArray<FTurfStage>& Out, FString& Err)
{
	TArray<FString> Rows;
	Src.ParseIntoArray(Rows, TEXT("/"));
	for (FString R : Rows)
	{
		R = R.TrimStartAndEnd();
		if (R.IsEmpty())
		{
			continue;
		}
		TArray<FString> N;
		R.ParseIntoArray(N, TEXT(","));
		if (N.Num() != 5)
		{
			Err = FString::Printf(TEXT("段階は 5 値 slow,blind,range,height,beam（%d 値: '%s'）"),
			                      N.Num(), *R);
			return false;
		}
		FTurfStage S;
		S.SlowMul = FCString::Atof(*N[0]);
		S.BlindMul = FCString::Atof(*N[1]);
		S.RangeM = FCString::Atof(*N[2]);
		S.HeightM = FCString::Atof(*N[3]);
		S.BeamScale = FCString::Atof(*N[4]);
		if (S.SlowMul <= 0.f || S.SlowMul > 1.f || S.RangeM <= 0.f)
		{
			Err = FString::Printf(TEXT("値域外（slow=%.2f range=%.1f）: '%s'"), S.SlowMul, S.RangeM, *R);
			return false;
		}
		Out.Add(S);
	}
	if (Out.Num() == 0)
	{
		Err = TEXT("段階が 0 個");
		return false;
	}
	return true;
}

const TArray<FTurfDef>& Registry(bool& bOutValid)
{
	if (GParsed)
	{
		bOutValid = GValid;
		return GDefs;
	}
	GParsed = true;
	GValid = false;
	GDefs.Reset();

	FString Path = FPlatformMisc::GetEnvironmentVariable(TEXT("XG_TURF_REGISTRY"));
	if (Path.IsEmpty())
	{
		Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/turf_balls.txt");
	}
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		UE_LOG(LogTemp, Error, TEXT("[TURF] 🔴 レジストリが読めない: %s — TURF は無効"), *Path);
		bOutValid = false;
		return GDefs;
	}
	TArray<FString> Lines;
	Text.ParseIntoArrayLines(Lines);
	TSet<FString> Ids;
	bool bAnyError = false;
	for (const FString& Raw : Lines)
	{
		const FString Line = Raw.TrimStartAndEnd();
		if (Line.IsEmpty() || Line.StartsWith(TEXT("#")))
		{
			continue;
		}
		TArray<FString> C;
		Line.ParseIntoArray(C, TEXT("|"));
		if (C.Num() < 12)
		{
			UE_LOG(LogTemp, Error, TEXT("[TURF] 🔴 列不足（%d/12+）: %s"), C.Num(), *Line);
			bAnyError = true;
			continue;
		}
		for (FString& S : C)
		{
			S = S.TrimStartAndEnd();
		}
		FTurfDef D;
		D.Id = C[0];
		D.Display = C[1];
		D.Mesh = C[2];
		D.Anchor = C[3];
		FString Err;
		if (!ParseEffects(C[4], D.Effects, Err))
		{
			UE_LOG(LogTemp, Error, TEXT("[TURF] 🔴 effects パース失敗（%s）: %s"), *Err, *Line);
			bAnyError = true;
			continue;
		}
		D.RangeM = FCString::Atof(*C[5]);
		D.ArmSec = FCString::Atof(*C[6]);
		D.LifeSec = FCString::Atof(*C[7]);
		D.FireInterval = FCString::Atof(*C[8]);
		D.Targeting = C[9];
		D.Hp = FCString::Atof(*C[10]);
		D.TintSource = C[11];
		// v28: 13 列目 = stages。無い旧形式は effects/range/TURF_HeightM から 1 段を合成（互換）
		if (C.Num() >= 13 && !C[12].IsEmpty())
		{
			if (!ParseStages(C[12], D.Stages, Err))
			{
				UE_LOG(LogTemp, Error, TEXT("[TURF] 🔴 stages パース失敗（%s）: %s"), *Err, *Line);
				bAnyError = true;
				continue;
			}
		}
		else
		{
			FTurfStage S1;
			for (const FTurfEffect& E : D.Effects)
			{
				(E.Prim == ETurfPrim::Slow ? S1.SlowMul : S1.BlindMul) = E.A;
			}
			S1.RangeM = D.RangeM;
			S1.HeightM = TURF_HeightM;
			D.Stages.Add(S1);
		}
		if (D.Stages.Num() > TURF_MaxStage)
		{
			UE_LOG(LogTemp, Warning, TEXT("[TURF] stages %d 段 > 上限 %d（CFG）— 上限で頭打ち"),
			       D.Stages.Num(), TURF_MaxStage);
		}
		if (Ids.Contains(D.Id))
		{
			UE_LOG(LogTemp, Error, TEXT("[TURF] 🔴 orb_id 重複: %s"), *D.Id);
			bAnyError = true;
			continue;
		}
		if (D.Mesh != TEXT("STD_PROXY"))
		{
			const FString Stem = FPaths::GetBaseFilename(D.Mesh);
			// v29.1 実測: Interchange は <KEY>/<KEY>_ai/StaticMeshes/<KEY>_ai に作る（1 階層深い）。
			// 浅いパスは**フォルダ**であってパッケージではない → DoesPackageExist が偽で全体無効化していた
			const FString Pkg = FString::Printf(
				TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai"), *Stem, *Stem, *Stem);
			if (!FPackageName::DoesPackageExist(Pkg))
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[TURF] 🔴 mesh 未取り込み: %s（%s）— SKIP しない = 全体を無効化"),
				       *D.Mesh, *Pkg);
				bAnyError = true;
				continue;
			}
		}
		Ids.Add(D.Id);
		GDefs.Add(D);
	}
	GValid = !bAnyError && GDefs.Num() > 0;
	UE_LOG(LogTemp, Warning, TEXT("[TURF] レジストリ %s: %d 件（%s）"),
	       GValid ? TEXT("OK") : TEXT("🔴 無効（上のエラーを直すまで TURF は出ない）"),
	       GDefs.Num(), *Path);
	for (const FTurfDef& D : GDefs)
	{
		FString Stg;
		for (int32 i = 0; i < D.Stages.Num(); ++i)
		{
			const FTurfStage& S = D.Stages[i];
			Stg += FString::Printf(TEXT("S%d(slow%.2f blind%.2f r%.0f h%.0f beam%.1f) "),
			                       i + 1, S.SlowMul, S.BlindMul, S.RangeM, S.HeightM, S.BeamScale);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF]   %s | %s | mesh=%s | %s| arm=%.1fs life=%.0fs 間隔=%.1fs "
		            "対象=gears+PE(SLOW のみ v33 §5)"),
		       *D.Id, *D.Display, *D.Mesh, *Stg, D.ArmSec, D.LifeSec, D.FireInterval);
	}
	bOutValid = GValid;
	return GDefs;
}

void LogVerification(float SessionSec)
{
	const FTurfStats& S = Stats();
	if (S.Launched == 0)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] 検証 t=%.0fs — 発射 0（出番なし。判定不能 = ✅ を主張しない）"), SessionSec);
		return;
	}
	UE_LOG(LogTemp, Warning, TEXT("===== [TURF] v28 検証（docs/31 v2 §8）t=%.0fs ====="), SessionSec);
	UE_LOG(LogTemp, Warning,
	       TEXT("[TURF] 発射 %d / 機体照射 %d / 侵入 %d / そらし %d / 吸収 %d / 最大段階 %d / 免疫スキップ %d"),
	       S.Launched, S.FiredAtGears, S.Intrusions, S.Diverts, S.Absorbs, S.MaxStageReached,
	       S.ImmuneSkips);
	// 🔴 v38 §5（docs/31 v4）: 既定は PE **非適用**。分母（範囲内 PE scan）を数え、照射 0 を
	//   逆向きの陰性対照として証明する。xgear.TurfHitPE 1 のときだけ v33 の陽性対照へ切り替える。
	if (GXGearTurfHitPE == 0)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] v38 §5 PE 非適用: 照射 %d 回 / 範囲内に PE がいた scan %d 回 %s"),
		       S.FiredAtPE, S.PEInRangeScans,
		       S.PEInRangeScans == 0
		           ? TEXT("— 判定不能: PE が範囲に入らなかった")
		           : (S.FiredAtPE == 0
		                  ? TEXT("✅ 陰性 = 狩場を守る装置は獲物を撃たない（v33 解禁を撤回）")
		                  : TEXT("🔴 PE を撃っている — v38 §5 差し戻しが効いていない")));
	}
	else
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] v33 §5 PE 照射 %d 回（SLOW のみ / HP 不変）/ 範囲内 scan %d 回 %s"),
		       S.FiredAtPE, S.PEInRangeScans,
		       S.PEInRangeScans == 0
		           ? TEXT("— 判定不能: PE が範囲に入らなかった")
		           : (S.FiredAtPE > 0 ? TEXT("✅ 狩り効率装置が実働（TurfHitPE 1）")
		                              : TEXT("⚠ PE は居たが照射 0")));
	}
	UE_LOG(LogTemp, Warning, TEXT("[TURF] D-2 消灯スキップ %d / HP 変化 %d 件 %s"),
	       S.StealthSkipped, S.HpViolations,
	       S.HpViolations == 0 ? TEXT("✅ 殺さない（死の経路 = 執行のみ）")
	                           : TEXT("🔴 レーザーが HP を削っている — 即修正"));
	UE_LOG(LogTemp, Warning, TEXT("[TURF] D-3 スタック検査 %d 回 / 乗算違反 %d %s"),
	       S.D3StackChecks, S.D3StackViolations,
	       S.D3StackViolations == 0
	           ? (S.D3StackChecks > 0 ? TEXT("✅ 最強 1 本のみ") : TEXT("— 判定不能: 同時付与なし"))
	           : TEXT("🔴 乗算スタック"));
	UE_LOG(LogTemp, Warning, TEXT("===== [TURF] END ====="));
}
}   // namespace XGearTurf

// =====================================================================================
AXGearTurfBall::AXGearTurfBall()
{
	PrimaryActorTick.bCanEverTick = true;
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Beam = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Beam"));
	Beam->SetupAttachment(Root);
	Beam->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Beam->SetVisibility(false);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Light->SetupAttachment(Root);
	Light->SetCastShadows(false);
	Pillar = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Pillar"));
	Pillar->SetupAttachment(Root);
	Pillar->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Core = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Core"));
	Core->SetupAttachment(Root);
	Core->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Core->SetVisibility(false);   // glb 機でのみ点灯
	// 🔴 v42 §5: 縄張り範囲の**地面の光の環（輪郭）**。外周に小片を並べる点線リング = 走行を妨げない。
	//   絶対位置で地面（BaseZCm）に置く = 球の段階高度に引っ張られない。Tick で半径 = StageRangeM に。
	RingISM = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("RingISM"));
	RingISM->SetupAttachment(Root);
	RingISM->SetUsingAbsoluteLocation(true);
	RingISM->SetUsingAbsoluteRotation(true);
	RingISM->SetUsingAbsoluteScale(true);
	RingISM->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RingISM->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(
		TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sphere.Succeeded())
	{
		Body->SetStaticMesh(Sphere.Object);
		Core->SetStaticMesh(Sphere.Object);
	}
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(
		TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cyl.Succeeded())
	{
		Beam->SetStaticMesh(Cyl.Object);
		Pillar->SetStaticMesh(Cyl.Object);
		RingISM->SetStaticMesh(Cyl.Object);   // v42 §5: 小片を外周に並べて点線リング（輪郭）にする
	}
}

const FTurfStage& AXGearTurfBall::St() const
{
	const int32 Idx = FMath::Clamp(Stage - 1, 0, Def.Stages.Num() - 1);
	return Def.Stages[Idx];
}

float AXGearTurfBall::StageRangeM() const
{
	return St().RangeM;
}

bool AXGearTurfBall::IsContributor(const AActor* A) const
{
	// 🔴 v45 §6c（docs/31 v5）: 貢献者免疫を**廃止** — 免疫は**主のみ**（私有狩場。侵入者は皆レーザー）
	return A && OwnerPawn.Get() == A;
}

bool AXGearTurfBall::IsConsumable() const
{
	return !bBeingConsumed && Phase != EPhase::Expire && IsValid(this);
}

void AXGearTurfBall::ApplyStage(const TCHAR* Why)
{
	const FTurfStage& S = St();
	Light->SetAttenuationRadius(S.RangeM * M2CM);   // 🔴 光の届く範囲 = 効果範囲（v18 規律）
	// v29 改訂2: 光柱 = 段階で長く（18/26/34m）・太さは細いまま（告知は高さでなく柱が担う）
	const float PillarLenM = 10.f + 8.f * Stage;
	Pillar->SetRelativeLocation(FVector(0.f, 0.f, PillarLenM * 0.5f * M2CM));
	Pillar->SetRelativeScale3D(FVector(0.05f, 0.05f, PillarLenM / 1.2f));   // 親 1.2 倍を打ち消しつつ長さへ
	UE_LOG(LogTemp, Warning,
	       TEXT("[TURF] 段階 %d（%s）: SLOW %.2f / BLIND %.2f / 範囲 %.0fm / 高度 %.0fm / beam ×%.1f"),
	       Stage, Why, S.SlowMul, S.BlindMul, S.RangeM, S.HeightM, S.BeamScale);
	XGearTurf::Stats().MaxStageReached = FMath::Max(XGearTurf::Stats().MaxStageReached, Stage);
}

void AXGearTurfBall::Setup(AXGearPawn* InOwner, const FTurfDef& InDef,
                           const FVector& LaunchDir, float LaunchRM)
{
	OwnerPawn = InOwner;
	Def = InDef;
	if (InOwner)
	{
		if (UPointLightComponent* PL = InOwner->FindComponentByClass<UPointLightComponent>())
		{
			Tint = PL->GetLightColor();
		}
		Contributors.Add(InOwner->GetUniqueID());   // 所有者 = 貢献者 #0
	}
	// 🔴 v42 §5: 範囲リングの材質（自機色の発光）。Tick で貢献者状態により色/半径を駆動する。
	RingMid = XGearMakeGlowMid(this, Tint, 1.4f);
	if (RingMid && RingISM)
	{
		RingISM->SetMaterial(0, RingMid);
	}
	// ---- v29.1: glb 機（registry mesh != STD_PROXY）は実メッシュ + **内部コアが tint を担う** ----
	// 🔴 外殻の材は差し替えない（無彩色 PBR = 発注規格 §6。ガラス越しに自機色のコアが光る =
	//    「colorless glowing core — color is applied at runtime」の文字どおりの実装）。
	bool bGlbMesh = false;
	if (Def.Mesh != TEXT("STD_PROXY"))
	{
		const FString Stem = FPaths::GetBaseFilename(Def.Mesh);
		const FString MeshPath = FString::Printf(
			TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai.%s_ai"), *Stem, *Stem, *Stem, *Stem);
		if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, *MeshPath))
		{
			Body->SetStaticMesh(SM);
			bGlbMesh = true;
			// v33 §1 不具合36: 「conform 焼き済み」を信じない — 出荷 uasset は 0.43m だった
			// （node scale 1.2 が取込で喪失 + ×0.5）。XY 最大差し渡しを規格へ正規化する。
			const FVector AssetSpan = SM->GetBounds().BoxExtent * 2.f / M2CM;
			const float MaxXY = FMath::Max(AssetSpan.X, AssetSpan.Y);
			if (MaxXY > 0.01f)
			{
				Body->SetWorldScale3D(FVector(TURF_BodySpanM / MaxXY));
			}
			UE_LOG(LogTemp, Warning, TEXT("[TURF] glb 機 %s（差し渡し正規化 %.2fm 規格 / tint=内部コア）"),
			       *Stem, TURF_BodySpanM);
		}
		else
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[TURF] 🔴 メッシュ実体のロード失敗: %s → STD_PROXY へ退避（02 を確認）"),
			       *MeshPath);
		}
	}
	// v33 §1c: 3 光源とも CFG + リグ CVar（-1 = CFG）。不具合36 の切り分けと恒久調整の両用
	const float CoreGlowK = (GXGearTurfCoreGlow >= 0.f) ? GXGearTurfCoreGlow : TURF_CoreGlowK;
	const float LightI = (GXGearTurfLightI >= 0.f) ? GXGearTurfLightI : TURF_LightI;
	const float ShellK = (GXGearTurfShellEmiss >= 0.f) ? GXGearTurfShellEmiss : TURF_ShellEmissK;
	if (bGlbMesh)
	{
		Core->SetVisibility(true);
		Core->SetRelativeScale3D(FVector(0.45f));   // engine 球 1m → 0.45m コア（外殻の内側）
		if (UMaterialInstanceDynamic* CMid = XGearMakeGlowMid(this, Tint, CoreGlowK))
		{
			Core->SetMaterial(0, CMid);             // 🔴 tint はコアだけ（外殻は無彩色のまま）
		}
		if (ShellK >= 0.f)
		{
			// 外殻の材そのものは差し替えない（v29.1 規律）— 同一材の MID を作り
			// EmissiveIntensity のみ調整（M_XGear_Crystal 系の PE 用発光既定 5.0 が乗っているため）
			if (UMaterialInterface* M0 = Body->GetMaterial(0))
			{
				UMaterialInstanceDynamic* SMid = UMaterialInstanceDynamic::Create(M0, this);
				SMid->SetScalarParameterValue(TEXT("EmissiveIntensity"), ShellK);
				Body->SetMaterial(0, SMid);
			}
		}
	}
	else if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, 2.0f))
	{
		Body->SetMaterial(0, Mid);
	}
	if (UMaterialInstanceDynamic* BMid = XGearMakeGlowMid(this, Tint, 3.0f))
	{
		Beam->SetMaterial(0, BMid);
	}
	if (UMaterialInstanceDynamic* PMid = XGearMakeGlowMid(this, Tint, 2.4f))
	{
		Pillar->SetMaterial(0, PMid);   // v29: 細い定常光柱 = 自機色（デスボックスの白閃光と区別）
	}
	if (!bGlbMesh)
	{
		Body->SetWorldScale3D(FVector(1.2f));   // STD_PROXY のみ（glb は conform 焼き済み = ×1）
	}
	Light->SetLightColor(Tint.ToFColor(true));
	LightIEff = LightI;
	// ---- v33 §2 不具合37: 発射時の「フレア様光体」の排除 ----
	// 正体 = 上昇中から点いていた PointLight（地面の光パッチが動く = フレアと同じ絵）+ 光柱。
	// 上昇中は消灯・柱も非表示（縄張り未成立 = 格の告知はまだ嘘）。到達時に点灯・柱掲揚。
	// 発射の瞬間は §6 の「火花」（自機色シャード散布）が担う。
	Light->SetIntensity(0.f);
	Pillar->SetVisibility(false);
	// 火花はカメラ至近で撒くと巨大ストリークになる（R6b 実写）→ 1m 上・小さめに
	AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation() + FVector(0.f, 0.f, 100.f),
	                             Tint, 0.40f);
	// 🔴 v38 §5（Ric「縄張り感」）: 射出時に**旗印のような光の展開**（エミッシブ・新規ライト禁止 =
	//   v30 規律）。自機色の薄い縦幟 4 枚が一瞬立ち上がって消える（消灯規律は本体側で不変）。
	if (UStaticMesh* Quad = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")))
	{
		for (int32 i = 0; i < 4; ++i)
		{
			FActorSpawnParameters BSP;
			BSP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			if (AStaticMeshActor* Banner = GetWorld()->SpawnActor<AStaticMeshActor>(
					AStaticMeshActor::StaticClass(),
					GetActorLocation() + FVector(0.f, 0.f, 160.f),
					FRotator(0.f, 90.f * i, 0.f), BSP))
			{
				Banner->SetMobility(EComponentMobility::Movable);
				if (UStaticMeshComponent* BM = Banner->GetStaticMeshComponent())
				{
					BM->SetStaticMesh(Quad);
					BM->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					BM->SetCastShadow(false);
					BM->SetWorldScale3D(FVector(0.35f, 0.02f, 2.0f));   // 細い縦幟（旗印）
					if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(Banner, Tint, 3.0f))
					{
						BM->SetMaterial(0, Mid);
					}
				}
				Banner->SetLifeSpan(TURF_BannerSec);
			}
		}
	}
	// ---- v33 §1a 不具合36: メッシュ適用の機械検証（自己申告でなく読み戻し実測を毎回出す）----
	//    mesh = 実際に刺さっている資産パス / visible / 差し渡し = 資産バウンズ実寸（conform の検算）
	//    外殻 Emissive = いま画面に出る発光既定（M_XGear_Crystal 初期 5.0 が残っていないかの検出）
	{
		UStaticMesh* Applied = Body->GetStaticMesh();
		FVector AssetM = FVector::ZeroVector;
		FVector WorldM = FVector::ZeroVector;
		if (Applied)
		{
			AssetM = Applied->GetBounds().BoxExtent * 2.f / M2CM;   // uasset 実寸（conform の検算）
			WorldM = AssetM * Body->GetComponentScale().X;          // 画面に出る実寸（正規化後）
		}
		float ShellEmiss = -1.f;
		if (UMaterialInterface* M0 = Body->GetMaterial(0))
		{
			M0->GetScalarParameterValue(FMaterialParameterInfo(TEXT("EmissiveIntensity")), ShellEmiss);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] §1a 機械検証: mesh=%s / visible=%d / 資産寸=(%.2f, %.2f, %.2f)m / "
		            "実寸=(%.2f, %.2f, %.2f)m / 外殻Emissive=%.2f / core=%.2f / light=%.0f%s"),
		       Applied ? *Applied->GetPathName() : TEXT("(none)"), Body->IsVisible() ? 1 : 0,
		       AssetM.X, AssetM.Y, AssetM.Z, WorldM.X, WorldM.Y, WorldM.Z,
		       ShellEmiss, CoreGlowK, LightI, bGlbMesh ? TEXT("") : TEXT("（STD_PROXY）"));
	}
	BaseZCm = GetActorLocation().Z;
	Stage = 1;
	LifeSecEff = Def.LifeSec * FMath::Max(0.1f, GXGearTurfLifeMul);
	Phase = EPhase::Ascend;
	// ---- v37（docs/31 §0g / Ric 指示）: 前方低伸射出 → 着点でその場上昇 ----
	// 低く平らな直線（semtex の高放物線と軌道で差別化 = docs/35 §4b）。固定距離・壁で短縮。
	if (LaunchRM > 0.01f && !LaunchDir.IsNearlyZero())
	{
		float RMEff = LaunchRM;
		const FVector Dir2D = LaunchDir.GetSafeNormal2D();
		FHitResult Hit;
		FCollisionObjectQueryParams OQ(ECC_WorldStatic);   // 静的地物のみ（機体/PE はすり抜け）
		FCollisionQueryParams QP(SCENE_QUERY_STAT(TurfGlide), false, this);
		if (InOwner)
		{
			QP.AddIgnoredActor(InOwner);
		}
		if (GetWorld()->LineTraceSingleByObjectType(
				Hit, GetActorLocation(), GetActorLocation() + Dir2D * LaunchRM * M2CM, OQ, QP))
		{
			RMEff = FMath::Max(0.f, Hit.Distance / M2CM - 0.5f);
		}
		GlideVelCms = Dir2D * TURF_LaunchMps * M2CM;
		GlideRemCm = RMEff * M2CM;
		Phase = EPhase::Glide;
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] v37 前方射出: 低伸 %.1fm（指定 %.1fm%s・%.0fm/s・消灯のまま）→ "
		            "着点でその場上昇 → 段階別高度で定常発光"),
		       RMEff, LaunchRM,
		       RMEff < LaunchRM - 0.01f ? TEXT(" = 壁で短縮") : TEXT(""), TURF_LaunchMps);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[TURF] territory 生成 %s by %s at (%.0f, %.0f)m tint=(%.2f,%.2f,%.2f)"
	            "（PE=SLOW のみ v33 §5 / Guardian 列挙せず D-4 / 消灯は撃たない D-2）%s"),
	       *Def.Id, InOwner ? *InOwner->GetName() : TEXT("?"),
	       GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM, Tint.R, Tint.G, Tint.B,
	       GXGearTurfLifeMul != 1.f
	           ? *FString::Printf(TEXT("〔リグ: 寿命 ×%.1f = %.0fs〕"), GXGearTurfLifeMul, LifeSecEff)
	           : TEXT(""));
	ApplyStage(TEXT("生成"));
	++XGearTurf::Stats().Launched;
}

void AXGearTurfBall::NotifyConsumedInto(AXGearTurfBall* Territory)
{
	// 合体で消滅（docs/31 v2: 差し出した球は消費される = CD・Energy・球の三重の代償）。
	// 所有者の MaxActive 枠は解放（CD は通常どおり走り続ける）。
	bBeingConsumed = true;
	AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(), Tint, 0.9f);
	if (AXGearPawn* O = OwnerPawn.Get())
	{
		O->TurfActive = FMath::Max(0, O->TurfActive - 1);
	}
	Destroy();
}

AXGearTurfBall::FPick AXGearTurfBall::PickTarget()
{
	// v28（docs/31 v2 §3）:
	//  優先 1 = **そらし（decoy）**: range 内の「非貢献者が打ち上げた球」。
	//  優先 2 = 非貢献者の機体（プレイヤー・徘徊）。消灯中は対象外（D-2）。
	//  🔴 PE（AXGearMob）は**候補として列挙しない** — 狩場を守る装置が獲物を撃ってはならない
	//     （v28 裁定1）。Guardian も従来どおり（D-4）。候補 iterator が無いことが構造的証明。
	FPick Out;
	const FVector Me = GetActorLocation();
	const float R = St().RangeM;

	// 🔴 v45 §6c（docs/31 v5）: **そらし（decoy 優先）廃止** — 読まれていない複雑さ。
	//   レーザーは侵入機体のみへ（縄張り = 私有狩場の圧に一本化）
	AXGearTurfBall* BestOrb = nullptr;
	float BestOrbD = R;
	for (TActorIterator<AXGearTurfBall> It(GetWorld()); false && It; ++It)
	{
		AXGearTurfBall* O = *It;
		if (O == this || !O->IsConsumable())
		{
			continue;
		}
		AXGearPawn* OOwner = O->GetOwnerPawn();
		if (!OOwner || IsContributor(OOwner))
		{
			continue;   // 貢献者の球は同盟 — 撃たない
		}
		const float D = FVector::Dist2D(O->GetActorLocation(), Me) / M2CM;
		if (D <= R && (D < BestOrbD || !BestOrb))
		{
			BestOrbD = D;
			BestOrb = O;
		}
	}

	// 優先 2: 機体（＋侵入/免疫/D-2 の勘定）
	AXGearPawn* BestPawn = nullptr;
	float BestD = R;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P == OwnerPawn.Get() || P->IsDying())
		{
			continue;
		}
		const float D = FVector::Dist2D(P->GetActorLocation(), Me) / M2CM;
		if (D > R)
		{
			SeenInside.Remove(P->GetUniqueID());
			continue;
		}
		if (IsContributor(P))
		{
			if (!SeenImmune.Contains(P->GetUniqueID()))
			{
				SeenImmune.Add(P->GetUniqueID());
				++XGearTurf::Stats().ImmuneSkips;
				UE_LOG(LogTemp, Warning, TEXT("[TURF] 免疫スキップ %s（貢献者 = 通行料は支払い済み）"),
				       *P->GetName());
			}
			continue;
		}
		if (!SeenInside.Contains(P->GetUniqueID()))
		{
			SeenInside.Add(P->GetUniqueID());
			++XGearTurf::Stats().Intrusions;
			UE_LOG(LogTemp, Warning, TEXT("[TURF] 侵入検知 %s（非貢献者 / 距離 %.0fm / 段階 %d）"),
			       *P->GetName(), D, Stage);
		}
		if (P->IsStealth())
		{
			++XGearTurf::Stats().StealthSkipped;   // D-2 = 対価を払わない唯一の侵入手段（保護）
			continue;
		}
		++Out.GearsInRange;
		if (D < BestD || !BestPawn)
		{
			BestD = D;
			BestPawn = P;
		}
	}

	// 🔴 v38 §5（docs/31 v4・Ric 裁定）: PE を撃つのは既定で**やめた**（v33 §5 解禁の撤回）。
	//   経緯 = v28 除外 → v33 解禁 → v38 再除外。分母（範囲内 PE scan）は数え続け、
	//   照射 0 を**逆向きの陰性対照**として証明する（xgear.TurfHitPE 1 で v33 挙動へ戻せる）。
	AXGearMob* BestMob = nullptr;
	float BestMobD = R;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (M->MobState == EMobState::Dead)
		{
			continue;
		}
		const float D = FVector::Dist2D(M->GetActorLocation(), Me) / M2CM;
		if (D <= R && (D < BestMobD || !BestMob))
		{
			BestMobD = D;
			BestMob = M;
		}
	}
	if (BestMob)
	{
		++XGearTurf::Stats().PEInRangeScans;   // scan 単位で 1（照射しなくても「居た」は数える = 分母）
	}
	if (GXGearTurfHitPE == 0)
	{
		BestMob = nullptr;   // 既定 = PE を的にしない（機体・そらし・フレアのみ）
	}

	// ---- v32 §6 フレア: 偽の光は**機体と同格の候補**（docs/32「turf ball のターゲティングを
	//      騙せる」）。最寄りの機体より近いフレアが居ればそちらを撃つ = 通行料の浪費 ----
	for (TActorIterator<AXGearFlare> It(GetWorld()); It; ++It)
	{
		AXGearFlare* Fl = *It;
		AXGearPawn* Shooter = Fl->GetShooter();
		if (Shooter && (Shooter == OwnerPawn.Get() || IsContributor(Shooter)))
		{
			continue;   // 主・貢献者の偽者には騙されない（免疫の光は撃たない）
		}
		const float D = FVector::Dist2D(Fl->GetActorLocation(), Me) / M2CM;
		if (D <= R && D < BestD)
		{
			BestD = D;
			BestPawn = nullptr;
			Out.Target = Fl;   // 機体より近い偽の光 → 的を差し替え
		}
	}
	if (Out.Target && !BestPawn)
	{
		return Out;   // フレアが的（[FLARE] 空砲ログは Fire 側）
	}

	if (BestOrb)
	{
		Out.Target = BestOrb;
		Out.bDecoy = true;
		if (Out.GearsInRange > 0)
		{
			++XGearTurf::Stats().Diverts;
			UE_LOG(LogTemp, Warning,
			       TEXT("[TURF] そらし成立 = レーザーは %s（%s の球）へ — 機体 %d 体より優先"),
			       *BestOrb->GetName(),
			       BestOrb->GetOwnerPawn() ? *BestOrb->GetOwnerPawn()->GetName() : TEXT("?"),
			       Out.GearsInRange);
		}
		return Out;
	}
	Out.Target = BestPawn;
	if (!Out.Target && BestMob)
	{
		Out.Target = BestMob;   // v33 §5: 侵入機体が居ないときだけ獲物を柔らかくする（撃退が本務）
	}
	return Out;
}

void AXGearTurfBall::DrawBeamTo(const FVector& TargetLoc, float ThickK)
{
	XGEAR_GT_SCOPE("TurfBall.DrawBeamTo");
	BeamA = GetActorLocation();
	BeamB = TargetLoc;
	BeamThickK = ThickK;
	BeamSpinT = 0.f;
	BeamT = 0.18f;
	Beam->SetVisibility(true);
	UpdateBeamFx(0.f);
}

void AXGearTurfBall::UpdateBeamFx(float Dt)
{
	XGEAR_GT_SCOPE("TurfBall.UpdateBeamFx");
	// v33 §6（docs/33）: 攻撃演出 = 段階別レーザー。S1 = 細い回転 / S2 = 太い回転（太さは
	// registry BeamScale が既に段階差を持つ）/ S3 = 振り半径・回転数を上げた「火炎放射風の広がる照射」
	// （+ 着弾側の火花は Fire 側）。実装は既存ビーム 1 本の**歳差** — 新規ライト・コンポーネントなし
	// = v30 の教訓（灯を積まない）。[PERFW] 60fps ゲートは §9 で最悪ケース実測。
	BeamSpinT += Dt;
	const FVector Axis = (BeamB - BeamA).GetSafeNormal();
	FVector P1, P2;
	Axis.FindBestAxisVectors(P1, P2);
	const float RadM = (Stage >= 3) ? 0.85f : 0.30f;
	const float RotHz = (Stage >= 3) ? 9.f : 6.f;
	const float W = 2.f * PI * RotHz * BeamSpinT;
	const FVector B2 = BeamB + (P1 * FMath::Cos(W) + P2 * FMath::Sin(W)) * RadM * M2CM;
	Beam->SetWorldLocation((BeamA + B2) * 0.5f);
	Beam->SetWorldRotation(FRotationMatrix::MakeFromZ(B2 - BeamA).Rotator());
	Beam->SetWorldScale3D(FVector(BeamThickK * St().BeamScale, BeamThickK * St().BeamScale,
	                              FVector::Dist(BeamA, B2) / 100.f));
}

void AXGearTurfBall::Fire(AActor* T)
{
	// ---- 🔴 v45 §6c: decoy 吸収 = 増長は**廃止**（段階成長 = 時間 + 主の捕獲数の単純式へ）----
	if (AXGearTurfBall* Decoy = Cast<AXGearTurfBall>(T); false && Decoy)
	{
		if (!Decoy->IsConsumable())
		{
			return;
		}
		AXGearPawn* Payer = Decoy->GetOwnerPawn();
		DrawBeamTo(Decoy->GetActorLocation(), 0.12f);
		++XGearTurf::Stats().Absorbs;
		const int32 MaxN = FMath::Min(Def.Stages.Num(), (int32)TURF_MaxStage);
		if (Payer)
		{
			Contributors.Add(Payer->GetUniqueID());
			SeenImmune.Remove(Payer->GetUniqueID());   // 免疫ログを改めて出せるように
			UE_LOG(LogTemp, Warning,
			       TEXT("[TURF] 貢献者登録 %s（球を差し出した = CD・Energy・球の三重の代償）"),
			       *Payer->GetName());
		}
		if (Stage < MaxN)
		{
			++Stage;
			UE_LOG(LogTemp, Warning, TEXT("[TURF] 吸収 → 合体 → **段階 %d へ増長**（%s の球を消費）"),
			       Stage, Payer ? *Payer->GetName() : TEXT("?"));
			ApplyStage(TEXT("吸収"));
		}
		else
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[TURF] 吸収（段階上限 %d — 増長なし・通行料としては成立）"), Stage);
		}
		Decoy->NotifyConsumedInto(this);
		return;
	}

	// ---- v32 §6 フレア = 空砲（docs/32）: 偽の光へレーザーを浪費する。誰にも何も起きない
	//      = 騙し成立そのもの（フレアは判定を持たない純粋な光。HP 不変の機械保証）--------
	if (AXGearFlare* Fl = Cast<AXGearFlare>(T))
	{
		DrawBeamTo(Fl->GetActorLocation(), 0.10f);
		UE_LOG(LogTemp, Warning,
		       TEXT("[FLARE] turf %s がフレア %s へ空砲（%s の偽の光 = 通行料の浪費 / 騙し成立）"),
		       *GetName(), *Fl->GetName(),
		       Fl->GetShooter() ? *Fl->GetShooter()->GetName() : TEXT("?"));
		return;
	}

	// ---- v33 §5: PE への照射 = **SLOW のみ**（docs/33。BLIND は PE に視覚概念がなく無意味 /
	//      🔴 HP は 1 も削らない = 体当たりで狩る流儀・死の経路は執行のみ、いずれも不変）----
	if (AXGearMob* M = Cast<AXGearMob>(T))
	{
		const FTurfStage& SM = St();
		float SlowSecM = 3.f;
		for (const FTurfEffect& E : Def.Effects)
		{
			if (E.Prim == ETurfPrim::Slow)
			{
				SlowSecM = E.Sec;
			}
		}
		const float MobHpBefore = M->TurfHp();
		M->ApplyTurfSlow(SM.SlowMul, SlowSecM);
		if (!FMath::IsNearlyEqual(MobHpBefore, M->TurfHp()))
		{
			++XGearTurf::Stats().HpViolations;
			UE_LOG(LogTemp, Error, TEXT("[TURF] 🔴 PE の HP が変化 %.1f → %.1f（殺さない原則の違反）"),
			       MobHpBefore, M->TurfHp());
		}
		++XGearTurf::Stats().FiredAtPE;
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] 照射 S%d → PE %s SLOW(%.2f,%.1fs)（BLIND なし / HP %.0f→%.0f = 不変 / "
		            "獲物を柔らかくする = 狩り効率装置）"),
		       Stage, *M->GetName(), SM.SlowMul, SlowSecM, MobHpBefore, M->TurfHp());
		DrawBeamTo(M->GetActorLocation(), 0.12f);
		if (Stage >= 3)
		{
			// v33 §6: S3 = 火炎放射風（着弾側に自機色の火花散布。ライト非搭載 = 60fps を侵さない）
			AXGearShardBurst::SpawnBurst(GetWorld(), M->GetActorLocation(), Tint, 0.45f);
		}
		return;
	}

	// ---- 機体への照射 = デバフのみ（🔴 HP は 1 も削らない = 死の経路は執行のみ）--------
	AXGearPawn* P = Cast<AXGearPawn>(T);
	if (!P)
	{
		return;
	}
	const FTurfStage& S = St();
	const float HpBefore = P->HP;
	float SlowSec = 3.f, BlindSec = 3.f;
	for (const FTurfEffect& E : Def.Effects)
	{
		(E.Prim == ETurfPrim::Slow ? SlowSec : BlindSec) = E.Sec;
	}
	P->ApplyTurfSlow(S.SlowMul, SlowSec, Def.Id);
	P->ApplyTurfBlind(S.BlindMul, BlindSec, Def.Id);
	const float HpAfter = P->HP;
	if (!FMath::IsNearlyEqual(HpBefore, HpAfter))
	{
		++XGearTurf::Stats().HpViolations;
		UE_LOG(LogTemp, Error, TEXT("[TURF] 🔴 HP が変化 %.1f → %.1f（殺さない原則の違反）"),
		       HpBefore, HpAfter);
	}
	++XGearTurf::Stats().FiredAtGears;
	UE_LOG(LogTemp, Warning,
	       TEXT("[TURF] 照射 S%d → %s SLOW(%.2f,%.1fs) BLIND(%.2f,%.1fs)（HP %.0f→%.0f = 不変）"),
	       Stage, *T->GetName(), S.SlowMul, SlowSec, S.BlindMul, BlindSec, HpBefore, HpAfter);
	DrawBeamTo(T->GetActorLocation(), 0.12f);
	if (Stage >= 3)
	{
		// v33 §6: S3 = 火炎放射風（着弾側に自機色の火花散布）
		AXGearShardBurst::SpawnBurst(GetWorld(), T->GetActorLocation(), Tint, 0.45f);
	}
}

void AXGearTurfBall::SetShieldTarget(AXGearCaptureDrone* D)
{
	SeekDrone = D;
}

void AXGearTurfBall::PodFizzle(const TCHAR* Why)
{
	UE_LOG(LogTemp, Warning, TEXT("[TURF] ポッド消滅（%s）%s"), Why,
	       OwnerPawn.IsValid() ? *OwnerPawn->GetName() : TEXT("?"));
	if (AXGearPawn* O = OwnerPawn.Get())
	{
		O->TurfActive = FMath::Max(0, O->TurfActive - 1);
	}
	Destroy();
}

// v49 §6: 低伸 Glide の残距離を使い切る前でも、自分のドローンへ向けて吸着飛行 → 傘展開。
//   吸収・時間切れの帳簿はドローン側（ShieldHits/ShieldT）が持ち、終了時に PodFizzle を呼ぶ。
void AXGearTurfBall::TickShieldPod(float Dt)
{
	XGEAR_GT_SCOPE("TurfBall.TickShieldPod");
	AXGearCaptureDrone* D = SeekDrone.Get();
	if (bPodAttached)
	{
		if (!D)
		{
			PodFizzle(TEXT("ドローン消滅と共に"));
			return;
		}
		// v51 §2: 発生器はバブル（吊られた PE）の直上に停留（TURF_01 glb の意匠のまま）
		SetActorLocation(D->GetHeldLoc() + FVector(0.f, 0.f, 2.0f * M2CM));
		AddActorLocalRotation(FRotator(0.f, 60.f * Dt, 0.f));
		return;
	}
	if (!D || !OwnerPawn.IsValid())
	{
		PodFizzle(TEXT("ドローン喪失（飛行中）"));
		return;
	}
	const FVector T = D->GetHeldLoc();   // v51 §2: 吸着先 = 吊られた PE（バブル中心）
	const FVector To = T - GetActorLocation();
	const float StepCm = TURF_PodSeekMps * M2CM * Dt;
	if (To.Size() <= FMath::Max(StepCm, 1.8f * M2CM))
	{
		bPodAttached = true;
		SetActorLocation(T + FVector(0.f, 0.f, 1.4f * M2CM));
		D->AttachShield(this);
	}
	else
	{
		SetActorLocation(GetActorLocation() + To.GetSafeNormal() * StepCm);
	}
}

void AXGearTurfBall::Tick(float Dt)
{
	XGEAR_GT_SCOPE("TurfBall.Tick");
	Super::Tick(Dt);
	// 🔴 v49 §6 転生（docs/49 / docs/31 v6）: シールドポッド = 転生後の**唯一の実経路**。
	//   E は自分の浮上ドローンが居る時のみ発射でき、必ず SeekDrone 付きで湧く →
	//   以下の旧 FSM（縄張り: Ascend/Armed/レーザー/環）は不達のまま残置（履歴・再開余地）。
	if (SeekDrone.IsValid() || bPodAttached)
	{
		TickShieldPod(Dt);
		return;
	}
	// 🔴 v62-12 §5: 護衛球（盗みの応酬）は縄張り FSM を通さない専用の相
	if (bStealGuard)
	{
		TickStealGuard(Dt);
		return;
	}
	// 🔴 v45 §6c（docs/31 v5）: 段階成長 = **時間 + 主の捕獲数**の単純式（吸収合体は廃止）。
	AliveSec += Dt;
	{
		const int32 MaxN = FMath::Min(Def.Stages.Num(), (int32)TURF_MaxStage);
		const int32 Want = FMath::Clamp(
			1 + int32(AliveSec / V45::TurfStageSec) + OwnerCaps / V45::TurfCapsPerStage, 1, MaxN);
		if (Want > Stage)
		{
			Stage = Want;
			ApplyStage(TEXT("成長(時間+主の捕獲)"));
			UE_LOG(LogTemp, Warning,
			       TEXT("[TURF] 段階 %d へ成長（%.0fs 経過 + 主の捕獲 %d = 単純式 v45）"),
			       Stage, AliveSec, OwnerCaps);
		}
	}
	PhaseT += Dt;
	// v30: 光柱の個別 OFF + v33 §2: 上昇中は掲揚しない（縄張り未成立 = 格の告知はまだ嘘）。
	// v37: 低伸（Glide）中も同じ理由で非掲揚。可視の書き手はこの 1 行のみ（v32 の一元化規律）
	Pillar->SetVisibility(GXGearTurfPillar != 0
	                      && Phase != EPhase::Ascend && Phase != EPhase::Glide);
	// 🔴 v42 §5: 縄張り範囲の地面ディスク（見た目=判定）。範囲が有効な相でのみ・半径 = StageRangeM。
	//   ローカルプレイヤーが貢献者なら自機色（安全）/ 非貢献者なら警告色（入ると SLOW）= 免疫の可視化。
	if (RingISM)
	{
		const bool bShowRing = (Phase == EPhase::Arming || Phase == EPhase::Armed
		                        || Phase == EPhase::Firing);
		// 点線リング（輪郭）を外周に並べる。半径 = StageRangeM。段階で本数を増やして密度を保つ。
		const int32 Seg = FMath::Clamp(FMath::RoundToInt(StageRangeM() * 2.2f), 24, 96);
		if (bShowRing)
		{
			const FVector C = GetActorLocation();
			const float RCm = StageRangeM() * M2CM;
			if (RingISM->GetInstanceCount() != Seg)
			{
				RingISM->ClearInstances();
				for (int32 i = 0; i < Seg; ++i)
				{
					const float Ang = (2.f * PI * i) / Seg;
					const FVector P(C.X + RCm * FMath::Cos(Ang), C.Y + RCm * FMath::Sin(Ang), BaseZCm + 8.f);
					// 小片（0.6m 角・薄い）= 走行を妨げない点線。世界（絶対）座標で配置。
					RingISM->AddInstance(FTransform(FRotator::ZeroRotator, P, FVector(0.6f, 0.6f, 0.04f)));
				}
			}
			else
			{
				// 半径が動く（段階変化）ときは位置を更新
				for (int32 i = 0; i < Seg; ++i)
				{
					const float Ang = (2.f * PI * i) / Seg;
					const FVector P(C.X + RCm * FMath::Cos(Ang), C.Y + RCm * FMath::Sin(Ang), BaseZCm + 8.f);
					RingISM->UpdateInstanceTransform(i,
						FTransform(FRotator::ZeroRotator, P, FVector(0.6f, 0.6f, 0.04f)), true, (i == Seg - 1), false);
				}
			}
			RingISM->SetVisibility(true);
			if (RingMid)
			{
				FLinearColor RC = Tint;   // 既定 = 所有者色（貢献者 = 安全）
				if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
				{
					if (AXGearPawn* LP = Cast<AXGearPawn>(PC->GetPawn()))
					{
						if (!IsContributor(LP)) { RC = FLinearColor(2.0f, 0.35f, 0.30f); }   // 非貢献者=警告
					}
				}
				RingMid->SetVectorParameterValue(TEXT("GlowColor"), RC * 1.4f);
			}
		}
		else if (RingISM->GetInstanceCount() > 0)
		{
			RingISM->ClearInstances();
		}
	}
	if (BeamT > 0.f)
	{
		UpdateBeamFx(Dt);   // v33 §6: 回転レーザー（S1 細 / S2 太 / S3 火炎放射風）
		BeamT -= Dt;
		if (BeamT <= 0.f)
		{
			Beam->SetVisibility(false);
		}
	}
	// v28 裁定 5「高度 = 告知」: 段階の目標高度へ常時追従（吸収後の再上昇もここが担う）
	if (Phase == EPhase::Arming || Phase == EPhase::Armed || Phase == EPhase::Firing)
	{
		FVector L = GetActorLocation();
		L.Z = FMath::FInterpTo(L.Z, BaseZCm + St().HeightM * M2CM, Dt, 2.5f);
		SetActorLocation(L);
	}
	switch (Phase)
	{
	case EPhase::Glide:
	{
		// v37: 前方低伸（低く平ら・直線・一定速）。残距離を使い切ったら着点 = その場上昇へ
		const FVector Step = GlideVelCms * Dt;
		const float StepCm = Step.Size();
		if (StepCm >= GlideRemCm)
		{
			AddActorWorldOffset(GlideVelCms.GetSafeNormal() * GlideRemCm);
			GlideRemCm = 0.f;
			BaseZCm = GetActorLocation().Z;   // 段階高度の基準 = 着点（低伸は水平なので実質同値）
			Phase = EPhase::Ascend;
			PhaseT = 0.f;
			UE_LOG(LogTemp, Log, TEXT("[TURF] v37 着点 (%.0f, %.0f)m → その場上昇"),
			       GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM);
		}
		else
		{
			AddActorWorldOffset(Step);
			GlideRemCm -= StepCm;
		}
		break;
	}
	case EPhase::Ascend:
	{
		FVector L = GetActorLocation();
		L.Z = FMath::FInterpTo(L.Z, BaseZCm + St().HeightM * M2CM, Dt, 6.f);
		SetActorLocation(L);
		if (FMath::Abs(L.Z - (BaseZCm + St().HeightM * M2CM)) < 20.f)
		{
			Phase = EPhase::Arming;   // v33 §2: 到達 = ここから光の言語（柱の可視は Tick 冒頭が一元管理）
			PhaseT = 0.f;
		}
		break;
	}
	case EPhase::Arming:
		Light->SetIntensity(LightIEff * (0.5f + 0.3f * FMath::Sin(PhaseT * 4.f)));
		if (PhaseT >= Def.ArmSec)
		{
			Phase = EPhase::Armed;
			PhaseT = 0.f;
			LifeT = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[TURF] armed %s（+%.1fs）段階 %d 範囲 %.0fm 寿命 %.0fs"),
			       *Def.Id, Def.ArmSec, Stage, St().RangeM, LifeSecEff);
		}
		break;
	case EPhase::Armed:
	{
		// 段階が上がるほど強い脈動（高度 + 光量 = 遠くから縄張りの格が読める）
		Light->SetIntensity(LightIEff * St().BeamScale * (1.6f + 0.8f * FMath::Sin(PhaseT * 9.f)));
		LifeT += Dt;
		FireCdT -= Dt;
		ScanT -= Dt;
		if (LifeT >= LifeSecEff)
		{
			Phase = EPhase::Expire;
			break;
		}
		if (FireCdT <= 0.f && ScanT <= 0.f)
		{
			ScanT = 0.2f;
			const FPick Pick = PickTarget();
			if (Pick.Target)
			{
				FireTarget = Pick.Target;
				Phase = EPhase::Firing;
				PhaseT = 0.f;
			}
		}
		break;
	}
	case EPhase::Firing:
	{
		Light->SetIntensity(LightIEff * St().BeamScale * (2.2f + PhaseT * 6.f));   // 予告 0.4s の増光（維持）
		AActor* T = FireTarget.Get();
		bool bLost = !T
			|| FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM > St().RangeM;
		if (AXGearPawn* TP = Cast<AXGearPawn>(T))
		{
			bLost |= TP->IsStealth() || IsContributor(TP);
		}
		if (AXGearMob* TM = Cast<AXGearMob>(T))
		{
			bLost |= TM->MobState == EMobState::Dead;   // v33 §5: 予告中に死んだ獲物は撃たない
		}
		if (AXGearTurfBall* TO = Cast<AXGearTurfBall>(T))
		{
			bLost |= !TO->IsConsumable();
		}
		if (bLost)
		{
			UE_LOG(LogTemp, Log, TEXT("[TURF] 照射キャンセル（範囲外/消灯/免疫/消滅）"));
			Phase = EPhase::Armed;
			FireTarget = nullptr;
			break;
		}
		if (PhaseT >= TURF_FireWindupSec)
		{
			Fire(T);
			FireCdT = Def.FireInterval;
			FireTarget = nullptr;
			Phase = EPhase::Armed;
		}
		break;
	}
	case EPhase::Expire:
		// 🔴 貢献者リストはインスタンスと共に消える = 再打ち上げは白紙（通行料は縄張りごと）
		AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(), Tint, 0.8f);
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] expire %s（寿命 %.0fs / 最終段階 %d / 貢献者 %d 名 → **白紙**）"),
		       *Def.Id, LifeSecEff, Stage, Contributors.Num());
		if (AXGearPawn* O = OwnerPawn.Get())
		{
			O->TurfActive = FMath::Max(0, O->TurfActive - 1);
		}
		Destroy();
		break;
	}
}

// ================= 🔴 v62-12 §5: 盗みの応酬（護衛球）=================
//   シールド射出者の真下に置かれ、横取りに来た機体を押しのける。
//   🔴 **死の経路 = 執行のみ は不変** — HP を一切削らない。効果は押し出しと減速だけで、
//     どちらも既存の族（KB / TurfSlow）に載せる。新しい死因を作らない。
void AXGearTurfBall::MakeStealGuard(AXGearPawn* Master)
{
	bStealGuard = true;
	GuardMaster = Master;
	GuardCdT = 0.f;
	// 🔴 v62-18 §2(a)（Ric 裁定・順序指定）: **範囲を先に読めるようにする。**
	//   融合の条件を先に緩めると「なぜ融合したか分からない」状態になり、
	//   共犯関係という設計意図が伝わらない。→ まず床を照らして範囲を見せる。
	//   真下向きスポットの**接地円がそのまま反撃半径** = 見た目 = 判定（R-3）。
	//   発光する円盤メッシュは円盤禁止法（docs/13 §25）違反なので使わない。
	if (!RangeLight)
	{
		RangeLight = NewObject<USpotLightComponent>(this, TEXT("TurfRangeLight"));
		RangeLight->SetupAttachment(RootComponent);
		RangeLight->RegisterComponent();
		RangeLight->SetCastShadows(false);
	}
	{
		using namespace XGearTuning;
		const float ZCm = V62P::RangeLightZM * M2CM;
		RangeLight->SetRelativeLocation(FVector(0.f, 0.f, ZCm));
		RangeLight->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));   // 真下
		const float R = GuardRangeM();
		const float Outer = FMath::RadiansToDegrees(FMath::Atan2(R, V62P::RangeLightZM));
		RangeLight->SetOuterConeAngle(FMath::Clamp(Outer, 5.f, 78.f));
		RangeLight->SetInnerConeAngle(FMath::Clamp(Outer * V62P::RangeLightInner, 3.f, 77.f));
		RangeLight->SetAttenuationRadius((V62P::RangeLightZM + R + 2.f) * M2CM);
		RangeLight->SetIntensity(V62P::RangeLightLm);
		// 🔴 所有者の機体色で染める = 「誰の縄張りか」が光で読める（Ric 指定）
		RangeLight->SetLightColor(Master ? Master->GetTintColor().ToFColor(true)
		                                 : FColor(150, 190, 255));
		RangeLight->SetVisibility(true);
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] v62-18 §2(a) 範囲ライト: 半径 %.1fm（扇 ±%.1f° / 原点 +%.1fm / %.0flm）"
		            " = 接地円が反撃半径そのもの"),
		       R, Outer, V62P::RangeLightZM, V62P::RangeLightLm);
	}
	if (Pillar) { Pillar->SetVisibility(false); }   // 光柱は「格」の告知 = 護衛球は掲げない
	// 🔴 v62-14 §2（Ric 実走裁定 = **空中滞在が正**）: 護衛球も通常 turf と同じ高さへ上げる。
	//   真因（コードで確定）= v62-12 §5 の護衛球は `TickStealGuard` で早期 return しており、
	//   通常 turf が通る **Ascend 相（BaseZCm + HeightM まで上昇）を丸ごと飛ばしていた**。
	//   そのため「敵の発射機由来 = 空中 / 自機のシールド随伴 = 地面」という差異が出ていた。
	//   → 射出者の真下という **水平位置は v62-12 §5 のまま**、そこで**空中に留まる**。
	BaseZCm = GetActorLocation().Z;
}

void AXGearTurfBall::TickStealGuard(float Dt)
{
	XGEAR_GT_SCOPE("TurfBall.TickStealGuard");
	AliveSec += Dt;
	PhaseT += Dt;
	GuardCdT = FMath::Max(0.f, GuardCdT - Dt);
	// 🔴 v62-14 §2: 空中へ上げる（通常 turf の Ascend と**同じ式・同じ高さ**を使う =
	//   「敵のは浮くのに自分のは浮かない」を構造的に消す。別の上げ方を書かない）。
	{
		FVector L = GetActorLocation();
		L.Z = FMath::FInterpTo(L.Z, BaseZCm + St().HeightM * M2CM, Dt, 6.f);
		SetActorLocation(L);
	}
	// 主が消えた / 主のシールドが尽きた = 護衛の意味が無いので退場（残り続けて場を汚さない）
	AXGearPawn* M = GuardMaster.Get();
	if (!M || M->IsDying() || AliveSec > TURF_ShieldSec)
	{
		if (M) { M->TurfActive = FMath::Max(0, M->TurfActive - 1); }
		Destroy();
		return;
	}
	if (GuardCdT > 0.f)
	{
		return;
	}
	// 半径内の**他機**へ反撃（主は対象外 = 自分の球に弾かれない）
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P == M || P->IsDying() || P->bSessionFrozen)
		{
			continue;
		}
		const FVector Here = GetActorLocation();
		const float D = FVector::Dist2D(P->GetActorLocation(), Here) / M2CM;
		if (D > GuardRangeM())
		{
			continue;
		}
		FVector Push = (P->GetActorLocation() - Here);
		Push.Z = 0.f;
		Push = Push.GetSafeNormal();
		if (Push.IsNearlyZero()) { Push = FVector(1.f, 0.f, 0.f); }
		// 🔴 HP は削らない。押し出し + 減速のみ（既存の族に載せる = 新しい死因を作らない）
		// 🔴 v62-14 §3: 強化個体は**攻撃が増す**（押出・減速・手数）。HP は依然として削らない。
		const bool bF = IsFused();
		P->ApplyPushback(Push, bF ? V62P::FusedGuardKB : V62M::TurfGuardKB);
		P->ApplyTurfSlow(bF ? V62P::FusedSlow : V62M::TurfGuardSlow,
		                 bF ? V62P::FusedSlowSec : V62M::TurfGuardSlowSec,
		                 bF ? TEXT("強化護衛球") : TEXT("護衛球"));
		GuardCdT = bF ? V62P::FusedGuardCd : V62M::TurfGuardCd;
		++GuardHits;
		if (GuardHits <= 3)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[TURF] v62-12 §5 応酬 #%d: %s が %s を押しのけた（%.1fm / 押出 %.0fm/s / "
			            "減速 ×%.2f / HP 不変）"),
			       GuardHits, *GetName(), *P->GetName(), D, V62M::TurfGuardKB, V62M::TurfGuardSlow);
		}
		break;
	}
}

// ================= 🔴 v62-14 §3: 融合強化（縄張りの共犯関係）=================
float AXGearTurfBall::GuardRangeM() const
{
	return IsFused() ? V62P::FusedGuardRM : V62M::TurfGuardRM;
}

bool AXGearTurfBall::TryAbsorb(AXGearTurfBall* Incoming)
{
	// Incoming は「吸われる個体」（未生成なら nullptr 可 = 射出を吸収に振り替える経路）
	if (!IsValid(this))
	{
		return false;
	}
	if (FuseStage >= V62P::FuseMaxStage)
	{
		return false;   // 上限（CFG・初期は 1 段）に達している = これ以上は吸わない
	}
	// 同じ**縄張りの内**か（既存個体の範囲で判定する = 「縄張り内で射出した」の定義そのもの）
	if (Incoming)
	{
		const float D = FVector::Dist2D(Incoming->GetActorLocation(), GetActorLocation()) / M2CM;
		if (D > StageRangeM() * V62P::FuseRangeMul) { return false; }
	}
	++FuseStage;
	FuseFlashT = V62P::FuseFlashSec;
	// 🔴 「2 つが 1 つになった」と**見て分かる**こと（Ric 要件）:
	//   ①吸収の閃光 ②**意匠そのものが変わる**（TURF_FUSED_01）③一回り大きい ④光が強まる
	if (Body)
	{
		// 🔴 v62-15 §1: 融合の姿は**専用資産**へ差し替える（プロキシの拡大で済ませない）。
		//   材は**資産のまま**（再着色しない = King §3 同法）。寸法はランタイム正規化。
		static bool bFusedTried = false;
		static UStaticMesh* FusedSM = nullptr;
		if (!bFusedTried)
		{
			bFusedTried = true;
			FusedSM = LoadObject<UStaticMesh>(nullptr,
				TEXT("/Game/XGear/AI/TURF_FUSED_01/TURF_FUSED_01_ai/StaticMeshes/TURF_FUSED_01_ai.TURF_FUSED_01_ai"));
			if (FusedSM)
			{
				FusedSM->AddToRoot();   // 不具合39 規約: プロセス寿命キャッシュは GC ルート固定
				const FVector Sp = FusedSM->GetBounds().BoxExtent * 2.f / M2CM;
				UE_LOG(LogTemp, Warning,
				       TEXT("[TURF] v62-15 TURF_FUSED_01 uasset 実測 資産寸=(%.2f, %.2f, %.2f)m"
				            " → ランタイム正規化"), Sp.X, Sp.Y, Sp.Z);
			}
			else
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[TURF] v62-15 TURF_FUSED_01 なし → プロキシ拡大で続行（02 の取込を確認）"));
			}
		}
		if (FusedSM)
		{
			Body->SetStaticMesh(FusedSM);
			// 材は資産のまま = 上書きしない（Mid を当てない）
			const float SpanM = FMath::Max(0.05f,
				FusedSM->GetBounds().BoxExtent.GetMax() * 2.f / M2CM);
			// 寸法は通常 turf と**同じ単一真実源**（TURF_BodySpanM）に融合倍率を掛ける
			const float WantM = TURF_BodySpanM * V62P::FuseScaleMul;
			Body->SetWorldScale3D(FVector(WantM / SpanM));
		}
		else
		{
			Body->SetWorldScale3D(Body->GetComponentScale() * V62P::FuseScaleMul);
		}
	}
	if (Light)
	{
		LightIEff *= 1.5f;
		Light->SetIntensity(LightIEff);
	}
	AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
	                             FLinearColor(1.4f, 0.9f, 2.2f), 0.6f, nullptr, 40.f, 1.4f);
	UE_LOG(LogTemp, Warning,
	       TEXT("[TURF] v62-14 §3 融合: %s が %s を吸収 → 強化 %d 段"
	            "（反撃 %.0fm / 押出 %.0fm/s / 減速 ×%.2f / CD %.1fs・**HP は削らない**）"),
	       *GetName(), Incoming ? *Incoming->GetName() : TEXT("射出分"), FuseStage,
	       V62P::FusedGuardRM, V62P::FusedGuardKB, V62P::FusedSlow, V62P::FusedGuardCd);
	return true;
}
