#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"
#include "XGearCCBoardView.h"
#include "XGearCCFrameRec.h"   // LOAD1（計器）
#include "XGearCCFx2.h"
#include "XGearCCCfg.h"
#include "XGearCCBoard.h"
#include "XGearGTProbe.h"
#include "XGearCCGameState.h"   // 🔴 完成フェーズ 段 1: 規則の器（全員に配る試合の状態・持ち主の状態・持ち主の口）
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearCCExt.h"           // C-2P: 増築の動く部品（可動橋・レリック・仮の形の札）
#include "XGearLook.h"            // 世界の見え（全モード共通）
#include "XGearLookLA.h"          // L-A（docs/80）: 部品ごとのビット xgear.LA
#include "XGearLookLB.h"          // L-B（docs/82）: 部品ごとのビット xgear.LB
#include "XGearCCMorning.h"
#include "XGearCCSunset.h"     // 🔴 空の流れ: 夕焼けの 1 組（docs/83 §13.18）
#include "XGearCCSkyFlow.h"    // 🔴 空の流れ: 朝 → 昼 → 夕焼け → 夜（docs/80 §13.23）       // 朝の 1 組（docs/80 §13.22・docs/83 §13.17）= xgear.CCMorning（既定は切）
#include "XGearCCDark.h"       // 🔴 tune6 段 3: 終盤の暗闇と地平線の稲光（docs/80 §13.24）
#include "XGearTuning.h"          // L-A の値（XGearTuning::LA::CC）
#include "Camera/CameraComponent.h"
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
#include "Engine/CollisionProfile.h"   // 空に貼る軽い雲の球 = 当たり無し
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"   // C-2N-C: コアの状態（材のスカラ State）
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "XGearCCVfx.h"   // docs/100 §7.1: 効果の材の表（チームの色）を塗り直す

using namespace XGearCC;

// ════ 見えの cvar（🔴 完成フェーズ 段 1 ④-2: 規則の側のファイルから移した = 名前・既定・説明の文はそのまま）════
int32 GXGearCCCoreOwner = -1;
static FAutoConsoleVariableRef CVarXGearCCCoreOwner(TEXT("xgear.CCCoreOwner"), GXGearCCCoreOwner,
	TEXT("CC: コアの灯の色の下見（-1 = 中立 / 0 = チーム A / 1 = チーム B）。制圧の規則は C-3"));
// 灯の量のノブ（確認部屋で Ric が量を決める。既定の値は XGearCCTuning.h のまま）
static float GXGearCCCoreCd = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCoreCd(TEXT("xgear.CCCoreCd"), GXGearCCCoreCd,
	TEXT("CC 灯: コアの所有の灯の強さ cd（-1 = 既定 1000 = C-2R / C-2 は 4000）"));
static float GXGearCCBaseCd = -1.f;
static FAutoConsoleVariableRef CVarXGearCCBaseCd(TEXT("xgear.CCBaseCd"), GXGearCCBaseCd,
	TEXT("CC 灯: 拠点の灯の強さ cd（-1 = 既定 800）"));
// C-2R: 盤面の外の仮の形（17 が建てる・当たりなし）の群れ。ロールバックと同じランの中の A/B に使う
int32 GXGearCCScenery = -1;
static FAutoConsoleVariableRef CVarXGearCCScenery(TEXT("xgear.CCScenery"), GXGearCCScenery,
	TEXT("CC 盤面の外（C-2R）: -1 = 全部（既定）/ ビットの和 1 = 棚の上の岩・結晶・灯 / 2 = 遠景の山並み / 4 = 雲海 / 8 = 雲に足を沈める物（崖の裾・岩柱・尖岩）/ 16 = 縁にまたがる岩 / 32 = 柱の列 / 64 = 結晶 v2（R2）/ 15 = R1 の見え / 0 = 全部消す（基準線の見え）"));
// 🔴 RI1 VFX の磨き込み（2026-12-23）: 足場の雲の層 3 枚（床より 14 m 下）は、描く順 1〜3 = 技の見え（順 0）より後に描かれ、雲海を背にした杭・壁・光を塗りつぶしていた。
//    → 空の層（−100〜−90）より後・技の見えより先（−60〜）へ。0 = 前の順（世界の始めに 1 回だけ配る）
static int32 GXGearCCMistSort = 1;
static FAutoConsoleVariableRef CVarXGearCCMistSort(TEXT("xgear.CCMistSort"), GXGearCCMistSort,
	TEXT("CC: 足場の雲の層を、技の見えより先に描く（1 = 既定 / 0 = 前の順 = 雲を背にした半透明の見えが雲に塗りつぶされる）。世界の始めに配る"));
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
int32 GXGearCCKitAsset = -1;
static FAutoConsoleVariableRef CVarXGearCCKitAsset(TEXT("xgear.CCKitAsset"), GXGearCCKitAsset,
	TEXT("C-2N-D/E/F: 盤面の資産のビット（立っている = 資産・切る = 手続き生成）= 1 口の柱 / 2 外環の門 / 4 ハローの橋脚 / 8 遮蔽 / 16 縁（崖と岩）/ 32 遺跡 / 64 柵の飾り / 128 小物 / 256 遠景の巨大構造 / 512 外環の柵 = 腰壁（見え + 壁の形の当たり・カメラを止める）/ 1024 ほかの縁の柵の見え（壁）/ 2048 外環の柵の見え（手すり）"
	     " / 4096 ハローの梁（資産 CC_BEAM）/ 8192 盤面の下の地面を取り除く（切る = 前の茶色の地面が戻る）/ 16384 盤面の下の霧の層。"
	     "既定 -1 = 建てた時の既定（🔴 真実源 = tools/c2n/kit/cc_slots.py の KINDS・18 がタグ CCK_DEFMASK に焼く）・0 = 全部手続き生成 + 地面あり。"
	     " 🔴 β ビットの整理（2026-11-25）: 33554432（2^25）= 可動橋の資産すべて（塔・腕と重り・受けの塔・葉の部品・金具）/ 1073741824（2^30）= E16 葉の先の受け。"
	     " 🔴 β F3（2026-11-26・組んだ下書き = 既定は切）: 67108864（2^26）= 可動橋の閂 E13・落とし口の襟 E14 / 134217728（2^27）= ハローの支柱 H1 × 32・延ばした梁 + 梁の当たりの箱 68（機体だけを止める・前の柱の見えを隠す）/ "
	     "268435456（2^28）= サブ拠点の台座 E2 / 2^29 = 空き。"
	     "🔴 Ric 2026-11-26「OK です。進めてください」= 3 つとも既定で入 = 既定 1606381815。組んだ下書きを切（β F3 の前）= 1136619767（サーバーとクライアントの両方に入れる）。前の数の口（2143252727・129986807）は使わない。"
	     "走れる面の当たりは変わらない（512 だけ外環の柵の当たりを腰壁の箱へ替える・2^27 は飛ぶ機体が届く梁と繋ぎの高さ z 7.65〜12 m だけ）"));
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
static FString GXGearCCKitMoss;
static FAutoConsoleVariableRef CVarXGearCCKitMoss(TEXT("xgear.CCKitMoss"), GXGearCCKitMoss,
	TEXT("C-2N-D: 縁の岩の苔の強さ \"sat:val[:mix[:tint]]\"（, でも可・mix 0 = 苔を落とさない・tint 0 = 岩を資産の色のまま = 前）（彩度の残り・明るさの倍率・落とす量 0〜1 = 0 は資産の苔のまま。空 = 材の表の MOSS = 18 が MPC に書いた既定）= 同じランの A/B"));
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
static FString GXGearCCKitHide;
static FAutoConsoleVariableRef CVarXGearCCKitHide(TEXT("xgear.CCKitHide"), GXGearCCKitHide,
	TEXT("CC 新盤面（C-2P・費用の帰属の計器）: 類の名前（: か , 区切り・前方一致は末尾に *）の物を描かない（当たりは変えない）。- か空 = 戻す（既定）。例 CORE:CORE2 / BR_* / KERB"));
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
// 🔴 β の盤面の見えの直し（p227・Ric 2026-11-22〜23・docs/78 §5o）
static int32 GXGearCCBoardV2 = -1;
static FAutoConsoleVariableRef CVarXGearCCBoardV2(TEXT("xgear.CCBoardV2"), GXGearCCBoardV2,
	TEXT("CC 盤面の見えの直し（β）: −1 = 既定（XGearCC::BoardV2Default = 31）/ ビット 1 = 雲海（足場の霧と外の雲を同じ式で）/ 2 = 遠景の山の影絵 / 4 = 台地・渓谷・山の根元を雲へ溶かす / 8 = 結晶の内側の光（状態の色は内側だけ）/ 16 = 試合の制圧の状態を結晶・光の環・床の線へ。0 = 前の見え"));
static int32 BoardV2Eff() { return (GXGearCCBoardV2 >= 0) ? GXGearCCBoardV2 : XGearCC::BoardV2Default; }
static bool BoardV2On(int32 Bit) { return (BoardV2Eff() & Bit) != 0; }
// p244: 試合の状態が変わった時の材の配り方（0 = 状態を読む類だけ = 既定 / 1 = 丸ごと = 前・陰性対照）
static int32 GXGearCCLiveFull = 0;
static FAutoConsoleVariableRef CVarXGearCCLiveFull(TEXT("xgear.CCLiveFull"), GXGearCCLiveFull,
	TEXT("CC p244: 試合の制圧の状態が変わった時の材の配り方（0 = 状態を読む類だけ = 既定 / 1 = 丸ごと配り直す = 前）"));
static int32 GXGearCCCanyon = 1;
static FAutoConsoleVariableRef CVarXGearCCCanyon(TEXT("xgear.CCCanyon"), GXGearCCCanyon,
	TEXT("CC 渓谷（遠景・西・当たり無し・影なし）: 1 = 出す（既定）/ 0 = 出さない（前の見え）"));
static int32 GXGearCCPv = 0;
static FAutoConsoleVariableRef CVarXGearCCPv(TEXT("xgear.CCPv"), GXGearCCPv,
	TEXT("CC PV・予告編用の物（渓谷の谷底を流れる水と、出口の滝）: 0 = 置かない（既定 = 試合では読み込まない）/ 1 = 置く（撮影のときだけ）"));
static float GXGearCCGlowHold = -1.f;
static FAutoConsoleVariableRef CVarXGearCCGlowHold(TEXT("xgear.CCGlowHold"), GXGearCCGlowHold,
	TEXT("CC 結晶の内側の光の争奪の揺れ: −1 = 時間で揺れる（既定）/ 0〜1 = 2 色の混ぜ具合を止める（枚を撮る口）"));
static int32 GXGearCCSubWobble = 1;
static FAutoConsoleVariableRef CVarXGearCCSubWobble(TEXT("xgear.CCSubWobble"), GXGearCCSubWobble,
	TEXT("CC サブ拠点の樹: 相手が制圧を進めている間、内側の光を 2 色の間で揺らす（1 = 既定）/ 0 = 持ち主の色のまま"));
static int32 GXGearCCWobbleV2 = 1;
static FAutoConsoleVariableRef CVarXGearCCWobbleV2(TEXT("xgear.CCWobbleV2"), GXGearCCWobbleV2,
	TEXT("CC 制圧中の結晶の色の揺れ（Ric 2026-11-23・docs/78 §5r = docs/83 §13.11）: 1 = 既定 = 制圧を進めている間 揺れる（無制圧から = 白 ↔ 色 / 取り返し = 既制圧の色 → 紫 → 取り返す側の色・残りが減るほど速く）・外周の輪は持ち主の色だけ / 0 = 前（争奪の間だけ・一定の周期）"));
static int32 GXGearCCCoreRing = 1;
static FAutoConsoleVariableRef CVarXGearCCCoreRing(TEXT("xgear.CCCoreRing"), GXGearCCCoreRing,
	TEXT("CC コアを囲む電光の輪（Ric 2026-12-11・docs/78 §5z-31）: 1 = 既定 = 持ち主と取り合いの進み（色の揺れ）を輪 2 本が出す・コアの結晶はいつも既定の色 / 0 = 前（結晶の内側の光が揺れ、外周の輪は持ち主の色だけ）。"
	     "色 = 実際のチームの色（青 = 電光の青 #47a0fd / 赤 = xgear.CCRingRed）・誰も取っていない = 白い弱い光。値 = xgear.LBParam NeonCoreK / NeonHaloK / NeonTailK / NeonHaloW / NeonGain / NeonGainNight / NeonNeutK / NeonRedK"));
static int32 GXGearCCRingRed = 0;
static FAutoConsoleVariableRef CVarXGearCCRingRed(TEXT("xgear.CCRingRed"), GXGearCCRingRed,
	TEXT("CC 電光の輪の赤の候補（Ric が目で決める）: 0 = #ff4a6a（案・桃寄りの赤）/ 1 = #ff3046（まっすぐな赤）/ 2 = #ff5a36（朱寄りの赤）。青は #47a0fd のまま"));
static int32 GXGearCCRingSplit = 0;
static FAutoConsoleVariableRef CVarXGearCCRingSplit(TEXT("xgear.CCRingSplit"), GXGearCCRingSplit,
	TEXT("CC 電光の輪の出し方の案: 0 = 既定 = 輪 2 本とも同じ色で揺れる（結晶の時と同じ値）/ 1 = 案 = 頂の輪 A は元の色のまま・外の輪 B だけが取っている側の色へ揺れる（参照の画の 2 色の輪に近い）"));
static int32 GXGearCCRidgeFar = 1;
static FAutoConsoleVariableRef CVarXGearCCRidgeFar(TEXT("xgear.CCRidgeFar"), GXGearCCRidgeFar,
	TEXT("CC 遠景の山（Ric 2026-11-23）: 1 = 既定 = 遠い山塊を外へ・低く（暗さは保つ）/ 0 = 前の置き方。値 = xgear.LBParam RidgeFarR（距離の倍率・1〜2.1）・RidgeFarZ（高さの倍率）・RidgeFarZ1・RidgeFarG2・RidgeFarG3"));
static int32 GXGearCCRidgeHide = 1;
static FAutoConsoleVariableRef CVarXGearCCRidgeHide(TEXT("xgear.CCRidgeHide"), GXGearCCRidgeHide,
	TEXT("CC 遠景の山の影絵（Ric 2026-11-25・docs/80 13.20 ①「遠景の山は全て削除」= 雲に浮かぶフィールド）: 1 = 既定 = 出さない（類 RIDGE1F・RIDGE2・RIDGE3 = 遠い山塊 R1〜R3）/ 0 = 出す（前）。渓谷・雲・近い岩・可動橋の塔は残す"));
static int32 GXGearCCMesaFar = 1;
static FAutoConsoleVariableRef CVarXGearCCMesaFar(TEXT("xgear.CCMesaFar"), GXGearCCMesaFar,
	TEXT("CC 近い台地（中距離の巨大な岩 = 資産 CC_MESA_01〜04 の 20 か所・Ric 2026-11-25・docs/80 13.20 ④）: 1 = 既定 = 外へ・大きさを変える / 0 = 前の置き方。値 = xgear.LBParam MesaFarR（距離の倍率）・MesaFarS（大きさの倍率・雲の高さを軸）"));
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

AXGearCCBoardView::AXGearCCBoardView()
{
	PrimaryActorTick.bCanEverTick = true;    // 🔴 ④-3: 自分で回るのはクライアントだけ（SetSelfDrive）。規則の側が居る世界では止めたまま = 規則の側が 5 区間を呼ぶ（順番は前と同じ）
	PrimaryActorTick.bStartWithTickEnabled = false;
	bReplicates = false;                     // 手元の見え = 配らない
}

void AXGearCCBoardView::SetSelfDrive()
{
	bSelfDrive = true;
	SetActorTickEnabled(true);
}

void AXGearCCBoardView::Tick(float DeltaSeconds)
{
	XGearCCFrameRec::FScope RecSc(TEXT("bv_tick"));   // LOAD1（計器 2・製品の版でも動く・計器が切 = 何もしない）
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_BoardView_Tick);
	Super::Tick(DeltaSeconds);
	if (!bSelfDrive) { return; }
	if (!bSelfInit)
	{
		bSelfInit = true;
		Brd().EnsureLayout();
		InitView();
		BeginView();
		UE_LOG(LogTemp, Warning, TEXT("[CC-VIEW] 手元の盤面の見えを自分で立てた（規則の側が居ない世界 = クライアント）｜ 配置 %s ｜ 拠点の灯 %d"), *Brd().LayoutFile, SiteLights.Num());
	}
	// 規則の側の Tick と同じ並び（間に挟まる規則の側の処理〔自機の戻し・役割・計器・リグ〕はクライアントには無い）
	XGearLook::TickWorld(GetWorld(), DeltaSeconds);
	{
		// 🔴 段 3: 試合のときの可動橋 = 配られた時刻から（規則の側もクライアントも同じ読み）
		const AXGearCCGameState* GSb = AXGearCCGameState::Get(GetWorld());
		const bool bNetBr = GSb && GSb->MatchStartTime >= 0.f;
		XGearCCExt::SetNetBridge(bNetBr, (bNetBr && GSb->BridgeFallTime >= 0.f) ? GSb->Now() - GSb->BridgeFallTime : -1.f);
	}
	XGearCCExt::Tick(GetWorld(), DeltaSeconds, Brd().Params);   // 🔴 可動橋は今は手元の時間で動く（N-5 の歯止め）= 段 2 でサーバーの時刻の関数へ
	TickViewHide(DeltaSeconds);
	TickViewColors(DeltaSeconds);
	TickViewScenery(DeltaSeconds);
	TickViewMats(DeltaSeconds);
	TickViewLook(DeltaSeconds);
}

UXGearCCBoard& AXGearCCBoardView::Brd() const
{
	if (!BoardPtr) { BoardPtr = UXGearCCBoard::Get(GetWorld()); }
	check(BoardPtr);
	return *BoardPtr;
}

bool AXGearCCBoardView::IsKitBoard() const { return Brd().IsKitBoard(); }
FLinearColor AXGearCCBoardView::TeamColor(int32 Team) const { return XGearCCCfg::TeamColor(Team, XGearCCCfg::LocalTeam(GetWorld())); }
float AXGearCCBoardView::GlowMul() const { return XGearCCCfg::GlowMul(); }
float AXGearCCBoardView::HeadMul() const { return XGearCCCfg::HeadMul(); }
int32 AXGearCCBoardView::BlueCandIdx() const { return XGearCCCfg::BlueCandIdx(); }

void AXGearCCBoardView::InitView()
{
	SpawnSiteLights();
}

void AXGearCCBoardView::BeginView()
{
	bFirstTickDone = true;
	XGearCCDark::ResetWorld();   // tune6 段 3: 稲光の控え（静的な値）を世界の始めに消す
	LastBlue = BlueCandIdx();
	LastCoreOwner = GXGearCCCoreOwner;
	RefreshLooks();
	ApplyLightSpecs(TEXT("起動"));   // XGearLook が最初に触る前（同じ Tick の後段）に入れる = 控えがこの値になる
	ApplyCCMPC(TEXT("起動"));
	ApplyZoneLine();
	ApplyCoreLightShape();
	ApplyBlockLid();
	CoreReadbackAt = FPlatformTime::Seconds() + 2.0;   // XGearLook の tick の後に、コアの灯の形を読み戻す
	LastLampSpec = LampSpec(); LastSiteSpec = SiteSpec(); LastCoreSpec = CoreSpec();
}

void AXGearCCBoardView::TickViewHide(float Dt)
{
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
}

void AXGearCCBoardView::TickViewColors(float Dt)
{
	// 🔴 docs/100 §7.1: 青のチームの番号（サーバーが配る）を写す。変わったら 全機の色・拠点とコアの点光・効果の材の表を塗り直す
	static int32 LastColorKey = -99;
	const int32 ColorKey = XGearCCCfg::ColorTeam(GetWorld()) + (XGearCCCfg::TeamColorAbs() ? 10 : 0);
	const bool bColorChg = (ColorKey != LastColorKey);
	if (bColorChg)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] チームの色を塗り直す: 青で描くチーム = %s（%s・前の鍵 %d → %d）"), XGearCCCfg::ColorTeam(GetWorld()) == 0 ? TEXT("A") : TEXT("B"), XGearCCCfg::TeamColorAbs() ? TEXT("実際の色") : TEXT("相対色"), LastColorKey, ColorKey);
		LastColorKey = ColorKey;
		XGearCCVfx::PushTeamColorsNow(GetWorld());
	}
	// ---- CFG が変わったら配る ----
	if (bColorChg || LastBlue != BlueCandIdx() || LastCoreOwner != GXGearCCCoreOwner
	    || LastCoreCd != CoreCd() || LastBaseCd != BaseCd() || LastGlowMul != GlowMul() || LastHeadMul != HeadMul())
	{
		LastBlue = BlueCandIdx();
		LastCoreOwner = GXGearCCCoreOwner;
		LastCoreCd = CoreCd(); LastBaseCd = BaseCd(); LastGlowMul = GlowMul(); LastHeadMul = HeadMul();
		RefreshLooks();
	}
}

void AXGearCCBoardView::TickViewScenery(float Dt)
{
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
}

void AXGearCCBoardView::TickViewMats(float Dt)
{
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
	LBGenNow = LBGen;   // 🔴 ④-2: TickViewLook が同じ値を使う（Poll は 1 フレームに 1 回 = 前と同じ）
	ApplyLBRender();
	TickBoardV2();   // 🔴 p227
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
}

void AXGearCCBoardView::TickViewLook(float Dt)
{
	const int32 LBGen = LBGenNow;   // 🔴 ④-2: TickViewMats が Poll した値（前は Tick の中の同じ局所変数）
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
	TickNight();   // 🔴 夜（docs/80 §13.21）= 基の値（上の ApplyKitLook・TickBoardV2）を配った後
	{
		// 🔴 見えの全状態の書き出し（xgear.CCLookDump <札>）= 札が変わった 40 フレーム後（配り直しと夜の掛け直しが済んだ後）に 1 回
		static FString DumpSeen;
		static int32 DumpWait = -1;
		const FString& DumpTag = XGearCCMorning::DumpTag();
		if (bFirstTickDone && DumpTag != DumpSeen) { DumpSeen = DumpTag; DumpWait = (DumpTag.IsEmpty() || DumpTag == TEXT("-")) ? -1 : 40; }
		if (DumpWait > 0) { --DumpWait; }
		else if (DumpWait == 0)
		{
			DumpWait = -1;
			float TStd = -1.f;
			const float NW = NightWant(&TStd);
			TArray<FString> Ex;
			Ex.Add(FString::Printf(TEXT("STATE|KitBoard|%d"), IsKitBoard() ? 1 : 0));
			Ex.Add(FString::Printf(TEXT("STATE|NightApplied_Want_TStd|%.4f,%.4f,%.1f"), NightApplied, NW, TStd));
			{ float SkyT = -1.f; const bool bFl = SkyFlowWant(SkyT); Ex.Add(FString::Printf(TEXT("STATE|SkyFlow_on_T_applied|%d,%.2f,%.2f"), bFl ? 1 : 0, SkyT, SkyApplied)); }
			Ex.Add(FString::Printf(TEXT("BUILT|SunLux_SkyInt_FogDensity_EV_SkyLum|%.4f,%.4f,%.6f,%.3f,%.3f"), BuiltSunLux, BuiltSkyInt, BuiltFogDensity, BuiltEV, BuiltSkyLum));
			Ex.Add(FString::Printf(TEXT("BUILT|SunRot_pitch_yaw|%.3f,%.3f"), BuiltSunRot.Pitch, BuiltSunRot.Yaw));
			Ex.Add(FString::Printf(TEXT("BUILT|SunColorLinear|%.4f,%.4f,%.4f"), BuiltSunColor.R, BuiltSunColor.G, BuiltSunColor.B));
			Ex.Add(FString::Printf(TEXT("BUILT|SkyLightColorLinear|%.4f,%.4f,%.4f"), NBSkyColBuilt.R, NBSkyColBuilt.G, NBSkyColBuilt.B));
			XGearCCMorning::DumpLook(GetWorld(), DumpSeen, Ex);
		}
	}
}

FLinearColor AXGearCCBoardView::CoreColor() const
{
	// 🔴 段 3: 試合が動いている（出撃の秒読みの後）= 配られた持ち主（GameState）から。確認部屋 = 下の下見の cvar のまま
	if (const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld()))
	{
		if (GS->MatchStartTime >= 0.f) { return (GS->CoreOwner < 0) ? FLinearColor(1.f, 1.f, 1.f) : TeamColor(GS->CoreOwner); }
	}
	// C-2: 下見の cvar だけ。C-3 で CoreState から決める
	return (GXGearCCCoreOwner == 0 || GXGearCCCoreOwner == 1) ? TeamColor(GXGearCCCoreOwner) : Neutral;
}

// 締め（P1 VFX・ゲーム全体の敵役の 1 番）: 夜、コアを染める灯が広場の床と壁を持ち主の色 1 色で塗り、同じ色の効果が沈む → 夜の倍率にもう 1 つ掛ける口。
//   第 3 段の効果が入っている時（xgear.CCFxSet 3）だけ効く = xgear.CCFxSet 2 以下は前のまま。結晶そのものの色・床の線・輪は変えない
static float GXGearCCFxDyeNightK = 0.16f;   // 比べ（finf2・2026-12-04）= 3 人とも 0.16 が上（+0.25 / +0.12 / +0.06・読みやすさ +0.5）→ 既定。1 = 前のまま
static FAutoConsoleVariableRef CVarXGearCCFxDyeNightK(TEXT("xgear.CCFxDyeNightK"), GXGearCCFxDyeNightK,
	TEXT("CC 夜のコアを染める灯の倍率（P1 VFX の締め）: 0.16 = 既定 = 床と壁の染まりを弱く（結晶の色と床の線は同じ）/ 1 = 前のまま（夜の倍率 0.45 だけ）。xgear.CCFxSet 3 の時だけ効く"), ECVF_Default);
static float XGearCCDyeNightK(UWorld* W) { return XGearCCFx2::On(W, 3) ? FMath::Clamp(GXGearCCFxDyeNightK, 0.f, 4.f) : 1.f; }

