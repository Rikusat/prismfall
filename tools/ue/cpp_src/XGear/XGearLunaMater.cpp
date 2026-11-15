#include "XGearLunaMater.h"
#include "XGearGTProbe.h"

#include "Animation/AnimSequence.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

static const TCHAR* kLunaSK = TEXT("/Game/XGear/AI/LUNA_01/skel/SK_LUNA_01.SK_LUNA_01");
static const TCHAR* kLunaSwim = TEXT("/Game/XGear/AI/LUNA_01/skel/A_LUNA_01_swim.A_LUNA_01_swim");

AXGearLunaMater::AXGearLunaMater()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("LunaRoot"));
	// 空中の執行者。地形無視 = 当たり判定を持たない（v48.2: 天空要素はトレースを受けさせない）
	SetActorEnableCollision(false);
}

AXGearLunaMater* AXGearLunaMater::Summon(UWorld* W, AXGearPawn* Quarry)
{
	if (!W || !Quarry)
	{
		return nullptr;
	}
	for (TActorIterator<AXGearLunaMater> It(W); It; ++It)
	{
		It->SetQuarry(Quarry, TEXT("再召喚"));
		return *It;
	}
	// 出現は**遠方**（docs/57 §3「遠方から泳いで来る」= 突然隣に湧かない）。
	// 🔴 v60 §2（不具合62 = Luna が見えない）: 固定 +X でなく**標的の正面**へ湧かせる。
	//   標的の視界（チェイスカムは機体の向き）に入る方向から泳いで来る = 「Luna が泳いで見える」。
	//   標的が静止で向きが取れない場合のみ +X にフォールバック。
	FVector Fwd = Quarry->GetActorForwardVector();
	Fwd.Z = 0.f;
	Fwd = Fwd.GetSafeNormal();
	if (Fwd.IsNearlyZero()) { Fwd = FVector(1.f, 0.f, 0.f); }
	const FVector At = Quarry->GetActorLocation()
		+ Fwd * (V57::LunaSpawnDistM * M2CM)
		+ FVector(0.f, 0.f, (V57::LunaAltMinM + V57::LunaAltMaxM) * 0.5f * M2CM);
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearLunaMater* L = W->SpawnActor<AXGearLunaMater>(
		AXGearLunaMater::StaticClass(), At, FRotator::ZeroRotator, SP);
	if (L)
	{
		L->QuarryPawn = Quarry;
	}
	return L;
}

void AXGearLunaMater::BeginPlay()
{
	Super::BeginPlay();
	USkeletalMesh* SK = LoadObject<USkeletalMesh>(nullptr, kLunaSK);
	UAnimSequence* Swim = LoadObject<UAnimSequence>(nullptr, kLunaSwim);
	if (SK)
	{
		Skel = NewObject<USkeletalMeshComponent>(this, TEXT("LunaSkel"));
		Skel->SetupAttachment(RootComponent);
		Skel->RegisterComponent();
		Skel->SetSkeletalMesh(SK);
		Skel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Skel->SetCastShadow(false);
		// 寸法は**実測バウンズから** conform（定数を信じない = 王の眼の取り違えの再発防止）
		// 🔴 v67b: conform は唯一の入口を通す（docs/56 §1l）。ルナは空を泳ぐので中心合わせ。
		XGearConformMesh(Skel, SK, V57::LunaSpanM, EXGearConformAnchor::Center, TEXT("LUNA"));
		if (Swim)
		{
			Skel->PlayAnimation(Swim, true);
			Skel->SetPlayRate(V57::LunaSwimRate);
		}
		bAssetOk = (Swim != nullptr);
	}
	// 眼の灯（琥珀 = 王の系譜。docs/57 §3「眼のモチーフ」）
	if (UPointLightComponent* Lit = NewObject<UPointLightComponent>(this, TEXT("LunaEye")))
	{
		Lit->SetupAttachment(RootComponent);
		Lit->RegisterComponent();
		Lit->SetRelativeLocation(FVector(0.f, 0.f, 0.6f * M2CM));
		Lit->SetIntensity(9000.f);
		Lit->SetAttenuationRadius(22.f * M2CM);
		Lit->SetLightColor(FLinearColor(1.0f, 0.72f, 0.30f).ToFColor(true));
		Lit->SetCastShadows(false);
		EyeLit = Lit;
	}
	// 🔴 [LUNA] 実在ゲート: 「召喚した」ではなく **rig とアニメが載ったか**を主張する
	//   （v39 §0 の系譜。rc=0 でも取り込まれていなかった前科が本版の §5 にすらある）
	UE_LOG(LogTemp, Warning,
	       TEXT("[LUNA] 出現: SK=%s swim=%s span=%.1fm 速度比 ×%.2f — 空中を泳いで追う"
	            "（管轄に縛られない = 王の直臣）%s"),
	       SK ? TEXT("✅") : TEXT("🔴 無い"), bAssetOk ? TEXT("✅") : TEXT("🔴 無い"),
	       V57::LunaSpanM, V57::LunaSpeedK,
	       (SK && bAssetOk) ? TEXT("") : TEXT("→ プロキシ挙動（見た目なしでも追跡と執行は成立）"));
}

