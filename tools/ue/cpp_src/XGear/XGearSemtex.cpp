// XGearSemtex.cpp — v35 セムテックス（正典 = docs/35）
#include "XGearSemtex.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

namespace XGearSmtx
{
FSmtxStats& Stats()
{
	static FSmtxStats S;
	return S;
}

FVector& LastBlastCenter()
{
	static FVector C = FVector::ZeroVector;
	return C;
}

UStaticMesh* ResolveSmtxMesh()
{
	static bool bLoaded = false;
	static UStaticMesh* Cached = nullptr;
	if (bLoaded)
	{
		return Cached;
	}
	bLoaded = true;
	// SEMTEX_01_std は 02 KEYS 登録済み（v35）。無ければ球プロキシで続行（起動を止めない —
	// ただし [SMTX] 起動ログで機械判別できる = 不具合27 の「黙ってプロキシ」を踏まない）
	const TCHAR* P = TEXT("/Game/XGear/AI/SEMTEX_01_std/SEMTEX_01_std_ai/StaticMeshes/"
	                      "SEMTEX_01_std_ai.SEMTEX_01_std_ai");
	if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, P))
	{
		SM->AddToRoot();   // 🔴 不具合39 規約（docs/34 §9）: プロセス寿命キャッシュは GC ルート固定
		const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
		UE_LOG(LogTemp, Warning,
		       TEXT("[SMTX] glb 弾体 SEMTEX_01_std uasset 実測 資産寸=(%.2f, %.2f, %.2f)m → "
		            "ランタイム正規化（取込の軸・倍率は信じない = 不具合36）"),
		       Span.X, Span.Y, Span.Z);
		Cached = SM;
		return SM;
	}
	UE_LOG(LogTemp, Warning, TEXT("[SMTX] glb なし → 球プロキシで続行（02 の取込を確認）"));
	return nullptr;
}

void LogVerification(float SessionSec)
{
	const FSmtxStats& S = Stats();
	if (S.Spawned == 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[SMTX] 検証 t=%.0fs — 湧き 0（出番なし = 判定不能）"), SessionSec);
		return;
	}
	UE_LOG(LogTemp, Warning, TEXT("===== [SMTX] v35 検証（docs/35 §6）t=%.0fs ====="), SessionSec);
	UE_LOG(LogTemp, Warning,
	       TEXT("[SMTX] 湧き %d / 拾得 %d / 投擲 %d / 爆発 %d / 転倒 %d（自爆 %d）/ 空投擲拒否 %d"),
	       S.Spawned, S.Picked, S.Thrown, S.Exploded, S.Flips, S.SelfFlips, S.EmptyThrows);
	UE_LOG(LogTemp, Warning, TEXT("===== [SMTX] END ====="));
}
}   // namespace XGearSmtx

// ---------------------------------------------------------------- Pickup（明滅・無彩色）
AXGearSemtexPickup::AXGearSemtexPickup()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	SetRootComponent(Body);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sph(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sph.Succeeded())
	{
		Body->SetStaticMesh(Sph.Object);
	}
	Blink = CreateDefaultSubobject<UPointLightComponent>(TEXT("Blink"));
	Blink->SetupAttachment(Body);
	Blink->SetRelativeLocation(FVector(0, 0, 60.f));
	Blink->SetIntensity(2400.f);
	Blink->SetAttenuationRadius(9.f * M2CM);
	Blink->SetLightColor(FColor(235, 235, 235));   // 無彩色（拾得前 = 誰の色でもない）
	Blink->SetCastShadows(false);
}

