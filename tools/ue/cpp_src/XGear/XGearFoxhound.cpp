// XGearFoxhound.cpp — 🔴 v63（docs/60 §1.4）
#include "XGearFoxhound.h"
#include "XGearCompat.h"
#include "XGearGTProbe.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/AnimInstance.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkinnedAsset.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "HAL/IConsoleManager.h"
#include "Rendering/SkeletalMeshRenderData.h"   // v67b C-34: 描画リソースの実在検査
#include "Components/PrimitiveComponent.h"      // v67b: 原点ずれの全数census
#include "Engine/Engine.h"
#include "Camera/PlayerCameraManager.h"   // v70: 描画カメラの真実源
#include "EngineUtils.h"

#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"   // v120 §3: 追突の火花（既存 API / 新規ライトなし）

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
}


using namespace XGearTuning;

// 取り込み経路（12_import_guardian_motions）が作る資産パス。Luna と同じ作法。
static const TCHAR* kFoxSK   = TEXT("/Game/XGear/AI/FOX_01/skel/SK_FOX_01.SK_FOX_01");
static const TCHAR* kFoxWalk = TEXT("/Game/XGear/AI/FOX_01/skel/A_FOX_01_walk.A_FOX_01_walk");

XGEAR5_API bool XGearFoxPatrolOnly();

// 🔴 v64 検証: 狐の速度を上書きして**複数速度**で歩容を測る（0 以下 = 通常解決）。
//   接地時間 = 可動域 ÷ 速度 なので、低速ほど接地が長くなり**フレーム量子化の影響が消える**。
static float GXGearFoxSpeed = 0.f;
static FAutoConsoleVariableRef CVarXGearFoxSpeed(
	TEXT("xgear.FoxSpeed"), GXGearFoxSpeed,
	TEXT("v64 検証: 狐の走行速度[m/s] を上書き（0=通常）"), ECVF_Cheat);

// 🔴 v68 C-30 撮影リグ: 狐を自機の斜め前に固定して**既存カメラの框に入れる**
//   （カメラを動かす方式は実視点に届かなかった = 本ファイル Tick のコメント参照）
static int32 GXGearFoxPark = 0;
static FAutoConsoleVariableRef CVarXGearFoxPark(
	TEXT("xgear.FoxPark"), GXGearFoxPark,
	TEXT("v68 C-30: 狐を自機の斜め前に固定（歩容は距離駆動なので本物のまま）"), ECVF_Cheat);
static float GXGearFoxParkFwdM = 7.0f;
static FAutoConsoleVariableRef CVarXGearFoxParkFwdM(
	TEXT("xgear.FoxParkFwd"), GXGearFoxParkFwdM, TEXT("v68: 固定位置の前方[m]"), ECVF_Cheat);
// 🔴 v69 対照（Ric 承認）: Skel の親の種別（0=素の SceneComponent = 不死鳥と同じ / 1=StaticMesh）
static int32 GXGearFoxSkelParent = 0;
static FAutoConsoleVariableRef CVarXGearFoxSkelParent(
	TEXT("xgear.FoxSkelParent"), GXGearFoxSkelParent,
	TEXT("v69 対照: 狐の Skel の親 0=SceneComponent（不死鳥と同じ）/ 1=StaticMeshComponent"),
	ECVF_Cheat);

// 🔴 v68 陰性対照: 狐の識別光の倍率（1.0 = 製品どおり / 0 = 消灯して本体だけ見る）
static float GXGearFoxLightMul = 1.0f;
static FAutoConsoleVariableRef CVarXGearFoxLightMul(
	TEXT("xgear.FoxLightMul"), GXGearFoxLightMul,
	TEXT("v68 切り分け: 狐の識別光の倍率（既定 1.0 = 製品不変 / 0 = 消灯）"), ECVF_Cheat);
static float GXGearFoxParkSideM = 3.0f;
static FAutoConsoleVariableRef CVarXGearFoxParkSideM(
	TEXT("xgear.FoxParkSide"), GXGearFoxParkSideM, TEXT("v68: 固定位置の横[m]"), ECVF_Cheat);

// 🔴 v67b C-34 census（Ric 指示）: **全スケルタル資産**を同じ 3 条件で測って並べる。
//   比較の要点 = SEN_*（Guardian = **Ric が見えていると承認済み**）と
//   FOX/PHX/LUNA（**一度も見えていない**）で**どの列が違うか**。
//   違う列があれば、それが C-34 の名前である（推測でなく対照で名指しする）。
static void XGearSkelCensus()
{
	static const TCHAR* kAll[] = {
		// 見えている側（対照の陽性）
		TEXT("/Game/XGear/AI/SEN_CORE_KEEPER/skel/SK_SEN_CORE_KEEPER.SK_SEN_CORE_KEEPER"),
		TEXT("/Game/XGear/AI/SEN_CRUSHER_WARDEN/skel/SK_SEN_CRUSHER_WARDEN.SK_SEN_CRUSHER_WARDEN"),
		TEXT("/Game/XGear/AI/SEN_VOID_LANCER/skel/SK_SEN_VOID_LANCER.SK_SEN_VOID_LANCER"),
		// 実走での見えが不明（Ric 確認事項）
		TEXT("/Game/XGear/AI/PE_ACT_HELL/skel/SK_PE_ACT_HELL.SK_PE_ACT_HELL"),
		TEXT("/Game/XGear/AI/PE_ACT_HELLHOUND/skel/SK_PE_ACT_HELLHOUND.SK_PE_ACT_HELLHOUND"),
		TEXT("/Game/XGear/AI/PE_ACT_PRISM_DEER/skel/SK_PE_ACT_PRISM_DEER.SK_PE_ACT_PRISM_DEER"),
		TEXT("/Game/XGear/AI/LUNA_01/skel/SK_LUNA_01.SK_LUNA_01"),
		// 一度も見えていない側（対照の陰性）
		TEXT("/Game/XGear/AI/FOX_01/skel/SK_FOX_01.SK_FOX_01"),
		TEXT("/Game/XGear/AI/PHX_01/skel/SK_PHX_01.SK_PHX_01"),
	};
	static const IConsoleVariable* CVarSN =
		IConsoleManager::Get().FindConsoleVariable(TEXT("r.Nanite.AllowSkinnedMeshes"));
	const int32 AllowSN = CVarSN ? CVarSN->GetInt() : -1;
	UE_LOG(LogTemp, Warning,
	       TEXT("[SKELCENSUS] ==== 全スケルタル資産 %d 件 / r.Nanite.AllowSkinnedMeshes=%d ===="),
	       (int32)UE_ARRAY_COUNT(kAll), AllowSN);
	for (const TCHAR* P : kAll)
	{
		USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, P);
		if (!M)
		{
			UE_LOG(LogTemp, Error, TEXT("[SKELCENSUS] 🔴 読込失敗: %s"), P);
			continue;
		}
		const FSkeletalMeshRenderData* RD = M->GetResourceForRendering();
		const int32 NLod   = RD ? RD->LODRenderData.Num() : -1;
		const int32 NVerts = (RD && NLod > 0) ? RD->LODRenderData[0].GetNumVertices() : -1;
		const int32 NBones = M->GetRefSkeleton().GetNum();
		const float RawH   = M->GetBounds().BoxExtent.Z * 2.f / M2CM;
		const bool  bNan   = XGearSkelNaniteOn(M);
		const int32 NMat   = M->GetMaterials().Num();
		// 材質が 1 枠も**有効でない**と、全フラグ正常のまま透明になる
		int32 NMatValid = 0;
		for (const FSkeletalMaterial& SM : M->GetMaterials())
		{
			if (SM.MaterialInterface) { ++NMatValid; }
		}
		FString Why;
		if (NLod < 0)                       { Why = TEXT("描画リソースが無い"); }
		else if (NLod == 0)                 { Why = TEXT("LOD が空"); }
		else if (NVerts <= 0)               { Why = TEXT("LOD0 の頂点が 0"); }
		else if (RawH < 0.2f || RawH > 200.f){ Why = FString::Printf(TEXT("bounds 異常 %.2fm"), RawH); }
		else if (bNan && AllowSN == 0)      { Why = TEXT("スケルタル Nanite × AllowSkinnedMeshes=0"); }
		else if (NMatValid == 0)            { Why = TEXT("有効な材質が 0 枠"); }
		UE_LOG(LogTemp, Warning,
		       TEXT("[SKELCENSUS] %-24s LOD=%d 頂点=%7d 骨=%3d raw高=%6.2fm Nanite=%d "
		            "材質=%d/%d コンパイル中=%d → %s"),
		       *M->GetName(), NLod, NVerts, NBones, RawH, bNan ? 1 : 0,
		       NMatValid, NMat, M->IsCompiling() ? 1 : 0,
		       Why.IsEmpty() ? TEXT("描画できる条件は満たす") : *Why);
	}
	UE_LOG(LogTemp, Warning, TEXT("[SKELCENSUS] ==== 終 ===="));
}

