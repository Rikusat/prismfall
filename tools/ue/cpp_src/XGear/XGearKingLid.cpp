#include "XGearKingLid.h"

#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "XGearTuning.h"

using namespace XGearTuning;
using namespace XGearTuning::V55;

static const TCHAR* kCube = TEXT("/Engine/BasicShapes/Cube.Cube");
static const TCHAR* kCyl  = TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
static const TCHAR* kCone = TEXT("/Engine/BasicShapes/Cone.Cone");
static const TCHAR* kGlow = TEXT("/Game/XGear/Materials/M_XG_Glow.M_XG_Glow");

AXGearKingLid::AXGearKingLid()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("LidRoot"));
	// 🔴 v48.2（不具合54.1 の真因）を継承: 天空の物体が Visibility トレースを受けると、
	//    スポーンセーフティの下方トレースが**蓋を「地面」と誤認**して WASD が死ぬ。
	//    当たり判定は**アクタ生成の時点で**殺しておく（後付けにしない）。
	SetActorEnableCollision(false);
}

void AXGearKingLid::BeginPlay()
{
	Super::BeginPlay();
}

UStaticMeshComponent* AXGearKingLid::MakePart(const TCHAR* Name, UStaticMesh* Mesh,
                                              UMaterialInterface* Mat, const FVector& RelLoc,
                                              const FRotator& RelRot, const FVector& ScaleCm,
                                              bool /*bAbsolute*/)
{
	if (!Mesh)
	{
		return nullptr;
	}
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, Name);
	if (!C)
	{
		return nullptr;
	}
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	C->SetStaticMesh(Mesh);
	if (Mat)
	{
		C->SetMaterial(0, Mat);
	}
	C->SetRelativeLocation(RelLoc);
	C->SetRelativeRotation(RelRot);
	C->SetRelativeScale3D(ScaleCm / 100.f);   // 基本形状は 100cm 立方 / 100cm 径
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	// ch2 = 蓋専用チャンネル（v25 の流儀）。盤面を明るくしないことを**構造で**保証する。
	C->SetLightingChannels(true, false, true);
	return C;
}

