// XGearKing.cpp — 🔴 v62 §4 ラスボス「王の降臨」（docs/58 §4）実装
#include "XGearKing.h"
#include "XGearGTProbe.h"
#include "XGearCrownbearer.h"
#include "XGearF1GameMode.h"   // v73 docs/62 §3: 欠片の host

#include "Camera/CameraActor.h"   // 🔴 v62-13 §2: 発現の寄りカメラ

#include "XGearTuning.h"
#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearVfx.h"

#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"

using namespace XGearTuning;

// 🔴 v62 §4 検査（docs/56 類型A = 別駆動源）: 視線を切ると執行が止まることの陰性対照。
//   1 = 視線の捕捉を停止（mark を作らない）→ 執行 0 になるはず（= 執行は視線駆動であって単独タイマーでない）。
// ══════ 🔴 v162 §2b（docs/70 §2）: **王の視線の「見え」を出さない** ══════
//   🔴 消すのは**王の方だけ**。ガーディアンの視線（AXGearWarden の GazeSpot/GazeDecal/
//      GazeBeam）は Ric が「ステージ内の光源にもなりえる」として明示的に残せと裁定
//      している（v62-13）ので**触っていない**。
//   🔴 消すのは**見え**であって機構ではない。巡回 → MARKED → 猶予 → なすりつけ
//      （docs/57）は不変で、MARKED の警告は HUD 側（DrawMarked = 縮むリング + 脈動音）に
//      独立して在る。したがって「気づけないまま死ぬ」にはならない。
//   ⚠ 下の `xgear.KingGazeOff` とは**別の軸**。あちらは機構を止める陰性対照（Cheat）、
//      こちらは見えだけを止める保留スイッチ。混同しないこと。
//   ⚪ `xgear.KingGazeLook 1` で戻る。
int32 GXGearKingGazeLook = 0;
static FAutoConsoleVariableRef CVarXGearKingGazeLook(
	TEXT("xgear.KingGazeLook"), GXGearKingGazeLook,
	TEXT("v162 §2b: 王の視線の見え（瞳＋眼の光）。既定 0 = 出さない / 1 = 戻す（機構は不変）"));

static int32 GXGearKingGazeOff = 0;
static FAutoConsoleVariableRef CVarXGearKingGazeOff(
	TEXT("xgear.KingGazeOff"), GXGearKingGazeOff,
	TEXT("v62 §4 陰性対照: 1=王の視線捕捉を停止（執行が視線駆動である証明用）"), ECVF_Cheat);

// 🔴 v62 §3 [Q]2（docs/58 §3）: 封鎖外側の機体を視線が最優先（外に居る=見られやすい圧・RPM 減衰と併存）。
//   1 = 外側最優先（既定）/ 0 = 従来のランダム巡回（OFF/ON で被視認差を実測する陰性対照）。
// 🔴 v62-7（Ric 裁定）: §3 外縁封鎖の撤廃に伴い**既定 0（外側優先なし = ランダム巡回）**へ退役
//   （封鎖リングが無い以上「外側」の概念が消滅）。1 = 旧挙動（ロールバック・§3 復活時のみ意味を持つ）。
static int32 GXGearKingOuterBias = 0;
static FAutoConsoleVariableRef CVarXGearKingOuterBias(
	TEXT("xgear.KingOuterBias"), GXGearKingOuterBias,
	TEXT("v62-7: 0=ランダム巡回（既定・§3 撤廃）/ 1=封鎖外側優先（旧・§3 復活時のみ）"), ECVF_Default);

// 🔴 v62-4 §3（Ric 裁定・王の高度是正）: カメラは -65° 見下ろし固定（見上げ不可）。高い王は原理的に
//   映らない → **低くホバーさせる**。CFG（実描画で確定・Ric 最終）。既定は「見える高さ」へ是正。
static float GXGearKingHoverAlt = -1.f;   // -1 = 設計値 V62K::KingHoverAltM を使う
static FAutoConsoleVariableRef CVarXGearKingHoverAlt(
	TEXT("xgear.KingHoverAlt"), GXGearKingHoverAlt,
	TEXT("v62-4 §3: 王のホバー高度[m]（-1=設計値）。-65° 見下ろしカメラで全身が入る低さへ"), ECVF_Default);

// 🔴 v62-8 §2（Ric 裁定）: 宝珠の破壊可能数 = 1（旧 3）。cvar で A/B（-1 = 設計値 = 1）。
//   1 発化の意図 = 30s のボス戦で宝珠が実際に割れる回数を増やす（docs/59 C-2 = bot の破壊率が低い）。
static int32 GXGearKingOrbHp = -1;
static FAutoConsoleVariableRef CVarXGearKingOrbHp(
	TEXT("xgear.KingOrbHp"), GXGearKingOrbHp,
	TEXT("v62-8 §2: 宝珠を割るのに要するショット数（-1=設計値 1 / 3=旧仕様）"), ECVF_Default);

static int32 KingOrbHpEff()
{
	return (GXGearKingOrbHp > 0) ? GXGearKingOrbHp : V62K::KingOrbHp;
}

