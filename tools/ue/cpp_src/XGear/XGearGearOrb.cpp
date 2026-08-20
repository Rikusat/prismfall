// XGearGearOrb.cpp — v27 打ち上げ球（正典 = docs/31）
#include "XGearGearOrb.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "HAL/PlatformMisc.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

namespace XGearGorb
{
FGorbStats& Stats()
{
	static FGorbStats S;
	return S;
}

// ---- レジストリ（docs/31 §5。guardian_motions.txt と同方式）---------------------------
// 🔴 起動時検証 = silent pass 封じ: パースエラー / id 重複 / mesh 不在は**全体を無効**にして
//    毎回 🔴 を出す。「壊れた 1 行だけ黙って飛ばす」は次の不具合27 になる。
static bool GParsed = false;
static bool GValid = false;
static TArray<FGorbDef> GDefs;

static bool ParseEffects(const FString& Src, TArray<FGorbEffect>& Out, FString& Err)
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
		FGorbEffect E;
		if (Name == TEXT("SLOW"))
		{
			E.Prim = EGorbPrim::Slow;
		}
		else if (Name == TEXT("BLIND"))
		{
			E.Prim = EGorbPrim::Blind;
		}
		else
		{
			// 🔴 未知プリミティブは黙って既定にしない（docs/31 §5）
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

const TArray<FGorbDef>& Registry(bool& bOutValid)
{
	if (GParsed)
	{
		bOutValid = GValid;
		return GDefs;
	}
	GParsed = true;
	GValid = false;
	GDefs.Reset();

	// env XG_GORB_REGISTRY = 陰性対照用の差し替え（空レジストリ / 壊した行のテスト）
	FString Path = FPlatformMisc::GetEnvironmentVariable(TEXT("XG_GORB_REGISTRY"));
	if (Path.IsEmpty())
	{
		Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/gear_orbs.txt");
	}
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		UE_LOG(LogTemp, Error, TEXT("[GORB] 🔴 レジストリが読めない: %s — GORB は無効"
		       "（ready が data/gear_orbs.txt を Content/XGear/Data へ配る）"), *Path);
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
			UE_LOG(LogTemp, Error, TEXT("[GORB] 🔴 列不足（%d/12）: %s"), C.Num(), *Line);
			bAnyError = true;
			continue;
		}
		for (FString& S : C)
		{
			S = S.TrimStartAndEnd();
		}
		FGorbDef D;
		D.Id = C[0];
		D.Display = C[1];
		D.Mesh = C[2];
		D.Anchor = C[3];
		FString Err;
		if (!ParseEffects(C[4], D.Effects, Err))
		{
			UE_LOG(LogTemp, Error, TEXT("[GORB] 🔴 effects パース失敗（%s）: %s"), *Err, *Line);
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
		if (Ids.Contains(D.Id))
		{
			UE_LOG(LogTemp, Error, TEXT("[GORB] 🔴 orb_id 重複: %s"), *D.Id);
			bAnyError = true;
			continue;
		}
		// mesh 実在検査（STD_PROXY はプロキシ球なので免除）
		if (D.Mesh != TEXT("STD_PROXY"))
		{
			const FString Stem = FPaths::GetBaseFilename(D.Mesh);
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/AI/%s/%s_ai"), *Stem, *Stem);
			if (!FPackageName::DoesPackageExist(Pkg))
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[GORB] 🔴 mesh 未取り込み: %s（%s）— glb を assets/ai_models/gear_orb/ に"
				            "置いて ready（docs/31 §5 の 3 手）。SKIP しない = 全体を無効化"),
				       *D.Mesh, *Pkg);
				bAnyError = true;
				continue;
			}
		}
		Ids.Add(D.Id);
		GDefs.Add(D);
	}
	GValid = !bAnyError && GDefs.Num() > 0;
	// 起動ログ（docs/31 §5: 全 orb_id / mesh / effects を毎起動出力）
	UE_LOG(LogTemp, Warning, TEXT("[GORB] レジストリ %s: %d 件（%s）"),
	       GValid ? TEXT("OK") : TEXT("🔴 無効（上のエラーを直すまで GORB は出ない）"),
	       GDefs.Num(), *Path);
	for (const FGorbDef& D : GDefs)
	{
		FString Fx;
		for (const FGorbEffect& E : D.Effects)
		{
			Fx += FString::Printf(TEXT("%s(%.2f,%.1fs) "),
			                      E.Prim == EGorbPrim::Slow ? TEXT("SLOW") : TEXT("BLIND"), E.A, E.Sec);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[GORB]   %s | %s | mesh=%s | anchor=%s | %s| range=%.0fm arm=%.1fs life=%.0fs 間隔=%.1fs"),
		       *D.Id, *D.Display, *D.Mesh, *D.Anchor, *Fx, D.RangeM, D.ArmSec, D.LifeSec, D.FireInterval);
	}
	bOutValid = GValid;
	return GDefs;
}