static FAutoConsoleCommand CmdXGearSkelCensus(
	TEXT("xgear.SkelCensus"),
	TEXT("v67b C-34: 全スケルタル資産の描画可能条件を並べて比較する"),
	FConsoleCommandDelegate::CreateStatic(&XGearSkelCensus));

// 🔴 v67b: 原点ずれの分布を見る**診断**（🔴 ゲートではない）。
//
//   最初これを「同型の横展開ゲート」として書いたが、**誤りだったので格下げした**。
//   実測で判ったこと: 原点ずれは**それ単体では欠陥ではない**。
//     ・接地する生物は原点が足元 → 中心は必ず上にずれる（Guardian 中心 +516cm = 正しい）
//     ・アイテム・地形は中心が原点 → 底は必ず下にずれる（semtex 底 -50cm = 正しい）
//   中心で判定したら Guardian と PE を、底で判定したら地形とアイテムを違反と呼んだ
//   （**535 部品中 260 件**が「違反」= ほぼ全部が正しい物）。
//   🔴 **計器が自分の前提を測っていた**（docs/56 §1l の一般形そのもの）。
//
//   欠陥になるのは **配置コードの前提と資産の流儀が食い違ったとき**だけであり、
//   それは世界を走査しても読めない（契約はコードの側にある）。
//   → 構造で防ぐのは `XGearConformMesh`（XGearTuning.h）。本 census は**分布を見る目**に留める。
//   🔴 両側で出す（docs/13 §12）= 件数だけでなく**走査した分母**も必ず出す。
static void XGearPivotCensus()
{
	UWorld* W = nullptr;
	for (const FWorldContext& C : GEngine->GetWorldContexts())
	{
		if (C.World() && C.World()->IsGameWorld()) { W = C.World(); break; }
	}
	if (!W)
	{
		UE_LOG(LogTemp, Error, TEXT("[PIVOT-CENSUS] 🔴 ゲームワールドが取れない"));
		return;
	}
	int32 NScan = 0, NFlag = 0, NSkip = 0;
	for (TActorIterator<AActor> It(W); It; ++It)
	{
		TArray<UPrimitiveComponent*> Prims;
		It->GetComponents<UPrimitiveComponent>(Prims);
		for (UPrimitiveComponent* P : Prims)
		{
			if (!P || !P->IsVisible()) { continue; }
			const float R = P->Bounds.SphereRadius;
			if (R < 20.f) { ++NSkip; continue; }   // 小物（粒・火花）は対象外
			++NScan;
			// 🔴 v67b 自己訂正: 最初は**中心**のずれで判定したが、それは誤りだった。
			//   接地する個体は原点が足元にあるのが**正しい**ので、中心は必ず上に出る。
			//   実際に Guardian（12m・中心 +516cm）と PE を誤検知した = **見えている物を
			//   違反と呼んだ**。計器が自分の前提を測っていた（docs/56 §1l 一般形）。
			//   正しい不変量は「**幾何の底が原点に在るか**」である:
			//     接地体: 底 ≈ 原点（足元基準）→ 配置コードの「原点=足元」の前提と合う
			//     PHX:    底が原点より +41cm 浮いていた → 前提と食い違う = C-34 の署名
			const float BottomDz =
				(P->Bounds.Origin.Z - P->Bounds.BoxExtent.Z) - P->GetComponentLocation().Z;
			const float Ratio = FMath::Abs(BottomDz) / FMath::Max(1.f, R);
			if (Ratio > 0.25f && FMath::Abs(BottomDz) > 40.f)
			{
				++NFlag;
				UE_LOG(LogTemp, Warning,
				       TEXT("[PIVOT-CENSUS] ⚠ %s / %s: **幾何の底**が原点から Z%+.0fcm"
				            "（半径 %.0fcm の %.0f%%）— 配置の前提と食い違う疑い"),
				       *It->GetName(), *P->GetName(), BottomDz, R, Ratio * 100.f);
			}
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[PIVOT-CENSUS] 走査 %d 部品（半径20cm未満は対象外 %d）/ 底ずれの大きい物 %d 件"
	            " — 🔴 **これはゲートではない**（原点ずれ単体は欠陥ではない。"
	            "contract は `XGearConformMesh` 側で担保する = docs/56 §1l）"),
	       NScan, NSkip, NFlag);
}

