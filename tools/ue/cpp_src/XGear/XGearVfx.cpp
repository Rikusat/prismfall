#include "XGearVfx.h"

#include "Camera/PlayerCameraManager.h"   // v50 オーラ LOD
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"   // v50 オーラ殻
#include "GameFramework/PlayerController.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearGameMode.h"
#include "XGearPawn.h"   // v50.1: オーラ格の顕現（evo3/賞金首）
#include "XGearTuning.h"

using namespace XGearTuning;

// 07_build_field.py が作る GlowColor パラメータ付きエミッシブ材（無ければ Vfx 全体を静かに無効化）
static const TCHAR* GlowMatPath = TEXT("/Game/XGear/Materials/M_XG_Glow.M_XG_Glow");

UMaterialInstanceDynamic* XGearMakeGlowMid(UObject* Outer, const FLinearColor& Color, float GlowK)
{
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, GlowMatPath);
	if (!Base)
	{
		return nullptr;   // VSlice/V0 等・07 未実行マップ: 呼び出し側は無効化して挙動不変を保つ
	}
	UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Base, Outer);
	Mid->SetVectorParameterValue(TEXT("GlowColor"), Color * GlowK);
	return Mid;
}

// ---------------------------------------------------------------- AXGearShardBurst
AXGearShardBurst::AXGearShardBurst()
{
	PrimaryActorTick.bCanEverTick = true;

	Shards = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Shards"));
	SetRootComponent(Shards);
	Shards->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shards->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cone(TEXT("/Engine/BasicShapes/Cone.Cone"));
	if (Cone.Succeeded())
	{
		Shards->SetStaticMesh(Cone.Object);   // 円錐 = 角ばった結晶片の最小近似（docs/21 §3e）
	}

	Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flash"));
	Flash->SetupAttachment(Shards);
	Flash->SetCastShadows(false);
	Flash->SetAttenuationRadius(14.f * M2CM);
}

