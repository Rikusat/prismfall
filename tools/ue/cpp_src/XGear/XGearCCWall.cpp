// XGearCCWall — 結晶の壁（完成フェーズ 段 4 波 2）。設計と配る物 = XGearCCWall.h の頭。
#include "XGearCCWall.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearCCSimStat.h"
#include "XGearCCExt.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "XGearCCCfg.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

using namespace XGearCC;

AXGearCCWall::AXGearCCWall()
{
	PrimaryActorTick.bCanEverTick = true;
	Tags.Add(TEXT("CCWall"));   // 飛行の床の読みが、壁の天面を床に数えない
	bReplicates = true;
	bAlwaysRelevant = true;
	SetReplicatingMovement(false);   // 動かない（位置と向きは出すときに 1 回届く）
	SetNetUpdateFrequency(10.f);
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Crystal(TEXT("/Game/XGear/Materials/M_XGear_Crystal.M_XGear_Crystal"));
	const float HalfW = Skill::WallNodeWM * 50.f, HalfT = Skill::WallThickM * 50.f, HalfH = Skill::WallHeightM * 50.f;
	for (int32 i = 0; i < NodeN; ++i)
	{
		Hp8[i] = 255;
		NodeHP[i] = Skill::WallNodeHP;
		// 壁の長い向き = アクタの Y。厚さ = X
		const FVector Local(0.f, float(i - 2) * Skill::WallNodeWM * 100.f, HalfH);
		UBoxComponent* B = CreateDefaultSubobject<UBoxComponent>(*FString::Printf(TEXT("Node%d"), i));
		B->SetupAttachment(Root);
		B->SetRelativeLocation(Local);
		B->SetBoxExtent(FVector(HalfT, HalfW, HalfH));
		B->SetCollisionObjectType(ECC_WorldStatic);
		B->SetCollisionResponseToAllChannels(ECR_Block);
		B->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 固まるまで当たりなし
		B->SetCanEverAffectNavigation(false);
		Boxes.Add(B);
		UStaticMeshComponent* S = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Slab%d"), i));
		S->SetupAttachment(Root);
		S->SetRelativeLocation(Local);
		if (Cube.Succeeded()) { S->SetStaticMesh(Cube.Object); }
		if (Crystal.Succeeded()) { S->SetMaterial(0, Crystal.Object); }
		S->SetRelativeScale3D(FVector(Skill::WallThickM * 0.9f, Skill::WallNodeWM * 0.96f, 0.02f));
		S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		S->SetCastShadow(false);
		S->SetVisibility(false);
		Slabs.Add(S);
	}
}

void AXGearCCWall::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AXGearCCWall, SolidTime);
	DOREPLIFETIME(AXGearCCWall, EndTime);
	DOREPLIFETIME(AXGearCCWall, Mask);
	DOREPLIFETIME(AXGearCCWall, Hp8);
	DOREPLIFETIME(AXGearCCWall, Team);
}

void AXGearCCWall::ServerInit(int32 InTeam, float InSolidTime, float InEndTime, uint8 InMask)
{
	if (!HasAuthority()) { return; }
	Team = int8(InTeam);
	SolidTime = InSolidTime;
	EndTime = InEndTime;
	Mask = InMask & 31;
}

FVector AXGearCCWall::NodeOffsetCm(int32 i, float YawDeg)
{
	const float Yr = FMath::DegreesToRadians(YawDeg);
	const FVector Right(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f);   // アクタの Y
	return Right * (float(i - 2) * Skill::WallNodeWM * 100.f);
}