// 🔴 v73: 冠持ち（docs/62 §3）も同じ資産ローダを使う（経路を増やさない）
UStaticMesh* XGearLoadAIMeshShared(const TCHAR* Dir);
static UStaticMesh* LoadAIMesh(const TCHAR* Path)
{
	TArray<FAssetData> Found;
	if (IAssetRegistry* AR = IAssetRegistry::Get())
	{
		AR->GetAssetsByPath(FName(Path), Found, true);
	}
	for (const FAssetData& A : Found)
	{
		if (A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh")))
		{
			return Cast<UStaticMesh>(A.GetAsset());
		}
	}
	return nullptr;
}

// ============================================================================
//  AXGearKingOrb — 宝珠（結晶ノード）
// ============================================================================
AXGearKingOrb::AXGearKingOrb()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("OrbMesh"));
	SetRootComponent(Mesh);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 判定は射線トレース（バルーンと同法）
	Mesh->SetCastShadow(false);
	// 🔴 v62-17 §2（Ric 実走「宝珠の光感が確認できなかった」の是正）:
	//   **宝珠にはライトが 1 つも無かった**（メッシュのみ = 自発光だけ）。
	//   v62-16 ■9「オーブ光量」で私が直したのは `AXGearOrb` = **残骸粒**であり、
	//   `AXGearKingOrb` = **宝珠**とは別クラスだった（名前の衝突で取り違えた）。
	//   docs/13 §25y 要件①「実ライトで面を照らす」に従い、実ライトを付ける。
	//   8〜12 個が周回するので 1 個あたりは控えめに（律速と白飛びの両方を避ける）。
	//   `xgear.KingOrbLm <lm>` で実走調整（0 = CFG 既定）。
	OrbLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("KingOrbLight"));
	OrbLight->SetupAttachment(Mesh);
	OrbLight->SetIntensity(XGearTuning::V62K::KingOrbLm);
	OrbLight->SetAttenuationRadius(XGearTuning::V62K::KingOrbLightRM * 100.f);
	OrbLight->SetLightColor(FColor(255, 214, 140));   // 琥珀〜金（docs/54 §1d の王のトーン）
	OrbLight->SetCastShadows(false);
	Hp = float(KingOrbHpEff());
}

void AXGearKingOrb::InitOrb(AXGearKing* InKing, UStaticMesh* Crystal, bool bKeepMaterial,
                            float InPhaseDeg, float InVPhaseDeg)
{
	King = InKing;
	PhaseDeg = InPhaseDeg;
	VPhaseDeg = InVPhaseDeg;
	Hp = float(KingOrbHpEff());
	if (Crystal && Mesh)
	{
		Mesh->SetStaticMesh(Crystal);
		const FVector Ext = Crystal->GetBounds().BoxExtent;
		const float Raw = 2.f * FMath::Max3(Ext.X, Ext.Y, Ext.Z);
		const float S = (Raw > 1.f) ? (V62K::KingOrbSpanM * M2CM / Raw) : 1.f;
		Mesh->SetWorldScale3D(FVector(S));
	}
	// 🔴 v62-6: KING_ORB_01（Ric 意匠 = 結晶格子+割れ目+シアン発光がベイク済み）は**原マテリアル保持**
	//   （King §3 と同じ = glow で形を食わない）。fallback（無彩色 SHARD/Cone）のときだけ glow を注入。
	if (bKeepMaterial)
	{
		Mid = nullptr;   // 原テクスチャをそのまま出す（割れ目/格子が読める）
	}
	else
	{
		Mid = XGearMakeGlowMid(this, FLinearColor(1.7f, 1.35f, 2.2f), 2.0f);
		if (Mid && Mesh) { Mesh->SetMaterial(0, Mid); }
	}
	bLive = true;
}

// 🔴 v73 / docs/62 §3.3: 冠の欠片。**宝珠と同じ機構**で、host と周回半径だけが違う。
void AXGearKingOrb::InitShard(AXGearCrownbearer* InCrown, UStaticMesh* Crystal, bool bKeepMaterial,
                              float InPhaseDeg, float InVPhaseDeg, float InRadiusM)
{
	InitOrb(nullptr, Crystal, bKeepMaterial, InPhaseDeg, InVPhaseDeg);
	Crown = InCrown;
	OrbitRM = InRadiusM;
	// 🔴 docs/62 §3.3: 冠の欠片は**射撃 1 発**で落ちる（王の宝珠は 3 発）。
	//   機構は同じでも**仕様が違う**ので、ここで明示的に上書きする。
	Hp = float(V73::CrownShardHp);
}

UStaticMesh* XGearLoadAIMeshShared(const TCHAR* Dir)
{
	return LoadAIMesh(Dir);
}

float AXGearKingOrb::HitRM() const
{
	return FMath::Max(1.0f, V62K::KingOrbSpanM * V62K::KingOrbHitMulM);
}

bool AXGearKingOrb::TakeShot(AActor* Shooter)
{
	if (!IsLive()) { return false; }
	Hp -= 1.f;
	// 命中の閃光（接触点。球体禁止法 = glow でなく火花）
	AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
	                             FLinearColor(2.2f, 1.8f, 2.6f), 0.3f);
	if (Hp <= 0.f)
	{
		bBroken = true;
		if (AXGearKing* K2 = King.Get()) { K2->OnOrbBroken(this); }
		else if (AXGearCrownbearer* C2 = Crown.Get()) { C2->OnShardBroken(this); }
		return true;
	}
	// まだ割れない: ひび（発光を強める = GlowColor を上げる）
	if (Mid) { Mid->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(1.7f, 1.35f, 2.2f) * 3.4f); }
	return false;
}

void AXGearKingOrb::BeginPlay()
{
	Super::BeginPlay();
}