void AXGearSemtexPickup::Tick(float Dt)
{
	Super::Tick(Dt);
	T += Dt;
	if (T < 0.2f && Body->GetStaticMesh() && !Body->GetStaticMesh()->GetName().Contains(TEXT("SEMTEX")))
	{
		if (UStaticMesh* SM = XGearSmtx::ResolveSmtxMesh())
		{
			Body->SetStaticMesh(SM);
		}
		const FVector Span = Body->GetStaticMesh()->GetBounds().BoxExtent * 2.f / M2CM;
		const float MaxAxis = FMath::Max3(Span.X, Span.Y, Span.Z);
		if (MaxAxis > 0.01f)
		{
			Body->SetWorldScale3D(FVector(SMTX_BodySpanM / MaxAxis));
		}
	}
	// 明滅 = 拾えるもの（docs/16 §2d-3 の第三リズム。定常=領域 / 閃光=事件 と混ざらない）
	const float S = 0.5f + 0.5f * FMath::Sin(T * 2.f * PI * SMTX_BlinkHz);
	Blink->SetIntensity(600.f + 3200.f * S);

	// 拾得 = 接触（保持 1 まで。満杯は素通り = 光で満杯表示は HUD 側）
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P->IsDying() || P->bSemtexHeld)
		{
			continue;
		}
		if (FVector::Dist2D(P->GetActorLocation(), GetActorLocation()) / M2CM <= SMTX_PickupRM)
		{
			P->bSemtexHeld = true;
			++XGearSmtx::Stats().Picked;
			UE_LOG(LogTemp, Warning, TEXT("[SMTX] 拾得 → %s（保持 1/1）"), *P->GetName());
			OnSemtexPicked.ExecuteIfBound();   // GameMode が再湧き 50s を予約する
			Destroy();
			return;
		}
	}
}

// ---------------------------------------------------------------- Proj（放物線・投擲者色）
AXGearSemtexProj::AXGearSemtexProj()
{
	PrimaryActorTick.bCanEverTick = true;
	// Scene ルート + Body 子（刃/ネットで動作実績のある構造に揃える = 弾体系の統一形）
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sph(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sph.Succeeded())
	{
		Body->SetStaticMesh(Sph.Object);
	}
}

void AXGearSemtexProj::Init(AXGearPawn* InThrower, const FVector& Dir2D, float RangeM)
{
	Thrower = InThrower;
	Tint = InThrower ? InThrower->GetTintColor() : FLinearColor::White;
	if (UStaticMesh* SM = XGearSmtx::ResolveSmtxMesh())
	{
		Body->SetStaticMesh(SM);
	}
	const FVector Span = Body->GetStaticMesh()
		? FVector(Body->GetStaticMesh()->GetBounds().BoxExtent * 2.f / M2CM) : FVector(1.f);
	const float MaxAxis = FMath::Max3(Span.X, Span.Y, Span.Z);
	Body->SetWorldScale3D(FVector(SMTX_BodySpanM / FMath::Max(0.01f, MaxAxis)));
	// 投擲後は**投擲者色に光る**（docs/35 §2 = 誰が・どこへ、が読める。消灯中の対価もこれ）
	if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, 2.2f))
	{
		Body->SetMaterial(0, Mid);
	}
	// 45° 固定の放物線: v0 = sqrt(g·R)（同高着地の理想式）。着地 z = 発射点の接地面
	const float G = 980.f;
	const float RCm = RangeM * M2CM;
	const float V0 = FMath::Sqrt(G * RCm);
	const FVector F = Dir2D.GetSafeNormal2D();
	Vel = F * V0 * FMath::Cos(PI / 4.f) + FVector(0, 0, V0 * FMath::Sin(PI / 4.f));
	FlightRemain = 2.f * V0 * FMath::Sin(PI / 4.f) / G;   // 同高滞空時間
	// 地面 z: 発射点直下をトレース（着地判定と光マーカーの基準。自分と投擲者は無視）
	FHitResult Hit;
	const FVector S0 = GetActorLocation();
	GroundZCm = S0.Z - 300.f;   // トレース不成立時の保守値（発射点の 3m 下 = 即時爆発を作らない）
	FCollisionQueryParams TraceP(SCENE_QUERY_STAT(XGearSmtxGround), false, this);
	if (InThrower)
	{
		TraceP.AddIgnoredActor(InThrower);
	}
	if (GetWorld()->LineTraceSingleByChannel(Hit, S0, S0 - FVector(0, 0, 300.f * M2CM),
	                                         ECC_WorldStatic, TraceP))
	{
		GroundZCm = Hit.Location.Z;
	}
	++XGearSmtx::Stats().Thrown;
	UE_LOG(LogTemp, Warning,
	       TEXT("[SMTX] 投擲 %s → 距離 %.0fm / 滞空 %.2fs / 初速 (%.0f, %.0f, %.0f)cm/s "
	            "方向 (%.2f, %.2f)%s"),
	       InThrower ? *InThrower->GetName() : TEXT("?"), RangeM, FlightRemain,
	       Vel.X, Vel.Y, Vel.Z, F.X, F.Y,
	       (InThrower && InThrower->IsStealth())
	           ? TEXT("（消灯中 = 弾の光で位置が漏れる対価）") : TEXT(""));
}

