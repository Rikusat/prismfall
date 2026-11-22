#include "XGearWarden.h"
#include "XGearCompat.h"
#include "XGearGTProbe.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "HAL/IConsoleManager.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Components/PointLightComponent.h"
#include "Camera/CameraActor.h"   // v62-14 §1 検証リグ
#include "Components/SpotLightComponent.h"   // v49 §4 視線ライト
#include "Components/DecalComponent.h"       // v50.1 視線デカール
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"                // v62-8 §3: 光条コーン（Engine/BasicShapes/Cone）
#include "DrawDebugHelpers.h"
#include "EngineUtils.h"                 // TActorIterator（v10 捕食: 最遅選定）
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "XGearAudio.h"                 // v26 音（docs/29 §4 / 裁定 S3 = Guardian から）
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

// v49 §4: 視線ライトの個別トグル
// 🔴 v62-8 §3（Ric 裁定「絶対監視者」）: 既定を **3 = 実スポット + 光条コーン**へ。
//   理由 2 つ:
//     ① デカール（v50.1 既定 1）は**地面に貼る平たい発光面**であり docs/13 §25 円盤禁止法に抵触する。
//     ② Ric の要求は「**どこから照らされているかが分かること**」。デカールは光源を持たないので
//        原理的にこれを語れない。実ライト + 眼から伸びる光条コーンだけがそれを語れる。
//   太陽を消して唯一の方向光になるので強度・到達も強化する（V62L::GazeLm / GazeReachMul）。
// 🔴 v62-12 §2: 視線ライトの到達[m]。負 = v62-8 の挙動（AggroR × GazeReachMul）へロールバック。
// 🔴 v62-16 宿題C: 視線の**軸俯角**の倍率。床の足跡の遠端を決めるのはここ（半径ではない）。
//   0 以下 = CFG 既定（V62Q::GazePitchMul）。大きいほど深く（= 足跡が手前に来る）。
//   幾何（取付高 6.0m・半頂角 ±38°）:
//     倍率 1.15（現行）→ 軸 62.1° → 足跡の遠端 **13.4m**
//     倍率 1.35（v62-12/14 承認帯・±42°/到達14m）→ 軸 72.9° → 遠端 **10.0m**
//     倍率 1.40 + 到達 20m → 軸 75.6° → 遠端 **7.8m**（案B）
static float GXGearGazePitch = 0.f;
static FAutoConsoleVariableRef CVarXGearGazePitch(
	TEXT("xgear.GazePitch"), GXGearGazePitch,
	TEXT("v62-16 視線の軸俯角の倍率（0以下=CFG既定 1.15）。大きいほど深く = 足跡が手前に来る"),
	ECVF_Default);
static float GXGearGazeReach = -1.f;
static FAutoConsoleVariableRef CVarXGearGazeReach(
	TEXT("xgear.GazeReach"), GXGearGazeReach,
	TEXT("v62-12 §2: 視線ライトの到達[m]（既定 -1 = CFG V62M::GazeReachM 14m / "
	     "-2 以下 = v62-8 の AggroR×1.35 へロールバック）"),
	ECVF_Default);

// 🔴 v62-13 §1（Ric 実走裁定）: 光条コーンは**既定で出さない**（形として読めるため退役）。
//   1 = 旧コーンを復活（比較用。機構は残す = 「消した」を A/B で見せられるようにする）。
// 🔴 v62-14 §1: 視線の強度[lm]。-1 = CFG（V62P::GazeLmStage）。掃引用に実行時ノブを出す。
// 🔴 v62-14 §1 検証リグ: 1 = カメラを**ガーディアンの背後**へ置き、視線の照射方向を框に入れる。
//   理由 = ガーディアンは巡回するので、**固定カメラでは光源を framing できない**
//   （実測で「床の平均輝度」も「フレーム内コントラスト」も走路自身の発光に支配され、
//     視線 ON/OFF の差が出なかった = 測れていなかった）。
//   光を測るには**光の当たる所を確実に画角へ入れる**必要がある。
static int32 GXGearGazeShot = 0;
static FAutoConsoleVariableRef CVarXGearGazeShot(
	TEXT("xgear.GazeShot"), GXGearGazeShot,
	TEXT("v62-14 §1 検証リグ: 1=カメラをガーディアン背後へ置き照射方向を框に入れる（計測専用）"),
	ECVF_Cheat);

static float GXGearGazeLm = -1.f;
static FAutoConsoleVariableRef CVarXGearGazeLm(
	TEXT("xgear.GazeLm"), GXGearGazeLm,
	TEXT("v62-14 §1: 視線スポットの強度[lm]（-1 = CFG）。ステージの明かりとして効く量を探すノブ"),
	ECVF_Default);

static int32 GXGearGazeBeam = 0;
static FAutoConsoleVariableRef CVarXGearGazeBeam(
	TEXT("xgear.GazeBeam"), GXGearGazeBeam,
	TEXT("v62-13 §1: 0=光条コーンなし（既定・車のヘッドライト化）/ 1=v62-12 の光条コーンを復活"),
	ECVF_Default);

static int32 GXGearGuardianEye = 3;
static FAutoConsoleVariableRef CVarXGearGuardianEye(
	TEXT("xgear.GuardianEye"), GXGearGuardianEye,
	TEXT("0=OFF / 1=旧デカール（退役・円盤禁止法に抵触）/ 2=旧スポット / "
	     "3=v62-8 実スポット+光条コーン（既定・絶対監視者）"),
	ECVF_Cheat);

// 検証リグ専用（docs/25 §8d）: 1 = Guardian は索敵しない（巡回のみ）。
// 走行幾何の検収を Guardian の妨害から分離するためのスイッチ。実プレイ既定は 0
static int32 GXGearGuardianFreeze = 0;
static FAutoConsoleVariableRef CVarXGearGuardianFreeze(
	TEXT("xgear.GuardianFreeze"), GXGearGuardianFreeze,
	TEXT("rig only: 1 = guardians patrol but never acquire targets (lane-geometry acceptance)"));

// 🔴 不具合28 要求3（Ric 見解「狭い円を規則的に回るのは支配者の振る舞いとして弱い」）:
// 🔴 **Ric 検収で確定（2026-08-19 / v16）: 巡回 v2 を既定 ON**。
// 「見回りの方が支配者らしい」= docs/24 §9.7 の提案を採用。
// 1 = 管轄内を目的地つきで見回る（既定）/ 0 = 旧・半径 30m 固定リング（比較用に残す）。
// 🔴 v19 §12.3 陰性対照: 歩調の較正をわざと狂わせ、`[GRD追跡] 滑り` が 🔴 を出すことを証明する。
//    「異常を検出できること」を示さない検査は、合格に意味が無い（docs/13 §12.1 ①）。
static float GXGearSimBadGait = 1.f;
static FAutoConsoleVariableRef CVarXGearSimBadGait(
	TEXT("xgear.SimulateBadGait"), GXGearSimBadGait,
	TEXT("rig only: multiply the motion play rate to inject footskate (1 = off). Proves the skate check fires"));

static int32 GXGearPatrolV2 = 1;
static FAutoConsoleVariableRef CVarXGearPatrolV2(
	TEXT("xgear.GuardianPatrolV2"), GXGearPatrolV2,
	TEXT("1 = guardians prowl their jurisdiction with waypoints + pauses (default, ratified v16), 0 = legacy fixed ring"));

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

// 🔴 v62-12 §2: 視線ライトの到達[cm]。**判定（AggroR）とは独立の見えの値**になった。
//   -2 以下 = v62-8 の挙動（AggroR × GazeReachMul）へロールバック。
//   -1（既定）= CFG の固定値 V62M::GazeReachM。正 = その値[m]。
// 🔴 v62-14 §1: 視線の強度は**この 1 本**から取る（生成と tick で別の値を書かない）。
float XGearGazeLm()
{
	return (GXGearGazeLm >= 0.f) ? GXGearGazeLm : V62Q::GazeLmStage;
}

// v62-16 宿題C: 軸俯角の実効倍率（cvar > CFG）
static float XGearGazePitchMul()
{
	return (GXGearGazePitch > 0.f) ? GXGearGazePitch : XGearTuning::V62Q::GazePitchMul;
}

float AXGearWarden::GazeReachCm() const
{
	if (GXGearGazeReach <= -2.f) { return AggroR() * V62L::GazeReachMul * M2CM; }
	const float M = (GXGearGazeReach >= 0.f) ? GXGearGazeReach : V62Q::GazeReachM;
	return M * M2CM;
}
// v12: 収束期の管轄拡大（docs/26 §7a Q1）。0 or 未設定は 1.0 = 従来どおり
static float GXGearJurMul = 1.f;
void XGearSetJurisdictionMul(float M) { GXGearJurMul = FMath::Max(1.f, M); }
float XGearGetJurisdictionMul() { return GXGearJurMul; }

// v31 タスク2: 実効管轄半径（既定 90m）。被覆監査（F1GameMode）が安全線を検出した時のみ 100 へ。
// 🔴 マップデータ（10_build_f2.py の JR_RADIUS=70）は変えない — ランタイム定数で上書きする。
//    こうすると `xgear.V31 0` の対照群が**コンテンツ再実行なしで** 70m に戻る（A/B の前提）。
static float GXGearJurV31R = XGearTuning::JUR_RadiusV31M;
void XGearSetJurV31R(float R) { GXGearJurV31R = R; }
float XGearGetJurV31R() { return GXGearJurV31R; }

// v49 §3b: 統合巣（4:00 以降）— 3 管轄が 1 つの広域管轄（110m 級）になる
static bool GXGearNestMergedF = false;
void XGearSetNestMerged(bool bMerged) { GXGearNestMergedF = bMerged; }
bool XGearNestMerged() { return GXGearNestMergedF; }

float AXGearWarden::JurisdictionR() const
{
	if (JurisdictionRadiusM <= 0.f)
	{
		return 1e9f;   // VSlice = 無制限（従来どおり）
	}
	float Base = XGearV31Enabled() ? GXGearJurV31R : JurisdictionRadiusM;
	if (GXGearNestMergedF && bTerritorial)
	{
		Base = FMath::Max(Base, V49::MergedRM);   // 統合巣 = 110m 級（docs/49 §3b）
	}
	return Base * GXGearJurMul;
}

// ---- v31 タスク2: 遊撃（docs/27 C-2）------------------------------------------------------
// 出発予告 = 管轄光の明滅（1.2s）。読める者は「管轄が空く」を先取りして狩場を狙える。
float AXGearWarden::SortieBlinkK() const
{
	if (SortieBlinkT <= 0.f)
	{
		return 1.f;
	}
	// 矩形波 3 回（0.2 ↔ 2.2）— 正弦だと脈動（±35%）に埋もれる。矩形は「合図」として分離する
	return (FMath::Fmod(SortieBlinkT * 5.f, 2.f) < 1.f) ? 0.2f : 2.2f;
}

void AXGearWarden::RigAggroOn(AXGearPawn* P)
{
	Target = P;
	SetState(EWardenState::Chase, TEXT("v49 §2b.2 脱出可能性リグ"));
}

bool AXGearWarden::ForceSortie()
{
	// 🔴 v49 §3（Ric 指定）: **遊撃は廃止**。徘徊 = 狩場（巣）の周回に置換（留守を作らない）。
	//   Sortie 状態・外周走行線のコードは残置（履歴・再開余地）だが、発火経路はここで全て閉じる。
	UE_LOG(LogTemp, Log, TEXT("[GRD] %s 遊撃要求 → 廃止済み（v49 §3 = 巣の周回に置換）"), *GetName());
	return false;
}