void AXGearKingOrb::Tick(float Dt)
{
	XGEAR_GT_SCOPE("KingOrb.Tick");
	Super::Tick(Dt);
	// 🔴 v73: host は王か冠持ち。中心だけが違い、挙動は共通（機構を分岐させない）。
	AXGearKing* K = King.Get();
	AActor* HostA = K ? static_cast<AActor*>(K) : static_cast<AActor*>(Crown.Get());
	if (!bLive || bBroken || !HostA) { return; }
	// 🔴 v74: 周回角速度も host 別（冠持ちは遅い = 当てやすい / C-35 の是正）
	const float SpinDegS = Crown.IsValid() ? V73::CrownShardSpinDegS : V62K::KingOrbSpinDegS;
	PhaseDeg = FMath::Fmod(PhaseDeg + SpinDegS * Dt, 360.f);
	PulseT += Dt;
	const FVector C = HostA->GetActorLocation();
	const float A = FMath::DegreesToRadians(PhaseDeg);
	const float R = (OrbitRM > 0.f ? OrbitRM : V62K::KingOrbRadiusM) * M2CM;
	const float Vz = FMath::Sin(FMath::DegreesToRadians(VPhaseDeg) + PulseT * 0.6f)
		* V62K::KingOrbVSpreadM * M2CM;
	SetActorLocation(C + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, Vz));
	AddActorLocalRotation(FRotator(40.f * Dt, 70.f * Dt, 0.f));
	if (Mid)
	{
		const float P = 0.5f + 0.5f * FMath::Sin(PulseT * 3.0f);
		Mid->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(1.7f, 1.35f, 2.2f) * (1.6f + 0.8f * P));
	}
}

// ============================================================================
//  AXGearKing — 王（ボス本体）
// ============================================================================
AXGearKing::AXGearKing()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("KingBody"));
	SetRootComponent(Body);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 本体は射線を止めない（宝珠が的）
	Body->SetCastShadow(false);

	Pupil = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("KingPupil"));
	Pupil->SetupAttachment(Body);
	Pupil->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pupil->SetCastShadow(false);

	EyeLit = CreateDefaultSubobject<UPointLightComponent>(TEXT("KingEyeLit"));
	EyeLit->SetupAttachment(Body);
	EyeLit->SetIntensity(0.f);
	// ══════ 🔴 v156 [Q]3 裁定: **輝度ではなく半径で決める** ══════
	//   旧 2600cm = 26m。王は**高度 20m** に浮くので、地面に届くのは残り 6m 分だけ。
	//   → 半径 = **高度 + 照らしたい広がり**（20 + 24 = 44m）。
	//   ⚪ ガーディアンの視線で 3 版溶かした AttenuationRadius の罠と同じ形。
	EyeLit->SetAttenuationRadius(XGearTuning::V62K::KingLightRM * 100.f);
	EyeLit->SetLightColor(FLinearColor(1.0f, 0.72f, 0.30f));   // 琥珀（王 = 君主・血の赤を避ける docs/54 §1d）
	EyeLit->SetCastShadows(false);
}

AXGearKing* AXGearKing::SpawnKing(UWorld* W, const FVector& CenterGround)
{
	if (!W) { return nullptr; }
	const FVector Start(CenterGround.X, CenterGround.Y,
	                    CenterGround.Z + V62K::KingSkyAltM * M2CM);
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearKing* K = W->SpawnActor<AXGearKing>(AXGearKing::StaticClass(),
	                                          Start, FRotator::ZeroRotator, SP);
	if (K)
	{
		K->CenterGroundW = CenterGround;
		K->SkyZCm = Start.Z;
		const float HoverM = (GXGearKingHoverAlt >= 0.f) ? GXGearKingHoverAlt : V62K::KingHoverAltM;
		K->HoverZCm = CenterGround.Z + HoverM * M2CM;
	}
	return K;
}

void AXGearKing::BeginPlay()
{
	Super::BeginPlay();
	// 本体メッシュ（KING_01・静的）。バウンズからランタイム正規化（不具合36 同法）。
	if (UStaticMesh* SM = LoadAIMesh(TEXT("/Game/XGear/AI/KING_01")))
	{
		Body->SetStaticMesh(SM);
		const FVector Ext = SM->GetBounds().BoxExtent;
		const float Raw = 2.f * FMath::Max(Ext.X, Ext.Y);
		const float S = (Raw > 1.f) ? (V62K::KingSpanM * M2CM / Raw) : 1.f;
		Body->SetWorldScale3D(FVector(S));
		EyeSpanCm = FMath::Max(80.f, V62K::KingSpanM * M2CM * 0.18f);
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 本体ロード KING_01 実測差し渡し %.1fm → conform %.1fm（×%.3f）"),
		       Raw / M2CM, V62K::KingSpanM, S);
	}
	else
	{
		// プロキシ先行（アセット未取込でも挙動を成立させる = docs/58 §4e）。
		if (UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
		{
			Body->SetStaticMesh(Cube);
			Body->SetWorldScale3D(FVector(V62K::KingSpanM));
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 🔴 KING_01 未取込 → プロキシ（Cube）で降臨（content 取込で本体へ差し替わる）"));
	}
	// 🔴 v62-5 §3（Ric 調査・王の黄変の是正）: v62-4 は全スロットを琥珀 glow に**置換**していた
	//   → KING_01 のベイク済みテクスチャ（Ric の意匠色）を覆い隠していた（= 黄変の主因＝副作用 (ii)）。
	//   → **原資産のマテリアルを保持**（勝手な再着色をしない）。白飛びは EyeLit 減光（既対応）で抑える。
	//   BodyMid は瞳/演出用に生成だけしておき、Body には**適用しない**（原色を尊重）。
	BodyMid = XGearMakeGlowMid(this, FLinearColor(1.0f, 0.72f, 0.34f), 0.9f);
	// （Body->SetMaterial は行わない = KING_01 の原テクスチャがそのまま出る）

	// 🔴 v62-8 §3（必須条項「王が全時間帯で読めること」）: 太陽を消したので、原マテリアル保持の
	//   KING_01 は外光を失う。**シアンの滲む外殻**（M_XG_Bleed ×1.015）を被せて輪郭と体積だけを
	//   立てる — 意匠は覆わない（加算・片面・フレネル縁なので中身が透けて残る = docs/13 §19）。
	//   Ric の指定色「暗青緑の結晶体 + シアン」に従い、縁だけがシアンに滲む。
	if (Body && Body->GetStaticMesh())
	{
		BodyBleed = NewObject<UStaticMeshComponent>(this, TEXT("KingBodyBleed"));
		BodyBleed->SetupAttachment(Body);
		BodyBleed->RegisterComponent();
		BodyBleed->SetStaticMesh(Body->GetStaticMesh());
		BodyBleed->SetRelativeScale3D(FVector(1.015f));
		BodyBleed->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BodyBleed->SetCastShadow(false);
		BodyBleed->SetReceivesDecals(false);
		BodyBleedMid = XGearMakeBleedMid(this, FLinearColor(0.32f, 1.35f, 1.55f),
		                                 V62K::KingSpanM * M2CM, 0.85f);
		if (BodyBleedMid)
		{
			const int32 NM = FMath::Max(1, BodyBleed->GetNumMaterials());
			for (int32 i = 0; i < NM; ++i) { BodyBleed->SetMaterial(i, BodyBleedMid); }
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] v62-8 §3 本体の可読性: シアンの滲む外殻を付与（×1.015・材=M_XG_Bleed）"
			            " — 太陽 0 でも王が読める（意匠は原マテリアル保持のまま透ける）"));
		}
		else
		{
			BodyBleed->SetVisibility(false);
			UE_LOG(LogTemp, Error,
			       TEXT("[KING] 🔴 M_XG_Bleed 不在 → 王の滲む外殻なし。太陽 0 の版では王が暗い可能性"
			            "（10_build_f2.py を実行すること）"));
		}
	}

	// 眼: 追従する光の瞳（蓋の眼の作法を流用 = 瞳＋発光）。
	if (UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		Pupil->SetStaticMesh(Sph);
		Pupil->SetWorldScale3D(FVector(EyeSpanCm / 100.f * 0.6f));
	}
	PupilMid = XGearMakeGlowMid(this, FLinearColor(2.2f, 1.5f, 0.6f), 3.0f);
	if (PupilMid) { Pupil->SetMaterial(0, PupilMid); }
	GazeLoc = CenterGroundW;
}

