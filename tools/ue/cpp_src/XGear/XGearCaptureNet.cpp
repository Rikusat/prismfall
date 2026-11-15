// XGearCaptureNet.cpp — v35 電磁ネット（正典 = docs/36 §2）
#include "XGearCaptureNet.h"
#include "XGearGTProbe.h"
#include "XGearNetFunnel.h"
#include "XGearF1GameMode.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearMob.h"
#include "XGearFunnel.h"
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

// v37（docs/37 §1a 改訂）: 三球ボーラスの球。registry = data/net_balls.txt（blade と同形式）
UStaticMesh* ResolveNetBallMesh(bool& bOutGlb)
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
	const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/net_balls.txt");
	FString Text;
	FString Mesh = TEXT("STD_PROXY");
	FString Id = TEXT("NET_BALL_STD");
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
		       TEXT("[NET] 球 registry なし（%s）→ STD_PROXY（エンジン球）で続行"), *Path);
	}
	if (Mesh != TEXT("STD_PROXY"))
	{
		const FString Stem = FPaths::GetBaseFilename(Mesh);
		const FString MeshPath = FString::Printf(
			TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai.%s_ai"), *Stem, *Stem, *Stem, *Stem);
		if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, *MeshPath))
		{
			// 🔴 不具合39 規約（docs/34 §9）: raw static キャッシュは AddToRoot で GC 整合
			SM->AddToRoot();
			const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
			UE_LOG(LogTemp, Warning,
			       TEXT("[NET] glb 球 %s（%s）uasset 実測 資産寸=(%.2f, %.2f, %.2f)m → "
			            "%.2fm 規格へ正規化（取込の軸・倍率は信じない = 不具合36）"),
			       *Id, *Stem, Span.X, Span.Y, Span.Z, NET_BallM);
			Cached = SM;
			bCachedGlb = true;
			bOutGlb = true;
			return SM;
		}
		UE_LOG(LogTemp, Error,
		       TEXT("[NET] 🔴 球メッシュのロード失敗: %s → STD_PROXY へ退避（02 の取込を確認）"),
		       *MeshPath);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[NET] 球レジストリ OK: %s | mesh=%s（三球ボーラス = docs/37 §1a v37）"), *Id, *Mesh);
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
	       TEXT("[NET] 射出 %d / 捕獲=浮上開始 %d / サイズ不足 %d / CD 拒否 %d / "
	            "潜在得点合計 %.0f（v38 §4: 実得点は 25m 到達で確定 = [NET] 浮上完了行）"),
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

// 🔴 v159 §1 環1「飛翔開始」= この Init が走った回数
void AXGearCaptureNet::Init(AXGearPawn* InShooter, const FVector& Dir, const FLinearColor& InTint,
                            float InNetSizeM)
{
	Shooter = InShooter;
	Tint = InTint;
	NetSizeM = InNetSizeM;
	Vel = Dir.GetSafeNormal2D() * NET_Mps * M2CM;
	// ---- v37（docs/37 §1a 改訂）: エミッタ = **三球ボーラス** ----
	// 鉄球（NET_BALL_01 glb・到着まで STD_PROXY = エンジン球）を 120°・規約位置 r=NET_AnchorRM
	// の編隊で 3 インスタンス。旧単一エミッタ（Body/NET_01 スロット）は非表示で履歴保存
	Body->SetVisibility(false);
	Carrier = NewObject<USceneComponent>(this, TEXT("BolaCarrier"));
	Carrier->SetupAttachment(RootComponent);
	Carrier->RegisterComponent();
	bool bBallGlb = false;
	UStaticMesh* BallSM = XGearNet::ResolveNetBallMesh(bBallGlb);
	UStaticMesh* Proxy = nullptr;
	if (!BallSM)
	{
		Proxy = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	}
	for (int32 i = 0; i < 3; ++i)
	{
		UStaticMeshComponent* Ball = NewObject<UStaticMeshComponent>(this);
		Ball->SetupAttachment(Carrier);
		Ball->RegisterComponent();
		Ball->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Ball->SetCastShadow(false);
		float Norm = NET_BallM;   // エンジン球 = 1m → 0.2m
		if (BallSM)
		{
			Ball->SetStaticMesh(BallSM);
			const FVector Span = BallSM->GetBounds().BoxExtent * 2.f / M2CM;
			const float MaxAxis = FMath::Max3(Span.X, Span.Y, Span.Z);
			Norm = (MaxAxis > 0.01f) ? NET_BallM / MaxAxis : 1.f;
		}
		else if (Proxy)
		{
			Ball->SetStaticMesh(Proxy);
		}
		Ball->SetRelativeScale3D(FVector(Norm));
		const float Th = 2.f * PI * i / 3.f;
		Ball->SetRelativeLocation(FVector(FMath::Cos(Th), FMath::Sin(Th), 0.f)
		                          * NET_AnchorRM * M2CM);
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, 2.4f))
		{
			Ball->SetMaterial(0, Mid);   // ネット = 自機色（捕獲演出まで一貫 = docs/36 §2）
		}
		Balls.Add(Ball);
	}
	SetActorRotation(FRotationMatrix::MakeFromZ(Vel).Rotator());
	++XGearNet::Stats().Fired;
}

