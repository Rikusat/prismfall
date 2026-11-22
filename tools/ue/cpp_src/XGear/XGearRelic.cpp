// XGearRelic.cpp — 🔴 v198 §1: RELIC 本体（docs/74 §2.1）
#include "XGearRelic.h"
#include "XGearGTProbe.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "XGearPawn.h"
#include "XGearVfx.h"

extern UStaticMesh* XGearLoadAIMeshShared(const TCHAR* Dir);

static constexpr float M2CM = 100.f;

// ---- CFG（寸法・遷移・生きている動き。色・光は触らない）----
float GXGearRelicSizeM = 1.6f;
static FAutoConsoleVariableRef CVarXGearRelicSizeM(
	TEXT("xgear.RelicSizeM"), GXGearRelicSizeM,
	TEXT("v198 §1: RELIC の最大辺[m]（資産は最大辺 0.987 ≈ 正規化済み → ランタイムで揃える。暫定 1.6）"));
float GXGearRelicHoverM = 1.5f;
static FAutoConsoleVariableRef CVarXGearRelicHoverM(
	TEXT("xgear.RelicHoverM"), GXGearRelicHoverM,
	TEXT("v198 §1: 走行面からの浮遊高さ[m]（中心）。接地しない物体"));
float GXGearRelicBirthSec = 0.8f;
static FAutoConsoleVariableRef CVarXGearRelicBirthSec(
	TEXT("xgear.RelicBirthSec"), GXGearRelicBirthSec,
	TEXT("v198 §1: 生まれる遷移の秒（docs/65 §3.2。0 にするとカット = 陰性対照）"));
float GXGearRelicDeathSec = 0.45f;
static FAutoConsoleVariableRef CVarXGearRelicDeathSec(
	TEXT("xgear.RelicDeathSec"), GXGearRelicDeathSec,
	TEXT("v198 §1: 消える遷移の秒"));
float GXGearRelicSpinDps = 30.f;
static FAutoConsoleVariableRef CVarXGearRelicSpinDps(
	TEXT("xgear.RelicSpinDps"), GXGearRelicSpinDps,
	TEXT("v198 §1: ゆっくり回る[deg/s]（完全静止禁止）"));
float GXGearRelicBobM = 0.25f;
static FAutoConsoleVariableRef CVarXGearRelicBobM(
	TEXT("xgear.RelicBobM"), GXGearRelicBobM,
	TEXT("v198 §1: 浮遊の上下振幅[m]"));
float GXGearRelicTouchM = 2.4f;
static FAutoConsoleVariableRef CVarXGearRelicTouchM(
	TEXT("xgear.RelicTouchM"), GXGearRelicTouchM,
	TEXT("v198 §1: 取れる距離[m]（機体の中心との水平距離。アイテムの 2.2m と同法）"));
// 🔴 v199 §3（docs/78 §4.5b Ric 裁定）: CORE CONQUEST の尖塔 RELIC（Decor）は**静止**（docs/65 §3.2「居る間は生きている」の明示の例外）。
//   Pickup（PRISMFALL = F-2）は不変 = 浮いて回る。同じアクタ・モードで分岐（真実源 1 本）。
int32 GXGearRelicDecorMotion = 0;
static FAutoConsoleVariableRef CVarXGearRelicDecorMotion(
	TEXT("xgear.RelicDecorMotion"), GXGearRelicDecorMotion,
	TEXT("v199 §3: Decor（F-1 尖塔）の RELIC を 1 = 浮いて回す（v198）/ 0 = 静止（既定・docs/78 §4.5b）。Pickup は常に動く"));
float GXGearRelicDecorSizeM = 1.6f;
static FAutoConsoleVariableRef CVarXGearRelicDecorSizeM(
	TEXT("xgear.RelicDecorSizeM"), GXGearRelicDecorSizeM,
	TEXT("v199 §3: Decor（F-1 尖塔）の RELIC の最大辺[m]（PRISMFALL の xgear.RelicSizeM とは別。既定は同じ 1.6 = Ric が F-1 で見て決める）"));
float GXGearRelicDecorGapM = -0.15f;
static FAutoConsoleVariableRef CVarXGearRelicDecorGapM(
	TEXT("xgear.RelicDecorGapM"), GXGearRelicDecorGapM,
	TEXT("v199 §3: 尖塔の頂上と RELIC の下端の隙間[m]（負 = 頂上に少し食い込ませる。浮かせない = docs/78 §4.5b）"));

int32 AXGearRelic::SpawnedTotal = 0;
int32 AXGearRelic::TakenTotal = 0;
int32 AXGearRelic::TakenOnBoard = 0;
int32 AXGearRelic::DecorTotal = 0;

AXGearRelic::AXGearRelic()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Relic"));
	SetRootComponent(Mesh);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 判定は距離（アイテムと同法）
	Mesh->SetCastShadow(false);
}