float AXGearCCBoardView::CoreCd() const { return (GXGearCCCoreCd > 0.f) ? GXGearCCCoreCd : CoreLightLm; }

float AXGearCCBoardView::BaseCd() const { return (GXGearCCBaseCd > 0.f) ? GXGearCCBaseCd : BaseLightLm; }

float AXGearCCBoardView::LampSpec() const { return (GXGearCCLampSpec >= 0.f) ? GXGearCCLampSpec : LampSpecK; }

float AXGearCCBoardView::SiteSpec() const { return (GXGearCCSiteSpec >= 0.f) ? GXGearCCSiteSpec : SiteSpecK; }

float AXGearCCBoardView::CoreSpec() const { return (GXGearCCCoreSpec >= 0.f) ? GXGearCCCoreSpec : CoreSpecK; }

void AXGearCCBoardView::SpawnSiteLights()
{
	// 🔴 C-2N-B: 新盤面は点光を使わない（REPORT_C2N §7.9 = 拠点の色は床と尖塔の発光）= param site_lights 0
	if (Brd().Params.FindRef(TEXT("site_lights")) == TEXT("0"))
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
	for (const FXGearCCSite& S : Brd().Sites)
	{
		if (S.Kind == TEXT("core"))
		{
			// 届く半径 = √(制圧エリアの半径² + 灯の高さ²) = 床に届く半径が制圧エリアの半径（R-3）
			Add(S.P, CoreLightHM, FMath::Sqrt(Brd().ZoneRM * Brd().ZoneRM + CoreLightHM * CoreLightHM), CoreCd(), CoreColor(), TEXT("core"));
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

void AXGearCCBoardView::RefreshLooks()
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
	       TEXT("[CC-COLOR] チーム色: 青で描くチーム = %s (%.2f, %.2f, %.2f) / もう一方 = 赤 (%.2f, %.2f, %.2f) / コアの灯 = %s")
	       TEXT(" ｜ 灯の量: コア %.0fcd・拠点 %.0fcd・足元の灯 ×%.2f・前照灯 ×%.2f"),
	       BlueCands[BlueCandIdx()].Name, BlueCands[BlueCandIdx()].C.R, BlueCands[BlueCandIdx()].C.G, BlueCands[BlueCandIdx()].C.B,
	       Red.R, Red.G, Red.B,
	       GXGearCCCoreOwner == 0 ? TEXT("チーム A の色") : (GXGearCCCoreOwner == 1 ? TEXT("チーム B の色") : TEXT("中立（無彩色）")),
	       CoreCd(), BaseCd(), GlowMul(), HeadMul());
}

bool AXGearCCBoardView::ShowKitActor(const AActor* A) const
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
	if (GXGearCCCanyon == 0 && A->Tags.Contains(FName(TEXT("CCK_CANYON")))) { return false; }   // 🔴 p227: 渓谷だけを切る口（ビットは近い台地と同じ）
	{
		// 🔴 tune6 段 2（docs/78 §5z-31）: コアを囲む電光の輪。ジオメトリ表示の間は殻を出さない（類の色の枚を前と同じに保つ）
		const bool bNeonCls = A->Tags.Contains(FName(TEXT("CCK_CLS_NEON_A"))) || A->Tags.Contains(FName(TEXT("CCK_CLS_NEON_B")));
		const bool bOldRing = A->Tags.Contains(FName(TEXT("CCK_CLS_RINGA"))) || A->Tags.Contains(FName(TEXT("CCK_CLS_MARK"))) || A->Tags.Contains(FName(TEXT("CCK_CLS_MARK2")));
		if (bNeonCls || bOldRing)
		{
			const bool bRing = CoreRingOn() && GXGearCCKitGeom == 0;
			if (bNeonCls && !bRing) { return false; }
			if (bOldRing && bRing) { return false; }
		}
	}
	// 🔴 β（Ric 2026-11-25・docs/80 13.20 ①）: 遠景の山の影絵 = 遠い山塊の類（RIDGE1F・RIDGE2・RIDGE3）を出さない（xgear.CCRidgeHide 0 で前）。
	//    類 RIDGE1（R1 + 手続きの台地）は近い台地の資産が切のときだけ出る前の見え = ここでは触らない
	if (GXGearCCRidgeHide != 0 && !A->Tags.Contains(FName(TEXT("CCK_ASSET")))
	    && (A->Tags.Contains(FName(TEXT("CCK_CLS_RIDGE1F"))) || A->Tags.Contains(FName(TEXT("CCK_CLS_RIDGE2"))) || A->Tags.Contains(FName(TEXT("CCK_CLS_RIDGE3"))))) { return false; }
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
	if (A->Tags.Contains(FName(TEXT("CCK_CRYS2"))))
	{
		// 🔴 β F3（Ric 2026-11-26）: 種類のビットに乗る結晶 v2（ハローの途切れ目の上の結晶 = CCK_PXA + CCK_SLOTBIT_）= v2 の見せ方で、かつ種類のビットが入のときだけ
		if (A->Tags.Contains(FName(TEXT("CCK_PXA"))))
		{
			int32 BitG = 0, DmG = -1;
			for (const FName& T : A->Tags)
			{
				const FString TS = T.ToString();
				if (TS.StartsWith(TEXT("CCK_SLOTBIT_"))) { BitG = FCString::Atoi(*TS.RightChop(12)); }
				else if (TS.StartsWith(TEXT("CCK_DEFMASK_"))) { DmG = FCString::Atoi(*TS.RightChop(12)); }
			}
			const int32 MaskG = (GXGearCCKitAsset >= 0) ? GXGearCCKitAsset : (DmG >= 0 ? DmG : 31);
			return CrystalLookEff() == 5 && BitG > 0 && (MaskG & BitG) != 0;
		}
		return CrystalLookEff() == 5;
	}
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

void AXGearCCBoardView::ApplyLBRender()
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
			if (It->Tags.Contains(FName(TEXT("CCK_LB_MIST"))))
			{
				LBMistActors.Add(*It); LBMistBuiltZ.Add(float(It->GetActorLocation().Z));
				if (GXGearCCMistSort != 0 && GXGearCCPv == 0) { if (UStaticMeshComponent* Ms = It->GetStaticMeshComponent()) { if (Ms->TranslucencySortPriority > 0) { Ms->SetTranslucentSortPriority(Ms->TranslucencySortPriority - 61); } } }
			}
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
		const FString Key = FString::Printf(TEXT("%d|%d|%d|%d|%d|%d|V%d"), XGearLookLB::Generation(), GXGearCCKitGeom, GXGearCCKitAsset, GXGearCCKitParts, GXGearCCScenery, int32(MistDz * 100.f), BoardV2Eff());
		if (Key != LastLBAtmosKey)
		{
			LastLBAtmosKey = Key;
			int32 NMistOn = 0, NMistSea = 0, NMistSeaMiss = 0;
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
				// 🔴 p227（xgear.CCBoardV2 のビット 1）: 足場の雲の層 = 雲海の式の写し（18 の M_CCK_<盤面>_MISTSEA_<k>）= 外の雲と同じ式。切れば建てた材
				if (AStaticMeshActor* SA = Cast<AStaticMeshActor>(A))
				{
					if (UStaticMeshComponent* MC = SA->GetStaticMeshComponent())
					{
						if (!LBMistBuiltMat.Contains(MC)) { LBMistBuiltMat.Add(MC, MC->GetMaterial(0)); KitOrigKeep.AddUnique(MC->GetMaterial(0)); }
						int32 Kk = -1;
						for (const FName& T : A->Tags) { const FString TS = T.ToString(); if (TS.StartsWith(TEXT("CCK_LBMISTK_"))) { Kk = FCString::Atoi(*TS.RightChop(12)); break; } }
						UMaterialInterface* WantM = LBMistBuiltMat[MC].Get();
						const FString* BN = Brd().Params.Find(TEXT("name"));
						if (BoardV2On(1) && Kk >= 0 && BN)
						{
							const FString N = FString::Printf(TEXT("M_CCK_%s_MISTSEA_%d"), **BN, Kk);
							if (UMaterialInterface* Sm = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N))) { WantM = Sm; ++NMistSea; }
							else { ++NMistSeaMiss; }
						}
						if (WantM && MC->GetMaterial(0) != WantM) { MC->SetMaterial(0, WantM); }
					}
				}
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
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOARDV2] 足場の雲の層: 雲海の式の材 %d 枚 / 在る %d 枚（xgear.CCBoardV2 のビット 1 %s）%s"), NMistSea, LBMistActors.Num(), BoardV2On(1) ? TEXT("入") : TEXT("切"),
			       NMistSeaMiss > 0 ? TEXT(" ｜ 🔴 写しの材が無い（18 を建て直す）") : TEXT(""));
			UE_LOG(LogTemp, Warning, TEXT("[LB-ATMOS] 大気（ビット 4）%s・空の層（ビット 8）%s ｜ 雲の層 v2 出す %d / 在る %d（上げ下げ %+.2fm）・前の霧の面 %s（%s）・空の層の球 %s（%s）｜ ジオメトリ表示 %d"),
			       XGearLookLB::On(XGearLookLB::Atmos) ? TEXT("入") : TEXT("切"), XGearLookLB::On(XGearLookLB::Sky) ? TEXT("入") : TEXT("切"),
			       NMistOn, LBMistActors.Num(), MistDz, bOrig ? TEXT("出す") : TEXT("隠す"), LBMistOrig.IsValid() ? TEXT("在る") : TEXT("🔴 無い"),
			       bSky ? TEXT("出す") : TEXT("隠す"), LBSkyActor.IsValid() ? TEXT("在る") : TEXT("🔴 無い = 18 を建て直す"), GXGearCCKitGeom);
		}
	}
}

int32 AXGearCCBoardView::CrystalLookEff() const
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

void AXGearCCBoardView::ApplySubTree()
{
	// 🔴 C-4H 段 7（Ric 2026-11-18・docs/78 §5c.5）: サブ拠点の結晶の樹 = タグ CCK_SUBTREE_<段> の物を ShowKitActor の規則で配り、段ごとに数えて印字する
	//    （「切り替えた」と書いて重なっている / 消えているを作らない = ApplyKitAssets と同じ作法）
	int32 NBy[7] = { 0, 0, 0, 0, 0, 0, 0 }, NShownBy[7] = { 0, 0, 0, 0, 0, 0, 0 }, NBad = 0;   // 🔴 p227: 段 4〜6（36・44・54 m = Ric 2026-11-23 の候補）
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
		if (Tier > 6) { ++NBad; continue; }
		++NBy[Tier];
		NShownBy[Tier] += bShow ? 1 : 0;
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-SUBTREE] サブ拠点の結晶の樹 xgear.CCSubTree %d（実効の段 %d・既定 %d）｜ 樹を出さないときの物 %d/%d・段 1 %d/%d・段 2 %d/%d・段 3 %d/%d（出している/在る）%s"),
	       GXGearCCSubTree, SubTreeEff(), XGearCC::SubTreeTierDefault, NShownBy[0], NBy[0], NShownBy[1], NBy[1], NShownBy[2], NBy[2], NShownBy[3], NBy[3],
	       NBad > 0 ? *FString::Printf(TEXT("・🔴 段の番号が 0〜6 の外 %d 個"), NBad) : TEXT(""));
	UE_LOG(LogTemp, Warning, TEXT("[CC-SUBTREE] 大きい段（p227）: 段 4 %d/%d・段 5 %d/%d・段 6 %d/%d（出している/在る）"), NShownBy[4], NBy[4], NShownBy[5], NBy[5], NShownBy[6], NBy[6]);
	ApplyCamPillars();
}

void AXGearCCBoardView::ApplyCamPillars()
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
		for (const FXGearCCSite& S : Brd().Sites)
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

void AXGearCCBoardView::ApplyKitAssets()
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
	// 🔴 β F3（Ric 2026-11-26「梁と新しい繋ぎに当たりを付ける・単純な箱でよい」）: ハローの梁と繋ぎの箱（18 が置く・タグ CCK_COLBIT_<ビット>）=
	//    そのビットが実効のマスク（xgear.CCKitAsset・既定 −1 = 18 が焼いた CCK_DEFMASK_）に立つときだけ当たりを有効。ビットの数は決め打ちしない（タグで読む）。
	//    応答は 18 が焼いた物（機体だけを止める = 物の種類 Destructible・Pawn だけ Block = カメラの柱と同じ作り = 弾〔物の種類の問い〕・Visibility・カメラは抜ける）。
	//    見えは持たない（隠したまま・梁と繋ぎの資産が見えを持つ）
	{
		int32 NColB = 0, NColBOn = 0, BitC = 0, DefMaskC = -1;
		AActor* Probe = nullptr;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			int32 Bc = 0, Dm = -1;
			for (const FName& T : It->Tags)
			{
				const FString TS = T.ToString();
				if (TS.StartsWith(TEXT("CCK_COLBIT_"))) { Bc = FCString::Atoi(*TS.RightChop(11)); }
				else if (TS.StartsWith(TEXT("CCK_DEFMASK_"))) { Dm = FCString::Atoi(*TS.RightChop(12)); }
			}
			if (Bc <= 0) { continue; }
			const int32 Mask = (GXGearCCKitAsset >= 0) ? GXGearCCKitAsset : (Dm >= 0 ? Dm : 0);
			const bool bOn = (Mask & Bc) != 0;
			if (It->GetActorEnableCollision() != bOn) { It->SetActorEnableCollision(bOn); }
			++NColB;
			NColBOn += It->GetActorEnableCollision() ? 1 : 0;
			BitC = Bc;
			DefMaskC = Dm;
			// 読み戻しの箱 = 繋ぎの箱（印 CCK_HALOCOL_SPAN）が在ればそれ・無ければ最初の箱（🔴 2026-11-26: 繋ぎ H2 を外して梁を延ばした = 印の箱が無くなり、線を引かずに黙っていた）
			if (It->Tags.Contains(FName(TEXT("CCK_HALOCOL_SPAN"))) && !(Probe && Probe->Tags.Contains(FName(TEXT("CCK_HALOCOL_SPAN"))))) { Probe = *It; }
			else if (!Probe) { Probe = *It; }
		}
		if (NColB > 0)
		{
			// 読み戻し（繋ぎの箱 1 つ = 道の上の高さ 7.65〜12 m に他の当たりは無い）: 箱の厚みの外 3 m から芯へ水平の線を 3 通り =
			//    有効なら Pawn のチャンネルは箱で止まる / 🔴 弾と同じ問い（物の種類 WorldStatic・WorldDynamic・Pawn = XGearCCCombat の線）と Visibility（床の読み・bot の目・見通し）は素通り
			//    （監査役 2026-11-26 X-1 = 弾の道を測っていなかった = Visibility の素通りは弾の証人にならない）
			FString ProbeS = TEXT("箱が無い");
			if (Probe)
			{
				const FVector C = Probe->GetActorLocation();
				const FVector Rt = Probe->GetActorRightVector();
				const float Half = float(Probe->GetActorScale3D().Y) * 50.f;
				const FVector S0 = C - Rt * (Half + 300.f);
				FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCHaloColProbe), false);
				FHitResult Hp, Hv, Hs;
				// 当たった相手が「ハローの当たりの箱のどれか」（隣の列の箱が手前に在ることがある = 外の列の箱へ内から引くと内の列の箱で止まる）
				auto IsHaloBox = [](const AActor* HA)
				{
					if (!HA) { return false; }
					for (const FName& T2 : HA->Tags) { if (T2.ToString().StartsWith(TEXT("CCK_COLBIT_"))) { return true; } }
					return false;
				};
				const bool bPawn = GetWorld()->LineTraceSingleByChannel(Hp, S0, C, ECC_Pawn, Q) && IsHaloBox(Hp.GetActor());
				const bool bVis = GetWorld()->LineTraceSingleByChannel(Hv, S0, C, ECC_Visibility, Q) && IsHaloBox(Hv.GetActor());
				FCollisionObjectQueryParams Obj;
				Obj.AddObjectTypesToQuery(ECC_WorldStatic);
				Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
				Obj.AddObjectTypesToQuery(ECC_Pawn);
				const bool bShot = GetWorld()->LineTraceSingleByObjectType(Hs, S0, C, Obj, Q) && IsHaloBox(Hs.GetActor());
				const bool bOnNow = Probe->GetActorEnableCollision();
				ProbeS = FString::Printf(TEXT("Pawn の線 %s・弾の線（物の種類）%s・Visibility の線 %s %s"), bPawn ? TEXT("止まる") : TEXT("素通り"),
				                         bShot ? TEXT("止まる") : TEXT("素通り"), bVis ? TEXT("止まる") : TEXT("素通り"),
				                         (bPawn == bOnNow && !bVis && !bShot) ? TEXT("✅") : TEXT("🔴 応答が決まりと違う"));
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-HALOCOL] ハローの梁と繋ぎの当たりの箱 有効 %d / 在る %d（ビット %d・xgear.CCKitAsset %d・既定 %d）｜ 箱の読み戻し: %s"),
			       NColBOn, NColB, BitC, GXGearCCKitAsset, DefMaskC, *ProbeS);
		}
		else if (IsKitBoard())
		{
			// 🔴 監査役 J-1（2026-11-26）: 箱が 0 のときも黙らない（古い地図 = 18 を建て直す前 = 型 D の空振りを名指しする）
			UE_LOG(LogTemp, Warning, TEXT("[CC-HALOCOL] ハローの梁と繋ぎの当たりの箱 有効 0 / 在る 0 ｜ 🔴 箱が無い（盤面の地図が β F3 より前 = content 18 を建て直す）"));
		}
	}
}

void AXGearCCBoardView::ApplyScenery(int32 Mask)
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

void AXGearCCBoardView::ApplyCCMPC(const TCHAR* Why)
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

void AXGearCCBoardView::ApplyZoneLine()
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

void AXGearCCBoardView::ApplyCoreLightShape()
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

void AXGearCCBoardView::ApplyBlockLid()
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

// ================================================================ 🔴 p227: β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o・docs/80 13.17）
//   見えだけ（試合の数・判定・複製は変えない）。読むのは全員に配られている試合の状態（コアの持ち主・争奪の 1 ビット・サブ拠点の持ち主と制圧を進めている側）だけ
//   = HUD の札が前から出している物と同じ（新しい情報を世界の側に出さない）。争奪の揺れは時間だけで動く（進み・内部の数では動かさない = docs/78 §5m-1）。
FLinearColor AXGearCCBoardView::GlowTeam(int32 Team) const
{
	// チームの色（相対色 = 自分の側は青の候補・相手は赤）を濃くして最大の成分でならす = 内側の光の色
	const FLinearColor C = TeamColor(Team);
	const float G = XGearLookLB::P(TEXT("GlowSat"), XGearTuning::LB::CC::GlowSat);
	FLinearColor O(FMath::Pow(FMath::Max(C.R, 0.f), G), FMath::Pow(FMath::Max(C.G, 0.f), G), FMath::Pow(FMath::Max(C.B, 0.f), G), 1.f);
	const float Mx = FMath::Max3(O.R, O.G, O.B);
	if (Mx > 1e-4f) { O.R /= Mx; O.G /= Mx; O.B /= Mx; }
	return O;
}

int32 AXGearCCBoardView::CoreMarkEff() const
{
	if (GXGearCCMarkState > 0) { return FMath::Clamp(GXGearCCMarkState, 0, 3); }   // 確認部屋の見本が先
	if (!IsKitBoard() || !BoardV2On(16) || GetNetMode() == NM_DedicatedServer) { return 0; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());
	if (!GS || GS->MatchStartTime < 0.f) { return 0; }
	if (GS->bCoreContested && GXGearCCWobbleV2 == 0) { return 3; }   // p253: 複合の色は出さない = 持ち主だけ
	if (GS->CoreOwner < 0) { return 0; }
	return (GS->CoreOwner == XGearCCCfg::ColorTeam(GetWorld())) ? 1 : 2;   // 🔴 docs/100 §7.1: State 1 = 焼いた青 = 青で描くチーム
}

AXGearCCBoardView::FCCGlow AXGearCCBoardView::CoreGlow() const
{
	// 🔴 tune6 段 2: 輪が入の間、結晶そのものはいつも既定の色（中立・揺れない）。持ち主と取り合いは輪が出す（RingCols）
	if (CoreRingOn()) { FCCGlow N; N.A = N.B = N.Mid = FLinearColor(0.936f, 0.957f, 1.f); return N; }
	return CoreGlowRaw();
}

AXGearCCBoardView::FCCGlow AXGearCCBoardView::CoreGlowRaw() const
{
	FCCGlow G;
	G.A = G.B = G.Mid = FLinearColor(0.936f, 0.957f, 1.f);
	if (GXGearCCWobbleV2 != 0 && GXGearCCMarkState <= 0)
	{
		// p253: 試合の状態（複製される持ち主・制圧している側）から。揺れ = 誰かが制圧を進めている間（争奪で止まっている間も、その時の速さのまま）
		const AXGearCCGameState* GSc = AXGearCCGameState::Get(GetWorld());
		if (!IsKitBoard() || !BoardV2On(16) || GetNetMode() == NM_DedicatedServer || !GSc || GSc->MatchStartTime < 0.f) { return G; }
		return SiteGlow(0, int32(GSc->CoreOwner), int32(GSc->CoreCapTeam));
	}
	const int32 M = CoreMarkEff();
	const int32 Local = XGearCCCfg::ColorTeam(GetWorld());   // 🔴 docs/100 §7.1: 青で描くチーム（State 1 = 焼いた青）
	G.State = M;
	if (M == 1) { G.A = G.B = GlowTeam(Local); G.TeamA = G.TeamB = Local; }
	else if (M == 2) { G.A = G.B = GlowTeam(1 - Local); G.TeamA = G.TeamB = 1 - Local; }
	else if (M == 3)
	{
		G.bWobble = true; G.A = GlowTeam(Local); G.B = GlowTeam(1 - Local); G.TeamA = Local; G.TeamB = 1 - Local;
		if (GXGearCCWobbleV2 != 0)
		{
			// p253: 見本の「争奪」= 取り返しの形（自分の側の色 → 紫 → 相手の色・基本の周期）
			namespace LBC = XGearTuning::LB::CC;
			G.State = 1; G.bMidSet = true;
			G.Mid = FLinearColor(XGearLookLB::P(TEXT("GlowMidR"), LBC::GlowMidR), XGearLookLB::P(TEXT("GlowMidG"), LBC::GlowMidG), XGearLookLB::P(TEXT("GlowMidB"), LBC::GlowMidB), 1.f);
		}
	}
	return G;
}

AXGearCCBoardView::FCCGlow AXGearCCBoardView::SiteGlow(int32 Site, int32 OwnT, int32 CapT) const
{
	// p253（決まり 1・2・5）: 場所の内側の光の 3 色。A = 元の色・Mid = 間の色・B = 制圧している側の色
	FCCGlow G;
	const FLinearColor Neu(0.936f, 0.957f, 1.f);
	const int32 Local = XGearCCCfg::ColorTeam(GetWorld());   // 🔴 docs/100 §7.1: 青で描くチーム（State 1 = 焼いた青）
	G.State = (OwnT < 0) ? 0 : ((OwnT == Local) ? 1 : 2);
	G.A = G.B = G.Mid = (OwnT >= 0) ? GlowTeam(OwnT) : Neu;
	G.TeamA = G.TeamB = OwnT;
	G.bANeutral = (OwnT < 0);
	if (CapT >= 0 && CapT != OwnT)
	{
		namespace LBC = XGearTuning::LB::CC;
		G.bWobble = true;
		G.Site = Site;
		G.B = GlowTeam(CapT);
		G.TeamB = CapT;
		const int32 From = (OwnT >= 0) ? OwnT : GlowTbFrom[FMath::Clamp(Site, 0, 2)];
		if (From >= 0)
		{
			// 取り返し: 既制圧の色 → 紫 → 取り返す側の色
			G.A = GlowTeam(From);
			G.TeamA = From;
			G.bANeutral = false;
			G.bMidSet = true;
			G.Mid = FLinearColor(XGearLookLB::P(TEXT("GlowMidR"), LBC::GlowMidR), XGearLookLB::P(TEXT("GlowMidG"), LBC::GlowMidG), XGearLookLB::P(TEXT("GlowMidB"), LBC::GlowMidB), 1.f);
		}
		else
		{
			// 無制圧から: 白 ↔ 制圧している側の色（間 = 2 色の真ん中）
			G.A = Neu;
			G.TeamA = -1;
			G.bANeutral = true;   // 間の色は材へ渡す時に、明るさを合わせた白と色の真ん中で作る
		}
	}
	return G;
}

// ════ tune6 段 2（Ric 2026-12-11・docs/78 §5z-31）: コアを囲む電光の輪 ════
//   見えだけ。読むのは CoreGlowRaw（= 全員に配られている持ち主・取っている側）と、結晶の時と同じ混ぜ具合（TickGlowMix の場所 0）。新しい決まり・複製の値は足さない。
bool AXGearCCBoardView::CoreRingOn() const
{
	if (GXGearCCCoreRing == 0 || !IsKitBoard() || GetNetMode() == NM_DedicatedServer) { return false; }
	if (NeonHave < 0)
	{
		NeonHave = 0;
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It) { if (It->Tags.Contains(FName(TEXT("CCK_CLS_NEON_B")))) { NeonHave = 1; break; } }
		if (NeonHave == 0) { UE_LOG(LogTemp, Error, TEXT("[CC-RING] 🔴 電光の輪の殻（類 NEON_B）が盤面に無い = 前の輪と結晶の揺れのまま（content 18 を建て直す）")); }
	}
	return NeonHave == 1;
}

