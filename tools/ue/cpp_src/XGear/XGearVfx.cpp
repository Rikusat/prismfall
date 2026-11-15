#include "XGearVfx.h"
#include "XGearGTProbe.h"

#include "Camera/PlayerCameraManager.h"   // v50 オーラ LOD
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"   // v52 URO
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
#include "XGearPerf.h"   // v53: XGearV53() 一括ロールバックゲート
#include "XGearTuning.h"

using namespace XGearTuning;

// 07_build_field.py が作る GlowColor パラメータ付きエミッシブ材（無ければ Vfx 全体を静かに無効化）
static const TCHAR* GlowMatPath = TEXT("/Game/XGear/Materials/M_XG_Glow.M_XG_Glow");
// 🔴 v53 §4a: 火花の温度遷移材（10_build_f2.py が作る）。不在なら旧 M_XG_Glow へ静かに落ちる
//   = 「材が無いマップでは挙動不変」という本作の既存規律をそのまま踏襲する。
static const TCHAR* SparkMatPath = TEXT("/Game/XGear/Materials/M_XG_Spark.M_XG_Spark");
// 🔴 v62-8 §1: 内側から滲む発光の材（10_build_f2.py が作る）。不在なら呼び出し側が静かに無効化。
static const TCHAR* BleedMatPath = TEXT("/Game/XGear/Materials/M_XG_Bleed.M_XG_Bleed");

// v53 §4c: 火花の粒数の一括スケール（見えと fps のトレードを **1 コマンド**で渡す）。
//   火花は「演出を足す」側なので、fps を食う。どこまで食ってよいかは Ric の裁定であり、
//   CC が勝手に決める値ではない。既定 1.0 = 設計どおり / 0.5 = 半分 / 0 = 粒なし（閃光のみ）。
static float GXGearSparkQuality = 1.f;
static FAutoConsoleVariableRef CVarXGearSparkQuality(
	TEXT("xgear.SparkQuality"), GXGearSparkQuality,
	TEXT("v53 §4: 火花の粒数スケール（1=設計どおり / 0.5=半分 / 0=粒なし）。見えと fps のトレード"),
	ECVF_Cheat);

// v53 §4c: 同時多発の上限。**silent cap は silent pass と同じ罪**なので必ず数えて最後に出す。
static int32 GLiveBursts = 0;
static int32 GBurstHalved = 0;   // 粒数を半減した回数
static int32 GBurstDropped = 0;  // 上限で発火しなかった回数
static int32 GBurstTotal = 0;

// 🔴 v53 §2: 材とメッシュの**参照を持ち続ける**。
//   `LoadObject` は「読み込み済みなら探すだけ」だが、**GC に落とされたら本当に読み直す**。
//   火花は 6 分で 474 回発火する（[VFX] 実測）。その全部が毎回パス解決を通り、
//   運悪く GC 後の 1 回目に当たると**戦闘の最中に同期ロード**が入る
//   — これは機体メッシュの 400ms ヒッチ（[PERFFLOOR] #1/#4）と**同じ型の欠陥**である。
//   AddToRoot で常駐させ、以後はポインタ 1 本で済ませる。見た目は一切変わらない。
static UMaterialInterface* XGearPinMat(const TCHAR* Path, UMaterialInterface*& Slot)
{
	if (!Slot)
	{
		Slot = LoadObject<UMaterialInterface>(nullptr, Path);
		if (Slot)
		{
			Slot->AddToRoot();
		}
	}
	return Slot;
}

UMaterialInstanceDynamic* XGearMakeGlowMid(UObject* Outer, const FLinearColor& Color, float GlowK)
{
	static UMaterialInterface* GlowBase = nullptr;
	UMaterialInterface* Base = XGearPinMat(GlowMatPath, GlowBase);
	if (!Base)
	{
		return nullptr;   // VSlice/V0 等・07 未実行マップ: 呼び出し側は無効化して挙動不変を保つ
	}
	UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Base, Outer);
	Mid->SetVectorParameterValue(TEXT("GlowColor"), Color * GlowK);
	return Mid;
}