bool AXGearRelic::Init(EXGearRelicMode M, int32 Id, const TCHAR* Why, const TCHAR* Note)
{
	Mode = M;
	RelicId = Id;
	BaseZ = GetActorLocation().Z;
	UStaticMesh* SM = XGearLoadAIMeshShared(TEXT("/Game/XGear/AI/RELIC_01"));
	if (!SM)
	{
		// 🔴 資産不在 = 黙って代替（箱・球）を置かない（docs/13 §16.5「無ければスキップして続行を書かない」の見え版）
		UE_LOG(LogTemp, Error,
		       TEXT("[RELIC] 🔴 RELIC_01 の uasset が無い（/Game/XGear/AI/RELIC_01）→ 出さない（%s）"), Why);
		Destroy();
		return false;
	}
	Mesh->SetStaticMesh(SM);
	const FVector Ext = SM->GetBounds().BoxExtent * 2.f;
	const float MaxEdgeM = Ext.GetMax() / M2CM;
	const float WantSizeM = (Mode == EXGearRelicMode::Decor) ? GXGearRelicDecorSizeM : GXGearRelicSizeM;
	Scale1 = (MaxEdgeM > 0.01f) ? WantSizeM / MaxEdgeM : 1.f;
	Mesh->SetWorldScale3D(FVector(0.01f));   // 生まれる遷移の起点（0 → 等倍）
	Phase = EPhase::Birth;
	PhaseT = 0.f;
	LifeT = 0.f;
	// 🔴 v199 §3: 静止の Decor は最初から等倍・Tick を止める（姿勢を書く経路そのものが無い = 動かしようがない）
	const bool bStaticDecor = (Mode == EXGearRelicMode::Decor) && GXGearRelicDecorMotion == 0;
	if (bStaticDecor)
	{
		Mesh->SetWorldScale3D(FVector(Scale1));
		Phase = EPhase::Live;
		SetActorTickEnabled(false);
	}
	if (Mode == EXGearRelicMode::Pickup) { ++SpawnedTotal; } else { ++DecorTotal; }
	const FVector L = GetActorLocation();
	const FString Motion = ((Mode == EXGearRelicMode::Pickup) || GXGearRelicDecorMotion != 0)
		? FString::Printf(TEXT("浮いて %.0f°/s で回る"), GXGearRelicSpinDps)
		: FString(TEXT("静止（Tick なし・docs/78 §4.5b・xgear.RelicDecorMotion 0）"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[RELIC] %s #%d at(%.1f,%.1f,%.1f) ｜ 寸法 %.2fm（資産 最大辺 %.3fm × %.3f）｜ 生まれる %.2fs → %s ｜ %s ｜ %s"),
	       (Mode == EXGearRelicMode::Pickup) ? TEXT("出現") : TEXT("飾り（取れない）"),
	       Id, L.X / M2CM, L.Y / M2CM, L.Z / M2CM, WantSizeM, MaxEdgeM, Scale1,
	       bStaticDecor ? 0.f : GXGearRelicBirthSec, *Motion, Note ? Note : TEXT(""), Why);
	return true;
}

void AXGearRelic::PlaceTipAt(float TipZCm)
{
	if (!Mesh || !Mesh->GetStaticMesh()) { return; }
	const FBoxSphereBounds B = Mesh->GetStaticMesh()->GetBounds();
	const float LowerCm = (B.Origin.Z - B.BoxExtent.Z) * Scale1;   // アクタ原点からメッシュ下端まで（符号付き）
	FVector L = GetActorLocation();
	L.Z = TipZCm - LowerCm;
	SetActorLocation(L);
	BaseZ = L.Z;
}

void AXGearRelic::Vanish(const TCHAR* Why)
{
	if (Phase == EPhase::Death) { return; }
	Phase = EPhase::Death;
	PhaseT = 0.f;
	UE_LOG(LogTemp, Warning, TEXT("[RELIC] 消える #%d（%s / %.2fs の遷移）"), RelicId, Why, GXGearRelicDeathSec);
}

void AXGearRelic::Tick(float Dt)
{
	XGEAR_GT_SCOPE("Relic.Tick");
	Super::Tick(Dt);
	PhaseT += Dt;
	LifeT += Dt;
	float K = 1.f;
	if (Phase == EPhase::Birth)
	{
		const float B = FMath::Max(0.f, GXGearRelicBirthSec);
		K = (B <= 0.f) ? 1.f : FMath::SmoothStep(0.f, 1.f, FMath::Clamp(PhaseT / B, 0.f, 1.f));
		if (PhaseT >= B) { Phase = EPhase::Live; }
	}
	else if (Phase == EPhase::Death)
	{
		const float D = FMath::Max(0.f, GXGearRelicDeathSec);
		K = (D <= 0.f) ? 0.f : 1.f - FMath::SmoothStep(0.f, 1.f, FMath::Clamp(PhaseT / D, 0.f, 1.f));
		if (PhaseT >= D)
		{
			Destroy();
			return;
		}
	}
	Mesh->SetWorldScale3D(FVector(FMath::Max(0.01f, Scale1 * K)));
	// 生きている: 浮いてゆっくり回る（docs/65 §3.2「完全静止を許さない」）。
	// 🔴 v199 §3: Decor（CORE CONQUEST の尖塔）は静止 = docs/78 §4.5b の明示の例外（xgear.RelicDecorMotion 0）。Pickup は不変。
	if ((Mode == EXGearRelicMode::Pickup) || GXGearRelicDecorMotion != 0)
	{
		AddActorWorldRotation(FRotator(0.f, GXGearRelicSpinDps * Dt, 0.f));
		const FVector L0 = GetActorLocation();
		const float Bob = GXGearRelicBobM * FMath::Sin(2.f * PI * 0.5f * LifeT) * M2CM;
		SetActorLocation(FVector(L0.X, L0.Y, BaseZ + Bob));
	}
	const FVector L = GetActorLocation();
	// 🔴 v199 §3: Pickup（F-2）の動きを 1 回だけ実測（Decor の静止と対 = 「動きの有無だけ CFG」の両側）
	if (Mode == EXGearRelicMode::Pickup && MotStep < 2)
	{
		if (MotStep == 0 && LifeT >= 2.0f)
		{
			MotYaw0 = GetActorRotation().Yaw;
			MotZ0 = L.Z;
			MotStep = 1;
		}
		else if (MotStep == 1 && LifeT >= 2.5f)
		{
			UE_LOG(LogTemp, Warning, TEXT("[RELIC] 動きの実測 #%d（Pickup）: 0.5s で yaw Δ%.1f° / z Δ%.3fm（設計 %.0f°/s・振幅 %.2fm）"),
			       RelicId, FMath::Abs(FMath::FindDeltaAngleDegrees(MotYaw0, GetActorRotation().Yaw)),
			       FMath::Abs(L.Z - MotZ0) / M2CM, GXGearRelicSpinDps, GXGearRelicBobM);
			MotStep = 2;
		}
	}

	if (!IsTakeable() || !GetWorld()) { return; }
	// 取り方 = 機体が触れる（ネット不要）。段 3 の機体が触れたら何も起きない（残る）。
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsDying() || P->bSessionFrozen) { continue; }
		const FVector PL = P->GetActorLocation();
		if (FVector::Dist2D(PL, L) / M2CM > GXGearRelicTouchM) { continue; }
		if (FMath::Abs(PL.Z - L.Z) / M2CM > 4.f) { continue; }
		const double Now = GetWorld()->GetTimeSeconds();
		if (P->EvoStage >= 3)
		{
			double& LastT = Stage3TouchLogAt.FindOrAdd(P);
			if (Now - LastT > 2.0)
			{
				LastT = Now;
				UE_LOG(LogTemp, Log, TEXT("[RELIC] 段 3 の %s が #%d に触れた → 何も起きない（残る）"), *P->GetName(), RelicId);
			}
			continue;
		}
		// 盤面内か = 取得位置の真下に走行面（WorldStatic）があるか
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearRelicBoard), true);
		const bool bOnBoard = GetWorld()->LineTraceSingleByChannel(
			H, L + FVector(0, 0, 2.f * M2CM), L - FVector(0, 0, 12.f * M2CM), ECC_WorldStatic, Q);
		const int32 Was = P->EvoStage;
		++TakenTotal;
		if (bOnBoard) { ++TakenOnBoard; }
		P->GrantRelic(TEXT("RELIC 取得"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[RELIC] 取得 #%d by %s（段 %d → %d）at(%.1f,%.1f) ｜ 盤面内=%s（真下 %s z=%.1f）｜ 取得 %d / 出現 %d ｜ %s"),
		       RelicId, *P->GetName(), Was, P->EvoStage, L.X / M2CM, L.Y / M2CM,
		       bOnBoard ? TEXT("✅") : TEXT("🔴"),
		       bOnBoard && H.GetActor() ? *H.GetActor()->GetActorNameOrLabel() : TEXT("無し"),
		       bOnBoard ? H.ImpactPoint.Z / M2CM : 0.f,
		       TakenTotal, SpawnedTotal, P->IsPlayerControlled() ? TEXT("自機") : TEXT("bot"));
		// 取得の応答（既存の粒の弾け = 新規ライトなし / 輪・台座・柱は足さない）
		AXGearShardBurst::SpawnBurst(GetWorld(), L, FLinearColor(1.2f, 0.9f, 0.3f), 0.35f);
		OnTaken.ExecuteIfBound();
		Vanish(TEXT("取得"));
		return;
	}
}