AXGearKingLid* AXGearKingLid::SpawnLid(UWorld* W, float AltM)
{
	if (!W)
	{
		return nullptr;
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearKingLid* L = W->SpawnActor<AXGearKingLid>(
		AXGearKingLid::StaticClass(), FVector(0.f, 0.f, AltM * M2CM), FRotator::ZeroRotator, SP);
	if (!L)
	{
		return nullptr;
	}
	L->LidAltM = AltM;
	L->SetActorEnableCollision(false);

	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, kCube);
	UStaticMesh* Cyl  = LoadObject<UStaticMesh>(nullptr, kCyl);
	UStaticMesh* Cone = LoadObject<UStaticMesh>(nullptr, kCone);
	UMaterialInterface* Glow = LoadObject<UMaterialInterface>(nullptr, kGlow);
	if (!Cube || !Cyl || !Glow)
	{
		UE_LOG(LogTemp, Error,
		       TEXT("[KING] 🔴 蓋: 基本形状/材が読めない（Cube=%d Cyl=%d Glow=%d）— 組み立て中止"),
		       Cube ? 1 : 0, Cyl ? 1 : 0, Glow ? 1 : 0);
		return L;
	}
	// 旧・扉アセットの材（彫りのある面）があれば外環に使う。無ければ発光材で代替。
	UMaterialInterface* Carved = nullptr;
	{
		TArray<FAssetData> Found;
		if (IAssetRegistry* AR = IAssetRegistry::Get())
		{
			AR->GetAssetsByPath(FName(TEXT("/Game/XGear/AI/KING_GATE_01")), Found, true);
		}
		for (const FAssetData& A : Found)
		{
			if (A.AssetClassPath.GetAssetName() == FName(TEXT("MaterialInstanceConstant")))
			{
				Carved = Cast<UMaterialInterface>(A.GetAsset());
				break;
			}
		}
	}

	// ================= [上層] 外環リング（十二宮の彫り）=================
	//   12 個の弧ブロックを円環に置く。**厚みのある直方体**なので裏面という概念が無い。
	const float RingR = (LidOuterRM - LidRingWM * 0.5f) * M2CM;
	const float SegLenCm = 2.f * PI * RingR / float(LidRingSegs) * 0.93f;   // 継ぎ目を少し空ける
	for (int32 i = 0; i < LidRingSegs; ++i)
	{
		const float Th = 2.f * PI * float(i) / float(LidRingSegs);
		const FVector P(RingR * FMath::Cos(Th), RingR * FMath::Sin(Th), 0.f);
		const FRotator R(0.f, FMath::RadiansToDegrees(Th) + 90.f, 0.f);   // 接線方向へ向ける
		if (UStaticMeshComponent* C = L->MakePart(
			    *FString::Printf(TEXT("Ring%d"), i), Cube, Carved ? Carved : Glow, P, R,
			    FVector(SegLenCm, LidRingWM * M2CM, LidRingHM * M2CM)))
		{
			if (!Carved)
			{
				UMaterialInstanceDynamic* Mid = C->CreateAndSetMaterialInstanceDynamic(0);
				if (Mid)
				{
					Mid->SetVectorParameterValue(TEXT("GlowColor"),
					                             FLinearColor(0.52f, 0.36f, 0.16f));
					L->RingMids.Add(Mid);
				}
			}
			L->RingSegs.Add(C);
		}
		// 目盛りの彫り: **下面から下へ**突き出す（下面が「表」= docs/54 §1b）
		if (UStaticMeshComponent* T = L->MakePart(
			    *FString::Printf(TEXT("Tick%d"), i), Cube, Glow,
			    P + FVector(0.f, 0.f, -(LidRingHM * 0.5f + LidTickDropM * 0.5f) * M2CM), R,
			    FVector(LidTickWM * M2CM, LidRingWM * 0.72f * M2CM, LidTickDropM * M2CM)))
		{
			if (UMaterialInstanceDynamic* Mid = T->CreateAndSetMaterialInstanceDynamic(0))
			{
				// 十二宮の目盛りだけ淡く金に灯す（構造の輪郭が読める明度 = §1d）
				Mid->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(0.95f, 0.62f, 0.20f));
				L->RingMids.Add(Mid);
			}
			L->RingTicks.Add(T);
		}
	}

	// ================= [中層] 虹彩状の扉 =================
	//   閉時は中心へ届いて重なる。開くと外へ退く（SetOpenAmount）。
	for (int32 i = 0; i < LidIrisBlades; ++i)
	{
		const float Th = 2.f * PI * float(i) / float(LidIrisBlades);
		const float Rm = LidIrisClosedRM;
		const FVector P(Rm * M2CM * FMath::Cos(Th), Rm * M2CM * FMath::Sin(Th),
		                -(LidRingHM * 0.5f - LidIrisThkM * 0.5f) * M2CM);
		const FRotator R(0.f, FMath::RadiansToDegrees(Th), 0.f);   // 径方向に長い板
		if (UStaticMeshComponent* C = L->MakePart(
			    *FString::Printf(TEXT("Iris%d"), i), Cube, Carved ? Carved : Glow, P, R,
			    FVector(LidIrisRM * M2CM, LidIrisRM * 0.86f * M2CM, LidIrisThkM * M2CM)))
		{
			if (!Carved)
			{
				if (UMaterialInstanceDynamic* Mid = C->CreateAndSetMaterialInstanceDynamic(0))
				{
					Mid->SetVectorParameterValue(TEXT("GlowColor"),
					                             FLinearColor(0.44f, 0.30f, 0.13f));
				}
			}
			L->IrisBlades.Add(C);
		}
	}

	// ================= [下層] 開口部の奥へ続く筒 =================
	//   🔴 縦桟で組むので、下から覗くと**内面**が見える = 平面では出ない奥行きが出る。
	//      （中実の円柱を置くと下から見えるのは「底の蓋」で、覗いている感は生まれない）
	for (int32 i = 0; i < LidTubeStaves; ++i)
	{
		const float Th = 2.f * PI * float(i) / float(LidTubeStaves);
		const float Rr = LidTubeRM * M2CM;
		const FVector P(Rr * FMath::Cos(Th), Rr * FMath::Sin(Th),
		                (LidTubeLenM * 0.5f) * M2CM);
		const FRotator R(0.f, FMath::RadiansToDegrees(Th) + 90.f, 0.f);
		const float StaveW = 2.f * PI * Rr / float(LidTubeStaves) * 0.82f;
		if (UStaticMeshComponent* C = L->MakePart(
			    *FString::Printf(TEXT("Stave%d"), i), Cube, Glow, P, R,
			    FVector(StaveW, 4.0f * M2CM, LidTubeLenM * M2CM)))
		{
			if (UMaterialInstanceDynamic* Mid = C->CreateAndSetMaterialInstanceDynamic(0))
			{
				// 奥へ行くほど暗い = 筒の深さが読める
				Mid->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(0.20f, 0.15f, 0.09f));
			}
			L->TubeStaves.Add(C);
		}
	}

	// ================= 眼（筒の奥）=================
	//   🔴 球体を置かない。虹彩 = **平たい円盤**（縦横比が極端 = 球として読めない形）。
	//      瞳はその円盤の上をずれる（眼球ごと回さない = docs/54 §1c-3）。
	const FVector EyeP(0.f, 0.f, LidEyeRecessM * M2CM);
	L->EyeIris = L->MakePart(TEXT("EyeIris"), Cyl, Glow, EyeP, FRotator::ZeroRotator,
	                         FVector(LidEyeIrisRM * 2.f * M2CM, LidEyeIrisRM * 2.f * M2CM,
	                                 2.2f * M2CM));
	if (L->EyeIris)
	{
		L->IrisMid = L->EyeIris->CreateAndSetMaterialInstanceDynamic(0);
		if (L->IrisMid)
		{
			L->IrisMid->SetVectorParameterValue(
				TEXT("GlowColor"), FLinearColor(EyeAmberR, EyeAmberG, EyeAmberB));
		}
	}
	L->EyePupil = L->MakePart(TEXT("EyePupil"), Cyl, Glow,
	                          EyeP - FVector(0.f, 0.f, 1.6f * M2CM), FRotator::ZeroRotator,
	                          FVector(LidEyePupilRM * 2.f * M2CM, LidEyePupilRM * 2.f * M2CM,
	                                  1.2f * M2CM));
	if (L->EyePupil)
	{
		if (UMaterialInstanceDynamic* Mid = L->EyePupil->CreateAndSetMaterialInstanceDynamic(0))
		{
			Mid->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(0.015f, 0.010f, 0.008f));
		}
	}
	// 奥の眼球（既存の Ric 生成アセット）。あれば筒のさらに奥へ据える = 層が増える
	{
		TArray<FAssetData> Found;
		UStaticMesh* EM = nullptr;
		UMaterialInterface* EMat = nullptr;
		if (IAssetRegistry* AR = IAssetRegistry::Get())
		{
			AR->GetAssetsByPath(FName(TEXT("/Game/XGear/AI/KING_EYE_01")), Found, true);
		}
		for (const FAssetData& A : Found)
		{
			if (!EM && A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh")))
			{
				EM = Cast<UStaticMesh>(A.GetAsset());
			}
			if (!EMat && A.AssetClassPath.GetAssetName() == FName(TEXT("MaterialInstanceConstant")))
			{
				EMat = Cast<UMaterialInterface>(A.GetAsset());
			}
		}
		if (EM)
		{
			// 🔴 大きさは **メッシュの実測バウンズから**決める。
			//   KING_EyeSpanM(330m) は「空に単独で浮かぶ眼」の寸法で、
			//   **筒（半径 23m）の中に据える眼の寸法ではない**。それを流用したら
			//   眼球だけが視直径 47° で画面を埋め、蓋も筒も見えなくなった（[LIDSEE] で同定）。
			//   前提（定数）から導かず、独立した実測を 1 つ持つ = docs/05 §7。
			const FVector Ext = EM->GetBounds().BoxExtent;
			const float RawSpanCm = 2.f * FMath::Max(Ext.X, Ext.Y);
			const float WantSpanCm = LidTubeRM * 1.48f * M2CM;   // 筒の内径より少し小さく収める
			const float S = (RawSpanCm > 1.f) ? (WantSpanCm / RawSpanCm) : 1.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 眼(奥) 実測 raw 差し渡し %.2fm → 筒に収める %.1fm（倍率 %.3f）"),
			       RawSpanCm / M2CM, WantSpanCm / M2CM, S);
			L->EyeBack = L->MakePart(TEXT("EyeBack"), EM, EMat ? EMat : Glow,
			                         EyeP + FVector(0.f, 0.f, 7.f * M2CM),
			                         FRotator(-90.f, 0.f, 0.f), FVector(S * 100.f));
		}
	}
	// ---- 🔴 §1d「暗い中に**構造の輪郭が読める**明度」----
	//   初版は眼の灯 1 基だけにしたら、実写で**蓋がほぼ見えなかった**（黒い円盤）。
	//   下面が「表」なのだから、**下面を舐める灯**が要る。旧・扉が 3 基持っていたのと同じ理由。
	//   ch2 のみ = 盤面には 1 ルクスも漏らさない（演出のために公平性を売らない）。
	for (int32 i = 0; i < 3; ++i)
	{
		UPointLightComponent* RL = NewObject<UPointLightComponent>(
			L, *FString::Printf(TEXT("RimLit%d"), i));
		if (!RL)
		{
			continue;
		}
		RL->SetupAttachment(L->RootComponent);
		RL->RegisterComponent();
		const float Th = 2.f * PI * float(i) / 3.f;
		RL->SetRelativeLocation(FVector(LidOuterRM * 0.62f * M2CM * FMath::Cos(Th),
		                                LidOuterRM * 0.62f * M2CM * FMath::Sin(Th),
		                                -14.f * M2CM));   // 下面のすぐ下から舐める
		RL->SetIntensity(KING_GateLightLm * 1.25f);
		RL->SetAttenuationRadius(LidOuterRM * 2.4f * M2CM);
		RL->SetLightColor(FLinearColor(1.0f, 0.78f, 0.46f).ToFColor(true));   // 琥珀（§1d）
		RL->SetCastShadows(false);
		RL->SetLightingChannels(false, false, true);
		L->RimLits.Add(RL);   // v60 §1: タイトルで減光するため保持
	}

	// 眼の灯（ch2 = 眼だけを照らす。盤面には 1 ルクスも漏らさない）
	if (UPointLightComponent* Lit = NewObject<UPointLightComponent>(L, TEXT("EyeLit")))
	{
		Lit->SetupAttachment(L->RootComponent);
		Lit->RegisterComponent();
		Lit->SetRelativeLocation(EyeP - FVector(0.f, 0.f, 12.f * M2CM));
		Lit->SetIntensity(KING_EyeGlowLm);
		Lit->SetAttenuationRadius(KING_EyeLightRM * M2CM);
		Lit->SetLightColor(FLinearColor(1.0f, 0.72f, 0.34f).ToFColor(true));   // 琥珀（§1d）
		Lit->SetCastShadows(false);
		Lit->SetLightingChannels(false, false, true);
		L->EyeLit = Lit;
	}

	// ================= 視線の光条（告知であって判定ではない）=================
	if (Cone)
	{
		// 🔴 加算・アンリット・両面の専用材。M_XG_Glow（不透明）を使うと
		//    **中身の詰まった琥珀色の円錐**が空から生えて画面を塞ぐ（実写で踏んだ）。
		//    光条は「光」であって「物」ではないので、描画モデルから分ける必要がある。
		UMaterialInterface* ShaftM = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_XG_KingShaft.M_XG_KingShaft"));
		if (!ShaftM)
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[KING] 🔴 M_XG_KingShaft が無い（10_build_f2.py 未実行）→ 光条は出さない。"
			            "不透明材で代用すると画面を塞ぐので**出さない**方を選ぶ"));
		}
		L->GazeCone = ShaftM
			? L->MakePart(TEXT("GazeShaft"), Cone, ShaftM, FVector::ZeroVector,
			              FRotator::ZeroRotator, FVector(1.f, 1.f, 1.f))
			: nullptr;
		if (L->GazeCone)
		{
			L->GazeCone->SetUsingAbsoluteLocation(true);
			L->GazeCone->SetUsingAbsoluteRotation(true);
			L->GazeCone->SetUsingAbsoluteScale(true);
			L->ShaftMid = L->GazeCone->CreateAndSetMaterialInstanceDynamic(0);
			L->GazeCone->SetVisibility(false);
		}
	}

	L->bBuilt = true;
	L->SetOpenAmount(0.f);
	L->SetEyeReveal(0.f);
	L->LogCensus();
	return L;
}