// 🔴 v69（Ric 指示）: 根の種別が無関係と判った後は、**推測で容疑を立てず、
//   写る例（不死鳥）と写らない例（狐）の差分を列挙してから選ぶ**。
//   同じ型（UPoseableMeshComponent）同士を、**同じ計器で一列に並べて**出す。
//   🔴 `SceneProxy` は「レンダラがこの部品を知っているか」そのもの。ここが null なら
//      可視フラグが何であろうと**一度も描かれない**（在る vs 描かれるの境目）。
static void XGearMeshDiff()
{
	UWorld* W = nullptr;
	for (const FWorldContext& C : GEngine->GetWorldContexts())
	{
		if (C.World() && C.World()->IsGameWorld()) { W = C.World(); break; }
	}
	if (!W) { UE_LOG(LogTemp, Error, TEXT("[MESHDIFF] 🔴 ワールドが取れない")); return; }

	auto Dump = [](const TCHAR* Tag, UPoseableMeshComponent* P)
	{
		if (!P) { UE_LOG(LogTemp, Warning, TEXT("[MESHDIFF] %s: 居ない"), Tag); return; }
		AActor* O = P->GetOwner();
		UE_LOG(LogTemp, Warning,
		       TEXT("[MESHDIFF] %-4s 資産=%-12s | SceneProxy=%s | 登録=%d 描画状態=%d"
		            " | 可視=%d 隠=%d アクタ隠=%d | 所有者だけ見える=%d 所有者に見えない=%d"
		            " | 静的描画=%d | 骨=%d 材=%d LOD=%d | 半径=%.0fcm 倍率=%.2f"
		            " | 最終描画 %.2fs 前 | 親=%s(%s)"),
		       Tag,
		       P->GetSkinnedAsset() ? *P->GetSkinnedAsset()->GetName() : TEXT("なし"),
		       P->SceneProxy ? TEXT("**有**") : TEXT("🔴 **無**"),
		       P->IsRegistered() ? 1 : 0, P->IsRenderStateCreated() ? 1 : 0,
		       P->IsVisible() ? 1 : 0, P->bHiddenInGame ? 1 : 0,
		       (O && O->IsHidden()) ? 1 : 0,
		       P->bOnlyOwnerSee ? 1 : 0, P->bOwnerNoSee ? 1 : 0,
		       P->bRenderStatic ? 1 : 0,
		       P->GetNumBones(), P->GetNumMaterials(), P->GetPredictedLODLevel(),
		       P->Bounds.SphereRadius, P->GetComponentScale().X,
		       P->GetWorld() ? (P->GetWorld()->TimeSeconds - P->GetLastRenderTime()) : -1.f,
		       P->GetAttachParent() ? *P->GetAttachParent()->GetName() : TEXT("なし"),
		       P->GetAttachParent() ? *P->GetAttachParent()->GetClass()->GetName() : TEXT("-"));
	};

	UPoseableMeshComponent* FoxP = nullptr;
	UPoseableMeshComponent* PhxP = nullptr;
	for (TActorIterator<AActor> It(W); It; ++It)
	{
		const FString N = It->GetClass()->GetName();
		TArray<UPoseableMeshComponent*> Ps;
		It->GetComponents<UPoseableMeshComponent>(Ps);
		for (UPoseableMeshComponent* P : Ps)
		{
			if (N.Contains(TEXT("Foxhound"))) { FoxP = P; }
			else if (N.Contains(TEXT("Phoenix"))) { PhxP = P; }
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("[MESHDIFF] ==== 写る例と写らない例を同じ計器で並べる ===="));
	Dump(TEXT("PHX"), PhxP);
	Dump(TEXT("FOX"), FoxP);
	UE_LOG(LogTemp, Warning, TEXT("[MESHDIFF] ==== 終（差がある列が次の容疑） ===="));
}

static FAutoConsoleCommand CmdXGearMeshDiff(
	TEXT("xgear.MeshDiff"),
	TEXT("v69: 不死鳥（写る）と狐（写らない）の描画属性を一列に並べて差分を出す"),
	FConsoleCommandDelegate::CreateStatic(&XGearMeshDiff));

// 🔴 `-ExecCmds` は t=0 に走るので、**まだ狐も不死鳥も湧いていない**（実測で両方「居ない」）。
//   → 時刻を指定して**生きている最中に**撮れるようにする。
static float GXGearMeshDiffAt = 0.f;
static FAutoConsoleVariableRef CVarXGearMeshDiffAt(
	TEXT("xgear.MeshDiffAt"), GXGearMeshDiffAt,
	TEXT("v69: この秒に MeshDiff を自動実行（0=しない）"), ECVF_Cheat);

static FAutoConsoleCommand CmdXGearPivotCensus(
	TEXT("xgear.PivotCensus"),
	TEXT("v67b: 描画部品の幾何が原点からどれだけ離れているかを全数census（docs/56 §1l）"),
	FConsoleCommandDelegate::CreateStatic(&XGearPivotCensus));

const TCHAR* AXGearFoxhound::BranchName(EBranch B)
{
	switch (B)
	{
	case EBranch::Ram:     return TEXT("追突");
	case EBranch::Capture: return TEXT("PE捕獲");
	default:               return TEXT("巡回");
	}
}

AXGearFoxhound::AXGearFoxhound()
{
	PrimaryActorTick.bCanEverTick = true;

	// 🔴 v69 対照（Ric 承認）: 写る不死鳥と写らない狐の**唯一の実測差分 = Skel の親の種別**。
	//   不死鳥 … Skel の親は**素の USceneComponent** → ✅ 写る
	//   狐     … Skel の親は **UStaticMeshComponent（Proxy）** → 🔴 写らない
	//   → 素の根を**常に**作り、`xgear.FoxSkelParent` で親だけを振る（根の種別は固定）。
	//   🔴 `CreateDefaultSubobject` は CDO と実体で**同じ呼び方**でなければならないので、
	//      cvar で生成を分岐させない（分岐は BeginPlay の付け替えで行う）。
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("FoxRoot"));
	SetRootComponent(Root);

	Proxy = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FoxProxy"));
	Proxy->SetupAttachment(Root);
	Proxy->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Proxy->SetCastShadow(false);

	Skel = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("FoxSkel"));
	Skel->SetupAttachment(Root);
	Skel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Skel->SetCastShadow(false);

	// 🔴 docs/60 §2（本タスク）: 資産に発光線が無いので、**識別は光で行う**。
	//   1 体 1 灯の真下向きスポットで足元を照らす = 「誰の狐か」が床で読める。
	//   発光する円盤メッシュ（§25）・幾何形の光（§25z）は使わない。
	OwnerLight = CreateDefaultSubobject<USpotLightComponent>(TEXT("FoxOwnerLight"));
	OwnerLight->SetupAttachment(Root);
	OwnerLight->SetCastShadows(false);
}

void AXGearFoxhound::Setup(AXGearPawn* InOwner)
{
	Master = InOwner;
	// 速度 = 機体の最高速（ブースト時）× FOX_SpeedMul（docs/60 §1.4 初期 ×1.3）
	// 🔴 v63 実測で踏んだ穴: `VMaxEff()` は**その瞬間の実効最高速**なので、召喚時に失速して
	//   いると 0 になり、狐が**一歩も動かない**（実測 "走行 0.0m/s"）。
	//   → 下限を CFG で持ち、毎 tick 解決し直す（下の ResolveSpeed）。
	ResolveSpeed();

	if (OwnerLight)
	{
		// 🔴 v63b: **同じ 1 灯**を、真下から「後方やや上・斜め前方」へ振り直す。
		//   ① 体の背・側面を掠めて**形を出す** ② 前方の床も照らして識別円を残す。
		//   新規ライトは足していない（Ric 指示）。円盤メッシュ・幾何形も使わない。
		OwnerLight->SetRelativeLocation(FVector(-V63::FOX_LightBackM * M2CM, 0.f,
		                                        V63::FOX_LightUpM * M2CM));
		OwnerLight->SetRelativeRotation(FRotator(V63::FOX_LightPitchDeg, 0.f, 0.f));
		OwnerLight->SetOuterConeAngle(V63::FOX_LightConeDeg);
		OwnerLight->SetInnerConeAngle(V63::FOX_LightConeDeg * 0.66f);
		OwnerLight->SetAttenuationRadius((V63::FOX_LightUpM + V63::FOX_LightRM + 4.f) * M2CM);
		// 🔴 v68 切り分け: 自前の識別光（5200lm）が**本体を白飛びで呑んでいないか**を測る。
		//   v63b で「接地円は写るのに本体が写らない」と記録されており、同型の疑いがある。
		//   これは**陰性対照用の倍率**であり、既定 1.0 = 製品挙動は不変。
		OwnerLight->SetIntensity(V63::FOX_LightLm * GXGearFoxLightMul);
		OwnerLight->SetLightColor(InOwner ? InOwner->GetTintColor().ToFColor(true)
		                                  : FColor(255, 150, 40));
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[FOX] 召喚 by %s（速度 %.1fm/s = 機体最高速 ×%.2f / 寿命 %.0fs or 追突 %d 回 / "
	            "識別 = 機体色の実ライト %.0flm 接地円 %.1fm）"),
	       InOwner ? *InOwner->GetName() : TEXT("?"), SpeedMps, V63::FOX_SpeedMul,
	       V63::FOX_LifeSec, V63::FOX_MaxRams, V63::FOX_LightLm, V63::FOX_LightRM);
}