void AXGearCaptureNet::Tick(float Dt)
{
	XGEAR_GT_SCOPE("CaptureNet.Tick");
	Super::Tick(Dt);
	// ---- v36（docs/37 §1b）: 展開 → 包む（判定はサイズで確定済み・実行は包み終わり）----
	if (Phase == 1)
	{
		PhaseT += Dt;
		UpdateNetStrips(0.f);
		if (PhaseT >= NET_DeploySec)
		{
			Phase = 2;
			PhaseT = 0.f;
		}
		return;
	}
	if (Phase == 2)
	{
		PhaseT += Dt;
		UpdateNetStrips(FMath::Clamp(PhaseT / NET_WrapSec, 0.f, 1.f));
		if (PhaseT >= NET_WrapSec)
		{
			ResolveDeploy();
		}
		return;
	}
	LifeT += Dt;
	if (LifeT >= NET_RangeM / NET_Mps)
	{
		// 🔴 v159 §1 環5「外れ消滅」= 寿命切れ Destroy
		{
			AXGearPawn* Sh = Shooter.Get();
			XGearNetFunnel::Ring((Sh && Sh->IsPlayerControlled()) ? 0 : 1, 5);
		}
		UE_LOG(LogTemp, Log, TEXT("[NET] 弾消滅（最接近 %s %.2fm = 外れ弾の分布計器）"),
		       MinPeName.IsEmpty() ? TEXT("なし") : *MinPeName, MinPeDistM < 1e8f ? MinPeDistM : -1.f);
		Destroy();
		return;
	}
	// 飛行中は編隊スピン = 剛体感（docs/37 §1a v37「三球ボーラス」。展開で停止）
	if (Carrier)
	{
		Carrier->AddLocalRotation(FRotator(0.f, NET_BallSpinDps * Dt, 0.f));
	}
	const FVector A = GetActorLocation();
	const FVector B = A + Vel * Dt;
	SetActorLocation(B);

	// ---- 接触検知: **PE のみ**（docs/36 §2 = 機体・Guardian・王・turf には無効）----
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (M->MobState == EMobState::Dead || M->MobState == EMobState::Return)
		{
			continue;
		}
		// 🔴 v62 §1b: 判定は**描画実体の球**（活性 PE は ActiveSkel 実バウンズ）。
		//   旧: GetActorLocation + SimpleCollisionRadius = rig 後は隠した静的 Mesh の小プロキシを
		//   測って網が当たらなかった（不具合66）。
		FVector HitC;
		float HitRCm;
		M->GetCaptureSphere(HitC, HitRCm);
		const float D = FMath::PointDistToSegment(HitC, A, B) / M2CM;
		if (D < MinPeDistM)
		{
			MinPeDistM = D;
			MinPeName = M->GetName();
		}
		const float CapR = HitRCm / M2CM;
		if (D <= NET_HitRM + CapR)
		{
			StartDeploy(M);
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

// ---- v36（docs/37 §1b）: 網の展開シーケンス ------------------------------------------------
void AXGearCaptureNet::StartDeploy(AXGearMob* Target)
{
	// 🔴 v159 §1 環2「到達」= StartDeploy が呼ばれた回数（網が PE に触れた）
	{
		AXGearPawn* Sh = Shooter.Get();
		XGearNetFunnel::Ring((Sh && Sh->IsPlayerControlled()) ? 0 : 1, 2);
	}
	Phase = 1;
	PhaseT = 0.f;
	DeployTarget = Target;
	// 🔴 v145 §1: ④ネットが自分へ飛んできた / ⑤当たった（包みに入った時点で命中）
	if (Target && !Target->bFnNetFired)
	{
		// 🔴 v146 §3: **後ろの環は前の環を含意する**（漏斗の単調性）。
		//   ③HuntR内 は 0.25s 間引きの標本なので、標本の合間に捕まると
		//   「④はあるのに③が無い」= **④が 109%** になる（v145 で実際に出た）。
		//   → ネットが飛んだ時点で ②③ も満たしたものとして数える。
		if (!Target->bFnEmerged) { Target->bFnEmerged = true; XGearFunnel::Ring(Target->FunnelTag, 1); }
		if (!Target->bFnNear)    { Target->bFnNear = true;    XGearFunnel::Ring(Target->FunnelTag, 2); }
		Target->bFnNetFired = true; Target->bFnNetHit = true;
		XGearFunnel::Ring(Target->FunnelTag, 3);
		XGearFunnel::Ring(Target->FunnelTag, 4);
	}
	Vel = FVector::ZeroVector;   // その場で展開（スピン停止 = 状態遷移を回転で語る）
	DeployFw = (Target->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	if (DeployFw.IsNearlyZero())
	{
		DeployFw = GetActorForwardVector().GetSafeNormal2D();
	}
	const float SpanM = Target->GameplaySpanM();
	// 🔴 v39 §1: **サイズ判定を撤廃**（全 PE 捕獲可能）。難度は「獲れるか」→「運びきれるか撃ち落とされるか」へ。
	//   大物ほど浮上が遅い（Mob 側の span 補正）= 低ネット Lv で大物 = 最も長く晒される = ハイリスク。
	bWillCapture = true;
	// 網の骨 = エミッシブ・ワイヤ（v30 灯規律 = 新規ライト禁止・エミッシブのみ。
	// Niagara 案は uasset バイナリ増（docs/13 §16）を伴うため既存文法で代替 = [F] 報告）
	UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	for (int32 i = 0; i < NET_StripN && Cyl; ++i)
	{
		UStaticMeshComponent* S = NewObject<UStaticMeshComponent>(this);
		S->SetupAttachment(RootComponent);
		S->SetUsingAbsoluteLocation(true);
		S->SetUsingAbsoluteRotation(true);
		S->SetUsingAbsoluteScale(true);
		S->RegisterComponent();
		S->SetStaticMesh(Cyl);
		S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		S->SetCastShadow(false);
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, 2.6f))
		{
			S->SetMaterial(0, Mid);
		}
		Strips.Add(S);
	}
	// v37: 三球ボーラスの**球間電弧** 3 本（展開の予兆 = 球→球。エミッシブ・ワイヤ同方式）
	for (int32 i = 0; i < 3 && Cyl; ++i)
	{
		UStaticMeshComponent* A = NewObject<UStaticMeshComponent>(this);
		A->SetupAttachment(RootComponent);
		A->SetUsingAbsoluteLocation(true);
		A->SetUsingAbsoluteRotation(true);
		A->SetUsingAbsoluteScale(true);
		A->RegisterComponent();
		A->SetStaticMesh(Cyl);
		A->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		A->SetCastShadow(false);
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, 3.4f))
		{
			A->SetMaterial(0, Mid);
		}
		Arcs.Add(A);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[NET] 展開 網（対象 %s 差し渡し %.2fm → 包む〔v39 §1 = 全 PE 捕獲可・サイズ判定撤廃〕/ "
	            "骨 %d 本 + 球間電弧 3 本・アンカー r%.2fm〔三球ボーラス v37〕）"),
	       *Target->GetName(), SpanM, NET_StripN, NET_AnchorRM);
	UpdateNetStrips(0.f);
}