void AXGearKing::PracticeSkipDescent()
{
	if (Phase != EKingPhase::Descend) { return; }
	Phase = EKingPhase::Boss;
	PhaseT = 0.f;
	SpawnOrbs();
	UE_LOG(LogTemp, Warning,
	       TEXT("[PRACTICE] 王の降臨 30s を飛ばして**ボス相**へ（確認部屋は前提を迂回する）"));
}

void AXGearKing::SpawnOrbs()
{
	if (bOrbsSpawned) { return; }
	bOrbsSpawned = true;
	// ══════ 🔴 v143 §3 / docs/69 §3（Ric 裁定）: **ぼんぼり = 王の宝珠を出さない** ══════
	//   「亜空間実装によりオブジェクトへの射撃は不要になった」
	//   🔴 **資産は消していない**（KING_ORB_01 も台帳もそのまま）。参照だけ外す。
	//      `xgear.KingOrbs 1` で復帰できる（復帰可能にしておく = docs/69 §3.2）。
	//   🔴 **冠の欠片は無傷**。同じ `AXGearKingOrb` クラスを使うが、
	//      host が違い（InitShard / Crownbearer）、ここは通らない。
	//      クラスごと消すと中ボスが死ぬ（docs/69 §3.2 の警告どおり）。
	extern int32 XGearKingOrbsEnabled();
	if (XGearKingOrbsEnabled() == 0)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 🔴 v143 §3: 宝珠（ぼんぼり）は**出しません**"
		            "（射撃→PE の導線は亜空間が置換 / 資産は保持・xgear.KingOrbs 1 で復帰）"));
		return;
	}
	// 🔴 v62-6: 宝珠の意匠 = KING_ORB_01（Ric 生成）。現行の SHARD/Cone 流用は退役（fallback に残す）。
	UStaticMesh* Crystal = LoadAIMesh(TEXT("/Game/XGear/AI/KING_ORB_01"));
	const bool bKeepMat = (Crystal != nullptr);   // KING_ORB_01 が在れば原マテリアル保持
	if (!Crystal) { Crystal = LoadAIMesh(TEXT("/Game/XGear/AI/SHARD_01")); }
	if (!Crystal) { Crystal = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone")); }
	UE_LOG(LogTemp, Warning,
	       TEXT("[KING] 宝珠メッシュ = %s"),
	       bKeepMat ? TEXT("KING_ORB_01（原意匠・原マテリアル保持）") : TEXT("fallback（SHARD/Cone + glow）"));
	const int32 N = V62K::KingOrbN;
	for (int32 i = 0; i < N; ++i)
	{
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AXGearKingOrb* Orb = GetWorld()->SpawnActor<AXGearKingOrb>(
			AXGearKingOrb::StaticClass(), BodyLoc(), FRotator::ZeroRotator, SP);
		if (Orb)
		{
			Orb->InitOrb(this, Crystal, bKeepMat, 360.f * float(i) / float(N), 90.f * float(i));
			Orbs.Add(Orb);
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[KING] 宝珠 %d 個 周回開始（%d 発で割る → 落下 → ネット捕獲 → 高得点 / v62-8 §2）"),
	       Orbs.Num(), KingOrbHpEff());
}

int32 AXGearKing::LiveOrbCount() const
{
	int32 N = 0;
	for (const AXGearKingOrb* O : Orbs) { if (O && O->IsLive()) { ++N; } }
	return N;
}

bool AXGearKing::NearestOrbLoc(const FVector& From, FVector& OutLoc) const
{
	float Best = 1e18f;
	bool bFound = false;
	for (const AXGearKingOrb* O : Orbs)
	{
		if (!O || !O->IsLive()) { continue; }
		const float D = FVector::DistSquared(O->OrbLoc(), From);
		if (D < Best) { Best = D; OutLoc = O->OrbLoc(); bFound = true; }
	}
	return bFound;
}

bool AXGearKing::TryShootOrb(const FVector& A, const FVector& B, AActor* Shooter)
{
	if (Phase != EKingPhase::Boss) { return false; }
	AXGearKingOrb* Best = nullptr;
	float BestHitD = 1e9f;
	float ClosestD = 1e9f;
	for (AXGearKingOrb* O : Orbs)
	{
		if (!O || !O->IsLive()) { continue; }
		const float D = FMath::PointDistToSegment(O->OrbLoc(), A, B) / M2CM;
		ClosestD = FMath::Min(ClosestD, D);
		if (D <= SHOT_HitRM + O->HitRM() && D < BestHitD)
		{
			BestHitD = D;
			Best = O;
		}
	}
	// 診断: 弾が宝珠にどれだけ近づけているか（0 命中の切り分け = docs/56 存在≠命中）
	static float sMinApproach = 1e9f;
	if (ClosestD < sMinApproach)
	{
		sMinApproach = ClosestD;
		if (ClosestD < 8.f)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 診断: 弾の宝珠最接近 %.1fm（判定閾 %.1fm）"),
			       ClosestD, SHOT_HitRM + V62K::KingOrbSpanM * V62K::KingOrbHitMulM);
		}
	}
	if (Best)
	{
		Best->TakeShot(Shooter);
		return true;
	}
	return false;
}