void AXGearFoxhound::BeginPlay()
{
	Super::BeginPlay();
	// 🔴 v69 対照: Skel の親を振る。既定 0 = 素の SceneComponent（不死鳥と同じ構成）。
	//   1 = UStaticMeshComponent（v68 までの狐の構成）。
	//   🔴 ラベルを信じず、**実際に何に付いたか**をログへ出す（v66 の取り違えの再発防止）。
	if (Skel && Root && Proxy)
	{
		USceneComponent* Want = (GXGearFoxSkelParent != 0)
			? static_cast<USceneComponent*>(Proxy) : static_cast<USceneComponent*>(Root);
		Skel->AttachToComponent(Want, FAttachmentTransformRules::KeepRelativeTransform);
		UE_LOG(LogTemp, Warning,
		       TEXT("[CTRL] v69 狐の対照: Skel の親 = **%s**（実測 %s / クラス %s）"),
		       (GXGearFoxSkelParent != 0) ? TEXT("StaticMeshComponent（旧構成）")
		                                  : TEXT("SceneComponent（不死鳥と同じ）"),
		       Skel->GetAttachParent() ? *Skel->GetAttachParent()->GetName() : TEXT("なし"),
		       Skel->GetAttachParent() ? *Skel->GetAttachParent()->GetClass()->GetName()
		                               : TEXT("なし"));
	}
	// 🔴 意匠は**原マテリアル保持**（塗り替えない = King §3 同法 / Ric 指示）
	if (Skel)
	{
		if (USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, kFoxSK))
		{
			// 🔴 v65（C-34 の根治）: **`UPoseableMeshComponent` 専用の API を使う。**
			//   `SetSkinnedAssetAndUpdate` は SkinnedMeshComponent 共通の入口で、
			//   **Poseable の `BoneSpaceTransforms`（ポーズバッファ）を初期化しない**。
			//   その結果 GetNumBones() は参照スケルトンから返るのに**描く姿勢が無く、
			//   バウンズも材質も正常なまま一度も描画されない**（v64a〜v65 の症状そのもの）。
			//   `SetSkeletalMesh(M, /*bReinitPose=*/true)` が Poseable の正規の入口。
			Skel->SetSkeletalMesh(M, /*bReinitPose=*/true);
			// 🔴 v67b C-34: Warden の防壁（XGearWarden.cpp:549）と同じ 3 条件を測る。
			//    「全フラグが正常のまま完全に透明」になる既知の型がここに列挙されている。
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
				const bool bNanite = XGearSkelNaniteOn(M);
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
			// 🔴 v67b C-34 の是正（Guardian 差替の対照で確定）: conform は唯一の入口を通す。
			//   狐は**接地する**ので足元合わせ（docs/56 §1l）。
			XGearConformMesh(Skel, M, V63::FOX_BodySpanM, EXGearConformAnchor::Feet, TEXT("FOX"));
			// 🔴 v63a（Ric 方針転換）: **クリップ再生をやめ、手続き歩容へ**。
			//   v63 は walk クリップのレートを合わせる方式で、実測 0.10m/s に対し走行 11.7m/s =
			//   ×90〜117 必要 → 上限 4.0 でクランプし**滑りが残っていた**。
			//   手続き歩容は位相を**距離**で進めるので、速度に依らず滑らない（構造で保証）。
			SetupGaitBones();
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[FOX] ⚠ SK_FOX_01 が無い → プロキシで走る（取込を確認）"));
		}
	}
	if (Proxy && !Proxy->GetStaticMesh() && (!Skel || !Skel->GetSkinnedAsset()))
	{
		if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
		{
			Proxy->SetStaticMesh(M);
			Proxy->SetWorldScale3D(FVector(V63::FOX_BodySpanM, V63::FOX_BodySpanM * 0.4f,
			                               V63::FOX_BodySpanM * 0.5f));
		}
	}
	SetBranch(EBranch::Patrol, TEXT("召喚直後"));
}

