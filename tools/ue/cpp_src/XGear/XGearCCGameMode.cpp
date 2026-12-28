#include "XGearCCGameMode.h"
#include "XGearCCFlow.h"   // 🔴 段 6: CORE CONQUEST の導線
#include "XGearCCMeet.h"   // 🔴 HUD4 段 D: 作戦会議
#include "XGearCCSound.h"  // 🔴 段 6: 仮の音（画面の決定）
#include "XGearPlatform.h"   // 🔴 段 6: 名札（手元の親の名前）
#include "XGearCCCfg.h"
#include "XGearCCBoard.h"
#include "XGearGTProbe.h"
#include "XGearCCHUD.h"
#include "Kismet/GameplayStatics.h"   // β P2（§5v）: 撮る間は時間を止める（同じ瞬間の枚）
#include "XGearCCSimStat.h"    // 🔴 完成フェーズ 段 1: 刻みの計器（[CC-SIMCOST]・[CC-STATE]・[CC-SCRIPT]）
#include "XGearCCRules.h"      // 🔴 完成フェーズ 段 3: 規則
#include "XGearCCBot.h"        // 🔴 完成フェーズ 段 5: bot
#include "XGearCCBoardView.h"   // 🔴 完成フェーズ 段 1 ④-2: 盤面の見えの適用
#include "XGearCCGameState.h"   // 🔴 完成フェーズ 段 1: 規則の器（全員に配る試合の状態・持ち主の状態・持ち主の口）
#include "XGearCCMovement.h"
#include "TimerManager.h"
#include "XGearCCTeamState.h"
#include "XGearCCCombatView.h"   // docs/93 P1: 撮るリグ（見せ弾の口）
#include "XGearCCWall.h"         // p230: 撮るリグの結晶の壁（名札・味方の影の枚）
#include "XGearCCPawn.h"
#include "Components/BoxComponent.h"   // 🔴 tune9 段 1: 直線の測り（船体の箱で掃く）
#include "XGearCCFx2.h"   // P1 VFX 第 1 段: 撮るリグ
#include "XGearCCTuning.h"
#include "XGearCCExt.h"           // C-2P: 増築の動く部品（可動橋・レリック・仮の形の札）
#include "XGearCCFilm.h"          // β 橋と撮影: 紹介映像の UE 撮影の口（撮影用・xgear.CCFilm が空の間は何もしない）
#include "XGearLook.h"            // 世界の見え（全モード共通）
#include "XGearLookLA.h"          // L-A（docs/80）: 部品ごとのビット xgear.LA
#include "XGearLookLB.h"          // L-B（docs/82）: 部品ごとのビット xgear.LB
#include "XGearTuning.h"          // L-A の値（XGearTuning::LA::CC）
#include "XGearShell.h"           // 確認部屋の入口・Esc（部品）
#include "XGearCCProbe.h"         // PKG1（計器）
#include "XGearCCHudWidget.h"     // 🔴 2026-11-24: タイトルの背景の絵が在るか（在る間だけ世界の描画を止める）
#include "Engine/GameViewportClient.h"   // 🔴 2026-11-24: タイトルの間は世界を描かない（bDisableWorldRendering）
#include "Kismet/KismetSystemLibrary.h"  // 🔴 2026-11-24: タイトルの「終了」
#include "RenderCore.h"                  // 🔴 2026-11-24: タイトルの間の重さ（GRenderThreadTime）
#include "RHI.h"                         // 🔴 2026-11-24: タイトルの間の重さ（GGPUFrameTime）
#include "Camera/CameraActor.h"          // 框の撮影（段 8）: 置いたカメラ
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/LocalPlayer.h"          // 🔴 HUD4k: 撮る口 17 のずらしの番号（手元の視点の状態を読む）
#include "SceneView.h"
#include "SceneManagement.h"
#include "RenderingThread.h"
#include "UnrealClient.h"               // FScreenshotRequest
#include "XGearPerf.h"                  // NoteArtifact（撮影のヒッチを性能の計測から外す）
#include "Components/BoxComponent.h"               // 坂の周回（段 10）: 機体どうしの当たりだけを切る
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"   // β 橋と撮影: 部品の洗い出し（インスタンスの数）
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
#include "Misc/PackageName.h"   // 🔴 2026-11-24: CC のマップの読み直し（ReloadCC）

#if !UE_BUILD_SHIPPING
FString XGearCCMoveStamp();   // 🔴 tune8 4 回目: 証人の版の札（XGearCCMovement.cpp の末尾）
#endif
static float GXGearCCEndHoldSec = 2.2f;
static FAutoConsoleVariableRef CVarXGearCCEndHoldSec(TEXT("xgear.CCEndHoldSec"), GXGearCCEndHoldSec, TEXT("CC 決着の見せ場の間（秒・既定 2.2）= 試合が終わってからリザルトへ移るまで。xgear.CCFxSet ≥ 3 の間だけ効く・0 = すぐ（前のまま）"));

using namespace XGearCC;

// ════ CFG（-1 = XGearCCTuning の値）════
//   🔴 完成フェーズ 段 1 ④-1: 挙動の組・エイム・機体の灯の cvar とアクセサは XGearCCCfg.cpp へ移した（GameMode の同じ名前の関数は転送）
static int32 GXGearCCRole = -1;
// 🔴 段 6: 導線の台本（実キーの口）: 1 = ロール選択で 2 秒後に 4（ジャマー）・リザルトで 3 秒後に 3（タイトル）を押す
// 🔴 RI1 段 5b（実装の監査 1 巡目 後で 3）: ロールの試しの口 3 つ（CCRoleYieldAny・CCRoleHumanHold・CCRoleSwapTest）は開発の版だけ。出荷の版 = 口を登録しない・値 0 で固定（A-7 で閉じた道を、試しの口から開けない）
#if UE_BUILD_SHIPPING
static const int32 GXGearCCRoleYieldAny = 0;
#else
static int32 GXGearCCRoleYieldAny = 0;
static FAutoConsoleVariableRef CVarXGearCCRoleYieldAny(TEXT("xgear.CCRoleYieldAny"), GXGearCCRoleYieldAny,
	TEXT("CC 監査 段 6 b B-1 の陰性対照: 1 = 前の作り（生きて戦っている bot も試合の途中で譲る）。既定 0"));
#endif
#if !UE_BUILD_SHIPPING
static float GXGearCCLongFrameMs = 0.f;
static FAutoConsoleVariableRef CVarXGearCCLongFrameMs(TEXT("xgear.CCLongFrameMs"), GXGearCCLongFrameMs,
	TEXT("CC 実装の監査 3 巡目（RI1 段 2・判断できない (4)）: N > 0 = サーバー（GameMode の在る世界）の N ms 以上のフレームを [CC-LONGFRAME] に出す（GameMode の毎フレームの頭どうしの壁の時計の間 = 規則の始めの先読みを含む）。測るだけ。既定 0"));
static double GXGearCCLongFramePrev = 0.0;
static const UWorld* GXGearCCLongFrameWorld = nullptr;
#endif
#if UE_BUILD_SHIPPING
static const int32 GXGearCCRoleHumanHold = 0;
static const int32 GXGearCCRoleSwapTest = 0;
#else
static int32 GXGearCCRoleHumanHold = 0;
static FAutoConsoleVariableRef CVarXGearCCRoleHumanHold(TEXT("xgear.CCRoleHumanHold"), GXGearCCRoleHumanHold,
	TEXT("CC 段 6 ② の陰性対照: ロール番号 + 1（1〜5）= そのロールの味方の bot を「人」と見なす → そのロールの依頼は退けられる。既定 0"));
static int32 GXGearCCRoleSwapTest = 0;
static FAutoConsoleVariableRef CVarXGearCCRoleSwapTest(TEXT("xgear.CCRoleSwapTest"), GXGearCCRoleSwapTest,
	TEXT("CC docs/78 §5l-1 の台本: 1 = 自機（アサルト）が E → 倒れる → ジャマー → アサルト → 戻った後の E の残りと奥の手を [CC-ROLE] に（xgear.CCHitTest 5・xgear.CCHitTestDmg 5000 と一緒に）"));
#endif
static int32 GXGearCCHitMoveTest = 0;
static FAutoConsoleVariableRef CVarXGearCCHitMoveTest(TEXT("xgear.CCHitMoveTest"), GXGearCCHitMoveTest,
	TEXT("CC 監査 段 6 c C-1 の台本: 1 = 自機が当たったら 1.2 秒 W を押す（弧が動いてもずれないかを [CC-HUD] で見る）"));
static int32 GXGearCCJoinNoFree = 0;
static FAutoConsoleVariableRef CVarXGearCCJoinNoFree(TEXT("xgear.CCJoinNoFree"), GXGearCCJoinNoFree,
	TEXT("CC 監査 段 6 c C-2 の陰性対照: 1 = 入ってきた人の空いているロールを探さない（前の作り = 重なる）"));
// 🔴 RI1 段 5b C（計器・開発の版だけ）: ① 2 人目から後に入ってきた人を相手のチームへ置く = 敵どうしの人 2 人の形（持ち主だけの欄とノイズのビットが相手の人に届かない事を測る）。試合の決まりではない
#if !UE_BUILD_SHIPPING
static int32 GXGearCCRigJoinFoe = 0;
static FAutoConsoleVariableRef CVarXGearCCRigJoinFoe(TEXT("xgear.CCRigJoinFoe"), GXGearCCRigJoinFoe, TEXT("CC test rig (RI1 5b C): 1 = the 2nd and later joining humans are placed on the other team (measure owner-only fields between enemy humans). Not in shipping builds."), ECVF_Cheat);
#endif
// 🔴 RI1 段 5b C（計器）: 撮る口の「s_1_start」の枚を撮る試合の秒（既定 1.0 = 前のまま）
static float GXGearCCShotStartSec = 1.0f;
static FAutoConsoleVariableRef CVarXGearCCShotStartSec(TEXT("xgear.CCShotStartSec"), GXGearCCShotStartSec, TEXT("CC capture rig (RI1 5b C): match second of the s_1_start capture (default 1.0). Negative = seconds before the deploy, capture port 17 only (s_0_pre, RI1 5c A)."), ECVF_Cheat);
static float GXGearCCShotEvery = 0.f;
static FAutoConsoleVariableRef CVarXGearCCShotEvery(TEXT("xgear.CCShotEvery"), GXGearCCShotEvery,
	TEXT("CC の試し（批評役に渡す枚）: N > 0 = 試合の時間で N 秒ごとに HUD 込みの枚（m_<秒>.png）。既定 0"));
static int32 GXGearCCShotPair = 0;
// 🔴 HUD4e（計器）: 撮る口 17 の項目 = 名前@cvar=値+cvar=値/名前@…（起動の命令で割れないよう , と ; を使わない）= 時間を止めた同じ瞬間に項目ごとに置いて撮る
static FString GXGearCCShotList;
// 🔴 PKG1（撮るリグ）: 撮る口 17 の「時間を止めた瞬間」に、機体の浮きの上下の揺れ（見た目だけ・1.5 Hz）の時計をこの値へそろえる。−1 = そろえない（前と同じ）。
//    揺れの時計は機体の最初のフレームから進む・止める瞬間は試合の時計で決まる = 起動の速さ（最初のフレームの長さ）で位相がずれ、機体が違う高さに写った（REPORT_pkg1.md §10）
static float GXGearCCShotBobT = -1.f;
static FAutoConsoleVariableRef CVarXGearCCShotBobT(TEXT("xgear.CCShotBobT"), GXGearCCShotBobT, TEXT("CC PKG1（撮る口 17）: 時間を止めた瞬間に、機体の浮きの上下の揺れの時計をこの秒へそろえる（見た目だけ・既定 −1 = そろえない）"), ECVF_Cheat);
// 🔴 HUD4k（Ric 2026-12-19・docs/78 §5z-57 の「遠くの縁の暗い帯」）: 輪郭をなめらかにする処理（TSR）は、フレームごとに画素の中の位置を少しずつずらして重ねる（一巡 = 今の設定で 17 コマ）。
//    時間を止めた同じ瞬間でも、撮ったコマが一巡のどの番号かで、遠くの縁の細い線の出方が違う（17 項目ごとに同じ枚が出る・r.AntiAliasingMethod 1 で周期ごと消える = REPORT_hud4k.md §3）。
//    撮る時だけ、決めた番号のコマが来るまで待ってから撮る（世界は止まっている = 待っても見えは進まない）。製品の見えは変えない。
// 🔴 DIST1（Ric 2026-12-19・docs/78 §5z-60・台帳 C-408）[配る版で閉じた口]: xgear.CCShotJitter・xgear.CCShotJitterDF（撮る口 17 のそろえ = 測る用）は
//    配る版（旗 XGEAR_WITH_PROBE = 0）では口ごと外す = −1（そろえない）に固定。開発の版・測る版は今のまま。
#if XGEAR_WITH_PROBE
static int32 GXGearCCShotJitter = -1;
static FAutoConsoleVariableRef CVarXGearCCShotJitter(TEXT("xgear.CCShotJitter"), GXGearCCShotJitter, TEXT("CC HUD4k（撮る口 17）: 撮るコマの TSR のずらしの番号をそろえる（撮る時だけ・手元の見えだけ）。−1 = そろえない（既定・前の作り）/ 0 = そろえずに番号だけ記録する / 1〜10 = その番号のコマが来るまで待ってから撮る（最大 150 コマ・10 を越える値は一巡の長さに依って来ない事が在る = そろわなければ 🔴 の行）"), ECVF_Cheat);
// 🔴 HUD4k: 距離場の陰（DFAO）も 4 コマで一巡するずらしを持つ（エンジンの DistanceFieldTemporalSampleIndex）= TSR の 17 通りと組んで 68 コマで一巡。両方そろえて初めて、止めた同じ瞬間の枚が 1 通りになる
static int32 GXGearCCShotJitterDF = -1;
static FAutoConsoleVariableRef CVarXGearCCShotJitterDF(TEXT("xgear.CCShotJitterDF"), GXGearCCShotJitterDF, TEXT("CC HUD4k（撮る口 17）: 撮るコマの距離場の陰（DFAO）のずらしの番号をそろえる（撮る時だけ・手元の見えだけ）。−1 = そろえない（既定）/ 0〜3 = その番号のコマが来るまで待ってから撮る（xgear.CCShotJitter と両方を満たすコマ・最大 150 コマ）"), ECVF_Cheat);
#else
static const int32 GXGearCCShotJitter = -1;     // [配る版で閉じた口] xgear.CCShotJitter
static const int32 GXGearCCShotJitterDF = -1;   // [配る版で閉じた口] xgear.CCShotJitterDF
#endif
static int32 GShotJitWait = 0;
static int32 GShotJitBad = 0;   // 監査 hud4k 軽 1: この口 17 の回で、そろわなかった項目の数
// 直前に描いたコマのずらしの番号（描く側の仕事を流し切ってから読む）。次に描くコマ = これ + 1（一巡の終わりで 0 に戻る）。読めなければ −1
static int32 XGearCCShotJitterLast(UWorld* W, int32& OutDfLast)
{
	OutDfLast = -1;
	FlushRenderingCommands();
	APlayerController* Pc = W ? W->GetFirstPlayerController() : nullptr;
	ULocalPlayer* Lp = Pc ? Pc->GetLocalPlayer() : nullptr;
	if (!Lp || !Lp->ViewportClient || !Lp->ViewportClient->Viewport || !W->Scene) { return -1; }
	FSceneViewFamilyContext Fam(FSceneViewFamily::ConstructionValues(Lp->ViewportClient->Viewport, W->Scene, Lp->ViewportClient->EngineShowFlags).SetRealtimeUpdate(true));
	FVector Vl = FVector::ZeroVector; FRotator Vr = FRotator::ZeroRotator;
	const FSceneView* V = Lp->CalcSceneView(&Fam, Vl, Vr, Lp->ViewportClient->Viewport);
	if (!V || !V->State) { return -1; }
	OutDfLast = int32(V->State->GetDistanceFieldTemporalSampleIndex());
	return int32(V->State->GetCurrentTemporalAASampleIndex());
}
static FAutoConsoleVariableRef CVarXGearCCShotList(TEXT("xgear.CCShotList"), GXGearCCShotList, TEXT("CC HUD4e（計器）: 撮る口 17（xgear.CCShotPair 17）の項目 = 名前@cvar=値+cvar=値/名前@…（, と ; を使わない）。時間を止めた同じ瞬間に、項目ごとに cvar を置いて撮って戻す"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCShotPair(TEXT("xgear.CCShotPair"), GXGearCCShotPair,
	TEXT("CC の試し（批評役に渡す枚）: 1 = 同じ瞬間を見え 0 / 1 / 2 / 3 と HUD なしで撮る（a_ b_ p_ d_ n_ c_）/ 2 = 見え 2 と 3 だけ（d_ n_ = β P2 の動画用）/ 3 = 見え 3 と見え 4 の書体の組 1〜3・ぼかし無し（n_ g1_ g2_ g3_ gx_ = §5u）/ 4 = 批評の枚（n_ 見え 3・g_ 見え 4・f_ 見え 4 + 前の書体 = 崩した版・c_ HUD なし）/ 5 = 動画の枚（n_ g_ だけ）/ 6 = 書体の組の比べ（§5w-1）/ 7 = はみ出しと要らない光の監査（au_*）/ 8 = 前と後の並べ（v_pre = 濃さ 0.40 + 書体の組 1・v_post = 今の既定・v_c = HUD なし・v_d* = 同じ 3 枚を暗い所で）/ 9 = 7 の後に 8 / 13 = 仮のブーストの計器（gg_*）/ 14 = 機体の写し（もや）の 有り・無し（hz_*）。既定 0"), ECVF_Cheat);   // 監査 β P2: 出荷の版で閉じる
// 🔴 β P2（§5v）: 撮る口 4 / 5 の前と後の見え（既定 = 4 → 5）・帯の動きのコマ
static int32 GXGearCCShotLookA = 5;   // 🔴 見え 6（Ric 2026-11-25）: 前 = 見え 5・後 = 見え 6（前の既定 4 / 5）
static FAutoConsoleVariableRef CVarXGearCCShotLookA(TEXT("xgear.CCShotLookA"), GXGearCCShotLookA, TEXT("CC の試し: 撮る口 4 / 5 の「前」の見え（既定 5）"), ECVF_Cheat);
static int32 GXGearCCShotLookB = 6;
static FAutoConsoleVariableRef CVarXGearCCShotLookB(TEXT("xgear.CCShotLookB"), GXGearCCShotLookB, TEXT("CC の試し: 撮る口 4 / 5 の「後」の見え（既定 6）"), ECVF_Cheat);
// 🔴 Ric 2026-11-25 の 4・7（リザルトの題の板・タイトル・ロール選択の前と後と監査）: 撮る口 7〜9 を導線の画面でも 1 回ずつ（ビット 1 リザルト・2 タイトル・4 試合の用意・8 設定・16 ロール選択・既定 0）
static int32 GXGearCCShotMenus = 0;
static FAutoConsoleVariableRef CVarXGearCCShotMenus(TEXT("xgear.CCShotMenus"), GXGearCCShotMenus,
	TEXT("CC の試し: 撮る口 7〜9 を導線の画面でも 1 回ずつ撮る（ビット 1 リザルト・2 タイトル・4 試合の用意・8 設定・16 ロール選択・既定 0 = 撮らない）"), ECVF_Cheat);
// 暗い所の再現（Ric 2026-11-25 の 1）: 撮る口 8 / 9 の「暗い」枚の露出（xgear.CCKitEV の値 = 盤面の後処理の露出の偏り・既定 -3 = 建てた値 -0.75 から 2.25 段暗い）
static float GXGearCCShotDarkEV = -3.0f;
static FAutoConsoleVariableRef CVarXGearCCShotDarkEV(TEXT("xgear.CCShotDarkEV"), GXGearCCShotDarkEV,
	TEXT("CC の試し: 撮る口 8 / 9 の「暗い所」の枚の露出の偏り（xgear.CCKitEV に置く値・既定 -3）"), ECVF_Cheat);
static int32 GXGearCCShotFreeze = 1;
static FAutoConsoleVariableRef CVarXGearCCShotFreeze(TEXT("xgear.CCShotFreeze"), GXGearCCShotFreeze, TEXT("CC の試し: 撮る口 4 / 5 の間は時間を止める（1 = 既定 = 同じ瞬間 / 0 = 止めない = 前の撮り方）"), ECVF_Cheat);
static int32 GXGearCCShotBanner = 0;
static FAutoConsoleVariableRef CVarXGearCCShotBanner(TEXT("xgear.CCShotBanner"), GXGearCCShotBanner, TEXT("CC の試し: 1 = 区切りの帯（開始・終盤・延長）の 3 秒をコマで撮る（bn_<相>_<k>）"), ECVF_Cheat);
static int32 GXGearCCShotEvent = 0;
static FAutoConsoleVariableRef CVarXGearCCShotEvent(TEXT("xgear.CCShotEvent"), GXGearCCShotEvent,
	TEXT("CC の試し（批評役に渡す枚）: 1 = 出来事の枚も撮る（撃たれた・倒された・倒した・状態が掛かった。種類ごとに 2〜3 枚まで）。既定 0"));
	// 🔴 HUD4c 4（計器）: 世界の印が定位置の HUD と重なり始めた瞬間を、時間を止めて 板の下 / 板の上 で撮る（口 15）
	static int32 GXGearCCShotLayer = 0;
	static FAutoConsoleVariableRef CVarXGearCCShotLayer(TEXT("xgear.CCShotLayer"), GXGearCCShotLayer,
		TEXT("CC HUD4c 4（計器）: N > 0 = 世界の印が定位置の HUD と重なり始めた瞬間（xgear.CCHudLayerLog 1 が数える）を N 回まで、時間を止めて 板の下 / 板の上 で撮る（ly_under_ / ly_over_ …・1 人の時だけ・既定 0）"), ECVF_Cheat);
	static TWeakObjectPtr<UWorld> GShotLayerWorld;
	static int32 GShotLayerSeen = 0, GShotLayerN = 0;
	static float GShotLayerT = -99.f;
	static TWeakObjectPtr<UWorld> GShot16World;   // 🔴 HUD4d: 口 16 は 1 本のランで 1 回だけ
static float GXGearCCHudShot = 0.f;
static FAutoConsoleVariableRef CVarXGearCCHudShot(TEXT("xgear.CCHudShot"), GXGearCCHudShot,
	TEXT("CC 段 6 ③ の確かめ: 試合の頭から <秒> に HUD 込みの枚を 1 枚（Saved/Screenshots/XGearAuto/hud_<秒>.png）。既定 0 = 撮らない"));
static int32 GXGearCCFlowRig = 0;
static FAutoConsoleVariableRef CVarXGearCCFlowRig(TEXT("xgear.CCFlowRig"), GXGearCCFlowRig,
	TEXT("CC 段 6: 導線の台本（1 = ロール選択で 2 秒後に 4・リザルトで 3 秒後に 3 を実キーの口で押す）。既定 0"));
// ════ docs/93 P1（VFX）の撮るリグ: 框のリグの状態の命令の中から、製品の道（倒れる・撃つ）を起こす ════
static float GXGearCCVfxRigDistM = 18.f;
static FAutoConsoleVariableRef CVarXGearCCVfxRigDistM(TEXT("xgear.CCVfxRigDistM"), GXGearCCVfxRigDistM, TEXT("CC docs/93 P1 の撮るリグ: 敵と味方の機体を置く距離 m（既定 18・近くで見る = 8）"), ECVF_Cheat);
static float GXGearCCFrameABSettleOnce = -1.f;
static FAutoConsoleVariableRef CVarXGearCCFrameABSettleOnce(TEXT("xgear.CCFrameABSettleOnce"), GXGearCCFrameABSettleOnce,
	TEXT("CC 框の A/B: その状態だけの、切り替えてから撮るまでの待ち（秒）。状態の命令の中に書く（次の状態へ移ると −1 = xgear.CCFrameABSettle へ戻る）"));
// P1 VFX（docs/78 §5z-8）: 框の A/B の連写 = その状態で、最初の 1 枚の後に続けて撮る（同じ 1 回の出来事のコマ送り）。固定の刻みのラン（-UseFixedTimeStep）で使う
static int32 GXGearCCFrameBurst = 1;
static FAutoConsoleVariableRef CVarXGearCCFrameBurst(TEXT("xgear.CCFrameBurst"), GXGearCCFrameBurst,
	TEXT("CC 框の A/B: その状態で撮る枚数（既定 1・状態の命令の中に書く・次の状態へ移ると 1 へ戻る）。2 枚目から名前に _kNN が付く"));
static int32 GXGearCCFrameBurstGap = 0;
static FAutoConsoleVariableRef CVarXGearCCFrameBurstGap(TEXT("xgear.CCFrameBurstGap"), GXGearCCFrameBurstGap,
	TEXT("CC 框の A/B の連写: 1 枚ごとに余分に待つフレームの数（既定 0 = 撮れたらすぐ次）"));
static int32 GXgBurstIdx = 0, GXgBurstWait = 0;
static FAutoConsoleCommandWithWorldAndArgs CmdXGearCCVfxDo(TEXT("xgear.CCVfxDo"),
	TEXT("CC docs/93 P1 の撮るリグ: place（敵と味方の機体を自機の前に置く・起こす）/ killfoe / killally（製品の道で倒す）/ volley / volleyfoe（製品の道で主射撃 5 種を 1 発ずつ）"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		if (AXGearCCGameMode* GM = AXGearCCGameMode::Get(W)) { GM->VfxDo(Args.Num() > 0 ? Args[0] : FString()); }
	}), ECVF_Cheat);
static int32 GXGearCCFlowRigBot = 0;
static FAutoConsoleVariableRef CVarXGearCCFlowRigBot(TEXT("xgear.CCFlowRigBot"), GXGearCCFlowRigBot,
	TEXT("CC docs/93 P0-3: 導線の台本（xgear.CCFlowRig と一緒に）= 1: bot の強さの画面（CC の入口 = 試合の用意 / 前の入口 = ロール選択）で X を 1 回（相手 → 強い）・Z を 2 回（味方 → 強い → 弱い）を実キーの口で押す。既定 0"));
static int32 GXGearCCFlowRigSet = 0;
static FAutoConsoleVariableRef CVarXGearCCFlowRigSet(TEXT("xgear.CCFlowRigSet"), GXGearCCFlowRigSet,
	TEXT("CC 2026-11-24: 導線の台本（xgear.CCFlowRig と一緒に）= 1: タイトルで先に 2（設定）→ 照準の感度の + を実クリック → Esc（保存）→ タイトルでプレイ。既定 0"));
static int32 GXGearCCFlowRigPrac = 0;
static FAutoConsoleVariableRef CVarXGearCCFlowRigPrac(TEXT("xgear.CCFlowRigPrac"), GXGearCCFlowRigPrac,
	TEXT("CC 2026-11-24: 導線の台本（xgear.CCFlowRig と一緒に）= 1: 最初のタイトルで 4（確認部屋）→ 部屋に着いて 3 秒で枚・4 秒で Esc を実キーの口で押す → CC のタイトルへ戻ってから続ける。既定 0"));
// 🔴 台本の寄り道の段（読み直しをまたぐ = 静的）: 0 = まだ / 1 = 4 を押した（部屋へ）/ 2 = 部屋で Esc を押した / 3 = 戻ったタイトルで続けた
static int32 GXGearCCFlowRigPracStep = 0;
// 🔴 台本は 1 巡だけ（リザルトの 3 でマップを読み直すと GameMode が作り直される = 戻ってきたタイトルでは押さない）
static bool GXGearCCFlowRigLooped = false;
// 🔴 tune4 段 2（docs/78 §5z-24）: 導線の台本を N 巡（既定 1 = 前のまま）。2 = リザルト → タイトルへ戻った後、もう 1 回 プレイ → 試合 = 世界を読み直した後の 2 試合目まで通す
static int32 GXGearCCFlowRigLoops = 1, GXGearCCFlowRigLoopN = 0;
static FAutoConsoleVariableRef CVarXGearCCFlowRigLoops(TEXT("xgear.CCFlowRigLoops"), GXGearCCFlowRigLoops, TEXT("CC 導線の台本（xgear.CCFlowRig と一緒に）: 巡る回数（既定 1）。2 = タイトルへ戻った後にもう 1 試合（世界を読み直した後の試合 = 静的な印の作りが落ちる道）"));
static void CCSetCvarInt(const TCHAR* Name, int32 V)
{
	if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(Name)) { Cv->Set(V, ECVF_SetByConsole); }
}
static FAutoConsoleVariableRef CVarXGearCCRole(TEXT("xgear.CCRole"), GXGearCCRole,
	TEXT("CC: 自機の役割（-1 = 既定 0 / 0 = ASSAULT / 1 = DEFENDER / 2 = SUPPORT / 3 = OPERATOR）"));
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
static float GXGearCCTimeK = 1.f;
static FAutoConsoleVariableRef CVarXGearCCTimeK(TEXT("xgear.CCTimeK"), GXGearCCTimeK,
	TEXT("CC 時間の倍率（完成フェーズ 段 1 = 描かないサーバーの早回し）: 世界の時間をこの倍で進める（運動の刻みは固定のまま・1 フレームに入る刻みが増える）。既定 1。無人の試合の統計用 = 人が遊ぶ試合では使わない"));
static int32 GXGearCCRig = 0;
static FAutoConsoleVariableRef CVarXGearCCRig(TEXT("xgear.CCRig"), GXGearCCRig,
	TEXT("CC 計測リグ: 0 = 無し / 1 = 自転 / 2 = 停止時の舵 / 3 = 旋回半径 / 4 = 最高速 / 5 = 経路の到達時間 / 6 = 盤面の格子 / 7 = 実キーの経路 / 8 = 批評役に渡す框（C-2R）/ 9 = 全部（8 は含めない）/ 10 = 坂の周回（C-2N-B・全機）/ 11 = 新盤面の全段（1 → 5 → 10）"));
static int32 GXGearCCSlopeFrom = 0;
static FAutoConsoleVariableRef CVarXGearCCSlopeFrom(TEXT("xgear.CCSlopeFrom"), GXGearCCSlopeFrom,
	TEXT("CC 坂の周回（段 10）: 載せ始める周回の番号（周回の道が機体の数より多い盤面で、残りの周回を別のランで走る・既定 0）"));
static float GXGearCCSlopeSec = 180.f;
static FAutoConsoleVariableRef CVarXGearCCSlopeSec(TEXT("xgear.CCSlopeSec"), GXGearCCSlopeSec,
	TEXT("CC 坂の周回（xgear.CCRig 10）の長さ s（既定 180 = Ric の「bot 10 機 3 分」= 2026-11-07・人数は 4 対 4 = 8 機へ訂正 = docs/78 §5d-2）"));

static FString GXGearCCFrameABCmdA;
static FAutoConsoleVariableRef CVarXGearCCFrameABCmdA(TEXT("xgear.CCFrameABCmdA"), GXGearCCFrameABCmdA,
	TEXT("CC 框の A/B: A の状態へ切り替えるコマンド（| 区切り）。空でなければ A/B を撮る（xgear.CCFrameAB と併用可）"));
static FString GXGearCCFrameABCmdB;
static FAutoConsoleVariableRef CVarXGearCCFrameABCmdB(TEXT("xgear.CCFrameABCmdB"), GXGearCCFrameABCmdB,
	TEXT("CC 框の A/B: B の状態へ切り替えるコマンド（| 区切り）"));
static int32 GXGearCCFrameABRepeat = 1;
static FAutoConsoleVariableRef CVarXGearCCFrameABRepeat(TEXT("xgear.CCFrameABRepeat"), GXGearCCFrameABRepeat,
	TEXT("CC 框の A/B: B の状態の並びを N 回くり返す（動きを続けて N 枚 撮る・p253r）"));
static void XGearAbRepeat(TArray<FString>& States)
{
	if (GXGearCCFrameABRepeat > 1 && States.Num() > 0) { const TArray<FString> One = States; for (int32 r = 1; r < FMath::Min(GXGearCCFrameABRepeat, 2000); ++r) { States.Append(One); } }
}
static float GXGearCCFrameABSettle = 0.6f;
static FAutoConsoleVariableRef CVarXGearCCFrameABSettle(TEXT("xgear.CCFrameABSettle"), GXGearCCFrameABSettle,
	TEXT("CC 框の A/B: 状態を切り替えてから撮るまでの待ち（秒・既定 0.6 = TAA の履歴）。L-A: 太陽を動かす状態は Lumen の間接光が落ち着くまで長く（2.5 など）"));
static int32 GXGearCCFrameAB = -999;
static FAutoConsoleVariableRef CVarXGearCCFrameAB(TEXT("xgear.CCFrameAB"), GXGearCCFrameAB,
	TEXT("CC 框（段 8）の同じランの中の A/B: -999 = しない（既定）/ それ以外 = 框ごとに xgear.CCScenery をこの値 → -1（全部）→ この値 で 3 枚撮る（_A・_B・_A2）"));

static float GXGearCCSightEyeM = 1.5f;
static FAutoConsoleVariableRef CVarXGearCCSightEyeM(TEXT("xgear.CCSightEyeM"), GXGearCCSightEyeM,
	TEXT("C-2N-G: 射線の検算の目の高さ m（既定 1.5 = C-2N-D）。0.6 = 機体の中心の高さ（船体 0.84 × 1/2 + 浮き 0.15）= 腰壁（床 +1.2m）に遮られる射線を数える口"));
static int32 GXGearCCSightDump = 0;
static FAutoConsoleVariableRef CVarXGearCCSightDump(TEXT("xgear.CCSightDump"), GXGearCCSightDump,
	TEXT("C-2N-G: 射線の検算の結果を Saved/XGearAuto/ccsight_<mask>_<目 cm>_<CCSight>.txt へ書く（目の一覧 + 遮られた対の一覧）= 同じランの前後の差（変わった射線の数・場所）を外の道具で出す"));
static int32 GXGearCCSight = 0;
static FAutoConsoleVariableRef CVarXGearCCSight(TEXT("xgear.CCSight"), GXGearCCSight,
	TEXT("C-2N-D: 射線の検算 = 配置ファイルの要所（場所・出撃点・経路の点〔両陣営〕）の目の高さ（床 + 1.5m）どうしを Visibility の線で結ぶ（150m 以内）。"
	     "値が変わるたびに 1 回・通る / 遮られる線と遮った物の類・結果の並びの署名を印字（同じランで資産 ↔ 仮の形を比べる = 署名が同じ = 射線は同じ）"));
// 🔴 β 橋と撮影（Ric 2026-11-27「可動橋で、仮の形のまま残っている物を全部並べる」）: 部品の洗い出しの口。走っている UE で、今の状態の部品（網の部品 1 つ = 1 行）を書き出す。
//    見えているか・当たりが在るか・網・三角形・インスタンスの数・位置と大きさ（盤面の m）・材（MID は親の材も）・アクタのタグ。読む道具 = tools/look/beta/board/p_census.py
static int32 GXGearCCPartCensus = 0;
static FAutoConsoleVariableRef CVarXGearCCPartCensus(TEXT("xgear.CCPartCensus"), GXGearCCPartCensus,
	TEXT("CC 部品の洗い出し（確かめ用）: 値が変わるたびに 1 回、世界の網の部品を Saved/XGearAuto/ccparts_<値>.txt へ書く（見え・当たり・網・三角形・位置・材・タグ）。0 = しない"), ECVF_Cheat);
static void XGearCCPartCensusDump(UWorld* W, int32 Id)
{
	TArray<FString> L;
	int32 NVis = 0, NAll = 0;
	L.Add(FString::Printf(TEXT("# ccparts id=%d cols=P|vis|col|actor|compclass|mesh|tris|inst|ox,oy,oz|ex,ey,ez|mats|tags"), Id));
	for (TActorIterator<AActor> It(W); It; ++It)
	{
		AActor* A = *It;
		TInlineComponentArray<UPrimitiveComponent*> Cs(A);
		if (Cs.Num() == 0) { continue; }
		FString Tags;
		for (const FName& T : A->Tags) { Tags += T.ToString() + TEXT(" "); }
		for (UPrimitiveComponent* C : Cs)
		{
			if (!C || !C->IsRegistered()) { continue; }
			const UStaticMeshComponent* SM = Cast<UStaticMeshComponent>(C);
			const UInstancedStaticMeshComponent* ISM = Cast<UInstancedStaticMeshComponent>(C);
			const int32 NM = C->GetNumMaterials();
			if (!SM && NM == 0) { continue; }   // 箱の当たり・音などの網でない部品
			const bool bVis = !A->IsHidden() && C->IsVisible() && !C->bHiddenInGame;
			const bool bCol = A->GetActorEnableCollision() && C->GetCollisionEnabled() != ECollisionEnabled::NoCollision;
			const UStaticMesh* Mesh = SM ? SM->GetStaticMesh() : nullptr;
			int32 Tris = 0;
			if (Mesh && Mesh->GetRenderData() && Mesh->GetRenderData()->LODResources.Num() > 0) { Tris = Mesh->GetRenderData()->LODResources[0].GetNumTriangles(); }
			FString Mats;
			for (int32 i = 0; i < NM; ++i)
			{
				UMaterialInterface* M = C->GetMaterial(i);
				const UMaterial* B = M ? M->GetBaseMaterial() : nullptr;
				Mats += (i ? TEXT(";") : TEXT("")) + (M ? M->GetName() : FString(TEXT("-")));
				if (M && B && B != M) { Mats += TEXT("<") + B->GetName(); }
			}
			const FVector O = C->Bounds.Origin, E = C->Bounds.BoxExtent;
			L.Add(FString::Printf(TEXT("P|%d|%d|%s|%s|%s|%d|%d|%.2f,%.2f,%.2f|%.2f,%.2f,%.2f|%s|%s"), bVis ? 1 : 0, bCol ? 1 : 0, *A->GetName(), *C->GetClass()->GetName(),
			                      Mesh ? *Mesh->GetName() : TEXT("-"), Tris, ISM ? ISM->GetInstanceCount() : 1,
			                      O.X / 100.0, -O.Y / 100.0, O.Z / 100.0, E.X / 100.0, E.Y / 100.0, E.Z / 100.0, *Mats, *Tags.TrimEnd()));
			++NAll;
			NVis += bVis ? 1 : 0;
		}
	}
	const FString File = FPaths::ProjectSavedDir() / FString::Printf(TEXT("XGearAuto/ccparts_%d.txt"), Id);
	const bool bOk = FFileHelper::SaveStringArrayToFile(L, *File, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogTemp, Warning, TEXT("[CC-PARTS] xgear.CCPartCensus %d: 網の部品 %d（見えている %d）→ %s = %s"), Id, NAll, NVis, *File, bOk ? TEXT("✅") : TEXT("🔴 書けない"));
}
static float GXGearCCSlopeLook = 6.f;
static FAutoConsoleVariableRef CVarXGearCCSlopeLook(TEXT("xgear.CCSlopeLook"), GXGearCCSlopeLook,
	TEXT("CC 坂の周回（段 10）: 追従の先読み m（既定 6。9 = 盤面 A の経路のリグと同じ = 角を切ってサブ拠点の遮蔽の角を擦った）"));
static int32 GXGearCCShadeDump = 0;
static FAutoConsoleVariableRef CVarXGearCCShadeDump(TEXT("xgear.CCShadeDump"), GXGearCCShadeDump,
	TEXT("C-2P: 光の公平の計器（xgear.CCShade）が中州の点を 1 点ずつ書く（0 = 書かない / 1 = 書く）= 読みごとに動く点を名指す"), ECVF_Default);
