// XGearBladeShot.cpp — v34 ブレードシュート（正典 = docs/34）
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

// ---- §1b スロット方式: registry（data/blade_shots.txt）--------------------------------
// 形式: id | 表示名 | mesh（STD_PROXY か <KEY>.glb）。turf_balls.txt と同じ思想 =
// 「glb を置く → 行を書き換える → 完了」。検品は取込後 uasset の実測まで（不具合36 の教訓）。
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
				break;   // 現行は 1 号刃のみ（複数刃は将来枠 = docs/34 §1b）
			}
		}
	}
	else
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[BLADE] registry なし（%s）→ STD_PROXY で続行（§1b の第1段 = プロキシ完結）"), *Path);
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
		       TEXT("[BLADE] 検証 t=%.0fs — 射出 0（出番なし。判定不能 = ✅ を主張しない）"), SessionSec);
		return;
	}
	UE_LOG(LogTemp, Warning, TEXT("===== [BLADE] v34 検証（docs/34 §4）t=%.0fs ====="), SessionSec);
	UE_LOG(LogTemp, Warning,
	       TEXT("[BLADE] 射出 %d / 命中 %d / 撃破 %d / 失速圏拒否 %d / RPM 消費 %.3f（設計 %.3f = %s）"),
	       S.Fired, S.Hits, S.Kills, S.DryRefusals, S.RpmSpent, S.Fired * BLADE_RpmCost,
	       FMath::IsNearlyEqual(S.RpmSpent, S.Fired * BLADE_RpmCost, 0.001f)
	           ? TEXT("✅ 一致") : TEXT("🔴 不一致"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[BLADE] 陰性対照: 機体 素通り %d / Guardian 素通り %d（刃は PE 専用 = 双方 HP 影響ゼロ。"
	            "分母ゼロなら判定不能）"),
	       S.PassThroughGear, S.PassThroughGuard);
	UE_LOG(LogTemp, Warning, TEXT("===== [BLADE] END ====="));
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
		Body->SetStaticMesh(Cone.Object);   // プロキシ = 細長い結晶刃シルエット（ShardBurst と同語彙）
	}
}

void AXGearBladeShot::Init(AXGearPawn* InShooter, const FVector& Dir, const FLinearColor& InTint,
                           AActor* InHoming)
{
	Shooter = InShooter;
	Tint = InTint;
	Homing = InHoming;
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
		// v34.1 uasset 実測の教訓: 取込で長軸が +X に来る保証がない（BLADE_01 実測 = ×4.8 膨張 +
		// 長軸が +Y へ入替）。長軸を検出し、ローカル回転で actor +Z（= MakeFromZ が飛行方向へ
		// 向ける軸）に合わせる — どの軸に取込まれても刃が進行方向を向く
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
		// プロキシ: エンジン Cone(1m) → 細長 0.9m 刃（先端が進行方向 = MakeFromZ で Z を Vel へ）
		Body->SetRelativeScale3D(FVector(0.10f, 0.10f, BLADE_LenM));
	}
	if (GXGearBladeTintMode == 0)
	{
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, 2.2f))
		{
			Body->SetMaterial(0, Mid);   // 自機色 tint = 発注規格「色はランタイム注入」の文字どおり
		}
	}
	// mode 1 = 取込マテリアルのまま（実写 A/B 用。自機色は乗らない = 判定材料）
	SetActorRotation(FRotationMatrix::MakeFromZ(Vel).Rotator());
	++XGearBlade::Stats().Fired;
}

void AXGearBladeShot::Tick(float Dt)
{
	Super::Tick(Dt);
	LifeT += Dt;
	if (LifeT >= BLADE_LifeSec)
	{
		if (Homing.IsValid() && MinHomDistM < 1e8f)
		{
			UE_LOG(LogTemp, Log, TEXT("[BLADE] 弾消滅（誘導対象あり / 最接近 %.2fm）"), MinHomDistM);
		}
		Destroy();
		return;
	}
	if (AActor* HD = Homing.Get())
	{
		MinHomDistM = FMath::Min(MinHomDistM,
		                         float(FVector::Dist(HD->GetActorLocation(), GetActorLocation()) / M2CM));
	}
	// ロック中のみの緩誘導（90°/s 上限・docs/34 §1）。的が死んだら直進に戻る
	if (AActor* H = Homing.Get())
	{
		const AXGearMob* HM = Cast<AXGearMob>(H);
		if (HM && HM->MobState != EMobState::Dead)
		{
			const FVector To = (H->GetActorLocation() - GetActorLocation()).GetSafeNormal();
			const FVector Cur = Vel.GetSafeNormal();
			const FVector NewDir = FMath::VInterpNormalRotationTo(Cur, To, Dt, BLADE_HomingDegS);
			Vel = NewDir * BLADE_Mps * M2CM;
			SetActorRotation(FRotationMatrix::MakeFromZ(Vel).Rotator());
		}
		else
		{
			Homing = nullptr;
		}
	}
	const FVector A = GetActorLocation();
	const FVector B = A + Vel * Dt;
	SetActorLocation(B);

	// ---- 命中判定: **PE のみ**（docs/34 §1 = 機体・Guardian・王・turf にはすり抜け）----
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (M->MobState == EMobState::Dead || M->MobState == EMobState::Return)
		{
			continue;
		}
		const float D = FMath::PointDistToSegment(M->GetActorLocation(), A, B) / M2CM;
		// 大型はカプセル半径ぶん判定を足す（差し渡し 8m 級に点半径 0.6m では薄すぎる）
		const float CapR = M->GetSimpleCollisionRadius() / M2CM;
		if (D <= BLADE_HitRM + CapR)
		{
			const float HpBefore = M->TurfHp();
			// 帰属: AttackerLoc = 射手の現在地（TakeMobDamage の被弾 aggro 2m 探索が
			// 射手に Hate を積む = 撃破スコアは撃った者へ。docs/34 §1）
			const FVector AtkLoc = Shooter.IsValid() ? Shooter->GetActorLocation() : A;
			M->TakeMobDamage(BLADE_Dmg, AtkLoc);
			++XGearBlade::Stats().Hits;
			const bool bKilled = (M->MobState == EMobState::Dead);
			if (bKilled)
			{
				++XGearBlade::Stats().Kills;
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[BLADE] 命中 → %s（HP %.0f→%.0f%s / by %s）"),
			       *M->GetName(), HpBefore, M->TurfHp(),
			       bKilled ? TEXT(" / **撃破**") : TEXT(""),
			       Shooter.IsValid() ? *Shooter->GetName() : TEXT("?"));
			// 手応え: 命中フラッシュ（自機色の小シャード。撃破は DieMob の既存演出が担う）
			AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(), Tint, 0.30f);
			Destroy();
			return;
		}
	}

	// ---- 陰性対照の分母: 機体/Guardian を「素通りした」edge を数える（効果は一切ない）----
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P == Shooter.Get())
		{
			continue;
		}
		if (FVector::Dist2D(P->GetActorLocation(), B) / M2CM < 1.2f
		    && !PassedGears.Contains(P->GetUniqueID()))
		{
			PassedGears.Add(P->GetUniqueID());
			++XGearBlade::Stats().PassThroughGear;
		}
	}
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