FLinearColor AXGearCCBoardView::RingTeamCol(int32 Team) const
{
	// 輪の光の色（線形・強さ込み）。青 = 電光の青 #47a0fd・赤 = その青と同じ強さの電光の赤（候補 3 つ）・誰も取っていない = 白い弱い光。実際のチームの色（docs/100 §7.1）
	if (Team < 0) { const float K = XGearLookLB::P(TEXT("NeonNeutK"), 0.30f); return FLinearColor(0.93f * K, 0.96f * K, 1.f * K, 1.f); }
	static const FColor NeonBlue(0x47, 0xA0, 0xFD);
	static const FColor NeonRed[3] = { FColor(0xFF, 0x4A, 0x6A), FColor(0xFF, 0x30, 0x46), FColor(0xFF, 0x5A, 0x36) };
	const bool bBlue = XGearCCCfg::TeamIsBlue(Team, XGearCCCfg::LocalTeam(GetWorld()));
	FLinearColor C = bBlue ? FLinearColor(NeonBlue) : FLinearColor(NeonRed[FMath::Clamp(GXGearCCRingRed, 0, 2)]);   // sRGB → 線形
	const float Mx = FMath::Max3(C.R, C.G, C.B);
	const float K = (bBlue ? XGearLookLB::P(TEXT("NeonBlueK"), 1.f) : XGearLookLB::P(TEXT("NeonRedK"), 1.f)) / FMath::Max(Mx, 1e-3f);   // いちばん強い成分を 1 にならす = 青と赤が同じ強さ
	return FLinearColor(C.R * K, C.G * K, C.B * K, 1.f);
}

void AXGearCCBoardView::RingCols(int32 Ring, FLinearColor& A, FLinearColor& Mid, FLinearColor& B, float& Site, bool& bWob) const
{
	// 輪の 3 色（元の色 → 間の色 → 取っている側の色）と、混ぜ具合を読む場所。結晶の内側の光と同じ読み（CoreGlowRaw）から。Ring 0 = 頂の輪 A / 1 = 外の輪 B
	const FCCGlow G = CoreGlowRaw();
	A = RingTeamCol(G.TeamA);
	B = G.bWobble ? RingTeamCol(G.TeamB) : A;
	if (G.bWobble && G.bMidSet)
	{
		// 取り返し = 元の持ち主の色 → 菫（電光）→ 取り返す側の色
		const float K = XGearLookLB::P(TEXT("NeonMidK"), 1.f);
		Mid = FLinearColor(0.42f * K, 0.20f * K, 1.f * K, 1.f);
	}
	else { Mid = FLinearColor((A.R + B.R) * 0.5f, (A.G + B.G) * 0.5f, (A.B + B.B) * 0.5f, 1.f); }
	Site = G.bWobble ? float(G.Site) : -1.f;
	bWob = G.bWobble;
	if (GXGearCCRingSplit != 0 && Ring == 0) { B = Mid = A; Site = -1.f; bWob = false; }   // 案: 頂の輪は元の色のまま
}

float AXGearCCBoardView::RingNightK() const
{
	// 今の空の夜の重み（0 = 昼まで・1 = 夜）= 輪の強さを空の明るさに合わせる
	if (bSkyFlowWas) { float Wt[4]; XGearCCSkyFlow::Weights(SkyApplied, Wt); return FMath::Clamp(Wt[3], 0.f, 1.f); }
	return FMath::Clamp(NightApplied, 0.f, 1.f);
}

void AXGearCCBoardView::TickCoreRing()
{
	if (!CoreRingOn()) { return; }
	UWorld* W = GetWorld();
	if (!W) { return; }
	// 強さ: 昼 → 夜で露出が上がる分を下げる（xgear.LBParam NeonGain × NeonGainDay / NeonGainNight）
	const float Gain = XGearLookLB::P(TEXT("NeonGain"), 1.f) * FMath::Lerp(FMath::Lerp(XGearLookLB::P(TEXT("NeonGainDay"), 1.5f), XGearLookLB::P(TEXT("NeonGainNight"), 0.7f), RingNightK()),
		XGearLookLB::P(TEXT("NeonGainDark"), 0.55f), FMath::Clamp(DarkNow, 0.f, 1.f));   // 段 3: 暗闇の中 = 周りが暗い分だけ下げる（白く飛ばさない）
	if (!FMath::IsNearlyEqual(Gain, RingGainLast, 1e-3f))
	{
		RingGainLast = Gain;
		for (TPair<FString, TObjectPtr<UMaterialInstanceDynamic>>& KV : NeonMIDs) { if (KV.Value) { KV.Value->SetScalarParameterValue(TEXT("NeonGain"), Gain); } }
	}
	// 周りの床と結晶への淡い照り返し = 前から在るコアの染める灯（足さない）の色を、輪の今の色へ
	FLinearColor A, Md, B;
	float Site = -1.f;
	bool bWob = false;
	RingCols(1, A, Md, B, Site, bWob);
	float Mm = 0.f;
	if (bWob)
	{
		if (GXGearCCGlowHold >= 0.f) { Mm = FMath::Clamp(GXGearCCGlowHold, 0.f, 1.f); }
		else if (Site > -0.5f) { Mm = FMath::Clamp(GlowMixNow[FMath::Clamp(FMath::RoundToInt(Site), 0, 2)], 0.f, 1.f); }
		else { Mm = 0.5f - 0.5f * FMath::Cos(6.2831853f * float(W->GetTimeSeconds()) / FMath::Clamp(XGearLookLB::P(TEXT("GlowWobbleSec"), XGearTuning::LB::CC::GlowWobbleSec), 0.33f, 30.f)); }
	}
	const FLinearColor P0 = (Mm < 0.5f) ? A : Md, P1 = (Mm < 0.5f) ? Md : B;
	const float U = (Mm < 0.5f) ? Mm * 2.f : Mm * 2.f - 1.f;
	const FLinearColor C(FMath::Lerp(P0.R, P1.R, U), FMath::Lerp(P0.G, P1.G, U), FMath::Lerp(P0.B, P1.B, U), 1.f);
	if (C.Equals(RingLightLast, 0.004f)) { return; }
	RingLightLast = C;
	if (!bCoreLightsRead)
	{
		bCoreLightsRead = true;
		for (TActorIterator<APointLight> It(W); It; ++It) { if (It->Tags.Contains(FName(TEXT("CCK_LB_CORELIGHT")))) { if (ULightComponent* LC = It->GetLightComponent()) { CoreLightsW.Add(LC); } } }
	}
	const float Mx = FMath::Max3(C.R, C.G, C.B);
	// 灯の色 = 輪の色を白へ少し寄せる（照り返しは淡く・床と機体をチームの色で濃く染めない）
	const float Wk = FMath::Clamp(XGearLookLB::P(TEXT("NeonLightWhite"), 0.35f), 0.f, 1.f);
	const FLinearColor L = (Mx > 1e-4f) ? FLinearColor(FMath::Lerp(C.R / Mx, 1.f, Wk), FMath::Lerp(C.G / Mx, 1.f, Wk), FMath::Lerp(C.B / Mx, 1.f, Wk), 1.f) : FLinearColor::White;
	for (const TWeakObjectPtr<ULightComponent>& Lw : CoreLightsW) { if (ULightComponent* LC = Lw.Get()) { LC->SetLightColor(L, /*bSRGB=*/false); } }
}

AXGearCCBoardView::FCCGlow AXGearCCBoardView::SubGlow(const FVector& WorldPos) const
{
	FCCGlow G;
	const FLinearColor Neu(0.936f, 0.957f, 1.f);
	G.A = G.B = Neu;
	const int32 Local = XGearCCCfg::ColorTeam(GetWorld());   // 🔴 docs/100 §7.1: 青で描くチーム（State 1 = 焼いた青）
	if (GXGearCCIsleState > 0)
	{
		// 確認部屋の見本: 1 両方青 / 2 両方赤 / 3 各中州をその側の色（設計の y < 0 = UE の Y > 0 = 南西 = 青）
		const bool bBlue = (GXGearCCIsleState == 1) || (GXGearCCIsleState == 3 && ((WorldPos.Y > 0.0) == (Local == 0)));   // 3 = 各中州をその側のチームの色（南西 = チーム A の側 = A が青なら青）= 網の監査 c1 軽い 6
		G.State = bBlue ? 1 : 2;
		G.A = G.B = GlowTeam(bBlue ? Local : 1 - Local);
		return G;
	}
	if (!IsKitBoard() || !BoardV2On(16) || GetNetMode() == NM_DedicatedServer) { return G; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());
	if (!GS || GS->MatchStartTime < 0.f) { return G; }
	// サブ拠点の番号 = 配置の site の sub の順（規則と同じ並び）。この部品にいちばん近い sub
	int32 Idx = -1, k = 0;
	double Best = 1e30;
	for (const FXGearCCSite& S : Brd().Sites)
	{
		if (S.Kind != TEXT("sub")) { continue; }
		const double D = FVector::DistSquared2D(MapToWorld(S.P, 0.f), WorldPos);
		if (D < Best) { Best = D; Idx = k; }
		++k;
	}
	if (Idx < 0 || Idx > 1 || Best > FMath::Square(6000.0)) { return G; }
	const int32 OwnT = (Idx == 0) ? int32(GS->SubOwner0) : int32(GS->SubOwner1);
	const int32 CapT = (Idx == 0) ? int32(GS->SubCapTeam0) : int32(GS->SubCapTeam1);
	if (GXGearCCWobbleV2 != 0) { return SiteGlow(Idx + 1, OwnT, (GXGearCCSubWobble != 0) ? CapT : -1); }   // p253
	if (OwnT >= 0) { G.State = (OwnT == Local) ? 1 : 2; G.A = G.B = GlowTeam(OwnT); }
	if (GXGearCCSubWobble != 0 && CapT >= 0 && CapT != OwnT) { G.bWobble = true; G.B = GlowTeam(CapT); }   // 相手が制圧を進めている = 今の色と相手の色の間で揺れる
	return G;
}

void AXGearCCBoardView::SetGlowParams(UMaterialInstanceDynamic* MID, const FCCGlow& G, int32 PrevState, bool bTree, const FVector& HeartPos, float HeartRadM) const
{
	if (!MID) { return; }
	namespace LBC = XGearTuning::LB::CC;
	const bool bOn = IsKitBoard() && BoardV2On(8);
	MID->SetScalarParameterValue(TEXT("GlowOn"), bOn ? 1.f : 0.f);
	if (!bOn)
	{
		MID->SetScalarParameterValue(TEXT("State"), static_cast<float>(PrevState));   // 前の作り = 体ごと状態の色
		return;
	}
	MID->SetScalarParameterValue(TEXT("State"), 0.f);   // 体（吸収・乳白・表の反射）は中立のまま = 白い透明感を残す
	const bool bNeutral = (G.State == 0 && !G.bWobble);
	const float KCn = XGearLookLB::P(TEXT("GlowCoreN"), LBC::GlowCoreN), KCo = XGearLookLB::P(TEXT("GlowCore"), LBC::GlowCore);
	const float KC = bNeutral ? KCn : KCo;
	const float KS = bNeutral ? XGearLookLB::P(TEXT("GlowScatN"), LBC::GlowScatN) : XGearLookLB::P(TEXT("GlowScat"), LBC::GlowScat);
	const float KH = bTree ? (bNeutral ? XGearLookLB::P(TEXT("GlowTreeHeartN"), LBC::GlowTreeHeartN) : XGearLookLB::P(TEXT("GlowTreeHeart"), LBC::GlowTreeHeart))
	                       : (bNeutral ? XGearLookLB::P(TEXT("GlowHeartN"), LBC::GlowHeartN) : XGearLookLB::P(TEXT("GlowHeart"), LBC::GlowHeart));
	FLinearColor A = G.A;
	if (((GXGearCCWobbleV2 != 0) ? G.bANeutral : (G.State == 0)) && G.bWobble && KCo > 1e-3f) { const float Kk = KCn / KCo; A.R *= Kk; A.G *= Kk; A.B *= Kk; }   // 中立 ↔ 色の揺れ = 白の側は中立の明るさ（p253: 取り返しの中立化の後は、元の色のまま）
	{
		// p253: 間の色と、混ぜ具合を読む場所。前の作り（xgear.CCWobbleV2 0）・揺れない時 = 間の色は 2 色の真ん中 = 前と同じ式
		const bool bMid3 = GXGearCCWobbleV2 != 0 && G.bWobble && G.bMidSet;
		const FLinearColor Md = bMid3 ? G.Mid : FLinearColor((A.R + G.B.R) * 0.5f, (A.G + G.B.G) * 0.5f, (A.B + G.B.B) * 0.5f, 1.f);
		MID->SetVectorParameterValue(TEXT("GlowMid"), Md);
		MID->SetScalarParameterValue(TEXT("GlowSite"), (GXGearCCWobbleV2 != 0 && G.bWobble) ? float(G.Site) : -1.f);
	}
	MID->SetVectorParameterValue(TEXT("GlowA"), A);
	MID->SetVectorParameterValue(TEXT("GlowB"), G.B);
	MID->SetVectorParameterValue(TEXT("GlowPar"), FLinearColor(KC, KS, KH, 1.f));
	MID->SetScalarParameterValue(TEXT("GlowHold"), G.bWobble ? GXGearCCGlowHold : 0.f);
	MID->SetScalarParameterValue(TEXT("GlowWobbleF"), 1.f / FMath::Clamp((GXGearCCWobbleV2 != 0) ? XGearLookLB::P(TEXT("GlowWobbleSec"), LBC::GlowWobbleSec) : LBC::GlowWobbleSecV1, 0.2f, 30.f));   // p248: 1 往復の秒（材の Sine は周期 1）
	MID->SetScalarParameterValue(TEXT("GlowTip"), XGearLookLB::P(TEXT("GlowTip"), LBC::GlowTip));
	if (bTree)
	{
		MID->SetVectorParameterValue(TEXT("HeartPos"), FLinearColor(float(HeartPos.X), float(HeartPos.Y), float(HeartPos.Z), 1.f));
		MID->SetScalarParameterValue(TEXT("HeartRad"), HeartRadM);
	}
}

void AXGearCCBoardView::ApplyRidgeFar()
{
	// p248（Ric 2026-11-23「遠くて（小さくて）暗い」）: 遠い山塊の類（RIDGE1F・RIDGE2・RIDGE3 = 18 が盤面の原点に置いた 1 つずつのメッシュ）を、
	//   盤面の原点から外へ（XY の倍率）・雲の高さを軸に低く（Z の倍率）。面は足さない。RIDGE1（山塊 + 手続きの台地 20 か所）は動かさない（台地が動く）
	namespace LBC = XGearTuning::LB::CC;
	if (!IsKitBoard()) { return; }
	const bool bFar = GXGearCCRidgeFar != 0 && BoardV2On(2);
	const float KR = bFar ? FMath::Clamp(XGearLookLB::P(TEXT("RidgeFarR"), LBC::RidgeFarR), 1.f, 2.1f) : 1.f;
	const float KZ = bFar ? FMath::Clamp(XGearLookLB::P(TEXT("RidgeFarZ"), LBC::RidgeFarZ), 0.15f, 1.5f) : 1.f;
	const float KZ1 = bFar ? FMath::Clamp(XGearLookLB::P(TEXT("RidgeFarZ1"), LBC::RidgeFarZ1), 0.15f, 1.5f) : 1.f;
	const float ZcCm = LBC::RidgeFarZc * 100.f;
	int32 N = 0, NOff = 0, NHid = 0;
	FString Rows;
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		int32 Ring = 0;
		if (It->Tags.Contains(FName(TEXT("CCK_CLS_RIDGE1F")))) { Ring = 1; }
		else if (It->Tags.Contains(FName(TEXT("CCK_CLS_RIDGE2")))) { Ring = 2; }
		else if (It->Tags.Contains(FName(TEXT("CCK_CLS_RIDGE3")))) { Ring = 3; }
		if (Ring == 0 || It->Tags.Contains(FName(TEXT("CCK_ASSET")))) { continue; }
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		if (!C || !C->GetStaticMesh()) { continue; }
		if (!RidgeFarBase.Contains(*It)) { RidgeFarBase.Add(*It, It->GetActorTransform()); }
		const FTransform T0 = RidgeFarBase[*It];
		if (!T0.GetLocation().IsNearlyZero(1.f) || !T0.GetScale3D().Equals(FVector::OneVector, 1e-3)) { ++NOff; }   // 18 は原点・倍率 1 で置く（違えば名指し）
		const float Kz = KZ * (Ring == 1 ? KZ1 : 1.f);
		if (C->Mobility != EComponentMobility::Movable) { C->SetMobility(EComponentMobility::Movable); }
		// p248b: 半透明の写しのとき = Nanite を使わない（半透明は Nanite で描けない）・ほかの半透明（結晶・霧の層）より先に、遠い輪から描く
		C->SetForceDisableNanite(bFar);
		C->SetTranslucentSortPriority(bFar ? (-90 - Ring) : 0);   // 空の層（-100）より後・霧の層と結晶（0 以上）より先
		It->SetActorScale3D(T0.GetScale3D() * FVector(KR, KR, Kz));
		It->SetActorLocation(T0.GetLocation() + FVector(0.f, 0.f, ZcCm * (1.f - Kz)));
		const FBoxSphereBounds B = C->CalcBounds(C->GetComponentTransform());
		const double RMaxM = FMath::Max(FMath::Abs(B.Origin.X) + B.BoxExtent.X, FMath::Abs(B.Origin.Y) + B.BoxExtent.Y) / 100.0, TopM = (B.Origin.Z + B.BoxExtent.Z) / 100.0, BotM = (B.Origin.Z - B.BoxExtent.Z) / 100.0;
		Rows += FString::Printf(TEXT(" ｜ R%d: 外の縁 %.0f m・頂 %.0f m・底 %.0f m"), Ring, RMaxM, TopM, BotM);
		++N;
		// 🔴 β（docs/80 13.20 ①）: 出す / 出さない（規則は ShowKitActor の 1 か所 = xgear.CCRidgeHide）
		const bool bShowR = ShowKitActor(*It);
		It->SetActorHiddenInGame(!bShowR);
		NHid += bShowR ? 0 : 1;
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-RIDGE] 遠景の山（p248・xgear.CCRidgeFar %d・山の影絵 %s）: 遠い山塊 %d 類 = 距離 × %.2f・高さ × %.2f（R1 はさらに × %.2f・軸 = 雲の高さ %.0f m）%s%s ｜ 🔴 β xgear.CCRidgeHide %d = 隠した %d / %d 類"),
	       GXGearCCRidgeFar, BoardV2On(2) ? TEXT("入") : TEXT("切"), N, KR, KZ, KZ1, LBC::RidgeFarZc, *Rows, NOff > 0 ? TEXT(" ｜ 🔴 原点・倍率 1 でない類が在る") : TEXT(""), GXGearCCRidgeHide, NHid, N);
}

void AXGearCCBoardView::ApplyMesaFar()
{
	// 🔴 β（Ric 2026-11-25・docs/80 13.20 ④「フィールドの外の中距離の巨大な岩 = 今の大きさと近さがよくない」）: 近い台地の資産（s3_mesa・s4_mesa = CC_MESA_01〜04）を
	//    盤面の原点から外へ（XY × MesaFarR）・大きさ × MesaFarS（軸 = 雲の高さ = 雲の上に出る割合は前と同じ）。面は足さない・渓谷（CCK_CANYON）は動かさない。切る = xgear.CCMesaFar 0
	namespace LBC = XGearTuning::LB::CC;
	if (!IsKitBoard()) { return; }
	const bool bOn = GXGearCCMesaFar != 0;
	const float KR = bOn ? FMath::Clamp(XGearLookLB::P(TEXT("MesaFarR"), LBC::MesaFarR), 0.5f, 6.f) : 1.f;
	const float KS = bOn ? FMath::Clamp(XGearLookLB::P(TEXT("MesaFarS"), LBC::MesaFarS), 0.2f, 4.f) : 1.f;
	const float ZcCm = LBC::MesaFarZc * 100.f;
	int32 N = 0;
	double RMin = 1e12, RMax = 0.0, TopMin = 1e12, TopMax = -1e12, SpanMax = 0.0, ElevMax = -90.0;
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		if (!It->Tags.Contains(FName(TEXT("CCK_ASSET")))) { continue; }
		if (!(It->Tags.Contains(FName(TEXT("CCK_SLOT_S4_MESA"))) || It->Tags.Contains(FName(TEXT("CCK_SLOT_S3_MESA"))))) { continue; }
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		if (!C || !C->GetStaticMesh()) { continue; }
		if (!MesaFarBase.Contains(*It)) { MesaFarBase.Add(*It, It->GetActorTransform()); }
		const FTransform T0 = MesaFarBase[*It];
		if (C->Mobility != EComponentMobility::Movable) { C->SetMobility(EComponentMobility::Movable); }
		const FVector L0 = T0.GetLocation();
		It->SetActorScale3D(T0.GetScale3D() * KS);
		It->SetActorLocation(FVector(L0.X * KR, L0.Y * KR, ZcCm + (L0.Z - ZcCm) * KS));
		if (!It->IsHidden())
		{
			const FBoxSphereBounds B = C->CalcBounds(C->GetComponentTransform());
			const double RM = FVector2D(B.Origin.X, B.Origin.Y).Size() / 100.0;
			const double Top = (B.Origin.Z + B.BoxExtent.Z) / 100.0;
			RMin = FMath::Min(RMin, RM); RMax = FMath::Max(RMax, RM);
			TopMin = FMath::Min(TopMin, Top); TopMax = FMath::Max(TopMax, Top);
			SpanMax = FMath::Max(SpanMax, 2.0 * FMath::Max(B.BoxExtent.X, B.BoxExtent.Y) / 100.0);
			ElevMax = FMath::Max(ElevMax, FMath::RadiansToDegrees(FMath::Atan2(Top - 5.0, FMath::Max(1.0, RM))));   // 試合の目の高さ（床 + 5 m）から見た頂の仰角（中心からの概算）
		}
		++N;
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-MESA] 近い台地（中距離の巨大な岩・🔴 β xgear.CCMesaFar %d）: %d 個 = 距離 × %.2f・大きさ × %.2f（軸 = 雲の高さ %.0f m）｜ 出している物の中心の距離 %.0f〜%.0f m・頂 z %.0f〜%.0f m・差し渡しの最大 %.0f m・目の高さからの頂の仰角の最大 %.1f°"),
	       GXGearCCMesaFar, N, KR, KS, LBC::MesaFarZc, RMin > 1e11 ? 0.0 : RMin, RMax, TopMin > 1e11 ? 0.0 : TopMin, TopMax < -1e11 ? 0.0 : TopMax, SpanMax, ElevMax);
}

void AXGearCCBoardView::ApplyCanyon()
{
	int32 N = 0, NOn = 0;
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		if (!It->Tags.Contains(FName(TEXT("CCK_CANYON")))) { continue; }
		const bool bShow = ShowKitActor(*It);
		It->SetActorHiddenInGame(!bShow);
		++N; NOn += bShow ? 1 : 0;
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-CANYON] 渓谷（遠景・当たり無し・影なし）xgear.CCCanyon %d: 出している %d / 在る %d%s"), GXGearCCCanyon, NOn, N,
	       N == 0 ? TEXT(" ｜ 🔴 在る 0 = 18 を建て直す") : TEXT(""));
}

void AXGearCCBoardView::ApplyPv()
{
	// 🔴 PV・予告編用だけ（Ric 2026-11-22〜23）: 渓谷の谷底を流れる水と、出口で雲へ落ちる滝。試合では置かない・材も読まない（盤面のアクタは参照しない = xgear.CCPv 1 のときだけ名前で読む）
	UWorld* W = GetWorld();
	if (!W || GetNetMode() == NM_DedicatedServer) { return; }
	const FString* BN = Brd().Params.Find(TEXT("name"));
	const FString* Pp = Brd().Params.Find(TEXT("pv_canyon"));
	auto MatPath = [&](const TCHAR* Sfx)
	{
		const FString N = FString::Printf(TEXT("M_CCK_%s_%s"), BN ? **BN : TEXT("-"), Sfx);
		return FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N);
	};
	static bool bPvEverOn = false;   // p234: このプロセスで一度でも置いたか（置いた後は GC まで材がメモリに残る）
	if (GXGearCCPv != 0) { bPvEverOn = true; }
	if (GXGearCCPv == 0 || !BN || !Pp)
	{
		int32 NKill = 0;
		for (TWeakObjectPtr<AActor>& A : PvActors) { if (AActor* Xa = A.Get()) { Xa->Destroy(); ++NKill; } }
		PvActors.Reset();
		PvMIDs.Reset();
		const bool bW = BN && FindObject<UMaterialInterface>(nullptr, *MatPath(TEXT("PV_WATER"))) != nullptr;
		const bool bF = BN && FindObject<UMaterialInterface>(nullptr, *MatPath(TEXT("PV_FALL"))) != nullptr;
		UE_LOG(LogTemp, Warning, TEXT("[CC-PV] 水と滝（PV 用だけ）xgear.CCPv %d = 置かない（消した %d・置いてある 0）｜ 材がメモリに在るか: 水 %s・滝 %s%s"), GXGearCCPv, NKill,
		       bW ? TEXT("在る") : TEXT("無い"), bF ? TEXT("在る") : TEXT("無い"), (!bPvEverOn && (bW || bF)) ? TEXT(" ｜ 🔴 一度も置いていないのに材が読まれている") : (bPvEverOn ? TEXT(" ｜ この起動で PV 用を使った（材は GC まで残る）") : TEXT(" ｜ ✅ 試合では読み込まれていない")));
		return;
	}
	if (PvActors.Num() > 0) { return; }
	TArray<FString> F;
	Pp->ParseIntoArray(F, TEXT(","), true);
	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UMaterialInterface* MW = LoadObject<UMaterialInterface>(nullptr, *MatPath(TEXT("PV_WATER")));
	UMaterialInterface* MF = LoadObject<UMaterialInterface>(nullptr, *MatPath(TEXT("PV_FALL")));
	if (F.Num() < 7 || !Plane || !MW || !MF)
	{
		UE_LOG(LogTemp, Error, TEXT("[CC-PV] 🔴 置けない: param pv_canyon の値 %d 個（7 が要る）・板 %s・水の材 %s・滝の材 %s（18 を建て直す）"), F.Num(),
		       Plane ? TEXT("在る") : TEXT("無い"), MW ? TEXT("在る") : TEXT("無い"), MF ? TEXT("在る") : TEXT("無い"));
		return;
	}
	const float Az = FCString::Atof(*F[0]), R0 = FCString::Atof(*F[1]), Len = FCString::Atof(*F[2]), Gap0 = FCString::Atof(*F[3]), Gap1 = FCString::Atof(*F[4]);
	const float WaterZ = FCString::Atof(*F[5]), CloudZ = FCString::Atof(*F[6]);
	const float Ca = FMath::Cos(FMath::DegreesToRadians(Az)), Sa = FMath::Sin(FMath::DegreesToRadians(Az));
	const FVector2D Dir(Ca, -Sa);   // 谷の奥へ向かう向き（UE = (x, −y)）
	auto Spawn = [&](const FVector& Loc, const FRotator& Rot, const FVector& Scale, UMaterialInterface* M) -> UStaticMeshComponent*
	{
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(Loc, Rot, SP);
		if (!A) { return nullptr; }
		UStaticMeshComponent* C = A->GetStaticMeshComponent();
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Plane);
		C->SetMaterial(0, M);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		A->SetActorEnableCollision(false);
		A->SetActorScale3D(Scale);
		A->Tags.Add(FName(TEXT("CCK_PV")));
		PvActors.Add(A);
		return C;
	};
	// 水: 谷の底の板（口の少し手前から奥まで・幅は壁の下へ入るまで）。流れ = 奥 → 口
	const float Mid = R0 + 0.5f * Len;
	if (UStaticMeshComponent* C = Spawn(FVector(Dir.X * Mid * 100.f, Dir.Y * Mid * 100.f, WaterZ * 100.f), FRotator(0.f, -Az, 0.f), FVector(Len + 8.f, FMath::Max(Gap0, Gap1) + 50.f, 1.f), MW))
	{
		UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(MW, this);
		MID->SetVectorParameterValue(TEXT("Flow"), FLinearColor(-Dir.X, -Dir.Y, XGearLookLB::P(TEXT("PvFlow"), 9.f), 1.f));
		MID->SetScalarParameterValue(TEXT("FlowGain"), XGearLookLB::P(TEXT("PvWaterGain"), 1.f));
		C->SetMaterial(0, MID);
		PvMIDs.Add(MID);
	}
	// 滝: 口の縦の板（水面 → 雲海の少し下）
	const float FallH = (WaterZ - CloudZ) + 10.f, FallW = Gap0 * 0.72f;
	Spawn(FVector(Dir.X * (R0 - 3.f) * 100.f, Dir.Y * (R0 - 3.f) * 100.f, (WaterZ - 0.5f * FallH) * 100.f), FRotator(90.f, -Az, 0.f), FVector(FallH, FallW, 1.f), MF);
	UE_LOG(LogTemp, Warning, TEXT("[CC-PV] 水と滝（PV 用だけ）xgear.CCPv %d = 置いた %d（水 = 長さ %.0f × 幅 %.0f m・z %.1f / 滝 = 幅 %.0f × 高さ %.0f m・口 = 中心から %.0f m・方位 %.0f°）"),
	       GXGearCCPv, PvActors.Num(), Len + 8.f, FMath::Max(Gap0, Gap1) + 50.f, WaterZ, FallW, FallH, R0, Az);
}