static int32 GXGearCCShade = 0;
static FAutoConsoleVariableRef CVarXGearCCShade(TEXT("xgear.CCShade"), GXGearCCShade,
	TEXT("CC 新盤面（C-2P・光の公平の計器）: 値が変わるたびに 1 回、走れる面の 2m の格子の点から太陽の向きへ線を引き、所ごと・陣営の側ごとの影の割合を印字（当たりのある物の影だけ）"));
static float GXGearCCRouteLook = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRouteLook(TEXT("xgear.CCRouteLook"), GXGearCCRouteLook,
	TEXT("CC 経路の到達（段 5）: 追従の先読み m（-1 = 盤面 A 9m / 新盤面 = xgear.CCSlopeLook と同じ 6m。新盤面の側面の経路は 9m だと広場の遮蔽の角を擦って 90 秒の未達になった）"));
static FString GXGearCCFrameExtra;
static FAutoConsoleVariableRef CVarXGearCCFrameExtra(TEXT("xgear.CCFrameExtra"), GXGearCCFrameExtra,
	TEXT("C-2N-D: 框を足す（確認・書き出し用・🔴 配置ファイルは変えない = バイト一致のまま）= \"名前/種別/x/y/z/向き°/俯角°/水平画角°\" を ~ でつなぐ（, は起動の引数の区切り）。"
	     "框のリグ（段 8）の始めに 1 回だけ足す。種別 aerial = 置いたカメラ"));
// p232: 框の状態ごとの重さ（待っている間の平均）
static double GXGearCCFmAcc = 0.0, GXGearCCFmGame = 0.0, GXGearCCFmRender = 0.0, GXGearCCFmGpu = 0.0;
static int32 GXGearCCFmN = 0;
static float GXGearCCFmMax = 0.f;
static int32 GXGearCCFrameUi = 0;
static FAutoConsoleVariableRef CVarXGearCCFrameUi(TEXT("xgear.CCFrameUi"), GXGearCCFrameUi,
	TEXT("CC 框の撮影: 1 = UI（UMG の HUD・名札の字）込みで撮る / 0 = 世界だけ（既定 = 前のまま）"));
static int32 GXGearCCMeetRig = 0;
static FAutoConsoleVariableRef CVarXGearCCMeetRig(TEXT("xgear.CCMeetRig"), GXGearCCMeetRig,
	TEXT("CC HUD4 段 D: 1 = 作戦会議を実キーの経路で 1 巡（札 3・ステッカーを置く・線・Z・右クリック・C・線とステッカーを残す・Space）。会議の画面が出てから・導線の台本はこの間 会議の中で何もしない"), ECVF_Cheat);

static FString GXGearCCFrameOnly;
static FAutoConsoleVariableRef CVarXGearCCFrameOnly(TEXT("xgear.CCFrameOnly"), GXGearCCFrameOnly,
	TEXT("CC 框（段 8）: 撮る框の名前（, : / 空白 区切り・空 = 全部）"));

bool AXGearCCGameMode::IdleFwdOn() { return XGearCCCfg::IdleFwdOn(); }

AXGearCCGameMode* AXGearCCGameMode::Get(const UWorld* W)
{
	return W ? Cast<AXGearCCGameMode>(W->GetAuthGameMode()) : nullptr;
}

UXGearCCBoard& AXGearCCGameMode::Brd() const
{
	// 🔴 完成フェーズ 段 1 ④-1: 盤面の表は UXGearCCBoard（世界の部品）= GameMode は読むだけ（写しを持たない）
	if (!BoardPtr) { BoardPtr = UXGearCCBoard::Get(GetWorld()); }
	check(BoardPtr);
	return *BoardPtr;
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
int32 AXGearCCGameMode::BlueCandIdx() const { return XGearCCCfg::BlueCandIdx(); }

// ════ 🔴 docs/100 §7.1（Ric 2026-12-10 22:15）: どちらのチームが青かを決める（サーバーだけ・見えだけ・試合の中身は変えない）════
static int32 GXGearCCTeamColor = 0;
static FAutoConsoleVariableRef CVarXGearCCTeamColor(TEXT("xgear.CCTeamColor"), GXGearCCTeamColor,
	TEXT("CC docs/100 §7.1: チームの色の決め方。0 = ランダム（既定・試合の始めに 1 回・半々）/ 1 = 自チーム青に固定 / 2 = 自チーム赤に固定（自チーム = サーバーの自機のチーム）。道具のラン（-XGearNoSavedSettings か -XGearSettingsFile=）は 0 でも自チーム青（前と同じ色・-XGearColorRoll で引く）。3 = 今すぐランダムを引き直す（口を 3 にした時）"));
static TWeakObjectPtr<UWorld> GXGearCCColorWorld;
static int32 GXGearCCColorMatches = 0, GXGearCCColorLastMode = -99;
// 🔴 試合の種から引かない・FMath の乱数も使わない = 実時間の時計の下のビット（同じ種の試合と盤面の数を変えない）。引く式はここ 1 つ（製品の枝と口 3 が同じ行を通る）
static int32 XGearCCColorBit() { const uint64 Cy = FPlatformTime::Cycles64(); return int32(((Cy >> 5) ^ (Cy >> 13) ^ (Cy >> 23) ^ (Cy >> 37)) & 1ull); }
// 道具が起こしたラン（-XGearNoSavedSettings か -XGearSettingsFile= = tools/xgear_ready.py・tools/net/xgear_net_run.py）は引かない = 自チーム青（ゲートと枚の基準を今と同じ色に）。
//   Ric の起動と出荷の版はどちらの引数も無い = 引く。道具のランで製品の枝を通す口 = -XGearColorRoll
static bool XGearCCColorNoRoll()
{
#if XGEAR_WITH_PROBE
	FString P;
	const bool bTool = FParse::Param(FCommandLine::Get(), TEXT("XGearNoSavedSettings")) || FParse::Value(FCommandLine::Get(), TEXT("XGearSettingsFile="), P);
	return bTool && !FParse::Param(FCommandLine::Get(), TEXT("XGearColorRoll"));
#else
	return false;   // 🔴 DIST1 [配る版で外した起動の引数] -XGearNoSavedSettings・-XGearSettingsFile=・-XGearColorRoll（配る版 = いつも色を引く）
#endif
}
// bRoll = ランダムを引いてよい時（世界の始め・2 試合目からの試合の始め）。固定の口はいつでも当てる
static void XGearCCDecideBlue(UWorld* W, int32 OwnTeam, bool bRoll, const TCHAR* Why)
{
	AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	if (!W || !GS || W->GetNetMode() == NM_Client) { return; }
	int32 Want = -1;
	const TCHAR* How = TEXT("");
	if (GXGearCCTeamColor == 1) { Want = OwnTeam; How = TEXT("自チーム青に固定"); }
	else if (GXGearCCTeamColor == 2) { Want = 1 - OwnTeam; How = TEXT("自チーム赤に固定"); }
	else if (GXGearCCTeamColor == 3) { Want = XGearCCColorBit(); How = TEXT("口 3 = 今すぐランダムを引いた（半々）"); }   // 網の監査 c1 N-13・確認部屋で引き直す口
	else if (bRoll)
	{
		if (XGearCCColorNoRoll()) { Want = OwnTeam; How = TEXT("道具のラン = 引かない = 自チーム青（前と同じ色）"); }
		else { Want = XGearCCColorBit(); How = TEXT("ランダム（半々）"); }
	}
	if (Want < 0) { return; }
	const bool bChg = int32(GS->BlueTeam) != Want;
	GS->BlueTeam = uint8(Want);
	XGearCCCfg::SyncBlueTeam(W);
	UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] チームの色: 青 = チーム %s・赤 = チーム %s（%s・口 xgear.CCTeamColor %d・%s・自チーム = %s%s）"),
		Want == 0 ? TEXT("A") : TEXT("B"), Want == 0 ? TEXT("B") : TEXT("A"), How, GXGearCCTeamColor, Why, OwnTeam == 0 ? TEXT("A") : TEXT("B"), bChg ? TEXT("・替わった") : TEXT(""));
}
FLinearColor AXGearCCGameMode::TeamColor(int32 Team) const { return XGearCCCfg::TeamColor(Team, PlayerTeam); }

void AXGearCCGameMode::PushStateToGameState()
{
	// 🔴 完成フェーズ 段 1 ④-2: 規則の真実源（このクラス）→ 全員に配る試合の状態。見え（AXGearCCBoardView）はこちらだけを読む
	//   CoreState → CoreOwner: OwnedA = 0 / OwnedB = 1 / ほか（Neutral・CapturingA・CapturingB・Contested）= −1（中立）
	AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());
	check(GS);
	if (Rules) { return; }   // 🔴 段 3: 規則が動いている = 規則が GameState を直に書く（確認部屋の写しで上書きしない）
	GS->CoreOwner = (CoreState == EXGearCCCore::OwnedA) ? 0 : ((CoreState == EXGearCCCore::OwnedB) ? 1 : -1);
	GS->CoreProgress = CaptureGauge;
	GS->ScoreA = float(Score[0]);
	GS->ScoreB = float(Score[1]);
}

float AXGearCCGameMode::GlowMul() const { return XGearCCCfg::GlowMul(); }
float AXGearCCGameMode::HeadMul() const { return XGearCCCfg::HeadMul(); }

float AXGearCCGameMode::MobilityEff(int32 RoleIdx) const { return XGearCCCfg::MobilityEff(RoleIdx); }
// ════ 🔴 C-4H（Ric 2026-11-16・docs/78 §5d・設計 = docs/84）: 挙動の組・エイムの組 ════
//   組 0 = C-4H の前（同じビルドの中の「前」= 陰性対照）。既定 = XGearCCTuning の HandDefault / AimDefault（CC の推し）。
bool AXGearCCGameMode::RigBoostOn() { return XGearCCCfg::RigBoostOn(); }
// ---- 🔴 C-4H 段 2（Ric 2026-11-17・docs/78 §5d）: Shift = 自由アングル（進行方向を固定 + 全方向エイム）----
static int32 GXGearCCAimShot = 0;
static FAutoConsoleVariableRef CVarXGearCCAimShot(TEXT("xgear.CCAimShot"), GXGearCCAimShot,
	TEXT("CC C-4H 段 2: エイムのリグで HUD 入りの枚を 2 枚撮る（自由アングルで振り向いた所・離した直後の戻りの途中）。確認用 = 既定 0"));
int32 AXGearCCGameMode::FreeLookToggle() const { return XGearCCCfg::FreeLookToggle(); }
int32 AXGearCCGameMode::FreeLookReturn() const { return XGearCCCfg::FreeLookReturn(); }
int32 AXGearCCGameMode::FreeLookNums() const { return XGearCCCfg::FreeLookNums(); }
float AXGearCCGameMode::FreeLookYawLimit() const { return XGearCCCfg::FreeLookYawLimit(); }
float AXGearCCGameMode::FreeLookReturnTau() const { return XGearCCCfg::FreeLookReturnTau(); }
const FAimSet& AXGearCCGameMode::FreeLookSet() const { return XGearCCCfg::FreeLookSet(); }
float AXGearCCGameMode::FreeLookSens() const { return XGearCCCfg::FreeLookSens(); }
float AXGearCCGameMode::FreeLookTau() const { return XGearCCCfg::FreeLookTau(); }
const TCHAR* AXGearCCGameMode::FreeLookReturnName(int32 R) { return XGearCCCfg::FreeLookReturnName(R); }
static float GXGearCCRigLookK = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRigLookK(TEXT("xgear.CCRigLookK"), GXGearCCRigLookK,
	TEXT("CC C-4H 計測: リグの先読みの倍率（-1 = 既定: 新盤面 = 速さ ÷ 11・上限 2.2 / 盤面 A と挙動の組 0 = 1）"));

int32 AXGearCCGameMode::HandIdx() const { return XGearCCCfg::HandIdx(); }
int32 AXGearCCGameMode::AimIdx() const { return XGearCCCfg::AimIdx(); }
const FHandSet& AXGearCCGameMode::Hand() const { return XGearCCCfg::Hand(); }
const FAimSet& AXGearCCGameMode::Aim() const { return XGearCCCfg::Aim(); }
int32 AXGearCCGameMode::AimSensStep() const { return XGearCCCfg::AimSensStep(); }
float AXGearCCGameMode::AimSensDeg() const { return XGearCCCfg::AimSensDeg(); }
float AXGearCCGameMode::AimTauSec() const { return XGearCCCfg::AimTauSec(); }

float AXGearCCGameMode::RoleVMax(int32 RoleIdx) const { return XGearCCCfg::RoleVMax(RoleIdx); }
float AXGearCCGameMode::RoleAcc(int32 RoleIdx) const { return XGearCCCfg::RoleAcc(RoleIdx); }
float AXGearCCGameMode::RoleOmega0(int32 RoleIdx) const { return XGearCCCfg::RoleOmega0(RoleIdx); }

void AXGearCCGameMode::FillMove(int32 RoleIdx, UXGearCCMovement* M) const { XGearCCCfg::FillMove(RoleIdx, M); }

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


static FString CCMapShort(const UWorld* W) { return UXGearCCBoard::CCMapShort(W); }

FString AXGearCCGameMode::GearKeyForRole(int32 RoleIdx, bool* bOutSubstitute) { return Brd().GearKeyForRole(RoleIdx, bOutSubstitute); }

AXGearCCPawn* AXGearCCGameMode::PlayerPawn() const
{
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	return PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;
}

#if !UE_BUILD_SHIPPING
// ════ 🔴 tune9 段 1 の測る道具 ①（REPORT_tune9 §4・監査 e-8 = 口〔RPC〕にしない・サーバーのコンソールの口・出荷の版に無い）════
//   xgear.CCNetPlace "r:x:y:向き[:z];…" = 刻み r で機体を盤面の (x, y) 向きへ置き直す（z = 層のある所の床の高さ m）。各機体に 1 回ずつ・置き直し = 番号が進む = クライアントは正解へ跳ぶ
//     r = サーバーの遠くの機体 = 使った入力の番号 − xgear.CCNetPlaceS0（クライアントの台本の始まり ≒ 600）/ 台本の機体（スタンドアロン）= 台本の刻み
//   xgear.CCNetWrap "r0:r1:y0:y1" = 刻み r0〜r1 の間、盤面の y が y1 を越えたら y0 へ戻す（速度と向きはそのまま・番号が進む = クライアントは正解へ跳ぶ）
static TAutoConsoleVariable<FString> CVarXGearCCNetPlace(TEXT("xgear.CCNetPlace"), TEXT(""), TEXT("CC tune9 道具 ①（サーバー）: r:x:y:向き[:z];… = 刻み r で置き直す（遠くの機体 = 入力の番号 − xgear.CCNetPlaceS0 / 台本の機体 = 台本の刻み）"));
static int32 GXGearCCNetPlaceS0 = 600;
static FAutoConsoleVariableRef CVarXGearCCNetPlaceS0(TEXT("xgear.CCNetPlaceS0"), GXGearCCNetPlaceS0, TEXT("CC tune9 道具 ①: 遠くの機体の刻み = 使った入力の番号 − これ（クライアントの台本が始まる番号 ≒ 600）"));
static TAutoConsoleVariable<FString> CVarXGearCCNetWrap(TEXT("xgear.CCNetWrap"), TEXT(""), TEXT("CC tune9 道具 ①（サーバー）: r0:r1:y0:y1 = 刻み r0〜r1 の間、盤面の y が y1 を越えたら y0 へ戻す（速度はそのまま）"));
static void XGearCCNetToolTick(UWorld* W)
{
	const FString Pl = CVarXGearCCNetPlace.GetValueOnGameThread(), Wr = CVarXGearCCNetWrap.GetValueOnGameThread();
	if (!W || (Pl.IsEmpty() && Wr.IsEmpty()) || W->GetNetMode() == NM_Client) { return; }
	struct FPl { int64 R = 0; FVector2D P = FVector2D::ZeroVector; float Yaw = 0.f; float Z = 0.f; bool bZ = false; };
	TArray<FPl> Pls;
	{
		TArray<FString> Items; Pl.ParseIntoArray(Items, TEXT(";"), true);
		for (const FString& It1 : Items)
		{
			TArray<FString> F; It1.ParseIntoArray(F, TEXT(":"), true);
			if (F.Num() < 4) { continue; }
			FPl P; P.R = FCString::Atoi64(*F[0]); P.P = FVector2D(FCString::Atof(*F[1]), FCString::Atof(*F[2])); P.Yaw = FCString::Atof(*F[3]);
			if (F.Num() >= 5) { P.Z = FCString::Atof(*F[4]); P.bZ = true; }
			Pls.Add(P);
		}
	}
	TArray<FString> Wf; Wr.ParseIntoArray(Wf, TEXT(":"), true);
	const bool bWrap = Wf.Num() >= 4;
	const int64 Wr0 = bWrap ? FCString::Atoi64(*Wf[0]) : 0, Wr1 = bWrap ? FCString::Atoi64(*Wf[1]) : 0;
	const float Wy0 = bWrap ? FCString::Atof(*Wf[2]) : 0.f, Wy1 = bWrap ? FCString::Atof(*Wf[3]) : 0.f;
	static TMap<TWeakObjectPtr<AXGearCCPawn>, int32> Next;
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (!P->Move || P->bIsDecoy) { continue; }
		int64 R = -1;
		if (P->Move->NetMode == UXGearCCMovement::ECCNetMode::ServerRemote) { R = int64(P->Move->AckSeq) - GXGearCCNetPlaceS0; }
		else if (P->Move->bScript) { R = P->Move->SimSteps - P->Move->ScriptStep0; }
		if (R < 0) { continue; }
		int32& K = Next.FindOrAdd(P);
		while (K < Pls.Num() && R >= Pls[K].R)
		{
			const FPl& Q = Pls[K];
			if (Q.bZ) { P->PlaceAtLevel(Q.P, Q.Yaw, Q.Z); } else { P->PlaceAt(Q.P, Q.Yaw); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-NETPLACE] %s %s 刻み %lld（表 %lld・%d 番目）→ (%.1f, %.1f) 向き %.0f°%s ｜ 番号 %u・置き直しの番号 %d"), *P->NameTag, *P->GetName(), R, Q.R, K, Q.P.X, Q.P.Y, Q.Yaw,
			       Q.bZ ? *FString::Printf(TEXT("・床 %.1f m"), Q.Z) : TEXT(""), P->Move->AckSeq, int32(P->Move->PlaceSerial));
			++K;
		}
		if (bWrap && R >= Wr0 && R < Wr1 && Wy1 > Wy0 && P->MapXY().Y > Wy1)
		{
			P->SetActorLocation(P->GetActorLocation() + FVector(0.f, (Wy1 - Wy0) * 100.f, 0.f), false, nullptr, ETeleportType::TeleportPhysics);   // 盤面の +y = 世界の −Y
			++P->Move->PlaceSerial;   // クライアントは正解へ跳ぶ（控えの入力を正解の姿から踏み直す = SnapToNet）
			UE_LOG(LogTemp, Warning, TEXT("[CC-NETWRAP] %s 刻み %lld 速さ %.3f m/s → y %.1f（番号 %u・置き直しの番号 %d）"), *P->NameTag, R, float(P->Move->Velocity.Size2D()) / 100.f, P->MapXY().Y, P->Move->AckSeq, int32(P->Move->PlaceSerial));
		}
	}
}
// 🔴 tune9 段 1（REPORT_tune9 §4 の判断できない 1 つ）: 盤面の最長の直線 = 自機の船体の箱を、格子の点から 72 の向きへ掃く（当たり = 船体と同じ応答・機体は除く）→ 上位を床の続き（2 m ごと・±0.5 m）で切る
//   xgear.CCStraightProbe [格子 m = 8] [長さの上限 m = 320]。スタンドアロンで 1 回（重い = 数秒〜数十秒）
static FAutoConsoleCommandWithWorldAndArgs CmdXGearCCStraightProbe(TEXT("xgear.CCStraightProbe"), TEXT("CC tune9: 盤面の最長の直線（船体の箱で掃く・床の続きで切る）= [CC-STRAIGHT]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
	{
		const float Grid = A.IsValidIndex(0) ? FMath::Max(2.f, FCString::Atof(*A[0])) : 8.f;
		const float MaxM = A.IsValidIndex(1) ? FMath::Clamp(FCString::Atof(*A[1]), 20.f, 600.f) : 320.f;
		APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
		AXGearCCPawn* Me = PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;
		const UXGearCCBoard* Bd = UXGearCCBoard::Get(W);
		if (!Me || !Me->Hull || !Bd || !Me->Move) { UE_LOG(LogTemp, Error, TEXT("[CC-STRAIGHT] 🔴 自機・船体・盤面が無い")); return; }
		const double T0 = FPlatformTime::Seconds();
		const bool bWalk = Bd->WalkMin.X < Bd->WalkMax.X && Bd->WalkMin.Y < Bd->WalkMax.Y;
		const FVector2D Bmin = bWalk ? Bd->WalkMin : Bd->BoundsMin, Bmax = bWalk ? Bd->WalkMax : Bd->BoundsMax;
		const FVector Ext = Me->Hull->GetScaledBoxExtent();
		const float HoverZ = Me->Move->HoverCm() + Ext.Z + 2.f;
		FCollisionQueryParams QP(SCENE_QUERY_STAT(CCStraightProbe), false);
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { QP.AddIgnoredActor(*It); }
		const FCollisionResponseParams RP(Me->Hull->GetCollisionResponseToChannels());
		const ECollisionChannel Ch = Me->Hull->GetCollisionObjectType();
		const float Z0 = float(Me->GetActorLocation().Z);
		auto FloorAt = [&](const FVector2D& M, float& OutZ) -> bool
		{
			const FVector P = UXGearCCBoard::MapToWorld(M, Z0);
			FHitResult H;
			if (!W->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Z0 + 3000.0), FVector(P.X, P.Y, Z0 - 6000.0), Ch, QP, RP)) { return false; }
			if (H.ImpactNormal.Z < 0.7f) { return false; }   // 走れる面（運動の「床に近い面」= 法線の上向き ≥ 0.7）
			OutZ = float(H.ImpactPoint.Z);
			return true;
		};
		struct FLn { float Len = 0.f; FVector2D S = FVector2D::ZeroVector; float Yaw = 0.f; float Z = 0.f; };
		TArray<FLn> All;
		int32 NStart = 0, NSweep = 0;
		for (float X = Bmin.X; X <= Bmax.X; X += Grid)
		{
			for (float Y = Bmin.Y; Y <= Bmax.Y; Y += Grid)
			{
				float Fz = 0.f;
				if (!FloorAt(FVector2D(X, Y), Fz)) { continue; }
				++NStart;
				const FVector S0 = UXGearCCBoard::MapToWorld(FVector2D(X, Y), Fz + HoverZ);
				if (W->OverlapAnyTestByChannel(S0, FQuat::Identity, Ch, FCollisionShape::MakeBox(Ext * 0.98f), QP, RP)) { continue; }   // 始めの点が当たりの中
				for (int32 k = 0; k < 72; ++k)
				{
					const float MapYaw = 5.f * float(k);
					const float WYaw = UXGearCCBoard::MapYawToWorld(MapYaw);
					const FVector Dir = FRotator(0.f, WYaw, 0.f).Vector();
					FHitResult H;
					++NSweep;
					TArray<FHitResult> Hs;
					FComponentQueryParams CQ(SCENE_QUERY_STAT(CCStraightProbeC), Me);
					for (TActorIterator<AXGearCCPawn> Ip(W); Ip; ++Ip) { CQ.AddIgnoredActor(*Ip); }
					W->ComponentSweepMulti(Hs, Me->Hull, S0, S0 + Dir * (MaxM * 100.f), FRotator(0.f, WYaw, 0.f).Quaternion(), CQ);   // 🔴 船体の部品そのもの = 運動の掃きと同じ当たり
					float L = MaxM;
					for (const FHitResult& Hx : Hs) { if (Hx.bBlockingHit) { L = FMath::Min(L, float(Hx.Distance) / 100.f); } }
					if (k == 0 && NSweep <= 1) { (void)H; }
					if (L >= 60.f) { FLn Ln; Ln.Len = L; Ln.S = FVector2D(X, Y); Ln.Yaw = MapYaw; Ln.Z = Fz; All.Add(Ln); }
				}
			}
		}
		All.Sort([](const FLn& L1, const FLn& L2) { return L1.Len > L2.Len; });
		// 上位 200 本を床の続き（2 m ごと・始めの床から ±0.5 m・床の向き 0.95 以上）で切る
		TArray<FLn> Cut;
		for (int32 i = 0; i < All.Num(); ++i)   // 🔴 60 m 以上の全部の線を床の続きで切る（掃きの長さの上位だけでは、当たりの無い外向きの線が並ぶ）
		{
			FLn Ln = All[i];
			const FVector2D D2(FMath::Cos(FMath::DegreesToRadians(Ln.Yaw)), FMath::Sin(FMath::DegreesToRadians(Ln.Yaw)));
			float Ok = 0.f, Zp = Ln.Z;
			for (float d = 2.f; d <= Ln.Len; d += 2.f)
			{
				float Fz = 0.f;
				if (!FloorAt(Ln.S + D2 * d, Fz) || FMath::Abs(Fz - Ln.Z) > 150.f || FMath::Abs(Fz - Zp) > 60.f) { break; }   // 🔴 床の続き = 隣との段差 0.6 m まで・始めの床から ±1.5 m（盆地の緩い傾き = 運動は床に沿う）
				Zp = Fz;
				Ok = d;
			}
			Ln.Len = Ok;
			Cut.Add(Ln);
		}
		Cut.Sort([](const FLn& L1, const FLn& L2) { return L1.Len > L2.Len; });
		UE_LOG(LogTemp, Warning, TEXT("[CC-STRAIGHT] 盤面 %s ｜ 格子 %.0f m・始めの点 %d・掃き %d・60 m 以上 %d 本 ｜ 船体 %.2f × %.2f × %.2f m・浮き %.2f m ｜ %.1f 秒"),
		       *UXGearCCBoard::CCMapShort(W), Grid, NStart, NSweep, All.Num(), Ext.X / 50.f, Ext.Y / 50.f, Ext.Z / 50.f, HoverZ / 100.f, float(FPlatformTime::Seconds() - T0));
		int32 NOut = 0;
		for (const FLn& Ln : Cut)
		{
			if (NOut >= 15) { break; }
			++NOut;
			UE_LOG(LogTemp, Warning, TEXT("[CC-STRAIGHT] %d: 長さ %.0f m（床の続き・当たりまで）｜ 始め (%.1f, %.1f) 向き %.0f° ｜ 床 %.2f m"), NOut, Ln.Len, Ln.S.X, Ln.S.Y, Ln.Yaw, Ln.Z / 100.f);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-STRAIGHT] 最長 = %.0f m（250 m の直線 %s）｜ 参考: 掃きだけの最長 %.0f m（床の続きで切る前）"), Cut.Num() > 0 ? Cut[0].Len : 0.f, (Cut.Num() > 0 && Cut[0].Len >= 250.f) ? TEXT("在る") : TEXT("無い"), All.Num() > 0 ? All[0].Len : 0.f);
	}));
#endif

void AXGearCCGameMode::BeginPlay()
{
	Super::BeginPlay();
	Brd().EnsureLayout();
#if !UE_BUILD_SHIPPING
	{
		// 🔴 RI1 段 3（台帳 C-458 の確かめ）: 起動の引数 -XGearCCPlayerTeam=1 = 人の入るチームを B に（開発の版だけ・製品の版に無い）。口でなく引数 = 世界の始めに読む（-ExecCmds は最初のフレームの後）
		int32 Pt = 0;
		if (FParse::Value(FCommandLine::Get(), TEXT("-XGearCCPlayerTeam="), Pt)) { PlayerTeam = FMath::Clamp(Pt, 0, 1); UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 起動の引数 -XGearCCPlayerTeam = %d → 人の入るチーム %d"), Pt, PlayerTeam); }
	}
#endif
	// 🔴 docs/100 §7.1: 世界の始めに 1 回決める（1 試合目はこの色・2 試合目からは試合の始めに引き直す）
	GXGearCCColorWorld = GetWorld(); GXGearCCColorMatches = 0; GXGearCCColorLastMode = GXGearCCTeamColor;
	XGearCCDecideBlue(GetWorld(), PlayerTeam, true, TEXT("世界の始め"));
	// 🔴 完成フェーズ 段 1 ④-2: 盤面の見え（拠点の点光・資産の出し入れ・材・光・霧）は AXGearCCBoardView。この段では生むのも呼ぶのも GameMode（1 フレームの中の順番を前と同じに保つ）
	FActorSpawnParameters ViewSP;
	ViewSP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	View = GetWorld()->SpawnActor<AXGearCCBoardView>(AXGearCCBoardView::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, ViewSP);
	check(View);
	View->InitView();   // = 前の SpawnSiteLights()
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
	for (const FXGearCCSpawn& S : Brd().Spawns)
	{
		const int32 i = IdxInTeam[S.Team]++;
		if (i >= TeamN) { ++NSkip; continue; }   // 1 チームの数を超える出撃点 = 置かない（出撃点は残す）
		if (S.Team == PlayerTeam && i == 0 && !(UXGearCCBots::FillWanted() && !PlayerPawn()))
		{
			continue;   // 自機の出撃点（🔴 段 5: 人の居ない無人の試合 = xgear.CCBotFill 1 = ここにも bot を置く）
		}
		const FTransform T(FRotator(0.f, MapYawToWorld(S.YawDeg), 0.f), MapToWorld(S.P, 100.f));
		AXGearCCPawn* D = GetWorld()->SpawnActorDeferred<AXGearCCPawn>(AXGearCCPawn::StaticClass(), T, nullptr, nullptr,
		                                                             ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (!D) { continue; }
		D->Team = S.Team;
		const int32 Cs = UXGearCCBots::CompSwap();   // 0 = A: A·D·S·O / B: A·D·S·J ・ 1 = 入れ替え ・ 2 = 両方 A·D·S·O ・ 3 = 両方 A·D·S·J
		const bool bCompB = (Cs == 2) ? false : ((Cs == 3) ? true : ((S.Team == 1) != (Cs != 0)));   // 🔴 段 5: xgear.CCBotComp 1 = 編成を入れ替える（側の偏りと役の偏りを分ける）
		D->RoleIdx = (TeamN == 4) ? (bCompB ? Comp4B[i % UE_ARRAY_COUNT(Comp4B)] : Comp4[i % UE_ARRAY_COUNT(Comp4)]) : Comp5[i % UE_ARRAY_COUNT(Comp5)];
		const bool bOmitComp = (Cs >= 10 && Cs < 35 && TeamN == 4);
		if (bOmitComp)
		{
			// 🔴 段 7（docs/90 K3）: ロールを 1 つ抜いた編成 = 10 + 抜く役 A × 5 + 抜く役 B。抜いた役を飛ばして 4 つを順に
			const int32 Om = (S.Team == 0) ? (Cs - 10) / 5 : (Cs - 10) % 5;
			int32 Slot = i % 4, Rk = 0;
			for (int32 r = 0; r < 5; ++r) { if (r == Om) { continue; } if (Slot == 0) { Rk = r; break; } --Slot; }
			D->RoleIdx = uint8(Rk);
		}
		D->GearKey = GearKeyForRole(D->RoleIdx);
		{
			// 🔴 段 6: bot の名札（ロビーの名簿と同じ形の名前）
			static const TCHAR* BotNames[] = { TEXT("VESPER"), TEXT("KLIO"), TEXT("NOX"), TEXT("HARROW"), TEXT("SABLE"), TEXT("ORRERY"), TEXT("QUILL"), TEXT("MIRE"), TEXT("ASHEN"), TEXT("TALON") };
			D->NameTag = BotNames[Dummies.Num() % UE_ARRAY_COUNT(BotNames)];
		}
		D->FinishSpawning(T);
		D->ApplyTeamLook();
		Dummies.Add(D);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC] 仮配置 %d 機（1 チーム %d 機 = %d 対 %d・自機を除く・使わない出撃点 %d / 出撃点 %d）= 動かない機体。編成 = %s。bot は C-3"),
	       Dummies.Num(), TeamN, TeamN, TeamN, NSkip, Brd().Spawns.Num(), TeamN == 4 ? TEXT("被らない 4 機（チーム A = A・D・S・O / チーム B = A・D・S・J）") : TEXT("A2 D1 S1 O1（前）"));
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
	const FString* Sec = Brd().Params.Find(TEXT("session_sec"));
	const FString* Tgt = Brd().Params.Find(TEXT("target_score"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[CC] mode=CoreConquest map=%s layout=%s gm=%s pawn=%s players=%d teamsize=%d t=%s target=%s shell=%s")
	       TEXT(" ｜ 機動の圧縮 %.2f → 最高速 A %.2f / D %.2f / S %.2f / O %.2f m/s ｜ 青の候補 %d（%s）｜ 規則（制圧・得点・HP・bot）= C-3 で入れる"),
	       *CCMapShort(GetWorld()), Brd().LayoutFile.IsEmpty() ? TEXT("🔴 無し") : *Brd().LayoutFile, *GetClass()->GetName(),
	       *AXGearCCPawn::StaticClass()->GetName(), NPawn, (GXGearCCDummies != 0) ? FMath::Clamp(GXGearCCTeamSize, 1, 5) : 0, Sec ? **Sec : TEXT("?"), Tgt ? **Tgt : TEXT("?"),
	       ShellActor ? TEXT("有り") : TEXT("無し（xgear.Shell 0）"),
	       (GXGearCCMobK >= 0.f) ? GXGearCCMobK : MobCompress, RoleVMax(0), RoleVMax(1), RoleVMax(2), RoleVMax(3),
	       BlueCandIdx(), BlueCands[BlueCandIdx()].Name);
}

void AXGearCCGameMode::FirstTick()
{
	bFirstTickDone = true;
	StartReal = FPlatformTime::Seconds();
	Brd().EnsureLayout();
	Brd().SyncSideSwap();   // 🔴 段 7: 出撃の側の入れ替え（試しの口・-ExecCmds の cvar はここで初めて読める・仮配置と規則の前）
	// ---- シェル（確認部屋の入口・Esc）----
	//   🔴 ここは初回 Tick（-ExecCmds の cvar は BeginPlay より後に効く）。xgear.Shell 0（無人リグ）ならシェルを作らない。
	//   🔴 TITLE へ落とさない: TITLE は王の蓋（AXGearKingLid = PRISMFALL のクラス）を建てる。CC のマップへ直に来たときは
	//      自分のステージを保留の鍵に入れ、シェルの初回 Tick が確認部屋へ直行するようにする。
	XGearCCCfg::ApplySettings(TEXT("盤面へ着いた"));   // 🔴 段 6: 保存した設定（感度・自由アングル）を当てる（自動のランは当てない = ログだけ）
	// 🔴 段 6: 導線の外の入り方（確認部屋・無人のリグ）で着いた = 導線が立てた試合の旗を戻す（-ExecCmds の xgear.CCMatch はそのまま）
	if (!XGearShellCCMatchPending() && XGearCCFlow::FlowSetMatch())
	{
		CCSetCvarInt(TEXT("xgear.CCMatch"), 0);
		XGearCCFlow::SetFlowSetMatch(false);
	}
	if (!XGearShellCCMatchPending()) { UXGearCCBots::SetFlowLevels(-1, -1); XGearCCFlow::SetStage(XGearCCFlow::EStage::Off, TEXT("導線の外の入り方")); }   // 監査 β P0 L-1: 画面の選びも戻す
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
			if (XGearShellCCMatchPending())
			{
				// 🔴 段 6: モードの CORE CONQUEST・リザルトの「もう一度」で着いた = ロール選択（確認部屋へ行かない）。規則はロールを選んでから始める
				CCSetCvarInt(TEXT("xgear.CCMatch"), 0);
				XGearCCFlow::SetFlowSetMatch(true);
				FlowT = 0.f;
				XGearCCFlow::SetStage(XGearCCFlow::EStage::RoleSelect, XGearCCFlow::KeptRole() >= 0 ? TEXT("到着（もう一度 = 同じロール）") : TEXT("到着"));
			}
			else if (XGearShellPendingStage().IsEmpty())
			{
				// 🔴 監査 β CC だけ 破-1（2026-11-24・docs/86 §0 / N-13）: CC のタイトルは「この機械で遊ぶ人が居る世界」だけ。専用サーバー（形 A・同じ種の 1 試合）は前の道
				//    （直に起動）= -ExecCmds の xgear.CCMatch 1 がそのまま効く。前の版はサーバーもタイトルへ入り、試合が始まらなかった（gate_forma_repro_front5 で再現）
				const bool bHumanHere = GetNetMode() != NM_DedicatedServer && GetWorld() && GetWorld()->GetFirstLocalPlayerFromController() != nullptr;
				if (!bHumanHere && XGearCCFlow::Front())
				{
					UE_LOG(LogTemp, Warning, TEXT("[CC] 手元に遊ぶ人が居ない（%s）= CC のタイトルを出さない → 前の道（直に起動）"), GetNetMode() == NM_DedicatedServer ? TEXT("専用サーバー") : TEXT("手元の機械の人が無い"));
				}
				if (bHumanHere && XGearCCFlow::Front())
				{
					// 🔴 Ric 2026-11-24（指示 9）: CC の入口 = 起動（・タイトルへ戻る）= CC のタイトル。規則はロールを選んでから始める（ロール選択と同じ）
					CCSetCvarInt(TEXT("xgear.CCMatch"), 0);
					XGearCCFlow::SetFlowSetMatch(true);
					FlowT = 0.f;
					XGearCCFlow::SetStage(XGearCCFlow::EStage::Title, TEXT("起動（CC の入口）"));
					XGearShellSetCCFront();
					UE_LOG(LogTemp, Warning, TEXT("[CC] 起動 → CC のタイトル（xgear.CCFront 1・PRISMFALL のタイトルとモード選択を通らない・確認部屋 = タイトルの 4 = 開発の版だけ）"));
				}
				else
				{
					XGearShellSetPendingStage(MyKey, true);
					UE_LOG(LogTemp, Warning, TEXT("[CC] 直に起動 → 確認部屋へ直行（保留の鍵 = %s・TITLE を経ない）"), *MyKey);
				}
			}
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ShellActor = GetWorld()->SpawnActor<AXGearShell>(AXGearShell::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP);
		}
	}
	if (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT("entry"), FString::Printf(TEXT("盤面 %s ｜ シェル %s ｜ 導線の段 %s ｜ 出撃点 %d"), *CCMapShort(GetWorld()), ShellActor ? TEXT("有り") : TEXT("無し"), XGearCCFlow::StageName(XGearCCFlow::Stage()), Brd().Spawns.Num())); }
	// ---- 自機 ----
	if (AXGearCCPawn* Me = PlayerPawn())
	{
		const int32 RoleSel = FMath::Clamp(GXGearCCRole < 0 ? 0 : GXGearCCRole, 0, RoleCount() - 1);
		Me->Configure(PlayerTeam, RoleSel, GearKeyForRole(RoleSel));
		Me->NameTag = XGearPlatform().GetLocalPlayerName();   // 🔴 段 6: 名札（手元の親 = プラットフォームの名前）
		Me->bSpawnPlaced = true;
		for (const FXGearCCSpawn& S : Brd().Spawns)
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
		It->FallZM = Brd().FallZM;   // 落下の下限（param fall_z）
	}
	{
		// 🔴 段 5（docs/90 の閉じる証拠）: 置いた機体から編成を数えて 1 行（ロールは 1 チームで被らない・どこかにジャマー = docs/89 §13.1）
		int32 Cnt[2][8] = { { 0 }, { 0 } };
		int32 N[2] = { 0, 0 };
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (!It->bIsDecoy) { const int32 t = FMath::Clamp(It->Team, 0, 1); ++Cnt[t][FMath::Clamp(It->RoleIdx, 0, 7)]; ++N[t]; } }
		FString Txt[2];
		int32 Dup[2] = { 0, 0 };
		for (int32 t = 0; t < 2; ++t) { for (int32 r = 0; r < RoleCount(); ++r) { for (int32 k = 0; k < Cnt[t][r]; ++k) { Txt[t] += (Txt[t].IsEmpty() ? TEXT("") : TEXT("・")); Txt[t] += Roles[r].Name; } if (Cnt[t][r] > 1) { Dup[t] += Cnt[t][r] - 1; } } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-COMP] 編成: 機体 %d（A %d・B %d）｜ A = %s（重なり %d）｜ B = %s（重なり %d）｜ ジャマー %d 機"),
		       N[0] + N[1], N[0], N[1], *Txt[0], Dup[0], *Txt[1], Dup[1], Cnt[0][4] + Cnt[1][4]);
	}
	LastRole = GXGearCCRole;
	LastMobK = GXGearCCMobK;
	View->BeginView();   // 🔴 ④-2: 前のここ（LastBlue・LastCoreOwner の控え → RefreshLooks → ApplyLightSpecs … → 控え）= 中身はそのまま View へ
	LogBoot();
}

