// XGearGearPreview.cpp — v41 §3 機体選択のプレビュー（docs/41 §3a）
#include "XGearGearPreview.h"
#include "XGearGTProbe.h"

#include "Components/StaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/PointLightComponent.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

AXGearGearPreview::AXGearGearPreview()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	// 機体メッシュ（実機の Body を Ping で複製する。既定は engine 円柱 = プレイヤー機体と同じ既定形）
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Root);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cyl.Succeeded()) { Mesh->SetStaticMesh(Cyl.Object); }

	// キャプチャ: メッシュの斜め前上から見下ろす（機体の立体感 = docs/41 §3a「機体映え」）
	Capture = CreateDefaultSubobject<USceneCaptureComponent2D>(TEXT("Capture"));
	Capture->SetupAttachment(Root);
	Capture->SetRelativeLocation(FVector(-260.f, 0.f, 150.f));   // 後方 2.6m・上 1.5m から
	Capture->SetRelativeRotation(FRotator(-18.f, 0.f, 0.f));     // やや見下ろし
	Capture->FOVAngle = 34.f;

	// キー/フィルライト（暗所で形と陰影を出す = メッシュが読める。§2 と同じ思想）
	Key = CreateDefaultSubobject<UPointLightComponent>(TEXT("Key"));
	Key->SetupAttachment(Root);
	Key->SetRelativeLocation(FVector(-150.f, 120.f, 220.f));
	Key->SetIntensity(9000.f);
	Key->SetAttenuationRadius(1200.f);
	Key->SetCastShadows(false);
	Fill = CreateDefaultSubobject<UPointLightComponent>(TEXT("Fill"));
	Fill->SetupAttachment(Root);
	Fill->SetRelativeLocation(FVector(-120.f, -160.f, 60.f));
	Fill->SetIntensity(3000.f);
	Fill->SetAttenuationRadius(1200.f);
	Fill->SetLightColor(FLinearColor(0.5f, 0.7f, 1.0f));   // 冷色フィル（世界観のシアン寄り）
	Fill->SetCastShadows(false);
}

void AXGearGearPreview::EnsureInit()
{
	if (bInit)
	{
		return;
	}
	bInit = true;
	RT = NewObject<UTextureRenderTarget2D>(this);
	RT->RenderTargetFormat = RTF_RGBA8;
	RT->InitAutoFormat(512, 512);
	RT->ClearColor = FLinearColor(0.015f, 0.025f, 0.05f, 1.f);   // 暗い半透明背景（v17 意匠と同系）
	RT->bAutoGenerateMips = false;
	RT->UpdateResourceImmediate(true);
	if (Capture)
	{
		Capture->TextureTarget = RT;
		Capture->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
		Capture->bCaptureEveryFrame = false;   // 表示中だけ回す（PERFW 配慮）
		Capture->bCaptureOnMovement = false;
		// 🔴 この actor の primitive だけ描く = アリーナの雑多を写さない暗所ステージ（背景 = ClearColor）
		Capture->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
		Capture->ShowOnlyActors.Reset();
		Capture->ShowOnlyActors.Add(this);
	}
	MeshMid = XGearMakeGlowMid(this, FLinearColor(0.3f, 0.55f, 1.4f), 0.9f);
	if (MeshMid && Mesh)
	{
		Mesh->SetMaterial(0, MeshMid);   // 発光は控えめ（0.9）= 形が読める（§2 の教訓：光が形を呑まない）
	}
}

void AXGearGearPreview::Ping(const FLinearColor& Tint, UStaticMesh* SrcMesh, float SrcMaxSpanM)
{
	EnsureInit();
	ShownT = 0.35f;   // Ping が途切れたら 0.35s 後にキャプチャ停止
	if (Capture) { Capture->bCaptureEveryFrame = true; }
	// 実機の Body メッシュに追従（= サムネが実メッシュと一致 = 退行の可視化ゲート）
	if (SrcMesh && Mesh && Mesh->GetStaticMesh() != SrcMesh)
	{
		Mesh->SetStaticMesh(SrcMesh);
	}
	if (Mesh)
	{
		// 画角に収まる大きさへ正規化（実機の最大差し渡しに依らず一定サイズで見せる）
		const FVector Ext = Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetBounds().BoxExtent : FVector(50.f);
		const float MaxAxisCm = FMath::Max3(Ext.X, Ext.Y, Ext.Z) * 2.f;
		const float WantCm = 150.f;   // プレビュー内での見かけの差し渡し
		Mesh->SetRelativeScale3D(FVector(MaxAxisCm > 1.f ? WantCm / MaxAxisCm : 1.f));
	}
	if (MeshMid)
	{
		// 機体本体は控えめ発光でティントを乗せる（誰の色かは分かるが形が消えない）
		MeshMid->SetVectorParameterValue(TEXT("GlowColor"), Tint * 0.9f);
	}
}

void AXGearGearPreview::Tick(float Dt)
{
	XGEAR_GT_SCOPE("GearPreview.Tick");
	Super::Tick(Dt);
	if (ShownT <= 0.f)
	{
		if (Capture && Capture->bCaptureEveryFrame) { Capture->bCaptureEveryFrame = false; }
		return;
	}
	ShownT -= Dt;
	Spin += 45.f * Dt;   // ゆっくり回転（docs/41 §3a）
	if (Mesh)
	{
		Mesh->SetRelativeRotation(FRotator(0.f, Spin, 0.f));
	}
}