void AXGearCCBoardView::TickGlowMix()
{
	// p253（Ric 2026-11-23・docs/78 §5r = docs/83 §13.11）: 制圧中の色の揺れ。場所 0 = コア / 1・2 = サブ拠点。位相をここで積み、混ぜ具合（0 = 元の色・0.5 = 間の色・1 = 制圧している側の色）を材の表へ書く
	UWorld* W = GetWorld();
	if (!W) { return; }
	namespace LBC = XGearTuning::LB::CC;
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const bool bOn = GXGearCCWobbleV2 != 0 && BoardV2On(16) && GS && GS->MatchStartTime >= 0.f;
	static IConsoleVariable* CvNs[2] = { nullptr, nullptr };
	static IConsoleVariable* CvCs[2] = { nullptr, nullptr };
	if (!CvNs[0])
	{
		CvNs[0] = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCCoreNeutSec")); CvCs[0] = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCCoreCapSec"));
		CvNs[1] = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCSubNeutSec")); CvCs[1] = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCSubCapSec"));
	}
	const float TBase = FMath::Clamp(XGearLookLB::P(TEXT("GlowWobbleSec"), LBC::GlowWobbleSec), 0.33f, 30.f);
	const float TMin = FMath::Clamp(XGearLookLB::P(TEXT("GlowWobbleMinSec"), LBC::GlowWobbleMinSec), 0.33f, TBase);   // 🔴 下限 0.33 秒 = 1 秒に 3 回まで（光の点滅への配慮）
	const float TFast = FMath::Clamp(XGearLookLB::P(TEXT("GlowWobbleFastSec"), LBC::GlowWobbleFastSec), TMin, TBase);
	const float FastAt = FMath::Max(0.5f, XGearLookLB::P(TEXT("GlowWobbleFastAt"), LBC::GlowWobbleFastAt));
	const float Dt = W->GetDeltaSeconds();
	float Mix[3] = { 0.f, 0.f, 0.f };
	for (int32 s = 0; s < 3; ++s)
	{
		int32 OwnT = -1, CapT = -1;
		float Prog = 0.f;
		if (bOn)
		{
			if (s == 0) { OwnT = GS->CoreOwner; CapT = GS->CoreCapTeam; Prog = GS->CoreProgress; }
			else if (s == 1) { OwnT = GS->SubOwner0; CapT = GS->SubCapTeam0; Prog = GS->SubProgress0; }
			else { OwnT = GS->SubOwner1; CapT = GS->SubCapTeam1; Prog = GS->SubProgress1; }
		}
		if (CapT < 0 || CapT == OwnT)
		{
			GlowPhase[s] = 0.f; GlowTbCap[s] = -1; GlowTbFrom[s] = -1; GlowWrapT[s] = 0.f;
			continue;
		}
		// 取り返しか = 制圧が始まった時の持ち主を覚える（中立化の後は持ち主が −1 になる = その後も「取り返し」と分かる）
		if (GlowTbCap[s] != CapT)
		{
			GlowTbCap[s] = CapT; GlowTbFrom[s] = OwnT; GlowPhase[s] = 0.f; GlowWrapT[s] = 0.f;
			UE_LOG(LogTemp, Log, TEXT("[CC-GLOWMIX] t=%.2f 場所 %d 始まり: %s ｜ 持ち主 %d・制圧している側 %d ｜ 手元のチーム %d ｜ 網 %d"), GS->Elapsed(), s, OwnT >= 0 ? TEXT("取り返し") : TEXT("無制圧から"), OwnT, CapT, XGearCCCfg::LocalTeam(W), int32(GetNetMode()));
		}
		else if (OwnT >= 0) { GlowTbFrom[s] = OwnT; }
		const bool bTb = GlowTbFrom[s] >= 0;
		const int32 k = (s == 0) ? 0 : 1;
		const float NS = CvNs[k] ? CvNs[k]->GetFloat() : (k == 0 ? 4.f : 3.f), CS = CvCs[k] ? CvCs[k]->GetFloat() : (k == 0 ? 6.f : 5.f);
		const float Full = FMath::Max(bTb ? NS + CS : CS, 0.5f);
		const float Rem = FMath::Clamp((1.f - Prog) * Full, 0.f, Full);   // 残りの秒（1 機で進めたときの秒）
		const float R5 = FMath::Min(FastAt, 0.55f * Full);                // 「残り 5 秒」= 短い制圧（全体が 9 秒より短い）では全体の 55% の所
		float T;
		if (Rem >= R5) { const float U = FMath::Clamp((Full - Rem) / FMath::Max(Full - R5, 0.01f), 0.f, 1.f); T = TBase * FMath::Pow(TFast / TBase, U); }
		else { const float U = 1.f - Rem / FMath::Max(R5, 0.01f); T = TFast * FMath::Pow(TMin / TFast, U); }
		T = FMath::Max(T, TMin);
		const float Prev = GlowPhase[s];
		GlowPhase[s] += Dt / T;
		GlowWrapT[s] += Dt;
		if (FMath::FloorToInt(GlowPhase[s]) != FMath::FloorToInt(Prev))
		{
			UE_LOG(LogTemp, Log, TEXT("[CC-GLOWMIX] t=%.2f 場所 %d（0 コア・1 / 2 サブ拠点）%s: 1 往復 %.2f 秒（残り %.1f / %.1f 秒・今の周期 %.2f 秒）｜ 持ち主 %d・制圧している側 %d・元の持ち主 %d"),
			       GS->Elapsed(), s, bTb ? TEXT("取り返し") : TEXT("無制圧から"), GlowWrapT[s], Rem, Full, T, OwnT, CapT, GlowTbFrom[s]);
			GlowWrapT[s] = 0.f;
		}
		const float Base = 0.5f - 0.5f * FMath::Cos(6.2831853f * GlowPhase[s]);
		if (bTb)
		{
			// 取り返し: 元の色に居る時間を長く（波を尖らせる）・始めは紫まで・残りが減るほど取り返す側の色まで届く
			const float P = FMath::Clamp(1.f - Rem / Full, 0.f, 1.f);
			const float Sharp = FMath::Lerp(2.6f, 1.0f, P);
			const float Amp = FMath::Lerp(0.55f, 1.0f, FMath::SmoothStep(0.f, 0.85f, P));
			Mix[s] = Amp * FMath::Pow(Base, Sharp);
		}
		else { Mix[s] = Base; }
	}
	if (!FMath::IsNearlyEqual(Mix[0], GlowMixNow[0], 1e-4f) || !FMath::IsNearlyEqual(Mix[1], GlowMixNow[1], 1e-4f) || !FMath::IsNearlyEqual(Mix[2], GlowMixNow[2], 1e-4f))
	{
		if (!KitMpcW.IsValid()) { KitMpcW = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")); }
		if (UMaterialParameterCollection* KM = KitMpcW.Get())
		{
			UMaterialParameterCollectionInstance* KI = W->GetParameterCollectionInstance(KM);
			const bool bSet = KI && KI->SetVectorParameterValue(FName(TEXT("GlowMix")), FLinearColor(Mix[0], Mix[1], Mix[2], 0.f));
			static bool bWarned = false;
			if (!bSet && !bWarned) { bWarned = true; UE_LOG(LogTemp, Error, TEXT("[CC-GLOWMIX] 🔴 材の表に GlowMix が無い = 揺れが出ない（content 18 が古い = BETA-B7 より前）")); }
		}
		GlowMixNow[0] = Mix[0]; GlowMixNow[1] = Mix[1]; GlowMixNow[2] = Mix[2];
	}
}

int32 AXGearCCBoardView::RingStateEff() const
{
	// p253（決まり 4）: 結晶の外周の輪・床の線・コアの染める灯 = 今の持ち主の色だけ。見本の「争奪」（xgear.CCMarkState 3）= 自分の側が持っていて相手が取り返している形 = 輪は自分の側の色
	const int32 M = CoreMarkEff();
	if (GXGearCCWobbleV2 == 0) { return M; }
	return (M == 3) ? 1 : M;
}