void AXGearCCGameMode::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("CCGameMode.Tick");
	#if !UE_BUILD_SHIPPING
	if (GXGearCCLongFrameMs > 0.f)   // 🔴 実装の監査 3 巡目 判断できない (4): 長いフレームの行（測るだけ・試合の計算に触れない）
	{
		const double LfNow = FPlatformTime::Seconds();
		if (GXGearCCLongFrameWorld != GetWorld()) { GXGearCCLongFrameWorld = GetWorld(); GXGearCCLongFramePrev = 0.0; }
		if (GXGearCCLongFramePrev > 0.0 && (LfNow - GXGearCCLongFramePrev) * 1000.0 >= double(GXGearCCLongFrameMs))
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-LONGFRAME] サーバーの長いフレーム %.1f ms（世界 %.2f 秒・長かったのはフレーム %llu = この行の 1 つ前・規則 %s）"),
			       (LfNow - GXGearCCLongFramePrev) * 1000.0, GetWorld() ? double(GetWorld()->GetTimeSeconds()) : 0.0, uint64(GFrameCounter) - 1, Rules ? TEXT("在る") : TEXT("まだ"));
		}
		GXGearCCLongFramePrev = LfNow;
	}
	#endif
	if (GXGearCCColorLastMode != GXGearCCTeamColor) { GXGearCCColorLastMode = GXGearCCTeamColor; XGearCCDecideBlue(GetWorld(), PlayerTeam, false, TEXT("口が替わった")); }   // 🔴 docs/100 §7.1
	Super::Tick(DeltaSeconds);
	if (!bFirstTickDone)
	{
		FirstTick();
	}
	XGearLook::TickWorld(GetWorld(), DeltaSeconds);   // 質感の版（光源を面に ほか）= 世界の見え・全モード共通
	{
		// 🔴 段 3: 試合のときの可動橋 = 配られた時刻から（規則の側もクライアントも同じ読み）
		const AXGearCCGameState* GSb = AXGearCCGameState::Get(GetWorld());
		const bool bNetBr = GSb && GSb->MatchStartTime >= 0.f;
		XGearCCExt::SetNetBridge(bNetBr, (bNetBr && GSb->BridgeFallTime >= 0.f) ? GSb->Now() - GSb->BridgeFallTime : -1.f);
	}
	XGearCCExt::Tick(GetWorld(), DeltaSeconds, Brd().Params);   // 🔴 C-2P: 可動橋の姿・宙に浮くレリック
	if (HasAuthority() && XGearCCSimStat::NetAutoPlaceSec() > 0.f)
	{
		// 🔴 監査 6 の試しのリグ（既定 0 = 通らない）: 人の機体をその場に置き直す = クライアントが跳ぶ
		static float PlaceAcc = 0.f; static int32 PlaceN = 0;
		PlaceAcc += DeltaSeconds;
		if (PlaceAcc >= XGearCCSimStat::NetAutoPlaceSec())
		{
			PlaceAcc = 0.f;
			for (TActorIterator<AXGearCCPawn> Pt(GetWorld()); Pt; ++Pt)
			{
				if (Pt->bIsDecoy || Pt->bDead || !Pt->Move || !Cast<APlayerController>(Pt->GetController()) || Pt->IsLocallyControlled()) { continue; }
				Pt->PlaceAt(UXGearCCBoard::WorldToMap(Pt->GetActorLocation()), -float(Pt->GetActorRotation().Yaw));
				++PlaceN;
				UE_LOG(LogTemp, Warning, TEXT("[CC-NET-PAN] リグ: その場に置き直した %s（%d 回目）｜ サーバーの再使用の残り %.3f 秒"), *Pt->GetName(), PlaceN, Pt->Move->PanCdT);
			}
		}
	}
	PushStateToGameState();   // 🔴 ④-2: 見えが読む規則の真実を GameState へ写す（View は GameMode を読まない）
	View->TickViewHide(DeltaSeconds);
	// 🔴 C-2P: 空洞へ落ちた自機を出撃点へ戻す（計測リグの外だけ）。落ちる道 = 葉が立つときに葉の上に居た（確認部屋で xgear.CCBridge 0 / 3）。
	//    空洞には床が無い = 戻さないと落ち続ける。規則（得点・時計）ではない = 確認部屋が続けられるための戻し
	if (RigStep < 0)
	{
		if (AXGearCCPawn* MeF = PlayerPawn())
		{
			const float ZMe = float(MeF->GetActorLocation().Z) / M2Cm;
			if (ZMe < Brd().FallZM - 30.f)
			{
				const FVector2D Q = MeF->MapXY();
				for (const FXGearCCSpawn& S : Brd().Spawns)
				{
					if (S.Team == PlayerTeam) { MeF->PlaceAt(S.P, S.YawDeg); break; }
				}
				UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 自機が空洞へ落ちた（位置 (%.1f, %.1f) 高さ %.1fm < 下限 %.1fm − 30m）→ 出撃点へ戻した（高さ %.2fm）"),
				       Q.X, Q.Y, ZMe, Brd().FallZM, float(MeF->GetActorLocation().Z) / M2Cm);
			}
		}
	}

	View->TickViewColors(DeltaSeconds);
	if (LastRole != GXGearCCRole || LastMobK != GXGearCCMobK)
	{
		LastRole = GXGearCCRole;
		LastMobK = GXGearCCMobK;
		// 🔴 RI1 段 5b A-7（設計の監査 F6 c）: 出荷の版では、口 xgear.CCRole の配り直しは試合の前だけ効く（試合中は人のロールを書かない）。開発の版は今のまま（確認部屋とリグが使う）
#if UE_BUILD_SHIPPING
		const AXGearCCGameState* Gq = AXGearCCGameState::Get(GetWorld());
		const bool bRoleLock = Gq && Gq->MatchStartTime >= 0.f && Gq->Phase != EXGearCCPhase::PreMatch;
#else
		const bool bRoleLock = false;
#endif
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
		{
			if (It->IsPlayerControlled() && GXGearCCRole >= 0 && !bRoleLock)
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
	View->TickViewScenery(DeltaSeconds);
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
	View->TickViewMats(DeltaSeconds);
	{
		// 🔴 β 橋と撮影: 部品の洗い出し = 値が変わった次のフレームで書く（その刻みの切り替え = 橋の姿・資産のビット が見えに配られた後）
		static int32 CensusSeen = 0, CensusWait = -1;
		if (bFirstTickDone && GXGearCCPartCensus != CensusSeen) { CensusSeen = GXGearCCPartCensus; CensusWait = (CensusSeen > 0) ? 3 : -1; }
		if (CensusWait > 0) { --CensusWait; }
		else if (CensusWait == 0) { CensusWait = -1; XGearCCPartCensusDump(GetWorld(), CensusSeen); }
	}
	if (FrameCam)
	{
		// 🔴 L-A: 空撮の框（框のカメラ）にも L-A の後処理を掛ける（自機のカメラの経路を通らない = 掛けないと v3・真上だけ前の見えになる）
		UCameraComponent* FC = FrameCam->GetCameraComponent();
		FC->PostProcessBlendWeight = 1.f;
		XGearLookLA::ApplyCameraPPStandalone(FC->PostProcessSettings, GetWorld());
	}
	View->TickViewLook(DeltaSeconds);
	XGearCCFilm::Tick(GetWorld(), DeltaSeconds);   // 🔴 β 橋と撮影: 撮影の口（盤面の見えを配った後・既定 = 口が空 = 頭で返る）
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
	TickStoreRig(DeltaSeconds);   // 🔴 HUD4 段 B
	// 🔴 2026-11-24（台本の寄り道 = Ric が確認部屋へ入る道）: 部屋（導線の外 = 段 Off）に着いて 3 秒で枚・4 秒で Esc を実キーの口で押す。
	//    Esc を読むのはシェル（PlayerController の入力）= Ric が押すのと同じ道。CC の入口なら CC のタイトルへ戻る（XGearShell.cpp の RequestBack）
	if (GXGearCCFlowRig != 0 && GXGearCCFlowRigPrac != 0 && GXGearCCFlowRigPracStep == 1 && XGearCCFlow::Stage() == XGearCCFlow::EStage::Off)
	{
		PracRigT += DeltaSeconds;
		if (PracRigT >= 3.f && (FlowShotMask & 256) == 0) { FlowShotMask |= 256; FlowShot(TEXT("flow_0p_practice")); }   // 256 = 確認部屋（64 は試合の用意）
		if (PracRigT >= 4.f)
		{
			GXGearCCFlowRigPracStep = 2;
			KeyInject(EKeys::Escape, true);
			PracRigEscAt = PracRigT;
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 確認部屋 で Esc を実キーの口で押した（シェルが読む）"));
		}
	}
	if (PracRigEscAt >= 0.f) { PracRigT += (GXGearCCFlowRigPracStep == 2 ? DeltaSeconds : 0.f); if (PracRigT - PracRigEscAt >= 0.15f) { KeyInject(EKeys::Escape, false); PracRigEscAt = -1.f; } }
	TickFlow(DeltaSeconds);   // 🔴 段 6: CORE CONQUEST の導線（規則の口の前 = ロールを当ててから始める）
	TickRoleRequests();       // 🔴 段 6 ②: ネット越しのロールの依頼
	if (GXGearCCHitMoveTest != 0)
	{
		// 🔴 監査 段 6 c C-1 の台本: 自機が当たったら 1.2 秒前へ走る（実キーの口の W）
		if (AXGearCCPawn* Mh = PlayerPawn())
		{
			const float Tn = GetWorld()->GetTimeSeconds();
			if (!bHitMoveInit) { bHitMoveInit = true; HitMoveSerial = Mh->HitFrom.Serial; }
			if (Mh->HitFrom.Serial != HitMoveSerial && HitMoveUntil < 0.f) { HitMoveSerial = Mh->HitFrom.Serial; HitMoveUntil = Tn + 1.2f; KeyInject(EKeys::W, true); UE_LOG(LogTemp, Warning, TEXT("[CC-HIT] 台本: 当たった → 1.2 秒 W")); }
			if (HitMoveUntil > 0.f && Tn >= HitMoveUntil) { HitMoveUntil = 0.f; KeyInject(EKeys::W, false); }
		}
	}
	if (GXGearCCRoleSwapTest != 0 && RoleSwapStep < 6)
	{
		// 🔴 docs/78 §5l-1 の台本（親の機械）
		const AXGearCCGameState* Gr = AXGearCCGameState::Get(GetWorld());
		AXGearCCPawn* Mr = PlayerPawn();
		if (Gr && Mr && Gr->MatchStartTime >= 0.f)
		{
			const float Er = Gr->Elapsed(), Nr = Gr->Now();
			if (RoleSwapStep == 0 && Er >= 3.f) { RoleSwapStep = 1; KeyInject(EKeys::E, true); UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 乗り換えの台本: %s が E を押した（実キーの口）"), Roles[FMath::Clamp(int32(Mr->RoleIdx), 0, RoleCount() - 1)].Name); }
			else if (RoleSwapStep == 1 && Er >= 3.2f) { RoleSwapStep = 2; KeyInject(EKeys::E, false); }
			else if (RoleSwapStep == 2 && Er >= 4.f) { RoleSwapStep = 3; RoleSwapR0 = Mr->Sk.BreakReadyAt - Nr; UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 乗り換えの台本: E を使った直後の残り %.1f 秒"), RoleSwapR0); }
			else if (RoleSwapStep == 3 && Er >= 6.f) { RoleSwapStep = 4; AssignRole(Mr, 4, TEXT("乗り換えの台本 A → B"), false); }
			else if (RoleSwapStep == 4 && Er >= 7.f) { RoleSwapStep = 5; AssignRole(Mr, 0, TEXT("乗り換えの台本 B → A"), false); }
			else if (RoleSwapStep == 5 && Er >= 7.2f)
			{
				RoleSwapStep = 6;
				const float R1 = Mr->Sk.BreakReadyAt - Nr;
				UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 乗り換えの台本: 戻った後の E の残り %.1f 秒（使った直後 %.1f）・奥の手 %.0f・倒れている %d ｜ %s（xgear.CCRoleCarry %d）"),
				       R1, RoleSwapR0, Mr->Sk.Ult, Mr->bDead ? 1 : 0, R1 > 0.5f ? TEXT("持ち越した = 満にならない") : TEXT("満に戻った"),
				       int32(IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCRoleCarry")) ? IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCRoleCarry"))->GetInt() : -1));
			}
		}
	}
	if (GXGearCCShotEvery > 0.f || ShotStep > 0 || GXGearCCShotLayer > 0)   /* 🔴 HUD4c 4: 撮る口 15 */
	{
		const AXGearCCGameState* Gs2 = AXGearCCGameState::Get(GetWorld());
		auto SetCv = [](const TCHAR* N, int32 Vv) { if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(N)) { Cv->Set(Vv, ECVF_SetByConsole); } };
		auto GetCv = [](const TCHAR* N) { IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(N); return Cv ? Cv->GetInt() : 1; };
		if (ShotStep > 0 && (ShotMode == 4 || ShotMode == 5))
		{
			// 🔴 β P2（§5u-4・§5v）: 批評の枚（4 = n_ 前・g_ 後・f_ 後 + 前の書体〔崩した版〕・c_ と c2_ HUD なし 2 枚〔画素の差の床〕）/
			//    Ric に出す枚（5 = before_ 前・after_ 後 だけ = 対照の枚を混ぜない）。前と後の見え = xgear.CCShotLookA / B（既定 4 / 5）。
			//    🔴 撮る間は時間を止める（xgear.CCShotFreeze 1）= 枚どうしが同じ瞬間（前は 2 枚の間に効果や状態の秒が動いた）
			const bool bCrit = ShotMode == 4;
			static float GPrevDil = 1.f;
			switch (ShotStep)
			{
			case 1: ShotPrevCv[0] = GetCv(TEXT("xgear.CCHudLook")); ShotPrevCv[1] = GetCv(TEXT("xgear.CCHudFontSet")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHud"));
			        if (GXGearCCShotFreeze != 0) { GPrevDil = UGameplayStatics::GetGlobalTimeDilation(this); UGameplayStatics::SetGlobalTimeDilation(this, 0.0001f); }
			        SetCv(TEXT("xgear.CCHudLook"), GXGearCCShotLookA); break;
			case 2: break;
			case 3: FlowShot(*(FString(bCrit ? TEXT("n_") : TEXT("before_")) + ShotName)); break;
			case 4: SetCv(TEXT("xgear.CCHudLook"), GXGearCCShotLookB); break;
			case 5: case 6: break;
			case 7: FlowShot(*(FString(bCrit ? TEXT("g_") : TEXT("after_")) + ShotName)); if (!bCrit) { ShotStep = 99; } break;
			case 8: SetCv(TEXT("xgear.CCHudFontSet"), 0); break;             // 崩した版 = 後の見えのまま前の書体（Roboto + Noto Sans JP）
			case 9: case 10: break;
			case 11: FlowShot(*(FString(TEXT("f_")) + ShotName)); break;
			case 12: SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), 0); break;
			case 13: case 14: break;
			case 15: FlowShot(*(FString(TEXT("c_")) + ShotName)); break;   // HUD なし
			case 16: break;
			case 17: FlowShot(*(FString(TEXT("c2_")) + ShotName)); break;  // HUD なし 2 枚目（時間を止めた 2 枚の差 = 画素の差の床 = 陰性対照）
			default: SetCv(TEXT("xgear.CCHudLook"), ShotPrevCv[0]); SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), ShotPrevCv[2]);
			         if (GXGearCCShotFreeze != 0) { UGameplayStatics::SetGlobalTimeDilation(this, FMath::Max(0.0001f, GPrevDil)); } break;
			}
			ShotStep = (ShotStep >= 18 && ShotStep < 99) ? 0 : (ShotStep == 99 ? 18 : ShotStep + 1);
		}
		else if (ShotStep > 0 && (ShotMode >= 7 && ShotMode <= 17))   /* 🔴 HUD4e: 17 = 項目を xgear.CCShotList で渡す */   /* 🔴 HUD4c 4: 15 = 世界の印の層の前と後 */   /* 🔴 tune9 段 1: 13 = 仮のブーストの計器 / 段 2: 14 = 機体の写し（もや）*/
		{
			// 🔴 見え 6（Ric 2026-11-25・docs/94 §2.8 の追記 2 の決まり 4 / docs/78 §5z）: 時間を止めて、同じ瞬間を cvar を変えて撮る（項目ごとに 4 フレーム = 置く → 待つ 2 → 撮る・次の項目の頭で戻す）
			//    7 = はみ出しと要らない光の監査: au_w0〜w2 = 待ち / au_all・au_all2 = 全部 / au_h<k>・au_hh<k> = 群 k を隠す（1 枚目・2 枚目）/ au_g0・au_g1 = スキルの枠の外の「使える光」無し・有り / au_c・au_c2 = HUD なし
			//    8 = Ric に出す並べ（Ric 2026-11-25 の判定の前と後）: v_pre = 前（濃さ 0.40・書体の組 1 = A）/ v_post = 後（今の既定）/ v_c = HUD なし / v_d* = 同じ 3 枚を暗い所（露出を下げた再現）で
			//    9 = 7 の後に 8（1 本のランで両方）。🔴 監査が先（g7_match 1 本目 = 8 が先だと、暗い所の露出を切り替えた後に止めた世界の画素が数十フレーム動き続けて監査の差に混ざった）
			//    🔴 監査役 2026-11-25 の弱い所の直し: ① 口の番号 = ShotMode（始めに覚えた）② 控え = GameMode の持ち物（ShotSaved*）+ EndPlay で戻す ③ 戻す = ShotRestore（元の優先度へ）
			struct FShotItem { const TCHAR* Pre; const TCHAR* Kv; };
			static const FShotItem T7[] = {
				{ TEXT("au_w0"), TEXT("") }, { TEXT("au_w1"), TEXT("") }, { TEXT("au_w2"), TEXT("") },   // 待ちの枚（時間を止めた直後は TAA と粒が落ち着いていない）= 読む道具は使わない
				{ TEXT("au_all"), TEXT("") }, { TEXT("au_h0"), TEXT("xgear.CCHudPartHide=1") }, { TEXT("au_h1"), TEXT("xgear.CCHudPartHide=2") },
				{ TEXT("au_h2"), TEXT("xgear.CCHudPartHide=4") }, { TEXT("au_h3"), TEXT("xgear.CCHudPartHide=8") }, { TEXT("au_h4"), TEXT("xgear.CCHudPartHide=16") },
				{ TEXT("au_h5"), TEXT("xgear.CCHudPartHide=32") }, { TEXT("au_h6"), TEXT("xgear.CCHudPartHide=64") }, { TEXT("au_h7"), TEXT("xgear.CCHudPartHide=128") },
				{ TEXT("au_h8"), TEXT("xgear.CCHudPartHide=256") }, { TEXT("au_h9"), TEXT("xgear.CCHudPartHide=512") }, { TEXT("au_h10"), TEXT("xgear.CCHudPartHide=1024") },
				{ TEXT("au_h11"), TEXT("xgear.CCHudPartHide=2048") }, { TEXT("au_h12"), TEXT("xgear.CCHudPartHide=4096") },
				{ TEXT("au_all2"), TEXT("") },   // 全部を描いた 2 枚目 = 読む道具は 1 枚目との差と 2 枚目との差の小さい方を使う（世界のゆっくりした揺れを数えない）
				// 🔴 隠した枚の 2 枚目（2026-11-25 g7_lose: 1 枚だけの画面〔導線〕は瞬間をまたいで確かめられない = 世界の 1 フレームのちらつきを はみ出しと数えた）
				//    = 読む道具は 1 枚目と 2 枚目の両方で違う画素だけを数える（ちらつきは 2 枚で同じ画素に出ない）
				{ TEXT("au_hh0"), TEXT("xgear.CCHudPartHide=1") }, { TEXT("au_hh1"), TEXT("xgear.CCHudPartHide=2") }, { TEXT("au_hh2"), TEXT("xgear.CCHudPartHide=4") },
				{ TEXT("au_hh3"), TEXT("xgear.CCHudPartHide=8") }, { TEXT("au_hh4"), TEXT("xgear.CCHudPartHide=16") }, { TEXT("au_hh5"), TEXT("xgear.CCHudPartHide=32") },
				{ TEXT("au_hh6"), TEXT("xgear.CCHudPartHide=64") }, { TEXT("au_hh7"), TEXT("xgear.CCHudPartHide=128") }, { TEXT("au_hh8"), TEXT("xgear.CCHudPartHide=256") },
				{ TEXT("au_hh9"), TEXT("xgear.CCHudPartHide=512") }, { TEXT("au_hh10"), TEXT("xgear.CCHudPartHide=1024") }, { TEXT("au_hh11"), TEXT("xgear.CCHudPartHide=2048") },
				{ TEXT("au_hh12"), TEXT("xgear.CCHudPartHide=4096") },
				{ TEXT("au_g0"), TEXT("xgear.CCHudSkillGlow=0") }, { TEXT("au_g1"), TEXT("xgear.CCHudSkillGlow=1") },
				{ TEXT("au_c"), TEXT("xgear.CCHud=0") }, { TEXT("au_c2"), TEXT("xgear.CCHud=0") } };
			const FString Dk = FString::Printf(TEXT("xgear.CCKitEV=%g"), GXGearCCShotDarkEV);
			const FString T8Kv[6] = { TEXT("xgear.CCHudGlassIn=0.40;xgear.CCHudFontSet=1"), TEXT(""), TEXT("xgear.CCHud=0"),
			                          TEXT("xgear.CCHudGlassIn=0.40;xgear.CCHudFontSet=1;") + Dk, Dk, TEXT("xgear.CCHud=0;") + Dk };
			static const TCHAR* T8Pre[6] = { TEXT("v_pre"), TEXT("v_post"), TEXT("v_c"), TEXT("v_dpre"), TEXT("v_dpost"), TEXT("v_dc") };
			// 項目の並び（7 = T7 / 8 = T8 / 9 = T7 の後に T8 = 監査が先・暗い所の枚は最後）
			TArray<TPair<FString, FString>> Items;
			if (ShotMode == 7 || ShotMode == 9) { for (const FShotItem& It : T7) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); } }
			if (ShotMode == 8 || ShotMode == 9) { for (int32 i = 0; i < 6; ++i) { Items.Add(TPair<FString, FString>(T8Pre[i], T8Kv[i])); } }
			// 🔴 tune2・tune3 段 0: 口 10 = 置けない Q の合図（スキルの枠の揺れ）の画素の確かめ = 待ち 3・無し・隠した・進み 0.12・進み 0.37・陰性対照 2 枚（近い = 四角の被せ / 遠い = 得点の帯の左の光）・無し（2 枚目）
			if (ShotMode == 10)
			{
				static const FShotItem T10[] = { { TEXT("dn_w0"), TEXT("") }, { TEXT("dn_w1"), TEXT("") }, { TEXT("dn_w2"), TEXT("") }, { TEXT("dn_a"), TEXT("") },
					{ TEXT("dn_h"), TEXT("xgear.CCHudPartHide=6464") },   // Q の枠の群（枠 256・キーの小札 64・字 2048・中身 4096）を隠した = 決めた形（枠の実際の輪郭）を枚から採る
		{ TEXT("dn_b"), TEXT("xgear.CCHudDenyHold=0.12") }, { TEXT("dn_c"), TEXT("xgear.CCHudDenyHold=0.37") },
		{ TEXT("dn_n"), TEXT("xgear.CCHudDenyHold=0.12;xgear.CCHudAuditBad=8") },   // 陰性対照 = 四角の赤い被せ（枠の形の外に出る）= 読む道具が名指しで落とす事を見る
		{ TEXT("dn_f"), TEXT("xgear.CCHudDenyHold=0.12;xgear.CCHudAuditBad=2") },   // 遠い所の陰性対照（監査 tune2_b 判-D の 4）= 得点の帯の左の薄い光を足す = 読む道具が遠い所で落とす事を見る
		{ TEXT("dn_a2"), TEXT("") } };
				for (const FShotItem& It : T10) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }
			}
			// 🔴 tune3（docs/78 §5z-20）: 口 11 = 防弾ドーム / 口 12 = 加速パネル（味方の物）。同じ瞬間の前と後・切り替えのコマの並び
			if (ShotMode == 11)
			{
				static const FShotItem T11[] = { { TEXT("dm_w0"), TEXT("") }, { TEXT("dm_w1"), TEXT("") }, { TEXT("dm_w2"), TEXT("") },
					{ TEXT("dm_off"), TEXT("xgear.CCFxTune3=0") },
					{ TEXT("dm_p0"), TEXT("xgear.CCFxDomePh=1.0;xgear.CCFxDomeBolt=1.0") },
					{ TEXT("dm_t1"), TEXT("xgear.CCFxDomePh=1.90;xgear.CCFxDomeBolt=1.0") }, { TEXT("dm_t2"), TEXT("xgear.CCFxDomePh=2.00;xgear.CCFxDomeBolt=1.0") },
					{ TEXT("dm_t3"), TEXT("xgear.CCFxDomePh=2.10;xgear.CCFxDomeBolt=1.0") }, { TEXT("dm_t4"), TEXT("xgear.CCFxDomePh=2.20;xgear.CCFxDomeBolt=1.0") },
					{ TEXT("dm_p1"), TEXT("xgear.CCFxDomePh=3.30;xgear.CCFxDomeBolt=1.0") }, { TEXT("dm_p2"), TEXT("xgear.CCFxDomePh=5.60;xgear.CCFxDomeBolt=1.0") },
					{ TEXT("dm_bolt"), TEXT("xgear.CCFxDomePh=1.0;xgear.CCFxDomeBolt=0.12") }, { TEXT("dm_bolt2"), TEXT("xgear.CCFxDomePh=1.0;xgear.CCFxDomeBolt=2.02") },
					{ TEXT("dm_hit"), TEXT("xgear.CCFxDomePh=1.0;xgear.CCFxDomeBolt=1.0;xgear.CCFxDomeHit=1") },
					{ TEXT("dm_p0b"), TEXT("xgear.CCFxDomePh=1.0;xgear.CCFxDomeBolt=1.0") }, { TEXT("dm_off2"), TEXT("xgear.CCFxTune3=0") } };
				for (const FShotItem& It : T11) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }
			}
			if (ShotMode == 12)
			{
				static const FShotItem T12[] = { { TEXT("pn_w0"), TEXT("") }, { TEXT("pn_w1"), TEXT("") }, { TEXT("pn_w2"), TEXT("") },
					{ TEXT("pn_0"), TEXT("xgear.CCFxPanelLook=0") }, { TEXT("pn_a"), TEXT("xgear.CCFxPanelLook=1") }, { TEXT("pn_b"), TEXT("xgear.CCFxPanelLook=2") }, { TEXT("pn_0b"), TEXT("xgear.CCFxPanelLook=0") } };
				for (const FShotItem& It : T12) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }
			}
			// 🔴 tune9 段 1（網の監査 s1 の U-1）: 口 13 = 仮のブーストの計器（型 1・xgear.CCBoostGaugeShow 1 で出した状態で呼ぶ）のはみ出し = 同じ瞬間の 案 1・無し・案 2・無し・案 1・案 2（2 組 = 1 フレームのちらつきを数えない）
			//   🔴 時間を止めている間は計器の出入りの時計も止まる = 隠すのは置き場 0（描かない）で行う
			if (ShotMode == 13)
			{
				static const FShotItem T13[] = { { TEXT("gg_w0"), TEXT("") }, { TEXT("gg_w1"), TEXT("") }, { TEXT("gg_w2"), TEXT("") },
					{ TEXT("gg_p1"), TEXT("xgear.CCBoostGaugePos=1") }, { TEXT("gg_off"), TEXT("xgear.CCBoostGaugePos=0") }, { TEXT("gg_p2"), TEXT("xgear.CCBoostGaugePos=2") },
					{ TEXT("gg_off2"), TEXT("xgear.CCBoostGaugePos=0") }, { TEXT("gg_p1b"), TEXT("xgear.CCBoostGaugePos=1") }, { TEXT("gg_p2b"), TEXT("xgear.CCBoostGaugePos=2") },
					{ TEXT("gg_n1"), TEXT("xgear.CCBoostGaugePos=1;xgear.CCHudAuditBad=16") }, { TEXT("gg_n2"), TEXT("xgear.CCBoostGaugePos=2;xgear.CCHudAuditBad=16") } };   // 🔴 監査 s1b U-1: 陰性対照 = 計器の外へはみ出させた枚（読む道具が名指しで落とす事を見る）
				for (const FShotItem& It : T13) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }
			}
			// 🔴 tune9 段 2（docs/78 §5z-36）: 口 14 = 機体の写し（状態とアサルトの E のオーラのもや）の前と後 = 同じ瞬間の 有り・無し・有り・無し（2 組 = 1 フレームのちらつきを数えない）
			if (ShotMode == 14)
			{
				static const FShotItem T14[] = { { TEXT("hz_w0"), TEXT("") }, { TEXT("hz_w1"), TEXT("") }, { TEXT("hz_w2"), TEXT("") },
					{ TEXT("hz_on"), TEXT("xgear.CCFxStatusShell=1") }, { TEXT("hz_off"), TEXT("xgear.CCFxStatusShell=0") }, { TEXT("hz_on2"), TEXT("xgear.CCFxStatusShell=1") }, { TEXT("hz_off2"), TEXT("xgear.CCFxStatusShell=0") } };
				for (const FShotItem& It : T14) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }
			}
			// 🔴 HUD4c 4（Ric の確認部屋の 3 枚目）: 口 15 = 世界の印が定位置の HUD と重なり始めた瞬間を、同じ瞬間の 板の下（後）・板の上（前）・板の下・板の上
			if (ShotMode == 15)
			{
				static const FShotItem T15[] = { { TEXT("ly_w0"), TEXT("") }, { TEXT("ly_w1"), TEXT("") }, { TEXT("ly_w2"), TEXT("") },
					{ TEXT("ly_under"), TEXT("xgear.CCHudWorldUnder=1") }, { TEXT("ly_over"), TEXT("xgear.CCHudWorldUnder=0") }, { TEXT("ly_under2"), TEXT("xgear.CCHudWorldUnder=1") }, { TEXT("ly_over2"), TEXT("xgear.CCHudWorldUnder=0") } };
				for (const FShotItem& It : T15) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }
			}
			// 🔴 HUD4d（計器）: 口 16 = 部品 v2 / v3 の比べ = 同じ瞬間の 全部・部品ごとに隠す・HUD なし（部品が描いた画素 = 全部 − 隠した枚）
			if (ShotMode == 16)
			{
				static const TCHAR* P16[] = { TEXT("score_emblem"), TEXT("capture_bar"), TEXT("coremark"), TEXT("node_line_short"), TEXT("node_line_long"), TEXT("ally_list4"), TEXT("ally_row"), TEXT("feed_row"),
					TEXT("player_panel"), TEXT("bar_track"), TEXT("bar_fill"), TEXT("skill_slot"), TEXT("keycap"), TEXT("ult_ring"), TEXT("minimap_frame"), TEXT("currency_plate"), TEXT("item_slot"),
					TEXT("boost_gauge"), TEXT("purchase_strip"), TEXT("relic_tag"), TEXT("gather_strip"), TEXT("gather_segment"), TEXT("corner"), TEXT("accent_segment"), TEXT("respawn_ring") };
				for (int32 Iw = 0; Iw < 3; ++Iw) { Items.Add(TPair<FString, FString>(FString::Printf(TEXT("pt_w%d"), Iw), FString())); }
				Items.Add(TPair<FString, FString>(TEXT("pt_all"), TEXT("xgear.CCHud4RectLog=2")));
				for (const TCHAR* Pn : P16) { Items.Add(TPair<FString, FString>(FString::Printf(TEXT("pt_h_%s"), Pn), FString::Printf(TEXT("xgear.CCHud4HidePart=%s"), Pn))); }
				Items.Add(TPair<FString, FString>(TEXT("pt_off"), TEXT("xgear.CCHud=0")));
				Items.Add(TPair<FString, FString>(TEXT("pt_all2"), FString()));
			}
			// 🔴 HUD4e（計器）: 口 17 = 項目を xgear.CCShotList で渡す（名前@cvar=値+cvar=値/…）= 同じ瞬間の前と後（世界の揺れを混ぜない）
			if (ShotMode == 17)
			{
				for (int32 Iw = 0; Iw < 3; ++Iw) { Items.Add(TPair<FString, FString>(FString::Printf(TEXT("sl_w%d"), Iw), FString())); }
				TArray<FString> Li;
				GXGearCCShotList.ParseIntoArray(Li, TEXT("/"), true);
				for (const FString& It : Li)
				{
					FString Nm2, Kv2;
					if (!It.Split(TEXT("@"), &Nm2, &Kv2)) { Nm2 = It; Kv2.Reset(); }
					Items.Add(TPair<FString, FString>(Nm2, Kv2.Replace(TEXT("+"), TEXT(";"))));
				}
			}
			const int32 Nb = Items.Num();
			const int32 Ph = ShotStep - 1, Kk = Ph / 4, Jj = Ph % 4;
			if (Ph == 0) { GShotJitWait = 0; GShotJitBad = 0; }   // 監査 hud4k 軽 3: 前の回の待ちの残りを持ち越さない
			if (Ph == 0) { ShotPrevDil = UGameplayStatics::GetGlobalTimeDilation(this); UGameplayStatics::SetGlobalTimeDilation(this, 0.0001f); bShotFrozen = true; ShotRestore(); }
			if (Ph == 0 && ShotMode == 17)
			{
				// 🔴 PKG1: 止めた瞬間の揺れの時計（自機）を記録し、口が 0 以上ならそろえる（全部の機体・見た目だけ）
				AXGearCCPawn* Mine = nullptr;
				if (APlayerController* Pc0 = GetWorld()->GetFirstPlayerController()) { Mine = Cast<AXGearCCPawn>(Pc0->GetPawn()); }
				const float Was = Mine ? Mine->RigBobClock() : -1.f;
				int32 Np = 0;
				if (GXGearCCShotBobT >= 0.f) { for (TActorIterator<AXGearCCPawn> Ib(GetWorld()); Ib; ++Ib) { Ib->RigPinBobClock(GXGearCCShotBobT); ++Np; } }
				UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 撮る口 17: 止めた瞬間の揺れの時計（自機）%.3f 秒 → %s（xgear.CCShotBobT %.3f・そろえた機体 %d）｜ 世界の時刻 %.3f 秒"), Was, GXGearCCShotBobT >= 0.f ? TEXT("そろえた") : TEXT("そのまま"), GXGearCCShotBobT, Np, GetWorld()->GetTimeSeconds());
				if (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT("bob"), FString::Printf(TEXT("止めた瞬間の揺れの時計（自機）%.3f 秒 → %s（口 %.3f・機体 %d）｜ 世界の時刻 %.3f 秒"), Was, GXGearCCShotBobT >= 0.f ? TEXT("そろえた") : TEXT("そのまま"), GXGearCCShotBobT, Np, GetWorld()->GetTimeSeconds())); }
			}
			bool bJitHold = false;   // 🔴 HUD4k
			if (Jj == 0)
			{
				ShotRestore();                                   // 前の項目を戻す = 項目どうしは置いた cvar だけ違う
				if (Kk < Nb) { ShotApply(Items[Kk].Value); }
				// 🔴 PKG1: 項目ごとに揺れの時計をそろえ直す（項目が xgear.CCShotBobT を替えた時もその値で・見た目だけ）
				if (ShotMode == 17 && Kk < Nb && GXGearCCShotBobT >= 0.f) { for (TActorIterator<AXGearCCPawn> Ib2(GetWorld()); Ib2; ++Ib2) { Ib2->RigPinBobClock(GXGearCCShotBobT); } }
			}
			else if (Jj == 3 && Kk < Nb)
			{
				// 🔴 HUD4k: 撮るコマのずらしの番号（口 17 だけ・xgear.CCShotJitter か xgear.CCShotJitterDF が 0 以上の時だけ読む = 既定は前の作りのまま）
				int32 JitLast = -2, DfLast = -1;
				const bool bJitUse = (ShotMode == 17) && (GXGearCCShotJitter >= 0 || GXGearCCShotJitterDF >= 0);
				bool bJitOk = true;
				if (bJitUse)
				{
					JitLast = XGearCCShotJitterLast(GetWorld(), DfLast);
					const bool bT = (GXGearCCShotJitter < 1) || (JitLast == GXGearCCShotJitter - 1);                 // 次に描くコマ = 直前 + 1
					const bool bD = (GXGearCCShotJitterDF < 0) || (DfLast == ((GXGearCCShotJitterDF & 3) + 3) % 4);   // 4 コマで一巡 = 次は（直前 + 1）% 4
					bJitOk = bT && bD;
					if (JitLast >= 0 && !bJitOk && GShotJitWait < 150) { ++GShotJitWait; bJitHold = true; }
				}
				if (!bJitHold)
				{
					FlowShot(*FString::Printf(TEXT("%s_%s"), *Items[Kk].Key, *ShotName));
					if (bJitUse)
					{
						const FString Jl = FString::Printf(TEXT("%s = 撮るコマ TSR %d・距離場の陰 %d（口 xgear.CCShotJitter %d・xgear.CCShotJitterDF %d・待った %d コマ）%s"), *Items[Kk].Key, JitLast + 1, (DfLast + 1) % 4,
						                                   GXGearCCShotJitter, GXGearCCShotJitterDF, GShotJitWait, (bJitOk && JitLast >= 0) ? TEXT("") : TEXT(" 🔴 そろわなかった"));
						UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 撮る口 17 のずらしの番号: %s"), *Jl);
						// 監査 hud4k 軽 1: 事実の鍵は項目ごと（同じ鍵は上書きされる = ログの無い製品の版でも、全部の項目の行と、そろわなかった数が probe.txt に残る）
						if (!(bJitOk && JitLast >= 0)) { ++GShotJitBad; }
						if (XGearCCProbe::On())
						{
							XGearCCProbe::Fact(*FString::Printf(TEXT("jitter_%s"), *Items[Kk].Key), Jl);
							XGearCCProbe::Fact(TEXT("jitter_bad"), FString::Printf(TEXT("そろわなかった項目 %d 個（0 であるべき）"), GShotJitBad));
						}
					}
					GShotJitWait = 0;
				}
			}
			if (bJitHold) { /* 同じ段をもう 1 コマ待つ（世界は止まっている）*/ }
			else if (Kk >= Nb)
			{
				ShotRestore();
				UGameplayStatics::SetGlobalTimeDilation(this, FMath::Max(0.0001f, ShotPrevDil)); bShotFrozen = false;
				UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 撮る口 %d: %s = %d 枚（時間を止めた同じ瞬間・cvar を項目ごとに置いて戻す）"), ShotMode, *ShotName, Nb);
				ShotStep = 0;
			}
			else { ++ShotStep; }
		}
		else if (ShotStep > 0 && ShotMode == 6)
		{
			// 🔴 docs/78 §5w-1（Ric 2026-11-24「良いフォント〔リファレンス寄せ〕を模索」）: 時間を止めて、同じ瞬間を 見え 5 の書体の組 A（1）・D（4）・E（5）・F（6）と HUD なしで撮る
			static float GPrevDil6 = 1.f;
			static const int32 SetOf[4] = { 1, 4, 5, 6 };
			const int32 Ph = ShotStep - 1;   // 0 = 控える・止める
			if (Ph == 0)
			{
				ShotPrevCv[1] = GetCv(TEXT("xgear.CCHudFontSet")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHud"));
				GPrevDil6 = UGameplayStatics::GetGlobalTimeDilation(this); UGameplayStatics::SetGlobalTimeDilation(this, 0.0001f);
				SetCv(TEXT("xgear.CCHudFontSet"), SetOf[0]);
			}
			else if (Ph >= 1 && Ph <= 16)
			{
				const int32 k = (Ph - 1) / 4, j = (Ph - 1) % 4;   // 組ごとに 4 フレーム（替える → 待つ 2 → 撮る）
				if (j == 3) { FlowShot(*FString::Printf(TEXT("a%d_%s"), SetOf[k], *ShotName)); if (k + 1 < 4) { SetCv(TEXT("xgear.CCHudFontSet"), SetOf[k + 1]); } }
			}
			else if (Ph == 17) { SetCv(TEXT("xgear.CCHud"), 0); }
			else if (Ph == 20) { FlowShot(*(FString(TEXT("c_")) + ShotName)); }
			else if (Ph >= 21)
			{
				SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), ShotPrevCv[2]);
				UGameplayStatics::SetGlobalTimeDilation(this, FMath::Max(0.0001f, GPrevDil6));
			}
			ShotStep = (Ph >= 21) ? 0 : ShotStep + 1;
		}
		else if (ShotStep > 0 && ShotMode == 3)
		{
			// 🔴 β P2（Ric 2026-11-24・§5u）: 同じ瞬間を 見え 3（前 = Ric の判定の画と同じ見え）・見え 4 の書体の組 1 / 2 / 3・見え 4 のぼかし無し で撮る
			switch (ShotStep)
			{
			case 1: ShotPrevCv[0] = GetCv(TEXT("xgear.CCHudLook")); ShotPrevCv[1] = GetCv(TEXT("xgear.CCHudFontSet")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHudBlur"));
			        SetCv(TEXT("xgear.CCHudLook"), 3); break;
			case 2: break;
			case 3: FlowShot(*(FString(TEXT("n_")) + ShotName)); break;
			case 4: SetCv(TEXT("xgear.CCHudLook"), 4); SetCv(TEXT("xgear.CCHudFontSet"), 1); SetCv(TEXT("xgear.CCHudBlur"), 1); break;
			case 5: case 6: break;
			case 7: FlowShot(*(FString(TEXT("g1_")) + ShotName)); break;
			case 8: SetCv(TEXT("xgear.CCHudFontSet"), 2); break;
			case 9: case 10: break;
			case 11: FlowShot(*(FString(TEXT("g2_")) + ShotName)); break;
			case 12: SetCv(TEXT("xgear.CCHudFontSet"), 3); break;
			case 13: case 14: break;
			case 15: FlowShot(*(FString(TEXT("g3_")) + ShotName)); break;
			case 16: SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHudBlur"), 0); break;
			case 17: case 18: break;
			case 19: FlowShot(*(FString(TEXT("gx_")) + ShotName)); break;
			default: SetCv(TEXT("xgear.CCHudLook"), ShotPrevCv[0]); SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHudBlur"), ShotPrevCv[2]); break;
			}
			ShotStep = ShotStep >= 20 ? 0 : ShotStep + 1;
		}
		else if (ShotStep > 0 && ShotMode == 2)
		{
			// 🔴 β P2: 見え 2（前）と見え 3（部品）の 2 つだけを同じ瞬間で撮る（短い間隔で撮って並べた動画にする = 6 つ撮ると枚が多すぎる）
			switch (ShotStep)
			{
			case 1: ShotPrevCv[0] = GetCv(TEXT("xgear.CCHudLook")); SetCv(TEXT("xgear.CCHudLook"), 2); break;
			case 2: break;
			case 3: FlowShot(*(FString(TEXT("d_")) + ShotName)); break;
			case 4: SetCv(TEXT("xgear.CCHudLook"), 3); break;
			case 5: break;
			case 6: FlowShot(*(FString(TEXT("n_")) + ShotName)); break;
			default: SetCv(TEXT("xgear.CCHudLook"), ShotPrevCv[0]); break;
			}
			ShotStep = ShotStep >= 7 ? 0 : ShotStep + 1;
		}
		else if (ShotStep > 0)
		{
			// 🔴 段 6 b: 同じ瞬間を 3 つの見えで撮る（切り替え → 次のフレームで撮る）= 場面の違いを消す
			switch (ShotStep)
			{
			case 1: ShotPrevCv[0] = GetCv(TEXT("xgear.CCHudLook")); ShotPrevCv[1] = GetCv(TEXT("xgear.CCFxLook")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHud"));   // 撮る前の値を控える
			        ShotPrevCv[3] = GetCv(TEXT("xgear.CCTeamRim")); ShotPrevCv[4] = GetCv(TEXT("xgear.CCHudKillMark")); ShotPrevCv[5] = GetCv(TEXT("xgear.CCPhaseGrade"));
			        SetCv(TEXT("xgear.CCHudLook"), 0); SetCv(TEXT("xgear.CCFxLook"), 0); break;
			case 2: FlowShot(*(FString(TEXT("a_")) + ShotName)); break;   // 最初の見え
			case 3: SetCv(TEXT("xgear.CCHudLook"), 1); SetCv(TEXT("xgear.CCFxLook"), 1); break;
			case 4: FlowShot(*(FString(TEXT("b_")) + ShotName)); break;   // 直に描く版（段 6 b の 1 回目）
			case 5: SetCv(TEXT("xgear.CCHudLook"), 2); SetCv(TEXT("xgear.CCFxLook"), 2);
			        // 🔴 p183: 同じ瞬間の「前の見え」= 段 7 の世界の側の 3 つ（縁の光・撃破の印・相の色）を切った版。相の色はリグの間だけ即時に切り替える
			        SetCv(TEXT("xgear.CCPhaseGradeSnap"), 1); SetCv(TEXT("xgear.CCTeamRim"), 0); SetCv(TEXT("xgear.CCHudKillMark"), 0); SetCv(TEXT("xgear.CCPhaseGrade"), 0); break;
			case 6: break;                                                  // UMG のウィジェットが一覧を受け取る・縁の光が外れる 1 フレームを待つ
			case 7: FlowShot(*(FString(TEXT("p_")) + ShotName)); break;   // 前の見え（UMG + Niagara・段 7 の 3 つなし）
			case 8: SetCv(TEXT("xgear.CCTeamRim"), ShotPrevCv[3]); SetCv(TEXT("xgear.CCHudKillMark"), ShotPrevCv[4]); SetCv(TEXT("xgear.CCPhaseGrade"), ShotPrevCv[5]); break;
			case 9: break;                                                  // 縁の光が付く 1 フレーム
			case 10: break;
			case 11: FlowShot(*(FString(TEXT("d_")) + ShotName)); break;  // 今の見え（UMG と UI 用の材の版 + Niagara + 段 7 の 3 つ）
			case 12: SetCv(TEXT("xgear.CCHudLook"), 3); break;             // 🔴 β P2: 部品の見え（docs/94）
			case 13: break;                                                  // UMG のウィジェットが一覧を受け取る 1 フレーム
			case 14: FlowShot(*(FString(TEXT("n_")) + ShotName)); break;  // 部品の見え（Ric の UI の部品）
			case 15: SetCv(TEXT("xgear.CCHud"), 0); break;
			case 16: break;
			case 17: FlowShot(*(FString(TEXT("c_")) + ShotName)); break;  // HUD なし（わざと崩した版）
			default: SetCv(TEXT("xgear.CCHudLook"), ShotPrevCv[0]); SetCv(TEXT("xgear.CCFxLook"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), ShotPrevCv[2]); SetCv(TEXT("xgear.CCPhaseGradeSnap"), 0); break;   // 撮る前の値へ戻す
			}
			ShotStep = ShotStep >= 18 ? 0 : ShotStep + 1;
		}
		else if (GXGearCCShotPair == 17 && GXGearCCShotStartSec < 0.f && Gs2 && Gs2->Phase == EXGearCCPhase::PreMatch && Gs2->PreEndTime >= 0.f && GetNetMode() == NM_Standalone
		         && GShot16World.Get() != GetWorld() && Gs2->Now() - Gs2->PreEndTime >= GXGearCCShotStartSec)
		{
			// 🔴 RI1 段 5c A（設計の監査 (9) c）: 撮る口 17 を出撃の前に 1 回（xgear.CCShotStartSec が負 = 出撃の何秒前か）= 秒読みの間だけ出る字のはみ出しを測る。0 以上 = 前と同じ
			GShot16World = GetWorld(); ShotName = TEXT("s_0_pre"); ShotStep = 1; ShotMode = 17;
		}
		else if (Gs2 && Gs2->MatchStartTime >= 0.f)
		{
			FString Nm;
			const float El = Gs2->Elapsed();
			const int32 Kk = GXGearCCShotEvery > 0.f ? FMath::FloorToInt(El / GXGearCCShotEvery) : 0;   // 🔴 HUD4c 4: 口 15 だけの時（定期の枚なし）= 0 で割らない
			if (Gs2->Phase == EXGearCCPhase::Ended) { ShotEndT += DeltaSeconds; }
			// 出来事（手元の自機）: 撃たれた・倒された・倒した・状態が掛かった = 変わり目を拾って、少し後（印が出た頃）に撮る
			AXGearCCPawn* Lp = nullptr;
			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->IsPlayerControlled() && It->IsLocallyControlled()) { Lp = *It; break; } }
			if (Lp && GXGearCCShotEvent != 0)
			{
				if (!bShotEvInit) { bShotEvInit = true; ShotPrevSerial = Lp->HitFrom.Serial; ShotPrevStatus = Lp->StatusBits; bShotPrevDead = Lp->bDead; ShotPrevKill = Lp->KillFlashT; }
				auto Arm = [&](int32 Kind, const TCHAR* Tag, float After, int32 MaxN)
				{
					if (ShotEvDue < 0.f && ShotEvN[Kind] < MaxN && El - ShotLastEvT >= 5.f) { ShotEvName = FString::Printf(TEXT("e_%s_%d"), Tag, ShotEvN[Kind] + 1); ShotEvDue = El + After; ++ShotEvN[Kind]; }
				};
				if (Lp->bDead && !bShotPrevDead) { ShotEvDue = -1.f; Arm(1, TEXT("dead"), 0.8f, 2); }
				else if (Lp->KillFlashT > 0.f && ShotPrevKill <= 0.f) { Arm(2, TEXT("kill"), 0.15f, 4); }   // 段 7: 撃破の枚を 4 つまで（bot が操る自機は照準とカメラが別 = 撃破の半分が画面の外。印が相手の位置に出た撃破を選べるように）
				else if ((Lp->StatusBits & 15) != 0 && ShotPrevStatus == 0) { Arm(3, TEXT("status"), 0.4f, 3); }
				else if (Lp->HitFrom.Serial != ShotPrevSerial && !Lp->bDead) { Arm(0, TEXT("hit"), 0.25f, 3); }
				else if (Gs2->Fields.Num() > ShotPrevFields) { Arm(5, TEXT("skill"), 0.12f, 3); }       // 区画のスキルが出た瞬間
				else if (Lp->LastFireT != ShotPrevFire && !Lp->bDead) { Arm(4, TEXT("fire"), 0.03f, 4); }   // 撃っている瞬間（砲口の光・弾の筋が枚に入る）
				ShotPrevSerial = Lp->HitFrom.Serial; ShotPrevStatus = Lp->StatusBits; bShotPrevDead = Lp->bDead; ShotPrevKill = Lp->KillFlashT;
				ShotPrevFire = Lp->LastFireT; ShotPrevFields = Gs2->Fields.Num();
			}
			if (GXGearCCShotEvery > 0.f && Kk > ShotEveryN) { ShotEveryN = Kk; Nm = (GXGearCCShotEvery < 1.f) ? FString::Printf(TEXT("m_%05d"), Kk) : FString::Printf(TEXT("m_%03d"), FMath::RoundToInt(float(Kk) * GXGearCCShotEvery)); }   // β P2: 1 秒より短い間隔 = 通し番号（秒で名づけると重なって上書きされる）
			else if (GXGearCCShotPair == 0 && GXGearCCShotEvent == 0) { }   // 監査 段 6 b C-6: 区切りの枚・出来事の枚は、口を入れたときだけ（xgear.CCShotEvery だけ = 前と同じ定期の枚だけ）
			else if (!(ShotMask & 1) && Gs2->Phase == EXGearCCPhase::Playing && El >= GXGearCCShotStartSec) { ShotMask |= 1; Nm = TEXT("s_1_start"); }
			else if (!(ShotMask & 2) && Gs2->Phase == EXGearCCPhase::Endgame && El >= Gs2->EndgameAtSec + 1.0f) { ShotMask |= 2; Nm = TEXT("s_2_endgame"); }
			else if (!(ShotMask & 4) && ShotEndT >= 1.0f) { ShotMask |= 4; Nm = TEXT("s_3_ended"); }
			else if (ShotEvDue >= 0.f && El >= ShotEvDue) { Nm = ShotEvName; ShotEvDue = -1.f; ShotLastEvT = El; }
			// 🔴 HUD4c 4（計器）: 世界の印が定位置の HUD と重なり始めた（HUD の計器 xgear.CCHudLayerLog 1 が数える）= 時間を止めて 板の下（後）/ 板の上（前）を同じ瞬間で撮る（口 15・xgear.CCShotLayer 回まで・3 秒あける・1 人の時だけ）
			if (Nm.IsEmpty() && GXGearCCShotLayer > 0 && GetNetMode() == NM_Standalone)
			{
				if (GShotLayerWorld.Get() != GetWorld()) { GShotLayerWorld = GetWorld(); GShotLayerSeen = 0; GShotLayerN = 0; GShotLayerT = -99.f; }   // 🔴 HUD4c 直し 3: 試合の前から続く重なりも 1 回撮る
				if (GShotLayerN < GXGearCCShotLayer && XGearCCCfg::HudLayerHits() > GShotLayerSeen && El - GShotLayerT >= 3.f)
				{
					GShotLayerSeen = XGearCCCfg::HudLayerHits(); GShotLayerT = El; ++GShotLayerN;
					ShotName = FString::Printf(TEXT("ly%d_%03d"), GShotLayerN, FMath::RoundToInt(El)); ShotStep = 1; ShotMode = 15;
					UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-LAYER] 撮る口 15: 重なりの始まりを試合の %.1f 秒（残り %.0f 秒）で撮る（%d / %d 回）= 時間を止めて 板の下・板の上・板の下・板の上（枚 ly_under_%s ほか）"), El, Gs2->Remaining(), GShotLayerN, GXGearCCShotLayer, *ShotName);
				}
				else if (XGearCCCfg::HudLayerHits() > GShotLayerSeen) { GShotLayerSeen = XGearCCCfg::HudLayerHits(); }   // 3 秒の内の始まりは数えだけ進める
			}
			if (!Nm.IsEmpty() && (GXGearCCShotPair == 16 || GXGearCCShotPair == 17)) { if (GShot16World.Get() == GetWorld()) { Nm.Reset(); } else { GShot16World = GetWorld(); } }   // 🔴 HUD4d: 口 16 = 1 回だけ（2 回目からの定期の枚は撮らない）
			if (!Nm.IsEmpty())
			{
				// 🔴 監査役 2026-11-25: 撮る口（cvar を置く・時間を止める）は 1 人の時だけ。網の形では普通の枚だけ（時間の止め = WorldSettings の複製 = クライアントへ遅れて届く）
				const bool bRigOk = GetNetMode() == NM_Standalone;
				if (GXGearCCShotPair != 0 && !bRigOk && !bShotRigNetWarned) { bShotRigNetWarned = true; UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 撮る口 %d は 1 人の時（NM_Standalone）だけ = 網の形（%d）では普通の枚だけ撮る"), GXGearCCShotPair, int32(GetNetMode())); }
				if (GXGearCCShotPair != 0 && bRigOk) { ShotName = Nm; ShotStep = 1; ShotMode = GXGearCCShotPair; }
				else { FlowShot(*Nm); }
			}
		}
	}
	if (GXGearCCShotBanner != 0)
	{
		// 🔴 β P2（§5v-3）: 区切りの帯（開始・終盤・延長）は印と動きで見せる = 1 枚では判定できない → 帯の 3 秒をコマで撮る（帯の歳 0.05〜2.9 秒・9 コマ）
		static uint8 GBnPhase = 255;
		static float GBnT0 = -1.f;
		static int32 GBnK = 0;
		static const float GBnAt[9] = { 0.05f, 0.20f, 0.40f, 0.65f, 0.90f, 1.30f, 1.80f, 2.40f, 2.90f };
		if (const AXGearCCGameState* Gb = AXGearCCGameState::Get(GetWorld()))
		{
			const uint8 Ph = uint8(Gb->Phase);
			const float Tw = GetWorld()->GetTimeSeconds();
			if (GBnPhase != 255 && Ph != GBnPhase && (Gb->Phase == EXGearCCPhase::Playing || Gb->Phase == EXGearCCPhase::Endgame || Gb->Phase == EXGearCCPhase::Overtime)) { GBnT0 = Tw; GBnK = 0; }
			GBnPhase = Ph;
			if (GBnT0 >= 0.f && GBnK < 9 && Tw - GBnT0 >= GBnAt[GBnK])
			{
				const TCHAR* Pn = Gb->Phase == EXGearCCPhase::Playing ? TEXT("start") : (Gb->Phase == EXGearCCPhase::Endgame ? TEXT("endgame") : TEXT("overtime"));
				FlowShot(*FString::Printf(TEXT("bn_%s_%d"), Pn, GBnK));
				if (++GBnK >= 9) { GBnT0 = -1.f; }
			}
		}
	}
	if (GXGearCCHudShot > 0.f && !bHudShotDone)
	{
		const AXGearCCGameState* Gh = AXGearCCGameState::Get(GetWorld());
		if (Gh && Gh->MatchStartTime >= 0.f && Gh->Elapsed() >= GXGearCCHudShot) { bHudShotDone = true; FlowShot(*FString::Printf(TEXT("hud_%.0f"), GXGearCCHudShot)); }
	}
	// 🔴 tune9 段 1: 規則（試合）の無い世界の走行の型 = 世界の時刻 1 秒で 1 回（-ExecCmds は最初のフレームの後に当たる）。試合が始まると規則が決め直す
	if (!Rules)
	{
		AXGearCCGameState* GSm = AXGearCCGameState::Get(GetWorld());
		if (GSm && GSm->MoveKind == 255 && GetWorld()->GetTimeSeconds() >= 1.0)
		{
			const TCHAR* WhyM = TEXT("");
			GSm->MoveKind = uint8(XGearCCCfg::MoveKindWant(WhyM));
			UE_LOG(LogTemp, Warning, TEXT("[CC-MOVEKIND] 走行の型 = %d（%s・規則の無い世界 = 世界の時刻 1 秒）"), int32(GSm->MoveKind), WhyM);
		}
	}
	#if !UE_BUILD_SHIPPING
	XGearCCNetToolTick(GetWorld());   // 🔴 tune9 段 1 の道具 ①（口が空なら何もしない）
	#endif
	TickRig(DeltaSeconds);
	// 🔴 完成フェーズ 段 3: 規則（既定 切 = xgear.CCMatch 0）。機体を置き終えた後（最初の Tick の後）に始める
	if (UXGearCCRules::MatchWanted())
	{
		if (!Rules)
		{
			// 🔴 docs/100 §7.1: 試合の始め（同じ世界の 2 試合目からは引き直す = 毎試合ランダム。1 試合目は世界の始めに決めた色のまま = 画面の途中で色が替わらない）
			if (GXGearCCColorWorld.Get() == GetWorld() && GXGearCCColorMatches++ > 0) { XGearCCDecideBlue(GetWorld(), PlayerTeam, true, TEXT("試合の始め")); }
			Rules = NewObject<UXGearCCRules>(this); Rules->Begin();
		}
		// 🔴 段 5: bot（規則の前 = 入力を置いてから規則と運動が回る）。計測リグが動いている間は入れない（リグは機体を直に操る 1 台だけの形）
		if (UXGearCCBots::Wanted() && RigStep < 0)
		{
			if (!Bots) { Bots = NewObject<UXGearCCBots>(this); Bots->Begin(Rules); }
			XGearCCSimStat::FBotScope BotCost(0);
			Bots->Tick(DeltaSeconds);
		}
		{
			XGearCCSimStat::FBotScope RuleCost(1);
			Rules->Tick(DeltaSeconds);
			XGearCCClockTick(GetWorld(), 0);   // 🔴 HUD4h（計器・製品では無い・既定は何もしない）
		}
	}
	XGearCCSimStat::Pace();   // 🔴 段 5: 無人の試合の歩調（固定の刻みのときだけ）
	// 🔴 完成フェーズ 段 1: 刻みの計器（既定は全部 切）
	XGearCCSimStat::Report(GetWorld());
	// 🔴 段 2: 後から入ってきた持ち主の機体（描かないサーバーに繋いだクライアント）を出撃点へ置いて設定する（1 回だけ）
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		AXGearCCPawn* NP = It->IsValid() ? Cast<AXGearCCPawn>((*It)->GetPawn()) : nullptr;
		if (NP && !NP->bSpawnPlaced)
		{
			NP->bSpawnPlaced = true;
			int32 JoinTeam = PlayerTeam;   // 入ってきた人のチーム = 人のチーム（決まり）。🔴 RI1 段 5b C のリグ（開発の版だけ）= 2 人目から後は相手のチーム
#if !UE_BUILD_SHIPPING
			if (GXGearCCRigJoinFoe != 0)
			{
				int32 Placed = 0;
				for (FConstPlayerControllerIterator Jt2 = GetWorld()->GetPlayerControllerIterator(); Jt2; ++Jt2) { const AXGearCCPawn* Op = Jt2->IsValid() ? Cast<AXGearCCPawn>((*Jt2)->GetPawn()) : nullptr; if (Op && Op != NP && Op->bSpawnPlaced) { ++Placed; } }
				if (Placed >= 1) { JoinTeam = 1 - PlayerTeam; UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 🔴 リグ xgear.CCRigJoinFoe: %d 人目に入ってきた人を相手のチーム %d へ置く（測りの形・試合の決まりではない）"), Placed + 1, JoinTeam); }
			}
#endif
			const int32 RoleSel = FMath::Clamp(GXGearCCRole < 0 ? 0 : GXGearCCRole, 0, RoleCount() - 1);
			// 🔴 監査 段 6 b C-2: 入ってきた人は、そのチームで空いているロールを先に決めてから設定する（被らない = docs/89 §13.1）
			int32 RoleJoin = RoleSel;
			{
				TSet<int32> Used;
				for (TActorIterator<AXGearCCPawn> Ut(GetWorld()); Ut; ++Ut) { if (*Ut != NP && Ut->Team == JoinTeam && !Ut->bIsDecoy) { Used.Add(Ut->RoleIdx); } }
				if (Used.Contains(RoleJoin) && GXGearCCJoinNoFree == 0) { for (int32 r = 0; r < RoleCount(); ++r) { if (!Used.Contains(r)) { RoleJoin = r; break; } } }
				bJoinNoFree = Used.Contains(RoleJoin);   // 空きが無かった（か陰性対照で探さなかった）
			}
			NP->Configure(JoinTeam, RoleJoin, GearKeyForRole(RoleJoin));
			NP->NameTag = ((*It)->PlayerState && !(*It)->PlayerState->GetPlayerName().IsEmpty()) ? (*It)->PlayerState->GetPlayerName() : FString(TEXT("PLAYER"));   // 🔴 名札 = PlayerState の名前の写し（ログインの中で PLAYER n に決めた = 監査 段 6 b C-1）
			{
				int32 DupJ = 0;
				TSet<int32> SeenJ;
				for (TActorIterator<AXGearCCPawn> Jt(GetWorld()); Jt; ++Jt) { if (Jt->Team == JoinTeam && !Jt->bIsDecoy) { if (SeenJ.Contains(Jt->RoleIdx)) { ++DupJ; } SeenJ.Add(Jt->RoleIdx); } }
				UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 入ってきた: %s = %s（希望 %s%s）｜ 自分のチームのロールの重なり %d%s"), *NP->NameTag, Roles[RoleJoin].Name, Roles[RoleSel].Name,
				       RoleJoin != RoleSel ? TEXT(" は使われていた = 空いているロール") : TEXT(""), DupJ,
				       bJoinNoFree ? (GXGearCCJoinNoFree != 0 ? TEXT(" 🔴 空きを探さない（xgear.CCJoinNoFree の陰性対照）") : TEXT(" 🔴 空いているロールが無い（観戦・bot を外す = 後で）")) : TEXT(""));
			}
			const int32 AutoL = XGearCCSimStat::NetAutoLoop();
			if (AutoL > 0 && Brd().Loops.Num() > 0 && Brd().Loops[(AutoL - 1) % Brd().Loops.Num()].Pts.Num() >= 2)
			{
				// 🔴 T2: 周回の道の始めに置く（クライアントの自動操縦 xgear.CCNetAuto と同じ番号）
				const FXGearCCRoute& AL = Brd().Loops[(AutoL - 1) % Brd().Loops.Num()];
				NP->PlaceAt(AL.Pts[0], FMath::RadiansToDegrees(FMath::Atan2(AL.Pts[1].Y - AL.Pts[0].Y, AL.Pts[1].X - AL.Pts[0].X)));
			}
			else
			{
				for (const FXGearCCSpawn& S : Brd().Spawns)
				{
					if (S.Team == JoinTeam) { NP->PlaceAt(S.P, S.YawDeg); break; }
				}
			}
			NP->FallZM = Brd().FallZM;
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 入ってきた持ち主の機体を置いた %s ｜ チーム %d・役割 %s ｜ 位置 (%.1f, %.1f)"), *NP->GetName(), JoinTeam, Roles[RoleJoin].Name, NP->MapXY().X, NP->MapXY().Y);
		}
	}
	if (!FMath::IsNearlyEqual(GXGearCCTimeK, LastTimeK))
	{
		LastTimeK = GXGearCCTimeK;
		if (AWorldSettings* WS = GetWorldSettings()) { WS->SetTimeDilation(FMath::Clamp(GXGearCCTimeK, 0.1f, 16.f)); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-SCRIPT] 時間の倍率 xgear.CCTimeK %.2f を配った"), GXGearCCTimeK);
	}