bool AXGearShardBurst::SpawnBurst(UWorld* World, const FVector& Loc, const FLinearColor& Color,
                                  float ScaleMul, const FVector* ConeDir, float ConeHalfDeg,
                                  float CountMul)
{
	if (!World || !AXGearGameMode::VisualV8Enabled(World))
	{
		return false;
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearShardBurst* B = World->SpawnActor<AXGearShardBurst>(
		AXGearShardBurst::StaticClass(), Loc + FVector(0, 0, 60.f), FRotator::ZeroRotator, SP);
	if (!B)
	{
		return false;
	}
	B->Init(Color, ScaleMul, ConeDir, ConeHalfDeg, CountMul);
	return true;
}

void AXGearShardBurst::Init(const FLinearColor& Color, float ScaleMul, const FVector* ConeDir,
                            float ConeHalfDeg, float CountMul)
{
	// 🔴 v39 §0c 不具合42（マズル 2 度目）: 旧 `Max(0.3, ScaleMul)` が **下限 0.3 にクランプ**していた —
	//   マズルを 0.18→0.06 に下げた報告は**この床で無効化**（値はログに出るのに画は変わらない = silent clamp）。
	//   床を 0.05 へ下げ、**Flash 点光の強度も ScaleK に比例**させる（小さい破片ほど閃も小さい）。
	//   0.3 以上の呼び出し（撃破・執行）は従来どおり（比例係数は 0.4 で頭打ち = 実質不変）。
	ScaleK = FMath::Max(0.05f, ScaleMul);
	FlashK = FMath::Clamp(ScaleK / 0.4f, 0.12f, 1.f);   // 小破片 = 閃も小さく（Tick でも使う）
	Mid = XGearMakeGlowMid(this, Color, VIS_ShardGlowK);
	if (!Mid)
	{
		// マテリアル不在 = 破片は出さないがコア閃だけは点光源で成立させる（[B3] 証明ログは呼び出し側）
		Flash->SetLightColor(Color.ToFColor(true));
		Flash->SetIntensity(VIS_ShardFlashLm * FlashK);
		SetLifeSpan(VIS_ShardLifeSec);
		return;
	}
	Shards->SetMaterial(0, Mid);
	Flash->SetLightColor(Color.ToFColor(true));
	Flash->SetIntensity(VIS_ShardFlashLm * FlashK);

	FRandomStream Rng(GetUniqueID());   // Date/乱数シードは actor 由来（再現に十分・外部時刻に依存しない）
	const int32 NShard = FMath::Clamp(FMath::RoundToInt(VIS_ShardCount * CountMul), 3, 48);
	for (int32 i = 0; i < NShard; ++i)
	{
		// 放射方向: 既定 = 全球のやや上向き寄り（雲が視界に残る = 滞留感）
		// v43 §6c: ConeDir 指定時 = **衝突法線方向の円錐**（「ぶつかった」の向きが読める火花）
		FVector Dir = Rng.GetUnitVector();
		if (ConeDir && !ConeDir->IsNearlyZero())
		{
			Dir = Rng.VRandCone(ConeDir->GetSafeNormal(), FMath::DegreesToRadians(ConeHalfDeg));
		}
		Dir.Z = FMath::Abs(Dir.Z) * 0.8f + 0.2f;
		Dir.Normalize();
		const float Speed = VIS_ShardSpeedMps * Rng.FRandRange(0.35f, 1.0f) * M2CM;
		Vel.Add(Dir * Speed);
		SpinRate.Add(FRotator(Rng.FRandRange(-360, 360), Rng.FRandRange(-360, 360),
		                      Rng.FRandRange(-360, 360)));
		const float S = Rng.FRandRange(0.06f, 0.22f) * ScaleK;
		BaseScale.Add(S);
		FTransform T(FRotator(Rng.FRandRange(0, 360), Rng.FRandRange(0, 360), 0),
		             FVector(Rng.FRandRange(-40, 40), Rng.FRandRange(-40, 40), Rng.FRandRange(0, 60)),
		             FVector(S, S, S * 2.2f));   // 縦長円錐 = シャード感
		Shards->AddInstance(T);
	}
}

void AXGearShardBurst::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	LifeT += DeltaSeconds;
	const float Frac = FMath::Clamp(LifeT / VIS_ShardLifeSec, 0.f, 1.f);

	// コア閃 = 0.15s で急減衰 → 残照へ（v39 §0c: FlashK で小破片ほど閃を小さく = マズル抑制）
	Flash->SetIntensity(FlashK * (VIS_ShardFlashLm * FMath::Exp(-LifeT / 0.15f)
	                              + VIS_ShardFlashLm * 0.04f * (1.f - Frac)));

	const float Drag = FMath::Clamp(VIS_ShardDrag * DeltaSeconds, 0.f, 1.f);
	for (int32 i = 0; i < Vel.Num(); ++i)
	{
		FTransform T;
		if (!Shards->GetInstanceTransform(i, T, false))
		{
			continue;
		}
		Vel[i] *= (1.f - Drag);
		Vel[i].Z -= VIS_ShardGravityMps2 * M2CM * DeltaSeconds;
		T.SetLocation(T.GetLocation() + Vel[i] * DeltaSeconds);
		T.SetRotation((T.Rotator() + SpinRate[i] * DeltaSeconds).Quaternion());
		const float S = BaseScale[i] * (1.f - Frac * Frac);   // 終盤で縮んで消える
		T.SetScale3D(FVector(S, S, S * 2.2f));
		Shards->UpdateInstanceTransform(i, T, false, /*bMarkRenderStateDirty=*/i == Vel.Num() - 1);
	}
	if (LifeT >= VIS_ShardLifeSec)
	{
		Destroy();
	}
}

// （v9.2: AXGearGroundDots 撤去 — 機体ライト方針へ転換 = docs/16）

// ---------------------------------------------------------------- UXGearTrailComponent
// 🔴 v50: 軌跡/オーラの段階トグル（正典 = タスク v50 / 参考 = assets/reference/shaders/traffic_ref.glsl）
static int32 GXGearTrailFx = 1;
static FAutoConsoleVariableRef CVarXGearTrailFx(
	TEXT("xgear.TrailFx"), GXGearTrailFx,
	TEXT("v50: 1=Traffic 軌跡（新既定）/ 0=無軌跡（旧単線軌跡は削除済み）"), ECVF_Cheat);