void AXGearCCBoardView::TickBoardV2()
{
	if (!bFirstTickDone || !IsKitBoard() || GetNetMode() == NM_DedicatedServer) { return; }
	TickGlowMix();
	TickCoreRing();   // 🔴 tune6 段 2: 輪の強さと照り返しの色
	TickDark();       // 🔴 tune6 段 3: 稲光
	UWorld* W = GetWorld();
	if (!W) { return; }
	FString Live = TEXT("-");
	if (const AXGearCCGameState* GS = AXGearCCGameState::Get(W))
	{
		Live = FString::Printf(TEXT("%d|%d|%d|%d|%d|%d|%d|L%d|C%d|T%d%d%d"), GS->MatchStartTime >= 0.f ? 1 : 0, int32(GS->CoreOwner), GS->bCoreContested ? 1 : 0, int32(GS->SubOwner0), int32(GS->SubOwner1),
			(GS->SubCapTeam0 >= 0 && GS->SubCapTeam0 != GS->SubOwner0) ? int32(GS->SubCapTeam0) : -1, (GS->SubCapTeam1 >= 0 && GS->SubCapTeam1 != GS->SubOwner1) ? int32(GS->SubCapTeam1) : -1,
			XGearCCCfg::ColorTeam(W) + (XGearCCCfg::TeamColorAbs() ? 10 : 0), (GS->CoreCapTeam != GS->CoreOwner) ? int32(GS->CoreCapTeam) : -1, GlowTbFrom[0] + 1, GlowTbFrom[1] + 1, GlowTbFrom[2] + 1);   // p253: コアの制圧している側・取り返しの覚え
	}
	const bool bSwapAB = XGearCCCfg::BoardSwapAB();   // 🔴 docs/100 §7.1: 青のチーム = B の試合 = 焼いた A = 青・B = 赤の線と床を入れ替えて当てる
	const FString Key = FString::Printf(TEXT("%d|%d|%d|%.3f|%d|G%d|B%d|R%d|W%d|H%d|M%d|N%d"), BoardV2Eff() + (bSwapAB ? 1000000 : 0), GXGearCCCanyon, GXGearCCPv, GXGearCCGlowHold, GXGearCCSubWobble, LBGenNow, BlueCandIdx(), GXGearCCRidgeFar, GXGearCCWobbleV2,
	                                    GXGearCCRidgeHide, GXGearCCMesaFar, GXGearCCCoreRing * 100 + GXGearCCRingRed * 10 + GXGearCCRingSplit);   // 🔴 β（docs/80 13.20 ①④）+ tune6 段 2（電光の輪の口）: 遠景の山を隠す・近い台地を外へ
	const bool bKey = (Key != LastBoardV2Key), bLive = (Live != LastLiveKey);
	if (!bKey && !bLive) { return; }
	LastBoardV2Key = Key;
	LastLiveKey = Live;
	if (bKey)
	{
		namespace LBC = XGearTuning::LB::CC;
		bool bMpc = false;
		FLinearColor RbA(-1.f, -1.f, -1.f, -1.f), RbRoot(-1.f, -1.f, -1.f, -1.f), RbRidge(-1.f, -1.f, -1.f, -1.f);
		if (UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")))
		{
			if (UMaterialParameterCollectionInstance* KI = W->GetParameterCollectionInstance(KM))
			{
				const float LK = XGearLookLB::P(TEXT("CSeaLitK"), LBC::CSeaLitK), SK = XGearLookLB::P(TEXT("CSeaShadeK"), LBC::CSeaShadeK), RK = XGearLookLB::P(TEXT("RidgeK"), LBC::RidgeK);
				bMpc = KI->SetVectorParameterValue(FName(TEXT("CSeaA")), FLinearColor(XGearLookLB::P(TEXT("CSeaScale"), LBC::CSeaScale), XGearLookLB::P(TEXT("CSeaRelief"), LBC::CSeaRelief),
				                                                                  XGearLookLB::P(TEXT("CSeaDrift"), LBC::CSeaDrift), XGearLookLB::P(TEXT("CSeaDetail"), LBC::CSeaDetail)));
				KI->SetVectorParameterValue(FName(TEXT("CSeaLit")), FLinearColor(XGearLookLB::P(TEXT("CSeaLitR"), LBC::CSeaLitR) * LK, XGearLookLB::P(TEXT("CSeaLitG"), LBC::CSeaLitG) * LK, XGearLookLB::P(TEXT("CSeaLitB"), LBC::CSeaLitB) * LK, 1.f));
				KI->SetVectorParameterValue(FName(TEXT("CSeaShade")), FLinearColor(XGearLookLB::P(TEXT("CSeaShadeR"), LBC::CSeaShadeR) * SK, XGearLookLB::P(TEXT("CSeaShadeG"), LBC::CSeaShadeG) * SK, XGearLookLB::P(TEXT("CSeaShadeB"), LBC::CSeaShadeB) * SK, 1.f));
				// 🔴 夜（docs/80 §13.21）: 雲海の夕暮れの色（基）を覚え、夜を掛け直す
				KI->GetVectorParameterValue(FName(TEXT("CSeaLit")), NBCSeaLit);
				KI->GetVectorParameterValue(FName(TEXT("CSeaShade")), NBCSeaShade);
				KI->GetVectorParameterValue(FName(TEXT("CSeaA")), NBCSeaA);   // 🔴 空の流れ: 雲海のうねりの基（朝だけ違う）
				bNBCSea = true;
				bNightDirty = true;
				KI->SetVectorParameterValue(FName(TEXT("CSeaRoot")), FLinearColor(XGearLookLB::P(TEXT("CSeaRootZ"), LBC::CSeaRootZ), XGearLookLB::P(TEXT("CSeaRootH"), LBC::CSeaRootH), XGearLookLB::P(TEXT("CSeaRootN"), LBC::CSeaRootN),
				                                                                   BoardV2On(4) ? XGearLookLB::P(TEXT("CSeaRootK"), LBC::CSeaRootK) : 0.f));
				KI->SetVectorParameterValue(FName(TEXT("RidgeCol")), FLinearColor(XGearLookLB::P(TEXT("RidgeR"), LBC::RidgeR) * RK, XGearLookLB::P(TEXT("RidgeG"), LBC::RidgeG) * RK, XGearLookLB::P(TEXT("RidgeB"), LBC::RidgeB) * RK,
				                                                                   FMath::Max(1.f, XGearLookLB::P(TEXT("RidgeFarFade"), LBC::RidgeFarFade))));   // p248c: a = 遠い山の根元の溶ける高さ m（_SILT だけが読む）
				{
					// p248: 山の類ごとの明るさの倍率（遠くへ下げたとき = 霧で淡くなる分、遠い輪を暗く寄せる）
					const bool bFar = GXGearCCRidgeFar != 0 && BoardV2On(2);
					KI->SetVectorParameterValue(FName(TEXT("RidgeGain")), FLinearColor(bFar ? XGearLookLB::P(TEXT("RidgeFarG1"), LBC::RidgeFarG1) : 1.f, bFar ? XGearLookLB::P(TEXT("RidgeFarG2"), LBC::RidgeFarG2) : LBC::RidgeNearG2,
					                                                                    bFar ? XGearLookLB::P(TEXT("RidgeFarG3"), LBC::RidgeFarG3) : LBC::RidgeNearG3,
					                                                                    bFar ? FMath::Clamp(XGearLookLB::P(TEXT("RidgeFarOp"), LBC::RidgeFarOp), 0.f, 1.f) : 1.f));
				}
				KI->GetVectorParameterValue(FName(TEXT("CSeaA")), RbA);
				KI->GetVectorParameterValue(FName(TEXT("CSeaRoot")), RbRoot);
				KI->GetVectorParameterValue(FName(TEXT("RidgeCol")), RbRidge);
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOARDV2] xgear.CCBoardV2 %d（実効 %d = 雲海 %s・山の影絵 %s・根元を雲へ %s・結晶の内側の光 %s・試合の状態 %s）｜ MPC から読み戻し: 雲海 尺 %.2f・陰影 %.1f・流れ %.1f m/s ｜ 根元 z %.0f m・高さ %.0f m・むら %.0f m・量 %.2f ｜ 山の色 %.3f, %.3f, %.3f%s"),
		       GXGearCCBoardV2, BoardV2Eff(), BoardV2On(1) ? TEXT("入") : TEXT("切"), BoardV2On(2) ? TEXT("入") : TEXT("切"), BoardV2On(4) ? TEXT("入") : TEXT("切"), BoardV2On(8) ? TEXT("入") : TEXT("切"), BoardV2On(16) ? TEXT("入") : TEXT("切"),
		       RbA.R, RbA.G, RbA.B, RbRoot.R, RbRoot.G, RbRoot.B, RbRoot.A, RbRidge.R, RbRidge.G, RbRidge.B, bMpc ? TEXT("") : TEXT(" ｜ 🔴 MPC に CSeaA が無い（18 を建て直す）"));
		ApplyCanyon();
		ApplyPv();
		ApplyRidgeFar();
		ApplyMesaFar();      // 🔴 β（docs/80 13.20 ④）
	}
	const double LiveT0 = FPlatformTime::Seconds();
	bLiveOnlyPass = !bKey && GXGearCCLiveFull == 0;   // p244: 見えの口が変わった回は丸ごと・試合の状態だけの回は状態を読む類だけ
	NLivePass = 0;
	ApplyKitMaterials();
	const bool bWasLiveOnly = bLiveOnlyPass;
	bLiveOnlyPass = false;
	const float LiveMs = float((FPlatformTime::Seconds() - LiveT0) * 1000.0);
	UE_LOG(LogTemp, Warning, TEXT("[CC-BOARDV2] 材の配り（p244）: %s・%.2f ms・回した部品 %d（xgear.CCLiveFull %d）"), bWasLiveOnly ? TEXT("状態を読む類だけ") : TEXT("丸ごと"), LiveMs, bWasLiveOnly ? NLivePass : -1, GXGearCCLiveFull);
	// コアの染める灯（前から在る灯・足さない）の色を同じ状態から
	{
		static const FLinearColor StateCol[4] = { FLinearColor(0.88f, 0.90f, 0.94f), FLinearColor(0.10f, 0.35f, 1.0f), FLinearColor(1.0f, 0.10f, 0.25f), FLinearColor(0.75f, 0.45f, 0.95f) };
		const int32 M = RingStateEff();   // p253: 持ち主の色だけ
		for (TActorIterator<APointLight> It(W); It; ++It)
		{
			if (!It->Tags.Contains(FName(TEXT("CCK_LB_CORELIGHT")))) { continue; }
			if (ULightComponent* LC = It->GetLightComponent()) { if (CoreRingOn()) { RingLightLast = FLinearColor(-1.f, -1.f, -1.f); } else { LC->SetLightColor(StateCol[FMath::Clamp(M, 0, 3)], /*bSRGB=*/true); } }   // tune6 段 2: 輪が入 = TickCoreRing が輪の色を配る
		}
	}
	const FCCGlow CG = CoreGlow();
	UE_LOG(LogTemp, Warning, TEXT("[CC-BOARDV2] 制圧の見え: コア %d（0 中立・1 自分の側・2 相手・3 争奪）%s ｜ 試合の鍵 %s ｜ 内側の光の色 A %.2f, %.2f, %.2f・B %.2f, %.2f, %.2f ｜ 確認部屋の見本 xgear.CCMarkState %d・xgear.CCIsleState %d ｜ 揺れを止める %.2f"),
	       CG.State, CG.bWobble ? TEXT("（揺れる）") : TEXT(""), *Live, CG.A.R, CG.A.G, CG.A.B, CG.B.R, CG.B.G, CG.B.B, GXGearCCMarkState, GXGearCCIsleState, GXGearCCGlowHold);
	if (CoreRingOn())
	{
		FLinearColor Ra, Rm, Rb;
		float RSite = -1.f;
		bool bRWob = false;
		RingCols(1, Ra, Rm, Rb, RSite, bRWob);
		const FCCGlow RG = CoreGlowRaw();
		UE_LOG(LogTemp, Warning, TEXT("[CC-RING] 輪の色（結晶は既定の色のまま）: 元の色のチーム %d・取っている側 %d（−1 = 誰も取っていない）%s ｜ A %.2f, %.2f, %.2f → 間 %.2f, %.2f, %.2f → B %.2f, %.2f, %.2f ｜ 混ぜ具合の場所 %.0f ｜ 青で描くチーム %d"),
		       RG.TeamA, RG.TeamB, bRWob ? TEXT("（揺れる）") : TEXT(""), Ra.R, Ra.G, Ra.B, Rm.R, Rm.G, Rm.B, Rb.R, Rb.G, Rb.B, RSite, XGearCCCfg::ColorTeam(W));
	}
}

void AXGearCCBoardView::ApplyCloudFog()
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

void AXGearCCBoardView::ApplyKitMaterials()
{
	// C-2N-B: 新盤面の類ごとの材の差し替え（元の材は最初に覚える）
	//   ① xgear.CCKitMark <類>  = その類を印の材（光を受けないマゼンタ）へ = 画面に写る画素を数える（同じランの A/B）
	//   ② xgear.CCMarkState N  = 制圧の光（高い印 MARK・MARK2 と床の線 ZONE）を状態の色の材へ（0 中立 = 建てたまま / 1 青 / 2 赤 / 3 争奪 = MARK 青・MARK2 赤）
	//      🔴 確認部屋の見本（C-2 の色見本と同じ扱い）= 制圧の規則は入っていない（C-3）。手当て (A)（台帳 C-141）を Ric が外環から見て判断するため
	//   ③ xgear.CCKitSDF 0/1   = 新盤面の形を距離場の照明（Lumen・距離場の陰）から外す / 入れる（-1 = 建てたまま）
	UMaterialInterface* Mark = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/M_CCK_MARK.M_CCK_MARK"));
	const FString* BoardName = Brd().Params.Find(TEXT("name"));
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
	const int32 MarkEff = RingStateEff();   // p253: 輪・床の線 = 持ち主の色だけ ｜ 🔴 p227: 確認部屋の cvar（xgear.CCMarkState > 0）か、試合の状態（xgear.CCBoardV2 のビット 16）。1 = 自分の側（青）/ 2 = 相手（赤）/ 3 = 争奪
	int32 NRidgeSil = 0, NGlowCore = 0, NGlowTree = 0;
	int32 NTreeBlue = 0, NTreeRed = 0, NTreeNeutral = 0, NTreeNoState = 0;   // 🔴 C-4H 段 7（D-5）: 樹の体の State
	int32 NCore = 0;                    // C-2N-C: コアの動的な材を配った数
	int32 NNeon = 0, NNeonShown = 0, NRingOld = 0, NRingOldShown = 0;   // tune6 段 2: 電光の輪の殻 / 前の輪（RINGA・MARK・MARK2）
	const bool bRingOn = CoreRingOn();
	int32 NLA = 0, NLAMiss = 0;         // L-A: 類の材の写しへ差し替えた数 / 写しが無い数
	const bool bLAFloor = IsKitBoard() && XGearLookLA::On(XGearLookLA::Floor);
	const bool bLAMat = IsKitBoard() && XGearLookLA::On(XGearLookLA::Mat);
	const bool bLBFloor = IsKitBoard() && XGearLookLB::On(XGearLookLB::Floor);
	const bool bLBShadowM = IsKitBoard() && XGearLookLB::On(XGearLookLB::Shadow);
	int32 NLBFloor = 0;
	static const TCHAR* LAFloorCls[] = { TEXT("ROAD"), TEXT("PLAZA"), TEXT("ARENA") };
	static const TCHAR* LAMetalCls[] = { TEXT("WALL"), TEXT("COVER"), TEXT("TRIM"), TEXT("BRIDGE"), TEXT("PIER"), TEXT("CRADLE") };
	static const TCHAR* LBStoneCls[] = { TEXT("PIER"), TEXT("CLIFF"), TEXT("CRADLE"), TEXT("CRYS_PED") };   // 🔴 Ric 2026-11-13: 山と台地（RIDGE1〜3）は手続き生成のまま = 岩の層を掛けない / 🔴 β: 結晶の台の箱（前の CLIFF と同じ見え）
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
		// 🔴 docs/100 §7.1: チームの色を焼いた類（線 GLOW_A / B・床 BASE_A / B = A が青・B が赤）。青のチーム = B の試合は、相手の類の材を当てる（形と置き場はそのまま・色だけ入れ替わる）
		const bool bTeamCls = Cls == TEXT("GLOW_A") || Cls == TEXT("GLOW_B") || Cls == TEXT("BASE_A") || Cls == TEXT("BASE_B");
		const FString ClsT = (bTeamCls && XGearCCCfg::BoardSwapAB()) ? (Cls.LeftChop(1) + (Cls.EndsWith(TEXT("A")) ? TEXT("B") : TEXT("A"))) : Cls;
		UStaticMeshComponent* C = It->GetStaticMeshComponent();
		if (!C) { continue; }
		if (bLiveOnlyPass)
		{
			// p244: 試合の状態だけが変わった = 状態を読む類だけ回す（丸ごと配り直すとクライアントが一瞬止まり、入力がまとまって届いた）
			const bool bStateCls = Cls == TEXT("MARK") || Cls == TEXT("MARK2") || Cls == TEXT("ZONE") || Cls == TEXT("CORE") || Cls == TEXT("CORE2")
			                       || Cls.StartsWith(TEXT("ISL_")) || Cls.StartsWith(TEXT("SUBTREE_")) || Cls.StartsWith(TEXT("NEON_")) || Cls == TEXT("RINGA");   // tune6 段 2: 電光の輪
			if (!bStateCls) { continue; }
			++NLivePass;
		}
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
		else if (MarkEff > 0 && (Cls == TEXT("MARK") || Cls == TEXT("MARK2") || Cls == TEXT("ZONE")))
		{
			const bool bZone = (Cls == TEXT("ZONE"));
			const TCHAR* St = (MarkEff == 1) ? TEXT("BLUE") : (MarkEff == 2) ? TEXT("RED")
			                : (Cls == TEXT("MARK2")) ? TEXT("RED") : TEXT("BLUE");   // 3 = 争奪: MARK 青・MARK2 赤（床の線は青 = 片側の見本）
			Use = StateMat(St, bZone ? TEXT("ZONE") : TEXT("MARK"));
			if (Use) { ++NState; } else { ++NStateMiss; }
		}
		else if (Cls.StartsWith(TEXT("ISL_")) && (Cls.Contains(TEXT("_MARK")) || Cls.Contains(TEXT("_ZONE"))) && SubGlow(C->Bounds.Origin).State > 0)
		{
			// 🔴 C-4H 段 7: 中州の状態の色の見本（制圧の規則は C-3）。3 = 各中州をその側の色: 設計の y < 0（UE の Y > 0）= A = 青 = SW
			const bool bZone = Cls.Contains(TEXT("_ZONE"));
			const bool bBlue = (SubGlow(C->Bounds.Origin).State == 1);   // 🔴 p227: 確認部屋の cvar か、試合の持ち主（自分の側 = 青）。🔴 部品の見えの範囲（GetComponentsBoundingBox の既定は当たりのある部品だけ = 当たり無しの印は空の箱）
			Use = StateMat(bBlue ? TEXT("BLUE") : TEXT("RED"), bZone ? TEXT("ZONE") : TEXT("MARK"));
			if (!Use) { ++NIsleMiss; } else if (bBlue) { ++NIsleBlue; } else { ++NIsleRed; }
		}
		else if (BoardName && Cls == TEXT("CLOUD") && IsKitBoard() && XGearLookLB::On(XGearLookLB::Atmos))
		{
			// 🔴 敵対役 1 位: 外の雲海が灯火のある面 = 縁の岩の影を受けて「平らな地面」に読めた → 無灯火の写し（18 の M_CCK_<盤面>_CLOUD_LB）
			const FString N = BoardV2On(1) ? FString::Printf(TEXT("M_CCK_%s_CLOUD_SEA"), **BoardName) : FString::Printf(TEXT("M_CCK_%s_CLOUD_LB"), **BoardName);   // 🔴 p227: ビット 1 = 雲海の式
			Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (!Use) { ++NLAMiss; }
		}
		else if (BoardName && IsKitBoard() && BoardV2On(2) && !bAssetActor && !bPxActor && (Cls == TEXT("RIDGE1") || Cls == TEXT("RIDGE2") || Cls == TEXT("RIDGE3") || Cls == TEXT("RIDGE1F")))
		{
			// 🔴 p227（Ric 2026-11-22〜23）: 遠景の山 = 暗い影絵（18 の M_CCK_<盤面>_<類>_SIL = 無灯火の 1 色 = 面の境目が出ない・根元は雲へ）。切れば前の材
			// p248b: 遠くへ下げた類（RIDGE1F・RIDGE2・RIDGE3）= 霧を掛けない半透明の写し _SILT（不透明の面は霧で淡くなる = 「暗さを保つ」に届かなかった）。前の置き方は _SIL のまま
			const bool bSilT = GXGearCCRidgeFar != 0 && Cls != TEXT("RIDGE1");
			const FString N = FString::Printf(TEXT("M_CCK_%s_%s_%s"), **BoardName, *Cls, bSilT ? TEXT("SILT") : TEXT("SIL"));
			Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (Use) { ++NRidgeSil; } else { ++NLAMiss; }
		}
		else if (BoardName && bLBStone && !bAssetActor && InList(Cls, LBStoneCls, 4))
		{
			// 🔴 L-B 段 2（ビット 1024）: 無地の橋脚 = 石積み / 無地の台地・崖 = 岩の層（18 が作った写し M_CCK_<盤面>_<類>_LBS）。切れば前の材
			const FString N = FString::Printf(TEXT("M_CCK_%s_%s_LBS"), **BoardName, *Cls);
			Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (Use) { ++NLBStone; } else { ++NLAMiss; }
		}
		else if (BoardName && bLBFloor && !bAssetActor && (InList(Cls, LAFloorCls, 3) || Cls == TEXT("BASE_A") || Cls == TEXT("BASE_B")))
		{
			// 🔴 L-B ビット 16: 床 v2（磨いた石畳 + 水たまり）= 18 が作った写し M_CCK_<盤面>_<類>_LB。切れば L-A の床（下の枝）
			const FString N = FString::Printf(TEXT("M_CCK_%s_%s_LB"), **BoardName, *ClsT);   // docs/100 §7.1: 床 BASE_A / B は入れ替えた類の材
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
		else if (Cls.StartsWith(TEXT("NEON_")))
		{
			// 🔴 tune6 段 2: 電光の輪の殻 = 色（3 点）・混ぜ具合の場所・形の値を動的な材へ。強さ（NeonGain）は TickCoreRing が空の明るさで配る
			// 材 = 単独で作り直せる材（27_build_cc_dark.py）。無ければ 18 が焼いた材（輪の寸法を定数で持つ）のまま
			UMaterialInterface* Baked = Orig.Num() > 0 ? Orig[0].Get() : nullptr;
			UMaterialInterface* Shared = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/CC/Sky/M_CC_NeonRing.M_CC_NeonRing"));
			static bool bNeonSharedSaid = false;
			if (!Shared && !bNeonSharedSaid) { bNeonSharedSaid = true; UE_LOG(LogTemp, Error, TEXT("[CC-RING] 🔴 電光の輪の材 /Game/XGear/CC/Sky/M_CC_NeonRing が無い = 18 が焼いた材のまま（作る = bash tools/look/beta/tune6/scripts/dark_assets.sh）")); }
			if (UMaterialInterface* Base = Shared ? Shared : Baked)
			{
				TObjectPtr<UMaterialInstanceDynamic>& MID = NeonMIDs.FindOrAdd(Cls);
				if (!MID || MID->Parent != Base) { MID = UMaterialInstanceDynamic::Create(Base, this); RingGainLast = -1.f; }
				FLinearColor Ra, Rm, Rb;
				float RSite = -1.f;
				bool bRWob = false;
				RingCols(Cls.EndsWith(TEXT("_A")) ? 0 : 1, Ra, Rm, Rb, RSite, bRWob);
				MID->SetVectorParameterValue(TEXT("NeonA"), Ra);
				MID->SetVectorParameterValue(TEXT("NeonMid"), Rm);
				MID->SetVectorParameterValue(TEXT("NeonB"), Rb);
				MID->SetScalarParameterValue(TEXT("NeonSite"), RSite);
				MID->SetScalarParameterValue(TEXT("NeonHold"), bRWob ? GXGearCCGlowHold : -1.f);
				MID->SetScalarParameterValue(TEXT("NeonWobF"), (bRWob && RSite < -0.5f) ? 1.f / FMath::Clamp(XGearLookLB::P(TEXT("GlowWobbleSec"), XGearTuning::LB::CC::GlowWobbleSec), 0.33f, 30.f) : 0.f);   // 🔴 下限 0.33 秒 = 1 秒に 3 回まで
				MID->SetVectorParameterValue(TEXT("NeonShape"), FLinearColor(XGearLookLB::P(TEXT("NeonCoreK"), 10.f), XGearLookLB::P(TEXT("NeonHaloK"), 3.2f), XGearLookLB::P(TEXT("NeonTailK"), 0.9f), 1.f));
				MID->SetScalarParameterValue(TEXT("NeonHaloW"), XGearLookLB::P(TEXT("NeonHaloW"), 0.30f));
				MID->SetScalarParameterValue(TEXT("NeonSheathK"), XGearLookLB::P(TEXT("NeonSheathK"), 12.f));     // 芯のすぐ外の濃い色の鞘（焼いた材には無い欄 = 効かないだけ）
				MID->SetScalarParameterValue(TEXT("NeonSheathW"), XGearLookLB::P(TEXT("NeonSheathW"), 3.2f));
				{
					// 輪の寸法 = 部品の見えの範囲から（殻 = 輪の軸のまわりの管: 縦の半分 = 殻の半径・横の半分 = 輪の半径 + 殻の半径）。芯の半径 = 焼いた材の既定（設計の値）× 倍率
					const FBoxSphereBounds Bd = C->Bounds;
					const float ShellCm = float(Bd.BoxExtent.Z), RingCm = float(Bd.BoxExtent.X) - ShellCm;
					FLinearColor Dim(ShellCm * 0.01f, ShellCm * 0.01f * 0.085f, 2.2f, 1.f);
					FLinearColor BakedDim;
					if (Baked && Baked->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT("NeonDim")), BakedDim)) { Dim.G = BakedDim.G; Dim.B = BakedDim.B; if (!Shared) { Dim.R = BakedDim.R; } }
					MID->SetVectorParameterValue(TEXT("NeonDim"), FLinearColor(Dim.R, Dim.G * XGearLookLB::P(TEXT("NeonCoreW"), 1.0f), XGearLookLB::P(TEXT("NeonTailP"), Dim.B), 1.f));
					MID->SetVectorParameterValue(TEXT("NeonRC"), FLinearColor(float(Bd.Origin.X), float(Bd.Origin.Y), float(Bd.Origin.Z), 1.f));
					MID->SetScalarParameterValue(TEXT("NeonR"), RingCm);
					if (!bLiveOnlyPass) { UE_LOG(LogTemp, Warning, TEXT("[CC-RING] 殻 %s: 材 %s ｜ 輪の中心 (%.1f, %.1f, %.1f) m・半径 %.1f m・殻 %.2f m・芯 %.3f m（部品の見えの範囲から）"), *Cls, *Base->GetName(), Bd.Origin.X * 0.01, Bd.Origin.Y * 0.01, Bd.Origin.Z * 0.01, RingCm * 0.01f, Dim.R, Dim.G * XGearLookLB::P(TEXT("NeonCoreW"), 1.0f)); }
				}
				Use = MID;
				++NNeon;
			}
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
				MID->SetScalarParameterValue(TEXT("State"), static_cast<float>(bRingOn ? 0 : GXGearCCMarkState));   // tune6 段 2: 輪が入 = 結晶は既定の色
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
				MID->SetScalarParameterValue(TEXT("State"), static_cast<float>(bRingOn ? 0 : GXGearCCMarkState));   // tune6 段 2: 輪が入 = 結晶は既定の色
				MID->SetScalarParameterValue(TEXT("PulseHold"), GXGearCCCorePulse);
				SetGlowParams(MID, CoreGlow(), bRingOn ? 0 : MarkEff, false, FVector::ZeroVector, 0.f);   // 🔴 p227: 内側の光（ビット 8）か、前の作り（State）
				++NGlowCore;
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
				const FCCGlow TG = SubGlow(C->Bounds.Origin);   // 🔴 p227: 確認部屋の cvar か、試合の持ち主
				const int32 St = (GXGearCCIsleBody != 0 && TG.State >= 1 && TG.State <= 2) ? TG.State : 0;
				TObjectPtr<UMaterialInstanceDynamic>& MID = SubTreeMIDs.FindOrAdd(Cls);
				if (!MID || MID->Parent != Base) { MID = UMaterialInstanceDynamic::Create(Base, this); }
				MID->SetScalarParameterValue(TEXT("State"), static_cast<float>(St));
				MID->SetScalarParameterValue(TEXT("PulseHold"), GXGearCCCorePulse);
				{
					// 🔴 p227: 樹の心臓（扇の出る所 = 高さの 3 割弱）から光が届く。位置と半径は部品の見えの範囲から（段が変わっても付いて来る）
					const FVector Ho(C->Bounds.Origin.X, C->Bounds.Origin.Y, C->Bounds.Origin.Z - 0.45 * C->Bounds.BoxExtent.Z);
					SetGlowParams(MID, (GXGearCCIsleBody != 0) ? TG : FCCGlow(), St, true, Ho, float(C->Bounds.BoxExtent.Z) * 0.01f);
					++NGlowTree;
				}
				float BaseDef = -1.f;
				if (!Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("State")), BaseDef)) { ++NTreeNoState; }
				else if (St == 1) { ++NTreeBlue; } else if (St == 2) { ++NTreeRed; } else { ++NTreeNeutral; }
				Use = MID;
			}
		}
		if (!Use && bTeamCls && ClsT != Cls && BoardName)
		{
			// docs/100 §7.1: 入れ替えた類の元の材（M_CCK_<盤面>_<類>）。無ければ元の材のまま（🔴 を 1 回）
			const FString Ns = FString::Printf(TEXT("M_CCK_%s_%s"), **BoardName, *ClsT);
			Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *Ns, *Ns));
			static bool bSwapMissSaid = false;
			if (!Use && !bSwapMissSaid) { bSwapMissSaid = true; UE_LOG(LogTemp, Error, TEXT("[CC-LOOK] 🔴 チームの色の入れ替えの材が無い: %s → この類は焼いた色のまま"), *Ns); }
		}
		if (!Use) { ++NOrig; }
		for (int32 i = 0; i < Orig.Num(); ++i) { C->SetMaterial(i, Use ? Use : Orig[i].Get()); }
		if (Cls.StartsWith(TEXT("NEON_")) || Cls == TEXT("RINGA") || Cls == TEXT("MARK") || Cls == TEXT("MARK2"))
		{
			// 🔴 tune6 段 2: 電光の輪 ↔ 前の輪の出し分け（規則 = ShowKitActor の 1 か所）
			const bool bShowR = ShowKitActor(*It);
			It->SetActorHiddenInGame(!bShowR);
			if (Cls.StartsWith(TEXT("NEON_"))) { NNeonShown += bShowR ? 1 : 0; } else { ++NRingOld; NRingOldShown += bShowR ? 1 : 0; }
		}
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
	if (bLiveOnlyPass) { return; }   // p244: まとめの行は丸ごと配った回だけ（状態だけの回の数は、制圧の見えの行に出す）
	UE_LOG(LogTemp, Warning, TEXT("[CC-RING] コアを囲む電光の輪 xgear.CCCoreRing %d = %s（赤の候補 xgear.CCRingRed %d・出し方 xgear.CCRingSplit %d）｜ 殻の材を配った %d 類・出している %d ｜ 前の輪（RINGA・MARK・MARK2）在る %d・出している %d ｜ コアの結晶の体と内側の光 = %s"),
	       GXGearCCCoreRing, bRingOn ? TEXT("入") : TEXT("切"), GXGearCCRingRed, GXGearCCRingSplit, NNeon, NNeonShown, NRingOld, NRingOldShown, bRingOn ? TEXT("既定の色のまま（揺れない）") : TEXT("前の作り（状態の色・揺れる）"));
	UE_LOG(LogTemp, Warning, TEXT("[CC-COREHEART] コアの結晶 v2 の芯の光（状態の色）: %s ｜ 輪の真ん中の半径 %.1fm（0 = 軸の柱 = 前の作り）・光の届く半径 %.1fm・強さ ×%.2f ｜ xgear.LBParam GemHeartMid= / GemHeartR= / GemHeartK="),
	       bGemHasHeart ? TEXT("材に在る ✅") : TEXT("材に無い（軸の柱のまま）"), GemHeartMid, GemHeartR, GemHeartK);
	UE_LOG(LogTemp, Warning, TEXT("[CC-KITMARK] xgear.CCKitMark '%s' ｜ 印 %d 類 ｜ xgear.CCMarkState %d（0 中立 / 1 青 / 2 赤 / 3 争奪）= 状態の材 %d 類%s ｜ 元の材 %d 類 ｜ 距離場の照明 入れる %d 類 / 外す %d 類（xgear.CCKitSDF %d）｜ 印の材 %s"),
	       *GXGearCCKitMark, NMarked, GXGearCCMarkState, NState, NStateMiss > 0 ? *FString::Printf(TEXT("・🔴 材が無い %d 類（18 を建て直す）"), NStateMiss) : TEXT(""),
	       NOrig, NSdfOn, NSdfOff, GXGearCCKitSDF, Mark ? TEXT("あり") : TEXT("🔴 無い（18 を建て直す）"));
	UE_LOG(LogTemp, Warning, TEXT("[CC-BOARDV2] 材を配った: 山の影絵 %d 類・コアの結晶の内側の光 %d 類・樹の内側の光 %d 類（xgear.CCBoardV2 実効 %d・コアの実効の状態 %d）"), NRidgeSil, NGlowCore, NGlowTree, BoardV2Eff(), MarkEff);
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

void AXGearCCBoardView::ApplyKitLook()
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
	// 🔴 朝の 1 組（Ric 2026-11-27・docs/80 §13.22・docs/83 §13.17）: xgear.CCMorning 1 の間だけ。順 = 明示の xgear.CCKit* > 朝 > L-B / L-A の既定（夕暮れ）。
	//    切れば（既定）下の式は前と同じ値を返す。値 = XGearCCMorning.h の V（撮影の台本から切り離した定数）
	const bool bMorning = bLAKit && XGearCCMorning::On();
	namespace MR = XGearCCMorning::V;
	if (SunC)
	{
		// 🔴 L-B ビット 1（Ric 2026-11-12・docs/80 §13.9）: 太陽 40 lx（絶対値）。太陽の色・仰角・方位は変えない（L-A のまま）
		const float WantLux = GXGearCCKitSun >= 0.f ? GXGearCCKitSun
		                    : bMorning ? MR::SunLux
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
		const FRotator WantRot = bMorning ? XGearCCMorning::SunRotUE(MR::SunAzDeg, MR::SunElDeg)
		                       : bLASky ? FRotator(-LASunEl, BuiltSunRot.Yaw, BuiltSunRot.Roll) : BuiltSunRot;
		if (!SunC->GetComponentRotation().Equals(WantRot, 0.01f))
		{
			if (SunC->Mobility != EComponentMobility::Movable) { SunC->SetMobility(EComponentMobility::Movable); }
			SunC->SetWorldRotation(WantRot);
		}
		FLinearColor WantC = bMorning ? FLinearColor(MR::SunR, MR::SunG, MR::SunB)
		                   : bLASky ? FLinearColor(XGearTuning::LA::CC::SunColorR, XGearTuning::LA::CC::SunColorG, XGearTuning::LA::CC::SunColorB) : BuiltSunColor;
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
		                  : bMorning ? MR::SkyLight
		                  : bLBLight ? XGearLookLB::P(TEXT("SkyLight"), XGearTuning::LB::CC::SkyLight)
		                  : BuiltSkyInt * (bLASky ? XGearLookLA::P(TEXT("SkyMul"), XGearTuning::LA::CC::SkyLightMul) : 1.f);
		if (!FMath::IsNearlyEqual(SkyC->Intensity, WantS, 1e-3f)) { SkyC->SetIntensity(WantS); }
	}
	if (FogC)
	{
		const float WantF = GXGearCCKitFog >= 0.f ? BuiltFogDensity * GXGearCCKitFog
		                  : bMorning ? BuiltFogDensity * MR::FogDensityK
		                  : BuiltFogDensity * (bLAFar ? XGearLookLA::P(TEXT("FogMul"), XGearTuning::LA::CC::FogDensityMul) : 1.f);
		if (!FMath::IsNearlyEqual(FogC->FogDensity, WantF, 1e-7f)) { FogC->SetFogDensity(WantF); }
		// L-A 遠景と霧: 菫の靄（遠いほど明るい）+ 太陽の側（西）の暖かい散乱
		const FLinearColor WantIn = bMorning ? FLinearColor(MR::FogR, MR::FogG, MR::FogB)
		                          : bLAFar ? FLinearColor(XGearTuning::LA::CC::FogColorR, XGearTuning::LA::CC::FogColorG, XGearTuning::LA::CC::FogColorB) : BuiltFogInscat;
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
			const FLinearColor WantLum = (bMorning && GXGearCCKitSkyLum < 0.f) ? FLinearColor(MR::SkyLumR, MR::SkyLumG, MR::SkyLumB, 1.f)   // 朝 = 絶対値（明示の xgear.CCKitSkyLum が勝つ）
			                           : bLASky ? FLinearColor(WantL * LumK * XGearTuning::LA::CC::SkyTintR, WantL * LumK * XGearTuning::LA::CC::SkyTintG, WantL * LumK * XGearTuning::LA::CC::SkyTintB, 1.f)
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
		const int32 AtmBits = (GXGearCCKitAtmos < 0 && bMorning) ? MR::AtmosBits : GXGearCCKitAtmos;   // 朝 = 空の雲を出す（明示の口が勝つ）
		const bool bOn = (AtmBits < 0) ? !KitBuiltHidden[*It] : (((AtmBits >> (bAtm ? 0 : 1)) & 1) != 0);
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
					if (bMorning) { GD = XGearCCMorning::GemSunDirBoard(); }   // 朝 = 明示の向き（撮影の版と同じ = XGearCCMorning.h の GemSunAzDeg・GemSunElDeg）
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
		    : bMorning ? MR::ExposureEV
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
			if (bCoreL) { if (CoreRingOn()) { RingLightLast = FLinearColor(-1.f, -1.f, -1.f); } else { LC->SetLightColor(StateCol[FMath::Clamp(RingStateEff(), 0, 3)], /*bSRGB=*/true); } }   // 🔴 p227: 確認部屋の cvar か、試合の状態（p253: 持ち主の色だけ）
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
	{
		// 🔴 朝の 1 組の証人の行（入り切りが変わったときと、朝の間の配り直しのたび）= 部品からの読み戻し
		static int32 MorningLogged = -1;
		if (bMorning || MorningLogged != (bMorning ? 1 : 0))
		{
			MorningLogged = bMorning ? 1 : 0;
			const FRotator SR2 = SunC ? SunC->GetComponentRotation() : FRotator::ZeroRotator;
			const FVector ToSun = -SR2.Vector();
			UE_LOG(LogTemp, Warning, TEXT("[CC-MORNING] %s（盤面 B %s）｜ 読み戻し: 太陽 %.2f lx・方位 %.1f° 仰角 %.1f°・空の光 %.2f・霧の密度 %.6f・露出 EV %.2f・空の雲 %d / %d ｜ 明示の口が勝つ: Sun %.2f・Sky %.2f・Fog %.2f・Atmos %d・EV %.2f・SkyLum %.2f"),
			       *XGearCCMorning::Describe(), bLAKit ? TEXT("✅") : TEXT("ではない = 掛けない"), SunC ? SunC->Intensity : -1.f,
			       FMath::RadiansToDegrees(FMath::Atan2(-ToSun.Y, ToSun.X)), FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(ToSun.Z, -1.0, 1.0))),
			       SkyC ? SkyC->Intensity : -1.f, FogC ? FogC->FogDensity : -1.f, EVNow, NCldOn, NCld, GXGearCCKitSun, GXGearCCKitSky, GXGearCCKitFog, GXGearCCKitAtmos, GXGearCCKitEV, GXGearCCKitSkyLum);
		}
	}
	CaptureNightBase();   // 🔴 夜（docs/80 §13.21）: ここで部品が持っている値 = 夕暮れの基の値。この後に夜を掛け直す（TickNight）
}

// ══ 🔴 夜（Ric 2026-11-26・docs/80 §13.21）══
//   夜の係数 n = サーバーが配る試合の時計（AXGearCCGameState::Elapsed = GetServerWorldTimeSeconds − 配られた MatchStartTime）の関数。
//   各自の PC の時計は読まない（N-5）= 途中から入ったクライアントも同じ n。試合の前（秒読み・タイトル・確認部屋）= 0（今の夕暮れ）。
//   見えだけ: 当たり・運動・bot・規則は何も読まない / 書かない。専用サーバーでは回さない。
static int32 GXGearCCNight = 1;
static FAutoConsoleVariableRef CVarXGearCCNight(TEXT("xgear.CCNight"), GXGearCCNight,
	TEXT("CC 夜（docs/80 §13.21）: 1 = 試合の中盤から夕暮れ → 星明かりの夜（既定）/ 0 = 機能ごと切る（今の夕暮れのまま）。見えだけ"));