// 🔴 v62-8 §1（docs/13 §25）: 足元の円盤を退役させ、存在感を**体積と階調**へ移す。
//   SpanCm = 個体の差し渡し[cm]（材の高さ階調の正規化に使う = 級が変わっても階調の形が崩れない）。
UMaterialInstanceDynamic* XGearMakeBleedMid(UObject* Outer, const FLinearColor& Color,
                                            float SpanCm, float Gain)
{
	static UMaterialInterface* BleedBase = nullptr;
	UMaterialInterface* Base = XGearPinMat(BleedMatPath, BleedBase);
	if (!Base)
	{
		return nullptr;   // 材未生成のマップ（VSlice/V0 等）= 挙動不変
	}
	UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Base, Outer);
	Mid->SetVectorParameterValue(TEXT("GlowColor"), Color);
	Mid->SetScalarParameterValue(TEXT("SpanCm"), FMath::Max(1.f, SpanCm));
	Mid->SetScalarParameterValue(TEXT("Gain"), Gain);
	Mid->SetScalarParameterValue(TEXT("RimK"), V62P::BigPeBleedRimK);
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
	// v53 §4a: 粒ごとの [0]=誕生 [1]=寿命 [2]=種 [3]=種別 を材へ渡す（冷却は GPU が担う =
	//   同時多発しても CPU 側の色更新が増えない）。**AddInstance の前**に決めておく必要がある。
	Shards->NumCustomDataFloats = 4;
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

int32 AXGearShardBurst::LiveBursts()
{
	return GLiveBursts;
}

void AXGearShardBurst::LogVfxVerification()
{
	static bool bLogged = false;   // スモーク終端と EndPlay の両方から呼ばれる（二重印字を防ぐ）
	if (bLogged)
	{
		return;
	}
	bLogged = true;
	// 🔴 上限が効いたことを**必ず出す**。「黙って甘くなる」の裏返しで「黙って削る」も同じ罪
	//   （Ric が「火花が出ない」と感じたとき、原因が上限かどうかをログで即断できるようにする）。
	UE_LOG(LogTemp, Warning,
	       TEXT("[VFX] v53 火花の上限: 要求 %d 回 / 半減 %d 回（soft %d）/ 不発 %d 回（hard %d）"
	            " / 粒数スケール %.2f（xgear.SparkQuality）— 0/0 なら上限に一度も触れていない"),
	       GBurstTotal, GBurstHalved, V53::BurstSoftMax, GBurstDropped, V53::BurstHardMax,
	       GXGearSparkQuality);
}

void AXGearShardBurst::EndPlay(const EEndPlayReason::Type R)
{
	--GLiveBursts;
	Super::EndPlay(R);
}

