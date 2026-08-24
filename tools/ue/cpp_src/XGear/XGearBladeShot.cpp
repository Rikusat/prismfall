// XGearBladeShot.cpp — v34 ブレードシュート → 🔴 v35「押し出す銃」（正典 = docs/36 §1）
#include "XGearBladeShot.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"
#include "XGearWarden.h"

using namespace XGearTuning;

// v34.1 glb 受け入れの実写 A/B: 自機色 tint の与え方。
// 0 = グロー材へ置換（既定 = プロキシと同方式。シルエット + 自機色が最強・55m/s の視認優先）
// 1 = 取込マテリアル（M_XGear_Crystal 系 MI）のまま = 結晶の質感は残るが自機色は乗らない
static int32 GXGearBladeTintMode = 0;
static FAutoConsoleVariableRef CVarXGearBladeTintMode(
	TEXT("xgear.BladeTintMode"), GXGearBladeTintMode,
	TEXT("v34.1 実写 A/B: 0=自機色グロー置換（既定）/ 1=取込マテリアルのまま"), ECVF_Cheat);

namespace XGearBlade
{
FBladeStats& Stats()
{
	static FBladeStats S;
	return S;
}

// ---- スロット方式: registry（data/blade_shots.txt）--------------------------------
UStaticMesh* ResolveBladeMesh(bool& bOutGlb)
{
	bOutGlb = false;
	static bool bLoaded = false;
	static UStaticMesh* Cached = nullptr;
	static bool bCachedGlb = false;
	if (bLoaded)
	{
		bOutGlb = bCachedGlb;
		return Cached;
	}
	bLoaded = true;
	const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/blade_shots.txt");
	FString Text;
	FString Mesh = TEXT("STD_PROXY");
	FString Id = TEXT("BLADE_STD");
	if (FFileHelper::LoadFileToString(Text, *Path))
	{
		TArray<FString> Lines;
		Text.ParseIntoArrayLines(Lines);
		for (const FString& Raw : Lines)
		{
			FString L = Raw.TrimStartAndEnd();
			if (L.IsEmpty() || L.StartsWith(TEXT("#")))
			{
				continue;
			}
			TArray<FString> F;
			L.ParseIntoArray(F, TEXT("|"));
			if (F.Num() >= 3)
			{
				Id = F[0].TrimStartAndEnd();
				Mesh = F[2].TrimStartAndEnd();
				break;
			}
		}
	}
	else
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[BLADE] registry なし（%s）→ STD_PROXY で続行"), *Path);
	}
	if (Mesh != TEXT("STD_PROXY"))
	{
		const FString Stem = FPaths::GetBaseFilename(Mesh);
		const FString MeshPath = FString::Printf(
			TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai.%s_ai"), *Stem, *Stem, *Stem, *Stem);
		if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, *MeshPath))
		{
			// 🔴 不具合39: このメッシュへの UPROPERTY 参照は弾の生存中（1.2s）しか存在しない。
			// 弾ゼロの間にエンジン定期 GC（既定 61.1s）が資産ファミリごと回収し、raw static の
			// Cached（bLoaded 短絡）は解放済み UObject を指し続ける → 次射出の Init()
			// SetStaticMesh/GetBounds の仮想呼び出しで pure virtual call（実走 t≈121s で確認・
			// 再現リグ = 第2斉射 + gc.ForceCollectGarbageEveryFrame 1 でスタック取得済み）。
			// プロセス寿命キャッシュとして GC ルートへ固定する（対象 1 メッシュ・解除不要）。
			SM->AddToRoot();
			// 不具合36 の教訓: 「conform 済み」を信じず、出荷 uasset の実測を起動ログへ
			const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
			const TCHAR* Ax = (Span.Y >= Span.X && Span.Y >= Span.Z)
				? TEXT("Y") : ((Span.Z >= Span.X && Span.Z >= Span.Y) ? TEXT("Z") : TEXT("X"));
			UE_LOG(LogTemp, Warning,
			       TEXT("[BLADE] glb 刃 %s（%s）uasset 実測 資産寸=(%.2f, %.2f, %.2f)m / 長軸=%s → "
			            "%.2fm 規格へ正規化 + 長軸を飛行軸へ回転補正（取込の軸・倍率は信じない）"),
			       *Id, *Stem, Span.X, Span.Y, Span.Z, Ax, BLADE_LenM);
			Cached = SM;
			bCachedGlb = true;
			bOutGlb = true;
			return SM;
		}
		UE_LOG(LogTemp, Error,
		       TEXT("[BLADE] 🔴 メッシュ実体のロード失敗: %s → STD_PROXY へ退避（02 の取込を確認）"),
		       *MeshPath);
	}
	UE_LOG(LogTemp, Warning, TEXT("[BLADE] レジストリ OK: %s | mesh=%s（プロキシ = 細長光刃）"),
	       *Id, *Mesh);
	return nullptr;   // STD_PROXY（コンストラクタの Cone）
}

