// XGearItemPickup.cpp — v44 §6 拾得アイテム（加速・ネット / docs/44 §6）
#include "XGearItemPickup.h"
#include "XGearGTProbe.h"

// 🔴 v86 §1: 高度 census のトグル（既定 ON = 不具合の再発を黙らせない）
static int32 GXGearItemAltCensus = 1;
static FAutoConsoleVariableRef CVarXGearItemAltCensus(
	TEXT("xgear.ItemAltCensus"), GXGearItemAltCensus,
	TEXT("v86 §1: 空中アイテムの高度を時系列で census（1=ON）"), ECVF_Cheat);
bool XGearItemAltCensus() { return GXGearItemAltCensus != 0; }

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

// 🔴 v62-17 §2: 空中出現の高度を Ric が実走で詰められるように（0 以下 = CFG 既定 6.0m）。
//   12m は画角の外だった（pitch -11°・FOV 85° → 画面上端 +16.3° → 34m 以遠でしか映らない）。
static float GXGearItemAirH = 0.f;
static FAutoConsoleVariableRef CVarXGearItemAirH(
	TEXT("xgear.ItemAirH"), GXGearItemAirH,
	TEXT("v62-17: アイテムの空中出現高度[m]（0 = CFG 既定 6.0 / 12 で v62-16 以前）"),
	ECVF_Default);
static float XGearItemAirHM()
{
	return (GXGearItemAirH > 0.f) ? GXGearItemAirH : XGearTuning::V62M::ItemAirHM;
}

AXGearItemPickup::AXGearItemPickup()
{
	PrimaryActorTick.bCanEverTick = true;
	// 統一文法（§6a）: ガラス箱 + 緑下光 + 回転 = セムテックスと**同じ器**。中身だけ違う。
	Case = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Case"));
	SetRootComponent(Case);
	Case->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Case->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Case->SetStaticMesh(Cube.Object);
		// 🔴 v47 §7: 0.5m 級へ縮小（Ric「大きすぎ」）— セムテックスと同じショーケース文法の小型版
		Case->SetWorldScale3D(FVector(ITEM_CaseSpanM));
	}
	// v47 §7: ケース材 = 透明ショーケース（エッジ薄発光 0.06 = §3a と同文法。既定グリッド材の残置を是正）
	bCaseMidPending = true;
	// 🔴 v45 §3a: 統一文法の改訂に追従 — 光は**中身が放つ**（内部光・蛍光黄緑 = docs/16 改訂）
	GreenLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("GreenLight"));
	GreenLight->SetupAttachment(Case);
	GreenLight->SetRelativeLocation(FVector(0, 0, -14.f));   // v47 §7: ケース内・下方（照らし上げ = §3a 同文法）
	GreenLight->SetIntensity(SMTX_GreenLm);
	// 🔴 v62-16 ■2: 減衰 7m のままでは **空中 12m の的が地面を一切照らせない**
	//   （v62-12 §4 で空中へ出したとき、この半径を直し忘れていた = ■2 の真因）。
	GreenLight->SetAttenuationRadius(V62Q::ItemLightRM * M2CM);
	GreenLight->SetLightColor(FColor(170, 255, 60));   // 蛍光黄緑 = 拾得（v45）
	GreenLight->SetCastShadows(false);
}

