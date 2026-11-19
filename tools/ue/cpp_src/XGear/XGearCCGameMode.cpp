#include "XGearCCGameMode.h"
#include "XGearGTProbe.h"
#include "XGearCCHUD.h"
#include "XGearCCGameState.h"   // 🔴 完成フェーズ 段 1: 規則の器（全員に配る試合の状態・持ち主の状態・持ち主の口）
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearCCExt.h"           // C-2P: 増築の動く部品（可動橋・レリック・仮の形の札）
#include "XGearLook.h"            // 世界の見え（全モード共通）
#include "XGearLookLA.h"          // L-A（docs/80）: 部品ごとのビット xgear.LA
#include "XGearLookLB.h"          // L-B（docs/82）: 部品ごとのビット xgear.LB
#include "XGearTuning.h"          // L-A の値（XGearTuning::LA::CC）
#include "XGearShell.h"           // 確認部屋の入口・Esc（部品）
#include "Camera/CameraActor.h"          // 框の撮影（段 8）: 置いたカメラ
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "UnrealClient.h"               // FScreenshotRequest
#include "XGearPerf.h"                  // NoteArtifact（撮影のヒッチを性能の計測から外す）
#include "Components/BoxComponent.h"               // 坂の周回（段 10）: 機体どうしの当たりだけを切る
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"                // GEngine->Exec（框の A/B のコマンド）
#include "Engine/ExponentialHeightFog.h"   // 霧の第 2 層（C-2R 3-c）
#include "Engine/DirectionalLight.h"          // C-2N-B: 盤面の光を部品ごとに切る口（xgear.CCKit*）
#include "Components/DirectionalLightComponent.h"
#include "Engine/SkyLight.h"
#include "Engine/PostProcessVolume.h"
#include "Components/SkyLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Materials/MaterialParameterCollection.h"          // C-2R Round 2: MPC_XGearCC
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"     // FInputKeyParams（実キーの経路のリグ）
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"   // C-2N-C: コアの状態（材のスカラ State）
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

using namespace XGearCC;

// ════ CFG（-1 = XGearCCTuning の値）════
static int32 GXGearCCBlue = -1;
static FAutoConsoleVariableRef CVarXGearCCBlue(TEXT("xgear.CCBlue"), GXGearCCBlue,
	TEXT("CC: 自分のチームの色の候補（-1 = 既定 0 / 0 = 青 / 1 = シアン寄り / 2 = 白青）"));
static int32 GXGearCCCoreOwner = -1;
static FAutoConsoleVariableRef CVarXGearCCCoreOwner(TEXT("xgear.CCCoreOwner"), GXGearCCCoreOwner,
	TEXT("CC: コアの灯の色の下見（-1 = 中立 / 0 = チーム A / 1 = チーム B）。制圧の規則は C-3"));
static int32 GXGearCCRole = -1;
static FAutoConsoleVariableRef CVarXGearCCRole(TEXT("xgear.CCRole"), GXGearCCRole,
	TEXT("CC: 自機の役割（-1 = 既定 0 / 0 = ASSAULT / 1 = DEFENDER / 2 = SUPPORT / 3 = OPERATOR）"));
static float GXGearCCMobK = -1.f;
static FAutoConsoleVariableRef CVarXGearCCMobK(TEXT("xgear.CCMobK"), GXGearCCMobK,
	TEXT("CC: 機動 % の圧縮（-1 = 既定 0.5 / 1 = % そのまま / 0 = 全ロール同じ）"));
static float GXGearCCVMax = -1.f;
static FAutoConsoleVariableRef CVarXGearCCVMax(TEXT("xgear.CCVMax"), GXGearCCVMax,
	TEXT("CC 舵: 機動 100% の最高速 m/s（-1 = 既定 10）"));
static float GXGearCCAcc = -1.f;
static FAutoConsoleVariableRef CVarXGearCCAcc(TEXT("xgear.CCAcc"), GXGearCCAcc,
	TEXT("CC 舵: 機動 100% の加速 m/s²（-1 = 既定 4）"));
static float GXGearCCOmega0 = -1.f;
static FAutoConsoleVariableRef CVarXGearCCOmega0(TEXT("xgear.CCOmega0"), GXGearCCOmega0,
	TEXT("CC 舵: 機動 100% の舵の利き °/s（-1 = 既定 90）"));
static int32 GXGearCCIdleFwd = 1;
static FAutoConsoleVariableRef CVarXGearCCIdleFwd(TEXT("xgear.CCIdleFwd"), GXGearCCIdleFwd,
	TEXT("CC: アイドリング前進（1 = 既定 / 0 = 入力なしで惰行して止まる）"));
// 🔴 C-4H 段 7（Ric 2026-11-17 docs/78 §5d-2）: CORE CONQUEST は 4 vs 4（計 8 機）= 1 チームの機体の数。5 = 前の 5v5（出撃点は 1 チーム 5 つのまま = 戻せる）
static int32 GXGearCCTeamSize = 4;
static FAutoConsoleVariableRef CVarXGearCCTeamSize(TEXT("xgear.CCTeamSize"), GXGearCCTeamSize,
	TEXT("CC 1 チームの機体の数（C-4H 段 7・docs/78 §5d-2）: 4 = 既定 = 4 対 4（編成 = 各ロール 1 機 A・D・S・O）/ 5 = 前の 5 対 5（A2 D1 S1 O1）。出撃点の数まで。起動のときに読む"));
static int32 GXGearCCDummies = 1;
static FAutoConsoleVariableRef CVarXGearCCDummies(TEXT("xgear.CCDummies"), GXGearCCDummies,
	TEXT("CC: 出撃点に残りの機体を置く（1 = 既定 = 4 対 4 = 8 機の仮配置〔xgear.CCTeamSize〕/ 0 = 自機だけ）。bot は C-3"));
static int32 GXGearCCColorRow = 0;
static FAutoConsoleVariableRef CVarXGearCCColorRow(TEXT("xgear.CCColorRow"), GXGearCCColorRow,
	TEXT("CC: チーム色の見本を出撃点の前に並べる（0 = 無し / 1 = 並べる / 2 = 並べて自機を止める = 撮影用）"));
static int32 GXGearCCColorRowRole = 0;   // 🔴 C-4H 段 4: 色見本の列の機体の役割（OPERATOR の発光とチーム色の見分けを同じ灯で比べる = 框 O-1）
static FAutoConsoleVariableRef CVarXGearCCColorRowRole(TEXT("xgear.CCColorRowRole"), GXGearCCColorRowRole,
	TEXT("CC: 色見本の列の機体の役割（0 = ASSAULT = 既定・前と同じ / 1 DEFENDER / 2 SUPPORT / 3 OPERATOR / 4 JAMMER〔C-4H 段 8〕）。変えると並べ直す"));
static int32 GLastColorRowRole = 0;
static float GXGearCCColorLux = -1.f;
static FAutoConsoleVariableRef CVarXGearCCColorLux(TEXT("xgear.CCColorLux"), GXGearCCColorLux,
	TEXT("CC: 色見本の灯の真下の照度 lx（-1 = 既定 = コアの灯が制圧エリアの床に落とす照度の、面積の中央値）。並べ直すと効く"));
// 灯の量のノブ（確認部屋で Ric が量を決める。既定の値は XGearCCTuning.h のまま）
static float GXGearCCCoreCd = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCoreCd(TEXT("xgear.CCCoreCd"), GXGearCCCoreCd,
	TEXT("CC 灯: コアの所有の灯の強さ cd（-1 = 既定 1000 = C-2R / C-2 は 4000）"));
static float GXGearCCBaseCd = -1.f;
static FAutoConsoleVariableRef CVarXGearCCBaseCd(TEXT("xgear.CCBaseCd"), GXGearCCBaseCd,
	TEXT("CC 灯: 拠点の灯の強さ cd（-1 = 既定 800）"));
static float GXGearCCGlowMul = 1.f;
static FAutoConsoleVariableRef CVarXGearCCGlowMul(TEXT("xgear.CCGlowMul"), GXGearCCGlowMul,
	TEXT("CC 灯: 機体の足元の灯の倍率（既定 1）"));
static float GXGearCCHeadMul = 1.f;
static FAutoConsoleVariableRef CVarXGearCCHeadMul(TEXT("xgear.CCHeadMul"), GXGearCCHeadMul,
	TEXT("CC 灯: 機体の前照灯の倍率（既定 1 = 自機 120cd）"));
static int32 GXGearCCRig = 0;
static FAutoConsoleVariableRef CVarXGearCCRig(TEXT("xgear.CCRig"), GXGearCCRig,
	TEXT("CC 計測リグ: 0 = 無し / 1 = 自転 / 2 = 停止時の舵 / 3 = 旋回半径 / 4 = 最高速 / 5 = 経路の到達時間 / 6 = 盤面の格子 / 7 = 実キーの経路 / 8 = 批評役に渡す框（C-2R）/ 9 = 全部（8 は含めない）/ 10 = 坂の周回（C-2N-B・全機）/ 11 = 新盤面の全段（1 → 5 → 10）"));
static int32 GXGearCCSlopeFrom = 0;
static FAutoConsoleVariableRef CVarXGearCCSlopeFrom(TEXT("xgear.CCSlopeFrom"), GXGearCCSlopeFrom,
	TEXT("CC 坂の周回（段 10）: 載せ始める周回の番号（周回の道が機体の数より多い盤面で、残りの周回を別のランで走る・既定 0）"));
static float GXGearCCSlopeSec = 180.f;
static FAutoConsoleVariableRef CVarXGearCCSlopeSec(TEXT("xgear.CCSlopeSec"), GXGearCCSlopeSec,
	TEXT("CC 坂の周回（xgear.CCRig 10）の長さ s（既定 180 = Ric の「bot 10 機 3 分」= 2026-11-07・人数は 4 対 4 = 8 機へ訂正 = docs/78 §5d-2）"));

// C-2R: 盤面の外の仮の形（17 が建てる・当たりなし）の群れ。ロールバックと同じランの中の A/B に使う
static int32 GXGearCCScenery = -1;
static float GXGearCCLampSpec = -1.f;
static FAutoConsoleVariableRef CVarXGearCCLampSpec(TEXT("xgear.CCLampSpec"), GXGearCCLampSpec,
	TEXT("CC 灯（C-2R 1c）: 道標の灯の SpecularScale（-1 = 表 0 / 1 = C-2 のまま）"));
static float GXGearCCSiteSpec = -1.f;
static FAutoConsoleVariableRef CVarXGearCCSiteSpec(TEXT("xgear.CCSiteSpec"), GXGearCCSiteSpec,
	TEXT("CC 灯（C-2R 1c）: サブ拠点・中継の灯の SpecularScale（-1 = 表 0 / 1 = C-2 のまま）"));
static float GXGearCCCoreSpec = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCoreSpec(TEXT("xgear.CCCoreSpec"), GXGearCCCoreSpec,
	TEXT("CC 灯（C-2R 1c）: コアの灯の SpecularScale（-1 = 表 1.0）"));
static float GXGearCCCloudFog = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCloudFog(TEXT("xgear.CCCloudFog"), GXGearCCCloudFog,
	TEXT("CC 霧の第 2 層（C-2R 3-c・雲海の帯だけ濃い）: -1 = 建てた値（雲海を出している間だけ）/ 0 = 無し / >0 = 密度"));
// ---- C-2R Round 2（1c の形・3c の蓋・3e の岩の頂）: -1 = 表（XGearCCTuning.h）----
static int32 GXGearCCZoneLine = -1;
static FAutoConsoleVariableRef CVarXGearCCZoneLine(TEXT("xgear.CCZoneLine"), GXGearCCZoneLine,
	TEXT("CC 制圧エリアの縁（C-2R 1-a）: -1 = 表 / 0 = R1 の線 / 1 = 立てた帯 / 2 = 無し（R-3 の陰性対照の枚だけ）"));
static float GXGearCCZoneLineEmis = -1.f;
static FAutoConsoleVariableRef CVarXGearCCZoneLineEmis(TEXT("xgear.CCZoneLineEmis"), GXGearCCZoneLineEmis,
	TEXT("CC 立てた帯の発光の倍率（MPC ZoneLineEmis・-1 = 表）"));
static int32 GXGearCCCoreShadow = -1;
static FAutoConsoleVariableRef CVarXGearCCCoreShadow(TEXT("xgear.CCCoreShadow"), GXGearCCCoreShadow,
	TEXT("CC コアの灯の影（C-2R 1-b）: -1 = 表 / 0 = 影なし（R1）/ 1 = 影"));
static float GXGearCCCoreSrcR = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCoreSrcR(TEXT("xgear.CCCoreSrcR"), GXGearCCCoreSrcR,
	TEXT("CC コアの灯の光源半径 cm（-1 = 表 / 60 = R1）"));
static float GXGearCCZoneAlbedo = -1.f;
static FAutoConsoleVariableRef CVarXGearCCZoneAlbedo(TEXT("xgear.CCZoneAlbedo"), GXGearCCZoneAlbedo,
	TEXT("CC 制圧エリアの板の反射率（MPC・-1 = 表 / 0.15 = R1）"));
static float GXGearCCCradleRough = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCradleRough(TEXT("xgear.CCCradleRough"), GXGearCCCradleRough,
	TEXT("CC 炉座の台（仮）の粗さ（MPC・-1 = 表 / 0.40 = R1）"));
static float GXGearCCCradleTint = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCradleTint(TEXT("xgear.CCCradleTint"), GXGearCCCradleTint,
	TEXT("CC 炉座の台（仮）の基色の倍率（MPC・-1 = 表 / 1 = R1）"));
static float GXGearCCRockTop = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRockTop(TEXT("xgear.CCRockTop"), GXGearCCRockTop,
	TEXT("CC 盤面の外の岩の頂の反射率（MPC・-1 = 表）"));
static float GXGearCCLidAlbedo = -1.f;
static FAutoConsoleVariableRef CVarXGearCCLidAlbedo(TEXT("xgear.CCLidAlbedo"), GXGearCCLidAlbedo,
	TEXT("CC 塊の蓋の反射率（MPC・-1 = 表）"));
static float GXGearCCSiteCd = -1.f;
static FAutoConsoleVariableRef CVarXGearCCSiteCd(TEXT("xgear.CCSiteCd"), GXGearCCSiteCd,
	TEXT("CC サブ拠点・中継の灯の強さ cd（-1 = 表 300 / 500 = R1）"));
static int32 GXGearCCBlockLid = -1;
static FAutoConsoleVariableRef CVarXGearCCBlockLid(TEXT("xgear.CCBlockLid"), GXGearCCBlockLid,
	TEXT("CC 塊の蓋（C-2R 3c）: -1 = 全部 / ビットの和 1 = 内の塊 / 2 = 外の帯 / 4 = 試し板 / 0 = 無し（R1）"));
static int32 GXGearCCFloorLook = -1;
static FAutoConsoleVariableRef CVarXGearCCFloorLook(TEXT("xgear.CCFloorLook"), GXGearCCFloorLook,
	TEXT("CC 床の材（C-2R）: -1 = 建てたまま（既定）/ 0 = M_CC_Floor（C-2 の艶）/ 1 = M_CC_FloorV2（C-2R）"));
static FString GXGearCCFrameABCmdA;
static FAutoConsoleVariableRef CVarXGearCCFrameABCmdA(TEXT("xgear.CCFrameABCmdA"), GXGearCCFrameABCmdA,
	TEXT("CC 框の A/B: A の状態へ切り替えるコマンド（| 区切り）。空でなければ A/B を撮る（xgear.CCFrameAB と併用可）"));
static FString GXGearCCFrameABCmdB;
static FAutoConsoleVariableRef CVarXGearCCFrameABCmdB(TEXT("xgear.CCFrameABCmdB"), GXGearCCFrameABCmdB,
	TEXT("CC 框の A/B: B の状態へ切り替えるコマンド（| 区切り）"));
static float GXGearCCFrameABSettle = 0.6f;
static FAutoConsoleVariableRef CVarXGearCCFrameABSettle(TEXT("xgear.CCFrameABSettle"), GXGearCCFrameABSettle,
	TEXT("CC 框の A/B: 状態を切り替えてから撮るまでの待ち（秒・既定 0.6 = TAA の履歴）。L-A: 太陽を動かす状態は Lumen の間接光が落ち着くまで長く（2.5 など）"));
static int32 GXGearCCFrameAB = -999;
static FAutoConsoleVariableRef CVarXGearCCFrameAB(TEXT("xgear.CCFrameAB"), GXGearCCFrameAB,
	TEXT("CC 框（段 8）の同じランの中の A/B: -999 = しない（既定）/ それ以外 = 框ごとに xgear.CCScenery をこの値 → -1（全部）→ この値 で 3 枚撮る（_A・_B・_A2）"));
static FAutoConsoleVariableRef CVarXGearCCScenery(TEXT("xgear.CCScenery"), GXGearCCScenery,
	TEXT("CC 盤面の外（C-2R）: -1 = 全部（既定）/ ビットの和 1 = 棚の上の岩・結晶・灯 / 2 = 遠景の山並み / 4 = 雲海 / 8 = 雲に足を沈める物（崖の裾・岩柱・尖岩）/ 16 = 縁にまたがる岩 / 32 = 柱の列 / 64 = 結晶 v2（R2）/ 15 = R1 の見え / 0 = 全部消す（基準線の見え）"));

// ---- C-2N-B: 盤面の光を部品ごとに切る口（確認部屋と框の A/B 用）。-1 / 空 = 建てた値（18_build_cc_kit.py が置いた値 = 起動時に読む）----
static float GXGearCCKitSun = -1.f;
static FAutoConsoleVariableRef CVarXGearCCKitSun(TEXT("xgear.CCKitSun"), GXGearCCKitSun,
	TEXT("CC 盤面の光（C-2N-B）: 太陽の強さ lux（-1 = 建てた値）"));
static FString GXGearCCKitSunRGB;
static FAutoConsoleVariableRef CVarXGearCCKitSunRGB(TEXT("xgear.CCKitSunRGB"), GXGearCCKitSunRGB,
	TEXT("CC 盤面の光（C-2N-B）: 太陽の色 r:g:b（線形 0〜1 = 設計の表と同じ数・区切りは , : / 空白・- か空 = 建てた値）"));
static float GXGearCCKitSky = -1.f;
static FAutoConsoleVariableRef CVarXGearCCKitSky(TEXT("xgear.CCKitSky"), GXGearCCKitSky,
	TEXT("CC 盤面の光（C-2N-B）: 空の光（SkyLight）の強さ（-1 = 建てた値）"));
static float GXGearCCKitFog = -1.f;
static FAutoConsoleVariableRef CVarXGearCCKitFog(TEXT("xgear.CCKitFog"), GXGearCCKitFog,
	TEXT("CC 盤面の光（C-2N-B）: 霧の密度の倍率（-1 = 建てた値 / 0 = 霧なし / 2 = 倍）"));
static int32 GXGearCCKitAtmos = -1;
static FAutoConsoleVariableRef CVarXGearCCKitAtmos(TEXT("xgear.CCKitAtmos"), GXGearCCKitAtmos,
	TEXT("CC 盤面の光（C-2N-B）: 大気のビット（-1 = 建てたまま = 大気あり・空の雲は隠す / 1 = 大気〔SkyAtmosphere〕/ 2 = 雲〔VolumetricCloud〕/ 3 = 両方〔雲を戻す〕/ 0 = 両方消す）"));
static int32 GXGearCCKitParts = -1;
static FAutoConsoleVariableRef CVarXGearCCKitParts(TEXT("xgear.CCKitParts"), GXGearCCKitParts,
	TEXT("CC 新盤面の部品（C-2N-B）: -1 = 全部（既定）/ ビットの和 1 = 結晶の群生 / 2 = 水道橋・橋脚・口の柱 / 4 = コア（炉座・結晶・RELIC・制圧の光）/ 8 = 盤面（床・道・闘技場の床・遮蔽・胸壁・拠点）。見えだけを切る（当たりは残る）。盤面の外は xgear.CCScenery・光は xgear.CCKit*"));
// 🔴 C-2N-D（ディレクター裁定 2026-11-08）: 盤面の資産（Ric 配置の 9 体）↔ 手続き生成の仮の形 を種類ごとに切り替える（戻せる）。
//   ビット = 18 が置いた物のタグ CCK_SLOTBIT_<n>（build.json の slot_kinds = tools/c2n/kit/cc_slots.py の KINDS）。当たりはどちらでも同じ（設計の箱・柱）
static int32 GXGearCCKitAsset = -1;
static FAutoConsoleVariableRef CVarXGearCCKitAsset(TEXT("xgear.CCKitAsset"), GXGearCCKitAsset,
	TEXT("C-2N-D/E/F: 盤面の資産のビット（立っている = 資産・切る = 手続き生成）= 1 口の柱 / 2 外環の門 / 4 ハローの橋脚 / 8 遮蔽 / 16 縁（崖と岩）/ 32 遺跡 / 64 柵の飾り / 128 小物 / 256 遠景の巨大構造 / 512 外環の柵 = 腰壁（見え + 壁の形の当たり・カメラを止める）/ 1024 ほかの縁の柵の見え（壁）/ 2048 外環の柵の見え（手すり）"
	     " / 4096 ハローの梁（資産 CC_BEAM）/ 8192 盤面の下の地面を取り除く（切る = 前の茶色の地面が戻る）/ 16384 盤面の下の霧の層。"
	     "既定 -1 = 建てた時の既定（tools/c2n/kit/cc_slots.py の KINDS = C-2N-G は 7+16+32+64+128+512+4096+8192+16384 = 29431 = 遮蔽だけ手続き・腰壁〔射線も止める〕・手すり切）・0 = 全部手続き生成 + 地面あり。"
	     "走れる面の当たりは変わらない（512 だけ外環の柵の当たりを腰壁の箱へ替える）"));
// 🔴 C-2N-G（Ric 2026-11-11・docs/80 §7.3 改訂「透明感と輝きが無い」）: 結晶の見せ方 = 18 が作った材を類 CRYSTAL / CORE の全部（仮の形の結晶も）へ配る
static int32 GXGearCCCrystalLook = -1;
static FAutoConsoleVariableRef CVarXGearCCCrystalLook(TEXT("xgear.CCCrystalLook"), GXGearCCCrystalLook,
	TEXT("C-2N-G: 結晶（群生 + コア）の見せ方 = -1 既定（建てた時のタグ CCK_CRYSTALLOOK_n = 1）/ 0 C-2N-C の材（前）/ 1 (a) 不透明のまま偽装（クリアコート・面ごとの粗さ・芯のパララックス・縁の屈折の見せかけ）"
	     " / 2 (b) 本物の半透明（屈折 IOR・前方シェーディング）/ 3 計測 = 奥行きの色の不透明 / 4 計測 = 奥行きの色の半透明（3 と 4 の差 = ソートの破綻の画素）。0 のときだけ xgear.CCCoreLook が効く"
	     " / 5 L-B の結晶 v2（類 CRYSTAL2・CORE2 = 面の式を解く材・docs/82 §5）。-1 のとき xgear.LB の結晶のビット（64）が入なら 5"));
static int32 GXGearCCKitVSM = -1;
static FAutoConsoleVariableRef CVarXGearCCKitVSM(TEXT("xgear.CCKitVSM"), GXGearCCKitVSM,
	TEXT("L-B ビット 2: 新盤面の VSM（r.Shadow.Virtual.Enable）= -1 既定（xgear.LB の影のビットに従う）/ 0 切 / 1 入"));
static int32 GXGearCCKitDFAO = -1;
static FAutoConsoleVariableRef CVarXGearCCKitDFAO(TEXT("xgear.CCKitDFAO"), GXGearCCKitDFAO,
	TEXT("L-B ビット 2: 新盤面の距離場の陰（r.DistanceFieldAO・類の形を距離場の照明へ入れるかは xgear.CCKitSDF）= -1 既定（xgear.LB の影のビットに従う）/ 0 切 / 1 入"));
static int32 GXGearCCCrystalSort = -1;
static FAutoConsoleVariableRef CVarXGearCCCrystalSort(TEXT("xgear.CCCrystalSort"), GXGearCCCrystalSort,
	TEXT("C-2N-G: 半透明の結晶（look 2 / 4）の三角形ソート（UE の部品の Sort Triangles = r.OIT.SortedTriangles）= -1 / 1 入れる（既定）/ 0 切る = 三角形の並びの順は固定（生成の順 = 大 → 中 → 小）"));
static int32 GXGearCCCrystalDup = 0;
static FAutoConsoleVariableRef CVarXGearCCCrystalDup(TEXT("xgear.CCCrystalDup"), GXGearCCCrystalDup,
	TEXT("C-2N-G（Ric 判定 4）: 資産にすでにある意匠と重なる手続きの飾り（PXD = 外環の門の頭の結晶 4 群・口の柱の冠 16 群）を出す = 1（前後の比較）/ 0 出さない（既定 = 外した）"));
static float GXGearCCSightEyeM = 1.5f;
static FAutoConsoleVariableRef CVarXGearCCSightEyeM(TEXT("xgear.CCSightEyeM"), GXGearCCSightEyeM,
	TEXT("C-2N-G: 射線の検算の目の高さ m（既定 1.5 = C-2N-D）。0.6 = 機体の中心の高さ（船体 0.84 × 1/2 + 浮き 0.15）= 腰壁（床 +1.2m）に遮られる射線を数える口"));
static int32 GXGearCCSightDump = 0;
static FAutoConsoleVariableRef CVarXGearCCSightDump(TEXT("xgear.CCSightDump"), GXGearCCSightDump,
	TEXT("C-2N-G: 射線の検算の結果を Saved/XGearAuto/ccsight_<mask>_<目 cm>_<CCSight>.txt へ書く（目の一覧 + 遮られた対の一覧）= 同じランの前後の差（変わった射線の数・場所）を外の道具で出す"));
static FString GXGearCCKitMoss;
static FAutoConsoleVariableRef CVarXGearCCKitMoss(TEXT("xgear.CCKitMoss"), GXGearCCKitMoss,
	TEXT("C-2N-D: 縁の岩の苔の強さ \"sat:val[:mix[:tint]]\"（, でも可・mix 0 = 苔を落とさない・tint 0 = 岩を資産の色のまま = 前）（彩度の残り・明るさの倍率・落とす量 0〜1 = 0 は資産の苔のまま。空 = 材の表の MOSS = 18 が MPC に書いた既定）= 同じランの A/B"));
static int32 GXGearCCSight = 0;
static FAutoConsoleVariableRef CVarXGearCCSight(TEXT("xgear.CCSight"), GXGearCCSight,
	TEXT("C-2N-D: 射線の検算 = 配置ファイルの要所（場所・出撃点・経路の点〔両陣営〕）の目の高さ（床 + 1.5m）どうしを Visibility の線で結ぶ（150m 以内）。"
	     "値が変わるたびに 1 回・通る / 遮られる線と遮った物の類・結果の並びの署名を印字（同じランで資産 ↔ 仮の形を比べる = 署名が同じ = 射線は同じ）"));
static float GXGearCCSlopeLook = 6.f;
static FAutoConsoleVariableRef CVarXGearCCSlopeLook(TEXT("xgear.CCSlopeLook"), GXGearCCSlopeLook,
	TEXT("CC 坂の周回（段 10）: 追従の先読み m（既定 6。9 = 盤面 A の経路のリグと同じ = 角を切ってサブ拠点の遮蔽の角を擦った）"));
static float GXGearCCKitEV = -99.f;
static FAutoConsoleVariableRef CVarXGearCCKitEV(TEXT("xgear.CCKitEV"), GXGearCCKitEV,
	TEXT("CC 盤面の光（C-2N-B）: 露出の偏り EV（盤面の境界なしの後処理の AutoExposureBias・-99 = 建てた値）"));
static float GXGearCCKitEmis = -1.f;
static FAutoConsoleVariableRef CVarXGearCCKitEmis(TEXT("xgear.CCKitEmis"), GXGearCCKitEmis,
	TEXT("CC 盤面の光（C-2N-B）: 新盤面の発光の倍率（MPC_XGearCCKit.EmisK × この値・-1 = 建てた値）"));
static float GXGearCCKitSkyLum = -1.f;
static FAutoConsoleVariableRef CVarXGearCCKitSkyLum(TEXT("xgear.CCKitSkyLum"), GXGearCCKitSkyLum,
	TEXT("CC 盤面の光（C-2N-B）: 大気の空の明るさの倍率（SkyAtmosphere の SkyLuminanceFactor × この値・-1 = 建てた値）= 露出を下げても空の明るさを保つ"));
static FString GXGearCCKitMark;
static FAutoConsoleVariableRef CVarXGearCCKitMark(TEXT("xgear.CCKitMark"), GXGearCCKitMark,
	TEXT("CC 新盤面（C-2N-B）: 類の名前（: 区切りで複数・- か空 = 戻す）の材を印の材（光を受けないマゼンタ）へ差し替える = 同じランの A/B でその類が画面に写る画素を数える"));
static int32 GXGearCCShadeDump = 0;
static FAutoConsoleVariableRef CVarXGearCCShadeDump(TEXT("xgear.CCShadeDump"), GXGearCCShadeDump,
	TEXT("C-2P: 光の公平の計器（xgear.CCShade）が中州の点を 1 点ずつ書く（0 = 書かない / 1 = 書く）= 読みごとに動く点を名指す"), ECVF_Default);
static int32 GXGearCCShade = 0;
static FAutoConsoleVariableRef CVarXGearCCShade(TEXT("xgear.CCShade"), GXGearCCShade,
	TEXT("CC 新盤面（C-2P・光の公平の計器）: 値が変わるたびに 1 回、走れる面の 2m の格子の点から太陽の向きへ線を引き、所ごと・陣営の側ごとの影の割合を印字（当たりのある物の影だけ）"));
static FString GXGearCCKitHide;
static FAutoConsoleVariableRef CVarXGearCCKitHide(TEXT("xgear.CCKitHide"), GXGearCCKitHide,
	TEXT("CC 新盤面（C-2P・費用の帰属の計器）: 類の名前（: か , 区切り・前方一致は末尾に *）の物を描かない（当たりは変えない）。- か空 = 戻す（既定）。例 CORE:CORE2 / BR_* / KERB"));
static float GXGearCCRouteLook = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRouteLook(TEXT("xgear.CCRouteLook"), GXGearCCRouteLook,
	TEXT("CC 経路の到達（段 5）: 追従の先読み m（-1 = 盤面 A 9m / 新盤面 = xgear.CCSlopeLook と同じ 6m。新盤面の側面の経路は 9m だと広場の遮蔽の角を擦って 90 秒の未達になった）"));
static int32 GXGearCCMarkState = 0;
static FAutoConsoleVariableRef CVarXGearCCMarkState(TEXT("xgear.CCMarkState"), GXGearCCMarkState,
	TEXT("CC 新盤面（C-2N-B・C-2N-C）: 制圧の光の見本の色 = 0 中立（建てたまま・コアは無色）/ 1 青が制圧 / 2 赤が制圧 / 3 争奪（光の輪 B と床の線 = 区画を青・赤の交互・コア = 青と赤が 2 秒で脈打つ）。🔴 見本だけ = 制圧の規則は C-3"));
// 🔴 C-4H 段 7（Ric 2026-11-18・docs/78 §5c.5）: サブ拠点の結晶の樹の大きさの段（18 が焼いたタグ CCK_SUBTREE_<段>）
static int32 GXGearCCSubTree = -1;
static FAutoConsoleVariableRef CVarXGearCCSubTree(TEXT("xgear.CCSubTree"), GXGearCCSubTree,
	TEXT("CC サブ拠点の結晶の樹（C-4H 段 7）: −1 = 既定の段（XGearCC::SubTreeTierDefault = CC の推し・Ric が部屋で選ぶ）/ 0 = 出さない（前 = レリックの中州・xgear.CCRelic 1 と組で前の見え）/ 1・2・3 = 大きさの段"));
static int32 SubTreeEff() { return (GXGearCCSubTree >= 0) ? GXGearCCSubTree : XGearCC::SubTreeTierDefault; }
// 🔴 C-4H 段 7: 中州の状態の色の試しの口（制圧の規則は C-3）= 外環から状態が読めるかを測る・確認部屋の見本
static int32 GXGearCCIsleState = 0;
static FAutoConsoleVariableRef CVarXGearCCIsleState(TEXT("xgear.CCIsleState"), GXGearCCIsleState,
	TEXT("CC 中州の状態の色の見本（C-4H 段 7・規則は C-3）: 0 建てたまま（中立）/ 1 両方青 / 2 両方赤 / 3 各中州をその側の色（SW = 青・NW = 赤）。類 ISL_*_MARK*・ISL_*_ZONE* の材を状態の材へ"));
// 🔴 C-4H 段 7（D-5）: 状態の色の見本を樹の体へも配るか（1 = 配る = 推し / 0 = 襟と床の線だけ）
static int32 GXGearCCIsleBody = 1;
static FAutoConsoleVariableRef CVarXGearCCIsleBody(TEXT("xgear.CCIsleBody"), GXGearCCIsleBody,
	TEXT("CC 中州の状態の色の見本（xgear.CCIsleState）を結晶の樹の体へも配るか（C-4H 段 7・D-5）: 1 = 配る（推し・コアと同じ口 = 材の State）/ 0 = 襟と床の線だけ"));
// 🔴 C-4H 段 8（Ric 2026-11-19 AC ② = A）: カメラだけを止める見えない柱（樹を出している間だけ）
static int32 GXGearCCCamPillar = 1;
static FAutoConsoleVariableRef CVarXGearCCCamPillar(TEXT("xgear.CCCamPillar"), GXGearCCCamPillar,
	TEXT("CC サブ拠点の樹の根元の束へ追いカメラが入らないための見えない柱（C-4H 段 8・Ric 2026-11-19）: 1 = 置く（既定・樹を出している間だけ・Camera のチャンネルだけ止める = 機体と弾は素通り）/ 0 = 置かない（前）"));
static int32 GXGearCCKitSDF = -1;
static FAutoConsoleVariableRef CVarXGearCCKitSDF(TEXT("xgear.CCKitSDF"), GXGearCCKitSDF,
	TEXT("CC 新盤面（C-2N-B）: 形を距離場の照明に入れるか（-1 = 建てたまま / 0 = 外す / 1 = 入れる）= 類ごとにまとめた大きな形は距離場が粗く、柱の頭に黒い帯・床板の下に黒いしみが出た"));
static int32 GXGearCCKitGeom = 0;
static FAutoConsoleVariableRef CVarXGearCCKitGeom(TEXT("xgear.CCKitGeom"), GXGearCCKitGeom,
	TEXT("L-A §3（書き出しの作法）: 1 = 新盤面の類ごとの単色（無灯火・[LA-GEOM] に類 → 色を印字）/ 2 = 世界の法線の色 / 0 = 元の材。"
	     "tools/look/la_export.py が 1 の色の境目と 2 の法線の折れ目から稜線を取る（隠れ線は描画が消す）"));
static float GXGearCCCoreScale = 1.f;
static FAutoConsoleVariableRef CVarXGearCCCoreScale(TEXT("xgear.CCCoreScale"), GXGearCCCoreScale,
	TEXT("L-A §0（測る口）: コアの山・台・光の輪 B（CORE / CRADLE / MARK / MARK2）を盤面の中心・闘技場の床の高さを軸に一様に縮める（1 = 建てたまま）。"
	     "外環から状態が読める一番小さいコアを同じランで探すためだけの口 = 採った縮尺は設計の R_FOOT へ写して建て直す"));
static int32 GXGearCCCoreLook = -1;
static FAutoConsoleVariableRef CVarXGearCCCoreLook(TEXT("xgear.CCCoreLook"), GXGearCCCoreLook,
	TEXT("CC 新盤面（C-2N-C）: コアの透明の見せ方 = -1 既定（L-A のコアのビット 256 が入っていれば L-A の選んだ見せ方 / 切れば 0）/ 0 不透明 + 縁の光 + 内側の光（案 b）/ 1 本物の半透明（案 a′）。どちらも状態の色 = xgear.CCMarkState"));
static float GXGearCCCorePulse = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCorePulse(TEXT("xgear.CCCorePulse"), GXGearCCCorePulse,
	TEXT("CC 新盤面（C-2N-C）: 争奪（xgear.CCMarkState 3）のコアの脈打ちを測るための口 = -1 脈打つ（既定）/ 0 青の端で止める / 1 赤の端で止める"));
static FString GXGearCCFrameExtra;
static FAutoConsoleVariableRef CVarXGearCCFrameExtra(TEXT("xgear.CCFrameExtra"), GXGearCCFrameExtra,
	TEXT("C-2N-D: 框を足す（確認・書き出し用・🔴 配置ファイルは変えない = バイト一致のまま）= \"名前/種別/x/y/z/向き°/俯角°/水平画角°\" を ~ でつなぐ（, は起動の引数の区切り）。"
	     "框のリグ（段 8）の始めに 1 回だけ足す。種別 aerial = 置いたカメラ"));
static FString GXGearCCFrameOnly;
static FAutoConsoleVariableRef CVarXGearCCFrameOnly(TEXT("xgear.CCFrameOnly"), GXGearCCFrameOnly,
	TEXT("CC 框（段 8）: 撮る框の名前（, : / 空白 区切り・空 = 全部）"));

bool AXGearCCGameMode::IdleFwdOn() { return GXGearCCIdleFwd != 0; }

AXGearCCGameMode* AXGearCCGameMode::Get(const UWorld* W)
{
	return W ? Cast<AXGearCCGameMode>(W->GetAuthGameMode()) : nullptr;
}

AXGearCCGameMode::AXGearCCGameMode()
{
	DefaultPawnClass = AXGearCCPawn::StaticClass();
	HUDClass = AXGearCCHUD::StaticClass();
	GameStateClass = AXGearCCGameState::StaticClass();               // 🔴 完成フェーズ 段 1（docs/86 §2）
	PlayerStateClass = AXGearCCPlayerState::StaticClass();
	PlayerControllerClass = AXGearCCPlayerController::StaticClass();
}

// ════ 真実源 ════
int32 AXGearCCGameMode::BlueCandIdx() const
{
	return FMath::Clamp(GXGearCCBlue < 0 ? BlueDefault : GXGearCCBlue, 0, BlueCandCount() - 1);
}

FLinearColor AXGearCCGameMode::TeamColor(int32 Team) const
{
	// 相対色: 自分のチーム = 青の候補 / 相手 = 赤（REPORT_C1 §3.7・Ric 裁定 5）
	return (Team == PlayerTeam) ? BlueCands[BlueCandIdx()].C : Red;
}

FLinearColor AXGearCCGameMode::CoreColor() const
{
	// C-2: 下見の cvar だけ。C-3 で CoreState から決める
	return (GXGearCCCoreOwner == 0 || GXGearCCCoreOwner == 1) ? TeamColor(GXGearCCCoreOwner) : Neutral;
}

float AXGearCCGameMode::CoreCd() const { return (GXGearCCCoreCd > 0.f) ? GXGearCCCoreCd : CoreLightLm; }
float AXGearCCGameMode::BaseCd() const { return (GXGearCCBaseCd > 0.f) ? GXGearCCBaseCd : BaseLightLm; }
float AXGearCCGameMode::LampSpec() const { return (GXGearCCLampSpec >= 0.f) ? GXGearCCLampSpec : LampSpecK; }
float AXGearCCGameMode::SiteSpec() const { return (GXGearCCSiteSpec >= 0.f) ? GXGearCCSiteSpec : SiteSpecK; }
float AXGearCCGameMode::CoreSpec() const { return (GXGearCCCoreSpec >= 0.f) ? GXGearCCCoreSpec : CoreSpecK; }
float AXGearCCGameMode::GlowMul() const { return FMath::Max(GXGearCCGlowMul, 0.f); }
float AXGearCCGameMode::HeadMul() const { return FMath::Max(GXGearCCHeadMul, 0.f); }

float AXGearCCGameMode::MobilityEff(int32 RoleIdx) const
{
	const float K = (GXGearCCMobK >= 0.f) ? GXGearCCMobK : MobCompress;
	return 1.f + K * (Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Mob - 1.f);
}
// ════ 🔴 C-4H（Ric 2026-11-16・docs/78 §5d・設計 = docs/84）: 挙動の組・エイムの組 ════
//   組 0 = C-4H の前（同じビルドの中の「前」= 陰性対照）。既定 = XGearCCTuning の HandDefault / AimDefault（CC の推し）。
static int32 GXGearCCRide = -1;
static FAutoConsoleVariableRef CVarXGearCCRide(TEXT("xgear.CCRide"), GXGearCCRide,
	TEXT("CC C-4H: 乗り比べの組（挙動 + エイム）。-1 = 既定（推し = 2）/ 0 = C-4H の前 / 1 おだやか / 2 機敏 / 3 鋭い。確認部屋のキー 7"));
static int32 GXGearCCHand = -1;
static FAutoConsoleVariableRef CVarXGearCCHand(TEXT("xgear.CCHand"), GXGearCCHand,
	TEXT("CC C-4H: 挙動の組だけを選ぶ（-1 = xgear.CCRide に従う / 0〜3）。確認部屋のキー 8"));
static int32 GXGearCCAim = -1;
static FAutoConsoleVariableRef CVarXGearCCAim(TEXT("xgear.CCAim"), GXGearCCAim,
	TEXT("CC C-4H: エイムの組だけを選ぶ（-1 = xgear.CCRide に従う / 0 無し / 1 船首基準 / 2 保持 / 3 照準へ舵）。確認部屋のキー 9"));
static int32 GXGearCCAimSensStep = -1;
static FAutoConsoleVariableRef CVarXGearCCAimSensStep(TEXT("xgear.CCAimSensStep"), GXGearCCAimSensStep,
	TEXT("CC C-4H: エイムの感度の段（-1 = 既定 2 = ×1.0 / 0〜4 = ×0.6・0.8・1.0・1.25・1.6）。確認部屋のキー 0"));
static float GXGearCCAimSens = -1.f;
static FAutoConsoleVariableRef CVarXGearCCAimSens(TEXT("xgear.CCAimSens"), GXGearCCAimSens,
	TEXT("CC C-4H: エイムの感度を直に °/カウント で（-1 = 組の値 × 感度の段）"));
static float GXGearCCFreeLookSens = -1.f;   // 🔴 C-4H 段 3（Ric 2026-11-17）: 自由アングルの感度も設定で変えられる（照準の xgear.CCAimSens と対）
static FAutoConsoleVariableRef CVarXGearCCFreeLookSens(TEXT("xgear.CCFreeLookSens"), GXGearCCFreeLookSens,
	TEXT("CC C-4H 段 3: 自由アングル（Shift）の感度を直に °/カウント で（-1 = PlayerDefaults::FreeLookSensDeg 0.096 × 感度の段 / xgear.CCFreeLookNums 1 のときは照準と同じ数が勝つ）"));
static float GXGearCCAimTau = -1.f;
static FAutoConsoleVariableRef CVarXGearCCAimTau(TEXT("xgear.CCAimTau"), GXGearCCAimTau,
	TEXT("CC C-4H: 照準の追従の時定数 s（-1 = 組の値 / 0 = 遅れなし）"));
static int32 GXGearCCBoostInf = 0;
static FAutoConsoleVariableRef CVarXGearCCBoostInf(TEXT("xgear.CCBoostInf"), GXGearCCBoostInf,
	TEXT("CC C-4H 計測: 1 = ブーストの計器を減らさない（旋回半径・最高速のリグが自分で入れる）。既定 0"));
static int32 GXGearCCRigBoost = 0;
static FAutoConsoleVariableRef CVarXGearCCRigBoost(TEXT("xgear.CCRigBoost"), GXGearCCRigBoost,
	TEXT("CC C-4H 計測: 1 = 経路・周回・縁のリグの機体がブーストを使う（方針 = 向きのずれ 8° 以内・この先 2 秒ぶんの道がまっすぐ）。既定 0"));
bool AXGearCCGameMode::RigBoostOn() { return GXGearCCRigBoost != 0; }
// ---- 🔴 C-4H 段 2（Ric 2026-11-17・docs/78 §5d）: Shift = 自由アングル（進行方向を固定 + 全方向エイム）----
static int32 GXGearCCAimShot = 0;
static FAutoConsoleVariableRef CVarXGearCCAimShot(TEXT("xgear.CCAimShot"), GXGearCCAimShot,
	TEXT("CC C-4H 段 2: エイムのリグで HUD 入りの枚を 2 枚撮る（自由アングルで振り向いた所・離した直後の戻りの途中）。確認用 = 既定 0"));
static int32 GXGearCCFreeLookToggle = -1;
static FAutoConsoleVariableRef CVarXGearCCFreeLookToggle(TEXT("xgear.CCFreeLookToggle"), GXGearCCFreeLookToggle,
	TEXT("CC C-4H 段 2: Shift の自由アングルの方式（-1 = 既定 0 / 0 = 押している間 / 1 = 切り替え = 押すたびに入れ替わる）。確認部屋のキー T"));
static int32 GXGearCCFreeLookReturn = -1;
static FAutoConsoleVariableRef CVarXGearCCFreeLookReturn(TEXT("xgear.CCFreeLookReturn"), GXGearCCFreeLookReturn,
	TEXT("CC C-4H 段 2: 自由アングルを離したとき（-1 = 既定 1 / 0 = すぐ船首へ / 1 = なめらかに船首へ / 2 = 船体がその向きへ向き直る = 照準へ舵）。確認部屋のキー Y"));
static int32 GXGearCCFreeLookNums = -1;
static FAutoConsoleVariableRef CVarXGearCCFreeLookNums(TEXT("xgear.CCFreeLookNums"), GXGearCCFreeLookNums,
	TEXT("CC C-4H 段 2: 自由アングルの数（-1 = 既定 0 / 0 = 保持の組の数そのまま = 感度 0.060・追従 0.04 s / 1 = 今のエイムの組と同じ数）。確認部屋のキー U"));
static float GXGearCCFreeLookYaw = -1.f;
static FAutoConsoleVariableRef CVarXGearCCFreeLookYaw(TEXT("xgear.CCFreeLookYaw"), GXGearCCFreeLookYaw,
	TEXT("CC C-4H 段 2: 自由アングルの左右の範囲（船首から）°（-1 = 既定 180 = 全方向 / 150 = 保持の組そのまま）"));
static float GXGearCCFreeLookTau = -1.f;
static FAutoConsoleVariableRef CVarXGearCCFreeLookTau(TEXT("xgear.CCFreeLookTau"), GXGearCCFreeLookTau,
	TEXT("CC C-4H 段 2: なめらかに戻る時定数 s（-1 = 既定 0.12）"));
int32 AXGearCCGameMode::FreeLookToggle() const { return (GXGearCCFreeLookToggle >= 0) ? FMath::Clamp(GXGearCCFreeLookToggle, 0, 1) : FreeLookToggleDefault; }
int32 AXGearCCGameMode::FreeLookReturn() const { return (GXGearCCFreeLookReturn >= 0) ? FMath::Clamp(GXGearCCFreeLookReturn, 0, 2) : FreeLookReturnDefault; }
int32 AXGearCCGameMode::FreeLookNums() const { return (GXGearCCFreeLookNums >= 0) ? FMath::Clamp(GXGearCCFreeLookNums, 0, 1) : FreeLookNumsDefault; }
float AXGearCCGameMode::FreeLookYawLimit() const { return (GXGearCCFreeLookYaw > 0.f) ? FMath::Clamp(GXGearCCFreeLookYaw, 1.f, 180.f) : FreeLookYawLimitDeg; }
float AXGearCCGameMode::FreeLookReturnTau() const { return (GXGearCCFreeLookTau >= 0.f) ? GXGearCCFreeLookTau : XGearCC::FreeLookReturnTauSec; }
const FAimSet& AXGearCCGameMode::FreeLookSet() const { return (FreeLookNums() == 1) ? Aim() : AimSets[FMath::Clamp(FreeLookAimSet, 0, AimSetCount() - 1)]; }
float AXGearCCGameMode::FreeLookSens() const { return (FreeLookNums() == 1) ? AimSensDeg() : (GXGearCCFreeLookSens > 0.f ? GXGearCCFreeLookSens : PlayerDefaults::FreeLookSensDeg * AimSensSteps[AimSensStep()]); }   // 🔴 段 3: 自由アングルの感度 = プレイヤーの設定
float AXGearCCGameMode::FreeLookTau() const { return (FreeLookNums() == 1) ? AimTauSec() : FreeLookSet().FollowTau; }
const TCHAR* AXGearCCGameMode::FreeLookReturnName(int32 R) { return (R == 0) ? TEXT("すぐ") : ((R == 2) ? TEXT("船体がその向きへ向き直る") : TEXT("なめらか")); }
static float GXGearCCRigLookK = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRigLookK(TEXT("xgear.CCRigLookK"), GXGearCCRigLookK,
	TEXT("CC C-4H 計測: リグの先読みの倍率（-1 = 既定: 新盤面 = 速さ ÷ 11・上限 2.2 / 盤面 A と挙動の組 0 = 1）"));

int32 AXGearCCGameMode::HandIdx() const
{
	const int32 V = (GXGearCCHand >= 0) ? GXGearCCHand : ((GXGearCCRide >= 0) ? GXGearCCRide : HandDefault);
	return FMath::Clamp(V, 0, HandSetCount() - 1);
}
int32 AXGearCCGameMode::AimIdx() const
{
	const int32 V = (GXGearCCAim >= 0) ? GXGearCCAim : ((GXGearCCRide >= 0) ? GXGearCCRide : AimDefault);
	return FMath::Clamp(V, 0, AimSetCount() - 1);
}
const FHandSet& AXGearCCGameMode::Hand() const { return HandSets[HandIdx()]; }
const FAimSet& AXGearCCGameMode::Aim() const { return AimSets[AimIdx()]; }
int32 AXGearCCGameMode::AimSensStep() const
{
	return FMath::Clamp(GXGearCCAimSensStep < 0 ? AimSensStepDefault : GXGearCCAimSensStep, 0, int32(UE_ARRAY_COUNT(AimSensSteps)) - 1);
}
float AXGearCCGameMode::AimSensDeg() const
{
	return (GXGearCCAimSens > 0.f) ? GXGearCCAimSens : Aim().SensDeg * AimSensSteps[AimSensStep()];
}
float AXGearCCGameMode::AimTauSec() const { return (GXGearCCAimTau >= 0.f) ? GXGearCCAimTau : Aim().FollowTau; }

float AXGearCCGameMode::RoleVMax(int32 RoleIdx) const { return (GXGearCCVMax > 0.f ? GXGearCCVMax : Hand().VMax100) * MobilityEff(RoleIdx); }
float AXGearCCGameMode::RoleAcc(int32 RoleIdx) const { return (GXGearCCAcc > 0.f ? GXGearCCAcc : Hand().Acc100) * MobilityEff(RoleIdx); }
float AXGearCCGameMode::RoleOmega0(int32 RoleIdx) const
{
	const float RoleK = (HandIdx() == 0) ? 1.f : HandRoles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].OmegaK;
	return (GXGearCCOmega0 > 0.f ? GXGearCCOmega0 : Hand().Omega0Deg100) * MobilityEff(RoleIdx) * RoleK;
}

void AXGearCCGameMode::FillMove(int32 RoleIdx, UXGearCCMovement* M) const
{
	if (!M) { return; }
	const int32 R = FMath::Clamp(RoleIdx, 0, RoleCount() - 1);
	const FHandSet& H = Hand();
	const bool bLeg = (HandIdx() == 0);
	M->bLegacy = bLeg;
	M->VMaxMps = RoleVMax(R);
	M->AccMps2 = RoleAcc(R);
	M->Omega0Deg = RoleOmega0(R);
	M->BrakeAccMps2 = H.BrakeAcc;
	M->CoastAccMps2 = H.CoastAcc;
	M->OverBleedMps2 = H.OverBleed;
	M->RevRatioK = H.RevRatio;
	M->RudderVRefMps = H.RudderVRef;
	M->StopK = H.StopK;
	M->RudderKVK = H.RudderKV;
	M->RudderLagS = H.RudderLagSec;
	M->GripK = H.GripPerSec;
	M->BrakeTurnK = H.BrakeTurnK;
	M->BoostVMaxMps = M->VMaxMps * H.BoostVK;
	M->BoostAccK = H.BoostAccK;
	M->BoostTurnK = H.BoostTurnK;
	M->BoostSec = bLeg ? 0.f : H.BoostSec * HandRoles[R].BoostSecK;
	M->BoostRegenSec = bLeg ? 1.f : H.BoostRegenSec * HandRoles[R].BoostRegenK;
	M->BoostRegenDelay = H.BoostRegenDelay;
	M->BoostMinStart = H.BoostMinStart;
	M->bBoostInfinite = (GXGearCCBoostInf != 0);
}

void AXGearCCGameMode::LogHandTable(const TCHAR* Why)
{
	if (!ScratchMove) { ScratchMove = NewObject<UXGearCCMovement>(this); }
	const FHandSet& H = Hand();
	UE_LOG(LogTemp, Warning, TEXT("[CC-HAND] %s ｜ 挙動の組 %d「%s」・エイムの組 %d「%s」（xgear.CCRide %d / CCHand %d / CCAim %d）｜ 加速 %.1f・ブレーキ %.1f・惰行 %.1f・戻り %.1f m/s² ｜ アイドリング前進 × %.2f ｜ 舵の遅れ %.2fs・グリップ %.1f /s・止まったままの利き × %.2f・ブレーキ旋回 × %.2f"),
	       Why, HandIdx(), H.Name, AimIdx(), Aim().Name, GXGearCCRide, GXGearCCHand, GXGearCCAim,
	       H.Acc100, H.BrakeAcc, H.CoastAcc, H.OverBleed, H.IdleFwdK, H.RudderLagSec, H.GripPerSec, H.StopK, H.BrakeTurnK);
	for (int32 R = 0; R < RoleCount(); ++R)
	{
		FillMove(R, ScratchMove);
		const UXGearCCMovement* M = ScratchMove;
		const float VI = H.IdleFwdK * M->VMaxMps, VC = M->VMaxMps, VB = M->BoostVMaxMps;
		auto Rad = [&](float V) { return M->DesignTurnRadiusM(V, FMath::Max(V, M->VMaxMps)); };   // 横すべり込み（軌跡の半径）
		UE_LOG(LogTemp, Warning, TEXT("[CC-HAND] 役割 %s ｜ 最高速 %.2f（ブースト %.2f）m/s・加速 %.2f m/s² ｜ 舵いっぱいの舵の利き: 停止 %.1f / アイドリング前進 %.1f / 最高速 %.1f / ブースト %.1f °/s ｜ 旋回半径（式・横すべり込み）: アイドリング前進（%.2f m/s）%.2f / 最高速 %.2f / ブースト %.2f m ｜ ブースト %.2f 秒・回復 %.2f 秒（待ち %.1f 秒）"),
		       Roles[R].Key, VC, M->HasBoost() ? VB : VC, M->AccMps2, M->DesignYawRateDeg(0.f), M->DesignYawRateDeg(VI), M->DesignYawRateDeg(VC),
		       M->HasBoost() ? M->DesignYawRateDeg(VB) : M->DesignYawRateDeg(VC), VI, Rad(VI), Rad(VC), M->HasBoost() ? Rad(VB) : Rad(VC),
		       M->BoostSec, M->HasBoost() ? M->BoostRegenSec : 0.f, M->BoostRegenDelay);
	}
	const FAimSet& A = Aim();
	UE_LOG(LogTemp, Warning, TEXT("[CC-HAND] エイム「%s」Mode %d ｜ 感度 %.4f °/カウント（組 %.3f × 段 %d = ×%.2f）・上下 × %.2f ｜ 追従 %.3f s ｜ 左右の限り ±%.0f°・上 %+.0f°・下 −%.0f° ｜ 付き直す角 %.1f°・止まる秒 %.1f ｜ 舵いっぱいの角 %.0f°"),
	       A.Name, A.Mode, AimSensDeg(), A.SensDeg, AimSensStep(), AimSensSteps[AimSensStep()], A.PitchK, AimTauSec(), A.YawLimitDeg, A.PitchUpDeg, A.PitchDownDeg,
	       A.RelockDeg, A.RelockIdleSec, A.SteerDeg);
	UE_LOG(LogTemp, Warning, TEXT("[CC-HAND] 自由アングル（Shift）: %s ｜ 離したとき %s（時定数 %.2f s）｜ 数 = %s（感度 %.4f °/カウント・追従 %.3f s・上下 × %.2f）｜ 左右 ±%.0f° ｜ 入力 = ブースト Space・ブレーキ B"),
	       FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"), FreeLookReturnName(FreeLookReturn()), FreeLookReturnTau(),
	       FreeLookNums() == 1 ? TEXT("今のエイムの組と同じ") : TEXT("保持の組（エイム 2）"), FreeLookSens(), FreeLookTau(), FreeLookSet().PitchK, FreeLookYawLimit());
}

static FString CCDataDir() { return FPaths::ProjectContentDir() / TEXT("XGear/Data"); }

static FString CCMapShort(const UWorld* W)
{
	FString M = W->GetMapName();
	M.RemoveFromStart(W->StreamingLevelsPrefix);
	return M;
}

void AXGearCCGameMode::EnsureLayout()
{
	if (bLayoutLoaded)
	{
		return;
	}
	bLayoutLoaded = true;
	const FString MapShort = CCMapShort(GetWorld());
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *(CCDataDir() / TEXT("cc_*.txt")), true, false);
	for (const FString& F : Files)
	{
		TArray<FString> Lines;
		if (!FFileHelper::LoadFileToStringArray(Lines, *(CCDataDir() / F)))
		{
			continue;
		}
		// param level がいまのマップと合う配置ファイルだけを読む（名前をコードに書かない）
		bool bMine = false;
		for (const FString& L : Lines)
		{
			if (L.StartsWith(TEXT("param")) && L.Contains(TEXT("| level |")))
			{
				TArray<FString> P;
				L.ParseIntoArray(P, TEXT("|"), false);
				bMine = P.Num() > 2 && FPaths::GetBaseFilename(P[2].TrimStartAndEnd()) == MapShort;
			}
		}
		if (!bMine)
		{
			continue;
		}
		LayoutFile = F;
		XGearCCExt::Reset();   // 🔴 C-2P: 増築の行（bridge・drop・relic・ph）は XGearCCExt が読む
		for (const FString& Raw : Lines)
		{
			const FString L = Raw.TrimStartAndEnd();
			if (L.IsEmpty() || L.StartsWith(TEXT("#")))
			{
				continue;
			}
			TArray<FString> P;
			L.ParseIntoArray(P, TEXT("|"), false);
			for (FString& Q : P) { Q = Q.TrimStartAndEnd(); }
			const FString& K = P[0];
			auto Num = [&P](int32 i) { return P.IsValidIndex(i) ? FCString::Atof(*P[i]) : 0.f; };
			auto Grow = [this](float X, float Y, float Pad, bool bMirror)
			{
				for (const float Sx : { 1.f, -1.f })
				{
					if (Sx < 0.f && !bMirror) { continue; }
					WalkMin.X = FMath::Min(WalkMin.X, Sx * X - Pad); WalkMax.X = FMath::Max(WalkMax.X, Sx * X + Pad);
					WalkMin.Y = FMath::Min(WalkMin.Y, Y - Pad);      WalkMax.Y = FMath::Max(WalkMax.Y, Y + Pad);
				}
			};
			if (K == TEXT("param") && P.Num() > 2)
			{
				Params.Add(P[1], P[2]);
			}
			else if (K == TEXT("walk_rect") && P.Num() > 6)
			{
				Grow(Num(2), Num(3), 0.f, P[6] == TEXT("1"));
				Grow(Num(4), Num(5), 0.f, P[6] == TEXT("1"));
			}
			else if (K == TEXT("walk_disc") && P.Num() > 5)
			{
				Grow(Num(2), Num(3), Num(4), P[5] == TEXT("1"));
			}
			else if (K == TEXT("walk_line") && P.Num() > 7)
			{
				Grow(Num(2), Num(3), Num(6) * 0.5f, P[7] == TEXT("1"));
				Grow(Num(4), Num(5), Num(6) * 0.5f, P[7] == TEXT("1"));
			}
			else if (K == TEXT("site") && P.Num() > 5)
			{
				FXGearCCSite S;
				S.Name = P[1]; S.Kind = P[2]; S.P = FVector2D(Num(3), Num(4));
				S.Team = (P[5] == TEXT("A")) ? 0 : (P[5] == TEXT("B") ? 1 : -1);
				Sites.Add(S);
			}
			else if (K == TEXT("spawn") && P.Num() > 4)
			{
				FXGearCCSpawn S;
				S.Team = (P[1] == TEXT("B")) ? 1 : 0; S.P = FVector2D(Num(2), Num(3)); S.YawDeg = Num(4);
				Spawns.Add(S);
			}
			else if (K == TEXT("route") && P.Num() > 2)
			{
				FXGearCCRoute A, B;
				A.Name = B.Name = P[1]; A.Team = 0; B.Team = 1;
				TArray<FString> Pts;
				P[2].ParseIntoArray(Pts, TEXT(";"), true);
				for (const FString& Pt : Pts)
				{
					FString Xs, Ys;
					if (Pt.TrimStartAndEnd().Split(TEXT(","), &Xs, &Ys))
					{
						const FVector2D V(FCString::Atof(*Xs), FCString::Atof(*Ys));
						A.Pts.Add(V);
						// B は鏡映。🔴 C-2N-B: 軸は param team_mirror（盤面 A = x → −x / 新盤面 = y → −y）
						const FString* TM = Params.Find(TEXT("team_mirror"));
						B.Pts.Add((TM && *TM == TEXT("y")) ? FVector2D(V.X, -V.Y) : FVector2D(-V.X, V.Y));
					}
				}
				Routes.Add(A);
				Routes.Add(B);
			}
			else if (K == TEXT("loop") && P.Num() > 2)
			{
				// C-2N-B: 周回の道（閉じた折れ線・書いた物のまま）
				FXGearCCRoute Lp;
				Lp.Name = P[1];
				TArray<FString> Pts;
				P[2].ParseIntoArray(Pts, TEXT(";"), true);
				for (const FString& Pt : Pts)
				{
					FString Xs, Ys;
					if (Pt.TrimStartAndEnd().Split(TEXT(","), &Xs, &Ys))
					{
						const FVector2D V(FCString::Atof(*Xs), FCString::Atof(*Ys));
						if (Lp.Pts.Num() > 0 && FVector2D::Distance(Lp.Pts.Last(), V) < 0.05f) { continue; }   // 同じ点が続く = 落とす（長さ 0 の区間を作らない）
						Lp.Pts.Add(V);
					}
				}
				if (Lp.Pts.Num() > 1 && FVector2D::Distance(Lp.Pts.Last(), Lp.Pts[0]) < 0.05f) { Lp.Pts.Pop(); }   // 閉じた折れ線の終点 = 始点
				if (Lp.Pts.Num() >= 3) { Loops.Add(Lp); }
			}
			else if (K == TEXT("frame") && P.Num() > 8)
			{
				FXGearCCFrame Fr;
				Fr.Name = P[1]; Fr.Kind = P[2]; Fr.P = FVector2D(Num(3), Num(4));
				Fr.ZM = Num(5); Fr.YawDeg = Num(6); Fr.PitchDeg = Num(7); Fr.Fov = Num(8);
				Fr.OrthoM = (P.Num() > 9) ? Num(9) : 0.f;   // C-2N-B: 設計の描画が平行投影の框（top）
				Frames.Add(Fr);
			}
			else
			{
				XGearCCExt::ParseRow(P);   // 🔴 C-2P: 知らない行は増築の読み手へ（知らなければ読み飛ばす = 前と同じ）
			}
		}
		break;
	}
	auto PF = [this](const TCHAR* Key, float Def) { const FString* V = Params.Find(Key); return V ? FCString::Atof(**V) : Def; };
	// 🔴 C-2N-B: 設計の道具で建てた盤面は walk_* 行を持たない = 範囲は param bounds（x0,y0,x1,y1）から
	if (const FString* Bd = Params.Find(TEXT("bounds")))
	{
		TArray<FString> Q;
		Bd->ParseIntoArray(Q, TEXT(","), true);
		if (Q.Num() == 4)
		{
			WalkMin = FVector2D(FCString::Atof(*Q[0]), FCString::Atof(*Q[1]));
			WalkMax = FVector2D(FCString::Atof(*Q[2]), FCString::Atof(*Q[3]));
		}
	}
	bMirrorY = (Params.FindRef(TEXT("team_mirror")) == TEXT("y"));
	FallZM = PF(TEXT("fall_z"), -3.f);
	ZoneRM = PF(TEXT("zone_r"), 20.f);
	bRouteArriveEnd = (Params.FindRef(TEXT("route_arrive")) == TEXT("end"));   // 🔴 C-2P: 経路の到達 = 終点から 3m の内（増築の経路はコアで終わらない物がある）
	SpireRM = PF(TEXT("spire_r"), 5.f);
	PlazaRM = PF(TEXT("plaza_r"), 44.f);
	if (LayoutFile.IsEmpty())
	{
		UE_LOG(LogTemp, Error, TEXT("[CC] 🔴 盤面の配置ファイルが無い: %s の cc_*.txt に param level = %s の行を持つものが無い（ready --field cc で写す）"),
		       *CCDataDir(), *MapShort);
	}
}

bool AXGearCCGameMode::GearYawFix(const FString& Key, float& OutYawFixDeg)
{
	if (!bGearInfoLoaded)
	{
		bGearInfoLoaded = true;
		TArray<FString> Lines;
		// content（17_build_cc_basin.py）が UE の中でメッシュを測って書く: 鍵 | 機首を +X へ向ける回転° | …
		if (FFileHelper::LoadFileToStringArray(Lines, *(CCDataDir() / TEXT("cc_gears.gen.txt"))))
		{
			for (const FString& Raw : Lines)
			{
				const FString L = Raw.TrimStartAndEnd();
				if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
				TArray<FString> P;
				L.ParseIntoArray(P, TEXT("|"), false);
				if (P.Num() >= 2)
				{
					GearYawFixMap.Add(P[0].TrimStartAndEnd(), FCString::Atof(*P[1].TrimStartAndEnd()));
					GearKeysHave.Add(P[0].TrimStartAndEnd());
				}
			}
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("[CC] 🔴 機体の実測ファイルが無い: %s（ready --field cc の content が書く）"),
			       *(CCDataDir() / TEXT("cc_gears.gen.txt")));
		}
	}
	if (const float* V = GearYawFixMap.Find(Key))
	{
		OutYawFixDeg = *V;
		return true;
	}
	return false;
}

FString AXGearCCGameMode::GearKeyForRole(int32 RoleIdx, bool* bOutSubstitute)
{
	float Dummy = 0.f;
	GearYawFix(TEXT(""), Dummy);   // 読み込みだけ
	const FString Want = FString::Printf(TEXT("CC_%s_01"), Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Key);
	if (bOutSubstitute) { *bOutSubstitute = false; }
	if (GearKeysHave.Contains(Want))
	{
		return Want;
	}
	if (bOutSubstitute) { *bOutSubstitute = true; }
	const FString Fallback = FString::Printf(TEXT("CC_%s_01"), Roles[0].Key);
	return GearKeysHave.Contains(Fallback) ? Fallback : FString();
}

AXGearCCPawn* AXGearCCGameMode::PlayerPawn() const
{
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	return PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;
}

void AXGearCCGameMode::BeginPlay()
{
	Super::BeginPlay();
	EnsureLayout();
	SpawnSiteLights();
}

void AXGearCCGameMode::SpawnSiteLights()
{
	// 🔴 C-2N-B: 新盤面は点光を使わない（REPORT_C2N §7.9 = 拠点の色は床と尖塔の発光）= param site_lights 0
	if (Params.FindRef(TEXT("site_lights")) == TEXT("0"))
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC] 拠点・コア・サブ拠点の点光を置かない（param site_lights 0 = 点光なしの盤面）"));
		return;
	}
	auto Add = [this](const FVector2D& P, float HM, float RadiusM, float Lm, const FLinearColor& Col, const TCHAR* Kind)
	{
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		APointLight* L = GetWorld()->SpawnActor<APointLight>(MapToWorld(P, HM * M2Cm), FRotator::ZeroRotator, SP);
		if (!L) { return; }
		if (UPointLightComponent* C = Cast<UPointLightComponent>(L->GetLightComponent()))
		{
			C->SetMobility(EComponentMobility::Movable);
			C->SetIntensityUnits(ELightUnits::Candelas);   // 拠点の灯はカンデラで持つ（F-2 の道標の灯 1,200 と同じ尺）
			C->SetIntensity(Lm);
			C->SetAttenuationRadius(RadiusM * M2Cm);
			C->SetLightColor(Col, true);
			C->SetCastShadows(false);
			C->SetSourceRadius(60.f);
		}
		SiteLights.Add(L);
		SiteLightKinds.Add(Kind);
	};
	for (const FXGearCCSite& S : Sites)
	{
		if (S.Kind == TEXT("core"))
		{
			// 届く半径 = √(制圧エリアの半径² + 灯の高さ²) = 床に届く半径が制圧エリアの半径（R-3）
			Add(S.P, CoreLightHM, FMath::Sqrt(ZoneRM * ZoneRM + CoreLightHM * CoreLightHM), CoreCd(), CoreColor(), TEXT("core"));
		}
		else if (S.Kind == TEXT("base"))
		{
			Add(S.P, BaseLightHM, BaseLightRM, BaseCd(), TeamColor(S.Team), S.Team == 0 ? TEXT("baseA") : TEXT("baseB"));
		}
		else if (S.Kind == TEXT("sub") || S.Kind == TEXT("relay"))
		{
			Add(S.P, SiteLightHM, SiteLightRM, SiteLightLm, Neutral, TEXT("site"));
		}
	}
}

void AXGearCCGameMode::RefreshLooks()
{
	for (int32 i = 0; i < SiteLights.Num(); ++i)
	{
		APointLight* L = SiteLights[i];
		if (!L) { continue; }
		const FString& K = SiteLightKinds[i];
		const FLinearColor Col = (K == TEXT("core")) ? CoreColor()
			: (K == TEXT("baseA") ? TeamColor(0) : (K == TEXT("baseB") ? TeamColor(1) : Neutral));
		L->GetLightComponent()->SetLightColor(Col, true);
		if (K == TEXT("core")) { L->GetLightComponent()->SetIntensity(CoreCd()); }
		else if (K == TEXT("baseA") || K == TEXT("baseB")) { L->GetLightComponent()->SetIntensity(BaseCd()); }
		else if (K == TEXT("site")) { L->GetLightComponent()->SetIntensity(GXGearCCSiteCd > 0.f ? GXGearCCSiteCd : SiteLightLm); }
	}
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		It->ApplyTeamLook();
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[CC-COLOR] チーム色: 自分のチーム = %s (%.2f, %.2f, %.2f) / 相手 = 赤 (%.2f, %.2f, %.2f) / コアの灯 = %s")
	       TEXT(" ｜ 灯の量: コア %.0fcd・拠点 %.0fcd・足元の灯 ×%.2f・前照灯 ×%.2f"),
	       BlueCands[BlueCandIdx()].Name, BlueCands[BlueCandIdx()].C.R, BlueCands[BlueCandIdx()].C.G, BlueCands[BlueCandIdx()].C.B,
	       Red.R, Red.G, Red.B,
	       GXGearCCCoreOwner == 0 ? TEXT("チーム A の色") : (GXGearCCCoreOwner == 1 ? TEXT("チーム B の色") : TEXT("中立（無彩色）")),
	       CoreCd(), BaseCd(), GlowMul(), HeadMul());
}

void AXGearCCGameMode::SpawnDummies()
{
	// 仮配置: 出撃点の残りへ機体を置くだけ（動かない・bot は C-3）。🔴 C-4H 段 7: 4 対 4（docs/78 §5d-2）= 1 チーム xgear.CCTeamSize 機・編成 = 各ロール 1 機（A・D・S・O）/ 5 = 前の A2 D1 S1 O1（docs/78:61）
	static const int32 Comp5[] = { 0, 1, 0, 2, 3 };
	static const int32 Comp4[] = { 0, 1, 2, 3 };
	static const int32 Comp4B[] = { 0, 1, 2, 4 };   // 🔴 完成フェーズ: チーム B = A・D・S・J（ロールは 1 チームで被らない・どこかにジャマー = docs/89 §13.1）
	const int32 TeamN = FMath::Clamp(GXGearCCTeamSize, 1, 5);
	int32 IdxInTeam[2] = { 0, 0 };
	int32 NSkip = 0;
	for (const FXGearCCSpawn& S : Spawns)
	{
		const int32 i = IdxInTeam[S.Team]++;
		if (i >= TeamN) { ++NSkip; continue; }   // 1 チームの数を超える出撃点 = 置かない（出撃点は残す）
		if (S.Team == PlayerTeam && i == 0)
		{
			continue;   // 自機の出撃点
		}
		const FTransform T(FRotator(0.f, MapYawToWorld(S.YawDeg), 0.f), MapToWorld(S.P, 100.f));
		AXGearCCPawn* D = GetWorld()->SpawnActorDeferred<AXGearCCPawn>(AXGearCCPawn::StaticClass(), T, nullptr, nullptr,
		                                                             ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (!D) { continue; }
		D->Team = S.Team;
		D->RoleIdx = (TeamN == 4) ? ((S.Team == 1) ? Comp4B[i % UE_ARRAY_COUNT(Comp4B)] : Comp4[i % UE_ARRAY_COUNT(Comp4)]) : Comp5[i % UE_ARRAY_COUNT(Comp5)];
		D->GearKey = GearKeyForRole(D->RoleIdx);
		D->FinishSpawning(T);
		D->ApplyTeamLook();
		Dummies.Add(D);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC] 仮配置 %d 機（1 チーム %d 機 = %d 対 %d・自機を除く・使わない出撃点 %d / 出撃点 %d）= 動かない機体。編成 = %s。bot は C-3"),
	       Dummies.Num(), TeamN, TeamN, TeamN, NSkip, Spawns.Num(), TeamN == 4 ? TEXT("被らない 4 機（チーム A = A・D・S・O / チーム B = A・D・S・J）") : TEXT("A2 D1 S1 O1（前）"));
}

void AXGearCCGameMode::LogGearSum(const TCHAR* When)
{
	// 機体が「資産の形」で立っているか（仮の箱のまま起動していないか）。ゲート cc_boot はこの行の「仮の箱 0」を条件にする
	int32 N = 0, NMesh = 0;
	FString Bad;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		++N;
		if (It->bGearLoaded) { ++NMesh; }
		else { Bad += FString::Printf(TEXT("%s%s(%s)"), Bad.IsEmpty() ? TEXT("") : TEXT(", "), *It->GetName(), *It->GearKey); }
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-GEAR-SUM] %s: CC の機体 %d 機 ｜ 資産の形 %d 機 / 仮の箱 %d 機%s%s"),
	       When, N, NMesh, N - NMesh, (N - NMesh) > 0 ? TEXT(" 🔴 ") : TEXT(""), *Bad);
}

void AXGearCCGameMode::LogBoot()
{
	int32 NPawn = 0;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { ++NPawn; }
	const FString* Sec = Params.Find(TEXT("session_sec"));
	const FString* Tgt = Params.Find(TEXT("target_score"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[CC] mode=CoreConquest map=%s layout=%s gm=%s pawn=%s players=%d teamsize=%d t=%s target=%s shell=%s")
	       TEXT(" ｜ 機動の圧縮 %.2f → 最高速 A %.2f / D %.2f / S %.2f / O %.2f m/s ｜ 青の候補 %d（%s）｜ 規則（制圧・得点・HP・bot）= C-3 で入れる"),
	       *CCMapShort(GetWorld()), LayoutFile.IsEmpty() ? TEXT("🔴 無し") : *LayoutFile, *GetClass()->GetName(),
	       *AXGearCCPawn::StaticClass()->GetName(), NPawn, (GXGearCCDummies != 0) ? FMath::Clamp(GXGearCCTeamSize, 1, 5) : 0, Sec ? **Sec : TEXT("?"), Tgt ? **Tgt : TEXT("?"),
	       ShellActor ? TEXT("有り") : TEXT("無し（xgear.Shell 0）"),
	       (GXGearCCMobK >= 0.f) ? GXGearCCMobK : MobCompress, RoleVMax(0), RoleVMax(1), RoleVMax(2), RoleVMax(3),
	       BlueCandIdx(), BlueCands[BlueCandIdx()].Name);
}

void AXGearCCGameMode::FirstTick()
{
	bFirstTickDone = true;
	StartReal = FPlatformTime::Seconds();
	EnsureLayout();
	// ---- シェル（確認部屋の入口・Esc）----
	//   🔴 ここは初回 Tick（-ExecCmds の cvar は BeginPlay より後に効く）。xgear.Shell 0（無人リグ）ならシェルを作らない。
	//   🔴 TITLE へ落とさない: TITLE は王の蓋（AXGearKingLid = PRISMFALL のクラス）を建てる。CC のマップへ直に来たときは
	//      自分のステージを保留の鍵に入れ、シェルの初回 Tick が確認部屋へ直行するようにする。
	if (AXGearShell::ShellEnabled())
	{
		const FString MapShort = CCMapShort(GetWorld());
		FString MyKey;
		for (const FXGearStageRow& Rw : XGearStages())
		{
			if (FPaths::GetBaseFilename(Rw.Path) == MapShort) { MyKey = Rw.Key; break; }
		}
		if (MyKey.IsEmpty())
		{
			UE_LOG(LogTemp, Error, TEXT("[CC] 🔴 ステージ登録簿（stages.txt）に %s の行が無い = シェルを作らない（Esc で戻れない）"), *MapShort);
		}
		else
		{
			if (XGearShellPendingStage().IsEmpty())
			{
				XGearShellSetPendingStage(MyKey, true);
				UE_LOG(LogTemp, Warning, TEXT("[CC] 直に起動 → 確認部屋へ直行（保留の鍵 = %s・TITLE を経ない）"), *MyKey);
			}
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ShellActor = GetWorld()->SpawnActor<AXGearShell>(AXGearShell::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP);
		}
	}
	// ---- 自機 ----
	if (AXGearCCPawn* Me = PlayerPawn())
	{
		const int32 RoleSel = FMath::Clamp(GXGearCCRole < 0 ? 0 : GXGearCCRole, 0, RoleCount() - 1);
		Me->Configure(PlayerTeam, RoleSel, GearKeyForRole(RoleSel));
		for (const FXGearCCSpawn& S : Spawns)
		{
			if (S.Team == PlayerTeam)
			{
				Me->PlaceAt(S.P, S.YawDeg);
				break;
			}
		}
	}
	else
	{
		UE_LOG(LogTemp, Error, TEXT("[CC] 🔴 自機が AXGearCCPawn でない / 居ない"));
	}
	if (GXGearCCDummies != 0)
	{
		SpawnDummies();
	}
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		It->FallZM = FallZM;   // 落下の下限（param fall_z）
	}
	LastBlue = BlueCandIdx();
	LastCoreOwner = GXGearCCCoreOwner;
	LastRole = GXGearCCRole;
	LastMobK = GXGearCCMobK;
	RefreshLooks();
	ApplyLightSpecs(TEXT("起動"));   // XGearLook が最初に触る前（同じ Tick の後段）に入れる = 控えがこの値になる
	ApplyCCMPC(TEXT("起動"));
	ApplyZoneLine();
	ApplyCoreLightShape();
	ApplyBlockLid();
	CoreReadbackAt = FPlatformTime::Seconds() + 2.0;   // XGearLook の tick の後に、コアの灯の形を読み戻す
	LastLampSpec = LampSpec(); LastSiteSpec = SiteSpec(); LastCoreSpec = CoreSpec();
	LogBoot();
}

void AXGearCCGameMode::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("CCGameMode.Tick");
	Super::Tick(DeltaSeconds);
	if (!bFirstTickDone)
	{
		FirstTick();
	}
	XGearLook::TickWorld(GetWorld(), DeltaSeconds);   // 質感の版（光源を面に ほか）= 世界の見え・全モード共通
	XGearCCExt::Tick(GetWorld(), DeltaSeconds, Params);   // 🔴 C-2P: 可動橋の姿・宙に浮くレリック
	if (LastKitHide != GXGearCCKitHide)
	{
		// 🔴 C-2P: 費用の帰属の計器（xgear.CCKitHide）。前に隠した物を戻してから、今の一覧の類を隠す
		LastKitHide = GXGearCCKitHide;
		for (const TWeakObjectPtr<AActor>& A : KitHidden) { if (A.IsValid()) { A->SetActorHiddenInGame(false); } }
		KitHidden.Reset();
		TArray<FString> Want;
		FString Src = GXGearCCKitHide.Replace(TEXT(","), TEXT(":"));
		Src.ParseIntoArray(Want, TEXT(":"), true);
		int32 NAct = 0;
		if (!(Want.Num() == 1 && Want[0] == TEXT("-")))
		{
			for (TActorIterator<AActor> It(GetWorld()); It; ++It)
			{
				if (It->IsHidden()) { continue; }      // 元から隠れている物（切ってある類・立った姿のときの鎖の筒）には触らない
				FString Cls;
				for (const FName& T : It->Tags)
				{
					const FString TS = T.ToString();
					if (TS.StartsWith(TEXT("CCK_CLS_"))) { Cls = TS.RightChop(8); break; }
				}
				if (Cls.IsEmpty()) { continue; }
				bool bHit = false;
				for (const FString& W : Want)
				{
					if (W.EndsWith(TEXT("*")) ? Cls.StartsWith(W.LeftChop(1)) : (Cls == W)) { bHit = true; break; }
				}
				if (bHit) { It->SetActorHiddenInGame(true); KitHidden.Add(*It); ++NAct; }
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-KITHIDE] xgear.CCKitHide \"%s\" → 隠した物 %d 個（描かないだけ・当たりは変えない）"), *GXGearCCKitHide, NAct);
	}
	// 🔴 C-2P: 空洞へ落ちた自機を出撃点へ戻す（計測リグの外だけ）。落ちる道 = 葉が立つときに葉の上に居た（確認部屋で xgear.CCBridge 0 / 3）。
	//    空洞には床が無い = 戻さないと落ち続ける。規則（得点・時計）ではない = 確認部屋が続けられるための戻し
	if (RigStep < 0)
	{
		if (AXGearCCPawn* MeF = PlayerPawn())
		{
			const float ZMe = float(MeF->GetActorLocation().Z) / M2Cm;
			if (ZMe < FallZM - 30.f)
			{
				const FVector2D Q = MeF->MapXY();
				for (const FXGearCCSpawn& S : Spawns)
				{
					if (S.Team == PlayerTeam) { MeF->PlaceAt(S.P, S.YawDeg); break; }
				}
				UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 自機が空洞へ落ちた（位置 (%.1f, %.1f) 高さ %.1fm < 下限 %.1fm − 30m）→ 出撃点へ戻した（高さ %.2fm）"),
				       Q.X, Q.Y, ZMe, FallZM, float(MeF->GetActorLocation().Z) / M2Cm);
			}
		}
	}

	// ---- CFG が変わったら配る ----
	if (LastBlue != BlueCandIdx() || LastCoreOwner != GXGearCCCoreOwner
	    || LastCoreCd != CoreCd() || LastBaseCd != BaseCd() || LastGlowMul != GlowMul() || LastHeadMul != HeadMul())
	{
		LastBlue = BlueCandIdx();
		LastCoreOwner = GXGearCCCoreOwner;
		LastCoreCd = CoreCd(); LastBaseCd = BaseCd(); LastGlowMul = GlowMul(); LastHeadMul = HeadMul();
		RefreshLooks();
	}
	if (LastRole != GXGearCCRole || LastMobK != GXGearCCMobK)
	{
		LastRole = GXGearCCRole;
		LastMobK = GXGearCCMobK;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
		{
			if (It->IsPlayerControlled() && GXGearCCRole >= 0)
			{
				const int32 R = FMath::Clamp(GXGearCCRole, 0, RoleCount() - 1);
				It->RoleIdx = R;
				It->ApplyGear(GearKeyForRole(R));
			}
			It->ApplyRole(It->RoleIdx);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC] 役割・機動の圧縮を配り直した: 圧縮 %.2f → 最高速 A %.2f / D %.2f / S %.2f / O %.2f m/s"),
		       (GXGearCCMobK >= 0.f) ? GXGearCCMobK : MobCompress, RoleVMax(0), RoleVMax(1), RoleVMax(2), RoleVMax(3));
	}
	// 🔴 C-4H: 挙動の組・エイムの組が変わったら表を 1 回印字する（配るのは下の毎フレームの ApplyRole）
	{
		const FString RideKey = FString::Printf(TEXT("%d|%d|%.5f|%.4f|%.3f|%.3f|%.3f|%.3f|%d|%d|%d|%.1f|%.3f|%.5f"), HandIdx(), AimIdx(), AimSensDeg(), AimTauSec(),
		                                        GXGearCCVMax, GXGearCCAcc, GXGearCCOmega0, GXGearCCMobK,
		                                        FreeLookToggle(), FreeLookReturn(), FreeLookNums(), FreeLookYawLimit(), FreeLookReturnTau(), FreeLookSens());   // 🔴 段 3: 自由アングルの感度を変えても表を印字し直す
		if (RideKey != LastRideKey)
		{
			const bool bFirst = LastRideKey.IsEmpty();
			LastRideKey = RideKey;
			LogHandTable(bFirst ? TEXT("起動") : TEXT("切り替え"));
		}
	}
	// 乗り味のノブ（xgear.CCVMax / CCAcc / CCOmega0）はすぐ効かせる: 上限を毎フレーム配り直す（3 つの代入 × 機体の数）
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		It->ApplyRole(It->RoleIdx);
	}
	if ((GXGearCCColorRow != 0) != bColorRow)
	{
		SetColorRow(GXGearCCColorRow != 0);
	}
	else if (bColorRow && GXGearCCColorRowRole != GLastColorRowRole)
	{
		SetColorRow(true);   // 🔴 段 4: 列の役割を変えたら並べ直す
	}
	if (LastScenery != GXGearCCScenery)
	{
		LastScenery = GXGearCCScenery;
		ApplyScenery(GXGearCCScenery);
	}
	if (LastKitAsset != GXGearCCKitAsset || LastCrystalDup != GXGearCCCrystalDup)
	{
		LastKitAsset = GXGearCCKitAsset;
		LastCrystalDup = GXGearCCCrystalDup;
		ApplyKitAssets();
	}
	if (LastSubTree != GXGearCCSubTree || LastCamPillar != GXGearCCCamPillar)   // 🔴 C-4H 段 7: サブ拠点の結晶の樹の段 / 段 8: カメラの柱
	{
		LastSubTree = GXGearCCSubTree;
		LastCamPillar = GXGearCCCamPillar;
		ApplySubTree();
	}
	if (bFirstTickDone && LastShade != GXGearCCShade)
	{
		LastShade = GXGearCCShade;
		if (GXGearCCShade != 0) { ProbeShade(); }
	}
	if (bFirstTickDone && LastSight != GXGearCCSight)
	{
		LastSight = GXGearCCSight;
		// 🔴 C-2N-G: 同じ値は 1 回だけ（框の A/B が状態を何度も往復しても、書き出し〔1M 行〕と 3.4M 本の線を框ごとに繰り返さない）
		if (GXGearCCSight > 0 && !SightDone.Contains(GXGearCCSight)) { SightDone.Add(GXGearCCSight); ProbeSight(); }
	}
	if (LastLampSpec != LampSpec() || LastSiteSpec != SiteSpec() || LastCoreSpec != CoreSpec())
	{
		LastLampSpec = LampSpec(); LastSiteSpec = SiteSpec(); LastCoreSpec = CoreSpec();
		ApplyLightSpecs(TEXT("cvar"));
	}
	if (LastCloudFog != GXGearCCCloudFog)
	{
		LastCloudFog = GXGearCCCloudFog;
		ApplyCloudFog();
	}
	const int32 LBGen = XGearLookLB::Poll();
	ApplyLBRender();
	if (bFirstTickDone && (LastKitMark != GXGearCCKitMark || LastMarkState != GXGearCCMarkState || LastKitSDF != GXGearCCKitSDF || LastIsleState != GXGearCCIsleState || LastIsleBody != GXGearCCIsleBody
	                       || LastCoreLook != GXGearCCCoreLook || LastCorePulse != GXGearCCCorePulse || LastLAGenMats != XGearLookLA::Generation()
	                       || LastLBGenMats != LBGen
	                       || LastKitGeom != GXGearCCKitGeom || LastCrystalLook != GXGearCCCrystalLook || LastCrystalSort != GXGearCCCrystalSort))
	{
		LastKitGeom = GXGearCCKitGeom;
		LastCrystalLook = GXGearCCCrystalLook;
		LastCrystalSort = GXGearCCCrystalSort;
		LastLAGenMats = XGearLookLA::Generation();
		LastLBGenMats = LBGen;
		LastKitMark = GXGearCCKitMark;
		LastMarkState = GXGearCCMarkState;
		LastIsleState = GXGearCCIsleState;   // 🔴 C-4H 段 7
		LastIsleBody = GXGearCCIsleBody;
		LastKitSDF = GXGearCCKitSDF;
		LastCoreLook = GXGearCCCoreLook;
		LastCorePulse = GXGearCCCorePulse;
		ApplyKitMaterials();
	}
	if (bFirstTickDone && !FMath::IsNearlyEqual(LastCoreScale, GXGearCCCoreScale, 1e-4f))
	{
		LastCoreScale = GXGearCCCoreScale;
		ApplyCoreScale();
	}
	if (bFirstTickDone && LastKitParts != GXGearCCKitParts)
	{
		LastKitParts = GXGearCCKitParts;
		static const TCHAR* PartTags[] = { TEXT("CC_KIT_CRYSTAL"), TEXT("CC_KIT_AQUEDUCT"), TEXT("CC_KIT_CORE"), TEXT("CC_KIT_BOARD") };
		int32 Seen[4] = { 0, 0, 0, 0 }, Shown[4] = { 0, 0, 0, 0 };
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			for (int32 b = 0; b < 4; ++b)
			{
				if (!It->Tags.Contains(FName(PartTags[b]))) { continue; }
				const bool bOn = (GXGearCCKitParts < 0) || ((GXGearCCKitParts >> b) & 1);
				It->SetActorHiddenInGame(!ShowKitActor(*It));   // 🔴 C-2N-D: 群れ・部品・資産の規則を合わせて見る（bOn は数えるだけ）
				++Seen[b];
				Shown[b] += bOn ? 1 : 0;
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-KITPARTS] xgear.CCKitParts %d ｜ 結晶 %d/%d・水道橋と柱 %d/%d・コア %d/%d・盤面 %d/%d（出している/在る）"),
		       GXGearCCKitParts, Shown[0], Seen[0], Shown[1], Seen[1], Shown[2], Seen[2], Shown[3], Seen[3]);
	}
	if (FrameCam)
	{
		// 🔴 L-A: 空撮の框（框のカメラ）にも L-A の後処理を掛ける（自機のカメラの経路を通らない = 掛けないと v3・真上だけ前の見えになる）
		UCameraComponent* FC = FrameCam->GetCameraComponent();
		FC->PostProcessBlendWeight = 1.f;
		XGearLookLA::ApplyCameraPPStandalone(FC->PostProcessSettings, GetWorld());
	}
	{
		const FString KK = FString::Printf(TEXT("%.4f|%s|%.4f|%.4f|%d|%.3f|%.3f|%.3f|LA%d|LB%d|M%s"), GXGearCCKitSun, *GXGearCCKitSunRGB, GXGearCCKitSky, GXGearCCKitFog, GXGearCCKitAtmos, GXGearCCKitEV, GXGearCCKitEmis, GXGearCCKitSkyLum,
		                                   XGearLookLA::Generation(), LBGen, *GXGearCCKitMoss);   // 🔴 L-A / L-B のビット・値が変わったら配り直す（C-2N-D: 苔の強さも）
		if (bFirstTickDone && KK != LastKitLookKey)
		{
			LastKitLookKey = KK;
			ApplyKitLook();
		}
	}
	{
		const FString Key = FString::Printf(TEXT("%d|%.4f|%d|%.2f|%.4f|%.4f|%.4f|%.4f|%.4f|%.1f|%d"), GXGearCCZoneLine, GXGearCCZoneLineEmis,
			GXGearCCCoreShadow, GXGearCCCoreSrcR, GXGearCCZoneAlbedo, GXGearCCCradleRough, GXGearCCCradleTint, GXGearCCRockTop, GXGearCCLidAlbedo, GXGearCCSiteCd, GXGearCCBlockLid);
		if (bFirstTickDone && Key != LastR2Key)
		{
			const bool bFirst = LastR2Key.IsEmpty();
			LastR2Key = Key;
			if (!bFirst)
			{
				ApplyCCMPC(TEXT("cvar"));
				ApplyZoneLine();
				ApplyCoreLightShape();
				ApplyBlockLid();
				RefreshLooks();
			}
		}
		if (!bCoreReadback && CoreReadbackAt > 0.0 && FPlatformTime::Seconds() >= CoreReadbackAt)
		{
			bCoreReadback = true;
			ApplyCoreLightShape();   // 読み戻しの行（XGearLook の tick の後 = SoftSourceRadius が引き上げられた後の値）
		}
	}
	if (LastFloorLook != GXGearCCFloorLook)
	{
		LastFloorLook = GXGearCCFloorLook;
		ApplyFloorLook(GXGearCCFloorLook);
	}
	// 色見本を撮るとき（xgear.CCColorRow 2）: 標本の床の点が画面のどこに写っているかを 2 秒ごとに出す（tools/xgear_cc_color.py が枚から読む）
	if (bColorRow && GXGearCCColorRow == 2)
	{
		ColorLogT -= DeltaSeconds;
		if (ColorLogT <= 0.f)
		{
			ColorLogT = 2.f;
			if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
			{
				int32 VX = 0, VY = 0;
				PC->GetViewportSize(VX, VY);
				for (int32 i = 0; i < ColorPts.Num(); ++i)
				{
					FVector2D Px;
					const bool bOn = PC->ProjectWorldLocationToScreen(ColorPts[i], Px);
					UE_LOG(LogTemp, Warning, TEXT("[CC-COLOR] 窓 name=%s px=%.1f,%.1f view=%dx%d on=%d rgb=%.3f,%.3f,%.3f w=%.2f,%.2f,%.2f"),
					       *ColorNames[i], Px.X, Px.Y, VX, VY, bOn ? 1 : 0, ColorCols[i].R, ColorCols[i].G, ColorCols[i].B,
					       ColorPts[i].X / M2Cm, -ColorPts[i].Y / M2Cm, ColorPts[i].Z / M2Cm);
				}
				// 🔴 C-4H 段 4（框 O-1）: 機体の窓 = 胴の中心と外形の上下の端の画面の位置・足元の灯の色・役割（OPERATOR の橙〜金の発光とチーム色の比べ）
				int32 Ship = 0;
				for (AActor* A : ColorRowActors)
				{
					const AXGearCCPawn* D = Cast<AXGearCCPawn>(A);
					if (!D) { continue; }
					FVector O, E;
					D->GetActorBounds(true, O, E);
					FVector2D Pc, Pt, Pb;
					const bool bC = PC->ProjectWorldLocationToScreen(O, Pc);
					PC->ProjectWorldLocationToScreen(O + FVector(0.f, 0.f, E.Z), Pt);
					PC->ProjectWorldLocationToScreen(O - FVector(0.f, 0.f, E.Z), Pb);
					// 🔴 w = 外形の中心の盤面の m（x = 東・y = 北 = UE の −Y）。框のリグの間は PC の射影が框のカメラでない = 道具が框のカメラの数から自分で射影する
					UE_LOG(LogTemp, Warning, TEXT("[CC-COLOR] 機体 i=%d px=%.1f,%.1f top=%.1f bot=%.1f view=%dx%d on=%d role=%d key=%s rgb=%.3f,%.3f,%.3f ext_m=%.2f,%.2f,%.2f w=%.2f,%.2f,%.2f"),
					       Ship, Pc.X, Pc.Y, Pt.Y, Pb.Y, VX, VY, bC ? 1 : 0, D->RoleIdx, *D->GearKey, D->ColorOverride.R, D->ColorOverride.G, D->ColorOverride.B,
					       E.X / M2Cm, E.Y / M2Cm, E.Z / M2Cm, O.X / M2Cm, -O.Y / M2Cm, O.Z / M2Cm);
					++Ship;
				}
			}
		}
	}
	TickPracticeKeys(DeltaSeconds);
	TickRig(DeltaSeconds);
}

bool AXGearCCGameMode::ShowKitActor(const AActor* A) const
{
	// 🔴 C-2N-D: 見えの規則は 1 か所（群れ = xgear.CCScenery・部品 = xgear.CCKitParts・資産 = xgear.CCKitAsset）。
	//    3 つの口がそれぞれ SetActorHiddenInGame を書くと、後から配った口が前の口の「隠す」を上書きする（資産と仮の形が重なって見える）
	if (!A) { return false; }
	static const TCHAR* GroupTags[] = { TEXT("CC_SCN_RIM"), TEXT("CC_SCN_FAR"), TEXT("CC_SCN_CLOUD"), TEXT("CC_SCN_SKIRT"),
		TEXT("CC_SCN_EDGE"), TEXT("CC_SCN_FAR2"), TEXT("CC_SCN_CRYS2") };
	for (int32 b = 0; b < 7; ++b)
	{
		if (A->Tags.Contains(FName(GroupTags[b])) && !((GXGearCCScenery < 0) || ((GXGearCCScenery >> b) & 1))) { return false; }
	}
	static const TCHAR* PartTags[] = { TEXT("CC_KIT_CRYSTAL"), TEXT("CC_KIT_AQUEDUCT"), TEXT("CC_KIT_CORE"), TEXT("CC_KIT_BOARD") };
	for (int32 b = 0; b < 4; ++b)
	{
		if (A->Tags.Contains(FName(PartTags[b])) && !((GXGearCCKitParts < 0) || ((GXGearCCKitParts >> b) & 1))) { return false; }
	}
	if (A->Tags.Contains(FName(TEXT("CCK_COLLIDE_ONLY")))) { return false; }   // 当たりだけの類（見えは仮の形か資産が持つ）
	// 🔴 L-B 段 2: 18 が焼いたタグ CCK_LB2_<ビット>（段 2 の物 = そのビットが入のときだけ出す）/ CCK_LB2X_<ビット>（段 2 が置き換える段 1 の見え = 入のとき隠す・当たりは残る）
	for (const FName& T : A->Tags)
	{
		const FString TS = T.ToString();
		if (TS.StartsWith(TEXT("CCK_LB2X_"))) { if (IsKitBoard() && XGearLookLB::On(FCString::Atoi(*TS.RightChop(9)))) { return false; } }
		else if (TS.StartsWith(TEXT("CCK_LB2_"))) { if (!(IsKitBoard() && XGearLookLB::On(FCString::Atoi(*TS.RightChop(8))))) { return false; } }
	}
	// 🔴 L-B ビット 4 / 8: 雲の層 v2 と空の層の球 = ビットが入のときだけ（ジオメトリ表示の間は出さない = 類の色の枚を前と同じに保つ）。雲の層 v2 を出す間は前の霧の面を隠す
	{
		const bool bAtm = IsKitBoard() && XGearLookLB::On(XGearLookLB::Atmos) && GXGearCCKitGeom == 0;
		if (A->Tags.Contains(FName(TEXT("CCK_LB_MIST")))) { return bAtm; }
		if (A->Tags.Contains(FName(TEXT("CCK_LB_SKY")))) { return IsKitBoard() && XGearLookLB::On(XGearLookLB::Sky) && GXGearCCKitGeom == 0; }
		if (bAtm && A->Tags.Contains(FName(TEXT("CCK_SLOT_MIST")))) { return false; }
	}
	// 🔴 C-4H 段 7: サブ拠点の結晶の樹（18 が焼いたタグ CCK_SUBTREE_<段>）= xgear.CCSubTree がその段のときだけ見せる（0 = 樹を出さないときだけ見せる物）。結晶 v2 の規則より先
	for (const FName& T : A->Tags)
	{
		const FString TS = T.ToString();
		if (TS.StartsWith(TEXT("CCK_SUBTREE_")))
		{
			const int32 Tier = FCString::Atoi(*TS.RightChop(12));
			// 🔴 樹の体（結晶 v2 の材だけを持つ = CCK_CRYS2）は結晶の見せ方 5 のときだけ（前の見せ方 0〜4・計測の材では群生・コアの v2 と同じく隠す）
			if (Tier > 0 && CrystalLookEff() != 5 && A->Tags.Contains(FName(TEXT("CCK_CRYS2")))) { return false; }
			return SubTreeEff() == Tier;
		}
	}
	// 🔴 L-B 段 1（結晶 v2）: 見せ方 5 = v2 の類（CRYSTAL2・CORE2）を出し、前の類（CRYSTAL・CORE）の見えを隠す（CORE の当たりは残る = 隠しても当たる）
	if (A->Tags.Contains(FName(TEXT("CCK_CRYS2")))) { return CrystalLookEff() == 5; }
	if (CrystalLookEff() == 5 && (A->Tags.Contains(FName(TEXT("CCK_CLS_CRYSTAL"))) || A->Tags.Contains(FName(TEXT("CCK_CLS_CORE"))))
	    && !A->Tags.Contains(FName(TEXT("CCK_PX"))) && !A->Tags.Contains(FName(TEXT("CCK_PXA"))) && !A->Tags.Contains(FName(TEXT("CCK_PXD")))) { return false; }
	if (CrystalLookEff() == 5 && A->Tags.Contains(FName(TEXT("CCK_CRYS2SRC")))) { return false; }   // 標（サブ・中継・衛星の錐）の元の類 = 結晶 v2 を出す間は見えを隠す（当たりは残る）
	if (A->Tags.Contains(FName(TEXT("CCK_PXD")))) { return GXGearCCCrystalDup != 0; }   // 🔴 C-2N-G: 資産と重なる手続きの飾り = 既定で出さない（前後の比較だけ）
	int32 Bit = 0, DefMask = -1;
	for (const FName& T : A->Tags)
	{
		const FString TS = T.ToString();
		if (TS.StartsWith(TEXT("CCK_SLOTBIT_"))) { Bit = FCString::Atoi(*TS.RightChop(12)); }
		else if (TS.StartsWith(TEXT("CCK_DEFMASK_"))) { DefMask = FCString::Atoi(*TS.RightChop(12)); }
	}
	// 🔴 C-4H 段 6: CCK_PXOFF_<ビット> = そのビットが実効のマスクに立っていれば隠す（段 5 / 段 6 の仮の形・残りの写しが資産と重ならない・当たりは前のまま）
	{
		const int32 MaskE = (GXGearCCKitAsset >= 0) ? GXGearCCKitAsset : (DefMask >= 0 ? DefMask : 31);
		for (const FName& T : A->Tags)
		{
			const FString TS = T.ToString();
			if (TS.StartsWith(TEXT("CCK_PXOFF_")) && (MaskE & FCString::Atoi(*TS.RightChop(10))) != 0) { return false; }
		}
	}
	if (Bit > 0)
	{
		// 🔴 C-2N-E: 既定 −1 = 18 がタグへ焼いた既定のビット（真実源 = cc_slots.KINDS・値は建てた時の build.json）。タグが無い古いアクタは 31 と同じ
		const int32 Mask = (GXGearCCKitAsset >= 0) ? GXGearCCKitAsset : (DefMask >= 0 ? DefMask : 31);
		const bool bAsset = (Mask & Bit) != 0;
		if (A->Tags.Contains(FName(TEXT("CCK_ASSET"))) || A->Tags.Contains(FName(TEXT("CCK_PXA")))) { return bAsset; }
		if (A->Tags.Contains(FName(TEXT("CCK_PX")))) { return !bAsset; }
	}
	return true;
}

void AXGearCCGameMode::ApplyLBRender()
{
	// 🔴 L-B ビット 2（影）: VSM と距離場の陰。XGearGameMode::BeginPlay（v13）が全モードで VSM を切る = 新盤面だけ、ビットが入のとき入れる。
	//    コンソールの優先度で書く（BeginPlay・框の A/B のコマンドと同じ口）。値が違うときだけ書き、書いたら印字する
	if (!IsKitBoard() || !GEngine) { return; }
	const bool bLBShadow = XGearLookLB::On(XGearLookLB::Shadow);
	const int32 WantVsm = (GXGearCCKitVSM >= 0) ? (GXGearCCKitVSM != 0 ? 1 : 0) : (bLBShadow ? 1 : 0);
	static IConsoleVariable* CvVsm = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Shadow.Virtual.Enable"));
	static IConsoleVariable* CvDfao = IConsoleManager::Get().FindConsoleVariable(TEXT("r.DistanceFieldAO"));
	if (CvVsm && CvVsm->GetInt() != WantVsm)
	{
		GEngine->Exec(GetWorld(), *FString::Printf(TEXT("r.Shadow.Virtual.Enable %d"), WantVsm));
		UE_LOG(LogTemp, Warning, TEXT("[LB-SHADOW] r.Shadow.Virtual.Enable → %d（読み戻し %d・xgear.CCKitVSM %d・xgear.LB の影 %s）"), WantVsm, CvVsm->GetInt(), GXGearCCKitVSM, bLBShadow ? TEXT("入") : TEXT("切"));
	}
	// 距離場の陰: 切のときは触らない（L-B の前 = エンジンの既定のまま・類の形は距離場の照明に入っていない = 効いていない）
	const int32 WantDfao = (GXGearCCKitDFAO >= 0) ? (GXGearCCKitDFAO != 0 ? 1 : 0) : (bLBShadow ? 1 : -1);
	if (CvDfao && WantDfao >= 0 && CvDfao->GetInt() != WantDfao)
	{
		GEngine->Exec(GetWorld(), *FString::Printf(TEXT("r.DistanceFieldAO %d"), WantDfao));
		UE_LOG(LogTemp, Warning, TEXT("[LB-SHADOW] r.DistanceFieldAO → %d（読み戻し %d・xgear.CCKitDFAO %d）"), WantDfao, CvDfao->GetInt(), GXGearCCKitDFAO);
	}
	// 🔴 L-B ビット 4（大気）/ 8（空の層）: 雲の層 v2 の 3 枚・前の霧の面・空の層の球の見えと高さ、高さの霧の帯。状態の鍵が変わったときだけ配り、数えて印字する
	if (!bLBAtmosCached)
	{
		bLBAtmosCached = true;
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
		{
			if (It->Tags.Contains(FName(TEXT("CCK_LB_MIST")))) { LBMistActors.Add(*It); LBMistBuiltZ.Add(float(It->GetActorLocation().Z)); }
			else if (It->Tags.Contains(FName(TEXT("CCK_LB_SKY")))) { LBSkyActor = *It; }
			else if (It->Tags.Contains(FName(TEXT("CCK_SLOT_MIST")))) { LBMistOrig = *It; }
		}
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			for (const FName& T : It->Tags)
			{
				if (T.ToString().StartsWith(TEXT("CCK_LB2"))) { LB2Actors.Add(*It); break; }
			}
		}
	}
	{
		const float MistDz = XGearLookLB::P(TEXT("MistDz"), XGearTuning::LB::CC::MistDz);
		const FString Key = FString::Printf(TEXT("%d|%d|%d|%d|%d|%d"), XGearLookLB::Generation(), GXGearCCKitGeom, GXGearCCKitAsset, GXGearCCKitParts, GXGearCCScenery, int32(MistDz * 100.f));
		if (Key != LastLBAtmosKey)
		{
			LastLBAtmosKey = Key;
			int32 NMistOn = 0;
			for (int32 i = 0; i < LBMistActors.Num(); ++i)
			{
				AActor* A = LBMistActors[i].Get();
				if (!A) { continue; }
				const bool bShow = ShowKitActor(A);
				A->SetActorHiddenInGame(!bShow);
				FVector L = A->GetActorLocation();
				L.Z = LBMistBuiltZ[i] + MistDz * 100.f;
				A->SetActorLocation(L);
				NMistOn += bShow ? 1 : 0;
			}
			bool bOrig = false, bSky = false;
			if (AActor* A = LBMistOrig.Get()) { bOrig = ShowKitActor(A); A->SetActorHiddenInGame(!bOrig); }
			if (AActor* A = LBSkyActor.Get()) { bSky = ShowKitActor(A); A->SetActorHiddenInGame(!bSky); }
			// 段 2 の物と、段 2 が置き換える段 1 の見え
			int32 N2 = 0, N2On = 0, N2X = 0, N2XOn = 0;
			for (const TWeakObjectPtr<AActor>& W2 : LB2Actors)
			{
				AActor* A = W2.Get();
				if (!A) { continue; }
				const bool bShow = ShowKitActor(A);
				A->SetActorHiddenInGame(!bShow);
				bool bX = false;
				for (const FName& T : A->Tags) { if (T.ToString().StartsWith(TEXT("CCK_LB2X_"))) { bX = true; break; } }
				if (bX) { ++N2X; N2XOn += bShow ? 1 : 0; } else { ++N2; N2On += bShow ? 1 : 0; }
			}
			UE_LOG(LogTemp, Warning, TEXT("[LB-STAGE2] 段 2 の資産 出している %d / 在る %d ｜ 段 2 が置き換える段 1 の見え 出している %d / 在る %d ｜ 触れる部品（128）%s・触れない構造（256）%s・資産の上の層（512）%s・台地と縁（1024）%s・密度（2048）%s・ハローと広場（4096）%s"),
			       N2On, N2, N2XOn, N2X, XGearLookLB::On(128) ? TEXT("入") : TEXT("切"), XGearLookLB::On(256) ? TEXT("入") : TEXT("切"), XGearLookLB::On(512) ? TEXT("入") : TEXT("切"),
			       XGearLookLB::On(1024) ? TEXT("入") : TEXT("切"), XGearLookLB::On(2048) ? TEXT("入") : TEXT("切"), XGearLookLB::On(4096) ? TEXT("入") : TEXT("切"));
			ApplyCloudFog();
			UE_LOG(LogTemp, Warning, TEXT("[LB-ATMOS] 大気（ビット 4）%s・空の層（ビット 8）%s ｜ 雲の層 v2 出す %d / 在る %d（上げ下げ %+.2fm）・前の霧の面 %s（%s）・空の層の球 %s（%s）｜ ジオメトリ表示 %d"),
			       XGearLookLB::On(XGearLookLB::Atmos) ? TEXT("入") : TEXT("切"), XGearLookLB::On(XGearLookLB::Sky) ? TEXT("入") : TEXT("切"),
			       NMistOn, LBMistActors.Num(), MistDz, bOrig ? TEXT("出す") : TEXT("隠す"), LBMistOrig.IsValid() ? TEXT("在る") : TEXT("🔴 無い"),
			       bSky ? TEXT("出す") : TEXT("隠す"), LBSkyActor.IsValid() ? TEXT("在る") : TEXT("🔴 無い = 18 を建て直す"), GXGearCCKitGeom);
		}
	}
}

int32 AXGearCCGameMode::CrystalLookEff() const
{
	// 🔴 L-B 段 1: xgear.CCCrystalLook を明示（0〜5）= その値。既定 −1 = L-B の結晶のビット（64）が入なら 5 = v2・切なら 18 が焼いたタグ（= 1 = (a) = C-2N-G の見え）
	if (CrystalLookDefTag == -2)
	{
		CrystalLookDefTag = -1;
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It && CrystalLookDefTag < 0; ++It)
		{
			for (const FName& T : It->Tags)
			{
				const FString TS = T.ToString();
				if (TS.StartsWith(TEXT("CCK_CRYSTALLOOK_"))) { CrystalLookDefTag = FCString::Atoi(*TS.RightChop(16)); break; }
			}
		}
	}
	if (GXGearCCCrystalLook >= 0) { return FMath::Clamp(GXGearCCCrystalLook, 0, 5); }
	if (IsKitBoard() && XGearLookLB::On(XGearLookLB::Crystal)) { return 5; }
	return CrystalLookDefTag >= 0 ? CrystalLookDefTag : 0;
}

void AXGearCCGameMode::ApplySubTree()
{
	// 🔴 C-4H 段 7（Ric 2026-11-18・docs/78 §5c.5）: サブ拠点の結晶の樹 = タグ CCK_SUBTREE_<段> の物を ShowKitActor の規則で配り、段ごとに数えて印字する
	//    （「切り替えた」と書いて重なっている / 消えているを作らない = ApplyKitAssets と同じ作法）
	int32 NBy[4] = { 0, 0, 0, 0 }, NShownBy[4] = { 0, 0, 0, 0 }, NBad = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		int32 Tier = -1;
		for (const FName& T : It->Tags)
		{
			const FString TS = T.ToString();
			if (TS.StartsWith(TEXT("CCK_SUBTREE_"))) { Tier = FCString::Atoi(*TS.RightChop(12)); break; }
		}
		if (Tier < 0) { continue; }
		const bool bShow = ShowKitActor(*It);
		It->SetActorHiddenInGame(!bShow);
		if (Tier > 3) { ++NBad; continue; }
		++NBy[Tier];
		NShownBy[Tier] += bShow ? 1 : 0;
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-SUBTREE] サブ拠点の結晶の樹 xgear.CCSubTree %d（実効の段 %d・既定 %d）｜ 樹を出さないときの物 %d/%d・段 1 %d/%d・段 2 %d/%d・段 3 %d/%d（出している/在る）%s"),
	       GXGearCCSubTree, SubTreeEff(), XGearCC::SubTreeTierDefault, NShownBy[0], NBy[0], NShownBy[1], NBy[1], NShownBy[2], NBy[2], NShownBy[3], NBy[3],
	       NBad > 0 ? *FString::Printf(TEXT("・🔴 段の番号が 0〜3 の外 %d 個"), NBad) : TEXT(""));
	ApplyCamPillars();
}

void AXGearCCGameMode::ApplyCamPillars()
{
	// 🔴 C-4H 段 8（Ric 2026-11-19 AC ② = A）: カメラだけを止める見えない柱。中州（配置の site の sub）ごとに 1 本・最初の 1 回だけ置き、以後は当たりの有効 / 無効だけを配る
	UWorld* W = GetWorld();
	if (!W) { return; }
	if (!bCamPillarsTried)
	{
		bCamPillarsTried = true;
		UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
		if (!Cyl)
		{
			UE_LOG(LogTemp, Error, TEXT("[CC-CAMPILLAR] 🔴 /Engine/BasicShapes/Cylinder が無い = 柱を置かない"));
			return;
		}
		const FBoxSphereBounds CB = Cyl->GetBounds();
		for (const FXGearCCSite& S : Sites)
		{
			if (S.Kind != TEXT("sub")) { continue; }
			// 台座の上面と中州の床 = 線で読む（設計の数を二重に持たない）
			FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCCamPillar), false);
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { Q.AddIgnoredActor(*It); }
			FHitResult HT, HF;
			const bool bTop = W->LineTraceSingleByChannel(HT, MapToWorld(S.P, 5000.f), MapToWorld(S.P, -1000.f), ECC_Visibility, Q);
			const bool bFlr = W->LineTraceSingleByChannel(HF, MapToWorld(S.P + FVector2D(0.f, 8.f), 5000.f), MapToWorld(S.P + FVector2D(0.f, 8.f), -1000.f), ECC_Visibility, Q);
			if (!bTop || !bFlr)
			{
				UE_LOG(LogTemp, Error, TEXT("[CC-CAMPILLAR] 🔴 %s: 台座の上面 / 床が線で読めない（%d / %d）= 柱を置かない"), *S.Name, bTop ? 1 : 0, bFlr ? 1 : 0);
				continue;
			}
			const float TopZ = float(HT.ImpactPoint.Z);
			const float FloorZ = float(HF.ImpactPoint.Z);
			const float Z1 = FloorZ + XGearCC::SubTreeCamPillarTopM * 100.f;
			if (Z1 <= TopZ + 10.f)
			{
				UE_LOG(LogTemp, Error, TEXT("[CC-CAMPILLAR] 🔴 %s: 床 + %.1f m が台座の上面より下（台座 z %.2f・床 z %.2f）= 柱を置かない"), *S.Name, XGearCC::SubTreeCamPillarTopM, TopZ / 100.f, FloorZ / 100.f);
				continue;
			}
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			const FVector Ctr = MapToWorld(S.P, 0.5f * (TopZ + Z1));
			AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Ctr, FRotator::ZeroRotator, SP);
			if (!A) { continue; }
			UStaticMeshComponent* C = A->GetStaticMeshComponent();
			C->SetMobility(EComponentMobility::Movable);
			C->SetStaticMesh(Cyl);
			C->bUseDefaultCollision = false;   // 🔴 資産の既定の当たり（BlockAll）へ戻らない（前のレリックの教訓）
			C->SetCollisionProfileName(UCollisionProfile::CustomCollisionProfileName);
			C->SetCollisionObjectType(ECC_Destructible);   // CC は使わない種類 = 格子の物の種類の問い合わせに入らない
			C->SetCollisionResponseToAllChannels(ECR_Ignore);
			C->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);
			C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			C->SetCastShadow(false);
			C->SetVisibility(false);
			A->SetActorHiddenInGame(true);
			// 円柱の資産（直径・高さ = 境界の 2 倍）→ 半径 R・高さ（台座の上面 → 床 + 5.3 m）
			const float Rcm = XGearCC::SubTreeCamPillarR * 100.f;
			A->SetActorScale3D(FVector(Rcm / FMath::Max(float(CB.BoxExtent.X), 1.f), Rcm / FMath::Max(float(CB.BoxExtent.Y), 1.f),
			                           0.5f * (Z1 - TopZ) / FMath::Max(float(CB.BoxExtent.Z), 1.f)));
			A->SetActorLocation(Ctr - FVector(CB.Origin) * A->GetActorScale3D());
			A->Tags.Add(FName(TEXT("CC_KIT")));
			A->Tags.Add(FName(TEXT("CCK_CAMPILLAR")));
			CamPillars.Add(A);
			CamPillarSite.Add(S.P);
			CamPillarZ.Add(FVector2D(TopZ, Z1));
			UE_LOG(LogTemp, Warning, TEXT("[CC-CAMPILLAR] %s: 柱を置いた = 台座の上面 z %.2f m → 床（z %.2f）+ %.1f = z %.2f m・半径 %.1f m（物の種類 Destructible・応答 = Camera だけ Block）"),
			       *S.Name, TopZ / 100.f, FloorZ / 100.f, XGearCC::SubTreeCamPillarTopM, Z1 / 100.f, XGearCC::SubTreeCamPillarR);
		}
	}
	const bool bOn = (GXGearCCCamPillar != 0) && (SubTreeEff() > 0);
	int32 NOn = 0, NCamHit = 0, NVisHit = 0, NPawnHit = 0;
	for (int32 i = 0; i < CamPillars.Num(); ++i)
	{
		AStaticMeshActor* A = CamPillars[i].Get();
		if (!A) { continue; }
		UStaticMeshComponent* C = A->GetStaticMeshComponent();
		C->SetCollisionEnabled(bOn ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
		NOn += bOn ? 1 : 0;
		// 読み戻し = 柱の軸を貫く水平の線（台座の上面 + 2 m・柱の外 10 m から外 10 m へ）を 3 つのチャンネルで
		const float Zm = FMath::Min(CamPillarZ[i].X + 200.f, 0.5f * (CamPillarZ[i].X + CamPillarZ[i].Y));
		const FVector S0 = MapToWorld(CamPillarSite[i] + FVector2D(-10.f, 0.f), Zm), S1 = MapToWorld(CamPillarSite[i] + FVector2D(10.f, 0.f), Zm);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCCamPillarProbe), false);
		FHitResult H;
		auto HitsPillar = [&](ECollisionChannel Ch) { return GetWorld()->LineTraceSingleByChannel(H, S0, S1, Ch, Q) && H.GetActor() == A; };
		NCamHit += HitsPillar(ECC_Camera) ? 1 : 0;
		NVisHit += HitsPillar(ECC_Visibility) ? 1 : 0;
		NPawnHit += HitsPillar(ECC_Pawn) ? 1 : 0;
	}
	const bool bOk = (CamPillars.Num() == 0) || (bOn ? (NCamHit == CamPillars.Num()) : (NCamHit == 0)) && NVisHit == 0 && NPawnHit == 0;
	UE_LOG(LogTemp, Warning, TEXT("[CC-CAMPILLAR] xgear.CCCamPillar %d・樹の段 %d = 柱 %s %d / %d 本 ｜ 柱を貫く線: Camera が柱で止まった %d 本・Visibility（弾・射線）%d 本・Pawn（機体）%d 本 %s"),
	       GXGearCCCamPillar, SubTreeEff(), bOn ? TEXT("有効") : TEXT("無効"), NOn, CamPillars.Num(), NCamHit, NVisHit, NPawnHit,
	       bOk ? (bOn ? TEXT("✅（カメラだけ止まる）") : TEXT("✅（切った = カメラも素通り）")) : TEXT("🔴 応答が決まりと違う"));
}

void AXGearCCGameMode::ApplyKitAssets()
{
	// C-2N-D: 資産 ↔ 仮の形の見えを配り、実体を数えて印字する（「切り替えた」と書いて重なっている / 消えているを作らない）
	struct FK { int32 A = 0, AShown = 0, Px = 0, PxShown = 0, Pxa = 0, PxaShown = 0; };
	TMap<int32, FK> ByBit;
	int32 NCol = 0, NColShown = 0, NDup = 0, NDupShown = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		const bool bCol = It->Tags.Contains(FName(TEXT("CCK_COLLIDE_ONLY")));
		int32 Bit = 0;
		for (const FName& T : It->Tags)
		{
			const FString TS = T.ToString();
			if (TS.StartsWith(TEXT("CCK_SLOTBIT_"))) { Bit = FCString::Atoi(*TS.RightChop(12)); break; }
		}
		if (!bCol && Bit <= 0) { continue; }
		const bool bShow = ShowKitActor(*It);
		It->SetActorHiddenInGame(!bShow);
		if (bCol) { ++NCol; NColShown += bShow ? 1 : 0; continue; }
		if (It->Tags.Contains(FName(TEXT("CCK_PXD")))) { ++NDup; NDupShown += bShow ? 1 : 0; continue; }   // C-2N-G: 資産と重なる飾り（ビットの表には入れない）
		FK& K = ByBit.FindOrAdd(Bit);
		if (It->Tags.Contains(FName(TEXT("CCK_ASSET")))) { ++K.A; K.AShown += bShow ? 1 : 0; }
		else if (It->Tags.Contains(FName(TEXT("CCK_PXA")))) { ++K.Pxa; K.PxaShown += bShow ? 1 : 0; }
		else if (It->Tags.Contains(FName(TEXT("CCK_PX")))) { ++K.Px; K.PxShown += bShow ? 1 : 0; }
	}
	ByBit.KeySort([](int32 L, int32 R) { return L < R; });
	FString Line;
	for (const TPair<int32, FK>& P : ByBit)
	{
		Line += FString::Printf(TEXT(" ｜ ビット %d: 資産 %d/%d・仮の形 %d/%d・資産のときの手続き %d/%d"), P.Key, P.Value.AShown, P.Value.A,
		                        P.Value.PxShown, P.Value.Px, P.Value.PxaShown, P.Value.Pxa);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-KITASSET] xgear.CCKitAsset %d%s ｜ 当たりだけの類 %d（見えている %d = 0 のはず）（出している/在る）｜ 資産と重なる手続きの飾り（PXD・xgear.CCCrystalDup %d）%d/%d"),
	       GXGearCCKitAsset, *Line, NCol, NColShown, GXGearCCCrystalDup, NDupShown, NDup);
	// 🔴 C-2N-F（L5 の比較・腰壁）: 外環の柵の当たり = ビット 512（壁の見え）が立つときだけ「腰壁の箱」（壁の形に一致・床 −0.3〜+1.2m・カメラを止める・射線は通す）、
	//    それ以外は前と同じ「背の高い見えない箱」（床 −2〜+2.5m・カメラも射線も通す）。両方を 18 が置き、ここで当たりの有効 / 無効だけを配る（どちらか一方だけが有効）
	int32 NTall = 0, NWaist = 0, NTallOn = 0, NWaistOn = 0, DefMaskF = -1;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->Tags.Contains(FName(TEXT("CC_FENCE")))) { continue; }
		const bool bTall = It->Tags.Contains(FName(TEXT("CCK_FENCE_TALL_OUTER")));
		const bool bWaist = It->Tags.Contains(FName(TEXT("CCK_FENCE_WAIST")));
		if (!bTall && !bWaist) { continue; }
		if (DefMaskF < 0)
		{
			for (const FName& T : It->Tags)
			{
				const FString TS = T.ToString();
				if (TS.StartsWith(TEXT("CCK_DEFMASK_"))) { DefMaskF = FCString::Atoi(*TS.RightChop(12)); }
			}
		}
		const int32 Mask = (GXGearCCKitAsset >= 0) ? GXGearCCKitAsset : (DefMaskF >= 0 ? DefMaskF : 0);
		const bool bWall = (Mask & 512) != 0;
		const bool bOn = bWaist ? bWall : !bWall;
		It->SetActorEnableCollision(bOn);
		if (bWaist) { ++NWaist; NWaistOn += bOn ? 1 : 0; } else { ++NTall; NTallOn += bOn ? 1 : 0; }
	}
	if (NTall + NWaist > 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-KITFENCE] 外環の柵の当たり: 背の高い箱 %d/%d・腰壁の箱 %d/%d（有効/在る）= ビット 512 %s"),
		       NTallOn, NTall, NWaistOn, NWaist, (((GXGearCCKitAsset >= 0) ? GXGearCCKitAsset : DefMaskF) & 512) ? TEXT("立つ = 腰壁") : TEXT("切る = 手すり / 見えない"));
	}
}

void AXGearCCGameMode::ProbeShade()
{
	// 🔴 C-2P: 光の公平（陣営の鏡映 = y）を実物で数える。太陽 = 影を落とすいちばん明るい平行光
	FVector ToSun = FVector::ZeroVector;
	float BestI = -1.f;
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
	{
		const ULightComponent* LC = It->GetLightComponent();
		if (!LC || !LC->IsVisible() || !LC->CastShadows) { continue; }
		if (LC->Intensity > BestI) { BestI = LC->Intensity; ToSun = -It->GetActorForwardVector(); }
	}
	if (ToSun.IsNearlyZero())
	{
		UE_LOG(LogTemp, Error, TEXT("[CC-SHADE] 🔴 影を落とす平行光が無い"));
		return;
	}
	const float Step = 2.f;
	struct FAcc { int32 N[2] = { 0, 0 }; int32 Sh[2] = { 0, 0 }; double Cos[2] = { 0.0, 0.0 }; };
	static const TCHAR* RegNames[] = { TEXT("内部（r ≤ 31）"), TEXT("輪の外の回廊（r 31〜50）"), TEXT("中州"), TEXT("積み替えの台"), TEXT("葉の上"), TEXT("外環（r ≥ 205）"), TEXT("拠点"), TEXT("中の道と広場") };
	FAcc Acc[UE_ARRAY_COUNT(RegNames)];
	FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearCCShade), false);
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { QP.AddIgnoredActor(*It); }
	const int32 NX = FMath::CeilToInt((FMath::Max(FMath::Abs(WalkMin.X), FMath::Abs(WalkMax.X)) + 4.f) / Step);
	const int32 NY = FMath::CeilToInt((FMath::Max(FMath::Abs(WalkMin.Y), FMath::Abs(WalkMax.Y)) + 4.f) / Step);
	int32 NPts = 0, NUnder = 0, NRelicHit = 0;
	const FName RelicTag(TEXT("CCK_RELIC"));
	for (int32 i = -NX; i < NX; ++i)
	{
		for (int32 j = -NY; j < NY; ++j)
		{
			// 格子の点 = 升の中心（x・y とも 0 の線に乗らない = 南と北の点が 1 対 1）
			const FVector2D M((float(i) + 0.5f) * Step, (float(j) + 0.5f) * Step);
			float ZTop = 40000.f;
			FHitResult H;
			bool bFound = false, bLeaf = false, bBase = false;
			FString Chain;
			bool bIsle = false;
			if (GXGearCCShadeDump != 0)
			{
				for (const FXGearCCSite& S : Sites) { if (S.Kind == TEXT("sub") && FVector2D::Distance(S.P, M) <= 27.f) { bIsle = true; break; } }
			}
			for (int32 Iter = 0; Iter < 8; ++Iter)
			{
				if (!GetWorld()->LineTraceSingleByChannel(H, MapToWorld(M, ZTop), MapToWorld(M, -3000.f), ECC_Visibility, QP)) { break; }
				if (H.GetActor() && H.GetActor()->Tags.Contains(RelicTag)) { ++NRelicHit; }
				if (bIsle)
				{
					Chain += FString::Printf(TEXT(" [%s/%s z %.2f n.z %.2f%s]"), H.GetActor() ? *H.GetActor()->GetName() : TEXT("-"), H.GetComponent() ? *H.GetComponent()->GetName() : TEXT("-"),
					                         H.ImpactPoint.Z / 100.f, H.ImpactNormal.Z, H.bStartPenetrating ? TEXT(" 中から") : TEXT(""));
				}
				FString Cls;
				if (const AActor* HA = H.GetActor())
				{
					for (const FName& T : HA->Tags)
					{
						const FString TS = T.ToString();
						if (TS.StartsWith(TEXT("CCK_CLS_"))) { Cls = TS.RightChop(8); break; }
					}
				}
				bLeaf = Cls.StartsWith(TEXT("BR_")) && Cls.EndsWith(TEXT("_LEAF"));
				bBase = (Cls == TEXT("BASE_A") || Cls == TEXT("BASE_B"));
				const bool bWalk = bLeaf || bBase || Cls == TEXT("ROAD") || Cls == TEXT("PLAZA") || Cls == TEXT("ARENA");
				if (bWalk && H.ImpactNormal.Z > 0.5f) { bFound = true; break; }
				ZTop = float(H.ImpactPoint.Z) - 5.f;      // 走れる類でない物（結晶の頭・遮蔽・葉の桁）= その下を探す
				++NUnder;
			}
			if (!bFound)
			{
				if (bIsle && !Chain.IsEmpty())
				{
					UE_LOG(LogTemp, Warning, TEXT("[CC-SHADE] 点 %s (%.0f, %.0f) 走れる面が見つからない ｜ 上から当たった物:%s"), (M.Y < 0.f) ? TEXT("青") : TEXT("赤"), M.X, M.Y, *Chain);
				}
				continue;
			}
			const float Rr = M.Size();
			int32 Reg = 7;
			if (bLeaf) { Reg = 4; }
			else if (bBase) { Reg = 6; }
			else if (Rr <= 31.f) { Reg = 0; }
			else if (Rr <= 50.f) { Reg = 1; }
			else
			{
				for (const FXGearCCSite& S : Sites)
				{
					if (S.Kind == TEXT("sub") && FVector2D::Distance(S.P, M) <= 27.f) { Reg = 2; break; }
					if (S.Kind == TEXT("bridge") && FVector2D::Distance(S.P, M) <= 14.f) { Reg = 3; break; }
				}
				if (Reg == 7 && Rr >= 205.f) { Reg = 5; }
			}
			const int32 Side = (M.Y < 0.f) ? 0 : 1;
			const FVector From = H.ImpactPoint + FVector(0.f, 0.f, 60.f);
			FHitResult SH;
			const bool bSh = GetWorld()->LineTraceSingleByChannel(SH, From, From + ToSun * 300000.f, ECC_Visibility, QP);
			if (bSh && SH.GetActor() && SH.GetActor()->Tags.Contains(RelicTag)) { ++NRelicHit; }
			if (GXGearCCShadeDump != 0 && Reg == 2)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SHADE] 点 %s (%.0f, %.0f) 床 z %.3f n.z %.3f ｜ %s ｜ 太陽の側で当たった物 %s/%s 距離 %.2fm n (%.2f, %.2f, %.2f)%s ｜ 上から当たった物:%s"),
				       Side == 0 ? TEXT("青") : TEXT("赤"), M.X, M.Y, H.ImpactPoint.Z / 100.f, H.ImpactNormal.Z, bSh ? TEXT("影") : TEXT("光"),
				       (bSh && SH.GetActor()) ? *SH.GetActor()->GetName() : TEXT("-"), (bSh && SH.GetComponent()) ? *SH.GetComponent()->GetName() : TEXT("-"),
				       bSh ? SH.Distance / 100.f : 0.f, bSh ? SH.ImpactNormal.X : 0.f, bSh ? SH.ImpactNormal.Y : 0.f, bSh ? SH.ImpactNormal.Z : 0.f,
				       (bSh && SH.bStartPenetrating) ? TEXT(" 中から") : TEXT(""), *Chain);
			}
			++Acc[Reg].N[Side];
			if (bSh) { ++Acc[Reg].Sh[Side]; }
			else { Acc[Reg].Cos[Side] += FMath::Max(0.0, double(FVector::DotProduct(H.ImpactNormal, ToSun))); }
			++NPts;
		}
	}
	int32 Br = -1;
	if (const IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCBridge"))) { Br = CvBr->GetInt(); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-SHADE] xgear.CCShade %d・xgear.CCBridge %d ｜ 太陽へ向かう向き UE (%.3f, %.3f, %.3f) = 仰角 %.1f° ｜ 格子 %.0fm・点 %d（走れる類でない物の下を探した回 %d）｜ 当たりのある物の影だけ"),
	       GXGearCCShade, Br, ToSun.X, ToSun.Y, ToSun.Z, FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(float(ToSun.Z), -1.f, 1.f))), Step, NPts, NUnder);
	{
		// 🔴 C-2P を閉じる: レリックは「当たり無し」のはず = 線に当たった回を数える（0 のはず）+ 当たりの設定を今この時点で読む
		FString RelSt;
		int32 NRel = 0;
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
		{
			if (!It->Tags.Contains(RelicTag)) { continue; }
			++NRel;
			const UStaticMeshComponent* RC = It->GetStaticMeshComponent();
			RelSt += FString::Printf(TEXT(" [%s: 名前 %s・問い合わせに応える %d・資産の既定を使う %d・アクターの当たり %d]"), *It->GetName(),
			                         RC ? *RC->GetCollisionProfileName().ToString() : TEXT("-"), (RC && RC->IsQueryCollisionEnabled()) ? 1 : 0,
			                         (RC && RC->bUseDefaultCollision) ? 1 : 0, It->GetActorEnableCollision() ? 1 : 0);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SHADE] 宙に浮くレリック %d 個 ｜ レリックに当たった線 %d 本（0 のはず = 当たり無し）｜ 当たりの設定の読み:%s"), NRel, NRelicHit, *RelSt);
	}
	float MaxDiff = 0.f;
	for (int32 r = 0; r < UE_ARRAY_COUNT(RegNames); ++r)
	{
		const FAcc& A = Acc[r];
		if (A.N[0] + A.N[1] == 0) { continue; }
		const float P0 = A.N[0] > 0 ? 100.f * A.Sh[0] / A.N[0] : 0.f, P1 = A.N[1] > 0 ? 100.f * A.Sh[1] / A.N[1] : 0.f;
		const int32 L0 = A.N[0] - A.Sh[0], L1 = A.N[1] - A.Sh[1];
		MaxDiff = FMath::Max(MaxDiff, FMath::Abs(P0 - P1));
		UE_LOG(LogTemp, Warning, TEXT("[CC-SHADE] 所 %s ｜ 青（南）点 %d・影 %d = %.2f%% ｜ 赤（北）点 %d・影 %d = %.2f%% ｜ 差 %+.2f ポイント ｜ 照らされた点の 法線·太陽 の平均 青 %.4f / 赤 %.4f"),
		       RegNames[r], A.N[0], A.Sh[0], P0, A.N[1], A.Sh[1], P1, P0 - P1, L0 > 0 ? A.Cos[0] / L0 : 0.0, L1 > 0 ? A.Cos[1] / L1 : 0.0);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-SHADE] 総括 xgear.CCBridge %d: 影の割合の青と赤の差の最大 %.2f ポイント %s"), Br, MaxDiff, MaxDiff <= 0.5f ? TEXT("✅") : TEXT("🔴"));
}

void AXGearCCGameMode::ProbeSight()
{
	// C-2N-D: 射線の検算（Ric「到達時間・射線・坂の stall 0 = 遮蔽の当たりが変わっていないことの確かめ」）。
	//   要所 = 場所（コアの中心を除く）・出撃点・経路の点（青の経路 + y の写し = 赤）。目 = 床（真上 6m から下へ Visibility）+ 1.5m。
	//   線 = 150m 以内の全部の対。機体（Pawn）は無視。遮った物 = 当たった物の類のタグ（CCK_CLS_*）。結果の並びの署名 = 同じランの A/B で比べる
	UWorld* W = GetWorld();
	FCollisionQueryParams QP(SCENE_QUERY_STAT(CCSight), true);
	for (TActorIterator<APawn> It(W); It; ++It) { QP.AddIgnoredActor(*It); }
	TArray<FVector2D> Pts;
	TArray<FString> Labels;   // C-2N-G: 要所の名前（書き出しの差を場所で読む）
	for (const FXGearCCSite& S : Sites) { if (!S.Kind.Equals(TEXT("core"), ESearchCase::IgnoreCase)) { Pts.Add(S.P); Labels.Add(TEXT("site:") + S.Name); } }
	for (int32 k = 0; k < Spawns.Num(); ++k) { Pts.Add(Spawns[k].P); Labels.Add(FString::Printf(TEXT("spawn:%d:%d"), Spawns[k].Team, k)); }
	for (const FXGearCCRoute& R : Routes)
	{
		for (int32 k = 0; k < R.Pts.Num(); ++k)
		{
			const FVector2D& P = R.Pts[k];
			Pts.Add(P); Labels.Add(FString::Printf(TEXT("route:%s:%d"), *R.Name, k));
			Pts.Add(FVector2D(P.X, -P.Y)); Labels.Add(FString::Printf(TEXT("route:%s:m%d"), *R.Name, k));
		}
	}
	// 🔴 C-2N-G: 目の高さ = xgear.CCSightEyeM（既定 1.5 = C-2N-D）。腰壁（床 +1.2m）の射線は 0.6（機体の中心の高さ）で数える
	const float EyeCm = GXGearCCSightEyeM * M2Cm;
	TArray<FVector> Eyes;
	TArray<int32> EyeSrc;
	int32 NNoFloor = 0;
	for (int32 k = 0; k < Pts.Num(); ++k)
	{
		FHitResult H;
		if (W->LineTraceSingleByChannel(H, MapToWorld(Pts[k], 600.f), MapToWorld(Pts[k], -3000.f), ECC_Visibility, QP)) { Eyes.Add(H.ImpactPoint + FVector(0.f, 0.f, EyeCm)); EyeSrc.Add(k); }
		else { ++NNoFloor; }
	}
	int32 NLine = 0, NClear = 0, NBlock = 0;
	TMap<FString, int32> By;
	uint32 Sig = 2166136261u;
	TArray<FString> Dump;
	const bool bDump = (GXGearCCSightDump != 0);
	if (bDump)
	{
		Dump.Reserve(Eyes.Num() + 1200000);
		Dump.Add(FString::Printf(TEXT("# ccsight mask=%d eye_cm=%.0f sight=%d eyes=%d"), GXGearCCKitAsset, EyeCm, GXGearCCSight, Eyes.Num()));
		for (int32 i = 0; i < Eyes.Num(); ++i)
		{
			const FVector2D M = WorldToMap(Eyes[i]);
			Dump.Add(FString::Printf(TEXT("E %d %s %.2f %.2f %.2f"), i, *Labels[EyeSrc[i]], M.X, M.Y, Eyes[i].Z / M2Cm));
		}
	}
	for (int32 i = 0; i < Eyes.Num(); ++i)
	{
		for (int32 j = i + 1; j < Eyes.Num(); ++j)
		{
			if (FVector2D::Distance(FVector2D(Eyes[i]), FVector2D(Eyes[j])) > 15000.f) { continue; }
			++NLine;
			FHitResult H;
			const bool bHit = W->LineTraceSingleByChannel(H, Eyes[i], Eyes[j], ECC_Visibility, QP);
			Sig = (Sig ^ (bHit ? 0x9Eu : 0x31u)) * 16777619u;
			if (!bHit) { ++NClear; continue; }
			++NBlock;
			FString Cls = TEXT("ほか");
			if (const AActor* HA = H.GetActor())
			{
				for (const FName& T : HA->Tags)
				{
					const FString TS = T.ToString();
					if (TS.StartsWith(TEXT("CCK_CLS_"))) { Cls = TS.RightChop(8); break; }
				}
				if (HA->Tags.Contains(FName(TEXT("CCK_ASSET")))) { Cls = TEXT("🔴資産:") + Cls; }       // 資産は当たりなしのはず
				else if (HA->Tags.Contains(FName(TEXT("CCK_PX"))) || HA->Tags.Contains(FName(TEXT("CCK_PXA"))) || HA->Tags.Contains(FName(TEXT("CCK_PXD")))) { Cls = TEXT("🔴仮の形:") + Cls; }
				else if (HA->Tags.Contains(FName(TEXT("CCK_FENCE_WAIST")))) { Cls = TEXT("腰壁"); }
			}
			By.FindOrAdd(Cls) += 1;
			if (bDump) { Dump.Add(FString::Printf(TEXT("B %d %d %s"), i, j, *Cls)); }
		}
	}
	By.ValueSort([](int32 L, int32 R) { return L > R; });
	FString Line;
	for (const TPair<FString, int32>& P : By) { Line += FString::Printf(TEXT(" %s %d"), *P.Key, P.Value); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-SIGHT] xgear.CCSight %d・xgear.CCKitAsset %d・目 %.2fm ｜ 要所 %d（床が見つからない %d）・線 %d（150m 以内）・通る %d・遮られる %d ｜ 遮った物:%s ｜ 署名 %08x"),
	       GXGearCCSight, GXGearCCKitAsset, GXGearCCSightEyeM, Eyes.Num(), NNoFloor, NLine, NClear, NBlock, *Line, Sig);
	if (bDump)
	{
		const FString File = FPaths::ProjectSavedDir() / FString::Printf(TEXT("XGearAuto/ccsight_%d_%.0f_%d.txt"), GXGearCCKitAsset, EyeCm, GXGearCCSight);
		const bool bOk = FFileHelper::SaveStringArrayToFile(Dump, *File);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SIGHT] 書き出し %s（%d 行）= %s"), *File, Dump.Num(), bOk ? TEXT("✅") : TEXT("🔴 書けない"));
	}
	ProbeWall();
}

void AXGearCCGameMode::ProbeWall()
{
	// 🔴 C-2N-G（Ric 判定 M5）: 腰壁の検算 = 箱ごとに、道の内側 3m・床 +0.5m（機体の帯）から壁へ向かう線は壁で止まり、床 +1.5m の線は壁の上を越える。
	//    同じランで腰壁あり（ビット 512）↔ なし を比べる = [CC-SIGHT] の目（床 +1.5m）が幾何で壁に触れない分の検算
	UWorld* W = GetWorld();
	FCollisionQueryParams QP(SCENE_QUERY_STAT(CCWall), true);
	for (TActorIterator<APawn> It(W); It; ++It) { QP.AddIgnoredActor(*It); }
	int32 N = 0, NoFloor = 0, StopLow = 0, StopLowOther = 0, PassLow = 0, PassHigh = 0, BlockHigh = 0, BlockHighOther = 0;
	for (TActorIterator<AActor> It(W); It; ++It)
	{
		if (!It->Tags.Contains(FName(TEXT("CCK_FENCE_WAIST")))) { continue; }
		++N;
		const FVector C = It->GetActorLocation();
		const float BoxFloorZ = C.Z - It->GetActorScale3D().Z * 50.f + 30.f;   // 箱 = 床 −0.3〜+1.2m → 床 = 箱の下端 + 0.3m
		FVector In = It->GetActorRightVector();   // 箱の厚さの向き
		In.Z = 0.f; In.Normalize();
		// 🔴 f1: 道の側を「盤面の中心へ向く側」と決めたら 76 箱が床なし（外環の内の縁の柵 = 道は外側）→ 両側で床を探し、箱の床の高さに近い側を道とする
		FVector S0 = FVector::ZeroVector;
		float FloorZ = 0.f;
		bool bFloor = false;
		for (int32 side = 0; side < 2 && !bFloor; ++side)
		{
			const FVector Dir = (side == 0) ? In : -In;
			const FVector S = C + Dir * 300.f;
			FHitResult HF;
			if (W->LineTraceSingleByChannel(HF, FVector(S.X, S.Y, C.Z + 600.f), FVector(S.X, S.Y, C.Z - 600.f), ECC_Visibility, QP)
			    && FMath::Abs(HF.ImpactPoint.Z - BoxFloorZ) < 60.f)
			{
				S0 = S; FloorZ = HF.ImpactPoint.Z; In = Dir; bFloor = true;
			}
		}
		if (!bFloor) { ++NoFloor; continue; }
		for (int32 k = 0; k < 2; ++k)
		{
			const float Hm = (k == 0) ? 0.5f : 1.5f;
			const FVector A(S0.X, S0.Y, FloorZ + Hm * M2Cm);
			const FVector B = A - In * 500.f;   // 箱を通り過ぎて外 2m まで
			FHitResult H2;
			const bool bHit = W->LineTraceSingleByChannel(H2, A, B, ECC_Visibility, QP);
			const bool bWaist = bHit && H2.GetActor() && H2.GetActor()->Tags.Contains(FName(TEXT("CCK_FENCE_WAIST")));
			if (k == 0) { if (bWaist) { ++StopLow; } else if (bHit) { ++StopLowOther; } else { ++PassLow; } }
			else { if (bWaist) { ++BlockHigh; } else if (bHit) { ++BlockHighOther; } else { ++PassHigh; } }
		}
	}
	if (N > 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-WALLPROBE] xgear.CCKitAsset %d ｜ 腰壁の箱 %d（床が見つからない %d）｜ 床 +0.5m の線（機体の帯）: 壁で止まる %d・ほかで止まる %d・通る %d ｜ 床 +1.5m の線: 越える %d・壁で止まる %d・ほかで止まる %d"),
		       GXGearCCKitAsset, N, NoFloor, StopLow, StopLowOther, PassLow, PassHigh, BlockHigh, BlockHighOther);
	}
}

void AXGearCCGameMode::ApplyScenery(int32 Mask)
{
	static const TCHAR* GroupTags[] = { TEXT("CC_SCN_RIM"), TEXT("CC_SCN_FAR"), TEXT("CC_SCN_CLOUD"), TEXT("CC_SCN_SKIRT"),
		TEXT("CC_SCN_EDGE"), TEXT("CC_SCN_FAR2"), TEXT("CC_SCN_CRYS2") };
	int32 Seen[7] = { 0, 0, 0, 0, 0, 0, 0 }, Shown[7] = { 0, 0, 0, 0, 0, 0, 0 };
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		for (int32 b = 0; b < 7; ++b)
		{
			if (!It->Tags.Contains(FName(GroupTags[b]))) { continue; }
			const bool bOn = (Mask < 0) || ((Mask >> b) & 1);
			It->SetActorHiddenInGame(!ShowKitActor(*It));   // 🔴 C-2N-D: 群れ・部品・資産の規則を合わせて見る（bOn は数えるだけ）
			TInlineComponentArray<ULightComponent*> Ls(*It);
			for (ULightComponent* Lc : Ls) { Lc->SetVisibility(bOn); }
			++Seen[b];
			Shown[b] += bOn ? 1 : 0;
		}
	}
	ApplyCloudFog();   // 霧の第 2 層は雲海と一緒に出し入れする（A/B の A = 基準線の見えに戻すため）
	// 🔴 実体を数えて印字する（「消した」と書いて実は居る / 居ないのに「出した」を作らない = docs/13 §25z の検査の作法）
	UE_LOG(LogTemp, Warning, TEXT("[CC-SCENERY] xgear.CCScenery %d ｜ 縁 %d/%d・遠景 %d/%d・雲海 %d/%d・雲に足を沈める物 %d/%d・縁にまたがる岩 %d/%d・柱の列 %d/%d・結晶 v2 %d/%d（出している/在る）%s"),
	       Mask, Shown[0], Seen[0], Shown[1], Seen[1], Shown[2], Seen[2], Shown[3], Seen[3], Shown[4], Seen[4], Shown[5], Seen[5], Shown[6], Seen[6],
	       (Mask >= 0 && (((Mask >> 3) & 1) || ((Mask >> 4) & 1) || ((Mask >> 5) & 1)) && !((Mask >> 2) & 1)) ? TEXT(" ｜ 🔴 8 / 16 / 32 あり・4 なし = 雲海なしで足（−70m）が宙に見える") : TEXT(""));
}

void AXGearCCGameMode::ApplyCCMPC(const TCHAR* Why)
{
	UMaterialParameterCollection* M = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/Materials/MPC_XGearCC.MPC_XGearCC"));
	UMaterialParameterCollectionInstance* I = M ? GetWorld()->GetParameterCollectionInstance(M) : nullptr;
	if (!I)
	{
		UE_LOG(LogTemp, Error, TEXT("[CC-MPC] 🔴 MPC_XGearCC を読めない（17 を建て直す）"));
		return;
	}
	const TPair<const TCHAR*, float> Want[] = {
		{ TEXT("ZoneAlbedo"), GXGearCCZoneAlbedo >= 0.f ? GXGearCCZoneAlbedo : ZoneAlbedo },
		{ TEXT("ZoneLineEmis"), GXGearCCZoneLineEmis >= 0.f ? GXGearCCZoneLineEmis : ZoneLineEmisK },
		{ TEXT("CradleRough"), GXGearCCCradleRough >= 0.f ? GXGearCCCradleRough : CradleRough },
		{ TEXT("CradleTint"), GXGearCCCradleTint >= 0.f ? GXGearCCCradleTint : CradleTint },
		{ TEXT("RockTop"), GXGearCCRockTop >= 0.f ? GXGearCCRockTop : RockTopAlbedo },
		{ TEXT("LidAlbedo"), GXGearCCLidAlbedo >= 0.f ? GXGearCCLidAlbedo : LidAlbedo } };
	FString Line;
	bool bAll = true;
	for (const TPair<const TCHAR*, float>& W : Want)
	{
		const bool bSet = I->SetScalarParameterValue(FName(W.Key), W.Value);
		float Back = -1.f;
		I->GetScalarParameterValue(FName(W.Key), Back);
		const bool bOk = bSet && FMath::IsNearlyEqual(Back, W.Value, 1e-4f);
		bAll &= bOk;
		Line += FString::Printf(TEXT(" %s=%.3f%s"), W.Key, Back, bOk ? TEXT("") : TEXT("🔴"));
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-MPC] %s ｜%s ｜ %s"), Why, *Line, bAll ? TEXT("✅ 読み戻し一致") : TEXT("🔴 書けない名がある"));
}

void AXGearCCGameMode::ApplyZoneLine()
{
	const int32 Mode = GXGearCCZoneLine >= 0 ? GXGearCCZoneLine : ZoneLineMode;
	int32 N1 = 0, N2 = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->Tags.Contains(FName(TEXT("CC_ZONELINE1")))) { It->SetActorHiddenInGame(Mode != 0); N1 += (Mode == 0); }
		else if (It->Tags.Contains(FName(TEXT("CC_ZONELINE2")))) { It->SetActorHiddenInGame(Mode != 1); N2 += (Mode == 1); }
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-ZONE] 縁の線 mode %d ｜ R1 の線 %d 本・立てた帯 %d 本を出している"), Mode, N1, N2);
}

void AXGearCCGameMode::ApplyCoreLightShape()
{
	const bool bShadow = GXGearCCCoreShadow >= 0 ? (GXGearCCCoreShadow != 0) : CoreShadow;
	const float SrcR = GXGearCCCoreSrcR >= 0.f ? GXGearCCCoreSrcR : CoreSrcRCm;
	for (int32 i = 0; i < SiteLights.Num(); ++i)
	{
		if (!SiteLights[i] || SiteLightKinds[i] != TEXT("core")) { continue; }
		UPointLightComponent* P = Cast<UPointLightComponent>(SiteLights[i]->GetLightComponent());
		if (!P) { continue; }
		if (P->CastShadows != bShadow) { P->SetCastShadows(bShadow); }
		if (!FMath::IsNearlyEqual(P->SourceRadius, SrcR, 0.01f)) { P->SetSourceRadius(SrcR); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-LIGHTS] コアの灯の形（読み戻し%s）｜ 影 %d・光源半径 %.0fcm・SoftSourceRadius %.0fcm・%.0fcd・届く %.1fm"),
		       bCoreReadback ? TEXT("・XGearLook の後") : TEXT(""), P->CastShadows ? 1 : 0, P->SourceRadius, P->SoftSourceRadius,
		       P->Intensity, P->AttenuationRadius / M2Cm);
	}
}

void AXGearCCGameMode::ApplyBlockLid()
{
	const int32 Mask = GXGearCCBlockLid;
	static const TCHAR* LidTags[] = { TEXT("CC_LID_IN"), TEXT("CC_LID_OUT"), TEXT("CC_LIDPROBE") };
	int32 Seen[3] = { 0, 0, 0 }, Shown[3] = { 0, 0, 0 };
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		for (int32 b = 0; b < 3; ++b)
		{
			if (!It->Tags.Contains(FName(LidTags[b]))) { continue; }
			const bool bOn = (Mask < 0) ? (b != 2) : ((Mask >> b) & 1);   // -1 = 蓋（内・外）だけ。試し板は 4 を明示したときだけ
			It->SetActorHiddenInGame(!bOn);
			++Seen[b];
			Shown[b] += bOn ? 1 : 0;
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-LID] xgear.CCBlockLid %d ｜ 内の塊 %d/%d・外の帯 %d/%d・試し板 %d/%d（出している/在る）"),
	       Mask, Shown[0], Seen[0], Shown[1], Seen[1], Shown[2], Seen[2]);
}

void AXGearCCGameMode::ApplyCloudFog()
{
	for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It)
	{
		UExponentialHeightFogComponent* F = It->GetComponent();
		if (!F) { continue; }
		if (BuiltSecondFog < 0.f)   // 最初に読んだ値 = 建てた値
		{
			BuiltSecondFog = F->SecondFogData.FogDensity;
			BuiltSecondFall = F->SecondFogData.FogHeightFalloff;
			BuiltSecondOffset = F->SecondFogData.FogHeightOffset;
		}
		const bool bCloud = (GXGearCCScenery < 0) || ((GXGearCCScenery >> 2) & 1);
		// 🔴 L-B ビット 4（新盤面）: 高さの霧の帯 = 第 2 層を雲の層 v2 の高さに置く（密度・減衰・基準の高さ = xgear.LBParam FogBandD / FogBandFall / FogBandZ）
		const bool bBand = IsKitBoard() && XGearLookLB::On(XGearLookLB::Atmos);
		const float Want = bBand ? XGearLookLB::P(TEXT("FogBandD"), XGearTuning::LB::CC::FogBandD)
		                 : !bCloud ? 0.f : (GXGearCCCloudFog >= 0.f ? GXGearCCCloudFog : BuiltSecondFog);
		const float WantFall = bBand ? XGearLookLB::P(TEXT("FogBandFall"), XGearTuning::LB::CC::FogBandFall) : BuiltSecondFall;
		const float WantOff = bBand ? (XGearLookLB::P(TEXT("FogBandZ"), XGearTuning::LB::CC::FogBandZ) + XGearLookLB::P(TEXT("MistDz"), XGearTuning::LB::CC::MistDz)) * 100.f - float(It->GetActorLocation().Z)
		                    : BuiltSecondOffset;
		if (!FMath::IsNearlyEqual(F->SecondFogData.FogDensity, Want, 1e-6f) || !FMath::IsNearlyEqual(F->SecondFogData.FogHeightFalloff, WantFall, 1e-4f)
		    || !FMath::IsNearlyEqual(F->SecondFogData.FogHeightOffset, WantOff, 0.5f))
		{
			FExponentialHeightFogData D = F->SecondFogData;
			D.FogDensity = Want;
			D.FogHeightFalloff = WantFall;
			D.FogHeightOffset = WantOff;
			F->SetSecondFogData(D);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-FOG] 霧の第 2 層 密度 %.4f（建てた値 %.4f・減衰 %.2f・ずらし %.0fcm・雲海 %s・xgear.CCCloudFog %.3f）"),
		       F->SecondFogData.FogDensity, BuiltSecondFog, F->SecondFogData.FogHeightFalloff, F->SecondFogData.FogHeightOffset,
		       bCloud ? TEXT("出す") : TEXT("消す"), GXGearCCCloudFog);
		break;
	}
}

void AXGearCCGameMode::ApplyKitMaterials()
{
	// C-2N-B: 新盤面の類ごとの材の差し替え（元の材は最初に覚える）
	//   ① xgear.CCKitMark <類>  = その類を印の材（光を受けないマゼンタ）へ = 画面に写る画素を数える（同じランの A/B）
	//   ② xgear.CCMarkState N  = 制圧の光（高い印 MARK・MARK2 と床の線 ZONE）を状態の色の材へ（0 中立 = 建てたまま / 1 青 / 2 赤 / 3 争奪 = MARK 青・MARK2 赤）
	//      🔴 確認部屋の見本（C-2 の色見本と同じ扱い）= 制圧の規則は入っていない（C-3）。手当て (A)（台帳 C-141）を Ric が外環から見て判断するため
	//   ③ xgear.CCKitSDF 0/1   = 新盤面の形を距離場の照明（Lumen・距離場の陰）から外す / 入れる（-1 = 建てたまま）
	UMaterialInterface* Mark = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/M_CCK_MARK.M_CCK_MARK"));
	const FString* BoardName = Params.Find(TEXT("name"));
	auto StateMat = [&](const TCHAR* State, const TCHAR* Kind) -> UMaterialInterface*
	{
		if (!BoardName) { return nullptr; }
		const FString N = FString::Printf(TEXT("M_CCK_%s_ST_%s_%s"), **BoardName, State, Kind);
		return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
	};
	static const TCHAR* MarkDelims[] = { TEXT(","), TEXT(":"), TEXT("/"), TEXT(" ") };
	TArray<FString> Want;
	GXGearCCKitMark.ParseIntoArray(Want, MarkDelims, 4, true);
	Want.RemoveAll([](const FString& Wm) { return Wm == TEXT("-"); });
	int32 NMarked = 0, NState = 0, NStateMiss = 0, NOrig = 0, NSdfOn = 0, NSdfOff = 0;
	int32 NIsleBlue = 0, NIsleRed = 0, NIsleMiss = 0;   // 🔴 C-4H 段 7: 中州の状態の色の見本（xgear.CCIsleState）
	int32 NTreeBlue = 0, NTreeRed = 0, NTreeNeutral = 0, NTreeNoState = 0;   // 🔴 C-4H 段 7（D-5）: 樹の体の State
	int32 NCore = 0;                    // C-2N-C: コアの動的な材を配った数
	int32 NLA = 0, NLAMiss = 0;         // L-A: 類の材の写しへ差し替えた数 / 写しが無い数
	const bool bLAFloor = IsKitBoard() && XGearLookLA::On(XGearLookLA::Floor);
	const bool bLAMat = IsKitBoard() && XGearLookLA::On(XGearLookLA::Mat);
	const bool bLBFloor = IsKitBoard() && XGearLookLB::On(XGearLookLB::Floor);
	const bool bLBShadowM = IsKitBoard() && XGearLookLB::On(XGearLookLB::Shadow);
	int32 NLBFloor = 0;
	static const TCHAR* LAFloorCls[] = { TEXT("ROAD"), TEXT("PLAZA"), TEXT("ARENA") };
	static const TCHAR* LAMetalCls[] = { TEXT("WALL"), TEXT("COVER"), TEXT("TRIM"), TEXT("BRIDGE"), TEXT("PIER"), TEXT("CRADLE") };
	static const TCHAR* LBStoneCls[] = { TEXT("PIER"), TEXT("CLIFF"), TEXT("CRADLE") };   // 🔴 Ric 2026-11-13: 山と台地（RIDGE1〜3）は手続き生成のまま = 岩の層を掛けない
	const bool bLBStone = IsKitBoard() && XGearLookLB::On(1024);
	int32 NLBStone = 0;
	auto InList = [](const FString& C, const TCHAR* const* L, int32 N) { for (int32 i = 0; i < N; ++i) { if (C == L[i]) { return true; } } return false; };
	// L-A コアの見せ方（ビット 256）: xgear.CCCoreLook が既定（-1）なら L-A の選んだ見せ方（XGearTuning::LA::CC::CoreLook）、ビットを切れば 0（不透明 (b)）
	const int32 CoreLookEff = (GXGearCCCoreLook >= 0) ? GXGearCCCoreLook
	                        : ((IsKitBoard() && XGearLookLA::On(XGearLookLA::Core)) ? XGearTuning::LA::CC::CoreLook : 0);
	bool bCoreTransMiss = false, bCoreHasState = false, bCoreTranslucent = false;
	float CoreStateBack = -1.f;
	FString CoreBaseName = TEXT("-");
	// 🔴 C-2N-G: 結晶の見せ方（群生 + コア + 仮の形の結晶）。既定 −1 = 18 が焼いたタグ CCK_CRYSTALLOOK_n（= 1 = (a)）。0 のときだけ前の口 xgear.CCCoreLook が効く
	// 🔴 L-B 段 1: 5 = 結晶 v2（類 CRYSTAL2・CORE2 = 自分の材を持つ）。前の類へ配る材は 0〜4 の表のまま（5 のとき前の類は隠れる = 既定のタグの材を配っておく）
	const int32 CrystalLook5 = this->CrystalLookEff();
	const int32 CrystalLookDef = CrystalLookDefTag;
	const int32 CrystalLookEff = (CrystalLook5 == 5) ? FMath::Clamp(CrystalLookDef >= 0 ? CrystalLookDef : 1, 0, 4) : CrystalLook5;
	const bool bCrystalTrans = (CrystalLookEff == 2 || CrystalLookEff == 4);
	int32 NGem = 0, NGemShown = 0, NOldShown = 0, NOld = 0;
	FString GemMatName = TEXT("-");
	bool bGemHasState = false;
	bool bGemHasHeart = false;
	float GemHeartMid = 0.f, GemHeartR = 0.f, GemHeartK = 0.f;
	const bool bSortTri = bCrystalTrans && (GXGearCCCrystalSort != 0);
	static const TCHAR* CrysSfx[] = { TEXT(""), TEXT("_A"), TEXT("_B"), TEXT("_IDO"), TEXT("_IDT") };
	int32 NCrys = 0, NCrysMiss = 0, NSortOn = 0, NCrysActors = 0;
	FString CrysMatName = TEXT("-");
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		FString Cls;
		for (const FName& T : It->Tags)
		{
			const FString TS = T.ToString();
			if (TS.StartsWith(TEXT("CCK_CLS_"))) { Cls = TS.RightChop(8); break; }
		}
		if (Cls.IsEmpty()) { continue; }
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		if (!C) { continue; }
		// 🔴 C-2N-D: 資産のインスタンス（CCK_ASSET）= 類の印・ジオメトリの色は元の類のまま / L-A の材は資産の写し M_CCK_<盤面>_A_<鍵>_LA（類の単色の _LA ではない）
		const bool bAssetActor = It->Tags.Contains(FName(TEXT("CCK_ASSET")));
		const bool bPxActor = It->Tags.Contains(FName(TEXT("CCK_PX"))) || It->Tags.Contains(FName(TEXT("CCK_PXA")));
		FString AKey;
		if (bAssetActor)
		{
			for (const FName& T : It->Tags)
			{
				const FString TS = T.ToString();
				if (TS.StartsWith(TEXT("CCK_AKEY_"))) { AKey = TS.RightChop(9); break; }
			}
		}
		TArray<TObjectPtr<UMaterialInterface>>& Orig = KitMarkOrig.FindOrAdd(C);
		if (Orig.Num() == 0)
		{
			for (int32 i = 0; i < C->GetNumMaterials(); ++i) { Orig.Add(C->GetMaterial(i)); KitOrigKeep.AddUnique(C->GetMaterial(i)); }
		}
		if (!KitSdfOrig.Contains(C)) { KitSdfOrig.Add(C, C->bAffectDistanceFieldLighting); }
		UMaterialInterface* Use = nullptr;
		if (GXGearCCKitGeom == 1 || GXGearCCKitGeom == 2)
		{
			// 類ごとの単色（色相を類の並びで散らす = 隣の類と見分けられる）/ 法線
			static const TCHAR* GeomCls[] = { TEXT("MARKER"), TEXT("ROAD"), TEXT("PLAZA"), TEXT("GRASS"), TEXT("CLIFF"), TEXT("BRIDGE"), TEXT("PIER"), TEXT("WALL"),
				TEXT("COVER"), TEXT("TRIM"), TEXT("GLOW_W"), TEXT("GLOW_A"), TEXT("GLOW_B"), TEXT("CRYSTAL"), TEXT("CORE"), TEXT("CRADLE"), TEXT("BASE_A"), TEXT("BASE_B"),
				TEXT("SUB"), TEXT("RELAY"), TEXT("RES"), TEXT("ROCK"), TEXT("RIDGE1"), TEXT("RIDGE2"), TEXT("RIDGE3"), TEXT("CLOUD"), TEXT("WATER"), TEXT("ARENA"),
				TEXT("ZONE"), TEXT("MARK"), TEXT("MARK2") };
			int32 Gi = 0;
			const FString GCls = (Cls == TEXT("RIDGE1F")) ? FString(TEXT("RIDGE1"))      // 🔴 L-C 段 C: 遠い山塊 R1 だけの類 = 元の類の色
				: (It->Tags.Contains(FName(TEXT("CCK_CRYS2"))) ? Cls.LeftChop(1) : Cls);   // L-B: 結晶 v2（CRYSTAL2・CORE2・SUB2…）= 元の類の色（型抜きが同じ色で読める）
			// 🔴 C-2P: 増築の類 = 意味の近い今の類の色で描く（色は 31 類ぶんしか無い = 並びに足すと「並びに無い類」と同じ色になる）
			FString GUse = GCls;
			if (GCls.StartsWith(TEXT("BR_"))) { GUse = TEXT("BRIDGE"); }
			else if (GCls.StartsWith(TEXT("PH_"))) { GUse = TEXT("PIER"); }
			else if (GCls == TEXT("KERB")) { GUse = TEXT("TRIM"); }
			else if (GCls.StartsWith(TEXT("ISL_")) && GCls.Contains(TEXT("_MARK"))) { GUse = TEXT("MARK"); }   // 🔴 C-4H 段 7: 段ごとの襟（ISL_SW_MARK_T2 など）も
			else if (GCls.StartsWith(TEXT("ISL_")) && GCls.Contains(TEXT("_ZONE"))) { GUse = TEXT("ZONE"); }
			else if (GCls.StartsWith(TEXT("SUBTREE_"))) { GUse = TEXT("SUB"); }   // 🔴 C-4H 段 7: サブ拠点の結晶の樹 = サブ拠点の色
			for (int32 i = 0; i < UE_ARRAY_COUNT(GeomCls); ++i) { if (GUse == GeomCls[i]) { Gi = i + 1; break; } }
			const TCHAR* GName = (GXGearCCKitGeom == 1) ? TEXT("M_CCK_GEOM_ID") : TEXT("M_CCK_GEOM_N");
			UMaterialInterface* GB = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), GName, GName));
			if (GB && GXGearCCKitGeom == 1)
			{
				// 色 = 32 区画の色相（類の番号 × 11 で散らす）・明るさ 2 段
				const float H = float((Gi * 11) % 32) / 32.f * 360.f;
				const FLinearColor Cg = FLinearColor(H, 0.85f, (Gi % 2) ? 1.f : 0.62f).HSVToLinearRGB();
				TObjectPtr<UMaterialInstanceDynamic>& MID = GeomMIDs.FindOrAdd(GUse);
				if (!MID) { MID = UMaterialInstanceDynamic::Create(GB, this); }
				MID->SetVectorParameterValue(TEXT("Col"), Cg);
				Use = MID;
				const FColor Sc = Cg.ToFColorSRGB();
				UE_LOG(LogTemp, Log, TEXT("[LA-GEOM] 類 %s = %d,%d,%d"), *Cls, Sc.R, Sc.G, Sc.B);
			}
			else
			{
				Use = GB;
			}
		}
		else if (Mark && (Want.Contains(Cls) || (bAssetActor && Want.Contains(TEXT("ASSET"))) || (bPxActor && Want.Contains(TEXT("PX")))))
		{
			// C-2N-D: "ASSET" = 資産のインスタンス全部 / "PX" = 手続き生成の仮の形全部（書き出しの差分の枚 = 置き換えた物を黄で数える）
			Use = Mark;
			++NMarked;
		}
		else if (GXGearCCMarkState > 0 && (Cls == TEXT("MARK") || Cls == TEXT("MARK2") || Cls == TEXT("ZONE")))
		{
			const bool bZone = (Cls == TEXT("ZONE"));
			const TCHAR* St = (GXGearCCMarkState == 1) ? TEXT("BLUE") : (GXGearCCMarkState == 2) ? TEXT("RED")
			                : (Cls == TEXT("MARK2")) ? TEXT("RED") : TEXT("BLUE");   // 3 = 争奪: MARK 青・MARK2 赤（床の線は青 = 片側の見本）
			Use = StateMat(St, bZone ? TEXT("ZONE") : TEXT("MARK"));
			if (Use) { ++NState; } else { ++NStateMiss; }
		}
		else if (GXGearCCIsleState > 0 && Cls.StartsWith(TEXT("ISL_")) && (Cls.Contains(TEXT("_MARK")) || Cls.Contains(TEXT("_ZONE"))))
		{
			// 🔴 C-4H 段 7: 中州の状態の色の見本（制圧の規則は C-3）。3 = 各中州をその側の色: 設計の y < 0（UE の Y > 0）= A = 青 = SW
			const bool bZone = Cls.Contains(TEXT("_ZONE"));
			const bool bBlue = (GXGearCCIsleState == 1) || (GXGearCCIsleState == 3 && C->Bounds.Origin.Y > 0.0);   // 🔴 部品の見えの範囲（GetComponentsBoundingBox の既定は当たりのある部品だけ = 当たり無しの印は空の箱）
			Use = StateMat(bBlue ? TEXT("BLUE") : TEXT("RED"), bZone ? TEXT("ZONE") : TEXT("MARK"));
			if (!Use) { ++NIsleMiss; } else if (bBlue) { ++NIsleBlue; } else { ++NIsleRed; }
		}
		else if (BoardName && Cls == TEXT("CLOUD") && IsKitBoard() && XGearLookLB::On(XGearLookLB::Atmos))
		{
			// 🔴 敵対役 1 位: 外の雲海が灯火のある面 = 縁の岩の影を受けて「平らな地面」に読めた → 無灯火の写し（18 の M_CCK_<盤面>_CLOUD_LB）
			const FString N = FString::Printf(TEXT("M_CCK_%s_CLOUD_LB"), **BoardName);
			Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (!Use) { ++NLAMiss; }
		}
		else if (BoardName && bLBStone && !bAssetActor && InList(Cls, LBStoneCls, 3))
		{
			// 🔴 L-B 段 2（ビット 1024）: 無地の橋脚 = 石積み / 無地の台地・崖 = 岩の層（18 が作った写し M_CCK_<盤面>_<類>_LBS）。切れば前の材
			const FString N = FString::Printf(TEXT("M_CCK_%s_%s_LBS"), **BoardName, *Cls);
			Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (Use) { ++NLBStone; } else { ++NLAMiss; }
		}
		else if (BoardName && bLBFloor && !bAssetActor && (InList(Cls, LAFloorCls, 3) || Cls == TEXT("BASE_A") || Cls == TEXT("BASE_B")))
		{
			// 🔴 L-B ビット 16: 床 v2（磨いた石畳 + 水たまり）= 18 が作った写し M_CCK_<盤面>_<類>_LB。切れば L-A の床（下の枝）
			const FString N = FString::Printf(TEXT("M_CCK_%s_%s_LB"), **BoardName, *Cls);
			Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (Use) { ++NLBFloor; } else { ++NLAMiss; }
		}
		else if (BoardName && ((bLAFloor && InList(Cls, LAFloorCls, 3)) || (bLAMat && InList(Cls, LAMetalCls, 6))))
		{
			const FString N = bAssetActor ? FString::Printf(TEXT("M_CCK_%s_A_%s_LA"), **BoardName, *AKey)
			                              : FString::Printf(TEXT("M_CCK_%s_%s_LA"), **BoardName, *Cls);
			Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (Use) { ++NLA; } else { ++NLAMiss; }
		}
		else if (Cls == TEXT("CRYSTAL") && BoardName && CrystalLookEff > 0)
		{
			// 🔴 C-2N-G: 群生（+ 仮の形の結晶 PX / PXD）= 18 が作った見せ方の材へ（look 1 _A / 2 _B / 3 _IDO / 4 _IDT）。0 = 元の材（C-2N-C）
			const FString N = FString::Printf(TEXT("M_CCK_%s_CRYSTAL%s"), **BoardName, CrysSfx[CrystalLookEff]);
			Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (Use) { ++NCrys; CrysMatName = N; } else { ++NCrysMiss; }
		}
		else if (Cls == TEXT("CORE") && BoardName)
		{
			// C-2N-C: コア = 状態の色を材のスカラ State へ（0 中立 = 無色 / 1 青 / 2 赤 / 3 争奪 = 2 色が脈打つ）。見せ方 = xgear.CCCoreLook（0 不透明 (b) / 1 半透明 (a)）
			// 🔴 C-2N-G: xgear.CCCrystalLook > 0 なら磨いた材（_CORE_A / _CORE_B）・計測の材（_CORE_IDO / _CORE_IDT = State なし）
			UMaterialInterface* Base = Orig.Num() > 0 ? Orig[0].Get() : nullptr;
			if (CrystalLookEff > 0)
			{
				const FString N = FString::Printf(TEXT("M_CCK_%s_CORE%s"), **BoardName, CrysSfx[CrystalLookEff]);
				UMaterialInterface* T = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
				if (T) { Base = T; } else { bCoreTransMiss = true; }
			}
			else if (CoreLookEff == 1)
			{
				const FString N = FString::Printf(TEXT("M_CCK_%s_CORE_TRANS"), **BoardName);
				UMaterialInterface* T = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
				if (T) { Base = T; } else { bCoreTransMiss = true; }
			}
			if (Base && CrystalLookEff >= 3)
			{
				// 計測の材 = State を持たない（そのまま掛ける）
				Use = Base;
				CoreBaseName = Base->GetName();
				bCoreTranslucent = (Base->GetBlendMode() == BLEND_Translucent);
				bCoreHasState = true;   // 計測の材には State が無いのが正 = 「無い」を赤にしない
				++NCore;
			}
			else if (Base)
			{
				TObjectPtr<UMaterialInstanceDynamic>& MID = CoreMIDs.FindOrAdd(Base);
				if (!MID) { MID = UMaterialInstanceDynamic::Create(Base, this); }
				MID->SetScalarParameterValue(TEXT("State"), static_cast<float>(GXGearCCMarkState));
				MID->SetScalarParameterValue(TEXT("PulseHold"), GXGearCCCorePulse);
				// 🔴 L-A ビット 256（コアの作り直し (b2)）: 面の土台を下げ・縁と芯を上げる = 内側から光る（平均の明るさは上げない）。切れば 1 = C-2N-C の (b)
				const bool bLACoreOn = IsKitBoard() && XGearLookLA::On(XGearLookLA::Core);
				MID->SetScalarParameterValue(TEXT("LABody"), bLACoreOn ? XGearLookLA::P(TEXT("CoreBody"), XGearTuning::LA::CC::CoreBodyK) : 1.f);
				MID->SetScalarParameterValue(TEXT("LARim"), bLACoreOn ? XGearLookLA::P(TEXT("CoreRim"), XGearTuning::LA::CC::CoreRimK) : 1.f);
				MID->SetScalarParameterValue(TEXT("LAHeart"), bLACoreOn ? XGearLookLA::P(TEXT("CoreHeart"), XGearTuning::LA::CC::CoreHeartK) : 1.f);
				// 🔴 「材に在る」は基の材から読む（動的な材は Set した名前を必ず持つ = 読み戻しが常に真になる = 書いたつもり）
				float BaseDef = -1.f;
				bCoreHasState = Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("State")), BaseDef)
				             && Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("PulseHold")), BaseDef);
				MID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("State")), CoreStateBack);
				CoreBaseName = Base->GetName();
				bCoreTranslucent = (Base->GetBlendMode() == BLEND_Translucent);
				Use = MID;
				++NCore;
			}
		}
		else if (Cls == TEXT("CORE2"))
		{
			// 🔴 L-B 段 1: コアの結晶 v2 = 状態の色を材のスカラ State へ（CORE と同じ口 = xgear.CCMarkState・xgear.CCCorePulse）
			if (UMaterialInterface* Base = Orig.Num() > 0 ? Orig[0].Get() : nullptr)
			{
				TObjectPtr<UMaterialInstanceDynamic>& MID = GemMIDs.FindOrAdd(Base);
				if (!MID) { MID = UMaterialInstanceDynamic::Create(Base, this); }
				MID->SetScalarParameterValue(TEXT("State"), static_cast<float>(GXGearCCMarkState));
				MID->SetScalarParameterValue(TEXT("PulseHold"), GXGearCCCorePulse);
				float BaseDef = -1.f;
				bGemHasState = Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("State")), BaseDef)
				            && Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("PulseHold")), BaseDef);
				// 🔴 C-2P: 輪の形のコア = 芯の光（状態の色）を輪の真ん中の円からの距離で配る（材 = 18 の GEM_HLSL の Heart）。
				//    輪の半径は材の既定（設計の core.ring_mid）・光の届く半径と強さは XGearTuning の既定。xgear.LBParam GemHeartMid=0 = 軸の柱（前の作り = 陰性対照）
				float DMid = 0.f;
				if (Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("HeartMid")), DMid))
				{
					GemHeartMid = XGearLookLB::P(TEXT("GemHeartMid"), DMid);
					GemHeartR = XGearLookLB::P(TEXT("GemHeartR"), XGearTuning::LB::CC::GemHeartR);
					GemHeartK = XGearLookLB::P(TEXT("GemHeartK"), XGearTuning::LB::CC::GemHeartK);
					MID->SetScalarParameterValue(TEXT("HeartMid"), GemHeartMid);
					MID->SetScalarParameterValue(TEXT("HeartR"), GemHeartR);
					MID->SetScalarParameterValue(TEXT("HeartK"), GemHeartK);
					bGemHasHeart = true;
				}
				Use = MID;
			}
		}
		else if (Cls.StartsWith(TEXT("SUBTREE_")))
		{
			// 🔴 C-4H 段 7（D-5）: サブ拠点の結晶の樹 = 状態の色の見本（xgear.CCIsleState）を体へ（CORE2 と同じ口 = 材のスカラ State・PulseHold）。
			//    中州ごとに MID（類 = 中州と段で別）。左右 = 部品の見えの範囲の Y > 0（設計の y < 0）= A = 青 = SW。状態 0 = State 0 = 18 が焼いた既定の見え
			if (UMaterialInterface* Base = Orig.Num() > 0 ? Orig[0].Get() : nullptr)
			{
				int32 St = 0;
				if (GXGearCCIsleState > 0 && GXGearCCIsleBody != 0)
				{
					const bool bBlue = (GXGearCCIsleState == 1) || (GXGearCCIsleState == 3 && C->Bounds.Origin.Y > 0.0);
					St = bBlue ? 1 : 2;
				}
				TObjectPtr<UMaterialInstanceDynamic>& MID = SubTreeMIDs.FindOrAdd(Cls);
				if (!MID || MID->Parent != Base) { MID = UMaterialInstanceDynamic::Create(Base, this); }
				MID->SetScalarParameterValue(TEXT("State"), static_cast<float>(St));
				MID->SetScalarParameterValue(TEXT("PulseHold"), GXGearCCCorePulse);
				float BaseDef = -1.f;
				if (!Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("State")), BaseDef)) { ++NTreeNoState; }
				else if (St == 1) { ++NTreeBlue; } else if (St == 2) { ++NTreeRed; } else { ++NTreeNeutral; }
				Use = MID;
			}
		}
		if (!Use) { ++NOrig; }
		for (int32 i = 0; i < Orig.Num(); ++i) { C->SetMaterial(i, Use ? Use : Orig[i].Get()); }
		const bool bGem2Actor = It->Tags.Contains(FName(TEXT("CCK_CRYS2")));
		if (It->Tags.Contains(FName(TEXT("CCK_CRYS2_CLUSTER"))))
		{
			// 🔴 L-B 段 1 続き: 結晶の群生は影を落とさない（既定）。細い錐の長い影が道を覆って暗い東の下限を 1.4 下げていた（半透明の結晶が濃い影を落とすのも合わない）。
			//    xgear.LBParam GemShadow=1 で落とす（前後の比較）。コアと標は落とす（前と同じ）
			const bool bCast = XGearLookLB::P(TEXT("GemShadow"), XGearTuning::LB::CC::GemShadow) > 0.5f;
			if (bool(C->CastShadow) != bCast) { C->SetCastShadow(bCast); }
		}
		if (bGem2Actor || It->Tags.Contains(FName(TEXT("CCK_CRYS2SRC"))) || ((Cls == TEXT("CRYSTAL") || Cls == TEXT("CORE")) && !bPxActor && !It->Tags.Contains(FName(TEXT("CCK_PXD")))))
		{
			// 🔴 L-B 段 1: 結晶の見え（v2 ↔ 前）を配る（規則 = ShowKitActor の 1 か所）。数えて印字する
			const bool bShow = ShowKitActor(*It);
			It->SetActorHiddenInGame(!bShow);
			if (bGem2Actor) { ++NGem; NGemShown += bShow ? 1 : 0; if (Orig.Num() > 0 && Orig[0]) { GemMatName = Orig[0]->GetName(); } }
			else { ++NOld; NOldShown += bShow ? 1 : 0; }
		}
		if (Cls == TEXT("CRYSTAL") || Cls == TEXT("CORE"))
		{
			// 🔴 C-2N-G: 半透明の見せ方（look 2 / 4）のとき UE の三角形ソート（部品の Sort Triangles）を入れる（xgear.CCCrystalSort 0 = 切る = 並びの順は固定）
			++NCrysActors;
			if (C->bSortTriangles != bSortTri) { C->bSortTriangles = bSortTri; C->MarkRenderStateDirty(); }
			NSortOn += C->bSortTriangles ? 1 : 0;
		}
		// 🔴 L-B ビット 2: 影のビットが入なら類の形を距離場の照明へ入れる（xgear.CCKitSDF を明示したらそちら）
		const bool bWantSdf = (GXGearCCKitSDF < 0) ? (bLBShadowM ? true : KitSdfOrig[C]) : (GXGearCCKitSDF != 0);
		if (C->bAffectDistanceFieldLighting != bWantSdf)
		{
			C->bAffectDistanceFieldLighting = bWantSdf;
			C->MarkRenderStateDirty();
		}
		(C->bAffectDistanceFieldLighting ? NSdfOn : NSdfOff) += 1;
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-COREHEART] コアの結晶 v2 の芯の光（状態の色）: %s ｜ 輪の真ん中の半径 %.1fm（0 = 軸の柱 = 前の作り）・光の届く半径 %.1fm・強さ ×%.2f ｜ xgear.LBParam GemHeartMid= / GemHeartR= / GemHeartK="),
	       bGemHasHeart ? TEXT("材に在る ✅") : TEXT("材に無い（軸の柱のまま）"), GemHeartMid, GemHeartR, GemHeartK);
	UE_LOG(LogTemp, Warning, TEXT("[CC-KITMARK] xgear.CCKitMark '%s' ｜ 印 %d 類 ｜ xgear.CCMarkState %d（0 中立 / 1 青 / 2 赤 / 3 争奪）= 状態の材 %d 類%s ｜ 元の材 %d 類 ｜ 距離場の照明 入れる %d 類 / 外す %d 類（xgear.CCKitSDF %d）｜ 印の材 %s"),
	       *GXGearCCKitMark, NMarked, GXGearCCMarkState, NState, NStateMiss > 0 ? *FString::Printf(TEXT("・🔴 材が無い %d 類（18 を建て直す）"), NStateMiss) : TEXT(""),
	       NOrig, NSdfOn, NSdfOff, GXGearCCKitSDF, Mark ? TEXT("あり") : TEXT("🔴 無い（18 を建て直す）"));
	UE_LOG(LogTemp, Warning, TEXT("[CC-ISLESTATE] xgear.CCIsleState %d（0 中立 / 1 両方青 / 2 両方赤 / 3 SW 青・NW 赤）｜ 中州の印と床の線: 青 %d・赤 %d%s ｜ 樹の体（xgear.CCIsleBody %d）: 青 %d・赤 %d・中立 %d 類%s"),
	       GXGearCCIsleState, NIsleBlue, NIsleRed, NIsleMiss > 0 ? *FString::Printf(TEXT("・🔴 状態の材が無い %d（18 を建て直す）"), NIsleMiss) : TEXT(""),
	       GXGearCCIsleBody, NTreeBlue, NTreeRed, NTreeNeutral, NTreeNoState > 0 ? *FString::Printf(TEXT("・🔴 State の無い材 %d 類"), NTreeNoState) : TEXT(""));
	// C-2N-C: コアの見せ方と状態の読み戻し（材から読む = 書いたつもりで終えない）
	UE_LOG(LogTemp, Warning, TEXT("[LA-MAT] 床 %s・材 %s ｜ 類の材の写しへ差し替えた %d 類%s ｜ コアの見せ方 %d（xgear.CCCoreLook %d・L-A のコア %s）"),
	       bLAFloor ? TEXT("入") : TEXT("切"), bLAMat ? TEXT("入") : TEXT("切"), NLA,
	       NLAMiss > 0 ? *FString::Printf(TEXT("・🔴 写しが無い %d 類（18 を建て直す）"), NLAMiss) : TEXT(""),
	       CoreLookEff, GXGearCCCoreLook, (IsKitBoard() && XGearLookLA::On(XGearLookLA::Core)) ? TEXT("入") : TEXT("切"));
	UE_LOG(LogTemp, Warning, TEXT("[CC-CORELOOK] xgear.CCCoreLook %d（0 不透明 + 縁 + 内側の光 = 案 b / 1 本物の半透明 = 案 a）｜ コア %d 体 ｜ 基の材 %s（%s）%s ｜ State 書いた %d → 動的な材 %.0f ｜ 基の材に State・PulseHold %s ｜ xgear.CCCorePulse %.2f（-1 脈打つ / 0 青の端 / 1 赤の端）"),
	       CoreLookEff, NCore, *CoreBaseName, bCoreTranslucent ? TEXT("半透明") : TEXT("不透明"),
	       bCoreTransMiss ? TEXT("・🔴 半透明の材が無い（18 を建て直す）") : TEXT(""),
	       GXGearCCMarkState, CoreStateBack, bCoreHasState ? TEXT("在る ✅") : (NCore > 0 ? TEXT("🔴 無い（18 を建て直す）") : TEXT("-")),
	       GXGearCCCorePulse);
	// 🔴 C-2N-G: 結晶の見せ方の読み戻し（配った数・材の名前・三角形ソートの数 = 書いたつもりで終えない）
	UE_LOG(LogTemp, Warning, TEXT("[LB-MAT] 床 v2（xgear.LB 16）%s = 写しへ差し替えた %d 類 ｜ 距離場の照明へ入れた類 %d / 外した類 %d（xgear.LB 2 %s・xgear.CCKitSDF %d）"),
	       bLBFloor ? TEXT("入") : TEXT("切"), NLBFloor, NSdfOn, NSdfOff, bLBShadowM ? TEXT("入") : TEXT("切"), GXGearCCKitSDF);
	UE_LOG(LogTemp, Warning, TEXT("[LB-CRYSTAL] 結晶の見せ方 %d（xgear.CCCrystalLook %d・xgear.LB の結晶のビット %s・5 = v2）｜ v2 の類 出している %d / 在る %d（材 %s・コアの State %s）｜ 前の類 出している %d / 在る %d%s"),
	       CrystalLook5, GXGearCCCrystalLook, XGearLookLB::On(XGearLookLB::Crystal) ? TEXT("入") : TEXT("切"), NGemShown, NGem, *GemMatName,
	       bGemHasState ? TEXT("在る ✅") : (NGem > 0 ? TEXT("🔴 無い") : TEXT("-")), NOldShown, NOld,
	       (CrystalLook5 == 5 && NGem == 0) ? TEXT(" ｜ 🔴 v2 の類が無い（18 を建て直す）= 結晶が 1 つも出ない") : TEXT(""));
	UE_LOG(LogTemp, Warning, TEXT("[CC-CRYSTALLOOK] xgear.CCCrystalLook %d → 有効 %d（既定のタグ %d・0 前 / 1 (a) 不透明のまま偽装 / 2 (b) 半透明 / 3 計測 不透明 / 4 計測 半透明）｜ 群生の材 %s を %d 体へ%s ｜ コアの材 %s ｜ 三角形ソート（xgear.CCCrystalSort %d）入 %d / 結晶の部品 %d"),
	       GXGearCCCrystalLook, CrystalLookEff, CrystalLookDef, *CrysMatName, NCrys,
	       NCrysMiss > 0 ? *FString::Printf(TEXT("・🔴 材が無い %d 体（18 を建て直す）"), NCrysMiss) : TEXT(""),
	       *CoreBaseName, GXGearCCCrystalSort, NSortOn, NCrysActors);
}

void AXGearCCGameMode::ApplyKitLook()
{
	UWorld* W = GetWorld();
	UDirectionalLightComponent* SunC = nullptr;
	for (TActorIterator<ADirectionalLight> It(W); It; ++It) { SunC = Cast<UDirectionalLightComponent>(It->GetLightComponent()); break; }
	USkyLightComponent* SkyC = nullptr;
	for (TActorIterator<ASkyLight> It(W); It; ++It) { SkyC = It->GetLightComponent(); break; }
	UExponentialHeightFogComponent* FogC = nullptr;
	for (TActorIterator<AExponentialHeightFog> It(W); It; ++It) { FogC = It->GetComponent(); break; }
	if (!bKitBuiltRead)
	{
		bKitBuiltRead = true;   // 最初に読んだ値 = 建てた値（以後 -1 / 空 で戻す先）
		if (SunC) { BuiltSunLux = SunC->Intensity; BuiltSunColor = SunC->GetLightColor(); BuiltSunRot = SunC->GetComponentRotation(); BuiltSunSpec = SunC->SpecularScale; }
		if (SkyC) { BuiltSkyInt = SkyC->Intensity; }
		if (FogC)
		{
			BuiltFogDensity = FogC->FogDensity;
			BuiltFogInscat = FogC->FogInscatteringLuminance;
			BuiltFogDirLum = FogC->DirectionalInscatteringLuminance;
			BuiltFogDirExp = FogC->DirectionalInscatteringExponent;
			BuiltFogDirStart = FogC->DirectionalInscatteringStartDistance;
			BuiltFogStart = FogC->StartDistance;
		}
	}
	// 🔴 L-A（docs/80 §13.5 夕暮れ）: 新盤面だけ。ビットを切った部品は建てた値へ戻す。xgear.CCKit* を明示した値はそちらが勝つ（確認部屋の口）
	const bool bLAKit = IsKitBoard();
	const bool bLASky = bLAKit && XGearLookLA::On(XGearLookLA::Sky);
	const bool bLAFar = bLAKit && XGearLookLA::On(XGearLookLA::Far);
	const bool bLAPost = bLAKit && XGearLookLA::On(XGearLookLA::Post);
	const bool bLAFloorK = bLAKit && XGearLookLA::On(XGearLookLA::Floor);
	const bool bLBLight = bLAKit && XGearLookLB::On(XGearLookLB::Light);
	const bool bLBShadow = bLAKit && XGearLookLB::On(XGearLookLB::Shadow);
	const bool bLBEmis = bLAKit && XGearLookLB::On(XGearLookLB::Emis);
	const bool bLBCrystal = bLAKit && XGearLookLB::On(XGearLookLB::Crystal);
	const float LASunEl = XGearLookLA::P(TEXT("SunEl"), XGearTuning::LA::CC::SunElevationDeg);
	if (SunC)
	{
		// 🔴 L-B ビット 1（Ric 2026-11-12・docs/80 §13.9）: 太陽 40 lx（絶対値）。太陽の色・仰角・方位は変えない（L-A のまま）
		const float WantLux = GXGearCCKitSun >= 0.f ? GXGearCCKitSun
		                    : bLBLight ? XGearLookLB::P(TEXT("SunLux"), XGearTuning::LB::CC::SunLux)
		                    : BuiltSunLux * (bLASky ? XGearLookLA::P(TEXT("SunLux"), XGearTuning::LA::CC::SunLuxMul) : 1.f);
		// 🔴 L-B ビット 2: 太陽の接地の陰（画面の空間の細い陰）
		if (BuiltSunContact < 0.f) { BuiltSunContact = SunC->ContactShadowLength; }
		const float WantContact = bLBShadow ? XGearLookLB::P(TEXT("Contact"), XGearTuning::LB::CC::ContactShadow) : BuiltSunContact;
		if (!FMath::IsNearlyEqual(SunC->ContactShadowLength, WantContact, 1e-5f)) { SunC->ContactShadowLength = WantContact; SunC->MarkRenderStateDirty(); }
		// 🔴 L-B ビット 4: 太陽の光芒（画面の空間・xgear.LBParam ShaftK・既定 0 = 無し）
		if (BuiltShaftOn < 0) { BuiltShaftOn = SunC->bEnableLightShaftBloom ? 1 : 0; BuiltShaftScale = SunC->BloomScale; }
		{
			const float ShK = (bLAKit && XGearLookLB::On(XGearLookLB::Atmos)) ? XGearLookLB::P(TEXT("ShaftK"), XGearTuning::LB::CC::ShaftK) : -1.f;
			const bool bWantShaft = ShK >= 0.f ? (ShK > 0.f) : (BuiltShaftOn == 1);
			const float WantShaft = ShK > 0.f ? ShK : BuiltShaftScale;
			if (bool(SunC->bEnableLightShaftBloom) != bWantShaft || !FMath::IsNearlyEqual(SunC->BloomScale, WantShaft, 1e-4f))
			{
				SunC->SetEnableLightShaftBloom(bWantShaft);
				SunC->SetBloomScale(WantShaft);
				if (ShK > 0.f) { SunC->SetBloomThreshold(0.35f); SunC->SetBloomMaxBrightness(3.f); }
			}
		}
		if (!FMath::IsNearlyEqual(SunC->Intensity, WantLux, 1e-3f)) { SunC->SetIntensity(WantLux); }
		// 仰角だけ動かす（9 時の方位 = 建てたヨーのまま = 陣営の写し y → −y の軸の上）
		const FRotator WantRot = bLASky ? FRotator(-LASunEl, BuiltSunRot.Yaw, BuiltSunRot.Roll) : BuiltSunRot;
		if (!SunC->GetComponentRotation().Equals(WantRot, 0.01f))
		{
			if (SunC->Mobility != EComponentMobility::Movable) { SunC->SetMobility(EComponentMobility::Movable); }
			SunC->SetWorldRotation(WantRot);
		}
		FLinearColor WantC = bLASky ? FLinearColor(XGearTuning::LA::CC::SunColorR, XGearTuning::LA::CC::SunColorG, XGearTuning::LA::CC::SunColorB) : BuiltSunColor;
		// 区切りは , : / 空白 のどれでも（-ExecCmds は , で区切るので、起動の引数では : を使う）
		static const TCHAR* Delims[] = { TEXT(","), TEXT(":"), TEXT("/"), TEXT(" ") };
		TArray<FString> Pc;
		GXGearCCKitSunRGB.ParseIntoArray(Pc, Delims, 4, true);
		if (Pc.Num() == 3) { WantC = FLinearColor(FCString::Atof(*Pc[0]), FCString::Atof(*Pc[1]), FCString::Atof(*Pc[2])); }
		SunC->SetLightColor(WantC, /*bSRGB=*/true);   // 線形の数 → 保存は sRGB の FColor（設計の表の数 = 線形）
		// 🔴 L-A §1（C-168 = 濡れた床に太陽の白い照り返し）: 太陽の specular を床のビットに付ける（切れば建てた値）。
		//    v201（XGearLook）は太陽を 0.1 秒ごとに控えの値へ戻す = 控えも書き換える（RebaseLight）
		const float WantSpec = BuiltSunSpec * (bLAFloorK ? XGearLookLA::P(TEXT("SunSpec"), XGearTuning::LA::CC::SunSpecular) : 1.f);
		if (!FMath::IsNearlyEqual(SunC->SpecularScale, WantSpec, 1e-3f))
		{
			SunC->SetSpecularScale(WantSpec);
			XGearLook::RebaseLight(SunC);
		}
	}
	if (SkyC)
	{
		const float WantS = GXGearCCKitSky >= 0.f ? GXGearCCKitSky
		                  : bLBLight ? XGearLookLB::P(TEXT("SkyLight"), XGearTuning::LB::CC::SkyLight)
		                  : BuiltSkyInt * (bLASky ? XGearLookLA::P(TEXT("SkyMul"), XGearTuning::LA::CC::SkyLightMul) : 1.f);
		if (!FMath::IsNearlyEqual(SkyC->Intensity, WantS, 1e-3f)) { SkyC->SetIntensity(WantS); }
	}
	if (FogC)
	{
		const float WantF = GXGearCCKitFog >= 0.f ? BuiltFogDensity * GXGearCCKitFog
		                  : BuiltFogDensity * (bLAFar ? XGearLookLA::P(TEXT("FogMul"), XGearTuning::LA::CC::FogDensityMul) : 1.f);
		if (!FMath::IsNearlyEqual(FogC->FogDensity, WantF, 1e-7f)) { FogC->SetFogDensity(WantF); }
		// L-A 遠景と霧: 菫の靄（遠いほど明るい）+ 太陽の側（西）の暖かい散乱
		const FLinearColor WantIn = bLAFar ? FLinearColor(XGearTuning::LA::CC::FogColorR, XGearTuning::LA::CC::FogColorG, XGearTuning::LA::CC::FogColorB) : BuiltFogInscat;
		const FLinearColor WantDir = bLAFar ? FLinearColor(XGearTuning::LA::CC::FogDirR, XGearTuning::LA::CC::FogDirG, XGearTuning::LA::CC::FogDirB) : BuiltFogDirLum;
		const float WantDirExp = bLAFar ? XGearTuning::LA::CC::FogDirExponent : BuiltFogDirExp;
		const float WantStart = (bLAFar && XGearTuning::LA::CC::FogStartM >= 0.f) ? XGearTuning::LA::CC::FogStartM * 100.f : BuiltFogStart;
		if (!FogC->FogInscatteringLuminance.Equals(WantIn, 1e-4f)) { FogC->SetFogInscatteringColor(WantIn); }
		if (!FogC->DirectionalInscatteringLuminance.Equals(WantDir, 1e-4f)) { FogC->SetDirectionalInscatteringColor(WantDir); }
		if (!FMath::IsNearlyEqual(FogC->DirectionalInscatteringExponent, WantDirExp, 1e-3f)) { FogC->SetDirectionalInscatteringExponent(WantDirExp); }
		if (!FMath::IsNearlyEqual(FogC->StartDistance, WantStart, 0.5f)) { FogC->SetStartDistance(WantStart); }
	}
	float SkyLumNow = -1.f;
	for (TActorIterator<ASkyAtmosphere> It(W); It; ++It)
	{
		if (USkyAtmosphereComponent* SA = It->GetComponent())
		{
			if (BuiltSkyLum < 0.f)
			{
				BuiltSkyLum = SA->SkyLuminanceFactor.R;   // 建てた値（灰色の倍率 = R を代表に）
				BuiltMieScale = SA->MieScatteringScale;
				BuiltMieAniso = SA->MieAnisotropy;
				BuiltMieColor = SA->MieScattering;
			}
			const float WantL = (GXGearCCKitSkyLum >= 0.f) ? BuiltSkyLum * GXGearCCKitSkyLum : BuiltSkyLum;
			// L-A 空（夕暮れ）: 東へ向かって暗く（空の明るさを菫へ寄せる）+ 西の低い太陽のまわりの暖かい暈（ミー散乱の前方の山）
			const float LumK = bLASky ? XGearLookLA::P(TEXT("SkyLum"), XGearTuning::LA::CC::SkyLumMul) : 1.f;   // 見える空の明るさ（夕暮れ = 暗く）
			const FLinearColor WantLum = bLASky ? FLinearColor(WantL * LumK * XGearTuning::LA::CC::SkyTintR, WantL * LumK * XGearTuning::LA::CC::SkyTintG, WantL * LumK * XGearTuning::LA::CC::SkyTintB, 1.f)
			                                    : FLinearColor(WantL, WantL, WantL, 1.f);
			if (!SA->SkyLuminanceFactor.Equals(WantLum, 1e-4f)) { SA->SetSkyLuminanceFactor(WantLum); }
			const float WantMie = bLASky ? BuiltMieScale * XGearLookLA::P(TEXT("MieMul"), XGearTuning::LA::CC::MieScaleMul) : BuiltMieScale;
			const float WantAni = bLASky ? XGearTuning::LA::CC::MieAnisotropy : BuiltMieAniso;
			const FLinearColor WantMieC = bLASky ? FLinearColor(XGearTuning::LA::CC::MieTintR, XGearTuning::LA::CC::MieTintG, XGearTuning::LA::CC::MieTintB) : BuiltMieColor;
			if (!FMath::IsNearlyEqual(SA->MieScatteringScale, WantMie, 1e-6f)) { SA->SetMieScatteringScale(WantMie); }
			if (!FMath::IsNearlyEqual(SA->MieAnisotropy, WantAni, 1e-4f)) { SA->SetMieAnisotropy(WantAni); }
			if (!SA->MieScattering.Equals(WantMieC, 1e-4f)) { SA->SetMieScattering(WantMieC); }
			SkyLumNow = SA->SkyLuminanceFactor.R;
		}
		break;
	}
	int32 NAtm = 0, NAtmOn = 0, NCld = 0, NCldOn = 0;
	for (TActorIterator<AActor> It(W); It; ++It)
	{
		const bool bAtm = It->IsA<ASkyAtmosphere>(), bCld = It->IsA<AVolumetricCloud>();
		if (!bAtm && !bCld) { continue; }
		if (!KitBuiltHidden.Contains(*It)) { KitBuiltHidden.Add(*It, It->IsHidden()); }   // 建てた値（18 は空の雲を隠して建てる）
		const bool bOn = (GXGearCCKitAtmos < 0) ? !KitBuiltHidden[*It] : (((GXGearCCKitAtmos >> (bAtm ? 0 : 1)) & 1) != 0);
		It->SetActorHiddenInGame(!bOn);
		TInlineComponentArray<UPrimitiveComponent*> Pr(*It);
		for (UPrimitiveComponent* C : Pr) { C->SetVisibility(bOn); }
		if (bAtm) { ++NAtm; NAtmOn += bOn ? 1 : 0; } else { ++NCld; NCldOn += bOn ? 1 : 0; }
	}
	if (SkyC && SkyC->bRealTimeCapture == false) { SkyC->RecaptureSky(); }
	// 発光の倍率: 18 が作った MPC_XGearCCKit.EmisK（建てた値 = 最初に読んだ値）× xgear.CCKitEmis
	float EmisNow = -1.f;
	if (UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")))
	{
		if (UMaterialParameterCollectionInstance* KI = W->GetParameterCollectionInstance(KM))
		{
			if (BuiltEmisK < 0.f) { KI->GetScalarParameterValue(FName(TEXT("EmisK")), BuiltEmisK); }
			KI->SetScalarParameterValue(FName(TEXT("EmisK")), (GXGearCCKitEmis >= 0.f) ? BuiltEmisK * GXGearCCKitEmis : BuiltEmisK);
			// 🔴 L-A §1（C-168）: 濡れた床の粗さの斑（L-A の床の材だけが読む = 床のビットを切れば元の材 = 効かない）
			KI->SetScalarParameterValue(FName(TEXT("LAFloorRoughLo")), XGearLookLA::P(TEXT("FloorRoughLo"), XGearTuning::LA::CC::FloorRoughLo));
			KI->SetScalarParameterValue(FName(TEXT("LAFloorRoughHi")), XGearLookLA::P(TEXT("FloorRoughHi"), XGearTuning::LA::CC::FloorRoughHi));
			KI->SetScalarParameterValue(FName(TEXT("LAFloorSunCut")), XGearLookLA::P(TEXT("FloorSunCut"), XGearTuning::LA::CC::FloorSunCut));
			// 🔴 L-B ビット 32 / 16: 発光の線の芯の倍率・床 v2 の水たまりの閾値
			KI->SetScalarParameterValue(FName(TEXT("LBLineK")), bLBEmis ? XGearLookLB::P(TEXT("LineK"), XGearTuning::LB::CC::LineK) : 1.f);
			KI->SetScalarParameterValue(FName(TEXT("LBPuddleThr")), XGearLookLB::P(TEXT("PuddleThr"), XGearTuning::LB::CC::PuddleThr));
			// 🔴 L-B 段 1 続き: 床 v2 の明るさの補い・濡れた石の暗さ / 空の層の尺・高い雲の量・星
			{
				const bool bF1 = KI->SetScalarParameterValue(FName(TEXT("LBFloorGain")), XGearLookLB::P(TEXT("FloorGain"), XGearTuning::LB::CC::FloorGain));
				KI->SetScalarParameterValue(FName(TEXT("LBWetDark")), XGearLookLB::P(TEXT("WetDark"), XGearTuning::LB::CC::WetDark));
				const bool bS1 = KI->SetScalarParameterValue(FName(TEXT("LBSkyK")), XGearLookLB::P(TEXT("SkyK"), XGearTuning::LB::CC::SkyK));
				KI->SetScalarParameterValue(FName(TEXT("LBCirrus")), XGearLookLB::P(TEXT("Cirrus"), XGearTuning::LB::CC::Cirrus));
				KI->SetScalarParameterValue(FName(TEXT("LBStarK")), XGearLookLB::P(TEXT("StarK"), XGearTuning::LB::CC::StarK));
				const FLinearColor GL3(XGearLookLB::P(TEXT("GemScat"), XGearTuning::LB::CC::GemScat), XGearLookLB::P(TEXT("GemGlitSpread"), XGearTuning::LB::CC::GemGlitSpread),
				                       XGearLookLB::P(TEXT("GemGlitLobe"), XGearTuning::LB::CC::GemGlitLobe), XGearLookLB::P(TEXT("GemRim"), XGearTuning::LB::CC::GemRim));
				const bool bG6 = KI->SetVectorParameterValue(FName(TEXT("GemLo3")), GL3);
				// 🔴 Ric 2026-11-13（docs/80 §13.12）: 上限（濃淡 1）の材の値 = 中の濃さ・層のコントラスト・彩度・乳白（下限は GemLo のまま）
				const FLinearColor GHi(XGearLookLB::P(TEXT("GemDensHi"), XGearTuning::LB::CC::GemDensHi), XGearLookLB::P(TEXT("GemLayerHi"), XGearTuning::LB::CC::GemLayerHi),
				                       XGearLookLB::P(TEXT("GemSatHi"), XGearTuning::LB::CC::GemSatHi), XGearLookLB::P(TEXT("GemMilkHi"), XGearTuning::LB::CC::GemMilkHi));
				const bool bG7 = KI->SetVectorParameterValue(FName(TEXT("GemHi")), GHi);
				UE_LOG(LogTemp, Warning, TEXT("[LB-GEM] 上限の材の値: 中の濃さ %.2f・層のコントラスト %.2f・彩度 %.2f・乳白 %.2f ｜ 縁の光 %.2f%s"), GHi.R, GHi.G, GHi.B, GHi.A, GL3.A,
				       bG7 ? TEXT("") : TEXT(" ｜ 🔴 MPC に GemHi が無い（18 を建て直す）"));
				// 🔴 L-B 段 2: 資産の上の層（ビット 512 = 埃の量）/ 桁の側面の石積み（ビット 1024）
				const float DustNow = (bLAKit && XGearLookLB::On(512)) ? XGearLookLB::P(TEXT("Dust"), XGearTuning::LB::CC::Dust) : 0.f;
				const bool bD1 = KI->SetScalarParameterValue(FName(TEXT("LBDust")), DustNow);
				const bool bD2 = KI->SetScalarParameterValue(FName(TEXT("LBStone")), (bLAKit && XGearLookLB::On(1024)) ? 1.f : 0.f);
				KI->SetScalarParameterValue(FName(TEXT("LBFloorGrain")), XGearLookLB::P(TEXT("FloorGrain"), XGearTuning::LB::CC::FloorGrain));
				UE_LOG(LogTemp, Warning, TEXT("[LB-STAGE2] 資産の上の層（埃）%.2f・桁の側面の石積み %s%s"), DustNow, (bLAKit && XGearLookLB::On(1024)) ? TEXT("入") : TEXT("切"),
				       (bD1 && bD2) ? TEXT("") : TEXT(" ｜ 🔴 MPC に LBDust / LBStone が無い（18 を建て直す）"));
				float FG = -1.f, WD = -1.f, SK = -1.f;
				KI->GetScalarParameterValue(FName(TEXT("LBFloorGain")), FG);
				KI->GetScalarParameterValue(FName(TEXT("LBWetDark")), WD);
				KI->GetScalarParameterValue(FName(TEXT("LBSkyK")), SK);
				UE_LOG(LogTemp, Warning, TEXT("[LB-MPC] 床 v2 の明るさ × %.3f・濡れた石 %.3f ｜ 空の層の尺 %.2f ｜ 結晶: 中の散乱 %.3f・きらめきの広がり %.3f rad・芯の幅 %.2f°%s"),
				       FG, WD, SK, GL3.R, GL3.G, GL3.B, (bF1 && bS1 && bG6) ? TEXT("") : TEXT(" ｜ 🔴 MPC に LBFloorGain / LBSkyK / GemLo3 が無い（18 を建て直す）"));
			}
			// 🔴 L-B 段 1（結晶 v2）: 結晶の材が読む太陽の向き（盤面の座標 = (x, −y, z)・太陽へ向かう単位）と色（最大 = 1）・部品の値（xgear.LBParam Gem*）
			{
				namespace LBC = XGearTuning::LB::CC;
				FLinearColor GD(0.f, 0.f, 1.f, 0.f), GC(1.f, 1.f, 1.f, 1.f);
				if (SunC)
				{
					const FVector Fw = SunC->GetComponentRotation().Vector();   // 光の進む向き（UE）
					GD = FLinearColor(float(-Fw.X), float(Fw.Y), float(-Fw.Z), 0.f);
					const FLinearColor SCl = SunC->GetLightColor();
					const float Mx = FMath::Max3(SCl.R, SCl.G, SCl.B);
					if (Mx > 1e-4f) { GC = FLinearColor(SCl.R / Mx, SCl.G / Mx, SCl.B / Mx, 1.f); }
				}
				const FLinearColor GP(XGearLookLB::P(TEXT("GemBounce"), LBC::GemBounce), XGearLookLB::P(TEXT("GemGlitter"), LBC::GemGlitter),
				                      XGearLookLB::P(TEXT("GemEnv"), LBC::GemEnv), XGearLookLB::P(TEXT("GemDebug"), 0.f));
				const FLinearColor GP2(XGearLookLB::P(TEXT("GemGain"), LBC::GemGain), XGearLookLB::P(TEXT("GemVeil"), LBC::GemVeil),
				                       XGearLookLB::P(TEXT("GemSurf"), LBC::GemSurf), XGearLookLB::P(TEXT("GemCore"), LBC::GemCore));
				const bool bG0 = KI->SetVectorParameterValue(FName(TEXT("GemSunDir")), GD);
				const bool bG1 = KI->SetVectorParameterValue(FName(TEXT("GemSunCol")), GC);
				const bool bG2 = KI->SetVectorParameterValue(FName(TEXT("GemPar")), GP);
				const bool bG3 = KI->SetVectorParameterValue(FName(TEXT("GemPar2")), GP2);
				// 中の濃淡の下限の材の値（上限 = 1）。GemRich = 全部の結晶を同じ濃淡に（−1 = 面の表の値 = 場所で決まる）= 上限と下限を同じ光で並べる框の口
				const FLinearColor GL(XGearLookLB::P(TEXT("GemDensLo"), LBC::GemDensLo), XGearLookLB::P(TEXT("GemLayerLo"), LBC::GemLayerLo),
				                      XGearLookLB::P(TEXT("GemSatLo"), LBC::GemSatLo), XGearLookLB::P(TEXT("GemMilkLo"), LBC::GemMilkLo));
				const FLinearColor GL2(XGearLookLB::P(TEXT("GemGlossLo"), LBC::GemGlossLo), XGearLookLB::P(TEXT("GemGlitLo"), LBC::GemGlitLo),
				                       XGearLookLB::P(TEXT("GemRich"), -1.f), XGearLookLB::P(TEXT("GemGainLo"), LBC::GemGainLo));
				const bool bG4 = KI->SetVectorParameterValue(FName(TEXT("GemLo")), GL);
				const bool bG5 = KI->SetVectorParameterValue(FName(TEXT("GemLo2")), GL2);
				UE_LOG(LogTemp, Warning, TEXT("[LB-GEM] 中の濃淡の下限の材の値: 中の濃さ %.2f・層のコントラスト %.2f・彩度 %.2f・乳白 %.2f・表の反射の明暗 %.2f・きらめき %.2f ｜ 濃淡の強制 %.2f（−1 = 場所で決まる値）%s"),
				       GL.R, GL.G, GL.B, GL.A, GL2.R, GL2.G, GL2.B, (bG4 && bG5) ? TEXT("") : TEXT(" ｜ 🔴 MPC に GemLo が無い（18 を建て直す）"));
				FLinearColor RD, RP, RP2;
				KI->GetVectorParameterValue(FName(TEXT("GemSunDir")), RD);
				KI->GetVectorParameterValue(FName(TEXT("GemPar")), RP);
				KI->GetVectorParameterValue(FName(TEXT("GemPar2")), RP2);
				UE_LOG(LogTemp, Warning, TEXT("[LB-GEM] 結晶 v2 の材の値（MPC から読み戻し）: 太陽の向き 盤面 (%.3f, %.3f, %.3f)・色 (%.3f, %.3f, %.3f) ｜ 折り返し %.0f・きらめき %.0f・明暗のある環境 %.0f・検査 %.0f ｜ 尺 %.3f・割れ目 %.0f・横筋と面取り %.0f・芯 %.2f%s"),
				       RD.R, RD.G, RD.B, GC.R, GC.G, GC.B, RP.R, RP.G, RP.B, RP.A, RP2.R, RP2.G, RP2.B, RP2.A,
				       (bG0 && bG1 && bG2 && bG3) ? TEXT("") : TEXT(" ｜ 🔴 MPC に Gem* が無い（18 を建て直す）"));
			}
			// 🔴 C-2N-D: 縁の岩の苔の強さ（xgear.CCKitMoss "sat,val"・空 = 18 が MPC に書いた材の表の MOSS の既定）
			{
				float MS = -1.f, MV = -1.f, MX = -1.f, RT = -1.f;
				if (const FCollectionScalarParameter* P0 = KM->GetScalarParameterByName(FName(TEXT("MossSat")))) { MS = P0->DefaultValue; }
				if (const FCollectionScalarParameter* P1 = KM->GetScalarParameterByName(FName(TEXT("MossVal")))) { MV = P1->DefaultValue; }
				if (const FCollectionScalarParameter* P2 = KM->GetScalarParameterByName(FName(TEXT("MossMix")))) { MX = P2->DefaultValue; }
				if (const FCollectionScalarParameter* P3 = KM->GetScalarParameterByName(FName(TEXT("RockTint")))) { RT = P3->DefaultValue; }
				const float MS0 = MS, MV0 = MV, MX0 = MX, RT0 = RT;
				TArray<FString> MP;
				static const TCHAR* MossDelims[] = { TEXT(","), TEXT(":") };   // ":" = ready の --exec-extra は "," で区切る（L-A の LAParam と同じ作法）
				GXGearCCKitMoss.ParseIntoArray(MP, MossDelims, 2, true);
				if (MP.Num() >= 2) { MS = FCString::Atof(*MP[0]); MV = FCString::Atof(*MP[1]); }
				if (MP.Num() >= 3) { MX = FCString::Atof(*MP[2]); }   // 3 つ目 = 落とす量（0 = 資産の苔のまま = 前）
				if (MP.Num() >= 4) { RT = FCString::Atof(*MP[3]); }   // 4 つ目 = 岩を表の色相で塗る量（0 = 資産の色のまま = 前）
				// 🔴 C-2N-E（C-176）: 5〜7 つ目 = 苔の目標の色（線形 r,g,b）= 色相を A/B で動かす（輝度で正規化して MossTint へ）。空 = 材の表 MOSS.base
				FLinearColor TintNow = FLinearColor(-1.f, -1.f, -1.f, 1.f);
				if (MP.Num() >= 7)
				{
					const float TR = FCString::Atof(*MP[4]), TG = FCString::Atof(*MP[5]), TB = FCString::Atof(*MP[6]);
					const float TL = 0.2126f * TR + 0.7152f * TG + 0.0722f * TB;
					if (TL > 1e-4f) { TintNow = FLinearColor(TR / TL, TG / TL, TB / TL, 1.f); }
				}
				if (TintNow.R >= 0.f) { KI->SetVectorParameterValue(FName(TEXT("MossTint")), TintNow); }
				else if (const FCollectionVectorParameter* PV = KM->GetVectorParameterByName(FName(TEXT("MossTint")))) { KI->SetVectorParameterValue(FName(TEXT("MossTint")), PV->DefaultValue); }
				if (MS >= 0.f) { KI->SetScalarParameterValue(FName(TEXT("MossSat")), MS); }
				if (MV >= 0.f) { KI->SetScalarParameterValue(FName(TEXT("MossVal")), MV); }
				if (MX >= 0.f) { KI->SetScalarParameterValue(FName(TEXT("MossMix")), MX); }
				if (RT >= 0.f) { KI->SetScalarParameterValue(FName(TEXT("RockTint")), RT); }
				float MSb = -1.f, MVb = -1.f, MXb = -1.f, RTb = -1.f;
				KI->GetScalarParameterValue(FName(TEXT("MossSat")), MSb);
				KI->GetScalarParameterValue(FName(TEXT("MossVal")), MVb);
				KI->GetScalarParameterValue(FName(TEXT("MossMix")), MXb);
				KI->GetScalarParameterValue(FName(TEXT("RockTint")), RTb);
				UE_LOG(LogTemp, Warning, TEXT("[CC-KITMOSS] xgear.CCKitMoss '%s' ｜ 苔の彩度の残り %.3f・明るさ %.3f・落とす量 %.3f・岩を表の色相で %.3f（材の表の既定 %.3f・%.3f・%.3f・%.3f%s）"),
				       *GXGearCCKitMoss, MSb, MVb, MXb, RTb, MS0, MV0, MX0, RT0,
				       (MS0 < 0.f || MV0 < 0.f || MX0 < 0.f || RT0 < 0.f) ? TEXT("・🔴 MPC に MossSat / MossVal / MossMix / RockTint が無い = 18 を建て直す") : TEXT(""));
			}
			KI->GetScalarParameterValue(FName(TEXT("EmisK")), EmisNow);
		}
	}
	// 露出: 盤面の境界なしの後処理（18 が置いた手動露出の PPV）の AutoExposureBias
	float EVNow = -99.f;
	int32 NPpv = 0;
	for (TActorIterator<APostProcessVolume> It(W); It; ++It)
	{
		if (!It->bUnbound || !It->Settings.bOverride_AutoExposureBias) { continue; }
		if (BuiltEV < -98.f) { BuiltEV = It->Settings.AutoExposureBias; }
		// L-A: 後処理（ビット 1）の露出 + 夕暮れの太陽（ビット 128）の露出の補い = 建てた値に足す段数。xgear.CCKitEV を明示したらそちらが勝つ
		It->Settings.AutoExposureBias = (GXGearCCKitEV > -98.f) ? GXGearCCKitEV
		    : bLBLight ? XGearLookLB::P(TEXT("EV"), XGearTuning::LB::CC::ExposureEV)      // 🔴 L-B ビット 1: 露出 −0.75（絶対値・Ric 2026-11-12）
		    : BuiltEV + (bLAPost ? XGearLookLA::P(TEXT("ExpEV"), XGearTuning::LA::CC::ExpEVDelta) : 0.f)
		              + (bLASky ? XGearLookLA::P(TEXT("SkyEV"), XGearTuning::LA::CC::SkyExpEV) : 0.f);
		EVNow = It->Settings.AutoExposureBias;
		++NPpv;
	}
	// 🔴 批評 1 回目（S・3 体「桁の下の橋脚に輪郭がぎざぎざの真っ黒な斑」）= 距離場の陰が粗い距離場で黒くつぶれる所。空の光の遮蔽の下限を上げる（距離場の陰は入れたまま）
	if (SkyC)
	{
		if (BuiltSkyMinOcc < 0.f) { BuiltSkyMinOcc = SkyC->MinOcclusion; }
		const float WantMinOcc = bLBShadow ? XGearLookLB::P(TEXT("AOMin"), XGearTuning::LB::CC::AOMin) : BuiltSkyMinOcc;
		if (!FMath::IsNearlyEqual(SkyC->MinOcclusion, WantMinOcc, 1e-4f)) { SkyC->SetMinOcclusion(WantMinOcc); }
	}
	// 🔴 L-B の灯（18 が置いた影なしの点光・既定 = 消灯）: 結晶の根の灯 = ビット 64 / コアの染める灯 = ビット 32（状態の色）
	{
		int32 NRoot = 0, NRootOn = 0, NCoreL = 0, NCoreOn = 0;
		static const FLinearColor StateCol[4] = { FLinearColor(0.88f, 0.90f, 0.94f), FLinearColor(0.10f, 0.35f, 1.0f), FLinearColor(1.0f, 0.10f, 0.25f), FLinearColor(0.75f, 0.45f, 0.95f) };
		for (TActorIterator<APointLight> It(W); It; ++It)
		{
			const bool bRoot = It->Tags.Contains(FName(TEXT("CCK_LB_ROOTLIGHT"))), bCoreL = It->Tags.Contains(FName(TEXT("CCK_LB_CORELIGHT")));
			if (!bRoot && !bCoreL) { continue; }
			ULightComponent* LC = It->GetLightComponent();
			if (!LC) { continue; }
			if (!LBLightBuilt.Contains(LC)) { LBLightBuilt.Add(LC, LC->Intensity); }
			const bool bOn = bRoot ? bLBCrystal : bLBEmis;
			const float K = bRoot ? XGearLookLB::P(TEXT("RootLightK"), XGearTuning::LB::CC::RootLightK) : XGearLookLB::P(TEXT("CoreLightK"), XGearTuning::LB::CC::CoreLightK);
			LC->SetVisibility(bOn && K > 0.f);
			LC->SetIntensity(LBLightBuilt[LC] * K);
			if (bCoreL) { LC->SetLightColor(StateCol[FMath::Clamp(GXGearCCMarkState, 0, 3)], /*bSRGB=*/true); }
			if (bRoot) { ++NRoot; NRootOn += LC->IsVisible() ? 1 : 0; } else { ++NCoreL; NCoreOn += LC->IsVisible() ? 1 : 0; }
		}
		UE_LOG(LogTemp, Warning, TEXT("[LB-LIGHTS] 結晶の根の灯 点灯 %d / 在る %d ｜ コアの染める灯 点灯 %d / 在る %d（状態 %d）｜ 太陽の接地の陰 %.3f（建てた値 %.3f）"),
		       NRootOn, NRoot, NCoreOn, NCoreL, GXGearCCMarkState, SunC ? SunC->ContactShadowLength : -1.f, BuiltSunContact);
	}
	const FLinearColor SC = SunC ? SunC->GetLightColor() : FLinearColor::Black;
	// 🔴 読み戻しで印字する（「切った」と書いて実は効いていないを作らない）
	UE_LOG(LogTemp, Warning, TEXT("[CC-KITLOOK] 太陽 %.2f lx（建てた値 %.2f）色 線形 %.3f,%.3f,%.3f（建てた値 %.3f,%.3f,%.3f）｜ 空の光 %.2f（建てた値 %.2f）｜ 霧の密度 %.6f（建てた値 %.6f）｜ 大気 %d/%d・雲 %d/%d（出している/在る）｜ 露出 EV %.2f（建てた値 %.2f・後処理 %d）｜ 発光の尺 EmisK %.3f（建てた値 %.3f）｜ 空の明るさ %.2f（建てた値 %.2f）｜ xgear.CCKitSun %.2f・SunRGB '%s'・Sky %.2f・Fog %.2f・Atmos %d・EV %.2f・Emis %.2f"),
	       SunC ? SunC->Intensity : -1.f, BuiltSunLux, SC.R, SC.G, SC.B, BuiltSunColor.R, BuiltSunColor.G, BuiltSunColor.B,
	       SkyC ? SkyC->Intensity : -1.f, BuiltSkyInt, FogC ? FogC->FogDensity : -1.f, BuiltFogDensity, NAtmOn, NAtm, NCldOn, NCld,
	       EVNow, BuiltEV, NPpv, EmisNow, BuiltEmisK, SkyLumNow, BuiltSkyLum, GXGearCCKitSun, *GXGearCCKitSunRGB, GXGearCCKitSky, GXGearCCKitFog, GXGearCCKitAtmos, GXGearCCKitEV, GXGearCCKitEmis);
	{
		// 🔴 L-A の読み戻し（部品から読む = 書いたつもりで終えない）
		const FRotator SR = SunC ? SunC->GetComponentRotation() : FRotator::ZeroRotator;
		FString Atm = TEXT("大気 無し");
		for (TActorIterator<ASkyAtmosphere> It(W); It; ++It)
		{
			if (const USkyAtmosphereComponent* SA = It->GetComponent())
			{
				Atm = FString::Printf(TEXT("空の明るさ %.2f,%.2f,%.2f・ミー散乱 ×%.4f（建てた値 %.4f）偏り %.2f（建てた値 %.2f）色 %.2f,%.2f,%.2f"),
				                      SA->SkyLuminanceFactor.R, SA->SkyLuminanceFactor.G, SA->SkyLuminanceFactor.B, SA->MieScatteringScale, BuiltMieScale,
				                      SA->MieAnisotropy, BuiltMieAniso, SA->MieScattering.R, SA->MieScattering.G, SA->MieScattering.B);
			}
			break;
		}
		float RLo = -1.f, RHi = -1.f, RCut = -1.f;
		if (UMaterialParameterCollection* KM2 = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")))
		{
			if (UMaterialParameterCollectionInstance* KI2 = W->GetParameterCollectionInstance(KM2))
			{
				KI2->GetScalarParameterValue(FName(TEXT("LAFloorRoughLo")), RLo);
				KI2->GetScalarParameterValue(FName(TEXT("LAFloorRoughHi")), RHi);
				KI2->GetScalarParameterValue(FName(TEXT("LAFloorSunCut")), RCut);
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[LA-C168] 床 %s ｜ 太陽の specular %.3f（建てた値 %.3f）｜ 床の粗さの斑 %.3f〜%.3f ｜ 床の太陽の鏡の向きの specular × %.3f（MPC から読み戻し）"),
		       bLAFloorK ? TEXT("入") : TEXT("切"), SunC ? SunC->SpecularScale : -1.f, BuiltSunSpec, RLo, RHi, RCut);
		UE_LOG(LogTemp, Warning, TEXT("[LA-SKY] 盤面 %s ｜ 空と太陽 %s・遠景と霧 %s・後処理 %s ｜ 太陽 仰角 %.1f°・ヨー %.1f°（建てた値 仰角 %.1f°・ヨー %.1f°）%s ｜ 太陽 %.2f lx・空の光 %.2f ｜ %s ｜ 霧 密度 %.6f・色 %.2f,%.2f,%.2f・太陽側 %.2f,%.2f,%.2f（指数 %.1f）・始まり %.0fm ｜ 露出 EV %.2f"),
		       bLAKit ? TEXT("新盤面（L-A を掛ける）") : TEXT("盤面 A（掛けない）"), bLASky ? TEXT("入") : TEXT("切"), bLAFar ? TEXT("入") : TEXT("切"), bLAPost ? TEXT("入") : TEXT("切"),
		       -SR.Pitch, SR.Yaw, -BuiltSunRot.Pitch, BuiltSunRot.Yaw, (SunC && SunC->Mobility == EComponentMobility::Movable) ? TEXT("") : TEXT("（🔴 動かせない灯 = 仰角が効かない）"),
		       SunC ? SunC->Intensity : -1.f, SkyC ? SkyC->Intensity : -1.f, *Atm, FogC ? FogC->FogDensity : -1.f,
		       FogC ? FogC->FogInscatteringLuminance.R : -1.f, FogC ? FogC->FogInscatteringLuminance.G : -1.f, FogC ? FogC->FogInscatteringLuminance.B : -1.f,
		       FogC ? FogC->DirectionalInscatteringLuminance.R : -1.f, FogC ? FogC->DirectionalInscatteringLuminance.G : -1.f, FogC ? FogC->DirectionalInscatteringLuminance.B : -1.f,
		       FogC ? FogC->DirectionalInscatteringExponent : -1.f, FogC ? FogC->StartDistance / 100.f : -1.f, EVNow);
	}
}

void AXGearCCGameMode::ApplyCoreScale()
{
	// 軸 = 盤面の中心・闘技場の床の高さ（param arena_z が無ければ -5.9m = C-2N-C の闘技場の床）
	const FString* AZ = Params.Find(TEXT("arena_z"));
	const float PivotZ = (AZ ? FCString::Atof(**AZ) : -5.9f) * M2Cm;
	const FVector Pivot(0.f, 0.f, PivotZ);
	const float S = FMath::Max(0.05f, GXGearCCCoreScale);
	int32 N = 0;
	FString Names;
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		FString Cls;
		for (const FName& T : It->Tags)
		{
			const FString TS = T.ToString();
			if (TS.StartsWith(TEXT("CCK_CLS_"))) { Cls = TS.RightChop(8); break; }
		}
		if (Cls != TEXT("CORE") && Cls != TEXT("CRADLE") && Cls != TEXT("MARK") && Cls != TEXT("MARK2")) { continue; }
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		if (C && C->Mobility != EComponentMobility::Movable) { C->SetMobility(EComponentMobility::Movable); }
		// 建てた位置は (0,0,0)・縮尺 1（形は世界の座標で焼いてある）= 軸のまわりの縮め = 位置 Pivot × (1 − S)
		It->SetActorScale3D(FVector(S));
		It->SetActorLocation(Pivot * (1.f - S));
		++N;
		Names += Cls + TEXT(" ");
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-CORESCALE] xgear.CCCoreScale %.3f ｜ 縮めた %d 体（%s）｜ 軸 = 中心・高さ %.2fm ｜ 🔴 測る口（製品は設計の R_FOOT で建てる）"),
	       S, N, *Names, PivotZ / M2Cm);
}

bool AXGearCCGameMode::IsKitBoard() const
{
	const FString* Bd = Params.Find(TEXT("builder"));
	return Bd && *Bd == TEXT("kit");
}

void AXGearCCGameMode::ApplyLightSpecs(const TCHAR* Why)
{
	// 配る: 道標の灯（レベルの PointLight・タグ CC_LAMP）/ サブ拠点・中継・コア（SiteLights）。拠点の灯は触らない（3b を運ぶ）
	auto Put = [](ULightComponent* Lc, float V)
	{
		if (!Lc) { return; }
		Lc->SetSpecularScale(V);
		XGearLook::RebaseLight(Lc);   // 🔴 控えも書き換える（しないと XGearLook が 0.1 秒で戻す）
	};
	for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
	{
		if (It->Tags.Contains(FName(TEXT("CC_LAMP")))) { Put(It->GetLightComponent(), LampSpec()); }
	}
	for (int32 i = 0; i < SiteLights.Num(); ++i)
	{
		if (!SiteLights[i]) { continue; }
		const FString& K = SiteLightKinds[i];
		if (K == TEXT("site")) { Put(SiteLights[i]->GetLightComponent(), SiteSpec()); }
		else if (K == TEXT("core")) { Put(SiteLights[i]->GetLightComponent(), CoreSpec()); }
	}
	// 🔴 読み戻し（主張ではなく部品の値）: 種類ごとの数と SpecularScale の最小〜最大・強さ
	struct FAgg { int32 N = 0; float SMin = 99.f, SMax = -1.f, Cd = 0.f; };
	FAgg Lamp, Site, Core, Base;
	auto Add = [](FAgg& A, const ULightComponent* Lc)
	{
		if (!Lc) { return; }
		++A.N; A.SMin = FMath::Min(A.SMin, Lc->SpecularScale); A.SMax = FMath::Max(A.SMax, Lc->SpecularScale); A.Cd = FMath::Max(A.Cd, Lc->Intensity);
	};
	for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
	{
		if (It->Tags.Contains(FName(TEXT("CC_LAMP")))) { Add(Lamp, It->GetLightComponent()); }
	}
	for (int32 i = 0; i < SiteLights.Num(); ++i)
	{
		if (!SiteLights[i]) { continue; }
		const FString& K = SiteLightKinds[i];
		Add(K == TEXT("site") ? Site : (K == TEXT("core") ? Core : Base), SiteLights[i]->GetLightComponent());
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-LIGHTS] %s ｜ 道標 %d 灯 spec %.2f〜%.2f・%.0fcd ｜ サブ拠点・中継 %d 灯 spec %.2f〜%.2f・%.0fcd ｜ コア %d 灯 spec %.2f・%.0fcd ｜ 拠点 %d 灯 spec %.2f〜%.2f・%.0fcd（触らない）%s"),
	       Why, Lamp.N, Lamp.SMin, Lamp.SMax, Lamp.Cd, Site.N, Site.SMin, Site.SMax, Site.Cd, Core.N, Core.SMax, Core.Cd,
	       Base.N, Base.SMin, Base.SMax, Base.Cd, Lamp.N == 0 ? TEXT(" ｜ 🔴 道標の灯が 0（タグ CC_LAMP が無い = 17 を建て直す）") : TEXT(""));
}

void AXGearCCGameMode::ApplyFloorLook(int32 Look)
{
	if (Look < 0) { return; }   // 建てたまま
	const TCHAR* Path = (Look == 0) ? TEXT("/Game/XGear/CC/Materials/M_CC_Floor.M_CC_Floor") : TEXT("/Game/XGear/CC/Materials/M_CC_FloorV2.M_CC_FloorV2");
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, Path);
	int32 N = 0;
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		if (!It->Tags.Contains(FName(TEXT("CC_FLOOR")))) { continue; }
		if (M) { It->GetStaticMeshComponent()->SetMaterial(0, M); }
		++N;
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-FLOOR] xgear.CCFloorLook %d → %s ｜ 床 %d 枚%s"), Look, Path, N,
	       M ? TEXT("") : TEXT(" ｜ 🔴 材をロードできない"));
}

int32 AXGearCCGameMode::AbStateCount() const
{
	TArray<FString> States;
	GXGearCCFrameABCmdB.ParseIntoArray(States, TEXT("||"), true);
	return FMath::Max(1, States.Num());
}

void AXGearCCGameMode::RunAbCmds(bool bA, int32 BState)
{
	// C-2N-B: B は || で複数の状態（A → B1 → B2 … → A2）。B の各状態の前に A を流す = 状態どうしが混ざらない（切り分けは 1 つずつ）
	TArray<FString> States;
	GXGearCCFrameABCmdB.ParseIntoArray(States, TEXT("||"), true);
	const FString SrcB = States.Num() > 0 ? States[FMath::Clamp(BState, 0, States.Num() - 1)] : FString();
	auto Run = [this](const FString& Src)
	{
		TArray<FString> Cmds;
		Src.ParseIntoArray(Cmds, TEXT("|"), true);
		for (FString C : Cmds)
		{
			C.TrimStartAndEndInline();
			if (!C.IsEmpty() && GEngine) { GEngine->Exec(GetWorld(), *C); }
		}
	};
	Run(GXGearCCFrameABCmdA);
	if (!bA) { Run(SrcB); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-FRAME] A/B → %s: %s"), bA ? TEXT("A") : *FString::Printf(TEXT("B%d"), BState + 1),
	       bA ? *GXGearCCFrameABCmdA : *SrcB);
}

// ════ 確認部屋のキー（部屋で Ric が切り替える。cvar と同じものを押せるようにしただけ）════
// 🔴 C-4H 段 3: 落とし口の置き場の座標（H キー・行列の hkey が使う）。中点 = 同じ橋の 2 つの口の中点（採取台の中線）・外向き UOut・横 W（口の側）
static bool CCHatchFrame(int32 H, FVector2D& C, FVector2D& UOut, FVector2D& W, float& AM, float& LH, float& ZTop)
{
	float ZFloor = 0.f, Size = 0.f;
	if (!XGearCCExt::GetHatch(H, C, ZTop, ZFloor, Size)) { return false; }
	auto BridgeOf = [](int32 I) { const FString N = XGearCCExt::HatchName(I); int32 Hs = INDEX_NONE; N.FindChar(TEXT('#'), Hs); return (Hs == INDEX_NONE) ? N : N.Left(Hs); };
	FVector2D M = C;
	for (int32 K = 0; K < XGearCCExt::NumHatches(); ++K)
	{
		if (K == H || BridgeOf(K) != BridgeOf(H)) { continue; }
		FVector2D C2; float A1, A2, A3;
		XGearCCExt::GetHatch(K, C2, A1, A2, A3);
		M = (C + C2) * 0.5f;
		break;
	}
	AM = M.Size();
	UOut = M / FMath::Max(AM, 1.f);
	W = C - M;
	LH = W.Size();
	W = (LH > 0.1f) ? W / LH : FVector2D(-UOut.Y, UOut.X);
	return true;
}
// H キーの置き場 = 葉の車線（横 2.5m）・コアから 40m・台へ向く
static bool CCHatchKeySpot(int32 H, FVector2D& OutP, float& OutYaw, float& OutZ)
{
	FVector2D C, U, W; float AM = 0.f, LH = 0.f, ZTop = 0.f;
	if (!CCHatchFrame(H, C, U, W, AM, LH, ZTop)) { return false; }
	OutP = U * 40.f + W * 2.5f;
	const FVector2D Look = U * 31.f + W * 2.5f;
	OutYaw = FMath::RadiansToDegrees(FMath::Atan2(Look.Y - OutP.Y, Look.X - OutP.X));
	OutZ = ZTop - (40.f - AM) * 0.0667f;
	return true;
}

void AXGearCCGameMode::TickPracticeKeys(float Dt)
{
	// 🔴 段 3: H キーの置き直し（橋が倒れた姿へ配られるのを待ってから置く）
	if (HatchKeyPend >= 0)
	{
		HatchKeyPendT -= Dt;
		if (HatchKeyPendT <= 0.f)
		{
			FVector2D Sp; float Yw = 0.f, Zh = 0.f;
			AXGearCCPawn* Me = PlayerPawn();
			if (Me && CCHatchKeySpot(HatchKeyPend, Sp, Yw, Zh))
			{
				Me->PlaceAtLevel(Sp, Yw, Zh);
				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] H 落とし口の練習: %s の手前（葉の車線・コアから 40m・台へ向く）へ置いた = (%.1f, %.1f) 高さ %.2fm ｜ 可動橋 = 倒れた姿"),
				       *XGearCCExt::HatchName(HatchKeyPend), Sp.X, Sp.Y, Me->GetActorLocation().Z / M2Cm);
			}
			HatchKeyPend = -1;
		}
	}
	XGEAR_GT_SCOPE("CCGameMode.TickPracticeKeys");
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || (RigStep >= 0 && RigStep != 7 && RigStep != 17))   // 計測リグの間は読まない。段 7（実キーの経路）と 🔴 段 17（行列の H キー）だけは読む
	{
		return;
	}
	if (ShellActor && !ShellActor->IsPracticeLive())
	{
		return;
	}
	// 🔴 C-4H: 7 = 乗り比べの組（挙動 + エイム）/ 8 = 挙動の組だけ / 9 = エイムの組だけ / 0 = エイムの感度の段
	// 🔴 C-4H 段 2: 7 = 採用の組 ↔ 前（組 0）/ 8 = 挙動 2 ↔ 3 / 9 = エイムの組 / 0 = 感度の段 / T = 自由アングルの方式 / Y = 戻り方 / U = 自由アングルの数
	// 🔴 C-4H 段 3: H = 落とし口の練習（橋を倒し、次の落とし口の手前の葉の車線へ置く・押すたびに次の口）
	static const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::R,
	                             EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero, EKeys::T, EKeys::Y, EKeys::U, EKeys::H };
	for (int32 i = 0; i < UE_ARRAY_COUNT(Keys); ++i)
	{
		const bool bDown = PC->IsInputKeyDown(Keys[i]);
		const bool bEdge = bDown && !bKeyLatch[i];
		bKeyLatch[i] = bDown;
		if (!bEdge) { continue; }
		++KeyEdges[i];
		if (i == 14)
		{
			const int32 NH = XGearCCExt::NumHatches();
			if (NH == 0)
			{
				++HatchKeyNoop;
				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] H → 落とし口が無い盤面（何もしない・%d 回目）"), HatchKeyNoop);
			}
			else
			{
				HatchKeyPend = HatchKeyIdx % NH;
				++HatchKeyIdx;
				HatchKeyPendT = 0.4f;
				XGearCCExt::SetBridgeCmd(1);
				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] H → 落とし口の練習: 可動橋を倒れた姿へ・0.4 秒後に %s の手前へ置く"), *XGearCCExt::HatchName(HatchKeyPend));
			}
			continue;
		}
		if (i >= 7)
		{
			if (i == 7)
			{
				// 🔴 C-4H 段 2: 採用の組（挙動 2 + 照準へ舵 = -1 = 既定）↔ 前（組 0 = C-4H の前）。個別の上書き（8・9）は外す
				GXGearCCRide = (GXGearCCRide == 0) ? -1 : 0;
				GXGearCCHand = -1; GXGearCCAim = -1;
			}
			else if (i == 8) { GXGearCCHand = (HandIdx() == 2) ? 3 : 2; }   // 挙動 2 ↔ 3（Ric は照準へ舵を挙動 3 でしか乗っていない = 比べる）
			else if (i == 9) { GXGearCCAim = (AimIdx() + 1) % AimSetCount(); }
			else if (i == 10) { GXGearCCAimSensStep = (AimSensStep() + 1) % int32(UE_ARRAY_COUNT(AimSensSteps)); }
			else if (i == 11) { GXGearCCFreeLookToggle = (FreeLookToggle() == 1) ? 0 : 1; }
			else if (i == 12) { GXGearCCFreeLookReturn = (FreeLookReturn() + 1) % 3; }
			else { GXGearCCFreeLookNums = (FreeLookNums() == 1) ? 0 : 1; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] %s → 挙動の組 %d「%s」/ エイムの組 %d「%s」/ 感度の段 %d（%.4f °/カウント）｜ 自由アングル %s・離したとき %s・数 = %s"),
			       *Keys[i].ToString(), HandIdx(), Hand().Name, AimIdx(), Aim().Name, AimSensStep(), AimSensDeg(),
			       FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"), FreeLookReturnName(FreeLookReturn()),
			       FreeLookNums() == 1 ? TEXT("今のエイムの組と同じ") : TEXT("保持の組"));
			continue;
		}
		if (i <= 2)
		{
			GXGearCCBlue = FMath::Min(i, BlueCandCount() - 1);
		}
		else if (i == 3)
		{
			GXGearCCRole = ((GXGearCCRole < 0 ? 0 : GXGearCCRole) + 1) % RoleCount();
		}
		else if (i == 4)
		{
			GXGearCCColorRow = (GXGearCCColorRow != 0) ? 0 : 1;
		}
		else if (i == 5)
		{
			GXGearCCCoreOwner = (GXGearCCCoreOwner >= 1) ? -1 : GXGearCCCoreOwner + 1;
		}
		else if (AXGearCCPawn* Me = PlayerPawn())
		{
			for (const FXGearCCSpawn& S : Spawns)
			{
				if (S.Team == PlayerTeam) { Me->PlaceAt(S.P, S.YawDeg); break; }
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] %s → 青の候補 %d / 役割 %d / 色見本 %d / コアの灯 %d"),
		       *Keys[i].ToString(), BlueCandIdx(), GXGearCCRole, GXGearCCColorRow, GXGearCCCoreOwner);
	}
}

// ════ 色見本（Ric 裁定 5: 青の候補を部屋で並べる）════
//   🔴 1 回目の作りは空振りだった（REPORT_C2 §4）: 「機体の艦尾のすぐ後ろの床」を読んだが、
//     ① 走る面（M_CC_Floor・非金属分の反射率 3%）は当たった灯が面に出ない ② そこは自分の拠点の灯（チーム色・800cd）の中だった
//     → 赤の標本の窓が B > R（青い床）を読んだ。
//   いまの作り: 拡散の台（制圧エリアの床と同じ材）を敷き、その上に「見本の灯」（世界の紫・青の候補・赤・中立の冷白）を
//     同じ高さ・同じ強さで並べる。真下の照度 = コアの灯が制圧エリアの床に落とす照度の「面積の中央値」（所有の色を読む場面の代表）。
//     🔴 2 回目の作りは「コアの灯の真下と同じ 24 lx」にして白く飽和した（赤の窓 252・どの色も L* 78〜92）= 明るすぎると色は白へ寄る。
//       制圧エリアの床の照度は 真下 24 lx → 炉座の縁 18 lx → 縁 0 lx と落ちる。面積で半分の床はこの中央値より暗い（xgear.CCColorLux で変えられる）
//     奥に機体（候補 + 赤）= 目で見る用。並べている間は、台に掛かるほかの灯（自分の拠点の灯・列の外の機体の前照灯）を消す。
void AXGearCCGameMode::SetColorRow(bool bOn)
{
	bColorRow = bOn;
	GLastColorRowRole = GXGearCCColorRowRole;
	for (AActor* A : ColorRowActors)
	{
		if (A) { A->Destroy(); }
	}
	ColorRowActors.Reset();
	ColorNames.Reset(); ColorPts.Reset(); ColorCols.Reset();
	// 台に掛かるほかの灯を消す / 片付けたら戻す
	const TCHAR* MyBase = (PlayerTeam == 0) ? TEXT("baseA") : TEXT("baseB");
	int32 NSite = 0, NHead = 0;
	for (int32 i = 0; i < SiteLights.Num(); ++i)
	{
		if (SiteLights[i] && SiteLightKinds[i] == MyBase)
		{
			SiteLights[i]->GetLightComponent()->SetVisibility(!bOn);
			++NSite;
		}
	}
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		It->SetHeadlightOn(!bOn);
		++NHead;
	}
	AXGearCCPawn* Me = PlayerPawn();
	if (!bOn)
	{
		if (Me && RigStep < 0) { Me->bRigDriven = false; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-COLOR] 色見本を片付けた（拠点の灯 %d・前照灯 %d を戻した）"), NSite, NHead);
		return;
	}
	FXGearCCSpawn S0;
	for (const FXGearCCSpawn& S : Spawns)
	{
		if (S.Team == PlayerTeam) { S0 = S; break; }
	}
	// 自機を出撃点へ戻す（列は出撃点の前に並ぶ）。撮影用（xgear.CCColorRow 2）は止める: 止めないとアイドリング前進で列を通り過ぎる
	if (Me)
	{
		Me->PlaceAt(S0.P, S0.YawDeg);
		if (GXGearCCColorRow == 2)
		{
			Me->bRigDriven = true;
			Me->SetDrive(0.f, 0.f, true);
		}
	}
	const float Sx = (S0.P.X <= 0.f) ? 1.f : -1.f;
	auto At = [&S0, Sx](float AheadM, float SideM) { return FVector2D(S0.P.X + Sx * AheadM, S0.P.Y + SideM); };
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	// ---- 台（拡散の板。円盤ではなく長方形・発光しない・当たりなし）----
	bool bPad = false;
	{
		UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
		UMaterialInterface* PadMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/CC/Materials/M_CC_ZoneFloor.M_CC_ZoneFloor"));
		AStaticMeshActor* Pad = (Cube && PadMat)
			? GetWorld()->SpawnActor<AStaticMeshActor>(MapToWorld(At((ColorPadX0M + ColorPadX1M) * 0.5f, 0.f), 1.5f), FRotator::ZeroRotator, SP)
			: nullptr;
		if (Pad)
		{
			UStaticMeshComponent* C = Pad->GetStaticMeshComponent();
			C->SetMobility(EComponentMobility::Movable);
			C->SetStaticMesh(Cube);
			C->SetMaterial(0, PadMat);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCastShadow(false);
			Pad->SetActorScale3D(FVector(ColorPadX1M - ColorPadX0M, ColorPadHalfWM * 2.f, 0.02f));   // 基本形の立方体は 1 辺 1m
			ColorRowActors.Add(Pad);
			bPad = true;
		}
	}
	if (!bPad)
	{
		UE_LOG(LogTemp, Error, TEXT("[CC-COLOR] 🔴 見本の台を置けない（M_CC_ZoneFloor か基本形の立方体が無い）= 灯が面に出ないので枚から色は読めない"));
	}

	// ---- 見本の灯（左から 世界の紫・青の候補…・赤・中立の冷白）----
	auto Mask = [](float D, float R) { return FMath::Square(FMath::Clamp(1.f - FMath::Pow(D / R, 4.f), 0.f, 1.f)); };   // UE の半径の窓
	const float CoreR = FMath::Sqrt(ZoneRM * ZoneRM + CoreLightHM * CoreLightHM);
	// コアの灯が床に落とす照度（コアから水平に R m の点）= I × 高さ ÷ 距離³ × 半径の窓
	const float CoreI = CoreCd();
	auto CoreLux = [&Mask, CoreR, CoreI](float R)
	{
		const float D = FMath::Sqrt(R * R + CoreLightHM * CoreLightHM);
		return CoreI * CoreLightHM / (D * D * D) * Mask(D, CoreR);
	};
	const float RMed = FMath::Sqrt((ZoneRM * ZoneRM + SpireRM * SpireRM) * 0.5f);   // 炉座の縁〜制圧エリアの縁の輪を、面積で半分に分ける半径
	const float LuxCore = CoreLux(0.f), LuxCradle = CoreLux(SpireRM), LuxMed = CoreLux(RMed);
	const float LuxWant = (GXGearCCColorLux > 0.f) ? GXGearCCColorLux : LuxMed;
	const float SampleCd = LuxWant * ColorSampleHM * ColorSampleHM / Mask(ColorSampleHM, ColorSampleRM);
	const int32 NB = BlueCandCount();
	struct FSmp { FString Key; FString Label; FLinearColor C; };
	TArray<FSmp> Smp;
	Smp.Add({ TEXT("P"), TEXT("世界の紫"), WorldPurple });
	for (int32 i = 0; i < NB; ++i)
	{
		Smp.Add({ FString::Printf(TEXT("B%d"), i), BlueCands[i].Name, BlueCands[i].C });
	}
	Smp.Add({ TEXT("R"), TEXT("赤"), Red });
	Smp.Add({ TEXT("N"), TEXT("中立の冷白"), Neutral });
	FString Names;
	for (int32 k = 0; k < Smp.Num(); ++k)
	{
		const FVector2D P = At(ColorSampleAheadM, ColorSampleStepM * (float(Smp.Num() - 1) * 0.5f - float(k)));
		APointLight* L = GetWorld()->SpawnActor<APointLight>(MapToWorld(P, ColorSampleHM * M2Cm), FRotator::ZeroRotator, SP);
		if (!L) { continue; }
		if (UPointLightComponent* C = Cast<UPointLightComponent>(L->GetLightComponent()))
		{
			C->SetMobility(EComponentMobility::Movable);
			C->SetIntensityUnits(ELightUnits::Candelas);
			C->SetIntensity(SampleCd);
			C->SetAttenuationRadius(ColorSampleRM * M2Cm);
			C->SetLightColor(Smp[k].C, true);
			C->SetCastShadows(false);
			C->SetSourceRadius(5.f);
		}
		ColorRowActors.Add(L);
		ColorNames.Add(Smp[k].Key);
		ColorPts.Add(MapToWorld(P, 3.f));   // 灯の真下の台の面
		ColorCols.Add(Smp[k].C);
		Names += FString::Printf(TEXT("%s[%s] %s (%.2f,%.2f,%.2f)"), k ? TEXT(" / ") : TEXT(""), *Smp[k].Key, *Smp[k].Label,
		                         Smp[k].C.R, Smp[k].C.G, Smp[k].C.B);
	}
	// 地の色（見本の灯が掛からない台の点）= 窓が「灯」を読んでいるかの比べ先
	ColorNames.Add(TEXT("A0"));
	ColorPts.Add(MapToWorld(At(ColorSampleAheadM, ColorAmbientYM), 3.f));
	ColorCols.Add(FLinearColor::Black);

	// ---- 機体の列（青の候補 + 赤）= 目で見る用。足元の灯と前照灯は本番と同じ ----
	const int32 NShip = NB + 1;
	for (int32 i = 0; i < NShip; ++i)
	{
		const FVector2D P = At(ColorShipAheadM, ColorShipStepM * (float(NShip - 1) * 0.5f - float(i)));
		const FTransform T(FRotator(0.f, MapYawToWorld(S0.YawDeg), 0.f), MapToWorld(P, 100.f));
		AXGearCCPawn* D = GetWorld()->SpawnActorDeferred<AXGearCCPawn>(AXGearCCPawn::StaticClass(), T, nullptr, nullptr,
		                                                             ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (!D) { continue; }
		D->Team = PlayerTeam;
		const int32 RowRole = FMath::Clamp(GXGearCCColorRowRole, 0, RoleCount() - 1);   // 🔴 段 4: 既定 0 = 前と同じ / 🔴 段 8: 5 つ目のロール（JAMMER = 4）まで
		D->RoleIdx = RowRole;
		D->GearKey = GearKeyForRole(RowRole);
		D->bHasColorOverride = true;
		D->ColorOverride = (i < NB) ? BlueCands[i].C : Red;
		D->FinishSpawning(T);
		D->ApplyTeamLook();
		ColorRowActors.Add(D);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[CC-COLOR] 色見本を並べた: 見本の灯 %d（%s）｜ 高さ %.1fm・%.2fcd・届く半径 %.1fm・間隔 %.1fm → 真下の照度 %.2f lx（%s）")
	       TEXT("｜ コアの灯が制圧エリアの床に落とす照度: 真下 %.1f lx / 炉座の縁（%.0fm）%.1f lx / 面積の中央値（%.1fm）%.2f lx / 縁（%.0fm）0 lx")
	       TEXT("｜ 台 %.1f × %.1fm（M_CC_ZoneFloor）%s ｜ 機体 %d ｜ 消した灯: 自分の拠点の灯 %d・列の外の前照灯 %d"),
	       Smp.Num(), *Names, ColorSampleHM, SampleCd, ColorSampleRM, ColorSampleStepM,
	       SampleCd / (ColorSampleHM * ColorSampleHM) * Mask(ColorSampleHM, ColorSampleRM),
	       (GXGearCCColorLux > 0.f) ? TEXT("xgear.CCColorLux の指定") : TEXT("既定 = 面積の中央値"),
	       LuxCore, SpireRM, LuxCradle, RMed, LuxMed, ZoneRM,
	       ColorPadX1M - ColorPadX0M, ColorPadHalfWM * 2.f, bPad ? TEXT("") : TEXT(" 🔴 置けていない"), NShip, NSite, NHead);
}

// ════ 計測リグ ════
void AXGearCCGameMode::RigBegin(int32 Step)
{
	RigStep = Step;
	RigSub = 0;
	RigPhase = 0;
	RigT = 0.f;
	RigLogT = 0.f;
}

void AXGearCCGameMode::RigNext()
{
	if (RigQueue.Num() > 0)
	{
		const int32 S = RigQueue[0];
		RigQueue.RemoveAt(0);
		RigBegin(S);
		return;
	}
	RigStep = -1;
	if (AXGearCCPawn* Me = PlayerPawn())
	{
		Me->SetDrive(0.f, 0.f, true);
		Me->bRigDriven = (GXGearCCColorRow == 2);
	}
	for (AXGearCCPawn* D : Dummies)
	{
		if (D) { D->SetActorEnableCollision(true); }
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-RIG] 全段 終了（仮配置 %d 機の当たりを戻した）"), Dummies.Num());
}

// 🔴 C-4H: リグの先読み。前の挙動（組 0）は固定の距離（盤面 A 9m・新盤面 6m = 最高速 11〜12.5 m/s で 0.5〜0.8 秒ぶん）。
//    速い組は同じ「秒ぶん」になるよう速さに比例して伸ばす（伸ばさないと、先読みが 0.3 秒ぶんになり舵が振れる）。組 0 は 1 倍 = 前の数を変えない
float AXGearCCGameMode::RigLookScale(const AXGearCCPawn* P) const
{
	if (GXGearCCRigLookK > 0.f) { return GXGearCCRigLookK; }
	if (!P || !P->Move || P->Move->bLegacy || !IsKitBoard()) { return 1.f; }   // 盤面 A = 伸ばさない（遮蔽のジグザグを切り込む = 実走 a2w）
	return FMath::Clamp(P->SpeedMps() / 11.f, 1.f, 2.2f);
}

// 🔴 C-4H: リグのブーストの方針（xgear.CCRigBoost 1）= 人が直線で押すのと同じ形。
//    押す = 向きのずれ 8° 以内 かつ この先（2 秒ぶん・最低 25m）の道の点が機首から 10° 以内。道の終わりがその内に来たら押さない
bool AXGearCCGameMode::RigWantBoost(const TArray<FVector2D>& Pts, int32 Seg, bool bLoop, AXGearCCPawn* P, float ErrDeg) const
{
	if (!P) { return false; }
	// 押し始め = 向きのずれ 8° 以内・押している間は 12° まで許す（境目で点滅しない）
	if (GXGearCCRigBoost == 0 || !P->Move || !P->Move->HasBoost() || Pts.Num() < 2 || FMath::Abs(ErrDeg) > (P->bRigBoostLatch ? 12.f : 8.f)) { P->bRigBoostLatch = false; return false; }
	const int32 N = Pts.Num();
	const FVector2D Pos = P->MapXY();
	float Left = FMath::Max(25.f, 2.f * P->SpeedMps());
	int32 Sg = FMath::Clamp(Seg, 0, N - 1);
	const FVector2D A = Pts[Sg], B = Pts[bLoop ? (Sg + 1) % N : FMath::Min(Sg + 1, N - 1)];
	const FVector2D AB = B - A;
	const float T = FMath::Clamp(FVector2D::DotProduct(Pos - A, AB) / FMath::Max(AB.SizeSquared(), 1e-4f), 0.f, 1.f);
	FVector2D Cur = A + AB * T;
	const float YawNow = P->MapYawDeg();
	for (int32 Guard = 0; Left > 0.f && Guard < N + 1; ++Guard)
	{
		const int32 Nx = bLoop ? (Sg + 1) % N : Sg + 1;
		if (Nx >= N) { P->bRigBoostLatch = false; return false; }                   // 道の終わりがこの先に来る
		const FVector2D E = Pts[Nx];
		const float D = FVector2D::Distance(Cur, E);
		const FVector2D Chk = (D >= Left) ? Cur + (E - Cur).GetSafeNormal() * Left : E;
		const FVector2D To = Chk - Pos;
		if (To.SizeSquared() > 9.f)
		{
			const float Want = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
			if (FMath::Abs(FRotator::NormalizeAxis(Want - YawNow)) > (P->bRigBoostLatch ? 14.f : 10.f)) { P->bRigBoostLatch = false; return false; }   // 途中の折れ点が機首から外れる = まっすぐでない
		}
		if (D >= Left) { break; }
		Left -= D;
		Cur = E;
		Sg = Nx;
	}
	// 人の押し方: 計器が 9 割以上で押し始め、まっすぐが終わるか空になるまで押し続ける
	if (!P->bRigBoostLatch)
	{
		if (P->Move->BoostMeter < 0.9f && !P->Move->bBoostInfinite) { return false; }
		P->bRigBoostLatch = true;
	}
	if (P->Move->BoostMeter <= 0.f) { P->bRigBoostLatch = false; }
	return P->bRigBoostLatch;
}

float AXGearCCGameMode::RouteLookM() const
{
	if (GXGearCCRouteLook > 0.f) { return GXGearCCRouteLook; }
	const FString* Bd = Params.Find(TEXT("builder"));
	return (Bd && *Bd == TEXT("kit")) ? GXGearCCSlopeLook : RigLookaheadM;
}

bool AXGearCCGameMode::RigFollow(AXGearCCPawn* P, const FXGearCCRoute& R, float Dt)
{
	// 純追跡: 折れ線の上で「いちばん近い点から RigLookaheadM 先」を狙う。戻らない（区間の添字は進むだけ）
	const FVector2D Pos = P->MapXY();
	while (RigSeg < R.Pts.Num() - 2)
	{
		const FVector2D A = R.Pts[RigSeg], B = R.Pts[RigSeg + 1];
		const FVector2D AB = B - A;
		const float T = FVector2D::DotProduct(Pos - A, AB) / FMath::Max(AB.SizeSquared(), 1e-4f);
		if (T < 1.f) { break; }
		++RigSeg;
	}
	const FVector2D A = R.Pts[RigSeg], B = R.Pts[RigSeg + 1];
	const FVector2D AB = B - A;
	const float T = FMath::Clamp(FVector2D::DotProduct(Pos - A, AB) / FMath::Max(AB.SizeSquared(), 1e-4f), 0.f, 1.f);
	FVector2D Tgt = A + AB * T;
	float Left = RouteLookM() * RigLookScale(P);   // C-2N-B: 新盤面（param builder kit）は 6m = 遮蔽の角を切らない（盤面 A は 9m のまま = ゲートの比べを変えない）。🔴 C-4H: 速い組は速さに比例して伸ばす
	int32 Seg = RigSeg;
	FVector2D Cur = Tgt;
	while (Left > 0.f && Seg < R.Pts.Num() - 1)
	{
		const FVector2D E = R.Pts[Seg + 1];
		const float D = FVector2D::Distance(Cur, E);
		if (D >= Left)
		{
			Cur += (E - Cur).GetSafeNormal() * Left;
			Left = 0.f;
		}
		else
		{
			Left -= D;
			Cur = E;
			++Seg;
		}
	}
	Tgt = Cur;
	const FVector2D To = Tgt - Pos;
	const float Want = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
	const float Err = FRotator::NormalizeAxis(Want - P->MapYawDeg());   // 正 = 左（反時計回り）へ向けたい
	const float Steer = FMath::Clamp(-Err / RigSteerDeg, -1.f, 1.f);    // 舵の正 = 右
	// 向きのずれに比例してスロットルを絞る（曲がり切れない速さで遮蔽へ突っ込まない = 人が減速するのと同じ）
	const float Thr = FMath::Clamp(1.f - FMath::Abs(Err) / RigSlowDeg, RigMinThrottle, 1.f);
	P->SetDrive(Thr, Steer, false, RigWantBoost(R.Pts, RigSeg, false, P, Err));
	if (bRouteArriveEnd && R.Pts.Num() > 0)
	{
		return FVector2D::Distance(Pos, R.Pts.Last()) <= 3.f;
	}
	return Pos.Size() <= ZoneRM;
}

void AXGearCCGameMode::RigGrid()
{
	// 盤面の実寸: UE の中で格子を当たり判定で読む（高さ 1.0m・半径 0.45m の球が静的な地物に重なるか + 真下に床が在るか）。
	// 設計の格子との突き合わせは tools/cc_layout.py --compare-grid（機体の出撃点から届く範囲で比べる）
	const float Step = GridStepM;
	const float X0 = FMath::FloorToFloat(WalkMin.X - 6.f), X1 = FMath::CeilToFloat(WalkMax.X + 6.f);
	const float Y0 = FMath::FloorToFloat(WalkMin.Y - 6.f), Y1 = FMath::CeilToFloat(WalkMax.Y + 6.f);
	const int32 NX = FMath::FloorToInt((X1 - X0) / Step) + 1, NY = FMath::FloorToInt((Y1 - Y0) / Step) + 1;
	FCollisionObjectQueryParams Obj(ECC_WorldStatic);
	FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearCCGrid), false);
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { QP.AddIgnoredActor(*It); }
	int32 NBlock = 0, NFree = 0, NVoid = 0;
	UE_LOG(LogTemp, Warning, TEXT("[CC-GRID] 頭 x0=%.1f y1=%.1f step=%.1f nx=%d ny=%d 球の半径=0.45 高さ=1.0"), X0, Y1, Step, NX, NY);
	for (int32 j = 0; j < NY; ++j)
	{
		const float Y = Y1 - j * Step;
		FString Row;
		Row.Reserve(NX);
		for (int32 i = 0; i < NX; ++i)
		{
			const FVector2D M(X0 + i * Step, Y);
			const bool bBlk = GetWorld()->OverlapAnyTestByObjectType(MapToWorld(M, 100.f), FQuat::Identity, Obj,
			                                                       FCollisionShape::MakeSphere(45.f), QP);
			if (bBlk) { Row += TEXT("#"); ++NBlock; continue; }
			FHitResult H;
			const bool bFloor = GetWorld()->LineTraceSingleByChannel(H, MapToWorld(M, 100.f), MapToWorld(M, -300.f), ECC_Visibility, QP);
			if (bFloor) { Row += TEXT("."); ++NFree; }
			else { Row += TEXT("_"); ++NVoid; }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-GRID] y=%.1f %s"), Y, *Row);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-GRID] 末 標本 %d ｜ 塞がっている %d / 空いていて床が在る %d / 床が無い %d"), NX * NY, NBlock, NFree, NVoid);
}

void AXGearCCGameMode::TickRig(float Dt)
{
	XGEAR_GT_SCOPE("CCGameMode.TickRig");
	AXGearCCPawn* P = PlayerPawn();
	if (!P)
	{
		return;
	}
	if (!bRigArmed && StartReal > 0.0 && FPlatformTime::Seconds() - StartReal > 3.0)
	{
		bRigArmed = true;
		LogGearSum(TEXT("起動 3 秒後"));
		if (GXGearCCColorRow == 2)
		{
			P->bRigDriven = true;       // 撮影用: 自機を止めて框を固定する
			P->SetDrive(0.f, 0.f, true);
		}
		if (GXGearCCRig > 0)
		{
			if (GXGearCCRig == 9) { RigQueue = { 6, 1, 2, 3, 4, 16, 5, 7, 14 }; }   // 🔴 C-4H: 14 = エイム（合成のマウス入力）
			else if (GXGearCCRig == 10) { RigQueue = { 10 }; }
			else if (GXGearCCRig == 11) { RigQueue = { 1, 5, 10, 13, 15, 18, 17 }; }   // 🔴 C-4H 段 7: 18 = コアの内部の 2 回目（4 対 4 = 8 機 < 周回 10 本）   // 🔴 C-4H 段 3: 17 = 落とし口の入り方の行列   // 🔴 C-4H: 15 = コアの内部   // C-2N-B 新盤面の全段: 自転 → 経路の到達（両陣営）→ 坂の周回 → 🔴 C-2P: 坂の周回の 2 回目（増築の周回・橋 = 倒れた姿）
			else { RigQueue = { GXGearCCRig }; }
			// 🔴 リグの間は仮配置の機体の当たりを切る: B の経路の出発点 = B の 1 番の出撃点には仮配置が居る（A の出発点 = 自機の出撃点は空）
			//   = 当たりを残すと A と B で出発の条件が違う。描画と灯はそのまま（[PERFW] は全機〔4 対 4 = 8 機〕ぶんの負荷を測る）
			for (AXGearCCPawn* D : Dummies)
			{
				if (D) { D->SetActorEnableCollision(false); }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-RIG] 開始 xgear.CCRig=%d（段 %d 本）｜ 仮配置 %d 機（リグの間は当たりを切る・描画と灯はそのまま）｜ 自機の役割 %s"),
			       GXGearCCRig, RigQueue.Num(), Dummies.Num(), Roles[P->RoleIdx].Key);
			P->bRigDriven = true;
			RigNext();
		}
	}
	if (RigStep < 0)
	{
		return;
	}
	RigT += Dt;
	const FVector2D Pos = P->MapXY();
	FXGearCCSpawn S0;
	for (const FXGearCCSpawn& S : Spawns) { if (S.Team == PlayerTeam) { S0 = S; break; } }

	switch (RigStep)
	{
	case 6:   // 盤面の格子
		RigGrid();
		RigNext();
		break;

	case 1:   // 自転: 入力なし（アイドリング前進だけ）5 秒
		if (RigPhase == 0)
		{
			P->ApplyRole(0);
			P->PlaceAt(S0.P, S0.YawDeg);
			RigP0 = P->MapXY(); RigYaw0 = P->MapYawDeg(); RigBody0 = P->BodyRelYawDeg(); RigMaxW = 0.f;
			RigWall0 = P->Move->WallHits;
			RigPhase = 1; RigT = 0.f;
		}
		else
		{
			P->SetDrive(Hand().IdleFwdK, 0.f, false);
			RigMaxW = FMath::Max(RigMaxW, FMath::Abs(P->Move->YawRateDeg));
			if (RigT >= 5.f)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[CC-RIG] 自転 入力なし %.1fs: 機体の向き %.3f° → %.3f°（差 %.3f°）｜ 胴体の相対ヨー %.3f° → %.3f°（差 %.3f°）")
				       TEXT(" ｜ 進んだ距離 %.1fm（アイドリング前進 %.2f m/s）｜ 舵の利きの最大 %.3f°/s ｜ 壁 %d 回"),
				       RigT, RigYaw0, P->MapYawDeg(), FRotator::NormalizeAxis(P->MapYawDeg() - RigYaw0),
				       RigBody0, P->BodyRelYawDeg(), FRotator::NormalizeAxis(P->BodyRelYawDeg() - RigBody0),
				       FVector2D::Distance(RigP0, Pos), P->SpeedMps(), RigMaxW, P->Move->WallHits - RigWall0);
				RigNext();
			}
		}
		break;

	case 2:   // 停止時の舵（制圧エリアの中で = 仮配置の機体が居ない。右へ回る = 炉座から離れる側）
		if (RigPhase == 0)
		{
			P->ApplyRole(0);
			P->PlaceAt(FVector2D(12.f, -4.f), 90.f);
			RigPhase = 1; RigT = 0.f;
		}
		else if (RigPhase == 1)
		{
			P->SetDrive(0.f, 0.f, true);
			if (RigT >= 1.f) { RigYaw0 = P->MapYawDeg(); RigPrevYaw = RigYaw0; RigYawAcc = 0.f; RigP0 = Pos; RigPhase = 2; RigT = 0.f; RigMaxW = 0.f; }
		}
		else if (RigPhase == 2)
		{
			P->SetDrive(0.f, 1.f, true);   // 止まったまま舵いっぱい
			RigMaxW = FMath::Max(RigMaxW, FMath::Abs(P->Move->YawRateDeg));
			RigYawAcc += FRotator::NormalizeAxis(P->MapYawDeg() - RigPrevYaw);   // 🔴 C-4H: 向きの変化は刻みごとに足す（180° を超えても読める）
			RigPrevYaw = P->MapYawDeg();
			if (RigT >= 3.f)
			{
				// 🔴 C-4H: 設計 = 止まったままの舵の利き（組 0 = 0 = 曲がれない）× 秒（舵の遅れのぶんを引く）。向きの変化が 180° を超えると折り返して読めない = 3 秒で 180° 未満の組だけ式と比べる
				const float W0 = P->Move->DesignYawRateDeg(0.f, true);
				const float LagS = FMath::Max(P->Move->RudderLagS, 0.01f);
				const float DesignDeg = W0 * (RigT - LagS * (1.f - FMath::Exp(-RigT / LagS)));
				UE_LOG(LogTemp, Warning,
				       TEXT("[CC-RIG] 停止時の舵 %.1fs 舵いっぱい・ブレーキ: 向きの変化 %.3f° ｜ 舵の利きの最大 %.3f°/s ｜ 動いた距離 %.2fm ｜ 速さ %.2f m/s ｜ 設計: 止まったままの舵の利き %.3f°/s → 向きの変化 %.3f°（挙動の組 %d）"),
				       RigT, RigYawAcc, RigMaxW, FVector2D::Distance(RigP0, Pos), P->SpeedMps(), W0, DesignDeg, HandIdx());
				RigPhase = 3; RigT = 0.f; RigLogT = 0.f; RigYaw0 = P->MapYawDeg();
			}
		}
		else
		{
			P->SetDrive(1.f, 1.f, false);  // 発進しながら舵いっぱい = 速さに比例して利き始める
			RigLogT += Dt;
			if (RigLogT >= 0.5f)
			{
				RigLogT = 0.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RIG] 発進しながら舵 t=%.1f: 速さ %.2f m/s・舵の利き %.2f°/s・向きの変化 %.1f°"),
				       RigT, P->Move->FwdSpeedMps, P->Move->YawRateDeg, FRotator::NormalizeAxis(P->MapYawDeg() - RigYaw0));
			}
			if (RigT >= 2.5f) { RigNext(); }
		}
		break;

	case 3:   // 旋回半径（役割 × 速さの点 3 つ = アイドリング前進・最高速・ブースト）
	{
		// 🔴 C-4H: 前は「コアの炉座を回る半径 約 11m の円」1 点（最高速）だけだった。小回りの組は円が小さく炉座に掛かる・ブーストの円は広場の遮蔽に掛かる
		//    → 場所を自機の拠点の出撃面（盤面 A = 36 × 68m の平らな面・中心 = 拠点の標）へ移し、速さの点を 3 つにした。
		//    11.6m は最高速の 1 点の数で、狭い所で効くのはアイドリング前進の半径（Ric の指摘の「機敏さ」はここにも出る）
		const int32 NMode = 3;
		const int32 RoleI = RigSub / NMode, Mode = RigSub % NMode;
		static const TCHAR* ModeName[3] = { TEXT("アイドリング前進"), TEXT("最高速"), TEXT("ブースト") };
		FVector2D Ctr(S0.P.X + 2.f, 0.f);
		for (const FXGearCCSite& St : Sites) { if (St.Kind == TEXT("base") && St.Team == PlayerTeam) { Ctr = St.P; break; } }
		if (RigPhase == 0)
		{
			if (RoleI >= RoleCount()) { GXGearCCBoostInf = 0; P->ApplyRole(0); RigNext(); break; }
			GXGearCCBoostInf = (Mode == 2) ? 1 : 0;
			P->ApplyRole(RoleI);
			if (Mode == 2 && !P->Move->HasBoost()) { ++RigSub; break; }   // 組 0 = ブースト無し
			RigVT = (Mode == 0) ? Hand().IdleFwdK * P->Move->VMaxMps : ((Mode == 1) ? P->Move->VMaxMps : P->Move->BoostVMaxMps);
			RigWT = P->Move->DesignYawRateDeg(RigVT);
			RigRT = P->Move->DesignTurnRadiusM(RigVT, FMath::Max(RigVT, P->Move->VMaxMps), &RigWSlip);   // 🔴 設計 = 横すべり込みの軌跡の半径（頭打ち = その点の速さ）
			const float Rd = RigRT;
			const float Acc = P->Move->AccMps2 * ((Mode == 2) ? P->Move->BoostAccK : 1.f);
			const float D = FMath::Min(RigVT * RigVT / (2.f * FMath::Max(Acc, 0.1f)) + 2.f, 30.f);
			// 北へ走り出し、左へ切る = 円の中心が出撃面の中心（西）に来る
			P->PlaceAt(FVector2D(Ctr.X + Rd, Ctr.Y - D), 90.f);
			RigWall0 = P->Move->WallHits;
			RigPhase = 1; RigT = 0.f;
		}
		else if (RigPhase == 1)
		{
			const float Thr = (Mode == 0) ? Hand().IdleFwdK : 1.f;
			P->SetDrive(Thr, 0.f, false, Mode == 2);
			if (P->Move->FwdSpeedMps >= 0.985f * RigVT || RigT >= 6.f)
			{
				RigPhase = 2; RigT = 0.f; RigLogT = 0.f; RigAccV = RigAccVT = RigAccW = 0.f; RigAccN = 0;
			}
		}
		else
		{
			const float Thr = (Mode == 0) ? Hand().IdleFwdK : 1.f;
			P->SetDrive(Thr, -1.f, false, Mode == 2);
			const float Dur = FMath::Min(1.3f * 360.f / FMath::Max(RigWT, 1.f), 14.f);
			RigLogT += Dt;
			if (RigLogT >= 0.1f)
			{
				RigLogT = 0.f;
				UE_LOG(LogTemp, Log, TEXT("[CC-RIG] 旋回の点 role=%s mode=%d t=%.2f x=%.3f y=%.3f yaw=%.2f v=%.3f w=%.3f"),
				       Roles[RoleI].Key, Mode, RigT, Pos.X, Pos.Y, P->MapYawDeg(), P->SpeedMps(), P->Move->YawRateDeg);
			}
			if (RigT >= 0.4f * Dur)
			{
				RigAccV += P->Move->FwdSpeedMps; RigAccVT += P->SpeedMps(); RigAccW += FMath::Abs(P->Move->YawRateDeg); ++RigAccN;
			}
			if (RigT >= Dur)
			{
				// 半径は「合計の速さ ÷ 舵の利き」= 軌跡の半径（横すべりを含む）。設計 = 横すべりなしの閉じた式（その速さ ÷ その速さでの舵の利き）
				const float V = RigAccVT / FMath::Max(RigAccN, 1), Wd = RigAccW / FMath::Max(RigAccN, 1);
				const float VFw = RigAccV / FMath::Max(RigAccN, 1);
				UE_LOG(LogTemp, Warning,
				       TEXT("[CC-RIG] 旋回 role=%s 点=%s 定常（後ろ 6 割の平均）: 前後の速さ %.3f m/s・舵の利き %.3f°/s → 半径 v/ω = %.2f m ｜ 180° に %.2fs")
				       TEXT(" ｜ 設計: 速さ %.2f m/s・舵の利き %.2f°/s・半径 %.2f m（横すべり込みの式。横すべり無しの式 = %.2f m・舵の利き %.2f°/s）｜ 横すべり %.2f m/s ｜ 壁 %d 回 ｜ 合計の速さ %.3f m/s ｜ 挙動の組 %d"),
				       Roles[RoleI].Key, ModeName[Mode], VFw, Wd, V / FMath::Max(FMath::DegreesToRadians(Wd), 1e-3f), 180.f / FMath::Max(Wd, 1e-3f),
				       RigVT, RigWSlip, RigRT, RigVT / FMath::Max(FMath::DegreesToRadians(RigWT), 1e-3f), RigWT, P->Move->SideSpeedMps,
				       P->Move->WallHits - RigWall0, V, HandIdx());
				++RigSub; RigPhase = 0; RigT = 0.f;
			}
		}
		break;
	}

	case 4:   // 最高速（役割 × 2 = 最高速・ブースト）: 裏道を北へまっすぐ
	{
		const float Sx = (S0.P.X <= 0.f) ? 1.f : -1.f;
		const int32 RoleI = RigSub / 2, Mode = RigSub % 2;
		if (RigPhase == 0)
		{
			if (RoleI >= RoleCount()) { GXGearCCBoostInf = 0; P->ApplyRole(0); RigNext(); break; }
			GXGearCCBoostInf = (Mode == 1) ? 1 : 0;
			P->ApplyRole(RoleI);
			if (Mode == 1 && !P->Move->HasBoost()) { ++RigSub; break; }
			RigVT = (Mode == 0) ? P->Move->VMaxMps : P->Move->BoostVMaxMps;
			P->PlaceAt(FVector2D(S0.P.X + Sx * 33.f, -66.f), 90.f);
			RigP0 = P->MapXY(); RigPrevP = RigP0; RigPrevT = 0.f; RigVMaxSeen = 0.f; RigT95 = -1.f;
			RigStep0 = P->Move->SimSteps;
			RigWall0 = P->Move->WallHits;
			RigPhase = 1; RigT = 0.f; RigLogT = 0.f;
		}
		else if (RigPhase == 1)
		{
			P->SetDrive(1.f, 0.f, false, Mode == 1);
			RigLogT += Dt;
			if (RigLogT >= 0.5f)
			{
				// 🔴 完成フェーズ 段 1: 固定の刻みでは位置が刻みで動く = 窓の時間は「刻みの数 × 固定の刻み」（フレームの時間で割ると 1 刻みぶん多く数える = +1.2%）
				const float WinT = (P->Move->FixedDt > 0.f) ? float(P->Move->SimSteps - RigStep0) * P->Move->FixedDt : RigLogT;
				const float V = (WinT > 0.f) ? FVector2D::Distance(RigPrevP, Pos) / WinT : 0.f;   // 0.5 秒で実際に動いた距離から
				RigVMaxSeen = FMath::Max(RigVMaxSeen, V);
				RigPrevP = Pos; RigLogT = 0.f; RigStep0 = P->Move->SimSteps;
			}
			if (RigT95 < 0.f && P->Move->FwdSpeedMps >= 0.95f * RigVT) { RigT95 = RigT; }
			// 🔴 C-4H: 裏道は 140m（y −74〜74）。前は 8 秒（12.5 m/s で 100m）。速い組は 8 秒で壁に届く = 110m ぶんの秒で止める（組 0 は 8 秒のまま）
			const float Dur = P->Move->bLegacy ? 8.f : FMath::Min(8.f, 110.f / FMath::Max(RigVT, 1.f));
			if (RigT >= Dur)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[CC-RIG] 最高速 role=%s 点=%s 機動 %.0f%% → 実効 %.3f ｜ 設計 %.3f m/s ｜ 実測 %.3f m/s（0.5 秒の移動距離の最大）｜ 95%% に %.2fs ｜ 走った距離 %.1fm ｜ 壁 %d 回 ｜ 挙動の組 %d"),
				       Roles[RoleI].Key, Mode == 0 ? TEXT("最高速") : TEXT("ブースト"), Roles[RoleI].Mob * 100.f, MobilityEff(RoleI), RigVT, RigVMaxSeen, RigT95,
				       FVector2D::Distance(RigP0, Pos), P->Move->WallHits - RigWall0, HandIdx());
				RigPhase = 2; RigT = 0.f;
			}
		}
		else
		{
			P->SetDrive(0.f, 0.f, true);
			if (RigT >= 2.0f)
			{
				++RigSub; RigPhase = 0; RigT = 0.f;
			}
		}
		break;
	}

	case 5:   // 経路の到達時間（両陣営 × レーン）: ASSAULT
		if (RigSub >= Routes.Num())
		{
			RigNext();
			break;
		}
		{
			const FXGearCCRoute& R = Routes[RigSub];
			if (RigPhase == 0)
			{
				P->ApplyRole(0);
				const FVector2D D0 = (R.Pts.Num() > 1) ? (R.Pts[1] - R.Pts[0]) : FVector2D(1.f, 0.f);
				// 🔴 C-2P: 橋の経路（bridge_core = 出撃点 → 根元 → 葉 → 落とし口 → 内部）= 走る間だけ可動橋を倒した姿にする（終わりに戻す）
				if (R.Name.StartsWith(TEXT("bridge_core")))
				{
					if (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCBridge")))
					{
						RigBridgeWas = CvBr->GetInt();
						CvBr->SetWithCurrentPriority(1);
					}
				}
				RigDrop0 = P->Move->DropCount;
				P->PlaceAt(R.Pts[0], FMath::RadiansToDegrees(FMath::Atan2(D0.Y, D0.X)));
				RigBoostN0 = P->Move->BoostStarts; RigBoostS0 = P->Move->BoostUsedSec;
				RigSeg = 0; RigDist = 0.f; RigPrevP = P->MapXY(); RigWall0 = P->Move->WallHits;
				RigPhase = 1; RigT = 0.f;
			}
			else if (RigPhase == 1)
			{
				P->SetDrive(0.f, 0.f, true);            // 置いてから 0.5 秒待つ（置き直しの揺れを数えない）
				if (RigT >= 0.5f) { RigPhase = 2; RigT = 0.f; RigPrevP = Pos; }
			}
			else
			{
				const bool bBrRoute = R.Name.StartsWith(TEXT("bridge_core"));
				// 橋の経路の到達 = 終点（落とし口の中心）の 3m の内 かつ 落とし口を降りて着地した（葉の上で終点の真上に居る間は到達に数えない）
				const bool bIn = RigFollow(P, R, Dt) && (!bBrRoute || (P->Move->DropCount > RigDrop0 && !P->Move->bDropping));
				RigDist += FVector2D::Distance(RigPrevP, Pos);
				RigPrevP = Pos;
				if (bIn || RigT >= 90.f)
				{
					UE_LOG(LogTemp, Warning,
					       TEXT("[CC-RIG] 到達 route=%s team=%s: %s %.2fs ｜ 道のり %.1fm ｜ 平均 %.2f m/s ｜ 壁 %d 回 ｜ 役割 %s（最高速 %.2f m/s）｜ 挙動の組 %d・ブースト %s: 点火 %d 回・%.1f 秒"),
					       *R.Name, R.Team == 0 ? TEXT("A") : TEXT("B"), bIn ? TEXT("✅") : TEXT("🔴 未達"), RigT, RigDist,
					       RigDist / FMath::Max(RigT, 0.01f), P->Move->WallHits - RigWall0, Roles[P->RoleIdx].Key, P->Move->VMaxMps,
					       HandIdx(), RigBoostOn() ? TEXT("使う") : TEXT("使わない"), P->Move->BoostStarts - RigBoostN0, P->Move->BoostUsedSec - RigBoostS0);
					if (bBrRoute)
					{
						UE_LOG(LogTemp, Warning, TEXT("[CC-DROP] 経路 %s team=%s: 落とし口の降下 %d 回・落差 %.1fm を %.2f 秒 ｜ 着地の高さ %.2fm ｜ 可動橋を元の姿へ（xgear.CCBridge %d）"),
						       *R.Name, R.Team == 0 ? TEXT("A") : TEXT("B"), P->Move->DropCount - RigDrop0, P->Move->LastDropM, P->Move->LastDropSec,
						       float(P->GetActorLocation().Z) / M2Cm, RigBridgeWas);
						if (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCBridge")))
						{
							CvBr->SetWithCurrentPriority(RigBridgeWas);
						}
					}
					++RigSub; RigPhase = 0; RigT = 0.f;
				}
			}
		}
		break;

	case 7:   // 実キーの経路
		TickKeyRig(Dt, P, S0);
		break;

	case 8:   // 批評役に渡す框（C-2R）
		TickFrameRig(Dt, P);
		break;

	case 10:  // 坂の周回（C-2N-B）
		TickSlopeRig(Dt);
		break;

	case 13:  // 🔴 C-2P: 坂の周回の 2 回目（周回の道が機体の数より多い盤面 = 残りの周回・可動橋 = 倒れた姿）
		TickSlopeRig(Dt);
		break;

	case 12:  // 🔴 C-2P: 外環の縁の止まり方（壁は無いが落ちない）
		TickEdgeRig(Dt);
		break;

	case 16:  // 🔴 C-4H: ブーストの計器（切れる・再点火しない・回復・点火の下限）
		TickBoostRig(Dt, P, S0);
		break;

	case 15:  // 🔴 C-4H: コアの内部（全機・十字の入口の通り抜け + 内部の円）
		TickSlopeRig(Dt);
		break;

	case 18:  // 🔴 C-4H 段 7: コアの内部の 2 回目（周回の道 10 本 > 機体の数 = 1 回目で走らなかった周回を含む後ろの「機体の数」本）
		TickSlopeRig(Dt);
		break;

	case 14:  // 🔴 C-4H: エイム（合成のマウス入力を PlayerController の入力の口へ）
		TickAimRig(Dt, P, S0);
		break;

	case 17:  // 🔴 C-4H 段 3: 落とし口の入り方の行列（盤面 B）
		TickHatchRig(Dt, P);
		break;

	default:
		RigNext();
		break;
	}
}

// ════ 坂の周回（段 10・C-2N-B）════
//   Ric（2026-11-07）:「8° の坂と坂の継ぎ目を引っかからず走れること・bot 10 機 3 分で stall 0 件・追従を切ると stall が出る（陰性対照）」。
//   全機（自機 + 仮配置）を配置ファイルの loop 行（坂を上り下りする閉じた周回）へ載せ、xgear.CCSlopeSec 秒走らせる。
//   🔴 機体どうしの当たりだけを切る（地形の stall だけを数える = 渋滞の詰まりを混ぜない）。地形・柵の当たりは残す。
//   数えるもの = 機体の計器（[CC-STALL]・[CC-FALL]・坂の上の最高速と旋回半径）。陰性対照 = xgear.CCGroundFollow 0 で同じ段。
bool AXGearCCGameMode::LoopFollow(AXGearCCPawn* P, const FXGearCCRoute& L, int32& Seg, float LookM)
{
	const int32 N = L.Pts.Num();
	const FVector2D Pos = P->MapXY();
	for (int32 Guard = 0; Guard < N; ++Guard)
	{
		const FVector2D A = L.Pts[Seg], B = L.Pts[(Seg + 1) % N];
		const FVector2D AB = B - A;
		// 🔴 長さ 0 の区間（同じ点が続く）は通り過ぎたことにする。T = 0 のまま止まると、目標がその点の 9m 先に固定され
		//    機体がその点のまわりを回り続ける（C-2N-B 1 回目の坂の試験 = 旋回半径の平均 3.3m の正体）
		if (AB.SizeSquared() < 0.01f) { Seg = (Seg + 1) % N; continue; }
		const float T = FVector2D::DotProduct(Pos - A, AB) / AB.SizeSquared();
		if (T < 1.f) { break; }
		Seg = (Seg + 1) % N;
	}
	const FVector2D A = L.Pts[Seg], B = L.Pts[(Seg + 1) % N];
	const FVector2D AB = B - A;
	const float T = FMath::Clamp(FVector2D::DotProduct(Pos - A, AB) / FMath::Max(AB.SizeSquared(), 1e-4f), 0.f, 1.f);
	FVector2D Cur = A + AB * T;
	float Left = (LookM > 0.f ? LookM : RigLookaheadM) * RigLookScale(P);   // 🔴 C-4H: 速い組は速さに比例
	int32 S = Seg;
	for (int32 Guard = 0; Left > 0.f && Guard < N; ++Guard)
	{
		const FVector2D E = L.Pts[(S + 1) % N];
		const float D = FVector2D::Distance(Cur, E);
		if (D >= Left)
		{
			Cur += (E - Cur).GetSafeNormal() * Left;
			Left = 0.f;
		}
		else
		{
			Left -= D;
			Cur = E;
			S = (S + 1) % N;
		}
	}
	const FVector2D To = Cur - Pos;
	const float Want = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
	const float Err = FRotator::NormalizeAxis(Want - P->MapYawDeg());
	const float Steer = FMath::Clamp(-Err / RigSteerDeg, -1.f, 1.f);
	const float Thr = FMath::Clamp(1.f - FMath::Abs(Err) / RigSlowDeg, RigMinThrottle, 1.f);
	P->SetDrive(Thr, Steer, false, RigWantBoost(L.Pts, Seg, true, P, Err));
	return true;
}

// 🔴 C-2P（Ric 2026-11-15）: 外環の縁 =「壁は無いが落ちない」の止まり方を測る（xgear.CCRig 12）。
//   全機を外環の中心線（半径 xgear.CCEdgeR）の上へ、方位 xgear.CCEdgeAz に並べ、縁へ 10・20・30・45・60°の角を付けて全開で xgear.CCEdgeSec 秒走らせる
//   （前の半分 = 外縁へ・後ろの半分 = 内縁へ・舵は入れない）。出す数 = 当たる前の速さ・当たった後の最小・2 秒後・縁に沿って進んだ道のり・機首が寄った角・落下。
static FString GXGearCCEdgeAz = TEXT("60,75,105,150,165,195,210,255,285,300");   // C-2P: away from gates (0/180), bridge aprons (35/325), island entries (127/233), bases (90/270)
static FAutoConsoleVariableRef CVarXGearCCEdgeAz(TEXT("xgear.CCEdgeAz"), GXGearCCEdgeAz, TEXT("CC 縁の試験: 機体を置く外環の方位°（, 区切り・盤面の座標・東 = 0°）"));
static float GXGearCCEdgeR = 215.f;
static FAutoConsoleVariableRef CVarXGearCCEdgeR(TEXT("xgear.CCEdgeR"), GXGearCCEdgeR, TEXT("CC 縁の試験: 外環の中心線の半径 m"));
static float GXGearCCEdgeSec = 8.f;
static FAutoConsoleVariableRef CVarXGearCCEdgeSec(TEXT("xgear.CCEdgeSec"), GXGearCCEdgeSec, TEXT("CC 縁の試験: 走らせる秒"));

void AXGearCCGameMode::TickEdgeRig(float Dt)
{
	struct FE { float Ang = 0.f; bool bOuter = true; float Az0 = 0.f; float VPrev = 0.f, VBefore = -1.f, VMinAfter = 1e9f, V2s = -1.f, THit = -1.f; int32 Hits0 = 0; float Yaw0 = 0.f; float RMin = 1e9f, RMax = -1e9f; FVector2D PHit = FVector2D::ZeroVector; };
	static TArray<FE> E;
	static const float Angs[5] = { 10.f, 20.f, 30.f, 45.f, 60.f };
	if (RigPhase == 0)
	{
		SlopePawns.Reset();
		E.Reset();
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { SlopePawns.Add(*It); }
		TArray<FString> Az;
		GXGearCCEdgeAz.Replace(TEXT(":"), TEXT(",")).ParseIntoArray(Az, TEXT(","), true);   // ":" also accepted (-ExecCmds splits on commas)
		for (int32 k = 0; k < SlopePawns.Num(); ++k)
		{
			AXGearCCPawn* P = SlopePawns[k];
			FE X;
			X.Ang = Angs[k % 5];
			X.bOuter = (k % 10) < 5;
			X.Az0 = Az.Num() > 0 ? FCString::Atof(*Az[k % Az.Num()]) : float(36 * k);
			const float A = FMath::DegreesToRadians(X.Az0);
			const FVector2D Pos(GXGearCCEdgeR * FMath::Cos(A), GXGearCCEdgeR * FMath::Sin(A));
			// 反時計回りに進む向き = 方位 + 90°。外縁は右 = 角を引く / 内縁は左 = 角を足す
			X.Yaw0 = X.Az0 + 90.f + (X.bOuter ? -X.Ang : X.Ang);
			P->bRigDriven = true;
			P->SetActorEnableCollision(true);
			P->Hull->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
			P->PlaceAt(Pos, X.Yaw0);
			P->ResetSlopeStats();
			P->FallZM = FallZM;
			P->bSlopeStatsOn = true;
			X.Hits0 = P->Move->EdgeHits;
			E.Add(X);
		}
		IConsoleVariable* CvS = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCEdgeScrub"));
		IConsoleVariable* CvA = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCEdgeAlign"));
		UE_LOG(LogTemp, Warning, TEXT("[CC-EDGE] 開始 機体 %d・外環の中心線 r %.0fm・%.0f 秒・全開・舵なし ｜ xgear.CCEdgeScrub %.2f・xgear.CCEdgeAlign %.1f・xgear.CCKitAsset %d"),
		       SlopePawns.Num(), GXGearCCEdgeR, GXGearCCEdgeSec, CvS ? CvS->GetFloat() : -9.f, CvA ? CvA->GetFloat() : -9.f, GXGearCCKitAsset);
		RigPhase = 1;
		RigT = 0.f;
		return;
	}
	for (int32 k = 0; k < SlopePawns.Num() && k < E.Num(); ++k)
	{
		AXGearCCPawn* P = SlopePawns[k];
		if (!P) { continue; }
		FE& X = E[k];
		P->SetDrive(1.f, 0.f, false, GXGearCCRigBoost != 0);   // 🔴 C-4H: xgear.CCRigBoost 1 = ブーストの速さで縁へ（計器は xgear.CCBoostInf 1 で減らさない）
		const float V = P->SpeedMps();
		const FVector2D Q = P->MapXY();
		const float Rr = Q.Size();
		X.RMin = FMath::Min(X.RMin, Rr); X.RMax = FMath::Max(X.RMax, Rr);
		if (X.THit < 0.f && P->Move->EdgeHits > X.Hits0)
		{
			X.THit = RigT; X.VBefore = X.VPrev; X.PHit = Q;
		}
		if (X.THit >= 0.f)
		{
			if (RigT - X.THit <= 1.0f) { X.VMinAfter = FMath::Min(X.VMinAfter, V); }
			if (X.V2s < 0.f && RigT - X.THit >= 2.0f) { X.V2s = V; }
		}
		X.VPrev = V;
	}
	if (RigT >= GXGearCCEdgeSec)
	{
		int32 NFall = 0, NHit = 0;
		float WorstKeep = 1e9f;
		for (int32 k = 0; k < SlopePawns.Num() && k < E.Num(); ++k)
		{
			AXGearCCPawn* P = SlopePawns[k];
			if (!P) { continue; }
			const FE& X = E[k];
			const FVector2D Q = P->MapXY();
			const float Along = (X.THit >= 0.f) ? float(FVector2D::Distance(Q, X.PHit)) : 0.f;
			const float Keep = (X.THit >= 0.f && X.VBefore > 0.1f) ? X.VMinAfter / X.VBefore : -1.f;
			NFall += P->FallCount;
			if (X.THit >= 0.f) { ++NHit; WorstKeep = FMath::Min(WorstKeep, Keep); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-EDGE] 機体 %s ｜ %s へ %2.0f°（方位 %.0f°）｜ %s ｜ 当たる前 %.2f → 1 秒の内の最小 %.2f m/s（保った割合 %.0f%%）→ 2 秒後 %.2f m/s ｜ 当たってから進んだ %.1fm ｜ 機首 %.1f° → %.1f°（寄せた角の和 %.1f°）｜ 半径 %.2f〜%.2fm ｜ 縁に当たった刻み %d・落下 %d"),
			       *P->GetName(), X.bOuter ? TEXT("外縁") : TEXT("内縁"), X.Ang, X.Az0, X.THit >= 0.f ? *FString::Printf(TEXT("%.2f 秒で縁"), X.THit) : TEXT("🔴 縁に届かなかった"),
			       X.VBefore, X.VMinAfter > 1e8f ? -1.f : X.VMinAfter, Keep * 100.f, X.V2s, Along, X.Yaw0, P->MapYawDeg(), P->Move->EdgeAlignDegSum, X.RMin, X.RMax,
			       P->Move->EdgeHits - X.Hits0, P->FallCount);
			P->bSlopeStatsOn = false;
			if (Spawns.IsValidIndex(k)) { P->PlaceAt(Spawns[k].P, Spawns[k].YawDeg); }
			P->Hull->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
			P->SetDrive(0.f, 0.f, true);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-EDGE] 総括 機体 %d・縁に届いた %d ｜ 落下 %d 回 ｜ 当たった後 1 秒の内の速さの保ち方の最小 %.0f%% %s ｜ 挙動の組 %d・ブースト %d（計器を減らさない %d）"),
		       SlopePawns.Num(), NHit, NFall, NHit > 0 ? WorstKeep * 100.f : -1.f, NFall == 0 ? TEXT("✅ 落下 0") : TEXT("🔴 落ちた"), HandIdx(), GXGearCCRigBoost, GXGearCCBoostInf);
		RigNext();
	}
}

static float GXGearCCCoreSec = 90.f;
static FAutoConsoleVariableRef CVarXGearCCCoreSec(TEXT("xgear.CCCoreSec"), GXGearCCCoreSec, TEXT("CC C-4H: コアの内部の試験（xgear.CCRig 15）の長さ s（既定 90）"));

void AXGearCCGameMode::BuildCoreLoops(TArray<FXGearCCRoute>& Out) const
{
	// 内部 = 半径 zone_r・輪の外 = spire_r・回廊の外 = plaza_r（配置ファイルの param）。入口 = 北・南・東・西（幅 12m）。内部の低い遮蔽 4 = 対角・r 17（設計の台本）
	Out.Reset();
	const float Ro = SpireRM, Rp = PlazaRM;
	const float Rc = 0.5f * (Ro + Rp);        // 回廊の中心線
	auto Line = [](TArray<FVector2D>& Pt, const FVector2D& B)
	{
		const FVector2D A = Pt.Last();
		const int32 N = FMath::Max(1, FMath::CeilToInt(FVector2D::Distance(A, B) / 6.f));
		for (int32 i = 1; i <= N; ++i) { Pt.Add(A + (B - A) * (float(i) / float(N))); }
	};
	auto Arc = [](TArray<FVector2D>& Pt, const FVector2D& C, float R, float A0Deg, float A1Deg, bool bFirst)
	{
		const float Len = FMath::Abs(FMath::DegreesToRadians(A1Deg - A0Deg)) * R;
		const int32 N = FMath::Max(2, FMath::CeilToInt(Len / 6.f));
		for (int32 i = bFirst ? 0 : 1; i <= N; ++i)
		{
			const float A = FMath::DegreesToRadians(A0Deg + (A1Deg - A0Deg) * (float(i) / float(N)));
			Pt.Add(C + FVector2D(FMath::Cos(A), FMath::Sin(A)) * R);
		}
	};
	auto Rot = [](const TArray<FVector2D>& In, float Deg) { TArray<FVector2D> O; const float C = FMath::Cos(FMath::DegreesToRadians(Deg)), S = FMath::Sin(FMath::DegreesToRadians(Deg)); for (const FVector2D& Q : In) { O.Add(FVector2D(Q.X * C - Q.Y * S, Q.X * S + Q.Y * C)); } return O; };
	auto Add = [&](const TCHAR* Name, const TArray<FVector2D>& Pt) { FXGearCCRoute R; R.Name = Name; R.Team = 0; R.Pts = Pt; Out.Add(R); };
	// 通り抜け 1: 西の入口 → 中心 → 東の入口 → 回廊を北へ → 北の入口 → 中心 → 南の入口 → 回廊を西へ（入口の中心線から 2m ずらす）
	TArray<FVector2D> T1;
	T1.Add(FVector2D(-Rc, 2.f));
	Line(T1, FVector2D(Rc, 2.f));
	Arc(T1, FVector2D::ZeroVector, Rc, 4.f, 86.f, false);
	Line(T1, FVector2D(-2.f, Rc - 9.f));
	Line(T1, FVector2D(-2.f, -Rc));
	Arc(T1, FVector2D::ZeroVector, Rc, 266.f, 184.f, false);
	Add(TEXT("core_cross_1"), T1);
	TArray<FVector2D> T2;
	for (const FVector2D& Q : T1) { T2.Add(FVector2D(-Q.X, -Q.Y)); }      // 180° 回した写し（東 → 西・南 → 北）
	Add(TEXT("core_cross_2"), T2);
	// 通り抜け 2: 入口から入り、内部で 90° 曲がって隣の入口から出て、回廊で戻る（4 つの向き）
	TArray<FVector2D> Q1;
	Q1.Add(FVector2D(-Rc, 0.f));
	Line(Q1, FVector2D(-20.f, 0.f));
	Arc(Q1, FVector2D(-20.f, 20.f), 20.f, -90.f, 0.f, false);
	Line(Q1, FVector2D(0.f, Rc - 4.f));
	Arc(Q1, FVector2D::ZeroVector, Rc, 94.f, 176.f, false);
	Add(TEXT("core_turn_WN"), Q1);
	Add(TEXT("core_turn_NE"), Rot(Q1, -90.f));
	Add(TEXT("core_turn_ES"), Rot(Q1, 180.f));
	Add(TEXT("core_turn_SW"), Rot(Q1, 90.f));
	// 内部の円（遮蔽の内 = r 10・13 / 遮蔽の外 = r 27。向きは交互）
	TArray<FVector2D> C1, C2, C3, C4;
	Arc(C1, FVector2D::ZeroVector, 10.f, 0.f, 360.f - 360.f / 12.f, true);
	Arc(C2, FVector2D::ZeroVector, 13.f, 360.f, 360.f / 14.f, true);
	Arc(C3, FVector2D::ZeroVector, 27.f, 0.f, 360.f - 360.f / 28.f, true);
	Arc(C4, FVector2D::ZeroVector, 27.f, 540.f, 180.f + 360.f / 28.f, true);
	Add(TEXT("core_circle_r10"), C1);
	Add(TEXT("core_circle_r13"), C2);
	Add(TEXT("core_circle_r27a"), C3);
	Add(TEXT("core_circle_r27b"), C4);
}

void AXGearCCGameMode::TickSlopeRig(float Dt)
{
	XGEAR_GT_SCOPE("CCGameMode.TickSlopeRig");
	if (RigPhase == 0)
	{
		if ((RigStep == 15 || RigStep == 18) && !bCoreLoopsOn)
		{
			// 🔴 C-4H: 周回の道をコアの内部の 10 本に差し替える（終わりに戻す）。内部の床の高さ = 中心の真上から下へ探す
			bCoreLoopsOn = true;
			LoopsSaved = Loops;
			BuildCoreLoops(Loops);
			CoreSecSaved = GXGearCCSlopeSec;
			GXGearCCSlopeSec = GXGearCCCoreSec;
			FHitResult Hc;
			FCollisionQueryParams Pc(SCENE_QUERY_STAT(XGearCCCoreZ), false);
			CoreFloorZM = GetWorld()->LineTraceSingleByChannel(Hc, FVector(0.f, 0.f, 30000.f), FVector(0.f, 0.f, -10000.f), ECC_Visibility, Pc) ? float(Hc.ImpactPoint.Z) / M2Cm : 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-CORE] 開始: 周回 %d 本（通り抜け 6 + 内部の円 4）・内部の半径 %.0fm・輪の外 %.0fm・回廊の外 %.0fm・内部の床の高さ %.2fm ｜ %.0f 秒 ｜ 挙動の組 %d・リグのブースト %d ｜ %d 回目"),
			       Loops.Num(), ZoneRM, SpireRM, PlazaRM, CoreFloorZM, GXGearCCCoreSec, HandIdx(), GXGearCCRigBoost, RigStep == 18 ? 2 : 1);
		}
		if (RigStep == 13)
		{
			// 🔴 C-2P: 2 回目 = 先に可動橋を倒し、0.5 秒待ってから機体を置く。橋の指示は次の刻みの XGearCCExt::Tick で効く =
			//    同じ刻みで置くと葉はまだ立っていて、葉の付け根に置いた機体が立った葉に重なり、押し出しで上へ飛ばされた（実走 rig11a = 落差 46.2m の「降下」・継ぎ目の超過 48.1cm）
			if (!bSlopeBridgeArmed)
			{
				bSlopeBridgeArmed = true;
				if (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCBridge")))
				{
					SlopeBridgeWas = CvBr->GetInt();
					CvBr->SetWithCurrentPriority(1);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 2 回目: 可動橋を倒した姿へ（xgear.CCBridge %d → 1・終わりに戻す）・0.5 秒待ってから機体を置く"), SlopeBridgeWas);
				}
				RigT = 0.f;
				return;
			}
			if (RigT < 0.5f) { return; }
		}
		SlopePawns.Reset();
		SlopeLoop.Reset();
		SlopeSeg.Reset();
		SlopeAdv.Reset(); SlopeStuck.Reset(); SlopeLastAdvT.Reset(); SlopeStuckOn.Reset();
		SlopeDist.Reset(); SlopePrevXY.Reset(); SlopeDropSeen.Reset();
		if (Loops.Num() == 0)
		{
			UE_LOG(LogTemp, Error, TEXT("[CC-SLOPE] 🔴 周回の道（loop 行）が無い = 段 10 を飛ばす（配置ファイル %s）"), *LayoutFile);
			RigNext();
			return;
		}
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
		{
			SlopePawns.Add(*It);
		}
		const int32 NL = Loops.Num();
		const int32 PerLoop = FMath::Max(1, FMath::DivideAndRoundUp(SlopePawns.Num(), NL));
		// 🔴 C-2P: 周回の道が機体の数より多い盤面（増築で 8 → 14 本）= xgear.CCSlopeFrom で載せ始める周回をずらし、2 本のランで全部を走る
		static IConsoleVariable* CvFrom = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCSlopeFrom"));
		int32 From = CvFrom ? FMath::Max(0, CvFrom->GetInt()) : 0;
		if (RigStep == 15) { From = 0; }
		if (RigStep == 18)
		{
			// 🔴 C-4H 段 7: コアの内部の 2 回目 = 1 回目（周回 0 〜 機体の数 − 1）で走らなかった周回を含む後ろの「機体の数」本
			if (NL <= SlopePawns.Num())
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-CORE] 2 回目は走らない: 周回の道 %d 本 ≤ 機体 %d 機（1 回目で全部を走った）"), NL, SlopePawns.Num());
				Loops = LoopsSaved;
				LoopsSaved.Reset();
				bCoreLoopsOn = false;
				GXGearCCSlopeSec = CoreSecSaved;
				RigNext();
				return;
			}
			From = NL - SlopePawns.Num();
		}
		if (RigStep == 13)
		{
			// 🔴 C-2P: 2 回目 = 1 回目（周回 0 〜 機体の数 − 1）で走らなかった周回を含む後ろの「機体の数」本。可動橋を倒した姿にして葉の上の周回を走る
			if (NL <= SlopePawns.Num())
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 2 回目は走らない: 周回の道 %d 本 ≤ 機体 %d 機（1 回目で全部を走った）"), NL, SlopePawns.Num());
				if (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCBridge"))) { CvBr->SetWithCurrentPriority(SlopeBridgeWas); }
				bSlopeBridgeArmed = false;
				RigNext();
				return;
			}
			From = NL - SlopePawns.Num();
		}
		if (NL > SlopePawns.Num() || From > 0)
		{
			FString Nm;
			for (int32 k = 0; k < SlopePawns.Num(); ++k) { Nm += (k ? TEXT("・") : TEXT("")) + Loops[(k + From) % NL].Name; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 周回の道 %d 本 > 機体 %d 機 = このランが走る周回（xgear.CCSlopeFrom %d）: %s"), NL, SlopePawns.Num(), From, *Nm);
		}
		for (int32 k = 0; k < SlopePawns.Num(); ++k)
		{
			AXGearCCPawn* P = SlopePawns[k];
			const int32 Li = (k + From) % NL;
			const FXGearCCRoute& L = Loops[Li];
			const int32 Seg0 = ((L.Pts.Num() * (k / NL)) / PerLoop) % L.Pts.Num();
			const FVector2D A = L.Pts[Seg0], B = L.Pts[(Seg0 + 1) % L.Pts.Num()];
			P->bRigDriven = true;
			P->SetActorEnableCollision(true);
			P->Hull->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
			if (RigStep == 15 || RigStep == 18) { P->PlaceAtLevel(A, FMath::RadiansToDegrees(FMath::Atan2(B.Y - A.Y, B.X - A.X)), CoreFloorZM); }
			else { P->PlaceAt(A, FMath::RadiansToDegrees(FMath::Atan2(B.Y - A.Y, B.X - A.X))); }
			P->bCountFlat = (RigStep == 15 || RigStep == 18);
			P->ResetSlopeStats();
			P->ResetDropCount();   // 🔴 C-4H 段 4: 見た数も 0 に戻す（前は DropCount だけ = 前の着地をもう一度出していた・C-312）
			P->Move->DropEdgeHoldTicks = 0;
			P->Move->WallHits = 0;      // 🔴 C-2P: 前の段（経路の到達）の数を持ち越さない（1 回目の表で自機だけ 壁 63 回 = 経路の合計だった）
			P->Move->FloorHits = 0;
			P->FallZM = FallZM;
			P->bSlopeStatsOn = true;
			SlopeLoop.Add(Li);
			SlopeSeg.Add(Seg0);
			SlopeAdv.Add(0); SlopeStuck.Add(0); SlopeLastAdvT.Add(0.f); SlopeStuckOn.Add(false);
			SlopeDist.Add(0.f); SlopePrevXY.Add(P->MapXY()); SlopeDropSeen.Add(0);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 開始 機体 %d・周回の道 %d 本・%.0f 秒・先読み %.1fm ｜ xgear.CCGroundFollow %d・浮き %.2fm・落下の下限 %.1fm ｜ 機体どうしの当たりは切る（地形と柵は残す）"),
		       SlopePawns.Num(), NL, GXGearCCSlopeSec, GXGearCCSlopeLook, UXGearCCMovement::GroundFollowOn() ? 1 : 0,
		       SlopePawns.Num() > 0 && SlopePawns[0] ? SlopePawns[0]->Move->HoverCm() / M2Cm : HoverM, FallZM);
		RigPhase = 1;
		RigT = 0.f;
		SlopeLogT = 0.f;
		return;
	}
	int32 Stalls = 0, Falls = 0;
	for (int32 k = 0; k < SlopePawns.Num(); ++k)
	{
		AXGearCCPawn* P = SlopePawns[k];
		if (!P) { continue; }
		const FXGearCCRoute& L = Loops[SlopeLoop[k]];
		if (P->FallCount > 0 && P->GetActorLocation().Z / M2Cm < FallZM)
		{
			// 落ちた機体は周回の道の今の区間の始めへ戻す（落ちた回数は残る）
			const FVector2D A = L.Pts[SlopeSeg[k]], B = L.Pts[(SlopeSeg[k] + 1) % L.Pts.Num()];
			P->PlaceAt(A, FMath::RadiansToDegrees(FMath::Atan2(B.Y - A.Y, B.X - A.X)));
		}
		{
			// 🔴 C-2P: 落とし口の降下 = 降りるたびに 1 行（周回の始めからの秒と水平の道のり = 橋の経路の到達時間の元）
			const FVector2D Q = P->MapXY();
			SlopeDist[k] += FVector2D::Distance(SlopePrevXY[k], Q);
			SlopePrevXY[k] = Q;
			if (P->Move->DropCount > SlopeDropSeen[k])
			{
				SlopeDropSeen[k] = P->Move->DropCount;
				UE_LOG(LogTemp, Warning, TEXT("[CC-DROP] 降下 %d 回目: 機体 %s 役割 %s 周回 %s ｜ 周回の始め（止まった所）から %.2f 秒・水平の道のり %.1fm ｜ 落差 %.1fm を %.2f 秒 ｜ 着地 (%.1f, %.1f) 高さ %.2fm"),
				       SlopeDropSeen[k], *P->GetName(), Roles[P->RoleIdx].Key, *L.Name, RigT, SlopeDist[k], P->Move->LastDropM, P->Move->LastDropSec,
				       Q.X, Q.Y, float(P->GetActorLocation().Z) / M2Cm);
			}
		}
		const int32 SegBefore = SlopeSeg[k];
		LoopFollow(P, L, SlopeSeg[k], GXGearCCSlopeLook);
		const int32 NP = L.Pts.Num();
		const int32 Adv = (SlopeSeg[k] - SegBefore + NP) % NP;
		if (Adv > 0)
		{
			SlopeAdv[k] += Adv;
			SlopeLastAdvT[k] = RigT;
			SlopeStuckOn[k] = false;
		}
		else if (RigT - SlopeLastAdvT[k] > 8.f && !SlopeStuckOn[k])
		{
			// 🔴 区間が 8 秒進まない = 回っている・引っかかっている（速さが出ていても stall に数えられない = 1 回目の試験の穴）
			SlopeStuckOn[k] = true;
			++SlopeStuck[k];
			const FVector2D Q = P->MapXY();
			UE_LOG(LogTemp, Warning, TEXT("[CC-STUCK] %s 周回 %s 区間 %d/%d が 8 秒進まない ｜ 位置 (%.1f, %.1f) 高さ %.2fm・速さ %.2f m/s・足元の傾き %.1f°"),
			       *P->GetName(), *L.Name, SlopeSeg[k], NP, Q.X, Q.Y, P->GetActorLocation().Z / M2Cm, P->SpeedMps(), P->Move->FloorTiltDeg);
		}
		Stalls += P->StallCount;
		Falls += P->FallCount;
	}
	SlopeLogT += Dt;
	if (SlopeLogT >= 30.f)
	{
		SlopeLogT = 0.f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] t=%.0f stall %d 回・落下 %d 回（累計・全機）"), RigT, Stalls, Falls);
	}
	if (RigT >= GXGearCCSlopeSec)
	{
		float RampT = 0.f, RampV = 0.f, RMin = 1e9f, SeamMax = 0.f;
		double RSum = 0.0;
		int32 RN = 0, NStallPawns = 0, NStuck = 0, NStuckPawns = 0, SeamN = 0;
		double LapsMin = 1e9, LapsSum = 0.0;
		TArray<float> AllRampV;
		for (int32 k = 0; k < SlopePawns.Num(); ++k)
		{
			AXGearCCPawn* P = SlopePawns[k];
			if (!P) { continue; }
			RampT += P->RampTimeS;
			RampV = FMath::Max(RampV, P->RampMaxSpeedMps);
			RSum += P->RampTurnRSum;
			RN += P->RampTurnN;
			RMin = FMath::Min(RMin, P->RampTurnRMin);
			NStallPawns += (P->StallCount > 0) ? 1 : 0;
			NStuck += SlopeStuck[k];
			NStuckPawns += (SlopeStuck[k] > 0) ? 1 : 0;
			SeamMax = FMath::Max(SeamMax, P->SeamExcessMaxCm);
			SeamN += P->SeamExcessN;
			AllRampV.Append(P->RampSpeedSamples);
			const double Laps = double(SlopeAdv[k]) / FMath::Max(1, Loops[SlopeLoop[k]].Pts.Num());
			LapsMin = FMath::Min(LapsMin, Laps);
			LapsSum += Laps;
			TArray<float> V = P->RampSpeedSamples;
			V.Sort();
			const float P10 = V.Num() > 0 ? V[FMath::Clamp(int32(V.Num() * 0.1f), 0, V.Num() - 1)] : -1.f;
			if (P->Move->DropCount > 0)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-DROP] 機体 %s 周回 %s ｜ 落とし口の降下 %d 回・直近 %.1fm を %.2f 秒（重力・着地の損傷なし）｜ 落とし口の縁で高さを保った刻み %d"),
				       *P->GetName(), *Loops[SlopeLoop[k]].Name, P->Move->DropCount, P->Move->LastDropM, P->Move->LastDropSec, P->Move->DropEdgeHoldTicks);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 機体 %s 役割 %s 周回 %s ｜ 周回 %.2f 回・区間が進まない %d 回 ｜ stall %d・落下 %d ｜ 坂の上 %.1fs・最高速 %.2f m/s・押している間の下位 10%% %.2f m/s（標本 %d）｜ 継ぎ目の超過 最大 %.1fcm（%.1f, %.1f）・2cm 超 %d フレーム ｜ 壁 %d 回・床に近い面 %d 回"),
			       *P->GetName(), Roles[P->RoleIdx].Key, *Loops[SlopeLoop[k]].Name, Laps, SlopeStuck[k], P->StallCount, P->FallCount,
			       P->RampTimeS, P->RampMaxSpeedMps, P10, V.Num(), P->SeamExcessMaxCm, P->SeamExcessXY.X, P->SeamExcessXY.Y, P->SeamExcessN,
			       P->Move->WallHits, P->Move->FloorHits);
			// 🔴 当たりを戻す前に出撃点へ散らす: 試験中は機体どうしが重なって走る = 重なったまま当たりを戻すと
			//    押し出し（めり込みの解消）で柵の外へ飛ばされる（1 回目の試験の終わりの [CC-FALL] = (45.8, 34.1) の正体）
			P->bSlopeStatsOn = false;
			if (Spawns.IsValidIndex(k)) { P->PlaceAt(Spawns[k].P, Spawns[k].YawDeg); }
			P->Hull->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
			P->SetDrive(0.f, 0.f, true);
		}
		AllRampV.Sort();
		const float AllP10 = AllRampV.Num() > 0 ? AllRampV[FMath::Clamp(int32(AllRampV.Num() * 0.1f), 0, AllRampV.Num() - 1)] : -1.f;
		const float AllMin = AllRampV.Num() > 0 ? AllRampV[0] : -1.f;
		if (RigStep == 15 || RigStep == 18)
		{
			int32 WallSum = 0;
			for (AXGearCCPawn* P2 : SlopePawns) { if (P2) { WallSum += P2->Move->WallHits; P2->bCountFlat = false; } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-CORE] 総括 %.0f 秒・機体 %d ｜ stall %d 回（%d 機）・落下 %d 回・区間が進まない %d 回（%d 機）｜ 周回 最少 %.2f 回 / 平均 %.2f 回 ｜ 壁 %d 回 ｜ 最高速 %.2f m/s・押している間の下位 10%% %.2f m/s・最低 %.2f m/s（標本 %d）｜ 旋回半径 平均 %.1fm / 最小 %.1fm（標本 %d）｜ 周回の道 %d 本 ｜ 挙動の組 %d・リグのブースト %d ｜ %d 回目（走った周回 %d 本目から %d 本）"),
			       RigT, SlopePawns.Num(), Stalls, NStallPawns, Falls, NStuck, NStuckPawns,
			       SlopePawns.Num() > 0 ? LapsMin : 0.0, SlopePawns.Num() > 0 ? LapsSum / SlopePawns.Num() : 0.0, WallSum,
			       RampV, AllP10, AllMin, AllRampV.Num(), RN > 0 ? float(RSum / RN) : 0.f, RN > 0 ? RMin : 0.f, RN, Loops.Num(), HandIdx(), GXGearCCRigBoost,
			       RigStep == 18 ? 2 : 1, SlopeLoop.Num() > 0 ? SlopeLoop[0] : 0, SlopePawns.Num());
			Loops = LoopsSaved;
			LoopsSaved.Reset();
			bCoreLoopsOn = false;
			GXGearCCSlopeSec = CoreSecSaved;
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 総括 %.0f 秒・機体 %d ｜ stall %d 回（%d 機）・落下 %d 回・区間が進まない %d 回（%d 機）｜ 周回 最少 %.2f 回 / 平均 %.2f 回 ｜ 坂の上の時間 計 %.0fs・最高速 %.2f m/s・押している間の下位 10%% %.2f m/s・最低 %.2f m/s（標本 %d）｜ 旋回半径 平均 %.1fm / 最小 %.1fm（標本 %d）｜ 継ぎ目の超過 最大 %.1fcm・2cm 超 %d フレーム ｜ 周回の道 %d 本 ｜ xgear.CCGroundFollow %d"),
			       RigT, SlopePawns.Num(), Stalls, NStallPawns, Falls, NStuck, NStuckPawns,
			       SlopePawns.Num() > 0 ? LapsMin : 0.0, SlopePawns.Num() > 0 ? LapsSum / SlopePawns.Num() : 0.0,
			       RampT, RampV, AllP10, AllMin, AllRampV.Num(), RN > 0 ? float(RSum / RN) : 0.f,
			       RN > 0 ? RMin : 0.f, RN, SeamMax, SeamN, Loops.Num(), UXGearCCMovement::GroundFollowOn() ? 1 : 0);
		}
		{
			// 🔴 C-4H: ブーストの数（総括の行の形は変えない = ゲートが読む）
			int32 BN = 0; float BS = 0.f, VTop = 0.f;
			for (AXGearCCPawn* P2 : SlopePawns) { if (P2) { BN += P2->Move->BoostStarts; BS += P2->Move->BoostUsedSec; VTop = FMath::Max(VTop, P2->Move->BoostVMaxMps); } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOOST] 坂の周回（段 %d）: 挙動の組 %d・リグのブースト %s ｜ 点火 %d 回・計 %.1f 秒（全機・起動からの累計）｜ ブーストの最高速の最大 %.2f m/s"),
			       RigStep, HandIdx(), GXGearCCRigBoost != 0 ? TEXT("使う") : TEXT("使わない"), BN, BS, VTop);
		}
		if (RigStep == 13)
		{
			if (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCBridge")))
			{
				CvBr->SetWithCurrentPriority(SlopeBridgeWas);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 2 回目 終わり: 可動橋を元の姿へ（xgear.CCBridge %d）"), SlopeBridgeWas);
				bSlopeBridgeArmed = false;
			}
		}
		RigNext();
	}
}

// ════ 批評役に渡す框（段 8・C-2R）════
//   配置ファイルの frame 行を順に撮る。aerial = 置いたカメラ（位置・向き・俯角・水平画角）/ chase = 製品のカメラ（機体を置いて止める）。
//   各框で、カメラの位置・向き・画角と、要所（拠点・コア ほか）が画面のどこに写るかを [CC-FRAME] に出す
//   = 枚から数を読む道具が使う（射影を自前で計算し直して、この行と 2 通りで照合できる）。毎ラウンド同じ框で撮る。
void AXGearCCGameMode::TickFrameRig(float Dt, AXGearCCPawn* P)
{
	XGEAR_GT_SCOPE("CCGameMode.TickFrameRig");
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC)
	{
		RigNext();
		return;
	}
	if (RigPhase == 0)
	{
		FrameIdx = 0; RigPhase = 1; RigT = 0.f;
		if (!GXGearCCFrameExtra.IsEmpty() && !bFrameExtraAdded)
		{
			// C-2N-D: 確認と書き出しのための框（配置ファイルの框は全部コアの側を向く = 縁・門・遮蔽を正面から撮る框が無い）
			TArray<FString> Fs;
			GXGearCCFrameExtra.ParseIntoArray(Fs, TEXT("~"), true);
			int32 NAdd = 0;
			for (const FString& Sx : Fs)
			{
				TArray<FString> Px;
				Sx.ParseIntoArray(Px, TEXT("/"), false);
				if (Px.Num() < 8) { UE_LOG(LogTemp, Error, TEXT("[CC-FRAME] 🔴 足す框の書き方が違う: %s"), *Sx); continue; }
				FXGearCCFrame Fr;
				Fr.Name = Px[0]; Fr.Kind = Px[1]; Fr.P = FVector2D(FCString::Atof(*Px[2]), FCString::Atof(*Px[3]));
				Fr.ZM = FCString::Atof(*Px[4]); Fr.YawDeg = FCString::Atof(*Px[5]); Fr.PitchDeg = FCString::Atof(*Px[6]); Fr.Fov = FCString::Atof(*Px[7]);
				Frames.Add(Fr);
				++NAdd;
			}
			bFrameExtraAdded = true;
			UE_LOG(LogTemp, Warning, TEXT("[CC-FRAME] 足した框 %d 枚（xgear.CCFrameExtra・配置ファイルは変えていない）"), NAdd);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-FRAME] 開始: 框 %d 枚（配置ファイルの frame 行）"), Frames.Num());
		if (Frames.Num() == 0)
		{
			UE_LOG(LogTemp, Error, TEXT("[CC-FRAME] 🔴 frame 行が無い = 撮れない"));
			RigNext();
		}
		return;
	}
	if (FrameIdx >= Frames.Num())
	{
		if (GXGearCCFrameAB != -999) { GXGearCCScenery = -1; }   // A/B の後は既定（全部）へ戻す
		if (!GXGearCCFrameABCmdA.IsEmpty()) { RunAbCmds(AbStateCount() > 1); }   // A/B の後は B（改訂の状態）で終える。B が複数 = 切り分け → A で終える
		PC->SetViewTarget(P);
		if (FrameCam) { FrameCam->Destroy(); FrameCam = nullptr; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-FRAME] 終了: %d 枚"), Frames.Num());
		RigNext();
		return;
	}
	const FXGearCCFrame& F = Frames[FrameIdx];
	const bool bAerial = (F.Kind == TEXT("aerial"));
	const float SettleSec = 1.5f;   // 置き直しの後、カメラの遅れと遠景の詳細度が落ち着くまで
	if (RigPhase == 1)
	{
		if (!GXGearCCFrameOnly.IsEmpty())   // C-2N-B: 撮る框を絞る（切り分けのランを短くする）
		{
			static const TCHAR* OnlyDelims[] = { TEXT(","), TEXT(":"), TEXT("/"), TEXT(" ") };   // 起動の引数（-ExecCmds は , で区切る）では : を使う
			TArray<FString> Only;
			GXGearCCFrameOnly.ParseIntoArray(Only, OnlyDelims, 4, true);
			bool bKeep = false;
			for (const FString& O : Only) { if (O.TrimStartAndEnd() == F.Name) { bKeep = true; break; } }
			if (!bKeep) { ++FrameIdx; return; }
		}
		if (bAerial)
		{
			if (!FrameCam)
			{
				FActorSpawnParameters SP;
				SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				FrameCam = GetWorld()->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP);
			}
			if (FrameCam)
			{
				FrameCam->SetActorLocationAndRotation(MapToWorld(F.P, F.ZM * M2Cm), FRotator(F.PitchDeg, MapYawToWorld(F.YawDeg), 0.f));
				UCameraComponent* Cam = FrameCam->GetCameraComponent();
				Cam->SetFieldOfView(F.Fov > 1.f ? F.Fov : 75.f);
				Cam->SetConstraintAspectRatio(false);
				if (F.OrthoM > 0.f)   // 設計の描画と同じ投影で撮る（透視で撮ると描いた絵と重ならない）
				{
					// 🔴 この起動の画面では OrthoWidth が縦の幅に掛かった（860m を入れたら横 1,530m = 860 × 1600/900 = 射影の行で実測）。
					//    設計の ortho_scale は横の幅 = 画面の縦横比で割って入れる（確かめ = [CC-FRAME] の射影: 拠点 A が y ≈ 450 + 196 ÷ (860/1600)）
					int32 VX = 0, VY = 0;
					PC->GetViewportSize(VX, VY);
					const float Aspect = (VX > 0 && VY > 0) ? float(VX) / float(VY) : (16.f / 9.f);
					Cam->SetProjectionMode(ECameraProjectionMode::Orthographic);
					Cam->SetOrthoWidth(F.OrthoM * M2Cm / Aspect);
				}
				else
				{
					Cam->SetProjectionMode(ECameraProjectionMode::Perspective);
				}
				PC->SetViewTarget(FrameCam);
			}
		}
		else
		{
			PC->SetViewTarget(P);
			{
				// 🔴 C-2P: 新盤面（設計の道具）の框の z = その点の床の高さ = 手掛かりに使う。盤面 A の框は z を書いていない（0）= 前のまま
				const FString* BdF = Params.Find(TEXT("builder"));
				if (BdF && *BdF == TEXT("kit")) { P->PlaceAtLevel(F.P, F.YawDeg, F.ZM); }
				else { P->PlaceAt(F.P, F.YawDeg); }
			}
			P->bRigDriven = true;
			P->SetDrive(0.f, 0.f, true);
		}
		if (GXGearCCFrameAB != -999 || !GXGearCCFrameABCmdA.IsEmpty())   // A/B の 1 枚目 = A
		{
			FrameAbIdx = 0;
			if (GXGearCCFrameAB != -999) { GXGearCCScenery = GXGearCCFrameAB; }
			if (!GXGearCCFrameABCmdA.IsEmpty()) { RunAbCmds(true); }
		}
		RigPhase = 2; RigT = 0.f;
	}
	else if (RigPhase == 2)
	{
		if (!bAerial) { P->SetDrive(0.f, 0.f, true); }
		// 同じランの中の A/B（xgear.CCFrameAB）: A → B → A。切り替えた後は 0.6s 待つ（TAA の履歴が落ち着くまで）
		const bool bAB = (GXGearCCFrameAB != -999) || !GXGearCCFrameABCmdA.IsEmpty();
		const int32 NB = AbStateCount();
		const FString AbSfx = (FrameAbIdx == 0) ? FString(TEXT("_A")) : (FrameAbIdx == NB + 1) ? FString(TEXT("_A2"))
		                    : (NB == 1) ? FString(TEXT("_B")) : FString::Printf(TEXT("_B%d"), FrameAbIdx);
		// 🔴 L-A で見つけた汚れ（ラン 1）: 撮影の要求は「このフレームの描画の終わり」に撮られる。要求と同じフレームで次の状態のコマンドを流すと、
		//    すぐ効く物（ShowFlag・自機のカメラの後処理 = 自機の Tick がゲームモードの後）が次の状態のまま撮られた
		//    （B6 = 空+霧 の枚に次の B7 の後処理が混ざり、B8 = 後処理の枚が次の B9 の「後処理なし・ブルームなし」で撮れた）。
		//    → 要求したら、撮れた（要求が消えた）のを見てから 2 フレーム置いて次へ進む
		if (ShotPendingFrames >= 0)
		{
			if (FScreenshotRequest::IsScreenshotRequested()) { return; }
			if (++ShotPendingFrames < 2) { return; }
			ShotPendingFrames = -1;
			if (bAB && FrameAbIdx < NB + 1)
			{
				++FrameAbIdx;
				const bool bBack = (FrameAbIdx == NB + 1);   // 最後の 1 枚 = A2（建てたままへ戻した枚）
				if (GXGearCCFrameAB != -999) { GXGearCCScenery = bBack ? GXGearCCFrameAB : -1; }
				if (!GXGearCCFrameABCmdA.IsEmpty()) { RunAbCmds(bBack, FrameAbIdx - 1); }
				RigT = 0.f;
				return;
			}
			FrameAbIdx = 0;
			RigPhase = 3; RigT = 0.f;
			return;
		}
		if (RigT >= (bAB && FrameAbIdx > 0 ? GXGearCCFrameABSettle : SettleSec))
		{
			// 切り替えは Tick の頭（ApplyScenery）が配る = ここでは待つだけ
			if (bAB && LastScenery != GXGearCCScenery) { return; }
			const FString File = FPaths::ProjectSavedDir()
				/ FString::Printf(TEXT("Screenshots/XGearAuto/frame_%02d_%s%s.png"), FrameIdx, *F.Name, bAB ? *AbSfx : TEXT(""));
			FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/false, /*bAddFilenameSuffix=*/false);
			XGearPerf::NoteArtifact(TEXT("框の撮影"), 0.8f);
			int32 VX = 0, VY = 0;
			PC->GetViewportSize(VX, VY);
			APlayerCameraManager* CamMgr = PC->PlayerCameraManager;
			const FVector CL = CamMgr ? CamMgr->GetCameraLocation() : FVector::ZeroVector;
			const FRotator CR = CamMgr ? CamMgr->GetCameraRotation() : FRotator::ZeroRotator;
			const float CF = CamMgr ? CamMgr->GetFOVAngle() : 0.f;
			const FVector2D CM = WorldToMap(CL);
			const FString* SH = Params.Find(TEXT("spire_h"));
			const float SpireH = SH ? FCString::Atof(**SH) : 18.f;
			FString Proj;
			auto AddProj = [&](const FString& Name, const FVector2D& M, float ZM)
			{
				FVector2D Px(-1.f, -1.f);
				const bool bOn = PC->ProjectWorldLocationToScreen(MapToWorld(M, ZM * M2Cm), Px);
				Proj += FString::Printf(TEXT(" %s=%.1f,%.1f,%d"), *Name, Px.X, Px.Y, bOn ? 1 : 0);
			};
			for (const FXGearCCSite& S : Sites) { AddProj(S.Name, S.P, 0.f); }
			AddProj(TEXT("core_top"), FVector2D::ZeroVector, SpireH);
			UE_LOG(LogTemp, Warning,
			       TEXT("[CC-FRAME] 框 %d/%d name=%s kind=%s file=%s ｜ cam map=(%.2f,%.2f,%.2f) yaw=%.2f pitch=%.2f fov=%.3f view=%dx%d ｜ 投影%s ｜ scenery=%d"),
			       FrameIdx + 1, Frames.Num(), *F.Name, *F.Kind, *FPaths::GetCleanFilename(File), CM.X, CM.Y, CL.Z / M2Cm,
			       FRotator::NormalizeAxis(-CR.Yaw), CR.Pitch, CF, VX, VY, *Proj, GXGearCCScenery);
			ShotPendingFrames = 0;   // 撮れるまで待つ（上）
			return;
		}
	}
	else
	{
		if (RigT >= 0.6f) { ++FrameIdx; RigPhase = 1; RigT = 0.f; }
	}
}

// ════ 実キーの経路のリグ（段 7）════
//   PlayerController の入力の口へ実キーを入れる（APlayerController::InputKey = ビューポートが内部で呼ぶのと同じ口）。
//   押している間は毎フレーム入れ直す（1 回だけだと次のフレームで消えることがある = PRISMFALL の SynthW と同じ作法）。
//   機体は bRigDriven を外す = AXGearCCPawn::PollInput がキーを読む。確認部屋のキーは TickPracticeKeys が読む。
void AXGearCCGameMode::KeyInject(const FKey& K, bool bDown)
{
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		PC->InputKey(FInputKeyParams(K, bDown ? IE_Pressed : IE_Released, bDown ? 1.0 : 0.0, false));
	}
}

// ════ 🔴 C-4H: ブーストの計器のリグ（段 16）════
//   旋回半径・最高速のリグは計器を減らさない設定（xgear.CCBoostInf）で測る = 計器そのもの（Ric が選ぶ「長さ・回復」の数）はここで測る。
//   役割ごとに: ① 押し続けて切れるまでの秒 = BoostSec ② 押したまま 1 秒 = 再点火しない ③ 離して満になるまでの秒 = 待ち + 回復
//   ④ 計器が点火の下限より少ない間に押しても点火しない。場所 = 裏道（最高速のリグと同じ）。押すのは機体の操縦の口（SetDrive = 入力の先の同じ変数）
void AXGearCCGameMode::TickBoostRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)
{
	const float Sx = (S0.P.X <= 0.f) ? 1.f : -1.f;
	UXGearCCMovement* M = P->Move;
	if (RigPhase == 0)
	{
		if (RigSub == 0) { BoostOk = 0; BoostNg = 0; }
		if (RigSub >= RoleCount())
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOOST-RIG] 判定 %s ブーストの計器 %d / %d 行 ｜ 挙動の組 %d"), BoostNg == 0 ? TEXT("✅") : TEXT("🔴"), BoostOk, BoostOk + BoostNg, HandIdx());
			P->ApplyRole(0);
			RigNext();
			return;
		}
		GXGearCCBoostInf = 0;
		P->ApplyRole(RigSub);
		if (!M->HasBoost())
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOOST-RIG] 役割 %s: 挙動の組 %d = ブースト無し（測る物が無い）"), Roles[RigSub].Key, HandIdx());
			++RigSub;
			return;
		}
		P->PlaceAt(FVector2D(S0.P.X + Sx * 33.f, -66.f), 90.f);
		BoostStarts0 = M->BoostStarts;
		bBoostPressDone = false;
		RigPhase = 1; RigT = 0.f;
		return;
	}
	auto Row = [&](bool bOk, const FString& Msg)
	{
		(bOk ? BoostOk : BoostNg)++;
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOOST-RIG] %s 役割 %s: %s"), bOk ? TEXT("✅") : TEXT("🔴"), Roles[RigSub].Key, *Msg);
	};
	if (RigPhase == 1)
	{
		// ① 押し続ける → 切れるまで
		P->SetDrive(1.f, 0.f, false, true);
		if (RigT > 0.1f && !M->bBoosting)
		{
			BoostT0 = RigT;
			Row(FMath::Abs(BoostT0 - M->BoostSec) <= 0.08f && M->BoostMeter <= 0.001f && M->bBoostLock && M->BoostStarts - BoostStarts0 == 1,
			    FString::Printf(TEXT("押し続けて切れるまで %.2f 秒（設計 %.2f 秒 ±0.08）・計器 %.2f・点火 %d 回・空の錠 %d ｜ そのときの速さ %.2f m/s（ブーストの最高速 %.2f）"),
			                    BoostT0, M->BoostSec, M->BoostMeter, M->BoostStarts - BoostStarts0, M->bBoostLock ? 1 : 0, M->FwdSpeedMps, M->BoostVMaxMps));
			RigPhase = 2; RigT = 0.f;
		}
		else if (RigT > 12.f) { Row(false, TEXT("12 秒 押しても切れない")); RigPhase = 2; RigT = 0.f; }
	}
	else if (RigPhase == 2)
	{
		// ② 押したまま 1 秒 = 再点火しない（計器は回復していく）
		P->SetDrive(1.f, 0.f, false, true);
		if (RigT >= 1.0f)
		{
			Row(M->BoostStarts - BoostStarts0 == 1 && !M->bBoosting,
			    FString::Printf(TEXT("押したまま 1.0 秒: 点火 %d 回のまま（1 が条件 = 離すまで再点火しない）・計器 %.2f"), M->BoostStarts - BoostStarts0, M->BoostMeter));
			RigPhase = 3; RigT = 0.f; BoostT1 = -1.f;
		}
	}
	else if (RigPhase == 3)
	{
		// ③ 離して止まる → 満になるまでの秒。④ 途中（計器が点火の下限の半分を超えた所）で 0.2 秒 押す = 点火しない
		const bool bPressWin = !bBoostPressDone && M->BoostMeter >= 0.5f * M->BoostMinStart && M->BoostMeter < M->BoostMinStart - 0.03f;
		if (bPressWin && BoostT1 < 0.f) { BoostT1 = RigT; BoostStartsAtPress = M->BoostStarts; BoostMeterAtPress = M->BoostMeter; }
		const bool bPress = (BoostT1 >= 0.f && RigT - BoostT1 <= 0.2f && !bBoostPressDone);
		if (BoostT1 >= 0.f && RigT - BoostT1 > 0.2f && !bBoostPressDone)
		{
			bBoostPressDone = true;
			Row(M->BoostStarts == BoostStartsAtPress,
			    FString::Printf(TEXT("点火の下限: 計器 %.2f（下限 %.2f より少ない）で 0.2 秒 押す → 点火 %d 回（0 が条件）"), BoostMeterAtPress, M->BoostMinStart, M->BoostStarts - BoostStartsAtPress));
		}
		// 押す間だけブレーキを離す（ブレーキ中はブーストが効かない = 押した事にならない）
		P->SetDrive(0.f, 0.f, !bPress, bPress);
		if (M->BoostMeter >= 0.999f)
		{
			// 押したまま 1 秒の間も「ブーストを切ってからの秒」は進んでいる = 待ち + 回復 の起点は切れた時
			const float Tot = RigT + 1.0f, Exp = M->BoostRegenDelay + M->BoostRegenSec;
			Row(FMath::Abs(Tot - Exp) <= 0.12f && bBoostPressDone,
			    FString::Printf(TEXT("切れてから満になるまで %.2f 秒（設計 = 待ち %.2f + 回復 %.2f = %.2f 秒 ±0.12）・点火の下限の行を測った %d"),
			                    Tot, M->BoostRegenDelay, M->BoostRegenSec, Exp, bBoostPressDone ? 1 : 0));
			++RigSub; RigPhase = 0; RigT = 0.f;
		}
		else if (RigT > 20.f) { Row(false, TEXT("20 秒 待っても満にならない")); ++RigSub; RigPhase = 0; RigT = 0.f; }
	}
}

// ════ 🔴 C-4H: エイムのリグ（段 14）════
//   合成のマウス入力（カウント）を PlayerController の入力の口（InputKey の軸）へ入れる = 製品の経路（PlayerInput → GetInputMouseDelta → 機体の TickAim → カメラ）をそのまま通す。
//   機体は bRigDriven を外す。測る物 = ① 中立（入力なし = 照準 0）② 入れたカウント = 機体が受け取ったカウント ③ 角 = カウント × 感度
//   ④ 視点が定まる（入力を止めた後の行き過ぎ・止まるまでの秒）⑤ 船体を回したときの視点（組ごとの決まり）⑥ 上下と限り ⑦ 中クリックで船首へ ⑧ 保持 = 付き直し
void AXGearCCGameMode::AimInject(const FKey& Axis, double Counts, float Dt)
{
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		PC->InputKey(FInputKeyParams(Axis, Counts, Dt, 1));
	}
}

void AXGearCCGameMode::TickAimRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)
{
	// 🔴 C-4H 段 2: ブレーキは B（Space はブーストになった = 前の作りのまま Space を押すと走りながら測る事になる）。止まっている前提の行には速さの証人
	// 🔴 キーは「このフレームに押しているか」を段ごとに 1 つずつ決め、関数の終わりで 1 回だけ入れる。
	//    同じフレームに押しと離しを入れるとキーが押されたまま残る（C-4H で 2 度目 = 段 2 の 1 本目: 段 9 の B・段 10 の Shift と D が残り、
	//    速さ 0・船体が回り続けた = 自由アングルの不具合に見えた）
	bool KB = false, KW = false, KA = false, KD = false, KSh = false, KMMB = false;
	auto Keys = [&]()
	{
		KeyInject(EKeys::B, KB); KeyInject(EKeys::W, KW); KeyInject(EKeys::A, KA); KeyInject(EKeys::D, KD);
		KeyInject(EKeys::LeftShift, KSh); KeyInject(EKeys::MiddleMouseButton, KMMB);
	};
	const FAimSet& A = Aim();
	auto Row = [&](bool bOk, const FString& Msg)
	{
		if (bOk) { ++AimOk; } else { ++AimNg; AimBad += Msg.Left(40) + TEXT(" / "); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] %s %s"), bOk ? TEXT("✅") : TEXT("🔴"), *Msg);
	};
	auto Next = [&]()
	{
		++AimStep; AimT = 0.f; AimInj = 0.0; AimInjY = 0.0; AimIn0 = P->AimInX; AimMaxAbs = 0.f; AimLastFastT = 0.f; AimPrevRel = P->ViewYawRelDeg();
		AimViewAcc = 0.f; AimHullAcc = 0.f; AimSub = 0; AimWall0 = P->Move->WallHits; AimRetRate = 0.f; AimRetDuring = false;
	};
	if (RigPhase == 0)
	{
		P->ApplyRole(0);
		P->PlaceAt(S0.P, S0.YawDeg);
		P->bRigDriven = false;
		AimStep = 0; AimOk = 0; AimNg = 0; AimT = 0.f; AimBad.Reset(); AimSub = 0; AimFlickPass = 0;
		AimPrevView = P->ViewYawW; AimPrevHull = P->GetActorRotation().Yaw; AimViewAcc = 0.f; AimHullAcc = 0.f;
		AimWall0 = P->Move->WallHits; AimRetRate = 0.f; AimRetDuring = false;
		// 自由アングルの設定を控え、既定（押している間・なめらか・保持の組の数）で測る。終わりに戻す
		AimSaved[0] = GXGearCCFreeLookToggle; AimSaved[1] = GXGearCCFreeLookReturn; AimSaved[2] = GXGearCCHand; AimSaved[3] = GXGearCCAim;
		AimSavedNums = GXGearCCFreeLookNums;
		GXGearCCFreeLookToggle = -1; GXGearCCFreeLookReturn = -1; GXGearCCFreeLookNums = -1;
		RigPhase = 1;
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] 開始 エイムの組 %d「%s」Mode %d・感度 %.4f °/カウント・追従 %.3f s ｜ 挙動の組 %d ｜ 自由アングル %s・離したとき %s・数 = %s（感度 %.4f °/カウント）｜ 入力 = 合成のマウスの軸（PlayerController::InputKey）・ブレーキ = B"),
		       AimIdx(), A.Name, A.Mode, AimSensDeg(), AimTauSec(), HandIdx(), FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"),
		       FreeLookReturnName(FreeLookReturn()), FreeLookNums() == 1 ? TEXT("照準と同じ") : TEXT("保持の組"), FreeLookSens());
		if (A.Mode == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] 判定 ✅ エイム 0 / 0 段（エイムの組 0 = 無し = 測る物が無い）"));
			GXGearCCFreeLookToggle = AimSaved[0]; GXGearCCFreeLookReturn = AimSaved[1]; GXGearCCFreeLookNums = AimSavedNums;
			P->bRigDriven = true;
			RigNext();
		}
		Keys();   // 全部 離す
		return;
	}
	AimT += Dt;
	const float Rel = P->ViewYawRelDeg();
	// 🔴 視点の動きは世界に対するカメラの向きで測る（船体が動いても視点が動いたかどうかが読める）
	const float DView = FRotator::NormalizeAxis(P->ViewYawW - AimPrevView);
	AimPrevView = P->ViewYawW;
	AimViewAcc += DView;
	const float HullNow = P->GetActorRotation().Yaw;
	AimHullAcc += FRotator::NormalizeAxis(HullNow - AimPrevHull);
	AimPrevHull = HullNow;
	const float RateDps = FMath::Abs(DView) / FMath::Max(Dt, 1e-4f);
	AimPrevRel = Rel;
	const float Sens = AimSensDeg();
	const float Tau = AimTauSec();
	const float Hull = HullNow;
	const FAimSet& FS = FreeLookSet();
	const float FSens = FMath::Max(FreeLookSens(), 1e-4f);
	const float VMax = P->Move->VMaxMps;
	const int32 Walls = P->Move->WallHits - AimWall0;
	// 走りながら測る段の置き場 = 裏道（幅 18m・長さ 148m のまっすぐ）の西寄りから北向き（実キーのリグと同じ所）。
	// 🔴 実走の軌跡（段 2 の 2 本目）: 北向きで A（左・ヨー −）= 地図の西 = 近い壁（x −183.3 で止まった = 置き場から 約 5m）/
	//    D（右・ヨー +）= 東 = 遠い壁（x −165・約 13m）。横へ動く段は右（東）へ振る
	const float Sx = (S0.P.X <= 0.f) ? 1.f : -1.f;
	const FVector2D Road(S0.P.X + Sx * 28.f, -66.f * Sx);
	const float RoadYaw = 90.f * Sx;
	switch (AimStep)
	{
	case 0:   // 中立: 入力なし 1.2 秒（B を押して止まっている）
		KB = true;
		if (AimT >= 1.2f)
		{
			Row(FMath::Abs(Rel) <= 0.01f && FMath::Abs(P->AimPitchDeg) <= 0.01f && FMath::Abs(P->AimInX) + FMath::Abs(P->AimInY) <= 0.5 && P->SpeedMps() <= 0.3f,
			    FString::Printf(TEXT("中立（入力なし 1.2 秒・B）: カメラ − 船首 %+.3f°・照準の上下 %+.3f°・受け取ったカウント x %.2f y %.2f（0 が条件 = 無人ランに実マウスが混ざっていない）・速さ %.2f m/s（0.3 以下 = B で止まっている）"),
			                    Rel, P->AimPitchDeg, P->AimInX, P->AimInY, P->SpeedMps()));
			Next();
		}
		break;
	case 1:   // 右へ 600 カウント/秒 × 0.5 秒
		KB = true;
		if (AimT <= 0.5f) { const double C = 600.0 * Dt; AimInject(EKeys::MouseX, C, Dt); AimInj += C; }
		else { AimA0 = float(AimInj); AimA1 = float(P->AimInX - AimIn0); ++AimStep; AimT = 0.f; AimMaxAbs = FMath::Abs(AimViewAcc); AimLastFastT = 0.f; }
		break;
	case 2:   // 止めて 1.5 秒: 行き過ぎ・止まるまで
		KB = true;
		AimMaxAbs = FMath::Max(AimMaxAbs, FMath::Abs(AimViewAcc));
		if (RateDps >= 1.f) { AimLastFastT = AimT; }
		if (AimT >= 1.5f)
		{
			const float Got = float(P->AimInX - AimIn0);
			const float Exp = FMath::Clamp(AimA0 * Sens, -A.YawLimitDeg, A.YawLimitDeg);
			Row(FMath::Abs(Got - AimA0) <= FMath::Max(1.0f, 0.02f * AimA0),
			    FString::Printf(TEXT("左右のカウント: 入れた %.1f → 機体が受け取った %.1f（差 2%% 以内が条件 = 生のカウントが欠けずに届く）"), AimA0, Got));
			Row(FMath::Abs(AimViewAcc - Exp) <= FMath::Max(0.3f, 0.02f * FMath::Abs(Exp)),
			    FString::Printf(TEXT("左右の角: カメラの向き（世界）%+.3f°（式 = カウント × 感度 = %+.3f°）・カメラ − 船首 %+.3f°・その間に船体が回った %+.2f°・速さ %.2f m/s"), AimViewAcc, Exp, Rel, AimHullAcc, P->SpeedMps()));
			Row(AimMaxAbs - FMath::Abs(AimViewAcc) <= 0.3f && AimLastFastT <= 4.f * Tau + 0.15f,
			    FString::Printf(TEXT("視点が定まる: 入力を止めた後の行き過ぎ %.3f°（0.3° 以内）・カメラの向き（世界）が 1 °/s 未満になるまで %.2f 秒（追従の時定数 %.3f s × 4 + 0.15 = %.2f 秒以内）"),
			                    AimMaxAbs - FMath::Abs(AimViewAcc), AimLastFastT, Tau, 4.f * Tau + 0.15f));
			AimA0 = Rel;
			Next();
		}
		break;
	case 3:   // 船体を回す（W + D・0.7 秒）: 視点が世界に対して動いた量と、船体が回った量
		if (AimT < 0.7f) { KW = true; KD = true; }
		else
		{
			bool bOk; FString Rule;
			if (A.Mode == 2) { bOk = FMath::Abs(AimViewAcc) <= 1.0f && FMath::Abs(AimHullAcc) >= 10.f; Rule = TEXT("保持 = 船体が 10° 以上 回っても視点は 1° 以内"); }
			else { bOk = AimViewAcc * AimHullAcc > 0.f && FMath::Abs(AimViewAcc) >= 0.5f * FMath::Abs(AimHullAcc) && FMath::Abs(AimHullAcc) >= 10.f; Rule = TEXT("船首基準・照準へ舵（A / D の間）= 視点は船体と同じ向きへ、船体の半分以上 回る"); }
			Row(bOk, FString::Printf(TEXT("船体を回す（W + D 0.7 秒）: 船体 %+.2f°・視点（世界）%+.2f°・カメラ − 船首 %+.2f° → %+.2f° ｜ 決まり: %s"), AimHullAcc, AimViewAcc, AimA0, Rel, *Rule));
			Next();
		}
		break;
	case 4:   // 止める 1.0 秒 → 上へ 600 カウント/秒 × 0.4 秒 → 0.8 秒待つ
		KB = true;
		if (AimT < 1.0f) { AimA0 = P->ViewPitch; AimInj = 0.0; AimIn0 = P->AimInY; }
		else if (AimT <= 1.4f) { const double C = 600.0 * Dt; AimInject(EKeys::MouseY, C, Dt); AimInj += C; }
		else if (AimT >= 2.2f)
		{
			const float Exp = float(AimInj) * Sens * A.PitchK;
			Row(FMath::Abs(float(P->AimInY - AimIn0) - float(AimInj)) <= FMath::Max(1.0f, 0.02f * float(AimInj)),
			    FString::Printf(TEXT("上下のカウント: 入れた %.1f → 機体が受け取った %.1f（差 2%% 以内）"), AimInj, P->AimInY - AimIn0));
			Row(FMath::Abs((P->ViewPitch - AimA0) - Exp) <= FMath::Max(0.3f, 0.02f * Exp),
			    FString::Printf(TEXT("上下の角: ピッチ %+.3f° → %+.3f°（差 %+.3f°・式 = カウント %.1f × 感度 × 上下の比 %.2f = %+.3f°）・速さ %.2f m/s"), AimA0, P->ViewPitch, P->ViewPitch - AimA0, AimInj, A.PitchK, Exp, P->SpeedMps()));
			Next();
		}
		break;
	case 5:   // 限り: 上へ大きく → 0.7 秒 → 下へ大きく → 0.7 秒
		KB = true;
		if (AimT <= 0.4f) { AimInject(EKeys::MouseY, 20000.0 * Dt, Dt); }
		else if (AimT <= 1.1f) { AimA0 = P->ViewPitch; }
		else if (AimT <= 1.5f) { AimInject(EKeys::MouseY, -40000.0 * Dt, Dt); }
		else if (AimT >= 2.2f)
		{
			Row(FMath::Abs(AimA0 - A.PitchUpDeg) <= 0.3f && FMath::Abs(P->ViewPitch + A.PitchDownDeg) <= 0.3f,
			    FString::Printf(TEXT("上下の限り: 上 %+.2f°（決まり %+.0f°）・下 %+.2f°（決まり −%.0f°）"), AimA0, A.PitchUpDeg, P->ViewPitch, A.PitchDownDeg));
			Next();
		}
		break;
	case 6:   // 中クリック → 1.0 秒で船首・基底へ
		KB = true;
		KMMB = (AimT <= 0.2f);
		if (AimT >= 1.2f)
		{
			Row(FMath::Abs(Rel) <= 0.3f && FMath::Abs(P->AimPitchDeg) <= 0.01f && P->AimRecenters >= 1,
			    FString::Printf(TEXT("中クリック: カメラ − 船首 %+.3f°・照準の上下 %+.3f°（どちらも 0 へ）・中クリックを数えた %d 回"), Rel, P->AimPitchDeg, P->AimRecenters));
			Next();
		}
		break;
	case 7:   // 保持だけ: 上下だけ動かす 0.2 秒 → 船首に付いたまま（中クリックの直後 = 付いている）
		KB = true;
		if (A.Mode != 2) { Next(); break; }
		if (AimT <= 0.2f) { AimInject(EKeys::MouseY, 300.0 * Dt, Dt); }
		else if (AimT >= 0.5f)
		{
			Row(P->bAimNoseLock && FMath::Abs(P->AimPitchDeg) > 0.5f,
			    FString::Printf(TEXT("保持・上下だけ動かす: 船首に付く %d（1 が条件 = 上下の動きでは外れない）・照準の上下 %+.2f°（動いている事）"), P->bAimNoseLock ? 1 : 0, P->AimPitchDeg));
			Next();
		}
		break;
	case 8:   // 保持だけ: 小さく動かす（付き直す角の半分）→ 外れる → 止めて RelockIdleSec + 0.5 秒 → 付き直す
		KB = true;
		if (A.Mode != 2) { Next(); break; }
		if (AimT <= 0.2f) { const double C = (0.5 * A.RelockDeg / FMath::Max(Sens, 1e-4f)) / 0.2 * Dt; AimInject(EKeys::MouseX, C, Dt); }
		else if (AimT <= 0.3f) { AimA0 = P->bAimNoseLock ? 1.f : 0.f; }
		else if (AimT >= 0.3f + A.RelockIdleSec + 0.5f)
		{
			Row(AimA0 < 0.5f && P->bAimNoseLock && FMath::Abs(Rel) <= A.RelockDeg,
			    FString::Printf(TEXT("保持の付き直し: 動かした直後 = 船首に付く %d（0 が条件）→ 止めて %.1f 秒後 = %d（1 が条件）・角は持ったまま %+.2f°（跳ばない）"),
			                    int32(AimA0), A.RelockIdleSec + 0.5f, P->bAimNoseLock ? 1 : 0, Rel));
			Next();
		}
		break;
	// ════ 🔴 C-4H 段 2（Ric 2026-11-17）: Shift = 自由アングル（進行方向を固定 + 全方向エイム）════
	case 9:   // 準備 = 裏道の北向きへ置いて止める
		if (AimSub == 0) { P->PlaceAt(Road, RoadYaw); AimSub = 1; AimWall0 = P->Move->WallHits; }
		if (AimT < 0.6f) { KB = true; }
		else { Next(); }
		break;
	case 10:  // 押している間（既定）: W で走り、Shift + D を押したまま、マウスで右へ 200°・上へ 20°
	{
		if (AimSub == 0) { AimSub = 1; P->FreeLookReturnSec = -1.f; GXGearCCFreeLookReturn = 1; }   // 前の段（実キーのリグ）の戻りの秒を読まない・🔴 段 3: 既定は向き直る（2）= ここは「なめらか」を明示
		KW = true;
		const bool bHold = (AimT >= 1.0f && AimT < 2.1f);
		KSh = bHold; KD = bHold;
		if (bHold && AimSub == 1) { AimSub = 2; AimHull0b = Hull; }
		if (GXGearCCAimShot != 0 && AimSub == 2 && AimT >= 1.95f)
		{
			AimSub = 3;
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/XGearAuto/aimrig_freelook_back.png"), /*bInShowUI=*/true, /*bAddFilenameSuffix=*/false);
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] 枚: 自由アングルで振り向いた所（カメラ − 船首 %+.1f°・上下 %+.1f°・速さ %.1f m/s・HUD 入り）"), Rel, P->ViewPitch - P->BasePitch(), P->SpeedMps());
		}
		if (AimT >= 1.2f && AimT < 1.6f)
		{
			const double CX = (200.0 / FSens) / 0.4 * Dt;
			AimInject(EKeys::MouseX, CX, Dt); AimInj += CX;
			const double CY = (20.0 / FMath::Max(FSens * FS.PitchK, 1e-4f)) / 0.4 * Dt;
			AimInject(EKeys::MouseY, CY, Dt); AimInjY += CY;
		}
		if (AimT >= 2.1f)
		{
			const float dHull = FRotator::NormalizeAxis(Hull - AimHull0b);
			const float ExpYaw = float(AimInj) * FSens;
			const float YawErr = FRotator::NormalizeAxis(Rel - ExpYaw);
			const float ExpPitch = FMath::Min(float(AimInjY) * FSens * FS.PitchK, FS.PitchUpDeg - P->BasePitch());
			const float PitchErr = (P->ViewPitch - P->BasePitch()) - ExpPitch;
			const bool bOn = (P->FreeLook == AXGearCCPawn::EFreeLook::On);
			const float V = P->SpeedMps();
			Row(bOn && P->Move->bHeadingLock && FMath::Abs(dHull) <= 0.5f && FMath::Abs(YawErr) <= 1.5f && FMath::Abs(PitchErr) <= 1.0f
			        && V >= 0.8f * VMax && V <= 1.02f * VMax && Walls == 0,
			    FString::Printf(TEXT("自由アングル（押している間・W + D + Shift・マウスで右へ %.0f°・上へ %.0f°）: 状態 %s・船体の向きの変化 %+.2f°（0.5° 以内 = 進行方向を固定・D も照準の舵も効かない）・カメラ − 船首 %+.1f°（式 %+.1f° = 真後ろを越えて回れる・ずれ %+.2f°）・上下 %+.1f°（式 %+.1f°）・速さ %.1f m/s（最高速 %.1f の 0.8〜1.02 倍 = 走りながら・Shift で加速しない）・壁 %d 回（0 が条件）"),
			                    ExpYaw, ExpPitch, P->FreeLookStateName(), dHull, Rel, FRotator::NormalizeAxis(ExpYaw), YawErr, P->ViewPitch - P->BasePitch(), ExpPitch, V, VMax, Walls));
			AimRetRel0 = Rel;
			Next();
			AimHull0b = Hull;
		}
		break;
	}
	case 11:  // 離す（なめらか = 既定）: カメラが戻り切るまでの秒 ＋ 🔴 舵はすぐ返る（離した直後 0.2 秒 D = 北向きの右 = 東 = 遠い壁の側）→ 測ったら止める
	{
		KW = (AimT < 0.25f);
		KD = (AimT < 0.2f);
		KB = (AimT >= 0.3f);
		if (GXGearCCAimShot != 0 && AimT >= 0.10f && AimT - Dt < 0.10f)
		{
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/XGearAuto/aimrig_freelook_return.png"), /*bInShowUI=*/true, /*bAddFilenameSuffix=*/false);
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] 枚: 離した直後の戻りの途中（カメラ − 船首 %+.1f°・状態 %s・HUD 入り）"), Rel, P->FreeLookStateName());
		}
		if (AimT < 0.25f && P->FreeLook == AXGearCCPawn::EFreeLook::Return)
		{
			AimRetDuring = true;
			AimRetRate = FMath::Max(AimRetRate, P->Move->YawRateDeg);
		}
		if (AimSub == 0 && P->FreeLook == AXGearCCPawn::EFreeLook::Off) { AimSub = 1; }
		if (AimT >= 1.5f)
		{
			const float Est = FreeLookReturnTau() * FMath::Loge(FMath::Max(FMath::Abs(AimRetRel0), 1.01f) / FreeLookDoneDeg);
			const float Sec = P->FreeLookReturnSec;
			Row(AimSub == 1 && Sec >= 0.5f * Est && Sec <= 1.5f * Est + 0.1f && FMath::Abs(Rel) <= 1.0f && AimRetDuring && AimRetRate >= 30.f && Walls == 0,
			    FString::Printf(TEXT("離す（なめらか = xgear.CCFreeLookReturn 1）: カメラが船首へ戻り切るまで %.2f 秒（式 = 時定数 %.2f × ln(%.0f° ÷ %.0f°) = %.2f 秒・0.5〜1.5 倍 + 0.1）・戻った後 カメラ − 船首 %+.2f° ｜ 🔴 舵はすぐ返る: 離した直後 0.2 秒の D で 舵の利き %+.1f°/s（カメラが戻っている間 %d に +30 °/s より右 = カメラを待たない）・壁 %d 回（0 が条件）"),
			                    Sec, FreeLookReturnTau(), FMath::Abs(AimRetRel0), FreeLookDoneDeg, Est, Rel, AimRetRate, AimRetDuring ? 1 : 0, Walls));
			GXGearCCFreeLookReturn = -1;
			Next();
		}
		break;
	}
	case 12:  // 切り替え式: B で止めてから、Shift を 0.1 秒だけ押す → 入ったまま → マウス 30° → もう 1 回押す → 戻る
		KB = true;
		if (AimSub == 0 && AimT >= 1.5f) { AimSub = 1; GXGearCCFreeLookToggle = 1; AimHull0b = Hull; }
		KSh = (AimT >= 1.55f && AimT < 1.65f) || (AimT >= 2.6f && AimT < 2.7f);
		if (AimT >= 1.8f && AimT < 2.1f) { const double CX = (30.0 / FSens) / 0.3 * Dt; AimInject(EKeys::MouseX, CX, Dt); AimInj += CX; }
		if (AimSub == 1 && AimT >= 2.5f) { AimSub = 2; AimOn[0] = (P->FreeLook == AXGearCCPawn::EFreeLook::On); AimRel1 = Rel; AimRetHull = FRotator::NormalizeAxis(Hull - AimHull0b); }
		if (AimT >= 3.8f)
		{
			const float Exp = float(AimInj) * FSens;   // 実際に振った角（入れたカウント × 自由アングルの感度）
			Row(AimOn[0] && FMath::Abs(AimRel1 - Exp) <= 1.0f && FMath::Abs(AimRetHull) <= 0.5f && P->FreeLook == AXGearCCPawn::EFreeLook::Off && P->SpeedMps() <= 0.3f,
			    FString::Printf(TEXT("切り替え式（xgear.CCFreeLookToggle 1・B で止まって）: 1 回押して離した後も 入 = %d・マウス %.1f°（入れたカウント %.0f × 感度）→ カメラ − 船首 %+.1f°（1° 以内）・その間の船体の向きの変化 %+.2f°・もう 1 回押す → %s・速さ %.2f m/s"),
			                    AimOn[0] ? 1 : 0, Exp, AimInj, AimRel1, AimRetHull, P->FreeLookStateName(), P->SpeedMps()));
			GXGearCCFreeLookToggle = -1;
			Next();
		}
		break;
	case 13:  // 離す（すぐ = xgear.CCFreeLookReturn 0）: 押している間に 90° → 離した直後に船首へ
		KB = true;
		if (AimSub == 0) { AimSub = 1; GXGearCCFreeLookReturn = 0; AimSnapT = -1.f; }
		KSh = (AimT >= 0.2f && AimT < 1.0f);
		if (AimT >= 0.4f && AimT < 0.7f) { const double CX = (90.0 / FSens) / 0.3 * Dt; AimInject(EKeys::MouseX, CX, Dt); AimInj += CX; }
		if (AimSub == 1 && AimT >= 0.95f) { AimSub = 2; AimRel1 = Rel; }
		if (AimSub == 2 && AimT >= 1.0f && AimSnapT < 0.f && FMath::Abs(Rel) <= 1.0f) { AimSnapT = AimT - 1.0f; }
		if (AimT >= 1.5f)
		{
			const float Exp = float(AimInj) * FSens;
			Row(FMath::Abs(AimRel1 - Exp) <= 1.0f && AimSnapT >= 0.f && AimSnapT <= 0.05f && P->FreeLook == AXGearCCPawn::EFreeLook::Off,
			    FString::Printf(TEXT("離す（すぐ = xgear.CCFreeLookReturn 0）: 離す前 カメラ − 船首 %+.1f°（振った角 %.1f° = 入れたカウント × 感度・1° 以内）→ 離してから 1° の内まで %.3f 秒（0.05 秒以内）・状態 %s"),
			                    AimRel1, Exp, AimSnapT, P->FreeLookStateName()));
			GXGearCCFreeLookReturn = -1;
			Next();
		}
		break;
	case 14:  // 離す（船体がその向きへ向き直る = xgear.CCFreeLookReturn 2）: 照準へ舵の組だけ
		KB = true;
		if (A.Mode != 3) { Next(); break; }
		if (AimSub == 0) { AimSub = 1; GXGearCCFreeLookReturn = 2; }
		KSh = (AimT >= 0.2f && AimT < 1.0f);
		if (AimT >= 0.4f && AimT < 0.7f) { const double CX = (-60.0 / FSens) / 0.3 * Dt; AimInject(EKeys::MouseX, CX, Dt); AimInj += CX; }
		if (AimSub == 1 && AimT >= 1.0f) { AimSub = 2; AimHull0b = Hull; }
		if (AimT >= 2.4f)
		{
			const float dHull = FRotator::NormalizeAxis(Hull - AimHull0b);
			const float Exp = float(AimInj) * FSens;
			Row(FMath::Abs(dHull - Exp) <= 5.f && FMath::Abs(Rel) <= 3.f,
			    FString::Printf(TEXT("離す（船体がその向きへ向き直る = xgear.CCFreeLookReturn 2・照準へ舵・B で止まって）: 自由アングルで %+.1f°（入れたカウント × 感度）→ 離してから 1.4 秒で船体 %+.1f°（±5°）・カメラ − 船首 %+.1f°（3° 以内 = 視点はそのまま・船体が追い付く）"),
			                    Exp, dHull, Rel));
			GXGearCCFreeLookReturn = -1;
			Next();
		}
		break;
	case 15:  // 進行方向の固定が残らない: 切り替え式で入れたまま、置き直し・エイムの組の切り替え・リグ
	{
		KB = true;
		if (AimSub == 0) { AimSub = 1; GXGearCCFreeLookToggle = 1; }
		KSh = (AimT >= 0.2f && AimT < 0.3f) || (AimT >= 1.2f && AimT < 1.3f) || (AimT >= 2.4f && AimT < 2.5f);
		const bool bClear = !P->IsFreeLookLocked() && !P->Move->bHeadingLock && !P->bFreeLookToggled;
		if (AimSub == 1 && AimT >= 0.6f) { AimSub = 2; AimOn[0] = P->IsFreeLookLocked(); P->PlaceAt(P->MapXY(), P->MapYawDeg()); }
		else if (AimSub == 2 && AimT >= 0.8f) { AimSub = 3; AimOff[0] = bClear; }
		else if (AimSub == 3 && AimT >= 1.6f) { AimSub = 4; AimOn[1] = P->IsFreeLookLocked(); GXGearCCAim = (AimIdx() == 1) ? 2 : 1; }   // 今と違う組へ
		else if (AimSub == 4 && AimT >= 1.8f) { AimSub = 5; AimOff[1] = bClear; GXGearCCAim = AimSaved[3]; }
		else if (AimSub == 5 && AimT >= 2.8f) { AimSub = 6; AimOn[2] = P->IsFreeLookLocked(); P->bRigDriven = true; }
		else if (AimSub == 6 && AimT >= 2.9f) { AimSub = 7; AimOff[2] = bClear; P->bRigDriven = false; }
		if (AimT >= 3.3f)
		{
			Row(AimOn[0] && AimOn[1] && AimOn[2] && AimOff[0] && AimOff[1] && AimOff[2],
			    FString::Printf(TEXT("固定が残らない（切り替え式で入れたまま・B で止まって）: 置き直し（R と同じ道）→ 外れた %d・エイムの組の切り替え → %d・リグ（bRigDriven）→ %d（その前に入っていた %d / %d / %d）。シェルの画面（Esc）はリグから出せない = 同じ道（マウスを読まない間は止める）"),
			                    AimOff[0] ? 1 : 0, AimOff[1] ? 1 : 0, AimOff[2] ? 1 : 0, AimOn[0] ? 1 : 0, AimOn[1] ? 1 : 0, AimOn[2] ? 1 : 0));
			GXGearCCFreeLookToggle = -1;
			Next();
		}
		break;
	}
	case 16:  // 照準へ舵の芯: 走りながらマウスで 30° 振る → 船体が向き直る秒・行き過ぎ（既定の挙動の組 → 挙動 3）。🔴 先に右（東 = 壁まで遠い側）へ振り、次に左で戻す
	{
		if (A.Mode != 3) { Next(); break; }
		if (AimSub == 4)
		{
			// 止める → 次の挙動の組
			KB = true;
			if (AimT >= 1.5f)
			{
				if (AimFlickPass == 0) { AimFlickPass = 1; AimSub = 0; AimT = 0.f; }
				else { GXGearCCHand = AimSaved[2]; AimFlickPass = 0; Next(); }
			}
			break;
		}
		if (AimSub == 0)
		{
			GXGearCCHand = (AimFlickPass == 1) ? ((HandDefault == 3) ? 2 : 3) : AimSaved[2];   // 1 本目 = 既定の組 / 2 本目 = 比べる組（🔴 段 3: 既定が 3 になった = 2 本目は 2）
			P->PlaceAt(Road, RoadYaw);
			AimWall0 = P->Move->WallHits;
			AimSub = 1; AimT = 0.f;
			break;
		}
		KW = true;
		if (AimSub == 1)
		{
			if (AimT >= 1.3f)
			{
				AimSub = 2; AimT = 0.f;
				AimFlickBase = Hull; AimInj = 0.0; AimFlickTarget = Hull; AimFlickOver = 0.f; AimFlickSettle = -1.f; AimFlickV = P->SpeedMps();
			}
			break;
		}
		{
			// 2 = 右へ 30°（北向きの右 = 東 = 壁まで遠い側）/ 3 = 左へ 30°（元の向きへ）
			const float Sign = (AimSub == 2) ? 1.f : -1.f;
			if (AimT < 0.05f) { const double CX = Sign * (30.0 / FMath::Max(Sens, 1e-4f)) / 0.05 * Dt; AimInject(EKeys::MouseX, CX, Dt); AimInj += CX; }
			AimFlickTarget = AimFlickBase + float(AimInj) * Sens;                // 🔴 実際に振った角（入れたカウント × 感度）。名目の 30° で測らない
			const float Err = FRotator::NormalizeAxis(AimFlickTarget - Hull);   // 振った向きに残っている角（行き過ぎると符号が変わる）
			AimFlickOver = FMath::Max(AimFlickOver, -Err * Sign);
			if (AimFlickSettle < 0.f && AimT >= 0.05f && FMath::Abs(Err) <= 2.f) { AimFlickSettle = AimT; }
			if (AimT >= 1.0f)
			{
				const float Dl = FMath::Abs(float(AimInj) * Sens);
				AimFlickEst = FMath::Loge(FMath::Max(Dl, 2.01f) / 2.f) * A.SteerDeg / FMath::Max(P->Move->DesignYawRateDeg(AimFlickV), 1.f) + P->Move->RudderLagS;
				Row(AimFlickSettle >= 0.f && AimFlickSettle <= 2.f * AimFlickEst && AimFlickOver <= 3.f && Walls == 0,
				    FString::Printf(TEXT("照準へ舵の芯（挙動の組 %d「%s」・%s へ %.1f° 振る = 入れたカウント %.0f × 感度・速さ %.1f m/s）: 船体が向き直る（残り 2° の内）まで %.2f 秒（見積もり = ln(%.1f÷2) × 舵いっぱいの角 %.0f° ÷ 舵の利き %.0f°/s + 舵の遅れ %.2f s = %.2f 秒・2 倍以内）・行き過ぎ %.2f°（3° 以内）・壁 %d 回（0 が条件）"),
				                    HandIdx(), Hand().Name, AimSub == 2 ? TEXT("右") : TEXT("左"), Dl, FMath::Abs(AimInj), AimFlickV, AimFlickSettle, Dl, A.SteerDeg,
				                    P->Move->DesignYawRateDeg(AimFlickV), P->Move->RudderLagS, AimFlickEst, AimFlickOver, Walls));
				if (AimSub == 2)
				{
					AimSub = 3; AimT = 0.f;
					AimFlickBase = AimFlickTarget; AimInj = 0.0; AimFlickOver = 0.f; AimFlickSettle = -1.f; AimFlickV = P->SpeedMps();
				}
				else { AimSub = 4; AimT = 0.f; }
			}
		}
		break;
	}
	default:
		GXGearCCFreeLookToggle = AimSaved[0]; GXGearCCFreeLookReturn = AimSaved[1]; GXGearCCHand = AimSaved[2]; GXGearCCAim = AimSaved[3];
		GXGearCCFreeLookNums = AimSavedNums;
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] 判定 %s エイム %d / %d 段 ｜ 組 %d「%s」%s"),
		       AimNg == 0 ? TEXT("✅") : TEXT("🔴"), AimOk, AimOk + AimNg, AimIdx(), A.Name, AimNg == 0 ? TEXT("") : *(TEXT("｜ 🔴 ") + AimBad));
		P->bRigDriven = true;
		P->PlaceAt(S0.P, S0.YawDeg);
		RigNext();
		break;
	}
	Keys();   // 🔴 このフレームのキーの状態を 1 回だけ入れる
}

// ════ 🔴 C-4H 段 3: 落とし口の入り方の行列（段 17 = xgear.CCRig 17・盤面 B）════
//   Ric 2026-11-17「鎖の筒は撤去。自由落下でよい」= 筒の無い落ち方を、入り方を変えて測る（測ってから宙の決まりを選ぶ）。
//   1 つの落とし口あたり 9 通り: slow3 / v4 / v5（内向き・ゆっくり = 遠い縁の下をくぐる帯）・lane（葉の車線から最高速）・diag（中線から斜め・最高速）・
//   boost（中線から斜め・ブースト）・side（横から）・out（台の先から斜め外向き）・keys（実キー W + A / D = PollInput の道・照準へ舵とアイドリング前進を通る）
//   + 橋ごとに落ちてはいけない 4 通り: tip（台の先の車止め）・sideedge（台の横の縁）・corner（台と葉の角）・parapet（葉の横の欄干をブーストで）。
//   🔴 批評の後: 葉の車線は横 2.5m（欄干を擦らない = 前は 3.5m で擦って縁の速さが 12 m/s に落ちていた）・縁を越えたときの速さの帯（外れ = 未測定）
//   置き場は落とし口の 2 つの中点（= 採取台の中線・コアから 24.5m）から作る: 外向き u = 中点 ÷ |中点|・横 w = 口 − 中点
//   絞り込み = xgear.CCHatchRigOnly <札>（例 out・keys・v4）。数は [CC-FALL]（機体が出す）と [CC-HATCH-RIG]
static int32 GXGearCCHatchShot = 0;
static FAutoConsoleVariableRef CVarXGearCCHatchShot(TEXT("xgear.CCHatchShot"), GXGearCCHatchShot,
	TEXT("CC 落とし口の行列（段 17）: この番号の試しで、落ち始めから着地の 1 秒後まで HUD 入りの枚を撮り、カメラと機体の距離・高さを 0.1 秒ごとに出す（0 = しない）"));
static FString GXGearCCHatchRigOnly;
// 🔴 C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）に着地 = 保留の間はコアの中心へ舵を切る（人の抜け方）。0 = 前と同じ真っ直ぐ押す（陰性対照）
static int32 GXGearCCHatchRigEscape = 1;
static FAutoConsoleVariableRef CVarXGearCCHatchRigEscape(TEXT("xgear.CCHatchRigEscape"), GXGearCCHatchRigEscape,
	TEXT("CC 落とし口の入り方の行列（段 17）・C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）に着地したら、内部の床へ戻るまで人のようにコアの中心へ舵を切る（1 = 既定）/ 0 = 前と同じ真っ直ぐ押す / 2 = 陰性対照 = 保留の間はブレーキで止まる（戻れない = 🔴 で数えるか）"));
static FAutoConsoleVariableRef CVarXGearCCHatchRigOnly(TEXT("xgear.CCHatchRigOnly"), GXGearCCHatchRigOnly,
	TEXT("CC 落とし口の入り方の行列（段 17）を札で絞る（空 = 全部。例 out・keys・v4・tip）"));
void AXGearCCGameMode::TickHatchRig(float Dt, AXGearCCPawn* P)
{
	auto KeysOff = [&]()
	{
		KeyInject(EKeys::W, false); KeyInject(EKeys::A, false); KeyInject(EKeys::D, false);
	};
	auto Fin = [&]()
	{
		KeysOff();
		P->bRigDriven = true;
		XGearCCExt::SetBridgeCmd(HatchBridge0);
		P->SetDrive(0.f, 0.f, true);
		UE_LOG(LogTemp, Warning, TEXT("[CC-HATCH-RIG] 判定 %s 落とし口の入り方 %d / %d 試し（未測定 %d = 狙いの速さに届かない）｜ xgear.CCHatchFall %d・xgear.CCAirRule %d・xgear.CCAirSupport %d・挙動の組 %d「%s」%s"),
		       (HatchNg == 0 && HatchNa == 0) ? TEXT("✅") : TEXT("🔴"), HatchOk, HatchOk + HatchNg + HatchNa, HatchNa, XGearCCExt::HatchFall(), UXGearCCMovement::AirRule(),
		       UXGearCCMovement::AirSupport(), HandIdx(), Hand().Name, (HatchNg + HatchNa) == 0 ? TEXT("") : *(TEXT(" ｜ 🔴 ") + HatchBad));
		for (const FXGearCCSpawn& Sp : Spawns) { if (Sp.Team == PlayerTeam) { P->PlaceAtLevel(Sp.P, Sp.YawDeg, 0.f); break; } }   // 出撃点へ戻す
		RigNext();
	};
	if (RigPhase == 0)
	{
		RigPhase = 1;
		RigT = 0.f;
		HatchTrials.Reset(); HatchTi = 0; HatchOk = 0; HatchNg = 0; HatchNa = 0; HatchBad.Reset(); HatchPhase = 0;
		HatchBridge0 = XGearCCExt::BridgeCmd();
		XGearCCExt::SetBridgeCmd(1);    // 倒れた姿（葉が台へ届く）
		P->ApplyRole(0);                // ASSAULT = いちばん速い役割
		const int32 NH = XGearCCExt::NumHatches();
		if (NH == 0)
		{
			UE_LOG(LogTemp, Error, TEXT("[CC-HATCH-RIG] 🔴 落とし口が無い（配置ファイルの drop 行が 0 = この盤面では走らない）"));
			HatchNg = 1; HatchBad = TEXT("落とし口が無い");
			Fin();
			return;
		}
		TMap<FString, TArray<int32>> ByBridge;
		for (int32 h = 0; h < NH; ++h)
		{
			const FString Nm = XGearCCExt::HatchName(h);
			int32 Hash = INDEX_NONE;
			Nm.FindChar(TEXT('#'), Hash);
			ByBridge.FindOrAdd(Hash == INDEX_NONE ? Nm : Nm.Left(Hash)).Add(h);
		}
		for (int32 h = 0; h < NH; ++h)
		{
			FVector2D C; float ZTop = 0.f, ZFloor = 0.f, Size = 5.f;
			XGearCCExt::GetHatch(h, C, ZTop, ZFloor, Size);
			const FString Nm = XGearCCExt::HatchName(h);
			int32 Hash = INDEX_NONE;
			Nm.FindChar(TEXT('#'), Hash);
			const TArray<int32>& Pair = ByBridge.FindChecked(Hash == INDEX_NONE ? Nm : Nm.Left(Hash));
			FVector2D M = C;
			if (Pair.Num() == 2)
			{
				FVector2D C2; float A1, A2, A3;
				XGearCCExt::GetHatch(Pair[0] == h ? Pair[1] : Pair[0], C2, A1, A2, A3);
				M = (C + C2) * 0.5f;
			}
			const float AM = M.Size();
			const FVector2D UOut = M / FMath::Max(AM, 1.f);
			FVector2D W = C - M;
			const float LH = W.Size();
			W = (LH > 0.1f) ? W / LH : FVector2D(-UOut.Y, UOut.X);
			auto Pt = [&](float A, float L) { return UOut * A + W * L; };
			auto YawTo = [](const FVector2D& F, const FVector2D& T) { return FMath::RadiansToDegrees(FMath::Atan2(T.Y - F.Y, T.X - F.X)); };
			// 葉の高さの手掛かり（PlaceAtLevel = 手掛かりの 3m 上から床を探す）: 台 = 床板の高さ・先の部 3.8°（折れ点 r 78）・主部 7.5°
			auto ZAt = [&](float A)
			{
				if (A <= 29.f) { return ZTop; }
				if (A <= 78.f) { return ZTop - (A - AM) * 0.0667f; }
				return ZTop - (78.f - AM) * 0.0667f - (A - 78.f) * 0.1317f;
			};
			auto Add = [&](const TCHAR* Code, const TCHAR* What, float SA, float SL, const FVector2D& Look, const TArray<FVector2D>& Way, float VT, bool bB, bool bDrop,
			               float LipMin, float LipMax, bool bKeys = false)
			{
				if (!GXGearCCHatchRigOnly.IsEmpty() && GXGearCCHatchRigOnly != Code) { return; }
				FHatchTrial T;
				T.Code = Code;
				T.Name = FString::Printf(TEXT("%s %s（%s）"), *Nm, What, Code);
				T.Start = Pt(SA, SL);
				T.StartYaw = YawTo(T.Start, Look);
				T.StartZ = ZAt(SA);
				T.Way = Way;
				T.VTgt = VT; T.bBoost = bB; T.bExpectDrop = bDrop; T.Hatch = bDrop ? h : -1;
				T.LipMin = LipMin; T.LipMax = LipMax; T.bKeys = bKeys;
				HatchTrials.Add(T);
			};
			const float Lane = 2.5f;                           // 葉の車線（使える半幅 ≈ 4.5 − 機体の半幅 1.0 = 3.5 の内側 1m）
			const FVector2D Past = Pt(AM - 6.f, LH);           // 口の内側の先（追い掛けが口の上で止まらない）
			const FVector2D A0 = Pt(31.f, 0.f);                // 中線の台の入口
			const FVector2D Beyond = C + (C - A0).GetSafeNormal() * 6.f;
			Add(TEXT("slow3"), TEXT("内向き 3 m/s"), 40.f, Lane, Pt(31.f, Lane), { Pt(31.f, Lane), C, Past }, 3.f, false, true, 2.5f, 3.6f);
			Add(TEXT("v4"), TEXT("内向き 4 m/s"), 40.f, Lane, Pt(31.f, Lane), { Pt(31.f, Lane), C, Past }, 4.f, false, true, 3.5f, 4.6f);
			Add(TEXT("v5"), TEXT("内向き 5 m/s"), 40.f, Lane, Pt(31.f, Lane), { Pt(31.f, Lane), C, Past }, 5.f, false, true, 4.5f, 5.6f);
			Add(TEXT("lane"), TEXT("葉の車線から全開"), 110.f, Lane, Pt(34.f, Lane), { Pt(34.f, Lane), C, Past }, 99.f, false, true, 12.f, 99.f);   // 車線から口へは横 3.5m 寄る = 縁で 14〜16 m/s（実測）
			Add(TEXT("diag"), TEXT("中線から斜め・最高速"), 70.f, 0.f, A0, { A0, C, Beyond }, 99.f, false, true, 15.f, 99.f);
			Add(TEXT("boost"), TEXT("中線から斜め・ブースト（縁の速さは曲がり込みが決める）"), 62.f, 0.f, A0, { A0, C, Beyond }, 99.f, true, true, 0.f, 99.f);   // 🔴 ブースト 27 m/s でも横の口へ曲がり込むと縁で 15 m/s（h_m_tip）= 帯は付けず測った値を書く
			Add(TEXT("side"), TEXT("横から"), AM, -1.5f, Pt(AM, LH), { Pt(AM, LH + 6.f) }, 99.f, false, true, 9.f, 99.f);
			Add(TEXT("out"), TEXT("台の先から斜め外向き"), AM - 3.3f, -1.0f, Pt(AM + 2.5f, LH + 2.f), { Pt(AM + 2.5f, LH + 2.f), Pt(AM + 5.f, LH + 4.f) }, 99.f, false, true, 9.f, 99.f);
			Add(TEXT("keys"), TEXT("実キー W + A / D（PollInput）"), 60.f, 0.f, A0, { A0, C, Beyond }, 99.f, false, true, 0.f, 99.f, true);
			if (h == 0)
			{
				// 🔴 段 3: H キー（落とし口の練習）= 橋を立てた姿から押す → 倒れた姿・最初の口の手前の葉へ置かれる（キーの押しは PlayerController の入力の口へ）
				FHatchTrial T;
				T.Code = TEXT("hkey"); T.Name = TEXT("H キー（落とし口の練習）（hkey）"); T.bHKey = true; T.bExpectDrop = false;
				T.Start = Pt(AM, 0.f); T.StartYaw = YawTo(T.Start, Pt(AM, LH)); T.StartZ = ZTop;
				if (GXGearCCHatchRigOnly.IsEmpty() || GXGearCCHatchRigOnly == T.Code) { HatchTrials.Add(T); }
			}
			if (Pair.Num() > 0 && Pair[0] == h)
			{
				// 落ちてはいけない所（橋ごとに 1 回）
				Add(TEXT("tip"), TEXT("🔒 台の先（車止め）"), 28.f, 0.f, Pt(10.f, 0.f), { Pt(10.f, 0.f) }, 99.f, false, false, 0.f, 99.f);
				Add(TEXT("sideedge"), TEXT("🔒 台の横の縁"), 28.3f, -2.f, Pt(28.3f, 14.f), { Pt(28.3f, 14.f) }, 99.f, false, false, 0.f, 99.f);
				Add(TEXT("corner"), TEXT("🔒 台と葉の角"), 32.f, 0.f, Pt(29.5f, 12.f), { Pt(29.5f, 12.f) }, 99.f, false, false, 0.f, 99.f);
				Add(TEXT("parapet"), TEXT("🔒 葉の横の欄干（ブースト）"), 80.f, 0.f, Pt(55.f, 8.f), { Pt(55.f, 8.f) }, 99.f, true, false, 0.f, 99.f);
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-HATCH-RIG] 開始 落とし口 %d・試し %d（絞り込み「%s」）｜ xgear.CCHatchFall %d・xgear.CCAirRule %d・xgear.CCAirSupport %d・挙動の組 %d「%s」・役割 ASSAULT"),
		       NH, HatchTrials.Num(), *GXGearCCHatchRigOnly, XGearCCExt::HatchFall(), UXGearCCMovement::AirRule(), UXGearCCMovement::AirSupport(), HandIdx(), Hand().Name);
		return;
	}
	if (RigPhase == 1)
	{
		P->SetDrive(0.f, 0.f, true);
		if (RigT < 0.8f) { return; }   // 葉が倒れた姿へ配られるのを待つ
		RigPhase = 2;
	}
	if (HatchTi >= HatchTrials.Num())
	{
		Fin();
		return;
	}
	const FHatchTrial& T = HatchTrials[HatchTi];
	auto ErrTo = [&](const FVector2D& Tgt)
	{
		const FVector2D To = Tgt - P->MapXY();
		const float Want = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
		return FRotator::NormalizeAxis(Want - P->MapYawDeg());   // 正 = 左へ向けたい
	};
	// 実キーの試しはキーの状態をフレームに 1 回だけ入れる（C-301）
	bool KW = false, KA = false, KD = false;
	auto Done = [&](const TCHAR* What)
	{
		const int32 Drops = P->Move->DropCount - HatchDrop0, Falls = P->Move->FallStarts - HatchFall0, Walls = P->Move->WallHits - HatchWall0;
		const int32 Lips = P->Move->LipReturns - HatchLip0;
		const float Moved = FVector2D::Distance(P->MapXY(), P->FallPostXY);
		int32 Res = 0;   // 1 = ✅ / 0 = 🔴 / 2 = 未測定
		FString Got;
		if (T.bHKey)
		{
			FVector2D Sp; float Yw = 0.f, Zh = 0.f;
			const bool bSpot = CCHatchKeySpot(HatchKeyIdx > 0 ? (HatchKeyIdx - 1) % FMath::Max(XGearCCExt::NumHatches(), 1) : 0, Sp, Yw, Zh);
			const float D = bSpot ? FVector2D::Distance(P->MapXY(), Sp) : 999.f;
			const float ZM = P->GetActorLocation().Z / M2Cm;
			Res = (bSpot && D < 3.f && ZM > 10.f && XGearCCExt::BridgeCmd() == 1 && KeyEdges[14] > HatchFall0) ? 1 : 0;
			Got = FString::Printf(TEXT("H の立ち上がり %d・可動橋 %d（1 = 倒れた姿）・置き場との差 %.2fm（3m 未満）・高さ %.2fm（10m より上 = 葉の上）"),
			                      KeyEdges[14] - HatchFall0, XGearCCExt::BridgeCmd(), D, ZM);
		}
		else if (T.bExpectDrop)
		{
			const bool bSpeed = (HatchVLip >= T.LipMin && HatchVLip <= T.LipMax) || Falls == 0;
			// 🔴 C-4H 段 6（Ric 2026-11-18 = 落とし口の新しい振る舞い 2 つは受け入れ）: 試しの間に 🔴 の降下の出来事（落とし口の外から・内部の床の外・戻らない）が無く、
			//    内部の段差（遮蔽の上・結晶の輪の根元）に着地しても内部の床へ戻り切った（保留が残っていない）こと
			const bool bClean = (P->FallBad == HatchBad0) && (P->FallPend == 0);
			const int32 Rets = P->FallReturns - HatchRet0;
			const bool bLanded = (Drops >= 1 && HatchFirstHatch == T.Hatch && bClean && Moved >= 1.f && (Rets >= 1 || P->LastFallVerdict.StartsWith(TEXT("✅"))));
			// 外向き・ブーストの斜めは縁へ戻って走れるのも可（引っ掛からなければ）= ブーストは Ric 2026-11-18 の受け入れ（口の角を越えて向こうの縁で止まる）
			const bool bLipOk = ((T.Code == TEXT("out") || T.Code == TEXT("boost")) && Drops == 0 && Lips >= 1 && bClean && Moved >= 1.f);
			Res = !bSpeed ? 2 : ((bLanded || bLipOk) ? 1 : 0);
			Got = FString::Printf(TEXT("縁を越えたときの速さ %.1f m/s（帯 %.1f〜%.0f・最高 %.1f）・落ち始め %d・着地 %d・縁へ戻った %d・落とし口 %s（狙い %s）・着地の後 %.1fm 動いた・走った間の壁 %d 回・%s"),
			                      HatchVLip, T.LipMin, T.LipMax, HatchVMax, Falls, Drops, Lips, P->FallHatchIdx >= 0 ? *XGearCCExt::HatchName(P->FallHatchIdx) : TEXT("外"),
			                      *XGearCCExt::HatchName(T.Hatch), Moved, Walls, Drops > 0 ? *P->LastFallVerdict : (Lips > 0 ? TEXT("縁へ戻った（降下なし）") : TEXT("（着地なし）")));
			Got += FString::Printf(TEXT(" ｜ 最初の着地の落とし口 %s・🔴 の降下の出来事 %d・内部の段差 → 内部の床へ戻った %d%s%s"),
			                       HatchFirstHatch >= 0 ? *XGearCCExt::HatchName(HatchFirstHatch) : TEXT("無し"), P->FallBad - HatchBad0, Rets,
			                       Rets > 0 ? *FString::Printf(TEXT("（%s）"), *P->FallPendWhat) : TEXT(""),
			                       P->FallPend == 1 ? TEXT("・🔴 保留が残った（まだ内部の床へ戻っていない）") : ((bLipOk && T.Code == TEXT("boost")) ? TEXT("・ブーストで口の角を越えて縁へ戻った（受け入れ = Ric 2026-11-18）") : TEXT("")));
		}
		else
		{
			Res = (Falls == 0 && Drops == 0 && Walls >= 1) ? 1 : 0;
			Got = FString::Printf(TEXT("落ち始め %d（0 が条件）・最高 %.1f m/s・壁 %d 回（1 以上 = 縁まで押していた証人）"), Falls, HatchVMax, Walls);
		}
		if (Res == 1) { ++HatchOk; } else if (Res == 2) { ++HatchNa; } else { ++HatchNg; }
		if (Res != 1) { HatchBad += T.Name.Left(28) + TEXT(" / "); }
		if (HatchEscT >= 0.f) { Got += FString::Printf(TEXT(" ｜ 縁に支えられたので口の中心へ舵を切った（人の抜け方・%.1f 秒）"), HatchEscT); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-HATCH-RIG] %s 試し %d/%d %s ｜ %s ｜ %s"), Res == 1 ? TEXT("✅") : (Res == 2 ? TEXT("⚪ 未測定") : TEXT("🔴")),
		       HatchTi + 1, HatchTrials.Num(), *T.Name, What, *Got);
		KeysOff();
		P->bRigDriven = true;
		++HatchTi;
		HatchPhase = 0;
	};
	HatchT += Dt;
	const float V = P->SpeedMps();
	// 🔴 段 3: カメラの並べ撮り（落ち始め → 着地 + 1 秒）
	if (GXGearCCHatchShot == HatchTi + 1 && (HatchPhase == 3 || HatchPhase == 4))
	{
		const double Now = GetWorld()->GetTimeSeconds();
		if (HatchPhase == 3 && HatchFallT0 < 0.f) { HatchFallT0 = float(Now); HatchShotMask = 0; HatchCamLogT = 0.f; }
		if (HatchPhase == 4 && HatchLandT0 < 0.f) { HatchLandT0 = float(Now); }
		const float Tf = float(Now) - HatchFallT0;
		const float Tl = HatchLandT0 >= 0.f ? float(Now) - HatchLandT0 : -1.f;
		APlayerController* PC = GetWorld()->GetFirstPlayerController();
		const FVector CL = (PC && PC->PlayerCameraManager) ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
		HatchCamLogT -= Dt;
		if (HatchCamLogT <= 0.f && (Tl < 0.f || Tl <= 1.0f))
		{
			HatchCamLogT = 0.1f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-HATCH-CAM] 落ちて %.2f 秒%s ｜ カメラ − 機体 = 距離 %.2fm・高さ %+.2fm ｜ アームの狙いの長さ %.2fm ｜ 機体の高さ %.2fm・%s・胴体の沈み %.1f cm"),
			       Tf, Tl >= 0.f ? *FString::Printf(TEXT("（着地の %.2f 秒後）"), Tl) : TEXT(""), FVector::Dist(CL, P->GetActorLocation()) / M2Cm,
			       (CL.Z - P->GetActorLocation().Z) / M2Cm, P->ArmTargetM(), P->GetActorLocation().Z / M2Cm,
			       P->Move->bDropping ? TEXT("落ちている") : TEXT("床の上"), -P->LandSinkZ);
		}
		const float Marks[] = { 0.f, 0.4f, 1.0f, 1.6f };
		const TCHAR* Names[] = { TEXT("a_lip"), TEXT("b_f04"), TEXT("c_f10"), TEXT("d_f16") };
		for (int32 k = 0; k < 4; ++k)
		{
			if (!(HatchShotMask & (1 << k)) && Tl < 0.f && Tf >= Marks[k])
			{
				HatchShotMask |= (1 << k);
				FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/XGearAuto/hatchcam_%s.png"), Names[k]), true, false);
			}
		}
		const float LMarks[] = { 0.f, 0.25f, 0.6f };
		const TCHAR* LNames[] = { TEXT("e_land"), TEXT("f_l025"), TEXT("g_l060") };
		for (int32 k = 0; k < 3; ++k)
		{
			if (!(HatchShotMask & (16 << k)) && Tl >= LMarks[k])
			{
				HatchShotMask |= (16 << k);
				FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/XGearAuto/hatchcam_%s.png"), LNames[k]), true, false);
			}
		}
	}
	switch (HatchPhase)
	{
	case 0:   // 置く（止まって）
		KeysOff();
		P->bRigDriven = true;
		if (T.bHKey)
		{
			XGearCCExt::SetBridgeCmd(0);       // 立った姿から H を押す
			HatchFall0 = KeyEdges[14];          // （hkey では H の立ち上がりの数の控えに使う）
			HatchT = 0.f;
			HatchPhase = 5;
			return;
		}
		P->PlaceAtLevel(T.Start, T.StartYaw, T.StartZ);
		HatchDrop0 = P->Move->DropCount; HatchFall0 = P->Move->FallStarts; HatchWall0 = P->Move->WallHits; HatchLip0 = P->Move->LipReturns;
		HatchBad0 = P->FallBad; HatchRet0 = P->FallReturns; HatchFirstHatch = -1; bHatchPendSeen = false; HatchRetT = -1.f;   // 🔴 C-4H 段 6
		HatchT = 0.f; HatchWay = 0; HatchVMax = 0.f; HatchVLip = 0.f; HatchSupT = 0.f; HatchEscT = -1.f; HatchFallT0 = -1.f; HatchLandT0 = -1.f;
		P->FallPostXY = P->MapXY();
		P->SetDrive(0.f, 0.f, true);
		HatchPhase = 1;
		return;
	case 1:   // 落ち着く 0.5 秒
		P->SetDrive(0.f, 0.f, true);
		if (P->Move->bDropping) { HatchPhase = 3; HatchT = 0.f; return; }   // 置いた所で落ち始めた = 置き場の誤り（行に出る）
		if (HatchT >= 0.5f)
		{
			HatchPhase = 2; HatchT = 0.f;
			if (T.bKeys) { P->bRigDriven = false; }   // 実キー = 機体の入力の道（PollInput）へ返す
		}
		return;
	case 2:   // 走る
	{
		HatchVMax = FMath::Max(HatchVMax, V);
		if (P->Move->bDropping) { HatchVLip = V; HatchPhase = 3; HatchT = 0.f; break; }
		if (HatchWay < T.Way.Num() - 1 && FVector2D::Distance(P->MapXY(), T.Way[HatchWay]) < 2.5f) { ++HatchWay; }
		const float Err = ErrTo(T.Way[HatchWay]);
		if (T.bKeys)
		{
			KW = true;
			KA = (Err > 6.f);
			KD = (Err < -6.f);
		}
		else
		{
			float Thr = 1.f;
			bool bBrk = false;
			if (T.VTgt < 50.f && V > T.VTgt) { Thr = 0.f; bBrk = (V > T.VTgt + 2.5f); }
			P->SetDrive(Thr, FMath::Clamp(-Err / RigSteerDeg, -1.f, 1.f), bBrk, T.bBoost);
		}
		if (HatchT > (T.bExpectDrop ? 9.f : 6.f)) { Done(T.bExpectDrop ? TEXT("🔴 9 秒で落ちなかった") : TEXT("6 秒 押した")); return; }
		break;
	}
	case 3:   // 落ちている（入力は走っていたときのまま）。🔴 縁に支えられて 0.6 秒 = 人の抜け方（口の中心へ舵を切って押す）
	{
		HatchSupT = P->Move->bFallSupported ? HatchSupT + Dt : 0.f;
		if (HatchEscT < 0.f && HatchSupT > 0.6f) { HatchEscT = 0.f; }
		if (HatchEscT >= 0.f)
		{
			HatchEscT += Dt;
			FVector2D HC; float A1, A2, A3;
			XGearCCExt::GetHatch(T.Hatch, HC, A1, A2, A3);
			const float Err = ErrTo(HC);
			if (T.bKeys) { KW = true; KA = (Err > 6.f); KD = (Err < -6.f); }
			else { P->SetDrive(0.6f, FMath::Clamp(-Err / RigSteerDeg, -1.f, 1.f), false); }
		}
		else if (T.bKeys) { KW = true; }
		else { P->SetDrive(T.VTgt < 50.f ? 0.f : 1.f, 0.f, false, T.bBoost); }
		if (P->Move->DropCount > HatchDrop0 || P->Move->LipReturns > HatchLip0)
		{
			if (P->Move->DropCount > HatchDrop0) { HatchFirstHatch = P->FallHatchIdx; }   // 🔴 C-4H 段 6: 最初の着地の落とし口（後の段差の落ち始めで上書きされる前）
			HatchPhase = 4; HatchT = 0.f; P->FallPostXY = P->MapXY();
		}
		else if (HatchT > 7.f) { Done(TEXT("🔴 7 秒で着地も縁へ戻りもしない = 引っ掛かった（支えられて口の中心へ舵を切っても）")); return; }
		break;
	}
	case 5:   // H キー: 0.5 秒待って押す（1 フレーム）→ 次のフレームで離す → 1.2 秒待って測る
		if (HatchT >= 0.5f && HatchT < 0.5f + Dt) { KeyInject(EKeys::H, true); }
		else { KeyInject(EKeys::H, false); }
		if (HatchT >= 1.7f) { Done(TEXT("H を押した")); XGearCCExt::SetBridgeCmd(1); return; }
		return;
	case 4:   // 着地（または縁へ戻った）の後 1.3 秒（前へ押す = 動けるか）
	{
		// 🔴 C-4H 段 6: 内部の段差に着地（保留）= 内部の床へ戻るまで人のようにコアの中心へ舵を切り、戻ってから 1 秒走る（≤ 8 秒・xgear.CCHatchRigEscape 0 = 前と同じ真っ直ぐ）
		if (HatchFirstHatch < 0 && P->Move->DropCount > HatchDrop0) { HatchFirstHatch = P->FallHatchIdx; }
		const bool bPend = (P->FallPend == 1);
		// 保留が閉じた（戻った / 戻らない）= そこから 1 秒走って「動いた」を測る（閉じた所から）
		if (bPend) { bHatchPendSeen = true; HatchRetT = -1.f; }
		else if (bHatchPendSeen && HatchRetT < 0.f) { HatchRetT = 0.f; P->FallPostXY = P->MapXY(); }
		else if (HatchRetT >= 0.f) { HatchRetT += Dt; }
		if (bPend && GXGearCCHatchRigEscape == 2)   // 陰性対照: 保留の間は止まる（抜けようとしない）
		{
			if (!T.bKeys) { P->SetDrive(0.f, 0.f, true); }
		}
		else if ((bPend || bHatchPendSeen) && GXGearCCHatchRigEscape == 1)
		{
			const float ErrC = ErrTo(FVector2D::ZeroVector);
			if (T.bKeys) { KW = true; KA = (ErrC > 6.f); KD = (ErrC < -6.f); }
			else { P->SetDrive(1.f, FMath::Clamp(-ErrC / RigSteerDeg, -1.f, 1.f), false); }
		}
		else if (T.bKeys) { KW = true; }
		else { P->SetDrive(1.f, 0.f, false); }
		const bool bAfterRet = !bHatchPendSeen || HatchRetT >= 1.0f;
		if ((HatchT >= 1.3f && !bPend && bAfterRet) || HatchT >= 8.0f) { Done(P->Move->DropCount > HatchDrop0 ? TEXT("着地した") : TEXT("縁へ戻った")); return; }
		break;
	}
	default:
		break;
	}
	if (T.bKeys)
	{
		KeyInject(EKeys::W, KW); KeyInject(EKeys::A, KA); KeyInject(EKeys::D, KD);
	}
}

void AXGearCCGameMode::TickKeyRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)
{
	XGEAR_GT_SCOPE("CCGameMode.TickKeyRig");
	enum { CHK_STOP, CHK_FWD, CHK_RIGHT, CHK_LEFT, CHK_REV, CHK_HOME, CHK_ROLE, CHK_BLUE1, CHK_BLUE0, CHK_CORE, CHK_ROW_ON, CHK_ROW_OFF,
	       CHK_BOOST, CHK_RIDE, CHK_HAND, CHK_AIM, CHK_SENS, CHK_LOCK, CHK_FLTOG, CHK_FLRET, CHK_FLNUM, CHK_HATCHKEY };
	struct FStep { const TCHAR* Name; FKey K0; FKey K1; float Hold; float Settle; int32 Check; int32 EdgeIdx; FKey K2 = EKeys::Invalid; bool bPlace = false; };
	// bPlace = 段の始めに裏道の始め（北向き・止まっている）へ置き直す。🔴 段 2 p23: 置き直さずに走る段を足したら東の壁に当たり、自由アングルの行が 0.08 m/s で通った
	// EdgeIdx = TickPracticeKeys の Keys[] の添字（1 2 3 4 5 6 R = 0..6）。-1 = 機体のキー
	static const FStep Steps[] = {
		// 🔴 C-4H 段 2（Ric 2026-11-17）: ブレーキ = B（前 = Space・Alt）/ ブースト = Space（前 = Shift）/ Shift = 自由アングル。前のキーが効かない事も確かめる
		{ TEXT("ブレーキ（B）"),            EKeys::B,        EKeys::Invalid, 1.5f, 0.f,  CHK_STOP,    -1 },
		{ TEXT("前進（W）"),                EKeys::W,        EKeys::Invalid, 2.4f, 0.f,  CHK_FWD,     -1 },
		{ TEXT("右へ舵（W + D）"),          EKeys::W,        EKeys::D,       1.0f, 0.f,  CHK_RIGHT,   -1 },
		{ TEXT("左へ舵（W + A）"),          EKeys::W,        EKeys::A,       1.0f, 0.f,  CHK_LEFT,    -1 },
		{ TEXT("ブレーキ（B）2"),           EKeys::B,        EKeys::Invalid, 3.0f, 0.f,  CHK_STOP,    -1 },
		{ TEXT("後退（S）"),                EKeys::S,        EKeys::Invalid, 2.0f, 0.f,  CHK_REV,     -1 },
		{ TEXT("ブースト（W + Space）"),    EKeys::W,        EKeys::SpaceBar, 1.6f, 0.f, CHK_BOOST,   -1 },
		{ TEXT("ブレーキ（B）3"),           EKeys::B,        EKeys::Invalid, 2.5f, 0.f,  CHK_STOP,    -1 },
		{ TEXT("Alt では止まらない（W + Alt・道の始めへ置き直してから）"), EKeys::W, EKeys::LeftAlt, 2.4f, 0.f, CHK_FWD, -1, EKeys::Invalid, true },
		{ TEXT("自由アングル = 進行方向を固定・Shift では加速しない（W + D + Shift）"), EKeys::W, EKeys::D, 0.8f, 0.f, CHK_LOCK, -1, EKeys::LeftShift },
		{ TEXT("ブレーキ（B）4"),           EKeys::B,        EKeys::Invalid, 2.0f, 0.f,  CHK_STOP,    -1 },
		{ TEXT("出撃点へ（R）"),            EKeys::R,        EKeys::Invalid, 0.3f, 0.f,  CHK_HOME,     6 },
		{ TEXT("役割（4）"),                EKeys::Four,     EKeys::Invalid, 0.3f, 0.3f, CHK_ROLE,     3 },
		{ TEXT("青の候補（2）"),            EKeys::Two,      EKeys::Invalid, 0.3f, 0.3f, CHK_BLUE1,    1 },
		{ TEXT("青の候補（1）"),            EKeys::One,      EKeys::Invalid, 0.3f, 0.3f, CHK_BLUE0,    0 },
		{ TEXT("コアの灯（6）"),            EKeys::Six,      EKeys::Invalid, 0.3f, 0.3f, CHK_CORE,     5 },
		{ TEXT("色見本を並べる（5）"),      EKeys::Five,     EKeys::Invalid, 0.3f, 0.5f, CHK_ROW_ON,   4 },
		{ TEXT("色見本を片付ける（5）"),    EKeys::Five,     EKeys::Invalid, 0.3f, 0.5f, CHK_ROW_OFF,  4 },
		// 🔴 C-4H: 乗り比べのキー（終わりに始めの組へ戻す）
		{ TEXT("乗り比べの組（7）"),        EKeys::Seven,    EKeys::Invalid, 0.3f, 0.3f, CHK_RIDE,     7 },
		{ TEXT("挙動の組（8）"),            EKeys::Eight,    EKeys::Invalid, 0.3f, 0.3f, CHK_HAND,     8 },
		{ TEXT("エイムの組（9）"),          EKeys::Nine,     EKeys::Invalid, 0.3f, 0.3f, CHK_AIM,      9 },
		{ TEXT("エイムの感度（0）"),        EKeys::Zero,     EKeys::Invalid, 0.3f, 0.3f, CHK_SENS,    10 },
		{ TEXT("自由アングルの方式（T）"),  EKeys::T,        EKeys::Invalid, 0.3f, 0.3f, CHK_FLTOG,   11 },
		{ TEXT("自由アングルの戻り方（Y）"), EKeys::Y,       EKeys::Invalid, 0.3f, 0.3f, CHK_FLRET,   12 },
		{ TEXT("自由アングルの数（U）"),    EKeys::U,        EKeys::Invalid, 0.3f, 0.3f, CHK_FLNUM,   13 },
		{ TEXT("落とし口の練習（H）"),      EKeys::H,        EKeys::Invalid, 0.3f, 0.6f, CHK_HATCHKEY, 14 },
	};
	const int32 NSteps = UE_ARRAY_COUNT(Steps);
	if (RigPhase == 0)
	{
		// 始め: 役割 ASSAULT・裏道（幅 18m・長さ 148m のまっすぐ）の西寄りから北向き・操縦をキーへ返す。無人ランのキー状態は全部 離れている。
		// 走る量 = 前進 14m → 右へ 1 秒・左へ 1 秒（横へ 約 9m）→ ブレーキ 13m → 後退 数 m。壁に触れない置き方（触れると速さと舵の利きが変わる）
		const float KSx = (S0.P.X <= 0.f) ? 1.f : -1.f;
		P->ApplyRole(0);
		P->PlaceAt(FVector2D(S0.P.X + KSx * 28.f, -60.f * KSx), 90.f * KSx);
		P->bRigDriven = false;
		RigWall0 = P->Move->WallHits;
		KeyStep = 0; KeyOk = 0; KeyNg = 0; KeyT = 0.f; bKeyHeld = false; KeyBad.Reset();
		KeyRide0[0] = GXGearCCRide; KeyRide0[1] = GXGearCCHand; KeyRide0[2] = GXGearCCAim; KeyRide0[3] = GXGearCCAimSensStep;   // 🔴 C-4H: 終わりに戻す
		KeyFL0[0] = GXGearCCFreeLookToggle; KeyFL0[1] = GXGearCCFreeLookReturn; KeyFL0[2] = GXGearCCFreeLookNums;
		RigPhase = 1;
		UE_LOG(LogTemp, Warning, TEXT("[CC-KEY-RIG] 開始: 実キーを PlayerController の入力の口へ入れる（%d 段）｜ シェル=%s"),
		       NSteps, ShellActor ? TEXT("有り") : TEXT("無し"));
		return;
	}
	if (KeyStep >= NSteps)
	{
		// 後始末: 役割・コアの灯・青の候補を既定へ戻す
		GXGearCCRole = -1; GXGearCCCoreOwner = -1; GXGearCCBlue = 0;
		GXGearCCRide = KeyRide0[0]; GXGearCCHand = KeyRide0[1]; GXGearCCAim = KeyRide0[2]; GXGearCCAimSensStep = KeyRide0[3];
		GXGearCCFreeLookToggle = KeyFL0[0]; GXGearCCFreeLookReturn = KeyFL0[1]; GXGearCCFreeLookNums = KeyFL0[2];
		if (bColorRow) { GXGearCCColorRow = 0; }
		P->bRigDriven = true;
		P->SetDrive(0.f, 0.f, true);
		UE_LOG(LogTemp, Warning, TEXT("[CC-KEY-RIG] 判定 %s 実キーの経路 %d / %d 段 ✅%s%s ｜ 走った間の壁 %d 回 ｜ 終わりの位置 (%.1f, %.1f)"),
		       KeyNg == 0 ? TEXT("✅") : TEXT("🔴"), KeyOk, NSteps, KeyNg ? TEXT(" ｜ 🔴 外れ: ") : TEXT(""), *KeyBad,
		       P->Move->WallHits - RigWall0, P->MapXY().X, P->MapXY().Y);
		RigNext();
		return;
	}
	FStep S = Steps[KeyStep];
	// 🔴 C-4H: 速い組は押す長さを縮める（裏道の幅 18m の内で終わる = 壁に触れない）。組 0 は前の長さのまま
	if (!P->Move->bLegacy)
	{
		if (S.Check == CHK_FWD) { S.Hold = 1.6f; }
		else if (S.Check == CHK_RIGHT || S.Check == CHK_LEFT) { S.Hold = FMath::Clamp(40.f / FMath::Max(P->Move->DesignYawRateDeg(P->Move->VMaxMps), 1.f), 0.25f, 1.0f); }   // 最高速の舵の利きで 40° ぶん
	}
	KeyT += Dt;
	if (!bKeyHeld && KeyT <= S.Hold)
	{
		bKeyHeld = true;
		KeyEdge0 = (S.EdgeIdx >= 0) ? KeyEdges[S.EdgeIdx] : 0;
		KeyRole0 = P->RoleIdx;
		KeyCore0 = GXGearCCCoreOwner;
		KeyHand0 = HandIdx(); KeyAim0 = AimIdx(); KeySens0 = AimSensStep();
		KeyFLTog0 = FreeLookToggle(); KeyFLRet0 = FreeLookReturn(); KeyFLNum0 = FreeLookNums();
		if (S.bPlace)
		{
			const float KSx = (S0.P.X <= 0.f) ? 1.f : -1.f;
			P->PlaceAt(FVector2D(S0.P.X + KSx * 28.f, -60.f * KSx), 90.f * KSx);
		}
		KeyYaw0 = P->MapYawDeg(); KeyWall0 = P->Move->WallHits; KeyPos0 = P->MapXY(); KeyHatchNoop0 = HatchKeyNoop;
	}
	if (KeyT <= S.Hold)
	{
		KeyInject(S.K0, true);                              // 押している間は毎フレーム入れ直す
		if (S.K1 != EKeys::Invalid) { KeyInject(S.K1, true); }
		if (S.K2 != EKeys::Invalid) { KeyInject(S.K2, true); }
		return;
	}
	if (bKeyHeld)
	{
		// 離す直前の状態で判定する量（機体のキー）はここで読む
		const float V = P->Move->FwdSpeedMps, W = P->Move->YawRateDeg, VMax = P->Move->VMaxMps;
		bool bOk = true;
		FString Got;
		switch (S.Check)
		{
		case CHK_STOP:  bOk = FMath::Abs(V) < 0.3f;   Got = FString::Printf(TEXT("前後の速さ %.2f m/s（0.3 未満が条件。入力なしならアイドリング前進で %.1f）"), V, Hand().IdleFwdK * VMax); break;
		case CHK_FWD:   bOk = V > 0.8f * VMax;        Got = FString::Printf(TEXT("前後の速さ %.2f m/s（最高速 %.2f の 8 割超が条件。アイドリング前進だけなら %.1f）"), V, VMax, Hand().IdleFwdK * VMax); break;
		case CHK_BOOST: bOk = P->Move->HasBoost() ? (V > 1.1f * VMax && P->Move->BoostStarts > 0) : (V <= 1.02f * VMax);
		                Got = FString::Printf(TEXT("前後の速さ %.2f m/s（%s）・点火 %d 回・計器 %.2f"), V,
		                                      P->Move->HasBoost() ? *FString::Printf(TEXT("最高速 %.2f の 1.1 倍超が条件・ブーストの最高速 %.2f"), VMax, P->Move->BoostVMaxMps)
		                                                          : TEXT("挙動の組 0 = ブースト無し = 最高速を超えないのが条件"),
		                                      P->Move->BoostStarts, P->Move->BoostMeter); break;
		case CHK_RIGHT: bOk = W > 5.f;                Got = FString::Printf(TEXT("舵の利き %+.1f°/s（右 = 正が条件）"), W); break;
		case CHK_LEFT:  bOk = W < -5.f;               Got = FString::Printf(TEXT("舵の利き %+.1f°/s（左 = 負が条件）"), W); break;
		case CHK_REV:   bOk = V < -0.5f;              Got = FString::Printf(TEXT("前後の速さ %.2f m/s（後ろ向き = 負が条件）"), V); break;
		case CHK_LOCK:
		{
			// 🔴 段 2 p23: 速さの下限と壁 0 を足した（壁に押し付けられた 0 m/s では「加速しない」も「舵が効かない」も空振りで通る）
			const float dYaw = FRotator::NormalizeAxis(P->MapYawDeg() - KeyYaw0);
			const int32 Wn = P->Move->WallHits - KeyWall0;
			if (Aim().Mode == 0)
			{
				// エイムの組 0（= 前）には自由アングルが無い = Shift は何もしない（D で舵が切れる・固定 0・加速しない）
				bOk = W > 5.f && !P->IsFreeLookLocked() && !P->Move->bHeadingLock && V <= 1.02f * VMax && Wn == 0;
				Got = FString::Printf(TEXT("エイムの組 0 = 自由アングル無し（前の組）: Shift は何もしない = 舵の利き %+.2f°/s（D で右 = 5 超が条件）・固定 %d・前後の速さ %.2f m/s（最高速 %.2f の 1.02 倍以下）・壁 %d 回（0 が条件）"),
				                      W, P->Move->bHeadingLock ? 1 : 0, V, VMax, Wn);
				break;
			}
			bOk = FMath::Abs(W) <= 0.5f && FMath::Abs(dYaw) <= 0.5f && V >= 0.8f * VMax && V <= 1.02f * VMax && Wn == 0
			      && P->IsFreeLookLocked() && P->Move->bHeadingLock;
			Got = FString::Printf(TEXT("舵の利き %+.2f°/s・向きの変化 %+.2f°（どちらも 0.5 以内 = 進行方向を固定・D が効かない）・前後の速さ %.2f m/s（最高速 %.2f の 0.8〜1.02 倍 = 走り続けている・Shift で加速しない）・壁 %d 回（0 が条件）・自由アングル %s"),
			                      W, dYaw, V, VMax, Wn, P->FreeLookStateName());
			break;
		}
		default: break;
		}
		KeyInject(S.K0, false);
		if (S.K1 != EKeys::Invalid) { KeyInject(S.K1, false); }
		if (S.K2 != EKeys::Invalid) { KeyInject(S.K2, false); }
		bKeyHeld = false;
		if (S.EdgeIdx < 0)
		{
			(bOk ? KeyOk : KeyNg)++;
			if (!bOk) { KeyBad += FString::Printf(TEXT("%s%s"), KeyBad.IsEmpty() ? TEXT("") : TEXT(" / "), S.Name); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-KEY-RIG] %s %s: %s"), bOk ? TEXT("✅") : TEXT("🔴"), S.Name, *Got);
			++KeyStep; KeyT = 0.f;
		}
		return;
	}
	if (S.EdgeIdx >= 0 && KeyT >= S.Hold + S.Settle + 0.1f)
	{
		// 確認部屋のキー: 立ち上がりが 1 回 + その効き目
		const int32 Edges = KeyEdges[S.EdgeIdx] - KeyEdge0;
		bool bEff = true;
		FString Got;
		switch (S.Check)
		{
		case CHK_HOME:    bEff = FVector2D::Distance(P->MapXY(), S0.P) < 6.f;
		                  Got = FString::Printf(TEXT("出撃点からの距離 %.1fm（6m 未満が条件。押す前は %.0fm 以上 離れている）"), FVector2D::Distance(P->MapXY(), S0.P), 20.f); break;
		case CHK_ROLE:    bEff = P->RoleIdx != KeyRole0;        Got = FString::Printf(TEXT("役割 %s → %s"), Roles[KeyRole0].Key, Roles[P->RoleIdx].Key); break;
		case CHK_RIDE:    bEff = HandIdx() != KeyHand0 && AimIdx() != KeyAim0;
		                  Got = FString::Printf(TEXT("挙動の組 %d → %d・エイムの組 %d → %d（両方が変わるのが条件）"), KeyHand0, HandIdx(), KeyAim0, AimIdx()); break;
		case CHK_HAND:    bEff = HandIdx() != KeyHand0 && AimIdx() == KeyAim0;
		                  Got = FString::Printf(TEXT("挙動の組 %d → %d・エイムの組 %d のまま"), KeyHand0, HandIdx(), AimIdx()); break;
		case CHK_AIM:     bEff = AimIdx() != KeyAim0 && HandIdx() == KeyHand0;
		                  Got = FString::Printf(TEXT("エイムの組 %d → %d・挙動の組 %d のまま"), KeyAim0, AimIdx(), HandIdx()); break;
		case CHK_SENS:    bEff = AimSensStep() != KeySens0;
		                  Got = FString::Printf(TEXT("感度の段 %d → %d（%.4f °/カウント）"), KeySens0, AimSensStep(), AimSensDeg()); break;
		case CHK_FLTOG:   bEff = FreeLookToggle() != KeyFLTog0;
		                  Got = FString::Printf(TEXT("自由アングルの方式 %d → %d（0 = 押している間 / 1 = 切り替え）"), KeyFLTog0, FreeLookToggle()); break;
		case CHK_FLRET:   bEff = FreeLookReturn() != KeyFLRet0;
		                  Got = FString::Printf(TEXT("離したとき %d → %d（%s）"), KeyFLRet0, FreeLookReturn(), FreeLookReturnName(FreeLookReturn())); break;
		case CHK_FLNUM:   bEff = FreeLookNums() != KeyFLNum0;
		                  Got = FString::Printf(TEXT("自由アングルの数 %d → %d（感度 %.4f °/カウント）"), KeyFLNum0, FreeLookNums(), FreeLookSens()); break;
		case CHK_HATCHKEY:
		{
			// 盤面 A = 落とし口が無い = 何もしない（位置が変わらない）/ 盤面 B は行列のリグ（段 17）の hkey が置き場まで測る
			// 🔴 p38: 実キーの段は入力の道 = アイドリング前進で動く（1 本目 4.9m）= 位置では測らない。H の受け手の「何もしなかった」回数 + 置き直しの跳び（10m 以上）が無い
			const float Mv = FVector2D::Distance(P->MapXY(), KeyPos0);
			const int32 Noop = HatchKeyNoop - KeyHatchNoop0;
			bEff = (XGearCCExt::NumHatches() == 0) ? (Noop == 1 && Mv < 10.f) : (XGearCCExt::BridgeCmd() == 1);
			Got = (XGearCCExt::NumHatches() == 0) ? FString::Printf(TEXT("落とし口が無い盤面 = 何もしない（受け手の「何もしなかった」%d 回 = 1 が条件・位置の変化 %.1fm = アイドリング前進のぶん・10m 未満 = 置き直しの跳びが無い）"), Noop, Mv)
			                                      : FString::Printf(TEXT("可動橋 = %d（1 = 倒れた姿が条件）"), XGearCCExt::BridgeCmd());
			break;
		}
		case CHK_BLUE1:   bEff = BlueCandIdx() == 1;            Got = FString::Printf(TEXT("青の候補 = %d（1 が条件）"), BlueCandIdx()); break;
		case CHK_BLUE0:   bEff = BlueCandIdx() == 0;            Got = FString::Printf(TEXT("青の候補 = %d（0 が条件）"), BlueCandIdx()); break;
		case CHK_CORE:    bEff = GXGearCCCoreOwner != KeyCore0; Got = FString::Printf(TEXT("コアの灯 %d → %d"), KeyCore0, GXGearCCCoreOwner); break;
		case CHK_ROW_ON:  bEff = bColorRow && ColorRowActors.Num() > 0; Got = FString::Printf(TEXT("色見本 = %d・並べた物 %d"), bColorRow ? 1 : 0, ColorRowActors.Num()); break;
		case CHK_ROW_OFF: bEff = !bColorRow && ColorRowActors.Num() == 0; Got = FString::Printf(TEXT("色見本 = %d・並べた物 %d"), bColorRow ? 1 : 0, ColorRowActors.Num()); break;
		default: break;
		}
		const bool bOk = (Edges == 1) && bEff;
		(bOk ? KeyOk : KeyNg)++;
		if (!bOk) { KeyBad += FString::Printf(TEXT("%s%s"), KeyBad.IsEmpty() ? TEXT("") : TEXT(" / "), S.Name); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-KEY-RIG] %s %s: 立ち上がり %d 回（1 回が条件）｜ %s"), bOk ? TEXT("✅") : TEXT("🔴"), S.Name, Edges, *Got);
		++KeyStep; KeyT = 0.f;
	}
}

// ════ スモーク末尾 ════
void AXGearCCGameMode::LogRuleVerification(float SmokeSec)
{
	// 基底は PRISMFALL の規則の検証行（音・ターフ・ショット・ネット・セムテックス・PE の跳ね返り）を出す。
	// CC はそのどれも実体化していないので出さない（CC のログに PRISMFALL のタグを混ぜない）。
	UE_LOG(LogTemp, Warning, TEXT("[CC-VERIFY] PRISMFALL の規則の検証行は出していない（CC はそのクラスを実体化しない）t=%.0fs"), SmokeSec);
}

void AXGearCCGameMode::OnSmokeEnd()
{
	int32 NPawn = 0, NHits = 0;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		++NPawn;
		if (It->IsPlayerControlled()) { NHits = It->Move->WallHits; }
	}
	LogGearSum(TEXT("終了時"));
	UE_LOG(LogTemp, Warning, TEXT("[CC-VERIFY] 終了時: CC の機体 %d 機 ｜ 自機の壁への接触 %d 回 ｜ 拠点の灯 %d ｜ リグ %s"),
	       NPawn, NHits, SiteLights.Num(), RigStep < 0 ? TEXT("止まっている") : TEXT("🔴 途中"));
}
