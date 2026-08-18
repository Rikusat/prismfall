#include "XGearWarden.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "HAL/IConsoleManager.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "EngineUtils.h"                 // TActorIterator（v10 捕食: 最遅選定）
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "XGearF1GameMode.h"
#include "XGearGameMode.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"
#include "XGearVSGameMode.h"

using namespace XGearTuning;

extern int32 GXGearNaNResetCount;

// 🔴 設計変更2（Ric 所見 2026-08-16 / 蟲毒原理: 管轄は「入ると死ぬ場所」）:
// 1 = 管轄 Guardian の重撃は一撃執行（既定）。0 = 従来の 250 ダメージ + floor 生存へ戻す。
// 即死許容の条件（docs/02 §2b.2 v7.1）= 回避手段が複数（windup 1.2s 予告 / 隙 3.0s / 管轄外へ逃走）
// かつ予告が視認可能であること。理不尽と判明したら xgear.GuardianOneShot 0 で即時に戻せる。
// 適用は Guardian 重撃のみ — PE（Mob）の攻撃・機体同士の CLASH は不変（pvp_damage_floor 維持）。
static int32 GXGearGuardianOneShot = 1;
static FAutoConsoleVariableRef CVarXGearGuardianOneShot(
	TEXT("xgear.GuardianOneShot"), GXGearGuardianOneShot,
	TEXT("1 = territorial guardian heavy hit executes outright (default), 0 = legacy 250 dmg + floor"));

// 検証リグ専用（docs/25 §8d）: 1 = Guardian は索敵しない（巡回のみ）。
// 走行幾何の検収を Guardian の妨害から分離するためのスイッチ。実プレイ既定は 0
static int32 GXGearGuardianFreeze = 0;
static FAutoConsoleVariableRef CVarXGearGuardianFreeze(
	TEXT("xgear.GuardianFreeze"), GXGearGuardianFreeze,
	TEXT("rig only: 1 = guardians patrol but never acquire targets (lane-geometry acceptance)"));

AXGearWarden::AXGearWarden()
{
	PrimaryActorTick.bCanEverTick = true;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->SetCapsuleSize(300.f, 600.f);                       // 12m 体の概形（判定は距離ベース）
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Capsule->SetCollisionObjectType(ECC_WorldDynamic);
	Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);      // 物理押し合いなし（執行は距離判定）
	SetRootComponent(Capsule);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Capsule);
	Mesh->SetRelativeLocation(FVector(0.f, 0.f, -600.f));        // モデル原点（底面）を接地側へ
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
}

// F-1 の per-instance 上書き（0 = VSlice 既定 = XGearTuning 定数）
float AXGearWarden::PatrolR() const { return PatrolRadiusM > 0.f ? PatrolRadiusM : WardenPatrolRadiusM; }
float AXGearWarden::AggroR() const { return AggroRangeM > 0.f ? AggroRangeM : WardenAggroRangeM; }
// v12: 収束期の管轄拡大（docs/26 §7a Q1）。0 or 未設定は 1.0 = 従来どおり
static float GXGearJurMul = 1.f;
void XGearSetJurisdictionMul(float M) { GXGearJurMul = FMath::Max(1.f, M); }
float XGearGetJurisdictionMul() { return GXGearJurMul; }

float AXGearWarden::JurisdictionR() const
{
	return JurisdictionRadiusM > 0.f ? JurisdictionRadiusM * GXGearJurMul : 1e9f;
}

void AXGearWarden::BeginPlay()
{
	Super::BeginPlay();
	SetupSkeletal();   // v11: 資産があればスケルタルへ（無ければ現行のまま）
	LogRenderState(TEXT("起動時"));   // 不具合25: 全個体の描画状態を毎起動ログ（要求1）
	BaseZ = GetActorLocation().Z;
	const FVector D = GetActorLocation() - PatrolCenter;
	PatrolAngleRad = FMath::Atan2(D.Y, D.X);
	// 🔴 不具合12 検収: 管轄中心の突合材料（07 のログと座標一致を確認する）
	UE_LOG(LogTemp, Warning,
	       TEXT("[WARDEN] ACTIVE %s nest=(%.0f, %.0f)m patrolR=%.0fm chase=%.1fm/s territorial=%s jurisdictionR=%.0fm"),
	       *GetName(), PatrolCenter.X / M2CM, PatrolCenter.Y / M2CM, PatrolR(), WardenChaseMps,
	       bTerritorial ? TEXT("true") : TEXT("false"), JurisdictionRadiusM);

	// v9.2 機体ライト: Guardian = 紫（存在が遠距離から光で読める = 管轄の圧の可視化）
	if (AXGearGameMode::VisualV8Enabled(GetWorld()))
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this, TEXT("GuardGlow"));
		L->SetupAttachment(RootComponent);
		L->RegisterComponent();
		L->SetRelativeLocation(FVector(0, 0, 200.f));
		L->SetIntensity(VIS_GuardLightLm);
		L->SetAttenuationRadius(VIS_GuardLightRadM * M2CM);
		L->SetLightColor(FColor(170, 100, 255));
		L->SetCastShadows(false);
	}
}

// ---- v11 モーション再生（データ駆動 / docs/24 §7）------------------------------------
// 🔴 設計: **C++ にモーション名を持たない**。定義は Content/XGear/Data/guardian_motions.txt が
//    単一真実源で、ステート → モーションの割当も再生レートもそこで決まる。
//    資産が無ければ何もしない = 現行のプロシージャル挙動のまま（段階移行できる構造）。
static TArray<FXGearMotionDef> GXGearMotionTable;
static bool GXGearMotionTableLoaded = false;

static const TCHAR* WardenStateName(EWardenState S)
{
	switch (S)
	{
	case EWardenState::Patrol:  return TEXT("Patrol");
	case EWardenState::Detect:  return TEXT("Detect");
	case EWardenState::Chase:   return TEXT("Chase");
	case EWardenState::Attack:  return TEXT("Attack");
	case EWardenState::Recover: return TEXT("Recover");
	case EWardenState::Gaze:    return TEXT("Gaze");
	case EWardenState::Leap:    return TEXT("Leap");
	case EWardenState::Charge:  return TEXT("Charge");
	case EWardenState::Sweep:   return TEXT("Sweep");
	case EWardenState::Turn:    return TEXT("Turn");
	}
	return TEXT("?");
}

void AXGearWarden::LoadMotionTable()
{
	if (GXGearMotionTableLoaded)
	{
		return;
	}
	GXGearMotionTableLoaded = true;
	const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/guardian_motions.txt");
	TArray<FString> Lines;
	if (!FFileHelper::LoadFileToStringArray(Lines, *Path))
	{
		UE_LOG(LogTemp, Warning, TEXT("[ANIM] 定義表なし（%s）→ モーション無効・プロシージャル継続"), *Path);
		return;
	}
	for (const FString& Raw : Lines)
	{
		FString L = Raw.TrimStartAndEnd();
		if (L.IsEmpty() || L.StartsWith(TEXT("#")))
		{
			continue;
		}
		TArray<FString> C;
		L.ParseIntoArray(C, TEXT("|"), false);
		if (C.Num() < 8)
		{
			UE_LOG(LogTemp, Warning, TEXT("[ANIM] 🔴 定義行の列不足（8 列必要）: %s"), *L);
			continue;
		}
		FXGearMotionDef D;
		D.MotionId = C[0].TrimStartAndEnd();
		C[1].TrimStartAndEnd().ParseIntoArray(D.States, TEXT(","), true);
		for (FString& S : D.States)
		{
			S = S.TrimStartAndEnd();
		}
		D.bLoop = FCString::Atoi(*C[2].TrimStartAndEnd()) != 0;
		D.Rate = FCString::Atof(*C[3].TrimStartAndEnd());
		D.Blend = FCString::Atof(*C[4].TrimStartAndEnd());
		D.Priority = FCString::Atoi(*C[5].TrimStartAndEnd());
		D.bSuppressProcedural = FCString::Atoi(*C[6].TrimStartAndEnd()) != 0;
		D.bFitStateSec = FCString::Atoi(*C[7].TrimStartAndEnd()) != 0;
		// v11.2: 列 9〜11（speed_min | speed_max | speed_ref）は任意 = 旧 8 列の表もそのまま動く
		if (C.Num() >= 9)  { D.SpeedMin = FCString::Atof(*C[8].TrimStartAndEnd()); }
		if (C.Num() >= 10) { D.SpeedMax = FCString::Atof(*C[9].TrimStartAndEnd()); }
		if (C.Num() >= 11) { D.SpeedRef = FCString::Atof(*C[10].TrimStartAndEnd()); }
		GXGearMotionTable.Add(D);
	}
	UE_LOG(LogTemp, Warning, TEXT("[ANIM] 定義表 %d 行を読み込み（%s）"),
	       GXGearMotionTable.Num(), *Path);
}

