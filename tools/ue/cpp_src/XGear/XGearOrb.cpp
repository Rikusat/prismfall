// XGearOrb.cpp — ENERGY_ORB → 🔴 v38 §3「残骸粒（デブリ）」（docs/38 §3）
#include "XGearOrb.h"

#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"   // XGearMakeGlowMid（粒のエミッシブ = 自機色ではなく進化色）

using namespace XGearTuning;

AXGearOrb::AXGearOrb()
{
	PrimaryActorTick.bCanEverTick = true;
	Sphere = CreateDefaultSubobject<USphereComponent>(TEXT("Sphere"));
	SetRootComponent(Sphere);
	// v38 §3: 判定は Tick の吸着（近接距離）で行う。overlap は使わない = 小さく無効化
	Sphere->SetSphereRadius(DEBRIS_RadiusM * M2CM);
	Sphere->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sphere->SetGenerateOverlapEvents(false);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Sphere);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);

	Pillar = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Pillar"));
	Pillar->SetupAttachment(Sphere);
	Pillar->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pillar->SetCastShadow(false);
	Pillar->SetVisibility(false);

	// v38 §3: 粒は**点光を持たない**（世界観保護 + 多数同時のライト律速を避ける = emissive のみ）。
	//   Glow 成分は SetEnvLightDim の互換のため残すが既定オフ（intensity 0）。
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Sphere);
	Glow->SetIntensity(0.f);
	Glow->SetVisibility(false);
	Glow->SetCastShadows(false);
}

void AXGearOrb::BeginPlay()
{
	Super::BeginPlay();
	// 🔴 v39 §0c 不具合42: 残骸「粒」を球（= 巨大光球/無印テスト球体に見える）→ **破片形状（Cone）**へ。
	//   球 + 強エミッシブは至近/群れでブルームして「巨大光球」に見えた（census は幾何 0.36m を
	//   「小さい」と報告したが Ric が見るのはブルーム = 検査対象と体感対象のズレ = 不具合42 の型）。
	//   破片形状 + **低エミッシブ**（DEBRIS_GlowK 低減）で「残骸のような小さい粒」に是正する。
	if (UStaticMesh* Cone = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone")))
	{
		Mesh->SetStaticMesh(Cone);
		// 細長い破片（縦 = 2R・幅 = R）。球のような塊感を出さない
		Mesh->SetWorldScale3D(FVector(DEBRIS_RadiusM, DEBRIS_RadiusM, DEBRIS_RadiusM * 2.f));
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(
				this, FLinearColor(0.35f, 0.95f, 1.0f), DEBRIS_GlowK))
		{
			Mesh->SetMaterial(0, Mid);   // 低い自発光（点光なし = 近づかないと「何が落ちているか」は不明）
		}
	}
	if (UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
	{
		Pillar->SetStaticMesh(Cyl);
		Pillar->SetWorldScale3D(FVector(0.9f, 0.9f, ORB_PillarHM));
		Pillar->SetRelativeLocation(FVector(0.f, 0.f, ORB_PillarHM * 0.5f * M2CM));
		if (UMaterialInterface* MP = LoadObject<UMaterialInterface>(
				nullptr, TEXT("/Game/XGear/Materials/M_XG_Pillar.M_XG_Pillar")))
		{
			Pillar->SetMaterial(0, MP);
		}
	}
	// v38 §3: BeginPlay では告知しない（DROP は多数の粒 = 白柱を各粒で出すと林立する）。
	//   全域告知は執行閃光 + 白柱（GameMode）/ RAIN は First 粒だけ Announce() を明示呼びする。
}

void AXGearOrb::Announce()
{
	// RAIN の出現告知のみ（「壺に餌を落とす」= 出現を全体に知らせる光の柱）
	PillarTimer = ORB_PillarSec;
	Pillar->SetVisibility(true);
	UE_LOG(LogTemp, Warning, TEXT("[ORB] 出現告知 %s（%s / %.0f, %.0f m）光の柱 %.0fs"),
	       *GetName(), *SpawnTag, GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM,
	       ORB_PillarSec);
}

// v14 C-1 停電: 粒の告知柱を落とす（K=0 で消灯 / 1 で通常）。粒自体は残る = 取得可能性は不変。
void AXGearOrb::SetEnvLightDim(float K)
{
	EnvDimK = FMath::Clamp(K, 0.f, 1.f);
	if (Pillar)
	{
		Pillar->SetHiddenInGame(EnvDimK <= 0.02f);
	}
}

void AXGearOrb::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// 寿命（拾われなければ消える）。吸着中（HomingTo 有効）は止める = 「吸い寄せ中に消えた」を防ぐ
	if (LifeSec > 0.f && !HomingTo.IsValid())
	{
		LifeSec -= DeltaSeconds;
		if (LifeSec <= 0.f)
		{
			UE_LOG(LogTemp, Log, TEXT("[ORB] 粒 消滅 tag=%s（拾われなかった / worth %.2f）"),
			       *SpawnTag, OrbWorth);
			Destroy();
			return;
		}
	}

	// 見た目の自転（小さく回る残骸）
	Spin += DeltaSeconds * 120.f;
	Mesh->SetRelativeRotation(FRotator(0.f, Spin, 22.f));

	if (PillarTimer > 0.f)
	{
		PillarTimer -= DeltaSeconds;
		if (PillarTimer <= 0.f)
		{
			Pillar->SetVisibility(false);
		}
	}

	// ---- v38 §3 吸着取得（スティール廃止・掃除機の競争）------------------------------------
	AXGearPawn* Target = HomingTo.Get();
	if (Target && (Target->IsDying() || Target->bSessionFrozen))
	{
		HomingTo = nullptr;   // 吸着相手が死亡/凍結 → 中立へ戻す
		Target = nullptr;
	}
	if (!Target)
	{
		// 未クレーム: PickupRM 内の最寄りの生存機体を claim（先着 = 誰が先に山へ着くか）
		float BestD = DEBRIS_PickupRM;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			AXGearPawn* P = *It;
			if (!P || P->IsDying() || P->bSessionFrozen)
			{
				continue;
			}
			const float D = FVector::Dist(P->GetActorLocation(), GetActorLocation()) / M2CM;
			if (D < BestD)
			{
				BestD = D;
				Target = P;
			}
		}
		if (Target)
		{
			HomingTo = Target;
		}
	}
	if (Target)
	{
		// 吸い寄せ（自機へ吸着）→ CollectRM で回収
		const FVector To = Target->GetActorLocation() - GetActorLocation();
		const float DistM = To.Size() / M2CM;
		if (DistM <= DEBRIS_CollectRM)
		{
			Collect(Target);
			return;
		}
		if (DistM > DEBRIS_PickupRM * 1.4f)
		{
			HomingTo = nullptr;   // 相手が離れすぎた → 中立へ（別の掃除機に譲る）
		}
		else
		{
			const FVector Step = To.GetSafeNormal() * DEBRIS_HomeMps * M2CM * DeltaSeconds;
			SetActorLocation(GetActorLocation() + Step);
		}
	}
}

void AXGearOrb::Collect(AXGearPawn* P)
{
	if (!P || P->IsDying())
	{
		HomingTo = nullptr;
		return;
	}
	// 🔴 v38 §3: 小数価値で進化に寄与（山を掃除すると旧オーブ 1 個ぶん = 経済の連続性）
	P->GrantOrbUnits(OrbWorth);
	UE_LOG(LogTemp, Log, TEXT("[ORB] %s が粒を吸着回収（%s / worth %.2f）"),
	       *P->GetName(), *SpawnTag, OrbWorth);
	Destroy();
}