#if !UE_BUILD_SHIPPING
	if (XGearCCSimStat::ScriptMode() != 0)
	{
		// 🔴 tune8 3 回目の証人: 台本の機体が区画の円へ押し戻された数（1 秒に 1 行まで・増えた時だけ）
		static int32 ZoneSeen = 0; static double ZoneLogAt = -10.0;
		const AXGearCCPawn* Sz = (Dummies.Num() > 0 && Dummies[0]) ? Dummies[0].Get() : PlayerPawn();
		// 🔴 監査の続き 2: 世界を開き直すと時計が 0 へ戻る = 控えを初めの値へ。押し戻されたフレームごとに、速度と位置のビットを出す（外したビルドと同じ刻みどうしで比べる）
		static int32 ZoneBitSeen = 0;
		if (GetWorld()->GetTimeSeconds() < ZoneLogAt) { ZoneSeen = 0; ZoneBitSeen = 0; ZoneLogAt = -10.0; }
		if (Sz && Sz->Move && Sz->Move->ZoneHits != ZoneBitSeen)
		{
			ZoneBitSeen = Sz->Move->ZoneHits;
			const FVector Vz = Sz->Move->Velocity; const FVector Pz = Sz->GetActorLocation();
			const double Dz[4] = { (double)Vz.X, (double)Vz.Y, (double)Pz.X, (double)Pz.Y }; uint64 Hz[4]; FMemory::Memcpy(Hz, Dz, sizeof(Hz));
			UE_LOG(LogTemp, Warning, TEXT("[CC-SCRIPT-ZBITS] step=%lld hits=%d bits=%016llx %016llx %016llx %016llx"), Sz->Move->SimSteps, ZoneBitSeen, Hz[0], Hz[1], Hz[2], Hz[3]);
		}
		if (Sz && Sz->Move && Sz->Move->ZoneHits != ZoneSeen && GetWorld()->GetTimeSeconds() - ZoneLogAt >= 1.0)
		{
			ZoneSeen = Sz->Move->ZoneHits; ZoneLogAt = GetWorld()->GetTimeSeconds();
			UE_LOG(LogTemp, Warning, TEXT("[CC-SCRIPT-ZONE] %s ｜ 刻み %lld ｜ 敵の拠点の区画の円へ押し戻された刻み 累計 %d"), *Sz->GetName(), Sz->Move->SimSteps, ZoneSeen);
		}
	}
