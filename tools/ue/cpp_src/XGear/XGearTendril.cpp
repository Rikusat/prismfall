#include "XGearTendril.h"
#include "XGearGTProbe.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Materials/MaterialInterface.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

AXGearTendril::AXGearTendril()
{
	PrimaryActorTick.bCanEverTick = true;

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 接触は距離判定（Guardian と同じ流儀）
	Mesh->SetCastShadow(false);

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Mesh);
	Glow->SetLightColor(FLinearColor(0.62f, 0.18f, 1.0f).ToFColor(true));   // 王の紫
	Glow->SetCastShadows(false);
	// v13 の教訓（描画スレッド律速）: 動的ライトは距離カリングする
	Glow->SetMaxDrawDistance(VIS_LightCullM * M2CM);
	Glow->SetMaxDistanceFadeRange(40.f * M2CM);
}

void AXGearTendril::BeginPlay()
{
	Tags.Add(FName(TEXT("XG_NOCLIMB")));   // v51 §5: 王の顕現物 = 正面必登の除外
	Super::BeginPlay();
	BaseZ = GetActorLocation().Z;
	// ---- v24: 受領アセット `KING_PILLAR_01` を使う（スロット方式）----------------------
	//    🔴 conform で**原点を根元**へ移してあるので、実アセットは持ち上げ不要。
	//       見つからないときだけエンジン円柱へ退避する（中心原点なので半分持ち上げる）。
	UStaticMesh* PM = nullptr;
	UMaterialInterface* PMat = nullptr;
	{
		TArray<FAssetData> Found;
		if (IAssetRegistry* AR = IAssetRegistry::Get())
		{
			AR->GetAssetsByPath(FName(TEXT("/Game/XGear/AI/KING_PILLAR_01")), Found, true);
		}
		for (const FAssetData& A : Found)
		{
			if (!PM && A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh")))
			{
				PM = Cast<UStaticMesh>(A.GetAsset());
			}
			if (!PMat && A.AssetClassPath.GetAssetName() == FName(TEXT("MaterialInstanceConstant")))
			{
				PMat = Cast<UMaterialInterface>(A.GetAsset());
			}
		}
	}
	if (PM)
	{
		Mesh->SetStaticMesh(PM);
		if (PMat)
		{
			Mesh->SetMaterial(0, PMat);   // 🔴 v10.3 の教訓: 材はコンポーネント側で差す
		}
		bProxyMesh = false;
		// raw 全高 0.9798 → KING_TendrilHM。直径は判定半径 3.2 と一致する（§検品 A 案）
		MeshScaleK = KING_TendrilHM / 0.9798f;
	}
	else if (UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr,
	                                                    TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
	{
		Mesh->SetStaticMesh(Cyl);
		bProxyMesh = true;
	}
	// 🔴 変種 1 種を単調に見せない: **位置から決定論的に** yaw とスケールを散らす
	//    （乱数だと再現しない = 版間比較が壊れる。位置ハッシュなら毎回同じ絵になる）
	const FVector L0 = GetActorLocation();
	const uint32 Hsh = GetTypeHash(FIntVector(int32(L0.X / 37.f), int32(L0.Y / 41.f), 0));
	VarYaw = float(Hsh % 360);
	VarScale = 1.f + (float((Hsh >> 9) % 200) / 100.f - 1.f) * KING_PillarScaleVar;
	// 根元の発光（王の顕現であることの表示）
	RootFx = NewObject<UPointLightComponent>(this, TEXT("RootFx"));
	RootFx->SetupAttachment(Mesh);
	RootFx->RegisterComponent();
	RootFx->SetLightColor(FLinearColor(0.62f, 0.18f, 1.0f).ToFColor(true));
	RootFx->SetCastShadows(false);
	RootFx->SetMaxDrawDistance(VIS_LightCullM * M2CM);
	SetState(ETendrilState::Root);
	UE_LOG(LogTemp, Log,
	       TEXT("[KING] 触手 出現 tag=%s at=(%.0f,%.0f)m 予告 %.1fs（根 %.1f + 隆起 %.1f）"),
	       *SpawnTag, GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM,
	       KING_RootSec + KING_SwellSec, KING_RootSec, KING_SwellSec);
}

void AXGearTendril::SetState(ETendrilState S)
{
	State = S;
	StateT = 0.f;
}

float AXGearTendril::HeightFrac() const
{
	switch (State)
	{
	case ETendrilState::Root:    return 0.f;
	case ETendrilState::Swell:   return 0.08f * FMath::Clamp(StateT / KING_SwellSec, 0.f, 1.f);
	case ETendrilState::Grow:    return FMath::Lerp(0.08f, 1.f,
	                                                FMath::Clamp(StateT / KING_GrowSec, 0.f, 1.f));
	case ETendrilState::Stand:   return 1.f;
	case ETendrilState::Retract: return 1.f - FMath::Clamp(StateT / KING_RetractSec, 0.f, 1.f);
	}
	return 0.f;
}

// 🔴 「致死かどうか」と「見た目の高さ」を**同じ値から決める**。
//    別々に持つと「見えていないのに死ぬ / 見えているのに死なない」が生まれる（§2b.2 の趣旨）。
bool AXGearTendril::IsLethal() const
{
	return (State == ETendrilState::Grow || State == ETendrilState::Stand)
		&& HeightFrac() >= KING_LethalFrac;
}

void AXGearTendril::ApplyVisual()
{
	const float Hf = HeightFrac();
	const float Hm = KING_TendrilHM * Hf;
	if (bProxyMesh)
	{
		// エンジン円柱（高さ 100cm・直径 100cm・**中心原点**）→ 実寸へ + 半分持ち上げる
		Mesh->SetWorldScale3D(FVector(KING_TendrilRM * 2.f, KING_TendrilRM * 2.f,
		                              FMath::Max(Hm, 0.01f)));
		SetActorLocation(FVector(GetActorLocation().X, GetActorLocation().Y,
		                         BaseZ + Hm * M2CM * 0.5f));
	}
	else
	{
		// 実アセット（**根元原点**）→ 等倍で伸ばすだけ。持ち上げない
		const float K = MeshScaleK * VarScale;
		Mesh->SetWorldScale3D(FVector(K, K, K * FMath::Max(Hf, 0.001f)));
		Mesh->SetRelativeRotation(FRotator(0.f, VarYaw, 0.f));
		SetActorLocation(FVector(GetActorLocation().X, GetActorLocation().Y, BaseZ));
	}
	Glow->SetRelativeLocation(FVector(0, 0, 0));
	// v30 不具合32（二分探索 G4 = 柱 −0.9ms の対処）: 灯の仕事は**予告**（§2b.2 の読み）。
	// 立ち切った柱（Stand/Retract）は柱メッシュ自体の存在が情報なので、
	// 根の灯は消し・Glow は絞る。予告 3 相（Root/Swell/Grow）の光は不変 = 読み合いを売らない。
	const bool bTelling = (State == ETendrilState::Root || State == ETendrilState::Swell
	                       || State == ETendrilState::Grow);
	if (RootFx)
	{
		RootFx->SetVisibility(bTelling);   // 同値なら早期 return（毎フレーム安全）
		if (bTelling)
		{
			// 根元は伸長中ほど強く光る（「生えてきた」ことの表示）
			RootFx->SetRelativeLocation(FVector(0, 0, 60.f));
			RootFx->SetIntensity(KING_PillarRootLm * (0.4f + 0.6f * (1.f - Hf)));
			RootFx->SetAttenuationRadius((KING_TendrilRM + 6.f) * M2CM);
		}
	}
	// 予告中ほど強く光る = 「これから来る」を光で伝える（光=位置 / docs/29）
	const float Tell = (State == ETendrilState::Root)
		? FMath::Clamp(StateT / KING_RootSec, 0.f, 1.f)
		: (State == ETendrilState::Swell ? 1.f : 0.55f);
	Glow->SetIntensity(2200.f + 5200.f * Tell);
	// v30: Stand 中は 17.7m → 12m（本数が多い時間帯の主コスト。予告相の半径は従来式のまま）
	Glow->SetAttenuationRadius((bTelling ? (10.f + 14.f * Tell) : 12.f) * M2CM);
}

void AXGearTendril::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("Tendril.Tick");
	Super::Tick(DeltaSeconds);
	const float Dt = FMath::Min(DeltaSeconds, MaxSimDt);
	StateT += Dt;

	// ---- 予告①: 地面に走る紫の根（製品テレグラフ = Guardian の予測リングと同じ例外扱い） ----
	if (State == ETendrilState::Root || State == ETendrilState::Swell)
	{
		const float K = (State == ETendrilState::Root)
			? FMath::Clamp(StateT / KING_RootSec, 0.f, 1.f) : 1.f;
		const FVector Foot(GetActorLocation().X, GetActorLocation().Y, BaseZ + 8.f);
		DrawDebugCircle(GetWorld(), Foot, (KING_TendrilRM + 2.5f) * M2CM * K, 24,
		                FColor(190, 70, 255), false, -1.f, 0, 7.f,
		                FVector(1, 0, 0), FVector(0, 1, 0), false);
	}

	switch (State)
	{
	case ETendrilState::Root:
		if (StateT >= KING_RootSec) { SetState(ETendrilState::Swell); }
		break;
	case ETendrilState::Swell:
		if (StateT >= KING_SwellSec) { SetState(ETendrilState::Grow); }
		break;
	case ETendrilState::Grow:
		if (StateT >= KING_GrowSec) { SetState(ETendrilState::Stand); }
		break;
	case ETendrilState::Stand:
		if (StateT >= KING_StandSec) { SetState(ETendrilState::Retract); }
		break;
	case ETendrilState::Retract:
		if (StateT >= KING_RetractSec)
		{
			UE_LOG(LogTemp, Log, TEXT("[KING] 触手 退去 tag=%s"), *SpawnTag);
			Destroy();
			return;
		}
		break;
	}
	ApplyVisual();

	// ---- 接触 = 王による執行（K-0.1）--------------------------------------------
	if (!IsLethal())
	{
		return;
	}
	const FVector L = GetActorLocation();
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsImmune() || P->IsDying() || P->bSessionFrozen)
		{
			continue;
		}
		if (FVector::Dist2D(P->GetActorLocation(), L) / M2CM > KING_TendrilRM + 0.8f)
		{
			continue;
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 🔴 触手 接触 → 執行（王による執行 / 予告 %.1fs 経過済み）%s tag=%s"),
		       KING_RootSec + KING_SwellSec, *P->GetName(), *SpawnTag);
		AXGearShardBurst::SpawnBurst(GetWorld(), P->GetActorLocation(),
		                             FLinearColor(0.9f, 0.35f, 2.2f), 1.2f);
		P->ExecuteKill(this, TEXT("製品:王の触手"));   // 🔴 死の経路は「執行のみ」を維持（HP を削らない）
		bHitLogged = true;
	}
}
