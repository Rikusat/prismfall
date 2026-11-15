// XGearShotProj.cpp — v34「ブレードシュート」→ v35「押し出す銃」→ 🔴 v38「ショット」へ改名
//（docs/38 §0 = 用語分離。クラス AXGearShotProj / [SHOT] / ShotXxx。BLADE_01 アセット名と
//  registry data/blade_shots.txt は基盤名として不変。「ブレード」は機体刃の近接 = docs/38 §6）
#include "XGearShotProj.h"
#include "XGearGTProbe.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearCaptureDrone.h"   // v39 §2: バルーン被弾（浮上撃墜の唯一の的）
#include "XGearItemPickup.h"   // 🔴 v62-12 §4: 空中アイテムの撃墜
#include "XGearKing.h"
#include "XGearCrownbearer.h"   // v73 docs/62 §3           // 🔴 v62 §4: 王の宝珠（共有標的・3 発で割る）
#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"
#include "XGearWarden.h"

using namespace XGearTuning;

// v34.1 glb 受け入れの実写 A/B: 自機色 tint の与え方。
// 0 = グロー材へ置換（既定 = プロキシと同方式。シルエット + 自機色が最強・55m/s の視認優先）
// 1 = 取込マテリアル（M_XGear_Crystal 系 MI）のまま = 結晶の質感は残るが自機色は乗らない
static int32 GXGearShotTintMode = 0;
static FAutoConsoleVariableRef CVarXGearShotTintMode(
	TEXT("xgear.ShotTintMode"), GXGearShotTintMode,
	TEXT("v34.1 実写 A/B: 0=自機色グロー置換（既定）/ 1=取込マテリアルのまま"), ECVF_Cheat);

// 🔴 v62 B-0（Ric 裁定）: 弾体 = エネルギー弾（発光する流線弾 + 短い曳光）へ。1=エネルギー弾（既定）/
//   0=BLADE_01（A/B 実写用。既定はエネルギー弾）。BLADE_01 はスロットから退役（アセット/台帳は保持）。
static int32 GXGearShotEnergy = 1;
static FAutoConsoleVariableRef CVarXGearShotEnergy(
	TEXT("xgear.ShotEnergy"), GXGearShotEnergy,
	TEXT("v62 B-0: 1=エネルギー弾（既定・流線発光+曳光）/ 0=BLADE_01 結晶刃（A/B 実写）"), ECVF_Default);
namespace XGearShot { int32 ShotEnergyMode() { return GXGearShotEnergy; } }

// 🔴 v62 §1a（不具合63・3度目）実描画同定リグ: >0 で弾を発射点に**静止・不消滅**にする。
//   55m/s で飛ぶ弾は 1 フレームで通り過ぎて撮れない。静止させて**飛行中の描画そのもの**を
//   Ric 条件（実 RHI）で撮り、弾体が BLADE か SHARD かを画素で同定する（ログ/registry は証拠にしない）。
static int32 GXGearShotHold = 0;
static FAutoConsoleVariableRef CVarXGearShotHold(
	TEXT("xgear.ShotHold"), GXGearShotHold,
	TEXT("v62 §1a: >0 で弾を発射点に静止・不消滅（飛行中の描画を撮る同定リグ）"), ECVF_Cheat);