void AXGearWarden::SetupSkeletal()
{
	LoadMotionTable();
	if (ModelKey.IsEmpty())
	{
		return;   // 個体キー未設定 = 旧経路（静的メッシュ）のまま
	}
	// 命名規約（docs/24 §7）: /Game/XGear/AI/<KEY>/skel/SK_<KEY>
	const FString SkelPath = FString(SkelAssetDir) + ModelKey + TEXT("/skel/SK_") + ModelKey
		+ TEXT(".SK_") + ModelKey;
	USkeletalMesh* SK = LoadObject<USkeletalMesh>(nullptr, *SkelPath);
	if (!SK)
	{
		UE_LOG(LogTemp, Log, TEXT("[ANIM] %s: スケルタル資産なし → 静的メッシュ + プロシージャル継続"),
		       *ModelKey);
		return;
	}
	SkelMesh = NewObject<USkeletalMeshComponent>(this, TEXT("SkelMesh"));
	SkelMesh->SetupAttachment(Capsule);
	SkelMesh->RegisterComponent();
	SkelMesh->SetSkeletalMesh(SK);
	SkelMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// v11.1 実測: アニメが実際に回り始めた回で 18.7ms → 36.7ms（53→27fps）。AI 生成メッシュは
	// 高密度で毎フレームのスキニングが重い。① 距離に応じて更新間隔を落とす（URO）
	// ② 描画されていない間はポーズを更新しない — 見た目に影響しない範囲の定石を入れる
	SkelMesh->bEnableUpdateRateOptimizations = true;   // UE5.7: setter は無くメンバー直指定
	SkelMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	// conform: raw 全高 ≈1.0 → 12.0m 帯（docs/00 §5g.2）。原点は足元基準なのでカプセル底へ
	const FVector Ext = SK->GetBounds().BoxExtent;
	const float RawH = FMath::Max(Ext.Z * 2.f, 1.f);
	const float S = (GuardHeightM * M2CM) / RawH;
	SkelMesh->SetWorldScale3D(FVector(S));
	SkelMesh->SetRelativeLocation(FVector(0.f, 0.f, -Capsule->GetScaledCapsuleHalfHeight()));

	// 🔴 不具合25 の防壁: **描画できないスケルタルで稼働させない**。
	//    ① 描画リソース（LOD）が無い ② bounds が異常 ③ スケルタル Nanite なのにエンジン側が
	//    スキンド Nanite を許可していない（この組み合わせで**完全に透明**になる = 実測）
	FString Reject;
	if (const FSkeletalMeshRenderData* RD = SK->GetResourceForRendering())
	{
		if (RD->LODRenderData.Num() == 0)
		{
			Reject = TEXT("描画リソース（LOD）が空");
		}
	}
	else
	{
		Reject = TEXT("描画リソースが無い（GetResourceForRendering = null）");
	}
	if (Reject.IsEmpty() && (RawH < 20.f || RawH > 20000.f))
	{
		Reject = FString::Printf(TEXT("bounds 異常（raw 高 %.2fm）"), RawH / M2CM);
	}
	if (Reject.IsEmpty() && SK->GetNaniteSettings().bEnabled)
	{
		static const IConsoleVariable* CVarSkinnedNanite =
			IConsoleManager::Get().FindConsoleVariable(TEXT("r.Nanite.AllowSkinnedMeshes"));
		const int32 Allow = CVarSkinnedNanite ? CVarSkinnedNanite->GetInt() : -1;
		if (Allow == 0)
		{
			Reject = TEXT("スケルタル Nanite だが r.Nanite.AllowSkinnedMeshes=0（描画されない）");
		}
	}
	if (!Reject.IsEmpty())
	{
		// 静的メッシュへ自動退避（見えない敵が稼働する状態を作らない）
		SkelMesh->SetVisibility(false);
		SkelMesh->SetHiddenInGame(true);
		bSkeletal = false;
		CurMotionId.Empty();
		bMotionSuppress = false;
		UE_LOG(LogTemp, Error,
		       TEXT("[ANIM] 🔴 %s スケルタル退避: %s → **静的メッシュ + プロシージャルで稼働**"
		            "（透明な Guardian を作らないため）"),
		       *ModelKey, *Reject);
		LogRenderState(TEXT("スケルタル退避後"));
		return;
	}

	// 🔴 不具合25 の真因（Ric 実走ログ `Waiting for skinned assets to be ready 0/1
	//    (SK_SEN_CRUSHER_WARDEN)` が証拠）: 巨大メッシュは**コンパイル中でも LoadObject が成功する**。
	//    その状態で静的メッシュを隠すと **数分にわたり完全に透明**になる（= 見えない敵に殺される）。
	//    → 準備できるまで静的メッシュを見せたまま待ち、Tick で入れ替える。
	if (SK->IsCompiling())
	{
		PendingSkel = SK;
		SkelWaitSec = 0.f;
		SkelMesh->SetVisibility(false);
		SkelMesh->SetHiddenInGame(true);
		bSkeletal = false;
		UE_LOG(LogTemp, Warning,
		       TEXT("[ANIM] %s スケルタルはまだコンパイル中 → **静的メッシュのまま待機**"
		            "（透明な Guardian を作らない）"),
		       *ModelKey);
		LogRenderState(TEXT("スケルタル待機中"));
		return;
	}
	Mesh->SetHiddenInGame(true);
	Mesh->SetVisibility(false);
	bSkeletal = true;
	UE_LOG(LogTemp, Warning,
	       TEXT("[ANIM] %s スケルタル化 OK（SK=%s / skeleton=%s / raw高 %.2fm → ×%.2f = %.1fm / "
	            "静的メッシュは非表示）"),
	       *ModelKey, *SK->GetName(),
	       SK->GetSkeleton() ? *SK->GetSkeleton()->GetName() : TEXT("🔴 なし"),
	       RawH / M2CM, S, GuardHeightM);
	PlayMotionForState(State);
	LogRenderState(TEXT("スケルタル化直後"));
}

// 🔴 不具合25（v12.1 / Ric 実走録画）: GUARDIAN のネームプレートだけが空中に出て、メッシュが無かった。
//    「見えない敵に殺される」は §2b.2 の予告なき即死に該当し**理不尽**（蟲毒ではない）。
//    → 起動時に**実際に描画される物**をログへ出し、機械判定できるようにする。
// 不具合25: コンパイルが終わったら静的 → スケルタルへ入れ替える（透明な瞬間を作らない）
void AXGearWarden::TrySwapToSkeletal()
{
	USkeletalMesh* SK = PendingSkel.Get();
	if (!SK || !SkelMesh)
	{
		return;
	}
	SkelWaitSec += 0.25f;
	if (SK->IsCompiling())
	{
		if (FMath::IsNearlyZero(FMath::Fmod(SkelWaitSec, 5.f), 0.13f))
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[ANIM] %s スケルタル待機 %.0fs（静的メッシュで稼働中 = 透明ではない）"),
			       *ModelKey, SkelWaitSec);
		}
		return;
	}
	PendingSkel = nullptr;
	SkelMesh->SetVisibility(true);
	SkelMesh->SetHiddenInGame(false);
	Mesh->SetHiddenInGame(true);
	Mesh->SetVisibility(false);
	bSkeletal = true;
	UE_LOG(LogTemp, Warning,
	       TEXT("[ANIM] %s スケルタル準備完了（待機 %.1fs）→ 入れ替え"), *ModelKey, SkelWaitSec);
	PlayMotionForState(State);
	LogRenderState(TEXT("スケルタル入れ替え後"));
}

// 不具合26: 予告姿勢は「今表示しているメッシュ」に効かせる（静的/スケルタルのどちらでも）
void AXGearWarden::SetBodyOffset(const FVector& Rel)
{
	const FVector Delta = Rel - FVector(0.f, 0.f, -600.f);   // 基準姿勢からのズレ = 予告の大きさ
	if (bSkeletal && SkelMesh)
	{
		SkelMesh->SetRelativeLocation(Rel);
	}
	else if (Mesh)
	{
		Mesh->SetRelativeLocation(Rel);
	}
	// 予告が「どちらのメッシュに」「どれだけ」効いたかを機械証明する（不具合26 = 予告が出ていなかった）
	if (!Delta.IsNearlyZero(1.f) && FMath::Abs(Delta.Size() - LastTellSize) > 15.f)
	{
		LastTellSize = Delta.Size();
		UE_LOG(LogTemp, Warning,
		       TEXT("[GRD] %s 予告姿勢 %s へ適用（前後 %.0fcm / 上下 %.0fcm / state=%s）"),
		       *ModelKey, (bSkeletal && SkelMesh) ? TEXT("スケルタル") : TEXT("静的メッシュ"),
		       Delta.X, Delta.Z, WardenStateName(State));
	}
	else if (Delta.IsNearlyZero(1.f))
	{
		LastTellSize = 0.f;
	}
}

