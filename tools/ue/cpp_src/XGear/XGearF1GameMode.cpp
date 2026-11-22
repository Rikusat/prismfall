#include "XGearF1GameMode.h"
#include "XGearGTProbe.h"
#include "PhysicsEngine/BodySetup.h"   // C-2P: 出撃点の確かめ（重い形か）

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "XGearBotBrain.h"
#include "XGearLook.h"   // 🔴 v201: 質感（光源の類ごとの SpecularScale・切り分けリグ）
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearPerf.h"   // v53: XGearV53()
#include "XGearShell.h"   // v54 §1: フロントエンドの状態機械
#include "XGearRelic.h"   // 🔴 v198 §1: RELIC
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "XGearData.h"
#include "XGearVisualProbe.h"   // 🔴 v135 §3.2 三検査
#include "ProceduralMeshComponent.h"   // 🔴 v135 §3.2 裂け目    // 🔴 v124 docs/56 §4: 検査が読む値は文から取らない
#include "XGearVfx.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/SkyLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"   // v42.1 F-1: 太陽 halo（Mie 散乱）+ ASkyAtmosphere/USkyAtmosphereComponent 同梱
#include "Engine/PointLight.h"   // v29 執行閃光
#include "Materials/MaterialInstanceConstant.h"   // v29 開扉: 実 MI からテクスチャを読む
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/PointLight.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Engine/Texture.h"
#include "Engine/StaticMeshActor.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"                 // v39 §0b [FEAT] 監査: 球体メッシュ名の判定
#include "Components/StaticMeshComponent.h"    // v39 §0b [FEAT] 監査: 世界サイズの走査
#include "Materials/MaterialInterface.h"
#include "XGearMine.h"
#include "XGearOrb.h"
#include "XGearParasite.h"
#include "XGearCaptureNet.h"
#include "XGearMob.h"
#include "XGearPhoenix.h"
#include "XGearFunnel.h"
#include "XGearNetFunnel.h"
#include "XGearItemPickup.h"   // v44 §6: 加速・ネットの拾得アイテム
#include "XGearPickup.h"       // v45.1: クリスタル撤去の機械証明（t=10 ゲート + 球 census）
#include "Components/SpotLightComponent.h"   // v47 §2: 前照灯実在ゲート
#include "Components/DecalComponent.h"       // v62-8 §1: デカール census（貼る表現の全数列挙）
#include "Camera/PlayerCameraManager.h"      // v62-8 §3: [READ] の角半径計算（FOV）
#include "Kismet/GameplayStatics.h"   // 🔴 v164 §3: 画素リグで時間を止める
#include "XGearSemtex.h"
#include "XGearMashProj.h"    // v48 §4: マッシュリグ
#include "XGearCaptureDrone.h"
#include "XGearKillstreak.h"   // v63 §1
#include "UnrealClient.h"   // v62-16 ■4: FScreenshotRequest   // v49 §6: ポッド帳簿リグ（BurstBalloon / IsBalloonLive）
#include "XGearKingLid.h"       // v55 §1: 立体 3 層の王の蓋（docs/54）
#include "XGearKing.h"
#include "XGearCrownbearer.h"   // v73 docs/62 §3          // 🔴 v62 §4: ラスボス「王の降臨」（docs/58 §4）
#include "XGearLunaMater.h"     // v57 §3: ルナ・マータ（docs/57）
#include "XGearShotProj.h"    // v59 §1: 弾体スロットの正体検査
#include "XGearMovementComponent.h"   // v49 §2b.2: 脱出リグの初速付与
#include "XGearTendril.h"
#include "XGearTurfBall.h"                     // v39 §0b [FEAT] 監査: 既知大型クラスの除外
#include "XGearWarden.h"
#include "XGearGearSelectWidget.h"             // 🔴 v42.1 F-2: UI 実在検査（機体選択 UMG）
#include "UObject/UObjectIterator.h"           // 🔴 v42.1 F-2: TObjectIterator で widget 実在を走査
#include "Misc/App.h"                          // 🔴 v42.1 F-2: FApp::CanEverRender()（nullrhi 判定）
#include "Components/LightComponent.h"         // 🔴 v42.2 緊急診断: ブルーム源（強い光）を強度で数える census

using namespace XGearTuning;

// 不具合14 の検証治具: >0 = セッション t 秒で「プレイヤーを管轄 Guardian の懐へホールド →
// DebugForceAttack」を1回発火。windup→叩きつけ→執行（B-3）を決定論的にフレームへ収め、
// xgear.ShotSec のスクリーンショットで CC が演出の視認性を実見する。実プレイでは使わない。
// v27 §4.1b-5: 一定間隔で最寄り Guardian に強制攻撃（HoldAt なし = **脱出可能な**予告を量産して較正）
static float GXGearForceAttackLoop = 0.f;
static FAutoConsoleVariableRef CVarXGearForceAttackLoop(
	TEXT("xgear.ForceAttackLoop"), GXGearForceAttackLoop,
	TEXT("v27 較正リグ: この秒間隔で最寄り Guardian が player に強制攻撃（0=無効）"), ECVF_Cheat);
static float GXGearForceAttackSec = 0.f;
static FAutoConsoleVariableRef CVarXGearForceAttackSec(
	TEXT("xgear.ForceAttackSec"), GXGearForceAttackSec,
	TEXT(">0 = at session t, hold player near a territorial guardian and force its attack (lookdev rig)"));

// lookdev 汎用ホールド: "実秒;x_m;y_m;yaw_deg;hold秒" — 指定地点へテレポートして向きを固定
//（RING_ARCH 等の配置検品を無人スクショで行うための治具。実プレイでは使わない）
// v12: 照明の実機ノブ（Ric が「明るすぎる/暗すぎる」を数値で言えるように）
//   🔴 追加裁定（2026-08-17）で太陽の向きを是正した。以後の明るさ調整はこの 3 ノブで行う。
static float GXGearSunPitch = -999.f;
static FAutoConsoleVariableRef CVarXGearSunPitch(
	TEXT("xgear.SunPitch"), GXGearSunPitch,
	TEXT("v12 太陽の俯角[deg]（負 = 上から差す。-999 = レベル既定のまま）"), ECVF_Default);
static float GXGearSunLux = -1.f;
static FAutoConsoleVariableRef CVarXGearSunLux(
	TEXT("xgear.SunLux"), GXGearSunLux,
	TEXT("v12 太陽の強度（負 = レベル既定のまま / 0 = 消灯）"), ECVF_Default);
// 🔴 v42 §0: 太陽 disc の角直径[deg]。球体問題の同定 = クリーム球体は SkyAtmosphere の太陽 disc。
//   これを小さくすると「大きな球」に見えなくなる（光量/向き/色は不変 = 外科的な見え方の是正）。
//   既定 -1 = レベル既定のまま（空を勝手に変えない）。before/after は 0.5 等で比較 → Ric 裁定。
static float GXGearSunDiscDeg = -1.f;
static FAutoConsoleVariableRef CVarXGearSunDiscDeg(
	TEXT("xgear.SunDiscDeg"), GXGearSunDiscDeg,
	TEXT("v42 §0 太陽 disc の角直径[deg]（負 = 既定のまま / 例 0.5 → 小さな太陽・球体に見えない）"), ECVF_Default);
// 🔴 v42.1 F-1 裁定: 太陽 halo（SkyAtmosphere の Mie 散乱 = 地平線の巨大な明るい球）を弱める。
//   「暗いステージ×発光体が主役」の基調と巨大な明るい球は矛盾する → 太陽は「光の方向」としてのみ存在させる。
//   Mie 散乱スケールを SunHaloK 倍にする。**既定 0.25 = 弱め（製品）**。A/B は 1.0（従来）/0.5/0.25/0.1 で振れる。
static float GXGearSunHaloK = 0.25f;
static FAutoConsoleVariableRef CVarXGearSunHaloK(
	TEXT("xgear.SunHaloK"), GXGearSunHaloK,
	TEXT("v42.1 F-1: 太陽 halo（Mie 散乱）の倍率（1.0=従来の巨大 halo / 0.25=既定・弱め / 0.1=ほぼ光の方向のみ）"),
	ECVF_Default);
// 🔴 v62-12 §1: ライティングの時間経過（既定 1 / 0 = v62-11 の固定の暗さ = 陰性対照）
// 🔴 v123 / docs/66 §3: 確認部屋の**時刻スクラブ**。
//   部屋のライティングを「試合の時刻 T の状態」そのものにする。
//   既定 0 = **幕 1 の暗さ**（docs/66 §3「明るい部屋で作らない」）。
//   120 / 300 などを入れると**漸増を再現**できる（§3 の「漸増も再現できること」）。
//   🔴 これは**同じランプ計算に同じ T を入れる**だけなので、
//      「部屋用の明るさ」という別系統を作らない（別系統 = 見えが試合と乖離する源）。
// 🔴 v124 / docs/66 §5.2: 確認部屋で**自機の機体を差し替える**。
//   走行の違和感は「乗ってみないと分からない」ので、9 機を同じ場所で順に走らせる。
//   空文字 = 差し替えない（既定 = 選択どおり）。
static FString GXGearPracGear;
static FAutoConsoleVariableRef CVarXGearPracGear(
	TEXT("xgear.PracGear"), GXGearPracGear,
	TEXT("v124/docs66 §5.2: 確認部屋の自機の機体キー（GEAR_08 / GM_EVO_01 等・空=差し替えない）"),
	ECVF_Cheat);

// 🔴 走行の記録。推測で直さないために、**何が起きているか**を数字で残す。
//   記録するもの = 速度 / 旋回角速度 / **進行方向と機首の差（これが「前が読めない」の正体の候補）**
//   / 接地高さ / 旋回時の傾き。docs/66 §5.2 の容疑 3 つを**すべて同じ行で**測る。
static float GXGearGaitLog = 0.f;
static FAutoConsoleVariableRef CVarXGearGaitLog(
	TEXT("xgear.GaitLog"), GXGearGaitLog,
	TEXT("v124/docs66 §5.2: 走行の記録を出す間隔[s]（0=出さない）"), ECVF_Cheat);

// 🔴 v126 §1: 確認部屋の無敵を切るレバー（既定 1 = 無敵）。
//   v123 で「Guardian に執行されて検証が中断する」ため入れたが、
//   **測定の前提になってしまった**（全標本が無敵中）ので、切って比べられるようにする。
//   ⚪ 実装を読むと無敵は HUD の文字だけで、機体は隠れない
//     （隠れるのは**執行の演出**中）。それを画で確かめるためのレバーでもある。
// 🔴 v131 / docs/67 §2.3 の検証リグ: **6 種を順に喰らわせる**。
//   種別ごとに「喰らった直後は揺れる / 喰らっていない間は揺れない」を
//   1 本のランで両方観測できるようにする（= 種別ごとの陰性対照）。
static float GXGearImpactTest = 0.f;
static FAutoConsoleVariableRef CVarXGearImpactTest(
	TEXT("xgear.ImpactTest"), GXGearImpactTest,
	TEXT("v131/docs67 §2: 被弾の揺れ 6 種を 2.5s 間隔で順に起こす（開始時刻[s]・0=無効）"),
	ECVF_Cheat);

static int32 GXGearPracImmune = 1;
static FAutoConsoleVariableRef CVarXGearPracImmune(
	TEXT("xgear.PracImmune"), GXGearPracImmune,
	TEXT("v126: 確認部屋で自機を無敵にするか（1=既定 / 0=切る）"), ECVF_Cheat);

// 🔴 v135 §2 の陰性対照: 亜空間の**意匠だけ**を切る（湧きは残す = 別物を測らない）
// 🔴 v138 §1 の切り分け: 裂け目を**不透明・片面・頂点色を使わない既知良好な材**で描く。
//   目的 = 「形が壊れている」のか「材の重なりが壊れている」のかを**1 枚で二分する**。
//   🔴 容疑を 1 つ選んで直すと 4 度目の当て推量になる（v135 向き / v136 材 / v137 ゆらぎ）。
//     代わりに**変数を 1 つだけ変えて**測る。
static int32 GXGearRiftMeshOnly = 0;
static FAutoConsoleVariableRef CVarXGearRiftMeshOnly(
	TEXT("xgear.RiftMeshOnly"), GXGearRiftMeshOnly,
	TEXT("v138: 裂け目のメッシュだけ隠す（光は残す）= 白い形の正体の切り分け"), ECVF_Cheat);

// ══════ 🔴 v154 §1: **口を既定で見せる**（16 版ぶり）══════
//   v151 で測った結果 = 本来の材（M_XG_VertexEmissive）は **0 画素**、
//   既知良好な材では **10.6%**。幾何・框・場所はすべて正しい。
//   → 🔴 **既知良好な材を既定にして、まず「形」を見てもらう。**
//   ⚠ これは**診断用の材**（WorldGridMaterial）であり、**質感は未実装**。
//      判定していただきたいのは **輪郭・大きさ・位置** のみ。
//      本来の材が 0 画素である件は別途（v154 §2 の census 参照）。
static int32 GXGearRiftDiag = 1;
static FAutoConsoleVariableRef CVarXGearRiftDiag(
	TEXT("xgear.RiftDiag"), GXGearRiftDiag,
	TEXT("v138: 裂け目を既知良好な不透明材で描く（1=切り分け / 0=製品）"), ECVF_Cheat);

// 🔴 v140 §0 裁定（Ric）: **亜空間のビジュアルを既定 off にする。機構は残す。**
//   v135〜v139 の 5 版で「何が写っているか」すら名指しできず、その間に
//   確認部屋 6 件と v131/v132 の実走判定が溜まり続けた（= 滞留の原因になった）。
//   🔴 止めるのは**見えだけ**。湧き・経済の逆転・性能は**一切触っていない**
//      （機構が動いていることは v134 で実測済み: 186 発で HP 変化 0・下位 +689）。
//   再開条件 = 実走の滞留が解け、Ric が「穴が見たい」と言ったとき。
//   ⚪ `xgear.RiftLook 1` で**いつでも戻せる**（消していない = 撤去ではなく既定の変更）。
// 🔴 v154 §1: 口を既定で出す（v140 §0 で off にしたものを戻す）。
//   止めた理由（見えが決まらず実走が滞留する）は、形を見てもらう段階に入ったので解消。
static int32 GXGearRiftLook = 1;
static FAutoConsoleVariableRef CVarXGearRiftLook(
	TEXT("xgear.RiftLook"), GXGearRiftLook,
	TEXT("v140 §0: 亜空間の意匠（0=既定 off〔機構は動く〕 / 1=見えを出す）"), ECVF_Cheat);

// 🔴 v142 §3 / C-58: **破片の名指し**（亜空間を使わない）。
//   v140 で「全メッシュを切ると破片は消える = 物体である」ところまでは二分できたが、
//   どの物体かは絞れていなかった。
//   🔴 切り分けの設計 = **亜空間を使わず**、同じ強さの光を**1 体だけ**に当てる。
//     1 = PE 1 体 / 2 = ダミー機体 1 体（1 変数ずつ・2 ラン）。
//   これで同時に「破片は亜空間に固有か」も決まる:
//     固有でなければ、**亜空間とは無関係な既存欠陥**（球体禁止法の一族）として起票する。
// 🔴 v142 §3: 画面に**大きく写っている描画物**を全列挙する（クラスを限定しない）。
//   v139 の列挙はクラス決め打ちで、破片が語彙に無く空振りした（§5.16）。
// 🔴 v143 §2 / docs/69 §1: 亜空間の SENTRY 比率（CFG）
static int32 GXGearRiftSentryPct = -1;   // -1 = 既定（V143::RiftSentryPct）
static FAutoConsoleVariableRef CVarXGearRiftSentryPct(
	TEXT("xgear.RiftSentryPct"), GXGearRiftSentryPct,
	TEXT("v143 §2: 亜空間の湧きのうち SENTRY の割合[%]（-1=既定 80）"), ECVF_Cheat);

int32 XGearKingOrbsEnabled();
// 🔴 v143 §3 / docs/69 §3: ぼんぼり（= 王の宝珠）を出すか。0 = 出さない（既定）
static int32 GXGearKingOrbs = 0;
static FAutoConsoleVariableRef CVarXGearKingOrbs(
	TEXT("xgear.KingOrbs"), GXGearKingOrbs,
	TEXT("v143 §3: 王の宝珠（ぼんぼり）を出すか（0=出さない〔既定〕/ 1=復帰）"), ECVF_Cheat);
int32 XGearKingOrbsEnabled() { return GXGearKingOrbs; }

static int32 GXGearFrameCensus = 0;
static FAutoConsoleVariableRef CVarXGearFrameCensus(
	TEXT("xgear.FrameCensus"), GXGearFrameCensus,
	TEXT("v142 §3: 画面占有の大きい描画物を全列挙（N=実時刻 N 秒で 1 回）"), ECVF_Cheat);

static int32 GXGearPracLightTest = 0;
static FAutoConsoleVariableRef CVarXGearPracLightTest(
	TEXT("xgear.PracLightTest"), GXGearPracLightTest,
	TEXT("v142 §3: 確認部屋で強い光を 1 体に当てる（0=off / 1=PE / 2=ダミー機体）"),
	ECVF_Cheat);

static float GXGearPracticeT = 0.f;
static FAutoConsoleVariableRef CVarXGearPracticeT(
	TEXT("xgear.PracticeT"), GXGearPracticeT,
	TEXT("v123/docs66 §3: 確認部屋のライティング時刻[s]（0=幕1の暗さ / 120,300 で漸増を再現）"));
// ログで「いまどの時刻の明るさか」を出すための読み取り口
float XGearPracticeLightT() { return GXGearPracticeT; }   // 🔴 v181: INSPECT も読む（真実源は 1 つ）

static int32 GXGearRampShadowLog = 0;
static int32 GXGearLightRamp = 1;
static FAutoConsoleVariableRef CVarXGearLightRamp(
	TEXT("xgear.LightRamp"), GXGearLightRamp,
	TEXT("v62-12 §1: 1=幕の進行で明るさを v62-7 帯へ漸増（既定）/ 0=v62-11 の固定の暗さ"),
	ECVF_Default);

// 🔴 v64b（[Q]64a-1 = Ric 承認・条件付き）: **形が在るかの検証専用**の一時的な明るさ。
//   用途 = 羽ばたきが成立しているか / 歩容が gallop か / 意匠が破綻していないか。
//   🔴 **禁止**: 「暗い場で読めるか」の判定に使わない（可読性は必ず通常の明るさで判定する
//      = docs/56 §1g・§1k）。既定 0 で**ゲームの見えは一切変えない**（版間ゲートで確認）。
static int32 GXGearLookBright = 0;
static FAutoConsoleVariableRef CVarXGearLookBright(
	TEXT("xgear.LookBright"), GXGearLookBright,
	TEXT("v64b 検証専用: 1 で空光を一時的に上げ**形**を撮れるようにする（既定 0）。"
	     "🔴 可読性の判定には使わない"),
	ECVF_Cheat);

static float GXGearSkyLight = -1.f;
static FAutoConsoleVariableRef CVarXGearSkyLight(
	TEXT("xgear.SkyLight"), GXGearSkyLight,
	TEXT("v12 スカイライト強度（負 = レベル既定のまま / 0 = 環境光なし）"), ECVF_Default);
static float GXGearExposureEV = -999.f;
static FAutoConsoleVariableRef CVarXGearExposureEV(
	TEXT("xgear.ExposureEV"), GXGearExposureEV,
	TEXT("v12 手動露出の EV バイアス（-999 = レベル既定のまま。小さい = 暗い）"), ECVF_Default);

// v11.2: ボリュメトリックフォグ濃度の実機ノブ（光条の見え方 = 闇の深さと対）
static float GXGearVolFog = -1.f;
static FAutoConsoleVariableRef CVarXGearVolFog(
	TEXT("xgear.VolFog"), GXGearVolFog,
	TEXT("v11.2 ボリュメトリックフォグの extinction scale（負 = レベル既定のまま / 0 = 光条なし）"),
	ECVF_Default);

// v11.2: 走行モーション（run）の再生証明用。自機を Guardian の**正面 45m** に置いて固定する。
// 前方は即 aggro なので Guardian が **10m/s で正面から走って寄ってくる = 画面内に居続ける**。
// v13: 寄生の**移転**を決定論的に起こす治具（付着 → 接触 → 移転 の連鎖を無人で証明する）
static float GXGearUpsetTest = 0.f;
static FAutoConsoleVariableRef CVarXGearUpsetTest(
	TEXT("xgear.UpsetTest"), GXGearUpsetTest,
	TEXT("v14 下剋上リグ: この秒数で最寄りの徘徊機体に大量スコアを与え、自機を隣接させて衝突させる"),
	ECVF_Default);
static float GXGearBlackoutTest = 0.f;
static FAutoConsoleVariableRef CVarXGearBlackoutTest(
	TEXT("xgear.BlackoutTest"), GXGearBlackoutTest,
	TEXT("v14 停電リグ: この秒数で停電を即時発火する（8 分待たずに検証するため / 0 = 無効）"),
	ECVF_Default);
static float GXGearParaTest = 0.f;
static FAutoConsoleVariableRef CVarXGearParaTest(
	TEXT("xgear.ParaTest"), GXGearParaTest,
	TEXT("v13 寄生移転リグ: この秒数で自機に寄生を付け、最寄りの徘徊機体の直前へ置く（0 = 無効）"),
	ECVF_Default);

static float GXGearChaseTest = 0.f;
static FAutoConsoleVariableRef CVarXGearChaseTest(
	TEXT("xgear.ChaseTest"), GXGearChaseTest,
	TEXT("v11.2 走行検証リグ: この秒数で自機を Guardian の正面 45m へ置いて固定（0 = 無効）"),
	ECVF_Default);

static float GXGearRearTest = 0.f;
static FAutoConsoleVariableRef CVarXGearRearTest(
	TEXT("xgear.RearTest"), GXGearRearTest,
	TEXT("v11.2 背後接近リグ: この秒数で自機を Guardian の**真後ろ 12m**へ置いて固定する"
	     "（背後知覚 → 振り返り → 感知 の順をログで証明する治具。0 = 無効）"),
	ECVF_Default);

// 🔴 v149 §4: 框に入れる器（汎用）
// 🔴 v150 §3: **撮影のあいだ口を開いたまま保持**する。
//   口は 2.2s で開いて閉じる（波のたびに開き直す）ので、
//   撮影時刻が閉じた位相に当たると**何も写らない**。
//   判定のための保持であって、試合の挙動は変えない（既定 0）。
// ══════ 🔴 v153 / [Q]2 承認: **1 体だけ残して他を隠す**（撮影用・既定 off）══════
//   「他を全部隠す」は v140（破片は物体か）・v151（口は材か）で
//   **2 回とも一撃で決着させた器**。常設化する。
//   🔴 **見えは変えない**（材・光・明るさに触れない）。**隠すだけ**。
//   これで初めて ④ シルエットが測れる（手前の破砕片・大型 PE が抜ける）。
// 🔴 v157 §2: **級が光で読めるか**を実測する（実装済みかどうかを測ってから言う）。
//   v47 §5b + v62-16 ■10 で色・強度・半径が級別に入っている「はず」なので、
//   実機の値を級ごとに出す。1 = 1 度だけ出す。
static int32 GXGearClassLightCensus = 0;
static FAutoConsoleVariableRef CVarXGearClassLightCensus(
	TEXT("xgear.ClassLightCensus"), GXGearClassLightCensus,
	TEXT("v157 §2: PE の級別ライト（色/強度/半径）を実機から列挙"), ECVF_Cheat);

static int32 GXGearSoloMob = 0;
static FAutoConsoleVariableRef CVarXGearSoloMob(
	TEXT("xgear.SoloMob"), GXGearSoloMob,
	TEXT("v153: 1 体だけ残して他を隠す（0=off / 1=金色を残す / 2=最大の PE を残す）"),
	ECVF_Cheat);

// ══════ 🔴 v161 §5: 距離×画素のリグ ══════
//   実秒 t にこの値を置くと、口から 50/30/15/5m の 4 距離 ×（口あり/口なし）= 8 枚を撮る。
//   🔴 口なしは対照（§5.27）。同じ姿勢で撮るので、差分が「口の画素」になる。
// 🔴 v164 §3: MARKED の画素リグ（実秒 t に marked あり/なしを連続フレームで 2 枚撮る）
static float GXGearMarkShot = 0.f;
static FAutoConsoleVariableRef CVarXGearMarkShot(
	TEXT("xgear.MarkShot"), GXGearMarkShot,
	TEXT("v164 §3: 実秒 t に MARKED の画素を撮る（あり/なしを連続フレームで）"));

// 🔴 v169 §2: 判定の並びを逆にする（白飛びが色か位置かを 1 変数で割る）
int32 GXGearJudgeReverse = 0;
static FAutoConsoleVariableRef CVarXGearJudgeReverse(
	TEXT("xgear.JudgeReverse"), GXGearJudgeReverse,
	TEXT("v169 §2: 9 機の並び順を逆にする（0=既定 / 1=逆）"), ECVF_Cheat);

static float GXGearRiftPixel = 0.f;
static FAutoConsoleVariableRef CVarXGearRiftPixel(
	TEXT("xgear.RiftPixel"), GXGearRiftPixel,
	TEXT("v161 §5: 実秒 t に距離×画素の実写リグを走らせる（50/30/15/5m ×口あり/なし = 8 枚）"));

// ══════ 🔴 v162 §2 削除（docs/70）: 資産もコードも消さず、参照だけ外す ══════
//   戻すコマンドは docs/70 に記載（王の宝珠を xgear.KingOrbs 1 で戻したのと同じ作法）。
int32 GXGearFieldItems = 0;
static FAutoConsoleVariableRef CVarXGearFieldItems(
	TEXT("xgear.FieldItems"), GXGearFieldItems,
	TEXT("v162 §2a: フィールドアイテム（加速/ネット/マッシュ）。既定 0 = 出さない / 1 = 戻す"));
int32 GXGearExecColumn = 0;
static FAutoConsoleVariableRef CVarXGearExecColumn(
	TEXT("xgear.ExecColumn"), GXGearExecColumn,
	TEXT("v162 §2c: 執行後の光の支柱（§25z 違反の幾何光）。既定 0 = 出さない / 1 = 戻す"));

static int32 GXGearRiftHold = 0;
static FAutoConsoleVariableRef CVarXGearRiftHold(
	TEXT("xgear.RiftHold"), GXGearRiftHold,
	TEXT("v150 §3: 口を開いたまま保持（撮影用 / 0=既定）"), ECVF_Cheat);

static FString GXGearFrameOn;
static FAutoConsoleVariableRef CVarXGearFrameOn(
	TEXT("xgear.FrameOn"), GXGearFrameOn,
	TEXT("v149 §4: 対象を框に入れる（gold / rift / phoenix[;秒]）"), ECVF_Cheat);

static FString GXGearHoldAt;
static FAutoConsoleVariableRef CVarXGearHoldAt(
	TEXT("xgear.HoldAt"), GXGearHoldAt,
	TEXT("lookdev rig: 'realSec;x_m;y_m;yawDeg;holdSec' teleport+face for placement screenshots"));

// v33 リグ: 徘徊機体数の上書き（-1 = CFG F1RoamBotCount。0 = 機体なしの孤立窓 —
// v32 [F]-1 turf 空砲リグ / v33 §5 PE 照射証明が「常に機体が優先で埋まる」ため必要になった）
static int32 GXGearRoamBots = -1;
static FAutoConsoleVariableRef CVarXGearRoamBots(
	TEXT("xgear.RoamBots"), GXGearRoamBots,
	TEXT("リグ: 徘徊機体数の上書き（-1=CFG / 0=孤立窓）"), ECVF_Cheat);
// 🔴 L-C 段 C（Ric 2026-11-15・docs/80 §13.14）: 計測のリグ。機体の上限 27 体（9 人 × 持ち機体 3 体）のときのゲームスレッドを測るため、
//    徘徊機体を名簿の外へ N 体足す（同じ作り = 機体 + bot の頭。機体の鍵は名簿を回して重なる）。既定 0 = 何もしない（製品は 9 機のまま = docs/72）。
//    xgear.GTProbe 1 と一緒に使う。🔴 足した機体は名簿（[ROSTER9]）の検査を ❌ にする = このリグのランはゲートに使わない
static int32 GXGearGTExtraBots = 0;
static FAutoConsoleVariableRef CVarXGearGTExtraBots(
	TEXT("xgear.GTProbeExtraBots"), GXGearGTExtraBots,
	TEXT("計測のリグ: 徘徊機体を名簿の外へ N 体足す（27 体のときのゲームスレッドを測る・既定 0・ゲートに使わない）"), ECVF_Cheat);

// v9.1 検収リグ: >0 = N 回連続で強制執行→リスポーンを繰り返す（不具合18/19 の無人検収。
// [SPAWN] snap ログ ×N と各機体のスクショ（xgear.ShotSec 併用）で 10/10 地上・水平を機械判定）
static int32 GXGearRespawnTest = 0;
static FAutoConsoleVariableRef CVarXGearRespawnTest(
	TEXT("xgear.RespawnTest"), GXGearRespawnTest,
	TEXT(">0 = kill+respawn the player N times (spawn-Z / mesh-tilt acceptance rig)"));

// F-2: スポーンリング半径（m）。F-1=90（中立リング）/ F-2 サーキット=リング道上（ready が設定）
static float GXGearSpawnRingM = 90.f;
static FAutoConsoleVariableRef CVarXGearSpawnRingM(
	TEXT("xgear.SpawnRingM"), GXGearSpawnRingM,
	TEXT("spawn ring radius in meters (F-1 neutral ring 90 / F-2 circuit road radius)"));

extern int32 GXGearNaNResetCount;
extern int32 GXGearHndBurstCount;
extern int32 GXGearHndDashCount;
extern int32 GXGearHndBounceCount;
extern float GXGearHndGrindSec;

AXGearF1GameMode* AXGearF1GameMode::Get(UWorld* World)
{
	return World ? Cast<AXGearF1GameMode>(World->GetAuthGameMode()) : nullptr;
}

// 🔴 v17 検収リグ: 機体を固定する（-1 = 従来どおり spawn ごとに巡回）。
//    見た目の版間比較（xgear_visual_regress.py）は主要光源が同じでないと成立しない。
int32 GXGearPinGearKey = -1;
static FAutoConsoleVariableRef CVarXGearPinGearKey(
	TEXT("xgear.PinGearKey"), GXGearPinGearKey,
	TEXT("rig only: >=0 pins the player gear to Roster[n] (visual regression needs a fixed light source), -1 = rotate"));

// v18 タスク4: 扉 案D の技術検証リグ（>0 の秒に 1 度だけプロキシ 2 枚を出す）
// v18 検証リグ: 王を早く始める / 触手を濃くする（**実プレイの既定は不変**）。
//    8 分待たずに検証でき、通路保証 8m を**限界まで追い込める**ようにするため。
// 🔴 v62 §4: ラスボス「王の降臨」。KingBoss 1 = 5:00 にラストゴールドを置換し王が降臨（既定）/
//   0 = 旧ラストゴールドのまま。KingBossNow >0 = テスト用にこの秒で降臨（実描画の再現）。
static int32 GXGearKingBoss = 1;
static FAutoConsoleVariableRef CVarXGearKingBoss(
	TEXT("xgear.KingBoss"), GXGearKingBoss,
	TEXT("v62 §4: 1=5:00 に王が降臨（ラストゴールド置換・既定）/ 0=旧ラストゴールド"), ECVF_Default);
// 🔴 v73 docs/62 §3: 中ボスの前倒し（検証用。0 = 2:00 の本番時刻）
static float GXGearCrownNow = 0.f;
static FAutoConsoleVariableRef CVarXGearCrownNow(
	TEXT("xgear.CrownNow"), GXGearCrownNow,
	TEXT("v73 docs/62 §3: この秒に冠持ちを出す（0=2:00）"), ECVF_Cheat);

static float GXGearKingBossNow = 0.f;
static FAutoConsoleVariableRef CVarXGearKingBossNow(
	TEXT("xgear.KingBossNow"), GXGearKingBossNow,
	TEXT("v62 §4 テスト: この秒に王を降臨させる（0 = 設計値 300s）。実描画の再現用"), ECVF_Cheat);
// 🔴 v62-5 §1 検証リグ（四度目の空振り是正）: 治世中、bot を毎 tick **外向きへ強制ダッシュ**させ、
//   封鎖が高速移動でも通過不可かを能動的に実測する（無人ランで「誰も試さないから 0」を作らない）。
static int32 GXGearRingBreakTest = 0;
static FAutoConsoleVariableRef CVarXGearRingBreakTest(
	TEXT("xgear.RingBreakTest"), GXGearRingBreakTest,
	TEXT("v62-5 §1: 1=治世中に bot を外向きへ強制突撃（封鎖の能動検証）"), ECVF_Cheat);
// 🔴 v62-7（Ric 裁定）: §3 外縁封鎖の**全撤廃**（リング/縮小/カーテン/外側RPM減衰/物理封鎖/視線外側優先）。
//   王+宝珠+金XL が中央誘因として機能し、機体は強制なしで王の周りに集まる → 強制封鎖は不要だった。
//   既定 0 = 撤廃（退役）。1 = 旧 §3 を復活（ロールバック用・台帳保持）。コード/資産は削除しない。
static int32 GXGearRingClosure = 0;
static FAutoConsoleVariableRef CVarXGearRingClosure(
	TEXT("xgear.RingClosure"), GXGearRingClosure,
	TEXT("v62-7: 0=§3 外縁封鎖を撤廃（既定・王の中央誘因で足りる）/ 1=旧 §3 復活（ロールバック）"),
	ECVF_Default);
XGEAR5_API int32 XGearRingClosureOn() { return GXGearRingClosure; }
extern float GXGearKingGazeCam;   // v62-8 §5: 注視カメラの保持秒（XGearPawn.cpp が所有）
XGEAR5_API void XGearBotItemSummary();   // v62-8 §6: bot のアイテム使用の総括（BotBrain が所有）
XGEAR5_API float XGearPeDensity();       // v62-8 §6: PE 密度の実効値（XGearMob.cpp が所有・clamp 済み）
// 🔴 v62-8 §1 至近リグ（docs/13 §20.6 の義務）: この秒に「最も近い大 PE の 4m 手前」へ移して静止。
static float GXGearPeNearTest = 0.f;
static FAutoConsoleVariableRef CVarXGearPeNearTest(
	TEXT("xgear.PeNearTest"), GXGearPeNearTest,
	TEXT("v62-8 §1: この秒に最大の大 PE の 4m 手前で静止（至近 glow_check のリグ / 0=無効）"),
	ECVF_Cheat);
// 🔴 v62-8 §3（Ric 裁定「蛍光色の壁を削除」）: 弦封鎖壁の退役トグル。既定 0 = 撤廃。
//   v62-7 の外縁封鎖撤廃と同じ系譜（強制封鎖の家具を畳む）。1 = 旧挙動（弦が閉じる）。
static int32 GXGearChordWall = 0;
static FAutoConsoleVariableRef CVarXGearChordWall(
	TEXT("xgear.ChordWall"), GXGearChordWall,
	TEXT("v62-8 §3: 0=弦封鎖壁（蛍光ピンクの板）を撤廃（既定）/ 1=旧挙動へロールバック"),
	ECVF_Default);
static float GXGearKingTestSec = 0.f;   // >0 = この秒から王を始める（触手/視線）
static float GXGearKingDensity = 1.f;   // 触手の目標本数の倍率
static FAutoConsoleVariableRef CVarXGearKingTestSec(
	TEXT("xgear.KingTestSec"), GXGearKingTestSec,
	TEXT("rig only: start the King at this session second (0 = design value)"));
static FAutoConsoleVariableRef CVarXGearKingDensity(
	TEXT("xgear.KingDensity"), GXGearKingDensity,
	TEXT("rig only: multiply the tendril target count (stress the 8m lane guarantee)"));

// v25: 注視の yaw 補正。受領テクスチャは**単一の虹彩ではなく眼が多数散る**意匠と判明したため
//    正面の概念が無い（掃引 0/180 で見え方が変わらないことを実測）。既定 0 = 補正なし。
static float GXGearEyeYawFix = 0.f;
static FAutoConsoleVariableRef CVarXGearEyeYawFix(
	TEXT("xgear.EyeYawFix"), GXGearEyeYawFix,
	TEXT("目の注視 yaw 補正（度）。受領アセットの虹彩軸に合わせる。既定 180"));

// v25: 目の灯の強さ倍率（露出で虹彩が飛んでいないかの切り分け用）。既定 1.0
static float GXGearEyeLitMul = 1.f;
static FAutoConsoleVariableRef CVarXGearEyeLitMul(
	TEXT("xgear.EyeLitMul"), GXGearEyeLitMul,
	TEXT("目の灯の倍率（1.0 = 設計値）。虹彩が白飛びしていないかの切り分け"));

// ---- v30 不具合32: 重い要素の個別 OFF（二分探索の計測スイッチ + Ric 応急用 / F2 コンソール）----
// 🔴 全て既定 ON（1）= 出荷の見た目は不変。0 は「切り分け」と「修正版が出るまでの応急」の両用。
static int32 GXGearExecFlash = 1;
static FAutoConsoleVariableRef CVarXGearExecFlash(
	TEXT("xgear.ExecFlash"), GXGearExecFlash,
	TEXT("v30: 1=執行の閃光+白柱（既定）/ 0=OFF（応急。オーブのドロップ・スコアは不変）"));
static int32 GXGearKingGateFx = 1;
static FAutoConsoleVariableRef CVarXGearKingGateFx(
	TEXT("xgear.KingGateFx"), GXGearKingGateFx,
	TEXT("v30: 1=天の扉+目+灯（既定）/ 0=OFF（未出現なら出さない・出現済みは隠す。1 に戻せば再表示）"));
static int32 GXGearKingPillars = 1;
static FAutoConsoleVariableRef CVarXGearKingPillars(
	TEXT("xgear.KingPillars"), GXGearKingPillars,
	TEXT("v30: 1=王の柱（既定）/ 0=新規生成を停止（既存は寿命 <=12s で退去）"));
static int32 GXGearKingPulse = 1;
static FAutoConsoleVariableRef CVarXGearKingPulse(
	TEXT("xgear.KingPulse"), GXGearKingPulse,
	TEXT("v30: 1=管轄光の脈動+半径拡大（既定）/ 0=OFF（基準の強度・半径 24m へ戻す）"));

static float GXGearGateTest = 0.f;
static FAutoConsoleVariableRef CVarXGearGateTest(
	TEXT("xgear.GateTest"), GXGearGateTest,
	TEXT("rig only: spawn the two masked-half proxies at this session second (0 = off)"));

// ================= v31 展開の高速化と退屈の殺害（docs/26 §10）=========================
// 🔴 v50.3 §2: 巣の PE 分散（1=拡大+最小間隔〔既定〕/ 0=v49 分布 = before 統計の対照群）
static int32 GXGearNestSpread = 1;
static FAutoConsoleVariableRef CVarXGearNestSpread(
	TEXT("xgear.NestSpread"), GXGearNestSpread,
	TEXT("v50.3: 1=巣内湧き半径 60/95m + PE 最小間隔 7m（既定）/ 0=v49 分布（対照群）"), ECVF_Cheat);

// 🔴 マスタートグル。0 = v30 の時間割・管轄 70m・事件/遊撃/金PE/群れ反撃 なし（対照群）。
//    無圧時間率の A/B（タスク5）は同一ビルドでこれを切り替えて測る（計器は両群で同じ）。
static int32 GXGearV31 = 1;
static FAutoConsoleVariableRef CVarXGearV31(
	TEXT("xgear.V31"), GXGearV31,
	TEXT("v31: 1=前倒し時間割+事件+遊撃+金PE+群れ反撃（既定）/ 0=v30 挙動（無圧時間率 A/B の対照群）"));
XGEAR5_API bool XGearV31Enabled() { return GXGearV31 != 0; }
// 事件スケジューラだけを切る（時間割は v31 のまま。切り分け用）
static int32 GXGearEvents = 1;
static FAutoConsoleVariableRef CVarXGearEvents(
	TEXT("xgear.Events"), GXGearEvents,
	TEXT("v31: 1=割り込み事件スケジューラ（既定）/ 0=OFF（時間割・遊撃は V31 に従う）"));
// 決定論 seed（スモークの再現性 = [EVENT] 検収の前提）。変えると事件の並びが変わる
static int32 GXGearEventSeed = 20260821;
static FAutoConsoleVariableRef CVarXGearEventSeed(
	TEXT("xgear.EventSeed"), GXGearEventSeed,
	TEXT("v31: 事件スケジューラの決定論 seed（既定 20260821）"));
// v30/v31 の時間割スイッチ（v31 が既定。読み手が値を追える一箇所 = ここ）
// 🔴 v45 §3b 検証リグ: この秒にプレイヤー前方へセムテックス弾体を直接落とす（着地→点滅加速→時限爆発の実測。
//   投擲動詞は bot 保留のため、無人ランでの時限タイミング実測はこのリグが担う）
static float GXGearSmtxFuseTest = 0.f;
static FAutoConsoleVariableRef CVarXGearSmtxFuseTest(
	TEXT("xgear.SmtxFuseTest"), GXGearSmtxFuseTest,
	TEXT("v45 リグ: この秒に弾体を落とし時限(2.0s)を実測（0=無効）"), ECVF_Cheat);
// 🔴 v46 §1c 至近ギャラリー（docs/13 §19「至近ブルームは形を呑む」の常設ゲート）:
//   この秒に発光拾得物 4 種（semtex / item加速 / itemネット / 機雷）をプレイヤー前方 4m の
//   一列（1.6m 間隔 = 1 フレームに全員入る）へ召喚し、自機をその場に固定する。
//   ready --shots の同時刻ショット → tools/xgear_glow_check.py --near が
//   「発光塊が形を呑んでいないか」（塊面積・白飛び率）を機械判定する。
// 🔴 v48 §3（Ric 指示 = 壺の蓋）: 扉と目を**水平・中央上空**へ。高度は実写 A/B（180/240/300m）で較正。
//   機構（開扉・視線・スケジュール）は不変 — 向きと位置だけが変わる（docs/30 改訂）。
// 🔴 v48 §4 検証リグ: この秒に「プレイヤー前方の bot へマッシュ直進弾」を発射（硬直/押出/HP 不変/
//   阻害族 1 本の帳簿を無人実測。bot は G を押さないため製品経路の代行）
static float GXGearMashTest = 0.f;
static FAutoConsoleVariableRef CVarXGearMashTest(
	TEXT("xgear.MashTest"), GXGearMashTest,
	TEXT("v48 リグ: この秒にマッシュ命中を実測（硬直+押出+HP 不変+FLIP 同時 1 本。0=無効）"), ECVF_Cheat);

// 🔴 v55 §1 一括ロールバック（v53 の xgear.V53 と同じ流儀）:
//    0 にすると旧・一枚絵の扉に戻る。**新旧を並べて比べられる**ことが検収の前提。
static int32 GXGearLidV55 = 1;
static FAutoConsoleVariableRef CVarXGearLidV55(
	TEXT("xgear.LidV55"), GXGearLidV55,
	TEXT("1 = v55 の立体 3 層の蓋（既定）/ 0 = v54 までの一枚絵の扉（比較用）"), ECVF_Default);
// §1e タイトル背景の 3 案（眼の露出度・光条の強さ）。0=控えめ 1=標準 2=強い
static int32 GXGearLidPreset = 1;
static FAutoConsoleVariableRef CVarXGearLidPreset(
	TEXT("xgear.LidPreset"), GXGearLidPreset,
	TEXT("王の蓋の見え 3 案（0=控えめ / 1=標準 / 2=強い）— docs/54 §1e"), ECVF_Default);

// v58 §1: 乱択の種。0 = 起動ごとに異なる（既定・製品）/ >0 = 固定（リグの再現用）
static int32 GXGearKingSeed = 0;
static FAutoConsoleVariableRef CVarXGearKingSeed(
	TEXT("xgear.KingSeed"), GXGearKingSeed,
	TEXT("王の乱択の種。0 = 起動ごとに異なる（既定）/ >0 = 固定（検査の再現用）"), ECVF_Default);
// ══════ 🔴 v188 §1（docs/72 §3 / Ric 裁定）: ルナ・マータ = 執行者 → **1 位の標識** ══════
//   旧（v57〜v187）: 王の視線が乱択で捕捉 → MARKED（HUD + 頭上の柱）→ 猶予 → 降下 → **執行**
//   新（v188）:      スコア 1 位に付く。**執行しない / UI も柱も出さない。**
//                    情報はルナ自身の姿と光が運ぶ（「1 位がここに居る」= 情報の不利）。
//   🔴 切り替えは**単一の扉**。SetMarked を通さなければ bMarked が立たず、
//      HUD（DrawMarked）・頭上の柱・猶予・降下・執行・bot の反応が**まとめて**止まる。
//      = 機構を 6 箇所で消すのではなく 1 箇所で参照を外す（docs/70「資産もコードも消さない」）。
// 🔴 v189 §1（docs/72 §4）: 開始の亜空間出現演出。0 = 出さない（陰性対照・変更前の框）
// 🔴 v192 §3: 開始演出の注視カメラ（案A）。v192〜v194 は確認部屋でのみ（許可制 / docs/66 §7）。
// 🔴 v195 §2（Ric 判定 v194 = 案A 合格）: **既定 1 = 本試合でも効く**。
//   経路は 1 本（TickStartRifts が口を開いた瞬間に呼ぶ）= 部屋の再生も本試合も同じ行を通る。
//   角度は V134::RiftCamPitchDeg（40°）。掃引用に `xgear.StartRiftCamDeg` で上書きできる（-1 = 定数）。
// 🔴 v196 §1（Ric 判定 v195 = 不合格・保留）: **既定 0 = 眠らせる（消さない）**。カメラは通常のチェイスへ。
//   戻す = `xgear.StartRiftCam 1`（docs/70 §6 / docs/72 §4.3）。口の出現演出（9 口・9.8s）は合格済みなので不変。
// ══════ 🔴 v198 §1: RELIC（docs/74 §2.1）══════
int32 GXGearRelic = 1;
static FAutoConsoleVariableRef CVarXGearRelic(
	TEXT("xgear.Relic"), GXGearRelic,
	TEXT("v198 §1: 1 = 試合中に RELIC が出る（既定）/ 0 = 出さない（陰性対照 = 出現 0・取得 0）"));
float GXGearRelicRespawnSec = 60.f;
static FAutoConsoleVariableRef CVarXGearRelicRespawnSec(
	TEXT("xgear.RelicRespawnSec"), GXGearRelicRespawnSec,
	TEXT("v198 §1: 取られてから別の場所に出るまでの秒（暫定 60）"));
float GXGearRelicFirstSec = 10.f;
static FAutoConsoleVariableRef CVarXGearRelicFirstSec(
	TEXT("xgear.RelicFirstSec"), GXGearRelicFirstSec,
	TEXT("v198 §1: 試合開始から最初の RELIC までの秒（暫定 10）"));
// 🔴 v198 §2: F-1 の尖塔の頂上に飾りの RELIC（DOMINATION 用の配置のみ / PRISMFALL = F-2 には置かない）
int32 GXGearF1Towers = 1;
static FAutoConsoleVariableRef CVarXGearF1Towers(
	TEXT("xgear.F1Towers"), GXGearF1Towers,
	TEXT("v198 §2: 1 = F-1 入室時に data/f1_landmarks.txt の尖塔ごとに RELIC を置く（既定）/ 0 = 置かない"));
// 🔴 v199 §1/§2 リグ
static float GXGearKnockTest = 0.f;
static FAutoConsoleVariableRef CVarXGearKnockTest(
	TEXT("xgear.KnockTest"), GXGearKnockTest,
	TEXT("v199 §1 リグ: この秒数から同一条件の衝突（固定 8m/s・敗者は段 1 で静止）を 段1/段2/段3(生存)/段3(RELIC)/壁際/縁/自機が被弾 の 9 回起こす（0=無効）"),
	ECVF_Default);
static float GXGearF1RouteWalk = 0.f;
static FAutoConsoleVariableRef CVarXGearF1RouteWalk(
	TEXT("xgear.F1RouteWalk"), GXGearF1RouteWalk,
	TEXT("v199 §3 リグ: F-1 でこの秒数（ワールド時刻）から data/f1_cc_routes.txt の経路を実機で走る（0=無効）"),
	ECVF_Default);
static float GXGearF1TowerShot = 0.f;
static FAutoConsoleVariableRef CVarXGearF1TowerShot(
	TEXT("xgear.F1TowerShot"), GXGearF1TowerShot,
	TEXT("v199 §3 リグ: F-1 でこの秒数から 3s ごとに 尖塔 RELIC を望遠で 1 基ずつ → 製品カメラ 2 構図（拠点 A・内環の内側）へ視点を移す（0=無効）"),
	ECVF_Default);
static float GXGearF1TowerShotDistM = 70.f;
static FAutoConsoleVariableRef CVarXGearF1TowerShotDistM(
	TEXT("xgear.F1TowerShotDistM"), GXGearF1TowerShotDistM,
	TEXT("v199 §3 リグ: 望遠の撮影距離[m]（コア側から・FOV 25）"),
	ECVF_Default);
static int32 GXGearF1TowerLOS = 0;
static FAutoConsoleVariableRef CVarXGearF1TowerLOS(
	TEXT("xgear.F1TowerLOS"), GXGearF1TowerLOS,
	TEXT("v199 §3 census: 1 = 全尖塔について、床の標本点から頂上の RELIC が画角内で見えるかを数える（F-1 入室時・Saved/XGearAuto/f1_tower_los.txt）"),
	ECVF_Default);
static float GXGearF1RouteWalkMps = 0.f;
static FAutoConsoleVariableRef CVarXGearF1RouteWalkMps(
	TEXT("xgear.F1RouteWalkMps"), GXGearF1RouteWalkMps,
	TEXT("v199 §3 リグ: 走る速さ[m/s]（0 = 自機の v_max）"),
	ECVF_Default);
static float GXGearBoostTest = 0.f;
static FAutoConsoleVariableRef CVarXGearBoostTest(
	TEXT("xgear.BoostTest"), GXGearBoostTest,
	TEXT("v199 §2 リグ: この秒数から Shift ブーストを満タンから枯渇まで 段1/2/3（自機）+ 段3（bot）で計時する（0=無効）"),
	ECVF_Default);
int32 GXGearStartRiftCam = 0;
static FAutoConsoleVariableRef CVarXGearStartRiftCam(
	TEXT("xgear.StartRiftCam"), GXGearStartRiftCam,
	TEXT("v195 §2: 開始演出の注視カメラ（案A）。1 = 入れる（既定・本試合と部屋で同じ経路）/ 0 = 無効（陰性対照）"),
	ECVF_Default);
// 🔴 v195 追記 §2（Ric 裁定）: 開始演出中は**全機を口に留める**（操作ロック）。操作受付は口が閉じ始める時刻から。
//   -1 = V134::StartHoldSecDefault（開 + 保持 = 7.2s）/ 0 = 留めない / >0 = 秒を明示
// 🔴 v196 §1（Ric 判定 v195 = 不合格・保留）: **既定 0 = 留めない**（入力は開始直後から受ける）。
//   コードは残す。戻す = `xgear.StartHoldSec -1`（= 7.2s）または `9.8`（docs/70 §6 / docs/72 §4.3）。
static float GXGearStartHoldSec = 0.f;
static FAutoConsoleVariableRef CVarXGearStartHoldSec(
	TEXT("xgear.StartHoldSec"), GXGearStartHoldSec,
	TEXT("v195 §2 → v196 保留: 開始演出の操作ロック秒。0 = 留めない（既定・v196）/ -1 = 口が閉じ始めるまで（7.2s）/ >0 = 秒"),
	ECVF_Default);
static float GXGearStartRiftCamDeg = -1.f;
static FAutoConsoleVariableRef CVarXGearStartRiftCamDeg(
	TEXT("xgear.StartRiftCamDeg"), GXGearStartRiftCamDeg,
	TEXT("v195 §2: 注視の見下ろし角[度]の上書き（掃引用）。-1 = V134::RiftCamPitchDeg（既定 40）"),
	ECVF_Default);
static int32 GXGearStartRift = 1;
static FAutoConsoleVariableRef CVarXGearStartRift(
	TEXT("xgear.StartRift"), GXGearStartRift,
	TEXT("試合開始の亜空間出現演出。1 = 出す（既定）/ 0 = 出さない（陰性対照）"), ECVF_Default);
static int32 GXGearLunaMark = 0;
static FAutoConsoleVariableRef CVarXGearLunaMark(
	TEXT("xgear.LunaMark"), GXGearLunaMark,
	TEXT("ルナ・マータの役。0 = v188 1 位の標識・執行なし（既定）/ 1 = v187 視線で捕捉して執行（旧挙動）"),
	ECVF_Default);
// v58 §1b: この実秒にプレイヤー機を強制捕捉（Ric 条件の再現リグ）
static float GXGearMarkPlayer = 0.f;
// v59 §4: 各試合の第1回捕捉を必ずプレイヤーにする（単独プレイ期・既定 ON / マルチで 0）
static int32 GXGearMarkPlayerFirst = 1;
static FAutoConsoleVariableRef CVarXGearMarkPlayerFirst(
	TEXT("xgear.MarkPlayerFirst"), GXGearMarkPlayerFirst,
	TEXT("1 = 各試合の第1回 MARKED を必ずプレイヤー（単独プレイ期・既定）/ 0 = 乱択のみ"), ECVF_Default);
static FAutoConsoleVariableRef CVarXGearMarkPlayer(
	TEXT("xgear.MarkPlayer"), GXGearMarkPlayer,
	TEXT("rig: この実秒にプレイヤー機を強制 MARKED（プレイヤー視点の実在証明用）"), ECVF_Default);

// v56.1: 活性 PE の生成スイッチ（1 = 既定 / 0 = 生まれない = ①の的が 0 になる）
static int32 GXGearActivePE = 1;
static FAutoConsoleVariableRef CVarXGearActivePE(
	TEXT("xgear.ActivePE"), GXGearActivePE,
	TEXT("1 = 活性 PE あり（既定）/ 0 = 無し。①地上の的 と ②輸送の的 の独立を示す A/B 用"),
	ECVF_Default);

static float GXGearKingLidAlt = 240.f;
static FAutoConsoleVariableRef CVarXGearKingLidAlt(
	TEXT("xgear.KingLidAlt"), GXGearKingLidAlt,
	TEXT("v48 §3: 蓋（扉+目）の高度[m]（A/B 較正用。既定 240）"), ECVF_Default);

// 🔴 v62-16 ■6（Ric 裁定）: 蓋出現（t=60）の注視カメラ。**既定 0 = 撤去**。
//   カメラが動く承認済み例外（docs/13 §18.9）は**王の降臨追従だけ**に絞る。
// 🔴 v62-16 ■10: PE 湧きの完全ランダム化。0 = 従来の階級バイアス（docs/49 §3・docs/51 §3）。
//   終盤の収斂（統合巣）は本トグルの対象外 = 常に有効。
// 🔴 v62-16 仕上げ ■4: 得点確定と同フレームでスクショを撮る検証リグ（既定 0）。
static int32 GXGearScorePopShot = 0;
static FAutoConsoleVariableRef CVarXGearScorePopShot(
	TEXT("xgear.ScorePopShot"), GXGearScorePopShot,
	TEXT("v62-16 ■4 検証: 捕獲得点の確定フレームでスクショ 1=撮る / 0=撮らない（既定）"), ECVF_Cheat);

static int32 GXGearPESpawnRandom = 1;
static FAutoConsoleVariableRef CVarXGearPESpawnRandom(
	TEXT("xgear.PESpawnRandom"), GXGearPESpawnRandom,
	TEXT("v62-16 ■10: PE 湧き 1=完全ランダム（既定）/ 0=従来の階級バイアス"), ECVF_Default);

static int32 GXGearLidGazeCam = 0;
static FAutoConsoleVariableRef CVarXGearLidGazeCam(
	TEXT("xgear.LidGazeCam"), GXGearLidGazeCam,
	TEXT("v62-16 ■6: 蓋出現時の注視カメラ 1=出す / 0=撤去（既定）"),
	ECVF_Default);
static float GXGearGlowGallery = 0.f;
static FAutoConsoleVariableRef CVarXGearGlowGallery(
	TEXT("xgear.GlowGallery"), GXGearGlowGallery,
	TEXT("v46 リグ: この秒に発光物 4 種を眼前 4m へ整列（至近ブルーム検査の構図。0=無効）"), ECVF_Cheat);

// 🔴 v53 §4 リグ: 火花の 6 種類を**同じ構図に並べて**繰り返し出す。
//   before/after を比べるには「同じ絵が二度出る」ことが要る — 実戦の衝突は場所も向きも
//   毎回違うので、並べて比較できない。GlowGallery と同じ思想（検査のための構図を作る）。
static float GXGearSparkTest = 0.f;
static FAutoConsoleVariableRef CVarXGearSparkTest(
	TEXT("xgear.SparkTest"), GXGearSparkTest,
	TEXT("v53 §4 リグ: この秒から火花 6 種（通常/正面/擦過/石片/電弧/膜片）を眼前に整列して"
	     "1.5s ごとに再発火（0=無効）。xgear.V53 0 と組で before/after 実写を撮る"), ECVF_Cheat);

static float SesT(float V31Val, float V30Val)
{
	return GXGearV31 ? V31Val : V30Val;
}

// ================= 🔴 v43 三幕 6:00（docs/43 §2）=========================================
// マスタートグル。1 = 三幕 6:00 + PE 級表 + 生態構成 + ラストゴールド（既定）。
// **0 = 旧 8 分へ全時刻・スコア式・湧き構成を即復帰**（ロールバック要件 = docs/43 §8）。
static int32 GXGearMatchPreset = 1;
static FAutoConsoleVariableRef CVarXGearMatchPreset(
	TEXT("xgear.MatchPreset"), GXGearMatchPreset,
	TEXT("v43: 1=三幕 6:00+級表+生態+ラストゴールド（既定）/ 0=旧 8 分（v31 時間割・比例スコア）へ完全復帰"),
	ECVF_Default);
XGEAR5_API bool XGearMatchV43() { return GXGearMatchPreset != 0; }
// v43/v31/v30 の三段時間割スイッチ（読み手が値を追える一箇所 = ここ）
static float MSec(float V43Val, float V31Val, float V30Val)
{
	return GXGearMatchPreset ? V43Val : SesT(V31Val, V30Val);
}
// v43 PE 級（span[m] → 0=S / 1=M / 2=L / 3=XL。docs/43 §3 の閾値 = 単一真実源）
static int32 V43ClassOfSpan(float SpanM)
{
	using namespace XGearTuning;
	for (int32 c = 0; c < 3; ++c)
	{
		if (SpanM < V43::ClassMaxSpan[c]) { return c; }
	}
	return 3;
}
static const TCHAR* V43ClassName(int32 C)
{
	switch (C)
	{
	case 0: return TEXT("S");
	case 1: return TEXT("M");
	case 2: return TEXT("L");
	}
	return TEXT("XL");
}

// ================= v32 追跡の経済（docs/32）=========================================
// マスタートグル（0 = v31 挙動へ即戻し。スティール/賞金首/過食/リベンジ/フレアを一括で切る）
static int32 GXGearV32 = 1;
static FAutoConsoleVariableRef CVarXGearV32(
	TEXT("xgear.V32"), GXGearV32,
	TEXT("v32: 1=追跡の経済（スティール/賞金首/過食/リベンジ）既定 / 0=v31 挙動"));
XGEAR5_API bool XGearV32Enabled() { return GXGearV32 != 0; }
// §2 スティールの無人リグ（A 吸収 → B 体当たり → 弾き → B 確保 の連鎖を決定論的に作る）
// v38 §4: 捕獲浮上の連鎖リグ（浮上→25m 得点 / 撃墜→中立→再捕獲・妨害者に得点なし）
static float GXGearCaptureLevTest = 0.f;
static FAutoConsoleVariableRef CVarXGearCaptureLevTest(
	TEXT("xgear.CaptureLevTest"), GXGearCaptureLevTest,
	TEXT("v38 §4: この秒に発火（捕獲浮上→得点 / 撃墜→中立→再捕獲・妨害無得点を無人実証。0=無効）"),
	ECVF_Cheat);
static float GXGearStealTest = 0.f;
static FAutoConsoleVariableRef CVarXGearStealTest(
	TEXT("xgear.StealTest"), GXGearStealTest,
	TEXT("rig only: run the steal chain proof at this session second (0=off)"));

FString AXGearF1GameMode::NextGearKey()
{
	// v9.2: 新機体 GM_PRISM_01（【暫定裁定】発光設計の基準機）を先頭に。既存 6 機は後続維持
	// 🔴 v107: 8 機目 **GEAR_08（正典名 SIEGE）** を追加。
	//   profile（data/gear_profiles.txt）と**本ロースターは別系統**なので、
	//   片方だけ足すと「profile は 8 機・メッシュは 7 機」になる（= 名と見えが食い違う）。
	//   🔴 **bot も選べる**（NextGearKey は bot のスポーンにも使われる）= プレイヤー専用にしない。
	// 🔴 v115: 9 機目 **GEAR_09（正典名 CORONA）** を追加。
	//   ⚠ **v107 のこの注記どおりの事故を、v115 で実際に踏みかけた** —
	//     profile に CORONA を足した時点では**ここが 8 件のまま**で、
	//     「profile は 9 機・メッシュは 8 機」になっていた（= 名と見えが食い違う）。
	//     機械列挙は `XGearProfiles::Num()` と `Min(N,...)` を探していたので**ここを拾えなかった**
	//     （別系統・別の綴り = docs/56 §3-V「同じ条件が他のどこに書かれているか」の盲点）。
	//   → **下の census で件数の食い違いを毎回鳴らす**ようにした。
	static const TCHAR* Roster[] = {TEXT("GM_PRISM_01"),
	                                TEXT("GM_EVO_01"), TEXT("GM_EVO_R01"), TEXT("GM_EVO_02"),
	                                TEXT("GM_EVO_R02"), TEXT("GM_EVO_03"), TEXT("GM_EVO_R03"),
	                                TEXT("GEAR_08"), TEXT("GEAR_09")};
	// ============ 🔴 v124 / docs/66 §5.1: 9 機の**見かけの大きさ**を同じ条件で測る =========
	//   Ric 実走の名指し =「新機体が小さい」。容疑 = conform が**最長軸**で正規化しており、
	//   放射状の機体は最長軸が「細い腕」なので、**見える本体**が小さくなる。
	//   → 最長軸では測らない。**正面から見た面積（W×H）**と**箱の体積**で並べる。
	//   🔴 9 機すべてを**同じ式・同じ倍率**で通す（既存の機体則ランクは 7 機しか見ていない）。
	{
		static bool bSizeCensus = false;
		if (!bSizeCensus)
		{
			bSizeCensus = true;
			using namespace XGearTuning;
			struct FRow { FString Key; float W, D, H, Area, Vol; };
			TArray<FRow> Rows;
			for (const TCHAR* K : Roster)
			{
				const FString Key(K);
				const FString Path = FString::Printf(
					TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai.%s_ai"),
					*Key, *Key, *Key, *Key);
				FRow R; R.Key = Key;
				if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *Path))
				{
					const FVector E = M->GetBounds().BoxExtent;
					const float Mul = GearMeshScaleMul(Key) * V9GearScale;
					R.W = E.X * 2.f / M2CM * Mul;
					R.D = E.Y * 2.f / M2CM * Mul;
					R.H = E.Z * 2.f / M2CM * Mul;
				}
				else
				{
					R.W = R.D = R.H = 0.f;
					UE_LOG(LogTemp, Error, TEXT("[GEARSIZE] 🔴 %s のメッシュ不在（%s）"),
					       *Key, *Path);
				}
				// 🔴 「見かけの大きさ」= **横 × 高さ**（正面のシルエット）。
				//   最長軸 1 本では、細い腕を伸ばしただけの機体が「大きい」と出る。
				R.Area = R.W * R.H;
				R.Vol  = R.W * R.D * R.H;
				Rows.Add(R);
				XGearData::FRec(TEXT("gear.size"))
					.Add(TEXT("key"), R.Key).Add(TEXT("w"), R.W).Add(TEXT("d"), R.D)
					.Add(TEXT("h"), R.H).Add(TEXT("area"), R.Area).Add(TEXT("vol"), R.Vol)
					.Add(TEXT("span"), FMath::Max3(R.W, R.D, R.H))
					.Add(TEXT("mul"), GearMeshScaleMul(R.Key))
					.Emit();
			}
			// 人向け: 面積の中央値と、そこからの隔たり
			TArray<float> Areas, Spans;
			for (const FRow& R : Rows)
			{
				if (R.Area <= 0.f) { continue; }
				Areas.Add(R.Area);
				// 🔴 既存 7 機だけで「帯」を作る（新 2 機を帯の計算に入れると、
				//   外れている当人が帯を引き下げて**外れていないことになる**）。
				if (!R.Key.StartsWith(TEXT("GEAR_0"))) { Spans.Add(FMath::Max(R.W, R.D)); }
			}
			Areas.Sort();
			Spans.Sort();
			const float Med = Areas.Num() ? Areas[Areas.Num() / 2] : 0.f;
			const float SpanLo = Spans.Num() ? Spans[0] : 0.f;
			const float SpanHi = Spans.Num() ? Spans.Last() : 0.f;
			for (const FRow& R : Rows)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[GEARSIZE]   %-12s 横 %.2f ｜ 奥 %.2f ｜ 高 %.2f ｜ "
				            "**正面の面積 %.3f m²** ｜ 中央比 **%.2fx**%s"),
				       *R.Key, R.W, R.D, R.H, R.Area,
				       Med > 0.f ? R.Area / Med : 0.f,
				       // 🔴 合否は「面積が小さい」ではなく「**既存帯の外**」で出す。
				       //   SPRINTER（網1・最小最速）や CORONA（網1）は**小さいのが設計**で、
				       //   面積の小ささ自体は欠陥ではない（docs/44 §5 見た目 = 性能）。
				       //   欠陥は「ロースターと違う寸法に conform されている」こと。
				       (SpanHi > 0.f && (FMath::Max(R.W, R.D) < SpanLo * 0.98f
				                         || FMath::Max(R.W, R.D) > SpanHi * 1.02f))
				           ? TEXT(" 🔴 **既存帯の外**") : TEXT(""));
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[GEARSIZE] 🔴 9 機の見かけの大きさ ｜ **正面の面積 = 横×高** ｜ "
			            "中央値 **%.3f m²** ｜ 既存 7 機の差し渡し帯 **%.2f〜%.2fm** ｜ "
			            "🔴 最長軸では測っていない"
			            "（細い腕を伸ばしただけの機体が「大きい」と出るため）"),
			       Med, SpanLo, SpanHi);
		}
	}

	// 🔴 v115: **別系統どうしの件数を突き合わせる**（1 度だけ）。
	//   メッシュのロースターと profile は設計上別物だが、**機体を 1 機足すときは両方**要る。
	//   片方だけ足した状態を「黙って動く」ままにしない。
	{
		static bool bRosterCensus = false;
		if (!bRosterCensus)
		{
			bRosterCensus = true;
			const int32 NMesh = (int32)UE_ARRAY_COUNT(Roster);
			const int32 NProf = XGearProfiles::Num();
			UE_LOG(LogTemp, Warning,
			       TEXT("[ROSTER] メッシュ **%d 件** / profile **%d 件**%s"),
			       NMesh, NProf,
			       (NMesh == NProf) ? TEXT("（一致）")
			                        : TEXT(" ｜ 🔴 **食い違い** — 機体を足したとき片方しか"
			                               "更新していない疑い（docs/56 §3-V）"));
		}
	}
	// 🔴 v17: 検収リグ用に**機体を固定できる**ようにする（xgear.PinGearKey / 既定 -1 = 従来の巡回）。
	//    理由（実測 2026-08-19）: `xgear_visual_regress.py` は同一構図の版間比較で退行を見る道具だが、
	//    機体が spawn ごとに変わると**主要光源の色と強さが変わる**ため、基準と現在で
	//    平均輝度が 0.37 倍になり **🔴 が出続ける = 偽陽性**になっていた（基準は橙機、比較時は青白機）。
	//    CLAUDE.md §6「落ち続ける検査を放置すると検査全体が信用されなくなる」に該当するので、
	//    **検査が成立する条件（機体固定）を作れるようにする**。実プレイの既定挙動は変えない。
	extern int32 GXGearPinGearKey;
	if (GXGearPinGearKey >= 0)
	{
		return Roster[GXGearPinGearKey % UE_ARRAY_COUNT(Roster)];
	}
	const FString K = Roster[RosterIdx % UE_ARRAY_COUNT(Roster)];
	++RosterIdx;
	return K;
}

FVector AXGearF1GameMode::PickSpawnPoint()
{
	// v9.2 不具合18-2: 中立リング r=90 の候補 12 方位から「デッキ面ヒット + 周囲 4 点もデッキ」
	//（= 大型オブジェクト非干渉・平場）を満たす最初の点を選ぶ。全滅時は南 (0,-90)
	static const float Az[12] = {270, 300, 240, 330, 210, 0, 180, 30, 150, 60, 120, 90};
	FCollisionQueryParams P(SCENE_QUERY_STAT(F1SpawnPick), false);
	auto DeckZ = [&](float Xcm, float Ycm, float* OutZ) -> bool
	{
		FCollisionQueryParams Q = P;
		const FVector From(Xcm, Ycm, SpawnGroundTraceM * M2CM);
		const FVector To = From - FVector(0, 0, 2.f * SpawnGroundTraceM * M2CM);
		for (int32 It = 0; It < 6; ++It)
		{
			FHitResult Hit;
			if (!GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Q))
			{
				return false;
			}
			AActor* HA = Hit.GetActor();
			if (HA && HA->ActorHasTag(FName(TEXT("XG_DECK"))))
			{
				*OutZ = Hit.ImpactPoint.Z;
				return true;
			}
			if (!HA)
			{
				return false;
			}
			Q.AddIgnoredActor(HA);
		}
		return false;
	};
	const float RingM = FMath::Max(10.f, GXGearSpawnRingM);
	for (float A : Az)
	{
		const float X = RingM * FMath::Cos(FMath::DegreesToRadians(A)) * M2CM;
		const float Y = RingM * FMath::Sin(FMath::DegreesToRadians(A)) * M2CM;
		float Z = 0.f;
		bool bOK = DeckZ(X, Y, &Z);
		for (int32 k = 0; bOK && k < 4; ++k)   // 周囲 ±4m の 4 点もデッキ = 平場・非干渉
		{
			const float Ox = (k % 2 ? 4.f : -4.f) * M2CM * (k < 2 ? 1.f : 0.f);
			const float Oy = (k % 2 ? 4.f : -4.f) * M2CM * (k >= 2 ? 1.f : 0.f);
			float Z2 = 0.f;
			bOK = DeckZ(X + Ox, Y + Oy, &Z2) && FMath::Abs(Z2 - Z) < 250.f;
		}
		if (bOK)
		{
			UE_LOG(LogTemp, Log, TEXT("[SPAWN] リング候補採用 方位 %.0f°（r=%.0fm / デッキ+平場）"),
			       A, RingM);
			return FVector(X, Y, Z + 200.f);
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("[SPAWN] リング候補全滅 → 南 (0,-%.0f) フォールバック"), RingM);
	return FVector(0.f, -RingM * M2CM, 500.f);
}

APawn* AXGearF1GameMode::SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer,
                                                                    const FTransform& SpawnTransform)
{
	// v9.2: PlayerStart の位置に依存せず、非干渉スポーンリングから開始
	FTransform T = SpawnTransform;
	T.SetLocation(PickSpawnPoint());
	APawn* P = Super::SpawnDefaultPawnAtTransform_Implementation(NewPlayer, T);
	if (AXGearPawn* G = Cast<AXGearPawn>(P))
	{
		G->ApplyGearScale(V9GearScale);        // 【V9-3】×1.5（判定も比例）
		G->GearModelKey = NextGearKey();       // ロースター初号機（SetupVisualV8 が適用）
		UE_LOG(LogTemp, Log, TEXT("[V9] player spawn scale=%.2f model=%s"),
		       V9GearScale, *G->GearModelKey);
	}
	return P;
}

// 🔴 v143 §1 / docs/56 §5.25: **ラベルは値から導出する**。
//   v142 で「v43 三幕 6:00」と書いたまま総枠が 540s になっていた（嘘のラベル）。
//   手で書ける限り、値を変えたときに**文字列だけが古いまま残る**。
//   → 幕の境界から毎回組み立てる。嘘がつけない形にする。
static FString XGearActLabel()
{
	const float A1 = XGearTuning::V43::SES_Act1EndSec;
	const float A2 = XGearTuning::V43::SES_Act2EndSec;
	const float TT = XGearTuning::V43::SES_TotalSec;
	auto MS = [](float S) { return FString::Printf(TEXT("%d:%02d"), int32(S) / 60, int32(S) % 60); };
	return FString::Printf(TEXT("v43 三幕 %s（幕1 %s / 幕2 %s / 王の刻 %s＝%.0fs）"),
	                       *MS(TT), *MS(A1), *MS(A2), *MS(TT), TT - A2);
}

// 🔴 v143 §1: 巣統合は**第三幕の境界と設計上同時**（docs/49 §3b =「壺が閉じる瞬間 = 幕替わり」）。
//   V49::NestMergeSec は 240.f と**別に書かれた写し**で、v143 で幕2 終を 300 へ動かした結果
//   60s ずれた（機械が「巣統合240」を別事象として報告して露見）。
//   → **写しを捨てて源を読む**（docs/56 §4 と同じ処置。ラベルの導出と同型）。
static float XGearNestMergeSec() { return XGearTuning::V43::SES_Act2EndSec; }

float AXGearF1GameMode::SessionLimitSec() const
{
	// 🔴 v43（docs/43 §2）: 三幕 6:00（開拓 1:30 / 群雄 2:30 / 王の刻 2:00）。
	// xgear.MatchPreset 0 = 旧 8 分（v12 = 収集/圧縮/収束）へ即復帰。すべて CFG
	return MSec(V43::SES_TotalSec, SES_TotalSec, SES_TotalSec);
}

// v53 §2: 機体ロースターの実寸ランク表（定義 = XGearPawn.cpp）。初回呼び出しで 7 機を読み込む
const FString& XGearSizeRankKey(int32 Rank, float* OutSpanM);

// 🔴 C-2P（PRISMFALL の直し A）: 巣の光を動かす呼び出し。0 = 止める（既定）/ 1 = 前の呼び出し（毎フレーム失敗して警告を出す = 陰性対照）
// 🔴 C-2P: bot の出撃点が置いた形に囲まれていないかを確かめる（説明は出撃の所）
static int32 GXGearBotSpawnOpen = 1;
static FAutoConsoleVariableRef CVarXGearBotSpawnOpen(
	TEXT("xgear.BotSpawnOpen"), GXGearBotSpawnOpen,
	TEXT("C-2P: 1 = bot の出撃点を、重い形に囲まれていれば（12 方位のうち重い形に止められない向きが 7 本に満たない）、環の上で 9 本以上通る所へずらす（既定）/ 0 = 前（確かめない = 陰性対照）。出撃は BeginPlay = 起動後に打っても効かない → 陰性対照は環境変数 XGEAR_BOT_SPAWN_OPEN=0"),
	ECVF_Cheat);
static int32 GXGearNestLightMove = 0;
static FAutoConsoleVariableRef CVarXGearNestLightMove(TEXT("xgear.NestLightMove"), GXGearNestLightMove,
	TEXT("PRISMFALL 巣の収斂: 巣の光を巣の中心へ動かす呼び出し。0 = 止める（既定・光は動かせる設定でない = 元から動いていない）/ 1 = 前の呼び出し（警告が出る = 陰性対照）"));
static int32 NestLightSkipN = 0;
static bool XGearNestLightMoveOn() { return GXGearNestLightMove != 0; }

// 🔴 v59 §1: 視覚スロットの正体検査（恒久ゲート / docs/59）。
//   各スロットが載せる StaticMesh を**実際に解決**し、正典キーと照合して名指しでログする。
//   照合の要点 = メッシュのパスに**期待するキーが含まれるか**（存在ではなく正体）。
void AXGearF1GameMode::LogVisualSlotIdentity()
{
	auto Check = [&](const TCHAR* Slot, const FString& Path, const TCHAR* WantKey,
	                 const TCHAR* ForbidKey)
	{
		UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, *Path);
		const FString Got = SM ? SM->GetPathName() : FString(TEXT("(nullptr)"));
		const bool bWant = SM && Got.Contains(WantKey);
		const bool bForbid = (ForbidKey && *ForbidKey) && Got.Contains(ForbidKey);
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] v59 スロット正体 %-10s = %s ｜ 期待「%s」%s / 禁止「%s」%s"),
		       Slot, SM ? *FPaths::GetCleanFilename(Got) : TEXT("(nullptr)"),
		       WantKey, bWant ? TEXT("✅") : TEXT("🔴 不一致"),
		       (ForbidKey && *ForbidKey) ? ForbidKey : TEXT("—"),
		       bForbid ? TEXT("🔴 混入") : TEXT("✅"));
	};
	// 🔴 v62 §1a（不具合63・3度目 = 存在≠正体の根治）: 弾体はパスでなく**描画メッシュの実体
	//   （バウンズの形）**で照合する。BLADE_01_std = **細長い弾**（長軸 ~0.9m・長軸比 ≥ 3）。
	//   SHARD 系の**塊**（長軸比 ~1〜1.5）が「BLADE_01」パスで来ても幾何で弾く
	//   （旧ゲートはパス文字列だけを見て「登録は BLADE」で ✅ = 描画物を見ていなかった）。
	if (XGearShot::ShotEnergyMode() != 0)
	{
		// 🔴 v62 B-0: エネルギー弾（既定）。描画実体 = ランタイム構築の**流線楕円体**（球を長軸へ引き伸ばし・
		//   面取りなし・エミッシブ）。幾何は構築値で機械証明（BLADE_01 = 結晶刃はスロット退役）。
		const float LoM = SHOT_EnergyLenM;
		const float Ratio = (SHOT_EnergyDiaM > 0.001f) ? (SHOT_EnergyLenM / SHOT_EnergyDiaM) : 0.f;
		const bool bGeomBullet = (Ratio >= 6.0f && Ratio <= 9.5f) && (LoM >= 0.6f);   // 指定 6〜9 帯
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] v62 B-0 スロット正体 弾体 = エネルギー弾（流線発光+曳光 %.2fm）｜ 長軸 %.2fm / "
		            "長軸比 %.1f → %s（BLADE_01 は退役・アセット/台帳は保持）"),
		       SHOT_TracerLenM, LoM, Ratio,
		       bGeomBullet ? TEXT("✅ 描画実体=細長い発光弾(ENERGY)・面取りなし")
		                   : TEXT("🔴 幾何が指定(比6〜9)から外れた"));
	}
	else
	{
		bool bGlb = false;
		UStaticMesh* Shot = XGearShot::ResolveShotMesh(bGlb);
		const FString Got = Shot ? Shot->GetPathName() : FString(TEXT("(nullptr)"));
		const bool bPathOk = Shot && Got.Contains(TEXT("BLADE_01")) && !Got.Contains(TEXT("SHARD_01"));
		const FVector Ext = Shot ? Shot->GetBounds().BoxExtent : FVector::ZeroVector;
		const float LoM = Ext.GetMax() * 2.f / M2CM;   // 長軸[m]
		const float SmM = Ext.GetMin() * 2.f / M2CM;   // 短軸[m]
		const float Ratio = (SmM > 0.001f) ? (LoM / SmM) : 0.f;
		const bool bGeomBlade = (Ratio >= 3.0f) && (LoM >= 0.6f);   // 細長い弾の幾何
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] v62 スロット正体 弾体/ブレード = %s ｜ 長軸 %.2fm / 長軸比 %.1f → %s（パス %s）"),
		       Shot ? *FPaths::GetCleanFilename(Got) : TEXT("(nullptr)"), LoM, Ratio,
		       (bPathOk && bGeomBlade) ? TEXT("✅ 描画実体=細長い弾(BLADE)")
		                               : (bPathOk ? TEXT("🔴 パスは BLADE だが幾何が弾でない(SHARD 塊疑い)")
		                                          : TEXT("🔴 SHARD 混入")),
		       bPathOk ? TEXT("✅") : TEXT("🔴"));
	}
	Check(TEXT("残骸粒"),
	      TEXT("/Game/XGear/AI/SHARD_01/SHARD_01_ai/StaticMeshes/SHARD_01_ai.SHARD_01_ai"),
	      TEXT("SHARD_01"), TEXT("BLADE_01"));
	Check(TEXT("セムテックス"),
	      TEXT("/Game/XGear/AI/SEMTEX_01_std/SEMTEX_01_std_ai/StaticMeshes/SEMTEX_01_std_ai.SEMTEX_01_std_ai"),
	      TEXT("SEMTEX_01"), TEXT(""));
	Check(TEXT("マッシュ"),
	      TEXT("/Game/XGear/AI/ITEM_MASH_02/ITEM_MASH_02_ai/StaticMeshes/ITEM_MASH_02_ai.ITEM_MASH_02_ai"),
	      TEXT("ITEM_MASH_02"), TEXT(""));
	// 🔴 v198 §1: RELIC（Ric 配置 2026-11-04 → conform → 02 → 本版で取込）。禁止キー = 宝珠（同じ金の結晶で混線しやすい）
	Check(TEXT("RELIC"),
	      TEXT("/Game/XGear/AI/RELIC_01/RELIC_01_ai/StaticMeshes/RELIC_01_ai.RELIC_01_ai"),
	      TEXT("RELIC_01"), TEXT("KING_ORB_01"));
	// 🔴 v62-15 §1: アイテム 3 種（Ric 配置 → 本版で取込）。**パス照合 + 幾何照合値の記録**。
	//   禁止キーに旧プロキシ／旧枠の名を入れる = 「解禁したのに古い物が来ている」を機械で弾く。
	Check(TEXT("加速"),
	      TEXT("/Game/XGear/AI/ITEM_BOOST_01/ITEM_BOOST_01_ai/StaticMeshes/ITEM_BOOST_01_ai.ITEM_BOOST_01_ai"),
	      TEXT("ITEM_BOOST_01"), TEXT("ITEM_SPEED_01"));
	Check(TEXT("ネット強化"),
	      TEXT("/Game/XGear/AI/ITEM_NET_01/ITEM_NET_01_ai/StaticMeshes/ITEM_NET_01_ai.ITEM_NET_01_ai"),
	      TEXT("ITEM_NET_01"), TEXT("NET_BALL_01"));
	Check(TEXT("強化turf"),
	      TEXT("/Game/XGear/AI/TURF_FUSED_01/TURF_FUSED_01_ai/StaticMeshes/TURF_FUSED_01_ai.TURF_FUSED_01_ai"),
	      TEXT("TURF_FUSED_01"), TEXT("TURF_01_std"));
	// 🔴 幾何照合値（差し渡し・長軸比・材スロット）を**実測して記録**する。
	//   パスが合っていても中身が別物、を防ぐ（v62 §1a 不具合63 の一般形）。
	{
		const TCHAR* Ps[3] = {
			TEXT("/Game/XGear/AI/ITEM_BOOST_01/ITEM_BOOST_01_ai/StaticMeshes/ITEM_BOOST_01_ai.ITEM_BOOST_01_ai"),
			TEXT("/Game/XGear/AI/ITEM_NET_01/ITEM_NET_01_ai/StaticMeshes/ITEM_NET_01_ai.ITEM_NET_01_ai"),
			TEXT("/Game/XGear/AI/TURF_FUSED_01/TURF_FUSED_01_ai/StaticMeshes/TURF_FUSED_01_ai.TURF_FUSED_01_ai")};
		const TCHAR* Ns[3] = {TEXT("ITEM_BOOST_01"), TEXT("ITEM_NET_01"), TEXT("TURF_FUSED_01")};
		for (int32 i = 0; i < 3; ++i)
		{
			UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, Ps[i]);
			if (!M)
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[FEAT] v62-15 幾何照合 %s = 🔴 uasset 不在（02 の取込が通っていない）"), Ns[i]);
				continue;
			}
			const FVector Ext = M->GetBounds().BoxExtent;
			const float LoM = Ext.GetMax() * 2.f / M2CM;
			const float SmM = Ext.GetMin() * 2.f / M2CM;
			// 🔴 v117 §1（docs/56 §3-X の遡及走査で発見）:
			//   旧 = `Ratio = (SmM > 0.001f) ? (LoM / SmM) : 0.f;`
			//   寸法が取れないと Ratio が **0** になり、`bBallish`（0.85〜1.18）は **false**。
			//   = **「球ではない」= 球体禁止法を通過**してしまう。
			//   🔴 測れなかったことが**合格として出る**（docs/56 §3-X）。
			//   → **測れたかどうかを分けて持つ**。測れなければ「判定不能」と言う。
			const bool bMeasured = (SmM > 0.001f) && (LoM > 0.001f);
			const float Ratio = bMeasured ? (LoM / SmM) : -1.f;
			// 🔴 球体禁止法の一次判定（形でなく比で見る）: 縦横比 0.85〜1.18 の「まん丸」を疑う。
			//   最終判定は至近 4m の実写（C-18 の轍を踏まない = 機械だけで ✅ にしない）。
			const bool bBallish = bMeasured && (Ratio >= 0.85f && Ratio <= 1.18f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] v62-15 幾何照合 %-14s 差し渡し %.3fm / 長軸比 %.2f / 材スロット %d%s"),
			       Ns[i], LoM, bMeasured ? Ratio : -1.f, M->GetStaticMaterials().Num(),
			       bBallish ? TEXT(" ⚠ 比が球域（至近実写で継ぎ目が読めるか要確認）") : TEXT(""));
		}
	}
	// 🔴 v106 這い寄る鎖: 描画メッシュ = CHAIN_01 の実体を幾何で照合。
	Check(TEXT("這い寄る鎖"),
	      TEXT("/Game/XGear/AI/CHAIN_01/CHAIN_01_ai/StaticMeshes/CHAIN_01_ai.CHAIN_01_ai"),
	      TEXT("CHAIN_01"), TEXT("KING_01"));
	if (UStaticMesh* Ch = LoadObject<UStaticMesh>(
			nullptr, TEXT("/Game/XGear/AI/CHAIN_01/CHAIN_01_ai/StaticMeshes/CHAIN_01_ai.CHAIN_01_ai")))
	{
		const FBoxSphereBounds B = Ch->GetBounds();
		const float Lo = FMath::Min3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z);
		const float Hi = FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z);
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] v106 這い寄る鎖 幾何照合: 頂点 %d / tris %d / バウンズ(%.1f, %.1f, %.1f)"
		            " / 長軸比 %.2f（検品値 = tris 22,235・長軸比 3.45〔最大/最小〕）"),
		       Ch->GetNumVertices(0), Ch->GetNumTriangles(0),
		       B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z, Lo > 0.f ? Hi / Lo : -1.f);
	}
	// 🔴 v100 §4 中ボス CROWNBEARER: 描画メッシュ = CROWNBEARER_01 の実体を幾何で照合。
	//   禁止キー = **KING_01**（v73〜v99 は王を 15 倍に拡大したプロキシだった = 混入したら 🔴）。
	Check(TEXT("中ボス"),
	      TEXT("/Game/XGear/AI/CROWNBEARER_01/CROWNBEARER_01_ai/StaticMeshes/CROWNBEARER_01_ai.CROWNBEARER_01_ai"),
	      TEXT("CROWNBEARER_01"), TEXT("KING_01"));
	if (UStaticMesh* Cb = LoadObject<UStaticMesh>(
			nullptr, TEXT("/Game/XGear/AI/CROWNBEARER_01/CROWNBEARER_01_ai/StaticMeshes/CROWNBEARER_01_ai.CROWNBEARER_01_ai")))
	{
		// 🔴 幾何照合値を記録（パス文字列だけでは「正体」を示せない = v62 §1a の教訓）
		const FBoxSphereBounds B = Cb->GetBounds();
		const float Lo = FMath::Min3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z);
		const float Hi = FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z);
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] v100 中ボス 幾何照合: 頂点 %d / tris %d / バウンズ(%.1f, %.1f, %.1f)"
		            " / 長軸比 %.2f（検品値 = tris 22,970・長軸比 1.80）"),
		       Cb->GetNumVertices(0),
		       Cb->GetNumTriangles(0),
		       B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z,
		       Lo > 0.f ? Hi / Lo : -1.f);
	}
	// 🔴 v62-6 王の宝珠（意匠差し替え）: 描画メッシュ = KING_ORB_01 の実体を幾何で照合（SHARD/Cone 退役）。
	Check(TEXT("王の宝珠"),
	      TEXT("/Game/XGear/AI/KING_ORB_01/KING_ORB_01_ai/StaticMeshes/KING_ORB_01_ai.KING_ORB_01_ai"),
	      TEXT("KING_ORB_01"), TEXT("SHARD_01"));
	if (UStaticMesh* Orb = LoadObject<UStaticMesh>(
			nullptr, TEXT("/Game/XGear/AI/KING_ORB_01/KING_ORB_01_ai/StaticMeshes/KING_ORB_01_ai.KING_ORB_01_ai")))
	{
		const FVector Ext = Orb->GetBounds().BoxExtent;
		const float LoM = Ext.GetMax() * 2.f / M2CM;
		const float SmM = Ext.GetMin() * 2.f / M2CM;
		// 🔴 v117 §1（同じ走査で発見・こちらは **D 類型**）:
		//   旧実装は **「→ ✅ 描画実体=KING_ORB_01」を書式文字列に直書き**しており、
		//   **条件を一度も評価していなかった**。寸法が 0 でも ✅ と出る。
		//   = 「空振りの合格」（docs/56 §3-D）。→ 実際に判定する。
		const bool bMeasured = (SmM > 0.001f) && (LoM > 0.001f);
		const float Ratio = bMeasured ? (LoM / SmM) : -1.f;
		const int32 Slots = Orb->GetStaticMaterials().Num();
		//   宝珠は意匠つきの球体なので**比では落とさない**（意匠の判定は glow_check）。
		//   ここで主張できるのは「**実体が在り、寸法が測れ、材スロットを持つ**」までである。
		const bool bOrbOk = bMeasured && (LoM > 0.3f) && (Slots > 0);
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] v62-6 スロット正体 王の宝珠 = KING_ORB_01 ｜ 差し渡し %.2fm / 長軸比 %.2f / "
		            "マテリアル %d 枠（原意匠保持）→ %s"),
		       LoM, Ratio, Slots,
		       bOrbOk ? TEXT("✅ 実体あり・寸法が測れた（無地の発光球でないことは glow_check が見る）")
		              : TEXT("🔴 **判定不能** — 寸法が取れないか材スロットが無い"));
	}
	// 🔴 v61 §4（Ric 裁定 = バルーン B 確定）: バルーンは**別物 2 種**。両者を別スロットとして登録し、
	//   色と寸で視覚的に区別されることを毎起動で主張する（混同の再発防止）。両者ともコード生成の
	//   Sphere だが、**色・寸・所有クラス・用途が別**なので「正体」は別スロット。
	//     ① 輸送/撃墜バルーン（AXGearCaptureDrone::Balloon / docs/39 §2a）= **捕獲者色（Tint）**・
	//        半径 DRONE_BalloonRM 0.55m・全捕獲に付く（奪取動線の的）。
	//     ② 沈静バルーン（AXGearMob::ActiveTargetComp / docs/51 §2）= **PE 固有色（マゼンタ 2.0,0.5,1.6）**・
	//        半径 TargetRM 1.1m（②は①の約 2 倍 = 別寸）・活性 PE(HELLHOUND)限定。
	UE_LOG(LogTemp, Warning,
	       TEXT("[FEAT] v61 スロット正体 %-14s = Sphere / **捕獲者色 Tint** r=%.2fm（docs/39 §2a 輸送撃墜・全捕獲）"),
	       TEXT("バルーン(輸送)"), XGearTuning::DRONE_BalloonRM);
	UE_LOG(LogTemp, Warning,
	       TEXT("[FEAT] v61 スロット正体 %-14s = Sphere / **PE色 マゼンタ(2.0,0.5,1.6)** r=%.2fm（docs/51 §2 沈静・活性PE限定）"),
	       TEXT("バルーン(沈静)"), XGearTuning::V52::TargetRM);
	UE_LOG(LogTemp, Warning,
	       TEXT("[FEAT] v61 スロット正体 バルーン区別: 輸送=捕獲者色 r0.55 / 沈静=マゼンタ r1.1（色×寸で別物 ✅）"));
}

void AXGearF1GameMode::BeginPlay()
{
	Super::BeginPlay();   // VS の ACTIVE バナー + 追尾機 0 体（ChaserCount override）

	// 🔴 v188 §1: 死の経路の集計は **static** なので、エディタで 2 試合目を始めると
	//   1 試合目の件数が残り、census が**試合をまたいだ合計**になる
	//   （CC の無人ランは毎回別プロセスなので気づけない種類の穴 = 類型 C の親戚）。
	//   → 試合の頭で明示的に空にする。
	AXGearPawn::DeathTally.Empty();
	bDeathCensusDone = false;

	UE_LOG(LogTemp, Warning, TEXT("=== XGearF1GameMode ACTIVE === roamBots=%d session=%.0fs（v7.1: 終了画面あり / F-1 計測系）"),
	       F1RoamBotCount, F1SessionSec);
	// 🔴 v195 §1(a): 製品起動で HUD の CFG が効いているかを**起動直後の実値**で出す（ゲート表の起動行に併記）。
	//   -ExecCmds は BeginPlay より後に評価されるので、ここは**コンパイル既定 + ini**の値 = Ric の製品起動と同じ。
	//   HUD が最初に描いた瞬間の値は [UI] 行が別に出す（2 時点で読む = 途中で誰かが変えたら食い違う）。
	{
		extern int32 GXGearHudLegacy;
		extern int32 GXGearEvoGaugeOn; extern float GXGearEvoGaugeSec2, GXGearEvoGaugeSec3, GXGearEvoGaugeDebrisSec;
		extern int32 GXGearEvoDeathRule; extern float GXGearEvoGlow1, GXGearEvoGlow2, GXGearEvoGlow3;
		extern int32 GXGearHoardGlow; extern int32 GXGearPracStageSameCam; extern int32 GXGearEvoGlowMul;
		extern float GXGearEvoKnock1, GXGearEvoKnock2, GXGearEvoKnock3, GXGearKnockCapMps, GXGearKnockWallProbeM;
		extern float GXGearEvoBoostSec1, GXGearEvoBoostSec2, GXGearEvoBoostSec3;
		extern int32 GXGearEvoFlatProbe; extern int32 GXGearRelicDecorMotion;
		UE_LOG(LogTemp, Warning,
		       TEXT("[HUD-CFG] 起動直後の実値: xgear.HudLegacy=%d / xgear.StartRiftCam=%d / xgear.StartHoldSec=%.1f"
		            "（v196: 0 / 0 / 0.0 が既定 = HUD 撤廃後・開始の注視カメラと留めは保留）"
		            " / EvoGaugeOn=%d / EvoGaugeSec2=%.0f / EvoGaugeSec3=%.0f / EvoGaugeDebrisSec=%.0f / EvoDeathRule=%d"
		            " / EvoGlow=%.1f/%.1f/%.1f / HoardGlow=%d / PracStageSameCam=%d（v197 §1〜§3 の既定）"
		            " / Relic=%d / RelicRespawnSec=%.0f / F1Towers=%d / EvoGlowMul=%d（v198 §1〜§3 の既定）"
		            " / EvoKnock=%.2f/%.2f/%.2f / KnockCapMps=%.0f / KnockWallProbeM=%.0f / EvoBoostSec=%.2f/%.2f/%.2f"
		            " / EvoFlatProbe=%d / RelicDecorMotion=%d（v199 §1〜§3 の既定）"),
		       GXGearHudLegacy, GXGearStartRiftCam, GXGearStartHoldSec,
		       GXGearEvoGaugeOn, GXGearEvoGaugeSec2, GXGearEvoGaugeSec3, GXGearEvoGaugeDebrisSec, GXGearEvoDeathRule,
		       GXGearEvoGlow1, GXGearEvoGlow2, GXGearEvoGlow3, GXGearHoardGlow, GXGearPracStageSameCam,
		       GXGearRelic, GXGearRelicRespawnSec, GXGearF1Towers, GXGearEvoGlowMul,
		       GXGearEvoKnock1, GXGearEvoKnock2, GXGearEvoKnock3, GXGearKnockCapMps, GXGearKnockWallProbeM,
		       GXGearEvoBoostSec1, GXGearEvoBoostSec2, GXGearEvoBoostSec3, GXGearEvoFlatProbe, GXGearRelicDecorMotion);
		extern void XGearLogCamCfg();
		XGearLogCamCfg();   // 🔴 v200 §2: カメラの実値も同じ時点で起動行へ
	}
	// ══════ 🔴 v197 §1b census: F-1 の走行面（実トレース・glb 解析と独立な 2 本目）══════
	{
		FString MapName0 = GetWorld()->GetMapName();
		MapName0.RemoveFromStart(GetWorld()->StreamingLevelsPrefix);
		if (MapName0.Contains(TEXT("XGear_F1")))
		{
			LogF1Grid();
			PlaceF1Towers();   // 🔴 v198 §2 / v199 §3: 採用行の尖塔に静止の RELIC（F-1 だけ）
			LogF1Routes();     // 🔴 v199 §3: 壁・開口・スポークの実トレース census（glb 解析と独立な 2 本目）
			LogF1TowerLOS();   // 🔴 v199 §3: 全尖塔の見通し census（xgear.F1TowerLOS 1 のときだけ）
		}
	}

	// 🔴 v59 §1（不具合63 の恒久ゲート）: **視覚スロットの正体検査。**
	//   「何かが出ている」では通らない。各スロットが**どのメッシュを載せているか**を
	//   実際に解決して名指しでログし、正典と照合する（存在 ≠ 正体）。
	//   弾体が SHARD_01 になっていた退行のような「スロットの混線」を毎起動で検知する。
	LogVisualSlotIdentity();

	// 🔴 v54 §1: フロントエンドのシェルを生成（docs/53）。
	//   ここで**状態は決めない** — 武装はシェルの初回 Tick（-ExecCmds の cvar は
	//   BeginPlay より後に評価されるため。本作で何度も踏んだ罠）。
	{
		FActorSpawnParameters SP2;
		SP2.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ShellActor = GetWorld()->SpawnActor<AXGearShell>(AXGearShell::StaticClass(),
		                                                 FVector::ZeroVector, FRotator::ZeroRotator, SP2);
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] v54 シェル生成 %s（xgear.Shell の既定 = 製品パス / 0 で直接試合 = §0b）"),
		       ShellActor ? TEXT("OK") : TEXT("🔴 失敗"));
	}

	// 🔴 v53 §2（床の根治）: ロースター 7 機のメッシュを**レベル開始時に**読み切って常駐させる。
	//   ここで呼ぶ理由 =「読み込み中に読む」。試合中に初めて呼ぶと、その 1 フレームが
	//   400ms 級（= UE の 1 フレーム上限クランプ）に伸びる — [PERFFLOOR] 実測の最悪 2 件
	//   （t=295.1s / t=340.2s）は、いずれも**リスポーン時の同期ロード**だった。
	//   見た目・判定・経済は一切変わらない（同じメッシュを同じように使う）。
	XGearSizeRankKey(0, nullptr);

	// （v9.2: 床サイリウムは撤去 — 発光は機体側へ = 機体ライト方針・docs/16）

	// ソロモード機体（暫定解釈 = フィールド生息の AI 機体群 / docs 矛盾時は [F]揺らぎ 報告済み）
	// v33: xgear.RoamBots の孤立窓リグは Tick 側で適用（-ExecCmds は BeginPlay より後に走るため）
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	for (int32 i = 0; i < F1RoamBotCount; ++i)
	{
		const float Ang0 = 2.f * PI * i / FMath::Max(1, F1RoamBotCount) + 0.5f;
		const FVector Loc = FVector(FMath::Cos(Ang0), FMath::Sin(Ang0), 0.f)
			* F1RoamRadiusM * 0.6f * M2CM + FVector(0.f, 0.f, 150.f);
		AXGearPawn* Bot = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(), Loc,
		                                                     FRotator::ZeroRotator, SP);
		if (!Bot)
		{
			continue;
		}
		Bot->bCanPickup = true;        // COLLECT の実体（docs/19 §7）— VSlice 追尾機は false のまま
		Bot->ApplyGearScale(V9GearScale);   // v9: 敵機体も ×1.5（動画の同型シルエット）
		// 🔴 C-2P（PRISMFALL の直し C の 2 つ目の名指し）: 出撃点が、置いた形に囲まれていないかを確かめる。
		//   実測 = bot の 1 機目（XGearPawn_1）の出撃点 (77.8, 43.4)m は cry1（結晶の輪・三角形 196 万枚）の内側 = 当たりの球（半径 1.17m）が
		//   出られない（[BOT-MAP]）。その bot は試合の半分以上で輪の中に居て、めり込みから抜け出す計算を毎フレーム（1 回 3〜5ms）回していた
		//   = 本試合の重いラン（ゲームスレッド 11〜14ms）の正体。
		//   直し = 出撃した実際の位置から 12 方位へ 14m の球の掃引を引き、重い形（当たり = 三角形そのもの・3000 枚以上）に止められない向きが
		//   7 本に満たなければ、環の上で角度をずらした点（9 本以上通る所）へ移す。床の段・柵など軽い形に当たる向きは「通る」と数える
		//   （bot はそこでは進めている = 実測）。
		//   形・当たり・他の bot の動きは変えていない。出撃は BeginPlay = -ExecCmds の cvar はまだ効いていない → 陰性対照は環境変数 XGEAR_BOT_SPAWN_OPEN=0
		{
			int32 SpawnOpenOn = GXGearBotSpawnOpen;
			{
				const FString Ev = FPlatformMisc::GetEnvironmentVariable(TEXT("XGEAR_BOT_SPAWN_OPEN"));
				if (!Ev.IsEmpty()) { SpawnOpenOn = FCString::Atoi(*Ev); }
			}
			const float Rs = Bot->GetSimpleCollisionRadius();
			FCollisionQueryParams QPo(SCENE_QUERY_STAT(XGearBotSpawnOpen), false, Bot);
			const FCollisionObjectQueryParams Objo(ECC_WorldStatic);
			// 重い形か（bot の頭の XGearBotIsHeavyShape と同じ決まり = 当たりが三角形そのもの・三角形 3000 枚以上）
			auto Heavy = [](const FHitResult& H) -> bool
			{
				const UStaticMeshComponent* Cm = Cast<UStaticMeshComponent>(H.GetComponent());
				const UStaticMesh* Sm = Cm ? Cm->GetStaticMesh() : nullptr;
				const UBodySetup* Bs = Sm ? Sm->GetBodySetup() : nullptr;
				return Bs && Bs->CollisionTraceFlag == CTF_UseComplexAsSimple && Sm->GetNumTriangles(0) >= 3000;
			};
			// bot が走る高さ（床の上 0.15m + 半径）に球の中心を置き、12 方位へ 14m。返す = 重い形に止められなかった本数
			auto OpenAt = [&](const FVector& XY, float ZFrom) -> int32
			{
				FHitResult Hf;
				const FVector Top(XY.X, XY.Y, ZFrom);
				const float Fz = GetWorld()->LineTraceSingleByObjectType(Hf, Top, Top - FVector(0, 0, 3000.f), Objo, QPo) ? float(Hf.ImpactPoint.Z) : ZFrom - 150.f;
				const FVector C0(XY.X, XY.Y, Fz + 15.f + Rs);
				int32 N = 0;
				for (int32 K = 0; K < 12; ++K)
				{
					const FVector Dir = FVector::ForwardVector.RotateAngleAxis(30.f * K, FVector::UpVector);
					FHitResult Hs;
					const bool bHit = GetWorld()->SweepSingleByObjectType(Hs, C0, C0 + Dir * 1400.f, FQuat::Identity, Objo, FCollisionShape::MakeSphere(Rs), QPo);
					if (!bHit || !Heavy(Hs) || Hs.ImpactNormal.Z >= 0.5f) { ++N; }   // floor-like hits (normal up) do not count as blocked
				}
				return N;
			};
			const FVector Here = Bot->GetActorLocation();
			const int32 OpenN0 = OpenAt(Here, float(Here.Z));
			int32 OpenN = OpenN0;
			float AngUse = Ang0;
			if (SpawnOpenOn != 0 && OpenN0 < 7)
			{
				static const float Offs[] = {0.12f, -0.12f, 0.24f, -0.24f, 0.36f, -0.36f};
				for (int32 K = 0; K < UE_ARRAY_COUNT(Offs); ++K)
				{
					const FVector L2 = FVector(FMath::Cos(Ang0 + Offs[K]), FMath::Sin(Ang0 + Offs[K]), 0.f) * F1RoamRadiusM * 0.6f * M2CM;
					const int32 Nk = OpenAt(L2, 3000.f);
					if (Nk >= 9)
					{
						AngUse = Ang0 + Offs[K];
						OpenN = Nk;
						Bot->SetActorLocation(FVector(L2.X, L2.Y, Here.Z), false, nullptr, ETeleportType::TeleportPhysics);
						break;
					}
				}
			}
			const FVector Fin = Bot->GetActorLocation();
			UE_LOG(LogTemp, Warning, TEXT("[BOT-SPAWN] bot#%d %s 出撃点 (%.1f, %.1f)m ｜ 出撃した所から 14m の内に重い形に止められない方位 %d/12（7 本に満たない = 重い形に囲まれている）%s / 確かめる %d（xgear.BotSpawnOpen・環境変数 XGEAR_BOT_SPAWN_OPEN）"),
			       i, *Bot->GetName(), Fin.X / 100.f, Fin.Y / 100.f, OpenN0,
			       OpenN0 >= 7 ? TEXT("= そのまま")
			                   : (SpawnOpenOn == 0 ? TEXT("= 🔴 囲まれている（確かめを切ってある = 前のまま）")
			                                       : (AngUse != Ang0 ? *FString::Printf(TEXT("= 🔴 囲まれていた → 環の上で %+.2f rad（%.1fm）ずらした（そこは %d/12）"), AngUse - Ang0, FMath::Abs(AngUse - Ang0) * F1RoamRadiusM * 0.6f, OpenN)
			                                                         : TEXT("= 🔴 囲まれている・ずらす先が無い（そのまま）"))),
			       SpawnOpenOn);
		}
		UXGearBotBrain* Brain = NewObject<UXGearBotBrain>(Bot, TEXT("RoamBrain"));
		Brain->bChasePlayer = false;   // 追尾圧は Guardian の役割（HUNT は §7 の条件付き接近のみ）
		// v7.0: docs/19 §7 エージェント化（COLLECT/HUNT/FLEE + 性格 2猛/2中/2臆病）
		Brain->bAgentMode = true;
		Brain->Aggression = AgentPersona[i % 6][0];
		Brain->Greed = AgentPersona[i % 6][1];
		Brain->Caution = AgentPersona[i % 6][2];
		Brain->RegisterComponent();
		Brain->InitBot(i, 4242, FVector::ZeroVector, F1RoamRadiusM);
		UE_LOG(LogTemp, Log, TEXT("[MOB] agent#%d persona 猛=%.2f 欲=%.2f 臆=%.2f"),
		       i, Brain->Aggression, Brain->Greed, Brain->Caution);
	}


	// ---- v35 セムテックス（docs/35 §1）: 候補スポット群から決定論選択・同時 SMTX_MaxField ----
	// 🔴 v52 §1（不具合58 の真因是正 / docs/51）: 旧実装は **F-1 の中立リング r=80m 固定**だった。
	//   F-2 サーキットの走路は r=100〜140m（LOOP_A 120 ± 幅 40/2）なので、r=80 は**走路の内側の
	//   空白ヴォイド**。[ITEM-MAP] 実測 = 全 9 個が走路中心から 40〜63m 外（埋没 0・不可視 0 =
	//   「湧いて見えている」から census は ✅ を出し続けた）。3 版見つからなかったのはこのため。
	//   → スポットは**走路の幾何そのもの**（XGLoopPointM = 中心線の弧長パラメトライズ）から作る。
	//   周長を 6 等分し、走行ラインを塞がないよう法線方向へ縁寄りオフセット（左右交互）。
	SmtxSpots.Empty();
	{
		const float Perim = XGLoopPerimM();
		for (int32 i = 0; i < 6; ++i)
		{
			const float S = Perim * (float(i) + 0.5f) / 6.f;
			const FVector2D P = XGLoopPointM(S);
			const FVector2D Pn = XGLoopPointM(S + 2.f);
			const FVector2D Tg = (Pn - P).GetSafeNormal();
			const FVector2D Nm(-Tg.Y, Tg.X);            // 走路の法線（左手）
			const float Off = ((i % 2) ? -1.f : 1.f) * V52::ItemLaneOffM;
			const FVector2D Q = P + Nm * Off;
			SmtxSpots.Add(FVector(Q.X * M2CM, Q.Y * M2CM, 0.f));
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[ITEM-MAP] スポット生成 v52: 走路中心線の周長 %.0fm を 6 等分 ± 縁寄り %.0fm "
		            "（旧 = F-1 中立リング r=80m 固定 = 不具合58 の真因）"),
		       Perim, V52::ItemLaneOffM);
	}
	// 🔴 v48 §5（Ric「少なすぎる」）: 配分 = セムテックス 3 / 加速 2 / ネット 2 / マッシュ 2。
	//   スポットは中立リング r=80（狩場ローテの管轄内湧きと地理的に対比 = アイテムは避難先）
	for (int32 i = 0; i < V48::SmtxCount; ++i)
	{
		SpawnSemtexPickup();
	}
	for (int32 i = 0; i < V44::ItemMaxBoost; ++i) { SpawnItemPickupKind(0); }
	for (int32 i = 0; i < V44::ItemMaxNet; ++i)   { SpawnItemPickupKind(1); }
	for (int32 i = 0; i < V48::MashCount; ++i)    { SpawnItemPickupKind(2); }
}

// 🔴 v44 §6 → v48 §5: アイテム湧き 3 種（同スポット方式・位相 +15°。kind: 0=加速 / 1=ネット / 2=マッシュ）
void AXGearF1GameMode::SpawnItemPickup(bool bBoost)
{
	SpawnItemPickupKind(bBoost ? 0 : 1);   // 後方互換の転送（旧呼び出し面の維持）
}

void AXGearF1GameMode::SpawnItemPickupKind(int32 Kind)
{
	if (SmtxSpots.Num() == 0)
	{
		return;
	}
	const int32 N = SmtxSpots.Num();
	const FVector Base = SmtxSpots[ItemSpotIdx++ % N];
	// 🔴 v52 §1: 旧「極座標 +15° 回転」は**円形フィールド前提**（走路上の点を原点まわりに回すと
	//   走路から外れる = [ITEM-MAP] 実測で 1 個だけ走路外に残っていた原因）。
	//   → 別席は**走路の弧長方向**へずらす（幾何に沿う = 走路上を保つ）。
	const FVector2D B2(Base.X / M2CM, Base.Y / M2CM);
	const FVector2D Seat = XGLoopPointM(XGLoopNearestSM(B2) + V52::ItemSeatGapM);
	// 元スポットの縁寄りオフセット（法線成分）を引き継ぐ
	const FVector2D Cn = XGLoopPointM(XGLoopNearestSM(B2));
	const FVector2D OffV = B2 - Cn;
	FVector Loc((Seat.X + OffV.X) * M2CM, (Seat.Y + OffV.Y) * M2CM, Base.Z);
	FHitResult Hit;
	const FVector Up = Loc + FVector(0, 0, 100.f * M2CM);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Up, Up - FVector(0, 0, 300.f * M2CM),
	                                         ECC_WorldStatic))
	{
		Loc = Hit.Location + FVector(0, 0, 30.f);   // v47 §7: 0.5m 箱の接地（底 ≈5cm）
	}
	// 🔴 v162 §2a（docs/70 §1）: **フィールドアイテムを出さない**（品質理由の保留）。
	//   資産（ITEM_BOOST_01 / ITEM_NET_01）もこの関数も残している。参照だけ外した。
	//   ⚪ `xgear.FieldItems 1` で戻る。
	if (GXGearFieldItems == 0)
	{
		UE_LOG(LogTemp, Log,
		       TEXT("[ITEM] v162 §2a 保留中のため湧かせない（xgear.FieldItems 1 で戻る / docs/70 §1）"));
		return;
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (AXGearItemPickup* I = GetWorld()->SpawnActor<AXGearItemPickup>(
			AXGearItemPickup::StaticClass(), Loc, FRotator::ZeroRotator, SP))
	{
		const EXGearItemKind K = (Kind == 0) ? EXGearItemKind::Boost
		                         : (Kind == 1) ? EXGearItemKind::Net : EXGearItemKind::Mash;
		I->SetKind(K);
		// 🔴 v62-12 §4（Ric 裁定）: 加速 / ネットは**空中の的**として出す（撃つ → 落ちる → 拾う）。
		//   マッシュ・セムテックスは保持アイテムなので従来どおり地面に置く（文法を混ぜない）。
		//   診断の結論 = 地面の 0.5m 箱（z=30cm）は v62-8 の暗さで**在っても見つからない**
		//   （census は「在る」と「可視フラグ」しか見ておらず、見つけられるかを測っていなかった）。
		if (Kind == 0 || Kind == 1)
		{
			I->MakeAirborne(Loc.Z);
		}
		I->OnItemPicked.BindLambda([this, Kind]()
		{
			// v48: (時刻, 種) を素直に持つ（旧 = 符号エンコードの 2 種制限を廃止）
			ItemRespawnQ.Add(TPair<double, int32>(
				GetWorld()->GetTimeSeconds() + V48::ItemRespawnSec, Kind));
		});
		static const TCHAR* KindName[3] = {TEXT("加速"), TEXT("ネット"), TEXT("マッシュ")};
		UE_LOG(LogTemp, Warning, TEXT("[ITEM] 湧き %s (%.0f, %.0f)（ショーケース文法 / v48 配分）"),
		       KindName[Kind], Loc.X / M2CM, Loc.Y / M2CM);
	}
}

void AXGearF1GameMode::SpawnSemtexPickup()
{
	if (SmtxSpots.Num() == 0)
	{
		return;
	}
	const FVector Spot = SmtxSpots[SmtxSpotIdx++ % SmtxSpots.Num()];
	// 地面へ吸着（地面に転がる = turf ball との差別化 docs/35 §4: 場所・高さ・光のリズム）
	FHitResult Hit;
	FVector Loc = Spot + FVector(0, 0, 100.f * M2CM);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Loc, Loc - FVector(0, 0, 300.f * M2CM),
	                                         ECC_WorldStatic))
	{
		Loc = Hit.Location + FVector(0, 0, SMTX_BodySpanM * 0.5f * M2CM);
	}
	else
	{
		Loc = Spot + FVector(0, 0, SMTX_BodySpanM * 0.5f * M2CM);
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (AXGearSemtexPickup* S = GetWorld()->SpawnActor<AXGearSemtexPickup>(
			AXGearSemtexPickup::StaticClass(), Loc, FRotator::ZeroRotator, SP))
	{
		++XGearSmtx::Stats().Spawned;
		S->OnSemtexPicked.BindLambda([this]()
		{
			SmtxRespawnAt.Add(GetWorld()->GetTimeSeconds() + SMTX_RespawnSec);
		});
		// 🔴 v50.1 不具合57（恒久ゲート）: ロードされたレベル名 = 正典（XGear_F2）を毎起動主張。
		//   マップの無断切り替え（既定残置・指示文の劣化・エディタ起動残し）を構造的に禁止する。
		//   考古用の --field f1 実行では意図どおり 🔴 が出る（= 非正典であることの明示）
		{
			FString MapName = GetWorld()->GetMapName();
			MapName.RemoveFromStart(GetWorld()->StreamingLevelsPrefix);
			const bool bCanonMap = MapName.Contains(TEXT("XGear_F2"));
			// 🔴 v196 §2: PRACTICE のステージ選択で**意図して**開いた過去ステージは 🔴 ではなく ⚪（黙らせない・名指しする）
			extern bool XGearPracStageOpened();
			const bool bPracStage = !bCanonMap && XGearPracStageOpened();
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] レベル名検査 v50.1: %s %s（正典 = XGear_F2 / docs/25・§2.0b）"),
			       *MapName,
			       bCanonMap ? TEXT("✅ 正典")
			       : bPracStage ? TEXT("⚪ 過去ステージ（PRACTICE のステージ選択で意図して開いた = v196 §2 / 試合には入らない）")
			                    : TEXT("🔴 非正典マップ — 不具合57 の型（無断切替の禁止）"));
		}

		UE_LOG(LogTemp, Warning, TEXT("[SMTX] 湧き (%.0f, %.0f)（明滅・無彩色 = 拾えるもの）"),
		       Loc.X / M2CM, Loc.Y / M2CM);
	}
}

FString AXGearF1GameMode::CurrentZone() const
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* P = PC ? PC->GetPawn() : nullptr;
	if (!P)
	{
		return TEXT("N");
	}
	static const TCHAR* Names[] = {TEXT("A"), TEXT("B"), TEXT("C")};
	const float Angles[] = {90.f, 210.f, 330.f};   // XGearTuning F1 節 / f1_slots.py と同値
	// 不具合30 の横展開: 本数を**配列から算出**する（ゾーンを足しても壊れない）
	static_assert(UE_ARRAY_COUNT(Names) == UE_ARRAY_COUNT(Angles), "ゾーン名と角度の本数が一致しない");
	for (int32 i = 0; i < UE_ARRAY_COUNT(Names); ++i)
	{
		const FVector C(F1JrCenterDistM * FMath::Cos(FMath::DegreesToRadians(Angles[i])) * M2CM,
		                F1JrCenterDistM * FMath::Sin(FMath::DegreesToRadians(Angles[i])) * M2CM, 0.f);
		if (FVector::Dist2D(P->GetActorLocation(), C) / M2CM <= F1JrRadiusM)
		{
			return Names[i];
		}
	}
	return TEXT("N");
}

void AXGearF1GameMode::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("F1GameMode.Tick");
	// 🔴 v123 / docs/66 §3: 確認部屋の的（試合には入っていないので Tick の冒頭で面倒を見る）
	TickFunnel(DeltaSeconds);   // 🔴 v145 §1
	TickPracticeRoom(DeltaSeconds);
	Super::Tick(DeltaSeconds);   // SessionT 積算 + 60s 中間サマリ + 終了画面（不具合16）
	// 🔴 v197 §1b: [STALL] 集計（30s ごと・全機体。個別のエピソードは Pawn が出す）
	StallSumT -= DeltaSeconds;
	if (StallSumT <= 0.f)
	{
		StallSumT = 30.f;
		int32 NP = 0, NEp = 0, NCon = 0, NTer = 0, NWall = 0;
		float IdleSum = 0.f;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			++NP; NEp += It->StallN; NCon += It->StallNContact; IdleSum += It->StallIdleT;
			NTer += It->StallNTerrain; NWall += It->StallNWall;
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[STALL] 集計 t=%.0fs ｜ 機体 %d ｜ 引っかかり **%d 回**（接触あり %d / 接触なし %d）"
		            " ｜ 分類: **地形の坂・段差 %d** / 壁（垂直面）%d / 不明 %d ｜ 参考: 意図の停止 のべ %.0fs（数えない）"),
		       GetWorld()->GetTimeSeconds(), NP, NEp, NCon, NEp - NCon, NTer, NWall, NEp - NTer - NWall, IdleSum);
	}
	// ══════ 🔴 v197 §2: [EVO-GAUGE] 集計（30s ごと）+ 執行リグ（陰性対照）══════
	{
		extern float GXGearEvoKillTest;
		extern int32 GXGearEvoGaugeOn;
		if (GXGearEvoGaugeOn != 0 && GXGearEvoKillTest > 0.f && !bEvoKillDone
		    && GetWorld()->GetTimeSeconds() >= GXGearEvoKillTest)
		{
			bEvoKillDone = true;
			AXGearPawn* Victim = nullptr;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				if (!It->IsPlayerControlled() && !It->IsDying() && !It->IsImmune() && It->EvoGaugeSec > 0.f)
				{
					Victim = *It;
					break;
				}
			}
			if (Victim)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[EVO-GAUGE] リグ: %s を執行経路で殺す（ゲージ %.1fs / 段 %d）— 他の bot のゲージは 0 に戻らないこと（陰性対照）"),
				       *Victim->GetName(), Victim->EvoGaugeSec, Victim->EvoStage);
				Victim->ExecuteKill(nullptr, TEXT("v197 リグ"));
			}
			else
			{
				UE_LOG(LogTemp, Error, TEXT("[EVO-GAUGE] 🔴 リグ: 殺せる bot が無い（測定できない）"));
			}
		}
		EvoSumT -= DeltaSeconds;
		if (EvoSumT <= 0.f && GXGearEvoGaugeOn != 0)
		{
			EvoSumT = 30.f;
			int32 NP = 0, NS[4] = {0, 0, 0, 0}, NRes = 0;
			float GMin = 1e9f, GMax = -1e9f;
			FString Arr3;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				++NP; ++NS[FMath::Clamp(It->EvoStage, 1, 3)];
				NRes += It->EvoGaugeResets;
				GMin = FMath::Min(GMin, It->EvoGaugeSec); GMax = FMath::Max(GMax, It->EvoGaugeSec);
				if (It->EvoStage3At >= 0.f) { Arr3 += FString::Printf(TEXT("%s:%.0f "), *It->GetName(), It->EvoStage3At); }
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVO-GAUGE] 集計 t=%.0fs ｜ 機体 %d ｜ 段1 %d / 段2 %d / 段3 %d ｜ ゲージ min %.0f / max %.0f s"
			            " ｜ 執行リセット %d 回 ｜ 段3 到達 t: %s"),
			       GetWorld()->GetTimeSeconds(), NP, NS[1], NS[2], NS[3],
			       NP ? GMin : 0.f, NP ? GMax : 0.f, NRes, Arr3.IsEmpty() ? TEXT("(無し)") : *Arr3);
		}
	}
	TickRelic(DeltaSeconds);   // 🔴 v198 §1: RELIC の出現・再出現・集計
	TickKnockRig(DeltaSeconds);   // 🔴 v199 §1 リグ（xgear.KnockTest）
	TickRouteWalk(DeltaSeconds);  // 🔴 v199 §3 リグ（xgear.F1RouteWalk）
	TickTowerMotion();            // 🔴 v199 §3: 尖塔 RELIC の静止の実測（F-1 のみ・1 回）
	TickTowerShot();              // 🔴 v199 §3 リグ（xgear.F1TowerShot）
	TickBoostRig(DeltaSeconds);   // 🔴 v199 §2 リグ（xgear.BoostTest）
	if (bSessionEnded)
	{
		// 🔴 v188 §1: 試合が終わった**その 1 回**だけ死の経路を全数で出す
		//   （ルナ由来 0 件を、他の経路が起きている分母の上で主張する）
		if (!bDeathCensusDone)
		{
			bDeathCensusDone = true;
			LunaDeathCensus(TEXT("試合終了"));
			LunaReadTable(TEXT("試合終了"));
		}
		return;   // 終了画面中はゾーン集計を止める（表示中のサマリと数字がズレないように）
	}

	// v35 セムテックス再湧き（拾得から SMTX_RespawnSec / docs/35 §1）
	// 🔴 v44 §6: アイテム再湧き（符号 = 種: + 加速 / − ネット）
	for (int32 i = ItemRespawnQ.Num() - 1; i >= 0; --i)
	{
		if (GetWorld()->GetTimeSeconds() >= ItemRespawnQ[i].Key)
		{
			const int32 K = ItemRespawnQ[i].Value;
			ItemRespawnQ.RemoveAt(i);
			SpawnItemPickupKind(K);
		}
	}
	for (int32 i = SmtxRespawnAt.Num() - 1; i >= 0; --i)
	{
		if (GetWorld()->GetTimeSeconds() >= SmtxRespawnAt[i])
		{
			SmtxRespawnAt.RemoveAt(i);
			SpawnSemtexPickup();
		}
	}

	// ---- lookdev 汎用ホールド（配置検品用スクショ治具） ----
	// ══════ 🔴 v149 §4: **框に入れる器**（汎用・一回限りにしない）══════
	//   3 版連続で「カメラが対象を框に入れられない」ために実写が撮れなかった。
	//   → **対象を名前で指定すると、製品カメラの框に入る**器にする。
	//   使い方:  /  / （秒を足すと待ってから）
	if (!GXGearFrameOn.IsEmpty() && !bFrameOnDone)
	{
		TArray<FString> Fp;
		GXGearFrameOn.Replace(TEXT("\""), TEXT("")).ParseIntoArray(Fp, TEXT(";"), true);
		const FString Who = Fp.Num() ? Fp[0].TrimStartAndEnd() : FString();
		const float At = (Fp.Num() >= 2) ? FCString::Atof(*Fp[1]) : 0.f;
		// 🔴 v150: 確認部屋では SessionTime() が 0 のまま（試合ではないので進まない）。
		//   そのまま待つと**永久に発火しない**。部屋では実時刻で待つ。
		const bool bPracNow = ShellActor && ShellActor->IsPracticeLive();
		const float NowT = bPracNow ? GetWorld()->GetTimeSeconds() : SessionTime();
		if (NowT >= At)
		{
			FVector Tgt = FVector::ZeroVector;
			float SpanM2 = 2.f;
			bool bFound = false;
			if (Who == TEXT("rift"))
			{
				if (bRiftOpen) { Tgt = RiftCenterW; SpanM2 = V134::RiftRadiusM * 2.f; bFound = true; }
			}
			else if (Who == TEXT("gold"))
			{
				// 🔴 v151 §1.5: **いちばん大きい金色**を選ぶ（最初に見つけたものではない）。
				//   最初の 1 体だと 1.35m の蜘蛛が当たり、Ric の参照画（2.6m の SENTRY）と
				//   **別の個体を比べる**ことになっていた（実測で踏んだ）。
				float BestSpan = -1.f;
				for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
				{
					if (!Mi->IsGolden() || Mi->MobState == EMobState::Dead) { continue; }
					const float Sp = Mi->GameplaySpanM();
					if (Sp > BestSpan)
					{
						BestSpan = Sp; Tgt = Mi->GetActorLocation(); SpanM2 = Sp; bFound = true;
					}
				}
			}
			else if (Who == TEXT("phoenix"))
			{
				for (TActorIterator<AXGearPhoenix> Pi(GetWorld()); Pi; ++Pi)
				{
					Tgt = Pi->GetActorLocation(); SpanM2 = 3.f; bFound = true; break;
				}
			}
			if (bFound)
			{
				bFrameOnDone = true;
				// 画角に**その対象が占める**距離（差し渡しの 3 倍 = 框に収まり、小さすぎない）
				// ══════ 🔴 v150: 框の決め方を **「縁が框に入る距離」** へ ══════
				//   v149 は「外接球が収まる距離」（差し渡し ×3）で決めていた。
				//   これは**正面から見る物**には正しいが、**地面の穴**には誤り:
				//   カメラは -65° の見下ろしなので、遠いほど穴は**潰れて線になる**。
				//   実測 = 40m では読めず、15m でも読めなかった（v139 と同じ型）。
				//   → 🔴 **縁の左右が画角に収まる最小の距離**を求める。
				//      水平画角の半分 ≒ 45°（FOV 90）なので、半径 r の縁が収まるには
				//      d ≧ r / tan(45°) = r。余裕 1.25 を掛け、穴には**それ以上寄らない**。
				const float RimR = SpanM2 * 0.5f;
				const float DistM = (Who == TEXT("rift"))
					? FMath::Clamp(RimR * 1.25f, 6.f, 18.f)   // 穴 = 縁が収まる最小側
					// 🔴 v151 §1.5: 2.6m の体を 8m から見ると**カメラが中に入る**（実測）。
					//   参照画（Ric）は体の 6 倍ほど離れた位置から撮られている。
					: FMath::Clamp(SpanM2 * 6.0f, 12.f, 40.f);
				APlayerController* FPC = GetWorld()->GetFirstPlayerController();
				if (AXGearPawn* FP = FPC ? Cast<AXGearPawn>(FPC->GetPawn()) : nullptr)
				{
					const FVector Back = FVector(-1.f, -0.35f, 0.f).GetSafeNormal2D();
					const FVector Pos = Tgt - Back * DistM * M2CM;
					const float Yaw = (Tgt - Pos).Rotation().Yaw;
					FP->SetActorRotation(FRotator(0.f, Yaw, 0.f));
					FP->DebugHoldAt(FVector(Pos.X, Pos.Y, 300.f), 10.f);
					UE_LOG(LogTemp, Warning,
					       TEXT("[FRAMEON] 🔴 **%s** を框に入れた t=%.0fs ｜ 対象 (%.0f,%.0f)m / "
					            "差し渡し %.1fm → 距離 %.0fm / yaw %.0f°（製品カメラ）"),
					       *Who, NowT, Tgt.X / M2CM, Tgt.Y / M2CM, SpanM2, DistM, Yaw);
				}
			}
			else if (NowT > At + 30.f)
			{
				bFrameOnDone = true;
				UE_LOG(LogTemp, Error,
				       TEXT("[FRAMEON] 🔴 **%s** が見つからない（t=%.0fs まで待った）"
				            " — 対象が場に居ないか、名前が違う"), *Who, NowT);
			}
		}
	}

	if (!GXGearHoldAt.IsEmpty() && !bHoldAtDone)
	{
		if (HoldAtStartReal < 0.0)
		{
			HoldAtStartReal = FPlatformTime::Seconds();
		}
		TArray<FString> Pt;
		GXGearHoldAt.Replace(TEXT("\""), TEXT("")).ParseIntoArray(Pt, TEXT(";"), true);
		if (Pt.Num() >= 4 && FPlatformTime::Seconds() - HoldAtStartReal >= FCString::Atof(*Pt[0]))
		{
			bHoldAtDone = true;
			APlayerController* HPC = GetWorld()->GetFirstPlayerController();
			if (AXGearPawn* HP = HPC ? Cast<AXGearPawn>(HPC->GetPawn()) : nullptr)
			{
				const float Hold = Pt.Num() >= 5 ? FCString::Atof(*Pt[4]) : 8.f;
				HP->SetActorRotation(FRotator(0.f, FCString::Atof(*Pt[3]), 0.f));
				HP->DebugHoldAt(FVector(FCString::Atof(*Pt[1]) * M2CM,
				                        FCString::Atof(*Pt[2]) * M2CM, 300.f), Hold);
			}
		}
	}

	// v33 リグ: RoamBots 上書きは -ExecCmds の cvar 適用が BeginPlay より**後**のため、
	// 初回 Tick で適用する（他リグが全て Tick 読みなのと同じ理由）。既定 -1 = 何もしない
	if (!bRoamBotsApplied)
	{
		bRoamBotsApplied = true;
		if (GXGearRoamBots >= 0)
		{
			int32 Removed = 0;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				if (!It->IsPlayerControlled() && Removed < F1RoamBotCount - GXGearRoamBots)
				{
					It->Destroy();
					++Removed;
				}
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[F1] リグ: RoamBots %d（%d 体を除去 — turf 空砲/PE 照射の孤立窓）"),
			       GXGearRoamBots, Removed);
		}
		if (GXGearGTExtraBots > 0)
		{
			// 🔴 L-C 段 C: 計測のリグ（BeginPlay の徘徊機体と同じ作り）。輪を 2 つ目・3 つ目へ広げて置く
			FActorSpawnParameters SPx;
			SPx.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
			int32 Added = 0;
			for (int32 i = 0; i < GXGearGTExtraBots; ++i)
			{
				const int32 Idx = F1RoamBotCount + i;
				const float Ang = 2.f * PI * i / FMath::Max(1, GXGearGTExtraBots) + 0.9f;
				const float Rm = F1RoamRadiusM * ((i % 2) ? 0.45f : 0.75f);
				const FVector Loc = FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.f) * Rm * M2CM + FVector(0.f, 0.f, 150.f);
				AXGearPawn* Bot = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(), Loc, FRotator::ZeroRotator, SPx);
				if (!Bot) { continue; }
				Bot->bCanPickup = true;
				Bot->ApplyGearScale(V9GearScale);
				UXGearBotBrain* Brain = NewObject<UXGearBotBrain>(Bot, TEXT("RoamBrain"));
				Brain->bChasePlayer = false;
				Brain->bAgentMode = true;
				Brain->Aggression = AgentPersona[Idx % 6][0];
				Brain->Greed = AgentPersona[Idx % 6][1];
				Brain->Caution = AgentPersona[Idx % 6][2];
				Brain->RegisterComponent();
				Brain->InitBot(Idx, 4242, FVector::ZeroVector, F1RoamRadiusM);
				++Added;
			}
			int32 NPawnNow = 0;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It) { ++NPawnNow; }
			UE_LOG(LogTemp, Warning, TEXT("[GTPROBE-RIG] 計測のリグ: 徘徊機体を %d 体足した（xgear.GTProbeExtraBots %d）→ 機体 計 %d 体。🔴 名簿の外 = このランはゲートに使わない"),
			       Added, GXGearGTExtraBots, NPawnNow);
		}
	}
	// v34 §5 是正: 起動 0 ゲートを「実態」でも数える。v33 の [SESSION] 行は SEED 配置数のみで、
	// 開始 6 秒の執行ドロップ（不具合38 = 捕食選定の即処刑）を見なかった。
	// 「開始時のフィールドに箱がない」をスポーン保護明けの t=10 に実測で主張する
	// SESSIONTIME-OK: 試合専用（確認部屋では意味を持たない）
	if (!bOrbCensusDone && SessionTime() >= 10.f)
	{
		bOrbCensusDone = true;
		int32 NSeed = 0, NDrop = 0, NRain = 0, NElse = 0;
		for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
		{
			if (It->SpawnTag == TEXT("SEED")) { ++NSeed; }
			else if (It->SpawnTag == TEXT("DROP")) { ++NDrop; }
			else if (It->SpawnTag == TEXT("RAIN")) { ++NRain; }
			else { ++NElse; }
		}
		// 🔴 v45.1（裁定 案B）: クリスタル拾得も数える。v44 のこのゲートは AXGearOrb しか見ておらず、
		//   レベル配置クリスタル 75 個が居ても「semtex 以外 0 ✅」を出していた（ゲートが
		//   「Ric が見る量」を測れていない = v40 §0 と同型）。撤去の機械証明はこの合算が担う。
		int32 NCry = 0, NShard = 0;
		for (TActorIterator<AXGearPickup> Pi(GetWorld()); Pi; ++Pi)
		{
			(Pi->bShard ? NShard : NCry)++;
		}
		const int32 NAll = NSeed + NDrop + NRain + NElse + NCry;
		// 🔴 v49 §2（不具合56）: 検査の**両側化** — 「以外が 0」（上限）だけでなく
		//   「**4 種が実在する**」（下限 ≥ 設計値）を毎起動判定。下限だけの検査 = docs/13 §12 の違反類型。
		{
			int32 NSm = 0, NBo = 0, NNe = 0, NMa = 0;
			for (TActorIterator<AXGearSemtexPickup> Si2(GetWorld()); Si2; ++Si2) { ++NSm; }
			for (TActorIterator<AXGearItemPickup> Ii2(GetWorld()); Ii2; ++Ii2)
			{
				switch (Ii2->Kind())
				{
				case EXGearItemKind::Boost: ++NBo; break;
				case EXGearItemKind::Net:   ++NNe; break;
				case EXGearItemKind::Mash:  ++NMa; break;
				}
			}
			// ══════ 🔴 v163 §3: **削除した機能を要求していたゲート**（2 件目）══════
			//   v162 でフィールドアイテムを保留した結果、この検査は毎起動
			//   「🔴 不足 — 湧きが実っていない」を出すようになっていた。
			//   正しい実装で ❌ が出続けるゲートは、やがて誰も読まなくなる。
			//   🔴 消さずに**期待値を切り替える**（保留中は 0 が正しい / docs/70 §3b.3 と同型）。
			//   semtex は保留していないので下限の要求は不変。
			const bool bItemsOn = (GXGearFieldItems != 0);
			const int32 ExBo = bItemsOn ? V44::ItemMaxBoost : 0;
			const int32 ExNe = bItemsOn ? V44::ItemMaxNet : 0;
			const int32 ExMa = bItemsOn ? V48::MashCount : 0;
			// ══════ 🔴 v164 §1: semtex 2/3 の名指し = **退行ではなく露出、かつ計器側の欠陥** ══════
			//   実測: `[SMTX] 湧き` は **3 行**出ている。供給は足りている。
			//   t=10 の census が 2 を見たのは、**その間に 1 個 bot が拾った**ため。
			//   = 生存数という**減る量**を「供給されたか」の証拠に使っていた（§5.39 と同型）。
			//   → **湧いた数（単調増加）**で判定し、生存数は情報として併記する。
			const int32 NSmSpawned = XGearSmtx::Stats().Spawned;
			const bool bOkCnt = NSmSpawned >= V48::SmtxCount
				&& (bItemsOn ? (NBo >= ExBo && NNe >= ExNe && NMa >= ExMa)
				             : (NBo == 0 && NNe == 0 && NMa == 0));
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] アイテム実在（両側・v49 §2 / v163 §3 期待値切替 / v164 §1 供給で判定）: "
			            "semtex 湧き **%d**/%d（生存 %d = 差は拾われた分）"
			            " 加速 %d/%d ネット %d/%d マッシュ %d/%d ｜ 状態=%s %s"),
			       NSmSpawned, V48::SmtxCount, NSm, NBo, ExBo, NNe, ExNe, NMa, ExMa,
			       bItemsOn ? TEXT("フィールドアイテム有効")
			                : TEXT("🔴 v162 で保留中（期待 0 / xgear.FieldItems 1 で戻る）"),
			       bOkCnt ? TEXT("✅ 期待どおり")
			              : TEXT("🔴 期待と食い違う"));
			// 🔴 v52 §1（不具合58・3 版連続）: **三側化** — 数（両側）に加えて
			//   「**行ける・見える**」を毎起動主張する。両側検査は「湧いた個体」を数えるだけで
			//   **座標を一度も見ていなかった**（= Ric が会えない理由を検査が持っていない）。
			//   到達可能性 = 走路中心線からの距離 ≤ 幅の半分（F2_LoopW/2）。
			ItemReachAudit(TEXT("t=10 三側"));
		}
		// 🔴 v44 §4: t=0 の正 = 「semtex 以外の拾得物 0」を [FEAT] ゲート化（散乱の再発検知を常設）
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] t=10 拾得物ゲート v44 §4+v45.1+v48 §5: 承認 4 種以外 %d 個（内クリスタル %d・シャードは執行痕で対象外 %d）%s"),
		       NAll, NCry, NShard,
		       NAll == 0 ? TEXT("✅ = 0（開始時の正 = セムテックス/加速/ネット/マッシュの 4 種のみ）")
		                 : TEXT("🔴 散乱あり — クリスタル>0 なら撤去漏れ（裁定 案B）/ 粒>0 なら開始保護を確認"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[SESSION] t=10 実態 census: 残骸粒 %d 個（SEED %d / DROP %d / RAIN %d / 他 %d）"
		            "%s ※ v38 §3: 巨大光球は撤廃（粒 = %.2fm 球・点光なし）"),
		       NAll, NSeed, NDrop, NRain, NElse,
		       NAll == 0 ? TEXT("✅ 開始時のフィールドは空（v34 §5 ゲート）")
		                 : TEXT("🔴 開始時に箱がある — 不具合38 系の再発を疑う（上のログでソース特定）"),
		       DEBRIS_RadiusM);
	}
	TickSessionV12(DeltaSeconds);   // v12: フェーズ / 弦封鎖 / 管轄拡大 / ラップ
	TickBlackout(DeltaSeconds);     // v14 C-1: 停電（v31: 消灯1 60s 固定 + スケジューラ要求）
	TickKing(DeltaSeconds);         // v18 王: 触手（管轄拡大の身体）+ 視線（常に 1 位を追う）
	TickGateKing(DeltaSeconds);     // v20 王: 天の扉（v31: 60s = 消灯1 と同時）
	TickEye(DeltaSeconds);          // v25 王: 目（扉の奥に現れ 1 位を注視）
	TickPulse(DeltaSeconds);        // v20 王: 管轄の床が呼吸する（M-2）
	if (!bKingReign) { TickThrall(DeltaSeconds); }   // v21 王: 終盤に PE/徘徊機体が取り込まれる（M-3）
	TickEvents(DeltaSeconds);       // v31 タスク4: 割り込み事件スケジューラ（[EVENT]）
	TickPressure(DeltaSeconds);     // v31 タスク5: 無圧時間率（計測のみ / [PRESSURE]）
	TickV43(DeltaSeconds);          // 🔴 v43: 三幕の生態 + ラストゴールド + [ECON]（docs/43 §2）
	TickRingClosure(DeltaSeconds);  // 🔴 v62 §3: 外縁封鎖（4:00 出現 → 3 段縮小 → 5:00 最小 → 降臨）
	TickCrownbearer(DeltaSeconds);  // 🔴 v73 docs/62 §3: 中ボス 冠持ち（2:00〜3:00）
	TickKingBoss(DeltaSeconds);
	TickKingRift(DeltaSeconds);        // 🔴 v134 docs/67 §3.2 亜空間
	TickKingOnslaught(DeltaSeconds);   // 🔴 v134 docs/67 §3.3 猛攻     // 🔴 v62 §4: 王の降臨（5:00 = ラストゴールド置換 → ボス戦 → 6:00 帰還）
	if (!bKingReign)   // 王の治世中は PE/Guardian の生態を止める（フィールドから退去 = docs/58 §4a）
	{
		TickNests(DeltaSeconds);        // 🔴 v49 §3b: 巣の収斂（1:30 這い → 4:00 統合・[NEST]）
		TickActivePE(DeltaSeconds);     // 🔴 v52 §2: 活性 PE（第二幕から 1〜3 体・[ACTIVE]）
	}
	// v52 §1: アイテム到達可能性の時系列監査（20s・地図の素）
	if (SessionTime() > 0.f)
	{
		ItemMapT -= DeltaSeconds;
		if (ItemMapT <= 0.f)
		{
			ItemMapT = 20.f;
			ItemReachAudit(*FString::Printf(TEXT("t=%.0fs"), SessionTime()));
		}
	}
	TickNestEscape(DeltaSeconds);   // v49 §2b.2: 脱出可能性リグ（xgear.NestEscapeTest）
	TickPodTest(DeltaSeconds);      // v49 §6: ポッド帳簿リグ（xgear.PodTest）
	TickHoundTest(DeltaSeconds);    // v58.1: HELLHOUND 沈静リグ（xgear.HoundTest）
	TickLidShot(DeltaSeconds);      // v55 §1e: 蓋の実写リグ（xgear.LidShot）
	TickRiftPixel(DeltaSeconds);    // 🔴 v161 §5: 距離×画素の実写リグ（xgear.RiftPixel）
	TickMarkShot(DeltaSeconds);     // 🔴 v164 §3: MARKED の画素リグ（xgear.MarkShot）
	TickColorRead(DeltaSeconds);    // 🔴 v180 §1: 暗所で識別色が読めるか（xgear.ColorRead）
	XGearLook::TickWorld(GetWorld(), DeltaSeconds);   // 🔴 v201: 光源の類ごとの SpecularScale + census
	XGearLook::TickProbe(this, DeltaSeconds);         // 🔴 v201 §1: 切り分けリグ（xgear.LookProbe）
	// ══════ 🔴 v162 §2a: **戻すスイッチを本当に効く形にする** ══════
	//   フィールドアイテムの初期配置は t=0（GameMode 初期化）で走るが、
	//   `-ExecCmds` はその**後**に適用される。実測: 抑止ログ 7 件が全て同一ミリ秒 =
	//   `xgear.FieldItems 1` を渡しても一度も戻せていなかった。
	//   docs/70 は「CFG で戻せること」を要件にしているので、**戻せないスイッチは未完成**。
	//   → 有効化されていて、まだ一度も置いていなければ、ここで 1 回だけ置く。
	if (GXGearFieldItems != 0 && !bItemsRestoreDone)
	{
		bItemsRestoreDone = true;
		for (int32 i = 0; i < V44::ItemMaxBoost; ++i) { SpawnItemPickupKind(0); }
		for (int32 i = 0; i < V44::ItemMaxNet; ++i)   { SpawnItemPickupKind(1); }
		for (int32 i = 0; i < V48::MashCount; ++i)    { SpawnItemPickupKind(2); }
		UE_LOG(LogTemp, Warning,
		       TEXT("[ITEM] 🔴 v162 §2a 復帰: xgear.FieldItems=1 を検知して配置し直した"
		            "（加速 %d / ネット %d / マッシュ %d）"),
		       V44::ItemMaxBoost, V44::ItemMaxNet, V48::MashCount);
	}
	TickDebrisShot(DeltaSeconds);   // v56 §3: 粒の実写リグ（xgear.DebrisShot）
	TickMarkedLife(DeltaSeconds);   // v58 §1: マークの生涯（視線の開始ゲートから独立）
	TickMarkPillar(DeltaSeconds);   // v57 §1: 標的の頭上の光柱（他者への可読）
	TickLunaLeader(DeltaSeconds);   // 🔴 v188 §1: ルナ = スコア 1 位の標識（docs/72 §3）
	TickStartRifts(DeltaSeconds);   // 🔴 v189 §1: 開始の亜空間出現演出（docs/72 §4）
	TickGoldPair(DeltaSeconds);     // 🔴 v192 §1: 金の実座標を読んでから機体を並べる
	// v58 §1b: プレイヤー強制捕捉リグ（Ric 条件の再現 = プレイヤー視点で実在を証明する）
	if (GXGearMarkPlayer > 0.f && GetWorld()->GetTimeSeconds() >= GXGearMarkPlayer)
	{
		GXGearMarkPlayer = 0.f;
		if (APlayerController* MpPC = GetWorld()->GetFirstPlayerController())
		{
			if (AXGearPawn* MpP = Cast<AXGearPawn>(MpPC->GetPawn()))
			{
				bGazeActive = true;
				SetMarked(MpP, TEXT("MarkPlayer リグ = プレイヤー視点の実在証明"));
			}
		}
	}
	// 🔴 v55 §2a: 粒の接地は**常設**で数える。不具合59 は「見た目の欠陥」なので、
	//   リグを回した時だけ測ると、通常ランでの退行に気づけない（v53 の [PERFFLOOR] と同じ思想）。
	DebrisAuditT += DeltaSeconds;
	if (DebrisAuditT >= 20.f)
	{
		DebrisAuditT = 0.f;
		LogDebrisGrounding(TEXT("定期"));
		LogTargetSeparation(TEXT("定期"));
	}
	TickBounty(DeltaSeconds);       // v32 §3: 賞金首（1位 60s 連続 = 隠せない金）
	TickRevengeRing();              // v32 §5: リベンジマーク（自分にしか見えない赤い細環）
	TickStealTest(DeltaSeconds);    // v32 §2: スティール検証リグ（v38 §3 で休止 = 粒化）
	TickCaptureLevTest(DeltaSeconds);   // v38 §4: 捕獲浮上の連鎖リグ（[CAPLEV] / cvar>0 のときだけ）
	TickDroneShowTest(DeltaSeconds);    // v40 §4: 複数ドローン同時浮上（遠景の色可読 + PERFW worst）
	TickWorstTest(DeltaSeconds);    // v32 §7-2: 最悪重なりリグ（[WORST] / cvar>0 のときだけ）
	TickRevengeTest(DeltaSeconds);  // v32 §5: リベンジ連鎖リグ（[REVENGE] / cvar>0 のときだけ）
	// SESSIONTIME-OK: 試合専用（確認部屋では意味を持たない）
	if (!bJurAudited && SessionTime() > 3.f)
	{
		AuditJurCoverage();         // v31 タスク2: 管轄 90m の被覆監査（起動時 1 回 / [GRD]）
	}
	// ---- 不具合27 要求4: **退行の常設検知**（「気づいたら戻っていた」を二度と起こさない）----
	//   起動から一定秒後に全機体を走査し、初期プロキシのまま残っている個体が居たら 🔴 で落とす。
	//   🔴 これは「動くこと」ではなく「**以前と同じ見た目であること**」の検査である。
	// 🔴 v165 §3: 退行監査は**どのラン構成でも**走るべき（確認部屋でも見た目は見る）。
	//   試合時計で待つと確認部屋では永久に火が点かない。実時間へ。
	if (!bProxyAudited && GetWorld()->GetTimeSeconds() > 8.f)
	{
		bProxyAudited = true;
		int32 NAll = 0, NProxy = 0;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			++NAll;
			if (It->IsProxyMesh())
			{
				++NProxy;
				It->LogGearState(TEXT("退行監査"));
			}
		}
		if (NProxy > 0)
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[GEAR] 🔴🔴 退行監査 NG: %d/%d 機が**初期プロキシ（回転する平板）のまま**")
			       TEXT(" — 不具合27 の再発。上の [GEAR] 行を CC へ"),
			       NProxy, NAll);
		}
		else
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[GEAR] 退行監査 OK: %d 機すべてが実メッシュ（初期プロキシ 0）"), NAll);
		}
	}

	// ---- 🔴 v42.1 F-2（条件② / docs/42 §3・Ric 裁定）: UI 要素の実在検査を [FEAT] ゲートへ追加 ----
	//   定期 census は t>9 に始まり **開始窓（<8s）を跨がない**ので、窓の内側（t 3〜7.5s）で 1 度だけ撮る。
	//   機体選択 UMG widget が実際にビューポートに在るかを通時に検査し、不具合27 型（UI が実行時に不在）を検出。
	//   C++ プログラム構築 = バイナリ widget なし = 「再インポートで消える」事故は原理的に起きないが、経路
	//   （CreateWidget→AddToViewport）が生きていることを製品起動時に証明する（silent に Canvas へ戻さない）。
	extern int32 GXGearInMatchGearSelect;   // 🔴 v162 §3（XGearHUD.cpp 定義）
	// ══════ 🔴 v164 §2: **測れなかった 2 行に証拠を出す** ══════
	//   `[GEARAXIS]` と `[TREE-CHK]` はゲート表に行があるのに、**それを出すコードが
	//   どこにも無かった**（全数 grep で 0 件）= 永久に「🔴 未測定」。
	//   分母に居座って網羅率を下げ、誰も読まない行になっていた。
	//   🔴 外すのではなく**実装する**（どちらも守っている法が本物だから）:
	//     GEARAXIS = 円盤禁止法（docs/13 §25）/ TREE-CHK = ツリーの整合（docs/63）
	extern int32 XGearKsKindNEff();   // 🔴 v164 §2（XGearPawn.cpp 定義）
	// 🔴 v164 §2: **SessionTime で待たない**。確認部屋はセッション時計を止めるので
	//   （docs/66「試合には入らない / セッション時計は保留」）、試合の時刻で待つと
	//   確認部屋のランでは永久に火が点かない = これこそが「未測定 3 件」の正体。
	//   ゲートの証拠は**どのラン構成でも**出ること。実時間で待つ。
	// ══════ 🔴 v166 §1: 名簿の両側（docs/72 §1）══════
	//   ① 能力が**同一**であること（撤廃できたか）
	//   ② 識別が**壊れていない**こと（機体が別々か = 誰が誰か分かるか）
	//   🔴 ②を測らずに①だけ測ると、「全員が同じ見た目」でも合格してしまう。
	// 🔴 v174: probe の無いボタンを**起動時に名指しする**（§5.43 を構造で守る）
	if (!bProbeAudited && GetWorld()->GetTimeSeconds() > 4.f)
	{
		bProbeAudited = true;
		extern void XGearPracAuditProbes(const AXGearPawn*);
		if (const APlayerController* PCp = GetWorld()->GetFirstPlayerController())
		{
			XGearPracAuditProbes(Cast<AXGearPawn>(PCp->GetPawn()));
		}
	}
	// 🔴 v175 §1: **入力なしの実速度**を座標で測り、全機同一かを見る。
	//   bot も自機も同じ関数（PollInput）を通るので、同じ計器で測れる。
	if (GetWorld()->GetTimeSeconds() > 8.f)
	{
		IdleSpdT += DeltaSeconds;
		if (IdleSpdT >= 1.0f)
		{
			IdleSpdT = 0.f;
			TArray<float> V;
			int32 NIdle = 0;
			for (TActorIterator<AXGearPawn> Pi(GetWorld()); Pi; ++Pi)
			{
				AXGearPawn* P = *Pi;
				if (!P) { continue; }
				const FVector L = P->GetActorLocation();
				const int32 Id = P->GetUniqueID();
				if (float* Prev = IdlePrevZ.Find(Id))
				{
					const float Mps = FVector::Dist2D(L, IdlePrevLoc[Id]) / M2CM;
					if (P->bIdleFwdNow) { V.Add(Mps); ++NIdle; }
				}
				IdlePrevZ.Add(Id, L.Z);
				IdlePrevLoc.Add(Id, L);
			}
			// 🔴 v175: **1 機でも出す**。bot は脳が入力を出すので、入力なしになるのは
			//   自機だけ。「2 機以上」を条件にすると、唯一起きる構成で火が点かない
			//   （docs/56 §5.43 と同じ型を自分でまた書いていた）。
			if (V.Num() >= 1)
			{
				V.Sort();
				const float Lo = V[0], Hi = V.Last(), Md = V[V.Num() / 2];
				UE_LOG(LogTemp, Warning,
				       TEXT("[IDLE-FWD] 入力なしで前進 **%d 機** ｜ 実速 中央 **%.2f m/s**"
				            " / 範囲 %.2f〜%.2f ｜ %s"),
				       NIdle, Md, Lo, Hi,
				       (V.Num() < 2) ? TEXT("⚪ 1 機のみ（全機同一は VMaxEff の同一性ゲートで担保）")
				                     : ((Hi - Lo < 0.20f) ? TEXT("✅ 全機同一")
				                                          : TEXT("🔴 FAIL 機体差がある")));
			}
		}
	}
	if (!bRosterChecked && GetWorld()->GetTimeSeconds() > 6.f)
	{
		bRosterChecked = true;
		TSet<int32> Seen;
		TSet<FString> Colors;
		int32 NPawn = 0;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			const AXGearPawn* P = *It;
			if (!P) { continue; }
			++NPawn;
			Seen.Add(P->ProfileIdx);
			Colors.Add(P->GetTintColor().ToString());
			// 🔴 v166: 推測で直さない。1 機ずつ出す（profile と実際の色）
			// 🔴 v167 §3: 自機は青で固定なので、**他者から見える自分の色**を本人へ示す。
			//   （識別子なのに本人だけ知らない、では「誰が自分か」の確認ができない）
			if (P->IsPlayerControlled())
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[ROSTER9] 🔴 自機の識別色（他者から見える色）= %s ｜ 機体 %s"
				            " — 自機の表示は青で固定（自分を一瞬で見つける読みを壊さない）"),
				       *XGearGearHue(P->ProfileIdx).ToString(),
				       *XGearProfiles::Get(P->ProfileIdx).Name);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[ROSTER9] 個体 %s profile=%d(%s) 色=%s %s"),
			       *P->GetName(), P->ProfileIdx,
			       *XGearProfiles::Get(P->ProfileIdx).Name,
			       *P->GetTintColor().ToString(),
			       P->IsPlayerControlled() ? TEXT("= 自機") : TEXT(""));
		}
		// 🔴 v167 §3: 「別の色か」を**文字列の不一致**で測らない。
		//   飽和で潰れた色は値が違っても**見分けられない**ことがある。
		//   全対を回して**最小距離**を出し、閾値で判定する（見分けられるか を測る）。
		float MinD = 1e9f;
		FString Pair;
		{
			TArray<FLinearColor> Cs;
			for (TActorIterator<AXGearPawn> I2(GetWorld()); I2; ++I2)
			{
				if (*I2) { Cs.Add(I2->GetTintColor()); }
			}
			for (int32 x = 0; x < Cs.Num(); ++x)
			{
				for (int32 y = x + 1; y < Cs.Num(); ++y)
				{
					const float D = FMath::Sqrt(
						FMath::Square(Cs[x].R - Cs[y].R) + FMath::Square(Cs[x].G - Cs[y].G)
						+ FMath::Square(Cs[x].B - Cs[y].B));
					if (D < MinD) { MinD = D; Pair = FString::Printf(TEXT("%d-%d"), x, y); }
				}
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[ROSTER9] 🔴 色の見分け: 全対の**最小距離 %.3f**（%s / 0.15 以上が条件）%s"),
		       MinD, *Pair, (MinD >= 0.15f) ? TEXT("✅ 9 色が区別できる")
		                                    : TEXT("🔴 FAIL 見分けられない対がある"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[ROSTER9] 🔴 v166 名簿: 機体 **%d 機**（設計 %d = bot %d + 自機 1）"
		            " ｜ 識別: 別プロファイル **%d 種** / 機体色 **%d 種**"
		            " ｜ %s"),
		       NPawn, F1RoamBotCount + 1, F1RoamBotCount, Seen.Num(), Colors.Num(),
		       (NPawn == F1RoamBotCount + 1 && Seen.Num() == NPawn && Colors.Num() == NPawn)
		           ? TEXT("ALL PASS（9 機 = 9 人 / 全員が別の見え）")
		           : TEXT("🔴 FAIL 識別が壊れている（同じ見えの機体がある）"));
	}
	if (!bFeatAxisTreeChecked && GetWorld()->GetTimeSeconds() > 3.f)
	{
		bFeatAxisTreeChecked = true;
		// ── 円盤軸 = **回転軸の傾き**（レジストリの床キーが `gearaxis.tilt` = 傾き）。
		//   🔴 初版はバウンズの長短比で測り 6/7 体 FAIL を出したが、それは誤り。
		//      機体は元から平たい（ベイゴマ型）ので、寸法で測ると**正しい content が落ちる**。
		//      docs/67 §1「旋回の傾きは撤廃」= 日常では機体は傾かない、が守るべき性質。
		//      例外は薙ぎ払いのランジ（BLADE_LungeRollDeg 22°）だけ。
		int32 NAx = 0, NAxBad = 0;
		FString AxWorst;
		float WorstTilt = 0.f;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			const AXGearPawn* P = *It;
			if (!P) { continue; }
			++NAx;
			const FRotator R = P->GetActorRotation();
			const float Tilt = FMath::Max(FMath::Abs(R.Roll), FMath::Abs(R.Pitch));
			if (Tilt > WorstTilt) { WorstTilt = Tilt; AxWorst = P->GetName(); }
			// 薙ぎ払い中（BladeMeleeActiveT > 0）はランジの傾きが正当
			const float Limit = (P->BladeMeleeActiveT > 0.f)
				? (BLADE_LungeRollDeg + 8.f) : 12.f;
			if (Tilt > Limit) { ++NAxBad; }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[GEARAXIS] 回転軸の傾き（docs/67 §1 = 旋回の傾きは撤廃）: 機体 %d 体 / "
		            "超過 %d 体 ｜ 最悪 %s %.1f°（上限 12° / ランジ中 %.0f°） %s"),
		       NAx, NAxBad, *AxWorst, WorstTilt, BLADE_LungeRollDeg + 8.f,
		       (NAx > 0 && NAxBad == 0) ? TEXT("ALL PASS")
		                                : (NAx == 0 ? TEXT("FAIL 機体が 0 体 = 測っていない")
		                                            : TEXT("FAIL 傾いている機体がある")));
		// ── ツリー: 段の数・中身・コストが解決すること
		int32 NT = 0, NTBad = 0;
		FString TBad;
		if (const APlayerController* PC0 = GetWorld()->GetFirstPlayerController())
		{
			if (const AXGearPawn* P0 = Cast<AXGearPawn>(PC0->GetPawn()))
			{
				for (int32 i = 0; i < V77::TierN; ++i)
				{
					++NT;
					const int32 K = P0->KsTierKind[i];
					const float C = P0->KsTierCostEff(i);
					if (K < 0 || K >= XGearKsKindNEff() || C <= 0.f)
					{
						++NTBad;
						TBad += FString::Printf(TEXT(" 段%d(kind=%d cost=%.1f)"), i + 1, K, C);
					}
				}
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[TREE-CHK] ツリー整合（docs/63）: 段 %d/%d / 壊れた段 %d%s %s"),
		       NT, V77::TierN, NTBad, *TBad,
		       (NT == V77::TierN && NTBad == 0) ? TEXT("ALL PASS")
		                                        : TEXT("FAIL 段が揃っていない"));
	}
	// 🔴 v165 §3: UI 実在検査も常設（確認部屋でも「出てはいけない画面」を見る）。
	if (!bFeatUiChecked && GetWorld()->GetTimeSeconds() > 3.f
	    && GetWorld()->GetTimeSeconds() < 7.5f)
	{
		bFeatUiChecked = true;
		if (!FApp::CanEverRender())
		{
			// 🔴 nullrhi（smoke/bench）は HUD を描画しない = DrawGearSelect が走らず widget も作られない。
			//   これは回帰ではないので 🔴 にしない（silent でもない = 理由を明示）。実在は real RHI/lookdev で検査済み。
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] t=%.1fs UI 実在検査 v42.1 F-2: nullrhi のため N/A（HUD 非描画・UMG 実在は real RHI/lookdev で 在1 を確認）"),
			       SessionTime());
		}
		// ══════ 🔴 v162 §3: この検査は**廃止した挙動を要求していた** ══════
		//   「開始窓（試合中の 8s）に機体選択 widget がビューポートに在ること」を
		//   合格条件にしていたが、v162 で**試合開始後の機体変更を廃止**した（Ric 裁定）ので、
		//   在ってはいけない方が正しい。放置すると**正しい実装で ❌ が出続ける**ゲートになる。
		//   🔴 消さずに**条件を反転**して残す（検査そのものは退行検知として有用）。
		else if (GXGearInMatchGearSelect == 0)
		{
			int32 NVp = 0;
			for (TObjectIterator<UXGearGearSelectWidget> It; It; ++It)
			{
				UXGearGearSelectWidget* W = *It;
				if (!W || W->IsTemplate() || W->GetWorld() != GetWorld()) { continue; }
				if (W->IsInViewport()) { ++NVp; }
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] t=%.1fs UI 実在検査 v162 §3: 試合中の機体選択は廃止 → "
			            "ビューポート在 **%d 件**（0 が条件）%s"),
			       SessionTime(), NVp,
			       (NVp == 0) ? TEXT("✅") : TEXT("🔴 出てはいけない画面が出ている"));
		}
		else
		{
			int32 NGearWidget = 0, NGearInVp = 0;
			for (TObjectIterator<UXGearGearSelectWidget> It; It; ++It)
			{
				UXGearGearSelectWidget* W = *It;
				if (!W || W->IsTemplate() || W->GetWorld() != GetWorld()) { continue; }
				++NGearWidget;
				if (W->IsInViewport()) { ++NGearInVp; }
			}
			if (NGearInVp > 0)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] t=%.1fs UI 実在検査 v42.1 F-2: 機体選択 UMG widget %d 件 / ビューポート在 %d（開始窓・不具合27型なし）"),
				       SessionTime(), NGearWidget, NGearInVp);
			}
			else
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[FEAT] 🔴 t=%.1fs UI 実在検査 v42.1 F-2 失敗: 開始窓なのに機体選択 UMG widget がビューポートに不在（生成 %d 件 / 不具合27型 = UI が実行時に落ちている）"),
				       SessionTime(), NGearWidget);
			}
		}
	}

	// ---- 🔴 不具合42/43（v39 §0b・v40 §0b）: 製品パス実在ゲート [FEAT]（定期 census）----------
	//   「リグは機構の証明・製品パスは実在の証明」。t=10 のみ → **セッション全体を 30s ごと**に走査し、
	//   大球体/大きく光るものが「いつ・どこから」湧くかを時系列で捕まえる（不具合43 = census が起動時
	//   のみで、セッション中に湧く経路〔オーブ雨/金 PE/執行閃光の残光〕を見ていなかった真因への対策）。
	if (SessionTime() > 9.f && GetWorld()->GetTimeSeconds() >= FeatCensusT)
	{
		FeatCensusT = GetWorld()->GetTimeSeconds() + 30.f;
		bFeatAudited = true;
		// 🔴 診断: 大型アクタ（世界サイズ > 2.0m の可視メッシュ）を**クラス問わず**列挙（金 PE 等の容疑込み）。
		//   これで「大きい光球」が実は何クラスかを時系列で特定する（Mob=金 PE / Orb=粒未縮小 等）。
		int32 NBigActor = 0;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			AActor* A = *It;
			if (A->IsA(AXGearPawn::StaticClass()) || A->IsA(AXGearWarden::StaticClass()))
			{
				continue;   // 機体・Guardian は大きくて当然（対象外）
			}
			TArray<UStaticMeshComponent*> SMCs;
			A->GetComponents<UStaticMeshComponent>(SMCs);
			for (UStaticMeshComponent* SMC : SMCs)
			{
				UStaticMesh* SM = SMC->GetStaticMesh();
				if (!SM || !SMC->IsVisible()) { continue; }
				const FString MeshName = SM->GetName();
				if (MeshName.Contains(TEXT("Sky"))) { continue; }
				const float MaxDim = FMath::Max3(SMC->Bounds.BoxExtent.X, SMC->Bounds.BoxExtent.Y,
				                                 SMC->Bounds.BoxExtent.Z) * 2.f / M2CM;
				if (MaxDim > 2.0f && MaxDim < 100.f)
				{
					++NBigActor;
					// v50.1 意図/v51 適用: F2 は走路が大型セグメント数百個 → 12 件で打ち切り
					if (NBigActor <= 12)
					{
					UE_LOG(LogTemp, Warning,
					       TEXT("[FEAT] t=%.0fs 大型可視: class=%s mesh=%s %.2fm at (%.0f,%.0f,%.0f)m"),
					       SessionTime(), *A->GetClass()->GetName(), *MeshName, MaxDim,
					       A->GetActorLocation().X / M2CM, A->GetActorLocation().Y / M2CM,
					       A->GetActorLocation().Z / M2CM);
					}
				}
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[FEAT] t=%.0fs 定期 census: 大型可視アクタ %d 件（金 PE 等含む）"),
		       SessionTime(), NBigActor);
		// 🔴 v40 §0b: 実入力パスの診断（Ric の windowed 実機で切断点を露見させる）。
		//   ゲームビューポートがキーボードフォーカスを持たない = キー入力がゲームに届かない = ブレード不発。
		if (APlayerController* PC0 = GetWorld()->GetFirstPlayerController())
		{
			bool bVpFocus = false;
			if (UGameViewportClient* GVC = GetWorld()->GetGameViewport())
			{
				if (FViewport* Vp = GVC->Viewport) { bVpFocus = Vp->HasFocus(); }
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] t=%.0fs 入力パス: ビューポート・キーボードフォーカス=%d / カーソル表示=%d "
			            "（フォーカス 0 = キー入力がゲームに届かない = ブレード等キー技が不発の疑い）"),
			       SessionTime(), bVpFocus ? 1 : 0, PC0->bShowMouseCursor ? 1 : 0);
		}
		// 以下は従来の「要撤去 大球体（既知良好を除く）」ゲート = 起動時 1 回だけ詳細を出す
		// 🔴 v50.1 意図の再適用（v51 で発覚: 初回編集は bg 連結でサイレント不適用）: 実装は
		//   「t<40 の毎 Tick」で流れ続けていた → ワンショット化 = コメントと実装の一致
		if (SessionTime() < 40.f && !bStartupFeatDone)
		{
			bStartupFeatDone = true;
		// 🔴 要撤去 census: レベル/コードを問わず、**大きな球体メッシュ**を全アクタから探す。
		//   AXGearOrb（残骸粒 0.18m）/ turf STD_PROXY（1.2m）/ ネット球（0.2m）は既知の小球。
		//   これらの既知クラスを除き、**engine Sphere で世界サイズ > 1.5m** のものは「あってはならない」。
		int32 NBigSphere = 0, NOrb = 0;
		float MaxOrbM = 0.f;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			AActor* A = *It;
			if (AXGearOrb* Orb = Cast<AXGearOrb>(A))
			{
				++NOrb;
				continue;   // 残骸粒は別途サイズを確認（下）
			}
			// 既知の正規クラスは除外（PE/turf/王/機体/機雷/寄生 は正規の存在。球体を使うものも含む）
			if (A->IsA(AXGearMob::StaticClass()) || A->IsA(AXGearTurfBall::StaticClass())
			    || A->IsA(AXGearPawn::StaticClass()) || A->IsA(AXGearWarden::StaticClass())
			    || A->IsA(AXGearMine::StaticClass()) || A->IsA(AXGearParasite::StaticClass()))
			{
				continue;
			}
			TArray<UStaticMeshComponent*> SMCs;
			A->GetComponents<UStaticMeshComponent>(SMCs);
			for (UStaticMeshComponent* SMC : SMCs)
			{
				UStaticMesh* SM = SMC->GetStaticMesh();
				if (!SM)
				{
					continue;
				}
				const FString MeshName = SM->GetName();
				// SkySphere（天球）は除外（32km の背景）。狙うのは「フィールドに置かれた小〜中の球」
				if (MeshName.Contains(TEXT("Sky")))
				{
					continue;
				}
				const FVector WBox = SMC->Bounds.BoxExtent * 2.f / M2CM;   // 世界サイズ[m]
				const float MaxDim = FMath::Max3(WBox.X, WBox.Y, WBox.Z);
				if (MeshName.Contains(TEXT("Sphere")) && MaxDim > 1.5f && MaxDim < 100.f)
				{
					++NBigSphere;
					UE_LOG(LogTemp, Error,
					       TEXT("[FEAT] 🔴 要撤去候補: 大球体 class=%s actor=%s mesh=%s 世界サイズ %.2fm "
					            "at (%.0f,%.0f,%.0f)m — 巨大光球/テスト球体の疑い（不具合42）"),
					       *A->GetClass()->GetName(), *A->GetName(), *MeshName, MaxDim,
					       A->GetActorLocation().X / M2CM, A->GetActorLocation().Y / M2CM,
					       A->GetActorLocation().Z / M2CM);
				}
			}
			// 🔴 v42.2（緊急診断 / Ric #6）: **体感対象 = ブルームを測る**。上の球体 census は「Sphere という名の
			//   メッシュ・大きさ」= 幾何を測っていた。しかし Ric の見た球体は **強い光のブルーム**であり、
			//   メッシュ形状ではなかった（= 検査対象≠体感対象 の 8 例目。形状で絞ると探しているものが消える）。
			//   → 形状に依存せず、**可視の光を強度順に**列挙する。10 万 lm 超はブルームで球体化する疑い。
			//   （前照灯 HL_Lm=60 万・PE 前照灯 12 万・王の目 220 万・扉 500 万 = いずれも桁外れ）。
			{
				struct FLite { float Lm; FString Line; };
				TArray<FLite> Lites;
				for (TActorIterator<AActor> LIt(GetWorld()); LIt; ++LIt)
				{
					AActor* LA = *LIt;
					if (!LA) { continue; }
					TArray<ULightComponent*> LCs;
					LA->GetComponents<ULightComponent>(LCs);
					for (ULightComponent* L : LCs)
					{
						if (!L || !L->IsVisible() || L->Intensity < 100000.f) { continue; }
						Lites.Add({L->Intensity, FString::Printf(
							TEXT("[FEAT] 🔆 ブルーム源候補: class=%s comp=%s 強度=%.0flm col=%s at(%.0f,%.0f,%.0f)m"),
							*LA->GetClass()->GetName(), *L->GetName(), L->Intensity,
							*L->GetLightColor().ToString(),
							LA->GetActorLocation().X / M2CM, LA->GetActorLocation().Y / M2CM,
							LA->GetActorLocation().Z / M2CM)});
					}
				}
				Lites.Sort([](const FLite& a, const FLite& b) { return a.Lm > b.Lm; });
				int32 sh = 0;
				for (const FLite& e : Lites)
				{
					UE_LOG(LogTemp, Warning, TEXT("%s"), *e.Line);
					if (++sh >= 12) { break; }
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] ブルーム源候補（>10万lm 可視光）%d 件 = 球体の正体は多くがこの光のブルーム（メッシュ形状ではない・形状で数えると取り逃す）"),
				       Lites.Num());
			}
			// 🔴 v47 §2（不具合53）: **前照灯の実在ゲート**（常設）— 生成ログ [HL] は基準値しか言わない。
			//   ここでは**クランプ/BallFix 適用後の実効値**（docs/13 §17.1「設定値 ≠ 実効値」）+
			//   可視状態 + 実ワールド姿勢を毎回主張する。0 lm または不可視なら 🔴（退行の再発検知）。
			{
				extern int32 XGearBallFixStage();
				bool bFound = false;
				for (TActorIterator<AXGearPawn> Pi(GetWorld()); Pi; ++Pi)
				{
					if (!Pi->IsPlayerControlled()) { continue; }
					TArray<USpotLightComponent*> Spots;
					Pi->GetComponents<USpotLightComponent>(Spots);
					for (USpotLightComponent* SL : Spots)
					{
						if (!SL || !SL->GetName().Contains(TEXT("Headlight"))) { continue; }
						bFound = true;
						const bool bOk = SL->IsVisible() && SL->Intensity > 1000.f;
						UE_LOG(LogTemp, Warning,
						       TEXT("[FEAT] 前照灯実在 v47 §2: 実効 %.0flm / cone %.1f°-%.1f° / 光条 %.2f / "
						            "可視=%d / BallFix=%d %s"),
						       SL->Intensity, SL->InnerConeAngle, SL->OuterConeAngle,
						       SL->VolumetricScatteringIntensity, SL->IsVisible() ? 1 : 0,
						       XGearBallFixStage(),
						       bOk ? TEXT("✅ 前照灯は生きている")
						           : TEXT("🔴 前照灯が死んでいる（不具合53 再発）"));
					}
					break;
				}
				if (!bFound)
				{
					UE_LOG(LogTemp, Warning,
					       TEXT("[FEAT] 前照灯実在 v47 §2: 🔴 コンポーネント不在（生成経路が壊れた = 不具合53）"));
				}
			}
			// 🔴 v47 §2 続き: **世界照明の実測**（前照灯は生きているのに見えない = 世界側の変質を疑う。
			//   07 の意図値: fog_density 0.011 / falloff 0.22 / 色 (0.10,0.06,0.24) / EV 1.0 / skylight 0.8）
			{
				for (TActorIterator<AExponentialHeightFog> Fi(GetWorld()); Fi; ++Fi)
				{
					UExponentialHeightFogComponent* FC = Fi->GetComponent();
					if (!FC) { continue; }
					const FLinearColor FCol = FC->FogInscatteringLuminance;
					UE_LOG(LogTemp, Warning,
					       TEXT("[FEAT] 世界照明 fog: density=%.4f falloff=%.2f 色=(%.2f,%.2f,%.2f) "
					            "volumetric=%d（07 意図: 0.0110/0.22/(0.10,0.06,0.24)）%s"),
					       FC->FogDensity, FC->FogHeightFalloff, FCol.R, FCol.G, FCol.B,
					       FC->bEnableVolumetricFog ? 1 : 0,
					       FMath::Abs(FC->FogDensity - 0.011f) < 0.004f
					           ? TEXT("✅") : TEXT("🔴 密度が意図から外れている"));
				}
				for (TActorIterator<ASkyLight> Si(GetWorld()); Si; ++Si)
				{
					if (USkyLightComponent* SC = Si->GetLightComponent())
					{
						UE_LOG(LogTemp, Warning,
						       TEXT("[FEAT] 世界照明 skylight: 強度=%.2f（07 意図: 0.80）%s"),
						       SC->Intensity,
						       SC->Intensity <= 1.2f ? TEXT("✅") : TEXT("🔴 過剰"));
					}
				}
				for (TActorIterator<ADirectionalLight> Di(GetWorld()); Di; ++Di)
				{
					if (ULightComponent* DC = Di->GetLightComponent())
					{
						UE_LOG(LogTemp, Warning,
						       TEXT("[FEAT] 世界照明 sun: 強度=%.2flux 回転=(p%.0f,y%.0f)"),
						       DC->Intensity, Di->GetActorRotation().Pitch, Di->GetActorRotation().Yaw);
					}
				}
				for (TActorIterator<APostProcessVolume> Vi(GetWorld()); Vi; ++Vi)
				{
					UE_LOG(LogTemp, Warning,
					       TEXT("[FEAT] 世界照明 PPV: EV=%.2f(override %d) bloom=%.2f(override %d) 露出法override=%d"),
					       Vi->Settings.AutoExposureBias, Vi->Settings.bOverride_AutoExposureBias ? 1 : 0,
					       Vi->Settings.BloomIntensity, Vi->Settings.bOverride_BloomIntensity ? 1 : 0,
					       Vi->Settings.bOverride_AutoExposureMethod ? 1 : 0);
				}
			}
			// 🔴 v45 §2（不具合50）: **球メッシュ census** — Sphere 系メッシュを使う全アクタを
			//   無条件列挙（**レベル直置きの StaticMeshActor 込み** = コードが湧かせていない物も見る）。
			//   正規（既知の用途）と**残置**（テスト球・置き忘れ）に分類し、残置は 🔴 で名指しする。
			{
				int32 NReg = 0, NRes = 0;
				FString ResList;
				TMap<FString, int32> RegBy;
				for (TActorIterator<AActor> Si(GetWorld()); Si; ++Si)
				{
					AActor* SA = *Si;
					if (!SA) { continue; }
					TArray<UStaticMeshComponent*> SMCs2;
					SA->GetComponents<UStaticMeshComponent>(SMCs2);
					for (UStaticMeshComponent* SC2 : SMCs2)
					{
						if (!SC2 || !SC2->GetStaticMesh() || !SC2->IsVisible()) { continue; }
						const FString MN = SC2->GetStaticMesh()->GetName();
						if (!MN.Contains(TEXT("Sphere"))) { continue; }
						const FString Cls = SA->GetClass()->GetName();
						const float SzM = SC2->Bounds.SphereRadius * 2.f / M2CM;
						// 正規の球: PE バルーン（ドローン）/ turf ball / ネット鉄球 / アイテム内容物 /
						// セムテックス本体（uasset 不在時のプロキシ）
						// 天球（>1000m の背景ドーム）は正規（内側からしか見えない背景 = レベルの空）
						// 🔴 v45.1（裁定 案B）: 結晶ピックアップは正規から**除外**。クリスタルは撤去済みが
						//   正（0 が条件）で、居れば 🔴 名指し。シャード（bShard = 執行痕・15s 消滅）は正規。
						const bool bSky = SzM > 1000.f;
						// 🔴 v46.1: 機雷（Mine）を正規から**除外** — 全撤去済みが正（居れば 🔴 名指し =
						//   球体禁止法 docs/13 §20。クリスタル（v45.1）と同じ「ゼロが正」の型）
						bool bReg = bSky
							|| Cls.Contains(TEXT("CaptureDrone")) || Cls.Contains(TEXT("TurfBall"))
							|| Cls.Contains(TEXT("CaptureNet")) || Cls.Contains(TEXT("NetBall"))
							|| Cls.Contains(TEXT("ItemPickup")) || Cls.Contains(TEXT("SemtexPickup"))
							|| Cls.Contains(TEXT("SemtexProj"))
							|| Cls.Contains(TEXT("XGearOrb"))
							|| Cls.Contains(TEXT("Flare"))
							|| Cls.Contains(TEXT("KingEye")) || Cls.Contains(TEXT("Pawn"));
						// v47 §1: 寄生（E-1 退役）も 0 が正 — 居れば 🔴 名指し（機雷・クリスタルと同型）
						if (const AXGearPickup* Pk = Cast<AXGearPickup>(SA))
						{
							bReg = Pk->bShard;
						}
						if (bReg)
						{
							++NReg;
							RegBy.FindOrAdd(bSky ? FString(TEXT("天球")) : Cls)++;
						}
						else
						{
							++NRes;
							ResList += FString::Printf(TEXT(" / 🔴 %s(%s) %.2fm at(%.0f,%.0f,%.0f)m"),
							                           *Cls, *SA->GetName(), SzM,
							                           SA->GetActorLocation().X / M2CM,
							                           SA->GetActorLocation().Y / M2CM,
							                           SA->GetActorLocation().Z / M2CM);
						}
					}
				}
				FString RegS;
				for (const auto& KV : RegBy)
				{
					RegS += FString::Printf(TEXT(" %s×%d"), *KV.Key, KV.Value);
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] v45 球メッシュ census: 正規 %d（%s）/ 残置 %d%s"),
				       NReg, *RegS, NRes,
				       NRes == 0 ? TEXT(" ✅ = テスト球・置き忘れなし（レベル配置込み）") : *ResList);
			}
			// 🔴 v62-8 §1（docs/13 §25 円盤禁止法）: **平面発光 census**。
			//   球 census は縦横比で球だけを見るので、**寝た円盤は素通りしていた**（§2b 足元リングが
			//   9 版生き残った理由）。ここでは幾何で「面」を名指しする。
			//   判定（画素ゲート --discs の厚み条件と同型 = 面と線を厚みで分ける）:
			//     ① 可視 StaticMesh で、**基底マテリアルが発光系**（MID は GetBaseMaterial で親を見る）
			//     ② 水平の**短辺** a = min(Ex,Ey) ≥ 0.35m 半径相当 = 「線」ではなく「面」
			//     ③ 厚み Ez ≤ a × 0.30 = 潰れている
			//     ④ 地上帯（z < 3m）= 空中は docs/13 §20.5 の例外帯（バルーン等）
			//   → 走路デッキ・エッジライン（細い帯 = ②で落ちる）は撃たない。
			//   加えて **UDecalComponent を全数列挙**する（デカールは「貼る」表現そのものなので、
			//   メッシュ幾何では捕まらない。§3 の視線ライト再設計と対で見る）。
			{
				int32 NDisc = 0, NDecal = 0, NSkip = 0;
				FString DiscList, DecalList;
				static const TCHAR* GlowKeys[] = {TEXT("Glow"), TEXT("Bleed"), TEXT("Emis"),
				                                  TEXT("Line"), TEXT("Shaft"), TEXT("Pillar"),
				                                  TEXT("Spark"), TEXT("Bubble"), TEXT("Traffic"),
				                                  TEXT("ChordWall"), TEXT("Gaze")};
				for (TActorIterator<AActor> Di2(GetWorld()); Di2; ++Di2)
				{
					AActor* DA = *Di2;
					if (!DA) { continue; }
					const FString Cls = DA->GetClass()->GetName();
					TArray<UDecalComponent*> DCs;
					DA->GetComponents<UDecalComponent>(DCs);
					for (UDecalComponent* DC : DCs)
					{
						if (!DC || !DC->IsVisible()) { continue; }
						++NDecal;
						const FVector DS = DC->DecalSize;
						DecalList += FString::Printf(TEXT(" / %s(%s) %.1f×%.1f×%.1fm z=%.1fm"),
						                             *Cls, *DC->GetName(), DS.X / M2CM, DS.Y / M2CM,
						                             DS.Z / M2CM, DC->GetComponentLocation().Z / M2CM);
					}
					TArray<UStaticMeshComponent*> SMCs3;
					DA->GetComponents<UStaticMeshComponent>(SMCs3);
					for (UStaticMeshComponent* SC3 : SMCs3)
					{
						if (!SC3 || !SC3->GetStaticMesh() || !SC3->IsVisible()) { continue; }
						// 🔴 ワールド AABB（Bounds.BoxExtent）で短辺を測ってはならない —
						//   **斜めに置かれた細い帯**（走路の角アークのエッジライン）は AABB が
						//   7m×7m に膨らみ「短辺 7.5m の面」に化ける（初版で 64 件の偽陽性を実測）。
						//   → 形の判定は**スケール済みローカル範囲**で行う（回転不変）。
						//     ソートした 3 軸 a≤b≤c について
						//       板    = a ≪ b かつ b が実質的な大きさ（2 軸が大きく 1 軸が薄い）
						//       線/帯 = a ≈ b ≪ c（2 軸が小さい）→ b の下限で落ちる
						//   「寝ているか」だけはワールドの Z 範囲で見る（ヨー回転で不変）。
						const FVector LE = SC3->GetStaticMesh()->GetBounds().BoxExtent
							* SC3->GetComponentScale();
						float ax[3] = {FMath::Abs(LE.X), FMath::Abs(LE.Y), FMath::Abs(LE.Z)};
						for (int32 i2 = 0; i2 < 2; ++i2)
						{
							for (int32 j2 = i2 + 1; j2 < 3; ++j2)
							{
								if (ax[j2] < ax[i2]) { Swap(ax[i2], ax[j2]); }
							}
						}
						const float a = ax[0] / M2CM;    // 最薄軸[m]（半幅）
						const float b = ax[1] / M2CM;    // 中間軸[m]（半幅）= 「面」かどうかを決める
						const float hz = SC3->Bounds.BoxExtent.Z / M2CM;   // 寝ているか（ワールド Z）
						const float ZM = SC3->GetComponentLocation().Z / M2CM;
						if (b < 0.35f || a > b * 0.30f) { continue; }   // 線・帯・立体 = 対象外
						if (hz > b * 0.35f) { continue; }               // 立っている板（壁）= 円盤ではない
						if (ZM >= 3.0f) { ++NSkip; continue; }          // 空中 = §20.5 の例外帯
						UMaterialInterface* MI = SC3->GetMaterial(0);
						UMaterialInterface* Base = MI ? MI->GetBaseMaterial() : nullptr;
						const FString MatN = Base ? Base->GetName() : FString();
						bool bGlow = false;
						for (const TCHAR* K : GlowKeys)
						{
							if (MatN.Contains(K)) { bGlow = true; break; }
						}
						if (!bGlow) { continue; }   // 発光していない平板（走路デッキ等）は本法の対象外
						++NDisc;
						DiscList += FString::Printf(
							TEXT(" / 🔴 %s(%s) 材=%s 面%.2fm 厚み%.2fm 寝%.2fm z=%.1fm at(%.0f,%.0f)m"),
							*Cls, *SC3->GetName(), *MatN, b * 2.f, a * 2.f, hz * 2.f, ZM,
							DA->GetActorLocation().X / M2CM, DA->GetActorLocation().Y / M2CM);
					}
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] v62-8 平面発光 census: 地上の平たい発光面 %d 件%s"
				            "（空中の平板 %d 件は §20.5 例外帯 = 対象外）"),
				       NDisc,
				       NDisc == 0 ? TEXT(" ✅ = 円盤なし（docs/13 §25）") : *DiscList, NSkip);
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] v62-8 デカール census: %d 件%s"),
				       NDecal, NDecal == 0 ? TEXT("（貼る表現なし）") : *DecalList);
				// 🔴 v62-8 §1 の置換ゲート: 円盤が 0 なだけでは足りない（撤去しただけかもしれない）。
				//   **大 PE が実際に滲む外殻を持っているか**を同じ行で主張する（撤去 ≠ 置換）。
				int32 NBigPe = 0, NShell = 0, NRingLeft = 0;
				for (TActorIterator<AXGearMob> Mi3(GetWorld()); Mi3; ++Mi3)
				{
					AXGearMob* M3 = *Mi3;
					if (!M3 || M3->MobState == EMobState::Dead) { continue; }
					if (M3->GameplaySpanM() < V62P::BigPeSpanThreshM || M3->IsActivePE()) { continue; }
					++NBigPe;
					if (M3->HasBleedShell()) { ++NShell; }
					if (M3->HasFootRingDisc()) { ++NRingLeft; }
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] v62-8 §1 大 PE の存在感: 対象 %d 体 / 滲む外殻 %d 体 / 足元円盤 %d 体 → %s"),
				       NBigPe, NShell, NRingLeft,
				       (NBigPe == 0) ? TEXT("⚠ 対象 0 体 = 判定不能（この時点に大 PE が居ない）")
				       : (NRingLeft == 0 && NShell == NBigPe)
				           ? TEXT("✅ 全数が外殻へ置換（撤去だけで終わっていない）")
				           : TEXT("🔴 置換されていない個体がある"));
				// 🔴 v62-8 §6 の実効値ゲート（docs/13 §17.3「cvar 値 ≠ クランプ後の実効値」）:
				//   密度は clamp を通した**実効値**を出す（silent cap を作らない）。
				int32 NAlivePe = 0;
				for (TActorIterator<AXGearMob> Mi2(GetWorld()); Mi2; ++Mi2)
				{
					if (Mi2->MobState != EMobState::Dead) { ++NAlivePe; }
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] v62-8 §6 進行密度: PE 密度 実効 ×%.2f（再湧き %.1fs → %.1fs）"
				            " / この時点で生存 PE %d 体"),
				       XGearPeDensity(), F1EnemyRespawnSec * V44::MobRespawnMul,
				       F1EnemyRespawnSec * V44::MobRespawnMul / XGearPeDensity(), NAlivePe);
			}
		}
		// 残骸粒の実寸を確認（§3 の縮小 = 破片が小さいことの証明）。
		// 🔴 v41.1: **粒（Mesh=Cone）だけを測る**。Pillar は ORB_RAIN の出現告知柱（ORB_PillarHM=90m・
		//   Announce 時のみ表示・DROP 執行粒は非表示）で「粒の実寸」ではない。以前は柱の bounds を測って
		//   「実寸 max 90m」と誤報していた = 検査対象≠体感対象（v39/v40 §17 の型）。名前で柱を除外する。
		for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
		{
			TArray<UStaticMeshComponent*> SMCs;
			It->GetComponents<UStaticMeshComponent>(SMCs);
			for (UStaticMeshComponent* SMC : SMCs)
			{
				if (SMC->GetName().Contains(TEXT("Pillar"))) { continue; }   // 告知柱は粒の実寸ではない
				MaxOrbM = FMath::Max(MaxOrbM, SMC->Bounds.BoxExtent.GetMax() * 2.f / M2CM);
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] 実在ゲート: 要撤去 大球体 %d 件（0 が条件）/ 残骸粒 %d 個（実寸 max %.2fm）%s"),
		       NBigSphere, NOrb, MaxOrbM,
		       NBigSphere == 0 ? TEXT("✅ あってはならない球体は不在")
		                       : TEXT("🔴 巨大光球/テスト球体が実在 — 上の [FEAT] 行で特定（不具合42）"));
		}   // if (SessionTime() < 40.f) = 起動時 1 回の詳細ゲート
	}

	// ---- v12 照明ノブ（太陽の向き・強度・露出。値が変わった時だけ流す） ------------------
	if (GXGearSunPitch > -998.f && !FMath::IsNearlyEqual(GXGearSunPitch, AppliedSunPitch, 0.01f))
	{
		AppliedSunPitch = GXGearSunPitch;
		for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
		{
			const FRotator R = It->GetActorRotation();
			It->SetActorRotation(FRotator(GXGearSunPitch, R.Yaw, R.Roll));
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK] 太陽の俯角 %.1f° を適用"), GXGearSunPitch);
	}
	if (GXGearSunLux >= 0.f && !FMath::IsNearlyEqual(GXGearSunLux, AppliedSunLux, 0.001f))
	{
		AppliedSunLux = GXGearSunLux;
		for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
		{
			if (UDirectionalLightComponent* DC =
				Cast<UDirectionalLightComponent>(It->GetLightComponent()))
			{
				DC->SetIntensity(GXGearSunLux);
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK] 太陽の強度 %.2f を適用"), GXGearSunLux);
	}
	// 🔴 v42 §0: 太陽 disc の角直径を縮小（クリーム球体 = SkyAtmosphere の太陽 disc = 同定確定の是正候補）。
	static float sAppliedSunDisc = -999.f;
	if (GXGearSunDiscDeg >= 0.f && !FMath::IsNearlyEqual(GXGearSunDiscDeg, sAppliedSunDisc, 0.001f))
	{
		sAppliedSunDisc = GXGearSunDiscDeg;
		for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
		{
			if (UDirectionalLightComponent* DC =
				Cast<UDirectionalLightComponent>(It->GetLightComponent()))
			{
				DC->SetLightSourceAngle(GXGearSunDiscDeg);   // 太陽の見かけ角 = disc の大きさ
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[LOOK] 太陽 disc 角直径 %.3f° を適用（§0 球体是正候補・光量/向き/色は不変）"),
		       GXGearSunDiscDeg);
	}
	// 🔴 v42.1 F-1: 太陽 halo（SkyAtmosphere の Mie 散乱）を弱める = 地平線の巨大な明るい球を消す。
	//   基準値を 1 度だけ捕捉し、SunHaloK 倍で適用（A/B で振れる）。既定 0.25 = 弱め（製品）。
	static float sBaseMie = -1.f;
	static float sAppliedHalo = -999.f;
	if (!FMath::IsNearlyEqual(GXGearSunHaloK, sAppliedHalo, 0.001f))
	{
		sAppliedHalo = GXGearSunHaloK;
		int32 NSA = 0;
		for (TActorIterator<ASkyAtmosphere> It(GetWorld()); It; ++It)
		{
			if (USkyAtmosphereComponent* SA = It->GetComponent())
			{
				if (sBaseMie < 0.f) { sBaseMie = SA->MieScatteringScale; }   // 基準（1 度だけ）
				SA->SetMieScatteringScale(FMath::Max(0.f, sBaseMie) * GXGearSunHaloK);
				++NSA;
			}
		}
		if (NSA > 0)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[LOOK] 太陽 halo（Mie 散乱）×%.2f を適用（基準 %.4f → %.4f / F-1: 光の方向のみへ）"),
			       GXGearSunHaloK, sBaseMie, sBaseMie * GXGearSunHaloK);
		}
		// 🔴 v42.1 F-1 診断（1 度）: 太陽の実回転を出す。disc/halo を A/B 撮影で正しく framing するため
		//   （yaw はレベル定義でコードから不明だった）。sun 方位 = 光ベクトルの逆 = (yaw+180, -pitch)。
		static bool sSunDirLogged = false;
		if (!sSunDirLogged)
		{
			sSunDirLogged = true;
			for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
			{
				const FRotator R = It->GetActorRotation();
				const float SunAzi = FMath::Fmod(R.Yaw + 180.f + 360.f, 360.f);   // disc の方位（見る向き）
				UE_LOG(LogTemp, Warning,
				       TEXT("[LOOK] 太陽診断: light rot=(pitch %.1f, yaw %.1f) → disc 方位=%.1f° 仰角=%.1f°（この yaw を向けば disc/halo が画角に入る）"),
				       R.Pitch, R.Yaw, SunAzi, -R.Pitch);
				break;
			}
		}
	}
	// 🔴 v42.2 BallFix（球体是正 B / Ric 承認 2026-08-27）: グローバル bloom を段階で下げる（0=OFF で既定へ完全復帰）。
	//   前照灯強度↓（A・pawn/mob 側で適用）と対。執行閃光/金PE/王 など他の強光源のブルーム球も同時に抑える。
	//   起動時/段階変更時に [FEAT] へ現在段階をログ（Ric 要件）。基準 bloom を 1 度控え、0 で真値へ戻す = 画素一致の担保。
	{
		static int32 sAppliedBallFix = -1;
		static float sBaseBloom = -1.f;
		static int8 sBaseBloomOvr = -1;   // 元の bOverride_BloomIntensity（0/1・復帰の真値）
		const int32 BF = XGearBallFixStage();
		if (BF != sAppliedBallFix)
		{
			sAppliedBallFix = BF;
			int32 NPP = 0;
			float Want = 0.f;
			for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It)
			{
				APostProcessVolume* PP = *It;
				if (!PP) { continue; }
				if (sBaseBloom < 0.f)   // 元の状態を 1 度だけ控える（0 で完全復帰＝画素一致の担保）
				{
					sBaseBloomOvr = PP->Settings.bOverride_BloomIntensity ? 1 : 0;
					sBaseBloom = PP->Settings.BloomIntensity;
				}
				if (BF <= 0)   // ロールバック: 元の override 状態と値へ戻す
				{
					PP->Settings.bOverride_BloomIntensity = (sBaseBloomOvr != 0);
					PP->Settings.BloomIntensity = sBaseBloom;
					Want = sBaseBloom;
				}
				else           // 是正: bloom を段階値へ（override 有効化）
				{
					Want = (BALLFIX_Bloom[BF] < 0.f) ? sBaseBloom : BALLFIX_Bloom[BF];
					PP->Settings.bOverride_BloomIntensity = true;
					PP->Settings.BloomIntensity = Want;
				}
				++NPP;
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] BallFix 段階=%d 適用: 前照灯強度×%.2f/光条×%.2f（A・機体+PE）+ Bloom %.3f→%.3f（B・PP %d基）%s"),
			       BF, BALLFIX_HlMul[FMath::Clamp(BF, 0, 3)], BALLFIX_VolMul[FMath::Clamp(BF, 0, 3)],
			       sBaseBloom < 0.f ? 0.f : sBaseBloom, Want, NPP,
			       BF == 0 ? TEXT("= v42.1 完全復帰（ロールバック）") : TEXT(""));
		}
	}
	// ================= 🔴 v62-12 §1 ライティングの時間経過（Ric 実走裁定）=================
	//   暗い立ち上がりは**維持**したまま、試合の経過とともに v62-7 以前の明るさ帯へ戻す。
	//   🔴 「カット禁止で補間」= 段で切り替えず SmoothStep で連続に上げる。
	//   動かすもの = 太陽（方向光）と装飾点光（道標）の 2 つだけ。
	//   🔴 SkyLight は**動かさない** — 可読性の床（docs/13 §25.3 / [Q]4 追認）。
	//      時間で動かすと「床」でなくなるので、明るさの戻しは方向光と道標で行う。
	//   🔴 手動 cvar（xgear.SunLux）が明示指定されている間は**漸増を譲る**
	//      （Ric が A/B している最中に勝手に上書きしない = リグ優先）。
	// 🔴 v123 / docs/66 §3: 確認部屋でも**同じランプを走らせる**。
	//   Practice は Match でないので `IsSessionHeld()` が真 = 従来ここは止まっていた。
	//   止めたままだと「部屋のライティングは試合と同一」を**主張できない**
	//   （止まった絵 ≠ 試合の絵。docs/56 §1k = 条件を変えた画で判定しない）。
	//   → 部屋では時刻を `xgear.PracticeT` から採り、**計算は一字も変えない**。
	const bool bPracLight = ShellActor && ShellActor->IsPracticeLive();
	if (GXGearLightRamp != 0 && GXGearSunLux < 0.f && (!IsSessionHeld() || bPracLight))
	{
		LightRampT -= DeltaSeconds;
		if (LightRampT <= 0.f)
		{
			LightRampT = V62M::RampApplySec;
			const float T = bPracLight ? GXGearPracticeT : SessionTime();
			const float U = FMath::Clamp((T - V62M::RampStartSec)
				/ FMath::Max(1.f, V62M::RampEndSec - V62M::RampStartSec), 0.f, 1.f);
			const float K = U * U * (3.f - 2.f * U);   // SmoothStep = 端で速度 0 = 段に見えない
			const float WantSun = FMath::Lerp(V62M::SunLuxStart, V62M::SunLuxEnd, K);
			const float WantLm  = FMath::Lerp(V62M::LandmarkStart, V62M::LandmarkEnd, K);
			if (!FMath::IsNearlyEqual(WantSun, RampAppliedSun, 0.002f))
			{
				RampAppliedSun = WantSun;
				for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
				{
					if (ULightComponent* DC = It->GetLightComponent())
					{
						DC->SetIntensity(WantSun);
						// 🔴 v62-12 §1 の性能是正（A/B で同定）: 太陽を点け直すと
						//   **シーン全体の動的シャドウが復活**して 3〜8ms 食う（実測）。
						//   v62-8 で太陽 0 にして以降、床はシャドウ無しの前提で出来ていた。
						//   明るさ（Ric 裁定）は**そのまま**で、影だけ落とす:
						//   この世界の陰影は視線ライト・前照灯・装飾点光が既に作っており、
						//   太陽の役目は「全体の底上げ」なので影を伴う必要がない。
						DC->SetCastShadows(false);
						if (GXGearRampShadowLog == 0)
						{
							GXGearRampShadowLog = 1;
							UE_LOG(LogTemp, Warning,
							       TEXT("[LOOK] v62-12 §1: 漸増する太陽は**影を落とさない**"
							            "（明るさは裁定どおり / 影の復活は 3〜8ms 食うと A/B で実測）"));
						}
					}
				}
			}
			if (!FMath::IsNearlyEqual(WantLm, RampAppliedLm, 5.f))
			{
				RampAppliedLm = WantLm;
				// 装飾点光 = レベルに置かれた F2_*_light（12 灯）。名前で拾う
				//   （Guardian の視線スポットや王の光は PointLight ではないので巻き込まない）
				for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
				{
					if (!It->GetName().Contains(TEXT("F2_"))) { continue; }
					if (ULightComponent* PC = It->GetLightComponent())
					{
						PC->SetIntensity(WantLm);
					}
				}
			}
			if (!bRampLogged && K >= 1.f)
			{
				bRampLogged = true;
				UE_LOG(LogTemp, Warning,
				       TEXT("[LOOK] v62-12 §1 ライト漸増 完了 t=%.0fs: 太陽 %.2f→%.2f / 道標 %.0f→%.0f lm"
				            "（%.0f〜%.0fs を SmoothStep で補間・SkyLight は床なので不動）"),
				       T, V62M::SunLuxStart, WantSun, V62M::LandmarkStart, WantLm,
				       V62M::RampStartSec, V62M::RampEndSec);
			}
		}
	}

	if (GXGearSkyLight >= 0.f && !FMath::IsNearlyEqual(GXGearSkyLight, AppliedSkyLight, 0.001f))
	{
		AppliedSkyLight = GXGearSkyLight;
		for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It)
		{
			if (USkyLightComponent* SC = It->GetLightComponent())
			{
				SC->SetIntensity(GXGearSkyLight);
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK] スカイライト %.2f を適用"), GXGearSkyLight);
	}
	if (GXGearExposureEV > -998.f && !FMath::IsNearlyEqual(GXGearExposureEV, AppliedEV, 0.01f))
	{
		AppliedEV = GXGearExposureEV;
		for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It)
		{
			It->Settings.bOverride_AutoExposureBias = true;
			It->Settings.AutoExposureBias = GXGearExposureEV;
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK] 露出 EV %.2f を適用"), GXGearExposureEV);
	}

	// ---- v11.2 フォグ濃度ノブ（値が変わった時だけレベルのフォグへ流す） ------------------
	if (GXGearVolFog >= 0.f && !FMath::IsNearlyEqual(GXGearVolFog, AppliedVolFog, 0.01f))
	{
		AppliedVolFog = GXGearVolFog;
		int32 NFog = 0;
		for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It)
		{
			if (UExponentialHeightFogComponent* FC = It->GetComponent())
			{
				FC->SetVolumetricFog(GXGearVolFog > 0.f);
				FC->SetVolumetricFogExtinctionScale(GXGearVolFog);
				++NFog;
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK] ボリュメトリックフォグ extinction=%.2f を %d 個へ適用"),
		       GXGearVolFog, NFog);
	}

	// ---- v14 下剋上リグ（格上を作って自機にぶつけさせる = D-2 の機械証明） -----------------
	// SESSIONTIME-OK: 試合専用（確認部屋では意味を持たない）
	if (GXGearUpsetTest > 0.f && !bUpsetTestDone && SessionTime() >= GXGearUpsetTest)
	{
		bUpsetTestDone = true;
		APlayerController* UPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* UP = UPC ? Cast<AXGearPawn>(UPC->GetPawn()) : nullptr;
		AXGearPawn* Rich = nullptr;
		float BestD = 1e18f;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It && UP; ++It)
		{
			if (*It == UP || It->IsDying())
			{
				continue;
			}
			const float D = FVector::Dist2D(It->GetActorLocation(), UP->GetActorLocation());
			if (D < BestD) { BestD = D; Rich = *It; }
		}
		if (UP && Rich)
		{
			// 「格上」を作る: 相手のスコアを自機より明確に高くする（下剋上の成立条件）
			Rich->Score = UP->Score + 500.f;
			// 相手の RPMn を削って、衝突後に失速（VULNERABLE）へ落ちやすくする
			Rich->RPMn = FMath::Min(Rich->RPMn, 0.20f);
			const FVector To = Rich->GetActorLocation()
				+ (UP->GetActorLocation() - Rich->GetActorLocation()).GetSafeNormal2D() * 200.f;
			UP->DebugHoldAt(FVector(To.X, To.Y, Rich->GetActorLocation().Z), 8.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[SCORE] リグ: %s を格上に設定（スコア %.0f / 自機 %.0f）→ 2.0m 手前へ配置"),
			       *Rich->GetName(), Rich->Score, UP->Score);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[SCORE] リグ: 対象なし（自機 %s / 相手 %s）"),
			       UP ? TEXT("あり") : TEXT("なし"), Rich ? TEXT("あり") : TEXT("なし"));
		}
	}
	// ---- v14 停電リグ（8 分待たずに [BLACKOUT] を発火させる） ------------------------------
	if (GXGearBlackoutTest > 0.f && BlackoutT < 0.f && BlackoutRecT <= 0.f
	    && BlackoutCount == 0 && SessionTime() >= GXGearBlackoutTest)
	{
		BlackoutT = BLK_DurSec;
		++BlackoutCount;
		UE_LOG(LogTemp, Warning, TEXT("[BLACKOUT] リグ発火 t=%.0fs（%.0fs 間）"),
		       SessionTime(), BLK_DurSec);
		ApplyBlackout(0.f);
	}
	// ---- v13 寄生移転リグ（自機に寄生 → 徘徊機体へ接触させる） --------------------------
	// SESSIONTIME-OK: 試合専用（確認部屋では意味を持たない）
	if (GXGearParaTest > 0.f && !bParaTestDone && SessionTime() >= GXGearParaTest)
	{
		bParaTestDone = true;
		APlayerController* PPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* PP = PPC ? Cast<AXGearPawn>(PPC->GetPawn()) : nullptr;
		AXGearPawn* Near = nullptr;
		float BestD = 1e18f;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It && PP; ++It)
		{
			if (*It == PP || It->IsDying())
			{
				continue;
			}
			const float D = FVector::Dist2D(It->GetActorLocation(), PP->GetActorLocation());
			if (D < BestD)
			{
				BestD = D;
				Near = *It;
			}
		}
		if (PP && Near)
		{
			PP->AttachParasite(TEXT("リグ"));
			const FVector To = Near->GetActorLocation()
				+ (PP->GetActorLocation() - Near->GetActorLocation()).GetSafeNormal2D() * 260.f;
			PP->DebugHoldAt(FVector(To.X, To.Y, Near->GetActorLocation().Z), 6.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[PARA] リグ: 自機に寄生を付け %s の 2.6m 手前へ配置（接触 → 移転を待つ）"),
			       *Near->GetName());
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[PARA] 🔴 リグ不成立（対象の徘徊機体が見つからない）"));
		}
	}

	// ---- v11.2 走行検証リグ（正面 45m に固定 → Guardian が走って寄ってくる） --------------
	// SESSIONTIME-OK: 試合専用（確認部屋では意味を持たない）
	if (GXGearChaseTest > 0.f && !bChaseTestDone && SessionTime() >= GXGearChaseTest)
	{
		bChaseTestDone = true;
		APlayerController* CPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* CP = CPC ? Cast<AXGearPawn>(CPC->GetPawn()) : nullptr;
		AXGearWarden* CW = nullptr;
		float CBest = 1e18f;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It && CP; ++It)
		{
			const float D = FVector::Dist2D(It->GetActorLocation(), CP->GetActorLocation());
			if (D < CBest)
			{
				CBest = D;
				CW = *It;
			}
		}
		if (CW && CP)
		{
			const FVector Front = CW->GetActorLocation() + CW->GetActorForwardVector() * (45.f * M2CM);
			const FVector Look = CW->GetActorLocation() - Front;
			CP->SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(FMath::Atan2(Look.Y, Look.X)), 0.f));
			CP->DebugHoldAt(FVector(Front.X, Front.Y, Front.Z), 14.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[CHASETEST] %s の正面 45m へ自機を配置（14s 固定）— 期待: 即 aggro → run で接近"),
			       *CW->GetName());
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[CHASETEST] 🔴 Guardian か自機が見つからない"));
		}
	}

	// ---- v11.2 背後接近リグ（docs/24 §8 の検証治具） ------------------------------------
	// SESSIONTIME-OK: 試合専用（確認部屋では意味を持たない）
	if (GXGearRearTest > 0.f && !bRearTestDone && SessionTime() >= GXGearRearTest)
	{
		bRearTestDone = true;
		AXGearWarden* Near = nullptr;
		float BestD = 1e18f;
		APlayerController* RPC2 = GetWorld()->GetFirstPlayerController();
		AXGearPawn* RP2 = RPC2 ? Cast<AXGearPawn>(RPC2->GetPawn()) : nullptr;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (!RP2)
			{
				break;
			}
			const float D = FVector::Dist2D(It->GetActorLocation(), RP2->GetActorLocation());
			if (D < BestD)
			{
				BestD = D;
				Near = *It;
			}
		}
		if (Near && RP2)
		{
			const FVector Behind = Near->GetActorLocation()
				- Near->GetActorForwardVector() * (12.f * M2CM);
			const FVector Look = Near->GetActorLocation() - Behind;
			RP2->SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(FMath::Atan2(Look.Y, Look.X)), 0.f));
			RP2->DebugHoldAt(FVector(Behind.X, Behind.Y, Behind.Z), 8.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[REARTEST] %s の真後ろ 12m へ自機を配置（Guardian yaw=%.0f° / 8s 固定）"
			            " — 期待順序: 背後感知 → 振り返り → 感知"),
			       *Near->GetName(), Near->GetActorRotation().Yaw);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[REARTEST] 🔴 Guardian か自機が見つからない → リグ不成立"));
		}
	}

	// ---- v9.1 検収リグ: N 回連続 執行→リスポーン（不具合18/19。4.5s 間隔 = B-3 2s + 余白） ----
	if (GXGearRespawnTest > 0 && RespawnTestDone < GXGearRespawnTest)
	{
		RespawnTestT += DeltaSeconds;
		if (RespawnTestT >= 4.5f && SessionTime() > 5.f)
		{
			RespawnTestT = 0.f;
			APlayerController* RPC = GetWorld()->GetFirstPlayerController();
			if (AXGearPawn* RP = RPC ? Cast<AXGearPawn>(RPC->GetPawn()) : nullptr)
			{
				// 免疫/死亡中はカウントせず待つ（v9.1 初回リグは空振りを数えて 7/10 になった — 実測修正）
				if (!RP->IsDying() && !RP->IsImmune())
				{
					++RespawnTestDone;
					UE_LOG(LogTemp, Warning, TEXT("[RESPAWNTEST] %d/%d 強制執行 → リスポーン検証"),
					       RespawnTestDone, GXGearRespawnTest);
					RP->ExecuteKill(nullptr, TEXT("リグ:RESPAWNTEST"));
					if (RespawnTestDone >= GXGearRespawnTest)
					{
						UE_LOG(LogTemp, Warning,
						       TEXT("[RESPAWNTEST] 完了 — [SPAWN] snap の『地上=OK』%d 件を確認せよ"),
						       GXGearRespawnTest + 1);
					}
				}
			}
		}
	}

	// ---- 不具合14 検証治具: 指定秒で Guardian の一連の攻撃演出を強制発火（1回だけ） ----
	// 🔴 実秒計時（xgear.ShotSec / SmokeSec と同じ時計）。セッション秒はロードヒッチで
	// 実秒から 10s 級に遅れ、スクショと噛み合わなかった（2026-08-16 lookdev 実測）。
	if (GXGearForceAttackSec > 0.f && ForceStartReal < 0.0)
	{
		ForceStartReal = FPlatformTime::Seconds();
	}
	if (GXGearForceAttackSec > 0.f && !bForceAttackDone
		&& FPlatformTime::Seconds() - ForceStartReal >= GXGearForceAttackSec)
	{
		bForceAttackDone = true;
		APlayerController* FPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* FP = FPC ? Cast<AXGearPawn>(FPC->GetPawn()) : nullptr;
		AXGearWarden* FW = nullptr;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (It->bTerritorial)
			{
				FW = *It;
				break;
			}
		}
		if (FP && FW)
		{
			// Guardian の 5m 手前（攻撃範囲 7m 内）にホールド。windup + 執行確認まで動かさない
			const FVector Loc = FW->GetActorLocation() + FW->GetActorForwardVector().GetSafeNormal2D()
				* 5.f * M2CM + FVector(0.f, 0.f, 100.f);
			FP->DebugHoldAt(Loc, WardenWindupSec + 4.f);
			FW->DebugForceAttack(FP);
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("[SHOT] ForceAttack 失敗（player=%s warden=%s）"),
			       FP ? TEXT("ok") : TEXT("なし"), FW ? TEXT("ok") : TEXT("なし"));
		}
	}

	// v27 較正リグ本体: HoldAt を**しない**（ForceAttackSec 版は位置固定 = 必中で、脱出率が測れない）
	if (GXGearForceAttackLoop > 0.f)
	{
		static double NextForceLoopT = -1.0;
		const double NowR = FPlatformTime::Seconds();
		if (NextForceLoopT < 0.0)
		{
			NextForceLoopT = NowR + GXGearForceAttackLoop;
		}
		if (NowR >= NextForceLoopT)
		{
			NextForceLoopT = NowR + GXGearForceAttackLoop;
			APlayerController* LPC = GetWorld()->GetFirstPlayerController();
			AXGearPawn* LP = LPC ? Cast<AXGearPawn>(LPC->GetPawn()) : nullptr;
			AXGearWarden* LW = nullptr;
			float BestD = 1e9f;
			for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
			{
				if (!LP)
				{
					break;
				}
				const float D = FVector::Dist2D(It->GetActorLocation(), LP->GetActorLocation());
				if (D < BestD)
				{
					BestD = D;
					LW = *It;
				}
			}
			if (LP && LW && !LP->IsDying())
			{
				LW->DebugForceAttack(LP);
			}
		}
	}

	const FString Z = CurrentZone();
	ZoneTimeSec.FindOrAdd(Z) += DeltaSeconds;
	if (Z != LastZone)
	{
		if (Z != TEXT("N"))
		{
			int32& N = ZoneEnter.FindOrAdd(Z);
			++N;
			UE_LOG(LogTemp, Log, TEXT("[F1] zone_enter zone=%s n=%d t=%.1f"), *Z, N, SessionTime());
		}
		LastZone = Z;
	}
}

void AXGearF1GameMode::NotifyHeavy(bool bHit, bool bTargetInCombat, bool bOneShotKill)
{
	if (bHit)
	{
		++HeavyHit;
		if (bTargetInCombat)
		{
			++HeavyHitInCombat;
		}
		if (bOneShotKill)
		{
			++OneShotKills;   // v7.1 設計変更2: 回避成立率（F1-3）の分母は共通のまま内訳を持つ
		}
	}
	else
	{
		++HeavyMiss;
	}
	UE_LOG(LogTemp, Log, TEXT("[F1] heavy %s inCombat=%s oneShot=%s (hit=%d miss=%d oneshot=%d)"),
	       bHit ? TEXT("HIT") : TEXT("MISS"), bTargetInCombat ? TEXT("yes") : TEXT("no"),
	       bOneShotKill ? TEXT("yes") : TEXT("no"), HeavyHit, HeavyMiss, OneShotKills);
}

void AXGearF1GameMode::NotifyBoundaryDeaggro()
{
	++BoundaryDeaggro;
	UE_LOG(LogTemp, Log, TEXT("[F1] boundary_deaggro n=%d（釣り出し成立）"), BoundaryDeaggro);
}

void AXGearF1GameMode::RecordEvent(const FString& Event)
{
	Super::RecordEvent(Event);
	if (Event == TEXT("CRYSTAL"))
	{
		ZoneCrystal.FindOrAdd(CurrentZone()) += 1;
	}
	else if (Event == TEXT("MOB_KILL"))
	{
		++MobKills;
	}
}

void AXGearF1GameMode::LogSummary(bool /*bFinal*/)
{
	// 不具合9: VSlice の L-1〜L-8 は出さない。F-1 専用指標のみ（60 秒ごと）
	const float TA = ZoneTimeSec.FindRef(TEXT("A"));
	const float TB = ZoneTimeSec.FindRef(TEXT("B"));
	const float TC = ZoneTimeSec.FindRef(TEXT("C"));
	const float TN = ZoneTimeSec.FindRef(TEXT("N"));
	const float TJr = TA + TB + TC;
	const int32 Att = HeavyHit + HeavyMiss;

	UE_LOG(LogTemp, Warning, TEXT("===== [F1] 中間サマリ t=%.0fs ====="), SessionTime());
	UE_LOG(LogTemp, Warning, TEXT("F1-1 管轄侵入: A=%d B=%d C=%d"),
	       ZoneEnter.FindRef(TEXT("A")), ZoneEnter.FindRef(TEXT("B")), ZoneEnter.FindRef(TEXT("C")));
	UE_LOG(LogTemp, Warning, TEXT("F1-2 滞在秒: A=%.0f B=%.0f C=%.0f 中立=%.0f | 中立:管轄 = %.0f%% : %.0f%%"),
	       TA, TB, TC, TN,
	       (TN + TJr) > 0 ? TN / (TN + TJr) * 100.f : 0.f,
	       (TN + TJr) > 0 ? TJr / (TN + TJr) * 100.f : 0.f);
	UE_LOG(LogTemp, Warning, TEXT("F1-3 重撃: 命中 %d（うち一撃執行 %d）/ 空振り %d（回避成立率 %s）| 命中のうち複合交戦中 %d（🧪 中核指標）"),
	       HeavyHit, OneShotKills, HeavyMiss,
	       Att > 0 ? *FString::Printf(TEXT("%.0f%%"), 100.f * HeavyMiss / Att) : TEXT("N/A"),
	       HeavyHitInCombat);
	UE_LOG(LogTemp, Warning, TEXT("F1-4 境界 deaggro: %d 回（釣り出し指標）"), BoundaryDeaggro);
	UE_LOG(LogTemp, Warning, TEXT("F1-5 クリスタル: A=%d B=%d C=%d 中立=%d"),
	       ZoneCrystal.FindRef(TEXT("A")), ZoneCrystal.FindRef(TEXT("B")),
	       ZoneCrystal.FindRef(TEXT("C")), ZoneCrystal.FindRef(TEXT("N")));
	UE_LOG(LogTemp, Warning, TEXT("F1-6 NaNResets: %d（0 が条件）"), GXGearNaNResetCount);
	// v7.0: ハンドリング/AI の要約（Task D — [HND]/[MOB] の集計行）
	int32 AgCollect = 0, AgHunt = 0, AgFlee = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (const UXGearBotBrain* Br = It->FindComponentByClass<UXGearBotBrain>())
		{
			if (Br->bAgentMode)
			{
				const int32 S = Br->GetAgentState();
				(S == 1 ? AgHunt : (S == 2 ? AgFlee : AgCollect))++;
			}
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("F1-7 [HND] burst=%d dash=%d 壁反発=%d 研ぎ=%.0fs（プレイヤー+機体合算）"),
	       GXGearHndBurstCount, GXGearHndDashCount, GXGearHndBounceCount, GXGearHndGrindSec);
	UE_LOG(LogTemp, Warning, TEXT("F1-8 [MOB] PE撃破=%d | 機体状態 COLLECT=%d HUNT=%d FLEE=%d"),
	       MobKills, AgCollect, AgHunt, AgFlee);
	XGearBotItemSummary();   // 🔴 v62-8 §6: bot のアイテム使用（0 件は 🔴 = 空振りを ✅ にしない）
	// 🔴 v62-10 C-16: 狩り/無狩りの**通時の在庫**と、目標を決めた枝の占有秒。
	//   ここが本版の主証拠 — 「どの枝が bot の時間を食っているか」を秒で名指しする。
	{
		double HuntSec = 0.0, NoHuntSec = 0.0;
		double SrcSec[int32(UXGearBotBrain::EGoalSrc::Max)] = {};
		float MaxStreak = 0.f;
		int32 NBot = 0;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			const UXGearBotBrain* Br = It->FindComponentByClass<UXGearBotBrain>();
			if (!Br || !Br->bAgentMode) { continue; }
			++NBot;
			Br->AppendHuntTotals(HuntSec, NoHuntSec, SrcSec, MaxStreak);
		}
		const double Tot = HuntSec + NoHuntSec;
		FString Hist;
		for (int32 i = 1; i < int32(UXGearBotBrain::EGoalSrc::Max); ++i)
		{
			if (SrcSec[i] <= 0.05) { continue; }
			Hist += FString::Printf(TEXT("%s %.0fs(%.0f%%) ｜ "),
			                        UXGearBotBrain::GoalSrcName(UXGearBotBrain::EGoalSrc(i)),
			                        SrcSec[i], Tot > 0 ? 100.0 * SrcSec[i] / Tot : 0.0);
		}
		// 🔴 v62-11: **ランが自分の設定を名乗る**。cvar 名はログに出ないので、
		//   これが無いと解析側はファイル名から設定を推測することになる（= 別の駆動源の混入と
		//   同じ過ち / docs/56 類型A）。A/B の対照は**ログ自身が言う**こと。
		extern bool XGearBotFix11();
		UE_LOG(LogTemp, Warning,
		       TEXT("[BOT-HUNT] 総括 t=%.0fs 機体 %d 機 BotFix11=%d: 狩っている %.0fs (%.0f%%)"
		            " / 狩っていない %.0fs (%.0f%%) ｜ 無狩り最長連続 %.0fs"),
		       SessionTime(), NBot, XGearBotFix11() ? 1 : 0,
		       HuntSec, Tot > 0 ? 100.0 * HuntSec / Tot : 0.0,
		       NoHuntSec, Tot > 0 ? 100.0 * NoHuntSec / Tot : 0.0, MaxStreak);
		UE_LOG(LogTemp, Warning, TEXT("[BOT-HUNT] 枝の占有秒（合算 %.0fs）: %s"), Tot, *Hist);
		// 🔴 v129 §3: 候補指標のための**分布**を出す（最大値だけでは床が測れない）。
		//   最大値は本質的に暴れるので、中央値・90 分位も併せて出し、
		//   「床がしきい値に対して十分小さい指標」を実測で選べるようにする。
		{
			TArray<float> Runs;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				if (UXGearBotBrain* Br = It->FindComponentByClass<UXGearBotBrain>())
				{
					Br->AppendNoHuntRuns(Runs);
				}
			}
			Runs.Sort();
			const int32 N = Runs.Num();
			auto Q = [&Runs, N](float f) -> float
			{
				return N ? Runs[FMath::Clamp(int32(f * (N - 1)), 0, N - 1)] : 0.f;
			};
			XGearData::FRec(TEXT("hunt"))
				.Add(TEXT("t"), (float)SessionTime())
				.Add(TEXT("bots"), NBot)
				.Add(TEXT("botfix11"), XGearBotFix11())
				.Add(TEXT("huntpct"), Tot > 0 ? float(100.0 * HuntSec / Tot) : 0.f)
				.Add(TEXT("nohunt_max"), MaxStreak)
				.Add(TEXT("nohunt_n"), N)
				.Add(TEXT("nohunt_med"), Q(0.50f))
				.Add(TEXT("nohunt_p90"), Q(0.90f))
				.Add(TEXT("nohunt_mean"), N ? float(NoHuntSec / N) : 0.f)
				.Emit();
			UE_LOG(LogTemp, Warning,
			       TEXT("[BOT-HUNT] 無狩り区間の分布: **%d 区間** ｜ 中央 %.0fs / 90分位 %.0fs"
			            " / 最大 %.0fs"), N, Q(0.50f), Q(0.90f), MaxStreak);
		}
	}
	// 参考帯（暫定 / docs/16 §8b — 貼り付け1回で判定できるよう帯をサマリに同梱）
	UE_LOG(LogTemp, Warning,
	       TEXT("参考帯: F1-1 侵入≥3/5分 | F1-2 中立:管轄 ≈ 40:60 | F1-3 回避 40〜70%% かつ")
	       TEXT("「命中のうち複合交戦中」比率 ≥50%%（🧪 中核 = 単独では避けられ、交戦中に刺さる） | F1-4 ≥1"));
	// v15 タスク1-2: 検収ブロックをログにも出す（tools/xgear_log.py が拾って自動レポート化する）
	{
		TArray<FString> Acc;
		AppendAcceptanceReport(Acc);
		for (const FString& L : Acc)
		{
			UE_LOG(LogTemp, Warning, TEXT("[ACCEPT] %s"), *L);
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("⚠ このサマリを丸ごと CC へ（[LOOP]/[F1]/[WARDEN]/[B3] 生イベント行も添付歓迎）"));
}

void AXGearF1GameMode::NoteAgentHunt(const TCHAR* Arch, bool bVsPlayer)
{
	// v15 検収: 「どの性格の個体が、何回、自分を狙いに来たか」= archetype が実際に分離して
	//   行動したかの機械証明。読める相手になっているかは最終的に Ric の体感だが、
	//   **行動が分離しているか自体は数字で先に判定できる**（要求 1-3）。
	HuntByArch.FindOrAdd(FString(Arch))++;
	if (bVsPlayer)
	{
		HuntVsPlayerByArch.FindOrAdd(FString(Arch))++;
	}
}

void AXGearF1GameMode::AppendAcceptanceReport(TArray<FString>& Out) const
{
	// 🔴 v15 タスク1: Ric が 8 分プレイ中に 7 項目を意識しなくて済むようにする。
	//    プレイ中は「面白いか」だけを見てもらい、**実績は終わってから見せる**。
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;
	}
	Out.Add(TEXT("──────── 検収項目の実績（気づかなくても起きていたこと） ────────"));
	Out.Add(FString::Printf(
		TEXT("A-1 消灯: %d 回 / 計 %.1fs / 見つかった %d 回（%s）"),
		P->StealthUses, P->StealthSecTotal, P->StealthSpottedN,
		P->StealthUses == 0 ? TEXT("🔴 未使用 = C キー") : TEXT("使用あり")));
	Out.Add(FString::Printf(
		TEXT("D-2 下剋上: %d 回（失速させた %d 回中）/ 得点 %.0f（通常の失速 %.0f）"),
		P->UpsetCount, P->StallCredits, P->ScoreFromUpset, P->ScoreFromStall));
	Out.Add(FString::Printf(
		TEXT("C-1 停電: %d 回 / 暗転中に スコア +%.0f・消灯 %d 回・交戦 %d 回"),
		BlackoutCount, P->BlkScoreGain, P->BlkStealthUses, P->BlkClashes));
	Out.Add(FString::Printf(
		TEXT("E-1 寄生: 憑かれた %d 回 / 押し付けた %d 回"),
		P->ParasiteCarried, P->ParasitePushed));
	FString Arch;
	for (const TPair<FString, int32>& Kv : HuntByArch)
	{
		Arch += FString::Printf(TEXT("%s %d回(自機 %d) "), *Kv.Key, Kv.Value,
		                        HuntVsPlayerByArch.FindRef(Kv.Key));
	}
	Out.Add(FString::Printf(TEXT("徘徊機体の狩り: %s"),
	                        Arch.IsEmpty() ? TEXT("（HUNT なし）") : *Arch));
	Out.Add(FString::Printf(TEXT("執行された %d 回（失速中 %d / 非失速の一撃 %d）"),
	                        P->ExecutedN, P->ExecutedWhileVuln, P->ExecutedN - P->ExecutedWhileVuln));
	// v31: 事件と無圧時間率（docs/26 §10。目標 = 前半 ≤30%）
	Out.Add(FString::Printf(
		TEXT("v31 事件: 発火 %d 件（金 %d / 雨 %d / 停電 %d / 同時遊撃 %d）/ 誰も来ない事件 %d"),
		EvtFiredCount, EvtFiredByType[0], EvtFiredByType[1], EvtFiredByType[2], EvtFiredByType[3],
		EvtZeroPart));
	const float F0 = PrsTotal[0] > 0.f ? 100.f * (1.f - PrsPressed[0] / PrsTotal[0]) : 0.f;
	const float F1 = PrsTotal[1] > 0.f ? 100.f * (1.f - PrsPressed[1] / PrsTotal[1]) : 0.f;
	Out.Add(FString::Printf(
		TEXT("v31 無圧時間率: 前半 %.0f%%（目標 ≤30%%）/ 後半 %.0f%%"), F0, F1));
	// v32: 追跡の経済（docs/32。「復讐成立 ×N」のリザルト行 = §5 仕様）
	Out.Add(FString::Printf(
		TEXT("v32 追跡: 復讐成立 ×%d（+%.0f）/ 賞金首を討った %d 回 / 過食に陥った %d 回"),
		P->RevengeDoneN, P->ScoreFromRevenge, P->BountyStalledN, P->GlutN));
}

void AXGearF1GameMode::AppendScreenSummary(TArray<FString>& Out) const
{
	// v12: リザルト内訳（docs/26 §7a Q3 = スコアアタックの決着画面）
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (AXGearPawn* P = Cast<AXGearPawn>(PC->GetPawn()))
		{
			Out.Add(FString::Printf(TEXT("最終スコア %.0f（%d / %d 位）  EVO %d  オーブ通算 %d 個"),
			                        P->Score, RankOf(P), RankTotal(), P->EvoStage, P->OrbTotal));
			Out.Add(FString::Printf(
				TEXT("内訳 PE %.0f / クリスタル %.0f / オーブ %.0f / 周回 %.0f（%d 周） / シャード %.0f"),
				P->ScoreFromMob, P->ScoreFromCrystal, P->ScoreFromOrb, P->ScoreFromLap,
				P->LapsDone(), P->ScoreFromShard));
			Out.Add(FString::Printf(TEXT("執行による損失 %.0f  /  最終フェーズ %s（管轄 ×%.2f）"),
			                        P->ScoreLost, *PhaseName(), XGearGetJurisdictionMul()));
		}
	}

	// 終了画面（不具合16）: F-1 指標の要約。ログの中間/最終サマリと同じ数字を短く出す
	Out.Add(FString::Printf(TEXT("管轄侵入 A=%d B=%d C=%d / 境界deaggro（釣り出し）%d"),
	                        ZoneEnter.FindRef(TEXT("A")), ZoneEnter.FindRef(TEXT("B")),
	                        ZoneEnter.FindRef(TEXT("C")), BoundaryDeaggro));
	Out.Add(FString::Printf(TEXT("重撃: 命中 %d（一撃執行 %d）/ 空振り %d"),
	                        HeavyHit, OneShotKills, HeavyMiss));
	Out.Add(FString::Printf(TEXT("クリスタル %d（A=%d B=%d C=%d 中立=%d）/ PE撃破 %d"),
	                        CountOf(TEXT("CRYSTAL")),
	                        ZoneCrystal.FindRef(TEXT("A")), ZoneCrystal.FindRef(TEXT("B")),
	                        ZoneCrystal.FindRef(TEXT("C")), ZoneCrystal.FindRef(TEXT("N")), MobKills));
	AppendAcceptanceReport(Out);   // v15: 検収項目の実績を終了画面へ
}

// ===================== v12 進行・経済層の実装（docs/26 §7a）==============================

// 🔴 v54 §1: シェルが MATCH に入るまでセッション時計を保留する（docs/53 §1）。
//   これがシェルから試合への**唯一の**作用（もう 1 つは bSessionFrozen = 既存概念の再利用）。
//   シェル無効（xgear.Shell 0）なら常に false = v53 までと完全に同じ挙動。
bool AXGearF1GameMode::IsSessionHeld() const
{
	if (!AXGearShell::ShellEnabled())
	{
		return false;
	}
	return ShellActor && !ShellActor->IsMatchLive();
}

// v54 §1: 試合終了 → シェルの RESULT（docs/53 §3e）。シェル無効なら false = 旧終了画面のまま。
bool AXGearF1GameMode::NotifySessionEndToShell()
{
	if (!AXGearShell::ShellEnabled() || !ShellActor)
	{
		return false;
	}
	bShellOwnsEnd = true;
	ShellActor->NotifyMatchEnded();
	return true;
}

FString AXGearF1GameMode::PhaseName() const
{
	// 🔴 v43（docs/43 §2）: 三幕の名で読む（開拓/群雄/王の刻）。preset 0 = 従来名で完全復帰
	if (GXGearMatchPreset)
	{
		switch (CurPhase)
		{
		case ESesPhase::Gather:   return TEXT("開拓");
		case ESesPhase::Compress: return TEXT("群雄");
		default:                  return TEXT("王の刻");
		}
	}
	switch (CurPhase)
	{
	case ESesPhase::Gather:   return TEXT("収集期");
	case ESesPhase::Compress: return TEXT("圧縮期");
	default:                  return TEXT("収束期");
	}
}

bool AXGearF1GameMode::IsInAnyJurisdiction(const FVector& LocCm) const
{
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (It->bTerritorial && FVector::Dist2D(LocCm, It->PatrolCenter) / M2CM <= It->JurisdictionR())
		{
			return true;
		}
	}
	return false;
}

int32 AXGearF1GameMode::RankTotal() const
{
	int32 N = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (*It)
		{
			++N;   // 🔴 終了画面では全 Pawn が凍結されるため、凍結を除外すると順位が 1/1 になる
		}
	}
	return FMath::Max(1, N);
}

int32 AXGearF1GameMode::RankOf(const AXGearPawn* P) const
{
	if (!P)
	{
		return 0;
	}
	int32 Rank = 1;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (*It && *It != P && It->Score > P->Score)
		{
			++Rank;
		}
	}
	return Rank;
}

// ================= v18 王（THE KING）第1段（正典 docs/30）==============================
// 走行面（角丸正方形）の中心線までの距離 [m]。角丸長方形の符号付き距離の標準形。
float AXGearF1GameMode::LaneOffsetM(const FVector& LocCm) const
{
	const float b = F2_LoopA - F2_LoopRc;
	const float qx = FMath::Abs(LocCm.X / M2CM) - b;
	const float qy = FMath::Abs(LocCm.Y / M2CM) - b;
	const float outside = FVector2D(FMath::Max(qx, 0.f), FMath::Max(qy, 0.f)).Size();
	const float inside = FMath::Min(FMath::Max(qx, qy), 0.f);
	return FMath::Abs(outside + inside - F2_LoopRc);
}

// 🔴 通路保証（docs/30 §4.3 / docs/26「閉じ込め即死の禁止」の水平展開）
//    候補地点で**本線を横断する断面**を 1m 刻みで走査し、致死状態の触手 + 候補で塞がれない
//    最長の連続自由区間を返す。これが KING_LaneMinM(8m) を下回る配置は棄却する。
float AXGearF1GameMode::LaneFreeGapM(const FVector& CandCm, const AXGearTendril* Ignore) const
{
	if (LaneOffsetM(CandCm) > KING_LaneHalfM + KING_TendrilRM)
	{
		return 999.f;   // 走路の外 = 通行を塞ぎようがない
	}
	// 断面の向き = 中心線からの法線（LaneOffset の勾配を数値微分）
	const float H = 100.f;
	const float Gx = LaneOffsetM(CandCm + FVector(H, 0, 0)) - LaneOffsetM(CandCm - FVector(H, 0, 0));
	const float Gy = LaneOffsetM(CandCm + FVector(0, H, 0)) - LaneOffsetM(CandCm - FVector(0, H, 0));
	FVector2D N(Gx, Gy);
	if (N.IsNearlyZero())
	{
		N = FVector2D(1.f, 0.f);
	}
	N.Normalize();
	TArray<FVector> Blockers;
	for (TActorIterator<AXGearTendril> It(GetWorld()); It; ++It)
	{
		if (*It != Ignore && It->IsLethal())
		{
			Blockers.Add(It->GetActorLocation());
		}
	}
	int32 Best = 0, Run = 0;
	for (int32 i = -int32(KING_LaneHalfM); i <= int32(KING_LaneHalfM); ++i)
	{
		const FVector S = CandCm + FVector(N.X, N.Y, 0.f) * float(i) * M2CM;
		// 🔴 走路の外は「通行できる」ではない。候補から ±20m 走査すると走路外まで数え、
		//    自由幅を**過大評価**する（= 8m 保証が甘くなる）。走路外は塞がれている扱いにする。
		bool bBlocked = (LaneOffsetM(S) > KING_LaneHalfM)
			|| (FVector::Dist2D(S, CandCm) / M2CM <= KING_TendrilRM);   // 走路外 or 候補自身
		for (const FVector& B : Blockers)
		{
			if (!bBlocked && FVector::Dist2D(S, B) / M2CM <= KING_TendrilRM)
			{
				bBlocked = true;
			}
		}
		Run = bBlocked ? 0 : Run + 1;
		Best = FMath::Max(Best, Run);
	}
	return float(Best);
}

// 🔴 「壺が閉じる」を数値にする（Ric 要求）: 本線（角丸正方形の帯）の**可通行面積**を実測する。
//    弧長 S で中心線上の点と法線を返し、横断方向に走査して塞がれていないセルを数える。
static void LoopPointAt(float S, FVector2D& P, FVector2D& N)
{
	using namespace XGearTuning;
	const float b = F2_LoopA - F2_LoopRc;       // 直線半長
	const float Ls = 2.f * b;                   // 直線 1 本の長さ
	const float La = 0.5f * PI * F2_LoopRc;     // 角 1 つの弧長
	const float Total = 4.f * (Ls + La);
	S = FMath::Fmod(FMath::Fmod(S, Total) + Total, Total);
	// 東直線 → 北東角 → 北直線 → 北西角 → 西直線 → 南西角 → 南直線 → 南東角
	const float Cx[4] = { b,  -b, -b,  b };     // 角の中心（NE, NW, SW, SE）
    const float Cy[4] = { b,   b, -b, -b };
	for (int32 i = 0; i < 4; ++i)
	{
		// 直線部（i=0: 東 x=+A, y: -b→+b / 反時計回り）
		if (S < Ls)
		{
			const float t = -b + S;
			switch (i)
			{
			case 0: P = FVector2D(F2_LoopA, t);  N = FVector2D(1, 0);  break;
			case 1: P = FVector2D(-t, F2_LoopA); N = FVector2D(0, 1);  break;
			case 2: P = FVector2D(-F2_LoopA, -t); N = FVector2D(-1, 0); break;
			default: P = FVector2D(t, -F2_LoopA); N = FVector2D(0, -1); break;
			}
			return;
		}
		S -= Ls;
		if (S < La)
		{
			const float a0 = -PI * 0.5f + i * (PI * 0.5f) + PI * 0.5f;   // 各角の開始角
			const float a = a0 + (S / La) * (PI * 0.5f);
			P = FVector2D(Cx[i] + F2_LoopRc * FMath::Cos(a), Cy[i] + F2_LoopRc * FMath::Sin(a));
			N = FVector2D(FMath::Cos(a), FMath::Sin(a));
			return;
		}
		S -= La;
	}
	P = FVector2D(F2_LoopA, 0.f);
	N = FVector2D(1.f, 0.f);
}

bool AXGearF1GameMode::TrySpawnTendril()
{
	// 生成位置 = **管轄拡大の帯**（境界から広がるぶん = 拡大の身体）
	TArray<AXGearWarden*> Ws;
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (It->bTerritorial)
		{
			Ws.Add(*It);
		}
	}
	if (Ws.Num() == 0)
	{
		return false;
	}
	AXGearWarden* W = Ws[FMath::RandHelper(Ws.Num())];
	const float RBase = W->JurisdictionRadiusM;
	const float RNow = W->JurisdictionR();
	const bool bWide = (RNow > RBase * 1.02f);
	const float RLo = bWide ? RBase : RBase * 0.94f;
	const float RHi = bWide ? RNow : RBase * 1.06f;
	FVector Cand;
	if (bGazeActive && FMath::FRand() < KING_GazeBias && !GazeLoc.IsNearlyZero())
	{
		// 視線の下は触手が濃い（docs/30 §3.2 = **1 位の周囲が最も危険になる**）
		const float A = FMath::FRandRange(0.f, 2.f * PI);
		const float R = FMath::FRandRange(0.f, KING_GazeRM) * M2CM;
		Cand = FVector(GazeLoc.X + R * FMath::Cos(A), GazeLoc.Y + R * FMath::Sin(A), 0.f);
	}
	else
	{
		const float A = FMath::FRandRange(0.f, 2.f * PI);
		const float R = FMath::FRandRange(RLo, RHi) * M2CM;
		Cand = FVector(W->PatrolCenter.X + R * FMath::Cos(A),
		               W->PatrolCenter.Y + R * FMath::Sin(A), 0.f);
	}

	// 🔴 規則①: 機体から 12m 以内には生えない（K-0.2 = 足元から生えて即死しない）
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (*It && !It->IsDying()
			&& FVector::Dist2D(It->GetActorLocation(), Cand) / M2CM < KING_NoSpawnM)
		{
			++KingRejectNear;
			return false;
		}
	}
	// 🔴 規則②: 通路幅 8m を保証（閉じ込め即死の禁止）
	const float Gap = LaneFreeGapM(Cand, nullptr);
	if (Gap < KING_LaneMinM)
	{
		++KingRejectLane;
		return false;
	}
	FHitResult Hit;
	FCollisionQueryParams QP(SCENE_QUERY_STAT(KingTendril), false);
	const float GZ = GetWorld()->LineTraceSingleByChannel(
		Hit, FVector(Cand.X, Cand.Y, 6000.f), FVector(Cand.X, Cand.Y, -6000.f), ECC_Visibility, QP)
		? Hit.ImpactPoint.Z : 0.f;
	// 🔴 v18 実測で判明した設計の穴（正直に記録）:
	//    点在する触手では**盤面が変わらない**。実測 = 密度 ×4 でも可通行 **99.9%**。
	//    幹 1 本が塞ぐのは π·2.2² ≈ 15m²、走行面は 34,623m² なので 16 本でも 0.7% にしかならない。
	//    「壺が閉じる」は**面積ではなく走行線が脅かされるか**で決まる。
	//    → 一定確率で **本線を横断する壁**として生やし、**通れる隙間を必ず 1 つ残す**。
	//      docs/30 §4.3「格子＋通路保証」の実装形であり、8m 保証と両立する。
	// 🔴 v23 実測の是正: 候補は管轄の帯（円）から選ぶので**大半が走路の外**に落ち、
	//    壁になれる候補が少なかった（制約断面 1〜2/120 = 走行線がほとんど脅かされない）。
	//    → **壁にするときは候補を本線の上へ寄せる**（弧長からコース中心線を直接引く）。
	//    柱そのものは従来どおり管轄の帯にも生える（管轄拡大の身体という意味は維持）。
	bool bWantWall = (FMath::FRand() < KING_WallChance);
	if (bWantWall)
	{
		FVector2D LC, LN;
		const float Perim2 = 4.f * (2.f * (F2_LoopA - F2_LoopRc)) + 2.f * PI * F2_LoopRc;
		LoopPointAt(FMath::FRandRange(0.f, Perim2), LC, LN);
		const FVector OnLoop(LC.X * M2CM, LC.Y * M2CM, 0.f);
		// 管轄の圧である以上、どれかの管轄に属する位置に限る（無関係な場所には生えない）
		bool bInJur = false;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (It->bTerritorial
				&& FVector::Dist2D(OnLoop, It->PatrolCenter) / M2CM <= It->JurisdictionR())
			{
				bInJur = true;
				break;
			}
		}
		if (bInJur)
		{
			Cand = OnLoop;
		}
		else
		{
			bWantWall = false;
		}
	}
	if (bWantWall && LaneOffsetM(Cand) <= KING_LaneHalfM)
	{
		const float H2 = 100.f;
		const float gx = LaneOffsetM(Cand + FVector(H2, 0, 0)) - LaneOffsetM(Cand - FVector(H2, 0, 0));
		const float gy = LaneOffsetM(Cand + FVector(0, H2, 0)) - LaneOffsetM(Cand - FVector(0, H2, 0));
		FVector2D Nw(gx, gy);
		if (!Nw.IsNearlyZero())
		{
			Nw.Normalize();
			const float GapC = FMath::FRandRange(-KING_LaneHalfM * 0.55f, KING_LaneHalfM * 0.55f);
			const float GapH = KING_LaneMinM * 0.5f + KING_TendrilRM;   // 8m を必ず残す
			int32 Made = 0;
			for (float off = -KING_LaneHalfM; off <= KING_LaneHalfM; off += KING_TendrilRM * 1.7f)
			{
				if (FMath::Abs(off - GapC) < GapH)
				{
					continue;   // ここが「通れる隙間」
				}
				const FVector Pw = Cand + FVector(Nw.X, Nw.Y, 0.f) * off * M2CM;
				bool bNear = false;
				for (TActorIterator<AXGearPawn> It2(GetWorld()); It2; ++It2)
				{
					if (*It2 && !It2->IsDying()
						&& FVector::Dist2D(It2->GetActorLocation(), Pw) / M2CM < KING_NoSpawnM)
					{
						bNear = true;
						break;
					}
				}
				if (bNear)
				{
					continue;   // 12m 規則は壁でも例外にしない
				}
				FHitResult H3;
				FCollisionQueryParams Q3(SCENE_QUERY_STAT(KingWall), false);
				const float Z3 = GetWorld()->LineTraceSingleByChannel(
					H3, FVector(Pw.X, Pw.Y, 6000.f), FVector(Pw.X, Pw.Y, -6000.f), ECC_Visibility, Q3)
					? H3.ImpactPoint.Z : 0.f;
				const FTransform Xw(FVector(Pw.X, Pw.Y, Z3));
				if (AXGearTendril* Tw = GetWorld()->SpawnActorDeferred<AXGearTendril>(
						AXGearTendril::StaticClass(), Xw, nullptr, nullptr,
						ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
				{
					Tw->SpawnTag = TEXT("WALL");
					Tw->FinishSpawning(Xw);
					++KingSpawned;
					++Made;
				}
			}
			if (Made > 0)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[KING] 壁 生成: 幹 %d 本を本線横断に並べ、隙間 %.0fm を 1 つ残した（走行線を脅かす）"),
				       Made, GapH * 2.f);
				return true;
			}
		}
	}
	const FTransform Xf(FVector(Cand.X, Cand.Y, GZ));
	if (AXGearTendril* T = GetWorld()->SpawnActorDeferred<AXGearTendril>(
			AXGearTendril::StaticClass(), Xf, nullptr, nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
	{
		T->SpawnTag = W->ModelKey.IsEmpty() ? FString(TEXT("JUR")) : W->ModelKey;
		T->FinishSpawning(Xf);
		++KingSpawned;
		LastMinGapM = FMath::Min(LastMinGapM, Gap);
		return true;
	}
	return false;
}

// ---- 🔴 v57 §1（docs/57）: MARKED の付与・解除・執行・頭上の光柱 ----------------------
//   死の経路は執行のみ（不変）。MARKED は「予告つきの死」であり、
//   §2b.2 の三段（光条が降りる → MARKED 表示 → ルナ・マータ出現）で必ず気づける。
void AXGearF1GameMode::SetMarked(AXGearPawn* P, const TCHAR* Why)
{
	if (!P || P->IsMarked())
	{
		return;
	}
	// 🔴 v62-4 §1: 王の治世中は既存のマーク/Luna 召喚を止める（王の視線が執行を担う = Luna 退去の維持）。
	if (bKingReign)
	{
		return;
	}
	// ══════ 🔴 v188 §1: **ここが単一の扉**（docs/72 §3）══════
	//   MARKED は「予告つきの死」= 執行とその告知の束。執行を撤廃した以上、束ごと通さない。
	//   この 1 行で止まるもの（= 下流を個別に消さない理由）:
	//     ① HUD の MARKED（DrawMarked は !IsMarked() で即 return）
	//     ② 頭上の光柱（この関数の末尾で spawn している。§25z / docs/70 §3）
	//     ③ 猶予・降下・執行（TickMarkedLife は GazeTarget を見る）
	//     ④ なすりつけ（TryMarkTransfer は From->IsMarked() を要求する）
	//     ⑤ bot の反応（XGearBotBrain の IsMarked()）
	if (GXGearLunaMark == 0)
	{
		if (!bLunaMarkOffLogged)
		{
			bLunaMarkOffLogged = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[LUNA] v188: 捕捉を通さない（%s を MARKED にしない）— ルナは 1 位の標識。"
			            "止まるもの = HUD MARKED / 頭上の柱 / 猶予 / 降下 / 執行 / なすりつけ / bot 反応"
			            "（旧挙動は xgear.LunaMark 1）"), *P->GetName());
		}
		return;
	}
	P->bMarked = true;
	P->MarkLeftSec = V57::MarkGraceSec;
	GazeTarget = P;
	MarkedOnce.Add(P);   // v58 §1e: 未捕捉優先の母集団管理
	if (P->IsPlayerControlled()) { bPlayerMarkedOnce = true; }   // v59 §4: 第1回プレイヤー確定は一度きり
	XferCand = nullptr;
	XferHoldT = 0.f;
	// §3: 執行の実体を召喚（§2b.2 の三段予告の三段目。遠方から泳いで来る）
	Luna = AXGearLunaMater::Summon(GetWorld(), P);
	Announce(1, TEXT("王の視線が降りた"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[MARK] 🔴 捕捉 → %s（%s / 猶予 %.0fs）— 逃げても解決しない。**誰かに渡せ**"),
	       *P->GetName(), Why, V57::MarkGraceSec);
	// 頭上の光柱（他者への可読 = docs/57 §1。§2 で撤去した狩場柱とは別物 = 唯一許される柱）
	if (!MarkPillar.IsValid())
	{
		if (UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr,
		                                               TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
		{
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			// 🔴 基部を +6m 浮かせる: 柱は**他者への可読装置**であって、
			//   標的本人の視界を潰す装置ではない。実測で、標的の追跡カメラが柱の発光に
			//   呑まれて**画面全体がピンク一色**になった（§2.1 違反・docs/13 §19 の型）。
			AStaticMeshActor* Pl = GetWorld()->SpawnActor<AStaticMeshActor>(
				AStaticMeshActor::StaticClass(),
				P->GetActorLocation()
					+ FVector(0, 0, (V57::MarkPillarHM * 0.5f + 6.f) * M2CM),
				FRotator::ZeroRotator, SP);
			if (Pl)
			{
				Pl->SetMobility(EComponentMobility::Movable);
				Pl->SetActorEnableCollision(false);
				// 🔴 本人からは見えない（bOwnerNoSee）。柱は「自分が狙われている」の表示ではなく
				//   「あいつが狙われている」の表示。本人には HUD の猶予表示と光条が既にある。
				Pl->SetOwner(P);
				if (UStaticMeshComponent* MC = Pl->GetStaticMeshComponent())
				{
					MC->SetStaticMesh(Cyl);
					MC->SetWorldScale3D(FVector(V57::MarkPillarRM, V57::MarkPillarRM,
					                            V57::MarkPillarHM));
					MC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					MC->SetCastShadow(false);
					MC->SetOwnerNoSee(true);   // v57: 標的本人の画面には出さない
					if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(
							Pl, FLinearColor(2.1f, 1.35f, 0.42f), 1.6f))   // 琥珀 = 王の系譜
					{
						MC->SetMaterial(0, Mid);
					}
				}
				MarkPillar = Pl;
			}
		}
	}
}

void AXGearF1GameMode::ClearMarked(AXGearPawn* P, const TCHAR* Why)
{
	if (P)
	{
		P->bMarked = false;
		P->MarkLeftSec = 0.f;
	}
	if (GazeTarget.Get() == P)
	{
		GazeTarget = nullptr;
	}
	MarkRecatchT = V57::MarkRecatchSec;
	GazePick = nullptr;
	GazePickT = KingRand.FRandRange(V57::MarkPickMinSec, V57::MarkPickMaxSec);
	// ルナの後始末: Approach 中なら退去（Dive/Leave は自分で完結する）
	if (AXGearLunaMater* L = Luna.Get())
	{
		// Dive/Leave 中は自分で完結する（執行→上昇→消滅）。ここで消すと演出が切れる
		if (!L->IsBusy())
		{
			L->Dismiss(Why);
			Luna = nullptr;
		}
	}
	if (AActor* Pl = MarkPillar.Get())
	{
		Pl->Destroy();
	}
	MarkPillar = nullptr;
	UE_LOG(LogTemp, Log, TEXT("[MARK] 解除（%s / %s）→ 視線は巡回へ復帰"),
	       P ? *P->GetName() : TEXT("?"), Why);
}

// 🔴 v57 §2: なすりつけ。**本作で初めて「他人を差し出すことでしか助からない」機構。**
//   経路 = A: 接近 8m/0.8s（TickKing 内で追尾）/ B: Clash 即時（XGearPawn の Clash 解決から）。
void AXGearF1GameMode::TryMarkTransfer(AXGearPawn* From, AXGearPawn* To, const TCHAR* Route)
{
	if (!From || !To || From == To || !From->IsMarked())
	{
		return;
	}
	if (To->IsDying() || To->bSessionFrozen || To->MarkImmuneSec > 0.f)
	{
		return;
	}
	// 渡す側の後始末（光柱は GazeTarget 追従なので自動で移る = 「滑って移る」は
	//   MarkStickMps の追従が担う。8m ≈ 0.24s で滑る = docs/57 §2 の 0.4s 級）
	From->bMarked = false;
	From->MarkLeftSec = 0.f;
	From->MarkImmuneSec = V57::XferImmuneSec;   // 即座に返らない
	// 受ける側 = 猶予リセット（docs/57 §2）
	To->bMarked = true;
	To->MarkLeftSec = V57::MarkGraceSec;
	GazeTarget = To;
	XferCand = nullptr;
	XferHoldT = 0.f;
	if (AXGearLunaMater* L = Luna.Get())
	{
		L->SetQuarry(To, Route);   // 消えずに新標的へ泳ぐ
	}
	Announce(1, TEXT("視線が移った"));
	++MarkXferCount;
	UE_LOG(LogTemp, Warning,
	       TEXT("[MARK] 🔴 なすりつけ成立 #%d（%s）: %s → %s（免疫 %.0fs / 新猶予 %.0fs）"
	            "— 生き延びるために他人を差し出した"),
	       MarkXferCount, Route, *From->GetName(), *To->GetName(),
	       V57::XferImmuneSec, V57::MarkGraceSec);
}

void AXGearF1GameMode::ExecuteMarked(AXGearPawn* P)
{
	if (!P)
	{
		return;
	}
	ClearMarked(P, TEXT("執行"));
	// 死の経路 = 執行のみ（既存の執行と同じ入口を使う。新しい死に方を作らない）
	P->ExecuteKill(nullptr, TEXT("製品:猶予切れ(視線)"));
	Announce(1, TEXT("王が刈り取った"));
}

void AXGearF1GameMode::TickMarkPillar(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickMarkPillar");
	AActor* Pl = MarkPillar.Get();
	AXGearPawn* P = GazeTarget.Get();
	if (!Pl)
	{
		return;
	}
	if (!P || !P->IsMarked())
	{
		Pl->Destroy();
		MarkPillar = nullptr;
		return;
	}
	Pl->SetActorLocation(P->GetActorLocation()
		+ FVector(0, 0, (V57::MarkPillarHM * 0.5f + 6.f) * M2CM));
}

// ══════════ 🔴 v188 §1（docs/72 §3 / Ric 裁定）: ルナ・マータ = スコア 1 位の標識 ══════════
//   「1 位がここに居る」という**情報の不利**を与えるのが目的（Ric 原文）。
//   執行しない / UI を出さない / 柱を置かない。運ぶのはルナ自身の姿と光だけ。
void AXGearF1GameMode::TickLunaLeader(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickLunaLeader");
	// 🔴 通時の census（docs/40 §0 の「定期 census」の作法）。終了に届かない無人ランでも
	//   「執行が何件起きたか」が残る。モードに関係なく回す = 旧挙動でも比較できる。
	DeathCensusT -= Dt;
	if (DeathCensusT <= 0.f)
	{
		DeathCensusT = 60.f;
		LunaDeathCensus(TEXT("通時 60s"));
		LunaReadTable(TEXT("通時 60s"));
	}
	// Dt==0 = 確認部屋からの強制評価。出なかったときに**理由を名指しする**（推測で直さない）。
	const bool bForced = (Dt <= 0.f);
	if (GXGearLunaMark != 0 || bKingReign)
	{
		if (bForced) { UE_LOG(LogTemp, Error, TEXT("[LUNA] 強制評価が戻った: LunaMark=%d 治世=%d"),
		                      GXGearLunaMark, bKingReign ? 1 : 0); }
		return;   // 旧挙動（視線で捕捉して執行）/ 王の治世（Luna は退去している）
	}
	// 🔴 確認部屋でも**この関数**が標識を付ける（docs/66 §7 / §5.32 = 別経路で湧かせない）。
	//   部屋はセッション時計の外に居るので、残り時間の門だけでは部屋から判定できない。
	const bool bPracLive = ShellActor && ShellActor->IsPracticeLive();
	if (SessionRemaining() < 0.f && !bPracLive)
	{
		if (bForced) { UE_LOG(LogTemp, Error,
		                      TEXT("[LUNA] 強制評価が戻った: 残り %.1fs / 部屋 %d"),
		                      SessionRemaining(), bPracLive ? 1 : 0); }
		return;
	}
	// 🔴 読める距離の計測は**この下の early-return より前**で回す。
	//   初版はこれを関数末尾に置き、0.5s の間引きに阻まれて 220s で標本 4 本しか出なかった。
	TickLunaRead(Dt, Luna.Get(), LunaLeader.Get());

	// 1 位の再評価は 0.5s ごと（毎 tick の全機走査を避ける。入れ替わりの検出には十分）
	LunaLeaderT -= Dt;
	if (LunaLeaderT > 0.f)
	{
		if (bForced) { UE_LOG(LogTemp, Error, TEXT("[LUNA] 強制評価が戻った: 間引き %.2fs"),
		                      LunaLeaderT); }
		return;
	}
	LunaLeaderT = 0.5f;

	// ---- スコア 1 位（生存・非凍結）。同点は現 1 位を維持 = 標識がぱたつかない ----
	AXGearPawn* Best = nullptr;
	int32 NLive = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsDying() || P->bSessionFrozen)
		{
			continue;
		}
		++NLive;
		if (!Best || P->Score > Best->Score)
		{
			Best = P;
		}
	}
	AXGearPawn* Cur = LunaLeader.Get();
	if (Cur && !Cur->IsDying() && !Cur->bSessionFrozen && Best
	    && FMath::IsNearlyEqual(Cur->Score, Best->Score))
	{
		Best = Cur;   // 同点なら据え置き
	}
	// 🔴 「1 位」は誰かが得点して初めて意味を持つ。t=0 は全員 0 点の同点なので、
	//   ここを素通りさせると**任意の 1 機**に標識が付く（= 1 位でないものに付く = 嘘の情報）。
	//   出現時刻は docs/72 §3 に記述がない → 「1 位が生まれた瞬間」を採り [Q] で確認する。
	if (!Best || Best->Score <= 0.f)
	{
		if (bForced) { UE_LOG(LogTemp, Error, TEXT("[LUNA] 強制評価が戻った: 1 位 %s %.0f 点"),
		                      Best ? *Best->GetName() : TEXT("(無し)"), Best ? Best->Score : 0.f); }
		return;
	}

	// ---- ルナが居なければ呼ぶ / 1 位が変わったら**乗り換える**（消して出し直さない）----
	AXGearLunaMater* L = Luna.Get();
	if (!L)
	{
		L = AXGearLunaMater::Summon(GetWorld(), Best);
		Luna = L;
		LunaLeader = Best;
		if (L)
		{
			L->SetMarkerMode(true);
			UE_LOG(LogTemp, Warning,
			       TEXT("[LUNA] v188 標識: 1 位 %s（%.0f 点 / 生存 %d 機）に付いた — 執行しない"),
			       *Best->GetName(), Best->Score, NLive);
		}
		return;
	}
	L->SetMarkerMode(true);
	if (Cur != Best)
	{
		// 🔴 「1 位が入れ替わったとき、移動が読める」= 消して湧かせ直すと読めない。
		//   既にある個体が泳いで移る（docs/57 §3「消えずに新標的へ」と同じ作法）。
		const float GapM = Cur ? FVector::Dist(Cur->GetActorLocation(), Best->GetActorLocation()) / M2CM
		                       : 0.f;
		++LunaSwapCount;
		UE_LOG(LogTemp, Warning,
		       TEXT("[LUNA] 🔴 1 位交代 #%d: %s(%.0f 点) → %s(%.0f 点) 距離 %.0fm — "
		            "ルナが泳いで移る（%.1fm/s = %.1fs 級で届く）"),
		       LunaSwapCount, Cur ? *Cur->GetName() : TEXT("(無し)"), Cur ? Cur->Score : 0.f,
		       *Best->GetName(), Best->Score, GapM,
		       FMath::Max(4.f, Best->VMaxEff()) * V57::LunaSpeedK,
		       GapM / FMath::Max(1.f, FMath::Max(4.f, Best->VMaxEff()) * V57::LunaSpeedK));
		L->SetQuarry(Best, TEXT("1 位交代"));
		LunaLeader = Best;
	}
	// 🔴 両側の片側（「1 位に付いていること」）を**分母つきで**主張する。
	//   交代ログだけでは「移った」しか言えず、「ずっと付いている」は言えない。
	//   再評価のたびに不変条件（ルナの標的 == 現在の 1 位）を突き合わせ、破れを数える。
	++LunaFollowN;
	if (L->Quarry() != Best)
	{
		++LunaFollowMiss;
		UE_LOG(LogTemp, Error,
		       TEXT("[LUNA] 🔴 標的が 1 位でない: ルナ=%s / 1 位=%s（破れ %d / 標本 %d）"),
		       L->Quarry() ? *L->Quarry()->GetName() : TEXT("(無し)"), *Best->GetName(),
		       LunaFollowMiss, LunaFollowN);
	}

}

// 🔴 v188 §1: **読める距離を数で（距離 × 占有 px）**
//   Luna 側の [FEAT] は「自機が標的のとき」= 1 位のときしか出ない。
//   標識の趣旨は**他人から読める**ことなので、**標的でない自機の視点**から測る。
//
//   🔴 初版は自分の計器を 2 つ壊していた（実測で名指しし、両方直した）:
//     ① **標本が 4 本しか出なかった**。1 位の再評価（0.5s）の early-return より
//        後ろで `LunaReadT -= Dt` を引いていたため、2.0s ぶん減らすのに実 62s かかった。
//        → 間引きは**関数の冒頭**で、毎 tick 引く。
//     ② **幾何予測が水平 FOV を使っていた**。UE の GetFOVAngle() は**水平**なので、
//        縦方向の px を出すには**縦 FOV**（アスペクトで変換）が要る。
//        81m で 実測 72px 対 予測 42px の食い違いが出て、縦 FOV に直すと 74.6px で一致。
//        = 食い違っていたのは**予測側**だった（同じ量を 2 通りで測ったから分かった）。
//     ③ 画角外のとき `ProjectWorldLocationToScreen` の Y はもう透視投影ではない。
//        その値を「占有 px」として出すと**距離とともに増える嘘**になる（227m で 78px）。
//        → 画角外は**測れないと書く**（数字を出さない）。
void AXGearF1GameMode::TickLunaRead(float Dt, AXGearLunaMater* L, AXGearPawn* Lead)
{
	XGEAR_GT_SCOPE("F1GameMode.TickLunaRead");
	LunaReadT -= Dt;
	if (LunaReadT > 0.f || !L)
	{
		return;
	}
	LunaReadT = 2.0f;
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* Me = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!Me)
	{
		return;
	}
	const FVector LLoc = L->GetActorLocation();
	const float DistM = FVector::Dist(Me->GetActorLocation(), LLoc) / M2CM;
	FVector2D SP(0.f, 0.f), SPtop(0.f, 0.f);
	int32 VX = 0, VY = 0;
	PC->GetViewportSize(VX, VY);
	const bool bA = PC->ProjectWorldLocationToScreen(LLoc, SP);
	const bool bB = PC->ProjectWorldLocationToScreen(
		LLoc + FVector(0, 0, V57::LunaSpanM * M2CM), SPtop);
	// 🔴 画面内の判定を先に行う。画角外の投影 Y は透視投影ではないので px を名乗らせない。
	const bool bOn = bA && bB && SP.X >= 0.f && SP.X <= VX && SP.Y >= 0.f && SP.Y <= VY;
	const float OccPx = bOn ? FMath::Abs(SP.Y - SPtop.Y) : -1.f;
	// 🔴 同じ量を 2 通りで測る: 投影の実測と、画角からの幾何予測（縦 FOV で）
	const float FovH = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetFOVAngle() : 90.f;
	const float Aspect = (VY > 0) ? float(VX) / float(VY) : 1.7778f;
	const float TanV = FMath::Tan(FMath::DegreesToRadians(FovH * 0.5f)) / FMath::Max(0.01f, Aspect);
	const float PredPx = (DistM > 0.1f)
		? (V57::LunaSpanM * VY) / (2.f * DistM * FMath::Max(0.001f, TanV)) : -1.f;
	// 距離帯ごとに実測を溜める（1 本の標本で「読める距離」を名乗らない）
	const int32 Bin = (DistM < 40.f) ? 0 : (DistM < 80.f) ? 1 : (DistM < 120.f) ? 2
	                : (DistM < 160.f) ? 3 : (DistM < 220.f) ? 4 : 5;
	++LunaReadN[Bin];
	// 外れた軸の内訳（横だけ = 向いていないだけ / 縦を含む = カメラが見上げられない疑い）
	if (!bOn)
	{
		if (SP.Y < 0.f || SP.Y > VY) { ++LunaOffVert; } else { ++LunaOffHoriz; }
	}
	if (bOn)
	{
		++LunaReadOnN[Bin];
		LunaReadPxSum[Bin] += OccPx;
		LunaReadPxMin[Bin] = (LunaReadOnN[Bin] == 1) ? OccPx : FMath::Min(LunaReadPxMin[Bin], OccPx);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[LUNA-READ] 自機 %s（標的=%s）→ ルナ 距離 **%.0fm** ｜ %s ｜ 帯 %d"),
	       *Me->GetName(), (Me == Lead) ? TEXT("自分") : TEXT("他者"), DistM,
	       bOn ? *FString::Printf(
	                 TEXT("占有 **%.0fpx**（幾何予測 %.0fpx / 差 %.0f%% / 縦FOV %.0f° / %dx%d）→ %s"),
	                 OccPx, PredPx, 100.f * FMath::Abs(OccPx - PredPx) / FMath::Max(1.f, PredPx),
	                 2.f * FMath::RadiansToDegrees(FMath::Atan(TanV)), VX, VY,
	                 (OccPx >= V57::LunaMinOccPx) ? TEXT("読める") : TEXT("△ 小さい"))
	          // 🔴 画角外の**理由を分ける**。「横を向いている（自然）」と
	          //   「頭上にあってカメラが見上げられない（欠陥）」は別の話なので、
	          //   どちらなのかを推測せず軸で名指しする（カメラは pitch 固定 = CLAUDE.md §8）。
	          : *FString::Printf(
	                 TEXT("🔴 画角外 = **占有は測れない**（幾何予測なら %.0fpx 相当）"
	                      " ｜ 投影 (%.0f,%.0f)/(%d,%d) 外れた軸 = %s%s｜仰角 %.1f°"),
	                 PredPx, SP.X, SP.Y, VX, VY,
	                 (!bA || SP.X < 0.f || SP.X > VX) ? TEXT("横") : TEXT(""),
	                 (SP.Y < 0.f || SP.Y > VY) ? TEXT("縦") : TEXT(""),
	                 FMath::RadiansToDegrees(FMath::Atan2(
	                     LLoc.Z - Me->GetActorLocation().Z,
	                     FMath::Max(1.f, FVector::Dist2D(LLoc, Me->GetActorLocation()))))),
	       Bin);
}

// 🔴 距離 × 画素の表（1 本の標本で「読める」と言わないための分母つき集計）
void AXGearF1GameMode::LunaReadTable(const TCHAR* Tag)
{
	static const TCHAR* Lbl[6] = { TEXT("  〜40m"), TEXT(" 40〜80m"), TEXT(" 80〜120m"),
	                               TEXT("120〜160m"), TEXT("160〜220m"), TEXT("220m〜") };
	FString S;
	int32 TotN = 0, TotOn = 0;
	for (int32 i = 0; i < 6; ++i)
	{
		TotN += LunaReadN[i];
		TotOn += LunaReadOnN[i];
		// 🔴 v189 §3: **2 つの量を混ぜない**（§5.33 = どちらを測ったかを列名で示す）。
		//   [A] 気づく機会 = 画角に入っていた割合。カメラが向いていなければ下がる。
		//       これは**設計の情報**（Ric 判定用）であって、光学の良し悪しではない。
		//   [B] 見れば読めるか = **框に入っていたときだけ**の占有 px。こちらが光学。
		//   v188 はこの 2 つを 1 列に並べたので、「84% 画角外」が
		//   「読めない」の意味に取れてしまった。列を分ければ取り違えようがない。
		S += (LunaReadOnN[i] > 0)
			? FString::Printf(
				TEXT("\n    %s  標本 %3d ｜ [A]画角内率 %3.0f%%（%d/%d）"
				     "｜ [B]框内の占有 平均 %5.0fpx 最小 %5.0fpx → %s"),
				Lbl[i], LunaReadN[i],
				100.f * LunaReadOnN[i] / FMath::Max(1, LunaReadN[i]), LunaReadOnN[i], LunaReadN[i],
				LunaReadPxSum[i] / LunaReadOnN[i], LunaReadPxMin[i],
				(LunaReadPxMin[i] >= V57::LunaMinOccPx) ? TEXT("✅ 見れば読める")
				                                        : TEXT("△ 框に入っても閾値未満"))
			: FString::Printf(
				TEXT("\n    %s  標本 %3d ｜ [A]画角内率   0%%（0/%d）"
				     "｜ [B] 🔴 **未測定**（框に一度も入っていないので光学は測れない）"),
				Lbl[i], LunaReadN[i], LunaReadN[i]);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[LUNA-READ-TABLE] 🔴 **2 つの量を分けて出す**（%s / 閾値 %.0fpx / span %.1fm）\n"
	            "    [A] 気づく機会   = 画角内率（カメラが向いていたか = 設計の情報）\n"
	            "    [B] 見れば読めるか = 框に入っていたときだけの占有 px（光学）\n"
	            "    総標本 **%d** / 画角内 **%d**（%.0f%%）%s"),
	       Tag, V57::LunaMinOccPx, V57::LunaSpanM, TotN, TotOn,
	       (TotN > 0) ? 100.f * TotOn / TotN : 0.f, *S);
	// 🔴 両側の片側: 「1 位に付いている」= 不変条件の破れ（分母つき）
	UE_LOG(LogTemp, Warning,
	       TEXT("[LUNA-FOLLOW] 不変条件（ルナの標的 == 現在の 1 位）: 標本 **%d** / 破れ **%d**"
	            " ｜ 1 位交代 **%d 回**（すべて乗り換え = 消して湧き直していない）→ %s"),
	       LunaFollowN, LunaFollowMiss, LunaSwapCount,
	       (LunaFollowN == 0) ? TEXT("⚠ 標本 0 = 空振り（判定しない）")
	       : (LunaFollowMiss == 0) ? TEXT("✅ 常に 1 位に付いていた") : TEXT("🔴 破れあり"));
	// 🔴 画角外の内訳。横だけなら「そちらを向いていない」= 自然。
	//   縦が多いなら「頭上に居てカメラが見上げられない」= 標識が届かない欠陥の疑い。
	UE_LOG(LogTemp, Warning,
	       TEXT("[LUNA-READ-TABLE] 画角外の内訳: **横に外れ %d** / **縦に外れ %d** → %s"),
	       LunaOffHoriz, LunaOffVert,
	       (LunaOffVert > LunaOffHoriz)
	           ? TEXT("🔴 縦が優勢 = 高度が画角から出ている（カメラは pitch 固定）")
	           : TEXT("横が優勢 = 観測者がそちらを向いていないだけ（高度の問題ではない）"));
}

// 🔴 v188 §1: **死の経路の census**（ルナ由来 0 件を、分母つきで主張する）
//   docs/56 類型 C（種別の合算）を避けるため、由来タグごとの実数で出す。
//   類型 D（空振りの合格）を避けるため、**総件数 0 のときはそう書く**（✅ にしない）。
void AXGearF1GameMode::LunaDeathCensus(const TCHAR* Tag)
{
	int32 Total = 0, Luna2 = 0, Gaze = 0, Prod = 0, Rig = 0;
	FString Lines;
	for (const TPair<FString, int32>& It : AXGearPawn::DeathTally)
	{
		Total += It.Value;
		const bool bProd = It.Key.StartsWith(TEXT("製品"));
		if (bProd) { Prod += It.Value; } else { Rig += It.Value; }
		if (It.Key.Contains(TEXT("ルナ"))) { Luna2 += It.Value; }
		if (It.Key.Contains(TEXT("猶予切れ"))) { Gaze += It.Value; }
		Lines += FString::Printf(TEXT("\n    %-24s %d 件"), *It.Key, It.Value);
	}
	// 🔴 分母 = ソースに在る呼び出し箇所（製品 8 / リグ 5 = 13）。実測した版は本文に書く。
	UE_LOG(LogTemp, Warning,
	       TEXT("[DEATH] 死の経路 census（%s / xgear.LunaMark=%d）: 総 **%d 件**"
	            "（製品 %d / リグ %d）%s\n"
	            "    🔴 ルナ・マータ由来 **%d 件** ／ 猶予切れ(視線)由来 **%d 件** → %s"),
	       Tag, GXGearLunaMark, Total, Prod, Rig, *Lines, Luna2, Gaze,
	       (Total == 0)
	           ? TEXT("⚠ 執行が 1 件も起きていない = **この census は空振り**（判定しない / 類型 D）")
	       : (Luna2 == 0 && Gaze == 0)
	           ? TEXT("✅ ルナ由来 0 件（他の経路は起きている = 計器は死んでいない）")
	           : TEXT("🔴 ルナ由来が残っている"));
}

// 🔴 v58 §1: **マークの生涯は視線の開始ゲート（T >= GazeAt）に依存しない。**
//   v57 は 張り付き・条件A・猶予・降下 のすべてを開始ゲートの内側に置いていた。
//   リグ（t=20 に強制捕捉）で「出現とマークだけ起きて、猶予が永遠に減らない」を実測し発覚。
//   実試合でも、位相を跨いでマークが残った場合に生涯が凍る欠陥だった。
void AXGearF1GameMode::TickMarkedLife(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickMarkedLife");
	if (AXGearPawn* G = GazeTarget.Get())
	{
		if (GazeLoc.IsNearlyZero())
		{
			GazeLoc = G->GetActorLocation();
		}
		// 🔴 捕捉後は**張り付く**（振り切れない）。逃走では解決しない = §0 の核。
		const FVector To = G->GetActorLocation() - GazeLoc;
		const float Step = V57::MarkStickMps * M2CM * Dt;
		GazeLoc += (To.Size2D() <= Step) ? FVector(To.X, To.Y, 0.f)
		                                 : To.GetSafeNormal2D() * Step;
		GazeLoc.Z = G->GetActorLocation().Z;
		// ---- §2 条件A: 他機体の 8m 圏に 0.8s 留まると視線が移る ----
		{
			AXGearPawn* Near = nullptr;
			float ND = 1e18f;
			for (TActorIterator<AXGearPawn> Ni(GetWorld()); Ni; ++Ni)
			{
				AXGearPawn* O = *Ni;
				if (O == G || O->IsDying() || O->bSessionFrozen || O->MarkImmuneSec > 0.f)
				{
					continue;
				}
				const float D = FVector::DistSquared2D(O->GetActorLocation(),
				                                       G->GetActorLocation());
				if (D < ND)
				{
					ND = D;
					Near = O;
				}
			}
			if (Near && FMath::Sqrt(ND) <= V57::XferRM * M2CM)
			{
				XferHoldT = (XferCand.Get() == Near) ? XferHoldT + Dt : 0.f;
				XferCand = Near;
				if (XferHoldT >= V57::XferHoldSec)
				{
					TryMarkTransfer(G, Near, TEXT("接近 8m/0.8s"));
				}
			}
			else
			{
				XferCand = nullptr;
				XferHoldT = 0.f;
			}
		}
		// ---- 猶予: 尽きたら**ルナ・マータが降りて刈る**（docs/57 §3 の字義）----
		//   即死ではない: 降下の所要 + 到達までの距離が最後の逃げ幅になる。
		if (AXGearPawn* G2 = GazeTarget.Get())
		{
			if (G2->IsDying())
			{
				ClearMarked(G2, TEXT("標的死亡（執行済み = ルナ or Guardian）"));
			}
			else
			{
				G2->MarkLeftSec = FMath::Max(0.f, G2->MarkLeftSec - Dt);
				if (G2->MarkLeftSec <= 0.f)
				{
					if (AXGearLunaMater* L = Luna.Get())
					{
						L->BeginDive();   // 冪等（既に降下中なら何もしない）
					}
					else
					{
						// 🔴 退避: 実体が無くても**死の経路は保つ**（執行のみ = 不変）。
						//   ただし必ず名指しで報告する（silent fallback にしない）。
						UE_LOG(LogTemp, Error,
						       TEXT("[LUNA] 🔴 実体が居ないまま猶予切れ → 直接執行（%s）"),
						       *G2->GetName());
						ExecuteMarked(G2);
					}
				}
			}
		}
		// 製品テレグラフ（Guardian の予測リングと同じ例外扱い = CLAUDE.md §8）
		DrawDebugCircle(GetWorld(), GazeLoc + FVector(0, 0, 12.f), KING_GazeRM * M2CM, 40,
		                FColor(255, 190, 60), false, -1.f, 0, 6.f,
		                FVector(1, 0, 0), FVector(0, 1, 0), false);
	}
}

void AXGearF1GameMode::TickKing(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickKing");
	const float Rem = SessionRemaining();
	if (Rem < 0.f)
	{
		return;
	}
	const float T = SessionLimitSec() - Rem;

	// ---- 視線（docs/30 §4.2 / §3.2 の核）: **常に 1 位を追う** ----------------------
	// v31: 柱 150s / 視線 180s（前倒し = docs/26 §10）。rig（KingTestSec）は従来どおり
	const float GazeAt = (GXGearKingTestSec > 0.f)
		? GXGearKingTestSec + 6.f : MSec(V43::KING_GazeStartSec, KING_GazeStartSec, V30::KING_GazeStartSec);
	const float TendAt = (GXGearKingTestSec > 0.f)
		? GXGearKingTestSec : MSec(V43::KING_TendrilStartSec, KING_TendrilStartSec, V30::KING_TendrilStartSec);
	// 🔴 v188 §1: 標識モードでは**視線の巡回・捕捉そのものを回さない**。
	//   SetMarked の扉だけでも執行は起きないが、巡回と「目を留めた」追尾は走り続け、
	//   捕捉に到達しては弾かれるのを繰り返す = ログが「やっているのに結果が出ない」と嘘をつく
	//   （docs/70 §2 で見えを撤去済みなので、回しても画面には何も出ない）。
	if (T >= GazeAt && GXGearLunaMark != 0)
	{
		if (!bGazeActive)
		{
			bGazeActive = true;
			// 🔴 v58 §1: 種を**ここで**混ぜる（固定種 = 毎試合同じ犠牲者列、の是正）。
			//   リグは xgear.KingSeed で従来どおり再現できる。
			const int32 Seed = (GXGearKingSeed > 0)
				? GXGearKingSeed
				: int32(FPlatformTime::Cycles() & 0x7fffffff);
			KingRand.Initialize(Seed);
			MarkedOnce.Empty();
			UE_LOG(LogTemp, Warning,
			       TEXT("[MARK] 乱択の種 = %d（%s）— 固定種の犠牲者列は不具合62 の切断点だった"),
			       Seed, GXGearKingSeed > 0 ? TEXT("リグ固定") : TEXT("起動ごとに変わる"));
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 視線 開始（t=%.0fs）— 王は全員を等しく襲わない。**常に 1 位を襲う**"), T);
		}
		// 🔴 v57 §1（docs/57）: **1 位追尾を廃止し、ランダム巡回へ。**
		//   理由（Ric 設計）: 1 位固定だと「富める者がさらに追われる」圧にしかならず、
		//   逆転設計と噛み合わない。**運で選ばれる災厄**にすると、
		//   誰にでも降りかかるので盤面全体が動く（docs/57 §0）。
		//   ここは「巡回 → 捕捉 → 猶予」の状態機械であり、**時刻ではなく状態**で進む。
		MarkRecatchT = FMath::Max(0.f, MarkRecatchT - Dt);
		AXGearPawn* Marked = GazeTarget.Get();
		if (Marked && !Marked->IsMarked())
		{
			Marked = nullptr;   // 何かの理由で MARKED が解けていたら巡回へ戻す
			GazeTarget = nullptr;
		}
		if (!Marked)
		{
			// ---- 巡回: 走路に**沿って**舐める（docs/57 §1「フィールドを見回す」）----
			//   🔴 初版は「ランダムな一点へ直線で移動」にしたら、200s のランで捕捉 0 だった。
			//   直線 = 弦なので、足元はほぼ**内野**（誰も居ない）を横切り、
			//   機体が居る走路上に滞在する時間がほとんど無い（幾何の欠陥）。
			//   → 弧長でパラメトライズし、走路の上を滑らせる。ときどき向きを変え/跳ぶ。
			// 🔴 巡回の代入は**目を留めていない間だけ**。
			//   初版は追跡中も毎 Tick `GazeLoc = 走路上の点` が走り、追跡の一歩を
			//   打ち消していた（1 変数に書き手が 2 人 → 光条が誰にも追いつけず、
			//   300s のランで「目を留めた」12 回・捕捉 0 の実測）。
			if (!GazePick.IsValid())
			{
				if (GazePatrolHold > 0.f)
				{
					GazePatrolHold -= Dt;
					if (GazePatrolHold <= 0.f)
					{
						if (KingRand.FRand() < 0.30f)
						{
							GazePatrolS = KingRand.FRand() * XGLoopPerimM();   // 跳ぶ（見回す）
						}
						else if (KingRand.FRand() < 0.5f)
						{
							GazePatrolDir = -GazePatrolDir;                    // 折り返す
						}
						GazePatrolHold = 0.f;
					}
				}
				else
				{
					GazePatrolS += GazePatrolDir * V57::GazePatrolMps * Dt;
					if (KingRand.FRand() < Dt / 7.f)   // 平均 7s ごとに一瞬止まる
					{
						GazePatrolHold = V57::GazePatrolHoldS;
					}
				}
				const FVector2D P2 = XGLoopPointM(GazePatrolS);
				GazeLoc = FVector(P2.X * M2CM, P2.Y * M2CM, 0.f);
			}
			// ---- 🔴 捕捉 = 「王が目を留める」（docs/57 §0「運で選ばれる」の実体）----
			//   初版は「巡回中に偶然 7m 圏へ入ったら捕捉」にしたが、
			//   agent は走路外（管轄・狩場）を回るため最寄りが中央値 105m で、
			//   **240s のランで捕捉 0**（実測）。偶然の交差はこのフィールドでは成立しない。
			//   → 巡回の合間に**乱択で 1 機に目を留め**、光条がそこへ**滑って行く**。
			//     光条は最速機より速い（MarkStickMps 34 > RUSH 12.5×1.12）ので必ず追いつくが、
			//     **見えてから捕まるまで 2〜4s ある** = §2b.2 の三段予告の一段目が成立する。
			if (AXGearPawn* Pick = GazePick.Get())
			{
				// 光条が目を留めた相手へ滑って行く
				GazePickT += Dt;
				const FVector To = Pick->GetActorLocation() - GazeLoc;
				const float Step = V57::MarkStickMps * M2CM * Dt;
				GazeLoc += (To.Size2D() <= Step) ? FVector(To.X, To.Y, 0.f)
				                                 : To.GetSafeNormal2D() * Step;
				if (Pick->IsDying() || Pick->bSessionFrozen || Pick->MarkImmuneSec > 0.f
				    || GazePickT > V57::MarkChaseMaxSec)
				{
					GazePick = nullptr;   // 相手が消えた/安全弁 → 巡回へ
				}
				else if (FVector::Dist2D(Pick->GetActorLocation(), GazeLoc)
				         <= V57::GazeCatchRM * M2CM)
				{
					SetMarked(Pick, TEXT("王が目を留めた"));
					Marked = Pick;
					GazePick = nullptr;
				}
			}
			else if (MarkRecatchT <= 0.f)
			{
				GazePickT -= Dt;
				if (GazePickT <= 0.f)
				{
					// 乱択（生存・非凍結・非免疫から等確率 = 順位と無関係）
					// 🔴 v58 §1e（docs/57 §1 追補）: **その試合でまだ捕捉されていない機体を優先**。
					//   全機体が公平に一度は経験し、「プレイヤーが一度も選ばれない試合」を
					//   構造的に無くす（乱択の趣旨 = 運で選ばれる、は未捕捉プール内で維持）。
					TArray<AXGearPawn*> Fresh, Seen;
					for (TActorIterator<AXGearPawn> Ci(GetWorld()); Ci; ++Ci)
					{
						if (!Ci->IsDying() && !Ci->bSessionFrozen && Ci->MarkImmuneSec <= 0.f)
						{
							(MarkedOnce.Contains(*Ci) ? Seen : Fresh).Add(*Ci);
						}
					}
					TArray<AXGearPawn*>& Cands = Fresh.Num() > 0 ? Fresh : Seen;
					// 🔴 v59 §4（docs/57 §1 追補・承認済み）: **各試合の第 1 回捕捉は必ずプレイヤー機**。
					//   単独プレイ期はプレイヤーが主人公 = この機構を必ず一度は体験させる。
					//   4 度「実機で出ない」を踏んだ以上、確率に委ねない一度を作る。
					//   xgear.MarkPlayerFirst 0 で無効（将来のマルチ）。以後は未捕捉優先の乱択。
					AXGearPawn* Pk = nullptr;
					if (GXGearMarkPlayerFirst != 0 && !bPlayerMarkedOnce)
					{
						for (TActorIterator<AXGearPawn> Pi(GetWorld()); Pi; ++Pi)
						{
							if (Pi->IsPlayerControlled() && !Pi->IsDying()
							    && !Pi->bSessionFrozen && Pi->MarkImmuneSec <= 0.f)
							{
								Pk = *Pi;
								break;
							}
						}
					}
					if (!Pk && Cands.Num() > 0)
					{
						Pk = Cands[KingRand.RandRange(0, Cands.Num() - 1)];
					}
					if (Pk)
					{
						const bool bFirstPlayer = Pk->IsPlayerControlled() && !bPlayerMarkedOnce;
						GazePick = Pk;
						GazePickT = 0.f;
						UE_LOG(LogTemp, Warning,
						       TEXT("[MARK] 王が目を留めた（%s / 未捕捉 %d・経験済 %d / %s）"
						            "— 光条が向かう。逃げ切れはしない"),
						       *Pk->GetName(), Fresh.Num(), Seen.Num(),
						       bFirstPlayer ? TEXT("🔴 第1回 = プレイヤー確定（§4）")
						                    : (Fresh.Num() > 0 ? TEXT("未捕捉優先") : TEXT("乱択")));
					}
					else
					{
						GazePickT = 2.f;
					}
				}
			}
			// 5s 診断（docs/56: どのゲートが閉じているかを名指しできる形）
			GazeDiagT += Dt;
			if (GazeDiagT >= 5.f)
			{
				GazeDiagT = 0.f;
				UE_LOG(LogTemp, Log,
				       TEXT("[MARK] 巡回中 S=%.0fm 目留め=%s 次の目留め %.1fs 再捕捉待ち %.1fs"),
				       FMath::Fmod(GazePatrolS, XGLoopPerimM()),
				       GazePick.IsValid() ? *GazePick->GetName() : TEXT("なし"),
				       FMath::Max(0.f, GazePickT), MarkRecatchT);
			}
		}
	}

	// ---- 触手（docs/30 §4.3）----------------------------------------------------
	if (T < TendAt)
	{
		return;
	}
	LiveTendrils = 0;
	for (TActorIterator<AXGearTendril> It(GetWorld()); It; ++It)
	{
		++LiveTendrils;
	}
	const float Perim = 4.f * (2.f * (F2_LoopA - F2_LoopRc)) + 2.f * PI * F2_LoopRc;
	const float AreaM2 = Perim * F2_LoopW;
	// v31 段階制（Ric「密度は段階制: 序盤薄く→終盤濃く」）: 開始 150s の分、単一 lerp では中盤が
	// 濃くなりすぎる → 150→300s は 0.02→0.05（薄い常時圧）、300→480s は 0.05→0.14（従来の終盤密度）
	float Dens;
	if (GXGearV31)
	{
		const float MidAt = FMath::Max(MSec(V43::SES_Act2EndSec, SES_CompressEndSec, SES_CompressEndSec), TendAt + 1.f);   // rig で TendAt>300 でも安全
		if (T < MidAt)
		{
			const float K1 = FMath::Clamp((T - TendAt) / FMath::Max(MidAt - TendAt, 1.f), 0.f, 1.f);
			Dens = FMath::Lerp(KING_Density0, KING_DensityMid, K1);
		}
		else
		{
			const float K2 = FMath::Clamp((T - MidAt) / FMath::Max(SessionLimitSec() - MidAt, 1.f), 0.f, 1.f);
			Dens = FMath::Lerp(KING_DensityMid, KING_Density1, K2);
		}
	}
	else
	{
		const float K = FMath::Clamp((T - TendAt) / FMath::Max(SessionLimitSec() - TendAt, 1.f), 0.f, 1.f);
		Dens = FMath::Lerp(V30::KING_Density0, KING_Density1, K);
	}
	const int32 Target = FMath::Min(int32(Dens * AreaM2 / 100.f * GXGearKingDensity), KING_MaxTendrils);

	KingSpawnT += Dt;
	if (KingSpawnT >= 1.f / KING_SpawnTryHz)
	{
		KingSpawnT = 0.f;
		// v30: xgear.KingPillars 0 = 新規生成を止める（既存は StandSec <=12s で自然退去）
		if (GXGearKingPillars != 0 && LiveTendrils < Target)
		{
			TrySpawnTendril();
		}
	}
	KingLogT += Dt;
	// ---- 可通行面積の実測（Ric 要求「壺が閉じるを数値化」）----------------------
	//    本線を弧長 120 分割 × 横断 41 点で走査し、致死触手に塞がれないセルを数える。
	//    併せて**各断面の最狭通路**を出し、8m 保証が実際に守られているかを機械判定する。
	// 🔴 v30 不具合32: 120 断面 ×41 点 ×柱数（最大 ≈47 万距離判定）を 1 フレームでやると、
	//    柱が増えた後半に**5 秒ごとの >33ms ヒッチ**になる（[PERFW] 実測 = 収束期の窓で
	//    hitch33 6〜10/30s ≈ 5s 周期）。→ **15 断面/フレームの 8 フレーム分割スイープ**へ。
	//    柱は動かないので分割による指標の意味変化なし（5s 周期の計測である事実も不変）。
	if (KingLogT >= 5.f && KingSweepIdx < 0)
	{
		KingLogT = 0.f;
		KingSweepIdx = 0;
		KingSwLethal.Reset();
		for (TActorIterator<AXGearTendril> It(GetWorld()); It; ++It)
		{
			if (It->IsLethal())
			{
				KingSwLethal.Add(It->GetActorLocation());
			}
		}
		KingSwFree = KingSwTotal = KingSwNarrow = KingSwForced = KingSwConstrained = 0;
		KingSwDetourSum = KingSwMaxDetour = 0.f;
		KingSwWorstGap = 999.f;
	}
	if (KingSweepIdx >= 0)
	{
		const int32 NS = 120, NL = 41;
		const int32 SweepEnd = FMath::Min(KingSweepIdx + 15, NS);
		for (int32 si = KingSweepIdx; si < SweepEnd; ++si)
		{
			FVector2D C, N;
			LoopPointAt(Perim * si / NS, C, N);
			int32 Run = 0, Best = 0, BestStart = 0, RunStart = 0;
			for (int32 li = 0; li < NL; ++li)
			{
				const float off = -KING_LaneHalfM + li * (2.f * KING_LaneHalfM / (NL - 1));
				const FVector S(( C.X + N.X * off) * M2CM, (C.Y + N.Y * off) * M2CM, 0.f);
				bool bB = false;
				for (const FVector& B : KingSwLethal)
				{
					if (FVector::Dist2D(S, B) / M2CM <= KING_TendrilRM) { bB = true; break; }
				}
				++KingSwTotal;
				if (!bB)
				{
					if (Run == 0) { RunStart = li; }
					++KingSwFree;
					++Run;
					if (Run > Best) { Best = Run; BestStart = RunStart; }
				}
				else { Run = 0; }
			}
			const float GapM = Best * (2.f * KING_LaneHalfM / (NL - 1));
			KingSwWorstGap = FMath::Min(KingSwWorstGap, GapM);
			if (GapM < KING_LaneMinM) { ++KingSwNarrow; }
			// 🔴 v23: 圧の主指標 = **迂回距離**（走行線＝中心線から、通れる隙間までの横ずれ）。
			//    可通行面積は感度が無い（v18 の教訓）。「本線をそのまま走れるか」を測る。
			const float GapCtr = -KING_LaneHalfM
				+ (BestStart + (Best - 1) * 0.5f) * (2.f * KING_LaneHalfM / (NL - 1));
			// 🔴 v23 実測の是正: 全断面で平均すると**柱の無い 118/120 に希釈されて 0.0m** になった
			//    （v18「可通行面積が動かない」と同じ罠）。**制約を受けた断面だけ**で測る。
			if (GapM < F2_LoopW - 2.f)      // その断面に柱がある
			{
				KingSwDetourSum += FMath::Abs(GapCtr);
				++KingSwConstrained;
				KingSwMaxDetour = FMath::Max(KingSwMaxDetour, FMath::Abs(GapCtr));
			}
			if (FMath::Abs(GapCtr) > 6.f) { ++KingSwForced; }
		}
		KingSweepIdx = SweepEnd;
		if (KingSweepIdx >= NS)
		{
			KingSweepIdx = -1;
			const float PassK = KingSwTotal > 0 ? float(KingSwFree) / float(KingSwTotal) : 1.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] t=%.0fs 柱 %d/%d 本（密度 %.3f/100m²）累計 %d / 棄却 近%d・通路%d / "
			            "**最狭通路 %.1fm / 制約断面 %d/%d（%.0f%%）迂回 平均%.1fm 最大%.1fm** / "
			            "8m 未満 %d / 可通行 %.1f%% / 管轄 ×%.2f / 視線 %s"),
			       T, LiveTendrils, Target, Dens, KingSpawned, KingRejectNear, KingRejectLane,
			       KingSwWorstGap, KingSwConstrained, NS,
			       float(KingSwConstrained) / float(FMath::Max(NS, 1)) * 100.f,
			       KingSwDetourSum / float(FMath::Max(KingSwConstrained, 1)), KingSwMaxDetour,
			       KingSwNarrow, PassK * 100.f, JurMulNow,
			       GazeTarget.IsValid() ? *GazeTarget->GetName() : TEXT("なし"));
			LastMinGapM = KingSwWorstGap;
		}
	}
}

bool AXGearF1GameMode::IsGazedBy(const AXGearPawn* P) const
{
	return bGazeActive && P && GazeTarget.Get() == P;
}

// ---- v18 タスク4: 扉 案D の技術検証（`xgear.GateTest 1`）--------------------------------
// 🔴 検証したいのは 1 点だけ: **同一メッシュを 2 インスタンス置き、マテリアルの位置マスクで
//    左右を出し分けて、離せば両開きに見えるか**。メッシュは 1 頂点も触らない（docs/13 §4）。
//    ここで動くことが確認できれば、扉本体（KING_GATE_01）に同じ手を当てるだけで済む。
// ================= v29 天の扉 = **開扉**（Ric 裁定 2026-08-20 / docs/30 §23）================
// 🔴 destroyed ではなく **opened**: 扉は残り続け、開口部から目が覗く =「王は扉の向こうに居る」。
//    案D（1 メッシュ + 左右マスク ×2 インスタンス）を再採用。v19 の残課題 2 点の解:
//    ① 彫刻が出ない → **実 MI からテクスチャパラメータを読んでマスク MID へ注入**（v10.3 の教訓 =
//       コンポーネント側 SetMaterial は既に踏襲）② 中央隙間 → **常に少し開いている**（Ajar 3.5m ×2 =
//       奥の目の光が漏れる）演出で吸収。マスク材が使えない場合は 🔴 を出して**片開きスライド**へ退避。
void AXGearF1GameMode::TickGateKing(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickGateKing");
	const float Rem = SessionRemaining();
	if (Rem < 0.f)
	{
		return;
	}
	// ---- v30 不具合32: 扉+目+灯の個別 OFF（未出現なら出さない・出現済みは隠す/戻す）----
	//    ライトはアクタの子コンポーネント（扉の灯 3 基 / EyeGlow）なので、アクタの hidden で
	//    照明ごと消える。1 へ戻せばその場で再表示（Ric が体感の A/B を自分で取れる）。
	if (GXGearKingGateFx == 0)
	{
		if (!bKingFxHidden)
		{
			bKingFxHidden = true;
			for (AActor* KA : {GateActor.Get(), GateActorR.Get(), EyeActor.Get()})
			{
				if (KA)
				{
					KA->SetActorHiddenInGame(true);
				}
			}
			if (UPointLightComponent* L = EyeGlow.Get())
			{
				L->SetVisibility(false);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 扉/目/灯 OFF（xgear.KingGateFx 0 — 1 で再表示。出現前なら出さない）"));
		}
		return;
	}
	if (bKingFxHidden)
	{
		bKingFxHidden = false;
		for (AActor* KA : {GateActor.Get(), GateActorR.Get(), EyeActor.Get()})
		{
			if (KA)
			{
				KA->SetActorHiddenInGame(false);
			}
		}
		if (UPointLightComponent* L = EyeGlow.Get())
		{
			L->SetVisibility(true);
		}
		if (AActor* AR2 = GateActorR.Get())
		{
			AR2->SetActorHiddenInGame(!bGateMasked);   // 退避（片開き）中の右半分は隠したまま
		}
		UE_LOG(LogTemp, Warning, TEXT("[KING] 扉/目/灯 再表示（xgear.KingGateFx 1）"));
	}
	const float T = SessionLimitSec() - Rem;
	// v31: 出現 60s（消灯1 と同時）→ シーム +12s → 開扉（相対構造は v29 のまま）
	const float AppearAt = (GXGearKingTestSec > 0.f)
		? GXGearKingTestSec : MSec(V43::KING_GateAppearSec, KING_GateAppearSec, V30::KING_GateAppearSec);
	const float SeamAt = AppearAt + (KING_GateSeamSec - KING_GateAppearSec);

	// ---- 段階1: 天に現れる（無音・当たり判定なし・移動に一切干渉しない）----
	if (GateStage == 0 && T >= AppearAt)
	{
		UStaticMesh* Gate = nullptr;
		TArray<FAssetData> Found;
		if (IAssetRegistry* AR = IAssetRegistry::Get())
		{
			AR->GetAssetsByPath(FName(TEXT("/Game/XGear/AI/KING_GATE_01")), Found, true);
		}
		UMaterialInterface* MI = nullptr;
		for (const FAssetData& A : Found)
		{
			if (!Gate && A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh")))
			{
				Gate = Cast<UStaticMesh>(A.GetAsset());
			}
			if (!MI && A.AssetClassPath.GetAssetName() == FName(TEXT("MaterialInstanceConstant")))
			{
				MI = Cast<UMaterialInterface>(A.GetAsset());
			}
		}
		GateStage = 4;   // 資産が無ければ以後何もしない（探し続けない）
		// 🔴 v55 §1（docs/54）: 一枚絵の扉をやめ、**立体 3 層**の蓋を組む。
		//    旧実装は片面の板だったので、角度によって裏面が見えた（Ric 実見）。
		//    閉じた立体だけで組めば、裏面は**原理的に存在しない** = 構造で保証する。
		if (GXGearLidV55 != 0)
		{
			AXGearKingLid* NewLid = AXGearKingLid::SpawnLid(GetWorld(), GXGearKingLidAlt);
			if (NewLid)
			{
				NewLid->SetPreset(GXGearLidPreset);
				LidActor = NewLid;
				if (!bLidGazeDone)
				{
					bLidGazeDone = true;
					// 🔴 v62-16 ■6（Ric 裁定）: **蓋出現（t=60）の注視カメラは撤去**。
					//   カメラが動く承認済み例外は**王の降臨追従だけ**に絞る。
					//   `xgear.LidGazeCam 1` で復帰可（既定 0 = 撤去）。アナウンスは残す。
					if (APlayerController* GzPC = (GXGearLidGazeCam != 0)
						? GetWorld()->GetFirstPlayerController() : nullptr)
					{
						if (AXGearPawn* GzP = Cast<AXGearPawn>(GzPC->GetPawn()))
						{
							GzP->StartLidGaze();
							UE_LOG(LogTemp, Warning,
							       TEXT("[KING] 注視カメラ開始（%.1fs・キャンセル可・操作非凍結 = §18.9 例外）"),
							       V51::LidGazeSec);
						}
					}
					Announce(1, TEXT("天が閉じた"));
				}
				GateStage = 1;
				GateT = 0.f;
				UE_LOG(LogTemp, Warning,
				       TEXT("[KING] 蓋 出現（v55 = 立体 3 層 / alt=%.0fm / 案 %d）— "
				            "外環・虹彩・筒。**下面が表**で、裏面が見える経路は作っていない"),
				       GXGearKingLidAlt, GXGearLidPreset);
				return;
			}
			UE_LOG(LogTemp, Error,
			       TEXT("[KING] 🔴 v55 の蓋を組めなかった → 旧・一枚絵の扉へ退避（見えは劣るが出はする）"));
		}
		if (!Gate)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 扉: KING_GATE_01 が未インポート → 02_import_ai_assets.py。今回は出さない"));
			return;
		}
		// 🔴 v48 §3（壺の蓋）: **中央上空・水平**。彫刻面は conform で −Y 前方 → Yaw −90 で面を出し、
	//    さらに Pitch −90 で寝かせる = 面が真下（フィールド）を向く。見上げれば蓋の底面。
	const FVector Loc(0.f, 0.f, GXGearKingLidAlt * M2CM);
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AStaticMeshActor* A = GetWorld()->SpawnActor<AStaticMeshActor>(
			AStaticMeshActor::StaticClass(), Loc, FRotator(-90.f, -90.f, 0.f), SP);
		if (!A)
		{
			return;
		}

		// 🔴 v51 §3（docs/50・docs/13 §18.9 承認済み例外）: 蓋出現の注視カメラ（1 回のみ）
		if (!bLidGazeDone)
		{
			bLidGazeDone = true;
			// 🔴 v62-16 ■6（Ric 裁定）: 蓋出現の注視カメラは撤去（`xgear.LidGazeCam 1` で復帰）。
			if (APlayerController* GzPC = (GXGearLidGazeCam != 0)
				? GetWorld()->GetFirstPlayerController() : nullptr)
			{
				if (AXGearPawn* GzP = Cast<AXGearPawn>(GzPC->GetPawn()))
				{
					GzP->StartLidGaze();
					UE_LOG(LogTemp, Warning,
					       TEXT("[KING] 注視カメラ開始（%.1fs・キャンセル可・操作非凍結 = §18.9 例外）"),
					       V51::LidGazeSec);
				}
			}
			// 🔴 v56 §1e（Ric 指示）: **アングルが切り替わることを文字で言う。**
			//   カメラが勝手に動くのは docs/13 §18.9 の承認済み例外だが、
			//   何も言わずに動くと「操作を奪われた」と読まれる。
			//   「王が目を開いた」= 世界の出来事として提示し、視点移動の理由にする。
			Announce(1, TEXT("王が目を開いた"));
		}
		A->SetMobility(EComponentMobility::Movable);
		// 🔴 v48.2（不具合54.1 真因）: 「当たり判定なし」を**物理で保証** — StaticMeshActor 既定は
		//   BlockAll で、天空の蓋が Visibility トレースを天井で受け、スポーンセーフティの
		//   下方トレースが蓋を「地面」と誤認 →「地形下」永久誤検知 → 毎フレームスナップ = WASD 死。
		A->SetActorEnableCollision(false);
		UStaticMeshComponent* M = A->GetStaticMeshComponent();
		M->SetStaticMesh(Gate);
		// 実測 raw 全高 0.980 → 120m（docs/30 §4.1c の等倍 ×122.45）
		M->SetWorldScale3D(FVector(KING_GateHeightM2 / 0.980f));
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 移動に干渉しない（§4.1）
		M->SetCastShadow(false);
		if (MI)
		{
			M->SetMaterial(0, MI);   // 🔴 v10.3 の教訓: 材は**コンポーネント側**で差す
		}
		// 🔴 v25 実見の是正: 扉は**太陽光でしか見えていなかった**。停電と同時に出す設計にした
		//    途端、太陽 0 の 10 秒間は**真っ暗で何も無いのと同じ**になる（撮影で確認）。
		//    → 自前の灯を 3 基、面の手前に置く。XG_ENVLIGHT を付けない = 停電の減光対象外。
		//
		// 🔴 盤面を明るくしないことを**測定ではなく構造で**保証する（ライティングチャンネル）。
		//    初版は「地上まで 180m あるので到達半径 180m なら届かない」と書いたが、**誤り**だった
		//    （最下段の灯は z=139m にあり、半径 180m は地面に届く）。画素統計で確かめようとしたが
		//    陽性対照（柱を 3 倍に増やす）でも指標が動かず、**検出力が無い検査**だと判った。
		//    → 灯は **ch2 のみ**、扉は **ch0+ch2**。他の一切を照らせない = 演出のために公平性を売らない。
		M->SetLightingChannels(true, false, true);
		for (int32 i = 0; i < 3; ++i)
		{
			UPointLightComponent* GL = NewObject<UPointLightComponent>(
				A, *FString::Printf(TEXT("GateLit%d"), i));
			if (!GL)
			{
				continue;
			}
			GL->SetupAttachment(M);
			GL->SetUsingAbsoluteLocation(true);   // 親のスケール（×122）を相対位置に掛けさせない
			GL->RegisterComponent();
			GL->SetWorldLocation(Loc + FVector(-KING_GateLightOffM * M2CM, 0.f,
			                                   (float(i) - 1.f) * KING_GateHeightM2 * 0.34f * M2CM));
			GL->SetIntensity(KING_GateLightLm);
			GL->SetAttenuationRadius(KING_GateLightRM * M2CM);
			GL->SetLightColor(FLinearColor(0.70f, 0.30f, 1.0f).ToFColor(true));
			GL->SetCastShadows(false);
			GL->SetLightingChannels(false, false, true);   // 🔴 扉だけを照らす（盤面に漏れない）
		}
		// ---- v29 開扉: 2 枚目（右半分）+ 左右マスク MID。テクスチャは実 MI から注入 ----
		AStaticMeshActor* A2 = GetWorld()->SpawnActor<AStaticMeshActor>(
			AStaticMeshActor::StaticClass(), Loc, FRotator(0.f, -90.f, 0.f), SP);
		UMaterialInterface* MaskBase = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_KingGateMask.M_KingGateMask"));
		bool bMasked = false;
		if (A2)
		{
			A2->SetMobility(EComponentMobility::Movable);
			UStaticMeshComponent* M2 = A2->GetStaticMeshComponent();
			M2->SetStaticMesh(Gate);
			M2->SetWorldScale3D(FVector(KING_GateHeightM2 / 0.980f));
			M2->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			M2->SetCastShadow(false);
			M2->SetLightingChannels(true, false, true);
			if (MaskBase)
			{
				UMaterialInstanceDynamic* MidL = UMaterialInstanceDynamic::Create(MaskBase, this);
				UMaterialInstanceDynamic* MidR = UMaterialInstanceDynamic::Create(MaskBase, this);
				UTexture* TexB = nullptr;
				UTexture* TexN = nullptr;
				if (UMaterialInstanceConstant* MIC = Cast<UMaterialInstanceConstant>(MI))
				{
					MIC->GetTextureParameterValue(
						FHashedMaterialParameterInfo(TEXT("BaseColorTex")), TexB);
					MIC->GetTextureParameterValue(
						FHashedMaterialParameterInfo(TEXT("NormalTex")), TexN);
				}
				for (UMaterialInstanceDynamic* Mid : { MidL, MidR })
				{
					if (!Mid)
					{
						continue;
					}
					if (TexB)
					{
						Mid->SetTextureParameterValue(TEXT("BaseColorTex"), TexB);
					}
					if (TexN)
					{
						Mid->SetTextureParameterValue(TEXT("NormalTex"), TexN);
					}
					Mid->SetScalarParameterValue(TEXT("Roughness"), 0.90f);
					Mid->SetScalarParameterValue(TEXT("Metallic"), 0.f);
					Mid->SetScalarParameterValue(TEXT("MaskCenter"), 0.f);
				}
				if (MidL && MidR)
				{
					MidL->SetScalarParameterValue(TEXT("MaskDir"), -1.f);
					MidR->SetScalarParameterValue(TEXT("MaskDir"), +1.f);
					M->SetMaterial(0, MidL);
					M2->SetMaterial(0, MidR);
					bMasked = true;
				}
			}
			if (!bMasked)
			{
				// 🔴 退避: マスク不成立 → 右半分は非表示・単扉の片開きスライド（開いたことは伝わる）
				UE_LOG(LogTemp, Error,
				       TEXT("[KING] 🔴 マスク材が使えない（M_KingGateMask/テクスチャ）→ 片開きスライドへ退避"));
				A2->SetActorHiddenInGame(true);
				if (MI)
				{
					M2->SetMaterial(0, MI);
				}
			}
			// Ajar: 常に少し開いている（奥の目の光が漏れる）
			A->SetActorLocation(Loc + FVector(0.f, -KING_GateAjarM * M2CM, 0.f));
			A2->SetActorLocation(Loc + FVector(0.f, +KING_GateAjarM * M2CM, 0.f));
		}
		if (A2) { A2->SetActorEnableCollision(false); }   // v48.2: 右扉も
		GateActor = A;
		GateActorR = A2;
		bGateMasked = bMasked;
		GateStage = 1;
		GateT = 0.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 扉 出現（v48 蓋 = 水平・中央上空）: alt=%.0fm 全高 %.0fm mat=%s 自前の灯 3 基（%.0f lm / 半径 %.0fm）"
		            "— 当たり判定なし・停電の減光対象外（暗転中でも見える）"),
		       GXGearKingLidAlt, KING_GateHeightM2, MI ? *MI->GetName() : TEXT("既定"),
		       KING_GateLightLm, KING_GateLightRM);
		return;
	}
	if (GateStage == 1 && T >= SeamAt)
	{
		GateStage = 2;
		GateT = 0.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 扉 予告: 中央の縦シームが光る（%.1fs）— **開く合図**"), KING_GateSeamDur);
		// 🔴 v133 §1: 発火を名乗る（上と同じ理由）
		XGearData::FRec(TEXT("event"))
			.Add(TEXT("name"), FString(TEXT("扉出現")))
			.Add(TEXT("at"), (float)SessionTime())
			.Emit();
	}
	// ---- 段階2: シームが光る（可読性のための予告。扉は無害なので §2b.2 の要件外）----
	if (GateStage == 2)
	{
		GateT += Dt;
		if (AActor* A = GateActor.Get())
		{
			const float K = FMath::Clamp(GateT / KING_GateSeamDur, 0.f, 1.f);
			const FVector C = A->GetActorLocation();
			// 縦シームの光（製品テレグラフ = Guardian の予測リングと同じ例外扱い）
			DrawDebugLine(GetWorld(), C - FVector(0, 0, KING_GateHeightM2 * 0.5f * M2CM),
			              C + FVector(0, 0, KING_GateHeightM2 * 0.5f * M2CM),
			              FColor(190, 80, 255), false, -1.f, 0, 6.f + 18.f * K);
		}
		if (GateT >= KING_GateSeamDur)
		{
			GateStage = 3;
			GateT = 0.f;
			// ---- v29 段階3: **開扉**（割れない。目は開きながら奥に現れる）----
			SpawnKingEye();
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 🔴 扉 開扉開始（%.1fs / 片側 %.0fm%s）— 開口部から**目**が覗く。"
			            "以後 t=%.0fs から視線が 1 位を追う"),
			       KING_GateOpenSec, KING_GateOpenM,
			       bGateMasked ? TEXT("") : TEXT("・退避 = 片開き"), KING_GazeStartSec);
		}
	}
	// ---- v29 段階3: 開扉アニメ（destroyed ではなく opened = 扉は残り続ける）----
	if (GateStage == 3)
	{
		GateT += Dt;
		const float K = FMath::Clamp(GateT / KING_GateOpenSec, 0.f, 1.f);
		const float Ease = 1.f - FMath::Square(1.f - K);   // ease-out（重い石扉の減速）
		const float OffCm = (KING_GateAjarM + (KING_GateOpenM - KING_GateAjarM) * Ease) * M2CM;
		// v55: 立体の蓋は「虹彩が外へ退く」= 見えの担当はアクタ側。時刻はここが持つ（不可侵）
		if (AXGearKingLid* L = LidActor.Get())
		{
			L->SetOpenAmount(Ease);
		}
		const FVector Base(0.f, 0.f, GXGearKingLidAlt * M2CM);   // v48 §3: 蓋に追従
		if (AActor* AL = GateActor.Get())
		{
			AL->SetActorLocation(Base + FVector(0.f, -OffCm, 0.f));
		}
		if (AActor* AR = GateActorR.Get())
		{
			AR->SetActorLocation(Base + FVector(0.f, +OffCm, 0.f));
		}
		if (K >= 1.f)
		{
			GateStage = 4;
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 扉 開扉完了（開口 %.0fm）— 扉は残り続け、**王は扉の向こうに居る**"),
			       2.f * KING_GateOpenM);
		}
	}
}

// ================= v21 M-3 取り込まれた者（裁定 K-9c）================================
// 🔴 グローバルは 1 つだけ（徘徊機体側から読むため）。既定 OFF = 実プレイの序盤は不変。
static bool GXGearThrallActive = false;
XGEAR5_API bool XGearIsThrallActive() { return GXGearThrallActive; }
// 陰性対照（docs/13 §12.1 ①）: 0 にすると取り込みが起きない。
// 「接近率」が動かないことを示せば、指標が取り込みを測っていることの証明になる。
static int32 GXGearKingThrall = 1;
static FAutoConsoleVariableRef CVarXGearKingThrall(
	TEXT("xgear.KingThrall"), GXGearKingThrall,
	TEXT("1 = enable the thrall conversion (default), 0 = negative control (metric must stay ~50%)"));

void AXGearF1GameMode::TickThrall(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickThrall");
	const float Rem = SessionRemaining();
	if (Rem < 0.f)
	{
		return;
	}
	const float T = SessionLimitSec() - Rem;
	// v31: 240s（前倒し）。暗転で隠さない保証は EVT_BlackoutMinSec(255) がスケジューラ側で持つ
	const float At = (GXGearKingTestSec > 0.f)
		? GXGearKingTestSec + 12.f : MSec(V43::KING_ThrallSec, KING_ThrallSec, V30::KING_ThrallSec);

	if (GXGearKingThrall != 0 && !bThrallFired && T >= At)
	{
		bThrallFired = true;
		GXGearThrallActive = true;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (It->MobState != EMobState::Dead)
			{
				It->MakeThrall();
				++ThrallCount;
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 🔴 取り込み 発動（t=%.0fs）: PE %d 体が変質 / 徘徊機体は FLEE を捨てて HUNT 固定。"
		            "**逃げ回っていたものが逃げなくなる** = 狩る側と狩られる側が反転する"), T, ThrallCount);
	}

	// ---- 機械検証（docs/13 §12 の 4 条件）------------------------------------------
	//  指標 = **PE のうち「自機へ近づいた」割合**。無作為なら ~50%、取り込み後は高くなる。
	//  ③上下限: 50% 付近が下限（変化なし）/ **ちょうど 100% は出来すぎとして疑う**
	//  ④感度: 取り込み前後で実際に動く（A/B は xgear.KingThrall 0 で取る）
	ThrallLogT += Dt;
	if (ThrallLogT < 5.f)
	{
		return;
	}
	ThrallLogT = 0.f;
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;   // ②偽陽性を出さない: 測れないときは報告しない
	}
	// 🔴 指標の是正（docs/13 §12 ④）: 初版は「自機との距離が縮んだか」で測ったが、
	//    **自機の移動速度に汚染される**（自機が 20m/s で逃げれば、向かってきていても距離は開く）。
	//    実測でも変質後に 0% や 40% が出た。→ **意図を測る**: 個体の移動方向が自機を向いているか。
	int32 N = 0, Toward = 0, Thralls = 0;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (!M || M->MobState == EMobState::Dead)
		{
			continue;
		}
		if (M->IsThrall())
		{
			++Thralls;
		}
		const FVector Now = M->GetActorLocation();
		if (const FVector* Prev = ThrallPrevLoc.Find(M))
		{
			const FVector Step = Now - *Prev;
			if (Step.Size2D() > 30.f)   // 静止している個体は判定に入れない（②偽陽性を出さない）
			{
				++N;
				const FVector To = P->GetActorLocation() - Now;
				if (FVector::DotProduct(Step.GetSafeNormal2D(), To.GetSafeNormal2D()) > 0.5f)
				{
					++Toward;   // 進行方向が自機の方向と 60° 以内
				}
			}
		}
		ThrallPrevLoc.Add(M, Now);
	}
	if (N > 0)
	{
		const float K = float(Toward) / float(N) * 100.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 取り込み検証 t=%.0fs 変質 %d 体 / **自機を向いて移動 %.0f%%**（%d/%d）"
		            " — 無作為なら ~30%%（60° 扇）/ 陰性対照 = xgear.KingThrall 0"),
		       T, Thralls, K, Toward, N);
	}
}

// ================= v25 王の目（docs/30 §4.2）=========================================
// 🔴 扉が割れた**その奥**に現れる（段階設計: 扉 → 割れる → 目が覗く）。
//    受領アセットは 1 メッシュ（瞳の分離なし）なので、**眼球ごと回して注視**する。
void AXGearF1GameMode::SpawnKingEye()
{
	if (bEyeSpawned)
	{
		return;
	}
	bEyeSpawned = true;
	// 🔴 v55 §1c: 眼は**筒の奥**に既に座っている（蓋の一部）。ここでは「開眼」を命じるだけ。
	//    別アクタを空に浮かべると、平面の頃と同じで「奥行きが無い目玉」に戻る。
	if (AXGearKingLid* L = LidActor.Get())
	{
		L->SetEyeReveal(1.f);
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 🔴 開眼（v55 = 筒の奥・退避 %.0fm）— 覗いている感は**奥行き**で作る。"
		            "以後 t=%.0fs から視線の光条が 1 位を舐める（**告知であって判定ではない**）"),
		       V55::LidEyeRecessM, KING_GazeStartSec);
		return;
	}
	UStaticMesh* EM = nullptr;
	UMaterialInterface* EMat = nullptr;
	TArray<FAssetData> Found;
	if (IAssetRegistry* AR = IAssetRegistry::Get())
	{
		AR->GetAssetsByPath(FName(TEXT("/Game/XGear/AI/KING_EYE_01")), Found, true);
	}
	for (const FAssetData& A : Found)
	{
		if (!EM && A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh")))
		{
			EM = Cast<UStaticMesh>(A.GetAsset());
		}
		if (!EMat && A.AssetClassPath.GetAssetName() == FName(TEXT("MaterialInstanceConstant")))
		{
			EMat = Cast<UMaterialInterface>(A.GetAsset());
		}
	}
	if (!EM)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 目: KING_EYE_01 が未インポート → 02_import_ai_assets.py。今回は出さない"));
		return;
	}
	// 🔴 v48 §3: 蓋の**さらに上**（開いた扉の奥から真下を覗く = 壺の外の存在。
	//   注視の回転は TickEye が毎 Tick 上書きするため初期回転は仮）
	const FVector Loc(0.f, 0.f, (GXGearKingLidAlt + 45.f) * M2CM);
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AStaticMeshActor* A = GetWorld()->SpawnActor<AStaticMeshActor>(
		AStaticMeshActor::StaticClass(), Loc, FRotator(-90.f, 0.f, 0.f), SP);
	if (!A)
	{
		return;
	}
	A->SetActorEnableCollision(false);   // v48.2: 目も物理無効（蓋と同じ誤検知源を作らない）
	A->SetMobility(EComponentMobility::Movable);
	UStaticMeshComponent* M = A->GetStaticMeshComponent();
	M->SetStaticMesh(EM);
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 干渉しない（合図であって機構ではない）
	M->SetCastShadow(false);
	M->SetLightingChannels(true, false, true);   // ch2 = 目の灯だけが届く専用チャンネル（扉と同じ流儀）
	if (EMat)
	{
		M->SetMaterial(0, EMat);   // v10.3 の教訓: 材はコンポーネント側で
	}
	if (UPointLightComponent* L = NewObject<UPointLightComponent>(A, TEXT("EyeGlow")))
	{
		L->SetupAttachment(M);
		// 🔴 v25 実見の是正: 灯を**球の中心**に置いていたため外面が照らされず、
		//    「鈍い灰色の球」に見えていた（撮影で確認）。手前に出して面を起こす。
		//    絶対位置にするのは、注視の旋回（SetActorRotation）で灯まで回さないため。
		L->SetUsingAbsoluteLocation(true);
		L->RegisterComponent();
		L->SetWorldLocation(Loc - FVector(KING_EyeLightOffM * M2CM, 0.f, 0.f));
		L->SetIntensity(KING_EyeGlowLm * GXGearEyeLitMul);
		// v30 不具合32: ×4（=1320m）→ 幾何で必要十分な 330m（ch2 = 目しか照らさないので見た目不変）
		L->SetAttenuationRadius(KING_EyeLightRM * M2CM);
		L->SetLightColor(FLinearColor(0.75f, 0.25f, 1.0f).ToFColor(true));
		L->SetCastShadows(false);
		L->SetLightingChannels(false, false, true);   // 🔴 目だけを照らす（盤面に漏れない）
		EyeGlow = L;
	}
	EyeActor = A;
	EyeT = 0.f;
	UE_LOG(LogTemp, Warning,
	       TEXT("[KING] 🔴 目 出現: 扉の奥 (%.0f,%.0f,%.0f)m 差し渡し %.0fm — 開眼 %.1fs "
	            "mat=%s 灯 %.2e lm（×%.2f）"),
	       Loc.X / M2CM, Loc.Y / M2CM, Loc.Z / M2CM, KING_EyeSpanM, KING_EyeOpenDur,
	       EMat ? *EMat->GetName() : TEXT("🔴 既定（MI が見つからない）"),
	       KING_EyeGlowLm * GXGearEyeLitMul, GXGearEyeLitMul);
}

void AXGearF1GameMode::TickEye(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickEye");
	// 🔴 v55: 蓋がある場合、眼は蓋の一部。ここは**標的を渡すだけ**で、
	//    瞳の追従・光条の描画は蓋アクタが持つ（見えの責務を 1 箇所に集める）。
	if (AXGearKingLid* L = LidActor.Get())
	{
		const AXGearPawn* G = GazeTarget.Get();
		FVector Ground = FVector::ZeroVector;
		if (G)
		{
			Ground = G->GetActorLocation();
			Ground.Z = 0.f;
		}
		// v60 §2: 標的が自機なら光条コーンを本人に出さない（画面が琥珀に染まるのを止める）
		L->SetGaze(Ground, G != nullptr, G && G->IsPlayerControlled());
		L->SetPreset(GXGearLidPreset);
		if (!bEyeLogged && G)
		{
			bEyeLogged = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 視線の光条 開始（標的 = 1 位 %s）— 地面を舐める。"
			            "🔴 これは**王の告知**であって判定ではない（Guardian の視線コーン＝捕食判定とは別物・"
			            "色で分ける = 王は琥珀〜金 / Guardian は紫・捕捉赤）"),
			       *G->GetName());
		}
		return;
	}
	AActor* A = EyeActor.Get();
	if (!A || bKingFxHidden)   // v30: OFF 中は注視・明滅の更新も止める（隠れた灯を毎フレーム触らない）
	{
		return;
	}
	EyeT += Dt;
	// 開眼 = スケールで開く（0 → 実寸）。raw 差し渡し 0.9787 → KING_EyeSpanM
	const float K = FMath::Clamp(EyeT / KING_EyeOpenDur, 0.f, 1.f);
	const float S = (KING_EyeSpanM / 0.9787f) * FMath::InterpEaseOut(0.05f, 1.f, K, 2.f);
	A->GetRootComponent()->SetWorldScale3D(FVector(S));
	// 🔴 注視 = **眼球ごと回す**（瞳が分離していないため）。視線の標的 = 1 位（K-2）
	const AXGearPawn* G = GazeTarget.Get();
	const FVector Look = G ? G->GetActorLocation() : FVector::ZeroVector;
	const FVector To = Look - A->GetActorLocation();
	if (To.SizeSquared() > 1.f)
	{
		// 🔴 `To.Rotation()` はメッシュの **+X** を標的へ向ける。虹彩がどの軸を向いているかは
		//    受領アセット次第で、実測しないと判らない（v25 の実見では**のっぺりした裏面**が見えた）。
		//    → 補正 yaw を CVar にして掃引で決める。docs/13 §4「向きは Transform で直す」の範囲。
		FRotator Want = To.Rotation();
		Want.Yaw += GXGearEyeYawFix;
		A->SetActorRotation(FMath::RInterpConstantTo(A->GetActorRotation(), Want, Dt,
		                                             KING_EyeTurnDeg));
	}
	if (UPointLightComponent* L = EyeGlow.Get())
	{
		// 王の呼吸（M-2 と同じ周期）で明滅 = 同じ存在の一部に見せる
		const float Ph = FMath::Sin(2.f * PI * GetWorld()->GetTimeSeconds() / KING_PulseSec);
		L->SetIntensity(KING_EyeGlowLm * K * (0.75f + 0.25f * Ph));
	}
	if (K >= 1.f && !bEyeLogged)
	{
		bEyeLogged = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 目 開眼 完了 — 以後 1 位を注視し続ける（旋回 %.0f°/s = ゆっくり見る）"),
		       KING_EyeTurnDeg);
	}
}

// ================= v20 M-2 脈打つ床（裁定 K-9b）======================================
// 🔴 管轄はこれまで**不可視の円**でしかなかった。管轄光を呼吸させ、**到達半径を実 JurisdictionR()
//    に追従**させることで、収束期の ×2.8 が「脈打つ光がじわじわ広がってくる」になる。
//    ⚠ 走行面マテリアルの頂点変位（設計の本命）は content 再ビルドを要するため v21 以降。
//       本実装は**光による近似**であり、docs/30 §15.2 の代替であることを明記する。
void AXGearF1GameMode::TickPulse(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickPulse");
	const float Rem = SessionRemaining();
	if (Rem < 0.f)
	{
		return;
	}
	const float T = SessionLimitSec() - Rem;
	// v31: 54s（扉 60s の 6s 前 = 王が目を覚ます予兆）
	const float StartAt = (GXGearKingTestSec > 0.f)
		? GXGearKingTestSec : MSec(V43::KING_PulseStartSec, KING_PulseStartSec, V30::KING_PulseStartSec);
	if (T < StartAt)
	{
		return;
	}
	if (!bPulseInit)
	{
		bPulseInit = true;
		// 管轄中心の近くにある点光源 = 10_build_f2.py が置いた F2_ZONE_*_light
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (!It->bTerritorial)
			{
				continue;
			}
			UPointLightComponent* Best = nullptr;
			float BestD = 1e9f;
			for (TActorIterator<APointLight> Li(GetWorld()); Li; ++Li)
			{
				const float D = FVector::Dist2D(Li->GetActorLocation(), It->PatrolCenter) / M2CM;
				if (D < BestD && D < 20.f)
				{
					BestD = D;
					Best = Li->PointLightComponent;
				}
			}
			if (Best)
			{
				ZoneLights.Add(Best);
				ZoneLightBase.Add(Best->Intensity);
				ZoneWardens.Add(*It);   // v31: 遊撃の出発明滅（管轄光が一瞬明滅 = 読める予告）
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 脈動 開始: 管轄光 %d 基（周期 %.1fs / 振幅 ±%.0f%% / "
		            "到達半径は実 JurisdictionR に追従）"),
		       ZoneLights.Num(), KING_PulseSec, KING_PulseAmp * 100.f);
	}
	// ---- v30 不具合32: 脈動+半径拡大の個別 OFF（基準の強度・半径 24m へ戻す）----
	if (GXGearKingPulse == 0)
	{
		if (!bPulseOff)
		{
			bPulseOff = true;
			int32 j = 0;
			for (TWeakObjectPtr<UPointLightComponent>& L : ZoneLights)
			{
				if (UPointLightComponent* P = L.Get())
				{
					P->SetIntensity(ZoneLightBase[j]);
					P->SetAttenuationRadius(24.f * M2CM);
				}
				++j;
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 脈動 OFF（xgear.KingPulse 0 — 半径 24m/基準強度へ復帰。1 で再開）"));
		}
		return;
	}
	bPulseOff = false;
	const float Ph = FMath::Sin(2.f * PI * T / KING_PulseSec);
	// 🔴 到達半径を管轄に追従させる = 収束期の ×2.8 が**床の上で見える**。
	// v30 不具合32: ①上限 KING_PulseRadCapM（旧 196m ×3 灯 = 面積 67 倍の GPU 消費）
	// ②2m 刻みで量子化 — SetAttenuationRadius は**ライトプロキシ再生成**なので、収束期の
	//   連続ランプ中に毎フレーム呼ぶと描画スレッドを毎フレーム churn していた（後半悪化の構造）
	// v31: 基準半径は実効管轄（90m。v30 対照 = 70m）— 旧実装の 70 ハードコードを是正
	const float BaseRM = GXGearV31 ? XGearGetJurV31R() : 70.f;
	const float WantRM = FMath::Floor(
		FMath::Min(FMath::Max(24.f, BaseRM * JurMulNow), KING_PulseRadCapM) / 2.f) * 2.f;
	int32 i = 0;
	for (TWeakObjectPtr<UPointLightComponent>& L : ZoneLights)
	{
		if (UPointLightComponent* P = L.Get())
		{
			// v31 タスク2: 遊撃の出発予告 = 管轄光の明滅（SortieBlinkK が 1.2s だけ 0.2↔2.0 を刻む）
			const float BlinkK = (i < ZoneWardens.Num() && ZoneWardens[i].IsValid())
				? ZoneWardens[i]->SortieBlinkK() : 1.f;
			P->SetIntensity(ZoneLightBase[i] * (1.f + KING_PulseAmp * Ph) * BlinkK);
			P->SetAttenuationRadius(WantRM * M2CM);   // 量子化済み = 値が変わった時だけ実仕事
		}
		++i;
	}
}

// ---- v17 UI（docs/16 §9）: HUD が読むための窓口 ---------------------------------------
void AXGearF1GameMode::GetRanking(TArray<FRankRow>& Out, const AXGearPawn* Self) const
{
	Out.Reset();
	// 🔴 母集団は AXGearPawn のみ = **Guardian（AXGearWarden）は構造的に入らない**（Ric 裁定）
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (AXGearPawn* P = *It)
		{
			FRankRow R;
			R.Pawn = P;
			R.Score = P->Score;
			R.bSelf = (P == Self);
			Out.Add(R);
		}
	}
	Out.Sort([](const FRankRow& A, const FRankRow& B) { return A.Score > B.Score; });
	for (int32 i = 0; i < Out.Num(); ++i)
	{
		Out[i].Rank = i + 1;
	}
}

bool AXGearF1GameMode::NextSessionEvent(FString& OutName, float& OutSec) const
{
	const float Rem = SessionRemaining();
	if (Rem < 0.f)
	{
		return false;
	}
	const float T = SessionLimitSec() - Rem;   // 経過秒
	// 🔴 §2.1 計器を狂わせない: HUD の予告時計は**実際の発火時刻**（v31/v30 スイッチ込み）を読む
	struct FEv { const TCHAR* Name; float At; };
	const FEv Evs[] = {
		{ TEXT("弦1 封鎖"), MSec(V43::SES_Chord1Sec, SES_Chord1Sec, V30::SES_Chord1Sec) },
		{ TEXT("弦2 封鎖"), MSec(V43::SES_Chord2Sec, SES_Chord2Sec, V30::SES_Chord2Sec) },
		{ TEXT("管轄拡大"), MSec(V43::SES_ConvergeFrom, SES_ConvergeFrom, V30::SES_ConvergeFrom) },
		{ TEXT("第三幕"),   MSec(V43::SES_Act2EndSec, SES_CompressEndSec, V30::SES_ConvergeFrom) },
	};
	float Best = 1e9f;
	const TCHAR* BestName = nullptr;
	for (const FEv& E : Evs)
	{
		const float D = E.At - T;
		if (D > 0.f && D < Best)
		{
			Best = D;
			BestName = E.Name;
		}
	}
	if (!BestName || Best > SES_CloseWarnSec)
	{
		return false;   // 予告は 30s 前から（docs/26 §8 SES_CloseWarnSec）= 情報を出しすぎない
	}
	OutName = BestName;
	OutSec = Best;
	return true;
}

// v45 §6: 位置を含む縄張り球（アクティブな最初の 1 つ。範囲 = StageRangeM = 光の環と一致）
AXGearTurfBall* AXGearF1GameMode::TurfAt(const FVector& LocCm) const
{
	for (TActorIterator<AXGearTurfBall> It(GetWorld()); It; ++It)
	{
		AXGearTurfBall* B = *It;
		if (!B->IsConsumable()) { continue; }
		if (FVector::Dist2D(B->GetActorLocation(), LocCm) / M2CM <= B->StageRangeM())
		{
			return B;
		}
	}
	return nullptr;
}

void AXGearF1GameMode::NotifyMobKill(AXGearPawn* Killer, int32 DropCrystals, bool bThrall,
                                    const FString& MobKey, bool bGold, bool bCapture,
                                    AXGearPawn* TurfLord, bool bStealClaim, bool bActivePE,
                                    bool bSilver)
{
	// docs/26 §3a「PE 撃破 = tier に比例」。tier の代理値 = drop 数（1〜6）
	// 【暫定裁定 V12-1】撃破の帰属は **最大ヘイト保持者**（削った者が取る = 蟲毒の漁夫の利と整合）
	if (!Killer || Killer->IsDying())
	{
		return;
	}
	// v21 M-3: 取り込まれた個体は ×KING_ThrallScoreMul（怖いが美味い = 近づく理由を作る）
	// 🔴 v25（Ric 裁定）: **PE は大きさによってスコアが変わる**。tier の代理値ではなく
	//    **差し渡し[m] × SCORE_MobPerSpanM** で決める（「大きいほど高得点」が直感と一致する）。
	//    強化 → 大物を狩れる → スコア、の因果がここで閉じる。
	// v31 タスク3: 金の PE は ×EVT_GoldScoreMul（強制的な交差点への対価）。
	// 🔴 取り込み個体が金になった場合は**重ねない**（max）— ×10 の暴騰は序列を 1 撃で壊す
	const float Span = MobSpanM(MobKey);
	// 🔴 v43（docs/43 §3）: **級表**（S12/M30/L70/XL150）+ 金 ×3（級表では ×5 が試合を単独で決める）。
	//   preset 0 = 旧比例式（差し渡し × SCORE_MobPerSpanM・金 ×5）へ完全復帰。thrall ×2 は不変（max 合成）。
	const float GoldMul = MSec(V43::EVT_GoldScoreMul, EVT_GoldScoreMul, EVT_GoldScoreMul);
	const float RareMul = FMath::Max(bThrall ? KING_ThrallScoreMul : 1.f,
	                                 // 🔴 v160 §2: 金 ×3 / 銀 ×2（等級は Mob が持つ = 取り違えようがない）
	                                 bGold ? GoldMul
	                                       : (bSilver ? V134::SilverScoreMul : 1.f));
	const int32 Cls = V43ClassOfSpan(Span);
	float Pts = (GXGearMatchPreset ? V43::ClassPts[Cls] : Span * SCORE_MobPerSpanM) * RareMul;
	// 🔴 v52 §2（docs/51 §2a）: 活性 PE は**級 ×1.5**（撃って沈静させる手間の対価）
	if (bActivePE)
	{
		Pts *= V52::ActiveScoreMul;
	}
	// 🔴 v46 §3b-1 強奪の精算: 撃墜者本人が 8s 窓内に捕獲した獲物 = ×1.25（帳簿 = [CONTEST]）
	if (bCapture && bStealClaim)
	{
		const float Base = Pts;
		Pts *= V46::StealBonusMul;
		++V46Steals;
		UE_LOG(LogTemp, Warning,
		       TEXT("[CONTEST] 奪取成立 #%d %s（%.0f → %.0f 点 = ×%.2f / 撃墜→強奪の動線 / docs/46 §3b）"),
		       V46Steals, *Killer->GetName(), Base, Pts, V46::StealBonusMul);
	}
	// v35（docs/36 §4）: 入手経路 = 捕獲（v43 = 級表 / preset0 = v25 比例式 = 経済の連続性の分子）
	UE_LOG(LogTemp, Log, TEXT("[SCORE] PE %s %s %s級 差し渡し %.2fm → %.0f 点%s%s%s"),
	       bCapture ? TEXT("捕獲") : TEXT("撃破"),
	       *MobKey, V43ClassName(Cls), Span, Pts, bThrall ? TEXT("（取込 ×2）") : TEXT(""),
	       *(bGold ? FString::Printf(TEXT("（金 ×%.0f）"), GoldMul) : FString()),
	       bStealClaim ? TEXT("（奪取 ×1.25）") : TEXT(""));
	// 🔴 v49 §6（docs/49 / docs/31 v6）: みかじめ料（80/20）は縄張りごと全廃 — 得点は全額本人へ
	Killer->AddScore(Pts, bGold ? TEXT("PE(金)") : (bThrall ? TEXT("PE(取込)") : TEXT("PE")));
	// 🔴 v62-10 C-16 観測: 「最後に PE を得点へ変えた時刻」を刻むのは**この 1 地点だけ**
	//   （= 得点が動いた地点。網の命中や捕獲開始では刻まない = 狩りの成立で定義する）。
	Killer->LastPeScoreT = GetWorld()->GetTimeSeconds();
	// 🔴 v43 §6b: 捕獲完了バナー（級と点を大きく 0.8s。人間にだけ = bot は読まない）
	// 🔴 v71 / docs/62 §4（C-24 根治）: 判定を `IsPlayerControlled()` から
	//   **HUD が描くのと同一の参照**（`XGearLocalViewPawn`）へ統一する。
	//   真因 = 両者が別の機体を指しうること（docs/56 類型A）。
	//   食い違いが起きたら**黙って外さずログに出す**（再発を見えるようにする）。
	AXGearPawn* ViewP = XGearLocalViewPawn(GetWorld());
	if (bCapture && Killer->IsPlayerControlled() && Killer != ViewP)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[SCOREPOP] 🔴 参照の食い違い: 得点者=%s / HUD が描く機体=%s"
		            " — これが C-24 の真因（docs/62 §4）"),
		       *Killer->GetName(), ViewP ? *ViewP->GetName() : TEXT("なし"));
	}
	if (bCapture && ViewP != nullptr && Killer == ViewP)
	{
		// 🔴 v62-16 ■4（Ric 裁定）: **出すのは得点の数値のみ**。
		//   ■5 でネームタグを消す版なので、HUD を増やす方向に流れない。
		//   級名・「捕獲」の語は落とす（級は PE の実寸と浮上時間が既に語っている = R-3）。
		//   初期は**捕獲得点のみ**（PE 撃破・宝珠・金XL へ広げるかは [Q]）。
		Killer->CaptureBannerT = V62Q::ScorePopSec;
		Killer->CaptureBannerText = FString::Printf(TEXT("+%.0f"), Pts);
		// 🔴 v62-16 仕上げ ■4: **得点確定と同フレーム**でスクショを要求する。
		//   前版は 4s 間隔で撮って 0.9s の表示を捉えられず、金系画素の検出も
		//   MARKED の橙を拾った偽陽性だった。→ 撮る瞬間を機構側から決める。
		//   判定は**数値の読み取り**（期待文字列を併記してログに出す）。
		if (GXGearScorePopShot != 0)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[SCOREPOP] 撮影要求 期待文字列=\"%s\"（%d 文字 / うち数字 %d）"),
			       *Killer->CaptureBannerText, Killer->CaptureBannerText.Len(),
			       Killer->CaptureBannerText.Len() - 1);
			// 🔴 実績のある経路（XGearGameMode の [SHOT]）と**同じ 3 引数版**を使う。
			//   初版は bShowUI=false で HUD を除外して撮り（字形塊 0）、
			//   次に 1 引数版 true にしたが XGearAuto に出ず、拾えたのは火花だった。
			//   = 同じ問題を 2 度踏んだので、**動いていると分かっている呼び方に揃える**。
			// 🔴 同フレーム要求だと**バナー描画前のフレーム末**で処理され、HUD は写るのに
			//   中央スコアだけ写らなかった（実写で確認）。→ 0.3s 遅らせて表示の**中間**で撮る。
			PopShotT = 0.30f;
			PopShotName = Killer->CaptureBannerText;
		}
	}
	// 🔴 v47 §8: XL・金の捕獲完了は全員へ（「RIVAL が XL を確保」= 状況判断の材料）
	if (bCapture && (Cls == 3 || bGold))
	{
		Announce(2, FString::Printf(TEXT("%s が %s%s を確保"),
		                            Killer->IsPlayerControlled() ? TEXT("X-GEAR") : TEXT("RIVAL"),
		                            bGold ? TEXT("金") : TEXT(""),
		                            Cls == 3 ? TEXT("XL") : V43ClassName(Cls)));
	}
	if (bCapture)
	{
		XGearNet::Stats().ScoreSum += Pts;   // 経済の連続性（docs/36 §7）の集計
	}
}

// 🔴 v47 §8: 戦況アナウンス（優先度キュー・頻度上限 = v10 極小 HUD の抑制原則。事実のみ = §2.1）
void AXGearF1GameMode::Announce(int32 Prio, const FString& Text)
{
	for (const FV47Announce& A : AnnounceQ)
	{
		if (A.Text == Text) { return; }   // 同文はキューに積まない（多発時の氾濫防止）
	}
	AnnounceQ.Add({Prio, Text});
}

// v46 §3b-2: 空の価値の先読み（NotifyMobKill の級表・thrall/金倍率と同式。turf 80/20 と奪取 ×1.25 は
//   確定時にしか決まらないため含めない = 表示は「積荷そのものの値段」）
float AXGearF1GameMode::MobPtsPreview(const FString& MobKey, bool bThrall, bool bGold) const
{
	const float Span = MobSpanM(MobKey);
	const float GoldMul = MSec(V43::EVT_GoldScoreMul, EVT_GoldScoreMul, EVT_GoldScoreMul);
	const float RareMul = FMath::Max(bThrall ? KING_ThrallScoreMul : 1.f,
	                                 bGold ? GoldMul : 1.f);   // 🔴 v160: 銀は下の予告では出さない
	const int32 Cls = V43ClassOfSpan(Span);
	return (GXGearMatchPreset ? V43::ClassPts[Cls] : Span * SCORE_MobPerSpanM) * RareMul;
}

// ================= 🔴 v43 三幕の生態（docs/43 §2a・§2b）=========================================
// スコアの弧は**乗算でなく生態**で作る: 幕ごとに湧く PE の級構成が変わり、終盤ほど 1 捕獲が重い。
// 王の刻は L/XL が**中央バイアス**で湧く（壺の凝縮）。ラストゴールド 300s = 金 L 中央確定湧き。

int32 AXGearF1GameMode::V43CurrentAct() const
{
	const float T = SessionTime();
	if (T < MSec(V43::SES_Act1EndSec, SES_GatherEndSec, V30::SES_GatherEndSec)) { return 0; }
	if (T < MSec(V43::SES_Act2EndSec, SES_CompressEndSec, V30::SES_CompressEndSec)) { return 1; }
	return 2;
}

// ============ 🔴 v123 / docs/66 §3: 確認部屋の的 ============================
// 設計の要点（別系統を作らないこと）:
//   ・PE は**レベルに置かれている 20 体をそのまま使う**。級の散らしは
//     試合の初期化と**同じ `V43RespawnSpec` → `RespecModel`** を通す。
//     → 「練習用の的」という第 2 の生態を作らない（作れば必ず試合と乖離する）。
//   ・時計が止まっている（Practice は Match でない）ので幕1 初期化が走らない。
//     ここで**一度だけ**同じ処理を手で起こす。
//   ・bot は**停止したダミー**にする（docs/66 §3.1）。凍結フラグは既存の
//     `bSessionFrozen` を再利用 — 当たり判定・被弾・麻痺・拘束は生きたまま止まる。
void AXGearF1GameMode::SetupPracticeRoom()
{
	using namespace XGearTuning;
	if (bPracSetupDone || !GetWorld()) { return; }
	bPracSetupDone = true;

	AXGearPawn* Me = nullptr;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (It->IsPlayerControlled()) { Me = *It; break; }
	}
	if (!Me)
	{
		UE_LOG(LogTemp, Error, TEXT("[PRACTICE] 🔴 自機が見つからないので的を置けません"));
		return;
	}
	// 🔴 v124 §5.2: 指定があれば自機の機体を差し替える（走行を 9 機で比べるため）
	if (!GXGearPracGear.IsEmpty())
	{
		Me->SetGearModel(GXGearPracGear);
		UE_LOG(LogTemp, Warning, TEXT("[PRACTICE] 自機の機体を **%s** へ差し替え（走行の比較用）"),
		       *GXGearPracGear);
	}

	const FVector C = Me->GetActorLocation();
	// 🔴 的は**正面の扇**に置く（環状にしない）。
	//   最初は全周に置いたが、チェイスカメラは前しか見ないので
	//   **半分以上が一度も画面に入らなかった**（docs/13 §15.5 =「出した」は画角の幾何で持つ）。
	//   ±55° の扇に寄せると、的も不死鳥の照射も框に入る。
	const FVector F = Me->GetActorForwardVector().GetSafeNormal2D();
	const float BaseYaw = FMath::Atan2(F.Y, F.X);
	const float FanRad = FMath::DegreesToRadians(55.f);

	// ---- ① PE: 級を散らす（試合と同じ経路）+ 近くへ寄せる ----
	int32 NMoved = 0, NResp = 0;
	int32 Idx = 0;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (MobSpanM(It->ModelKey) > 10.f) { continue; }   // 王・中ボスは対象外
		FString Key; FVector L; bool bRel = false;
		V43RespawnSpec(*It, Key, L, bRel);
		if (Key != It->ModelKey) { It->RespecModel(Key, nullptr); ++NResp; }
		if (NMoved < V123::PracMobN)
		{
			// 自機の周りへ環状に寄せる（26m 圏 = 不死鳥の照射が框に入る距離・§4.1）
			const float A = BaseYaw + FMath::Lerp(-FanRad, FanRad,
				float(Idx) / float(FMath::Max(1, V123::PracMobN - 1)));
			const float R = V123::PracTargetRM * M2CM * 0.75f;
			FVector To = C + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * R;
			It->SetActorLocation(To, false, nullptr, ETeleportType::TeleportPhysics);
			++NMoved; ++Idx;
		}
	}
	int32 Alive[4], Total = 0;
	V43Census(Alive, Total);

	// ---- ② bot: 停止したダミーとして近くへ ----
	int32 NDummy = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (It->IsPlayerControlled() || NDummy >= V123::PracDummyN) { continue; }
		// ダミーは PE より内側・扇の内寄りへ（PE と重ならない）
		const float A = BaseYaw + FMath::Lerp(-FanRad * 0.6f, FanRad * 0.6f,
			float(NDummy) / float(FMath::Max(1, V123::PracDummyN - 1)));
		const float R = V123::PracTargetRM * M2CM * 0.45f;
		It->SetActorLocation(C + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * R,
		                     false, nullptr, ETeleportType::TeleportPhysics);
		It->bSessionFrozen = true;   // 🔴 止める。ただし**被弾・麻痺・拘束は生きている**
		++NDummy;
	}

	// ---- ③ 🔴 v140: 拾得物を部屋に湧かせる（turfball / セムテックス）----
	//   🔴 ボタンにしない（Ric 裁定 v137 [Q]2 ②）= 「拾って使う」が本来の動線。
	//   ボタンで出すと**拾得の前提そのもの**が検証できない。
	FActorSpawnParameters PSP;
	PSP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	int32 NTurf = 0, NSmtx = 0;
	for (int32 i = 0; i < 2; ++i)
	{
		// 自機の正面・手前（拾いに行ける距離 = 歩いて 1〜2 秒）
		const float A = BaseYaw + FMath::Lerp(-FanRad * 0.35f, FanRad * 0.35f, float(i));
		const FVector P2 = C + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * (9.f * M2CM);
		if (AXGearTurfBall* TB = GetWorld()->SpawnActor<AXGearTurfBall>(
				AXGearTurfBall::StaticClass(), P2 + FVector(0, 0, 1.2f * M2CM),
				FRotator::ZeroRotator, PSP))
		{
			bool bOk = false;
			const TArray<FTurfDef>& Ds = XGearTurf::Registry(bOk);
			if (bOk && Ds.Num()) { TB->Setup(nullptr, Ds[0], FVector::ZeroVector, 0.f); }
			TB->MakeStealGuard(nullptr);   // 縄張り FSM を通さずその場に置く（拾える形）
			++NTurf;
		}
		const FVector P3 = C + FVector(FMath::Cos(A + 0.5f), FMath::Sin(A + 0.5f), 0.f)
		                   * (11.f * M2CM);
		if (AXGearSemtexPickup* S = GetWorld()->SpawnActor<AXGearSemtexPickup>(
				AXGearSemtexPickup::StaticClass(),
				P3 + FVector(0, 0, SMTX_BodySpanM * 0.5f * M2CM), FRotator::ZeroRotator, PSP))
		{
			(void)S; ++NSmtx;
		}
	}
	// 🔴 v144 §2 / docs/56 §5.13: **金色 SENTRY を確認部屋から見られるようにする**。
	//   待たないと見られない要素は、検証も判定も待たされ続ける。
	{
		// 🔴 v151 §1.5: **SENTRY を優先して金色にする**。
		//   本機能は「金色 SENTRY」であり、Ric の参照画も SENTRY（2.6m）。
		//   先頭の 2 体を無差別に金色にすると 1.35m の蜘蛛が当たり、
		//   **参照画と別の個体を比べる**ことになる（実測で踏んだ）。
		// 🔴 v151 §1.5: 部屋には**必ず金色 SENTRY を 1 体**置く。
		//   本機能は「金色 SENTRY」で、Ric の参照画も SENTRY（2.60m）。
		//   部屋の生態は蜘蛛（1.35m）に寄るので、**SENTRY へ作り替えてから**金色にする
		//   （そうしないと参照画と**別の個体**を比べることになる = 実測で踏んだ）。
		int32 NG = 0;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (MobSpanM(It->ModelKey) > 10.f || It->IsGolden()) { continue; }
			FVector L2 = It->GetActorLocation();
			It->RespecModel(FString(V143::RiftSentryKey), &L2);   // = MON_PRISM_SENTRY
			It->MakeGolden();
			++NG;
			if (NG >= 2) { break; }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRACTICE] 金色 SENTRY を **%d 体** 置いた（v144 §2 / 実ライトで周囲を照らす）"), NG);
	}

	UE_LOG(LogTemp, Warning,
	       TEXT("[PRACTICE] 拾得物を配置: turfball **%d 個** / セムテックス **%d 個**"
	            "（🔴 ボタンではなく**拾って使う** = 本来の動線 / 9〜11m 圏）"),
	       NTurf, NSmtx);

	UE_LOG(LogTemp, Warning,
	       TEXT("[PRACTICE] 的を配置: ダミー機体 **%d 機**（停止・被弾は生きている） ｜ "
	            "PE **%d 体**を %.0fm 圏へ（再構成 %d 体 → S=%d M=%d L=%d XL=%d / %d） ｜ "
	            "🔴 生態は**試合と同じ V43RespawnSpec** を通した（練習用の別系統は作っていない）"),
	       NDummy, NMoved, V123::PracTargetRM * 0.75f, NResp,
	       Alive[0], Alive[1], Alive[2], Alive[3], Total);
}

// 的の復帰（docs/66 §3.1「倒されたら一定時間で復帰する」）。
// 🔴 PE の復帰は**試合の仕組みをそのまま使う**（`V43RespawnSpec` が呼ばれる既存経路）。
//   ここで足すのは**ダミー機体の凍結の維持**だけ — リスポーンで凍結が解けるため。
void AXGearF1GameMode::TickPracticeRoom(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickPracticeRoom");
	using namespace XGearTuning;
	// 🔴 v181 §(c): **INSPECT でも自機の不死を効かせる**（同じ仕組みを使う / §5.32）。
	//   実測で名指しした連鎖:
	//     [INSPECT] 着せ替え成功 → 2 秒後 [B3] 要素⑤発火: 黒フェード → respawn
	//     → respawn が SetGearModel(NextGearKey()) を呼ぶ → ApplyGearMesh
	//     → **見ていたモデルが profile 既定（GM_EVO_01）へ戻る**
	//   = 「押した名前と画面のものが食い違う」の正体。見ている間に死なせない。
	//   🔴 試合側の死の経路（docs/02 §6.0 執行のみ）には一切触っていない。
	const bool bInspectNow = ShellActor && ShellActor->IsInspectLive();
	if (!ShellActor || (!ShellActor->IsPracticeLive() && !bInspectNow) || !GetWorld())
	{
		return;
	}
	SetupPracticeRoom();

	// ══════ 🔴 v142 §3: フレーム内の描画物を**全列挙**（クラス非限定）══════
	// 🔴 v142: 値は「何秒の時点で撮るか」。最初の Tick で撃つと**部屋がまだ空**で、
	//   「全 1 件」のような**空振りの列挙**になる（実際に 1 回やった）。
	if (GXGearFrameCensus > 0 && GetWorld()->GetTimeSeconds() >= float(GXGearFrameCensus))
	{
		GXGearFrameCensus = 0;   // 1 回だけ
		APlayerController* PCc = GetWorld()->GetFirstPlayerController();
		int32 VX = 0, VY = 0;
		if (PCc) { PCc->GetViewportSize(VX, VY); }
		struct FEnt { FString Cls; FString Name; float Frac; float Dist; float SX; float SY; };
		TArray<FEnt> Ents;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			AActor* A = *It;
			if (!A || !PCc) { continue; }
			TArray<UPrimitiveComponent*> Prims;
			A->GetComponents<UPrimitiveComponent>(Prims);
			for (UPrimitiveComponent* Pc : Prims)
			{
				if (!Pc || !Pc->IsVisible() || !Pc->IsRegistered()) { continue; }
				const FBoxSphereBounds B = Pc->Bounds;
				FVector2D S;
				if (!PCc->ProjectWorldLocationToScreen(B.Origin, S)) { continue; }
				if (S.X < -VX || S.X > VX * 2 || S.Y < -VY || S.Y > VY * 2) { continue; }
				const float D = FVector::Dist(B.Origin, PCc->PlayerCameraManager
				                              ? PCc->PlayerCameraManager->GetCameraLocation()
				                              : FVector::ZeroVector);
				if (D < 1.f) { continue; }
				// 画面に占める大きさの目安 = 半径 / 距離（角半径）
				const float Frac = (B.SphereRadius / D);
				Ents.Add({A->GetClass()->GetName(), Pc->GetName(), Frac, D / M2CM,
				          float(S.X) / float(FMath::Max(1, VX)),
				          float(S.Y) / float(FMath::Max(1, VY))});
			}
		}
		Ents.Sort([](const FEnt& a, const FEnt& b) { return a.Frac > b.Frac; });
		UE_LOG(LogTemp, Warning,
		       TEXT("[FRAMECENSUS] ===== 画面占有の大きい順 上位 18 / 全 %d 件 ====="), Ents.Num());
		for (int32 i = 0; i < FMath::Min(18, Ents.Num()); ++i)
		{
			const FEnt& E = Ents[i];
			UE_LOG(LogTemp, Warning,
			       TEXT("[FRAMECENSUS] %2d  角半径 %.3f  dist %5.1fm  screen(%+4.0f%%,%+4.0f%%)  "
			            "%s :: %s"),
			       i + 1, E.Frac, E.Dist, E.SX * 100.f, E.SY * 100.f, *E.Cls, *E.Name);
		}
	}

	// ══════ 🔴 v157 §2: 級別ライトの census（実機の値を読む）══════
	if (GXGearClassLightCensus != 0)
	{
		GXGearClassLightCensus = 0;
		struct FAgg { int32 N=0; float Lm=0; float RM=0; FString Col; FString Key; };
		FAgg A[4];
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (It->MobState == EMobState::Dead) { continue; }
			const int32 c = FMath::Clamp(It->ClassIdx(), 0, 3);
			// 🔴 v157: **名前で取る**（FindComponentByClass は最初の 1 つ = 別のライトを
			//   掴みうる）。階級発光は MobGlow という名前の PointLight。
			UPointLightComponent* G = nullptr;
			TArray<UPointLightComponent*> Ls;
			It->GetComponents<UPointLightComponent>(Ls);
			for (UPointLightComponent* Lp : Ls)
			{
				if (Lp && Lp->GetName().Contains(TEXT("MobGlow"))) { G = Lp; break; }
			}
			if (!G) { continue; }
			A[c].N++;
			A[c].Lm = G->Intensity;
			A[c].RM = G->AttenuationRadius / M2CM;
			const FLinearColor LC = G->GetLightColor();
			A[c].Col = FString::Printf(TEXT("(%.2f,%.2f,%.2f)"), LC.R, LC.G, LC.B);
			A[c].Key = It->ModelKey;
		}
		static const TCHAR* CN[4] = { TEXT("S"), TEXT("M"), TEXT("L"), TEXT("XL") };
		UE_LOG(LogTemp, Warning, TEXT("[CLASSLIGHT] ===== 級別の実機ライト（光で級が読めるか）====="));
		for (int32 c = 0; c < 4; ++c)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[CLASSLIGHT] %-2s 個体 %d ｜ 強度 **%.0f lm** / 半径 **%.1fm** / 色 %s ｜ %s"),
			       CN[c], A[c].N, A[c].Lm, A[c].RM,
			       A[c].Col.IsEmpty() ? TEXT("—") : *A[c].Col,
			       A[c].Key.IsEmpty() ? TEXT("—") : *A[c].Key);
		}
	}

	// ══════ 🔴 v153: **1 体だけ残して他を隠す**（撮影用・見えは変えない）══════
	if (GXGearSoloMob != 0 && !bSoloApplied)
	{
		bSoloApplied = true;
		AXGearMob* Keep = nullptr;
		float Best = -1.f;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (It->MobState == EMobState::Dead) { continue; }
			const bool bWant = (GXGearSoloMob == 1) ? It->IsGolden() : true;
			if (!bWant) { continue; }
			const float Sp = It->GameplaySpanM();
			if (Sp > Best) { Best = Sp; Keep = *It; }
		}
		int32 NHid = 0;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (*It == Keep) { continue; }
			It->SetActorHiddenInGame(true); ++NHid;
		}
		// ダミー機体と破砕片も退ける（手前を塞ぐのはこの 2 つ = 実測）
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			if (!It->IsPlayerControlled()) { It->SetActorHiddenInGame(true); ++NHid; }
		}
		for (TActorIterator<AXGearShardBurst> It(GetWorld()); It; ++It)
		{
			It->SetActorHiddenInGame(true); ++NHid;
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[SOLO] 🔴 **%s** だけ残して **%d 体/個**を隠した"
		            "（撮影用 / 🔴 材・光・明るさは触っていない = 隠しただけ）"),
		       Keep ? *Keep->ModelKey : TEXT("(対象なし)"), NHid);
	}

	// ══════ 🔴 v142 §3 / C-58: 強い光を**1 体だけ**に当てる ══════
	//   亜空間は一切使わない（口も地面光も出さない）。
	//   光の強さは v139 で破片を増やした値と同じ 9000 lm（条件を揃える）。
	if (GXGearPracLightTest != 0 && !PracTestLight)
	{
		AActor* Target = nullptr;
		if (GXGearPracLightTest == 1)
		{
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				if (MobSpanM(It->ModelKey) > 10.f) { continue; }   // 王・中ボスは除く
				Target = *It; break;
			}
		}
		else
		{
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				if (It->IsPlayerControlled()) { continue; }
				Target = *It; break;
			}
		}
		if (Target)
		{
			PracTestLight = NewObject<UPointLightComponent>(Target);
			PracTestLight->SetupAttachment(Target->GetRootComponent());
			PracTestLight->RegisterComponent();
			PracTestLight->SetRelativeLocation(FVector(0, 0, 2.2f * M2CM));
			PracTestLight->SetIntensity(9000.f);              // v139 と同じ強さ
			PracTestLight->SetAttenuationRadius(14.f * M2CM);
			PracTestLight->SetLightColor(FLinearColor(1.f, 0.92f, 0.80f));
			PracTestLight->SetCastShadows(false);
			UE_LOG(LogTemp, Warning,
			       TEXT("[C58] 強い光を **%s** に当てた（%s / 9000lm / 🔴 亜空間は使っていない）"
			            " — 白い角張った塊が出るかを撮る"),
			       *Target->GetName(),
			       GXGearPracLightTest == 1 ? TEXT("PE 1 体") : TEXT("ダミー機体 1 体"));
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("[C58] 🔴 対象が見つからない（%d）"), GXGearPracLightTest);
		}
	}

	// 🔴 v123: 確認部屋では**自機は執行されない**。
	//   実走で実際に踏んだ: 自機は止まっているので RPM が落ちて失速 → Guardian が執行 →
	//   リスポーン画面が被さり、**キルストリークの検証も §4.1 の実写も中断される**。
	//   世界（Guardian・PE・ライティング）は**試合のまま**にして、自機の不死だけを与える
	//   — 部屋の目的は「押せば出る挙動と効果を見る」ことなので、死はその邪魔にしかならない。
	//   🔴 試合側の死の経路（docs/02 §6.0 執行のみ）には一切触っていない。
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (It->IsPlayerControlled() && GXGearPracImmune != 0) { It->PracticeKeepImmune(2.f); }
	}

	int32 NFroze = 0, NAlive = 0, NMob = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (It->IsPlayerControlled()) { continue; }
		++NAlive;
		if (!It->bSessionFrozen && !It->IsDying())
		{
			It->bSessionFrozen = true;   // 復帰後に動き出したものを再び止める
			++NFroze; ++PracRespawned;
		}
	}
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (MobSpanM(It->ModelKey) <= 10.f && It->MobHpFrac() > 0.f) { ++NMob; }
	}
	// ---- 🔴 v131 / docs/67 §2.3: 被弾の揺れの検証リグ ----
	//   2.5s 間隔で 6 種を順に。間が空くので「喰らっていない区間」も同じランに入る。
	if (GXGearImpactTest > 0.f && GetWorld()->GetTimeSeconds() >= GXGearImpactTest)
	{
		ImpactRigT += Dt;
		if (ImpactRigT >= 2.5f && ImpactRigStep + 1 < int32(V131::EImpact::Max))
		{
			ImpactRigT = 0.f;
			++ImpactRigStep;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				if (!It->IsPlayerControlled()) { continue; }
				// 🔴 **製品と同じ入口**（ApplyImpactShake）を通す。別経路で揺らさない。
				It->ApplyImpactShake(ImpactRigStep, It->GetActorRightVector(), TEXT("検証リグ"));
			}
			UE_LOG(LogTemp, Warning, TEXT("[IMPACT-RIG] %d/%d 種目 **%s** を喰らわせた"),
			       ImpactRigStep + 1, int32(V131::EImpact::Max),
			       V131::ImpactName(ImpactRigStep));
		}
	}

	// ---- 🔴 v124 / docs/66 §5.2: 走行の記録（名指しの材料）----
	if (GXGearGaitLog > 0.f)
	{
		PracGaitT -= Dt;
		if (PracGaitT <= 0.f)
		{
			PracGaitT = GXGearGaitLog;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				if (!It->IsPlayerControlled()) { continue; }
				const FVector V = It->GetVelocity();
				const float Sp = V.Size2D() / 100.f;
				const FRotator Rot = It->GetActorRotation();
				// 🔴 容疑①「前が読めない」= **進んでいる向き**と**機首の向き**の差。
				//   放射状の形でも、この差が 0 なら形の問題であって挙動の問題ではない。
				float DriftDeg = 0.f;
				if (Sp > 0.5f)
				{
					DriftDeg = FMath::Abs(FMath::FindDeltaAngleDegrees(
						Rot.Yaw, FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X))));
				}
				// 容疑②「旋回時の傾きが無い」= ロール
				// 容疑③「接地高さ」= 足元から地面まで
				const float YawRate = FMath::Abs(FMath::FindDeltaAngleDegrees(PracPrevYaw, Rot.Yaw))
				                      / FMath::Max(0.001f, GXGearGaitLog);
				PracPrevYaw = Rot.Yaw;
				XGearData::FRec(TEXT("gait"))
					.Add(TEXT("key"), It->GearModelKey)
					.Add(TEXT("spd"), Sp)
					.Add(TEXT("yawrate"), YawRate)
					.Add(TEXT("drift"), DriftDeg)
					.Add(TEXT("roll"), Rot.Roll)
					.Add(TEXT("pitch"), Rot.Pitch)
					// 🔴 「傾かない」を**正しい対象**で測る。
					//   アクタのロールだけ見ると、見た目の傾きがメッシュ側（Body の相対回転）や
					//   カメラ側（SpringArm）に入っている場合を取りこぼす
					//   = docs/56 §3-A「別の駆動源」の静的版。**3 つとも**出す。
					.Add(TEXT("meshroll"), It->GearMeshRollDeg())
					.Add(TEXT("camroll"), It->CamRollDeg())
					// 🔴 v125 §1 副作用: **地面に貼るものと当たり判定は傾かないこと**。
					//   前照灯は Capsule に付いている（Body ではない）ので傾かないはずだが、
					//   「はず」で済ませない。実値を出して分母つきで判定する。
					.Add(TEXT("hlroll"), It->HeadlightRollDeg())
					.Add(TEXT("caproll"), It->CapsuleRollDeg())
					.Add(TEXT("sweepr"), It->SweepRadiusM())
					.Add(TEXT("steer"), It->HndSteer)
					.Add(TEXT("banksteer"), It->BankSteerDeg)
					.Add(TEXT("banklunge"), It->BankLungeDeg)
					// 🔴 v131 / docs/67 §2.3: 被弾の揺れは**見た目のみ**。
					//   揺れている最中に hlroll（地面を照らす光）・caproll（当たり判定）・
					//   sweepr（判定の大きさ）が動かないことを、同じ行で突き合わせる。
					//   「触っていないから大丈夫」は構造の主張。実値で示す（v125 と同法）。
					.Add(TEXT("impkind"), It->ImpactKind)
					.Add(TEXT("impamp"), It->ImpactAmpNow)
					.Add(TEXT("improll"), It->ImpactRollDeg)
					.Add(TEXT("imppitch"), It->ImpactPitchDeg)
					.Add(TEXT("impn"), It->ImpactN)
					.Add(TEXT("z"), It->GetActorLocation().Z / 100.f)
					.Emit();
			}
		}
	}

	PracLogT -= Dt;
	if (PracLogT <= 0.f)
	{
		PracLogT = 5.0f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRACTICE] 的 census: ダミー %d 機（再凍結のべ %d） ｜ PE 生存 %d 体 ｜ "
		            "ライティング時刻 %.0fs（xgear.PracticeT / 0 = 幕1 の暗さ）"),
		       NAlive, PracRespawned, NMob, XGearPracticeLightT());
	}
	(void)NFroze;
}

// ══════ 🔴 v197 §1b census: F-1 の走行面を実機のトレースで格子標本 ══════
//   glb の解析（tools/f1_terrain_census.py）と**独立な 2 本目**（docs/56 §1d = 同じ量を 2 通りで測る）。
//   10m 格子・r ≤ 205m・上（+300m）から落として XG_DECK（F1_TERRAIN）に最初に当たる点の z と面の傾き。
//   直す前 = 傾斜の形 / 直した後 = max−min ≤ 1cm（Ric の受入値）。
void AXGearF1GameMode::LogF1Grid()
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	const float Step = 10.f, RMax = 205.f;
	int32 N = 0, NMiss = 0, NSlope2 = 0, NSlope5 = 0;
	float ZMin = 1e9f, ZMax = -1e9f;
	struct FBand { int32 N = 0; float Sum = 0.f, Min = 1e9f, Max = -1e9f; };
	FBand Bands[15];
	TArray<FString> Pts;
	TArray<float> Zs, Sl;
	for (float X = -RMax; X <= RMax + 0.01f; X += Step)
	{
		for (float Y = -RMax; Y <= RMax + 0.01f; Y += Step)
		{
			const float Rr = FMath::Sqrt(X * X + Y * Y);
			if (Rr > RMax) { continue; }
			FHitResult H;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearF1Grid), true);
			const FVector From(X * M2CM, Y * M2CM, 300.f * M2CM);
			const FVector To(X * M2CM, Y * M2CM, -300.f * M2CM);
			bool bHit = false;
			for (int32 k = 0; k < 8; ++k)
			{
				if (!W->LineTraceSingleByChannel(H, From, To, ECC_Visibility, Q)) { break; }
				AActor* A = H.GetActor();
				if (A && A->ActorHasTag(FName(TEXT("XG_DECK")))) { bHit = true; break; }
				if (!A) { break; }
				Q.AddIgnoredActor(A);
			}
			if (!bHit) { ++NMiss; continue; }
			++N;
			const float Z = H.ImpactPoint.Z / M2CM;
			const float Slope = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(H.ImpactNormal.Z, -1.f, 1.f)));
			ZMin = FMath::Min(ZMin, Z);
			ZMax = FMath::Max(ZMax, Z);
			if (Slope > 2.f) { ++NSlope2; }
			if (Slope > 5.f) { ++NSlope5; }
			const int32 B = FMath::Clamp(int32(Rr / 15.f), 0, 14);
			++Bands[B].N; Bands[B].Sum += Z;
			Bands[B].Min = FMath::Min(Bands[B].Min, Z); Bands[B].Max = FMath::Max(Bands[B].Max, Z);
			Pts.Add(FString::Printf(TEXT("%.0f,%.0f,%.2f,%.1f"), X, Y, Z, Slope));
			Zs.Add(Z); Sl.Add(Slope);
		}
	}
	// 走行面の集計: 最頻の高さ（5cm 刻み）に ±1cm で乗る点の数 + 走行面候補（傾き ≤ 5°・最頻 ±3m）の max−min。
	//   壁の天面・尖塔・外縁の下層は候補から外れる（= Ric の受入値「Z の max−min ≤ 1cm」は走行面について言う）。
	float Mode = 0.f; int32 NMode1cm = 0, NDeck = 0; float DMin = 1e9f, DMax = -1e9f;
	if (Zs.Num() > 0)
	{
		TMap<int32, int32> Hist;
		for (float Z : Zs) { ++Hist.FindOrAdd(FMath::RoundToInt(Z / 0.05f)); }
		int32 Best = 0, BestN = -1;
		for (const auto& KV : Hist) { if (KV.Value > BestN) { BestN = KV.Value; Best = KV.Key; } }
		Mode = Best * 0.05f;
		for (int32 i = 0; i < Zs.Num(); ++i)
		{
			if (FMath::Abs(Zs[i] - Mode) <= 0.01f) { ++NMode1cm; }
			if (Sl[i] <= 5.f && FMath::Abs(Zs[i] - Mode) <= 3.f)
			{
				++NDeck; DMin = FMath::Min(DMin, Zs[i]); DMax = FMath::Max(DMax, Zs[i]);
			}
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[F1-GRID] 走行面（実トレース・%.0fm 格子・r ≤ %.0fm・XG_DECK）: 標本 %d（外れ %d）"
	            " ｜ 全点 z min %.2f / max %.2f m ｜ 傾き >2° %d 点 / >5° %d 点"
	            " ｜ 最頻の高さ **%.2f m**（±1cm に %d 点 = %.0f%%）｜ 走行面候補（傾き ≤5°・最頻 ±3m）%d 点: 🔴 max−min = **%.3f m**（目標 ≤ 0.01）"),
	       Step, RMax, N, NMiss, ZMin, ZMax, NSlope2, NSlope5,
	       Mode, NMode1cm, N ? 100.f * NMode1cm / N : 0.f, NDeck, (NDeck > 0) ? DMax - DMin : 0.f);
	for (int32 b = 0; b < 15; ++b)
	{
		if (Bands[b].N == 0) { continue; }
		UE_LOG(LogTemp, Warning, TEXT("[F1-GRID] 帯 r %3d-%3d m: n %4d / 平均 %7.2f / min %7.2f / max %7.2f m"),
		       b * 15, b * 15 + 15, Bands[b].N, Bands[b].Sum / Bands[b].N, Bands[b].Min, Bands[b].Max);
	}
	for (int32 i = 0; i < Pts.Num(); i += 20)
	{
		FString L;
		for (int32 j = i; j < FMath::Min(i + 20, Pts.Num()); ++j) { L += Pts[j] + TEXT(" "); }
		UE_LOG(LogTemp, Log, TEXT("[F1-GRIDPT] %s"), *L);
	}
}

// ══════ 🔴 v198 §1: RELIC の出現・再出現・集計（docs/74 §2.1 / §4.1）══════
//   出現 = 正典 F-2 の走路上のスポット（SmtxSpots = 走路の幾何から作る = 盤面内）からランダムに 1 個。
//   取られたら xgear.RelicRespawnSec 後に別の場所（直前と同じスポットは避ける）。王の刻も続く（セッション中ずっと）。
//   🔴 出すのは試合中だけ（確認部屋 / INSPECT / 終了後は出さない）。F-1 は §2 の飾り、旧マップは対象外。
void AXGearF1GameMode::TickRelic(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickRelic");
	UWorld* W = GetWorld();
	if (!W || GXGearRelic == 0) { return; }
	if (IsSessionHeld() || IsSessionEnded()) { return; }
	if (!bRelicMapChecked)
	{
		bRelicMapChecked = true;
		FString Mn = W->GetMapName();
		Mn.RemoveFromStart(W->StreamingLevelsPrefix);
		bRelicMapOk = Mn.Contains(TEXT("XGear_F2"));
		if (!bRelicMapOk)
		{
			UE_LOG(LogTemp, Warning, TEXT("[RELIC] このマップ（%s）では出さない（正典 F-2 のみ / F-1 は尖塔の飾り）"), *Mn);
		}
	}
	if (!bRelicMapOk) { return; }
	const double Now = W->GetTimeSeconds();
	if (RelicRespawnAt < 0.0)
	{
		RelicRespawnAt = Now + GXGearRelicFirstSec;
		UE_LOG(LogTemp, Warning, TEXT("[RELIC] 試合中に出る: 最初は %.0fs 後 / 取られたら %.0fs 後に別の場所（xgear.Relic 1）"),
		       GXGearRelicFirstSec, GXGearRelicRespawnSec);
	}
	if (!RelicLive.IsValid() && Now >= RelicRespawnAt)
	{
		SpawnRelic(TEXT("試合"));
	}
	RelicSumT -= Dt;
	if (RelicSumT <= 0.f)
	{
		RelicSumT = 30.f;
		const int32 S3 = AXGearPawn::RelicStage3N;
		UE_LOG(LogTemp, Warning,
		       TEXT("[RELIC] 集計 t=%.0fs ｜ 出現 %d / 取得 %d（段 3 化 %d = %s）/ 盤面内 %d/%d ｜ 生存中 %s ｜ 次の出現まで %.0fs"),
		       Now, AXGearRelic::SpawnedTotal, AXGearRelic::TakenTotal, S3,
		       (S3 == AXGearRelic::TakenTotal) ? TEXT("1:1 ✅") : TEXT("🔴 不一致"),
		       AXGearRelic::TakenOnBoard, AXGearRelic::TakenTotal,
		       RelicLive.IsValid() ? TEXT("有") : TEXT("無"),
		       RelicLive.IsValid() ? 0.f : FMath::Max(0.0, RelicRespawnAt - Now));
	}
}

void AXGearF1GameMode::SpawnRelic(const TCHAR* Why)
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	const double Now = W->GetTimeSeconds();
	if (SmtxSpots.Num() == 0)
	{
		UE_LOG(LogTemp, Error, TEXT("[RELIC] 🔴 走路のスポットが無い（SmtxSpots 0）→ 5s 後に再試行"));
		RelicRespawnAt = Now + 5.0;
		return;
	}
	const int32 N = SmtxSpots.Num();
	int32 Idx = FMath::RandRange(0, N - 1);
	if (N > 1 && Idx == RelicLastSpot) { Idx = (Idx + 1) % N; }
	RelicLastSpot = Idx;
	const FVector Base = SmtxSpots[Idx];
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearRelicSpot), true);
	const FVector Up = Base + FVector(0, 0, 100.f * M2CM);
	const bool bHit = W->LineTraceSingleByChannel(H, Up, Up - FVector(0, 0, 300.f * M2CM), ECC_WorldStatic, Q);
	extern float GXGearRelicHoverM;
	const float GroundZ = bHit ? H.ImpactPoint.Z : Base.Z;
	const FVector Loc(Base.X, Base.Y, GroundZ + GXGearRelicHoverM * M2CM);
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearRelic* Rl = W->SpawnActor<AXGearRelic>(AXGearRelic::StaticClass(), Loc, FRotator::ZeroRotator, SP);
	if (!Rl)
	{
		UE_LOG(LogTemp, Error, TEXT("[RELIC] 🔴 SpawnActor 失敗"));
		RelicRespawnAt = Now + 5.0;
		return;
	}
	const FString Note = FString::Printf(TEXT("スポット %d/%d ｜ 盤面内=%s（真下 %s / 走行面 z=%.1f）"),
	                                     Idx + 1, N, bHit ? TEXT("✅") : TEXT("🔴 真下に走行面が無い"),
	                                     (bHit && H.GetActor()) ? *H.GetActor()->GetActorNameOrLabel() : TEXT("無し"),
	                                     GroundZ / M2CM);
	if (!Rl->Init(EXGearRelicMode::Pickup, ++RelicSpawnN, Why, *Note))
	{
		RelicRespawnAt = Now + 30.0;   // 資産不在（🔴 は Init が出した）
		return;
	}
	Rl->OnTaken.BindLambda([this, W]()
	{
		RelicLive.Reset();
		RelicRespawnAt = W->GetTimeSeconds() + GXGearRelicRespawnSec;
		UE_LOG(LogTemp, Warning, TEXT("[RELIC] 取られた → %.0fs 後に別の場所へ"), GXGearRelicRespawnSec);
	});
	RelicLive = Rl;
}

// 確認部屋 #13「RELIC を出す」= 自機の正面 12m に 1 個（触れると段 3 / 段 3 なら何も起きない）
void AXGearF1GameMode::PracticeSpawnRelic(AXGearPawn* Me)
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	const FVector Base = Me ? Me->GetActorLocation() : FVector::ZeroVector;
	const FVector Fwd = Me ? Me->GetActorForwardVector().GetSafeNormal2D() : FVector(1, 0, 0);
	const FVector At = Base + Fwd * 12.f * M2CM;
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearRelicPrac), true);
	const FVector Up = At + FVector(0, 0, 30.f * M2CM);
	const bool bHit = W->LineTraceSingleByChannel(H, Up, Up - FVector(0, 0, 100.f * M2CM), ECC_WorldStatic, Q);
	extern float GXGearRelicHoverM;
	const float GroundZ = bHit ? H.ImpactPoint.Z : Base.Z - 100.f;
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearRelic* Rl = W->SpawnActor<AXGearRelic>(AXGearRelic::StaticClass(),
		FVector(At.X, At.Y, GroundZ + GXGearRelicHoverM * M2CM), FRotator::ZeroRotator, SP);
	if (!Rl) { return; }
	++RelicPracCount;
	const FString Note = FString::Printf(TEXT("確認部屋 #13 ｜ 自機の正面 12m ｜ 盤面内=%s"), bHit ? TEXT("✅") : TEXT("🔴"));
	Rl->Init(EXGearRelicMode::Pickup, 900 + RelicPracCount, TEXT("確認部屋"), *Note);
	Rl->OnTaken.BindLambda([]() { UE_LOG(LogTemp, Warning, TEXT("[RELIC] 確認部屋: 取られた（再出現なし = ボタンでもう一度）")); });
}

// ══════ 🔴 v198 §2: F-1 の尖塔の頂上に飾りの RELIC（docs/75 §4.11 = DOMINATION の「タワー」の配置のみ）══════
//   位置は data/f1_landmarks.txt（tools/f1_landmarks.py が平坦化版 glb から census）。件数 = 行数（べた書きしない）。
//   🔴 各行で実トレース（頂上 +50m → 下）して頂上の高さと突き合わせる（登録簿が地形と食い違っていないか）。
void AXGearF1GameMode::PlaceF1Towers()
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	if (GXGearF1Towers == 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[F1-TOWER] xgear.F1Towers 0 = 置かない（陰性対照）"));
		return;
	}
	const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/f1_landmarks.txt");
	TArray<FString> Lines;
	if (!FFileHelper::LoadFileToStringArray(Lines, *Path))
	{
		UE_LOG(LogTemp, Error, TEXT("[F1-TOWER] 🔴 登録簿が無い: %s（tools/f1_landmarks.py → ready で配る）"), *Path);
		return;
	}
	extern int32 GXGearRelicDecorMotion;
	extern float GXGearRelicDecorGapM;
	// 🔴 v199 §3（docs/78 §4.5b・§4.18）: 置くのは**採用行だけ**（tools/f1_cc_layout.py の案）。残りの尖塔には何も置かない。
	//   配置 = 登録簿の配置X/Y/Z（鏡映ペアは対称軸に対して座標差 0・同じ高さ / 単独の塔は自分の頂上）。Z に RELIC の下端を合わせる（浮かせない）。
	//   旧形式（採用列なし）の行は 🔴 で止まる（黙って 57 基置く経路を残さない = docs/13 §12）。
	struct FPlaced { int32 Id; FString RoleStr; float X, Y, Z, ActorZ; };
	TArray<FPlaced> Placed;
	int32 NRows = 0, NAdopt = 0, NPlaced = 0, NMatch = 0, NOld = 0;
	const FCollisionObjectQueryParams TerrainQ(ECC_WorldStatic);
	for (const FString& L : Lines)
	{
		if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
		TArray<FString> F;
		L.ParseIntoArray(F, TEXT("|"), false);
		if (F.Num() < 6) { continue; }
		++NRows;
		if (F.Num() < 15) { ++NOld; continue; }
		if (FCString::Atoi(*F[10]) != 1) { continue; }
		++NAdopt;
		const int32 Id = FCString::Atoi(*F[0]);
		const FString RoleStr = F[11];
		const float ApexX = FCString::Atof(*F[2]), ApexY = FCString::Atof(*F[3]), Top = FCString::Atof(*F[4]);
		const float X = FCString::Atof(*F[12]), Y = FCString::Atof(*F[13]), Z = FCString::Atof(*F[14]);
		// 検算は尖塔の頂上の真上から（±3m = v198 と同じ許容。配置点の平均でなく登録簿の頂上で見る）
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearTower), true);
		const FVector From(ApexX * M2CM, ApexY * M2CM, (Top + 50.f) * M2CM);
		const bool bHit = W->LineTraceSingleByObjectType(H, From, From - FVector(0, 0, (Top + 60.f) * M2CM), TerrainQ, Q);
		const float HitZ = bHit ? H.ImpactPoint.Z / M2CM : -999.f;
		const bool bMatch = bHit && FMath::Abs(HitZ - Top) <= 3.f;
		if (bMatch) { ++NMatch; }
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		// 静止物なので向きは決定論（コアの方を向く = 鏡映ペアで対称）。乱数は使わない。
		const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(-Y, -X));
		AXGearRelic* Rl = W->SpawnActor<AXGearRelic>(AXGearRelic::StaticClass(),
			FVector(X * M2CM, Y * M2CM, Z * M2CM), FRotator(0.f, Yaw, 0.f), SP);
		if (!Rl) { continue; }
		const FString Note = FString::Printf(
			TEXT("尖塔 #%d %s **%s** ｜ 配置 (%.2f, %.2f, %.2f) ｜ 登録簿の頂上 %.1fm / 頂上の真上からのトレース %s%.1fm（Δ%.1f %s）"),
			Id, *F[1], *RoleStr, X, Y, Z, Top, bHit ? TEXT("") : TEXT("空振り "), HitZ, bHit ? HitZ - Top : 0.f,
			bMatch ? TEXT("✅") : TEXT("🔴 ±3m 外"));
		if (Rl->Init(EXGearRelicMode::Decor, Id, TEXT("CORE CONQUEST 尖塔"), *Note))
		{
			Rl->PlaceTipAt((Z + GXGearRelicDecorGapM) * M2CM);
			++NPlaced;
			Placed.Add({Id, RoleStr, X, Y, Z, float(Rl->GetActorLocation().Z / M2CM)});
			TowerRelics.Add(Rl);
		}
	}
	F1TowersPlaced = NPlaced;
	// 鏡映ペア（sub_L* ↔ sub_R* / base_A ↔ base_B）: Y と Z の差 = 0・X は対称軸の両側（中点 = 軸）。
	float MaxPairDY = 0.f, MaxPairDZ = 0.f, PairMidX = 0.f;
	int32 NPairs = 0;
	for (const FPlaced& A : Placed)
	{
		if (A.RoleStr.StartsWith(TEXT("sub_L")) || A.RoleStr == TEXT("base_A"))
		{
			const FString Want = (A.RoleStr == TEXT("base_A")) ? FString(TEXT("base_B")) : A.RoleStr.Replace(TEXT("sub_L"), TEXT("sub_R"));
			for (const FPlaced& B : Placed)
			{
				if (B.RoleStr == Want)
				{
					++NPairs;
					PairMidX = (A.X + B.X) * 0.5f;
					MaxPairDY = FMath::Max(MaxPairDY, FMath::Abs(A.Y - B.Y));
					MaxPairDZ = FMath::Max(MaxPairDZ, FMath::Abs(A.ActorZ - B.ActorZ));
				}
			}
		}
	}
	if (NOld > 0)
	{
		UE_LOG(LogTemp, Error, TEXT("[F1-TOWER] 🔴 登録簿が旧形式（配置列なし）の行 %d / %d → その行は置かない（tools/f1_landmarks.py を再実行）"), NOld, NRows);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[F1-TOWER] 配置 **%d 個** = 採用行 %d %s（登録簿 %d 行は全部残す）｜ 頂上の真上のトレースが登録簿と一致（±3m）**%d/%d**"
	            " ｜ 鏡映ペア %d 組: Y 差 **%.2fm**・Z 差 **%.2fm** %s（中点 X %.2f = 対称軸）｜ 動き設定=%s ｜ %s"),
	       NPlaced, NAdopt, (NPlaced == NAdopt) ? TEXT("✅") : TEXT("🔴 不一致（資産不在か）"), NRows,
	       NMatch, NAdopt, NPairs, MaxPairDY, MaxPairDZ, (MaxPairDY <= 0.005f && MaxPairDZ <= 0.005f) ? TEXT("✅") : TEXT("🔴"), PairMidX,
	       GXGearRelicDecorMotion ? TEXT("🔴 動く（xgear.RelicDecorMotion 1）") : TEXT("静止"), *Path);
	for (const FPlaced& Pd : Placed)
	{
		UE_LOG(LogTemp, Warning, TEXT("[F1-TOWER] 採用 #%d %-8s at(%.2f, %.2f) 下端 %.2fm ｜ アクタ Z %.2fm"),
		       Pd.Id, *Pd.RoleStr, Pd.X, Pd.Y, Pd.Z + GXGearRelicDecorGapM, Pd.ActorZ);
	}
}

void AXGearF1GameMode::TickTowerMotion()
{
	XGEAR_GT_SCOPE("F1GameMode.TickTowerMotion");
	if (bTowerMotionDone || TowerRelics.Num() == 0 || !GetWorld()) { return; }
	const float T = GetWorld()->GetTimeSeconds();
	if (TowerMotionT0 < 0.f)
	{
		TowerMotionT0 = T;
		TowerPose0.Reset();
		for (const TWeakObjectPtr<AXGearRelic>& R : TowerRelics)
		{
			TowerPose0.Add(R.IsValid() ? R->GetActorTransform() : FTransform::Identity);
		}
		return;
	}
	if (T - TowerMotionT0 < 5.f) { return; }
	bTowerMotionDone = true;
	float MaxD = 0.f, MaxYaw = 0.f;
	int32 NAlive = 0;
	for (int32 i = 0; i < TowerRelics.Num(); ++i)
	{
		const AXGearRelic* R = TowerRelics[i].Get();
		if (!R) { continue; }
		++NAlive;
		MaxD = FMath::Max(MaxD, FVector::Dist(R->GetActorLocation(), TowerPose0[i].GetLocation()) / M2CM);
		MaxYaw = FMath::Max(MaxYaw, FMath::Abs(FMath::FindDeltaAngleDegrees(TowerPose0[i].Rotator().Yaw, R->GetActorRotation().Yaw)));
	}
	const bool bStill = MaxD <= 0.001f && MaxYaw <= 0.01f;
	UE_LOG(LogTemp, Warning, TEXT("[F1-TOWER] 静止の実測（5s・%d 基・アクタの姿勢を外から比較）: 位置 Δ max **%.4fm** / yaw Δ max **%.2f°** ｜ %s"),
	       NAlive, MaxD, MaxYaw, bStill ? TEXT("✅ 動いていない") : TEXT("動いている（陰性対照 xgear.RelicDecorMotion 1 なら想定どおり）"));
}

void AXGearF1GameMode::LogF1TowerLOS()
{
	if (GXGearF1TowerLOS == 0 || !GetWorld()) { return; }
	UWorld* W = GetWorld();
	TArray<FString> Lines;
	if (!FFileHelper::LoadFileToStringArray(Lines, *(FPaths::ProjectContentDir() / TEXT("XGear/Data/f1_landmarks.txt"))))
	{
		UE_LOG(LogTemp, Error, TEXT("[F1-LOS] 🔴 登録簿が無い"));
		return;
	}
	// 🔴 docs/13 §15.5: 「出した」は画角の幾何で持つ。製品カメラ = pitch −1°・垂直画角 ±29.5° → 上端 +28.5°。
	//    床の標本 = 尖塔を中心に r 30〜130m の 6 環 × 36 方向 → 高さ 2m から RELIC の中心へ撃つ。
	//    見える = 遮られない かつ 仰角 ≤ +28.5°。画素 = 1.6m の RELIC の縦（1080p 換算）= 1529 / 距離。
	const FCollisionObjectQueryParams TerrainQ(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearLOS), true);
	const float MaxEl = FMath::Tan(FMath::DegreesToRadians(28.5f));
	FString Out = TEXT("# F-1 の尖塔の見通し（UE が書く・手で書かない）: id|床の標本数|遮られない|画角内で見える|見える点の画素 中央値|最大\n");
	const float Rings[6] = {30.f, 50.f, 70.f, 90.f, 110.f, 130.f};
	int32 NT = 0;
	for (const FString& L : Lines)
	{
		if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
		TArray<FString> F;
		L.ParseIntoArray(F, TEXT("|"), false);
		if (F.Num() < 6) { continue; }
		const int32 Id = FCString::Atoi(*F[0]);
		const float X = FCString::Atof(*F[2]), Y = FCString::Atof(*F[3]), Top = FCString::Atof(*F[4]);
		const FVector C(X * M2CM, Y * M2CM, (Top + 0.8f) * M2CM);
		int32 NFloor = 0, NClear = 0, NSeen = 0;
		TArray<float> Px;
		for (const float RingM : Rings)
		{
			for (int32 K = 0; K < 36; ++K)
			{
				const float A = FMath::DegreesToRadians(10.f * K);
				const float PX = X + RingM * FMath::Cos(A), PY = Y + RingM * FMath::Sin(A);
				const FVector Eye(PX * M2CM, PY * M2CM, 2.f * M2CM);
				FHitResult G;
				if (!W->LineTraceSingleByObjectType(G, Eye, Eye - FVector(0, 0, 300.f), TerrainQ, Q) || FMath::Abs(G.ImpactPoint.Z) > 50.f) { continue; }
				++NFloor;
				FHitResult B;
				const FVector Dir = (C - Eye).GetSafeNormal();
				const float Dist = FVector::Dist(C, Eye);
				if (W->LineTraceSingleByObjectType(B, Eye, C - Dir * 120.f, TerrainQ, Q)) { continue; }
				++NClear;
				const float Hz = FVector::Dist2D(C, Eye);
				if ((C.Z - Eye.Z) > MaxEl * Hz) { continue; }
				++NSeen;
				Px.Add(1529.f / (Dist / M2CM));
			}
		}
		Px.Sort();
		const float Med = Px.Num() ? Px[Px.Num() / 2] : 0.f;
		const float Mx = Px.Num() ? Px.Last() : 0.f;
		Out += FString::Printf(TEXT("%d|%d|%d|%d|%.1f|%.1f\n"), Id, NFloor, NClear, NSeen, Med, Mx);
		++NT;
	}
	const FString Path = FPaths::ProjectSavedDir() / TEXT("XGearAuto/f1_tower_los.txt");
	FFileHelper::SaveStringToFile(Out, *Path, FFileHelper::EEncodingOptions::ForceUTF8);
	UE_LOG(LogTemp, Warning, TEXT("[F1-LOS] 尖塔 %d 基の見通し census → %s"), NT, *Path);
}

void AXGearF1GameMode::TickTowerShot()
{
	XGEAR_GT_SCOPE("F1GameMode.TickTowerShot");
	if (GXGearF1TowerShot <= 0.f || bTowerShotDone || TowerRelics.Num() == 0 || !GetWorld()) { return; }
	const float T = GetWorld()->GetTimeSeconds();
	if (T < GXGearF1TowerShot) { return; }
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!PC || !P) { return; }
	const int32 NR = TowerRelics.Num();
	const int32 Idx = FMath::FloorToInt((T - GXGearF1TowerShot) / 3.f);
	if (Idx == TowerShotIdx) { return; }
	TowerShotIdx = Idx;
	if (Idx < NR)
	{
		AXGearRelic* R = TowerRelics[Idx].Get();
		if (!R) { return; }
		const FVector RL = R->GetActorLocation();
		FVector ToCore = (FVector(100.f, -400.f, RL.Z) - RL).GetSafeNormal2D();
		if (ToCore.IsNearlyZero()) { ToCore = FVector(1.f, 0.f, 0.f); }
		const FVector CamPos = RL + ToCore * GXGearF1TowerShotDistM * M2CM - FVector(0.f, 0.f, 4.f * M2CM);
		if (!TowerCam.IsValid())
		{
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			TowerCam = GetWorld()->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), CamPos, FRotator::ZeroRotator, SP);
		}
		if (TowerCam.IsValid())
		{
			TowerCam->SetActorLocation(CamPos);
			TowerCam->SetActorRotation((RL - CamPos).Rotation());
			if (UCameraComponent* CC = TowerCam->GetCameraComponent()) { CC->SetFieldOfView(25.f); CC->SetConstraintAspectRatio(false); }
			PC->SetViewTarget(TowerCam.Get());
		}
		UE_LOG(LogTemp, Warning, TEXT("[F1-TOWER] 撮影 %d/%d: RELIC #%d at(%.1f,%.1f,%.1f) ｜ 望遠 FOV 25・%.0fm 手前（t=%.1fs）"),
		       Idx + 1, NR, R->RelicId, RL.X / M2CM, RL.Y / M2CM, RL.Z / M2CM, GXGearF1TowerShotDistM, T);
		return;
	}
	if (Idx - NR < 2)
	{
		// 製品カメラ: 自機を置いて視点を戻す（pitch −1° のまま = Ric が見る構図）
		PC->SetViewTarget(P);
		const bool bBase = (Idx == NR);
		const FVector At = bBase ? FVector(-139.f * M2CM, 4.f * M2CM, 132.f) : FVector(-30.f * M2CM, -30.f * M2CM, 132.f);
		const float Yaw = bBase ? 0.f : 35.f;
		P->SetActorRotation(FRotator(0.f, Yaw, 0.f));
		P->DebugHoldAt(At, 4.f);
		UE_LOG(LogTemp, Warning, TEXT("[F1-TOWER] 撮影（製品カメラ）%s: 自機 at(%.0f,%.0f) yaw %.0f°（t=%.1fs）"),
		       bBase ? TEXT("拠点 A") : TEXT("内環の内側"), At.X / M2CM, At.Y / M2CM, Yaw, T);
		return;
	}
	bTowerShotDone = true;
}

void AXGearF1GameMode::LogF1Routes()
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	// 🔴 v199 §3: 環の開口の実トレース census（tools/f1_cc_layout.py の glb 解析と独立な 2 本目 = 同じ量を 2 通りで測る）。
	//   ① 水平レイ z=0.6m（世界原点中心・2° 刻み）内→外 / 外→内。🔴 trimesh は片面 = 裏から撃つと素通りする。「走れる本数」ではない。
	//   ② 機体のカプセル（R_tip 0.78m・接地高）を対称軸の中心から押し通す = 走れる本数の静的な見積り（glb の断面と比べる）。
	float AxisX = 0.f, AxisY = 0.f;
	{
		TArray<FString> RL;
		if (FFileHelper::LoadFileToStringArray(RL, *(FPaths::ProjectContentDir() / TEXT("XGear/Data/f1_cc_routes.txt"))))
		{
			for (const FString& L : RL)
			{
				TArray<FString> F;
				L.ParseIntoArray(F, TEXT("|"), false);
				if (F.Num() == 3 && F[0] == TEXT("axis")) { AxisX = FCString::Atof(*F[1]); AxisY = FCString::Atof(*F[2]); }
			}
		}
	}
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearRoute), true);
	const FCollisionObjectQueryParams TerrainQ(ECC_WorldStatic);
	const float Zc = 0.6f * M2CM;
	auto Blocked = [&](const FVector& A, const FVector& B, float* OutDistM) -> bool
	{
		FHitResult H;
		const bool bHit = W->LineTraceSingleByChannel(H, A, B, ECC_WorldStatic, Q);
		if (OutDistM) { *OutDistM = bHit ? H.Distance / M2CM : -1.f; }
		return bHit;
	};
	struct FRing { const TCHAR* Name; float R0, R1; };
	const FRing Rings[2] = {{TEXT("内環"), 80.f, 108.f}, {TEXT("外環"), 150.f, 180.f}};
	FString RingText;
	for (const FRing& Rg : Rings)
	{
		int32 OpenOut = 0, OpenIn = 0;
		for (int32 Deg = 0; Deg < 360; Deg += 2)
		{
			const float T = FMath::DegreesToRadians(float(Deg));
			const FVector A(Rg.R0 * FMath::Cos(T) * M2CM, Rg.R0 * FMath::Sin(T) * M2CM, Zc);
			const FVector B(Rg.R1 * FMath::Cos(T) * M2CM, Rg.R1 * FMath::Sin(T) * M2CM, Zc);
			if (!Blocked(A, B, nullptr)) { ++OpenOut; }
			if (!Blocked(B, A, nullptr)) { ++OpenIn; }
		}
		RingText += FString::Printf(TEXT("%s r %.0f↔%.0f 素通り 内→外 **%d/180**・外→内 **%d/180** ｜ "), Rg.Name, Rg.R0, Rg.R1, OpenOut, OpenIn);
	}
	// ② カプセル（機体の実寸 SweepRadiusM = 1.17m・接地高）
	const float RCap = 1.17f * M2CM;
	const float ZCap = (0.15f + 1.17f) * M2CM;
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(RCap, RCap);
	FString CapText;
	for (const FRing& Rg : {FRing{TEXT("内環"), 76.f, 108.f}, FRing{TEXT("外環"), 148.f, 182.f}})
	{
		int32 NPass = 0;
		FString Runs;
		int32 RunStart = -1;
		for (int32 Deg = 0; Deg <= 360; Deg += 2)
		{
			bool bPass = false;
			if (Deg < 360)
			{
				const float T = FMath::DegreesToRadians(float(Deg));
				const FVector A((AxisX + Rg.R0 * FMath::Cos(T)) * M2CM, (AxisY + Rg.R0 * FMath::Sin(T)) * M2CM, ZCap);
				const FVector B((AxisX + Rg.R1 * FMath::Cos(T)) * M2CM, (AxisY + Rg.R1 * FMath::Sin(T)) * M2CM, ZCap);
				FHitResult H;
				bPass = !W->SweepSingleByObjectType(H, A, B, FQuat::Identity, TerrainQ, Shape, Q);
				if (bPass) { ++NPass; }
			}
			if (bPass && RunStart < 0) { RunStart = Deg; }
			if (!bPass && RunStart >= 0)
			{
				Runs += FString::Printf(TEXT("%d° "), (RunStart + Deg - 2) / 2);
				RunStart = -1;
			}
		}
		CapText += FString::Printf(TEXT("%s r %.0f→%.0f **%d/180**（開口の中心 %s）｜ "), Rg.Name, Rg.R0, Rg.R1, NPass, Runs.IsEmpty() ? TEXT("なし ") : *Runs);
	}
	FString SpokeText;
	for (int32 K = 0; K < 8; ++K)
	{
		const float Deg = 45.f * K;
		const float T = FMath::DegreesToRadians(Deg);
		const FVector C((AxisX + 125.f * FMath::Cos(T)) * M2CM, (AxisY + 125.f * FMath::Sin(T)) * M2CM, Zc);
		const FVector Perp(-FMath::Sin(T), FMath::Cos(T), 0.f);
		float D1 = -1.f, D2 = -1.f;
		const bool bA = Blocked(C - Perp * 25.f * M2CM, C + Perp * 25.f * M2CM, &D1);
		const bool bB = Blocked(C + Perp * 25.f * M2CM, C - Perp * 25.f * M2CM, &D2);
		if (bA && bB) { SpokeText += FString::Printf(TEXT("%.0f°:[%+.0f..%+.0f] "), Deg, -25.f + D1, 25.f - D2); }
		else { SpokeText += FString::Printf(TEXT("%.0f°:なし "), Deg); }
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[F1-ROUTE] 🔴 実トレース census: ① 水平レイ z=0.6m（世界原点中心・片面）%s② 機体のカプセル r1.17m（軸 (%.1f,%.1f) 中心・押し通す）%s③ スポーク（r=125・軸中心・垂直 ±25m の最初の面）: %s"),
	       *RingText, AxisX, AxisY, *CapText, *SpokeText);
	// ④ glb に無い当たり（配置物）を全部数えてファイルへ（tools/f1_cc_layout.py が障害に足す / 推測で足さない）
	{
		FString Out = TEXT("# F-1 の配置物で機体を止めるもの（UE が書く・手で書かない / F1_TERRAIN は glb 側）\n# ラベル|中心X|中心Y|中心Z|半径X|半径Y|半径Z [m]\n");
		TMap<FString, int32> ByKind;
		int32 NAll = 0;
		for (TActorIterator<AStaticMeshActor> It(W); It; ++It)
		{
			UStaticMeshComponent* C = It->GetStaticMeshComponent();
			if (!C || !C->IsCollisionEnabled() || C->GetCollisionResponseToChannel(ECC_Pawn) != ECR_Block) { continue; }
			const FString Lb = It->GetActorNameOrLabel();
			if (Lb == TEXT("F1_TERRAIN")) { continue; }
			FVector O, E;
			It->GetActorBounds(true, O, E);
			Out += FString::Printf(TEXT("%s|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f\n"), *Lb, O.X / M2CM, O.Y / M2CM, O.Z / M2CM, E.X / M2CM, E.Y / M2CM, E.Z / M2CM);
			FString Kind = Lb;
			int32 Us = INDEX_NONE;
			if (Lb.StartsWith(TEXT("F1_")) && Lb.Mid(3).FindChar(TEXT('_'), Us)) { Kind = Lb.Left(3 + Us); }
			ByKind.FindOrAdd(Kind) += 1;
			++NAll;
		}
		const FString CensusPath = FPaths::ProjectSavedDir() / TEXT("XGearAuto/f1_actor_census.txt");
		FFileHelper::SaveStringToFile(Out, *CensusPath, FFileHelper::EEncodingOptions::ForceUTF8);
		FString KindText;
		for (const TPair<FString, int32>& Kv : ByKind) { KindText += FString::Printf(TEXT("%s %d / "), *Kv.Key, Kv.Value); }
		UE_LOG(LogTemp, Warning, TEXT("[F1-ROUTE] 配置物の当たり（Pawn を止める StaticMeshActor・F1_TERRAIN を除く）%d 個: %s→ %s"), NAll, *KindText, *CensusPath);
	}
}

void AXGearF1GameMode::TickRouteWalk(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickRouteWalk");
	if (GXGearF1RouteWalk <= 0.f || RouteState == 9) { return; }
	UWorld* W = GetWorld();
	if (!W || !W->GetMapName().Contains(TEXT("XGear_F1")) || W->GetTimeSeconds() < GXGearF1RouteWalk) { return; }
	APlayerController* PC = W->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P || P->IsDying())
	{
		if (W->GetTimeSeconds() - RouteWaitLogT > 5.f)
		{
			RouteWaitLogT = W->GetTimeSeconds();
			UE_LOG(LogTemp, Warning, TEXT("[F1-WALK] ⚠ 自機が %s → 待つ（経路 %d）"), P ? TEXT("死亡中") : TEXT("無い"), RouteIdx + 1);
		}
		if (RouteState >= 2) { RouteState = 1; }   // 走行中に死んだら同じ経路を最初から
		return;
	}
	if (RouteState == 0)
	{
		TArray<FString> Lines;
		const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/f1_cc_routes.txt");
		if (!FFileHelper::LoadFileToStringArray(Lines, *Path))
		{
			UE_LOG(LogTemp, Error, TEXT("[F1-WALK] 🔴 経路ファイルが無い: %s（tools/f1_cc_layout.py → ready で配る）"), *Path);
			RouteState = 9;
			return;
		}
		for (const FString& L : Lines)
		{
			if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
			TArray<FString> F;
			L.ParseIntoArray(F, TEXT("|"), false);
			if (F.Num() != 3 || F[0] == TEXT("axis")) { continue; }
			FRouteWalk Rt;
			Rt.Name = F[0];
			Rt.bExpectPass = (F[1] == TEXT("pass"));
			Rt.bProbe = (F[1] == TEXT("probe"));   // 期待なし = 結果だけ出す（集計に数えない）
			TArray<FString> Pts;
			F[2].ParseIntoArray(Pts, TEXT(";"), true);
			for (const FString& Pt : Pts)
			{
				FString XS, YS;
				if (Pt.Split(TEXT(","), &XS, &YS)) { Rt.Pts.Add(FVector2D(FCString::Atof(*XS), FCString::Atof(*YS))); }
			}
			if (Rt.Pts.Num() >= 2) { RouteWalks.Add(Rt); }
		}
		UE_LOG(LogTemp, Warning, TEXT("[F1-WALK] 開始 t=%.0fs: 経路 %d 本（%s）を実機で走る（他の機体は止める・速さ %.1fm/s・機体半径 %.2fm）"),
		       W->GetTimeSeconds(), RouteWalks.Num(), *Path, GXGearF1RouteWalkMps > 0.f ? GXGearF1RouteWalkMps : P->VMaxEff(), P->SweepRadiusM());
		RouteIdx = 0;
		RouteState = 1;
	}
	// 他の機体は止める（経路の計器に混ざらない）
	for (TActorIterator<AXGearPawn> It(W); It; ++It)
	{
		if (*It != P && !It->IsDying())
		{
			It->RigHold(3.f);
			if (UXGearMovementComponent* OM = It->GetXGearMovement()) { OM->Velocity = FVector::ZeroVector; }
		}
	}
	if (RouteIdx >= RouteWalks.Num())
	{
		UE_LOG(LogTemp, Warning, TEXT("[F1-WALK] 集計: 走れるはずの経路 **%d/%d 完走** ｜ 止まるはずの経路（陰性対照）**%d/%d 止まった** ｜ %s"),
		       RouteOkPass, RouteNPass, RouteOkStop, RouteNStop,
		       (RouteOkPass == RouteNPass && RouteOkStop == RouteNStop) ? TEXT("✅ glb の断面と実機が一致") : TEXT("🔴 食い違いあり"));
		RouteState = 9;
		return;
	}
	const FRouteWalk& Rt = RouteWalks[RouteIdx];
	const float Speed = GXGearF1RouteWalkMps > 0.f ? GXGearF1RouteWalkMps : P->VMaxEff();
	if (RouteState == 1)
	{
		const float ZBody = (0.15f + P->SweepRadiusM()) * M2CM;
		P->DebugHoldAt(FVector(Rt.Pts[0].X * M2CM, Rt.Pts[0].Y * M2CM, ZBody), 5.f);
		const FVector2D D0 = (Rt.Pts[1] - Rt.Pts[0]).GetSafeNormal();
		P->SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(FMath::Atan2(D0.Y, D0.X)), 0.f));
		RouteT = 0.f; RouteWp = 1; RouteDist = 0.f; RouteSlowT = 0.f; RouteStillT = 0.f; RouteMaxZ = -1e9f; RouteMinZ = 1e9f;
		RouteLast = RouteStillAt = P->GetActorLocation();
		RouteWait = 0.3f;
		RouteState = 2;
		return;
	}
	if (RouteState == 2)
	{
		RouteWait -= Dt;
		if (RouteWait <= 0.f) { RouteState = 3; RouteLast = RouteStillAt = P->GetActorLocation(); }
		return;
	}
	P->RigHold(3.f);
	const FVector L = P->GetActorLocation();
	const float Moved = FVector::Dist2D(L, RouteLast) / M2CM;
	RouteDist += Moved;
	if (Dt > 0.f && Moved < 0.6f * Speed * Dt) { RouteSlowT += Dt; }
	if (Moved > Speed * FMath::Max(Dt, 0.001f) * 3.f + 1.f)
	{
		UE_LOG(LogTemp, Warning, TEXT("[F1-WALK] ⚠ 跳んだ %s: (%.1f,%.1f,%.1f) → (%.1f,%.1f,%.1f) = %.1fm / Dt %.3fs"),
		       *Rt.Name, RouteLast.X / M2CM, RouteLast.Y / M2CM, RouteLast.Z / M2CM, L.X / M2CM, L.Y / M2CM, L.Z / M2CM, Moved, Dt);
	}
	RouteLast = L;
	RouteMaxZ = FMath::Max(RouteMaxZ, L.Z / M2CM);
	RouteMinZ = FMath::Min(RouteMinZ, L.Z / M2CM);
	RouteT += Dt;
	RouteStillT += Dt;
	bool bStopped = false;
	if (RouteStillT >= 1.0f)
	{
		bStopped = FVector::Dist2D(L, RouteStillAt) / M2CM < 1.0f;
		RouteStillAt = L;
		RouteStillT = 0.f;
	}
	const FVector2D Tgt = Rt.Pts[RouteWp];
	const FVector2D Here(L.X / M2CM, L.Y / M2CM);
	if (FVector2D::Distance(Here, Tgt) < 1.5f)
	{
		++RouteWp;
		if (RouteWp >= Rt.Pts.Num())
		{
			const bool bOk = Rt.bExpectPass || Rt.bProbe;
			if (!Rt.bProbe) { if (Rt.bExpectPass) { ++RouteNPass; if (bOk) { ++RouteOkPass; } } else { ++RouteNStop; } }
			UE_LOG(LogTemp, Warning, TEXT("[F1-WALK] %-18s 期待 %s → %s 完走 **%.1fm / %.1fs**（実効 %.2fm/s）｜ 減速 %.1fs ｜ Z %.2f〜%.2fm"),
			       *Rt.Name, Rt.bProbe ? TEXT("なし") : (Rt.bExpectPass ? TEXT("pass") : TEXT("stop")), Rt.bProbe ? TEXT("⚪") : (bOk ? TEXT("✅") : TEXT("🔴 止まるはずが抜けた")),
			       RouteDist, RouteT, RouteDist / FMath::Max(0.01f, RouteT), RouteSlowT, RouteMinZ, RouteMaxZ);
			++RouteIdx;
			RouteState = 1;
			return;
		}
	}
	else if (bStopped || RouteT > 80.f)
	{
		const bool bOk = !Rt.bExpectPass || Rt.bProbe;
		if (!Rt.bProbe) { if (Rt.bExpectPass) { ++RouteNPass; } else { ++RouteNStop; if (bOk) { ++RouteOkStop; } } }
		UE_LOG(LogTemp, Warning, TEXT("[F1-WALK] %-18s 期待 %s → %s 止まった at(%.1f,%.1f) ｜ 走った %.1fm / %.1fs ｜ 経由点 %d/%d ｜ Z %.2f〜%.2fm"),
		       *Rt.Name, Rt.bProbe ? TEXT("なし") : (Rt.bExpectPass ? TEXT("pass") : TEXT("stop")), Rt.bProbe ? TEXT("⚪") : (bOk ? TEXT("✅") : TEXT("🔴 走れるはずが止まった")),
		       Here.X, Here.Y, RouteDist, RouteT, RouteWp, Rt.Pts.Num(), RouteMinZ, RouteMaxZ);
		++RouteIdx;
		RouteState = 1;
		return;
	}
	const FVector2D Dir2 = (Rt.Pts[RouteWp] - Here).GetSafeNormal();
	P->SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(FMath::Atan2(Dir2.Y, Dir2.X)), 0.f));
	if (UXGearMovementComponent* Mv = P->GetXGearMovement())
	{
		Mv->Velocity = FVector(Dir2.X, Dir2.Y, 0.f) * Speed * M2CM;
	}
}

void AXGearF1GameMode::TickKnockRig(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickKnockRig");
	if (GXGearKnockTest <= 0.f || KnockTrial >= KnockTrials) { return; }
	if (KnockTrial < 0)
	{
		if (SessionTime() < GXGearKnockTest) { return; }
		KnockTrial = 0; KnockPhase = 0; KnockTrialT = 0.f;
		for (int32 i = 0; i < KnockTrials; ++i)
		{
			KnockGiven[i] = KnockBase[i] = KnockWallAt[i] = KnockBelow1[i] = -1.f;
			for (float& V : KnockV[i]) { V = -1.f; }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[KNOCK-RIG] 開始 t=%.0fs: 同一条件（同じ場所・同じ向き・打撃 8m/s・敗者は段 1 / RPMn 0.5 / 静止・他の bot は止める）= 段1 / 段2 / 段3(生存) / 段3(RELIC) / 壁際 / 縁 / 自機が被弾 ×3"),
		       SessionTime());
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P || P->IsDying())
	{
		if (SessionTime() - KnockWaitLogT > 5.f)
		{
			KnockWaitLogT = SessionTime();
			UE_LOG(LogTemp, Warning, TEXT("[KNOCK-RIG] ⚠ 自機が %s → 待つ（試行 %d）"), P ? TEXT("死亡中") : TEXT("無い"), KnockTrial + 1);
		}
		return;
	}
	KnockTrialT += Dt;
	static const TCHAR* Names[KnockTrials] = {TEXT("段1"), TEXT("段2"), TEXT("段3(生存)"), TEXT("段3(RELIC)"), TEXT("段3 壁際"), TEXT("段3 縁"),
	                                          TEXT("自機が被弾 段1 背後"), TEXT("自機が被弾 段3 背後"), TEXT("自機が被弾 段3 側面")};
	const FCollisionObjectQueryParams TerrainQ(ECC_WorldStatic);
	// 🔴 配置は 3 段（フレームを分ける）: ① bot をよける ② 自機を置く ③ bot を置く。
	//    自機は前フレームの位置から掃引で接触を見るので、同じフレームで両方動かすと「置いた瞬間に衝突」になる（= 8m/s で当たっていない / v199 リグの実測）。
	if (KnockPhase == 0 && KnockSetupStep == 1)
	{
		AXGearPawn* Pl = bKnockHumanVic ? KnockVic.Get() : KnockHit.Get();
		if (!Pl) { KnockSetupStep = 0; return; }
		const FVector At = bKnockHumanVic ? KnockVicAt : KnockHitAt;
		Pl->DebugHoldAt(At, 9.f);
		Pl->SetActorRotation(FRotator(0.f, bKnockHumanVic ? KnockFaceYaw : KnockDir.Rotation().Yaw, 0.f));
		KnockSetupStep = 2;
		return;
	}
	if (KnockPhase == 0 && KnockSetupStep == 2)
	{
		AXGearPawn* Bt = bKnockHumanVic ? KnockHit.Get() : KnockVic.Get();
		AXGearPawn* Hit0 = KnockHit.Get();
		AXGearPawn* Vic0 = KnockVic.Get();
		if (!Bt || !Hit0 || !Vic0) { KnockSetupStep = 0; return; }
		const FVector At = bKnockHumanVic ? KnockHitAt : KnockVicAt;
		Bt->DebugHoldAt(At, 9.f);
		Bt->SetActorRotation(FRotator(0.f, bKnockHumanVic ? KnockDir.Rotation().Yaw : KnockFaceYaw, 0.f));
		Hit0->RPMn = 1.0f;
		Vic0->RPMn = 0.5f;
		// 接触時の自動 Burst（自機のみ・Energy があるときだけ）の条件を揃える
		Hit0->Energy = XGearTuning::EnergyMax;
		Vic0->Energy = XGearTuning::EnergyMax;
		KnockStartT = GetWorld()->GetTimeSeconds();
		KnockFell0 = GXGearNaNResetCount;
		KnockSetupStep = 0;
		KnockPhase = 1; KnockTrialT = 0.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KNOCK-RIG] 試行 %d %s: 打撃 %s 段 %d → 敗者 %s 段 %d（%s）｜ 敗者の場所 (%.0f,%.0f)・向き (%.2f,%.2f)・距離 %.2fm"),
		       KnockTrial + 1, Names[KnockTrial], *Hit0->GetName(), Hit0->EvoStage, *Vic0->GetName(), Vic0->EvoStage,
		       Vic0->bHandlingV2 ? TEXT("V2 = 人間の経路") : TEXT("legacy = bot の経路"),
		       KnockVicAt.X / M2CM, KnockVicAt.Y / M2CM, KnockDir.X, KnockDir.Y, FVector::Dist2D(KnockHitAt, KnockVicAt) / M2CM);
		return;
	}
	if (KnockPhase == 0)
	{
		AXGearPawn* B = (KnockBot.IsValid() && !KnockBot->IsDying()) ? KnockBot.Get() : nullptr;
		float BestD = 1e18f;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It && !B; ++It)
		{
			if (*It == P || It->IsDying() || It->IsPlayerControlled()) { continue; }
			const float D = FVector::Dist2D(It->GetActorLocation(), P->GetActorLocation());
			if (D < BestD) { BestD = D; B = *It; }
		}
		if (!B) { return; }   // bot が復帰するまで待つ
		KnockBot = B;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			if (*It != P && *It != B && !It->IsDying())
			{
				It->RigHold(20.f);
				if (UXGearMovementComponent* OM = It->GetXGearMovement()) { OM->Velocity = FVector::ZeroVector; }
			}
		}
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearKnockRig), true);
		auto GroundZ = [&](const FVector& At, float& OutZ) -> bool
		{
			FHitResult G;
			if (!GetWorld()->LineTraceSingleByObjectType(G, At + FVector(0, 0, 150.f), At - FVector(0, 0, 800.f), TerrainQ, Q)) { return false; }
			OutZ = G.ImpactPoint.Z;
			return true;
		};
		auto WallDist = [&](const FVector& At, const FVector& D, float MaxM, FVector* OutHit) -> float
		{
			FHitResult H;
			if (!GetWorld()->LineTraceSingleByObjectType(H, At, At + D * MaxM * M2CM, TerrainQ, Q)) { return -1.f; }
			if (OutHit) { *OutHit = H.ImpactPoint; }
			return H.Distance / M2CM;
		};
		// 共通の場所 = 走路スポットのうち、飛ぶ先 40m と後ろ 8m が空いている所（最初に 1 回決めて全試行で使う）
		if (!bKnockSpotReady)
		{
			float Best = -1.f;
			for (const FVector& S0 : SmtxSpots)
			{
				float Gz = 0.f;
				if (!GroundZ(S0, Gz)) { continue; }
				const FVector At(S0.X, S0.Y, Gz + 40.f);
				for (int32 K = 0; K < 16; ++K)
				{
					const float T = FMath::DegreesToRadians(22.5f * K);
					const FVector D(FMath::Cos(T), FMath::Sin(T), 0.f);
					if (WallDist(At, -D, 8.f, nullptr) >= 0.f) { continue; }
					const float Fr = WallDist(At, D, 40.f, nullptr);
					const float Free = (Fr < 0.f) ? 40.f : Fr;
					if (Free > Best) { Best = Free; KnockSpot = S0; KnockSpot.Z = Gz; KnockSpotDir = D; }
				}
			}
			bKnockSpotReady = Best > 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[KNOCK-RIG] 共通の場所: 走路スポット %d 本 → (%.0f, %.0f) 向き (%.2f,%.2f) ｜ 飛ぶ先の壁 %s"),
			       SmtxSpots.Num(), KnockSpot.X / M2CM, KnockSpot.Y / M2CM, KnockSpotDir.X, KnockSpotDir.Y,
			       (Best >= 40.f) ? TEXT("40m 以内に無し") : *FString::Printf(TEXT("%.1fm"), Best));
			if (!bKnockSpotReady) { KnockTrial = KnockTrials; return; }
		}
		const bool bHuman = KnockTrial >= 6;
		FVector VPos = KnockSpot;
		FVector Dir = KnockSpotDir;
		if (KnockTrial == 4)
		{
			// 壁際: スポットから 16 方向に 60m 撃ち、最寄りの垂直面の 3m 手前に敗者を置き、壁の方へ飛ばす
			float BestW = 1e9f;
			FVector BestHit = FVector::ZeroVector, BestDir = Dir, BestS = KnockSpot;
			for (const FVector& S0 : SmtxSpots)
			{
				float Gz = 0.f;
				if (!GroundZ(S0, Gz)) { continue; }
				const FVector At(S0.X, S0.Y, Gz + 40.f);
				for (int32 K = 0; K < 16; ++K)
				{
					const float T = FMath::DegreesToRadians(22.5f * K);
					const FVector D(FMath::Cos(T), FMath::Sin(T), 0.f);
					FVector Hit;
					const float Dw = WallDist(At, D, 60.f, &Hit);
					if (Dw >= 12.f && Dw < BestW) { BestW = Dw; BestHit = Hit; BestDir = D; BestS = S0; }
				}
			}
			if (BestW < 1e8f)
			{
				float Gz = 0.f;
				const FVector Pre = FVector(BestHit.X, BestHit.Y, BestS.Z) - BestDir * 3.f * M2CM;
				if (GroundZ(Pre, Gz))
				{
					VPos = FVector(Pre.X, Pre.Y, Gz);
					Dir = BestDir;
					KnockWallAt[4] = 3.f;
				}
			}
			if (KnockWallAt[4] < 0.f)
			{
				UE_LOG(LogTemp, Warning, TEXT("[KNOCK-RIG] 🔴 試行 5: 60m 以内に壁が無い = 壁際は未証明のまま"));
				KnockPhase = 3; KnockTrialT = 0.f;
				return;
			}
		}
		else if (KnockTrial == 5)
		{
			// 縁: 盤面全域（25m 格子の走行面）から 16 方向へ 2m ずつ歩き、壁に当たる前に走行面が切れる所の 3m 手前
			//   🔴 スポットだけだと「見つからない」は標本の狭さと区別できない（v199 初版）。全域で数える。
			float BestE = 1e9f;
			FVector BestDir = Dir, BestPre = KnockSpot;
			int32 NStart = 0, NRay = 0, NEdge = 0, NWalled = 0;
			for (float GX = -300.f; GX <= 300.f; GX += 25.f)
			{
				for (float GY = -300.f; GY <= 300.f; GY += 25.f)
				{
					const FVector S0(GX * M2CM, GY * M2CM, KnockSpot.Z);
					float Gz0 = 0.f;
					if (!GroundZ(S0, Gz0)) { continue; }
					++NStart;
					for (int32 K = 0; K < 16; ++K)
					{
						const float T = FMath::DegreesToRadians(22.5f * K);
						const FVector D(FMath::Cos(T), FMath::Sin(T), 0.f);
						FVector Prev(S0.X, S0.Y, Gz0);
						++NRay;
						for (float M = 2.f; M <= 60.f; M += 2.f)
						{
							if (WallDist(Prev + FVector(0, 0, 40.f), D, 2.f, nullptr) >= 0.f) { ++NWalled; break; }   // 壁 = この方向に縁は無い
							const FVector Here(S0.X + D.X * M * M2CM, S0.Y + D.Y * M * M2CM, Prev.Z);
							float Gz = 0.f;
							if (!GroundZ(Here, Gz))
							{
								++NEdge;
								if (M >= 6.f && M < BestE) { BestE = M; BestDir = D; BestPre = FVector(S0.X, S0.Y, Gz0) + D * (M - 3.f) * M2CM; }
								break;
							}
							Prev = FVector(Here.X, Here.Y, Gz);
						}
					}
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[KNOCK-RIG] 縁の census（盤面全域・25m 格子 × 16 方向・60m まで）: 走行面の起点 %d / レイ %d ｜ 壁に当たった %d ｜ 壁より先に走行面が切れた **%d**"), NStart, NRay, NWalled, NEdge);
			if (BestE < 1e8f)
			{
				float Gz = 0.f;
				if (GroundZ(BestPre, Gz)) { VPos = FVector(BestPre.X, BestPre.Y, Gz); Dir = BestDir; KnockWallAt[5] = 3.f; }
			}
			if (KnockWallAt[5] < 0.f)
			{
				UE_LOG(LogTemp, Warning, TEXT("[KNOCK-RIG] ⚪ 試行 6: 壁の無い縁が盤面に見つからない = 段 3 でも飛び出す先が無い（縁の上限はこの盤面では発動しない）"));
				KnockPhase = 3; KnockTrialT = 0.f;
				return;
			}
		}
		AXGearPawn* Hit = bHuman ? B : P;
		AXGearPawn* Vic = bHuman ? P : B;
		// 打撃側の段（段が真実源。RELIC は GrantRelic の入口、生存は SetEvoStage の入口）
		switch (KnockTrial)
		{
		case 0: case 6: Hit->SetEvoStage(1, TEXT("KnockRig")); break;
		case 1: Hit->SetEvoStage(2, TEXT("KnockRig")); break;
		case 2: Hit->SetEvoStage(3, TEXT("KnockRig 生存経路")); break;
		case 3: Hit->SetEvoStage(1, TEXT("KnockRig 戻す")); Hit->GrantRelic(TEXT("KnockRig RELIC 経路")); break;
		default: Hit->SetEvoStage(3, TEXT("KnockRig")); break;
		}
		Vic->SetEvoStage(1, TEXT("KnockRig 敗者"));
		KnockFaceYaw = Dir.Rotation().Yaw + ((KnockTrial == 8) ? 90.f : 0.f);   // 8 = 自機の真横から当てる
		const float VicZ = VPos.Z + (0.15f + Vic->SweepRadiusM()) * M2CM;
		const float HitZ = VPos.Z + (0.15f + Hit->SweepRadiusM()) * M2CM;
		const float D0 = Hit->SweepRadiusM() + Vic->SweepRadiusM() + 0.15f + 1.2f;
		KnockVicAt = FVector(VPos.X, VPos.Y, VicZ);
		KnockHitAt = FVector(VPos.X, VPos.Y, HitZ) - Dir * D0 * M2CM;
		KnockHit = Hit; KnockVic = Vic; KnockDir = Dir;
		bKnockHumanVic = bHuman;
		// ① bot をよける（横へ 40m・空中。自機が通っても掃引に掛からない）
		const FVector Side(-Dir.Y, Dir.X, 0.f);
		B->DebugHoldAt(FVector(VPos.X, VPos.Y, VPos.Z + 3000.f) + Side * 40.f * M2CM, 9.f);
		KnockSetupStep = 1;
		return;
	}
	AXGearPawn* Hit = KnockHit.Get();
	AXGearPawn* Vic = KnockVic.Get();
	if (KnockPhase <= 2 && (!Hit || !Vic || Vic->IsDying() || Hit->IsDying()))
	{
		UE_LOG(LogTemp, Warning, TEXT("[KNOCK-RIG] 🔴 試行 %d: 役を失った → この試行は欠測・次へ"), KnockTrial + 1);
		KnockPhase = 3; KnockTrialT = 0.f;
		return;
	}
	if (KnockPhase == 1)
	{
		// 🔴 先に「衝突が起きたか」を見る（起きた後に敗者の速度を消さない）
		if (Vic->LastKnockAt > KnockStartT)
		{
			const int32 Ti = KnockTrial;
			KnockGiven[Ti] = Vic->LastKnockGivenMps;
			KnockBase[Ti] = Vic->LastKnockBaseMps;
			KnockStage[Ti] = Vic->LastKnockWinnerStage;
			KnockGuard[Ti] = Vic->LastKnockGuard;
			KnockDone[Ti] = 1;
			KnockPos0 = Vic->GetActorLocation();
			KnockV[Ti][0] = Vic->GetVelocity().Size2D() / M2CM;
			KnockSample = 1;
			if (UXGearMovementComponent* Mv = Hit->GetXGearMovement()) { Mv->Velocity = FVector::ZeroVector; }
			Hit->RigHold(4.f);
			KnockPhase = 2; KnockTrialT = 0.f;
			return;
		}
		// 同一条件: 接触まで 打撃 8m/s・敗者は静止と向きを保つ（位置は触らない）
		if (UXGearMovementComponent* Mv = Hit->GetXGearMovement()) { Mv->Velocity = KnockDir * 8.f * M2CM; }
		Hit->RPMn = 1.0f;
		Vic->RPMn = 0.5f;
		if (UXGearMovementComponent* Mv = Vic->GetXGearMovement()) { Mv->Velocity = FVector::ZeroVector; }
		Vic->SetActorRotation(FRotator(0.f, KnockFaceYaw, 0.f));
		Hit->SetActorRotation(FRotator(0.f, KnockDir.Rotation().Yaw, 0.f));
		if (KnockTrialT > 3.5f)
		{
			UE_LOG(LogTemp, Warning, TEXT("[KNOCK-RIG] 🔴 試行 %d: 3.5s 以内に敗者へ付与されなかった（距離 %.2fm・打撃 |v| %.2f）"),
			       KnockTrial + 1, FVector::Dist2D(Hit->GetActorLocation(), Vic->GetActorLocation()) / M2CM, Hit->GetVelocity().Size2D() / M2CM);
			KnockPhase = 3; KnockTrialT = 0.f;
		}
		return;
	}
	if (KnockPhase == 2)
	{
		const int32 Ti = KnockTrial;
		const float VNow = Vic->GetVelocity().Size2D() / M2CM;
		if (KnockBelow1[Ti] < 0.f && VNow < 1.f) { KnockBelow1[Ti] = KnockTrialT; }
		static const float SampleAt[5] = {0.f, 0.5f, 1.f, 2.f, 3.f};
		if (KnockSample < 5 && KnockTrialT >= SampleAt[KnockSample]) { KnockV[Ti][KnockSample++] = VNow; }
		if (KnockTrialT >= 3.f)
		{
			const FVector VL = Vic->GetActorLocation();
			FHitResult H;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearKnockRig), true, Vic);
			const bool bGround = GetWorld()->LineTraceSingleByObjectType(H, VL + FVector(0, 0, 100.f), VL - FVector(0, 0, 600.f), TerrainQ, Q);
			KnockDisp[Ti] = FVector::Dist2D(VL, KnockPos0) / M2CM;
			KnockBoard[Ti] = (bGround && GXGearNaNResetCount == KnockFell0) ? 1 : 0;
			UE_LOG(LogTemp, Warning,
			       TEXT("[KNOCK-RIG] 試行 %d %s: 勝者の段 %d ×%.2f ｜ 基準 %.2f → 付与 **%.2f m/s** ｜ |v| 直後 %.2f / 0.5s %.2f / 1s %.2f / 2s %.2f / 3s %.2f ｜ |v|<1 まで %s ｜ 3s 変位 **%.2fm** ｜ 走行面 %s ｜ 上乗せ %s"),
			       Ti + 1, Names[Ti], KnockStage[Ti], AXGearPawn::EvoKnockMul(KnockStage[Ti]), KnockBase[Ti], KnockGiven[Ti],
			       KnockV[Ti][0], KnockV[Ti][1], KnockV[Ti][2], KnockV[Ti][3], KnockV[Ti][4],
			       KnockBelow1[Ti] >= 0.f ? *FString::Printf(TEXT("%.2fs"), KnockBelow1[Ti]) : TEXT("🔴 3s でも届かず"),
			       KnockDisp[Ti], KnockBoard[Ti] ? TEXT("✅ あり") : TEXT("🔴 なし（盤外）"),
			       KnockGuard[Ti] == 0 ? TEXT("あり") : (KnockGuard[Ti] == 1 ? TEXT("なし（壁）") : TEXT("なし（縁）")));
			KnockPhase = 3; KnockTrialT = 0.f;
		}
		return;
	}
	// 次の試行へ（ClashPairCooldown 1.8s は観測 3s の間に過ぎている）
	if (KnockTrialT < 0.5f) { return; }
	++KnockTrial; KnockPhase = 0; KnockTrialT = 0.f;
	if (KnockTrial >= KnockTrials)
	{
		const bool bMono = KnockGiven[0] > 0.f && KnockGiven[1] > KnockGiven[0] + 0.01f && KnockGiven[2] > KnockGiven[1] + 0.01f;
		// 🔴 段 3 の同一性は**倍率**（付与 ÷ 基準 = 段が持つ値）で比べる。基準（PWin）は接触時の RPMn で ±1% 揺れる = 段の値ではない
		const float Mul3 = (KnockBase[2] > 0.f) ? KnockGiven[2] / KnockBase[2] : -1.f;
		const float Mul3R = (KnockBase[3] > 0.f) ? KnockGiven[3] / KnockBase[3] : -1.f;
		const bool bSame3 = Mul3 > 0.f && Mul3R > 0.f && FMath::IsNearlyEqual(Mul3, Mul3R, 0.005f);
		const bool bBaseSame = KnockBase[0] > 0.f && FMath::IsNearlyEqual(KnockBase[0], KnockBase[1], 0.06f)
		                       && FMath::IsNearlyEqual(KnockBase[1], KnockBase[2], 0.06f) && FMath::IsNearlyEqual(KnockBase[2], KnockBase[3], 0.06f);
		int32 NBoard = 0, NDone = 0;
		for (int32 i = 0; i < KnockTrials; ++i) { NBoard += KnockBoard[i]; NDone += KnockDone[i]; }
		UE_LOG(LogTemp, Warning,
		       TEXT("[KNOCK-RIG] 集計: 付与 段1 **%.2f** / 段2 **%.2f** / 段3(生存) **%.2f** / 段3(RELIC) **%.2f** m/s ｜ 同一条件（基準 %.2f/%.2f/%.2f/%.2f）%s ｜ 単調 %s ｜ 段3 生存=RELIC %s（倍率 ×%.3f / ×%.3f）"
		            " ｜ 3s 変位 %.2f/%.2f/%.2f/%.2f m"),
		       KnockGiven[0], KnockGiven[1], KnockGiven[2], KnockGiven[3], KnockBase[0], KnockBase[1], KnockBase[2], KnockBase[3],
		       bBaseSame ? TEXT("✅") : TEXT("🔴 基準が揃わない"), bMono ? TEXT("✅") : TEXT("❌"), bSame3 ? TEXT("✅") : TEXT("🔴"), Mul3, Mul3R,
		       KnockDisp[0], KnockDisp[1], KnockDisp[2], KnockDisp[3]);
		UE_LOG(LogTemp, Warning,
		       TEXT("[KNOCK-RIG] 安全: 壁際 付与 %.2f / 基準 %.2f %s ｜ 縁 付与 %.2f / 基準 %.2f %s ｜ 走行面 %d/%d ｜ 自機が被弾: 段1 背後 |v|<1 まで %.2fs・3s 変位 %.2fm ｜ 段3 背後 %.2fs・%.2fm ｜ 段3 側面 %.2fs・%.2fm"),
		       KnockGiven[4], KnockBase[4],
		       KnockGiven[4] < 0.f ? TEXT("⚪ 未測定") : ((KnockGuard[4] == 1 && KnockGiven[4] <= KnockBase[4] + 0.01f) ? TEXT("✅ 上乗せなし") : TEXT("🔴")),
		       KnockGiven[5], KnockBase[5],
		       KnockGiven[5] < 0.f ? TEXT("⚪ 縁なし（標本）") : ((KnockGuard[5] == 2 && KnockGiven[5] <= KnockBase[5] + 0.01f) ? TEXT("✅ 上乗せなし") : TEXT("🔴")),
		       NBoard, NDone, KnockBelow1[6], KnockDisp[6], KnockBelow1[7], KnockDisp[7], KnockBelow1[8], KnockDisp[8]);
	}
}

void AXGearF1GameMode::TickBoostRig(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickBoostRig");
	if (GXGearBoostTest <= 0.f || BoostTrial >= 4) { return; }
	if (BoostTrial < 0)
	{
		if (SessionTime() < GXGearBoostTest) { return; }
		BoostTrial = 0; BoostT0 = -1.f; BoostWaitT = 0.f;
		UE_LOG(LogTemp, Warning, TEXT("[EVO-BOOST-RIG] 開始 t=%.0fs: Shift ブーストを満タンから枯渇まで計時（段1 / 段2 / 段3 = 自機・V2 経路 / 段3 = bot・legacy 経路）"), SessionTime());
	}
	static const TCHAR* Names[4] = {TEXT("自機 段1"), TEXT("自機 段2"), TEXT("自機 段3"), TEXT("bot 段3")};
	if (BoostT0 < 0.f)
	{
		BoostWaitT += Dt;
		if (BoostWaitT < 1.0f) { return; }
		APlayerController* PC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
		AXGearPawn* X = P;
		if (BoostTrial == 3)
		{
			X = nullptr;
			float BestD = 1e18f;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It && P; ++It)
			{
				if (*It == P || It->IsDying() || It->IsPlayerControlled()) { continue; }
				const float D = FVector::Dist2D(It->GetActorLocation(), P->GetActorLocation());
				if (D < BestD) { BestD = D; X = *It; }
			}
		}
		if (!X || X->IsDying())
		{
			// 対象が死んでいる/居ない間は**待つ**（執行された直後に始めると中断になる = v199 初版）
			BoostWaitT = 0.5f;
			return;
		}
		const int32 Stage = (BoostTrial >= 2) ? 3 : BoostTrial + 1;
		X->DebugHoldAt(X->GetActorLocation(), 45.f);
		X->SetEvoStage(Stage, TEXT("BoostRig"));
		X->Energy = XGearTuning::EnergyMax;
		X->BoostRigT = 60.f;
		BoostPawn = X;
		BoostT0 = GetWorld()->GetTimeSeconds();
		UE_LOG(LogTemp, Warning, TEXT("[EVO-BOOST-RIG] 試行 %d %s: %s 段 %d ｜ Energy %.0f → 充填開始（設計 %.2fs = EnergyMax / %.2f/s）"),
		       BoostTrial + 1, Names[BoostTrial], *X->GetName(), X->EvoStage, X->Energy, AXGearPawn::EvoBoostSec(X->EvoStage), X->BoostDrainPerSec());
		return;
	}
	AXGearPawn* X = BoostPawn.Get();
	const float El = GetWorld()->GetTimeSeconds() - BoostT0;
	if (!X || X->IsDying())
	{
		UE_LOG(LogTemp, Warning, TEXT("[EVO-BOOST-RIG] 🔴 試行 %d: 計時中に対象を失った（執行か）→ 同じ段をやり直す"), BoostTrial + 1);
		BoostT0 = -1.f; BoostWaitT = 0.f;
		return;
	}
	if (X->Energy <= 0.f || El > 40.f)
	{
		X->BoostRigT = 0.f;
		const float Want = AXGearPawn::EvoBoostSec(X->EvoStage);
		BoostDur[BoostTrial] = (X->Energy <= 0.f) ? El : -1.f;
		UE_LOG(LogTemp, Warning, TEXT("[EVO-BOOST-RIG] 試行 %d %s: 満タン→枯渇 **%s**（設計 %.2fs・差 %s）｜ 段 %d ｜ %s"),
		       BoostTrial + 1, Names[BoostTrial],
		       (X->Energy <= 0.f) ? *FString::Printf(TEXT("%.2fs"), El) : TEXT("🔴 40s で枯渇せず"),
		       Want, (X->Energy <= 0.f) ? *FString::Printf(TEXT("%+.2fs"), El - Want) : TEXT("—"),
		       X->EvoStage, X->bHandlingV2 ? TEXT("V2 経路") : TEXT("legacy 経路"));
		++BoostTrial;
		BoostT0 = -1.f; BoostWaitT = 0.f;
		if (BoostTrial >= 4)
		{
			const bool bMono = BoostDur[0] > 0.f && BoostDur[1] > BoostDur[0] + 0.1f && BoostDur[2] > BoostDur[1] + 0.1f;
			float MaxDiff = 0.f;
			for (int32 i = 0; i < 4; ++i)
			{
				if (BoostDur[i] > 0.f) { MaxDiff = FMath::Max(MaxDiff, FMath::Abs(BoostDur[i] - AXGearPawn::EvoBoostSec(i >= 2 ? 3 : i + 1))); }
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVO-BOOST-RIG] 集計: 段1 **%.2fs** / 段2 **%.2fs** / 段3 **%.2fs**（自機）/ 段3 bot **%.2fs** ｜ 単調 %s ｜ 設計との差 max %.2fs ｜ bot=自機 %s"),
			       BoostDur[0], BoostDur[1], BoostDur[2], BoostDur[3], bMono ? TEXT("✅") : TEXT("❌"), MaxDiff,
			       (BoostDur[2] > 0.f && BoostDur[3] > 0.f && FMath::Abs(BoostDur[2] - BoostDur[3]) <= 0.3f) ? TEXT("✅") : TEXT("🔴"));
		}
	}
}

void AXGearF1GameMode::V43Census(int32 OutAlive[4], int32& OutTotal) const
{
	OutAlive[0] = OutAlive[1] = OutAlive[2] = OutAlive[3] = 0;
	OutTotal = 0;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		const float Span = MobSpanM(It->ModelKey);
		if (Span > 10.f) { continue; }   // APEX（ボス）は生態の外
		++OutTotal;
		if (It->MobState != EMobState::Dead)
		{
			++OutAlive[V43ClassOfSpan(Span)];
		}
	}
}

FString AXGearF1GameMode::V43PickSpecies(int32 Cls)
{
	switch (Cls)
	{
	case 0: return TEXT("MON_CRYSTAL_SPIDER");    // S 1.35m
	case 1: return TEXT("MON_SHARD_GOLEM");       // M 1.80m
	case 2:                                        // L 2.60/2.60/3.00m（ローテーションで見た目が偏らない）
	{
		static const TCHAR* LPool[3] = {TEXT("MON_SHIELD_CRAB"), TEXT("MON_PRISM_SENTRY"),
		                                TEXT("MON_CRYSTAL_BEHEMOTH")};
		return LPool[(V43LPickIdx++) % 3];
	}
	default: return TEXT("MON_CRUSHER_TITAN");    // XL 4.49m
	}
}

void AXGearF1GameMode::V43RespawnSpec(AXGearMob* Mob, FString& OutKey, FVector& OutLocCm,
                                      bool& bRelocate)
{
	OutKey = Mob ? Mob->ModelKey : FString();
	bRelocate = false;
	if (!GXGearMatchPreset || !Mob)
	{
		return;   // preset 0 = 完全復帰（種は据え置き = 従来の in-place respawn）
	}
	const int32 Act = V43CurrentAct();
	int32 Alive[4], Total = 0;
	V43Census(Alive, Total);
	// 目標 = 幕の比率 × 管理個体数。最も不足している級を選ぶ（決定論: 同率は大きい級を優先 =
	// 「終盤ほど大物」の方向へ倒す）
	int32 BestCls = 0;
	float BestDef = -1e9f;
	for (int32 c = 3; c >= 0; --c)
	{
		const float Def = V43::Comp[Act][c] * float(Total) - float(Alive[c]);
		if (Def > BestDef + 0.01f)
		{
			BestDef = Def;
			BestCls = c;
		}
	}
	OutKey = V43PickSpecies(BestCls);
	// 🔴 v49 §3/§3b（Ric 指定・docs/49）: PE の湧き = **巣 70%**（統合後 **85%**）+ 散在 30/15%。
	//   v47 ローテは「どの巣が肥えるか」（巣分のうち FatNestK）として存続。
	//   v43 §2a の王の刻中央バイアスは本機構が実体化（統合巣 = 中央 85%）したため削除（格上げ）。
	if (bV47ZonesCached)
	{
		const bool bMerged = (NestPhase >= 2);
		// 🔴 v52 §3（docs/51・docs/19 §11）: **級で湧き場所が分かれる** —
		//   小（S/M）= 管轄外（安全地帯に安い獲物）/ 大（L/XL）= 管轄内に稀（危険地帯に高い獲物）。
		//   収斂（v49 §3b）で巣が統合されると大物の湧き場所が中央へ集約 = 終盤の凝縮が強まる。
		const bool bBig = (BestCls >= 2);
		// 🔴 v62 §3 [Q]3: **終盤は統合巣 100%**（散在 0 = 85/15 の残置を根絶 = 中央集約）。
		//   🔴 v62-7: 駆動源を封鎖リング(撤廃)から **match-time 窓（240〜300s）**へ移す。プレイヤーから
		//   見える挙動は不変（4:00〜5:00 は中央 100%・5:00 以降は退去が引き継ぐ）= ゲーム感の変更なし。
		const bool bLateNest = (SessionTime() >= V62R::RingStartSec && SessionTime() < V62R::RingFixSec);
		// 🔴 v62-16 ■10（Ric 裁定）: **PE 湧きの完全ランダム化**。
		//   従来は「巣に寄せる確率」が階級と時期で決まっていた（docs/49 §3 の 70/30 /
		//   docs/51 §3 の 小=管轄外・大=管轄内）。結果、**どこに何が出るかが読めてしまい**、
		//   探索が「知識の再生」になっていた。裁定 = 巣バイアスを外し、場全体へ一様に撒く。
		//   ⚠ 終盤の収斂（bLateNest = 統合巣へ集める docs/49 §3b）は**壊さない**
		//   （「壺が閉じる」は世界設計の背骨であり、ランダム化の対象ではない）。
		//   `xgear.PESpawnRandom 0` で従来の階級バイアスへ復帰。
		const float NestP = bLateNest ? 1.0f
		                  : (GXGearPESpawnRandom != 0) ? V62Q::PENestP
		                  : bMerged ? (bBig ? 0.85f : 0.25f)
		                            : (bBig ? V52::BigInNestK : V52::SmallInNestK);
		if (FMath::FRand() < NestP)
		{
			int32 Ni = V47HuntZone % 3;
			if (!bMerged && FMath::FRand() >= V49::FatNestK)
			{
				Ni = FMath::RandRange(0, 2);   // 残りは 3 巣へ等分（肥えた巣以外にも獲物は居る）
			}
			const FVector C = V47ZoneCenters[Ni];
			// v50.3 §2（Ric「集まりすぎ」）: 半径拡大 + **最小間隔**（近すぎたら再抽選 ≤6 回・
			//   全滅なら最後の候補 = 湧き自体は必ず成立）。巣・70/30・可読性は不変
			const float MaxR = GXGearNestSpread
				? (bMerged ? V50::MergedSpawnRM2 : V50::NestSpawnRM2)
				: (bMerged ? V49::MergedSpawnRM : V47::HuntZoneRM);
			FVector Cand = FVector::ZeroVector;
			for (int32 Try = 0; Try < 6; ++Try)
			{
				const float Ang = FMath::FRandRange(0.f, 2.f * PI);
				const float R = FMath::FRandRange(6.f, MaxR) * M2CM;
				Cand = FVector(C.X + FMath::Cos(Ang) * R, C.Y + FMath::Sin(Ang) * R,
				               Mob->GetActorLocation().Z);
				if (!GXGearNestSpread)
				{
					break;
				}
				bool bTooClose = false;
				for (TActorIterator<AXGearMob> Sep(GetWorld()); Sep; ++Sep)
				{
					if (*Sep != Mob && Sep->MobState != EMobState::Dead
					    && FVector::Dist2D(Sep->GetActorLocation(), Cand) / M2CM < V50::PESepMinM)
					{
						bTooClose = true;
						break;
					}
				}
				if (!bTooClose)
				{
					break;
				}
			}
			OutLocCm = Cand;
			bRelocate = true;
			++NestSpawnN;
			LastSpawnWasNest = true;
		}
		else
		{
			// v52 §3: 散在 = **管轄外の走路上**（走っていて出会う安い獲物）。
			//   座標定数を置かない（不具合58 の教訓 = docs/16 v52 追記）。
			//   外が見つかれば即採用・見つからない時間帯（管轄が広がる収束期）は
			//   **最も管轄中心から遠い走路上の点**を選ぶ（決定論的に最善 = 「外に置く」意図を保つ）
			const float Perim = XGLoopPerimM();
			FVector BestCand = FVector::ZeroVector;
			float BestFar = -1.f;
			for (int32 Try = 0; Try < 16; ++Try)
			{
				const FVector2D P = XGLoopPointM(FMath::FRand() * Perim);
				const FVector Cand(P.X * M2CM, P.Y * M2CM, Mob->GetActorLocation().Z);
				if (!IsInAnyJurisdiction(Cand))
				{
					BestCand = Cand;
					BestFar = 1e9f;
					break;
				}
				float Far = 1e9f;
				for (int32 zi = 0; zi < 3; ++zi)
				{
					Far = FMath::Min(Far, float(FVector::Dist2D(V47ZoneCenters[zi], Cand)));
				}
				if (Far > BestFar)
				{
					BestFar = Far;
					BestCand = Cand;
				}
			}
			if (BestFar > 0.f)
			{
				OutLocCm = BestCand;
				bRelocate = true;
			}
			++ScatterSpawnN;
			LastSpawnWasNest = false;
		}
		// 級別の内訳（§3 検証 = 管轄内外の比率。巣内 = 直前の分岐が巣を選んだか）
		const bool bWentNest = LastSpawnWasNest;
		if (bBig) { ++BigTotalN; BigInNestN += bWentNest ? 1 : 0; }
		else      { ++SmallTotalN; SmallInNestN += bWentNest ? 1 : 0; }
		// 実測比率の帳簿（30 体ごと・**統合の瞬間に窓を切る** = 前後の設計値が混ざらない）
		if (bMerged && !bNestShareCut)
		{
			bNestShareCut = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[NEST-SHARE] 統合前 確定: 巣内 %d / 散在 %d（実測 %.0f%% / 設計 %.0f%%）→ 窓を切替"),
			       NestSpawnN, ScatterSpawnN,
			       100.f * NestSpawnN / FMath::Max(1, NestSpawnN + ScatterSpawnN),
			       V49::NestShareK * 100.f);
			NestSpawnN = 0;
			ScatterSpawnN = 0;
		}
		if ((NestSpawnN + ScatterSpawnN) % 30 == 0)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[NEST-SHARE] 巣内湧き %d / 散在 %d（実測 %.0f%%%s）｜ v52 §3 級別: "
			            "大(L/XL) 巣内 %d/%d = %.0f%% / 小(S/M) 巣内 %d/%d = %.0f%%"),
			       NestSpawnN, ScatterSpawnN,
			       100.f * NestSpawnN / FMath::Max(1, NestSpawnN + ScatterSpawnN),
			       bMerged ? TEXT("・統合後") : TEXT(""),
			       BigInNestN, BigTotalN, 100.f * BigInNestN / FMath::Max(1, BigTotalN),
			       SmallInNestN, SmallTotalN, 100.f * SmallInNestN / FMath::Max(1, SmallTotalN));
		}
	}
}

// 🔴 v49 §6 検証リグ: シールドポッドの帳簿（展開 → 2 発吸収 → 撃ち切り → 3 発目で破裂）を決定論で
static float GXGearPodTest = 0.f;
static FAutoConsoleVariableRef CVarXGearPodTest(
	TEXT("xgear.PodTest"), GXGearPodTest,
	TEXT("v49 §6: この秒からポッド帳簿リグ（獲物寄せ→ネット→E→被弾×3）。0=OFF"),
	ECVF_Cheat);

// 🔴 v49 §2b.2: 脱出可能性リグの発火時刻（秒・0=OFF）。統合完了後に 2 ラウンド（bearing 45°/225°）
static float GXGearNestEscapeTest = 0.f;
static FAutoConsoleVariableRef CVarXGearNestEscapeTest(
	TEXT("xgear.NestEscapeTest"), GXGearNestEscapeTest,
	TEXT("v49 §2b.2: この秒に統合巣の中央から脱出リグを発火（3 番人包囲 → 全速離脱の機械証明）。0=OFF"),
	ECVF_Cheat);

// 🔴 v49 §3b（docs/49）: 巣の収斂 — 3 巣が 1:30 から地を這って中央へ、4:00 に統合（110m 級）。
//   獲物・番人・王の顕現・ラストゴールドが同じ場所に凝縮する = 三幕の弧が地理そのものに書かれる。
// 🔴 v52 §1（docs/51・不具合58 = 3 版連続）: アイテムの**到達可能性・可視性の監査**。
//   両側検査（v49）は「湧いた個体」を数えるだけで座標を見ていなかった = 「実在検査が通るのに
//   実機で会えない」の温床。ここでは 1 個ずつ **座標 / 走路中心線からの距離 / 埋没 / 可視** を出し、
//   最後に「走路上 / 走路外 / 埋没 / 不可視」の集計で**会える個数**を主張する（地図の素）。
void AXGearF1GameMode::ItemReachAudit(const TCHAR* Why)
{
	struct FRow { FString Kind; FVector Loc; float LaneD; float SinkCm; bool bVisible; };
	TArray<FRow> Rows;
	auto Push = [&](const FString& K, AActor* A)
	{
		if (!A) { return; }
		const FVector L = A->GetActorLocation();
		// 走路中心線までの水平距離（F2 = 角丸正方形ループ・幾何は XGearTuning の単一真実源）
		const FVector2D P2(L.X / M2CM, L.Y / M2CM);
		const FVector2D C2 = XGLoopPointM(XGLoopNearestSM(P2));
		const float LaneD = (P2 - C2).Size();
		// 埋没: 直下の地面 z との差（負 = 地面より下 = 埋まっている）
		float SinkCm = 0.f;
		FHitResult GH;
		FCollisionQueryParams GQ(SCENE_QUERY_STAT(XGearItemAudit), false, A);
		const FVector From = L + FVector(0, 0, 60.f * M2CM);
		if (GetWorld()->LineTraceSingleByChannel(GH, From, From - FVector(0, 0, 200.f * M2CM),
		                                         ECC_Visibility, GQ))
		{
			SinkCm = L.Z - GH.ImpactPoint.Z;
		}
		Rows.Add({K, L, LaneD, SinkCm, !A->IsHidden()});
	};
	for (TActorIterator<AXGearSemtexPickup> It(GetWorld()); It; ++It) { Push(TEXT("semtex"), *It); }
	for (TActorIterator<AXGearItemPickup> It(GetWorld()); It; ++It)
	{
		const TCHAR* K = (It->Kind() == EXGearItemKind::Boost) ? TEXT("加速")
			: (It->Kind() == EXGearItemKind::Net) ? TEXT("ネット") : TEXT("マッシュ");
		Push(K, *It);
	}
	const float HalfW = F2_LoopW * 0.5f;
	int32 NOn = 0, NOff = 0, NSunk = 0, NHidden = 0;
	for (const FRow& R : Rows)
	{
		const bool bOn = R.LaneD <= HalfW;
		const bool bSunk = R.SinkCm < -20.f;
		NOn += bOn ? 1 : 0;
		NOff += bOn ? 0 : 1;
		NSunk += bSunk ? 1 : 0;
		NHidden += R.bVisible ? 0 : 1;
		UE_LOG(LogTemp, Warning,
		       TEXT("[ITEM-MAP] %s %s at(%.0f,%.0f) z=%.0fcm 走路中心まで %.0fm〔%s〕 地面差 %.0fcm%s 可視=%d"),
		       Why, *R.Kind, R.Loc.X / M2CM, R.Loc.Y / M2CM, R.Loc.Z, R.LaneD,
		       bOn ? TEXT("走路上") : TEXT("🔴走路外"), R.SinkCm,
		       bSunk ? TEXT("🔴埋没") : TEXT(""), R.bVisible ? 1 : 0);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[ITEM-MAP] %s 集計: %d 個 — 走路上 %d / 走路外 %d / 埋没 %d / 不可視 %d %s"),
	       Why, Rows.Num(), NOn, NOff, NSunk, NHidden,
	       (Rows.Num() > 0 && NOn == Rows.Num() && NSunk == 0 && NHidden == 0)
	           ? TEXT("✅ 全個体が走路上で可視 = 会える")
	           : TEXT("🔴 会えない個体がある（不具合58 の実体）"));
}

// 🔴 v52 §2b（docs/51）: 活性 PE の**汎用受け入れ** — 個体名を C++ に持たない。
//   data/active_pe.txt（Content へ複製されたもの）を実行時に読み、**1 行 = 1 個体**として登場させる。
//   新個体は「glb を置く → ingest → 表に 1 行」で出る（順次投下に備えた構造 = guardian_motions と同流儀）。
void AXGearF1GameMode::LoadActivePERegistry()
{
	if (bActiveRegLoaded)
	{
		return;
	}
	bActiveRegLoaded = true;
	TArray<FString> Cands = {
		FPaths::ProjectContentDir() / TEXT("XGear/Data/active_pe.txt"),
		FPaths::ProjectDir() / TEXT("../../prismfall/prismfall/data/active_pe.txt"),
	};
	FString Text;
	for (const FString& C : Cands)
	{
		if (FFileHelper::LoadFileToString(Text, *C))
		{
			UE_LOG(LogTemp, Warning, TEXT("[ACTIVE] registry 読込: %s"), *C);
			break;
		}
		Text.Empty();
	}
	if (Text.IsEmpty())
	{
		UE_LOG(LogTemp, Warning, TEXT("[ACTIVE] registry 不在 → 活性 PE なしで続行（ready の複製を確認）"));
		return;
	}
	TArray<FString> Lines;
	Text.ParseIntoArrayLines(Lines);
	for (const FString& Raw : Lines)
	{
		FString L = Raw.TrimStartAndEnd();
		if (L.IsEmpty() || L.StartsWith(TEXT("#")))
		{
			continue;
		}
		TArray<FString> C;
		L.ParseIntoArray(C, TEXT("|"), false);
		if (C.Num() < 7)
		{
			continue;
		}
		FActivePEDef D;
		D.Key = C[0].TrimStartAndEnd();
		D.Display = C[1].TrimStartAndEnd();
		D.ClassStr = C[2].TrimStartAndEnd();
		D.SpeedMul = FCString::Atof(*C[3].TrimStartAndEnd());
		D.TargetHM = FCString::Atof(*C[4].TrimStartAndEnd());
		D.SpanM = FCString::Atof(*C[5].TrimStartAndEnd());
		// v58 §2: 列 8（quad）。旧 7 列の行は quad=0 として読む（後方互換 = 黙って昇格しない）
		D.bQuadrupedTarget = (C.Num() >= 8) && FCString::Atoi(*C[7].TrimStartAndEnd()) != 0;
		if (FCString::Atoi(*C[6].TrimStartAndEnd()) != 0)
		{
			ActivePEDefs.Add(D);
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("[ACTIVE] registry: 有効 %d 個体（%s）"),
	       ActivePEDefs.Num(),
	       ActivePEDefs.Num() ? *ActivePEDefs[0].Key : TEXT("—"));
}

// 🔴 v73 / docs/62 §3: 中ボス「冠持ち（CROWNBEARER）」の駆動。
//   出現 2:00 / 退去 3:00（60s）。🔴 **退去するのは雑魚 PE のみ**で、
//   ガーディアンと Luna は残す（監視者は常在 = §3.4。KingBanish とは別物）。
void AXGearF1GameMode::TickCrownbearer(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickCrownbearer");
	if (GXGearMatchPreset == 0) { return; }   // 旧 8 分モードに中ボスはない
	const float T = SessionTime();
	const float At = (GXGearCrownNow > 0.f) ? GXGearCrownNow : V73::CrownAppearSec;
	// 在場中は誘引を維持する（1 回きりだと減衰して散る = v73 の「寄らない」状態に戻る）
	if (bCrownDone && CrownBoss.IsValid())
	{
		CrownAttractT -= Dt;
		if (CrownAttractT <= 0.f)
		{
			CrownAttractT = 5.f;
			SetAttract(CrownBoss->BodyLoc(), TEXT("冠持ち（継続）"));
		}
	}
	if (!bCrownDone && T >= At)
	{
		bCrownDone = true;
		FVector Center(0.f, 0.f, 0.f);
		{
			FHitResult H;
			FCollisionObjectQueryParams OQ(ECC_WorldStatic);
			FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearCrownGround), false, this);
			if (GetWorld()->LineTraceSingleByObjectType(
					H, FVector(0, 0, 20000.f), FVector(0, 0, -20000.f), OQ, QP))
			{
				Center.Z = H.ImpactPoint.Z;
			}
		}
		CrownBoss = AXGearCrownbearer::Spawn(GetWorld(), Center);
		CrownBanish();
		// 🔴 v74 / C-35: 中ボスは §3.2 の「**中盤の山**」。雑魚 PE を退去させた以上、
		//   **機体がここへ集まらないと経済が止まる**。v73 実測では bot の狙撃が
		//   1 ラン 1 回しか起きず（寄っていなかった）、0〜1/3 しか剥がれなかった。
		//   → 執行閃光と**同じ既存の誘引機構**で中央へ寄せる（新しい経路を作らない）。
		SetAttract(Center, TEXT("冠持ち"));
		Announce(3, TEXT("冠持ちが現れた"));
	}
}

// 🔴 §3.4: **雑魚 PE だけ**を退去させる。ガーディアン・Luna は触らない。
//   （KingBanish は Guardian も隠すので流用できない = 別関数にした理由）
void AXGearF1GameMode::CrownBanish()
{
	int32 NPe = 0, NGuardKept = 0, NLunaKept = 0;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (!M || M->MobState == EMobState::Dead) { continue; }
		if (M->bKingOrbReward || M->IsLevitating()) { continue; }   // 報酬・輸送中は残す
		M->FunnelGone(TEXT("中ボス退去の掃討"));   // 🔴 v145 §1 ⑧
		M->Destroy();
		++NPe;
	}
	for (TActorIterator<AXGearWarden> Wi(GetWorld()); Wi; ++Wi)
	{
		if (*Wi && !Wi->IsHidden()) { ++NGuardKept; }
	}
	for (TActorIterator<AXGearLunaMater> Li(GetWorld()); Li; ++Li)
	{
		if (*Li) { ++NLunaKept; }
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[CROWN-CENSUS] 退去: 雑魚 PE **%d 体**を退去 / 🔴 ガーディアン **%d 体は残存** /"
	            " Luna **%d 体は残存**（§3.4 = 監視者は常在。種別を分けて計上）"),
	       NPe, NGuardKept, NLunaKept);
}

// 🔴 v62 §4（docs/58）: ラスボス「王の降臨」の駆動。5:00 = ラストゴールド置換 → 降臨 → ボス戦 → 6:00 帰還。
void AXGearF1GameMode::TickKingBoss(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickKingBoss");
	if (GXGearMatchPreset == 0) { return; }   // 旧 8 分モードに王の降臨はない
	if (GXGearKingBoss == 0 && GXGearKingBossNow <= 0.f) { return; }
	const float T = SessionTime();
	const float KingAt = (GXGearKingBossNow > 0.f) ? GXGearKingBossNow : V43::LastGoldSec;
	// ---- 降臨（5:00）----
	if (!bV62KingDone && T >= KingAt)
	{
		bV62KingDone = true;
		KingDoneAtSec = T;   // 🔴 v134: 亜空間・猛攻の基準時刻
		bV43LastGoldDone = true;   // ラストゴールドは出さない（置換）
		bKingReign = true;
		// アリーナ中央の地面 Z を実測（前提から導かず独立実測 = docs/05 §7）
		FVector Center(0.f, 0.f, 0.f);
		{
			FHitResult H;
			FCollisionObjectQueryParams OQ(ECC_WorldStatic);
			FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearKingGround), false, this);
			if (GetWorld()->LineTraceSingleByObjectType(
					H, FVector(0, 0, 20000.f), FVector(0, 0, -20000.f), OQ, QP))
			{
				Center.Z = H.ImpactPoint.Z;
			}
		}
		KingBoss = AXGearKing::SpawnKing(GetWorld(), Center);
		// 🔴 v161 §1: 境界は**掃討より先に**固定する（掃討は境界を見て判定するので、
		//   後から入れると初回の掃討だけ境界 1e9 = 全部掃く、で走ってしまう）。
		KingHourBeganAtSec = GetWorld()->GetTimeSeconds();
		KingBanish();
		// テスト（KingBossNow 前倒し）時は封鎖を併存させ、[Q]2 外側視線を測れるようにする。
		//   65m = 機体が内/外に混在する測定用半径（本番の最小 36m だと殆どが外側で OFF/ON 差が出ない）。
		if (GXGearKingBossNow > 0.f) { bRingActive = true; RingRadiusM = 65.f; }
		if (AXGearKingLid* L = LidActor.Get()) { L->SetForceOpen(true); }   // 蓋が全開 = 降臨の穴
		Announce(3, TEXT("王が降りた"));
		// 🔴 v62-13 §2（Ric 実走裁定）: **1 回目（降臨の告知）の注視カメラは撤廃**。
		//   理由 = 降臨の瞬間、王はまだ高空（180m）に居て、向きを変えても**小さくしか写らない**
		//   （v62-8 の実測で「完璧に框めても占有 0.26%」= 見せたいものが見えていなかった）。
		//   代わりに **2 回目 = 王本体の発現（降臨完了 → ボス戦）**で、**王に寄ったカメラ**を出す。
		//   実装は AXGearKing 側（Phase → Boss の遷移点）。ここでは告知のみ残す。
		UE_LOG(LogTemp, Warning,
		       // 🔴 v155 / §5.25: **値を文字列に写さない**。"30s" と書いたまま
		       //   定数を 5s にしたので、ログだけが古い世界を名乗っていた。
		       TEXT("[KING] 🔴 降臨 t=%.0fs（ラストゴールド廃止 → 王）: 中央地面 z%.0fcm / "
		            "**%.0fs 降臨** → ボス戦 / ホバー %.0fm"),
		       T, Center.Z, V62K::KingDescendSec, V62K::KingHoverAltM);
	}
	// ---- 帰還（6:00）: 蓋が閉じ、王は天へ戻る ----
	// 🔴 v147 §1 決定実験: 王の刻を別の時刻へ移すとき、**変えるのは時刻だけ**（§5.14）。
	//   既定の帰還は「セッション終端から逆算」なので、降臨だけ前倒しすると
	//   **窓の長さも一緒に変わってしまう**（120→352 = 232s / 既定は 60s）。
	//   → KingBossNow を使うときは、帰還も「降臨 + 既定の窓長」へ合わせる。
	const float KingWindowSec = SessionLimitSec() - V62K::KingReturnSec - V43::LastGoldSec;
	const float KingReturnAt = (GXGearKingBossNow > 0.f)
		? (GXGearKingBossNow + KingWindowSec)
		: (SessionLimitSec() - V62K::KingReturnSec);
	if (bV62KingDone && !bV62KingReturned && T >= KingReturnAt)
	{
		bV62KingReturned = true;
		if (AXGearKing* K = KingBoss.Get()) { K->BeginReturn(); }
		ReportFunnel(TEXT("王の帰還（王の刻の締め）"));   // 🔴 v145 §1
		ReportFunnelSplit(TEXT("王の帰還"));   // 🔴 v165 §1: 母集団別
		// ══════ 🔴 v168 §2: **試合で散布が効いているか**を口からの距離で測る ══════
		//   中央が大きければ「動いている・量が足りない」/ 小さければ「窓が効いていない」。
		//   処置が正反対になるので、**測ってから直す**。
		{
			TArray<float> Ds;
			for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
			{
				const AXGearMob* M = *Mi;
				if (!M || M->FunnelTag != 2 || !M->bDiagEmergeEver) { continue; }
				Ds.Add(FVector::Dist2D(M->GetActorLocation(), RiftCenterW) / M2CM);
			}
			Ds.Sort();
			if (Ds.Num() > 0)
			{
				auto Q = [&](float F) { return Ds[FMath::Clamp(int32(F * (Ds.Num() - 1)), 0, Ds.Num() - 1)]; };
				int32 NNear = 0;
				for (float D : Ds) { if (D <= 10.f) { ++NNear; } }
				UE_LOG(LogTemp, Warning,
				       TEXT("[RIFT-DIST] 🔴 口からの距離（王の刻の個体 **%d 体**）: "
				            "中央 **%.1fm** ｜ 最小 %.1f / 25%% %.1f / 75%% %.1f / 最大 %.1f "
				            "｜ 10m 以内 **%d 体（%.0f%%）** ｜ 口の半径 %.0fm"),
				       Ds.Num(), Q(0.5f), Ds[0], Q(0.25f), Q(0.75f), Ds.Last(),
				       NNear, 100.f * NNear / Ds.Num(), V134::RiftRadiusM);
			}
			else
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[RIFT-DIST] 🔴 対象 0 体 — 測れていない（空振りで合格にしない）"));
			}
		}
		XGearNetFunnel::Report(TEXT("王の帰還（網の漏斗）"));   // 🔴 v159 §1
		if (AXGearKingLid* L = LidActor.Get()) { L->SetForceOpen(false); }
	}
	// 🔴 v62 §3 [Q]2: 封鎖リングの中心/半径を王へ渡す（外側の機体を視線が最優先する）。
	if (AXGearKing* K = KingBoss.Get())
	{
		const FVector RC = RingWall.IsValid() ? RingWall->GetActorLocation() : FVector::ZeroVector;
		K->SetOuterInfo(RC, bRingActive ? RingRadiusM : -1.f);
	}
	// 🔴 v62-4a [Q]7=(c): 王の刻（降臨〜帰還前）のみ、プレイヤーのカメラ仰角操作を許可する。
	//   帰還（bV62KingReturned）で不許可 → 各機の -65° 固定へ補間復帰（王だけが見上げる対象）。
	{
		const bool bElev = bKingReign && !bV62KingReturned;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			if (It->IsValidLowLevelFast()) { It->SetBossElevAllowed(bElev); }
		}
	}
	// 🔴 v62-4 §1: 治世中は**毎 tick 掃討**（一度きりでは再充填・Guardian 漏れ = 不合格1）。
	// 🔴 v62-16 ■3: 捕獲 PE の空中残留 census（1s 毎・試合中のみ）。
	//   Ric 所見「捕獲した PE が空中に残る」を**推測で直さず**、まず症状を名指しできる形で測る。
	//   反例（docs/56 §1c）= 同時捕獲 / 王の刻の退去と重なる / 浮上中にネットが切れる。
	// 🔴 v62-16 仕上げ ■4: 遅延スクショ（表示の中間で撮る）
	if (PopShotT > 0.f)
	{
		PopShotT -= Dt;
		if (PopShotT <= 0.f)
		{
			static int32 PopShotIdx = 0;
			const FString PopFile = FPaths::ProjectSavedDir()
				/ FString::Printf(TEXT("Screenshots/XGearAuto/pop_%02d_%s.png"),
				                  PopShotIdx++, *PopShotName.Replace(TEXT("+"), TEXT("p")));
			FScreenshotRequest::RequestScreenshot(PopFile, /*bInShowUI=*/true,
			                                      /*bAddFilenameSuffix=*/false);
		}
	}
	// 🔴 v64b: 検証専用の明るさ。遷移時だけ触る（毎 tick 上書きしない = docs/56 §1i）。
	if ((GXGearLookBright != 0) != bLookBrightOn)
	{
		bLookBrightOn = (GXGearLookBright != 0);
		for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It)
		{
			if (USkyLightComponent* SC = It->GetLightComponent())
			{
				if (bLookBrightOn)
				{
					LookBrightSaved = SC->Intensity;
					SC->SetIntensity(8.0f);
					SC->SetVisibility(true);
				}
				else
				{
					SC->SetIntensity(LookBrightSaved);
				}
				SC->MarkRenderStateDirty();
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[LOOKBRIGHT] %s — 🔴 **形の検証専用**。可読性の判定には使わない"),
		       bLookBrightOn ? TEXT("ON（空光を一時的に 8.0 へ）") : TEXT("OFF（元へ戻した）"));
	}
	CapAirCensusT -= Dt;
	if (CapAirCensusT <= 0.f && !IsSessionHeld())
	{
		CapAirCensusT = 1.0f;
		int32 NAir = 0, NOrphan = 0, NEnforced = 0;
		FString Detail;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			AXGearMob* M = *It;
			if (!M || M->IsHidden()) { continue; }                 // 隠れている = 見えないので症状ではない
			if (M->IsLevitating() || M->IsFallingCapture()) { continue; }   // 正当に空中に居る
			const float AirM = (M->GetActorLocation().Z - M->GetCaptureGroundZ()) / M2CM;
			if (AirM < 4.f) { continue; }
			++NAir;
			// 🔴 v62-16 継続3 ■1: **契約のバックストップ**。
			//   mob 側の Tick ガードは「その mob が tick している」ことが前提で、
			//   死亡後に tick を止められた個体には届かない（最悪 21→7 で止まった理由）。
			//   この census は GameMode の tick で**毎秒必ず**走るので、取りこぼしをここで閉じる。
			//   Dead な PE が描画されてよい理由は無い = 定義上正しい不変条件。
			if (M->MobState == EMobState::Dead && XGearCapAirGuard())
			{
				M->SetActorHiddenInGame(true);
				M->SetActorEnableCollision(false);
				++NEnforced;
			}
			{
				// 🔴 v62-16 ■3 第2次: 親タイマー説は**外れた**（復帰是正 0 件）。
				//   推測で 2 度目を当てないため、判別材料を出す:
				//   死亡からの経過 / 親の再出現タイマー / 王の獲物か / 取り込みか / メッシュ可視。
				Detail += FString::Printf(
					TEXT(" [%s %s +%.1fm 状態=%d 死後%.0fs 親T=%.1f 王獲物=%d 取込=%d 描画物:%d"),
					*M->GetName(), *M->ModelKey, AirM, int32(M->MobState),
					M->SecondsSinceDeath(), M->GetShowcaseRespawnTimer(),
					M->bKingOrbReward ? 1 : 0, M->IsThrall() ? 1 : 0,
					0);
				Detail += M->DescribePrimitivesForDiag();
			}
		}
		for (TActorIterator<AXGearCaptureDrone> It(GetWorld()); It; ++It)
		{
			AXGearCaptureDrone* D = *It;
			if (!D || D->IsHidden()) { continue; }
			if (D->HasLiveHeld()) { continue; }                     // 吊り先が生きている = 正常
			++NOrphan;
			if (Detail.Len() < 320)
			{
				Detail += FString::Printf(TEXT(" [drone %s 吊り先なし]"), *D->GetName());
			}
		}
		CapAirWorst = FMath::Max(CapAirWorst, NAir + NOrphan);
		if (NAir + NOrphan > 0)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[CAP-AIR] 🔴 t=%.0fs 空中残留 PE=%d / 孤児ドローン=%d / 契約で閉じた=%d（最悪 %d）%s"),
			       SessionTime(), NAir, NOrphan, NEnforced, CapAirWorst, *Detail);
		}
	}
	if (bKingReign)
	{
		// 🔴 v62-5: 王の刻の負荷を frame 時間で実測（[PERFW-KING] = カーテン+掃討+クランプ+突撃の同時域）。
		ReignFrameAccum += Dt;
		++ReignFrameN;
		ReignWorstMs = FMath::Max(ReignWorstMs, Dt * 1000.f);
		KingBanish();   // PE/Guardian/Luna を持続的にゼロへ（金 XL 獲物は残す）
		// 🔴 v62-5 §1 検証リグ: bot を外向きへ強制ダッシュ（封鎖の能動検証 = 誰かが実際に突破を試みる）。
		if (GXGearRingBreakTest != 0)
		{
			const FVector Cb = RingWall.IsValid() ? RingWall->GetActorLocation() : FVector::ZeroVector;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				AXGearPawn* P = *It;
				if (!P || P->IsPlayerControlled() || P->IsDying()) { continue; }
				FVector Out = FVector(P->GetActorLocation().X - Cb.X, P->GetActorLocation().Y - Cb.Y, 0.f)
					.GetSafeNormal();
				if (Out.IsNearlyZero()) { Out = FVector(1.f, 0.f, 0.f); }
				if (UXGearMovementComponent* MC = P->GetXGearMovement())
				{
					MC->AddVelocityCms(Out * 3500.f * Dt);   // 外向きへ 35m/s 級の強制加速（押込 18 を超過）
				}
			}
		}
		// 🔴 v62-4 §2（Ric 裁定・物理封鎖）: 最小リングは**出られない**。外側の機体は内へ押し込む
		//   （閉じ込め即死の禁止 = 殺さず押す・弦封鎖の対称形）。降臨(5:00)〜帰還(6:00) の間のみ。
		// 🔴 v62-7: §3 撤廃で**封鎖しない**（王の中央誘因で足りる = 強制で閉じ込めない）。
		if (GXGearRingClosure != 0)
		{
			const FVector C = RingWall.IsValid() ? RingWall->GetActorLocation() : FVector::ZeroVector;
			const float Rin = FMath::Max(10.f, RingRadiusM) - V62R::RingBlockMarginM;   // 内縁[m]
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				AXGearPawn* P = *It;
				if (!P || P->IsDying()) { continue; }
				const FVector L = P->GetActorLocation();
				const float DM = FVector::Dist2D(L, C) / M2CM;
				if (DM > Rin)
				{
					FVector Out = FVector(L.X - C.X, L.Y - C.Y, 0.f).GetSafeNormal();
					if (Out.IsNearlyZero()) { Out = FVector(1.f, 0.f, 0.f); }
					// 押し込み: 内向きへ RingPushMps で寄せ、内縁を越えないハードクランプ（= 出られない）。
					const float StepCm = V62R::RingPushMps * M2CM * Dt;
					const float NewDM = FMath::Max(0.f, DM - StepCm / M2CM);
					const float ClampDM = FMath::Min(NewDM, Rin);   // 内縁で頭打ち
					const FVector NL = C + Out * (ClampDM * M2CM);
					// 🔴 v62-5 §1: **プレイヤーの高速移動でも通過不可**にする。SetActorLocation は
					//   movement component の内部位置に負けうる（bot は遅く露呈しなかった = 四度目の空振り）。
					//   → ①TeleportPhysics で確実に移す ②**外向き速度成分を打ち消す**（ダッシュ/ブースト吸収）。
					P->SetActorLocation(FVector(NL.X, NL.Y, L.Z), false, nullptr, ETeleportType::TeleportPhysics);
					const float OutVel = FVector::DotProduct(P->GetVelocity(), Out);   // cm/s
					if (OutVel > 0.f)
					{
						if (UXGearMovementComponent* MC = P->GetXGearMovement())
						{
							MC->AddVelocityCms(-Out * OutVel);   // 外向き成分だけ相殺（接線速度は残す）
						}
					}
				}
			}
		}
		// 持続ゼロの機械証明（10s ごと census。「退去イベント」でなく「治世中の在庫」を測る = docs/56）
		KingReignCensusT -= Dt;
		if (KingReignCensusT <= 0.f)
		{
			KingReignCensusT = 10.f;
			int32 NPe = 0, NGuard = 0, NReward = 0;
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				if (!It->IsValidLowLevelFast() || It->MobState == EMobState::Dead) { continue; }
				if (It->bKingOrbReward) { ++NReward; }
				else if (!It->IsLevitating()) { ++NPe; }
			}
			for (TActorIterator<AXGearWarden> Wi(GetWorld()); Wi; ++Wi)
			{
				if (Wi->IsValidLowLevelFast() && !Wi->IsHidden()) { ++NGuard; }
			}
			const bool bLuna = Luna.IsValid();
			// §2 封鎖の実測: 最小リング外に居る機体数（押し込みが効いていれば 0 = 出られない）
			const FVector C = RingWall.IsValid() ? RingWall->GetActorLocation() : FVector::ZeroVector;
			const float Rout = FMath::Max(10.f, RingRadiusM);
			int32 NOutside = 0, NBot = 0, NPlayer = 0;
			float MaxDM = 0.f;
			bool bPlayerOut = false;
			for (TActorIterator<AXGearPawn> Pi(GetWorld()); Pi; ++Pi)
			{
				if (!Pi->IsValidLowLevelFast() || Pi->IsDying()) { continue; }
				const bool bPlayer = Pi->IsPlayerControlled();
				if (bPlayer) { ++NPlayer; } else { ++NBot; }
				const float DM = FVector::Dist2D(Pi->GetActorLocation(), C) / M2CM;
				MaxDM = FMath::Max(MaxDM, DM);
				if (DM > Rout + 0.5f)
				{
					++NOutside;
					if (bPlayer) { bPlayerOut = true; }   // 🔴 走査対象にプレイヤーを明示的に含める
				}
			}
			// 🔴 v62-7: §3 撤廃時は「封鎖」概念が消滅。**外周へ出た機数と最遠距離**を出し、制限なしを実測
			//   （旧 RingBreakTest の陰性対照 = 誰でも自由に外へ出られること）。§3 復活時のみ「出られない」判定。
			(void)bPlayerOut;
			UE_LOG(LogTemp, Warning,
			       TEXT("[KING] 治世 census t=%.0fs: 生態PE %d / Guardian %d / Luna %d（%s）| 王の獲物 %d | %s "
			            "最遠 %.0fm・R%.0fm｜走査 bot%d+player%d"),
			       T, NPe, NGuard, bLuna ? 1 : 0,
			       (NPe == 0 && NGuard == 0 && !bLuna) ? TEXT("✅ 場は空") : TEXT("🔴 残存"), NReward,
			       (GXGearRingClosure == 0)
			           ? *FString::Printf(TEXT("封鎖なし（v62-7 撤廃）・外周 %d 機が自由に移動"), NOutside)
			           : (NOutside == 0 ? TEXT("封鎖外 0（✅ 出られない）") : TEXT("封鎖外あり（🔴 外に居る）")),
			       MaxDM, Rout, NBot, NPlayer);
			// 🔴 v62-5 [PERFW-KING]: 王の刻の frame 実測（0 でなく数字で出す = Ric 指示）。
			const float AvgFps = (ReignFrameAccum > 0.001f) ? (float(ReignFrameN) / ReignFrameAccum) : 0.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[PERFW-KING] t=%.0fs 王の刻 %d frame / 平均 %.0f fps / 最悪 %.1fms（%s）"),
			       T, ReignFrameN, AvgFps, ReignWorstMs,
			       (AvgFps >= 55.f) ? TEXT("✅ 60fps 帯") : (AvgFps >= 30.f ? TEXT("⚠ 30〜") : TEXT("🔴 <30")));
			ReignFrameAccum = 0.f; ReignFrameN = 0; ReignWorstMs = 0.f;
		}
	}
}

// 王の治世: PE・Guardian（Warden）・Luna をフィールドから退去（光になって消える = docs/58 §4a）。
// 🔴 v62-4: **毎 tick の掃討**（一度きりでは湧き/リサイクルで再充填され、Guardian は別クラスで漏れた
//   = 不合格1 の真因）。PE(AXGearMob)・**Guardian(AXGearWarden)**・Luna を持続的にゼロへ。
//   王の宝珠の金 XL 捕獲 Mob（bKingOrbReward）と浮上輸送中は**残す**（王の獲物）。
// 🔴 v135 / docs/67 §3.2: 裂け目の形を作る。
//   **幾何プリミティブの輪郭を持たない**ことが要件なので、半径を頂点ごとに
//   不規則へ振る（円・楕円・多角形のどれにも落ち着かない）。
//   さらに `JagPhase` で毎フレーム揺らすので、**一定の形に落ち着かない**。
//   面は三角扇で張るが、外周が不規則なので輪郭はプリミティブにならない。
// 🔴 v189 §1: 旧シグネチャは**王の口専用**の入口として残す（既存の呼び出しは不変）。
//   形を作る実体は BuildRiftTearInto 1 本（開始演出も同じものを呼ぶ / §5.28）。
void AXGearF1GameMode::BuildRiftTear(float OpenK, float JagPhase)
{
	BuildRiftTearInto(RiftTear, RiftRim, OpenK, JagPhase);
}

void AXGearF1GameMode::BuildRiftTearInto(UProceduralMeshComponent* TearC,
                                         UProceduralMeshComponent* RimC,
                                         float OpenK, float JagPhase)
{
	using namespace XGearTuning;
	// 引数名に Tear/Rim を使わない（本体に同名の局所配列 `Rim` がある）
	if (!TearC || !RimC) { return; }
	// ══════════ 🔴 v150 §3: 参照 concept/ref/ref_fracture.jpg の**構造**を読む ══════════
	//   🔴 画素を複製しない。読み取った構造は 3 つ:
	//     ① 中央は**暗い不規則な穴**（面は光らない = 円盤禁止・§25z）
	//     ② 縁から**破片が放射状に突き出す**（細長い三角が外へ・上へ）
	//     ③ 光は**破片の稜線**に乗る（面ではなく、先端が明るい）
	//
	//   🔴 v139 の失敗の是正: 旧実装は **Z=0 の平らな円盤**で、中央が**白熱**していた。
	//      −65° の見下ろしカメラでは「明るい面」にしか見えず、**穴として読めなかった**。
	//      → 中央を**暗く**し、縁に**立体の破片**を生やす。
	//        破片は高さを持つので、どの角度からでも**環として縁が立つ** = 穴に見える。
	const int32 N = V134::RiftSegN;
	const float R0 = V134::RiftRadiusM * M2CM * FMath::Clamp(OpenK, 0.f, 1.f);

	TArray<FVector> V, VR;
	TArray<int32> I, IR;
	TArray<FLinearColor> C, CR;

	// ---- ① 中央 = **暗い穴**（光らせない）----
	//   地面より暗いことで「向こうへ抜けている」と読める。
	//   🔴 白熱させない（v135〜v139 はここを 1,1,1 にしていた = 明るい円盤）。
	V.Add(FVector::ZeroVector);
	C.Add(FLinearColor(0.012f, 0.016f, 0.030f, 1.f));
	TArray<FVector> Rim;
	Rim.Reserve(N);
	for (int32 i = 0; i < N; ++i)
	{
		const float A = 2.f * PI * float(i) / float(N);
		// 周期の揃わない 3 波 = 「裂け目」（単一周波数は星形 = 幾何に落ちる）
		const float J =
			  0.55f * FMath::Sin(A * 3.f + JagPhase * 1.0f)
			+ 0.30f * FMath::Sin(A * 7.f - JagPhase * 1.6f)
			+ 0.15f * FMath::Sin(A * 13.f + JagPhase * 2.3f);
		const float K = FMath::Lerp(V134::RiftJagMin, V134::RiftJagMax, (J + 1.f) * 0.5f);
		const float R = R0 * K;
		const FVector P(FMath::Cos(A) * R, FMath::Sin(A) * R, 0.f);
		V.Add(P);
		Rim.Add(P);
		// 縁へ向かってわずかに持ち上がる（暗いまま・縁だけが後で光る）
		C.Add(FLinearColor(0.05f, 0.09f, 0.14f, 1.f));
	}
	for (int32 i = 0; i < N; ++i)
	{
		const int32 A1 = 1 + i, B1 = 1 + ((i + 1) % N);
		I.Add(0); I.Add(B1); I.Add(A1);
	}

	// ---- ②③ 縁の**破片**（放射状・立体・先端が光る）----
	//   RiftRim を「縁取りの輪」から「破片の束」へ作り替える。
	//   🔴 球でも円盤でもない。光は**先端の稜線**に乗る（§25z）。
	int32 Base = 0;
	// 🔴 v150 実測の是正: 最初は隣り合う縁の 2 点を底辺にしたが、
	//   N=29 では隣点の間隔が **0.2m 級**で、**ほぼ線にしか見えなかった**（実写で確認）。
	//   → 底辺を **3 点ぶん**に広げ、3 つおきに置く（参照の破片は幅がある）。
	const int32 Step = 3;
	for (int32 i = 0; i < N; i += Step)
	{
		const FVector& P0 = Rim[i];
		const FVector& P1 = Rim[(i + Step) % N];
		const FVector Out = P0.GetSafeNormal2D();
		// 破片の長さ・高さを振る（揃うと花びらに見える）
		const float Ph = float(i) * 0.7f + JagPhase * 0.5f;
		const float LenK = 0.55f + 0.75f * (0.5f + 0.5f * FMath::Sin(Ph * 1.7f));
		const float HiK  = 0.35f + 0.85f * (0.5f + 0.5f * FMath::Sin(Ph * 2.9f + 1.1f));
		const FVector Tip = P0 + Out * (R0 * LenK) + FVector(0, 0, R0 * HiK);
		VR.Add(P0);  CR.Add(FLinearColor(0.02f, 0.10f, 0.16f, 1.f));   // 根元 = 暗い
		VR.Add(P1);  CR.Add(FLinearColor(0.02f, 0.10f, 0.16f, 1.f));
		VR.Add(Tip); CR.Add((i % 4 == 0)
			? FLinearColor(0.35f, 2.40f, 3.20f, 1.f)      // 先端 = シアンの白熱
			: FLinearColor(2.60f, 0.45f, 2.90f, 1.f));    // ときどきマゼンタ（参照の二色）
		IR.Add(Base + 0); IR.Add(Base + 1); IR.Add(Base + 2);
		IR.Add(Base + 2); IR.Add(Base + 1); IR.Add(Base + 0);   // 両面
		Base += 3;
	}

	const TArray<FVector> Nn;

	const TArray<FVector2D> Uv;
	const TArray<FProcMeshTangent> Tg;
	RimC->CreateMeshSection_LinearColor(0, VR, IR, Nn, Uv, CR, Tg, false);
	TearC->CreateMeshSection_LinearColor(0, V, I, Nn, Uv, C, Tg, false);
	// 🔴 v138: 形の実数を出す（画だけで判断しない = 同じ量を 2 通りで測る）。
	//   頂点 N+1 / 三角 N / 中心は添字 0 を共有、が設計。実数が違えば形の問題。
	if (GXGearRiftDiag != 0 && RiftDiagLogN < 3)
	{
		++RiftDiagLogN;
		int32 UsesCenter = 0;
		for (int32 k = 0; k + 2 < I.Num(); k += 3)
		{
			if (I[k] == 0 || I[k + 1] == 0 || I[k + 2] == 0) { ++UsesCenter; }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[RIFT-DIAG] 形の実数: 頂点 **%d**（設計 %d）/ 三角 **%d**（設計 %d）"
		            " / 中心を共有する三角 **%d**（設計 %d = 全部）"),
		       V.Num(), N + 1, I.Num() / 3, N, UsesCenter, N);
	}
}

// ══════════ 🔴 v189 §1（docs/72 §4）: 口の部品を作る**唯一の入口** ══════════
//   王の口（v154 で所有アクタの隠しを外し、v156 で先端を光らせた = Ric 満点判定）と
//   開始演出の口は、**同じ資産・同じ照明**でなければならない（違ってよいのは位置・時刻・件数）。
//   → 生成をここ 1 本に括り、王の口もここを通す。開始用に複製しない（§5.28）。
AXGearF1GameMode::FXGearRiftSet AXGearF1GameMode::MakeRiftSet(const TCHAR* Tag)
{
	using namespace XGearTuning;
	FXGearRiftSet S;
	S.Rim = NewObject<UProceduralMeshComponent>(this);
	S.Rim->SetupAttachment(GetRootComponent());
	S.Rim->RegisterComponent();
	S.Rim->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	S.Tear = NewObject<UProceduralMeshComponent>(this);
	S.Tear->SetupAttachment(GetRootComponent());
	S.Tear->RegisterComponent();
	S.Tear->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// 🔴 頂点色を発光として読むマスター。書いた ≠ 効いた なので、着いたことを読み戻して出す。
	if (UMaterialInterface* VM = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_XG_VertexEmissive.M_XG_VertexEmissive")))
	{
		S.TearMid = S.Tear->CreateAndSetMaterialInstanceDynamicFromMaterial(0, VM);
		S.RimMid = S.Rim->CreateAndSetMaterialInstanceDynamicFromMaterial(0, VM);
		if (S.TearMid) { S.TearMid->SetScalarParameterValue(TEXT("EmissiveMul"), 18.f); }
		if (S.RimMid) { S.RimMid->SetScalarParameterValue(TEXT("EmissiveMul"), V134::RiftTipEmissive); }
	}
	else
	{
		// 🔴 黙って既定マテリアルで続けない（v135 がそれで 1 版を失った）
		UE_LOG(LogTemp, Error,
		       TEXT("[RIFT] 🔴 M_XG_VertexEmissive が無い — 裂け目は光りません（%s）"), Tag);
	}
	S.Edge = NewObject<UPointLightComponent>(this);
	S.Edge->SetupAttachment(GetRootComponent());
	S.Edge->RegisterComponent();
	S.Edge->SetIntensity(V134::RiftEdgeLm);
	S.Edge->SetAttenuationRadius(V134::RiftRadiusM * 1.6f * M2CM);
	S.Edge->SetLightColor(FLinearColor(0.55f, 0.35f, 1.0f).ToFColor(true));
	S.Edge->SetCastShadows(false);
	// 穴の下の地面を照らす実ライト（円盤メッシュではない = §25z）
	S.Ground = NewObject<USpotLightComponent>(this);
	S.Ground->SetupAttachment(GetRootComponent());
	S.Ground->RegisterComponent();
	S.Ground->SetIntensity(V134::RiftGroundLm);
	S.Ground->SetAttenuationRadius(V134::RiftGroundRM * M2CM);
	S.Ground->SetOuterConeAngle(58.f);
	S.Ground->SetInnerConeAngle(22.f);
	S.Ground->SetLightColor(FLinearColor(1.f, 0.98f, 0.94f).ToFColor(true));
	S.Ground->SetCastShadows(false);
	// 先端の実ライト（縁に等間隔 = 「環として縁が光る」）
	for (int32 i = 0; i < V134::RiftTipLightN; ++i)
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this);
		L->SetupAttachment(GetRootComponent());
		L->RegisterComponent();
		L->SetCastShadows(false);
		L->SetAttenuationRadius(V134::RiftTipRM * M2CM);
		L->SetLightColor(((i % 2) == 0) ? FLinearColor(0.25f, 0.95f, 1.0f).ToFColor(true)
		                                : FLinearColor(1.0f, 0.30f, 0.95f).ToFColor(true));
		S.Tips.Add(L);
	}
	// 🔴 v154 の真因: GameMode は AInfo の子で bHidden 既定 true。
	//   隠れたアクタのコンポーネントは、コンポーネント側が可視でも描かれない。
	SetActorHiddenInGame(false);
	UE_LOG(LogTemp, Warning,
	       TEXT("[RIFT] 部品を作った（%s）: 材 tear=%s rim=%s / 先端ライト %d / 縁 %.0flm"),
	       Tag, S.TearMid ? TEXT("有") : TEXT("🔴 無"), S.RimMid ? TEXT("有") : TEXT("🔴 無"),
	       S.Tips.Num(), V134::RiftEdgeLm);
	return S;
}

// 接地の探り（王の口が 180m 上空に出た v154 の是正をここ 1 本に持つ）
float AXGearF1GameMode::RiftGroundZ(const FVector& At) const
{
	FHitResult Hg;
	FCollisionObjectQueryParams OQg(ECC_WorldStatic);
	if (GetWorld()->LineTraceSingleByObjectType(
			Hg, At + FVector(0, 0, 500.f), At - FVector(0, 0, 40000.f), OQg))
	{
		return Hg.Location.Z;
	}
	return At.Z;
}

// 据える（水平に寝かせる = 見下ろしの画角に正対し「床に空いた穴」として読める）
void AXGearF1GameMode::PlaceRiftSet(const FXGearRiftSet& S, const FVector& At)
{
	using namespace XGearTuning;
	if (S.Tear) { S.Tear->SetWorldLocationAndRotation(At, FRotator::ZeroRotator); }
	if (S.Rim) { S.Rim->SetWorldLocationAndRotation(At - FVector(0, 0, 4.f), FRotator::ZeroRotator); }
	if (S.Ground)
	{
		S.Ground->SetWorldLocationAndRotation(At + FVector(0, 0, 6.f), FRotator(90.f, 0.f, 0.f));
	}
	if (S.Edge) { S.Edge->SetWorldLocation(At - FVector(0.f, 0.f, 2.f * M2CM)); }
	for (int32 i = 0; i < S.Tips.Num(); ++i)
	{
		if (!S.Tips[i]) { continue; }
		const float A = 2.f * PI * float(i) / float(FMath::Max(1, S.Tips.Num()));
		const float R = V134::RiftRadiusM * M2CM * 1.15f;
		S.Tips[i]->SetWorldLocation(At + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R,
		                                         V134::RiftRadiusM * 0.7f * M2CM));
	}
}

// 🔴 v192 §1: 金 SENTRY の配置が落ち着いてから、その横へ tempest の機体を置く。
//   PE を動かさないのが肝（動かすと PE 側の配置ロジックに上書きされる = v191 の 0/6）。
void AXGearF1GameMode::TickGoldPair(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickGoldPair");
	if (GoldPairPendingT <= 0.f)
	{
		return;
	}
	GoldPairPendingT -= Dt;
	if (GoldPairPendingT > 0.f)
	{
		return;
	}
	AXGearMob* Gd = GoldPairMob.Get();
	if (!Gd)
	{
		UE_LOG(LogTemp, Error, TEXT("[PRACTICE] 🔴 金 SENTRY が消えていた → 並べられない"));
		return;
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* Me = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	AXGearPawn* Stand = nullptr;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (*It && *It != Me && !It->IsDying()) { Stand = *It; break; }
	}
	if (!Stand)
	{
		UE_LOG(LogTemp, Error, TEXT("[PRACTICE] 🔴 並べる機体が居ない（自機以外 0）"));
		return;
	}
	// 🔴 **金の実座標を読む**（置いた座標ではなく、落ち着いた先）
	const FVector GLoc = Gd->GetActorLocation();
	FVector ToMe = Me ? (Me->GetActorLocation() - GLoc).GetSafeNormal2D() : FVector(1, 0, 0);
	if (ToMe.IsNearlyZero()) { ToMe = FVector(1, 0, 0); }
	// 金から見て「自機の方向」に対する右手側 3m（= カメラから見て横に並ぶ）
	const FVector Side = FVector::CrossProduct(FVector::UpVector, ToMe).GetSafeNormal();
	const FVector StandAt = GLoc + Side * 3.0f * M2CM;
	Stand->bSessionFrozen = true;
	Stand->SetActorLocation(StandAt);
	Stand->SetActorRotation(ToMe.Rotation());
	Stand->SetGearModel(GoldPairKey);
	GoldPairStand = Stand;
	++GoldPairCount;
	UE_LOG(LogTemp, Warning,
	       TEXT("[PRACTICE] 金と並べた（%d 回目）｜ 金の実座標 (%.0f,%.0f) ← **読んだ値**"
	            " / %s に **%s** を着せて 3m 横 (%.0f,%.0f) ｜ 距離 %.1fm"),
	       GoldPairCount, GLoc.X, GLoc.Y, *Stand->GetName(), *GoldPairKey,
	       StandAt.X, StandAt.Y, FVector::Dist(GLoc, StandAt) / M2CM);
}

// ══════════ 🔴 v189 §1（docs/72 §4）: 試合開始の亜空間出現演出 ══════════
//   Ric 裁定「X-GEAR は**各々の亜空間から出現**し捕獲が始まる」。
//   docs/71 §2: 亜空間 = 王が豊穣を出す裂け目。9 機が 9 つの裂け目から現れる
//   = 9 つの文明が次元を超えて来た、が開始演出のまま設定の説明になる（docs/72 §4.2）。
//
//   🔴 口は**王の刻と同じ部品・同じ照明**（MakeRiftSet / PlaceRiftSet / BuildRiftTearInto）。
//      違うのは**位置・時刻・件数**だけ。開く・保つ・閉じるの位相も同じ定数を使う。
//   🔴 件数は**出場機体の実数**から取る（「9」をべた書きしない / docs/65 §1.2）。
//      同時に開くので位相は 1 つで足りる（= 状態を機体数ぶん持たない）。
void AXGearF1GameMode::TickStartRifts(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickStartRifts");
	using namespace XGearTuning;
	// 🔴 v191 §3③: 床のサンプラは**演出の有無に関わらず同じ窓で**回す。
	//   演出が出ているときだけ測ると、A/B が取れない（= 床が演出のせいか、
	//   それとも起動直後のレベル読み込み/シェーダのせいかを分離できない）。
	//   窓 = セッション開始から 開+保持+閉 の長さぶん。
	const bool bPracFloor = ShellActor && ShellActor->IsPracticeLive();
	if (!bStartRiftFloorDone && (bPracFloor || (!IsSessionHeld() && SessionRemaining() >= 0.f)))
	{
		const float WinSec = V134::RiftOpenSec + V134::RiftHoldSec + V134::RiftCloseSec;
		StartRiftFloorT += Dt;
		if (Dt > 0.f)
		{
			++StartRiftFrameN;
			if (Dt > 0.200f) { ++StartRiftArtifactN; }
			else if (Dt > StartRiftWorstDt) { StartRiftWorstDt = Dt; }
		}
		if (StartRiftFloorT >= WinSec)
		{
			bStartRiftFloorDone = true;
			const float WorstMs = StartRiftWorstDt * 1000.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[RIFTFLOOR] 開始の窓（%.1fs）の床: 最悪 **%.1fms（%.0f fps）**"
			            " / 標本 %d フレーム / 🔴 演出 **%s**（口 %d / ライト %d）"
			            " ｜ 計器由来として外した >200ms %d 件 → %s"),
			       WinSec, WorstMs, (StartRiftWorstDt > 0.f) ? 1.f / StartRiftWorstDt : 0.f,
			       StartRiftFrameN,
			       (GXGearStartRift != 0) ? TEXT("あり") : TEXT("なし（陰性対照）"),
			       StartRiftN, StartRiftN * (1 + V134::RiftTipLightN), StartRiftArtifactN,
			       (StartRiftFrameN < 30) ? TEXT("⚠ 標本不足（判定しない）")
			       : (WorstMs <= 16.7f) ? TEXT("✅ 床 60fps 以上")
			                            : TEXT("🔴 床が 60fps を割る"));
		}
	}
	if (GXGearStartRift == 0 || bStartRiftDone)
	{
		return;
	}
	// ---- 開く（試合開始の直前。シェルが MATCH へ入るまで時計は保留されている）----
	if (StartRiftPhase == 0)
	{
		// 🔴 確認部屋は試合の時計の外に居る（docs/66 §7 = 部屋から判定できること）。
		//   ルナ（v188）と同じ扱いにしないと、部屋では**押しても 0 口**になる。
		const bool bPracLive = ShellActor && ShellActor->IsPracticeLive();
		if ((IsSessionHeld() || SessionRemaining() < 0.f) && !bPracLive)
		{
			return;
		}
		// 🔴 件数 = 場に居る機体の実数。陰性対照 = bot を減らせば口も減る。
		TArray<AXGearPawn*> Gears;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			if (*It && !It->IsDying()) { Gears.Add(*It); }
		}
		if (Gears.Num() == 0)
		{
			return;   // まだ湧いていない。次の tick で見る（0 件で「開いた」と言わない）
		}
		StartRiftN = Gears.Num();
		StartRiftCenter.Reset();
		StartRiftTear.Reset();
		StartRiftRim.Reset();
		StartRiftLights.Reset();
		for (int32 i = 0; i < StartRiftN; ++i)
		{
			// 各機体は**自分の口**から出る（口 → 機体は 1:1）
			const FVector P = Gears[i]->GetActorLocation();
			const FVector At(P.X, P.Y, RiftGroundZ(P) + V134::RiftAltM * M2CM);
			const FXGearRiftSet S = MakeRiftSet(*FString::Printf(TEXT("開始#%d"), i));
			PlaceRiftSet(S, At);
			StartRiftTear.Add(S.Tear);
			StartRiftRim.Add(S.Rim);
			StartRiftLights.Add(S.Edge);
			for (UPointLightComponent* L : S.Tips) { StartRiftLights.Add(L); }
			StartRiftCenter.Add(At);
		}
		StartRiftPhase = 1;
		StartRiftPhaseT = 0.f;
		// 🔴 v195 追記 §2（Ric 裁定）: **全機を口に留める**（操作ロック）。
		//   部屋で合格を出した条件（自機が留まる）を本試合へ持ち込む = 別の条件で合格を流用しない。
		//   bot も留める（全機が口から出る画 / 件数は実数 = 増加耐性）。解除は口が閉じ始める時刻。
		{
			const float HoldSec = (GXGearStartHoldSec < 0.f) ? V134::StartHoldSecDefault
			                                                  : GXGearStartHoldSec;
			if (HoldSec > 0.f)
			{
				for (AXGearPawn* G : Gears) { if (G) { G->StartHold(HoldSec); } }
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[START-HOLD] 開始: %d 機を口に留める **%.1fs**（xgear.StartHoldSec=%.1f"
			            " / -1 = 開 %.1f + 保持 %.1f）%s"),
			       HoldSec > 0.f ? Gears.Num() : 0, HoldSec, GXGearStartHoldSec,
			       V134::RiftOpenSec, V134::RiftHoldSec,
			       HoldSec > 0.f ? TEXT("")
			                     : TEXT(" ｜ ⚪ 留めない（v196 既定 = 保留〔Ric 不合格〕/ 戻す = xgear.StartHoldSec -1）"));
		}
		// 🔴 v195 §2: **自機の口の添字を開いた瞬間に固定する**。
		//   v194 までは標本ごとに「最も近い口」を自機の口としていたが、本試合では自機が
		//   走り去るので 2 標本目以降に**別の機体の口**へ乗り換えていた（v195 実測 #0→#7）。
		StartRiftMine = -1;
		if (APlayerController* MPC = GetWorld()->GetFirstPlayerController())
		{
			for (int32 i = 0; i < Gears.Num(); ++i)
			{
				if (Gears[i] == MPC->GetPawn()) { StartRiftMine = i; break; }
			}
			// 🔴 v195 §2: 案A（Ric 合格）を本試合へ。**ここが唯一の経路**
			//   （確認部屋の再生ボタンも TickStartRifts を呼ぶので同じ行を通る = 別の実装を書かない）。
			AXGearPawn* MeG = Cast<AXGearPawn>(MPC->GetPawn());
			if (GXGearStartRiftCam != 0 && MeG)
			{
				const float GazeSec = V134::RiftOpenSec + V134::RiftHoldSec + V134::RiftCloseSec;
				const float Deg = (GXGearStartRiftCamDeg > 0.f) ? GXGearStartRiftCamDeg
				                                                 : V134::RiftCamPitchDeg;
				MeG->StartRiftGaze(GazeSec, Deg);
				UE_LOG(LogTemp, Warning,
				       TEXT("[START-RIFT] 注視カメラ（案A・%s）: %.1fs / 見下ろし %.0f°"
				            " ｜ 操作は奪わない（v51 §3 と同型）｜ 自機の口 = #%d"),
				       bPracLive ? TEXT("確認部屋") : TEXT("本試合"), GazeSec, Deg, StartRiftMine);
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[START-RIFT] 開始の亜空間 **%d 口**が同時に開く（= 出場機体 %d 機・実数から）"
		            " ｜ 半径 %.0fm / 開 %.1fs 保持 %.1fs 閉 %.1fs（王の刻と同じ定数）"
		            " ｜ ライト %d（1 口あたり %d）"),
		       StartRiftN, Gears.Num(), V134::RiftRadiusM, V134::RiftOpenSec, V134::RiftHoldSec,
		       V134::RiftCloseSec, StartRiftLights.Num(), 1 + V134::RiftTipLightN);
		Announce(2, TEXT("亜空間が開いた"));
	}

	// ---- 開く → 保つ → 閉じる（王の刻と同じ補間。カットで切り替えない）----
	StartRiftJagT += Dt * V134::RiftJagHz;
	StartRiftPhaseT += Dt;
	switch (StartRiftPhase)
	{
	case 1:
		StartRiftOpenK = FMath::Clamp(StartRiftPhaseT / V134::RiftOpenSec, 0.f, 1.f);
		if (StartRiftOpenK >= 1.f) { StartRiftPhase = 2; StartRiftPhaseT = 0.f; }
		break;
	case 2:
		StartRiftOpenK = 1.f;
		if (StartRiftPhaseT >= V134::RiftHoldSec) { StartRiftPhase = 3; StartRiftPhaseT = 0.f; }
		break;
	case 3:
		StartRiftOpenK = 1.f - FMath::Clamp(StartRiftPhaseT / V134::RiftCloseSec, 0.f, 1.f);
		if (StartRiftOpenK <= 0.f)
		{
			StartRiftPhase = 4;
			bStartRiftDone = true;
			// 閉じ切ったら部品を片付ける（開始演出はここで終わり = ライトを残さない）
			for (UProceduralMeshComponent* M : StartRiftTear) { if (M) { M->DestroyComponent(); } }
			for (UProceduralMeshComponent* M : StartRiftRim) { if (M) { M->DestroyComponent(); } }
			for (UPointLightComponent* L : StartRiftLights) { if (L) { L->DestroyComponent(); } }
			StartRiftTear.Reset();
			StartRiftRim.Reset();
			StartRiftLights.Reset();
			UE_LOG(LogTemp, Warning,
			       TEXT("[START-RIFT] %d 口が閉じた（部品を片付けた = ライトを残さない）"), StartRiftN);
			return;
		}
		break;
	default:
		return;
	}
	// 形は**唯一の入口**で作る（王の刻と同じ関数・同じ定数）
	for (int32 i = 0; i < StartRiftTear.Num(); ++i)
	{
		BuildRiftTearInto(StartRiftTear[i], StartRiftRim[i], StartRiftOpenK,
		                  StartRiftJagT + float(i) * 0.9f);   // 位相を機体ごとにずらす（揃わない）
	}
	for (UPointLightComponent* L : StartRiftLights)
	{
		if (L) { L->SetIntensity(V134::RiftTipLm * StartRiftOpenK); }
	}

	// 🔴 「出した」は画角の幾何で持つ（docs/13 §15.5）。
	//   開始演出は自機の視点でしか見えない。**自機の口が自機のカメラに入っているか**を数で言う。
	//   自分の口の中から出るなら口は足元〜後方にあり、**後ろは見えない**（§5.27）。
	StartRiftScrT -= Dt;
	if (StartRiftScrT <= 0.f && StartRiftOpenK > 0.3f)
	{
		StartRiftScrT = 1.0f;
		APlayerController* PC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* Me = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
		if (PC && Me)
		{
			int32 VX = 0, VY = 0;
			PC->GetViewportSize(VX, VY);
			// 🔴 v195 §2: 自機の口 = **開いた瞬間に固定した添字**（最も近い口ではない）。
			//   添字が取れなかったときだけ従来の「最も近い口」へ落ち、その旨を行に出す。
			int32 Mine = StartRiftMine;
			const bool bMineFixed = StartRiftCenter.IsValidIndex(Mine);
			if (!bMineFixed)
			{
				float MinD = 1e18f;
				for (int32 i = 0; i < StartRiftCenter.Num(); ++i)
				{
					const float D = FVector::DistSquared(StartRiftCenter[i], Me->GetActorLocation());
					if (D < MinD) { MinD = D; Mine = i; }
				}
			}
			int32 NOn = 0;
			for (int32 i = 0; i < StartRiftCenter.Num(); ++i)
			{
				FVector2D SP;
				if (PC->ProjectWorldLocationToScreen(StartRiftCenter[i], SP)
				    && SP.X >= 0 && SP.X <= VX && SP.Y >= 0 && SP.Y <= VY) { ++NOn; }
			}
			FVector2D MineSP(0.f, 0.f);
			const bool bMineProj = (Mine >= 0)
				&& PC->ProjectWorldLocationToScreen(StartRiftCenter[Mine], MineSP);
			const bool bMineOn = bMineProj && MineSP.X >= 0 && MineSP.X <= VX
				&& MineSP.Y >= 0 && MineSP.Y <= VY;
			const float MineDm = (Mine >= 0)
				? FVector::Dist(StartRiftCenter[Mine], Me->GetActorLocation()) / M2CM : -1.f;
			// 🔴 v195 §2: カメラの実 pitch と自機の速度を併記する（「操作を受けるか」を同じ行で読む）
			const float CamPitch = (PC->PlayerCameraManager)
				? PC->PlayerCameraManager->GetCameraRotation().Pitch : 0.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[START-RIFT] 框: 口 %d のうち**画面内 %d** ｜ 🔴 自機の口 = #%d%s"
			            "（距離 %.1fm / 投影 (%.0f,%.0f)/(%d,%d) → %s）｜ 開き %.2f"
			            " ｜ カメラ pitch %.1f°（注視 残 %.1fs）｜ 自機 %.1fm/s"),
			       StartRiftCenter.Num(), NOn, Mine, bMineFixed ? TEXT("") : TEXT("(最近傍)"),
			       MineDm, MineSP.X, MineSP.Y, VX, VY,
			       bMineOn ? TEXT("✅ 画面内") : TEXT("🔴 画角外 = 自分の口は見えていない"),
			       StartRiftOpenK, CamPitch, Me->RiftGazeT, Me->GetVelocity().Size2D() / M2CM);
		}
	}
}

// 🔴 v189 §1: 撮影の瞬間に、開始の口の投影矩形を出す（v188 §2 と同じ書式・同じ読み手）。
//   「口が 9 つ在る」ではなく「**自機の框に写っているのはどれか**」を画素の側から言うため。
void AXGearF1GameMode::LogStartRiftRects(APlayerController* PC, const FString& File,
                                         int32 VX, int32 VY)
{
	extern void XGearLogBoundsRectPublic(APlayerController*, const FVector&, const FVector&,
	                                     const TCHAR*, const FString&, int32, int32);
	if (!PC || StartRiftTear.Num() == 0)
	{
		return;
	}
	AXGearPawn* Me = Cast<AXGearPawn>(PC->GetPawn());
	int32 Mine = -1;
	float MinD = 1e18f;
	for (int32 i = 0; i < StartRiftCenter.Num(); ++i)
	{
		if (!Me) { break; }
		const float D = FVector::DistSquared(StartRiftCenter[i], Me->GetActorLocation());
		if (D < MinD) { MinD = D; Mine = i; }
	}
	for (int32 i = 0; i < StartRiftTear.Num(); ++i)
	{
		UProceduralMeshComponent* M = StartRiftRim.IsValidIndex(i) ? StartRiftRim[i] : nullptr;
		if (!M) { continue; }
		const FBoxSphereBounds B = M->Bounds;
		XGearLogBoundsRectPublic(PC, B.Origin, B.BoxExtent,
		                         (i == Mine) ? TEXT("rift_mine") : *FString::Printf(TEXT("rift_%d"), i),
		                         File, VX, VY);
	}
}

// ======== 🔴 v134 / docs/67 §3.2: 亜空間（ジャックポット）========================
//   王の周囲に亜空間が開き、PE が波で大量に出現する。終盤の**逆転装置**。
//   🔴 口は「穴」= **縁だけが光る**（面を光らせない / 球・円盤を置かない）。
//      出現した PE の位置は**その縁の光**で読める（光源の法則）。
//   PE は v132 の蟹歩きで出てくる（出現直後は動いているので位相が距離で進む）。
void AXGearF1GameMode::TickKingRift(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickKingRift");
	using namespace XGearTuning;
	// 🔴 v137 / docs/56 §5.13: **確認部屋からも呼べる**ようにする。
	//   王の刻を待たないと見られない要素は、検証も判定も待たされ続ける
	//   （v136 で実際に撮れなかった = 開いている 9.8 秒の窓に居合わせなかった）。
	if (bPracRift)
	{
		// 部屋では王が居ないので、**自機の正面**に開く（= 必ず框に入る）
	}
	else
	{
		if (!bV62KingDone || bV62KingReturned || !KingBoss.IsValid()) { return; }
		const float T0 = SessionTime();
		if (T0 < KingDoneAtSec + V134::RiftOpenAfterSec) { return; }
	}
	const float T = SessionTime();

	// ---- 口を開ける（一度だけ）----
	if (!bRiftOpen)
	{
		bRiftOpen = true;
		++RiftOpenedCount;   // 🔴 v140: 単調な観測量（瞬間値を測らない）
		RiftOpenedAtSec = SessionTime();   // 🔴 v142: 波数の導出に使う
		// 🔴 中心を決める。試合では王の足元 / 部屋では**自機の正面 14m**
		//   （部屋は王が居ないので、置く場所を決めないと原点に開いて框の外になる）
		RiftCenterW = KingBoss.IsValid() ? KingBoss->GetActorLocation() : FVector::ZeroVector;
		if (bPracRift)
		{
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				if (!It->IsPlayerControlled()) { continue; }
				RiftCenterW = It->GetActorLocation()
					+ It->GetActorForwardVector().GetSafeNormal2D() * 14.f * M2CM;
				break;
			}
		}
		RiftWaveT = 0.f;
		// 🔴 縁の光は MakeRiftSet が作る（ここで先に作ると**二重生成**になる / v189 §1）。
		// 🔴 v135: 裂け目の実体（手続きメッシュ 2 枚 = 白熱の内側 + 王のシアンの縁）
		if (!RiftTear)
		{
			// 🔴 v189 §1: 生成は MakeRiftSet 1 本（開始演出と同じ部品・同じ照明 / §5.28）。
			//   旧実装はここに生成コードを直書きしていたため、開始用を足すと**二重**になった。
			const FXGearRiftSet S = MakeRiftSet(TEXT("王の刻"));
			RiftTear = S.Tear;
			RiftRim = S.Rim;
			RiftEdgeLight = S.Edge;
			RiftGroundLight = S.Ground;
			RiftTearMid = S.TearMid;
			RiftRimMid = S.RimMid;
			RiftTipLights.Reset();
			for (UPointLightComponent* L : S.Tips) { RiftTipLights.Add(L); }
			// 🔴 切り分け用（xgear.RiftDiag）: 既知良好な不透明・片面・頂点色なしの材で形だけ見る
			if (GXGearRiftDiag != 0)
			{
				UMaterialInterface* DM = LoadObject<UMaterialInterface>(
					nullptr, TEXT("/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial"));
				RiftTear->SetMaterial(0, DM);
				RiftRim->SetMaterial(0, DM);
				RiftTearMid = nullptr;
				RiftRimMid = nullptr;
				UE_LOG(LogTemp, Warning,
				       TEXT("[RIFT-DIAG] 🔴 切り分け: 既知良好な**不透明・片面・頂点色なし**で描く"
				            "（材=%s）— 連続した面に見えるなら**形は正常**"),
				       DM ? TEXT("有") : TEXT("🔴 無"));
			}
		}
		{
			// 🔴 v189 §1: 接地の探りも据え付けも**唯一の入口**を通す（開始演出と同じ）。
			const FVector Kc = RiftCenterW;
			const FVector At(Kc.X, Kc.Y, RiftGroundZ(Kc) + V134::RiftAltM * M2CM);
			// 🔴 v157 §3: RiftCenterW も実体と同じ位置へ（同じ事実を 2 箇所に持たない / §5.28）
			RiftCenterW = At;
			FXGearRiftSet Cur;
			Cur.Tear = RiftTear; Cur.Rim = RiftRim;
			Cur.Edge = RiftEdgeLight; Cur.Ground = RiftGroundLight;
			for (UPointLightComponent* L : RiftTipLights) { Cur.Tips.Add(L); }
			PlaceRiftSet(Cur, At);
		}
		RiftPhase = 1;
		RiftPhaseT = 0.f;
		// 🔴 v156 §1: 先端の実ライトは MakeRiftSet が作り PlaceRiftSet が置く。
		//   ここは**開き具合に応じた強度**だけ（位置と色は唯一の入口が持つ）。
		for (UPointLightComponent* L : RiftTipLights)
		{
			if (L) { L->SetIntensity(V134::RiftTipLm * RiftOpenK); }
		}
		RiftEdgeLight->SetIntensity(V134::RiftEdgeLm);
		RiftEdgeLight->SetAttenuationRadius(V134::RiftRadiusM * 1.6f * M2CM);
		RiftEdgeLight->SetLightColor(FLinearColor(0.55f, 0.35f, 1.0f).ToFColor(true));
		RiftEdgeLight->SetCastShadows(false);
		Announce(2, TEXT("亜空間が開いた — 獲物が溢れ出す"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[RIFT] 亜空間が開いた t=%.0fs（半径 %.0fm / 1 波 %d 体 / 間隔 %.0fs / 上限 %d 波）"
		            " — 上限は**王の刻の長さから導出**（残 %.0fs / 回収猶予 %.0fs）"),
		       T, V134::RiftRadiusM, V134::RiftWaveN, V134::RiftWaveSec, RiftWaveCap(),
		       SessionLimitSec() - T, V134::RiftHarvestSec);
	}

	// ---- 🔴 v135: 開いて閉じる（常時同じ形で開きっぱなしにしない）----
	//   減衰も開きも**補間**。カットで切り替えない（docs/65 §3.2）。
	RiftJagT += Dt * V134::RiftJagHz;
	RiftPhaseT += Dt;
	switch (RiftPhase)
	{
	case 1:   // 開く
		RiftOpenK = FMath::Clamp(RiftPhaseT / V134::RiftOpenSec, 0.f, 1.f);
		if (RiftOpenK >= 1.f) { RiftPhase = 2; RiftPhaseT = 0.f; }
		break;
	case 2:   // 保持
		RiftOpenK = 1.f;
		if (RiftPhaseT >= V134::RiftHoldSec) { RiftPhase = 3; RiftPhaseT = 0.f; }
		break;
	case 3:   // 閉じる
		RiftOpenK = 1.f - FMath::Clamp(RiftPhaseT / V134::RiftCloseSec, 0.f, 1.f);
		if (RiftOpenK <= 0.f) { RiftPhase = 0; RiftPhaseT = 0.f; }
		break;
	default:  // 閉じている
		RiftOpenK = 0.f;
		break;
	}
	// 🔴 v150 §3: 撮影用の保持（試合の挙動は変えない = 既定 0）
	if (GXGearRiftHold != 0) { RiftOpenK = 1.f; }
	// 🔴 v150: **框に入っているかを測る**（4 版続けて「写らない」を目で判断していた）。
	//   口の中心と縁の 4 点を画面へ投影し、**画面内かどうかを数で言う**。
	//   画面内なのに写らない → 描画の問題 / 画面外 → 框の問題。**推測を終わらせる。**
	if (GXGearRiftHold != 0 && RiftOpenK > 0.5f)
	{
		RiftScrLogT -= Dt;
		if (RiftScrLogT <= 0.f)
		{
			RiftScrLogT = 2.f;
			APlayerController* SPC = GetWorld()->GetFirstPlayerController();
			int32 VX = 0, VY = 0;
			if (SPC) { SPC->GetViewportSize(VX, VY); }
			FVector2D S0;
			const bool bC = SPC && SPC->ProjectWorldLocationToScreen(RiftCenterW, S0);
			int32 InRim = 0;
			const float RR = V134::RiftRadiusM * M2CM;
			for (int32 k = 0; k < 4; ++k)
			{
				const float A = PI * 0.5f * float(k);
				FVector2D Sk;
				const FVector Pk = RiftCenterW + FVector(FMath::Cos(A) * RR, FMath::Sin(A) * RR, 0.f);
				if (SPC && SPC->ProjectWorldLocationToScreen(Pk, Sk)
				    && Sk.X >= 0 && Sk.X <= VX && Sk.Y >= 0 && Sk.Y <= VY) { ++InRim; }
			}
			// 🔴 v151: 「描いていない」の**その先**を機械から読む（推測しない）。
			//   可視か / セクションが在るか / 頂点数 / 材が着いているか / バウンズ。
			const bool bVis = RiftRim && RiftRim->IsVisible();
			const bool bReg = RiftRim && RiftRim->IsRegistered();
			const int32 NumSec = RiftRim ? RiftRim->GetNumSections() : -1;
			int32 NumVert = -1;
			if (RiftRim && NumSec > 0)
			{
				if (const FProcMeshSection* Sec = RiftRim->GetProcMeshSection(0))
				{
					NumVert = Sec->ProcVertexBuffer.Num();
				}
			}
			UMaterialInterface* Mi0 = RiftRim ? RiftRim->GetMaterial(0) : nullptr;
			const FBoxSphereBounds Bd = RiftRim ? RiftRim->Bounds : FBoxSphereBounds();
			UE_LOG(LogTemp, Warning,
			       TEXT("[RIFT-COMP] 🔴 縁の実体: 可視=%s / 登録=%s / セクション=%d / "
			            "頂点=%d / 材=%s / バウンズ半径=%.0fcm / 中心z=%.0f"),
			       bVis ? TEXT("真") : TEXT("🔴偽"), bReg ? TEXT("真") : TEXT("🔴偽"),
			       NumSec, NumVert,
			       Mi0 ? *Mi0->GetName() : TEXT("🔴なし"),
			       Bd.SphereRadius, Bd.Origin.Z);
			// 🔴 v154: **所有アクタが隠れていないか**を読む。
			//   AInfo（GameMode の基底）は **bHidden = true** が既定で、
			//   隠れたアクタのコンポーネントは**コンポーネント側が可視でも描かれない**。
			//   = 「可視=真なのに 0 画素」の説明になりうる。推測せず読む。
			// 🔴 v155 §2: **王の下端と口の上端が重なっていないか**を実測する。
			if (AXGearKing* Kf = KingBoss.Get())
			{
				const float KzM = Kf->GetActorLocation().Z / M2CM;
				const float BottomM = KzM - V62K::KingSpanM * 0.5f;   // 胴の下端
				const float RiftTopM = (Bd.Origin.Z + Bd.BoxExtent.Z) / M2CM;
				UE_LOG(LogTemp, Warning,
				       TEXT("[KING-FLOAT] 🔴 王 中心z=%.1fm / 下端=%.1fm ｜ 口の上端=%.1fm ｜ "
				            "**隙間 %.1fm**（負なら重なっている）｜ ホバー設定 %.1fm"),
				       KzM, BottomM, RiftTopM, BottomM - RiftTopM, V62K::KingHoverAltM);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[RIFT-OWNER] 🔴 所有アクタ: %s / IsHidden=%s "
			            "｜ 縁のバウンズ中心=(%.0f,%.0f,%.0f) ｜ RiftCenterW=(%.0f,%.0f,%.0f)"
			            " ｜ ⚠ GameMode の GetActorLocation は **private**（= 配置物ではない）"),
			       *GetName(), IsHidden() ? TEXT("🔴真(隠れている)") : TEXT("偽"),
			       Bd.Origin.X, Bd.Origin.Y, Bd.Origin.Z,
			       RiftCenterW.X, RiftCenterW.Y, RiftCenterW.Z);
			UE_LOG(LogTemp, Warning,
			       TEXT("[RIFT-SCR] 口の中心 screen=%s(%.0f%%,%.0f%%) ｜ "
			            "🔴 **縁 4 点のうち画面内 = %d / 4** ｜ 画面 %dx%d / OpenK %.2f"),
			       bC ? TEXT("投影可") : TEXT("🔴投影不可"),
			       VX ? S0.X / VX * 100.f : -1.f, VY ? S0.Y / VY * 100.f : -1.f,
			       InRim, VX, VY, RiftOpenK);
		}
	}
	BuildRiftTear(RiftOpenK, RiftJagT);
	// 🔴 v135: 三検査（docs/65 §3.3）。Scale = 開き具合。
	//   ポップ = 1 フレームで全開しない / 静止 = 開閉と縁のゆらぎで動き続ける /
	//   応える = 波が来たら開く。陰性対照は `xgear.RiftLook 0`（意匠を切る）。
	XGearVis::Note(TEXT("rift:tear"), 1.f,
	               (GXGearRiftLook != 0) ? RiftOpenK : 0.f,
	               0.f, 0.f, 1.f, 1.f, FColor(240, 240, 255));
	// ══════ 🔴 v143: **湧きを意匠より先に実行する** ══════
	//   v140 で  の既定を 0 にしたとき、意匠の早期 return が
	//   **この湧きブロックより上**にあった。コメントは「機構 = 湧きはそのまま」と
	//   書いてあったが、**コードは湧く前に return していた**。
	//   → v140〜v142 の 3 版、亜空間は**1 体も湧かせていなかった**
	//     （v140 の報告「機構としては動いています」は誤り。実測 = rift 0 件）。
	//   🔴 コメントの主張をコードが満たしているかは、**実測でしか分からない**。
	// ---- 波で湧かせる ----
	RiftWaveT -= Dt;
	if (RiftWaveT > 0.f || RiftWaveN >= RiftWaveCap()) { return; }
	RiftWaveT = V134::RiftWaveSec;
	++RiftWaveN;
	RiftPhase = 1;     // 🔴 波のたびに**開き直す**（開きっぱなしにしない）
	RiftPhaseT = 0.f;
	const FVector C = RiftCenterW;
	int32 Spawned = 0;
	const int32 NPer = RiftWaveNEff();
	int32 GoldSpawned = 0;
	int32 NSpout = 0, NCrawl = 0;   // 🔴 v160 §1: 出方の内訳
	// 🔴 v161 §2: 噴出の枠数（2〜4）= **同時に吐き出される体数**
	const int32 NSpoutQuota = FMath::RandRange(V134::EmergeGroupMin, V134::EmergeGroupMax);
	for (int32 i = 0; i < NPer; ++i)
	{
		const float Ang = 2.f * PI * float(i) / float(FMath::Max(1, NPer))
		                  + float(RiftWaveN) * 0.37f;   // 波ごとに位相をずらす
		const float R = V134::RiftRadiusM * FMath::FRandRange(0.55f, 1.0f) * M2CM;
		FVector L = C + FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.f) * R;
		// 接地（v47 §3-2 と同法: 浮遊・埋没を作らない）
		FHitResult H;
		FCollisionObjectQueryParams OQ(ECC_WorldStatic);
		if (GetWorld()->LineTraceSingleByObjectType(
				H, L + FVector(0, 0, 3000.f), L - FVector(0, 0, 3000.f), OQ))
		{
			L.Z = H.Location.Z;
		}
		// 🔴 v143 §2 / docs/69 §1: **SENTRY 主・大 PE 稀**。
		//   生態の不足クラス補充（= 大 PE が出やすい）を亜空間には適用しない。
		//   ジャックポットの価値は点の総量ではなく**奪い合いが起きるか**で決まる。
		const int32 Pct = (GXGearRiftSentryPct >= 0) ? GXGearRiftSentryPct
		                                             : V143::RiftSentryPct;
		FString Key;
		if (FMath::RandRange(0, 99) < Pct)
		{
			Key = V143::RiftSentryKey;   // 動く的（追う・読む・横取りする）
		}
		else
		{
			// 稀に大 PE（L/XL）。ここだけ生態の種選択を使う
			Key = V43PickSpecies(FMath::RandRange(2, 3));
		}
		const FTransform Tf(FRotator::ZeroRotator, L);
		if (AXGearMob* M = GetWorld()->SpawnActorDeferred<AXGearMob>(
				AXGearMob::StaticClass(), Tf, nullptr, nullptr,
				ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn))
		{
			M->ModelKey = Key;
			M->FinishSpawning(Tf);
			M->RespecModel(Key, &L);
			// 🔴 v145 §1: 漏斗の cohort = 2（王の刻）
			M->FunnelTag = 2;
			M->FunnelBornT = GetWorld()->GetTimeSeconds();
			FunnelAll.Add(M); XGearFunnel::Ring(2, 0);
			// 🔴 v144 §2: SENTRY の一部を**金色**に（稀 = 当たり）。
			// ══════ 🔴 v155 §5 裁定: 亜空間の PE は **全て金色** ══════
			//   「波に 1 体は混ぜる」（v151）は**全部**に置き換わった。
			//   🔴 配点は既存の 金PE（×3）のまま = 見た目と価値を分けない（§5.30）。
			// 🔴 v160 §2: 等級は 1 箇所で決める（×3 と金色が同時に付く）
			M->SetPrize(EXGearPrize::Gold, /*bPermanent=*/true);
			// 🔴 v160 §1: **射出は撤回**。出方を 2 種から選ぶ（這い出る / 噴出）。
			//   🔴 種別も位置も個体ごとにばらける = 場所と時刻が読めない。
			{
				// 🔴 v161 §2: **まとまって出る**（2〜4 体が同時に噴出）。
				//   v160 は個体ごとに 35% を振っていたので 1 体ずつ散発的に出ていた。
				//   波の頭で噴出の枠数を決め、その枠に入った個体だけ噴出にする。
				const FVector Out = (L - C).GetSafeNormal2D();
				const bool bSpout = (i < NSpoutQuota);
				M->BeginEmerge(Out.IsNearlyZero() ? FVector(1, 0, 0) : Out, bSpout);
				++(bSpout ? NSpout : NCrawl);
			}
			++GoldSpawned;
			++Spawned;
		}
	}
	int32 Alive2[4], Tot2 = 0;
	V43Census(Alive2, Tot2);
	XGearData::FRec(TEXT("rift"))
		.Add(TEXT("wave"), RiftWaveN).Add(TEXT("spawned"), Spawned)
		.Add(TEXT("alive"), Tot2).Add(TEXT("t"), T)
		.Emit();
	UE_LOG(LogTemp, Warning,
	       TEXT("[RIFT] 第 %d 波 — %d 体が亜空間から出現（場の PE 総数 **%d**）t=%.0fs"
	            " ｜ 1 波 %d 体（総流量目標 %d / 上限 %d 波）/ SENTRY %d%% / 🔴 金色 %d 体"),
	       RiftWaveN, Spawned, Tot2, T, NPer, V134::RiftTotalTarget, RiftWaveCap(),
	       (GXGearRiftSentryPct >= 0) ? GXGearRiftSentryPct : V143::RiftSentryPct,
	       GoldSpawned);
	UE_LOG(LogTemp, Warning,
	       TEXT("[EMERGE] 出方の内訳 — 這い出る **%d** / 噴出 **%d**"
	            "（噴出は**同時に %d 体**＝まとまって出る / 射出なし / 重力×%.1f / 初速 上%.0f 横≤%.0fm/s）"),
	       NCrawl, NSpout, NSpoutQuota, V134::EmergeGravityMul,
	       V134::EmergeSpoutUpMps, V134::EmergeSpoutOutMps);

	// 🔴 v138: **メッシュだけ**を隠す対照（光は残す）。
	//   v137 の対照は「メッシュ + 光」を同時に切っており、
	//   消えた白い形が**裂け目**なのか**光に照らされた PE**なのかを区別できなかった
	//   （= 1 つの対照で 2 つ変えた / docs/56 §3-A と同型の自分の誤り）。
	if (GXGearRiftMeshOnly != 0)
	{
		if (RiftTear) { RiftTear->SetVisibility(false); }
		if (RiftRim) { RiftRim->SetVisibility(false); }
		return;   // 光はそのまま = PE は照らされ続ける
	}
	if (GXGearRiftLook == 0)
	{
		// 対照: 意匠を出さない（機構 = 湧きはそのまま = 別物を測らない）
		if (RiftTear) { RiftTear->SetVisibility(false); }
		if (RiftRim) { RiftRim->SetVisibility(false); }
		if (RiftGroundLight) { RiftGroundLight->SetIntensity(0.f); }
		if (RiftEdgeLight) { RiftEdgeLight->SetIntensity(0.f); }
		for (UPointLightComponent* L : RiftTipLights) { if (L) { L->SetIntensity(0.f); } }
		return;
	}
	if (RiftTear) { RiftTear->SetVisibility(true); }
	if (RiftRim) { RiftRim->SetVisibility(true); }
	if (RiftGroundLight)
	{
		RiftGroundLight->SetIntensity(V134::RiftGroundLm * RiftOpenK);
	}
	if (RiftEdgeLight)
	{
		RiftEdgeLight->SetIntensity(V134::RiftEdgeLm * RiftOpenK);
	}
	// 🔴 v136: 開き具合で発光も動かす（開ききってから光るのでなく、開きながら明るくなる）
	// 診断中は MID が無いので触らない（nullptr ガードで素通り）
	// 🔴 v156 §1: **ここが毎 Tick で上書きしていた**。
	//   生成時に 26 を入れても、この行が 9 に戻していたので**先端が暗いまま**だった
	//   （v155 の「77% 描かれるが暗い」の正体）。値は定数から採る（写しを作らない = §5.25）。
	//   ⚪ 中央（tear）は**暗いのが正しい**（設計①）ので、低いまま据え置く。
	if (RiftTearMid) { RiftTearMid->SetScalarParameterValue(TEXT("EmissiveMul"), 18.f * RiftOpenK); }
	if (RiftRimMid)  { RiftRimMid->SetScalarParameterValue(TEXT("EmissiveMul"),
	                                                      V134::RiftTipEmissive * RiftOpenK); }
}

// ══════════ 🔴 v159 §1: 網の漏斗（撃ってから捕まるまで）══════════
//   🔴 §5.33: 環名の隣に**実際に数えている式**を書く（v158 の名前ずれを繰り返さない）。
namespace XGearNetFunnel
{
	static int32 N[2][7] = {};
	static TArray<float> Dist[2];
	static TArray<float> CapPlace[2];
	void Ring(int32 C, int32 K)
	{
		if (C >= 0 && C < 2 && K >= 0 && K < 7) { ++N[C][K]; }
	}
	void FireDist(int32 C, float M) { if (C >= 0 && C < 2) { Dist[C].Add(M); } }
	void CapturePlace(int32 C, float M) { if (C >= 0 && C < 2) { CapPlace[C].Add(M); } }

	static const TCHAR* Name[7] = {
		TEXT("0発射(TryLaunchNet が spawn)"),
		TEXT("1飛翔開始(Init で Carrier 生成)"),
		TEXT("2到達(StartDeploy が呼ばれた)"),
		TEXT("3展開(ResolveDeploy が対象生存で走った)"),
		TEXT("4捕獲成立(bWillCapture で Captures 加算)"),
		TEXT("5外れ消滅(寿命切れ Destroy)"),
		TEXT("6対象消失(包み中に対象が消えた)") };

	void Report(const TCHAR* When)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[NETFUNNEL] ===== %s / 🔴 環名の隣は**実際に数えている式**（§5.33）====="), When);
		for (int32 c = 0; c < 2; ++c)
		{
			const TCHAR* CN = (c == 0) ? TEXT("自機") : TEXT("bot ");
			if (N[c][0] == 0 && N[c][2] == 0)
			{
				UE_LOG(LogTemp, Warning, TEXT("[NETFUNNEL] %s: 標本 0"), CN);
				continue;
			}
			FString L;
			for (int32 k = 0; k < 5; ++k)
			{
				const int32 Den = (k == 0) ? N[c][0] : N[c][k - 1];
				const float P = Den > 0 ? 100.f * float(N[c][k]) / float(Den) : 0.f;
				L += FString::Printf(TEXT("%s %d (%.0f%%) ｜ "), Name[k], N[c][k], P);
			}
			UE_LOG(LogTemp, Warning, TEXT("[NETFUNNEL] %s: %s"), CN, *L);
			UE_LOG(LogTemp, Warning,
			       TEXT("[NETFUNNEL] %s: 🔴 %s %d ｜ %s %d"),
			       CN, Name[5], N[c][5], Name[6], N[c][6]);
			if (Dist[c].Num())
			{
				TArray<float> D = Dist[c]; D.Sort();
				int32 B[5] = {};   // 0-3 / 3-8 / 8-15 / 15-22 / 22+
				for (float v : D)
				{
					B[v < 3.f ? 0 : v < 8.f ? 1 : v < 15.f ? 2 : v < 22.f ? 3 : 4]++;
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[NETFUNNEL] %s: 発射距離の分布 [0-3m]%d [3-8m]%d [8-15m]%d "
				            "[15-22m]%d [22m+]%d ｜ 中央 %.1fm"),
				       CN, B[0], B[1], B[2], B[3], B[4], D[D.Num()/2]);
			}
			if (CapPlace[c].Num())
			{
				TArray<float> D = CapPlace[c]; D.Sort();
				int32 Near = 0;
				for (float v : D) { if (v <= 20.f) { ++Near; } }
				UE_LOG(LogTemp, Warning,
				       TEXT("[NETFUNNEL] %s: 🔴 捕獲の場所 — 口の近く(20m 以内) **%d** / "
				            "周辺 **%d** ｜ 中央 %.0fm"),
				       CN, Near, D.Num() - Near, D[D.Num()/2]);
			}
		}
	}
}

// ══════════ 🔴 v145 §1: 漏斗（どの環で落ちたかを名指しする）══════════
//   🔴 **容疑を前提にしない。**全部の環で数え、前の環を分母にして歩留まりを出す。
//   🔴 **陰性対照 = 幕1 の同じ漏斗。**王の刻だけが低い環が、詰まりの場所。
void AXGearF1GameMode::TickFunnel(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickFunnel");
	if (!GetWorld()) { return; }
	// 🔴 v145: **計器が測る対象を変えてはいけない**（docs/56 = 計器は自分を測る）。
	//   初版は毎フレーム「全 cohort × 全機体」の距離を取っており、
	//   性能ゲートが **59fps（≥60 未達）** を出した = 🔴 **計器が試合を遅くしていた**。
	//   → ①0.25s に 1 回 ②達成済みの環は見ない ③機体の座標を 1 度だけ集める。
	FunnelAccum += Dt;
	if (FunnelAccum < 0.25f) { return; }
	FunnelAccum = 0.f;
	const float HuntR = NET_RangeM * M2CM;   // 「狩れる距離」= ネットの射程（単一真実源）
	TArray<FVector> PawnLocs;
	TArray<bool> PawnIsBot;   // 🔴 v149 §3: 母集団の札
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (It->bSessionFrozen) { continue; }
		PawnLocs.Add(It->GetActorLocation());
		PawnIsBot.Add(!It->IsPlayerControlled());
	}
	for (int32 i = FunnelAll.Num() - 1; i >= 0; --i)
	{
		AXGearMob* M = FunnelAll[i].Get();
		if (!M) { continue; }                     // 破棄済みでも記録は FunnelLog に残す
		// ② 出現を終えた（接地して狩れる状態）
		if (!M->bFnEmerged && !M->IsLevitating() && M->MobState != EMobState::Dead)
		{
			if (GetWorld()->GetTimeSeconds() - M->FunnelBornT > 1.0)
			{
				M->bFnEmerged = true; XGearFunnel::Ring(M->FunnelTag, 1);
			}
		}
		// ③ HuntR 以内に機体が入った
		if (M->bFnEmerged)
		{
			const FVector ML = M->GetActorLocation();
			for (int32 pi = 0; pi < PawnLocs.Num(); ++pi)
			{
				const float DM = FVector::Dist2D(PawnLocs[pi], ML) / M2CM;
				if (DM < M->FnMinDistM) { M->FnMinDistM = DM; }
				// 🔴 v149 §1/§3: 母集団を分ける
				if (PawnIsBot[pi])
				{
					if (DM < M->FnMinDistBotM) { M->FnMinDistBotM = DM; }
					// 🔴 §1: **圏内に居て撃たなかった瞬間**があったかを直接測る
					if (DM <= V43::BotNetRM) { M->bFnBotInRange = true; }
				}
				else if (DM < M->FnMinDistOwnM) { M->FnMinDistOwnM = DM; }
				if (DM * M2CM <= HuntR)
				{
					// 🔴 v165 §1: 母集団ごとに記録（③ 以降）
					if (PawnIsBot[pi]) { M->bFnNearBot = true; }
					else               { M->bFnNearOwn = true; }
					if (!M->bFnNear)
					{
						M->bFnNear = true; XGearFunnel::Ring(M->FunnelTag, 2);
					}
				}
			}
		}
		// 🔴 v148: bFnNear では外さない（最接近を追い続けるため）。死んだものだけ外す。
		if (M->MobState == EMobState::Dead)
		{
			XGearFunnel::MinDist(M->FunnelTag, M->FnMinDistM);
			FunnelAll.RemoveAtSwap(i);
		}
	}
}

// 🔴 v145: **事象の瞬間に数える**（最初は report 時に生存アクタを走査していたが、
//   TWeakObjectPtr は破棄で null になるため **⑧消えた が原理的に数えられなかった**
//   = 最も見たい環が落ちる計器だった。docs/56 類型B の計器版）。
namespace XGearFunnel
{
	static int32 N[3][8] = {};
	static TMap<FString,int32> Gone[3];
	static TArray<double> Lat[3];
	void Ring(int32 Cohort, int32 K)
	{
		if (Cohort >= 1 && Cohort <= 2 && K >= 0 && K < 8) { ++N[Cohort][K]; }
	}
	void GoneWhy(int32 Cohort, const FString& Why)
	{
		if (Cohort >= 1 && Cohort <= 2) { ++N[Cohort][7]; Gone[Cohort].FindOrAdd(Why)++; }
	}
	void Latency(int32 Cohort, double S)
	{
		if (Cohort >= 1 && Cohort <= 2) { Lat[Cohort].Add(S); }
	}
	static TArray<float> Dist[3];
	void MinDist(int32 Cohort, float M)
	{
		if (Cohort >= 1 && Cohort <= 2 && M < 1e8f) { Dist[Cohort].Add(M); }
	}
}

// ══════ 🔴 v165 §1: PE 漏斗を**自機 / bot で分離**する ══════
//   ネット漏斗は v159 で分離済みだったが、PE 側は混ざったままだった。
//   🔴 ①②（湧いた・出現した）は母集団に属さないので分けない。③ 以降だけを分ける。
//      混ぜた環の合格は、どの母集団の合格でもない（docs/56 / v149 §1）。
void AXGearF1GameMode::ReportFunnelSplit(const TCHAR* When)
{
	int32 NAll = 0, NEmerged = 0;
	int32 NearOwn = 0, NearBot = 0, CapOwn = 0, CapBot = 0, ScoredAll = 0;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		const AXGearMob* M = *It;
		if (!M || M->FunnelTag == 0) { continue; }
		++NAll;
		if (M->bFnEmerged) { ++NEmerged; }
		if (M->bFnNearOwn) { ++NearOwn; }
		if (M->bFnNearBot) { ++NearBot; }
		if (M->bFnCaptured) { if (M->bFnCapOwn) { ++CapOwn; } else { ++CapBot; } }
		if (M->bFnScored) { ++ScoredAll; }
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[PE-FUNNEL-SPLIT] %s ｜ 母集団に属さない: ①在 %d → ②出現 %d"
	            " ｜ **自機** ③近接 %d → ⑥捕獲 %d ｜ **bot** ③近接 %d → ⑥捕獲 %d"
	            " ｜ ⑦得点(合算) %d ｜ 自機の取り分 %.1f%%"),
	       When, NAll, NEmerged, NearOwn, CapOwn, NearBot, CapBot, ScoredAll,
	       (CapOwn + CapBot > 0) ? (100.0f * CapOwn / (CapOwn + CapBot)) : 0.f);
}

void AXGearF1GameMode::ReportFunnel(const TCHAR* When)
{
	using namespace XGearFunnel;
	static const TCHAR* Name[8] = { TEXT("①湧いた"), TEXT("②出現完了"), TEXT("③HuntR内"),
	                                TEXT("④ネット発射"), TEXT("⑤ネット命中"), TEXT("⑥捕獲成立"),
	                                TEXT("⑦得点計上"), TEXT("⑧消えた") };
	UE_LOG(LogTemp, Warning, TEXT("[FUNNEL] ===== %s / 🔴 前の環を分母にした歩留まり ====="), When);
	for (int32 c = 1; c <= 2; ++c)
	{
		const TCHAR* CN = (c == 1) ? TEXT("幕1（陰性対照）") : TEXT("王の刻（亜空間）");
		if (N[c][0] == 0) { UE_LOG(LogTemp, Warning, TEXT("[FUNNEL] %s: 標本 0"), CN); continue; }
		FString Line;
		for (int32 k = 0; k < 7; ++k)
		{
			const int32 Den = (k == 0) ? N[c][0] : N[c][k - 1];
			const float Pct = Den > 0 ? 100.f * float(N[c][k]) / float(Den) : 0.f;
			Line += FString::Printf(TEXT("%s %d (%.0f%%) ｜ "), Name[k], N[c][k], Pct);
		}
		UE_LOG(LogTemp, Warning, TEXT("[FUNNEL] %s: %s"), CN, *Line);
		// 🔴 v146 §3 陰性対照: **どの環も ①湧いた を超えてはならない**。
		//   v145 は ④109% / ⑦192% を出した（= 同一個体の二重計上と標本の取りこぼし）。
		//   桁で決まらない判定（±10%）にこの計器を使う前に、**超えないこと**を機械で言う。
		for (int32 k = 1; k < 7; ++k)
		{
			if (N[c][k] > N[c][0])
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[FUNNEL] 🔴 **計器の欠陥**: %s の %s が %d で ①湧いた %d を超えた"
				            "（二重計上 = この表は信用できない）"),
				       CN, Name[k], N[c][k], N[c][0]);
			}
		}
		FString G;
		for (const TPair<FString,int32>& P : Gone[c]) { G += FString::Printf(TEXT("%s=%d "), *P.Key, P.Value); }
		UE_LOG(LogTemp, Warning, TEXT("[FUNNEL] %s: 🔴 ⑧消えた %d / %d 体（%s）"),
		       CN, N[c][7], N[c][0], G.IsEmpty() ? TEXT("理由の記録なし") : *G);
		// 🔴 v148 §1: **最接近距離の分布**（掛け金の名指し）。
		//   bot の機会ネットは V43::BotNetRM(22m) 以内でしか撃たない。
		//   「寄られているのに撃たれない」のか「そもそも寄られていない」のかを分ける。
		{
			TArray<float> D = Dist[c];
			for (const TWeakObjectPtr<AXGearMob>& W : FunnelAll)   // 生き残りも含める
			{
				if (AXGearMob* Mm = W.Get())
				{
					if (Mm->FunnelTag == c && Mm->FnMinDistM < 1e8f) { D.Add(Mm->FnMinDistM); }
				}
			}
			// 🔴 v149 §1/§3: **bot / 自機 / 全体** を分けて出す。
			TArray<float> DB, DO;
			int32 BotInRange = 0, NAll = 0;
			for (const TWeakObjectPtr<AXGearMob>& W2 : FunnelAll)
			{
				AXGearMob* Mm2 = W2.Get();
				if (!Mm2 || Mm2->FunnelTag != c) { continue; }
				++NAll;
				if (Mm2->FnMinDistBotM < 1e8f) { DB.Add(Mm2->FnMinDistBotM); }
				if (Mm2->FnMinDistOwnM < 1e8f) { DO.Add(Mm2->FnMinDistOwnM); }
				if (Mm2->bFnBotInRange) { ++BotInRange; }
			}
			if (DB.Num()) { DB.Sort(); }
			if (DO.Num()) { DO.Sort(); }
			UE_LOG(LogTemp, Warning,
			       TEXT("[FUNNEL] %s: 🔴 最接近を母集団で分ける ｜ "
			            "**bot** 中央 %s / 最小 %s ｜ **自機** 中央 %s / 最小 %s ｜ "
			            "🔴 **bot の射程 %.0fm 内に一度でも入った個体 = %d / %d**"),
			       CN,
			       DB.Num() ? *FString::Printf(TEXT("%.1fm"), DB[DB.Num()/2]) : TEXT("—"),
			       DB.Num() ? *FString::Printf(TEXT("%.1fm"), DB[0]) : TEXT("—"),
			       DO.Num() ? *FString::Printf(TEXT("%.1fm"), DO[DO.Num()/2]) : TEXT("—"),
			       DO.Num() ? *FString::Printf(TEXT("%.1fm"), DO[0]) : TEXT("—"),
			       V43::BotNetRM, BotInRange, NAll);
			if (D.Num())
			{
				D.Sort();
				UE_LOG(LogTemp, Warning,
				       TEXT("[FUNNEL] %s: ⚪ 参考（全体の合算 = v148 までの読み方）"
				            " 中央 %.1fm / 最小 %.1fm"),
				       CN, D[D.Num()/2], D[0]);
			}
		}
		if (Lat[c].Num())
		{
			Lat[c].Sort();
			UE_LOG(LogTemp, Warning,
			       TEXT("[FUNNEL] %s: 湧いて→点になるまで 中央 %.1fs / 最大 %.1fs（%d 件）"),
			       CN, Lat[c][Lat[c].Num()/2], Lat[c].Last(), Lat[c].Num());
		}
		XGearData::FRec(TEXT("funnel"))
			.Add(TEXT("cohort"), c).Add(TEXT("born"), N[c][0])
			.Add(TEXT("emerged"), N[c][1]).Add(TEXT("near"), N[c][2])
			.Add(TEXT("fired"), N[c][3]).Add(TEXT("hit"), N[c][4])
			.Add(TEXT("captured"), N[c][5]).Add(TEXT("scored"), N[c][6])
			.Add(TEXT("gone"), N[c][7]).Emit();
	}
}

// ══════ 🔴 v140 / docs/66 §4: 確認部屋の追加品目を出す ══════
// 🔴 「待たないと見られない」要素を部屋から呼ぶ（docs/56 §5.13）。
//   中ボスは 2:00 の 60 秒窓・宝珠は王の刻・ルナは視線に捕まる必要があり、
//   どれも**実走の判定が溜まり続ける原因**になっていた（v137 §3 で 6 件を名指し）。
// ⚪ 試合側の出現条件には触れていない（部屋から**追加の入口**を足しただけ）。
void AXGearF1GameMode::PracticeSpawnExtra(int32 E, AXGearPawn* Me)
{
	using namespace XGearTuning;
	if (!GetWorld()) { return; }
	// 置き場所は**自機の正面**（部屋には王も中央も無いので、決めないと框の外に出る
	//   = docs/56 §5.11「作る前にカメラから見えるかを確かめる」）
	const FVector Base = Me ? Me->GetActorLocation() : FVector::ZeroVector;
	const FVector Fwd  = Me ? Me->GetActorForwardVector().GetSafeNormal2D() : FVector(1,0,0);
	const FVector Ahead = Base + Fwd * 22.f * M2CM;

	// 🔴 v168 §1: 判定用の並置は**横一列**（framing を固定 = 毎回同じ絵で比べられる）。
	auto RowAt = [&](int32 i, int32 N) -> FVector
	{
		const FVector Right = FVector::CrossProduct(FVector::UpVector, Fwd).GetSafeNormal();
		return Base + Fwd * 16.f * M2CM
		     + Right * (float(i) - float(N - 1) * 0.5f) * 4.0f * M2CM;
	};
	// 🔴 判定用の PE を 1 体置く（亜空間の湧きと同じ作法 = 真実源を二重に持たない）
	auto MakeJudgeMob = [&](const TCHAR* Key, const FVector& At) -> AXGearMob*
	{
		const FTransform Tf(FRotator::ZeroRotator, At);
		AXGearMob* M = GetWorld()->SpawnActorDeferred<AXGearMob>(
			AXGearMob::StaticClass(), Tf, nullptr, nullptr,
			ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
		if (M)
		{
			M->ModelKey = Key;
			M->FinishSpawning(Tf);
			FVector L2 = At;
			M->RespecModel(Key, &L2);
		}
		return M;
	};
	// ══════ 🔴 v173: 候補の着せ替え（EVO の入れ替え機構をそのまま呼ぶ）══════
	//   🔴 2 つ作らない。確認部屋のボタンは**既存の入れ替え**を呼ぶだけ。
	// 🔴 v189 §1: **この門は switch より前にある**。開始演出を case 7 に足したとき、
	//   ここが E >= 7 のままだったので case 7 に**到達しなかった**
	//   （ボタンは出て、ラベルも描かれ、押せるのに何も起きない = v188 の型。
	//     「確認部屋のボタン（押して出る）」ゲートが 🔴 開始演出 で捕まえた）。
	//   → 候補の開始番号を 8 へずらす（XGearPracExtraN も 8 + に合わせてある）。
	if (E >= 10)   // 🔴 v191: 金と並置を 8 に入れたぶんずらす → 🔴 v198: RELIC を 9 に入れたぶんさらにずらす
	{
		extern int32 XGearEvoCandN();
		extern FString XGearEvoCandFile(int32);
		extern FString XGearEvoCandColor(int32);
		extern int32 XGearEvoCandStage(int32);
		extern bool XGearEvoCandAdopted(int32);
		const int32 Ci = E - 10;   // v198
		if (Me && Ci >= 0 && Ci < XGearEvoCandN())
		{
			const FString CFile = XGearEvoCandFile(Ci);
			const FString CColor = XGearEvoCandColor(Ci);
			const int32 CStage = XGearEvoCandStage(Ci);
			const bool bAdopted = XGearEvoCandAdopted(Ci);
			// 🔴 段をまたいだ入れ替えで z が動かないことを測る（飛ぶ・沈む・回るの検出）
			const FVector Z0 = Me->GetActorLocation();
			const FRotator R0 = Me->GetActorRotation();
			Me->EvoStage = FMath::Clamp(CStage, 1, 3);
			const bool bSwapped = Me->ApplyEvoModel(CFile, CColor);
			const FVector Z1 = Me->GetActorLocation();
			const FRotator R1 = Me->GetActorRotation();
			if (!EvoCandTally.IsValidIndex(Ci)) { EvoCandTally.SetNumZeroed(XGearEvoCandN()); }
			if (EvoCandTally.IsValidIndex(Ci)) { ++EvoCandTally[Ci]; }
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVO-SWAP] %s（%s / 段%d / %s）｜ z %.1f → %.1f cm（**Δ%+.1f**）"
			            " ｜ 回転 Δ(%.1f, %.1f, %.1f) %s"),
			       *CFile, *CColor, CStage,
			       bAdopted ? TEXT("採用") : TEXT("候補"),
			       Z0.Z, Z1.Z, Z1.Z - Z0.Z,
			       R1.Pitch - R0.Pitch, R1.Yaw - R0.Yaw, R1.Roll - R0.Roll,
			       // 🔴 差し替えが**起きていない**なら「動かなかった」は意味を持たない。
			       //   何も起きていないのに ✅ を出すのは空振りの合格（docs/56 §5.49）。
			       !bSwapped
			           ? TEXT("🔴 **未測定**（差し替えが起きていない = uasset 不在）")
			           : ((FMath::Abs(Z1.Z - Z0.Z) < 1.f
			               && FMath::Abs(R1.Pitch - R0.Pitch) < 1.f
			               && FMath::Abs(R1.Roll - R0.Roll) < 1.f)
			                  ? TEXT("✅ 飛ばない・沈まない・回らない")
			                  : TEXT("🔴 FAIL 入れ替えで動いた")));
		}
		return;
	}
	switch (E)
	{
	case 0:
		PracticeOpenRift();
		break;

	case 1:   // 中ボス（冠持ち）— 冠の欠片を伴う
	{
		if (AXGearCrownbearer* Old = CrownBoss.Get()) { Old->Destroy(); }
		CrownBoss = AXGearCrownbearer::Spawn(GetWorld(), Ahead);
		int32 NSh = 0;
		for (TActorIterator<AXGearKingOrb> It(GetWorld()); It; ++It)
		{
			if (It->IsShard()) { ++NSh; }      // 🔴 v140: 王の宝珠と混ぜない（docs/61）
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRACTICE] 中ボス（冠持ち）を出した ｜ 冠の欠片 **%d 個**"
		            "（%d 発で 1 つ剥がれる）"), NSh, V73::CrownShardHp);
		break;
	}

	case 2:   // ルナ・マータ — 視線に捕まった状態を作る（🔴 v143: 宝珠を外して繰り上げ）
	{
		if (AXGearLunaMater* Old = Luna.Get()) { Old->Dismiss(TEXT("確認部屋で出し直し")); }
		Luna = nullptr;
		if (Me)
		{
			// 🔴 v188 §1（docs/66 §7 = 確認部屋から判定できること）:
			//   旧: 自機を標的にして呼ぶ（= 執行の予行）
			//   新: **1 位に付く標識**。1 回押すと「1 位にルナが付く」、
			//       もう 1 回押すと**別の機体を 1 位にして**「ルナが泳いで移る」を作る。
			//       = Ric が部屋で「付いているか」「入れ替わりが読めるか」を両方見られる。
			// 🔴 **「1 位」を部屋側で定義し直さない**（§5.28 = 真実源を二重に持たない）。
			//   初版は部屋で独自に最高得点を探し、製品 TickLunaLeader とは
			//   **別の答え**を出していた（実測: 部屋 = XGearPawn_4 45 点 /
			//   製品 = XGearPawn_0 0 点）。差は `bSessionFrozen` —
			//   部屋では試合側の機体が凍結されており、製品はそれを 1 位に数えない。
			//   結果、ボタンは「1 位は 45 点の誰某」と表示しながら**何も出さなかった**
			//   （v188 のゲートが「押して出る」で不合格を出した = 計器が仕事をした）。
			//   → 部屋は**候補を作る**だけにし、1 位の判定は製品に任せて**読み返す**。
			TArray<AXGearPawn*> Cand;   // 製品が 1 位候補に数えるもの（= 生存かつ非凍結）
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				if (*It && !It->IsDying() && !It->bSessionFrozen) { Cand.Add(*It); }
			}
			AXGearPawn* Prev = LunaLeader.Get();
			if (PracLunaPress++ % 2 == 1)
			{
				// 1 位を**他の機体へ渡す**（得点を動かすのは部屋の中だけ = 経済に触らない）
				AXGearPawn* Other = nullptr;
				for (AXGearPawn* C : Cand)
				{
					if (C != Prev) { Other = C; break; }
				}
				// 🔴 部屋は試合側の機体が凍結されているので、候補が自機 1 機しか居ない
				//   （実測「候補 1 機」）= このままでは**入れ替わりを部屋で判定できない**。
				//   → 凍結された 1 機を**相手役として解凍する**（部屋の中だけの操作）。
				//     凍結を外すのは「候補に入れる」ためで、1 位の判定規則は変えていない。
				if (!Other)
				{
					for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
					{
						if (*It && *It != Prev && !It->IsDying() && It->bSessionFrozen)
						{
							It->bSessionFrozen = false;
							Other = *It;
							UE_LOG(LogTemp, Warning,
							       TEXT("[PRACTICE] 相手役に %s を解凍した"
							            "（部屋では試合側が凍結 = 候補が自機だけになるため）"),
							       *Other->GetName());
							break;
						}
					}
				}
				if (Other && Prev)
				{
					Other->Score = Prev->Score + 50.f;
					UE_LOG(LogTemp, Warning,
					       TEXT("[PRACTICE] 1 位を入れ替えます: %s(%.0f 点) → **%s(%.0f 点)**"
					            " — ルナが泳いで移るのを見てください（消えて湧き直したら不合格）"),
					       *Prev->GetName(), Prev->Score, *Other->GetName(), Other->Score);
				}
				else
				{
					// 🔴 空振りを合格にしない（docs/56 類型 D）
					UE_LOG(LogTemp, Error,
					       TEXT("[PRACTICE] 🔴 入れ替え相手が居ない（非凍結の機体が %d 機）"
					            " → **入れ替わりは判定できません**"), Cand.Num());
				}
			}
			else if (Me && Me->Score <= 0.f)
			{
				// 🔴 部屋は得点 0 で始まる = 製品の目には「1 位が居ない」。
				//   押しても何も出ないので、まず**1 位を作る**（自機に与える）。
				Me->Score = 100.f;
				UE_LOG(LogTemp, Warning,
				       TEXT("[PRACTICE] 部屋は全員 0 点なので自機を 100 点にした"
				            "（1 位が居ないと標識は付かない = 仕様どおり）"));
			}
			// 🔴 押したその場で出す。ただし**別経路で湧かせない**（§5.32）:
			//   Summon を直に呼ばず、製品の TickLunaLeader を**今すぐ**評価させる。
			//   ボタンの観測量（AXGearLunaMater の個数）は押した直後に測られるので、
			//   0.5s の間引きを待つと「押して何も起きない」と判定される。
			LunaLeaderT = 0.f;
			TickLunaLeader(0.f);
			// 🔴 表示は**製品が決めた 1 位**を読み返す（自前の答えを表示しない）
			if (AXGearPawn* Now = LunaLeader.Get())
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[PRACTICE] ルナ・マータ = **1 位の標識**（執行しない / docs/72 §3）｜"
				            "いまの 1 位 = %s（%.0f 点 / 候補 %d 機）｜"
				            "もう 1 度押すと 1 位が入れ替わります"),
				       *Now->GetName(), Now->Score, Cand.Num());
			}
			else
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[PRACTICE] 🔴 標識が付かなかった（候補 %d 機）"), Cand.Num());
			}
			LunaDeathCensus(TEXT("確認部屋"));
			LunaReadTable(TEXT("確認部屋"));
		}
		break;
	}

	// 🔴 v189 §1（docs/66 §7）: 開始演出をもう一度開く。
	//   別経路で作らない — **製品の TickStartRifts をもう一度走らせる**だけ（§5.32）。
	case 7:
	{
		for (UProceduralMeshComponent* M : StartRiftTear) { if (M) { M->DestroyComponent(); } }
		for (UProceduralMeshComponent* M : StartRiftRim) { if (M) { M->DestroyComponent(); } }
		for (UPointLightComponent* L : StartRiftLights) { if (L) { L->DestroyComponent(); } }
		StartRiftTear.Reset(); StartRiftRim.Reset(); StartRiftLights.Reset();
		bStartRiftDone = false;
		StartRiftPhase = 0;
		StartRiftOpenK = 0.f;
		// 🔴 v192 §2: 部屋での再生は**ロードと重ならない窓**で測れる。
		//   押すたびに床の計器を巻き戻して、その回だけの窓を測り直す。
		StartRiftWorstDt = 0.f;
		StartRiftFrameN = 0;
		StartRiftArtifactN = 0;
		StartRiftFloorT = 0.f;
		bStartRiftFloorDone = false;
		// 🔴 v193 §2: **本試合と同じ条件**（自分の口の中に居る）を部屋で作る。
		//   配置そのものは試合と同じ関数・同じ相対位置（Gears[i] の足元）で、
		//   部屋専用の配置は書いていない（§5.28）。違っていたのは**測る時刻**:
		//   口は足元に開くが、自機が走り去ると距離が 0.8m → 6.0m へ伸び、
		//   案A を切っても框に入ってしまう（v192 実測）。
		//   → 演出の尺のあいだ自機を留め、**足元 0.8m のまま**撮れるようにする。
		// 🔴 v195 追記 §2: 留めるのは製品の StartHold（TickStartRifts の中・全機）に一本化。
		//   ここに DebugHoldAt を置くと部屋だけ別の条件（10.8s・自機のみ）になる（別の条件で合格を流用しない）。
		TickStartRifts(0.f);   // 同じ tick で開く（押した直後の観測量が動く）
		// 🔴 v195 §2: 注視カメラ（案A）は TickStartRifts が口を開く行で呼ぶ（本試合と同じ 1 本）。
		//   v192〜v194 はここにだけ分岐があった = 部屋と試合で別の実装になる入口だったので消した。
		// 🔴 観測量は「押した回数」ではなく「**口が開いた**回数」。
		//   押した回数で数えると、0 口でもボタンのゲートが通ってしまう（在る ≠ 効く / 類型 B）。
		//   実際に初版はそれで ✅ になり、ログだけが「口 0 個」と言っていた。
		if (StartRiftTear.Num() > 0) { ++StartRiftPlayCount; }
		if (StartRiftTear.Num() > 0)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[PRACTICE] 開始演出を再生（成功 %d 回目）— 口 **%d 個**（機体数の実数から）"),
			       StartRiftPlayCount, StartRiftTear.Num());
		}
		else
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[PRACTICE] 🔴 開始演出が **0 口** = 開いていない（押しても出ていない）"));
		}
		break;
	}

	// 🔴 v191 §1（案A）: tempest を**別の機体に着せて**金 SENTRY と横に並べる。
	//   自機を被写体にすると、チェイスカメラ至近でバウンズの隅が裏に回り
	//   被写体矩形が reliable=0 になる（v190 実測 0/10 枚）。だから**自機は使わない**。
	//   並置は判定コンソールと同じ RowAt（框を固定 = 毎回同じ絵で比べられる）。
	case 8:
	{
		// 🔴 v192 §1（Ric 指示）: **PE を動かさない。**
		//   v191 は spawn 直後に SetActorLocation で押さえたが、PE 側の配置ロジックが
		//   その後に走って上書きし、金が框の外（投影 x=-1077）へ出ていた。
		//   → 順序を**逆**にする: 金を出して**放っておき**、配置が落ち着いてから
		//     実座標を読み、その 3m 横へ tempest の機体を置く。
		//   ここでは金を出すだけ。並べるのは GoldPairPendingT 秒後（下の Tick）。
		AXGearMob* Gd = MakeJudgeMob(TEXT("MON_PRISM_SENTRY"), Ahead);
		if (!Gd)
		{
			UE_LOG(LogTemp, Error, TEXT("[PRACTICE] 🔴 金 SENTRY を出せなかった"));
			break;
		}
		Gd->SetPrize(EXGearPrize::Gold, true);
		GoldPairMob = Gd;
		GoldPairPendingT = 1.5f;   // 配置ロジックが落ち着くのを待つ
		GoldPairKey = GXGearPracGear.IsEmpty() ? TEXT("TEMPEST1") : GXGearPracGear;
		if (Me) { Me->DebugHoldAt(Base, 60.f); }   // 静止した比較なので自機を留める
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRACTICE] 金 SENTRY を出した → **%.1fs 後**に実座標を読んで %s を横へ置く"
		            "（🔴 PE は動かさない / v191 の上書きの是正）"),
		       GoldPairPendingT, *GoldPairKey);
		break;
	}

	// ══════ 🔴 v198 §1: #13「RELIC を出す」（許可制 = 部屋で判定 → 本試合は xgear.Relic）══════
	case 9:
		PracticeSpawnRelic(Me);
		break;

	// ══════ 🔴 v168 §1: 判定コンソール（Ric が確認部屋で判定 → 合格 → 本試合へ）══════
	case 3:
	{
		// 🔴 v169 §1: **金 SENTRY と 通常 PE** の比較（銀は廃止 = docs/73 §6.2）。
		//   🔴 非 SENTRY に金色は付けない（何度も伝えられている）。
		//   左 = 通常 PE（非 SENTRY・等級なし）/ 右 = 金 SENTRY（×3）
		{
			AXGearMob* Nm = MakeJudgeMob(TEXT("MON_CRYSTAL_SPIDER"), RowAt(0, 2));
			AXGearMob* Gd = MakeJudgeMob(TEXT("MON_PRISM_SENTRY"), RowAt(1, 2));
			if (Gd) { Gd->SetPrize(EXGearPrize::Gold, true); }
			++PracJudgeTally[0];
			// 🔴 両側: 金は SENTRY のみ / 非 SENTRY に金色が付かないこと
			UE_LOG(LogTemp, Warning,
			       TEXT("[PRAC-JUDGE] 通常 PE と 金 SENTRY を並置（**左=通常(%s)/右=金SENTRY(×3)**）"
			            " ｜ 両側: SENTRY の金 **%d**（1 が条件）/ 非 SENTRY の金 **%d**（0 が条件）%s"),
			       Nm ? *Nm->ModelKey : TEXT("?"),
			       (Gd && Gd->IsGolden()) ? 1 : 0, (Nm && Nm->IsGolden()) ? 1 : 0,
			       ((Gd && Gd->IsGolden()) && !(Nm && Nm->IsGolden()))
			           ? TEXT("✅") : TEXT("🔴 FAIL"));
		}
		break;
	}
	case 4:
	{
		// (b) 機体を並べる — 色で誰が誰か分かるか
		//   🔴 新しく湧かせない。**部屋に居る機体をそのまま並べる**（実物で判定する）。
		//   🔴 件数は登録簿ではなく**実在数**から出す（在る数で判定する）。
		TArray<AXGearPawn*> Ps;
		for (TActorIterator<AXGearPawn> Pi(GetWorld()); Pi; ++Pi)
		{
			if (*Pi && !Pi->IsPlayerControlled()) { Ps.Add(*Pi); }
		}
		// 🔴 v169 §2: `xgear.JudgeReverse 1` で**並び順だけ**を逆にする（1 変数）。
		//   色が原因なら白飛びは機体について回り、位置が原因なら場所に残る。
		extern int32 GXGearJudgeReverse;
		for (int32 i = 0; i < Ps.Num(); ++i)
		{
			const int32 Slot = (GXGearJudgeReverse != 0) ? (Ps.Num() - 1 - i) : i;
			Ps[i]->SetActorLocation(RowAt(Slot, Ps.Num()), false, nullptr,
			                        ETeleportType::TeleportPhysics);
			Ps[i]->bSessionFrozen = true;
		}
		++PracJudgeTally[1];
		// 🔴 v169 §2: **空間を二分する** — 白飛びは「色で決まる」か「位置で決まる」か。
		//   並べ方を 2 通り（既定順 / 逆順）出して、白く飛ぶ機体が
		//   **同じ profile について回る**のか **同じ場所に居座る**のかを見る。
		//   毎回同じ機体 → その機体の光の構成 ／ 毎回違う機体 → 位置・露出。
		//   🔴 1 ランで半分に割れる。容疑を並べる前にこれをやる。
		// 🔴 v168 §3: **画面に出た色**を測るために、各機の画面座標を出す。
		//   割り当て色ではなく**描画後**を測る（割り当て 9 に対し画面 5 しか届いていない）。
		if (APlayerController* PC3 = GetWorld()->GetFirstPlayerController())
		{
			extern int32 GXGearJudgeReverse;
			for (int32 i = 0; i < Ps.Num(); ++i)
			{
				FVector2D SP;
				const bool bOk = PC3->ProjectWorldLocationToScreen(
					Ps[i]->GetActorLocation() + FVector(0, 0, 25.f), SP);
				// 🔴 v170 §3: **足元の光だまり**の画面座標も出す（胴体はほぼ黒で測れない）。
				//   識別色は UnderGlow が地面に落とす光に出る。
				//   ⚠ バルーンは現行 9 機に**存在しない**（新モデル側の部位）ので採れない。
				FVector2D SPf;
				const bool bOkF = PC3->ProjectWorldLocationToScreen(
					Ps[i]->GetActorLocation() - FVector(0, 0, 60.f), SPf);
				UE_LOG(LogTemp, Warning,
				       TEXT("[PRAC-PX] 機体%d profile=%d 胴体(%.0f, %.0f) 足元(%.0f, %.0f) %s"
				            " ｜ 割当色 %s"),
				       i, Ps[i]->ProfileIdx, SP.X, SP.Y, SPf.X, SPf.Y,
				       (bOk && bOkF) ? TEXT("框内") : TEXT("🔴 框外"),
				       *XGearGearHue(Ps[i]->ProfileIdx).ToString());
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRAC-JUDGE] 機体を並置: **%d 機**（自機を除く / 登録簿 %d）"
		            " ｜ 🔴 自機の識別色（他者から見える色）= %s"),
		       Ps.Num(), XGearProfiles::Num(),
		       Me ? *XGearGearHue(Me->ProfileIdx).ToString() : TEXT("?"));
		break;
	}
	case 5:
	case 6:
	{
		// (c)(d) 噴出 / 散布を単体で（連打できる = 1 回 1 体）
		const bool bSpout = (E == 5);
		if (AXGearMob* M = MakeJudgeMob(TEXT("MON_PRISM_SENTRY"), Ahead))
		{
			M->SetPrize(EXGearPrize::Gold, true);
			const FVector Out = (Ahead - Base).GetSafeNormal2D();
			M->BeginEmerge(Out.IsNearlyZero() ? FVector(1, 0, 0) : Out, bSpout);
			++PracJudgeTally[bSpout ? 2 : 3];
			UE_LOG(LogTemp, Warning,
			       TEXT("[PRAC-JUDGE] **%s** を 1 体（連打可）｜ 初速 上%.0f/横≤%.0f m/s"
			            " ・重力×%.1f・跳ね %d 回 ・意思 ±%.0f°/%.0f〜%.0fm/%.1fs"),
			       bSpout ? TEXT("噴出") : TEXT("散布"),
			       V134::EmergeSpoutUpMps, V134::EmergeSpoutOutMps,
			       V134::EmergeGravityMul, V134::EmergeBounceMax,
			       V134::EmergeBiasDeg, V134::EmergeStepMinM, V134::EmergeStepMaxM,
			       V134::EmergeHasteSec);
		}
		break;
	}
	default:
		UE_LOG(LogTemp, Error, TEXT("[PRACTICE] 🔴 未定義の追加品目 %d"), E);
		break;
	}
}

// 🔴 v142 §1: 波の上限を**王の刻の長さから導く**（べた書きしない）。
//   口が開いた時刻から試合終了までのうち、**最終波が回収される猶予**を引いた
//   範囲にしか波を出さない。終了間際に湧いた PE は誰も取れないので、
//   「出したが回収されない波」は**出さないのが正しい**。
//   ⚪ 時間構造（6:00 / 9:00 / preset 0）が変わっても自動で追従する
//      — docs/56 §4「検査側に時刻を書き写さない」の実装版。
// 🔴 v143 §0: **総流量を窓の長さに比例させない**。
//   波数が減った分だけ 1 波あたりを増やして、総量を目標へ寄せる。
int32 AXGearF1GameMode::RiftWaveNEff() const
{
	const int32 Cap = RiftWaveCap();
	if (Cap <= 0) { return 0; }
	return FMath::Max(1, FMath::DivideAndRoundUp(V134::RiftTotalTarget, Cap));
}

int32 AXGearF1GameMode::RiftWaveCap() const
{
	const float Remain = SessionLimitSec() - RiftOpenedAtSec - V134::RiftHarvestSec;
	if (Remain < 0.f) { return 0; }
	const int32 N = 1 + FMath::FloorToInt(Remain / FMath::Max(1.f, V134::RiftWaveSec));
	return FMath::Clamp(N, 0, V134::RiftWaveHardMax);
}

// 🔴 v137 / docs/56 §5.13: **確認部屋から亜空間を開く**。
//   王の刻を待たずに「開く → PE が影として出る → 閉じる」を何度でも見られる。
//   ⚪ 試合側の挙動には触れない（部屋かどうかで中心の決め方だけが変わる）。
void AXGearF1GameMode::PracticeOpenRift()
{
	bPracRift = true;
	// 開き直す（連打できる = Ric が何度でも見られる）
	bRiftOpen = false;
	RiftWaveN = 0;
	RiftWaveT = 0.f;
	RiftPhase = 0;
	RiftPhaseT = 0.f;
	UE_LOG(LogTemp, Warning,
	       TEXT("[PRACTICE] 亜空間を開く（王の刻を待たない / 自機の正面 14m）"));
}

// ======== 🔴 v134 / docs/67 §3.3: 猛攻 ==========================================
//   🔴 **攻撃そのものでは死なない。** 与えるのは**揺れ（v131）とデバフ**だけで、
//      HP は 1 も削らない。動けなくなった機体が既存の経路（視線 8s → 執行）で執行される。
//      = 猛攻は**執行への導線**であって死因ではない（docs/67 §0 / docs/02 §6.0）。
void AXGearF1GameMode::TickKingOnslaught(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickKingOnslaught");
	using namespace XGearTuning;
	if (!bV62KingDone || bV62KingReturned || !KingBoss.IsValid()) { return; }
	const float T = SessionTime();
	if (T < KingDoneAtSec + V134::OnslaughtFromSec) { return; }
	OnslaughtT -= Dt;
	if (OnslaughtT > 0.f) { return; }
	OnslaughtT = V134::OnslaughtIntervalSec;

	const FVector C = KingBoss.IsValid() ? KingBoss->GetActorLocation() : RiftCenterW;
	int32 NHit = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsDying() || P->IsImmune()) { continue; }
		const float D = FVector::Dist2D(P->GetActorLocation(), C) / M2CM;
		if (D > V134::OnslaughtRadiusM) { continue; }
		// 🔴 HP は触らない。**揺れ + 減速**のみ（v131 の語彙を使う）。
		P->ApplyImpactShake(int32(V131::EImpact::Semtex),
		                    (P->GetActorLocation() - C), TEXT("王の猛攻"));
		P->ApplyTurfSlow(V134::OnslaughtSlowMul, V134::OnslaughtSlowSec, TEXT("王の猛攻"));
		++NHit;
		++OnslaughtHits;
	}
	if (NHit > 0)
	{
		XGearData::FRec(TEXT("onslaught"))
			.Add(TEXT("t"), T).Add(TEXT("hit"), NHit)
			.Add(TEXT("total"), OnslaughtHits)
			.Add(TEXT("hpdelta"), 0.f)   // 🔴 HP は常に 0（反例の一次情報）
			.Emit();
	}
}

void AXGearF1GameMode::KingBanish()
{
	int32 NPe = 0, NGuard = 0;
	int32 NKept = 0;   // 🔴 v146 §1: **残した数**（両側を測る = §3-M）
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (!M || M->MobState == EMobState::Dead) { continue; }
		if (M->bKingOrbReward || M->IsLevitating()) { continue; }   // 王の獲物・輸送中は残す
		// ══════ 🔴 v146 §0 裁定: **王の刻が始まる前から居た個体だけ**を掃く ══════
		//   v145 の漏斗が名指しした: この掃討が亜空間の 48 体を**全部**消していた。
		//   🔴 可変のタグで除外しない（タグは落ちる = §5.28）。
		//      **誕生時刻は不変**なので偽れない。全個体が BeginPlay で必ず持つ。
		//   ⚪ 意味も通る: 亜空間は**王が開けた穴**なので、王が自分で消すのは筋が通らない。
		if (M->BornAtSec >= 0.0 && M->BornAtSec >= KingHourBeganAtSec)
		{
			++NKept;
			continue;
		}
		// 🔴 v161 §1: **掃かれる個体の 2 つの数を、掃く瞬間に出す**（§5.29）。
		//   v146 は「誕生時刻は不変なので偽れない」と書いたが、**比べている相手**が
		//   正しいかは測っていなかった。どちらが原因かは推測しない = 両方印字する。
		// 🔴 v161: 上限 12 を**初回の掃討（場を空にする正常動作）に食われて**
		//   測りたい亜空間の個体が 1 件も出なかった。件数で絞るのではなく
		//   **対象で絞る**（= 出方を踏んだ個体 = 亜空間から出た個体だけ）。
		extern int32 GXGearEmergeDiag;
		if (bKingReign && M->bDiagEmergeEver && GXGearEmergeDiag != 0)
		{
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[SWEEP-WHY] 🔴 掃く %s（%s）BornAtSec=%.4f / 境界=%.4f / 差=%+.4f"
				            " ｜ 出方=%s 残%.2fs ｜ 判定=%s"),
				       *M->GetName(), *M->ModelKey, M->BornAtSec,
				       KingHourBeganAtSec, M->BornAtSec - KingHourBeganAtSec,
				       M->EmergeT > 0.f ? (M->bEmergeSpout ? TEXT("噴出") : TEXT("這い出る"))
				                        : TEXT("出方なし"),
				       FMath::Max(0.f, M->EmergeT),
				       (M->BornAtSec < 0.0) ? TEXT("🔴 **誕生時刻が未設定(-1)**")
				                            : TEXT("🔴 **境界より前に生まれたと判定**"));
			}
		}
		AXGearShardBurst::SpawnBurst(GetWorld(), M->GetActorLocation() + FVector(0, 0, 80.f),
		                             FLinearColor(1.4f, 1.9f, 2.4f), 0.4f);
		M->FunnelGone(TEXT("王の降臨の退去"));   // 🔴 v145 §1 ⑧
		M->Destroy();
		++NPe;
	}
	// 🔴 Guardian = AXGearWarden（AXGearMob とは別クラス = 前回の掃討漏れ）。隠す + 挙動/判定を止める。
	for (TActorIterator<AXGearWarden> Wi(GetWorld()); Wi; ++Wi)
	{
		AXGearWarden* W = *Wi;
		if (!W || W->IsHidden()) { continue; }
		AXGearShardBurst::SpawnBurst(GetWorld(), W->GetActorLocation() + FVector(0, 0, 120.f),
		                             FLinearColor(1.4f, 1.9f, 2.4f), 0.6f);
		W->SetActorHiddenInGame(true);
		W->SetActorEnableCollision(false);
		W->SetActorTickEnabled(false);   // 巡回/執行を止める = 光になって消える
		++NGuard;
	}
	if (AXGearLunaMater* L = Luna.Get()) { L->Dismiss(TEXT("王の降臨（Luna 退去）")); Luna = nullptr; }
	// 🔴 v146 §1 / docs/56 §3-M: **両側を出す**。
	//   「消えなくなった」だけを見ると、掃討を丸ごと殺しても合格してしまう。
	//   消した数（刻の前から居た個体）と 残した数（刻以降に生まれた個体）を**並べる**。
	// 🔴 v146: 掃討は**毎 Tick 走っている**（v145 の 48/48 全滅の機構）。
	//   そのまま毎回ログすると 5,700 行の雑音になるので、**変化したときだけ**出す。
	static int32 LastSwept = -1, LastKept = -1;
	const bool bChanged = (NPe != LastSwept) || (NKept != LastKept);
	LastSwept = NPe; LastKept = NKept;
	if (bChanged)
	UE_LOG(LogTemp, Warning,
	       TEXT("[SWEEP] 🔴 両側: **消した %d 体**（王の刻の前から居た）/ **残した %d 体**（刻以降に誕生）"
	            " ｜ 境界 t=%.0fs（誕生時刻で判定 = 可変タグではない）"),
	       NPe, NKept, KingHourBeganAtSec);
	if (bChanged)
	{
		XGearData::FRec(TEXT("sweep"))
			.Add(TEXT("swept"), NPe).Add(TEXT("kept"), NKept)
			.Add(TEXT("boundary"), float(KingHourBeganAtSec)).Emit();
	}
	if (NPe > 0 || NGuard > 0)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] 退去: PE %d + Guardian(Warden) %d が光になって消える + Luna 退去（治世 = 場は空）"),
		       NPe, NGuard);
	}
}

// 🔴 v62 §3（docs/58）: 時刻 → 封鎖半径。4:00 出現 → 3 段（各 20s・先頭 5s は予告で縮まない）→ 5:00 最小。
float AXGearF1GameMode::RingRadiusAt(float T) const
{
	if (T < V62R::RingStartSec) { return -1.f; }
	if (T >= V62R::RingFixSec) { return V62R::RingMinRM; }
	const float StageLen = (V62R::RingFixSec - V62R::RingStartSec) / float(V62R::RingStages);
	const float Into = T - V62R::RingStartSec;
	const int32 Stage = FMath::Clamp(int32(Into / StageLen), 0, V62R::RingStages - 1);
	const float StageT = Into - float(Stage) * StageLen;
	const float RPrev = FMath::Lerp(V62R::RingStartRM, V62R::RingMinRM, float(Stage) / float(V62R::RingStages));
	const float RTarget =
		FMath::Lerp(V62R::RingStartRM, V62R::RingMinRM, float(Stage + 1) / float(V62R::RingStages));
	if (StageT < V62R::RingTelegraphS) { return RPrev; }   // 予告中は縮まない（5s の警告）
	const float K = (StageT - V62R::RingTelegraphS) / (StageLen - V62R::RingTelegraphS);
	return FMath::Lerp(RPrev, RTarget, FMath::Clamp(K, 0.f, 1.f));
}

void AXGearF1GameMode::TickRingClosure(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickRingClosure");
	if (GXGearRingClosure == 0) { return; }    // 🔴 v62-7: §3 全撤廃（既定）= リング/カーテン/減衰を出さない
	if (GXGearMatchPreset == 0) { return; }   // 旧 8 分に外縁封鎖はない
	const float T = SessionTime();
	const float R = RingRadiusAt(T);
	if (R < 0.f) { return; }   // 4:00 前
	if (!bRingActive)
	{
		bRingActive = true;
		FVector Center(0.f, 0.f, 0.f);
		{
			FHitResult H;
			FCollisionObjectQueryParams OQ(ECC_WorldStatic);
			FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearRingGround), false, this);
			if (GetWorld()->LineTraceSingleByObjectType(
					H, FVector(0, 0, 20000.f), FVector(0, 0, -20000.f), OQ, QP))
			{
				Center.Z = H.ImpactPoint.Z;
			}
		}
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AActor* Wall = GetWorld()->SpawnActor<AActor>(
				AActor::StaticClass(), Center, FRotator::ZeroRotator, SP))
		{
			USceneComponent* Root = NewObject<USceneComponent>(Wall, TEXT("RingRoot"));
			Wall->SetRootComponent(Root);
			Root->RegisterComponent();
			UStaticMeshComponent* Cyl = NewObject<UStaticMeshComponent>(Wall, TEXT("RingWall"));
			Cyl->SetupAttachment(Root);
			Cyl->RegisterComponent();
			if (UStaticMesh* C = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
			{
				Cyl->SetStaticMesh(C);
			}
			Cyl->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Cyl->SetCastShadow(false);
			if (UMaterialInstanceDynamic* Mid =
			        XGearMakeGlowMid(Wall, FLinearColor(1.6f, 0.4f, 2.4f), V62R::RingWallGlowK))
			{
				Cyl->SetMaterial(0, Mid);
				RingWallMid = Mid;
			}
			RingWall = Wall;
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[RING] 🔴 外縁封鎖リング出現 t=%.0fs 半径 %.0fm（3 段で縮小 → 5:00 最小 %.0fm → 王の降臨）"),
		       T, R, V62R::RingMinRM);
		Announce(2, TEXT("外縁が封鎖され始めた"));
	}
	RingRadiusM = R;
	// 光の壁の追従（半径 R = Cylinder 直径 2R・地面から高さ RingWallHM で立ち上げる）
	if (AActor* Wall = RingWall.Get())
	{
		if (UStaticMeshComponent* Cyl = Wall->FindComponentByClass<UStaticMeshComponent>())
		{
			const float ScaleXY = R * 2.f;   // Cylinder native 径 1m → 直径 2R m = 半径 R m
			Cyl->SetWorldScale3D(FVector(ScaleXY, ScaleXY, V62R::RingWallHM));
			const FVector L = Wall->GetActorLocation();
			Cyl->SetWorldLocation(FVector(L.X, L.Y, L.Z + V62R::RingWallHM * 0.5f * M2CM));
		}
		// 予告の脈動（各段の先頭 5s = 縮小予告）
		if (RingWallMid.IsValid())
		{
			const float StageLen = (V62R::RingFixSec - V62R::RingStartSec) / float(V62R::RingStages);
			const float StageT = FMath::Fmod(T - V62R::RingStartSec, StageLen);
			const bool bTelegraph = (T < V62R::RingFixSec) && (StageT < V62R::RingTelegraphS);
			const float P = bTelegraph ? (0.55f + 0.6f * FMath::Abs(FMath::Sin(T * 6.f))) : 1.f;
			RingWallMid->SetVectorParameterValue(
				TEXT("GlowColor"), FLinearColor(1.6f, 0.4f, 2.4f) * V62R::RingWallGlowK * P);
		}
	}
	// 外側の機体: RPM 急減衰（= 失速 → 執行の既存導線。死の経路は執行のみ = 不変）
	const FVector Center = RingWall.IsValid() ? RingWall->GetActorLocation() : FVector::ZeroVector;
	int32 NOut = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsDying()) { continue; }
		const float DM = FVector::Dist2D(P->GetActorLocation(), Center) / M2CM;
		if (DM > RingRadiusM)
		{
			P->ApplyRpmShock(V62R::RingRpmShockPS * Dt);   // 場所が殺す（HP は削らない = 執行のみ）
			++NOut;
		}
	}
	const float StageLen = (V62R::RingFixSec - V62R::RingStartSec) / float(V62R::RingStages);
	const int32 Stage = FMath::Clamp(int32((T - V62R::RingStartSec) / StageLen), 0, V62R::RingStages - 1);
	if (Stage != RingStageLogged && T < V62R::RingFixSec)
	{
		RingStageLogged = Stage;
		UE_LOG(LogTemp, Warning,
		       TEXT("[RING] 段 %d/%d 半径 %.0fm（外側 %d 機が RPM 急減衰 = 場所が殺す・壁は光で読める）"),
		       Stage + 1, V62R::RingStages, R, NOut);
	}
}

void AXGearF1GameMode::TickActivePE(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickActivePE");
	if (!GXGearMatchPreset || IsSessionEnded())
	{
		return;
	}
	const float T = SessionTime();
	if (T < V52::ActiveFromSec)   // 第二幕（1:30）から
	{
		return;
	}
	LoadActivePERegistry();
	if (ActivePEDefs.Num() == 0)
	{
		return;
	}
	ActiveCheckT -= Dt;
	if (ActiveCheckT > 0.f)
	{
		return;
	}
	ActiveCheckT = 5.f;
	int32 NLive = 0;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (It->IsActivePE() && It->MobState != EMobState::Dead) { ++NLive; }
	}
	// 🔴 v56.1: **①地上の的 と ②輸送の的 が独立であることの A/B 用スイッチ。**
	//   0 にすると活性 PE が生まれない = ①が 0 になる。
	//   このとき②（捕獲ドローンのバルーン）が**変わらない**ことを示せば、
	//   両者が波及し合わない別エンティティであることの機械証明になる。
	if (GXGearActivePE == 0)
	{
		return;
	}
	// 同時 1〜3 体（幕の進行で増える = 中盤の密度を上げる）
	const int32 Want = FMath::Clamp(
		V52::ActiveMin + int32((T - V52::ActiveFromSec) / 90.f), V52::ActiveMin, V52::ActiveMax);
	if (NLive >= Want)
	{
		return;
	}
	// 通常 PE から 1 体を選んで活性化（新規スポーンを増やさない = 生態の総数は docs/44 のまま）
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (M->IsActivePE() || M->MobState == EMobState::Dead || M->IsLevitating()
		    || M->IsThrall())
		{
			continue;
		}
		const FActivePEDef& D = ActivePEDefs[ActivePickIdx++ % ActivePEDefs.Num()];
		// 🔴 v58 §2（不具合 = 二足にバルーン）: 活性化は**四足 profile + rig 実在**が条件。
		//   v52〜57 は「rig 未取込 → 現行メッシュのまま活性化（的は有効）」で、
		//   二足の元メッシュに的が浮いた。Ric 定義では的 = 四足の沈静 UX 専用なので、
		//   rig が無ければ**活性化そのものをしない**（見た目も的も出さない・🔴 で名指し）。
		if (!D.bQuadrupedTarget)
		{
			return;   // 四足でない profile は的の対象外（この版では活性化しない）
		}
		const FString SkP = FString::Printf(
			TEXT("/Game/XGear/AI/%s/skel/SK_%s.SK_%s"), *D.Key, *D.Key, *D.Key);
		if (!LoadObject<USkeletalMesh>(nullptr, *SkP))
		{
			static bool bRigMissLogged = false;
			if (!bRigMissLogged)
			{
				bRigMissLogged = true;
				UE_LOG(LogTemp, Error,
				       TEXT("[ACTIVE] 🔴 %s の rig 未取込 → 活性化しない（二足へ的を付けない = v58 §2。"
				            "資産が届いたら自動で解禁される）"),
				       *D.Key);
			}
			return;
		}
		M->MakeActivePE(D.Key, D.SpeedMul, D.TargetHM, D.SpanM);
		Announce(2, TEXT("活性個体が現れた"));
		break;
	}
}

void AXGearF1GameMode::TickNests(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickNests");
	if (!GXGearMatchPreset || IsSessionEnded())
	{
		return;
	}
	const float T = SessionTime();
	if (T < 0.f)
	{
		return;
	}
	if (!NestW[0].IsValid())
	{
		int32 Ni = 0;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It && Ni < 3; ++It)
		{
			if (!It->bTerritorial)
			{
				continue;
			}
			NestW[Ni] = *It;
			NestHome[Ni] = It->PatrolCenter;
			// 巣リング光（10_build_f2.py の管轄光）を対にし、巣と一緒に這わせる（= 収斂が読める）
			AActor* BestL = nullptr;
			float BestD = 1e9f;
			for (TActorIterator<APointLight> Li(GetWorld()); Li; ++Li)
			{
				const float D = FVector::Dist2D(Li->GetActorLocation(), It->PatrolCenter) / M2CM;
				if (D < BestD && D < 20.f)
				{
					BestD = D;
					BestL = *Li;
				}
			}
			NestLightA[Ni] = BestL;
			++Ni;
		}
		if (Ni < 3)
		{
			return;   // まだ番人が出ていない
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[NEST] 巣 3 拠点 確定: A(%.0f,%.0f) B(%.0f,%.0f) C(%.0f,%.0f)m（這い出し %.0fs → 統合 %.0fs）"),
		       NestHome[0].X / M2CM, NestHome[0].Y / M2CM, NestHome[1].X / M2CM, NestHome[1].Y / M2CM,
		       NestHome[2].X / M2CM, NestHome[2].Y / M2CM, V49::NestCrawlStartSec, XGearNestMergeSec());
	}
	const float A = FMath::Clamp((T - V49::NestCrawlStartSec)
		/ FMath::Max(1.f, XGearNestMergeSec() - V49::NestCrawlStartSec), 0.f, 1.f);
	if (NestPhase == 0 && A > 0.f)
	{
		NestPhase = 1;
		UE_LOG(LogTemp, Warning,
		       TEXT("[NEST] 🔴 這い出し開始 t=%.0fs（%.0fs かけて中央へ / 巣リングが動くのが見える = 光の言語）"),
		       T, XGearNestMergeSec() - V49::NestCrawlStartSec);
		Announce(1, TEXT("巣が動き始めた — 中央へ"));
	}
	if (NestPhase == 1)
	{
		for (int32 i = 0; i < 3; ++i)
		{
			if (AXGearWarden* W = NestW[i].Get())
			{
				W->PatrolCenter = FVector(NestHome[i].X * (1.f - A), NestHome[i].Y * (1.f - A),
				                          NestHome[i].Z);
				V47ZoneCenters[i] = W->PatrolCenter;
				// 🔴 C-2P（Ric 2026-11-15「巣の光の呼び出しを止める」= REPORT_LC_1 §1.3 の案 A）: 巣の光は「動かせる」設定でない =
				//    この呼び出しは毎フレーム失敗して警告を出すだけだった（PIE: Mobility … has to be 'Movable' = 1 ランに 2.8 万〜4.4 万行・0.8 → 5.1ms）。
				//    光は元から動いていない = 止めても画は同じ。xgear.NestLightMove 1 = 前の呼び出し（陰性対照）
				if (AActor* L = NestLightA[i].Get())
				{
					if (XGearNestLightMoveOn())
					{
						XGEAR_GT_SCOPE("F1GameMode.TickNests.MoveLight");
						L->SetActorLocation(FVector(W->PatrolCenter.X, W->PatrolCenter.Y,
						                            L->GetActorLocation().Z));
					}
					else
					{
						++NestLightSkipN;
					}
				}
			}
		}
		if (A >= 1.f)
		{
			NestPhase = 2;
			XGearSetNestMerged(true);
			for (int32 i = 0; i < 3; ++i)
			{
				if (AXGearWarden* W = NestW[i].Get())
				{
					W->NestPhaseIdx = i;   // 120° セクター分担（壁ではなく網）
				}
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[NEST] 🔴 統合完了 t=%.0fs — 統合巣 r=%.0fm・3 体位相 %.0f° 分担（周期 %.0fs）・湧き %.0f%%"),
			       T, V49::MergedRM, V49::MergedSectorDeg, V49::MergedOrbitSec,
			       V49::MergedShareK * 100.f);
			Announce(1, TEXT("巣がひとつになった"));
			UE_LOG(LogTemp, Warning, TEXT("[NEST] 巣の光: 動かす呼び出しを %d 回 止めた（xgear.NestLightMove %d・光は建てた位置のまま = 元から動いていない）"),
			       NestLightSkipN, XGearNestLightMoveOn() ? 1 : 0);
		}
	}
	// v50.3 §2 検証: PE 最近傍距離の中央値（30s 毎 = before/after 統計の分子）
	NestDistT += Dt;
	if (NestDistT >= 30.f)
	{
		NestDistT = 0.f;
		TArray<FVector> Ps;
		for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
		{
			if (Mi->MobState != EMobState::Dead && !Mi->IsLevitating())
			{
				Ps.Add(Mi->GetActorLocation());
			}
		}
		if (Ps.Num() >= 4)
		{
			TArray<float> NN;
			for (int32 i = 0; i < Ps.Num(); ++i)
			{
				float Best = 1e12f;
				for (int32 j = 0; j < Ps.Num(); ++j)
				{
					if (i != j)
					{
						Best = FMath::Min(Best, float(FVector::Dist2D(Ps[i], Ps[j])));
					}
				}
				NN.Add(Best / M2CM);
			}
			NN.Sort();
			UE_LOG(LogTemp, Log,
			       TEXT("[NEST-DIST] t=%.0fs PE %d 体: 最近傍距離 中央値 %.1fm / p25 %.1f / p75 %.1f（spread=%d）"),
			       SessionTime(), Ps.Num(), NN[NN.Num() / 2], NN[NN.Num() / 4],
			       NN[NN.Num() * 3 / 4], GXGearNestSpread);
		}
	}
	// 時系列ログ（15s）: 中心座標・各番人の巣距離と状態（§8 = 常に周回半径内の検証材料）
	NestLogT += Dt;
	if (NestLogT >= V49::NestLogSec)
	{
		NestLogT = 0.f;
		// v49 §3b: 統合後の**標的分散監査** — 3 基の Target が相異ならば網は閉じていない
		if (NestPhase >= 2)
		{
			const AXGearPawn* Tg[3] = {nullptr, nullptr, nullptr};
			int32 NTg = 0, NDup = 0;
			for (int32 i = 0; i < 3; ++i)
			{
				if (AXGearWarden* W = NestW[i].Get())
				{
					Tg[i] = W->CurrentTarget();
					if (Tg[i]) { ++NTg; }
				}
			}
			for (int32 i = 0; i < 3; ++i)
			{
				for (int32 j = i + 1; j < 3; ++j)
				{
					if (Tg[i] && Tg[i] == Tg[j]) { ++NDup; }
				}
			}
			// 判定の精緻化（v49 実測）: 二重（ペア1）は近接 aggro の自然な重なりで許容。
			// 🔴 は**三重**（ペア3 = 1 機に全基 = 選定経路で根絶した保証即死圏）のみ
			UE_LOG(LogTemp, Log, TEXT("[NEST] 標的分散: 保有 %d / 重複ペア %d %s"),
			       NTg, NDup,
			       NDup >= 3 ? TEXT("🔴 三重（保証即死圏 = 選定デデュープの破れ）")
			                 : NDup > 0 ? TEXT("△ 二重（近接 aggro 由来・許容）") : TEXT("✅ 完全分散"));
		}
		static const TCHAR* NestName[3] = {TEXT("A"), TEXT("B"), TEXT("C")};
		FString L;
		for (int32 i = 0; i < 3; ++i)
		{
			if (AXGearWarden* W = NestW[i].Get())
			{
				L += FString::Printf(TEXT("%s%s(%.0f,%.0f)m 警巣距離 %.0fm st=%d"),
				     i ? TEXT(" / ") : TEXT(""), NestName[i],
				     W->PatrolCenter.X / M2CM, W->PatrolCenter.Y / M2CM,
				     FVector::Dist2D(W->GetActorLocation(), W->PatrolCenter) / M2CM,
				     int32(W->State));
			}
		}
		UE_LOG(LogTemp, Log, TEXT("[NEST] t=%.0fs a=%.2f phase=%d %s"), T, A, NestPhase, *L);
	}
}

// v49 §6 検証リグ: ポッド帳簿 — 獲物を寄せてネット → E → 被弾 3 連で
//   「展開（2 発/12s）→ 吸収（残1）→ 吸収（撃ち切り）→ 破裂」を決定論再現する
// ================= v55 §1e: 王の蓋の実写リグ ==========================================
// 🔴 docs/54 §4 が要求する実写は 6 枚（裏面検査 3 角度 + タイトル背景 3 案）。
//    hold-at は 1 ラン 1 地点しか置けないので、素直にやると 6 ラン = 10 分以上かかる。
//    → **決まった時刻に決まった構図へ移す**リグにして 1 ラン 6 枚にする。
//      （v53 の SparkTest と同じ思想 = 実戦の偶発は二度と同じ絵を出さないので検査にならない）
static float GXGearLidShot = 0.f;
static FAutoConsoleVariableRef CVarXGearLidShot(
	TEXT("xgear.LidShot"), GXGearLidShot,
	TEXT("rig: この実秒から蓋の実写構図を 6 段で回す（0=無効）— docs/54 §1e/§4"), ECVF_Default);

namespace
{
	struct FLidShotStep
	{
		const TCHAR* Name;
		float X, Y;      // 機体の位置[m]
		float Pitch;     // 撮影カメラの仰角
		int32 Preset;    // §1e の案
	};
	// 🔴 前半 3 段 = **裏面が見えないこと**の検査（docs/54 §4）。
	//    後半 3 段 = タイトル背景の 3 案（Ric が選ぶ）。構図は同じにして**差分だけ**を見せる。
	//   🔴 位置は**実写で通ることを確かめた 3 点だけ**を使う。
	//     最初 235m を案の構図に選んだら 2 枚とも**真っ黒**だった（カメラが構造物の内側に入る）。
	//     「出ていない」のか「見えていない」のかを毎回疑う羽目になるので、
	//     検証済みの構図を使い回す（v25 §15.5「画角の幾何で持つ」の運用版）。
	const FLidShotStep kLidShots[] = {
		{ TEXT("A 真下（裏面検査）"),                   0.f, 0.f, 84.f, 1 },
		{ TEXT("B 斜め下（裏面検査）"),               150.f, 0.f, 52.f, 1 },
		{ TEXT("C 遠景（裏面検査）"),                 430.f, 0.f, 26.f, 1 },
		{ TEXT("案1 真下・控えめ（蓋が覆う / 眼を潜ませる）"), 0.f, 0.f, 84.f, 0 },
		{ TEXT("案2 斜め下・標準（構造と空の両方）"),  150.f, 0.f, 52.f, 1 },
		{ TEXT("案3 遠景・強い（世界の中の蓋 / ロゴの余白が大きい）"), 430.f, 0.f, 26.f, 2 },
	};
	constexpr int32 kLidShotCount = UE_ARRAY_COUNT(kLidShots);
	constexpr float kLidShotHold = 6.f;   // 1 段の保持（撮影は各段の中央で撮る）
}

// v56 §3: 粒の実写リグ。**執行と同じドロップを自機の眼前に起こす**。
//   実戦の執行はどこで起きるか分からず、カメラが向いている保証が無い
//   （= 「出ていない」のか「写っていない」のかが判らない = v25 §15.5 の型）。
static float GXGearDebrisShot = 0.f;
static FAutoConsoleVariableRef CVarXGearDebrisShot(
	TEXT("xgear.DebrisShot"), GXGearDebrisShot,
	TEXT("rig: この実秒に自機の眼前へ執行ドロップを起こす（v56 §3 の実写）"), ECVF_Default);

void AXGearF1GameMode::TickDebrisShot(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickDebrisShot");
	if (GXGearDebrisShot <= 0.f || GetWorld()->GetTimeSeconds() < GXGearDebrisShot)
	{
		return;
	}
	GXGearDebrisShot = 0.f;
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;
	}
	const FVector At = P->GetActorLocation() + P->GetActorForwardVector() * 6.f * M2CM;
	DropOrbsAt(At, 3, TEXT("v56 粒の実写リグ"));   // evo3 = 最大サイズ・最多数で撮る
	// 🔴 実写のための構図も**リグが決める**（毎回同じ絵が撮れないと検査にならない）。
	//   自機を隠して見下ろす = 粒が確実に画角へ入る（v55 の蓋リグと同じ流儀）。
	P->SetActorHiddenInGame(true);
	if (GEngine)
	{
		GEngine->Exec(GetWorld(), TEXT("xgear.CamPitch -32"));
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[ORB] v56 実写リグ: 自機の 6m 前方へ執行ドロップ（evo3）+ 自機を隠して見下ろす"));
}

// ══════ 🔴 v161 §5: 距離×画素の実写リグ ══════
//   8 工程 = 4 距離 ×（口あり / 口なし）。各工程で
//     ① 自機を口から所定距離へ置き、口を向く
//     ② 落ち着くまで待つ
//     ③ **カメラ→口の実距離を測ってログに出す**（自機ではなくカメラで測る）
//     ④ 撮る（ファイル名に距離と有無を入れる = 対照の対応が機械で取れる）
//   🔴 撮影をリグ自身が行うので、--shots の時刻合わせに依存しない（毎回同じ絵）。
// ══════ 🔴 v164 §3: MARKED を**画素で**確かめる ══════
//   §5.31: 描画関数が走ったことは画素を意味しない。
//   同じ姿勢・**連続フレーム**で「MARKED あり / なし」を撮り、差分を測る。
void AXGearF1GameMode::TickMarkShot(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickMarkShot");
	if (GXGearMarkShot <= 0.f) { return; }
	const double Now = FPlatformTime::Seconds();
	static double ArmT = -1.0;
	if (ArmT < 0.0) { ArmT = Now; }
	if (Now - ArmT < double(GXGearMarkShot)) { return; }
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P) { return; }
	auto Shoot = [&](const TCHAR* Tag)
	{
		const FString File = FPaths::ProjectSavedDir()
			/ FString::Printf(TEXT("Screenshots/XGearAuto/markhud_%s.png"), Tag);
		FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/true,
		                                      /*bAddFilenameSuffix=*/false);
		UE_LOG(LogTemp, Warning, TEXT("[MARK-PX] %s を撮影（marked=%d / 残り %.1fs）→ %s"),
		       Tag, P->IsMarked() ? 1 : 0, P->MarkLeft(), *File);
	};
	if (MarkShotPhase == 0)
	{
		MarkShotPhase = 1;
		// 🔴 v165 §3: 画素計測の**既定手順** = SoloMob + 世界停止。
		//   動くものがあると対照の差分に残る（v164 実測: 止めないと 1.78% 対 1.21% で
		//   区別できず、止めたら 1.77% 対 0.25% = 7 倍になった）。
		//   SoloMob で PE を 1 体に落とし、さらに時間を止める。
		if (GEngine) { GEngine->Exec(GetWorld(), TEXT("xgear.SoloMob 1")); }
		// 🔴 v164 §3: **世界を止めてから撮る**。連続フレームでも bot と PE は動くので、
		//   初回の実測では設計位置 1.78% に対し対照（画面右下）1.21% = **区別できなかった**。
		//   時間を止めれば 2 枚の差は HUD だけになる（対照が本当に対照になる）。
		UGameplayStatics::SetGlobalTimeDilation(GetWorld(), 0.0001f);
		P->bMarked = true;              // 🔴 製品と同じ変数（別経路で描かせない）
		P->MarkLeftSec = XGearTuning::V57::MarkGraceSec;
		UE_LOG(LogTemp, Warning, TEXT("[MARK-PX] 開始: MARKED を立てた（製品の変数）"));
	}
	else if (MarkShotPhase == 1)
	{
		MarkShotPhase = 2;
		Shoot(TEXT("on"));
	}
	else if (MarkShotPhase == 2)
	{
		MarkShotPhase = 3;
		P->bMarked = false;             // 次フレームで対照（世界は止めてある）
		P->MarkLeftSec = 0.f;
		Shoot(TEXT("off"));
	}
	else if (MarkShotPhase == 3)
	{
		MarkShotPhase = 4;
		UGameplayStatics::SetGlobalTimeDilation(GetWorld(), 1.0f);   // 時間を戻す
		UE_LOG(LogTemp, Warning, TEXT("[MARK-PX] 完了（時間を戻した）"));
	}
}

// ══════════ 🔴 v180 §1: 暗所で識別色が読めるか ══════════
// Ric の問い = 「9 色あるはずが 5 色に見える」。測るのは **CaptureDrone のバルーン**
// （Ric が見て判定した対象）。胴体は副。
//
// 作法（画素計測の既定手順）:
//   ① **世界を止めてから撮る**（動く物が構図を変えると距離間の比較にならない）
//   ② **SoloMob**（他の PE の光が框に入らない）
//   ③ 暗所 = 幕1 の既定ライティング
//   ④ **陰性対照** = `xgear.ColorReadCtl 1` で既知の 2 体を同じ profile にする
//      → 最小の色距離が **0** になること。ならなければ計器の側が壊れている（§5.47）。
//
// 🔴 色の経路には触っていない。Tint は `Setup()` が `Owner->GetTintColor()` から採る
//    製品経路のまま。リグが触るのは**位置と寿命**だけ（docs/56 類型A）。
static float GXGearColorRead = 0.f;
static FAutoConsoleVariableRef CVarXGearColorRead(
	TEXT("xgear.ColorRead"), GXGearColorRead,
	TEXT("v180 §1: 暗所の識別色リグ（起動から N 実秒で開始 / 0=切）"));
static int32 GXGearColorReadCtl = 0;
static FAutoConsoleVariableRef CVarXGearColorReadCtl(
	TEXT("xgear.ColorReadCtl"), GXGearColorReadCtl,
	TEXT("v180 §1: 陰性対照（1=先頭 2 体を同色にする → 最小色距離 0 が出ること）"));

void AXGearF1GameMode::TickColorRead(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickColorRead");
	if (GXGearColorRead <= 0.f) { return; }
	// 🔴 v180: 工程を**置く / 撮る**に割った。
	//   1 ラン目は同じフレームで「並べて・ドローンを湧かせて・撮る」をやっており、
	//   撮れた画はまだ**前のフレームの中身**だった（d=50 の標本が真っ暗な背景だった）。
	//   v161 §5 で同じ誤りを踏んでいる（置いた直後に撮ると別の絵が写る）。
	//   → 偶数ステップ = 置く / 奇数ステップ = 座標を出して撮る。
	static const float Dists[4] = { 30.f, 30.f, 50.f, 50.f };
	constexpr float StepSec = 1.5f;
	const double Now = FPlatformTime::Seconds();
	if (ColorReadT0 < 0.0)
	{
		static double ArmT = -1.0;
		if (ArmT < 0.0) { ArmT = Now; }
		if (Now - ArmT < double(GXGearColorRead)) { return; }
		ColorReadT0 = Now;
		ColorReadStep = 0;
		UE_LOG(LogTemp, Warning,
		       TEXT("[COLOR-READ] 開始: 2 距離（30m / 50m）× 2 工程（置く → 撮る）｜ 対照=%d"
		            "（1 = 先頭 2 体を同色にして**その組の色距離 0**が出ることを見る）"),
		       GXGearColorReadCtl);
	}
	if (ColorReadStep < 0 || ColorReadStep >= 4) { return; }
	const double El = Now - ColorReadT0 - double(ColorReadStep) * double(StepSec);
	if (El < 0.0) { return; }

	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* Me = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!Me) { return; }
	const float D = Dists[ColorReadStep];
	const bool bPlacePhase = (ColorReadStep % 2) == 0;   // 偶数 = 置く / 奇数 = 撮る

	// ---- ① 世界を止める。②他の PE を框から外す -------------------------------------
	TArray<AXGearPawn*> Ps;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (!*It) { continue; }
		It->bSessionFrozen = true;
		if (UPrimitiveComponent* Rc = Cast<UPrimitiveComponent>(It->GetRootComponent()))
		{
			Rc->SetPhysicsLinearVelocity(FVector::ZeroVector);
			Rc->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		}
		if (*It != Me) { Ps.Add(*It); }
	}
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (*It) { It->SetActorHiddenInGame(true); }   // SoloMob 相当（框から外す）
	}
	Ps.Insert(Me, 0);   // 自機を先頭に（9 機ぶん揃える）

	// ---- ③ 並べる。自機は原点、他は +X 方向 D[m] の位置に横一列 ---------------------
	// ══════ 🔴 **自機（= カメラ）を釘で留める** ══════
	//   1 ラン目はここを留めておらず、置く工程と撮る工程の間に自機が **220m 動いた**
	//   （d=30 で (7293,-9805) → d=50 で (-75,12105)）。
	//   並べた列は前の位置を基準にしているので、撮るときには框の外（x=-774）だった。
	//   = 「色が沈んでいる」のではなく「**撮る場所が違っていた**」。
	//   🔴 推測で色を疑う前に、カメラの実姿勢をログに出して名指しした。
	if (ColorReadBase.IsZero()) { ColorReadBase = Me->GetActorLocation(); }
	Me->SetActorLocation(ColorReadBase, false, nullptr, ETeleportType::TeleportPhysics);
	const FVector Base = ColorReadBase;
	const FVector Fwd(1.f, 0.f, 0.f);
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Fwd).GetSafeNormal();
	const int32 N = Ps.Num();
	Me->SetActorRotation(FRotator(0.f, 0.f, 0.f));
	if (PC) { PC->SetControlRotation(FRotator(0.f, 0.f, 0.f)); }

	// 🔴 陰性対照: 先頭 2 体の profile を**揃える**（色の経路はそのまま = 入力だけ同じにする）
	//   ⚠ 同じフレームで `ApplyProfile` → `GetTintColor()` を読むと**前の色が出る**
	//     （毎 tick の識別色書き込みが次のフレームに走るため）。
	//     1 ラン目でまさにそれが起き、d=30 だけ 2 体の tint が違っていた。
	//     → 揃えるのは**撮影の前のステップ**で済ませ、ここでは確認だけする。
	if (GXGearColorReadCtl != 0 && N >= 3)
	{
		Ps[2]->ApplyProfile(Ps[1]->ProfileIdx, TEXT("v180 陰性対照"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[COLOR-READ] 陰性対照: **i=1 と i=2 を同じ profile(%d) にした**"
		            " ｜ tint 1=(%.3f,%.3f,%.3f) 2=(%.3f,%.3f,%.3f) %s"),
		       Ps[1]->ProfileIdx,
		       Ps[1]->GetTintColor().R, Ps[1]->GetTintColor().G, Ps[1]->GetTintColor().B,
		       Ps[2]->GetTintColor().R, Ps[2]->GetTintColor().G, Ps[2]->GetTintColor().B,
		       Ps[1]->GetTintColor().Equals(Ps[2]->GetTintColor(), 0.01f)
		           ? TEXT("✅ 割当は一致")
		           : TEXT("🔴 割当がまだ一致していない（次ステップで揃う）"));
	}

	if (bPlacePhase)
	{
		// 既存のリグ用ドローンを片付けてから置き直す（距離を変えるたびに作り直す）
		for (TWeakObjectPtr<AXGearCaptureDrone>& W : ColorRigDrones)
		{
			if (AXGearCaptureDrone* Dr = W.Get()) { Dr->Destroy(); }
		}
		ColorRigDrones.Reset();

		for (int32 i = 1; i < N; ++i)   // 自機（i=0）はカメラ側なので置かない
		{
			FVector At = Base + Fwd * D * M2CM
			           + Right * (float(i - 1) - float(N - 2) * 0.5f) * (D * 0.13f) * M2CM;
			FHitResult H;
			FCollisionObjectQueryParams OQ(ECC_WorldStatic);
			if (GetWorld()->LineTraceSingleByObjectType(
					H, At + FVector(0, 0, 6000.f), At - FVector(0, 0, 6000.f), OQ))
			{
				At.Z = H.Location.Z + 120.f;
			}
			Ps[i]->SetActorLocation(At, false, nullptr, ETeleportType::TeleportPhysics);
			Ps[i]->SetActorRotation(FRotator(0.f, 180.f, 0.f));   // こちらを向く
			// 🔴 バルーンは**製品の Setup** で色が付く（Owner->GetTintColor()）。
			AXGearCaptureDrone* Dr = GetWorld()->SpawnActor<AXGearCaptureDrone>(
				AXGearCaptureDrone::StaticClass(), At + FVector(0, 0, 260.f),
				FRotator::ZeroRotator);
			if (Dr)
			{
				Dr->Setup(nullptr, Ps[i]);
				Dr->bColorRig = true;
				ColorRigDrones.Add(Dr);
			}
		}
		// 🔴 置いた直後の座標を控える。撮る工程でこれと比べれば
		//   「**別の駆動源が動かしたか**」が分かる（docs/56 類型A）。推測で配置を疑わない。
		ColorPlaced.Reset();
		for (int32 i = 1; i < N; ++i) { ColorPlaced.Add(Ps[i]->GetActorLocation()); }
		UE_LOG(LogTemp, Warning,
		       TEXT("[COLOR-READ] d=%.0fm に **置いた**（%d 機 + ドローン %d）"
		            " — 撮るのは %0.1fs 後の次工程（同じフレームで撮らない / v161 §5）"),
		       D, N - 1, ColorRigDrones.Num(), StepSec);
		++ColorReadStep;
		return;
	}

	// ---- ④ 撮る工程: 置いたものは**動かさない**。座標を出して撮るだけ --------------
	// 🔴 カメラの実姿勢を出す。d=50 でバルーンが x=-774（框外）に落ちたとき、
	//   「投影が壊れている」のか「カメラが別を向いている」のかを**推測で決めない**ため。
	{
		FVector CamL = Me->GetActorLocation();
		FRotator CamR = FRotator::ZeroRotator;
		if (PC && PC->PlayerCameraManager)
		{
			CamL = PC->PlayerCameraManager->GetCameraLocation();
			CamR = PC->PlayerCameraManager->GetCameraRotation();
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[COLOR-READ] d=%.0f カメラ 位置(%.0f, %.0f, %.0f) 回転(P%.1f Y%.1f R%.1f)"
		            " ｜ 自機 位置(%.0f, %.0f, %.0f) Yaw %.1f ｜ 制御 Yaw %.1f"),
		       D, CamL.X, CamL.Y, CamL.Z, CamR.Pitch, CamR.Yaw, CamR.Roll,
		       Base.X, Base.Y, Base.Z, Me->GetActorRotation().Yaw,
		       PC ? PC->GetControlRotation().Yaw : -999.f);
	}
	for (int32 i = 1; i < N; ++i)
	{
		AXGearCaptureDrone* Dr = ColorRigDrones.IsValidIndex(i - 1)
			? ColorRigDrones[i - 1].Get() : nullptr;
		FVector2D SB(-1.f, -1.f), SBody(-1.f, -1.f);
		bool bOkB = false, bOkBody = false;
		if (PC && Dr)
		{
			bOkB = PC->ProjectWorldLocationToScreen(Dr->GetBalloonWorld(), SB);
		}
		if (PC)
		{
			bOkBody = PC->ProjectWorldLocationToScreen(
				Ps[i]->GetActorLocation() + FVector(0, 0, 40.f), SBody);
		}
		const FLinearColor T = Ps[i]->GetTintColor();
		// 🔴 バルーンの**画面上の半径**も出す（Python がその範囲で探す）。
		//   出さないと「座標が合っているのか、色が沈んでいるのか」を切り分けられない。
		float RadPx = -1.f;
		if (PC && Dr && bOkB)
		{
			FVector2D SEdge;
			if (PC->ProjectWorldLocationToScreen(
					Dr->GetBalloonWorld() + FVector(0, 0, DRONE_BalloonRM * M2CM), SEdge))
			{
				RadPx = FMath::Abs(SEdge.Y - SB.Y);
			}
		}
		// 🔴 置いた位置から**動いたか**を同じ行に出す（動いていれば配置の話 = 色ではない）
		const float Drift = ColorPlaced.IsValidIndex(i - 1)
			? FVector::Dist(ColorPlaced[i - 1], Ps[i]->GetActorLocation()) / M2CM : -1.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[COLOR-READ] d=%.0f i=%d profile=%d balloon=(%.0f,%.0f)%s r=%.0f"
		            " body=(%.0f,%.0f)%s tint=(%.3f,%.3f,%.3f) model=%s drift=%.1fm"),
		       D, i, Ps[i]->ProfileIdx, SB.X, SB.Y, bOkB ? TEXT("") : TEXT("[框外]"), RadPx,
		       SBody.X, SBody.Y, bOkBody ? TEXT("") : TEXT("[框外]"),
		       T.R, T.G, T.B,
		       Ps[i]->GearModelKey.IsEmpty() ? TEXT("(既定)") : *Ps[i]->GearModelKey, Drift);
	}
	const FString File = FPaths::ProjectSavedDir()
		/ FString::Printf(TEXT("Screenshots/XGearAuto/colorread_d%02.0f_ctl%d.png"),
		                  D, GXGearColorReadCtl);
	FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/false,
	                                      /*bAddFilenameSuffix=*/false);
	UE_LOG(LogTemp, Warning,
	       TEXT("[COLOR-READ] d=%.0fm を撮影（%d 機 / 対照=%d）→ %s"),
	       D, N - 1, GXGearColorReadCtl, *File);
	++ColorReadStep;
}

void AXGearF1GameMode::TickRiftPixel(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickRiftPixel");
	if (GXGearRiftPixel <= 0.f) { return; }
	static const float Dists[4] = { 50.f, 30.f, 15.f, 5.f };
	constexpr float StepSec = 2.6f;
	const double Now = FPlatformTime::Seconds();
	if (RiftPxT0 < 0.0)
	{
		static double ArmT = -1.0;
		if (ArmT < 0.0) { ArmT = Now; }
		if (Now - ArmT < double(GXGearRiftPixel)) { return; }
		if (!IsRiftOpen())
		{
			static double WarnT = 0.0;
			if (Now - WarnT > 3.0)
			{
				WarnT = Now;
				UE_LOG(LogTemp, Warning,
				       TEXT("[RIFT-PX] 待機中: 口がまだ開いていない（xgear.KingBossNow と"
				            " xgear.RiftHold 1 を併用すること）"));
			}
			return;
		}
		RiftPxT0 = Now;
		RiftPxStep = 0;
		bRiftPxShot = false;
		UE_LOG(LogTemp, Warning,
		       TEXT("[RIFT-PX] 開始: 4 距離（50/30/15/5m）。各距離で**口あり→口なしを連続で**撮る"
		            "（間隔 0.3s = 動く物の差を最小にする）"));
	}
	if (RiftPxStep < 0 || RiftPxStep >= 4) { return; }
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P) { return; }
	const int32 Idx = RiftPxStep;
	const double El = Now - RiftPxT0 - double(RiftPxStep) * double(StepSec);
	if (El < 0.0) { return; }
	// ① 姿勢を**工程中ずっと固定**する（置いた直後に流れると対照が別構図になる）
	const FVector C = RiftCenterW;
	const FVector Dir(0.82f, 0.57f, 0.f);
	FVector To = C + Dir.GetSafeNormal() * Dists[Idx] * M2CM;
	{
		FHitResult H;
		FCollisionObjectQueryParams OQ(ECC_WorldStatic);
		if (GetWorld()->LineTraceSingleByObjectType(
				H, To + FVector(0, 0, 8000.f), To - FVector(0, 0, 8000.f), OQ))
		{
			To.Z = H.Location.Z + 120.f;
		}
	}
	P->SetActorLocation(To, false, nullptr, ETeleportType::TeleportPhysics);
	const FRotator Look = (C - To).Rotation();
	P->SetActorRotation(FRotator(0.f, Look.Yaw, 0.f));
	if (PC) { PC->SetControlRotation(FRotator(0.f, Look.Yaw, 0.f)); }
	if (UPrimitiveComponent* Rc = Cast<UPrimitiveComponent>(P->GetRootComponent()))
	{
		Rc->SetPhysicsLinearVelocity(FVector::ZeroVector);
		Rc->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	}
	auto Shoot = [&](bool bOn)
	{
		FVector CamL = P->GetActorLocation();
		FRotator CamR = FRotator::ZeroRotator;
		if (PC && PC->PlayerCameraManager)
		{
			CamL = PC->PlayerCameraManager->GetCameraLocation();
			CamR = PC->PlayerCameraManager->GetCameraRotation();
		}
		const float CamDistM = FVector::Dist(CamL, RiftCenterW) / M2CM;
		const FString File = FPaths::ProjectSavedDir()
			/ FString::Printf(TEXT("Screenshots/XGearAuto/riftpx_d%02.0f_%s.png"),
			                  Dists[Idx], bOn ? TEXT("on") : TEXT("off"));
		FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/true,
		                                      /*bAddFilenameSuffix=*/false);
		UE_LOG(LogTemp, Warning,
		       TEXT("[RIFT-PX] 設計距離 %.0fm / **カメラ→口の実距離 %.2fm** / 口=%s"
		            " / pitch %+.1f° → %s"),
		       Dists[Idx], CamDistM,
		       bOn ? TEXT("あり") : TEXT("なし（対照 = 形だけ隠す / ライトは点けたまま）"),
		       CamR.Pitch, *File);
	};
	// ② 落ち着いたら「口あり」→ 0.3s 後に「口なし」を連続で撮る。
	//   🔴 対照では**形（メッシュ）だけ**を隠し、**ライトは点けたまま**にする。
	//      ライトごと消した版は、口が照らしている床・霧まで差分に入り、
	//      53m で「框の幅の 99.9%」= 露出の変化を面積として数えていた（v151 と同型）。
	// 🔴 対照は**時刻の窓ではなく状態**で撮る。
	//   窓（El 1.8〜2.1s）方式は、スクショ取得そのものが 400〜800ms のヒッチを作るため
	//   **窓を丸ごと飛び越えて** 50m の対照が 1 枚も撮れなかった（実測: 8 枚中 7 枚）。
	//   → 「口ありを撮った次のフレームで対照を撮る」= 飛び越えようがない。
	//   ⚪ 副次効果: 2 枚が**連続フレーム**になるので、動く物（PE）の差が最小になる。
	if (El >= 1.5 && RiftPxPhase == 0)
	{
		RiftPxPhase = 1;
		Shoot(/*bOn=*/true);
	}
	else if (RiftPxPhase == 1)
	{
		RiftPxPhase = 2;
		if (RiftTear) { RiftTear->SetVisibility(false, true); }
		if (RiftRim) { RiftRim->SetVisibility(false, true); }
		Shoot(/*bOn=*/false);
	}
	else if (RiftPxPhase == 2)
	{
		RiftPxPhase = 3;
		if (RiftTear) { RiftTear->SetVisibility(true, true); }
		if (RiftRim) { RiftRim->SetVisibility(true, true); }
	}
	if (El >= double(StepSec))
	{
		++RiftPxStep;
		bRiftPxShot = false;
		RiftPxPhase = 0;
		if (RiftPxStep >= 4)
		{
			UE_LOG(LogTemp, Warning, TEXT("[RIFT-PX] 完了（8 枚）。口の表示を戻した"));
		}
	}
}

void AXGearF1GameMode::TickLidShot(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickLidShot");
	if (GXGearLidShot <= 0.f)
	{
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	if (LidShotStep < 0)
	{
		if (Now < GXGearLidShot)
		{
			return;
		}
		LidShotStep = 0;
		LidShotT = 0.f;
	}
	else
	{
		LidShotT += Dt;
		if (LidShotT < kLidShotHold)
		{
			return;
		}
		LidShotT = 0.f;
		++LidShotStep;
	}
	if (LidShotStep >= kLidShotCount)
	{
		GXGearLidShot = 0.f;
		if (APlayerController* EPC = GetWorld()->GetFirstPlayerController())
		{
			if (APawn* EP = EPC->GetPawn()) { EP->SetActorHiddenInGame(false); }
		}
		UE_LOG(LogTemp, Warning, TEXT("[KING] 蓋の実写リグ 完了（%d 段）"), kLidShotCount);
		return;
	}
	const FLidShotStep& S = kLidShots[LidShotStep];
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;
	}
	// 🔴 機体を隠す。仰角 86° では**スプリングアームのカメラが機体の真下に回り込み、
	//    自分の機体で蓋が完全に隠れる**（実写で踏んだ = 最初の 6 枚は自機のアップだった）。
	//    「見えない」を「実装が無い」と取り違えないための措置（v25 §15.5 の教訓と同型）。
	P->SetActorHiddenInGame(true);
	// 機体を構図の位置へ。**蓋の中心（0,0）を向かせる**ので、どの段でも蓋が画面中央に来る。
	const FVector To(-S.X, -S.Y, 0.f);
	P->SetActorLocation(FVector(S.X * M2CM, S.Y * M2CM, P->GetActorLocation().Z));
	P->SetActorRotation(FRotator(0.f, To.Rotation().Yaw, 0.f));
	if (GEngine)
	{
		GEngine->Exec(GetWorld(), *FString::Printf(TEXT("xgear.CamPitch %.1f"), S.Pitch));
	}
	GXGearLidPreset = S.Preset;
	if (AXGearKingLid* L = LidActor.Get())
	{
		L->SetPreset(S.Preset);
		// 🔴 撮影リグは**開いた状態**を撮る。docs/54 §1a「目が覗いている感を必ず出す」の検収であり、
		//    かつ裏面検査は**開口がある状態が最悪ケース**（閉じていれば覗く隙間が無い）。
		//    王のスケジュールは触らない — ここは見えを直接命じるリグ経路（実プレイでは通らない）。
		L->SetForceOpen(true);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[KING] 蓋の実写 段%d: %s（位置 %.0f,%.0f m / 仰角 %.0f° / 案 %d）"),
	       LidShotStep, S.Name, S.X, S.Y, S.Pitch, S.Preset);
	if (AXGearKingLid* L2 = LidActor.Get())
	{
		L2->LogSeenFrom(P->GetActorLocation());
	}
}

// 🔴 v58.1: HELLHOUND 沈静リグ（Ric「素早く動く → 的を撃つ → 沈静 → 捕獲」の実写）。
//   bot は的を撃たない（射撃は妨害の道具で AI が優先度を持たない）ため、
//   実戦では沈静が自然発生しにくい。リグでプレイヤーに的を撃たせて一連を証明する。
static float GXGearHoundTest = 0.f;
static FAutoConsoleVariableRef CVarXGearHoundTest(
	TEXT("xgear.HoundTest"), GXGearHoundTest,
	TEXT("rig: 活性 PE を眼前に寄せ、的を撃って沈静を実証（素早い→撃つ→沈静→捕獲）"), ECVF_Default);

void AXGearF1GameMode::TickHoundTest(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickHoundTest");
	if (GXGearHoundTest <= 0.f || GetWorld()->GetTimeSeconds() < GXGearHoundTest)
	{
		return;
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;
	}
	// 眼前の活性 PE を探す（無ければ待つ）
	AXGearMob* Hound = nullptr;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (It->IsActiveTargetLive())
		{
			Hound = *It;
			break;
		}
	}
	if (!Hound)
	{
		GXGearHoundTest = GetWorld()->GetTimeSeconds() + 1.f;   // 活性化を待つ
		return;
	}
	const bool bPhoto = (GXGearHoundTest >= 100.f);   // ≥100 = 撮影モード（自機を隠す）
	GXGearHoundTest = 0.f;
	if (bPhoto)
	{
		P->SetActorHiddenInGame(true);   // Hound を自機で隠さない（実写の常道）
	}
	// 眼前へ寄せてピン（AI 移動を一瞬止める）→ 的へ 1 発
	// 12m 正面へ寄せる（沈静の実写と実測の両用）。
	const FVector Spot = P->GetActorLocation() + P->GetActorForwardVector() * 12.f * M2CM;
	Hound->SetActorLocation(FVector(Spot.X, Spot.Y, Hound->GetActorLocation().Z));
	const bool bBefore = Hound->IsSedated();
	const FVector Aim = (Hound->GetActiveTargetLoc() - P->GetActorLocation()).GetSafeNormal();
	P->TryFireShot(TEXT("HoundTest 的撃ち"), &Aim);
	// 判定は次 Tick 群でログに出る（PopActiveTarget → SedateT）。ここでは撃ったことを記録。
	UE_LOG(LogTemp, Warning,
	       TEXT("[ACTIVE] HoundTest: %s の的へ射撃（沈静前=%d / 速度倍 ×%.1f）"
	            "— 命中で SedateT 起動 = 素早い→撃つ→沈静→捕獲の一連"),
	       *Hound->ModelKey, bBefore ? 1 : 0, 2.5f);
}

void AXGearF1GameMode::TickPodTest(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickPodTest");
	if (GXGearPodTest <= 0.f || PodTestPhase >= 9)
	{
		return;
	}
	const float T = SessionTime();
	if (T < GXGearPodTest)
	{
		return;
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P || P->IsDying())
	{
		return;
	}
	PodTestT -= Dt;
	if (PodTestT > 0.f)
	{
		return;
	}
	auto MyDrone = [&]() -> AXGearCaptureDrone*
	{
		for (TActorIterator<AXGearCaptureDrone> Di(GetWorld()); Di; ++Di)
		{
			if (Di->IsBalloonLive() && Di->GetOwnerPawn() == P)
			{
				return *Di;
			}
		}
		return nullptr;
	};
	switch (PodTestPhase)
	{
	case 0:   // 獲物を目前へ寄せてネット
	{
		// 🔴 v55 §3: **いちばん大きい** PE を選ぶ。
		//   旧実装は `GameplaySpanM() < 3.f` で最小の PE を掴んでいたが、
		//   docs/47 §5 で浮上所要が S5s↔XL20s に広がった結果、
		//   **リグの打鍵（1.2s 間隔）が終わる前に浮上が完了して得点 → ドローン消滅**し、
		//   帳簿が phase 3 で必ず 🔴 になる = 計器が「2 発ある」を証明できない状態だった。
		//   （v49 当時は浮上差が小さく通っていた = 後の生態改訂で**静かに壊れた**検査）
		AXGearMob* Prey = nullptr;
		float BestSpan = -1.f;
		for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
		{
			if (Mi->MobState != EMobState::Dead && Mi->MobState != EMobState::Return
			    && !Mi->IsLevitating() && Mi->GameplaySpanM() > BestSpan)
			{
				BestSpan = Mi->GameplaySpanM();
				Prey = *Mi;
			}
		}
		if (!Prey)
		{
			PodTestT = 2.f;
			return;
		}
		const FVector Spot = P->GetActorLocation() + P->GetActorForwardVector() * 8.f * M2CM;
		Prey->SetActorLocation(FVector(Spot.X, Spot.Y, P->GetActorLocation().Z));
		const FVector Aim = (Prey->GetActorLocation() - P->GetActorLocation()).GetSafeNormal2D();
		P->TryLaunchNet(TEXT("v49 PodTest"), &Aim);
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] PodTest: 獲物を寄せてネット（%s / 差し渡し %.2fm = 帳簿が回りきる大物を選ぶ）"),
		       *Prey->ModelKey, Prey->GameplaySpanM());
		PodTestPhase = 1;
		PodTestT = 3.0f;
		break;
	}
	case 1:   // ドローン確認 → E（ポッド射出）
		if (AXGearCaptureDrone* D = MyDrone())
		{
			P->TryLaunchTurf(TEXT("v49 PodTest"), -1.f);
			PodTestPhase = 2;
			PodTestT = 2.5f;   // 吸着待ち
		}
		else
		{
			PodTestPhase = 0;   // 捕獲不成立 → やり直し
			PodTestT = 2.f;
		}
		break;
	// 🔴 v55 §3: 耐久 3 発化に追従（3 吸収 + 1 破裂 = **4 打**）。
	//   打数を増やし忘れると「3 発目で破裂しない」= 帳簿が途中で終わり、
	//   仕様変更を検査が追えなくなる（v49 のリグが生態改訂に置き去りにされたのと同じ型）。
	case 2:   // 被弾1（吸収・残2 = 黄）
	case 3:   // 被弾2（吸収・残1 = 赤+明滅）
	case 4:   // 被弾3（吸収・撃ち切り）
	case 5:   // 被弾4（本当に破裂）
		if (AXGearCaptureDrone* D = MyDrone())
		{
			D->BurstBalloon(P);   // リグでは撃ち手 = 自分（帰属は帳簿に無関係）
			PodTestPhase = (PodTestPhase == 5) ? 9 : PodTestPhase + 1;
			PodTestT = 1.2f;
			if (PodTestPhase == 9)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[TURF] PodTest 完了: 展開→吸収(黄)→吸収(赤)→吸収(撃ち切り)→破裂 の帳簿を上のログで検収"));
			}
		}
		else
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[TURF] PodTest 🔴 ドローンが途中消滅（phase %d）— ログで前段を確認"), PodTestPhase);
			PodTestPhase = 9;
		}
		break;
	default:
		break;
	}
}

// v49 §2b.2（docs/49 §3b 必須検算）: 統合巣 = 最悪の重なり（3 番人 + 全機体 + 王）。
//   v32 マトリクスと同型の強制検証 — 中央から包囲下で全速離脱し、脱出可能性を機械証明する。
void AXGearF1GameMode::TickNestEscape(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickNestEscape");
	if (GXGearNestEscapeTest <= 0.f || EscState >= 3)
	{
		return;
	}
	const float T = SessionTime();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;
	}
	if (EscState == 0)
	{
		if (T < GXGearNestEscapeTest || NestPhase < 2)
		{
			return;
		}
		++EscRound;
		const float Bearing = (EscRound == 1) ? PI * 0.25f : PI * 1.25f;
		EscDir = FVector(FMath::Cos(Bearing), FMath::Sin(Bearing), 0.f);
		P->ResetStepTelemetry();
		P->SetActorLocation(FVector(0.f, 0.f, 25.f * M2CM));
		P->RigDriveDir = EscDir;
		P->RigDriveT = 30.f;
		// 実戦文脈の初速（統合巣で狩っている最中に包囲される想定 = 停止からではない）
		if (UXGearMovementComponent* Mv = Cast<UXGearMovementComponent>(P->GetMovementComponent()))
		{
			Mv->AddVelocityCms(EscDir * 8.f * M2CM);
		}
		int32 NAg = 0;
		for (int32 i = 0; i < 3; ++i)
		{
			if (AXGearWarden* W = NestW[i].Get())
			{
				const float WA = i * 2.f * PI / 3.f;
				W->SetActorLocation(FVector(FMath::Cos(WA) * 30.f * M2CM,
				                            FMath::Sin(WA) * 30.f * M2CM,
				                            W->GetActorLocation().Z));
				W->RigAggroOn(P);
				++NAg;
			}
		}
		EscT = 0.f;
		EscMinD = 1e9f;
		EscState = 1;
		UE_LOG(LogTemp, Warning,
		       TEXT("[NEST-ESCAPE] round %d 開始: 中央 → bearing %.0f°・番人 %d 基 30m 包囲・目標 = %.0fm 離脱"),
		       EscRound, FMath::RadiansToDegrees(Bearing), NAg, V49::MergedRM + 10.f);
	}
	else if (EscState == 1)
	{
		EscT += Dt;
		for (int32 i = 0; i < 3; ++i)
		{
			if (AXGearWarden* W = NestW[i].Get())
			{
				EscMinD = FMath::Min(EscMinD,
				          FVector::Dist2D(W->GetActorLocation(), P->GetActorLocation()) / M2CM);
				W->RigAggroOn(P);   // 標的ピン（捕食再選定で bot へ逸れない = 最悪ケースの維持）
			}
		}
		// 2s 刻みの走行テレメトリ（前進しない型の切り分け: 駆動/操舵/妨害のどれか）
		EscTelT -= Dt;
		if (EscTelT <= 0.f)
		{
			EscTelT = 2.f;
			const float Sp = P->GetVelocity().Size2D() / M2CM;
			const float HeadErr = FMath::FindDeltaAngleDegrees(P->GetActorRotation().Yaw,
			                                                   EscDir.Rotation().Yaw);
			UE_LOG(LogTemp, Log,
			       TEXT("[NEST-ESCAPE] tel t=%.0fs 中央距離 %.0fm v=%.1fm/s 方位誤差 %+.0f° 駆動残 %.1fs"),
			       EscT, P->GetActorLocation().Size2D() / M2CM, Sp, HeadErr, P->RigDriveT);
		}
		const float DistC = P->GetActorLocation().Size2D() / M2CM;
		const bool bOut = DistC >= V49::MergedRM + 10.f;
		const bool bDead = P->IsDying();
		if (bOut || bDead || EscT > 25.f)
		{
			const bool bOk = bOut && !bDead;
			EscOk += bOk ? 1 : 0;
			UE_LOG(LogTemp, Warning,
			       TEXT("[NEST-ESCAPE] round %d %s: %.1fs で中央距離 %.0fm（最接近 %.1fm / %s）"),
			       EscRound, bOk ? TEXT("✅ 脱出") : TEXT("🔴 失敗"), EscT, DistC, EscMinD,
			       bDead ? TEXT("執行された") : bOut ? TEXT("生存離脱") : TEXT("時間切れ"));
			P->RigDriveT = 0.f;
			if (EscRound < 2)
			{
				GXGearNestEscapeTest = T + 5.f;   // 5s 空けて逆 bearing
				EscState = 0;
			}
			else
			{
				EscState = 3;
				UE_LOG(LogTemp, Warning,
				       TEXT("[NEST-ESCAPE] 総括 %d/2 %s — 統合巣の最悪重なりでの脱出可能性（ダッシュ・ホバー・広さ %.0fm）"),
				       EscOk, EscOk == 2 ? TEXT("✅") : TEXT("🔴"), V49::MergedRM);
			}
		}
	}
}

void AXGearF1GameMode::TickV43(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickV43");
	const float T = SessionTime();
	// 🔴 v47 §5a: 狩場ローテーション（45〜60s 周期で管轄 A→B→C…。管轄内率 100% は配置側が保証）
	if (GXGearMatchPreset)
	{
		if (!bV47ZonesCached)
		{
			int32 Zi = 0;
			for (TActorIterator<AXGearWarden> Wi(GetWorld()); Wi && Zi < 3; ++Wi)
			{
				if (!Wi->bTerritorial) { continue; }
				V47ZoneCenters[Zi++] = Wi->PatrolCenter;
			}
			if (Zi >= 3) { bV47ZonesCached = true; V47HuntNextRot = T + V47::HuntRotSec; }
		}
		else if (T >= V47HuntNextRot)
		{
			V47HuntNextRot = T + V47::HuntRotSec;
			V47HuntZone = (V47HuntZone + 1) % 3;
			static const TCHAR* ZoneName[3] = {TEXT("A"), TEXT("B"), TEXT("C")};
			UE_LOG(LogTemp, Warning,
			       TEXT("[ECON-HUNT] 狩場が移った → 管轄 %s（周期 %.0fs / 湧き %.0f%% を担う / 管轄内率 100%%）"),
			       ZoneName[V47HuntZone], V47::HuntRotSec, V47::HuntShareK * 100.f);
			Announce(2, FString::Printf(TEXT("狩場が移った — 管轄 %s"), ZoneName[V47HuntZone]));
		}
	}
	// 🔴 v47 §8: 残り時間の節目（事実のみ = §2.1）
	{
		const float Remain = SessionLimitSec() - T;
		auto Mark = [&](float Sec, int32 Bit, const TCHAR* Txt)
		{
			if (Remain <= Sec && !(V47TimeMarkDone & Bit))
			{
				V47TimeMarkDone |= Bit;
				Announce(1, Txt);
			}
		};
		Mark(120.f, 1, TEXT("残り 2:00"));
		Mark(60.f, 2, TEXT("残り 1:00"));
		Mark(30.f, 4, TEXT("残り 0:30"));
	}
	// §8 キューの汲み上げ（優先度順・最短間隔 AnnounceGapSec・表示 AnnounceSec）
	AnnounceT = FMath::Max(0.f, AnnounceT - Dt);
	if (AnnounceQ.Num() > 0 && AnnounceT <= 0.f
	    && GetWorld()->GetTimeSeconds() - AnnounceShownAt >= V47::AnnounceGapSec)
	{
		int32 Best = 0;
		for (int32 i = 1; i < AnnounceQ.Num(); ++i)
		{
			if (AnnounceQ[i].Prio > AnnounceQ[Best].Prio) { Best = i; }
		}
		AnnounceText = AnnounceQ[Best].Text;
		AnnounceQ.RemoveAt(Best);
		AnnounceT = V47::AnnounceSec;
		AnnounceShownAt = GetWorld()->GetTimeSeconds();
		for (TActorIterator<AXGearPawn> Pi(GetWorld()); Pi; ++Pi)
		{
			if (Pi->IsPlayerControlled())
			{
				Pi->PlayFeedbackThump(0.4f, 620.f, TEXT("アナウンス"));
				break;
			}
		}
		UE_LOG(LogTemp, Log, TEXT("[ANNOUNCE] %s"), *AnnounceText);
	}
	// v45 §3b リグ: 時限爆発の実測（[SMTX] 着地→爆発の時間差をログで突合）
	if (GXGearSmtxFuseTest > 0.f && T >= GXGearSmtxFuseTest)
	{
		static bool bFuseFired = false;
		if (!bFuseFired)
		{
			bFuseFired = true;
			if (APlayerController* FPC = GetWorld()->GetFirstPlayerController())
			{
				if (APawn* FP = FPC->GetPawn())
				{
					if (AXGearPawn* FXP = Cast<AXGearPawn>(FP))
					{
						FActorSpawnParameters SP;
						SP.SpawnCollisionHandlingOverride =
							ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
						if (AXGearSemtexProj* Pr = GetWorld()->SpawnActor<AXGearSemtexProj>(
								AXGearSemtexProj::StaticClass(),
								FP->GetActorLocation() + FVector(500.f, 0.f, 300.f),
								FRotator::ZeroRotator, SP))
						{
							Pr->Init(FXP, FVector(1.f, 0.f, 0.f), 8.f);
							UE_LOG(LogTemp, Warning,
							       TEXT("[SMTX] リグ: 時限実測用の弾体を投下（着地→点滅加速→%.1fs 爆発）"),
							       SMTX_FuseSec);
						}
					}
				}
			}
		}
	}
	// 🔴 v48 §4 リグ: マッシュ命中の実測（bot を前方へ召喚 → 直進弾 → [MASH] 帳簿 + 陰性対照）
	if (GXGearMashTest > 0.f && T >= GXGearMashTest)
	{
		static int32 MashPhase = 0;
		static double MashPhaseT = 0.0;
		APlayerController* MPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* MP = MPC ? Cast<AXGearPawn>(MPC->GetPawn()) : nullptr;
		AXGearPawn* Bot = nullptr;
		for (TActorIterator<AXGearPawn> Bi(GetWorld()); Bi; ++Bi)
		{
			if (!Bi->IsPlayerControlled() && !Bi->IsDying()) { Bot = *Bi; break; }
		}
		if (MP && Bot && MashPhase == 0)
		{
			MashPhase = 1;
			MashPhaseT = GetWorld()->GetTimeSeconds();
			const FVector Fwd = MP->GetActorForwardVector().GetSafeNormal2D();
			Bot->SetActorLocation(MP->GetActorLocation() + Fwd * 15.f * M2CM);
			const float HpBefore = Bot->HP;
			FActorSpawnParameters MSP;
			MSP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			if (AXGearMashProj* Pr = GetWorld()->SpawnActor<AXGearMashProj>(
					AXGearMashProj::StaticClass(),
					MP->GetActorLocation() + FVector(0, 0, 80.f) + Fwd * 150.f,
					Fwd.Rotation(), MSP))
			{
				Pr->Init(MP, Fwd);
				UE_LOG(LogTemp, Warning,
				       TEXT("[MASH] リグ: %s の 15m 前方へ発射（対象 %s HP=%.0f・押出先を追跡）"),
				       *MP->GetName(), *Bot->GetName(), HpBefore);
			}
		}
		else if (MashPhase == 1 && Bot
		         && GetWorld()->GetTimeSeconds() - MashPhaseT > 2.5)
		{
			MashPhase = 2;
			// 陰性対照: 硬直直後に FLIP を当てる → 阻害族 1 本の棄却/上書きログが出るか
			Bot->StartFlip(TEXT("MashTest 陰性対照（阻害族 1 本）"));
			UE_LOG(LogTemp, Warning,
			       TEXT("[MASH] リグ: 完了（HP=%.0f 不変なら ✅ / [MASH] 命中・FLIP 側のログで帳簿成立）"),
			       Bot->HP);
		}
	}
	// 🔴 v46 §1c 至近ギャラリー: 発光拾得物 4 種を眼前 4m の一列へ（docs/13 §19 の常設構図）。
	//   ※ turf ball / ドローンは各専用リグ（TurfTest / DroneShowTest）が至近実写を担う = 枠外を明示。
	if (GXGearGlowGallery > 0.f && T >= GXGearGlowGallery)
	{
		static bool bGalleryFired = false;
		if (!bGalleryFired)
		{
			bGalleryFired = true;
			if (APlayerController* GPC = GetWorld()->GetFirstPlayerController())
			{
				if (AXGearPawn* GP = Cast<AXGearPawn>(GPC->GetPawn()))
				{
					const FVector Eye = GP->GetActorLocation();
					const FVector Fwd = GP->GetActorForwardVector().GetSafeNormal2D();
					const FVector Right = FVector::CrossProduct(FVector::UpVector, Fwd);
					auto SpotAt = [&](float LatM) -> FVector
					{
						return Eye + Fwd * 4.f * M2CM + Right * LatM * M2CM;
					};
					FActorSpawnParameters GSP;
					GSP.SpawnCollisionHandlingOverride =
						ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					GetWorld()->SpawnActor<AXGearSemtexPickup>(
						AXGearSemtexPickup::StaticClass(), SpotAt(-2.4f), FRotator::ZeroRotator, GSP);
					if (AXGearItemPickup* IB = GetWorld()->SpawnActor<AXGearItemPickup>(
							AXGearItemPickup::StaticClass(), SpotAt(-0.8f), FRotator::ZeroRotator, GSP))
					{
						IB->SetKind(EXGearItemKind::Boost);
					}
					// ※ IN は Windows SAL マクロ（空定義）のため識別子に使えない → INet
					if (AXGearItemPickup* INet = GetWorld()->SpawnActor<AXGearItemPickup>(
							AXGearItemPickup::StaticClass(), SpotAt(0.8f), FRotator::ZeroRotator, GSP))
					{
						INet->SetKind(EXGearItemKind::Net);
					}
					// 🔴 v62-15 §2: **強化 turfball（TURF_FUSED_01）もギャラリーへ**。
					//   至近 4m で 3 種そろって「光る球に見えないか」を同じ構図で判定するため
					//   （C-18 = セムテックスの「継ぎ目は読めるが外形が丸い」を繰り返さない）。
					if (AXGearTurfBall* TF = GetWorld()->SpawnActor<AXGearTurfBall>(
							AXGearTurfBall::StaticClass(), SpotAt(2.4f), FRotator::ZeroRotator, GSP))
					{
						bool bOk = false;
						const TArray<FTurfDef>& Ds = XGearTurf::Registry(bOk);
						if (bOk && Ds.Num())
						{
							TF->Setup(nullptr, Ds[0], FVector::ZeroVector, 0.f);
						}
						TF->MakeStealGuard(nullptr);   // 縄張り FSM を通さずその場に置く
						TF->TryAbsorb(nullptr);        // 融合させて **TURF_FUSED_01 の姿**にする
					}
					// v46.1: 機雷は製品から全撤去（球体禁止法）→ ギャラリーからも除外
					UE_LOG(LogTemp, Warning,
					       TEXT("[GALLERY] 至近 4m に整列: semtex / item加速 / itemネット / **強化turf**"
					            "（同時刻ショット → glow_check --near で「形を呑む白飛び」を機械判定 / "
					            "ドローンは専用リグが担う = docs/13 §19 / 機雷は v46.1 撤去済み）"));
				}
			}
		}
	}
	// 🔴 v53 §4 リグ: 火花 6 種を同じ構図で繰り返し出す（before/after の実写を比較可能にする）
	if (GXGearSparkTest > 0.f && T >= GXGearSparkTest)
	{
		static float SparkTestNext = 0.f;
		if (T >= SparkTestNext)
		{
			SparkTestNext = T + 1.5f;
			if (APlayerController* SPC = GetWorld()->GetFirstPlayerController())
			{
				if (AXGearPawn* SP2 = Cast<AXGearPawn>(SPC->GetPawn()))
				{
					const FVector Eye = SP2->GetActorLocation();
					const FVector Fwd = SP2->GetActorForwardVector().GetSafeNormal2D();
					const FVector Right = FVector::CrossProduct(FVector::UpVector, Fwd);
					// 接触線 = 横方向（擦過が「線に沿って」散るのが読める向き）
					FVector Line = Right;
					FVector Norm = -Fwd;
					const EXGearSparkKind Kinds[6] = {
						EXGearSparkKind::Shard, EXGearSparkKind::Impact, EXGearSparkKind::Graze,
						EXGearSparkKind::Stone, EXGearSparkKind::Arc, EXGearSparkKind::Membrane};
					const TCHAR* Names[6] = {TEXT("通常"), TEXT("正面"), TEXT("擦過"),
					                         TEXT("石片"), TEXT("電弧"), TEXT("膜片")};
					// 眼前 6m・横 2.6m 間隔・大きめ（0.8）= チェイスカムで**形が読める**寸法。
					//   初版は 7m/3.2m/0.45 で撮ったが、実写で粒が小さすぎて温度も散り方も
					//   判読できなかった（「出した」の検証は画角の幾何で持つ = docs/13 §15.5）。
					for (int32 i = 0; i < 6; ++i)
					{
						const FVector At = Eye + Fwd * 6.f * M2CM
							+ Right * ((float(i) - 2.5f) * 2.6f) * M2CM;
						AXGearShardBurst::SpawnBurst(
							GetWorld(), At, FLinearColor(0.35f, 0.62f, 1.6f), 0.8f,
							(Kinds[i] == EXGearSparkKind::Graze) ? &Line : &Norm, 35.f, 1.f, Kinds[i]);
					}
					UE_LOG(LogTemp, Warning,
					       TEXT("[SPARKTEST] t=%.1fs 火花 6 種を眼前 6m・横 2.6m 間隔に整列（%s / %s / %s / %s / %s / %s）"
					            " V53=%d — 温度遷移・バウンド・散り方の差を同構図で比較する"),
					       T, Names[0], Names[1], Names[2], Names[3], Names[4], Names[5],
					       XGearV53() ? 1 : 0);
				}
			}
		}
	}

	// 🔴 v43 §8 経済シム（xgear.EconSim 1）: プレイヤー機にも agent 脳 = 7 機が同一の脳（計器を揃える）。
	//   BeginPlay では ExecCmds の cvar 適用前 + プレイヤー pawn 生成前で不発だった → Tick で遅延装着。
	{
		extern bool XGearEconSimActive();
		if (XGearEconSimActive() && T > 1.f)
		{
			if (APlayerController* EPC = GetWorld()->GetFirstPlayerController())
			{
				if (AXGearPawn* EP = Cast<AXGearPawn>(EPC->GetPawn());
				    EP && !EP->FindComponentByClass<UXGearBotBrain>())
				{
					UXGearBotBrain* B7 = NewObject<UXGearBotBrain>(EP, TEXT("EconSimBrain"));
					B7->bChasePlayer = false;
					B7->bAgentMode = true;
					B7->Aggression = 0.5f;
					B7->Greed = 0.5f;
					B7->Caution = 0.5f;
					B7->RegisterComponent();
					B7->InitBot(6, 4242, FVector::ZeroVector, F1RoamRadiusM);
					UE_LOG(LogTemp, Warning,
					       TEXT("[ECON] EconSim: プレイヤー機にも agent 脳を装着（7 機対称 = §8 の計器）"));
				}
			}
		}
	}
	// ---- [ECON] 10s テレメトリ（両 preset で出す = ロールバック比較の計器を同じにする）----
	if (T >= V43EconLogT && T > 1.f)
	{
		V43EconLogT = T + 10.f;
		TArray<AXGearPawn*> Ps;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			if (!It->bSessionFrozen) { Ps.Add(*It); }
		}
		Ps.Sort([](const AXGearPawn& A, const AXGearPawn& B) { return A.Score > B.Score; });
		FString Row;
		for (AXGearPawn* P : Ps)
		{
			Row += FString::Printf(TEXT("%s:%.0f:e%d,"), *P->GetName(), P->Score, P->EvoStage);
		}
		const float Gap12 = (Ps.Num() >= 2) ? (Ps[0]->Score - Ps[1]->Score) : 0.f;
		// 🔴 v44 §2 陰性対照: 1 位の周辺 PE 密度が他順位と同分布であること（順位バイアス集結の不在証明）
		float Dens1 = 0.f, DensRest = 0.f;
		{
			int32 NR = 0;
			for (int32 pi = 0; pi < Ps.Num(); ++pi)
			{
				int32 NNear = 0;
				for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
				{
					if (Mi->MobState == EMobState::Dead || MobSpanM(Mi->ModelKey) > 10.f) { continue; }
					if (FVector::Dist2D(Mi->GetActorLocation(),
					                    Ps[pi]->GetActorLocation()) / M2CM <= 40.f)
					{
						++NNear;
					}
				}
				if (pi == 0) { Dens1 = float(NNear); }
				else { DensRest += float(NNear); ++NR; }
			}
			DensRest = (NR > 0) ? DensRest / float(NR) : 0.f;
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[ECON] t=%03.0f 幕=%d 先頭=%s gap12=%.0f 撃墜(bot)=%d PE密度(40m) 1位=%.0f 他平均=%.1f | %s"),
		       T, V43CurrentAct() + 1, Ps.Num() ? *Ps[0]->GetName() : TEXT("-"), Gap12,
		       V43BotShootdowns, Dens1, DensRest, *Row);
	// 🔴 v47 §8: 首位交代（開始 20s 以降 = 初期の入れ替わりノイズを除外）
	if (Ps.Num() > 0 && T > 20.f)
	{
		const FString Lead = Ps[0]->GetName();
		if (!V47PrevLeader.IsEmpty() && Lead != V47PrevLeader)
		{
			Announce(2, FString::Printf(TEXT("首位交代 — %s"),
			                            Ps[0]->IsPlayerControlled() ? TEXT("X-GEAR") : TEXT("RIVAL")));
		}
		V47PrevLeader = Lead;
	}
		// 🔴 v62-10 C-16 観測: **「狩っていない」を持続状態として census**（docs/56 §1b）。
		//   「捕獲イベントが N 件あった」では「その間ずっと狩っていたか」を証明できない。
		//   10s ごとに **その瞬間の在庫**（狩っている機数 / 無狩り連続秒 / 枝の内訳）を出す。
		{
			int32 NHunt = 0, NBot = 0;
			float WorstStreak = 0.f;
			FString WorstWho(TEXT("-"));
			TMap<FString, int32> SrcHist;
			for (AXGearPawn* P : Ps)
			{
				const UXGearBotBrain* Br = P->FindComponentByClass<UXGearBotBrain>();
				if (!Br || !Br->bAgentMode) { continue; }
				++NBot;
				if (Br->HuntIsHuntingNow()) { ++NHunt; }
				if (Br->HuntNoHuntSec() > WorstStreak)
				{
					WorstStreak = Br->HuntNoHuntSec();
					WorstWho = P->GetName();
				}
				SrcHist.FindOrAdd(UXGearBotBrain::GoalSrcName(Br->HuntGoalSrc())) += 1;
			}
			FString Hist;
			for (const TPair<FString, int32>& Kv : SrcHist)
			{
				Hist += FString::Printf(TEXT("%s=%d "), *Kv.Key, Kv.Value);
			}
			int32 NPeAlive = 0, NPeLev = 0;
			for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
			{
				if (Mi->MobState == EMobState::Dead || Mi->GameplaySpanM() > 10.f) { continue; }
				++NPeAlive;
				if (Mi->IsLevitating()) { ++NPeLev; }
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[BOT-HUNT-CENSUS] t=%03.0f 狩っている %d/%d 機 ｜ 無狩り最長連続 %.0fs(%s) ｜ "
			            "PE 在庫 %d(浮上 %d) ｜ 枝の在庫: %s"),
			       T, NHunt, NBot, WorstStreak, *WorstWho, NPeAlive, NPeLev, *Hist);
		}
		// 🔴 v45.1（裁定 案B 条件2）: Energy 収支の実計器。クリスタル撤去で経済が痩せないかを
		//   受動回復だけの世界で実測する（agent は Energy チートなし = BotWorstCase 専用のため有効。
		//   [REJECT] は EconSim で発火抑止済み = 拒否数は計器にならない。残量の分布を直接見る）
		{
			float EnSum = 0.f, EnMin = 1.f;
			int32 NLow = 0;
			for (AXGearPawn* P : Ps)
			{
				const float En = P->Energy / EnergyMax;
				EnSum += En;
				EnMin = FMath::Min(EnMin, En);
				if (En < 0.25f) { ++NLow; }
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[ECON-EN] t=%03.0f Energy 平均 %.0f%% / 最小 %.0f%% / <25%% %d 機（受動回復のみの収支 = クリスタル撤去後の健全性）"),
			       T, Ps.Num() ? EnSum / Ps.Num() * 100.f : 0.f, EnMin * 100.f, NLow);
		}
		int32 Alive[4], Total = 0;
		V43Census(Alive, Total);
		// 🔴 v44 §3-2 埋まりゲート: 全生存 PE の「底面 − 接地」が帯内かを 10s ごとに機械判定
		int32 NBuried = 0, NFloat = 0, NChk = 0;
		float WorstCm = 0.f;
		for (TActorIterator<AXGearMob> Bi(GetWorld()); Bi; ++Bi)
		{
			AXGearMob* BM = *Bi;
			if (BM->MobState == EMobState::Dead || BM->IsLevitating()
			    || MobSpanM(BM->ModelKey) > 10.f) { continue; }
			++NChk;
			const FVector BL = BM->GetActorLocation();
			FHitResult BHit;
			FCollisionQueryParams BQ(SCENE_QUERY_STAT(V44Ground), false, BM);
			if (!GetWorld()->LineTraceSingleByChannel(
					BHit, BL + FVector(0, 0, 800.f), BL - FVector(0, 0, 3000.f), ECC_Visibility, BQ))
			{
				continue;
			}
			const float BottomCm = BL.Z - BM->GroundOffsetCm() + 4.f;   // オフセット定義の逆算（+4 は clearance）
			const float GapCm = BottomCm - BHit.ImpactPoint.Z;
			if (GapCm < V44::GroundBandLoCm) { ++NBuried; }
			else if (GapCm > V44::GroundBandHiCm) { ++NFloat; }
			if (FMath::Abs(GapCm) > FMath::Abs(WorstCm)) { WorstCm = GapCm; }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[ECON-PE] t=%03.0f 幕=%d S=%d M=%d L=%d XL=%d / 管理 %d（目標比 S%.0f%% M%.0f%% L%.0f%% XL%.0f%%）| 接地 v44: 埋まり %d 浮き %d / %d（worst %+.0fcm 帯 %.0f〜%.0f）%s"),
		       T, V43CurrentAct() + 1, Alive[0], Alive[1], Alive[2], Alive[3], Total,
		       V43::Comp[V43CurrentAct()][0] * 100.f, V43::Comp[V43CurrentAct()][1] * 100.f,
		       V43::Comp[V43CurrentAct()][2] * 100.f, V43::Comp[V43CurrentAct()][3] * 100.f,
		       NBuried, NFloat, NChk, WorstCm, V44::GroundBandLoCm, V44::GroundBandHiCm,
		       (NBuried == 0) ? TEXT("✅") : TEXT("🔴 埋まりあり（不具合47）"));
		// 🔴 v45 §1 接近ベクトルゲート: 任意の機体 40m 内の PE について、10s 間の移動ベクトルの
		//   **機体方向成分**をサンプル。全マッチ平均 ≈0 = 「PE は機体へ接近しない」の統計証明（常設）。
		{
			const double NowS = GetWorld()->GetTimeSeconds();
			const float DtW = (V45MobPrevT > 0.0) ? float(NowS - V45MobPrevT) : 0.f;
			float WinSum = 0.f;
			int32 WinN = 0;
			TMap<TWeakObjectPtr<AXGearMob>, FVector> NewPos;
			for (TActorIterator<AXGearMob> Ai(GetWorld()); Ai; ++Ai)
			{
				AXGearMob* AM = *Ai;
				if (AM->MobState == EMobState::Dead || AM->IsLevitating()
				    || MobSpanM(AM->ModelKey) > 10.f) { continue; }
				const FVector Cur = AM->GetActorLocation();
				NewPos.Add(AM, Cur);
				if (DtW < 1.f) { continue; }
				const FVector* Prev = V45MobPrevPos.Find(AM);
				if (!Prev) { continue; }
				const FVector Move = (Cur - *Prev) / FMath::Max(DtW, 0.1f) / M2CM;   // m/s
				// 🔴 v46 較正①: respawn/臨時湧き/幕再構成の**瞬間移動差分**を除外。
				//   実走（2026-08-28 Ric セッション）で +11.03 m/s の標本 1 つがマッチ平均を +0.57 汚染し
				//   偽陽性 🔴 を出した。歩幅が物理移動で不可能（> ApproachTeleportMps）なら標本にしない。
				if (Move.Size2D() > V46::ApproachTeleportMps)
				{
					++V46ApproachSkipTp;
					continue;
				}
				// 🔴 v46 較正②: 狩場イベントの**中立スポット吸引**（v44 §2b・承認済み設計）は
				//   「機体へ寄る」ではなく「スポットへ寄る」。集結窓 + 吸引圏の標本は本ゲートから外す
				//   （イベント参加は [EVENT] 参加率が別途測っている = 計器の分業）。
				if (HuntUntil > 0.f && bHuntGathered
				    && FVector::Dist2D(Cur, HuntLoc) / M2CM <= V44::HuntPullRM + 15.f)
				{
					++V46ApproachSkipHunt;
					continue;
				}
				// 最寄り機体の方向
				AXGearPawn* NearP = nullptr;
				float NearD = 40.f * M2CM;
				for (TActorIterator<AXGearPawn> Pi(GetWorld()); Pi; ++Pi)
				{
					if (Pi->IsDying() || Pi->bSessionFrozen) { continue; }
					const float D = FVector::Dist2D(Pi->GetActorLocation(), Cur);
					if (D < NearD) { NearD = D; NearP = *Pi; }
				}
				if (!NearP) { continue; }
				const FVector ToPawn = (NearP->GetActorLocation() - *Prev).GetSafeNormal2D();
				const float Toward = FVector::DotProduct(FVector(Move.X, Move.Y, 0.f), ToPawn);
				WinSum += Toward;
				++WinN;
			}
			V45MobPrevPos = NewPos;
			V45MobPrevT = NowS;
			if (WinN > 0)
			{
				V45ApproachSum += WinSum;
				V45ApproachN += WinN;
				const float MatchAvg = V45ApproachSum / float(V45ApproachN);
				UE_LOG(LogTemp, Warning,
				       TEXT("[ECON-APPROACH] t=%03.0f 窓平均 %+.3f m/s（n=%d）/ マッチ平均 %+.3f m/s（n=%d）"
				            "/ 除外 tp=%d hunt=%d %s"),
				       T, WinSum / float(WinN), WinN, MatchAvg, V45ApproachN,
				       V46ApproachSkipTp, V46ApproachSkipHunt,
				       MatchAvg <= 0.15f ? TEXT("✅ 機体方向成分 ≈0 = 接近なし")
				                         : TEXT("🔴 PE が機体へ寄っている — 未封鎖の経路が残存"));
			}
		}
	}
	if (!GXGearMatchPreset)
	{
		return;   // 以下は v43 のみ（preset 0 = 生態・ラストゴールドなし = 完全復帰）
	}
	// ---- 幕1 初期化: 配置ロスターを開拓構成へ（t≈1s・一度きり）----
	if (!bV43CompInit && T > 1.f)
	{
		bV43CompInit = true;
		int32 Done = 0;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (MobSpanM(It->ModelKey) > 10.f) { continue; }
			FString Key;
			FVector Loc;
			bool bRel = false;
			V43RespawnSpec(*It, Key, Loc, bRel);   // census 逐次更新で目標比へ収束する
			if (Key != It->ModelKey)
			{
				It->RespecModel(Key, nullptr);
				++Done;
			}
		}
		int32 Alive[4], Total = 0;
		V43Census(Alive, Total);
		UE_LOG(LogTemp, Warning,
		       TEXT("[ECON] 開拓の生態を初期化: 再構成 %d 体 → S=%d M=%d L=%d XL=%d / %d（目標 S70%% M30%%）"),
		       Done, Alive[0], Alive[1], Alive[2], Alive[3], Total);
	}
	// ---- 幕境界の再構成: Idle・全機体から 30m 超の個体だけを不足級へ（最大 8 体・各境界一度）----
	const int32 Act = V43CurrentAct();
	if (Act > 0 && !(V43ActRespecDone & (1 << Act)))
	{
		V43ActRespecDone |= (1 << Act);
		int32 Done = 0;
		for (TActorIterator<AXGearMob> It(GetWorld()); It && Done < 8; ++It)
		{
			AXGearMob* M = *It;
			if (MobSpanM(M->ModelKey) > 10.f || M->IsLevitating()) { continue; }
			if (M->MobState != EMobState::Idle && M->MobState != EMobState::Wander
			    && M->MobState != EMobState::Dead) { continue; }
			float NearestM = 1e9f;
			for (TActorIterator<AXGearPawn> Pi(GetWorld()); Pi; ++Pi)
			{
				NearestM = FMath::Min(NearestM,
				                      float(FVector::Dist2D(Pi->GetActorLocation(),
				                                            M->GetActorLocation()) / M2CM));
			}
			if (M->MobState != EMobState::Dead && NearestM < 30.f) { continue; }   // 目の前で変身しない
			FString Key;
			FVector Loc;
			bool bRel = false;
			V43RespawnSpec(M, Key, Loc, bRel);
			if (Key != M->ModelKey)
			{
				M->RespecModel(Key, bRel ? &Loc : nullptr);
				++Done;
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[ECON] 幕%d の生態へ再構成 %d 体（Idle・30m 超のみ = 目の前で変身しない）"),
		       Act + 1, Done);
	}
	// ---- 🔴 v44 §2b 狩場の進行: 予告 → 集結（臨時湧き）→ 散開 ----
	if (HuntUntil > 0.f)
	{
		if (!bHuntGathered && T >= HuntNoticeUntil)
		{
			bHuntGathered = true;
			// 臨時湧き = 現在幕の不足級で N 体（終了後も残す = 掃除は捕獲に任せる）
			int32 Spawned = 0;
			for (int32 i = 0; i < V44::HuntTempSpawns; ++i)
			{
				const float A = 2.f * PI * i / FMath::Max(1, V44::HuntTempSpawns);
				const FVector L = HuntLoc + FVector(FMath::Cos(A), FMath::Sin(A), 0.f)
					* FMath::FRandRange(4.f, 14.f) * M2CM;
				// 🔴 遅延スポーン: ModelKey を BeginPlay **前**に焼く（未設定だと MobSpecs 不在エラー = 冷ラン実測）
				int32 Alive2[4], Total2 = 0;
				V43Census(Alive2, Total2);
				int32 Cls2 = 0;
				float Def2 = -1e9f;
				for (int32 c = 3; c >= 0; --c)
				{
					const float D2 = V43::Comp[V43CurrentAct()][c] * float(Total2) - float(Alive2[c]);
					if (D2 > Def2 + 0.01f) { Def2 = D2; Cls2 = c; }
				}
				const FString HKey = V43PickSpecies(Cls2);
				const FTransform HTf(FRotator::ZeroRotator, L);
				if (AXGearMob* M = GetWorld()->SpawnActorDeferred<AXGearMob>(
						AXGearMob::StaticClass(), HTf, nullptr, nullptr,
						ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn))
				{
					M->ModelKey = HKey;
					M->FinishSpawning(HTf);
					M->RespecModel(HKey, &L);   // メッシュ + 寸法 + 接地（BeginPlay はメッシュを持たない）
					// 🔴 v157 §1 裁定: **v150 の「金色を試合全体へ」を撤回**（Ric 実走で不合格）。
					//   金色は王の刻の専有にする。ここでは金色にしない。
					// 🔴 v145 §1 陰性対照: 幕1 の湧きで同じ漏斗を取る
					if (SessionTime() < V43::SES_Act1EndSec)
					{
						M->FunnelTag = 1;
						M->FunnelBornT = GetWorld()->GetTimeSeconds();
						FunnelAll.Add(M); XGearFunnel::Ring(1, 0);
					}
					++Spawned;
				}
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVENT] 狩場 集結開始 at (%.0f,%.0f)m — 臨時湧き %d 体 + 周辺 PE 吸引（%.0fs / 中立）"),
			       HuntLoc.X / M2CM, HuntLoc.Y / M2CM, Spawned, V44::HuntDurSec);
		}
		if (T >= HuntUntil)
		{
			HuntUntil = -1.f;
			HuntNoticeUntil = -1.f;
			if (AActor* Pl = HuntPillar.Get()) { Pl->Destroy(); }
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVENT] 狩場 散開 — 臨時湧き分は残す（掃除は捕獲に任せる = docs/44 §2b）"));
		}
	}

	// ---- §2b ラストゴールド: 300s に金の L 級 1 体が中央に確定湧き（全域告知・×3 = 210 点）----
	// 🔴 v62 §4: 王の降臨（既定）はこれを置換する（docs/58 §4a）。KingBoss 0 のときだけ旧挙動。
	if (GXGearKingBoss == 0 && GXGearKingBossNow <= 0.f && !bV43LastGoldDone && T >= V43::LastGoldSec)
	{
		bV43LastGoldDone = true;
		AXGearMob* Pick = nullptr;
		float BestD = -1.f;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			AXGearMob* M = *It;
			if (MobSpanM(M->ModelKey) > 10.f || M->IsLevitating() || M->IsGold()) { continue; }
			if (M->MobState == EMobState::Dead)
			{
				Pick = M;   // 死に待ちが最良（誰の目の前でもない）
				break;
			}
			float NearestM = 1e9f;
			for (TActorIterator<AXGearPawn> Pi(GetWorld()); Pi; ++Pi)
			{
				NearestM = FMath::Min(NearestM,
				                      float(FVector::Dist2D(Pi->GetActorLocation(),
				                                            M->GetActorLocation()) / M2CM));
			}
			if (NearestM > BestD)
			{
				BestD = NearestM;
				Pick = M;
			}
		}
		if (Pick)
		{
			const float Ang = FMath::FRandRange(0.f, 2.f * PI);
			const float R = FMath::FRandRange(V43::CentralMinRM, 40.f) * M2CM;
			FVector Loc(FMath::Cos(Ang) * R, FMath::Sin(Ang) * R, Pick->GetActorLocation().Z);
			// 🔴 v44 較正: L→**XL**（150×3 = 450 点）。§3 の経済拡大（捕獲 ~3 倍）に逆転装置を追従させる
			//   （v44 経済シム実測: 金 210 のままでは終盤 90s の点差を埋められず逆転可能率 33%。
			//    450/上位スコア ~6500 = 7% = docs/43 §2b「それだけで戴冠しない値」は維持）
			Pick->RespecModel(TEXT("MON_CRUSHER_TITAN"), &Loc);
			// 🔴 v169 §0（docs/73 §6.2）: **銀（×2）を廃止**。外の 2 経路は**通常 PE（×1）**。
			//   ×2 は v160 でディレクターが考案したもので Ric が求めたものではない。
			//   「×2 の個体を通常と呼ぶ」と名前と値が乖離する（§5.30 を壊す）ので、
			//   値ごと通常へ戻す。🔴 等級を付けない = 金色も付かない。
			SetAttract(Loc, TEXT("ラストゴールド"));
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVENT] 🔴 ラストゴールド t=%.0fs: 金の XL 級（%s）が中央 (%.0f,%.0f)m に確定湧き"
			            "（150×3 = 450 点 = 逆転の一手・全域告知）"),
			       T, *Pick->ModelKey, Loc.X / M2CM, Loc.Y / M2CM);
		Announce(3, TEXT("ラストゴールド出現 — 中央"));
		}
	}
}

// 🔴 v62-8 §3 の必須条項の計器（[READ]）: 太陽（方向光）を削除したあと、
//   **王・PE・自機が読めるか**を被写体ごとに測る。
//   docs/56 類型B への対処 = 「フレームが黒くない」ではなく「**その被写体が画面上で何 px を占め、
//   自前の光を持っているか**」を主張する（Luna 可視ゲート v60 §2 と同じ作法）。
//   🔴 これは可視性の**必要条件**であり十分条件ではない。最終判定は実描画（lookdev 実写）を私が見る。
void AXGearF1GameMode::LogReadability()
{
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!PC) { return; }
	int32 VX = 0, VY = 0;
	PC->GetViewportSize(VX, VY);
	if (VX <= 0 || VY <= 0) { return; }
	const float ScrPx = float(VX) * float(VY);
	FVector CamL = FVector::ZeroVector;
	FRotator CamR = FRotator::ZeroRotator;
	PC->GetPlayerViewPoint(CamL, CamR);

	// 被写体の占有率[%]（上端が画面外でも見かけ径で測る = v61 の是正）。
	// 🔴 「半径方向へずらした点を投影して見かけ径にする」やり方は**使わない** —
	//   カメラ平面の近く・背後では投影が暴れ、実測で 6m の番人が 22m で 0.00%、31m で 107.67%
	//   という互いに矛盾する値を出した（= 計器が壊れている。docs/13 §12「計器は自分を測る」）。
	//   代わりに **FOV から角半径**で求める（投影の特異点に依存しない・単調）。
	const float FovDeg = (PC->PlayerCameraManager)
		? PC->PlayerCameraManager->GetFOVAngle() : 90.f;
	const float HalfFovRad = FMath::DegreesToRadians(FMath::Clamp(FovDeg, 10.f, 170.f) * 0.5f);
	const FVector CamFwd = CamR.Vector();
	auto Occupy = [&](const FVector& W, float RadiusCm, bool& bOnScreen) -> float
	{
		bOnScreen = false;
		const FVector To = W - CamL;
		const float Fwd = FVector::DotProduct(To, CamFwd);
		if (Fwd <= 1.f) { return 0.f; }   // 背後・カメラ平面上 = 測らない（0 を「小さい」と読ませない）
		FVector2D C2(-1.f, -1.f);
		if (PC->ProjectWorldLocationToScreen(W, C2))
		{
			bOnScreen = C2.X >= 0.f && C2.Y >= 0.f && C2.X <= float(VX) && C2.Y <= float(VY);
		}
		const float D = FMath::Max(1.f, To.Size());
		const float ThetaR = FMath::Atan2(FMath::Min(RadiusCm, D * 0.99f), D);   // 角半径[rad]
		const float RPx = (ThetaR / HalfFovRad) * (float(VX) * 0.5f);
		return FMath::Min(100.f, PI * RPx * RPx / ScrPx * 100.f);
	};

	auto Line = [&](const TCHAR* Who, AActor* A, float RadiusCm, const TCHAR* Light)
	{
		if (!A) { return; }
		bool bOn = false;
		const float Pct = Occupy(A->GetActorLocation(), RadiusCm, bOn);
		const float DistM = FVector::Dist(CamL, A->GetActorLocation()) / M2CM;
		UE_LOG(LogTemp, Warning,
		       TEXT("[READ] t=%.0fs %s: 距離 %.0fm / 画面占有 %.2f%% / %s / 自前の光=%s"),
		       SessionLimitSec() - SessionRemaining(), Who, DistM, Pct,
		       bOn ? TEXT("画面内") : TEXT("⚠ 画面外（この構図では判定不能）"), Light);
	};

	// ① 自機（前照灯は前方を照らすので自分は照らさない = アンダーグローと環境光が担う）
	AXGearPawn* Me = Cast<AXGearPawn>(PC->GetPawn());
	Line(TEXT("自機"), Me, Me ? Me->SweepRadiusM() * M2CM : 100.f,
	     TEXT("アンダーグロー+前照灯（環境光=SkyLight が床）"));
	// ② 最も近い PE（階級発光 = 自前の点光 MobGlow を持つ）
	{
		AXGearMob* Near = nullptr;
		float Best = TNumericLimits<float>::Max();
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			AXGearMob* M = *It;
			if (!M || M->MobState == EMobState::Dead) { continue; }
			const float D = FVector::Dist(CamL, M->GetActorLocation());
			if (D < Best) { Best = D; Near = M; }
		}
		Line(TEXT("最近 PE"), Near, Near ? Near->GameplaySpanM() * 0.5f * M2CM : 100.f,
		     TEXT("階級発光（MobGlow 点光 + エミッシブ）"));
	}
	// ③ 王（KING_01 は原マテリアル保持 = 外光依存 → v62-8 でシアンの滲む外殻を付与）
	for (TActorIterator<AXGearKing> It(GetWorld()); It; ++It)
	{
		Line(TEXT("王"), *It, V62K::KingSpanM * 0.5f * M2CM,
		     TEXT("シアンの滲む外殻（M_XG_Bleed）+ 眼の点光"));
		break;
	}
	// ④ ガーディアン（= この版で唯一の方向光の持ち主）
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		AXGearWarden* G = *It;
		if (!G) { continue; }
		Line(TEXT("ガーディアン"), G, 600.f, TEXT("視線スポット + 光条コーン（唯一の方向光）"));
		break;
	}
	// ⑤ 🔴 v62-8 §1 の**置換**ゲート（通時）: 起動時の census だけでは
	//   「その時点に大 PE が居ない」で ⚠ 判定不能に終わる（実測でそうなった）。
	//   大 PE は幕が進むほど増えるので、[READ] と同じ 5s 刻みで通時に測る。
	{
		int32 NBigPe = 0, NShell = 0, NRingLeft = 0;
		for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
		{
			AXGearMob* M = *Mi;
			if (!M || M->MobState == EMobState::Dead) { continue; }
			if (M->GameplaySpanM() < V62P::BigPeSpanThreshM || M->IsActivePE()) { continue; }
			++NBigPe;
			if (M->HasBleedShell()) { ++NShell; }
			if (M->HasFootRingDisc()) { ++NRingLeft; }
		}
		if (NBigPe > 0)   // 対象 0 体のときは黙る（⚠ を毎 5s 出しても情報がない）
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[READ] t=%.0fs 大 PE の存在感: 対象 %d 体 / 滲む外殻 %d 体 / 足元円盤 %d 体 → %s"),
			       SessionLimitSec() - SessionRemaining(), NBigPe, NShell, NRingLeft,
			       (NRingLeft == 0 && NShell == NBigPe)
			           ? TEXT("✅ 全数が外殻へ置換（撤去だけで終わっていない）")
			           : TEXT("🔴 置換されていない個体がある"));
		}
	}
}

void AXGearF1GameMode::SpawnChordWalls(int32 Idx, bool bBlocking)
{
	// 🔴 v62-8 §3（Ric 裁定）: **蛍光色の壁 = この弦封鎖壁**を削除する。
	//   同定（推測でなく名指し / docs/46 §1 の作法）— Ric の「ピンクの板状オブジェクト」の 4 属性一致:
	//     ① 壁である        … 弦封鎖壁（AStaticMeshActor・Tag=XG_WALL/XG_NOCLIMB）
	//     ② 板状である      … Cube を厚み 0.5m（予告）/ 1.6m（封鎖）× 高さ 7.0m × 幅 25m に潰した板
	//     ③ ピンクである    … M_XG_ChordWall = emissive (1.00, 0.12, 0.30) × 3.0（10_build_f2.py:780）
	//     ④ 蛍光色に光る    … 加えて WarnLight = 同色の点光 5000lm（予告）/ 9000lm（封鎖）
	//   この 4 条件を同時に満たすオブジェクトは本作にこれ 1 種しかない（他のマゼンタは
	//   ゲートの点光と Zone C の色で、いずれも「板」ではない）。
	//   撤退の整合: v62-7 が外縁封鎖を全撤廃して「場所が殺す」→「王が引き寄せる」へ文法を変えたので、
	//   残っていた強制封鎖の家具を消すのは**同じ裁定の続き**である。
	//   🔴 失われる機能 = **弦の封鎖そのもの**（t≈SES_Chord1/2Sec で弦が閉じ、弦内の機体を外周へ
	//   押し出す挙動）。ロールバックは `xgear.ChordWall 1`（コード・材・定数は台帳保持）。
	if (GXGearChordWall == 0)
	{
		if (!bChordWallRetireLogged)
		{
			bChordWallRetireLogged = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[SESSION] 🔴 v62-8 §3 弦封鎖壁を撤廃（= Ric 指摘の「蛍光色のピンクの板」）: "
			            "同定 = AStaticMeshActor + Cube 板（%.1f×%.1f×%.1fm）× 材 M_XG_ChordWall"
			            "（emissive 1.00/0.12/0.30 ×3.0）+ 同色点光 5000/9000lm、位置 ±%.0fm の弦入口。"
			            "失われる機能 = 弦の封鎖と押し出し（ロールバック = xgear.ChordWall 1）"),
			       CHORD_HalfWM * 2.f, 1.6f, CHORD_WallHM, CHORD_GateAtM);
		}
		return;
	}
	// Idx 0 = 南北の弦（x≈0 を Y 方向に走る）/ Idx 1 = 東西の弦（y≈0 を X 方向に走る）
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	UMaterialInterface* WallMat = LoadObject<UMaterialInterface>(
		nullptr, TEXT("/Game/XGear/Materials/M_XG_ChordWall.M_XG_ChordWall"));
	for (int32 S = 0; S < 2; ++S)
	{
		const float Sign = (S == 0) ? 1.f : -1.f;
		const FVector Loc = (Idx == 0)
			? FVector(0.f, Sign * CHORD_GateAtM * M2CM, CHORD_WallHM * 0.5f * M2CM)
			: FVector(Sign * CHORD_GateAtM * M2CM, 0.f, CHORD_WallHM * 0.5f * M2CM);
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AStaticMeshActor* W = GetWorld()->SpawnActor<AStaticMeshActor>(
			AStaticMeshActor::StaticClass(), Loc, FRotator::ZeroRotator, SP);
		if (!W)
		{
			continue;
		}
		W->Tags.Add(FName(TEXT("XG_NOCLIMB")));   // v51 §5: 弦封鎖壁 = 正面必登の除外（登れてはならない）
		UStaticMeshComponent* MC = W->GetStaticMeshComponent();
		MC->SetMobility(EComponentMobility::Movable);
		if (Cube)
		{
			MC->SetStaticMesh(Cube);
		}
		if (WallMat)
		{
			MC->SetMaterial(0, WallMat);
		}
		// 予告中は薄い板（当たらない）→ 封鎖時に厚く + ブロック
		const float ThickM = bBlocking ? 1.6f : 0.5f;
		const FVector Scale = (Idx == 0)
			? FVector(CHORD_HalfWM * 2.f / 1.f, ThickM, CHORD_WallHM)
			: FVector(ThickM, CHORD_HalfWM * 2.f / 1.f, CHORD_WallHM);
		MC->SetWorldScale3D(Scale);
		MC->SetCollisionEnabled(bBlocking ? ECollisionEnabled::QueryAndPhysics
		                                  : ECollisionEnabled::NoCollision);
		W->Tags.Add(FName(TEXT("XG_WALL")));
		// 発光警告（30 秒前から光り、封鎖後は点灯し続ける）
		UPointLightComponent* L = NewObject<UPointLightComponent>(W, TEXT("WarnLight"));
		L->SetupAttachment(MC);
		L->RegisterComponent();
		L->SetRelativeLocation(FVector(0.f, 0.f, 0.6f));
		L->SetIntensity(bBlocking ? 9000.f : 5000.f);
		L->SetAttenuationRadius(30.f * M2CM);
		L->SetLightColor(FLinearColor(1.0f, 0.12f, 0.30f).ToFColor(true));
		L->SetCastShadows(false);
		ChordWalls[Idx].Add(W);
	}
}

void AXGearF1GameMode::CloseChord(int32 Idx)
{
	// 予告用の薄板を捨て、ブロックする壁へ置き換える
	for (TWeakObjectPtr<AActor>& W : ChordWalls[Idx])
	{
		if (W.IsValid())
		{
			W->Destroy();
		}
	}
	ChordWalls[Idx].Empty();
	SpawnChordWalls(Idx, true);
	bChordClosed[Idx] = true;
	// 🔴 v133 §1 / docs/56 §4: **発火も名乗る**（検査に文を読ませない）。
	//   v133a で時刻表は XGDATA 化したが、**発火側は文のまま**だった。
	//   そのため検査は `弦1封鎖` を探し、ログの `弦1 封鎖`（HUD の予告カウントダウン）を
	//   偶然拾うか、拾えずに「発火ログなし」と言っていた（半角スペース 1 個の食い違い）。
	//   🔴 空白を足す対症療法ではなく、**発火の事実そのものを機械可読にする**。
	XGearData::FRec(TEXT("event"))
		.Add(TEXT("name"), FString::Printf(TEXT("弦%d封鎖"), Idx + 1))
		.Add(TEXT("at"), (float)SessionTime())
		.Emit();

	// 🔴 閉じ込め即死の禁止（Ric 指示）: 封鎖時に弦内に居た機体は外周側へ押し出す
	int32 NPush = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsDying())
		{
			continue;
		}
		const FVector L = P->GetActorLocation();
		const float Along = (Idx == 0) ? L.Y / M2CM : L.X / M2CM;
		const float Across = (Idx == 0) ? L.X / M2CM : L.Y / M2CM;
		if (FMath::Abs(Across) > CHORD_HalfWM || FMath::Abs(Along) > CHORD_GateAtM)
		{
			continue;   // 弦の外
		}
		const float Sign = (Along >= 0.f) ? 1.f : -1.f;
		const FVector To = (Idx == 0)
			? FVector(L.X, Sign * CHORD_PushToM * M2CM, L.Z)
			: FVector(Sign * CHORD_PushToM * M2CM, L.Y, L.Z);
		P->SetActorLocation(To, false, nullptr, ETeleportType::TeleportPhysics);
		const FVector Dir = (Idx == 0) ? FVector(0.f, Sign, 0.f) : FVector(Sign, 0.f, 0.f);
		P->ApplyClashKnockback(Dir, CHORD_PushMps);
		++NPush;
		UE_LOG(LogTemp, Warning,
		       TEXT("[SESSION] 押し出し %s（弦%d 内に居た → 外周 %.0fm へ / 閉じ込め即死は禁止）"),
		       *P->GetName(), Idx + 1, CHORD_PushToM);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[SESSION] 弦%d 封鎖（%s / 壁 %d 枚・押し出し %d 体）t=%.0fs"),
	       Idx + 1, Idx == 0 ? TEXT("南北") : TEXT("東西"), ChordWalls[Idx].Num(), NPush,
	       SessionTime());
}

// 🔴 実測: SpawnActor は **BeginPlay をその場で走らせる**ため、後から SpawnTag を代入しても
//    ログには既定値が出る（v12 初回ランで JURBOUND が CHORD と記録された）。
//    → SpawnActorDeferred で **タグを設定してから FinishSpawning** する。
AXGearOrb* AXGearF1GameMode::SpawnOrbAt(const FVector& Loc, const FString& Tag, float LifeSec,
                                        float SizeM)
{
	const FTransform TF(FRotator::ZeroRotator, Loc);
	if (AXGearOrb* O = GetWorld()->SpawnActorDeferred<AXGearOrb>(
			AXGearOrb::StaticClass(), TF, nullptr, nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
	{
		O->SpawnTag = Tag;
		O->LifeSec = LifeSec;
		O->SizeM = SizeM;   // v56 §3: BeginPlay 前に入れる（Deferred の意味）
		// v25: 定期湧きは廃止したので、残る全てのオーブは**一度きり**（v31 RAIN = オーブ雨も同様）
		O->bOneShot = (Tag == TEXT("DROP") || Tag == TEXT("SEED") || Tag == TEXT("RAIN"));
		O->FinishSpawning(TF);
		// 🔴 v55 §2a（docs/54・不具合59）: 「執行点から飛散 → 転がって停止」の物理感。
		//   方位は**決定論的に散らす**（乱数を毎回引くと同じ検査が再現しない = 検査できない散らばりになる）。
		{
			static int32 ScatterSeq = 0;
			const float Th = FMath::DegreesToRadians(float((ScatterSeq * 137) % 360));
			const float Sp = V55::DebrisScatMps * (0.55f + 0.45f * float((ScatterSeq * 31) % 7) / 6.f);
			++ScatterSeq;
			O->LaunchScatter(FVector(FMath::Cos(Th) * Sp, FMath::Sin(Th) * Sp,
			                         Sp * V55::DebrisScatUpK) * M2CM);
		}
		return O;
	}
	return nullptr;
}

// 🔴 v55 §2a: **全散布点**の接地を機械判定する（docs/54 §4「浮遊・埋没 0」）。
//   Ric の所見は「空中に浮いている」= 目視。目視で直したかは目視でしか確かめられない…では
//   同じ穴に落ちるので、**底面と地面の差を全粒ぶん数える**。
//   ⚠ 静止していない粒（落下中）は判定対象外 — 落ちている途中は浮いていて当然。
//     ただし「いつまでも静止しない粒」も欠陥なので、未静止数も併記する。
// 🔴 v56.1: **「的」は 2 つある。別々に数える。**
//   ① 地上の的 = 活性 PE の上（AXGearMob::ActiveTargetComp / docs/51 §2）— 活性のみ
//   ② 輸送の的 = 捕獲ドローンの上（AXGearCaptureDrone::Balloon / docs/39 §2a）— 全捕獲
//   v56 で私はこの 2 つを取り違え、Ric の「§4 地上の的は活性のみ」を②に当てて
//   奪取経済を止めた。**合算で数えていたら気づけない**（類型 C）。
void AXGearF1GameMode::LogTargetSeparation(const TCHAR* Why)
{
	int32 NGround = 0, NGroundNonActive = 0, NTransport = 0;
	int32 NGroundNoRig = 0;   // v58 §2: rig の無い個体に的が付いた数（= 二足バルーン。0 が条件）
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (It->MobState == EMobState::Dead) { continue; }
		if (It->IsActiveTargetLive()) { ++NGround; }
		if (!It->IsActivePE() && It->IsActiveTargetLive()) { ++NGroundNonActive; }
		// v58 §2: 的が生きているのに rig（ActiveSkel）が無い = 二足の元メッシュに的が浮いている
		if (It->IsActiveTargetLive() && !It->HasActiveRig()) { ++NGroundNoRig; }
	}
	for (TActorIterator<AXGearCaptureDrone> It(GetWorld()); It; ++It)
	{
		if (It->IsBalloonLive()) { ++NTransport; }
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[FEAT] v58 的の分離（%s）: ①地上（活性 PE）%d 体〔非活性 %d・**rig 無し %d** = どちらも 0 が条件〕"
	            " / ②輸送（捕獲ドローン）%d 基 ｜ 活性 PE 生成 %s %s"),
	       Why, NGround, NGroundNonActive, NGroundNoRig, NTransport,
	       GXGearActivePE ? TEXT("ON") : TEXT("OFF（A/B）"),
	       (NGroundNonActive == 0 && NGroundNoRig == 0)
		       ? TEXT("✅")
		       : TEXT("🔴 二足/静止 PE に的が付いている（v58 §2 違反）"));
}

void AXGearF1GameMode::LogDebrisGrounding(const TCHAR* Why)
{
	int32 N = 0, NSettled = 0, NFloat = 0, NBuried = 0;
	float WorstFloat = 0.f, WorstBuried = 0.f;
	// 🔴 v56 §3: **種別ごと**に数える。v55 の census は全 AXGearOrb をまとめて数えていたので、
	//   「執行ドロップ（DROP）が出ているか」を単独では一度も測っていなかった
	//   （RAIN/SEED が居れば数は埋まる）。数えている対象を分けないと、
	//   「粒はある」と「執行の粒はある」が混ざる。
	int32 NDrop = 0, NRain = 0, NOther = 0;
	float MinSizeM = 1e9f, MaxSizeM = 0.f;
	for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
	{
		AXGearOrb* O = *It;
		if (!O)
		{
			continue;
		}
		// 🔴 落ちている**途中**の粒は判定対象外 — 落下中に浮いているのは当然。
		//   ただし「いつまでも静止しない」も欠陥なので、齢 3s を超えたものだけを母数にする。
		if (O->AgeSec() < 3.f)
		{
			continue;
		}
		++N;
		if (O->SpawnTag == TEXT("DROP")) { ++NDrop; }
		else if (O->SpawnTag == TEXT("RAIN")) { ++NRain; }
		else { ++NOther; }
		{
			const float SzM = O->VisualSizeM();
			MinSizeM = FMath::Min(MinSizeM, SzM);
			MaxSizeM = FMath::Max(MaxSizeM, SzM);
		}
		if (!O->IsSettled())
		{
			continue;
		}
		++NSettled;
		const float Gap = O->GroundGapCm();
		if (Gap > V55::DebrisGapTolCm)
		{
			++NFloat;
			WorstFloat = FMath::Max(WorstFloat, Gap);
		}
		else if (Gap < -V55::DebrisGapTolCm)
		{
			++NBuried;
			WorstBuried = FMath::Min(WorstBuried, Gap);
		}
	}
	// 🔴 **何も検査しなかったときに ✅ を出さない。**
	//   初版は「静止した粒だけ測る」ため、粒が 1 つも静止しない状態（= まさに不具合59）でも
	//   「浮遊 0 ✅」を返した。陰性対照を掛けて初めて気づいた
	//   （CLAUDE.md §6「silent pass は silent cap より危険」の実例をまた作っていた）。
	const bool bNothingChecked = (N > 0 && NSettled == 0);
	const TCHAR* Verdict =
		bNothingChecked ? TEXT("🔴 1 つも静止していない = 検査できていない（浮いたままの疑い）")
		: (N == 0)      ? TEXT("—（粒なし）")
		: (NFloat == 0 && NBuried == 0) ? TEXT("✅")
		                               : TEXT("🔴 不具合59 未解決");
	// 🔴 v56 §3: **見えるか**も併記する。「在る・接地している」は真でも、
	//   0.18m は 20m 先で視直径 0.5° = 数ピクセルで**人間には見えない**（不具合60 の正体）。
	const float SeeDeg = (MaxSizeM > 0.f)
		? 2.f * FMath::RadiansToDegrees(FMath::Atan2(MaxSizeM * 0.5f, V56::DebrisSeeDistM))
		: 0.f;
	UE_LOG(LogTemp, Warning,
	       TEXT("[FEAT] v56 粒（%s）: 全 %d〔DROP %d / RAIN %d / 他 %d〕/ 静止 %d / "
	            "浮遊 %d（最悪 +%.1fcm）/ 埋没 %d（最悪 %.1fcm）%s ｜ "
	            "大きさ %.2f〜%.2fm → %.0fm 先で視直径 %.2f° %s"),
	       Why, N, NDrop, NRain, NOther, NSettled,
	       NFloat, WorstFloat, NBuried, WorstBuried, Verdict,
	       (MinSizeM > 1e8f ? 0.f : MinSizeM), MaxSizeM, V56::DebrisSeeDistM, SeeDeg,
	       (N == 0) ? TEXT("")
	                : (SeeDeg >= V56::DebrisSeeMinDeg ? TEXT("✅ 見える")
	                                                  : TEXT("🔴 小さすぎて見えない")));
}

void AXGearF1GameMode::SpawnMineAt(const FVector& Loc, const FString& Tag)
{
	const FTransform TF(FRotator::ZeroRotator, Loc);
	if (AXGearMine* M = GetWorld()->SpawnActorDeferred<AXGearMine>(
			AXGearMine::StaticClass(), TF, nullptr, nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
	{
		M->SpawnTag = Tag;
		M->FinishSpawning(TF);
	}
}

// 🔴 v25 経済の再設計（Ric 指示）: オーブは**執行のドロップ**。定期湧きは廃止した。
//    設計意図 = 「強化したければ誰かが執行された現場へ行くしかない。
//    執行が起きた場所には Guardian が居る = 死体に近づくと自分も死ぬ」（docs/27 §2c の完成形）
void AXGearF1GameMode::DropOrbsAt(const FVector& Loc, int32 EvoStage, const TCHAR* Why,
                                  EXGearKsKind KsDropKind)
{
	// 🔴 v38 §3 粒化: 巨大光球 1〜2 個 → **残骸粒 evo 比例（6/10/16）**。
	//   総価値（orb-unit）は旧オーブ数（1/1/2）を維持し、粒 1 個 = 総価値/粒数 の小数 worth。
	//   → 山を掃除すると旧オーブと同等の進化寄与 = 経済の連続性を構造で担保。
	const int32 Units = ORB_DropBase
		+ FMath::FloorToInt(ORB_DropPerEvoF * FMath::Max(0, EvoStage - 1));   // 1/1/2（不変）
	const int32 N = DebrisCountForEvo(EvoStage);                              // 6/10/16
	const float WorthEach = (N > 0) ? float(Units) / float(N) : 1.f;
	for (int32 i = 0; i < N; ++i)
	{
		const float A = 2.f * PI * i / FMath::Max(N, 1);
		// 山として散らす（中心 1 + 同心リング）。掃除機で集める距離感 = ORB_DropSpreadM 内
		const float R = (i == 0) ? 0.f
			: ORB_DropSpreadM * M2CM * (0.35f + 0.65f * float(i % 3) / 2.f);
		if (AXGearOrb* D = SpawnOrbAt(
				FVector(Loc.X + R * FMath::Cos(A), Loc.Y + R * FMath::Sin(A), Loc.Z + 0.6f * M2CM),
				TEXT("DROP"), ORB_DropLifeSec, V56::DebrisSizeForEvo(EvoStage)))
		{
			D->SetWorth(WorthEach);
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[ORB] 🔴 執行 残骸粒 %d 個（%s / evo%d / 総価値 %d unit・粒 worth %.3f / 寿命 %.0fs）"
	            "at (%.0f,%.0f)m — 近づいて吸い集める（巨大光球は撤廃 = docs/38 §3）"),
	       N, Why, EvoStage, Units, WorthEach, ORB_DropLifeSec, Loc.X / M2CM, Loc.Y / M2CM);
	// v31 タスク3: 執行閃光には COLLECT 偏重の徘徊機体も**必ず反応**する（腰を上げる）
	// 🔴 v63（docs/60 §1.2）: **執行するたびに Debris と一緒に 1 個**落ちる。
	//   種別は 50:50 で抽選（CFG）。[Q]1 初期 = **誰でも拾える**（Debris と同じ作法）。
	//   census は種別を分けて数える（docs/56 §1f = 合算しない）。
	{
		// 🔴 v71 / docs/62 §1.1: **抽選を廃止**。落ちるのは**執行者が装備している 1 種**。
		//   [F] 「その機体」は執行者/被執行者どちらとも読めるが、装備は本人の選択なので
		//   **執行者の装備が報酬として実体化する**と解した（Ric 裁定で反転可）。
		const EXGearKsKind K = KsDropKind;
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AXGearKillstreak* KS = GetWorld()->SpawnActor<AXGearKillstreak>(
				AXGearKillstreak::StaticClass(),
				Loc + FVector(0.f, 0.f, 0.8f * M2CM), FRotator::ZeroRotator, SP))
		{
			KS->Setup(K);
			// 🔴 種別を分けて計上（docs/56 §1f = 合算しない）。不死鳥枠も独立に数える。
			if (K == EXGearKsKind::FourWayGun)    { ++KsDrop4Way; }
			else if (K == EXGearKsKind::Foxhound) { ++KsDropFox; }
			else                                  { ++KsDropPhx; }
			UE_LOG(LogTemp, Warning,
			       TEXT("[KS-CENSUS] 執行 %d 回目 → 落下 のべ 4WayGun %d / フォックスハウンド %d"
			            " / 不死鳥 %d（**種別を分けて計上** = 合算しない / 合計 %d = 執行数と一致すべき）"),
			       ++KsExecCount, KsDrop4Way, KsDropFox, KsDropPhx,
			       KsDrop4Way + KsDropFox + KsDropPhx);
		}
	}
	SetAttract(Loc, TEXT("執行閃光"));

	// ---- v29 改訂4: 執行の閃光（Ric「フィールド全体へ場所を知らしめ、機体が群がることを誘導」）----
	// 🔴 白 = デスボックスの言語（turf ball の**自機色・細い定常柱**とは 色/太さ/持続 で差別化 = docs/16）。
	//    全員に等しく見える情報 = §2.1「世界の側を変える」に属し、計器は嘘をつかない。
	// v30: xgear.ExecFlash 0 で閃光+白柱を出さない（不具合32 の切り分け/応急。経済は不変）
	if (GXGearExecFlash != 0)
	{
		FActorSpawnParameters FSP;
		FSP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (APointLight* FL = GetWorld()->SpawnActor<APointLight>(
			APointLight::StaticClass(), Loc + FVector(0, 0, 800.f), FRotator::ZeroRotator, FSP))
		{
			FL->SetMobility(EComponentMobility::Movable);
			if (UPointLightComponent* PC2 = FL->PointLightComponent)
			{
				PC2->SetIntensity(EXEC_FlashLm);
				PC2->SetAttenuationRadius(EXEC_FlashRM * M2CM);
				PC2->SetLightColor(FColor(255, 244, 235));
				PC2->SetCastShadows(false);
			}
			FL->SetLifeSpan(EXEC_FlashSec);
		}
		// ══════ 🔴 v162 §2c（docs/70 §3）: **執行後の光の支柱を出さない** ══════
		//   理由 = これは **幾何形の光**（/Engine/BasicShapes/Cylinder を 1.8×1.8×60m に
		//   伸ばし、発光マテリアルを貼ったもの）。docs/13 §25z「光を錐・板・帯として置かない」
		//   に正面から反している。ガーディアンの三角錐が却下されたのと同じ型。
		//   🔴 **目的（執行の場所を遠くに知らせる）は残っている。**消すのは実装であって
		//      目的ではないので、同じ場所の**実ライト EXEC_Flash は消していない**
		//      （2.0e7 lm / 半径 180m / 1.2s = これが「遠くに知らせる」本体）。
		//   ⚪ `xgear.ExecColumn 1` で戻る。
		if (GXGearExecColumn != 0)
		if (AStaticMeshActor* Col = GetWorld()->SpawnActor<AStaticMeshActor>(
			AStaticMeshActor::StaticClass(), Loc + FVector(0, 0, EXEC_ColumnHM * 0.5f * M2CM),
			FRotator::ZeroRotator, FSP))
		{
			Col->SetMobility(EComponentMobility::Movable);
			UStaticMeshComponent* CM = Col->GetStaticMeshComponent();
			if (UStaticMesh* Cyl = LoadObject<UStaticMesh>(
				nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
			{
				CM->SetStaticMesh(Cyl);
			}
			CM->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			CM->SetWorldScale3D(FVector(1.8f, 1.8f, EXEC_ColumnHM));
			if (UMaterialInstanceDynamic* WMid = XGearMakeGlowMid(
				Col, FLinearColor(1.f, 0.96f, 0.92f), 3.2f))
			{
				CM->SetMaterial(0, WMid);
			}
			Col->SetLifeSpan(EXEC_ColumnSec);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[ORB] 執行閃光 at (%.0f,%.0f)m（%.1e lm / 半径 %.0fm %.1fs）｜ 白柱 %s"),
		       Loc.X / M2CM, Loc.Y / M2CM, EXEC_FlashLm, EXEC_FlashRM, EXEC_FlashSec,
		       (GXGearExecColumn != 0)
		           ? TEXT("あり（xgear.ExecColumn 1）")
		           : TEXT("🔴 v162 §2c で保留中（§25z = 幾何形の光 / docs/70 §3）"));
	}
}

void AXGearF1GameMode::SpawnEconomy()
{
	bEconomySpawned = true;
	int32 NOrb = 0, NMine = 0;
	// ① 管轄内（中立には湧かない = 危険地帯へ行く動機の物理化 / docs/27 E-3）
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (!It->bTerritorial)
		{
			continue;
		}
		const FVector C = It->PatrolCenter;
		for (int32 k = 0; k < 2; ++k)
		{
			const float Ang = (k == 0) ? 0.6f : 3.6f;
			const FVector L(C.X + FMath::Cos(Ang) * ORB_JurInsetM * M2CM,
			                C.Y + FMath::Sin(Ang) * ORB_JurInsetM * M2CM,
			                C.Z + 2.2f * M2CM);
			// 🔴 v25: 管轄内の定期湧きは**廃止**（Ric「球体が多すぎてステージの雰囲気を崩す」）。
			//    オーブは執行のドロップのみ = DropOrbsAt()。
			//    ただし**開始時の最小配置だけ残す**（執行が起きるまで進化経路がゼロになるのを防ぐ保険）。
			if (SeedOrbs < ORB_SeedCount)
			{
				++SeedOrbs;
				SpawnOrbAt(L, TEXT("SEED"), 0.f);
				++NOrb;   // 🔴 実際に置いた時だけ数える（置かないのに数えると検収ログが嘘をつく）
			}
		}
		// 🔴 v46.1（Ric 裁定 2026-08-28）: 管轄境界の機雷を**全撤去**。
		//   球体禁止法 = 「地上に置かれる発光体は球として読めてはならない」（docs/13 §20）。
		//   emis 減光（v46）でも中距離で球として読めたため、減光でなく消去。
		//   失われる機能 = 境界横断のリスク（蟲毒の地形圧の一つ）。境界ダンス・釣り出しは
		//   Guardian の deaggro 圏が引き続き担う。
	}
	// ② 塔頂上（開空帯 60m 超 = 登坂コミットの対価）。塔の航路点タグから最高点を採る
	FVector Top(0.f, 0.f, -1.f);
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(FName(TEXT("XG_TWRWP"))) && It->GetActorLocation().Z > Top.Z)
		{
			Top = It->GetActorLocation();
		}
	}
	if (Top.Z > SCORE_TowerTopM * 0.5f * M2CM)
	{
		// v25: 塔頂上の定期湧きも廃止（同上）— 置かないので数えない
	}
	// 🔴 v46.1（Ric 裁定）: ③ 弦出入口の機雷も**全撤去**（球体禁止法 = docs/13 §20。
	//   9 度の球体調査の正体そのもの）。弦封鎖の強制は**封鎖壁（M_XG_ChordWall）が単独で担っており**
	//   機雷は「封鎖前の近道の対価」という追加の棘だった = 撤去で封鎖機能は失われない（検証で確認）。
	//   代替（光の面・ゲート発光帯）は Ric 承認後のみ。既定 = 単純撤去（本コミット）。
	// 🔴 v47 §1（Ric 裁定）: ④ 寄生（E-1）= **システムごと退役**。
	//   担い = ①外周ループの罠オブジェクト ×4（湧き元・v46.1 でトゲ玉化したがそれも不可）
	//   ②接触で 25s の呪い（速度 ×0.85 / 発光 ×2.2 / Guardian ヘイト ×1.30 = docs/27 §E-1）。
	//   退役理由 = 世界表現が球体禁止法で行き場を失い、見えない呪いは可読性原則に反する
	//   （v13 導入以来 Ric が価値を認めた記録もない）。pawn 側 AttachParasite は
	//   リグ専用（TurfTest D-3）に休眠 = 製品経路ゼロ。census で 0 が正（再発防止）。
	int32 NPara = 0;
	// v33 §4 検収ゲート: SEED 全廃 = 起動時オーブは 0 個でなければならない（発生源 = 執行ドロップ +
	// オーブ雨事件のみ）。0 以外が出たらこのログが 🔴 で立つ = チェッカーが拾う
	UE_LOG(LogTemp, Warning,
	       TEXT("[SESSION] 経済オブジェクト配置: オーブ %d 個（%s）"
	            "/ 機雷 %d 個（%s）/ 寄生 %d 個（外周ループ）"),
	       NOrb,
	       NOrb == 0 ? TEXT("✅ SEED 全廃 = v33 §4。発生源は執行ドロップ + オーブ雨のみ")
	                 : TEXT("🔴 SEED が残っている — v33 §4 違反（ORB_SeedCount を確認）"),
	       NMine,
	       NMine == 0 ? TEXT("✅ v46.1 全撤去 = 球体禁止法")
	                  : TEXT("🔴 機雷が残っている — v46.1 違反（球体禁止法 = docs/13 §20）"),
	       NPara);
	if (NPara != 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[SESSION] 🔴 寄生が残っている — v47 §1 違反（E-1 退役済み）"));
	}
}

void AXGearF1GameMode::TickLaps(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickLaps");
	// ラップボーナス（docs/26 §3c の副次採用）: 原点まわりの角度を累積し 1 周ごとに加点
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsDying())
		{
			continue;
		}
		const FVector L = P->GetActorLocation();
		if (FVector(L.X, L.Y, 0.f).Size() / M2CM < 60.f)
		{
			continue;   // 中央付近は角度が暴れるので数えない
		}
		const float Ang = FMath::Atan2(L.Y, L.X);
		float* Prev = LapAngle.Find(P);
		if (!Prev)
		{
			LapAngle.Add(P, Ang);
			P->LapAccum = 0.f;
			continue;
		}
		float D = Ang - *Prev;
		while (D > PI) { D -= 2.f * PI; }
		while (D < -PI) { D += 2.f * PI; }
		*Prev = Ang;
		P->LapAccum += D;
		if (FMath::Abs(P->LapAccum) >= 2.f * PI)
		{
			P->LapAccum = 0.f;
			P->AddLap();          // Pawn 側でカウント + ラップボーナス（[SCORE] ログ込み）
		}
	}
}


// ===== v14 C-1 停電（docs/27 §C-1）=====================================================
// フィールドの光が 10 秒消え、**機体の光だけが残る**。誰がどこに居るかが機体光だけで読める世界。
// 🔴 消さないもの: 機体の発光・前照灯・**封鎖壁**（見えない壁は理不尽 = 閉じ込め即死の禁止の精神）。
// 🔴 v31: 消灯1 は 60s 固定（扉と同時）・停電2+ は事件スケジューラの要求制（255s 以降のみ =
//    取り込み 240s を暗転で隠さない）。v30(対照) はフェーズ遷移 +3s の 2 回固定。
void AXGearF1GameMode::ApplyBlackout(float K)
{
	K = FMath::Clamp(K, 0.f, 1.f);
	if (FMath::IsNearlyEqual(K, AppliedBlkK, 0.005f))
	{
		return;
	}
	AppliedBlkK = K;
	int32 NLight = 0, NMesh = 0, NOrb = 0, NMine = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* A = *It;
		if (!A->Tags.Contains(FName(TEXT("XG_ENVLIGHT"))))
		{
			continue;
		}
		if (ULightComponent* LC = A->FindComponentByClass<ULightComponent>())
		{
			if (BlkBaseLux.FindOrAdd(A, -1.f) < 0.f)
			{
				BlkBaseLux[A] = LC->Intensity;   // 初回に素の強度を控える（戻すときの真値）
			}
			LC->SetIntensity(BlkBaseLux[A] * K);
			++NLight;
		}
		else
		{
			A->SetActorHiddenInGame(K <= 0.02f);   // 走路エッジライン等の発光メッシュ
			++NMesh;
		}
	}
	for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
	{
		It->SetEnvLightDim(K);
		++NOrb;
	}
	for (TActorIterator<AXGearMine> It(GetWorld()); It; ++It)
	{
		It->SetEnvLightDim(K);
		++NMine;
	}
	// 環境光（太陽・スカイライト）も落とす。フォグは残す = 機体光の光条が際立つ
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
	{
		if (UDirectionalLightComponent* DC = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			if (BlkSunLux < 0.f) { BlkSunLux = DC->Intensity; }
			DC->SetIntensity(BlkSunLux * K);
		}
	}
	for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It)
	{
		if (USkyLightComponent* SC = It->GetLightComponent())
		{
			if (BlkSkyLux < 0.f) { BlkSkyLux = SC->Intensity; }
			SC->SetIntensity(BlkSkyLux * K);
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[BLACKOUT] 減光 ×%.2f を適用（環境ライト %d / 発光メッシュ %d / オーブ %d / 機雷 %d "
	            TEXT("/ 太陽 %.2f→%.2f）— 機体光・前照灯・封鎖壁は対象外")),
	       K, NLight, NMesh, NOrb, NMine, BlkSunLux, BlkSunLux * K);
}

// v31: 開始を一元化（消灯1 = 固定 / 停電2+ = 事件スケジューラの要求）。ログ形式は従来踏襲
void AXGearF1GameMode::StartBlackout(const TCHAR* Why)
{
	BlackoutT = BLK_DurSec;
	++BlackoutCount;
	UE_LOG(LogTemp, Warning,
	       TEXT("[BLACKOUT] 第%d回 開始 t=%.0fs（%s / %.0fs 間）"
	            TEXT(" — 場の光が消える。残るのは機体の光だけ")),
	       BlackoutCount, SessionTime(), Why, BLK_DurSec);
	// v15 検収: 停電中に自機が何をしたかを差分で拾う（計測のみ）
	if (APlayerController* BPC = GetWorld()->GetFirstPlayerController())
	{
		if (AXGearPawn* BP = Cast<AXGearPawn>(BPC->GetPawn()))
		{
			BlkScore0 = BP->Score;
			BlkStealth0 = BP->StealthUses;
		}
	}
	ApplyBlackout(0.f);
}

void AXGearF1GameMode::RequestBlackout(const TCHAR* Why)
{
	if (BlackoutCount >= BLK_MaxCount)
	{
		UE_LOG(LogTemp, Warning, TEXT("[BLACKOUT] 要求棄却（%s）— 上限 %d 回に到達済み"),
		       Why, BLK_MaxCount);
		return;
	}
	bBlackoutReq = true;
	BlackoutReqWhy = Why;
}

void AXGearF1GameMode::TickBlackout(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickBlackout");
	const float T = SessionTime();
	// 発火判定。v31 = 消灯1（60s 固定・扉と同時）+ スケジューラ要求（255s〜 / 上限 BLK_MaxCount）。
	// v30(対照) = 従来の 2 回固定（フェーズ遷移 +3s の実効値 243/363）。
	bool bWantStart = false;
	FString StartWhy;
	if (GXGearV31)
	{
		if (BlackoutCount == 0 && T >= MSec(V43::BLK_At1Sec, BLK_At1Sec, BLK_At1Sec))
		{
			bWantStart = true;
			StartWhy = TEXT("消灯1 = 開幕 1 分・扉の出現と同時");
		}
		else if (bBlackoutReq)
		{
			bWantStart = true;
			StartWhy = BlackoutReqWhy;
		}
	}
	else
	{
		const float At[2] = {V30::BLK_At1Sec, V30::BLK_At2Sec};
		if (BlackoutIdx < 2 && T >= At[BlackoutIdx])
		{
			bWantStart = true;
			StartWhy = (BlackoutIdx == 0) ? TEXT("圧縮期の開始 +3s") : TEXT("収束期の開始 +3s");
		}
	}
	if (bWantStart && BlackoutT < 0.f && BlackoutRecT <= 0.f && BlackoutCount < BLK_MaxCount)
	{
		bBlackoutReq = false;
		++BlackoutIdx;
		StartBlackout(*StartWhy);
		return;
	}
	if (BlackoutT >= 0.f)
	{
		BlackoutT -= Dt;
		if (BlackoutT <= 0.f)
		{
			BlackoutT = -1.f;
			BlackoutRecT = BLK_RecoverSec;
			if (APlayerController* BPC = GetWorld()->GetFirstPlayerController())
			{
				if (AXGearPawn* BP = Cast<AXGearPawn>(BPC->GetPawn()); BP && BlkScore0 >= 0.f)
				{
					BP->BlkScoreGain += FMath::Max(0.f, BP->Score - BlkScore0);
					BP->BlkStealthUses += (BP->StealthUses - BlkStealth0);
					UE_LOG(LogTemp, Warning,
					       TEXT("[BLACKOUT] 暗転中の自機: スコア +%.0f / 消灯 %d 回 / 交戦 %d 回"),
					       BP->Score - BlkScore0, BP->StealthUses - BlkStealth0, BP->BlkClashes);
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[BLACKOUT] 復帰開始（%.1fs かけて点滅しながら戻る）"),
			       BLK_RecoverSec);
		}
		return;
	}
	if (BlackoutRecT > 0.f)
	{
		BlackoutRecT = FMath::Max(0.f, BlackoutRecT - Dt);
		const float U = 1.f - BlackoutRecT / BLK_RecoverSec;          // 0→1
		// 点滅しながら戻る: 立ち上がりに矩形のちらつきを重ねる（蛍光灯の再点灯）
		const float Flicker = (U < 0.75f && FMath::Fmod(U * 9.f, 1.f) < 0.45f) ? 0.f : 1.f;
		ApplyBlackout(U * U * Flicker);
		if (BlackoutRecT <= 0.f)
		{
			// 🔴 最終復帰は**許容差を跨がせない**。ApplyBlackout は差が 0.005 未満だと早期 return する
			//    ため、点滅の最後が ×0.9989 だと **0.1% 暗いまま固定される**（読み戻しで実測して発覚）。
			//    「ほぼ戻った」は戻っていない = silent cap。適用済み値を無効化して必ず 1.0 を流す。
			AppliedBlkK = -1.f;
			ApplyBlackout(1.f);
			// 🔴 **読み戻し検証**: 「戻したつもり」を排除する。実際の強度の総和を、
			//    停電前に控えた素の総和と突き合わせる（画素統計は構図と露出に汚染されるため、
			//    復帰の可否はこちらを一次証拠とする / v14 で実際に画素が偽陽性を出した）
			float SumNow = 0.f, SumBase = 0.f;
			int32 NChk = 0, NHidden = 0;
			for (TActorIterator<AActor> It(GetWorld()); It; ++It)
			{
				if (!It->Tags.Contains(FName(TEXT("XG_ENVLIGHT"))))
				{
					continue;
				}
				if (ULightComponent* LC = It->FindComponentByClass<ULightComponent>())
				{
					if (const float* B = BlkBaseLux.Find(*It))
					{
						SumNow += LC->Intensity;
						SumBase += *B;
						++NChk;
					}
				}
				else if (It->IsHidden())
				{
					++NHidden;
				}
			}
			const float Ratio = (SumBase > 0.f) ? SumNow / SumBase : -1.f;
			const bool bOk = (Ratio > 0.99f && Ratio < 1.01f) && NHidden == 0;
			// ⚠ UE_LOG の verbosity はリテラルしか取れない（変数は C2816）→ 分岐で書く
			if (bOk)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[BLACKOUT] 復帰完了（通算 %d 回）— 読み戻し: 環境ライト %d 灯 ")
				       TEXT("%.1f/%.1f lm = **×%.4f** / 未復帰の発光メッシュ %d 体 → OK"),
				       BlackoutCount, NChk, SumNow, SumBase, Ratio, NHidden);
			}
			else
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[BLACKOUT] 🔴 復帰が不完全（通算 %d 回）— 環境ライト %d 灯 ")
				       TEXT("%.1f/%.1f lm = ×%.4f / 未復帰の発光メッシュ %d 体"),
				       BlackoutCount, NChk, SumNow, SumBase, Ratio, NHidden);
			}
		}
	}
}

void AXGearF1GameMode::TickSessionV12(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickSessionV12");
	if (IsSessionEnded())
	{
		return;
	}
	const float T = SessionTime();

	if (!bEconomySpawned && T > 1.5f)
	{
		SpawnEconomy();   // Warden の配置が済んでから（BeginPlay 直後は巣が未確定）
	}

	// ---- v31: 時間割の宣言 + 衝突監査（一度きり / [SESSION] で機械証明）----
	// 🔴 フェーズ衝突の点検（v14/v18/v21 で 3 度前例）を**実行時の実効値**で機械判定する。
	//    コメントの点検（設計時）だけでは、定数を 1 つ動かした版で監査が古くなる。
	if (!bTimetableLogged && T > 2.f)
	{
		bTimetableLogged = true;
		struct FTx { const TCHAR* Name; float At; };
		// 消灯1 と扉は**設計上同時**（v25 の発見の順序）なので 1 事象として数える
		// 🔴 v43（docs/43 §2c）: 6:00 版の実効値で**再監査**（4 度の前例 → 5 度目を作らない）
		TArray<FTx> TxA = {
			{ TEXT("脈動"),     MSec(V43::KING_PulseStartSec, KING_PulseStartSec, V30::KING_PulseStartSec) },
			{ TEXT("消灯1+扉"), MSec(V43::BLK_At1Sec, BLK_At1Sec, V30::BLK_At1Sec) },
			{ TEXT("シーム"),   MSec(V43::KING_GateSeamSec, KING_GateSeamSec, V30::KING_GateSeamSec) },
			{ TEXT("弦1予告"),  MSec(V43::SES_Chord1Sec - SES_CloseWarnSec, SES_Chord1Sec - SES_CloseWarnSec, V30::SES_Chord1Sec - SES_CloseWarnSec) },
			{ TEXT("弦1封鎖"),  MSec(V43::SES_Chord1Sec, SES_Chord1Sec, V30::SES_Chord1Sec) },
			{ TEXT("柱"),       MSec(V43::KING_TendrilStartSec, KING_TendrilStartSec, V30::KING_TendrilStartSec) },
			{ TEXT("視線"),     MSec(V43::KING_GazeStartSec, KING_GazeStartSec, V30::KING_GazeStartSec) },
			{ TEXT("弦2予告"),  MSec(V43::SES_Chord2Sec - SES_CloseWarn2Sec, SES_Chord2Sec - SES_CloseWarn2Sec, V30::SES_Chord2Sec - SES_CloseWarnSec) },
			{ TEXT("弦2封鎖"),  MSec(V43::SES_Chord2Sec, SES_Chord2Sec, V30::SES_Chord2Sec) },
			{ TEXT("取り込み"), MSec(V43::KING_ThrallSec, KING_ThrallSec, V30::KING_ThrallSec) },
			{ TEXT("管轄拡大"), MSec(V43::SES_ConvergeFrom, SES_ConvergeFrom, V30::SES_ConvergeFrom) },
			// v49 §3b: 巣統合（240s）は第三幕境界と**設計上同時**（壺が閉じる瞬間 = 幕替わり）
			// → 消灯1+扉 と同じ「1 事象」として数える（docs/49 のタイムラインが正典）
			{ TEXT("第三幕+巣統合"), MSec(V43::SES_Act2EndSec, SES_CompressEndSec, V30::SES_CompressEndSec) },
		};
		if (GXGearMatchPreset)
		{
			TxA.Add({ TEXT("ラストゴールド"), V43::LastGoldSec });   // §2b: 300s の確定湧きも監査対象
			// v49 §3b: 這い出し 90s は**弦1封鎖（第二幕境界）と設計上同時**（docs/49 のタイムライン
			//   = 幕替わりの拍に巣が動き出す）→ 同時なら 1 事象に畳む（消灯1+扉 の前例）
			if (FMath::Abs(V49::NestCrawlStartSec - V43::SES_Chord1Sec) > 1.f)
			{
				TxA.Add({ TEXT("巣這い出し"), V49::NestCrawlStartSec });
			}
			if (FMath::Abs(XGearNestMergeSec() - V43::SES_Act2EndSec) > 1.f)
			{
				// 定数を動かして幕境界と同時でなくなったら**独立事象として監査に戻す**（silent 同時扱いを防ぐ）
				TxA.Add({ TEXT("巣統合"), XGearNestMergeSec() });
			}
		}
		const TArray<FTx>& Tx = TxA;
		FString Line;
		// 🔴 v133a / docs/56 §4: **ランが自分の時刻表を名乗る**（v62-11 と同じ趣旨）。
		//   検査側に時刻を**書き写さない** — 書き写すと、MatchPreset が違う世界や
		//   時間構造が変わった版で、検査だけが古い世界を測り続ける
		//   （実際 `xgear_v31_check` は v31 preset の 150s を持ったまま、
		//     v43 preset（110s）で走る製品を測って FAIL していた）。
		//   🔴 これは「時刻表の更新」ではない。**写しを捨てて、源を読ませる**措置である。
		//      §3.1 で時間構造が変わっても、検査は自動的に追従する。
		for (const FTx& Ev : Tx)
		{
			XGearData::FRec(TEXT("schedule"))
				.Add(TEXT("name"), FString(Ev.Name))
				.Add(TEXT("at"), Ev.At)
				.Add(TEXT("preset"), GXGearMatchPreset)
				.Emit();
		}

		float MinGap = 1e9f;
		const TCHAR* MinPair = TEXT("");
		static FString MinPairBuf;
		for (int32 i = 0; i < Tx.Num(); ++i)
		{
			Line += FString::Printf(TEXT("%s%s%.0f"), i ? TEXT(" / ") : TEXT(""), Tx[i].Name, Tx[i].At);
			for (int32 j = i + 1; j < Tx.Num(); ++j)
			{
				// 🔴 v142: **設計上同時**のペアは違反に数えない（docs/56 §3-E
				//   「正しい物を違反と呼ぶ」）。王の刻は「第三幕の開始 = 王の降臨」であり、
				//   この 2 つが同時刻なのは**仕様**（docs/58 §4 でラストゴールドは
				//   王の降臨に置換され、同じ定数が降臨時刻を兼ねている）。
				//   ⚠ v134 からずっと NG を出し続けていた = **落ち続ける検査**。
				//      docs/05 §7 の規律どおり、外すのではなく**理由を書いて除外**する。
				const bool bByDesign =
					(FString(Tx[i].Name).Contains(TEXT("第三幕"))
					 && FString(Tx[j].Name).Contains(TEXT("ラストゴールド")))
					|| (FString(Tx[j].Name).Contains(TEXT("第三幕"))
					    && FString(Tx[i].Name).Contains(TEXT("ラストゴールド")));
				if (bByDesign) { continue; }
				const float G = FMath::Abs(Tx[j].At - Tx[i].At);
				if (G < MinGap)
				{
					MinGap = G;
					MinPairBuf = FString::Printf(TEXT("%s↔%s"), Tx[i].Name, Tx[j].Name);
					MinPair = *MinPairBuf;
				}
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[SESSION] %s 時間割: %s（総枠 %.0fs）"),
		       GXGearMatchPreset ? *XGearActLabel() : (GXGearV31 ? TEXT("v31") : TEXT("v30(対照)")), *Line, SessionLimitSec());
		// 合否は v31 のみ（v30 の弦1 240↔消灯 243 = 3s は「壁を見せてから暗くする」意図的ペアの歴史値）
		if (!GXGearV31)
		{
			UE_LOG(LogTemp, Warning, TEXT("[SESSION] 衝突監査: 対照群(v30) = 監査対象外（歴史値）"));
		}
		else if (MinGap >= 5.f)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[SESSION] 衝突監査 OK: 離散事象の最小間隔 %.1fs（%s / ≥5s = 事象を 1 つずつ立てる）"),
			       MinGap, MinPair);
		}
		else
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[SESSION] 🔴 衝突監査 NG: %s が %.1fs しか離れていない（<5s）— 時間割を見直すこと"),
			       MinPair, MinGap);
		}
	}

	// ---- フェーズ遷移（[SESSION] で機械証明）----
	// v31: 収集 0〜2 分 / 圧縮 2〜5 分 / 収束 5〜8 分（docs/26 §10。v30 = 4/2/2 分）
	const ESesPhase Want = (T < MSec(V43::SES_Act1EndSec, SES_GatherEndSec, V30::SES_GatherEndSec)) ? ESesPhase::Gather
		: (T < MSec(V43::SES_Act2EndSec, SES_CompressEndSec, V30::SES_CompressEndSec) ? ESesPhase::Compress
		                                                                              : ESesPhase::Converge);
	if (Want != CurPhase)
	{
		const FString PrevName = PhaseName();
		CurPhase = Want;
		// v31: 管轄拡大はフェーズと切り離されて 246s から先行する（収束期 = スコア ×2.0 の区切り）
		UE_LOG(LogTemp, Warning,
		       TEXT("[SESSION] フェーズ → %s（t=%.0fs / 全 %.0fs）%s"),
		       *PhaseName(), T, SessionLimitSec(),
		       CurPhase == ESesPhase::Converge
		           ? (GXGearV31 ? TEXT("スコア ×2.0（管轄拡大は 246s から進行中）")
		                        : TEXT("スコア ×2.0・管轄拡大 開始"))
		           : TEXT(""));
		// v15 検収（計測のみ）: フェーズ別のスコア推移。「どのフェーズで稼いだ試合か」を後から読む
		if (APlayerController* SPC = GetWorld()->GetFirstPlayerController())
		{
			if (AXGearPawn* SP = Cast<AXGearPawn>(SPC->GetPawn()))
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[ACCEPT] フェーズ区切り %s 終了時 自機スコア %.0f（この区間 +%.0f / EVO %d）"),
				       *PrevName, SP->Score, SP->Score - PhaseScore0, SP->EvoStage);
				PhaseScore0 = SP->Score;
			}
		}
	}

	// ---- 弦の封鎖（予告 → 封鎖）----
	// v31: 弦1 = 120s / 弦2 = 210s。弦2 の予告は 24s（視線 180s と同秒に立てない = 衝突監査）
	const float CloseAt[2] = {MSec(V43::SES_Chord1Sec, SES_Chord1Sec, V30::SES_Chord1Sec),
	                          MSec(V43::SES_Chord2Sec, SES_Chord2Sec, V30::SES_Chord2Sec)};
	const float WarnLead[2] = {SES_CloseWarnSec, MSec(SES_CloseWarn2Sec, SES_CloseWarn2Sec, SES_CloseWarnSec)};
	// 🔴 v62-8 §1 の至近リグ（docs/13 §20.6 の義務: 新しい発光演出を足したら、それを**再現的に
	//   発火させるリグを同時に作り** `--near` / `--discs` / `--spheres` を掛ける）。
	//   実戦の偶発では同じ絵が二度出ないので検査にならない。
	//   xgear.PeNearTest <秒> = その秒に「最も近い大 PE の 4m 手前・そちらを向いて静止」へ移し、
	//   同時刻のスクショで滲む外殻を**至近**で判読できるかを測る。1 回だけ。
	if (GXGearPeNearTest > 0.f && !bPeNearTestDone && T >= GXGearPeNearTest)
	{
		bPeNearTestDone = true;
		AXGearMob* Big = nullptr;
		float BestSpan = 0.f;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			AXGearMob* M = *It;
			if (!M || M->MobState == EMobState::Dead || M->IsActivePE()) { continue; }
			if (M->GameplaySpanM() < V62P::BigPeSpanThreshM) { continue; }
			if (M->GameplaySpanM() > BestSpan) { BestSpan = M->GameplaySpanM(); Big = M; }
		}
		APlayerController* NPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* NP = NPC ? Cast<AXGearPawn>(NPC->GetPawn()) : nullptr;
		if (Big && NP)
		{
			const FVector C = Big->GetActorLocation();
			const FVector Dir = FVector(1.f, 0.f, 0.f);   // 決定論的な方角（再現性のため固定）
			const FVector At = C - Dir * 4.f * M2CM;
			NP->SetActorLocation(FVector(At.X, At.Y, C.Z + 80.f), false, nullptr,
			                     ETeleportType::TeleportPhysics);
			NP->SetActorRotation(FRotator(0.f, Dir.Rotation().Yaw, 0.f));
			NPC->SetControlRotation(FRotator(0.f, Dir.Rotation().Yaw, 0.f));
			NP->DebugHoldAt(NP->GetActorLocation(), 30.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[GALLERY] v62-8 至近リグ: 大 PE %s（%.2fm 級）の 4m 手前で静止 → "
			            "同時刻ショットに `--near`（形を呑む白飛び）と `--discs` を掛ける"),
			       *Big->ModelKey, BestSpan);
		}
		else
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[GALLERY] 🔴 v62-8 至近リグ: 大 PE が居ない（t=%.0fs）→ 判定不能。"
			            "指定秒を遅らせること（幕が進むと L/XL が増える）"), T);
		}
	}

	// 🔴 v62-8 §3 必須条項の計器: 5s ごとに「王・PE・自機・ガーディアンが読めるか」を被写体ごとに出す。
	//   太陽を消した版なので、これが通時で出続けることが「全時間帯で読める」の主張の土台になる
	//   （幕1・幕3・王の刻の各時点が同じ計器で並ぶ）。最終判定は実描画（lookdev 実写の目視）。
	ReadProbeT += Dt;
	if (ReadProbeT >= 5.f)
	{
		ReadProbeT = 0.f;
		LogReadability();
	}

	// 🔴 v62-8 §3: 弦封鎖壁の撤廃（xgear.ChordWall 0 = 既定）では、**予告も封鎖も押し出しも行わない**。
	//   壁を出さずに封鎖フラグだけ立てると「見えない壁」と「理由のない押し出し」になる（最悪の状態）
	//   ので、封鎖の系列ごと止める。ロールバックは xgear.ChordWall 1 で全段が復活する。
	for (int32 i = 0; GXGearChordWall != 0 && i < 2; ++i)
	{
		if (!bChordWarned[i] && T >= CloseAt[i] - WarnLead[i])
		{
			bChordWarned[i] = true;
			SpawnChordWalls(i, false);
			UE_LOG(LogTemp, Warning,
			       TEXT("[SESSION] 弦%d 封鎖予告（%.0fs 後 / 発光警告 %d 枚）t=%.0fs"),
			       i + 1, WarnLead[i], ChordWalls[i].Num(), T);
		}
		if (!bChordClosed[i] && T >= CloseAt[i])
		{
			CloseChord(i);
		}
	}

	// ---- 管轄半径の線形拡大（中立地帯の消滅）----
	// v31: 開始 246s（収束期 300s から独立して先行 = 圧の勾配を長く緩く）。完了 480s・×2.8 は不変
	const float CvFrom = MSec(V43::SES_ConvergeFrom, SES_ConvergeFrom, V30::SES_ConvergeFrom);
	if (!bConvergeStarted && T >= CvFrom)
	{
		bConvergeStarted = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[SESSION] 管轄拡大 開始（t=%.0fs → %.0fs で ×%.1f）— 中立地帯が痩せ始める"),
		       T, SES_ConvergeTo, JUR_ConvergeMul);
	}
	const float K = FMath::Clamp((T - CvFrom) / FMath::Max(1.f, MSec(V43::SES_ConvergeTo, SES_ConvergeTo, SES_ConvergeTo) - CvFrom),
	                             0.f, 1.f);
	const float WantMul = FMath::Lerp(1.f, JUR_ConvergeMul, K);
	XGearSetJurisdictionMul(WantMul);
	if (WantMul > 1.001f)
	{
		JurMulNow = WantMul;
		ConvergeLogT += Dt;
		if (ConvergeLogT >= 10.f)
		{
			ConvergeLogT = 0.f;
			float R0 = 0.f;
			for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
			{
				if (It->bTerritorial)
				{
					R0 = It->JurisdictionR();
					break;
				}
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[GRD] 管轄拡大 ×%.2f（t=%.0fs / 実効半径 %.0fm）— 中立地帯が痩せる"),
			       WantMul, T, R0);
		}
		// 収束期の中央オーブ（1 回だけ / 追加湧き = 逆転の火種）
		if (!bCenterOrbSpawned && CurPhase == ESesPhase::Converge)
		{
			bCenterOrbSpawned = true;
			// v25: 収束期の中央湧きも廃止（オーブは執行のドロップのみ）
			UE_LOG(LogTemp, Warning, TEXT("[SESSION] 収束期: 中央にオーブを追加投下（餌を落とす）"));
		}
	}

	TickLaps(Dt);
}

// ================= v31 展開の高速化と退屈の殺害（docs/26 §10）=========================
// タスク4: 割り込み事件スケジューラ。背景の常時圧（管轄・柱・視線）の上に、45〜60s に 1 回
// 「事件」を割り込ませ、ユーザーが「次の行動を自分で決め続ける」状態を維持する。
// 🔴 決定論: FRandomStream(xgear.EventSeed)。同じ seed → 同じ予定表 = スモークの検収が安定する。
// 🔴 重み = 袋方式（EVT_Cnt* 個ずつ袋に入れて決定論シャッフル）: 確率ではなく個数で持つので
//    「8 分で全種が必ず発火する」が構造的に保証される（検収ゲート = [EVENT] 全種発火）。

static const TCHAR* EvtTypeName(int32 T)
{
	switch (T)
	{
	case 0: return TEXT("GOLD_PE");
	case 1: return TEXT("ORB_RAIN");
	case 2: return TEXT("BLACKOUT");
	case 3: return TEXT("ALL_SORTIE");
	case 4: return TEXT("HUNT_GROUND");   // v44 §2b 狩場（中立・順位と無関係）
	}
	return TEXT("?");
}

void AXGearF1GameMode::BuildEventSchedule()
{
	bEvtScheduled = true;
	FRandomStream St(GXGearEventSeed);
	// ① 時刻: EVT_FirstSec から U(45,60) 間隔で 8 スロット。総枠に収まらない場合は
	//    間隔を等比圧縮（下限 45 は 90+7×45=405 < 462 なので必ず収まる）
	const int32 NSlot = EVT_CntGold + EVT_CntOrbRain + EVT_CntBlackout + EVT_CntAllSortie
		+ EVT_CntHunt;   // v44 §2b
	TArray<float> Times;
	float T = EVT_FirstSec;
	for (int32 i = 0; i < NSlot; ++i)
	{
		Times.Add(T);
		T += St.FRandRange(EVT_GapMinSec, EVT_GapMaxSec);
	}
	const float LastMax = SessionLimitSec() - 18.f;   // 末尾の事件にも最低限の進行窓を残す
	if (Times.Last() > LastMax)
	{
		const float Scale = (LastMax - EVT_FirstSec) / (Times.Last() - EVT_FirstSec);
		for (float& Tv : Times)
		{
			Tv = EVT_FirstSec + (Tv - EVT_FirstSec) * Scale;
		}
	}
	// ② 固定時間割との衝突回避: 前後 EVT_GuardSec を避けて後ろへずらす（決定論・前方パス）
	const float Fixed[] = {
		BLK_At1Sec, KING_GateSeamSec, SES_Chord1Sec - SES_CloseWarnSec, SES_Chord1Sec,
		KING_TendrilStartSec, KING_GazeStartSec, SES_Chord2Sec - SES_CloseWarn2Sec, SES_Chord2Sec,
		KING_ThrallSec, SES_ConvergeFrom, SES_CompressEndSec,
	};
	for (int32 i = 0; i < Times.Num(); ++i)
	{
		for (const float F : Fixed)
		{
			if (FMath::Abs(Times[i] - F) < EVT_GuardSec)
			{
				Times[i] = F + EVT_GuardSec;
			}
		}
		if (i > 0 && Times[i] - Times[i - 1] < 30.f)
		{
			Times[i] = Times[i - 1] + 30.f;   // ずらした結果の団子も避ける
		}
	}
	// ③ 種別の袋 + 決定論シャッフル
	TArray<int32> Bag;
	for (int32 i = 0; i < EVT_CntGold; ++i)      { Bag.Add(0); }
	// v33 §4: オーブ雨は既定=維持（SEED 全廃後の供給保険 + 「壺に餌」の演出価値）。
	// Ric が「発生源は執行のみ」を厳密に望む場合は EVT_OrbRainEnabled=0 の一言で外れる
	if (EVT_OrbRainEnabled != 0)
	{
		for (int32 i = 0; i < EVT_CntOrbRain; ++i)   { Bag.Add(1); }
	}
	for (int32 i = 0; i < EVT_CntBlackout; ++i)  { Bag.Add(2); }
	// 🔴 v49 §3: 同時遊撃（Type 3）は袋から除外 — 遊撃廃止（巣の周回に置換）。枠は狩場へ振替
	for (int32 i = 0; i < EVT_CntAllSortie; ++i) { Bag.Add(4); }
	for (int32 i = 0; i < EVT_CntHunt; ++i)      { Bag.Add(4); }   // v44 §2b 狩場
	for (int32 i = Bag.Num() - 1; i > 0; --i)
	{
		const int32 j = St.RandRange(0, i);
		Bag.Swap(i, j);
	}
	// ④ 制約の修復（スワップ = 袋の中身は不変）:
	//    停電は EVT_BlackoutMinSec 以降（取り込み 240s を暗転で隠さない = v21 の同型回避）。
	//    同時遊撃は管轄拡大の 25s 前まで（収束が始まったら Guardian は持ち場を離れない）。
	//    オーブ雨は収束期（300s）前まで — 初回 8 分ラン実測で収束期の雨が「誰も来ない事件」
	//    になった（全機が生存優先 = 拾う余裕がない）。雨の役目は中盤の供給保険に限定する。
	auto SlotOkFor = [&](int32 Type, float At)
	{
		if (Type == 1) { return At < SES_CompressEndSec; }
		if (Type == 4) { return At < SessionLimitSec() - (V44::HuntNoticeSec + V44::HuntDurSec + 5.f); }   // v44 §2b
		if (Type == 2) { return At >= MSec(V43::EVT_BlackoutMinSec, EVT_BlackoutMinSec, EVT_BlackoutMinSec); }
		if (Type == 3) { return At < SES_ConvergeFrom - 25.f; }
		return true;
	};
	for (int32 i = 0; i < Bag.Num(); ++i)
	{
		if (SlotOkFor(Bag[i], Times[i]))
		{
			continue;
		}
		bool bFixed = false;
		for (int32 j = 0; j < Bag.Num() && !bFixed; ++j)
		{
			if (j != i && SlotOkFor(Bag[i], Times[j]) && SlotOkFor(Bag[j], Times[i]))
			{
				Bag.Swap(i, j);
				bFixed = true;
			}
		}
		if (!bFixed)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVENT] 予定修復不可: %s@t=%.0f → GOLD_PE へ置換（袋の制約が窮屈）"),
			       EvtTypeName(Bag[i]), Times[i]);
			Bag[i] = 0;   // 金 PE はどの時刻でも有効 = 安全な退避先
		}
	}
	// ⑤ 確定・宣言（[EVENT] 予定 = 機械検収の基準線）
	FString Line;
	for (int32 i = 0; i < NSlot; ++i)
	{
		FEvtSlot S;
		S.At = Times[i];
		S.Type = Bag[i];
		EvtSlots.Add(S);
		Line += FString::Printf(TEXT("%st%.0f %s"), i ? TEXT(" / ") : TEXT(""), S.At,
		                        EvtTypeName(S.Type));
	}
	UE_LOG(LogTemp, Warning, TEXT("[EVENT] 予定 %d 件（seed=%d / 間隔 %.0f〜%.0fs）: %s"),
	       NSlot, GXGearEventSeed, EVT_GapMinSec, EVT_GapMaxSec, *Line);
}

void AXGearF1GameMode::SetAttract(const FVector& Loc, const TCHAR* Why)
{
	if (!GXGearV31)
	{
		return;
	}
	AttractLoc = Loc;
	AttractUntil = GetWorld()->GetTimeSeconds() + EVT_ReactSec;
	UE_LOG(LogTemp, Log, TEXT("[EVENT] 吸引 set（%s）at (%.0f,%.0f)m %.0fs"),
	       Why, Loc.X / M2CM, Loc.Y / M2CM, EVT_ReactSec);
}

bool AXGearF1GameMode::GetAttract(FVector& OutLoc) const
{
	if (AttractUntil < 0.f || GetWorld()->GetTimeSeconds() > AttractUntil)
	{
		return false;
	}
	OutLoc = AttractLoc;
	return true;
}

bool AXGearF1GameMode::SortieAllowed() const
{
	// 収束（管轄拡大）が始まったら Guardian は持ち場を離れない（壺が閉じる局面の主は不動）
	if (!GXGearV31 || IsSessionEnded())
	{
		return false;
	}
	const float T = SessionTime();
	return T > 20.f && T < MSec(V43::SES_ConvergeFrom, SES_ConvergeFrom, V30::SES_ConvergeFrom);
}

void AXGearF1GameMode::NotifyGoldEnd(AXGearMob* M, bool bKilled)
{
	if (GoldMob.Get() == M)
	{
		GoldMob = nullptr;
		if (EvtActiveType == 0)
		{
			EvtActiveUntil = FMath::Min(EvtActiveUntil, SessionTime());   // 窓を閉じる（参加集計は継続）
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("[EVENT] 金の PE 終了（%s）"),
	       bKilled ? TEXT("撃破 = ×5 が支払われた") : TEXT("30s 経過で解除"));
}

void AXGearF1GameMode::FireEvent(int32 Type, int32 Idx)
{
	const float T = SessionTime();
	EvtActiveType = Type;
	EvtActiveIdx = Idx;
	bEvtHasLoc = false;
	EvtPartWinT = -1.f;
	++EvtFiredCount;
	++EvtFiredByType[FMath::Clamp(Type, 0, 3)];
	switch (Type)
	{
	case 0:   // 金の PE（タスク3）: 材変え + 光 + 光柱。スコア ×5。全員が同じ 1 体へ殺到する交差点
	{
		// 🔴 初回 8 分ラン実測: 取り込み（240s）以降は全 PE が thrall → 「候補 0 体 見送り」が
		//    構造化していた。**取り込み個体も金になれる**（倍率は max = 重ねない）。
		//    王に取り込まれた個体が金に輝く = 収束期の逆転装置（Q6 の枠内 = 係数は CFG）。
		TArray<AXGearMob*> Cands;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (It->MobState != EMobState::Dead && !It->IsGold())
			{
				Cands.Add(*It);
			}
		}
		if (Cands.Num() == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[EVENT] 発火 GOLD_PE t=%.0fs — 候補 0 体 → 見送り"), T);
			EvtActiveType = -1;
			return;
		}
		Cands.Sort([](const AXGearMob& A, const AXGearMob& B) { return A.GetName() < B.GetName(); });
		FRandomStream St(GXGearEventSeed + Idx * 7919);
		AXGearMob* Pick = Cands[St.RandRange(0, Cands.Num() - 1)];
		// 🔴 v169 §0（docs/73 §6.2）: 銀（×2）を廃止 → **通常 PE（×1）**。等級を付けない。
		GoldMob = Pick;
		EvtActiveLoc = Pick->GetActorLocation();
		bEvtHasLoc = true;
		EvtActiveUntil = T + EVT_GoldDurSec;
		SetAttract(EvtActiveLoc, TEXT("金の PE"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[EVENT] 発火 GOLD_PE t=%.0fs %s%s at (%.0f,%.0f)m（×%.0f / %.0fs / 光柱 %.0fm）"),
		       T, *Pick->ModelKey, Pick->IsThrall() ? TEXT("（取り込み個体）") : TEXT(""),
		       EvtActiveLoc.X / M2CM, EvtActiveLoc.Y / M2CM,
		       EVT_GoldScoreMul, EVT_GoldDurSec, EVT_GoldPillarHM);
		break;
	}
	case 1:   // オーブ雨（新規）: 中立地帯の 1 点に強化オーブ 3〜5 個 + 光柱告知。
	          // 執行が起きない静かな試合でも進化経路が細りすぎない保険を兼ねる（供給の補助線）
	{
		FRandomStream St(GXGearEventSeed + Idx * 104729);
		FVector Best = FVector::ZeroVector;
		bool bFound = false;
		for (int32 Try = 0; Try < 40 && !bFound; ++Try)
		{
			const FVector2D P2 = XGLoopPointM(St.FRand() * XGLoopPerimM());
			const FVector Cand(P2.X * M2CM, P2.Y * M2CM, 2.4f * M2CM);
			if (!IsInAnyJurisdiction(Cand))
			{
				Best = Cand;
				bFound = true;
			}
		}
		if (!bFound)
		{
			// 収束後半 = 全域が管轄。それでも降らせる（中立が消えた事実ごとログに残す）
			const FVector2D P2 = XGLoopPointM(St.FRand() * XGLoopPerimM());
			Best = FVector(P2.X * M2CM, P2.Y * M2CM, 2.4f * M2CM);
		}
		const int32 N = St.RandRange(EVT_OrbRainMin, EVT_OrbRainMax);
		AXGearOrb* First = nullptr;
		for (int32 i = 0; i < N; ++i)
		{
			const float A = 2.f * PI * i / FMath::Max(N, 1);
			const float R = ORB_DropSpreadM * M2CM * (i == 0 ? 0.f : 1.f);
			AXGearOrb* O = SpawnOrbAt(
				FVector(Best.X + R * FMath::Cos(A), Best.Y + R * FMath::Sin(A), Best.Z),
				TEXT("RAIN"), ORB_DropLifeSec);
			if (!First)
			{
				First = O;
			}
		}
		if (First)
		{
			First->Announce();   // 既存の光柱（90m / 5s）= 全域告知。柱は 1 本で足りる
		}
		EvtActiveLoc = Best;
		bEvtHasLoc = true;
		EvtActiveUntil = T + ORB_DropLifeSec;
		SetAttract(Best, TEXT("オーブ雨"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[EVENT] 発火 ORB_RAIN t=%.0fs %d 個 at (%.0f,%.0f)m（%s / 寿命 %.0fs）"),
		       T, N, Best.X / M2CM, Best.Y / M2CM,
		       bFound ? TEXT("中立地帯") : TEXT("⚠ 中立が消えている → 管轄内へ投下"), ORB_DropLifeSec);
		break;
	}
	case 2:   // 停電（既存の 10s。回数 2 → 3〜4 = タスク4）
		EvtActiveUntil = T + BLK_DurSec;
		RequestBlackout(TEXT("事件スケジューラ = 割り込み停電"));
		UE_LOG(LogTemp, Warning, TEXT("[EVENT] 発火 BLACKOUT t=%.0fs（%.0fs）"), T, BLK_DurSec);
		break;
	case 3:   // Guardian 同時遊撃（タスク2 の全体版・低確率枠）: 全管轄が同時に空く = 大略奪の窓
	{
		int32 NGo = 0;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (It->bTerritorial && It->ForceSortie())
			{
				++NGo;
			}
		}
		EvtActiveUntil = T + GRD_SortieRoamMaxSec;
		UE_LOG(LogTemp, Warning,
		       TEXT("[EVENT] 発火 ALL_SORTIE t=%.0fs — Guardian %d 基が同時に管轄を離れる（全管轄が空く）"),
		       T, NGo);
		break;
	}
	case 4:   // 🔴 v44 §2b 狩場（HUNTING GROUND）: 中立地点に PE が一定時間集結（順位と無関係）
	{
		// 中立スポット = 中立リング（半径 HuntSpotRM）上の決定論ローテーション（順位・機体位置を見ない）
		const float Ang = 2.f * PI * float(HuntSpotIdx++ % 6) / 6.f + 0.5f;
		HuntLoc = FVector(FMath::Cos(Ang) * V44::HuntSpotRM * M2CM,
		                  FMath::Sin(Ang) * V44::HuntSpotRM * M2CM, 120.f);
		HuntNoticeUntil = T + V44::HuntNoticeSec;
		HuntUntil = HuntNoticeUntil + V44::HuntDurSec;
		bHuntGathered = false;
		EvtActiveLoc = HuntLoc;
		bEvtHasLoc = true;
		EvtActiveUntil = HuntUntil;
		SetAttract(HuntLoc, TEXT("狩場"));
		// 🔴 v56 §2（Ric 指示）: **光の柱は撤去した。**
		//   「光の柱は不要。**光の集まりのみで狩場だとユーザーは分かる**」。
		//   狩場の可読性は **PE の集積（階級発光の集まり）と巣リング**が担う
		//   （docs/49 §3 で狩場 = ガーディアンの巣になり、そこに獲物が集まる設計になった時点で、
		//     柱は「同じことを二度言う」装置になっていた）。
		//   ここで柱を建てないことが撤去の実体。census（HuntPillar 常に無効）で検証する。
		UE_LOG(LogTemp, Warning,
		       TEXT("[EVENT] 発火 HUNT_GROUND t=%.0fs — 狩場 発生予告 at (%.0f,%.0f)m（%.0fs 後に集結 / 持続 %.0fs / 中立 = 順位と無関係）"),
		       T, HuntLoc.X / M2CM, HuntLoc.Y / M2CM, V44::HuntNoticeSec, V44::HuntDurSec);
		break;
	}
	default:
		EvtActiveType = -1;
		return;
	}
	// 参加率の母集団: 発火時に事件地点から遠かった機体（近くに居た者は「参加」ではなく在住）
	if (bEvtHasLoc)
	{
		EvtFarAtFire.Reset();
		EvtArrived.Reset();
		EvtPartWinT = EVT_PartWinSec;
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			if (!It->IsDying()
			    && FVector::Dist2D(It->GetActorLocation(), EvtActiveLoc) / M2CM > EVT_PartRM)
			{
				EvtFarAtFire.Add(*It);
			}
		}
	}
}

void AXGearF1GameMode::TickEvents(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickEvents");
	if (!GXGearV31 || GXGearEvents == 0 || IsSessionEnded())
	{
		return;
	}
	const float T = SessionTime();
	if (!bEvtScheduled && T > 2.f)
	{
		BuildEventSchedule();
	}
	// 発火（進行中の事件があっても予定は守る — 停電の重複だけは RequestBlackout 側が抑制）
	for (int32 i = 0; i < EvtSlots.Num(); ++i)
	{
		if (!EvtSlots[i].bFired && T >= EvtSlots[i].At)
		{
			EvtSlots[i].bFired = true;
			FireEvent(EvtSlots[i].Type, i);
		}
	}
	// 金の PE は動く = 事件地点を追従（参加判定も個体へ吸着）
	if (EvtActiveType == 0 && GoldMob.IsValid())
	{
		EvtActiveLoc = GoldMob->GetActorLocation();
	}
	// 参加の計測窓（位置を持つ事件のみ）: 発火時に遠かった機体が EVT_PartRM 内へ入ったら「参加」
	if (EvtPartWinT > 0.f)
	{
		EvtPartWinT -= Dt;
		for (const TWeakObjectPtr<AXGearPawn>& W : EvtFarAtFire)
		{
			AXGearPawn* P = W.Get();
			if (P && !EvtArrived.Contains(W)
			    && FVector::Dist2D(P->GetActorLocation(), EvtActiveLoc) / M2CM <= EVT_PartRM)
			{
				EvtArrived.Add(W);
			}
		}
		if (EvtPartWinT <= 0.f)
		{
			const int32 NFar = EvtFarAtFire.Num();
			const int32 NIn = EvtArrived.Num();
			EvtPartSum += NIn;
			++EvtPartEvents;
			if (NIn == 0)
			{
				++EvtZeroPart;
			}
			// 🔴 「誰も来ない事件」の検出（Ric 要求）: 参加 0 は事件の設計不良のシグナル
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVENT] 参加 %s: 接近 %d/%d 機（%.0f%% / 窓 %.0fs 半径 %.0fm）%s"),
			       EvtTypeName(EvtActiveType), NIn, NFar,
			       NFar > 0 ? 100.f * NIn / NFar : 0.f, EVT_PartWinSec, EVT_PartRM,
			       NIn == 0 ? TEXT("🔴 誰も来ない事件") : TEXT(""));
		}
	}
	// 窓の終了
	if (EvtActiveType >= 0 && T >= EvtActiveUntil)
	{
		UE_LOG(LogTemp, Log, TEXT("[EVENT] 終了 %s t=%.0fs"), EvtTypeName(EvtActiveType), T);
		EvtActiveType = -1;
		EvtActiveIdx = -1;
	}
	// セッション末尾のサマリ（8 分無人ランの機械検収 = 全種発火 / 参加率 / 誰も来ない事件）
	if (T >= SessionLimitSec() - 1.5f && EvtFiredCount > 0 && !bEvtSummaryLogged)
	{
		bEvtSummaryLogged = true;
		int32 NTypes = 0;
		for (int32 i = 0; i < 4; ++i)
		{
			NTypes += (EvtFiredByType[i] > 0) ? 1 : 0;
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[EVENT] サマリ: 発火 %d/%d 件 / 種別 %d/4（GOLD %d / RAIN %d / BLACKOUT %d "
		            "/ ALL_SORTIE %d）/ 参加計測 %d 件 平均接近 %.1f 機 / 誰も来ない事件 %d"),
		       EvtFiredCount, EvtSlots.Num(), NTypes,
		       EvtFiredByType[0], EvtFiredByType[1], EvtFiredByType[2], EvtFiredByType[3],
		       EvtPartEvents, EvtPartEvents > 0 ? float(EvtPartSum) / EvtPartEvents : 0.f,
		       EvtZeroPart);
	}
}

// ---- タスク5: 無圧時間率（🔴 計測のみ = 挙動には一切影響しない）--------------------------
// 無圧 = 「脅威半径内でもなく・事件進行中でもなく・戦闘中でもない」（v31 タスク指示の定義そのまま）。
// 脅威 = 管轄内 / Guardian に狙われている / 遊撃 Guardian の近く / 取り込み個体の近く /
//        群れ反撃の対象 or 近く / 視線に狙われている。戦闘中 = IsInCombat()。
bool AXGearF1GameMode::IsPressured(const AXGearPawn* P) const
{
	if (!P || P->IsDying())
	{
		return false;
	}
	if (IsEventActive() || P->IsInCombat())
	{
		return true;
	}
	const FVector L = P->GetActorLocation();
	if (IsInAnyJurisdiction(L))
	{
		return true;
	}
	if (bGazeActive && GazeTarget.Get() == P)
	{
		return true;
	}
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		const AXGearWarden* W = *It;
		if (W->State != EWardenState::Patrol && W->CurrentTarget() == P)
		{
			return true;
		}
		if (W->IsOnSortie()
		    && FVector::Dist2D(W->GetActorLocation(), L) / M2CM <= GRD_SortiePresenceM)
		{
			return true;
		}
	}
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		const AXGearMob* M = *It;
		if (M->MobState == EMobState::Dead)
		{
			continue;
		}
		const float D = FVector::Dist2D(M->GetActorLocation(), L) / M2CM;
		if (M->IsThrall() && D <= PRS_ThrallNearM)
		{
			return true;
		}
		if (M->IsAvenging() && (M->AvengeTargetPawn() == P || D <= PRS_AvengeNearM))
		{
			return true;
		}
	}
	return false;
}

void AXGearF1GameMode::TickPressure(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickPressure");
	if (IsSessionEnded())
	{
		return;
	}
	const float T = SessionTime();
	if (T < 1.f)
	{
		return;
	}
	int32 N = 0, NPress = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (It->IsDying())
		{
			continue;
		}
		++N;
		NPress += IsPressured(*It) ? 1 : 0;
	}
	if (N == 0)
	{
		return;
	}
	const float FracPressed = float(NPress) / float(N);
	const int32 Half = (T < PRS_FrontSec) ? 0 : 1;
	PrsTotal[Half] += Dt;
	PrsPressed[Half] += Dt * FracPressed;
	PrsWinTotal += Dt;
	PrsWinPressed += Dt * FracPressed;
	PrsLogT += Dt;
	if (PrsLogT >= PRS_LogSec)
	{
		PrsLogT = 0.f;
		const float WinFree = PrsWinTotal > 0.f ? 100.f * (1.f - PrsWinPressed / PrsWinTotal) : 0.f;
		const float F0 = PrsTotal[0] > 0.f ? 100.f * (1.f - PrsPressed[0] / PrsTotal[0]) : 0.f;
		const float F1 = PrsTotal[1] > 0.f ? 100.f * (1.f - PrsPressed[1] / PrsTotal[1]) : 0.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRESSURE] t=%.0fs 窓%.0fs 無圧率 %.0f%%（累計 前半 %.0f%% / 後半 %.0f%% / 機体 %d）"),
		       T, PRS_LogSec, WinFree, F0, F1, N);
		PrsWinTotal = PrsWinPressed = 0.f;
	}
	// 終了間際に確定サマリ（A/B 比較の一次証拠。目標: 前半 ≤30%）
	if (T >= SessionLimitSec() - 1.5f && !bPrsSummaryLogged)
	{
		bPrsSummaryLogged = true;
		const float F0 = PrsTotal[0] > 0.f ? 100.f * (1.f - PrsPressed[0] / PrsTotal[0]) : 0.f;
		const float F1 = PrsTotal[1] > 0.f ? 100.f * (1.f - PrsPressed[1] / PrsTotal[1]) : 0.f;
		const float FA = (PrsTotal[0] + PrsTotal[1]) > 0.f
			? 100.f * (1.f - (PrsPressed[0] + PrsPressed[1]) / (PrsTotal[0] + PrsTotal[1])) : 0.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRESSURE] サマリ（%s）: 無圧時間率 前半(0-%.0fs) **%.0f%%** / 後半 %.0f%% "
		            "/ 全体 %.0f%%（設計目標: 前半 ≤30%% / v30 比較 = xgear.V31 0）"),
		       GXGearV31 ? TEXT("v31") : TEXT("v30 対照"), PRS_FrontSec, F0, F1, FA);
	}
}

// ---- タスク2: 管轄被覆監査（起動時 1 回）--------------------------------------------------
// 🔴 「管轄に一切触れずに 1 周できる安全線が存在しない」ことを幾何で確認する（Ric 指示）。
//    証明の形: 中心からの全方位レイ走査。ある方位で歩行可能半径帯 [0, 140m] が全て管轄に
//    覆われていれば、中心を囲む任意の閉路（= 1 周）はその方位を必ず横切り、管轄に触れる。
//    1 本でも完全被覆方位があれば安全線は存在しない（十分条件・厳密）。
//    無ければ安全線が残りうる → 半径を 100m へ自動昇格して再監査（タスク指示どおり）。
void AXGearF1GameMode::AuditJurCoverage()
{
	bJurAudited = true;
	if (!GXGearV31 || !GetWorld()->GetMapName().Contains(TEXT("F2")))
	{
		return;
	}
	TArray<FVector2D> Nests;
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (It->bTerritorial)
		{
			Nests.Add(FVector2D(It->PatrolCenter.X / M2CM, It->PatrolCenter.Y / M2CM));
		}
	}
	if (Nests.Num() == 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GRD] 被覆監査: territorial Guardian 0 基 → 監査対象なし"));
		return;
	}
	auto Audit = [&](float R, int32& OutFullAz, float& OutLaneCov) -> bool
	{
		const float RMax = F2_LoopA + F2_LoopW * 0.5f;   // 歩行可能の外縁 ≈140m
		// 走路中心線の被覆率（タスク指示「走路の被覆率を実測」）
		const float Perim = XGLoopPerimM();
		int32 NCov = 0, NAll = 0;
		for (float S = 0.f; S < Perim; S += 2.f)
		{
			const FVector2D Pt = XGLoopPointM(S);
			++NAll;
			for (const FVector2D& C : Nests)
			{
				if (FVector2D::Distance(Pt, C) <= R)
				{
					++NCov;
					break;
				}
			}
		}
		OutLaneCov = NAll > 0 ? 100.f * NCov / NAll : 0.f;
		// 全方位レイ走査（720 方位 × 2m 刻み）
		OutFullAz = 0;
		for (int32 i = 0; i < 720; ++i)
		{
			const float Th = 2.f * PI * i / 720.f;
			const FVector2D Dir(FMath::Cos(Th), FMath::Sin(Th));
			bool bFree = false;
			for (float r = 2.f; r <= RMax && !bFree; r += 2.f)
			{
				const FVector2D Pt = Dir * r;
				bool bIn = false;
				for (const FVector2D& C : Nests)
				{
					if (FVector2D::Distance(Pt, C) <= R)
					{
						bIn = true;
						break;
					}
				}
				bFree = !bIn;
			}
			OutFullAz += bFree ? 0 : 1;
		}
		return OutFullAz > 0;
	};
	int32 FullAz = 0;
	float LaneCov = 0.f;
	float R = XGearGetJurV31R();
	bool bSealed = Audit(R, FullAz, LaneCov);
	UE_LOG(LogTemp, Warning,
	       TEXT("[GRD] 被覆監査: 管轄 %d 基 r=%.0fm / 走路中心線の被覆率 %.0f%% / 完全被覆方位 %d/720"),
	       Nests.Num(), R, LaneCov, FullAz);
	if (!bSealed)
	{
		// 安全線が残りうる → 100m へ自動昇格して再監査（Ric 指示「存在するなら 100m まで上げる」）
		XGearSetJurV31R(JUR_RadiusV31FallbackM);
		R = XGearGetJurV31R();
		bSealed = Audit(R, FullAz, LaneCov);
		UE_LOG(LogTemp, Warning,
		       TEXT("[GRD] 被覆監査: 90m では安全線が残りうる → **r=%.0fm へ自動昇格** / "
		            "被覆率 %.0f%% / 完全被覆方位 %d/720"),
		       R, LaneCov, FullAz);
	}
	if (bSealed)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[GRD] 被覆監査 判定: 管轄に一切触れずに 1 周できる安全線 = **存在しない** ✅"
		            "（完全被覆方位を全ての周回経路が横切る）"));
	}
	else
	{
		UE_LOG(LogTemp, Error,
		       TEXT("[GRD] 🔴 被覆監査 判定: r=%.0fm でも安全線が残りうる — Ric 裁定を要請"), R);
	}
}

// ================= v32 追跡の経済（docs/32）=========================================
// §3 賞金首: 1位の椅子を「座り続けると熱くなる椅子」にする（順位固定化の第二の対策）。
// 王の視線（地面のオレンジ円 = 位置の圧）と賞金首（機体の金 = 身分の圧）は描画チャンネルが
// 別で競合しない — 王もプレイヤーも同じ 1 位を狙う多重圧は docs/32 の意図どおり。
void AXGearF1GameMode::TickBounty(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickBounty");
	if (!XGearV32Enabled() || IsSessionEnded())
	{
		if (AXGearPawn* Bp = BountyPawnW.Get())
		{
			Bp->SetBounty(false);
			BountyPawnW = nullptr;
		}
		BountyCand = nullptr;
		BountyHoldT = 0.f;
		return;
	}
	TArray<FRankRow> Rows;
	GetRanking(Rows, nullptr);
	AXGearPawn* Top = Rows.Num() > 0 ? const_cast<AXGearPawn*>(Rows[0].Pawn) : nullptr;
	// 成立中 → 陥落判定（失速 or 順位転落 or 執行）
	if (AXGearPawn* Bp = BountyPawnW.Get())
	{
		const TCHAR* FallWhy = nullptr;
		if (Bp->IsDying())            { FallWhy = TEXT("執行"); }
		else if (Bp->IsVulnerable())  { FallWhy = TEXT("失速"); }
		else if (Top != Bp)           { FallWhy = TEXT("順位転落"); }
		if (FallWhy)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[BOUNTY] 陥落 %s（%s）— 金の発光が消える。再カウント開始"),
			       *Bp->GetName(), FallWhy);
			Bp->SetBounty(false);
			BountyPawnW = nullptr;
			BountyCand = nullptr;
			BountyHoldT = 0.f;
		}
		return;
	}
	// 候補の連続保持カウント（失速中・死亡中は「座っていない」）
	if (!Top || Top->IsVulnerable() || Top->IsDying())
	{
		BountyCand = nullptr;
		BountyHoldT = 0.f;
		return;
	}
	if (Top != BountyCand.Get())
	{
		BountyCand = Top;
		BountyHoldT = 0.f;
		return;
	}
	BountyHoldT += Dt;
	if (BountyHoldT >= BOUNTY_HoldSec)
	{
		BountyPawnW = Top;
		Top->SetBounty(true);
		UE_LOG(LogTemp, Warning,
		       TEXT("[BOUNTY] 🔴 成立 %s（1位を %.0fs 連続保持）— 全員のレーダーに映り、金の発光は"
		            TEXT("**消灯でも隠せない**（押し付けられた呪い族）。失速報酬 = 下剋上 ×%.1f ×%.1f")),
		       *Top->GetName(), BOUNTY_HoldSec, SCORE_UpsetMul, BOUNTY_BonusMul);
	}
}

// §5 リベンジマーク: 自分にしか見えない赤い細環（製品テレグラフ = 視線リングと同じ例外扱い。
// 将来 Niagara/デカール化）。表示はローカルプレイヤーの分だけ = 「自分にしか見えない」の実装形
void AXGearF1GameMode::TickRevengeRing()
{
	XGEAR_GT_SCOPE("F1GameMode.TickRevengeRing");
	if (!XGearV32Enabled())
	{
		return;
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* Me = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!Me)
	{
		return;
	}
	AXGearPawn* T = Me->RevengeTarget.Get();
	if (!T || T->IsDying() || GetWorld()->GetTimeSeconds() > Me->RevengeUntil)
	{
		return;
	}
	DrawDebugCircle(GetWorld(), T->GetActorLocation() + FVector(0, 0, 22.f), REV_RingRM * M2CM,
	                28, FColor(255, 40, 40), false, -1.f, 0, 3.f,
	                FVector(1, 0, 0), FVector(0, 1, 0), false);
}

// §2 スティールの無人リグ: 「A 吸収中 → B 体当たり → 弾き → B 確保」を決定論的に作る。
// 🔴 リグ設計の根拠（4 回の実測で確定）: ①0.8s の吸収窓は静止からの接近では間に合わない →
//    吸収時間は xgear.StealAbsorbSec で広げて**機構**を証明する（製品値は不変）
//    ②Clash 解決は D-3 以来**プレイヤー機のみ**で走る（ResolveClashes 冒頭）→ bot 同士は
//    構造的に Clash しない。よって A = **プレイヤー（静止吸収）** / B = bot（突撃）とする。
// 実行例: --exec-extra "xgear.AutoPilot 0, xgear.StealTest 10, xgear.StealAbsorbSec 3.0"
void AXGearF1GameMode::TickStealTest(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickStealTest");
	if (GXGearStealTest <= 0.f)
	{
		return;
	}
	// 🔴 v38 §3: 残骸粒への置換でスティール（v32）を**廃止**した（docs/38 §3 が docs/32 §2 を置換）。
	//   取得は吸着（近づくだけ）= 奪い合いは「散らばった山を誰が先に掃除するか」の競争へ移行。
	//   本リグは休止（機構が存在しないため検証対象なし）。経済の連続性は 8 分ランの進化到達 +
	//   総価値（OrbTotalF）で検証する。呼ばれても 1 度だけ告知して何もしない。
	if (!bStealTestDone)
	{
		bStealTestDone = true;
		StealTestPhase = 3;
		UE_LOG(LogTemp, Warning,
		       TEXT("[STEAL] リグ休止 = v38 §3 粒化でスティール廃止（吸着取得に置換）"));
	}
}

// ---- v38 §4: 捕獲浮上の連鎖リグ（docs/38 §4・§7）------------------------------------------
// A) 捕獲 → 浮上 → 25m 到達 → 捕獲者へ得点。
// B) 別 PE を捕獲 → 中腹で妨害者が撃墜 → 網が裂け落下 → 中立（Idle）→ 再捕獲可、
//    かつ**捕獲者にも妨害者にも得点が入らない**（遅らせる妨害 = 陰性対照）。
// 直接呼び（StartLevitation/KnockDownLevitation）で状態機械を決定論に検証する
//（ショット→撃墜の配線は [SHOT] 撃墜カウンタ + 8 分ランで別途確認）。
// 実行例: --exec-extra "xgear.AutoPilot 0, xgear.CaptureLevTest 8, xgear.GuardianFreeze 1"
void AXGearF1GameMode::TickCaptureLevTest(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickCaptureLevTest");
	if (GXGearCaptureLevTest <= 0.f)
	{
		return;
	}
	const float T = SessionTime();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;
	}
	static int32 Phase = -1;
	static float T0 = 0.f;
	static float PScoreSnap = 0.f;
	static float BScoreSnap = 0.f;
	static TWeakObjectPtr<AXGearMob> Cap;
	static TWeakObjectPtr<AXGearPawn> Intruder;
	static bool bStarted = false;

	auto MoveFrontMob = [&](float Fwd) -> AXGearMob*
	{
		AXGearMob* Best = nullptr;
		float BestD = 1e12f;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			AXGearMob* M = *It;
			if (!M || M->MobState == EMobState::Dead || M->MobState == EMobState::Return
			    || M->IsLevitating())
			{
				continue;
			}
			const float D = FVector::DistSquared(M->GetActorLocation(), P->GetActorLocation());
			if (D < BestD) { BestD = D; Best = M; }
		}
		if (Best)
		{
			const FVector F = P->GetActorForwardVector().GetSafeNormal2D();
			FVector L = P->GetActorLocation() + F * Fwd * M2CM;
			L.Z = P->GetActorLocation().Z;
			Best->RigMoveHome(L);
		}
		return Best;
	};

	if (!bStarted && T >= GXGearCaptureLevTest)
	{
		bStarted = true;
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Intruder = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(),
			P->GetActorLocation() + FVector(6.f * M2CM, 0.f, 150.f), FRotator::ZeroRotator, SP);
		if (AXGearMob* M = MoveFrontMob(8.f))
		{
			PScoreSnap = P->Score;
			Cap = M;
			M->StartLevitation(P);
			Phase = 0;
			T0 = T;
			UE_LOG(LogTemp, Warning,
			       TEXT("[CAPLEV] 開始: A=%s 捕獲浮上（差し渡し %.2fm / 得点前 %.0f）→ 25m 到達を待つ"),
			       *M->GetName(), M->GameplaySpanM(), PScoreSnap);
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("[CAPLEV] 🔴 PE 不在でリグ不成立"));
			Phase = 99;
		}
		return;
	}
	if (Phase == 0)
	{
		if (!Cap.IsValid() || Cap->MobState == EMobState::Dead)
		{
			const float Gain = P->Score - PScoreSnap;
			UE_LOG(LogTemp, Warning,
			       TEXT("[CAPLEV] A 浮上完了 → 捕獲者の得点 +%.0f（%.1fs）%s"),
			       Gain, T - T0, Gain > 0.5f ? TEXT("✅ 25m で得点確定") : TEXT("🔴 得点が入らない"));
			if (AXGearMob* M2 = MoveFrontMob(8.f))
			{
				PScoreSnap = P->Score;
				BScoreSnap = Intruder.IsValid() ? Intruder->Score : 0.f;
				Cap = M2;
				M2->StartLevitation(P);
				Phase = 1;
				T0 = T;
				UE_LOG(LogTemp, Warning, TEXT("[CAPLEV] B=%s 捕獲浮上 → 中腹で妨害者が撃墜する"),
				       *M2->GetName());
			}
			else
			{
				Phase = 99;
			}
		}
		else if (T - T0 > 30.f)
		{
			UE_LOG(LogTemp, Error, TEXT("[CAPLEV] 🔴 A タイムアウト（25m に届かない）"));
			Phase = 99;
		}
		return;
	}
	if (Phase == 1)
	{
		AXGearMob* M = Cap.Get();
		if (M && M->IsLevitating()
		    && (M->GetActorLocation().Z - P->GetActorLocation().Z) / M2CM > 6.f)
		{
			M->KnockDownLevitation(Intruder.Get());
			Phase = 2;
			T0 = T;
			UE_LOG(LogTemp, Warning, TEXT("[CAPLEV] 中腹で撃墜実行（妨害者 = %s）→ 落下・中立化を待つ"),
			       Intruder.IsValid() ? *Intruder->GetName() : TEXT("?"));
		}
		else if (!M || M->MobState == EMobState::Dead)
		{
			UE_LOG(LogTemp, Error, TEXT("[CAPLEV] 🔴 撃墜前に B が消失/完了"));
			Phase = 99;
		}
		else if (T - T0 > 30.f)
		{
			Phase = 99;
		}
		return;
	}
	if (Phase == 2)
	{
		if (T - T0 < 1.5f)
		{
			return;   // 落下（数百 ms）+ 中立遷移を待つ
		}
		AXGearMob* M = Cap.Get();
		const bool bAliveNeutral = M && M->MobState != EMobState::Dead
			&& M->MobState != EMobState::Return && !M->IsLevitating();
		const float PGain = P->Score - PScoreSnap;
		const float BGain = (Intruder.IsValid() ? Intruder->Score : BScoreSnap) - BScoreSnap;
		bool bRecap = false;
		if (M && bAliveNeutral)
		{
			M->StartLevitation(P);   // 再捕獲可の実証
			bRecap = M->IsLevitating();
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[CAPLEV] 撃墜連鎖 判定: 落下後 中立=%s / 捕獲者Δ%.0f / 妨害者Δ%.0f / 再捕獲=%s → %s"),
		       bAliveNeutral ? TEXT("○") : TEXT("×"), PGain, BGain, bRecap ? TEXT("○") : TEXT("×"),
		       (bAliveNeutral && PGain < 0.5f && BGain < 0.5f && bRecap)
		           ? TEXT("✅ 撃墜=遅らせる妨害（得点は移らない・振り出しに戻る）")
		           : TEXT("🔴 要調査"));
		Phase = 3;
		return;
	}
}

// ---- v40 §4: 複数ドローン同時浮上リグ（[NET] / docs/40 §4 の実写・PERFW 用）--------------
//  目的は 2 つ:
//   ① 遠景の色可読性: 「空に浮かぶ複数ドローンが誰の獲物か色で読めるか」を実写で確認する。
//      捕獲者色は自機の PointLight から採る（GetTintColor）。ここでは 1 機のプレイヤーで
//      複数の色を出すため、捕獲の瞬間だけライト色を差し替え → StartLevitation が snapshot →
//      即復元する（自機の見た目は不変・製品挙動に触れない）。5 色を扇状に前方展開。
//   ② PERFW worst: 実ドローン（29,983 tris）を複数機**同時に**浮上させ続け、最悪の描画負荷を作る。
//      浮上は 25m 到達で終わるので、同時数が Want を割ったら最寄りの空き PE を足して維持する。
//  cvar 既定 0（リグのみ・製品には出ない）。AutoPilot 0 と併用（実カメラで見せる）。
static float GXGearDroneShowTest = 0.f;
static FAutoConsoleVariableRef CVarXGearDroneShowTest(
	TEXT("xgear.DroneShowTest"), GXGearDroneShowTest,
	TEXT("rig only: >0 = 複数色ドローンを維持（遠景/worst） / <0 = 単機を前方 5m 低位置に固定（近景の一体感） / 0=off"));

void AXGearF1GameMode::TickDroneShowTest(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickDroneShowTest");
	if (GXGearDroneShowTest == 0.f)
	{
		return;
	}
	const bool bSolo = GXGearDroneShowTest < 0.f;   // <0 = 近景ソロ（1 機・前方 5m・再捕獲しない）
	const float Trigger = FMath::Abs(GXGearDroneShowTest);
	const float T = SessionTime();
	if (T < Trigger)
	{
		return;
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;
	}
	UPointLightComponent* PL = P->FindComponentByClass<UPointLightComponent>();
	if (!PL)
	{
		return;   // 自機のアンダーグロー未解決（開始直後）— 次フレームで
	}

	static const FLinearColor Palette[5] = {
		FLinearColor(0.25f, 0.55f, 2.0f),   // 青（自機の既定）
		FLinearColor(2.0f, 0.85f, 0.15f),   // 橙
		FLinearColor(0.30f, 2.0f, 0.45f),   // 緑
		FLinearColor(2.0f, 0.30f, 1.6f),    // マゼンタ
		FLinearColor(0.30f, 1.6f, 2.0f),    // シアン
	};
	static int32 ColorIdx = 0;
	static float NextT = 0.f;

	// 現在の同時浮上数
	int32 Lev = 0;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (*It && (*It)->IsLevitating()) { ++Lev; }
	}
	const int32 Want = bSolo ? 1 : 6;   // 近景=1 機で固定 / 遠景=6 機を維持（worst 条件）
	if (Lev >= Want || T < NextT)
	{
		return;
	}
	// 最寄りの空き PE
	AXGearMob* Best = nullptr;
	float BestD = 1e12f;
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		AXGearMob* M = *It;
		if (!M || M->MobState == EMobState::Dead || M->MobState == EMobState::Return
		    || M->IsLevitating())
		{
			continue;
		}
		const float D = FVector::DistSquared(M->GetActorLocation(), P->GetActorLocation());
		if (D < BestD) { BestD = D; Best = M; }
	}
	if (!Best)
	{
		return;
	}
	// 配置: 近景=前方 5m 正面（一体感の寄り） / 遠景=前方 10〜14m に扇状展開（色が分離して読める）
	const float Ang = bSolo ? 0.f : (float)((ColorIdx % 5) - 2) * 12.f;   // -24..+24°
	const FVector F = P->GetActorForwardVector().GetSafeNormal2D().RotateAngleAxis(Ang, FVector::UpVector);
	const float DistM = bSolo ? 5.f : (10.f + 2.f * (float)(ColorIdx % 3));
	FVector L = P->GetActorLocation() + F * DistM * M2CM;
	L.Z = P->GetActorLocation().Z;
	Best->RigMoveHome(L);
	// 捕獲の瞬間だけライト色 + ネット Lv を差し替え（StartLevitation/Drone::Setup が同期 snapshot）→ 即復元。
	// 遠景: Lv 1/2/3 と 5 色を巡回 = 意匠リング 1/2/3 本と色が空に混在（Lv/所有者の見分けを実写 / item 8）。
	// 近景: 青・Lv2（アーム + リング 2 本が寄りで読める）。
	const int32 UseColor = bSolo ? 0 : (ColorIdx % 5);
	const int32 UseLv = bSolo ? 2 : (1 + (ColorIdx % 3));
	const FLinearColor Save = PL->GetLightColor();   // GetLightColor は FLinearColor を返す
	const int32 SaveLv = P->NetLevel;
	PL->SetLightColor(Palette[UseColor]);
	P->NetLevel = UseLv;
	Best->StartLevitation(P);
	PL->SetLightColor(Save);
	P->NetLevel = SaveLv;
	UE_LOG(LogTemp, Warning,
	       TEXT("[NET] DroneShowTest%s: 捕獲 %s → 色#%d Lv%d / 同時浮上 %d→%d（目標 %d）"),
	       bSolo ? TEXT("(近景ソロ)") : TEXT(""), *Best->GetName(), UseColor, UseLv, Lev, Lev + 1, Want);
	++ColorIdx;
	NextT = T + 0.6f;   // 連続捕獲の間隔
}

// ---- v32 §7-2: 相互作用マトリクスの最悪重なりリグ（docs/32）------------------------------
// 「賞金首 × 過食 × 取り込み × 群れ反撃」を**同時に**プレイヤーへ強制し、24s 窓で
//  ①生存（死ぬなら執行のみ）②HP が floor を割らない ③移動が奪われない を機械計測する。
//  全部が一斉に来るのは意図どおり（docs/32 §4 点検事項）— 検証するのは**脱出可能性が残る**こと。
static float GXGearWorstTest = 0.f;
static FAutoConsoleVariableRef CVarXGearWorstTest(
	TEXT("xgear.WorstTest"), GXGearWorstTest,
	TEXT("rig only: force bounty+glut+thrall+avenge on the player at this second (0=off)"));

void AXGearF1GameMode::TickWorstTest(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickWorstTest");
	if (GXGearWorstTest <= 0.f)
	{
		return;
	}
	const float T = SessionTime();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;
	}
	if (!bWorstTestDone && T >= GXGearWorstTest)
	{
		bWorstTestDone = true;
		WorstT = 0.f;
		WorstHpMin = P->HP;
		// 管轄 B（巣 0,0）の内側へ置く = 過食への Guardian 反応（[GLUT]）も同じ窓で機械証明する
		P->SetActorLocation(FVector(0.f, 15.f * M2CM, 300.f), false, nullptr,
		                    ETeleportType::TeleportPhysics);
		// ① 賞金首 + ② 過食（rig 強制。過食は窓いっぱい持続させる = 最悪条件の固定）
		P->SetBounty(true);
		BountyPawnW = P;   // TickBounty の管理下に置く（陥落 = 失速/転落も本物と同じ経路で出る）
		P->GlutUntil = GetWorld()->GetTimeSeconds() + 24.0;
		// ③ 取り込み（全 PE）+ ④ 群れ反撃（60m 内の同種問わず全個体 → プレイヤーへ収束）
		int32 NThrall = 0, NAvenge = 0;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (It->MobState == EMobState::Dead)
			{
				continue;
			}
			It->MakeThrall();
			++NThrall;
			if (FVector::Dist2D(It->GetActorLocation(), P->GetActorLocation()) / M2CM <= 60.f)
			{
				It->StartAvenge(P, TEXT("WORST_RIG"));
				++NAvenge;
			}
		}
		GXGearThrallActive = true;   // 徘徊機体も FLEE を捨てる（実際の取り込みと同じ全条件）
		UE_LOG(LogTemp, Warning,
		       TEXT("[WORST] 🔴 最悪重なり 発火 t=%.0fs: 賞金首+過食(24s)+取り込み %d 体+群れ反撃 %d 体"
		            TEXT(" — 24s 窓で脱出可能性を計測")),
		       T, NThrall, NAvenge);
		return;
	}
	if (WorstT < 0.f)
	{
		return;
	}
	WorstT += Dt;
	// 計測（毎 Tick 累積 / 2s ごとに 1 行）
	WorstHpMin = FMath::Min(WorstHpMin, P->HP);
	const float Spd = P->GetVelocity().Size2D() / M2CM;
	WorstSpeedSum += Spd;
	++WorstSpeedN;
	float NearM = 1e9f;
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		NearM = FMath::Min(NearM,
		                   FVector::Dist2D(It->GetActorLocation(), P->GetActorLocation()) / M2CM);
	}
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (It->MobState != EMobState::Dead)
		{
			NearM = FMath::Min(NearM,
			                   FVector::Dist2D(It->GetActorLocation(), P->GetActorLocation()) / M2CM);
		}
	}
	WorstNearMin = FMath::Min(WorstNearMin, NearM);
	WorstLogT += Dt;
	if (WorstLogT >= 2.f)
	{
		WorstLogT = 0.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[WORST] t=+%.0fs HP %.0f / 速度 %.1fm/s / 最寄り脅威 %.1fm / dash %s"),
		       WorstT, P->HP, Spd, NearM,
		       P->LastDashStartT > 0 ? TEXT("使用実績あり") : TEXT("温存"));
	}
	if (WorstT >= 24.f)
	{
		WorstT = -1.f;
		const float AvgSpd = WorstSpeedN > 0 ? WorstSpeedSum / WorstSpeedN : 0.f;
		const float FloorHp = HpMax * PvpDamageFloor;
		const bool bAlive = !P->IsDying();
		const bool bFloorOk = WorstHpMin >= FloorHp - 0.5f;
		const bool bMoveOk = AvgSpd >= 3.0f;   // 巡航 7.5 の 4 割 = 「移動が奪われていない」下限
		UE_LOG(LogTemp, Warning,
		       TEXT("[WORST] 判定: 生存 %s / HP最低 %.0f（floor %.0f を%s）/ 平均速度 %.1fm/s（%s）"
		            TEXT(" / 最小脅威距離 %.1fm → **脱出可能性 %s**")),
		       bAlive ? TEXT("✅") : TEXT("執行された（死の経路は執行のみ = 仕様どおり）"),
		       WorstHpMin, FloorHp, bFloorOk ? TEXT("割らない ✅") : TEXT("🔴 割った"),
		       AvgSpd, bMoveOk ? TEXT("維持 ✅") : TEXT("🔴 阻害"),
		       WorstNearMin,
		       (bFloorOk && bMoveOk) ? TEXT("残る ✅") : TEXT("🔴 要再設計"));
	}
}

// ---- v32 §5: リベンジ連鎖リグ（docs/32）--------------------------------------------------
// 「B が私を失速させる → 執行 → 復帰マーク → 私が B を失速させる = 復讐成立」を
// **実コード経路のまま**強制する（リグが直接書くのは RPMn だけ = 失速の引き金。
// 帰属・記録・マーク・加点はすべて製品コードが行う）。bot 同士は Clash しないため
// 相手役 B は必ずプレイヤーと組む。実行例: --exec-extra "xgear.AutoPilot 0, xgear.RevengeTest 8"
static float GXGearRevengeTest = 0.f;
static FAutoConsoleVariableRef CVarXGearRevengeTest(
	TEXT("xgear.RevengeTest"), GXGearRevengeTest,
	TEXT("rig only: run the full revenge chain proof at this session second (0=off)"));

void AXGearF1GameMode::TickRevengeTest(float Dt)
{
	XGEAR_GT_SCOPE("F1GameMode.TickRevengeTest");
	if (GXGearRevengeTest <= 0.f)
	{
		return;
	}
	const float T = SessionTime();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!P)
	{
		return;
	}
	const FVector RigLoc(-30.f * M2CM, -95.f * M2CM, 2.4f * M2CM);
	if (!bRevTestDone && T >= GXGearRevengeTest)
	{
		bRevTestDone = true;
		P->SetActorLocation(RigLoc, false, nullptr, ETeleportType::TeleportPhysics);
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		RevB = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(),
			RigLoc + FVector(9.f * M2CM, 0.f, 150.f), FRotator::ZeroRotator, SP);
		if (RevB.IsValid())
		{
			RevB->ApplyGearScale(V9GearScale);
		}
		RevTestPhase = 0;
		RevTestT = 0.f;
		UE_LOG(LogTemp, Warning, TEXT("[REVENGE] リグ開始 t=%.0fs（B=%s が私を失速させるところから）"),
		       T, RevB.IsValid() ? *RevB->GetName() : TEXT("×"));
		return;
	}
	AXGearPawn* B = RevB.Get();
	if (RevTestPhase < 0 || RevTestPhase >= 4 || !B)
	{
		return;
	}
	RevTestT += Dt;
	switch (RevTestPhase)
	{
	case 0:   // B（高回転）が静止した私へ突撃 → 私が敗者 = LastClashBy に B が入る
	{
		FVector D = P->GetActorLocation() - B->GetActorLocation();
		D.Z = 0.f;
		B->SetBotDrive(D.GetSafeNormal(), true, false);
		if (P->LastClashBy == B)
		{
			// 失速の引き金だけリグが引く（閾値割れ → VULNERABLE → AwardStallCredit は製品コード）
			P->RPMn = 0.05f;
			RevTestPhase = 1;
			RevTestT = 0.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[REVENGE] リグ: B の Clash を確認 → RPMn を落として失速させる"));
		}
		break;
	}
	case 1:   // 失速帰属（AwardStallCredit）を待って執行。
		// 🔴 初版の失敗: RPMn 強制が一回きり → 回復して VULNERABLE の grace 3.0s が伸び、
		//    帰属窓 4.0s を超過 = 自滅扱いでマークが開かなかった（リグ実測）。**毎 tick 強制**する
		if (P->IsVulnerable())
		{
			P->ExecuteKill(nullptr, TEXT("リグ:仇の記録"));   // LastStallerPawn（=B）が仇として記録される（製品コード）
			RevTestPhase = 2;
			RevTestT = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[REVENGE] リグ: 執行 → 復帰後にマークが開くはず"));
		}
		else
		{
			P->RPMn = 0.05f;   // grace 3.0s を最短で満了させる（帰属窓 4.0s の内側に収める）
		}
		break;
	case 2:   // 復帰待ち → 私（高回転）が B（低回転）を返り討ちにする配置
		if (!P->IsDying() && P->RevengeTarget.Get() == B)
		{
			P->SetActorLocation(B->GetActorLocation() + FVector(-8.f * M2CM, 0.f, 150.f),
			                    false, nullptr, ETeleportType::TeleportPhysics);
			P->RPMn = 1.0f;    // 私が勝者になる条件（リグ = 引き金のみ）
			B->RPMn = 0.45f;
			B->SetBotDrive(FVector::ZeroVector, false, true);   // B は棒立ち（的）
			RevTestPhase = 3;
			RevTestT = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[REVENGE] リグ: 復帰マーク確認 → 仇 B へ接近"));
		}
		else if (RevTestT > 12.f)
		{
			RevTestPhase = 4;
			UE_LOG(LogTemp, Error, TEXT("[REVENGE] 🔴 リグ: 復帰マークが開かない（記録失敗）"));
		}
		break;
	case 3:   // 私が B に体当たり → B 敗者 → B を失速させる → AwardStallCredit → 復讐成立
	{
		// プレイヤーは SetBotDrive で動かない（PC 制御）→ B を私へ歩かせて衝突させる
		FVector D = P->GetActorLocation() - B->GetActorLocation();
		D.Z = 0.f;
		B->SetBotDrive(D.GetSafeNormal(), false, false);
		if (B->LastClashBy == P)
		{
			B->RPMn = 0.05f;   // B の失速の引き金（帰属・復讐成立の判定は製品コード）
			RevTestPhase = 4;
			UE_LOG(LogTemp, Warning,
			       TEXT("[REVENGE] リグ: 私の Clash を確認 → B を失速させる（成立ログを待つ）"));
		}
		else if (RevTestT > 15.f)
		{
			RevTestPhase = 4;
			UE_LOG(LogTemp, Error, TEXT("[REVENGE] 🔴 リグ: 返り討ちの Clash が起きない"));
		}
		break;
	}
	default:
		break;
	}
	if (RevTestT > 25.f && RevTestPhase < 4)
	{
		RevTestPhase = 4;
		UE_LOG(LogTemp, Error, TEXT("[REVENGE] 🔴 リグ: フェーズ %d でタイムアウト"), RevTestPhase);
	}
}
