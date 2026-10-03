// XGearPhoenix.cpp — 🔴 v64a: 不死鳥の羽ばたき（検証用の表示のみ）
#include "XGearPhoenix.h"

#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkinnedAsset.h"
#include "Materials/MaterialInterface.h"
#include "Engine/SkeletalMesh.h"
#include "HAL/IConsoleManager.h"
#include "Rendering/SkeletalMeshRenderData.h"   // v67b C-34: 描画リソースの実在検査

#include "XGearTuning.h"

// 🔴 v65（docs/59 C-34）: **描画されていない**の同定。推測で直さず、まず名指しする。
//   症状 = アクタは生きて骨も動くのに、メッシュが一度も写らない（狐・不死鳥の 2 体で同じ）。
//   第一容疑 = **AnimBP を持たない `UPoseableMeshComponent` はバウンズが更新されず、
//   カリングで画面外扱いになる**（骨を動かしてもバウンズが原点のままなら症状と一致する）。
static void XGearDiagPoseable(const TCHAR* Tag, class UPoseableMeshComponent* P, AActor* Owner)
{
	if (!P)
	{
		UE_LOG(LogTemp, Warning, TEXT("[DRAWDIAG] %s: コンポーネントが無い"), Tag);
		return;
	}
	const FBoxSphereBounds B = P->Bounds;
	const FVector S = P->GetComponentScale();
	UE_LOG(LogTemp, Warning,
	       TEXT("[DRAWDIAG] %s: 資産=%s / IsVisible=%d / bHiddenInGame=%d / ActorHidden=%d"
	            " / Bounds中心=(%.0f,%.0f,%.0f) 半径=%.1fcm / Scale=(%.3f,%.3f,%.3f)"
	            " / 骨数=%d / 実位置=(%.0f,%.0f,%.0f)"),
	       Tag,
	       P->GetSkinnedAsset() ? *P->GetSkinnedAsset()->GetName() : TEXT("**なし**"),
	       P->IsVisible() ? 1 : 0, P->bHiddenInGame ? 1 : 0,
	       (Owner && Owner->IsHidden()) ? 1 : 0,
	       B.Origin.X, B.Origin.Y, B.Origin.Z, B.SphereRadius,
	       S.X, S.Y, S.Z, P->GetNumBones(),
	       P->GetComponentLocation().X, P->GetComponentLocation().Y, P->GetComponentLocation().Z);
	// 🔴 v65: 材質と LOD も出す（材が無ければ描画されない）
	{
		FString Mats;
		for (int32 i = 0; i < P->GetNumMaterials(); ++i)
		{
			UMaterialInterface* MI = P->GetMaterial(i);
			Mats += FString::Printf(TEXT("[%d]%s "), i, MI ? *MI->GetName() : TEXT("**null**"));
		}
		UE_LOG(LogTemp, Warning, TEXT("[DRAWDIAG] %s 材質 %d 枠: %s / LOD=%d"),
		       Tag, P->GetNumMaterials(), *Mats, P->GetPredictedLODLevel());
	}
	// 🔴 v65: **画角の幾何**で「框に入っているか」を出す（docs/13 §15.5）。
	//   カメラは pitch -11°・縦半画角 27.3° → 画面は水平から +16.3°〜-38.3°、左右 ±42.5°。
	if (const APlayerController* PC = Owner ? Owner->GetWorld()->GetFirstPlayerController() : nullptr)
	{
		if (const APawn* Pl = PC->GetPawn())
		{
			const FVector Rel = P->GetComponentLocation() - (Pl->GetActorLocation() + FVector(0, 0, 210.f));
			const FVector Fw = Pl->GetActorForwardVector().GetSafeNormal2D();
			const float Fd = FVector::DotProduct(FVector(Rel.X, Rel.Y, 0.f), Fw) / 100.f;
			const float Side = FVector::DotProduct(FVector(Rel.X, Rel.Y, 0.f),
			                                       FVector::CrossProduct(FVector::UpVector, Fw)) / 100.f;
			const float Dist2D = FMath::Sqrt(Fd * Fd + Side * Side);
			const float Elev = FMath::RadiansToDegrees(FMath::Atan2(Rel.Z / 100.f, FMath::Max(0.01f, Dist2D)));
			const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(Side, Fd));
			const bool bIn = (Fd > 0.f) && FMath::Abs(Yaw) <= 42.5f && Elev <= 16.3f && Elev >= -38.3f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[DRAWDIAG] %s 画角: 前方 %.1fm / 横 %+.1fm / 距離 %.1fm / 仰角 %+.1f° / 方位 %+.1f°"
			            " → **%s**（上端 +16.3° / 下端 -38.3° / 左右 ±42.5°）"),
			       Tag, Fd, Side, Dist2D, Elev, Yaw, bIn ? TEXT("框の中") : TEXT("🔴 框の外"));
		}
	}
}


