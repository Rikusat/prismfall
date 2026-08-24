// XGearCaptureNet.cpp — v35 電磁ネット（正典 = docs/36 §2）
#include "XGearCaptureNet.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"
#include "XGearWarden.h"

using namespace XGearTuning;

namespace XGearNet
{
FNetStats& Stats()
{
	static FNetStats S;
	return S;
}

// スロット方式: registry（data/capture_nets.txt）。blade_shots.txt と同形式 = id | 表示名 | mesh
UStaticMesh* ResolveNetMesh(bool& bOutGlb)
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
	const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/capture_nets.txt");
	FString Text;
	FString Mesh = TEXT("STD_PROXY");
	FString Id = TEXT("NET_STD");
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
		       TEXT("[NET] registry なし（%s）→ STD_PROXY で続行（docs/36 §2 = プロキシ先行）"), *Path);
	}
	if (Mesh != TEXT("STD_PROXY"))
	{
		const FString Stem = FPaths::GetBaseFilename(Mesh);
		const FString MeshPath = FString::Printf(
			TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai.%s_ai"), *Stem, *Stem, *Stem, *Stem);
		if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, *MeshPath))
		{
			// 🔴 不具合39 規約（docs/34 §9）: raw static キャッシュは GC に回収される →
			// プロセス寿命キャッシュとして GC ルートへ固定（解決はプロセス 1 回・解除不要）
			SM->AddToRoot();
			const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
			const TCHAR* Ax = (Span.Y >= Span.X && Span.Y >= Span.Z)
				? TEXT("Y") : ((Span.Z >= Span.X && Span.Z >= Span.Y) ? TEXT("Z") : TEXT("X"));
			UE_LOG(LogTemp, Warning,
			       TEXT("[NET] glb 弾体 %s（%s）uasset 実測 資産寸=(%.2f, %.2f, %.2f)m / 長軸=%s → "
			            "%.2fm 規格へ正規化 + 回転補正（取込の軸・倍率は信じない = 不具合36）"),
			       *Id, *Stem, Span.X, Span.Y, Span.Z, Ax, NET_ProxyLenM);
			Cached = SM;
			bCachedGlb = true;
			bOutGlb = true;
			return SM;
		}
		UE_LOG(LogTemp, Error,
		       TEXT("[NET] 🔴 メッシュ実体のロード失敗: %s → STD_PROXY へ退避（02 の取込を確認）"),
		       *MeshPath);
	}
	UE_LOG(LogTemp, Warning, TEXT("[NET] レジストリ OK: %s | mesh=%s（プロキシ = 球エミッタ）"),
	       *Id, *Mesh);
	return nullptr;
}

void LogVerification(float SessionSec)
{
	const FNetStats& S = Stats();
	if (S.Fired == 0 && S.CdRefusals == 0)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[NET] 検証 t=%.0fs — 射出 0（出番なし。判定不能 = ✅ を主張しない）"), SessionSec);
		return;
	}
	UE_LOG(LogTemp, Warning, TEXT("===== [NET] v35 検証（docs/36 §7）t=%.0fs ====="), SessionSec);
	UE_LOG(LogTemp, Warning,
	       TEXT("[NET] 射出 %d / 捕獲 %d / サイズ不足 %d / CD 拒否 %d / 捕獲スコア合計 %.0f"),
	       S.Fired, S.Captures, S.SizeRefusals, S.CdRefusals, S.ScoreSum);
	UE_LOG(LogTemp, Warning,
	       TEXT("[NET] 陰性対照: 機体 素通り %d / Guardian 素通り %d（ネットは PE 専用 = "
	            "双方に効果ゼロ。分母ゼロなら判定不能）"),
	       S.PassThroughGear, S.PassThroughGuard);
	UE_LOG(LogTemp, Warning, TEXT("===== [NET] END ====="));
}
}   // namespace XGearNet

// =====================================================================================
AXGearCaptureNet::AXGearCaptureNet()
{
	PrimaryActorTick.bCanEverTick = true;
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sph(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sph.Succeeded())
	{
		Body->SetStaticMesh(Sph.Object);   // プロキシ = 球エミッタ（展開網は捕獲時の VFX が担う）
	}
}