void AXGearKing::OnOrbBroken(AXGearKingOrb* Orb)
{
	if (!Orb) { return; }
	// 割れた宝珠 = 落下 → 地面に**金 XL 級の捕獲 Mob**として着地（既存のネット捕獲経済へ）。
	const FVector OrbW = Orb->OrbLoc();
	FVector Land(OrbW.X, OrbW.Y, CenterGroundW.Z);
	{
		FHitResult H;
		FCollisionObjectQueryParams OQ(ECC_WorldStatic);
		FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearKingOrbLand), false, this);
		if (GetWorld()->LineTraceSingleByObjectType(
				H, OrbW + FVector(0, 0, 100.f), OrbW - FVector(0, 0, V62K::KingSkyAltM * M2CM), OQ, QP))
		{
			Land.Z = H.ImpactPoint.Z;
		}
	}
	// 落下の軌跡（宝珠 → 地面）を火花で示す（球体禁止法 = 接触点の閃光）
	AXGearShardBurst::SpawnBurst(GetWorld(), OrbW, FLinearColor(2.0f, 1.6f, 2.4f), 0.5f);
	++OrbsBroken;
	const FTransform Tf(FRotator::ZeroRotator, Land);
	if (AXGearMob* M = GetWorld()->SpawnActorDeferred<AXGearMob>(
			AXGearMob::StaticClass(), Tf, nullptr, nullptr,
			ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn))
	{
		M->ModelKey = TEXT("MON_CRUSHER_TITAN");   // XL 級（150 点級）
		M->bKingOrbReward = true;                  // 🔴 v62-4: 退去掃討の対象外（王の獲物として残す）
		M->FinishSpawning(Tf);
		M->RespecModel(TEXT("MON_CRUSHER_TITAN"), &Land);
		M->MakeGoldPermanent();                    // 金 ×3 = ラストゴールドと同格・独占しにくい複数個
		// 🔴 v62-12 §3: 着地の瞬間を**派手に**（Ric 裁定 = ライト感が足りない）。
		//   全球の大きい一撃 + 上向き円錐の粒 = 「割れて散り、光が舞い上がる」。
		//   🔴 新規ライトは足さない（既存 ShardBurst の Flash のみ = v30 規約）。
		AXGearShardBurst::SpawnBurst(GetWorld(), Land + FVector(0, 0, 80.f),
		                             FLinearColor(2.4f, 1.9f, 0.7f), 1.15f, nullptr, 35.f, 2.2f);
		{
			FVector Up(0.f, 0.f, 1.f);
			AXGearShardBurst::SpawnBurst(GetWorld(), Land + FVector(0, 0, 40.f),
			                             FLinearColor(2.4f, 1.9f, 0.7f), 0.55f, &Up, 24.f, 1.6f);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 宝珠 割れる（%d 発）→ 落下 (%.0f,%.0f)m → KING_DROP = 金 XL 捕獲 Mob 着地"
		            "（提灯発光 = 内側から滲む・外殻の意匠は保持 / ネットで獲れ = 高得点）/ 残り宝珠 %d"),
		       KingOrbHpEff(), Land.X / M2CM, Land.Y / M2CM, LiveOrbCount());
	}
	Orb->Destroy();
}

void AXGearKing::BeginReturn()
{
	if (Phase == EKingPhase::Return || Phase == EKingPhase::Done) { return; }
	Phase = EKingPhase::Return;
	PhaseT = 0.f;
	// 宝珠を退去（王とともに天へ）
	for (AXGearKingOrb* O : Orbs) { if (O) { O->Destroy(); } }
	Orbs.Reset();
	Marked = nullptr;
	UE_LOG(LogTemp, Warning,
	       TEXT("[KING] 帰還開始 — 王は天へ戻る（蓋が閉じる）/ 帳簿: 宝珠 割れ %d / 王の執行 %d 回 / "
	            "視線 外側 %d・内側 %d（[Q]2 = 外側最優先 %s）"),
	       OrbsBroken, Executions, MarksOutside, MarksInside,
	       GXGearKingOuterBias ? TEXT("ON") : TEXT("OFF"));
}