void AXGearWarden::BeginPlay()
{
	Super::BeginPlay();
	SetupSkeletal();   // v11: 資産があればスケルタルへ（無ければ現行のまま）
	LogRenderState(TEXT("起動時"));   // 不具合25: 全個体の描画状態を毎起動ログ（要求1）
	BaseZ = GetActorLocation().Z;

	// ---- v26 音（docs/29 §4）: 手続き型シンセを 1 体につき 1 つ ----------------------
	// 🔴 定位は**弱く**する（§1b / §4a「近いは伝え、どこは伝えない」）:
	//    ・空間化は ON（左右は出る）だが `bSpatialize` の距離モデルは**線形**にし、
	//    ・`bEnableOcclusion` で壁越しは低域だけ通す（隠れることに意味を持たせる = 地形の価値）
	//    アッテネーションは**アセットを作らず**オーバーライドで持つ（v26 = バイナリを増やさない）。
	Synth = NewObject<UXGearPulseSynth>(this, TEXT("WardenPulse"));
	if (Synth)
	{
		Synth->SetupAttachment(RootComponent);
		Synth->RegisterComponent();
		Synth->bAllowSpatialization = true;
		Synth->bOverrideAttenuation = true;
		FSoundAttenuationSettings& At = Synth->AttenuationOverrides;
		At.bAttenuate = true;
		At.bSpatialize = true;
		At.AttenuationShape = EAttenuationShape::Sphere;
		At.DistanceAlgorithm = EAttenuationDistanceModel::Linear;   // §4a: 指数ではなく線形
		At.AttenuationShapeExtents = FVector(AUD_AttenRadiusM * M2CM, 0.f, 0.f);
		At.FalloffDistance = AUD_AttenFalloffM * M2CM;
		At.bEnableOcclusion = true;                                 // 壁越しは減衰（隠れる価値）
		At.OcclusionLowPassFilterFrequency = 350.f;                 // 低域だけ通す
		At.OcclusionVolumeAttenuation = 0.55f;
		Synth->SetPulse(0.f, AUD_PulseHzFar, AUD_ToneHzBase, false, /*bSilent=*/true);
		Synth->Start();   // 常時走らせ、音量 0 で「無音」を表現する（発音/停止のプチプチを避ける）
	}
	const FVector D = GetActorLocation() - PatrolCenter;
	PatrolAngleRad = FMath::Atan2(D.Y, D.X);
	// 🔴 不具合12 検収: 管轄中心の突合材料（07 のログと座標一致を確認する）
	// v31: 実効半径（JurisdictionR = 90m ランタイム上書き）を併記 — マップ値との食い違いを見える化
	UE_LOG(LogTemp, Warning,
	       TEXT("[WARDEN] ACTIVE %s nest=(%.0f, %.0f)m patrolR=%.0fm chase=%.1fm/s territorial=%s "
	            "jurisdictionR=%.0fm（実効 %.0fm）"),
	       *GetName(), PatrolCenter.X / M2CM, PatrolCenter.Y / M2CM, PatrolR(), WardenChaseMps,
	       bTerritorial ? TEXT("true") : TEXT("false"), JurisdictionRadiusM,
	       JurisdictionRadiusM > 0.f ? JurisdictionR() : 0.f);

	// v31 タスク2: 遊撃の決定論 seed（巣座標 = 3 基が自然にずれる・スモークで再現する）
	SortieRand.Initialize(int32(PatrolCenter.X / M2CM) * 73 + int32(PatrolCenter.Y / M2CM) * 131 + 7);
	// 初回だけ 30〜60s（前半の空白を削る = 開幕から壺の中）。以後の周期は 60〜90s
	SortieNextT = SortieRand.FRandRange(0.5f * GRD_SortiePeriodMinSec, GRD_SortiePeriodMinSec);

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
		GuardGlow = L;   // v31: 出発予告の明滅先（SetIntensity = 軽経路）

		// ---- 🔴 v49 §4 視線ライト（docs/49・bTerritorial のみ）--------------------------
		// R-3 徹底: コーンの角度・到達 = **捕食判定の実効値から構築**する（見た目 = 判定）。
		//   角度 = ±GRD_RearHalfDeg（前方即 aggro 扇）/ 到達 = AggroR()（発見距離）。
		//   上端エッジをほぼ水平に寝かせ、地面の光の扇が feet→AggroR に伸びる（光の外 = 死角）。
		if (bTerritorial)
		{
			USpotLightComponent* Sp = NewObject<USpotLightComponent>(this, TEXT("GazeCone"));
			Sp->SetupAttachment(RootComponent);
			Sp->RegisterComponent();
			Sp->SetRelativeLocation(FVector(0.f, 0.f, V49::EyeHeightM * M2CM));
						// 🔴 v62-16 ■1: 軸を**深く**して床を狙う（-54° → -62°）。
			//   浅い軸のままだとコーン上端が減衰内に床を持てず、光が空中で消える。
			Sp->SetRelativeRotation(FRotator(-GRD_RearHalfDeg * 0.9f * XGearGazePitchMul(), 0.f, 0.f));
			// 🔴 v62-12 §2（Ric 実走裁定 = 範囲が広すぎる → 大幅に縮小）
			//   v62-8 まで: 角 ±GRD_RearHalfDeg(60°) / 到達 AggroR × 1.35。
			//   v62-12 から: 角 V62M::GazeConeDeg(34°) / 到達 **V62M::GazeReachM(14m) 固定**
			//   = 「足元より少し先」。強度も範囲相応に落とす（白飛び回避）。
			//
			//   🔴 **失う性質を明記する（R-3 = 見た目 = 判定）**:
			//   v49/v62-8 は到達を AggroR より**広く**取ることで「**光の外 = 死角**」を
			//   成立させていた。14m 固定に縮めると **AggroR（判定）の方が広くなる**ので、
			//   **光の外に居ても捕食判定には入る**。つまり「光 = 判定の輪郭」は崩れる。
			//   判定値（AggroR）は**一切変えていない** — 変わったのは見えだけである。
			//   保つ性質 = 「**どこから照らされているか**が読める」（光源の位置と向き）。
			//   ロールバック = `xgear.GazeReach <m>`（負で v62-8 の AggroR×1.35 に戻る）。
			Sp->SetOuterConeAngle(V62Q::GazeConeDeg);
			Sp->SetInnerConeAngle(V62Q::GazeConeDeg * V62P::GazeInnerMul);
			Sp->SetAttenuationRadius(GazeReachCm());
			Sp->SetIntensity(GXGearGuardianEye == 3 ? XGearGazeLm() : V49::EyeLm);
			Sp->SetLightColor(FColor(170, 100, 255));        // 通常 = 紫（捕捉で赤へ）
			Sp->SetCastShadows(false);
			Sp->SetVolumetricScatteringIntensity(V62L::GazeVolScatter);   // vol_fog ON のとき束が見える
			GazeSpot = Sp;
			Sp->SetVisibility(GXGearGuardianEye == 2 || GXGearGuardianEye == 3);

			// ================= 🔴 v62-13 §1（Ric 実走裁定）: 光条コーンを**退役** =================
			//   Ric 実描画: 光条が**三角錐の「形」として読め、チープに見える**。
			//   裁定 = 車のヘッドライトのような光にする。すなわち
			//   **「光の到達」は照らされた床・被写体の明るさで語り、空間中に光の形を置かない**。
			//
			//   🔴 v62-8 の判断の誤りを明示しておく: 当時「コーンは**立体**なので円盤禁止法に
			//   抵触しない」と書いた。抵触はしていないが、**禁止の趣旨を外していた** —
			//   球体禁止・円盤禁止の本質は「幾何プリミティブの輪郭が読める物を光として置かない」
			//   であって、次元の数ではない。錐は円盤より立体的だが、**形として読める点は同じ**。
			//   → docs/13 に一般形を追記（「光を幾何形〔錐・板・帯〕として置かない。光は当たった面で語る」）。
			//
			//   置き換え = **実スポットの減衰と接地の照り返しだけ**で表現する。
			//   ごく薄い空気散乱（VolumetricScatteringIntensity）は残すが、輪郭が出ない量に絞る。
			//   ロールバック = `xgear.GazeBeam 1`（旧コーンを復活。比較用に機構は残す）。
			if (GXGearGazeBeam != 0)
			{
				if (UStaticMesh* ConeSM = LoadObject<UStaticMesh>(nullptr,
						TEXT("/Engine/BasicShapes/Cone.Cone")))
				{
					if (UMaterialInterface* ShaftM = LoadObject<UMaterialInterface>(
							nullptr, TEXT("/Game/XGear/Materials/M_XG_KingShaft.M_XG_KingShaft")))
					{
						BeamMid = UMaterialInstanceDynamic::Create(ShaftM, this);
						BeamMid->SetVectorParameterValue(TEXT("ShaftTint"),
							FLinearColor(0.62f, 0.36f, 1.f));
						BeamMid->SetScalarParameterValue(TEXT("ShaftStrength"), V62L::BeamStrength);
						UStaticMeshComponent* Bm = NewObject<UStaticMeshComponent>(this, TEXT("GazeBeam"));
						Bm->SetupAttachment(RootComponent);
						Bm->RegisterComponent();
						Bm->SetStaticMesh(ConeSM);
						Bm->SetMaterial(0, BeamMid);
						Bm->SetCollisionEnabled(ECollisionEnabled::NoCollision);
						Bm->SetCastShadow(false);
						Bm->SetReceivesDecals(false);
						Bm->SetUsingAbsoluteLocation(true);
						Bm->SetUsingAbsoluteRotation(true);
						Bm->SetUsingAbsoluteScale(true);
						Bm->SetVisibility(GXGearGuardianEye == 3);
						GazeBeam = Bm;
					}
				}
			}
			else
			{
				// 🔴 車のヘッドライト化: 空気散乱を「形が出ない量」へ絞る。
				//   0 にはしない — 完全に 0 だと光源の存在が闇に溶けて「どこから照らされているか」
				//   が読めなくなる（裁定が保てと言っている性質を自分で壊す）。
				Sp->SetVolumetricScatteringIntensity(V62Q::GazeVolScatter);
			}
			// v50.1: 既定 = デカール投射（動的ライト 3 灯の除去 = 60fps 回復の主レバー）。
			//   コーン角・到達は判定定数から**構築的に一致**（半角 cos をパラメータ化・footprint = AggroR）
			if (UMaterialInterface* GzMat = LoadObject<UMaterialInterface>(
					nullptr, TEXT("/Game/XGear/Materials/M_XG_GazeDecal.M_XG_GazeDecal")))
			{
				GazeMid = UMaterialInstanceDynamic::Create(GzMat, this);
				GazeMid->SetScalarParameterValue(TEXT("HalfCos"),
					FMath::Cos(FMath::DegreesToRadians(GRD_RearHalfDeg)));
				UDecalComponent* Dc = NewObject<UDecalComponent>(this, TEXT("GazeCone2"));
				Dc->SetupAttachment(RootComponent);
				Dc->RegisterComponent();
				Dc->SetDecalMaterial(GazeMid);
				// 投射 = 真下（decal local X が投射軸）。footprint YZ = AggroR（見た目 = 判定）
				Dc->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));
				// v50.2（Ric「過剰」）: 投影体積を**接地面の薄い層**に限定（半深 2m・中心 z+0.5m）。
				//   旧 = 半深 12m で自身のハンマーまで体積に含み白飛びしていた。
				//   footprint（Y/Z = AggroR）は不変 = 見た目=判定の輪郭維持（縁環は材側）
				Dc->DecalSize = FVector(2.f * M2CM, AggroR() * M2CM, AggroR() * M2CM);
				Dc->SetRelativeLocation(FVector(0.f, 0.f, 0.5f * M2CM));
				GazeDecal = Dc;
				// v50.2: 自身のメッシュはデカールを**受けない**（二重の保険）
				if (Mesh) { Mesh->SetReceivesDecals(false); }
				if (SkelMesh) { SkelMesh->SetReceivesDecals(false); }
			}
			// 🔴 v62-16 宿題C: **床の足跡**を幾何で出す（Ric 裁定「足元より先くらい・とにかく狭く」の対象）。
			//   足跡を決めるのは減衰半径ではなく**軸俯角**である。
			//   取付高 h・軸俯角 p・半頂角 c のとき、俯角 a のレイは水平距離 h/tan(a) で接地する
			//   （ただしレイ長 h/sin(a) が到達を超えたら**床に届かない**）。
			{
				const float H = XGearTuning::V49::EyeHeightM;
				const float P = XGearTuning::GRD_RearHalfDeg * 0.9f * XGearGazePitchMul();
				const float C = XGearTuning::V62Q::GazeConeDeg;
				const float ReachM = GazeReachCm() / M2CM;
				auto Ground = [H, ReachM](float ADeg) -> float
				{
					if (ADeg <= 0.5f) { return -1.f; }                     // 水平以上 = 接地しない
					const float R = H / FMath::Sin(FMath::DegreesToRadians(ADeg));
					if (R > ReachM) { return -2.f; }                        // 減衰で打ち切り
					return H / FMath::Tan(FMath::DegreesToRadians(ADeg));
				};
				const float Near = Ground(P + C), Axis = Ground(P), Far = Ground(P - C);
				UE_LOG(LogTemp, Warning,
				       TEXT("[GRD-EYE-FOOT] %s 床の足跡: 近端 %.1fm / 軸 %.1fm / **遠端 %.1fm**"
				            "（取付高 %.1fm・軸俯角 %.1f°・半頂角 ±%.0f°・到達 %.0fm）"
				            " — 負値 = -1 水平以上 / -2 減衰で床に届かず"),
				       *GetName(), Near, Axis, Far, H, P, C, ReachM);
			}
			UE_LOG(LogTemp, Warning,
			       // 🔴 v62-12 §2: ログも**実際に設定した値**を出す（旧ログは ±60°/×1.35 を
			       //   固定文字列で書いていたため、コードを縮めてもログだけ古い値を言い続けた
			       //   = 「ログは正しいが描画が違う」を自分で作る形。実値を印字する）。
			       TEXT("[GRD-EYE] %s 視線: 照射扇 ±%.0f° / **照射到達 %.0fm** ｜ 判定扇 ±%.0f° / "
			            "判定到達 %.0fm（= AggroR・**不変**）/ 紫→捕捉=赤 / 形態=%s"
			            " / 光条メッシュ=%s / 空気散乱=%.2f"
			            " — v62-12 §2 で照射 < 判定（光の外でも判定には入る）"
			            " / 🔴 v62-13 §1 で光を**幾何形として置かない**（当たった面で語る）"),
			       *GetName(), V62Q::GazeConeDeg, GazeReachCm() / M2CM, GRD_RearHalfDeg, AggroR(),
			       GXGearGuardianEye == 3 ? TEXT("実スポット（ヘッドライト型・既定）")
			                              : (GXGearGuardianEye == 2 ? TEXT("旧スポット")
			                                 : (GXGearGuardianEye == 1 ? TEXT("旧デカール（退役）")
			                                    : TEXT("OFF"))),
			       // 🔴 実体の有無をそのまま言う（「退役した」と書いて実は生きている、を作らない）
			       GazeBeam ? TEXT("🔴 有（xgear.GazeBeam 1 = 旧表現）") : TEXT("無（退役・既定）"),
			       GazeSpot ? GazeSpot->VolumetricScatteringIntensity : -1.f);
		}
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
	case EWardenState::Sortie:  return TEXT("Sortie");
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