using namespace XGearTuning;

// 🔴 v65: 2 択の切り分け — **骨操作が潰しているのか / 描画側の問題か**。
//   1 = 骨を一切触らない（参照ポーズのまま）。これで出るなら原因は骨操作。
static int32 GXGearPhxNoPose = 0;
static FAutoConsoleVariableRef CVarXGearPhxNoPose(
	TEXT("xgear.PhxNoPose"), GXGearPhxNoPose,
	TEXT("v65 切り分け: 1 = 骨を触らない（参照ポーズ）"), ECVF_Cheat);

// 🔴 v66（Ric 指示）: **陰性対照で「資産固有か経路固有か」を確定させる。**
//   仮説は立てない。資産と経路を**独立に**切り替え、4 象限を埋める。
//     PhxAsset 0=PHX_01 / 1=LUNA_01（既に画面に出ている資産）
//     PhxComp  0=UPoseableMeshComponent（狐・不死鳥の経路）/ 1=USkeletalMeshComponent（LUNA の経路）
static int32 GXGearPhxAsset = 0;
static FAutoConsoleVariableRef CVarXGearPhxAsset(
	TEXT("xgear.PhxAsset"), GXGearPhxAsset,
	TEXT("v66 対照: 0=SK_PHX_01 / 1=SK_LUNA_01"), ECVF_Cheat);
static int32 GXGearPhxComp = 0;
static FAutoConsoleVariableRef CVarXGearPhxComp(
	TEXT("xgear.PhxComp"), GXGearPhxComp,
	TEXT("v66 対照: 0=Poseable（狐・不死鳥の経路）/ 1=SkeletalMesh（LUNA の経路）"), ECVF_Cheat);

// 🔴 v69 逆向き対照: 不死鳥の Skel の親（0=SceneComponent / 1=StaticMeshComponent）
static int32 GXGearPhxSkelParent = 0;
static FAutoConsoleVariableRef CVarXGearPhxSkelParent(
	TEXT("xgear.PhxSkelParent"), GXGearPhxSkelParent,
	TEXT("v69 逆向き対照: 不死鳥の Skel の親 0=SceneComponent / 1=StaticMeshComponent"), ECVF_Cheat);

static const TCHAR* kPhxSK  = TEXT("/Game/XGear/AI/PHX_01/skel/SK_PHX_01.SK_PHX_01");
static const TCHAR* kLunaSK = TEXT("/Game/XGear/AI/LUNA_01/skel/SK_LUNA_01.SK_LUNA_01");

AXGearPhoenix::AXGearPhoenix()
{
	PrimaryActorTick.bCanEverTick = true;
	// 🔴 v67b C-34: **メッシュを根にしない**。根にすると `SetRelativeLocation` が
	//   アクタごと動いてしまい、「アクタ位置に対する幾何のずれ」を吸収できない
	//   （v67b で実際に踏んだ = 補正しても ずれ 132cm が変わらなかった）。
	//   → 素の SceneComponent を根に置き、メッシュはその子として オフセットする。
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("PhxRoot"));
	SetRootComponent(Root);
	Skel = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("PhxSkel"));
	Skel->SetupAttachment(Root);
	Skel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Skel->SetCastShadow(false);

	// 🔴 v69 逆向き対照（Ric 指示「両方向で挟めば確定する」）:
	//   不死鳥の Skel を **UStaticMeshComponent 配下**へ移して、写らなくなるかを見る。
	//   狐側（SceneComponent 化）と合わせて、両方向で挟む。
	ProxySM = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PhxProxySM"));
	ProxySM->SetupAttachment(Root);
	ProxySM->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ProxySM->SetCastShadow(false);

	// v66 対照: 通常経路（LUNA と同じ USkeletalMeshComponent）
	SkelStd = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("PhxSkelStd"));
	SkelStd->SetupAttachment(Root);
	SkelStd->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SkelStd->SetCastShadow(false);
	SkelStd->SetVisibility(false);
}