void AXGearKing::UpdateGaze(float Dt)
{
	XGEAR_GT_SCOPE("King.UpdateGaze");
	// 陰性対照: 視線を切ると mark を作らない = 執行が起きない（docs/56 類型A の証明）。
	if (GXGearKingGazeOff != 0)
	{
		Marked = nullptr;
		GazeLoc = FMath::VInterpTo(GazeLoc, CenterGroundW, Dt, 6.f);
		return;
	}
	// 高速巡回: mark が無ければ CycleT ごとに射程内の生存プレイヤーから 1 体を選ぶ。
	if (!Marked.IsValid() || Marked->IsDying())
	{
		Marked = nullptr;
		CycleT += Dt;
		if (CycleT >= V62K::KingGazeCycleSec)
		{
			CycleT = 0.f;
			TArray<AXGearPawn*> Cand;      // 射程内 全候補
			TArray<AXGearPawn*> Outside;   // 封鎖外側（[Q]2 = 最優先）
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				AXGearPawn* P = *It;
				if (!P || P->IsDying()) { continue; }
				if (FVector::Dist2D(P->GetActorLocation(), BodyLoc()) / M2CM > V62K::KingGazeReachM)
				{
					continue;
				}
				Cand.Add(P);
				if (OuterRingRM > 0.f
				    && FVector::Dist2D(P->GetActorLocation(), OuterCenter) / M2CM > OuterRingRM)
				{
					Outside.Add(P);   // 封鎖外側 = 見られやすい
				}
			}
			// [Q]2（docs/58 §3）: 外側が居れば最優先で捕捉（重み最大化）。OuterBias 0 = ランダム（陰性対照）。
			const bool bUseOuter = (GXGearKingOuterBias != 0) && (Outside.Num() > 0);
			TArray<AXGearPawn*>& Pool = bUseOuter ? Outside : Cand;
			if (Pool.Num() > 0)
			{
				Marked = Pool[FMath::RandRange(0, Pool.Num() - 1)];
				GraceLeft = V62K::KingGazeGraceSec;
				const bool bMarkOutside = (OuterRingRM > 0.f)
					&& (FVector::Dist2D(Marked->GetActorLocation(), OuterCenter) / M2CM > OuterRingRM);
				if (bMarkOutside) { ++MarksOutside; } else { ++MarksInside; }
				UE_LOG(LogTemp, Warning,
				       TEXT("[KING] 視線捕捉 %s（%s）— 猶予 %.0fs（なすりつけよ・切れれば王が執行）"),
				       *Marked->GetName(), bMarkOutside ? TEXT("封鎖外側=最優先") : TEXT("内側"), GraceLeft);
			}
		}
	}
	else
	{
		GraceLeft -= Dt;
		if (GraceLeft <= 0.f)
		{
			ExecuteMarked();
		}
	}
	// 瞳の追従（なめらか）。標的が無ければアリーナ中央を舐める。
	const FVector Want = Marked.IsValid() ? Marked->GetActorLocation() : CenterGroundW;
	GazeLoc = FMath::VInterpTo(GazeLoc, Want, Dt, 6.f);
}

void AXGearKing::ExecuteMarked()
{
	AXGearPawn* P = Marked.Get();
	Marked = nullptr;
	GraceLeft = 0.f;
	if (!P || P->IsDying()) { return; }
	// 光条による焼灼（Luna 不在 = 王自身が執行）。ExecuteKill を流用（HP=0 → シャード → respawn）。
	AXGearShardBurst::SpawnBurst(GetWorld(), P->GetActorLocation(),
	                             FLinearColor(2.4f, 1.2f, 0.4f), 0.9f);
	P->ExecuteKill(this, TEXT("製品:王の光条"));
	++Executions;
	UE_LOG(LogTemp, Warning, TEXT("[KING] 🔴 猶予切れ → 王が執行 %s（降下する眼の光条）"), *P->GetName());
}

