#include "XGearChain.h"
#include "XGearGTProbe.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

extern UStaticMesh* XGearLoadAIMeshShared(const TCHAR* Dir);

using namespace XGearTuning;

const TCHAR* AXGearChain::BranchName(EBranch B)
{
	switch (B)
	{
	case EBranch::Seek:   return TEXT("追尾");
	case EBranch::Bound:  return TEXT("拘束");
	default:              return TEXT("巡回");
	}
}

AXGearChain::AXGearChain()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	SetRootComponent(Body);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// 🔴 狐・不死鳥と同じ流儀: **実ライト**で足元を照らす（光の言語 / 新規の HUD は足さない）。
	Lamp = CreateDefaultSubobject<UPointLightComponent>(TEXT("Lamp"));
	Lamp->SetupAttachment(Body);
	Lamp->SetIntensity(V106::CHAIN_LightLm);
	Lamp->SetAttenuationRadius(V106::CHAIN_LightRM * 100.f);
	Lamp->SetCastShadows(false);
	// 🔴 v107 §1（Ric 裁定）: 節の継ぎ目に沿って点光を並べる。
	//   🔴 **原マテリアルは塗り替えない** — 乗せるのは光だけ（狐・不死鳥と同じ扱い）。
	//   🔴 **円盤・幾何形の光にしない**: 減衰半径を小さく保ち、点を**列**として並べる。
	for (int32 i = 0; i < V106::CHAIN_SegN; ++i)
	{
		UPointLightComponent* S = CreateDefaultSubobject<UPointLightComponent>(
			*FString::Printf(TEXT("Seg%d"), i));
		S->SetupAttachment(Body);
		S->SetIntensity(V106::CHAIN_SegLm);
		S->SetAttenuationRadius(V106::CHAIN_SegRM * 100.f);
		S->SetCastShadows(false);
		Segs.Add(S);
	}
}

void AXGearChain::Setup(AXGearPawn* InOwner)
{
	Summoner = InOwner;
	// 🔴 v106 で踏んだ: `SpawnActor` は **BeginPlay を先に走らせる**ので、
	//   BeginPlay の時点では Summoner が未設定 = **召喚者自身が標的候補に入る**（実際に自分を拘束した）。
	//   → 召喚者が決まったこの時点で**標的を取り直す**。
	Target = FindTarget();
	if (Target.IsValid()) { SetBranch(EBranch::Seek, TEXT("召喚者確定後に標的を取り直した")); }
	UE_LOG(LogTemp, Warning, TEXT("[CHAIN] 召喚者 = %s / 標的 = %s（🔴 召喚者は標的から除外）"),
	       InOwner ? *InOwner->GetName() : TEXT("(なし)"),
	       Target.IsValid() ? *Target->GetName() : TEXT("(なし → 巡回)"));
	if (InOwner && Lamp)
	{
		// 召喚者の機体色で染める（狐・不死鳥と同じ）
		Lamp->SetLightColor(InOwner->GetTintColor());
		// 節も召喚者の機体色で染める（誰の鎖かが光で読める = 光の言語）
		for (UPointLightComponent* S : Segs)
		{
			if (S) { S->SetLightColor(InOwner->GetTintColor()); }
		}
	}
}