void AXGearCaptureNet::UpdateNetStrips(float WrapK)
{
	XGEAR_GT_SCOPE("CaptureNet.UpdateNetStrips");
	// サイズ = 見た目 = 判定の三一致（R-3）: 傘の縁の直径 = NetSizeM そのもの
	const FVector C = GetActorLocation();
	const FVector E1 = FVector::CrossProduct(FVector::UpVector, DeployFw).GetSafeNormal();
	const FVector E2 = FVector::UpVector;
	const float OpenK = (Phase == 1) ? FMath::Clamp(PhaseT / NET_DeploySec, 0.f, 1.f) : 1.f;
	const float RimR = OpenK * NetSizeM * 0.5f * M2CM;
	const FVector RimC = C + DeployFw * 0.6f * M2CM;
	const FVector TgtC = DeployTarget.IsValid() ? DeployTarget->GetActorLocation() : RimC;
	for (int32 i = 0; i < Strips.Num(); ++i)
	{
		const float Th = 2.f * PI * i / FMath::Max(1, Strips.Num());
		const FVector Perp = E1 * FMath::Cos(Th) + E2 * FMath::Sin(Th);
		const FVector Anchor = C + Perp * NET_AnchorRM * M2CM;   // 規約アンカー（中心から r の方位）
		FVector Rim = RimC + Perp * RimR;
		Rim = FMath::Lerp(Rim, TgtC, WrapK);   // 包む = 縁が対象へ収縮
		const FVector Mid = (Anchor + Rim) * 0.5f;
		const FVector Span = Rim - Anchor;
		const float LenCm = FMath::Max(Span.Size(), 1.f);
		Strips[i]->SetWorldLocation(Mid);
		Strips[i]->SetWorldRotation(FRotationMatrix::MakeFromZ(Span.GetSafeNormal()).Rotator());
		Strips[i]->SetWorldScale3D(FVector(0.04f, 0.04f, LenCm / 100.f));
	}
	// v37: 球間電弧（球の実ワールド位置を繋ぐ・明滅ジッタ = 電弧の言語。位置は編隊が真実源）
	for (int32 i = 0; i < Arcs.Num() && Balls.Num() >= 3; ++i)
	{
		const FVector Pa = Balls[i]->GetComponentLocation();
		const FVector Pb = Balls[(i + 1) % 3]->GetComponentLocation();
		const FVector Span = Pb - Pa;
		const float LenCm = FMath::Max(Span.Size(), 1.f);
		const float Flick = 0.7f + 0.6f * FMath::Abs(FMath::Sin(PhaseT * 40.f + i * 2.1f));
		Arcs[i]->SetWorldLocation((Pa + Pb) * 0.5f);
		Arcs[i]->SetWorldRotation(FRotationMatrix::MakeFromZ(Span.GetSafeNormal()).Rotator());
		Arcs[i]->SetWorldScale3D(FVector(0.02f * Flick, 0.02f * Flick, LenCm / 100.f));
	}
}