void AXGearWarden::LogRenderState(const TCHAR* Why) const
{
	const UMeshComponent* Shown = nullptr;
	FString MeshPath = TEXT("なし");
	FString Kind = TEXT("none");
	bool bNanite = false;
	if (SkelMesh && SkelMesh->GetSkeletalMeshAsset() && SkelMesh->IsVisible())
	{
		Shown = SkelMesh;
		Kind = TEXT("SkeletalMesh");
		MeshPath = SkelMesh->GetSkeletalMeshAsset()->GetPathName();
		bNanite = SkelMesh->GetSkeletalMeshAsset()->GetNaniteSettings().bEnabled;
	}
	else if (Mesh && Mesh->GetStaticMesh() && Mesh->IsVisible())
	{
		Shown = Mesh;
		Kind = TEXT("StaticMesh");
		MeshPath = Mesh->GetStaticMesh()->GetPathName();
	}
	const FVector L = GetActorLocation();
	// 🔴 不具合26: 旧実装は「アクタ原点からの高さ」を出しており、12m の個体が **6.1m** と表示されて
	//    設計値との乖離に見えた（実際はカプセル半高 6m の分だけ原点が持ち上がっているだけ）。
	//    → **足元から頭頂までの全高**を出す（設計値 12.0m と直接比較できる）
	const float FootZ = L.Z - Capsule->GetScaledCapsuleHalfHeight();
	const float TopM = (VisibleTopZCm() - FootZ) / M2CM;
	const FString Anim = CurMotionId.IsEmpty() ? FString(TEXT("none")) : CurMotionId;
	if (!Shown)
	{
		// ここに来る = 透明。稼働させてはいけない状態
		UE_LOG(LogTemp, Error,
		       TEXT("[GRD] %s mesh=🔴なし visible=f 全高=%.1fm location=(%.0f, %.0f, %.0f)m anim=%s"
		            " — **透明な Guardian**（%s）"),
		       *ModelKey, TopM, L.X / M2CM, L.Y / M2CM, L.Z / M2CM, *Anim, Why);
		return;
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[GRD] %s mesh=%s:%s visible=t 全高=%.1fm（設計 12.0m）location=(%.0f, %.0f, %.0f)m anim=%s"
	            " nanite=%s（%s）"),
	       *ModelKey, *Kind, *MeshPath, TopM, L.X / M2CM, L.Y / M2CM, L.Z / M2CM, *Anim,
	       bNanite ? TEXT("t") : TEXT("f"), Why);
}

// ネームプレート高: **実際に見えているメッシュの上端**を返す（bounds 異常時は設計値へ退避）
float AXGearWarden::VisibleTopZCm() const
{
	const UMeshComponent* Shown =
		(SkelMesh && SkelMesh->GetSkeletalMeshAsset() && SkelMesh->IsVisible())
			? static_cast<const UMeshComponent*>(SkelMesh)
			: ((Mesh && Mesh->GetStaticMesh() && Mesh->IsVisible())
			       ? static_cast<const UMeshComponent*>(Mesh) : nullptr);
	const float FallbackTop = GetActorLocation().Z + GuardHeightM * M2CM;
	if (!Shown)
	{
		return FallbackTop;
	}
	const FBoxSphereBounds B = Shown->Bounds;
	const float Top = B.Origin.Z + B.BoxExtent.Z;
	const float HM = (Top - GetActorLocation().Z) / M2CM;
	// 0.5m 未満 / 60m 超は異常（メッシュ未ロード・スケール事故）→ 設計値へ退避
	return (HM > 0.5f && HM < 60.f) ? Top : FallbackTop;
}

float AXGearWarden::FrozenSecFor(EWardenState S) const
{
	// 🔴 凍結値にモーションの尺を合わせる（逆はしない / docs/24 §6）
	switch (S)
	{
	case EWardenState::Detect:  return WardenDetectSec;
	case EWardenState::Attack:  return WardenWindupSec;
	case EWardenState::Recover: return bTerritorial ? FMath::Max(WardenRecoverSec, F1GuardHeavyCdSec)
	                                                : WardenRecoverSec;
	case EWardenState::Gaze:    return GRD_GazeSec;
	case EWardenState::Leap:    return GRD_LeapCrouchSec + GRD_LeapAirSec;
	case EWardenState::Charge:  return GRD_ChargeBraceSec;
	case EWardenState::Sweep:   return GRD_SweepTurnSec;
	case EWardenState::Turn:    return GRD_TurnSec;     // v11.2（凍結値ではない新設 CFG）
	default:                    return 0.f;
	}
}

void AXGearWarden::PlayMotionForState(EWardenState S)
{
	if (!bSkeletal || !SkelMesh)
	{
		return;
	}
	const FString StateName = WardenStateName(S);
	// 実測速度を使う（GetVelocity() は 0 のまま = v11.2 実測）
	const float SpeedMps = FMath::Max(MeasuredMps, GetVelocity().Size2D() / M2CM);
	const FXGearMotionDef* Best = nullptr;
	int32 BestScore = -1;
	for (const FXGearMotionDef& D : GXGearMotionTable)
	{
		const bool bExact = D.States.ContainsByPredicate(
			[&StateName](const FString& X) { return X.Equals(StateName, ESearchCase::IgnoreCase); });
		const bool bWild = D.States.Contains(TEXT("*"));
		if (!bExact && !bWild)
		{
			continue;
		}
		// v11.2 速度条件（歩き↔走り）。範囲外は候補から外す
		if ((D.SpeedMin >= 0.f && SpeedMps < D.SpeedMin) || (D.SpeedMax >= 0.f && SpeedMps > D.SpeedMax))
		{
			continue;
		}
		// 完全一致は既定（*）より常に優先。同種なら priority。
		// + 再生中のモーションに下駄を履かせる = 閾値の重なり帯がそのままヒステリシスになる
		const int32 Score = (bExact ? 10000 : 0) + D.Priority
			+ (D.MotionId == CurMotionId ? 50 : 0);
		if (Score > BestScore)
		{
			BestScore = Score;
			Best = &D;
		}
	}
	if (!Best)
	{
		return;   // 定義が無いステート = プロシージャルのまま（フォールバック）
	}
	const FString AnimPath = FString(SkelAssetDir) + ModelKey + TEXT("/skel/A_") + ModelKey
		+ TEXT("_") + Best->MotionId + TEXT(".A_") + ModelKey + TEXT("_") + Best->MotionId;
	UAnimSequence* Anim = LoadObject<UAnimSequence>(nullptr, *AnimPath);
	if (!Anim)
	{
		UE_LOG(LogTemp, Warning, TEXT("[ANIM] 🔴 %s: クリップが無い（%s）→ この状態はプロシージャル"),
		       *StateName, *AnimPath);
		return;
	}
	// 🔴 不具合23（2026-08-17）: スケルトン未紐付けのクリップは PlayAnimation が**黙って何もしない**。
	//    「再生した」と言えてしまう silent pass の温床なので、ここで拒否して理由をログに出す。
	USkeleton* AnimSkel = Anim->GetSkeleton();
	USkeletalMesh* SkAsset = SkelMesh->GetSkeletalMeshAsset();
	USkeleton* MeshSkel = SkAsset ? SkAsset->GetSkeleton() : nullptr;
	if (!AnimSkel || (MeshSkel && AnimSkel != MeshSkel))
	{
		UE_LOG(LogTemp, Error,
		       TEXT("[ANIM] 🔴 %s state=%s: クリップのスケルトンが %s（メッシュ側 %s）— "
		            "12 の二段インポートが通っていない。プロシージャルへ退避する"),
		       *ModelKey, *StateName,
		       AnimSkel ? *AnimSkel->GetName() : TEXT("なし(nullptr)"),
		       MeshSkel ? *MeshSkel->GetName() : TEXT("なし"));
		bMotionSuppress = false;      // プロシージャル演出を戻す（棒立ちにしない）
		CurMotionId.Empty();
		return;
	}
	float Rate = Best->Rate;
	const float Dur = Anim->GetPlayLength();
	if (Best->bFitStateSec)
	{
		const float TargetSec = FrozenSecFor(S);
		Rate = (TargetSec > 0.01f && Dur > 0.01f) ? (Dur / TargetSec) : Best->Rate;   // 凍結値へフィット
	}
	else if (Best->SpeedRef > 0.01f)
	{
		// v11.2: 速度比フィット（歩幅と地面速度を合わせる。基準速度で rate=1.0）
		Rate = FMath::Clamp(SpeedMps / Best->SpeedRef, 0.35f, 2.5f) * Best->Rate;
	}
	if (Best->MotionId == CurMotionId)
	{
		// 同じモーションなら**再生し直さない**（速度で変わるのはレートだけ）
		if (!FMath::IsNearlyEqual(Rate, CurMotionRate, 0.02f))
		{
			SkelMesh->SetPlayRate(Rate);
			CurMotionRate = Rate;
		}
		// v11.2 計測の穴を塞ぐ: ここで return するとステートが変わっても [ANIM] が出ず、
		// 「Chase に入ったのか」がログから判定できなかった（実測）→ 状態が変わった時は 1 行残す
		if (S != LoggedState)
		{
			LoggedState = S;
			UE_LOG(LogTemp, Warning,
			       TEXT("[ANIM] %s state=%s motion=%s（継続）rate=%.2f v=%.1fm/s"),
			       *ModelKey, *StateName, *Best->MotionId, Rate, SpeedMps);
		}
		return;
	}
	LoggedState = S;
	SkelMesh->PlayAnimation(Anim, Best->bLoop);
	SkelMesh->SetPlayRate(Rate);
	bMotionSuppress = Best->bSuppressProcedural;
	CurMotionId = Best->MotionId;
	CurMotionRate = Rate;
	ProofT = 0.f;                    // 切替ごとに再生証明を測り直す
	ProofPrev = FVector::ZeroVector;
	ProofBone = NAME_None;
	UE_LOG(LogTemp, Warning,
	       TEXT("[ANIM] %s state=%s motion=%s 尺%.2fs rate=%.2f loop=%d fit=%d 抑制=%d v=%.1fm/s"),
	       *ModelKey, *StateName, *Best->MotionId, Dur, Rate, Best->bLoop ? 1 : 0,
	       Best->bFitStateSec ? 1 : 0, bMotionSuppress ? 1 : 0, SpeedMps);
}