static int32 GXGearAuraFx = 1;
static FAutoConsoleVariableRef CVarXGearAuraFx(
	TEXT("xgear.AuraFx"), GXGearAuraFx,
	TEXT("v50.1: 機体オーラ 0=OFF / 1=薄い纏い（**既定 = Ric 裁定「稼働の演出」**）/ 2=濃い顕現。"
	     "evo3/賞金首は自動で 2 へ（格の顕現）"), ECVF_Cheat);
int32 XGearAuraFxLevel() { return GXGearAuraFx; }

UXGearTrailComponent::UXGearTrailComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UXGearTrailComponent::BeginPlay()
{
	Super::BeginPlay();
	if (!AXGearGameMode::VisualV8Enabled(GetWorld()))
	{
		SetComponentTickEnabled(false);
		return;
	}
	// 🔴 v50: 旧単線軌跡（M_XG_Glow 幅フェード）は**削除**（Ric 指示）。新 = Traffic 移植材。
	//   材が無いマップ（VSlice/V0・content 未ビルド）では軌跡なしで静かに無効（旧挙動へは戻らない）
	UMaterialInterface* TrafficMat = LoadObject<UMaterialInterface>(
		nullptr, TEXT("/Game/XGear/Materials/M_XG_Traffic.M_XG_Traffic"));
	if (!TrafficMat)
	{
		SetComponentTickEnabled(false);
		UE_LOG(LogTemp, Log, TEXT("[VIS] v50 軌跡: M_XG_Traffic 不在 → 無軌跡（07_build_field を実行）"));
		return;
	}
	Mid = UMaterialInstanceDynamic::Create(TrafficMat, this);
	Mid->SetScalarParameterValue(TEXT("ScrollK"), V50::TrailScrollK);
	Mid->SetScalarParameterValue(TEXT("DashSpd"), V50::TrailDashSpd);
	Mid->SetScalarParameterValue(TEXT("LifeSec"), V50::TrailLifeSec);
	Ribbon = NewObject<UInstancedStaticMeshComponent>(GetOwner(), TEXT("TrailRibbon"));
	Ribbon->NumCustomDataFloats = 3;   // [0]=経路距離[m] / [1]=発生時刻 / [2]=セグメント長[m]
	Ribbon->RegisterComponent();
	Ribbon->SetUsingAbsoluteLocation(true);   // 軌跡はワールドに置き去りにする
	Ribbon->SetUsingAbsoluteRotation(true);
	Ribbon->SetWorldLocation(FVector::ZeroVector);
	Ribbon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ribbon->SetCastShadow(false);
	if (UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
	{
		Ribbon->SetStaticMesh(Cube);
	}
	Ribbon->SetMaterial(0, Mid);
	LastP = GetOwner()->GetActorLocation();
	bReady = true;
}

void UXGearTrailComponent::SetTrailColor(const FLinearColor& Color)
{
	if (Mid)
	{
		// v50: 参考の赤 (1,.2,.2) は tint に置換（光の言語 = 陣営色維持）。暖白側は材内 (1,1,.9)
		Mid->SetVectorParameterValue(TEXT("TrailTint"), Color);
	}
}

void UXGearTrailComponent::SetTrailHidden(bool bHidden)
{
	if (Ribbon && Ribbon->bHiddenInGame != bHidden)
	{
		Ribbon->SetHiddenInGame(bHidden);
		if (bHidden)
		{
			ResetTrail();   // 復帰時に消灯前の軌跡が跨いで残らないようにする
		}
	}
}

void UXGearTrailComponent::ResetTrail()
{
	// v9.2: テレポート/リスポーン/降下開始時に呼ぶ — 既存セグメントを即時失効させ、基準点を現在地へ
	if (!bReady)
	{
		return;
	}
	const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	for (double& T : BornAt)
	{
		T = Now - V50::TrailLifeSec;   // 材の fade=0（不可視）扱いへ
	}
	LastP = GetOwner()->GetActorLocation();
	AccT = 0.f;
}

void UXGearTrailComponent::TickComponent(float DeltaTime, ELevelTick TickType,
                                         FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!bReady)
	{
		return;
	}
	// v50: TrailFx 0 = 無軌跡（トグルで即時消灯・復帰）
	if (GXGearTrailFx == 0)
	{
		if (Ribbon && !Ribbon->bHiddenInGame)
		{
			Ribbon->SetHiddenInGame(true);
		}
		return;
	}
	if (Ribbon && Ribbon->bHiddenInGame && GXGearTrailFx != 0)
	{
		Ribbon->SetHiddenInGame(false);
	}
	const double Now = GetWorld()->GetTimeSeconds();
	// v50: 旧「幅を縮める」毎 Tick 更新は**削除** — 加齢フェードは材（LifeSec）が担う。
	//   期限切れインスタンスは fade=0 で不可視のままリングで再利用される（CPU コスト = 発生時のみ）

	AccT += DeltaTime;
	if (AccT < V50::TrailSegSec)
	{
		return;
	}
	AccT = 0.f;
	// 🔴 v50.1（Ric 指示）: 発生点 = 機体**後部**（バウンズ後端 + 0.2m・低め）。
	//   ソケット非依存 = 実バウンズから算出（三球編隊と同流儀）→ 全 7 機の寸法差に頑健
	FVector BOrg, BExt;
	GetOwner()->GetActorBounds(false, BOrg, BExt);
	const FVector Fw2 = GetOwner()->GetActorForwardVector().GetSafeNormal2D();
	const float RearCm = FMath::Max(BExt.X, BExt.Y) + 20.f;
	const FVector P = GetOwner()->GetActorLocation() - Fw2 * RearCm;
	const FVector D = P - LastP;
	// v9.2: 縦移動が目立つ区間（スポーン降下・段差落下・テレポート痕）はセグメントを張らない —
	// 落下しながら前進すると高度違いのセグメントが積まれ「機体上の垂直光柱」に見えた（実測）。
	// 閾値 = 縦が横の 0.6 倍超（約 31° 超の落下）または微小ジッタ超の縦のみ移動。
	// 通常走行の坂（実装傾斜 ≤8° = 縦 0.14 倍）は影響しない
	if (FMath::Abs(D.Z) > FMath::Max(D.Size2D() * 0.6f, 25.f))
	{
		LastP = P;
		return;
	}
	if (D.Size2D() / M2CM < VIS_TrailMinSpeedMps * VIS_TrailSegSec)
	{
		LastP = P;
		return;   // 低速では引かない（動画: 停止機体に軌跡はない）
	}
	const FVector Mid2 = (P + LastP) * 0.5f;
	const float Len = D.Size2D() / M2CM;
	FTransform T(FRotator(0.f, D.Rotation().Yaw, 0.f),
	             FVector(Mid2.X, Mid2.Y, P.Z - 0.35f * 0.5f * M2CM + VIS_TrailZOffsetM * M2CM),
	             FVector(Len * 1.35f, V50::TrailWidthM, 0.02f));   // v50: 重なり拡大 = 旋回/斜面のスラット割れ抑制
	int32 Idx;
	if (BornAt.Num() < V50::TrailMax)
	{
		Idx = Ribbon->AddInstance(T, true);
		BornAt.Add(Now);
	}
	else
	{
		Idx = Head;
		Ribbon->UpdateInstanceTransform(Head, T, true, true);
		BornAt[Head] = Now;
		Head = (Head + 1) % V50::TrailMax;
	}
	// v50: U 連続性 = 経路距離を材へ（[0]=セグメント始点の距離 / [1]=誕生 / [2]=長さ）
	Ribbon->SetCustomDataValue(Idx, 0, PathDistM, false);
	Ribbon->SetCustomDataValue(Idx, 1, float(Now), false);
	Ribbon->SetCustomDataValue(Idx, 2, Len, true);
	PathDistM += Len;
	LastP = P;
}