// 🔴 v67b: アクタ種別の対照（0=通常 / 1=Guardian に SK_PHX_01 / 2=1 + 自機前方に固定）
static int32 GXGearWardenPhxSwap = 0;
static FAutoConsoleVariableRef CVarXGearWardenPhxSwap(
	TEXT("xgear.WardenPhxSwap"), GXGearWardenPhxSwap,
	TEXT("v67b C-34 対照: Guardian の SkelMesh を SK_PHX_01 へ差し替え（2=自機前方に固定）"),
	ECVF_Cheat);

// 🔴 v67b: 材質を既知の不透明材へ上書きする対照（1 = 上書き）
static int32 GXGearWardenPhxSwapMat = 0;
static FAutoConsoleVariableRef CVarXGearWardenPhxSwapMat(
	TEXT("xgear.WardenPhxSwapMat"), GXGearWardenPhxSwapMat,
	TEXT("v67b C-34 対照: 差替後の材質を BasicShapeMaterial へ上書き（材質が原因か判定）"),
	ECVF_Cheat);

// 🔴 v67b: 原点ずれの打ち消し（1 = 補正）。これで姿が出れば C-34 の名前が確定する。
static int32 GXGearWardenPhxSwapFix = 0;
static FAutoConsoleVariableRef CVarXGearWardenPhxSwapFix(
	TEXT("xgear.WardenPhxSwapFix"), GXGearWardenPhxSwapFix,
	TEXT("v67b C-34: 差替後にバウンズ中心と部品位置の Z 差を打ち消す"), ECVF_Cheat);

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
	XGearApplyUro(SkelMesh, *ModelKey);   // v52: URO を強める（v51 [F] 承認・共通ヘルパ）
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
	if (Reject.IsEmpty() && XGearSkelNaniteOn(SK))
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
	// 🔴 v67b アクタ種別の対照（Ric の v67 指示の本体）:
	//   **確実に写っているアクタ = Guardian** の SkelMesh を SK_PHX_01 へ差し替える。
	//   活性 PE は 1 試合 1〜3 体で巣から動かず、**框に一度も入らなかった**（v67 実測）ので
	//   乗り物を変えた。Guardian は常時居て自機へ寄るため、対照が**必ず観測できる**。
	//     写る   → 資産と経路は健全 = 問題は `AXGearPhoenix/Foxhound` の**アクタの出し方**
	//     写らない → 資産 SK_PHX_01 が**どのアクタでも描画されない**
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
		bNanite = XGearSkelNaniteOn(SkelMesh->GetSkeletalMeshAsset());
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
		// 🔴 不具合29: 下限を 0.35 → ANIM_RateMin(0.15) へ。speed_ref を実測で正した結果、
		//    巡回 2.8m/s の正しいレートは 2.8/10.2 = **0.27** で、旧下限 0.35 に張り付いて
		//    **27% 足が余ったまま**になっていた。下限は「止まって見えない」ための保険であって、
		//    較正を上書きする値ではない（下限が較正に勝つと、直したつもりの滑りが残る）。
		Rate = FMath::Clamp(SpeedMps / Best->SpeedRef, ANIM_RateMin, ANIM_RateMax) * Best->Rate
		       * GXGearSimBadGait;   // 陰性対照（既定 1.0 = 無影響）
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
	XGEAR_GT_SCOPE("Warden.UpdateMotionTick");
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
	// v49 §3b: 1 パス目 = 重複禁止 / 空なら 2 パス目 = 重複許容（空白を作らない）
	if (NestPhaseIdx >= 0 && !bAllTakenFallback)
	{
		AXGearPawn* R = nullptr;
		{
			const_cast<AXGearWarden*>(this)->bAllTakenFallback = false;
			R = FindSlowestPass();
		}
		if (!R)
		{
			const_cast<AXGearWarden*>(this)->bAllTakenFallback = true;
			R = FindSlowestPass();
			const_cast<AXGearWarden*>(this)->bAllTakenFallback = false;
		}
		return R;
	}
	return FindSlowestPass();
}

AXGearPawn* AXGearWarden::FindSlowestPass() const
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
		// v34 §5 不具合38: スポーン後 GRD_PreyMinAgeSec 未満は候補から除外。
		// 開始直後・リスポーン直後は全機ほぼ静止 =「最遅」選定が事実上のランダム処刑になっていた
		// （読み合い成立前の処刑 = 理不尽側。失速 → VULNERABLE → 執行の本経路は不変）
		if (P->SpawnAgeSec() < GRD_PreyMinAgeSec)
		{
			continue;
		}
		// 🔴 v44 §4（不具合48）: **セッション時刻でも守る**。v34 の年齢基準はロードが長いと
		//   セッション開始時点で既に 15s を超えており、開始 t≈6.5s の執行（v43 econ 実測）を
		//   通していた。開始 GRD_PreyMinAgeSec 秒はフィールドに箱を生まない = t=0 の正は semtex のみ
		if (AXGearVSGameMode* SGm = AXGearVSGameMode::Get(GetWorld());
		    SGm && SGm->SessionTime() < GRD_PreyMinAgeSec)
		{
			continue;
		}
		if (FVector::Dist2D(P->GetActorLocation(), PatrolCenter) / M2CM > JurisdictionR())
		{
			continue;
		}
		// 🔴 v49 §3b（§2b.2 検算の帰結）: 統合後は 3 基が同一管轄 = 全基が同じ「最遅」を選び、
		//   最遅の 1 機に**三重捕食が必ず成立**していた（脱出リグ 0/2 の実測）。
		//   「壁ではなく網」を標的にも適用 — **他の番人が既に狙う機体は候補から外す**
		//   （全機が取られている時だけ重複可 = 誰も狩らない空白は作らない）
		if (NestPhaseIdx >= 0)
		{
			bool bTaken = false;
			for (TActorIterator<AXGearWarden> Wi(GetWorld()); Wi; ++Wi)
			{
				if (*Wi != this && Wi->bTerritorial && Wi->Target.Get() == P)
				{
					bTaken = true;
					break;
				}
			}
			if (bTaken && !bAllTakenFallback)
			{
				continue;
			}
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
		T->ExecuteKill(this, TEXT("製品:ガーディアン執行"));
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
		T->ExecuteKill(this, TEXT("製品:ガーディアン執行"));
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

// 🔴 不具合28 要求1: 喪失理由を**使った数値ごと**返す。
// 「なぜ CHASE をやめたか」がログに残らなければ往復の原因には届かない（Ric 指摘どおり）。
const TCHAR* AXGearWarden::TargetLostReason(AXGearPawn* T) const
{
	static FString Buf;   // 1 フレーム内で使い切る前提のログ用バッファ
	if (!T)                { return TEXT("対象なし"); }
	if (T->IsImmune())     { return TEXT("対象が無敵中"); }
	if (T->IsDying())      { return TEXT("対象が死亡中"); }
	if (T->bSessionFrozen) { return TEXT("セッション凍結"); }
	// 🔴 不具合28 で判明した第2の欠陥（要求2-d = 追跡の中断条件が過敏）:
	//    旧実装は呼び出し側から **「自機との距離」** を受け取って deaggro 判定に使っていた。
	//    しかし v10 の捕食（docs/24 §1）以降、対象は**徘徊機体でもありうる**。
	//    実測（v15.2 [GRD追跡]）: 「渡された距離 214m > 80m / 実際の対象距離 41m」 —
	//    自機が遠いだけで、目の前 41m に居る対象を毎回すぐ手放していた。
	//    Ric 実走 38 分のログでは **凝視 868 回のうち完了はわずか 3 回**（1.5s のテレグラフが 1ms で消える）。
	//    → 距離は**必ず対象そのものとの距離**を測る（VSlice では対象 = 自機なので挙動は不変）。
	const float DistM = FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM;
	if (bTerritorial)
	{
		// v31 遊撃チェイス: リーシュは発見地点（SortieAnchor）。執行対象（VULNERABLE）限定なので
		// 失速から復帰したら手放す（遊撃は執行の純度を守る = 中立での重撃はしない）
		if (bSortieChase)
		{
			const float DistAnchor = FVector::Dist2D(T->GetActorLocation(), SortieAnchor) / M2CM;
			if (DistAnchor > GRD_SortieChaseM)
			{
				Buf = FString::Printf(TEXT("遊撃リーシュ外（対象→発見地点 %.0fm > %.0fm）"),
				                      DistAnchor, GRD_SortieChaseM);
				return *Buf;
			}
			if (!T->IsVulnerable() && !T->IsGlut())
			{
				return TEXT("遊撃対象が失速/過食から復帰（執行圧の対象のみ追う）");
			}
			if (DistM > WardenDeaggroRangeM)
			{
				Buf = FString::Printf(TEXT("遊撃deaggro（対象距離 %.0fm > %.0fm）"), DistM,
				                      WardenDeaggroRangeM);
				return *Buf;
			}
			return nullptr;
		}
		// 境界 deaggro: 対象が管轄外へ出たら追わない（境界ダンス・釣り出しの土台）
		const float DistNest = FVector::Dist2D(T->GetActorLocation(), PatrolCenter) / M2CM;
		if (DistNest > JurisdictionR())
		{
			Buf = FString::Printf(TEXT("対象が管轄外（対象→巣 %.0fm > %.0fm）"), DistNest, JurisdictionR());
			return *Buf;
		}
		if (DistM > WardenDeaggroRangeM)
		{
			// 🔴 ここに渡ってくる DistM が「自機との距離」であることに注意（不具合28 の切り分け対象）。
			//    対象が PE なら**対象との距離ではない** — 数値を出して初めて食い違いが見える。
			Buf = FString::Printf(TEXT("deaggro（対象距離 %.0fm > %.0fm）"), DistM, WardenDeaggroRangeM);
			return *Buf;
		}
		return nullptr;
	}
	if (!T->IsVulnerable()) { return TEXT("対象が VULNERABLE でない"); }
	if (DistM > WardenDeaggroRangeM)
	{
		Buf = FString::Printf(TEXT("deaggro（%.0fm > %.0fm）"), DistM, WardenDeaggroRangeM);
		return *Buf;
	}
	return nullptr;
}

void AXGearWarden::SetState(EWardenState NewState, const TCHAR* Why)
{
	if (State == NewState)
	{
		return;
	}
	State = NewState;
	StateTimer = 0.f;
	LastWhy = Why ? Why : TEXT("—");
	if (NewState == EWardenState::Patrol)
	{
		bSortieChase = false;   // v31: 遊撃チェイスのリーシュ切替を必ず戻す（Patrol = 平時）
	}
	PlayMotionForState(NewState);   // v11: ステート遷移でモーションを切り替え（定義が無ければ無変化）
	// 🔴 v11.2 実測のクラッシュ: ここに**ステート名の固定配列（9 要素）**が重複定義されていて、
	//    10 番目に Turn を足した瞬間に**範囲外読み → ACCESS_VIOLATION**（書式化中に落ちる）。
	//    → 単一真実源 `WardenStateName()` に統一。以後ステートを足しても壊れない。
	UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s state=%s 理由=%s"), *GetName(),
	       *FString(WardenStateName(NewState)).ToUpper(), *LastWhy);   // 従来の大文字表記を維持
}