void AXGearKingLid::LogCensus() const
{
	// 🔴 [FEAT] 実在ゲート: 「組んだ」ではなく **「何が何個あるか」** を主張する。
	//    v39 §0 の系譜 = 生成ログは出るのに画が無い、を作らない。
	//    🔴 **板（Plane）を 1 枚も使っていない**ことが、裏面が見えないことの構造的な根拠。
	const int32 Total = RingSegs.Num() + RingTicks.Num() + IrisBlades.Num() + TubeStaves.Num()
	                    + (EyeIris ? 1 : 0) + (EyePupil ? 1 : 0) + (EyeBack ? 1 : 0);
	UE_LOG(LogTemp, Warning,
	       TEXT("[FEAT] v55 王の蓋 実在: 外環 %d / 目盛り %d / 虹彩 %d / 筒の桟 %d / "
	            "眼〔虹彩 %d 瞳 %d 奥 %d〕/ 光条 %d = 部材 %d 個 %s"
	            "（alt %.0fm・眼の退避 %.0fm・**全て閉じた立体 = 板 0 枚**）"),
	       RingSegs.Num(), RingTicks.Num(), IrisBlades.Num(), TubeStaves.Num(),
	       EyeIris ? 1 : 0, EyePupil ? 1 : 0, EyeBack ? 1 : 0, GazeCone ? 1 : 0, Total,
	       (RingSegs.Num() == LidRingSegs && IrisBlades.Num() == LidIrisBlades
	        && TubeStaves.Num() == LidTubeStaves && EyeIris && EyePupil)
		       ? TEXT("✅")
		       : TEXT("🔴 部材が欠けている"),
	       LidAltM, LidEyeRecessM);
}