static float GXGearCCNightT = -1.f;
static FAutoConsoleVariableRef CVarXGearCCNightT(TEXT("xgear.CCNightT"), GXGearCCNightT,
	TEXT("CC 夜の時刻を固定する口（撮る・部屋で見る）: -1 = 試合の時計に従う（既定）/ 0 以上 = 8:00 の試合の秒に固定（0 = 序盤の夕暮れ・160 = 暗くなり始め・230 = 中ほど・300 以上 = 星明かりの夜）"));

float AXGearCCBoardView::NightWant(float* OutTStd) const
{
	namespace NG = XGearTuning::LB::CC::NG;
	float TStd = -1.f;
	if (GXGearCCNight != 0 && IsKitBoard() && !XGearCCMorning::On())   // 🔴 朝の 1 組の間は夜の係数 0（朝 → 夕暮れ → 夜の移りは作っていない = docs/83 §13.17）
	{
		if (GXGearCCNightT >= 0.f) { TStd = GXGearCCNightT; }
		else if (const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld()))
		{
			if (GS->MatchStartTime >= 0.f && GS->EndgameAtSec > 1.f) { TStd = GS->Elapsed() * NG::StdEndgameSec / GS->EndgameAtSec; }
		}
	}
	if (OutTStd) { *OutTStd = TStd; }
	if (TStd < 0.f) { return 0.f; }
	const float T0 = NG::StdEndgameSec * XGearLookLB::P(TEXT("NgStartK"), NG::StartK);
	const float T1 = FMath::Max(T0 + 1.f, NG::StdEndgameSec * XGearLookLB::P(TEXT("NgEndK"), NG::EndK));
	return FMath::SmoothStep(T0, T1, TStd);
}

void AXGearCCBoardView::CaptureNightBase()
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	for (TActorIterator<ADirectionalLight> It(W); It; ++It)
	{
		if (UDirectionalLightComponent* S = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			NBSunLux = S->Intensity;
			NBSunCol = S->GetLightColor();
			NBSunRot = S->GetComponentRotation();   // 🔴 空の流れ: 昼の太陽の向き（建てたヨー・昼の仰角）
			if (!bNightOwnedRead) { NBDisk = S->AtmosphereSunDiskColorScale; }
		}
		break;
	}
	for (TActorIterator<ASkyLight> It(W); It; ++It)
	{
		if (USkyLightComponent* S = It->GetLightComponent())
		{
			NBSkyInt = S->Intensity;
			if (!bNightOwnedRead) { NBSkyColBuilt = S->GetLightColor(); }   // 建てた色（この類の外に空の光の色を書く所は無い = 最初の 1 回が建てた値）
			NBSkyCol = (IsKitBoard() && XGearCCMorning::On()) ? FLinearColor(XGearCCMorning::V::SkyLightR, XGearCCMorning::V::SkyLightG, XGearCCMorning::V::SkyLightB) : NBSkyColBuilt;
		}
		break;
	}
	for (TActorIterator<AExponentialHeightFog> It(W); It; ++It)
	{
		if (UExponentialHeightFogComponent* F = It->GetComponent()) { NBFogIn = F->FogInscatteringLuminance; NBFogDir = F->DirectionalInscatteringLuminance; NBFogDensity = F->FogDensity; }
		break;
	}
	for (TActorIterator<ASkyAtmosphere> It(W); It; ++It)
	{
		if (USkyAtmosphereComponent* SA = It->GetComponent()) { NBSkyLum = SA->SkyLuminanceFactor; NBMie = SA->MieScatteringScale; }
		break;
	}
	for (TActorIterator<APostProcessVolume> It(W); It; ++It)
	{
		if (!It->bUnbound || !It->Settings.bOverride_AutoExposureBias) { continue; }
		NBEV = It->Settings.AutoExposureBias;
		break;
	}
	if (UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")))
	{
		if (UMaterialParameterCollectionInstance* KI = W->GetParameterCollectionInstance(KM))
		{
			KI->GetScalarParameterValue(FName(TEXT("EmisK")), NBEmisK);
			KI->GetScalarParameterValue(FName(TEXT("LBStarK")), NBStarK);
			KI->GetScalarParameterValue(FName(TEXT("LBSkyK")), NBSkyK);       // 🔴 空の流れ: 空の層の尺・高い雲の量の基（朝だけ違う）
			KI->GetScalarParameterValue(FName(TEXT("LBCirrus")), NBCirrus);
			KI->GetVectorParameterValue(FName(TEXT("GemSunCol")), NBGemSunCol);
			KI->GetVectorParameterValue(FName(TEXT("GemPar2")), NBGemPar2);
		}
	}
	bNightOwnedRead = true;
	bNightBase = true;
	bNightDirty = true;
}

void AXGearCCBoardView::TickNight()
{
	if (!bFirstTickDone || !bNightBase || !IsKitBoard() || GetNetMode() == NM_DedicatedServer) { return; }
	{
		// 🔴 空の流れ（docs/80 §13.23）: 流れている間は ApplySkyFlow が配る。流れていない = 下の前の仕組み（昼 → 夜）のまま
		float SkyT = -1.f;
		if (SkyFlowWant(SkyT))
		{
			if (NightLastKitAsset != GXGearCCKitAsset) { NightLastKitAsset = GXGearCCKitAsset; bNightDirty = true; }
			const int32 CK = XGearCCSkyFlow::CvarKey() ^ (XGearLookLB::Generation() * 7919) ^ (XGearCCDark::CvarKey() * 31);   // tune6 段 3: 暗闇の口
			if (bNightDirty || !bSkyFlowWas || CK != SkyLastKey || FMath::Abs(SkyT - SkyApplied) >= 0.1f) { SkyLastKey = CK; bSkyFlowWas = true; ApplySkyFlow(SkyT); }   // 1 秒に 10 回（実走 s_ms2: 毎フレーム配るとゲームスレッド +0.1 ms。1 回の差は 1 秒差の 1 / 10 = 見えない）
			return;
		}
		if (bSkyFlowWas)
		{
			// 流れを抜けた = 流れだけが書く欄（太陽の向き・霧の濃さ・空の層の尺・高い雲・星・雲海のうねり・結晶の太陽の向き）を基の値へ戻す → 前の仕組みが夜を掛け直す
			bSkyFlowWas = false;
			SkyApplied = -999.f;
			SkySunElApplied = -999.f;
			SetSkyCloud(0.f, FLinearColor::Black, FLinearColor::Black);   // 軽い雲の球を隠す（前の仕組みには無い物）
			DarkNow = 0.f; DarkKeyBase = -1.f; DarkLogKey = -1;   // tune6 段 3: 暗闇の層も外れる（基の値を配り直す）
			SkyLogStep = -99;
			ApplyKitLook();
			if (bNBCSea)
			{
				if (UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")))
				{
					if (UMaterialParameterCollectionInstance* KI = GetWorld()->GetParameterCollectionInstance(KM))
					{
						KI->SetVectorParameterValue(FName(TEXT("CSeaA")), NBCSeaA);
						KI->SetVectorParameterValue(FName(TEXT("CSeaLit")), NBCSeaLit);
						KI->SetVectorParameterValue(FName(TEXT("CSeaShade")), NBCSeaShade);
					}
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKY] 流れを抜けた = 基の値（昼）へ配り直した ｜ %s ｜ xgear.CCNight %d・xgear.CCNightT %.1f・%s"), *XGearCCSkyFlow::Describe(), GXGearCCNight, GXGearCCNightT, *XGearCCMorning::Describe());
		}
	}
	const float N = NightWant();
	const bool bStep = FMath::Abs(N - NightApplied) >= (1.f / 384.f) || (N <= 0.f && NightApplied > 0.f) || (N >= 1.f && NightApplied < 1.f);
	if (NightLastKitAsset != GXGearCCKitAsset) { NightLastKitAsset = GXGearCCKitAsset; bNightDirty = true; }   // ランタンの点の光はハローのビットに付く
	if (!bNightDirty && !bStep) { return; }
	ApplyNight(N);
}

void AXGearCCBoardView::ApplyNight(float N)
{
	namespace NG = XGearTuning::LB::CC::NG;
	UWorld* W = GetWorld();
	if (!W) { return; }
	auto Pv = [](const TCHAR* Name, float Def) { return XGearLookLB::P(Name, Def); };
	N = FMath::Clamp(N, 0.f, 1.f);
	const float StarAt = FMath::Clamp(Pv(TEXT("NgStarAt"), NG::StarAt), 0.f, 0.95f);
	const float S = FMath::SmoothStep(StarAt, 1.f, N);
	const float Lamp = FMath::SmoothStep(Pv(TEXT("NgLampOn0"), NG::LampOn0), FMath::Max(Pv(TEXT("NgLampOn0"), NG::LampOn0) + 0.01f, Pv(TEXT("NgLampOn1"), NG::LampOn1)), N);
	auto LerpC = [](const FLinearColor& A, const FLinearColor& B, float T) { return FLinearColor(FMath::Lerp(A.R, B.R, T), FMath::Lerp(A.G, B.G, T), FMath::Lerp(A.B, B.B, T), FMath::Lerp(A.A, B.A, T)); };
	const FLinearColor NSun(Pv(TEXT("NgSunR"), NG::SunR), Pv(TEXT("NgSunG"), NG::SunG), Pv(TEXT("NgSunB"), NG::SunB));
	const FLinearColor SunColNow = LerpC(NBSunCol, NSun, N);
	const bool bSunRGBSet = !(GXGearCCKitSunRGB.IsEmpty() || GXGearCCKitSunRGB == TEXT("-"));
	float SunLuxNow = -1.f, SkyIntNow = -1.f, EVNow = -99.f;
	for (TActorIterator<ADirectionalLight> It(W); It; ++It)
	{
		if (UDirectionalLightComponent* Sc = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			if (GXGearCCKitSun < 0.f) { Sc->SetIntensity(FMath::Lerp(NBSunLux, Pv(TEXT("NgSunLux"), NG::SunLux), N)); }   // 明示の xgear.CCKitSun が勝つ
			if (!bSunRGBSet) { Sc->SetLightColor(SunColNow, /*bSRGB=*/true); }
			const float Dk = 1.f - FMath::SmoothStep(0.f, 0.5f, N);                                                        // 太陽の円盤 = 夜の前半で消える
			Sc->SetAtmosphereSunDiskColorScale(FLinearColor(NBDisk.R * Dk, NBDisk.G * Dk, NBDisk.B * Dk, NBDisk.A));
			SunLuxNow = Sc->Intensity;
		}
		break;
	}
	for (TActorIterator<ASkyLight> It(W); It; ++It)
	{
		if (USkyLightComponent* Sc = It->GetLightComponent())
		{
			if (GXGearCCKitSky < 0.f) { Sc->SetIntensity(FMath::Lerp(NBSkyInt, Pv(TEXT("NgSkyInt"), NG::SkyInt), N)); }
			const FLinearColor K(FMath::Lerp(1.f, Pv(TEXT("NgSkyR"), NG::SkyR), N), FMath::Lerp(1.f, Pv(TEXT("NgSkyG"), NG::SkyG), N), FMath::Lerp(1.f, Pv(TEXT("NgSkyB"), NG::SkyB), N));
			Sc->SetLightColor(FLinearColor(NBSkyCol.R * K.R, NBSkyCol.G * K.G, NBSkyCol.B * K.B));
			SkyIntNow = Sc->Intensity;
		}
		break;
	}
	for (TActorIterator<AExponentialHeightFog> It(W); It; ++It)
	{
		if (UExponentialHeightFogComponent* F = It->GetComponent())
		{
			const FLinearColor In = LerpC(NBFogIn, FLinearColor(Pv(TEXT("NgFogR"), NG::FogR), Pv(TEXT("NgFogG"), NG::FogG), Pv(TEXT("NgFogB"), NG::FogB)), N);
			const FLinearColor Dir = LerpC(NBFogDir, FLinearColor(Pv(TEXT("NgFogDirR"), NG::FogDirR), Pv(TEXT("NgFogDirG"), NG::FogDirG), Pv(TEXT("NgFogDirB"), NG::FogDirB)), N);
			if (!F->FogInscatteringLuminance.Equals(In, 1e-5f)) { F->SetFogInscatteringColor(In); }
			if (!F->DirectionalInscatteringLuminance.Equals(Dir, 1e-5f)) { F->SetDirectionalInscatteringColor(Dir); }
		}
		break;
	}
	for (TActorIterator<ASkyAtmosphere> It(W); It; ++It)
	{
		if (USkyAtmosphereComponent* SA = It->GetComponent())
		{
			if (GXGearCCKitSkyLum < 0.f)
			{
				const float LK = FMath::Lerp(1.f, Pv(TEXT("NgSkyLumK"), NG::SkyLumK), N);
				// 大気の空の色の掛け（夜）= 空の光の写しと、磨いた床が映す空の色を決める（見えている夜空は空の層の材が描く = 藍。写しが青い大気のままだと床だけ青く映る）
				const FLinearColor WantLum(NBSkyLum.R * LK * FMath::Lerp(1.f, Pv(TEXT("NgSkyLumR"), NG::SkyLumR), N), NBSkyLum.G * LK * FMath::Lerp(1.f, Pv(TEXT("NgSkyLumG"), NG::SkyLumG), N),
				                           NBSkyLum.B * LK * FMath::Lerp(1.f, Pv(TEXT("NgSkyLumB"), NG::SkyLumB), N), NBSkyLum.A);
				if (!SA->SkyLuminanceFactor.Equals(WantLum, 1e-5f)) { SA->SetSkyLuminanceFactor(WantLum); }
			}
			const float WantMie = NBMie * FMath::Lerp(1.f, Pv(TEXT("NgMieK"), NG::MieK), N);
			if (!FMath::IsNearlyEqual(SA->MieScatteringScale, WantMie, 1e-7f)) { SA->SetMieScatteringScale(WantMie); }
		}
		break;
	}
	if (GXGearCCKitEV <= -98.f)
	{
		for (TActorIterator<APostProcessVolume> It(W); It; ++It)
		{
			if (!It->bUnbound || !It->Settings.bOverride_AutoExposureBias) { continue; }
			It->Settings.AutoExposureBias = NBEV + Pv(TEXT("NgEV"), NG::EV) * N;
			EVNow = It->Settings.AutoExposureBias;
		}
	}
	bool bMpc = false;
	const float AfterK = Pv(TEXT("NgAfterglow"), NG::Afterglow) * FMath::Lerp(1.f, Pv(TEXT("NgAfterRes"), NG::AfterRes), FMath::SmoothStep(0.6f, 1.f, N));
	if (UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")))
	{
		if (UMaterialParameterCollectionInstance* KI = W->GetParameterCollectionInstance(KM))
		{
			bMpc = KI->SetVectorParameterValue(FName(TEXT("NgA")), FLinearColor(N, S, AfterK, Pv(TEXT("NgMilky"), NG::Milky)));
			KI->SetVectorParameterValue(FName(TEXT("NgB")), FLinearColor(Pv(TEXT("NgGradK"), NG::GradK), Pv(TEXT("NgTeal"), NG::Teal), Pv(TEXT("NgCirrusK"), NG::CirrusK), Pv(TEXT("NgSparkle"), NG::Sparkle)));
			KI->SetVectorParameterValue(FName(TEXT("NgC")), FLinearColor(Lamp, Pv(TEXT("NgLampK"), NG::LampK), 0.f, 0.f));
			KI->SetScalarParameterValue(FName(TEXT("LBStarK")), NBStarK * FMath::Lerp(1.f, Pv(TEXT("NgStarK"), NG::StarK), S));
			KI->SetScalarParameterValue(FName(TEXT("EmisK")), NBEmisK * FMath::Lerp(1.f, Pv(TEXT("NgEmisK"), NG::EmisK), N));
			// 結晶 v2 が読む太陽の色（最大 = 1）と尺
			{
				FLinearColor GC = NBGemSunCol;
				if (!bSunRGBSet)
				{
					const float Mx = FMath::Max3(SunColNow.R, SunColNow.G, SunColNow.B);
					if (Mx > 1e-4f) { GC = FLinearColor(SunColNow.R / Mx, SunColNow.G / Mx, SunColNow.B / Mx, 1.f); }
				}
				KI->SetVectorParameterValue(FName(TEXT("GemSunCol")), GC);
				FLinearColor GP2 = NBGemPar2;
				GP2.R *= FMath::Lerp(1.f, Pv(TEXT("NgGemGainK"), NG::GemGainK), N);
				KI->SetVectorParameterValue(FName(TEXT("GemPar2")), GP2);
			}
			if (bNBCSea)
			{
				// 雲海（光を受けない材 = 色を直に持つ）: 夜の色へ
				const float LK = Pv(TEXT("NgCSeaLitK"), NG::CSeaLitK), SK = Pv(TEXT("NgCSeaShadeK"), NG::CSeaShadeK);
				const FLinearColor NL(Pv(TEXT("NgCSeaLitR"), NG::CSeaLitR) * LK, Pv(TEXT("NgCSeaLitG"), NG::CSeaLitG) * LK, Pv(TEXT("NgCSeaLitB"), NG::CSeaLitB) * LK, 1.f);
				const FLinearColor NSh(Pv(TEXT("NgCSeaShadeR"), NG::CSeaShadeR) * SK, Pv(TEXT("NgCSeaShadeG"), NG::CSeaShadeG) * SK, Pv(TEXT("NgCSeaShadeB"), NG::CSeaShadeB) * SK, 1.f);
				KI->SetVectorParameterValue(FName(TEXT("CSeaLit")), LerpC(NBCSeaLit, NL, N));
				KI->SetVectorParameterValue(FName(TEXT("CSeaShade")), LerpC(NBCSeaShade, NSh, N));
			}
		}
	}
	// 🔴 コアを染める灯・結晶の根の灯（L-B・前から在る影なしの点光）= 夜は周りが暗い分、同じ強さだと床と結晶が状態の色に染まり切る（night_hudN: 赤がコアを持つと広場が濃いピンク）
	//    → 夜だけ強さを掛ける（基 = ApplyKitLook が配った値 = 建てた値 × 倍率）。色は前のまま（状態の色）
	{
		const float CoreNK = FMath::Lerp(1.f, Pv(TEXT("NgCoreLightK"), NG::CoreLightK) * XGearCCDyeNightK(GetWorld()), N), RootNK = FMath::Lerp(1.f, Pv(TEXT("NgRootLightK"), NG::RootLightK), N);
		const float CoreK = XGearLookLB::P(TEXT("CoreLightK"), XGearTuning::LB::CC::CoreLightK), RootK = XGearLookLB::P(TEXT("RootLightK"), XGearTuning::LB::CC::RootLightK);
		for (TActorIterator<APointLight> It(W); It; ++It)
		{
			const bool bRoot = It->Tags.Contains(FName(TEXT("CCK_LB_ROOTLIGHT"))), bCoreL = It->Tags.Contains(FName(TEXT("CCK_LB_CORELIGHT")));
			if (!bRoot && !bCoreL) { continue; }
			ULightComponent* LC = It->GetLightComponent();
			const float* Built = LC ? LBLightBuilt.Find(LC) : nullptr;
			if (!Built) { continue; }
			LC->SetIntensity(*Built * (bRoot ? RootK * RootNK : CoreK * CoreNK));
		}
	}
	// 段 2: ランタンの点の光（18 が置いた影なしの点光・印 CCK_LANTERN_LIGHT）= 点きの係数で強さを掛ける
	int32 NLamp = 0, NLampOn = 0;
	for (TActorIterator<APointLight> It(W); It; ++It)
	{
		if (!It->Tags.Contains(FName(TEXT("CCK_LANTERN_LIGHT")))) { continue; }
		ULightComponent* LC = It->GetLightComponent();
		if (!LC) { continue; }
		if (!NightLampBuilt.Contains(LC)) { NightLampBuilt.Add(LC, LC->Intensity); }
		// ハローのビット（xgear.CCKitAsset・既定 = 18 が焼いたタグ）が切なら点けない（ランタンの見えと一緒に消える）
		int32 Bit = 0, Dm = -1;
		for (const FName& T : It->Tags)
		{
			const FString TS = T.ToString();
			if (TS.StartsWith(TEXT("CCK_SLOTBIT_"))) { Bit = FCString::Atoi(*TS.RightChop(12)); }
			else if (TS.StartsWith(TEXT("CCK_DEFMASK_"))) { Dm = FCString::Atoi(*TS.RightChop(12)); }
		}
		const int32 Mask = (GXGearCCKitAsset >= 0) ? GXGearCCKitAsset : (Dm >= 0 ? Dm : 0);
		const float K = ((Bit == 0 || (Mask & Bit) != 0) ? Lamp : 0.f) * Pv(TEXT("NgLampLightK"), 1.f);
		LC->SetVisibility(K > 0.002f);
		LC->SetIntensity(NightLampBuilt[LC] * K);
		++NLamp;
		NLampOn += LC->IsVisible() ? 1 : 0;
	}
	// 証人の行 = 節目（0・1/4・1/2・3/4・1）と、口・値が変わったときだけ（移り変わりの間ずっとは出さない）
	float TStd = -1.f;
	NightWant(&TStd);
	const FString CvKey = FString::Printf(TEXT("%d|%.2f|%d|%d"), GXGearCCNight, GXGearCCNightT, XGearLookLB::Generation(), GXGearCCKitAsset);
	const int32 Step = (N <= 0.f) ? 0 : (N >= 1.f ? 4 : (1 + FMath::Min(2, FMath::FloorToInt(N * 4.f - 0.0001f))));
	const int32 StepKey = (N <= 0.f || N >= 1.f) ? Step : (10 + FMath::FloorToInt(N * 4.f));
	if (StepKey != NightLogStep || CvKey != LastNightCvarKey)
	{
		NightLogStep = StepKey;
		LastNightCvarKey = CvKey;
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		UE_LOG(LogTemp, Warning, TEXT("[CC-NIGHT] 夜 %.3f（星 %.3f・ランタン %.3f）｜ 時計 %s・8:00 の試合の秒に直して %.1f（試合の経過 %.1f 秒・終盤の始まり %.0f 秒）｜ xgear.CCNight %d・xgear.CCNightT %.1f ｜ 読み戻し: 太陽 %.2f lx（夕暮れ %.2f）色 %.3f,%.3f,%.3f・空の光 %.2f（夕暮れ %.2f）・露出 EV %.2f・MPC %s ｜ ランタンの点の光 %d / %d"),
		       N, S, Lamp, GXGearCCNightT >= 0.f ? TEXT("固定") : TEXT("サーバーの試合の時計"), TStd, GS ? GS->Elapsed() : -1.f, GS ? GS->EndgameAtSec : -1.f, GXGearCCNight, GXGearCCNightT,
		       SunLuxNow, NBSunLux, SunColNow.R, SunColNow.G, SunColNow.B, SkyIntNow, NBSkyInt, EVNow, bMpc ? TEXT("NgA ✅") : TEXT("🔴 NgA が無い（18 を建て直す）"), NLampOn, NLamp);
	}
	NightApplied = N;
	bNightDirty = false;
}

// ══ 🔴 空の流れ（Ric 2026-11-27・docs/80 §13.23・設計 = XGearCCSkyFlow.h・値の表 = docs/83 §13.18）: 朝 → 昼 → 夕焼け → 夜 ══
// ---- 空に貼る軽い雲（docs/80 §13.23・docs/83 §13.18）: 立体の雲（VolumetricCloud = GPU +3.7 ms）の代わり。資産 = tools/ue/26_build_cc_sky_cloud.py
void AXGearCCBoardView::EnsureSkyCloud()
{
	if (SkyCloudActor.IsValid() || bSkyCloudTried) { return; }
	bSkyCloudTried = true;
	UWorld* W = GetWorld();
	UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/CC/Sky/M_CC_SkyCloud.M_CC_SkyCloud"));
	UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/Sky/MPC_XGearCCSky.MPC_XGearCCSky"));
	if (!W || !Sph || !M || !KM)
	{
		// 資産が無い = 黙って代わりを置かない（docs/13 §16.5）
		UE_LOG(LogTemp, Error, TEXT("[CC-SKY] 🔴 軽い雲の資産が無い（球 %s・材 %s・MPC %s）= 雲は出さない。作る = bash tools/look/beta/board/sky_assets.sh"),
		       Sph ? TEXT("✅") : TEXT("無い"), M ? TEXT("✅") : TEXT("無い"), KM ? TEXT("✅") : TEXT("無い"));
		return;
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP);
	if (!A) { return; }
	UStaticMeshComponent* C = A->GetStaticMeshComponent();
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(Sph);
	C->SetMaterial(0, M);
	C->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);   // 当たりの名前で切る（C-2P のレリックの件）
	A->SetActorEnableCollision(false);
	C->SetCastShadow(false);
	C->bAffectDistanceFieldLighting = false;
	C->SetTranslucentSortPriority(-99);   // 空の層（星・暈 = −100）の次・ほかの半透明（雲海・霧の層）より先
	A->SetActorScale3D(FVector(59000.0));   // 半径 29.5 km（空の層の球 30 km のすぐ内側）
	A->Tags.Add(FName(TEXT("CCK_SKYCLOUD")));
	A->SetActorHiddenInGame(true);
	SkyCloudActor = A;
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKY] 軽い雲の球を置いた: 半径 29.5 km・当たり無し・影なし・材 %s・並びの順 −99"), *M->GetName());
}

void AXGearCCBoardView::SetSkyCloud(float Amount, const FLinearColor& LitScene, const FLinearColor& ShadeScene)
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	if (Amount > 0.002f) { EnsureSkyCloud(); }
	AActor* A = SkyCloudActor.Get();
	if (!A) { SkyCloudAmt = 0.f; return; }
	const bool bShow = Amount > 0.002f;
	if (A->IsHidden() == bShow) { A->SetActorHiddenInGame(!bShow); }
	if (UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/Sky/MPC_XGearCCSky.MPC_XGearCCSky")))
	{
		if (UMaterialParameterCollectionInstance* KI = W->GetParameterCollectionInstance(KM))
		{
			auto Pv = [](const TCHAR* Name, float Def) { return XGearLookLB::P(Name, Def); };
			KI->SetVectorParameterValue(FName(TEXT("CloudA")), FLinearColor(FMath::Clamp(Amount, 0.f, 1.f), Pv(TEXT("SfCloudScale"), 2.4f), Pv(TEXT("SfCloudSoft"), 0.07f),
			                                                             Pv(TEXT("SfCloudOp"), 0.94f) * FMath::Clamp(Amount / 0.10f, 0.f, 1.f)));   // 🔴 量が 0 へ近づくと不透明度も 0 へ = 残った雲がまとめて消えない（実走 sky_real = 昼のキーの 1 秒前に画素の 1% が L* 8 跳んだ）
			KI->SetVectorParameterValue(FName(TEXT("CloudB")), FLinearColor(Pv(TEXT("SfCloudWindX"), 0.004f), Pv(TEXT("SfCloudWindY"), 0.0015f), Pv(TEXT("SfCloudLightK"), 5.0f), Pv(TEXT("SfCloudHz"), 0.12f)));
			KI->SetVectorParameterValue(FName(TEXT("CloudC")), FLinearColor(Pv(TEXT("SfCloudDetail"), 0.34f), Pv(TEXT("SfCloudDetailScale"), 3.7f), Pv(TEXT("SfCloudThr0"), 0.92f), Pv(TEXT("SfCloudThr1"), 0.40f)));   // 量 0 のしきい値 = 雑音の上限の近く（量 0 で雲が残らない）
			KI->SetVectorParameterValue(FName(TEXT("CloudLit")), LitScene);
			KI->SetVectorParameterValue(FName(TEXT("CloudShade")), ShadeScene);
		}
	}
	SkyCloudAmt = Amount;
}

bool AXGearCCBoardView::SkyFlowWant(float& OutT) const
{
	namespace NG = XGearTuning::LB::CC::NG;
	OutT = -1.f;
	// 前の口が入っている間は流さない（意味を変えない）: 夜を切る・前の仕組みで時刻を固定・朝の 1 組を止めて出す
	if (!XGearCCSkyFlow::On() || GXGearCCNight == 0 || GXGearCCNightT >= 0.f || !IsKitBoard() || XGearCCMorning::On()) { return false; }
	const float Fx = XGearCCSkyFlow::FixedT(GetWorld());
	if (Fx >= 0.f) { OutT = Fx; return true; }
	{
		// 🔴 tune6 段 3: 終盤の暗闇を確認部屋ですぐ見る口（xgear.CCDarkNow）。時刻の固定（xgear.CCSkyT）が先
		const float Dn = XGearCCDark::On() ? XGearCCDark::NowT(GetWorld()) : -1.f;
		if (Dn >= 0.f) { OutT = Dn; return true; }
	}
	if (const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld()))
	{
		if (GS->MatchStartTime >= 0.f && GS->EndgameAtSec > 1.f) { OutT = GS->Elapsed() * NG::StdEndgameSec / GS->EndgameAtSec; return true; }
		if (GS->Phase == EXGearCCPhase::PreMatch && GS->PreEndTime >= 0.f) { OutT = 0.f; return true; }   // 出撃の秒読み = 朝（試合の頭で跳ばない）
	}
	return false;   // 試合の外（確認部屋・框のリグ）= 昼のまま（前の仕組み = 夜の係数 0）
}

