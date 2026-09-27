// XGearFoxhound.cpp — 🔴 v63（docs/60 §1.4）
#include "XGearFoxhound.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "EngineUtils.h"

#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

// 取り込み経路（12_import_guardian_motions）が作る資産パス。Luna と同じ作法。
static const TCHAR* kFoxSK   = TEXT("/Game/XGear/AI/FOX_01/skel/SK_FOX_01.SK_FOX_01");
static const TCHAR* kFoxWalk = TEXT("/Game/XGear/AI/FOX_01/skel/A_FOX_01_walk.A_FOX_01_walk");

const TCHAR* AXGearFoxhound::BranchName(EBranch B)
{
	switch (B)
	{
	case EBranch::Ram:     return TEXT("追突");
	case EBranch::Capture: return TEXT("PE捕獲");
	default:               return TEXT("巡回");
	}
}

AXGearFoxhound::AXGearFoxhound()
{
	PrimaryActorTick.bCanEverTick = true;

	Proxy = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FoxProxy"));
	SetRootComponent(Proxy);
	Proxy->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Proxy->SetCastShadow(false);

	Skel = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("FoxSkel"));
	Skel->SetupAttachment(Proxy);
	Skel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Skel->SetCastShadow(false);

	// 🔴 docs/60 §2（本タスク）: 資産に発光線が無いので、**識別は光で行う**。
	//   1 体 1 灯の真下向きスポットで足元を照らす = 「誰の狐か」が床で読める。
	//   発光する円盤メッシュ（§25）・幾何形の光（§25z）は使わない。
	OwnerLight = CreateDefaultSubobject<USpotLightComponent>(TEXT("FoxOwnerLight"));
	OwnerLight->SetupAttachment(Proxy);
	OwnerLight->SetCastShadows(false);
}

void AXGearFoxhound::Setup(AXGearPawn* InOwner)
{
	Master = InOwner;
	// 速度 = 機体の最高速（ブースト時）× FOX_SpeedMul（docs/60 §1.4 初期 ×1.3）
	// 🔴 v63 実測で踏んだ穴: `VMaxEff()` は**その瞬間の実効最高速**なので、召喚時に失速して
	//   いると 0 になり、狐が**一歩も動かない**（実測 "走行 0.0m/s"）。
	//   → 下限を CFG で持ち、毎 tick 解決し直す（下の ResolveSpeed）。
	ResolveSpeed();

	if (OwnerLight)
	{
		const float R = V63::FOX_LightRM;
		const float Z = V63::FOX_LightZM;
		OwnerLight->SetRelativeLocation(FVector(0.f, 0.f, Z * M2CM));
		OwnerLight->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));   // 真下 = 接地円が読める
		const float Outer = FMath::RadiansToDegrees(FMath::Atan2(R, Z));
		OwnerLight->SetOuterConeAngle(FMath::Clamp(Outer, 5.f, 78.f));
		OwnerLight->SetInnerConeAngle(FMath::Clamp(Outer * 0.72f, 3.f, 77.f));
		OwnerLight->SetAttenuationRadius((Z + R + 2.f) * M2CM);
		OwnerLight->SetIntensity(V63::FOX_LightLm);
		OwnerLight->SetLightColor(InOwner ? InOwner->GetTintColor().ToFColor(true)
		                                  : FColor(255, 150, 40));
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[FOX] 召喚 by %s（速度 %.1fm/s = 機体最高速 ×%.2f / 寿命 %.0fs or 追突 %d 回 / "
	            "識別 = 機体色の実ライト %.0flm 接地円 %.1fm）"),
	       InOwner ? *InOwner->GetName() : TEXT("?"), SpeedMps, V63::FOX_SpeedMul,
	       V63::FOX_LifeSec, V63::FOX_MaxRams, V63::FOX_LightLm, V63::FOX_LightRM);
}

