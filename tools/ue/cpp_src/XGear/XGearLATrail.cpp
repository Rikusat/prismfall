// XGearLATrail.cpp — L-A ビット 32: 光の尾・床の筋（説明は XGearLATrail.h）
#include "XGearLATrail.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

void FXGearLATrail::Init(AActor* Owner, const FXGearLATrailParams& P, const TCHAR* Name)
{
	Params = P;
	if (!Owner || Mesh.IsValid()) { return; }
	UProceduralMeshComponent* M = NewObject<UProceduralMeshComponent>(Owner, FName(Name));
	M->SetupAttachment(Owner->GetRootComponent());
	M->SetUsingAbsoluteLocation(true);
	M->SetUsingAbsoluteRotation(true);
	M->SetUsingAbsoluteScale(true);
	M->SetWorldTransform(FTransform::Identity);
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->SetCastShadow(false);
	M->bUseAsyncCooking = false;
	M->RegisterComponent();
	Mesh = M;
	if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/Materials/M_XG_VertexEmissive.M_XG_VertexEmissive")))
	{
		UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Base, M);
		D->SetScalarParameterValue(TEXT("EmissiveMul"), 1.f);
		D->SetScalarParameterValue(TEXT("OpacityMul"), 1.f);
		M->SetMaterial(0, D);
		Mid = D;
	}
	else
	{
		UE_LOG(LogTemp, Error, TEXT("[LA-TRAIL] 🔴 M_XG_VertexEmissive が無い — 光の尾は出ません（content の 15 を回す）"));
	}
}

void FXGearLATrail::Clear()
{
	Pts.Reset();
	if (UProceduralMeshComponent* M = Mesh.Get())
	{
		if (bBuilt) { M->ClearAllMeshSections(); bBuilt = false; }
		M->SetVisibility(false);
	}
}

bool FXGearLATrail::IsVisible() const
{
	const UProceduralMeshComponent* M = Mesh.Get();
	return M && M->IsVisible() && bBuilt;
}

void FXGearLATrail::Tick(float Dt, const FVector& PosCm, float YawDeg, float SpeedMps, float FloorZCm, const FLinearColor& Col, bool bOn)
{
	UProceduralMeshComponent* M = Mesh.Get();
	if (!M) { return; }
	if (!bOn)
	{
		if (Pts.Num() > 0 || bBuilt) { Clear(); }
		return;
	}
	UWorld* W = M->GetWorld();
	const double Now = W ? W->GetTimeSeconds() : 0.0;
	const FVector Fwd = FRotator(0.f, YawDeg, 0.f).Vector();
	const FVector Right = FRotator(0.f, YawDeg + 90.f, 0.f).Vector();
	FVector Head = PosCm - Fwd * (Params.BackM * 100.f) + Right * (Params.SideM * 100.f);
	Head.Z = Params.bFloor ? (FloorZCm + Params.HeightM * 100.f) : (FloorZCm + Params.HeightM * 100.f);
	const float A = FMath::Clamp((SpeedMps - Params.MinSpeedMps) / FMath::Max(Params.MinSpeedMps, 0.5f), 0.f, 1.f);
	if (Pts.Num() == 0 || FVector::DistSquared(Pts.Last().P, Head) > 25.f * 25.f || Now - Pts.Last().T > 0.03)
	{
		Pts.Add({ Head, Now, A });
	}
	else
	{
		Pts.Last().P = Head;
		Pts.Last().A = A;
	}
	while (Pts.Num() > 0 && Now - Pts[0].T > Params.LifeSec) { Pts.RemoveAt(0, 1, EAllowShrinking::No); }
	if (Pts.Num() < 2 || A <= 0.f)
	{
		if (bBuilt) { M->ClearAllMeshSections(); bBuilt = false; }
		M->SetVisibility(false);
		return;
	}
	// 帯の向き: 床の筋 = 水平に垂直（平ら）/ 光の尾 = 道筋とカメラへの向きの外積（カメラへ向けた帯）
	FVector CamLoc = Head + FVector(0.f, 0.f, 300.f);
	if (APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr)
	{
		if (PC->PlayerCameraManager) { CamLoc = PC->PlayerCameraManager->GetCameraLocation(); }
	}
	const int32 N = Pts.Num();
	TArray<FVector> V; TArray<int32> I; TArray<FVector> Nn; TArray<FVector2D> Uv; TArray<FLinearColor> C; TArray<FProcMeshTangent> Tg;
	V.Reserve(2 * N); C.Reserve(2 * N); Uv.Reserve(2 * N); Nn.Reserve(2 * N);
	const float HalfW = 0.5f * Params.WidthM * 100.f;
	for (int32 k = 0; k < N; ++k)
	{
		const FVector P = Pts[k].P;
		const FVector Dir = (k + 1 < N ? Pts[k + 1].P - P : P - Pts[k - 1].P).GetSafeNormal();
		FVector Side;
		if (Params.bFloor)
		{
			Side = FVector::CrossProduct(FVector::UpVector, Dir).GetSafeNormal();
		}
		else
		{
			Side = FVector::CrossProduct(Dir, (CamLoc - P).GetSafeNormal()).GetSafeNormal();
		}
		if (Side.IsNearlyZero()) { Side = Right; }
		// 尾へ向かって細く・薄く（年齢 0 = 頭）
		const float Age = float((Now - Pts[k].T) / FMath::Max(Params.LifeSec, 0.05f));
		const float Fade = FMath::Clamp(1.f - Age, 0.f, 1.f);
		const float Wk = HalfW * (0.35f + 0.65f * Fade);
		V.Add(P - Side * Wk);
		V.Add(P + Side * Wk);
		const FLinearColor Ck(Col.R * Params.Emis, Col.G * Params.Emis, Col.B * Params.Emis, Params.Alpha * Fade * Fade * Pts[k].A);
		C.Add(Ck); C.Add(Ck);
		Uv.Add(FVector2D(Age, 0.f)); Uv.Add(FVector2D(Age, 1.f));
		Nn.Add(FVector::UpVector); Nn.Add(FVector::UpVector);
	}
	for (int32 k = 0; k + 1 < N; ++k)
	{
		const int32 a = 2 * k, b = a + 1, c = a + 2, d = a + 3;
		I.Add(a); I.Add(c); I.Add(b);
		I.Add(b); I.Add(c); I.Add(d);
	}
	if (!bBuilt)
	{
		M->CreateMeshSection_LinearColor(0, V, I, Nn, Uv, C, Tg, false);
		bBuilt = true;
	}
	else
	{
		// 頂点の数が変わる = 作り直し（UpdateMeshSection は同じ数のときだけ）
		M->CreateMeshSection_LinearColor(0, V, I, Nn, Uv, C, Tg, false);
	}
	M->SetVisibility(true);
}