void AXGearKingLid::LogSeenFrom(const FVector& Cam) const
{
	auto Report = [&](const TCHAR* Label, const TArray<TObjectPtr<UStaticMeshComponent>>& Arr)
	{
		if (Arr.Num() == 0)
		{
			return;
		}
		FBox B(ForceInit);
		for (const UStaticMeshComponent* C : Arr)
		{
			if (C) { B += C->Bounds.GetBox(); }
		}
		const float D = FVector::Dist(Cam, B.GetCenter()) / M2CM;
		const float R = B.GetExtent().Size2D() / M2CM;
		UE_LOG(LogTemp, Warning,
		       TEXT("[LIDSEE] %-10s 距離 %6.1fm / 半径 %5.1fm / 視直径 %5.1f°"),
		       Label, D, R, 2.f * FMath::RadiansToDegrees(FMath::Atan2(R, FMath::Max(1.f, D))));
	};
	auto One = [&](const TCHAR* Label, const UStaticMeshComponent* C)
	{
		if (!C) { return; }
		const FBox B = C->Bounds.GetBox();
		const float D = FVector::Dist(Cam, B.GetCenter()) / M2CM;
		const float R = B.GetExtent().Size2D() / M2CM;
		UE_LOG(LogTemp, Warning,
		       TEXT("[LIDSEE] %-10s 距離 %6.1fm / 半径 %5.1fm / 視直径 %5.1f° %s"),
		       Label, D, R, 2.f * FMath::RadiansToDegrees(FMath::Atan2(R, FMath::Max(1.f, D))),
		       C->IsVisible() ? TEXT("") : TEXT("（非表示）"));
	};
	UE_LOG(LogTemp, Warning,
	       TEXT("[LIDSEE] ---- カメラ (%.0f,%.0f,%.0f)m / 開 %.2f / 眼 %.2f ----"),
	       Cam.X / M2CM, Cam.Y / M2CM, Cam.Z / M2CM, OpenShown, EyeShown);
	Report(TEXT("外環"), RingSegs);
	Report(TEXT("目盛り"), RingTicks);
	Report(TEXT("虹彩扉"), IrisBlades);
	Report(TEXT("筒の桟"), TubeStaves);
	One(TEXT("眼:虹彩"), EyeIris);
	One(TEXT("眼:瞳"), EyePupil);
	One(TEXT("眼:奥"), EyeBack);
	One(TEXT("光条"), GazeCone);
}