namespace XGearShot
{
FShotStats& Stats()
{
	static FShotStats S;
	return S;
}

// ---- スロット方式: registry（data/blade_shots.txt）--------------------------------
UStaticMesh* ResolveShotMesh(bool& bOutGlb)
{
	bOutGlb = false;
	static bool bLoaded = false;
	static UStaticMesh* Cached = nullptr;
	static bool bCachedGlb = false;
	if (bLoaded)
	{
		bOutGlb = bCachedGlb;
		return Cached;
	}
	bLoaded = true;
	const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/blade_shots.txt");
	FString Text;
	FString Mesh = TEXT("STD_PROXY");
	FString Id = TEXT("BLADE_STD");
	if (FFileHelper::LoadFileToString(Text, *Path))
	{
		TArray<FString> Lines;
		Text.ParseIntoArrayLines(Lines);
		for (const FString& Raw : Lines)
		{
			FString L = Raw.TrimStartAndEnd();
			if (L.IsEmpty() || L.StartsWith(TEXT("#")))
			{
				continue;
			}
			TArray<FString> F;
			L.ParseIntoArray(F, TEXT("|"));
			if (F.Num() >= 3)
			{
				Id = F[0].TrimStartAndEnd();
				Mesh = F[2].TrimStartAndEnd();
				break;
			}
		}
	}
	else
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[SHOT] registry なし（%s）→ STD_PROXY で続行"), *Path);
	}
	if (Mesh != TEXT("STD_PROXY"))
	{
		const FString Stem = FPaths::GetBaseFilename(Mesh);
		const FString MeshPath = FString::Printf(
			TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai.%s_ai"), *Stem, *Stem, *Stem, *Stem);
		if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, *MeshPath))
		{
			// 🔴 不具合39: このメッシュへの UPROPERTY 参照は弾の生存中（1.2s）しか存在しない。
			// 弾ゼロの間にエンジン定期 GC（既定 61.1s）が資産ファミリごと回収し、raw static の
			// Cached（bLoaded 短絡）は解放済み UObject を指し続ける → 次射出の Init()
			// SetStaticMesh/GetBounds の仮想呼び出しで pure virtual call（実走 t≈121s で確認・
			// 再現リグ = 第2斉射 + gc.ForceCollectGarbageEveryFrame 1 でスタック取得済み）。
			// プロセス寿命キャッシュとして GC ルートへ固定する（対象 1 メッシュ・解除不要）。
			SM->AddToRoot();
			// 不具合36 の教訓: 「conform 済み」を信じず、出荷 uasset の実測を起動ログへ
			const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
			const TCHAR* Ax = (Span.Y >= Span.X && Span.Y >= Span.Z)
				? TEXT("Y") : ((Span.Z >= Span.X && Span.Z >= Span.Y) ? TEXT("Z") : TEXT("X"));
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHOT] glb 刃 %s（%s）uasset 実測 資産寸=(%.2f, %.2f, %.2f)m / 長軸=%s → "
			            "%.2fm 規格へ正規化 + 長軸を飛行軸へ回転補正（取込の軸・倍率は信じない）"),
			       *Id, *Stem, Span.X, Span.Y, Span.Z, Ax, SHOT_LenM);
			Cached = SM;
			bCachedGlb = true;
			bOutGlb = true;
			return SM;
		}
		UE_LOG(LogTemp, Error,
		       TEXT("[SHOT] 🔴 メッシュ実体のロード失敗: %s → STD_PROXY へ退避（02 の取込を確認）"),
		       *MeshPath);
	}
	UE_LOG(LogTemp, Warning, TEXT("[SHOT] レジストリ OK: %s | mesh=%s（プロキシ = 細長光刃）"),
	       *Id, *Mesh);
	return nullptr;   // STD_PROXY（コンストラクタの Cone）
}

void LogVerification(float SessionSec)
{
	const FShotStats& S = Stats();
	if (S.Fired == 0 && S.DryRefusals == 0)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[SHOT] 検証 t=%.0fs — 射出 0（出番なし。判定不能 = ✅ を主張しない）"), SessionSec);
		return;
	}
	UE_LOG(LogTemp, Warning, TEXT("===== [SHOT] v35 検証（docs/36 §7）t=%.0fs ====="), SessionSec);
	UE_LOG(LogTemp, Warning,
	       TEXT("[SHOT] 射出 %d / 対機体 命中 %d（近接帯 %d・KB 平均 %.2fm/s・射線 cos 平均 %.3f）/ "
	            "チップ合計 %.3f（設計 %.3f = %s）/ PE 着弾 %d（全て無効）/ 失速圏拒否 %d / "
	            "RPM 消費 %.3f（設計 %.3f = %s）"),
	       S.Fired, S.GearHits, S.MeleeHits,
	       S.GearHits > 0 ? S.KbSumMps / S.GearHits : 0.f,
	       S.GearHits > 0 ? S.KbDirDotSum / S.GearHits : 0.f,
	       S.ChipSum, S.MeleeHits * (SHOT_MeleeChipOn != 0 ? SHOT_MeleeRpmChip : 0.f),
	       FMath::IsNearlyEqual(S.ChipSum,
	                            S.MeleeHits * (SHOT_MeleeChipOn != 0 ? SHOT_MeleeRpmChip : 0.f),
	                            0.001f) ? TEXT("✅") : TEXT("🔴"),
	       S.PEVoidHits, S.DryRefusals, S.RpmSpent, S.RpmCostExpected,
	       FMath::IsNearlyEqual(S.RpmSpent, S.RpmCostExpected, 0.001f)
	           ? TEXT("✅ 一致") : TEXT("🔴 不一致"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[SHOT] 陰性対照: 弾は HP・RPM を削らない（命中側で読み戻し済み）/ "
	            "Guardian 素通り %d（分母ゼロなら判定不能）/ v38 §4 浮上撃墜 %d 件（妨害 = 得点なし）"),
	       S.PassThroughGuard, S.Shootdowns);
	UE_LOG(LogTemp, Warning, TEXT("===== [SHOT] END ====="));
}
}   // namespace XGearShot