#endif
	if (XGearCCSimStat::ScriptMode() != LastScript)
	{
		// 台本を載せる機体 = 仮配置の 1 機目（居なければ自機）。600 刻み（5 秒）置いてから始める = 置いた直後の落ち着きを待つ
		AXGearCCPawn* SP = (Dummies.Num() > 0 && Dummies[0]) ? Dummies[0].Get() : PlayerPawn();
		if (XGearCCSimStat::ScriptMode() == 0) { LastScript = 0; }
		else if (SP && SP->Move && SP->Move->SimSteps >= 600)
		{
			LastScript = XGearCCSimStat::ScriptMode();
#if !UE_BUILD_SHIPPING
			UE_LOG(LogTemp, Warning, TEXT("[CC-SCRIPT-BUILD] 運動のファイル（XGearCCMovement.cpp）をコンパイルした日時 = %s（証人の版の札・監査 r3 軽い 3・r4 軽い 6）"), *XGearCCMoveStamp());
#endif
#if !UE_BUILD_SHIPPING
			{
				// 🔴 tune8 3 回目の証人のリグ: 台本を決めた点から始める（xgear.CCScriptAt "x:y:向き"・空 = 前のまま）
				const IConsoleVariable* CvAt = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCScriptAt"));
				TArray<FString> Fa; (CvAt ? CvAt->GetString() : FString()).ParseIntoArray(Fa, TEXT(":"), true);
				if (Fa.Num() >= 3)
				{
					SP->PlaceAt(FVector2D(FCString::Atof(*Fa[0]), FCString::Atof(*Fa[1])), FCString::Atof(*Fa[2]));
					UE_LOG(LogTemp, Warning, TEXT("[CC-SCRIPT-AT] %s を台本の始めに (%s, %s) 向き %s° へ置いた（チーム %d）"), *SP->GetName(), *Fa[0], *Fa[1], *Fa[2], int32(SP->Team));
				}
			}
#endif
			SP->Move->BeginScript();
		}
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
	const int32 NX = FMath::CeilToInt((FMath::Max(FMath::Abs(Brd().WalkMin.X), FMath::Abs(Brd().WalkMax.X)) + 4.f) / Step);
	const int32 NY = FMath::CeilToInt((FMath::Max(FMath::Abs(Brd().WalkMin.Y), FMath::Abs(Brd().WalkMax.Y)) + 4.f) / Step);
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
				for (const FXGearCCSite& S : Brd().Sites) { if (S.Kind == TEXT("sub") && FVector2D::Distance(S.P, M) <= 27.f) { bIsle = true; break; } }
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
				for (const FXGearCCSite& S : Brd().Sites)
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
	for (const FXGearCCSite& S : Brd().Sites) { if (!S.Kind.Equals(TEXT("core"), ESearchCase::IgnoreCase)) { Pts.Add(S.P); Labels.Add(TEXT("site:") + S.Name); } }
	for (int32 k = 0; k < Brd().Spawns.Num(); ++k) { Pts.Add(Brd().Spawns[k].P); Labels.Add(FString::Printf(TEXT("spawn:%d:%d"), Brd().Spawns[k].Team, k)); }
	for (const FXGearCCRoute& R : Brd().Routes)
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

bool AXGearCCGameMode::IsKitBoard() const { return Brd().IsKitBoard(); }

int32 AXGearCCGameMode::AbStateCount() const
{
	TArray<FString> States;
	GXGearCCFrameABCmdB.ParseIntoArray(States, TEXT("||"), true);
	XGearAbRepeat(States);
	return FMath::Max(1, States.Num());
}

void AXGearCCGameMode::VfxDo(const FString& What)
{
#if !UE_BUILD_SHIPPING
	// 🔴 頭に置く = 形 A のサーバーの起動の命令（-ExecCmds）に並べておける（人の機体が入る前に予約する。打つ時に機体を探す）
	if (What.StartsWith(TEXT("after:")))
	{
		// 技の抜けを埋める回（撮るリグ）: after:<秒>:<命令> = 秒の後に同じリグの命令を 1 回（壁が進んでいる間に節を割る・ドローンが張り付いた後に倒す など）
		FString SecS, Cmd;
		if (What.Mid(6).Split(TEXT(":"), &SecS, &Cmd))
		{
			FTimerHandle Th;
			TWeakObjectPtr<AXGearCCGameMode> Wk(this);
			GetWorldTimerManager().SetTimer(Th, FTimerDelegate::CreateLambda([Wk, Cmd]() { if (Wk.IsValid()) { Wk->VfxDo(Cmd); } }), FMath::Max(FCString::Atof(*SecS), 0.01f), false);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ after: %s 秒の後に %s"), *SecS, *Cmd);
		}
		return;
	}
#endif
	AXGearCCPawn* Me = PlayerPawn();
	if (!Me) { return; }
	AXGearCCPawn* Foe = nullptr; AXGearCCPawn* Ally = nullptr;
	for (AXGearCCPawn* D : Dummies)
	{
		if (!D || D->bIsDecoy) { continue; }
		if (D->Team != Me->Team) { if (!Foe) { Foe = D; } } else if (!Ally) { Ally = D; }
	}
	const FVector Fw = Me->GetActorForwardVector(), Rt = Me->GetActorRightVector(), Up = FVector::UpVector;
	auto Put = [&](AXGearCCPawn* D, float FwdM, float RightM)
	{
		if (!D) { return; }
		if (Rules) { Rules->RigRevive(D); }   // 規則の道で起こす（復帰の予約も消す = 途中で出撃点へ戻らない）
		D->bRigDriven = true;
		D->SetDrive(0.f, 0.f, true);
		if (D->Move) { D->Move->StopNow(); }
		D->SetActorLocationAndRotation(Me->GetActorLocation() + Fw * (FwdM * M2Cm) + Rt * (RightM * M2Cm), FRotator(0.f, Me->GetActorRotation().Yaw + 180.f, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	};
	AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld());
	if (What == TEXT("place")) { Put(Foe, GXGearCCVfxRigDistM, -3.5f); Put(Ally, GXGearCCVfxRigDistM, 5.f); if (Me) { Me->RigPitchDeg = -3.f; } }   // 技の抜けを埋める回: 狙いの上下を既定へ戻す（場面ごと）
	else if (What.StartsWith(TEXT("ally:")) || What.StartsWith(TEXT("foe:")))
	{
		// p230: 機体を自機の前 F m・右 R m へ（例 ally:14:0）= 名札と味方の影の枚
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		if (Fd.Num() >= 3) { Put(What.StartsWith(TEXT("ally:")) ? Ally : Foe, FCString::Atof(*Fd[1]), FCString::Atof(*Fd[2])); }
	}
	else if (What == TEXT("hide:ally") || What == TEXT("hide:foe"))
	{
		// p231: 自機のカメラから、機体の 3 点（床 + 0.6・1.1・1.6 m）が全部 不透明な物（結晶の壁は透ける = 除く）で塞がれる、いちばん近い所へ置く
		AXGearCCPawn* D = (What == TEXT("hide:ally")) ? Ally : Foe;
		APlayerController* PCh = GetWorld()->GetFirstPlayerController();
		const FVector CamL = (PCh && PCh->PlayerCameraManager) ? PCh->PlayerCameraManager->GetCameraLocation() : Me->GetActorLocation() + Up * 300.f;
		FCollisionObjectQueryParams ObjH;
		ObjH.AddObjectTypesToQuery(ECC_WorldStatic);
		const FCollisionQueryParams Qh(SCENE_QUERY_STAT(XGearCCVfxRigHide), false);
		bool bFound = false;
		float BestF = 0.f, BestR = 0.f;
		int32 NCand = 0, NFloorOk = 0, NAnyBlock = 0, MaxBlock = 0;
		FString AnyB;
		FString Blocker;
		static const float Rs[] = { 0.f, 3.f, -3.f, 6.f, -6.f, 9.f, -9.f, 12.f, -12.f, 15.f, -15.f, 18.f, -18.f, 22.f, -22.f };
		for (float Fm = 12.f; Fm <= 60.f && !bFound; Fm += 2.f)
		{
			for (float Rm : Rs)
			{
				const FVector P0 = Me->GetActorLocation() + Fw * (Fm * M2Cm) + Rt * (Rm * M2Cm);
				FHitResult Hf;
				++NCand;
				if (!GetWorld()->LineTraceSingleByObjectType(Hf, P0 + FVector(0.f, 0.f, 300.f), P0 - FVector(0.f, 0.f, 600.f), ObjH, Qh)) { continue; }
				if (FMath::Abs(Hf.ImpactPoint.Z - (Me->GetActorLocation().Z - 80.f)) > 160.f) { continue; }   // 自機と同じ高さの床だけ
				++NFloorOk;
				int32 NBlock = 0;
				FString B1;
				for (float Hz : { 60.f, 110.f, 160.f })
				{
					const FVector Tp = Hf.ImpactPoint + FVector(0.f, 0.f, Hz);
					FHitResult Hl;
					if (GetWorld()->LineTraceSingleByObjectType(Hl, CamL, Tp, ObjH, Qh) && FVector::Dist(Hl.ImpactPoint, Tp) > 250.f && Hl.GetActor() && !Hl.GetActor()->IsA(AXGearCCWall::StaticClass()))
					{
						++NBlock;
						B1 = Hl.GetActor()->GetActorNameOrLabel();
					}
				}
				if (NBlock > 0) { ++NAnyBlock; AnyB = B1; }
				MaxBlock = FMath::Max(MaxBlock, NBlock);
				if (NBlock == 3) { bFound = true; BestF = Fm; BestR = Rm; Blocker = B1; break; }
			}
		}
		if (bFound) { Put(D, BestF, BestR); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ %s: %s（前 %.0f m・右 %.0f m・塞ぐ物 %s）｜ 候補 %d・床の在る %d・1 本でも塞がれた %d（%s）・塞がれた本数の最大 %d ｜ カメラ (%.0f, %.0f, %.0f)・自機 (%.0f, %.0f, %.0f)"), *What, bFound ? TEXT("置いた") : TEXT("🔴 塞がれる所が見つからない"), BestF, BestR, *Blocker,
		       NCand, NFloorOk, NAnyBlock, *AnyB, MaxBlock, CamL.X, CamL.Y, CamL.Z, Me->GetActorLocation().X, Me->GetActorLocation().Y, Me->GetActorLocation().Z);
	}
#if !UE_BUILD_SHIPPING   // 網の監査 第 3 段 直-2: 撮るリグは出荷の版に入れない
	else if (What.StartsWith(TEXT("me:")))
	{
		// P1 VFX 第 3 段: me:<x>:<y>:<向き>[:<z>] = 自機を盤面の座標 m へ置く（向き = 盤面の角・東 0°）= 拠点・橋・出撃点を追いカメラで撮る
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		if (Fd.Num() >= 4)
		{
			Me->SetDrive(0.f, 0.f, true);
			if (Me->Move) { Me->Move->StopNow(); }
			Me->PlaceAtLevel(FVector2D(FCString::Atof(*Fd[1]), FCString::Atof(*Fd[2])), FCString::Atof(*Fd[3]), Fd.Num() >= 5 ? FCString::Atof(*Fd[4]) : 0.07f);
		}
	}
#endif
	else if (What.StartsWith(TEXT("xy:")))
	{
		// p234: xy:<ally|foe>:<x>:<y>[:<z>] = 盤面の座標 m へ置く（規則の道で起こす = place と同じ）。コアの内部は z −5.9
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		AXGearCCPawn* Mv = (Fd.Num() >= 2 && Fd[1] == TEXT("ally")) ? Ally : Foe;
#if !UE_BUILD_SHIPPING   // 本作成 1 回目の重さの場面: xy:<番号>:… = 自機のほかの機体の <番号> 番目（0 から・本物だけ）を置く（全機を 1 か所へ集めて、構え・パネル・衝撃を同時に出す）
		if (Fd.Num() >= 2 && Fd[1].IsNumeric()) { int32 Ix = FCString::Atoi(*Fd[1]); Mv = nullptr; for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (!It->bIsDecoy && *It != Me && Ix-- == 0) { Mv = *It; break; } } }
#endif
		if (Mv && Fd.Num() >= 4)
		{
			if (Rules) { Rules->RigRevive(Mv); }
			Mv->bRigDriven = true;
			Mv->SetDrive(0.f, 0.f, true);
			if (Mv->Move) { Mv->Move->StopNow(); }
			Mv->PlaceAtLevel(FVector2D(FCString::Atof(*Fd[2]), FCString::Atof(*Fd[3])), 0.f, Fd.Num() >= 5 ? FCString::Atof(*Fd[4]) : 0.07f);
		}
	}
	else if (What.StartsWith(TEXT("infront:")))
	{
		// p231b: infront:foe:<m> = 敵を「自機 → 味方」の線の上・自機から <m> m の所へ（隠れた味方の手前に敵 = 影が敵を塗らないかの枚）。infront:ally:<m> は逆
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		AXGearCCPawn* Mv = (Fd.Num() >= 2 && Fd[1] == TEXT("ally")) ? Ally : Foe;
		AXGearCCPawn* Tg = (Mv == Ally) ? Foe : Ally;
		const float Dm = (Fd.Num() >= 3) ? FCString::Atof(*Fd[2]) : 7.f;
		if (Mv && Tg)
		{
			const FVector Dv = (Tg->GetActorLocation() - Me->GetActorLocation()).GetSafeNormal2D();
			Put(Mv, float(FVector::DotProduct(Dv, Fw)) * Dm, float(FVector::DotProduct(Dv, Rt)) * Dm);
		}
	}
#if !UE_BUILD_SHIPPING   // 網の監査 RI1 段 1d 直し 3: 撮るリグ wall: も出荷の版に入れない（me: と同じ扱い・下の foehp: の塊とつなげた）
	else if (What.StartsWith(TEXT("sen:")))
	{
		// 🔴 RI1 段 5a 確認部屋 ⑤: sen:<前 m>:<右 m> = 仮の敵を、自チームの監視センサー（区画の種類 10・いちばん新しい物）から自機の向きでずらした所へ置く。センサーが無い = 何もしない
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		const AXGearCCGameState* Gz = AXGearCCGameState::Get(GetWorld());
		const FXGearCCField* Sn = nullptr;
		if (Gz) { for (const FXGearCCField& F9 : Gz->Fields) { if (F9.Kind == 10 && int32(F9.Team) == Me->Team) { Sn = &F9; } } }
		if (Sn && Foe && Fd.Num() >= 3)
		{
			const FVector Dv = FVector(Sn->Pos) + Fw * (FCString::Atof(*Fd[1]) * M2Cm) + Rt * (FCString::Atof(*Fd[2]) * M2Cm) - Me->GetActorLocation();
			Put(Foe, float(FVector::DotProduct(Dv, Fw)) / M2Cm, float(FVector::DotProduct(Dv, Rt)) / M2Cm);
		}
	}
	else if (What.StartsWith(TEXT("wall:")))
	{
		// p230: 自機の前 D m に結晶の壁（自機に正対・幅 14 m・高さ 5 m・WorldStatic）。寿命 = 3 つ目の値（秒・既定 90）
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		const float Dm = (Fd.Num() >= 2) ? FCString::Atof(*Fd[1]) : 9.f;
		const float Life = (Fd.Num() >= 3) ? FCString::Atof(*Fd[2]) : 90.f;
		const FVector C0 = Me->GetActorLocation() + Fw * (Dm * M2Cm);
		FCollisionObjectQueryParams ObjW;
		ObjW.AddObjectTypesToQuery(ECC_WorldStatic);
		FHitResult Hw;
		const bool bFloor = GetWorld()->LineTraceSingleByObjectType(Hw, C0 + FVector(0.f, 0.f, 600.f), C0 - FVector(0.f, 0.f, 1500.f), ObjW, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCVfxRigWall), false));
		if (bFloor && Rules)
		{
			FActorSpawnParameters SPw;
			SPw.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			if (AXGearCCWall* Wl = GetWorld()->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), Hw.ImpactPoint, FRotator(0.f, Me->GetActorRotation().Yaw, 0.f), SPw))
			{
				const AXGearCCGameState* GSw = AXGearCCGameState::Get(GetWorld());
				const float Solid = (GSw ? GSw->Now() : 0.f) + 0.05f;
				if (GSw && (GSw->Rule5t & 128) != 0)
				{
					// 🔴 RI1 段 1d: 新しい形 = 進む壁をその場で止めた姿（前 = 進まない壁の形 = ほかの段の撮りの基準は今までどおり）
					Wl->WaveOwner = Me;
					Wl->ServerInitWave(Me->Team, Hw.ImpactPoint, Me->GetActorRotation().Yaw, GSw->Now(), 1400.f, 2200.f);
					Wl->ServerStopWave(GSw->Now(), 0.f, TEXT("リグ = その場で止めた"));
					Wl->ServerSetLife(Life);
				}
				else { Wl->ServerInit(Me->Team, Solid, Solid + Life, 31); }
				UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ: 自機の前 %.1f m に結晶の壁（幅 14 m・高さ 5 m・寿命 %.0f 秒%s）"), Dm, Life, Wl->IsCrest() ? TEXT("・新しい形") : TEXT(""));
			}
		}
		else { UE_LOG(LogTemp, Error, TEXT("[CC-VFX] 🔴 リグ wall: 床が無い（%d）か規則が無い（%d）"), bFloor ? 1 : 0, Rules ? 1 : 0); }
	}
	else if (What.StartsWith(TEXT("ult:")))
	{
		// 🔴 RI1 段 5b 確認部屋 ③ のリグ（開発の版だけ）: ult:<me|foe|ally>:<0〜100> = その機体の奥の手のたまりを置く（規則の控え Sk.Ult = サーバーの値）
		TArray<FString> Fu;
		What.ParseIntoArray(Fu, TEXT(":"), true);
		AXGearCCPawn* Tu = Fu.Num() >= 3 ? ((Fu[1] == TEXT("me")) ? Me : (Fu[1] == TEXT("foe")) ? Foe : (Fu[1] == TEXT("ally")) ? Ally : nullptr) : nullptr;
		if (Tu) { Tu->Sk.Ult = FMath::Clamp(FCString::Atof(*Fu[2]), 0.f, 100.f); UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ ult: %s の奥の手のたまりを %.0f に"), *Tu->NameTag, Tu->Sk.Ult); }
	}
	else if (What.StartsWith(TEXT("drv:")))
	{
		// 🔴 VFX の本作成・1 回目の撮るリグ（開発の版だけ）: drv:<foe|ally|me>:<前へ 0〜1>:<舵 −1〜1>:<ブースト 0/1>[:<自機の向きからの角 度>] = 仮の機体を走らせ続ける（加速の尾・パネルを踏む所の枚。止める = drv:foe:0:0:0）
		TArray<FString> Fu;
		What.ParseIntoArray(Fu, TEXT(":"), true);
		AXGearCCPawn* Tu = Fu.Num() >= 5 ? ((Fu[1] == TEXT("me")) ? Me : (Fu[1] == TEXT("foe")) ? Foe : (Fu[1] == TEXT("ally")) ? Ally : nullptr) : nullptr;
		if (Tu && !Tu->bDead)
		{
			Tu->bRigDriven = true;
			if (Fu.Num() >= 6) { Tu->SetActorRotation(FRotator(0.f, Me->GetActorRotation().Yaw + FCString::Atof(*Fu[5]), 0.f), ETeleportType::TeleportPhysics); }
			const float Th9 = FCString::Atof(*Fu[2]);
			Tu->SetDrive(FMath::Clamp(Th9, 0.f, 1.f), FMath::Clamp(FCString::Atof(*Fu[3]), -1.f, 1.f), Th9 <= 0.f, FCString::Atoi(*Fu[4]) != 0);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ drv: %s を走らせる（前 %.2f・ブースト %d）"), *Tu->NameTag, Th9, FCString::Atoi(*Fu[4]));
		}
	}
	else if (What.StartsWith(TEXT("en:")))
	{
		// 🔴 外しの回 確認部屋 ② のリグ（開発の版だけ）: en:<me|foe|ally>:<0〜100> = その機体の EN を置く（飛行の EN 切れを待たずに「着地を指す 5 秒」を出す）
		TArray<FString> Fu;
		What.ParseIntoArray(Fu, TEXT(":"), true);
		AXGearCCPawn* Tu = Fu.Num() >= 3 ? ((Fu[1] == TEXT("me")) ? Me : (Fu[1] == TEXT("foe")) ? Foe : (Fu[1] == TEXT("ally")) ? Ally : nullptr) : nullptr;
		if (Tu && Rules) { Rules->RigEn(Tu, FCString::Atof(*Fu[2])); UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ en: %s の EN を %.0f に（飛行の EN も）"), *Tu->NameTag, Tu->Sk.EN); }
	}
	else if (What.StartsWith(TEXT("foehp:"))) { if (Rules && Foe && !Foe->bDead && Foe->MaxHP > 1.f) { Foe->HP = FMath::Clamp(FCString::Atof(*What.Mid(6)), 1.f, Foe->MaxHP); } }   // 締める回（C-360）: 次の本物の 1 発で倒れる（撃破の知らせの道を通す。killfoe は知らせを通らない）。監査 軽-1: 出荷の版に入れない
	else if (What.StartsWith(TEXT("mark:")))
	{
		// 🔴 RI1 段 4 の頭（試しの口）: mark:<me|foe|ally>:<秒>:<0|1> = その機体を、相手のチームの器に印（1 = スキャンの印 = HP とシールドを載せてよい / 0 = HP の無い印）。スキャンと同じ口（MarkFor）
		TArray<FString> Fm;
		What.ParseIntoArray(Fm, TEXT(":"), true);
		AXGearCCPawn* Tm = Fm.Num() >= 2 ? ((Fm[1] == TEXT("me")) ? Me : (Fm[1] == TEXT("foe")) ? Foe : (Fm[1] == TEXT("ally")) ? Ally : nullptr) : nullptr;
		const float SecM = Fm.Num() >= 3 ? FCString::Atof(*Fm[2]) : 4.f;
		const bool bHpM = Fm.Num() >= 4 ? (FCString::Atoi(*Fm[3]) != 0) : true;
		if (Tm && Rules) { Rules->RigMark(Tm, SecM, bHpM); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-SH] リグ %s → %s: 見る側 = チーム %d・%.1f 秒・HP を載せる印 %d ｜ 的のシールド %.0f・HP %.0f（印のシールドの載せ方 %d・口 %d）"), *What, Tm ? *Tm->NameTag : TEXT("—"), Tm ? 1 - int32(Tm->Team) : -1, SecM, bHpM ? 1 : 0,
		       Tm ? Tm->ShieldSum() : -1.f, Tm ? Tm->HP : -1.f, Rules ? Rules->MarkShModeNow() : -1, XGearCCCfg::Ri());
	}
	else if (What.StartsWith(TEXT("rdm:")))
	{
		// 🔴 RI1 段 4（試しの口）: rdm:<me|foe|ally|all>:<hash|give|buy>:<額か鍵> = 残高を足す / 品を払わずに渡す / 払って買う（規則の買う道 RdmBuy をそのまま通る）。段 5a: reset:0 数え直し / use:0 V の道 / role:<N> ロール / halve:0 自分の壁と天蓋を満の 45 % へ
		TArray<FString> Fr;
		What.ParseIntoArray(Fr, TEXT(":"), true);
		TArray<AXGearCCPawn*> Tr;
		if (Fr.Num() >= 4)
		{
			if (Fr[1] == TEXT("me")) { Tr.Add(Me); } else if (Fr[1] == TEXT("foe")) { Tr.Add(Foe); } else if (Fr[1] == TEXT("ally")) { Tr.Add(Ally); }
			else if (Fr[1] == TEXT("all")) { for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (!It->bIsDecoy) { Tr.Add(*It); } } }
		}
		for (AXGearCCPawn* T : Tr) { if (T && Rules) { Rules->RigRdm(T, Fr[2], Fr[3]); } }
	}
	else if (What.StartsWith(TEXT("shield:")) || What.StartsWith(TEXT("hit:")))
	{
		// 🔴 RI1 段 3（試しの口）: shield:<me|foe|ally|all>:<量>[:<層>] = シールドを足す（規則の口 = 口 xgear.CCRi の 8 が切なら 0）/ hit:<me|foe|ally>:<量> = 規則のダメージの口で当てる（me・ally ← 敵 / foe ← 自機）
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		const bool bHitR = What.StartsWith(TEXT("hit:"));
		const float Am = Fd.Num() >= 3 ? FCString::Atof(*Fd[2]) : 0.f;
		const int32 Ly = Fd.Num() >= 4 ? FCString::Atoi(*Fd[3]) : 0;
		TArray<AXGearCCPawn*> Tg;
		if (Fd.Num() >= 2)
		{
			if (Fd[1] == TEXT("me")) { Tg.Add(Me); } else if (Fd[1] == TEXT("foe")) { Tg.Add(Foe); } else if (Fd[1] == TEXT("ally")) { Tg.Add(Ally); }
			else if (Fd[1] == TEXT("all")) { for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (!It->bIsDecoy) { Tg.Add(*It); } } }
		}
		for (AXGearCCPawn* T : Tg)
		{
			if (!T || !Rules) { continue; }
			const float Sh0 = T->ShieldSum(), Hp0 = T->HP;
			const float Rv = bHitR ? Rules->ApplyDamage(T, Am, (T == Foe) ? Me : Foe, TEXT("リグ")) : Rules->ShieldGrant(T, Am, Ly);
			AXGearCCPawn* Fr = (T == Foe) ? Me : Foe;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SH] リグ %s → %s: 返り %.0f ｜ シールド %.0f → %.0f・HP %.0f → %.0f（口 %d）｜ 試合の相が動いている %d・自陣の安全地帯の中: 的 %d・撃つ側 %d ｜ 的の位置 %.0f, %.0f m"), *What, *T->NameTag, Rv, Sh0, T->ShieldSum(), Hp0, T->HP, XGearCCCfg::Ri(),
			       Rules->InPlay() ? 1 : 0, T->InOwnBaseZone() ? 1 : 0, (bHitR && Fr) ? (Fr->InOwnBaseZone() ? 1 : 0) : -1, T->GetActorLocation().X / 100.f, T->GetActorLocation().Y / 100.f);
		}
	}
#endif
	else if (What == TEXT("killfoe")) { if (Rules && Foe && !Foe->bDead) { Rules->ApplyDamage(Foe, 99999.f, Me, TEXT("リグ")); } }
#if !UE_BUILD_SHIPPING
	else if (What == TEXT("killme")) { if (Rules && Foe && Me && !Me->bDead) { Rules->ApplyDamage(Me, 99999.f, Foe, TEXT("リグ")); } }   // tune8: 自機を相手の機体が倒した事にする（復帰の輪の印を決まった場面で撮る）
