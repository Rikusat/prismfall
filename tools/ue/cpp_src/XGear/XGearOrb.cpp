#include "XGearOrb.h"

#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"   // v32 §2: 光の糸（XGearMakeGlowMid）

using namespace XGearTuning;

// v32 §2 リグ用: 吸収時間の上書き（0 = CFG 既定 0.8s）。0.8s は静止からの接近では
// 物理的に横取りが間に合わない（リグ 3 回の実測）ため、**機構の証明**はこのノブで
// 窓を広げて行う（KingTestSec と同じリグ流儀。製品値 STEAL_AbsorbSec は不変）
static float GXGearStealAbsorbSec = 0.f;
static FAutoConsoleVariableRef CVarXGearStealAbsorbSec(
	TEXT("xgear.StealAbsorbSec"), GXGearStealAbsorbSec,
	TEXT("rig only: override the absorb seconds (0 = CFG 0.8s)"));

AXGearOrb::AXGearOrb()
{
	PrimaryActorTick.bCanEverTick = true;
	Sphere = CreateDefaultSubobject<USphereComponent>(TEXT("Sphere"));
	SetRootComponent(Sphere);
	Sphere->SetSphereRadius(ORB_RadiusM * M2CM);
	Sphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Sphere->SetCollisionResponseToAllChannels(ECR_Overlap);
	Sphere->SetGenerateOverlapEvents(true);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Sphere);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Pillar = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Pillar"));
	Pillar->SetupAttachment(Sphere);
	Pillar->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pillar->SetVisibility(false);

	// v32 §2: 光の糸（吸収中はオーブと機体を結ぶ = 「今まさに拾っている」が周囲に読める diegetic）
	Thread = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Thread"));
	Thread->SetupAttachment(Sphere);
	Thread->SetUsingAbsoluteLocation(true);
	Thread->SetUsingAbsoluteRotation(true);
	Thread->SetUsingAbsoluteScale(true);
	Thread->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Thread->SetCastShadow(false);
	Thread->SetVisibility(false);

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Sphere);
	Glow->SetIntensity(9000.f);
	Glow->SetAttenuationRadius(26.f * M2CM);
	Glow->SetLightColor(FLinearColor(0.30f, 0.95f, 1.0f).ToFColor(true));
	Glow->SetCastShadows(false);
	// v13 施策A: 描画スレッド律速（実測 render 21.0ms）への対処 = **動的ライトの距離カリング**。
	//   経済アクタが増えて常時ライトが 24 個増えていた（オーブ 7 + 機雷 13 + 寄生 4）。
	Glow->SetMaxDrawDistance(VIS_LightCullM * M2CM);
	Glow->SetMaxDistanceFadeRange(40.f * M2CM);
}