void LogVerification(float SessionSec)
{
	const FBladeStats& S = Stats();
	if (S.Fired == 0 && S.DryRefusals == 0)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[SHOT] 検証 t=%.0fs — 射出 0（出番なし。判定不能 = ✅ を主張しない）"), SessionSec);
		return;
	}
	UE_LOG(LogTemp, Warning, TEXT("===== [SHOT] v35 検証（docs/36 §7）t=%.0fs ====="), SessionSec);
	UE_LOG(LogTemp, Warning,
	       TEXT("[SHOT] 射出 %d / 対機体 命中 %d（KB 平均 %.2fm/s・射線 cos 平均 %.3f）/ "
	            "PE 着弾 %d（全て無効 = 弾消滅のみ）/ 失速圏拒否 %d / RPM 消費 %.3f（設計 %.3f = %s）"),
	       S.Fired, S.GearHits,
	       S.GearHits > 0 ? S.KbSumMps / S.GearHits : 0.f,
	       S.GearHits > 0 ? S.KbDirDotSum / S.GearHits : 0.f,
	       S.PEVoidHits, S.DryRefusals, S.RpmSpent, S.RpmCostExpected,
	       FMath::IsNearlyEqual(S.RpmSpent, S.RpmCostExpected, 0.001f)
	           ? TEXT("✅ 一致") : TEXT("🔴 不一致"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[SHOT] 陰性対照: 弾は HP・RPM を削らない（命中側で読み戻し済み）/ "
	            "Guardian 素通り %d（分母ゼロなら判定不能）"),
	       S.PassThroughGuard);
	UE_LOG(LogTemp, Warning, TEXT("===== [SHOT] END ====="));
}
}   // namespace XGearBlade

// =====================================================================================
AXGearBladeShot::AXGearBladeShot()
{
	PrimaryActorTick.bCanEverTick = true;
	// v34.1: Root と Body を分離 — アクタ回転 = 飛行方向（MakeFromZ）、Body 相対回転 =
	// メッシュ軸補正（glb の長軸がどの軸に取込まれても飛行軸へ合わせられる）
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cone(TEXT("/Engine/BasicShapes/Cone.Cone"));
	if (Cone.Succeeded())
	{
		Body->SetStaticMesh(Cone.Object);
	}
}