void AXGearKing::Tick(float Dt)
{
	XGEAR_GT_SCOPE("King.Tick");
	Super::Tick(Dt);
	LifeT += Dt;
	PhaseT += Dt;
	BobT += Dt;
	TickBossRevealCam(Dt);   // 🔴 v62-13 §2: 発現の寄りカメラ（保持の満了 / 入力で即復帰）
	// 冠（本体）の微速回転
	AddActorLocalRotation(FRotator(0.f, V62K::KingCrownSpinDeg * Dt, 0.f));

	switch (Phase)
	{
	case EKingPhase::Descend:
	{
		// 🔴 v62-14 §4: **上空から出てくるところ**を注視し、降下の軌跡を追う。
		if (!bRevealStarted)
		{
			bRevealStarted = true;
			StartBossRevealCam();
		}
		const float K = FMath::Clamp(PhaseT / V62K::KingDescendSec, 0.f, 1.f);
		const float Ke = 1.f - FMath::Square(1.f - K);   // ease-out（重々しく降りる）
		const FVector L = GetActorLocation();
		SetActorLocation(FVector(L.X, L.Y, FMath::Lerp(SkyZCm, HoverZCm, Ke)));
		if (K >= 1.f)
		{
			Phase = EKingPhase::Boss;
			PhaseT = 0.f;
			SpawnOrbs();
			UE_LOG(LogTemp, Warning, TEXT("[KING] 降臨完了 → ボス戦（宝珠が的・視線が巡回）"));
			// 🔴 v62-14 §4（Ric 裁定）: 注視は**降臨の開始**で始まり降下を追尾する（下の Descend 参照）。
			//   ここ（降臨完了）での開始は v62-13 の実装。上空から出てくる所を見せられないので移した。
			// 🔴 v62-13 §2: （旧）2 回目の注視 = ここ（王本体の発現）。
			//   1 回目（降臨の告知）は撤廃した — 高空の王は框めても小さくしか写らないため。
			//   ここでは**王に寄ったカメラ**（16m = 視角 53°・FOV 90° の約 6 割）を出し、
			//   威容が画面を占める状態にする。操作を奪う時間は最小限・入力で即キャンセル。
			// StartBossRevealCam();   // v62-14 §4 で降臨開始へ移動
		}
		break;
	}
	case EKingPhase::Boss:
	{
		// 浮遊（bob）
		const FVector L = GetActorLocation();
		const float Bob = FMath::Sin(BobT / V62K::KingBobPeriodS * 2.f * PI) * V62K::KingBobAmpM * M2CM;
		SetActorLocation(FVector(L.X, L.Y, HoverZCm + Bob));
		UpdateGaze(Dt);
		break;
	}
	case EKingPhase::Return:
	{
		const float K = FMath::Clamp(PhaseT / V62K::KingReturnSec, 0.f, 1.f);
		const FVector L = GetActorLocation();
		SetActorLocation(FVector(L.X, L.Y, FMath::Lerp(HoverZCm, SkyZCm, K)));
		if (K >= 1.f)
		{
			Phase = EKingPhase::Done;
			SetActorHiddenInGame(true);
		}
		break;
	}
	default:
		break;
	}

	// 🔴 v162 §2b: 保留中は瞳も眼の光も出さない（機構は不変 = MARKED は HUD で読める）
	if (GXGearKingGazeLook == 0)
	{
		if (Pupil) { Pupil->SetVisibility(false, true); }
		if (EyeLit) { EyeLit->SetIntensity(0.f); }
	}
	// 眼（瞳＋光）の追従: 本体の前下に瞳を出し、GazeLoc の方向へずらす。
	if (Phase == EKingPhase::Boss || Phase == EKingPhase::Descend)
	{
		const FVector Bl = BodyLoc();
		FVector Dir = (GazeLoc - Bl); Dir.Z = FMath::Min(Dir.Z, -1.f);
		Dir = Dir.GetSafeNormal();
		const FVector EyeW = Bl + FVector(0, 0, -EyeSpanCm * 0.2f) + Dir * EyeSpanCm * 1.1f;
		if (Pupil) { Pupil->SetWorldLocation(EyeW); }
		if (EyeLit && GXGearKingGazeLook != 0)
		{
			EyeLit->SetWorldLocation(EyeW);
			const bool bMarked = Marked.IsValid();
			EyeLit->SetIntensity(bMarked ? 9000.f : 4500.f);   // v62-4 §3: 白飛び是正（旧 90000 = 形を呑む）
			// 執行が近いほど瞳が鋭く（猶予の可視化 = 情報であって計器の嘘ではない）
			EyeLit->SetLightColor(bMarked && GraceLeft < 3.f
				? FLinearColor(1.0f, 0.5f, 0.18f) : FLinearColor(1.0f, 0.72f, 0.30f));
		}
		if (PupilMid)
		{
			PupilMid->SetVectorParameterValue(TEXT("GlowColor"),
				FLinearColor(2.2f, 1.5f, 0.6f) * (Marked.IsValid() ? 4.2f : 2.6f));
		}
	}
	else if (EyeLit)
	{
		EyeLit->SetIntensity(0.f);
	}
}

// ================= 🔴 v62-13 §2: 王本体の発現の注視カメラ（寄り）=================
//   v62-8 の注視は**向きだけ**を変える実装だったので、高空 180m の王は框めても
//   占有 0.26% にしかならなかった（= 見せたいものが見えていない）。
//   本節は **ViewTarget を王の傍に置いたカメラへ差し替える**（寄る）。
//   規約（v62-9 [Q]1 の裁定を踏襲）:
//     ・保持は最小限（V62N::KingGaze2HoldSec 1.8s）
//     ・入力は凍結しない。**何か入力があれば即キャンセル**して自機へ戻す
//     ・カット禁止 = 往復とも V62N::KingGaze2LerpSec で補間
//     ・cvar `xgear.KingRevealCam 0` で完全無効
// 🔴 v62-13 §2: 発現の寄りカメラの ON/OFF（既定 1 / 0 = カメラを一切動かさない）
int32 GXGearKingRevealCam = 1;
static FAutoConsoleVariableRef CVarXGearKingRevealCam(
	TEXT("xgear.KingRevealCam"), GXGearKingRevealCam,
	TEXT("v62-13 §2: 1=王本体の発現で寄りカメラ（既定）/ 0=無効（カメラを動かさない）"),
	ECVF_Default);