// ---- v26 音（docs/29 §4）: 脈動の駆動と、鳴らす/鳴らさないの判断 -------------------------
// 🔴 判断をここ 1 箇所に閉じる。音を出す条件が散ると、
//    「なぜ鳴った / なぜ鳴らなかった」が後から検証できなくなる（v25 の扉と同じ失敗をしない）。
void AXGearWarden::UpdateAudio(float Dt)
{
	XGEAR_GT_SCOPE("Warden.UpdateAudio");
	if (!Synth)
	{
		return;
	}
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	AXGearPawn* Player = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;

	// 🔴 §4a: **その Guardian が「自分」を Target にしたときだけ**鳴らす。
	//    3 体が常時鳴らすと「狙われた」という状態が音から読めなくなる（S1 の役割分担が壊れる）。
	bool bTargetIsPlayer = (Player != nullptr) && (Target.Get() == Player);

	// 🔴 v26 実測の不具合①「2 体が同時に脈動」= 自作の検査（§7）が捕まえた。
	//    Target は**複数の Guardian が同時に持てる**ので、条件を「自分を狙っている」だけにすると
	//    重なる。音量も足し合わさり、距離が読めなくなる（= 音が状態を伝えなくなる）。
	//    → **最も近い 1 体だけが鳴る**（同距離は名前順で決定論的に割る）。
	if (bTargetIsPlayer)
	{
		const float MyD = FVector::Dist2D(Player->GetActorLocation(), GetActorLocation());
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			AXGearWarden* W = *It;
			if (W == this || W->Target.Get() != Player)
			{
				continue;
			}
			const float OD = FVector::Dist2D(Player->GetActorLocation(), W->GetActorLocation());
			if (OD < MyD || (OD == MyD && W->GetName() < GetName()))
			{
				bTargetIsPlayer = false;   // より近い個体に譲る
				break;
			}
		}
	}

	// 🔴 v26 実測の不具合②「脈動が途切れすぎる」= 100s で **2 回・計 2 秒**しか鳴らなかった。
	//    Target は頻繁に張り替わるので、それに 1:1 で追従させると**音が明滅して情報にならない**。
	//    脈動は「狙われている」という**状態**の信号なので、**ヒステリシスを入れて保持する**
	//    （§4b「距離 + 状態」/ 視線の 1.5s ヒステリシスと同じ思想）。
	//    ⚠ 保持は**音を鳴らし続ける**方向にのみ効かせる（早く鳴らす方向には効かせない）。
	if (bTargetIsPlayer)
	{
		PulseHoldT = AUD_PulseHoldSec;
	}
	else if (PulseHoldT > 0.f)
	{
		PulseHoldT = FMath::Max(0.f, PulseHoldT - Dt);
		bTargetIsPlayer = (PulseHoldT > 0.f) && (Player != nullptr);
	}
	// 🔴 §4c の核: 振りかぶり = **音が止まる**。静寂そのものが予告である。
	const bool bWindup = (State == EWardenState::Attack);
	// 凝視 = 脈動をやめて**一定の高さに張り付く**（Gaze / Detect）
	const bool bLock = (State == EWardenState::Gaze) || (State == EWardenState::Detect);

	// ---- 予告の静寂の窓を**先に**決める（判断の順序をここで固定する）------------------
	// 🔴 v26 実測で 2 度作り直した指標:
	//   ① 初版 = 脈動の「立ち下がり」で数えた → **振りかぶり前に鳴っていないと観測できない**。
	//      決定論リグでは Target 獲得と Attack が同時に入るので 5 ラン連続「判定不能」。
	//   ② 2 版 = 窓で測るようにした → 陽性は通ったが、**陰性対照が発火しなかった**。
	//      静寂を `!bWindup` で Gate の**上流**に置いていたため、`AudioForceLeak` が届かなかった
	//      （= 抑止の経路が 2 本あり、検査は片方しか触れていなかった）。
	//   → **抑止は Gate 1 本に集約する。** 窓の入口で 1 度だけ問い、結果を窓の間保持する。
	//      これで陰性対照が「鳴ってしまう」を作れる = 検査が 🔴 を出せることを証明できる。
	const bool bWindowNow = bWindup && (Player != nullptr) && (Target.Get() == Player);
	if (bWindowNow && !bWindupWindow)
	{
		bWindupWindow = true;
		// 通常は false（= 静寂）。`xgear.AudioForceLeak 1` のときだけ true が返り、
		// Gate が EmittedWhileWindup を積むので **検証が 🔴 になる**。
		bWindupAllowed = XGearAudio::Gate(EXGearSfx::GuardianPulse,
		                                  /*bSelfEmittedWhileStealth=*/false,
		                                  /*bWindupSilence=*/true);
		UE_LOG(LogTemp, Warning,
		       TEXT("[AUDIO] 予告の静寂 開始 = %s（windup %.1fs / 対象 %s）— この間の発音は 0 でなければならない%s"),
		       *GetName(), WardenWindupSec, *Player->GetName(),
		       bWindupAllowed ? TEXT(" 🔴 ForceLeak により**漏らしている**（陰性対照）") : TEXT(""));
	}
	else if (!bWindowNow && bWindupWindow)
	{
		bWindupWindow = false;
		bWindupAllowed = false;
		UE_LOG(LogTemp, Warning, TEXT("[AUDIO] 予告の静寂 終了 = %s"), *GetName());
	}
	const bool bSilenced = bWindup && !bWindupAllowed;

	float Level = 0.f, Hz = AUD_PulseHzFar, Tone = AUD_ToneHzBase;
	if (bTargetIsPlayer && !bSilenced)
	{
		const float D = FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) / M2CM;
		Level = XGearAudio::LevelFromDistance(D, AggroR(), WardenAttackRangeM);
		Hz = FMath::Lerp(AUD_PulseHzFar, AUD_PulseHzNear, Level);
		Tone = bLock ? AUD_ToneHzGaze : AUD_ToneHzBase;
	}
	const bool bWant = (Level > 0.001f);
	Synth->SetPulse(Level, Hz, Tone, bLock, /*bSilent=*/!bWant);

	// ---- 辺検出でだけログと勘定を動かす（毎フレーム数えない）--------------------------
	if (bWant && !bPulseOn)
	{
		// 消灯は**自機が出す音**の話なので Guardian の脈動は止めない（§4a / §7 注記）
		if (XGearAudio::Gate(EXGearSfx::GuardianPulse,
		                     /*bSelfEmittedWhileStealth=*/false, /*bWindupSilence=*/false))
		{
			bPulseOn = true;
			XGearAudio::NotePulseActive(true);
			UE_LOG(LogTemp, Warning, TEXT("[AUDIO] 脈動 開始 = %s → %s（Target のみ / 距離 %.0fm）"),
			       *GetName(), *Player->GetName(),
			       FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) / M2CM);
		}
	}
	else if (!bWant && bPulseOn)
	{
		bPulseOn = false;
		XGearAudio::NotePulseActive(false);
		UE_LOG(LogTemp, Log, TEXT("[AUDIO] 脈動 終了 = %s（%s）"), *GetName(),
		       bSilenced ? TEXT("振りかぶり = 静寂へ") : TEXT("Target 喪失/管轄外"));
	}
}