#endif
	#if !UE_BUILD_SHIPPING
	else if (What == TEXT("popdecoy"))
	{
		// 🔴 tune4 の 2 つ目の追記（網の監査 g の N-13 の陰性対照）: 一番近い敵の分身を自機の名義で割る（規則の道 = ApplyDamage → PopDecoy の見通しの門 = 壁の向こうなら見送る）
		AXGearCCPawn* Best = nullptr; float Bd = 1e12f;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { AXGearCCPawn* D = *It; if (D && D->bIsDecoy && !D->bDead && !D->IsActorBeingDestroyed() && D->Team != Me->Team) { const float Dd = float(FVector::DistSquared(D->GetActorLocation(), Me->GetActorLocation())); if (Dd < Bd) { Bd = Dd; Best = D; } } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ popdecoy: %s（%.1f m）"), Best ? *Best->GetName() : TEXT("分身が無い"), Best ? FMath::Sqrt(Bd) / 100.f : -1.f);
		if (Rules && Best) { Rules->ApplyDamage(Best, 50.f, Me, TEXT("リグ")); }
	}
	#endif
	else if (What == TEXT("killally")) { if (Rules && Ally && !Ally->bDead) { Rules->ApplyDamage(Ally, 99999.f, Foe, TEXT("リグ")); } }
	else if (What == TEXT("volley") && CV && Foe)
	{
		// p205: 機体の砲口（MuzzleWorld）から撃つ（r1 = 砲口でない位置から撃っていて、筋の根元が機体から浮いた）
		//   自機 = パルス砲・重砲 / 味方（右奥）= ニードル・誘導ダート・アーク散弾（どれも敵へ）
		const FVector Tg = Foe->GetActorLocation() + Up * 30.f;
		for (int32 w = 0; w < 2; ++w)
		{
			const FVector D = (Tg + Rt * (w == 0 ? -70.f : 70.f) - Me->GetActorLocation()).GetSafeNormal();
			CV->AddShot(Me, Me->MuzzleWorld(D), D, w);
		}
		if (Ally && !Ally->bDead)
		{
			for (int32 w = 2; w < 5; ++w)
			{
				const FVector D = (Tg + Up * (float(w - 3) * 50.f) - Ally->GetActorLocation()).GetSafeNormal();
				CV->AddShot(Ally, Ally->MuzzleWorld(D), D, w);
			}
		}
	}
	else if (What == TEXT("volleyfoe") && CV && Foe)
	{
		// 敵から自機の右の脇へ: 画面を斜めに横切る敵の弾（色の見分け）
		for (int32 w = 0; w < 5; ++w)
		{
			const FVector T = Me->GetActorLocation() + Rt * (420.f + float(w) * 110.f) + Up * (60.f + float(w) * 30.f);
			const FVector D = (T - Foe->GetActorLocation()).GetSafeNormal();
			CV->AddShot(Foe, Foe->MuzzleWorld(D), D, w);   // p205: 相手の砲口から
		}
	}
#if !UE_BUILD_SHIPPING   // 監査 3 巡目 L-11: リグの枝は出荷の版に入れない
	if ((What.StartsWith(TEXT("shot:")) || What.StartsWith(TEXT("foeshot:"))) && CV)
	{
		// P1 VFX 第 1 段: 1 つの武器を 1 つの的へ（製品の道 = 見せ弾の器）。shot:<武器 0〜4>:<foe | ally | floor | fwd | me>[:<m>]・foeshot = 敵が撃つ
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		AXGearCCPawn* Sh = What.StartsWith(TEXT("foeshot:")) ? Foe : Me;
		const int32 Wn = Fd.IsValidIndex(1) ? FMath::Clamp(FCString::Atoi(*Fd[1]), 0, 4) : 0;
		const FString Tg = Fd.IsValidIndex(2) ? Fd[2].ToLower() : FString(TEXT("foe"));
		const float Dm = Fd.IsValidIndex(3) ? FCString::Atof(*Fd[3]) : 14.f;
		if (Sh && !Sh->bDead)
		{
			FVector Tp = Sh->GetActorLocation() + Sh->GetActorForwardVector() * (Dm * M2Cm);
			if (Tg == TEXT("foe") && Foe) { Tp = Foe->GetActorLocation(); }
			else if (Tg == TEXT("ally") && Ally) { Tp = Ally->GetActorLocation(); }
			else if (Tg == TEXT("me")) { Tp = Me->GetActorLocation(); }
			else if (Tg == TEXT("floor"))
			{
				// 床の点 = 自機の前 Dm m・右 3 m の真下（c2: 斜め下を狙うと自機のすぐ前の床に当たって、自機の陰に隠れた）
				const FVector P0 = Me->GetActorLocation() + Fw * (Dm * M2Cm) + Rt * 300.f;
				FCollisionObjectQueryParams ObjF;
				ObjF.AddObjectTypesToQuery(ECC_WorldStatic);
				FHitResult Hf;
				Tp = GetWorld()->LineTraceSingleByObjectType(Hf, P0 + Up * 200.f, P0 - Up * 900.f, ObjF, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCVfxShotFloor), false)) ? FVector(Hf.ImpactPoint) - Up * 6.f : (P0 - Up * 70.f);
			}
			else if (Tg == TEXT("fwd")) { Tp = Me->GetActorLocation() + Fw * 9000.f + Up * 60.f; }
			// 砲口は船体の中心より上 = 砲口から的への向きで撃つ（c2: 中心からの向きで撃つと、薄い船体の上を通り過ぎた）
			FVector D = (Tp - Sh->GetActorLocation()).GetSafeNormal();
			for (int32 It = 0; It < 3; ++It) { D = (Tp - Sh->MuzzleWorld(D)).GetSafeNormal(); }
			CV->AddShot(Sh, Sh->MuzzleWorld(D), D, Wn);
			// 証人: 砲口からその向きへ線を引いて、最初に当たる物（味方の機体と撃った本人は見せ弾と同じく除く）
			FCollisionObjectQueryParams ObjS;
			ObjS.AddObjectTypesToQuery(ECC_WorldStatic); ObjS.AddObjectTypesToQuery(ECC_WorldDynamic); ObjS.AddObjectTypesToQuery(ECC_Pawn);
			FCollisionQueryParams Qs(SCENE_QUERY_STAT(XGearCCVfxShotWit), false);
			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Team == Sh->Team) { Qs.AddIgnoredActor(*It); } }
			FHitResult Hs;
			const FVector M0 = Sh->MuzzleWorld(D);
			const bool bHs = GetWorld()->LineTraceSingleByObjectType(Hs, M0, M0 + D * 12000.f, ObjS, Qs);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ %s: 武器 %d・的 %s（%.0f m）｜ 砲口 z %+.0f cm（機体の中心から）・的 z %+.0f cm ｜ 線の最初の当たり = %s（%.1f m）"), *What, Wn, *Tg, float(FVector::Dist(Tp, Sh->GetActorLocation())) / 100.f,
			       float(M0.Z - Sh->GetActorLocation().Z), float(Tp.Z - Sh->GetActorLocation().Z), bHs && Hs.GetActor() ? *Hs.GetActor()->GetName() : TEXT("無し"), bHs ? float(Hs.Distance) / 100.f : 0.f);
			if (Foe && Foe->Hull) { UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグの証人: 敵の船体の箱 = 当たり %d（0 無し・1 問い合わせだけ・3 両方）・物の種類 %d・半分の大きさ (%.0f, %.0f, %.0f) cm・チーム %d（撃つ側 %d）"), int32(Foe->Hull->GetCollisionEnabled()), int32(Foe->Hull->GetCollisionObjectType()), Foe->Hull->GetScaledBoxExtent().X, Foe->Hull->GetScaledBoxExtent().Y, Foe->Hull->GetScaledBoxExtent().Z, Foe->Team, Sh->Team); }
		}
	}
	if ((What.StartsWith(TEXT("fire:")) || What.StartsWith(TEXT("foefire:"))) && Rules)
	{
		// P1 VFX 第 1 段: 本物の主射撃（規則の道）。fire:<役 0〜4>:<foe | ally | floor | fwd>[:<押す秒>]・foefire:<役>:<me | ally>[:<押す秒>]
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		const bool bFoeSh = What.StartsWith(TEXT("foefire:"));
		AXGearCCPawn* Sh = bFoeSh ? Foe : Me;
		const FString Tg = Fd.IsValidIndex(2) ? Fd[2].ToLower() : FString(bFoeSh ? TEXT("me") : TEXT("foe"));
		if (Sh && !Sh->bDead)
		{
			if (Fd.IsValidIndex(1)) { const int32 Rr = FMath::Clamp(FCString::Atoi(*Fd[1]), 0, XGearCC::RoleCount() - 1); if (Rr != Sh->RoleIdx) { Sh->ApplyRole(Rr); Rules->OnRoleChanged(Sh); } }
			FVector Tp = Me->GetActorLocation() + Fw * 9000.f + Up * 60.f;
			if (Tg == TEXT("foe") && Foe) { Tp = Foe->GetActorLocation(); }
			else if (Tg == TEXT("ally") && Ally) { Tp = Ally->GetActorLocation(); }
			else if (Tg == TEXT("me")) { Tp = Me->GetActorLocation(); }
			else if (Tg == TEXT("floor"))
			{
				const FVector P0 = Me->GetActorLocation() + Fw * 1200.f + Rt * 300.f;
				FCollisionObjectQueryParams ObjF;
				ObjF.AddObjectTypesToQuery(ECC_WorldStatic);
				FHitResult Hf;
				Tp = GetWorld()->LineTraceSingleByObjectType(Hf, P0 + Up * 200.f, P0 - Up * 900.f, ObjF, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCVfxFireFloor), false)) ? FVector(Hf.ImpactPoint) - Up * 6.f : (P0 - Up * 70.f);
			}
			Sh->RigAimPt = Tp;
			Sh->FireCredit = 10.f;   // リグ: ロールを替えた直後でも最初の 1 発が出る（撃つ間隔の溜めを満たす = z1 で重砲が出なかった）
			Sh->RigSkillMask |= 16;
			Sh->RigSkillUntil = GetWorld()->GetTimeSeconds() + (Fd.IsValidIndex(3) ? FCString::Atof(*Fd[3]) : 0.05f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ %s: 撃つ機体 %s（役 %d）・的 %s（%.0f m）・%.2f 秒 押す"), *What, *Sh->GetName(), Sh->RoleIdx, *Tg, float(FVector::Dist(Tp, Sh->GetActorLocation())) / 100.f, Sh->RigSkillUntil - GetWorld()->GetTimeSeconds());
		}
	}
	if (What.StartsWith(TEXT("key:")))
	{
		// 技の抜けを埋める回（撮るリグ）: key:<q|e|f|alt>:<秒> = 自機の入力の欄を押すだけ（skill: と違い、置き直さない・再使用と EN を満たさない）= me: で置いた所のまま技を使う
		TArray<FString> Fk;
		What.ParseIntoArray(Fk, TEXT(":"), true);
		const FString Kk = Fk.IsValidIndex(1) ? Fk[1].ToLower() : FString(TEXT("alt"));
		Me->RigSkillMask = (Kk == TEXT("q")) ? 1 : (Kk == TEXT("e")) ? 2 : (Kk == TEXT("f")) ? 4 : 8;
		Me->RigSkillUntil = GetWorld()->GetTimeSeconds() + (Fk.IsValidIndex(2) ? FCString::Atof(*Fk[2]) : 0.30f);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ key: 鍵 %s・%.2f 秒 押す（置き直さない）"), *Kk, Me->RigSkillUntil - GetWorld()->GetTimeSeconds());
	}
	if (What.StartsWith(TEXT("landplan:")))
	{
		// 技の抜けを埋める回（撮るリグ）: 自機の着地の予定を味方の器へ（前 <m> m の床・2.5 秒）= G12 の見えの道（味方の器 → 床の輪）を通す。着地の規則は使わない
		const float Dm = FCString::Atof(*What.Mid(9));
		AXGearCCTeamState* Ts = AXGearCCTeamState::Get(GetWorld(), Me->Team);
		const AXGearCCGameState* GSl = AXGearCCGameState::Get(GetWorld());
		FCollisionObjectQueryParams ObjL;
		ObjL.AddObjectTypesToQuery(ECC_WorldStatic);
		FHitResult Hl;
		const FVector P0 = Me->GetActorLocation() + Fw * (Dm * M2Cm);
		if (Ts && GSl && GetWorld()->LineTraceSingleByObjectType(Hl, P0 + Up * 400.f, P0 - Up * 2000.f, ObjL, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCVfxLand), false)))
		{
			Ts->ServerLand(Me, FVector(Hl.ImpactPoint), GSl->Now() + 2.5f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ landplan: 自機の着地の予定 = 前 %.0f m の床（2.5 秒）"), Dm);
		}
		else { UE_LOG(LogTemp, Error, TEXT("[CC-VFX] 🔴 リグ landplan: 味方の器 %d・床 = 無い"), Ts ? 1 : 0); }
	}
	if (What.StartsWith(TEXT("aimpitch:")))
	{
		// 技の抜けを埋める回（撮るリグ）: 框のリグの狙いの上下（入力の欄を書くだけ = 前からの −3° と同じ道）
		Me->RigPitchDeg = FMath::Clamp(FCString::Atof(*What.Mid(9)), -80.f, 30.f);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ aimpitch: 狙いの上下 %.0f°"), Me->RigPitchDeg);
	}
	if (What.StartsWith(TEXT("breakwall:")))
	{
		// 技の抜けを埋める回（撮るリグ）: 在る壁の節 i を割る（壁の自分の口 = DamageNode・進んでいる間なら G22 の「外の節が落ちる」と同じ見えの道 = 節のビットが落ちる）
		const int32 Ni = FMath::Clamp(FCString::Atoi(*What.Mid(10)), 0, AXGearCCWall::NodeN - 1);
		int32 Nw = 0;
		for (TActorIterator<AXGearCCWall> It(GetWorld()); It; ++It)
		{
			bool bBroke = false;
			It->DamageNode(It->DebugBox(Ni), 1.0e6f, 1 - It->Team, bBroke);   // RI1 段 1d: 節 → 箱（新しい形は箱が 24 個 = 部品の並びの番号では引けない）
			if (bBroke) { ++Nw; }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ breakwall:%d: 割った壁 %d 枚"), Ni, Nw);
	}
	if (What == TEXT("breakwall"))
	{
		// P1 VFX 第 1 段: 在る結晶の壁の真ん中の節を割る（撮るリグ・節のビットを落とすだけ = 見えの側が割れたのを見つける道の確かめ）
		int32 Nw = 0;
		// 網の道具（N-1）: 節の欄はここで直に書かない = 壁の自分の口（DamageNode・サーバーだけ・相手のチームの弾として）で削る
		for (TActorIterator<AXGearCCWall> It(GetWorld()); It; ++It)
		{
			bool bBroke = false;
			It->DamageNode(It->DebugBox(AXGearCCWall::NodeN / 2), 1.0e6f, 1 - It->Team, bBroke);
			if (bBroke) { ++Nw; }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ breakwall: 真ん中の節を割った壁 %d 枚"), Nw);
	}
	if (What.StartsWith(TEXT("probe:")))
	{
		// P1 VFX 第 1 段（技術の下見）: 見本の効果を、自機の前の床と、カメラへ向いた縦の面に 1 つずつ
		FCollisionObjectQueryParams ObjP;
		ObjP.AddObjectTypesToQuery(ECC_WorldStatic);
		FHitResult Hp;
		const FVector P0 = Me->GetActorLocation() + Fw * 900.f;
		const FVector Fl = GetWorld()->LineTraceSingleByObjectType(Hp, P0 + Up * 300.f, P0 - Up * 900.f, ObjP, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCVfxProbe), false)) ? FVector(Hp.ImpactPoint) : (P0 - Up * 80.f);
		XGearCCFx2::Probe(GetWorld(), What.RightChop(6), Fl - Rt * 260.f, FVector::UpVector, Fl + Rt * 260.f + Up * 220.f, -Fw);
	}
	if (What.StartsWith(TEXT("png:"))) { FlowShot(*What.RightChop(4)); return; }   // Ric 2026-12-10: 台本から HUD 込みの枚を名前つきで撮る（試合中の HUD の部品の前と後）
	if (What.StartsWith(TEXT("skill:")))
	{
		// p252: スキルを起こす = 自機の入力の欄をリグが押す（製品の入力の道）。skill:<q|e|f|alt>[:<役 0〜4>[:<押す秒>]]
		//   起こす前に、再使用・奥の手・EN を満たす（リグだけ = 効果の枚を撮るため。規則の数は変えない）
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		const FString Kq = Fd.IsValidIndex(1) ? Fd[1].ToLower() : FString(TEXT("q"));
		if (Fd.IsValidIndex(2)) { const int32 Rr = FMath::Clamp(FCString::Atoi(*Fd[2]), 0, XGearCC::RoleCount() - 1); if (Rr != Me->RoleIdx) { Me->ApplyRole(Rr); } }
		{
			// p254: 状態ごとに自機を同じ所へ戻す（突進・飛行で動いたまま次の状態を撮ると、切 / 入 でカメラが違う）
			static TWeakObjectPtr<AXGearCCPawn> HomeOf;
			static FVector HomeLoc = FVector::ZeroVector;
			static FRotator HomeRot = FRotator::ZeroRotator;
			if (HomeOf.Get() != Me) { HomeOf = Me; HomeLoc = Me->GetActorLocation(); HomeRot = Me->GetActorRotation(); }
			else
			{
				const float MovedM = float(FVector::Dist(Me->GetActorLocation(), HomeLoc)) / 100.f;
				if (Me->Move) { Me->Move->StopNow(); }
				Me->SetActorLocationAndRotation(HomeLoc, HomeRot, false, nullptr, ETeleportType::TeleportPhysics);
				UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ skill: 自機を始めの所へ戻した（動いていた %.1f m）"), MovedM);
			}
		}
		Me->Sk = FXGearCCSkillState();
		Me->Sk.Ult = 100.f;
		Me->Sk.EN = 100.f;
		Me->RigSkillMask = (Kq == TEXT("q")) ? 1 : (Kq == TEXT("e")) ? 2 : (Kq == TEXT("f")) ? 4 : 8;
		Me->RigSkillUntil = GetWorld()->GetTimeSeconds() + (Fd.IsValidIndex(3) ? FCString::Atof(*Fd[3]) : 0.30f);
		// 技の抜けを埋める回（撮るリグ）: 5 つ目 = foe → 自機の技も相手の船体を狙って押す（麻痺のビームの円錐 12°・ドローンの円錐 15° = 撮る組の相手が外れた）。無ければ前どおり（機体の向き）
		Me->bRigAimSkill = Fd.IsValidIndex(4) && Fd[4] == TEXT("foe") && Foe != nullptr;
		if (Me->bRigAimSkill) { Me->RigAimPt = Foe->GetActorLocation() + FVector(0.f, 0.f, 20.f); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ skill: 鍵 %s・役 %d・%.2f 秒 押す（再使用・奥の手・EN を満たした）・狙い %s"), *Kq, Me->RoleIdx, Me->RigSkillUntil - GetWorld()->GetTimeSeconds(), Me->bRigAimSkill ? TEXT("相手") : TEXT("機体の向き"));
	}
	if (What.StartsWith(TEXT("foeskill:")) && Foe)
	{
		// 🔴 docs/78 §5t: リグの敵の機体にスキルを押させる（透明・バリアを敵の画面 = 自機の画面で撮る）。foeskill:<q|e|f|alt>[:<役 0〜4>[:<押す秒>]]・向き = 敵の機体の向き（place / foe: = 自機へ向いている）
		TArray<FString> Fd;
		What.ParseIntoArray(Fd, TEXT(":"), true);
		const FString Kq = Fd.IsValidIndex(1) ? Fd[1].ToLower() : FString(TEXT("alt"));
		if (Fd.IsValidIndex(2)) { const int32 Rr = FMath::Clamp(FCString::Atoi(*Fd[2]), 0, XGearCC::RoleCount() - 1); if (Rr != Foe->RoleIdx) { Foe->ApplyRole(Rr); if (Rules) { Rules->OnRoleChanged(Foe); } } }
		Foe->Sk.Ult = 100.f;
		Foe->Sk.EN = 100.f;
		Foe->Sk.CloakLockUntil = 0.f;
		Foe->Sk.bAltNeedRelease = false;
		Foe->RigAimPt = Me->GetActorLocation() - FVector(0.f, 0.f, 70.f); Foe->bRigAimSkill = true;   // 足元（狙いの線が床に当たる所へ落ちる技 = 自機の足元に落ちる）
		if (Fd.IsValidIndex(5)) { Foe->RigAimPt = Me->GetActorLocation() + Fw * (FCString::Atof(*Fd[4]) * M2Cm) + Rt * (FCString::Atof(*Fd[5]) * M2Cm); }   // 外しの回: foeskill:<鍵>:<役>:<秒>:<前 m>:<右 m> = 狙いを自機から見た所へ（突進を横から撮る・確認部屋 ②）
		// P1 VFX 第 2 段: 敵のダミーは自機を狙って使う（前 = 機体の向きのまま = 「照準の先に敵が居ない」）
		Foe->RigSkillMask = (Kq == TEXT("q")) ? 1 : (Kq == TEXT("e")) ? 2 : (Kq == TEXT("f")) ? 4 : 8;
		Foe->RigSkillUntil = GetWorld()->GetTimeSeconds() + (Fd.IsValidIndex(3) ? FCString::Atof(*Fd[3]) : 0.30f);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ foeskill: 敵 %s・鍵 %s・役 %d・%.2f 秒 押す"), *Foe->GetName(), *Kq, Foe->RoleIdx, Foe->RigSkillUntil - GetWorld()->GetTimeSeconds());
		}
		if (What.StartsWith(TEXT("allyskill:")) && Ally)
		{
			// 🔴 tune4 の 3 つ目の追記（右クリックの音の確かめ）: リグの味方の機体にスキルを押させる（回復される側 = 味方のサポートのリペアビームが自機へ）。allyskill:<q|e|f|alt>[:<役 0〜4>[:<押す秒>]]・狙い = 自機
			TArray<FString> Fa;
			What.ParseIntoArray(Fa, TEXT(":"), true);
			const FString Ka = Fa.IsValidIndex(1) ? Fa[1].ToLower() : FString(TEXT("alt"));
			if (Fa.IsValidIndex(2)) { const int32 Ra = FMath::Clamp(FCString::Atoi(*Fa[2]), 0, XGearCC::RoleCount() - 1); if (Ra != Ally->RoleIdx) { Ally->ApplyRole(Ra); if (Rules) { Rules->OnRoleChanged(Ally); } } }
			Ally->Sk.Ult = 100.f;
			Ally->Sk.EN = 100.f;
			Ally->RigAimPt = Me->GetActorLocation() + FVector(0.f, 0.f, 20.f); Ally->bRigAimSkill = true;
			if (Fa.IsValidIndex(5)) { Ally->RigAimPt = Me->GetActorLocation() + Fw * (FCString::Atof(*Fa[4]) * M2Cm) + Rt * (FCString::Atof(*Fa[5]) * M2Cm); }   // 外しの回: 狙いを自機から見た所へ（foeskill: と同じ）
			Ally->RigSkillMask = (Ka == TEXT("q")) ? 1 : (Ka == TEXT("e")) ? 2 : (Ka == TEXT("f")) ? 4 : 8;
			Ally->RigSkillUntil = GetWorld()->GetTimeSeconds() + (Fa.IsValidIndex(3) ? FCString::Atof(*Fa[3]) : 0.30f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ allyskill: 味方 %s・鍵 %s・役 %d・%.2f 秒 押す"), *Ally->GetName(), *Ka, Ally->RoleIdx, Ally->RigSkillUntil - GetWorld()->GetTimeSeconds());
	}
#endif
	if (!Rules) { UE_LOG(LogTemp, Error, TEXT("[CC-VFX] 🔴 リグ xgear.CCVfxDo: 規則が無い（xgear.CCMatch 1 と一緒に回す）= 倒す・起こすは効かない")); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ xgear.CCVfxDo %s ｜ 敵 %s（倒れている %d）・味方 %s（倒れている %d）・xgear.CCFxP1 %d"), *What,
	       Foe ? *Foe->GetName() : TEXT("無し"), Foe && Foe->bDead ? 1 : 0, Ally ? *Ally->GetName() : TEXT("無し"), Ally && Ally->bDead ? 1 : 0, XGearCCCfg::FxP1());
}

void AXGearCCGameMode::RunAbCmds(bool bA, int32 BState)
{
	GXGearCCFrameABSettleOnce = -1.f;   // docs/93 P1: 状態ごとの待ちは、その状態の命令が書く
	GXGearCCFrameBurst = 1; GXGearCCFrameBurstGap = 0; GXgBurstIdx = 0; GXgBurstWait = 0;
	// C-2N-B: B は || で複数の状態（A → B1 → B2 … → A2）。B の各状態の前に A を流す = 状態どうしが混ざらない（切り分けは 1 つずつ）
	TArray<FString> States;
	GXGearCCFrameABCmdB.ParseIntoArray(States, TEXT("||"), true);
	XGearAbRepeat(States);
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

// ════ 🔴 段 6: CORE CONQUEST の導線（docs/89 §5・§8）════
//   キーを読むのはここ（親の機械）。描くのは HUD（XGearCCFlow の段を読む）。規則は変えない（得点・時計・相）。
void AXGearCCGameMode::TickFlow(float Dt)
{
	using namespace XGearCCFlow;
	// 🔴 2026-11-24: 世界の描画の旗は段が Off でも見る。旗はビューポートの側 = マップを読み直しても残る。前の版はタイトルの 4（確認部屋）で
	//    止めたまま読み直し、部屋（段 Off）は下の return で戻す所へ届かず、世界が真っ黒だった（gate_flow_front7 の flow_0p_practice）
	if (UGameViewportClient* GV0 = GetWorld()->GetGameViewport())
	{
		const bool bOff0 = IsFrontMenu() && UXGearCCHudWidget::PartTex(FName(TEXT("TitleBG"))) != nullptr;
		if (GV0->bDisableWorldRendering != bOff0)
		{
			GV0->bDisableWorldRendering = bOff0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] 世界の描画 = %s（%s）"), bOff0 ? TEXT("止めた（背景 = 静止画）") : TEXT("戻した"), StageName(Stage()));
		}
	}
	if (Stage() == EStage::Off) { return; }
	FlowT += Dt;
	// 🔴 Ric 2026-11-25 の 4・7: 撮る口 7〜9 を導線の画面でも 1 回ずつ（xgear.CCShotMenus）。時間を止めて撮る = 台本の時計（FlowT）も止まる = 台本の押す時刻は撮った後
	if (GXGearCCShotMenus != 0 && ShotStep == 0 && GXGearCCShotPair >= 7 && GXGearCCShotPair <= 9 && FlowT >= 0.6f && GetNetMode() == NM_Standalone)
	{
		const EStage Sg = Stage();
		const int32 Bit = Sg == EStage::Result ? 1 : (Sg == EStage::Title ? 2 : (Sg == EStage::Setup ? 4 : (Sg == EStage::Settings ? 8 : (Sg == EStage::RoleSelect ? 16 : 0))));
		if ((GXGearCCShotMenus & Bit) != 0 && (ShotMenuDone & Bit) == 0)
		{
			static const TCHAR* Nm[5] = { TEXT("r_result"), TEXT("r_title"), TEXT("r_setup"), TEXT("r_settings"), TEXT("r_role") };
			ShotMenuDone |= Bit;
			ShotName = Nm[FMath::FloorLog2(uint32(Bit))]; ShotMode = GXGearCCShotPair; ShotStep = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 導線の画面で撮る口 %d を始める: %s"), ShotMode, *ShotName);
		}
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	auto Pressed = [&](const FKey& K) { return PC && PC->WasInputKeyJustPressed(K); };
	// 台本の実キー: 押した 0.15 秒後に離す
	if (FlowRigUpAt >= 0.f && FlowT >= FlowRigUpAt) { KeyInject(FlowRigKey, false); FlowRigUpAt = -1.f; }
	auto RigPress = [&](const FKey& K, const TCHAR* What)
	{
		KeyInject(K, true);
		FlowRigKey = K;
		FlowRigUpAt = FlowT + 0.15f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] %s で %s を実キーの口で押した"), StageName(Stage()), What);
	};
	const AXGearCCGameState* GSf = AXGearCCGameState::Get(GetWorld());
	// 🔴 Ric 2026-11-24（指示 9・軽さ）: 入口の画面（タイトル・試合の用意・設定）の間は世界を描かない = 背景はゲームの中で撮った静止画（絵が無ければ描いたまま）
	if (UGameViewportClient* GV = GetWorld()->GetGameViewport())
	{
		// （世界の描画の旗は上 = 段が Off でも見る所へ移した）
		// タイトルの間の重さ（1 回だけ・頭の 1 秒は捨てる・3 秒の平均）= 世界を描かない入口がどれだけ軽いか
		if (Stage() == EStage::Title && !bFrontMsLogged && FlowT >= 1.f)
		{
			FrontMsAcc += double(Dt) * 1000.0; ++FrontMsN;
			if (FlowT >= 4.f && FrontMsN > 0)
			{
				bFrontMsLogged = true;
				UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] タイトルの間の重さ: frame_ms %.2f（%d フレームの平均）・game_ms %.2f・render_ms %.2f・gpu_ms %.2f ｜ 世界の描画 %s"),
				       FrontMsAcc / FrontMsN, FrontMsN, FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(GGPUFrameTime),
				       GV->bDisableWorldRendering ? TEXT("止めている") : TEXT("描いている（背景の絵が無い）"));
			}
		}
	}
	// 🔴 段 6 ①: 左クリック（実キーの口）の瞬間のマウスの位置で、HUD が描いた枠に当てる。画面の無いランは台本の位置
	int32 Click = 0;
	if (IsMenu() && Pressed(EKeys::LeftMouseButton))
	{
		FVector2D M(-1.f, -1.f);
		FVector2D Rg;
		const bool bRig = TakeRigClick(Rg);
		float Mx = 0.f, My = 0.f;
		if (bRig) { M = Rg; }
		else if (PC && PC->GetMousePosition(Mx, My)) { M = FVector2D(Mx, My); }
		Click = (M.X >= 0.f) ? HitAt(M) : 0;
		FString What = TEXT("枠の外");
		if (Click >= 1 && Click <= 5) { What = FString::Printf(TEXT("カード %d（%s）"), Click, Roles[Click - 1].Name); }
		else if (Click >= 11 && Click <= 13) { What = FString::Printf(TEXT("リザルトの %d"), Click - 10); }
		else if (Click >= 21 && Click <= 33) { What = FString::Printf(TEXT("bot の強さ（%s %d）"), Click < 30 ? TEXT("味方") : TEXT("相手"), Click % 10 - 1); }
		else if (Click >= 41 && Click <= 44) { static const TCHAR* Tn[4] = { TEXT("プレイ"), TEXT("設定"), TEXT("終了"), TEXT("確認部屋") }; What = FString::Printf(TEXT("タイトルの %s"), Tn[Click - 41]); }
		else if (Click == 45 || Click == 46) { What = Click == 45 ? TEXT("試合の用意の 次へ") : TEXT("試合の用意の 戻る"); }
		else if (Click == 59) { What = TEXT("設定の 戻る（保存）"); }
		else if (Click >= 60) { What = FString::Printf(TEXT("設定の %s %s"), *XGearCCCfg::SettingsRowName((Click - 60) / 2), (Click % 2) ? TEXT("+") : TEXT("−")); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] クリック (%.0f, %.0f)%s → %s"), M.X, M.Y, bRig ? TEXT("（台本の位置）") : TEXT(""), *What);
	}
	// bot の強さ（味方 = Z か枠 21〜23 / 相手 = X か枠 31〜33）。選ぶたびに設定へ残す。当てるのは試合の始め（StartFlowMatch）
	//   🔴 Ric 2026-11-24: 入口が CC のタイトルなら「試合の用意」の画面で選ぶ / 前の入口（xgear.CCFront 0）ならロール選択の画面で選ぶ
	auto BotLevelInput = [&](int32 ClickNow)
	{
		XGearCCFlow::SetBotLevelForced(UXGearCCBots::CvarLevel(0), UXGearCCBots::CvarLevel(1));   // 監査 β P0 L-3: 試しの口が効いている間は HUD がそれを出す
		FXGearSettings& St = XGearSettings();
		int32 Ally = FMath::Clamp(St.BotLevelAlly, 0, 2), Foe = FMath::Clamp(St.BotLevelFoe, 0, 2);
		if (ClickNow >= 21 && ClickNow <= 23) { Ally = ClickNow - 21; }
		if (ClickNow >= 31 && ClickNow <= 33) { Foe = ClickNow - 31; }
		if (Pressed(EKeys::Z)) { Ally = (Ally + 1) % 3; }
		if (Pressed(EKeys::X)) { Foe = (Foe + 1) % 3; }
		if (Ally != St.BotLevelAlly || Foe != St.BotLevelFoe)
		{
			static const TCHAR* Ln[3] = { TEXT("弱い"), TEXT("普通"), TEXT("強い") };
			St.BotLevelAlly = Ally; St.BotLevelFoe = Foe;
			XGearSaveSettings();
			XGearCCSound::Play(XGearCCSound::EId::UiTick, 1.f, nullptr, XGearCCSound::FOld::As(XGearCCSound::EId::Confirm));   // β 音: 値を変える（前 = 決定）
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] bot の強さを選んだ: 味方 %d（%s）・相手 %d（%s）= 設定へ残した（%s の画面）"), Ally, Ln[Ally], Foe, Ln[Foe], StageName(Stage()));
		}
		if (GXGearCCFlowRigBot == 1 && GXGearCCFlowRig != 0 && !bFlowRigRoleDone && KeptRole() < 0 && XGearSettingsAutoRun())   // 監査 β P0 L-7: 自動のランだけ（Ric の設定を書き換えない）
		{
			// 台本: 1.2 秒 = X（相手 → 強い）・1.5 秒 = Z（味方 → 強い）・1.8 秒 = Z（味方 → 弱い）
			if (FlowRigBotStep == 0 && FlowT >= 1.2f) { FlowRigBotStep = 1; RigPress(EKeys::X, TEXT("X（相手の bot の強さ）")); }
			else if (FlowRigBotStep == 1 && FlowT >= 1.5f) { FlowRigBotStep = 2; RigPress(EKeys::Z, TEXT("Z（味方の bot の強さ・1 回目）")); }
			else if (FlowRigBotStep == 2 && FlowT >= 1.8f) { FlowRigBotStep = 3; RigPress(EKeys::Z, TEXT("Z（味方の bot の強さ・2 回目）")); }
			else if (FlowRigBotStep == 3 && FlowT >= 1.95f) { FlowRigBotStep = 4; FlowShot(TEXT("flow_1b_botlevel")); }
		}
	};
	switch (Stage())
	{
	// ════ 🔴 Ric 2026-11-24（指示 9）: CC の入口 = タイトル → 試合の用意 → ロール選択（xgear.CCFront 1）════
	case EStage::Title:
	{
		// プレイ = Enter / 1 / 枠 41 ・ 設定 = 2 / 枠 42 ・ 終了 = 3 / 枠 43 ・ 確認部屋 = 4 / 枠 44（開発の版だけ = 配る版〔Shipping〕には出さない）
		if (GXGearCCFlowRig != 0 && FlowT >= 1.2f && (FlowShotMask & 32) == 0) { FlowShotMask |= 32; FlowShot(GXGearCCFlowRigLooped ? TEXT("flow_6_title_back") : TEXT("flow_0_title")); }
		if (GXGearCCFlowRig != 0 && GXGearCCFlowRigLooped && !bFlowRigTitleDone && FlowT >= 2.f)
		{
			if (GXGearCCFlowRigLoopN + 1 < GXGearCCFlowRigLoops)
			{
				++GXGearCCFlowRigLoopN; GXGearCCFlowRigLooped = false;
				UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] タイトルへ戻った = %d 巡目へ（もう 1 試合 = 世界を読み直した後の試合・xgear.CCFlowRigLoops %d）"), GXGearCCFlowRigLoopN + 1, GXGearCCFlowRigLoops);
			}
			else if (GXGearCCFlowRigLoops > 1)
			{
				bFlowRigTitleDone = true;
				UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] タイトルへ戻った = 台本は %d 巡で終わり（もう押さない）"), GXGearCCFlowRigLoops);
			}
			else
			{
			bFlowRigTitleDone = true;
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] タイトルへ戻った = 台本は 1 巡で終わり（もう押さない）"));
			}
		}
		// 🔴 2026-11-24 台本の寄り道: 最初のタイトルで 4（確認部屋）。部屋で Esc → 戻ったタイトル（GameMode は作り直し）で下の設定・プレイへ続ける
		if (GXGearCCFlowRig != 0 && GXGearCCFlowRigPrac != 0 && GXGearCCFlowRigPracStep == 0 && !GXGearCCFlowRigLooped && !bFlowRigTitleDone && FlowT >= 2.f && FlowRigUpAt < 0.f)
		{
			GXGearCCFlowRigPracStep = 1;
			bFlowRigTitleDone = true;   // このタイトルでは他を押さない
			RigPress(EKeys::Four, TEXT("4（確認部屋）"));
		}
		if (GXGearCCFlowRigPracStep == 2) { GXGearCCFlowRigPracStep = 3; UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 確認部屋から CC のタイトルへ戻った = 台本を続ける")); }
		if (GXGearCCFlowRig != 0 && !GXGearCCFlowRigLooped && !bFlowRigTitleDone && FlowT >= 2.f && FlowRigUpAt < 0.f && (GXGearCCFlowRigPrac == 0 || GXGearCCFlowRigPracStep >= 3))
		{
			// 🔴 1 回に 1 つ（押したキーが離れるまで次を押さない = 前の版は 2 と Enter を続けて押し、設定が Enter で閉じた）。設定から戻ると下で武装し直す
			bFlowRigTitleDone = true;
			if (GXGearCCFlowRigSet != 0 && !bFlowRigSetDone && GXGearCCFlowRigLoopN == 0) { bFlowRigSetDone = true; RigPress(EKeys::Two, TEXT("2（設定）")); }   // 台本: 先に設定を通ってからプレイ
			else { RigPress(EKeys::Enter, TEXT("Enter（プレイ）")); }
		}
		const bool bDev = !UE_BUILD_SHIPPING;
		if (Pressed(EKeys::Enter) || Pressed(EKeys::One) || Click == 41) { XGearCCSound::Play(XGearCCSound::EId::Confirm); GoFlowStage(int32(EStage::Setup), TEXT("タイトルの プレイ")); }
		else if (Pressed(EKeys::Two) || Click == 42) { XGearCCSound::Play(XGearCCSound::EId::Confirm); GoFlowStage(int32(EStage::Settings), TEXT("タイトルの 設定")); }
		else if (Pressed(EKeys::Three) || Click == 43)
		{
			XGearCCSound::Play(XGearCCSound::EId::Confirm);
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] タイトルの 終了 = ゲームを閉じる"));
			if (PC) { UKismetSystemLibrary::QuitGame(GetWorld(), PC, EQuitPreference::Quit, false); }
		}
		else if (bDev && (Pressed(EKeys::Four) || Click == 44)) { XGearCCSound::Play(XGearCCSound::EId::Confirm); ReloadCC(true, TEXT("タイトルの 確認部屋（開発の版）")); }
		break;
	}
	case EStage::Setup:
	{
		// 試合の用意 = 味方と相手の bot の強さ（Z・X・枠 21〜23・31〜33）→ 次へ（Enter / 枠 45）= ロール選択 / 戻る（Esc / 枠 46）= タイトル
		BotLevelInput(Click);
		if (GXGearCCFlowRig != 0 && FlowT >= 2.1f && (FlowShotMask & 64) == 0) { FlowShotMask |= 64; FlowShot(TEXT("flow_0b_setup")); }
		if (GXGearCCFlowRig != 0 && !bFlowRigSetupDone && FlowT >= 2.4f) { bFlowRigSetupDone = true; RigPress(EKeys::Enter, TEXT("Enter（次へ = ロール選択）")); }
		if (Pressed(EKeys::Enter) || Click == 45) { XGearCCSound::Play(XGearCCSound::EId::Confirm); GoFlowStage(int32(EStage::RoleSelect), TEXT("試合の用意の 次へ")); }
		else if (Pressed(EKeys::Escape) || Click == 46) { XGearCCSound::Play(XGearCCSound::EId::UiBack, 1.f, nullptr, XGearCCSound::FOld::As(XGearCCSound::EId::Confirm, 0.6f)); GoFlowStage(int32(EStage::Title), TEXT("試合の用意の 戻る")); }
		break;
	}
	case EStage::Settings:
	{
		// 設定 = 行ごとに −（枠 60 + 行 × 2）/ +（枠 61 + 行 × 2）・戻る（Esc / Enter / 枠 59）= 保存してタイトルへ
		const int32 NRow = XGearCCCfg::SettingsRowCount();
		if (Click >= 60 && Click < 60 + 2 * NRow)
		{
			const int32 Row = (Click - 60) / 2, Dir = (Click % 2) ? +1 : -1;
			const FString Before = XGearCCCfg::SettingsRowValue(Row);
			XGearCCCfg::SettingsRowStep(Row, Dir);
			XGearCCSound::Play(XGearCCSound::EId::UiTick, 1.f, nullptr, XGearCCSound::FOld::As(XGearCCSound::EId::Confirm, 0.5f));   // β 音: 値を変える（前 = 決定 × 0.5）
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] 設定: %s %s → %s"), *XGearCCCfg::SettingsRowName(Row), *Before, *XGearCCCfg::SettingsRowValue(Row));
		}
		if (GXGearCCFlowRig != 0 && FlowT >= 0.8f && (FlowShotMask & 128) == 0) { FlowShotMask |= 128; FlowShot(TEXT("flow_0c_settings")); }
		if (GXGearCCFlowRig != 0 && !bFlowRigSetClick && FlowT >= 1.2f)
		{
			// 台本: 照準の感度（行 0）の + を実クリック（位置は台本・押すのは実キーの口）
			FVector2D C;
			if (HitCenter(61, C)) { bFlowRigSetClick = true; SetRigClick(C); RigPress(EKeys::LeftMouseButton, *FString::Printf(TEXT("クリック（設定の 照準の感度 + の中心 (%.0f, %.0f)）"), C.X, C.Y)); }
		}
		if (GXGearCCFlowRig != 0 && bFlowRigSetClick && !bFlowRigSetEsc && FlowT >= 1.8f && FlowRigUpAt < 0.f) { bFlowRigSetEsc = true; RigPress(EKeys::Escape, TEXT("Esc（設定を出る = 保存）")); }
		if (Pressed(EKeys::Escape) || Pressed(EKeys::Enter) || Click == 59)
		{
			XGearSaveSettings();
			XGearCCSound::Play(XGearCCSound::EId::UiBack, 1.f, nullptr, XGearCCSound::FOld::As(XGearCCSound::EId::Confirm, 0.6f));   // β 音: 戻る（前 = 決定 × 0.6）
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] 設定を出た = 保存した（%s）"), XGearSettingsAutoRun() ? TEXT("自動のラン = 保存のファイルは書かない") : TEXT("保存のファイルへ"));
			bFlowRigTitleDone = false;   // 台本: タイトルへ戻ったら次（プレイ）を押せるように
			GoFlowStage(int32(EStage::Title), TEXT("設定の 戻る"));
		}
		break;
	}
	case EStage::RoleSelect:
	{
		if (XGearCCCfg::Meet() != 0)   // 🔴 HUD4 段 D: 作戦会議（前のロール選択を置き換える）
		{
			if (GXGearCCFlowRig != 0 && FlowT >= 1.f && (FlowShotMask & 1) == 0) { FlowShotMask |= 1; FlowShot(TEXT("flow_1_role")); }
			if (GXGearCCFlowRig != 0 && GXGearCCMeetRig == 0 && !bFlowRigRoleDone && FlowT >= 2.f)
			{
				// 台本: 札のクリック（前の数字キーと同じロール = 3 → サポート / 2・4 → オペレーター / ほか → ジャマー）→ 1 秒後に Space（準備完了 = 残り 5 秒）
				const int32 Cd = GXGearCCFlowRig == 3 ? 3 : ((GXGearCCFlowRig == 2 || GXGearCCFlowRig == 4) ? 4 : 5);
				FVector2D Cc;
				if (HitCenter(Cd, Cc)) { bFlowRigRoleDone = true; SetRigClick(Cc); RigPress(EKeys::LeftMouseButton, *FString::Printf(TEXT("クリック（作戦会議の札 %d の中心 (%.0f, %.0f)）"), Cd, Cc.X, Cc.Y)); }
			}
			if (GXGearCCFlowRig != 0 && GXGearCCMeetRig == 0 && bFlowRigRoleDone && !bFlowRigReadyDone && FlowT >= 3.f) { bFlowRigReadyDone = true; RigPress(EKeys::SpaceBar, TEXT("Space（準備完了）")); }
			TickMeet(Dt, Click);
			break;
		}
		int32 R = (Click >= 1 && Click <= 5) ? Click - 1 : -1;
		static const FKey RK[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five };
		for (int32 i = 0; i < 5; ++i) { if (Pressed(RK[i])) { R = i; } }
		if (R < 0 && KeptRole() >= 0 && FlowT >= 0.5f) { R = KeptRole(); }   // もう一度 = 同じロール（選択の画面は一瞬だけ）
		// 🔴 docs/93 P0-3: bot の強さ = 前の入口（xgear.CCFront 0）だけロール選択の画面で選ぶ（CC の入口では「試合の用意」の画面）
		if (!Front()) { BotLevelInput(Click); }
		if (GXGearCCFlowRig != 0 && FlowT >= 1.f && (FlowShotMask & 1) == 0) { FlowShotMask |= 1; FlowShot(TEXT("flow_1_role")); }
		if (R < 0 && GXGearCCFlowRig == 4 && !bFlowRigRoleDone && FlowT >= 2.f)
		{
			// 🔴 段 6 ① の台本: 4 枚目（オペレーター）のカードの中心をクリック（位置は台本・押すのは実キーの口）
			FVector2D C;
			if (HitCenter(4, C)) { bFlowRigRoleDone = true; SetRigClick(C); RigPress(EKeys::LeftMouseButton, *FString::Printf(TEXT("クリック（カード 4 の中心 (%.0f, %.0f)）"), C.X, C.Y)); }
		}
		if (R < 0 && GXGearCCFlowRig != 0 && GXGearCCFlowRig != 4 && !bFlowRigRoleDone && FlowT >= 2.f) { bFlowRigRoleDone = true; RigPress(GXGearCCFlowRig == 3 ? EKeys::Three : (GXGearCCFlowRig == 2 ? EKeys::Four : EKeys::Five), GXGearCCFlowRig == 3 ? TEXT("3（サポート = 監査 C-1 の台本）") : (GXGearCCFlowRig == 2 ? TEXT("4（オペレーター = 味方の bot が譲る）") : TEXT("5（ジャマー）"))); }
		if (R >= 0) { XGearCCSound::Play(XGearCCSound::EId::Confirm); StartFlowMatch(R); }
		else if (Pressed(EKeys::Escape))
		{
			if (Front()) { XGearCCSound::Play(XGearCCSound::EId::UiBack, 1.f, nullptr, XGearCCSound::FOld::As(XGearCCSound::EId::Confirm, 0.6f)); GoFlowStage(int32(EStage::Setup), TEXT("ロール選択の Esc（試合の用意へ戻る）")); }   // 2026-11-24: 一段戻る
			else { LeaveFlowToTitle(TEXT("ロール選択の Esc")); }
		}
		break;
	}
	case EStage::Live:
		if (GXGearCCFlowRig != 0 && GSf && GSf->Phase == EXGearCCPhase::PreMatch && (FlowShotMask & 2) == 0 && FlowT >= 1.5f) { FlowShotMask |= 2; FlowShot(TEXT("flow_2_count")); }
		if (GXGearCCFlowRig != 0 && GSf && GSf->Phase == EXGearCCPhase::Playing && (FlowShotMask & 4) == 0 && GSf->Elapsed() >= 3.f) { FlowShotMask |= 4; FlowShot(TEXT("flow_3_match")); }
		if (GXGearCCFlowRig == 3 && GSf && GSf->Phase == EXGearCCPhase::Playing)
		{
			// 🔴 監査 段 6 C-1 の台本: 相手の居ない所で E（スタンビーム）を 3 秒押し続ける = 「使った」が 1 回だけか
			const float E3 = GSf->Elapsed();
			if (!bFlowRigFire && E3 >= 4.f) { bFlowRigFire = true; KeyInject(EKeys::E, true); UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 試合で E を押し続ける（相手の居ない所・3 秒）")); }
			if (bFlowRigFire && !bFlowRigFireUp && E3 >= 7.f) { bFlowRigFireUp = true; KeyInject(EKeys::E, false); UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] E を離した")); }
		}
		else if (GXGearCCFlowRig != 0 && GSf && GSf->Phase == EXGearCCPhase::Playing)
		{
			const float E = GSf->Elapsed();
			if (!bFlowRigFire && E >= 4.f) { bFlowRigFire = true; KeyInject(EKeys::LeftMouseButton, true); UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 試合で左クリックを押した（自機の弾の音）")); }
			if (bFlowRigFire && !bFlowRigFireUp && E >= 5.5f) { bFlowRigFireUp = true; KeyInject(EKeys::LeftMouseButton, false); UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 左クリックを離した")); }
			if (!bFlowRigQ && E >= 6.f) { bFlowRigQ = true; RigPress(EKeys::Q, TEXT("Q（スキル）")); }
			if (!bFlowRigTab && E >= 8.f) { bFlowRigTab = true; KeyInject(EKeys::Tab, true); UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 試合で Tab を押した（得点表）")); }
			if (bFlowRigTab && (FlowShotMask & 16) == 0 && E >= 8.6f) { FlowShotMask |= 16; FlowShot(TEXT("flow_5_tab")); }
			if (bFlowRigTab && !bFlowRigTabUp && E >= 9.f) { bFlowRigTabUp = true; KeyInject(EKeys::Tab, false); }
		}
		// P1 VFX 第 3 段: 決着の見せ場の間（手元の導線だけ・サーバーの相には触らない）。xgear.CCFxSet ≥ 3 の間だけ xgear.CCEndHoldSec 秒 待ってからリザルトへ
		{   // 🔴 HUD4b 段 G 直し 1: case の中の宣言 = 括弧で囲む（後ろの case へ跳ぶ時に初期化を飛ばさない）
		const bool bVicHold = GSf && XGearCCCfg::H4Victory() != 0 && XGearCCCfg::Hud4() != 0 && GSf->Winner == PlayerTeam;   // 🔴 HUD4b 段 G3: 勝ち = 題字が畳まれてからリザルトへ
		const float EndHoldS = bVicHold ? FMath::Max(GXGearCCEndHoldSec, XGearCCCfg::H4VicHold()) : GXGearCCEndHoldSec;
		if (GSf && GSf->Phase == EXGearCCPhase::Ended && ((!bVicHold && !XGearCCFx2::On(GetWorld(), 3)) || GSf->EndedTime < 0.f || GSf->Now() - GSf->EndedTime >= FMath::Clamp(EndHoldS, 0.f, 6.f)))   // 上下の歯止め（大きい値でリザルトへ移らなくならない）
		{
			FlowT = 0.f;
			SetStage(EStage::Result, TEXT("試合が終わった"));
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] リザルト: 勝ち %d（%s）・点 A %.0f / B %.0f・点の推移 %d 点"), int32(GSf->Winner), GSf->Winner == PlayerTeam ? TEXT("自分のチーム") : TEXT("相手 / 引き分け"),
			       GSf->ScoreA, GSf->ScoreB, GSf->ScoreHistA.Num());
			break;
		}
		}
		if (LeaveConfirm())
		{
			if (Pressed(EKeys::Enter)) { XGearCCSound::Play(XGearCCSound::EId::Confirm); LeaveFlowToTitle(TEXT("試合の途中で抜けた")); }
			else if (Pressed(EKeys::Escape)) { SetLeaveConfirm(false); UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] 抜けるのをやめた（試合を続ける）")); }
		}
		else if (Pressed(EKeys::Escape) && !XGearCCCfg::StoreOpen() && !XGearCCCfg::StoreEscEaten()) { XGearCCSound::Play(XGearCCSound::EId::UiOpen, 1.f, nullptr, XGearCCSound::FOld::As(XGearCCSound::EId::Confirm, 0.6f)); SetLeaveConfirm(true); UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] 試合の途中の Esc =「タイトルへ戻る？」を出した")); }
		break;
	case EStage::Result:
	{
		if (GXGearCCFlowRig != 0 && (FlowShotMask & 8) == 0 && FlowT >= 1.5f) { FlowShotMask |= 8; FlowShot(TEXT("flow_4_result")); }
		if (GXGearCCFlowRig == 4 && !bFlowRigResultDone && FlowT >= 3.f)
		{
			FVector2D C;
			if (HitCenter(13, C)) { bFlowRigResultDone = true; GXGearCCFlowRigLooped = true; SetRigClick(C); RigPress(EKeys::LeftMouseButton, *FString::Printf(TEXT("3（タイトルへ）の枠をクリック（中心 (%.0f, %.0f)）"), C.X, C.Y)); }
		}
		if (GXGearCCFlowRig != 0 && GXGearCCFlowRig != 4 && !bFlowRigResultDone && FlowT >= 3.f) { bFlowRigResultDone = true; GXGearCCFlowRigLooped = true; RigPress(EKeys::Three, TEXT("3（タイトルへ）")); }
		const AXGearCCPawn* Me = PlayerPawn();
		if (Pressed(EKeys::One) || Click == 11)
		{
			SetKeptRole(Me ? Me->RoleIdx : -1);
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] リザルトの 1 = もう一度（同じロール %d）"), Me ? Me->RoleIdx : -1);
			XGearCCSound::Play(XGearCCSound::EId::Confirm);
			if (ShellActor) { ShellActor->RequestCCMatch(TEXT("リザルトの もう一度")); }
		}
		else if (Pressed(EKeys::Two) || Click == 12)
		{
			SetKeptRole(-1);
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] リザルトの 2 = ロールを変えて"));
			XGearCCSound::Play(XGearCCSound::EId::Confirm);
			if (ShellActor) { ShellActor->RequestCCMatch(TEXT("リザルトの ロールを変えて")); }
		}
		else if (Pressed(EKeys::Three) || Pressed(EKeys::Escape) || Click == 13) { XGearCCSound::Play(XGearCCSound::EId::Confirm); LeaveFlowToTitle(TEXT("リザルトの タイトルへ")); }
		break;
	}
	default: break;
	}
}

// 🔴 2026-11-25（監査役の弱い所 ②・③）: 撮るリグが置く cvar の控えと戻し
void AXGearCCGameMode::ShotApply(const FString& Kv)
{
	TArray<FString> Parts;
	Kv.ParseIntoArray(Parts, TEXT(";"), true);
	for (const FString& Pt : Parts)
	{
		FString N, V;
		if (!Pt.Split(TEXT("="), &N, &V)) { continue; }
				const bool bAllowN = XGearCCProbe::ShotCvarAllowed(N);   // 開発の版でも記録する（S の行）= 空走りで表の外が見える。置くのを止めるのは製品の版だけ
		(void)bAllowN;
#if UE_BUILD_SHIPPING
		if (!bAllowN) { continue; }   // 🔴 PKG1（網の監査 破-1 と同じ形の道）: 製品の版 = 許可表の口だけ（表の外は置かずに probe.txt に「退けた」）。計器の無い版 = 全部退ける
		#endif
		IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(*N);
		if (!Cv) { UE_LOG(LogTemp, Error, TEXT("[CC-FLOW-RIG] 🔴 撮る口 %d: cvar が無い %s"), ShotMode, *N); continue; }
		ShotSavedName.Add(N); ShotSavedVal.Add(Cv->GetString()); ShotSavedBy.Add(uint32(Cv->GetFlags()) & uint32(ECVF_SetByMask));
		Cv->Set(*V, ECVF_SetByConsole);
	}
}
void AXGearCCGameMode::ShotRestore()
{
	for (int32 i = ShotSavedName.Num() - 1; i >= 0; --i)
	{
		IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(*ShotSavedName[i]);
		if (!Cv) { continue; }
		const uint32 By = ShotSavedBy[i];
		if (By == uint32(ECVF_SetByConsole)) { Cv->Set(*ShotSavedVal[i], ECVF_SetByConsole); }   // 元も Console = 同じ優先度で値だけ戻す
		else
		{
			Cv->Unset(ECVF_SetByConsole);   // 🔴 ③ Console の層を外す = 元の層（既定・ini など）の値と優先度に戻る（前 = Console で置き戻して優先度が上がったまま残った）
			if (Cv->GetString() != ShotSavedVal[i])
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 戻し: %s は Console の層を外すと %s（控え %s）= 控えの値を元の優先度で置き直す"), *ShotSavedName[i], *Cv->GetString(), *ShotSavedVal[i]);
				Cv->Set(*ShotSavedVal[i], EConsoleVariableFlags(By));
			}
		}
	}
	ShotSavedName.Reset(); ShotSavedVal.Reset(); ShotSavedBy.Reset();
}
void AXGearCCGameMode::EndPlay(const EEndPlayReason::Type Reason)
{
	if (ShotStep > 0 || ShotSavedName.Num() > 0 || bShotFrozen)
	{
		const int32 N = ShotSavedName.Num();
		ShotRestore();
		if (bShotFrozen) { UGameplayStatics::SetGlobalTimeDilation(this, FMath::Max(0.0001f, ShotPrevDil)); bShotFrozen = false; }
		if (ShotMode >= 7) { UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 撮る口 %d の途中で GameMode が終わった（%s）= 控えた cvar %d 個と時間を戻した"), ShotMode, *ShotName, N); }
		else { UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 撮る口 %d の途中で GameMode が終わった（%s）= 1〜6 は前の作り（控えは静的）= EndPlay では戻していない"), ShotMode, *ShotName); }
		ShotStep = 0;
	}
	Super::EndPlay(Reason);
}

void AXGearCCGameMode::FlowShot(const TCHAR* Name)
{
	AXGearCCHUD::RequestAreaLog(Name);   // 🔴 β P2（§5v-2）: この枚のフレームの UI の面積を名前つきで記録
	const FString File = FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/XGearAuto/%s.png"), Name);
	FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/true, /*bAddFilenameSuffix=*/false);
	UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] 枚 %s（HUD 込み）"), *File);
}

void AXGearCCGameMode::StartFlowMatch(int32 R)
{
	R = FMath::Clamp(R, 0, RoleCount() - 1);
	// 🔴 ロールは 1 チームで被らない・人が優先（docs/89 §5・§13.1）: 選んだロールを持つ味方の bot は、自機の出撃点の役（既定 = アサルト）へ譲る
	const int32 HumanDefault = 0;
	FString Yield = TEXT("なし");
	if (R != HumanDefault)
	{
		for (AXGearCCPawn* D : Dummies)
		{
			if (D && D->Team == PlayerTeam && D->RoleIdx == R)
			{
				D->RoleIdx = HumanDefault;
				D->GearKey = GearKeyForRole(HumanDefault);
				D->ApplyGear(D->GearKey);
				D->ApplyRole(HumanDefault);
				D->ApplyTeamLook();
				Yield = FString::Printf(TEXT("%s（%s → %s）"), *D->NameTag, Roles[R].Name, Roles[HumanDefault].Name);
			}
		}
	}
	// 🔴 docs/93 P0-3: ロール選択の画面で選んだ bot の強さを、手元のチームから見た味方 / 相手 → チーム A / B へ写す（bot を回す役が始まる前）
	{
		const FXGearSettings& St = XGearSettings();
		const int32 Ally = FMath::Clamp(St.BotLevelAlly, 0, 2), Foe = FMath::Clamp(St.BotLevelFoe, 0, 2);
		UXGearCCBots::SetFlowLevels(PlayerTeam == 0 ? Ally : Foe, PlayerTeam == 0 ? Foe : Ally);
		UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] bot の強さ = 味方 %d・相手 %d（%s の画面）→ チーム A %d / B %d（手元のチーム %d・試しの口 xgear.CCBotLevelA / B が ≥ 0 ならそちら）"),
		       Ally, Foe, XGearCCFlow::Front() ? TEXT("試合の用意") : TEXT("ロール選択"), UXGearCCBots::LevelFor(0), UXGearCCBots::LevelFor(1), PlayerTeam);
	}
	GXGearCCRole = R;
	LastRole = R;   // 下の配り直しの口を二度通さない（ここで当てる = 規則が始まる前に HP の上限が役に合う）
	if (AXGearCCPawn* Me = PlayerPawn()) { Me->Configure(PlayerTeam, R, GearKeyForRole(R)); }
	CCSetCvarInt(TEXT("xgear.CCMatch"), 1);
	XGearCCFlow::SetFlowSetMatch(true);
	XGearCCFlow::SetKeptRole(-1);
	XGearCCFlow::SetStage(XGearCCFlow::EStage::Live, TEXT("ロールを選んだ"));
	int32 Dup = 0;
	TSet<int32> Seen;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Team == PlayerTeam && !It->bIsDecoy) { if (Seen.Contains(It->RoleIdx)) { ++Dup; } Seen.Add(It->RoleIdx); } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] ロール = %s ｜ 譲った味方の bot = %s ｜ 自分のチームのロールの重なり %d ｜ 秒読みの後に試合"), Roles[R].Name, *Yield, Dup);
}

void AXGearCCGameMode::LeaveFlowToTitle(const TCHAR* Why)
{
	XGearCCFlow::SetKeptRole(-1);
	UXGearCCBots::SetFlowLevels(-1, -1);   // docs/93 P0-3: 導線を出たら画面の選びを外す（次の導線の試合でまた当てる）
	XGearCCFlow::SetStage(XGearCCFlow::EStage::Off, Why);
	CCSetCvarInt(TEXT("xgear.CCMatch"), 0);
	XGearCCFlow::SetFlowSetMatch(false);
	UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] タイトルへ（%s）"), Why);
	// 🔴 Ric 2026-11-24（指示 7・9）: CC の入口なら CC のマップを読み直して CC のタイトルへ（PRISMFALL の正典のマップ XGear_F2 へは行かない）
	//    🔴 監査 2 巡目 B（N-15）: 「CC の入口」= このプロセスで CC のタイトルを出した（XGearShellCCFrontSession）。PRISMFALL の入口から来た試合は前の道のまま
	if (XGearCCFlow::Front() && XGearShellCCFrontSession()) { ReloadCC(false, Why); return; }
	if (ShellActor) { ShellActor->RequestToCanonTitle(Why); }
}