bool AXGearCCWall::FindPlace(UWorld* W, const AXGearCCPawn* P, float AimYawDeg, float AimPitchDeg, bool bVertical, FVector& OutCenter, float& OutYawDeg, uint8& OutMask)
{
	OutMask = 0;
	if (!W || !P) { return false; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCWallPlace), false);
	const FVector Here = P->GetActorLocation();
	const FVector Eye = Here + FVector(0.f, 0.f, 30.f);
	const FVector Dir = FRotator(AimPitchDeg, AimYawDeg, 0.f).Vector();
	FVector Aim = Eye + Dir * (Skill::WallRangeMaxM * 100.f);
	FHitResult H;
	{
		// 🔴 照準が機体に乗っていたら、その機体の所（足元の床は下で引く）= 敵の機体の向こうへ飛ばない
		FCollisionObjectQueryParams ObjA;
		ObjA.AddObjectTypesToQuery(ECC_WorldStatic);
		ObjA.AddObjectTypesToQuery(ECC_Pawn);
		FCollisionQueryParams Qa(SCENE_QUERY_STAT(XGearCCWallAim), false, P);
		if (W->LineTraceSingleByObjectType(H, Eye, Eye + Dir * 6000.f, ObjA, Qa)) { Aim = H.ImpactPoint; }
	}
	FVector2D D2(Dir.X, Dir.Y);
	if (!D2.Normalize()) { const FVector F = P->GetActorForwardVector(); D2 = FVector2D(F.X, F.Y).GetSafeNormal(); }
	const float Dist = FMath::Clamp(float(FVector2D(Aim.X - Here.X, Aim.Y - Here.Y).Size()), Skill::WallRangeMinM * 100.f, Skill::WallRangeMaxM * 100.f);
	const FVector2D XY = FVector2D(Here.X, Here.Y) + D2 * Dist;
	// 中心の床
	if (!W->LineTraceSingleByObjectType(H, FVector(XY.X, XY.Y, Here.Z + 600.f), FVector(XY.X, XY.Y, Here.Z - 1500.f), Obj, Q)) { return false; }
	if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }   // 🔴 動く物の上には置けない（docs/89 §13.4-16）
	if (XGearCCExt::BridgeBlocksWall(H.ImpactPoint, Skill::WallHeightM * 100.f)) { return false; }   // 🔴 橋が倒れてくる先には置けない（docs/89 §13.4-16）
	OutCenter = H.ImpactPoint;
	OutYawDeg = FMath::RadiansToDegrees(FMath::Atan2(D2.Y, D2.X)) + (bVertical ? 90.f : 0.f);
	// 節ごとの床（無い節・段の違う節・動く物の上の節は生えない）
	for (int32 i = 0; i < NodeN; ++i)
	{
		const FVector C = OutCenter + NodeOffsetCm(i, OutYawDeg);
		FHitResult Hn;
		if (!W->LineTraceSingleByObjectType(Hn, C + FVector(0.f, 0.f, 400.f), C - FVector(0.f, 0.f, 400.f), Obj, Q)) { continue; }
		if (FMath::Abs(Hn.ImpactPoint.Z - OutCenter.Z) > 150.f) { continue; }
		if (Hn.GetComponent() && Hn.GetComponent()->Mobility == EComponentMobility::Movable) { continue; }
		if (XGearCCExt::BridgeBlocksWall(Hn.ImpactPoint, Skill::WallHeightM * 100.f)) { continue; }   // 橋が倒れてくる先の節は生えない
		OutMask |= uint8(1 << i);
	}
	return OutMask != 0;
}

float AXGearCCWall::DamageNode(const UPrimitiveComponent* Comp, float Amount, int32 FromTeam, bool& bOutBroke)
{
	bOutBroke = false;
	if (!HasAuthority() || Amount <= 0.f || FromTeam == Team) { return 0.f; }   // 味方の弾は止まるが削らない
	for (int32 i = 0; i < NodeN; ++i)
	{
		if (Boxes[i] != Comp || (Mask & (1 << i)) == 0) { continue; }
		const float Dealt = FMath::Min(Amount, NodeHP[i]);
		NodeHP[i] -= Dealt;
		Hp8[i] = uint8(FMath::Clamp(FMath::RoundToInt(NodeHP[i] / Skill::WallNodeHP * 255.f), 0, 255));
		if (NodeHP[i] <= 0.f) { Mask &= ~uint8(1 << i); bOutBroke = true; }
		return Dealt;
	}
	return 0.f;
}