// v11.2: 速度連動モーションの再評価（歩き↔走りをデータ駆動の速度条件で切り替える）。
// 同一モーションならレートだけ更新するので、毎回呼んでも再生は途切れない。
void AXGearWarden::UpdateMotionTick(float Dt)
{
	if (!bSkeletal || !SkelMesh)
	{
		return;
	}
	MotionEvalT += Dt;
	if (MotionEvalT < ANIM_EvalSec)
	{
		return;
	}
	MotionEvalT = 0.f;
	PlayMotionForState(State);
}

// 不具合25: コンパイル待ちの入れ替えは bSkeletal でなくても回す必要がある（Tick から直接）

// v11.2: 背後扇の判定（docs/24 §8）。前方は即 aggro・背後は振り返りを挟む非対称の土台。
bool AXGearWarden::IsInRearSector(const AActor* A) const
{
	if (!A)
	{
		return false;
	}
	const FVector D = A->GetActorLocation() - GetActorLocation();
	const FVector F = GetActorForwardVector();
	const float Bearing = FMath::RadiansToDegrees(FMath::Acos(
		FMath::Clamp(FVector(F.X, F.Y, 0.f).GetSafeNormal() | FVector(D.X, D.Y, 0.f).GetSafeNormal(),
		             -1.f, 1.f)));
	return Bearing > GRD_RearHalfDeg;
}

// v11.1（不具合23）: 「モーションが本当に動いているか」の機械証明。
// 見た目の主張ではなく**ボーンの実移動量**をログに出す（docs/13 §11 = 実写スクショは証明にならない）。
void AXGearWarden::ProveMotionTick(float Dt)
{
	if (!bSkeletal || !SkelMesh || CurMotionId.IsEmpty())
	{
		return;
	}
	if (!SkelMesh->WasRecentlyRendered(0.5f))
	{
		// 描画されていない間はポーズを更新しない設定なので、静止を「異常」と誤判定しない
		ProofT = 0.f;
		ProofBone = NAME_None;
		return;
	}
	if (ProofBone.IsNone())
	{
		const int32 N = SkelMesh->GetNumBones();
		for (int32 i = 0; i < N; ++i)
		{
			if (SkelMesh->GetBoneName(i).ToString().Contains(TEXT("Head")))
			{
				ProofBone = SkelMesh->GetBoneName(i);
				break;
			}
		}
		if (ProofBone.IsNone() && N > 0)
		{
			ProofBone = SkelMesh->GetBoneName(FMath::Min(N - 1, 8));
		}
		if (ProofBone.IsNone())
		{
			return;
		}
		ProofPrev = SkelMesh->GetSocketTransform(ProofBone, RTS_Component).GetLocation();
	}
	ProofT += Dt;
	if (ProofT < ANIM_ProofSec)
	{
		return;
	}
	ProofT = 0.f;
	const FVector Now = SkelMesh->GetSocketTransform(ProofBone, RTS_Component).GetLocation();
	const float Mm = (Now - ProofPrev).Size() * 10.f;    // cm → mm（ローカル空間 = スケール非依存）
	ProofPrev = Now;
	ProofMaxMm = FMath::Max(ProofMaxMm, Mm);
	// モーションごとに初回の合格を必ず 1 行残す（4 種すべてを機械判定できるように）
	if (Mm > ANIM_ProofMinMm && !ProvenMotions.Contains(CurMotionId))
	{
		ProvenMotions.Add(CurMotionId);
		UE_LOG(LogTemp, Warning,
		       TEXT("[ANIM] 再生検証 %s motion=%s bone=%s Δ=%.1fmm/%.1fs → 実際に動いている（初回）"),
		       *ModelKey, *CurMotionId, *ProofBone.ToString(), Mm, ANIM_ProofSec);
	}
	if (ProofCount++ < ANIM_ProofLogs)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[ANIM] 再生検証 %s motion=%s bone=%s Δ=%.1fmm/%.1fs 最大=%.1fmm %s"),
		       *ModelKey, *CurMotionId, *ProofBone.ToString(), Mm, ANIM_ProofSec, ProofMaxMm,
		       ProofMaxMm > ANIM_ProofMinMm ? TEXT("→ 実際に動いている")
		                                    : TEXT("🔴 静止 = モーションが効いていない"));
	}
}

AXGearPawn* AXGearWarden::FindTarget() const
{
	if (GXGearGuardianFreeze)
	{
		return nullptr;   // 検証リグ: 索敵停止（巡回・演出は生きたまま）
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P || P->IsImmune() || P->IsDying() || P->bSessionFrozen)   // 凍結中は狙わない（不具合16 終了画面）
	{
		return nullptr;
	}
	if (bTerritorial)
	{
		// F-1: 管轄内なら非失速者にも aggro（docs/16 §3.2。攻撃は重撃 — 執行は VULNERABLE のみ）。
		// 🔴 不具合12 修正: 旧実装は「Warden との距離 ≤ AggroR」も要求していたため、巡回位相が
		// 遠い側だと侵入に無反応だった（Warden_0/2 の症状）。管轄 = Guardian の縄張りなのだから
		// **侵入判定は巣との距離のみ**で成立させる（Warden は歩いて向かう）。AggroR は非管轄用に残す。
		const float DistNest = FVector::Dist2D(P->GetActorLocation(), PatrolCenter) / M2CM;
		return DistNest <= JurisdictionR() ? P : nullptr;
	}
	return P->IsVulnerable() ? P : nullptr;
}

// ---- v10 捕食機動（docs/24）--------------------------------------------------------
AXGearPawn* AXGearWarden::FindSlowestInJurisdiction() const
{
	// §1: 管轄内で最も遅い個体（プレイヤー + 徘徊機体）を狩る = 捕食者の文法。
	// 「速さ = 安全」ではなく「相対的に遅い者が死ぬ」（蟲毒）
	if (GXGearGuardianFreeze)
	{
		return nullptr;
	}
	AXGearPawn* Best = nullptr;
	float BestV = 1e18f;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsImmune() || P->IsDying() || P->bSessionFrozen)
		{
			continue;
		}
		if (FVector::Dist2D(P->GetActorLocation(), PatrolCenter) / M2CM > JurisdictionR())
		{
			continue;
		}
		// v13 E-1: 寄生されている個体は「弱った獲物の匂い」= 実効速度を下げて優先的に狙わせる
		const float V = (P->GetVelocity().Size2D() / M2CM) / P->ParasiteHateMul();
		if (V < BestV)
		{
			BestV = V;
			Best = P;
		}
	}
	return Best;
}

void AXGearWarden::ApplyHeavyTo(AXGearPawn* T, const TCHAR* Why)
{
	// 重撃適用の共通化（ATTACK 叩きつけ / 跳躍着地 / 突進 / 薙ぎ）。条件系 a〜e・凍結値は不変
	if (!T || T->IsImmune() || T->IsDying())
	{
		return;
	}
	const bool bInCombat = T->IsInCombat();
	if (T->IsVulnerable())
	{
		UE_LOG(LogTemp, Warning, TEXT("[GRD] %s %s 命中 → 執行（VULNERABLE）"), *GetName(), Why);
		T->ExecuteKill(this);
		return;
	}
	if (!bTerritorial)
	{
		return;
	}
	if (GXGearGuardianOneShot)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GRD] %s %s 命中 → 一撃執行"), *GetName(), Why);
		if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
		{
			F1->NotifyHeavy(true, bInCombat, /*bOneShotKill=*/true);
		}
		T->ExecuteKill(this);
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("[GRD] %s %s 命中 → 重撃 %.0f"), *GetName(), Why, F1GuardHeavyHitHp);
		T->TakeClashDamage(F1GuardHeavyHitHp);
		T->ApplyClashKnockback((T->GetActorLocation() - GetActorLocation()).GetSafeNormal2D(),
		                       F1GuardHeavyKbMps);
		if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
		{
			F1->NotifyHeavy(true, bInCombat);
		}
	}
}

bool AXGearWarden::TargetLost(AXGearPawn* T, float DistM) const
{
	if (!T || T->IsImmune() || T->IsDying() || T->bSessionFrozen)
	{
		return true;
	}
	if (bTerritorial)
	{
		// 境界 deaggro: 対象が管轄外へ出たら追わない（境界ダンス・釣り出しの土台）
		const float DistNest = FVector::Dist2D(T->GetActorLocation(), PatrolCenter) / M2CM;
		return DistNest > JurisdictionR() || DistM > WardenDeaggroRangeM;
	}
	return !T->IsVulnerable() || DistM > WardenDeaggroRangeM;
}

void AXGearWarden::SetState(EWardenState NewState)
{
	if (State == NewState)
	{
		return;
	}
	State = NewState;
	StateTimer = 0.f;
	PlayMotionForState(NewState);   // v11: ステート遷移でモーションを切り替え（定義が無ければ無変化）
	// 🔴 v11.2 実測のクラッシュ: ここに**ステート名の固定配列（9 要素）**が重複定義されていて、
	//    10 番目に Turn を足した瞬間に**範囲外読み → ACCESS_VIOLATION**（書式化中に落ちる）。
	//    → 単一真実源 `WardenStateName()` に統一。以後ステートを足しても壊れない。
	UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s state=%s"), *GetName(),
	       *FString(WardenStateName(NewState)).ToUpper());   // 従来の大文字表記を維持
}