void AXGearFoxhound::BeginPlay()
{
	Super::BeginPlay();
	// 🔴 意匠は**原マテリアル保持**（塗り替えない = King §3 同法 / Ric 指示）
	if (Skel)
	{
		if (USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, kFoxSK))
		{
			Skel->SetSkeletalMesh(M);
			const FVector Ext = M->GetBounds().BoxExtent;
			const float Span = FMath::Max(FMath::Max(Ext.X, Ext.Y), Ext.Z) * 2.f / M2CM;
			if (Span > 0.01f)
			{
				Skel->SetWorldScale3D(FVector(V63::FOX_BodySpanM / Span));
			}
			if (UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, kFoxWalk))
			{
				Skel->PlayAnimation(A, true);
				// 🔴 実測（tools/measure_gait.py）: この walk の地面速度は **0.10 m/s**。
				//   狐は SpeedMps（10m/s 級）で走るので、レートで合わせると **~100×** になる。
				//   絵として破綻するので**上限で留め**、**滑りは残ることを認めて報告**する。
				//   本質的な解は `quadruped:run` の再出力（docs/59 C-5）。
				const float Want = FMath::Max(SpeedMps, V63::FOX_SpeedFloorMps) / 0.10f;
				const float Rate = FMath::Clamp(Want, 1.f, 4.0f);
				if (UAnimSingleNodeInstance* SN = Skel->GetSingleNodeInstance())
				{
					SN->SetPlayRate(Rate);
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[FOX] 🔴 歩様の乖離: walk の地面速度 0.10m/s に対し走行 %.1fm/s "
				            "= **×%.0f** 必要。レートは %.2f で上限クランプ（絵の破綻回避）→ "
				            "**接地滑りが残る**。根治は quadruped:run の再出力（docs/59 C-5）"),
				       SpeedMps, Want, Rate);
			}
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[FOX] ⚠ SK_FOX_01 が無い → プロキシで走る（取込を確認）"));
		}
	}
	if (Proxy && !Proxy->GetStaticMesh() && (!Skel || !Skel->GetSkeletalMeshAsset()))
	{
		if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
		{
			Proxy->SetStaticMesh(M);
			Proxy->SetWorldScale3D(FVector(V63::FOX_BodySpanM, V63::FOX_BodySpanM * 0.4f,
			                               V63::FOX_BodySpanM * 0.5f));
		}
	}
	SetBranch(EBranch::Patrol, TEXT("召喚直後"));
}

void AXGearFoxhound::SetBranch(EBranch B, const TCHAR* Why)
{
	if (Branch == B)
	{
		return;
	}
	UE_LOG(LogTemp, Log, TEXT("[FOX] 枝 %s → %s（%s / 経過 %.1fs）"),
	       BranchName(Branch), BranchName(B), Why, BranchT);
	Branch = B;
	BranchT = 0.f;
}

void AXGearFoxhound::Retire(const TCHAR* Why)
{
	UE_LOG(LogTemp, Warning, TEXT("[FOX] 退去（%s / 生存 %.1fs / 追突 %d 回）"), Why, LifeT, Rams);
	Destroy();
}

// 🔴 v63: 速度はその場で解決する（召喚時に固定しない）。下限を割らせない。
void AXGearFoxhound::ResolveSpeed()
{
	const AXGearPawn* M = Master.Get();
	const float Base = M ? (M->VMaxEff() / M2CM) : 0.f;
	SpeedMps = FMath::Max(Base, V63::FOX_SpeedFloorMps) * V63::FOX_SpeedMul;
}

float AXGearFoxhound::StepToward(const FVector& Tgt, float Dt)
{
	const FVector L = GetActorLocation();
	FVector To = Tgt - L;
	To.Z = 0.f;
	const float D = To.Size() / M2CM;
	if (D > 0.05f)
	{
		const FVector Dir = To.GetSafeNormal();
		SetActorLocation(L + Dir * SpeedMps * M2CM * Dt);
		SetActorRotation(FRotator(0.f, Dir.Rotation().Yaw, 0.f));
	}
	return D;
}