void AXGearCCWall::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UWorld* W = GetWorld();
	if (!W) { return; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const float Now = GS ? GS->Now() : W->GetTimeSeconds();
	// クライアントの自機は、サーバーより先を踏んでいる分だけ早く固める（当たりが出る刻みを両側で揃える）
	float Lead = 0.f;
	if (W->GetNetMode() == NM_Client)
	{
		if (const APlayerController* PC = W->GetFirstPlayerController())
		{
			const AXGearCCPawn* Me = Cast<AXGearCCPawn>(PC->GetPawn());
			if (Me) { Lead = Me->NetLeadSec(); }
		}
	}
	const float GrowFrom = SolidTime - Skill::WallGrowSec;
	if (HasAuthority())
	{
		if (!bMaskDecided && Now >= GrowFrom)
		{
			// 生え始め: 機体と重なる節は生えない（決めて配る = 固まる前に届く）
			bMaskDecided = true;
			const FTransform T = GetActorTransform();
			const float HalfW = Skill::WallNodeWM * 50.f, HalfT = Skill::WallThickM * 50.f;
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
			{
				if (It->bDead || !It->Move) { continue; }
				const FVector L = T.InverseTransformPosition(It->GetActorLocation());
				if (L.Z < -100.f || L.Z > Skill::WallHeightM * 100.f + 100.f) { continue; }
				const float R = It->Move->PushRCm;
				for (int32 i = 0; i < NodeN; ++i)
				{
					const float Yi = float(i - 2) * Skill::WallNodeWM * 100.f;
					if (FMath::Abs(L.X) < HalfT + R && FMath::Abs(L.Y - Yi) < HalfW + R) { Mask &= ~uint8(1 << i); }
				}
			}
		}
		if (Now >= EndTime || (bMaskDecided && Mask == 0))
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁が崩れた（%s）"), GS ? GS->Elapsed() : 0.f, (Now >= EndTime) ? TEXT("時間") : TEXT("節が全部割れた"));
			Destroy();
			return;
		}
	}
	// 🔴 崩れる時刻も、手元の先行分で合わせる（消える知らせを待つと、壁に押し付けていた自機が遅れの分だけ止まったままになる = 形 A で戻し 37.8 cm）
	const bool bSolid = (Now + Lead) >= SolidTime && (Now + Lead) < EndTime;
	const float GrowK = FMath::Clamp((Now - GrowFrom) / FMath::Max(Skill::WallGrowSec, 0.01f), 0.f, 1.f);
	const bool bView = W->GetNetMode() != NM_DedicatedServer;
	if (bView && !bMatInit)
	{
		// 見え: 半透明の発光（CC の見えの器の材）。M_XGear_Crystal は緑がかった石に写った（枚 s4_script6）
		bMatInit = true;
		if (UMaterialInterface* Bm = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/Materials/M_XG_CCViewEmissive.M_XG_CCViewEmissive")))
		{
			for (UStaticMeshComponent* S : Slabs)
			{
				if (UMaterialInstanceDynamic* M = S->CreateAndSetMaterialInstanceDynamicFromMaterial(0, Bm))
				{
					M->SetScalarParameterValue(TEXT("EmissiveMul"), 2.4f);
					M->SetScalarParameterValue(TEXT("OpacityMul"), 0.32f);   // 面は薄く（縁の線 = 見えの器が描く）
					M->SetScalarParameterValue(TEXT("NearFade"), XGearCCCfg::FxLook() >= 2 ? 1.f : 0.f);   // 🔴 段 6 c: 壁の内・すぐ前に居ても画面が白く霞まない（カメラの 0.8〜4 m で薄れる）
				}
			}
		}
	}
	for (int32 i = 0; i < NodeN; ++i)
	{
		const bool bAlive = (Mask & (1 << i)) != 0;
		const int32 Want = (bAlive && bSolid) ? 1 : 0;
		if (SolidState[i] != Want)
		{
			SolidState[i] = Want;
			Boxes[i]->SetCollisionEnabled(Want ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		}
		if (bView)
		{
			// 見え: 前触れの間 = 床の薄い板（線）/ 生える 0.6 秒 = 下から伸びる / 割れた節は消す
			Slabs[i]->SetVisibility(bAlive);
			const float Hk = FMath::Max(0.02f, GrowK);
			Slabs[i]->SetRelativeScale3D(FVector(Skill::WallThickM * 0.9f, Skill::WallNodeWM * 0.96f, Skill::WallHeightM * Hk));
			Slabs[i]->SetRelativeLocation(FVector(0.f, float(i - 2) * Skill::WallNodeWM * 100.f, Skill::WallHeightM * 50.f * Hk));
		}
	}
}