// 🔴 v63a: 骨を名前で拾い、脚長を参照ポーズから実測する。
void AXGearFoxhound::SetupGaitBones()
{
	Legs.Reset();
	if (!Skel || !Skel->GetSkinnedAsset())
	{
		return;
	}
	// 🔴 v63a: **UE 側の実際の骨名を先に出す**（glb のノード名と一致する保証がない。
	//   実際に `tripo::` の `:` が変換されて 1 本も引けなかった）。名前で決め打ちしない。
	{
		FString All;
		const int32 NB = Skel->GetNumBones();
		for (int32 i = 0; i < NB; ++i)
		{
			All += Skel->GetBoneName(i).ToString() + TEXT(" ");
		}
		UE_LOG(LogTemp, Warning, TEXT("[GAIT] UE 側の骨 %d 本: %s"), NB, *All);
	}
	// Tripo 四足の命名: 前肢 `0_{Right|Left}_Limb_0..3` / 後肢 `1_{Right|Left}_Limb_0..1`
	struct FDef { const TCHAR* Hip; const TCHAR* Foot; float Ph; };
	const FDef Defs[4] = {
		{ TEXT("tripo::0_Left_Limb_0"),  TEXT("tripo::0_Left_Limb_3"),  V63::GAIT_PhaseFL },
		{ TEXT("tripo::0_Right_Limb_0"), TEXT("tripo::0_Right_Limb_3"), V63::GAIT_PhaseFR },
		{ TEXT("tripo::1_Left_Limb_0"),  TEXT("tripo::1_Left_Limb_1"),  V63::GAIT_PhaseRL },
		{ TEXT("tripo::1_Right_Limb_0"), TEXT("tripo::1_Right_Limb_1"), V63::GAIT_PhaseRR },
	};
	for (const FDef& D : Defs)
	{
		FLeg L;
		L.Hip = FName(D.Hip);
		L.Foot = FName(D.Foot);
		L.Phase = D.Ph;
		// 🔴 v63a: 接頭辞（`tripo::` 等）の変換に左右されないよう**末尾一致で解決**する。
		auto Resolve = [this](const FName& Want) -> FName
		{
			if (Skel->GetBoneIndex(Want) != INDEX_NONE) { return Want; }
			FString Tail = Want.ToString();
			int32 Cut = INDEX_NONE;
			if (Tail.FindLastChar(TEXT(':'), Cut)) { Tail = Tail.Mid(Cut + 1); }
			const int32 NB = Skel->GetNumBones();
			for (int32 i = 0; i < NB; ++i)
			{
				const FString N = Skel->GetBoneName(i).ToString();
				if (N.EndsWith(Tail)) { return Skel->GetBoneName(i); }
			}
			return NAME_None;
		};
		L.Hip = Resolve(L.Hip);
		L.Foot = Resolve(L.Foot);
		const int32 hi = (L.Hip == NAME_None) ? INDEX_NONE : Skel->GetBoneIndex(L.Hip);
		const int32 fi = (L.Foot == NAME_None) ? INDEX_NONE : Skel->GetBoneIndex(L.Foot);
		if (hi == INDEX_NONE || fi == INDEX_NONE)
		{
			UE_LOG(LogTemp, Warning, TEXT("[GAIT] ⚠ 骨が無い: %s / %s — 歩容を組めない"),
			       *L.Hip.ToString(), *L.Foot.ToString());
			continue;
		}
		L.LegLenCm = FMath::Max(5.f,
			FVector::Dist(Skel->GetBoneLocationByName(L.Hip, EBoneSpaces::WorldSpace), Skel->GetBoneLocationByName(L.Foot, EBoneSpaces::WorldSpace)));
		L.RefHipRot = Skel->GetBoneTransformByName(L.Hip, EBoneSpaces::ComponentSpace).Rotator();
		// ---- 🔴 軸の自己較正: 各軸に +12° 入れて、足が**機体前方**へどれだけ動くかを測る ----
		{
			const FVector Fwd = GetActorForwardVector().GetSafeNormal2D();
			const FVector Base = Skel->GetBoneLocationByName(L.Foot, EBoneSpaces::WorldSpace);
			float BestD = 0.f;
			for (int32 ax = 0; ax < 3; ++ax)
			{
				FRotator R = L.RefHipRot;
				if (ax == 0) { R.Pitch += 12.f; } else if (ax == 1) { R.Yaw += 12.f; } else { R.Roll += 12.f; }
				FTransform X = Skel->GetBoneTransformByName(L.Hip, EBoneSpaces::ComponentSpace);
				X.SetRotation(FQuat(R));
				Skel->SetBoneTransformByName(L.Hip, X, EBoneSpaces::ComponentSpace);
				const FVector P = Skel->GetBoneLocationByName(L.Foot, EBoneSpaces::WorldSpace);
				const float FwdD = FVector::DotProduct(P - Base, Fwd);   // 前方成分[cm]
				if (FMath::Abs(FwdD) > FMath::Abs(BestD))
				{
					BestD = FwdD; L.AxisIdx = ax;
				}
			}
			// 復帰
			FTransform X0 = Skel->GetBoneTransformByName(L.Hip, EBoneSpaces::ComponentSpace);
			X0.SetRotation(FQuat(L.RefHipRot));
			Skel->SetBoneTransformByName(L.Hip, X0, EBoneSpaces::ComponentSpace);
			L.AxisSign = (BestD >= 0.f) ? 1.f : -1.f;
			L.DegPerCm = (FMath::Abs(BestD) > 0.1f) ? (12.f / FMath::Abs(BestD)) : 0.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[GAIT] 較正 %s: 軸=%s 符号=%+.0f / +12° で足が前方へ %.2fcm → %.3f°/cm"),
			       *L.Hip.ToString(),
			       L.AxisIdx == 0 ? TEXT("Pitch") : (L.AxisIdx == 1 ? TEXT("Yaw") : TEXT("Roll")),
			       L.AxisSign, BestD, L.DegPerCm);
		}
		Legs.Add(L);
	}
	// 🔴 v63b: **歩幅ではなく「可動域」を持つ。**周期は速度から決め、接地相は
	//   「可動域を使い切る時間」= 可動域 / 速度。残りは滞空相（体は空を運ばれる）。
	ReachCm = 1e9f;
	for (const FLeg& L : Legs)
	{
		if (L.DegPerCm <= 0.f) { continue; }
		ReachCm = FMath::Min(ReachCm, 2.f * V63::GAIT_MaxHipDeg / L.DegPerCm);
	}
	ReachCm = FMath::Clamp(ReachCm * V63::GAIT_ReachUseK, 2.f, 200.f);
	UE_LOG(LogTemp, Warning,
	       TEXT("[GAIT] 可動域（最も厳しい脚）= **%.1fcm** / 周期 %.1f〜%.1fHz"
	            " — **接地時間 = 可動域 ÷ 実速度**（クランプしない）/ 残りは全て**滞空相**"
	            " / 位相 = gallop（前肢 %.2f,%.2f → 後肢 %.2f,%.2f）"),
	       ReachCm, V63::GAIT_HzMin, V63::GAIT_HzMax,
	       V63::GAIT_PhaseFL, V63::GAIT_PhaseFR, V63::GAIT_PhaseRL, V63::GAIT_PhaseRR);
	UE_LOG(LogTemp, Warning,
	       TEXT("[GAIT] 手続き歩容を構成: 脚 %d 本（歩幅 %.2fm / 接地比 %.2f / 位相 %.2f,%.2f,%.2f,%.2f）"
	            " — **位相は走行距離で進む** = どの速度でも接地足の対地速度 0"),
	       Legs.Num(), V63::GAIT_StrideM, V63::GAIT_Duty,
	       V63::GAIT_PhaseFL, V63::GAIT_PhaseFR, V63::GAIT_PhaseRL, V63::GAIT_PhaseRR);
}