// 🔴 v46 §4 受け入れ経路: 中身の 3D（Ric 生成の glb → 02 KEYS → uasset）。到着までは
//   エンジンプロキシで続行 — ただし [ITEM] 起動ログで機械判別（「黙ってプロキシ」を踏まない）。
//   規格 = 0.5m conform / 原点=重心 / tris ≤15k / 無彩色発光（色は容器の蛍光黄緑が担う）。
// 🔴 v62-15 §1: 受け入れ枠（v46 §4）を実資産で解禁した。
//   旧枠は `ITEM_SPEED_01` を想定していたが、届いたのは **ITEM_BOOST_01**（名もパスも違う）。
//   **ログ名も含めて実名へ揃える**（プロキシ残置ゼロ = 「登録・マテリアル・ログ名・非表示アクタ」）。
//   材は**資産のまま**（Tripo 焼き込み = 継ぎ目・面が読める。King §3 と同法で再着色しない）。
static UStaticMesh* ResolveItemContentMesh(EXGearItemKind K)
{
	static bool bLoaded[3] = {false, false, false};
	static UStaticMesh* Cached[3] = {nullptr, nullptr, nullptr};
	const int32 I = (K == EXGearItemKind::Boost) ? 0 : (K == EXGearItemKind::Net ? 1 : 2);
	if (bLoaded[I])
	{
		return Cached[I];
	}
	bLoaded[I] = true;
	const TCHAR* P = (I == 0)
		? TEXT("/Game/XGear/AI/ITEM_BOOST_01/ITEM_BOOST_01_ai/StaticMeshes/ITEM_BOOST_01_ai.ITEM_BOOST_01_ai")
		: (I == 1)
		? TEXT("/Game/XGear/AI/ITEM_NET_01/ITEM_NET_01_ai/StaticMeshes/ITEM_NET_01_ai.ITEM_NET_01_ai")
		: TEXT("/Game/XGear/AI/ITEM_MASH_02/ITEM_MASH_02_ai/StaticMeshes/ITEM_MASH_02_ai.ITEM_MASH_02_ai");
	if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, P))
	{
		SM->AddToRoot();   // 不具合39 規約（docs/34 §9）: プロセス寿命キャッシュは GC ルート固定
		const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
		UE_LOG(LogTemp, Warning,
		       TEXT("[ITEM] glb 中身 %s uasset 実測 資産寸=(%.2f, %.2f, %.2f)m → ランタイム正規化 0.5m"),
		       I == 0 ? TEXT("ITEM_BOOST_01") : (I == 1 ? TEXT("ITEM_NET_01") : TEXT("ITEM_MASH_02")), Span.X, Span.Y, Span.Z);
		Cached[I] = SM;
		return SM;
	}
	UE_LOG(LogTemp, Warning, TEXT("[ITEM] %s glb なし → プロキシ意匠で続行（到着後 02 KEYS を解禁）"),
	       I == 0 ? TEXT("ITEM_SPEED_01") : (I == 1 ? TEXT("ITEM_NET_01") : TEXT("ITEM_MASH_02")));
	return nullptr;
}