bool AXGearShardBurst::SpawnBurst(UWorld* World, const FVector& Loc, const FLinearColor& Color,
                                  float ScaleMul, const FVector* ConeDir, float ConeHalfDeg,
                                  float CountMul, EXGearSparkKind Kind)
{
	if (!World || !AXGearGameMode::VisualV8Enabled(World))
	{
		return false;
	}
	++GBurstTotal;
	// ---- v53 §4c: 同時多発の上限（段階的に落とす。いきなり切ると「消えた」と読める）--------
	if (XGearV53())
	{
		if (GLiveBursts >= V53::BurstHardMax)
		{
			++GBurstDropped;
			return false;
		}
		if (GLiveBursts >= V53::BurstSoftMax)
		{
			++GBurstHalved;
			CountMul *= 0.5f;
		}
		CountMul *= FMath::Clamp(GXGearSparkQuality, 0.f, 2.f);
		if (CountMul <= 0.f)
		{
			return false;   // xgear.SparkQuality 0 = 粒を出さない（閃光も含めて発火しない）
		}
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearShardBurst* B = World->SpawnActor<AXGearShardBurst>(
		AXGearShardBurst::StaticClass(), Loc + FVector(0, 0, 60.f), FRotator::ZeroRotator, SP);
	if (!B)
	{
		return false;
	}
	++GLiveBursts;
	B->Init(Color, ScaleMul, ConeDir, ConeHalfDeg, CountMul, Kind);
	return true;
}

void AXGearShardBurst::Init(const FLinearColor& Color, float ScaleMul, const FVector* ConeDir,
                            float ConeHalfDeg, float CountMul, EXGearSparkKind Kind)
{
	// 🔴 v39 §0c 不具合42（マズル 2 度目）: 旧 `Max(0.3, ScaleMul)` が **下限 0.3 にクランプ**していた —
	//   マズルを 0.18→0.06 に下げた報告は**この床で無効化**（値はログに出るのに画は変わらない = silent clamp）。
	//   床を 0.05 へ下げ、**Flash 点光の強度も ScaleK に比例**させる（小さい破片ほど閃も小さい）。
	//   0.3 以上の呼び出し（撃破・執行）は従来どおり（比例係数は 0.4 で頭打ち = 実質不変）。
	ScaleK = FMath::Max(0.05f, ScaleMul);
	FlashK = FMath::Clamp(ScaleK / 0.4f, 0.12f, 1.f);   // 小破片 = 閃も小さく（Tick でも使う）
	ShardLifeSec = VIS_ShardLifeSec;

	// ---- v53 §4a: 温度遷移材があれば新経路。無ければ v52 と**完全に同一**の旧経路 ----------
	static UMaterialInterface* SparkBaseCached = nullptr;
	UMaterialInterface* SparkBase = XGearV53() ? XGearPinMat(SparkMatPath, SparkBaseCached) : nullptr;
	bV53 = (SparkBase != nullptr);
	if (bV53)
	{
		Mid = UMaterialInstanceDynamic::Create(SparkBase, this);
		// 自機色は**芯にわずかに**。熱の色が主 = docs/52 §4a（TintK は材の既定 0.18）
		Mid->SetVectorParameterValue(TEXT("SparkTint"), Color);
		Mid->SetScalarParameterValue(TEXT("TintK"), V53::SparkTintK);
		Mid->SetScalarParameterValue(TEXT("Gain"), V53::SparkGain);
	}
	else
	{
		Mid = XGearMakeGlowMid(this, Color, VIS_ShardGlowK);
	}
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
	if (bV53)
	{
		// §2: 火花は可読性を担わない小物 → 描画距離に上限（判定は元より無い = R-3 に無影響）
		Shards->SetCullDistance(V53::CullSmallM * M2CM);
	}

	// ---- 衝突の質で散り方を変える（§4a）------------------------------------------------
	float SpeedK = 1.f, LongK = 1.f, HalfDeg = ConeHalfDeg;
	float ZLift = 0.8f, ZBias = 0.2f;   // 既定 = やや上向き（雲が視界に残る）
	if (bV53)
	{
		switch (Kind)
		{
		case EXGearSparkKind::Impact:   // 正面衝突 = 前方への大きな飛散
			HalfDeg *= V53::ImpactConeK;
			SpeedK = V53::ImpactSpeedK;
			CountMul *= V53::ImpactCountK;
			ZLift = 0.45f; ZBias = 0.10f;   // 上へ逃がさず「前へ」飛ばす
			break;
		case EXGearSparkKind::Graze:
			// 擦過 = **接触線に沿った細く長い火花**。呼び出し側は「こすった向き」を ConeDir に渡す
			// （面法線ではない）。細い円錐 + 粒の伸長で「線」に見える。上へは逃がさない。
			HalfDeg = V53::GrazeFanDeg;
			SpeedK = V53::GrazeSpeedK;
			LongK = V53::GrazeLongK;
			ShardLongK = LongK;
			ZLift = 0.25f; ZBias = 0.05f;
			break;
		case EXGearSparkKind::Membrane:   // 膜片（バルーン）= 熱くない。傘色のまま散る
			SpeedK = 0.85f;
			ShardLifeSec = 1.1f;
			break;
		case EXGearSparkKind::Stone:    // 石片 = 重く・遅く・跳ねる
			SpeedK = 0.75f;
			break;
		case EXGearSparkKind::Arc:      // 電弧 = 短寿命・小さい
			ShardLifeSec = 0.45f;
			SpeedK = 0.55f;
			break;
		default:
			break;
		}
	}
	const float KindF = (Kind == EXGearSparkKind::Stone)    ? 1.f
	                  : (Kind == EXGearSparkKind::Arc)      ? 3.f
	                  : (Kind == EXGearSparkKind::Membrane) ? 4.f : 0.f;

	FRandomStream Rng(GetUniqueID());   // Date/乱数シードは actor 由来（再現に十分・外部時刻に依存しない）
	const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	const FVector Axis = (ConeDir && !ConeDir->IsNearlyZero())
		? ConeDir->GetSafeNormal() : FVector::UpVector;
	// 擦過は「接触線」に沿う = 法線に直交する 2 軸の張る面へ散らす
	FVector Tan1, Tan2;
	Axis.FindBestAxisVectors(Tan1, Tan2);

	// ---- 接触点の一瞬の閃光（球にならない光条 4 本）= §4a -------------------------------
	//   🔴 球体禁止法（docs/13 §20）: 丸い塊で光らせない。太さ 3cm × 長さ 55cm ≈ 18:1 の
	//      細長い光条を 45° ずつ交差させる。glow_check --spheres の「面積 × 縦横比 × 充填率」に
	//      引っかからない形を**寸法で**保証する（減光でごまかさない）。
	NRay = 0;
	if (bV53 && Kind != EXGearSparkKind::Arc && ScaleK >= 0.15f)
	{
		NRay = V53::FlashRays;
		for (int32 r = 0; r < NRay; ++r)
		{
			const float Ang = PI * float(r) / float(NRay);
			const FVector Dir = (Tan1 * FMath::Cos(Ang) + Tan2 * FMath::Sin(Ang)).GetSafeNormal();
			Vel.Add(FVector::ZeroVector);        // 閃光は動かない（接触点に張り付く）
			SpinRate.Add(FRotator::ZeroRotator);
			Bounces.Add(V53::SparkBounceMax);    // 跳ねない
			const float Len = V53::FlashLenM * FMath::Clamp(ScaleK / 0.4f, 0.5f, 1.6f);
			BaseScale.Add(V53::FlashThickM);
			const int32 Idx = Shards->AddInstance(
				FTransform(Dir.Rotation() + FRotator(90.f, 0.f, 0.f), FVector::ZeroVector,
				           FVector(V53::FlashThickM, V53::FlashThickM, Len)));
			Shards->SetCustomDataValue(Idx, 0, float(Now), false);
			Shards->SetCustomDataValue(Idx, 1, V53::FlashLifeSec, false);
			Shards->SetCustomDataValue(Idx, 2, Rng.FRand(), false);
			Shards->SetCustomDataValue(Idx, 3, 2.f, false);   // kind 2 = 閃光（冷めない）
		}
	}

	// ---- 路面（バウンドの基準面）。1 バーストにつきトレース 1 本だけ = 実質無コスト --------
	if (bV53 && GetWorld())
	{
		FHitResult Hit;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearSparkGround), false, this);
		const FVector P0 = GetActorLocation();
		if (GetWorld()->LineTraceSingleByChannel(Hit, P0, P0 - FVector(0, 0, 600.f),
		                                         ECC_WorldStatic, Q))
		{
			GroundLocalZ = float(Hit.ImpactPoint.Z - P0.Z) + 2.f;   // 2cm 浮かせて Z ファイト回避
		}
	}

	const int32 NShard = FMath::Clamp(FMath::RoundToInt(VIS_ShardCount * CountMul), 3, 48);
	for (int32 i = 0; i < NShard; ++i)
	{
		// 放射方向: 既定 = 全球のやや上向き寄り（雲が視界に残る = 滞留感）
		// v43 §6c: ConeDir 指定時 = **衝突法線方向の円錐**（「ぶつかった」の向きが読める火花）
		FVector Dir = Rng.GetUnitVector();
		if (ConeDir && !ConeDir->IsNearlyZero())
		{
			Dir = Rng.VRandCone(Axis, FMath::DegreesToRadians(HalfDeg));
		}
		Dir.Z = FMath::Abs(Dir.Z) * ZLift + ZBias;
		Dir.Normalize();
		const float Lo = bV53 ? V53::SparkSpdLo : 0.35f;   // v53: 初速のばらつきを広げる
		const float Hi = bV53 ? V53::SparkSpdHi : 1.0f;
		const float Speed = VIS_ShardSpeedMps * SpeedK * Rng.FRandRange(Lo, Hi) * M2CM;
		Vel.Add(Dir * Speed);
		SpinRate.Add(FRotator(Rng.FRandRange(-360, 360), Rng.FRandRange(-360, 360),
		                      Rng.FRandRange(-360, 360)));
		Bounces.Add(0);
		const float S = Rng.FRandRange(0.06f, 0.22f) * ScaleK;
		BaseScale.Add(S);
		FTransform T(FRotator(Rng.FRandRange(0, 360), Rng.FRandRange(0, 360), 0),
		             FVector(Rng.FRandRange(-40, 40), Rng.FRandRange(-40, 40), Rng.FRandRange(0, 60)),
		             FVector(S, S, S * 2.2f * LongK));   // 縦長円錐 = シャード感（擦過は更に伸ばす）
		const int32 Idx = Shards->AddInstance(T);
		if (bV53)
		{
			Shards->SetCustomDataValue(Idx, 0, float(Now), false);
			Shards->SetCustomDataValue(Idx, 1, ShardLifeSec * Rng.FRandRange(0.65f, 1.0f), false);
			Shards->SetCustomDataValue(Idx, 2, Rng.FRand(), false);
			Shards->SetCustomDataValue(Idx, 3, KindF, i == NShard - 1);
		}
	}
	SetLifeSpan(ShardLifeSec + 0.05f);   // 安全網（Tick 側でも Destroy するが二重にしておく）
}