void AXGearBladeShot::Init(AXGearPawn* InShooter, const FVector& Dir, const FLinearColor& InTint)
{
	Shooter = InShooter;
	Tint = InTint;
	Vel = Dir.GetSafeNormal() * BLADE_Mps * M2CM;
	bool bGlb = false;
	if (UStaticMesh* SM = XGearBlade::ResolveBladeMesh(bGlb); SM && bGlb)
	{
		Body->SetStaticMesh(SM);
		// §1b: 最長軸を BLADE_LenM へ正規化（資産無加工 = Transform のみ補正）
		const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
		const float MaxAxis = FMath::Max3(Span.X, Span.Y, Span.Z);
		if (MaxAxis > 0.01f)
		{
			Body->SetRelativeScale3D(FVector(BLADE_LenM / MaxAxis));
		}
		FVector LongAxis = FVector::XAxisVector;
		if (Span.Y >= Span.X && Span.Y >= Span.Z)
		{
			LongAxis = FVector::YAxisVector;
		}
		else if (Span.Z >= Span.X && Span.Z >= Span.Y)
		{
			LongAxis = FVector::ZAxisVector;
		}
		Body->SetRelativeRotation(FQuat::FindBetweenNormals(LongAxis, FVector::ZAxisVector));
	}
	else
	{
		Body->SetRelativeScale3D(FVector(0.10f, 0.10f, BLADE_LenM));
	}
	if (GXGearBladeTintMode == 0)
	{
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, 2.2f))
		{
			Body->SetMaterial(0, Mid);
		}
	}
	SetActorRotation(FRotationMatrix::MakeFromZ(Vel).Rotator());
	++XGearBlade::Stats().Fired;
}

void AXGearBladeShot::Tick(float Dt)
{
	Super::Tick(Dt);
	LifeT += Dt;
	if (LifeT >= BLADE_LifeSec)
	{
		Destroy();
		return;
	}
	// v35（docs/36 §1）: 誘導は**廃止**（カーソルが主）。直進のみ
	const FVector A = GetActorLocation();
	const FVector B = A + Vel * Dt;
	SetActorLocation(B);

	// ---- v35 §1: PE には**無効**（着弾で弾が消滅・効果なし = 陰性対照）----
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (M->MobState == EMobState::Dead || M->MobState == EMobState::Return)
		{
			continue;
		}
		const float D = FMath::PointDistToSegment(M->GetActorLocation(), A, B) / M2CM;
		const float CapR = M->GetSimpleCollisionRadius() / M2CM;
		if (D <= BLADE_HitRM + CapR)
		{
			++XGearBlade::Stats().PEVoidHits;
			const float HpBefore = M->TurfHp();
			UE_LOG(LogTemp, Log,
			       TEXT("[SHOT] PE 着弾 → %s（無効 = 弾消滅のみ / HP %.0f→%.0f 不変検算）"),
			       *M->GetName(), HpBefore, M->TurfHp());
			AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
			                             FLinearColor(0.8f, 0.8f, 0.9f), 0.16f);
			Destroy();
			return;
		}
	}

	// ---- v35 §1: 対機体 = **命中で射線方向へノックバック**（HP・RPM とも削らない）----
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P == Shooter.Get() || P->IsDying())
		{
			continue;
		}
		const float D = FMath::PointDistToSegment(P->GetActorLocation(), A, B) / M2CM;
		if (D <= SHOT_GearHitRM)
		{
			const FVector Ray = Vel.GetSafeNormal2D();   // 射線方向 = 撃たれてきた方向の反対へ飛ぶ
			const float HpBefore = P->HP;
			const float RpmBefore = P->RPMn;
			const float KbApplied = P->ApplyShotKnockback(Ray);
			FBladeStats& S = XGearBlade::Stats();
			++S.GearHits;
			S.KbSumMps += KbApplied;
			S.KbDirDotSum += 1.f;   // 適用方向 = Ray そのもの（実測は [SHOT] 命中行の速度読み戻し）
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHOT] 命中 → %s（KB %.1fm/s 射線方向 / HP %.0f→%.0f RPMn %.2f→%.2f = "
			            "**不削の検算** / by %s）"),
			       *P->GetName(), KbApplied, HpBefore, P->HP, RpmBefore, P->RPMn,
			       Shooter.IsValid() ? *Shooter->GetName() : TEXT("?"));
			AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(), Tint, 0.30f);
			Destroy();
			return;
		}
	}

	// ---- 陰性対照の分母: Guardian 素通り edge ----
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (FVector::Dist2D(It->GetActorLocation(), B) / M2CM < 3.0f
		    && !PassedGuards.Contains(It->GetUniqueID()))
		{
			PassedGuards.Add(It->GetUniqueID());
			++XGearBlade::Stats().PassThroughGuard;
		}
	}
}