void AXGearLunaMater::SetQuarry(AXGearPawn* NewQuarry, const TCHAR* Why)
{
	QuarryPawn = NewQuarry;
	State = ELunaState::Approach;
	if (Skel)
	{
		Skel->SetPlayRate(V57::LunaSwimRate);
	}
	UE_LOG(LogTemp, Warning, TEXT("[LUNA] 乗り換え → %s（%s）— 消えずに泳いで向かう"),
	       NewQuarry ? *NewQuarry->GetName() : TEXT("?"), Why);
}

void AXGearLunaMater::BeginDive()
{
	if (State == ELunaState::Dive)
	{
		return;
	}
	// 🔴 v188（docs/72 §3）: 標識モードは降下しない = 執行への入口を閉じる。
	//   呼ばれた事実は残す（黙って無視すると「なぜ執行されないのか」が追えない / silent skip 禁止）。
	if (bMarkerMode)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[LUNA] 降下要求を拒否（標識モード = 執行を撤廃・docs/72 §3）"));
		return;
	}
	State = ELunaState::Dive;
	if (Skel)
	{
		Skel->SetPlayRate(V57::LunaDiveRate);   // 突進 = swim の増速（専用モーション無し / §3）
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[LUNA] 🔴 降下開始（swim ×%.1f）— 猶予は尽きた"), V57::LunaDiveRate);
}

void AXGearLunaMater::Dismiss(const TCHAR* Why)
{
	UE_LOG(LogTemp, Log, TEXT("[LUNA] 退去（%s）"), Why);
	Destroy();
}