void AXGearChain::BeginPlay()
{
	Super::BeginPlay();
	// 🔴 意匠 = CHAIN_01（検品 = tris 22,235 / skins 0 / 長軸比 3.45 / **中心基準**）。
	//   原マテリアルは保持（塗り替えない）。色は Lamp 側で語る。
	if (UStaticMesh* SM = XGearLoadAIMeshShared(TEXT("/Game/XGear/AI/CHAIN_01")))
	{
		Body->SetStaticMesh(SM);
		// 🔴 C-34 の再発防止: **Anchor を明示**して conform する（暗黙に置かない）。
		XGearConformMesh(Body, SM, V106::CHAIN_SpanM, EXGearConformAnchor::Center, TEXT("CHAIN"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[CHAIN] 本体ロード **CHAIN_01** → conform %.1fm / 🔴 **Anchor=Center を明示**"),
		       V106::CHAIN_SpanM);
	}
	else
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[CHAIN] 🔴 **CHAIN_01 未取込** → メッシュ無しで出現"
		            " — 冷ランで取り込むこと（プロキシ残置は docs/13 §17 違反）"));
	}
	Target = FindTarget();
	UE_LOG(LogTemp, Warning,
	       TEXT("[CHAIN] **召喚**（docs/63 §3.1 / 19pt）: 寿命 %.0fs / 拘束 %.1fs（**移動のみ不可・射撃は可**）"
	            " / 這う速さ %.0fm/s / 初期の標的 %s"),
	       V106::CHAIN_LifeSec, V106::CHAIN_BindSec, V106::CHAIN_SpeedMps,
	       Target.IsValid() ? *Target->GetName() : TEXT("(なし → 巡回)"));
	if (!Target.IsValid())
	{
		SetBranch(EBranch::Patrol, TEXT("召喚時に標的なし"));
	}
}

AXGearPawn* AXGearChain::FindTarget() const
{
	AXGearPawn* Best = nullptr;
	float BestD = V106::CHAIN_SeekRM * 100.f;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!IsValid(P) || P == Summoner.Get() || P->IsDying()) { continue; }
		const float D = FVector::Dist2D(P->GetActorLocation(), GetActorLocation());
		if (D < BestD) { BestD = D; Best = P; }
	}
	return Best;
}

void AXGearChain::SetBranch(EBranch B, const TCHAR* Why)
{
	if (Branch == B) { return; }
	UE_LOG(LogTemp, Warning, TEXT("[CHAIN] 枝 %s → **%s**（%s / 経過 %.1fs）"),
	       BranchName(Branch), BranchName(B), Why, LifeT);
	Branch = B;
	ChaseT = 0.f;
}

void AXGearChain::Retire(const TCHAR* Why)
{
	UE_LOG(LogTemp, Warning,
	       TEXT("[CHAIN] **退去**（終了条件: %s / 経過 **%.1fs** / 拘束した %d / 枝 %s）"),
	       Why, LifeT, bDidBind ? 1 : 0, BranchName(Branch));
	Destroy();
}