void LogVerification(float SessionSec)
{
	const FGorbStats& S = Stats();
	if (S.Launched == 0)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[GORB] 検証 t=%.0fs — 発射 0（出番なし。判定不能 = ✅ を主張しない）"), SessionSec);
		return;
	}
	UE_LOG(LogTemp, Warning, TEXT("===== [GORB] v27 検証（docs/31 §8）t=%.0fs ====="), SessionSec);
	UE_LOG(LogTemp, Warning, TEXT("[GORB] 発射 %d / 照射 %d / 消灯スキップ %d"),
	       S.Launched, S.Fired, S.StealthSkipped);
	UE_LOG(LogTemp, Warning, TEXT("[GORB] HP 変化 %d 件 %s"), S.HpViolations,
	       S.HpViolations == 0 ? TEXT("✅ 殺さない（死の経路 = 執行のみ を厳守）")
	                           : TEXT("🔴 デバフ砲台が HP を削っている — 即修正"));
	UE_LOG(LogTemp, Warning, TEXT("[GORB] D-3 スタック検査 %d 回 / 乗算違反 %d %s"),
	       S.D3StackChecks, S.D3StackViolations,
	       S.D3StackViolations == 0
	           ? (S.D3StackChecks > 0 ? TEXT("✅ 最強 1 本のみ") : TEXT("— 判定不能: 同時付与の出番なし"))
	           : TEXT("🔴 乗算スタックが起きている"));
	UE_LOG(LogTemp, Warning, TEXT("===== [GORB] END ====="));
}
}   // namespace XGearGorb

// =====================================================================================
AXGearGearOrb::AXGearGearOrb()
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
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(
		TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sphere.Succeeded())
	{
		Body->SetStaticMesh(Sphere.Object);
	}
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(
		TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cyl.Succeeded())
	{
		Beam->SetStaticMesh(Cyl.Object);
	}
}

void AXGearGearOrb::BeginPlay()
{
	Super::BeginPlay();
}

void AXGearGearOrb::Setup(AXGearPawn* InOwner, const FGorbDef& InDef)
{
	OwnerPawn = InOwner;
	Def = InDef;
	// 色 = 所有者の機体ライト色（docs/31 §4「1 つのメッシュが全機体の球を兼ねる」）。
	// STD_PROXY は engine 球 = 無彩色。glb 版も無彩色出力が発注規格（§6）。
	if (InOwner)
	{
		if (UPointLightComponent* PL = InOwner->FindComponentByClass<UPointLightComponent>())
		{
			Tint = PL->GetLightColor();
		}
	}
	if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, 2.0f))
	{
		Body->SetMaterial(0, Mid);
	}
	if (UMaterialInstanceDynamic* BMid = XGearMakeGlowMid(this, Tint, 3.0f))
	{
		Beam->SetMaterial(0, BMid);
	}
	Body->SetWorldScale3D(FVector(1.2f));   // docs/31 §6: 直径 1.2m（engine 球 = 1m 基準）
	Light->SetLightColor(Tint.ToFColor(true));
	Light->SetAttenuationRadius(Def.RangeM * M2CM);   // 🔴 光の届く範囲 = 効果範囲（見た目=判定 v18 規律）
	Light->SetIntensity(800.f);
	TargetZCm = GetActorLocation().Z + 6.0f * M2CM;   // GORB_HeightM 相当（Def 化は将来）
	Phase = EPhase::Ascend;
	UE_LOG(LogTemp, Warning,
	       TEXT("[GORB] launch %s by %s at (%.0f, %.0f)m tint=(%.2f,%.2f,%.2f) range=%.0fm"
	            "（Guardian は対象外 = 列挙しない D-4 / 消灯中は撃たない D-2）"),
	       *Def.Id, InOwner ? *InOwner->GetName() : TEXT("?"),
	       GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM,
	       Tint.R, Tint.G, Tint.B, Def.RangeM);
	++XGearGorb::Stats().Launched;
}