FVector AXGearKingLid::EyeWorldLoc() const
{
	return GetActorLocation() + FVector(0.f, 0.f, LidEyeRecessM * M2CM);
}

void AXGearKingLid::SetForceOpen(bool bOn)
{
	bForceOpen = bOn;
	if (bOn && !bTitleIrisScaled)
	{
		bTitleIrisScaled = true;
		// 🔴 v59 §5: タイトルでは虹彩を拡大し、大きくした瞳ドリフト（~50px）が
		//   虹彩からはみ出さないようにする（瞳の可動域を確保）。ゲーム内の蓋は等倍のまま。
		if (EyeIris)
		{
			EyeIris->SetWorldScale3D(EyeIris->GetComponentScale()
			                         * FVector(XGearTuning::V58::EyeTitleIrisK,
			                                   XGearTuning::V58::EyeTitleIrisK, 1.f));
		}
		// 🔴 v60 §1: 芯に**大きな暗い瞳**を作る（4.6m→~14m）。眼が眼に読める決め手 =
		//   琥珀の虹彩の中に暗い瞳が silhouette すること（Ric「目の形をしていない」への答え）。
		if (EyePupil)
		{
			EyePupil->SetWorldScale3D(EyePupil->GetComponentScale()
			                          * FVector(XGearTuning::V60::TitlePupilScaleK,
			                                    XGearTuning::V60::TitlePupilScaleK, 1.f));
		}
		// 奥の眼球（KING_EYE_01 34m の琥珀塊）を縮めて**瞳の後ろに隠す**（環の外の淡い暈のみ残す）。
		//   = 巨大な glow 塊が芯を埋めて「歯車の中心が光る」に見えるのを止める。
		if (EyeBack)
		{
			EyeBack->SetWorldScale3D(EyeBack->GetComponentScale() * XGearTuning::V60::TitleEyeBackK);
		}
		// 🔴 v60 §1（不具合65 の真因）: タイトルの蓋は **130m = 近い**。ゲーム内 240m 用に
		//   較正した巨大ルーメン（縁灯 5e6×1.25×3 + 眼 2.2e6 + 眼虹彩 emis2.55）を近距離で
		//   浴びせると**ブルームが形を呑み、金の円盤（歯車）にしか見えない**（docs/46 §1c）。
		//   → タイトル専用に**減光**して「暗い socket に光る眼」= 眼として読める明度にする
		//     （docs/54 §1d「暗い中に構造の輪郭が読める」）。ゲーム内の蓋は不変。
		using namespace XGearTuning::V60;
		for (UPointLightComponent* RL : RimLits)
		{
			if (RL) { RL->SetIntensity(RL->Intensity * TitleRimLightK); }
		}
		if (EyeLit) { EyeLit->SetIntensity(EyeLit->Intensity * TitleEyeLightK); }
		if (IrisMid)
		{
			// 眼の虹彩 = 琥珀の**環**として読める明度へ（白飛びさせない → 暗い瞳が芯に読める）
			IrisMid->SetVectorParameterValue(
				TEXT("GlowColor"),
				FLinearColor(V55::EyeAmberR * TitleEyeEmisK, V55::EyeAmberG * TitleEyeEmisK,
				             V55::EyeAmberB * TitleEyeEmisK));
		}
		// 中層の虹彩板（歯車に見える主因）の自発光も落として socket を暗くする
		//   （主因は縁灯 = 上で減光済み。これは念押し。MID を必ず確保して設定する）
		for (UStaticMeshComponent* Bl : IrisBlades)
		{
			if (!Bl) { continue; }
			if (UMaterialInstanceDynamic* M = Bl->CreateAndSetMaterialInstanceDynamic(0))
			{
				M->SetVectorParameterValue(TEXT("GlowColor"),
				                           FLinearColor(0.10f, 0.068f, 0.030f));
			}
		}
	}
}