void AXGearChain::Tick(float Dt)
{
	XGEAR_GT_SCOPE("Chain.Tick");
	Super::Tick(Dt);
	LifeT += Dt;

	// ── 寿命（全枝に共通の終了条件）────────────────────────────
	if (LifeT >= V106::CHAIN_LifeSec)
	{
		Retire(TEXT("寿命切れ"));
		return;
	}

	FVector Loc = GetActorLocation();

	if (Branch == EBranch::Bound)
	{
		// 🔴 終了条件: 拘束の持続切れ = **1 回で退去**（docs/63 §3.1）
		BoundT -= Dt;
		if (BoundT <= 0.f)
		{
			Retire(TEXT("拘束の持続が切れた（1 回で退去）"));
			return;
		}
		if (Target.IsValid())
		{
			Loc = Target->GetActorLocation();
			Loc.Z -= V106::CHAIN_GroundOfs * 100.f;
			SetActorLocation(Loc);
		}
		return;
	}

	// ── 追尾 / 巡回 ───────────────────────────────────────────
	if (!Target.IsValid() || Target->IsDying())
	{
		// 🔴 終了条件: 標的喪失 → 巡回へ（巡回も終了条件を持つ = 寿命 / 再発見）
		if (Branch == EBranch::Seek) { SetBranch(EBranch::Patrol, TEXT("標的喪失")); }
		Target = FindTarget();
		if (Target.IsValid()) { SetBranch(EBranch::Seek, TEXT("標的を再発見")); }
	}
	else
	{
		ChaseT += Dt;
		// 🔴 終了条件: 追跡超過 → 巡回へ（1 標的に張り付き続けない）
		if (ChaseT >= V106::CHAIN_ChaseMax)
		{
			Target = nullptr;
			SetBranch(EBranch::Patrol, TEXT("追跡が上限を超えた"));
		}
	}

	// 進行方向（標的があればそちら / 無ければ現在の向きのまま這う）
	FVector Dir = GetActorForwardVector();
	if (Target.IsValid())
	{
		Dir = (Target->GetActorLocation() - Loc);
		Dir.Z = 0.f;
		Dir = Dir.GetSafeNormal();
	}

	const float Step = V106::CHAIN_SpeedMps * 100.f * Dt;
	Loc += Dir * Step;
	// 🔴 **地を這う**（docs/63 §3.1）。段差・障害物で追尾に失敗することがあるのは
	//   **欠陥ではなく性格**（狐が追突に失敗するのと同型）。失敗を 0 にしようとしない。
	Loc.Z = (Summoner.IsValid() ? Summoner->GetActorLocation().Z : Loc.Z) - V106::CHAIN_GroundOfs * 100.f;

	// 🔴 うねりの位相は**進んだ距離**で進める（狐の歩容と同じ原則 = 原理的に滑らない）。
	TravelM += Step / 100.f;
	const float Phase = TravelM * V106::CHAIN_WaveHz;
	const float Yaw = Dir.Rotation().Yaw + FMath::Sin(Phase * 2.f * PI) * V106::CHAIN_WaveAmpD;
	SetActorLocationAndRotation(Loc, FRotator(0.f, Yaw, 0.f));

	// 🔴 v107 §1: 節の光を**胴に沿って**並べ、**位相差**で波打たせる。
	//   位相は TravelM（進んだ距離）由来なので、速度に依らず**滑らない**。
	{
		const float Half = V106::CHAIN_SpanM * 100.f * 0.5f;
		for (int32 i = 0; i < Segs.Num(); ++i)
		{
			if (!Segs[i]) { continue; }
			const float U = (Segs.Num() > 1) ? (float(i) / float(Segs.Num() - 1)) : 0.5f;
			const float Along = FMath::Lerp(-Half, Half, U);          // 胴の前後
			const float Ph = Phase * 2.f * PI - float(i) * V106::CHAIN_SegPhase;
			const float Side = FMath::Sin(Ph) * FMath::DegreesToRadians(V106::CHAIN_SegWaveD) * Half;
			Segs[i]->SetRelativeLocation(FVector(Along, Side, 0.f));
			// 明滅も位相で（列が「流れて」見える = 動きが遠くから読める）
			Segs[i]->SetIntensity(V106::CHAIN_SegLm * (0.55f + 0.45f * (0.5f + 0.5f * FMath::Cos(Ph))));
		}
	}

	// ── 拘束の成立 ───────────────────────────────────────────
	if (Target.IsValid())
	{
		const float D = FVector::Dist2D(Target->GetActorLocation(), Loc);
		if (D <= V106::CHAIN_HitRM * 100.f)
		{
			// 🔴 **移動のみ不可。射撃は可。**（完全な無力化にしない）
			Target->ChainBindT = FMath::Max(Target->ChainBindT, V106::CHAIN_BindSec);
			// 🔴 v131 / docs/67 §2: **引かれて傾いたまま低速で揺れる**（拘束の性格）
			Target->ApplyImpactShake(int32(V131::EImpact::Chain),
			                         (GetActorLocation() - Target->GetActorLocation()),
			                         TEXT("這い寄る鎖の拘束"));
			BoundT = V106::CHAIN_BindSec;
			bDidBind = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[CHAIN] 🔴 **絡みついた** %s（%.1fm / 拘束 %.1fs = **移動のみ不可・射撃は可**）"
			            " ｜ 🔴 **鎖は執行しない**（執行は既存の経路のみ）"),
			       *Target->GetName(), D / 100.f, V106::CHAIN_BindSec);
			SetBranch(EBranch::Bound, TEXT("拘束成立"));
		}
	}

	LogT -= Dt;
	if (LogT <= 0.f)
	{
		LogT = 2.0f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[CHAIN] 経過 %.1fs / 残り %.1fs ｜ 枝 **%s** ｜ 標的 %s ｜ 追跡 %.1fs / 進行 %.1fm"),
		       LifeT, V106::CHAIN_LifeSec - LifeT, BranchName(Branch),
		       Target.IsValid() ? *Target->GetName() : TEXT("なし"), ChaseT, TravelM);
	}
}