void AXGearFoxhound::Tick(float Dt)
{
	Super::Tick(Dt);
	LifeT += Dt;
	BranchT += Dt;
	ResolveSpeed();   // v63: 召喚者の速度に追従（失速中の 0 固定を防ぐ）

	AXGearPawn* M = Master.Get();
	if (!M || M->IsDying())
	{
		Retire(TEXT("召喚者が消えた"));
		return;
	}
	// 寿命 = 15s または追突 3 回の早い方（docs/60 §1.4）
	if (LifeT >= V63::FOX_LifeSec)
	{
		Retire(TEXT("寿命"));
		return;
	}
	if (Rams >= V63::FOX_MaxRams)
	{
		Retire(TEXT("追突 3 回"));
		return;
	}

	// ---- 枝1: 近くの機体（召喚者以外）へ追突 -------------------------------------
	//   終了条件: 追突成立 / 標的喪失 / 追跡が FOX_ChaseMaxSec を超過（docs/43 §5a）
	if (Branch == EBranch::Ram)
	{
		AXGearPawn* T = RamTarget.Get();
		if (!T || T->IsDying())
		{
			SetBranch(EBranch::Patrol, TEXT("終了条件: 標的喪失"));
		}
		else if (BranchT > V63::FOX_ChaseMaxSec)
		{
			SetBranch(EBranch::Patrol, TEXT("終了条件: 追跡の超過"));
		}
		else
		{
			const float D = StepToward(T->GetActorLocation(), Dt);
			if (D <= V63::FOX_RamRM)
			{
				++Rams;
				// 🔴 死の経路は不変: 狐は**執行しない**。ひっくり返すだけ（HP を削らない）
				T->StartFlip(TEXT("フォックスハウンドの追突"));
				UE_LOG(LogTemp, Warning,
				       TEXT("[FOX] 追突成立 → %s が転倒（%d/%d 回目 / HP は削らない = 執行しない）"),
				       *T->GetName(), Rams, V63::FOX_MaxRams);
				RamTarget = nullptr;
				SetBranch(EBranch::Patrol, TEXT("終了条件: 追突成立"));
			}
		}
	}
	// ---- 枝2: 近くの PE を自動で捕獲（得点は召喚者へ）-----------------------------
	//   終了条件: 捕獲成立 / 標的喪失 / FOX_CaptureMaxS 超過
	else if (Branch == EBranch::Capture)
	{
		AXGearMob* Mb = CapTarget.Get();
		if (!Mb || Mb->MobState == EMobState::Dead || Mb->IsLevitating())
		{
			SetBranch(EBranch::Patrol, TEXT("終了条件: 標的喪失"));
		}
		else if (BranchT > V63::FOX_CaptureMaxS)
		{
			SetBranch(EBranch::Patrol, TEXT("終了条件: 捕獲の超過"));
		}
		else
		{
			const float D = StepToward(Mb->GetActorLocation(), Dt);
			if (D <= V63::FOX_CaptureRM)
			{
				// 既存のネット捕獲経路をそのまま使う = **得点は召喚者へ**（帰属は CaptureBy）
				Mb->StartLevitation(M);
				UE_LOG(LogTemp, Warning,
				       TEXT("[FOX] PE 捕獲成立 %s（既存のネット経路 / 得点は召喚者 %s へ）"),
				       *Mb->ModelKey, *M->GetName());
				CapTarget = nullptr;
				SetBranch(EBranch::Patrol, TEXT("終了条件: 捕獲成立"));
			}
		}
	}
	// ---- 枝3: 巡回（標的が無いとき）+ 次の標的の選定（優先順 = 追突 → 捕獲）--------
	else
	{
		// 優先順①: 召喚者以外の機体
		AXGearPawn* BestP = nullptr;
		float BestD = V63::FOX_SeekRM;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			AXGearPawn* P = *It;
			if (!P || P == M || P->IsDying() || P->IsFlipped())
			{
				continue;
			}
			const float D = FVector::Dist2D(P->GetActorLocation(), GetActorLocation()) / M2CM;
			if (D < BestD)
			{
				BestD = D;
				BestP = P;
			}
		}
		if (BestP)
		{
			RamTarget = BestP;
			SetBranch(EBranch::Ram, TEXT("機体を捕捉"));
		}
		else
		{
			// 優先順②: 近くの PE
			AXGearMob* BestM = nullptr;
			float BestMD = V63::FOX_SeekRM;
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				AXGearMob* Mb = *It;
				if (!Mb || Mb->MobState == EMobState::Dead || Mb->IsLevitating() || Mb->IsHidden())
				{
					continue;
				}
				const float D = FVector::Dist2D(Mb->GetActorLocation(), GetActorLocation()) / M2CM;
				if (D < BestMD)
				{
					BestMD = D;
					BestM = Mb;
				}
			}
			if (BestM)
			{
				CapTarget = BestM;
				SetBranch(EBranch::Capture, TEXT("PE を捕捉"));
			}
			else
			{
				// 標的なし = 召喚者の周囲を巡回
				PatrolPhase += Dt * 1.2f;
				const FVector C = M->GetActorLocation();
				const FVector Tgt(C.X + FMath::Cos(PatrolPhase) * V63::FOX_PatrolRM * M2CM,
				                  C.Y + FMath::Sin(PatrolPhase) * V63::FOX_PatrolRM * M2CM, C.Z);
				StepToward(Tgt, Dt);
			}
		}
	}

	// 接地（実バウンズの底を床へ）
	FVector L = GetActorLocation();
	FHitResult Hit;
	FCollisionQueryParams Q;
	Q.AddIgnoredActor(this);
	if (GetWorld()->LineTraceSingleByChannel(Hit, L + FVector(0, 0, 400.f),
	                                         L - FVector(0, 0, 4000.f), ECC_Visibility, Q))
	{
		L.Z = Hit.ImpactPoint.Z + 10.f;
		SetActorLocation(L);
	}
}