AActor* AXGearGearOrb::PickTarget() const
{
	// docs/31 §3: 敵のみ（所有者免疫）・PE 含む・**Guardian は列挙すらしない**（D-4 = 構造的除外。
	// 王の代理がギアの道具で止まるのは格の崩壊）。選定 = nearest（基本実装）。
	AActor* Best = nullptr;
	float BestD = Def.RangeM;
	const FVector Me = GetActorLocation();
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P == OwnerPawn.Get() || P->IsDying())
		{
			continue;
		}
		const float D = FVector::Dist2D(P->GetActorLocation(), Me) / M2CM;
		if (D > Def.RangeM)
		{
			continue;
		}
		if (P->IsStealth())
		{
			// D-2: 球は「光を見て」撃つ。消灯は球の索敵からも隠れる（→ 新しい狡猾さ）
			++XGearGorb::Stats().StealthSkipped;
			continue;
		}
		if (D < BestD || !Best)
		{
			BestD = D;
			Best = P;
		}
	}
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (It->MobState == EMobState::Dead)
		{
			continue;
		}
		const float D = FVector::Dist2D(It->GetActorLocation(), Me) / M2CM;
		if (D <= Def.RangeM && (D < BestD || !Best))
		{
			BestD = D;
			Best = *It;
		}
	}
	return Best;
}

void AXGearGearOrb::Fire(AActor* T)
{
	// 🔴 HP には一切触れない。触れたら検証が 🔴 を出す（HP 前後読み）
	float HpBefore = -1.f, HpAfter = -1.f;
	FString Applied;
	if (AXGearPawn* P = Cast<AXGearPawn>(T))
	{
		HpBefore = P->HP;
		for (const FGorbEffect& E : Def.Effects)
		{
			if (E.Prim == EGorbPrim::Slow)
			{
				P->ApplyGorbSlow(E.A, E.Sec, Def.Id);
				Applied += FString::Printf(TEXT("SLOW(%.2f,%.1fs) "), E.A, E.Sec);
			}
			else
			{
				P->ApplyGorbBlind(E.A, E.Sec, Def.Id);
				Applied += FString::Printf(TEXT("BLIND(%.2f,%.1fs) "), E.A, E.Sec);
			}
		}
		HpAfter = P->HP;
	}
	else if (AXGearMob* M = Cast<AXGearMob>(T))
	{
		HpBefore = M->GorbHp();
		for (const FGorbEffect& E : Def.Effects)
		{
			if (E.Prim == EGorbPrim::Slow)
			{
				M->ApplyGorbSlow(E.A, E.Sec);
				Applied += FString::Printf(TEXT("SLOW(%.2f,%.1fs) "), E.A, E.Sec);
			}
			else
			{
				M->ApplyGorbBlind(E.A, E.Sec);
				Applied += FString::Printf(TEXT("BLIND(%.2f,%.1fs) "), E.A, E.Sec);
			}
		}
		HpAfter = M->GorbHp();
	}
	if (HpBefore >= 0.f && !FMath::IsNearlyEqual(HpBefore, HpAfter))
	{
		++XGearGorb::Stats().HpViolations;
		UE_LOG(LogTemp, Error, TEXT("[GORB] 🔴 HP が変化した %.1f → %.1f（殺さない原則の違反）"),
		       HpBefore, HpAfter);
	}
	++XGearGorb::Stats().Fired;
	UE_LOG(LogTemp, Warning, TEXT("[GORB] fire %s → %s %s（HP %.0f→%.0f = 不変）"),
	       *Def.Id, *T->GetName(), *Applied, HpBefore, HpAfter);
	// ビーム（0.18s だけ実体化。docs/31 §1「対象方向への増光 → ビーム」）
	const FVector A = GetActorLocation();
	const FVector B = T->GetActorLocation();
	const FVector Mid = (A + B) * 0.5f;
	const float Len = FVector::Dist(A, B);
	Beam->SetWorldLocation(Mid);
	Beam->SetWorldRotation(FRotationMatrix::MakeFromZ(B - A).Rotator());
	Beam->SetWorldScale3D(FVector(0.12f, 0.12f, Len / 100.f));   // engine cylinder = 100cm 高
	Beam->SetVisibility(true);
	BeamT = 0.18f;
}