void AXGearCaptureNet::ResolveDeploy()
{
	AXGearMob* M = DeployTarget.Get();
	if (!M || M->MobState == EMobState::Dead)
	{
		// 🔴 v159 §1 環6「対象消失」
		{
			AXGearPawn* Sh = Shooter.Get();
			XGearNetFunnel::Ring((Sh && Sh->IsPlayerControlled()) ? 0 : 1, 6);
		}
		UE_LOG(LogTemp, Log, TEXT("[NET] 包み中に対象消失 → 霧散（判定なし）"));
		Destroy();
		return;
	}
	// 🔴 v159 §1 環3「展開」= ResolveDeploy が対象生存で走った
	{
		AXGearPawn* Sh = Shooter.Get();
		XGearNetFunnel::Ring((Sh && Sh->IsPlayerControlled()) ? 0 : 1, 3);
	}
	const float SpanM = M->GameplaySpanM();
	if (bWillCapture)
	{
		// 🔴 v38 §4: 捕獲成立 = **その場で得点しない**。網に包まれ**浮上開始**（25m 到達で得点確定）。
		//   得点は DieMob → NotifyMobKill が捕獲者へ直接帰属（不具合33 型の切れなし）。
		//   Pts は「上がりきれば入る潜在得点」の計器（NET 検証行）。ScoreSum = 潜在得点合計。
		++XGearNet::Stats().Captures;
		// 🔴 v159 §1 環4「捕獲成立」+ 捕獲の場所（口からの距離）
		{
			AXGearPawn* Sh = Shooter.Get();
			const int32 Co = (Sh && Sh->IsPlayerControlled()) ? 0 : 1;
			XGearNetFunnel::Ring(Co, 4);
			if (const AXGearF1GameMode* Gf = AXGearF1GameMode::Get(GetWorld()))
			{
				XGearNetFunnel::CapturePlace(Co,
					FVector::Dist2D(M->GetActorLocation(), Gf->GetRiftCenterW()) / 100.f);
			}
		}
		if (!M->bFnCaptured) { M->bFnCaptured = true; XGearFunnel::Ring(M->FunnelTag, 5); }
		const float Pts = SpanM * SCORE_MobPerSpanM;
		XGearNet::Stats().ScoreSum += Pts;
		UE_LOG(LogTemp, Warning,
		       TEXT("[NET] 捕獲成立 → 浮上開始 %s（差し渡し %.2fm ≤ ネット %.2fm / by %s / "
		            "潜在得点 %.0f = 25m 到達で確定）"),
		       *M->GetName(), SpanM, NetSizeM,
		       Shooter.IsValid() ? *Shooter->GetName() : TEXT("?"), Pts);
		// v53 §4b: 捕獲成立は**電弧**（既存の電弧演出の強化 = 冷めずに高周波で明滅）
		AXGearShardBurst::SpawnBurst(GetWorld(), M->GetActorLocation(), Tint, 0.55f,
		                             nullptr, 35.f, 1.f, EXGearSparkKind::Arc);
		if (Shooter.IsValid())
		{
			Shooter->PlayFeedbackThump(0.55f, 850.f, TEXT("捕獲成立 = 浮上開始"));
		}
		M->CaptureMob(Shooter.Get());   // v38 §4: StartLevitation（即時撃破ではない）
		Destroy();
		return;
	}
	// サイズ不足: 網が裂けて霧散（docs/37 §1b の専用演出 + 専用音。PE は逃げない）
	++XGearNet::Stats().SizeRefusals;
	UE_LOG(LogTemp, Warning,
	       TEXT("[NET] サイズ不足 → %s（差し渡し %.2fm > ネット %.2fm）網が裂けて霧散"
	            "（PE は逃げない・ペナルティなし）"),
	       *M->GetName(), SpanM, NetSizeM);
	AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(), FLinearColor(0.9f, 0.9f, 1.0f), 0.30f);
	if (Shooter.IsValid())
	{
		Shooter->PlayFeedbackThump(0.45f, 1500.f, TEXT("ネット弾かれ（サイズ不足）"));
	}
	Destroy();
}