void AXGearSemtexProj::Tick(float Dt)
{
	Super::Tick(Dt);
	FlightT += Dt;
	Vel.Z -= 980.f * Dt;
	SetActorLocation(GetActorLocation() + Vel * Dt);
	FlightRemain -= Dt;
	if (FlightT < 0.15f)
	{
		return;   // アーミング猶予（発射フレームの接地誤判定を構造的に殺す。最短投 0.9s 滞空に影響なし）
	}
	// 着地点の光マーカー 0.3s 前（docs/35 §2 = 予告は厚く。見てからダッシュで抜けられる余地）
	if (!bMarkerOut && FlightRemain <= SMTX_LandMarkSec)
	{
		bMarkerOut = true;
		const FVector Land = GetActorLocation()
			+ FVector(Vel.X, Vel.Y, 0.f) * FMath::Max(0.f, FlightRemain);
		AXGearShardBurst::SpawnBurst(GetWorld(), FVector(Land.X, Land.Y, GroundZCm + 30.f),
		                             Tint, 0.35f);
		UE_LOG(LogTemp, Log, TEXT("[SMTX] 着地予告マーカー（%.2fs 前）"), SMTX_LandMarkSec);
	}
	if (GetActorLocation().Z <= GroundZCm + SMTX_BodySpanM * 0.5f * M2CM)
	{
		Explode();
	}
}

void AXGearSemtexProj::Explode()
{
	++XGearSmtx::Stats().Exploded;
	const FVector C = GetActorLocation();
	XGearSmtx::LastBlastCenter() = C;
	// 爆発 VFX（投擲者色の大シャード + 白コア = R-7 但し書き・1.5s 以内の軽量）
	AXGearShardBurst::SpawnBurst(GetWorld(), C, Tint, 1.1f);
	AXGearShardBurst::SpawnBurst(GetWorld(), C, FLinearColor(1.4f, 1.4f, 1.4f), 0.6f);
	int32 NFlip = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P->IsDying())
		{
			continue;
		}
		const float D = FVector::Dist2D(P->GetActorLocation(), C) / M2CM;
		if (D <= 24.f)
		{
			// 近傍の状態音（低い一撃 = ネット系と混同しない）。S1 遵守 = 非空間化 + 距離ゲート
			P->PlayFeedbackThump(FMath::Lerp(0.9f, 0.35f, D / 24.f), 95.f,
			                     TEXT("セムテックス爆発（近傍）"));
		}
		if (D <= SMTX_RadiusM)
		{
			const bool bSelf = (P == Thrower.Get());
			P->StartFlip(bSelf ? TEXT("自爆") : TEXT("被爆"));
			++NFlip;
			++XGearSmtx::Stats().Flips;
			if (bSelf)
			{
				++XGearSmtx::Stats().SelfFlips;
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[SMTX] 転倒 → %s（距離 %.2fm ≤ r%.0fm%s / HP 不変 = 場所が殺す文法）"),
			       *P->GetName(), D, SMTX_RadiusM, bSelf ? TEXT("・**自爆**") : TEXT(""));
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[SMTX] 爆発 着地 (%.0f, %.0f, z%.0fcm / 地面 %.0fcm) 滞空実測 %.2fs（予測比）"
	            " 転倒 %d 機（PE/Guardian/王は無効）"),
	       C.X / M2CM, C.Y / M2CM, C.Z, GroundZCm, FlightT, NFlip);
	Destroy();
}