void AXGearItemPickup::SetKind(EXGearItemKind K)
{
	ItemKind = K;
	// 🔴 v52 §1b（docs/51・Ric 指定）: ショーケース光を**種別の色**にする（色が種別を語る）。
	//   ネット = 赤 / 加速 = 青 / マッシュ = 蛍光黄緑のまま（石像 + エッジ発光が識別を担う）。
	//   セムテックス（別クラス）は蛍光黄緑のまま = 拾得の共通文法は色の下に残る。
	if (GreenLight)
	{
		const FColor C = (K == EXGearItemKind::Net)
			? FColor(V52::ItemNetR, V52::ItemNetG, V52::ItemNetB)
			: (K == EXGearItemKind::Boost)
			? FColor(V52::ItemBstR, V52::ItemBstG, V52::ItemBstB)
			: FColor(170, 255, 60);
		GreenLight->SetLightColor(C);
		// v52: 色付き光はコアが白飛びしやすい（glow --near で青コア 67% を実測）→ 光量 0.75 倍。
		//   40m の色識別は保ちつつ、至近で「白い点」に化けるのを避ける（docs/13 §19）
		if (K != EXGearItemKind::Mash)
		{
			// 🔴 v62-16 ■2: 距離が伸びた分だけ底上げする（光源の法則 = 地面を色で照らす）
			GreenLight->SetIntensity(SMTX_GreenLm * V52::ItemColorLmK * V62Q::ItemLightLmK);
		}
		UE_LOG(LogTemp, Log, TEXT("[ITEM] 色 v52: %s = (%d,%d,%d)"),
		       (K == EXGearItemKind::Net) ? TEXT("ネット/赤")
		           : (K == EXGearItemKind::Boost) ? TEXT("加速/青") : TEXT("マッシュ/黄緑"),
		       C.R, C.G, C.B);
	}
	for (UStaticMeshComponent* S : Silhouette)
	{
		if (S) { S->DestroyComponent(); }
	}
	Silhouette.Empty();
	// 🔴 v46 §4: 正規 glb が居ればそれを中身に（0.5m 正規化・材は資産のまま = 無彩色発光。
	//   色は容器の蛍光黄緑が乗る = docs/46 §4 の分担）。無ければ従来プロキシへ。
	if (UStaticMesh* Content = ResolveItemContentMesh(K))
	{
		UStaticMeshComponent* S = NewObject<UStaticMeshComponent>(this, TEXT("SilGlb"));
		S->SetupAttachment(Case);
		S->RegisterComponent();
		S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		S->SetCastShadow(false);
		S->SetUsingAbsoluteScale(true);
		S->SetStaticMesh(Content);
		const float SpanM = FMath::Max(0.05f, Content->GetBounds().BoxExtent.GetMax() * 2.f / M2CM);
		S->SetWorldScale3D(FVector(0.35f / SpanM));   // v47 §7: 0.5m 箱の中身 = 0.35m（取込倍率は信じない）
		S->SetRelativeLocation(FVector(0.f, 0.f, 3.f));
		Silhouette.Add(S);
		return;
	}
	auto Mk = [&](const TCHAR* Name, const TCHAR* MeshPath, const FVector& Rel, const FVector& Scale,
	              const FRotator& Rot) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* S = NewObject<UStaticMeshComponent>(this, Name);
		S->SetupAttachment(Case);
		S->RegisterComponent();
		S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		S->SetCastShadow(false);
		S->SetUsingAbsoluteScale(true);
		if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, MeshPath))
		{
			S->SetStaticMesh(M);
		}
		S->SetRelativeLocation(Rel);
		S->SetWorldScale3D(Scale);
		S->SetRelativeRotation(Rot);
		Silhouette.Add(S);
		return S;
	};
	if (ItemKind == EXGearItemKind::Boost)
	{
		// 加速 = 前向きの矢羽（Cone×2 を横倒し = ブースターのシルエット / UE プロキシで可 = docs/44 §6a）
		// v47 §7: 0.5m 箱に合わせ縮小（±14→±8cm・0.42→0.16）
		UStaticMeshComponent* A = Mk(TEXT("SilA"), TEXT("/Engine/BasicShapes/Cone.Cone"),
		                             FVector(0.f, -8.f, 2.f), FVector(0.10f, 0.10f, 0.16f),
		                             FRotator(-90.f, 0.f, 0.f));
		UStaticMeshComponent* B = Mk(TEXT("SilB"), TEXT("/Engine/BasicShapes/Cone.Cone"),
		                             FVector(0.f, 8.f, 2.f), FVector(0.10f, 0.10f, 0.16f),
		                             FRotator(-90.f, 0.f, 0.f));
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, FLinearColor(0.35f, 1.5f, 0.6f), 1.2f))
		{
			if (A) { A->SetMaterial(0, Mid); }
			if (B) { B->SetMaterial(0, Mid); }
		}
	}
	else if (ItemKind == EXGearItemKind::Mash)
	{
		// 🔴 v48 §4: マッシュ = 赤ブロック + 白タイル 2 穴（Ric 意匠のプロキシ。glb 到着済み =
		//   ResolveItemContentMesh が ITEM_MASH_02 を返せばそちらが優先される）
		UStaticMeshComponent* R = Mk(TEXT("SilR"), TEXT("/Engine/BasicShapes/Cube.Cube"),
		                             FVector(0.f, 0.f, 2.f), FVector(0.30f, 0.20f, 0.14f),
		                             FRotator::ZeroRotator);
		if (UMaterialInstanceDynamic* MidR = XGearMakeGlowMid(this, FLinearColor(1.5f, 0.12f, 0.10f), 0.8f))
		{
			if (R) { R->SetMaterial(0, MidR); }
		}
		for (int32 i = 0; i < 2; ++i)
		{
			UStaticMeshComponent* W = Mk(*FString::Printf(TEXT("SilW%d"), i),
			                             TEXT("/Engine/BasicShapes/Cube.Cube"),
			                             FVector(0.f, (i == 0 ? -6.f : 6.f), 10.f),
			                             FVector(0.07f, 0.07f, 0.02f), FRotator::ZeroRotator);
			if (UMaterialInstanceDynamic* MidW = XGearMakeGlowMid(
					this, FLinearColor(1.2f, 1.2f, 1.2f), 0.6f))
			{
				if (W) { W->SetMaterial(0, MidW); }
			}
		}
	}
	else
	{
		// ネット = 小さな鉄球三つ組（NET_BALL の三球ボーラスの意匠を流用）
		for (int32 i = 0; i < 3; ++i)
		{
			const float Ang = 2.f * PI * i / 3.f;
			UStaticMeshComponent* S = Mk(*FString::Printf(TEXT("Sil%d"), i),
			                             TEXT("/Engine/BasicShapes/Sphere.Sphere"),
			                             FVector(FMath::Cos(Ang) * 8.f, FMath::Sin(Ang) * 8.f, 2.f),
			                             FVector(0.08f), FRotator::ZeroRotator);   // v47 §7 縮小
			if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(
					this, FLinearColor(0.3f, 0.9f, 1.6f), 1.2f))
			{
				if (S) { S->SetMaterial(0, Mid); }
			}
		}
	}
}