void AXGearGearOrb::SetGlow(float K)
{
	Light->SetIntensity(800.f * K);
}

void AXGearGearOrb::Tick(float Dt)
{
	Super::Tick(Dt);
	PhaseT += Dt;
	if (BeamT > 0.f)
	{
		BeamT -= Dt;
		if (BeamT <= 0.f)
		{
			Beam->SetVisibility(false);
		}
	}
	switch (Phase)
	{
	case EPhase::Ascend:
	{
		FVector L = GetActorLocation();
		L.Z = FMath::FInterpTo(L.Z, TargetZCm, Dt, 6.f);
		SetActorLocation(L);
		if (FMath::Abs(L.Z - TargetZCm) < 20.f)
		{
			Phase = EPhase::Arming;
			PhaseT = 0.f;
		}
		break;
	}
	case EPhase::Arming:
		// 弱い明滅 = まだ危険でない（docs/31 §1 可視表現）
		SetGlow(0.5f + 0.3f * FMath::Sin(PhaseT * 4.f));
		if (PhaseT >= Def.ArmSec)
		{
			Phase = EPhase::Armed;
			PhaseT = 0.f;
			LifeT = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[GORB] armed %s（+%.1fs）範囲 %.0fm 寿命 %.0fs"),
			       *Def.Id, Def.ArmSec, Def.RangeM, Def.LifeSec);
		}
		break;
	case EPhase::Armed:
	{
		// 強い脈動 = 危険の合図（範囲は光の減衰半径そのもの = 見た目と判定が同じ値）
		SetGlow(1.6f + 0.8f * FMath::Sin(PhaseT * 9.f));
		LifeT += Dt;
		FireCdT -= Dt;
		ScanT -= Dt;
		if (LifeT >= Def.LifeSec)
		{
			Phase = EPhase::Expire;
			break;
		}
		if (FireCdT <= 0.f && ScanT <= 0.f)
		{
			ScanT = 0.2f;
			if (AActor* T = PickTarget())
			{
				FireTarget = T;
				Phase = EPhase::Firing;
				PhaseT = 0.f;
			}
		}
		break;
	}
	case EPhase::Firing:
	{
		// windup 0.4s: 対象方向へ増光。**範囲外へ出たらキャンセル**（空撃ちの理不尽を作らない §3）
		SetGlow(2.2f + PhaseT * 6.f);
		AActor* T = FireTarget.Get();
		const bool bLost = !T
			|| FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM > Def.RangeM
			|| (Cast<AXGearPawn>(T) && Cast<AXGearPawn>(T)->IsStealth());
		if (bLost)
		{
			UE_LOG(LogTemp, Log, TEXT("[GORB] 照射キャンセル（範囲外/消灯）"));
			Phase = EPhase::Armed;
			FireTarget = nullptr;
			break;
		}
		if (PhaseT >= 0.4f)   // GORB_FireWindupSec
		{
			Fire(T);
			FireCdT = Def.FireInterval;
			FireTarget = nullptr;
			Phase = EPhase::Armed;
		}
		break;
	}
	case EPhase::Expire:
		// ガラス破砕で消える（AXGearShardBurst 流用 = R-7 の言語で終わる）
		AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(), Tint, 0.8f);
		UE_LOG(LogTemp, Warning, TEXT("[GORB] expire %s（寿命 %.0fs）"), *Def.Id, Def.LifeSec);
		if (AXGearPawn* O = OwnerPawn.Get())
		{
			O->GorbActive = FMath::Max(0, O->GorbActive - 1);
		}
		Destroy();
		break;
	}
}