void AXGearCaptureNet::Init(AXGearPawn* InShooter, const FVector& Dir, const FLinearColor& InTint,
                            float InNetSizeM)
{
	Shooter = InShooter;
	Tint = InTint;
	NetSizeM = InNetSizeM;
	Vel = Dir.GetSafeNormal2D() * NET_Mps * M2CM;
	bool bGlb = false;
	if (UStaticMesh* SM = XGearNet::ResolveNetMesh(bGlb); SM && bGlb)
	{
		Body->SetStaticMesh(SM);
		const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
		const float MaxAxis = FMath::Max3(Span.X, Span.Y, Span.Z);
		if (MaxAxis > 0.01f)
		{
			Body->SetRelativeScale3D(FVector(NET_ProxyLenM / MaxAxis));
		}
		FVector LongAxis = FVector::XAxisVector;
		if (Span.Y >= Span.X && Span.Y >= Span.Z) { LongAxis = FVector::YAxisVector; }
		else if (Span.Z >= Span.X && Span.Z >= Span.Y) { LongAxis = FVector::ZAxisVector; }
		Body->SetRelativeRotation(FQuat::FindBetweenNormals(LongAxis, FVector::ZAxisVector));
	}
	else
	{
		// プロキシ: エンジン Sphere(1m) → 0.5m 球（規格 NET_ProxyLenM = docs/36 §2）
		Body->SetRelativeScale3D(FVector(NET_ProxyLenM));
	}
	if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, 2.4f))
	{
		Body->SetMaterial(0, Mid);   // ネット = 自機色（捕獲演出まで一貫 = docs/36 §2）
	}
	SetActorRotation(FRotationMatrix::MakeFromZ(Vel).Rotator());
	++XGearNet::Stats().Fired;
}

void AXGearCaptureNet::Tick(float Dt)
{
	Super::Tick(Dt);
	LifeT += Dt;
	if (LifeT >= NET_RangeM / NET_Mps)
	{
		UE_LOG(LogTemp, Log, TEXT("[NET] 弾消滅（最接近 %s %.2fm = 外れ弾の分布計器）"),
		       MinPeName.IsEmpty() ? TEXT("なし") : *MinPeName, MinPeDistM < 1e8f ? MinPeDistM : -1.f);
		Destroy();
		return;
	}
	const FVector A = GetActorLocation();
	const FVector B = A + Vel * Dt;
	SetActorLocation(B);

	// ---- 捕獲判定: **PE のみ**（docs/36 §2 = 機体・Guardian・王・turf には無効）----
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (M->MobState == EMobState::Dead || M->MobState == EMobState::Return)
		{
			continue;
		}
		const float D = FMath::PointDistToSegment(M->GetActorLocation(), A, B) / M2CM;
		if (D < MinPeDistM)
		{
			MinPeDistM = D;
			MinPeName = M->GetName();
		}
		const float CapR = M->GetSimpleCollisionRadius() / M2CM;
		if (D <= NET_HitRM + CapR)
		{
			const float SpanM = M->GameplaySpanM();
			if (NetSizeM + 0.001f >= SpanM)
			{
				// 捕獲成立: 包む → 吸収 → スコア（帰属 = 射手へ**直接** = 不具合33 型の帰属切れなし）
				++XGearNet::Stats().Captures;
				const float Pts = SpanM * SCORE_MobPerSpanM;   // 表示用の素点（倍率は GameMode 側）
				UE_LOG(LogTemp, Warning,
				       TEXT("[NET] 捕獲 成立 → %s（差し渡し %.2fm ≤ ネット %.2fm / by %s / 素点 %.0f）"),
				       *M->GetName(), SpanM, NetSizeM,
				       Shooter.IsValid() ? *Shooter->GetName() : TEXT("?"), Pts);
				// 演出: ネット展開（自機色の環）+ 吸収の流れ（R-7 但し書き = 軽量・視界阻害なし）
				AXGearShardBurst::SpawnBurst(GetWorld(), M->GetActorLocation(), Tint, 0.55f);
				if (Shooter.IsValid())
				{
					AXGearShardBurst::SpawnBurst(
						GetWorld(),
						(M->GetActorLocation() + Shooter->GetActorLocation()) * 0.5f, Tint, 0.30f);
				}
				if (Shooter.IsValid())
				{
					Shooter->PlayFeedbackThump(0.55f, 850.f, TEXT("捕獲成立"));
				}
				M->CaptureMob(Shooter.Get());
				Destroy();
				return;
			}
			// サイズ不足: 弾かれる（PE は逃げない・ペナルティなし = docs/36 §2）
			++XGearNet::Stats().SizeRefusals;
			UE_LOG(LogTemp, Warning,
			       TEXT("[NET] サイズ不足 → %s（差し渡し %.2fm > ネット %.2fm）ネットが弾かれた"
			            "（PE は逃げない・ペナルティなし）"),
			       *M->GetName(), SpanM, NetSizeM);
			AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
			                             FLinearColor(0.9f, 0.9f, 1.0f), 0.22f);
			if (Shooter.IsValid())
			{
				// docs/36 §2 の字義「弾かれる演出+専用音」（高い短音 = 成立 850Hz と聞き分く）
				Shooter->PlayFeedbackThump(0.45f, 1500.f, TEXT("ネット弾かれ（サイズ不足）"));
			}
			Destroy();
			return;
		}
	}

	// ---- 陰性対照の分母: 機体/Guardian の素通り edge（効果は一切ない）----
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
			++XGearNet::Stats().PassThroughGear;
		}
	}
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (FVector::Dist2D(It->GetActorLocation(), B) / M2CM < 3.0f
		    && !PassedGuards.Contains(It->GetUniqueID()))
		{
			PassedGuards.Add(It->GetUniqueID());
			++XGearNet::Stats().PassThroughGuard;
		}
	}
}