void AXGearCCBoardView::ApplySkyFlow(float T)
{
	namespace NG = XGearTuning::LB::CC::NG;
	namespace MR = XGearCCMorning::V;
	namespace SS = XGearCCSunset::V;
	UWorld* W = GetWorld();
	if (!W) { return; }
	auto Pv = [](const TCHAR* Name, float Def) { return XGearLookLB::P(Name, Def); };
	float Wt[4];
	XGearCCSkyFlow::Weights(T, Wt);
	const float N = Wt[3];
	const float StarAt = FMath::Clamp(Pv(TEXT("NgStarAt"), NG::StarAt), 0.f, 0.95f);
	const float S = FMath::SmoothStep(StarAt, 1.f, N);
	const float Lamp = FMath::SmoothStep(Pv(TEXT("NgLampOn0"), NG::LampOn0), FMath::Max(Pv(TEXT("NgLampOn0"), NG::LampOn0) + 0.01f, Pv(TEXT("NgLampOn1"), NG::LampOn1)), N);
	// 4 つのキー（朝・昼・夕焼け・夜）の値を重みで混ぜる。強さ（太陽・空の光・霧の濃さ）は対数、ほかは線形
	auto Mix = [&Wt](float M, float D, float Sn, float Nt) { return Wt[0] * M + Wt[1] * D + Wt[2] * Sn + Wt[3] * Nt; };
	auto MixLog = [&Mix](float M, float D, float Sn, float Nt)
	{
		auto L = [](float V) { return FMath::Log2(FMath::Max(V, 1e-6f)); };
		return FMath::Pow(2.f, Mix(L(M), L(D), L(Sn), L(Nt)));
	};
	auto MixC = [&Wt](const FLinearColor& M, const FLinearColor& D, const FLinearColor& Sn, const FLinearColor& Nt)
	{
		return FLinearColor(Wt[0] * M.R + Wt[1] * D.R + Wt[2] * Sn.R + Wt[3] * Nt.R, Wt[0] * M.G + Wt[1] * D.G + Wt[2] * Sn.G + Wt[3] * Nt.G,
		                    Wt[0] * M.B + Wt[1] * D.B + Wt[2] * Sn.B + Wt[3] * Nt.B, Wt[0] * M.A + Wt[1] * D.A + Wt[2] * Sn.A + Wt[3] * Nt.A);
	};
	// 🔴 色の掛け（空の光の色・大気の色・霧の色）だけの重み: 夕焼け → 夜は先に夜へ寄せる（XGearCCSkyFlow.h の NightTintP の注）。ほかの区間は同じ
	float Wc[4] = { Wt[0], Wt[1], Wt[2], Wt[3] };
	if (Wt[3] > 0.f && Wt[3] < 1.f)
	{
		const float Uc = 1.f - FMath::Pow(1.f - Wt[3], FMath::Max(1.f, Pv(TEXT("SfNightTintP"), XGearCCSkyFlow::NightTintP)));
		Wc[2] = 1.f - Uc; Wc[3] = Uc;
	}
	auto MixT = [&Wc](const FLinearColor& M, const FLinearColor& D, const FLinearColor& Sn, const FLinearColor& Nt)
	{
		return FLinearColor(Wc[0] * M.R + Wc[1] * D.R + Wc[2] * Sn.R + Wc[3] * Nt.R, Wc[0] * M.G + Wc[1] * D.G + Wc[2] * Sn.G + Wc[3] * Nt.G,
		                    Wc[0] * M.B + Wc[1] * D.B + Wc[2] * Sn.B + Wc[3] * Nt.B, Wc[0] * M.A + Wc[1] * D.A + Wc[2] * Sn.A + Wc[3] * Nt.A);
	};
	// 朝の L-B の値の層（空の層の尺・高い雲の量・雲海）= 朝の 1 組と同じ表（XGearCCMorning::Param）。表に無い名前は昼の値
	auto MP = [](const TCHAR* Name, float Day) { float V = Day; XGearCCMorning::Param(Name, V); return V; };
	const bool bSunRGBSet = !(GXGearCCKitSunRGB.IsEmpty() || GXGearCCKitSunRGB == TEXT("-"));
	// ---- 太陽: 強さ・色・向き（建てたヨー = 陣営の鏡映の軸の上・仰角だけ一方向に下りる）・円盤
	const FLinearColor NSun(Pv(TEXT("NgSunR"), NG::SunR), Pv(TEXT("NgSunG"), NG::SunG), Pv(TEXT("NgSunB"), NG::SunB));
	// 朝と夕焼けの色は、灯の部品が持つ形（sRGB の 8 ビット）へ丸めてから混ぜる = 朝の 1 組・撮影の夕焼けの読み戻しと同じ値（結晶が読む太陽の色まで一致）。昼 = 部品から読んだ値・夜 = 前の式のまま
	auto Q8 = [](const FLinearColor& C) { return FLinearColor(C.ToFColor(/*bSRGB=*/true)); };
	const FLinearColor SunColNow = MixC(Q8(FLinearColor(MR::SunR, MR::SunG, MR::SunB)), NBSunCol, Q8(FLinearColor(SS::SunR, SS::SunG, SS::SunB)), NSun);
	const float SunElWant = Mix(MR::SunElDeg, -float(NBSunRot.Pitch), SS::SunElDeg, Pv(TEXT("SfNightEl"), XGearCCSkyFlow::NightSunElDeg));
	// 🔴 太陽の向きは刻みで配る（XGearCCSkyFlow.h の SunStepDeg の注）。刻まずに配る = 初回・基の配り直し・キーの時刻（重みのどれかが 1）・時刻が 1 秒を越えて跳んだとき（固定の口）
	const bool bSunExact = bNightDirty || SkySunElApplied < -900.f || FMath::Abs(T - SkyApplied) > 1.f || Wt[0] >= 1.f || Wt[1] >= 1.f || Wt[2] >= 1.f || Wt[3] >= 1.f;
	const float SunElFlow = (bSunExact || FMath::Abs(SunElWant - SkySunElApplied) >= FMath::Max(0.f, Pv(TEXT("SfSunStepDeg"), XGearCCSkyFlow::SunStepDeg))) ? SunElWant : SkySunElApplied;
	// 🔴 tune6 段 3: 終盤の暗闇の後半 = 鍵の光は「真上からの弱い埋めの光」になる（前半で夜の光を 0 へ落としてから向きを替える = 影が動いて見えない）
	const float DkW = (XGearCCDark::On() && !XGearCCSkyFlow::Held(255)) ? XGearCCDark::Weight(T) : 0.f;
	const float SunElNow = (DkW >= 0.5f) ? FMath::Clamp(Pv(TEXT("DkKeyEl"), 72.f), 30.f, 89.f) : SunElFlow;
	const FRotator SunRotNow(-SunElNow, NBSunRot.Yaw, NBSunRot.Roll);
	float SunLuxNow = -1.f, SkyIntNow = -1.f, EVNow = -99.f, FogNow = -1.f;
	for (TActorIterator<ADirectionalLight> It(W); It; ++It)
	{
		if (UDirectionalLightComponent* Sc = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			if (GXGearCCKitSun < 0.f && !XGearCCSkyFlow::Held(2))
			{
				const float Lx = MixLog(MR::SunLux, NBSunLux, SS::SunLux, Pv(TEXT("NgSunLux"), NG::SunLux));
				if (!FMath::IsNearlyEqual(Sc->Intensity, Lx, 1e-4f)) { Sc->SetIntensity(Lx); }
			}
			if (!bSunRGBSet && !XGearCCSkyFlow::Held(2)) { Sc->SetLightColor(SunColNow, /*bSRGB=*/true); }
			if (!XGearCCSkyFlow::Held(1) && !Sc->GetComponentRotation().Equals(SunRotNow, 0.0005f))
			{
				if (Sc->Mobility != EComponentMobility::Movable) { Sc->SetMobility(EComponentMobility::Movable); }
				Sc->SetWorldRotation(SunRotNow);
			}
			SkySunElApplied = SunElNow;
			const float Dk = 1.f - FMath::SmoothStep(0.f, 0.5f, N);   // 太陽の円盤 = 夜の前半で消える（前と同じ）
			Sc->SetAtmosphereSunDiskColorScale(FLinearColor(NBDisk.R * Dk, NBDisk.G * Dk, NBDisk.B * Dk, NBDisk.A));
			SunLuxNow = Sc->Intensity;
		}
		break;
	}
	// ---- 空の光: 強さ・色（建てた色 × 掛け）
	for (TActorIterator<ASkyLight> It(W); It; ++It)
	{
		if (USkyLightComponent* Sc = It->GetLightComponent())
		{
			if (XGearCCSkyFlow::Held(4)) { break; }
			if (GXGearCCKitSky < 0.f)
			{
				const float Si = MixLog(MR::SkyLight, NBSkyInt, SS::SkyLight, Pv(TEXT("NgSkyInt"), NG::SkyInt));
				if (!FMath::IsNearlyEqual(Sc->Intensity, Si, 1e-4f)) { Sc->SetIntensity(Si); }
			}
			const FLinearColor K = MixT(FLinearColor(MR::SkyLightR, MR::SkyLightG, MR::SkyLightB), FLinearColor(1.f, 1.f, 1.f), FLinearColor(SS::SkyLightR, SS::SkyLightG, SS::SkyLightB),
			                            FLinearColor(Pv(TEXT("NgSkyR"), NG::SkyR), Pv(TEXT("NgSkyG"), NG::SkyG), Pv(TEXT("NgSkyB"), NG::SkyB)));
			Sc->SetLightColor(FLinearColor(NBSkyColBuilt.R * K.R, NBSkyColBuilt.G * K.G, NBSkyColBuilt.B * K.B));
			SkyIntNow = Sc->Intensity;
		}
		break;
	}
	// ---- 霧: 濃さ・色・太陽の側の色
	for (TActorIterator<AExponentialHeightFog> It(W); It; ++It)
	{
		if (UExponentialHeightFogComponent* F = It->GetComponent())
		{
			if (XGearCCSkyFlow::Held(8)) { break; }
			if (GXGearCCKitFog < 0.f)
			{
				const float Dn = MixLog(BuiltFogDensity * MR::FogDensityK, NBFogDensity, BuiltFogDensity * SS::FogDensityK, NBFogDensity);
				if (!FMath::IsNearlyEqual(F->FogDensity, Dn, 1e-8f)) { F->SetFogDensity(Dn); }
			}
			const FLinearColor In = MixT(FLinearColor(MR::FogR, MR::FogG, MR::FogB), NBFogIn, FLinearColor(SS::FogR, SS::FogG, SS::FogB),
			                             FLinearColor(Pv(TEXT("NgFogR"), NG::FogR), Pv(TEXT("NgFogG"), NG::FogG), Pv(TEXT("NgFogB"), NG::FogB)));
			const FLinearColor Dir = MixC(NBFogDir, NBFogDir, NBFogDir, FLinearColor(Pv(TEXT("NgFogDirR"), NG::FogDirR), Pv(TEXT("NgFogDirG"), NG::FogDirG), Pv(TEXT("NgFogDirB"), NG::FogDirB)));
			if (!F->FogInscatteringLuminance.Equals(In, 1e-5f)) { F->SetFogInscatteringColor(In); }
			if (!F->DirectionalInscatteringLuminance.Equals(Dir, 1e-5f)) { F->SetDirectionalInscatteringColor(Dir); }
			FogNow = F->FogDensity;
		}
		break;
	}
	// ---- 大気: 空の色の掛け・太陽のまわりの暈
	for (TActorIterator<ASkyAtmosphere> It(W); It; ++It)
	{
		if (USkyAtmosphereComponent* SA = It->GetComponent())
		{
			if (XGearCCSkyFlow::Held(16)) { break; }
			if (GXGearCCKitSkyLum < 0.f)
			{
				const float LK = Pv(TEXT("NgSkyLumK"), NG::SkyLumK);
				const FLinearColor NL(NBSkyLum.R * LK * Pv(TEXT("NgSkyLumR"), NG::SkyLumR), NBSkyLum.G * LK * Pv(TEXT("NgSkyLumG"), NG::SkyLumG), NBSkyLum.B * LK * Pv(TEXT("NgSkyLumB"), NG::SkyLumB), NBSkyLum.A);
				// 朝の空の色は口で振れる（xgear.LBParam SfMornSkyLumR= / G= / B=・既定 = 朝の 1 組の値）= 床が青空を映して水色になる件を、同じランで比べる
				FLinearColor WantLum = MixT(FLinearColor(Pv(TEXT("SfMornSkyLumR"), MR::SkyLumR), Pv(TEXT("SfMornSkyLumG"), MR::SkyLumG), Pv(TEXT("SfMornSkyLumB"), MR::SkyLumB), NBSkyLum.A), NBSkyLum,
				                            FLinearColor(SS::SkyLumR, SS::SkyLumG, SS::SkyLumB, NBSkyLum.A), NL);
				WantLum.A = NBSkyLum.A;
				if (!SA->SkyLuminanceFactor.Equals(WantLum, 1e-5f)) { SA->SetSkyLuminanceFactor(WantLum); }
			}
			const float WantMie = NBMie * FMath::Lerp(1.f, Pv(TEXT("NgMieK"), NG::MieK), N);
			if (!FMath::IsNearlyEqual(SA->MieScatteringScale, WantMie, 1e-7f)) { SA->SetMieScatteringScale(WantMie); }
		}
		break;
	}
	// ---- 露出（段）。陰性対照の跳び = xgear.CCSkyJump
	if (GXGearCCKitEV <= -98.f && !XGearCCSkyFlow::Held(32))
	{
		const float Jump = (T >= XGearCCSkyFlow::JumpAtT) ? XGearCCSkyFlow::JumpEV() : 0.f;
		for (TActorIterator<APostProcessVolume> It(W); It; ++It)
		{
			if (!It->bUnbound || !It->Settings.bOverride_AutoExposureBias) { continue; }
			It->Settings.AutoExposureBias = Mix(MR::ExposureEV, NBEV, SS::ExposureEV, NBEV + Pv(TEXT("NgEV"), NG::EV)) + Jump;
			EVNow = It->Settings.AutoExposureBias;
		}
	}
	// ---- 材の値（MPC）: 夜の係数・空の層・星・発光の尺・結晶が読む太陽・雲海
	bool bMpc = false;
	float StarNow = -1.f, SkyKNow = -1.f;
	const float AfterK = Pv(TEXT("NgAfterglow"), NG::Afterglow) * FMath::Lerp(1.f, Pv(TEXT("NgAfterRes"), NG::AfterRes), FMath::SmoothStep(0.6f, 1.f, N));
	if (UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")))
	{
		UMaterialParameterCollectionInstance* KI = XGearCCSkyFlow::Held(64) ? nullptr : W->GetParameterCollectionInstance(KM);
		if (KI)
		{
			bMpc = KI->SetVectorParameterValue(FName(TEXT("NgA")), FLinearColor(N, S, AfterK, Pv(TEXT("NgMilky"), NG::Milky)));
			KI->SetVectorParameterValue(FName(TEXT("NgB")), FLinearColor(Pv(TEXT("NgGradK"), NG::GradK), Pv(TEXT("NgTeal"), NG::Teal), Pv(TEXT("NgCirrusK"), NG::CirrusK), Pv(TEXT("NgSparkle"), NG::Sparkle)));
			KI->SetVectorParameterValue(FName(TEXT("NgC")), FLinearColor(Lamp, Pv(TEXT("NgLampK"), NG::LampK), 0.f, 0.f));
			SkyKNow = Mix(MP(TEXT("SkyK"), NBSkyK), NBSkyK, NBSkyK, NBSkyK);
			KI->SetScalarParameterValue(FName(TEXT("LBSkyK")), SkyKNow);
			KI->SetScalarParameterValue(FName(TEXT("LBCirrus")), Mix(MP(TEXT("Cirrus"), NBCirrus), NBCirrus, NBCirrus, NBCirrus));
			StarNow = Mix(NBStarK, NBStarK, SS::StarK, NBStarK * FMath::Lerp(1.f, Pv(TEXT("NgStarK"), NG::StarK), S));
			KI->SetScalarParameterValue(FName(TEXT("LBStarK")), StarNow);
			{
				// 🔴 発光の尺を露出の分だけ補う（XGearCCSkyFlow.h の EmisComp の注）= 昼の露出を基準に 2^（昼の露出 − 今の露出）。昼と夜は露出が同じ = 1（前と同じ値）
				const float EVf2 = Mix(MR::ExposureEV, NBEV, SS::ExposureEV, NBEV + Pv(TEXT("NgEV"), NG::EV));
				const float Comp = FMath::Pow(2.f, (NBEV - EVf2) * FMath::Clamp(Pv(TEXT("SfEmisComp"), XGearCCSkyFlow::EmisComp), 0.f, 1.5f));
				KI->SetScalarParameterValue(FName(TEXT("EmisK")), NBEmisK * FMath::Lerp(1.f, Pv(TEXT("NgEmisK"), NG::EmisK), N) * Comp);
			}
			{
				// 結晶 v2 が読む太陽の向き（盤面の座標・太陽へ向かう単位）= 動く太陽に付いて行く / 色（最大 = 1）/ 尺
				const FVector Fw = SunRotNow.Vector();
				KI->SetVectorParameterValue(FName(TEXT("GemSunDir")), FLinearColor(float(-Fw.X), float(Fw.Y), float(-Fw.Z), 0.f));
				FLinearColor GC = NBGemSunCol;
				if (!bSunRGBSet)
				{
					const float Mx = FMath::Max3(SunColNow.R, SunColNow.G, SunColNow.B);
					if (Mx > 1e-4f) { GC = FLinearColor(SunColNow.R / Mx, SunColNow.G / Mx, SunColNow.B / Mx, 1.f); }
				}
				KI->SetVectorParameterValue(FName(TEXT("GemSunCol")), GC);
				FLinearColor GP2 = NBGemPar2;
				GP2.R *= FMath::Lerp(1.f, Pv(TEXT("NgGemGainK"), NG::GemGainK), N);
				KI->SetVectorParameterValue(FName(TEXT("GemPar2")), GP2);
			}
			if (bNBCSea)
			{
				// 雲海（光を受けない材 = 色を直に持つ）: うねりの陰影（朝だけ違う）・明るい側と暗い側の色
				FLinearColor A = NBCSeaA;
				A.G = Mix(MP(TEXT("CSeaRelief"), NBCSeaA.G), NBCSeaA.G, NBCSeaA.G, NBCSeaA.G);
				KI->SetVectorParameterValue(FName(TEXT("CSeaA")), A);
				const float MLK = MP(TEXT("CSeaLitK"), 1.f), MSK = MP(TEXT("CSeaShadeK"), 1.f);
				const FLinearColor ML(MP(TEXT("CSeaLitR"), 1.f) * MLK, MP(TEXT("CSeaLitG"), 1.f) * MLK, MP(TEXT("CSeaLitB"), 1.f) * MLK, 1.f);
				const FLinearColor MSh(MP(TEXT("CSeaShadeR"), 1.f) * MSK, MP(TEXT("CSeaShadeG"), 1.f) * MSK, MP(TEXT("CSeaShadeB"), 1.f) * MSK, 1.f);
				const FLinearColor SL(SS::CSeaLitR * SS::CSeaLitK, SS::CSeaLitG * SS::CSeaLitK, SS::CSeaLitB * SS::CSeaLitK, 1.f);
				const FLinearColor SSh(SS::CSeaShadeR * SS::CSeaShadeK, SS::CSeaShadeG * SS::CSeaShadeK, SS::CSeaShadeB * SS::CSeaShadeK, 1.f);
				const float LK = Pv(TEXT("NgCSeaLitK"), NG::CSeaLitK), SK = Pv(TEXT("NgCSeaShadeK"), NG::CSeaShadeK);
				const FLinearColor NL(Pv(TEXT("NgCSeaLitR"), NG::CSeaLitR) * LK, Pv(TEXT("NgCSeaLitG"), NG::CSeaLitG) * LK, Pv(TEXT("NgCSeaLitB"), NG::CSeaLitB) * LK, 1.f);
				const FLinearColor NSh(Pv(TEXT("NgCSeaShadeR"), NG::CSeaShadeR) * SK, Pv(TEXT("NgCSeaShadeG"), NG::CSeaShadeG) * SK, Pv(TEXT("NgCSeaShadeB"), NG::CSeaShadeB) * SK, 1.f);
				KI->SetVectorParameterValue(FName(TEXT("CSeaLit")), MixC(ML, NBCSeaLit, SL, NL));
				KI->SetVectorParameterValue(FName(TEXT("CSeaShade")), MixC(MSh, NBCSeaShade, SSh, NSh));
			}
		}
	}
	// ---- 空に貼る軽い雲: 量 = 朝と夕焼けだけ（昼と夜は 0 を連続に通る）・色 = 見えの色（露出 0 での明るさ）× 2^（−露出）= 無灯火の材なので露出の分を掛ける
	float CloudNow = 0.f;
	{
		const float EVf = (GXGearCCKitEV > -98.f) ? GXGearCCKitEV : Mix(MR::ExposureEV, NBEV, SS::ExposureEV, NBEV + Pv(TEXT("NgEV"), NG::EV));
		const float ExpK = FMath::Pow(2.f, -EVf);
		CloudNow = XGearCCSkyFlow::CloudOn() ? Mix(Pv(TEXT("SfCloudM"), 0.80f), 0.f, Pv(TEXT("SfCloudS"), 0.78f), 0.f) : 0.f;
		// 色のキー: 朝 = 白 / 昼 = 白に近い藤色（量 0）/ 夕焼け = 金から橙 / 夜 = 暗い菫の影絵（量 0）
		const FLinearColor ML(Pv(TEXT("SfCloudMLitR"), 2.00f), Pv(TEXT("SfCloudMLitG"), 2.00f), Pv(TEXT("SfCloudMLitB"), 2.06f)), MSd(Pv(TEXT("SfCloudMShR"), 1.10f), Pv(TEXT("SfCloudMShG"), 1.18f), Pv(TEXT("SfCloudMShB"), 1.42f));
		const FLinearColor SL(Pv(TEXT("SfCloudSLitR"), 1.50f), Pv(TEXT("SfCloudSLitG"), 0.50f), Pv(TEXT("SfCloudSLitB"), 0.11f)), SSd(Pv(TEXT("SfCloudSShR"), 0.62f), Pv(TEXT("SfCloudSShG"), 0.24f), Pv(TEXT("SfCloudSShB"), 0.40f));
		const FLinearColor NL(0.035f, 0.033f, 0.080f), NSd(0.020f, 0.020f, 0.050f);
		// 昼の雲の色（量は 0 = 見えない）= 白に近い藤色 = 朝の白から夕焼けの橙へ、色が昼を挟んで連続に変わる（昼を過ぎた直後からいきなり橙にならない）
		const FLinearColor DL(1.55f, 1.48f, 1.60f), DSd(0.90f, 0.84f, 1.10f);
		const FLinearColor Lit = MixC(ML, DL, SL, NL), Shd = MixC(MSd, DSd, SSd, NSd);
		if (!XGearCCSkyFlow::Held(128)) SetSkyCloud(CloudNow, FLinearColor(Lit.R * ExpK, Lit.G * ExpK, Lit.B * ExpK, 1.f), FLinearColor(Shd.R * ExpK, Shd.G * ExpK, Shd.B * ExpK, 1.f));
	}
	// ---- 灯（コアを染める灯・結晶の根の灯・ランタン）= 夜の係数だけに付く（前と同じ式）。夜が掛かっている間と、掛かり終わり・基の配り直しのときだけ回す
	int32 NLamp = 0, NLampOn = 0;
	if (N > 0.f || NightApplied > 0.f || bNightDirty)
	{
		const float CoreNK = FMath::Lerp(1.f, Pv(TEXT("NgCoreLightK"), NG::CoreLightK) * XGearCCDyeNightK(GetWorld()), N), RootNK = FMath::Lerp(1.f, Pv(TEXT("NgRootLightK"), NG::RootLightK), N);
		const float CoreK = XGearLookLB::P(TEXT("CoreLightK"), XGearTuning::LB::CC::CoreLightK), RootK = XGearLookLB::P(TEXT("RootLightK"), XGearTuning::LB::CC::RootLightK);
		for (TActorIterator<APointLight> It(W); It; ++It)
		{
			const bool bRoot = It->Tags.Contains(FName(TEXT("CCK_LB_ROOTLIGHT"))), bCoreL = It->Tags.Contains(FName(TEXT("CCK_LB_CORELIGHT"))), bLampL = It->Tags.Contains(FName(TEXT("CCK_LANTERN_LIGHT")));
			ULightComponent* LC = It->GetLightComponent();
			if (!LC || (!bRoot && !bCoreL && !bLampL)) { continue; }
			if (bRoot || bCoreL)
			{
				if (const float* Built = LBLightBuilt.Find(LC)) { LC->SetIntensity(*Built * (bRoot ? RootK * RootNK : CoreK * CoreNK)); }
				continue;
			}
			if (!NightLampBuilt.Contains(LC)) { NightLampBuilt.Add(LC, LC->Intensity); }
			int32 Bit = 0, Dm = -1;
			for (const FName& Tg : It->Tags)
			{
				const FString TS = Tg.ToString();
				if (TS.StartsWith(TEXT("CCK_SLOTBIT_"))) { Bit = FCString::Atoi(*TS.RightChop(12)); }
				else if (TS.StartsWith(TEXT("CCK_DEFMASK_"))) { Dm = FCString::Atoi(*TS.RightChop(12)); }
			}
			const int32 Mask = (GXGearCCKitAsset >= 0) ? GXGearCCKitAsset : (Dm >= 0 ? Dm : 0);
			const float K = ((Bit == 0 || (Mask & Bit) != 0) ? Lamp : 0.f) * Pv(TEXT("NgLampLightK"), 1.f);
			LC->SetVisibility(K > 0.002f);
			LC->SetIntensity(NightLampBuilt[LC] * K);
			++NLamp;
			NLampOn += LC->IsVisible() ? 1 : 0;
		}
	}
	// ---- 🔴 tune6 段 3: 終盤の暗闇（上で配った夜の値に、暗闇の重みで倍率を掛ける）
	ApplyDark(T);
	// ---- 証人の行 = 区間が変わったとき・30 秒の刻み・口と値が変わったとき（流れている間ずっとは出さない）
	{
		const float TD = XGearLookLB::P(TEXT("SfDayT"), XGearCCSkyFlow::DayT), TS = XGearLookLB::P(TEXT("SfSunsetT"), XGearCCSkyFlow::SunsetT), TN = XGearLookLB::P(TEXT("SfNightT"), XGearCCSkyFlow::NightT);
		const int32 Seg = (T <= 0.f) ? 0 : (T < TD ? 1 : (T < TS ? 2 : (T < TN ? 3 : 4)));
		const int32 StepKey = Seg * 1000 + FMath::Min(999, FMath::FloorToInt(FMath::Max(0.f, T) / 30.f));
		const FString CvKey = FString::Printf(TEXT("%d|%d|%d"), XGearCCSkyFlow::CvarKey(), XGearLookLB::Generation(), GXGearCCKitAsset);
		if (StepKey != SkyLogStep || CvKey != LastNightCvarKey)
		{
			SkyLogStep = StepKey;
			LastNightCvarKey = CvKey;
			const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
			static const TCHAR* SegName[5] = { TEXT("朝"), TEXT("朝 → 昼"), TEXT("昼 → 夕焼け"), TEXT("夕焼け → 夜"), TEXT("夜") };
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKY] 流れの時刻 %.1f 秒（%s・重み 朝 %.3f 昼 %.3f 夕焼け %.3f 夜 %.3f）｜ 時計 %s（試合の経過 %.1f 秒・終盤の始まり %.0f 秒）｜ %s ｜ 読み戻し: 太陽 %.2f lx・仰角 %.2f°・色 %.3f,%.3f,%.3f・空の光 %.3f・霧の密度 %.6f・露出 EV %.3f・空の層の尺 %.3f・星 %.3f（星の係数 %.3f）・ランタン %.3f（点の光 %d / %d）・軽い雲の量 %.3f・MPC %s"),
			       T, SegName[Seg], Wt[0], Wt[1], Wt[2], Wt[3], XGearCCSkyFlow::FixedT(W) >= 0.f ? TEXT("固定") : TEXT("サーバーの試合の時計"), GS ? GS->Elapsed() : -1.f, GS ? GS->EndgameAtSec : -1.f,
			       *XGearCCSkyFlow::Describe(), SunLuxNow, SunElNow, SunColNow.R, SunColNow.G, SunColNow.B, SkyIntNow, FogNow, EVNow, SkyKNow, StarNow, S, Lamp, NLampOn, NLamp, CloudNow,
			       bMpc ? TEXT("NgA ✅") : TEXT("🔴 NgA が無い（18 を建て直す）"));
		}
	}
	NightApplied = N;
	SkyApplied = T;
	bNightDirty = false;
}