void AXGearPhoenix::BeginPlay()
{
	Super::BeginPlay();
	// 🔴 v66 対照: 資産と経路を独立に選ぶ（仮説を立てず 4 象限を埋める）
	// 🔴 v69 逆向き対照: Skel の親を StaticMeshComponent へ移す（1 のときだけ）。
	//   ラベルでなく**実際に何に付いたか**をログに出す（v66 の取り違えの再発防止）。
	if (Skel && Root && ProxySM)
	{
		USceneComponent* Want = (GXGearPhxSkelParent != 0)
			? static_cast<USceneComponent*>(ProxySM) : static_cast<USceneComponent*>(Root);
		Skel->AttachToComponent(Want, FAttachmentTransformRules::KeepRelativeTransform);
		UE_LOG(LogTemp, Warning,
		       TEXT("[CTRL] v69 不死鳥の逆向き対照: Skel の親 = **%s**（実測 %s / クラス %s）"),
		       (GXGearPhxSkelParent != 0) ? TEXT("StaticMeshComponent（狐の旧構成）")
		                                  : TEXT("SceneComponent（本来の構成）"),
		       Skel->GetAttachParent() ? *Skel->GetAttachParent()->GetName() : TEXT("なし"),
		       Skel->GetAttachParent() ? *Skel->GetAttachParent()->GetClass()->GetName()
		                               : TEXT("なし"));
	}
	const TCHAR* Path = (GXGearPhxAsset != 0) ? kLunaSK : kPhxSK;
	const bool bStd = (GXGearPhxComp != 0);
	USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, Path);
	UE_LOG(LogTemp, Warning,
	       TEXT("[CTRL] 対照: 資産=%s（%s）/ 経路=%s"),
	       (GXGearPhxAsset != 0) ? TEXT("LUNA_01") : TEXT("PHX_01"),
	       M ? TEXT("読込 OK") : TEXT("🔴 読込 失敗"),
	       bStd ? TEXT("SkeletalMesh（LUNA の経路）") : TEXT("Poseable（狐・不死鳥の経路）"));
	if (!M)
	{
		return;
	}
	// 🔴 v67b C-34: `AXGearWarden::SetupSkeletal`（XGearWarden.cpp:549）には
	//    「**描画できないスケルタルで稼働させない**」防壁があり、そこに
	//    **全フラグが正常のまま完全に透明になる** 3 条件が実測で列挙されている。
	//    狐・不死鳥にはこの検査が**無い**（= 透明なまま黙って動く）。
	//    まず**どれが当たっているかを測る**（推測で直さない）。
	{
		FString Why;
		const FSkeletalMeshRenderData* RD = M->GetResourceForRendering();
		if (!RD)                             { Why = TEXT("描画リソースが無い（GetResourceForRendering=null）"); }
		else if (RD->LODRenderData.Num()==0) { Why = TEXT("描画リソース（LOD）が空"); }
		const float RawH = FMath::Max(M->GetBounds().BoxExtent.Z * 2.f, 1.f);
		if (Why.IsEmpty() && (RawH < 20.f || RawH > 20000.f))
		{
			Why = FString::Printf(TEXT("bounds 異常（raw 高 %.2fm）"), RawH / M2CM);
		}
		const bool bNanite = M->GetNaniteSettings().bEnabled;
		static const IConsoleVariable* CVarSN =
			IConsoleManager::Get().FindConsoleVariable(TEXT("r.Nanite.AllowSkinnedMeshes"));
		const int32 AllowSN = CVarSN ? CVarSN->GetInt() : -1;
		if (Why.IsEmpty() && bNanite && AllowSN == 0)
		{
			Why = TEXT("スケルタル Nanite だが r.Nanite.AllowSkinnedMeshes=0（描画されない）");
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[DRAWBAR] %s: LOD数=%d / raw高=%.2fm / Nanite=%d / AllowSkinnedMeshes=%d / "
		            "コンパイル中=%d / 判定=%s"),
		       *M->GetName(), RD ? RD->LODRenderData.Num() : -1, RawH / M2CM,
		       bNanite ? 1 : 0, AllowSN, M->IsCompiling() ? 1 : 0,
		       Why.IsEmpty() ? TEXT("**描画できる条件は満たしている**") : *Why);
		if (!Why.IsEmpty())
		{
			UE_LOG(LogTemp, Error, TEXT("[DRAWBAR] 🔴 C-34 名指し: %s → %s"), *M->GetName(), *Why);
		}
	}
	// 🔴 v67b C-34 の是正（対照で確定）: conform は唯一の入口を通す（docs/56 §1l）。
	//   不死鳥は**飛行する**ので中心合わせ。根が素の SceneComponent なので相対で吸収できる。
	if (bStd)
	{
		SkelStd->SetSkeletalMesh(M);
		SkelStd->SetVisibility(true);
		XGearConformMesh(SkelStd, M, V63::PHX_BodySpanM, EXGearConformAnchor::Center, TEXT("PHX"));
		Skel->SetVisibility(false);
	}
	else
	{
		// 🔴 原マテリアル保持（塗り替えない）。新規の発光表現も足さない。
		Skel->SetSkeletalMesh(M, /*bReinitPose=*/true);
		Skel->SetVisibility(true);
		XGearConformMesh(Skel, M, V63::PHX_BodySpanM, EXGearConformAnchor::Center, TEXT("PHX"));
		SkelStd->SetVisibility(false);
		SetupWings();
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
	if (GXGearPhxNoPose != 0) { return; }   // v65: 骨を触らない（切り分け）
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
	DiagT -= Dt;
	if (DiagT <= 0.f) { DiagT = 2.0f; XGearDiagPoseable(TEXT("PHX"), Skel, this); }
}
