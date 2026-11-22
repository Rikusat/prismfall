#include "XGearPawn.h"
#include "GameFramework/PlayerInput.h"
#include "XGearGTProbe.h"
#include "Algo/Sort.h"
#include "Engine/ObjectLibrary.h"   // 🔴 v174: 名前に依存せずフォルダから拾う
#include "Engine/StaticMesh.h"
#include "Misc/App.h"               // 🔴 C-106（C-2）: FApp::IsUnattended（無人ランではマウスの源を読まない）
#include "StaticMeshResources.h"    // 🔴 v178 §1a: 面積重み重心を描画データから測る
#include "XGearNetFunnel.h"
#include "XGearLook.h"   // 🔴 v201: 質感（カメラのポストプロセス・機体発光の基準）
#include "XGearLookLA.h"   // 🔴 L-A ビット 32: 光の尾・床の筋
#include "XGearLookLB.h"   // 機体の影（Ric 2026-11-13）
#include "XGearSpringArm.h"   // 🔴 v201 §0
#include "XGearVisualProbe.h"   // v114 docs/65 §3: 反応検査の起点
#include "XGearChain.h"
#include "XGearData.h"   // 🔴 v126 docs/56 §4

#include "Camera/CameraComponent.h"
#include "Camera/CameraActor.h"   // v197 §1 census: 旧マップのカメラアクタ数
#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"        // FCollisionQueryParams / FCollisionObjectQueryParams（IWYU 明示）
#include "CollisionShape.h"              // FCollisionShape（IWYU 明示）
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"   // 🔴 緊急診断: 骨メッシュ(King/ボス)も球体候補に含める
#include "Components/LightComponent.h"          // 🔴 緊急診断: 点光以外の光源も明るさで拾う
#include "Components/InstancedStaticMeshComponent.h"   // v41 §1: 薙ぎ払いの弧トレイル
#include "DrawDebugHelpers.h"
#include "Engine/Engine.h"
#include "Framework/Application/SlateApplication.h"   // v40 §0: VP キーボードフォーカス付与（不具合43 防御）
#include "EngineUtils.h"                 // TActorIterator（v8.1 ロックオン取得）
#include "Engine/HitResult.h"            // FHitResult（IWYU 明示）
#include "Engine/OverlapResult.h"        // 🔴 v5.2: FOverlapResult の完全型（UE5.3+ は WorldCollision.h だと前方宣言のみ）
#include "Engine/Scene.h"                // FPostProcessSettings / EAutoExposureMethod（不具合14 明度ノブ）
#include "Engine/World.h"
#include "Engine/GameViewportClient.h"   // 🔴 緊急診断: ビューポート寸法（画面%投影）
#include "Widgets/SWindow.h"             // 🔴 C-106 の証人行: 窓の位置（実機のカーソルが窓の中かを数で出す）
#include "Engine/Texture.h"
#include "Materials/MaterialInstance.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"   // v35 evo_combat registry（docs/36 §5）
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearAudio.h"   // v35 フィードバック音（【暫定裁定 V35-2】・docs/29 S1 遵守）
#include "XGearBotBrain.h"   // v32 §6 フレア連携リグ（追尾機の配置）
#include "XGearCaptureNet.h"   // v35 電磁ネット（docs/36 §2）
#include "XGearClashDummy.h"
#include "XGearShotProj.h"
#include "XGearKillstreak.h"  // v63 §1
#include "XGearFoxhound.h"
#include "XGearPhoenix.h"   // v64a: 不死鳥の検証表示   // v63 §1.4   // v34 ブレードシュート → v35 押し出す銃 → v38 ショット（docs/38 §0）
#include "XGearCaptureDrone.h"   // v39 §2: バルーン被弾リグ（ドローンの的座標を読む）
#include "XGearItemPickup.h"     // v84 §2: 空中アイテムへ照準を向ける検証リグ
#include "XGearSemtex.h"
#include "XGearKing.h"          // 🔴 v140: 王の宝珠（確認部屋の品目）
#include "XGearCrownbearer.h"   // 🔴 v140: 中ボス
#include "XGearLunaMater.h"     // 🔴 v140: ルナ・マータ
#include "XGearMashProj.h"   // v48 §4: マッシュ弾
#include "XGearHUD.h"   // v48.1 不具合54 リグ
#include "XGearGearSelectWidget.h"   // v48.1 不具合54 リグ
#include "Blueprint/UserWidget.h"   // v35 セムテックス（docs/35）
#include "XGearF1GameMode.h"
#include "XGearFlare.h"   // v32 §6 フレア（偽の光）
#include "XGearGameMode.h"
#include "XGearOrb.h"   // 🔴 緊急診断: 球体の再同定（AXGearOrb を無条件に全列挙）
#include "XGearTurfBall.h"   // v27 打ち上げ球（docs/31）
#include "XGearCaptureDrone.h"   // v49 §6 シールドポッドの吸着先
#include "XGearMob.h"
#include "XGearMovementComponent.h"
#include "XGearPickup.h"
#include "XGearShell.h"   // v56 §5: 機体選択の窓（不具合61）
#include "XGearShowcaseActor.h"
#include "XGearTuning.h"
#include "XGearPerf.h"   // v53: XGearV53() 一括ロールバックゲート
#include "XGearVfx.h"
#include "XGearVSGameMode.h"
#include "XGearWarden.h"

using namespace XGearTuning;

XGEAR5_API bool XGearV32Enabled();   // v32 追跡の経済（F1GameMode.cpp の xgear.V32）

// NaN/世界外リセットの累計（診断用 — プレイヤー HUD に常時表示。増え続けるなら根本原因が残っている証拠）
int32 GXGearNaNResetCount = 0;

// v7.0 [HND] サマリ用の累計（F1GameMode が extern で読む。プレイヤー + 徘徊機体の合算）
int32 GXGearHndBurstCount = 0;
int32 GXGearHndDashCount = 0;
int32 GXGearHndBounceCount = 0;
float GXGearHndGrindSec = 0.f;

// D-3 計測スイッチ（再ビルドなしで A/B 切替。README_netspike.md 参照）
static int32 GXGearRpmSyncMode = 1;   // 1=変化時のみ+量子化（本命） / 0=毎Tick float（対照群）
static FAutoConsoleVariableRef CVarXGearRpmSyncMode(
	TEXT("xgear.RpmSyncMode"), GXGearRpmSyncMode,
	TEXT("RPMn sync: 1=on-change quantized (D-3 ruling), 0=continuous float (control group)"));

static float GXGearNetHz = 30.f;
static FAutoConsoleVariableRef CVarXGearNetHz(
	TEXT("xgear.NetHz"), GXGearNetHz,
	TEXT("NetUpdateFrequency for XGearPawn (default 30)"));

static float GXGearRpmInterpSpeed = 4.f;
static FAutoConsoleVariableRef CVarXGearRpmInterpSpeed(
	TEXT("xgear.RpmInterpSpeed"), GXGearRpmInterpSpeed,
	TEXT("Client-side RPMn display interpolation speed"));

// v7.0: ハンドリング v2 / 無人スモーク（A-3）
// ══════ 🔴 v197 §2: 生存ゲージ（docs/74 §2.2）══════
int32 GXGearEvoGaugeOn = 1;
static FAutoConsoleVariableRef CVarXGearEvoGaugeOn(
	TEXT("xgear.EvoGaugeOn"), GXGearEvoGaugeOn,
	TEXT("v197 §2: 1 = 生存ゲージが段の唯一の入口（既定）/ 0 = v196 まで（破片の個数で段・執行で段 1）"));
float GXGearEvoGaugeSec2 = 90.f;
static FAutoConsoleVariableRef CVarXGearEvoGaugeSec2(
	TEXT("xgear.EvoGaugeSec2"), GXGearEvoGaugeSec2,
	TEXT("v197 §2: 段 2 までのゲージ[秒換算]（暫定 90 / Ric が体感で決める）"));
float GXGearEvoGaugeSec3 = 180.f;
static FAutoConsoleVariableRef CVarXGearEvoGaugeSec3(
	TEXT("xgear.EvoGaugeSec3"), GXGearEvoGaugeSec3,
	TEXT("v197 §2: 段 3 までのゲージ[秒換算]（暫定 180）"));
float GXGearEvoGaugeDebrisSec = 20.f;
static FAutoConsoleVariableRef CVarXGearEvoGaugeDebrisSec(
	TEXT("xgear.EvoGaugeDebrisSec"), GXGearEvoGaugeDebrisSec,
	TEXT("v197 §2: 破片 1 個（1 unit）= ゲージ何秒ぶんか（暫定 20）"));
int32 GXGearEvoDeathRule = 0;
static FAutoConsoleVariableRef CVarXGearEvoDeathRule(
	TEXT("xgear.EvoDeathRule"), GXGearEvoDeathRule,
	TEXT("v197 §2: 執行されたら 0 = a ゲージ 0・段は維持（既定・docs/74 §4.4）/ 1 = b 段 −1 / 2 = c 段 1"));
float GXGearEvoKillTest = 0.f;
static FAutoConsoleVariableRef CVarXGearEvoKillTest(
	TEXT("xgear.EvoKillTest"), GXGearEvoKillTest,
	TEXT("v197 §2 リグ: この秒に bot 1 機を執行経路で殺す（ゲージが 0 に戻る / 他の bot は戻らない = 陰性対照）"));
// ══════ 🔴 v197 §3: 光量 = 段（docs/74 §2.4）— 輝度の倍率だけ。色相は触らない ══════
// 🔴 v198 §3（docs/74 §2.4 訂正）: 光量 = **資産**（付番 1/2/3 の資産そのものの発光量）。段の倍率は既定 OFF（CFG に残す）。
int32 GXGearEvoGlowMul = 0;
static FAutoConsoleVariableRef CVarXGearEvoGlowMul(
	TEXT("xgear.EvoGlowMul"), GXGearEvoGlowMul,
	TEXT("v198 §3: 1 = 段の発光倍率（xgear.EvoGlow1/2/3）を掛ける（v197 の機構）/ 0 = 掛けない（既定 = 光量は資産が持つ）"));
float GXGearEvoGlow1 = 1.0f, GXGearEvoGlow2 = 1.6f, GXGearEvoGlow3 = 2.5f;
static FAutoConsoleVariableRef CVarXGearEvoGlow1(TEXT("xgear.EvoGlow1"), GXGearEvoGlow1,
	TEXT("v197 §3: 段 1 の発光倍率（暫定 1.0）"));
static FAutoConsoleVariableRef CVarXGearEvoGlow2(TEXT("xgear.EvoGlow2"), GXGearEvoGlow2,
	TEXT("v197 §3: 段 2 の発光倍率（暫定 1.6 / 陰性対照 = 1.0）"));
static FAutoConsoleVariableRef CVarXGearEvoGlow3(TEXT("xgear.EvoGlow3"), GXGearEvoGlow3,
	TEXT("v197 §3: 段 3 の発光倍率（暫定 2.5 / 陰性対照 = 1.0）"));
// 🔴 v197 §3（docs/74 §4.3「自己強化は一切ありません」）: v78〜v196 の **pt 由来の発光（hoard）** を外す。
//   発光を動かす真実源は段のみ。戻す = xgear.HoardGlow 1（docs/70 §7）。
int32 GXGearHoardGlow = 0;
static FAutoConsoleVariableRef CVarXGearHoardGlow(
	TEXT("xgear.HoardGlow"), GXGearHoardGlow,
	TEXT("v197 §3: 0 = pt 由来の発光（溜め込み hoard）を外す（既定・docs/74 §4.3）/ 1 = v196 までの挙動"));
// 🔴 v197 §3 計測: INSPECT のカメラ距離（0 = 既定 = 3.2m × 段の後退 / >0 = この距離[m] に固定 = 同一框・距離の系列）
float GXGearInspectArmM = 0.f;
static FAutoConsoleVariableRef CVarXGearInspectArmM(
	TEXT("xgear.InspectArmM"), GXGearInspectArmM,
	TEXT("v197 §3: INSPECT のカメラのアーム長[m]（0 = 既定 / >0 = 固定。段 1/2/3 を同一框で並べる・距離の系列を撮る）"));
static TAutoConsoleVariable<FString> CVarXGearInspectArmSeq(
	TEXT("xgear.InspectArmSeq"), TEXT(""),
	TEXT("v197 §3: INSPECT のアーム長の系列[m]（例 \"3.2;8;16;32\"）。空 = 使わない。xgear.InspectArmStepSec ごとに次へ"));
float GXGearInspectArmStepSec = 5.f;
static FAutoConsoleVariableRef CVarXGearInspectArmStepSec(
	TEXT("xgear.InspectArmStepSec"), GXGearInspectArmStepSec,
	TEXT("v197 §3: xgear.InspectArmSeq の 1 段の秒数（既定 5）"));
static int32 GXGearHandlingV2 = -1;   // -1=auto（F1 のみ on） 0=off 1=on
static FAutoConsoleVariableRef CVarXGearHandlingV2(
	TEXT("xgear.HandlingV2"), GXGearHandlingV2,
	TEXT("docs/18 handling: -1=auto(F1 only), 0=off, 1=on"));
static int32 GXGearAutoPilot = 0;
// 🔴 v43 §8 経済シム: 1 = **プレイヤー機も agent 脳**で駆動（AutoPilot の専用ネット/移動を無効化 =
//   7 機が同一の脳 = 計器を揃える。較正②の実測: AutoPilot 直進ネットのプレイヤー機だけ 1543 点 vs
//   agent 502 点 = 脳の非対称が gap@270 の主因だった）。0 = 従来（実プレイ・従来スモーク不変）
static int32 GXGearEconSim = 0;
static FAutoConsoleVariableRef CVarXGearEconSim(
	TEXT("xgear.EconSim"), GXGearEconSim,
	TEXT("v43 §8: 1=経済シム（プレイヤー機も agent 脳 = 7 機対称）/ 0=従来（既定）"), ECVF_Cheat);
XGEAR5_API bool XGearEconSimActive() { return GXGearEconSim != 0; }
static FAutoConsoleVariableRef CVarXGearAutoPilot(
	TEXT("xgear.AutoPilot"), GXGearAutoPilot,
	TEXT("1 = scripted input bot on player pawn (unattended smoke/bench)"));
static int32 GXGearHndBench = 0;
static FAutoConsoleVariableRef CVarXGearHndBench(
	TEXT("xgear.HndBench"), GXGearHndBench,
	TEXT("1 = [BENCH] measurement mode for docs/18 s10 (use on XGear_Handling)"));

// v9 タスク2: 予測攻撃の命中率実測用 AutoPilot モード（0=通常32sループ / 1=直進 / 2=ランダム変針）
// 直進 = 予測に「当たるべき」対象 / 変針 = 「裏切れるべき」対象。F1-3 命中/空振り比で判定する
static int32 GXGearAPMode = 0;
static FAutoConsoleVariableRef CVarXGearAPMode(
	TEXT("xgear.APMode"), GXGearAPMode,
	TEXT("autopilot: 0=default loop, 1=straight runner, 2=random-turn runner (predict hit-rate test)"));

// 不具合14: 明度の暫定ノブ（-ExecCmds / F2 コンソールから再ビルドなしで調整可）
//  xgear.ExposureEV … -100(既定) = 無効。それ以外 = カメラ PP の手動露出バイアスを上書き
//                     （物理カメラ露出は切る = EV0 基準。レベルの F1_PPV より優先される）
//  xgear.Gamma      … 0(既定) = 無効。>0 = ColorGamma を一様に上書き（>1 で中間調が明るくなる）
static float GXGearExposureEV = -100.f;
static FAutoConsoleVariableRef CVarXGearExposureEV(
	TEXT("xgear.ExposureEV"), GXGearExposureEV,
	TEXT("brightness knob: manual exposure bias override on player camera (-100 = off)"));
static float GXGearGamma = 0.f;
static FAutoConsoleVariableRef CVarXGearGamma(
	TEXT("xgear.Gamma"), GXGearGamma,
	TEXT("brightness knob: uniform ColorGamma override on player camera (0 = off, >1 = brighter mids)"));
// v25 撮影リグ: 天空の演出（扉 z=180m / 目）を実見するためのカメラ仰角。既定 -999 = 無効。
static float GXGearCamPitch = -999.f;
static FAutoConsoleVariableRef CVarXGearCamPitch(
	TEXT("xgear.CamPitch"), GXGearCamPitch,
	TEXT("rig only: override camera pitch in degrees (-999 = design value). 天の扉/目の撮影用"));
// v38 §2: カメラ候補の切替（0 = v10 確定〔Ric「100点」・不変〕/ 1 = 上空穏やか / 2 = 機体映え・見晴らし）
static int32 GXGearCamPreset = XGearTuning::CAM_PresetDefault;
static FAutoConsoleVariableRef CVarXGearCamPreset(
	TEXT("xgear.CamPreset"), GXGearCamPreset,
	TEXT("v38 §2 / v200 §2: カメラ候補 0=v10(Ric 100点・戻す CFG) / 1=上空穏やか / 2=機体映え / 3=理想画の構図(既定)"));
// 🔴 v200 §2: 候補の値を起動中に動かす（-999 = 候補の値のまま）。カメラは Ric の領土なので、再ビルドなしで試せるようにする。
static float GXGearCamArmM = -999.f;
static FAutoConsoleVariableRef CVarXGearCamArmM(
	TEXT("xgear.CamArmM"), GXGearCamArmM, TEXT("v200: アーム長[m]を上書き（-999 = 候補の値）"));
static float GXGearCamHeightM = -999.f;
static FAutoConsoleVariableRef CVarXGearCamHeightM(
	TEXT("xgear.CamHeightM"), GXGearCamHeightM, TEXT("v200: SocketOffset Z[m]を上書き（-999 = 候補の値）"));
static float GXGearCamBasePitch = -999.f;
static FAutoConsoleVariableRef CVarXGearCamBasePitch(
	TEXT("xgear.CamBasePitch"), GXGearCamBasePitch, TEXT("v200: 腕のピッチ[度]を上書き（-999 = 候補の値）"));
static float GXGearCamLift = -999.f;
static FAutoConsoleVariableRef CVarXGearCamLift(
	TEXT("xgear.CamLift"), GXGearCamLift, TEXT("v200: カメラ相対ピッチ ScreenLift[度]を上書き（-999 = 候補の値）"));
static float GXGearCamArmEvo = -999.f;
static FAutoConsoleVariableRef CVarXGearCamArmEvo(
	TEXT("xgear.CamArmEvo"), GXGearCamArmEvo, TEXT("v200: 段ごとのアーム増を上書き（-999 = 候補の値）"));
static float GXGearCamLagPos = -999.f;
static FAutoConsoleVariableRef CVarXGearCamLagPos(
	TEXT("xgear.CamLagPos"), GXGearCamLagPos, TEXT("v200: 位置ラグ[秒]を上書き（-999 = CAM_LagPos）"));
static float GXGearCamFovMin = -999.f;
static FAutoConsoleVariableRef CVarXGearCamFovMin(
	TEXT("xgear.CamFovMin"), GXGearCamFovMin, TEXT("v201: 速度 0 の FOV[度]を上書き（-999 = 候補の値）"));
static float GXGearCamFovMax = -999.f;
static FAutoConsoleVariableRef CVarXGearCamFovMax(
	TEXT("xgear.CamFovMax"), GXGearCamFovMax, TEXT("v201: 最高速の FOV[度]を上書き（-999 = 候補の値）"));
static float GXGearCamLagComp = -999.f;
static FAutoConsoleVariableRef CVarXGearCamLagComp(
	TEXT("xgear.CamLagComp"), GXGearCamLagComp, TEXT("v201: 前後の位置ラグを打ち消す割合 0〜1 を上書き（-999 = 候補の値）"));
// 🔴 v201 §0 追記: エイムに付随するピッチ（真実源 = XGearTuning.h の CAM_AimPitch*）。0 = 追従なし（陰性対照 = v200 の上空）
// 🔴 C-106 の陽性対照（既定 0）: 1 = 無人ラン（-unattended）でもマウスの源を読む = 直す前の動き。
//   同じカーソルの位置・同じランで 0 ⇔ 1 を比べ「0 では追従が動かない / 1 では動く」を出すためだけのノブ（docs/56: 陰性対照）
static int32 GXGearAimMouseUnattended = 0;
static FAutoConsoleVariableRef CVarXGearAimMouseUnattended(
	TEXT("xgear.AimMouseUnattended"), GXGearAimMouseUnattended,
	TEXT("C-106 の陽性対照: 1 = 無人ランでもマウスの源を読む（直す前の動き・既定 0）"));
static float GXGearAimPitchMaxDeg = XGearTuning::CAM_AimPitchMaxDeg;
static FAutoConsoleVariableRef CVarXGearAimPitchMaxDeg(
	TEXT("xgear.AimPitchMaxDeg"), GXGearAimPitchMaxDeg, TEXT("v201: エイム追従ピッチの上限[度]（既定 35 / 0 = 追従なし）"));
static float GXGearAimPitchStartY = XGearTuning::CAM_AimPitchStartY;
static FAutoConsoleVariableRef CVarXGearAimPitchStartY(
	TEXT("xgear.AimPitchStartY"), GXGearAimPitchStartY, TEXT("v201: 追従が始まるカーソルの高さ（画面上端 = 0 / 既定 0.30）"));
static float GXGearAimPitchFullY = XGearTuning::CAM_AimPitchFullY;
static FAutoConsoleVariableRef CVarXGearAimPitchFullY(
	TEXT("xgear.AimPitchFullY"), GXGearAimPitchFullY, TEXT("v201: 追従が上限になるカーソルの高さ（既定 0.05）"));
static float GXGearAimPitchInRate = XGearTuning::CAM_AimPitchInRate;
static FAutoConsoleVariableRef CVarXGearAimPitchInRate(
	TEXT("xgear.AimPitchInRate"), GXGearAimPitchInRate, TEXT("v201: 上へ付随する速さ（既定 6）"));
static float GXGearAimPitchBackRate = XGearTuning::CAM_AimPitchBackRate;
static FAutoConsoleVariableRef CVarXGearAimPitchBackRate(
	TEXT("xgear.AimPitchBackRate"), GXGearAimPitchBackRate, TEXT("v201: 戻る速さ（既定 4）"));
// リグ: この世界秒からカーソルを 中央 → 30% → 17.5% → 5% → 中央 と注入し、位相ごとに追従・上端の仰角・25m が画面に入る距離を出す
static float GXGearAimPitchTest = 0.f;
static FAutoConsoleVariableRef CVarXGearAimPitchTest(
	TEXT("xgear.AimPitchTest"), GXGearAimPitchTest, TEXT("v201 リグ: >0 = この世界秒からカーソルの高さを注入して追従を測る（AutoPilot 0 で使う）"));
// 🔴 v200 §3 計器: 自機の Body を N 秒ごとに隠す（同じランの中の A-B で、自機の画素を射影と独立に測る）。0 = 無効
static float GXGearCamBodyBlinkSec = 0.f;
static FAutoConsoleVariableRef CVarXGearCamBodyBlinkSec(
	TEXT("xgear.CamBodyBlinkSec"), GXGearCamBodyBlinkSec, TEXT("v200: 自機の Body を N 秒ごとに隠す計器（0 = 無効）"));
// 🔴 v200 §2: TITLE と INSPECT は**自機のチェイスカメラで描いている**（TITLE = 案 C / INSPECT = docs/68 §0b.1）。
//   試合の候補に連れて動くと承認済みの構図が壊れる（実測: 候補 3 のまま TITLE は平均 12.45 → 15.30 / 発光 1.08% → 1.80%、xgear_visual_regress が 🔴）。
//   シェルがこの 2 画面の間だけ候補を固定する。-1 = 試合の候補（xgear.CamPreset）/ 0 = v10 の組。
//   ⚠ INSPECT は v181 から `xgear.CamPreset 0` を Exec して戻していなかった（既定が 0 の間は無害）。cvar を書き換えない形へ直した。
int32 GXGearCamShellPreset = -1;
// 🔴 v200 §2: 起動行に載せるカメラの実値。[HUD-CFG] と同じ時点（BeginPlay = コンパイル既定 + ini）。
void XGearLogCamCfg()
{
	using namespace XGearTuning;
	extern int32 GXGearStartRiftCam; extern int32 GXGearPracStageSameCam; extern int32 GXGearKingRevealCam;
	extern bool XGearUseCamV2();
	const int32 C = FMath::Clamp(GXGearCamPreset, 0, CAM_PresetCount - 1);
	UE_LOG(LogTemp, Warning,
	       TEXT("[CAM-CFG] 起動直後の実値: CamPreset=%d / arm=%.2fm / 高さ=%.2fm / 腕=%.1f度 / Lift=%.1f度 / 視線=%.1f度 / ArmEvo=%.2f"
	            " / FOV=%.0f-%.0f+%.0f / lag=%.2f-%.2f / LagComp=%.2f / CamPitch=%.0f / StartRiftCam=%d / KingRevealCam=%d / CamV2=%d / HandlingV2=%d / PracStageSameCam=%d"
	            " / AimPitch=+%.0f度（カーソル %.2f→%.2f / 速さ %.1f・%.1f）"),
	       GXGearCamPreset, CAM_PresetArmM[C], CAM_PresetHeightM[C], CAM_PresetPitch[C], CAM_PresetLift[C],
	       CAM_PresetPitch[C] + CAM_PresetLift[C], CAM_PresetArmEvo[C],
	       CAM_PresetFovMin[C], CAM_PresetFovMax[C], CAM_FovDash, CAM_LagPos, CAM_LagRot, CAM_PresetLagComp[C], GXGearCamPitch,
	       GXGearStartRiftCam, GXGearKingRevealCam, XGearUseCamV2() ? 1 : 0, GXGearHandlingV2, GXGearPracStageSameCam,
	       GXGearAimPitchMaxDeg, GXGearAimPitchStartY, GXGearAimPitchFullY, GXGearAimPitchInRate, GXGearAimPitchBackRate);
}

// v9.2 操作性ロールバック二段（Ric 所見「機微感が増して操作性悪化」の切り分け = docs/18 §12g）:
//  第1段 xgear.CamV2   : 0(既定) = カメラ演出 OFF（v8.1 の固定的挙動 + v9.2 没入アングル）
//                        1 = v9 演出（ドリフト遅延/バンク・微振動・動的寄り）
//  第2段 xgear.HandlingPreset: 1(既定) = v9.1 機微性 / 0 = v8.1 相当（GBase/加速/旋回ブースト無効）
// 既定出荷 = カメラ v8.1 的 + ハンドリング v9.1 → Ric の実走一言で犯人確定 → 既定を最終化する
static int32 GXGearCamV2 = 0;
static FAutoConsoleVariableRef CVarXGearCamV2(
	TEXT("xgear.CamV2"), GXGearCamV2,
	TEXT("camera dynamics: 0=static (v8.1-like, default), 1=v9 drift-lag/bank/shake/zoom"));
static int32 GXGearHandlingPreset = 1;
static FAutoConsoleVariableRef CVarXGearHandlingPreset(
	TEXT("xgear.HandlingPreset"), GXGearHandlingPreset,
	TEXT("1=v9.1 agility (default), 0=v8.1 numbers (GBase off / accel x1 / turn x1)"));

bool XGearUseV91Handling() { return GXGearHandlingPreset != 0; }
bool XGearUseCamV2() { return GXGearCamV2 != 0; }

// v10 タスク2: 前照灯（1 = ON 既定。光量で進行方向を示す = HUD 矢印を使わない Ric 指示）
// v11.2: Ric が実機で追い込むための前照灯ノブ（0 以下 = CFG 既定のまま）
static float GXGearHlLm = 0.f;
static FAutoConsoleVariableRef CVarXGearHlLm(
	TEXT("xgear.HeadlightLm"), GXGearHlLm,
	TEXT("v11.2 前照灯の光量[lm]（0 = CFG 既定 38000）"), ECVF_Default);
static float GXGearHlCone = 0.f;
static FAutoConsoleVariableRef CVarXGearHlCone(
	TEXT("xgear.HeadlightCone"), GXGearHlCone,
	TEXT("v11.2 前照灯の外コーン角[deg]（0 = CFG 既定 21。内コーンは外の 0.52 倍で追従）"),
	ECVF_Default);
// 🔴 v62-16 宿題A: 前照灯の基準光量を測定値（9,000lm）へ。0 = v62-15 以前（600,000lm）へ即復帰。
//   同定の経緯と測定表は XGearTuning.h の V62Q::HeadlightLm を見ること。
static int32 GXGearHeadlightV62 = 1;
static FAutoConsoleVariableRef CVarXGearHeadlightV62(
	TEXT("xgear.HeadlightV62"), GXGearHeadlightV62,
	TEXT("v62-16 前照灯の基準光量: 1=測定値 9000lm（球が出ない）/ 0=旧 600000lm（球が出る）"),
	ECVF_Default);
static float GXGearHlVol = -1.f;
static FAutoConsoleVariableRef CVarXGearHlVol(
	TEXT("xgear.HeadlightVol"), GXGearHlVol,
	TEXT("v11.2 前照灯の光条の強さ（ボリュメトリック散乱。負 = CFG 既定 3.2 / 0 = 光条なし）"),
	ECVF_Default);

// ===== v14 D-2 下剋上ボーナス（docs/27 §D-2「順位の固定化を壊す」）====================
// 首位は常に格下から狙われる。逃げ切りを許さないための、番狂わせの常設装置。
// 🔴 死の経路は執行のみ = 不変。ここで加点されるのは「失速させた」ことであって「殺した」ことではない。
void AXGearPawn::AwardStallCredit()
{
	AXGearPawn* By = LastClashBy;
	const float Age = GetWorld()->GetTimeSeconds() - LastClashAt;
	if (!By || By == this || By->IsDying() || Age > SCORE_UpsetWinSec)
	{
		if (By && Age > SCORE_UpsetWinSec)
		{
			UE_LOG(LogTemp, Log,
			       TEXT("[SCORE] %s の失速は自滅扱い（直近 Clash から %.1fs > 窓 %.1fs）"),
			       *GetName(), Age, SCORE_UpsetWinSec);
		}
		LastClashBy = nullptr;
		return;
	}
	// 下剋上の判定は **Clash 時点のスコア差**で行う（失速までの数秒で順位が入れ替わっても、
	// 「格上に挑んだ」という行為の事実は変わらない = 行為への報酬という性格を保つ）
	const bool bUpset = (Score > By->LastClashRivalScore);
	++By->StallCredits;   // v15 検収カウンタ（計測のみ）
	// v32 §5 リベンジ: この失速の起点 = 私の仇候補を記録（執行に至れば ExecuteKill が読む。
	//   失速から回復すれば無効化される = 帰属はこの失速エピソード限り）
	LastStallerPawn = By;
	LastStallerAt = GetWorld()->GetTimeSeconds();
	// v32 §5: By にとって私が「仇」なら復讐成立（下剋上とは**加算** = 別口の AddScore）
	if (XGearV32Enabled() && By->RevengeTarget.Get() == this
	    && GetWorld()->GetTimeSeconds() <= By->RevengeUntil)
	{
		++By->RevengeDoneN;
		By->RevengeTarget = nullptr;
		By->AddScore(REV_Bonus, TEXT("REVENGE"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[REVENGE] ⚡ 復讐成立 %s → %s（+%.0f / 通算 %d 回）— 機械が覚えていた悔しさの返済"),
		       *By->GetName(), *GetName(), REV_Bonus, By->RevengeDoneN);
	}
	// v32 §3 賞金首: 賞金首を失速させたら下剋上 ×3 に**さらに ×1.5**（tag = UPSET_B）
	const bool bB = XGearV32Enabled() && bBounty;
	if (bB)
	{
		++By->BountyStalledN;
		UE_LOG(LogTemp, Warning, TEXT("[BOUNTY] 賞金首 %s が %s に討たれた（失速）"),
		       *GetName(), *By->GetName());
	}
	By->AddScore(SCORE_StallBase, bUpset ? (bB ? TEXT("UPSET_B") : TEXT("UPSET")) : TEXT("STALL"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[SCORE] %s%s が %s を失速させた（相手 %.0f vs 自分 %.0f / Clash から %.1fs）"),
	       *By->GetName(), bUpset ? TEXT(" ⚡UPSET") : TEXT(""), *GetName(),
	       Score, By->LastClashRivalScore, Age);
	LastClashBy = nullptr;
}

// ===== v14 A-1 消灯走行（docs/27 §A-1）=====
//   キーは CFG で差し替え可能（既定 C）。未使用キーから選定 = W/A/S/D・Shift・Ctrl・Space・
//   Q・E・B・V・R・マウス左右 は既に使用済み（XGearPawn の入力読み取りを実測して確認）。
// v33 §3（docs/33）: turf 発射は **G → E** へ移設（Ric 裁定）。G は未割当へ戻す。
// E の旧役 Spin Burst は LMB へ一本化（LMB=攻撃 / E=設置 / C=消える / F=騙す）
static TAutoConsoleVariable<FString> CVarXGearTurfKey(
	TEXT("xgear.TurfKey"), TEXT("E"),
	TEXT("打ち上げ球の発射キー（v33 §3 = E。リマップ可）"));
// v38 §6 近接ブレードの専用キー（既定 V = 未割当枠。左クリック長押し分岐は不採用 = ショット応答優先）
static TAutoConsoleVariable<FString> CVarXGearBladeKey(
	TEXT("xgear.BladeKey"), TEXT("V"),
	TEXT("近接ブレードのキー（v38 §6 = V。リマップ可）"));
static float GXGearTurfTest = 0.f;
static FAutoConsoleVariableRef CVarXGearTurfTest(
	TEXT("xgear.TurfTest"), GXGearTurfTest,
	TEXT("v27 リグ: この秒に発射 + 的を 10m にホールド（0=無効）"), ECVF_Cheat);
static float GXGearTurfStealthTest = 0.f;
static FAutoConsoleVariableRef CVarXGearTurfStealthTest(
	TEXT("xgear.TurfStealthTest"), GXGearTurfStealthTest,
	TEXT("v27 リグ: この秒に的を消灯（D-2 検証。0=無効）"), ECVF_Cheat);
// v34 リグ: ブレードシュート（docs/34 §4）。T0 = 的の PE を前方 18m+横 5m にピン →
// 弾幕A(無ロック=外れるはず) → T0+4 ロック → 弾幕B(誘導=当たるはず) → T0+9 撃ち尽くし導線
static float GXGearShotTest = 0.f;
static FAutoConsoleVariableRef CVarXGearShotTest(
	TEXT("xgear.ShotTest"), GXGearShotTest,
	TEXT("v35 リグ: この秒に発火（PE 無効・対機体 KB・失速導線・GC 跨ぎ第2斉射を無人実証。0=無効）"),
	ECVF_Cheat);
// v35 リグ（docs/36 §7）: ネットのサイズ判定（成立・不足・境界 A/B）を無人実証
static float GXGearNetTest = 0.f;
static FAutoConsoleVariableRef CVarXGearNetTest(
	TEXT("xgear.NetTest"), GXGearNetTest,
	TEXT("v35 リグ: この秒に発火（捕獲成立/サイズ不足/境界 2.19vs2.21 を無人実証。0=無効）"), ECVF_Cheat);
static float GXGearNetRigSizeM = 0.f;   // リグ専用: ネットサイズの強制（境界 A/B 用・0=無効）
// v39 §1 リグ: ネット Lv の強制（0=無効 = 通常の粒累積 / 1〜3 = Lv 別浮上速度の実測用）
static int32 GXGearNetLvForce = 0;
static FAutoConsoleVariableRef CVarXGearNetLvForce(
	TEXT("xgear.NetLvForce"), GXGearNetLvForce,
	TEXT("v39 §1 リグ: ネット Lv を強制（0=通常 / 1〜3 = 浮上速度の実測）"), ECVF_Cheat);
// v35 リグ（docs/35 §6）: セムテックスのライフサイクル・境界・自爆・回避帯を無人実証
static float GXGearSmtxTest = 0.f;
static FAutoConsoleVariableRef CVarXGearSmtxTest(
	TEXT("xgear.SmtxTest"), GXGearSmtxTest,
	TEXT("v35 リグ: この秒に発火（投擲/転倒 2.5s/境界 r6/自爆/回避帯を無人実証。0=無効）"), ECVF_Cheat);
// v36 リグ（docs/37 §5）: 照準一致の格子テスト（画面四隅含む 9 点 + ネット 3 点）
static float GXGearAimGridTest = 0.f;
static FAutoConsoleVariableRef CVarXGearAimGridTest(
	TEXT("xgear.AimGridTest"), GXGearAimGridTest,
	TEXT("v36 リグ: この秒に発火（クリック画面座標→着弾方向の一致を格子で機械検証。0=無効）"), ECVF_Cheat);
// v36 リグ（docs/37 §5）: リーンの実測（上限角・中央復帰・R/T 競合遷移）
// 🔴 v48.1（不具合54）検証リグ: 「執行 → 選択（操作あり/なし）→ リスポーン → WASD」の全連鎖を
//   **実入力経路**で機械証明する。キーは注入でなく FSlateApplication::ProcessKeyDownEvent（Slate の
//   実ルーティング = フォーカスに従って配送される）。操作あり変種はフォーカス窃取も Slate 実経路
//   （SetKeyboardFocus = クリックの本質的副作用）で再現する。
// 🔴 v48.2（不具合54.1）: その場ダンプ — フォーカス/InputMode 痕跡/Possess/Movement/阻害フラグ
static float GXGearWhatHasFocus = 0.f;
static FAutoConsoleVariableRef CVarXGearWhatHasFocus(
	TEXT("xgear.WhatHasFocus"), GXGearWhatHasFocus,
	TEXT("v48.2: この秒に入力系の全状態をダンプ（再発瞬間の犯人撮り。0=無効）"), ECVF_Cheat);
// 🔴 v48.2: 反復ソーク — リスポーン N 周 × 操作変種（クリック/再クリック/背景/終了間際/連打/
//   数字キー/無選択/FLIP 中死/MASH 中死）で「N 回目でだけ出る」変種を特定する
// 🔴 v49 §1（不具合55）: 段差躓きのテレメトリ + ブースト強制ラン
static float GXGearStepTest = 0.f;
static FAutoConsoleVariableRef CVarXGearStepTest(
	TEXT("xgear.StepTest"), GXGearStepTest,
	TEXT("v49 §1: この秒からブースト強制 + [STEP] 急減速テレメトリ（何に当たったかを名指し。0=無効）"), ECVF_Cheat);

static float GXGearRespawnSoakTest = 0.f;
static FAutoConsoleVariableRef CVarXGearRespawnSoakTest(
	TEXT("xgear.RespawnSoakTest"), GXGearRespawnSoakTest,
	TEXT("v48.2 リグ: この秒からリスポーン周回ソーク（20+ サイクル・変種網羅・各周で W 実測）"), ECVF_Cheat);

static float GXGearRespawnWasdTest = 0.f;
static FAutoConsoleVariableRef CVarXGearRespawnWasdTest(
	TEXT("xgear.RespawnWasdTest"), GXGearRespawnWasdTest,
	TEXT("v48.1 リグ: この秒に執行→選択→復帰→W 合成で移動入力の実効を検証（0=無効）"), ECVF_Cheat);

static float GXGearLeanTest = 0.f;
static FAutoConsoleVariableRef CVarXGearLeanTest(
	TEXT("xgear.LeanTest"), GXGearLeanTest,
	TEXT("v36 リグ: この秒に発火（リーン上限角/復帰/R・T 競合を無人実測。0=無効）"), ECVF_Cheat);
// v36 リグ（docs/37 §5）: PE 静穏の陰性対照（撃破後 40m 内の同種が加速しない）
static float GXGearCalmTest = 0.f;
static FAutoConsoleVariableRef CVarXGearCalmTest(
	TEXT("xgear.CalmTest"), GXGearCalmTest,
	TEXT("v36 リグ: この秒に発火（捕獲後の同種 40m の収束形質不在を無人実証。0=無効）"), ECVF_Cheat);
// v37（docs/31 §0g）: turf 前方低伸の飛距離。-1 = CFG（TURF_LaunchRM）/ 0 = 在地（旧挙動）
static float GXGearTurfLaunchRM = -1.f;
static FAutoConsoleVariableRef CVarXGearTurfLaunchRM(
	TEXT("xgear.TurfLaunchRM"), GXGearTurfLaunchRM,
	TEXT("v37: turf 前方射出の距離 m（-1=CFG 10 / 0=在地真上 = v36 挙動）"), ECVF_Cheat);
// 🔴 v40 §2 リグ: profile の 3 軸が**実効値に届くか**の A/B（速度→VMaxEff / ネット→Lv 上限 / 射撃→KB mul）
static float GXGearProfileTest = 0.f;
static FAutoConsoleVariableRef CVarXGearProfileTest(
	TEXT("xgear.ProfileTest"), GXGearProfileTest,
	TEXT("v40 §2: この秒に全 profile の実効値（VMaxEff/ネット Lv 上限/KB mul）を列挙（A/B）。0=無効"),
	ECVF_Cheat);
// 🔴 v40 §0 リグ: 実キー経路の切断点特定（不具合43）。実 V キーイベントを**入力スタックへ注入**し、
//   IsInputKeyDown の 2 形（EKeys::V / FKey(FName("V"))）+ 実際に発動したか を並べて計測する。
//   v39 の bRigBladeKey 注入は IsInputKeyDown を**迂回**していた = 実キー経路を証明していなかった。
static float GXGearBladeRealKeyTest = 0.f;
static FAutoConsoleVariableRef CVarXGearBladeRealKeyTest(
	TEXT("xgear.BladeRealKeyTest"), GXGearBladeRealKeyTest,
	TEXT("v40 §0: この秒に実 V キーを入力スタックへ注入し、検出2形+発動を計測（切断点特定）。0=無効"),
	ECVF_Cheat);
// v39 §2 リグ: 捕獲ドローンのバルーンだけが被弾点（本体無効）→ 破裂で撃墜の end-to-end
static float GXGearBalloonTest = 0.f;
static FAutoConsoleVariableRef CVarXGearBalloonTest(
	TEXT("xgear.BalloonTest"), GXGearBalloonTest,
	TEXT("v39 §2: この秒に発火（PE 捕獲→ドローン→バルーンへショット→破裂→撃墜の実在。0=無効）"),
	ECVF_Cheat);
// v38 §3 リグ: 残骸粒の吸着回収 → 小数価値の進化寄与（機構の生存証明）
static float GXGearDebrisTest = 0.f;
static FAutoConsoleVariableRef CVarXGearDebrisTest(
	TEXT("xgear.DebrisTest"), GXGearDebrisTest,
	TEXT("v38 §3: この秒に発火（足元に evo3 粒 16 個を落とし吸着回収 → 総価値 2.0 到達を実証。0=無効）"),
	ECVF_Cheat);
// v38 §6 リグ: 近接ブレードの 4m 境界 A/B + PE 非適用の陰性対照
static float GXGearBladeMeleeTest = 0.f;
static FAutoConsoleVariableRef CVarXGearBladeMeleeTest(
	TEXT("xgear.BladeMeleeTest"), GXGearBladeMeleeTest,
	TEXT("v38 §6: この秒に発火（近接ブレードの扇 境界 A/B・PE 非適用を無人実証。0=無効）"), ECVF_Cheat);
// 🔴 v41 §1c リグ: 空振り証明 — 周囲無人で V を実入力パス(合成V)から連打し、発動+視覚+扇内人数を実機で示す
static float GXGearBladeSwingTest = 0.f;
static FAutoConsoleVariableRef CVarXGearBladeSwingTest(
	TEXT("xgear.BladeSwingTest"), GXGearBladeSwingTest,
	TEXT("v41 §1: この秒以降 V を実入力パスから連打（空振りでも発動+視覚を証明・扇内の機体数をログ。0=無効）"),
	ECVF_Cheat);
// 🔴 v42 §0 球体の同定（5版継続）: カーソル位置からワールドへライントレース → 当たったアクタの
//   クラス名・キー・実寸・発光を**その場でログ**（推測でなく同定・docs/42 §0c・docs/13 §17.4）。
//   > 0 の秒に 1 回発火。カーソル trace に加え、前方コーンの大型アクタも列挙（自己同定用の候補）。
// 🔴 v62-18 §2 未取得C の回収: **融合を「手動操作」で個別に強制して撃つ**リグ。
//   無人ランの偶発発火（bot が偶然条件を満たした回数）を根拠にしない = docs/56 類型A の残りを潰す。
//   この秒に **E を 2 回**（間隔 FuseTestGapSec）同じ場所で撃つ = Ric が融合を狙う操作そのもの。
static float GXGearFuseTest = 0.f;
static FAutoConsoleVariableRef CVarXGearFuseTest(
	TEXT("xgear.FuseTest"), GXGearFuseTest,
	TEXT("v62-18 検証: この秒に E を 2 回撃って融合を強制（0=無効）"), ECVF_Cheat);

// 🔴 v63 検証リグ: 反例を**空振りさせない**ための強制。無人ランでは執行が偶発なので、
//   「終了条件 4 種が全部出た」「両種の発動を実写で撮れた」を確実にするために使う。
//   この秒に **4WayGun → 3s 後に狐 → 6s 後にセムテックス投擲** を自機で起こす。
// 🔴 v64（docs/59 C-30）: **狐に追従する撮影リグ。**
//   狐は 1.2m・非発光・暗所・11.7m/s で、通常の --shots では框に入れ続けられない。
//   この秒からカメラを狐へ寄せ、**一定距離・一定仰角**で追う（操作は凍結しない）。
//   0=無効 / >0 = その秒から開始。距離は xgear.FoxCamDist[m]。
// 🔴 v64a（Ric 実走の準備）: **執行を待たずに狐を出す**／**巡回だけさせる**／**不死鳥を表示**。
//   Ric が自分の目で観察できるようにするための cvar（既定はどれも無効 = 挙動不変）。
static int32 GXGearFoxSummon = 0;
static FAutoConsoleVariableRef CVarXGearFoxSummon(
	TEXT("xgear.FoxSummon"), GXGearFoxSummon,
	TEXT("v64a: 1 にすると即座に狐を召喚し 0 へ戻る（何度でも押せる）"), ECVF_Cheat);
static int32 GXGearFoxPatrolOnly = 0;
bool XGearFoxPatrolOnly() { return GXGearFoxPatrolOnly != 0; }
static FAutoConsoleVariableRef CVarXGearFoxPatrolOnly(
	TEXT("xgear.FoxPatrolOnly"), GXGearFoxPatrolOnly,
	TEXT("v64a: 1 で狐が標的を追わず**自機の周りを走り続ける**（観察用）"), ECVF_Cheat);
static int32 GXGearPhxShow = 0;
static FAutoConsoleVariableRef CVarXGearPhxShow(
	TEXT("xgear.PhxShow"), GXGearPhxShow,
	TEXT("v64a: 1 で不死鳥を**検証表示**する（前方 8m・上空 4m。ゲーム内の役割は未実装）"),
	ECVF_Cheat);

static float GXGearFoxCam = 0.f;
static FAutoConsoleVariableRef CVarXGearFoxCam(
	TEXT("xgear.FoxCam"), GXGearFoxCam,
	TEXT("v64 C-30: この秒から狐を框に入れ続ける撮影リグ（0=無効）"), ECVF_Cheat);
static float GXGearFoxCamDist = 6.0f;
static FAutoConsoleVariableRef CVarXGearFoxCamDist(
	TEXT("xgear.FoxCamDist"), GXGearFoxCamDist,
	TEXT("v64 C-30: 狐追従カメラの距離[m]（至近 3 / 交戦距離 12 等）"), ECVF_Cheat);
static float GXGearFoxCamPitch = -12.f;
static FAutoConsoleVariableRef CVarXGearFoxCamPitch(
	TEXT("xgear.FoxCamPitch"), GXGearFoxCamPitch,
	TEXT("v64 C-30: 狐追従カメラの仰角[deg]"), ECVF_Cheat);

static float GXGearKsTest = 0.f;
static FAutoConsoleVariableRef CVarXGearKsTest(
	TEXT("xgear.KsTest"), GXGearKsTest,
	TEXT("v63 検証: この秒に 4WayGun → 狐 → セムテックスを順に強制（0=無効）"), ECVF_Cheat);

// 🔴 v76 不合格①: **実走でキルストリークを確認できる最小の手段**。
//   原因 = 機体選択画面に装備枠を**一度も描いていなかった**（HUD 内の参照 0 件）。
//   🔴 選択 UI は作り込まない（docs/63 のツリー制に置き換わるため）。
//   代わりに「今すぐ装備中のものを発動する」1 行を用意する。
//     `xgear.KsEquip 1`（狐）/ `2`（不死鳥）→ `xgear.KsNow 1`
//   `xgear.KsTest` は**セッション秒の指定**で実走中には使いにくかった（時刻を待つ必要がある）。
// 🔴 v77: 実走・検証用の pt 付与（Ric 実走手順にも使う）。既定 0 = 何もしない。
// 🔴 v78 §2: 床 394.5ms の A/B 用。溜め込みライトの倍率（1=v77 のまま / 0=消灯）。
//   🔴 本ライトは §1 で**廃止**するが、廃止前に**寄与を測って**から消す
//   （「消したら直った」で終わらせず、原因を数字で残す）。
// 🔴 v79 §1 検証: 並べ替えの反映を無人ランで示すリグ。
//   例 `xgear.StoreSwap 15` = 段1 と段5 を入れ替える（1 始まり）。
//   🔴 キー打鍵は無人ランで押せないため**入口はリグだが、
//     呼ぶ先は B/Q/E と同じ `StoreSwap`**（ロジックは実経路）。
static int32 GXGearStoreSwap = 0;
static FAutoConsoleVariableRef CVarXGearStoreSwap(
	TEXT("xgear.StoreSwap"), GXGearStoreSwap,
	TEXT("v79: 2 桁で段を入替（例 15 = 段1↔段5）/ 0=無効"), ECVF_Cheat);

// 🔴 v90 検証リグ: ストアを**製品のキー経路で**動かす（直呼びしない = docs/39 §0a）。
//   `xgear.StoreTest N` = 試合 N 秒で B を押して開き、↓ で送り、Enter でセットする。
//   リグが立てるのは「キーが押された」の旗だけで、処理は製品と同じ 1 本を通る。
static float GXGearStoreTest = 0.f;
static FAutoConsoleVariableRef CVarXGearStoreTest(
	TEXT("xgear.StoreTest"), GXGearStoreTest,
	TEXT("v90: 指定秒にストアを開き、↓×2 → Enter でセットする（無人検証）"), ECVF_Cheat);

// 🔴 v113 / docs/65 §1.2: **増加耐性の検査は合成データで行う**
//   （実件数 8 での合格は、増えたときの保証にならない）。
//   `xgear.StoreSynthN 16` = ストアの 3 つの一覧（段 / キルストリーク / 機体）を
//   **16 件あるものとして**描く。実データは巻いて（index % 実件数）使う。
//   🔴 これはレイアウトへ渡す**件数だけ**を差し替えるもので、registry・経済には触らない。
static int32 GXGearStoreSynthN = 0;
static FAutoConsoleVariableRef CVarXGearStoreSynthN(
	TEXT("xgear.StoreSynthN"), GXGearStoreSynthN,
	TEXT("v113: ストアの一覧を N 件として描く（0=実件数 / 16・32 = 増加耐性の検査）"), ECVF_Cheat);
int32 XGearStoreSynthN() { return FMath::Clamp(GXGearStoreSynthN, 0, 256); }

// 🔴 v113 / docs/65 §2.1 の**陰性対照**（既定 0 = 製品値 = 全て 2pt）。
//   「コストが中身に付いて動く」「4pt を足せる構造になっている」は、
//   実際に 4pt を 1 件通して測らないと示せない（docs/56 §3-D = 対象 0 件の ✅ を作らない）。
//   1 = 最上段の**中身**だけ 4pt として扱う。🔴 製品のバランスは動かさない。
static int32 GXGearKsCostProbe = 0;
static FAutoConsoleVariableRef CVarXGearKsCostProbe(
	TEXT("xgear.KsCostProbe"), GXGearKsCostProbe,
	TEXT("v113: 検査専用 — 中身 6（這い寄る鎖）だけ 4pt として扱う（0=製品値）"), ECVF_Cheat);

static float GXGearHoardLitMul = 1.f;
static FAutoConsoleVariableRef CVarXGearHoardLitMul(
	TEXT("xgear.HoardLitMul"), GXGearHoardLitMul,
	TEXT("v78 §2: 溜め込みライトの倍率（床の A/B 用・1=v77 / 0=消灯）"), ECVF_Cheat);

static float GXGearKsPtGive = 0.f;
static FAutoConsoleVariableRef CVarXGearKsPtGive(
	TEXT("xgear.KsPtGive"), GXGearKsPtGive,
	TEXT("v77: この pt を自機へ付与（押すたびに 1 回・0 で無効）"), ECVF_Cheat);

// 🔴 v82 §3 検証: セントリーガンを即時発動（実走・無人ランの両方で使う）
// 🔴 v84 §2 検証リグ: **照準を標的へ向けた状態**を作る（射撃入力は一切与えない）。
//   v83 の「35 発で 0 件」は**弾の問題ではなく照準の問題**だった
//   （bot は機体前方を狙っており、そもそも的を狙っていなかった）。
//   セントリーの効果は「**狙っている対象に当たるか**」で測るので、
//   狙いだけを作って**セントリーに撃たせる**（自動照準を実装したのではない = リグである）。
//     1 = 最寄りのバルーン / 2 = 最寄りの空中アイテム
// 🔴 v123 / docs/66 §4 の検証リグ: 実時刻で**確認部屋のボタンを順に押す**。
//   経路は製品と同一（ホバーを置いて左クリック相当の旗を立てる）= docs/39 §0a。
//   目的 = 「7 種すべてが**押して出る**」を無人ランで機械証明すること。
// 🔴 v123 の**陰性対照**（docs/56「検査が「無い」と言えることを示す」）:
//   1 にすると確認部屋の前提付与をやめる。→ マッシュは保持物が無いので出ず、
//   観測量プローブが 🔴 を出すはず。これが出なければプローブは**常に合格する**計器。
//   由来 = v123 の初回実走で**実際にこの取り違えが起きた**（「発動」と記録されたが何も出ていない）。
// 🔴 v123 / docs/66 §4: **実データで 8 種目を 1 件足す**（既定 0 = 製品は 7 種のまま）。
//   合成件数（StoreSynthN）との違い = こちらは registry・名前・説明・意匠・発火の
//   **全経路**を本物として通る。v116 が GEAR_09 で踏んだのと同じ検査。
static int32 GXGearKsKind8 = 0;
static FAutoConsoleVariableRef CVarXGearKsKind8(
	TEXT("xgear.KsKind8"), GXGearKsKind8,
	TEXT("v123/docs66 §4: 実データで 8 種目を足す（0=製品の 7 種 / 1=8 種で増加耐性を測る）"),
	ECVF_Cheat);

int32 XGearKsKind8Enabled() { return GXGearKsKind8; }

// 🔴 v124 / docs/66 §5.2: **旋回時に機体を傾ける**レバー（既定 0 = 挙動は従来どおり）。
//   測った結果 =「旋回中に傾いた標本 1/22（それも薙ぎ払いの傾き）/ 直進中 0/26」
//   = **舵では一切傾かない**ことを確認した。カメラのドリフトバンクも旋回では出ない。
//   これは新 2 機だけでなく**全 9 機**の性質。
//   🔴 ただし「傾けるべきか」は手触りの裁定（F 群 = Ric の領土）なので**既定は 0**。
//      確認部屋で `xgear.GearBank 12` のように振って比べられる形にしてある。
// 🔴 v131 §1 裁定（Ric / docs/67 §1）: **旋回の傾きを撤廃**（既定 12 → **0**）。
//   理由 = **語彙の共有**。日常（旋回）と例外（被弾）が同じ挙動を使うと、
//   どちらの意味も運べない。v125 の実走で「挙動への不安」を生んだ。
//   → 以後、**機体が揺れたら「何かを喰らった」を意味する**（docs/67 §1）。
//   🔴 機構は残す（cvar で復活可）。`xgear.GearBank 12` で v125〜v130 の挙動へ戻せる。
//   ⚪ **薙ぎ払いの傾き（BLADE_LungeRollDeg 22°）は別物なので壊さない。**
//      あれは「自分が振った」であって被弾ではない（v125 の陰性対照で 11.66° が生きていた）。
static float GXGearGearBank = 0.f;
static FAutoConsoleVariableRef CVarXGearGearBank(
	TEXT("xgear.GearBank"), GXGearGearBank,
	TEXT("v131/docs67 §1: 旋回時に機体を傾ける最大角[度]（**既定 0 = 撤廃** / 12 で v125 の挙動）"),
	ECVF_Cheat);

static int32 GXGearPracNoGrant = 0;
static FAutoConsoleVariableRef CVarXGearPracNoGrant(
	TEXT("xgear.PracNoGrant"), GXGearPracNoGrant,
	TEXT("v123 陰性対照: 1=確認部屋の前提付与をしない（マッシュが出ないことを検出できるか）"),
	ECVF_Cheat);

static float GXGearPracTest = 0.f;
static FAutoConsoleVariableRef CVarXGearPracTest(
	TEXT("xgear.PracTest"), GXGearPracTest,
	TEXT("v123/docs66 §4: 確認部屋のボタンを順に押す検証リグ（開始時刻[s]・0=無効）"));

static int32 GXGearSentryAimTest = 0;
static FAutoConsoleVariableRef CVarXGearSentryAimTest(
	TEXT("xgear.SentryAimTest"), GXGearSentryAimTest,
	TEXT("v84 §2 検証: 照準を 1=バルーン / 2=空中アイテム へ向ける（射撃入力なし）"), ECVF_Cheat);

// 🔴 v84 §2: 時刻指定の発動。`SentryNow` は t≈0 で消費されるが、
//   その時点では**空中アイテムがまだ湧いていない**ため的が無かった（実測）。
static float GXGearSentryAt = 0.f;
static FAutoConsoleVariableRef CVarXGearSentryAt(
	TEXT("xgear.SentryAt"), GXGearSentryAt,
	TEXT("v84: この秒にセントリーを発動（0=無効）"), ECVF_Cheat);

static int32 GXGearSentryNow = 0;
static FAutoConsoleVariableRef CVarXGearSentryNow(
	TEXT("xgear.SentryNow"), GXGearSentryNow,
	TEXT("v82: 1 = 今すぐセントリーガンを発動（自機のみ・押すたびに 1 回）"), ECVF_Cheat);

// 🔴 v106 検証リグ: 段を製品経路で撃つ（1 始まり / 0 = 無効）
// 🔴 v108 §2 検証リグ: 全 bot の profile を固定（-1 = 無効 = 従来の巡回）
// 🔴 v108 §2 検証リグ: 実行中に全機の profile を適用し直す（-1 = 無効）
static int32 GXGearProfileNow = -1;
static FAutoConsoleVariableRef CVarXGearProfileNow(
	TEXT("xgear.ProfileNow"), GXGearProfileNow,
	TEXT("v108: 全機へ profile を適用し直す（0 始まり / -1 = 無効）。7 = SIEGE"), ECVF_Cheat);

int32 GXGearPinProfile = -1;
static FAutoConsoleVariableRef CVarXGearPinProfile(
	TEXT("xgear.PinProfile"), GXGearPinProfile,
	TEXT("v108: 全 bot の機体 profile を固定（0 始まり / -1 = 無効）。7 = SIEGE"), ECVF_Cheat);

static int32 GXGearTierNow = 0;
static FAutoConsoleVariableRef CVarXGearTierNow(
	TEXT("xgear.TierNow"), GXGearTierNow,
	TEXT("v106: 段 N（1 始まり）を TryFireTier で発射。7 = 這い寄る鎖"), ECVF_Cheat);
static int32 GXGearKsNow = 0;
static FAutoConsoleVariableRef CVarXGearKsNow(
	TEXT("xgear.KsNow"), GXGearKsNow,
	TEXT("v76: 1 = 今すぐ装備中のキルストリークを発動（自機のみ・押すたびに 1 回）"), ECVF_Cheat);

static float GXGearWhatIsThat = 0.f;
static FAutoConsoleVariableRef CVarXGearWhatIsThat(
	TEXT("xgear.WhatIsThat"), GXGearWhatIsThat,
	TEXT("v42 §0: この秒にカーソル→ライントレースで当たったアクタを同定ログ + 前方大型アクタ列挙。0=無効"),
	ECVF_Cheat);
// 🔴 緊急診断（v42.2）: 球体の再同定。WhatIsThat の欠陥（trace 依存 = 非コリジョン発光を取り逃す /
//   >3m フィルタ = ブルームで大きく見える小メッシュを外す）を是正。**サイズ・形状で絞らず**前方の
//   可視メッシュ/点光を**全列挙 + 画面投影**し、球体の画面位置に何が投影されるかで同定する。
//   AXGearOrb も**無条件**に全列挙（census を Cone のみに狭めた過ちの是正）。> 0 の秒に 1 回発火。
static float GXGearBallHunt = 0.f;
static FAutoConsoleVariableRef CVarXGearBallHunt(
	TEXT("xgear.BallHunt"), GXGearBallHunt,
	TEXT("緊急診断: この秒に球体を再同定（全 orb 列挙 + 前方可視プリミティブを画面投影・サイズ無関係）。0=無効"),
	ECVF_Cheat);
// 🔴 緊急診断（v42.2）: 定点 360° スイープ。roaming は hitch 感応で構図が再現しないと判明したので、
//   この秒に自機を**その場に固定**し、視点 yaw を 30°/s で回す（AutoPilot 0 併用）。ショット毎秒 + BallHunt 毎秒で
//   全方位を確定的に走査 → 球体がどの方位に居ても撮れる。地上/空の並進視差は別途 2 定点で。
static float GXGearSpinScan = 0.f;
static FAutoConsoleVariableRef CVarXGearSpinScan(
	TEXT("xgear.SpinScan"), GXGearSpinScan,
	TEXT("緊急診断: この秒から自機を定点固定し視点を 30°/s で回す（360°スイープ）。0=無効"),
	ECVF_Cheat);
// v37 診断リグ（不具合40）: 上空射撃の即時破片 — 推測禁止の切り分け（何に当たっているか）
static float GXGearElevShotDiag = 0.f;
static FAutoConsoleVariableRef CVarXGearElevShotDiag(
	TEXT("xgear.ElevShotDiag"), GXGearElevShotDiag,
	TEXT("v37 診断: この秒に発火（カーソル上端 6 連射 → レイ pitch vs 実弾道 pitch + 着弾ログ。0=無効）"),
	ECVF_Cheat);
// v37 実写リグ: turf 前方射出と semtex 放物線を同画角で連続射出（docs/35 §4b の差別化実写）
static float GXGearTrajDiag = 0.f;
static FAutoConsoleVariableRef CVarXGearTrajDiag(
	TEXT("xgear.TrajDiag"), GXGearTrajDiag,
	TEXT("v37 実写: この秒に turf 前方射出 → +2.5s に semtex 25m 投擲（軌道差別化の実写。0=無効）"),
	ECVF_Cheat);
// v35 PE バウンスの検証カウンタ（docs/36 §4 = 貫通 0 の機械証明。分母 = 反発数）
static int32 GXGearMobBounceN = 0;
static int32 GXGearMobPenetrationN = 0;

// v35 §6 二車線成長（docs/36 §6。既定 0 = 現行「オーブが進化の唯一の経路」。Ric の一言で切替）
static int32 GXGearCaptureEvoLane = 0;
static FAutoConsoleVariableRef CVarXGearCaptureEvoLane(
	TEXT("xgear.CaptureEvoLane"), GXGearCaptureEvoLane,
	TEXT("v35 §6: 1 = 車線A（捕獲の累積が進化を補助）を有効化。既定 0 = 現行維持"), ECVF_Cheat);

// ---- v35 evo スケーリング（docs/36 §5）: data/evo_combat.txt が単一真実源 ----
// 形式: evo | mag_mult | auto_fire | net_size_m | item_slot（将来枠・列のみ = 実装しない）
namespace XGearEvoCombat
{
struct FRow
{
	float MagMult = 1.f;     // 弾倉倍率（+40%/+80% = RPM 単価を 1/mult に）
	bool bAutoFire = false;  // evo3 のみ押しっぱなし自動連射
	float NetSizeM = 2.2f;   // 捕獲ネットの上限[m]
};
const FRow& Row(int32 Evo)
{
	static bool bLoaded = false;
	static FRow Rows[3];
	if (!bLoaded)
	{
		bLoaded = true;
		Rows[0] = {1.0f, false, XGearTuning::NET_SizeEvo1M};
		Rows[1] = {1.4f, false, XGearTuning::NET_SizeEvo2M};
		Rows[2] = {1.8f, true, XGearTuning::NET_SizeEvo3M};
		const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/evo_combat.txt");
		FString Text;
		int32 NRead = 0;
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
				if (F.Num() >= 4)
				{
					const int32 E = FCString::Atoi(*F[0].TrimStartAndEnd());
					if (E >= 1 && E <= 3)
					{
						Rows[E - 1].MagMult = FCString::Atof(*F[1].TrimStartAndEnd());
						Rows[E - 1].bAutoFire = FCString::Atoi(*F[2].TrimStartAndEnd()) != 0;
						Rows[E - 1].NetSizeM = FCString::Atof(*F[3].TrimStartAndEnd());
						++NRead;
					}
				}
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[NET] evo_combat registry %s: evo1(弾倉×%.2f 自動%d 網%.1fm) / "
		            "evo2(×%.2f %d %.1fm) / evo3(×%.2f %d %.1fm)"),
		       NRead > 0 ? TEXT("OK") : TEXT("なし → CFG 既定で続行"),
		       Rows[0].MagMult, Rows[0].bAutoFire ? 1 : 0, Rows[0].NetSizeM,
		       Rows[1].MagMult, Rows[1].bAutoFire ? 1 : 0, Rows[1].NetSizeM,
		       Rows[2].MagMult, Rows[2].bAutoFire ? 1 : 0, Rows[2].NetSizeM);
	}
	return Rows[FMath::Clamp(Evo, 1, 3) - 1];
}
}   // namespace XGearEvoCombat

// ---- 🔴 v40 §2 機体トレードオフ profile（docs/40 §2）: 合計 = 全機体同一・配分だけ違う ----
//   FProfile の宣言は XGearPawn.h（HUD からも読むため）。ここは実装（registry ロード）のみ。
namespace XGearProfiles
{
const TArray<FProfile>& All()
{
	static bool bLoaded = false;
	static TArray<FProfile> Rows;
	if (!bLoaded)
	{
		bLoaded = true;
		const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/gear_profiles.txt");
		FString Text;
		int32 NBad = 0;
		if (FFileHelper::LoadFileToString(Text, *Path))
		{
			TArray<FString> Lines;
			Text.ParseIntoArrayLines(Lines);
			for (const FString& Raw : Lines)
			{
				FString L = Raw.TrimStartAndEnd();
				if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
				TArray<FString> F;
				L.ParseIntoArray(F, TEXT("|"));
				if (F.Num() >= 5)
				{
					FProfile P;
					P.Id = F[0].TrimStartAndEnd();
					P.Name = F[1].TrimStartAndEnd();
					P.Speed = FMath::Clamp(FCString::Atoi(*F[2].TrimStartAndEnd()), 1, 5);
					P.Net = FMath::Clamp(FCString::Atoi(*F[3].TrimStartAndEnd()), 1, 5);
					P.Shot = FMath::Clamp(FCString::Atoi(*F[4].TrimStartAndEnd()), 1, 5);
					if (F.Num() >= 6) { P.Desc = F[5].TrimStartAndEnd(); }   // v41 §3b: 一行説明
					if (F.Num() >= 7) { P.Image = F[6].TrimStartAndEnd(); } // v42 §2: ヒーロー画像キー
					// 🔴 合計 = 9 の機械検証（合計が違う = 蓄積で序列が決まる = 原則1 違反）
					if (P.Speed + P.Net + P.Shot != 9)
					{
						++NBad;
						UE_LOG(LogTemp, Error,
						       TEXT("[PROFILE] 🔴 %s 合計 %d ≠ 9（%d/%d/%d）— 配分の公平性違反"),
						       *P.Id, P.Speed + P.Net + P.Shot, P.Speed, P.Net, P.Shot);
					}
					Rows.Add(P);
				}
			}
		}
		if (Rows.Num() == 0)
		{
			Rows.Add(FProfile());   // fallback = バランス
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PROFILE] registry %d 機体（合計 9 違反 %d 件・0 が条件）: 例 %s(%d/%d/%d)"),
		       Rows.Num(), NBad, *Rows[0].Name, Rows[0].Speed, Rows[0].Net, Rows[0].Shot);
	}
	return Rows;
}
const FProfile& Get(int32 Idx)
{
	const TArray<FProfile>& R = All();
	return R[FMath::Clamp(Idx, 0, R.Num() - 1)];
}
int32 Num() { return All().Num(); }
}   // namespace XGearProfiles

static TAutoConsoleVariable<FString> CVarXGearStealthKey(
	TEXT("xgear.StealthKey"), TEXT("C"),
	TEXT("A-1 消灯走行のキー名（例 C / X / F）。リマップ用"));
// v32 §6 フレア（docs/32。キーは未使用枠 F を既定に選定 — 使用済み = WASD/Shift/Ctrl/Space/
// Q/E/B/V/R/C/G/マウス左右。裁定は一言で変更可）
static TAutoConsoleVariable<FString> CVarXGearFlareKey(
	TEXT("xgear.FlareKey"), TEXT("F"),
	TEXT("v32 フレア（偽の光）の射出キー。リマップ用（既定 F = 未使用枠）"));
// フレア連携リグ: この秒に自機を 消灯 → フレア の順で強制発火（「自分は消え、偽者が走る」の無人実証）
static float GXGearFlareTest = 0.f;
static FAutoConsoleVariableRef CVarXGearFlareTest(
	TEXT("xgear.FlareTest"), GXGearFlareTest,
	TEXT("rig only: force stealth→flare at this session second (0=off)"), ECVF_Cheat);
// 🔴 不具合27 の**陰性対照**: 退行を意図的に再現して「検出器が検出できるか」を検査する。
//    検出器を作っただけでは「検出できること」の証明にならない（silent pass の親戚）。
//    既定 0 = 通常挙動には一切影響しない。
static int32 GXGearSimulateProxyRegression = 0;
static FAutoConsoleVariableRef CVarXGearSimProxy(
	TEXT("xgear.SimulateProxyRegression"), GXGearSimulateProxyRegression,
	TEXT("1 = 機体メッシュの適用を止めて初期プロキシのままにする（退行検知の陰性対照。既定 0）"));

static int32 GXGearStealth = 1;
static FAutoConsoleVariableRef CVarXGearStealth(
	TEXT("xgear.Stealth"), GXGearStealth, TEXT("A-1 消灯走行の有効/無効（既定 1）"));
static float GXGearStealthTest = 0.f;
static FAutoConsoleVariableRef CVarXGearStealthTest(
	TEXT("xgear.StealthTest"), GXGearStealthTest,
	TEXT("無人検証リグ: この実秒に自機の消灯を強制発動する（0 = 無効）"));

static int32 GXGearHeadlight = 1;
static FAutoConsoleVariableRef CVarXGearHeadlight(
	TEXT("xgear.Headlight"), GXGearHeadlight,
	TEXT("1 = machine headlights on (player strong / enemies+PE weak). rig compares collisions on/off"));
bool XGearHeadlightOn() { return GXGearHeadlight != 0; }

XGEAR5_API bool XGearMatchV43();   // v43 三幕（XGearF1GameMode.cpp / docs/43）

// 🔴 v42.2 BallFix（球体是正 A+B / Ric 承認）: 前照灯ブルームの段階抑制。0=OFF(v42.1 完全復帰)/1弱/2中(既定)/3強。
//   `xgear.BallFix 0` で前照灯・光条・ブルームすべて v42.1 相当へ即戻し（不合格時のロールバック要件）。
static int32 GXGearBallFix = XGearTuning::BALLFIX_Default;
static FAutoConsoleVariableRef CVarXGearBallFix(
	TEXT("xgear.BallFix"), GXGearBallFix,
	TEXT("球体是正 A+B: 0=OFF(v42.1完全復帰) / 1=弱 / 2=中(既定) / 3=強。前照灯強度↓+コーン絞りで路面照度維持+光条↓+ブルーム↓"),
	ECVF_Default);
// 🔴 v71 / docs/62 §4（C-24 根治）: HUD と得点者判定が**同じ機体**を指すための唯一の入口。
//   ここを通さずに `IsPlayerControlled()` 等で各自が判定すると、
//   「バナーは立っているのに HUD は別の機体を描いている」が再発する（docs/56 類型A）。
// 🔴 v71 / docs/62 §1: キルストリーク装備枠。
//   §1.3 初期装備 = 4WayGun / 解放 = 狐（追尾）・不死鳥（索敵）。
//   解放状況の保存は docs/53 §2 待ちなので、本版は **全解放（CFG）**で運用する。
static int32 GXGearKsAllUnlocked = 1;
static FAutoConsoleVariableRef CVarXGearKsAllUnlocked(
	TEXT("xgear.KsAllUnlocked"), GXGearKsAllUnlocked,
	TEXT("v71 docs/62 §1.3: 1=全解放（保存未実装の間の既定）/ 0=初期装備のみ"), ECVF_Cheat);
// 自機の装備（機体選択画面から選ぶ。-1 = 推奨に従う）
static int32 GXGearKsEquip = -1;
static FAutoConsoleVariableRef CVarXGearKsEquip(
	TEXT("xgear.KsEquip"), GXGearKsEquip,
	TEXT("v71 docs/62 §1: 自機の装備 0=4WayGun 1=Foxhound 2=Phoenix / -1=推奨"), ECVF_Cheat);

// 🔴 §1.4 推奨（**強制ではない**。個性の示唆）。profile の Id で引く。
//   docs/62 §1.4（**v72 でディレクター裁定により実在名へ訂正済み**）:
//     SCOUT・SPRINTER → 不死鳥（索敵） / WARDEN・BALANCE → 狐（追尾）
//     GUNNER・RANGER  → 4WayGun（面制圧）
int32 GXGearKsAllUnlockedRef() { return GXGearKsAllUnlocked; }
int32 GXGearKsEquipRef() { return GXGearKsEquip; }
int32 XGearKsRecommendFor(const FString& ProfileId)
{
	if (ProfileId.Contains(TEXT("SCOUT")) || ProfileId.Contains(TEXT("SPRINTER"))) { return 2; }
	if (ProfileId.Contains(TEXT("WARDEN")) || ProfileId.Contains(TEXT("BALANCE")))  { return 1; }
	return 0;   // GUNNER・RANGER
}
// 🔴 v77 §3.1: 段に載るものの名前（0=ブレード 1=マッシュ 2=4WayGun 3=狐 4=不死鳥）
// 🔴 v92 / docs/64 §4(b): **名前とコストだけにしない**。何が起きるかを 1 行で。
//   語は docs/60・62・63 の原文から採る（CC が言い換えない = docs/56 §3-K）。
// 🔴 v123 / docs/66 §4: キルストリーク種別の**実効件数の単一真実源**。
//   `XGearKsKindNEff()`（=7）を直に読んでいた箇所を全部ここへ寄せる。
//   こうしないと「8 種目を足したのに、ある画面だけ 7 で回って落ちる」が起きる
//   （v111 の `Min(7, ...)` と同型 = 件数を 2 箇所で持つと必ず片方が古くなる）。
int32 XGearKsKindNEff()
{
	extern int32 XGearKsKind8Enabled();
	// 🔴 v140: 亜空間をここから**外した**。v137 で種別 8 に足したため、
	//   確認部屋だけに置きたいものが**ストアにも出ていた**（経済の品目ではない）。
	//   → 確認部屋の品目は `XGearPracItemN()`（別の登録簿）が持つ。
	return XGearKsKind8Enabled() ? 8 : V113::KsKindN;
}

// ══════════ 🔴 v140 / docs/66 §4: 確認部屋の**品目**登録簿 ══════════
// 🔴 キルストリーク種別（= 経済に属し、ストアに並び、pt を持つ）とは**別の登録簿**。
//   v137 で亜空間を種別 8 として足したところ、**ストアにも並んでしまった**。
//   王の刻の要素（宝珠・ルナ）や中ボスは「買うもの」ではないので、
//   種別の列に混ぜると**登録簿の意味が壊れる**（件数を 1 つの数で持てなくなる）。
// 🔴 docs/65 §1.2「件数を決め打ちしない」: 部屋の件数は **種別数 + 追加品目数**で、
//   どちらが増えても列は同じ式で伸びる（固定 px も固定件数も置かない）。
const TCHAR* XGearKsTierName(int32 K);   // 下で定義（登録簿がこの上にあるため前方宣言）
const TCHAR* XGearKsTierDesc(int32 K);

// 🔴 v143 §3: **王の宝珠を外した**（ぼんぼり削除で実体が出なくなったため）。
//   撤廃した物を「出ているか」で測り続けると、永久に落ちる検査になる（docs/56 §5.9）。
//   生成器が実際に ❌ を出して教えてくれた（確認部屋のボタン: 🔴 王の宝珠）。
// 🔴 v168 §1（Ric 要望）: **判定コンソール**。溜まっている判定を、
//   確認部屋のボタンだけで下せるようにする（本試合を 6 分回さなくてよい）。
//   🔴 件数はここが返す値が真実。UI は登録簿から導くので固定 px もべた書きも無い。
// ══════ 🔴 v173: EVO 候補の登録簿（確認部屋のチェンジボタンが読む）══════
//   🔴 件数をべた書きしない。`data/evo_models.txt` の行数が真実。
//      採用行（そのまま）と候補行（`#` 付き）の**両方**を読む —
//      候補を見られなければ選べない（Ric 裁定）。
struct FXGearEvoCand
{
	FString Color, File;
	int32 Stage = 1;
	bool bAdopted = false;
};
const TArray<FXGearEvoCand>& XGearEvoCands()
{
	static TArray<FXGearEvoCand> Rows;
	static bool bLoaded = false;
	if (!bLoaded)
	{
		bLoaded = true;
		TArray<FString> Lines;
		const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/evo_models.txt");
		if (FFileHelper::LoadFileToStringArray(Lines, *Path))
		{
			for (FString L : Lines)
			{
				L = L.TrimStartAndEnd();
				const bool bCand = L.StartsWith(TEXT("#")) && L.Contains(TEXT("|"));
				if (bCand) { L = L.RightChop(1).TrimStart(); }
				else if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
				TArray<FString> F;
				L.ParseIntoArray(F, TEXT("|"), false);
				if (F.Num() < 3 || !F[2].TrimStartAndEnd().EndsWith(TEXT(".glb"))) { continue; }
				FXGearEvoCand C;
				C.Color = F[0].TrimStartAndEnd();
				C.Stage = FCString::Atoi(*F[1].TrimStartAndEnd());
				C.File = F[2].TrimStartAndEnd();
				C.bAdopted = !bCand;
				Rows.Add(C);
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[EVO-CAND] 登録簿を読んだ: **%d 件**（採用 %d / 候補 %d）"),
		       Rows.Num(),
		       [&] { int32 n = 0; for (const auto& R : Rows) { if (R.bAdopted) ++n; } return n; }(),
		       [&] { int32 n = 0; for (const auto& R : Rows) { if (!R.bAdopted) ++n; } return n; }());
	}
	return Rows;
}
int32 XGearEvoCandN() { return XGearEvoCands().Num(); }

// ══════ 🔴 v185 §1: **段の入れ替え**（INSPECT から登録簿へ書き戻す）══════
//   Ric:「段の入れ替え: INSPECT で段 1/2/3 の割当を変えられること。登録簿に書き戻す」
//   🔴 真実源は登録簿のまま。コンソールは**登録簿を書き換える**のであって、
//      別の場所に順番を覚えない（§5.28）。
//   規則（単純・可逆）:
//     ① 指定の色の **段 N の採用行**を、選んだファイルへ差し替える
//     ② それまで段 N だったファイルは **候補行（# 付き）へ降ろす**（消さない）
//     ③ 選んだファイルが候補行に居たら、その候補行は取り除く（二重に出さない）
//   🔴 書き戻し先は Content のコピー（ゲームが読む実体）。
//      `xgear_ready.py` が **Content の方が新しければ data/ へ戻す**（loud）。
bool XGearEvoAssignStage(const FString& FileName, int32 Stage, FString& OutWhy)
{
	Stage = FMath::Clamp(Stage, 1, 3);
	// ══════ 🔴 v186 §3: 書き戻しは **data/ へ**（流れを一方向にする）══════
	//   v185 は Content のコピーへ書いていた。Content は ready が data/ から**生成**するので、
	//   そこへ書くと「生成物を編集して、次の生成で消える」= 真実源が 2 つになる（§5.28）。
	//   → 書き戻し先は**リポジトリの data/**。Content は常に data/ から作られる。
	//   🔴 リポジトリの場所は cvar（環境が変わっても追える / 既定は現行の作業場所）。
	extern FString GXGearRepoDir;
	const FString Path = GXGearRepoDir / TEXT("data/evo_models.txt");
	TArray<FString> Lines;
	if (!FFileHelper::LoadFileToStringArray(Lines, *Path))
	{
		OutWhy = TEXT("登録簿が読めない");
		return false;
	}
	// 選んだファイルの色を調べる（登録簿の行から）
	FString Color;
	for (const FString& L0 : Lines)
	{
		FString L = L0.TrimStartAndEnd();
		if (L.StartsWith(TEXT("#"))) { L = L.RightChop(1).TrimStart(); }
		TArray<FString> F;
		L.ParseIntoArray(F, TEXT("|"), false);
		if (F.Num() >= 3 && F[2].TrimStartAndEnd() == FileName) { Color = F[0].TrimStartAndEnd(); break; }
	}
	if (Color.IsEmpty()) { OutWhy = TEXT("登録簿に無いファイル"); return false; }

	FString Demoted;
	TArray<FString> Out;
	bool bPlaced = false;
	for (const FString& Raw : Lines)
	{
		const FString T = Raw.TrimStartAndEnd();
		const bool bCand = T.StartsWith(TEXT("#")) && T.Contains(TEXT("|"));
		FString Body = bCand ? T.RightChop(1).TrimStart() : T;
		TArray<FString> F;
		Body.ParseIntoArray(F, TEXT("|"), false);
		const bool bRow = (F.Num() >= 3 && F[2].TrimStartAndEnd().EndsWith(TEXT(".glb")));
		if (!bRow) { Out.Add(Raw); continue; }
		const FString C = F[0].TrimStartAndEnd();
		const int32 St = FCString::Atoi(*F[1].TrimStartAndEnd());
		const FString Fn = F[2].TrimStartAndEnd();
		const FString Note = (F.Num() > 3) ? F[3] : FString();
		if (!bCand && C == Color && St == Stage)
		{
			// ① ここを選んだファイルへ差し替え、② 元の住人は候補へ降ろす
			Demoted = Fn;
			Out.Add(FString::Printf(TEXT("%s|%d|%s|🔴 v185 INSPECT で段%d へ割当"),
			                        *Color, Stage, *FileName, Stage));
			if (Fn != FileName)
			{
				Out.Add(FString::Printf(TEXT("#%s|%d|%s|⚪ v185 INSPECT で段%d から降ろした（消していない）"),
				                        *Color, St, *Fn, Stage));
			}
			bPlaced = true;
			continue;
		}
		if (bCand && Fn == FileName)
		{
			continue;   // ③ 候補行は取り除く（採用行として上に出たので二重にしない）
		}
		// ④ 🔴 **同じファイルが他の段にも居たら降ろす**（1 つのファイルが 2 つの段を占めない）。
		//   実走して分かった: ③ だけだと leviathan2 が段1 と段2 の両方に出た。
		//   構造を読んだだけでは気づけず、**1 回通して**初めて見えた。
		if (!bCand && C == Color && Fn == FileName)
		{
			Out.Add(FString::Printf(
				TEXT("#%s|%d|%s|⚪ v187 段%d へ移したので元の段%d から降ろした（消していない）"),
				*Color, St, *Fn, Stage, St));
			continue;
		}
		Out.Add(Raw);
	}
	if (!bPlaced) { OutWhy = TEXT("その色の採用行（段）が見つからない"); return false; }
	// 🔴 v187 §3: **UTF-8 を強制する**。
	//   既定の `SaveStringArrayToFile` は **UTF-16LE + BOM** で書く。
	//   実走したら登録簿が UTF-16 になり、UTF-8 で読む Python 側の道具が
	//   1 行も読めなくなった（= 真実源が壊れた）。
	//   🔴 「構造で一方向」と書いていただけでは気づけなかった。走らせて分かった。
	if (!FFileHelper::SaveStringArrayToFile(
			Out, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
	{
		OutWhy = TEXT("登録簿に書けない");
		return false;
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[EVO-STAGE] 登録簿（**data/**）を書き戻した: %s を **段%d** へ"
	            "（色 %s / 降ろした %s）｜ %s"
	            " ｜ 🔴 Content は次の ready が data/ から作り直す（流れは一方向）"),
	       *FileName, Stage, *Color,
	       Demoted.IsEmpty() ? TEXT("なし") : *Demoted, *Path);
	return true;
}

// ══════ 🔴 v179 §2b: 「取り込まれているか」を**引く口を 1 本**にする ══════
//   Ric が infinity のボタンを押して**何も起きなかった**。ログには
//   「uasset が無い」と出ていたが、**画面には何も出ていなかった**。
//   黙って終わる経路は、この企画で何度も時間を溶かしている（docs/13 §12）。
//   → ラベル・押下時の表示・probe の 3 つが**同じ 1 本**を見る。
//   🔴 キャッシュする（毎フレーム UObjectLibrary を走らせない）。
//      ただし**取り込みはランタイム中に増えない**ので、キャッシュで取りこぼさない。
UStaticMesh* XGearEvoFindMesh(const FString& FileName)
{
	FString Key = FileName;
	Key.RemoveFromEnd(TEXT(".glb"));
	Key = Key.ToUpper().Replace(TEXT("-"), TEXT("_"));
	static TMap<FString, TWeakObjectPtr<UStaticMesh>> Cache;
	static TSet<FString> Missing;
	if (Missing.Contains(Key)) { return nullptr; }
	if (TWeakObjectPtr<UStaticMesh>* Hit = Cache.Find(Key))
	{
		if (Hit->IsValid()) { return Hit->Get(); }
	}
	UStaticMesh* M = nullptr;
	// 🔴 v174: 名前で当てない。フォルダを列挙して StaticMesh を拾う
	//   （取り込み名は glb 側が決めるので、決め打つと綴り違いで黙って外れる）。
	const FString Dir = FString::Printf(TEXT("/Game/XGear/AI/%s"), *Key);
	if (UObjectLibrary* Lib = UObjectLibrary::CreateLibrary(
			UStaticMesh::StaticClass(), false, true))
	{
		Lib->AddToRoot();
		Lib->LoadAssetDataFromPath(Dir);
		TArray<FAssetData> Found;
		Lib->GetAssetDataList(Found);
		if (Found.Num() > 0) { M = Cast<UStaticMesh>(Found[0].GetAsset()); }
		Lib->RemoveFromRoot();
	}
	if (M) { Cache.Add(Key, M); } else { Missing.Add(Key); }
	return M;
}
bool XGearEvoCandImported(int32 i)
{
	return XGearEvoCands().IsValidIndex(i)
	       && XGearEvoFindMesh(XGearEvoCands()[i].File) != nullptr;
}

// ══════════ 🔴 v181: モデルの**出所台帳**（docs/68 §0b）══════════
//   Ric: 「そもそも参照先フォルダパスから呼び出しているかもわからない」
//   → 画面に「**何を見ているか**」を出すための読み口。
//   🔴 真実源を二重に持たない（§5.28）: 台帳は `tools/xgear_model_provenance.py` が
//      **登録簿から毎回作り直す**。ここは読むだけで、C++ に出所をべた書きしない。
const FXGearProv& XGearProvOf(const FString& FileName)
{
	static TMap<FString, FXGearProv> Map;
	static FXGearProv Empty;
	static bool bLoaded = false;
	if (!bLoaded)
	{
		bLoaded = true;
		// 🔴 形式は他の登録簿と同じ**パイプ区切り**（JSON にすると Json モジュール依存が増え、
		//   実際にリンクで落ちた）。在る形式に合わせる = §5.32。
		TArray<FString> Lines;
		const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/model_provenance.txt");
		if (!FFileHelper::LoadFileToStringArray(Lines, *Path))
		{
			// 🔴 黙って空で続けない。出所が出せないことを言う（docs/13 §12）
			UE_LOG(LogTemp, Warning,
			       TEXT("[PROV] 🔴 出所台帳が無い: %s"
			            " — `py -3 tools/xgear_model_provenance.py` を回すこと。"
			            "**出所は「不明」と表示する**（黙って空欄にしない）"), *Path);
			return Empty;
		}
		for (const FString& Raw : Lines)
		{
			const FString L = Raw.TrimStartAndEnd();
			if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
			TArray<FString> F;
			L.ParseIntoArray(F, TEXT("|"), false);
			if (F.Num() < 11) { continue; }
			FXGearProv P;
			P.Key          = F[0].TrimStartAndEnd();
			P.File         = F[1].TrimStartAndEnd();
			P.bAdopted     = F[2].TrimStartAndEnd() == TEXT("1");
			P.Stage        = FCString::Atod(*F[3]);
			P.Tris         = FCString::Atod(*F[4]);
			P.Verts        = FCString::Atod(*F[5]);
			P.SourceSha    = F[6].TrimStartAndEnd();
			P.ProcessedSha = F[7].TrimStartAndEnd();
			P.Source       = F[8].TrimStartAndEnd();
			P.Processed    = F[9].TrimStartAndEnd();
			P.UassetPath   = F[10].TrimStartAndEnd();
			if (F.Num() >= 14)
			{
				P.SpanX = FCString::Atof(*F[11]);
				P.SpanY = FCString::Atof(*F[12]);
				P.SpanZ = FCString::Atof(*F[13]);
			}
			if (P.Processed == TEXT("-")) { P.Processed.Empty(); }
			if (P.ProcessedSha == TEXT("-")) { P.ProcessedSha.Empty(); }
			if (P.Source == TEXT("-")) { P.Source.Empty(); }
			P.bValid = true;
			Map.Add(P.Key, P);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PROV] 出所台帳を読んだ: **%d 件**（真実源 = data/evo_models.txt）"),
		       Map.Num());
	}
	FString Key = FileName;
	Key.RemoveFromEnd(TEXT(".glb"));
	Key = Key.ToUpper().Replace(TEXT("-"), TEXT("_"));
	if (const FXGearProv* H = Map.Find(Key)) { return *H; }
	return Empty;
}
int32 XGearProvN()
{
	// 台帳を読ませてから件数を返す（読む前に 0 を返して「空」と誤読させない）
	XGearProvOf(TEXT("__warm__"));
	return XGearEvoCandN();
}
// 🔴 v173: 構造体を跨いで共有しない（翻訳単位ローカルのまま）。必要な値だけ関数で出す。
FString XGearEvoCandFile(int32 i)
{ return XGearEvoCands().IsValidIndex(i) ? XGearEvoCands()[i].File : FString(); }
FString XGearEvoCandColor(int32 i)
{ return XGearEvoCands().IsValidIndex(i) ? XGearEvoCands()[i].Color : FString(); }
int32 XGearEvoCandStage(int32 i)
{ return XGearEvoCands().IsValidIndex(i) ? XGearEvoCands()[i].Stage : 1; }
bool XGearEvoCandAdopted(int32 i)
{ return XGearEvoCands().IsValidIndex(i) && XGearEvoCands()[i].bAdopted; }

// ══════ 🔴 v181 / docs/68 §0b.1: 確認部屋から**機体の確認を外した** ══════
//   Ric「機体の確認を PRACTICE 部屋で行うのは限界がありました」
//   → 候補の着せ替えボタン（v173 で足した分）は **INSPECT へ移した**。
//     部屋はキルストリーク・PE・ボスに専念する。
//   🔴 **登録簿は残す**（消さない）。INSPECT が同じ登録簿を読む。
//   🔴 列挙してから外した（何を外したかを言わずに消さない / docs/13 §12）:
//     外した = 候補ボタン **XGearEvoCandN() 件**（起動時に [PRAC-DROP] で名前を出す）
//     残した = 亜空間 / 中ボス / ルナ / 金SENTRYと通常PE / 9機 / 噴出 / 散布 の **7 件**
//   🔴 `xgear.PracEvoButtons 1` で戻せる（資産もコードも消していない = docs/70 の作法）。
// ══════ 🔴 v184 §1: 材の 3 因子を**1 つずつ**単離する（§5.14 = 対照は変数 1 つ）══════
//   名指しで決まらなかったので単離へ進む（v184 時点で材・マスク・テクスチャ・sRGB は
//   3 家族とも正しいと実測済み。それでも infinity/disastar の色相が画面に出ない）。
//     1 = Mask を 1.0（全面発光）にする  → 色相が出れば「マスクが選ぶ場所」の問題
//     2 = Mul を 1.0 にする             → 色相が出れば「強度で飽和」の問題
//     3 = 基本色を既知の赤に差し替える     → 赤が出れば経路は生きている
int32 GXGearEmisIso = 0;
static FAutoConsoleVariableRef CVarXGearEmisIso(
	TEXT("xgear.EmisIso"), GXGearEmisIso,
	TEXT("v184 §1: 発光の 3 因子を単離（0=通常 / 1=Mask→白 / 2=Mul→1 / 3=基本色→赤）"));

// 🔴 v182 §2 対照: **足元の光（UnderGlow）だけ**を消す。
//   3 家族が同じ青に見えるのが「自己発光が届いていない」のか
//   「青い実ライトが上塗りしている」のかを切り分ける（名指ししてから直す）。
int32 GXGearUnderGlowOff = 0;
static FAutoConsoleVariableRef CVarXGearUnderGlowOff(
	TEXT("xgear.UnderGlowOff"), GXGearUnderGlowOff,
	TEXT("v182 §2 対照: 1=足元の光を消す（機体の自己発光だけを見る）"));

// 🔴 v182 §1 リグ: 試合中に EVO を着せる（respawn をまたぐ測定用）
float GXGearEvoWearTest = 0.f;
static FAutoConsoleVariableRef CVarXGearEvoWearTest(
	TEXT("xgear.EvoWearTest"), GXGearEvoWearTest,
	TEXT("v182 §1: この実秒に自機へ採用 EVO を着せる（respawn で段が保たれるかの測定）"));

// 🔴 v186 §3: リポジトリの場所（登録簿の書き戻し先）。
//   Content は生成物なので書かない。data/ が真実源（§5.28）。
FString GXGearRepoDir = TEXT("C:/Users/佐藤　陸/prismfall/prismfall");
static FAutoConsoleVariableRef CVarXGearRepoDir(
	TEXT("xgear.RepoDir"), GXGearRepoDir,
	TEXT("v186 §3: 登録簿（data/evo_models.txt）があるリポジトリの場所"));

int32 GXGearPracEvoButtons = 0;
static FAutoConsoleVariableRef CVarXGearPracEvoButtons(
	TEXT("xgear.PracEvoButtons"), GXGearPracEvoButtons,
	TEXT("v181: 確認部屋に候補の着せ替えボタンを出す（0=出さない〔既定・INSPECT へ移設〕/ 1=v180 まで）"));
int32 XGearPracExtraN()
{
	return 10 + ((GXGearPracEvoButtons != 0) ? XGearEvoCandN() : 0);   // 🔴 v191: 金と並置 / 🔴 v198: RELIC を足した
}

const TCHAR* XGearPracExtraName(int32 E)
{
	switch (E)
	{
	case 0: return TEXT("亜空間");
	case 1: return TEXT("中ボス（冠持ち）");
	case 2: return TEXT("ルナ・マータ");   // 🔴 v143: 王の宝珠を外して繰り上げ
	// 🔴 v168 §1: 判定コンソール（Ric が確認部屋で判定 → 合格 → 本試合へ）
	case 3: return TEXT("金SENTRYと通常PE");
	case 4: return TEXT("9 機を並べる");
	case 5: return TEXT("噴出だけ出す");
	case 6: return TEXT("散布だけ出す");
	case 7: return TEXT("開始演出");   // 🔴 v189 §1（docs/72 §4）
	case 8: return TEXT("金と並べる");   // 🔴 v191 §1（tempest vs 金 SENTRY）
	case 9: return TEXT("RELIC を出す");   // 🔴 v198 §1（docs/74 §2.1 / 許可制）
	default:
	{
		// 🔴 v173: ラベルに**ファイル名をそのまま**入れる（番号だけにしない）。
		//   どれを見ているか分からない比較は比較にならない。
		const int32 Ci = E - 10;   // 🔴 v198: 候補の開始番号は PracticeSpawnExtra / PracticeEffectProbe と同じ 10（旧 7 は v173 の名残）
		const TArray<FXGearEvoCand>& Cs = XGearEvoCands();
		if (Cs.IsValidIndex(Ci))
		{
			static FString Buf;
			// 🔴 v178 §1b: 段 0 = 付番が無い候補（leviathan_A）。
			//   「段1」と書くと**決まっていないものを決まったように見せる**ので書かない
			//   （段は Ric が決める）。
			const FString StageTxt = (Cs[Ci].Stage >= 1)
				? FString::Printf(TEXT("段%d"), Cs[Ci].Stage) : FString(TEXT("段未定"));
			// 🔴 v179 §2b: **未取込はラベルで分かる**（押して何も起きないのをやめる）
			//   ⚠ 当初は `🔴未取込` と書いたが、**画素を見たら 🔴 が豆腐（□□）**だった。
			//     UE の小フォントに絵文字が無い。ログでは出るので気づけない型（§5.31 の変種）。
			//     さらに 2 文字ぶん伸びて**枠からはみ出して**いた。
			//   → 画面のラベルから絵文字を外す（ログには残す）。
			extern bool XGearEvoCandImported(int32);
			Buf = FString::Printf(TEXT("%s%s(%s)%s"),
			                      Cs[Ci].bAdopted ? TEXT("採用 ") : TEXT("候補 "),
			                      *Cs[Ci].File, *StageTxt,
			                      XGearEvoCandImported(Ci) ? TEXT("") : TEXT(" [未取込]"));
			return *Buf;
		}
		return TEXT("(未定義)");   // v106 の教訓: default に実体の名を置かない
	}
	}
}

const TCHAR* XGearPracExtraDesc(int32 E)
{
	switch (E)
	{
	case 0: return TEXT("王の亜空間を開く（機構のみ / 見えは既定 off = v140 §0）");
	case 1: return TEXT("冠持ちが出る。冠の欠片 3 つを撃って剥がす");
	case 2: return TEXT("王の視線に捕まった状態。上空から泳いで追ってくる");
	case 3: return TEXT("金 SENTRY と 通常 PE を隣に。金は SENTRY だけか");
	case 9: return TEXT("RELIC（金の遺物）を正面 12m に。触れると即・段 3 / 段 3 なら何も起きない");
	case 4: return TEXT("9 機を横一列に出す。色で誰が誰か分かるか");
	case 5: return TEXT("噴出を 1 回出す。連打できる。重さがあるか");
	case 6: return TEXT("出現直後の散り方を出す。広がり方が良いか");
	case 7: return TEXT("試合開始の亜空間をもう一度開く。機体数ぶん同時に開く");
	case 8: return TEXT("tempest を着た機体と金 SENTRY を横に並べる。同じ框で色を比べる");
	default:
	{
		// 🔴 v173: 候補の説明にも**ファイル名**を出す（選ぶための情報）
		const int32 Ci = E - 10;   // 🔴 v198: 候補の開始番号は PracticeSpawnExtra / PracticeEffectProbe と同じ 10（旧 7 は v173 の名残）
		const TArray<FXGearEvoCand>& Cs = XGearEvoCands();
		if (Cs.IsValidIndex(Ci))
		{
			static FString D;
			D = FString::Printf(TEXT("%s を%sとして着せ替える（%s）"),
			                    *Cs[Ci].File,
			                    Cs[Ci].Stage >= 1
			                        ? *FString::Printf(TEXT("段%d"), Cs[Ci].Stage)
			                        : TEXT("段未定（暫定で段1相当）"),
			                    Cs[Ci].bAdopted ? TEXT("登録簿で採用中") : TEXT("候補 = 未採用"));
			return *D;
		}
		return TEXT("");
	}
	}
}

int32 XGearPracItemN();
const TCHAR* XGearPracItemName(int32 I);
bool XGearPracItemHidden(int32 I);     // 🔴 v195 §3
int32 XGearPracVisibleN();
int32 XGearPracVisibleKind(int32 Slot);
extern int32 GXGearRoomButtons;

// ══════ 🔴 v174: **probe の無いボタンを登録できない形にする**（構造で守る）══════
//   §5.43（ボタンを足したら証拠も足す）を v168・v169・v173 と **3 版連続で踏んだ**。
//   規約に書いても守れなかったので、**書けなくする**側へ移す
//   （EXGearPrize が「×3 なのに金色でない」を書けなくしたのと同じ処置）。
//   起動時に全品目へ probe を 1 度ずつ当て、**観測量を返さない品目**を名指しする。
//   🔴 返り値が無い = その品目は「出たか」を永久に測れない = ボタンとして未完成。
// ══════ 🔴 v178 §2: **ラベルが画素として描かれていること**を probe に含める ══════
//   Ric 原文: 「押せることと、何のボタンか読めることは別」。
//   v174 の probe は「その品目が出たか」だけを見ていたので、
//   **ラベルが 1 画素も出ていないボタン**が合格し続けた。
//   → 描画の側から 1 件ずつ「どの矩形に何を描いたか」を控え、
//     ① 全品目が描かれたか（件数）② Python が PNG のその矩形で墨を数える（画素）。
namespace
{
	struct FXGearLabelRect
	{
		FString Name;
		float X = 0.f, Y = 0.f, W = 0.f, H = 0.f, Scale = 1.f;
		bool bSeen = false;
		// 🔴 v178: **描いたかどうか**を別に持つ（矩形を控えた ≠ 文字を出した）。
		//   最初の実装は矩形の有無だけを数えており、`xgear.PracLabel 0`（陰性対照）でも
		//   「26 件描いた ✅」と報告した = 対照で ❌ を出せない計器だった（§5.47）。
		//   実行して対照を当てたから見つかった。書いた時点では気づけていない。
		bool bDrawn = false;
	};
	TMap<int32, FXGearLabelRect> GXGearLabelRects;
}
int32 GXGearPracLabel = 1;
static FAutoConsoleVariableRef CVarXGearPracLabel(
	TEXT("xgear.PracLabel"), GXGearPracLabel,
	TEXT("v178 §2: 確認部屋ボタンのラベル（1=描く / 0=描かない〔画素検査の陰性対照〕）"));

void XGearPracLabelNote(int32 Kind, const FString& Name,
                        float X, float Y, float W, float H, float Scale, bool bDrawn)
{
	FXGearLabelRect& R = GXGearLabelRects.FindOrAdd(Kind);
	R.Name = Name; R.X = X; R.Y = Y; R.W = W; R.H = H; R.Scale = Scale;
	R.bSeen = true; R.bDrawn = bDrawn;
}

void XGearPracAuditProbes(const AXGearPawn* P)
{
	if (!P) { return; }
	TArray<FString> Blind;
	for (int32 i = 0; i < XGearPracItemN(); ++i)
	{
		// TEST_SLOT は「出ないのが正しい」ので除外（仕様）
		if (FString(XGearPracItemName(i)) == TEXT("TEST_SLOT")) { continue; }
		if (!P->HasPracProbe(i)) { Blind.Add(FString::Printf(TEXT("%d:%s"), i, XGearPracItemName(i))); }
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[PRAC-PROBE] 品目 **%d** / 観測量を持たない品目 **%d 件**%s%s"),
	       XGearPracItemN(), Blind.Num(),
	       Blind.Num() ? TEXT(" 🔴 ") : TEXT(" ✅"),
	       Blind.Num() ? *FString::Join(Blind, TEXT("・")) : TEXT(""));
	// 🔴 v195 §3: 隠した合格済みボタンを**名指し**で出す（黙って消さない / docs/13 §12）。
	//   登録簿と PracticeFire の添字は不変。見える列だけを絞っている。
	{
		TArray<FString> Hid;
		for (int32 i = 0; i < XGearPracItemN(); ++i)
		{
			if (XGearPracItemHidden(i))
			{
				Hid.Add(FString::Printf(TEXT("%d:%s"), i, XGearPracItemName(i)));
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRAC-HIDDEN] 確認部屋で隠した合格済みボタン **%d 件**（登録簿 %d / 見える %d"
		            " / RoomButtons=%d / `xgear.RoomButtons 1` で全部戻る）: %s"),
		       Hid.Num(), XGearPracItemN(), XGearPracVisibleN(), GXGearRoomButtons,
		       Hid.Num() ? *FString::Join(Hid, TEXT("・")) : TEXT("（無し）"));
	}

	// 🔴 v181: 確認部屋から**外したもの**を名指しで出す（黙って消さない / docs/13 §12）
	{
		extern int32 GXGearPracEvoButtons;
		extern int32 XGearEvoCandN();
		extern FString XGearEvoCandFile(int32);
		TArray<FString> Dropped;
		if (GXGearPracEvoButtons == 0)
		{
			for (int32 i = 0; i < XGearEvoCandN(); ++i) { Dropped.Add(XGearEvoCandFile(i)); }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRAC-DROP] 確認部屋から外した候補ボタン **%d 件**（INSPECT へ移設 / "
		            "登録簿は残す / `xgear.PracEvoButtons 1` で戻る）: %s"),
		       Dropped.Num(),
		       Dropped.Num() ? *FString::Join(Dropped, TEXT("・")) : TEXT("（無し = 戻してある）"));
	}

	// ══════ 🔴 v179 §2b: 取込済み / 未取込を**起動時に名指しで**出す ══════
	//   probe の第 3 条件 = 「押したら**どちらかが必ず読める**」。
	//   取込済み → 機体が変わる ／ 未取込 → ラベルと中央上に「未取込」と出る。
	//   🔴 ここが 0 件 / 0 件になる（= 候補が 1 つも無い）状態を ✅ にしない。
	{
		extern int32 XGearEvoCandN();
		extern FString XGearEvoCandFile(int32);
		extern bool XGearEvoCandImported(int32);
		TArray<FString> In, Out;
		for (int32 i = 0; i < XGearEvoCandN(); ++i)
		{
			(XGearEvoCandImported(i) ? In : Out).Add(XGearEvoCandFile(i));
		}
		const int32 N = XGearEvoCandN();
		UE_LOG(LogTemp, Warning,
		       TEXT("[EVO-IMPORT] 登録簿 **%d 件** / 取込済み **%d** / 🔴 未取込 **%d**"
		            " ｜ 取込済み: %s ｜ 未取込（ラベルに「🔴未取込」と出る）: %s ｜ %s"),
		       N, In.Num(), Out.Num(),
		       In.Num() ? *FString::Join(In, TEXT("・")) : TEXT("（無し）"),
		       Out.Num() ? *FString::Join(Out, TEXT("・")) : TEXT("（無し）"),
		       N == 0 ? TEXT("🔴 FAIL 候補が 0 件（空振りの合格にしない）")
		              : TEXT("✅ 全件がどちらかに分類されている"));
	}
}

// ラベルの census（描画が 1 周した後に呼ぶ）。probe の第 2 条件。
void XGearPracAuditLabels()
{
	using namespace XGearTuning;
	const int32 N = XGearPracItemN();
	const int32 NVis = XGearPracVisibleN();   // 🔴 v195 §3: ラベルは見える品目にしか無い
	TArray<FString> Missing, Shrunk;
	float MinScale = 1.f;
	for (int32 i = 0; i < N; ++i)
	{
		if (XGearPracItemHidden(i)) { continue; }   // 隠した品目はラベルが無いのが正しい
		const FXGearLabelRect* R = GXGearLabelRects.Find(i);
		if (!R || !R->bSeen || !R->bDrawn || R->W < 1.f || R->H < 1.f)
		{
			Missing.Add(FString::Printf(TEXT("%d:%s"), i, XGearPracItemName(i)));
			continue;
		}
		MinScale = FMath::Min(MinScale, R->Scale);
		if (R->Scale < 0.999f)
		{
			Shrunk.Add(FString::Printf(TEXT("%s×%.2f"), *R->Name, R->Scale));
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[PRAC-LABEL] 品目 **%d**（見える %d） / ラベルを描いた **%d** / 🔴 描かれていない **%d 件**%s%s"
	            " ｜ 最小縮小 ×%.2f（下限 ×%.2f）｜ 縮めた %d 件 %s ｜ ラベル=%d"),
	       N, NVis, NVis - Missing.Num(), Missing.Num(),
	       Missing.Num() ? TEXT(" 🔴 ") : TEXT(" ✅"),
	       Missing.Num() ? *FString::Join(Missing, TEXT("・")) : TEXT(""),
	       MinScale, V178::LabelScaleFloor, Shrunk.Num(),
	       Shrunk.Num() ? *FString::Join(Shrunk, TEXT("・")) : TEXT(""),
	       GXGearPracLabel);
	// 🔴 画素検査の入口: 矩形をそのまま出す（Python がこの行を読んで PNG を測る）
	for (int32 i = 0; i < N; ++i)
	{
		if (const FXGearLabelRect* R = GXGearLabelRects.Find(i))
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[PRAC-LABEL-PX] %d rect=%.0f,%.0f,%.0f,%.0f scale=%.2f name=%s"),
			       i, R->X, R->Y, R->W, R->H, R->Scale, *R->Name);
		}
	}
}

int32 XGearPracItemN() { return XGearKsKindNEff() + XGearPracExtraN(); }

// ══════ 🔴 v195 §3（Ric「UI がごちゃついている」）: 合格済みの確認専用ボタンを CFG で非表示 ══════
//   判定が本試合へ適用済みのもの（docs に記録済み）は確認部屋から**外す**。
//   登録簿も PracticeFire も不変 = 添字は動かない。**見える列だけ**を絞る。
//   未判定（中ボス / ルナ / 9 機 / 噴出 / 散布）と恒常（キルストリーク 7 種 + TEST_SLOT）は残す。
//   `xgear.RoomButtons 1` で全部戻る（Ric が「足りない」と言ったら戻す）。
int32 GXGearRoomButtons = 0;
static FAutoConsoleVariableRef CVarXGearRoomButtons(
	TEXT("xgear.RoomButtons"), GXGearRoomButtons,
	TEXT("v195 §3: 確認部屋のボタン。0 = 合格済みの確認専用を隠す（既定）/ 1 = 全部出す"
	     " / 2 = 列を丸ごと隠す（v196 census の陰性対照）"));

bool XGearPracItemHidden(int32 I)
{
	if (GXGearRoomButtons == 2) { return true; }    // 🔴 v196 §2 census 陰性対照: 列を丸ごと隠す
	if (GXGearRoomButtons != 0) { return false; }
	const int32 NK = XGearKsKindNEff();
	if (I < NK) { return false; }   // キルストリーク種別 = 恒常（部屋の本来の用 = docs/66 §4）
	switch (I - NK)
	{
	case 0: return true;   // 亜空間        = 王の刻の機構として本試合に適用済み（v137〜 / docs/67 §3.2）
	case 3: return true;   // 金SENTRYと通常PE = 判定済み（金は SENTRY のみ = C-62 解消 v157 / docs/73 §6.2）
	case 7: return true;   // 開始演出      = 本試合に適用済み（v189 §1 / docs/72 §4）+ 案A 合格（v194）
	case 8: return true;   // 金と並べる    = tempest 合格（v194 = 黄のまま採用）
	default: return false;
	}
}

int32 XGearPracVisibleN()
{
	int32 N = 0;
	for (int32 i = 0; i < XGearPracItemN(); ++i) { if (!XGearPracItemHidden(i)) { ++N; } }
	return N;
}

// 見える列の添字（Slot）→ 登録簿の添字（Kind）。描く側も押す側（リグ）もこれを通す。
int32 XGearPracVisibleKind(int32 Slot)
{
	int32 S = 0;
	for (int32 i = 0; i < XGearPracItemN(); ++i)
	{
		if (XGearPracItemHidden(i)) { continue; }
		if (S == Slot) { return i; }
		++S;
	}
	return FMath::Clamp(Slot, 0, XGearPracItemN() - 1);
}

const TCHAR* XGearPracItemName(int32 I)
{
	const int32 NK = XGearKsKindNEff();
	return (I < NK) ? XGearKsTierName(I) : XGearPracExtraName(I - NK);
}

const TCHAR* XGearPracItemDesc(int32 I)
{
	const int32 NK = XGearKsKindNEff();
	return (I < NK) ? XGearKsTierDesc(I) : XGearPracExtraDesc(I - NK);
}

const TCHAR* XGearKsTierDesc(int32 K)
{
	switch (K)
	{
	case 0: return TEXT("前方 130° を薙ぎ払う。当てると弾き飛ばす");
	case 1: return TEXT("巨大な壁を撃ち出す。機体を押しのけて道を作る");
	case 2: return TEXT("狙った方向へ自動で連射し続ける。手が射撃から離れる");
	case 3: return TEXT("水平 4 方向へ 6 秒撃つ。当たると麻痺（HP は削らない）");
	case 4: return TEXT("追突して転ばせ、PE を自動で捕まえて回る");
	case 5: return TEXT("上空を旋回し、敵 1 体を照らし続ける（索敵のみ）");
	case 6: return TEXT("地を這って追い、絡みつく。移動だけ止める（撃てる）");
	case 7: return TEXT("増加耐性の検査用の空き枠。中身は無い（v124 §0 裁定）");
	default: return TEXT("");
	}
}

const TCHAR* XGearKsTierName(int32 K)
{
	// 🔴 v106 docs/63 §3.1 改訂: **7 段**（2/4/6/8/11/15/19pt）
	//   ⚠ v106 で踏んだ: `default` が不死鳥だったため、段7 が**不死鳥の名で出ていた**。
	//     段を足すときは **default を使わず全 case を書く**（黙って別物の名が出る）。
	switch (K)
	{
	case 0: return TEXT("ブレード");
	case 1: return TEXT("マッシュ");
	case 2: return TEXT("セントリーガン");
	case 3: return TEXT("4WayGun");
	case 4: return TEXT("フォックスハウンド");
	case 5: return TEXT("不死鳥");
	case 6: return TEXT("這い寄る鎖");
	// 🔴 v124 §0 裁定（Ric）: 8 種目は**明示的なダミー**。**中身は入れない。**
	//   理由 =「テストの要求から設計を決めない」。増加耐性を測るために
	//   新しいキルストリークを 1 つ発明すると、**検査の都合が設計に化ける**。
	//   名前も「それらしい」ものにしない（TEST_SLOT と読んで分かる名にする）。
	//   v106 の教訓により default には落とさない（足したものは自分の名を持つ）。
	case 7: return TEXT("TEST_SLOT");
	default: return TEXT("(未定義)");
	}
}
const TCHAR* XGearKsKindLabel(int32 K)
{
	switch (K) { case 1: return TEXT("フォックスハウンド"); case 2: return TEXT("不死鳥"); default: return TEXT("4WayGun"); }
}

AXGearPawn* XGearLocalViewPawn(const UWorld* W)
{
	if (!W) { return nullptr; }
	if (APlayerController* PC = W->GetFirstPlayerController())
	{
		return Cast<AXGearPawn>(PC->GetPawn());
	}
	return nullptr;
}

int32 XGearBallFixStage() { return FMath::Clamp(GXGearBallFix, 0, 3); }
// BallFix 適用: 基準(強度lm, 外コーン°) → 段階適用後の値。
// 🔴 v47 §2（不具合53 の真因）: v42.3 の「コーンを絞って on-axis 照度を保つ」は誤りだった —
//   実測（同ビルド ON/OFF 差分）: 600k/21° = 路面 +11% に対し、330k/15.5° = +0.8%・84k/7.8° = +0.5%。
//   絞った微小スポットは軸照度が高くても**プール面積が消え、知覚的には消灯**になる。
//   → 段階は**強度と光条のみ**を下げ、コーンは基準 21° を維持（プールの面積 = 前照灯の体感）。
//   クリーム球の再発は Bloom 段階（B）と球体禁止法ゲート（--spheres）が抑える。
void XGearBallFixHeadlight(float& InOutLm, float& InOutOuterDeg, float& InOutVol)
{
	using namespace XGearTuning;
	const int32 S = XGearBallFixStage();
	if (S <= 0) { return; }   // OFF = 基準のまま（完全復帰）
	InOutLm *= BALLFIX_HlMul[S];
	InOutVol *= BALLFIX_VolMul[S];
}

// v10.1 設計変更8: 内部発光の強さ（MID の GearEmissiveMul。既定 3.0 = オーバー目に = Ric 指示）
// 🔴 v127 §1: **自機のメッシュだけを消す**（飽和の測り直し用 / 既定 0 = 消さない）。
//   なぜ要るか = v78 は窓の中の「明るい画素」を機体だと思い込み、実際は**路面のストライプ**
//   を測っていた（機体は 1 画素も入っていなかった = C-37 で撤回）。
//   **同じ景色で機体だけを消して引く**と、機体の画素が**定義として**求まる。
//   窓の中身を人が判断する余地が無くなる = v78 の型を構造的に閉じる。
// 🔴 v127 §0: 溜め込みの発光の**上方向の強さ**（既定 = V78::HoardEmissiveAdd）。
//   -1 = 定数のまま。0 を入れれば v126 までの「上方向なし」へ戻せる。
static float GXGearHoardAdd = -1.f;
static FAutoConsoleVariableRef CVarXGearHoardAdd(
	TEXT("xgear.HoardAdd"), GXGearHoardAdd,
	TEXT("v127: 溜め込みの発光の上方向（-1=既定 1.0 / 0=v126 までの挙動 / 例 2）"), ECVF_Cheat);

// 🔴 v130 §2 の陰性対照: **ダッシュを殺す**（既定 1 = 挙動は不変）。
//   候補指標が「安定なだけで鈍い」ものでないことを示すために要る。
static float GXGearDashDvMul = 1.f;
static FAutoConsoleVariableRef CVarXGearDashDvMul(
	TEXT("xgear.DashDvMul"), GXGearDashDvMul,
	TEXT("v130: ダッシュの加速量の倍率（1=既定 / 0=ダッシュを殺す = 陰性対照）"), ECVF_Cheat);
float XGearDashDvMul() { return GXGearDashDvMul; }

static int32 GXGearSelfMeshHide = 0;
static FAutoConsoleVariableRef CVarXGearSelfMeshHide(
	TEXT("xgear.SelfMeshHide"), GXGearSelfMeshHide,
	TEXT("v127: 自機のメッシュを隠す（1=隠す / 0=既定）。飽和の測り直し用の対照"), ECVF_Cheat);

static float GXGearGearEmissiveMul = 12.0f;   // v10.3 既定（A/B 実測から実用域）
static FAutoConsoleVariableRef CVarXGearGearEmissiveMul(
	TEXT("xgear.GearEmissiveMul"), GXGearGearEmissiveMul,
	TEXT("gear core/crystal emissive multiplier (design change 8, default 3.0 = intentionally hot)"));
// 🔴 v201 §2: 本体の白飛び（C-74）を基準ごと見直す入口。書き手 3 か所が同じ値を通る（v108「忘れると脈動で元へ戻る」）
static float XGearGearEmisBase() { return GXGearGearEmissiveMul * XGearLook::GearEmissiveMul(); }

// v8.1 設計変更5: R = ロックオン。既定 = ソフト（対象マーク + HUD 強調 + カメラ緩バイアス。
// 機首は自動旋回しない = 位置取りの読み合い（側背面・回転方向）を自動化しない = 蟲毒原則1 保護）。
// v27 docs/18 §8b-2.3: ロックオン 3 モード（旧 xgear.HardLock は廃止 = 死んだ cvar を残さない）
static int32 GXGearLockMode = 0;
static FAutoConsoleVariableRef CVarXGearLockMode(
	TEXT("xgear.LockMode"), GXGearLockMode,
	TEXT("0 = PE ハード + 対機体ソフト（既定・推奨） / 1 = 一律ハード / 2 = 一律ソフト"));

// v29 改訂3 リグ: ロック中の対象へ自動アタックラン（正対 ±ARUN_ReenterDeg・ARUN_RigRangeM 内で Burst）
static int32 GXGearARunTest = 0;
static FAutoConsoleVariableRef CVarXGearARunTest(
	TEXT("xgear.ARunTest"), GXGearARunTest,
	TEXT("v29 リグ: 1 = ロック対象へ自動で突入 Burst（乱切り往復の無人実証）"), ECVF_Cheat);

// v27 §8b-2.5: ロックオン無人検証リグ。N 秒ごとに R 押下相当（未ロック時のみ取得）。既定 OFF
static float GXGearLockTest = 0.f;
static FAutoConsoleVariableRef CVarXGearLockTest(
	TEXT("xgear.LockTest"), GXGearLockTest,
	TEXT("v27 リグ: この秒間隔で R 押下相当の取得を試みる（0=無効）"), ECVF_Cheat);

// v27 docs/18 §4.1b-5: ダッシュ較正リグ（予告に反応遅延つきで自動ダッシュ。既定 OFF）
static int32 GXGearDashEscapeTest = 0;
static FAutoConsoleVariableRef CVarXGearDashEscapeTest(
	TEXT("xgear.DashEscapeTest"), GXGearDashEscapeTest,
	TEXT("1 = Guardian の予告に反応遅延（0.10〜0.40s 決定論）つきで自動ダッシュ（較正用）"), ECVF_Cheat);

// ヒットストップ（docs/18 §6）: グローバル微小 dilation を実時間で復元
static double GXGearHitStopUntilReal = 0.0;

AXGearPawn::AXGearPawn()
{
	PrimaryActorTick.bCanEverTick = true;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->SetCollisionProfileName(TEXT("Pawn"));
	SetRootComponent(Capsule);

	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Capsule);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 判定はカプセルのみ（§2.0）
	Body->SetCastShadow(false);          // D-3: 40体×動的影は GPU/メモリの無駄（計測ノイズ）

	BladeMarker = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BladeMarker"));
	BladeMarker->SetupAttachment(Body);
	BladeMarker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BladeMarker->SetCastShadow(false);

	// 🔴 v40 §0: 斬撃リング（発動中だけ可視・水平の平たい円柱 = 刃の掃過面。既定は隠す）
	BladeRing = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BladeRing"));
	BladeRing->SetupAttachment(Capsule);   // 機体中心基準（Body の回転に巻き込まれない）
	BladeRing->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BladeRing->SetCastShadow(false);
	BladeRing->SetHiddenInGame(true);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cyl.Succeeded())
	{
		Body->SetStaticMesh(Cyl.Object);
		BladeRing->SetStaticMesh(Cyl.Object);   // 平たく潰して掃過面にする（スケールで）
	}
	if (Cube.Succeeded())
	{
		BladeMarker->SetStaticMesh(Cube.Object);
	}

	// 🔴 v41 §1: 前方薙ぎ払いの視覚（既定は隠す・発動中だけ可視）
	//   BladeSlash = 中心 → 外周へ伸びる刃線（Cube を細長く）。Tick で yaw を扇の一端→他端へ走査。
	BladeSlash = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BladeSlash"));
	BladeSlash->SetupAttachment(Capsule);   // 機体中心基準（Body の見た目回転に巻き込まれない）
	BladeSlash->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BladeSlash->SetCastShadow(false);
	BladeSlash->SetHiddenInGame(true);
	//   BladeArc = 走査の軌跡を外周に残す弧トレイル（Cube を点々と置く = 静止画でも薙いだ範囲が読める）。
	BladeArc = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("BladeArc"));
	BladeArc->SetupAttachment(Capsule);
	BladeArc->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BladeArc->SetCastShadow(false);
	if (Cube.Succeeded())
	{
		BladeSlash->SetStaticMesh(Cube.Object);
		BladeArc->SetStaticMesh(Cube.Object);
	}

	SpringArm = CreateDefaultSubobject<UXGearSpringArm>(TEXT("SpringArm"));   // 🔴 v201 §0: 前後ラグの打ち消しを持つ差し替え（LagCompFwd 0 = エンジンと同じ）
	SpringArm->SetupAttachment(Capsule);
	SpringArm->TargetArmLength = 900.f;
	// 🔴 65° 見下ろし固定・上下角はプレイヤー操作なし（docs/02 §1c.5）
	SpringArm->SetRelativeRotation(FRotator(-65.f, 0.f, 0.f));
	SpringArm->bUsePawnControlRotation = true;   // ヨーのみ
	SpringArm->bInheritPitch = false;            // ピッチは -65 固定
	SpringArm->bInheritRoll = false;
	SpringArm->bDoCollisionTest = false;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(SpringArm);

	Movement = CreateDefaultSubobject<UXGearMovementComponent>(TEXT("Movement"));

	bUseControllerRotationYaw = false;   // 機体の向き = 最後の移動方向（§1c.5）

	// D-3: 40体帯域実測（docs/04 P0）。判定・状態はサーバ権威のまま同期のみ載せる
	bReplicates = true;
	SetReplicatingMovement(true);
}

void AXGearPawn::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	// 「変化時のみ送信」はエンジンの比較レプリケーションが行う（値が変わった時だけ送られる）。
	// 帯域を削るのは uint8 量子化（変化頻度そのものを落とす）。Push Model は NetCore 依存を
	// Build.cs に足す手作業が増えるため本スパイクでは使わない（比較コストは 3 プロパティ×40体で無視できる量）
	DOREPLIFETIME(AXGearPawn, RPMnQ);
	DOREPLIFETIME(AXGearPawn, SpinDirRep);
	DOREPLIFETIME(AXGearPawn, RPMnCont);
}

void AXGearPawn::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);

	const float RadiusCm = SweepRadiusM() * M2CM;
	// ⚠ UE のカプセルは半高 ≥ 半径に自動クランプされる。判定の意味は水平円なので
	//    平地では無影響（縦方向は §1c.2 どおり判定に持ち込まない）
	Capsule->SetCapsuleSize(RadiusCm, RadiusCm);

	// 見た目: スイープ円と同径の円盤 + 回転が読めるマーカー（§2.0 の表現側）
	const float BodyHeightM = 0.35f;
	Body->SetRelativeScale3D(FVector(SweepRadiusM() * 2.f, SweepRadiusM() * 2.f, BodyHeightM));
	// 🔴 v178 §1a: 相対位置は `SetBodyBaseZ` 1 本から（XY = 回転中心の補正）。
	//   ここは円柱プロキシ = 回転体なので、補正量は 0 になるのが正しい（陰性対照）。
	SetBodyBaseZ(-RadiusCm + BodyHeightM * M2CM * 0.5f);
	BladeMarker->SetRelativeLocation(FVector(45.f, 0.f, 60.f));
	BladeMarker->SetRelativeScale3D(FVector(0.12f, 0.06f, 0.4f));
}

void AXGearPawn::BeginPlay()
{
	Super::BeginPlay();
	SpawnedAtT = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;   // v197 §1b [STALL]: 湧き直後は測らない
	// ══════ 🔴 v197 §2/§3 census（docs/73 §3.3「作る前に既存の EVO 機構が何をしているかを測る」）══════
	//   段（EvoStage）の書き手と、発光の書き手を**名指し**で 1 行に出す（プロセスにつき 1 回）。
	//   ここに書いてあることは grep で確かめた事実であって推測ではない（docs/56 §5.32 在るものを先に測る）。
	{
		static bool bEvoCensusLogged = false;
		if (!bEvoCensusLogged)
		{
			bEvoCensusLogged = true;
			using namespace XGearTuning;
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVO-CENSUS] v196 までの段の書き手: ① GrantOrbUnits（破片 → OrbCount が %d / %d 個で段+1 = 個数）"
			            " ② ExecuteKill → ResetEvolution（段 1 + OrbCount 0）③ ApplyProfile（respawn でも段 1）④ INSPECT / リグ（直書き）"
			            " ｜ 生存時間の入口 = 無し ｜ RELIC の入口 = 無し ｜ 発光の書き手 = 基準 %.1f × 機体係数 × hoard(pt) 1+%.2f×K（TickV77 / TickStealth）"
			            " ｜ 段の発光倍率 = 無し ｜ カメラのアーム = %.1fm × (1 + %.2f × (段−1)) ‖ 🔴 v197 の配線: xgear.EvoGaugeOn=%d"
			            "（ゲージ 1 本: 生存 1s=1 / 破片 1 個=%.0fs / RELIC=段 3 ｜ 段 2=%.0fs 段 3=%.0fs ｜ 執行の規則=%d）"
			            " ｜ 発光 = 段 ×%.2f/%.2f/%.2f（xgear.EvoGlowMul=%d / v198 §3 既定 OFF = 光量は資産）｜ hoard(pt)=%s"),
			       ORB_ToEvo2, ORB_ToEvo3, GXGearGearEmissiveMul,
			       (GXGearHoardAdd >= 0.f) ? GXGearHoardAdd : V78::HoardEmissiveAdd,
			       CAM_PresetArmM[FMath::Clamp(GXGearCamPreset, 0, CAM_PresetCount - 1)],
			       CAM_PresetArmEvo[FMath::Clamp(GXGearCamPreset, 0, CAM_PresetCount - 1)],
			       GXGearEvoGaugeOn, GXGearEvoGaugeDebrisSec, GXGearEvoGaugeSec2, GXGearEvoGaugeSec3, GXGearEvoDeathRule,
			       GXGearEvoGlow1, GXGearEvoGlow2, GXGearEvoGlow3, GXGearEvoGlowMul,
			       GXGearHoardGlow ? TEXT("戻している（xgear.HoardGlow 1）") : TEXT("外した（既定・docs/74 §4.3 / 戻す = xgear.HoardGlow 1）"));
		}
	}

	// 🔴 起動ログ1行のバージョンタグ（Ric 指定 / 実行バイナリの確認用。プロセスにつき1回）
	static bool bTagLogged = false;
	if (!bTagLogged)
	{
		bTagLogged = true;
		UE_LOG(LogTemp, Warning, TEXT("=== %s === map=%s"), BuildTag, *GetWorld()->GetMapName());
		// v34 §3: 解決済みキー配列の宣言（冷ランで結線を機械判定するための実測1行）
		// v37: 文言を現行仕様へ同期（v35 動詞再割当 + v37 前方射出。宣言と実装のズレは冷ランを盲らせる）
		UE_LOG(LogTemp, Warning,
		       TEXT("[KEYS] 左=ショット(対機体KB・PE 無効/浮上撃墜・カーソル照準 3D) / "
		            "右=電磁ネット(捕獲=浮上輸送・三球ボーラス) / %s=近接ブレード(4m 斬撃・強KB) / "
		            "G=セムテックス / %s=turf 前方射出 / %s=消灯 / %s=フレア(%s)"),
		       *CVarXGearBladeKey.GetValueOnGameThread(),
		       *CVarXGearTurfKey.GetValueOnGameThread(),
		       *CVarXGearStealthKey.GetValueOnGameThread(),
		       *CVarXGearFlareKey.GetValueOnGameThread(),
		       FLARE_NeedStealth != 0 ? TEXT("消灯中のみ") : TEXT("単独可"));
		// 🔴 不具合42（v39 §0b）: 製品パスの機能フラグ実在ログ [FEAT]。宣言（[KEYS]）と
		//   実挙動のズレを冷ランで機械判定する（キーは押せるか / 機能は既定 ON か / HUD に出るか）。
		//   キーの解決値が空/不正なら FKey が無効 = そのキーは押せない = ここで露見する。
		const FKey BladeK(*CVarXGearBladeKey.GetValueOnGameThread());
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] 機能フラグ: 近接ブレード=キー'%s'(有効 %d)/半径 %.1fm / ショット近接チップ=%d / "
		            "CamPreset=%d / 残骸粒吸着 %.1fm / マズル火花 %.2f（PE静穏は [MOB]・turf PE は [TURF] 行）"),
		       *CVarXGearBladeKey.GetValueOnGameThread(), BladeK.IsValid() ? 1 : 0, BLADE_MeleeRM,
		       SHOT_MeleeChipOn, GXGearCamPreset, DEBRIS_PickupRM, SHOT_MuzzleFxK);
	}

	HP = HpMax;
	Energy = EnergyMax;
	RPMn = CruiseEff();
	// 🔴 v40 §2/§3c: 機体 profile の割当。AI（非プレイヤー）は決定論配分（全員同性能だと選択の意味が薄れる）。
	//   プレイヤーは既定 0（バランス）= §3 のリスポーン選択 UI で乗り換える。ApplyProfile は evo/ネット Lv も整える
	if (!IsPlayerControlled())
	{
		// 🔴 v43 §5: GetUniqueID の mod は衝突して**全員同型**になり得た（実測 = 運び屋 ×3）。
		//   周回カウンタで 7 型を必ず一巡させる（経済シムの多様性 = 型の対戦が試合展開を作る）
		static int32 SProfAssign = 0;
		// 🔴 v108 §2 検証リグ: `xgear.PinProfile N`（0 始まり / -1 = 無効）で**全 bot を 1 型に固定**。
		//   v107 の未達 = 8 機目が無人ランで割り当たらない（bot 7 機で巡回が一周しない）。
		//   型ごとに 1 ラン回して**順位で**比べる（絶対値ではなく相対 = ご指示）。
		// ⚠ v108 で踏んだ: **初期スポーンは `-ExecCmds` の適用より 1.5s 早い**
		//   （実測 = スポーン 03:21:18.116 / cvar 設定 03:21:19.670）。
		//   なので初回は従来どおり巡回で割り当たり、**リスポーン以降**で固定が効く。
		//   → リグを使うときは**試合を回して bot が一度死ぬのを待つ**（下の [PROFILE] ログで確認）。
		extern int32 GXGearPinProfile;
		const int32 PIdx = (GXGearPinProfile >= 0)
			? FMath::Clamp(GXGearPinProfile, 0, XGearProfiles::Num() - 1)
			: (SProfAssign++ % FMath::Max(1, XGearProfiles::Num()));
		ApplyProfile(PIdx, GXGearPinProfile >= 0 ? TEXT("xgear.PinProfile") : TEXT("AI 決定論割当"));
	}
	else
	{
		// 🔴 v166 §1: 自機の機体が bot と**衝突していた**（実測: 自機 4 = Pawn_5 と同じ
		//   VANGUARD → 9 機なのに別プロファイル 8 種）。
		//   bot は 0..N-2 を巡回で取るので、自機は**最後の 1 枠**を取れば必ず重ならない。
		//   docs/72 §1「機体は自動割り当て」= 自機も選ばない。
		extern int32 GXGearGearUniform;
		const int32 Want = (GXGearGearUniform != 0)
			? (XGearProfiles::Num() - 1) : ProfileIdx;
		ApplyProfile(Want, TEXT("開始/リスポーン（v166 自動割当）"));
	}
	// v34 §5 不具合38: 初期スポーンにも spawn 免疫を適用（従来はリスポーンのみ = 非対称。
	// 開始直後の「全員が最遅」を捕食選定が即処刑していた）+ 年齢フィルタの基準時刻
	ImmunityTimer = SpawnImmunitySec;
	SpawnAgeT0 = GetWorld()->GetTimeSeconds();
	PrevLocation = GetActorLocation();
	SpawnLocation = GetActorLocation();
	// 縦切りモード判定: VS マップ以外（V-0/D-1/D-3）では従来どおりダメージ不適用
	bVSMode = AXGearVSGameMode::Get(GetWorld()) != nullptr;
	// v7.0: ハンドリング v2 の解決は Tick 側で行う（BeginPlay 時点は未憑依のため。
	// -1=auto: F-1/Handling マップのプレイヤー機のみ。VSlice/V0 は既定 off = 不可侵）
	// 🔴 v5.1 検収点（Ric 要求2）: bVSMode の単体確認を起動時ログで（[WARDEN] ACTIVE と同形式）。
	// BeginPlay 時点では未憑依のことがあるため Controller では絞らず、ワールドごとに1回だけ出す
	static TWeakObjectPtr<UWorld> VSLoggedWorld;
	if (VSLoggedWorld.Get() != GetWorld())
	{
		VSLoggedWorld = GetWorld();
		UE_LOG(LogTemp, Warning, TEXT("[VS] XGearPawn ACTIVE bVSMode=%s map=%s"),
		       bVSMode ? TEXT("true") : TEXT("false"), *GetWorld()->GetMapName());
	}
}

float AXGearPawn::HPn() const
{
	return FMath::Clamp(HP / HpMax, 0.f, 1.f);
}

// ---- docs/18 §7: クラス×進化の実効値 ------------------------------------------
// 🔴 v171 §1: 段ごとの係数の読み口（定義は下方 / 使用がこれより前に来るため前方宣言）
const float* XGearEvoVmax();
const float* XGearEvoMass();
const float* XGearEvoOmega();
extern int32 GXGearEvoFlat;
extern int32 GXGearEvoFlatProbe;   // 🔴 v199 §2 陰性対照
extern float GXGearKnockCapMps;    // 🔴 v199 §1
extern float GXGearKnockWallProbeM;

extern int32 GXGearIdleFwd;

float AXGearPawn::VMaxEff() const
{
	// v13 E-1: 寄生中は速度 −15%（凍結値ではなく CFG。失速へ押す圧であり即死ではない）
	// 🔴 v40 §2: 機体 profile の速度軸を最高速へ乗算（合計一定 = トレードオフ）
	return HndClass[HndClassIdx].VMax * XGearEvoVmax()[FMath::Clamp(EvoStage, 1, 3) - 1]
		* ((GXGearEvoFlatProbe != 0) ? (1.f + 0.01f * float(FMath::Clamp(EvoStage, 1, 3) - 1)) : 1.f)   // 🔴 v199 §2 陰性対照: 段ごとに +1%（EVOFLAT が ❌ になること）
		* ProfileSpeedMul(ProfileSpeedAxis())
		* (ItemBoostActive() ? V44::ItemBoostMul : 1.f)   // v44 §6: 加速アイテム（+15%/20s・自己強化）
		* DebuffSlowMul() * StealthSpeedMul();   // v27 D-3: 寄生は SLOW 族へ（min 合成・非乗算）。消灯は対価なので従来どおり乗算
}
float AXGearPawn::Omega0Eff() const
{
	// v9.1 設計変更6: ω0 ×1.25（機微性）。v9.2: preset 0 で v8.1 相当
	extern bool XGearUseV91Handling();
	return HndClass[HndClassIdx].Omega0Deg * XGearEvoOmega()[FMath::Clamp(EvoStage, 1, 3) - 1]
		* (XGearUseV91Handling() ? HND_V91OmegaMul : 1.f);
}
float AXGearPawn::AAccEff() const
{
	// v9.1 設計変更6: ×2.7（初速から速い）。v9.2: xgear.HandlingPreset 0 で v8.1 相当へ戻る
	extern bool XGearUseV91Handling();
	return HndClass[HndClassIdx].AAcc * (XGearUseV91Handling() ? HND_V91AccelMul : 1.f);
}
float AXGearPawn::KChargeEff() const { return HndClass[HndClassIdx].KCharge; }
float AXGearPawn::ENEff() const { return HndClass[HndClassIdx].EN; }
float AXGearPawn::MassEff() const
{
	return HndClass[HndClassIdx].Mass * XGearEvoMass()[FMath::Clamp(EvoStage, 1, 3) - 1];
}
float AXGearPawn::EdgeEff() const { return HndClass[HndClassIdx].Edge; }

// ---- v17 UI: アクションの可用性（HUD は判断せず読むだけ）--------------------------------
// 🔴 CD の割合は**定数側の尺**で割る。HUD にマジックナンバーを置かない
//    （置くと定数を変えたとき UI だけ古い尺で嘘をつく = 表示と実挙動の乖離）。
float AXGearPawn::DashReadyFrac() const
{
	return (DashCDT <= 0.f) ? 1.f
	                        : FMath::Clamp(1.f - DashCDT / FMath::Max(HND_DashCD, 0.01f), 0.f, 1.f);
}

float AXGearPawn::BurstReadyFrac() const
{
	return (BurstCDT <= 0.f) ? 1.f
	                         : FMath::Clamp(1.f - BurstCDT / FMath::Max(HND_BurstCD, 0.01f), 0.f, 1.f);
}

float AXGearPawn::StealthReadyFrac() const
{
	return (StealthCd <= 0.f) ? 1.f
	                          : FMath::Clamp(1.f - StealthCd / FMath::Max(STL_CdSec, 0.01f), 0.f, 1.f);
}

float AXGearPawn::StealthActiveFrac() const
{
	return FMath::Clamp(StealthT / FMath::Max(STL_DurSec, 0.01f), 0.f, 1.f);
}

float AXGearPawn::EffRpm() const
{
	// Flip 中 0.4s は RPMn ×0.60（AGILE のみ免除 = §4.3 signature）
	const bool bAgile = HndClassIdx == static_cast<int32>(EHndClass::Agile);
	return (FlipRpmT > 0.f && !bAgile) ? RPMn * HND_FlipRpmMul : RPMn;
}

bool AXGearPawn::TryBurst()
{
	// Spin Burst（docs/18 §4.2。ASSAULT signature: +0.35 / CD 1.2）
	// bHandlingV2 は要求しない: 徘徊機体（legacy 移動）も §7 で使用する（効果は RPM/スイープのみで互換）
	const bool bAssault = HndClassIdx == static_cast<int32>(EHndClass::Assault);
	const float CD = bAssault ? 1.2f : HND_BurstCD;
	if (BurstCDT > 0.f || Energy < HND_BurstEnergy || bDying)
	{
		return false;
	}
	SpendEnergy(HND_BurstEnergy);
	++GXGearHndBurstCount;
	BurstCDT = CD;
	BurstT = HND_BurstTau * 2.4f;          // 効果窓 ≈ 0.6s（体感値 = docs/18）
	RPMn = FMath::Min(RPMn + (bAssault ? 0.35f : HND_BurstRpm), HND_BurstCap);
	BurstYawT = HND_BurstYawDur;           // 反動: 逆回転側へ回頭（Tick で消費）
	Movement->Velocity *= (1.f - HND_BurstSpeedLoss);
	ShakeTimer = FMath::Max(ShakeTimer, 0.15f);
	if (GXGearHndBench)
	{
		BenchBurstPeak = RPMn;
	}
	UE_LOG(LogTemp, Log, TEXT("[HND] Burst 発動 RPMn=%.2f (cap %.2f) CD=%.1f 反動Δψ=%.0f°"),
	       RPMn, HND_BurstCap, CD, HND_BurstYaw);
	return true;
}

void AXGearPawn::ApplyRpmShock(float Amount)
{
	if (!bVSMode || IsImmune() || bDying)
	{
		return;
	}
	RPMn = FMath::Max(0.f, RPMn - Amount);
	UE_LOG(LogTemp, Log, TEXT("[MOB] RPMn ショック -%.2f → %.2f（失速への圧）"), Amount, RPMn);
}

void AXGearPawn::AddRpm(float Delta)
{
	RPMn = FMath::Clamp(RPMn + Delta, 0.f, HND_BurstCap);
}

void AXGearPawn::OnWallBounce(float VnMps, bool bObject)
{
	const bool bBulk = HndClassIdx == static_cast<int32>(EHndClass::Bulk);
	float Kwr = bBulk ? HND_WallKwrBulk : HND_WallKwr;
	if (bObject)
	{
		Kwr *= HND_ObjBounceRpmMul;   // v9.1 設計変更7: 弾んでも「止まらない」= 損失軽微
	}
	++GXGearHndBounceCount;
	AddRpm(-Kwr * VnMps / VMaxEff());
	ShakeTimer = FMath::Max(ShakeTimer, FMath::Clamp(VnMps / VMaxEff() * (bObject ? 0.5f : 1.f),
	                                                 0.08f, 0.5f));
	if (bObject)
	{
		// 短ヒットストップ + 火花（エアライドの「ぶつかる楽しさ」の最小表現）
		if (VnMps > 2.f && GetWorld())
		{
			GetWorld()->GetWorldSettings()->SetTimeDilation(0.05f);
			GXGearHitStopUntilReal = GetWorld()->GetRealTimeSeconds() + HND_ObjHitStop;
			// 🔴 v53 §4b: ここは長らく **DrawDebugLine で描かれた製品エフェクト**だった
			//   （CLAUDE.md §8「デバッグ線の常時描画は禁止」に実質抵触・鏡面床にも映らない）。
			//   物にこすった = **擦過**なので、進行方向を接触線として Graze 火花へ置き換える。
			//   xgear.V53 0 では旧デバッグ線に戻る（見えの一括ロールバックの一部）。
			if (XGearV53())
			{
				FVector Line = GetVelocity().GetSafeNormal();
				if (Line.IsNearlyZero()) { Line = GetActorForwardVector(); }
				AXGearShardBurst::SpawnBurst(GetWorld(),
				                             GetActorLocation() + Line * 0.6f * M2CM,
				                             FLinearColor(1.f, 0.90f, 0.55f),
				                             0.16f, &Line, V53::GrazeFanDeg,
				                             FMath::Clamp(VnMps / 8.f, 0.4f, 1.2f),
				                             EXGearSparkKind::Graze);
			}
			else
			{
				for (int32 i = 0; i < 6; ++i)
				{
					const FVector Dir = FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f),
					                            FMath::FRandRange(0.2f, 1.f)).GetSafeNormal();
					DrawDebugLine(GetWorld(), GetActorLocation(),
					              GetActorLocation() + Dir * FMath::FRandRange(60.f, 160.f),
					              FColor(255, 230, 140), false, 0.18f, 0, 3.f);
				}
			}
		}
		UE_LOG(LogTemp, Log, TEXT("[HND] obj反発 v_n=%.1fm/s e_n=%.2f RPMn→%.2f"),
		       VnMps, HND_ObjBounceEn, RPMn);
	}
	else
	{
		UE_LOG(LogTemp, Log, TEXT("[HND] 壁反発 v_n=%.1fm/s e_n=%.2f RPMn→%.2f"), VnMps, ENEff(), RPMn);
	}
	if (GXGearHndBench)
	{
		UE_LOG(LogTemp, Log, TEXT("[BENCH] bounce_vn=%.2f"), VnMps);
	}
}

void AXGearPawn::ConfigureAsBot()
{
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
}

FVector AXGearPawn::ScatterResetLocation() const
{
	// 個体ごとに決定的に異なる位置（同一点に重ねると同心カプセルの接触法線が退化して NaN を再生産する）
	const float Ang = (GetUniqueID() % 64) * (2.f * PI / 64.f);
	const float R = (6.f + (GetUniqueID() % 7)) * M2CM;   // 6〜12 m のリング
	return FVector(FMath::Cos(Ang) * R, FMath::Sin(Ang) * R, 150.f);
}

float AXGearPawn::CruiseEff() const
{
	// Cruise_eff = Cruise × (0.40 + 0.60 × HPn)  … docs/02 §1.2b（HP=速度を維持する能力）
	return Cruise * (CruiseHpFloor + CruiseHpSpan * HPn());
}

// 🔴 v124: メッシュに実際に入っているロール（スピンの Yaw を除いた「傾き」）。
//   Body の相対回転は Yaw(スピン)∘Fix(軸差) に LungeRoll を合成したものなので、
//   ここは**合成後の実値**を返す = 画面に出ている傾きそのもの。
// 🔴 v125: 地面を照らすもの（前照灯）の**ワールド**ロール。
//   機体が傾いても、地面に落ちる光は傾いてはいけない（光の言語 = 地面の円は地面に貼る）。
float AXGearPawn::HeadlightRollDeg() const
{
	return Headlight ? Headlight->GetComponentRotation().Roll : 0.f;
}

// 当たり判定の土台（Capsule）のロール。ここが動いたら判定が傾いている。
float AXGearPawn::CapsuleRollDeg() const
{
	return Capsule ? Capsule->GetComponentRotation().Roll : 0.f;
}

// 🔴 v131 / docs/67 §2: 被弾の揺れの入口。**ここを通らない揺れは存在しない**。
//   種別ごとに表（V131::Impact）を引くだけで、呼び出し側は強さを決めない
//   = 「強さだけ変えた表」になるのを構造で防ぐ。
void AXGearPawn::ApplyImpactShake(int32 Kind, const FVector& FromDirW, const TCHAR* Why)
{
	if (Kind < 0 || Kind >= int32(V131::EImpact::Max)) { return; }
	// 🔴 v175 §1: **揺れの原因を全数で数える**（docs/67 §2 = 揺れは被弾のみを運ぶ）。
	//   アイドリング前進で壁擦りが増えるので、壁由来の揺れが 1 件でも出たら語彙が壊れる。
	//   ここが唯一の入口なので、ここで数えれば漏れない。
	{
		static TMap<FString, int32> Causes;
		const FString W = Why ? FString(Why) : FString(TEXT("(無名)"));
		++Causes.FindOrAdd(W);
		static double LastLog = 0.0;
		const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
		if (Now - LastLog > 20.0)
		{
			LastLog = Now;
			FString S;
			int32 Wall = 0;
			for (const auto& KV : Causes)
			{
				S += FString::Printf(TEXT("%s=%d "), *KV.Key, KV.Value);
				if (KV.Key.Contains(TEXT("壁")) || KV.Key.Contains(TEXT("Wall"))
				    || KV.Key.Contains(TEXT("障害"))) { Wall += KV.Value; }
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHAKE-CAUSE] 揺れの原因（全数）: %s｜ 🔴 壁・障害物由来 **%d 件**（0 が条件）%s"),
			       *S, Wall, Wall == 0 ? TEXT("✅") : TEXT("🔴 FAIL 語彙が壊れている"));
		}
	}
	const V131::FImpactSpec& S = V131::Impact[Kind];
	// 🔴 弱い揺れが強い揺れを**上書きしない**（持続中に小さいのを受けても消えない）。
	const bool bStronger = (ImpactT <= 0.f) || (ImpactKind < 0)
		|| (S.AmpDeg >= V131::Impact[ImpactKind].AmpDeg);
	if (bStronger)
	{
		ImpactKind = Kind;
		ImpactDur = S.DurSec;
		ImpactT = S.DurSec;
	}
	else
	{
		ImpactT = FMath::Max(ImpactT, S.DurSec * 0.5f);
	}
	// 向き = 被弾方向が自分の右か左か（横から来たら横へ傾ぐ）
	const FVector D = FromDirW.GetSafeNormal2D();
	ImpactSide = D.IsNearlyZero()
		? 1.f
		: (FVector::DotProduct(GetActorRightVector(), D) >= 0.f ? 1.f : -1.f);
	++ImpactN;
	// 🔴 カメラの揺れは機体に**比例**させる（別系統にしない = 喧嘩しない）
	ShakeTimer = FMath::Max(ShakeTimer, S.DurSec * V131::ImpactCamK);
	XGearData::FRec(TEXT("impact"))
		.Add(TEXT("kind"), Kind).Add(TEXT("name"), FString(V131::ImpactName(Kind)))
		.Add(TEXT("amp"), S.AmpDeg).Add(TEXT("hz"), S.Hz).Add(TEXT("dur"), S.DurSec)
		.Add(TEXT("side"), ImpactSide).Add(TEXT("n"), ImpactN)
		.Add(TEXT("who"), GetName())
		.Emit();
	UE_LOG(LogTemp, Log,
	       TEXT("[IMPACT] %s が **%s** を喰らった（%s / 振幅 %.1f度 %.1fHz %.2fs）"),
	       *GetName(), V131::ImpactName(Kind), Why ? Why : TEXT("?"), S.AmpDeg, S.Hz, S.DurSec);
}

float AXGearPawn::GearMeshRollDeg() const
{
	// 🔴 合成後ではなく**傾けている入力**を返す（上のコメント参照）
	return GearBankDeg;
}

float AXGearPawn::SweepRadiusM() const
{
	float R = (SocketRadiusM + BladeLengthM) * EvolutionScale;
	if (BurstT > 0.f)
	{
		// docs/18 §4.2: Burst 中 ×1.20（BULK signature: ×1.4）
		R *= (HndClassIdx == static_cast<int32>(EHndClass::Bulk)) ? 1.4f : HND_BurstSweep;
	}
	return R;
}

FXGearClashParty AXGearPawn::MakeParty() const
{
	FXGearClashParty P;
	P.RPMn = bHandlingV2 ? EffRpm() : RPMn;              // v2: overdrive/Flip 損失込み（式は不変）
	P.MassRel = bHandlingV2 ? MassEff() : MassRel;
	P.EdgeSharpness = bHandlingV2 ? EdgeEff() : EdgeSharpness;
	P.SpinDir = SpinDir;
	P.Location = GetActorLocation();
	P.Forward = GetActorForwardVector();
	P.bBursting = IsBursting();
	return P;
}

// 🔴 docs/93 P0-1（Ric 2026-11-22）: PRISMFALL の走行跡（光の尾 1 本 + 床の筋）= 既定で出さない（黒い床の上で見えない帯 = 見えの変わらない軽さ・CC と同じ材の不具合）
static int32 GXGearPFTrail = 0;
static FAutoConsoleVariableRef CVarXGearPFTrail(TEXT("xgear.PFTrail"), GXGearPFTrail,
	TEXT("PRISMFALL 走行跡（L-A ビット 32 の光の尾 + 床の筋）: 0 = 出さない（既定・Ric 2026-11-22）/ 1 = 前の形（docs/70 §9）"));

void AXGearPawn::TickLATrail(float Dt)
{
	if (GXGearPFTrail == 0 && !bLATrailInit) { return; }   // 出さない間は帯の部品も作らず、毎フレームの仕事もしない
	XGEAR_GT_SCOPE("Pawn.TickLATrail");
	// 🔴 L-A ビット 32（docs/80 §9・§13.2）: PRISMFALL にも掛ける（値はモード別 = XGearTuning::LA::PF）。回転体 = 機体の向きでなく進む向きの後ろへ
	if (!bLATrailInit)
	{
		bLATrailInit = true;
		FXGearLATrailParams T;
		T.LifeSec = LA::PF::TrailLifeSec; T.WidthM = LA::PF::TrailWidthM; T.HeightM = LA::PF::TrailHeightM; T.BackM = LA::PF::TrailBackM;
		T.Emis = LA::PF::TrailEmis; T.Alpha = LA::PF::TrailAlpha; T.MinSpeedMps = LA::PF::TrailMinSpeed; T.bFloor = false;
		LATrail.Init(this, T, TEXT("LATrail"));
		FXGearLATrailParams F;
		F.LifeSec = LA::PF::StreakLifeSec; F.WidthM = LA::PF::StreakWidthM; F.HeightM = 0.03f; F.BackM = 0.2f;
		F.Emis = LA::PF::StreakEmis; F.Alpha = LA::PF::StreakAlpha; F.MinSpeedMps = LA::PF::TrailMinSpeed; F.bFloor = true;
		LAStreak.Init(this, F, TEXT("LAStreak"));
	}
	const bool bOn = GXGearPFTrail != 0 && XGearLookLA::OnFor(GetWorld(), XGearLookLA::Vfx);
	const FVector V = Movement ? Movement->Velocity : FVector::ZeroVector;
	const float Spd = V.Size2D() / 100.f;
	const float Yaw = V.Size2D() > 10.f ? V.Rotation().Yaw : GetActorRotation().Yaw;
	const FVector P = GetActorLocation();
	const float FloorZ = P.Z - (Capsule ? Capsule->GetScaledCapsuleHalfHeight() : 50.f);
	const FLinearColor C = GetTintColor();
	LATrail.Tick(Dt, P, Yaw, Spd, FloorZ, C, bOn && LA::PF::TrailEmis > 0.f);
	LAStreak.Tick(Dt, P, Yaw, Spd, FloorZ, C, bOn && LA::PF::StreakEmis > 0.f);
}

void AXGearPawn::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("Pawn.Tick");
	TickLATrail(DeltaSeconds);
	XGearLookLB::TickGearShadow(this);   // 🔴 Ric 2026-11-13: 機体は影を落とさない（PRISMFALL の機体と bot）
	// 🔴 v201 §0 計器: [CAM] は視点（PC->GetPlayerViewPoint = 前フレームの終わり）へ自機を射影する。自機の位置を移動の後に読むと、
	//   走っている間だけ v×dt 遠く出る（9.8 m/s で 11cm = 幅 −5%・中心 y −2.5）。枚の中のドームは停止と同じ大きさだった = 計器の偏り。
	if (Body && IsPlayerControlled())
	{
		CamInstrLoc0 = GetActorLocation();
		CamInstrBody0 = Body->Bounds.Origin;
		bCamInstr0 = true;
	}
	// ══════ 🔴 v166 §1: 識別色は**毎 tick で保つ**（docs/72 §1.2）══════
	//   イベント（生成時 / ApplyProfile 時）で塗る実装は**塗り残した** —
	//   実測で 9 機中 1 機しか色が変わらなかった（ライトの生成順と代入順が噛み合わない）。
	//   🔴 「いつ塗るか」を考えるより、**常に正しい値である**ようにする方が壊れない。
	//      賞金首など一時的な塗り替えは、その後の分岐が上書きするので干渉しない。
	if (UnderGlow && !IsPlayerControlled() && !bBounty)
	{
		const FColor Want = XGearGearHue(ProfileIdx).ToFColor(true);
		if (UnderGlow->GetLightColor() != Want) { UnderGlow->SetLightColor(Want); }
	}
	// v27 ダッシュ較正リグ（docs/18 §4.1b-5）: 予告への反応（遅延つき）を無人で再現する
	if (GXGearDashEscapeTest && !bWindupDashDone
	    && GetWorld()->GetTimeSeconds() >= WindupReactAt)
	{
		bWindupDashDone = true;
		const FVector Away = (GetActorLocation() - WindupFromCm).GetSafeNormal2D();
		if (!Away.IsNearlyZero())
		{
			EscapeYaw = Away.Rotation().Yaw;
			SetActorRotation(FRotator(0.f, EscapeYaw, 0.f));   // radial-out を向く
		}
		if (TriggerDash(TEXT("EscapeRig")))
		{
			// 🔴 初版の欠陥: 向きを 1 回セットしても **AutoPilot が次 tick で再操舵して戻す**
			//    （実測 脱出 4/16 = ダッシュが任意方向へ吐かれていた）。窓の間は毎 tick 維持する。
			EscapeSteerUntil = GetWorld()->GetTimeSeconds() + 1.2;
		}
	}
	if (GXGearDashEscapeTest && GetWorld()->GetTimeSeconds() < EscapeSteerUntil)
	{
		SetActorRotation(FRotator(0.f, EscapeYaw, 0.f));   // リグ専用: 脱出方向を保持
	}
	// ---- v29 改訂3: アタックランの計時・通過検知・周回検知（docs/18 §8b-3 の受入条件）----
	AttackRunT = FMath::Max(0.f, AttackRunT - DeltaSeconds);
	if (AActor* LT29 = LockTarget.Get())
	{
		const FVector To = LT29->GetActorLocation() - GetActorLocation();
		const float DistM = To.Size2D() / M2CM;
		const float Bearing = To.GetSafeNormal2D().Rotation().Yaw;
		// 通過 = 接近から離反へ転じ、最近接が近距離帯（= すれ違った）
		if (ARunPrevDistM >= 0.f && DistM > ARunPrevDistM + 0.02f
		    && ARunPrevDistM < SweepRadiusM() * 3.f + 2.f)
		{
			const double Now29 = GetWorld()->GetTimeSeconds();
			if (Now29 - ARunLastPassT > 1.0)
			{
				++ARunPasses;
				UE_LOG(LogTemp, Warning,
				       TEXT("[ARUN] 通過 #%d（最近接 %.1fm / 前回通過から %.1fs）周回累積リセット"),
				       ARunPasses, ARunPrevDistM,
				       ARunLastPassT > 0.0 ? float(Now29 - ARunLastPassT) : 0.f);
				ARunLastPassT = Now29;
				ARunOrbitAcc = 0.f;   // 通過 = 周回ではない
			}
		}
		// 🔴 周回検知: 4〜14m 帯に居続けたまま方位角だけが溜まる = 「敵の周りを回っているのみ」
		if (ARunPrevBearing < 1e8f && DistM > 4.f && DistM < 14.f)
		{
			ARunOrbitAcc += FMath::FindDeltaAngleDegrees(ARunPrevBearing, Bearing);
			if (FMath::Abs(ARunOrbitAcc) >= 360.f)
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[ARUN] 🔴 周回検知（%.0f° 通過なし）— 乱切りが成立していない"),
				       ARunOrbitAcc);
				ARunOrbitAcc = 0.f;
			}
		}
		ARunPrevBearing = Bearing;
		ARunPrevDistM = DistM;
		// リグ v2（v29 実測の是正）: 初版は「LockTest 任せ + 正対ゲート」で **突入 0**。
		// ① ロックが soft（機体）ばかりで PE を掴まない ② autopilot 操舵で正対が揃わない。
		// → リグは**自己完結**にする: 対象へ機首を直接向け（レール外）、掠めオフセットつきで突入する。
		//    掠め（±2.2m 交互）= 正面衝突は mob の物理ブロックで**止まる**ため、すれ違いにならない。
		if (GXGearARunTest && Cast<AXGearMob>(LT29))
		{
			if (AttackRunT <= 0.f)
			{
				SetActorRotation(FRotator(0.f, Bearing, 0.f));   // リグ操舵（経路非依存）
			}
			if (AttackRunT <= 0.f && BurstCDT <= 0.f && DistM < ARUN_RigRangeM)
			{
				const bool bFired29 = TryBurst();
				if (bFired29)
				{
					const FVector Right29 = FRotator(0.f, Bearing, 0.f).RotateVector(FVector::RightVector);
					const float Side29 = (ARunPasses % 2 == 0) ? 1.f : -1.f;   // 交互に左右を掠める
					const FVector Aim29 = LT29->GetActorLocation()
						+ Right29 * Side29 * 2.2f * M2CM - GetActorLocation();
					AttackRunT = ARUN_Sec;
					AttackRunYaw = Aim29.GetSafeNormal2D().Rotation().Yaw;
					SetActorRotation(FRotator(0.f, AttackRunYaw, 0.f));
					UE_LOG(LogTemp, Log, TEXT("[ARUN] リグ突入 → %s（%.1fm / 掠め %+0.1fm）"),
					       *LT29->GetName(), DistM, Side29 * 2.2f);
				}
			}
		}
	}
	else
	{
		ARunPrevDistM = -1.f;
		ARunPrevBearing = 1e9f;
		ARunOrbitAcc = 0.f;
		// リグ: 未ロックなら最寄りの生存 PE を掴む（LockTest に依存しない = mode0 の PE ハードを再現）
		if (GXGearARunTest)
		{
			AXGearMob* Near29 = nullptr;
			float BestD29 = 60.f;
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				if (It->MobState == EMobState::Dead)
				{
					continue;
				}
				const float D29 = FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) / M2CM;
				if (D29 < BestD29)
				{
					BestD29 = D29;
					Near29 = *It;
				}
			}
			if (Near29)
			{
				LockTarget = Near29;
				bLockHard = true;
				UE_LOG(LogTemp, Log, TEXT("[ARUN] リグ捕捉 %s（%.0fm / PE ハード相当）"),
				       *Near29->GetName(), BestD29);
			}
		}
	}

	// v27 LockTest リグ: UpdateLockOn は人間入力経路（PollInput）にあり **AutoPilot では呼ばれない**
	// （実測 [LOCK] 0 件で発覚）。リグ有効時は Tick からも回す（二重呼びは辺検出で無害）。
	if (GXGearLockTest > 0.f)
	{
		if (APlayerController* LPC = Cast<APlayerController>(GetController()))
		{
			UpdateLockOn(LPC);
		}
	}
	// v28 TURF: CD 減算 + 縄張りリグ（docs/31 v2 §8。そらし→吸収→段階→免疫 を 2 体で実証）
	TurfCdT = FMath::Max(0.f, TurfCdT - DeltaSeconds);
	if (Cast<APlayerController>(GetController()))
	{
		const float SesT = float(GetWorld()->GetTimeSeconds());
		static bool bT0Done = false;       // T0: 縄張り生成 + A(8m)/B(13m) ホールド + A に寄生
		static bool bADone = false;        // T0+6: A が自球を差し出す（そらし → 吸収 → 段階2）
		static bool bBDone = false;        // T0+19: B も差し出す（→ 段階3）※B の消灯検証の後
		static TWeakObjectPtr<AXGearPawn> AgentA;
		static TWeakObjectPtr<AXGearPawn> AgentB;
		if (GXGearTurfTest > 0.f && !bT0Done && SesT >= GXGearTurfTest)
		{
			bT0Done = true;
			TArray<AXGearPawn*> Near;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				if (*It != this && !It->IsDying())
				{
					Near.Add(*It);
				}
			}
			Near.Sort([this](const AXGearPawn& X, const AXGearPawn& Y)
			{
				return FVector::DistSquared2D(X.GetActorLocation(), GetActorLocation())
					< FVector::DistSquared2D(Y.GetActorLocation(), GetActorLocation());
			});
			if (Near.Num() >= 1)
			{
				AgentA = Near[0];
				Near[0]->DebugHoldAt(GetActorLocation() + FVector(8.f * M2CM, 0.f, 100.f), 40.f);
				Near[0]->AttachParasite(TEXT("TurfTest リグ（D-3 = 寄生×球の同時付与）"));
			}
			if (Near.Num() >= 2)
			{
				AgentB = Near[1];
				Near[1]->DebugHoldAt(GetActorLocation() + FVector(0.f, 13.f * M2CM, 100.f), 40.f);
			}
			TryLaunchTurf(TEXT("TurfTest リグ = 縄張り生成"), 0.f);   // v37: 在地（力学検証は着点非依存）
		}
		if (bT0Done && !bADone && SesT >= GXGearTurfTest + 6.f)
		{
			bADone = true;
			if (AXGearPawn* A = AgentA.Get())
			{
				A->TryLaunchTurf(TEXT("リグ = A が通行料を差し出す（そらし）"), 0.f);
			}
		}
		if (bT0Done && !bBDone && SesT >= GXGearTurfTest + 19.f)
		{
			bBDone = true;
			if (AXGearPawn* B = AgentB.Get())
			{
				B->TryLaunchTurf(TEXT("リグ = B も通行料を差し出す（段階3へ）"), 0.f);
			}
		}
		if (GXGearTurfStealthTest > 0.f && SesT >= GXGearTurfStealthTest
		    && SesT < GXGearTurfStealthTest + DeltaSeconds * 2.f)
		{
			if (AXGearPawn* HB = AgentB.Get())
			{
				HB->StealthT = 6.f;   // D-2: 消灯した非貢献者は撃たれない（維持の確認）
				UE_LOG(LogTemp, Warning,
				       TEXT("[TURF] リグ: 的 %s を消灯 6s（D-2 = 非貢献者でも照射が止まるはず）"),
				       *HB->GetName());
			}
		}
	}
	// ---- v35 ShotTest リグ（docs/36 §7: PE 無効・対機体 KB・失速導線・GC 跨ぎを 1 ランで）----
	if (GXGearShotTest > 0.f && Cast<APlayerController>(GetController()))
	{
		const float BSes = float(GetWorld()->GetTimeSeconds());
		static TWeakObjectPtr<AXGearMob> ShotTgt;
		static TWeakObjectPtr<AXGearPawn> KbTgt;
		static TWeakObjectPtr<AXGearPawn> KbTgt2;   // v36: 遠距離の的（12m 境界 A/B）
		static FVector ShotPinLoc = FVector::ZeroVector;
		static int32 BPhase = 0;   // 0=未発火 1=弾幕A(対PE無効) 2=弾幕B(対機体KB) 3=撃ち尽くし 4=判定済み
		static float BStartT = 0.f;
		static int32 AFired = 0, AVoid0 = 0, BFired = 0, BHits0 = 0;
		static float PeHp0 = -1.f;
		if (BPhase == 0 && BSes >= GXGearShotTest)
		{
			float BestD = 1e9f;
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				// V1g の教訓: 的は 6〜60m 帯から選び、その場にピン（リーシュ超過 = Return を避ける）
				if (It->MobState == EMobState::Dead || It->MobState == EMobState::Return)
				{
					continue;
				}
				const float D = FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) / M2CM;
				if (D >= 6.f && D <= 60.f && D < BestD)
				{
					BestD = D;
					ShotTgt = *It;
				}
			}
			if (ShotTgt.IsValid())
			{
				BPhase = 1;
				BStartT = BSes;
				ShotPinLoc = ShotTgt->GetActorLocation();
				DebugHoldAt(GetActorLocation(), 9.f);
				AFired = XGearShot::Stats().Fired;
				AVoid0 = XGearShot::Stats().PEVoidHits;
				PeHp0 = ShotTgt->TurfHp();
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHOT] リグ開始 t=%.0fs（的PE=%s %.0fm ピン / 弾幕A = PE 無効の実証 = "
				            "HP 前後一致を読む）"),
				       BSes, *ShotTgt->GetName(), BestD);
			}
		}
		if (BPhase >= 1 && BPhase <= 3)
		{
			if (AXGearMob* T = ShotTgt.Get(); T && T->MobState != EMobState::Dead)
			{
				T->SetActorLocation(ShotPinLoc);   // ピン（毎 tick = AI 移動を打ち消す）
			}
		}
		if (BPhase == 1)
		{
			if (ShotFireT <= 0.f && ShotTgt.IsValid())
			{
				const FVector Aim =
					(ShotTgt->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
				if (TryFireShot(TEXT("リグA 対PE"), &Aim))
				{
					ShotFireT = SHOT_FireSec;
				}
			}
			if (BSes >= BStartT + 1.6f)
			{
				BPhase = 2;
				AFired = XGearShot::Stats().Fired - AFired;
				AVoid0 = XGearShot::Stats().PEVoidHits - AVoid0;
				const float PeHp1 = ShotTgt.IsValid() ? ShotTgt->TurfHp() : -1.f;
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHOT] リグ: 弾幕A 終了（射出 %d / PE 着弾 %d / HP %.0f→%.0f %s）→ "
				            "対機体 KB へ"),
				       AFired, AVoid0, PeHp0, PeHp1,
				       FMath::IsNearlyEqual(PeHp0, PeHp1, 0.1f)
				           ? TEXT("✅ 不変 = PE 無効") : TEXT("🔴 変動 = §1 違反"));
				// v36（docs/37 §3・§5）: KB 的を**二的**（近接帯 10.5m / 遠距離 14.5m）に —
				// 12m 境界の A/B（命中半径 1.2m のブレを跨がない配置。境界の精度は
				// [SHOT] 命中行の**飛行距離実測**が担う = 配置精度と判定精度の分離）
				FActorSpawnParameters RigSP;
				RigSP.SpawnCollisionHandlingOverride =
					ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
				const FVector Fw = GetActorForwardVector().GetSafeNormal2D();
				const FVector Right = FVector::CrossProduct(FVector::UpVector, Fw).GetSafeNormal2D();
				KbTgt = GetWorld()->SpawnActor<AXGearPawn>(
					AXGearPawn::StaticClass(),
					GetActorLocation() + Fw * 10.5f * M2CM - Right * 2.5f * M2CM
						+ FVector(0, 0, 150.f),
					FRotator::ZeroRotator, RigSP);
				KbTgt2 = GetWorld()->SpawnActor<AXGearPawn>(
					AXGearPawn::StaticClass(),
					GetActorLocation() + Fw * 14.5f * M2CM + Right * 2.5f * M2CM
						+ FVector(0, 0, 150.f),
					FRotator::ZeroRotator, RigSP);
				if (KbTgt.IsValid())
				{
					KbTgt->ApplyGearScale(V9GearScale);
				}
				if (KbTgt2.IsValid())
				{
					KbTgt2->ApplyGearScale(V9GearScale);
				}
				BFired = XGearShot::Stats().Fired;
				BHits0 = XGearShot::Stats().GearHits;
			}
		}
		if (BPhase == 2)
		{
			// v37 不具合41b: KB の「実効」計器 — ①最大被押し速度（物理層に乗った証明）
			// ②射線方向の正味変位（ボットの操舵補正に打ち消されていないかの証明）
			static FVector BLoc0A = FVector::ZeroVector, BLoc0B = FVector::ZeroVector;
			static float BMaxSpdA = 0.f, BMaxSpdB = 0.f;
			static bool BDispInit = false;
			if (!BDispInit)
			{
				BDispInit = true;
				BLoc0A = KbTgt.IsValid() ? KbTgt->GetActorLocation() : FVector::ZeroVector;
				BLoc0B = KbTgt2.IsValid() ? KbTgt2->GetActorLocation() : FVector::ZeroVector;
			}
			if (KbTgt.IsValid())
			{
				BMaxSpdA = FMath::Max(BMaxSpdA, KbTgt->GetVelocity().Size2D() / M2CM);
			}
			if (KbTgt2.IsValid())
			{
				BMaxSpdB = FMath::Max(BMaxSpdB, KbTgt2->GetVelocity().Size2D() / M2CM);
			}
			if (ShotFireT <= 0.f)
			{
				// 交互に撃つ（近接帯 → チップあり全力 KB / 遠距離 → 減衰 KB・チップなし）
				AXGearPawn* Tgt = ((XGearShot::Stats().Fired % 2) == 0)
					? KbTgt.Get() : KbTgt2.Get();
				if (!Tgt)
				{
					Tgt = KbTgt.IsValid() ? KbTgt.Get() : KbTgt2.Get();
				}
				if (Tgt)
				{
					const FVector Aim =
						(Tgt->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
					if (TryFireShot(TEXT("リグB 対機体"), &Aim))
					{
						ShotFireT = SHOT_FireSec;
					}
				}
			}
			if (BSes >= BStartT + 4.6f)
			{
				BPhase = 3;
				BFired = XGearShot::Stats().Fired - BFired;
				BHits0 = XGearShot::Stats().GearHits - BHits0;
				const float KbSpdA = KbTgt.IsValid() ? KbTgt->GetVelocity().Size2D() / M2CM : -1.f;
				const float KbSpdB = KbTgt2.IsValid() ? KbTgt2->GetVelocity().Size2D() / M2CM : -1.f;
				const float RpmA = KbTgt.IsValid() ? KbTgt->RPMn : -1.f;
				const float RpmB = KbTgt2.IsValid() ? KbTgt2->RPMn : -1.f;
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHOT] リグ: 弾幕B 終了（射出 %d / 命中 %d / 近接的(10.5m) 残速 %.1fm/s "
				            "RPMn %.3f = チップ跡 / 遠的(14.5m) 残速 %.1fm/s RPMn %.3f = 不削・減衰 KB。"
				            "帯別の実距離は [SHOT] 命中行）→ 撃ち尽くし導線へ"),
				       BFired, BHits0, KbSpdA, RpmA, KbSpdB, RpmB);
				// 変位は射線（自機→的）成分で読む（ボット自走は方向無作為 = 射線成分に埋もれない）
				auto AlongM = [&](const TWeakObjectPtr<AXGearPawn>& T, const FVector& L0)
				{
					if (!T.IsValid() || L0.IsNearlyZero())
					{
						return -1.f;
					}
					const FVector Ray = (L0 - GetActorLocation()).GetSafeNormal2D();
					return float(FVector::DotProduct(T->GetActorLocation() - L0, Ray) / M2CM);
				};
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHOT] リグ 41b: 被押しの実効 — 最大速度 A %.1f / B %.1f m/s・"
				            "射線方向変位 A %+.2f / B %+.2f m（drive=%s。速度が乗って変位が小さければ"
				            "操舵補正が打ち消している）"),
				       BMaxSpdA, BMaxSpdB, AlongM(KbTgt, BLoc0A), AlongM(KbTgt2, BLoc0B),
				       GXGearAutoPilot ? TEXT("ON") : TEXT("OFF"));
			}
		}
		if (BPhase == 3)
		{
			// 失速導線: 拒否が出るまで実レートで撃ち続ける（RPM 回復と競争 = 実挙動そのもの）
			if (ShotFireT <= 0.f)
			{
				if (TryFireShot(TEXT("リグ 撃ち尽くし")))
				{
					ShotFireT = SHOT_FireSec;
				}
			}
			if (BSes >= BStartT + 11.f)
			{
				BPhase = 4;
				const float Spd = GetVelocity().Size2D() / M2CM;
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHOT] リグ判定: 対PE %d 発 → 着弾 %d・全て無効 / 対機体 KB %d/%d / "
				            "失速導線 拒否 %d 回・RPMn %.2f・速度 %.1fm/s（%s）"),
				       AFired, AVoid0, BHits0, BFired,
				       XGearShot::Stats().DryRefusals, RPMn, Spd,
				       XGearShot::Stats().DryRefusals > 0
				           ? (Spd > 1.f ? TEXT("✅ 射出不可でも移動は残る = §2b.2")
				                        : TEXT("⚠ 速度も低い — AutoPilot 状態を確認"))
				           : TEXT("⚠ 拒否に到達せず（回復が勝った = 設計値の帯を報告）"));
			}
		}
		// ---- 不具合39 再現リグ（v34.2）: 判定の 30s 後に**第2斉射** ----
		// 弾ゼロの空白期間にエンジンの定期 GC（既定 61.1s）が挟まると、刃メッシュの静的
		// キャッシュが回収済みを指す。人間の断続射出（Ric 実走 t≈120.6s のクラッシュ）を
		// 無人で再現する恒久ガード。gc.ForceCollectGarbageEveryFrame 1 で決定論化できる。
		if (BPhase == 4 && BSes >= BStartT + 41.f)
		{
			BPhase = 5;
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHOT] リグ: 第2斉射 開始（GC 跨ぎ = 不具合39 の再現点。ここで落ちたら"
			            "メッシュキャッシュが回収されている）"));
		}
		if (BPhase == 5)
		{
			if (ShotFireT <= 0.f && TryFireShot(TEXT("リグ 第2斉射")))
			{
				ShotFireT = SHOT_FireSec;
			}
			if (BSes >= BStartT + 43.f)
			{
				BPhase = 6;
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHOT] リグ: 第2斉射 終了（累計射出 %d / GC 跨ぎ後も射出・破棄が生存 = "
				            "不具合39 非再現）"),
				       XGearShot::Stats().Fired);
			}
		}
	}
	// ---- v35 NetTest リグ（docs/36 §7: 境界 A/B = 2.19m 成立 vs 2.21m 不足を無人実証）----
	if (GXGearNetTest > 0.f && Cast<APlayerController>(GetController()))
	{
		const float NSes = float(GetWorld()->GetTimeSeconds());
		static int32 NPhase = 0;
		static TWeakObjectPtr<AXGearMob> NetA, NetB;
		static FVector NPinA = FVector::ZeroVector, NPinB = FVector::ZeroVector;
		if (NPhase == 0 && NSes >= GXGearNetTest)
		{
			// 的 2 体は**リグが配置**する（初版は 8〜60m 帯の自然分布に依存 → 射程 28m 超えで
			// 届かず「捕獲 0」の偽陰性 + そもそも 2 体が帯に居ない空転を実測 → 決定論へ是正。
			// ピンでの移動は既存リグの確立手法 = テレポート配置も同族）
			TArray<AXGearMob*> Alive;
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				if (It->MobState != EMobState::Dead && It->MobState != EMobState::Return)
				{
					Alive.Add(*It);
				}
			}
			if (Alive.Num() >= 2)
			{
				NPhase = 1;
				NetA = Alive[0];
				NetB = Alive[1];
				GXGearNetRigSizeM = 2.2f;
				const FVector Fw = GetActorForwardVector().GetSafeNormal2D();
				const FVector Right = FVector::CrossProduct(FVector::UpVector, Fw).GetSafeNormal2D();
				NPinA = GetActorLocation() + Fw * 15.f * M2CM - Right * 4.f * M2CM;
				NPinB = GetActorLocation() + Fw * 15.f * M2CM + Right * 4.f * M2CM;
				NetA->RigSetSpanOverride(2.19f);
				NetB->RigSetSpanOverride(2.21f);
				NetA->RigMoveHome(NPinA);   // 巣ごと移送（リーシュ超過 = Return 無敵を作らない）
				NetB->RigMoveHome(NPinB);
				DebugHoldAt(GetActorLocation(), 10.f);
				UE_LOG(LogTemp, Warning,
				       TEXT("[NET] リグ開始 t=%.0fs（ネット 2.20m 固定 / 的A %.2fm・的B %.2fm を "
				            "前方 15m へ配置 = 境界 A/B）"),
				       NSes, 2.19f, 2.21f);
			}
		}
		if (NPhase >= 1 && NPhase <= 3)
		{
			if (AXGearMob* T = NetA.Get(); T && T->MobState != EMobState::Dead)
			{
				T->SetActorLocation(NPinA);
			}
			if (AXGearMob* T = NetB.Get(); T && T->MobState != EMobState::Dead)
			{
				T->SetActorLocation(NPinB);
			}
		}
		if (NPhase == 1 && NetCdT <= 0.f && NetA.IsValid())
		{
			const FVector Aim = (NetA->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			TryLaunchNet(TEXT("リグ 境界A(2.19)"), &Aim);
			NPhase = 2;
		}
		else if (NPhase == 2 && NetCdT <= 0.f && NetB.IsValid())
		{
			const FVector Aim = (NetB->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			TryLaunchNet(TEXT("リグ 境界B(2.21)"), &Aim);
			NPhase = 3;
		}
		else if (NPhase == 3 && NetCdT <= 0.f)
		{
			NPhase = 4;
			GXGearNetRigSizeM = 0.f;
			if (NetB.IsValid())
			{
				NetB->RigSetSpanOverride(0.f);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[NET] リグ判定: 捕獲 %d / サイズ不足 %d（A=捕獲・B=不足が 1 件ずつ = "
			            "境界 2cm の機械証明）"),
			       XGearNet::Stats().Captures, XGearNet::Stats().SizeRefusals);
		}
	}
	// ---- v35 SmtxTest リグ（docs/35 §6: 境界 r6・転倒 2.5s・自爆・回避帯を無人実証）----
	if (GXGearSmtxTest > 0.f && Cast<APlayerController>(GetController()))
	{
		const float SSes = float(GetWorld()->GetTimeSeconds());
		static int32 SPhase = 0;
		static float SStart = 0.f;
		static TWeakObjectPtr<AXGearPawn> DA, DB, DC;   // 境界内 / 境界外 / 回避者
		static FVector DPinA = FVector::ZeroVector, DPinB = FVector::ZeroVector;
		static int32 EscN = 0, EscOk = 0, ThrowI = 0;
		static float NextThrowT = 0.f;
		static double ReactAt = -1.0;
		static bool bReacted = true;
		auto SpawnDummy = [&](const FVector& Loc) -> AXGearPawn*
		{
			FActorSpawnParameters SPD;
			SPD.SpawnCollisionHandlingOverride =
				ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
			AXGearPawn* D = GetWorld()->SpawnActor<AXGearPawn>(
				AXGearPawn::StaticClass(), Loc + FVector(0, 0, 150.f), FRotator::ZeroRotator, SPD);
			if (D)
			{
				D->ApplyGearScale(V9GearScale);
			}
			return D;
		};
		auto ThrowAt = [&](const FVector& Dir2D, float RangeM)
		{
			bSemtexHeld = true;   // リグ付与（湧き→拾得の実証は 8 分無人ラン側が担う）
			FActorSpawnParameters SPX;
			SPX.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			if (AXGearSemtexProj* Proj = GetWorld()->SpawnActor<AXGearSemtexProj>(
					AXGearSemtexProj::StaticClass(),
					GetActorLocation() + FVector(0, 0, 80.f), FRotator::ZeroRotator, SPX))
			{
				Proj->Init(this, Dir2D, RangeM);
				bSemtexHeld = false;
			}
		};
		if (SPhase == 0 && SSes >= GXGearSmtxTest)
		{
			SPhase = 1;
			SStart = SSes;
			DebugHoldAt(GetActorLocation(), 40.f);
			const FVector Fw = GetActorForwardVector().GetSafeNormal2D();
			const FVector Right = FVector::CrossProduct(FVector::UpVector, Fw).GetSafeNormal2D();
			const FVector Land = GetActorLocation() + Fw * 18.f * M2CM;
			// 横 5.0 / 7.2m = 実着地の前方ずれ（+1.7m 実測）に頑健な内/外配置。境界の cm 精度は
			// 実爆心基準の判定行（実距離 vs r6.00）が担う = 配置精度と判定精度の分離
			DA = SpawnDummy(Land + Right * 5.0f * M2CM);
			DB = SpawnDummy(Land - Right * 7.2f * M2CM);
			if (DA.IsValid())
			{
				DPinA = DA->GetActorLocation();
			}
			if (DB.IsValid())
			{
				DPinB = DB->GetActorLocation();
			}
			ThrowAt(Fw, 18.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[SMTX] リグ開始 t=%.0fs（着地予定から 5.9m / 6.1m に的 = 境界 A/B。"
			            "投擲 18m 固定）"),
			       SSes);
		}
		if (SPhase == 1)
		{
			if (AXGearPawn* D = DA.Get(); D && !D->IsFlipped())
			{
				D->SetActorLocation(DPinA);
			}
			if (AXGearPawn* D = DB.Get())
			{
				D->SetActorLocation(DPinB);
			}
			if (SSes >= SStart + 4.f)
			{
				SPhase = 2;
				// 判定は**実爆心**からの実距離で（着弾精度とは独立に「半径 r6 の内外 ⟺ 転倒」の
				// 意味論を証明する = 計器の独立。初走で意図着地基準の偽陰性を出した是正）
				const FVector BC = XGearSmtx::LastBlastCenter();
				const float DistA = DA.IsValid() ? FVector::Dist2D(DPinA, BC) / M2CM : -1.f;
				const float DistB = DB.IsValid() ? FVector::Dist2D(DPinB, BC) / M2CM : -1.f;
				const bool bAIn = DistA >= 0.f && DistA <= SMTX_RadiusM;
				const bool bAFlip = DA.IsValid() && DA->FlipCount > 0;
				const bool bBIn = DistB >= 0.f && DistB <= SMTX_RadiusM;
				const bool bBFlip = DB.IsValid() && DB->FlipCount > 0;
				UE_LOG(LogTemp, Warning,
				       TEXT("[SMTX] リグ: 境界判定（実爆心基準）A %.2fm（%s）→ %s / "
				            "B %.2fm（%s）→ %s"),
				       DistA, bAIn ? TEXT("内 = 転倒すべき") : TEXT("外 = 無事のはず"),
				       (bAIn == bAFlip) ? TEXT("✅ 一致") : TEXT("🔴 不一致"),
				       DistB, bBIn ? TEXT("内 = 転倒すべき") : TEXT("外 = 無事のはず"),
				       (bBIn == bBFlip) ? TEXT("✅ 一致") : TEXT("🔴 不一致"));
				// 自爆の実証: リグ専用の短投 4m（製品帯 15〜40 の外 = リグだから許す）
				ThrowAt(GetActorForwardVector().GetSafeNormal2D(), 4.f);
			}
		}
		if (SPhase == 2 && SSes >= SStart + 7.f)
		{
			SPhase = 3;
			UE_LOG(LogTemp, Warning, TEXT("[SMTX] リグ: 自爆判定 = %s（公平則 docs/35 §1）"),
			       FlipCount > 0 ? TEXT("転倒 ✅") : TEXT("🔴 転倒せず"));
			DC = SpawnDummy(GetActorLocation()
			                + GetActorForwardVector().GetSafeNormal2D() * 20.f * M2CM);
			NextThrowT = SStart + 10.f;
		}
		if (SPhase == 3 && ThrowI < 4 && SSes >= NextThrowT && DC.IsValid() && !IsFlipped())
		{
			const FVector To = (DC->GetActorLocation() - GetActorLocation());
			const float R = To.Size2D() / M2CM;
			ThrowAt(To.GetSafeNormal2D(), FMath::Clamp(R, SMTX_ThrowMinM, SMTX_ThrowMaxM));
			// 回避者の反応 = **飛行中の弾の光**を見てから抜ける（docs/35 §2 = 予告の本体は
			// 投擲者色の飛翔光。着地光 0.3s だけでは爆心から r6 を抜けるのは物理的に不可能 =
			// リグ初走 0/4 の実測で確定）。着弾の 0.6/0.9/1.2/1.5s 前に反応する系列 =
			// 回避猶予の較正曲線（v27 ダッシュ較正と同法・帯 = 全滅でも全生でもないこと）
			const float G = 980.f;
			const float V0 = FMath::Sqrt(G * FMath::Clamp(R, SMTX_ThrowMinM, SMTX_ThrowMaxM) * M2CM);
			const float Tf = 2.f * V0 * FMath::Sin(PI / 4.f) / G;
			// 反応窓 0.8/1.3/1.8/2.3s 前（初版 0.6〜1.5 は減速込みの実移動が 6m に届かず 0/4 =
			// 全滅端に張り付いた → 帯が出る窓へ拡張。曲線ごと報告する）
			ReactAt = SSes + FMath::Max(0.1f, Tf - (0.8f + 0.5f * ThrowI));
			bReacted = false;
			NextThrowT = SSes + 6.f;   // FLIP 2.5s + 整定を待って次投
			++ThrowI;
		}
		if (SPhase == 3 && !bReacted && ReactAt > 0.0 && SSes >= ReactAt && DC.IsValid())
		{
			bReacted = true;
			const FVector Away =
				(DC->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			// ダッシュ相当の離脱 Δv + **持続駆動**（実プレイヤーは走り続ける。初版はインパルス
			// のみで無入力減速に食われ 0/4 = 全滅端。SetBotDrive で人間の逃げ方を模す）
			DC->Movement->AddVelocityCms(Away * HND_DashDv * M2CM);
			DC->SetBotDrive(Away, true, false);
			++EscN;
		}
		if (SPhase == 3 && ThrowI >= 4 && SSes >= NextThrowT)
		{
			SPhase = 4;
			EscOk = EscN - (DC.IsValid() ? DC->FlipCount : EscN);
			UE_LOG(LogTemp, Warning,
			       TEXT("[SMTX] リグ判定: 回避 %d/%d（0%% でも 100%% でもないこと = docs/35 §6 の帯）/ "
			            "転倒尺の実測は [SMTX] FLIP 起床 行 / 湧き %d・拾得 %d は無人ラン集計"),
			       EscOk, EscN, XGearSmtx::Stats().Spawned, XGearSmtx::Stats().Picked);
		}
	}
	// ---- v36 AimGridTest（docs/37 §5: クリック画面座標 → 着弾方向の一致・四隅含む 9+3 点）----
	// ---- v37 実写リグ: turf 前方射出 vs semtex 放物線（同画角・軌道/SE/VFX の差別化実写）----
	if (GXGearTrajDiag > 0.f && Cast<APlayerController>(GetController()))
	{
		const float TSes = float(GetWorld()->GetTimeSeconds());
		static int32 TDPhase = 0;
		if (TDPhase == 0 && TSes >= GXGearTrajDiag)
		{
			TDPhase = 1;
			DebugHoldAt(GetActorLocation(), 12.f);
			TryLaunchTurf(TEXT("TrajDiag = 前方射出の実写"));   // 製品既定 = 前方低伸 10m
			UE_LOG(LogTemp, Warning,
			       TEXT("[TRAJ] リグ: turf 前方射出（低伸 10m）→ +2.5s に semtex 25m（高放物線）。"
			            "同画角の実写で軌道・SE・VFX を突き合わせる"));
		}
		if (TDPhase == 1 && TSes >= GXGearTrajDiag + 2.5f)
		{
			TDPhase = 2;
			FActorSpawnParameters SPX;
			SPX.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			if (AXGearSemtexProj* Proj = GetWorld()->SpawnActor<AXGearSemtexProj>(
					AXGearSemtexProj::StaticClass(),
					GetActorLocation() + FVector(0, 0, 80.f), FRotator::ZeroRotator, SPX))
			{
				Proj->Init(this, GetActorForwardVector(), 25.f);
			}
		}
	}
	// ---- v37 診断リグ（不具合40）: 上空射撃 — レイ pitch vs 実弾道 pitch + 着弾先の切り分け ----
	if (GXGearElevShotDiag > 0.f && Cast<APlayerController>(GetController()))
	{
		APlayerController* EPC = Cast<APlayerController>(GetController());
		const float ESes = float(GetWorld()->GetTimeSeconds());
		static int32 EDiagPhase = 0;
		static int32 EShots = 0;
		static float ENextT = 0.f;
		static float ERayPitch = 0.f;
		static bool EPending = false;
		if (EDiagPhase == 0 && ESes >= GXGearElevShotDiag)
		{
			EDiagPhase = 1;
			ENextT = ESes + 0.5f;
			// 実走の「近くに PE がいる」状況を決定論化: 最寄りの PE を眼前 6m へ移送
			AXGearMob* Near = nullptr;
			float BestD = 1e12f;
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				if (It->MobState == EMobState::Dead || It->MobState == EMobState::Return)
				{
					continue;
				}
				const float D = FVector::DistSquared(It->GetActorLocation(), GetActorLocation());
				if (D < BestD)
				{
					BestD = D;
					Near = *It;
				}
			}
			if (Near)
			{
				const FVector Fw = GetActorForwardVector().GetSafeNormal2D();
				FVector Tgt = GetActorLocation() + Fw * 6.f * M2CM;
				Tgt.Z = Near->GetActorLocation().Z;
				Near->RigMoveHome(Tgt);
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHOT-DIAG] 開始: PE %s を眼前 6m へ移送 → カーソル上端（上空向き）で"
				            " 6 連射。各射でレイ pitch と実弾道 pitch を並記（着弾先は [SHOT] 行）"),
				       *Near->GetName());
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[SHOT-DIAG] 開始（PE 不在 = pitch 計測のみ）"));
			}
		}
		if (EDiagPhase == 1)
		{
			int32 VX = 0, VY = 0;
			EPC->GetViewportSize(VX, VY);
			if (VX > 0)
			{
				TestCursorPx = FVector2D(0.5f * VX, 0.06f * VY);   // 上空を向く（画面上端）
			}
			if (EPending)
			{
				EPending = false;
				float BestLife = 1e9f;
				FVector Actual = FVector::ZeroVector;
				for (TActorIterator<AXGearShotProj> It(GetWorld()); It; ++It)
				{
					if (It->GetLifeT() < BestLife)
					{
						BestLife = It->GetLifeT();
						Actual = It->GetVelDir();
					}
				}
				if (!Actual.IsNearlyZero())
				{
					const float ActPitch = FMath::RadiansToDegrees(
						FMath::Asin(FMath::Clamp(Actual.Z, -1.f, 1.f)));
					UE_LOG(LogTemp, Warning,
					       TEXT("[SHOT-DIAG] 射 %d: カーソルレイ pitch %+.1f° / 実弾道 pitch %+.1f°%s"),
					       EShots, ERayPitch, ActPitch,
					       FMath::Abs(ERayPitch - ActPitch) <= 2.f
					           ? TEXT(" = 一致")
					           : TEXT(" 🔴 不一致（仰角が弾道に乗っていない）"));
				}
				else
				{
					UE_LOG(LogTemp, Warning,
					       TEXT("[SHOT-DIAG] 射 %d: 弾が次 tick に実在しない（発射直後に消滅 = "
					            "直前の [SHOT] 行が着弾先）"), EShots);
				}
			}
			if (ESes >= ENextT && EShots < 6 && ShotFireT <= 0.f && VX > 0)
			{
				FVector WO, WD;
				if (EPC->DeprojectScreenPositionToWorld(TestCursorPx.X, TestCursorPx.Y, WO, WD))
				{
					ERayPitch = FMath::RadiansToDegrees(
						FMath::Asin(FMath::Clamp(WD.GetSafeNormal().Z, -1.f, 1.f)));
				}
				if (TryFireShot(TEXT("リグ 仰角診断")))
				{
					ShotFireT = SHOT_FireSec;
					++EShots;
					EPending = true;
					ENextT = ESes + 0.7f;
				}
			}
			if (EShots >= 6 && !EPending)
			{
				EDiagPhase = 2;
				TestCursorPx = FVector2D(-1.f, -1.f);
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHOT-DIAG] 終了（6 射。判定 = pitch 差 + [SHOT] 着弾行との時刻差）"));
			}
		}
	}
	if (GXGearAimGridTest > 0.f && Cast<APlayerController>(GetController()))
	{
		APlayerController* GPC = Cast<APlayerController>(GetController());
		const float GSes = float(GetWorld()->GetTimeSeconds());
		static int32 GPhase = 0;          // 0=待機 1=射撃 9 点 2=ネット 3 点 3=仰角 3 行 4=判定 5=完了
		static int32 GIdx = 0;
		static float GNextT = 0.f;
		static float GMaxErrDeg = 0.f;
		static int32 GOk = 0, GN = 0;
		static int32 GElevN = 0;          // v37: 仰角行の計測数（3 必須 = 上空射撃の常設検証）
		static FVector GExpect = FVector::ForwardVector;
		static bool GPending = false;
		static int32 GPendKind = 0;       // 1=射撃 2=ネット（🔴 v36 の計測落ち = フェーズ境界で
		                                  // GPhase から弾種を推定していた誤計器。発射時に確定する）
		static int32 GPendElev = 0;
		static const float GPts[9][2] = {{0.04f, 0.04f}, {0.5f, 0.04f}, {0.96f, 0.04f},
		                                 {0.04f, 0.5f},  {0.5f, 0.5f}, {0.96f, 0.5f},
		                                 {0.04f, 0.96f}, {0.5f, 0.96f}, {0.96f, 0.96f}};
		if (GPhase == 0 && GSes >= GXGearAimGridTest)
		{
			GPhase = 1;
			GIdx = 0;
			GNextT = GSes;
			DebugHoldAt(GetActorLocation(), 20.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[AIM] 格子テスト開始（射撃 9 点 + ネット 3 点 + 🔴仰角 3 行〔上端カーソル/"
			            "+30°/+60° = 不具合40 の常設非再現〕。期待レイは 3D = 平面化しない）"));
		}
		if (GPending)
		{
			// 直前に発射した弾の**実弾道**を読む（発射の次 tick = 弾が実在する）
			GPending = false;
			float BestLife = 1e9f;
			FVector Actual = FVector::ZeroVector;
			if (GPendKind == 1)
			{
				for (TActorIterator<AXGearShotProj> It(GetWorld()); It; ++It)
				{
					if (It->GetLifeT() < BestLife)   // 最小 LifeT = 直前の 1 発
					{
						BestLife = It->GetLifeT();
						Actual = It->GetVelDir();
					}
				}
			}
			else
			{
				for (TActorIterator<AXGearCaptureNet> It(GetWorld()); It; ++It)
				{
					if (It->GetLifeT() < BestLife)
					{
						BestLife = It->GetLifeT();
						Actual = It->GetVelDir();
					}
				}
			}
			if (!Actual.IsNearlyZero())
			{
				// 射撃 = 3D 比較（仰角込み = 不具合40 の非再現）。ネット = **方位のみ**比較
				//（網は地上狩り武器 — 平面化は意図的仕様 = docs/37 §1b。ここに明文化）
				const FVector Ea = (GPendKind == 2) ? GExpect.GetSafeNormal2D() : GExpect;
				const FVector Aa = (GPendKind == 2) ? Actual.GetSafeNormal2D() : Actual;
				const float Dot = FVector::DotProduct(Ea, Aa);
				const float ErrDeg = FMath::RadiansToDegrees(
					FMath::Acos(FMath::Clamp(Dot, -1.f, 1.f)));
				GMaxErrDeg = FMath::Max(GMaxErrDeg, ErrDeg);
				++GN;
				if (ErrDeg <= 2.f)
				{
					++GOk;
				}
				if (GPendElev)
				{
					++GElevN;
					const float ExpP = FMath::RadiansToDegrees(
						FMath::Asin(FMath::Clamp(GExpect.Z, -1.f, 1.f)));
					const float ActP = FMath::RadiansToDegrees(
						FMath::Asin(FMath::Clamp(Actual.Z, -1.f, 1.f)));
					UE_LOG(LogTemp, Warning,
					       TEXT("[AIM] 仰角行 %d: 期待 pitch %+.1f° / 実弾道 pitch %+.1f° / "
					            "誤差 %.2f°%s"),
					       GElevN, ExpP, ActP, ErrDeg,
					       ErrDeg <= 2.f ? TEXT(" ✅ 上空射撃 成立") : TEXT(" 🔴 >2°"));
				}
				else
				{
					UE_LOG(LogTemp, Warning,
					       TEXT("[AIM] 格子 %d（%s）: 期待レイと実弾道の角度誤差 %.2f°%s"),
					       GN, GPendKind == 1 ? TEXT("射撃") : TEXT("ネット"), ErrDeg,
					       ErrDeg <= 2.f ? TEXT(" ✅") : TEXT(" 🔴 >2°"));
				}
			}
		}
		if ((GPhase == 1 || GPhase == 2) && GSes >= GNextT && ShotFireT <= 0.f)
		{
			int32 VX = 0, VY = 0;
			GPC->GetViewportSize(VX, VY);
			if (VX > 0)
			{
				const int32 P9 = (GPhase == 1) ? GIdx : (GIdx * 4);   // ネットは 0/4/8 = 隅・中央・隅
				TestCursorPx = FVector2D(GPts[P9][0] * VX, GPts[P9][1] * VY);
				FVector WO, WD;
				if (GPC->DeprojectScreenPositionToWorld(TestCursorPx.X, TestCursorPx.Y, WO, WD))
				{
					GExpect = WD.GetSafeNormal();   // 🔴 3D（平面化した期待は計器の共犯 = 不具合40）
				}
				bool bFired = false;
				if (GPhase == 1)
				{
					bFired = TryFireShot(TEXT("リグ 格子"));   // 製品カーソル経路（注入座標を読む）
					if (bFired)
					{
						ShotFireT = SHOT_FireSec;
						GPendKind = 1;
					}
				}
				else if (NetCdT <= 0.f)
				{
					TryLaunchNet(TEXT("リグ 格子"));   // DirOverride なし = 製品カーソル経路
					bFired = true;
					GPendKind = 2;
				}
				if (bFired)
				{
					GPendElev = 0;
					GPending = true;
					++GIdx;
					GNextT = GSes + ((GPhase == 2) ? NET_CdSec + 0.2f : 0.4f);
					if (GPhase == 1 && GIdx >= 9)
					{
						GPhase = 2;
						GIdx = 0;
					}
					else if (GPhase == 2 && GIdx >= 3)
					{
						GPhase = 3;
						GIdx = 0;
					}
				}
			}
		}
		else if (GPhase == 3 && GSes >= GNextT && ShotFireT <= 0.f)
		{
			// ---- v37 仰角行（常設）: 上端カーソル（製品経路）→ +30° → +60°（機構検証）----
			int32 VX = 0, VY = 0;
			GPC->GetViewportSize(VX, VY);
			bool bFired = false;
			if (GIdx == 0 && VX > 0)
			{
				TestCursorPx = FVector2D(0.5f * VX, 0.04f * VY);
				FVector WO, WD;
				if (GPC->DeprojectScreenPositionToWorld(TestCursorPx.X, TestCursorPx.Y, WO, WD))
				{
					GExpect = WD.GetSafeNormal();
				}
				bFired = TryFireShot(TEXT("リグ 仰角=上端カーソル"));
			}
			else if (GIdx >= 1)
			{
				const float PitchDeg = (GIdx == 1) ? 30.f : 60.f;
				const FVector DirE = FRotator(PitchDeg, GetActorRotation().Yaw, 0.f).Vector();
				GExpect = DirE;
				bFired = TryFireShot(GIdx == 1 ? TEXT("リグ 仰角+30°") : TEXT("リグ 仰角+60°"),
				                      &DirE);
			}
			if (bFired)
			{
				ShotFireT = SHOT_FireSec;
				GPendKind = 1;
				GPendElev = 1;
				GPending = true;
				++GIdx;
				GNextT = GSes + 0.4f;
				if (GIdx >= 3)
				{
					GPhase = 4;
				}
			}
		}
		else if (GPhase == 4 && !GPending)
		{
			GPhase = 5;
			TestCursorPx = FVector2D(-1.f, -1.f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[AIM] 格子テスト判定: %d/%d 点が誤差 ≤2° / 最大誤差 %.2f° / 仰角行 %d/3（%s）"),
			       GOk, GN, GMaxErrDeg, GElevN,
			       (GOk == GN && GN >= 13 && GElevN >= 3)
			           ? TEXT("✅ 照準一致〔仰角込み〕") : TEXT("🔴 要調査"));
		}
	}
	// ---- 🔴 v49 §1（不具合55）[STEP] テレメトリ: ブースト中の急減速 = 何に当たったかを名指し ----
	//   v49 改訂: 初版は執行の速度ゼロ化とリスポーンの前値残骸を「段差」と誤認した（5/5 件が
	//   死/リスポーンと時刻一致）。**計器は死を測らない** — 死・無敵は除外し状態をリセットする。
	//   併せて 0.4s 累積検出を追加（単フレーム 5m/s 未満で数フレームかけて削られるベイル型を捕捉）。
	if (Cast<APlayerController>(GetController()))
	{
		const float SpNowStep = GetVelocity().Size2D() / M2CM;
		if (GXGearStepTest > 0.f && GetWorld()->GetTimeSeconds() >= GXGearStepTest)
		{
			bBoostToggle = true;   // リグ: ブースト強制（テレメトリはリグ外でも常設）
			bHndBrake = false;     // v49 §1 計器衛生 v3: ロームの意図的ブレーキを急減速と誤認しない
			bBotSpinup = false;
		}
		if (bDying || IsImmune() || Energy < 6.f)
		{
			// v49 §1 計器衛生 v3: **Energy 枯渇帯（<6）は仕様の上限遷移**（ブースト上限 16 →
			//   通常上限のクランプが単フレームで速度を刻む = D1 実測「16.0→10.3」の量子化降下）。
			//   段差の計器はこの帯を測らない（枯渇の手触り自体は §1 の外 = 既存承認挙動）
			StepPrevSp = 0.f;
			StepWinSp = -1.f;
			StepWinT = 0.f;
		}
		else
		{
			auto StepNameCulprit = [&]() -> FString
			{
				const FVector Fwd = StepPrevVel.GetSafeNormal2D();
				FString Fw = TEXT("(トレース空振り = 衝突でない減速?)");
				for (int32 Hi = 0; Hi < 3; ++Hi)
				{
					const float Hz = 30.f + Hi * 60.f;   // 0.3 / 0.9 / 1.5m 帯
					FHitResult SH;
					FCollisionQueryParams SQ(SCENE_QUERY_STAT(XGearStep), false, this);
					if (GetWorld()->LineTraceSingleByChannel(
							SH, GetActorLocation() + FVector(0, 0, Hz - 100.f),
							GetActorLocation() + FVector(0, 0, Hz - 100.f) + Fwd * 4.f * M2CM,
							ECC_Visibility, SQ) && SH.GetActor())
					{
						Fw = FString::Printf(
							TEXT("%s(%s) 高さ%.1fm 距離%.1fm z=%.0fcm"),
							*SH.GetActor()->GetClass()->GetName(), *SH.GetActor()->GetActorNameOrLabel(),
							Hz / 100.f, SH.Distance / M2CM, SH.ImpactPoint.Z);
						break;
					}
				}
				// v49 §1 拡張: 高度の文脈を必ず併記 — 低 z クラスタ（1〜8m 帯）が
				// 「正規の盆地地形」か「デッキ下への潜り込み」かをこの場で分類する
				FString Deck = TEXT("デッキなし");
				{
					FHitResult DH;
					FCollisionQueryParams DQ(SCENE_QUERY_STAT(XGearStepDeck), false, this);
					const FVector DFrom(GetActorLocation().X, GetActorLocation().Y,
					                    SpawnGroundTraceM * M2CM);
					for (int32 Di = 0; Di < 6; ++Di)
					{
						if (!GetWorld()->LineTraceSingleByChannel(DH, DFrom,
								DFrom - FVector(0, 0, 2.f * SpawnGroundTraceM * M2CM),
								ECC_Visibility, DQ))
						{
							break;
						}
						AActor* DA = DH.GetActor();
						if (DA && DA->ActorHasTag(FName(TEXT("XG_DECK"))))
						{
							Deck = FString::Printf(TEXT("デッキ天面 z=%.0fcm（機体は%s）"),
							       DH.ImpactPoint.Z,
							       GetActorLocation().Z < DH.ImpactPoint.Z - 50.f
							           ? TEXT("🔴その下") : TEXT("その上"));
							break;
						}
						if (!DA) { break; }
						DQ.AddIgnoredActor(DA);
					}
				}
				return FString::Printf(TEXT("%s ｜ 機体z=%.0fcm %s"), *Fw,
				       GetActorLocation().Z, *Deck);
			};
			// 🔴 v49 §1 計器最終形: **接触ゲート** — 直前 0.35s に地形ブロッキング接触があった
			//   減速だけを「ブロッキング急減速」として計数する（docs/49 の検証対象そのもの）。
			//   非接触の減速（ロームのチャージ律動・枯渇上限遷移・操舵）は参考計数のみ =
			//   躓き（接触起因）と運転（意図起因）を混ぜない
			const bool bContact = GetWorld()->GetTimeSeconds() - LastBlockContactT < 0.35;
			bool bStepLogged = false;
			if (bBoostToggle && StepPrevSp > 8.f && StepPrevSp - SpNowStep > 5.f)
			{
				if (bContact)
				{
					++StepHitCount;
					UE_LOG(LogTemp, Warning,
					       TEXT("[STEP] 🔴 ブロッキング急減速 #%d〔単フレーム〕: %.1f→%.1f m/s at(%.0f,%.0f) 正体=%s"),
					       StepHitCount, StepPrevSp, SpNowStep,
					       GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM, *StepNameCulprit());
				}
				else
				{
					++StepSoftCount;
				}
				bStepLogged = true;
			}
			StepWinT += DeltaSeconds;
			if (StepWinT >= 0.4f)
			{
				if (!bStepLogged && bBoostToggle && StepWinSp > 8.f && StepWinSp - SpNowStep > 5.f)
				{
					if (bContact)
					{
						++StepHitCount;
						UE_LOG(LogTemp, Warning,
						       TEXT("[STEP] 🔴 ブロッキング急減速 #%d〔累積0.4s〕: %.1f→%.1f m/s at(%.0f,%.0f) 正体=%s"),
						       StepHitCount, StepWinSp, SpNowStep,
						       GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM, *StepNameCulprit());
					}
					else
					{
						++StepSoftCount;
					}
				}
				// v49 §1 拡張: 走路のブレッドクラム（リグ中のみ・2s 毎）— 低地帯の地形プロファイルを
				// 走行ログとして受動収集する（どの高度帯を走っているかの分布 = 診断の土台）
				if (GXGearStepTest > 0.f && FMath::Fmod(GetWorld()->GetTimeSeconds(), 2.f) < 0.4f)
				{
					FHitResult GH;
					FCollisionQueryParams GQ(SCENE_QUERY_STAT(XGearStepZ), false, this);
					const bool bG = GetWorld()->LineTraceSingleByChannel(GH,
						GetActorLocation(), GetActorLocation() - FVector(0, 0, 60.f * M2CM),
						ECC_Visibility, GQ);
					UE_LOG(LogTemp, Log, TEXT("[STEP-Z] at(%.0f,%.0f) z=%.0fcm 直下=%s v=%.1f"),
					       GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM,
					       GetActorLocation().Z,
					       bG ? *FString::Printf(TEXT("%.0fcm(%s)"), GH.ImpactPoint.Z,
					                             GH.GetActor() ? *GH.GetActor()->GetActorNameOrLabel()
					                                           : TEXT("?"))
					          : TEXT("なし"), SpNowStep);
				}
				StepWinSp = bBoostToggle ? SpNowStep : -1.f;
				StepWinT = 0.f;
			}
			StepPrevSp = SpNowStep;
			StepPrevVel = GetVelocity();
		}
	}
	// ---- 🔴 v48.2（不具合54.1）[FOCUS] 常設テレメトリ + 番犬（自己回復ガード）----
	if (Cast<APlayerController>(GetController()))
	{
		// 状態指紋: フォーカス所有 / Possess / Movement 有効 / 阻害フラグ。**変化時のみログ**
		FString FocusOwner = TEXT("(なし)");
		bool bFocusOnVp = false;
		if (FSlateApplication::IsInitialized())
		{
			TSharedPtr<SWidget> FW = FSlateApplication::Get().GetKeyboardFocusedWidget();
			if (FW.IsValid())
			{
				FocusOwner = FW->GetTypeAsString();
				bFocusOnVp = FocusOwner.Contains(TEXT("Viewport"));
			}
		}
		const bool bMoveActive = Movement && Movement->IsActive()
			&& Movement->UpdatedComponent != nullptr;
		const FString Fp = FString::Printf(
			TEXT("focus=%s vp=%d possess=1 moveActive=%d flip=%.1f mash=%.1f dying=%d"),
			*FocusOwner, bFocusOnVp ? 1 : 0, bMoveActive ? 1 : 0, FlipT, MashStunT, bDying ? 1 : 0);
		if (Fp != FocusFingerprint)
		{
			FocusFingerprint = Fp;
			UE_LOG(LogTemp, Warning, TEXT("[FOCUS] 変化: %s"), *Fp);
		}
		// 番犬①: ゲームプレイ状態（生存・メニュー非表示）なのにフォーカスが viewport に無い状態が 1s
		//   → 自動回収 + 🔴（自己回復が調査を隠さないよう必ず記録。発火 0 = 健全性の証明）
		if (!bDying && !bFocusOnVp)
		{
			FocusBadT += DeltaSeconds;
			if (FocusBadT >= 1.f)
			{
				FocusBadT = 0.f;
				if (FSlateApplication::IsInitialized())
				{
					FSlateApplication::Get().SetAllUserFocusToGameViewport();
				}
				UE_LOG(LogTemp, Error,
				       TEXT("🔴 [FOCUS-RECLAIM] 生存中にフォーカスが %s に滞留 → 回収（不具合54 系の変種が生きている）"),
				       *FocusOwner);
			}
		}
		else
		{
			FocusBadT = 0.f;
		}
		// 番犬②: 生存 pawn の movement 無効 → 復旧 + 🔴
		if (!bDying && Movement && (!Movement->IsActive() || Movement->UpdatedComponent == nullptr))
		{
			MoveBadT += DeltaSeconds;
			if (MoveBadT >= 1.f)
			{
				MoveBadT = 0.f;
				Movement->SetActive(true);
				if (!Movement->UpdatedComponent && RootComponent)
				{
					Movement->SetUpdatedComponent(RootComponent);
				}
				UE_LOG(LogTemp, Error,
				       TEXT("🔴 [MOVE-RECLAIM] 生存中に movement 無効 → 復旧（active=%d updated=%d）"),
				       Movement->IsActive() ? 1 : 0, Movement->UpdatedComponent ? 1 : 0);
			}
		}
		else
		{
			MoveBadT = 0.f;
		}
		// WhatHasFocus: その場フルダンプ
		if (GXGearWhatHasFocus > 0.f
		    && GetWorld()->GetTimeSeconds() >= GXGearWhatHasFocus && !bWhatFocusDone)
		{
			bWhatFocusDone = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[FOCUS] ダンプ: %s / cursor=%d / imm=%.1f / vel=%.1fm/s / hndT=%.2f"),
			       *Fp, Cast<APlayerController>(GetController())->bShowMouseCursor ? 1 : 0,
			       ImmunityTimer, GetVelocity().Size2D() / M2CM, HndThrottle);
		}
		// 毎リスポーン前提検査（受動 = プレイヤーの操作を奪わない）: 復帰 +1.5s に
		//   「フォーカス=VP・movement 有効・阻害フラグ 0」を毎回主張（能動 W はソークリグが担う）
		if (RespawnAssertAt > 0.0 && GetWorld()->GetTimeSeconds() >= RespawnAssertAt)
		{
			RespawnAssertAt = -1.0;
			const bool bOk = bFocusOnVp && bMoveActive && FlipT <= 0.f && MashStunT <= 0.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] 毎リスポーン移動前提 v48.2: %s（%s）"),
			       bOk ? TEXT("✅") : TEXT("🔴 前提が壊れている"), *Fp);
		}
	}
	// ---- 🔴 v48.2 RespawnSoakTest（不具合54.1: 20+ 周・変種網羅ソーク）----
	if (GXGearRespawnSoakTest > 0.f && Cast<APlayerController>(GetController()))
	{
		// 変種表（1 周 = 1 変種・巡回）:
		//  0=カードクリック / 1=選択済み再クリック / 2=背景クリック（widget ルートへフォーカス）/
		//  3=終了間際クリック（閉鎖競合）/ 4=連打（二重クリック）/ 5=数字キー相当（フォーカス移動なし）/
		//  6=無選択 / 7=FLIP 中に執行 / 8=MASH 中に執行
		static int32 SoakCycle = 0;
		static int32 SoakPhase = 0;    // 0=起動 1=死亡準備 2=死亡待ち 3=死亡中操作 4=復帰待ち 5=計測 6=結果
		static double SoakT = 0.0;
		static int32 SoakNg = 0;
		static bool bSoakOpDone = false;
		const int32 SoakMax = 27;      // 9 変種 × 3 周 = 27 サイクル（>20 要件）
		const double NowS = GetWorld()->GetTimeSeconds();
		const int32 Var = SoakCycle % 9;
		// 🔴 v56 横展開: **この合成は届いていなかった。**
		//   `FSlateApplication::ProcessKeyDownEvent` は -nullrhi の無人ランでは
		//   実体の viewport ウィジェットが無く、**PlayerInput に到達しない**（v56 で実測）。
		//   さらに AutoPilot（無人ランの既定 ON）が機体を動かすので、
		//   速度は出る = **✅ が出続ける**。つまり不具合54 の恒久ゲートは、
		//   bot の走行を「WASD が生きている」と読み替えていた。
		//   → 実入力の入口（viewport が内部で呼ぶのと同じ）で**押し続け**、
		//     測る前に AutoPilot を切る。
		auto SoakSynthW = [&](bool bDown)
		{
			APlayerController* KPC = Cast<APlayerController>(GetController());
			if (!KPC) { return; }
			if (bDown && GEngine)
			{
				GEngine->Exec(GetWorld(), TEXT("xgear.AutoPilot 0"));
			}
			KPC->InputKey(FInputKeyParams(EKeys::W, bDown ? IE_Pressed : IE_Released,
			                              bDown ? 1.0 : 0.0, false));
		};
		auto SoakClick = [&](int32 Mode)
		{
			APlayerController* SPC = Cast<APlayerController>(GetController());
			UXGearGearSelectWidget* W = nullptr;
			if (AXGearHUD* SH = SPC ? Cast<AXGearHUD>(SPC->GetHUD()) : nullptr)
			{
				W = SH->GetSelectWidget();
			}
			if (!W && SPC)
			{
				W = CreateWidget<UXGearGearSelectWidget>(SPC, UXGearGearSelectWidget::StaticClass());
				if (W) { W->AddToViewport(50); }
			}
			if (!W) { return; }
			switch (Mode)
			{
			case 0: W->RigStealFocusAndPick(SoakCycle % 7); break;
			case 1: W->RigStealFocusAndPick(PendingProfileIdx); break;          // 再クリック
			case 2:
				if (FSlateApplication::IsInitialized())
				{
					FSlateApplication::Get().SetKeyboardFocus(W->TakeWidget());  // 背景 = ルートへ
				}
				break;
			case 4:
				W->RigStealFocusAndPick(1);
				W->RigStealFocusAndPick(1);                                      // 連打
				break;
			default: break;
			}
		};
		if (SoakPhase == 0 && NowS >= GXGearRespawnSoakTest)
		{
			SoakPhase = 1;
			UE_LOG(LogTemp, Warning, TEXT("[SOAK] 開始: %d サイクル × 9 変種"), SoakMax);
		}
		else if (SoakPhase == 1)
		{
			if (!bDying && !IsImmune())
			{
				// 変種 7/8: 阻害中に執行される
				if (Var == 7) { StartFlip(TEXT("SOAK 変種7")); }
				if (Var == 8) { ApplyMash(GetActorForwardVector(), TEXT("SOAK 変種8")); }
				ExecuteKill(nullptr, TEXT("リグ:SOAK 変種"));
				bSoakOpDone = false;
				SoakPhase = 2;
			}
		}
		else if (SoakPhase == 2 && bDying)
		{
			// 死亡中の操作（変種 3 = 終了間際 / 他 = 即時）
			const bool bLate = (Var == 3);
			if (!bSoakOpDone && (!bLate || DyingRemainSec() < 0.2f))
			{
				bSoakOpDone = true;
				if (Var <= 4) { SoakClick(Var); }
				// 5=数字キー相当（PendingProfileIdx 直接 = フォーカス移動なし）/ 6=無選択 = 何もしない
				// 🔴 v115 §3: **`% 7` の決め打ちだった**（9 機目は一度も選ばれない）。
				//   registry が唯一の真実（v111 の `Min(7,...)` と同じ型が、リグ側に残っていた）。
				if (Var == 5)
				{
					PendingProfileIdx = (PendingProfileIdx + 1)
					                    % FMath::Max(1, XGearProfiles::Num());
				}
			}
			if (bSoakOpDone) { SoakPhase = 3; }
		}
		else if (SoakPhase == 3 && !bDying)
		{
			SoakPhase = 5;
			SoakT = NowS;
			SoakSynthW(true);
		}
		else if (SoakPhase == 5 && NowS - SoakT > 1.2)
		{
			SoakSynthW(false);
			const float Sp = GetVelocity().Size2D() / M2CM;
			const bool bOk = Sp > 1.f;
			// 犯人変数の名指し用ダンプ（cycle ≤7 と ≥8 の差分が真因）
			UE_LOG(LogTemp, Warning,
			       TEXT("[SOAK-DIAG] thr=%.2f rpm=%.2f en=%.0f flip=%.1f mash=%.1f spinflip=%.1f "
			            "boost=%d dash=%.1f maxsp=%.0f imm=%.1f dying=%d hp=%.0f"),
			       HndThrottle, RPMn, Energy, FlipT, MashStunT, SpinFlipTimer,
			       bBoostToggle ? 1 : 0, DashHoverT,
			       Movement ? Movement->GetMaxSpeed() : -1.f, ImmunityTimer, bDying ? 1 : 0, HP);
			if (!bOk) { ++SoakNg; }
			UE_LOG(LogTemp, Warning,
			       TEXT("[SOAK] cycle %d/%d 変種%d: 速度 %.1f m/s %s"),
			       SoakCycle + 1, SoakMax, Var, Sp,
			       bOk ? TEXT("✅") : TEXT("🔴 WASD 死（この変種が犯人）"));
			++SoakCycle;
			if (SoakCycle >= SoakMax)
			{
				SoakPhase = 6;
				UE_LOG(LogTemp, Warning,
				       TEXT("[SOAK] 完了: %d/%d ✅（🔴 %d 件）%s"),
				       SoakMax - SoakNg, SoakMax, SoakNg,
				       SoakNg == 0 ? TEXT("= 全変種で走れる") : TEXT("= 再現変種を上のログで特定"));
			}
			else
			{
				SoakPhase = 1;
			}
		}
	}
	// ---- 🔴 v48.1 RespawnWasdTest（不具合54: 執行→選択→復帰→WASD の全連鎖・実入力）----
	if (GXGearRespawnWasdTest > 0.f && Cast<APlayerController>(GetController()))
	{
		static int32 RwPhase = 0;         // 0=待機 1=死亡待ち(A=操作あり) 2=復帰待ちA 3=計測A
		                                  // 4=死亡待ちB(操作なし) 5=復帰待ちB 6=計測B 7=完了
		static double RwT = 0.0;
		const double NowRw = GetWorld()->GetTimeSeconds();
		const float SesRw = float(GetWorld()->GetTimeSeconds());   // LeanTest と同じ時計（world 秒）
		// 🔴 v56 横展開: **この合成は届いていなかった。**
		//   `FSlateApplication::ProcessKeyDownEvent` は -nullrhi の無人ランでは
		//   実体の viewport ウィジェットが無く、**PlayerInput に到達しない**（v56 で実測）。
		//   さらに AutoPilot（無人ランの既定 ON）が機体を動かすので、
		//   速度は出る = **✅ が出続ける**。つまり不具合54 の恒久ゲートは、
		//   bot の走行を「WASD が生きている」と読み替えていた。
		//   → 実入力の入口（viewport が内部で呼ぶのと同じ）で**押し続け**、
		//     測る前に AutoPilot を切る。
		auto SynthW = [&](bool bDown)
		{
			APlayerController* KPC = Cast<APlayerController>(GetController());
			if (!KPC) { return; }
			if (bDown && GEngine)
			{
				GEngine->Exec(GetWorld(), TEXT("xgear.AutoPilot 0"));
			}
			KPC->InputKey(FInputKeyParams(EKeys::W, bDown ? IE_Pressed : IE_Released,
			                              bDown ? 1.0 : 0.0, false));
		};
		if (RwPhase == 0 && SesRw >= GXGearRespawnWasdTest)
		{
			// 操作あり変種: nullrhi では DrawHUD が走らず HUD 側 widget が存在しないため、
			// リグが**実クラスのウィジェットを自前生成**して窃取（クリックの Slate 物理は同一）。
			// 無敵中は ExecuteKill が無効なため、窃取だけ先に行い死亡は無敵明けに実施。
			if (APlayerController* RwPC = Cast<APlayerController>(GetController()))
			{
				if (UXGearGearSelectWidget* RwW = CreateWidget<UXGearGearSelectWidget>(
						RwPC, UXGearGearSelectWidget::StaticClass()))
				{
					RwW->AddToViewport(50);
					RwW->RigStealFocusAndPick(2);
					UE_LOG(LogTemp, Warning,
					       TEXT("[RWASD] P1: 窃取実施（実クラス widget 自前生成・カード 2 クリック相当）"));
				}
			}
			RwPhase = 1;
		}
		else if (RwPhase == 1)
		{
			if (!bDying && !IsImmune())
			{
				ExecuteKill(nullptr, TEXT("リグ:リスポーン検証"));
				UE_LOG(LogTemp, Warning, TEXT("[RWASD] P1b: 無敵明け → 執行"));
			}
			if (bDying) { RwPhase = 2; }
		}
		else if (RwPhase == 2 && !bDying)
		{
			RwPhase = 3;
			RwT = NowRw;
			SynthW(true);
			UE_LOG(LogTemp, Warning, TEXT("[RWASD] P2: 復帰 → W 合成（Slate 実経路）"));
		}
		else if (RwPhase == 3 || RwPhase == 6)
		{
			SynthW(true);   // 押しっぱなし（1 回では次の Tick に消える）
		}
		if (RwPhase == 3 && NowRw - RwT > 1.5)
		{
			SynthW(false);
			const float Sp = GetVelocity().Size2D() / M2CM;
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] リスポーン後移動入力（操作あり）: 1.5s 後速度 %.1f m/s %s"),
			       Sp, Sp > 1.f ? TEXT("✅ 走れる") : TEXT("🔴 WASD 死亡（不具合54 再現）"));
			RwPhase = 4;
			ExecuteKill(nullptr, TEXT("リグ:リスポーン検証"));
			UE_LOG(LogTemp, Warning, TEXT("[RWASD] P3: 執行 →（操作なし変種）"));
		}
		else if (RwPhase == 4 && !bDying)
		{
			RwPhase = 6;
			RwT = NowRw;
			SynthW(true);
			UE_LOG(LogTemp, Warning, TEXT("[RWASD] P4: 無選択復帰 → W 合成"));
		}
		if (RwPhase == 6 && NowRw - RwT > 1.5)
		{
			SynthW(false);
			const float Sp = GetVelocity().Size2D() / M2CM;
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] リスポーン後移動入力（操作なし）: 1.5s 後速度 %.1f m/s %s"),
			       Sp, Sp > 1.f ? TEXT("✅ 走れる") : TEXT("🔴 WASD 死亡（不具合54 再現）"));
			RwPhase = 7;
		}
	}
	// ---- v36 LeanTest（docs/37 §5: リーン上限角・中央復帰・R/T 競合の無人実測）----
	if (GXGearLeanTest > 0.f && Cast<APlayerController>(GetController()))
	{
		APlayerController* LPC = Cast<APlayerController>(GetController());
		const float LSes = float(GetWorld()->GetTimeSeconds());
		static int32 LPhase = 0;
		static float LT0 = 0.f;
		static double LBackT0 = -1.0;
		if (LPhase == 0 && LSes >= GXGearLeanTest)
		{
			LPhase = 1;
			LT0 = LSes;
			// 🔴 ホールド禁止: DebugHoldAt はホールド中の入力処理（PollInputV2 = リーン計算）ごと
			// 止める（dbg 空白 = ホールド窓の完全一致で実測特定）。AutoPilot 0 なら無入力で静止する
			UE_LOG(LogTemp, Warning, TEXT("[LEAN] リグ開始（右→左→上→下→復帰→R 競合→T 無効）"));
		}
		auto SetCur = [&](float U, float Vv)
		{
			int32 VX = 0, VY = 0;
			LPC->GetViewportSize(VX, VY);
			TestCursorPx = FVector2D(U * VX, Vv * VY);
		};
		if (LPhase >= 1 && LPhase <= 7)
		{
			const float El = LSes - LT0;
			if (LPhase == 1)
			{
				SetCur(0.98f, 0.5f);
				if (El >= 2.f)
				{
					UE_LOG(LogTemp, Warning, TEXT("[LEAN] 右端 2.0s: yaw %+.1f°（上限 %.0f°）%s"),
					       LookYawOffset, CAM_LeanYawMaxDeg,
					       FMath::Abs(LookYawOffset - CAM_LeanYawMaxDeg) < 3.f ? TEXT("✅") : TEXT("⚠"));
					LPhase = 2;
					LT0 = LSes;
				}
			}
			else if (LPhase == 2)
			{
				SetCur(0.02f, 0.5f);
				if (El >= 2.f)
				{
					UE_LOG(LogTemp, Warning, TEXT("[LEAN] 左端 2.0s: yaw %+.1f°（上限 −%.0f°）%s"),
					       LookYawOffset, CAM_LeanYawMaxDeg,
					       FMath::Abs(LookYawOffset + CAM_LeanYawMaxDeg) < 3.f ? TEXT("✅") : TEXT("⚠"));
					LPhase = 3;
					LT0 = LSes;
				}
			}
			else if (LPhase == 3)
			{
				SetCur(0.5f, 0.02f);
				if (El >= 2.f)
				{
					UE_LOG(LogTemp, Warning, TEXT("[LEAN] 上端 2.0s: pitch %+.1f°（上限 +%.0f°）%s"),
					       LeanPitch, CAM_LeanPitchUpDeg,
					       FMath::Abs(LeanPitch - CAM_LeanPitchUpDeg) < 3.f ? TEXT("✅") : TEXT("⚠"));
					LPhase = 4;
					LT0 = LSes;
				}
			}
			else if (LPhase == 4)
			{
				SetCur(0.5f, 0.98f);
				if (El >= 2.f)
				{
					UE_LOG(LogTemp, Warning, TEXT("[LEAN] 下端 2.0s: pitch %+.1f°（上限 −%.0f°）%s"),
					       LeanPitch, CAM_LeanPitchDownDeg,
					       FMath::Abs(LeanPitch + CAM_LeanPitchDownDeg) < 3.f ? TEXT("✅") : TEXT("⚠"));
					LPhase = 5;
					LT0 = LSes;
					LBackT0 = LSes;
				}
			}
			else if (LPhase == 5)
			{
				SetCur(0.5f, 0.5f);   // 中央帯 → 復帰
				if (FMath::Abs(LookYawOffset) < 2.f && FMath::Abs(LeanPitch) < 2.f)
				{
					UE_LOG(LogTemp, Warning, TEXT("[LEAN] 中央復帰: %.2fs で |2°| 内 ✅"),
					       LSes - float(LBackT0));
					LPhase = 6;
					LT0 = LSes;
				}
				else if (El > 4.f)
				{
					UE_LOG(LogTemp, Warning, TEXT("[LEAN] 🔴 中央復帰が 4s 超（yaw %.1f pitch %.1f）"),
					       LookYawOffset, LeanPitch);
					LPhase = 6;
					LT0 = LSes;
				}
			}
			else if (LPhase == 6)
			{
				// R 競合: ロック中はリーンよりロック追従が優先 = リーンは中央へ。
				// 🔴 直接代入は UpdateLockOn（R 非押下 = 解除側）と tick 内で競合して消える
				// （初走・再走の 🔴 で実測）→ **既存 LockTest リグ（R 押下相当の製品経路）を合成**
				SetCur(0.98f, 0.5f);
				GXGearLockTest = 1.f;   // 1s 周期の R 押下相当（v27 リグの流用 = 製品取得経路）
				if (El >= 2.5f)
				{
					UE_LOG(LogTemp, Warning,
					       TEXT("[LEAN] R 競合 2.5s（カーソル右端 + LockTest ロック中）: yaw %+.1f°"
					            "（ロック優先 = リーン 0 へ）%s"),
					       LookYawOffset, FMath::Abs(LookYawOffset) < 3.f ? TEXT("✅") : TEXT("🔴"));
					GXGearLockTest = 0.f;
					LockTarget = nullptr;
					LPhase = 7;
					LT0 = LSes;
				}
			}
			else if (LPhase == 7)
			{
				bRigRearView = true;
				SetCur(0.98f, 0.02f);
				if (El >= 2.f)
				{
					UE_LOG(LogTemp, Warning,
					       TEXT("[LEAN] T 競合 2.0s（後方視点 + カーソル隅）: yaw %+.1f° pitch %+.1f°"
					            "（リーン無効 = 0 へ）%s"),
					       LookYawOffset, LeanPitch,
					       (FMath::Abs(LookYawOffset) < 3.f && FMath::Abs(LeanPitch) < 3.f)
					           ? TEXT("✅") : TEXT("🔴"));
					bRigRearView = false;
					TestCursorPx = FVector2D(-1.f, -1.f);
					LPhase = 8;
				}
			}
		}
	}
	// ---- v36 CalmTest（docs/37 §5: 静穏の陰性対照 = 撃破後 40m 内の同種に収束形質がない）----
	if (GXGearCalmTest > 0.f && Cast<APlayerController>(GetController()))
	{
		const float CSes = float(GetWorld()->GetTimeSeconds());
		static int32 CPhase = 0;
		static float CT0 = 0.f;
		static FString CSpecies;
		static FVector CDeathLoc = FVector::ZeroVector;
		static TWeakObjectPtr<AXGearMob> CProbe;
		static FVector CProbeP0 = FVector::ZeroVector;
		if (CPhase == 0 && CSes >= GXGearCalmTest)
		{
			// 同種が 40m 内に残る組み合わせを選ぶ（陰性対照の分母を確保）
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				AXGearMob* M = *It;
				if (M->MobState == EMobState::Dead || M->MobState == EMobState::Return)
				{
					continue;
				}
				for (TActorIterator<AXGearMob> It2(GetWorld()); It2; ++It2)
				{
					if (*It2 != M && It2->ModelKey == M->ModelKey
					    && It2->MobState != EMobState::Dead
					    && FVector::Dist2D(It2->GetActorLocation(), M->GetActorLocation()) / M2CM <= 40.f)
					{
						CPhase = 1;
						CT0 = CSes;
						CSpecies = M->ModelKey;
						CDeathLoc = M->GetActorLocation();
						CProbe = *It2;
						CProbeP0 = It2->GetActorLocation();
						UE_LOG(LogTemp, Warning,
						       TEXT("[MOB] 静穏検査開始: %s を捕獲 → 40m 内の同種 %s を 2.5s 観測"),
						       *M->GetName(), *It2->GetName());
						M->CaptureMob(this);   // リグ捕獲（死の副作用は本物と同一経路）
						break;
					}
				}
				if (CPhase == 1)
				{
					break;
				}
			}
		}
		if (CPhase == 1 && CSes >= CT0 + 2.5f)
		{
			CPhase = 2;
			int32 NNear = 0, NAvenging = 0, NAggro = 0;
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				if (It->ModelKey == CSpecies && It->MobState != EMobState::Dead
				    && FVector::Dist2D(It->GetActorLocation(), CDeathLoc) / M2CM <= 40.f)
				{
					++NNear;
					if (It->IsAvenging())
					{
						++NAvenging;
					}
					if (It->MobState == EMobState::Alert || It->MobState == EMobState::Chase)
					{
						++NAggro;
					}
				}
			}
			const float ProbeMps = CProbe.IsValid()
				? FVector::Dist2D(CProbe->GetActorLocation(), CProbeP0) / M2CM / 2.5f : -1.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[MOB] 静穏検査: 同種 40m 内 %d 体 / 収束(avenge) %d / Alert・Chase %d / "
			            "観測個体の平均速度 %.2fm/s（calm 上限 %.1f）= %s"),
			       NNear, NAvenging, NAggro, ProbeMps, MOB_CalmMoveMps * 1.5f,
			       (NAvenging == 0 && NAggro == 0
			        && (ProbeMps < 0.f || ProbeMps <= MOB_CalmMoveMps * 1.5f))
			           ? TEXT("✅ 陰性 = 群れの反撃は不在") : TEXT("🔴 収束形質が残存"));
		}
	}
	// ---- 🔴 v40 §2 リグ: profile 3 軸が実効値に届くかの A/B ----
	if (GXGearProfileTest > 0.f && Cast<APlayerController>(GetController()))
	{
		static bool bProfDone = false;
		if (!bProfDone && float(GetWorld()->GetTimeSeconds()) >= GXGearProfileTest)
		{
			bProfDone = true;
			const int32 Save = ProfileIdx;
			for (int32 i = 0; i < XGearProfiles::Num(); ++i)
			{
				ProfileIdx = i;
				const XGearProfiles::FProfile& P = XGearProfiles::Get(i);
				// 各軸を実効値に写して**届いていること**を並べる（合計一定 = 配分だけ違う の実証）
				UE_LOG(LogTemp, Warning,
				       TEXT("[PROFILE] A/B %s: 速度%d→VMaxEff %.2fm/s / ネット%d→Lv 上限 %d / "
				            "射撃%d→KB ×%.2f（合計 %d）"),
				       *P.Name, P.Speed, VMaxEff(), P.Net, ProfileNetCapLv(),
				       P.Shot, ProfileShotMul(P.Shot), P.Speed + P.Net + P.Shot);
			}
			ProfileIdx = Save;
			extern int32 GXGearGearUniform;   // 🔴 v166 §1（定義は下方）
			// ══════ 🔴 v166 §1: ゲートを**反転**する（docs/72 §1.4）══════
			//   旧: 「9 機それぞれの値が実効値へ届く」（配分の差を主張する検査）
			//   新: 🔴 **「9 機が同一であること」**（差が 0 であることを主張する検査）
			//   🔴 反転しないと、正しい実装（全機同一）で ❌ が出続ける（docs/56 §5.40）。
			{
				float V0 = -1.f, KB0 = -1.f;
				int32 Lv0 = -1, NDiff = 0;
				FString Worst;
				for (int32 i = 0; i < XGearProfiles::Num(); ++i)
				{
					ProfileIdx = i;
					const float V = VMaxEff();
					const int32 Lv = ProfileNetCapLv();
					const float KB = ProfileShotMul(ProfileShotAxis());
					if (i == 0) { V0 = V; Lv0 = Lv; KB0 = KB; }
					else if (!FMath::IsNearlyEqual(V, V0, 0.01f) || Lv != Lv0
					         || !FMath::IsNearlyEqual(KB, KB0, 0.01f))
					{
						++NDiff;
						if (Worst.IsEmpty())
						{
							Worst = FString::Printf(TEXT("%s(V %.2f/Lv %d/KB %.2f)"),
							                        *XGearProfiles::Get(i).Name, V, Lv, KB);
						}
					}
				}
				ProfileIdx = Save;
				// ══════ 🔴 v199 §2: EVOFLAT は 4 値（LogEvoFlat4 = 起動 census と同じ 1 本・式を書き写さない）══════
				LogEvoFlat4(TEXT("xgear.ProfileTest"));
				// ══════ 🔴 v178 §1c: スロットル比例の**実効値**を測る ══════
				//   🔴 上の [EVOFLAT] は `Omega0Eff()`（素の値）を測っているので、
				//      スロットル比例を入れても**必ず通る**。通ったことは新しい挙動の
				//      証拠にならない（空振りの合格 / docs/56 §5.49）。
				//      → 実効値を別に測る。①全開で ω0 ②アイドリングで約 55%
				//      ③スロットル 0 でも下限が残る（= 舵が死なない）。
				{
					extern int32 GXGearOmegaThrottle;
					extern float GXGearOmegaFloor;
					extern float GXGearOmegaPow;
					extern float XGearOmegaThrK(float);
					const float W0 = Omega0Eff();
					// 🔴 v179: 係数は**走りと同じ 1 本**を呼ぶ（式を書き写さない）。
					//   書き写すと「ゲートは累乗・走りは線形」が作れてしまう。
					auto Eff = [&](float T) -> float
					{
						return (GXGearOmegaThrottle == 0) ? W0 : W0 * XGearOmegaThrK(T);
					};
					const float E100 = Eff(1.00f), E55 = Eff(0.55f), E00 = Eff(0.00f);
					// 🔴 両側その 2: **bot に届いているか**を数で出す。
					//   スロットル比例は `TickHandlingV2` の中だけに入れた。
					//   handling V2 は**プレイヤー憑依機にしか立たない**（4567 行の `if (!bHandlingV2 && PCr)`）
					//   ので、bot は legacy 経路（`UpdateFacing` / TurnRateDeg）のままになる。
					//   🔴 これは推測で済ませない。実際に何機が V2 かを数える。
					int32 NV2Player = 0, NV2Bot = 0, NLegacyBot = 0;
					for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
					{
						if (!*It) { continue; }
						if (It->bHandlingV2) { It->IsPlayerControlled() ? ++NV2Player : ++NV2Bot; }
						else if (!It->IsPlayerControlled()) { ++NLegacyBot; }
					}
					// 🔴 期待値は**表から導く**（べた書きしない）。n を変えたら期待値も追う。
					const float Want55 = W0 * FMath::Max(GXGearOmegaFloor,
						FMath::Pow(0.55f, FMath::Max(0.01f, GXGearOmegaPow)));
					const bool bPass = (GXGearOmegaThrottle == 0)
						? (FMath::IsNearlyEqual(E100, W0, 0.1f) && FMath::IsNearlyEqual(E00, W0, 0.1f))
						: (FMath::IsNearlyEqual(E100, W0, 0.1f)
						   && FMath::IsNearlyEqual(E55, Want55, 0.5f)
						   && E00 > 1.f);
					UE_LOG(LogTemp, Warning,
					       TEXT("[OMEGA-THR] 🔴 実効角速度: 素 %.1f ｜ 全開 **%.1f** / アイドリング(0.55)"
					            " **%.1f**（表の期待 %.1f）/ スロットル0 **%.1f**°/s"
					            "（累乗 n=%.2f・下限 ×%.2f）"
					            " ｜ 比例=%d ｜ %s ｜ 🔴 操舵が死なない = スロットル0 で %s"
					            " ｜ 🔴 届く範囲: V2 自機 **%d** / V2 bot **%d** / legacy bot **%d**"
					            "（比例は V2 の中だけ = bot は従来の回頭）"),
					       W0, E100, E55, Want55, E00, GXGearOmegaPow, GXGearOmegaFloor,
					       GXGearOmegaThrottle,
					       bPass ? TEXT("ALL PASS") : TEXT("FAIL 実効値が表と合わない"),
					       E00 > 1.f ? TEXT("✅ 舵が残る") : TEXT("🔴 舵が消える"),
					       NV2Player, NV2Bot, NLegacyBot);
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[PROFILE] 🔴 v166 同一性ゲート: %d 機 / 基準 V %.2fm/s・Lv %d・KB ×%.2f"
				            " ｜ 食い違い **%d 件**（0 が条件）%s%s ｜ 一様=%d %s"),
				       XGearProfiles::Num(), V0, Lv0, KB0, NDiff,
				       Worst.IsEmpty() ? TEXT("") : TEXT(" 例 "), *Worst,
				       GXGearGearUniform,
				       NDiff == 0 ? TEXT(" ALL PASS") : TEXT(" FAIL 能力差が残っている"));
			}
		}
	}
	// ---- 🔴 v40 §0 リグ: 実キー経路の切断点特定（決定論的事実 = キー同値・入力モード・フォーカス）----
	if (GXGearBladeRealKeyTest > 0.f)
	{
		if (APlayerController* KPC = Cast<APlayerController>(GetController()))
		{
			static bool bKeyDiagDone = false;
			if (!bKeyDiagDone && float(GetWorld()->GetTimeSeconds()) >= GXGearBladeRealKeyTest)
			{
				bKeyDiagDone = true;
				// 容疑2: FKey(FName("V")) が EKeys::V と一致するか（バインド構築の同値性）
				const FKey KFromName(FName(TEXT("V")));
				const bool bValid = KFromName.IsValid();
				const bool bEq = (KFromName == EKeys::V);
				// 容疑1: フリーカーソル（GameAndUI）でゲームビューポートがキーボードフォーカスを持つか
				bool bVpFocus = false;
				if (UGameViewportClient* GVC = GetWorld()->GetGameViewport())
				{
					if (FViewport* Vp = GVC->Viewport)
					{
						bVpFocus = Vp->HasFocus();
					}
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] 🔴 実キー経路 切断点計測: FKey(\"V\")有効=%d・EKeys::V と一致=%d "
				            "(表示=%s) / bHandlingV2=%d / ビューポート・キーボードフォーカス=%d / "
				            "bShowMouseCursor=%d"),
				       bValid ? 1 : 0, bEq ? 1 : 0, *KFromName.ToString(), bHandlingV2 ? 1 : 0,
				       bVpFocus ? 1 : 0, KPC->bShowMouseCursor ? 1 : 0);
			}
		}
	}
	// ---- v39 §2 リグ: バルーンだけが被弾点 → 破裂で撃墜（ショット→バルーンの end-to-end）----
	if (GXGearBalloonTest > 0.f && Cast<APlayerController>(GetController()))
	{
		const float BSes = float(GetWorld()->GetTimeSeconds());
		static int32 BPhase = 0;
		static float BT0 = 0.f;
		static TWeakObjectPtr<AXGearMob> BPe;
		if (BPhase == 0 && BSes >= GXGearBalloonTest)
		{
			// 眼前 8m の PE を捕獲 → 浮上 + ドローン出現
			float BestD = 1e12f;
			AXGearMob* Near = nullptr;
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				if (It->MobState == EMobState::Dead || It->MobState == EMobState::Return
				    || It->IsLevitating()) { continue; }
				const float D = FVector::DistSquared(It->GetActorLocation(), GetActorLocation());
				if (D < BestD) { BestD = D; Near = *It; }
			}
			if (Near)
			{
				const FVector Fw = GetActorForwardVector().GetSafeNormal2D();
				Near->RigMoveHome(GetActorLocation() + Fw * 8.f * M2CM);
				Near->CaptureMob(this);   // 自分が捕獲 = 浮上 + 自分色ドローン
				BPe = Near;
				BPhase = 1;
				BT0 = BSes;
				UE_LOG(LogTemp, Warning, TEXT("[NET] BalloonTest: %s を捕獲 → ドローン浮上を待つ"),
				       *Near->GetName());
			}
			else { UE_LOG(LogTemp, Error, TEXT("[NET] 🔴 BalloonTest: PE 不在")); BPhase = 9; }
		}
		else if (BPhase == 1 && BSes >= BT0 + 2.0f)
		{
			// ドローンのバルーンへショット（本体ではなく的を狙う = 被弾点の実在）
			AXGearCaptureDrone* Dr = nullptr;
			for (TActorIterator<AXGearCaptureDrone> It(GetWorld()); It; ++It)
			{
				if (It->IsBalloonLive()) { Dr = *It; break; }
			}
			if (Dr)
			{
				const FVector Aim = (Dr->GetBalloonLoc() - GetActorLocation()).GetSafeNormal();
				Energy = EnergyMax;
				ShotFireT = 0.f;
				const bool bFired = TryFireShot(TEXT("BalloonTest 狙撃"), &Aim);
				UE_LOG(LogTemp, Warning,
				       TEXT("[NET] BalloonTest: バルーンへショット（発射 %s / 的まで %.1fm）"),
				       bFired ? TEXT("成功") : TEXT("失敗"),
				       FVector::Dist(Dr->GetBalloonLoc(), GetActorLocation()) / M2CM);
				BPhase = 2;
				BT0 = BSes;
			}
			else if (BSes >= BT0 + 6.f) { BPhase = 9; }
		}
		else if (BPhase == 2 && BSes >= BT0 + 1.5f)
		{
			AXGearMob* M = BPe.Get();
			const bool bKnocked = M && !M->IsLevitating() && M->MobState != EMobState::Dead;
			UE_LOG(LogTemp, Warning,
			       TEXT("[NET] BalloonTest 判定: バルーン被弾で PE 撃墜=%s（浮上解除 = 中立へ / 撃墜 %d 件）→ %s"),
			       bKnocked ? TEXT("○") : TEXT("×"), XGearShot::Stats().Shootdowns,
			       (bKnocked && XGearShot::Stats().Shootdowns > 0)
			           ? TEXT("✅ バルーンだけが被弾点 = end-to-end 実在")
			           : TEXT("🔴 要調査（本体被弾無効 or 未命中）"));
			BPhase = 3;
		}
	}
	// ---- v38 §3 リグ: 残骸粒の吸着回収 → 小数価値の進化寄与（機構の生存証明）----
	if (GXGearDebrisTest > 0.f && Cast<APlayerController>(GetController()))
	{
		const float DSes = float(GetWorld()->GetTimeSeconds());
		static int32 DPhase = 0;
		static float DT0 = 0.f;
		static float DProg0 = 0.f;
		if (DPhase == 0 && DSes >= GXGearDebrisTest)
		{
			// v39: ホールドは使わない（近接ホールドは機体ボディ+機雷が画を埋め、粒の実写が見えない）。
			//   AutoPilot 0 で自機は静止。粒はチェイス距離から観察できる。
			DProg0 = OrbTotalF;
			if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
			{
				F1->DropOrbsAt(GetActorLocation(), 3, TEXT("DebrisTest"));   // evo3 = 16 粒・総価値 2.0
			}
			DPhase = 1;
			DT0 = DSes;
			UE_LOG(LogTemp, Warning, TEXT("[ORB] DebrisTest 開始: 足元に evo3 粒 16 個（総価値 2.0）"));
		}
		else if (DPhase == 1 && DSes >= DT0 + 2.5f)
		{
			const float Gained = OrbTotalF - DProg0;
			UE_LOG(LogTemp, Warning,
			       TEXT("[ORB] DebrisTest 判定: 吸着で総価値 +%.2f（設計 2.0 / evo %d）→ %s"),
			       Gained, EvoStage,
			       (Gained >= 1.8f) ? TEXT("✅ 粒は近づくだけで回収され進化に寄与する")
			                        : TEXT("🔴 回収されない（吸着経路を要調査）"));
			DPhase = 2;
		}
	}
	// ---- v38 §6 リグ: 近接ブレードの 4m 境界 A/B + PE 非適用（陰性対照）----
	if (GXGearBladeMeleeTest > 0.f && Cast<APlayerController>(GetController()))
	{
		const float MSes = float(GetWorld()->GetTimeSeconds());
		static int32 MPhase = 0;
		static float MT0 = 0.f;
		static TWeakObjectPtr<AXGearPawn> MIn, MRadOut, MAng;
		static TWeakObjectPtr<AXGearMob> MPe;
		static FVector MInP0, MRadOutP0, MAngP0, MPeP0;
		static float MPeHp0 = -1.f, MInRpm0 = -1.f;
		if (MPhase == 0 && MSes >= GXGearBladeMeleeTest)
		{
			// 🔴 v39 §0a: DebugHoldAt は**入力処理ごと止める**（v36 の教訓）→ 合成 V が届かない。
			//   AutoPilot 0 + 無入力なら自機は自然静止するので、ホールドは使わない（入力パスを生かす）。
			//   v41: 扇（RM5m・±65°）の 3 境界を挟む: 内(距離○角度○) / 半径外(距離×) / 角度外(角度×)。
			const FVector Fw = GetActorForwardVector().GetSafeNormal2D();
			const FVector Rt = FVector::CrossProduct(FVector::UpVector, Fw).GetSafeNormal();
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			MIn = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(),      // 内: 前方 4.0m（斬れる）
				GetActorLocation() + Fw * 4.0f * M2CM + FVector(0, 0, 150.f), FRotator::ZeroRotator, SP);
			MRadOut = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(),  // 半径外: 前方 6.0m（無傷）
				GetActorLocation() + Fw * 6.0f * M2CM + FVector(0, 0, 150.f), FRotator::ZeroRotator, SP);
			MAng = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(),     // 角度外: 右 90°・3m（無傷）
				GetActorLocation() + Rt * 3.0f * M2CM + FVector(0, 0, 150.f), FRotator::ZeroRotator, SP);
			if (MIn.IsValid()) { MIn->ApplyGearScale(V9GearScale); }
			if (MRadOut.IsValid()) { MRadOut->ApplyGearScale(V9GearScale); }
			if (MAng.IsValid()) { MAng->ApplyGearScale(V9GearScale); }
			// PE を 3m 前方に置く（陰性対照 = ブレードは PE に無効）
			float BestD = 1e12f;
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				if (It->MobState == EMobState::Dead || It->MobState == EMobState::Return) continue;
				const float D = FVector::DistSquared(It->GetActorLocation(), GetActorLocation());
				if (D < BestD) { BestD = D; MPe = *It; }
			}
			if (MPe.IsValid())
			{
				MPe->RigMoveHome(GetActorLocation() + Fw * 3.0f * M2CM);
			}
			MPhase = 1;
			MT0 = MSes;
		}
		else if (MPhase == 1 && MSes >= MT0 + 0.3f)
		{
			// スナップショット → 発動
			MInP0 = MIn.IsValid() ? MIn->GetActorLocation() : FVector::ZeroVector;
			MRadOutP0 = MRadOut.IsValid() ? MRadOut->GetActorLocation() : FVector::ZeroVector;
			MAngP0 = MAng.IsValid() ? MAng->GetActorLocation() : FVector::ZeroVector;
			MInRpm0 = MIn.IsValid() ? MIn->RPMn : -1.f;
			MPeP0 = MPe.IsValid() ? MPe->GetActorLocation() : FVector::ZeroVector;
			MPeHp0 = MPe.IsValid() ? MPe->TurfHp() : -1.f;
			Energy = EnergyMax;
			BladeMeleeCd = 0.f;
			// 🔴 v39 §0a: **製品入力パス経由**で発動（合成 V）。PollInputV2 の V ブロックが TryBlade を呼ぶ。
			bRigBladeKey = true;
			MPhase = 2;
			MT0 = MSes;
		}
		else if (MPhase == 2 && MSes >= MT0 + 1.2f)
		{
			bRigBladeKey = false;   // 合成 V を閉じる
			const float InMove = MIn.IsValid() ? FVector::Dist2D(MIn->GetActorLocation(), MInP0) / M2CM : -1.f;
			const float RadOutMove = MRadOut.IsValid() ? FVector::Dist2D(MRadOut->GetActorLocation(), MRadOutP0) / M2CM : -1.f;
			const float AngOutMove = MAng.IsValid() ? FVector::Dist2D(MAng->GetActorLocation(), MAngP0) / M2CM : -1.f;
			const float PeMove = MPe.IsValid() ? FVector::Dist2D(MPe->GetActorLocation(), MPeP0) / M2CM : -1.f;
			const float InRpmD = (MIn.IsValid() && MInRpm0 >= 0.f) ? MInRpm0 - MIn->RPMn : -1.f;
			const bool bPeHpSame = MPe.IsValid() && MPeHp0 >= 0.f && FMath::IsNearlyEqual(MPe->TurfHp(), MPeHp0, 0.5f);
			UE_LOG(LogTemp, Warning,
			       TEXT("[BLADE] 扇 境界 A/B 判定（合成 V = 製品入力パス）: 内(前方4m) 変位 %.2fm・RPMチップ %.3f / "
			            "半径外(前方6m) 変位 %.2fm / 角度外(右90°3m) 変位 %.2fm / PE 変位 %.2fm・HP不変 %s → %s"),
			       InMove, InRpmD, RadOutMove, AngOutMove, PeMove, bPeHpSame ? TEXT("○") : TEXT("×"),
			       (InMove > 0.5f && RadOutMove < 0.3f && AngOutMove < 0.3f && bPeHpSame)
			           ? TEXT("✅ 扇内=斬れる / 半径外=無傷 / 角度外=無傷 / PE=無効 / 入力→発動 実在")
			           : TEXT("🔴 要調査"));
			MPhase = 3;
		}
	}
	// 🔴 v42 §0: カーソルの先を同定（球体問題の決着）。指定秒に 1 回発火。
	// 🔴 v64a: 任意召喚 / 不死鳥の検証表示（自機のみ）
	if (Cast<APlayerController>(GetController()))
	{
		if (GXGearFoxSummon != 0)
		{
			GXGearFoxSummon = 0;
			GrantKillstreak(EXGearKsKind::Foxhound);
			UE_LOG(LogTemp, Warning, TEXT("[FOX] xgear.FoxSummon で任意召喚（執行を待たない）"));
		}
		if (GXGearPhxShow != 0 && !bPhxShown)
		{
			bPhxShown = true;
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			const FVector At = GetActorLocation()
				+ GetActorForwardVector().GetSafeNormal2D() * 8.f * M2CM
				+ FVector(0.f, 0.f, 4.f * M2CM);
			if (GetWorld()->SpawnActor<AXGearPhoenix>(AXGearPhoenix::StaticClass(), At,
			                                          GetActorRotation(), SP))
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[PHX] 検証表示（前方 8m・上空 4m）= **ゲーム内の役割は未実装**"));
			}
		}
	}
	// 🔴 v64 C-30: 狐追従カメラ（自機のみ・SpringArm を狐へ向ける）
	if (GXGearFoxCam > 0.f && Cast<APlayerController>(GetController()) && SpringArm && Camera)
	{
		if (float(GetWorld()->GetTimeSeconds()) >= GXGearFoxCam)
		{
			AXGearFoxhound* Nearest = nullptr;
			float BestD = 1e9f;
			for (TActorIterator<AXGearFoxhound> It(GetWorld()); It; ++It)
			{
				const float D = FVector::Dist(It->GetActorLocation(), GetActorLocation());
				if (D < BestD) { BestD = D; Nearest = *It; }
			}
			if (Nearest)
			{
				// 狐の**後方やや上**から、一定距離・一定仰角で追う（框に入れ続ける）
				const FVector FoxL = Nearest->GetActorLocation();
				const FVector Fwd = Nearest->GetActorForwardVector().GetSafeNormal2D();
				const float Dist = FMath::Max(1.f, GXGearFoxCamDist) * M2CM;
				const float Up = Dist * FMath::Tan(FMath::DegreesToRadians(-GXGearFoxCamPitch));
				// 🔴 v68 C-30（Ric 指示）: **狙うのはアクタ位置+決め打ちではなく、
				//   実際に描かれている幾何の中心**（docs/56 §1l）。
				//   v65 はアクタ位置を測って「框の中」と言い、幾何はその上に在って映らなかった。
				//   接地合わせ（−43cm）の後は**足元が原点**なので、胴は必ず原点より上に在る。
				//   定数で当てず、毎 tick バウンズから取る（倍率や資産が変わっても追従する）。
				const FBox FoxBox = Nearest->GetComponentsBoundingBox(/*bNonColliding=*/true);
				const FVector AimAt = FoxBox.IsValid ? FoxBox.GetCenter()
				                                     : (FoxL + FVector(0, 0, 40.f));
				const FVector CamL = AimAt - Fwd * Dist + FVector(0.f, 0.f, Up);
				// 🔴 SpringArm がカメラ姿勢を毎 tick 上書きするので、
				//   **絶対変換**に切り替えてから置く（実測で「置いても効かない」を踏んだ）。
				// 🔴 v68: それでも**向きは効かなかった**（実測 = 位置ズレ 0.0m なのに yaw 106°、
				//   実視点は毎フレーム (yaw 0.0, pitch 8.5) で固定 = 別の供給源）。
				//   `SpringArm->bUsePawnControlRotation = false` も試したが効かず、
				//   🔴 **共有のカメラ設定を壊すだけだったので戻した**（通常のチェイスカメラに
				//   影響する変更を、採用しないリグのために残さない）。
				//   → 採用方式は `xgear.FoxPark`（被写体を框へ置く / v67b で実証済み）。
				Camera->SetUsingAbsoluteLocation(true);
				Camera->SetUsingAbsoluteRotation(true);
				Camera->SetWorldLocation(CamL);
				Camera->SetWorldRotation((AimAt - CamL).Rotation());
				if (!bFoxCamLogged)
				{
					bFoxCamLogged = true;
					UE_LOG(LogTemp, Warning,
					       TEXT("[FOXCAM] 追従開始: 距離 %.1fm / 仰角 %.0f° "
					            "— 狐を框に入れ続ける（docs/59 C-30）"),
					       GXGearFoxCamDist, GXGearFoxCamPitch);
				}
				// 🔴 v68: framing は**幾何で**検証する（アクタ位置では検証しない = v65 の轍）。
				//   バウンズの**上端と下端の両方**が画角に収まっているかを毎秒出す。
				FoxCamLogT -= DeltaSeconds;
				if (FoxCamLogT <= 0.f && FoxBox.IsValid)
				{
					FoxCamLogT = 1.0f;
					const FVector Look = (AimAt - CamL).GetSafeNormal();
					auto ElevOf = [&](float Z)
					{
						const FVector R = FVector(AimAt.X, AimAt.Y, Z) - CamL;
						const float Fd = FVector::DotProduct(R, Look);
						const FVector Perp = R - Look * Fd;
						const float S = (Perp.Z >= 0.f) ? Perp.Size() : -Perp.Size();
						return FMath::RadiansToDegrees(FMath::Atan2(S, FMath::Max(1.f, Fd)));
					};
					const float ETop = ElevOf(FoxBox.Max.Z);
					const float EBot = ElevOf(FoxBox.Min.Z);
					const float HalfV = 27.3f;   // 縦半画角（docs/13 §15.5）
					const bool bIn = FMath::Abs(ETop) <= HalfV && FMath::Abs(EBot) <= HalfV;
					// 🔴 v68: **置いたつもりの位置ではなく、実際に描画に使われている視点**を測る。
					//   「framing は合っているのに画に狐が居ない」= 視点が別物という型
					//   （docs/56 類型A: 別の駆動源）。ここを測らないと永久に割れない。
					FVector VPos = FVector::ZeroVector; FRotator VRot = FRotator::ZeroRotator;
					if (APlayerController* PC2 = Cast<APlayerController>(GetController()))
					{
						PC2->GetPlayerViewPoint(VPos, VRot);
					}
					const float ViewErrM = FVector::Dist(VPos, CamL) / M2CM;
					// 🔴 v68: **位置が合っていても向きが合っているとは限らない。**
					//   実測でそうだった（ズレ 0.0m なのに狐が框の右端に居た）。
					//   位置だけ測って「効いている」と言うのは片側検査である（docs/13 §12）。
					const FRotator WantRot = (AimAt - CamL).Rotation();
					const float ViewYawErr = FMath::Abs(
						FRotator::NormalizeAxis(VRot.Yaw - WantRot.Yaw));
					const float ViewPitchErr = FMath::Abs(
						FRotator::NormalizeAxis(VRot.Pitch - WantRot.Pitch));
					// 🔴 狐は SetActorLocation で動くので GetVelocity() は 0 を返しうる。
					//   実変位から出す（計器が自分を測らないように）。
					const float MovedMps = (FoxCamPrevValid && DeltaSeconds > 1e-4f)
						? FVector::Dist(Nearest->GetActorLocation(), FoxCamPrevPos) / M2CM / 1.0f
						: -1.f;
					FoxCamPrevPos = Nearest->GetActorLocation(); FoxCamPrevValid = true;
					UE_LOG(LogTemp, Warning,
					       TEXT("[FOXCAM] 幾何 framing: 狙点=バウンズ中心 / 全高 %.2fm /"
					            " 上端 %+.1f° 下端 %+.1f°（縦半画角 ±%.1f°）→ **%s** /"
					            " カメラ〜狐 %.1fm / 狐の実変位 %.1fm/s /"
					            " 🔴 実視点ズレ 位置 **%.1fm** 向き **yaw %.1f° pitch %.1f°**"
					            " / 実視点 (yaw %.1f pitch %.1f) ←→ 狙い (yaw %.1f pitch %.1f)"
					            " / SpringArm 実回転 (pitch %.1f yaw %.1f)"),
					       (FoxBox.Max.Z - FoxBox.Min.Z) / M2CM, ETop, EBot, HalfV,
					       bIn ? TEXT("框の中") : TEXT("🔴 框の外"),
					       FVector::Dist(CamL, AimAt) / M2CM, MovedMps,
					       ViewErrM, ViewYawErr, ViewPitchErr,
					       VRot.Yaw, VRot.Pitch, WantRot.Yaw, WantRot.Pitch,
					       SpringArm->GetComponentRotation().Pitch,
					       SpringArm->GetComponentRotation().Yaw);
				}
			}
		}
	}
	// 🔴 v63 検証リグ: 執行報酬 2 種 + セムテックスを順に強制（自機のみ）
	// 🔴 v77 / docs/63 §4(a): 報復割引の減衰
	if (RevengeT > 0.f) { RevengeT = FMath::Max(0.f, RevengeT - DeltaSeconds); }
	// 🔴 v78 §1（Ric 裁定）: **溜め込みの可視化は「床を照らす」から「機体が光る」へ変更**。
	//   v77 は実ライトで足元を照らしたが、床は既に多数の光源で混んでおり
	//   13,067lm 出しても画は **1.01 倍**（= 埋もれる）。
	//   🔴 伝えたいのは「この機体は多く持っている」という**機体の属性**なので、
	//     床ではなく**機体自身のエミッシブ**を強める（自機色）。高 pt 帯では脈動を足す。
	//   🔴 球体・円盤・幾何形の光は使わない（docs/13 §20/§25/§25z）= 既存の機体材質を強めるだけ。
	{
		if (HoardLit)   // v77 の床ライトは廃止（残骸を残さない）
		{
			HoardLit->DestroyComponent();
			HoardLit = nullptr;
		}
		// 🔴 v101 / C-48: **engine 自身の台帳**を 10s ごとに出す（docs/56 §1d = 同じ量を
		//   独立した 2 通りで測る）。解析側（ログ行の集計）と食い違えば、
		//   **どちらが壊れているか**を名指しできる。恒等式は 獲得 − 消費 − 落とし = 現在。
		//   🔴 v100 の仮説「リスポーンで KsPtCur がリセットされる」は**外れ** —
		//     `KsPtCur` を触るのは AddKsPt / TryFireTier / KsDropOnExecuted の 3 箇所だけで、
		//     代入（リセット）は 1 つも無い。だから engine 側で恒等式を直接測る。
		{
			KsLedgerLogT -= GetWorld()->GetDeltaSeconds();
			if (KsLedgerLogT <= 0.f && (KsPtGained > 0.f || KsPtSpent > 0.f || KsPtDropped > 0.f))
			{
				KsLedgerLogT = 10.f;
				const float Want = KsPtGained - KsPtSpent - KsPtDropped;
				UE_LOG(LogTemp, Warning,
				       TEXT("[KSPT-LEDGER] %s 獲得 %.4f − 消費 %.4f − 落とし %.4f = **%.4f**"
				            " ｜ 実際の現在 **%.4f** ｜ 差 **%+.4f**%s（累計 %.4f）"),
				       *GetName(), KsPtGained, KsPtSpent, KsPtDropped, Want, KsPtCur,
				       KsPtCur - Want,
				       FMath::Abs(KsPtCur - Want) < 0.0005f ? TEXT(" ✅ 一致") : TEXT(" 🔴 **不一致**"),
				       KsPtTotal);
			}
		}
		HoardK = FMath::Clamp(KsPtCur / V77::HoardFullPt, 0.f, 1.f);
		// 🔴 v79: 脈動は**下へ振る**（上は飽和して見えない = 実測）。
		//   振幅・周期とも pt に比例させ、溜め込むほど**深く速く**脈打つ。
		float Pulse = 1.f;
		if (HoardK > V78::HoardPulseFrom)
		{
			const float A = (HoardK - V78::HoardPulseFrom)
				/ FMath::Max(0.01f, 1.f - V78::HoardPulseFrom);
			const float Hz = FMath::Lerp(V78::HoardPulseHzLo, V78::HoardPulseHzHi, A);
			HoardPulseT += DeltaSeconds * Hz * 2.f * PI;
			// sin を 0..1 にして「基準 → 谷」へ落とす（1 を超えない = 飽和側へ行かない）
			const float S01 = 0.5f + 0.5f * FMath::Sin(HoardPulseT);
			Pulse = 1.f - V78::HoardPulseDepth * A * S01;
		}
		const float AddEff = (GXGearHoardAdd >= 0.f) ? GXGearHoardAdd : V78::HoardEmissiveAdd;
		// 🔴 v197 §3（docs/74 §4.3）: pt 由来の発光は既定で外す（段だけが発光を動かす）。xgear.HoardGlow 1 で戻る
		HoardEmissiveMul = (GXGearHoardGlow != 0) ? (1.f + AddEff * HoardK) * Pulse : 1.f;
		// 🔴 v78 実測の是正: エミッシブの適用は `TickStealth`（消灯処理）の中にしかなく、
		//   **通常時は一度も走っていなかった**（倍率 ×2.37 を出しても画素は 1.00 倍）。
		//   = docs/56 類型B「在る vs 効く」。値を作る所と**適用する所**は別物である。
		//   → 毎 tick ここで適用する（消灯中は TickStealth 側が 0 を書くので競合しない）。
		// 🔴 v127: 対照のためのメッシュ非表示（自機のみ・既定 0）
		if (IsPlayerControlled() && Body)
		{
			const bool bWantHide = (GXGearSelfMeshHide != 0);
			if (Body->bHiddenInGame != bWantHide && !bExecHidden)
			{
				Body->SetHiddenInGame(bWantHide);
				UE_LOG(LogTemp, Warning,
				       TEXT("[SELFMESH] 自機のメッシュを **%s**（飽和の測り直しの対照）"),
				       bWantHide ? TEXT("隠した") : TEXT("戻した"));
			}
		}
		if (GearMid && !IsStealth())
		{
			// 🔴 v108: 機体ごとの係数をここにも掛ける。
			//   忘れると**脈動のたびに元の強さへ戻る**（= 抑えたつもりで抑わっていない）。
			GearMid->SetScalarParameterValue(TEXT("GearEmissiveMul"),
			                                 XGearGearEmisBase() * HoardEmissiveMul
			                                 * GearEmisKeyMul * EvoGlowMul());   // v197 §3: 段の倍率
		}
		if (IsPlayerControlled())
		{
			HoardLogT -= DeltaSeconds;
			if (HoardLogT <= 0.f)
			{
				HoardLogT = 1.0f;
				// 🔴 「書いた」ではなく「**入っている**」を読み戻して確かめる（docs/56 類型B）。
				float ReadBack = -1.f;
				if (GearMid) { ReadBack = GearMid->K2_GetScalarParameterValue(TEXT("GearEmissiveMul")); }
				// 🔴 v79 §1: **測定窓を推測で置かない**。自機を画面へ射影して座標を出す。
				//   v78/v79 の A/B はすべて窓が路面のストライプと HUD 文字を見ており、
				//   そこから出た「飽和が真因」も含めて**結論が無効**だった。
				// 🔴 v80 §1: **アクタ原点ではなく、描画される幾何（バウンズ）の中心**を射影する。
				//   v79 は原点を射影して窓を置いたが機体が入らなかった（C-34 と同型）。
				//   併せて **IMMUNITY（リスポーン無敵 = 機体が隠れる）**も出し、
				//   測ってよい瞬間かを窓の側で判定できるようにする。
				if (APlayerController* PC2 = Cast<APlayerController>(GetController()))
				{
					int32 VX = 0, VY = 0;
					PC2->GetViewportSize(VX, VY);
					// 🔴 `GetComponentsBoundingBox` は無効な箱を返した（実測 IsValid=0）。
					//   測りたいのは**機体 Body の描画バウンズ**そのものなので直接使う。
					const FBoxSphereBounds BS = Body ? Body->Bounds : FBoxSphereBounds(ForceInit);
					const FVector BCtr = BS.Origin;
					const float BTopZ = BS.Origin.Z + BS.BoxExtent.Z;
					const bool bHasB = (BS.SphereRadius > 1.f);
					FVector2D SPo, SPb, SPt;
					const bool bO = PC2->ProjectWorldLocationToScreen(GetActorLocation(), SPo);
					const bool bB = bHasB && PC2->ProjectWorldLocationToScreen(BCtr, SPb);
					const bool bT = bHasB && PC2->ProjectWorldLocationToScreen(
							FVector(BCtr.X, BCtr.Y, BTopZ), SPt);
					const float PxH = (bB && bT) ? FMath::Abs(SPb.Y - SPt.Y) * 2.f : -1.f;
					UE_LOG(LogTemp, Warning,
					       TEXT("[KSPT-WIN] t=%.1f 原点=(%.0f,%.0f) / **幾何中心=(%.0f,%.0f)**"
					            " 正規化(%.3f,%.3f) / 画面上の高さ≒**%.0fpx** / 画面 %dx%d"
					            " / 🔴 IMMUNITY=%d（1 のとき機体は隠れる = 測らない）"),
					       GetWorld()->GetTimeSeconds(),
					       bO ? SPo.X : -1.f, bO ? SPo.Y : -1.f,
					       bB ? SPb.X : -1.f, bB ? SPb.Y : -1.f,
					       (bB && VX) ? SPb.X / float(VX) : -1.f,
					       (bB && VY) ? SPb.Y / float(VY) : -1.f,
					       PxH, VX, VY, IsImmune() ? 1 : 0);
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[KSPT] 溜め込み発光（機体）: 現在 %.2fpt → K=%.2f →"
				            " **エミッシブ ×%.2f**（脈動 ×%.2f / 基準 ×%.1f）"
				            " ‖ GearMid=%s / 読み戻し **%.2f** / Body材=%s"),
				       KsPtCur, HoardK, HoardEmissiveMul, Pulse, GXGearGearEmissiveMul,
				       GearMid ? TEXT("有") : TEXT("🔴 無"), ReadBack,
				       (Body && Body->GetMaterial(0)) ? *Body->GetMaterial(0)->GetName()
				                                      : TEXT("🔴 無"));
				// 🔴 v126 §1: A3（脈動）/ A4（明るさ）を**名前で引ける形**でも出す。
				//   これは engine 側の値 = **1 本目の測り方**。
				//   2 本目は画素（実写）で、両方が一致して初めて「出ている」と言える
				//   （同じ量を独立 2 経路で測る = docs/56 §1d）。
				XGearData::FRec(TEXT("hoard"))
					.Add(TEXT("pt"), KsPtCur).Add(TEXT("k"), HoardK)
					.Add(TEXT("emis"), HoardEmissiveMul).Add(TEXT("pulse"), Pulse)
					.Add(TEXT("readback"), ReadBack)
					.Add(TEXT("add"), AddEff)
					.Add(TEXT("mid"), GearMid ? 1 : 0)
					.Add(TEXT("immune"), IsImmune())
					.Emit();
			}
		}
	}
	// 🔴 v77: pt 付与（実走・検証用）。押すたびに 1 回だけ効いて自分で 0 へ戻す。
	if (GXGearKsPtGive > 0.f && Cast<APlayerController>(GetController()))
	{
		const float G = GXGearKsPtGive;
		GXGearKsPtGive = 0.f;
		AddKsPt(G, TEXT("xgear.KsPtGive"));
	}
	// 🔴 pt 付与の**後**に並べ替えを処理する（使用可否を同じ tick で示すため）
	// 🔴 v79: ストア並べ替えのリグ（押すたびに 1 回）
	if (GXGearStoreSwap > 0 && Cast<APlayerController>(GetController()))
	{
		const int32 Code = GXGearStoreSwap;
		GXGearStoreSwap = 0;
		// 🔴 v113: **前後の両方**を出す。片側だけだと「中身が段を移動しても定価が変わらない」を
		//   1 本のログの中で示せず、検査がランをまたいで突き合わせることになる
		//   （v113 で実際に踏んだ = 突き合わせの側が誤った。docs/56 §1d の素直な適用）。
		LogKsPriceTable(TEXT("並べ替え前"));
		StoreSwap(Code / 10 - 1, Code % 10 - 1, TEXT("xgear.StoreSwap"));
		// 🔴 v113: 並べ替えの後に**価格表**も出す。コストが中身に付いて動いたことが読める
		//   （旧実装は段に紐づいていたので、同じ段番号なら常に同じ値だった）。
		LogKsPriceTable(TEXT("並べ替え後"));
		// 🔴 反映の実測: 入替後の「段 → 中身 → 使用可否」を全段ぶん出す
		for (int32 i = 0; i < V77::TierN; ++i)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[STORE] 反映確認 段%d: コスト **%.0fpt** / 中身 **%s** / 現在 %.2fpt → %s"),
			       i + 1, KsTierCostEff(i), XGearKsTierName(KsTierKind[i]), KsPtCur,
			       (KsPtCur >= KsTierCostEff(i)) ? TEXT("**使用可**") : TEXT("使用不可"));
		}
	}
	// 🔴 v84: 時刻指定の発動（的が湧いた後に撃たせる）
	if (GXGearSentryAt > 0.f && Cast<APlayerController>(GetController())
	    && float(GetWorld()->GetTimeSeconds()) >= GXGearSentryAt)
	{
		GXGearSentryAt = 0.f;
		GrantSentry();
	}
	// 🔴 v82: セントリーガンの即時発動（検証・実走用）
	if (GXGearSentryNow != 0 && Cast<APlayerController>(GetController()))
	{
		GXGearSentryNow = 0;
		GrantSentry();
	}
	// 🔴 v108 §2 検証リグ: `xgear.ProfileNow N` で**全機に profile を適用し直す**。
	//   v107/v108 の未達 = 初期スポーンは `-ExecCmds` より 1.5s 早く、
	//   さらに bot はリスポーンでも巡回側を通るため、8 機目が一度も当たらなかった。
	//   🔴 **製品と同じ `ApplyProfile`** を呼ぶ（別経路を作らない = docs/39 §0a）。
	if (GXGearProfileNow >= 0 && ProfileIdx != GXGearProfileNow)
	{
		const int32 Want = FMath::Clamp(GXGearProfileNow, 0, XGearProfiles::Num() - 1);
		ApplyProfile(Want, TEXT("xgear.ProfileNow"));
	}
	// 🔴 v106 検証リグ: 段を**製品経路（TryFireTier）で**撃つ（直呼びしない = docs/39 §0a）。
	//   `xgear.TierNow N` = 段 N（1 始まり）を発射。pt が足りなければ**拒否ログが出る**
	//   （= B-f「不足なら出ない」の反例検査にもなる）。
	if (GXGearTierNow > 0 && Cast<APlayerController>(GetController()))
	{
		const int32 Ti = FMath::Clamp(GXGearTierNow - 1, 0, V77::TierN - 1);
		GXGearTierNow = 0;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KS] 🔴 xgear.TierNow → **段%d（%s / %.0fpt）**を製品経路で発射（現在 %.2fpt）"),
		       Ti + 1, XGearKsTierName(KsTierKind[Ti]), KsTierCostEff(Ti), KsPtCur);
		TryFireTier(Ti, TEXT("xgear.TierNow"));
	}
	// 🔴 v76: 即時発動（実走用）。押すたびに 1 回だけ発動して自分で 0 へ戻す。
	if (GXGearKsNow != 0 && Cast<APlayerController>(GetController()))
	{
		GXGearKsNow = 0;
		extern const TCHAR* XGearKsKindLabel(int32);
		UE_LOG(LogTemp, Warning,
		       TEXT("[KS] 🔴 xgear.KsNow → **装備中の %s** を即時発動（実走確認用）"),
		       XGearKsKindLabel(static_cast<int32>(EffectiveKs())));
		GrantKillstreak(EffectiveKs());
	}
	if (GXGearKsTest > 0.f && Cast<APlayerController>(GetController()))
	{
		const float TNow = float(GetWorld()->GetTimeSeconds());
		if (KsTestStage == 0 && TNow >= GXGearKsTest)
		{
			KsTestStage = 1;
			// 🔴 v71 / docs/62 §1: リグも**装備枠**を通す（固定種別を叩かない）。
			//   そうしないと「装備が効いているか」をリグで検証できない。
			extern const TCHAR* XGearKsKindLabel(int32);
			UE_LOG(LogTemp, Warning, TEXT("[KS-TEST] 段1: **装備中の %s** を強制付与"),
			       XGearKsKindLabel(static_cast<int32>(EffectiveKs())));
			GrantKillstreak(EffectiveKs());
		}
		else if (KsTestStage == 1 && TNow >= GXGearKsTest + 8.f)
		{
			KsTestStage = 2;
			UE_LOG(LogTemp, Warning, TEXT("[KS-TEST] 段2: フォックスハウンドを強制召喚"));
			GrantKillstreak(EXGearKsKind::Foxhound);
		}
		else if (KsTestStage == 2 && TNow >= GXGearKsTest + 26.f)
		{
			KsTestStage = 3;
			UE_LOG(LogTemp, Warning, TEXT("[KS-TEST] 段3: セムテックスを強制投擲（弧と予兆）"));
			// 保持していなくても検証できるよう、直接投擲経路を叩く
			UseHeldSemtex(XGearTuning::SMTX_ThrowMaxM,
			              GetActorForwardVector().GetSafeNormal2D(), TEXT("KsTest"));
		}
	}
	// 🔴 v62-18 §2: 融合の強制リグ（自機のみ・1 回だけ）
	if (GXGearFuseTest > 0.f && Cast<APlayerController>(GetController()))
	{
		const float TNow = float(GetWorld()->GetTimeSeconds());
		if (!bFuseTestFired && TNow >= GXGearFuseTest)
		{
			bFuseTestFired = true;
			TryLaunchTurf(TEXT("FuseTest 1 発目"));
			FuseTestSecondT = TNow + 1.2f;   // 1 発目が滞空・縄張りを張るまで待つ
			UE_LOG(LogTemp, Warning, TEXT("[FUSETEST] 1 発目を射出（1.2s 後に同じ場所で 2 発目）"));
		}
		if (FuseTestSecondT > 0.f && TNow >= FuseTestSecondT)
		{
			FuseTestSecondT = -1.f;
			TryLaunchTurf(TEXT("FuseTest 2 発目"));
			UE_LOG(LogTemp, Warning, TEXT("[FUSETEST] 2 発目を射出（融合が起きれば [TURF] に出る）"));
		}
	}
	if (GXGearWhatIsThat > 0.f && Cast<APlayerController>(GetController()))
	{
		static bool bWitDone = false;
		if (!bWitDone && float(GetWorld()->GetTimeSeconds()) >= GXGearWhatIsThat)
		{
			bWitDone = true;
			WhatIsThat();
		}
	}
	// 🔴 緊急診断（v42.2）: 定点 360° スイープ（roaming が hitch 感応で再現しない対策）。
	if (GXGearSpinScan > 0.f && Cast<APlayerController>(GetController()))
	{
		const float now = float(GetWorld()->GetTimeSeconds());
		if (now >= GXGearSpinScan)
		{
			static bool sSpinInit = false;
			static FVector sSpinPos = FVector::ZeroVector;
			static float sSpinBaseYaw = 0.f;
			if (!sSpinInit)
			{
				sSpinInit = true;
				sSpinPos = GetActorLocation();
				sSpinPos.Z += 300.f;   // 少し持ち上げて地平を見渡す（3m）
				sSpinBaseYaw = GetActorRotation().Yaw;
			}
			SetActorLocation(sSpinPos);   // その場に固定
			if (UPrimitiveComponent* R = Cast<UPrimitiveComponent>(GetRootComponent()))
			{
				R->SetPhysicsLinearVelocity(FVector::ZeroVector);
				R->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
			}
			const float yaw = sSpinBaseYaw + (now - GXGearSpinScan) * 30.f;   // 30°/s
			SetActorRotation(FRotator(0.f, yaw, 0.f));
			if (APlayerController* SPC = Cast<APlayerController>(GetController()))
			{
				SPC->SetControlRotation(FRotator(0.f, yaw, 0.f));
			}
		}
	}
	// 🔴 緊急診断（v42.2）: 球体の再同定。roaming は非決定論と判明したので、**毎秒 1 回**発火して
	//   ショットと時刻でアラインできるようにする（球体が写ったショット時刻の行が同定に使える）。上限 30 回。
	if (GXGearBallHunt > 0.f && Cast<APlayerController>(GetController()))
	{
		static float sNextBall = -1.f;
		static int32 sBallCount = 0;
		const float now = float(GetWorld()->GetTimeSeconds());
		if (now >= GXGearBallHunt && sBallCount < 60)
		{
			if (sNextBall < 0.f) { sNextBall = GXGearBallHunt; }
			if (now >= sNextBall)
			{
				sNextBall = now + 1.0f;
				++sBallCount;
				BallHunt();
			}
		}
	}
	// 🔴 v41 §1c リグ: 空振り証明（周囲無人で V を実入力パスから連打 → 発動+視覚+扇内人数を実機ログ+実写で）
	if (GXGearBladeSwingTest > 0.f && Cast<APlayerController>(GetController()))
	{
		const float SSes = float(GetWorld()->GetTimeSeconds());
		static float SNext = 0.f;
		static int32 SN = 0;
		// 🔴 v41.1 §1d 拒否フィードバックの実演: 最初の 1.0s は **CD 拒否（赤明滅）** を保持、次の 0.6s は
		//   **Energy 拒否（橙明滅）** を保持（実写で「押したのに出ない理由」を必ず捉える）。その後に主ループ。
		//   毎フレーム TryBlade を拒否分岐へ入れて RejectFlashT を保持（= アイコンが光り続ける）。
		const float DemoEl = SSes - GXGearBladeSwingTest;
		if (DemoEl < 1.6f)
		{
			if (DemoEl < 1.0f)
			{
				BladeMeleeCd = BLADE_MeleeCdSec; Energy = EnergyMax;
				TryBlade(TEXT("拒否デモ:CD"));      // → [BLADE] 発動拒否（CD）+ 赤明滅 + 低音（毎フレーム保持）
			}
			else
			{
				BladeMeleeCd = 0.f; Energy = 5.f;
				TryBlade(TEXT("拒否デモ:Energy"));  // → [BLADE] 発動拒否（Energy）+ 橙明滅
			}
			SNext = GXGearBladeSwingTest + 1.7f;   // 主ループ（空振り）はデモ後に開始（SNext ガード）
		}
		else { if (Energy < BLADE_MeleeEnergy) { Energy = EnergyMax; } }
		if (SSes >= GXGearBladeSwingTest && SSes >= SNext && BladeMeleeActiveT <= 0.f && !bRigBladeKey)
		{
			// 扇内の機体数（0 = 空振り）。カーソル無しの実 RHI では扇の中心 = 前方フォールバック。
			const FVector Fw = GetActorForwardVector().GetSafeNormal2D();
			int32 InFan = 0;
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				AXGearPawn* P2 = *It;
				if (P2 == this || P2->IsDying()) { continue; }
				const FVector To = P2->GetActorLocation() - GetActorLocation();
				if (To.Size2D() / M2CM > BLADE_MeleeRM) { continue; }
				const float Dot = FVector::DotProduct(To.GetSafeNormal2D(), Fw);
				const float Ang = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Dot, -1.f, 1.f)));
				if (Ang <= BLADE_MeleeFanDeg * 0.5f) { ++InFan; }
			}
			Energy = EnergyMax;      // Energy 拒否を除外（発動そのものを見る）
			BladeMeleeCd = 0.f;      // CD 拒否を除外
			bRigBladeKey = true;     // 🔴 実入力パス（PollInputV2 の V ブロック）経由でエッジ発火
			++SN;
			UE_LOG(LogTemp, Warning,
			       TEXT("[BLADE] SwingTest #%d: 実入力パス(合成V)で発動要求 → 扇内の機体 %d 体（0=空振り）"),
			       SN, InFan);
		}
		else if (bRigBladeKey && BladeMeleeActiveT > 0.f)
		{
			bRigBladeKey = false;    // エッジを閉じる（1 回だけ発火）
			SNext = SSes + 0.9f;     // 次の空振りまで（0.25s 走査 + 余白）
		}
	}
	// ---- v35 AutoPilot のネット狩り（無人ランの経済計測 = docs/36 §7「経済の連続性」の分子）----
	if (GXGearAutoPilot && !GXGearEconSim && Cast<APlayerController>(GetController()) && !bDying
	    && FlipT <= 0.f && NetCdT <= 0.f && GXGearNetTest <= 0.f)
	{
		AXGearMob* Best = nullptr;
		float BestD = 24.f;   // 射程 28m の内側で捕獲可能な最寄りへ
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (It->MobState == EMobState::Dead || It->MobState == EMobState::Return)
			{
				continue;
			}
			if (It->IsLevitating())
			{
				continue;   // 既に浮上輸送中の PE は狙わない（v39 §1）
			}
			// v39 §1: サイズ判定撤廃 = 全 PE 捕獲可 → AutoPilot もサイズで的を外さない（最寄りを狙う）
			const float D = FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) / M2CM;
			if (D < BestD)
			{
				BestD = D;
				Best = *It;
			}
		}
		if (Best)
		{
			const FVector Aim = (Best->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			TryLaunchNet(TEXT("AutoPilot"), &Aim);
		}
	}
	Super::Tick(DeltaSeconds);
	// v34: ブレード系タイマは Tick で一元減衰（PollInput 置きだと AutoPilot で凍る = v27 の罠）
	ShotFireT = FMath::Max(0.f, ShotFireT - DeltaSeconds);
	ShotMuzzleCd = FMath::Max(0.f, ShotMuzzleCd - DeltaSeconds);
	ShotRegenLockT = FMath::Max(0.f, ShotRegenLockT - DeltaSeconds);
	NetCdT = FMath::Max(0.f, NetCdT - DeltaSeconds);   // v35 電磁ネット CD（docs/36 §2）
	// ══════ 🔴 v182 §1 リグ: 試合中に EVO を着せて respawn をまたぐ ══════
	//   進化の自然発生（debris を拾う）を待つと計測に時間がかかるので、
	//   **着せ替えだけ**を製品経路（ApplyEvoModel）で起こす。
	//   🔴 段・執行・respawn の経路には触らない（測りたいものを作らない）。
	{
		extern float GXGearEvoWearTest;
		static bool bEvoWorn = false;
		if (GXGearEvoWearTest > 0.f && !bEvoWorn && IsPlayerControlled()
		    && GetWorld()->GetTimeSeconds() >= GXGearEvoWearTest)
		{
			bEvoWorn = true;
			extern int32 XGearEvoCandN();
			extern FString XGearEvoCandFile(int32);
			extern bool XGearEvoCandAdopted(int32);
			extern int32 XGearEvoCandStage(int32);
			FString Pick;
			int32 PickStage = 1;
			for (int32 i = 0; i < XGearEvoCandN(); ++i)
			{
				if (XGearEvoCandAdopted(i)) { Pick = XGearEvoCandFile(i); PickStage = XGearEvoCandStage(i); break; }
			}
			if (Pick.IsEmpty())
			{
				UE_LOG(LogTemp, Error, TEXT("[EVO-KEEP] 🔴 採用行が無いので着せられない（測定できない）"));
			}
			else
			{
				EvoStage = FMath::Clamp(PickStage, 1, 3);
				const bool bOk = ApplyEvoModel(Pick, TEXT("v182 リグ"));
				UE_LOG(LogTemp, Warning,
				       TEXT("[EVO-KEEP] 試合中に EVO を着せた: %s（段 %d）→ %s ｜ 画面 %s"),
				       *Pick, EvoStage, bOk ? TEXT("成功") : TEXT("🔴 失敗"), *ShownMeshName());
			}
		}
		// 🔴 着せた 6 秒後に**製品の執行経路**で殺す（respawn をまたがせる）。
		//   ⚠ `--respawn-test` は smoke の列に繋がっておらず 0 行だった（v161 と同型の
		//     「片方の分岐にしか配線されていない」）。ここでは**自分で経路を踏む**。
		//   🔴 合成の respawn を作らず、ExecuteKill（執行 = 唯一の死の経路）を呼ぶ。
		static bool bEvoKilled = false;
		if (GXGearEvoWearTest > 0.f && bEvoWorn && !bEvoKilled && IsPlayerControlled()
		    && GetWorld()->GetTimeSeconds() >= GXGearEvoWearTest + 6.f)
		{
			bEvoKilled = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVO-KEEP] リグ: 執行経路で自機を殺して respawn をまたぐ"
			            "（段 %d / 画面 %s）"), EvoStage, *ShownMeshName());
			ExecuteKill(this, TEXT("リグ:EVO-KEEP"));
		}
	}
	LastRejectT = FMath::Max(0.f, LastRejectT - DeltaSeconds);   // v120 §2 拒否理由の表示
	EvoNoticeT  = FMath::Max(0.f, EvoNoticeT - DeltaSeconds);    // v179 §2b 着せ替えの結果表示
	// ---- v38 §6 近接ブレード: CD 減衰 + 展開中の斬撃（4m 内の機体へ 1 回ずつ KB+チップ）----
	BladeMeleeCd = FMath::Max(0.f, BladeMeleeCd - DeltaSeconds);
	RejectFlashT = FMath::Max(0.f, RejectFlashT - DeltaSeconds);   // v41.1: 拒否明滅の減衰
	CaptureBannerT = FMath::Max(0.f, CaptureBannerT - DeltaSeconds);   // v43 §6b: 捕獲バナー
	// ---- 🔴 v63（docs/60 §1.3）: 4WayGun ----
	ParalyzeT = FMath::Max(0.f, ParalyzeT - DeltaSeconds);
	// 🔴 v82 §3: セントリーガン。**無条件に毎 tick 走らせる**。
	//   初版は `if (GunT > 0.f)` の直後へ置いてしまい、**4WayGun が動いている間しか
	//   走らなかった**（v78 の TickStealth と同型 = 値は作られるが適用されない）。
	TickSentry(DeltaSeconds);
	if (GunT > 0.f)
	{
		using namespace XGearTuning;
		GunT -= DeltaSeconds;
		GunFireT -= DeltaSeconds;
		if (GunFireT <= 0.f)
		{
			GunFireT = V63::GUN_IntervalSec;
			// 🔴 [Q]2 初期 = **機体基準**（機体の向きに追従して回る）。ワールド基準ではない。
			const FRotator R = GetActorRotation();
			for (int32 i = 0; i < 4; ++i)
			{
				const FVector Dir = FRotator(0.f, R.Yaw + 90.f * i, 0.f).Vector();
				FireKillstreakBolt(Dir);
				++GunShots;
			}
		}
		if (GunT <= 0.f)
		{
			UE_LOG(LogTemp, Warning, TEXT("[KS] 4WayGun 終了 %s（発射 %d 発）"), *GetName(), GunShots);
		}
	}
	PreyAlarmT = FMath::Max(0.f, PreyAlarmT - DeltaSeconds);           // v46 §3b-3: 獲物警報
	DashHoverT = FMath::Max(0.f, DashHoverT - DeltaSeconds);           // v47 §4-2: 空中ホバー窓
	RejectSoundCd = FMath::Max(0.f, RejectSoundCd - DeltaSeconds); // v41.1: 拒否音の間引き
	MarkImmuneSec = FMath::Max(0.f, MarkImmuneSec - DeltaSeconds); // v57 §2: なすりつけ免疫
	BladeLungeT = FMath::Max(0.f, BladeLungeT - DeltaSeconds);     // v42 §1②: 薙ぎの傾き動作の減衰
	// 🔴 v40 §3: リスポーン待機中（bDying）+ 開始窓（<8s）に**次の機体を選ぶ**（数字キー 1〜N）。
	//   死んでいる 15s を作戦会議に（docs/27 §15）。無選択なら PendingProfileIdx は前回のまま = 前回機体。
	if (Cast<APlayerController>(GetController())
	    && (bDying || GetWorld()->GetTimeSeconds() < 8.f
	        || AXGearShell::GearSelectOpen(GetWorld())))   // v56 §5: シェルの選択窓（不具合61）
	{
		if (APlayerController* SPC = Cast<APlayerController>(GetController()))
		{
			// 🔴 v115 §3: **7 本しか無かった**ので 8・9 機目はキーボードで選べなかった
			//   （v111 は「8 機目はクリックで選ぶ」としたが、機体が増えるたびに
			//   キーで届かない機体が積み上がる）。**1〜9 まで用意し、上限は registry で切る**。
			static const FKey NumKeys[9] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four,
				EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine};
			// v56 §5 診断: この経路が**実際に回っているか**を 1 秒ごとに 1 行だけ出す。
			//   「ゲートは開いた」と「毎フレーム polling している」は別のことなので分けて測る。
			{
				static float SDiagT = -100.f;
				const float NowS = GetWorld()->GetTimeSeconds();
				if (NowS - SDiagT >= 1.0f)
				{
					SDiagT = NowS;
					UE_LOG(LogTemp, Warning,
					       TEXT("[PROFILE] 選択 polling 中（pending=%d / 凍結=%d / "
					            "1..7 の押下 = %d%d%d%d%d%d%d）"),
					       PendingProfileIdx, bSessionFrozen ? 1 : 0,
					       SPC->IsInputKeyDown(NumKeys[0]) ? 1 : 0,
					       SPC->IsInputKeyDown(NumKeys[1]) ? 1 : 0,
					       SPC->IsInputKeyDown(NumKeys[2]) ? 1 : 0,
					       SPC->IsInputKeyDown(NumKeys[3]) ? 1 : 0,
					       SPC->IsInputKeyDown(NumKeys[4]) ? 1 : 0,
					       SPC->IsInputKeyDown(NumKeys[5]) ? 1 : 0,
					       SPC->IsInputKeyDown(NumKeys[6]) ? 1 : 0);
				}
			}
			// 🔴 v111 §1: キー 1〜7 の範囲も registry の数に合わせる
			//   （数字キーは 7 個しかないので、8 機目以降はクリックで選ぶ）。
			// 🔴 v115 §3: 決め打ちをやめ、**用意したキー数**と registry の小さい方で切る。
			const int32 N = FMath::Min((int32)UE_ARRAY_COUNT(NumKeys), XGearProfiles::Num());
			for (int32 i = 0; i < N; ++i)
			{
				const bool bDown = SPC->IsInputKeyDown(NumKeys[i]);
				if (bDown && !bSelectPrevKeys[i])
				{
					PendingProfileIdx = i;
					bGearChosen = true;   // v97 / C-1: 「選んだ」= 明示の状態（初期値と区別する）
					const XGearProfiles::FProfile& P = XGearProfiles::Get(i);
					UE_LOG(LogTemp, Warning,
					       TEXT("[PROFILE] 次の機体を選択 → %s（速度%d/ネット%d/射撃%d）%s"),
					       *P.Name, P.Speed, P.Net, P.Shot,
					       bDying ? TEXT("〔リスポーン待機〕") : TEXT("〔開始選択〕"));
					// 開始窓で生存中の選択は即時反映（リスポーン待機中は FinishRespawn で反映）
					if (!bDying)
					{
						ApplyProfile(i, TEXT("開始選択（即時）"));
					}
				}
				bSelectPrevKeys[i] = bDown;
			}
		}
	}
	if (BladeMeleeActiveT > 0.f)
	{
		BladeMeleeActiveT -= DeltaSeconds;
		const float Frac = FMath::Clamp(1.f - BladeMeleeActiveT / BLADE_MeleeDurSec, 0.f, 1.f);
		const float Half = BLADE_MeleeFanDeg * 0.5f;
		// 🔴 v41 §1b: 刃線の現在角 = 扇の一端(-Half) → 他端(+Half) を frac で走査（カーソル方向 = 0°）
		const float SweepDeg = FMath::Lerp(-Half, Half, Frac);
		const FVector SweepDir = BladeAimDir.RotateAngleAxis(SweepDeg, FVector::UpVector);
		const FVector LocalSweep = GetActorTransform().InverseTransformVectorNoScale(SweepDir);
		if (BladeMarker)
		{
			BladeMarker->AddLocalRotation(FRotator(0.f, 2000.f * DeltaSeconds, 0.f));
		}
		// 刃の実体（BLADE_01）or フォールバック刃線（Cube）を扇の現在角へ向けて配置（胸高で明瞭）
		const float BladeH = 1.5f * M2CM;   // v45 §4c: 0.9→1.5m（チェイスカムの画角内に刃を上げる）
		if (BladeSlash)
		{
			// 🔴 v45 §4c: 刃の長軸を **接線方向**（radial + 90°）へ。v42 の radial 構えは中央走査時に
			//   チェイスカムへエッジオン = 白い細柱にしか見えなかった（v45 実写診断 = 埋没の第二因）。
			//   接線 = 刀を横に構えて薙ぐ絵。カメラに刃の面が向き、クリスタルの形が読める。
			FRotator BladeRot = LocalSweep.Rotation();
			BladeRot.Yaw += 90.f;
			BladeSlash->SetRelativeRotation(BladeRot);
			if (bBladeMeshIsGlb)
			{
				// 🔴 v42 §1①: 実体のクリスタル刃（~BLADE_MeleeMeshM）。中心→外周へ薙ぐ位置に置く
				BladeSlash->SetRelativeScale3D(FVector(BladeMeshScale));
				BladeSlash->SetRelativeLocation(LocalSweep * (BLADE_MeleeRM * 0.60f * M2CM)
				                                + FVector(0.f, 0.f, BladeH));   // v45 §4c: 0.45→0.60R（前へ = 画角へ）
			}
			else
			{
				const float LenCm = BLADE_MeleeRM * M2CM;
				BladeSlash->SetRelativeScale3D(FVector(LenCm / 100.f, 0.5f, 0.8f));   // X=長さ / Y=幅 / Z=高
				BladeSlash->SetRelativeLocation(LocalSweep * (LenCm * 0.5f) + FVector(0.f, 0.f, BladeH));
			}
		}
		// 弧トレイル: 走査した**扇のウェッジを塗る**（外周だけでなく半径方向にも点を置く）= 静止画でも
		//   「前方を薙いだ面」が塊で読める（診断 c/d 是正 = 薄い・一瞬・埋没を避ける）。自機色で明るく。
		if (BladeArc)
		{
			for (float RR = 0.30f; RR <= 1.001f; RR += 0.234f)   // 半径 ~1.5/2.7/3.9/5.0m の 4 点
			{
				const FVector P = LocalSweep * (BLADE_MeleeRM * RR * M2CM) + FVector(0.f, 0.f, BladeH);
				BladeArc->AddInstance(FTransform(FRotator::ZeroRotator, P, FVector(0.38f, 0.38f, 0.5f)));   // v45 §4c: トレイル縮小（刃が主役）
			}
		}
		// 🔴 扇の判定（見た目=判定）: 半径 RM 内 かつ カーソル方向から ±Half 内の機体（1 発動 1 回ずつ）
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			AXGearPawn* P2 = *It;
			if (P2 == this || P2->IsDying()) { continue; }
			if (BladeMeleeHitSet.Contains(P2->GetUniqueID())) { continue; }
			const FVector To = P2->GetActorLocation() - GetActorLocation();
			const float D = To.Size2D() / M2CM;
			if (D > BLADE_MeleeRM) { continue; }                       // 扇の外（距離）
			const FVector ToN = To.GetSafeNormal2D();
			const float Dot = FVector::DotProduct(ToN, BladeAimDir);
			const float AngDeg = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Dot, -1.f, 1.f)));
			if (AngDeg > Half) { continue; }                          // 扇の外（角度）= 無傷
			BladeMeleeHitSet.Add(P2->GetUniqueID());
			const float HpBefore = P2->HP;
			const float RpmBefore = P2->RPMn;
			P2->ApplyPushback(ToN, BLADE_MeleeKbMps);   // v42 §1c: KB 20m/s = 戦線から弾き出す
			P2->RPMn = FMath::Max(0.f, P2->RPMn - BLADE_MeleeRpmChip);
			// 🔴 v42 §1c: SLOW（0.70・2.0s）をデバフ族（最強1本 = min）で付与（docs/31 §2.1）。HP は不削。
			P2->ApplyTurfSlow(BLADE_MeleeSlowMul, BLADE_MeleeSlowSec, TEXT("BLADE"));
			{
				FVector HitDir = ToN;   // v53 §4a: 打点の法線方向へ飛散（Impact）
				AXGearShardBurst::SpawnBurst(GetWorld(), P2->GetActorLocation(), GetTintColor(),
				                             0.45f, &HitDir, 30.f, 1.f, EXGearSparkKind::Impact);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[BLADE] 薙ぎ払い命中 → %s（%.1fm・%.0f° / KB %.0fm/s / SLOW ×%.2f/%.1fs / "
			            "HP %.0f→%.0f 不変 / RPMn %.3f→%.3f / by %s）"),
			       *P2->GetName(), D, AngDeg, BLADE_MeleeKbMps, BLADE_MeleeSlowMul, BLADE_MeleeSlowSec,
			       HpBefore, P2->HP, RpmBefore, P2->RPMn, *GetName());
		}
		if (BladeMeleeActiveT <= 0.f)
		{
			if (BladeMarker) { BladeMarker->SetRelativeScale3D(FVector(0.12f, 0.06f, 0.4f)); }
			if (BladeSlash) { BladeSlash->SetHiddenInGame(true); }
			if (BladeArc) { BladeArc->ClearInstances(); }
		}
	}
	// v37 不具合41c: 命中フラッシュの復帰（既存 PointLight の一瞬増光 = ロック強調と同文法）
	if (HitFlashT > 0.f)
	{
		HitFlashT -= DeltaSeconds;
		if (HitFlashT <= 0.f && HitFlashOrig >= 0.f)
		{
			if (UPointLightComponent* PL = FindComponentByClass<UPointLightComponent>())
			{
				PL->SetIntensity(HitFlashOrig);
			}
			HitFlashOrig = -1.f;
		}
	}
	// 🔴 v48 §4 MASH: 硬直の減衰 + 押出（射線方向へ 15m/1.2s = 12.5m/s。場所が殺す文法へ運ぶ）
	if (MashStunT > 0.f)
	{
		MashStunT = FMath::Max(0.f, MashStunT - DeltaSeconds);
	}
	if (MashPushT > 0.f)
	{
		MashPushT = FMath::Max(0.f, MashPushT - DeltaSeconds);
		if (Movement)
		{
			const FVector PushV = MashPushDir * (V48::MashPushM / V48::MashPushSec) * M2CM;
			Movement->Velocity = FVector(PushV.X, PushV.Y, Movement->Velocity.Z);
		}
	}
	// v35 転倒 FLIP（docs/35 §2）: 減衰 + 機体が裏返る（Body ロール）+ 自動起床
	if (FlipT > 0.f)
	{
		FlipT = FMath::Max(0.f, FlipT - DeltaSeconds);
		if (Body)
		{
			const float Prog = 1.f - FlipT / SMTX_FlipSec;
			const float Roll = (Prog < 0.15f) ? 180.f * (Prog / 0.15f)
				: (FlipT < 0.4f ? 180.f * (FlipT / 0.4f) : 180.f);
			FRotator R = Body->GetRelativeRotation();
			R.Roll = Roll;
			Body->SetRelativeRotation(R);
		}
		if (FlipT <= 0.f)
		{
			if (Body)
			{
				FRotator R = Body->GetRelativeRotation();
				R.Roll = 0.f;
				Body->SetRelativeRotation(R);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[SMTX] FLIP 起床 %s（実測 %.2fs / 設計 %.1fs）"),
			       *GetName(), GetWorld()->GetTimeSeconds() - FlipStartAt, SMTX_FlipSec);
		}
	}
	TickParasite(DeltaSeconds);   // v13 E-1: 寄生の時限・演出・消滅
	TickStealth(DeltaSeconds);    // v14 A-1: 消灯走行の時限・発光停止・解除フレア
	TickPendingGearMesh(DeltaSeconds);   // 不具合27: 準備できたメッシュへ入れ替える + 起動時 [GEAR]
	// v14 無人検証リグ: 実秒指定で消灯を強制発動（AutoPilot はキー入力を持たないため）
	if (GXGearStealthTest > 0.f && !bStealthTestDone && IsPlayerControlled()
	    && GetWorld()->GetTimeSeconds() >= GXGearStealthTest)
	{
		bStealthTestDone = true;
		TryStealth(TEXT("リグ"));
	}
	// v32 §6 連携リグ: 消灯 → フレア（「自分は消え、偽者が走る」= 最強の欺瞞の無人実証）。
	// 前方 35m に追尾機を置く — フレアは前方へ飛ぶ = 追尾機にとって**本物より近い偽者**になる
	// （幾何で決定論。後方に置くと偽者の方が遠く、騙しが構造的に起きない）
	if (GXGearFlareTest > 0.f && IsPlayerControlled()
	    && GetWorld()->GetTimeSeconds() >= GXGearFlareTest)
	{
		GXGearFlareTest = 0.f;   // 一度きり
		const FVector FwRig = GetActorForwardVector().GetSafeNormal2D();
		FActorSpawnParameters RigSP;
		RigSP.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		if (AXGearPawn* H = GetWorld()->SpawnActor<AXGearPawn>(
				AXGearPawn::StaticClass(),
				GetActorLocation() + FwRig * 35.f * M2CM + FVector(0.f, 0.f, 150.f),
				FRotator::ZeroRotator, RigSP))
		{
			H->ApplyGearScale(V9GearScale);
			UXGearBotBrain* Brain = NewObject<UXGearBotBrain>(H, TEXT("FlareRigBrain"));
			Brain->bChasePlayer = true;
			Brain->RegisterComponent();
			Brain->InitBot(99, 777, FVector::ZeroVector, 100.f);
			UE_LOG(LogTemp, Warning, TEXT("[FLARE] リグ: 追尾機 %s を前方 35m に配置（本物 = 自機を追う）"),
			       *H->GetName());
		}
		TryStealth(TEXT("フレア連携リグ"));
		TryFlare(TEXT("フレア連携リグ（消灯直後）"));
		// turf 騙しの決定論証明: **所有者なし**の敵性フレアを自機の脇に置く（自分の偽者は
		// 免疫スキップされるため、xgear.TurfTest の自球に撃たせるには他者の光が要る）
		FActorSpawnParameters DecoySP;
		DecoySP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AXGearFlare* Hostile = GetWorld()->SpawnActor<AXGearFlare>(
				AXGearFlare::StaticClass(),
				GetActorLocation() + GetActorForwardVector().GetSafeNormal2D() * 8.f * M2CM
					+ FVector(0.f, 0.f, 30.f),   // 前方 8m = TurfTest の球の近傍（的 10m より近く = 優先される）
				FRotator::ZeroRotator, DecoySP))
		{
			Hostile->Init(nullptr, FVector(0.f, 1.f, 0.f), FLinearColor(2.0f, 0.28f, 0.22f));
			UE_LOG(LogTemp, Warning,
			       TEXT("[FLARE] リグ: 所有者なしの敵性フレア %s を配置（turf の空砲を誘発）"),
			       *Hostile->GetName());
		}
	}

	// クライアントの受信側（他者の機体）: 補間と見た目だけ。判定は一切走らせない（§0 サーバ権威）
	if (GetLocalRole() == ROLE_SimulatedProxy)
	{
		TickSimulatedProxy(DeltaSeconds);
		return;
	}

	// B-3 v2: 執行確認時間（カメラは自機の破壊を見る。入力・判定・バイタルは停止）
	// 並行整備 1-1: 各演出要素に段階ログ（「時間だけ入って絵が出ない」の再発防止 = 発火の機械証明）
	if (bDying)
	{
		DyingTimer -= DeltaSeconds;
		SmoothedFrameMs = FMath::Lerp(SmoothedFrameMs, DeltaSeconds * 1000.f, 0.05f);
		const float T = 1.f - DyingTimer / ExecutionConfirmSec;
		// 要素③ 自機減速→沈み込み → 消滅
		UpdateVisualSpin(DeltaSeconds, SpinDir, FMath::Max(0.f, 1.f - T * 2.f));
		SetBodyBaseZ(-SweepRadiusM() * M2CM + 0.35f * M2CM * 0.5f - ExecSinkM * M2CM * T);
		if (T > 0.4f && !bExecHidden)
		{
			bExecHidden = true;
			Body->SetHiddenInGame(true);
			BladeMarker->SetHiddenInGame(true);
			UE_LOG(LogTemp, Warning, TEXT("[B3] 要素③発火: 自機消滅（減速→沈下→非表示） t=%.2f/%.1fs"),
			       T * ExecutionConfirmSec, ExecutionConfirmSec);
		}
		// 要素④ 赤フェード（毎 Tick 手動維持。ダメージ用 StartCameraFade は bDying 中は封止済み）
		if (APlayerController* PC = Cast<APlayerController>(GetController()); PC && PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->SetManualCameraFade(0.25f + 0.35f * T, FLinearColor::Red, false);
			bFadeActive = true;
			// カメラ注視の保証ログ（0.5s ごと・位置と注視対象の距離）
			ExecCamLogTimer -= DeltaSeconds;
			if (ExecCamLogTimer <= 0.f)
			{
				ExecCamLogTimer = 0.5f;
				const FVector CamLoc = PC->PlayerCameraManager->GetCameraLocation();
				UE_LOG(LogTemp, Log, TEXT("[B3] cam=(%.0f,%.0f,%.0f) → 自機=(%.0f,%.0f,%.0f) 距離=%.1fm（注視保証）"),
				       CamLoc.X, CamLoc.Y, CamLoc.Z,
				       GetActorLocation().X, GetActorLocation().Y, GetActorLocation().Z,
				       FVector::Dist(CamLoc, GetActorLocation()) / M2CM);
			}
		}
		if (DyingTimer <= 0.f)
		{
			FinishRespawn();
		}
		return;
	}

	SpinFlipTimer = FMath::Max(0.f, SpinFlipTimer - DeltaSeconds);
	LastClashFlash = FMath::Max(0.f, LastClashFlash - DeltaSeconds);
	DebugHoldTimer = FMath::Max(0.f, DebugHoldTimer - DeltaSeconds);
	BoostRigT = FMath::Max(0.f, BoostRigT - DeltaSeconds);
	// 🔴 v199 §2: 起動 census（毎ランで必ず出る = ゲート表が読む。xgear.ProfileTest を要求しない）
	//   v171 の [EVOFLAT] は xgear.ProfileTest > 0 のときだけ出ていた = 表に無く・ランにも無い（在るのに呼ばれないゲート 2 例目）。
	{
		static bool bEvoFlat4Boot = false;
		if (!bEvoFlat4Boot && IsPlayerControlled() && GetWorld() && GetWorld()->GetTimeSeconds() > 3.f)
		{
			bEvoFlat4Boot = true;
			LogEvoFlat4(TEXT("起動 census"));
			LogEvoBoost();
		}
	}
	// 🔴 v195 追記 §2: 開始の操作ロックが解けた瞬間を 1 行で出す（ゲート表の起動行が読む）。
	//   自機だけ出す（bot 8 機ぶんは [START-HOLD] 開始 の件数で足りる）。
	if (bStartHoldArmed && DebugHoldTimer <= 0.f)
	{
		bStartHoldArmed = false;
		if (Cast<APlayerController>(GetController()))
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[START-HOLD] 解除 t=%.1fs（設定 %.1fs / 実経過 %.1fs / 位置 (%.0f,%.0f)）= ここから操作を受ける"),
			       StartHoldSetSec, StartHoldSetSec,
			       (GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f) - StartHoldBeginReal,
			       GetActorLocation().X, GetActorLocation().Y);
		}
	}
	SmoothedFrameMs = FMath::Lerp(SmoothedFrameMs, DeltaSeconds * 1000.f, 0.05f);
	ApplyLookOverrides();   // 不具合14: 明度ノブ（プレイヤーのみ・内部でガード）
	SetupVisualV8();        // v8: アンダーグロー/軌跡（初回のみ・VisualV8 ゲート内）

	// v9.1 不具合18: スポーン直後セーフティ — 地形下への潜り込みを検知したら上面へ復帰
	if (SpawnSafetyT > 0.f)
	{
		SpawnSafetyT -= DeltaSeconds;
		FHitResult SHit;
		FCollisionQueryParams SP(SCENE_QUERY_STAT(XGearSpawnSafety), false, this);
		const FVector SFrom(GetActorLocation().X, GetActorLocation().Y, SpawnGroundTraceM * M2CM);
		// 🔴 v48.2（不具合54.1 第二防壁）: 「地面」は **XG_DECK タグの実デッキのみ**（SnapToGroundTop と
		//   同じ規約）。天空の蓋・浮遊構造物を天井で拾うと「地形下」を永久誤検知する（62,976 行の実測）
		bool bUnderDeck = false;
		for (int32 SIt = 0; SIt < 6; ++SIt)
		{
			if (!GetWorld()->LineTraceSingleByChannel(SHit, SFrom,
				SFrom - FVector(0, 0, 2.f * SpawnGroundTraceM * M2CM), ECC_Visibility, SP))
			{
				break;
			}
			AActor* SActor = SHit.GetActor();
			if (SActor && SActor->ActorHasTag(FName(TEXT("XG_DECK"))))
			{
				bUnderDeck = GetActorLocation().Z < SHit.ImpactPoint.Z - 100.f;
				break;
			}
			if (!SActor) { break; }
			SP.AddIgnoredActor(SActor);   // 蓋・浮遊物 → 無視して下の実デッキを探す
		}
		if (bUnderDeck)
		{
			UE_LOG(LogTemp, Warning, TEXT("[SPAWN] セーフティ発動: 地形下を検知 → 上面へ復帰（%s）"),
			       *GetName());
			SnapToGroundTop(TEXT("safety"));
		}
	}
	// v7.0: アクションタイマー（legacy の徘徊機体も Burst を使うため共通部で減算）
	DashCDT = FMath::Max(0.f, DashCDT - DeltaSeconds);
	BurstCDT = FMath::Max(0.f, BurstCDT - DeltaSeconds);
	BurstT = FMath::Max(0.f, BurstT - DeltaSeconds);
	FlipRpmT = FMath::Max(0.f, FlipRpmT - DeltaSeconds);
	// ══════ 🔴 v197 §1b census: [STALL] 走ろうとして動けない（全機体）══════
	//   Ric（v196 実走・F-1）: 「凹凸で引っかかる」。速度が落ちた地点を**地図に**するための計器。
	//   🔴 意図の停止は数えない: スロットル無し / ブレーキ / FLIP / 硬直 / 鎖 / 死 / 無敵 / 凍結 / ストア / 湧き直後 3s。
	//   数えるのは「スロットル > 0.3 なのに 1 m/s 未満が 1.0s 続いた」だけ（= 引っかかり）。
	//   正体は前方 4m の 3 段トレース（v49 §1 [STEP] と同じ 0.3 / 0.9 / 1.5m）で名指し、足元の勾配も併記。
	{
		const double NowT = GetWorld()->GetTimeSeconds();
		const bool bEligible = !bDying && !IsImmune() && !bSessionFrozen && ChainBindT <= 0.f
			&& FlipT <= 0.f && MashStunT <= 0.f && !bStoreOpen && (NowT - SpawnedAtT) > 3.0;
		const float SpStall = GetVelocity().Size2D() / M2CM;
		const bool bIntent = !bHndBrake
			&& (FMath::Abs(HndThrottle) > 0.3f || !BotMoveInput.IsNearlyZero() || !MoveInputWorld.IsNearlyZero());
		if (bEligible && bIntent && SpStall < 1.0f)
		{
			StallT += DeltaSeconds;
			if (!bStallOpen && StallT >= 1.0f)
			{
				bStallOpen = true;
				StallOpenT = float(NowT);
				++StallN;
				const FVector Fwd = GetActorForwardVector().GetSafeNormal2D();
				FString Culprit = TEXT("(前方 4m に接触なし)");
				bool bContact = false;
				float ContactNz = 1.f;
				for (int32 Hi = 0; Hi < 3 && !bContact; ++Hi)
				{
					const float Hz = 30.f + Hi * 60.f;
					FHitResult SH;
					FCollisionQueryParams SQ(SCENE_QUERY_STAT(XGearStall), false, this);
					const FVector From = GetActorLocation() + FVector(0, 0, Hz - 100.f);
					if (GetWorld()->LineTraceSingleByChannel(SH, From, From + Fwd * 4.f * M2CM, ECC_Visibility, SQ)
					    && SH.GetActor())
					{
						bContact = true;
						ContactNz = SH.ImpactNormal.Z;
						Culprit = FString::Printf(TEXT("%s(%s) 高さ%.1fm 距離%.1fm 面法線z=%.2f"),
						                          *SH.GetActor()->GetClass()->GetName(),
						                          *SH.GetActor()->GetActorNameOrLabel(),
						                          Hz / 100.f, SH.Distance / M2CM, SH.ImpactNormal.Z);
					}
				}
				if (bContact) { ++StallNContact; }
				float SlopeDeg = -1.f;
				{
					FHitResult GH;
					FCollisionQueryParams GQ(SCENE_QUERY_STAT(XGearStallGround), false, this);
					if (GetWorld()->LineTraceSingleByChannel(GH, GetActorLocation(),
							GetActorLocation() - FVector(0, 0, 6.f * M2CM), ECC_Visibility, GQ))
					{
						SlopeDeg = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(GH.ImpactNormal.Z, -1.f, 1.f)));
					}
				}
				// 分類: 地形の坂・段差（足元の勾配 ≥ 10° = 直す対象）/ 壁（足元は平らで前方に垂直面 = 残すもの）/ 不明
				const TCHAR* Kind = TEXT("不明");
				if (SlopeDeg >= 10.f) { ++StallNTerrain; Kind = TEXT("地形の坂・段差"); }
				else if (bContact && FMath::Abs(ContactNz) < 0.3f) { ++StallNWall; Kind = TEXT("壁（垂直面）"); }
				UE_LOG(LogTemp, Warning,
				       TEXT("[STALL] #%d %s at(%.1f,%.1f) z=%.0fcm 速度 %.2f m/s スロットル %.2f 連続 %.1fs"
				            " ｜ 正体=%s ｜ 足元勾配 %.1f° ｜ 分類=**%s** ｜ %s"),
				       StallN, *GetName(), GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM,
				       GetActorLocation().Z, SpStall, HndThrottle, StallT, *Culprit, SlopeDeg, Kind,
				       IsPlayerControlled() ? TEXT("自機") : TEXT("bot"));
			}
		}
		else
		{
			if (bStallOpen && (SpStall >= 1.5f || !bEligible || !bIntent))
			{
				bStallOpen = false;
				UE_LOG(LogTemp, Log, TEXT("[STALL] #%d %s 解消（%.1fs）"), StallN, *GetName(), NowT - StallOpenT);
			}
			if (SpStall >= 1.5f || !bIntent) { StallT = 0.f; }
			if (bEligible && !bIntent && SpStall < 1.0f) { StallIdleT += DeltaSeconds; }
		}
	}
	TickEvoGauge(DeltaSeconds);   // 🔴 v197 §2: 生存の入口（試合中・生きている間だけ溜まる）
	if (bHndGrinding)
	{
		GXGearHndGrindSec += DeltaSeconds;   // [HND] サマリ（研ぎ滞在秒の合算）
	}

	// v7.0: ヒットストップの実時間復元（docs/18 §6）
	if (GXGearHitStopUntilReal > 0.0 && GetWorld()->GetRealTimeSeconds() >= GXGearHitStopUntilReal)
	{
		GXGearHitStopUntilReal = 0.0;
		GetWorld()->GetWorldSettings()->SetTimeDilation(1.0f);
	}

	// v7.0: HandlingV2 の遅延自動解決（未憑依対策）
	if (!bHndResolved)
	{
		APlayerController* PCr = Cast<APlayerController>(GetController());
		if (PCr || GetWorld()->GetTimeSeconds() > 2.f)
		{
			bHndResolved = true;
			if (!bHandlingV2 && PCr)
			{
				// ══════ 🔴 v197 §1（Ric 不合格 = 縦切り V1 / v0 で「真上固定」のカメラ）══════
				//   census（[PRAC-CAM] v197）: (b) が真因 = この自動判定が F1/Handling/F2 だけ ON で、
				//   旧マップでは HandlingV2 が立たず UpdateCameraV2（チェイスカメラ）が一度も走らない
				//   → SpringArm は構築時の **-65° / 9m / 制御回転追従** のまま（= 真上に見える）。
				//   (a) カメラアクタ 0 体・視点 = 自機 / (c) Pawn は同じ AXGearPawn（同じ行で実測）。
				//   直し方は「旧マップに例外を書く」ではなく「ステージ選択で開いた世界は全部同じ経路」
				//   （§5.28 = VisualV8 と同じ規則 / v196 edit6）。xgear.PracStageSameCam 0 = v196 の挙動（陰性対照）。
				extern bool XGearPracStageOpened();
				extern int32 GXGearPracStageSameCam;
				const bool bF1Map = GetWorld()->GetMapName().Contains(TEXT("XGear_F1"))
					|| GetWorld()->GetMapName().Contains(TEXT("XGear_Handling"))
					|| GetWorld()->GetMapName().Contains(TEXT("XGear_F2"))
					|| (GXGearPracStageSameCam != 0 && XGearPracStageOpened());
				bHandlingV2 = (GXGearHandlingV2 == 1) || (GXGearHandlingV2 < 0 && bF1Map);
			}
			if (bHandlingV2)
			{
				UE_LOG(LogTemp, Warning, TEXT("[HND] HandlingV2 ACTIVE class=%d evo=%d vmax=%.1f w0=%.0f deg/s map=%s"),
				       HndClassIdx, EvoStage, VMaxEff(), Omega0Eff(), *GetWorld()->GetMapName());
			}
		}
	}

	PollInput(DeltaSeconds);
	// 🔴 v106: 這い寄る鎖の拘束 = **移動のみ不可・射撃は可**。
	//   入力を摘んだ**直後**に移動量だけ 0 にする（射撃は PollInput 内で処理済みなので残る）。
	//   bSessionFrozen の早期 return 方式を使わないのは、あれが**射撃も止める**ため。
	if (ChainBindT > 0.f)
	{
		ChainBindT -= DeltaSeconds;
		HndThrottle = 0.f;
		HndSteer = 0.f;
		bHndDrifting = false;
		MoveInputWorld = FVector::ZeroVector;
		BotMoveInput = FVector::ZeroVector;
		if (ChainBindT <= 0.f)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[CHAIN] %s の拘束が**時間で解けた**（射撃は終始可能だった）"), *GetName());
		}
	}
	UpdateSpinAndEnergy(DeltaSeconds);
	if (bVSMode)
	{
		UpdateVitals(DeltaSeconds);      // 柱③: VULNERABLE FSM + 回復（§2b.1/§2b.4）
		UpdatePresentation(DeltaSeconds); // B 系: 不快の伝達（プレイヤーのみ内部でガード）
	}
	if (bHandlingV2)
	{
		// 車両相対: 機首はヨーレート積分（Movement v2 が回す）。反動回頭のみここで消費
		if (BurstYawT > 0.f)
		{
			BurstYawT -= DeltaSeconds;
			AddActorWorldRotation(FRotator(0.f,
				-SpinDir * HND_BurstYaw * (DeltaSeconds / HND_BurstYawDur), 0.f));
		}
		UpdateCameraV2(DeltaSeconds);
	}
	else
	{
		UpdateFacing(DeltaSeconds);
	}
	if (IsPlayerControlled())
	{
		// 🔴 v200 §3 計器（毎秒 1 行）: 画面の上で**実際に**どう写っているか。チェイスカメラが走らない経路でも出す（chase=0 と読める）
		CamLogT -= DeltaSeconds;
		if (CamLogT <= 0.f)
		{
			CamLogT = 1.f;
			// 🔴 v201 §0: 実速 = この 1 秒で実際に動いた距離（GetVelocity は壁に押し付けられても 5.5 のまま = 「走っている」と読み違える）
			const double NowT = GetWorld()->GetTimeSeconds();
			const FVector NowP = GetActorLocation();
			CamRealSpMps = (CamLogPrevT >= 0.0 && NowT > CamLogPrevT + 1e-3)
				? float(FVector::Dist2D(NowP, CamLogPrevPos) / M2CM / (NowT - CamLogPrevT)) : -1.f;
			CamLogPrevT = NowT;
			CamLogPrevPos = NowP;
			LogCamFrame();
		}
		// ══════ 🔴 v201 §0 追記のリグ: xgear.AimPitchTest ══════
		//   カーソルの高さを 中央 → 30%（始まりの線）→ 17.5% → 5%（上限）→ 中央 と注入する（GetAimScreenPos の源 1）。
		//   製品の経路（PollInputV2 → GetAimScreenPos → 追従 → カメラ）をそのまま通す。位相の終わりに実測を 1 行。
		//   🔴 マウスそのもの（源 2）は無人ランでは通らない = 人の手で確かめる（RUNBOOK A19）。
		if (GXGearAimPitchTest > 0.f)
		{
			static const float AYs[5] = { 0.50f, 0.30f, 0.175f, 0.05f, 0.50f };
			static const float ADur[5] = { 2.0f, 2.0f, 2.5f, 3.0f, 3.0f };
			const double NowA = GetWorld()->GetTimeSeconds();
			APlayerController* APC = Cast<APlayerController>(GetController());
			int32 AVX = 0, AVY = 0;
			if (APC) { APC->GetViewportSize(AVX, AVY); }
			if (AimTestPhase < 0 && !bAimTestDone && NowA >= double(GXGearAimPitchTest) && AVY > 0)
			{
				AimTestPhase = 0;
				AimTestT0 = NowA;
				UE_LOG(LogTemp, Warning,
				       TEXT("[AIM-PITCH] リグ開始 t=%.1f map=%s: 上限 +%.0f度 / カーソル %.2f→%.2f / 速さ 上 %.1f・戻り %.1f / AutoPilot なら追従しない（人間の経路だけ）"),
				       NowA, *GetWorld()->GetMapName(), GXGearAimPitchMaxDeg, GXGearAimPitchStartY, GXGearAimPitchFullY,
				       GXGearAimPitchInRate, GXGearAimPitchBackRate);
			}
			if (AimTestPhase >= 0 && AimTestPhase < 5 && AVY > 0)
			{
				TestCursorPx = FVector2D(0.5f * AVX, AYs[AimTestPhase] * AVY);
				if (NowA - AimTestT0 >= double(ADur[AimTestPhase]))
				{
					float TopEl = -999.f, D25 = -1.f;
					CamSkyReach(TopEl, D25);
					FVector CL2 = FVector::ZeroVector;
					FRotator CR2 = FRotator::ZeroRotator;
					if (APC) { APC->GetPlayerViewPoint(CL2, CR2); }
					UE_LOG(LogTemp, Warning,
					       TEXT("[AIM-PITCH] 位相 %d t=%.1f カーソル y=%.1f%% 源=%d ｜ 追従 +%.1f度（目標 +%.1f）｜ 視線 %.1f度 FOV %.1f"
					            " ｜ 画面上端の仰角 %.1f度 ｜ 25m の点が画面に入る距離 %.1fm（射影の走査 / -1 = 150m まで入らない）｜ カメラ高 %.2fm 速 %.2f"),
					       AimTestPhase, NowA, AYs[AimTestPhase] * 100.f, AimDbgSrc, CamDbgAimEff, AimPitchTgt, CR2.Pitch,
					       APC && APC->PlayerCameraManager ? APC->PlayerCameraManager->GetFOVAngle() : CamFov,
					       TopEl, D25,
					       float(CL2.Z - (GetActorLocation().Z - (Capsule ? Capsule->GetScaledCapsuleHalfHeight() : 0.f) - HoverHeightM * M2CM)) / M2CM,
					       GetVelocity().Size2D() / M2CM);
					++AimTestPhase;
					AimTestT0 = NowA;
					if (AimTestPhase >= 5)
					{
						TestCursorPx = FVector2D(-1.f, -1.f);
						bAimTestDone = true;
						AimTestPhase = -1;
						UE_LOG(LogTemp, Warning, TEXT("[AIM-PITCH] リグ終了（カーソルの注入を解除）"));
					}
				}
			}
		}
		if (GXGearCamBodyBlinkSec > 0.f && Body)
		{
			const double BT = GetWorld()->GetTimeSeconds();
			const bool bHide = FMath::Fmod(BT, 2.0 * double(GXGearCamBodyBlinkSec)) >= double(GXGearCamBodyBlinkSec);
			if (bHide != bCamBlinkHidden)
			{
				bCamBlinkHidden = bHide;
				Body->SetHiddenInGame(bHide, false);
				UE_LOG(LogTemp, Warning, TEXT("[CAM-BLINK] t=%.2f Body=%s"), BT, bHide ? TEXT("隠す") : TEXT("出す"));
			}
		}
	}
	DisplayRPMn = RPMn;                  // 権威側は表示 = 実値
	// v8.1 設計変更4-2: 見た目回転を速度にも連動（アイドル 30% + 速度比例 70%。内部 RPMn・判定は不変。
	// 「回転 = 速度 = 攻撃力」が視覚で読める = R-3 / docs/18 §2.0 の分離は保ったまま表示だけ変える）
	const float SpinSpF = VIS_SpinIdleMul + VIS_SpinSpeedMul
		* FMath::Clamp(GetVelocity().Size2D() / (VMaxEff() * M2CM), 0.f, 1.f);
	UpdateVisualSpin(DeltaSeconds, SpinDir, DisplayRPMn * SpinSpF);

	if (!bHandlingV2 && !MoveInputWorld.IsNearlyZero())
	{
		AddMovementInput(MoveInputWorld);
	}

	// 🔴 v182 §2 対照: 足元の光を消す（切り分け専用。既定 0 = 挙動不変）
	if (UnderGlow && GXGearUnderGlowOff != 0) { UnderGlow->SetIntensity(0.f); }
	// v11.2: 前照灯の数値ノブを毎 Tick 反映（Ric が F2 コンソールで追い込める）
	if (Headlight)
	{
		const bool bMe = IsPlayerControlled();
		// 🔴 v62-16 宿題A: 基準光量を測定値へ（球の正体 = 前照灯の光溜まりの白飛び）。
		//   `xgear.HeadlightV62 0` で v62-15 以前（HL_Lm 600,000）へ即復帰。
		const float BaseHlLm = (GXGearHeadlightV62 != 0) ? V62Q::HeadlightLm : HL_Lm;
		float WantLm = (GXGearHlLm > 0.f ? GXGearHlLm : BaseHlLm) * (bMe ? 1.f : HL_BotMul);
		float WantOuter = GXGearHlCone > 0.f ? GXGearHlCone : HL_OuterDeg;
		float WantVol = GXGearHlVol >= 0.f ? GXGearHlVol : (bMe ? HL_VolScatter : HL_VolScatterBot);
		// 🔴 v42.2 BallFix: 強度↓ + コーン絞りで路面中央照度を維持 + 光条↓（0=OFF なら素通り = 完全復帰）
		XGearBallFixHeadlight(WantLm, WantOuter, WantVol);
		if (!FMath::IsNearlyEqual(Headlight->Intensity, WantLm, 1.f))
		{
			Headlight->SetIntensity(WantLm);
		}
		if (!FMath::IsNearlyEqual(Headlight->OuterConeAngle, WantOuter, 0.1f))
		{
			Headlight->SetOuterConeAngle(WantOuter);
			Headlight->SetInnerConeAngle(WantOuter * (HL_InnerDeg / HL_OuterDeg));
		}
		if (!FMath::IsNearlyEqual(Headlight->VolumetricScatteringIntensity, WantVol, 0.02f))
		{
			Headlight->SetVolumetricScatteringIntensity(WantVol);
		}
	}
	// v10: 前照灯の CVar 同期（xgear.Headlight 0/1 = ON/OFF 比較リグ）
	if (Headlight && !IsStealth() && Headlight->IsVisible() != (GXGearHeadlight != 0))
	{
		Headlight->SetVisibility(GXGearHeadlight != 0);
	}

	ResolveClashes();
	DrawDebug();

	if (HasAuthority() && GetNetMode() != NM_Standalone)
	{
		UpdateNetSync();
	}

	PrevLocation = GetActorLocation();
}

void AXGearPawn::FellOutOfWorld(const UDamageType& DmgType)
{
	// 既定実装は Destroy()（= NaN 事故時にアクタ数 57→17 まで減った経路）。
	// 計測の分母を保つため、破棄せず分散リングへ復帰させる。
	++GXGearNaNResetCount;
	UE_LOG(LogTemp, Warning, TEXT("XGearPawn: FellOutOfWorld → 復帰 actor=%s (累計 %d)"),
	       *GetName(), GXGearNaNResetCount);
	if (Movement)
	{
		Movement->Velocity = FVector::ZeroVector;
	}
	SetActorLocation(ScatterResetLocation(), false, nullptr, ETeleportType::TeleportPhysics);
}

void AXGearPawn::TickSimulatedProxy(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.TickSimulatedProxy");
	// RPMn は「変化時のみ受信 + クライアント補間」（D-3 裁定）。表示にしか使わない
	DisplayRPMn = FMath::FInterpTo(DisplayRPMn, TargetRPMn, Dt, GXGearRpmInterpSpeed);
	// v8.1 4-2: proxy 側も速度連動（レプリケート済み速度から）
	const float SpF = VIS_SpinIdleMul + VIS_SpinSpeedMul
		* FMath::Clamp(GetVelocity().Size2D() / (VMaxEff() * M2CM), 0.f, 1.f);
	UpdateVisualSpin(Dt, SpinDirRep, DisplayRPMn * SpF);
}

void AXGearPawn::UpdateNetSync()
{
	XGEAR_GT_SCOPE("Pawn.UpdateNetSync");
	SetNetUpdateFrequency(GXGearNetHz);

	if (GXGearRpmSyncMode == 1)
	{
		// 量子化（1/127）: 値が粗くなる分、比較レプリケーションの「変化」自体が減る = 変化時のみ送信
		RPMnQ = static_cast<uint8>(FMath::RoundToInt(FMath::Clamp(RPMn, 0.f, 1.f) * 127.f));
		SpinDirRep = static_cast<int8>(SpinDir);
	}
	else
	{
		RPMnCont = RPMn;   // 毎 Tick 書く = ほぼ毎更新で送られる（対照群）
	}
}

void AXGearPawn::OnRep_RPMnQ()
{
	TargetRPMn = RPMnQ / 127.f;
}

void AXGearPawn::OnRep_RPMnCont()
{
	TargetRPMn = RPMnCont;
}

void AXGearPawn::SetBotDrive(const FVector& MoveDirWorld, bool bInSpinup, bool bInBrake)
{
	BotMoveInput = MoveDirWorld.GetClampedToMaxSize(1.f);
	bBotSpinup = bInSpinup;
	bBotBrake = bInBrake;
}

// ---- v7.0 docs/18: 車両相対入力（§8 操作系） ------------------------------------
// 🔴 v90 / docs/64 §4: ストアの入力（B 開閉 / ↑↓ 送り / Enter セット）。
//   **人間のキーも検証リグも、この 1 本を通る**（docs/39 §0a = 製品入力パスの実在）。
//   PollInput の**早期 return より前**で呼ぶので、無人ラン（AutoPilot）でも経路が生きる。
void AXGearPawn::PollStoreInput(APlayerController* PC, float Dt)
{
	using namespace XGearTuning;
	if (!PC) { return; }

	// ============ 🔴 v123 / docs/66 §4: 確認部屋のボタン ====================
	//   ここに置く理由 = **PollInput の早期 return より前**を通る唯一の入力経路で、
	//   無人ラン（AutoPilot）でも生きる（v90 のストアと同じ土台に乗せる）。
	{
		const AXGearF1GameMode* PGM = AXGearF1GameMode::Get(GetWorld());
		const AXGearShell* PSh = PGM ? PGM->Shell() : nullptr;
		if (PSh && PSh->IsPracticeLive())
		{
			// 検証リグ: 1.2s 間隔で種別を送り、その直後に「クリック」する。
			//   🔴 ホバーも**製品と同じ変数**へ書く（別経路で発火させない）。
			bool bRigPracClick = false;
			if (PracRigHoverT > 0.f)
			{
				PracRigHoverT -= Dt;
				if (PracRigHoverT <= 0.f) { PracRigHover = -1; }
			}
			if (GXGearPracTest > 0.f && GetWorld()->GetTimeSeconds() >= GXGearPracTest)
			{
				// 🔴 v123: 種別の番号を**時刻の割り算から作らない**。
				//   最初はそうしていて、8 種目が **1 件だけ無言で飛んだ**
				//   （フレームが飛ぶと Step が 6→8 に跳ね、`Step < N` が偽になる）。
				//   数え落ちは「対象 0 件の ✅」と同じ型なので、**自分で 1 つずつ数える**。
				PracRigT += Dt;
				// ══════ 🔴 v164 §1: **行動できない状態では押さない** ══════
				//   名指しの結果 = `[BLADE] 発動拒否（転倒中）= 理由=FlipT`。
				//   確認部屋のセムテックスで自機が転倒している最中にリグが押し、
				//   製品は正しく拒否し、ゲートは「出なかった」と読んでいた（3/22）。
				//   🔴 製品の拒否は正しいので触らない。**押す側の前提**を直す。
				//   工程は消費せず待つ（スキップすると「押した数」が静かに減る）。
				if (bDying || FlipT > 0.f)
				{
					PracRigT = FMath::Min(PracRigT, 1.2f);   // 次に行動可能になった瞬間に押す
					static double WarnT = 0.0;
					const double NowW = GetWorld()->GetTimeSeconds();
					if (NowW - WarnT > 2.0)
					{
						WarnT = NowW;
						UE_LOG(LogTemp, Warning,
						       TEXT("[PRACTICE-RIG] 待機: 自機が%s = 押さずに待つ"
						            "（押しても製品が正しく拒否する / v164 §1）"),
						       bDying ? TEXT("撃破中") : TEXT("転倒中"));
					}
				}
				else if (PracRigT >= 1.2f && PracRigStep + 1 < XGearPracVisibleN())
				{
					// 🔴 v195 §3: リグは**見えるボタンだけ**を押す（隠した品目を押すと「Ric が見る量」と
					//   ゲートがずれる = docs/40 §0）。添字は見える列の順 → 登録簿の添字へ写す。
					PracRigT = 0.f;
					++PracRigStep;
					const int32 KindR = XGearPracVisibleKind(PracRigStep);
					PracticeHover = KindR;
					PracRigHover = KindR;
					PracRigHoverT = 0.7f;   // 指を置いている時間（見た目の反応を測れる長さ）
					bRigPracClick = true;
					UE_LOG(LogTemp, Warning,
					       TEXT("[PRACTICE-RIG] %d/%d 種目 **%s**（登録簿 #%d）をホバーしてクリック"),
					       PracRigStep + 1, XGearPracVisibleN(), XGearPracItemName(KindR), KindR);
				}
			}
			// 🔴 v140: 遅れて出る品目の**再判定**（PracticeFire が積んだもの）
			for (int32 i = PracPendDue.Num() - 1; i >= 0; --i)
			{
				if (GetWorld()->GetTimeSeconds() < PracPendDue[i]) { continue; }
				const int32 PK = PracPendKind[i];
				const int32 Now = PracticeEffectProbe(PK);
				const bool bLate = (Now > PracPendBefore[i]);
				if (bLate)
				{
					++PracticeFired;
					UE_LOG(LogTemp, Warning,
					       TEXT("[PRACTICE] 発動 **%s**（遅延判定 / 観測量 %d→%d）"),
					       XGearPracItemName(PK), PracPendBefore[i], Now);
				}
				else
				{
					UE_LOG(LogTemp, Error,
					       TEXT("[PRACTICE] 🔴 %s は押しても出ていません"
					            "（3.0s 猶予のうえで観測量 %d→%d / docs/66 §4 未達）"),
					       XGearPracItemName(PK), PracPendBefore[i], Now);
				}
				PracPendKind.RemoveAt(i); PracPendBefore.RemoveAt(i); PracPendDue.RemoveAt(i);
			}
			if (PC->WasInputKeyJustPressed(EKeys::LeftMouseButton) || bRigPracClick)
			{
				// 🔴 v196 §2 census（常設）: このクリックを**誰が受けたか**を 1 行で出す（docs/65 §3.2「触れば応える」）。
				//   v196 で STAGE 窓を撤去する前は、ここで「窓のセルの上だが受け手が無い」が名指しされた（commit d3dd836）。
				{
					const bool bBtn = (PracticeHover >= 0 && PracticeHover < XGearPracItemN());
					UE_LOG(LogTemp, Warning,
					       TEXT("[PRAC-CLICK] 由来=%s 位置=(%.0f,%.0f)%s ｜ ボタン列 ホバー %d ｜ 受け手 = %s"
					            " ｜ UMG ボタン %d 個（部屋は Canvas 格子）"),
					       bRigPracClick ? TEXT("リグ") : TEXT("マウス"), PracMouseX, PracMouseY,
					       bPracMouse ? TEXT("") : TEXT("(位置なし)"), PracticeHover,
					       bBtn ? *FString::Printf(TEXT("ボタン列 → PracticeFire(%s)"), XGearPracItemName(PracticeHover))
					            : TEXT("無し（どの矩形の上でもない）"),
					       PSh->ScreenButtonCount());
				}
				if (PracticeHover >= 0 && PracticeHover < XGearPracItemN())
				{
					PracticeFire(PracticeHover, bRigPracClick ? TEXT("検証リグ") : TEXT("クリック"));
				}
				else
				{
					// 🔴 docs/65 §3.2「触れば応える」: 枠の外を押したことが**分かる**
					UE_LOG(LogTemp, Warning,
					       TEXT("[PRACTICE] クリックしたがボタンの上ではない（ホバー %d）"),
					       PracticeHover);
				}
			}
		}
	}
	// 🔴 v90 検証リグ: 実時刻で B/↓/Enter の「押された」旗を作る（経路は製品と同一）。
	bool bRigStoreOpen = false, bRigStoreDown = false, bRigStoreEnter = false, bRigStoreClick = false;
	if (GXGearStoreTest > 0.f)
	{
		const float Tn = GetWorld()->GetTimeSeconds();
		const float D = Tn - GXGearStoreTest;
		if (!bStoreRigOpened && D >= 0.f && D < 0.20f) { bRigStoreOpen = true; bStoreRigOpened = true; }
		if (bStoreOpen)
		{
			StoreRigT += Dt;
			if (StoreRigStep < 2 && StoreRigT > 0.8f * (StoreRigStep + 1))
			{
				bRigStoreDown = true; ++StoreRigStep;
			}
			else if (StoreRigStep == 2 && StoreRigT > 2.8f)
			{
				bRigStoreEnter = true; ++StoreRigStep;
			}
			else if (StoreRigStep == 4 && StoreRigT > 5.6f)
			{
				// 🔴 v114: **反応検出器の陰性対照**を製品経路で踏む。
				//   下段タイル（選べるもの全て）をホバーしてクリックする。
				//   結び付けてある `ctl:allkeys_head` は**このクリックと無関係な静止要素**なので、
				//   **無反応と報告されるのが正しい**（常に「応えた」と言う検出器は無価値）。
				StoreHoverKs = -1; StoreHoverGear = -1;
				StoreHoverPool = 0;
				bRigStoreClick = true; ++StoreRigStep;
			}
			else if (StoreRigStep == 3 && StoreRigT > 4.2f)
			{
				// 🔴 クリック経路の検証: **ホバーを作ってから**クリック分岐へ入れる。
				//   OS のマウス押下はこのハーネスでは合成できないので、
				//   旗だけをリグが立て、処理は製品と同じ 1 本を通す（docs/39 §0a）。
				//   ⚠ 「実際にボタンが押されたか」は検査していない = 実走で確認（docs/56 §3-J）。
				StoreHoverKs = V77::TierN - 1;
				bRigStoreClick = true; ++StoreRigStep;
			}
		}
	}
	// 🔴 v87 §1: ストアを**本来の B へ戻した**（docs/63 §5 = Ric 指定の承認済み仕様）。
	//   v86 の Tab は衝突回避の暫定だった。衝突側（ブレーキ）を左 Ctrl へ移設して解消。
	if (PC->WasInputKeyJustPressed(EKeys::B) || bRigStoreOpen)
	{
		// 🔴 v114 docs/65 §3 反応検査: **受理したフレーム**を起点に記録する。
		XGearVis::NoteInput(TEXT("B"), TEXT("store:root"));
		bStoreOpen = !bStoreOpen;
		// v91: 閉じたら必ず外す / v113: 下段タイルのホバーも外す
		if (!bStoreOpen) { StoreHoverKs = -1; StoreHoverGear = -1; StoreHoverPool = -1; }
		if (bStoreOpen) { LogKsPriceTable(TEXT("ストアを開いた")); }
		UE_LOG(LogTemp, Warning,
		       TEXT("[STORE] %s（🔴 時間は止めない = 開いている間も試合は進む）"),
		       bStoreOpen ? TEXT("開いた") : TEXT("閉じた"));
	}
	if (bStoreOpen)
	{
		// 🔴 v90 / docs/64 §4: **段切替キー 1〜6 を廃止**（操作が分かりにくい）。
		//   キルストリークは **G にセットした 1 つのみ**。セットはこのストア画面で行う。
		//   操作は 2 操作以内 = ↑↓ で選ぶ → Enter でセット →（B で閉じる）。
		if (PC->WasInputKeyJustPressed(EKeys::Up) || PC->WasInputKeyJustPressed(EKeys::W))
		{
			StoreCursor = (StoreCursor + V77::TierN - 1) % V77::TierN;
		}
		if (PC->WasInputKeyJustPressed(EKeys::Down) || PC->WasInputKeyJustPressed(EKeys::S)
		    || bRigStoreDown)
		{
			StoreCursor = (StoreCursor + 1) % V77::TierN;
		}
		// 🔴 v91 / docs/64 §4: **クリックで完結するのが主経路**（参照の情報設計どおり）。
		//   ホバー中の行を左クリック = その場で選択 + セット（1 操作で終わる）。
		//   Enter 経路は維持（キーボードだけでも完結する）。
		if (PC->WasInputKeyJustPressed(EKeys::LeftMouseButton) || bRigStoreClick)
		{
			if (StoreHoverKs >= 0 && StoreHoverKs < V77::TierN)
			{
				StoreCursor = StoreHoverKs;
				if (KsTierSel != StoreHoverKs)
				{
					KsTierSel = StoreHoverKs;
					UE_LOG(LogTemp, Warning,
					       TEXT("[STORE] セット（クリック）: 段%d = %s（コスト %.0fpt / 現在 %.0fpt → %s）"),
					       KsTierSel + 1, XGearKsTierName(KsTierKind[KsTierSel]),
					       KsTierCostEff(KsTierSel), KsPtCur,
					       (KsPtCur >= KsTierCostEff(KsTierSel)) ? TEXT("使用可") : TEXT("不足"));
				}
			}
			// 🔴 v113 / docs/65 §2.2 下段: **選べるもの全て**のタイル。
			//   クリック = その中身が載っている段を選択中にする（装備中なら必ず 1 つある）。
			//   🔴 並べ替えそのものは docs/63 §5 の題材で、本版の範囲外（スコープを広げない）。
			else if (StoreHoverPool >= 0 && StoreHoverPool < XGearKsKindNEff())
			{
				// 🔴 v114: 反応検出器の**陰性対照**。
				//   ALL KEYS の見出しは文字列・位置・色がすべて定数で、
				//   このクリックとは何の関係もない。**応えないと報告されるのが正しい**
				//   （常に「応えた」と言う検出器は無価値 = docs/56 §3-D）。
				XGearVis::NoteInput(TEXT("下段クリック(対照)"), TEXT("ctl:allkeys_head"));
				int32 Found = -1;
				for (int32 i = 0; i < V77::TierN; ++i)
				{
					if (KsTierKind[i] == StoreHoverPool) { Found = i; break; }
				}
				if (Found >= 0)
				{
					StoreCursor = Found;
					KsTierSel = Found;
					UE_LOG(LogTemp, Warning,
					       TEXT("[STORE] セット（下段タイル）: **%s** = 段%d（コスト %.0fpt"
					            " / 現在 %.0fpt → %s）"),
					       XGearKsTierName(StoreHoverPool), Found + 1, KsTierCostEff(Found),
					       KsPtCur, (KsPtCur >= KsTierCostEff(Found)) ? TEXT("使用可") : TEXT("不足"));
				}
				else
				{
					UE_LOG(LogTemp, Warning,
					       TEXT("[STORE] 🔴 **%s** は装備中の並びに無い（段へ載っていないので選べない）"),
					       XGearKsTierName(StoreHoverPool));
				}
			}
			else if (StoreHoverGear >= 0)
			{
				PendingProfileIdx = StoreHoverGear;
				bGearChosen = true;   // v97 / C-1: ストアからの選択も「選んだ」に数える
				UE_LOG(LogTemp, Warning,
				       TEXT("[STORE] 機体を選択（クリック）: 行%d — 次のリスポーンから反映"),
				       PendingProfileIdx);
			}
		}
		if ((PC->WasInputKeyJustPressed(EKeys::Enter) || bRigStoreEnter) && KsTierSel != StoreCursor)
		{
			KsTierSel = StoreCursor;
			UE_LOG(LogTemp, Warning,
			       TEXT("[STORE] セット: 段%d = %s（コスト %.0fpt / 現在 %.0fpt → %s）"),
			       KsTierSel + 1, XGearKsTierName(KsTierKind[KsTierSel]),
			       KsTierCostEff(KsTierSel), KsPtCur,
			       (KsPtCur >= KsTierCostEff(KsTierSel)) ? TEXT("使用可") : TEXT("不足"));
		}
	}
}

void AXGearPawn::PollInputV2(APlayerController* PC, float Dt)
{
	// v35 転倒 FLIP（docs/35 §2）: 操作不能 = 移動・射出・投擲・消灯すべて不可（自動起床）。
	// 被 Clash・被ノックバックは通常どおり（転がった虫に群がるのは正しい = 蟲毒）
	// v48 §4: MASH 硬直も同じ操作不能（阻害族 = 同じ帰結・原因が違うだけ）
	if (FlipT > 0.f || MashStunT > 0.f)
	{
		HndThrottle = 0.f;
		HndSteer = 0.f;
		SemtexChargeT = 0.f;
		return;
	}
	HndThrottle = (PC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f)
		+ (PC->IsInputKeyDown(EKeys::S) ? -1.f : 0.f);
	HndSteer = (PC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f)
		- (PC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f);
	// v8.1 設計変更4-3: 役割分担 = Ctrl は「テクニカル」（ドリフト・急旋回の係数キー）/
	// B は「純ブレーキ」（スロットルを殺して a_brake で停止まで。慣性 = 制動距離は速度に比例）
	const bool bCtrl = PC->IsInputKeyDown(EKeys::LeftControl);
	// 🔴 v87 §1（Ric 裁定）: **ブレーキを B → 左 Alt へ移設**。
	//   B は docs/63 §5 の承認済み仕様で**ストア**に使うため（v86 は暫定 Tab にしていた）。
	//   🔴 **候補の左 Ctrl は採れない**: 直上の `bCtrl`（v8.1 設計変更4-3 の
	//     「テクニカル」= ドリフト係数キー）が**既に左 Ctrl を占有**している。
	//     同一キーにすると `bHndDrifting`（速度 > 0.5·VMax が条件）と純ブレーキ
	//     （スロットルを殺して停止まで）が**同時に成立**し、押すほど速度が落ちて
	//     ドリフト条件が自己破壊する = **ドリフト機構が壊れる**。
	//   → 残る候補 **左 Alt** を採用（全ファイルで未使用 = 棚卸し済み）。
	//     走行中に押し続ける保持操作なので、WASD に手を置いたまま**親指側で押せる**位置。
	//     Alt+Tab は OS の切替だが、v87 で Tab の割り当てを外したので**ゲーム内の衝突はない**。
	//   🔴 **押しやすさの是非は Ric 実走で判定**（手の形は実際に握らないと判らない）。
	const bool bFullBrake = PC->IsInputKeyDown(EKeys::LeftAlt);
	bHndBrake = bCtrl || bFullBrake;
	if (bFullBrake)
	{
		HndThrottle = 0.f;   // B はスロットルより強い（踏めば止まる）
	}
	bBraking = bHndBrake;

	// v8.1 設計変更4-4: Shift = トグルブースト（長押し → 切替式。Energy 枯渇 or 再押下で解除）
	const bool bShift = PC->IsInputKeyDown(EKeys::LeftShift);
	if (bShift && !bPrevShift)
	{
		bBoostToggle = !bBoostToggle;
		UE_LOG(LogTemp, Log, TEXT("[HND] boost %s（Shift トグル / Energy %.0f）"),
		       bBoostToggle ? TEXT("ON") : TEXT("OFF"), Energy);
		// v9 タスク6 案X: 後方視点(RMB)中の点火は瞬間加速ボーナス（エアライドのチャージ解放の変奏。
		// 「後ろを確認してから撃ち出す」= 視点操作がテクニックになる）
		if (bBoostToggle && bRearView && HND_bViewBoostX)
		{
			Movement->AddVelocityCms(GetActorForwardVector() * HND_ViewBoostDv * M2CM);
			UE_LOG(LogTemp, Log, TEXT("[HND] 視点ブースト X 発動（後方視点点火 +%.1fm/s）"), HND_ViewBoostDv);
		}
	}
	bPrevShift = bShift;

	// v9 タスク6 案Y: V = 視点即時リセット（ドリフト + リセット + ブーストのコンボ運用）
	const bool bVKey = PC->IsInputKeyDown(EKeys::V);
	if (bVKey && !bPrevViewReset && HND_bViewResetY)
	{
		LookYawOffset = 0.f;
		bRearView = false;
		CamYawSmooth = GetActorRotation().Yaw;   // 視線を機首へ瞬時スナップ
		UE_LOG(LogTemp, Log, TEXT("[HND] 視点リセット Y（V）"));
	}
	bPrevViewReset = bVKey;
	if (Energy <= 0.f)
	{
		bBoostToggle = false;   // 枯渇で自然解除（regen 後は再度 Shift）
	}
	bBotSpinup = bBoostToggle;   // v2 のチャージフラグ（bot/AutoPilot は直接書く = 従来どおり保持型）

	// v8.1 設計変更5: R = ロックオン（ソフト既定 / xgear.HardLock で機首追尾）
	UpdateLockOn(PC);

	// ドリフト（§3.2）: **Ctrl** + steer + |v| > 0.5 v_max。解放 ≥0.8s でミニブースト（B では発動しない）
	const float Sp = GetVelocity().Size2D() / M2CM;
	const bool bWasDrift = bHndDrifting;
	bHndDrifting = bCtrl && FMath::Abs(HndSteer) > 0.1f && Sp > 0.5f * VMaxEff();
	if (bHndDrifting)
	{
		DriftHoldT += Dt;
	}
	else
	{
		if (bWasDrift && HND_bDriftBoost && DriftHoldT >= HND_DriftBoostHold)
		{
			const float Mul = (HndClassIdx == static_cast<int32>(EHndClass::Agile)) ? 1.5f : 1.f;
			Movement->AddVelocityCms(GetActorForwardVector() * HND_DriftBoost * Mul * M2CM);
			UE_LOG(LogTemp, Log, TEXT("[HND] ドリフトブースト +%.1fm/s（保持 %.1fs）"),
			       HND_DriftBoost * Mul, DriftHoldT);
		}
		DriftHoldT = 0.f;
	}

	// Dash（§4.1。コストは既存 20 が正 — docs/18 案 25 不採用）
	const bool bDash = PC->IsInputKeyDown(EKeys::SpaceBar);
	if (bDash && !bPrevDash && !bDying && (DashCDT > 0.f || Energy < DashEnergyCost))
	{
		// 🔴 v41.1: 押したのに出ない理由を返す（CD or Energy）= 横展開（記録は横展開の代わりにならない）
		NotifyReject(TEXT("Space"), DashCDT > 0.f ? 0 : 1, DashCDT > 0.f ? TEXT("CD") : TEXT("Energy"));
	}
	if (bDash && !bPrevDash && DashCDT <= 0.f && Energy >= DashEnergyCost && !bDying)
	{
		SpendEnergy(DashEnergyCost);
		++GXGearHndDashCount;
		DashCDT = HND_DashCD;
		DashBoostT = HND_DashDur;
		DashHoverT = V47::DashHoverSec;   // 🔴 v47 §4-2: ジャンプ様の浮き + 空中ホバー（Ric 指示）
		LastDashStartT = GetWorld()->GetTimeSeconds();   // v27 [DASH] 判定用
		AddRpm(-HND_DashRpm);
		UE_LOG(LogTemp, Log, TEXT("[HND] Dash（Δv %.1f/%.2fs CD %.1f） v=%.1fm/s"),
		       HND_DashDv, HND_DashDur, HND_DashCD, Sp);
		if (GXGearHndBench)
		{
			UE_LOG(LogTemp, Log, TEXT("[BENCH] dash_v0=%.2f"), Sp);
		}
	}
	bPrevDash = bDash;

	// v35 §1（docs/36）: **左クリック = 押し出す銃**（妨害の動詞。カーソル照準・対機体ノックバック・
	// PE 無効・HP/RPM 不削）。§5 evo スケーリング: evo3 のみ押しっぱなし自動連射、evo1/2 は
	// クリックごと（手動連射）。RPM 弾倉・失速圏射出不可は v34 のまま不変。
	// 🔴 v91: ストアを開いている間、左クリックは **UI のもの**（撃たない）。
	//   時間は止まらないので不利を背負うが、menu のクリックが暴発するよりは読める
	//   （「開く判断自体が賭けになる」= docs/64 §4.1 の趣旨とも整合）。
	const bool bB = PC->IsInputKeyDown(EKeys::LeftMouseButton) && !bStoreOpen;
	const bool bAutoFire = XGearEvoCombat::Row(EvoStage).bAutoFire;
	const bool bFireEdge = bAutoFire ? bB : (bB && !bPrevBurst);
	if (bFireEdge && ShotFireT <= 0.f)
	{
		if (TryFireShot(TEXT("キー")))
		{
			ShotFireT = SHOT_FireSec;
		}
	}
	if (!bB)
	{
		bShotDryLogged = false;   // 空撃ちログのエッジ復帰
	}
	bPrevBurst = bB;

	// v35 §2（docs/36）: **右クリック = 電磁ネット**（狩り = 収入の動詞。CD のみ・弾数なし）
	const bool bNet = PC->IsInputKeyDown(EKeys::RightMouseButton);
	if (bNet && !bPrevNetKey)
	{
		TryLaunchNet(TEXT("キー"));
	}
	bPrevNetKey = bNet;

	// v35 docs/35: **G = セムテックス**（長押し = 飛距離調整 15〜40m / 離す = 投擲）
	// 🔴 v48 §4: **G = 保持アイテムの使用に統一**（セムテックス/マッシュは同じ保持枠・1 個）。
	//   マッシュ = 押した瞬間にカーソル方向へ直進射出（放物線のセムテックスと軌道で差別化）。
	// 🔴 v79 / docs/63 §5: **ストア（B）**。タイトルからもゲーム中からも開く。
	//   🔴 **開いている間も試合は進む**（時間を止めない = §5）。
	//   操作: B 開閉 / 1〜5 でカーソル / Q・E で左右の段と入れ替え。
	//   🔴 タグは増やさない。ストアは**自機の情報に限る**。
	// 🔴 v90: ストアの入力は **PollStoreInput()** へ移した（この下ではもう扱わない）。
	//   理由 = 無人ランは AutoPilot がこの関数へ来る前に return するため、
	//   ここに置くとリグが一度も通らない（v87 で同定した構造）。呼び出しは PollInput の冒頭。
	// 🔴 v77 / docs/63 §1・§3.2: **ブレード(V)・マッシュ(G) は廃止**し、
	//   両者はキルストリーク・ツリーの最下段へ移した。
	//   G は**ツリーの統一発射キー**になる（在庫がある限り連打できる = §3.2）。
	//   段の切替は数字キー 1〜5（§7 = 直前に選んだ段が既定・最下段は常に手が届く）。
	// 🔴 v90 / docs/64 §4: 試合中の **1〜6 による段切替は廃止**した。
	//   セットはストア（B）で行い、試合中は **G にセットした 1 つ**だけが出る。
	//   docs/63 のツリー（段・コスト・pt 消費・報復割引）そのものは**不変**。
	const bool bG = PC->IsInputKeyDown(EKeys::G);
	if (bG && !bPrevGKey)
	{
		// 🔴 v120 §1: **押下そのもの**を記録する。
		//   v119 までは TryFireTier が「発射」か「拒否」しか出さないため、
		//   実走ログから **「押していない」と「押したが届いていない」を分けられなかった**
		//   （docs/56 §3-Q の 3 段 = 実装 / 表示 / **操作**）。
		//   Ric 実走では発射 0・拒否 0 で、どちらなのか**判定不能**だった。
		const int32 Sel = FMath::Clamp(KsTierSel, 0, V77::TierN - 1);
		UE_LOG(LogTemp, Warning,
		       TEXT("[KSPRESS] %s **G を押した** → 段%d（%s / コスト %.1fpt）｜ 現在 **%.2fpt**"),
		       *GetName(), Sel + 1, XGearKsTierName(KsTierKind[Sel]),
		       KsTierCostEff(Sel), KsPtCur);
		XGearVis::NoteInput(TEXT("G"), TEXT("action:G"));   // 三検査の反応検査
		TryFireTier(KsTierSel, TEXT("統一キー G"));
	}
	if (false && bG && !bPrevGKey && bMashHeld)
	{
		FVector AimDirW = GetActorForwardVector();
		{
			// カーソルレイ（全武器のカーソルレイ化 = docs/37 §2 の流儀。§2 リーン撤廃後も照準は不変）
			float AMX = 0.f, AMY = 0.f;
			FVector WOrig, WDir;
			if (GetAimScreenPos(PC, AMX, AMY)
			    && PC->DeprojectScreenPositionToWorld(AMX, AMY, WOrig, WDir)
			    && !WDir.IsNearlyZero())
			{
				AimDirW = WDir.GetSafeNormal();
			}
		}
		UseHeldMash(AimDirW, TEXT("キー"));
	}
	else if (bG)
	{
		if (bSemtexHeld)
		{
			SemtexChargeT = FMath::Min(SemtexChargeT + Dt, SMTX_ChargeSec);
		}
		else if (!bPrevGKey && !bMashHeld)
		{
			++XGearSmtx::Stats().EmptyThrows;   // 陰性対照: 保持 0 で投擲できない
			UE_LOG(LogTemp, Log, TEXT("[SMTX] %s 投擲不可（保持 0 = 拾得が先）"), *GetName());
			NotifyReject(TEXT("G"), 2, TEXT("保持 0（拾得が先）"));   // v41.1: 前提未達を体感で返す
		}
	}
	else if (bPrevGKey && bSemtexHeld && SemtexChargeT > 0.f)
	{
		const float RangeM = FMath::Lerp(SMTX_ThrowMinM, SMTX_ThrowMaxM,
		                                 SemtexChargeT / SMTX_ChargeSec);
		UseHeldSemtex(RangeM, GetActorForwardVector(), TEXT("キー"));   // 前方のみ = docs/35（§9 差別化）
		SemtexChargeT = 0.f;
	}
	else if (!bG)
	{
		SemtexChargeT = 0.f;
	}
	bPrevGKey = bG;

	// Spin Flip（Q / §4.3 = 既存コスト + フリップ損失窓）
	const bool bFlip = PC->IsInputKeyDown(EKeys::Q);
	if (bFlip && !bPrevFlip && SpinFlipTimer <= 0.f && Energy >= SpinFlipEnergy)
	{
		SpinDir *= -1;
		RPMn = FMath::Max(0.f, RPMn - SpinFlipRpmLoss);
		SpendEnergy(SpinFlipEnergy);
		SpinFlipTimer = SpinFlipCooldown;
		FlipRpmT = HND_FlipRpmDur;
		UE_LOG(LogTemp, Log, TEXT("[HND] Flip → spinDir=%+d（%.1fs は RPMn ×%.2f%s）"),
		       SpinDir, HND_FlipRpmDur, HND_FlipRpmMul,
		       HndClassIdx == static_cast<int32>(EHndClass::Agile) ? TEXT("・AGILE 免除") : TEXT(""));
	}
	bPrevFlip = bFlip;

	// v36（docs/37 §2）: 自由視点（マウス Δ の首振り ±60°）→ **フリーカーソル + 視点リーン**へ
	// 置換。基底 = v10 確定チェイスカム（不変）。リーンは LookYawOffset（既存チャネル）+
	// LeanPitch のオフセット層。R ロック中は既存のロック追従（DesiredYaw）が優先 = リーンは
	// 中央へ復帰 / T 後方視点中は無効（後方はリーンの外）。K-10 不変 = プレイヤー駆動。
	if (!bCursorInit)
	{
		bCursorInit = true;
		PC->bShowMouseCursor = true;   // フリーカーソル常時表示（製品 UI = F1 規約対象外）
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
		PC->SetInputMode(Mode);
		// 🔴 v40 §0（不具合43 防御）: GameAndUI は windowed でキーボードを UI 側へ奪い、ゲームの
		//   IsInputKeyDown（V/E/C/G）が届かないことがある。ゲームビューポートへ**キーボードフォーカスを
		//   明示付与**して、キー技が確実にゲームへ届くようにする（ヘッドレスでは既に focus=1）。
		if (FSlateApplication::IsInitialized())
		{
			FSlateApplication::Get().SetAllUserFocusToGameViewport();
		}
		UE_LOG(LogTemp, Warning, TEXT("[AIM] フリーカーソル ON（docs/37 §2 = 視点誘導&エイム / VP フォーカス付与）"));
	}
	bRearView = PC->IsInputKeyDown(EKeys::T) || bRigRearView;   // v35 移設のまま（T+Shift 存続）
	{
		// 🔴 v48 §2（Ric 指示）: **カーソルリーンを撤廃** — カーソルは画面内の照準専用（射撃・ネット・
		//   マッシュ）。カメラ = v10 確定チェイスカム（固定）+ R ロック追従 + T 後方のみ
		//   （docs/37 §2a の改訂・docs/13 §18 はさらに単純化）。照準レイ（GetAimScreenPos → ワールド）は
		//   不変 = 格子テスト継続。リーン変数は 0 へ収束させて恒久停止（LeanTest リグは経緯として休眠）。
		float YawTgt = 0.f, PitchTgt = 0.f;
		const float Spd = CAM_LeanBackSpeed;
		LookYawOffset = FMath::FInterpTo(LookYawOffset, YawTgt, Dt, Spd);
		LeanPitch = FMath::FInterpTo(LeanPitch, PitchTgt, Dt, Spd);
		// ══════ 🔴 v201 §0 追記（Ric 2026-11-05）: エイムに付随するピッチ ══════
		//   v48 §2 の撤廃（ヨーのリーン・下方向）はそのまま。**上方向のピッチだけ**を、照準の既存の 1 本（GetAimScreenPos =
		//   リグ注入 → マウス → 中央）から繋ぐ。別の入力は作らない。ここは人間の経路（PollInputV2）= bot / AutoPilot は通らない（§5.53）。
		//   カメラ側は UpdateCameraV2 がカメラ相対ピッチへ足す（アームは回さない = カメラと機体の位置は動かない）。
		{
			float AX = 0.f, AY = 0.f;
			int32 AVX = 0, AVY = 0, ASrc = 0;
			PC->GetViewportSize(AVX, AVY);
			const bool bAimPos = GetAimScreenPos(PC, AX, AY, &ASrc);
			float AimTgt = 0.f;
			// 部屋のボタンの上・全画面ストアの間は傾けない（カーソルは UI を指している）
			const bool bAimOnUi = bStoreOpen || PracticeHover >= 0;
			if (bAimPos && AVY > 0 && GXGearAimPitchMaxDeg > 0.f && !bAimOnUi)
			{
				const float YN = AY / float(AVY);
				const float K = FMath::Clamp((GXGearAimPitchStartY - YN)
					/ FMath::Max(0.01f, GXGearAimPitchStartY - GXGearAimPitchFullY), 0.f, 1.f);
				AimTgt = GXGearAimPitchMaxDeg * FMath::SmoothStep(0.f, 1.f, K);   // 入りと上限で傾きの速度 0 = 段に見えない
			}
			AimPitchTgt = AimTgt;
			AimPitchOff = FMath::FInterpTo(AimPitchOff, AimTgt, Dt,
			                               (AimTgt > AimPitchOff) ? GXGearAimPitchInRate : GXGearAimPitchBackRate);
			AimDbgXN = (AVX > 0) ? AX / float(AVX) : -1.f;
			AimDbgYN = (AVY > 0) ? AY / float(AVY) : -1.f;
			AimDbgSrc = bAimPos ? ASrc : -1;
			// 🔴 §5.53: 無人ランはマウスを持たない（源 = 中央 or リグ）。人間の経路（源 = マウス）で追従が動いた最初の 1 回をログに残す
			if (ASrc == 2 && AimPitchOff > 1.f && !bAimPitchHumanLogged)
			{
				bAimPitchHumanLogged = true;
				UE_LOG(LogTemp, Warning,
				       TEXT("[AIM-PITCH] 🔴 人間の経路（源 = マウス）で追従が動いた: カーソル y=%.0f%% → 追従 +%.1f度（上限 %.0f）"),
				       AimDbgYN * 100.f, AimPitchOff, GXGearAimPitchMaxDeg);
			}
		}
		// リグ計器（LeanTest 中のみ 0.5s ごと）: 経路の実測（どこで 0 になるかの切り分け）
		static double GLeanDbgT = 0.0;
		if (GXGearLeanTest > 0.f && GetWorld()->GetTimeSeconds() > GLeanDbgT + 0.5)
		{
			GLeanDbgT = GetWorld()->GetTimeSeconds();
			float DMX = 0.f, DMY = 0.f;
			const bool bPos = GetAimScreenPos(PC, DMX, DMY);
			int32 DVX = 0, DVY = 0;
			PC->GetViewportSize(DVX, DVY);
			UE_LOG(LogTemp, Warning,
			       TEXT("[LEAN] dbg pos=%d (%.0f,%.0f) vp=(%d,%d) tgt=(%.1f,%.1f) 適用=(%.1f,%.1f) "
			            "rear=%d lock=%d dt=%.3f"),
			       bPos ? 1 : 0, DMX, DMY, DVX, DVY, YawTgt, PitchTgt,
			       LookYawOffset, LeanPitch, bRearView ? 1 : 0, LockTarget.IsValid() ? 1 : 0, Dt);
		}
	}
	// v14 A-1 消灯走行: CFG のキー名を解決して押下エッジで発動（既定 C / xgear.StealthKey）
	{
		const FString KeyName = CVarXGearStealthKey.GetValueOnGameThread();
		const FKey StlKey(*KeyName);
		const bool bDown = StlKey.IsValid() && PC->IsInputKeyDown(StlKey);
		if (bDown && !bStealthKeyPrev)
		{
			if (!TryStealth(TEXT("キー")))
			{
				// 🔴 v41.1: 消灯の拒否理由を返す（CD or RPM 不足）= 横展開
				if (StealthCd > 0.f)
				{
					UE_LOG(LogTemp, Log, TEXT("[STEALTH] %s 消灯は CD 中（残り %.1fs）"),
					       *GetName(), StealthCd);
					NotifyReject(TEXT("C"), 0, TEXT("CD"));
				}
				else if (RPMn < STL_MinRpmn)
				{
					NotifyReject(TEXT("C"), 1, TEXT("RPM 不足（消灯は余力の技）"));
				}
			}
		}
		// 🔴 v114 docs/65 §3 反応検査: **押した**フレームを起点に（受理でも拒否でも応えるべき）
		if (bDown && !bStealthKeyPrev) { XGearVis::NoteInput(TEXT("C"), TEXT("action:C")); }
		bStealthKeyPrev = bDown;
		// v27 打ち上げ球（docs/31。キー既定 G / xgear.TurfKey）
		const FString GKeyName = CVarXGearTurfKey.GetValueOnGameThread();
		const bool bGDown = PC->IsInputKeyDown(FKey(FName(*GKeyName)));
		if (bGDown && !bTurfKeyPrev)
		{
			// 🔴 v120: v114 でここに `"G"` と書いたが、このキーは `xgear.TurfKey`（**既定 E**）。
			//   変数名が bGDown なのに引きずられた**ラベルの誤り**で、
			//   反応検査が「G を押した」と言いながら**別のキー**を測っていた。
			XGearVis::NoteInput(TEXT("E"), TEXT("action:E"));
			TryLaunchTurf(TEXT("キー入力"));
		}
		bTurfKeyPrev = bGDown;
		// v38 §6 近接ブレード（docs/38 §6。キー既定 V / xgear.BladeKey）。
		//   左クリック長押しでの分岐案は**採らない** = 短押しショットの応答を 0.25s 遅らせないため
		//   専用キーが実装容易 & 手触り最良（[F] 報告 = §0 の「CC が実装容易性で選ぶ」に基づく判断）
		const FString BKeyName = CVarXGearBladeKey.GetValueOnGameThread();
		// v39 §0a: 製品入力パスの実在証明 — bRigBladeKey（xgear.BladeKeyTest）は**この同じブロック**を
		//   通す（TryBlade 直呼びではない）。リグ = 機構の証明 / これ = 入力→発動の実在の証明。
		// 🔴 v86 §2: **V（近接刃）の入力バインドを外す**（docs/63 §1 でブレードは廃止され、
		//   キルストリーク・ツリーの最下段へ移設済み = 統一キー G で出す）。
		//   v77 で「廃止」と書いたが**バインドが残っており、押せば実際に発動していた**
		//   （Ric 実描画で表示も残存）。表示を消すだけでは不十分なので**経路ごと切る**。
		//   リグ（xgear.BladeKeyTest）だけは検証用に残す（製品のキーは効かない）。
		const bool bBDown = bRigBladeKey;
		if (bBDown && !bPrevBladeKey)
		{
			TryBlade(TEXT("入力パス検証（合成 V / 製品の V は v86 で廃止）"));
		}
		bPrevBladeKey = bBDown;
		// v32 §6 フレア（docs/32。キー既定 F = 未使用枠から選定 / xgear.FlareKey でリマップ可）
		const FString FKeyName = CVarXGearFlareKey.GetValueOnGameThread();
		const bool bFDown = PC->IsInputKeyDown(FKey(FName(*FKeyName)));
		if (bFDown && !bFlareKeyPrev)
		{
			XGearVis::NoteInput(TEXT("F"), TEXT("action:F"));   // v114 §3 反応検査
			TryFlare(TEXT("キー"));
		}
		bFlareKeyPrev = bFDown;
	}
}

void AXGearPawn::UpdateCameraV2(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.UpdateCameraV2");
	extern bool XGearUseCamV2();
	const bool bDyn = XGearUseCamV2();   // v9.2 第1段: 既定 OFF = 静的カメラ（v8.1 の挙動思想）
	const int32 E = FMath::Clamp(EvoStage, 1, 3);
	// v9.2 没入アングル（Ric「俯瞰で没入感がない」→ 動画1 再解析: 低く・近く・機体は画面下 1/3。
	// 「アングルは低く固定的に・余計な動きはしない」= ロールバックと両立する静的変更）
	// v10 タスク1: 実演動画の構図（機体下 1/6・カメラ同高・ScreenLift +10° = 下15%相当）
	// v38 §2: CamPreset で候補切替（0 = v10 確定・不変）。基底ピッチ/高さ/アーム/ScreenLift を組で選ぶ
	const bool bShellCam = GXGearCamShellPreset >= 0;   // TITLE / INSPECT = 上書きの cvar も効かせない
	const int32 CamP = bShellCam ? GXGearCamShellPreset : FMath::Clamp(GXGearCamPreset, 0, CAM_PresetCount - 1);
	CamDbgPreset = CamP;
	const float PresetArm = (!bShellCam && GXGearCamArmM > -900.f) ? GXGearCamArmM : CAM_PresetArmM[CamP];
	const float PresetHeight = (!bShellCam && GXGearCamHeightM > -900.f) ? GXGearCamHeightM : CAM_PresetHeightM[CamP];
	const float PresetPitch = (!bShellCam && GXGearCamBasePitch > -900.f) ? GXGearCamBasePitch : CAM_PresetPitch[CamP];
	const float PresetLift = (!bShellCam && GXGearCamLift > -900.f) ? GXGearCamLift : CAM_PresetLift[CamP];
	const float PresetArmEvo = (!bShellCam && GXGearCamArmEvo > -900.f) ? GXGearCamArmEvo : CAM_PresetArmEvo[CamP];
	const float PresetFovMin = (!bShellCam && GXGearCamFovMin > -900.f) ? GXGearCamFovMin : CAM_PresetFovMin[CamP];
	const float PresetFovMax = (!bShellCam && GXGearCamFovMax > -900.f) ? GXGearCamFovMax : CAM_PresetFovMax[CamP];
	const float PresetLagComp = FMath::Clamp((!bShellCam && GXGearCamLagComp > -900.f) ? GXGearCamLagComp : CAM_PresetLagComp[CamP], 0.f, 1.f);
	CamDbgFovMin = PresetFovMin; CamDbgFovMax = PresetFovMax; CamDbgHeight = PresetHeight;
	float ArmM = PresetArm * (1.f + PresetArmEvo * (E - 1));
	// 🔴 v197 §3 計測: INSPECT では距離を固定できる（段で後退する既定だと 3 段が同一框にならない）。
	//   xgear.InspectArmSeq "3.2;8;16;32" + xgear.InspectArmStepSec 5 = 入室からの経過で距離を段階的に伸ばす
	//   （1 ランで「遠くから読める距離」の系列を撮る）。系列中はカメラの衝突プローブを切る（壁に押し戻されない）。
	bool bInspectArmSeq = false;
	{
		extern bool XGearInspectLive(const UWorld*);
		if (XGearInspectLive(GetWorld()))
		{
			const FString Seq = CVarXGearInspectArmSeq.GetValueOnGameThread();
			if (!Seq.IsEmpty())
			{
				static double SeenT = -1.0;
				static int32 LastIdx = -1;
				const double NowT = GetWorld()->GetTimeSeconds();
				if (SeenT < 0.0) { SeenT = NowT; }
				TArray<FString> Parts;
				Seq.ParseIntoArray(Parts, TEXT(";"), true);
				if (Parts.Num() > 0)
				{
					const int32 Idx = FMath::Clamp(int32((NowT - SeenT) / FMath::Max(0.5f, GXGearInspectArmStepSec)),
					                               0, Parts.Num() - 1);
					const float V = FCString::Atof(*Parts[Idx]);
					if (V > 0.f) { ArmM = V; bInspectArmSeq = true; }
					if (Idx != LastIdx)
					{
						LastIdx = Idx;
						UE_LOG(LogTemp, Warning, TEXT("[INSPECT-ARM] t=%.1fs アーム **%.1fm**（系列 %d/%d / 段 %d / 発光 ×%.2f）"),
						       NowT, V, Idx + 1, Parts.Num(), EvoStage, EvoGlowMul());
					}
				}
			}
			else if (GXGearInspectArmM > 0.f) { ArmM = GXGearInspectArmM; bInspectArmSeq = true; }
		}
	}
	if (bVulnerable)
	{
		ArmM *= CAM_VulnArmMul;   // 圧迫感（既存ビネットと結線 = docs/18 §8）
	}
	// 寄り（ブースト / ロック接近）は v9 演出 = CamV2 でのみ
	float ZoomTgt = 1.f;
	if (bDyn)
	{
		if (bHndCharging)
		{
			ZoomTgt *= CAM_BoostArmMul;
		}
		if (AActor* LT0 = LockTarget.Get())
		{
			if (FVector::Dist2D(LT0->GetActorLocation(), GetActorLocation()) / M2CM < 25.f)
			{
				ZoomTgt *= CAM_LockArmMul;
			}
		}
	}
	CamZoomMul = FMath::FInterpTo(CamZoomMul, ZoomTgt, Dt, CAM_ZoomRate);
	ArmM *= CamZoomMul;
	SpringArm->TargetArmLength = ArmM * M2CM;
	// ══════ 🔴 v201 §0: 前後の位置ラグを打ち消す（候補の LagComp）══════
	//   SpringArm の位置ラグは「アームの起点」を一次遅れで追う = 定常では 速さ × lag[秒] だけカメラが後ろへ残る（W で +1.2m）。
	//   これが「走ると自機が遠のいて小さくなる」の半分（残りは FOV）。部屋 3/4 の静止の見えを走行中へ写すには、この前後成分だけを消す。
	//   上下と左右の遅れは残す（段差の乗り越えと旋回がなめらかなまま）。
	//   実装 = UXGearSpringArm（エンジンの遅れの内部状態を同じフレームで読んで、前後成分ぶんカメラを前へ出す）。
	//   🔴 初版は自前の一次遅れで推定した → 機体の位置が 1 フレーム古く、ヒッチの直後に距離が跳ねた（t=60 の枚の直後の [CAM] が 48.5%）。
	const float LagSec = FMath::Max(0.01f, (GXGearCamLagPos > -900.f) ? GXGearCamLagPos : CAM_LagPos);
	if (UXGearSpringArm* XArm = Cast<UXGearSpringArm>(SpringArm))
	{
		XArm->LagCompFwd = PresetLagComp;
		XArm->LagCompMaxCm = CAM_LagCompMaxM * M2CM;
		CamDbgCompCm = XArm->LastCompCm;   // 直前のフレームに打ち消した量
	}
	CamDbgLagSec = LagSec; CamDbgLagComp = PresetLagComp;
	SpringArm->SocketOffset = FVector(0.f, 0.f, PresetHeight * M2CM);   // v38 §2: 候補の高さ
	SpringArm->bUsePawnControlRotation = false;
	// 🔴 v200 §2: 構築時の -65° / 9m からラグで降りてくる経路を塞ぐ（実測 t=0.4 で視線 -65° / 距離 8.77m / 収束まで約 1s = 誰も決めていない動き）。
	//   チェイスカメラの最初の 1 フレームだけラグを掛けず、確定の構図から始める。構築時の値そのものは残す（xgear.PracStageSameCam 0 の陰性対照が使う）。
	SpringArm->bEnableCameraLag = bCamChaseStarted;
	SpringArm->CameraLagSpeed = 1.f / LagSec;
	SpringArm->bEnableCameraRotationLag = bCamChaseStarted;
	bCamChaseStarted = true;
	SpringArm->CameraRotationLagSpeed = 1.f / CAM_LagRot;
	SpringArm->bDoCollisionTest = !bInspectArmSeq;   // v197 §3: 距離の系列中は壁に押し戻されない
	SpringArm->ProbeSize = CAM_ProbeR * M2CM;

	float BaseYaw = GetActorRotation().Yaw;
	const FVector V = GetVelocity();
	if (bHndDrifting && V.SizeSquared2D() > 1.f)
	{
		const float VelYaw = V.GetSafeNormal2D().Rotation().Yaw;
		BaseYaw = FMath::RInterpTo(FRotator(0, BaseYaw, 0), FRotator(0, VelYaw, 0), 1.f,
		                           CAM_DriftBlend).Yaw;
	}
	// v8 G-5 キルカメラ: 視線ヨーだけを死の位置へ寄せて戻す（移動は不変。FixedTurn = NaN 罠 §4-17 回避）
	if (!bCamYawInit)
	{
		bCamYawInit = true;
		CamYawSmooth = BaseYaw;
	}
	float DesiredYaw = BaseYaw;
	// 🔴 v44 §1: キルカメラ分岐は撤去済み（カメラを動かすのはプレイヤー操作とロック追従のみ = docs/13 §18）
	if (AActor* LT = LockTarget.Get())
	{
		// v8.1 設計変更5 ソフトロック: カメラだけ対象方向へ緩くバイアス（上限 ±LOCK_CamBiasDeg。
		// 機首は回さない）。hardlock（xgear.HardLock 1）はカメラも完全追尾
		const FVector To = LT->GetActorLocation() - GetActorLocation();
		if (To.SizeSquared2D() > 1.f)
		{
			const float TgtYaw = To.GetSafeNormal2D().Rotation().Yaw;
			const float DYaw = FMath::FindDeltaAngleDegrees(BaseYaw, TgtYaw);
			// v27: hard は取得時に LockMode × 対象クラスで決まる（bLockHard = §8b-2.3）
			DesiredYaw = bLockHard ? TgtYaw
			           : BaseYaw + FMath::Clamp(DYaw, -LOCK_CamBiasDeg, LOCK_CamBiasDeg);
		}
	}
	// 🔴 v44 §1 監査: 演出由来の乖離 = |DesiredYaw − 車体 BaseYaw|（ロック中は正当経路 = 除外）。
	//   車体旋回への追従（AutoPilot/走行）は BaseYaw 自体が回る = ここには乗らない（初版監査の偽陽性を是正）
	if (ExecCamAuditT > 0.f && !LockTarget.IsValid())
	{
		ExecCamForcedDeg = FMath::Max(ExecCamForcedDeg,
		                              FMath::Abs(FMath::FindDeltaAngleDegrees(DesiredYaw, BaseYaw)));
	}
	// ドリフト視線遅延（v9 演出）は CamV2 でのみ。既定 = 一定レート = 固定的挙動
	const float TurnRate = VIS_KillCamTurnDeg * ((bDyn && bHndDrifting) ? CAM_DriftLagMul : 1.f);
	CamYawSmooth = FMath::FixedTurn(CamYawSmooth, DesiredYaw, TurnRate * Dt);
	BaseYaw = CamYawSmooth;
	// 🔴 v44 §1 監査: 執行後 1s 窓のカメラ挙動を機械判定（[CAM-EXEC]）。
	//   合格 = ロック無し・入力なしのとき |Δyaw| ≈ 0（= 執行がカメラを回していない）。
	//   ロック中・入力ありは「正当な回転」として判定対象外（規約どおりの 2 経路）。
	if (ExecCamAuditT > 0.f)
	{
		ExecCamInput += FMath::Abs(LookYawOffset - ExecCamPrevLook);   // リーン入力の累積
		ExecCamPrevLook = LookYawOffset;
		ExecCamAuditT -= Dt;
		if (ExecCamAuditT <= 0.f)
		{
			// 判定 = 演出由来の乖離のみ（車体追従・リーン入力・ロックは正当経路）
			UE_LOG(LogTemp, Warning,
			       TEXT("[CAM-EXEC] 執行 ±1s の演出由来カメラ回転入力 = %.2f°（リーン入力 %.1f / lock=%d）%s"),
			       ExecCamForcedDeg, ExecCamInput,
			       (LockTarget.IsValid() || ExecCamLockAtStart) ? 1 : 0,
			       ExecCamForcedDeg <= 2.f ? TEXT("✅ 0 = 強制注視なし（キルカメラ撤去の機械証明）")
			                               : TEXT("🔴 演出がカメラを回している — 未特定の強制注視が残存"));
		}
	}
	// 🔴 v62-8 §5: 王の降臨の注視（ピッチ + **ヨー**）。包絡は蓋の注視と同型（sin ではなく SmoothStep）。
	//   幾何から必要な仰角とヨー差を毎フレーム算出する = 王がどこに降りても框まる（定数で決め打ちしない）。
	float KingGazePitch = 0.f, KingGazeYaw = 0.f;
	if (KingGazeT > 0.f)
	{
		KingGazeT -= Dt;
		const float Total = V62KingGazeTotal();
		const float Env = V62K::KingGazeCamEnvSec;
		const float El = Total - KingGazeT;
		float K = 1.f;
		if (El < Env) { K = El / Env; }
		else if (KingGazeT < Env) { K = FMath::Max(0.f, KingGazeT / Env); }
		K = FMath::SmoothStep(0.f, 1.f, K);
		const FVector Me = GetActorLocation();
		const FVector D = KingGazeAtW - Me;
		const float HDist = FMath::Max(1.f, D.Size2D());
		// 必要仰角（カメラは見下ろし基底なので「加算する上向き量」として渡す）
		const float WantUpDeg = FMath::RadiansToDegrees(FMath::Atan2(FMath::Max(0.f, D.Z), HDist));
		KingGazePitch = FMath::Min(WantUpDeg, V62K::KingGazeCamPitchMax) * K;
		// ヨー差（最短回り）。背後へ大きく振り回さない（酔い対策 = 上限でクランプ）
		const float WantYaw = FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X));
		const float DeltaYaw = FMath::UnwindDegrees(WantYaw - (BaseYaw + LookYawOffset));
		KingGazeYaw = FMath::Clamp(DeltaYaw, -V62K::KingGazeCamYawMax, V62K::KingGazeCamYawMax) * K;
		// 🔴 「タイマが回った」ではなく「**王が画面を占めた**」を証拠にする（docs/56 類型B）。
		if (APlayerController* GPC = Cast<APlayerController>(GetController()))
		{
			int32 VX = 0, VY = 0;
			GPC->GetViewportSize(VX, VY);
			FVector2D C2(0.f, 0.f);
			// 🔴 見かけ径は **FOV から角半径**で求める（オフセット点の投影はカメラ平面近くで暴れ、
			//   実測で 0.00% と 107.67% を同時に出した = 計器が壊れる。[READ] と同じ式に揃える）
			FVector CamL2 = FVector::ZeroVector;
			FRotator CamR2 = FRotator::ZeroRotator;
			GPC->GetPlayerViewPoint(CamL2, CamR2);
			const float FovDeg2 = GPC->PlayerCameraManager
				? GPC->PlayerCameraManager->GetFOVAngle() : 90.f;
			const float HalfFov2 = FMath::DegreesToRadians(
				FMath::Clamp(FovDeg2, 10.f, 170.f) * 0.5f);
			const FVector To2 = KingGazeAtW - CamL2;
			const float Fwd2 = FVector::DotProduct(To2, CamR2.Vector());
			if (VX > 0 && VY > 0 && Fwd2 > 1.f && GPC->ProjectWorldLocationToScreen(KingGazeAtW, C2))
			{
				const float D2 = FMath::Max(1.f, To2.Size());
				const float R2 = FMath::Min(V62K::KingSpanM * 0.5f * M2CM, D2 * 0.99f);
				const float RPx = (FMath::Atan2(R2, D2) / HalfFov2) * (float(VX) * 0.5f);
				const float Pct = FMath::Min(100.f,
					PI * RPx * RPx / (float(VX) * float(VY)) * 100.f);
				const bool bOn = C2.X >= 0.f && C2.Y >= 0.f && C2.X <= float(VX) && C2.Y <= float(VY);
				if (bOn) { KingGazePeakPct = FMath::Max(KingGazePeakPct, Pct); }
			}
			// 🔴 合否は**画角の中心からのずれ（角度）**で取る。
			//   占有率を閾値にした初版は誤りだった: 降臨の開始時点で王は高度 180m・差し渡し 16m なので、
			//   **完璧に中央に框めても占有は ~0.4%** にしかならない（実測 0.26%）。
			//   「1.0% 以上」は幾何的に達成不能な閾値であり、演出の失敗ではなく**閾値の設計ミス**だった。
			//   演出の目的は「王を画面に入れて見せる」ことなので、**視線方向と王の方向の角度差**で測る。
			//   占有率は情報として併記する（距離の文脈）。
			const float AngErr = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(
				FVector::DotProduct(CamR2.Vector(), To2.GetSafeNormal()), -1.f, 1.f)));
			KingGazeMinErrDeg = FMath::Min(KingGazeMinErrDeg, AngErr);
			if (KingGazeT <= 0.f)
			{
				// 🔴 「外した」だけでなく**何が足りなかったか**を出す（クランプが原因なら即分かる）
				UE_LOG(LogTemp, Warning,
				       TEXT("[KING] 注視カメラ終了: 王の方向とのずれ 最小 %.1f°（閾 %.0f°）/ 画面占有 最大 %.2f%%"
				            "（距離の文脈・閾値にはしない）/ 必要仰角 %.0f°（上限 %.0f°%s）"
				            " / 必要ヨー差 %.0f°（上限 %.0f°%s）→ %s"
				            " — 仰角/ヨーは幾何から算出・操作非凍結・キャンセル可（docs/13 §18.9b）"),
				       KingGazeMinErrDeg, V62K::KingGazeCamErrDeg, KingGazePeakPct,
				       WantUpDeg, V62K::KingGazeCamPitchMax,
				       (WantUpDeg > V62K::KingGazeCamPitchMax) ? TEXT(" = 🔴 クランプで不足") : TEXT(""),
				       FMath::Abs(DeltaYaw), V62K::KingGazeCamYawMax,
				       (FMath::Abs(DeltaYaw) > V62K::KingGazeCamYawMax)
				           ? TEXT(" = 🔴 クランプで不足") : TEXT(""),
				       (KingGazeMinErrDeg <= V62K::KingGazeCamErrDeg)
				           ? TEXT("✅ 王を框めた")
				           : TEXT("🔴 框めていない = 演出が目的を達していない"));
			}
		}
	}
	const float Yaw = BaseYaw + LookYawOffset + KingGazeYaw + (bRearView ? 180.f : 0.f);
	// v25 撮影リグ: 天の扉（仰角 25〜43°）と目は**既定のほぼ水平カメラ（-1°）では画角外**。
	//    「実見できなかった」を実装の不在と取り違えないために、撮影時だけ見上げる。
	//    既定 -999 = 無効 = 実プレイ経路は完全に不変。
	// v36: リーンのピッチ・オフセット層（docs/37 §2。基底 = 候補ピッチ。リーンは加算のまま）
	// v38 §2: 基底 CAM_V10Pitch → PresetPitch（preset 0 は v10 と同値 = 既定は完全不変）
	// v51 §3: 蓋の注視（承認済み例外 = docs/13 §18.9）。sin 包絡で上方へパンして戻る。
	//   操作は奪わない（ヨー・走行は生きたまま）。マウス/R/T で即キャンセル（PollInputV2 側）
	// ══════ 🔴 v192 §3: 開始演出の注視カメラ（案A）— v192〜v194 は確認部屋だけ（許可制）══════
	//   自分の口は足元に開くので、通常のチェイスカメラでは画面の下端の外に出る
	//   （v189 実測: 投影 (800, **949**) / 画面 1600x900 = 49px 下）。
	//   → 演出の尺（9.8s）だけ**下向き**にパンして足元を框に入れる。
	//   作法は v51 §3（承認済み例外）と同型: sin 包絡・操作を奪わない。
	//   🔴 v195 §2（Ric 合格）: **本試合にも入る**（既定 `xgear.StartRiftCam 1` / 0 で陰性対照）。
	//   ⚠ 即キャンセルは**無い**（v192 の文は誤り）: 入力でのキャンセルは PollInput（旧経路）の
	//     bGazeCancel にしか無く、HandlingV2（製品）は PollInputV2 で早期 return する。
	//     RiftGazeT を縮める行はどこにも無い = 操作は受けるがカメラは尺いっぱい続く（v195 実測）。
	float RiftPitch = 0.f;
	if (RiftGazeT > 0.f)
	{
		RiftGazeT -= Dt;
		// 🔴 v194 §2: 総尺は**開始時に渡された値**を使う（2.2s 固定だと早く戻る）
		const float Total = FMath::Max(0.1f, RiftGazeTotal);
		const float El = Total - RiftGazeT;
		float K = 1.f;
		if (El < 0.5f) { K = El / 0.5f; }
		else if (RiftGazeT < 0.5f) { K = FMath::Max(0.f, RiftGazeT / 0.5f); }
		RiftPitch = -RiftGazePitchDeg * FMath::SmoothStep(0.f, 1.f, K);   // 負 = 見下ろす
	}
	float LidPitch = 0.f;
	if (LidGazeT > 0.f)
	{
		LidGazeT -= Dt;
		const float Total = V51LidGazeTotal();
		const float El = Total - LidGazeT;
		float K = 1.f;
		if (El < 0.6f) { K = El / 0.6f; }
		else if (LidGazeT < 0.6f) { K = FMath::Max(0.f, LidGazeT / 0.6f); }
		LidPitch = V51::LidGazePitch * FMath::SmoothStep(0.f, 1.f, K);
	}
	// 🔴 v62-4a [Q]7=(c)（Ric 裁定）: 王の刻のみカメラ仰角を許可（-65° 固定 → -65°〜-15°）。
	//   許可中はマウス Y で仰角を操作（累積）。不許可（帰還後）は -65° へ**補間**復帰（カット禁止）。
	//   降臨で強制変更はしない = 操作可能になるだけ。ヨー・走行・射線は不変。
	if (bBossElevAllowed)
	{
		if (APlayerController* BPC = Cast<APlayerController>(GetController()))
		{
			float bdx = 0.f, bdy = 0.f;
			BPC->GetInputMouseDelta(bdx, bdy);
			BossCamPitchOff = FMath::Clamp(BossCamPitchOff + (-bdy) * V62K::KingCamPitchSens,
			                               0.f, V62K::KingCamPitchMaxDeg);
		}
	}
	else if (BossCamPitchOff > 0.f)
	{
		BossCamPitchOff = FMath::Max(0.f, BossCamPitchOff - V62K::KingCamPitchReturnDps * Dt);
	}
	const float Pitch = (GXGearCamPitch > -900.f)
		? GXGearCamPitch
		: PresetPitch + LeanPitch + LidPitch + KingGazePitch + BossCamPitchOff
		  + ((HndThrottle < -0.1f && !bRearView) ? 4.f : 0.f) + RiftPitch;
	CamDbgRift = RiftPitch; CamDbgLid = LidPitch; CamDbgKing = KingGazePitch; CamDbgLift = PresetLift;
	// ドリフトバンクも CamV2 でのみ
	const float RollTgt = (bDyn && bHndDrifting) ? -HndSteer * CAM_DriftBankDeg : 0.f;
	CamRollSmooth = FMath::FInterpTo(CamRollSmooth, RollTgt, Dt, 5.f);
	SpringArm->SetWorldRotation(FRotator(Pitch, Yaw, CamRollSmooth));

	// 微振動（v9 演出）も CamV2 でのみ。OFF 時は SpringArm オフセットを確実にゼロへ
	const float SpNow = V.Size2D() / M2CM;
	if (ShakeTimer <= 0.f)   // 被弾シェイク（UpdatePresentation）優先 — 競合させない
	{
		// 🔴 Ric 2026-11-13（docs/80 §8.1）: 加速時のカメラの揺れは無し（全モード・画面酔い）。ここに在った PRISMFALL の「微振動（v9 演出）」
		//    = 速さ² に比例 1.6cm + 加速度（ブーストの立ち上がり）に比例 2.5cm・11Hz（CamV2 のとき）を外した（CFG も残さない）。
		//    被弾・執行などの出来事の揺れ（ShakeTimer・docs/67）は別の経路 = 触っていない
		SpringArm->SetRelativeLocation(FVector::ZeroVector);
	}
	PrevSpMps = SpNow;

	const float Sp = V.Size2D() / M2CM;
	float Target = FMath::Lerp(PresetFovMin, PresetFovMax, FMath::Clamp(Sp / VMaxEff(), 0.f, 1.f));   // v201: 幅は候補の表
	if (DashBoostT > 0.f)
	{
		Target += CAM_FovDash;
	}
	CamFov = FMath::FInterpTo(CamFov, Target, Dt, 6.f);
	Camera->SetFieldOfView(CamFov);
	// v10: ScreenLift = カメラ相対ピッチ（機体を画面下へ沈める。レンズシフトの等価）+ Burst ロール
	// v38 §2: 候補ごとに ScreenLift を組で再較正（上方視界を広げる候補は沈めを緩める）
	// 🔴 v201 §0 追記: エイムに付随するピッチ = カメラ相対（その場で上へ傾く）。
	//   ・TITLE / INSPECT（固定の候補）と xgear.CamPitch の上書き中は足さない（承認済みの構図・撮影リグを動かさない）
	//   ・王の刻の仰角（BossCamPitchOff = アーム側）とは**足さない** = 大きい方だけが効く（+35 と +50 が重なって真上を越えない）
	float AimEff = 0.f;
	if (!bShellCam && GXGearCamPitch <= -900.f)
	{
		AimEff = FMath::Max(0.f, AimPitchOff - BossCamPitchOff);
		AimEff = FMath::Min(AimEff, FMath::Max(0.f, CAM_ViewPitchMaxDeg - (Pitch + PresetLift)));
	}
	CamDbgAimEff = AimEff;
	Camera->SetRelativeRotation(
		FRotator(PresetLift + AimEff, 0.f, IsBursting() ? 2.f * SpinDir : 0.f));
}

// ---- 二種ボット検証（docs/25 §8d / F-2 仕上げで正典化） ----------------------------
// 教訓: ボット（理想ライン）合格 ≠ 実プレイヤー合格。b = 乱数変針ボット（蛇行・速度変動 =
// 人間入力の近似）を第二種として常備する。ノイズは APMode 2 と同じ sin ハッシュ = 決定論
static int32 GXGearBotNoise = 0;
static FAutoConsoleVariableRef CVarXGearBotNoise(
	TEXT("xgear.BotNoise"), GXGearBotNoise,
	TEXT("1 = human-approx bot noise (weave/speed wobble) on lap/tower pilots (docs/25 s8d)"));
static int32 GXGearBotRepeat = 1;
static FAutoConsoleVariableRef CVarXGearBotRepeat(
	TEXT("xgear.BotRepeat"), GXGearBotRepeat,
	TEXT("tower bot: repeat the climb N times (teleport back to start; 5 = acceptance 5/5)"));

// ══════ 🔴 v200 §3 計器: 画面の上の構図を毎秒 1 行で出す ══════
//   地平線 = 視点の水平前方・遠方点の射影。自機 = Body の描画バウンズの中心の射影と、全幅（メッシュの水平の最大差し渡し × 実スケール）を
//   視点の右方向へ置いた 2 点の射影。🔴 Body は見た目スピンで回るので、ワールド AABB の幅は回転で動く（差し渡しで測る）。
//   独立な 2 本目 = xgear.CamBodyBlinkSec の A-B で画素から測る（tools/xgear_cam_measure.py）。
void AXGearPawn::LogCamFrame() const
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !Camera || !SpringArm || !Body) { return; }
	int32 VX = 0, VY = 0;
	PC->GetViewportSize(VX, VY);
	if (VX <= 0 || VY <= 0) { return; }
	FVector CL = FVector::ZeroVector;
	FRotator CR = FRotator::ZeroRotator;
	PC->GetPlayerViewPoint(CL, CR);
	const float FovNow = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetFOVAngle() : CamFov;
	const FVector Flat = CR.Vector().GetSafeNormal2D();
	const FVector RightV = FRotator(0.f, CR.Yaw, 0.f).RotateVector(FVector::RightVector);
	FVector2D SH(-1.f, -1.f), SC(-1.f, -1.f), SL(-1.f, -1.f), SR(-1.f, -1.f), SF(-1.f, -1.f), SN(-1.f, -1.f);
	PC->ProjectWorldLocationToScreen(CL + Flat * 1.0e7, SH, false);
	const FVector C = bCamInstr0 ? CamInstrBody0 : Body->Bounds.Origin;   // 視点と同じ瞬間（前フレームの終わり）の位置
	float SpanM = 0.f;
	if (const UStaticMesh* SM = Body->GetStaticMesh())
	{
		const FVector Ext = SM->GetBounds().BoxExtent;
		SpanM = FMath::Max(Ext.X, Ext.Y) * Body->GetComponentScale().X * 2.f / M2CM;
	}
	const bool bC = PC->ProjectWorldLocationToScreen(C, SC, false);
	const float HalfCm = SpanM * 0.5f * M2CM;
	PC->ProjectWorldLocationToScreen(C - RightV * HalfCm, SL, false);
	PC->ProjectWorldLocationToScreen(C + RightV * HalfCm, SR, false);
	const bool bF = PC->ProjectWorldLocationToScreen(C + Flat * HalfCm, SF, false);
	const bool bN = PC->ProjectWorldLocationToScreen(C - Flat * HalfCm, SN, false);
	const FVector Me = bCamInstr0 ? CamInstrLoc0 : GetActorLocation();
	const float BackM = float(FVector::DotProduct(Me - CL, Flat)) / M2CM;
	const float UpM = float(CL.Z - Me.Z) / M2CM;
	const float OverBodyM = float(CL.Z - C.Z) / M2CM;
	const float VXf = float(VX), VYf = float(VY);
	float TopElevDeg = -999.f, D25M = -1.f;
	CamSkyReach(TopElevDeg, D25M);
	UE_LOG(LogTemp, Warning,
	       TEXT("[CAM] t=%.1f map=%s chase=%d preset=%d 段=%d ｜ arm=%.2fm 実距離=%.2fm 奥=%.2fm 上=%.2fm 機体上=%.2fm 衝突=%d"
	            " 高さ=%.2fm lag=%.2fs comp=%.2f(%.0fcm)"
	            " ｜ 腕=%.1f Lift=%.1f 視線=%.1f ｜ FOV=%.1f 幅域=%.0f-%.0f ｜ 速=%.2f vmax=%.2f idle=%d 実速=%.2f"
	            " ｜ 地平線=%.1f%% ｜ 幅=%.1f%% W=%.2fm 中心=(%.1f%%,%.1f%%) 上下=(%.1f%%,%.1f%%) IMM=%d"
	            " ｜ 上書き CamPitch=%.0f Rift=%.1f Lid=%.1f King=%.1f Boss=%.1f Lean=%.1f Rear=%d Lock=%d Vuln=%d"
	            " ｜ Aim=(%.0f%%,%.0f%%) 源=%d 追従=%.1f 目標=%.1f 上端=%.1f度 25m可視=%.1fm"),
	       GetWorld()->GetTimeSeconds(), *GetWorld()->GetMapName(), bHandlingV2 ? 1 : 0, CamDbgPreset, EvoStage,
	       SpringArm->TargetArmLength / M2CM, float(FVector::Dist(CL, Me)) / M2CM, BackM, UpM, OverBodyM,
	       SpringArm->IsCollisionFixApplied() ? 1 : 0,
	       CamDbgHeight, CamDbgLagSec, CamDbgLagComp, CamDbgCompCm,
	       SpringArm->GetComponentRotation().Pitch, CamDbgLift, CR.Pitch, FovNow, CamDbgFovMin, CamDbgFovMax,
	       GetVelocity().Size2D() / M2CM, VMaxEff(), bIdleFwdNow ? 1 : 0, CamRealSpMps,
	       SH.Y / VYf * 100.f,
	       FMath::Abs(SR.X - SL.X) / VXf * 100.f, SpanM,
	       bC ? SC.X / VXf * 100.f : -1.f, bC ? SC.Y / VYf * 100.f : -1.f,
	       bF ? SF.Y / VYf * 100.f : -1.f, bN ? SN.Y / VYf * 100.f : -1.f, IsImmune() ? 1 : 0,
	       GXGearCamPitch, CamDbgRift, CamDbgLid, CamDbgKing, BossCamPitchOff, LeanPitch, bRearView ? 1 : 0,
	       LockTarget.IsValid() ? 1 : 0, bVulnerable ? 1 : 0,
	       AimDbgXN * 100.f, AimDbgYN * 100.f, AimDbgSrc, CamDbgAimEff, AimPitchTgt, TopElevDeg, D25M);
}

// 🔴 v201 §0 追記の計器: 画面上端の仰角と、高さ 25m（CAP_ScoreLineM = 捕獲の得点線）の点が画面に入る最短距離。
//   距離は**射影の走査**で出す（自機の正面 d[m]・地面 +25m の点を 0.5m 刻みで射影し、画面内に入る最小の d）。
//   式（上端の仰角から割る）は道具の側で別に計算して突き合わせる（tools/xgear_cam_measure.py --aim）。
void AXGearPawn::CamSkyReach(float& OutTopElevDeg, float& OutD25M) const
{
	OutTopElevDeg = -999.f;
	OutD25M = -1.f;
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) { return; }
	int32 VX = 0, VY = 0;
	PC->GetViewportSize(VX, VY);
	if (VX <= 0 || VY <= 0) { return; }
	FVector WO = FVector::ZeroVector, WD = FVector::ForwardVector;
	if (PC->DeprojectScreenPositionToWorld(VX * 0.5f, 0.f, WO, WD))
	{
		OutTopElevDeg = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(float(WD.GetSafeNormal().Z), -1.f, 1.f)));
	}
	FVector CL = FVector::ZeroVector;
	FRotator CR = FRotator::ZeroRotator;
	PC->GetPlayerViewPoint(CL, CR);
	const FVector FwdH = FRotator(0.f, CR.Yaw, 0.f).Vector();
	const float GroundZ = float(GetActorLocation().Z) - (Capsule ? Capsule->GetScaledCapsuleHalfHeight() : 0.f) - HoverHeightM * M2CM;
	const FVector Base(GetActorLocation().X, GetActorLocation().Y, GroundZ + CAP_ScoreLineM * M2CM);
	for (float D = 2.f; D <= 150.f; D += 0.5f)
	{
		FVector2D S2(-1.f, -1.f);
		const FVector Pt = Base + FwdH * D * M2CM;
		if (FVector::DotProduct(Pt - CL, CR.Vector()) > 1.f
		    && PC->ProjectWorldLocationToScreen(Pt, S2, false)
		    && S2.Y >= 0.f && S2.Y <= float(VY) && S2.X >= 0.f && S2.X <= float(VX))
		{
			OutD25M = D;
			break;
		}
	}
}

// ══════ 🔴 v197 §1 census: 入室直後のカメラを名指しで測る（推測で直さない / docs/56 §5.21）══════
//   Ric 判定（v196 実走）: 縦切り V1 / v0 に入室すると「真上固定」のカメラになる。候補 3 つを**同じ 1 行**で測る:
//   (a) 旧マップの WorldSettings / カメラアクタが自前のカメラを持つ → カメラアクタ数・視点・WorldSettings の GameMode
//   (b) チェイスカメラ（UpdateCameraV2）の有効化 = HandlingV2 の自動判定が F1/Handling/F2 だけ ON → bHandlingV2
//   (c) 旧マップの Pawn が別クラスでカメラ部品を持たない → Pawn クラス・SpringArm / Camera の有無
void AXGearPawn::LogPracticeCamera(const TCHAR* Why) const
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	const float Pitch = SpringArm ? SpringArm->GetComponentRotation().Pitch : -999.f;
	const float ArmLen = SpringArm ? SpringArm->TargetArmLength / M2CM : -1.f;
	const float Dist = Camera ? FVector::Dist(Camera->GetComponentLocation(), GetActorLocation()) / M2CM : -1.f;
	const bool bPawnCtrl = SpringArm ? SpringArm->bUsePawnControlRotation : false;
	int32 NCamActors = 0;
	for (TActorIterator<ACameraActor> It(W); It; ++It) { ++NCamActors; }
	FString ViewTgt = TEXT("(PC 無し)");
	FString PawnCls = GetClass()->GetName();
	if (APlayerController* PC = W->GetFirstPlayerController())
	{
		AActor* VT = PC->GetViewTarget();
		ViewTgt = VT ? FString::Printf(TEXT("%s(%s)%s"), *VT->GetClass()->GetName(), *VT->GetName(),
		                               (VT == this) ? TEXT(" = 自機") : TEXT(" 🔴 自機でない"))
		             : TEXT("(無し)");
		if (PC->GetPawn()) { PawnCls = PC->GetPawn()->GetClass()->GetName(); }
	}
	FString WsGm = TEXT("(無し)");
	if (AWorldSettings* WS = W->GetWorldSettings())
	{
		WsGm = WS->DefaultGameMode ? WS->DefaultGameMode->GetName() : TEXT("(未設定)");
	}
	const AGameModeBase* GM = W->GetAuthGameMode();
	extern int32 GXGearPracStageSameCam;
	UE_LOG(LogTemp, Warning,
	       TEXT("[PRAC-CAM] %s ｜ map=%s ｜ カメラ pitch **%.1f°** / 自機との距離 **%.2fm**（アーム %.2fm）"
	            " ｜ (b) HandlingV2=%d（チェイスカメラ UpdateCameraV2 %s / 制御回転追従=%d / xgear.PracStageSameCam=%d）"
	            " ｜ (a) カメラアクタ %d 体 / 視点 = %s / WorldSettings の GameMode=%s（実 GameMode=%s）"
	            " ｜ (c) Pawn=%s（SpringArm=%s / Camera=%s）｜ CamPreset=%d"),
	       Why, *W->GetMapName(), Pitch, Dist, ArmLen,
	       bHandlingV2 ? 1 : 0,
	       bHandlingV2 ? TEXT("走る") : TEXT("🔴 走らない = 構築時の -65° / 9m 固定のまま"),
	       bPawnCtrl ? 1 : 0, GXGearPracStageSameCam,
	       NCamActors, *ViewTgt, *WsGm, GM ? *GM->GetClass()->GetName() : TEXT("(無し)"),
	       *PawnCls, SpringArm ? TEXT("有") : TEXT("🔴 無"), Camera ? TEXT("有") : TEXT("🔴 無"),
	       GXGearCamPreset);
}

float AXGearPawn::BotNoiseSteer(float BaseSteer) const
{
	if (!GXGearBotNoise)
	{
		return BaseSteer;
	}
	// 0.9s ごとに変わる蛇行 ±0.35 + 3.7s 周期の緩いうねり（決定論・乱数不使用）。
	// 人間近似の精緻化（登坂 5/5 実測）: 舵要求が高い区間ほど蛇行を減衰 =
	// 「直線では散漫・カーブでは集中する」。常時フル蛇行は狭レーンで人間より過酷だった
	const int32 Slot = int32(APt / 0.9f);
	const float H = FMath::Sin(Slot * 12.9898f) * 43758.5453f;
	const float Frac = FMath::Abs(H - FMath::FloorToFloat(H));
	const float Focus = 1.f - FMath::Min(1.f, FMath::Abs(BaseSteer) * 1.2f);
	const float Weave = ((Frac - 0.5f) * 0.7f + 0.25f * FMath::Sin(APt * (2.f * PI / 3.7f))) * Focus;
	return FMath::Clamp(BaseSteer + Weave, -1.f, 1.f);
}

float AXGearPawn::BotNoiseThrottle(float BaseThr) const
{
	if (!GXGearBotNoise)
	{
		return BaseThr;
	}
	const int32 Slot = int32(APt / 1.3f) + 17;
	const float H = FMath::Sin(Slot * 78.233f) * 12543.1234f;
	const float Frac = FMath::Abs(H - FMath::FloorToFloat(H));
	return FMath::Clamp(BaseThr * (0.6f + 0.4f * Frac), 0.f, 1.f);
}

void AXGearPawn::TriggerImpactShake(float Sec)
{
	ShakeTimer = FMath::Max(ShakeTimer, Sec);   // v10.1: Guardian 足音等の微振動（被弾シェイクを間借り）
}

// ---- F-2 塔登坂ボット（docs/25 §6e）: XG_TWRWP タグ + "I_<番号>" タグのマーカー列を追従 ----
void AXGearPawn::TowerBotPilot(float Dt)
{
	if (TwrIdx < 0)
	{
		TArray<TPair<int32, FVector>> Pts;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (!It->ActorHasTag(FName(TEXT("XG_TWRWP"))))
			{
				continue;
			}
			for (const FName& Tag : It->Tags)
			{
				const FString S = Tag.ToString();
				if (S.StartsWith(TEXT("I_")))
				{
					Pts.Emplace(FCString::Atoi(*S.Mid(2)), It->GetActorLocation());
				}
			}
		}
		Pts.Sort([](const TPair<int32, FVector>& A, const TPair<int32, FVector>& B)
		         { return A.Key < B.Key; });
		TwrPath.Reset();
		for (const TPair<int32, FVector>& P : Pts)
		{
			TwrPath.Add(P.Value);
		}
		TwrIdx = 0;
		TwrLastP = GetActorLocation();
		UE_LOG(LogTemp, Warning, TEXT("[TOWERBOT] 経路 %d 点で追従開始"), TwrPath.Num());
		if (TwrPath.Num() == 0)
		{
			bTwrDone = true;   // マーカー無しマップ: 何もしない（ログのみ）
		}
	}
	HndThrottle = 1.f;
	HndSteer = 0.f;
	bHndBrake = false;
	bBotSpinup = true;    // RPM 維持（g(RPMn) 低下で登坂中に失速しないため）
	bHndDrifting = false;
	if (bTwrDone || !TwrPath.IsValidIndex(TwrIdx))
	{
		HndThrottle = 0.f;
		return;
	}
	const FVector P = GetActorLocation();
	FVector T = TwrPath[TwrIdx];
	// 落下検知: 目標が 12m 以上頭上 = レーン外へ落ちた →
	// チェックポイント（wp0 = 回廊始点）へテレポートして再登坂（リグ機構。落下地点からの
	// 自走復帰は塔基部に刺さる実測 = 検証対象はレーンの登坂性そのもの）
	if (T.Z - P.Z > 12.f * M2CM)
	{
		UE_LOG(LogTemp, Warning, TEXT("[TOWERBOT] 落下検知 z=%.1fm → wp2 へ復帰し再登坂（試行 %d 継続）"),
		       P.Z / M2CM, TwrAttempt);
		TwrIdx = FMath::Min(4, TwrPath.Num() - 1);
		SetActorLocation(TwrPath[TwrIdx] + FVector(0, 0, 120.f), false, nullptr,
		                 ETeleportType::TeleportPhysics);
		if (Trail)
		{
			Trail->ResetTrail();
		}
		TwrLastP = GetActorLocation();
		return;
	}
	// 到達 = 水平 4.5m 未満 かつ 高低差 5m 未満（螺旋は上下に重なるため 2D 距離だけでは誤到達する。
	// 4.5m = 第5ラン実測: マーカーがレーン中心から僅かに外れても隣接 WP へ進めるマージン）
	if (FVector::Dist2D(P, T) / M2CM < 4.5f && FMath::Abs(P.Z - T.Z) / M2CM < 5.f)
	{
		++TwrIdx;
		if (TwrIdx % 10 == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[TOWERBOT] wp %d/%d z=%.1fm"),
			       TwrIdx, TwrPath.Num(), P.Z / M2CM);
		}
		if (TwrIdx >= TwrPath.Num())
		{
			UE_LOG(LogTemp, Warning, TEXT("[TOWERBOT] 経路終端到達 z=%.1fm — 登坂 %d/%d %s"),
			       P.Z / M2CM, TwrAttempt, FMath::Max(1, GXGearBotRepeat),
			       P.Z / M2CM > 45.f ? TEXT("OK") : TEXT("NG(高度不足)"));
			if (TwrAttempt < GXGearBotRepeat)
			{
				// 5/5 検収: 塔手前（wp2 = 進入路の出口）へ戻して再登坂（docs/25 §8d。
				// 初回は全進入路を走行済み — 検証対象のランプ+橋+螺旋は毎回フル走行）
				++TwrAttempt;
				TwrIdx = FMath::Min(4, TwrPath.Num() - 1);
				SetActorLocation(TwrPath[TwrIdx] + FVector(0, 0, 120.f), false, nullptr,
				                 ETeleportType::TeleportPhysics);
				if (Trail)
				{
					Trail->ResetTrail();
				}
				TwrLastP = GetActorLocation();
				return;
			}
			bTwrDone = true;
			return;
		}
	}
	const float DY = FMath::FindDeltaAngleDegrees(
		GetActorRotation().Yaw, (TwrPath[TwrIdx] - P).GetSafeNormal2D().Rotation().Yaw);
	// 速度ガバナ（第4ラン実測: 全速は上部の細い巻き r≈10〜12m で外縁へ膨らみ落下する）:
	// 螺旋区間（橋以降）は 0.55、舵角が大きい間は 0.35。進入路は従来どおり。
	// 乱数変針（xgear.BotNoise = 人間近似 b）は舵・スロットル両方に重畳（docs/25 §8d）
	const bool bOnSpiral = TwrIdx > 8;
	HndSteer = BotNoiseSteer(FMath::Clamp(DY / 30.f, -1.f, 1.f));
	HndThrottle = BotNoiseThrottle(
		bOnSpiral ? (FMath::Abs(DY) > 25.f ? 0.35f : 0.55f)
		          : (FMath::Abs(DY) > 35.f ? 0.4f : 1.f));
	// スタック検出: 3 秒で移動 1m 未満なら報告（段差・不連続の機械判定 = docs/25 §6c）
	TwrLogT += Dt;
	if (TwrLogT > 3.f)
	{
		const float Moved = FVector::Dist(P, TwrLastP) / M2CM;
		if (Moved < 1.f)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[TOWERBOT] STUCK wp %d/%d 手前 (%.0f, %.0f) z=%.1fm（3s で %.2fm）"),
			       TwrIdx, TwrPath.Num(), P.X / M2CM, P.Y / M2CM, P.Z / M2CM, Moved);
		}
		TwrLastP = P;
		TwrLogT = 0.f;
	}
}

// ---- F-2 ラップボット（docs/25 §8）: XG_LAPWP マーカー列を周回。走行面検品の第二段判定 ----
void AXGearPawn::LapBotPilot(float Dt)
{
	if (LapIdx < 0)
	{
		TArray<TPair<int32, FVector>> Pts;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (!It->ActorHasTag(FName(TEXT("XG_LAPWP"))))
			{
				continue;
			}
			for (const FName& Tag : It->Tags)
			{
				const FString S = Tag.ToString();
				if (S.StartsWith(TEXT("I_")))
				{
					Pts.Emplace(FCString::Atoi(*S.Mid(2)), It->GetActorLocation());
				}
			}
		}
		Pts.Sort([](const TPair<int32, FVector>& A, const TPair<int32, FVector>& B)
		         { return A.Key < B.Key; });
		LapPath.Reset();
		for (const TPair<int32, FVector>& P : Pts)
		{
			LapPath.Add(P.Value);
		}
		// 開始 = 現在地に最も近い WP（スポーンリングの方位に依存しない）
		float Bd = 1e18f;
		for (int32 i = 0; i < LapPath.Num(); ++i)
		{
			const float D = FVector::DistSquared2D(LapPath[i], GetActorLocation());
			if (D < Bd)
			{
				Bd = D;
				LapIdx = i;
			}
		}
		LapStartIdx = LapIdx;
		LapT0 = FPlatformTime::Seconds();
		LapLastP = GetActorLocation();
		UE_LOG(LogTemp, Warning, TEXT("[LAPBOT] 周回 %d 点で開始（start wp %d）"),
		       LapPath.Num(), LapStartIdx);
		if (LapPath.Num() < 3)
		{
			LapIdx = INDEX_NONE;
			return;
		}
	}
	HndThrottle = 1.f;
	HndSteer = 0.f;
	bHndBrake = false;
	bBotSpinup = true;
	bHndDrifting = false;
	if (!LapPath.IsValidIndex(LapIdx))
	{
		HndThrottle = 0.f;
		return;
	}
	const FVector P = GetActorLocation();
	const FVector T = LapPath[LapIdx];
	// 到達 = 水平 12m（周回 WP 間隔 ~50m。高低差は不問 = バンク/緩勾配を許容）
	if (FVector::Dist2D(P, T) / M2CM < 12.f)
	{
		LapIdx = (LapIdx + 1) % LapPath.Num();
		if (LapIdx == LapStartIdx)
		{
			++LapCount;
			const double Now = FPlatformTime::Seconds();
			UE_LOG(LogTemp, Warning,
			       TEXT("[LAPBOT] lap %d 完走 %.1fs（スタック %d 回 / 視認回避 %d 回 / 前照灯 %s）"),
			       LapCount, float(Now - LapT0), LapStuck, LapAvoid,
			       XGearHeadlightOn() ? TEXT("ON") : TEXT("OFF"));
			LapT0 = Now;
			LapStuck = 0;
			LapAvoid = 0;
		}
	}
	const float DY = FMath::FindDeltaAngleDegrees(
		GetActorRotation().Yaw, (LapPath[LapIdx] - P).GetSafeNormal2D().Rotation().Yaw);
	// 乱数変針（xgear.BotNoise = 人間近似 b。docs/25 §8d 二種ボット検証）
	HndSteer = BotNoiseSteer(FMath::Clamp(DY / 30.f, -1.f, 1.f));
	HndThrottle = BotNoiseThrottle(FMath::Abs(DY) > 50.f ? 0.5f : 1.f);
	// v10 タスク2 検収リグ = ボットに「視覚」: 視認距離 = 前照灯 ON 60m / OFF 15m。
	// 見えた障害物だけ回避 → 前照灯の効果が衝突数・回避数の差として計測できる
	LapAvoidCd -= Dt;
	{
		const float VisM = (XGearHeadlightOn() ? HL_RangeM * 0.75f : 15.f)
			* BlindMul();   // v27 TURF BLIND: 視認距離 ×mul（docs/31 §2 の表 = v10 視認イベントを再利用）
		FHitResult VisHit;
		FCollisionQueryParams VP(SCENE_QUERY_STAT(BotVis), false, this);
		const FVector F = GetActorForwardVector().GetSafeNormal2D();
		const FVector Eye = P + FVector(0, 0, 60.f);
		if (GetWorld()->LineTraceSingleByChannel(VisHit, Eye, Eye + F * VisM * M2CM,
		                                         ECC_Visibility, VP)
		    && VisHit.GetActor()
		    && !VisHit.GetActor()->ActorHasTag(FName(TEXT("XG_DECK"))))
		{
			const float Side =
				FVector::DotProduct(GetActorRightVector(), VisHit.Normal) >= 0 ? 1.f : -1.f;
			HndSteer = FMath::Clamp(HndSteer + Side * 0.7f, -1.f, 1.f);
			HndThrottle *= 0.6f;
			if (LapAvoidCd <= 0.f)
			{
				++LapAvoid;
				LapAvoidCd = 2.f;
			}
		}
	}
	// スタック検出: 3 秒で移動 2m 未満（= 凹凸/構造物による膠着。docs/25 §8 判定の本体）
	LapLogT += Dt;
	if (LapLogT > 3.f)
	{
		const float Moved = FVector::Dist(P, LapLastP) / M2CM;
		if (Moved < 2.f)
		{
			++LapStuck;
			UE_LOG(LogTemp, Warning,
			       TEXT("[LAPBOT] STUCK wp %d 手前 (%.0f, %.0f) z=%.1fm（3s で %.2fm）"),
			       LapIdx, P.X / M2CM, P.Y / M2CM, P.Z / M2CM, Moved);
		}
		LapLastP = P;
		LapLogT = 0.f;
	}
}

// ---- v7.0 A-3: 無人スモーク/ベンチ用スクリプト入力 --------------------------------
void AXGearPawn::AutoPilot(float Dt)
{
	if (!bHandlingV2)
	{
		bHandlingV2 = true;
		UE_LOG(LogTemp, Warning, TEXT("[HND] AutoPilot が HandlingV2 を有効化"));
	}
	APt += Dt;
	// v49 §2b.2 脱出可能性リグ: 指定方向へ全速直進 + ブースト（GameMode の [NEST-ESCAPE] が設定）
	if (RigDriveT > 0.f)
	{
		RigDriveT -= Dt;
		HndThrottle = 1.f;
		bHndBrake = false;
		bBotSpinup = false;
		bHndDrifting = false;
		bBoostToggle = true;
		const float DY = FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw,
		                                              RigDriveDir.Rotation().Yaw);
		HndSteer = FMath::Clamp(DY / 30.f, -1.f, 1.f);
		return;
	}
	// F-2 タスク3: 塔登坂実証（docs/25 §6e。マップに焼かれた XG_TWRWP マーカー列を追従）
	if (GXGearAPMode == 3)
	{
		TowerBotPilot(Dt);
		return;
	}
	// F-2 走行面検品: ラップ実走（docs/25 §8。XG_LAPWP マーカー列を周回・完走/スタックを機械判定）
	if (GXGearAPMode == 4)
	{
		LapBotPilot(Dt);
		return;
	}
	// v9 タスク2: 命中率実測モード（1=直進 / 2=変針）。座標・時間から決定論に操舵（乱数不使用）
	if (GXGearAPMode == 1 || GXGearAPMode == 2)
	{
		HndThrottle = 1.f;
		bHndBrake = false;
		bBotSpinup = false;
		bHndDrifting = false;
		HndSteer = 0.f;
		if (GXGearAPMode == 2)
		{
			// 0.7s ごとに −1/0/+1 を切替（sin 由来の決定論。予測 0.9s を跨ぐ変針周期）
			const int32 Slot = int32(APt / 0.7f);
			const float H = FMath::Sin(Slot * 12.9898f) * 43758.5453f;
			HndSteer = float(int32(FMath::Abs(H - FMath::FloorToFloat(H)) * 3.f) - 1);
		}
		// 外周へ出すぎたら中心へ向け直す（管轄を横切り続ける = Guardian と会い続ける）
		if (GetActorLocation().Size2D() / M2CM > 185.f)
		{
			const float ToC = (-GetActorLocation()).GetSafeNormal2D().Rotation().Yaw;
			const float DY = FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, ToC);
			HndSteer = FMath::Clamp(DY / 40.f, -1.f, 1.f);
		}
		return;
	}
	const float T = FMath::Fmod(APt, 32.f);
	const float Sp = GetVelocity().Size2D() / M2CM;
	HndThrottle = 1.f;
	HndSteer = 0.f;
	bHndBrake = false;
	bBotSpinup = false;
	bHndDrifting = false;

	if (T < 6.f)
	{
		// 直進: 0→実効最高速の計測。v_tgt = vmax·g(RPMn)（docs/18 §2.1）なので、
		// 0.99·vmax は巡航 RPMn（g≈0.75）では構造的に届かない — 実効目標を基準にする
		if (GXGearHndBench)
		{
			const float VG = VMaxEff() * FMath::Pow(FMath::Clamp(EffRpm(), 0.f, HND_BurstCap), HND_Gamma);
			if (BenchT0 < -1.5f)
			{
			}
			else if (BenchT0 < 0.f && Sp < 0.3f)
			{
				BenchT0 = APt;
			}
			else if (BenchT0 >= 0.f && VG > 1.f && Sp >= 0.95f * VG)
			{
				UE_LOG(LogTemp, Log, TEXT("[BENCH] accel_time=%.2f expect=%.2f vmax=%.2f"),
				       APt - BenchT0, VG / AAccEff(), VG);
				BenchT0 = -2.f;   // 計測済み
			}
		}
	}
	else if (T < 9.f)
	{
		HndSteer = 1.f;   // 定常旋回（半径 = v/ω）
		if (GXGearHndBench && T > 8.5f)
		{
			const float OmegaRad = FMath::DegreesToRadians(
				Omega0Eff() * (1.f - HND_KV * FMath::Min(Sp / VMaxEff(), 1.f)));
			UE_LOG(LogTemp, Log, TEXT("[BENCH] turn_v=%.2f omega=%.1fdeg/s radius=%.2f"),
			       Sp, FMath::RadiansToDegrees(OmegaRad), OmegaRad > 0.01f ? Sp / OmegaRad : -1.f);
		}
	}
	else if (T < 10.f)
	{
		if (DashCDT <= 0.f && Energy >= DashEnergyCost)
		{
			SpendEnergy(DashEnergyCost);
			++GXGearHndDashCount;
			DashCDT = HND_DashCD;
			DashBoostT = HND_DashDur;
			LastDashStartT = GetWorld()->GetTimeSeconds();   // v27 [DASH] 判定用
			AddRpm(-HND_DashRpm);
			UE_LOG(LogTemp, Log, TEXT("[HND] AutoPilot Dash v0=%.1f"), Sp);
			if (GXGearHndBench)
			{
				UE_LOG(LogTemp, Log, TEXT("[BENCH] dash_v0=%.2f"), Sp);
			}
		}
	}
	else if (T < 13.f)
	{
		bBotSpinup = true;   // チャージ
	}
	else if (T < 14.f)
	{
		TryBurst();
	}
	else if (T < 18.f)
	{
		HndSteer = -0.6f;
	}
	else if (T < 22.f)
	{
		bHndBrake = true;
		HndSteer = 1.f;
		bHndDrifting = Sp > 0.5f * VMaxEff();
		if (bHndDrifting)
		{
			DriftHoldT += Dt;
		}
	}
	// 22〜32: 直進（壁コースでは壁反発/研ぎが [BENCH] bounce/grind 行を出す。
	// dash_v1 は Movement 側がブースト終了フレームで 1 回だけ出す = ここでは出さない）
}

void AXGearPawn::SetChasedByWarden(AActor* Warden, bool bChased)
{
	if (bChased)
	{
		ChasingWardens.Add(Warden);
	}
	else
	{
		ChasingWardens.Remove(Warden);
	}
	ChasingWardens.Remove(nullptr);
	bChasedByWarden = ChasingWardens.Num() > 0;
}

// ---- 縦切り V1: バイタル / 執行 / 拾得（docs/15） --------------------------------

void AXGearPawn::UpdateVitals(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.UpdateVitals");
	ImmunityTimer = FMath::Max(0.f, ImmunityTimer - Dt);
	CombatRegenTimer = FMath::Max(0.f, CombatRegenTimer - Dt);

	// HP 自然回復（§2b.4: Guardian 非 aggro かつ被弾から combat_regen_delay 経過時のみ）
	if (CombatRegenTimer <= 0.f && !bChasedByWarden)
	{
		HP = FMath::Min(HpMax, HP + StallRecoveryRate * HpMax * Dt);
	}

	// VULNERABLE FSM（§2b.1。EVO_01 = Tier1 → 閾値は緩和方向へ 0.35-0.05=0.30）
	// 🔴 a′ 導入（Ric 裁定 2026-08-16 / F-1 必須前提・テンポ課題 T-3 の先送り取り消し）:
	// floor（HPn 0.10）到達中は Tier 緩和を外す（実効 0.35）。floor の Cruise_eff 0.322 が
	// 0.30 を上回り「床で耐えれば構造的に失速不能」だった穴を、既存の grace・予告体系のまま塞ぐ。
	// ⚠ VSlice にも同時に効く（docs/15 §8 T-3 に記録）。
	const bool bAtFloor = HP <= HpMax * PvpDamageFloor + 1.f;
	const float Threshold = bAtFloor ? SentinelAggroThreshold
	                                 : (SentinelAggroThreshold - SentinelTierBonus);
	if (RPMn < Threshold)
	{
		BelowThrTime += Dt;
		AboveThrTime = 0.f;
		if (!bVulnerable && BelowThrTime >= SentinelGraceSec && !IsImmune())
		{
			bVulnerable = true;
			VulnStartT = GetWorld()->GetTimeSeconds();
			AwardStallCredit();   // v14 D-2: 直前の Clash 加害者へ「失速させた」帰属加点
			// [LOOP] はプレイヤーの計測。追尾機（bot pawn）の失速は記録しない（L-2 汚染防止）
			if (AXGearVSGameMode* GM = AXGearVSGameMode::Get(GetWorld()); GM && IsPlayerControlled())
			{
				GM->RecordEvent(TEXT("VULN_ENTER"));
			}
		}
	}
	else
	{
		AboveThrTime += Dt;
		BelowThrTime = 0.f;
		if (bVulnerable && AboveThrTime >= SentinelDeaggroSec)
		{
			bVulnerable = false;
			// v32 §5: 失速から生きて回復した = この失速の仇候補は無効（帰属はエピソード限り。
			//   古い Clash が後の自滅執行の仇に化ける誤帰属をここで断つ）
			LastStallerPawn = nullptr;
			if (AXGearVSGameMode* GM = AXGearVSGameMode::Get(GetWorld()); GM && IsPlayerControlled())
			{
				GM->RecordVulnEnd(false, GetWorld()->GetTimeSeconds() - VulnStartT);   // 逃走成功
			}
		}
	}
}

void AXGearPawn::TakeClashDamage(float HpAmount)
{
	if (!bVSMode || IsImmune() || bDying)
	{
		UE_LOG(LogTemp, Log, TEXT("[DMG] 適用スキップ actor=%s (bVSMode=%s immune=%s)"),
		       *GetName(), bVSMode ? TEXT("true") : TEXT("false"), IsImmune() ? TEXT("true") : TEXT("false"));
		return;
	}
	// 挟撃 cooldown 案A（並行整備 1-2 / 既定 0 = 無効）: 直前被弾から窓内の後続ダメージを減衰
	float Applied = HpAmount;
	if (GlobalHitCooldownSec > 0.f && GlobalHitTimer > 0.f)
	{
		Applied *= GlobalHitDamageMult;
		UE_LOG(LogTemp, Log, TEXT("[DMG] 挟撃減衰 ×%.2f（グローバル cooldown 残 %.2fs）"),
		       GlobalHitDamageMult, GlobalHitTimer);
	}
	GlobalHitTimer = GlobalHitCooldownSec;

	const float Before = HP;
	// pvp_damage_floor（I-5）: クラッシュだけでは HP 0 に到達しない。0 への経路は執行のみ
	HP = FMath::Max(HpMax * PvpDamageFloor, HP - Applied);
	CombatRegenTimer = CombatRegenDelaySec;
	// 段階ログ④: 適用 + 読み戻し（検収条件: ダミー1接触で HP が実際に減る）
	UE_LOG(LogTemp, Log, TEXT("[DMG] 適用 actor=%s dmg=%.0f HP %.0f → %.0f"),
	       *GetName(), Applied, Before, HP);

	// B-1/B-2: 被弾の伝達（プレイヤーのみ）: 画面端赤フラッシュ + 微小カメラ揺れ
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->StartCameraFade(DamageFlashAlpha, 0.f, DamageFlashSec,
			                                         FLinearColor::Red, false, false);
		}
		ShakeTimer = DamageShakeSec;
	}
	// A-3 予備ノブ: 被ヒット直後のノックバック免疫（既定 0 = 無効）
	KbImmuneTimer = KnockbackImmunitySec;
}

// 🔴 v188 §1（docs/72 §3.2）: **死の経路の census は「由来つき」でしか成立しない。**
//   旧 ExecuteKill は呼び出し元を知らず、Executor は Luna/リグ/GameMode が揃って nullptr。
//   = 「ルナ由来 0 件」を主張しようとすると nullptr を全部まとめて数える**合算**になる
//     （docs/56 類型 C）。→ 呼び出し元 13 箇所に由来タグを持たせ、種別ごとに数える。
TMap<FString, int32> AXGearPawn::DeathTally;

void AXGearPawn::ExecuteKill(AActor* Executor, const TCHAR* Why)
{
	if (!bVSMode || IsImmune() || bDying)
	{
		return;
	}
	// 🔴 由来ごとの実数（種別を混ぜない）。免疫/死亡中の空振りは数えない = 起きた執行だけ。
	++DeathTally.FindOrAdd(FString(Why ? Why : TEXT("未分類")));
	// 🔴 v25「ミイラ取りがミイラになる」: **執行が起きた地点にオーブが落ちる**。
	//    Guardian の執行も王（柱）の執行も**この 1 箇所を通る**ので、経路を増やさずに済む。
	//    大物ほど大きな餌（evo 段階に比例）= 蟲毒的。
	if (AXGearF1GameMode* F1D = AXGearF1GameMode::Get(GetWorld()))
	{
		// 🔴 v71 / docs/62 §1.1: 落ちる種別は**執行者の装備**（抽選は廃止）。
		//   執行者が Pawn でない（王・Guardian）場合は初期装備 4WayGun を落とす。
		// 🔴 v77 / docs/63 §2.3: 執行されると**現在 pt の半分**を死体オーブとして落とす。
		//   溜め込みは逆転の芽であると同時に**奪われる危険**（§4b）。
		//   落とす量は既存の粒投下へ上乗せする（経路を増やさない）。
		const float DroppedPt = KsDropOnExecuted();
		const AXGearPawn* ExecP = Cast<AXGearPawn>(Executor);
		F1D->DropOrbsAt(GetActorLocation(), EvoStage,
		                Executor ? *Executor->GetName() : TEXT("不明"),
		                ExecP ? ExecP->EffectiveKs() : static_cast<EXGearKsKind>(0));
	}
	AXGearVSGameMode* GM = AXGearVSGameMode::Get(GetWorld());
	if (GM)
	{
		if (bVulnerable)
		{
			GM->RecordVulnEnd(true, GetWorld()->GetTimeSeconds() - VulnStartT);
		}
		else
		{
			// 設計変更2（GuardianOneShot）: 非失速の一撃執行。VULNERABLE 継続秒の分布（L-7）を
			// 汚さないよう dur なしの EXECUTION として計上する
			GM->RecordEvent(TEXT("EXECUTION"));
		}
	}

	// drop 読み替え（docs/15 §3 承認済み）: コア・シャード ×(進化段階+1) を散布
	const int32 K = SliceEvolutionStage + 1;
	for (int32 i = 0; i < K; ++i)
	{
		const float Ang = 2.f * PI * i / K;
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AXGearPickup* Shard = GetWorld()->SpawnActor<AXGearPickup>(
			AXGearPickup::StaticClass(),
			GetActorLocation() + FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.f) * 250.f,
			FRotator::ZeroRotator, SP);
		if (Shard)
		{
			Shard->bShard = true;
		}
	}

	{
		++ExecutedN;                         // v15 検収カウンタ（計測のみ）
		if (bVulnerable)
		{
			++ExecutedWhileVuln;
		}
		const float Before = Score;
		Score *= (1.f - DeathScoreLoss);     // death_score_loss 0.40（不変 / docs/15 §3）
		ScoreLost += (Before - Score);
		UE_LOG(LogTemp, Warning, TEXT("[SCORE] %s 執行 −%.0f%%（%.0f → %.0f）"),
		       *GetName(), DeathScoreLoss * 100.f, Before, Score);
	}
	OnExecutedEvo(TEXT("執行"));         // v197 §2: 規則 a/b/c（xgear.EvoGaugeOn 0 なら v12 の ResetEvolution = 段 1）
	// v32 §5 リベンジ: 執行に至った失速の起点 Clash の相手を仇として保存（docs/32 §5）。
	//   Guardian/王のみの執行（Clash 起点なし）は LastStallerPawn が空 = マークなし（仕様）。
	//   マーク窓はリスポーン後に FinishRespawn が開く。
	if (XGearV32Enabled() && LastStallerPawn && LastStallerPawn != this && !LastStallerPawn->IsDying())
	{
		RevengeTarget = LastStallerPawn;
		RevengeUntil = -1e9f;   // まだ開かない
		UE_LOG(LogTemp, Log, TEXT("[REVENGE] %s の仇を記録: %s（復帰後 %.0fs マーク）"),
		       *GetName(), *LastStallerPawn->GetName(), REV_Sec);
	}
	else
	{
		RevengeTarget = nullptr;
	}
	LastStallerPawn = nullptr;
	// v32 §3: 執行された賞金首の陥落は GameMode（TickBounty）が検知して解除する
	bVulnerable = false;
	BelowThrTime = AboveThrTime = 0.f;

	// B-3（最重要）: 即時リスポーンをやめ、執行確認時間へ（カメラは自機の破壊を見る）
	bDying = true;
	bExecHidden = false;
	ExecCamLogTimer = 0.f;
	DyingTimer = ExecutionConfirmSec;
	Movement->Velocity = FVector::ZeroVector;
	ShakeTimer = DamageShakeSec * 3.f;   // 執行の一撃は大きく揺らす
	NotifyClashResult(TEXT("EXECUTED"));
	UE_LOG(LogTemp, Warning, TEXT("[B3] 執行確認開始 %.1fs（要素③④はこの後に段階ログで発火）"), ExecutionConfirmSec);

	// v8 G-4: 結晶片の雲（docs/21 §3e の3段。色 = 被執行者の陣営色）。
	// 設計変更2 の前提 (a) の実体 — 発火は [B3] 要素⑥として機械証明する
	const bool bPlayer = Cast<APlayerController>(GetController()) != nullptr;
	const FLinearColor ShardCol = bPlayer ? FLinearColor(0.25f, 0.55f, 2.0f)
	                                      : FLinearColor(2.0f, 0.28f, 0.22f);
	if (AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(), ShardCol,
	                                 FMath::Max(1.f, EvolutionScale)))
	{
		UE_LOG(LogTemp, Warning, TEXT("[B3] 要素⑥発火: 結晶片バースト（%d 片 / %.1fs 滞留）"),
		       VIS_ShardCount, VIS_ShardLifeSec);
	}
	// 🔴 v44 §1（Ric 裁定）: v8 G-5 のキルカメラ（他者執行 → プレイヤーのカメラを執行位置へ 2.0s 強制旋回）は
	//   **完全撤去**。執行の告知は世界側の光（閃光 + 白柱）が担い、カメラは触らない。
	//   経緯 = docs/13 §18（v8 で動画 9〜11.5s「敵の死を見る」の再現として導入 → v43 実走で
	//   「デスボックス出現時にカメラが勝手に向く」= 操作の主権侵害として Ric が禁止）。
	//   代わりに §1 検証: 執行 ±1s のカメラ挙動を機械記録（[CAM-EXEC] = 強制回転 0 の証明）。
	if (!bPlayer)
	{
		if (APlayerController* PC0 = GetWorld()->GetFirstPlayerController())
		{
			if (AXGearPawn* Viewer = Cast<AXGearPawn>(PC0->GetPawn()))
			{
				Viewer->BeginExecCamAudit(GetActorLocation());
			}
		}
	}
}

void AXGearPawn::FinishRespawn()
{
	UE_LOG(LogTemp, Warning, TEXT("[B3] 要素⑤発火: 黒フェード → respawn（明転 0.6s）"));
	// 🔴 v40 §3: リスポーンで**選んだ機体**を適用（無選択 = PendingProfileIdx は前回のまま = 前回機体）。
	//   ApplyProfile が evo/ネット Lv をリセット = 性能持ち越しなし（§3c）
	ApplyProfile(PendingProfileIdx, TEXT("リスポーン選択"));
	bDying = false;
	SpawnedAtT = GetWorld()->GetTimeSeconds();   // v197 §1b [STALL]: 復帰直後は測らない
	// 🔴 v48.1（不具合54 恒久規約）: リスポーン完了 = **ゲームビューポートへキーボードフォーカスを返す**。
	//   根治は widget 側の focusable=false だが、将来の UI 追加で同型が再発しないよう
	//   「復帰時にフォーカスを返す」を構造で保証する（docs/13 §21）。
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
	if (APlayerController* RPC = Cast<APlayerController>(GetController()))
	{
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
		RPC->SetInputMode(Mode);
	}
	// v48.2: 阻害フラグの持ち越しを構造的に封鎖（FLIP/MASH 中に執行された場合の残留 = 容疑 d）
	FlipT = 0.f;
	MashStunT = 0.f;
	MashPushT = 0.f;
	// v49 §1: リスポーンのテレポートを [STEP] が急減速と誤認しない（前値残骸の破棄）
	StepPrevSp = 0.f;
	StepWinSp = -1.f;
	RespawnAssertAt = GetWorld()->GetTimeSeconds() + 1.5;   // 毎リスポーン前提検査の予約
	UE_LOG(LogTemp, Warning,
	       TEXT("[FEAT] リスポーン入力復帰 v48.1: VP フォーカス返還 + InputMode 再設定（不具合54 恒久ゲート）"));
	SetBodyBaseZ(-SweepRadiusM() * M2CM + 0.35f * M2CM * 0.5f);
	HP = HpMax;
	Energy = EnergyMax;
	RPMn = CruiseEff();                  // §2b.4: Cruise_eff 以上で復帰（失速状態でスポーンさせない）
	ImmunityTimer = SpawnImmunitySec;
	SpawnAgeT0 = GetWorld()->GetTimeSeconds();   // v34 §5: 年齢フィルタの基準（リスポーンで更新）
	Movement->Velocity = FVector::ZeroVector;
	Body->SetHiddenInGame(false);
	BladeMarker->SetHiddenInGame(false);
	// v9.2 不具合18-2: リスポーンも非干渉スポーンリングから（F-1 以外は従来の SpawnLocation）
	FVector RespawnLoc = SpawnLocation;
	if (AXGearF1GameMode* F1r = AXGearF1GameMode::Get(GetWorld()))
	{
		RespawnLoc = F1r->PickSpawnPoint();
	}
	SetActorLocation(RespawnLoc, false, nullptr, ETeleportType::TeleportPhysics);
	SnapToGroundTop(TEXT("respawn"));   // v9.1 不具合18: 接地確定 + セーフティ（v9.2 デッキ限定）
	if (APlayerController* PC = Cast<APlayerController>(GetController()); PC && PC->PlayerCameraManager)
	{
		// 復帰時はフェードを解いて明転（B-3 の締め）
		PC->PlayerCameraManager->StopCameraFade();
		PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.6f, FLinearColor::Black, false, false);
		bFadeActive = false;
	}
	NotifyClashResult(TEXT("RESPAWN (immunity 5s)"));
	// v32 §5: 復帰と同時に仇のマーク窓を開く（表示 = TickRevengeRing がローカル分だけ描く =
	//   「自分にしか見えない」の実装形。徘徊機体は PickRival の重み優遇で同じ悔しさを持つ）
	if (XGearV32Enabled() && RevengeTarget.IsValid())
	{
		RevengeUntil = GetWorld()->GetTimeSeconds() + REV_Sec;
		UE_LOG(LogTemp, Warning,
		       TEXT("[REVENGE] %s 復帰 — 仇 %s を %.0fs マーク（赤い細環 / 本人にのみ可視）"),
		       *GetName(), *RevengeTarget->GetName(), REV_Sec);
	}
	if (AXGearVSGameMode* GM = AXGearVSGameMode::Get(GetWorld()))
	{
		GM->RecordEvent(TEXT("RESPAWN"));
	}
	// v9 タスク5: リスポーンごとに機体ローテーション（GM 系 6 キー巡回 — テスト効率 + 機体選択の前段）
	// ══════ 🔴 v182 §1: **respawn で段が保たれるか**を両側で測る ══════
	//   v181 で名指しした上書き（ApplyProfile / respawn → SetGearModel）は
	//   INSPECT の中でしか処置していない。試合で執行 → respawn すると
	//   進化が戻る可能性がある。EVO は製品機能なので、ここで測る。
	const int32 EvoBefore = EvoStage;
	const FString MeshBefore = ShownMeshName();
	const bool bEvoBefore = bEvoModelActive;
	if (Cast<APlayerController>(GetController()))
	{
		if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
		{
			SetGearModel(F1->NextGearKey());
		}
	}
	{
		const FString MeshAfter = ShownMeshName();
		// 🔴 両側:
		//   ① 段が保たれたか（EvoStage が変わっていない）
		//   ② **画面のメッシュ**が段に対応するものか（段だけ残って絵が既定へ戻る = §1i の家族）
		const bool bStageKept = (EvoStage == EvoBefore);
		const bool bMeshKept = MeshAfter.Equals(MeshBefore);
		UE_LOG(LogTemp, Warning,
		       TEXT("[EVO-KEEP] respawn ｜ 段 %d → %d（%s）｜ メッシュ %s → %s（%s）"
		            " ｜ EVO 着用=%d ｜ %s"),
		       EvoBefore, EvoStage, bStageKept ? TEXT("保たれた") : TEXT("🔴 戻った"),
		       *MeshBefore, *MeshAfter, bMeshKept ? TEXT("保たれた") : TEXT("🔴 戻った"),
		       bEvoBefore ? 1 : 0,
		       !bEvoBefore
		           ? TEXT("⚪ 進化前なので対象外（EVO を着ていない）")
		           : ((bStageKept && bMeshKept)
		                  ? TEXT("✅ 段も絵も保たれた")
		                  : TEXT("🔴 **FAIL** 進化が respawn で戻っている")));
	}
}

void AXGearPawn::UpdatePresentation(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.UpdatePresentation");
	KbImmuneTimer = FMath::Max(0.f, KbImmuneTimer - Dt);
	GlobalHitTimer = FMath::Max(0.f, GlobalHitTimer - Dt);

	APlayerController* PC = Cast<APlayerController>(GetController());
	// 🔴 v90: ストアの入力は**早期 return より前**で処理する。
	//   bot/AutoPilot の分岐はこの下にあり、そこを通ると製品のキー経路に一度も入らない（v87）。
	PollStoreInput(PC, Dt);
	if (!PC)
	{
		return;   // 追尾機（bot pawn）には演出を出さない
	}

	// B-2: 微小カメラ揺れ（アセット不要の自前実装 — SpringArm をランダムオフセット）
	if (ShakeTimer > 0.f)
	{
		ShakeTimer -= Dt;
		const float Amp = DamageShakeAmpCm * FMath::Clamp(ShakeTimer / DamageShakeSec, 0.f, 1.f);
		SpringArm->SetRelativeLocation(FVector(FMath::FRandRange(-Amp, Amp),
		                                       FMath::FRandRange(-Amp, Amp),
		                                       FMath::FRandRange(-Amp, Amp) * 0.5f));
	}
	else
	{
		SpringArm->SetRelativeLocation(FVector::ZeroVector);
	}

	// B-3: VULNERABLE 中の危険色調 + WARDEN 接近の脈動（最小実装 = マニュアルフェード）
	if (!PC->PlayerCameraManager)
	{
		return;
	}
	if (bVulnerable)
	{
		float A = VulnFadeAlpha;
		if (bChasedByWarden)
		{
			A += ChasedPulseAlpha * (0.5f + 0.5f * FMath::Sin(GetWorld()->GetTimeSeconds() * 6.f));
		}
		PC->PlayerCameraManager->SetManualCameraFade(A, FLinearColor::Red, false);
		bFadeActive = true;
	}
	else if (bFadeActive)
	{
		PC->PlayerCameraManager->StopCameraFade();
		bFadeActive = false;
	}
}

// ===== v12 進行・経済層（docs/26 §7a）=====================================================
// スコアの入口を 1 箇所に集約する。倍率（管轄内 ×1.5 / 収束期 ×2.0 / 塔頂上 ×2.0）はここだけで効く。
void AXGearPawn::AddScore(float Base, const TCHAR* Why)
{
	if (Base <= 0.f)
	{
		return;
	}
	float Mul = 1.f;
	FString Tag;
	// 【暫定裁定 V14-3】**下剋上は他の倍率と乗算せず、加算合成する**（Mul = 場所時間の積 + (3.0-1)）。
	//   根拠1: 仕様の「通常の 3 倍」がフェーズに依らず額面どおり成立する
	//          （乗算だと収集期 ×3 / 収束期 ×6 となり "3倍" の約束が崩れる）
	//   根拠2: 係数の積み上げは指数的に暴れる。管轄×1.5・塔頂上×2.0・収束×2.0 と重なると
	//          乗算では **×18**、加算では ×5 に収まる（暴発の上限が読める）
	//   根拠3: 蟲毒 原則3（時間投下返報性）— 6 分の積み上げが終盤 1 回で無に帰すのは返報性の逆
	const bool bUpset = (FString(Why) == TEXT("UPSET"));
	const bool bUpsetB = (FString(Why) == TEXT("UPSET_B"));   // v32 §3: 賞金首を討った下剋上
	if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
	{
		// 🔴 v43 §2a: 時限倍率は使わない（帳簿が濁る）— 弧は幕の生態（湧き構成）が作る。
		//   preset 0 = 収束 ×2.0 へ完全復帰（v12 の帳簿）
		if (F1->IsConvergePhase() && !XGearMatchV43())
		{
			Mul *= SCORE_ConvergeMul;
			Tag += TEXT(" 収束×2.0");
		}
		if (F1->IsInAnyJurisdiction(GetActorLocation()))
		{
			Mul *= SCORE_JurMul;
			Tag += TEXT(" 管轄×1.5");
		}
	}
	if (GetActorLocation().Z / M2CM >= SCORE_TowerTopM)
	{
		Mul *= SCORE_TowerMul;
		Tag += TEXT(" 塔頂上×2.0");
	}
	if (bUpset)
	{
		Mul += (SCORE_UpsetMul - 1.f);       // ← 乗算ではなく加算（V14-3）
		Tag += FString::Printf(TEXT(" 下剋上+%.1f"), SCORE_UpsetMul - 1.f);
	}
	else if (bUpsetB)
	{
		// v32 §3: 下剋上 ×3 に**さらに +50%**（BOUNTY_BonusMul。加算合成の流儀 V14-3 のまま）
		Mul += (SCORE_UpsetMul * BOUNTY_BonusMul - 1.f);
		Tag += FString::Printf(TEXT(" 下剋上+%.1f(賞金首×%.1f)"),
		                       SCORE_UpsetMul * BOUNTY_BonusMul - 1.f, BOUNTY_BonusMul);
	}
	const float Gain = Base * Mul;
	Score += Gain;
	const FString W(Why);
	if (W == TEXT("PE"))            { ScoreFromMob += Gain; }
	else if (W == TEXT("CRYSTAL"))  { ScoreFromCrystal += Gain; }
	else if (W == TEXT("ORB"))      { ScoreFromOrb += Gain; }
	else if (W == TEXT("LAP"))      { ScoreFromLap += Gain; }
	else if (W == TEXT("SHARD"))    { ScoreFromShard += Gain; }
	else if (W == TEXT("STALL"))    { ScoreFromStall += Gain; }
	else if (W == TEXT("UPSET"))    { ScoreFromUpset += Gain; ++UpsetCount; }
	else if (W == TEXT("UPSET_B"))  { ScoreFromUpset += Gain; ++UpsetCount; }   // v32: 賞金首込み
	else if (W == TEXT("REVENGE"))  { ScoreFromRevenge += Gain; }               // v32 §5
	UE_LOG(LogTemp, Warning, TEXT("[SCORE] %s %s +%.0f（素点 %.0f ×%.2f%s）→ 合計 %.0f"),
	       *GetName(), Why, Gain, Base, Mul, *Tag, Score);
}

// v12: 進化の必要個数を実機で追い込めるノブ（0 以下 = CFG 既定 / 検証リグでも使う）
static int32 GXGearOrbToEvo2 = 0;
static FAutoConsoleVariableRef CVarXGearOrbToEvo2(
	TEXT("xgear.OrbToEvo2"), GXGearOrbToEvo2,
	TEXT("v12 evo1→2 に必要なオーブ数（0 = CFG 既定 3）"), ECVF_Default);
static int32 GXGearOrbToEvo3 = 0;
static FAutoConsoleVariableRef CVarXGearOrbToEvo3(
	TEXT("xgear.OrbToEvo3"), GXGearOrbToEvo3,
	TEXT("v12 evo2→3 に必要なオーブ数（0 = CFG 既定 5）"), ECVF_Default);

// E-3 案X: オーブが進化の唯一の経路。evo1→2 に ORB_ToEvo2 個 / 2→3 に ORB_ToEvo3 個
void AXGearPawn::GrantOrb()
{
	GrantOrbUnits(1.f);   // v38 §3: 旧「オーブ 1 個」= 1.0 unit（後方互換の入口）
}

// 🔴 v38 §3: 残骸粒の小数価値を累積し、1.0 到達ごとに従来のオーブ 1 個ぶんとして進化判定する。
//   総価値 = 旧オーブ数（DropOrbsAt が worth = 旧数/粒数 で配る）→ 山を掃除すると同等 = 経済連続。
//   スコアも worth 比例（旧: 1 個 = SCORE_OrbBonus）で連続にする。
void AXGearPawn::GrantOrbUnits(float Units)
{
	if (Units <= 0.f)
	{
		return;
	}
	OrbProgress += Units;
	OrbTotalF += Units;
	// 🔴 v77 / docs/63 §2.1: 死体オーブの回収で **pt** を得る（1 個 = 1pt）。
	//   evo・ネット Lv とは**別の量**（既存の経済には触れていない）。
	AddKsPt(Units * V77::PtPerOrb, TEXT("死体オーブ回収"));
	AddScore(SCORE_OrbBonus * Units, TEXT("ORB"));
	// 🔴 v39 §1c: ネット Lv も**同じ粒**（累積 OrbTotalF）で上がる（evo とは別の量 = §1b の非同期）
	// 🔴 v40 §2: profile のネット軸が**上限**を決める（低ネット機体は Lv2 止まり = 天井の機体差）
	const int32 RawLv = (OrbTotalF >= NET_ToLv3) ? 3 : (OrbTotalF >= NET_ToLv2 ? 2 : 1);
	const int32 NewNetLv = FMath::Min(RawLv, ProfileNetCapLv());
	if (NewNetLv != NetLevel)
	{
		NetLevel = NewNetLv;
		UE_LOG(LogTemp, Warning,
		       TEXT("[NET] %s ネット Lv → %d（累積粒 %.2f unit / 浮上速度 %.1fm/s。evo とは非同期）"),
		       *GetName(), NetLevel, OrbTotalF, NetRiseByLv(NetLevel));
	}
	const int32 N2 = GXGearOrbToEvo2 > 0 ? GXGearOrbToEvo2 : ORB_ToEvo2;
	const int32 N3 = GXGearOrbToEvo3 > 0 ? GXGearOrbToEvo3 : ORB_ToEvo3;
	while (OrbProgress >= 1.f)
	{
		OrbProgress -= 1.f;
		++OrbCount;
		++OrbTotal;
		// ══════ 🔴 v197 §2: 破片は**個数ではなくゲージ**へ（破片 1 個 = xgear.EvoGaugeDebrisSec 秒ぶん）══════
		//   段の判定はゲージ 1 本（TickEvoGauge と同じ閾値）。個数の閾値（v12〜v196）は xgear.EvoGaugeOn 0 で戻る。
		if (GXGearEvoGaugeOn != 0)
		{
			AddEvoGauge(GXGearEvoGaugeDebrisSec, TEXT("破片"));
			if (XGearV32Enabled() && EvoStage >= 3)
			{
				GlutUntil = GetWorld()->GetTimeSeconds() + GLUT_Sec;
				++GlutN;
				UE_LOG(LogTemp, Warning,
				       TEXT("[GLUT] 🔴 %s 過食（evo3 でさらに摂取 / %.0fs / 通算 %d 回）"), *GetName(), GLUT_Sec, GlutN);
			}
			continue;
		}
		const int32 Need = (EvoStage == 1) ? N2 : (EvoStage == 2 ? N3 : 0);
		if (Need > 0 && OrbCount >= Need)
		{
			OrbCount = 0;
			EvoStage = FMath::Clamp(EvoStage + 1, 1, 3);
			// 🔴 v171 §1: **スケールも HP も段で変えない**（docs/73 §1）。
			//   スケールは当たり判定が変わる = 能力差そのもの（R-3「強さは可視化」の逆）。
			if (GXGearEvoFlat == 0)
			{
				ApplyGearScale(V9GearScale * (1.f + 0.18f * (EvoStage - 1)));
				HP = FMath::Min(HpMax, HP + 60.f);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[ORB] %s 進化 → evo %d（v_max ×%.2f / mass ×%.2f / 判定 ×%.2f）"),
			       *GetName(), EvoStage, XGearEvoVmax()[EvoStage - 1],
			       XGearEvoMass()[EvoStage - 1], EvolutionScale);
		}
		else if (XGearV32Enabled() && EvoStage >= 3 && Need == 0)
		{
			// v32 §4 過食: evo3 でさらに 1 個ぶん食うと 10s 全 Guardian のヘイト対象（HP は削らない）
			GlutUntil = GetWorld()->GetTimeSeconds() + GLUT_Sec;
			++GlutN;
			UE_LOG(LogTemp, Warning,
			       TEXT("[GLUT] 🔴 %s 過食（evo3 でさらに摂取 / %.0fs / 通算 %d 回）"
			            " — 肥え太った匂いに全 Guardian が気づく（遊撃中の個体も）"),
			       *GetName(), GLUT_Sec, GlutN);
		}
	}
}

// ===== v32 追跡の経済（docs/32）のヘルパ ===================================================
bool AXGearPawn::IsGlut() const
{
	return XGearV32Enabled() && GlutUntil > 0.0 && GetWorld()->GetTimeSeconds() < GlutUntil;
}

bool AXGearPawn::HasRevengeMarkOn(const AXGearPawn* P) const
{
	return P && RevengeTarget.Get() == P && GetWorld()->GetTimeSeconds() <= RevengeUntil;
}

void AXGearPawn::SetBounty(bool bOn)
{
	if (bBounty == bOn)
	{
		return;
	}
	bBounty = bOn;
	// 金の発光（機体発光が金色に増す）。強度は TickStealth の一元書き込みが
	// BOUNTY_GlowMul を掛ける — ここでは色だけを塗り替える（thrall 紫化と同じ流儀）
	if (UnderGlow)
	{
		// 🔴 v166 §1: ここが**識別色を上書きしていた 2 つ目の書き手**。
		//   同じ事実（機体色）を 2 箇所に書いていたので、片方を直しても塗り戻されていた
		//   （docs/56 §3-M）。読み口を 1 本にする。
		const FLinearColor Faction = IsPlayerControlled()
			? FLinearColor(0.25f, 0.55f, 2.0f)
			: XGearGearHue(ProfileIdx);
		UnderGlow->SetLightColor((bOn ? FLinearColor(1.0f, 0.78f, 0.18f) : Faction).ToFColor(true));
	}
}

// ══════ 🔴 v197 §2: 生存ゲージ（docs/74 §2.2）══════
float AXGearPawn::EvoGaugeNeedSec() const
{
	return (EvoStage >= 3) ? 0.f : (EvoStage == 2 ? GXGearEvoGaugeSec3 : GXGearEvoGaugeSec2);
}

float AXGearPawn::EvoGlowMul() const
{
	if (GXGearEvoGlowMul == 0) { return 1.f; }   // v198 §3: 既定 OFF（光量は資産が持つ）
	const int32 E = FMath::Clamp(EvoStage, 1, 3);
	return (E == 1) ? GXGearEvoGlow1 : (E == 2 ? GXGearEvoGlow2 : GXGearEvoGlow3);
}

// 段の書き手。ゲージ・RELIC・執行の規則はここを通る（INSPECT / リグの直書きは道具なので残す）。
void AXGearPawn::SetEvoStage(int32 Want, const TCHAR* Why)
{
	const int32 Was = EvoStage;
	EvoStage = FMath::Clamp(Want, 1, 3);
	const float T = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	if (EvoStage >= 2 && EvoStage2At < 0.f) { EvoStage2At = T; }
	if (EvoStage >= 3 && EvoStage3At < 0.f) { EvoStage3At = T; }
	// 着せ替え: EVO を着ている機体だけ、同じ家族の段 N モデルへ（登録簿 data/evo_models.txt）。
	//   着ていない機体（現行 9 機 = 本試合は許可制で未反映 / docs/73 §5）には触らない = 発光（§3）だけが段を運ぶ。
	FString Swap = TEXT("着せ替えなし（EVO 未着用）");
	if (bEvoModelActive && !EvoModelColor.IsEmpty())
	{
		extern int32 XGearEvoCandN();
		extern FString XGearEvoCandFile(int32);
		extern FString XGearEvoCandColor(int32);
		extern int32 XGearEvoCandStage(int32);
		extern bool XGearEvoCandAdopted(int32);
		FString F;
		for (int32 i = 0; i < XGearEvoCandN(); ++i)
		{
			if (XGearEvoCandAdopted(i) && XGearEvoCandColor(i) == EvoModelColor && XGearEvoCandStage(i) == EvoStage)
			{
				F = XGearEvoCandFile(i);
				break;
			}
		}
		if (!F.IsEmpty() && F != EvoModelFile)
		{
			const bool bOk = ApplyEvoModel(F, EvoModelColor);
			Swap = FString::Printf(TEXT("着せ替え %s → %s"), *F, bOk ? TEXT("成功") : TEXT("🔴 失敗"));
		}
		else if (F.IsEmpty())
		{
			Swap = FString::Printf(TEXT("🔴 登録簿に %s の段 %d が無い（着せ替えできない）"), *EvoModelColor, EvoStage);
		}
		else
		{
			Swap = TEXT("同じモデル");
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[EVO-GAUGE] %s 段 %d → %d（%s）｜ ゲージ %.1fs（生存 %.1f + 破片 %.1f）｜ t=%.1fs ｜ 発光 ×%.2f ｜ %s ｜ %s"),
	       *GetName(), Was, EvoStage, Why, EvoGaugeSec, EvoGaugeSurvSec, EvoGaugeDebrisSec, T, EvoGlowMul(), *Swap,
	       IsPlayerControlled() ? TEXT("自機") : TEXT("bot"));
}

void AXGearPawn::AddEvoGauge(float Sec, const TCHAR* Why)
{
	if (GXGearEvoGaugeOn == 0 || Sec <= 0.f) { return; }
	EvoGaugeSec += Sec;
	EvoGaugeDebrisSec += Sec;
	UE_LOG(LogTemp, Log, TEXT("[EVO-GAUGE] %s +%.1fs（%s）→ %.1fs / 次の段まで %.1fs"),
	       *GetName(), Sec, Why, EvoGaugeSec, FMath::Max(0.f, EvoGaugeNeedSec() - EvoGaugeSec));
	const int32 Want = (EvoGaugeSec >= GXGearEvoGaugeSec3) ? 3 : (EvoGaugeSec >= GXGearEvoGaugeSec2 ? 2 : 1);
	if (Want > EvoStage) { SetEvoStage(Want, Why); }
}

void AXGearPawn::TickEvoGauge(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.TickEvoGauge");
	if (GXGearEvoGaugeOn == 0 || !bVSMode || bDying) { return; }
	// 🔴 試合中だけ溜まる（確認部屋 / INSPECT / 終了後は溜めない = セッション時計と同じ門）
	const AXGearF1GameMode* GM = AXGearF1GameMode::Get(GetWorld());
	if (!GM || GM->IsSessionHeld() || GM->IsSessionEnded()) { return; }
	EvoGaugeSec += Dt;
	EvoGaugeSurvSec += Dt;
	const int32 Want = (EvoGaugeSec >= GXGearEvoGaugeSec3) ? 3 : (EvoGaugeSec >= GXGearEvoGaugeSec2 ? 2 : 1);
	if (Want > EvoStage) { SetEvoStage(Want, TEXT("生存")); }
}

int32 AXGearPawn::RelicStage3N = 0;
void AXGearPawn::GrantRelic(const TCHAR* Why)
{
	// RELIC（docs/74 §2.1）: 即・段 3（v198 §1 で本体 = AXGearRelic が触れたときに呼ぶ。段 3 なら何も起きない）。
	EvoGaugeSec = FMath::Max(EvoGaugeSec, GXGearEvoGaugeSec3);
	UE_LOG(LogTemp, Warning, TEXT("[EVO-GAUGE] %s RELIC（%s）→ ゲージ %.1fs = 段 3 へ飛び級"), *GetName(), Why, EvoGaugeSec);
	if (EvoStage < 3)
	{
		++RelicStage3N;
		SetEvoStage(3, TEXT("RELIC"));
	}
}

void AXGearPawn::OnExecutedEvo(const TCHAR* Why)
{
	if (GXGearEvoGaugeOn == 0)
	{
		ResetEvolution();   // v12〜v196: 段 1 + 進み具合 0
		return;
	}
	const int32 Was = EvoStage;
	const float GWas = EvoGaugeSec;
	EvoGaugeSec = 0.f; EvoGaugeSurvSec = 0.f; EvoGaugeDebrisSec = 0.f;
	OrbCount = 0;
	++EvoGaugeResets;
	int32 Want = Was;
	const TCHAR* Rule = TEXT("a = ゲージ 0・段は維持");
	if (GXGearEvoDeathRule == 1) { Want = FMath::Max(1, Was - 1); Rule = TEXT("b = 段 −1"); }
	else if (GXGearEvoDeathRule == 2) { Want = 1; Rule = TEXT("c = 段 1"); }
	if (Want != Was) { SetEvoStage(Want, TEXT("執行の規則")); }
	UE_LOG(LogTemp, Warning,
	       TEXT("[EVO-GAUGE] %s %s → ゲージ %.1fs → **0**（規則 %s: 段 %d → %d）｜ リセット %d 回目 ｜ %s"),
	       *GetName(), Why, GWas, Rule, Was, EvoStage, EvoGaugeResets,
	       IsPlayerControlled() ? TEXT("自機") : TEXT("bot"));
}

void AXGearPawn::ResetEvolution()
{
	const int32 Was = EvoStage;
	EvoStage = 1;
	OrbCount = 0;
	ApplyGearScale(V9GearScale);
	if (Was != 1)
	{
		UE_LOG(LogTemp, Warning, TEXT("[ORB] %s 執行により evo %d → 1（オーブ進行度もリセット）"),
		       *GetName(), Was);
	}
}

// ===== v13 E-1 寄生（docs/27 §E-1「呪いの経済」）=========================================
// 押し付け合える負債。拾うと遅く・**光って目立ち**・Guardian に狙われやすくなる。
// 相手にぶつければ手放せる = 「運び屋」戦術（わざと拾って敵に押し付ける）が成立する。
float AXGearPawn::ParasiteSpeedMul() const { return HasParasite() ? PARA_SpeedMul : 1.f; }
float AXGearPawn::ParasiteHateMul() const { return HasParasite() ? PARA_HateMul : 1.f; }

void AXGearPawn::AttachParasite(const TCHAR* Why)
{
	const bool bWasClean = !HasParasite();
	ParasiteSec = PARA_DurSec;
	++ParasiteCarried;
	if (!ParasiteFx)
	{
		ParasiteFx = NewObject<UPointLightComponent>(this, TEXT("ParasiteFx"));
		ParasiteFx->SetupAttachment(RootComponent);
		ParasiteFx->RegisterComponent();
		ParasiteFx->SetRelativeLocation(FVector(0.f, 0.f, 60.f));
		ParasiteFx->SetAttenuationRadius(18.f * M2CM);
		ParasiteFx->SetLightColor(FLinearColor(0.62f, 1.0f, 0.18f).ToFColor(true));
		ParasiteFx->SetCastShadows(false);
	}
	ParasiteFx->SetVisibility(true);
	UE_LOG(LogTemp, Warning,
	       TEXT("[PARA] %s に寄生（%s）%.0fs / 速度 ×%.2f / 発光 ×%.1f / ヘイト ×%.2f%s"),
	       *GetName(), Why, PARA_DurSec, PARA_SpeedMul, PARA_EmissiveMul, PARA_HateMul,
	       bWasClean ? TEXT("") : TEXT("（上書き）"));
}

void AXGearPawn::TickParasite(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.TickParasite");
	if (ParasiteCd > 0.f)
	{
		ParasiteCd -= Dt;
	}
	if (!HasParasite())
	{
		if (ParasiteFx && ParasiteFx->IsVisible())
		{
			ParasiteFx->SetVisibility(false);
		}
		return;
	}
	ParasiteSec -= Dt;
	// 呪われた者ほど目立つ = 明滅（周囲からも Guardian からも見つかる）
	if (ParasiteFx)
	{
		const float K = 0.6f + 0.4f * FMath::Sin(GetWorld()->GetTimeSeconds() * 7.f);
		ParasiteFx->SetIntensity(VIS_UnderGlowIntensity * PARA_EmissiveMul * K);
	}
	if (UnderGlow)
	{
		UnderGlow->SetIntensity(VIS_UnderGlowIntensity * PARA_EmissiveMul);
	}
	if (ParasiteSec <= 0.f)
	{
		ParasiteSec = 0.f;
		// 🔴 消滅時の小ダメージ。**HP 下限 1**（死の経路は執行のみ = 不変）
		const float Before = HP;
		HP = FMath::Max(1.f, HP - PARA_ExpireDmg);
		if (ParasiteFx)
		{
			ParasiteFx->SetVisibility(false);
		}
		if (UnderGlow)
		{
			UnderGlow->SetIntensity(VIS_UnderGlowIntensity);
		}
		UE_LOG(LogTemp, Warning, TEXT("[PARA] %s の寄生が消滅（小ダメージ HP %.0f→%.0f / 下限 1）"),
		       *GetName(), Before, HP);
	}
}

bool AXGearPawn::TryTransferParasite(AXGearPawn* To)
{
	// 【暫定裁定 V13-2】**接触即移転**（RPMn 優位などの条件は付けない）。
	//   厳しい条件は横インタラクションを殺す = docs/27 の見解を採用し、まず実測する。
	if (!HasParasite() || !To || To == this || To->IsDying() || To->IsImmune())
	{
		return false;
	}
	if (ParasiteCd > 0.f || To->ParasiteCd > 0.f || To->HasParasite())
	{
		return false;   // 直後の押し返し禁止（無限ループ防止）
	}
	const float Rest = ParasiteSec;
	ParasiteSec = 0.f;
	ParasiteCd = PARA_SwapCdSec;
	if (ParasiteFx)
	{
		ParasiteFx->SetVisibility(false);
	}
	if (UnderGlow)
	{
		UnderGlow->SetIntensity(VIS_UnderGlowIntensity);
	}
	++ParasitePushed;   // v15 検収カウンタ（計測のみ）
	To->AttachParasite(TEXT("移転"));
	To->ParasiteSec = FMath::Max(Rest, PARA_DurSec * 0.5f);   // 残り時間を引き継ぐ（最低半分）
	To->ParasiteCd = PARA_SwapCdSec;
	UE_LOG(LogTemp, Warning,
	       TEXT("[PARA] 移転 %s → %s（残り %.1fs を引き継ぎ / 双方 %.1fs は再移転不可）"),
	       *GetName(), *To->GetName(), To->ParasiteSec, PARA_SwapCdSec);
	return true;
}

// ===== v14 A-1 消灯走行（docs/27 §A-1「光の経済」に初めてプレイヤーの意思を入れる）=======
// 🔴 これは「隠れる技」ではなく **取引** である:
//    見られない ⇔ **自分も見えない**（前照灯が落ちる）+ 速度 −20%。
//    だから常用できない。どこで使うかを選ぶこと自体が狡猾さ（蟲毒 原則1）。
float AXGearPawn::StealthSpeedMul() const
{
	return IsStealth() ? STL_SpeedMul : 1.f;
}

bool AXGearPawn::TryStealth(const TCHAR* Why)
{
	if (GXGearStealth == 0 || IsStealth() || StealthCd > 0.f || IsDying())
	{
		return false;
	}
	if (RPMn < STL_MinRpmn)
	{
		return false;   // 消灯は余力の技（止まりかけの機体は光を切れない）
	}
	StealthT = STL_DurSec;
	StealthCd = STL_CdSec;
	StealthFlareT = 0.f;
	++StealthUses;
	bStealthSpotted = false;
	UE_LOG(LogTemp, Warning,
	       TEXT("[STEALTH] %s 消灯（%s）%.1fs / 速度 ×%.2f / 前照灯も消灯 / CD %.0fs（通算 %d 回）"),
	       *GetName(), Why, STL_DurSec, STL_SpeedMul, STL_CdSec, StealthUses);
	return true;
}

void AXGearPawn::NoteSpotted(const TCHAR* By)
{
	if (!IsStealth() || bStealthSpotted)
	{
		return;
	}
	bStealthSpotted = true;
	++StealthSpottedN;   // v15 検収カウンタ（計測のみ）
	UE_LOG(LogTemp, Warning, TEXT("[STEALTH] %s は消灯中に見つかった（%s）"), *GetName(), By);
}

// ===== v32 §6 フレア（docs/32 / A-2 偽の光）================================================
// 王の視線は騙せない（TickKing は順位 = GetRanking しか見ない。フレアを候補に入れる経路が
// 構造的に存在しない = 「王は光ではなく順位を見る」の機械保証）。HUD/レーダーにも出さない（§2.1）。
bool AXGearPawn::TryFlare(const TCHAR* Why)
{
	extern bool XGearV32Enabled();
	if (!XGearV32Enabled() || bDying || FlareCdT > 0.f || Energy < FLARE_Energy)
	{
		if (FlareCdT > 0.f)
		{
			UE_LOG(LogTemp, Log, TEXT("[FLARE] %s CD 中（残り %.1fs）"), *GetName(), FlareCdT);
			NotifyReject(TEXT("F"), 0, TEXT("CD"));   // v41.1
		}
		else if (Energy < FLARE_Energy && !bDying)
		{
			NotifyReject(TEXT("F"), 1, TEXT("Energy"));   // v41.1
		}
		return false;
	}
	// v33 §3: 消灯ゲート（C → F 連携の必須化）。CFG=1 が既定 / 0 で旧挙動（単独可）へ戻る
	if (FLARE_NeedStealth != 0 && !IsStealth())
	{
		UE_LOG(LogTemp, Log,
		       TEXT("[FLARE] %s 不発: 消灯中のみ発射可（C→F 連携 = v33 §3 / 戻すなら FLARE_NeedStealth=0）"),
		       *GetName());
		NotifyReject(TEXT("F"), 2, TEXT("消灯中のみ発射可"));   // v41.1: 前提未達
		return false;
	}
	SpendEnergy(FLARE_Energy);
	FlareCdT = FLARE_CdSec;
	++FlareUses;
	const bool bP = IsPlayerControlled();
	const FLinearColor Col = bP ? FLinearColor(0.25f, 0.55f, 2.0f)
	                            : FLinearColor(2.0f, 0.28f, 0.22f);
	const FVector Fw = GetActorForwardVector().GetSafeNormal2D();
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (AXGearFlare* F = GetWorld()->SpawnActor<AXGearFlare>(
			AXGearFlare::StaticClass(),
			GetActorLocation() + Fw * 3.f * M2CM + FVector(0.f, 0.f, 30.f),
			FRotator::ZeroRotator, SP))
	{
		F->Init(this, Fw, Col);
		UE_LOG(LogTemp, Warning,
		       TEXT("[FLARE] %s 射出（%s / E −%.0f / CD %.0fs / 直進 %.1fs @ %.1fm/s / 自機色%s）"
		            TEXT(" — 騙されるのは目だけ（王と計器は騙せない）")),
		       *GetName(), Why, FLARE_Energy, FLARE_CdSec, FLARE_Sec, FLARE_Mps,
		       IsStealth() ? TEXT(" / **消灯中 = 自分は消え偽者が走る**") : TEXT(""));
		return true;
	}
	return false;
}

void AXGearPawn::TickStealth(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.TickStealth");
	if (StealthCd > 0.f)
	{
		StealthCd = FMath::Max(0.f, StealthCd - Dt);
	}
	FlareCdT = FMath::Max(0.f, FlareCdT - Dt);   // v32 §6（消灯と同じ時計番で減衰）
	const bool bWas = IsStealth();
	if (bWas)
	{
		StealthSecTotal += Dt;   // v15 検収カウンタ（計測のみ）
		StealthT -= Dt;
		if (StealthT <= 0.f)
		{
			StealthT = 0.f;
			StealthFlareT = STL_FlareSec;   // 解除の瞬間に一瞬強く光る（乱用の代償）
			UE_LOG(LogTemp, Warning,
			       TEXT("[STEALTH] %s 点灯（解除フレア %.2fs ×%.1f / この消灯中の被発見 %s）"),
			       *GetName(), STL_FlareSec, STL_FlareMul,
			       bStealthSpotted ? TEXT("あり") : TEXT("なし"));
		}
	}
	if (StealthFlareT > 0.f)
	{
		StealthFlareT = FMath::Max(0.f, StealthFlareT - Dt);
	}
	// 発光の実適用。**寄生光だけは消えない**（下記【暫定裁定 V14-2】）
	// v32 §3: **賞金首の金も消えない**（押し付けられた呪い族 = docs/31 §2.1。docs/32 の
	//   「賞金首は消灯しても金の発光が残る」の実装形 = 機体は闇に沈み、金の暈だけが走る）。
	//【暫定裁定 V32-2】過食の激化光は消灯で**消える**（自分で食った = 自己選択の対価 = 族外。
	//   Guardian のヘイトは光ではなく匂い = 消灯では逃れられない点は捕食選定と同じ扱い）
	const bool bNow = IsStealth();
	const float FlareK = (StealthFlareT > 0.f) ? STL_FlareMul : 1.f;
	const bool bGoldRemains = XGearV32Enabled() && bBounty;
	const float V32GlowMul = FMath::Max(bGoldRemains ? BOUNTY_GlowMul : 1.f,
	                                    IsGlut() ? GLUT_GlowMul : 1.f);
	if (UnderGlow && !HasParasite())
	{
		UnderGlow->SetIntensity((bNow && !bGoldRemains)
		                            ? 0.f
		                            : VIS_UnderGlowIntensity * FlareK * V32GlowMul * EvoGlowMul());   // v197 §3
	}
	if (Trail)
	{
		Trail->SetTrailHidden(bNow);
	}

	if (Headlight)
	{
		// ⚠ 既存の xgear.Headlight 同期と競合しないよう、消灯中は同期側を素通りさせる（下の Tick 参照）
		Headlight->SetVisibility(!bNow && XGearHeadlightOn());
	}
	if (GearMid)
	{
		// 🔴 v78 §1: 溜め込み（現在 pt）を**機体のエミッシブ**へ乗せる。
		// 🔴 v197 §3: 段の倍率（EvoGlowMul）と機体係数（GearEmisKeyMul）をここにも掛ける
		//   （v108 の「忘れると脈動のたびに元へ戻る」と同じ型 = 書き手は 2 箇所とも同じ式でなければならない）
		GearMid->SetScalarParameterValue(TEXT("GearEmissiveMul"),
		                                 bNow ? 0.f : XGearGearEmisBase() * FlareK * HoardEmissiveMul
		                                              * GearEmisKeyMul * EvoGlowMul());
	}
}

void AXGearPawn::AddLap()
{
	++LapCount;
	AddScore(SCORE_LapBonus, TEXT("LAP"));
	UE_LOG(LogTemp, Warning, TEXT("[SCORE] %s 周回 %d 完了 → ラップボーナス"), *GetName(), LapCount);
}

int32 AXGearPawn::LapsDone() const { return LapCount; }

void AXGearPawn::GrantCrystal()
{
	HP = FMath::Min(HpMax, HP + CrystalHpGain);
	Energy = FMath::Min(EnergyMax, Energy + CrystalEnergyGain);
	RPMn = FMath::Min(1.f, RPMn + CrystalRpmGain);
	AddScore(CrystalScore, TEXT("CRYSTAL"));      // v12: 倍率は AddScore が集約
	if (IsPlayerControlled())
	{
		// F1-5 のゾーン帰属はプレイヤー位置基準のため、計測イベントはプレイヤー取得のみ
		if (AXGearVSGameMode* GM = AXGearVSGameMode::Get(GetWorld()))
		{
			GM->RecordEvent(TEXT("CRYSTAL"));
		}
	}
	else
	{
		UE_LOG(LogTemp, Log, TEXT("[MOB] agent %s crystal 取得（経済のみ・F1-5 非計上）"), *GetName());
	}
}

void AXGearPawn::GrantShard()
{
	Energy = FMath::Min(EnergyMax, Energy + ShardEnergyGain);
	AddScore(CrystalScore, TEXT("SHARD"));        // v12: 漁夫の利にも倍率が乗る
	if (AXGearVSGameMode* GM = AXGearVSGameMode::Get(GetWorld()))
	{
		GM->RecordEvent(TEXT("DROP_PICKUP"));
	}
}

// 🔴 v47 §4-2: ダッシュ中の追加ホバー高（sin 包絡 = 離陸→滞空→着地が滑らか。CFG = V47::DashHopUpM）
float AXGearPawn::DashHoverExtraM() const
{
	if (DashHoverT <= 0.f)
	{
		return 0.f;
	}
	const float K = FMath::Clamp(DashHoverT / V47::DashHoverSec, 0.f, 1.f);
	return V47::DashHopUpM * FMath::Sin(K * PI);   // 0→peak→0
}

void AXGearPawn::SpendEnergy(float Amount)
{
	Energy = FMath::Max(0.f, Energy - Amount);
	EnergyRegenTimer = EnergyRegenDelay;
}

// 🔴 v46 §3b-3 獲物警報: 自分のドローンのバルーンが撃たれた瞬間に鳴る（人間のみ。
//   低く短い二連 = 危険の文法〔拒否音とは音高で区別〕。HUD 明滅は PreyAlarmT を HUD が読む）
void AXGearPawn::StartPreyAlarm()
{
	if (!IsPlayerControlled())
	{
		return;
	}
	PreyAlarmT = V46::PreyAlarmSec;
	PlayFeedbackThump(0.85f, 220.f, TEXT("獲物警報"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[CONTEST] 獲物警報 → %s（バルーン被弾 = 獲物が落とされた。守るか捨てるか）"),
	       *GetName());
}

void AXGearPawn::SetupVisualV8()
{
	// 初回 Tick で解決（BeginPlay 時点では未憑依で陣営が判定できない）。VisualV8 off なら何もしない
	if (bVisualResolved || !AXGearGameMode::VisualV8Enabled(GetWorld()))
	{
		return;
	}
	// 憑依が確定するまで待つ（bot は Controller なしのまま 2s 経過で確定 = bHndResolved と同じ流儀）
	const bool bPlayer = Cast<APlayerController>(GetController()) != nullptr;
	if (!bPlayer && GetWorld()->GetTimeSeconds() <= 2.f)
	{
		return;
	}
	bVisualResolved = true;
	// ══════ 🔴 v166 §1（docs/72 §1.2）: 機体色は**プレイヤーの識別子** ══════
	//   実測で壊れていた: 9 機に対し**機体色は 3 種**しか無かった（自機=青 / 敵機=赤 の二値）。
	//   それでは「誰が誰か分からなくなる」= 能力差を撤廃した目的そのものが達成されない。
	//   🔴 自機は**青のまま**（一瞬で自分を見つける読みは壊さない）。
	//      残り 8 機に**別々の色相**を割り当てる（既にフォックスハウンドが
	//      「誰の狐か」を機体色で示している作法を全体へ = docs/72 §1.2）。
	//   ⚠ docs/21 §2c-8「敵機 = 赤」と衝突する。9 人 FFA では 8/9 が赤 = 情報 0 なので
	//      本モードでは識別子を優先した。赤は 8 色のうちの 1 つとして残る。[Q] で上げる。
	// 🔴 v167 §3: 他機の識別色は**毎 tick の 1 本**が書く。ここでは仮色を置くだけ
	//   （生成時は ProfileIdx がまだ入っていない = ここで決めても正しくならない）。
	const FLinearColor Faction = bPlayer
		? FLinearColor(0.25f, 0.55f, 2.0f)                 // 自機 = 青（不変・唯一の例外）
		: FLinearColor(0.5f, 0.5f, 0.5f);                  // 仮（次 tick で識別色へ）
	// §2c-5 アンダーグロー: 「暗いのに読める」の主装置（床反射とセットで輪郭を裏打ちする）
	UnderGlow = NewObject<UPointLightComponent>(this, TEXT("UnderGlow"));
	UnderGlow->SetupAttachment(RootComponent);
	UnderGlow->RegisterComponent();
	UnderGlow->SetRelativeLocation(FVector(0.f, 0.f, 25.f));   // v10.1: コア中心（光の出所 = ジェム）
	UnderGlow->SetIntensity(VIS_UnderGlowIntensity);
	UnderGlow->SetAttenuationRadius(VIS_UnderGlowRadiusM * M2CM);
	UnderGlow->SetLightColor(Faction.ToFColor(true));
	UnderGlow->SetCastShadows(false);
	UnderGlow->SetSourceRadius(40.f);
	if (!bPlayer)
	{
		UnderGlow->SetMaxDrawDistance(VIS_LightCullM * M2CM);   // v10 タスク6: 距離カリング
		UnderGlow->SetMaxDistanceFadeRange(50.f * M2CM);
	}
	// v10 タスク2: 前照灯（RootComponent = 進行方向へ追従。見た目回転のメッシュには付けない）。
	// 自機 = 主灯 / 敵機（agent）= 弱灯（相手の進行方向が光で読める = 偏差の材料）
	Headlight = NewObject<USpotLightComponent>(this, TEXT("Headlight"));
	Headlight->SetupAttachment(RootComponent);
	Headlight->RegisterComponent();
	Headlight->SetRelativeLocation(FVector(60.f, 0.f, HL_ZM * M2CM));
	Headlight->SetRelativeRotation(FRotator(HL_PitchDeg, 0.f, 0.f));
	Headlight->SetIntensity(HL_Lm * (bPlayer ? 1.f : HL_BotMul));
	Headlight->SetAttenuationRadius(HL_RangeM * M2CM);
	Headlight->SetInnerConeAngle(HL_InnerDeg);
	Headlight->SetOuterConeAngle(HL_OuterDeg);
	Headlight->SetLightColor(FLinearColor(0.85f, 0.88f, 1.0f).ToFColor(true));  // 冷白（世界観）
	Headlight->SetCastShadows(false);
	// v11.2「海底の潜水艦」①光条 = ボリュメトリックフォグへの散乱寄与（フォグ側は 10_build_f2 が有効化）
	Headlight->SetVolumetricScatteringIntensity(bPlayer ? HL_VolScatter : HL_VolScatterBot);
	if (bPlayer)
	{
		// 見た目の議論の前に「実際に当たっている値」をログで出す（docs/13 §11 の [MAT] と同じ思想）
		UE_LOG(LogTemp, Warning,
		       TEXT("[HL] 前照灯 %.0flm / cone %.0f°-%.0f° / 到達 %.0fm / 光条 %.1f / pitch %.0f°"),
		       Headlight->Intensity, Headlight->InnerConeAngle, Headlight->OuterConeAngle,
		       Headlight->AttenuationRadius / M2CM, Headlight->VolumetricScatteringIntensity,
		       HL_PitchDeg);
	}
	if (!bPlayer)
	{
		Headlight->SetMaxDrawDistance(VIS_LightCullM * M2CM);
		Headlight->SetMaxDistanceFadeRange(50.f * M2CM);
	}
	// G-7 光軌跡 → v50: Traffic 移植（旧単線は削除・xgear.TrailFx）
	Trail = NewObject<UXGearTrailComponent>(this, TEXT("Trail"));
	Trail->RegisterComponent();
	Trail->SetTrailColor(Faction);
	// v50.3: オーラは全撤去（Ric 裁定・退役記録 = docs/49 §4）— 流体の言語は Traffic 軌跡が担う

	// v8.1 G-15 → v9 ロースター対応: GearModelKey（GameMode が spawn 時に指定）優先。
	// 未指定は既定（player=EVO_01 / agent=R01・fallback あり）
	FString Key = GearModelKey;
	if (Key.IsEmpty())
	{
		Key = bPlayer ? TEXT("GM_EVO_01") : TEXT("GM_EVO_R01");
	}
	SetGearModel(Key);   // v9.2: メッシュ + 機体ライト（PRISM 特例）を一括適用
	if (!Body->GetStaticMesh() || Body->GetStaticMesh()->GetName().Contains(TEXT("Cylinder")))
	{
		if (!bPlayer)
		{
			ApplyGearMesh(TEXT("GM_EVO_01"), false);   // agent fallback
		}
	}
	UE_LOG(LogTemp, Log, TEXT("[VIS] v8 有効化 %s（%s / underglow+trail / model=%s / scale=%.2f）"),
	       *GetName(), bPlayer ? TEXT("player=blue") : TEXT("agent=red"), *Key, EvolutionScale);
}

bool AXGearPawn::IsProxyMesh() const
{
	// 既定プロキシ = コンストラクタで入れているエンジン基本形状（Cylinder / Cube）。
	// 🔴 不具合27: これが実走で残っていたら「回転する平板」に見える = 退行そのもの。
	const UStaticMesh* M = Body ? Body->GetStaticMesh() : nullptr;
	if (!M)
	{
		return true;
	}
	const FString N = M->GetName();
	return N.Contains(TEXT("Cylinder")) || N.Contains(TEXT("Cube")) || N.Contains(TEXT("Sphere"));
}

void AXGearPawn::LogGearState(const TCHAR* Why) const
{
	// 不具合27 要求1: Guardian の [GRD] と同じ**常設の描画状態ログ**をプレイヤー機・徘徊機体にも。
	//   「動いているか」ではなく「**何が適用されているか**」を出す。
	const UStaticMesh* M = Body ? Body->GetStaticMesh() : nullptr;
	const UMaterialInterface* Mat = Body ? Body->GetMaterial(0) : nullptr;
	const FBoxSphereBounds B = Body ? Body->Bounds : FBoxSphereBounds(ForceInit);
	// 🔴 不具合26 の教訓（bounds の定義ミスが調査を丸ごと誤らせた）を踏まえ、**定義を明示する**。
	//    機体は円盤なので「全高」では判別できない（実メッシュも厚み比 0.15 の板）。
	//    出すべきは **差し渡し（W×D）と厚み（H）**、そして **足元基準の上端**。
	const float WidM = B.BoxExtent.X * 2.f / M2CM;
	const float DepM = B.BoxExtent.Y * 2.f / M2CM;
	const float HgtM = B.BoxExtent.Z * 2.f / M2CM;
	const float FootZ = GetActorLocation().Z
		- (Capsule ? Capsule->GetScaledCapsuleHalfHeight() : 0.f);
	const float TopM = (B.Origin.Z + B.BoxExtent.Z - FootZ) / M2CM;   // 足元 → 上端
	const bool bProxy = IsProxyMesh();
	const FString Key = GearModelKey.IsEmpty()
		? FString(IsPlayerControlled() ? TEXT("(既定 EVO_01)") : TEXT("(既定 R01)")) : GearModelKey;
	if (bProxy)
	{
		UE_LOG(LogTemp, Error,
		       TEXT("[GEAR] 🔴 %s key=%s mesh=%s visible=%s 差し渡し=%.2f×%.2fm 厚み=%.2fm ")
		       TEXT("上端=%.2fm(足元基準) mat=%s ← **初期プロキシのまま = 退行**（%s）"),
		       *GetName(), *Key, M ? *M->GetName() : TEXT("なし"),
		       (Body && Body->IsVisible()) ? TEXT("t") : TEXT("f"), WidM, DepM, HgtM, TopM,
		       Mat ? *Mat->GetName() : TEXT("なし"), Why);
	}
	else
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[GEAR] %s key=%s mesh=%s visible=%s 差し渡し=%.2f×%.2fm 厚み=%.2fm ")
		       TEXT("上端=%.2fm(足元基準) mat=%s（%s）"),
		       *GetName(), *Key, M ? *M->GetName() : TEXT("なし"),
		       (Body && Body->IsVisible()) ? TEXT("t") : TEXT("f"), WidM, DepM, HgtM, TopM,
		       Mat ? *Mat->GetName() : TEXT("なし"), Why);
	}
}

void AXGearPawn::TickPendingGearMesh(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.TickPendingGearMesh");
	// 不具合27 要求3: **準備できるまで待ち、できてから入れ替える**（Guardian の TrySwapToSkeletal と同思想）
	if (PendingGearKey.IsEmpty())
	{
		// 起動時の状態ログを一度だけ出す（要求1 の常設ログ / 要求4 の退行検知を兼ねる）
		if (!bGearStateLogged && bVisualResolved && GetWorld()->GetTimeSeconds() > 3.f)
		{
			bGearStateLogged = true;
			LogGearState(TEXT("起動時"));
		}
		return;
	}
	PendingGearWaited += Dt;
	PendingGearT -= Dt;
	if (PendingGearT > 0.f)
	{
		return;
	}
	PendingGearT = 0.25f;   // 4Hz で再試行（コンパイル完了は数秒〜十数秒かかる）
	const FString Key = PendingGearKey;
	ApplyGearMesh(Key, false);
	if (PendingGearKey.IsEmpty())
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[GEAR] %s: %s の準備完了 → **入れ替えた**（待ち %.1fs）"),
		       *GetName(), *Key, PendingGearWaited);
		LogGearState(TEXT("入れ替え後"));
		bGearStateLogged = true;
	}
	else if (PendingGearWaited > 30.f)
	{
		// 30 秒待っても来ないなら、待ちの問題ではなく資産の問題 = 黙らずに落とす
		UE_LOG(LogTemp, Error,
		       TEXT("[GEAR] 🔴 %s: %s が %.0fs 待っても準備できない — 資産側の異常を疑う"),
		       *GetName(), *Key, PendingGearWaited);
		PendingGearKey.Empty();
		LogGearState(TEXT("待ち timeout"));
		bGearStateLogged = true;
	}
}

void AXGearPawn::ApplyGearMesh(const FString& Key, bool bWarnIfMissing)
{
	const FString Path = FString::Printf(
		TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai.%s_ai"), *Key, *Key, *Key, *Key);
	if (GXGearSimulateProxyRegression != 0)
	{
		return;   // 陰性対照: 退行状態を再現する（検出器が 🔴 を出せるかの検査用）
	}
	UStaticMesh* GearMesh = LoadObject<UStaticMesh>(nullptr, *Path);
	if (!GearMesh)
	{
		if (bWarnIfMissing)
		{
			UE_LOG(LogTemp, Warning, TEXT("[VIS] gear model %s が未インポート — 現行メッシュを維持"), *Key);
		}
		return;
	}
	// 🔴 不具合25 の予防（v13）と 不具合27 の根治（v15.1）を**両立**させる。
	//    ・不具合25: 戻り値が非 null でも描画できるとは限らない（コンパイル中の LoadObject は成功する）
	//      → コンパイル中のメッシュを**差し込まない**（差し込むと透明な機体になる）
	//    ・不具合27: v13 のガードは**一度きりで諦めていた**ため、既定プロキシ（回転する平板）のまま
	//      固定されていた。「厳しすぎる」のではなく「**待たなかった**」のが誤り。
	//    → Guardian の TrySwapToSkeletal と同じ思想: **保留にして、準備できたら入れ替える**。
	if (GearMesh->IsCompiling() || !GearMesh->GetRenderData())
	{
		if (PendingGearKey != Key)
		{
			PendingGearKey = Key;
			PendingGearWaited = 0.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[GEAR] %s は%s → **保留**（準備でき次第 入れ替える / 現行メッシュを維持）"),
			       *Key, GearMesh->IsCompiling() ? TEXT("コンパイル中") : TEXT("描画資源なし"));
		}
		return;
	}
	PendingGearKey.Empty();
	Body->SetStaticMesh(GearMesh);
	// conform 済み実寸（全幅 1.35m 基準）× 機体スケール（V9-3）× キー別 conform 係数
	//（v9.2: GM_PRISM_01 は raw 0.978m → Transform のみで 1.35m へ = docs/13 検品規律）
	Body->SetWorldScale3D(FVector(EvolutionScale * GearMeshScaleMul(Key)));
	// v10.2: 軸正規化により**原点 = 接地面中心**（全機共通）→ カプセル底 + 2cm に置けば全機が同じ
	// 接地感になる（キー別のオフセット調整が要らない = conform 正規化の効能）
	// 🔴 v178 §1a: 相対位置は `SetBodyBaseZ` 経由にする（XY = 回転中心の補正が乗る）。
	//   直に書くと、この経路だけ補正が消える（§5.28 = 同じ事実を 2 箇所に書かない）。
	SetBodyBaseZ(-Capsule->GetScaledCapsuleHalfHeight() + 2.f);
	// 不具合22（v10.1）: キー別軸差の吸収。スピンとの合成は Yaw∘Fix の Quat 順（単一 Rotator に
	// 混ぜるとピッチ軸がスピンに連れ回る）。[GEAR] ログ = 機械検収（Z 大 = 立ち姿勢の検知）
	MeshRotFixQuat = GearMeshRotFix(Key).Quaternion();
	Body->SetRelativeRotation(
		(FRotator(0.f, VisualYawDeg, 0.f).Quaternion() * MeshRotFixQuat).Rotator());
	const FVector Ext = GearMesh->GetBounds().BoxExtent;
	// v10.2 機械検収: 軸正規化後は必ず「板」= 厚み比 < 0.5。超えたら conform 漏れとして 🔴
	const float ThickRatio = Ext.Z / FMath::Max(FMath::Max(Ext.X, Ext.Y), 1.f);
	UE_LOG(LogTemp, Log, TEXT("[GEAR] %s bounds=(%.2f, %.2f, %.2f)m 厚み比=%.2f %s"),
	       *Key, Ext.X / M2CM * 2.f, Ext.Y / M2CM * 2.f, Ext.Z / M2CM * 2.f, ThickRatio,
	       ThickRatio < 0.5f ? TEXT("OK（y-up 正規化済み）")
	                         : TEXT("🔴 立ち姿勢 = conform_gear_axis の再実行が必要"));
	// v10.1 設計変更8: 内部発光 = MID（10_build が張り替えた M_XG_GearCore 系のみ実効。
	// 旧マテリアルではパラメータ無し = 無害な no-op）
	// 🔴 v10.3（乖離の真因 / [MAT] ログで確定）: 11_reimport_gears がアセットへ設定した材が
	// 実行時に反映されず、glTF 由来の元材（tripo_material_… / 親 MI_Default_Opaque）のままだった。
	// → **コンポーネント側で MIC をロードして差す**（アセット割当の成否に依存しない確実な経路）
	// 🔴 v183 §1: 材の適用は **1 本**（ApplyGearMesh も ApplyEvoModel もここを通る）。
	//   v182 まで ApplyEvoModel は**メッシュだけ**を差し替えて材に触っていなかったため、
	//   EVO モデルは**既定機（GM_EVO_01）の MID とマスク**を着たままだった
	//   = 3 家族が同じ光に見えた正体（実測 `MID_MI_GearMask4_GM_EVO_01_0`）。
	ApplyGearMaterial(Key);
	BladeMarker->SetHiddenInGame(true);
}

// ══════ 🔴 v183 §1: 機体の**材**を適用する唯一の口 ══════
//   メッシュを差し替えても材は付いてこない（component の材オーバーライドは残る）。
//   v182 まで ApplyEvoModel がこれを呼んでいなかったので、
//   **全家族が既定機 GM_EVO_01 の MID とマスクを着ていた**（実測で同定）。
void AXGearPawn::ApplyGearMaterial(const FString& Key)
{
	if (!Body) { return; }
	const FString MicName = FString(GearMaskMICPrefix) + Key + GearMaskMICSuffix;
	const FString MicPath = FString(GearMaskMICDir) + MicName + TEXT(".") + MicName;
	UMaterialInterface* MaskMIC = LoadObject<UMaterialInterface>(nullptr, *MicPath);
	if (MaskMIC)
	{
		Body->SetMaterial(0, MaskMIC);
	}
	else
	{
		// 🔴 v111 §2: ここは**「常に消灯」の正体**だった。
		//   v107 のログに `LoadPackage: SkipPackage: …MI_GearMask4_GEAR_08 … does not exist` が
		//   出ていたのに、Warning 1 行では気づけなかった（= 黙って消灯していた）。
		//   真因 = `11_reimport_gears.py` が `GM_` で始まる機体しか拾っておらず、
		//   **GEAR_08 の MIC が生成されていなかった**（係数 ×0.35 は無関係）。
		//   → **Error で出す**（他機は全て見つかるので、出たら必ず異常）。
		UE_LOG(LogTemp, Error,
		       TEXT("[MAT] 🔴 **発光 MIC が無い = この機体は常に消灯する**: %s"
		            " — `11_reimport_gears.py` の対象から漏れていないか（v111 §2 の轍）"),
		       *MicPath);
	}
	if (UMaterialInterface* M0 = Body->GetMaterial(0))
	{
		GearMid = UMaterialInstanceDynamic::Create(M0, this);
		// 🔴 v108 §1: **機体ごとの発光係数**。GEAR_08 は原本の自発光が強いので抑える
		//   （🔴 テクスチャは塗り替えない = 強度側だけで他機に合わせる）。
		// 🔴 v115: 機体が増えるたびに三項演算子を継ぎ足すと、**9 機目で必ず忘れる**
		//   （v111 の `Min(7,...)` と同じ型）。表で引く形にしておく。
		GearEmisKeyMul = 1.f;
		{
			struct FEmisOverride { const TCHAR* KeyPart; float Mul; };
			static const FEmisOverride Overrides[] = {
				{ TEXT("GEAR_08"), V108::GEAR08_EmissiveMul },
				{ TEXT("GEAR_09"), V115::GEAR09_EmissiveMul },
			};
			for (const FEmisOverride& O : Overrides)
			{
				if (Key.Contains(O.KeyPart)) { GearEmisKeyMul = O.Mul; break; }
			}
		}
		GearMid->SetScalarParameterValue(TEXT("GearEmissiveMul"),
		                                 XGearGearEmisBase() * GearEmisKeyMul * EvoGlowMul());   // v197 §3
		// 🔴 v184 §1: 単離（既定 0 = 何もしない = 挙動不変）
		if (GXGearEmisIso != 0)
		{
			if (GXGearEmisIso == 1)
			{
				if (UTexture* W = LoadObject<UTexture>(
						nullptr, TEXT("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture")))
				{
					GearMid->SetTextureParameterValue(TEXT("EmissiveMask"), W);
				}
			}
			else if (GXGearEmisIso == 2)
			{
				GearMid->SetScalarParameterValue(TEXT("GearEmissiveMul"), 1.f);
			}
			else if (GXGearEmisIso == 3)
			{
				// 既知の赤（エンジン既定の単色を使い、資産を増やさない）
				if (UTexture* W = LoadObject<UTexture>(
						nullptr, TEXT("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture")))
				{
					GearMid->SetTextureParameterValue(TEXT("BaseTex"), W);
				}
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[EMIS-ISO] %s 単離=%d を適用（1=Mask白 / 2=Mul=1 / 3=基本色=白）"),
			       *Key, GXGearEmisIso);
		}
		if (GearEmisKeyMul < 1.f)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[MAT] 🔴 %s の発光を **×%.2f** に抑えた（既定 ×1.00 / "
			            "実効 %.2f → %.2f）— テクスチャは塗り替えていない"),
			       *Key, GearEmisKeyMul, GXGearGearEmissiveMul,
			       GXGearGearEmissiveMul * GearEmisKeyMul);
		}
		Body->SetMaterial(0, GearMid);
		// 🔴 v10.3（Ric 差し戻し = CC 検証と実機の乖離）: 見た目の変更は**必ずランタイムログで
		// 機械証明**する。実写スクショは CC 環境の証明にしかならない（docs/13 §11 に正典化）。
		// 毎起動 1 行/機体: どの材が・どの親から・どのマスクで・どの強さで適用されたか
		UMaterialInterface* Applied = Body->GetMaterial(0);
		const UMaterialInstance* AppliedMI = Cast<UMaterialInstance>(Applied);
		const UMaterialInterface* Parent = AppliedMI ? AppliedMI->Parent.Get() : nullptr;
		const UMaterialInstance* ParentMI = Cast<UMaterialInstance>(Parent);
		const UMaterialInterface* GrandParent = ParentMI ? ParentMI->Parent.Get() : nullptr;
		const float MulRead = GearMid->K2_GetScalarParameterValue(TEXT("GearEmissiveMul"));
		UTexture* MaskTex = GearMid->K2_GetTextureParameterValue(TEXT("EmissiveMask"));
		const bool bDefaultMat = Parent && Parent->GetName().Contains(TEXT("Default"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[MAT] %s mat=%s parent=%s grand=%s GearEmissiveMul=%.2f mask=%s %s"),
		       *Key, *Applied->GetName(),
		       Parent ? *Parent->GetName() : TEXT("(なし)"),
		       GrandParent ? *GrandParent->GetName() : TEXT("(なし)"),
		       MulRead, MaskTex ? *MaskTex->GetName() : TEXT("🔴なし"),
		       (bDefaultMat || !MaskTex) ? TEXT("🔴 発光経路が成立していない")
		                                 : TEXT("OK（発光経路 = マスク材）"));
	}
}

// 🔴 v44 §5 機体則「小は速く・網弱 / 大は遅く・網強」: 7 ロースター機を**実メッシュのバウンズ**で
//   ランク付けし、行 i（gear_profiles.txt = サイズ順に再著述済み）と結合する。
//   見た目 = 性能（R-3 の機体版）: シルエットで「速いが運べない / 遅いが強奪しにくい」が読める。
//   検証 = [PROFILE] 機体則ログ（実寸表 + 速度単調↓・ネット単調↑の機械判定）。
const FString& XGearSizeRankKey(int32 Rank, float* OutSpanM)
{
	static TArray<FString> Order;
	static TArray<float> Spans;
	static bool bInit = false;
	if (!bInit)
	{
		bInit = true;
		static const TCHAR* Roster[7] = {TEXT("GM_PRISM_01"),
		                                 TEXT("GM_EVO_01"), TEXT("GM_EVO_R01"), TEXT("GM_EVO_02"),
		                                 TEXT("GM_EVO_R02"), TEXT("GM_EVO_03"), TEXT("GM_EVO_R03")};
		TArray<TPair<float, FString>> Meas;
		int32 NPinned = 0;
		for (const TCHAR* K : Roster)
		{
			const FString Key(K);
			const FString Path = FString::Printf(
				TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai.%s_ai"), *Key, *Key, *Key, *Key);
			float SpanM = 1.35f;
			if (UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *Path))
			{
				// 🔴 v53 §2（床の根治）: **ロースター 7 機を常駐させる**。
				//   [PERFFLOOR] 実測で最悪フレーム 400.0ms（= UE の 1 フレーム上限クランプ）が
				//   **リスポーンの瞬間**に 2 件出た。真因 = ApplyGearMesh の `LoadObject` が
				//   **同期ロード**で、リスポーンは毎回 GM キーを巡回するため、直前に GC された
				//   40MB 級のメッシュをその場でディスクから読んでいた。
				//   ここは元から全 7 機を読んでいたのに**参照を保持していなかった**（ローカル変数）
				//   ので、次の GC で落ちて「毎回読み直す」状態だった。
				//   AddToRoot で固定すれば以後の LoadObject は常駐オブジェクトを返す = 同期 I/O が消える。
				//   見た目・判定・経済は一切変わらない（同じメッシュを同じように使う）。
				if (XGearV53() && !M->IsRooted())
				{
					M->AddToRoot();
					++NPinned;
				}
				const FBoxSphereBounds B = M->GetBounds();
				SpanM = FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z) * 2.f / M2CM
					* GearMeshScaleMul(Key);
			}
			else
			{
				UE_LOG(LogTemp, Error, TEXT("[PROFILE] 🔴 機体則: %s のメッシュ不在（%s）→ 既定寸 1.35m"),
				       *Key, *Path);
			}
			Meas.Add({SpanM, Key});
		}
		Meas.Sort([](const TPair<float, FString>& A, const TPair<float, FString>& B)
		          { return A.Key < B.Key; });
		FString Tbl;
		for (int32 i = 0; i < Meas.Num(); ++i)
		{
			Order.Add(Meas[i].Value);
			Spans.Add(Meas[i].Key);
			Tbl += FString::Printf(TEXT("%s%d:%s %.2fm"), i ? TEXT(" / ") : TEXT(""), i,
			                       *Meas[i].Value, Meas[i].Key);
		}
		// 単調一致の機械判定（速度 非増加 / ネット 非減少 = docs/44 §5 検証）
		bool bMono = true;
		for (int32 i = 1; i < XGearProfiles::Num() && i < Order.Num(); ++i)
		{
			const XGearProfiles::FProfile& A = XGearProfiles::Get(i - 1);
			const XGearProfiles::FProfile& Bp = XGearProfiles::Get(i);
			if (Bp.Speed > A.Speed || Bp.Net < A.Net) { bMono = false; }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PROFILE] 🔴 v44 機体則: 実寸ランク %s ｜ サイズ順↔速度順の単調一致 %s"),
		       *Tbl, bMono ? TEXT("✅（小=速・網弱 / 大=遅・網強）") : TEXT("🔴 profiles の並びが法則に反する"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[GEAR] v53 §2 常駐化: ロースター %d/%d 機を固定（リスポーンの同期ロードを消す。"
		            "0 なら xgear.V53 0 = v52 挙動）— [PERFFLOOR] 400ms の主因への処置"),
		       NPinned, (int32)UE_ARRAY_COUNT(Roster));
	}
	if (OutSpanM && Spans.IsValidIndex(Rank)) { *OutSpanM = Spans[Rank]; }
	static const FString Fallback(TEXT("GM_EVO_01"));
	return Order.IsValidIndex(Rank) ? Order[Rank] : Fallback;
}

// ══════ 🔴 v182 §1: **段を真実源にする** ══════
//   v181 で上書きの経路を 2 本名指しした（ApplyProfile の v44 §5 / respawn）。
//   🔴 経路を 1 本ずつ塞ぐ方針は採らない（次の経路が増えたら同じことが起きる）。
//   代わりに「**上書きされても正しい値が入る**」形にする:
//   機体メッシュを入れ替える唯一の出口（SetGearModel）の最後で、
//   **EVO を着ている機体なら段に対応する EVO モデルを貼り直す**。
//   🔴 着ていない機体（bot・進化前）には一切触らない = 既存の挙動は不変。
void AXGearPawn::ReassertEvoModel(const TCHAR* Why)
{
	if (!bEvoModelActive || EvoModelFile.IsEmpty()) { return; }
	extern UStaticMesh* XGearEvoFindMesh(const FString&);
	if (!XGearEvoFindMesh(EvoModelFile)) { return; }   // 未取込なら触らない（黙って既定にしない）
	const FString Before = ShownMeshName();
	// 🔴 再帰しないよう、貼り直しは ApplyEvoModel の中身だけを使う（旗は既に立っている）
	ApplyEvoModel(EvoModelFile, TEXT("再適用"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[EVO-KEEP] 段を真実源に再適用（%s）｜ 段 %d ｜ %s → %s"),
	       Why, EvoStage, *Before, *ShownMeshName());
}

void AXGearPawn::SetGearModel(const FString& Key)
{
	GearModelKey = Key;
	if (bVisualResolved)
	{
		ApplyGearMesh(Key, /*bWarnIfMissing=*/true);
		// v9.2 機体ライト: PRISM = 発光設計の基準機（紫白・強め）。他は陣営色を維持
		if (UnderGlow)
		{
			if (Key == TEXT("GM_PRISM_01"))
			{
				UnderGlow->SetIntensity(VIS_PrismLightLm);
				UnderGlow->SetLightColor(FColor(190, 150, 255));
			}
			else
			{
				UnderGlow->SetIntensity(VIS_UnderGlowIntensity);
				const bool bPl = Cast<APlayerController>(GetController()) != nullptr;
				UnderGlow->SetLightColor(bPl ? FLinearColor(0.25f, 0.55f, 2.0f).ToFColor(true)
				                             : FLinearColor(2.0f, 0.28f, 0.22f).ToFColor(true));
			}
		}
		UE_LOG(LogTemp, Log, TEXT("[VIS] gear model → %s（ロースター巡回）"), *Key);
	}
	// 🔴 v182 §1: **最後に段を真実源として貼り直す**。
	//   ここが機体メッシュの唯一の出口なので、どの経路から上書きされても
	//   EVO を着ている機体は正しい絵に戻る（経路を 1 本ずつ塞がない）。
	ReassertEvoModel(TEXT("SetGearModel"));
}

void AXGearPawn::ApplyGearScale(float NewScale)
{
	// 【暫定裁定 V9-3】判定も比例（R-3「見た目 = 判定」を維持）: EvolutionScale が SweepR/capsule に
	// そのまま乗る。ClashPower 数式（docs/02 §2.1）に半径項は無く、D-1 カプセルスイープは
	// 半径が変わるだけ = 実装原則不変。影響評価は PROGRESS v9 参照。
	EvolutionScale = NewScale;
	const float RadiusCm = SweepRadiusM() * M2CM;
	Capsule->SetCapsuleSize(RadiusCm, RadiusCm);
	if (Body->GetStaticMesh() && !Body->GetStaticMesh()->GetName().Contains(TEXT("Cylinder")))
	{
		Body->SetWorldScale3D(FVector(EvolutionScale));
		SetBodyBaseZ(-RadiusCm + 12.f);
	}
	else
	{
		// 基本形状（マップにモデル未インポート時）: 円盤の見た目もスイープ円へ追従
		Body->SetRelativeScale3D(FVector(SweepRadiusM() * 2.f, SweepRadiusM() * 2.f, 0.35f));
		SetBodyBaseZ(-RadiusCm + 0.35f * M2CM * 0.5f);
	}
}

void AXGearPawn::UpdateLockOn(APlayerController* PC)
{
	XGEAR_GT_SCOPE("Pawn.UpdateLockOn");
	// v27 リグ: LockTest = 周期的な R 押下相当（**未ロック時の取得のみ**。解除は挙動を汚すのでしない）
	bool bSynthetic = false;
	if (GXGearLockTest > 0.f && !LockTarget.IsValid())
	{
		const double NowT = GetWorld()->GetTimeSeconds();
		if (NowT >= NextLockTestT)
		{
			NextLockTestT = NowT + GXGearLockTest;
			bSynthetic = true;
		}
	}
	const bool bLockKey = PC->IsInputKeyDown(EKeys::R) || bSynthetic;
	if (bLockKey && !bPrevLockKey)
	{
		if (LockTarget.IsValid())
		{
			UE_LOG(LogTemp, Log, TEXT("[LOCK] 解除（R 再押下）"));
			LockTarget = nullptr;
			bLockHard = false;
			LockOccludeT = 0.f;
		}
		else
		{
			// v27 §8b-2.1: **画面中心（カメラ前方）から角距離が最小**の対象。PE を含む。
			// 🔴 機首基準にしない — CAM_V10Pitch −1° + ScreenLift +8.5° で機首と画面は食い違う。
			// 旧規則（距離最小 + PE −5m）は廃止。ただし**影の旧規則**を並走させ、不一致をログに出す
			// = 新規則が実際に効いていることの機械証明（§8b-2.5）。
			const FVector CamPos = Camera ? Camera->GetComponentLocation() : GetActorLocation();
			const FVector CamDir = Camera ? Camera->GetComponentRotation().Vector()
			                              : GetActorForwardVector();
			AActor* Best = nullptr;          // 新規則: 角距離最小
			float BestAng = LOCK_ScreenConeDeg;
			float BestDist = 0.f;
			AActor* OldBest = nullptr;       // 影の旧規則: 距離最小（PE −5m・前方 ±75°）
			float OldBestD = LOCK_RangeM;
			auto Consider = [&](AActor* A, float OldBonusM)
			{
				const FVector To = A->GetActorLocation() - GetActorLocation();
				const float D = To.Size2D() / M2CM;
				if (D > LOCK_RangeM)
				{
					return;
				}
				// 新規則: カメラ前方との 3D 角距離
				const FVector ToCam = (A->GetActorLocation() - CamPos).GetSafeNormal();
				const float Ang = FMath::RadiansToDegrees(
					FMath::Acos(FMath::Clamp(FVector::DotProduct(CamDir.GetSafeNormal(), ToCam),
					                         -1.f, 1.f)));
				if (Ang < BestAng)
				{
					BestAng = Ang;
					BestDist = D;
					Best = A;
				}
				// 影の旧規則（v8.1）: 前方 ±75° / 距離 − ボーナス
				const float Dot = FVector::DotProduct(GetActorForwardVector().GetSafeNormal2D(),
				                                      To.GetSafeNormal2D());
				if (D < OldBestD + OldBonusM && Dot > 0.26f)
				{
					OldBestD = D - OldBonusM;
					OldBest = A;
				}
			};
			for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
			{
				if (It->MobState != EMobState::Dead)
				{
					Consider(*It, 5.f);
				}
			}
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				if (*It != this && !It->IsDying())
				{
					Consider(*It, 0.f);
				}
			}
			for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
			{
				Consider(*It, 0.f);
			}
			LockTarget = Best;
			LockOccludeT = 0.f;
			// §8b-2.3: hard = 一律(1) or 分岐既定(0)で対象が PE のとき。2 = 一律ソフト
			bLockHard = Best && (GXGearLockMode == 1
			                     || (GXGearLockMode == 0 && Cast<AXGearMob>(Best) != nullptr));
			if (Best)
			{
				UE_LOG(LogTemp, Log,
				       TEXT("[LOCK] 選定 %s 角距離 %.1f° 距離 %.0fm mode=%s%s"),
				       *Best->GetName(), BestAng, BestDist,
				       bLockHard ? TEXT("hard") : TEXT("soft"),
				       (OldBest && OldBest != Best)
				           ? *FString::Printf(TEXT("｜🔎 旧規則なら %s（距離 %.0fm）= 規則差が実働"),
				                              *OldBest->GetName(), OldBestD)
				           : TEXT(""));
			}
			else
			{
				UE_LOG(LogTemp, Log, TEXT("[LOCK] 対象なし（円錐 %.0f° / %.0fm 内に候補なし）"),
				       LOCK_ScreenConeDeg, LOCK_RangeM);
			}
		}
	}
	bPrevLockKey = bLockKey;

	// 喪失条件（v27 §8b-2.4）: 死亡/非表示/距離/**遮蔽 N 秒**。
	// 🔴 喪失後に自動で別対象へ再選定しない（勝手に吸い付くと意図しない突撃になる。再選定は R）
	if (AActor* T = LockTarget.Get())
	{
		bool bDrop = FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM > LOCK_BreakM
			|| T->IsHidden();
		if (const AXGearMob* M = Cast<AXGearMob>(T))
		{
			bDrop |= (M->MobState == EMobState::Dead);
		}
		if (const AXGearPawn* P2 = Cast<AXGearPawn>(T))
		{
			bDrop |= P2->IsDying();
		}
		const TCHAR* Why = TEXT("距離/死亡");
		if (!bDrop && Camera)
		{
			FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearLockOcclude), false, this);
			Q.AddIgnoredActor(T);
			FHitResult Hit;
			const bool bBlocked = GetWorld()->LineTraceSingleByChannel(
				Hit, Camera->GetComponentLocation(), T->GetActorLocation(), ECC_Visibility, Q);
			LockOccludeT = bBlocked ? LockOccludeT + GetWorld()->GetDeltaSeconds() : 0.f;
			if (LockOccludeT >= LOCK_OccludeSec)
			{
				bDrop = true;
				Why = TEXT("遮蔽");
			}
		}
		if (bDrop)
		{
			UE_LOG(LogTemp, Log, TEXT("[LOCK] 喪失（%s）— 自動再選定はしない（§8b-2.4）"), Why);
			LockTarget = nullptr;
			bLockHard = false;
			LockOccludeT = 0.f;
		}
	}

	// v10 タスク3: ロックオンの製品表現 = 対象の機体ライト増光 ×VIS_LockBoostMul
	//（水色リング・矢印の非搭載描画は廃止 → 「光の言語」で対象を示す = 機体ライト方針と同軸）
	UPointLightComponent* WantComp = nullptr;
	if (AActor* T2 = LockTarget.Get())
	{
		WantComp = T2->FindComponentByClass<UPointLightComponent>();
	}
	if (WantComp != LockBoostComp.Get())
	{
		if (UPointLightComponent* Old = LockBoostComp.Get())
		{
			Old->SetIntensity(LockBoostOrig);
		}
		LockBoostComp = WantComp;
		if (WantComp)
		{
			LockBoostOrig = WantComp->Intensity;
			WantComp->SetIntensity(LockBoostOrig * VIS_LockBoostMul);
		}
	}

	// 第2段（xgear.HardLock）: 機首の完全追尾 = ステア注入（プレイヤーの左右入力より優先）
	if (AttackRunT > 0.f)
	{
		// v29 改訂3: レール中 = 機首吸着を解除し貫通ベクトルへ固定（旋回に吸われない）
		HndSteer = FMath::Clamp(
			FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, AttackRunYaw) / 20.f, -1.f, 1.f);
	}
	else if (bLockHard && LockTarget.IsValid())
	{
		const FVector To = LockTarget.Get()->GetActorLocation() - GetActorLocation();
		const float DYaw = FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw,
		                                                To.GetSafeNormal2D().Rotation().Yaw);
		HndSteer = FMath::Clamp(DYaw / LOCK_HardSteerDiv, -1.f, 1.f);
	}
}

// 🔴 v44 §1: 旧 StartKillCam（v8 G-5）は撤去。本関数は**監査のみ** — 執行 ±1s のカメラ yaw を記録し、
//   「プレイヤー操作・ロック追従以外でカメラが回っていない」を機械証明する（[CAM-EXEC]）。カメラは一切触らない。
void AXGearPawn::BeginExecCamAudit(const FVector& Loc)
{
	if (bDying || !Cast<APlayerController>(GetController()))
	{
		return;
	}
	ExecCamAuditT = 1.0f;
	ExecCamYaw0 = CamYawSmooth;
	ExecCamInput = 0.f;
	ExecCamForcedDeg = 0.f;
	ExecCamPrevLook = LookYawOffset;
	ExecCamLockAtStart = LockTarget.IsValid();
	UE_LOG(LogTemp, Log, TEXT("[CAM-EXEC] 監査開始（執行 at %.0f,%.0f / yaw0=%.1f / lock=%d）"),
	       Loc.X / M2CM, Loc.Y / M2CM, ExecCamYaw0, ExecCamLockAtStart ? 1 : 0);
}

void AXGearPawn::SnapToGroundTop(const TCHAR* Reason)
{
	// v9.1 不具合18: 上空からの下方トレースで上面へ接地。
	// v9.2 不具合18-2: **XG_DECK タグの床面のみ**にスナップ（結晶・ポスト等の静的オブジェクト上面は
	// 無視リストへ入れて掘り進む = 「中央の結晶の上に乗る」を構造的に排除）
	const FVector XY = GetActorLocation();
	FCollisionQueryParams P(SCENE_QUERY_STAT(XGearSpawnSnap), false, this);
	const FVector From(XY.X, XY.Y, SpawnGroundTraceM * M2CM);
	const FVector To = From - FVector(0, 0, 2.f * SpawnGroundTraceM * M2CM);
	for (int32 It = 0; It < 8; ++It)
	{
		FHitResult Hit;
		if (!GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, P))
		{
			break;
		}
		AActor* HitActor = Hit.GetActor();
		const bool bDeck = HitActor && HitActor->ActorHasTag(FName(TEXT("XG_DECK")));
		if (!bDeck)
		{
			if (!HitActor)
			{
				break;
			}
			P.AddIgnoredActor(HitActor);   // オブジェクト上面 → 除外して下の床を探す
			continue;
		}
		const float TopZ = Hit.ImpactPoint.Z;
		const float WantZ = TopZ + Capsule->GetScaledCapsuleHalfHeight() + HoverHeightM * M2CM;
		const bool bWasUnder = GetActorLocation().Z < TopZ - 50.f;
		SetActorLocation(FVector(XY.X, XY.Y, WantZ), false, nullptr, ETeleportType::TeleportPhysics);
		Movement->Velocity = FVector::ZeroVector;
		SpawnSafetyT = SpawnSafetySec;
		if (Trail)
		{
			Trail->ResetTrail();   // v9.2: テレポート痕の縦積み柱を根絶
		}
		UE_LOG(LogTemp, Warning, TEXT("[SPAWN] %s snap z=%.0fcm（%s / 地上=OK・デッキ=OK%s%s）"),
		       Reason, WantZ, *GetName(), bWasUnder ? TEXT("・地形下から復帰") : TEXT(""),
		       It > 0 ? TEXT("・オブジェクト上面を除外") : TEXT(""));
		return;
	}
	SpawnSafetyT = SpawnSafetySec;
	UE_LOG(LogTemp, Error, TEXT("[SPAWN] %s snap 失敗（デッキ面が見つからない %s）— 地上=NG"),
	       Reason, *GetName());
}

void AXGearPawn::DebugHoldAt(const FVector& Loc, float Sec)
{
	// 不具合14 の検証治具（xgear.ForceAttackSec 専用）: 実プレイ経路では呼ばれない
	DebugHoldTimer = Sec;
	Movement->Velocity = FVector::ZeroVector;
	SetActorLocation(Loc, false, nullptr, ETeleportType::TeleportPhysics);
	// 🔴 v25: **カメラの向きまで固定する**。`SetActorRotation` は機体を回すだけで、
	//    カメラ yaw（`CamYawSmooth`）は移動入力から決まるため、静止させると**スポーン時の
	//    向きのまま残る**（= スポーン位置が巡回するので毎回違う絵になる）。
	//    版間比較の構図ドリフトも、天の扉が写ったり写らなかったりしたのも、これが原因だった。
	CamYawSmooth = GetActorRotation().Yaw;   // BaseYaw はカメラ更新側のローカル（毎フレーム再計算）
	LookYawOffset = 0.f;
	UE_LOG(LogTemp, Warning, TEXT("[SHOT] DebugHoldAt (%.0f, %.0f, %.0f) %.1fs（執行演出の撮影用ホールド）"),
	       Loc.X, Loc.Y, Loc.Z, Sec);
}

// 🔴 v195 追記 §2（Ric 裁定）: 開始演出の操作ロック。位置は動かさない（口の中に居る = 開いた場所）。
void AXGearPawn::StartHold(float Sec)
{
	DebugHoldTimer = Sec;
	if (Movement) { Movement->Velocity = FVector::ZeroVector; }
	bStartHoldArmed = true;
	StartHoldSetSec = Sec;
	StartHoldBeginReal = GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f;
}

void AXGearPawn::ApplyLookOverrides()
{
	// 不具合14: 明度の暫定ノブ。カメラ PP はレベルの F1_PPV より優先ブレンドされるため、
	// -ExecCmds / F2 コンソールから再ビルド・再配置なしで露出とガンマを動かせる。
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !Camera)
	{
		return;
	}
	const bool bEv = GXGearExposureEV > -99.f;
	const bool bGamma = GXGearGamma > 0.f;
	// v27 TURF BLIND（docs/31 §2: プレイヤー = ポストプロセス / ボット = 視認距離 ×mul）
	const bool bBlind = GetWorld()->GetTimeSeconds() < TurfBlindUntil && TurfBlindMul < 1.f;
	const bool bLook = XGearLook::WantsCameraPP();   // 🔴 v201: 質感（トーンカーブ・グレーディング・反射）
	if (!bEv && !bGamma && !bBlind && !bLook)
	{
		Camera->PostProcessBlendWeight = 0.f;   // ノブ未使用 = レベル側 PPV に完全に委ねる
		return;
	}
	FPostProcessSettings& S = Camera->PostProcessSettings;
	Camera->PostProcessBlendWeight = 1.f;
	S.bOverride_DepthOfFieldFstop = bBlind;
	S.bOverride_DepthOfFieldFocalDistance = bBlind;
	if (bBlind)
	{
		S.DepthOfFieldFstop = FMath::Max(0.4f, 4.f * TurfBlindMul);   // 強い球ほど開く
		S.DepthOfFieldFocalDistance = 50.f;                           // 0.5m 先を溶かす
	}
	S.bOverride_AutoExposureMethod = bEv;
	S.bOverride_AutoExposureBias = bEv;
	S.bOverride_AutoExposureApplyPhysicalCameraExposure = bEv;
	if (bEv)
	{
		S.AutoExposureMethod = AEM_Manual;
		S.AutoExposureApplyPhysicalCameraExposure = false;   // EV0 基準（物理カメラの ~EV10 を切る）
		S.AutoExposureBias = GXGearExposureEV;
	}
	S.bOverride_ColorGamma = bGamma;
	if (bGamma)
	{
		S.ColorGamma = FVector4(GXGearGamma, GXGearGamma, GXGearGamma, 1.f);
	}
	XGearLook::ApplyCameraPP(S, GetWorld());   // 🔴 v201: 項目ごとに「上書きする / しない」を毎回書く（LookV 0 で残らない）
}

float AXGearPawn::V51LidGazeTotal()
{
	return V51::LidGazeSec + 1.2f;   // 立ち上がり 0.6 + 保持 + 戻り 0.6
}

// 🔴 v62-8 §5: 王の降臨の注視カメラ（docs/13 §18.9 の 2 件目の例外）
float GXGearKingGazeCam = -1.f;   // 秒（-1 = 設計値 / 0 = 無効）。GameMode からも読む
static FAutoConsoleVariableRef CVarXGearKingGazeCam(
	TEXT("xgear.KingGazeCam"), GXGearKingGazeCam,
	TEXT("v62-8 §5: 王の降臨の注視カメラの保持秒（-1=設計値 1.6s / 0=無効）。操作は凍結しない"),
	ECVF_Default);

float AXGearPawn::V62KingGazeTotal()
{
	const float Hold = (GXGearKingGazeCam >= 0.f) ? GXGearKingGazeCam : V62K::KingGazeCamSec;
	return (Hold <= 0.f) ? 0.f : Hold + V62K::KingGazeCamEnvSec * 2.f;
}

// 🔴 v62-8 §6: 保持アイテムの**使用**を bot からも呼べる 1 本の経路にする。
//   docs/56 類型A（別の駆動源の混入）への構造的な対処 = プレイヤーの G キーも bot も
//   **この同じ関数**を通す。bot 専用の複製を作らない（作れば「bot では出るが実機では出ない」が生まれる）。
bool AXGearPawn::UseHeldMash(const FVector& DirW, const TCHAR* Why)
{
	if (!bMashHeld || !GetWorld()) { return false; }
	const FVector Dir = DirW.IsNearlyZero() ? GetActorForwardVector() : DirW.GetSafeNormal();
	FActorSpawnParameters SPM;
	SPM.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearMashProj* MP = GetWorld()->SpawnActor<AXGearMashProj>(
		AXGearMashProj::StaticClass(),
		GetActorLocation() + FVector(0, 0, 80.f) + Dir * 150.f, Dir.Rotation(), SPM);
	if (!MP) { return false; }
	MP->Init(this, Dir);
	bMashHeld = false;
	UE_LOG(LogTemp, Warning,
	       TEXT("[MASH] 射出 %s（%s）→ 直進 %.0fm/s・射程 %.0fm"),
	       *GetName(), Why ? Why : TEXT("?"), V48::MashProjMps, V48::MashRangeM);
	return true;
}

bool AXGearPawn::UseHeldSemtex(float RangeM, const FVector& DirW, const TCHAR* Why)
{
	if (!bSemtexHeld || !GetWorld()) { return false; }
	const FVector Dir = DirW.IsNearlyZero() ? GetActorForwardVector() : DirW.GetSafeNormal2D();
	FActorSpawnParameters SPX;
	SPX.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearSemtexProj* Proj = GetWorld()->SpawnActor<AXGearSemtexProj>(
		AXGearSemtexProj::StaticClass(),
		GetActorLocation() + FVector(0, 0, 80.f), FRotator::ZeroRotator, SPX);
	if (!Proj) { return false; }
	Proj->Init(this, Dir, FMath::Clamp(RangeM, SMTX_ThrowMinM, SMTX_ThrowMaxM));
	bSemtexHeld = false;
	UE_LOG(LogTemp, Warning, TEXT("[SMTX] 投擲 %s（%s）→ 飛距離 %.0fm"),
	       *GetName(), Why ? Why : TEXT("?"), RangeM);
	return true;
}

// 🔴 v62-13 §2: 直近に「注視をキャンセルする入力」があったか（王の寄りカメラが読む唯一の窓）
bool AXGearPawn::HasRecentInput() const
{
	return GetWorld() && (GetWorld()->GetTimeSeconds() - GazeCancelStamp) < 0.25;
}

void AXGearPawn::StartKingGaze(const FVector& AtW)
{
	const float Total = V62KingGazeTotal();
	if (Total <= 0.f) { return; }   // xgear.KingGazeCam 0 = 無効（演出を入れない選択肢を残す）
	KingGazeT = Total;
	KingGazeAtW = AtW;
	KingGazePeakPct = 0.f;
	KingGazeMinErrDeg = 999.f;
}

// ══════ 🔴 v176: アイドリング前進の**唯一の規則** ══════
//   v175 は PollInput の**末尾**に置いたが、そこは**誰も到達しない**（実測 0 件）。
//   bot は `!PC` で 7738 の return を通り、自動運転は 7752 で返るため、
//   末尾まで来るのは「実キーを持つ人間」だけ。無人ランには人間が居ない。
//   🔴 さらに docs/72 §2.3 は「**bot に効く**」を要求している =
//      末尾に置くこと自体が設計として誤りだった。
//   → 入力が確定した**全ての経路**から、この 1 つの関数を呼ぶ（規則を 3 つに割らない）。
void AXGearPawn::ApplyIdleForward()
{
	extern int32 GXGearIdleFwd;
	using namespace XGearTuning;
	// 🔴 「操作できない状態」では前進しない（既存の停止理由を壊さない）。
	//    凍結 / 撃破 / 転倒 / 検証ホールド は return のままの意味を保つ。
	const bool bCannotAct = bSessionFrozen || bDying || FlipT > 0.f || DebugHoldTimer > 0.f;
	// 🔴 逆キーのブレーキは前進に優先する（既存仕様）。
	// ══════ 🔴 v177: **人間の経路は別の言葉で走っている** ══════
	//   v176 は `MoveInputWorld` だけを見ていたが、人間（handling V2）は
	//   `HndThrottle`（W/S）で走る。MoveInputWorld は V2 では使われない。
	//   → 同じ 1 つの規則が、経路ごとの**言葉**で前進を表す（規則は割らない）。
	if (bHandlingV2)
	{
		// 🔴 S（後退）とブレーキは前進に優先する（既存仕様）。
		const bool bIdleV2 = (GXGearIdleFwd != 0) && !bCannotAct && !bHndBrake
		                     && FMath::IsNearlyZero(HndThrottle);
		bIdleFwdNow = bIdleV2;
		if (bIdleV2) { HndThrottle = V134::IdleFwdK; }
		return;
	}
	const bool bIdle = (GXGearIdleFwd != 0) && !bCannotAct && !bBraking
	                   && MoveInputWorld.IsNearlyZero();
	bIdleFwdNow = bIdle;
	if (bIdle)
	{
		MoveInputWorld = GetActorForwardVector().GetSafeNormal2D() * V134::IdleFwdK;
	}
}

void AXGearPawn::PollInput(float Dt)
{
	MoveInputWorld = FVector::ZeroVector;
	bBraking = false;

	// 不具合16 / 不具合14: セッション終了後・検証ホールド中は全入力を止める（凍結）
	if (bSessionFrozen || DebugHoldTimer > 0.f)
	{
		HndThrottle = 0.f;
		HndSteer = 0.f;
		bHndBrake = false;
		bHndDrifting = false;
		bBotSpinup = false;
		return;
	}

	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		// bot（XGearBotBrain 駆動）: SetBotDrive の値を採用
		MoveInputWorld = BotMoveInput;
		bBraking = bBotBrake;
		ApplyIdleForward();   // 🔴 v176: bot にも効かせる（docs/72 §2.3）
		return;
	}

	// v7.0: 無人スモーク/ベンチ（A-3）— スクリプト入力がプレイヤー入力を置換
	if (GXGearAutoPilot)
	{
		if (GXGearEconSim)
		{
			// 🔴 v43 §8: 経済シムはプレイヤー機も agent 脳（SetBotDrive）= 7 機対称の計器
			MoveInputWorld = BotMoveInput;
			bBraking = bBotBrake;
			ApplyIdleForward();   // 🔴 v176
			return;
		}
		AutoPilot(Dt);
		ApplyIdleForward();   // 🔴 v176
		return;
	}
	if (bHandlingV2)
	{
		PollInputV2(PC, Dt);
		// ══════ 🔴 v177: **ここが人間の経路**。v176 はこの分岐を数えていなかった ══════
		//   v175 で「5 箇所」と数えたが、実際はここを含めて 6 箇所あり、
		//   しかも**人間が通るのはここだけ**だった（他の 3 経路は bot / 台本）。
		//   自動ランの ✅ は人間の経路を 1 度も通っていなかった（§5.53）。
		ApplyIdleForward();
		return;
	}

	// カメラヨー（マウス X）
	float Dx = 0.f, Dy = 0.f;
	PC->GetInputMouseDelta(Dx, Dy);
	// v51 §3 / v62-8 §5: 注視カメラの即キャンセル（プレイヤー主権 = マウス操作 / R / T で復帰）
	const bool bGazeCancel = FMath::Abs(Dx) > 0.15f || FMath::Abs(Dy) > 0.15f
		|| PC->IsInputKeyDown(EKeys::R) || PC->IsInputKeyDown(EKeys::T);
	if (LidGazeT > 0.f && bGazeCancel)
	{
		LidGazeT = FMath::Min(LidGazeT, 0.4f);   // 短い戻り包絡で即復帰
		UE_LOG(LogTemp, Log, TEXT("[KING] 蓋の注視キャンセル（プレイヤー入力 = 主権優先）"));
	}
	if (KingGazeT > 0.f && bGazeCancel)
	{
		KingGazeT = FMath::Min(KingGazeT, V62K::KingGazeCamEnvSec * 0.8f);
		UE_LOG(LogTemp, Log, TEXT("[KING] 降臨の注視キャンセル（プレイヤー入力 = 主権優先）"));
	}
	// 🔴 v62-13 §2: 発現の注視（寄りカメラ）のキャンセルも**同じ条件**を使う。
	//   別の判定を書くと「マウスでは戻るが R では戻らない」のような食い違いが生まれる
	//   （判定は 1 本 = docs/56 類型A「別の駆動源を作らない」の入力版）。
	if (bGazeCancel) { GazeCancelStamp = GetWorld()->GetTimeSeconds(); }
	AddControllerYawInput(Dx * 1.5f);

	// WASD（カメラ相対 / docs/02 §1c.5 KBM 副系）
	const FRotator YawRot(0.f, GetControlRotation().Yaw, 0.f);
	FVector In = FVector::ZeroVector;
	if (PC->IsInputKeyDown(EKeys::W)) { In += FRotationMatrix(YawRot).GetUnitAxis(EAxis::X); }
	if (PC->IsInputKeyDown(EKeys::S)) { In -= FRotationMatrix(YawRot).GetUnitAxis(EAxis::X); }
	if (PC->IsInputKeyDown(EKeys::D)) { In += FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y); }
	if (PC->IsInputKeyDown(EKeys::A)) { In -= FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y); }
	MoveInputWorld = In.GetClampedToMaxSize(1.f);

	bBraking = PC->IsInputKeyDown(EKeys::LeftAlt);   // v87 §1: 製品のブレーキキーを 1 本に揃える（旧系も追従）

	// Space ダッシュ（押した瞬間のみ）
	const bool bDash = PC->IsInputKeyDown(EKeys::SpaceBar);
	if (bDash && !bPrevDash && Energy >= DashEnergyCost)
	{
		const FVector Dir = MoveInputWorld.IsNearlyZero() ? GetActorForwardVector() : MoveInputWorld.GetSafeNormal();
		Movement->AddVelocityCms(Dir * DashImpulseMps * M2CM);
		SpendEnergy(DashEnergyCost);
	}
	bPrevDash = bDash;

	// Q 回転方向反転（docs/02 §2.3: Energy 20 / RPMn −0.30 / CD 2.0s）
	const bool bFlip = PC->IsInputKeyDown(EKeys::Q);
	if (bFlip && !bPrevFlip && SpinFlipTimer <= 0.f && Energy >= SpinFlipEnergy)
	{
		SpinDir *= -1;
		RPMn = FMath::Max(0.f, RPMn - SpinFlipRpmLoss);
		SpendEnergy(SpinFlipEnergy);
		SpinFlipTimer = SpinFlipCooldown;
	}
	bPrevFlip = bFlip;

	// ══════ 🔴 v175 §1（docs/72 §2）: **アイドリング前進** ══════
	//   入力が無い場合も前方向へ進み続ける。逆キーを押し続けない限り止まらない。
	//   🔴 全機同一の係数（docs/72 §2.2 = PRISMFALL に機体固有値は無い）。
	//   🔴 凍結・撃破・転倒・ブレーキ中は進めない（既存の停止理由を壊さない）。
	//   ⚪ `xgear.IdleFwd 0` で v174 までの挙動へ戻せる。
	// 🔴 v176: **なぜ点かないか**を推測しない。条件を 1 つずつ出す。
	ApplyIdleForward();   // 🔴 v176: 人間のキー経路も同じ 1 つの規則を通す
}

void AXGearPawn::UpdateSpinAndEnergy(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.UpdateSpinAndEnergy");
	if (bHandlingV2)
	{
		// ---- docs/18 §2.2 v7.1（設計変更1）/ §4 の v2 モデル（タイマー減算は Tick 共通部） ----
		// Shift = 持続ブースト: 保持中は RPMn→1.0 充填が g(RPMn) で速度に乗り、さらに Movement v2 が
		// 目標速度と上限を ×HND_ChargeSpeedCap（bHndCharging 経由）。上限は Energy 枯渇で自然に来る。
		const bool bCharge = (bBotSpinup || BoostRigT > 0.f) && Energy > 0.f;   // v2: PollInputV2/AutoPilot が Shift をここへ書く（BoostRigT = v199 リグの強制）
		bHndCharging = bCharge;
		if (bCharge)
		{
			float K = KChargeEff();
			if (bHndBrake && HND_bBrakeChargeCoupling)
			{
				K *= HND_BrakeChargeMul;                   // 既定 false（減速チャージは X-GEAR と不整合）
			}
			// 1.0 へ充填（overdrive >1.0 は充填で下げない）
			RPMn = FMath::Min(RPMn + K * Dt, FMath::Max(1.0f, RPMn));
			// 🔴 レートは docs/02 §9 の 12/s が正（docs/18 案 6/s は不採用）。DrainMul は持続時間の体感調整枠
			// 🔴 v199 §2: ブースト持続 = 段（docs/74 §2.3）。消費/s = EnergyMax / xgear.EvoBoostSec[段]。段 1 の既定 = 12/s = v198 までの実値
			SpendEnergy(BoostDrainPerSec() * Dt);
		}
		else if (ShotRegenLockT <= 0.f || RPMn > CruiseEff())
		{
			// 通常: Cruise_eff へ k_relax 0.25/s（v2 の緩和。legacy の drift_rate 0.02 とは別系）
			// v34 [F]: 連射中（ShotRegenLockT）は**上向きの緩和を止める** = 撃つほど失速圏へ近づく
			// （docs/34 §2 の意図。下向き = overdrive 減衰は止めない）
			RPMn = FMath::FInterpConstantTo(RPMn, FMath::Min(CruiseEff(), 1.0f), Dt, HND_KRelax);
		}
		// overdrive（>1.0 の Burst 分）は τ=0.25s で指数減衰
		if (RPMn > 1.0f)
		{
			RPMn = 1.0f + (RPMn - 1.0f) * FMath::Exp(-Dt / HND_BurstTau);
			if (GXGearHndBench && BenchBurstPeak > 0.f && RPMn <= 1.05f)
			{
				UE_LOG(LogTemp, Log, TEXT("[BENCH] burst_peak=%.2f settle_rpm=%.2f"), BenchBurstPeak, RPMn);
				BenchBurstPeak = 0.f;
			}
		}
		if (EnergyRegenTimer > 0.f)
		{
			EnergyRegenTimer -= Dt;
		}
		else
		{
			Energy = FMath::Min(EnergyMax, Energy + EnergyRegenRate * Dt);
		}
		return;
	}

	APlayerController* PC = Cast<APlayerController>(GetController());
	const bool bSpinup = Energy > 0.f && (BoostRigT > 0.f   // v199 リグの強制（ホールド中でも充填を回す）
		|| (((PC && PC->IsInputKeyDown(EKeys::LeftShift)) || (!PC && bBotSpinup))
		    && !bSessionFrozen && DebugHoldTimer <= 0.f));
	bHndCharging = false;   // 持続ブーストは v2 経路のみ（legacy = V-0/VSlice の挙動不変）

	if (bSpinup)
	{
		// overdrive（Burst 由来 >1.0）はスピンアップで下げない（v2 と同流儀）
		RPMn = FMath::Min(RPMn + SpinupRpmGain * Dt, FMath::Max(1.f, RPMn));
		SpendEnergy(BoostDrainPerSec() * Dt);   // 🔴 v199 §2: 段の持続（legacy = bot も同じ 1 本 = AI 対称 docs/43 §5）
	}
	else if (bBraking)
	{
		RPMn = FMath::Max(0.f, RPMn - BrakeRpmLoss * Dt);
	}
	else if (ShotRegenLockT <= 0.f || RPMn > CruiseEff())
	{
		// RPMn は Cruise_eff へ微収束（docs/02 §1.2 / drift_rate 0.02/s）
		// v34 [F]: 連射中は上向き収束を停止（v2 経路と同じ扱い）
		RPMn = FMath::FInterpConstantTo(RPMn, CruiseEff(), Dt, DriftRate);
	}
	// v7.0: Burst 過回転は legacy でも τ=0.25s 減衰（drift_rate 任せだと 1.3→1.0 に 30s 残る）
	if (RPMn > 1.0f)
	{
		RPMn = 1.0f + (RPMn - 1.0f) * FMath::Exp(-Dt / HND_BurstTau);
	}

	if (EnergyRegenTimer > 0.f)
	{
		EnergyRegenTimer -= Dt;
	}
	else
	{
		Energy = FMath::Min(EnergyMax, Energy + EnergyRegenRate * Dt);
	}
}

void AXGearPawn::UpdateFacing(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.UpdateFacing");
	if (MoveInputWorld.IsNearlyZero())
	{
		return;   // 静止中も照準（=向き）は保持される（§1c.5）
	}
	const float TargetYaw = MoveInputWorld.Rotation().Yaw;
	const float Rate = TurnRateDeg * (bBraking ? BrakeTurnMult : 1.f);   // ブレーキ = 急旋回
	const float NewYaw = FMath::FixedTurn(GetActorRotation().Yaw, TargetYaw, Rate * Dt);
	SetActorRotation(FRotator(0.f, NewYaw, 0.f));
}

void AXGearPawn::UpdateVisualSpin(float Dt, int32 Dir, float Rpm)
{
	XGEAR_GT_SCOPE("Pawn.UpdateVisualSpin");
	// 🔴 §2.0: 実回転（20 rev/s）は再現しない。RPMn 比例の低速回転 = アニメーション表現のみ。
	//    判定はこの回転を一切参照しない（分離の検証点）。
	// v3: AddLocalRotation（四元数乗算の毎 Tick 累積）をやめ、絶対角で設定する。
	//     数分×40体で数十万回の乗算を重ねる構造は Transform 劣化の温床（時間差 NaN の候補経路）。
	VisualYawDeg = FMath::Fmod(VisualYawDeg + Dir * Rpm * VisualSpinRps * 360.f * Dt, 360.f);
	// 🔴 v42 §1②: 薙ぎ払いの傾き（機体のロール）を合成。傾く 0.25s → 戻る 0.15s の山形。
	float LungeRoll = 0.f;
	if (BladeLungeT > 0.f)
	{
		const float El = (BLADE_LungeSec + BLADE_LungeReturn) - BladeLungeT;   // 経過
		const float R = (El < BLADE_LungeSec)
		                    ? (El / FMath::Max(BLADE_LungeSec, 0.01f))                       // 傾く
		                    : (1.f - (El - BLADE_LungeSec) / FMath::Max(BLADE_LungeReturn, 0.01f)); // 戻る
		LungeRoll = (float)BladeLungeSign * BLADE_LungeRollDeg * FMath::Clamp(R, 0.f, 1.f);
	}
	// 🔴 v124: 機体を傾けている**入力そのもの**を控える。
	//   合成後の Rotator.Roll を読むと、軸差補正（MeshRotFixQuat）との
	//   オイラー分解で 7〜9° の見かけのロールが出てしまい、
	//   「傾いている」と誤読する（実際に一度そう読んだ）。
	//   傾きの真実源はこの 1 変数だけである。
	// 🔴 v124 / docs/66 §5.2: 舵による傾き（既定 0 = 無効）。
	//   薙ぎ払いの傾きとは**加算**する（薙ぎながら曲がれば両方乗る）。
	//   傾きの向きはカメラのドリフトバンクと同じ符号に揃える（画面内で喧嘩しない）。
	float SteerRoll = 0.f;
	if (GXGearGearBank > 0.f)
	{
		const float Want = -HndSteer * GXGearGearBank;
		GearBankSmooth = FMath::FInterpTo(GearBankSmooth, Want, Dt, 6.f);
		SteerRoll = GearBankSmooth;
	}
	else
	{
		GearBankSmooth = 0.f;
	}
	// ======== 🔴 v131 / docs/67 §2: 被弾の揺れを合成 ============================
	//   🔴 **見た目のみ**。Body（描画メッシュ）にしか入れない。
	//      Capsule（当たり判定）・Headlight（接地を照らす光）は触らない
	//      → v125 と同法で実測して示す（687 標本級）。
	ImpactRollDeg = 0.f;
	ImpactPitchDeg = 0.f;
	ImpactAmpNow = 0.f;
	if (ImpactT > 0.f && ImpactKind >= 0 && ImpactKind < int32(V131::EImpact::Max))
	{
		ImpactT = FMath::Max(0.f, ImpactT - Dt);
		const V131::FImpactSpec& S = V131::Impact[ImpactKind];
		// 残量 u（1 → 0）。減衰は**補間**でカットしない（docs/65 §3.2）
		const float U = FMath::Clamp(ImpactT / FMath::Max(0.01f, ImpactDur), 0.f, 1.f);
		const float Env = FMath::Pow(U, S.Decay);
		const float Phase = (ImpactDur - ImpactT) * S.Hz * 2.f * PI;
		ImpactAmpNow = S.AmpDeg * Env;
		ImpactRollDeg = FMath::Sin(Phase) * ImpactAmpNow * S.RollK * ImpactSide;
		ImpactPitchDeg = FMath::Cos(Phase) * ImpactAmpNow * S.PitchK;
		if (ImpactT <= 0.f) { ImpactKind = -1; }
	}

	BankLungeDeg = LungeRoll;    // 薙ぎ払いの寄与（加算前）
	BankSteerDeg = SteerRoll;    // 舵の寄与
	LungeRoll += SteerRoll;
	GearBankDeg = LungeRoll;     // 画面に出ている合計
	// 不具合22（v10.1）: 軸差吸収は Quat 合成（Yaw∘Fix）。z-up 出力機も水平にスピンする
	// 🔴 v131: 被弾の揺れは**ここだけ**に入る（= Body の相対回転 = 見た目）。
	Body->SetRelativeRotation(
		(FRotator(ImpactPitchDeg, VisualYawDeg, LungeRoll + ImpactRollDeg).Quaternion()
		 * MeshRotFixQuat).Rotator());
	// 🔴 v178 §1a: 回転を書いたその場で水平オフセットを打ち消す。
	//   回転と位置を別の場所で書くと、片方だけ古い値で 1 フレーム残る（それが「ブレ」になる）。
	ApplyPivotFix();
	SamplePivotOrbit(Dt);
}

float AXGearPawn::AngleFactorOf(const FXGearClashParty& Attacker, const FXGearClashParty& Defender)
{
	// 「相手のどこに当てたか」（docs/02 §2.1）: 防御側の正面ベクトルと接触方位の内積で三分割
	const FVector ToAttacker = (Attacker.Location - Defender.Location).GetSafeNormal2D();
	const float Dot = FVector::DotProduct(Defender.Forward.GetSafeNormal2D(), ToAttacker);
	if (Dot >= AngleFrontCos) { return AngleFront; }
	if (Dot <= -AngleFrontCos) { return AngleBack; }
	return AngleSide;
}

float AXGearPawn::PowerOf(const FXGearClashParty& Self, float AngleFactor, float SpinRelative)
{
	// ClashPower = RPMn × MassNorm × AngleFactor × EdgeSharpness × SpinRelative（§2.1）
	return Self.RPMn * (Self.MassRel / MassNormDivisor) * AngleFactor * Self.EdgeSharpness * SpinRelative;
}

void AXGearPawn::ResolveClashes()
{
	// D-3: クラッシュ解決はサーバ権威 + プレイヤー機のみ（bot 間の解決は計測ノイズになるため
	// スパイクでは実行しない — 設計 §5 スコープ外）
	if (!HasAuthority() || !Cast<APlayerController>(GetController()))
	{
		return;
	}

	const FVector Now = GetActorLocation();
	// 🔴 v5.1: クエリ半径にのみ接触マージンを足す。円の接触距離 = 物理ブロックの停止距離のため、
	// 素の半径では「ぶつかって止まった」状態が永遠に検知されなかった（縦切り第1回 L-3=0 の原因）。
	// v29 改訂3-2: アタックラン中は接触窓を拡張（すれ違い速度でのすり抜け防止 = 判定保持の等価）
	float Margin29 = ClashContactMarginM;
	if (AttackRunT > 0.f)
	{
		Margin29 += ARUN_MarginM
			+ FMath::Min(0.6f, GetVelocity().Size2D() / M2CM * ARUN_MarginVelK);
	}
	const float RadiusCm = (SweepRadiusM() + Margin29) * M2CM;

	// v5.3: WorldDynamic を除外（Pickup/WARDEN 本体が候補に混ざり [CLASH] 接触検知のノイズ源だった。
	// クラッシュ対象は全て ECC_Pawn 型。Pickup の取得は Pickup 側のオーバーラップで独立に成立）
	FCollisionObjectQueryParams ObjParams;
	ObjParams.AddObjectTypesToQuery(ECC_Pawn);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(XGearClash), false, this);

	// 検知は二重: ①移動スイープ（すり抜け対策） ②現在位置オーバーラップ（静止・押し付け接触対策。
	// ゼロ距離スイープは接触を返さないことがあるため、①だけでは「押し当てたまま」を取り逃がす）
	TArray<FHitResult> Hits;
	GetWorld()->SweepMultiByObjectType(Hits, PrevLocation, Now, FQuat::Identity, ObjParams,
	                                   FCollisionShape::MakeCapsule(RadiusCm, RadiusCm), Params);
	TArray<FOverlapResult> Overlaps;
	GetWorld()->OverlapMultiByObjectType(Overlaps, Now, FQuat::Identity, ObjParams,
	                                     FCollisionShape::MakeCapsule(RadiusCm, RadiusCm), Params);

	TArray<AActor*> Candidates;
	for (const FHitResult& Hit : Hits)
	{
		Candidates.AddUnique(Hit.GetActor());
	}
	for (const FOverlapResult& Ov : Overlaps)
	{
		Candidates.AddUnique(Ov.GetActor());
	}

	const float TimeNow = GetWorld()->GetTimeSeconds();
	TSet<AActor*> Seen;
	for (AActor* Other : Candidates)
	{
		if (!Other || Seen.Contains(Other))
		{
			continue;
		}
		Seen.Add(Other);

		// ---- v35（docs/36 §4）: PE は**ぶつかると跳ね返る障害物** ----
		// 貫通（通り抜け）と削り（Spin/Clash ダメージ）をともに廃止。位置分離は**毎 tick**
		// （ペア CD で間引くと高速時にめり込む）。反発 e_n は壁バウンスと同系 = 理不尽にしない。
		if (AXGearMob* BounceMob = Cast<AXGearMob>(Other))
		{
			if (BounceMob->MobState != EMobState::Dead && BounceMob->MobState != EMobState::Return)
			{
				const float MobR = BounceMob->GetSimpleCollisionRadius() / M2CM;
				const float MyR = SweepRadiusM();
				const FVector MobLoc = BounceMob->GetActorLocation();
				const float DistM = FVector::Dist2D(Now, MobLoc) / M2CM;
				const float Depth = (MobR + MyR) - DistM;
				FVector N = (Now - MobLoc).GetSafeNormal2D();
				if (N.IsNearlyZero())
				{
					N = -GetActorForwardVector().GetSafeNormal2D();
				}
				if (Depth > 0.f)
				{
					SetActorLocation(GetActorLocation() + N * (Depth + 0.05f) * M2CM);
					const FVector V = GetVelocity();
					const float VN = FVector::DotProduct(FVector(V.X, V.Y, 0.f), -N) / M2CM;
					if (VN > 0.f)
					{
						const float Out = FMath::Max(VN * MOB_BounceEN, MOB_BounceMinMps);
						Movement->AddVelocityCms(N * (VN + Out) * M2CM);
						++GXGearMobBounceN;
						if (VN > 1.0f)
						{
							UE_LOG(LogTemp, Log,
							       TEXT("[HND] PE反発 %s v_n=%.1fm/s → %.1fm/s（e_n %.2f）"),
							       *BounceMob->GetName(), VN, Out, MOB_BounceEN);
							AXGearShardBurst::SpawnBurst(GetWorld(), (Now + MobLoc) * 0.5f,
							                             FLinearColor(1.2f, 0.7f, 0.2f), 0.16f);
						}
					}
					// 貫通検知の常設（docs/36 §4 = 貫通 0 の機械証明。分離後も深部 = 異常）
					if (FVector::Dist2D(GetActorLocation(), MobLoc) / M2CM < MobR * 0.5f)
					{
						++GXGearMobPenetrationN;
						UE_LOG(LogTemp, Error,
						       TEXT("[MOB] 🔴 貫通検知: %s が %s の内部（中心距離 %.2fm < %.2fm）"),
						       *GetName(), *BounceMob->GetName(),
						       FVector::Dist2D(GetActorLocation(), MobLoc) / M2CM, MobR * 0.5f);
					}
				}
			}
			continue;   // PE は Clash 数式に入れない（削り廃止 = docs/36 §4）
		}

		// v27 §8b-2.2: PE は短い再判定間隔（連続アタックの成立条件）。対人 1.8s は不変。
		const float PairCdLimit = Cast<AXGearMob>(Other) ? PEClashCooldown : ClashPairCooldown;
		if (const float* Last = LastClashTime.Find(Other); Last && TimeNow - *Last < PairCdLimit)
		{
			continue;
		}

		// v5.3: クラッシュ対象クラスのみログする（Pickup 等の非対象で接触検知が連発したノイズ対策）
		const bool bClashable = Cast<AXGearPawn>(Other) || Cast<AXGearClashDummy>(Other)
			|| Cast<AXGearShowcaseActor>(Other);
		if (!bClashable)
		{
			continue;
		}

		// 段階ログ①（Ric 要求1）: 接触検知。以降 ②bVSMode=起動時ログ ③算出=CLASH行
		// ④適用=[DMG]行（HP 読み戻しつき） ⑤記録=[LOOP]行 と1段1行で追える
		UE_LOG(LogTemp, Log, TEXT("[CLASH] 接触検知 other=%s dist=%.2fm bVSMode=%s"),
		       *Other->GetName(),
		       FVector::Dist2D(Other->GetActorLocation(), Now) / M2CM,
		       bVSMode ? TEXT("true") : TEXT("false"));

		if (AXGearPawn* OtherPawn = Cast<AXGearPawn>(Other))
		{
			// 二重解決の防止: 相手も解決主体（プレイヤー機）の場合のみ、UniqueID の小さい側が解く
			const bool bOtherResolves = OtherPawn->HasAuthority()
				&& Cast<APlayerController>(OtherPawn->GetController()) != nullptr;
			if (bOtherResolves && GetUniqueID() > OtherPawn->GetUniqueID())
			{
				continue;
			}
			LastClashTime.Add(Other, TimeNow);
			OtherPawn->LastClashTime.Add(this, TimeNow);
			// v34 §3（docs/34 CC 提案・既定）: Spin Burst = **対機体の接触瞬間に自動発動**。
			// 左クリックが射撃（狩り）へ移ったため、決闘（体当たり）の強化として存続する。
			// コスト・CD・overdrive は従来どおり（TryBurst 内）。同フレームの Clash 計算に乗る
			if (TryBurst())
			{
				UE_LOG(LogTemp, Log, TEXT("[HND] Burst 接触時自動（v34 §3 = 決闘の瞬間に回す）"));
			}
			ResolveClashPair(Other, MakeParty(), OtherPawn->MakeParty());
		}
		else if (AXGearClashDummy* Dummy = Cast<AXGearClashDummy>(Other))
		{
			LastClashTime.Add(Other, TimeNow);
			ResolveClashPair(Other, MakeParty(), Dummy->MakeParty());
		}
		else if (AXGearShowcaseActor* Showcase = Cast<AXGearShowcaseActor>(Other))
		{
			// V-0: 巡回体とのプレイヤー Clash 判定のみ有効（Ric 指定。ダメージ適用なしは D-1 と同じ）
			LastClashTime.Add(Other, TimeNow);
			ResolveClashPair(Other, MakeParty(), Showcase->MakeParty());
		}
	}
}

void AXGearPawn::ResolveClashPair(AActor* Other, const FXGearClashParty& Mine, const FXGearClashParty& Theirs)
{
	const float SpinRel = (Mine.SpinDir == Theirs.SpinDir) ? SpinRelSame : SpinRelOpposite;
	float AfMine = AngleFactorOf(Mine, Theirs);
	float AfTheirs = AngleFactorOf(Theirs, Mine);
	// docs/18 §4.2: Burst 中の接触は AF 下限 1.3（数式自体は不変・入力の下駄のみ）
	if (Mine.bBursting)
	{
		AfMine = FMath::Max(AfMine, HND_BurstAFMin);
	}
	if (Theirs.bBursting)
	{
		AfTheirs = FMath::Max(AfTheirs, HND_BurstAFMin);
	}
	const float PMine = PowerOf(Mine, AfMine, SpinRel);
	const float PTheirs = PowerOf(Theirs, AfTheirs, SpinRel);

	const bool bIWin = PMine >= PTheirs;
	const float PWin = bIWin ? PMine : PTheirs;
	const float Delta = FMath::Abs(PMine - PTheirs);                  // Δ ∈ [0, 2.4]（§2.1）
	const float WouldBeHpDmg = KHp * Delta + BaselineChip;            // 算出のみ・適用しない（スコープ外）
	const float KbSpeedMps = KKb * PWin * KbSpeedScaleMps;

	const FVector AwayFromWinner = bIWin
		? (Theirs.Location - Mine.Location).GetSafeNormal2D()
		: (Mine.Location - Theirs.Location).GetSafeNormal2D();

	AXGearPawn* OtherPawn = Cast<AXGearPawn>(Other);
	// v15 検収カウンタ（計測のみ）: 停電中の交戦は「暗闇で戦えたか」の指標
	if (IsPlayerControlled())
	{
		if (AXGearF1GameMode* BF1 = AXGearF1GameMode::Get(GetWorld()); BF1 && BF1->IsBlackout())
		{
			++BlkClashes;
		}
	}
	// v13 E-1: **接触で寄生が移る**（勝敗に関係なく = 押し付けが戦術になる）
	if (OtherPawn)
	{
		if (!TryTransferParasite(OtherPawn))
		{
			OtherPawn->TryTransferParasite(this);
		}
	}
	// 🔴 v47 §3b（Ric 指定・新規）: **保持中の接触起爆** — セムテックスを抱えたまま機体に Clash すると
	//   起爆。相手 = 通常転倒（2.5s）/ **自分 = 無傷**（自爆無効の原則）/ 消費。
	//   双方保持は**対称**（互いに相手の爆発で転倒・両方消費）。「投げるか、抱えて突っ込むか」の二択。
	if (OtherPawn)
	{
		const bool bMineHeld = bSemtexHeld;
		const bool bTheirsHeld = OtherPawn->bSemtexHeld;
		if (bMineHeld || bTheirsHeld)
		{
			if (bMineHeld)
			{
				bSemtexHeld = false;
				OtherPawn->StartFlip(TEXT("接触起爆（相手の保持セムテックス）"));
				AXGearShardBurst::SpawnBurst(GetWorld(), OtherPawn->GetActorLocation(),
				                             FLinearColor(0.72f, 1.6f, 0.22f), 1.2f);
				++XGearSmtx::Stats().ContactDet;
				UE_LOG(LogTemp, Warning,
				       TEXT("[SMTX] 接触起爆 %s → %s 転倒 %.1fs（保持者 %s は無傷・消費 / docs/47 §3b）"),
				       *GetName(), *OtherPawn->GetName(), SMTX_FlipSec, *GetName());
			}
			if (bTheirsHeld)
			{
				OtherPawn->bSemtexHeld = false;
				StartFlip(TEXT("接触起爆（相手の保持セムテックス）"));
				AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
				                             FLinearColor(0.72f, 1.6f, 0.22f), 1.2f);
				++XGearSmtx::Stats().ContactDet;
				UE_LOG(LogTemp, Warning,
				       TEXT("[SMTX] 接触起爆 %s → %s 転倒 %.1fs（保持者 %s は無傷・消費%s）"),
				       *OtherPawn->GetName(), *GetName(), SMTX_FlipSec, *OtherPawn->GetName(),
				       (bMineHeld && bTheirsHeld) ? TEXT(" / 双方保持 = 対称転倒") : TEXT(""));
			}
		}
	}
	AXGearPawn* Loser = bIWin ? OtherPawn : this;
	AXGearPawn* Winner = bIWin ? this : OtherPawn;
	// v14 D-2: 失速の**帰属**を記録する。VULNERABLE への遷移は Clash から数秒遅れるので、
	//   遷移した瞬間にこの窓（SCORE_UpsetWinSec）内の加害者へ遡って加点する。
	if (Loser && Winner && Loser != Winner)
	{
		Loser->LastClashBy = Winner;
		Loser->LastClashAt = GetWorld()->GetTimeSeconds();
		Loser->LastClashRivalScore = Winner->Score;
	}
	// v32 §2 スティール: 「吸収中に他機体の Clash を受けた」を Orb が読む記録（両者に付ける。
	//   方向 = 各自が弾かれる向き = オーブも同じ向きへ飛ぶ = 衝突ベクトル方向の字義どおり）
	if (OtherPawn)
	{
		const float PvpNow = GetWorld()->GetTimeSeconds();
		FVector Away = (GetActorLocation() - OtherPawn->GetActorLocation()).GetSafeNormal2D();
		if (Loser && Winner && Loser != Winner)
		{
			Away = (Loser == this) ? AwayFromWinner.GetSafeNormal2D()
			                       : (-AwayFromWinner).GetSafeNormal2D();
		}
		this->LastPvpClashAt = PvpNow;
		this->LastPvpClashDir = Away;
		OtherPawn->LastPvpClashAt = PvpNow;
		OtherPawn->LastPvpClashDir = -Away;
	}
	const float LoserVBefore = Loser ? Loser->GetVelocity().Size2D() / M2CM : 0.f;
	if (Loser)
	{
		// 🔴 v199 §1: 勝者の段（RELIC 経由でも生存経由でも同じ EvoStage = 段が真実源）が敗者の付与速度を決める
		Loser->ApplyClashLoss(Delta, AwayFromWinner, PWin, Winner ? Winner->EvoStage : 1);
	}
	if (Winner)
	{
		Winner->ApplyClashKnockback(-AwayFromWinner, KbSpeedMps * KbWinnerRatio);
	}
	// 🔴 v57 §2 条件B: **Clash で視線が即時移る**（攻めの報酬 = docs/57 §2）。
	//   どちらが MARKED でも成立する（TryMarkTransfer が中で判定するので両方向を呼ぶ）。
	if (AXGearF1GameMode* MkGM = AXGearF1GameMode::Get(GetWorld()))
	{
		MkGM->TryMarkTransfer(this, OtherPawn, TEXT("Clash 即時"));
		MkGM->TryMarkTransfer(OtherPawn, this, TEXT("Clash 即時"));
	}

	// docs/18 §6: クラッシュ反動（v2 機体のみ / ヒットストップ + 回頭 + 速度損失）
	if (bHandlingV2 || (OtherPawn && OtherPawn->bHandlingV2))
	{
		GetWorld()->GetWorldSettings()->SetTimeDilation(0.05f);
		GXGearHitStopUntilReal = GetWorld()->GetRealTimeSeconds() + HND_HitStop;
		auto Recoil = [](AXGearPawn* P, float Deg, float SpeedMul, const FVector& AwayDir)
		{
			if (!P || !P->bHandlingV2)
			{
				return;
			}
			const float Sign = FMath::Sign(FVector::CrossProduct(P->GetActorForwardVector(), AwayDir).Z);
			P->AddActorWorldRotation(FRotator(0.f, Deg * (Sign == 0.f ? 1.f : Sign), 0.f));
			P->Movement->Velocity *= SpeedMul;
		};
		if (Delta < 0.1f)
		{
			Recoil(this, HND_YawChip, 1.f - HND_SpeedLossWin, AwayFromWinner);
			Recoil(OtherPawn, HND_YawChip, 1.f - HND_SpeedLossWin, -AwayFromWinner);
		}
		else
		{
			Recoil(Winner, HND_YawWinner, 1.f - HND_SpeedLossWin, -AwayFromWinner);
			Recoil(Loser, HND_YawLoser, 1.f - HND_SpeedLossLose, AwayFromWinner);
		}
	}

	// 🔴 v199 §1: 付与の 1 行（敗者が受けた量 = リグが読む。反動（HandlingV2 ×0.85）後の |v| も併記 = 実際に残る速度）
	if (Loser && Loser->LastKnockAt >= 0.f
	    && FMath::IsNearlyEqual(Loser->LastKnockAt, GetWorld()->GetTimeSeconds(), 0.001f))
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[KNOCK] 勝者 %s 段 %d ×%.2f → 敗者 %s: 基準 %.2f → 付与 **%.2f m/s**（上限 %.1f / 壁 %s）"
		            " ｜ 敗者 |v| 前 %.2f → 後 %.2f（反動後）｜ 勝者 |v| %.2f ｜ P %.3f/%.3f AF %.1f/%.1f SpinRel %.2f"),
		       Winner ? *Winner->GetName() : TEXT("?"), Loser->LastKnockWinnerStage,
		       AXGearPawn::EvoKnockMul(Loser->LastKnockWinnerStage), *Loser->GetName(),
		       Loser->LastKnockBaseMps, Loser->LastKnockGivenMps, GXGearKnockCapMps,
		       (Loser->LastKnockGuard != 0)
		           ? *FString::Printf(TEXT("%s %.1fm → 段の上乗せなし"), Loser->LastKnockGuard == 2 ? TEXT("縁") : TEXT("壁"), Loser->LastKnockWallM)
		           : TEXT("なし"),
		       LoserVBefore, Loser->GetVelocity().Size2D() / M2CM,
		       Winner ? Winner->GetVelocity().Size2D() / M2CM : 0.f, PMine, PTheirs, AfMine, AfTheirs, SpinRel);
	}

	// 柱②（縦切り V1 のみ）: ClashPower の結果を適用する（D-1 では算出・表示のみだった）
	if (bVSMode)
	{
		const float LoserDmg = WouldBeHpDmg * HpMax;              // §2.2: k_hp×Δ + baseline_chip
		if (Loser)
		{
			Loser->TakeClashDamage(LoserDmg);
		}
		else if (AXGearClashDummy* LoserDummy = Cast<AXGearClashDummy>(Other); LoserDummy && bIWin)
		{
			LoserDummy->TakeVSDamage(LoserDmg);
		}
		// v35（docs/36 §4）: PE への Clash ダメージ適用は**廃止**（バウンスのみ = ResolveClashes 側）。
		// 旧 LoserMob->TakeMobDamage 分岐はここに在ったが、v34 で既に到達不能（bClashable 外）
		// だったため削除（TakeMobDamage 自体は保存 = HP 系は休眠正典）。
		else if (AXGearShowcaseActor* LoserEnemy = Cast<AXGearShowcaseActor>(Other); LoserEnemy && bIWin)
		{
			LoserEnemy->TakeVSDamage(LoserDmg);   // F-1 ポイントエネミー（bDestructible=false なら no-op）
		}
		if (Winner && Delta < 0.1f)
		{
			Winner->TakeClashDamage(BaselineChip * HpMax);        // 正面同士: 両者チップ（睨み合いは消耗）
		}
		if (AXGearVSGameMode* GM = AXGearVSGameMode::Get(GetWorld()))
		{
			GM->RecordEvent(TEXT("CLASH"));
		}
	}

	// ---- 🔴 v43 §6c 衝突火花の UX: 量/大きさ = 相対速度 3 段・色 = 両機 tint 混合・
	//      衝突法線の円錐散布（ShardBurst 流用 = 新規ライト禁止 v30 規約）+ 微振動（提示のみ）+ 音強弱 ----
	if (OtherPawn)
	{
		// 🔴 relV 実測 0.0（解決フェーズでは速度が消費済み）→ 強度源 = **KbSpeedMps**
		//   （ClashPower から算出済みの衝撃量 = RPM×質量×角度の総和。ゲーム自身の「ぶつかりの強さ」）
		const float RelMps = KbSpeedMps;
		const int32 Tier = (RelMps < 4.f) ? 1 : (RelMps < 8.f) ? 2 : 3;
		const FLinearColor MixCol = (GetTintColor() + OtherPawn->GetTintColor()) * 0.5f;
		const FVector MidLoc = (GetActorLocation() + OtherPawn->GetActorLocation()) * 0.5f;
		FVector ConeAxis = AwayFromWinner + FVector(0.f, 0.f, 0.55f);   // やや上向き = チェイスカムで読める
		// v53 §4a: Clash は**正面衝突**（Impact）= 円錐を絞って前方へ大きく飛散させる。
		//   量・大きさの 3 段（docs/43 §6c）は不変 — 変えるのは散り方と冷え方だけ。
		AXGearShardBurst::SpawnBurst(GetWorld(), MidLoc, MixCol,
		                             0.10f + 0.10f * Tier,          // 大きさ 3 段（0.2/0.3/0.4）
		                             &ConeAxis, 38.f,
		                             0.35f + 0.35f * Tier,          // 量 3 段（×0.7/1.05/1.4）
		                             EXGearSparkKind::Impact);
		// カメラ微振動（4 frame ≈ 0.07s・**提示のみ** = 既存 ShakeTimer の間借り。挙動・照準は不変）
		const float ShakeSec = 0.05f + 0.01f * Tier;
		ShakeTimer = FMath::Max(ShakeTimer, ShakeSec);
		OtherPawn->ShakeTimer = FMath::Max(OtherPawn->ShakeTimer, ShakeSec);
		// 接触音の強弱（tier で音量・180Hz）。🔴 **人間プレイヤーのみ**（v41.1 と同じゲート —
		//   bot ×6 が毎クラッシュ合成音を起動する経路は headless 音声のハング容疑 = iter3 run2 実測）
		if (IsPlayerControlled()) { PlayFeedbackThump(0.25f * Tier, 180.f, TEXT("CLASH")); }
		if (OtherPawn->IsPlayerControlled()) { OtherPawn->PlayFeedbackThump(0.25f * Tier, 180.f, TEXT("CLASH")); }
		UE_LOG(LogTemp, Log, TEXT("[HND] v43 衝突火花 tier=%d relV=%.1fm/s（量×%.2f 大きさ×%.2f）"),
		       Tier, RelMps, 0.35f + 0.35f * Tier, 0.10f + 0.10f * Tier);
	}

	const FString Text = FString::Printf(
		TEXT("CLASH %s vs %s | P=%.3f / %.3f  D=%.3f (max %.2f) | AF=%.1f/%.1f SpinRel=%.2f | wouldbeHP=%.3f kb=%.1fm/s"),
		*GetName(), *Other->GetName(), PMine, PTheirs, Delta, ClashPowerMax,
		AfMine, AfTheirs, SpinRel, WouldBeHpDmg, KbSpeedMps);
	UE_LOG(LogTemp, Log, TEXT("%s | mine(RPMn=%.2f mass=%.2f edge=%.2f spin=%+d) theirs(RPMn=%.2f mass=%.2f edge=%.2f spin=%+d)"),
	       *Text, Mine.RPMn, Mine.MassRel, Mine.EdgeSharpness, Mine.SpinDir,
	       Theirs.RPMn, Theirs.MassRel, Theirs.EdgeSharpness, Theirs.SpinDir);

	NotifyClashResult(Text);
	if (OtherPawn)
	{
		OtherPawn->NotifyClashResult(Text);
	}
}

void AXGearPawn::ApplyClashLoss(float Delta, const FVector& KbDirection, float WinnerPower, int32 WinnerStage)
{
	// 🔴 v131 / docs/67 §2: **単発（中）・最も短い**（衝突の性格）
	ApplyImpactShake(int32(V131::EImpact::Clash), -KbDirection, TEXT("クラッシュ"));
	// 敗者: RPMn ロス + ノックバック（§2.2）。HP ダメージは適用しない（スコープ外）
	RPMn = FMath::Max(0.f, RPMn - KRpmLoss * Delta);
	// ══════ 🔴 v199 §1: ふっとばし力 = 段（docs/74 §2.3）══════
	//   基準 = KKb × PWin × scale（v198 までの値）に**勝者の段の倍率**（xgear.EvoKnock1/2/3）を掛ける。
	//   安全（Ric 指定）: ①上限 xgear.KnockCapMps（段 3 でも盤外へ飛ばさない）
	//                    ②壁際 = 飛ぶ向き xgear.KnockWallProbeM 以内に WorldStatic が在れば段の上乗せを外す（基準のまま）
	//                    ③操作不能は足さない（AddVelocity のみ。抗力 1.4/s で 2s 以内に収まる = リグで実測）
	const float Base = KKb * WinnerPower * KbSpeedScaleMps;
	float Speed = Base * EvoKnockMul(WinnerStage);
	if (GXGearKnockCapMps > 0.f) { Speed = FMath::Min(Speed, GXGearKnockCapMps); }
	float WallM = -1.f;
	int32 Guard = 0;
	if (GXGearKnockWallProbeM > 0.f && GetWorld())
	{
		// 🔴 地形だけを見る（Object Type = WorldStatic）。Channel で撃つと後ろに居る別の機体を「壁」と数えて段の差が消える。
		const FCollisionObjectQueryParams TerrainQ(ECC_WorldStatic);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearKnockWall), false, this);
		const FVector Dir2 = KbDirection.GetSafeNormal2D();
		const FVector From = GetActorLocation() + FVector(0.f, 0.f, 30.f);
		FHitResult H;
		if (GetWorld()->LineTraceSingleByObjectType(H, From, From + Dir2 * GXGearKnockWallProbeM * M2CM, TerrainQ, Q))
		{
			WallM = H.Distance / M2CM;
			Guard = 1;
		}
		else
		{
			// 縁: 飛ぶ先に走行面が無ければ、壁と同じく段の上乗せを外す（地形外へ飛ばさない）
			for (const float StepM : {GXGearKnockWallProbeM * 0.5f, GXGearKnockWallProbeM})
			{
				const FVector A = GetActorLocation() + Dir2 * StepM * M2CM + FVector(0.f, 0.f, 150.f);
				if (!GetWorld()->LineTraceTestByObjectType(A, A - FVector(0.f, 0.f, 800.f), TerrainQ, Q))
				{
					WallM = StepM;
					Guard = 2;
					break;
				}
			}
		}
		if (Guard != 0) { Speed = FMath::Min(Speed, Base); }
	}
	LastKnockBaseMps = Base;
	LastKnockGivenMps = Speed;
	LastKnockWinnerStage = WinnerStage;
	LastKnockWallM = WallM;
	LastKnockGuard = Guard;
	LastKnockAt = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	++KnockN;
	ApplyClashKnockback(KbDirection, Speed);
}

void AXGearPawn::ApplyClashKnockback(const FVector& KbDirection, float SpeedMps)
{
	// A-3 予備ノブ: 免疫中はノックバックを受けない（KnockbackImmunitySec=0 なら常に通す）
	if (KbImmuneTimer > 0.f)
	{
		return;
	}
	Movement->AddVelocityCms(KbDirection * SpeedMps * M2CM);
}

void AXGearPawn::NotifyClashResult(const FString& Text)
{
	LastClashText = Text;
	LastClashFlash = 0.6f;
}

void AXGearPawn::DrawDebug() const
{
	XGEAR_GT_SCOPE("Pawn.DrawDebug");
	// bot 40体で毎フレーム DrawDebug すると計測ノイズになるため、描画はプレイヤー機のみ
	if (!Cast<APlayerController>(GetController()))
	{
		return;
	}

	// 🔴 v10 タスク3（Ric 恒久規約）: ゲームに搭載しない HUD・線は既定で一切描かない。
	// 旧「スイープ円・向き矢印は R-3 可読性装置として常時描画」は本規約で上書き —
	// 進行方向 = 前照灯（タスク2）/ VULNERABLE = ビネット + HUD 警告が製品表現。
	// デバッグ可視化は F1 トグル（xgear.DebugHud）内のみ
	if (!GEngine || (AXGearGameMode::VisualV8Enabled(GetWorld())
	                 && !AXGearGameMode::DebugHudEnabled()))
	{
		return;
	}
	const FVector Loc = GetActorLocation();
	const float RadiusCm = SweepRadiusM() * M2CM;
	const FVector Center(Loc.X, Loc.Y, Loc.Z - RadiusCm + 4.f);
	const FColor Color = (LastClashFlash > 0.f) ? FColor::Red
		: (bVulnerable ? FColor::Orange : FColor::Cyan);
	DrawDebugCircle(GetWorld(), Center, RadiusCm, 48, Color, false, -1.f, 0, 2.f,
	                FVector(1, 0, 0), FVector(0, 1, 0), false);
	DrawDebugDirectionalArrow(GetWorld(), Center, Center + GetActorForwardVector() * RadiusCm,
	                          40.f, FColor::Yellow, false, -1.f, 0, 3.f);
	const float SpeedMps = GetVelocity().Size2D() / M2CM;
	const int32 K = 1000;   // 表示キー（毎フレーム上書き）
	// B-1: HP 50% 以下は点滅強調（「削られている」が視界に入ること）
	FColor HpColor = FColor::Green;
	if (bVSMode && HPn() < 0.5f)
	{
		HpColor = FMath::Fmod(GetWorld()->GetTimeSeconds(), 0.5f) < 0.25f ? FColor::Red : FColor::Yellow;
	}
	GEngine->AddOnScreenDebugMessage(K + 0, 1.f, HpColor,
		FString::Printf(TEXT("RPMn %.2f  Cruise_eff %.2f  HP %.0f/%.0f  Score %.0f"),
			RPMn, CruiseEff(), HP, HpMax, Score));
	GEngine->AddOnScreenDebugMessage(K + 1, 1.f, bHndCharging ? FColor::Cyan : FColor::Green,
		FString::Printf(TEXT("Energy %.0f/%.0f  Speed %.1f m/s  SpinDir %s  FlipCD %.1f%s"),
			Energy, EnergyMax, SpeedMps, SpinDir > 0 ? TEXT("CW") : TEXT("CCW"), SpinFlipTimer,
			bHndCharging ? TEXT("  >> BOOST") : TEXT("")));
	GEngine->AddOnScreenDebugMessage(K + 2, 1.f, FColor::Yellow,
		FString::Printf(TEXT("SweepR %.2f m (R_tip %.2f x evo %.2f)"),
			SweepRadiusM(), SocketRadiusM + BladeLengthM, EvolutionScale));
	GEngine->AddOnScreenDebugMessage(K + 3, 1.f,
		LastClashFlash > 0.f ? FColor::Red : FColor::White,
		LastClashText.IsEmpty() ? TEXT("(no clash yet)") : LastClashText);
	GEngine->AddOnScreenDebugMessage(K + 4, 1.f, FColor::Cyan,
		bHandlingV2
			? TEXT("WASD 走行 / Shift ブースト(トグル) / B ブレーキ / Ctrl+A/D ドリフト / R ロックオン / Space ダッシュ / LMB・E バースト / Q 逆回転 / F1 HUD / F2 コンソール")
			: TEXT("WASD move / Mouse yaw / Shift spinup / Ctrl brake / Space dash / Q spin-flip / F2 console"));
	// D-3 切り分け用: 実行バイナリのタグ / 実際に走っているマップ / NaN リセット累計（増えたら異常）
	GEngine->AddOnScreenDebugMessage(K + 5, 1.f,
		GXGearNaNResetCount > 0 ? FColor::Red : FColor::Silver,
		FString::Printf(TEXT("%s | map=%s | NaNResets=%d | frame=%.1fms"),
			BuildTag, *GetWorld()->GetMapName(), GXGearNaNResetCount, SmoothedFrameMs));

	// 縦切り V1: セッション残時間 + 失速警告（R-3: VULNERABLE はプレイヤーに明示 = §2b.1）
	if (bVSMode)
	{
		if (AXGearVSGameMode* GM = AXGearVSGameMode::Get(GetWorld()))
		{
			// 不具合16: 無制限モード（残り <0）で偽のカウントダウンを出さない
			const float Rem = GM->SessionRemaining();
			GEngine->AddOnScreenDebugMessage(K + 6, 1.f, FColor::White,
				Rem < 0.f ? FString(TEXT("SESSION 無制限"))
				          : FString::Printf(TEXT("SESSION %.0fs 残り"), Rem));
		}
		if (IsImmune())
		{
			GEngine->AddOnScreenDebugMessage(K + 7, 1.f, FColor::Blue,
				FString::Printf(TEXT("IMMUNITY %.1fs"), ImmunityTimer));
		}
		else if (bVulnerable)
		{
			GEngine->AddOnScreenDebugMessage(K + 7, 1.f, FColor::Red,
				bChasedByWarden ? TEXT("!!! WARDEN が来る — 回転を上げろ（Shift）!!!")
				                : TEXT("!! VULNERABLE — 回転を上げろ（Shift）!!"));
		}
	}
}

// ===== v27 ダッシュ再定義（docs/18 §4.1b）==============================================
void AXGearPawn::NotifyGuardianWindup(const FVector& PredictCm, float RadiusM, float WindupSec)
{
	const double Now = GetWorld()->GetTimeSeconds();
	WindupNoticeT = Now;
	WindupFromCm = PredictCm;
	if (DashCDT > 0.f)
	{
		// 🔴 使い所を間違えた頻度の計測（§4.1b-5）。予告は来たが、もう「どけない」
		++DashCdBlockedOnWindup;
		UE_LOG(LogTemp, Log, TEXT("[DASH] CD 中に予告を受けた（残 %.1fs / 累計 %d 回）%s"),
		       DashCDT, DashCdBlockedOnWindup, *GetName());
	}
	if (GXGearDashEscapeTest)
	{
		// 反応遅延 = 決定論ハッシュ（BotNoise と同系 = 再現可能な乱数。Date/rand は使わない）
		const float H = FMath::Frac(FMath::Sin(GetUniqueID() * 12.9898f
		                                       + float(int32(Now * 7.0)) * 78.233f) * 43758.5453f);
		WindupReactDelay = DASH_ReactMinSec + H * (DASH_ReactMaxSec - DASH_ReactMinSec);
		WindupReactAt = Now + WindupReactDelay;
		bWindupDashDone = false;
	}
}

bool AXGearPawn::TriggerDash(const TCHAR* Why)
{
	if (bDying)
	{
		return false;
	}
	if (DashCDT > 0.f || Energy < DashEnergyCost)
	{
		UE_LOG(LogTemp, Log, TEXT("[DASH] 発動不可(%s) CD=%.1fs E=%.0f %s"),
		       Why, DashCDT, Energy, *GetName());
		return false;
	}
	SpendEnergy(DashEnergyCost);
	++GXGearHndDashCount;
	DashCDT = HND_DashCD;
	DashBoostT = HND_DashDur;
	LastDashStartT = GetWorld()->GetTimeSeconds();
	AddRpm(-HND_DashRpm);
	UE_LOG(LogTemp, Log, TEXT("[DASH] 発動(%s) 遅延=%.2fs v=%.1fm/s %s"),
	       Why, WindupReactDelay, GetVelocity().Size2D() / M2CM, *GetName());
	return true;
}

// ===== v27 打ち上げ球 TURF_BALL（docs/31）================================================
void AXGearPawn::ApplyTurfSlow(float Mul, float Sec, const FString& Src)
{
	const double Now = GetWorld()->GetTimeSeconds();
	// D-3: 最強 1 本のみ。弱い球は上書きしない（強い方が生きている間は無視）
	if (Now >= TurfSlowUntil || Mul < TurfSlowMul)
	{
		TurfSlowMul = Mul;
		TurfSlowUntil = Now + Sec;
	}
	else if (FMath::IsNearlyEqual(Mul, TurfSlowMul))
	{
		TurfSlowUntil = FMath::Max(TurfSlowUntil, Now + Sec);   // 同強度は延長のみ
	}
	// D-3 の機械検証: 寄生と同時なら「min 合成（非乗算）」をその場で証明する
	if (HasParasite())
	{
		++XGearTurf::Stats().D3StackChecks;
		const float Eff = DebuffSlowMul();
		const float WouldMultiply = PARA_SpeedMul * TurfSlowMul;
		if (Eff < FMath::Min(PARA_SpeedMul, TurfSlowMul) - 0.001f)
		{
			++XGearTurf::Stats().D3StackViolations;
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] D-3 検証 %s: SLOW=%.2f 寄生=%.2f → 実効=%.2f（乗算なら %.3f）%s"),
		       *GetName(), TurfSlowMul, PARA_SpeedMul, Eff, WouldMultiply,
		       FMath::IsNearlyEqual(Eff, FMath::Min(PARA_SpeedMul, TurfSlowMul))
		           ? TEXT("✅ 最強1本") : TEXT("🔴 規則外"));
	}
}

void AXGearPawn::ApplyTurfBlind(float Mul, float Sec, const FString& Src)
{
	// 🔴 v131 / docs/67 §2: **ゆっくり大きく傾ぐ**（めまいの性格）
	ApplyImpactShake(int32(V131::EImpact::Turf), FVector::ZeroVector, *Src);
	const double Now = GetWorld()->GetTimeSeconds();
	// 強度は最強の 1 本（min）・時間はリフレッシュ（docs/31 §2.1）
	TurfBlindMul = (Now < TurfBlindUntil) ? FMath::Min(TurfBlindMul, Mul) : Mul;
	TurfBlindUntil = FMath::Max(TurfBlindUntil, Now + Sec);
}

float AXGearPawn::DebuffSlowMul() const
{
	const double Now = GetWorld()->GetTimeSeconds();
	float M = 1.f;
	if (HasParasite())
	{
		M = FMath::Min(M, PARA_SpeedMul);
	}
	if (Now < TurfSlowUntil)
	{
		M = FMath::Min(M, TurfSlowMul);
	}
	return M;
}

float AXGearPawn::BlindMul() const
{
	return (GetWorld()->GetTimeSeconds() < TurfBlindUntil) ? TurfBlindMul : 1.f;
}

bool AXGearPawn::TryFireShot(const TCHAR* Why, const FVector* DirOverride)
{
	if (bDying || FlipT > 0.f)   // v35: 転倒中は射出不可（docs/35 §2）
	{
		return false;
	}
	// v34 §2（v35 不変）: 失速圏（RPMn ≤ 0.35）では射出不可 = 弾倉切れ。
	// §2b.2 検算: 移動・ダッシュ・体当たりは残る（手段ゼロにしない）
	if (RPMn <= SentinelAggroThreshold)
	{
		++XGearShot::Stats().DryRefusals;
		if (!bShotDryLogged)
		{
			bShotDryLogged = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHOT] %s 空撃ち（RPMn %.2f ≤ %.2f = 失速圏。回転が弾倉 — 回復を待て）"),
			       *GetName(), RPMn, SentinelAggroThreshold);
		}
		NotifyReject(TEXT("左クリック"), 1, TEXT("弾切れ(RPM 失速圏)"));   // v41.1: 弾切れを体感で返す
		return false;
	}
	// v35 §5: 弾倉 = evo 倍率（+40%/+80% = 発数を増やす → 単価を 1/mult に。registry 表が真実源）
	// 🔴 v43 §4: 弾倉 = evo 倍率 × **機体の射撃軸**（1pt −20% / 3pt ±0 / 5pt +30% = docs/43 §4 表）
	const float Cost = SHOT_RpmCost
		/ (XGearEvoCombat::Row(EvoStage).MagMult * ProfileMagMul(ProfileShotAxis()));
	const float RpmBefore = RPMn;
	RPMn = FMath::Max(0.f, RPMn - Cost);
	XGearShot::Stats().RpmSpent += RpmBefore - RPMn;
	XGearShot::Stats().RpmCostExpected += Cost;
	ShotRegenLockT = SHOT_RegenLockSec;   // [F]-v34: 連射中は受動回復を止める（不変）
	// 🔴 v37 不具合40: v35 の「レイを平面化」（GetSafeNormal2D）が上空射撃を殺していた —
	// 上を向くほど水平残差の方位へ飛び、眼前の PE に即着弾（= 破片が直後に出る）。
	// 機械証拠 = [SHOT-DIAG] 6/6 射でレイ pitch +44〜47° / 実弾道 pitch +0.0°・着弾まで 38ms。
	// 照準レイの成分を捨てない（3D のまま撃つ）。フォールバック機首のみ水平（機首に仰角はない）
	FVector Dir = GetActorForwardVector().GetSafeNormal2D();
	const TCHAR* AimSrc = TEXT("機首");
	if (DirOverride)
	{
		Dir = DirOverride->GetSafeNormal();
		AimSrc = TEXT("指定");
	}
	else if (APlayerController* PCA = Cast<APlayerController>(GetController()))
	{
		// v36（docs/37 §2）: 画面中央固定 → **カーソル位置**のワールドレイへ（フリーカーソル照準）
		float MX = 0.f, MY = 0.f;
		FVector WOrig, WDir;
		if (GetAimScreenPos(PCA, MX, MY)
		    && PCA->DeprojectScreenPositionToWorld(MX, MY, WOrig, WDir))
		{
			const FVector Ray = WDir.GetSafeNormal();
			if (!Ray.IsNearlyZero())
			{
				Dir = Ray;
				AimSrc = TEXT("カーソル");
			}
		}
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearShotProj* Shot = GetWorld()->SpawnActor<AXGearShotProj>(
		AXGearShotProj::StaticClass(),
		GetActorLocation() + Dir * 1.2f * M2CM + FVector(0.f, 0.f, 40.f), FRotator::ZeroRotator, SP);
	if (!Shot)
	{
		return false;
	}
	const FLinearColor Col = GetTintColor();
	Shot->Init(this, Dir, Col);
	// v34 §3: 消灯中も射出可 — 発射の火花で位置が漏れる（対価）。
	// 🔴 v38 §1: マズル火花を**大幅減**（Ric 所見「火花で弾道が見づらい」）= 弾道視認を最優先。
	//   サイズ 0.18 → SHOT_MuzzleFxK（0.06 = ×0.33 目安・CFG）。間引きは 0.25s 維持（撃った合図は残す）。
	//   位置漏れの対価は「消灯中に撃つと火花で漏れる」= 質的に不変（小さくても出れば漏れる）
	if (ShotMuzzleCd <= 0.f)
	{
		ShotMuzzleCd = 0.25f;
		AXGearShardBurst::SpawnBurst(
			GetWorld(), GetActorLocation() + Dir * 1.0f * M2CM + FVector(0.f, 0.f, 60.f),
			Col, SHOT_MuzzleFxK);
	}
	UE_LOG(LogTemp, Log, TEXT("[SHOT] 射出 %s（%s / 照準=%s / RPM %.3f→%.3f / evo%d 単価 %.3f%s）"),
	       *GetName(), Why, AimSrc, RpmBefore, RPMn, EvoStage, Cost,
	       IsStealth() ? TEXT(" / 消灯中 = 発射光で位置が漏れる") : TEXT(""));
	return true;
}

// ---- v35 電磁ネット（docs/36 §2 = 狩り・収入の動詞）------------------------------------
void AXGearPawn::TryLaunchNet(const TCHAR* Why, const FVector* DirOverride)
{
	if (bDying || FlipT > 0.f)
	{
		return;
	}
	if (NetCdT > 0.f)
	{
		++XGearNet::Stats().CdRefusals;
		NotifyReject(TEXT("右クリック"), 0, TEXT("CD"));   // v41.1: ネット CD を体感で返す
		return;
	}
	NetCdT = NET_CdSec;
	FVector Dir = GetActorForwardVector().GetSafeNormal2D();
	if (DirOverride)
	{
		Dir = DirOverride->GetSafeNormal2D();
	}
	else if (APlayerController* PCA = Cast<APlayerController>(GetController()))
	{
		// v36（docs/37 §2）: ネットも**カーソル位置**のワールドレイへ（全武器のカーソルレイ化）
		float MX = 0.f, MY = 0.f;
		FVector WOrig, WDir;
		if (GetAimScreenPos(PCA, MX, MY)
		    && PCA->DeprojectScreenPositionToWorld(MX, MY, WOrig, WDir))
		{
			const FVector Flat = WDir.GetSafeNormal2D();
			if (!Flat.IsNearlyZero())
			{
				Dir = Flat;
			}
		}
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearCaptureNet* Net = GetWorld()->SpawnActor<AXGearCaptureNet>(
		AXGearCaptureNet::StaticClass(),
		GetActorLocation() + Dir * 1.2f * M2CM + FVector(0.f, 0.f, 60.f), FRotator::ZeroRotator, SP);
	if (Net)
	{
		// 🔴 v159 §1 環0「発射」= ここで網が spawn された（自機側）。
		//   bot 側は BotBrain が撃つ直前に数えている（同じ環・同じ式）。
		if (IsPlayerControlled()) { XGearNetFunnel::Ring(0, 0); }
		XGearNetFunnel::Ring((IsPlayerControlled() ? 0 : 1), 1);   // 環1 飛翔開始
		Net->Init(this, Dir, GetTintColor(), NetSizeM());
		UE_LOG(LogTemp, Log, TEXT("[NET] 射出 %s（%s / サイズ %.2fm = evo%d / CD %.1fs）"),
		       *GetName(), Why, NetSizeM(), EvoStage, NET_CdSec);
	}
}

float AXGearPawn::NetSizeM() const
{
	if (GXGearNetRigSizeM > 0.f && IsPlayerControlled())
	{
		return GXGearNetRigSizeM;   // リグ専用。製品経路は evo 表のみ（v39: 捕獲判定からは外れた）
	}
	return XGearEvoCombat::Row(EvoStage).NetSizeM;
}

// ---- v44 §6 アイテムバフ ----
bool AXGearPawn::ItemBoostActive() const
{
	return GetWorld() && GetWorld()->GetTimeSeconds() < ItemBoostUntil;
}
int32 AXGearPawn::EffNetLevel() const
{
	const bool bNet = GetWorld() && GetWorld()->GetTimeSeconds() < ItemNetUntil;
	return FMath::Min(3, NetLevel + (bNet ? V44::ItemNetLvAdd : 0));   // 上限 3 を超えない（docs/44 §6b）
}

float AXGearPawn::NetRiseMps() const
{
	// 🔴 v39 §1: ネット Lv の基準浮上速度。リグ（xgear.NetLvForce 1〜3）で Lv 別実測できる
	// 🔴 v43 §4: ネット軸の浮上倍率（1pt ×0.80 / 3pt ×1.00 / 5pt ×1.30）。運び屋 = 大物を最速で空へ
	const int32 Lv = (GXGearNetLvForce > 0 && IsPlayerControlled()) ? GXGearNetLvForce : EffNetLevel();   // v44 §6: アイテム Lv+1 込み
	return NetRiseByLv(Lv) * ProfileNetRiseMul(ProfileNetAxis());
}

// ---- 🔴 v40 §2 機体トレードオフ profile ------------------------------------------------
// ══════ 🔴 v166 §1（docs/72 §1）: PRISMFALL では**機体の能力差を撤廃**する ══════
//   Ric 原文: 「各能力値の差を設けるシステムは不整合」「機体は自動的に割り当て」。
//   🔴 核心 = **機体はプレイヤーの識別子**。全員が強い機体に偏れば誰が誰か分からなくなる。
//
//   🔴 ここが**唯一の門**。3 軸の実効値は全てこの 3 関数から導かれるので、
//      ここで揃えれば下流（VMaxEff / ネット Lv 上限 / 射撃 KB / 弾倉 / bot の性格）は
//      自動的に同一になる。消費側を 1 つずつ直すと必ず拾い漏れる（docs/56 §3-M）。
//   🔴 registry（gear_profiles.txt）は**消さない**。他モードでは機体固有値が残る
//      （docs/72 §1.4）ので `xgear.GearUniform 0` で元の配分へ戻せる。
// 🔴 v171 §1: 進化で能力値を変えない（docs/73 §1）。0 = 旧値へ戻す。
// 🔴 v175 §1: アイドリング前進（docs/72 §2）。0 = v174 までの挙動。
int32 GXGearIdleFwd = 1;
// 🔴 v177: 到達を画面に出す（Ric が 1 回走れば分かる形）
int32 GXGearIdleFwdHud = 1;
static FAutoConsoleVariableRef CVarXGearIdleFwdHud(
	TEXT("xgear.IdleFwdHud"), GXGearIdleFwdHud,
	TEXT("v177: アイドリング前進の到達を画面に表示（1=出す / 0=消す）"));
static FAutoConsoleVariableRef CVarXGearIdleFwd(
	TEXT("xgear.IdleFwd"), GXGearIdleFwd,
	TEXT("v175 §1: 入力が無くても前進する（1=する / 0=しない）"));

int32 GXGearEvoFlat = 1;
static FAutoConsoleVariableRef CVarXGearEvoFlat(
	TEXT("xgear.EvoFlat"), GXGearEvoFlat,
	TEXT("v171 §1: 進化で能力値を変えない（1=一定 / 0=v170 までの段差）"));
// 段ごとの係数を 1 本の読み口にする（3 箇所に if を書かない = §5.28）
const float* XGearEvoVmax()  { return GXGearEvoFlat ? XGearTuning::EvoFlat1 : XGearTuning::EvoVmaxOld; }
const float* XGearEvoMass()  { return GXGearEvoFlat ? XGearTuning::EvoFlat1 : XGearTuning::EvoMassOld; }
const float* XGearEvoOmega() { return GXGearEvoFlat ? XGearTuning::EvoFlat1 : XGearTuning::EvoOmegaOld; }

// ══════ 🔴 v199 §1/§2: 段が持つアビリティ（docs/74 §2.3 / §4.2）= ふっとばし力・ブースト持続。能力値 4 値ではない ══════
float GXGearEvoKnock1 = 1.0f, GXGearEvoKnock2 = 1.3f, GXGearEvoKnock3 = 1.7f;
static FAutoConsoleVariableRef CVarXGearEvoKnock1(TEXT("xgear.EvoKnock1"), GXGearEvoKnock1,
	TEXT("v199 §1: 段 1 のふっとばし倍率（暫定 1.0 = 基準 = v198 までの値）"));
static FAutoConsoleVariableRef CVarXGearEvoKnock2(TEXT("xgear.EvoKnock2"), GXGearEvoKnock2,
	TEXT("v199 §1: 段 2 のふっとばし倍率（暫定 1.3）"));
static FAutoConsoleVariableRef CVarXGearEvoKnock3(TEXT("xgear.EvoKnock3"), GXGearEvoKnock3,
	TEXT("v199 §1: 段 3 のふっとばし倍率（暫定 1.7）。RELIC 経由でも生存経由でも同じ値（段が真実源）"));
float GXGearKnockCapMps = 14.0f;
static FAutoConsoleVariableRef CVarXGearKnockCapMps(TEXT("xgear.KnockCapMps"), GXGearKnockCapMps,
	TEXT("v199 §1: 敗者に付与する速度の上限[m/s]（段 3 でも盤外へ飛ばさない。0 = 上限なし）"));
float GXGearKnockWallProbeM = 6.0f;
static FAutoConsoleVariableRef CVarXGearKnockWallProbeM(TEXT("xgear.KnockWallProbeM"), GXGearKnockWallProbeM,
	TEXT("v199 §1: 飛ぶ向きにこの距離[m]以内に壁（地形）が在る / 走行面が切れるなら段の上乗せを外す（0 = 無効）"));
// ブースト持続[s] = 満タン（EnergyMax）から枯渇まで Shift を保持できる秒。段 1 の既定 = v198 までの実値（100 / (12 × 1.0) = 8.33s）。
// 🔴 設計の暫定 3.0 / 4.0 / 5.5s（docs/74 §5）は段 1 = 基準（§2.3）と食い違う（基準は 8.33s）ので、**比**（×4/3・×5.5/3）だけ採った。
//   文字どおりにするなら `xgear.EvoBoostSec1 3, xgear.EvoBoostSec2 4, xgear.EvoBoostSec3 5.5`（CFG 1 行・Ric 裁定）。
float GXGearEvoBoostSec1 = XGearTuning::EnergyMax / (XGearTuning::SpinupEnergyCost * XGearTuning::HND_ChargeDrainMul);
float GXGearEvoBoostSec2 = GXGearEvoBoostSec1 * (4.0f / 3.0f);
float GXGearEvoBoostSec3 = GXGearEvoBoostSec1 * (5.5f / 3.0f);
static FAutoConsoleVariableRef CVarXGearEvoBoostSec1(TEXT("xgear.EvoBoostSec1"), GXGearEvoBoostSec1,
	TEXT("v199 §2: 段 1 の Shift ブースト持続（満タン→枯渇）[s]。既定 = v198 までの実値 100/12 = 8.33（docs/74 §2.3 段 1 = 基準）"));
static FAutoConsoleVariableRef CVarXGearEvoBoostSec2(TEXT("xgear.EvoBoostSec2"), GXGearEvoBoostSec2,
	TEXT("v199 §2: 段 2 の持続[s]（既定 = 基準 ×4/3 = 11.1）"));
static FAutoConsoleVariableRef CVarXGearEvoBoostSec3(TEXT("xgear.EvoBoostSec3"), GXGearEvoBoostSec3,
	TEXT("v199 §2: 段 3 の持続[s]（既定 = 基準 ×5.5/3 = 15.3）"));
int32 GXGearEvoFlatProbe = 0;
static FAutoConsoleVariableRef CVarXGearEvoFlatProbe(TEXT("xgear.EvoFlatProbe"), GXGearEvoFlatProbe,
	TEXT("v199 §2 陰性対照: 1 = v_max を段ごとに +1% ずらす（EVOFLAT が ❌ になること。製品は 0）"));

float AXGearPawn::EvoKnockMul(int32 Stage)
{
	switch (FMath::Clamp(Stage, 1, 3))
	{
	case 2: return GXGearEvoKnock2;
	case 3: return GXGearEvoKnock3;
	default: return GXGearEvoKnock1;
	}
}

float AXGearPawn::EvoBoostSec(int32 Stage)
{
	const int32 S = FMath::Clamp(Stage, 1, 3);
	const float Sec = (S == 3) ? GXGearEvoBoostSec3 : (S == 2) ? GXGearEvoBoostSec2 : GXGearEvoBoostSec1;
	return FMath::Max(0.5f, Sec);
}

float AXGearPawn::BoostDrainPerSec() const
{
	return XGearTuning::EnergyMax / EvoBoostSec(EvoStage);
}

int32 AXGearPawn::KnockN = 0;

void AXGearPawn::LogEvoFlat4(const TCHAR* Site)
{
	// 🔴 docs/74 §4.2: 「能力値」= 最高速・旋回・質量・HP の 4 値。段で変えない。ゲートはこの 4 値だけを見る。
	//   スケールは判定外（機体スケールの門 [SCALEFAIL] が別に見る）。式は走りと同じ関数を呼ぶ（書き写さない）。
	using namespace XGearTuning;
	const int32 SaveE = EvoStage;
	float V[3] = {}, O[3] = {}, M[3] = {}, H[3] = {}, Sc[3] = {};
	for (int32 e = 1; e <= 3; ++e)
	{
		EvoStage = e;
		V[e - 1] = VMaxEff();
		O[e - 1] = Omega0Eff();
		M[e - 1] = MassEff();
		H[e - 1] = HpMax;   // HP 上限 = 定数（段の経路は無い。Tuning.h の EvoHp[] は未使用 = 休眠）
		Sc[e - 1] = EvolutionScale;
	}
	EvoStage = SaveE;
	auto Flat = [](const float* A, float Tol) { return FMath::IsNearlyEqual(A[0], A[1], Tol) && FMath::IsNearlyEqual(A[1], A[2], Tol); };
	const bool bFlat = Flat(V, 0.01f) && Flat(O, 0.01f) && Flat(M, 0.01f) && Flat(H, 0.01f);
	UE_LOG(LogTemp, Warning,
	       TEXT("[EVOFLAT] 🔴 段をまたいだ能力値 4 値（%s）: v_max %.3f/%.3f/%.3f（式 HndClass.VMax×EvoVmax[段]×profile×item×slow%s）"
	            " ｜ 旋回 ω0 %.1f/%.1f/%.1f（HndClass.Omega0×EvoOmega[段]×v91）｜ 質量 %.2f/%.2f/%.2f（HndClass.Mass×EvoMass[段]）"
	            " ｜ HP上限 %.0f/%.0f/%.0f（HpMax 定数 = 段の経路なし・Tuning.EvoHp[] は未使用）"
	            " ｜ 参考 スケール %.3f/%.3f/%.3f（判定外 = 機体スケールの門）｜ EvoFlat=%d Probe=%d ｜ %s"),
	       Site, V[0], V[1], V[2], GXGearEvoFlatProbe ? TEXT("×(1+0.01·(段−1))〔陰性対照〕") : TEXT(""),
	       O[0], O[1], O[2], M[0], M[1], M[2], H[0], H[1], H[2], Sc[0], Sc[1], Sc[2],
	       GXGearEvoFlat, GXGearEvoFlatProbe,
	       bFlat ? TEXT("ALL PASS") : TEXT("FAIL 段で能力値が変わる"));
}

void AXGearPawn::LogEvoBoost()
{
	using namespace XGearTuning;
	const float S1 = EvoBoostSec(1), S2 = EvoBoostSec(2), S3 = EvoBoostSec(3);
	const bool bStep = (S1 < S2 - 0.01f) && (S2 < S3 - 0.01f);
	UE_LOG(LogTemp, Warning,
	       TEXT("[EVO-BOOST] 🔴 ブースト持続 = 段（満タン %.0f → 枯渇・式 EnergyMax / xgear.EvoBoostSec[段] = 消費/s・走りと同じ BoostDrainPerSec）:"
	            " 段1 **%.2fs**（%.2f/s）/ 段2 **%.2fs**（%.2f/s）/ 段3 **%.2fs**（%.2f/s）｜ 段差 %s"),
	       EnergyMax, S1, EnergyMax / S1, S2, EnergyMax / S2, S3, EnergyMax / S3,
	       bStep ? TEXT("✅ あり（1 < 2 < 3）") : TEXT("❌ なし（段で同じ = docs/74 §4.2 違反）"));
}

int32 GXGearGearUniform = 1;
static FAutoConsoleVariableRef CVarXGearGearUniform(
	TEXT("xgear.GearUniform"), GXGearGearUniform,
	TEXT("v166 §1: PRISMFALL = 機体の能力差を撤廃（1=全機同一 / 0=registry の配分）"));

// 同一時の値 = BALANCE の 3/3/3（合計 9 の規約を保ったまま、配分の差だけを消す）
static constexpr int32 XGEAR_UNIFORM_AXIS = 3;

int32 AXGearPawn::ProfileSpeedAxis() const
{
	return (GXGearGearUniform != 0) ? XGEAR_UNIFORM_AXIS
	                                : XGearProfiles::Get(ProfileIdx).Speed;
}
int32 AXGearPawn::ProfileNetAxis() const
{
	return (GXGearGearUniform != 0) ? XGEAR_UNIFORM_AXIS
	                                : XGearProfiles::Get(ProfileIdx).Net;
}
int32 AXGearPawn::ProfileShotAxis() const
{
	return (GXGearGearUniform != 0) ? XGEAR_UNIFORM_AXIS
	                                : XGearProfiles::Get(ProfileIdx).Shot;
}
int32 AXGearPawn::ProfileNetCapLv() const  { return ProfileNetCap(ProfileNetAxis()); }

// ══════ 🔴 v173: EVO の入れ替え機構（唯一の口）══════
//   登録簿のファイル名から uasset を引き、Body のメッシュだけを差し替える。
//   🔴 **原点も回転も触らない**（GEAR_* は Anchor=Center で受け入れ済み / docs/13 §24）。
//      触ると段をまたいだ瞬間に「飛ぶ・沈む・回る」が起きる。
//   🔴 uasset が無いときは**黙らない**（docs/13 §12 = silent skip の禁止）。
bool AXGearPawn::ApplyEvoModel(const FString& FileName, const FString& Color)
{
	// `leviathan2.glb` → `LEVIATHAN2`（取り込みキー）
	FString Key = FileName;
	Key.RemoveFromEnd(TEXT(".glb"));
	Key = Key.ToUpper().Replace(TEXT("-"), TEXT("_"));

	// ══════ 🔴 v174: **名前で当てない**（GEAR_08 が他機のマスクを着た型の根治）══════
	//   🔴 v179 §2b: 引き当ては `XGearEvoFindMesh` の 1 本へ寄せた。
	//      ラベル（未取込の表示）・押下・probe が**同じ口**を見るため
	//      （2 つあると「ラベルは取込済みと言うのに押すと出ない」が起きる）。
	extern UStaticMesh* XGearEvoFindMesh(const FString&);
	UStaticMesh* M = XGearEvoFindMesh(FileName);
	if (!M)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[EVO-SWAP] 🔴 uasset が無い: /Game/XGear/AI/%s/（%s / 色 %s）"
		            " — **まだ取り込んでいない**。黙って見送らない（docs/13 §12）"),
		       *Key, *FileName, *Color);
		// 🔴 v179 §2b: **画面にも出す**。ログだけでは Ric の前で「何も起きない」になる。
		// 🔴 画面のテキストに絵文字を使わない（小フォントに無く豆腐になる = 上の註）
		// ══════ 🔴 v181 §(c): **失敗したとき画面に何が残っているか**を言う ══════
		//   Ric の所見「infinity3 → leviathan」の正体はここである可能性が高い。
		//   差し替えに失敗すると**前のモデルがそのまま残る**ので、
		//   押した名前（infinity3）と画面のもの（直前に着た leviathan）が食い違う。
		//   🔴 推測で終わらせない。**画面に残っているメッシュの実名**をログと画面に出す。
		const FString StillOn = ShownMeshName();
		UE_LOG(LogTemp, Warning,
		       TEXT("[PROV-MATCH] 要求 **%s** → 🔴 **未取込のため差し替わらず**、"
		            "画面には **%s** が残っている ｜ "
		            "= 押した名前と画面のものが食い違う（v181 §(c) の正体）"),
		       *FileName, *StillOn);
		EvoNoticeText = FString::Printf(
			TEXT("[未取込] %s は取り込まれていません（画面は %s のまま）"),
			*FileName, *StillOn);
		EvoNoticeT = V179::NoticeSec;
		NotifyReject(TEXT("EVO"), 0, TEXT("未取込"));
		return false;
	}
	EvoNoticeText = FString::Printf(TEXT("着せ替え: %s"), *FileName);
	EvoNoticeT = V179::NoticeSec;
	// 🔴 v182 §1: **段を真実源にするための記録**（どの経路から上書きされても戻せる）
	bEvoModelActive = true;
	EvoModelFile = FileName;
	EvoModelColor = Color;   // v197 §2: 段が上がったら同じ家族の段 N モデルへ
	// ══════ 🔴 v181 §(b): **一致検査** — 画面に出たものが登録簿の指すファイルか ══════
	//   sha256 は glb の同一性を示すが、**uasset から glb の sha は再計算できない**。
	//   そこで 2 層で言う:
	//     層① 台帳の sha256（登録簿が指すファイルの同一性。Python が実測）
	//     層② 画面のメッシュが**その glb 由来か**
	//
	//   🔴 層② の指標として **tris を使うのは誤りだった**（v181 で実測して捨てた）:
	//      取込（Nanite / LOD / 溶接）が三角形数を**変える**。12/12 すべてで減っており
	//      （比 0.49〜0.89）、既知の正しい組でも必ず落ちる = 同一性ではなく
	//      **取込の挙動**を測っていた。落ち続ける検査は信用を失う（CLAUDE.md §6）。
	//      → 取込を跨いで保たれる量に替える:
	//        (a) **uasset 名 = `<KEY>_ai`**（取込が glb のファイル名から作る = 由来の直接の証拠）
	//        (b) **バウンズの比**（スケール不変。取込で x:y:z の比は変わらない）
	//      tris は**情報として併記**する（隠さない。取込の減り方が分かる）。
	{
		const FXGearProv& Pv = XGearProvOf(FileName);
		const int32 UTris = M->GetNumTriangles(0);
		const int32 UVerts = M->GetNumVertices(0);
		const FString WantName = Pv.bValid ? (Pv.Key + TEXT("_ai")) : FString();
		const bool bNameOk = Pv.bValid && M->GetName().Equals(WantName, ESearchCase::IgnoreCase);
		// バウンズ比（長辺で正規化して比較）
		const FVector E3 = M->GetBounds().BoxExtent * 2.f;
		const float UMax = FMath::Max3(E3.X, E3.Y, E3.Z);
		const FVector PSpan(Pv.SpanX, Pv.SpanY, Pv.SpanZ);
		const float PMax = FMath::Max3(PSpan.X, PSpan.Y, PSpan.Z);
		float RatioErr = -1.f;
		if (UMax > KINDA_SMALL_NUMBER && PMax > KINDA_SMALL_NUMBER)
		{
			// 🔴 軸は conform で入れ替わる（y-up 化）ので、**ソートした比**で比べる。
			float U[3] = { E3.X / UMax, E3.Y / UMax, E3.Z / UMax };
			float Q[3] = { PSpan.X / PMax, PSpan.Y / PMax, PSpan.Z / PMax };
			Algo::Sort(U); Algo::Sort(Q);
			RatioErr = FMath::Max3(FMath::Abs(U[0] - Q[0]), FMath::Abs(U[1] - Q[1]),
			                       FMath::Abs(U[2] - Q[2]));
		}
		const bool bShapeOk = (RatioErr >= 0.f && RatioErr <= 0.05f);
		UE_LOG(LogTemp, Warning,
		       TEXT("[PROV-MATCH] 要求 **%s** → 画面のメッシュ **%s**（期待 %s）｜ 台帳 %s"
		            " ｜ sha256(原本) %s ｜ 名前 %s ｜ バウンズ比 誤差 %.3f %s"
		            " ｜ tris 台帳 %.0f / uasset %d（取込で ×%.2f）"
		            " ｜ verts 台帳 %.0f / uasset %d ｜ %s"),
		       *FileName, *M->GetName(), Pv.bValid ? *WantName : TEXT("—"),
		       Pv.bValid ? *Pv.Key : TEXT("🔴 台帳に無い"),
		       Pv.bValid ? *Pv.SourceSha.Left(16) : TEXT("—"),
		       bNameOk ? TEXT("OK") : TEXT("🔴 NG"),
		       RatioErr, bShapeOk ? TEXT("OK") : TEXT("🔴 NG"),
		       Pv.Tris, UTris, Pv.Tris > 0.0 ? double(UTris) / Pv.Tris : 0.0,
		       Pv.Verts, UVerts,
		       !Pv.bValid ? TEXT("🔴 **未測定**（台帳が無いので一致を言えない）")
		                  : ((bNameOk && bShapeOk)
		                         ? TEXT("✅ 一致（この glb から来たメッシュが出ている）")
		                         : TEXT("🔴 **FAIL 不一致** = 別のメッシュを描いている")));
	}
	if (!Body) { return false; }
	Body->SetStaticMesh(M);
	// 🔴 v183 §1: **材も一緒に差し替える**（メッシュだけでは既定機の材が残る）。
	ApplyGearMaterial(Key);
	// 🔴 材を差し替えた**後**に出す。
	//   初版はこの行を関数の手前に置いており、**差し替え前の材**を報告していた
	//   （= 1 手遅れ。計器が自分の処置を見ていなかった / §5.31 の変種）。
	UE_LOG(LogTemp, Warning, TEXT("[PROV-TEX] %s ｜ %s"), *FileName, *ShownMaterialInfo());

	// ══════ 🔴 v174: **足元を揃える**（EVO で固定すべきものは足元）══════
	//   原本の底面 y は -0.349〜-0.412 とばらついており（6.3cm）、
	//   同じ actor 原点でメッシュだけ替えると**段をまたいだ瞬間に沈む／浮く**。
	//   → メッシュの**実バウンズ底面**を読み、Body の相対 Z で打ち消す。
	//     資産側を直さなくても揃い、今後のモデルにも自動で効く（Anchor=Feet 相当）。
	{
		extern int32 GXGearPivotFix;
		const FBoxSphereBounds B = M->GetBounds();
		const float BottomLocal = B.Origin.Z - B.BoxExtent.Z;   // ローカル（スケール前）
		const float S = Body->GetRelativeScale3D().Z;
		// 🔴 v178 §1a: Z（足元）はこの経路の規則のまま。XY は回転中心の補正が決める。
		SetBodyBaseZ(-BottomLocal * S);
		UE_LOG(LogTemp, Warning,
		       TEXT("[EVO-SWAP] 差し替え **%s**（%s / 色 %s）｜ 足元合わせ 底面 %.1f → 相対Z %+.1f cm"
		            " ｜ 回転中心 重心(%.2f, %.2f) バウンズ中心(%.2f, %.2f) 隔たり %.2f cm（補正=%d）"),
		       *M->GetName(), *FileName, *Color, BottomLocal * S, -BottomLocal * S,
		       PivotCentroidLocal.X, PivotCentroidLocal.Y,
		       PivotBoundsLocal.X, PivotBoundsLocal.Y,
		       (PivotCentroidLocal - PivotBoundsLocal).Size(), GXGearPivotFix);
	}
	return true;
}


// ══════════ 🔴 v178 §1a: 回転中心の補正（水平）══════════
// Ric 原文: 「leviathan は正三角形で回転体ではない。重心がバウンディングボックスの
//             中心と一致せず、旋回時にブレる」
//
// 機構（v174 の足元合わせと**同じ型**を水平へ広げる）:
//   Body は Capsule（= root = 当たり判定）に付いており、スピンも旋回も
//   **actor 原点を通る鉛直軸**まわりに回る。メッシュの水平中心がその軸から外れていれば、
//   見た目の中心は原点のまわりを**半径 |オフセット| の円**で回る = ブレ。
//   → 相対回転を書いたその場で、相対位置に −R·(S·C) を入れて打ち消す。
//
// 🔴 資産は直さない（原本も uasset も触らない）。メッシュを差し替えれば自動で測り直す
//    ので、**次に置かれるモデルにも効く**。
// 🔴 測る点と直す点を同じにしない（さもないと残差 0 が構造的に出て、何も証明しない）:
//      直す = 重心（面積重み・物理的な釣り合いの点 = Ric の語の「重心」）
//      測る = バウンズ中心（独立量）＋ 重心
//    三角形では両者は原理的に一致しないので、バウンズ中心側には**必ず残差が出る**。
//    それが「残るブレ」であり、数で報告する。
namespace
{
	struct FXGearPivot { FVector2D Centroid, BoundsC; bool bFromVerts = false; };

	// メッシュごとに 1 度だけ測る（頂点走査は重い。差し替えのたびに走らせない）
	const FXGearPivot& XGearPivotOf(UStaticMesh* M)
	{
		static TMap<TWeakObjectPtr<UStaticMesh>, FXGearPivot> Cache;
		static FXGearPivot Zero;
		if (!M) { return Zero; }
		if (const FXGearPivot* Hit = Cache.Find(M)) { return *Hit; }
		FXGearPivot P;
		const FBoxSphereBounds B = M->GetBounds();
		P.BoundsC = FVector2D(B.Origin.X, B.Origin.Y);
		P.Centroid = P.BoundsC;   // 頂点が採れなければバウンズ中心で代替（黙らずに言う）
		// 面積重みの重心を描画データから。三角形ごとに面積 × 重心を足す。
		if (const FStaticMeshRenderData* RD = M->GetRenderData())
		{
			if (RD->LODResources.Num() > 0)
			{
				const FStaticMeshLODResources& LOD = RD->LODResources[0];
				const FPositionVertexBuffer& VB = LOD.VertexBuffers.PositionVertexBuffer;
				FIndexArrayView Idx = LOD.IndexBuffer.GetArrayView();
				const int32 NV = int32(VB.GetNumVertices());
				const int32 NI = Idx.Num();
				if (NV > 0 && NI >= 3)
				{
					double WSum = 0.0, Cx = 0.0, Cy = 0.0;
					for (int32 i = 0; i + 2 < NI; i += 3)
					{
						const int32 i0 = int32(Idx[i]), i1 = int32(Idx[i + 1]), i2 = int32(Idx[i + 2]);
						if (i0 >= NV || i1 >= NV || i2 >= NV) { continue; }
						const FVector3f A = VB.VertexPosition(i0);
						const FVector3f Bv = VB.VertexPosition(i1);
						const FVector3f Cv = VB.VertexPosition(i2);
						const double Area = 0.5 * double(FVector3f::CrossProduct(Bv - A, Cv - A).Size());
						if (Area <= 0.0) { continue; }
						WSum += Area;
						Cx += Area * double(A.X + Bv.X + Cv.X) / 3.0;
						Cy += Area * double(A.Y + Bv.Y + Cv.Y) / 3.0;
					}
					if (WSum > 0.0)
					{
						P.Centroid = FVector2D(float(Cx / WSum), float(Cy / WSum));
						P.bFromVerts = true;
					}
				}
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PIVOT] %s を測った: 重心(%.2f, %.2f) / バウンズ中心(%.2f, %.2f)"
		            " ｜ 隔たり **%.2f cm**（ローカル）｜ %s"),
		       *M->GetName(), P.Centroid.X, P.Centroid.Y, P.BoundsC.X, P.BoundsC.Y,
		       (P.Centroid - P.BoundsC).Size(),
		       P.bFromVerts ? TEXT("面積重み（頂点から）")
		                    : TEXT("🔴 頂点が採れずバウンズ中心で代替（面積重みではない）"));
		Cache.Add(M, P);
		return Cache[M];
	}
}

int32 GXGearPivotFix = 1;
static FAutoConsoleVariableRef CVarXGearPivotFix(
	TEXT("xgear.PivotFix"), GXGearPivotFix,
	TEXT("v178 §1a: 回転中心の補正（0=補正なし〔v177 と一致〕/ 1=重心を軸へ / 2=バウンズ中心を軸へ）"));

// 🔴 v178 §1c: 回転速度をスロットルに比例させる（Ric 裁定）。
//   0 = v177 と一致（常に ω0）。下限は「ブレーキで舵が死なない」ための CFG。
int32 GXGearOmegaThrottle = 1;
static FAutoConsoleVariableRef CVarXGearOmegaThrottle(
	TEXT("xgear.OmegaThrottle"), GXGearOmegaThrottle,
	TEXT("v178 §1c: 回転速度をスロットルに比例（1=比例 / 0=v177 と一致）"));
float GXGearOmegaFloor = V179::OmegaThrFloor;
static FAutoConsoleVariableRef CVarXGearOmegaFloor(
	TEXT("xgear.OmegaFloor"), GXGearOmegaFloor,
	TEXT("v179 §2a: 回転速度の下限係数（既定 0.20 = ブレーキ中でも ω0 の 20% は残す / v178 は 0.40）"));
// 🔴 v179 §2a（Ric 裁定）: 比例 → **累乗**。n は CFG（1.0 で v178 の線形）。
float GXGearOmegaPow = V179::OmegaThrPow;
static FAutoConsoleVariableRef CVarXGearOmegaPow(
	TEXT("xgear.OmegaPow"), GXGearOmegaPow,
	TEXT("v179 §2a: 回転速度のスロットル累乗 n（既定 2.0 / 1.0 = v178 の線形）"));

// 🔴 **係数の規則はこの 1 本**（movement も実効値ゲートもここを呼ぶ）。
//   2 箇所に式を書くと、片方だけ累乗になって「ゲートは通るが走りは線形」になる（§5.28）。
float XGearOmegaThrK(float Throttle)
{
	const float T = FMath::Min(1.f, FMath::Abs(Throttle));
	return FMath::Max(GXGearOmegaFloor, FMath::Pow(T, FMath::Max(0.01f, GXGearOmegaPow)));
}

// 🔴 v181: **一致の判定はこの 1 本**（[PROV-MATCH] ログも INSPECT の画面も同じものを呼ぶ）。
//   v181 の途中で、ログだけ新しい指標に直して**画面が古い指標のまま**になった（§5.28 を自分で踏んだ）。
//   指標 = ① uasset 名 = <KEY>_ai ② バウンズ比（ソート済み・スケール不変）。
//   🔴 tris は使わない（取込が ×0.49〜0.89 に変える = 同一性ではなく取込を測ってしまう）。
bool AXGearPawn::ProvMatches(const FXGearProv& Pv, float& OutRatioErr, bool& bOutNameOk) const
{
	OutRatioErr = -1.f;
	bOutNameOk = false;
	const UStaticMesh* M = ShownMesh();
	if (!Pv.bValid || !M) { return false; }
	bOutNameOk = M->GetName().Equals(Pv.Key + TEXT("_ai"), ESearchCase::IgnoreCase);
	const FVector E3 = M->GetBounds().BoxExtent * 2.f;
	const float UMax = FMath::Max3(E3.X, E3.Y, E3.Z);
	const FVector PSpan(Pv.SpanX, Pv.SpanY, Pv.SpanZ);
	const float PMax = FMath::Max3(PSpan.X, PSpan.Y, PSpan.Z);
	if (UMax <= KINDA_SMALL_NUMBER || PMax <= KINDA_SMALL_NUMBER) { return false; }
	float U[3] = { E3.X / UMax, E3.Y / UMax, E3.Z / UMax };
	float Q[3] = { PSpan.X / PMax, PSpan.Y / PMax, PSpan.Z / PMax };
	Algo::Sort(U); Algo::Sort(Q);
	OutRatioErr = FMath::Max3(FMath::Abs(U[0] - Q[0]), FMath::Abs(U[1] - Q[1]),
	                          FMath::Abs(U[2] - Q[2]));
	return bOutNameOk && OutRatioErr <= 0.05f;
}

// ══════ 🔴 v183 §1: **画面のメッシュが読んでいる材とテクスチャの実体** ══════
//   v182 で 3 家族が同じ青紫になった。マスクも MIC も作ったのに色相が出ない。
//   🔴 容疑を並べる前に、**一番上流**を見る: そのメッシュは何の材を着ていて、
//      その材はどのテクスチャを読んでいるのか。
//      infinity が leviathan のテクスチャを読んでいれば、ここで分かる。
FString AXGearPawn::ShownMaterialInfo() const
{
	const UStaticMeshComponent* B = Body;
	if (!B) { return TEXT("(Body 無し)"); }
	UMaterialInterface* MI = B->GetMaterial(0);
	if (!MI) { return TEXT("(材が無い)"); }
	FString Out = FString::Printf(TEXT("材=%s"), *MI->GetName());
	// 🔴 v184: **パラメータ名を決め打たない**。v183 は `BaseColorTex` だけを引いて
	//   「パラメータ無し」と報告したが、実際の名前は `BaseTex` だった（= 計器の誤り）。
	//   名前の候補を順に試し、**どの名前で引けたか**も一緒に出す。
	//   🔴 引けなかったときは候補を列挙する（黙って空欄にしない）。
	static const TCHAR* BaseNames[] = { TEXT("BaseTex"), TEXT("BaseColorTex"),
	                                    TEXT("BaseColor"), TEXT("Albedo") };
	bool bFound = false;
	for (const TCHAR* N : BaseNames)
	{
		UTexture* Tex = nullptr;
		if (MI->GetTextureParameterValue(FName(N), Tex) && Tex)
		{
			// 🔴 v184: **sRGB と圧縮設定も出す**。
			//   色が沈む/転ぶ典型は「色テクスチャが linear 扱いで取り込まれている」こと。
			//   名前の違い（Color_* / tripo_node_*_BaseColor）で取込側の推定が外れうる。
			const UTexture2D* T2 = Cast<UTexture2D>(Tex);
			Out += FString::Printf(TEXT(" / %s=%s[sRGB=%d comp=%d %dx%d]"), N, *Tex->GetName(),
			                       Tex->SRGB ? 1 : 0, int32(Tex->CompressionSettings),
			                       T2 ? T2->GetSizeX() : -1, T2 ? T2->GetSizeY() : -1);
			bFound = true;
			break;
		}
	}
	if (!bFound)
	{
		Out += TEXT(" / 基本色=🔴(どの候補名でも引けない: BaseTex/BaseColorTex/BaseColor/Albedo)");
	}
	UTexture* Msk = nullptr;
	if (MI->GetTextureParameterValue(FName(TEXT("EmissiveMask")), Msk) && Msk)
	{
		Out += FString::Printf(TEXT(" / EmissiveMask=%s"), *Msk->GetName());
	}
	else
	{
		Out += TEXT(" / EmissiveMask=🔴(無し)");
	}
	float Mul = -1.f;
	if (MI->GetScalarParameterValue(FName(TEXT("GearEmissiveMul")), Mul))
	{
		Out += FString::Printf(TEXT(" / GearEmissiveMul=%.2f"), Mul);
	}
	else
	{
		Out += TEXT(" / GearEmissiveMul=🔴(無し)");
	}
	return Out;
}

// 🔴 v181: 出所表示のための読み口（描画メッシュの実体）。
UStaticMesh* AXGearPawn::ShownMesh() const { return Body ? Body->GetStaticMesh() : nullptr; }
FString AXGearPawn::ShownMeshName() const
{ const UStaticMesh* M = ShownMesh(); return M ? M->GetName() : FString(TEXT("(メッシュ無し)")); }
int32 AXGearPawn::ShownTris() const
{ const UStaticMesh* M = ShownMesh(); return M ? M->GetNumTriangles(0) : -1; }
int32 AXGearPawn::ShownVerts() const
{ const UStaticMesh* M = ShownMesh(); return M ? M->GetNumVertices(0) : -1; }

void AXGearPawn::SetBodyBaseZ(float Z)
{
	BodyBaseZ = Z;
	ApplyPivotFix();
}

void AXGearPawn::ApplyPivotFix()
{
	if (!Body) { return; }
	// 🔴 メッシュが替わったら**ここで**測り直す。
	//   「差し替えた側が測り直しを呼ぶ」形にすると、呼び忘れた経路だけ前のモデルの
	//   オフセットを着たまま回る（= 黙って効かない / 不具合42 と同型）。
	//   この 1 本が毎フレーム現物を見るので、**次に置かれるモデルにも自動で効く**。
	UStaticMesh* Cur = Body->GetStaticMesh();
	if (PivotMeshSeen.Get() != Cur)
	{
		PivotMeshSeen = Cur;
		const FXGearPivot& Pv = XGearPivotOf(Cur);
		PivotCentroidLocal = Pv.Centroid;
		PivotBoundsLocal = Pv.BoundsC;
		bPivotCentroidMeasured = Pv.bFromVerts;
		PivotOrbitCentroid.Reset();
		PivotOrbitBounds.Reset();
	}
	FVector2D Use = FVector2D::ZeroVector;
	if (GXGearPivotFix == 1)      { Use = PivotCentroidLocal; }
	else if (GXGearPivotFix == 2) { Use = PivotBoundsLocal; }
	// 相対回転（スピン + 軸差補正 + 揺れ）を通した後の位置で打ち消す。
	// 回転は毎フレーム変わるので、位置も毎フレーム作り直す（焼き込めない）。
	const FVector S = Body->GetRelativeScale3D();
	const FVector Local(Use.X * S.X, Use.Y * S.Y, 0.f);
	const FVector Rotated = Body->GetRelativeRotation().RotateVector(Local);
	Body->SetRelativeLocation(FVector(-Rotated.X, -Rotated.Y, BodyBaseZ));
}

// 🔴 旋回中に「見た目の中心」が描く軌跡の半径を**実測**する。
//   Capsule が root なので actor 原点 = 回転軸。原点からの水平距離がそのまま軌跡半径。
//   並進は差で消えるので、走りながら測っても混ざらない。
void AXGearPawn::SamplePivotOrbit(float Dt)
{
	if (!Body || !GetWorld()) { return; }
	// 旋回していないときの標本は入れない（止まっていれば半径は定義できるが、
	// Ric の問いは「旋回中に描く軌跡」なので、回っている間だけ数える）
	const float YawRate = FMath::Abs(GetActorRotation().Yaw - PivotLastYaw) / FMath::Max(Dt, 1e-4f);
	PivotLastYaw = GetActorRotation().Yaw;
	const bool bSpinning = FMath::Abs(VisualYawDeg - PivotLastVisYaw) > 0.01f;
	PivotLastVisYaw = VisualYawDeg;
	if (YawRate < 5.f && !bSpinning) { return; }

	const FTransform& T = Body->GetComponentTransform();
	const FVector Origin = GetActorLocation();
	const FVector Cw = T.TransformPosition(FVector(PivotCentroidLocal.X, PivotCentroidLocal.Y, 0.f));
	const FVector Bw = T.TransformPosition(FVector(PivotBoundsLocal.X, PivotBoundsLocal.Y, 0.f));
	PivotOrbitCentroid.Add(FVector2D(Cw.X - Origin.X, Cw.Y - Origin.Y).Size());
	PivotOrbitBounds.Add(FVector2D(Bw.X - Origin.X, Bw.Y - Origin.Y).Size());
	if (PivotOrbitCentroid.Num() > 4096) { PivotOrbitCentroid.RemoveAt(0, 512, EAllowShrinking::No); }
	if (PivotOrbitBounds.Num() > 4096)   { PivotOrbitBounds.RemoveAt(0, 512, EAllowShrinking::No); }

	PivotLogT -= Dt;
	if (PivotLogT > 0.f) { return; }
	PivotLogT = 2.0f;
	auto Med = [](TArray<float> A) -> float
	{
		if (A.Num() == 0) { return -1.f; }
		A.Sort();
		return A[A.Num() / 2];
	};
	auto Mx = [](const TArray<float>& A) -> float
	{
		float M = -1.f; for (float V : A) { M = FMath::Max(M, V); } return M;
	};
	// 当たり判定との隔たりも同時に出す（R-3 見た目=判定。Capsule は原点中心・半径対称）
	UE_LOG(LogTemp, Warning,
	       TEXT("[PIVOT-ORBIT] %s 補正=%d ｜ 軌跡半径 重心 中央 **%.2f** 最大 %.2f cm"
	            " / バウンズ中心 中央 **%.2f** 最大 %.2f cm ｜ 標本 %d"
	            " ｜ ローカル隔たり 重心(%.2f, %.2f) バウンズ(%.2f, %.2f)"
	            " ｜ 重心が当たり判定の軸から %.2f cm %s"),
	       IsPlayerControlled() ? TEXT("自機") : TEXT("bot "), GXGearPivotFix,
	       Med(PivotOrbitCentroid), Mx(PivotOrbitCentroid),
	       Med(PivotOrbitBounds), Mx(PivotOrbitBounds),
	       PivotOrbitCentroid.Num(),
	       PivotCentroidLocal.X, PivotCentroidLocal.Y,
	       PivotBoundsLocal.X, PivotBoundsLocal.Y,
	       Med(PivotOrbitCentroid),
	       bPivotCentroidMeasured ? TEXT("（重心 = 面積重み実測）")
	                              : TEXT("🔴（重心が採れずバウンズ中心で代替中）"));
}

void AXGearPawn::ApplyProfile(int32 Idx, const TCHAR* Why)
{
	ProfileIdx = FMath::Clamp(Idx, 0, XGearProfiles::Num() - 1);
	// 🔴 v167 §3: ここに在った塗りは**撤去**した。
	//   毎 tick の 1 本だけが識別色を書く（同じ事実を 2 箇所に書かない / docs/56 §5.28）。
	//   v166 は 3 箇所が書いていて、互いに塗り戻していた。
	// 選択時は evo・ネット Lv をリセット（性能持ち越しなし = §3c / docs/26 Q5 M-1 と両立）
	// 🔴 v197 §2: respawn もここを通る。段をどうするかは**執行の規則**（xgear.EvoDeathRule）が決めるので、
	//   ゲージが入口のときは段をここで戻さない（a = 段は維持 / docs/74 §4.4）。ゲージ OFF = v196 までの挙動。
	if (GXGearEvoGaugeOn == 0)
	{
		EvoStage = 1;
	}
	OrbCount = 0;
	OrbProgress = 0.f;
	OrbTotalF = 0.f;
	NetLevel = FMath::Min(1, ProfileNetCapLv());   // 開始 Lv1（上限は profile が決める）
	const XGearProfiles::FProfile& P = XGearProfiles::Get(ProfileIdx);
	// 🔴 v71 / docs/62 §1: **装備枠 1 つ**を確定する。
	//   自機 = `xgear.KsEquip`（-1 なら §1.4 の推奨に従う）/ bot = 抽選（§1 指示）。
	//   🔴 推奨は**強制ではない**。cvar が立っていればそちらが勝つ。
	//   解放は保存未実装のため `xgear.KsAllUnlocked`（既定 1 = 全解放）で代用する。
	{
		extern int32 XGearKsRecommendFor(const FString&);
		extern const TCHAR* XGearKsKindLabel(int32);
		extern int32 GXGearKsAllUnlockedRef();
		extern int32 GXGearKsEquipRef();
		const int32 Rec = XGearKsRecommendFor(P.Id);
		int32 Pick;
		if (IsPlayerControlled())
		{
			Pick = (GXGearKsEquipRef() >= 0) ? GXGearKsEquipRef() : Rec;
		}
		else
		{
			// bot も 1 つ持つ（抽選でよい = 指示）。決定論にするため profile と名前で振る
			Pick = FMath::Abs(static_cast<int32>(GetFName().GetNumber()) + ProfileIdx) % 3;
		}
		if (GXGearKsAllUnlockedRef() == 0) { Pick = 0; }   // 未解放なら初期装備のみ
		Pick = FMath::Clamp(Pick, 0, 2);
		EquippedKs = static_cast<EXGearKsKind>(Pick);
		KsRecommend = Rec;   // 推奨は profile に紐づくのでここで保持（再解決時に使う）
		if (!bKsEquipLogged || true)
		{
			bKsEquipLogged = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[BOT-ITEM] %s（%s / profile %s）装備=**%s** / 推奨=%s%s"),
			       *GetName(), IsPlayerControlled() ? TEXT("自機") : TEXT("bot"),
			       *P.Id, XGearKsKindLabel(Pick), XGearKsKindLabel(Rec),
			       (Pick != Rec) ? TEXT("（推奨と異なる = 強制していない証拠）") : TEXT(""));
		}
	}
	// 🔴 v44 §5: 見た目=性能 — profile 行 i ↔ 実寸ランク i の機体キーを**結合**（リグの機体固定中は従来）
	// ══════ 🔴 v181 §(c): **ここが「押した名前と画面のものが食い違う」の正体** ══════
	//   実測（INSPECT の実写とログ）:
	//     06:54:56 [EVO-SWAP] 差し替え DISASTAR3_SLP_ai   ← 着せ替えは成功している
	//     06:54:58 [GEAR] GM_EVO_01 …                      ← 2 秒後に**上書きされた**
	//   経路 = ApplyProfile → v44 §5（GearModelKey != 実寸ランクのキー）→ SetGearModel
	//          → ApplyGearMesh → Body のメッシュが profile 既定へ戻る。
	//   🔴 これは**未取込かどうかと無関係**で、EVO の着せ替え**全件**に起きる。
	//      Ric の「infinity3 → leviathan」も、この上書きで説明がつく。
	//   処置（本版は INSPECT の中だけ）: 見ている間は上書きしない。
	//   🔴 試合側の挙動には触れていない（v44 §5 はそのまま）。
	//      試合中にも同じ上書きが起きるかは**別途測る**（v182 へ明示的に送る）。
	{
		extern bool XGearInspectLive(const UWorld*);
		if (XGearInspectLive(GetWorld()))
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[PROV-MATCH] INSPECT 中なので v44 §5 の機体キー再適用を**見送った**"
			            "（見ているモデルを上書きしない / 試合側は不変）"));
		}
		else
		{
		extern int32 GXGearPinGearKey;
		if (GXGearPinGearKey < 0)
		{
			float SpanM = 0.f;
			const FString& MKey = XGearSizeRankKey(ProfileIdx, &SpanM);
			if (GearModelKey != MKey)
			{
				SetGearModel(MKey);
			}
		}
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[PROFILE] %s → %s（%s / 速度%d ネット%d〔Lv 上限 %d〕 射撃%d / 合計 %d）%s"),
	       *GetName(), *P.Name, Why, P.Speed, P.Net, ProfileNetCapLv(), P.Shot,
	       P.Speed + P.Net + P.Shot,
	       IsPlayerControlled() ? TEXT("") : TEXT("〔AI〕"));
	// ══════════════════════════════════════════════════════════════════
	// 🔴 v109 §1: **実効値**を 1 行で出す（profile の 1〜5 ではなく、**実際のゲーム量**）。
	//   由来 = v107/v108 で「3 軸が実挙動と一致するか」を測れなかった。
	//   設定値を読んでも「効いているか」は分からない（docs/56 §3-P）。
	//   🔴 **8 機を同条件で並べて順位で確かめる**ための素データをここで出す。
	{
		const XGearProfiles::FProfile& PR = XGearProfiles::Get(ProfileIdx);
		UE_LOG(LogTemp, Warning,
		       TEXT("[GEARMETER] %s profile(速%d 網%d 射%d) → 実効: "
		            "**VMax %.2f m/s** / **射程 ×%.3f** / **ネットLv上限 %d** / 合計 %d"),
		       *PR.Name, PR.Speed, PR.Net, PR.Shot,
		       VMaxEff(), ProfileShotMul(PR.Shot), ProfileNetCapLv(),
		       PR.Speed + PR.Net + PR.Shot);
	}
}

// ---- v35 押し出す銃の被弾側（docs/36 §1）------------------------------------------------
float AXGearPawn::ApplyPushback(const FVector& Dir, float Mps)
{
	// v38 §6: 水平ノックバックの単一適用点（HP には触れない）。ショット/ブレード共通。
	// ※ KB は水平のみ（機体は接地兵器 — 仰角射撃 v37 でも打ち上げない = 意図的な 2D）
	Movement->AddVelocityCms(Dir.GetSafeNormal2D() * Mps * M2CM);
	return Mps;
}

float AXGearPawn::ApplyShotKnockback(const FVector& RayDir, float Mul)
{
	// 射線方向へのインパルス（撃たれてきた方向の反対へ飛ぶ）。HP には一切触れない。
	// v36: Mul = 距離減衰（docs/37 §3）。RPM チップは呼び出し側（近接帯のみ）が別途適用する
	return ApplyPushback(RayDir, SHOT_KnockbackMps * FMath::Clamp(Mul, 0.f, 1.f));
}

// ===== v38 §6 近接ブレード（docs/38 §6）: 機体の刃を展開・回転させ 4m 内の機体を斬る =====
//   強 KB(12m/s) + RPM チップ中(0.06)。HP は削らない（死の経路 = 執行のみ）。PE/Guardian/王 無効。
//   Energy 消費 + CD（v27 §A: 二重に縛らないよう Energy は 1 回・CD は再使用制限のみ）。
// 🔴 v42 §0: カーソル位置から同定する（球体問題の決着 = 推測でなく実測）。docs/42 §0c・docs/13 §17.4。
void AXGearPawn::WhatIsThat()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return;
	}
	// ① カーソル → ワールドレイ → ライントレースで「カーソルの先に何があるか」を同定
	float MX = 0.f, MY = 0.f;
	FVector WOrig, WDir;
	if (GetAimScreenPos(PC, MX, MY) && PC->DeprojectScreenPositionToWorld(MX, MY, WOrig, WDir))
	{
		FHitResult Hit;
		FCollisionQueryParams Q;
		Q.AddIgnoredActor(this);
		Q.bTraceComplex = true;
		const FVector End = WOrig + WDir.GetSafeNormal() * 200000.f;   // 2km
		if (GetWorld()->LineTraceSingleByChannel(Hit, WOrig, End, ECC_Visibility, Q) && Hit.GetActor())
		{
			AActor* A = Hit.GetActor();
			const FVector Sz = A->GetComponentsBoundingBox().GetSize();
			FString MeshName = TEXT("-");
			if (UStaticMeshComponent* SMC = A->FindComponentByClass<UStaticMeshComponent>())
			{
				if (SMC->GetStaticMesh()) { MeshName = SMC->GetStaticMesh()->GetName(); }
			}
			float LightLm = -1.f; FString LightCol = TEXT("-");
			if (UPointLightComponent* PL = A->FindComponentByClass<UPointLightComponent>())
			{
				LightLm = PL->Intensity; LightCol = PL->GetLightColor().ToString();
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[WHATISTHAT] 🎯 カーソル命中: class=%s actor=%s mesh=%s 実寸=(%.1f,%.1f,%.1f)m "
			            "at (%.0f,%.0f,%.0f)m 距離 %.0fm / 点光 lm=%.0f col=%s"),
			       *A->GetClass()->GetName(), *A->GetName(), *MeshName,
			       Sz.X / M2CM, Sz.Y / M2CM, Sz.Z / M2CM,
			       A->GetActorLocation().X / M2CM, A->GetActorLocation().Y / M2CM,
			       A->GetActorLocation().Z / M2CM, Hit.Distance / M2CM, LightLm, *LightCol);
		}
		else
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[WHATISTHAT] カーソル trace 命中なし（空/半透明/発光のみ = コリジョン無し）→ 前方走査を参照"));
		}
	}
	// ② 前方コーンの大型アクタを列挙（自己同定 = 同構図で「候補」を推測でなく列挙）
	const FVector Fw = GetActorForwardVector().GetSafeNormal();
	const FVector Me = GetActorLocation();
	int32 N = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* A = *It;
		if (!A || A == this) { continue; }
		const FBox B = A->GetComponentsBoundingBox();
		if (!B.IsValid) { continue; }
		const float SizeM = B.GetSize().GetMax() / M2CM;
		if (SizeM < 3.f) { continue; }                      // 大型のみ
		const FVector To = A->GetActorLocation() - Me;
		const float DistM = To.Size() / M2CM;
		if (DistM > 400.f) { continue; }
		if (FVector::DotProduct(To.GetSafeNormal(), Fw) < 0.2f) { continue; }   // 前方 ~78° 内
		FString MeshName = TEXT("-");
		if (UStaticMeshComponent* SMC = A->FindComponentByClass<UStaticMeshComponent>())
		{
			if (SMC->GetStaticMesh()) { MeshName = SMC->GetStaticMesh()->GetName(); }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[WHATISTHAT] 前方大型#%d: class=%s mesh=%s 実寸 %.1fm at (%.0f,%.0f,%.0f)m 距離 %.0fm"),
		       ++N, *A->GetClass()->GetName(), *MeshName, SizeM,
		       A->GetActorLocation().X / M2CM, A->GetActorLocation().Y / M2CM,
		       A->GetActorLocation().Z / M2CM, DistM);
		if (N >= 14) { break; }
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[WHATISTHAT] 前方大型アクタ %d 件（>3m・前方 ~78°・400m 内）= 球体の候補一覧"), N);
	// 🔴 v42 §0: 空/太陽の同定（カーソル trace が「命中なし=発光のみ」の時の真犯人候補）。
	//   クリーム球体は「地平線・非コリジョン・クリーム色」= 太陽 disc（SkyAtmosphere/SkySphere）の疑い。
	//   クラス名で空・太陽・光源を列挙し、DirectionalLight の向き（= 太陽の方角）を出す。
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* A = *It;
		if (!A) { continue; }
		const FString Cls = A->GetClass()->GetName();
		const bool bSky = Cls.Contains(TEXT("Sky")) || Cls.Contains(TEXT("Atmosphere"))
		                  || Cls.Contains(TEXT("Sun")) || Cls.Contains(TEXT("DirectionalLight"));
		if (!bSky) { continue; }
		const FRotator R = A->GetActorRotation();
		FString Emis = TEXT("-");
		if (UStaticMeshComponent* SMC = A->FindComponentByClass<UStaticMeshComponent>())
		{
			if (SMC->GetStaticMesh()) { Emis = SMC->GetStaticMesh()->GetName(); }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[WHATISTHAT] 空/太陽候補: class=%s actor=%s 向き(pitch %.0f yaw %.0f) mesh=%s"),
		       *Cls, *A->GetName(), R.Pitch, R.Yaw, *Emis);
	}
}

// 🔴 緊急診断 v42.2: 球体の再同定。WhatIsThat の欠陥を是正し、**推測でなく画面投影で**同定する。
//   ① AXGearOrb を無条件に全列挙（メッシュ形状で絞らない = census を Cone のみに狭めた過ちの是正）
//   ② 前方半球の可視メッシュ/点光を**サイズ無関係**に全列挙し、各代表点を**画面へ投影**（trace 非依存）
//      → 実写の球体の画面%位置に一致する行が真犯人。地上か空かは並進視差テスト（別途 hold-at 2 枚）で。
void AXGearPawn::BallHunt()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) { return; }
	const FVector Me = GetActorLocation();
	const FVector Fw = GetActorForwardVector().GetSafeNormal();
	FVector2D VP(1.f, 1.f);
	if (GEngine && GEngine->GameViewport) { GEngine->GameViewport->GetViewportSize(VP); }
	const float VW = FMath::Max(1.f, VP.X), VH = FMath::Max(1.f, VP.Y);
	UE_LOG(LogTemp, Warning,
	       TEXT("[BALLHUNT] ===== 球体 再同定 t=%.1fs pos=(%.0f,%.0f,%.0f)m yaw=%.0f vp=%.0fx%.0f ====="),
	       GetWorld()->GetTimeSeconds(), Me.X / M2CM, Me.Y / M2CM, Me.Z / M2CM,
	       GetActorRotation().Yaw, VW, VH);

	// ── Part 1: AXGearOrb を無条件に全列挙（形状フィルタなし）──
	int32 nOrb = 0, nBig = 0;
	for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
	{
		AXGearOrb* O = *It;
		if (!O) { continue; }
		++nOrb;
		FString meshes;
		float maxVisSz = 0.f;
		TArray<UStaticMeshComponent*> SMCs;
		O->GetComponents<UStaticMeshComponent>(SMCs);
		for (UStaticMeshComponent* S : SMCs)
		{
			if (!S || !S->GetStaticMesh()) { continue; }
			const float sz = S->Bounds.SphereRadius * 2.f / M2CM;
			if (S->IsVisible()) { maxVisSz = FMath::Max(maxVisSz, sz); }
			meshes += FString::Printf(TEXT("%s(%s,%.2fm,%s) "), *S->GetName(),
			                          *S->GetStaticMesh()->GetName(), sz,
			                          S->IsVisible() ? TEXT("可視") : TEXT("非表示"));
		}
		if (maxVisSz > 1.f) { ++nBig; }
		const FVector L = O->GetActorLocation();
		FVector2D Scr(-1.f, -1.f);
		const bool bOn = PC->ProjectWorldLocationToScreen(L, Scr);
		UE_LOG(LogTemp, Warning,
		       TEXT("[BALLHUNT] ORB#%d %s tag=%s 可視最大=%.2fm at(%.0f,%.0f,%.0f)m dist=%.0fm screen=%s(%.0f%%,%.0f%%) mesh=[%s]"),
		       nOrb, *O->GetName(), *O->SpawnTag, maxVisSz, L.X / M2CM, L.Y / M2CM, L.Z / M2CM,
		       FVector::Dist(L, Me) / M2CM, bOn ? TEXT("ON") : TEXT("off"),
		       bOn ? Scr.X / VW * 100.f : -1.f, bOn ? Scr.Y / VH * 100.f : -1.f, *meshes);
		if (nOrb >= 60) { break; }
	}
	UE_LOG(LogTemp, Warning, TEXT("[BALLHUNT] AXGearOrb 総数 %d（うち可視最大 >1m %d）"), nOrb, nBig);

	// ── Part 2: 前方半球の可視プリミティブを**サイズ無関係**に全列挙 + 画面投影（trace 非依存）──
	//   **画面内(ON)のみ**を **明るさ(lm)降順 → サイズ降順** で並べる。ブルームでクリーム球体になる真犯人は
	//   強い点光 or 大きい発光メッシュ = 上位に来る。SkeletalMesh も拾う（King/ボスが骨メッシュの場合）。
	struct FCand { FString Line; float Lm; float Sz; };
	TArray<FCand> C;
	int32 nOff = 0;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* A = *It;
		if (!A || A == this) { continue; }
		const FVector AL = A->GetActorLocation();
		if (FVector::DotProduct((AL - Me).GetSafeNormal(), Fw) < 0.0f) { continue; }   // 前方半球
		UPrimitiveComponent* Big = nullptr;
		float bigSz = -1.f;
		FString bigMesh = TEXT("-");
		TArray<UStaticMeshComponent*> SMCs;
		A->GetComponents<UStaticMeshComponent>(SMCs);
		for (UStaticMeshComponent* S : SMCs)
		{
			if (!S || !S->IsVisible() || !S->GetStaticMesh()) { continue; }
			const float sz = S->Bounds.SphereRadius * 2.f / M2CM;
			if (sz > bigSz) { bigSz = sz; Big = S; bigMesh = S->GetStaticMesh()->GetName(); }
		}
		TArray<USkeletalMeshComponent*> SKMs;
		A->GetComponents<USkeletalMeshComponent>(SKMs);
		for (USkeletalMeshComponent* S : SKMs)
		{
			if (!S || !S->IsVisible()) { continue; }
			const float sz = S->Bounds.SphereRadius * 2.f / M2CM;
			if (sz > bigSz) { bigSz = sz; Big = S; bigMesh = TEXT("(skeletal)"); }
		}
		float lm = -1.f;
		FString lc = TEXT("-");
		TArray<ULightComponent*> LCs;
		A->GetComponents<ULightComponent>(LCs);
		for (ULightComponent* P : LCs)
		{
			if (P && P->IsVisible() && P->Intensity > 0.f && P->Intensity > lm)
			{
				lm = P->Intensity;
				lc = P->GetLightColor().ToString();
			}
		}
		if (!Big && lm < 0.f) { continue; }   // 可視の発光/メッシュ無し = 対象外
		const FVector RepL = Big ? Big->GetComponentLocation() : AL;
		const float DistM = FVector::Dist(RepL, Me) / M2CM;
		if (DistM > 700.f) { continue; }
		FVector2D Scr(-1.f, -1.f);
		const bool bOn = PC->ProjectWorldLocationToScreen(RepL, Scr);
		if (!bOn) { ++nOff; continue; }   // 画面外は球体になり得ない = 除外（件数だけ数える）
		FString mat = TEXT("-");
		if (UStaticMeshComponent* S0 = Cast<UStaticMeshComponent>(Big))
		{
			if (S0->GetMaterial(0)) { mat = S0->GetMaterial(0)->GetName(); }
		}
		C.Add({FString::Printf(
			TEXT("[BALLHUNT] class=%s mesh=%s mat=%s size=%.2fm Z=%.0fm dist=%.0fm lm=%.0f col=%s screen=(%.0f%%,%.0f%%)"),
			*A->GetClass()->GetName(), *bigMesh, *mat, bigSz, RepL.Z / M2CM, DistM, lm, *lc,
			Scr.X / VW * 100.f, Scr.Y / VH * 100.f),
			lm, bigSz});
	}
	C.Sort([](const FCand& a, const FCand& b)
	       { return a.Lm != b.Lm ? a.Lm > b.Lm : a.Sz > b.Sz; });   // 明るさ→サイズ 降順
	int32 shown = 0;
	for (const FCand& e : C)
	{
		UE_LOG(LogTemp, Warning, TEXT("%s"), *e.Line);
		if (++shown >= 18) { break; }
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[BALLHUNT] 画面内の可視発光/メッシュ %d 件（明るさ順・上位18）/ 画面外 %d 件（前方700m）"),
	       C.Num(), nOff);

	// ── Part 3: 太陽/空の参照（別物なら真犯人は Part1/2 に居る）──
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* A = *It;
		if (!A) { continue; }
		const FString Cls = A->GetClass()->GetName();
		if (!(Cls.Contains(TEXT("Sky")) || Cls.Contains(TEXT("Atmosphere"))
		      || Cls.Contains(TEXT("DirectionalLight")) || Cls.Contains(TEXT("Sun")))) { continue; }
		const FRotator R = A->GetActorRotation();
		UE_LOG(LogTemp, Warning, TEXT("[BALLHUNT] 空/太陽 class=%s 向き(pitch %.0f yaw %.0f)"),
		       *Cls, R.Pitch, R.Yaw);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[BALLHUNT] ===== 完了 = 実写の球体の画面%%位置に一致する行が真犯人（地上/空は並進視差で確定）====="));
}

// 🔴 v41.1: 発動拒否をプレイヤーへ返す（低音 + HUD アイコン明滅）。ログは診断用・これは体感用。
//   bot/rig には返さない（人間プレイヤーのみ）= IsPlayerControlled() でゲート。docs/41 §1d。
void AXGearPawn::NotifyReject(const TCHAR* IconKey, int32 Reason, const TCHAR* Why)
{
	if (!IsPlayerControlled())
	{
		return;
	}
	// 🔴 v43 §8: EconSim（プレイヤー機 = agent 脳）では拒否フィードバックを出さない。
	//   agent は CD 中も 0.5s ごとに試行する = 低音+明滅が**常時スパム**になり、headless 合成音の
	//   ハング容疑（iter3 で 3/6 ラン凍結）。人間がいないシムに体感フィードバックは不要。
	extern bool XGearEconSimActive();
	if (XGearEconSimActive())
	{
		return;
	}
	RejectKey = IconKey;
	RejectReason = Reason;
	RejectFlashT = 0.35f;   // 明滅は押している間続く（HUD が RejectKey の一致で赤/橙に光らせる）
	if (RejectSoundCd <= 0.f)
	{
		RejectSoundCd = 0.6f;   // 低音は間引く（連打/押しっぱなしでスパムしない）
		PlayFeedbackThump(0.5f, 150.f, TEXT("REJECT"));   // 発動音(520Hz)とは別の短い低音(150Hz)
		UE_LOG(LogTemp, Log, TEXT("[REJECT] %s 拒否（理由 %d / %s）→ 低音 + アイコン明滅"),
		       IconKey, Reason, Why);
	}
}

void AXGearPawn::TryBlade(const TCHAR* Why)
{
	// 🔴 v164 §1: **ここが残っていた silent return**。
	//   すぐ下の注記が「CD 拒否は v40 まで silent return だった = 3 版『確認できない』の主犯」
	//   と書いているのに、**その 1 つ上の分岐が同じ誤りのまま**だった。
	//   確認部屋のボタンが 3/22 落ちる残りの原因はここしか残っていない
	//   （失敗ランには自機のブレード記録が 発動・拒否とも **1 行も無い**）。
	//   → 理由を名指しして返す。どちらの条件で落ちたかが次のランで確定する。
	if (bDying || FlipT > 0.f)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[BLADE] %s 発動拒否（%s / %s）= 理由=%s"),
		       *GetName(), bDying ? TEXT("撃破中") : TEXT("転倒中"), Why,
		       bDying ? TEXT("bDying") : TEXT("FlipT"));
		NotifyReject(TEXT("V"), 0, bDying ? TEXT("撃破中") : TEXT("転倒中"));
		return;
	}
	// 🔴 v41 §1c: 発動拒否は必ずログ（診断）+ 🔴 v41.1 §1d: **必ずプレイヤーへ返す**（低音+アイコン明滅）。
	//   CD 拒否は v40 まで silent return だった = 3 版「確認できない」の主犯（押しても無反応で理由不明）。
	if (BladeMeleeCd > 0.f)
	{
		UE_LOG(LogTemp, Warning, TEXT("[BLADE] %s 発動拒否（CD 残 %.2fs / %s）= 理由=CD"),
		       *GetName(), BladeMeleeCd, Why);
		NotifyReject(TEXT("V"), 0, TEXT("CD"));
		return;
	}
	if (Energy < BLADE_MeleeEnergy)
	{
		UE_LOG(LogTemp, Warning, TEXT("[BLADE] %s 発動拒否（Energy %.0f < %.0f / %s）= 理由=Energy"),
		       *GetName(), Energy, BLADE_MeleeEnergy, Why);
		NotifyReject(TEXT("V"), 1, TEXT("Energy"));
		return;
	}
	SpendEnergy(BLADE_MeleeEnergy);
	// 🔴 v163 §1: **薙ぎ払いが実際に走った**地点で数える（全ゲートを通過した後）。
	++KsEffectTally[0];
	BladeMeleeCd = BLADE_MeleeCdSec;   // v41.1 裁定: 攻撃手段は Energy+CD 併用で確定（v27 §A の1資源は回避装置限定）
	BladeMeleeActiveT = BLADE_MeleeDurSec;
	BladeMeleeHitSet.Reset();
	// 🔴 v41 §1b: 扇の中心 = **カーソル 2D 方向**（v36 照準系に統一・機首ではない）。無カーソル時は前方。
	BladeAimDir = GetActorForwardVector().GetSafeNormal2D();
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		float MX = 0.f, MY = 0.f;
		FVector WOrig, WDir;
		if (GetAimScreenPos(PC, MX, MY) && PC->DeprojectScreenPositionToWorld(MX, MY, WOrig, WDir))
		{
			const FVector Flat = WDir.GetSafeNormal2D();
			if (!Flat.IsNearlyZero()) { BladeAimDir = Flat; }
		}
	}
	// 機体刃メッシュ（BladeMarker）を軽く張る（近接の身振り）
	if (BladeMarker)
	{
		BladeMarker->SetRelativeScale3D(FVector(0.55f, 0.14f, 0.95f));
	}
	// 🔴 v41 §1b: 前方薙ぎ払いの視覚を用意（刃線 BladeSlash + 弧トレイル BladeArc）。Tick が扇を走査する。
	//   空振りでも必ず出る（命中と独立）= 診断 b の是正。自機色で太く明るく。
	// 🔴 v42 §1: 刃の実体（クリスタル刃メッシュ）が**形として読める**よう発光を抑える（3.4→1.8）。
	//   §2 ドローンの教訓 = 強い発光は形を白飛びで呑む。刃は「斬る物」= 形が主役。
	if (!BladeSlashMid)
	{
		BladeSlashMid = XGearMakeGlowMid(this, GetTintColor(), 0.9f);   // v45 §4c: 1.8→0.9（刃の埋没を消す）
	}
	else
	{
		BladeSlashMid->SetVectorParameterValue(TEXT("GlowColor"), GetTintColor() * 1.8f);
	}
	// 🔴 v42 §1①: 刃の実体 = BLADE_01 クリスタル刃を拡大流用（「斬る物」を出す = 光の軌跡だけにしない）。
	//   ResolveShotMesh は AddToRoot 済み（不具合39 規約）。取れなければ Cube フォールバック（v41 挙動）。
	if (BladeSlash && !bBladeMeshResolved)
	{
		bBladeMeshResolved = true;
		bool bGlb = false;
		if (UStaticMesh* BladeSM = XGearShot::ResolveShotMesh(bGlb))
		{
			BladeSlash->SetStaticMesh(BladeSM);
			const float LenM = BladeSM->GetBounds().BoxExtent.GetMax() * 2.f / M2CM;
			// 🔴 v118 §1: 挙動は不変。落ちたときだけ鳴らす。
		//   🔴 ここだけ既定が **3.0**（1.0 ですらない推測値）なので、発火したら特に目立つ。
		if (LenM <= 0.05f)
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[SCALEFAIL] 🔴 **スケールが当たらなかった** 近接ブレード(BLADE) ｜ "
			            "測った長さ **%.4fm** → **推測値 ×3.0 が当たる**（原寸でもない）"), LenM);
		}
		BladeMeshScale = (LenM > 0.05f) ? BLADE_MeleeMeshM / LenM : 3.0f;
			bBladeMeshIsGlb = bGlb;   // 🔴 v45 §4a: プロキシを「実体」と誤申告しない（bGlb を尊重）
		}
	}
	if (BladeSlash)
	{
		BladeSlash->SetHiddenInGame(false);
		// 🔴 v45 §4c（不具合51 の是正）: 刃に**トレイルと同じ発光 MID を張らない**。
		//   v42 実装はここで BladeSlashMid（tint ベタ発光）を刃へ上書きしており、BLADE_01 の
		//   クリスタル質感が単色発光に潰れ、トレイルと同化 = Ric「出るのは光のエフェクトのみ」の正体。
		//   刃 = **アセット本来のマテリアル**（クリスタル）を使う。トレイル（BladeArc）だけ発光 MID。
		if (!bBladeMeshIsGlb && BladeSlashMid)
		{
			BladeSlash->SetMaterial(0, BladeSlashMid);   // プロキシ Cube のみ従来の発光（形が無いため）
		}
	}
	// 🔴 v45 §4a: 実在ログ（実キー/リグ共通・毎発動）— 刃が「何で」出ているかを機械記録
	UE_LOG(LogTemp, Warning,
	       TEXT("[BLADE-DIAG] 発動: mesh=%s glb=%d scale=%.2f 材=%s（glb=0 は 🔴 プロキシ = 資産経路の欠落）"),
	       (BladeSlash && BladeSlash->GetStaticMesh()) ? *BladeSlash->GetStaticMesh()->GetName() : TEXT("None"),
	       bBladeMeshIsGlb ? 1 : 0, BladeMeshScale,
	       (BladeSlash && BladeSlash->GetMaterial(0)) ? *BladeSlash->GetMaterial(0)->GetName() : TEXT("None"));
	if (BladeArc)
	{
		BladeArc->ClearInstances();
		if (BladeSlashMid) { BladeArc->SetMaterial(0, BladeSlashMid); }
	}
	if (BladeRing) { BladeRing->SetHiddenInGame(true); }   // 旧 360° リングは使わない
	// 🔴 v42 §1②: 振るう動作 — 薙ぎ方向へ機体が傾く（ロール）+ 踏み込みの前進インパルス。
	BladeLungeT = BLADE_LungeSec + BLADE_LungeReturn;
	{
		const FVector Rt = FVector::CrossProduct(FVector::UpVector, GetActorForwardVector()).GetSafeNormal();
		BladeLungeSign = (FVector::DotProduct(BladeAimDir, Rt) >= 0.f) ? 1 : -1;   // カーソルの左右へバンク
		ApplyPushback(BladeAimDir, BLADE_LungeImpulse);   // 踏み込み（前進インパルス）
	}
	// 空振りでも出る音（命中と独立 = 診断 b）。火花は控えめ（弧トレイルが主役 = 火花が視覚を奪わない）
	// v53 §4b: 刃の**通過線に沿った**火花（擦過型の流用）= カーソル方向を接触線として渡す
	{
		FVector BladeLine = BladeAimDir;
		AXGearShardBurst::SpawnBurst(GetWorld(),
		                             GetActorLocation() + BladeAimDir * 1.2f * M2CM + FVector(0, 0, 40.f),
		                             GetTintColor(), 0.3f, &BladeLine, V53::GrazeFanDeg, 1.f,
		                             EXGearSparkKind::Graze);
	}
	PlayFeedbackThump(0.6f, 520.f, TEXT("BLADE-swing"));   // 薙ぎ払いの whoosh（空振りでも鳴る）
	UE_LOG(LogTemp, Warning,
	       TEXT("[BLADE] %s 前方薙ぎ払い発動（%s / 扇 %.0f°・半径 %.1fm・%.2fs 走査・KB %.0f・チップ %.2f・E-%.0f / "
	            "aim=(%.2f,%.2f)）"),
	       *GetName(), Why, BLADE_MeleeFanDeg, BLADE_MeleeRM, BLADE_MeleeDurSec, BLADE_MeleeKbMps,
	       BLADE_MeleeRpmChip, BLADE_MeleeEnergy, BladeAimDir.X, BladeAimDir.Y);
}

void AXGearPawn::StartHitFlash()
{
	// v37 不具合41c: 被弾側の一瞬フラッシュ = ロック強調 ×VIS_LockBoostMul（1.8）の既存文法。
	// 新規ライトは作らない（v30 灯規律）— 既存 PointLight の強度を SHOT_HitFlashSec だけ増光。
	// ※ ロック増光と同一ライトを触る競合は 0.12s 窓 × 稀のため許容（復帰値は発動前を保存）
	UPointLightComponent* PL = FindComponentByClass<UPointLightComponent>();
	if (!PL)
	{
		return;
	}
	if (HitFlashT <= 0.f)
	{
		HitFlashOrig = PL->Intensity;
	}
	HitFlashT = SHOT_HitFlashSec;
	PL->SetIntensity(FMath::Max(HitFlashOrig, 1.f) * VIS_LockBoostMul);
}

// 🔴 v166 §1: 機体ごとの色相。**件数をべた書きしない**（登録簿 N に追随）。
//   色相環を N 等分するので、機体が増えても必ず別の色になる（docs/65 §1.2 増加耐性）。
//   自機の青（約 220°）は避けるため、開始位置をずらして配る。
// 🔴 v167 §3 陰性対照: この index の機体を自機の青へ揃える（-1=無効）。
//   「9 色が区別できる」検査が**本当に落ちるか**を確かめるためだけの穴。
int32 GXGearHueClash = -1;
static FAutoConsoleVariableRef CVarXGearHueClash(
	TEXT("xgear.HueClash"), GXGearHueClash,
	TEXT("v167 §3 陰性対照: この機体の色を自機の青へ揃える（-1=無効）"), ECVF_Cheat);

FLinearColor XGearGearHue(int32 Idx)
{
	if (GXGearHueClash >= 0 && Idx == GXGearHueClash)
	{
		return FLinearColor(0.25f, 0.55f, 2.0f);   // 自機と同じ青 = 見分けられない
	}
	// 🔴 v167 §3: **自機の青（約 218°）を避けた弧**に配る。
	//   v166 は 360° を等分したため 218° が出て、自機の青と**最小距離 0.046**（判別不能）に
	//   なった。文字列の不一致では「9 種」と出ていたので気づけなかった = 測り方の問題。
	//   → 青の帯 [193°, 243°] を外した 310° の弧へ等分する。
	const int32 N = FMath::Max(1, XGearProfiles::Num());
	const float Hue = FMath::Fmod(248.f + 310.f * float(Idx % N) / float(N), 360.f);
	FLinearColor C = FLinearColor::MakeFromHSV8(
		uint8(Hue / 360.f * 255.f), 200, 255);
	// 🔴 v166: ここで ×2 すると ToFColor(true) で 255 に飽和し、**別の色相が同じ値へ潰れる**
	//   （実測: 9 機で色 7 種にしかならなかった）。明るさはライトの Intensity が持つので、
	//   色は色相のまま返す。
	return C;
}

FLinearColor AXGearPawn::GetTintColor() const
{
	// 🔴 v166 §1: **UnderGlow を名指しで読む**。
	//   旧実装は FindComponentByClass で「最初に見つかった点光源」を返していたため、
	//   前照灯など別のライトを拾い、9 機あるのに**色が 3 種**としか測れなかった
	//   （識別の検査が、識別子でないものを見ていた）。
	if (UnderGlow) { return UnderGlow->GetLightColor(); }
	return FLinearColor(0.25f, 0.55f, 2.0f);
}

UStaticMesh* AXGearPawn::PreviewBodyMesh() const
{
	return Body ? Body->GetStaticMesh() : nullptr;   // v41 §3: 実機 Body のメッシュ = 選択画面と実物が一致
}

float AXGearPawn::PreviewBodySpanM() const
{
	if (Body && Body->GetStaticMesh())
	{
		return Body->GetStaticMesh()->GetBounds().BoxExtent.GetMax() * 2.f / M2CM;
	}
	return 1.35f;
}

float AXGearPawn::ShotCostNow() const
{
	return SHOT_RpmCost / XGearEvoCombat::Row(EvoStage).MagMult;
}

// ---- v36 フリーカーソル照準（docs/37 §2）--------------------------------------------------
bool AXGearPawn::GetAimScreenPos(APlayerController* PC, float& OutX, float& OutY, int32* OutSrc) const
{
	// 源: 1 = リグ注入 / 2 = マウス（人間）/ 0 = 中央（無人 RenderOffscreen のフォールバック）
	if (OutSrc) { *OutSrc = 0; }
	if (TestCursorPx.X >= 0.f)
	{
		OutX = TestCursorPx.X;   // リグ注入（製品パイプラインのデプロジェクト以降を検証）
		OutY = TestCursorPx.Y;
		if (OutSrc) { *OutSrc = 1; }
		return true;
	}
	// 🔴 C-106（Ric 裁定 2026-11-05「次にコードを触る版の §0 で直す」= C-2）: 無人ラン（-unattended）ではマウスの源を読まない。
	//   無人でも実機のカーソルがウィンドウの範囲に在るとマウスの源が生き、エイム追従でカメラが上を向いた
	//   （v201 追記の色の読み 1 本・docs/56 §5.109）。リグの注入（源 1）は上で先に返るので影響しない。
	if (FApp::IsUnattended() && GXGearAimMouseUnattended == 0)
	{
		// 証人（docs/56「経路が通った 1 行」）: ① 無人ランでここを初めて通った ② 実機のカーソルが窓の中に初めて見つかった
		//   （= 直す前ならマウスの源が生きた瞬間）。カーソルは見るだけで、照準には使わない
		static bool bSaidSkip = false, bSaidLive = false;
		float HX = 0.f, HY = 0.f;
		const bool bLive = PC && PC->GetMousePosition(HX, HY);
		if (!bSaidSkip || (bLive && !bSaidLive))
		{
			int32 HVX = 0, HVY = 0;
			if (PC) { PC->GetViewportSize(HVX, HVY); }
			// 窓と実機のカーソルの位置（画面の座標）= 「窓の中 / 外」を数で残す
			FVector2D Cur(-1.f, -1.f), WinPos(-1.f, -1.f), WinSize(0.f, 0.f);
			if (FSlateApplication::IsInitialized()) { Cur = FSlateApplication::Get().GetCursorPos(); }
			if (GEngine && GEngine->GameViewport)
			{
				const TSharedPtr<SWindow> W = GEngine->GameViewport->GetWindow();
				if (W.IsValid()) { WinPos = W->GetPositionInScreen(); WinSize = W->GetSizeInScreen(); }
			}
			if (bLive)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[AIM-SRC] 無人ラン: マウスの源を読まない（源 = 中央）｜ 実機のカーソルは窓の中（x=%.0f%% y=%.0f%% = 直す前ならここで源がマウスになった）")
				       TEXT("｜ カーソル (%.0f, %.0f) / 窓 (%.0f, %.0f) %.0f × %.0f / 画面 %d × %d"),
				       HVX > 0 ? HX / float(HVX) * 100.f : -1.f, HVY > 0 ? HY / float(HVY) * 100.f : -1.f,
				       Cur.X, Cur.Y, WinPos.X, WinPos.Y, WinSize.X, WinSize.Y, HVX, HVY);
			}
			else
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[AIM-SRC] 無人ラン: マウスの源を読まない（源 = 中央）｜ 実機のカーソルは窓の外 ｜ カーソル (%.0f, %.0f) / 窓 (%.0f, %.0f) %.0f × %.0f / 画面 %d × %d"),
				       Cur.X, Cur.Y, WinPos.X, WinPos.Y, WinSize.X, WinSize.Y, HVX, HVY);
			}
			bSaidSkip = true;
			bSaidLive = bSaidLive || bLive;
		}
	}
	else if (PC && PC->GetMousePosition(OutX, OutY))
	{
		if (OutSrc) { *OutSrc = 2; }
		static bool bSaidMouse = false;
		if (!bSaidMouse)
		{
			bSaidMouse = true;
			UE_LOG(LogTemp, Warning, TEXT("[AIM-SRC] マウスの源を読む（源 = マウス）: %s"),
			       FApp::IsUnattended() ? TEXT("🔴 無人ランだが xgear.AimMouseUnattended 1（陽性対照）") : TEXT("有人"));
		}
		return true;
	}
	int32 VX = 0, VY = 0;
	if (PC)
	{
		PC->GetViewportSize(VX, VY);
	}
	OutX = VX * 0.5f;   // フォールバック = 中央（無人 RenderOffscreen でカーソルが無い環境）
	OutY = VY * 0.5f;
	return VX > 0;
}

void AXGearPawn::PlayFeedbackThump(float Level, float ToneHz, const TCHAR* Tag)
{
	// v35【暫定裁定 V35-2】: docs/36 §2 の「弾かれ演出+専用音」等の**自分向け**フィードバック。
	// docs/29 S1 遵守 = 非空間化（自分の状態のみ・位置情報を場に漏らさない）。
	// 可聴者はプレイヤーだけ = agent 分の合成コストを払わない（遅延生成）
	if (!IsPlayerControlled())
	{
		return;
	}
	if (!FeedbackSynth)
	{
		FeedbackSynth = NewObject<UXGearPulseSynth>(this, TEXT("GearFeedback"));
		FeedbackSynth->SetupAttachment(RootComponent);
		FeedbackSynth->RegisterComponent();
		FeedbackSynth->bAllowSpatialization = false;
		FeedbackSynth->Start();
	}
	FeedbackSynth->TriggerThump(Level, ToneHz);
	UE_LOG(LogTemp, Log, TEXT("[SND] %s（thump %.0fHz lv %.2f）"), Tag, ToneHz, Level);
}

// ---- v35 PE バウンス検証（docs/36 §4）----------------------------------------------------
void AXGearPawn::LogBounceVerification()
{
	UE_LOG(LogTemp, Warning,
	       TEXT("[MOB] バウンス検証: 反発 %d 回 / 🔴 貫通 %d 回（0 が条件・検知は常設）"),
	       GXGearMobBounceN, GXGearMobPenetrationN);
}

// ---- v35 転倒 FLIP（docs/35 §2 = 第三の行動阻害。HP は 1 も削らない）--------------------
// ================= 🔴 v63（docs/60 §1）: 執行報酬 =================
// **取得した瞬間に自動発動する**（発動操作は無い = docs/60 §1.1）。
// §1.3 の 1 発。**弾は v62 B-0 のエネルギー弾（自機色）を流用**し、新規ライトは作らない。
//   命中効果は麻痺のみ（HP 不削）。対象は**他の機体のみ**（PE・Guardian・王には無効 = 初期）。
//   🔴 **自分には当たらない**（Shooter を除外する）。
// 🔴 v82 §3: セントリーガンの付与。自機へ装着する（StaticMesh・リグなし）。
void AXGearPawn::GrantSentry()
{
	using namespace XGearTuning;
	SentryT = V82::SENTRY_DurSec;
	SentryFireT = 0.f;
	SentryShots = 0;
	if (!SentryMesh)
	{
		SentryMesh = NewObject<UStaticMeshComponent>(this, TEXT("SentryMesh"));
		SentryMesh->SetupAttachment(Body);
		SentryMesh->RegisterComponent();
		SentryMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SentryMesh->SetCastShadow(false);
	}
	// 🔴 固定パスで直指定しない。取込先は `SENTRY_01/SENTRY_01_ai/StaticMeshes/SENTRY_01_ai`
	//   のように**階層が入る**ため、既存資産と同じ「ディレクトリをレジストリで走査する」
	//   共有ローダを使う（KING_01 / KING_ORB_01 と同法）。
	extern UStaticMesh* XGearLoadAIMeshShared(const TCHAR* Dir);
	if (UStaticMesh* SM = XGearLoadAIMeshShared(TEXT("/Game/XGear/AI/SENTRY_01")))
	{
		SentryMesh->SetStaticMesh(SM);
		// 🔴 C-34 の再発防止: **Anchor を明示する**。検品で中心基準（底 Z=-0.500）と判っているので
		//   **中心合わせ**で装着し、原点ずれ × conform 倍率の罠を踏まない（docs/56 §1l）。
		const FBoxSphereBounds B = SM->GetBounds();
		const float Raw = FMath::Max(B.BoxExtent.GetMax() * 2.f, 1.f);
		const float S = (V82::SENTRY_SpanM * M2CM) / Raw;
		SentryMesh->SetWorldScale3D(FVector(S));
		SentryMesh->SetRelativeLocation(
			FVector(0.f, 0.f, V82::SENTRY_MountUpM * M2CM - B.Origin.Z * S));
		// 🔴 原マテリアル保持（塗り替えない）。白い発光線は**自機色へ染める**だけに留める。
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, GetTintColor(), 1.0f))
		{
			SentryMesh->SetMaterial(0, Mid);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[SENTRY] 装着 %s: 実測差し渡し %.2fm → conform %.2fm（×%.3f）"
		            " / 🔴 原点ずれ Z%+.0fcm → **中心合わせ**で装着（Anchor 明示）"),
		       *GetName(), Raw / M2CM, V82::SENTRY_SpanM, S, B.Origin.Z);
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("[SENTRY] 🔴 SENTRY_01 未取込 → メッシュなしで機構のみ稼働"));
	}
	SentryMesh->SetVisibility(true);
	UE_LOG(LogTemp, Warning,
	       TEXT("[SENTRY] 発動 %s（持続 %.1fs / 連射間隔 %.2fs）"
	            " — 🔴 **エイム方向のみ**へ撃つ（4WayGun の裏返し = 精度はプレイヤー依存）"),
	       *GetName(), V82::SENTRY_DurSec, V82::SENTRY_IntervalSec);
}

// 🔴 エイム方向へ一定の連射速度で撃ち続ける。**自動照準ではない**（狙いはプレイヤーの責任）。
void AXGearPawn::TickSentry(float Dt)
{
	XGEAR_GT_SCOPE("Pawn.TickSentry");
	using namespace XGearTuning;
	if (SentryT <= 0.f) { return; }
	SentryT -= Dt;
	// 砲身の回転は**手続き**（リグなし）
	if (SentryMesh) { SentryMesh->AddLocalRotation(FRotator(0.f, V82::SENTRY_SpinDegS * Dt, 0.f)); }
	SentryFireT -= Dt;
	if (SentryFireT <= 0.f)
	{
		SentryFireT = V82::SENTRY_IntervalSec;
		// 🔴 **エイム方向**（カーソルレイ）。取れなければ機体前方へ素直に落とす。
		FVector Dir = GetActorForwardVector();
		// 🔴 v84 §2 リグ: 照準だけを標的へ向ける（製品挙動ではない・既定 0）。
		//   ここで作っているのは**プレイヤーが狙っている状態**であり、自動追尾ではない。
		if (GXGearSentryAimTest != 0)
		{
			FVector Tgt; bool bFound = false; float Best = 1e9f;
			if (GXGearSentryAimTest == 1)
			{
				for (TActorIterator<AXGearCaptureDrone> It(GetWorld()); It; ++It)
				{
					if (!It->IsBalloonLive()) { continue; }
					const FVector L = It->GetBalloonLoc();
					const float D = FVector::Dist(L, GetActorLocation());
					if (D < Best) { Best = D; Tgt = L; bFound = true; }
				}
			}
			else
			{
				for (TActorIterator<AXGearItemPickup> It(GetWorld()); It; ++It)
				{
					if (!It->IsAirborne()) { continue; }
					const FVector L = It->AirHitCenter();
					const float D = FVector::Dist(L, GetActorLocation());
					if (D < Best) { Best = D; Tgt = L; bFound = true; }
				}
			}
			// 🔴 **射程内の的だけを狙う**。初版は 135m 先を狙って「0 件」になったが、
			//   それは**弾が届いていない**だけで、照準の検証になっていなかった
			//   （届かない的を狙って外れを数えるのは検査ではない）。
			const float RangeM = SHOT_Mps * SHOT_LifeSec;
			if (bFound && Best / M2CM > RangeM)
			{
				static float sOorT = 0.f;
				sOorT -= Dt;
				if (sOorT <= 0.f)
				{
					sOorT = 2.0f;
					UE_LOG(LogTemp, Warning,
					       TEXT("[SENTRY-AIM] 🔴 最寄りの的が **%.0fm** = 射程 %.0fm の外 → 狙わない"
					            "（届かない的で外れを数えない）"), Best / M2CM, RangeM);
				}
				bFound = false;
			}
			if (bFound)
			{
				Dir = (Tgt - (GetActorLocation() + FVector(0.f, 0.f, 40.f))).GetSafeNormal();
				static float sLogT = 0.f;
				sLogT -= Dt;
				if (sLogT <= 0.f)
				{
					sLogT = 1.0f;
					UE_LOG(LogTemp, Warning,
					       TEXT("[SENTRY-AIM] 照準を**%s**へ向けた（%.0fm）— 射撃入力は与えていない"),
					       (GXGearSentryAimTest == 1) ? TEXT("バルーン") : TEXT("空中アイテム"),
					       Best / M2CM);
				}
			}
		}
		if (APlayerController* PC = Cast<APlayerController>(GetController()))
		{
			float AMX = 0.f, AMY = 0.f;
			FVector WOrig, WDir;
			if (GetAimScreenPos(PC, AMX, AMY)
			    && PC->DeprojectScreenPositionToWorld(AMX, AMY, WOrig, WDir)
			    && !WDir.IsNearlyZero())
			{
				Dir = WDir.GetSafeNormal();
			}
		}
		// bot は機体前方（= 進行方向）を狙いとする。自動照準は入れない
		//   （§3 の要 =「狙った方向のみ・精度は撃つ側に依存」を bot でも崩さない）。
		FireKillstreakBolt(Dir);   // 弾は v62-2 のエネルギー弾を流用（自機色・新規ライトなし）
		++SentryShots;
	}
	if (SentryT <= 0.f)
	{
		if (SentryMesh) { SentryMesh->SetVisibility(false); }
		UE_LOG(LogTemp, Warning,
		       TEXT("[SENTRY] 終了 %s（発射 **%d 発** / 持続 %.1fs）"),
		       *GetName(), SentryShots, V82::SENTRY_DurSec);
	}
}

void AXGearPawn::FireKillstreakBolt(const FVector& Dir)
{
	using namespace XGearTuning;
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	// 🔴 v63 診断: 「撃っているのに当たらない」を **在る vs 効く** で分ける（docs/56 類型B）。
	//   生成の成否を数える（GunShots は呼び出し回数であって生成数ではない = 自分の計器の穴）。
	static int32 sSpawnOk = 0, sSpawnNg = 0;
	if (AXGearShotProj* B = GetWorld()->SpawnActor<AXGearShotProj>(
			AXGearShotProj::StaticClass(),
			GetActorLocation() + Dir * 1.4f * M2CM + FVector(0.f, 0.f, 40.f),
			FRotator::ZeroRotator, SP))
	{
		B->Init(this, Dir, GetTintColor());
		B->bKillstreakParalyze = true;   // 命中時に麻痺だけ与える（HP を削らない）
		// 🔴 v83 §2: 発射源の種別を弾へ刻む（印を足すだけ・挙動は変えない）。
		//   セントリー稼働中なら 2、そうでなければ 4WayGun = 1。
		B->SrcKind = (SentryT > 0.f) ? 2 : 1;
		// 🔴 v83 §2: **印が実際に載っているか**を生成側で数える。
		//   命中が 0 のときでも「種別を区別できている」ことを示せるようにする
		//   （命中数だけ見ると 0 件で ✅ になり、空振りの合格になる = docs/56 類型D）。
		{
			static int32 sSrc[3] = {};
			++sSrc[FMath::Clamp(B->SrcKind, 0, 2)];
			if (((sSrc[0] + sSrc[1] + sSrc[2]) % 32) == 1)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHOT-ATTR] 弾に刻んだ種別のべ: 通常 %d / **4WayGun %d** / **セントリー %d**"),
				       sSrc[0], sSrc[1], sSrc[2]);
			}
		}
		if (((++sSpawnOk) % 64) == 1)
		{
			UE_LOG(LogTemp, Warning, TEXT("[KS-BOLT] 生成 のべ %d / 失敗 のべ %d"), sSpawnOk, sSpawnNg);
		}
	}
	else
	{
		++sSpawnNg;
	}
}

// 🔴 v71 / docs/62 §1: 装備の**実効値**。自機は cvar を毎回読む（順序に依存させない）。
EXGearKsKind AXGearPawn::EffectiveKs() const
{
	extern int32 GXGearKsAllUnlockedRef();
	extern int32 GXGearKsEquipRef();
	if (!IsPlayerControlled()) { return EquippedKs; }
	int32 Pick = (GXGearKsEquipRef() >= 0) ? GXGearKsEquipRef() : KsRecommend;
	if (GXGearKsAllUnlockedRef() == 0) { Pick = 0; }
	return static_cast<EXGearKsKind>(FMath::Clamp(Pick, 0, 2));
}

// ============================================================================
// 🔴 v77 / docs/63 §2〜§4・§6: オーブ経済とキルストリーク・ツリー
// ============================================================================

// §2.1 獲得。🔴 現在 pt と累計 pt を**別に**積む（累計は減らない = §6 の土台）。
void AXGearPawn::AddKsPt(float Pt, const TCHAR* Why)
{
	if (Pt <= 0.f) { return; }
	KsPtCur += Pt;
	KsPtTotal += Pt;
	KsPtGained += Pt;
	UE_LOG(LogTemp, Warning,
	       // 🔴 粒の worth は**小数**（docs/38 §3 = 1 オーブ分を粒数で割る）。
	       //   %.0f で出すと「+0pt」に見えて収支が合わなくなる（v77 で実際に踏んだ）。
	       TEXT("[KSPT] %s %s +%.3fpt → 現在 **%.2f** / 累計 **%.2f**"
	            "（%s / バースト %d 連 / 速度 ×%.3f）"),
	       *GetName(), IsPlayerControlled() ? TEXT("(自機)") : TEXT("(bot)"),
	       Pt, KsPtCur, KsPtTotal, Why, KsBurstShots(), KsSpeedMul());
}

// §4(a) 報復割引: 受けた直後はコストが下がる（「相手が使うから自分も使う」）
// 🔴 v113 / docs/65 §2.1（Ric 裁定）: **コストは段ではなく各キルストリーク自身**が持つ。
//   旧 = `V77::TierCost[段]`（= 並べ替えただけで値段が変わっていた。docs/63 §3.1 を改訂）。
//   新 = `V113::KsKindCost[中身]`。段は「順番」だけを表し、値段は中身に付いて動く。
float AXGearPawn::KsTierCostEff(int32 Tier) const
{
	using namespace XGearTuning;
	const int32 Ti = FMath::Clamp(Tier, 0, V77::TierN - 1);
	const int32 Kind = FMath::Clamp(KsTierKind[Ti], 0, XGearKsKindNEff() - 1);
	float Base = float(V113::KsCostOf(Kind));
	// 検査専用の陰性対照（既定 0）。これが効いている間だけ中身 6 が 4pt になる。
	if (GXGearKsCostProbe != 0 && Kind == XGearKsKindNEff() - 1)
	{
		Base = float(V113::KsProbeCost);
	}
	return (RevengeT > 0.f) ? Base * (1.f - V77::RevengeDiscount) : Base;
}

// 🔴 v113: 価格表の実測ログ（engine が自分の値を出す = v101 の作法）。
//   「中身 → 定価」を全件出すので、解析側は**読むだけ**で済む。
void AXGearPawn::LogKsPriceTable(const TCHAR* Why) const
{
	using namespace XGearTuning;
	for (int32 i = 0; i < V77::TierN; ++i)
	{
		const int32 Kind = FMath::Clamp(KsTierKind[i], 0, XGearKsKindNEff() - 1);
		float Base = float(V113::KsCostOf(Kind));
		if (GXGearKsCostProbe != 0 && Kind == XGearKsKindNEff() - 1) { Base = float(V113::KsProbeCost); }
		UE_LOG(LogTemp, Warning,
		       TEXT("[KSCOST] %s 段%d ｜ 中身 **%s**（種別 %d）｜ 定価 **%.0fpt**"
		            " ｜ 実効 **%.2fpt**%s ｜ 陰性対照=%d"),
		       Why, i + 1, XGearKsTierName(Kind), Kind, Base, KsTierCostEff(i),
		       (RevengeT > 0.f) ? TEXT("（報復割引中）") : TEXT(""), GXGearKsCostProbe);
	}
}

void AXGearPawn::NoteKsReceived()
{
	using namespace XGearTuning;
	const bool bNew = (RevengeT <= 0.f);
	RevengeT = V77::RevengeSec;
	if (bNew)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[KSPT] %s が **報復割引** を獲得（%.0fs 間 コスト −%.0f%% / §4a）"),
		       *GetName(), V77::RevengeSec, V77::RevengeDiscount * 100.f);
	}
}

// §3.2 統一キーで発射。現在 pt が足りる段のうち**選択中のもの**が出る。
//   🔴 在庫がある限り連打できる（CD を置かない = docs/63 §3.2）。
// 🔴 v123 / docs/66 §4: 確認部屋の発動。**pt を消費せず**、段 → 実体だけを起こす。
//   TryFireTier と**同じ switch** を共有したいが、あちらは pt の判定と消費が本体なので、
//   ここは「実体を起こす」部分だけを呼ぶ（経済に触れない = docs/66 §4 の要求）。
// 🔴 v123 / docs/66 §4: 種別ごとの「出たか」を**観測量**で測る。
//   なぜ必要か = `TryBlade` / `GrantSentry` は **void** で、呼べたことしか分からない。
//   実際に初回の実走で **マッシュが何も出していないのに「発動」と記録された**
//   （保持物が無いと `UseHeldMash` が false を返して黙って終わる）。
//   docs/56 §3-B「在る ≠ 効く」そのもので、**自分の新しい計器が最初に踏んだ**。
//   → 呼ぶ前と後で**出来るはずの物を数え**、増えていなければ 🔴 を出す。
// 🔴 v174: この品目に**観測量があるか**（probe が知っているか）。
//   PracticeEffectProbe の switch が既定へ落ちる = 測れない、を構造で検出する。
bool AXGearPawn::HasPracProbe(int32 Kind) const
{
	const int32 NKind = XGearKsKindNEff();
	if (Kind < NKind) { return true; }            // キルストリークは全段に観測量がある
	const int32 E = Kind - NKind;
	if (E >= 0 && E <= 6) { return true; }        // 亜空間〜散布
	// 🔴 v179 §2b: 候補ボタンの観測量は**取込済みかどうかで別物**だが、
	//   どちらにも在る: 取込済み → 差し替えが起きる（EvoCandTally）/
	//   未取込 → ラベルと中央上に「🔴未取込」が読める（EvoNotice）。
	//   = **押して何も返らないボタンは存在しない**。
	return (E - 7) >= 0 && (E - 7) < XGearEvoCandN();   // 候補ボタン
}

int32 AXGearPawn::PracticeEffectProbe(int32 Kind) const
{
	const UWorld* W = GetWorld();
	if (!W) { return 0; }
	auto CountOf = [W](UClass* C) -> int32
	{
		int32 N = 0;
		for (TActorIterator<AActor> It(const_cast<UWorld*>(W), C); It; ++It) { ++N; }
		return N;
	};
	// ══════ 🔴 v140: **追加品目を先に捌く**（種別の switch より前）══════
	//   ⚠ 当初は switch の後ろに置いていたが、switch の `case 7:`（TEST_SLOT）が
	//     **添字 7 に来た亜空間を先に捕まえて 0 を返していた**。
	//     = `bExpectEffect = (K != 7)` と**同じ誤り**（添字のべた書き）が 2 箇所にあった。
	//     どちらも docs/56 §5.15 の生成器が「出ていない」として捕まえた。
	//   → 🔴 **登録簿を分けたら、添字で分岐している箇所を全部洗う**こと。
	const int32 NKindP = XGearKsKindNEff();
	if (Kind >= NKindP)
	{
		const int32 EIdx = Kind - NKindP;
		switch (EIdx)
		{
		case 0:   // 亜空間: 🔴 **開いた回数**（瞬間値ではない = v140 の窓外しの是正）
			if (const AXGearF1GameMode* G8 = AXGearF1GameMode::Get(GetWorld()))
			{
				return G8->RiftOpenedCount;
			}
			return 0;
		case 1: return CountOf(AXGearCrownbearer::StaticClass());
		case 2: return CountOf(AXGearLunaMater::StaticClass());   // 🔴 v143 繰り上げ
		// 🔴 v168 §1: 判定コンソール。**発動回数**で見る（実体の存否ではない）。
		//   並置した機体は元から居る = 存否では「出た」が測れない（§5.39）。
		case 3: case 4: case 5: case 6:
			if (const AXGearF1GameMode* G9 = AXGearF1GameMode::Get(const_cast<UWorld*>(W)))
			{
				return G9->PracJudgeCount(EIdx - 3);
			}
			return 0;
		// 🔴 v189 §1: 開始演出 = **再生した回数**（瞬間値ではない / §5.39）。
		//   口は 9.8s で閉じるので「今あるか」では窓を外す（v140 の亜空間と同じ型）。
		case 7:
			if (const AXGearF1GameMode* GA = AXGearF1GameMode::Get(const_cast<UWorld*>(W)))
			{
				return GA->StartRiftPlayCount;
			}
			return 0;
		// 🔴 v191 §1: 金との並置 = **並べた回数**（単調増加 / §5.39）
		case 8:
			if (const AXGearF1GameMode* GB = AXGearF1GameMode::Get(const_cast<UWorld*>(W)))
			{
				return GB->GoldPairCount;
			}
			return 0;
		// 🔴 v198 §1: RELIC を出した回数（単調増加 / §5.39）
		case 9:
			if (const AXGearF1GameMode* GR = AXGearF1GameMode::Get(const_cast<UWorld*>(W)))
			{
				return GR->RelicPracCount;
			}
			return 0;
		default:
			// 🔴 v173: 候補ボタン（7 以降）= 押された回数で見る。
			//   uasset が無くても「押せた」ことは測れる（差し替えの成否は [EVO-SWAP] が言う）。
			if (const AXGearF1GameMode* G10 = AXGearF1GameMode::Get(const_cast<UWorld*>(W)))
			{
				return G10->EvoCandCount(EIdx - 10);   // 🔴 v191: 金と並置 / 🔴 v198: RELIC のぶんずらす
			}
			return 0;
		}
	}
	switch (Kind)
	{
	// 🔴 v163 §1: 旧 `BladeMeleeCd > 0` は**寿命 3.0s = 観測の遅延 3.0s** で境界に乗り、
	//   22 ラン中 9 回（41%）落ちていた。発動回数（単調増加）へ差し替える。
	case 0: return KsEffectTally[0];

	// 🔴 v163 §1: 壁の実体は **寿命 1.14s（32m / 28m/s）< 遅延 3.0s**。
	//   即時判定が拾えていたので落ちていなかっただけで、ブレードと同じ欠陥。
	case 1: return KsEffectTally[1];

	case 2: return SentryT > 0.f ? 1 : 0;
	case 3: return GunT > 0.f ? 1 : 0;
	case 4: return CountOf(AXGearFoxhound::StaticClass());
	case 5: return CountOf(AXGearPhoenix::StaticClass());
	case 6: return CountOf(AXGearChain::StaticClass());
	// 🔴 v123: 8 種目は**自分のプローブを持つ**。
	//   最初は `default` に落ちていて、鎖の数を数えていた = **別物を測る計器**。
	//   docs/56 §3-A（別の駆動源の混入）の静的版で、足した種が既存の観測量を
	//   借りると「他人の成果で合格する」。足したものには必ず自分の観測量を。
	// 🔴 TEST_SLOT は実体を出さないので、観測量は**常に 0**。
	//   確認部屋のプローブは「増えたか」で判定するため、ここは必ず「出なかった」になる。
	//   それが正しい（空き枠が何かを出したら、そちらが欠陥）。
	case 7: return 0;
	default: break;
	}
	return 0;
}

void AXGearPawn::PracticeFire(int32 Kind, const TCHAR* Why)
{
	using namespace XGearTuning;
	const int32 K = FMath::Clamp(Kind, 0, XGearPracItemN() - 1);
	const int32 NKind = XGearKsKindNEff();

	// 🔴 確認部屋は**経済を迂回する**（docs/66 §4）。pt を迂回するだけでなく、
	//   「拾っていないと使えない」前提も迂回する — でないとマッシュは永久に出ない。
	//   これは**確認部屋の中だけ**の措置で、試合側の前提には触っていない。
	if (K == 1 && !bMashHeld && GXGearPracNoGrant == 0)
	{
		bMashHeld = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRACTICE] マッシュの保持を付与（確認部屋は拾得の前提も迂回する）"));
	}

	// 🔴 時計で読む種（セントリー / 4WayGun / 8 種目）は、**撃つ前に 0 へ戻す**。
	//   そうしないと「既に点いている」状態では増分が出ず、出ているのに 🔴 と報告される
	//   （8 種目をセントリーへ写した初回の実走で実際にこれを踏んだ）。
	//   確認部屋だけの措置で、試合側の持続は触っていない。
	if (K == 2 || K == 7) { SentryT = 0.f; }
	if (K == 3)           { GunT = 0.f; }

	const int32 Before = PracticeEffectProbe(K);
	// 🔴 v140: 品目が種別を超えたら**確認部屋の追加品目**（GameMode が持つ）。
	//   SpawnTierEntity に 8 以上を渡すと黙って既定へ落ちる（= 無言で別物が出る）ので、
	//   ここで経路を分ける。どちらの経路も**観測量の前後**で判定する点は同じ。
	if (K >= NKind)
	{
		if (AXGearF1GameMode* GMx = AXGearF1GameMode::Get(GetWorld()))
		{
			GMx->PracticeSpawnExtra(K - NKind, this);
		}
	}
	else
	{
		SpawnTierEntity(K, TEXT("確認部屋"));
	}
	const int32 After = PracticeEffectProbe(K);
	const bool bOut = (After > Before);
	if (bOut) { ++PracticeFired; }

	// 🔴 ログは**呼んだ後**に、観測量つきで出す（呼べた = 出た と書かない）
	UE_LOG(LogTemp, Warning,
	       TEXT("[PRACTICE] %s **%s**（%s / pt は消費しない = %.2fpt のまま / 観測量 %d→%d）"),
	       bOut ? TEXT("発動") : TEXT("🔴 **何も出なかった**"),
	       XGearPracItemName(K), Why, KsPtCur, Before, After);
	// 🔴 v124: TEST_SLOT（8 種目）は**実体を出さないのが正しい**ので 🔴 を出さない。
	//   ここで一律に Error を出すと「空き枠が仕様どおり空である」ことを欠陥として報告してしまう
	//   = docs/56 §3-E「正しい物を違反と呼ぶ」。期待値を持たせて切り分ける。
	// 🔴 v140: 「出ないのが正しい」のは **TEST_SLOT だけ**。
	//   ⚠ ここは `K != 7` と**添字をべた書き**していて、v140 で登録簿を分けた結果
	//     **亜空間が添字 7 に来て TEST_SLOT 扱いされた**（= 出ていないのに仕様扱いで
	//     黙殺され、再判定にも載らなかった）。docs/56 §5.15 の生成器が捕まえた。
	//   → 添字ではなく**名前**で判定する（登録簿が動いても追従する）。
	const bool bExpectEffect = (FString(XGearPracItemName(K)) != TEXT("TEST_SLOT"));
	if (!bOut && bExpectEffect)
	{
		// ══════ 🔴 v140: **即時に 🔴 と書かない。遅れて出るものがある** ══════
		//   v140 の初回実測で亜空間と王の宝珠が「出なかった」と報告されたが、
		//   どちらも**同じフレームには出ない**ものだった
		//   （亜空間は次の Tick で開き、宝珠は王の降臨フェーズで湧く）。
		//   = 欠陥ではなく**観測の窓が効果の遅れに合っていなかった**
		//     （docs/56 §5.10「標本は周期を解像できること」の遅延版）。
		//   → 猶予を置いて**もう一度測り**、そこで初めて合否を決める。
		PracPendKind.Add(K);
		PracPendBefore.Add(Before);
		PracPendDue.Add(GetWorld()->GetTimeSeconds() + 3.0f);
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRACTICE] %s は即時には変化なし → **3.0s 後に再判定**"
		            "（遅れて出るものがあるため / 合否はそのときに決める）"),
		       XGearPracItemName(K));
	}
	else if (!bOut)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRACTICE] TEST_SLOT は実体なしが仕様（配線だけ通っている = v124 §0 裁定）"));
	}
}

// 🔴 v123 / docs/66 §4「発動中の状態が読めること（持続時間の残り・対象・終了）」。
//   7 種のうち**自機に時計があるのは 2 種だけ**（4WayGun / セントリー）で、
//   狐・不死鳥・鎖は**別アクタ**、ブレード・マッシュは**瞬間**。
//   → 自機の変数だけを並べると「出したのに何も表示されない」種が 5 つ出る
//     （docs/56 §3-B「在る ≠ 読める」の型）。**世界を走査して実体から読む**。
FString AXGearPawn::PracticeStatusLine() const
{
	using namespace XGearTuning;
	TArray<FString> Parts;

	// ── 自機側に時計がある 2 種
	if (GunT > 0.f)
	{
		Parts.Add(FString::Printf(TEXT("4WayGun 残 %.1fs（%d 発）"), GunT, GunShots));
	}
	if (SentryT > 0.f) { Parts.Add(FString::Printf(TEXT("セントリー 残 %.1fs"), SentryT)); }

	// ── 別アクタの 3 種（**自分が召喚したものだけ**を拾う）
	if (UWorld* W = GetWorld())
	{
		for (TActorIterator<AXGearFoxhound> It(W); It; ++It)
		{
			if (It->PracMaster() != this) { continue; }
			Parts.Add(FString::Printf(TEXT("狐 残 %.1fs ｜ 枝 %s ｜ 追突 %d/%d"),
			                          FMath::Max(0.f, V63::FOX_LifeSec - It->PracLifeT()),
			                          AXGearFoxhound::BranchName(It->PracBranch()),
			                          It->PracRams(), V63::FOX_MaxRams));
		}
		for (TActorIterator<AXGearPhoenix> It(W); It; ++It)
		{
			if (!It->PracActive() || It->PracMaster() != this) { continue; }
			// 🔴 §4.1: 照らしている相手の名前と**のべ照射秒**を出す。
			//   これが v114 以降「撮れていない」の中身なので、絵と一緒に数字でも残す。
			const AXGearPawn* Tg = It->PracTarget();
			Parts.Add(FString::Printf(TEXT("不死鳥 残 %.1fs ｜ 照射 %s ｜ のべ %.1fs"),
			                          FMath::Max(0.f, V63::PHX_DurSec - It->PracRoleT()),
			                          Tg ? *Tg->GetName() : TEXT("標的なし"), It->PracLitSec()));
		}
		for (TActorIterator<AXGearChain> It(W); It; ++It)
		{
			if (It->PracSummoner() != this) { continue; }
			const AXGearPawn* Tg = It->PracTarget();
			Parts.Add(FString::Printf(TEXT("鎖 残 %.1fs ｜ 標的 %s%s"),
			                          FMath::Max(0.f, V106::CHAIN_LifeSec - It->PracLifeT()),
			                          Tg ? *Tg->GetName() : TEXT("探索中"),
			                          It->PracBoundT() > 0.f
			                              ? *FString::Printf(TEXT(" ｜ **拘束 %.1fs**"),
			                                                 It->PracBoundT())
			                              : TEXT("")));
		}
	}

	// ── 瞬間の 2 種は CD で「効いた」が読める
	if (BladeMeleeCd > 0.f) { Parts.Add(FString::Printf(TEXT("ブレード CD %.1fs"), BladeMeleeCd)); }
	// 🔴 v179 §2b: 着せ替えの結果（成功 / 未取込）。押して**何も出ない**をやめる。
	if (EvoNoticeT > 0.f) { Parts.Add(EvoNoticeText); }
	return FString::Join(Parts, TEXT("　｜　"));
}

bool AXGearPawn::TryFireTier(int32 Tier, const TCHAR* Why)
{
	using namespace XGearTuning;
	const int32 Ti = FMath::Clamp(Tier, 0, V77::TierN - 1);
	const float Cost = KsTierCostEff(Ti);
	if (KsPtCur < Cost)
	{
		++KsDenyN;
		// 🔴 v120 §2（Ric 実走 = 出ない / docs/65 §3.2「触れば応える」の違反）:
		//   ここは**コメントだけが「ログ + 既存の拒否音」と言っており、実際には
		//   NotifyReject を一度も呼んでいなかった** = 押しても**何も返らない**。
		//   v41.1 で全アビリティへ横展開したはずの拒否フィードバックが、
		//   **キルストリークだけ繋がっていなかった**（docs/56 §3-M = 片側漏れ）。
		//   理由 1 = 資源不足（HUD は橙で明滅 / 0 は赤 = CD・前提未達）。
		NotifyReject(TEXT("G"), 1, TEXT("pt 不足"));
		LastRejectReason = TEXT("pt 不足");
		LastRejectT = 1.6f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KSPT] %s 段%d 発射拒否: 現在 %.2fpt < コスト %.1fpt%s"),
		       *GetName(), Ti + 1, KsPtCur, Cost,
		       RevengeT > 0.f ? TEXT("（報復割引あり）") : TEXT(""));
		return false;
	}
	KsPtCur -= Cost;
	KsPtSpent += Cost;
	++KsFireN;
	const int32 Kind = KsTierKind[Ti];   // 🔴 v79: ストアの並べ替えを反映
	UE_LOG(LogTemp, Warning,
	       TEXT("[KSPT] %s **段%d 発射**（%s / コスト %.1fpt%s）→ 残り **%.2fpt**（%s）"),
	       *GetName(), Ti + 1, XGearKsTierName(Kind), Cost,
	       RevengeT > 0.f ? TEXT(" = 報復割引") : TEXT(""), KsPtCur, Why);
	// 段 → 実体（🔴 v123: **共有関数へ抽出**。確認部屋と試合で 2 実装にしない）
	SpawnTierEntity(Kind, TEXT("KSツリー"));
	return true;
}

// 🔴 v123 / docs/66: 段（中身）→ 実体。**試合と確認部屋が共有する唯一の経路**。
//   抽出した理由 = 確認部屋側に同じ switch を書くと、段を足したとき片方だけ古くなる
//   （docs/56 §3-M の型を、作る前に避ける）。
void AXGearPawn::SpawnTierEntity(int32 Kind, const TCHAR* Why)
{
	switch (Kind)
	{
	case 0: TryBlade(Why); break;
	// 🔴 v163 §3: **キルストリークの段そのものが権利**（拾得物を前提にしない）。
	//   v162 でフィールドアイテムを止めたら、試合中に `bMashHeld` を立てる経路が
	//   `XGearItemPickup` だけだったため、**マッシュのキルストリークが黙って死んだ**
	//   （UseHeldMash は保持が無いと false を返して何も言わずに終わる）。
	//   = 冠の欠片と王の宝珠の型（片方を消すと、同じ資源に相乗りしていた側も落ちる）。
	//   docs/63 の裁定「マッシュはツリー最下段へ移す」に従い、段から出すときは
	//   ここで権利を与える。拾得物が戻っても二重には増えない（bool なので冪等）。
	case 1:
		bMashHeld = true;
		UseHeldMash(GetActorForwardVector(), Why);
		break;
	case 2: GrantSentry(); break;                                   // セントリー
	case 3: GrantKillstreak(static_cast<EXGearKsKind>(0)); break;   // 4WayGun
	case 4: GrantKillstreak(static_cast<EXGearKsKind>(1)); break;   // 狐
	case 5: GrantKillstreak(static_cast<EXGearKsKind>(2)); break;   // 不死鳥
	// 🔴 v124 §0 裁定: TEST_SLOT は**存在するだけ**。実体を出さない。
	//   v123 は既存のセントリーへ写したが、裁定は「中身は入れない」なので取り下げる。
	//   → 増加耐性が測りたいのは **registry・名前・意匠・寸法・当たり判定**の経路であって、
	//     発動の中身ではない。押したことはログに残す（配線が通った証拠はこれで足りる）。
	case 7:
		UE_LOG(LogTemp, Warning,
		       TEXT("[KS] TEST_SLOT は増加耐性の検査用の空き枠です（実体なし = v124 §0 裁定）"));
		break;
	case 8:
		// 🔴 v137: 亜空間。**実装と同じ版で部屋から呼べる**ようにする（docs/56 §5.13）
		if (AXGearF1GameMode* GM8 = AXGearF1GameMode::Get(GetWorld()))
		{
			GM8->PracticeOpenRift();
		}
		break;
	default:
	{
		// 🔴 v106 / docs/63 §3.1: **這い寄る鎖**（最上段）。
		const FVector At = GetActorLocation() + GetActorForwardVector() * 300.f;
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AXGearChain* C = GetWorld()->SpawnActor<AXGearChain>(
				AXGearChain::StaticClass(), At, GetActorRotation(), SP))
		{
			C->Setup(this);
		}
		break;
	}
	}
}

// 🔴 v79 / docs/63 §5: ストアの並べ替え。段 A と段 B の中身を入れ替える。
// 🔴 v113 / docs/65 §2.1 改訂: コストは**中身に紐づく**ので、入れ替えると
//   「値段が段と一緒に動く」のではなく「値段が中身に付いて移動する」。
//   ログは**入れ替えた後の実効コスト**を出す（段の定価表はもう存在しない）。
void AXGearPawn::StoreSwap(int32 A, int32 B, const TCHAR* Why)
{
	using namespace XGearTuning;
	if (A < 0 || B < 0 || A >= V77::TierN || B >= V77::TierN || A == B) { return; }
	const int32 Tmp = KsTierKind[A];
	KsTierKind[A] = KsTierKind[B];
	KsTierKind[B] = Tmp;
	UE_LOG(LogTemp, Warning,
	       TEXT("[STORE] 並べ替え: 段%d(%.0fpt)=**%s** ↔ 段%d(%.0fpt)=**%s**（%s）"),
	       A + 1, KsTierCostEff(A), XGearKsTierName(KsTierKind[A]),
	       B + 1, KsTierCostEff(B), XGearKsTierName(KsTierKind[B]), Why);
}

// §2.3 執行されると**現在 pt の半分**を死体オーブとして落とす（溜め込みは賭け）
float AXGearPawn::KsDropOnExecuted()
{
	using namespace XGearTuning;
	const float Drop = KsPtCur * V77::PtDropRatio;
	if (Drop <= 0.f) { return 0.f; }
	KsPtCur -= Drop;
	KsPtDropped += Drop;
	UE_LOG(LogTemp, Warning,
	       // 🔴 v101 / C-48: %.1f では**比率を検算できない**（0.45 が「0.4」と出る）。
	       //   B-e「執行で現在 pt の半分」が測れなかった原因なので %.4f へ上げる。
	       TEXT("[KSPT] %s 執行された → **現在 pt の %.0f%% = %.4fpt を落とす**"
	            // 🔴 v101: 残りも %.4f へ（落としだけ精度を上げても**比が検算できない** =
	            //   0.1042 / 0.10 → 51.03% と出て、丸めなのか実装なのか分からなくなる）。
	            "（残り %.4f / 🔴 累計 %.4f は減らない = §6 の強化は維持）"),
	       *GetName(), V77::PtDropRatio * 100.f, Drop, KsPtCur, KsPtTotal);
	return Drop;
}

// §6.3 バースト射撃（**累計 pt** 連動 = 使っても失われない）
int32 AXGearPawn::KsBurstShots() const
{
	using namespace XGearTuning;
	if (KsPtTotal >= V77::BurstPt[2]) { return 5; }
	if (KsPtTotal >= V77::BurstPt[1]) { return 4; }
	if (KsPtTotal >= V77::BurstPt[0]) { return 3; }
	return 2;
}

// §6.2 速度（**累計 pt** 連動・最大 +8%。手触りを壊さない範囲）
float AXGearPawn::KsSpeedMul() const
{
	using namespace XGearTuning;
	const float K = FMath::Clamp(KsPtTotal / V77::SpeedFullPt, 0.f, 1.f);
	return 1.f + V77::SpeedMaxBonus * K;
}

void AXGearPawn::GrantKillstreak(EXGearKsKind Kind)
{
	using namespace XGearTuning;
	if (Kind == EXGearKsKind::FourWayGun)
	{
		GunT = V63::GUN_DurSec;
		GunFireT = 0.f;
		GunShots = 0;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KS] 発動 4WayGun %s（持続 %.1fs / 間隔 %.2fs / **機体基準**の水平 4 方向 "
		            "= [Q]2 初期値 / 麻痺のみ・HP は削らない）"),
		       *GetName(), V63::GUN_DurSec, V63::GUN_IntervalSec);
	}
	else if (Kind == EXGearKsKind::Phoenix)
	{
		// 🔴 v71 / docs/62 §2: 監視鴉 = **光で所在を暴く**（ダメージ・デバフなし）。
		//   上空 25m へ上がり、召喚者の周囲を旋回しながら敵機 1 体を照らす。
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		const FVector At = GetActorLocation() + FVector(0.f, 0.f, V63::PHX_AltM * M2CM);
		if (AXGearPhoenix* Ph = GetWorld()->SpawnActor<AXGearPhoenix>(
				AXGearPhoenix::StaticClass(), At, GetActorRotation(), SP))
		{
			Ph->BeginRole(this);
		}
	}
	else
	{
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		const FVector At = GetActorLocation() + GetActorForwardVector() * 2.f * M2CM;
		if (AXGearFoxhound* F = GetWorld()->SpawnActor<AXGearFoxhound>(
				AXGearFoxhound::StaticClass(), At, GetActorRotation(), SP))
		{
			F->Setup(this);
		}
	}
}

// §1.3 被弾効果 = 麻痺（減速 + 視界不良）。**HP は削らない**。
// 🔴 重ねがけは**延長のみ**（強度は加算しない = docs/60 §1.3）。上限は CFG。
void AXGearPawn::ApplyParalyze(float Sec, const TCHAR* Why)
{
	// 🔴 v131 / docs/67 §2: 被弾の揺れ = **細かく長い震え**（麻痺の性格）
	ApplyImpactShake(int32(V131::EImpact::Gun), FVector::ZeroVector, Why);
	// 🔴 v77 / docs/63 §4(a): **キルストリークを受けた機体は報復割引**（8s・−30%）。
	//   「相手が使うから自分も使う」を成立させ、全員が温存する均衡を崩す。
	NoteKsReceived();
	using namespace XGearTuning;
	const float Before = ParalyzeT;
	ParalyzeT = FMath::Min(ParalyzeT + Sec, V63::GUN_ParalyzeCapS);
	ApplyTurfSlow(V63::GUN_ParalyzeMul, ParalyzeT, TEXT("4WayGun 麻痺"));
	ShakeTimer = FMath::Max(ShakeTimer, V63::GUN_ShakeSec);   // 視界不良（turf のめまい感を流用）
	UE_LOG(LogTemp, Log,
	       TEXT("[KS] 麻痺 %s（%s / %.2fs → %.2fs・上限 %.1fs / 減速 ×%.2f / HP 不削）"),
	       *GetName(), Why, Before, ParalyzeT, V63::GUN_ParalyzeCapS, V63::GUN_ParalyzeMul);
}

void AXGearPawn::StartFlip(const TCHAR* Why)
{
	// 🔴 v131 / docs/67 §2: 転倒は**単発の強打**。ただし**原因で性格を分ける**
	//   （セムテックス = 爆風で煽られる / 狐 = 横から突かれる）。
	{
		const FString W(Why ? Why : TEXT(""));
		const int32 K = W.Contains(TEXT("セムテックス"))
			? int32(V131::EImpact::Semtex)
			: (W.Contains(TEXT("追突")) ? int32(V131::EImpact::FoxRam)
			                            : int32(V131::EImpact::Clash));
		ApplyImpactShake(K, GetActorForwardVector(), Why);
	}
	if (bDying)
	{
		return;
	}
	// 🔴 v48 §4（docs/31 §2.1 追記）: 行動阻害族（FLIP/MASH）は**同時 1 本・残時間の長い方**。
	//   既存 MASH の残りが FLIP 全長より長ければ FLIP は入らない（完封スタックを作らない）
	if (MashStunT > SMTX_FlipSec)
	{
		UE_LOG(LogTemp, Log, TEXT("[SMTX] FLIP 棄却（MASH 残 %.1fs > %.1fs = 阻害族 1 本）"),
		       MashStunT, SMTX_FlipSec);
		return;
	}
	MashStunT = 0.f;
	MashPushT = 0.f;
	const bool bWasFlipped = FlipT > 0.f;
	FlipT = SMTX_FlipSec;
	if (!bWasFlipped)
	{
		++FlipCount;
		FlipStartAt = GetWorld()->GetTimeSeconds();
		UE_LOG(LogTemp, Warning,
		       TEXT("[SMTX] FLIP 開始 %s（%s / %.1fs 操作不能 → 自動起床。HP %.0f 不変）"),
		       *GetName(), Why, SMTX_FlipSec, HP);
	}
}

// 🔴 v48 §4 MASH: 硬直 + 押出（HP 不変 = 死の経路不変。押された先が管轄・柱なら「場所が殺す」）
void AXGearPawn::ApplyMash(const FVector& PushDir, const TCHAR* By)
{
	if (bDying)
	{
		return;
	}
	// 阻害族 1 本・残長優先: FLIP の残りが MASH 全長より長ければ入らない
	if (FlipT > V48::MashStunSec)
	{
		UE_LOG(LogTemp, Log, TEXT("[MASH] 棄却（FLIP 残 %.1fs > %.1fs = 阻害族 1 本）"),
		       FlipT, V48::MashStunSec);
		return;
	}
	FlipT = 0.f;
	MashStunT = V48::MashStunSec;
	MashPushT = V48::MashPushSec;
	MashPushDir = PushDir.GetSafeNormal2D();
	const float Before = HP;
	UE_LOG(LogTemp, Warning,
	       TEXT("[MASH] 命中 %s ← %s（硬直 %.1fs + 押出 %.0fm/%.1fs / HP %.0f→%.0f 不変）"),
	       *GetName(), By, V48::MashStunSec, V48::MashPushM, V48::MashPushSec, Before, HP);
}

// 🔴 v62-9 [Q]6（Ric 裁定）: 「自分の浮上ドローン」を返す唯一の窓。
//   プレイヤーの E（TryLaunchTurf）も bot の判断もここを通す = 別駆動源を作らない（docs/56 類型A）。
AXGearCaptureDrone* AXGearPawn::FindMyLiveDrone() const
{
	if (!GetWorld()) { return nullptr; }
	for (TActorIterator<AXGearCaptureDrone> Di(GetWorld()); Di; ++Di)
	{
		if (Di->IsBalloonLive() && Di->GetOwnerPawn() == this)
		{
			return *Di;
		}
	}
	return nullptr;
}

// 「撃たれうる状況か」= 自分以外の機体がバルーンのショット射程内に居る。
//   被弾してから守るのでは遅い（1 発で剥がれる）ので、**脅威の存在**で判断する。
bool AXGearPawn::IsMyDroneThreatened(float& OutNearestEnemyM) const
{
	OutNearestEnemyM = TNumericLimits<float>::Max();
	const AXGearCaptureDrone* D = FindMyLiveDrone();
	if (!D) { return false; }
	if (D->HasShield()) { return false; }   // 既に守られている = 撃つ理由がない
	const FVector B = D->GetBalloonLoc();
	for (TActorIterator<AXGearPawn> Pi(GetWorld()); Pi; ++Pi)
	{
		const AXGearPawn* P = *Pi;
		if (!P || P == this || P->IsDying()) { continue; }
		OutNearestEnemyM = FMath::Min(OutNearestEnemyM,
		                              FVector::Dist(P->GetActorLocation(), B) / M2CM);
	}
	return OutNearestEnemyM <= V62B::PodThreatRM;
}

void AXGearPawn::TryLaunchTurf(const TCHAR* Why, float LaunchRMOverride)
{
	if (bDying)
	{
		return;
	}
	bool bValid = false;
	const TArray<FTurfDef>& Defs = XGearTurf::Registry(bValid);
	if (!bValid || Defs.Num() == 0)
	{
		UE_LOG(LogTemp, Error, TEXT("[TURF] 🔴 発射不可: レジストリ無効（起動ログの 🔴 を直す）"));
		return;
	}
	if (TurfCdT > 0.f)
	{
		UE_LOG(LogTemp, Log, TEXT("[TURF] CD 中（残 %.1fs）%s"), TurfCdT, *GetName());
		NotifyReject(TEXT("E"), 0, TEXT("CD"));   // v41.1: turf CD を体感で返す
		return;
	}
	if (Energy < TURF_EnergyCost)
	{
		UE_LOG(LogTemp, Log, TEXT("[TURF] Energy 不足（%.0f/%.0f）"), Energy, TURF_EnergyCost);
		return;
	}
	if (TurfActive >= TURF_MaxActive)
	{
		UE_LOG(LogTemp, Log, TEXT("[TURF] MaxActive 到達（%d）"), TurfActive);
		return;
	}
	// 🔴 v49 §6 転生（docs/49 / docs/31 v6）: E = **シールドポッド** — 自分の浮上ドローンにのみ吸着。
	//   ドローン不在なら消費せず拒否（v41.1 の拒否 FB で体感を返す）
	// 🔴 v62-9 [Q]6: 探索を `FindMyLiveDrone()` へ括り出した（bot が同じ問いを立てられるように）。
	AXGearCaptureDrone* MyDrone = FindMyLiveDrone();
	if (!MyDrone)
	{
		UE_LOG(LogTemp, Log, TEXT("[TURF] 拒否: 浮上ドローンなし（シールドの守り先がない）%s"), *GetName());
		NotifyReject(TEXT("E"), 0, TEXT("ドローンなし"));
		return;
	}
	if (MyDrone->HasShield())
	{
		UE_LOG(LogTemp, Log, TEXT("[TURF] 拒否: 既にシールド展開中 %s"), *GetName());
		NotifyReject(TEXT("E"), 0, TEXT("展開中"));
		return;
	}
	const FTurfDef& D = Defs[0];   // 基本実装 = 全機 TURF_STD（per-gear 割当は docs/31 §9 将来枠）
	SpendEnergy(TURF_EnergyCost);
	TurfCdT = TURF_CDSec;
	// v37（docs/31 §0g / Ric 指示）: 真上 → **前方低伸射出**。リグは Override 0 = 在地
	//（縄張り力学の検証は着点位置に依存させない = §7.1 の「外側に逃がす」）
	const float LaunchRM = (LaunchRMOverride >= 0.f)
		? LaunchRMOverride
		: ((GXGearTurfLaunchRM >= 0.f) ? GXGearTurfLaunchRM : TURF_LaunchRM);
	const FVector Fw = GetActorForwardVector().GetSafeNormal2D();
	const bool bFwd = LaunchRM > 0.01f && !Fw.IsNearlyZero();
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearTurfBall* Orb = GetWorld()->SpawnActor<AXGearTurfBall>(
		AXGearTurfBall::StaticClass(),
		bFwd ? GetActorLocation() + Fw * 0.8f * M2CM + FVector(0.f, 0.f, 80.f)
		     : GetActorLocation() + FVector(0.f, 0.f, 120.f),
		FRotator::ZeroRotator, SP);
	if (Orb)
	{
		++TurfActive;
		Orb->Setup(this, D, bFwd ? Fw : FVector::ZeroVector, bFwd ? LaunchRM : 0.f);
		Orb->SetShieldTarget(MyDrone);   // v49 §6: 縄張りではなくドローンへ吸着（転生）
		// v37 SE 差別化（docs/35 §4b）: turf = 射出時に低いトン（semtex は射出音なし）
		PlayFeedbackThump(0.4f, 320.f, TEXT("シールドポッド射出"));
	}
	// ================= 🔴 v62-12 §5（Ric 裁定）: 盗みの応酬 =================
	//   シールド射出と**同時に**、射出者の真下へもう 1 つ turfball を置く。
	//   これが「横取りに来た機体」へ反撃する = 獲物を守る側にも牙がある。
	//   🔴 死の経路 = 執行のみ は**不変**。反撃は HP を削らず、押し出しと減速だけ
	//     （FLIP/MASH の阻害族ではなく、既存の TurfSlow と同じ族に載せる）。
	{
		// 🔴 v62-14 §3（Ric 裁定 = 縄張りの共犯関係）: **同じ縄張り内なら既存個体へ吸収させる**。
		//   新しい球を増やすのではなく、既に在る縄張りが**濃くなる**。
		//   吸収できたらここで終える（護衛球は増やさない = 場が球だらけにならない）。
		{
			AXGearTurfBall* Host = nullptr;
			float BestD = 1e18f;
			for (TActorIterator<AXGearTurfBall> Ti(GetWorld()); Ti; ++Ti)
			{
				AXGearTurfBall* B = *Ti;
				// 🔴 v62-14 §3 の絞り込み（実測で是正）: 初版は**シールドポッドまで吸収対象**にしたため、
				//   ほぼ全ての射出が融合に化けて **護衛球が一度も出なくなった**（実測 融合 74 / 護衛 0）。
				//   Ric の「同じ**縄張り**内」= 地上/滞空して縄張りを張っている個体のこと。
				//   ドローンに随伴中のポッドは縄張りではないので host にしない。
				if (!B || !B->IsConsumable()) { continue; }
				if (B->IsShieldPod()) { continue; }
				const float HostD = FVector::Dist2D(B->GetActorLocation(), GetActorLocation()) / M2CM;
				if (HostD <= B->StageRangeM() * V62P::FuseRangeMul && HostD < BestD)
				{
					BestD = HostD; Host = B;
				}
			}
			if (Host)
			{
				// 吸収の入力側は「射出しようとした個体」= まだ生成していないので this を渡さない。
				// Host 側で段階を上げ、視覚（閃光・拡大・増光）で「2 つが 1 つ」を見せる。
				// 🔴 v62-16 ■8（Ric 裁定）: **射出が成立したら、融合の有無と独立に必ずバリアを張る。**
				//   v62-14 はここで `return` していたため、**融合したときだけ護衛球が出なかった**
				//   = 同じ操作（E）の結果が融合の有無で変わる = プレイヤーから見て不整合だった。
				//   融合は「既存個体が強くなる」ボーナスであって、**射出の対価を奪うものではない**。
				//   → return を外し、融合しても下の護衛球生成へ必ず進む。
				if (Host->TryAbsorb(nullptr))
				{
					UE_LOG(LogTemp, Warning,
					       TEXT("[TURF] v62-14 §3 縄張り内の射出 → 既存個体へ吸収（%.1fm）"
					            " + v62-16 ■8: バリアは**融合と独立に**張る"),
					       BestD);
				}
			}
		}
		FActorSpawnParameters GP;
		GP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AXGearTurfBall* Guard = GetWorld()->SpawnActor<AXGearTurfBall>(
				AXGearTurfBall::StaticClass(),
				GetActorLocation() + FVector(0.f, 0.f, 40.f), FRotator::ZeroRotator, GP))
		{
			++TurfActive;
			Guard->Setup(this, D, FVector::ZeroVector, 0.f);   // 在地 = 真下
			Guard->MakeStealGuard(this);                        // 反撃する個体にする
			UE_LOG(LogTemp, Warning,
			       TEXT("[TURF] v62-12 §5 盗みの応酬: %s の真下に護衛球を配置"
			            "（半径 %.0fm / 押出 %.0fm/s / 減速 ×%.2f・HP は削らない）"),
			       *GetName(), V62M::TurfGuardRM, V62M::TurfGuardKB, V62M::TurfGuardSlow);
		}
	}
}