void AXGearShardBurst::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("ShardBurst.Tick");
	Super::Tick(DeltaSeconds);
	LifeT += DeltaSeconds;
	const float Frac = FMath::Clamp(LifeT / ShardLifeSec, 0.f, 1.f);

	// コア閃 = 0.15s で急減衰 → 残照へ（v39 §0c: FlashK で小破片ほど閃を小さく = マズル抑制）
	Flash->SetIntensity(FlashK * (VIS_ShardFlashLm * FMath::Exp(-LifeT / 0.15f)
	                              + VIS_ShardFlashLm * 0.04f * (1.f - Frac)));

	const float Drag = FMath::Clamp(VIS_ShardDrag * DeltaSeconds, 0.f, 1.f);
	const float GravCm = (bV53 ? V53::SparkGravMps2 : VIS_ShardGravityMps2) * M2CM;
	for (int32 i = 0; i < Vel.Num(); ++i)
	{
		FTransform T;
		if (!Shards->GetInstanceTransform(i, T, false))
		{
			continue;
		}
		// ---- 接触点の閃光: 1〜2 frame で**消す**（不透明材なので縮めないと黒い棒が残る）----
		if (i < NRay)
		{
			if (LifeT >= V53::FlashLifeSec)
			{
				T.SetScale3D(FVector::ZeroVector);
				Shards->UpdateInstanceTransform(i, T, false, i == Vel.Num() - 1);
			}
			continue;
		}
		Vel[i] *= (1.f - Drag);
		Vel[i].Z -= GravCm * DeltaSeconds;
		FVector P = T.GetLocation() + Vel[i] * DeltaSeconds;
		// ---- v53 §4a: 路面で 1〜2 回バウンドして消える（直線散布 → 軌跡と落下）----------
		if (bV53 && P.Z <= GroundLocalZ && Vel[i].Z < 0.f && Bounces[i] < V53::SparkBounceMax)
		{
			P.Z = GroundLocalZ;
			Vel[i].Z = -Vel[i].Z * V53::SparkBounceE;
			Vel[i].X *= V53::SparkBounceFric;
			Vel[i].Y *= V53::SparkBounceFric;
			SpinRate[i] *= 0.55f;   // 跳ねるたびに回転も落ちる
			++Bounces[i];
		}
		else if (bV53 && P.Z <= GroundLocalZ)
		{
			P.Z = GroundLocalZ;          // 跳ね終えたら路面を滑って止まる（埋まらない）
			Vel[i].Z = 0.f;
			Vel[i].X *= 0.86f;
			Vel[i].Y *= 0.86f;
		}
		T.SetLocation(P);
		T.SetRotation((T.Rotator() + SpinRate[i] * DeltaSeconds).Quaternion());
		const float S = BaseScale[i] * (1.f - Frac * Frac);   // 終盤で縮んで消える
		T.SetScale3D(FVector(S, S, S * 2.2f * ShardLongK));
		Shards->UpdateInstanceTransform(i, T, false, /*bMarkRenderStateDirty=*/i == Vel.Num() - 1);
	}
	if (LifeT >= ShardLifeSec)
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
	// v53 §2: 軌跡の軽量化（期限切れの早期打切り + 60m 超のストランド段階化）も
	//   一括ロールバックの対象にする。0 = v52 の材そのまま（画素一致の契約を材でも守る）
	LastV53K = XGearV53() ? 1.f : 0.f;
	Mid->SetScalarParameterValue(TEXT("V53K"), LastV53K);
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
	XGEAR_GT_SCOPE("TrailComponent.TickComponent");
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!bReady)
	{
		return;
	}
	// 🔴 v53: `xgear.V53` は**実行中に切り替わりうる**（Ric が往復して見比べる想定）。
	//   材のパラメータは BeginPlay で 1 度入れただけだと追従しないので、変化を監視して入れ直す。
	//   「戻すのに起動し直しが要る」ロールバックは、Ric の手元では戻らないのと同じ。
	{
		const float WantV53 = XGearV53() ? 1.f : 0.f;
		if (Mid && LastV53K != WantV53)
		{
			LastV53K = WantV53;
			Mid->SetScalarParameterValue(TEXT("V53K"), WantV53);
		}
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


void XGearApplyUro(USkeletalMeshComponent* SkelComp, const TCHAR* Who)
{
	if (!SkelComp)
	{
		return;
	}
	SkelComp->bEnableUpdateRateOptimizations = true;
	SkelComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	if (FAnimUpdateRateParameters* Uro = SkelComp->AnimUpdateRateParams)
	{
		Uro->bShouldUseLodMap = false;
		Uro->BaseNonRenderedUpdateRate = 8;        // 非描画中は 8 フレームに 1 回だけ評価
		Uro->MaxEvalRateForInterpolation = 6;      // 6 まで間引いても補間で滑らかさを保つ
		Uro->BaseVisibleDistanceFactorThesholds.Empty();
		Uro->BaseVisibleDistanceFactorThesholds.Add(0.35f);   // 近: 毎フレーム
		Uro->BaseVisibleDistanceFactorThesholds.Add(0.15f);   // 中: 2 フレームに 1
		Uro->BaseVisibleDistanceFactorThesholds.Add(0.06f);   // 遠: 3〜4 フレームに 1
		UE_LOG(LogTemp, Log,
		       TEXT("[URO] %s: 非描画 1/8・補間上限 6・距離段 3（v52 = v51 [F] 承認の最適化）"), Who);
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