// ---- 🔴 不具合28: 往復の時系列トラッキング（要求1）--------------------------------------
// 症状「動いて元の場所に戻る」を**推測せずに**掴むための常設計測。
// 二層に分けて測るのが要点:
//   ① アクタ層 = SetActorLocation で動く座標（FSM・巡回・追跡が作る動き）
//   ② メッシュ層 = ボーンのアクタ相対オフセット（アニメーションが作る見た目の動き）
// 「アクタは巡回リングを回っているだけなのに、見た目は前へ滑って戻る」は ② にしか出ない。
// 不具合25/26 の解析は ① だけを見ていたため、往復を 2 度取り逃がした。
void AXGearWarden::TrackRoundTrip(float Dt)
{
	TraceSessionT += Dt;
	TraceT += Dt;
	MeshSnapT += Dt;

	// ---- ② メッシュ層: 表示中のボーンがアクタ原点からどれだけズレているか（実メートル）----
	// RTS_Actor = アクタ空間 = コンポーネントのスケール込み = **画面で見えるズレそのもの**
	if (bSkeletal && SkelMesh && SkelMesh->GetNumBones() > 0)
	{
		if (DriftBone.IsNone())
		{
			// 腰（Hip/Pelvis）= 全身の並進を代表するボーン。無ければ根元から 3 本目で代用
			const int32 N = SkelMesh->GetNumBones();
			for (const TCHAR* Key : { TEXT("Hip"), TEXT("Pelvis"), TEXT("Root") })
			{
				for (int32 i = 0; i < N && DriftBone.IsNone(); ++i)
				{
					if (SkelMesh->GetBoneName(i).ToString().Contains(Key))
					{
						DriftBone = SkelMesh->GetBoneName(i);
					}
				}
				if (!DriftBone.IsNone()) { break; }
			}
			if (DriftBone.IsNone()) { DriftBone = SkelMesh->GetBoneName(FMath::Min(N - 1, 2)); }
			// 参照ポーズでの位置を基準にする（= 「あるべき場所からどれだけ滑ったか」を直接測る）。
			// これが無いと「ボーンが原点から離れている」だけの定常オフセットを往復と誤読する。
			MeshRefOff = FVector2D(SkelMesh->GetSocketTransform(DriftBone, RTS_Actor).GetLocation().X / M2CM,
			                       SkelMesh->GetSocketTransform(DriftBone, RTS_Actor).GetLocation().Y / M2CM);
			UE_LOG(LogTemp, Warning,
			       TEXT("[GRD追跡] %s メッシュ層の計測ボーン = %s（index %d / 全 %d 本 / 基準オフセット %.2fm）"),
			       *ModelKey, *DriftBone.ToString(), SkelMesh->GetBoneIndex(DriftBone), N,
			       MeshRefOff.Size());
		}
		const FVector B = SkelMesh->GetSocketTransform(DriftBone, RTS_Actor).GetLocation();
		const FVector2D Off = FVector2D(B.X / M2CM, B.Y / M2CM) - MeshRefOff;
		// 折り返し（fold）の判定は「1 フレームの跳び」ではなく**山からの落差**で見る。
		// 実測: 巻き戻りは 1 フレームではなく 3 フレーム（≒33ms）に分かれて起きるため、
		// フレーム差分だけだと振幅を 1/3（5.8m）に過小評価する（= 検出器自身の silent cap）。
		if (bMeshOffInit)
		{
			const float Now = Off.Size();
			MeshPeakM = FMath::Max(MeshPeakM, Now);
			// 山から十分落ちた かつ 直近の報告から間が空いた = 1 回の折り返し
			if (MeshPeakM - Now > GRD_MeshSnapM && MeshSnapT > GRD_MeshFoldMinSec)
			{
				MeshSnapAmpM = MeshPeakM;
				MeshSnapPeriodS = MeshSnapT;
				MeshSnapT = 0.f;
				++MeshSnapCount;
				UE_LOG(LogTemp, Warning,
				       TEXT("[GRD] 🔴 往復検知（メッシュ層）%s motion=%s 振幅=%.1fm 周期=%.2fs 累計%d回 — "
				            "アクタは巡回しているだけなのに**見た目が %.1fm 滑って戻った** "
				            "= そのクリップに前進が焼き込まれている"),
				       *ModelKey, *CurMotionId, MeshSnapAmpM, MeshSnapPeriodS, MeshSnapCount, MeshSnapAmpM);
				MeshPeakM = Now;
			}
		}
		MeshOffPrev = Off;
		bMeshOffInit = true;
		MeshOffMaxM = FMath::Max(MeshOffMaxM, Off.Size());
		MeshOffMinM = FMath::Min(MeshOffMinM, Off.Size());

		// ---- 🔴 不具合29: footskate の機械判定（Ric 要求「接地足の world 速度 ≈ 0」）------
		// 歩調が正しく較正されていれば、**接地している足は地面に対して止まっている**。
		// 滑り = 接地足の world 水平速度。機体速度に対する比で出す（速度に依らず読める）。
		if (SkateFeet.Num() == 0)
		{
			const int32 N = SkelMesh->GetNumBones();
			for (int32 i = 0; i < N; ++i)
			{
				const FString BN = SkelMesh->GetBoneName(i).ToString();
				if (BN.Contains(TEXT("Foot")) || BN.Contains(TEXT("Toe")))
				{
					SkateFeet.Add(SkelMesh->GetBoneName(i));
				}
			}
			SkatePrev.SetNum(SkateFeet.Num());
			bSkateInit = false;
		}
		// 🔴 描画されていない間はポーズを更新しない設定（OnlyTickPoseWhenRendered）なので、
		//    そのとき足は体と一緒に動く = **滑り 100% と誤検知する**（実測で踏んだ）。
		//    計測できない状態を「異常」と報告しない — 偽陽性は silent pass と同じくらい検査を殺す。
		if (!SkelMesh->WasRecentlyRendered(0.5f))
		{
			bSkateInit = false;
			SkateMps = -1.f;             // 負値 = 計測不能（ログでは「—」）
		}
		else if (SkateFeet.Num() > 0)
		{
			int32 Low = 0;
			float LowZ = BIG_NUMBER;
			TArray<FVector> Now;
			Now.Reserve(SkateFeet.Num());
			for (int32 i = 0; i < SkateFeet.Num(); ++i)
			{
				const FVector W = SkelMesh->GetSocketLocation(SkateFeet[i]);
				Now.Add(W);
				if (W.Z < LowZ) { LowZ = W.Z; Low = i; }
			}
			// 🔴 URO（bEnableUpdateRateOptimizations）はポーズを数フレームに 1 回しか評価しない。
			//    評価されなかったフレームは足が体と一緒に動くだけなので **滑り 100% と誤検知**する
			//    （実測。WasRecentlyRendered だけでは防げなかった）。
			//    → **コンポーネント空間で足が動いたフレームだけ**を採る = ポーズ更新の有無で判定。
			const FVector LocalNow = SkelMesh->GetSocketTransform(SkateFeet[Low], RTS_Component).GetLocation();
			const bool bPoseUpdated = !LocalNow.Equals(SkateLocalPrev, 0.01f);
			SkateLocalPrev = LocalNow;
			if (bSkateInit && bPoseUpdated && Dt > 0.001f && Dt < 0.2f && LowLast == Low)
			{
				// 接地足が同じフレーム間だけ測る（踏み替えの瞬間は物理的に滑って当然）
				const float V = FVector::Dist2D(Now[Low], SkatePrev[Low]) / M2CM / Dt;
				SkateMps = FMath::FInterpTo(FMath::Max(SkateMps, 0.f), V, Dt, 5.f);
			}
			SkatePrev = Now;
			LowLast = Low;
			bSkateInit = true;
		}
	}

	// ---- ① アクタ層: 巣距離の 1 秒窓 min/max（b: 半径の不整合 / 往復の振幅）----
	const float NestM = FVector::Dist2D(GetActorLocation(), PatrolCenter) / M2CM;
	NestMinM = FMath::Min(NestMinM, NestM);
	NestMaxM = FMath::Max(NestMaxM, NestM);
	// ---- c: 移動目標点の振動（方位が毎フレーム跳ねていないか）----
	if (!GoalPrev.IsNearlyZero() && !MoveGoal.IsNearlyZero())
	{
		const FVector A = GoalPrev - GetActorLocation();
		const FVector B2 = MoveGoal - GetActorLocation();
		if (A.SizeSquared2D() > 1.f && B2.SizeSquared2D() > 1.f)
		{
			GoalFlipDeg = FMath::Max(GoalFlipDeg,
				FMath::Abs(FMath::FindDeltaAngleDegrees(A.Rotation().Yaw, B2.Rotation().Yaw)));
		}
	}
	GoalPrev = MoveGoal;

	if (TraceT < GRD_TraceSec)
	{
		return;
	}
	TraceT = 0.f;
	AXGearPawn* T = Target.Get();
	const FVector L = GetActorLocation();
	const float TDistM = T ? FVector::Dist2D(T->GetActorLocation(), L) / M2CM : -1.f;
	const float TNestM = T ? FVector::Dist2D(T->GetActorLocation(), PatrolCenter) / M2CM : -1.f;
	UE_LOG(LogTemp, Warning,
	       TEXT("[GRD追跡] %s t=%.0fs st=%s(%.1fs) 位置=(%.0f,%.0f)m 巣=%.0fm[%.0f〜%.0f] "
	            "対象=%s(%.0fm 巣%.0fm) 目標=(%.0f,%.0f)m 速度=%.1f/%.1fm/s 目標振れ=%.0f° "
	            "メッシュ=%.1f〜%.1fm[%s](往復%d回 振幅%.1fm 周期%.2fs) 滑り=%.1fm/s(%.0f%%)%s 理由=%s"),
	       *GetName(), TraceSessionT, WardenStateName(State), StateTimer,
	       L.X / M2CM, L.Y / M2CM, NestM, NestMinM, NestMaxM,
	       T ? *T->GetName() : TEXT("なし"), TDistM, TNestM,
	       MoveGoal.X / M2CM, MoveGoal.Y / M2CM, MeasuredMps, CmdSpeedMps, GoalFlipDeg,
	       bSkeletal ? MeshOffMinM : 0.f, MeshOffMaxM,   // 静的メッシュ個体は計測対象外 = 0 で出す
	       *CurMotionId, MeshSnapCount, MeshSnapAmpM, MeshSnapPeriodS,
	       FMath::Max(SkateMps, 0.f),
	       (SkateMps >= 0.f && MeasuredMps > 0.3f) ? SkateMps / MeasuredMps * 100.f : 0.f,
	       (SkateMps < 0.f) ? TEXT("—")                                  // 非描画 = 計測不能
	           : (bSkeletal && MeasuredMps > 1.0f && SkateMps > MeasuredMps * ANIM_SkateWarnK)
	               ? TEXT("🔴") : TEXT("✅"),
	       *LastWhy);
	NestMinM = 1e9f;
	NestMaxM = -1e9f;
	GoalFlipDeg = 0.f;
	MeshOffMaxM = 0.f;
	MeshOffMinM = 1e9f;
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
	MoveGoal = TargetLoc;      // 不具合28 要求1/c: 移動目標点をログに出す（振動の検知）
	CmdSpeedMps = SpeedMps;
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
	// 🔴 不具合28 の副産物として実測で判明した潜在バグ（v10.1 以来）:
	//    これは**位置に足し込む増分**として書かれていたため、前フレームのズレが既に
	//    GetActorLocation() に含まれたまま毎フレーム再度足され、**累積**していた。
	//    sin はフレーム間でほぼ変わらないので同じ向きに 0.35m/フレームずつ積み上がる
	//    = 実測 15〜22m/s の横流れ（指令 2.8m/s に対して）。
	//    プロシージャル演出が生きている個体だけで起きる（bMotionSuppress=false =
	//    スケルタル資産の無い CORE_KEEPER / VOID_LANCER）→ **個体差の正体**でもある。
	//    → **オフセットは差分で当てる**（今回の値を足し、前回の値を引く）。
	const FVector Side = FRotator(0.f, GetActorRotation().Yaw + 90.f, 0.f).Vector();
	const FVector ShiftVec = Side * GND_GuardShiftM * M2CM * FMath::Sin(WalkPhase)
		* FMath::Min(CurSpeedMps / 3.f, 1.f) * ProcK;
	NewLoc += ShiftVec - AppliedShift;
	AppliedShift = ShiftVec;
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
		// v26 音: 足音（docs/29 §2b = 12m の質量・地面越しの低域・**歩幅と同期**）。
		// 🔴 足音は Target 限定にしない — 「そこに居る」は狙われていなくても伝えてよい情報で、
		//    §4c の「管轄内・非 Target = 微かな環境ノイズ」に当たる。脈動（狙われた）とは別の層。
		// 🔴 消灯（A-1）では**止めない**: §4a「自分が消えても Guardian の圧は消えない」。
		//    消灯で止めるのは**自機が出す音**であって、Guardian が出す音ではない（§7 の注記）。
		if (Synth && PDistM < AUD_StepAudibleM
		    && XGearAudio::Gate(EXGearSfx::GuardianStep,
		                        /*bSelfEmittedWhileStealth=*/false,
		                        /*bWindupSilence=*/State == EWardenState::Attack))
		{
			Synth->TriggerThump(
				AUD_StepLevel * FMath::Clamp(1.f - PDistM / AUD_StepAudibleM, 0.f, 1.f),
				AUD_StepToneHz);
		}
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
		SetState(EWardenState::Patrol, TEXT("NaN/逸脱リセット"));
	}
}