// ============================ v50 機体オーラ（Coronal 殻）============================
UXGearAuraComponent::UXGearAuraComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UXGearAuraComponent::BeginPlay()
{
	Super::BeginPlay();
	if (!AXGearGameMode::VisualV8Enabled(GetWorld()))
	{
		SetComponentTickEnabled(false);
		return;
	}
	UMaterialInterface* AuraMat = LoadObject<UMaterialInterface>(
		nullptr, TEXT("/Game/XGear/Materials/M_XG_Aura.M_XG_Aura"));
	UStaticMesh* SphereMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (!AuraMat || !SphereMesh || !GetOwner() || !GetOwner()->GetRootComponent())
	{
		SetComponentTickEnabled(false);
		return;
	}
	Mid = UMaterialInstanceDynamic::Create(AuraMat, this);
	// v50.2（Ric 差し戻し「球型・視界の邪魔」）: 球殻レイマーチ廃止 → **薄い回転帯**。
	//   メッシュは扁平スフィア（材の緯度帯マスクで極が消える = どの角度でもドームとして読めない）。
	//   寸法は初回 Tick で実バウンズ × V50::BandRadiusK / BandHeightK（機体密着・evo 追従）
	Shell = NewObject<UStaticMeshComponent>(GetOwner(), TEXT("AuraShell"));
	Shell->SetupAttachment(GetOwner()->GetRootComponent());
	Shell->RegisterComponent();
	Shell->SetStaticMesh(SphereMesh);
	Shell->SetRelativeScale3D(FVector(0.01f));   // 初回 Tick で実寸へ
	Shell->SetMaterial(0, Mid);
	Shell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shell->SetCastShadow(false);
	Shell->SetHiddenInGame(true);
	bReady = true;
}