// 🔴 v63a: 位相 φ = frac(走行距離 / 歩幅 + 脚位相)。
//   接地中（φ < Duty）の足の体基準 X = A − φ·StrideLen なので
//   d(足X)/d(距離) = −1 → **体が進んだ分だけ足が下がる = 対地速度 0**（速度に依らない）。
void AXGearFoxhound::TickGait(float Dt)
{
	XGEAR_GT_SCOPE("Foxhound.TickGait");
	if (Legs.Num() == 0 || !Skel)
	{
		return;
	}
	// ---- 周期: 速度で 4〜6Hz。位相は**時間**で進む（滞空相があるので距離では決まらない）----
	const float Sp = FMath::Max(0.01f, SpeedMps);
	const float Hz = FMath::Lerp(V63::GAIT_HzMin, V63::GAIT_HzMax,
	                             FMath::Clamp(Sp / V63::GAIT_HzRefMps, 0.f, 1.f));
	GaitPhase = FMath::Frac(GaitPhase + Hz * Dt);
	// ---- 接地比: 「可動域を使い切る時間」÷ 周期。速いほど短い = gallop ----
	// 🔴 v64: **接地時間は可動域 ÷ 実速度**。クランプしない（クランプは滑りゼロを壊す）。
	//   残りは**全て滞空相** = 体が空を運ばれる。距離は足が運ぶのではない。
	if (Sp < V63::GAIT_MinSpeedMps)
	{
		// 立ち止まり: 歩容を止め、参照ポーズへ戻す（位相も進めない）
		for (FLeg& L : Legs)
		{
			FTransform X = Skel->GetBoneTransformByName(L.Hip, EBoneSpaces::ComponentSpace);
			X.SetRotation(FQuat(L.RefHipRot));
			Skel->SetBoneTransformByName(L.Hip, X, EBoneSpaces::ComponentSpace);
			L.bWasStance = false;
		}
		LastHz = 0.f; LastDuty = 0.f;
		return;
	}
	const float ContactSec = (ReachCm / M2CM) / Sp;            // 可動域を掃く時間[s]
	const float Duty = FMath::Min(ContactSec * Hz, V63::GAIT_DutyCeil);
	LastHz = Hz; LastDuty = Duty;

	for (FLeg& L : Legs)
	{
		if (L.DegPerCm <= 0.f) { continue; }
		const float Phi = FMath::Frac(GaitPhase + L.Phase);
		const bool bStance = (Phi < Duty);
		float Deg;
		if (bStance)
		{
			// 🔴 接地中は**体が進んだ分だけ足を下げる** = 対地速度 0（構造で保証）。
			//   u: 0→1 で足が +Reach/2 → −Reach/2 へ。u は**位相**で進むが、
			//   Duty が「可動域 ÷ 速度 × Hz」なので、結果として距離に比例する。
			const float u = Phi / FMath::Max(1e-4f, Duty);
			const float FootX = (0.5f - u) * ReachCm;
			Deg = FootX * L.DegPerCm * L.AxisSign;
		}
		else
		{
			// 滞空相: 脚を畳んで前へ送る（走りの絵）。接地していないので滑りは発生しない。
			const float u = (Phi - Duty) / FMath::Max(1e-4f, 1.f - Duty);
			const float FootX = FMath::Lerp(-0.5f * ReachCm, 0.5f * ReachCm, u);
			const float Tuck = FMath::Sin(u * PI) * V63::GAIT_TuckDeg;
			Deg = FootX * L.DegPerCm * L.AxisSign + Tuck * L.AxisSign;
		}
		Deg = FMath::Clamp(Deg, -V63::GAIT_MaxHipDeg, V63::GAIT_MaxHipDeg);
		FRotator R = L.RefHipRot;
		if (L.AxisIdx == 0) { R.Pitch += Deg; }
		else if (L.AxisIdx == 1) { R.Yaw += Deg; }
		else { R.Roll += Deg; }
		FTransform X = Skel->GetBoneTransformByName(L.Hip, EBoneSpaces::ComponentSpace);
		X.SetRotation(FQuat(R));
		Skel->SetBoneTransformByName(L.Hip, X, EBoneSpaces::ComponentSpace);

		// ---- 検証: 接地中だけ足の対地速度を測る（滞空中は測らない = 定義どおり）----
		const FVector FW = Skel->GetBoneLocationByName(L.Foot, EBoneSpaces::WorldSpace);
		if (L.bHadFoot && bStance && L.bWasStance && Dt > 1e-4f)
		{
			const float Slip = FVector::Dist2D(FW, L.LastFootW) / M2CM / Dt;
			SlipSum += Slip; ++SlipN; SlipMax = FMath::Max(SlipMax, Slip);
			StanceSec += Dt;
		}
		L.LastFootW = FW;
		L.bHadFoot = true;
		L.bWasStance = bStance;
	}
	// 滞空相の上下動（走りに見せる。接地判定には影響しない見えだけの量）
	if (Skel)
	{
		const float Bob = FMath::Sin(GaitPhase * 2.f * PI) * V63::GAIT_BodyBobM * M2CM;
		Skel->SetRelativeLocation(FVector(0.f, 0.f, Bob));
	}
	GaitLogT -= Dt;
	if (GaitLogT <= 0.f && SlipN > 0)
	{
		GaitLogT = 2.0f;
		// 🔴 v64: **解析値による独立検証**（docs/56 §1d = 同じ量を 2 通りで測る）。
		//   接地中の足の体基準速度 = Reach × Hz / Duty。Duty = (Reach/Speed)×Hz なので
		//   これは**厳密に Speed** になるはず → 対地速度 0。フレーム差分に依らない値。
		{
			const float FootLocalMps = (ReachCm / M2CM) * LastHz / FMath::Max(1e-4f, LastDuty);
			UE_LOG(LogTemp, Warning,
			       TEXT("[GAIT-A] 解析値: 接地中の足の体基準速度 %.3fm/s vs 走行 %.3fm/s"
			            " → **比 %.4f**（1.0000 = 対地速度 0 / フレーム差分に依らない）"),
			       FootLocalMps, SpeedMps, FootLocalMps / FMath::Max(1e-4f, SpeedMps));
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[GAIT] 走行 %.1fm/s / **%.2fHz** / 接地比 %.3f（接地 %.1fms）"
		            " / **滞空率 %.1f%%** / 接地足の対地速度 平均 %.3fm/s・最大 %.3fm/s"
		            "（標本 %d / 接地のべ %.2fs）"),
		       SpeedMps, LastHz, LastDuty, LastDuty / FMath::Max(0.01f, LastHz) * 1000.f,
		       (1.f - LastDuty) * 100.f,
		       SlipSum / SlipN, SlipMax, SlipN, StanceSec);
		SlipSum = 0.f; SlipN = 0; SlipMax = 0.f; StanceSec = 0.f;
	}
}

void AXGearFoxhound::SetBranch(EBranch B, const TCHAR* Why)
{
	if (Branch == B)
	{
		return;
	}
	UE_LOG(LogTemp, Log, TEXT("[FOX] 枝 %s → %s（%s / 経過 %.1fs）"),
	       BranchName(Branch), BranchName(B), Why, BranchT);
	Branch = B;
	BranchT = 0.f;
}

void AXGearFoxhound::Retire(const TCHAR* Why)
{
	UE_LOG(LogTemp, Warning, TEXT("[FOX] 退去（%s / 生存 %.1fs / 追突 %d 回）"), Why, LifeT, Rams);
	Destroy();
}

// 🔴 v63: 速度はその場で解決する（召喚時に固定しない）。下限を割らせない。
void AXGearFoxhound::ResolveSpeed()
{
	const AXGearPawn* M = Master.Get();
	const float Base = M ? (M->VMaxEff() / M2CM) : 0.f;
	SpeedMps = (GXGearFoxSpeed > 0.f)
		? GXGearFoxSpeed
		: FMath::Max(Base, V63::FOX_SpeedFloorMps) * V63::FOX_SpeedMul;
}

float AXGearFoxhound::StepToward(const FVector& Tgt, float Dt)
{
	const FVector L = GetActorLocation();
	FVector To = Tgt - L;
	To.Z = 0.f;
	const float D = To.Size() / M2CM;
	if (D > 0.05f)
	{
		const FVector Dir = To.GetSafeNormal();
		const FVector NewL = L + Dir * SpeedMps * M2CM * Dt;
		// 🔴 v63a: 歩容の位相は**実際に進んだ距離**で進める（時間ではない）。
		TravelM += FVector::Dist2D(NewL, L) / M2CM;
		SetActorLocation(NewL);
		SetActorRotation(FRotator(0.f, Dir.Rotation().Yaw, 0.f));
	}
	return D;
}