void AXGearWarden::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("Warden.Tick");
	// 🔴 v67b: 差し替えた Guardian 1 体を**自機の前方 6m**へ固定する（框を構造で保証）。
	//   v67 は「差し替えは成立したが框に一度も入らない」で観測できなかった。
	//   観測できない対照は対照ではないので、framing を運に任せない。
	if ((GXGearWardenPhxSwap == 2 || GXGearWardenPhxSwap == 3) && bSkeletal)
	{
		static TWeakObjectPtr<AXGearWarden> GParked;
		if (!GParked.IsValid()) { GParked = this; }
		if (GParked.Get() == this)
		{
			// 🔴 差し替えは **Tick で**行う。`SetupSkeletal` は Guardian の spawn 時に走るが、
			//   `-ExecCmds` の cvar 適用は**その後**なので、そこで見ると必ず 0 に見える
			//   （= v67b で実際に踏んだ。ログが 1 行も出なかった原因）。
			//   ＝ 「起動時に読む値」と「起動引数で与える値」の順序は**測ってから使う**。
			if (GXGearWardenPhxSwap == 2 && !bPhxSwapped)
			{
				bPhxSwapped = true;
				if (USkeletalMesh* PM = LoadObject<USkeletalMesh>(
						nullptr, TEXT("/Game/XGear/AI/PHX_01/skel/SK_PHX_01.SK_PHX_01")))
				{
					SkelMesh->SetSkeletalMesh(PM);
					const float PRawH = FMath::Max(PM->GetBounds().BoxExtent.Z * 2.f, 1.f);
					SkelMesh->SetWorldScale3D(FVector((GuardHeightM * M2CM) / PRawH));
					SkelMesh->SetVisibility(true);
					SkelMesh->SetHiddenInGame(false);
					UE_LOG(LogTemp, Warning,
					       TEXT("[CTRL] **アクタ種別の対照**: Guardian %s の SkelMesh を SK_PHX_01 へ"
					            " 差し替え — 骨数=%d / 可視=%d / バウンズ半径=%.1fcm / 倍率=%.2f"),
					       *ModelKey, SkelMesh->GetNumBones(), SkelMesh->IsVisible() ? 1 : 0,
					       SkelMesh->Bounds.SphereRadius, (GuardHeightM * M2CM) / PRawH);
					// 🔴 v67b: census は「材質 1/1 有効」と言うが、**有効 ≠ 描かれる**。
					//   不透明度 0 / 未コンパイル / 対応しないブレンドだと、
					//   全フラグ正常のまま**完全に透明**になる（docs/56 類型B の材質版）。
					//   → 材質の中身を名指しし、値 4 で**既知の不透明材へ差し替えて**対照を取る。
					for (int32 mi = 0; mi < SkelMesh->GetNumMaterials(); ++mi)
					{
						UMaterialInterface* MI = SkelMesh->GetMaterial(mi);
						const UMaterial* Base = MI ? MI->GetMaterial() : nullptr;
						UE_LOG(LogTemp, Warning,
						       TEXT("[CTRL] 材質[%d] = %s / 基材=%s / ブレンド=%d / 陰影=%d / "
						            "両面=%d / スケルタル可=%d"),
						       mi, MI ? *MI->GetName() : TEXT("🔴 null"),
						       Base ? *Base->GetName() : TEXT("🔴 null"),
						       Base ? (int32)Base->GetBlendMode() : -1,
						       Base ? (int32)Base->GetShadingModels().GetFirstShadingModel() : -1,
						       Base ? (Base->TwoSided ? 1 : 0) : -1,
						       MI ? (MI->CheckMaterialUsage_Concurrent(MATUSAGE_SkeletalMesh) ? 1 : 0) : -1);
					}
					if (GXGearWardenPhxSwapMat != 0)
					{
						if (UMaterialInterface* Basic = LoadObject<UMaterialInterface>(nullptr,
								TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")))
						{
							for (int32 mi = 0; mi < SkelMesh->GetNumMaterials(); ++mi)
							{
								SkelMesh->SetMaterial(mi, Basic);
							}
							UE_LOG(LogTemp, Warning,
							       TEXT("[CTRL] 🔬 材質を既知の不透明材（BasicShapeMaterial）へ上書き"
							            " — ここで**姿が出れば材質が原因**"));
						}
					}
				}
				else
				{
					UE_LOG(LogTemp, Error, TEXT("[CTRL] 🔴 SK_PHX_01 を読めない"));
				}
			}
			if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
			{
				if (const APawn* Pl = PC->GetPawn())
				{
					const FVector Fw = Pl->GetActorForwardVector().GetSafeNormal2D();
					SetActorLocation(Pl->GetActorLocation() + Fw * 600.f,
					                 false, nullptr, ETeleportType::TeleportPhysics);
					SetActorRotation((-Fw).Rotation());
					// 🔴 v67b 是正の証明: 幾何の中心が原点から **Z+7.2m** 離れているため、
					//   部品は框の中でも**形は框の上**に在る（= 一度も写らない）。
					//   → バウンズ中心と部品位置の Z 差を**打ち消す**。ここで姿が出れば確定。
					if (GXGearWardenPhxSwapFix != 0 && SkelMesh->GetSkeletalMeshAsset())
					{
						const float DzCm = SkelMesh->Bounds.Origin.Z
							- SkelMesh->GetComponentLocation().Z;
						SkelMesh->SetRelativeLocation(
							FVector(0.f, 0.f, -Capsule->GetScaledCapsuleHalfHeight() - DzCm));
					}
					// 🔴 v67b: **形がどこに在るか**を測る。可視でもバウンズ「半径」正常でも、
					//   原点から離れた所に幾何が在れば框の外＝写らない。
					//   差替の有無で同じ量を出し、**同じ計器で**比べる（陽性対照 = 値 3）。
					PhxDiagT -= DeltaSeconds;
					if (PhxDiagT <= 0.f)
					{
						PhxDiagT = 5.f;
						const FBoxSphereBounds B = SkelMesh->Bounds;
						const FVector Cam = Pl->GetActorLocation() + FVector(0, 0, 210.f);
						UE_LOG(LogTemp, Warning,
						       TEXT("[CTRL-GEO] %s 資産=%s / 部品位置=(%.0f,%.0f,%.0f) / "
						            "バウンズ中心=(%.0f,%.0f,%.0f) / ずれ=%.0fcm / 半径=%.0fcm / "
						            "カメラ〜中心=%.1fm"),
						       *ModelKey,
						       SkelMesh->GetSkeletalMeshAsset()
						           ? *SkelMesh->GetSkeletalMeshAsset()->GetName() : TEXT("null"),
						       SkelMesh->GetComponentLocation().X,
						       SkelMesh->GetComponentLocation().Y,
						       SkelMesh->GetComponentLocation().Z,
						       B.Origin.X, B.Origin.Y, B.Origin.Z,
						       FVector::Dist(B.Origin, SkelMesh->GetComponentLocation()),
						       B.SphereRadius, FVector::Dist(B.Origin, Cam) / 100.f);
					}
				}
			}
		}
	}
	// 🔴 v62-14 §1 検証リグ（計測専用・製品挙動に影響しない）:
	//   最初の territorial ガーディアンの**背後**にカメラを置き、照射方向を框へ入れる。
	//   これが無いと「視線が床を照らしているか」を撮れない（巡回するので framing できない）。
	if (GXGearGazeShot != 0 && bTerritorial && GazeSpot)
	{
		static TWeakObjectPtr<ACameraActor> GRig;
		static TWeakObjectPtr<AXGearWarden> GRigOwner;
		if (!GRigOwner.IsValid()) { GRigOwner = this; }
		if (GRigOwner.Get() == this)
		{
			const FVector Me = GetActorLocation();
			const FRotator Aim(-GRD_RearHalfDeg * 0.9f * XGearGazePitchMul(), GetActorRotation().Yaw, 0.f);
			const FVector Dir = Aim.Vector();
			// 背後やや上から、照射先（足元〜到達）を見下ろす
			const FVector CamP = Me - Dir * 9.f * M2CM + FVector(0.f, 0.f, 6.f * M2CM);
			const FVector LookAt = Me + Dir * (GazeReachCm() * 0.55f);
			if (!GRig.IsValid())
			{
				FActorSpawnParameters SP2;
				SP2.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				GRig = GetWorld()->SpawnActor<ACameraActor>(
					ACameraActor::StaticClass(), CamP, (LookAt - CamP).Rotation(), SP2);
				if (APlayerController* RPC = GetWorld()->GetFirstPlayerController())
				{
					RPC->SetViewTarget(GRig.Get());
					UE_LOG(LogTemp, Warning,
					       TEXT("[GRD-EYE] 検証リグ: %s の背後 9m からの照射を框に入れた"
					            "（到達 %.0fm / 強度 %.0flm）"),
					       *GetName(), GazeReachCm() / M2CM, XGearGazeLm());
				}
			}
			else
			{
				GRig->SetActorLocation(CamP);
				GRig->SetActorRotation((LookAt - CamP).Rotation());
			}
		}
	}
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
	TrackRoundTrip(Dt);           // 🔴 不具合28: 往復の時系列トラッキング（要求1）
	UpdateAudio(Dt);              // v26 音: 脈動（docs/29 §4 / 裁定 S3）

	// ---- v31 タスク2: 出発予告の明滅 → 出発（管轄光は GameMode TickPulse が同じ K を掛ける）----
	SortieForcePendingT = FMath::Max(0.f, SortieForcePendingT - Dt);   // 同時遊撃の保留窓の減衰
	if (SortieBlinkT > 0.f)
	{
		SortieBlinkT -= Dt;
		if (GuardGlow)
		{
			GuardGlow->SetIntensity(VIS_GuardLightLm * SortieBlinkK());   // SetIntensity = 軽経路
		}
		if (SortieBlinkT <= 0.f)
		{
			if (GuardGlow)
			{
				GuardGlow->SetIntensity(VIS_GuardLightLm);
			}
			SortieNextT = SortieRand.FRandRange(GRD_SortiePeriodMinSec, GRD_SortiePeriodMaxSec);
			// 予告が明けたら出発（Patrol に居る場合のみ。予告中に交戦へ移っていたら見送り）
			if (State == EWardenState::Patrol && !GXGearGuardianFreeze)
			{
				SortieT = 0.f;
				SortiePhase = 0;
				SortieDur = SortieRand.FRandRange(GRD_SortieRoamMinSec, GRD_SortieRoamMaxSec);
				SortieS = XGLoopNearestSM(FVector2D(GetActorLocation().X / M2CM,
				                                    GetActorLocation().Y / M2CM));
				SortieDir = (SortieRand.FRand() < 0.5f) ? 1 : -1;
				UE_LOG(LogTemp, Warning,
				       TEXT("[GRD] %s 遊撃 出発: 外周走行線へ（巡回 %.0fs / dir %+d）— 管轄が空く"),
				       *GetName(), SortieDur, SortieDir);
				SetState(EWardenState::Sortie, TEXT("遊撃 出発（予告明け）"));
			}
			else
			{
				UE_LOG(LogTemp, Log, TEXT("[GRD] %s 遊撃 見送り（予告中に交戦へ移行）"), *GetName());
			}
		}
	}
	if (PendingSkel.IsValid())
	{
		MotionEvalT = 0.f;
		TrySwapToSkeletal();      // 不具合25: 準備できたら静的 → スケルタルへ
	}

	// v49 §4 / v50.1 / 🔴 v62-8 §3: 視線の表示形態
	//   0=OFF / 1=旧デカール（退役）/ 2=旧スポット / 3=実スポット+光条コーン（既定）
	// 🔴 v62-8 §3 の事故と是正: 視線を実ライト（46,000lm）にしたため、**シェル（タイトル画面）の
	//   構図にまで光が漏れた** — 版間比較で凍結済みタイトルが **平均輝度 1.36×** に化けた
	//   （docs/13 §24「Ric 承認済みビジュアルは凍結」の違反。画素ゲートが即日で捕まえた）。
	//   タイトルは UI 状態であって試合ではないので、**MATCH に入るまで視線ライトを点けない**。
	//   （HUD やセッション時計が IsSessionHeld で止まるのと同じ扱い = シェルの唯一の窓を使う）
	bool bShellHold = false;
	if (const AXGearF1GameMode* ShGm = AXGearF1GameMode::Get(GetWorld()))
	{
		bShellHold = ShGm->IsSessionHeld();
	}
	const bool bSpotOn = !bShellHold && (GXGearGuardianEye == 2 || GXGearGuardianEye == 3);
	if (GazeSpot && GazeSpot->IsVisible() != bSpotOn)
	{
		GazeSpot->SetVisibility(bSpotOn);
		// 🔴 v62-12 §2: 縮小後の強度（V62M::GazeLmNear）。ここが v62-8 の GazeLm のままだと
		//   「範囲を縮めたのに可視トグルで元の強度に戻る」= 生成時と tick で値が食い違う。
		GazeSpot->SetIntensity(GXGearGuardianEye == 3 ? XGearGazeLm() : V49::EyeLm);
	}
	// 🔴 v62-12 §2: 到達を実行時 cvar に追従させる（Ric が 1 コマンドで詰められる）。
	if (GazeSpot)
	{
		const float WantCm = GazeReachCm();
		if (!FMath::IsNearlyEqual(GazeSpot->AttenuationRadius, WantCm, 1.f))
		{
			GazeSpot->SetAttenuationRadius(WantCm);
			GazeSpot->SetOuterConeAngle(V62Q::GazeConeDeg);
			GazeSpot->SetInnerConeAngle(V62Q::GazeConeDeg * V62P::GazeInnerMul);
		}
		// v62-14 §1: 強度の掃引を即反映（xgear.GazeLm）
		if (GXGearGuardianEye == 3
		    && !FMath::IsNearlyEqual(GazeSpot->Intensity, XGearGazeLm(), 1.f))
		{
			GazeSpot->SetIntensity(XGearGazeLm());
		}
		// 🔴 v62-16 宿題C: 軸俯角も実行時 cvar に追従させ、**実効値が変わったら足跡を出し直す**。
		//   構築時に 1 回だけ出すログは -ExecCmds 適用前に確定してしまい、
		//   「cvar を入れたのにログが旧値を言い続ける」= v62-12 で直したのと同じ形を再生産する。
		const float PitchNow = GRD_RearHalfDeg * 0.9f * XGearGazePitchMul();
		const float ReachNow = GazeReachCm() / M2CM;
		if (!FMath::IsNearlyEqual(GazeSpot->GetRelativeRotation().Pitch, -PitchNow, 0.05f))
		{
			GazeSpot->SetRelativeRotation(FRotator(-PitchNow, 0.f, 0.f));
		}
		if (!FMath::IsNearlyEqual(LoggedFootPitch, PitchNow, 0.05f)
		    || !FMath::IsNearlyEqual(LoggedFootReach, ReachNow, 0.5f))
		{
			LoggedFootPitch = PitchNow;
			LoggedFootReach = ReachNow;
			const float H = V49::EyeHeightM;
			const float C = V62Q::GazeConeDeg;
			auto Ground = [H, ReachNow](float ADeg) -> float
			{
				if (ADeg <= 0.5f) { return -1.f; }
				const float R = H / FMath::Sin(FMath::DegreesToRadians(ADeg));
				if (R > ReachNow) { return -2.f; }
				return H / FMath::Tan(FMath::DegreesToRadians(ADeg));
			};
			UE_LOG(LogTemp, Warning,
			       TEXT("[GRD-EYE-FOOT] %s **実効** 床の足跡: 近端 %.1fm / 軸 %.1fm / **遠端 %.1fm**"
			            "（取付高 %.1fm・軸俯角 %.1f°・半頂角 ±%.0f°・到達 %.0fm）"),
			       *GetName(), Ground(PitchNow + C), Ground(PitchNow), Ground(PitchNow - C),
			       H, PitchNow, C, ReachNow);
		}
	}
	if (GazeDecal && GazeDecal->IsVisible() != (GXGearGuardianEye == 1))
	{
		GazeDecal->SetVisibility(GXGearGuardianEye == 1);
	}
	// 光条コーン: 眼から前方へ伸ばす（= 光源の位置が読める）。王の光条と同じ置き方。
	if (GazeBeam)
	{
		const bool bBeamOn = !bShellHold && (GXGearGuardianEye == 3);
		if (GazeBeam->IsVisible() != bBeamOn) { GazeBeam->SetVisibility(bBeamOn); }
		if (bBeamOn)
		{
			// 🔴 v62-12 §2: 光条コーンも**スポットと同じ到達・同じ角**にする。
			//   ここを AggroR×1.35 のままにすると「ライトは 14m・光条は 40m」と
			//   **同じ物が 2 つの長さで描かれる**（どこから照らされているかが読めなくなる）。
			const float ReachCm = GazeReachCm() * V62M::BeamLenMul;
			const FVector Eye = GetActorLocation() + FVector(0.f, 0.f, V49::EyeHeightM * M2CM);
			// スポットと同じ向き（前方をやや下へ = 地面の扇が feet→到達 に伸びる）
			const FRotator Aim(-GRD_RearHalfDeg * 0.9f * XGearGazePitchMul(), GetActorRotation().Yaw, 0.f);
			const FVector Dir = Aim.Vector();
			const float RadCm = ReachCm * FMath::Tan(FMath::DegreesToRadians(V62Q::GazeConeDeg))
				* V62L::BeamRadMul;
			// 🔴 Engine の Cone は **+Z 側が尖端**。照射方向へ +Z を向けると
			//   「遠くで尖り、眼の側で広がる」= 光源の向きが逆に読める。
			//   → 局所 +Z を **-Dir** へ向け、尖端を眼の側に置く（遠くへ広がる = 光の出方と一致）。
			GazeBeam->SetWorldRotation(FRotationMatrix::MakeFromZ(-Dir).Rotator());
			GazeBeam->SetWorldLocation(Eye + Dir * (ReachCm * 0.5f));
			GazeBeam->SetWorldScale3D(FVector(RadCm * 2.f / 100.f, RadCm * 2.f / 100.f,
			                                  ReachCm / 100.f));
		}
	}
	if (GazeSpot || GazeDecal || GazeBeam)
	{
		const bool bRed = Target.IsValid()
			&& (State == EWardenState::Gaze || State == EWardenState::Chase
			    || State == EWardenState::Attack || State == EWardenState::Leap
			    || State == EWardenState::Charge || State == EWardenState::Sweep);
		if (bRed != bGazeRed)
		{
			bGazeRed = bRed;
			if (GazeSpot)
			{
				GazeSpot->SetLightColor(bRed ? FColor(255, 64, 48) : FColor(170, 100, 255));
			}
			if (GazeMid)
			{
				GazeMid->SetVectorParameterValue(TEXT("GazeTint"),
					bRed ? FLinearColor(1.f, 0.22f, 0.16f) : FLinearColor(0.62f, 0.36f, 1.f));
			}
			if (BeamMid)   // v62-8: 光条も同じ色の言語に従う（紫 → 捕捉で赤）
			{
				BeamMid->SetVectorParameterValue(TEXT("ShaftTint"),
					bRed ? FLinearColor(1.f, 0.22f, 0.16f) : FLinearColor(0.62f, 0.36f, 1.f));
			}
			UE_LOG(LogTemp, Log, TEXT("[GRD-EYE] %s %s"), *GetName(),
			       bRed ? TEXT("捕捉 → 赤（「狙われた」の可読化）") : TEXT("解除 → 紫"));
		}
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
		if (SelectT >= GRD_SelectSec && !bSortieChase
		    && (State == EWardenState::Patrol || State == EWardenState::Detect
		        || State == EWardenState::Chase || State == EWardenState::Gaze))
		{
			SelectT = 0.f;
			// v32 §4 過食（docs/32）: 管轄内に過食（evo3 の暴食者）が居れば**最遅選定より優先**。
			// 「全 Guardian のヘイト対象」= 光ではなく匂い = 消灯でも逃れられない（捕食選定と同格）
			AXGearPawn* Glut = nullptr;
			if (!GXGearGuardianFreeze)
			{
				for (TActorIterator<AXGearPawn> Gi(GetWorld()); Gi; ++Gi)
				{
					AXGearPawn* GP = *Gi;
					if (GP && GP->IsGlut() && !GP->IsDying() && !GP->IsImmune()
					    && !GP->bSessionFrozen
					    && FVector::Dist2D(GP->GetActorLocation(), PatrolCenter) / M2CM
					           <= JurisdictionR())
					{
						Glut = GP;
						break;
					}
				}
			}
			if (Glut && Glut != Target.Get())
			{
				Target = Glut;
				Glut->NoteSpotted(TEXT("Guardian が過食の匂いに気づいた"));
				UE_LOG(LogTemp, Warning,
				       TEXT("[GLUT] %s が過食 %s に反応（管轄内 / 最遅選定より優先）→ 凝視"),
				       *GetName(), *Glut->GetName());
				SetState(EWardenState::Gaze, TEXT("過食の匂い: ヘイト対象へ切替"));
			}
			else if (!Glut)
			{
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
						SetState(EWardenState::Gaze, TEXT("捕食選定: 管轄内の最遅へ切替"));
					}
				}
			}
		}
	}

	switch (State)
	{
	case EWardenState::Patrol:
	{
		// 🔴 v49 §3: 遊撃の自己スケジュールは**廃止**（v31 タスク2 → 巣の周回に置換 = 留守を作らない）。
		//   予告明滅・外周走行線・保留窓の各コードは残置（発火経路のみ全閉 = ForceSortie と同じ扱い）。
		// ---- 🔴 不具合28 要求3: 巡回 v2 =「管轄を見回る」（xgear.GuardianPatrolV2 / 既定 0 = 裁定待ち）----
		// 現行 v1 の実測: 半径 30m の円を 2.8m/s = **67 秒で 1 周**。しかも位置は解析式の
		// SetActorLocation = レール走行で、逸れも溜めも無い。管轄は 70m なのに巡回円の内側は
		// 面積比 18%（(30/70)²）— **侵入者が入ってくる境界には一度も近づかない**。
		// 12m の「絶対的・支配的存在」が定速の小円を回り続けるのは、支配者ではなく設備の振る舞い。
		// v2 = 管轄内に目的地を取り、歩いて向かい、着いたら止まって見回す（緩急 = docs/24 d）。
		//   ・移動は MoveTowards（旋回レート・加減速・足音）= 追跡と同じ運動 → 見た目の一貫性
		//   ・停止中は速度 0 → モーション表の速度条件で walk が外れ **look_around に自動で落ちる**
		//     （= 見回しの絵が「データ駆動のまま」手に入る。C++ にモーション名を持たない原則を維持）
		if (GXGearPatrolV2 && bTerritorial)
		{
			if (PatrolPauseT > 0.f)
			{
				PatrolPauseT -= Dt;
				CmdSpeedMps = 0.f;
				CurSpeedMps = 0.f;
				// 見回し: 体をゆっくり左右に振る（正対しない = 凝視との意味の衝突を避ける）
				SetActorRotation(FRotator(0.f, GetActorRotation().Yaw
					+ GRD_ProwlLookDegPerSec * FMath::Sin(PatrolPauseT * 2.f) * Dt, 0.f));
			}
			else
			{
				if (PatrolGoal.IsNearlyZero()
				    || FVector::Dist2D(GetActorLocation(), PatrolGoal) / M2CM < GRD_ProwlArriveM)
				{
					PatrolPauseT = FMath::FRandRange(GRD_ProwlPauseMinSec, GRD_ProwlPauseMaxSec);
					// 🔴 v49 §3（Ric 指定）: 徘徊 = **狩場（巣）の周回**。目的地は巣から 20〜40m の
					//   環帯（旧 = 管轄 90m の 0.35〜0.90 帯 → 獲物の湧く狩場を常に巡る = 留守を作らない）。
					//   1/4 は巣そのものへ戻る（従来どおり）。
					float A = FMath::FRandRange(0.f, 2.f * PI);
					// v49 §3b: 統合後は 120° セクター分担（ゆっくり回る = 壁ではなく網）
					if (NestPhaseIdx >= 0)
					{
						const float SectorC = FMath::DegreesToRadians(
							NestPhaseIdx * V49::MergedSectorDeg
							+ 360.f * GetWorld()->GetTimeSeconds() / V49::MergedOrbitSec);
						A = SectorC + FMath::FRandRange(-PI / 3.f, PI / 3.f);
					}
					const float R = (FMath::FRand() < GRD_ProwlNestChance)
						? 0.f : FMath::FRandRange(V49::NestOrbitMinRM, V49::NestOrbitMaxRM);
					PatrolGoal = PatrolCenter + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * R * M2CM;
					PatrolGoal.Z = GetActorLocation().Z;
					UE_LOG(LogTemp, Log,
					       TEXT("[GRD] %s 見回り: 次の目的地 (%.0f,%.0f)m（巣から %.0fm%s）— まず %.1fs 見渡す"),
					       *GetName(), PatrolGoal.X / M2CM, PatrolGoal.Y / M2CM, R,
					       NestPhaseIdx >= 0 ? TEXT("・統合セクター") : TEXT(""), PatrolPauseT);
				}
				else
				{
					MoveTowards(PatrolGoal, WardenPatrolMps * GRD_ProwlMul, Dt);
				}
			}
			// 巡回角は v1 に戻れるよう追従させておく（cvar を 0 にした瞬間の飛びを防ぐ）
			const FVector Dv = GetActorLocation() - PatrolCenter;
			PatrolAngleRad = FMath::Atan2(Dv.Y, Dv.X);
		}
		else if (MyDistNest > PatrolR() + 8.f)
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
			MoveGoal = P;                                                    // 不具合28 要求1
			CmdSpeedMps = WardenPatrolMps * (bTerritorial ? GRD_ProwlMul : 1.f);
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
					SetState(EWardenState::Turn, TEXT("背後感知"));
				}
				// 遠い背後は死角 = 何もしない（巡回を続ける）
			}
			else
			{
				Target = Candidate;
				SetState(EWardenState::Detect, TEXT("前方aggro: 巡回中に管轄内で捕捉"));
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
			SetState(EWardenState::Patrol, TEXT("TURN中止: 対象消失"));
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
			SetState(EWardenState::Detect, TEXT("振り返り完了"));
		}
		break;
	}
	case EWardenState::Sortie:
	{
		// ---- v31 タスク2: 外周走行線の巡回（docs/27 C-2「Guardian の遠征」）--------------
		// 中立地帯に「いつ来るか分からない」圧を作る。管轄は空く = 略奪のチャンス（リスクの反転）。
		AXGearF1GameMode* F1G = AXGearF1GameMode::Get(GetWorld());
		if (!F1G || !F1G->SortieAllowed())
		{
			UE_LOG(LogTemp, Warning, TEXT("[GRD] %s 遊撃 中断 → 帰還（収束/終了）"), *GetName());
			SetState(EWardenState::Patrol, TEXT("遊撃中断: 収束の管轄拡大が開始"));
			break;
		}
		const FVector2D Here(GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM);
		if (SortiePhase == 0)
		{
			// 走路の最寄り点へ向かう（到着したら巡回へ）
			const FVector2D P2 = XGLoopPointM(SortieS);
			MoveTowards(FVector(P2.X * M2CM, P2.Y * M2CM, GetActorLocation().Z), GRD_SortieMps, Dt);
			if (FVector2D::Distance(Here, P2) < 8.f)
			{
				SortiePhase = 1;
				UE_LOG(LogTemp, Log, TEXT("[GRD] %s 遊撃 走路到達 → 巡回 %.0fs"), *GetName(), SortieDur);
			}
		}
		else
		{
			SortieT += Dt;
			SortieS += SortieDir * GRD_SortieMps * Dt;
			// 少し先の点を追う = 角丸で滑らかに曲がる（MoveTowards が旋回レート/加減速を持つ）
			const FVector2D P2 = XGLoopPointM(SortieS + SortieDir * 6.f);
			MoveTowards(FVector(P2.X * M2CM, P2.Y * M2CM, GetActorLocation().Z), GRD_SortieMps, Dt);
			if (SortieT >= SortieDur)
			{
				UE_LOG(LogTemp, Warning, TEXT("[GRD] %s 遊撃 帰還（巡回 %.0fs 完了 → 巣へ）"),
				       *GetName(), SortieT);
				SetState(EWardenState::Patrol, TEXT("遊撃終了: 帰還"));
				break;
			}
		}
		// 遊撃中の執行圧: **失速者(VULNERABLE)だけ**に気づく。中立での重撃はしない =
		// 死の経路は執行のみ（K-0.1）のまま、失速の危険が中立地帯にも及ぶ（蟲毒 原則1）。
		// v32 §4: **過食（evo3 の暴食者）にも反応**する（docs/32「遊撃中の個体も反応」/ GLUT_SortieR）
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			AXGearPawn* SP = *It;
			if (!SP || SP->IsDying() || SP->IsImmune() || SP->bSessionFrozen)
			{
				continue;
			}
			const float DM = FVector::Dist2D(SP->GetActorLocation(), GetActorLocation()) / M2CM;
			const bool bVul = SP->IsVulnerable() && DM <= GRD_SortieAggroM;
			const bool bGlt = SP->IsGlut() && DM <= GLUT_SortieR;
			if (!bVul && !bGlt)
			{
				continue;
			}
			Target = SP;
			SortieAnchor = GetActorLocation();
			bSortieChase = true;
			SP->NoteSpotted(bVul ? TEXT("遊撃 Guardian の執行圧") : TEXT("遊撃 Guardian が過食に反応"));
			UE_LOG(LogTemp, Warning,
			       TEXT("[GRD] %s 遊撃中に%s %s を発見（%.0fm）→ 追跡（リーシュ %.0fm）"),
			       *GetName(), bVul ? TEXT("失速者") : TEXT("過食"), *SP->GetName(), DM,
			       GRD_SortieChaseM);
			if (bGlt)
			{
				UE_LOG(LogTemp, Warning, TEXT("[GLUT] 遊撃 %s が過食 %s に反応（%.0fm）"),
				       *GetName(), *SP->GetName(), DM);
			}
			SetState(EWardenState::Detect, bVul ? TEXT("遊撃中に失速者を発見")
			                                    : TEXT("遊撃中に過食を発見"));
			break;
		}
		break;
	}
	case EWardenState::Detect:
	{
		AXGearPawn* T = Target.Get();
		if (const TCHAR* LostWhy = TargetLostReason(T))
		{
			SetState(EWardenState::Patrol, LostWhy);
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
			SetState(EWardenState::Chase, TEXT("DETECT完了"));
		}
		break;
	}
	case EWardenState::Chase:
	{
		AXGearPawn* T = Target.Get();
		// 境界 deaggro（対象が管轄外へ）= 釣り出し指標としてカウント（不具合9 F-1 計測）
		// v31: 遊撃チェイスはリーシュを **発見地点（SortieAnchor）** で取る（巣は遠い）
		if (bTerritorial && T)
		{
			const FVector LeashC = bSortieChase ? SortieAnchor : PatrolCenter;
			const float LeashRM = bSortieChase ? GRD_SortieChaseM : JurisdictionR();
			const float TDistNest = FVector::Dist2D(T->GetActorLocation(), LeashC) / M2CM;
			if (TDistNest > LeashRM)
			{
				UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s 境界 deaggro（対象が%s外へ = 釣り出し成立）"),
				       *GetName(), bSortieChase ? TEXT("遊撃リーシュ") : TEXT("管轄"));
				if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
				{
					F1->NotifyBoundaryDeaggro();
				}
				SetState(EWardenState::Patrol, TEXT("境界deaggro: 対象が管轄外へ"));
				break;
			}
		}
		if (const TCHAR* LostWhy = TargetLostReason(T))
		{
			SetState(EWardenState::Patrol, LostWhy);
			break;
		}
		// 🔴 自分自身のリーシュ: 管轄境界を越えてまで追わない（F-1）。遊撃中は anchor 基準
		if (bTerritorial
		    && (bSortieChase
		            ? FVector::Dist2D(GetActorLocation(), SortieAnchor) / M2CM > GRD_SortieChaseM
		            : MyDistNest > JurisdictionR()))
		{
			UE_LOG(LogTemp, Log, TEXT("[WARDEN] %s 境界リーシュ → 帰還"), *GetName());
			SetState(EWardenState::Patrol, TEXT("境界リーシュ: 自分が管轄外"));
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
				SetState(EWardenState::Sweep, TEXT("背後を取られた"));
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
					SetState(EWardenState::Charge, TEXT("中〜遠距離の答え(突進)"));
					break;
				}
				if (TD >= GRD_LeapMinM && TD <= GRD_LeapMaxM)
				{
					MoveCd = GRD_MoveCdSec;
					UE_LOG(LogTemp, Warning, TEXT("[GRD] %s 跳躍: 屈み %.1fs（距離 %.0fm）"),
					       *GetName(), GRD_LeapCrouchSec, TD);
					SetState(EWardenState::Leap, TEXT("中距離の答え(跳躍)"));
					break;
				}
			}
		}
		if (FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM < WardenAttackRangeM)
		{
			PreparePredict(T);   // v9 タスク2: 予測着弾点を確定してから windup へ
			SetState(EWardenState::Attack, TEXT("攻撃間合いに到達"));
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
			// v27 [DASH] 判定（docs/18 §4.1b-5）: 予告 → （ダッシュ）→ 円外/円内 を 1 行で機械判定。
			// 成功率が 0% でも 100% でも不合格（読みが問われる帯に較正する）。
			if (T)
			{
				const float HitDistM = FVector::Dist2D(T->GetActorLocation(), PredictLoc) / M2CM;
				const bool bDashed = T->LastDashStartT >= T->WindupNoticeT
					&& T->LastDashStartT <= GetWorld()->GetTimeSeconds();
				UE_LOG(LogTemp, Warning,
				       TEXT("[DASH] 判定 対象=%s dash=%d 遅延=%.2fs 距離=%.1fm/半径=%.1fm → %s"),
				       *T->GetName(), bDashed ? 1 : 0, T->WindupReactDelay, HitDistM,
				       WardenAttackRangeM, bInRange ? TEXT("被弾") : TEXT("🟢 脱出"));
			}
			if (bInRange && T->IsVulnerable())
			{
				UE_LOG(LogTemp, Warning, TEXT("[WARDEN] %s ATTACK 命中 → 執行"), *GetName());
				T->ExecuteKill(this, TEXT("製品:ガーディアン執行"));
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
					T->ExecuteKill(this, TEXT("製品:ガーディアン執行"));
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
			SetState(EWardenState::Recover, TEXT("叩きつけ完了"));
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
			SetState(EWardenState::Patrol, TEXT("隙明け"));
		}
		break;
	}
	// ---- v10 捕食機動（docs/24 §2〜3 / bTerritorial のみ到達） ------------------------
	case EWardenState::Gaze:
	{
		AXGearPawn* T = Target.Get();
		if (const TCHAR* LostWhy = TargetLostReason(T))
		{
			SetState(EWardenState::Patrol, LostWhy);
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
			SetState(EWardenState::Chase, TEXT("凝視完了"));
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
			SetState(EWardenState::Recover, TEXT("跳躍の着地"));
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
			SetState(EWardenState::Recover, TEXT("突進の完走"));
			break;
		}
		if (ChargeDistM >= GRD_ChargeLenM
		    || FVector::Dist2D(GetActorLocation(), PatrolCenter) / M2CM > JurisdictionR())
		{
			UE_LOG(LogTemp, Log, TEXT("[GRD] %s 突進 走り抜け（%.0fm）→ 隙"), *GetName(), ChargeDistM);
			SetState(EWardenState::Recover, TEXT("突進の命中"));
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
		SetState(EWardenState::Recover, TEXT("薙ぎ完了"));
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
	// v27 docs/18 §4.1b: 予告の発生を対象へ届ける（[DASH] 計測 + 較正リグの入力）。
	// 実経路（Attack 突入）とリグ（DebugForceAttack）の両方がここを通る = 単一の関所。
	if (T)
	{
		T->NotifyGuardianWindup(PredictLoc, WardenAttackRangeM, WardenWindupSec);
	}
}

void AXGearWarden::DebugForceAttack(AXGearPawn* T)
{
	if (!T)
	{
		return;
	}
	Target = T;
	PreparePredict(T);
	SetState(EWardenState::Attack, TEXT("デバッグ強制発火"));
	UE_LOG(LogTemp, Warning, TEXT("[SHOT] %s DebugForceAttack → ATTACK（windup %.1fs から一連の演出を発火）"),
	       *GetName(), WardenWindupSec);
}