void AXGearKingLid::SetOpenAmount(float K01)
{
	OpenK = FMath::Clamp(K01, 0.f, 1.f);
}

void AXGearKingLid::SetEyeReveal(float K01)
{
	EyeK = FMath::Clamp(K01, 0.f, 1.f);
}

void AXGearKingLid::SetGaze(const FVector& GroundLoc, bool bOn, bool bTargetLocal)
{
	bGazeOn = bOn;
	bGazeTargetLocal = bTargetLocal;
	GazeGround = GroundLoc;
	if (GazeShown.IsNearlyZero())
	{
		GazeShown = GroundLoc;
	}
}

void AXGearKingLid::SetPreset(int32 P)
{
	Preset = FMath::Clamp(P, 0, 2);
}

void AXGearKingLid::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!bBuilt)
	{
		return;
	}
	// ---- §1e 微速の動き（静止画にしない）----
	SpinT += Dt * LidSpinDps;
	for (int32 i = 0; i < RingSegs.Num(); ++i)
	{
		if (UStaticMeshComponent* C = RingSegs[i])
		{
			const float Th = 2.f * PI * float(i) / float(LidRingSegs) + FMath::DegreesToRadians(SpinT);
			const float R = (LidOuterRM - LidRingWM * 0.5f) * M2CM;
			C->SetRelativeLocation(FVector(R * FMath::Cos(Th), R * FMath::Sin(Th), 0.f));
			C->SetRelativeRotation(FRotator(0.f, FMath::RadiansToDegrees(Th) + 90.f, 0.f));
		}
	}
	for (int32 i = 0; i < RingTicks.Num(); ++i)
	{
		if (UStaticMeshComponent* C = RingTicks[i])
		{
			const float Th = 2.f * PI * float(i) / float(LidRingSegs) + FMath::DegreesToRadians(SpinT);
			const float R = (LidOuterRM - LidRingWM * 0.5f) * M2CM;
			C->SetRelativeLocation(FVector(R * FMath::Cos(Th), R * FMath::Sin(Th),
			                               -(LidRingHM * 0.5f + LidTickDropM * 0.5f) * M2CM));
			C->SetRelativeRotation(FRotator(0.f, FMath::RadiansToDegrees(Th) + 90.f, 0.f));
		}
	}

	// ---- 虹彩の開閉（なめらかに追う）----
	if (bForceOpen)
	{
		OpenK = 1.f;
		EyeK = 1.f;
		OpenShown = 1.f;
		EyeShown = 1.f;
	}
	OpenShown = FMath::FInterpConstantTo(OpenShown, OpenK, Dt, LidOpenRate);
	for (int32 i = 0; i < IrisBlades.Num(); ++i)
	{
		if (UStaticMeshComponent* C = IrisBlades[i])
		{
			const float Th = 2.f * PI * float(i) / float(LidIrisBlades);
			const float Rm = LidIrisClosedRM + LidIrisOpenM * OpenShown;
			C->SetRelativeLocation(FVector(Rm * M2CM * FMath::Cos(Th), Rm * M2CM * FMath::Sin(Th),
			                               -(LidRingHM * 0.5f - LidIrisThkM * 0.5f) * M2CM));
			// 退きながら少しひねる = 機構が動いている感じ（虹彩らしさ）
			C->SetRelativeRotation(FRotator(0.f, FMath::RadiansToDegrees(Th) + 12.f * OpenShown, 0.f));
		}
	}

	// ---- 眼: 開眼 + まばたき（長間隔）----
	EyeShown = FMath::FInterpConstantTo(EyeShown, EyeK, Dt, 0.7f);
	BlinkT += Dt;
	float Blink = 1.f;
	// v58 §4b: まばたきは**不規則**（8〜15s 乱数。等間隔は生き物に見えない）
	if (BlinkT >= BlinkNext)
	{
		const float B = BlinkT - BlinkNext;
		Blink = FMath::Clamp(FMath::Abs(B - 0.14f) / 0.14f, 0.06f, 1.f);   // 0.28s で閉じて開く
		if (B >= 0.28f)
		{
			BlinkT = 0.f;
			BlinkNext = EyeRand.FRandRange(V58::EyeBlinkMinS, V58::EyeBlinkMaxS);
		}
	}
	// §1e 3 案: 眼の露出度（0=控えめ / 1=標準 / 2=強い）
	const float ExposeK = (Preset == 0) ? 0.72f : (Preset == 1 ? 1.f : 1.42f);
	if (IrisMid)
	{
		// 虹彩のわずかな明滅（§1e）+ 開眼 + まばたき
		const float Pulse = 1.f + 0.09f * FMath::Sin(GetWorld()->GetTimeSeconds() * 1.3f);
		const float K = FMath::Max(0.04f, EyeShown) * Blink * Pulse * ExposeK;
		IrisMid->SetVectorParameterValue(
			TEXT("GlowColor"), FLinearColor(EyeAmberR * K, EyeAmberG * K, EyeAmberB * K));
	}
	if (EyeLit)
	{
		EyeLit->SetIntensity(KING_EyeGlowLm * FMath::Max(0.05f, EyeShown) * Blink * ExposeK);
	}

	// ---- 瞳の追従（眼球ごと回さない = 瞳がずれる）----
	if (EyePupil)
	{
		FVector Off = FVector::ZeroVector;
		// v58 §4b: タイトル（ForceOpen）では **緩慢な自律ドリフト + カーソル微追従**。
		//   完全追従は禁止（docs/58: 10〜20%・遅延つき）— 「見られている気がする」の量に留める。
		if (bForceOpen)
		{
			const float Tm = GetWorld()->GetTimeSeconds();
			const float W = 2.f * PI / V58::EyeDriftPeriodS;   // v59 §5: 周期で回す（遅く）
			FVector2D Drift(FMath::Sin(Tm * W) + 0.4f * FMath::Sin(Tm * W * 0.37f + 1.7f),
			                FMath::Cos(Tm * W * 0.8f) + 0.4f * FMath::Sin(Tm * W * 0.5f + 0.4f));
			Drift *= V58::EyeDriftAmpM * 0.7f;   // v59 §5: 2.6→12m（~50px = 明確に読める）
			FVector2D CursorTgt = FVector2D::ZeroVector;
			if (APlayerController* CPC = GetWorld()->GetFirstPlayerController())
			{
				float MX, MY;
				int32 VX, VY;
				CPC->GetViewportSize(VX, VY);
				if (CPC->GetMousePosition(MX, MY) && VX > 0 && VY > 0)
				{
					// 画面座標 → 蓋のローカル XY（見上げ構図なので画面 X→世界 Y / 画面 Y→世界 X）
					CursorTgt.X = ((MY / VY) - 0.5f) * 2.f * V55::LidEyeTrackM * V58::EyeFollowK * 10.f;
					CursorTgt.Y = ((MX / VX) - 0.5f) * 2.f * V55::LidEyeTrackM * V58::EyeFollowK * 10.f;
					CursorTgt = CursorTgt.ClampAxes(-V55::LidEyeTrackM * V58::EyeFollowK * 10.f,
					                                 V55::LidEyeTrackM * V58::EyeFollowK * 10.f) * 0.1f;
				}
			}
			// 遅延（0.8s 級）: 一次遅れで滑らかに
			EyeFollow = FMath::Vector2DInterpTo(EyeFollow, CursorTgt, Dt,
			                                    1.f / FMath::Max(0.1f, V58::EyeFollowLagS));
			Off = FVector(Drift.X + EyeFollow.X, Drift.Y + EyeFollow.Y, 0.f) * M2CM;
		}
		else if (bGazeOn)
		{
			GazeShown = FMath::VInterpConstantTo(GazeShown, GazeGround, Dt, LidGazeRateM * M2CM);
			const FVector D = (GazeShown - EyeWorldLoc());
			const FVector2D Flat(D.X, D.Y);
			if (!Flat.IsNearlyZero())
			{
				const FVector2D N = Flat.GetSafeNormal();
				Off = FVector(N.X, N.Y, 0.f) * LidEyeTrackM * M2CM;
			}
		}
		EyePupil->SetRelativeLocation(FVector(Off.X, Off.Y,
		                                      (LidEyeRecessM * M2CM) - 1.6f * M2CM));
		// 🔴 v59 §5 [FEAT] 位置変化検査: **画面ピクセル**で主張する（= Ric が見る量）。
		//   v58 は「4s 変位 0.38〜2.19m ✅」と出したが Ric には静止に見えた。
		//   130m 上空の蓋・45m 奥の瞳では、m の変位は視角ほぼ 0 で screen 上は数 px。
		//   → 瞳のワールド位置を**スクリーン投影**し、px の変位で合否を出す。
		//   合格閾値 = 12px/2s（連続キャプチャで移動が読める量）。
		if (bForceOpen)
		{
			EyeProbeT += Dt;
			if (EyeProbeT >= 2.f)
			{
				EyeProbeT = 0.f;
				const FVector2D Now2(Off.X / M2CM, Off.Y / M2CM);
				const float DeltaM = (Now2 - EyeProbePrev).Size();
				EyeProbePrev = Now2;

				// 瞳の**ワールド位置**をスクリーンへ投影して px 変位を測る
				FVector2D NowPx(-1.f, -1.f);
				float DeltaPx = -1.f;
				if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
				{
					const FVector PupilW = EyePupil->GetComponentLocation();
					if (PC->ProjectWorldLocationToScreen(PupilW, NowPx))
					{
						if (EyeProbePxPrev.X >= 0.f)
						{
							DeltaPx = (NowPx - EyeProbePxPrev).Size();
						}
						EyeProbePxPrev = NowPx;
					}
				}
				const bool bAlive = (DeltaPx >= 12.f);
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] v59 眼の動態: 瞳 (%.1f,%.1f)m 変位 %.2fm ｜ 画面 (%.0f,%.0f)px "
				            "/ 2s 変位 **%.1fpx** %s"),
				       Now2.X, Now2.Y, DeltaM, NowPx.X, NowPx.Y, DeltaPx,
				       (DeltaPx < 0.f) ? TEXT("（投影不可・計測待ち）")
				                       : (bAlive ? TEXT("✅ 画面で読める")
				                                 : TEXT("🔴 画面上ほぼ静止（Ric が見る量で不足）")));
			}
		}
	}

	// ---- 視線の光条（コーン: 眼が頂点・地面が底面）----
	if (GazeCone)
	{
		// 🔴 v60 §2（不具合62 = 視界不良「光柱で画面が染まる」の真因）: 光条コーンは
		//   眼（240m 上）を頂点・標的の足元を底面とする漏斗。標的**本人**はその底面の中心に
		//   立つので、加算材のコーンが視界全体を琥珀に染める（= Ric の「染まる」）。
		//   コーンは「あいつが狙われている」の**他者向け告知**。単独プレイでは標的が自機なら
		//   見る他者は居ない（bot に画面は無い）ので、**自機が標的のときはコーンを出さない**
		//   （本人には MARKED HUD + 正面から泳来する Luna が予告）。bot が標的なら従来どおり出す。
		const bool bShow = bGazeOn && EyeShown > 0.25f && !bGazeTargetLocal;
		GazeCone->SetVisibility(bShow);
		if (bShow)
		{
			GazeT += Dt;
			const FVector Eye = EyeWorldLoc();
			const FVector Dir = (Eye - GazeShown);
			const float Len = Dir.Size();
			if (Len > 1.f)
			{
				// 基本形状の Cone は +Z が頂点。頂点を眼に向ける = +Z を (眼 - 足元) に合わせる
				GazeCone->SetWorldRotation(FRotationMatrix::MakeFromZ(Dir / Len).Rotator());
				GazeCone->SetWorldLocation((Eye + GazeShown) * 0.5f);
				GazeCone->SetWorldScale3D(FVector(LidShaftRM * 2.f * M2CM / 100.f,
				                                  LidShaftRM * 2.f * M2CM / 100.f, Len / 100.f));
			}
			if (ShaftMid)
			{
				// §1e 3 案: 光条の強さ（0=控えめ / 1=標準 / 2=強い）
				const float SK = (Preset == 0) ? 0.55f : (Preset == 1 ? 1.f : 1.65f);
				const float P = (0.85f + 0.15f * FMath::Sin(GazeT * 1.7f)) * SK;
				ShaftMid->SetScalarParameterValue(TEXT("ShaftStrength"), 0.085f * P);
			}
		}
	}
}