void AXGearCCGameMode::GoFlowStage(int32 StageIdx, const TCHAR* Why)
{
	// 台本の押したままのキーを先に離す（段の時計を 0 へ戻すと、離す時刻が次の段の時計で読まれて押したままになる）
	if (FlowRigUpAt >= 0.f) { KeyInject(FlowRigKey, false); FlowRigUpAt = -1.f; }
	FlowT = 0.f;
	XGearCCFlow::SetStage(XGearCCFlow::EStage(StageIdx), Why);
}

void AXGearCCGameMode::ReloadCC(bool bPractice, const TCHAR* Why)
{
	// 今の CC のマップ（登録簿 stages.txt の行）を CC の GameMode で読み直す。到着 = タイトル（xgear.CCFront 1）/ 確認部屋（bPractice = 保留の鍵を置く）
	const FString MapShort = CCMapShort(GetWorld());
	const FXGearStageRow* Rw = XGearStages().FindByPredicate([&](const FXGearStageRow& Q) { return FPaths::GetBaseFilename(Q.Path) == MapShort; });
	if (!Rw || !FPackageName::DoesPackageExist(Rw->Path))
	{
		UE_LOG(LogTemp, Error, TEXT("[CC-FLOW] 🔴 登録簿に %s の行が無い・またはマップが無い = 読み直さない（%s）"), *MapShort, Why);
		return;
	}
	if (FlowRigUpAt >= 0.f) { KeyInject(FlowRigKey, false); FlowRigUpAt = -1.f; }
	if (bPractice) { XGearShellSetPendingStage(Rw->Key, true); }
	const FString GameOpt = Rw->Game.IsEmpty() ? FString(TEXT("game=/Script/XGear5.XGearCCGameMode")) : FString::Printf(TEXT("game=%s"), *Rw->Game);
	UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] %s → レベル再読込（%s ?%s）→ 到着 = %s"), Why, *Rw->Path, *GameOpt, bPractice ? TEXT("確認部屋") : TEXT("CC のタイトル"));
	UGameplayStatics::OpenLevel(GetWorld(), FName(*Rw->Path), true, GameOpt);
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
				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] G（仮・tune8 = H は視点の切り替えへ）落とし口の練習: %s の手前（葉の車線・コアから 40m・台へ向く）へ置いた = (%.1f, %.1f) 高さ %.2fm ｜ 可動橋 = 倒れた姿"),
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
	// 🔴 C-4H 段 3: 落とし口の練習（橋を倒し、次の落とし口の手前の葉の車線へ置く・押すたびに次の口）。🔴 tune8（Ric 2026-12-12 00:34「H で視点を切り替え」）: キー = H → G（仮）
	static const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::R,
	                             EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero, EKeys::T, EKeys::Y, EKeys::U, EKeys::G };
	for (int32 i = 0; i < UE_ARRAY_COUNT(Keys); ++i)
	{
		const bool bDown = PC->IsInputKeyDown(Keys[i]);
		const bool bEdge = bDown && !bKeyLatch[i];
		bKeyLatch[i] = bDown;
		if (!bEdge) { continue; }
		if (!XGearCCCfg::StoreKeysOff() && XGearCCCfg::StoreKeysPractice() != 0 && XGearCCCfg::Hud4Live() && (i <= 2 || i == 6 || i == 14)) { continue; }   // 🔴 HUD4 段 B: 1・2・3・R・G = ストアのキー（口 xgear.CCStoreKeysPractice 0 = 練習の口）
		++KeyEdges[i];
		if (i == 14)
		{
			const int32 NH = XGearCCExt::NumHatches();
			if (NH == 0)
			{
				++HatchKeyNoop;
				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] G（仮・tune8 = H は視点の切り替えへ）→ 落とし口が無い盤面（何もしない・%d 回目）"), HatchKeyNoop);
			}
			else
			{
				HatchKeyPend = HatchKeyIdx % NH;
				++HatchKeyIdx;
				HatchKeyPendT = 0.4f;
				XGearCCExt::SetBridgeCmd(1);
				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] G（仮・tune8 = H は視点の切り替えへ）→ 落とし口の練習: 可動橋を倒れた姿へ・0.4 秒後に %s の手前へ置く"), *XGearCCExt::HatchName(HatchKeyPend));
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
			for (const FXGearCCSpawn& S : Brd().Spawns)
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
	for (int32 i = 0; i < View->SiteLights.Num(); ++i)
	{
		if (View->SiteLights[i] && View->SiteLightKinds[i] == MyBase)
		{
			View->SiteLights[i]->GetLightComponent()->SetVisibility(!bOn);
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
	for (const FXGearCCSpawn& S : Brd().Spawns)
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
	const float CoreR = FMath::Sqrt(Brd().ZoneRM * Brd().ZoneRM + CoreLightHM * CoreLightHM);
	// コアの灯が床に落とす照度（コアから水平に R m の点）= I × 高さ ÷ 距離³ × 半径の窓
	const float CoreI = View->CoreCd();
	auto CoreLux = [&Mask, CoreR, CoreI](float R)
	{
		const float D = FMath::Sqrt(R * R + CoreLightHM * CoreLightHM);
		return CoreI * CoreLightHM / (D * D * D) * Mask(D, CoreR);
	};
	const float RMed = FMath::Sqrt((Brd().ZoneRM * Brd().ZoneRM + Brd().SpireRM * Brd().SpireRM) * 0.5f);   // 炉座の縁〜制圧エリアの縁の輪を、面積で半分に分ける半径
	const float LuxCore = CoreLux(0.f), LuxCradle = CoreLux(Brd().SpireRM), LuxMed = CoreLux(RMed);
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
	       LuxCore, Brd().SpireRM, LuxCradle, RMed, LuxMed, Brd().ZoneRM,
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
	const FString* Bd = Brd().Params.Find(TEXT("builder"));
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
	if (Brd().bRouteArriveEnd && R.Pts.Num() > 0)
	{
		return FVector2D::Distance(Pos, R.Pts.Last()) <= 3.f;
	}
	return Pos.Size() <= Brd().ZoneRM;
}

void AXGearCCGameMode::RigGrid()
{
	// 盤面の実寸: UE の中で格子を当たり判定で読む（高さ 1.0m・半径 0.45m の球が静的な地物に重なるか + 真下に床が在るか）。
	// 設計の格子との突き合わせは tools/cc_layout.py --compare-grid（機体の出撃点から届く範囲で比べる）
	const float Step = GridStepM;
	const float X0 = FMath::FloorToFloat(Brd().WalkMin.X - 6.f), X1 = FMath::CeilToFloat(Brd().WalkMax.X + 6.f);
	const float Y0 = FMath::FloorToFloat(Brd().WalkMin.Y - 6.f), Y1 = FMath::CeilToFloat(Brd().WalkMax.Y + 6.f);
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
	if (RigT < 1.f) { GXGearCCFmAcc = GXGearCCFmGame = GXGearCCFmRender = GXGearCCFmGpu = 0.0; GXGearCCFmN = 0; GXGearCCFmMax = 0.f; }
	else
	{
		GXGearCCFmAcc += Dt; GXGearCCFmGame += FPlatformTime::ToMilliseconds(GGameThreadTime); GXGearCCFmRender += FPlatformTime::ToMilliseconds(GRenderThreadTime);
		GXGearCCFmGpu += FPlatformTime::ToMilliseconds(GGPUFrameTime); ++GXGearCCFmN; GXGearCCFmMax = FMath::Max(GXGearCCFmMax, Dt);
	}
	const FVector2D Pos = P->MapXY();
	FXGearCCSpawn S0;
	for (const FXGearCCSpawn& S : Brd().Spawns) { if (S.Team == PlayerTeam) { S0 = S; break; } }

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
		for (const FXGearCCSite& St : Brd().Sites) { if (St.Kind == TEXT("base") && St.Team == PlayerTeam) { Ctr = St.P; break; } }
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
		if (RigSub >= Brd().Routes.Num())
		{
			RigNext();
			break;
		}
		{
			const FXGearCCRoute& R = Brd().Routes[RigSub];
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
			P->FallZM = Brd().FallZM;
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
			if (Brd().Spawns.IsValidIndex(k)) { P->PlaceAt(Brd().Spawns[k].P, Brd().Spawns[k].YawDeg); }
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
	const float Ro = Brd().SpireRM, Rp = Brd().PlazaRM;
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
			LoopsSaved = Brd().Loops;
			BuildCoreLoops(Brd().Loops);
			CoreSecSaved = GXGearCCSlopeSec;
			GXGearCCSlopeSec = GXGearCCCoreSec;
			FHitResult Hc;
			FCollisionQueryParams Pc(SCENE_QUERY_STAT(XGearCCCoreZ), false);
			CoreFloorZM = GetWorld()->LineTraceSingleByChannel(Hc, FVector(0.f, 0.f, 30000.f), FVector(0.f, 0.f, -10000.f), ECC_Visibility, Pc) ? float(Hc.ImpactPoint.Z) / M2Cm : 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-CORE] 開始: 周回 %d 本（通り抜け 6 + 内部の円 4）・内部の半径 %.0fm・輪の外 %.0fm・回廊の外 %.0fm・内部の床の高さ %.2fm ｜ %.0f 秒 ｜ 挙動の組 %d・リグのブースト %d ｜ %d 回目"),
			       Brd().Loops.Num(), Brd().ZoneRM, Brd().SpireRM, Brd().PlazaRM, CoreFloorZM, GXGearCCCoreSec, HandIdx(), GXGearCCRigBoost, RigStep == 18 ? 2 : 1);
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
		if (Brd().Loops.Num() == 0)
		{
			UE_LOG(LogTemp, Error, TEXT("[CC-SLOPE] 🔴 周回の道（loop 行）が無い = 段 10 を飛ばす（配置ファイル %s）"), *Brd().LayoutFile);
			RigNext();
			return;
		}
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
		{
			SlopePawns.Add(*It);
		}
		const int32 NL = Brd().Loops.Num();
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
				Brd().Loops = LoopsSaved;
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
			for (int32 k = 0; k < SlopePawns.Num(); ++k) { Nm += (k ? TEXT("・") : TEXT("")) + Brd().Loops[(k + From) % NL].Name; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 周回の道 %d 本 > 機体 %d 機 = このランが走る周回（xgear.CCSlopeFrom %d）: %s"), NL, SlopePawns.Num(), From, *Nm);
		}
		for (int32 k = 0; k < SlopePawns.Num(); ++k)
		{
			AXGearCCPawn* P = SlopePawns[k];
			const int32 Li = (k + From) % NL;
			const FXGearCCRoute& L = Brd().Loops[Li];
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
			P->FallZM = Brd().FallZM;
			P->bSlopeStatsOn = true;
			SlopeLoop.Add(Li);
			SlopeSeg.Add(Seg0);
			SlopeAdv.Add(0); SlopeStuck.Add(0); SlopeLastAdvT.Add(0.f); SlopeStuckOn.Add(false);
			SlopeDist.Add(0.f); SlopePrevXY.Add(P->MapXY()); SlopeDropSeen.Add(0);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 開始 機体 %d・周回の道 %d 本・%.0f 秒・先読み %.1fm ｜ xgear.CCGroundFollow %d・浮き %.2fm・落下の下限 %.1fm ｜ 機体どうしの当たりは切る（地形と柵は残す）"),
		       SlopePawns.Num(), NL, GXGearCCSlopeSec, GXGearCCSlopeLook, UXGearCCMovement::GroundFollowOn() ? 1 : 0,
		       SlopePawns.Num() > 0 && SlopePawns[0] ? SlopePawns[0]->Move->HoverCm() / M2Cm : HoverM, Brd().FallZM);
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
		const FXGearCCRoute& L = Brd().Loops[SlopeLoop[k]];
		if (P->FallCount > 0 && P->GetActorLocation().Z / M2Cm < Brd().FallZM)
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
			const double Laps = double(SlopeAdv[k]) / FMath::Max(1, Brd().Loops[SlopeLoop[k]].Pts.Num());
			LapsMin = FMath::Min(LapsMin, Laps);
			LapsSum += Laps;
			TArray<float> V = P->RampSpeedSamples;
			V.Sort();
			const float P10 = V.Num() > 0 ? V[FMath::Clamp(int32(V.Num() * 0.1f), 0, V.Num() - 1)] : -1.f;
			if (P->Move->DropCount > 0)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-DROP] 機体 %s 周回 %s ｜ 落とし口の降下 %d 回・直近 %.1fm を %.2f 秒（重力・着地の損傷なし）｜ 落とし口の縁で高さを保った刻み %d"),
				       *P->GetName(), *Brd().Loops[SlopeLoop[k]].Name, P->Move->DropCount, P->Move->LastDropM, P->Move->LastDropSec, P->Move->DropEdgeHoldTicks);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 機体 %s 役割 %s 周回 %s ｜ 周回 %.2f 回・区間が進まない %d 回 ｜ stall %d・落下 %d ｜ 坂の上 %.1fs・最高速 %.2f m/s・押している間の下位 10%% %.2f m/s（標本 %d）｜ 継ぎ目の超過 最大 %.1fcm（%.1f, %.1f）・2cm 超 %d フレーム ｜ 壁 %d 回・床に近い面 %d 回"),
			       *P->GetName(), Roles[P->RoleIdx].Key, *Brd().Loops[SlopeLoop[k]].Name, Laps, SlopeStuck[k], P->StallCount, P->FallCount,
			       P->RampTimeS, P->RampMaxSpeedMps, P10, V.Num(), P->SeamExcessMaxCm, P->SeamExcessXY.X, P->SeamExcessXY.Y, P->SeamExcessN,
			       P->Move->WallHits, P->Move->FloorHits);
			// 🔴 当たりを戻す前に出撃点へ散らす: 試験中は機体どうしが重なって走る = 重なったまま当たりを戻すと
			//    押し出し（めり込みの解消）で柵の外へ飛ばされる（1 回目の試験の終わりの [CC-FALL] = (45.8, 34.1) の正体）
			P->bSlopeStatsOn = false;
			if (Brd().Spawns.IsValidIndex(k)) { P->PlaceAt(Brd().Spawns[k].P, Brd().Spawns[k].YawDeg); }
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
			       RampV, AllP10, AllMin, AllRampV.Num(), RN > 0 ? float(RSum / RN) : 0.f, RN > 0 ? RMin : 0.f, RN, Brd().Loops.Num(), HandIdx(), GXGearCCRigBoost,
			       RigStep == 18 ? 2 : 1, SlopeLoop.Num() > 0 ? SlopeLoop[0] : 0, SlopePawns.Num());
			Brd().Loops = LoopsSaved;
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
			       RN > 0 ? RMin : 0.f, RN, SeamMax, SeamN, Brd().Loops.Num(), UXGearCCMovement::GroundFollowOn() ? 1 : 0);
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
				Brd().Frames.Add(Fr);
				++NAdd;
			}
			bFrameExtraAdded = true;
			UE_LOG(LogTemp, Warning, TEXT("[CC-FRAME] 足した框 %d 枚（xgear.CCFrameExtra・配置ファイルは変えていない）"), NAdd);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-FRAME] 開始: 框 %d 枚（配置ファイルの frame 行）"), Brd().Frames.Num());
		if (Brd().Frames.Num() == 0)
		{
			UE_LOG(LogTemp, Error, TEXT("[CC-FRAME] 🔴 frame 行が無い = 撮れない"));
			RigNext();
		}
		return;
	}
	if (FrameIdx >= Brd().Frames.Num())
	{
		if (GXGearCCFrameAB != -999) { GXGearCCScenery = -1; }   // A/B の後は既定（全部）へ戻す
		if (!GXGearCCFrameABCmdA.IsEmpty()) { RunAbCmds(AbStateCount() > 1); }   // A/B の後は B（改訂の状態）で終える。B が複数 = 切り分け → A で終える
		PC->SetViewTarget(P);
		if (FrameCam) { FrameCam->Destroy(); FrameCam = nullptr; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-FRAME] 終了: %d 枚"), Brd().Frames.Num());
		RigNext();
		return;
	}
	const FXGearCCFrame& F = Brd().Frames[FrameIdx];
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
				const FString* BdF = Brd().Params.Find(TEXT("builder"));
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
			if (bAB && FrameAbIdx > 0 && GXgBurstIdx + 1 < GXGearCCFrameBurst)
			{
				// 連写: 状態を進めずに次の 1 枚（余分に待つフレームの後）
				if (GXgBurstWait < GXGearCCFrameBurstGap) { ++GXgBurstWait; return; }
				GXgBurstWait = 0; ++GXgBurstIdx;
				ShotPendingFrames = 0;
				const FString BFile = FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/XGearAuto/frame_%02d_%s%s_k%02d.png"), FrameIdx, *F.Name, *AbSfx, GXgBurstIdx);
				FScreenshotRequest::RequestScreenshot(BFile, /*bInShowUI=*/(GXGearCCFrameUi != 0), /*bAddFilenameSuffix=*/false);
				UE_LOG(LogTemp, Warning, TEXT("[CC-BURST] %s%s k=%d ｜ 状態の命令から %.4f 秒（世界の時刻 %.4f）"), *F.Name, *AbSfx, GXgBurstIdx, RigT, GetWorld()->GetTimeSeconds());
				return;
			}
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
		if (RigT >= (bAB && FrameAbIdx > 0 ? (GXGearCCFrameABSettleOnce >= 0.f ? GXGearCCFrameABSettleOnce : GXGearCCFrameABSettle) : SettleSec))
		{
			// 切り替えは Tick の頭（ApplyScenery）が配る = ここでは待つだけ
			if (GXGearCCFmN > 0)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-FRAMEMS] 框 %s%s: 平均 %.3f ms（game %.3f・render %.3f・GPU %.3f）・最長 %.1f ms・%d フレーム / %.1f 秒"), *F.Name, bAB ? *AbSfx : TEXT(""),
				       GXGearCCFmAcc / GXGearCCFmN * 1000.0, GXGearCCFmGame / GXGearCCFmN, GXGearCCFmRender / GXGearCCFmN, GXGearCCFmGpu / GXGearCCFmN, GXGearCCFmMax * 1000.f, GXGearCCFmN, GXGearCCFmAcc);
			}
			if (bAB && View->LastScenery != GXGearCCScenery) { return; }
			const FString File = FPaths::ProjectSavedDir()
				/ FString::Printf(TEXT("Screenshots/XGearAuto/frame_%02d_%s%s.png"), FrameIdx, *F.Name, bAB ? *AbSfx : TEXT(""));
			FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/(GXGearCCFrameUi != 0), /*bAddFilenameSuffix=*/false);
			if (bAB && GXGearCCFrameBurst > 1) { UE_LOG(LogTemp, Warning, TEXT("[CC-BURST] %s%s k=0 ｜ 状態の命令から %.4f 秒（世界の時刻 %.4f）"), *F.Name, *AbSfx, RigT, GetWorld()->GetTimeSeconds()); }
			XGearPerf::NoteArtifact(TEXT("框の撮影"), 0.8f);
			int32 VX = 0, VY = 0;
			PC->GetViewportSize(VX, VY);
			APlayerCameraManager* CamMgr = PC->PlayerCameraManager;
			const FVector CL = CamMgr ? CamMgr->GetCameraLocation() : FVector::ZeroVector;
			const FRotator CR = CamMgr ? CamMgr->GetCameraRotation() : FRotator::ZeroRotator;
			const float CF = CamMgr ? CamMgr->GetFOVAngle() : 0.f;
			const FVector2D CM = WorldToMap(CL);
			const FString* SH = Brd().Params.Find(TEXT("spire_h"));
			const float SpireH = SH ? FCString::Atof(**SH) : 18.f;
			FString Proj;
			auto AddProj = [&](const FString& Name, const FVector2D& M, float ZM)
			{
				FVector2D Px(-1.f, -1.f);
				const bool bOn = PC->ProjectWorldLocationToScreen(MapToWorld(M, ZM * M2Cm), Px);
				Proj += FString::Printf(TEXT(" %s=%.1f,%.1f,%d"), *Name, Px.X, Px.Y, bOn ? 1 : 0);
			};
			for (const FXGearCCSite& S : Brd().Sites) { AddProj(S.Name, S.P, 0.f); }
			AddProj(TEXT("core_top"), FVector2D::ZeroVector, SpireH);
			UE_LOG(LogTemp, Warning,
			       TEXT("[CC-FRAME] 框 %d/%d name=%s kind=%s file=%s ｜ cam map=(%.2f,%.2f,%.2f) yaw=%.2f pitch=%.2f fov=%.3f view=%dx%d ｜ 投影%s ｜ scenery=%d"),
			       FrameIdx + 1, Brd().Frames.Num(), *F.Name, *F.Kind, *FPaths::GetCleanFilename(File), CM.X, CM.Y, CL.Z / M2Cm,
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
	TEXT("CC 落とし口の入り方の行列（段 17）・C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）に着地したら、内部の床へ戻るまで人のようにコアの中心へ舵を切る（1 = 既定）/ 0 = 前と同じ真っ直ぐ押す / 2 = 陰性対照 = 保留の間はブレーキで止まる（戻れない = 🔴 で数えるか）/ 3 = 陰性対照（tune9 段 2・型 1）= 着地の後ブレーキで止まる（3 m 動けない = 🔴 で数えるか）"));
static FAutoConsoleVariableRef CVarXGearCCHatchRigOnly(TEXT("xgear.CCHatchRigOnly"), GXGearCCHatchRigOnly,
	TEXT("CC 落とし口の入り方の行列（段 17）を札で絞る（空 = 全部。例 out・keys・v4・tip）"));
// 🔴 tune9 段 2（落とし口の行列の型 1）: 着地した所から 16 方向に船体の高さで掃いて、いちばん開いた向き（地図の単位ベクトル）= 人は開いた方へ舵を切る。
//    全部ふさがっている = 零（呼び手はコアの中心へ）。OutFreeM = その向きの空き（m・上限 15）
static FVector2D CCHatchOpenDir(UWorld* W, const AXGearCCPawn* P, float& OutFreeM)
{
	OutFreeM = 0.f;
	if (!W || !P || !P->Hull) { return FVector2D::ZeroVector; }
	const FVector From = P->GetActorLocation() + FVector(0.f, 0.f, 30.f);
	const ECollisionChannel Ch = P->Hull->GetCollisionObjectType();
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCHatchOpen), false, P);
	const FCollisionShape Sh = FCollisionShape::MakeSphere(50.f);
	FVector2D Best = FVector2D::ZeroVector; float BestD = -1.f;
	for (int32 i = 0; i < 16; ++i)
	{
		const float A = FMath::DegreesToRadians(22.5f * float(i));
		const FVector2D Dm(FMath::Cos(A), FMath::Sin(A));
		FHitResult H;
		const bool bHit = W->SweepSingleByChannel(H, From, From + FVector(Dm.X, -Dm.Y, 0.f) * 1500.f, FQuat::Identity, Ch, Sh, Q);
		if (bHit && H.bStartPenetrating) { continue; }
		const float D = bHit ? H.Distance : 1500.f;
		if (D > BestD) { BestD = D; Best = Dm; }
	}
	OutFreeM = FMath::Max(BestD, 0.f) / 100.f;
	return Best;
}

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
		for (const FXGearCCSpawn& Sp : Brd().Spawns) { if (Sp.Team == PlayerTeam) { P->PlaceAtLevel(Sp.P, Sp.YawDeg, 0.f); break; } }   // 出撃点へ戻す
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
			const bool bMovedOk = Moved >= ((P->Move->MoveKind == 1) ? 3.f : 1.f);   // 🔴 tune9 段 2 監査 s2 L8: 型 1 = 着地の後 3 秒・いちばん開いた向きへ舵を切って 3 m（跳ね返りで向きが変わる = 1.3 秒・真っ直ぐでは測れない）。型 0 は前の式（1.3 秒・1 m）
			const bool bLanded = (Drops >= 1 && HatchFirstHatch == T.Hatch && bClean && bMovedOk && (Rets >= 1 || P->LastFallVerdict.StartsWith(TEXT("✅"))));
			// 外向き・ブーストの斜めは縁へ戻って走れるのも可（引っ掛からなければ）= ブーストは Ric 2026-11-18 の受け入れ（口の角を越えて向こうの縁で止まる）
			const bool bLipOk = ((T.Code == TEXT("out") || T.Code == TEXT("boost")) && Drops == 0 && Lips >= 1 && bClean && bMovedOk);
			Res = !bSpeed ? 2 : ((bLanded || bLipOk) ? 1 : 0);
			Got = FString::Printf(TEXT("縁を越えたときの速さ %.1f m/s（帯 %.1f〜%.0f・最高 %.1f）・落ち始め %d・着地 %d・縁へ戻った %d・落とし口 %s（狙い %s）・着地の後 %.1fm 動いた・走った間の壁 %d 回・%s"),
			                      HatchVLip, T.LipMin, T.LipMax, HatchVMax, Falls, Drops, Lips, P->FallHatchIdx >= 0 ? *XGearCCExt::HatchName(P->FallHatchIdx) : TEXT("外"),
			                      *XGearCCExt::HatchName(T.Hatch), Moved, Walls, Drops > 0 ? *P->LastFallVerdict : (Lips > 0 ? TEXT("縁へ戻った（降下なし）") : TEXT("（着地なし）")));
			if (P->Move->MoveKind == 1 && Drops > 0) { Got += FString::Printf(TEXT("・抜けた向き %.0f°（いちばん開いた向き・空き %.1f m）"), FMath::RadiansToDegrees(FMath::Atan2(HatchEscDir.Y, HatchEscDir.X)), HatchEscFreeM); }   // 🔴 tune9 段 2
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
			HatchEscDir = FVector2D::ZeroVector; HatchEscFreeM = 0.f;
			if (P->Move->MoveKind == 1) { HatchEscDir = CCHatchOpenDir(GetWorld(), P, HatchEscFreeM); }   // 🔴 tune9 段 2: 型 1 = 着地した所でいちばん開いた向きを決める（人の抜け方）
		}
		else if (HatchT > 7.f) { Done(TEXT("🔴 7 秒で着地も縁へ戻りもしない = 引っ掛かった（支えられて口の中心へ舵を切っても）")); return; }
		break;
	}
	case 5:   // H キー: 0.5 秒待って押す（1 フレーム）→ 次のフレームで離す → 1.2 秒待って測る
		if (HatchT >= 0.5f && HatchT < 0.5f + Dt) { KeyInject(EKeys::G, true); }
		else { KeyInject(EKeys::G, false); }
		if (HatchT >= 1.7f) { Done(TEXT("落とし口の練習のキー（G・仮）を押した")); XGearCCExt::SetBridgeCmd(1); return; }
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
		else if (P->Move->MoveKind == 1 && GXGearCCHatchRigEscape == 3) { if (!T.bKeys) { P->SetDrive(0.f, 0.f, true); } }   // 🔴 tune9 段 2 監査 s2 L8: 陰性対照 = 着地の後に止まる（実キーの試しは何も押さない）
		else if (P->Move->MoveKind == 1)
		{
			// 🔴 tune9 段 2 監査 s2 L8: 型 1 = 着地の後は人のようにコアの中心へ舵を切って抜ける（真っ直ぐ押すと内部の壁で跳ね返り続ける = 動けるかを測れない）。実キーの試しは W + A / D
			const float ErrC1 = ErrTo(HatchEscDir.IsNearlyZero() ? FVector2D::ZeroVector : P->MapXY() + HatchEscDir * 20.f);   // 🔴 tune9 段 2: いちばん開いた向き（コアの中心は SE#0・NE#1 の着地の所から内部の壁でふさがる）・全部ふさがっている = 中心
			if (T.bKeys) { KW = true; KA = (ErrC1 > 6.f); KD = (ErrC1 < -6.f); }
			else { P->SetDrive(1.f, FMath::Clamp(-ErrC1 / RigSteerDeg, -1.f, 1.f), false); }
		}
		else if (T.bKeys) { KW = true; }
		else { P->SetDrive(1.f, 0.f, false); }
		const bool bAfterRet = !bHatchPendSeen || HatchRetT >= 1.0f;
		const float PostSec = (P->Move->MoveKind == 1) ? 3.25f : 1.3f;   // 🔴 tune9 段 2 監査 s2 L8: 型 1 = 3 秒（型 0 = 前の 1.3 秒）。🔴 監査 s2b Lb2: 3.25 秒 = 機体の「着地の 3 秒後」の行を次の試しの置き直しの前に出す
		if ((HatchT >= PostSec && !bPend && bAfterRet) || HatchT >= 8.0f) { Done(P->Move->DropCount > HatchDrop0 ? TEXT("着地した") : TEXT("縁へ戻った")); return; }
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
		{ TEXT("落とし口の練習（G・仮）"),      EKeys::G,        EKeys::Invalid, 0.3f, 0.6f, CHK_HATCHKEY, 14 },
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
		XGearCCCfg::SetStoreKeysOff(true);   // 🔴 HUD4 段 B: このリグは練習の口のキー（1・2・R・G）を試す = ストアのキーを止める（判定の後に戻す）
		UE_LOG(LogTemp, Warning, TEXT("[CC-KEY-RIG] ストアのキーを止めた（リグの間だけ = 練習の口のキーを試す・xgear.CCStoreKeysPractice は触らない）"));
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
		XGearCCCfg::SetStoreKeysOff(false);   // 🔴 HUD4 段 B: ストアのキーを戻す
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
	       NPawn, NHits, View->SiteLights.Num(), RigStep < 0 ? TEXT("止まっている") : TEXT("🔴 途中"));
}

// ════ 🔴 段 6 ②: ロールの依頼（サーバー）════
#if !UE_BUILD_SHIPPING
static int32 GXGearCCRoleOpen = 0;
static FAutoConsoleVariableRef CVarXGearCCRoleOpen(TEXT("xgear.CCRoleOpen"), GXGearCCRoleOpen,
	TEXT("CC RI1 段 5b A-7 の陰性対照（サーバー・開発の版だけ）: 1 = 前の形 = 試合中でも、倒れている間は人のロールの依頼を通す。既定 0 = 試合中は退ける"), ECVF_Cheat);
#endif
void AXGearCCGameMode::TickRoleRequests()
{
	// 🔴 RI1 段 5b A-7（docs/100 §20 の ⑤・§12.1・設計の監査 F6 a）: 試合中に人がロールを替える道を閉じる = 試合中（秒読みが済んだ後）の依頼は、倒れていても退ける。口（xgear.CCRi）に依らない。
	//    AssignRole の中は変えない（bot の乗り換え・開発の台本が同じ口を通る）。今この口を呼ぶのは台本 xgear.CCRoleReq だけ（離れたクライアントの画面はオンラインの段）
	const AXGearCCGameState* Gq = AXGearCCGameState::Get(GetWorld());
	bool bLive = Gq && Gq->MatchStartTime >= 0.f && Gq->Phase != EXGearCCPhase::PreMatch;
#if !UE_BUILD_SHIPPING
	if (GXGearCCRoleOpen != 0) { bLive = false; }
#endif
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->PendingRoleReq < 0) { continue; }
		const int32 R = It->PendingRoleReq;
		It->PendingRoleReq = -1;
		if (bLive)
		{
			++RoleReqClosedN;
			UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 依頼（ServerRequestRole）: 退けた %s → %s（試合中は替えられない・倒れている %d）｜ 通し %d 回"), *It->NameTag, Roles[FMath::Clamp(R, 0, RoleCount() - 1)].Name, It->bDead ? 1 : 0, RoleReqClosedN);
			continue;
		}
		AssignRole(*It, R, TEXT("依頼（ServerRequestRole）"), false);
	}
}

bool AXGearCCGameMode::AssignRole(AXGearCCPawn* P, int32 R, const TCHAR* Why, bool bForce)
{
	if (!P || P->bIsDecoy) { return false; }
	R = FMath::Clamp(R, 0, RoleCount() - 1);
	const int32 Old = P->RoleIdx;
	if (R == Old)   // 🔴 監査 段 6 b B-2: 同じロール = 何もしない（再使用と壁を満に戻す抜け道を塞ぐ）
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] %s: 同じロール = 変えない %s（%s）"), Why, *P->NameTag, Roles[R].Name);
		return true;
	}
	const AXGearCCGameState* G = AXGearCCGameState::Get(GetWorld());
	if (!bForce && G && G->MatchStartTime >= 0.f && G->Phase != EXGearCCPhase::PreMatch && !P->bDead)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] %s: 退けた %s → %s（試合中は倒れている間 = 復帰の画面でだけ）"), Why, *P->NameTag, Roles[R].Name);
		return false;
	}
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* O = *It;
		if (O == P || O->bIsDecoy || O->Team != P->Team || O->RoleIdx != R) { continue; }
		const bool bHuman = O->IsPlayerControlled() || (GXGearCCRoleHumanHold == R + 1);   // 陰性対照 = その bot を人と見なす
		if (bHuman)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] %s: 退けた %s → %s（同じチームの人 %s が使っている%s）"), Why, *P->NameTag, Roles[R].Name, *O->NameTag,
			       O->IsPlayerControlled() ? TEXT("") : TEXT("・xgear.CCRoleHumanHold の陰性対照"));
			return false;
		}
	}
	// 🔴 監査 段 6 b B-1: bot が譲るのは「その bot が倒れている間か、試合の前」だけ（生きて戦っている bot を満タンにしない・状態を消さない・分身の付いた本物の形を変えない）
	const bool bPre = !G || G->MatchStartTime < 0.f || G->Phase == EXGearCCPhase::PreMatch;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		const AXGearCCPawn* D = *It;
		if (D == P || D->bIsDecoy || D->IsPlayerControlled() || D->Team != P->Team || D->RoleIdx != R) { continue; }
		if (!bPre && !D->bDead && GXGearCCRoleYieldAny == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] %s: 退けた %s → %s（そのロールの bot %s が戦っている = bot が倒れている間か試合の前だけ譲る）"), Why, *P->NameTag, Roles[R].Name, *D->NameTag);
			return false;
		}
	}
	FString Yield = TEXT("なし");
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* D = *It;
		if (D == P || D->bIsDecoy || D->IsPlayerControlled() || D->Team != P->Team || D->RoleIdx != R) { continue; }
		const float HpB = D->HP, MaxB = D->MaxHP;
		const bool bAliveMid = !bPre && !D->bDead;
		D->RoleIdx = Old;   // 人が優先 = bot は依頼した人の前のロールへ移る
		D->GearKey = GearKeyForRole(Old);
		D->ApplyGear(D->GearKey);
		D->ApplyRole(Old);
		D->ApplyTeamLook();
		if (Rules) { Rules->OnRoleChanged(D); }
		Yield = FString::Printf(TEXT("%s（%s → %s・HP %.0f / %.0f → %.0f / %.0f%s）"), *D->NameTag, Roles[R].Name, Roles[Old].Name, HpB, MaxB, D->HP, D->MaxHP,
		                        bAliveMid ? TEXT("・🔴 生きて戦っている bot を試合の途中で替えた = xgear.CCRoleYieldAny の陰性対照") : TEXT(""));
	}
	P->Configure(P->Team, R, GearKeyForRole(R));
	if (Rules) { Rules->OnRoleChanged(P); }
	int32 Dup = 0;
	TSet<int32> Seen;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Team == P->Team && !It->bIsDecoy) { if (Seen.Contains(It->RoleIdx)) { ++Dup; } Seen.Add(It->RoleIdx); } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] %s: 認めた %s %s → %s ｜ 譲った bot = %s ｜ 自分のチームのロールの重なり %d"), Why, *P->NameTag, Roles[FMath::Clamp(Old, 0, RoleCount() - 1)].Name, Roles[R].Name, *Yield, Dup);
	return true;
}

// ════ 🔴 監査 段 6 b C-1: 名前はログインの中で決める = PlayerState の名前に PC の名前（接続の名前）を入れない ════
FString AXGearCCGameMode::InitNewPlayer(APlayerController* NewPlayerController, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal)
{
	const FString Err = Super::InitNewPlayer(NewPlayerController, UniqueId, Options, Portal);
	if (NewPlayerController && NewPlayerController->PlayerState)
	{
		const bool bLocal = NewPlayerController->IsLocalController();
		const FString Nm = bLocal ? XGearPlatform().GetLocalPlayerName() : FString::Printf(TEXT("PLAYER %d"), ++JoinSerial);
		NewPlayerController->PlayerState->SetPlayerName(Nm);
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 名前 = %s（%s・接続の名前は配らない）"), *Nm, bLocal ? TEXT("この機械の人 = 設定の名前") : TEXT("入ってきた人"));
	}
	return Err;
}

void AXGearCCGameMode::ChangeName(AController* Controller, const FString& NewName, bool bNameChange)
{
	if (bNameChange)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 改名を退けた（試合中の改名は受けない・名前は Steam の段で ID から）"));
		return;
	}
	Super::ChangeName(Controller, NewName, bNameChange);
}

// ════ 🔴 HUD4 段 B: ストアのガワの実キーのリグ（xgear.CCStoreRig 1）════
//   PlayerController の入力の口へ実キーを入れ、OS のカーソルを品と予約の口へ動かして、ストアの入力の道を 1 回ずつ通す。
//   長押し = 1 回目 IE_Pressed・後は毎フレーム IE_Repeat（立ち上がりを増やさない）・時間で IE_Released。判定 = tools/look/beta/hud4/scripts/h4_store_check.py
static int32 GXGearCCStoreRig = 0;
static FAutoConsoleVariableRef CVarXGearCCStoreRig(TEXT("xgear.CCStoreRig"), GXGearCCStoreRig,
	TEXT("CC HUD4 段 B: 1 = ストアのガワを実キーの経路で 1 巡（R・2・Esc・1 の長押し・R・カーソル・右と左の長押し・G の長押しとタップ・Esc × 3）。HUD4 が描かれてから 3 秒で始める / 2 = 段 C: 3 秒で自機を倒し（リグの killme）、1.5 秒後からリスポーン待ちの間に同じ 1 巡（xgear.CCRespawnSec 30 と使う）"), ECVF_Cheat);