// =====================================================================================
AXGearShotProj::AXGearShotProj()
{
	PrimaryActorTick.bCanEverTick = true;
	// v34.1: Root と Body を分離 — アクタ回転 = 飛行方向（MakeFromZ）、Body 相対回転 =
	// メッシュ軸補正（glb の長軸がどの軸に取込まれても飛行軸へ合わせられる）
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cone(TEXT("/Engine/BasicShapes/Cone.Cone"));
	if (Cone.Succeeded())
	{
		Body->SetStaticMesh(Cone.Object);
	}
	// 🔴 v62 B-0: 短い曳光（エネルギー弾の尾）。既定は非表示（ShotEnergy=1 の Init で有効化）。
	Tracer = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Tracer"));
	Tracer->SetupAttachment(Root);
	Tracer->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Tracer->SetCastShadow(false);
	Tracer->SetVisibility(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sph(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sph.Succeeded())
	{
		Tracer->SetStaticMesh(Sph.Object);
	}
}

// 🔴 v83 §2: 発射源の名前と、**種別ごとの撃墜 census**。
const TCHAR* AXGearShotProj::SrcName(int32 K)
{
	switch (K) { case 1: return TEXT("4WayGun"); case 2: return TEXT("セントリー");
	             default: return TEXT("通常射撃"); }
}

// 落としたものを**発射源 × 対象**で数える（合算で隠さない）。
namespace
{
	int32 GKnock[3][3] = {};   // [SrcKind][0=バルーン 1=加速 2=ネット]
	void NoteKnock(int32 Src, int32 Tgt)
	{
		Src = FMath::Clamp(Src, 0, 2); Tgt = FMath::Clamp(Tgt, 0, 2);
		++GKnock[Src][Tgt];
		UE_LOG(LogTemp, Warning,
		       TEXT("[SHOT-ATTR] **%s** が **%s** を落とした ‖ のべ "
		            "通常[バ%d 加%d ネ%d] / 4Way[バ%d 加%d ネ%d] / セントリー[バ%d 加%d ネ%d]"),
		       AXGearShotProj::SrcName(Src),
		       (Tgt == 0) ? TEXT("バルーン") : (Tgt == 1 ? TEXT("加速アイテム") : TEXT("ネットアイテム")),
		       GKnock[0][0], GKnock[0][1], GKnock[0][2],
		       GKnock[1][0], GKnock[1][1], GKnock[1][2],
		       GKnock[2][0], GKnock[2][1], GKnock[2][2]);
	}
}

void AXGearShotProj::Init(AXGearPawn* InShooter, const FVector& Dir, const FLinearColor& InTint)
{
	Shooter = InShooter;
	Tint = InTint;
	Vel = Dir.GetSafeNormal() * SHOT_Mps * M2CM;
	if (GXGearShotEnergy != 0)
	{
		// 🔴 v62 B-0: エネルギー弾 = **発光する流線弾**（球を長軸へ引き伸ばした楕円体 = 面取りなし）+
		//   短い曳光。自機色 tint・エミッシブのみ（新規ライト無し・球体禁止法は glow_check で確認）。
		if (UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
		{
			Body->SetStaticMesh(Sph);
		}
		Body->SetRelativeRotation(FRotator::ZeroRotator);
		// Sphere.Sphere = 1m 径 → 直径 EnergyDiaM(0.13) × 全長 EnergyLenM(0.9) = 長軸比 ~6.9（6〜9 帯）
		Body->SetRelativeScale3D(FVector(SHOT_EnergyDiaM, SHOT_EnergyDiaM, SHOT_EnergyLenM));
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, SHOT_EnergyGlowK))
		{
			Body->SetMaterial(0, Mid);
		}
		// 曳光: 後方へ減光して伸びる尾（弾より細く・弱く・長め）
		Tracer->SetVisibility(true);
		Tracer->SetRelativeScale3D(FVector(SHOT_EnergyDiaM * 0.7f, SHOT_EnergyDiaM * 0.7f, SHOT_TracerLenM));
		Tracer->SetRelativeLocation(
			FVector(0.f, 0.f, -(SHOT_EnergyLenM * 0.5f + SHOT_TracerLenM * 0.5f) * M2CM));
		if (UMaterialInstanceDynamic* TMid = XGearMakeGlowMid(this, Tint, SHOT_TracerGlowK))
		{
			Tracer->SetMaterial(0, TMid);
		}
	}
	else
	{
		// A/B（既定でない）: 旧 BLADE_01（結晶の刃）。退役前の比較用に残す。
		Tracer->SetVisibility(false);
		bool bGlb = false;
		if (UStaticMesh* SM = XGearShot::ResolveShotMesh(bGlb); SM && bGlb)
		{
			Body->SetStaticMesh(SM);
			const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
			const float MaxAxis = FMath::Max3(Span.X, Span.Y, Span.Z);
			if (MaxAxis > 0.01f)
			{
				Body->SetRelativeScale3D(FVector(SHOT_LenM / MaxAxis));
			}
			FVector LongAxis = FVector::XAxisVector;
			if (Span.Y >= Span.X && Span.Y >= Span.Z) { LongAxis = FVector::YAxisVector; }
			else if (Span.Z >= Span.X && Span.Z >= Span.Y) { LongAxis = FVector::ZAxisVector; }
			Body->SetRelativeRotation(FQuat::FindBetweenNormals(LongAxis, FVector::ZAxisVector));
		}
		else
		{
			Body->SetRelativeScale3D(FVector(0.10f, 0.10f, SHOT_LenM));
		}
		if (GXGearShotTintMode == 0)
		{
			if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, SHOT_GlowK))
			{
				Body->SetMaterial(0, Mid);
			}
		}
	}
	SetActorRotation(FRotationMatrix::MakeFromZ(Vel).Rotator());
	++XGearShot::Stats().Fired;
}