void AXGearItemPickup::Tick(float Dt)
{
	XGEAR_GT_SCOPE("ItemPickup.Tick");
	Super::Tick(Dt);
	T += Dt;
	if (bCaseMidPending && Case)
	{
		bCaseMidPending = false;
		// v47 §3a 改: ソリッド箱 → 12 エッジ枠（中身が構造的に見える = §7 ショーケース文法）
		Case->SetVisibility(false);
		XGearBuildShowcaseFrame(this, Case, ITEM_CaseSpanM,
		                        FLinearColor(0.15f, 0.9f, 0.35f), 0.5f, CaseBars);
	}
	// ゆっくり回転（統一文法）
	Spin += SMTX_ItemSpinDps * Dt;
	SetActorRotation(FRotator(0.f, Spin, 0.f));

	// 🔴 v86 §1: **「浮いている」を持続状態として測る**（docs/56 §1b）。
	//   v76 の検証は census（出現数 = バルーン数）だけで、**高度を測っていなかった**。
	//   付いているのに浮いていなければ機能していないのと同じ。
	//   → 状態・実高度・目標高度・バルーンの有無を**時系列で**出す。
	if (XGearItemAltCensus())
	{
		AltLogT -= Dt;
		if (AltLogT <= 0.f)
		{
			AltLogT = 1.0f;
			const float NowZ = GetActorLocation().Z;
			const float WantZ = TargetGroundZ + XGearItemAirHM() * M2CM;
			UE_LOG(LogTemp, Warning,
			       TEXT("[ITEM-ALT] t=%.1f %s 状態=%s / 実高度 **%.2fm**（地面から %.2fm）"
			            " / 目標 %.2fm / 差 **%+.2fm** / バルーン=%d"),
			       T, (ItemKind == EXGearItemKind::Boost) ? TEXT("加速")
			          : (ItemKind == EXGearItemKind::Net ? TEXT("ネット") : TEXT("その他")),
			       (AirState == EAirState::Hover) ? TEXT("**滞空**")
			          : (AirState == EAirState::Fall ? TEXT("落下") : TEXT("🔴 接地")),
			       NowZ / M2CM, (NowZ - TargetGroundZ) / M2CM, WantZ / M2CM,
			       (NowZ - WantZ) / M2CM, Balloon ? 1 : 0);
		}
	}

	// ================= 🔴 v62-12 §4: 空中 → 落下 → 接地 =================
	if (AirState == EAirState::Hover)
	{
		// 空に浮いて**動いている**（止まった点は背景に溶ける）。上下の揺れ + 自転は上の Spin。
		HoverPhase += Dt;
		const FVector L = GetActorLocation();
		SetActorLocation(FVector(L.X, L.Y,
			TargetGroundZ + (XGearItemAirHM() + 0.35f * FMath::Sin(HoverPhase * 1.6f)) * M2CM));
		return;   // 🔴 空中は**接触で拾えない**（撃ち落とさないと手に入らない）
	}
	if (AirState == EAirState::Fall)
	{
		const FVector L = GetActorLocation();
		const float NextZ = L.Z - V62M::ItemFallMps * M2CM * Dt;
		if (NextZ <= TargetGroundZ + 30.f)
		{
			SetActorLocation(FVector(L.X, L.Y, TargetGroundZ + 30.f));
			AirState = EAirState::Ground;
			GroundSinceT = T;
			// 🔴 v86 §1: **着地したらバルーンを外す**。
			//   バルーンは「空に在る = 撃って落とせ」という的の印なので、
			//   地面に着いた個体に残っていると「空中アイテムが落ちたまま」に見える
			//   （Ric 実描画の不具合。実測 = 接地なのにバルーン付きが 加速 41 / ネット 40 件）。
			//   🔴 v76 の census は「出現数 = バルーン数」しか見ておらず、
			//     **外れるべき時に外れているか**を測っていなかった（docs/56 §1b）。
			if (Balloon)
			{
				Balloon->DestroyComponent();
				Balloon = nullptr;
				UE_LOG(LogTemp, Warning,
				       TEXT("[ITEM-BALLOON] 着地につきバルーンを外した %s"
				            " — 的の印は**空に在る間だけ**"),
				       (ItemKind == EXGearItemKind::Boost) ? TEXT("加速") : TEXT("ネット"));
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[ITEM] v62-12 §4 着地 %s at(%.0f,%.0f) — 接触で拾える（寿命 %.0fs）"),
			       (ItemKind == EXGearItemKind::Boost) ? TEXT("加速") : TEXT("ネット"),
			       L.X / M2CM, L.Y / M2CM, V62M::ItemGroundLife);
		}
		else
		{
			SetActorLocation(FVector(L.X, L.Y, NextZ));
			return;   // 落下中も拾えない（着くまでが「落とした」の演出）
		}
	}
	// 接地後の寿命（拾われないまま残り続けない = 次の的が出る余地を作る）
	if (GroundSinceT >= 0.f && (T - GroundSinceT) > V62M::ItemGroundLife)
	{
		UE_LOG(LogTemp, Warning, TEXT("[ITEM] v62-12 §4 消滅（接地から %.0fs 拾われず）"),
		       V62M::ItemGroundLife);
		OnItemPicked.ExecuteIfBound();   // 再湧きを予約（GameMode 側の同じ窓を通す）
		Destroy();
		return;
	}
	// 拾得 = 接触（バフは自己強化・同種は残時間更新・異種は併存 = docs/31 §2.1 追記）
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P->IsDying() || P->bSessionFrozen)
		{
			continue;
		}
		if (FVector::Dist2D(P->GetActorLocation(), GetActorLocation()) / M2CM > 2.2f)
		{
			continue;
		}
		const double Now = GetWorld()->GetTimeSeconds();
		// 🔴 v48 §4: マッシュ = **保持アイテム**（セムテックスと同じ保持枠 1 個。バフではない）
		if (ItemKind == EXGearItemKind::Mash)
		{
			if (P->bSemtexHeld || P->bMashHeld)
			{
				continue;   // 保持枠が埋まっている = 素通り（semtex と同じ流儀）
			}
			P->bMashHeld = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[MASH] 拾得 → %s（保持 1/1・G で射出 = カーソル直進・硬直+押出）"),
			       *P->GetName());
			AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
			                             FLinearColor(1.4f, 0.3f, 0.25f), 0.35f);
			OnItemPicked.ExecuteIfBound();
			Destroy();
			return;
		}
		if (ItemKind == EXGearItemKind::Boost)
		{
			P->ItemBoostUntil = Now + V44::ItemBoostSec;   // 同種 = 残時間更新
			UE_LOG(LogTemp, Warning,
			       TEXT("[ITEM] 加速 拾得 → %s（最高速 ×%.2f / %.0fs）— 大ギアの追撃・逃走が立つ"),
			       *P->GetName(), V44::ItemBoostMul, V44::ItemBoostSec);
		}
		else
		{
			P->ItemNetUntil = Now + V44::ItemNetSec;
			UE_LOG(LogTemp, Warning,
			       TEXT("[ITEM] ネット 拾得 → %s（Lv +%d・上限 3 / %.0fs）— 小ギアが大物に手が届く"),
			       *P->GetName(), V44::ItemNetLvAdd, V44::ItemNetSec);
		}
		// 取得演出 = 箱が割れて中身が吸われる（既存 ShardBurst の流用・緑）
		AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
		                             FLinearColor(0.3f, 1.4f, 0.5f), 0.35f);
		OnItemPicked.ExecuteIfBound();
		Destroy();
		return;
	}
}