// ════ 🔴 HUD4b 段 H（監査役 N-13）: 全体の地図のリグ（xgear.CCStoreRig 3）════
namespace
{
	float GMapRigT = -1.f, GMapRigLive = 0.f;
	int32 GMapRigOpen = 0, GMapRigFire = 0, GMapRigAlt = 0, GMapRigPosFire = 0, GMapRigPosFrames = 0;
	bool bGMapRigM = false;
	void XGearCCMapRigTick(float Dt, APlayerController* PC, AXGearCCPawn* P, int32& Rig)
	{
		if (GMapRigT < 0.f)
		{
			GMapRigLive = XGearCCCfg::Hud4Live() ? GMapRigLive + Dt : 0.f;
			if (GMapRigLive < 3.f) { return; }
			GMapRigT = 0.f; GMapRigOpen = GMapRigFire = GMapRigAlt = GMapRigPosFire = GMapRigPosFrames = 0; bGMapRigM = false;
			UE_LOG(LogTemp, Warning, TEXT("[CC-MAP-RIG] 始め（実キーの口 = PlayerController::InputKey・M を 0〜6 秒・左 1.0〜2.5 秒・右 3.0〜4.5 秒・陽性対照 = 左 7.0〜8.5 秒）"));
		}
		const float Tp = GMapRigT;
		GMapRigT += Dt;
		if (GMapRigT < 6.f) { if (!bGMapRigM) { PC->InputKey(FInputKeyParams(EKeys::M, IE_Pressed, 1.0, false)); bGMapRigM = true; UE_LOG(LogTemp, Warning, TEXT("[CC-MAP-RIG] %.2f 秒 M を押した"), GMapRigT); } else { PC->InputKey(FInputKeyParams(EKeys::M, IE_Repeat, 1.0, false)); } }
		else if (bGMapRigM) { PC->InputKey(FInputKeyParams(EKeys::M, IE_Released, 0.0, false)); bGMapRigM = false; UE_LOG(LogTemp, Warning, TEXT("[CC-MAP-RIG] %.2f 秒 M を離した"), GMapRigT); }
		struct FH { float T0, T1; FKey K; const TCHAR* Nm; };
		const FH Hs[3] = { { 1.0f, 2.5f, EKeys::LeftMouseButton, TEXT("左（地図の間）") }, { 3.0f, 4.5f, EKeys::RightMouseButton, TEXT("右（地図の間）") }, { 7.0f, 8.5f, EKeys::LeftMouseButton, TEXT("左（地図の後 = 陽性対照）") } };
		for (const FH& Hh : Hs)
		{
			if (Tp < Hh.T0 && GMapRigT >= Hh.T0) { PC->InputKey(FInputKeyParams(Hh.K, IE_Pressed, 1.0, false)); UE_LOG(LogTemp, Warning, TEXT("[CC-MAP-RIG] %.2f 秒 %s を押した"), GMapRigT, Hh.Nm); }
			else if (GMapRigT >= Hh.T0 && GMapRigT < Hh.T1) { PC->InputKey(FInputKeyParams(Hh.K, IE_Repeat, 1.0, false)); }
			else if (Tp < Hh.T1 && GMapRigT >= Hh.T1) { PC->InputKey(FInputKeyParams(Hh.K, IE_Released, 0.0, false)); UE_LOG(LogTemp, Warning, TEXT("[CC-MAP-RIG] %.2f 秒 %s を離した"), GMapRigT, Hh.Nm); }
		}
		if (XGearCCCfg::MapOpen()) { ++GMapRigOpen; if (P->Move->bFire) { ++GMapRigFire; } if (P->Move->bSkillAlt) { ++GMapRigAlt; } }
		if (GMapRigT >= 7.0f && GMapRigT < 8.5f) { ++GMapRigPosFrames; if (P->Move->bFire) { ++GMapRigPosFire; } }
		if (GMapRigT >= 9.5f)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-MAP-RIG] 終わり ｜ 地図が開いていたフレーム %d・その間の射撃の入力 %d フレーム・右の入力 %d フレーム ｜ 陽性対照（地図の後の左の長押し）%d フレーム中 射撃の入力 %d フレーム ｜ 口 xgear.CCH4MapStop %d"),
			       GMapRigOpen, GMapRigFire, GMapRigAlt, GMapRigPosFrames, GMapRigPosFire, XGearCCCfg::MapStopsAim() ? 1 : (IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCH4MapStop")) ? IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCH4MapStop"))->GetInt() : -1));
			Rig = 0; GMapRigT = -1.f; GMapRigLive = 0.f;
		}
	}
}
#if !UE_BUILD_SHIPPING
// 🔴 RI1 段 4・ビルド 3: 実キーのリグ（口 16 のストア）= 試合の時計で実キーの口（PlayerController::InputKey）を押す・カーソルを HUD の箱へ置く。スタンドアロンと親だけ（GameMode の回り）
static FString GXGearCCStoreRigKeys;
static FAutoConsoleVariableRef CVarXGearCCStoreRigKeys(TEXT("xgear.CCStoreRigKeys"), GXGearCCStoreRigKeys,
	TEXT("CC RI1 段 4 の実キーのリグ（開発の版だけ）: 試合の時計で実キーを押す。形 = <秒>:<1|2|3|r|esc|l|a|v|m箱の番号>:<押す秒>[/...]（l = 左クリック・a = 右クリック・m = カーソルを箱の真ん中へ: 0〜2 = 枠・10〜12 = ポーチ・20〜 = R の画面の品）。負の秒 = 出撃の前（段 5c A）"), ECVF_Cheat);
namespace
{
	struct FRdmRigStep { float T; FString Tok; float Dur; };
	struct FRdmRigHold { FKey K; float Until; FString Tok; };
	TArray<FRdmRigStep> GRdmRigSteps;
	TArray<FRdmRigHold> GRdmRigHolds;
	int32 GRdmRigNext = 0;
	FString GRdmRigParsed;
	TWeakObjectPtr<UWorld> GRdmRigWorld;
}
#endif
void AXGearCCGameMode::TickStoreRig(float Dt)
{
#if !UE_BUILD_SHIPPING
	if (!GXGearCCStoreRigKeys.IsEmpty())
	{
		APlayerController* PCk = GetWorld()->GetFirstPlayerController();
		const AXGearCCGameState* Gk = AXGearCCGameState::Get(GetWorld());
		if (PCk && Gk)
		{
			if (GRdmRigParsed != GXGearCCStoreRigKeys || GRdmRigWorld.Get() != GetWorld())
			{
				GRdmRigParsed = GXGearCCStoreRigKeys; GRdmRigWorld = GetWorld(); GRdmRigSteps.Reset(); GRdmRigHolds.Reset(); GRdmRigNext = 0;
				TArray<FString> Parts; GXGearCCStoreRigKeys.ParseIntoArray(Parts, TEXT("/"));
				for (const FString& Pt : Parts)
				{
					TArray<FString> Fk; Pt.ParseIntoArray(Fk, TEXT(":"));
					if (Fk.Num() >= 2) { GRdmRigSteps.Add({ FCString::Atof(*Fk[0]), Fk[1].ToLower(), Fk.Num() >= 3 ? FCString::Atof(*Fk[2]) : 0.1f }); }
				}
				GRdmRigSteps.StableSort([](const FRdmRigStep& A, const FRdmRigStep& B) { return A.T < B.T; });
				UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] 実キーのリグ（口 16）: %d 手を読んだ（試合の時計・実キーの口 = PlayerController::InputKey）"), GRdmRigSteps.Num());
			}
			// 🔴 段 5c A: 出撃の前 = 負の秒で読む（−2.0:1:1.0 = 出撃の 2 秒前に 1 を 1 秒 押す）。試合が始まる前（規則が無い）= どの手も動かない。0 以上の手 = 前と同じ時に動く
			const float Tm = (Gk->MatchStartTime >= 0.f) ? Gk->Elapsed() : ((Gk->PreEndTime >= 0.f) ? FMath::Min(Gk->Now() - Gk->PreEndTime, -0.001f) : -1.e6f);
			for (int32 i = GRdmRigHolds.Num() - 1; i >= 0; --i)
			{
				if (Tm >= GRdmRigHolds[i].Until) { PCk->InputKey(FInputKeyParams(GRdmRigHolds[i].K, IE_Released, 0.0, false)); UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] t=%.2f %s を離した"), Tm, *GRdmRigHolds[i].Tok); GRdmRigHolds.RemoveAt(i); }
				else { PCk->InputKey(FInputKeyParams(GRdmRigHolds[i].K, IE_Repeat, 1.0, false)); }
			}
			while (GRdmRigNext < GRdmRigSteps.Num() && Tm >= GRdmRigSteps[GRdmRigNext].T && (Tm > 0.f || GRdmRigSteps[GRdmRigNext].T < 0.f))
			{
				const FRdmRigStep& St = GRdmRigSteps[GRdmRigNext++];
				if (St.Tok.StartsWith(TEXT("m")))
				{
					const int32 Bx = FCString::Atoi(*St.Tok.Mid(1));
					const FVector4f R = XGearCCCfg::StoreRect(Bx);
					const int32 X = FMath::RoundToInt((R.X + R.Z) * 0.5f), Y = FMath::RoundToInt((R.Y + R.W) * 0.5f);
					PCk->SetMouseLocation(X, Y);
					float Mx = -1.f, My = -1.f;
					const bool bOk = PCk->GetMousePosition(Mx, My);
					UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] t=%.2f カーソルを箱 %d の真ん中 (%d, %d) へ ｜ 箱 %.0f〜%.0f × %.0f〜%.0f ｜ 読み戻し %s (%.0f, %.0f)"), Tm, Bx, X, Y, R.X, R.Z, R.Y, R.W, bOk ? TEXT("在る") : TEXT("無い"), Mx, My);
					continue;
				}
				FKey Key = EKeys::Invalid;
				if (St.Tok == TEXT("1")) { Key = EKeys::One; } else if (St.Tok == TEXT("2")) { Key = EKeys::Two; } else if (St.Tok == TEXT("3")) { Key = EKeys::Three; }
				else if (St.Tok == TEXT("r")) { Key = EKeys::R; } else if (St.Tok == TEXT("esc")) { Key = EKeys::Escape; } else if (St.Tok == TEXT("l")) { Key = EKeys::LeftMouseButton; } else if (St.Tok == TEXT("a")) { Key = EKeys::RightMouseButton; } else if (St.Tok == TEXT("v")) { Key = EKeys::V; }
				if (!Key.IsValid()) { UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] 🔴 t=%.2f 知らない手「%s」"), Tm, *St.Tok); continue; }
				PCk->InputKey(FInputKeyParams(Key, IE_Pressed, 1.0, false));
				GRdmRigHolds.Add({ Key, Tm + St.Dur, St.Tok });
				UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] t=%.2f %s を押した（%.2f 秒）"), Tm, *St.Tok, St.Dur);
			}
		}
	}
#endif
	if (GXGearCCStoreRig == 0) { return; }
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearCCPawn* P = PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;
	if (!PC || !P || !P->Move) { return; }
	if (GXGearCCStoreRig == 3) { XGearCCMapRigTick(Dt, PC, P, GXGearCCStoreRig); return; }   // 🔴 HUD4b 段 H: 全体の地図のリグ
	if (StoreRigT < 0.f)
	{
		const float PrevLive = StoreRigLive;
		StoreRigLive = XGearCCCfg::Hud4Live() ? StoreRigLive + Dt : 0.f;
		if (GXGearCCStoreRig == 2)   // 🔴 HUD4 段 C: リスポーン待ちの間に 1 巡
		{
			(void)PrevLive;
			if (StoreRigLive < 3.f) { return; }
			if (!P->bDead)
			{
				if (StoreRigDeadAt >= 0.f) { UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] 🔴 始める前に復帰した = 待ちが短い（xgear.CCRespawnSec 30 と使う・終わる）")); GXGearCCStoreRig = 0; StoreRigLive = 0.f; StoreRigDeadAt = -1.f; StoreRigKillN = 0; return; }
				if (StoreRigLive > 15.f) { UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] 🔴 15 秒 killme を試しても倒れない（%d 回・終わる）"), StoreRigKillN); GXGearCCStoreRig = 0; StoreRigLive = 0.f; StoreRigKillN = 0; return; }
				++StoreRigKillN;
				VfxDo(TEXT("killme"));   // 規則は試合が始まるまで（InPlay でない間）当たりを入れない = 倒れるまで毎フレーム試す
				if (!P->bDead) { return; }
			}
			if (StoreRigDeadAt < 0.f)
			{
				StoreRigDeadAt = StoreRigLive;
				UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] 自機を倒した（リグの killme・%d 回目で倒れた）・倒れ中 はい ｜ HUD4 が出てから %.1f 秒"), StoreRigKillN, StoreRigLive);
			}
			if (StoreRigLive < StoreRigDeadAt + 1.5f) { return; }
		}
		else if (StoreRigLive < 3.f) { return; }
		StoreRigT = 0.f; StoreRigStep = 0; StoreRigFire = 0; StoreRigAlt = 0; StoreRigOpenFrames = 0; StoreRigHeldUntil = -1.f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] 始め（実キーの口 = PlayerController::InputKey・カーソル = SetMouseLocation）"));
	}
	StoreRigT += Dt;
	struct FStep { float T; int32 Kind; FKey K; float Dur; int32 At; const TCHAR* Name; };
	// Kind 0 = キー（Dur 秒 押す）/ 1 = カーソルを品（At 0〜2）か予約の口（10〜12）の真ん中へ / 2 = 終わり
	static const FStep Steps[] = {
		{ 0.0f,  0, EKeys::R,                0.10f, 0,  TEXT("R（開く）") },
		{ 1.0f,  0, EKeys::Two,              0.10f, 0,  TEXT("2 のタップ（選ぶ）") },
		{ 2.0f,  0, EKeys::Escape,           0.10f, 0,  TEXT("Esc（閉じる・タイトルへ戻る？は出ない）") },
		{ 3.0f,  0, EKeys::One,              1.00f, 0,  TEXT("1 の長押し 1.0 秒（輪 → 光る）") },
		{ 5.0f,  0, EKeys::R,                0.10f, 0,  TEXT("R（開く）") },
		{ 5.5f,  1, EKeys::Invalid,          0.f,   2,  TEXT("カーソル → 3 番の品") },
		{ 6.0f,  0, EKeys::RightMouseButton, 1.00f, 0,  TEXT("右の長押し 1.0 秒（3 番を予約）") },
		{ 7.5f,  1, EKeys::Invalid,          0.f,   1,  TEXT("カーソル → 2 番の品") },
		{ 8.0f,  0, EKeys::LeftMouseButton,  1.00f, 0,  TEXT("左の長押し 1.0 秒（輪 → 光る・射撃は出ない）") },
		{ 9.5f,  1, EKeys::Invalid,          0.f,   10, TEXT("カーソル → 予約の口 1") },
		{ 10.0f, 0, EKeys::RightMouseButton, 1.00f, 0,  TEXT("右の長押し 1.0 秒（口の品の予約を外す）") },
		{ 11.5f, 0, EKeys::G,                1.00f, 0,  TEXT("G の長押し 1.0 秒（基金の帯）") },
		{ 13.0f, 0, EKeys::G,                0.10f, 0,  TEXT("G のタップ（区切り 1 つ）") },
		{ 14.0f, 0, EKeys::Escape,           0.10f, 0,  TEXT("Esc（閉じる）") },
		{ 15.0f, 0, EKeys::Escape,           0.10f, 0,  TEXT("Esc（閉じた後 = 陽性対照 = タイトルへ戻る？が出る）") },
		{ 15.6f, 0, EKeys::Escape,           0.10f, 0,  TEXT("Esc（戻る？をやめる）") },
		{ 16.5f, 2, EKeys::Invalid,          0.f,   0,  TEXT("終わり") },
	};
	if (StoreRigHeldUntil >= 0.f)
	{
		if (StoreRigT >= StoreRigHeldUntil) { PC->InputKey(FInputKeyParams(StoreRigHeld, IE_Released, 0.0, false)); StoreRigHeldUntil = -1.f; }
		else { PC->InputKey(FInputKeyParams(StoreRigHeld, IE_Repeat, 1.0, false)); }
	}
	if (XGearCCCfg::StoreOpen())
	{
		++StoreRigOpenFrames;
		if (P->Move->bFire) { ++StoreRigFire; }
		if (P->Move->bSkillAlt) { ++StoreRigAlt; }
	}
	while (StoreRigStep < int32(UE_ARRAY_COUNT(Steps)) && StoreRigT >= Steps[StoreRigStep].T)
	{
		const FStep& S = Steps[StoreRigStep++];
		if (S.Kind == 0)
		{
			if (StoreRigHeldUntil >= 0.f) { PC->InputKey(FInputKeyParams(StoreRigHeld, IE_Released, 0.0, false)); }
			StoreRigHeld = S.K; StoreRigHeldUntil = StoreRigT + S.Dur;
			PC->InputKey(FInputKeyParams(S.K, IE_Pressed, 1.0, false));
			UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] %.1f 秒 %s"), S.T, S.Name);
			if (GXGearCCStoreRig == 2) { UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] 倒れ中 %s ｜ %.1f 秒"), P->bDead ? TEXT("はい") : TEXT("いいえ"), S.T); }   // 🔴 段 C
		}
		else if (S.Kind == 1)
		{
			const FVector4f R = XGearCCCfg::StoreRect(S.At);
			const int32 X = FMath::RoundToInt((R.X + R.Z) * 0.5f), Y = FMath::RoundToInt((R.Y + R.W) * 0.5f);
			PC->SetMouseLocation(X, Y);
			float Mx = -1.f, My = -1.f;
			const bool bOk = PC->GetMousePosition(Mx, My);
			UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] %.1f 秒 %s = カーソルを (%d, %d) へ ｜ 読み戻し %s (%.0f, %.0f)"), S.T, S.Name, X, Y, bOk ? TEXT("在る") : TEXT("無い"), Mx, My);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] 終わり ｜ 開いていたフレーム %d・その間の射撃の入力 %d フレーム・右クリックの技の入力 %d フレーム"), StoreRigOpenFrames, StoreRigFire, StoreRigAlt);
			GXGearCCStoreRig = 0;
			StoreRigT = -1.f; StoreRigLive = 0.f; StoreRigDeadAt = -1.f; StoreRigKillN = 0;
		}
	}
}

// ════ 🔴 HUD4 段 D（Ric 2026-12-14・docs/94 §2.18）: 作戦会議 = 前のロール選択の段（EStage::RoleSelect）を置き換える（口 xgear.CCMeet 0 = 前のロール選択）════
//   入力（実キーの口）= 札のクリック = ロール / Space か準備完了の札 = 準備完了（もう一度で取り消し）/ 1〜8 か棚のクリック = ステッカーを選ぶ → 盤面を左クリックで置く /
//   盤面を左の長押し = 軌道（離すと先に矢印）/ 右クリック = 指した自分の物を 1 つ消す / Z = 1 つ戻す / C = 自分の物を全部消す / Esc = 試合の用意へ戻る。
//   時計 = 60 秒（xgear.CCMeetSec）・味方の人が全員 準備完了 = 残り 5 秒（xgear.CCMeetShortSec）・bot はいつも準備完了。0 秒 = 出撃（StartFlowMatch）。
//   ロール = 1 チームで被らない・人が優先・bot が譲る（選んだロールを持つ bot は、自分が前に持っていたロール = 無ければ空いたロールへ）・時間切れで選んでいない = 空きを当てる。
void AXGearCCGameMode::MeetTakeRole(int32 R, const TCHAR* Why)
{
	R = FMath::Clamp(R, 0, RoleCount() - 1);
	const int32 Prev = XGearCCMeet::MyRole();
	if (Prev == R) { return; }
	FString Yield = TEXT("なし");
	for (AXGearCCPawn* D : Dummies)
	{
		if (!D || D->bIsDecoy || D->Team != PlayerTeam || D->RoleIdx != R) { continue; }
		int32 To = Prev;
		if (To < 0)
		{
			// 空いたロール（味方の bot が持っていない・R でない）= 出撃点の役（アサルト）を先に
			TSet<int32> Held;
			for (AXGearCCPawn* E : Dummies) { if (E && !E->bIsDecoy && E->Team == PlayerTeam && E != D) { Held.Add(E->RoleIdx); } }
			for (int32 c : { 0, 1, 2, 3, 4 }) { if (c != R && c < RoleCount() && !Held.Contains(c)) { To = c; break; } }
		}
		if (To < 0) { continue; }
		D->RoleIdx = To;
		D->GearKey = GearKeyForRole(To);
		D->ApplyGear(D->GearKey);
		D->ApplyRole(To);
		D->ApplyTeamLook();
		Yield = FString::Printf(TEXT("%s（%s → %s）"), *D->NameTag, Roles[R].Name, Roles[To].Name);
	}
	XGearCCMeet::SetMyRole(R);
	UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] ロール = %s（%s）｜ 譲った味方の bot = %s"), Roles[R].Name, Why, *Yield);
}

void AXGearCCGameMode::MeetSyncMembers(float NowR)
{
	TArray<XGearCCMeet::FMember>& M = XGearCCMeet::Members();
	M.Reset();
	AXGearCCPawn* Me = PlayerPawn();
	XGearCCMeet::FMember Mm; Mm.Name = Me ? Me->NameTag : FString(TEXT("YOU")); Mm.Role = XGearCCMeet::MyRole(); Mm.bHuman = true; Mm.bMe = true; Mm.bReady = XGearCCMeet::MyReady(); Mm.ReadyT = XGearCCMeet::MyReadyT();
	M.Add(Mm);
	for (AXGearCCPawn* D : Dummies)
	{
		if (!D || D->bIsDecoy || D->Team != PlayerTeam || D == Me) { continue; }
		XGearCCMeet::FMember B; B.Name = D->NameTag; B.Role = D->RoleIdx; B.bHuman = false; B.bReady = true; B.ReadyT = -99.f;   // bot はいつも準備完了
		M.Add(B);
	}
}

void AXGearCCGameMode::TickMeet(float Dt, int32 Click)
{
	using namespace XGearCCFlow;
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	auto Pressed = [&](const FKey& K) { return PC && PC->WasInputKeyJustPressed(K); };
	const float NowR = GetWorld()->GetRealTimeSeconds();
	AXGearCCPawn* Me = PlayerPawn();
	if (!XGearCCMeet::Live())
	{
		XGearCCMeet::Begin(NowR, -1);
		MeetRigT = 0.f; MeetRigStep = 0;
		if (KeptRole() >= 0) { MeetTakeRole(KeptRole(), TEXT("もう一度 = 同じロール")); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] 作戦会議を始めた（%.0f 秒・味方の人が全員 準備完了 = 残り xgear.CCMeetShortSec 秒・ロール %s）"), XGearCCMeet::EndAt0() - NowR,
		       XGearCCMeet::MyRole() >= 0 ? Roles[XGearCCMeet::MyRole()].Name : TEXT("選んでいない"));
	}
	MeetSyncMembers(NowR);
	if (GXGearCCMeetRig != 0) { TickMeetRig(Dt); }
	// 札・準備完了・棚（HUD が描いた枠 = Click）
	if (Click >= 1 && Click <= 5) { MeetTakeRole(Click - 1, TEXT("札のクリック")); }
	if (Pressed(EKeys::SpaceBar) || Click == 47)
	{
		const bool bOn = !XGearCCMeet::MyReady();
		XGearCCMeet::SetMyReady(bOn, NowR);
		XGearCCMeet::Shorten(NowR, bOn);   // 味方の人 = 自分だけ（bot はいつも準備完了）= 自分の準備完了 = 全員
		UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] 準備完了 = %s（%s）→ 残り %.1f 秒"), bOn ? TEXT("押した") : TEXT("取り消した"), Click == 47 ? TEXT("札のクリック") : TEXT("Space"), XGearCCMeet::Remaining(NowR));
	}
	static const FKey SK[8] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight };
	for (int32 k = 0; k < 8; ++k)
	{
		if (Pressed(SK[k]) || Click == 51 + k)
		{
			XGearCCMeet::SetSelSticker(XGearCCMeet::SelSticker() == k ? -1 : k);
			UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] ステッカー %d を%s"), k + 1, XGearCCMeet::SelSticker() == k ? TEXT("選んだ") : TEXT("外した"));
		}
	}
	// 盤面（マウスの位置 = 盤面の絵の正方形の 0〜1）
	float Mx = -1.f, My = -1.f;
	const bool bMouse = PC && PC->GetMousePosition(Mx, My);
	const FBox2D B = XGearCCMeet::BoardRect();
	const FVector2D Bs = B.GetSize();
	const bool bOnBoard = bMouse && B.IsInside(FVector2D(Mx, My));
	const FVector2f U = bMouse ? FVector2f(float((Mx - B.Min.X) / FMath::Max(1.0, Bs.X)), float((My - B.Min.Y) / FMath::Max(1.0, Bs.Y))) : FVector2f(-1.f, -1.f);
	const FVector2f Uc(FMath::Clamp(U.X, 0.f, 1.f), FMath::Clamp(U.Y, 0.f, 1.f));
	const bool bLDown = PC && PC->IsInputKeyDown(EKeys::LeftMouseButton);
	const FString MyName = Me ? Me->NameTag : FString(TEXT("YOU"));
	if (Pressed(EKeys::LeftMouseButton) && bOnBoard && Click == 0)
	{
		if (XGearCCMeet::SelSticker() >= 0)
		{
			const int32 Kd = XGearCCMeet::SelSticker();
			XGearCCMeet::AddSticker(0, Kd, Uc, MyName, NowR);
			XGearCCMeet::SetSelSticker(-1);   // 置いたら選びを外す
			UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] ステッカー %d を置いた（%.3f, %.3f）・自分の数 %d / %d"), Kd + 1, Uc.X, Uc.Y, XGearCCMeet::CountStickers(0), XGearCCMeet::MaxStickers);
		}
		else
		{
			XGearCCMeet::AddLine(0, XGearCCMeet::MyRole(), MyName, Uc, NowR);
			UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] 線を描き始めた（%.3f, %.3f）"), Uc.X, Uc.Y);
		}
	}
	else if (bLDown && XGearCCMeet::OpenLine() >= 0 && bMouse)
	{
		XGearCCMeet::AddPoint(XGearCCMeet::OpenLine(), Uc, NowR);
	}
	if (!bLDown && XGearCCMeet::OpenLine() >= 0)
	{
		const int32 Li = XGearCCMeet::OpenLine();
		const int32 Np = XGearCCMeet::Lines().IsValidIndex(Li) ? XGearCCMeet::Lines()[Li].Pts.Num() : 0;
		XGearCCMeet::CloseLine(Li);
		UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] 線を引いた（%d 点・離した所に矢印）・自分の線 %d / %d 本・点 %d"), Np, XGearCCMeet::CountLines(0), XGearCCMeet::MaxLines, XGearCCMeet::CountPts(0));
	}
	if (Pressed(EKeys::RightMouseButton) && bOnBoard)
	{
		FString What;
		const float Ru = 30.f * XGearCCMeet::PxPerUnit() / FMath::Max(1.f, float(Bs.X));
		const bool bOk = XGearCCMeet::EraseNear(0, Uc, Ru, What);
		UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] 右クリック = %s"), bOk ? *FString::Printf(TEXT("%s を消した"), *What) : TEXT("近くに自分の物が無い"));
	}
	if (Pressed(EKeys::Z)) { FString What; const bool bOk = XGearCCMeet::Undo(0, What); UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] Z = %s"), bOk ? *FString::Printf(TEXT("%s を 1 つ戻した"), *What) : TEXT("戻す物が無い")); }
	if (Pressed(EKeys::C)) { const int32 N = XGearCCMeet::ClearMine(0); UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] C = 自分の物を全部消した（%d 個）"), N); }
	// 自分のポインター（盤面の上にある間・押している間は指先に輪）
	{
		TArray<XGearCCMeet::FPtr>& Ps = XGearCCMeet::Ptrs();
		XGearCCMeet::FPtr* Mine = nullptr;
		for (XGearCCMeet::FPtr& P : Ps) { if (P.Owner == 0) { Mine = &P; break; } }
		if (!Mine) { XGearCCMeet::FPtr N; N.Owner = 0; Mine = &Ps[Ps.Add(N)]; }
		Mine->Name = MyName; Mine->Role = XGearCCMeet::MyRole(); Mine->P = Uc; Mine->bDown = bLDown && bOnBoard; Mine->bOn = bOnBoard;
		if (PC) { PC->CurrentMouseCursor = bOnBoard ? EMouseCursor::None : EMouseCursor::Default; }   // 盤面の上 = 自分のポインター（矢印 + 名前の札）を描く
	}
	// 出撃 / 戻る
	if (XGearCCMeet::Remaining(NowR) <= 0.f)
	{
		int32 R = XGearCCMeet::MyRole();
		if (R < 0)
		{
			TSet<int32> Held;
			for (AXGearCCPawn* D : Dummies) { if (D && !D->bIsDecoy && D->Team == PlayerTeam) { Held.Add(D->RoleIdx); } }
			for (int32 c : { 0, 1, 2, 3, 4 }) { if (c < RoleCount() && !Held.Contains(c)) { R = c; break; } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] 時間切れでロールを選んでいない = 空きを当てた（%s）"), Roles[FMath::Max(0, R)].Name);
		}
		if (PC) { PC->CurrentMouseCursor = EMouseCursor::Default; }
		XGearCCMeet::End(TEXT("出撃"), NowR);
		XGearCCSound::Play(XGearCCSound::EId::Confirm);
		StartFlowMatch(FMath::Max(0, R));
		return;
	}
	if (Pressed(EKeys::Escape))
	{
		if (PC) { PC->CurrentMouseCursor = EMouseCursor::Default; }
		XGearCCMeet::End(TEXT("Esc で戻る"), NowR);
		if (Front()) { XGearCCSound::Play(XGearCCSound::EId::UiBack, 1.f, nullptr, XGearCCSound::FOld::As(XGearCCSound::EId::Confirm, 0.6f)); GoFlowStage(int32(EStage::Setup), TEXT("作戦会議の Esc（試合の用意へ戻る）")); }
		else { LeaveFlowToTitle(TEXT("作戦会議の Esc")); }
	}
}

// 作戦会議の実キーのリグ（xgear.CCMeetRig 1）: 実キーの口（PlayerController::InputKey）+ カーソル（SetMouseLocation）で 1 巡。
//   札 3 → 2 キー → 盤面に置く → 線（左の長押しで動かす）→ Z で戻す → 線 → 右クリックでステッカーを消す → 5・7 を置く → C で全部 → 線 1 本とステッカー 2 つ（撮る）→ Space
void AXGearCCGameMode::TickMeetRig(float Dt)
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC) { return; }
	const FBox2D B = XGearCCMeet::BoardRect();
	if (B.GetSize().X < 10.0) { return; }   // 盤面がまだ描かれていない
	MeetRigT += Dt;
	auto At = [&](float Ux, float Uy) { const int32 X = FMath::RoundToInt(B.Min.X + B.GetSize().X * Ux), Y = FMath::RoundToInt(B.Min.Y + B.GetSize().Y * Uy); PC->SetMouseLocation(X, Y); };
	auto Card = [&](int32 N) { FVector2D C; if (XGearCCFlow::HitCenter(N, C)) { PC->SetMouseLocation(FMath::RoundToInt(C.X), FMath::RoundToInt(C.Y)); } };
	auto Key = [&](const FKey& K, bool bDown) { PC->InputKey(FInputKeyParams(K, bDown ? IE_Pressed : IE_Released, bDown ? 1.0 : 0.0, false)); };
	struct FS { float T; int32 Kind; FKey K; float U0, V0, U1, V1; const TCHAR* Name; };
	// Kind 0 = キーを押す / 1 = キーを離す / 2 = カーソルを (U0, V0) へ / 3 = 押したまま (U0, V0) → (U1, V1) へ動かす（T から 1 秒）/ 4 = カーソルを札 N（U0）の中心へ / 9 = 終わり
	static const FS Steps[] = {
		{ 0.8f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT("meet_0_open") },
		{ 1.0f, 4, EKeys::Invalid, 3.f, 0, 0, 0, TEXT("カーソル → 札 3（サポート）") }, { 1.1f, 0, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("左クリック（札 3）") }, { 1.2f, 1, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("") },
		{ 1.6f, 0, EKeys::Two, 0, 0, 0, 0, TEXT("2（守る）") }, { 1.7f, 1, EKeys::Two, 0, 0, 0, 0, TEXT("") },
		{ 2.0f, 2, EKeys::Invalid, 0.30f, 0.66f, 0, 0, TEXT("カーソル → 盤面 (0.30, 0.66)") }, { 2.1f, 0, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("左クリック（置く）") }, { 2.2f, 1, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("") },
		{ 2.45f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT("meet_1_sticker") },
		{ 2.6f, 2, EKeys::Invalid, 0.50f, 0.86f, 0, 0, TEXT("カーソル → 盤面 (0.50, 0.86)") }, { 2.7f, 0, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("左の長押し（線 1）") },
		{ 2.75f, 3, EKeys::Invalid, 0.50f, 0.86f, 0.62f, 0.52f, TEXT("動かす → (0.62, 0.52)") }, { 3.3f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT("meet_2a_drag") }, { 3.9f, 1, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("離す（線 1）") },
		{ 4.15f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT("meet_2_line") },
		{ 4.3f, 0, EKeys::Z, 0, 0, 0, 0, TEXT("Z（線 1 を戻す）") }, { 4.4f, 1, EKeys::Z, 0, 0, 0, 0, TEXT("") },
		{ 4.55f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT("meet_2b_undo") }, { 4.8f, 2, EKeys::Invalid, 0.46f, 0.86f, 0, 0, TEXT("カーソル → 盤面 (0.46, 0.86)") }, { 4.9f, 0, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("左の長押し（線 2）") },
		{ 4.95f, 3, EKeys::Invalid, 0.46f, 0.86f, 0.30f, 0.50f, TEXT("動かす → (0.30, 0.50)") }, { 6.1f, 1, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("離す（線 2）") },
		{ 6.5f, 2, EKeys::Invalid, 0.30f, 0.66f, 0, 0, TEXT("カーソル → 置いたステッカー") }, { 6.6f, 0, EKeys::RightMouseButton, 0, 0, 0, 0, TEXT("右クリック（ステッカーを消す）") }, { 6.7f, 1, EKeys::RightMouseButton, 0, 0, 0, 0, TEXT("") },
		{ 6.95f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT("meet_3_erased") },
		{ 7.1f, 0, EKeys::Five, 0, 0, 0, 0, TEXT("5（敵）") }, { 7.2f, 1, EKeys::Five, 0, 0, 0, 0, TEXT("") },
		{ 7.4f, 2, EKeys::Invalid, 0.55f, 0.30f, 0, 0, TEXT("カーソル → 盤面 (0.55, 0.30)") }, { 7.5f, 0, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("左クリック（置く）") }, { 7.6f, 1, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("") },
		{ 8.0f, 0, EKeys::C, 0, 0, 0, 0, TEXT("C（自分の物を全部消す）") }, { 8.1f, 1, EKeys::C, 0, 0, 0, 0, TEXT("") },
		{ 8.35f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT("meet_4_cleared") },
		{ 8.5f, 2, EKeys::Invalid, 0.52f, 0.87f, 0, 0, TEXT("カーソル → 盤面 (0.52, 0.87)") }, { 8.6f, 0, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("左の長押し（線 3 = 残す）") },
		{ 8.65f, 3, EKeys::Invalid, 0.52f, 0.87f, 0.70f, 0.40f, TEXT("動かす → (0.70, 0.40)") }, { 9.8f, 1, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("離す（線 3）") },
		{ 10.1f, 0, EKeys::One, 0, 0, 0, 0, TEXT("1（攻める）") }, { 10.2f, 1, EKeys::One, 0, 0, 0, 0, TEXT("") },
		{ 10.4f, 2, EKeys::Invalid, 0.70f, 0.36f, 0, 0, TEXT("カーソル → 盤面 (0.70, 0.36)") }, { 10.5f, 0, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("左クリック（置く）") }, { 10.6f, 1, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("") },
		{ 10.9f, 0, EKeys::Six, 0, 0, 0, 0, TEXT("6（待ち伏せ）") }, { 11.0f, 1, EKeys::Six, 0, 0, 0, 0, TEXT("") },
		{ 11.2f, 2, EKeys::Invalid, 0.34f, 0.40f, 0, 0, TEXT("カーソル → 盤面 (0.34, 0.40)") }, { 11.3f, 0, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("左クリック（置く）") }, { 11.4f, 1, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT("") },
		{ 11.8f, 2, EKeys::Invalid, 0.60f, 0.62f, 0, 0, TEXT("カーソル → 盤面 (0.60, 0.62)（ポインター）") },
		{ 12.5f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT("meet_5_marks") },
		{ 16.0f, 0, EKeys::SpaceBar, 0, 0, 0, 0, TEXT("Space（準備完了）") }, { 16.1f, 1, EKeys::SpaceBar, 0, 0, 0, 0, TEXT("") },
		{ 16.6f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT("meet_6_ready") },
		{ 16.7f, 9, EKeys::Invalid, 0, 0, 0, 0, TEXT("終わり") },
	};
	// 動かしている間（Kind 3）= 1 秒で (U0, V0) → (U1, V1)
	if (MeetRigMoveI >= 0)
	{
		const FS& S = Steps[MeetRigMoveI];
		const float A = FMath::Clamp((MeetRigT - S.T) / 1.0f, 0.f, 1.f);
		const float Ue = FMath::Lerp(S.U0, S.U1, A), Ve = FMath::Lerp(S.V0, S.V1, A) + 0.06f * FMath::Sin(A * UE_PI);   // 少し弧にする
		At(Ue, Ve);
		if (A >= 1.f) { MeetRigMoveI = -1; }
	}
	while (MeetRigStep < int32(UE_ARRAY_COUNT(Steps)) && MeetRigT >= Steps[MeetRigStep].T)
	{
		const FS& S = Steps[MeetRigStep];
		const int32 I = MeetRigStep++;
		if (S.Kind == 0) { Key(S.K, true); }
		else if (S.Kind == 1) { Key(S.K, false); }
		else if (S.Kind == 2) { At(S.U0, S.V0); }
		else if (S.Kind == 3) { MeetRigMoveI = I; }
		else if (S.Kind == 4) { Card(FMath::RoundToInt(S.U0)); }
		else if (S.Kind == 5) { FlowShot(S.Name); continue; }
		else if (S.Kind == 9) { /* 🔴 口は戻さない = 導線の台本が会議の中で動き出さない（shot_Dr2 = 札 4 と Space で準備完了を取り消した）*/ }
		if (S.Name[0] != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-MEET-RIG] %.2f 秒 %s"), S.T, S.Name); }
	}
}

// 🔴 RI1 段 4 の試しの命令（サーバー・スタンドアロン・開発の版だけ）: xgear.CCRdmHash <額> [名札の一部] / xgear.CCRdmGive <鍵> [名札の一部]
//    名札が無い = 人が乗っている機体の全部（居なければ全機）。規則の買う道（RdmBuy）をそのまま通る
void AXGearCCGameMode::RigRdmCmd(const TCHAR* Verb, const TArray<FString>& Args)
{
#if !UE_BUILD_SHIPPING
	if (!Rules || Args.Num() < 1) { UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] 命令 %s: 規則が無いか引数が無い"), Verb); return; }
	bool bAnyHuman = false;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (!It->bIsDecoy && It->IsPlayerControlled()) { bAnyHuman = true; } }
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->bIsDecoy) { continue; }
		if (Args.Num() >= 2 ? It->NameTag.Contains(Args[1]) : (!bAnyHuman || It->IsPlayerControlled())) { Rules->RigRdm(*It, Verb, Args[0]); }
	}
#endif
}
#if !UE_BUILD_SHIPPING
static FAutoConsoleCommandWithWorldAndArgs CmdXGearCCRdmHash(TEXT("xgear.CCRdmHash"), TEXT("CC RI1 段 4 の試しの命令（開発の版だけ）: xgear.CCRdmHash <額> [名札の一部] = 残高を足す（負で引く）"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World) { if (AXGearCCGameMode* Gm = World ? World->GetAuthGameMode<AXGearCCGameMode>() : nullptr) { Gm->RigRdmCmd(TEXT("hash"), Args); } }));
static FAutoConsoleCommandWithWorldAndArgs CmdXGearCCRdmGive(TEXT("xgear.CCRdmGive"), TEXT("CC RI1 段 4 の試しの命令（開発の版だけ）: xgear.CCRdmGive <鍵> [名札の一部] = 品を払わずに渡す（買った時と同じ道）"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World) { if (AXGearCCGameMode* Gm = World ? World->GetAuthGameMode<AXGearCCGameMode>() : nullptr) { Gm->RigRdmCmd(TEXT("give"), Args); } }));
#endif