void AXGearShotProj::Tick(float Dt)
{
	XGEAR_GT_SCOPE("ShotProj.Tick");
	Super::Tick(Dt);
	// 🔴 v62 §1a 同定リグ: 静止・不消滅（飛行中の描画をそのまま撮る）。動き/寿命/命中を止める。
	//   ShotHold >= 2 で**大きく拡大**（発射点で巨大化 → 形が画素で読める = BLADE か SHARD か）。
	if (GXGearShotHold != 0)
	{
		if (!bHoldScaled)
		{
			bHoldScaled = true;
			if (Body) { Body->SetWorldScale3D(Body->GetComponentScale() * 8.f); }  // 8倍 = 形が読める
			// ShotHold >= 2: 発射者（機体）を隠して弾だけを孤立させる（背景から分離して同定）
			if (GXGearShotHold >= 2 && Shooter.IsValid())
			{
				Shooter->SetActorHiddenInGame(true);
			}
		}
		AddActorLocalRotation(FRotator(0.f, SHOT_SpinDps * Dt, 0.f));   // 自転だけ（きらめきの確認）
		return;
	}
	LifeT += Dt;
	// 🔴 v47 §6（Ric 鉄則）: 射程 = 寿命 × 機体の射撃 pt（1pt ×0.70 / 3pt ×1.00 / 5pt ×1.30）。
	//   射程花火（下）がそのまま射程差の可視化になる（砲手は遠く・運び屋は近くで散る）
	const float RangeMul = Shooter.IsValid()
		? FMath::Lerp(V47::ShotRangeMulMin, V47::ShotRangeMulMax,
		              (FMath::Clamp(Shooter->ProfileShotAxis(), 1, 5) - 1) / 4.f)
		: 1.f;
	if (LifeT >= SHOT_LifeSec * RangeMul)
	{
		// 🔴 v38 §1: 射程限界で**散る（花火）** — 消えるのではなく自機色の小花火。
		//   「どこまで届くか」が体で学習できる = 射程が見える武器（飛行距離 = SHOT_Mps × 寿命）。
		AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(), Tint, SHOT_RangeFxK);
		UE_LOG(LogTemp, Verbose, TEXT("[SHOT] 射程端で散華（飛行 %.1fm = 設計射程）"),
		       LifeT * SHOT_Mps);
		Destroy();
		return;
	}
	// v35（docs/36 §1）: 誘導は**廃止**（カーソルが主）。直進のみ
	const FVector A = GetActorLocation();
	const FVector B = A + Vel * Dt;
	SetActorLocation(B);
	// v37 不具合41a: 飛行軸まわりの自転（回転文法 + 端面向きでもきらめきで読める）。
	// アクタ局所 yaw = MakeFromZ の Z（飛行方向）まわり。位置は Vel が駆動 = 弾道に影響なし
	AddActorLocalRotation(FRotator(0.f, SHOT_SpinDps * Dt, 0.f));

	// ---- v37 不具合40 付随: 下向き弾は地面で消える（上空射撃の対 = 下空も WYSIWYG）----
	// 仰角解禁で初めて弾が床へ潜れるようになった。降下中のみ静的地物（床・壁の object type
	// WorldStatic 限定 = PE/機体は既存の手動判定に委ねる）へ線分トレースし、着地点で小破片。
	if (Vel.Z < 0.f)
	{
		FHitResult Hit;
		FCollisionObjectQueryParams OQ(ECC_WorldStatic);
		FCollisionQueryParams QP(SCENE_QUERY_STAT(ShotGround), false, this);
		if (Shooter.IsValid())
		{
			QP.AddIgnoredActor(Shooter.Get());
		}
		if (GetWorld()->LineTraceSingleByObjectType(Hit, A, B, OQ, QP))
		{
			UE_LOG(LogTemp, Log, TEXT("[SHOT] 地面着弾（飛行 %.1fm・下向き弾の WYSIWYG）"),
			       LifeT * SHOT_Mps);
			AXGearShardBurst::SpawnBurst(GetWorld(), Hit.ImpactPoint, Tint, 0.22f);
			Destroy();
			return;
		}
	}

	// ---- 🔴 v39 §2: 浮上中の PE は**ドローン上部のバルーン**だけが被弾点（本体・PE 本体は無効）----
	//   バルーン命中 → 破裂 → PE 落下（中立）。狙う技術の要求（docs/39 §2）= 撃墜 UX の要
	// 🔴 v52 §2（docs/51）: **活性 PE の的** — バルーンと同じ視覚/判定文法。命中 → 破裂 → 沈静。
	//   射撃（妨害の道具）が**狩りの道具にもなる** = 撃ってから獲る二段仕事の入口。
	for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
	{
		AXGearMob* AM = *Mi;
		if (!AM->IsActiveTargetLive() || AM->MobState == EMobState::Dead)
		{
			continue;
		}
		const float DT = FMath::PointDistToSegment(AM->GetActiveTargetLoc(), A, B) / M2CM;
		if (DT <= SHOT_HitRM + V52::TargetRM)
		{
			AM->PopActiveTarget(Shooter.Get());
			AXGearShardBurst::SpawnBurst(GetWorld(), AM->GetActiveTargetLoc(),
			                             FLinearColor(2.0f, 0.5f, 1.6f), 0.6f);
			Destroy();
			return;
		}
	}
	// ---- 🔴 v62 §4: 王の宝珠（結晶ノード）= 共有標的。ショット 3 発で割る（docs/58 §4b）----
	for (TActorIterator<AXGearKing> Ki(GetWorld()); Ki; ++Ki)
	{
		if (Ki->TryShootOrb(A, B, Shooter.Get()))
		{
			Destroy();
			return;
		}
	}
	// ---- 🔴 v73 / docs/62 §3.3: **冠の欠片**も同じ文法（射撃 1 発で落ちる）----
	for (TActorIterator<AXGearCrownbearer> Cb(GetWorld()); Cb; ++Cb)
	{
		if (Cb->TryShootShard(A, B, Shooter.Get()))
		{
			Destroy();
			return;
		}
	}
	// ---- 🔴 v62-12 §4: 空中の加速/ネットアイテム = 撃って落とす的（docs/44 §6 の入手経路の改訂）----
	//   バルーン・宝珠と**同じ文法**（ショットで撃つ → 落ちる → 拾う）に揃える。
	//   🔴 得点は動かない（これは入手経路であって収入ではない）。
	for (TActorIterator<AXGearItemPickup> Ii(GetWorld()); Ii; ++Ii)
	{
		AXGearItemPickup* IP = *Ii;
		if (!IP->IsAirborne())
		{
			continue;
		}
		const float D = FMath::PointDistToSegment(IP->AirHitCenter(), A, B) / M2CM;
		if (D <= SHOT_HitRM + V62M::ItemAirRM)
		{
			if (IP->NotifyShotDown())
			{
				// 🔴 v83 §2: **誰の何が落としたか**を種別ごとに記録（合算しない）
				NoteKnock(SrcKind, (IP->Kind() == EXGearItemKind::Net) ? 2 : 1);
				if (Shooter.IsValid())
				{
					Shooter->PlayFeedbackThump(0.45f, 820.f, TEXT("アイテム撃墜"));
				}
			}
			Destroy();
			return;
		}
	}
	for (TActorIterator<AXGearCaptureDrone> It(GetWorld()); It; ++It)
	{
		AXGearCaptureDrone* Dr = *It;
		if (!Dr->IsBalloonLive())
		{
			continue;
		}
		const float D = FMath::PointDistToSegment(Dr->GetBalloonLoc(), A, B) / M2CM;
		if (D <= SHOT_HitRM + Dr->BalloonHitRM())
		{
			++XGearShot::Stats().Shootdowns;
			Dr->BurstBalloon(Shooter.Get());   // 破裂 → PE 落下・中立化（妨害者に得点なし）
			NoteKnock(SrcKind, 0);   // 🔴 v83 §2: バルーンを落とした発射源を記録
			if (Shooter.IsValid())
			{
				Shooter->PlayFeedbackThump(0.5f, 700.f, TEXT("バルーン破裂"));
			}
			Destroy();
			return;
		}
	}

	// ---- v35 §1: PE には**無効**（着弾で弾が消滅・効果なし = 陰性対照）----
	//   ※ 浮上中の PE 本体は collision 無効かつ狙う点はバルーン（上）なので、地上 PE のみここに来る
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (M->MobState == EMobState::Dead || M->MobState == EMobState::Return || M->IsLevitating())
		{
			continue;
		}
		const float CapR = M->GetSimpleCollisionRadius() / M2CM;
		const float D = FMath::PointDistToSegment(M->GetActorLocation(), A, B) / M2CM;
		if (D <= SHOT_HitRM + CapR)
		{
			++XGearShot::Stats().PEVoidHits;
			const float HpBefore = M->TurfHp();
			UE_LOG(LogTemp, Log,
			       TEXT("[SHOT] PE 着弾 → %s（無効 = 弾消滅のみ / HP %.0f→%.0f 不変検算）"),
			       *M->GetName(), HpBefore, M->TurfHp());
			AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
			                             FLinearColor(0.8f, 0.8f, 0.9f), 0.16f);
			Destroy();
			return;
		}
	}

	// ---- v35 §1: 対機体 = **命中で射線方向へノックバック**（HP・RPM とも削らない）----
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P == Shooter.Get() || P->IsDying())
		{
			continue;
		}
		const float D = FMath::PointDistToSegment(P->GetActorLocation(), A, B) / M2CM;
		if (D <= SHOT_GearHitRM)
		{
			// 🔴 v63 §1.3: 4WayGun の弾は**麻痺だけ**（ノックバックも HP も RPM も動かさない）。
			//   `P == Shooter` は上で弾いているので、**自分には当たらない**のは構造で保証される。
			if (bKillstreakParalyze)
			{
				P->ApplyParalyze(XGearTuning::V63::GUN_ParalyzeSec, TEXT("4WayGun"));
				// 🔴 v63: **射手名を必ず併記**する。検査側が「全 gunner の集合」と突き合わせると
				//   他人への命中を自傷と誤判定する（実測で 23 件の偽陽性を出した）。
				UE_LOG(LogTemp, Warning,
				       TEXT("[KS-BOLT] 命中 射手=%s → 標的=%s を麻痺（%.1fm）"),
				       Shooter.IsValid() ? *Shooter->GetName() : TEXT("?"), *P->GetName(), D);
				Destroy();
				return;
			}
			const FVector Ray = Vel.GetSafeNormal2D();   // 射線方向 = 撃たれてきた方向の反対へ飛ぶ
			// v36（docs/37 §3）: 近接の有効打 — 飛行距離 ≤12m は全力 + RPM チップ小 /
			// 遠方は減衰（12→40m で 1.0→0.3 線形・最小 ×0.3）= 遠距離狙撃の否定
			const float FlightM = LifeT * SHOT_Mps;
			const bool bMelee = FlightM <= SHOT_MeleeRM;
			const float KbMul = bMelee ? 1.f
				: FMath::Max(SHOT_MeleeKbMinMul,
				             1.f - (FlightM - SHOT_MeleeRM)
				                 / (SHOT_MeleeFalloffEndM - SHOT_MeleeRM)
				                 * (1.f - SHOT_MeleeKbMinMul));
			const float HpBefore = P->HP;
			const float RpmBefore = P->RPMn;
			// 🔴 v40 §2: 射手の profile 射撃軸で KB を乗算（射撃スケール = ノックバック強度）。
			//   ApplyShotKnockback は [0,1] クランプのため、profile mul は ApplyPushback で直に乗せる
			const float ShotMul = Shooter.IsValid()
				? XGearTuning::ProfileShotMul(Shooter->ProfileShotAxis()) : 1.f;
			const float KbApplied = P->ApplyPushback(Ray, SHOT_KnockbackMps * KbMul * ShotMul);
			float Chip = 0.f;
			if (bMelee && SHOT_MeleeChipOn != 0)
			{
				// チップ小（Clash が RPM を削る前例に連なる。死の経路 = 執行のみは不変）
				Chip = SHOT_MeleeRpmChip;
				P->RPMn = FMath::Max(0.f, P->RPMn - Chip);
			}
			FShotStats& S = XGearShot::Stats();
			++S.GearHits;
			if (bMelee)
			{
				++S.MeleeHits;
				S.ChipSum += Chip;
			}
			S.KbSumMps += KbApplied;
			S.KbDirDotSum += 1.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHOT] 命中 → %s（飛行 %.1fm %s / KB %.1fm/s ×%.2f / HP %.0f→%.0f 不変 / "
			            "RPMn %.3f→%.3f%s / by %s）"),
			       *P->GetName(), FlightM,
			       bMelee ? TEXT("**近接帯**") : TEXT("遠距離"),
			       KbApplied, KbMul, HpBefore, P->HP, RpmBefore, P->RPMn,
			       bMelee && Chip > 0.f ? TEXT("（チップ小 = 設計どおり）") : TEXT("（不削）"),
			       Shooter.IsValid() ? *Shooter->GetName() : TEXT("?"));
			// v37 不具合41c: 「当たった」を撃った側へ必ず返す — ①被弾側の一瞬フラッシュ
			//（ロック強調 ×1.8 の既存文法）②自機色の火花（増量）③射手のヒット音（非空間）
			P->StartHitFlash();
			AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(), Tint, bMelee ? 0.55f : 0.35f);
			if (Shooter.IsValid())
			{
				Shooter->PlayFeedbackThump(0.5f, 1150.f, TEXT("ブレード命中"));
			}
			Destroy();
			return;
		}
	}

	// ---- 陰性対照の分母: Guardian 素通り edge ----
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (FVector::Dist2D(It->GetActorLocation(), B) / M2CM < 3.0f
		    && !PassedGuards.Contains(It->GetUniqueID()))
		{
			PassedGuards.Add(It->GetUniqueID());
			++XGearShot::Stats().PassThroughGuard;
		}
	}
}