// ════ tune6 段 3（Ric 2026-12-11・docs/80 §13.24）: 終盤の暗闇と地平線の稲光 ════
void AXGearCCBoardView::ApplyDark(float T)
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	// 🔴 空の流れの測る口（xgear.CCSkyHold）が入っている間は掛けない = 止めた部品に倍率が重なって掛かる
	const float D = (XGearCCDark::On() && !XGearCCSkyFlow::Held(255)) ? XGearCCDark::Weight(T) : 0.f;
	const float Prev = DarkNow;
	DarkNow = D;
	XGearCCDark::SetShown(D);   // tune6 段 4: HUD の明るさの口が読む
	if (D <= 0.f)
	{
		DarkKeyBase = -1.f;
		if (Prev > 0.f) { DarkLogKey = -1; UE_LOG(LogTemp, Warning, TEXT("[CC-DARK] 暗闇を抜けた（流れの時刻 %.1f 秒）= 夜の値のまま ｜ %s"), T, *XGearCCDark::Describe()); }
		return;
	}
	auto K = [D](const TCHAR* N) { return FMath::Lerp(1.f, XGearCCDark::LevelVal(N), D); };
	float SunNow = -1.f, SkyNow = -1.f;
	// 鍵の光 = 月は無い
	for (TActorIterator<ADirectionalLight> It(W); It; ++It)
	{
		if (UDirectionalLightComponent* Sc = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			if (GXGearCCKitSun < 0.f)
			{
				// 前半 = 夜の鍵の光（月）を 0 へ / 後半 = 真上からの弱い埋めの光（色なし・暗さ 3 段 = KeyLux）を 0 から。向きは ApplySkyFlow が後半で真上へ替えている
				const float V = (D < 0.5f) ? Sc->Intensity * (1.f - FMath::SmoothStep(0.f, 0.5f, D)) : XGearCCDark::LevelVal(TEXT("KeyLux")) * FMath::SmoothStep(0.5f, 1.f, D);
				DarkKeyBase = V;
				Sc->SetIntensity(V * (bBoltLit ? DarkFlashK : 1.f));
				if (D >= 0.5f && (GXGearCCKitSunRGB.IsEmpty() || GXGearCCKitSunRGB == TEXT("-"))) { Sc->SetLightColor(FLinearColor(0.80f, 0.84f, 1.00f), /*bSRGB=*/true); }   // 冷たい灰（チームの色に寄らない）
			}
			else { DarkKeyBase = -1.f; }
			SunNow = Sc->Intensity;
		}
		break;
	}
	// 空の光 = 場の埋めの光（床と壁の輪郭がかろうじて読める量）
	for (TActorIterator<ASkyLight> It(W); It; ++It)
	{
		if (USkyLightComponent* Sc = It->GetLightComponent())
		{
			if (GXGearCCKitSky < 0.f) { Sc->SetIntensity(Sc->Intensity * K(TEXT("SkyK"))); }   // 空の光は空の写し = 空を黒くした分だけ自分で暗くなる（ここは段の微調整だけ）
			SkyNow = Sc->Intensity;
		}
		break;
	}
	// 霧の色 = ほぼ黒・残照の側の色は消す
	for (TActorIterator<AExponentialHeightFog> It(W); It; ++It)
	{
		if (UExponentialHeightFogComponent* F = It->GetComponent())
		{
			const float Fk = K(TEXT("FogK"));
			const FLinearColor In = F->FogInscatteringLuminance, Dir = F->DirectionalInscatteringLuminance;
			F->SetFogInscatteringColor(FLinearColor(In.R * Fk, In.G * Fk, In.B * Fk, In.A));
			F->SetDirectionalInscatteringColor(FLinearColor(Dir.R * (1.f - D), Dir.G * (1.f - D), Dir.B * (1.f - D), Dir.A));
		}
		break;
	}
	// 大気の空の明るさ
	for (TActorIterator<ASkyAtmosphere> It(W); It; ++It)
	{
		if (USkyAtmosphereComponent* SA = It->GetComponent())
		{
			if (GXGearCCKitSkyLum < 0.f)
			{
				const float Lk = K(TEXT("LumK"));
				const FLinearColor L0 = SA->SkyLuminanceFactor;
				SA->SetSkyLuminanceFactor(FLinearColor(L0.R * Lk, L0.G * Lk, L0.B * Lk, L0.A));
			}
		}
		break;
	}
	// 材の値: 星・天の川・残照・高い雲を消す / 空の層・雲海を落とす / 結晶の自分の光・発光の線を下げる / ランタンの珠
	const int32 LampMode = XGearCCDark::LampMode();
	const float LampF = (LampMode == 2) ? 1.f : ((LampMode == 0) ? (1.f - D) : K(TEXT("LampK")));
	bool bMpcOk = false;
	if (UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")))
	{
		if (UMaterialParameterCollectionInstance* KI = W->GetParameterCollectionInstance(KM))
		{
			FLinearColor V;
			float Sx = 0.f;
			if (KI->GetVectorParameterValue(FName(TEXT("NgA")), V)) { V.G *= (1.f - D); V.B *= (1.f - D); V.A *= (1.f - D); bMpcOk = KI->SetVectorParameterValue(FName(TEXT("NgA")), V); }
			if (KI->GetVectorParameterValue(FName(TEXT("NgB")), V)) { V.R *= K(TEXT("GradK")); V.G *= (1.f - D); V.B *= (1.f - D); V.A *= (1.f - D); KI->SetVectorParameterValue(FName(TEXT("NgB")), V); }
			if (KI->GetVectorParameterValue(FName(TEXT("NgC")), V)) { V.G *= LampF; KI->SetVectorParameterValue(FName(TEXT("NgC")), V); }
			if (KI->GetScalarParameterValue(FName(TEXT("LBStarK")), Sx)) { KI->SetScalarParameterValue(FName(TEXT("LBStarK")), Sx * (1.f - D)); }
			if (KI->GetScalarParameterValue(FName(TEXT("LBSkyK")), Sx)) { KI->SetScalarParameterValue(FName(TEXT("LBSkyK")), Sx * K(TEXT("LumK"))); }
			if (KI->GetScalarParameterValue(FName(TEXT("LBCirrus")), Sx)) { KI->SetScalarParameterValue(FName(TEXT("LBCirrus")), Sx * (1.f - D)); }
			if (KI->GetScalarParameterValue(FName(TEXT("EmisK")), Sx)) { KI->SetScalarParameterValue(FName(TEXT("EmisK")), Sx * K(TEXT("EmisK"))); }
			if (KI->GetVectorParameterValue(FName(TEXT("GemPar2")), V)) { V.R *= K(TEXT("GemK")); V.A *= K(TEXT("GemK")); KI->SetVectorParameterValue(FName(TEXT("GemPar2")), V); }   // R = 尺・A = 尺の下限
			const float Ck = K(TEXT("CSeaK"));
			if (KI->GetVectorParameterValue(FName(TEXT("CSeaLit")), V)) { KI->SetVectorParameterValue(FName(TEXT("CSeaLit")), FLinearColor(V.R * Ck, V.G * Ck, V.B * Ck, V.A)); }
			if (KI->GetVectorParameterValue(FName(TEXT("CSeaShade")), V)) { KI->SetVectorParameterValue(FName(TEXT("CSeaShade")), FLinearColor(V.R * Ck, V.G * Ck, V.B * Ck, V.A)); }
		}
	}
	// 灯: ランタン（琥珀・弱めて灯す / 消す / 夜のまま）・コアの染める灯
	int32 NLamp = 0, NLampOn = 0;
	{
		const float CoreLK = K(TEXT("CoreLK"));
		for (TActorIterator<APointLight> It(W); It; ++It)
		{
			const bool bCoreL = It->Tags.Contains(FName(TEXT("CCK_LB_CORELIGHT"))), bLampL = It->Tags.Contains(FName(TEXT("CCK_LANTERN_LIGHT"))), bRootL = It->Tags.Contains(FName(TEXT("CCK_LB_ROOTLIGHT")));
			ULightComponent* LC = It->GetLightComponent();
			if (!LC || (!bCoreL && !bLampL && !bRootL)) { continue; }
			if (bCoreL) { LC->SetIntensity(LC->Intensity * CoreLK); continue; }
			if (bRootL) { LC->SetIntensity(LC->Intensity * K(TEXT("RootLK"))); continue; }
			LC->SetIntensity(LC->Intensity * LampF);
			if (LampF <= 0.002f) { LC->SetVisibility(false); }
			++NLamp;
			NLampOn += LC->IsVisible() ? 1 : 0;
		}
	}
	// 証人の行: 入り（重みが 0 を離れた時）・真っ暗になった時・口と段が変わった時
	const int32 LK = (D >= 1.f ? 2 : 1) * 1000 + XGearCCDark::Level() * 100 + LampMode * 10 + (XGearCCDark::BoltOn() ? 1 : 0) + (XGearLookLB::Generation() % 97) * 10000;
	if (LK != DarkLogKey)
	{
		DarkLogKey = LK;
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		UE_LOG(LogTemp, Warning, TEXT("[CC-DARK] 終盤の暗闇 %s: 流れの時刻 %.1f 秒・重み %.3f ｜ 時計 %s（試合の経過 %.1f 秒・終盤の始まり %.0f 秒）｜ %s ｜ 読み戻し: 埋めの光（真上から）%.3f lx・空の光 %.4f（夜の × %.3f）・結晶の光 × %.2f・霧 × %.3f・雲海 × %.3f・発光 × %.2f・ランタン × %.2f（点灯 %d / %d）・星 0・材の表 %s"),
		       D >= 1.f ? TEXT("真っ暗") : TEXT("入り（落としている途中）"), T, D,
		       XGearCCSkyFlow::FixedT(W) >= 0.f ? TEXT("固定") : (XGearCCDark::NowT(W) >= 0.f ? TEXT("確認部屋の口 xgear.CCDarkNow") : TEXT("サーバーの試合の時計")), GS ? GS->Elapsed() : -1.f, GS ? GS->EndgameAtSec : -1.f,
		       *XGearCCDark::Describe(), SunNow, SkyNow, K(TEXT("SkyK")), K(TEXT("GemK")), K(TEXT("FogK")), K(TEXT("CSeaK")), K(TEXT("EmisK")), LampF, NLampOn, NLamp, bMpcOk ? TEXT("✅") : TEXT("🔴 NgA が無い"));
	}
}

bool AXGearCCBoardView::DarkClock(float& OutTau, float& OutSkyT) const
{
	// 稲光の時計 = 暗くなり始めからの実時間の秒（短い試合のリグで空の流れの時刻が速く進んでも、稲光の間は実時間のまま = 点滅の守り）
	namespace NG = XGearTuning::LB::CC::NG;
	const UWorld* W = GetWorld();
	OutTau = -1.f;
	if (!W || !SkyFlowWant(OutSkyT)) { return false; }
	const float S0 = XGearCCDark::StartTEff();
	if (OutSkyT < S0) { return false; }
	if (XGearCCSkyFlow::FixedT(W) >= 0.f) { OutTau = float(W->GetTimeSeconds()); return true; }   // 時刻を固定 = 世界の時計（入りの合図は合わない）
	if (XGearCCDark::NowT(W) >= 0.f) { OutTau = OutSkyT - S0; return true; }                    // 確認部屋の口 = 実時間で進む
	if (const AXGearCCGameState* GS = AXGearCCGameState::Get(W))
	{
		if (GS->MatchStartTime >= 0.f && GS->EndgameAtSec > 1.f) { OutTau = GS->Elapsed() - S0 * GS->EndgameAtSec / NG::StdEndgameSec; return OutTau >= 0.f; }
	}
	return false;
}

void AXGearCCBoardView::EnsureBoltSphere()
{
	if (BoltActor.IsValid() || bBoltTried) { return; }
	bBoltTried = true;
	UWorld* W = GetWorld();
	UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/CC/Sky/M_CC_Lightning.M_CC_Lightning"));
	UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/Sky/MPC_XGearCCDark.MPC_XGearCCDark"));
	if (!W || !Sph || !M || !KM)
	{
		// 資産が無い = 黙って代わりを置かない（docs/13 §16.5）
		UE_LOG(LogTemp, Error, TEXT("[CC-DARK] 🔴 稲光の資産が無い（球 %s・材 %s・MPC %s）= 稲光は出さない（暗闇だけ）。作る = bash tools/look/beta/tune6/scripts/dark_assets.sh"),
		       Sph ? TEXT("✅") : TEXT("無い"), M ? TEXT("✅") : TEXT("無い"), KM ? TEXT("✅") : TEXT("無い"));
		return;
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP);
	if (!A) { return; }
	UStaticMeshComponent* C = A->GetStaticMeshComponent();
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(Sph);
	C->SetMaterial(0, M);
	C->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	A->SetActorEnableCollision(false);
	C->SetCastShadow(false);
	C->bAffectDistanceFieldLighting = false;
	C->SetTranslucentSortPriority(-98);   // 空の層（−100）・軽い雲（−99）の次・ほかの半透明（雲海・霧の層・結晶）より先 = 地平線の彼方
	A->SetActorScale3D(FVector(58000.0));   // 半径 29 km（軽い雲の球 29.5 km のすぐ内側）
	A->Tags.Add(FName(TEXT("CCK_BOLT")));
	A->SetActorHiddenInGame(true);
	BoltActor = A;
	UE_LOG(LogTemp, Warning, TEXT("[CC-DARK] 稲光の空の球を置いた（半径 29 km・材 M_CC_Lightning・加算の半透明・盤面に色の灯は足さない）"));
}

void AXGearCCBoardView::TickDark()
{
	UWorld* W = GetWorld();
	if (!W || !IsKitBoard()) { return; }
	float Tau = -1.f, SkyT = -1.f, Env = 0.f;
	int32 Pulse = 0;
	XGearCCDark::FStrike S;
	bool bHit = false;
	if (XGearCCDark::On() && XGearCCDark::BoltOn() && bSkyFlowWas && DarkClock(Tau, SkyT)) { bHit = XGearCCDark::StrikeAt(Tau, S, Env, Pulse); }
	{
		// 撮る口（リグ用・既定は切）: xgear.LBParam DkHoldEnv=<0〜1> = 稲光をその明るさで止めて出す（方角 DkHoldAz・形の種 DkHoldSeed）= 稲光の枚を決まった瞬間で撮る
		const float HoldEnv = XGearLookLB::P(TEXT("DkHoldEnv"), -1.f);
		if (HoldEnv >= 0.f && DarkNow > 0.f && XGearCCDark::On())
		{
			bHit = true; S = XGearCCDark::FStrike(); S.Index = 9999; S.AzDeg = XGearLookLB::P(TEXT("DkHoldAz"), 90.f); S.Seed = XGearLookLB::P(TEXT("DkHoldSeed"), 3.f);
			Env = FMath::Clamp(HoldEnv, 0.f, 1.f); Pulse = 0; SkyT = SkyApplied;
		}
	}
	UDirectionalLightComponent* KeyC = nullptr;
	if (bHit || bBoltLit) { for (TActorIterator<ADirectionalLight> It(W); It; ++It) { KeyC = Cast<UDirectionalLightComponent>(It->GetLightComponent()); break; } }
	if (!bHit || Env <= 0.001f)
	{
		if (bBoltLit)
		{
			bBoltLit = false;
			DarkFlashK = 1.f;
			DarkEnvShown = 0.f;
			if (XGearLookLB::P(TEXT("DkLogEnv"), 0.f) > 0.5f) { UE_LOG(LogTemp, Log, TEXT("[CC-DARKENV] w=%.3f 稲光 -1 山 0 明るさ 0.0000 埋めの光の倍率 1.000"), W->GetTimeSeconds()); }
			if (AActor* A = BoltActor.Get()) { A->SetActorHiddenInGame(true); }
			if (KeyC && DarkKeyBase >= 0.f && GXGearCCKitSun < 0.f) { KeyC->SetIntensity(DarkKeyBase); }
		}
		return;
	}
	{
		// 🔴 点滅の守り（表示の側）: 明るさを上げるのは「同じ立ち上がりの続き（前に上げてから 0.1 秒以内）」か「前に上げてから 0.38 秒たった後」だけ。
		//    フレームが飛んで前の山の表示が遅れても、表示の山どうしの間は 0.38 秒より詰まらない（実走 match_dk_red: 飛びの後に 0.33 秒）。陰性対照の口の間は掛けない
		const double NowW = W->GetTimeSeconds();
		if (Env > DarkEnvShown + 1e-4f)
		{
			const double Since = NowW - DarkRiseW;
			if (!XGearCCDark::RigFast() && Since > 0.10 && Since < 0.38) { Env = DarkEnvShown; }   // まだ早い = 上げない（下がるのは止めない）
			else { DarkRiseW = NowW; }
		}
		DarkEnvShown = Env;
		if (Env <= 0.001f) { return; }
	}
	EnsureBoltSphere();
	// 音へ渡す口（山が立った時に 1 回）
	const int32 PK = S.Index * 4 + Pulse;
	if (PK != DarkPulseKey) { DarkPulseKey = PK; XGearCCDark::NoteStrike(W, S, Pulse, SkyT); }
	auto Pv = [](const TCHAR* Name, float Def) { return XGearLookLB::P(Name, Def); };
	if (UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/Sky/MPC_XGearCCDark.MPC_XGearCCDark")))
	{
		if (UMaterialParameterCollectionInstance* KI = W->GetParameterCollectionInstance(KM))
		{
			// 無灯火の材 = 露出の分を掛ける（軽い雲と同じ作法）
			const float ExpK = FMath::Pow(2.f, -(NBEV + Pv(TEXT("NgEV"), XGearTuning::LB::CC::NG::EV)));
			const float AzUE = FMath::DegreesToRadians(UXGearCCBoard::MapYawToWorld(S.AzDeg));
			KI->SetVectorParameterValue(FName(TEXT("BoltA")), FLinearColor(AzUE, S.Seed, Env, Pv(TEXT("DkMirror"), 1.f)));
			KI->SetVectorParameterValue(FName(TEXT("BoltB")), FLinearColor(Pv(TEXT("DkBoltTop"), 0.34f), Pv(TEXT("DkBoltLean"), 0.30f), Pv(TEXT("DkBoltW"), 0.0022f), Pv(TEXT("DkBoltGlowW"), 0.012f)));
			KI->SetVectorParameterValue(FName(TEXT("BoltC")), FLinearColor(Pv(TEXT("DkBoltK"), 26.f) * ExpK, Pv(TEXT("DkGlowK"), 0.9f) * ExpK, Pv(TEXT("DkCloudK"), 0.7f) * ExpK, Pv(TEXT("DkBranchK"), 0.8f)));
			KI->SetVectorParameterValue(FName(TEXT("ColBlue")), FLinearColor(0.16f, 0.48f, 1.00f, 1.f));
			KI->SetVectorParameterValue(FName(TEXT("ColRed")), FLinearColor(1.00f, 0.13f, 0.22f, 1.f));
		}
	}
	if (AActor* A = BoltActor.Get()) { if (A->IsHidden()) { A->SetActorHiddenInGame(false); } }
	// 盤面の埋めの光（真上から・色なし）を一瞬だけ持ち上げる（輪郭が一瞬読める）。チームの色の灯は盤面に足さない。既定 = 山で 3.5 倍（元が 0.2 lx = 夜の鍵の光 2 lx より下）
	DarkFlashK = 1.f + FMath::Clamp(Pv(TEXT("DkAmb"), 2.5f), 0.f, 6.f) * Env * FMath::Clamp(DarkNow, 0.f, 1.f);
	if (KeyC && DarkKeyBase >= 0.f && GXGearCCKitSun < 0.f) { KeyC->SetIntensity(DarkKeyBase * DarkFlashK); }
	bBoltLit = true;
	// 測る口（既定は切）: xgear.LBParam DkLogEnv=1 = 稲光の明るさを毎フレーム記録する（点滅の数え = tools/look/beta/tune6/scripts/t6_flash_check.py）
	if (Pv(TEXT("DkLogEnv"), 0.f) > 0.5f) { UE_LOG(LogTemp, Log, TEXT("[CC-DARKENV] w=%.3f 稲光 %d 山 %d 明るさ %.4f 埋めの光の倍率 %.3f"), W->GetTimeSeconds(), S.Index, Pulse, Env, DarkFlashK); }
}

void AXGearCCBoardView::ApplyCoreScale()
{
	// 軸 = 盤面の中心・闘技場の床の高さ（param arena_z が無ければ -5.9m = C-2N-C の闘技場の床）
	const FString* AZ = Brd().Params.Find(TEXT("arena_z"));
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

void AXGearCCBoardView::ApplyLightSpecs(const TCHAR* Why)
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

void AXGearCCBoardView::ApplyFloorLook(int32 Look)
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
