// XGearPhoenix.cpp — 🔴 v64a: 不死鳥の羽ばたき（検証用の表示のみ）
#include "XGearPhoenix.h"

#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"

#include "XGearTuning.h"

using namespace XGearTuning;

static const TCHAR* kPhxSK = TEXT("/Game/XGear/AI/PHX_01/skel/SK_PHX_01.SK_PHX_01");

AXGearPhoenix::AXGearPhoenix()
{
	PrimaryActorTick.bCanEverTick = true;
	Skel = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("PhxSkel"));
	SetRootComponent(Skel);
	Skel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Skel->SetCastShadow(false);
}

void AXGearPhoenix::BeginPlay()
{
	Super::BeginPlay();
	if (USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, kPhxSK))
	{
		// 🔴 原マテリアル保持（塗り替えない）。新規の発光表現も足さない。
		Skel->SetSkinnedAssetAndUpdate(M, true);
		const FVector Ext = M->GetBounds().BoxExtent;
		const float Span = FMath::Max(FMath::Max(Ext.X, Ext.Y), Ext.Z) * 2.f / M2CM;
		if (Span > 0.01f)
		{
			Skel->SetWorldScale3D(FVector(V63::PHX_BodySpanM / Span));
		}
		SetupWings();
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("[PHX] 🔴 SK_PHX_01 が無い（取込を確認）"));
	}
}

// 🔴 翼の特定: 名前ではなく**参照ポーズの広がり**で決める。
//   体の横方向（アクタの Right ベクトル）に最も遠い骨を翼端とし、
//   その祖先のうち「胴から最初に分岐した骨」を翼の付け根にする。
void AXGearPhoenix::SetupWings()
{
	Wings.Reset();
	if (!Skel || !Skel->GetSkinnedAsset())
	{
		return;
	}
	const int32 NB = Skel->GetNumBones();
	const FVector Right = GetActorRightVector().GetSafeNormal();
	const FVector Origin = Skel->GetComponentLocation();

	// 左右それぞれで「最も横に出ている骨」を探す
	int32 TipR = INDEX_NONE, TipL = INDEX_NONE;
	float BestR = 0.f, BestL = 0.f;
	FString All;
	for (int32 i = 0; i < NB; ++i)
	{
		const FName BN = Skel->GetBoneName(i);
		const float Lat = FVector::DotProduct(
			Skel->GetBoneLocationByName(BN, EBoneSpaces::WorldSpace) - Origin, Right) / M2CM;
		if (Lat > BestR) { BestR = Lat; TipR = i; }
		if (-Lat > BestL) { BestL = -Lat; TipL = i; }
		if (All.Len() < 400) { All += BN.ToString() + TEXT(" "); }
	}
	UE_LOG(LogTemp, Warning, TEXT("[PHX] UE 側の骨 %d 本: %s"), NB, *All);
	UE_LOG(LogTemp, Warning,
	       TEXT("[PHX] 横への広がり: 右端 %s (+%.2fm) / 左端 %s (−%.2fm)"),
	       TipR != INDEX_NONE ? *Skel->GetBoneName(TipR).ToString() : TEXT("-"), BestR,
	       TipL != INDEX_NONE ? *Skel->GetBoneName(TipL).ToString() : TEXT("-"), BestL);

	auto AddWing = [this, NB](int32 Tip, float Side, float Lat)
	{
		if (Tip == INDEX_NONE || Lat < 0.08f)
		{
			return;   // 横に出ていない = 翼ではない（判定不能を ✅ にしない）
		}
		// 付け根 = 翼端から祖先を辿り、**横への張り出しが十分小さくなる手前**の骨
		FName Cur = Skel->GetBoneName(Tip);
		FName Root = Cur;
		const FVector Right = GetActorRightVector().GetSafeNormal();
		const FVector Origin = Skel->GetComponentLocation();
		for (int32 g = 0; g < 12; ++g)
		{
			const FName P = Skel->GetParentBone(Cur);
			if (P.IsNone()) { break; }
			const float L = FMath::Abs(FVector::DotProduct(
				Skel->GetBoneLocationByName(P, EBoneSpaces::WorldSpace) - Origin, Right)) / M2CM;
			Root = Cur;
			if (L < 0.06f) { break; }   // 胴に戻った = ここが分岐点
			Cur = P;
		}
		FWing W;
		W.Root = Root;
		W.Tip = Skel->GetBoneName(Tip);
		W.Side = Side;
		W.RefRot = Skel->GetBoneTransformByName(W.Root, EBoneSpaces::ComponentSpace).Rotator();

		// ---- 軸の自己較正: 各軸へ +12° 入れて**翼端が上下にどれだけ動くか**を測る ----
		const FVector Up = GetActorUpVector().GetSafeNormal();
		const FVector Base = Skel->GetBoneLocationByName(W.Tip, EBoneSpaces::WorldSpace);
		float BestD = 0.f;
		for (int32 ax = 0; ax < 3; ++ax)
		{
			FRotator R = W.RefRot;
			if (ax == 0) { R.Pitch += 12.f; } else if (ax == 1) { R.Yaw += 12.f; } else { R.Roll += 12.f; }
			FTransform X = Skel->GetBoneTransformByName(W.Root, EBoneSpaces::ComponentSpace);
			X.SetRotation(FQuat(R));
			Skel->SetBoneTransformByName(W.Root, X, EBoneSpaces::ComponentSpace);
			const float Dv = FVector::DotProduct(
				Skel->GetBoneLocationByName(W.Tip, EBoneSpaces::WorldSpace) - Base, Up);
			if (FMath::Abs(Dv) > FMath::Abs(BestD)) { BestD = Dv; W.AxisIdx = ax; }
		}
		FTransform X0 = Skel->GetBoneTransformByName(W.Root, EBoneSpaces::ComponentSpace);
		X0.SetRotation(FQuat(W.RefRot));
		Skel->SetBoneTransformByName(W.Root, X0, EBoneSpaces::ComponentSpace);
		W.AxisSign = (BestD >= 0.f) ? 1.f : -1.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[PHX] 翼 %s（%s / 端 %s / 横 %.2fm）: 較正 軸=%s 符号=%+.0f"
		            " / +12° で翼端が上下へ %.2fcm"),
		       *W.Root.ToString(), Side > 0 ? TEXT("右") : TEXT("左"), *W.Tip.ToString(), Lat,
		       W.AxisIdx == 0 ? TEXT("Pitch") : (W.AxisIdx == 1 ? TEXT("Yaw") : TEXT("Roll")),
		       W.AxisSign, BestD);
		Wings.Add(W);
	};
	AddWing(TipR, +1.f, BestR);
	AddWing(TipL, -1.f, BestL);
	UE_LOG(LogTemp, Warning,
	       TEXT("[PHX] 羽ばたきを構成: 翼 %d 枚（%.1fHz / 振り角 ±%.0f°）"
	            " — **接地しないので滑りの問題は起きない**"),
	       Wings.Num(), V63::PHX_FlapHz, V63::PHX_FlapDeg);
}