void UXGearAuraComponent::SetAuraTint(const FLinearColor& Color)
{
	if (Mid)
	{
		Mid->SetVectorParameterValue(TEXT("AuraTint"), Color);
	}
}

void UXGearAuraComponent::SetAuraHidden(bool bHidden)
{
	bExternHidden = bHidden;   // 消灯（stealth）= オーラも消える（Tick が反映）
}

void UXGearAuraComponent::TickComponent(float DeltaTime, ELevelTick TickType,
                                        FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!bReady || !Shell)
	{
		return;
	}
	int32 Lv = XGearAuraFxLevel();
	if (Lv > 0)
	{
		if (const AXGearPawn* GP = Cast<AXGearPawn>(GetOwner()))
		{
			if (GP->EvoStage >= 3 || GP->bBounty)
			{
				Lv = 2;   // v50.1: 格の顕現（evo3 / 賞金首 = 濃い纏い・Ric 採用案）
			}
		}
	}
	const bool bWantHidden = (Lv <= 0) || bExternHidden;
	if (Shell->bHiddenInGame != bWantHidden)
	{
		Shell->SetHiddenInGame(bWantHidden);
	}
	if (bWantHidden)
	{
		return;
	}
	// v50.2: 帯寸法 = 実バウンズ追従（1s 毎・evo スケールに頑健）。胴回りのみの薄帯
	SizeT -= DeltaTime;
	if (SizeT <= 0.f)
	{
		SizeT = 1.f;
		// 🔴 v50.2 是正: GetActorBounds は**シェル自身を含み**指数暴走した（r 168m→9734m =
		//   [AURA] 機械判定の初仕事）。基準は機体 API = SweepRadiusM（刃先半径 = ウィスプの
		//   発生源としても意味的に正しい・evo スケール追従）
		float RM = 90.f, HalfH = 30.f;
		if (const AXGearPawn* SzP = Cast<AXGearPawn>(GetOwner()))
		{
			RM = SzP->SweepRadiusM() * M2CM * V50::BandRadiusK;
			HalfH = FMath::Max(18.f, SzP->SweepRadiusM() * M2CM * V50::BandHeightK * 0.5f);
		}
		Shell->SetRelativeScale3D(FVector(RM / 50.f, RM / 50.f, HalfH / 50.f));
		Mid->SetScalarParameterValue(TEXT("AuraR"), RM);
	}
	// Lv パラメータ（1 = 薄い纏い / 2 = 濃く速く）+ 回転方向 = スピン方向
	if (Lv != CurLv)
	{
		CurLv = Lv;
		Mid->SetScalarParameterValue(TEXT("Gain"), (Lv >= 2) ? V50::BandGain2 : V50::BandGain1);
		Mid->SetScalarParameterValue(TEXT("Dens"), (Lv >= 2) ? 0.85f : 0.55f);
	}
	if (const AXGearPawn* SpinP = Cast<AXGearPawn>(GetOwner()))
	{
		const float Want = V50::BandFlowSpd * ((Lv >= 2) ? 1.6f : 1.f) * float(SpinP->SpinDir);
		if (Want != CurFlow)
		{
			CurFlow = Want;
			Mid->SetScalarParameterValue(TEXT("FlowSpd"), Want);
		}
	}
	// v50.2 視界保護の機械判定（自機のみ・10s 毎）: チェイスカム構図での画面占有率 ≤ CFG
	const APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (OwnerPawn && OwnerPawn->IsPlayerControlled())
	{
		CoverT -= DeltaTime;
		if (CoverT <= 0.f)
		{
			CoverT = 10.f;
			if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
			{
				if (PC->PlayerCameraManager)
				{
					const float DistCm = FVector::Dist(
						PC->PlayerCameraManager->GetCameraLocation(),
						GetOwner()->GetActorLocation());
					const float HalfFovRad = FMath::DegreesToRadians(
						PC->PlayerCameraManager->GetFOVAngle() * 0.5f);
					const FVector Sc = Shell->GetRelativeScale3D() * 50.f;   // [cm] 実半径
					const float WFrac = FMath::Min(1.f, Sc.X / FMath::Max(1.f, DistCm * FMath::Tan(HalfFovRad)));
					const float AspectV = 9.f / 16.f;
					const float HFrac = FMath::Min(1.f, Sc.Z / FMath::Max(1.f, DistCm * FMath::Tan(HalfFovRad) * AspectV));
					const float Cover = WFrac * HFrac;
					UE_LOG(LogTemp, Log,
					       TEXT("[AURA] 画面占有 %.1f%%（帯 r=%.2fm h=%.2fm / dist %.1fm / 上限 %.0f%%）%s"),
					       Cover * 100.f, Sc.X / M2CM, Sc.Z / M2CM, DistCm / M2CM,
					       V50::BandCoverMax * 100.f,
					       Cover <= V50::BandCoverMax ? TEXT("✅") : TEXT("🔴 視界保護 CFG 超過"));
				}
			}
		}
	}
}