float AXGearWarden::GroundZCm(float XCm, float YCm) const
{
	FHitResult Hit;
	FCollisionQueryParams P(SCENE_QUERY_STAT(WardenGround), false, this);
	if (GetWorld()->LineTraceSingleByChannel(Hit, FVector(XCm, YCm, GetActorLocation().Z + 3000.f),
	                                         FVector(XCm, YCm, GetActorLocation().Z - 6000.f),
	                                         ECC_Visibility, P))
	{
		return Hit.ImpactPoint.Z;
	}
	return BaseZ - 600.f;   // 未ヒット: スポーン基準へ（カプセル半高 600 を差し戻す）
}

void AXGearWarden::MoveTowards(const FVector& TargetLoc, float SpeedMps, float Dt)
{
	// v10.1: 硬直ホバーの卒業（参照 = target_play 6〜15s の歩容）。
	// ①旋回はレート制限 + 方向差が大きい間は「体を回してから進む」 ②加減速カーブ（スナップ禁止）
	// ③bob + ロール + 重心の左右移動 ④footfall = 砂塵 VFX + 近距離の微カメラ振動（製品表現）
	// v11: モーション再生中は二重演出を避ける（bob/ロール/重心移動を抑制。足音 VFX は維持）
	const float ProcK = bMotionSuppress ? 0.f : 1.f;
	FVector Dir = TargetLoc - GetActorLocation();
	Dir.Z = 0.f;
	float WantSpeed = SpeedMps;
	if (!Dir.IsNearlyZero())
	{
		const float WantYaw = Dir.Rotation().Yaw;
		const float CurYaw = GetActorRotation().Yaw;
		const float DYaw = FMath::Abs(FMath::FindDeltaAngleDegrees(CurYaw, WantYaw));
		if (DYaw > GND_GuardTurnFirstDeg)
		{
			WantSpeed = SpeedMps * 0.15f;   // 体を回してから進む
		}
		const float NewYaw = FMath::FixedTurn(CurYaw, WantYaw, GND_GuardTurnDeg * Dt);
		SetActorRotation(FRotator(0.f, NewYaw, GND_GuardSwayDeg * FMath::Sin(WalkPhase) * ProcK));
	}
	CurSpeedMps = FMath::FInterpConstantTo(CurSpeedMps, WantSpeed, Dt, GND_GuardAccel);
	// 進行は「体の向き」へ（Dir 直進ではない = 旋回遅延が画になる）
	const FVector Fwd = FRotator(0.f, GetActorRotation().Yaw, 0.f).Vector();
	const FVector Step = Fwd * CurSpeedMps * M2CM * Dt;
	FVector NewLoc = GetActorLocation() + Step;
	WalkPhase += (Step.Size2D() / M2CM) / GND_GuardStrideM * PI;
	const float Bob = GND_GuardBobM * M2CM * FMath::Abs(FMath::Sin(WalkPhase)) * ProcK;
	// 重心の左右移動（footfall のリズム = 歩行の説得力）
	const FVector Side = FRotator(0.f, GetActorRotation().Yaw + 90.f, 0.f).Vector();
	NewLoc += Side * GND_GuardShiftM * M2CM * FMath::Sin(WalkPhase)
		* FMath::Min(CurSpeedMps / 3.f, 1.f) * ProcK;
	NewLoc.Z = GroundZCm(NewLoc.X, NewLoc.Y) + 600.f + Bob;   // カプセル半高 600
	SetActorLocation(NewLoc);
	const int32 StepCount = int32(WalkPhase / PI);
	if (StepCount != LastStepCount)
	{
		LastStepCount = StepCount;
		// footfall（製品表現）: 近距離のみ砂塵 + 微振動。デバッグ円は F1 トグル内
		APlayerController* PC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* Player = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
		const float PDistM = Player
			? FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) / M2CM : 1e9f;
		if (PDistM < GRD_StepFxM)
		{
			AXGearShardBurst::SpawnBurst(GetWorld(),
				FVector(NewLoc.X, NewLoc.Y, NewLoc.Z - 560.f),
				FLinearColor(0.35f, 0.18f, 0.65f), 0.4f);
		}
		if (Player && PDistM < GRD_StepShakeM)
		{
			Player->TriggerImpactShake(0.10f);
		}
		if (AXGearGameMode::DebugHudEnabled())
		{
			const FVector Foot(NewLoc.X, NewLoc.Y, NewLoc.Z - 600.f + 8.f);
			DrawDebugCircle(GetWorld(), Foot, GND_GuardFootRingM * M2CM, 28,
			                FColor(150, 90, 255), false, 0.35f, 0, 5.f,
			                FVector(1, 0, 0), FVector(0, 1, 0), false);
		}
	}
}

void AXGearWarden::GuardAgainstNaN()
{
	const FVector L = GetActorLocation();
	if (L.ContainsNaN() || L.SizeSquared2D() > FMath::Square(2000.f * M2CM))
	{
		++GXGearNaNResetCount;
		UE_LOG(LogTemp, Warning, TEXT("[WARDEN] NaN/逸脱を検知しリセット loc=%s (累計 %d)"),
		       *L.ToString(), GXGearNaNResetCount);
		SetActorLocation(PatrolCenter + FVector(PatrolR() * M2CM, 0.f, BaseZ));
		SetState(EWardenState::Patrol);
	}
}