void AXGearKing::StartBossRevealCam()
{
	if (GXGearKingRevealCam == 0) { return; }
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC) { return; }
	APawn* P = PC->GetPawn();
	if (!P) { return; }

	const FVector KingC = BodyLoc();
	// 🔴 プレイヤーの側に置く（王を挟んで反対側に回り込むと、切り替わった瞬間に
	//   自分がどこを向いていたか判らなくなる = 酔いと迷子の原因）。
	FVector Away = (P->GetActorLocation() - KingC);
	Away.Z = 0.f;
	Away = Away.GetSafeNormal();
	if (Away.IsNearlyZero()) { Away = FVector(1.f, 0.f, 0.f); }
	const FVector CamPos = KingC + Away * V62N::KingGaze2DistM * M2CM
		+ FVector(0.f, 0.f, V62N::KingGaze2RiseM * M2CM);
	// 🔴 向きは**幾何から算出**（定数で決め打ちしない = v62-8 §5 と同じ作法）。
	//   王の中心を見る = 高度が変わっても全身が框に入る。
	const FRotator Look = (KingC - CamPos).Rotation();

	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ACameraActor* Cam = GetWorld()->SpawnActor<ACameraActor>(
		ACameraActor::StaticClass(), CamPos, Look, SP);
	if (!Cam) { return; }
	RevealCam = Cam;
	RevealCamT = V62N::KingGaze2HoldSec;
	PC->SetViewTargetWithBlend(Cam, V62N::KingGaze2LerpSec, EViewTargetBlendFunction::VTBlend_EaseInOut, 2.f);
	// 🔴 v155 §3: **操作を奪っているか**を機械で言う（容疑を推測で書かない）。
	//   SetViewTargetWithBlend は**視点**を移すだけで、**入力は無効化していない**。
	//   ただし自機が見えないので、実質**狙えない**。両方を記録する。
	UE_LOG(LogTemp, Warning,
	       TEXT("[DESCENT] 🔴 注視カメラ: 視点=カメラへ移動 / **入力は無効化していない**"
	            "（DisableInput を呼んでいない = 移動・射撃は可能）｜ "
	            "ただし自機が框に無いので**狙いは付けられない** ｜ 保持 %.1fs"),
	       V62N::KingGaze2HoldSec);
	// 🔴 v156 §2b: **t=300 より前に終わるか**を実測で言う（主張でなく数字）。
	if (const AXGearF1GameMode* Gm2 = AXGearF1GameMode::Get(GetWorld()))
	{
		const float Now2 = Gm2->SessionTime();
		const float End2 = Now2 + V62N::KingGaze2LerpSec + V62N::KingGaze2HoldSec;
		UE_LOG(LogTemp, Warning,
		       TEXT("[DESCENT-T] 🔴 注視の開始 t=%.1fs / 補間 %.1fs + 保持 %.1fs → "
		            "**終了 t=%.1fs** ｜ 300 より前か = **%s**（はみ出し %.1fs）"),
		       Now2, V62N::KingGaze2LerpSec, V62N::KingGaze2HoldSec, End2,
		       (End2 <= 300.f) ? TEXT("はい") : TEXT("🔴 いいえ"), FMath::Max(0.f, End2 - 300.f));
	}
	// 見かけの大きさを**その場で計算して記録**する（「寄った」を主張でなく数字で持つ）。
	const float D = FMath::Max(1.f, (KingC - CamPos).Size()) / M2CM;
	const float AngDeg = FMath::RadiansToDegrees(2.f * FMath::Atan2(V62K::KingSpanM * 0.5f, D));
	UE_LOG(LogTemp, Warning,
	       TEXT("[KING] v62-13 §2 発現の注視カメラ（**寄り**）: 距離 %.1fm / 見かけ %.0f°"
	            "（差し渡し %.0fm）/ 保持 %.1fs / 補間 %.2fs / 入力で即キャンセル"
	            " — 1 回目（降臨の告知）は撤廃済み"),
	       D, AngDeg, V62K::KingSpanM, V62N::KingGaze2HoldSec, V62N::KingGaze2LerpSec);
}

void AXGearKing::TickBossRevealCam(float Dt)
{
	XGEAR_GT_SCOPE("King.TickBossRevealCam");
	if (RevealCamT <= 0.f) { return; }
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC) { RevealCamT = 0.f; return; }
	// 入力で即キャンセル（v62-9 [Q]1 = 明示キーを足さず「触ったら戻る」）
	bool bCancel = false;
	if (APawn* P = PC->GetPawn())
	{
		if (const AXGearPawn* XP = Cast<AXGearPawn>(P))
		{
			bCancel = XP->HasRecentInput();
		}
	}
	// 🔴 v62-14 §4: **降下を追尾する**（王は降りるので、固定カメラだと framing から外れる）。
	//   距離・向きの決め方は開始時と**同じ式**を使う（別の framing ロジックを書かない）。
	if (ACameraActor* C = RevealCam.Get())
	{
		const FVector KingC = BodyLoc();
		FVector Away = C->GetActorLocation() - KingC;
		Away.Z = 0.f;
		Away = Away.GetSafeNormal();
		if (Away.IsNearlyZero()) { Away = FVector(1.f, 0.f, 0.f); }
		const FVector Want = KingC + Away * V62N::KingGaze2DistM * M2CM
			+ FVector(0.f, 0.f, V62N::KingGaze2RiseM * M2CM);
		// 追従は補間（カットしない・王の落下に貼り付きすぎない）
		C->SetActorLocation(FMath::VInterpTo(C->GetActorLocation(), Want, Dt, 3.5f));
		C->SetActorRotation((KingC - C->GetActorLocation()).Rotation());
	}
	RevealCamT -= Dt;
	if (RevealCamT <= 0.f || bCancel)
	{
		RevealCamT = 0.f;
		if (APawn* P = PC->GetPawn())
		{
			PC->SetViewTargetWithBlend(P, V62N::KingGaze2LerpSec,
			                           EViewTargetBlendFunction::VTBlend_EaseInOut, 2.f);
		}
		if (ACameraActor* C = RevealCam.Get())
		{
			C->SetLifeSpan(V62N::KingGaze2LerpSec + 0.5f);   // 補間が終わってから消す
		}
		RevealCam = nullptr;
		UE_LOG(LogTemp, Warning, TEXT("[KING] v62-13 §2 注視カメラ終了（%s）"),
		       bCancel ? TEXT("入力で即キャンセル") : TEXT("保持時間の満了"));
	}
}