void AXGearOrb::BeginPlay()
{
	Super::BeginPlay();
	// プロキシ見た目（参考画像3 が来たらメッシュ差し替えのみ = スロット方式）
	if (UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		Mesh->SetStaticMesh(Sph);
		Mesh->SetWorldScale3D(FVector(ORB_RadiusM * 2.f * 0.9f));   // 直径 ≈ 判定
	}
	if (UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
	{
		Pillar->SetStaticMesh(Cyl);
		Pillar->SetWorldScale3D(FVector(0.9f, 0.9f, ORB_PillarHM));
		Pillar->SetRelativeLocation(FVector(0.f, 0.f, ORB_PillarHM * 0.5f * M2CM));
	}
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_XG_OrbGlow.M_XG_OrbGlow")))
	{
		Mesh->SetMaterial(0, M);
	}
	if (UMaterialInterface* MP = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_XG_Pillar.M_XG_Pillar")))
	{
		Pillar->SetMaterial(0, MP);
	}
	// v32 §2: 光の糸（オーブ色の細い円柱。長さ/向きは UpdateThread が毎 Tick 合わせる）
	if (UStaticMesh* TCyl = LoadObject<UStaticMesh>(nullptr,
	                                                TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
	{
		Thread->SetStaticMesh(TCyl);
		if (UMaterialInstanceDynamic* TMid = XGearMakeGlowMid(
				this, FLinearColor(0.35f, 0.95f, 1.0f), 2.8f))
		{
			Thread->SetMaterial(0, TMid);
		}
	}
	Announce();
}

void AXGearOrb::Announce()
{
	// 「壺に餌を落とす」= 出現を全体に知らせる。光の柱 + 一時的な増光
	PillarTimer = ORB_PillarSec;
	Pillar->SetVisibility(true);
	Glow->SetIntensity(26000.f);
	UE_LOG(LogTemp, Warning, TEXT("[ORB] 出現告知 %s（%s / %.0f, %.0f, %.0fm）光の柱 %.0fs"),
	       *GetName(), *SpawnTag, GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM,
	       GetActorLocation().Z / M2CM, ORB_PillarSec);
}

// v14 C-1 停電: オーブの光柱と発光を落とす（K=0 で消灯 / 1 で通常）。
//   オーブ自体は残る = 「取れる」ことは変わらない。**位置を教える光だけが消える**。
void AXGearOrb::SetEnvLightDim(float K)
{
	EnvDimK = FMath::Clamp(K, 0.f, 1.f);
	if (Pillar)
	{
		Pillar->SetHiddenInGame(EnvDimK <= 0.02f);
	}
	if (Glow)
	{
		Glow->SetVisibility(EnvDimK > 0.02f);
	}
}

void AXGearOrb::SetOrbActive(bool bActive)
{
	Mesh->SetVisibility(bActive);
	Glow->SetVisibility(bActive);
	Sphere->SetGenerateOverlapEvents(bActive);
	if (!bActive)
	{
		Pillar->SetVisibility(false);
		PillarTimer = 0.f;
	}
}

void AXGearOrb::Tick(float DeltaSeconds)
{
	// v25: 執行ドロップの寿命（拾われなければ消える）。v32: **吸収中は寿命を止める**
	//（0.8s の吸収の最中に消えるのは「拾ったのに消えた」= 理不尽側。猶予は最大 0.8s で有界）
	if (LifeSec > 0.f && !IsAbsorbing())
	{
		LifeSec -= DeltaSeconds;
		if (LifeSec <= 0.f)
		{
			UE_LOG(LogTemp, Log, TEXT("[ORB] ドロップ消滅 tag=%s（拾われなかった）"), *SpawnTag);
			Destroy();
			return;
		}
	}
	Super::Tick(DeltaSeconds);
	if (RespawnTimer > 0.f)
	{
		RespawnTimer -= DeltaSeconds;
		if (RespawnTimer <= 0.f)
		{
			SetOrbActive(true);
			Announce();
		}
		return;
	}

	// ---- v32 §2 スティール: 吸収の進行 / 横取り判定 -----------------------------------
	if (AXGearPawn* AP = Absorber.Get())
	{
		const float NowS = GetWorld()->GetTimeSeconds();
		if (AP->IsDying() || AP->bSessionFrozen)
		{
			CancelAbsorb(TEXT("吸収者が死亡/凍結"));
		}
		else if (FVector::Dist2D(AP->GetActorLocation(), GetActorLocation()) / M2CM > STEAL_HoldRM)
		{
			CancelAbsorb(TEXT("吸収者が離脱"));
		}
		else if (AP->LastPvpClashAt > AbsorbStartWorldT
		         && NowS - AP->LastPvpClashAt <= STEAL_ClashWinSec)
		{
			EjectFrom(AP);   // 吸収中に他機体の Clash を受けた = 横取り
		}
		else
		{
			AbsorbT += DeltaSeconds;
			UpdateThread(AP);
			if (AbsorbT >= AbsorbNeedSec())
			{
				FinishAbsorb();
				return;   // FinishAbsorb は Destroy しうる（以後 this に触らない）
			}
		}
	}
	Spin += DeltaSeconds * 90.f;
	Mesh->SetRelativeRotation(FRotator(0.f, Spin, 22.f));
	if (PillarTimer > 0.f)
	{
		PillarTimer -= DeltaSeconds;
		const float K = FMath::Clamp(PillarTimer / ORB_PillarSec, 0.f, 1.f);
		Pillar->SetWorldScale3D(FVector(0.55f * K + 0.15f, 0.55f * K + 0.15f, ORB_PillarHM));
		Glow->SetIntensity(9000.f + 17000.f * K);
		// 🔴 不具合25 の追加所見（Ric 録画 t≈20s / 24.6s）: 柱が至近距離で**視界を塞ぐ**。
		//    柱は「遠くの誰かに知らせる」機能なので、近い者には不要 → 近距離では消す
		bool bNear = false;
		if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (const APawn* P = PC->GetPawn())
			{
				bNear = FVector::Dist2D(P->GetActorLocation(), GetActorLocation())
					< ORB_PillarNearM * M2CM;
			}
		}
		Pillar->SetVisibility(!bNear);
		if (PillarTimer <= 0.f)
		{
			Pillar->SetVisibility(false);
			Glow->SetIntensity(9000.f);
		}
	}
}

void AXGearOrb::NotifyActorBeginOverlap(AActor* OtherActor)
{
	Super::NotifyActorBeginOverlap(OtherActor);
	if (RespawnTimer > 0.f)
	{
		return;
	}
	AXGearPawn* P = Cast<AXGearPawn>(OtherActor);
	if (!P || P->IsDying())
	{
		return;
	}
	// v32 §2: 接触即取得を廃止 → 吸収 0.8s（拾いかけ）。先着 1 機が吸収者になり、
	// 後から触れた者は**吸収者を Clash で弾く**しか奪う手が無い（= 小競り合いの物理化）
	if (!IsAbsorbing())
	{
		StartAbsorb(P);
	}
}

// ---- v32 §2 スティール（docs/32）-----------------------------------------------------
AXGearPawn* AXGearOrb::AbsorberPawn() const
{
	return Absorber.Get();
}

float AXGearOrb::AbsorbNeedSec() const
{
	// お手玉防止 =【暫定裁定 V32-1】弾かれるたび吸収が速くなる（0.8 → 0.55 → 0.3 → 下限 0.2s）。
	// 回数上限制ではなく「小競り合いが収束する」形（最後は早い者勝ちに収束 = 理不尽な永久お手玉なし）
	const float Base = (GXGearStealAbsorbSec > 0.f) ? GXGearStealAbsorbSec : STEAL_AbsorbSec;
	return FMath::Max(STEAL_AbsorbMinSec, Base - EjectN * STEAL_AbsorbDecaySec);
}

void AXGearOrb::StartAbsorb(AXGearPawn* P)
{
	Absorber = P;
	AbsorbT = 0.f;
	AbsorbStartWorldT = GetWorld()->GetTimeSeconds();
	UE_LOG(LogTemp, Warning, TEXT("[STEAL] 吸収開始 %s → %s（%s / 必要 %.2fs / 弾かれ済 %d 回）"),
	       *P->GetName(), *GetName(), *SpawnTag, AbsorbNeedSec(), EjectN);
}

void AXGearOrb::CancelAbsorb(const TCHAR* Why)
{
	if (AXGearPawn* P = Absorber.Get())
	{
		UE_LOG(LogTemp, Log, TEXT("[STEAL] 吸収中断 %s ← %s（%s）"), *P->GetName(), *GetName(), Why);
	}
	Absorber = nullptr;
	AbsorbT = 0.f;
	if (Thread)
	{
		Thread->SetVisibility(false);
	}
}

void AXGearOrb::EjectFrom(AXGearPawn* P)
{
	// 弾く方向 = 吸収者が Clash で弾かれた方向（衝突ベクトル方向）。オーブも同じ向きへ飛ぶ
	FVector Dir = P->LastPvpClashDir.GetSafeNormal2D();
	if (Dir.IsNearlyZero())
	{
		Dir = (GetActorLocation() - P->GetActorLocation()).GetSafeNormal2D();
	}
	const FVector NewLoc = GetActorLocation() + Dir * STEAL_EjectM * M2CM;
	SetActorLocation(FVector(NewLoc.X, NewLoc.Y, GetActorLocation().Z));
	++EjectN;
	UE_LOG(LogTemp, Warning,
	       TEXT("[STEAL] 🔴 横取り！ %s の吸収が Clash で弾かれた（%s → %.1fm 飛ぶ / 再び中立 / "
	            "次の吸収 %.2fs）"),
	       *P->GetName(), *GetName(), STEAL_EjectM, AbsorbNeedSec());
	Absorber = nullptr;
	AbsorbT = 0.f;
	if (Thread)
	{
		Thread->SetVisibility(false);
	}
}

void AXGearOrb::FinishAbsorb()
{
	AXGearPawn* P = Absorber.Get();
	Absorber = nullptr;
	if (Thread)
	{
		Thread->SetVisibility(false);
	}
	if (!P || P->IsDying())
	{
		return;
	}
	UE_LOG(LogTemp, Warning, TEXT("[STEAL] 確保 %s（%s / 吸収 %.2fs / 弾かれ %d 回を経て）"),
	       *P->GetName(), *GetName(), AbsorbT, EjectN);
	P->GrantOrb();
	// 🔴 v25: 執行ドロップ / 初期配置は **拾われたら消える**（復活しない）。
	//    復活すると「オーブは執行のドロップのみ」が裏口から崩れる（実測で 30s 復活していた）。
	if (bOneShot)
	{
		UE_LOG(LogTemp, Warning, TEXT("[ORB] %s が %s を取得（%s）→ **消滅**（復活しない）"),
		       *P->GetName(), *GetName(), *SpawnTag);
		Destroy();
		return;
	}
	RespawnTimer = ORB_RespawnSec;
	SetOrbActive(false);
	UE_LOG(LogTemp, Warning, TEXT("[ORB] %s が %s を取得（%s）→ respawn %.0fs"),
	       *P->GetName(), *GetName(), *SpawnTag, ORB_RespawnSec);
}

void AXGearOrb::UpdateThread(AXGearPawn* P)
{
	if (!Thread)
	{
		return;
	}
	const FVector A = GetActorLocation() + FVector(0, 0, 30.f);
	const FVector B = P->GetActorLocation() + FVector(0, 0, 60.f);
	const FVector D = B - A;
	const float Len = D.Size();
	if (Len < 20.f)
	{
		Thread->SetVisibility(false);
		return;
	}
	// 吸収の進行で糸が太くなる（確保が近いことも光で読める = §2b.2 の精神）
	const float K = FMath::Clamp(AbsorbT / FMath::Max(AbsorbNeedSec(), 0.05f), 0.f, 1.f);
	const float ThickK = 0.05f + 0.10f * K;
	Thread->SetVisibility(true);
	Thread->SetWorldLocation(A + D * 0.5f);
	Thread->SetWorldRotation(FRotationMatrix::MakeFromZ(D).Rotator());
	Thread->SetWorldScale3D(FVector(ThickK, ThickK, Len / 100.f));
}