void AXGearWarden::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Dt = FMath::Min(DeltaSeconds, MaxSimDt);   // D-3 安定化パターン
	StateTimer += Dt;
	// v11.2: 実測速度（GetVelocity() は SetActorLocation 移動では 0 のまま = 実測で確認）
	{
		const FVector NowLoc = GetActorLocation();
		if (!PrevLoc.IsNearlyZero())
		{
			const float Inst = (Dt > 0.001f) ? (FVector::Dist2D(NowLoc, PrevLoc) / M2CM / Dt) : 0.f;
			MeasuredMps = FMath::FInterpTo(MeasuredMps, Inst, Dt, 6.f);   // 平滑化（歩幅のばたつき防止）
		}
		PrevLoc = NowLoc;
	}
	ProveMotionTick(Dt);          // v11.1: モーションが実際に動いているかの機械証明
	UpdateMotionTick(Dt);         // v11.2: 速度連動（歩き↔走り）の再評価
	if (PendingSkel.IsValid())
	{
		MotionEvalT = 0.f;
		TrySwapToSkeletal();      // 不具合25: 準備できたら静的 → スケルタルへ
	}

	AXGearPawn* Candidate = FindTarget();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* Player = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	const float DistM = Player ? FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) / M2CM : 1e9f;
	const float MyDistNest = FVector::Dist2D(GetActorLocation(), PatrolCenter) / M2CM;

	// 不具合12: 2秒ごとの距離デバッグ（プレイヤー座標との突合を機械可能に）
	DebugLogTimer += Dt;
	if (DebugLogTimer >= 2.f && Player)
	{
		DebugLogTimer = 0.f;
		const float PDistNest = FVector::Dist2D(Player->GetActorLocation(), PatrolCenter) / M2CM;
		UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s dbg state=%d 自機→巣=%.0fm 自機→Warden=%.0fm 管轄内=%s"),
		       *GetName(), static_cast<int32>(State), PDistNest, DistM,
		       PDistNest <= JurisdictionR() ? TEXT("YES") : TEXT("no"));
	}

	// ---- v10 捕食（docs/24 §1〜2 / bTerritorial のみ = VSlice 不変） ------------------
	// 0.5s ごとに「管轄内で最も遅い個体」を再選定。切替はヒステリシス（現対象の 80% 未満）
	// + 凝視 1.5s（狙われた側が分かる）。追跡系状態でのみ働く（技の最中は固定）
	if (bTerritorial)
	{
		MoveCd -= Dt;
		SelectT += Dt;
		if (SelectT >= GRD_SelectSec
		    && (State == EWardenState::Patrol || State == EWardenState::Detect
		        || State == EWardenState::Chase || State == EWardenState::Gaze))
		{
			SelectT = 0.f;
			AXGearPawn* Slow = FindSlowestInJurisdiction();
			AXGearPawn* Cur = Target.Get();
			if (Slow && Slow != Cur)
			{
				const float Vs = Slow->GetVelocity().Size2D() / M2CM;
				const float Vc = Cur ? Cur->GetVelocity().Size2D() / M2CM : 1e9f;
				if (!Cur || Vs < Vc * GRD_SwitchHyst)
				{
					Target = Slow;
					UE_LOG(LogTemp, Warning,
					       TEXT("[GRD] %s 選定 %s v=%.1fm/s（旧 %s v=%.1f）→ 凝視 %.1fs"),
					       *GetName(), *Slow->GetName(), Vs,
					       Cur ? *Cur->GetName() : TEXT("なし"), Cur ? Vc : 0.f, GRD_GazeSec);
					// v14 A-1: 捕食（管轄内の最遅を選ぶ = 土地の圧）は**消灯でも一切逃れられない**。
					//   消灯は他者の目からは隠れるが、管轄の主の目からは隠れない。
					Slow->NoteSpotted(TEXT("Guardian の捕食選定"));
					SetState(EWardenState::Gaze);
				}
			}
		}
	}

	switch (State)
	{
	case EWardenState::Patrol:
	{
		if (MyDistNest > PatrolR() + 8.f)
		{
			// リーシュ帰還: 巣へ歩いて戻る（解析リングへの瞬間スナップをしない）
			MoveTowards(PatrolCenter, WardenChaseMps * 0.8f, Dt);
			const FVector D = GetActorLocation() - PatrolCenter;
			PatrolAngleRad = FMath::Atan2(D.Y, D.X);
		}
		else
		{
			// 固定リング巡回（§2b.6 / 角度は解析・高さは接地 = v9 タスク4）
			// v10 捕食 d) 緩急: 徘徊は悠然（−30%）。急動作との対比が畏怖を作る
			PatrolAngleRad += (WardenPatrolMps * (bTerritorial ? GRD_ProwlMul : 1.f) / PatrolR()) * Dt;
			const FVector P = PatrolCenter + FVector(FMath::Cos(PatrolAngleRad), FMath::Sin(PatrolAngleRad), 0.f)
				* PatrolR() * M2CM;
			WalkPhase += (WardenPatrolMps * Dt) / GND_GuardStrideM * PI;
			// 🔴 不具合26（v12.2）: ここだけ **ProcK（演出抑制）を通していなかった**。
			//    スケルタルの歩行モーションが再生されている上に、プロシージャルの上下動と
			//    左右ロールが重なり、**12m の巨体が跳ねながら傾く**という挙動になっていた。
			//    Guardian は巡回に大半の時間を費やすので、これが「おかしい挙動」の本体。
			//    MoveTowards 側（追跡時）は v11 で ProcK 済み = ここだけ取り残されていた。
			const float PatrolProcK = bMotionSuppress ? 0.f : 1.f;
			const float Bob = GND_GuardBobM * M2CM * FMath::Abs(FMath::Sin(WalkPhase)) * PatrolProcK;
			SetActorLocation(FVector(P.X, P.Y, GroundZCm(P.X, P.Y) + 600.f + Bob));
			SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(PatrolAngleRad) + 90.f,
			                          GND_GuardSwayDeg * FMath::Sin(WalkPhase) * PatrolProcK));
			const int32 StepCount = int32(WalkPhase / PI);
			if (StepCount != LastStepCount)
			{
				LastStepCount = StepCount;
				// 🔴 不具合26: 足元リングは**デバッグ描画**（CLAUDE.md §8 = ゲーム非搭載の常時描画は禁止）。
				//    トグル外で毎歩ゲームに出ていた（紫の輪が Guardian の足元で明滅する）→ F1 内へ。
				//    製品側の足音表現は VFX（砂塵）+ 接地衝撃が担う。
				if (AXGearGameMode::DebugHudEnabled())
				{
					DrawDebugCircle(GetWorld(), FVector(P.X, P.Y, GroundZCm(P.X, P.Y) + 8.f),
					                GND_GuardFootRingM * M2CM, 28, FColor(150, 90, 255), false, 0.35f, 0,
					                5.f, FVector(1, 0, 0), FVector(0, 1, 0), false);
				}
			}
		}
		if (Candidate && DistM < AggroR())
		{
			// v11.2 背後知覚（docs/24 §8）: **前方は即 aggro / 背後は振り返りを挟む**。
			// 背後かつ RearSenseM より遠ければ**死角 = 気づかない**（背面を取る戦術層が生まれる）。
			// bTerritorial 限定 = VSlice / V-0 の挙動は不変
			const float CandM = FVector::Dist2D(Candidate->GetActorLocation(), GetActorLocation()) / M2CM;
			// 【提案 V14-1】v14 A-1: **消灯中は背後知覚が縮む**（18m → 9.9m）。
			//   管轄 aggro（土地の圧）は消灯でも一切変わらない = Ric 指示どおり不変。
			//   縮むのは「背後で気づかれる距離」だけ = **忍び寄れる**（蟲毒 原則1 = 狡猾さへの報酬）。
			const float RearSenseM = (Candidate->IsStealth())
				? GRD_RearSenseM * STL_RearSenseMul : GRD_RearSenseM;
			if (bTerritorial && IsInRearSector(Candidate))
			{
				if (CandM <= RearSenseM)
				{
					Target = Candidate;
					UE_LOG(LogTemp, Warning,
					       TEXT("[GRD] %s 背後感知 %s（%.0fm / 知覚 %.1fm%s / 背後扇 %.0f° 超）"
					            TEXT("→ 振り返り %.1fs（この間は未感知）")),
					       *GetName(), *Candidate->GetName(), CandM, RearSenseM,
					       Candidate->IsStealth() ? TEXT(" ← 消灯で縮小") : TEXT(""),
					       GRD_RearHalfDeg, GRD_TurnSec);
					Candidate->NoteSpotted(TEXT("Guardian の背後知覚"));
					SetState(EWardenState::Turn);
				}
				// 遠い背後は死角 = 何もしない（巡回を続ける）
			}
			else
			{
				Target = Candidate;
				SetState(EWardenState::Detect);
			}
		}
		break;
	}
	case EWardenState::Turn:
	{
		// v11.2: 振り返り。**まだ気づいていない扱い**（攻撃も追跡もしない = 背面攻撃の窓）
		AXGearPawn* TT = Target.Get();
		if (!TT || TT->IsDying())
		{
			SetState(EWardenState::Patrol);
			break;
		}
		const FVector DT = TT->GetActorLocation() - GetActorLocation();
		const float WantYaw = FMath::RadiansToDegrees(FMath::Atan2(DT.Y, DT.X));
		const float TurnRate = FMath::Max(60.f, 180.f / FMath::Max(GRD_TurnSec, 0.2f));
		SetActorRotation(FRotator(0.f,
		                          FMath::FixedTurn(GetActorRotation().Yaw, WantYaw, TurnRate * Dt), 0.f));
		if (StateTimer >= GRD_TurnSec)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[GRD] %s 振り返り完了 → 感知（対象 %s / 残方位差 %.0f°）"),
			       *GetName(), *TT->GetName(),
			       FMath::Abs(FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, WantYaw)));
			SetState(EWardenState::Detect);
		}
		break;
	}
	case EWardenState::Detect:
	{
		AXGearPawn* T = Target.Get();
		if (TargetLost(T, DistM))
		{
			SetState(EWardenState::Patrol);
			break;
		}
		// 索敵の可視化: v10 タスク3 で赤ビーム線は F1 トグル内へ（製品表現 = 凝視 →
		// Guardian が対象へ向き直る挙動そのもの + タスク4 の凝視テレグラフが引き継ぐ）
		if (AXGearGameMode::DebugHudEnabled())
		{
			DrawDebugLine(GetWorld(), GetActorLocation() + FVector(0, 0, 600.f),
			              T->GetActorLocation(), FColor::Red, false, -1.f, 0, 8.f);
		}
		if (StateTimer >= WardenDetectSec)
		{
			SetState(EWardenState::Chase);
		}
		break;
	}
	case EWardenState::Chase:
	{
		AXGearPawn* T = Target.Get();
		// 境界 deaggro（対象が管轄外へ）= 釣り出し指標としてカウント（不具合9 F-1 計測）
		if (bTerritorial && T)
		{
			const float TDistNest = FVector::Dist2D(T->GetActorLocation(), PatrolCenter) / M2CM;
			if (TDistNest > JurisdictionR())
			{
				UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s 境界 deaggro（対象が管轄外へ = 釣り出し成立）"), *GetName());
				if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
				{
					F1->NotifyBoundaryDeaggro();
				}
				SetState(EWardenState::Patrol);
				break;
			}
		}
		if (TargetLost(T, DistM))
		{
			SetState(EWardenState::Patrol);
			break;
		}
		// 🔴 自分自身のリーシュ: 管轄境界を越えてまで追わない（F-1）
		if (bTerritorial && MyDistNest > JurisdictionR())
		{
			UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s 境界リーシュ → 帰還"), *GetName());
			SetState(EWardenState::Patrol);
			break;
		}
		MoveTowards(T->GetActorLocation(), WardenChaseMps, Dt);   // 🔴 調整枠の本体（裁定3・凍結）
		// v10 捕食 c) 振り向き薙ぎ: 背後 120° 外に 0.6s 居られたら（territorial のみ）
		if (bTerritorial)
		{
			const FVector To = (T->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			const float CosA = FVector::DotProduct(GetActorForwardVector().GetSafeNormal2D(), To);
			BehindT = (CosA < FMath::Cos(FMath::DegreesToRadians(120.f))) ? BehindT + Dt : 0.f;
			if (BehindT >= GRD_SweepBehindSec)
			{
				BehindT = 0.f;
				MoveCd = GRD_MoveCdSec;
				UE_LOG(LogTemp, Warning, TEXT("[GRD] %s 薙ぎ: 背後を取られた → 180° 旋回"), *GetName());
				SetState(EWardenState::Sweep);
				break;
			}
			// a/b) 中〜遠距離の答え（クールダウン明け）。近距離は既存の重撃 = 不変
			const float TD = FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM;
			if (MoveCd <= 0.f)
			{
				if (TD >= GRD_ChargeMinM && TD <= GRD_ChargeMaxM)
				{
					MoveCd = GRD_MoveCdSec;
					UE_LOG(LogTemp, Warning, TEXT("[GRD] %s 突進: 溜め %.1fs（距離 %.0fm）"),
					       *GetName(), GRD_ChargeBraceSec, TD);
					SetState(EWardenState::Charge);
					break;
				}
				if (TD >= GRD_LeapMinM && TD <= GRD_LeapMaxM)
				{
					MoveCd = GRD_MoveCdSec;
					UE_LOG(LogTemp, Warning, TEXT("[GRD] %s 跳躍: 屈み %.1fs（距離 %.0fm）"),
					       *GetName(), GRD_LeapCrouchSec, TD);
					SetState(EWardenState::Leap);
					break;
				}
			}
		}
		if (FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM < WardenAttackRangeM)
		{
			PreparePredict(T);   // v9 タスク2: 予測着弾点を確定してから windup へ
			SetState(EWardenState::Attack);
		}
		break;
	}
	case EWardenState::Attack:
	{
		// windup 1.2s = 回避窓（§2b.2）。v9 タスク2: 予告リングは**予測着弾点**に表示 —
		// 「このまま走るとあそこに落ちる」が視認でき、減速・切り返しで裏切れる（読める予測の原則）
		const float RingZ = GroundZCm(PredictLoc.X, PredictLoc.Y);
		DrawDebugCylinder(GetWorld(), FVector(PredictLoc.X, PredictLoc.Y, RingZ + 5.f),
		                  FVector(PredictLoc.X, PredictLoc.Y, RingZ + 50.f),
		                  WardenAttackRangeM * M2CM, 32, FColor::Red, false, -1.f, 0, 6.f);
		// 機体は着弾点を向いて振りかぶる（どこを狙っているかが姿勢でも読める）
		{
			const FVector ToP = PredictLoc - GetActorLocation();
			if (!ToP.IsNearlyZero())
			{
				SetActorRotation(FRotator(0.f, ToP.GetSafeNormal2D().Rotation().Yaw, 0.f));
			}
		}
		// B-3 v2: 「ハンマーが見える」— windup 中は 12m 体全体が振りかぶる（リフト）→ 命中時に叩きつけ
		const float Raise = WardenSlamLiftCm * FMath::Clamp(StateTimer / WardenWindupSec, 0.f, 1.f);
		SetBodyOffset(FVector(0.f, 0.f, -600.f + Raise));
		if (StateTimer < 0.05f)
		{
			UE_LOG(LogTemp, Warning, TEXT("[B3] 要素①発火: 振りかぶり開始（リフト %.0fcm / windup %.1fs）"),
			       WardenSlamLiftCm, WardenWindupSec);
		}
		if (StateTimer >= WardenWindupSec)
		{
			SetBodyOffset(FVector(0.f, 0.f, -600.f));   // 叩きつけ（即座に落とす）
			// 衝撃球（デバッグ球）は v8 極小モードでは出さない — 役割は結晶片バースト（G-4）が引き継ぐ。
			// windup の赤リング（回避の要 = R-3）は ATTACK 中に常時描画のまま不変
			if (!AXGearGameMode::VisualV8Enabled(GetWorld()) || AXGearGameMode::DebugHudEnabled())
			{
				DrawDebugSphere(GetWorld(), GetActorLocation() + FVector(0, 0, 50.f),
				                WardenAttackRangeM * M2CM, 24, FColor::Red, false, ExecSlamRingSec, 0, 10.f);
				DrawDebugSphere(GetWorld(), GetActorLocation() + FVector(0, 0, 50.f),
				                WardenAttackRangeM * M2CM * 0.55f, 20, FColor::Orange, false,
				                ExecSlamRingSec, 0, 8.f);
			}
			UE_LOG(LogTemp, Warning, TEXT("[B3] 要素②発火: 叩きつけ + 衝撃球（半径 %.0fm / 表示 %.1fs）"),
			       WardenAttackRangeM, ExecSlamRingSec);
			// v9 タスク2+参照動画: 着弾点に紫の地面噴出（docs/21 §6b-2 のハンマー叩きつけの画）
			AXGearShardBurst::SpawnBurst(GetWorld(),
				FVector(PredictLoc.X, PredictLoc.Y, GroundZCm(PredictLoc.X, PredictLoc.Y) + 40.f),
				FLinearColor(0.9f, 0.35f, 2.2f), 1.3f);
			AXGearPawn* T = Target.Get();
			// v9: 命中判定 = **予測着弾点**基準（リングが示す範囲そのもの = 見た目と判定の一致）。
			// 直進を続ければ当たり、変針・減速で裏切れる（§2b.2 の回避可能性の v9 形）
			const bool bInRange = T && !T->IsImmune() && !T->IsDying()
				&& FVector::Dist2D(T->GetActorLocation(), PredictLoc) / M2CM < WardenAttackRangeM;
			if (bInRange && T->IsVulnerable())
			{
				UE_LOG(LogTemp, Warning, TEXT("[WARDEN] %s ATTACK 命中 → 執行"), *GetName());
				T->ExecuteKill(this);
			}
			else if (bInRange && bTerritorial)
			{
				const bool bInCombat = T->IsInCombat();   // 複合交戦中の被弾か（Ric 所見の中核指標）
				if (GXGearGuardianOneShot)
				{
					// 設計変更2: 重撃 = 一撃執行（管轄 = 死地）。死の経路が「Guardian の執行のみ」で
					// あることは不変 — 執行の条件が VULNERABLE から「重撃被弾」へ広がっただけ。
					UE_LOG(LogTemp, Warning,
					       TEXT("[WARDEN] %s 重撃 → 一撃執行（GuardianOneShot / 回避3重: windup%.1fs・隙%.1fs・境界deaggro）"),
					       *GetName(), WardenWindupSec, FMath::Max(WardenRecoverSec, F1GuardHeavyCdSec));
					if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
					{
						F1->NotifyHeavy(true, bInCombat, /*bOneShotKill=*/true);
					}
					T->ExecuteKill(this);
				}
				else
				{
					// fallback（cvar 0）: 従来の重撃 250 + floor 生存（失速への圧）
					UE_LOG(LogTemp, Warning, TEXT("[WARDEN] %s 重撃 %.0f（非失速 → 失速への圧）"),
					       *GetName(), F1GuardHeavyHitHp);
					T->TakeClashDamage(F1GuardHeavyHitHp);
					const FVector Away = (T->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
					T->ApplyClashKnockback(Away, F1GuardHeavyKbMps);
					if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
					{
						F1->NotifyHeavy(true, bInCombat);
					}
				}
			}
			else
			{
				UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s ATTACK 空振り（回避成功）"), *GetName());
				if (AXGearF1GameMode* F1 = bTerritorial ? AXGearF1GameMode::Get(GetWorld()) : nullptr)
				{
					F1->NotifyHeavy(false, false);
				}
			}
			SetState(EWardenState::Recover);
		}
		break;
	}
	case EWardenState::Recover:
	{
		float RecoverSec = bTerritorial ? FMath::Max(WardenRecoverSec, F1GuardHeavyCdSec)
		                                : WardenRecoverSec;
		if (RecoverOverrideSec > 0.f)
		{
			RecoverSec = RecoverOverrideSec;   // 技別の隙（薙ぎ 2.0 等 = docs/24 §3）
		}
		if (StateTimer >= RecoverSec)
		{
			RecoverOverrideSec = 0.f;
			const FVector D = GetActorLocation() - PatrolCenter;
			PatrolAngleRad = FMath::Atan2(D.Y, D.X);
			SetState(EWardenState::Patrol);
		}
		break;
	}
	// ---- v10 捕食機動（docs/24 §2〜3 / bTerritorial のみ到達） ------------------------
	case EWardenState::Gaze:
	{
		AXGearPawn* T = Target.Get();
		if (TargetLost(T, DistM))
		{
			SetState(EWardenState::Patrol);
			break;
		}
		// 凝視 = 静止して対象へ向き直る（狙われた側は正対で分かる = 畏怖 + 1.5s の回避猶予）
		const FVector To = T->GetActorLocation() - GetActorLocation();
		if (To.SizeSquared2D() > 1.f)
		{
			const float WantYaw = To.GetSafeNormal2D().Rotation().Yaw + 90.f;   // 体の正面補正（既存慣例）
			SetActorRotation(FRotator(0.f, FMath::FixedTurn(GetActorRotation().Yaw, WantYaw, 220.f * Dt),
			                          0.f));
		}
		if (StateTimer >= GRD_GazeSec)
		{
			UE_LOG(LogTemp, Log, TEXT("[GRD] %s 凝視完了 → 追跡"), *GetName());
			SetState(EWardenState::Chase);
		}
		break;
	}
	case EWardenState::Leap:
	{
		AXGearPawn* T = Target.Get();
		if (StateTimer < GRD_LeapCrouchSec)
		{
			// 屈み = 予告。対象へ向き続ける
			if (T)
			{
				const FVector To = T->GetActorLocation() - GetActorLocation();
				if (To.SizeSquared2D() > 1.f)
				{
					SetActorRotation(FRotator(0.f,
						FMath::FixedTurn(GetActorRotation().Yaw,
						                 To.GetSafeNormal2D().Rotation().Yaw + 90.f, 260.f * Dt), 0.f));
				}
				SetBodyOffset(FVector(0.f, 0.f, -600.f - 80.f * (StateTimer / GRD_LeapCrouchSec)));
				// 着弾点の確定は屈み終端（直前の対象速度で偏差 = 読める予測）
				PreparePredict(T);
				LeapFrom = GetActorLocation();
				LeapTo = FVector(PredictLoc.X, PredictLoc.Y, 0.f);
				// 管轄内へクランプ（外へは跳ばない = 境界 deaggro の原則維持）
				const FVector NestD = LeapTo - PatrolCenter;
				if (NestD.Size2D() / M2CM > JurisdictionR())
				{
					LeapTo = PatrolCenter + NestD.GetSafeNormal2D() * JurisdictionR() * M2CM;
				}
			}
			// 着弾点リング（製品テレグラフ = 予測リングと同系）
			DrawDebugCylinder(GetWorld(),
				FVector(LeapTo.X, LeapTo.Y, GroundZCm(LeapTo.X, LeapTo.Y) + 5.f),
				FVector(LeapTo.X, LeapTo.Y, GroundZCm(LeapTo.X, LeapTo.Y) + 45.f),
				GRD_LeapImpactR * M2CM, 32, FColor(255, 60, 40), false, -1.f, 0, 9.f);
			break;
		}
		const float A = FMath::Clamp((StateTimer - GRD_LeapCrouchSec) / GRD_LeapAirSec, 0.f, 1.f);
		const float Z0 = GroundZCm(LeapFrom.X, LeapFrom.Y) + 600.f;
		const float Z1 = GroundZCm(LeapTo.X, LeapTo.Y) + 600.f;
		const float DistLeapM = FVector::Dist2D(LeapFrom, LeapTo) / M2CM;
		const float Peak = (DistLeapM * 0.35f + 8.f) * M2CM;
		FVector Pos = FMath::Lerp(FVector(LeapFrom.X, LeapFrom.Y, 0.f), FVector(LeapTo.X, LeapTo.Y, 0.f), A);
		Pos.Z = FMath::Lerp(Z0, Z1, A) + Peak * 4.f * A * (1.f - A);
		SetActorLocation(Pos);
		SetBodyOffset(FVector(0.f, 0.f, -600.f));
		DrawDebugCylinder(GetWorld(),
			FVector(LeapTo.X, LeapTo.Y, GroundZCm(LeapTo.X, LeapTo.Y) + 5.f),
			FVector(LeapTo.X, LeapTo.Y, GroundZCm(LeapTo.X, LeapTo.Y) + 45.f),
			GRD_LeapImpactR * M2CM, 32, FColor(255, 60, 40), false, -1.f, 0, 9.f);
		if (A >= 1.f)
		{
			// 着地衝撃: 紫噴出 + 対象が半径内なら重撃（範囲は対象のみ = 既存重撃の規律）
			AXGearShardBurst::SpawnBurst(GetWorld(),
				FVector(LeapTo.X, LeapTo.Y, GroundZCm(LeapTo.X, LeapTo.Y) + 40.f),
				FLinearColor(0.9f, 0.35f, 2.2f), 1.6f);
			UE_LOG(LogTemp, Warning, TEXT("[GRD] %s 跳躍着地 (%.0f, %.0f)m"), *GetName(),
			       LeapTo.X / M2CM, LeapTo.Y / M2CM);
			if (T && FVector::Dist2D(T->GetActorLocation(), LeapTo) / M2CM < GRD_LeapImpactR)
			{
				ApplyHeavyTo(T, TEXT("跳躍急襲"));
			}
			SetState(EWardenState::Recover);
		}
		break;
	}
	case EWardenState::Charge:
	{
		AXGearPawn* T = Target.Get();
		if (StateTimer < GRD_ChargeBraceSec)
		{
			// 溜め（後傾）= 予告。方向は溜め中に対象へ合わせ続け、発射時に固定
			if (T)
			{
				const FVector To = T->GetActorLocation() - GetActorLocation();
				if (To.SizeSquared2D() > 1.f)
				{
					ChargeDir = To.GetSafeNormal2D();
					SetActorRotation(FRotator(0.f,
						FMath::FixedTurn(GetActorRotation().Yaw, ChargeDir.Rotation().Yaw + 90.f,
						                 260.f * Dt), 0.f));
				}
			}
			SetBodyOffset(FVector(-60.f * (StateTimer / GRD_ChargeBraceSec), 0.f, -600.f));
			ChargeDistM = 0.f;
			break;
		}
		SetBodyOffset(FVector(0.f, 0.f, -600.f));
		const float StepM = GRD_ChargeMps * Dt;
		ChargeDistM += StepM;
		const FVector NewLoc2 = GetActorLocation() + ChargeDir * StepM * M2CM;
		SetActorLocation(FVector(NewLoc2.X, NewLoc2.Y, GroundZCm(NewLoc2.X, NewLoc2.Y) + 600.f));
		if (T && !T->IsDying()
		    && FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM
		       < GRD_ChargeWidthM * 0.5f + 2.5f)
		{
			UE_LOG(LogTemp, Warning, TEXT("[GRD] %s 突進 %.0fm 走破で捕捉"), *GetName(), ChargeDistM);
			ApplyHeavyTo(T, TEXT("突進"));
			SetState(EWardenState::Recover);
			break;
		}
		if (ChargeDistM >= GRD_ChargeLenM
		    || FVector::Dist2D(GetActorLocation(), PatrolCenter) / M2CM > JurisdictionR())
		{
			UE_LOG(LogTemp, Log, TEXT("[GRD] %s 突進 走り抜け（%.0fm）→ 隙"), *GetName(), ChargeDistM);
			SetState(EWardenState::Recover);
		}
		break;
	}
	case EWardenState::Sweep:
	{
		AXGearPawn* T = Target.Get();
		if (StateTimer < GRD_SweepTurnSec)
		{
			if (T)
			{
				const FVector To = T->GetActorLocation() - GetActorLocation();
				if (To.SizeSquared2D() > 1.f)
				{
					SetActorRotation(FRotator(0.f,
						FMath::FixedTurn(GetActorRotation().Yaw,
						                 To.GetSafeNormal2D().Rotation().Yaw + 90.f, 420.f * Dt), 0.f));
				}
			}
			break;
		}
		// 扇 120° × 半径 11m の一閃（対象のみ = 重撃規律）
		if (T && !T->IsDying())
		{
			const FVector To = T->GetActorLocation() - GetActorLocation();
			const float DistT = To.Size2D() / M2CM;
			const FVector Fwd = FRotator(0.f, GetActorRotation().Yaw - 90.f, 0.f).Vector();
			const float CosA = FVector::DotProduct(Fwd.GetSafeNormal2D(), To.GetSafeNormal2D());
			if (DistT < GRD_SweepRangeM
			    && CosA > FMath::Cos(FMath::DegreesToRadians(GRD_SweepFanDeg * 0.5f)))
			{
				ApplyHeavyTo(T, TEXT("振り向き薙ぎ"));
			}
			else
			{
				UE_LOG(LogTemp, Log, TEXT("[GRD] %s 薙ぎ 空振り（dist %.0fm）"), *GetName(), DistT);
			}
		}
		AXGearShardBurst::SpawnBurst(GetWorld(),
			GetActorLocation() + FVector(0, 0, -500.f), FLinearColor(0.9f, 0.35f, 2.2f), 1.2f);
		RecoverOverrideSec = GRD_SweepRecoverSec;
		SetState(EWardenState::Recover);
		break;
	}
	}

	// プレイヤー側の回復条件（§2b.4「Guardian 非 aggro 時のみ」）へ状態を供給（複数 Warden 対応 = 集合管理）
	if (Player)
	{
		Player->SetChasedByWarden(this, State != EWardenState::Patrol && Target.Get() == Player);
	}

	GuardAgainstNaN();
}