// ================= 🔴 v62-12 §4: 空中の的としての API =================
void AXGearItemPickup::MakeAirborne(float GroundZ)
{
	AirState = EAirState::Hover;
	TargetGroundZ = GroundZ;
	GroundSinceT = -1.f;
	const FVector L = GetActorLocation();
	SetActorLocation(FVector(L.X, L.Y, GroundZ + XGearItemAirHM() * M2CM));
	AttachBalloon();
}

// 🔴 v76 不合格②（Ric 裁定）: 空中出現には**必ずバルーンを付ける**。
//   PE（捕獲ドローン XGearCaptureDrone）と同じ作法・同じ文法で揃える:
//   本体の上に浮かぶ球 / 色は種別色 / 明るさは**本体の形を食わない**よう抑える
//   （v41 §2 の反省 = 白飛びで本体が消えてはならない）。
void AXGearItemPickup::AttachBalloon()
{
	if (Balloon) { return; }   // 二重付与しない
	Balloon = NewObject<UStaticMeshComponent>(this, TEXT("ItemBalloon"));
	Balloon->SetupAttachment(RootComponent);
	Balloon->RegisterComponent();
	Balloon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Balloon->SetCastShadow(false);
	if (UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		Balloon->SetStaticMesh(Sph);
		Balloon->SetRelativeScale3D(FVector(V76::ItemBalloonRM * 2.f));
		Balloon->SetRelativeLocation(FVector(0.f, 0.f, V76::ItemBalloonUpM * M2CM));
		// 色 = 種別色（ネット赤 / 加速青 = v52 §1 の色分けに従う）
		const FLinearColor C = (ItemKind == EXGearItemKind::Net)
			? FLinearColor(1.6f, 0.25f, 0.25f) : FLinearColor(0.25f, 0.6f, 1.7f);
		if (UMaterialInstanceDynamic* BMid = XGearMakeGlowMid(this, C, V76::ItemBalloonGlow))
		{
			Balloon->SetMaterial(0, BMid);
		}
	}
	// 🔴 種別を分けて census（docs/56 §1f = 合算しない）。「出現数 = バルーン数」を照合する。
	UE_LOG(LogTemp, Warning,
	       TEXT("[ITEM-BALLOON] %s にバルーン付与（半径 %.2fm / 上 %.2fm）"
	            "— 🔴 空中出現には**必ず**付く（PE と同じ作法）"),
	       (ItemKind == EXGearItemKind::Net) ? TEXT("ネット") : TEXT("加速"),
	       V76::ItemBalloonRM, V76::ItemBalloonUpM);
}

bool AXGearItemPickup::NotifyShotDown()
{
	if (AirState != EAirState::Hover)
	{
		return false;   // 既に落下中 / 接地済み = 二度撃っても意味を持たせない
	}
	AirState = EAirState::Fall;
	UE_LOG(LogTemp, Warning,
	       TEXT("[ITEM] v62-12 §4 撃墜 %s at(%.0f,%.0f) → 落下開始（%.0fm/s）"),
	       (ItemKind == EXGearItemKind::Boost) ? TEXT("加速") : TEXT("ネット"),
	       GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM, V62M::ItemFallMps);
	return true;
}

FVector AXGearItemPickup::AirHitCenter() const { return GetActorLocation(); }

float AXGearItemPickup::AirHitRadiusCm() { return V62M::ItemAirRM * M2CM; }