// v47 §3a: ショーケース枠（12 エッジ）。桟 = Cube を細く伸ばす。太さ 2cm 級 = 「ガラスの縁」。
void XGearBuildShowcaseFrame(AActor* Owner, USceneComponent* Parent, float SpanM,
                             const FLinearColor& EdgeColor, float EdgeGlow,
                             TArray<TObjectPtr<UStaticMeshComponent>>& OutBars)
{
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (!Cube || !Owner || !Parent)
	{
		return;
	}
	UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(Owner, EdgeColor, EdgeGlow);
	const float H = SpanM * 0.5f * 100.f;   // half [cm]
	const float Th = 0.022f;                // 桟の太さ [m]
	struct FBar { FVector Pos; FVector Scale; };
	TArray<FBar> Bars;
	// Z 方向 4 本 / X 方向 4 本 / Y 方向 4 本
	for (int32 sx = -1; sx <= 1; sx += 2)
	{
		for (int32 sy = -1; sy <= 1; sy += 2)
		{
			Bars.Add({FVector(sx * H, sy * H, 0.f), FVector(Th, Th, SpanM)});
		}
	}
	for (int32 sy = -1; sy <= 1; sy += 2)
	{
		for (int32 sz = -1; sz <= 1; sz += 2)
		{
			Bars.Add({FVector(0.f, sy * H, sz * H), FVector(SpanM, Th, Th)});
		}
	}
	for (int32 sx = -1; sx <= 1; sx += 2)
	{
		for (int32 sz = -1; sz <= 1; sz += 2)
		{
			Bars.Add({FVector(sx * H, 0.f, sz * H), FVector(Th, SpanM, Th)});
		}
	}
	for (int32 i = 0; i < Bars.Num(); ++i)
	{
		UStaticMeshComponent* B = NewObject<UStaticMeshComponent>(
			Owner, *FString::Printf(TEXT("CaseEdge%d_%s"), i, *Parent->GetName()));
		B->SetupAttachment(Parent);
		B->RegisterComponent();
		B->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		B->SetCastShadow(false);
		B->SetUsingAbsoluteScale(true);
		B->SetStaticMesh(Cube);
		B->SetRelativeLocation(Bars[i].Pos);
		B->SetWorldScale3D(Bars[i].Scale);
		if (Mid) { B->SetMaterial(0, Mid); }
		OutBars.Add(B);
	}
}