void AXGearWarden::PreparePredict(AXGearPawn* T)
{
	// docs/19 原則「予測は読める予測でなければならない」: 対象の現在速度 × PredictSec の偏差撃ち。
	// 速度が NaN/異常なら現在位置（旧挙動）へフォールバック（D-3 安定化パターン）
	PredictLoc = T ? T->GetActorLocation() : GetActorLocation();
	if (T && WardenPredictSec > 0.f)
	{
		const FVector V = T->GetVelocity();
		if (!V.ContainsNaN() && V.Size2D() < SpeedHardCapMps * M2CM * 2.f)
		{
			PredictLoc += FVector(V.X, V.Y, 0.f) * WardenPredictSec;
		}
	}
	UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s 予測着弾 (%.0f, %.0f)m（PredictSec %.1f / 対象速度 %.1fm/s）"),
	       *GetName(), PredictLoc.X / M2CM, PredictLoc.Y / M2CM, WardenPredictSec,
	       T ? T->GetVelocity().Size2D() / M2CM : 0.f);
}

void AXGearWarden::DebugForceAttack(AXGearPawn* T)
{
	if (!T)
	{
		return;
	}
	Target = T;
	PreparePredict(T);
	SetState(EWardenState::Attack);
	UE_LOG(LogTemp, Warning, TEXT("[SHOT] %s DebugForceAttack → ATTACK（windup %.1fs から一連の演出を発火）"),
	       *GetName(), WardenWindupSec);
}