void AXGearFoxhound::Tick(float Dt)
{
	XGEAR_GT_SCOPE("Foxhound.Tick");
	Super::Tick(Dt);
	LifeT += Dt;
	// 🔴 v69: 指定時刻に差分ダンプ（両方が生きている最中に撮る）
	{
		static bool bDiffDone = false;
		if (!bDiffDone && GXGearMeshDiffAt > 0.f
		    && float(GetWorld()->GetTimeSeconds()) >= GXGearMeshDiffAt)
		{
			bDiffDone = true;
			XGearMeshDiff();
		}
	}
	// 🔴 v68 C-30（撮影リグ）: **カメラを狐へ向けるのではなく、狐をカメラの前へ置く。**
	//   v68 で追従カメラを作ったが、SpringArm / view target 連鎖が姿勢を取り戻してしまい
	//   **実視点は一度も狐を向かなかった**（実測: 位置ズレ 0.0m なのに yaw 106°、
	//   実視点は毎フレーム (0.0, 8.5) で固定）。一方 v67b の Guardian 撮影で
	//   「**被写体を既存カメラの前に置く**」は実証済みなので、そちらを使う。
	//   🔴 歩容は**距離で駆動**しているので、自機の前に固定された狐は
	//      自機の速度でワールドを進む = **歩容は本物のまま**（静止させない）。
	if (GXGearFoxPark != 0)
	{
		if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (const APawn* Pl = PC->GetPawn())
			{
				// 🔴 v70: **実際に描画しているカメラ**を基準に置く（Ric 承認 = 4〜6m へ寄せる）。
				//   v69 は「コントロール回転の向き」まで直したが、**原点が自機のまま**だった。
				//   カメラは自機の 9m 後方（SpringArm 900cm）にあるので、
				//   「自機の前方 6m」は**カメラからは 15m**。だから小さくしか写らなかった。
				//   → 原点も向きも `PlayerCameraManager` から取る（描画の真実源）。
				FVector CamL = Pl->GetActorLocation(); FRotator CamR = FRotator::ZeroRotator;
				if (const APlayerCameraManager* CM = PC->PlayerCameraManager)
				{
					CamL = CM->GetCameraLocation();
					CamR = CM->GetCameraRotation();
				}
				const FVector Fw = FRotator(0.f, CamR.Yaw, 0.f).Vector().GetSafeNormal2D();
				const FVector Rt = FVector::CrossProduct(FVector::UpVector, Fw);
				// 🔴 ParkFwd は**カメラからの距離**（自機からではない）。4〜6m で読める大きさ。
				const FVector P = CamL + Fw * (GXGearFoxParkFwdM * M2CM)
					+ Rt * (GXGearFoxParkSideM * M2CM);
				// 🔴 Z を据え置くと、自機が別の高さの地形へ移った瞬間に狐が**地面の下**へ入る
				//   （= 可視・バウンズ・framing は全て正常なのに画に出ない）。
				//   自機の高さに合わせる（接地合わせ済みなので原点 = 足元）。
				SetActorLocation(FVector(P.X, P.Y, Pl->GetActorLocation().Z),
				                 false, nullptr, ETeleportType::TeleportPhysics);
				SetActorRotation(Fw.Rotation());
				// 🔴 置いたと言うだけでなく、**框に入っているかを幾何で**出す（docs/56 §1l）。
				ParkLogT -= Dt;
				if (ParkLogT <= 0.f)
				{
					ParkLogT = 1.0f;
					const FBox Bx = GetComponentsBoundingBox(true);
					const FVector Aim = Bx.IsValid ? Bx.GetCenter() : GetActorLocation();
					// 🔴 v70: framing も**実カメラ基準**で測る。
					//   v69 はここを自機基準で測っていたため、正しく置けている狐を
					//   「🔴 框の外（方位 +159°）」と報告していた = **計器の側が間違っていた**。
					const FVector R = Aim - CamL;
					const float Fd = FVector::DotProduct(FVector(R.X, R.Y, 0.f), Fw) / M2CM;
					const float Sd = FVector::DotProduct(FVector(R.X, R.Y, 0.f), Rt) / M2CM;
					const float D2 = FMath::Sqrt(Fd * Fd + Sd * Sd);
					const float Ev = FMath::RadiansToDegrees(
						FMath::Atan2(R.Z / M2CM, FMath::Max(0.01f, D2)));
					const float Yw = FMath::RadiansToDegrees(FMath::Atan2(Sd, Fd));
					const bool bIn = (Fd > 0.f) && FMath::Abs(Yw) <= 42.5f
						&& Ev <= 16.3f && Ev >= -38.3f;
					// 画面に占める高さ（縦半画角 27.3° / 900px 想定）= 読めるかの目安
					const float HDeg = FMath::RadiansToDegrees(
						2.f * FMath::Atan2((Bx.Max.Z - Bx.Min.Z) * 0.5f,
						                   FMath::Max(1.f, D2 * M2CM)));
					// 🔴 v70: **自分のカメラ模型を検算する**。狐と自機の両方を同じ式で測り、
				//   「自機がどこに写るはず」と実画を突き合わせられるようにする
				//   （v69 は自機基準の式を信じて 框の外 と誤report した）。
					const FVector PR = Pl->GetActorLocation() - CamL;
					const float PFd = FVector::DotProduct(FVector(PR.X, PR.Y, 0.f), Fw) / M2CM;
					const float PYw = FMath::RadiansToDegrees(
						FMath::Atan2(FVector::DotProduct(FVector(PR.X, PR.Y, 0.f), Rt), PFd * M2CM));
					UE_LOG(LogTemp, Warning,
					       TEXT("[FOXPARK] 幾何中心 Z=%.0f 全高 %.2fm / **カメラから** 前方 %.1fm"
					            " 横 %+.1fm / 仰角 %+.1f° 方位 %+.1f° → **%s**"
					            " / 画面占有 高さ %.1f° ≒ **%.0f px**（900px 中）/ 狐 %.1fm/s"
					            " ‖ 検算: カメラ=(%.0f,%.0f,%.0f) / 自機はカメラの前方 %.1fm"
					            " 方位 %+.1f°（自機が框の中央付近に写るはず）"),
					       Aim.Z, (Bx.Max.Z - Bx.Min.Z) / M2CM, Fd, Sd, Ev, Yw,
					       bIn ? TEXT("框の中") : TEXT("🔴 框の外"),
					       HDeg, HDeg / 54.6f * 900.f, SpeedMps,
					       CamL.X, CamL.Y, CamL.Z, PFd, PYw);
				}
			}
		}
	}
	BranchT += Dt;
	ResolveSpeed();   // v63: 召喚者の速度に追従（失速中の 0 固定を防ぐ）
	TickGait(Dt);     // v63a: 手続き歩容（位相は StepToward が積む TravelM で進む）
	DiagT -= Dt;
	if (DiagT <= 0.f) { DiagT = 2.0f; XGearDiagPoseable(TEXT("FOX"), Skel, this); }

	AXGearPawn* M = Master.Get();
	if (!M || M->IsDying())
	{
		Retire(TEXT("召喚者が消えた"));
		return;
	}
	// 寿命 = 15s または追突 3 回の早い方（docs/60 §1.4）
	// 🔴 v68 C-30: `xgear.FoxPatrolOnly 1`（**検証リグ**）のときは寿命で退去しない。
	//   15s では追従カメラが框を確立する前に消えてしまい、**撮影そのものが成立しない**
	//   （v68 で実際に踏んだ = FoxCam 20 の時点で狐は既に退去していた）。
	//   🔴 製品挙動は不変（既定 0 のときは従来どおり 15s で退去する）。
	if (LifeT >= V63::FOX_LifeSec && !XGearFoxPatrolOnly())
	{
		Retire(TEXT("寿命"));
		return;
	}
	if (Rams >= V63::FOX_MaxRams)
	{
		Retire(TEXT("追突 3 回"));
		return;
	}

	// ---- 枝1: 近くの機体（召喚者以外）へ追突 -------------------------------------
	//   終了条件: 追突成立 / 標的喪失 / 追跡が FOX_ChaseMaxSec を超過（docs/43 §5a）
	if (Branch == EBranch::Ram)
	{
		AXGearPawn* T = RamTarget.Get();
		if (!T || T->IsDying())
		{
			SetBranch(EBranch::Patrol, TEXT("終了条件: 標的喪失"));
		}
		else if (BranchT > V63::FOX_ChaseMaxSec)
		{
			SetBranch(EBranch::Patrol, TEXT("終了条件: 追跡の超過"));
		}
		else
		{
			const float D = StepToward(T->GetActorLocation(), Dt);
			if (D <= V63::FOX_RamRM)
			{
				++Rams;
				// 🔴 死の経路は不変: 狐は**執行しない**。ひっくり返すだけ（HP を削らない）
				T->StartFlip(TEXT("フォックスハウンドの追突"));
				// 🔴 v120 §3: **追突の瞬間に何も返していなかった**（ログだけ）。
				//   docs/65 §3.2「触れば応える」の違反であり、
				//   迫力の不足は**寸法だけの問題ではなかった**。
				//   → 既存の火花 API で接触点に閃きを出す。**新規ライトは足さない**
				//     （SpawnBurst は ISM + コア閃で、灯体を増やさない既存経路）。
				//   方向 = 狐の進行方向（擦過ではなく正面衝突なので前方飛散 = docs/52 §4）。
				{
					const FVector Hit = (GetActorLocation() + T->GetActorLocation()) * 0.5f;
					const FVector Dir = GetActorForwardVector();
					AXGearPawn* Ow = Master.Get();
					const FLinearColor Tint = Ow ? Ow->GetTintColor()
					                             : FLinearColor(1.f, 0.6f, 0.2f);
					AXGearShardBurst::SpawnBurst(GetWorld(), Hit, Tint, 0.8f, &Dir,
					                             28.f, 1.2f);
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[FOX] 追突成立 → %s が転倒（%d/%d 回目 / HP は削らない = 執行しない）"
				            " ｜ 接触点に火花（新規ライトなし）"),
				       *T->GetName(), Rams, V63::FOX_MaxRams);
				RamTarget = nullptr;
				SetBranch(EBranch::Patrol, TEXT("終了条件: 追突成立"));
			}
		}
	}
	// ---- 枝2: 近くの PE を自動で捕獲（得点は召喚者へ）-----------------------------
	//   終了条件: 捕獲成立 / 標的喪失 / FOX_CaptureMaxS 超過
	else if (Branch == EBranch::Capture)
	{
		AXGearMob* Mb = CapTarget.Get();
		if (!Mb || Mb->MobState == EMobState::Dead || Mb->IsLevitating())
		{
			SetBranch(EBranch::Patrol, TEXT("終了条件: 標的喪失"));
		}
		else if (BranchT > V63::FOX_CaptureMaxS)
		{
			SetBranch(EBranch::Patrol, TEXT("終了条件: 捕獲の超過"));
		}
		else
		{
			const float D = StepToward(Mb->GetActorLocation(), Dt);
			if (D <= V63::FOX_CaptureRM)
			{
				// 既存のネット捕獲経路をそのまま使う = **得点は召喚者へ**（帰属は CaptureBy）
				Mb->StartLevitation(M);
				UE_LOG(LogTemp, Warning,
				       TEXT("[FOX] PE 捕獲成立 %s（既存のネット経路 / 得点は召喚者 %s へ）"),
				       *Mb->ModelKey, *M->GetName());
				CapTarget = nullptr;
				SetBranch(EBranch::Patrol, TEXT("終了条件: 捕獲成立"));
			}
		}
	}
	// ---- 枝3: 巡回（標的が無いとき）+ 次の標的の選定（優先順 = 追突 → 捕獲）--------
	else
	{
		// 🔴 v64a（観察用）: 巡回固定なら標的を探さず、自機の周りを走り続ける
		if (XGearFoxPatrolOnly())
		{
			PatrolPhase += Dt * 1.2f;
			const FVector C = M->GetActorLocation();
			const FVector Tgt(C.X + FMath::Cos(PatrolPhase) * V63::FOX_PatrolRM * M2CM,
			                  C.Y + FMath::Sin(PatrolPhase) * V63::FOX_PatrolRM * M2CM, C.Z);
			StepToward(Tgt, Dt);
			return;
		}
		// 優先順①: 召喚者以外の機体
		AXGearPawn* BestP = nullptr;
		float BestD = V63::FOX_SeekRM;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			AXGearPawn* P = *It;
			if (!P || P == M || P->IsDying() || P->IsFlipped())
			{
				continue;
			}
			const float D = FVector::Dist2D(P->GetActorLocation(), GetActorLocation()) / M2CM;
			if (D < BestD)
			{
				BestD = D;
				BestP = P;
			}
		}
		if (BestP)
		{
			RamTarget = BestP;
			SetBranch(EBranch::Ram, TEXT("機体を捕捉"));
		}
		else
		{
			// 優先順②: 近くの PE
			AXGearMob* BestM = nullptr;
			float BestMD = V63::FOX_SeekRM;
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				AXGearMob* Mb = *It;
				if (!Mb || Mb->MobState == EMobState::Dead || Mb->IsLevitating() || Mb->IsHidden())
				{
					continue;
				}
				const float D = FVector::Dist2D(Mb->GetActorLocation(), GetActorLocation()) / M2CM;
				if (D < BestMD)
				{
					BestMD = D;
					BestM = Mb;
				}
			}
			if (BestM)
			{
				CapTarget = BestM;
				SetBranch(EBranch::Capture, TEXT("PE を捕捉"));
			}
			else
			{
				// 標的なし = 召喚者の周囲を巡回
				PatrolPhase += Dt * 1.2f;
				const FVector C = M->GetActorLocation();
				const FVector Tgt(C.X + FMath::Cos(PatrolPhase) * V63::FOX_PatrolRM * M2CM,
				                  C.Y + FMath::Sin(PatrolPhase) * V63::FOX_PatrolRM * M2CM, C.Z);
				StepToward(Tgt, Dt);
			}
		}
	}

	// 接地（実バウンズの底を床へ）
	FVector L = GetActorLocation();
	FHitResult Hit;
	FCollisionQueryParams Q;
	Q.AddIgnoredActor(this);
	if (GetWorld()->LineTraceSingleByChannel(Hit, L + FVector(0, 0, 400.f),
	                                         L - FVector(0, 0, 4000.f), ECC_Visibility, Q))
	{
		L.Z = Hit.ImpactPoint.Z + 10.f;
		SetActorLocation(L);
	}
}