void AXGearPhoenix::TickFlap(float Dt)
{
	if (Wings.Num() == 0 || !Skel)
	{
		return;
	}
	FlapPhase = FMath::Frac(FlapPhase + V63::PHX_FlapHz * Dt);
	// 上げは速く・下げ（打ち下ろし）はゆっくり = 羽ばたきに見える非対称
	const float S = FMath::Sin(FlapPhase * 2.f * PI);
	const float Deg = S * V63::PHX_FlapDeg;
	for (FWing& W : Wings)
	{
		FRotator R = W.RefRot;
		const float D = Deg * W.AxisSign;
		if (W.AxisIdx == 0) { R.Pitch += D; }
		else if (W.AxisIdx == 1) { R.Yaw += D; }
		else { R.Roll += D; }
		FTransform X = Skel->GetBoneTransformByName(W.Root, EBoneSpaces::ComponentSpace);
		X.SetRotation(FQuat(R));
		Skel->SetBoneTransformByName(W.Root, X, EBoneSpaces::ComponentSpace);

		// 検証: 翼端が**実際に動いている**こと（在る vs 効く = docs/56 類型B）
		const FVector TW = Skel->GetBoneLocationByName(W.Tip, EBoneSpaces::WorldSpace);
		if (W.bHadTip && Dt > 1e-4f)
		{
			const float Mv = FVector::Dist(TW, W.LastTipW) / M2CM;
			TipTravelSum += Mv; ++TipN; TipMax = FMath::Max(TipMax, Mv);
		}
		W.LastTipW = TW;
		W.bHadTip = true;
	}
	LogT -= Dt;
	if (LogT <= 0.f && TipN > 0)
	{
		LogT = 2.0f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[PHX] 羽ばたき %.1fHz / 振り角 ±%.0f° / **翼端の移動** 平均 %.1fmm/frame・"
		            "最大 %.1fmm/frame（標本 %d）= 動いている証拠"),
		       V63::PHX_FlapHz, V63::PHX_FlapDeg,
		       TipTravelSum / TipN * 1000.f, TipMax * 1000.f, TipN);
		TipTravelSum = 0.f; TipN = 0; TipMax = 0.f;
	}
}

void AXGearPhoenix::Tick(float Dt)
{
	Super::Tick(Dt);
	// 🔴 v64b: **検証表示なので自機に追従させる。**
	//   固定位置に湧かせると、自機が 10m/s で走るため 1 秒で框外に出る（実測で踏んだ）。
	//   ゲーム内の役割（旋回・索敵）は未実装なので、ここは**撮影のための定位**にすぎない。
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (const APawn* P = PC->GetPawn())
		{
			const FVector Want = P->GetActorLocation()
				+ P->GetActorForwardVector().GetSafeNormal2D() * 6.f * M2CM
				+ FVector(0.f, 0.f, 0.8f * M2CM);
			SetActorLocation(FMath::VInterpTo(GetActorLocation(), Want, Dt, 6.f));
			SetActorRotation(FRotator(0.f, P->GetActorRotation().Yaw, 0.f));
		}
	}
	TickFlap(Dt);
}