void AXGearLunaMater::Tick(float Dt)
{
	XGEAR_GT_SCOPE("LunaMater.Tick");
	Super::Tick(Dt);
	AXGearPawn* Q = QuarryPawn.Get();
	if (State == ELunaState::Leave)
	{
		LeaveT += Dt;
		AddActorWorldOffset(FVector(0.f, 0.f, 9.f * M2CM * Dt));   // 昇って消える
		if (LeaveT > 2.2f)
		{
			Dismiss(TEXT("執行完了"));
		}
		return;
	}
	// 🔴 v188: 標的の有効条件がモードで違う。
	//   執行モード（旧）= MARKED である間だけ追う（MARKED は執行の予告だった）
	//   標識モード（新）= **生きている 1 位**である間ずっと付く（MARKED は立たない）
	//   🔴 ここを `!Q->IsMarked()` のままにすると、標識モードでは毎 tick 即 return して
	//      ルナが**湧いたまま動かない**（= 在るが効かない / docs/56 類型 B）。
	const bool bQuarryOk = Q && !Q->IsDying() && (bMarkerMode ? !Q->bSessionFrozen : Q->IsMarked());
	if (!bQuarryOk)
	{
		// 標的が消えた/解除された。管理者（GameMode）が新標的をくれるまで漂う。
		return;
	}

	const FVector QLoc = Q->GetActorLocation();
	const float SpeedCm = FMath::Max(4.f, Q->VMaxEff()) * V57::LunaSpeedK * M2CM;

	// 🔴 v60 §2 [FEAT] Luna 可視の実描画検査（docs/56: 内部の出現ログでなく Ric 視点で見えるか）:
	//   標的が自機のとき、Luna のワールド位置を**スクリーン投影**し「画面内に居るか」を主張する。
	//   出現 SK✅ だけでは「在る」の証明であって「見える」の証明ではない（不具合62 の系統）。
	if (Q->IsPlayerControlled())
	{
		LunaSeeT += Dt;
		if (LunaSeeT >= 1.0f)
		{
			LunaSeeT = 0.f;
			if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
			{
				FVector2D SP(-1.f, -1.f), SPtop(-1.f, -1.f);
				int32 VX = 0, VY = 0;
				PC->GetViewportSize(VX, VY);
				const FVector C = GetActorLocation();
				const bool bProj = PC->ProjectWorldLocationToScreen(C, SP);
				// 🔴 v61 §2: 「見える」だけでなく**標的視点の占有 px**を測る（Ric が見る量）。
				//   本体の上端（+span）も投影し、画面上の高さ px を占有量とする。
				//   🔴 上端が画面上端より上（Y<0）でも**投影高さの絶対値**を採る = 大きく迫って
				//   画面からはみ出すほど占有大（旧: Y<0 で 0 とする穴で「大きいのに 0px」の誤検出）。
				const bool bTop = PC->ProjectWorldLocationToScreen(
					C + FVector(0, 0, V57::LunaSpanM * M2CM), SPtop);
				const float OccPx = (bProj && bTop) ? FMath::Abs(SP.Y - SPtop.Y) : 0.f;
				const bool bOn = bProj && SP.X >= 0.f && SP.X <= VX && SP.Y >= 0.f && SP.Y <= VY;
				const bool bBig = OccPx >= V57::LunaMinOccPx;   // 占有 px 閾値（Ric が見る量）
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] v61 §2 Luna 可視: 画面 (%.0f,%.0f)/(%d,%d) 距離 %.0fm **占有 %.0fpx** 状態 %s → %s"),
				       SP.X, SP.Y, VX, VY, FVector::Dist(C, QLoc) / M2CM, OccPx,
				       (State == ELunaState::Dive) ? TEXT("降下") : TEXT("接近"),
				       (bOn && bBig) ? TEXT("✅ 画面内 + 占有十分 = 泳ぐルナがはっきり見える")
				       : bOn          ? TEXT("△ 画面内だが小さい（占有不足）")
				                      : TEXT("🔴 画角外 = 見えない（不具合62）"));
			}
		}
	}

	if (State == ELunaState::Approach)
	{
		AltPhase += Dt * 0.7f;
		const float Alt = FMath::Lerp(V57::LunaAltMinM, V57::LunaAltMaxM,
		                              0.5f + 0.5f * FMath::Sin(AltPhase));
		// 🔴 v61 §2: 標的の**真上**でなく、視線方向（機体の前方）に**水平の保持距離**を置いて
		//   斜め前上に留まる。真上（低高度×至近）は前方チェイスカムの画角外 = 見えない（不具合62）。
		//   低高度 × 水平 12m で「斜め上を泳ぐ大きなルナ」が標的視点に大きく写る（占有 px を稼ぐ）。
		FVector FwdT = Q->GetActorForwardVector();
		FwdT.Z = 0.f;
		FwdT = FwdT.GetSafeNormal();
		if (FwdT.IsNearlyZero()) { FwdT = FVector(1.f, 0.f, 0.f); }
		const FVector Want = QLoc + FwdT * (V57::LunaHoldDistM * M2CM)
		                     + FVector(0.f, 0.f, Alt * M2CM);
		const FVector To = Want - GetActorLocation();
		const float Step = SpeedCm * Dt;
		AddActorWorldOffset(To.Size() <= Step ? To : To.GetSafeNormal() * Step);
	}
	else if (State == ELunaState::Dive)
	{
		// 降下 = 3 次元で標的へ直進（速度も突進側 = LunaDiveRate 比で上げる）
		const FVector To = QLoc - GetActorLocation();
		const float Step = SpeedCm * V57::LunaDiveRate * Dt;
		AddActorWorldOffset(To.Size() <= Step ? To : To.GetSafeNormal() * Step);
		if (FVector::Dist(GetActorLocation(), QLoc) <= V57::LunaDiveRM * M2CM)
		{
			// 🔴 v188: 標識モードならここへ来ない（BeginDive で閉じている）。
			//   二重に閉じるのは、将来 State を別経路から立てられても執行させないため。
			if (bMarkerMode)
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[LUNA] 🔴 標識モードで降下到達に来た（上流の欠陥）→ 執行せず退去"));
				State = ELunaState::Leave;
				LeaveT = 0.f;
				return;
			}
			// 🔴 執行 = 既存の死の入口（新しい死に方を作らない）。帰属は「王」= nullptr。
			UE_LOG(LogTemp, Warning, TEXT("[LUNA] 🔴 執行 → %s（降下到達）"), *Q->GetName());
			Q->ExecuteKill(nullptr, TEXT("製品:ルナ・マータ"));
			State = ELunaState::Leave;
			LeaveT = 0.f;
			if (Skel)
			{
				Skel->SetPlayRate(V57::LunaSwimRate);
			}
		}
	}
	// 向き = 進行方向（泳ぎの説得力。回頭は緩やか）
	const FVector Fwd = (QLoc - GetActorLocation()).GetSafeNormal2D();
	if (!Fwd.IsNearlyZero())
	{
		const FRotator Want(0.f, Fwd.Rotation().Yaw, 0.f);
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), Want, Dt, 3.5f));
	}
}
