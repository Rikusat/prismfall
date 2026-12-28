#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"
#include "XGearCCPawn.h"
#include "XGearCCFrameRec.h"   // LOAD1（計器）
#include "XGearCCProbe.h"      // PKG1（計器）
#include "XGearCCVfx.h"   // 段 6 c: 撃破の効果
#include "XGearCCFx2.h"  // P1 VFX + 手触り（docs/78 §5z-8）
#include "GameFramework/PlayerState.h"
#include "XGearCCFlow.h"   // 🔴 段 6: 導線の段（ロール選択とリザルトの間は止める）
#include "XGearCCExt.h"
#include "XGearGTProbe.h"
#include "XGearCCBoard.h"          // 🔴 完成フェーズ 段 1 ④-1: 盤面の表（サーバーにもクライアントにも在る）
#include "XGearCCCfg.h"            // 🔴 完成フェーズ 段 1 ④-1: 挙動の組・エイム・灯の設定
#include "XGearLookLA.h"           // L-A ビット 16（挙動）
#include "XGearLookLB.h"           // 機体の影（Ric 2026-11-13）
#include "XGearTuning.h"           // L-A の値（XGearTuning::LA::CC）
#include "XGearCCMovement.h"
#include "XGearCCNet.h"            // 🔴 完成フェーズ 段 2: 網
#include "XGearCCBoardView.h"      // 予測を始める前に、盤面の見えの最初の適用を待つ
#include "XGearCCCombatView.h"     // 🔴 段 3: 見せ弾
#include "XGearCCSimStat.h"
#include "XGearCCGameState.h"
#include "XGearCCTeamState.h"
#include "XGearCCDrone.h"
#include "XGearCCWall.h"
#include "XGearCCTestRi.h"     // RI1 段 2: 形 A の 3 行（手元の自機の行 [CC-RICLI]・開発の版だけ = 製品の版では空の関数）
#include "XGearCCTestWall.h"   // RI1 段 1d: 壁の当たりの計器
#include "Engine/NetDriver.h"
#include "Engine/NetConnection.h"
#include "Net/UnrealNetwork.h"
#include "XGearCCTuning.h"
#include "XGearCCSound.h"       // RI1 段 4・ビルド 3: ストアの操作の音（仮 = 在る UI の音）
#include "XGearLook.h"          // 世界の見え（質感の版）= 全モード共通（docs/78 §3.0 の ①）
#include "XGearShell.h"         // シェルの状態を読むだけ（確認部屋 / 試合 以外は止まる）
#include "XGearSpringArm.h"     // 前後の遅れを打ち消すアーム（部品）
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "TimerManager.h"
#include "Engine/OverlapResult.h"   // 🔴 tune9 段 2: 他機の姿の壁の入り（FOverlapResult の完全型）
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"   // 🔴 C-4H 段 5: 測る用の真っ黒の材（xgear.CCShipHide 3）
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"   // 段 7: チームの縁の光
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "HAL/IConsoleManager.h"
#include "UObject/ConstructorHelpers.h"

using namespace XGearCC;

// ---- カメラの CFG（-1 = XGearCCTuning の値）。Ric が部屋で動かす ----
static float GXGearCCCamArmK = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCamArmK(TEXT("xgear.CCCamArmK"), GXGearCCCamArmK,
	TEXT("CC: カメラのアーム長 = これ × max(船幅, 0.6 × 船長)（-1 = 既定 1.5）"));
static float GXGearCCCamHeight = -999.f;
static FAutoConsoleVariableRef CVarXGearCCCamHeight(TEXT("xgear.CCCamHeight"), GXGearCCCamHeight,
	TEXT("CC: カメラの注視点の高さ m（-999 = 既定 0.45）"));
static float GXGearCCCamPitch = -999.f;
static FAutoConsoleVariableRef CVarXGearCCCamPitch(TEXT("xgear.CCCamPitch"), GXGearCCCamPitch,
	TEXT("CC: カメラのピッチ °（-999 = 既定 -8）"));
static float GXGearCCCamFov = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCamFov(TEXT("xgear.CCCamFov"), GXGearCCCamFov,
	TEXT("CC: カメラの画角 °（-1 = 既定 88）"));
// 🔴 C-4H 段 3（Ric 2026-11-17「着地」）: 着地の沈み = 胴体（見た目の根）だけが沈んで戻る。当たりの箱・カメラ・位置は動かない = 見た目だけ。
//    下向きの初速 = 着く前の落ちる速さ × 0.35（上限 8 m/s）× この倍率 → 臨界減衰のばね（ω 12）= 0.08 秒で最も沈み、約 0.4 秒で戻る（25m 落ちて ≈ 23cm）
// 🔴 C-4H 段 3: 落ちている間のカメラ = 位置の遅れの速さ（既定 30 = 25m の降下で機体の 0.7m 上 = 画の下の内）。着地の後 0.5 秒で前の遅れ（9）へ戻す。0 = 前のまま
static float GXGearCCFallCamLag = 30.f;
static FAutoConsoleVariableRef CVarXGearCCFallCamLag(TEXT("xgear.CCFallCamLag"), GXGearCCFallCamLag,
	TEXT("CC 落ちている間のカメラの位置の遅れの速さ（C-4H 段 3・既定 30 = 機体を見失わない・着地の後 0.5 秒で 9 へ戻す・0 = 前のまま 9）"));
static float GXGearCCLandSink = 1.f;
static FAutoConsoleVariableRef CVarXGearCCLandSink(TEXT("xgear.CCLandSink"), GXGearCCLandSink,
	TEXT("CC 着地の沈み（見た目だけ・C-4H 段 3）: 倍率（既定 1 = 25m の降下で ≈ 23cm・0 = 沈まない）"));
// 🔴 段 7（K10 の F 軸・G 軸）: 見えだけの 2 つの口（試合の数・判定・複製は変えない）
static int32 GXGearCCTeamRim = 1;
static FAutoConsoleVariableRef CVarXGearCCTeamRim(TEXT("xgear.CCTeamRim"), GXGearCCTeamRim,
	TEXT("CC 段 7: 機体の輪郭をチームの色で光らせる（重ね描きの材 M_CC_TeamRim・自機には付けない・xgear.CCFxLook 2 のときだけ）。1 = 既定 / 0 = 前の形"));
static float GXGearCCTeamRimK = 1.2f;
static FAutoConsoleVariableRef CVarXGearCCTeamRimK(TEXT("xgear.CCTeamRimK"), GXGearCCTeamRimK, TEXT("CC 段 7: チームの縁の光の強さ（既定 1.2・0〜2.5 に切る）"));
static int32 GXGearCCPhaseGradeSnap = 0;
static FAutoConsoleVariableRef CVarXGearCCPhaseGradeSnap(TEXT("xgear.CCPhaseGradeSnap"), GXGearCCPhaseGradeSnap,
	TEXT("CC の撮影のリグ: 1 = 相の色を移りなしで即時に切り替える（同じ瞬間を 2 つの見えで撮る）/ 0 = 既定 = 1.5 秒で移る"));
static int32 GXGearCCPhaseGrade = 1;
static FAutoConsoleVariableRef CVarXGearCCPhaseGrade(TEXT("xgear.CCPhaseGrade"), GXGearCCPhaseGrade,
	TEXT("CC 段 7: 終盤・延長・決着で画の色を区切る（カメラの後処理・1.5 秒で移る・xgear.CCFxLook 2 のときだけ）。1 = 既定 / 0 = 前の形"));
static UMaterialInterface* XGearCCTeamRimMat()
{
	static TWeakObjectPtr<UMaterialInterface> Cache;
	static bool bTried = false;
	if (!Cache.IsValid() && !bTried)
	{
		bTried = true;
		Cache = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/Materials/M_CC_TeamRim.M_CC_TeamRim"));
		if (Cache.IsValid()) { Cache->AddToRoot(); }   // 🔴 監査 段 7 b L-5: 強い参照で持つ（持つ機体が全部消えても回収されない = 次の試合でも出る）
		UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] チームの縁の光の材: %s"), Cache.IsValid() ? TEXT("読めた（/Game/XGear/Materials/M_CC_TeamRim）") : TEXT("🔴 無い = 縁の光は出ない（content の工程 24_build_cc_team_rim.py）"));
	}
	return Cache.Get();
}

// docs/93 P1 3 つ目（p223）: 色の膜の強さ（候補を同じランで並べる口・既定 = 選んだ値）
static float GXGearCCTintWash = 0.06f, GXGearCCTintWashMine = 0.0f, GXGearCCTintGlow = 5.0f, GXGearCCTintRimPow = 5.0f, GXGearCCTintRimOp = 0.8f;   // p224: t7 の候補 tE
static FAutoConsoleVariableRef CVarXGearCCTintWash(TEXT("xgear.CCTeamTintWash"), GXGearCCTintWash, TEXT("CC docs/93 P1: 機体の色の膜の濃さ（他機・0〜1）"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCTintWashMine(TEXT("xgear.CCTeamTintWashMine"), GXGearCCTintWashMine, TEXT("CC docs/93 P1: 機体の色の膜の濃さ（自機・0〜1）"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCTintGlow(TEXT("xgear.CCTeamTintGlow"), GXGearCCTintGlow, TEXT("CC docs/93 P1: 機体の色の膜の色の明るさ"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCTintRimPow(TEXT("xgear.CCTeamTintRimPow"), GXGearCCTintRimPow, TEXT("CC docs/93 P1: 機体の色の縁の細さ（大きいほど細い）"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCTintRimOp(TEXT("xgear.CCTeamTintRimOp"), GXGearCCTintRimOp, TEXT("CC docs/93 P1: 機体の色の縁の濃さ（0〜1）"), ECVF_Cheat);
static float XGearCCTintKey() { return GXGearCCTintWash + GXGearCCTintWashMine * 7.f + GXGearCCTintGlow * 31.f + GXGearCCTintRimPow * 113.f + GXGearCCTintRimOp * 517.f + XGearCCVfx::ExpKLast() * 1009.f; }   // p235: 露出の倍率が変わったら塗り直す
// docs/93 P1 3 つ目（p219）: 半透明の色の膜 + 濃い縁（xgear.CCFxP1 のビット 4）。無ければ前の縁の光へ落ちる
static UMaterialInterface* XGearCCTeamTintMat()
{
	static TWeakObjectPtr<UMaterialInterface> Cache;
	static bool bTried = false;
	if (!Cache.IsValid() && !bTried)
	{
		bTried = true;
		Cache = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/Materials/M_CC_TeamTint.M_CC_TeamTint"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (Cache.IsValid()) { Cache->AddToRoot(); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] チームの色の膜の材: %s"), Cache.IsValid() ? TEXT("読めた（/Game/XGear/Materials/M_CC_TeamTint）") : TEXT("無い = 前の縁の光のまま（content の工程 24 を回す）"));
	}
	return Cache.Get();
}

// 🔴 p228（Ric 2026-11-23・docs/78 §5p-3）: 壁越しの味方 = 機体の影（チームの色で塗った機体の形）だけ。見えだけ・味方だけ・複製なし
static int32 GXGearCCAllySil = 1;
static FAutoConsoleVariableRef CVarXGearCCAllySil(TEXT("xgear.CCAllySil"), GXGearCCAllySil,
	TEXT("CC p228: 壁越しの味方を機体の影（チームの色のべた塗り・材 M_CC_AllySil）で見せる。1 = 既定（手前に機体が重なる間は出さない = 重さ 0）/ 2 = 画素ごとに手前の機体を除く（機体の胴体を CustomDepth に描く = +0.25 ms）/ 0 = 出さない。xgear.CCFxLook 2 のときだけ・自機と分身と敵には付けない"));
// p238（監査 β P3a B-1）: 手前の機体の輪で、敵は見通しの門を通った時だけ数える（1 = 既定）/ 0 = 直す前（陰性対照・見通しの無い敵でも影が消える）
static int32 GXGearCCAllySilFoeLos = 1;
// p240（監査 β P3a 2 巡目 L-1）: 理由の行（見通しの無い敵の名前が出る）と 10 秒の集計は、この口が 1 の時だけ出す（Cheat・既定 0 = 配る版のログに敵の名前を残さない）
static int32 GXGearCCAllySilWhy = 0;
static FAutoConsoleVariableRef CVarXGearCCAllySilWhy(TEXT("xgear.CCAllySilWhy"), GXGearCCAllySilWhy,
	TEXT("CC p240: 味方の影を出さなかった理由の行と 10 秒の集計を出す（1）/ 出さない（0 = 既定）。試しの口"), ECVF_Cheat);
// p239: 重なりの比べ方（1 = 箱の角の矩形 = 既定 / 0 = 見えの球だけ = p233 の前の作り・追いカメラの自機が画面の真ん中を全部「重なる」にした）
static int32 GXGearCCAllySilRect = 1;
static FAutoConsoleVariableRef CVarXGearCCAllySilRect(TEXT("xgear.CCAllySilRect"), GXGearCCAllySilRect,
	TEXT("CC p239: 味方の影の「手前に機体が重なる」の比べ方（1 = 箱の角の矩形 = 既定 / 0 = 見えの球だけ = 前）"));
static int32 GXGearCCSilRectPass = 0;   // 球では重なるが矩形では重ならない = 影を出せた（機体 × フレーム）
static FAutoConsoleVariableRef CVarXGearCCAllySilFoeLos(TEXT("xgear.CCAllySilFoeLos"), GXGearCCAllySilFoeLos,
	TEXT("CC p238: 味方の影を「手前の機体が重なる間は出さない」とき、敵は見えている時だけ数える（1 = 既定）/ 0 = 見通しを見ない（直す前 = 陰性対照）"), ECVF_Cheat);
static int32 GXGearCCSilFrontAlly = 0, GXGearCCSilFrontSeenFoe = 0, GXGearCCSilFrontUnseenHid = 0, GXGearCCSilFrontUnseenSkip = 0;   // 機体 × フレーム（10 秒ごとに出して 0 へ）
static float GXGearCCAllySilOp = 0.55f;
static FAutoConsoleVariableRef CVarXGearCCAllySilOp(TEXT("xgear.CCAllySilOp"), GXGearCCAllySilOp, TEXT("CC p228: 味方の影の濃さ（0〜1・既定 0.55）"));
static float GXGearCCAllySilGlow = 5.0f;
static FAutoConsoleVariableRef CVarXGearCCAllySilGlow(TEXT("xgear.CCAllySilGlow"), GXGearCCAllySilGlow, TEXT("CC p228: 味方の影の色の明るさ（既定 5 = 色の殻と同じ・盤面 B の露出）"), ECVF_Cheat);
static UMaterialInterface* XGearCCAllySilMat()
{
	static TWeakObjectPtr<UMaterialInterface> Cache;
	static bool bTried = false;
	if (!Cache.IsValid() && !bTried)
	{
		bTried = true;
		Cache = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/Materials/M_CC_AllySil.M_CC_AllySil"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (Cache.IsValid()) { Cache->AddToRoot(); }
		if (Cache.IsValid()) { UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影の材: 読めた（/Game/XGear/Materials/M_CC_AllySil）")); }
		else { UE_LOG(LogTemp, Error, TEXT("[CC-LOOK] 🔴 味方の影の材が無い（/Game/XGear/Materials/M_CC_AllySil）= 壁越しの味方は何も出ない（content の工程 24_build_cc_team_rim.py v6 を回す）")); }
	}
	return Cache.Get();
}

static int32 GXGearCCCamCollide = 1;
static FAutoConsoleVariableRef CVarXGearCCCamCollide(TEXT("xgear.CCCamCollide"), GXGearCCCamCollide,
	TEXT("CC: カメラが壁の手前で止まる（1 = 既定 / 0 = 壁を抜ける）"));
static int32 GXGearCCTilt = 1;
static FAutoConsoleVariableRef CVarXGearCCTilt(TEXT("xgear.CCTilt"), GXGearCCTilt,
	TEXT("CC: 胴体の見た目を足元の床の面に沿って傾ける（1 = 既定 / 0 = 傾けない）。当たりの箱とカメラは傾けない（C-2N-B）"));
static float GXGearCCBoostFov = -1.f;
static FAutoConsoleVariableRef CVarXGearCCBoostFov(TEXT("xgear.CCBoostFov"), GXGearCCBoostFov,
	TEXT("CC C-4H: ブースト全開で画角に足す °（-1 = 既定 8 / 0 = 画角を動かさない）。カメラの揺れは無い（docs/80 §8.1）"));
// 🔴 C-4H 段 5（Ric 2026-11-18）: ASSAULT の船体の倍率 = 乗っている画面でオペレーターと同じくらいへ縮める。見た目と当たりの箱が一緒・カメラのアームは前のまま
static float GXGearCCAssaultHullK = -1.f;
static FAutoConsoleVariableRef CVarXGearCCAssaultHullK(TEXT("xgear.CCAssaultHullK"), GXGearCCAssaultHullK,
	TEXT("CC C-4H 段 5〜6: ASSAULT の船体の倍率（-1 = 既定 = XGearCCTuning の RoleHullK = 0.84〔段 6〕/ 1 = 縮める前 / 0.3〜2 の値 = その倍率・段 5 は 0.68）。見た目と当たりの箱が一緒に縮む・カメラのアームは倍率の前の船体から（= 前のまま）"));
// 🔴 C-4H 段 8（Ric 2026-11-19）: ロールごとの船体の倍率の口 = "A:D:S:O:J"（区切り : , / 空白・−1 か空 = 役割の表 RoleHullK）。大きさを測る掃引と部屋で動かす口。
//    ASSAULT は xgear.CCAssaultHullK（前の口）も効く = この口の値（> 0）が先
static FString GXGearCCRoleHullK;
static FAutoConsoleVariableRef CVarXGearCCRoleHullK(TEXT("xgear.CCRoleHullK"), GXGearCCRoleHullK,
	TEXT("CC C-4H 段 8: ロールごとの船体の倍率 = A:D:S:O:J（ASSAULT・DEFENDER・SUPPORT・OPERATOR・JAMMER の順・−1 = 表 RoleHullK・0.3〜2）。例 -1:0.9:-1:-1:0.85"));
static float RoleHullKFromCvar(int32 R)
{
	static FString Cached = TEXT("<init>");
	static TArray<float> Vals;
	if (Cached != GXGearCCRoleHullK)
	{
		Cached = GXGearCCRoleHullK;
		Vals.Reset();
		TArray<FString> Parts;
		static const TCHAR* Delims[] = { TEXT(":"), TEXT(","), TEXT("/"), TEXT(" ") };
		Cached.ParseIntoArray(Parts, Delims, 4, true);
		for (const FString& S : Parts) { Vals.Add(FCString::Atof(*S)); }
	}
	return Vals.IsValidIndex(R) ? Vals[R] : -1.f;
}
// 🔴 C-4H 段 9（Ric 2026-11-19）: ロールごとのカメラのアームの倍率の口 = "A:D:S:O:J"（−1 か空 = 表 RoleCamK）。乗っているときの画面の大きさを、当たりを変えずに合わせる
static FString GXGearCCRoleCamK;
static FAutoConsoleVariableRef CVarXGearCCRoleCamK(TEXT("xgear.CCRoleCamK"), GXGearCCRoleCamK,
	TEXT("CC C-4H 段 9: ロールごとのカメラのアームの倍率 = A:D:S:O:J（−1 = 表 RoleCamK・0.3〜2・1 = 前のまま）。アーム = 1.5 × これ × max(倍率の前の船幅, 0.6 × 船長)。例 -1:-1:-1:-1:0.7"));
static float RoleCamKFromCvar(int32 R)
{
	static FString Cached = TEXT("<init>");
	static TArray<float> Vals;
	if (Cached != GXGearCCRoleCamK)
	{
		Cached = GXGearCCRoleCamK;
		Vals.Reset();
		TArray<FString> Parts;
		static const TCHAR* Delims[] = { TEXT(":"), TEXT(","), TEXT("/"), TEXT(" ") };
		Cached.ParseIntoArray(Parts, Delims, 4, true);
		for (const FString& S : Parts) { Vals.Add(FCString::Atof(*S)); }
	}
	return Vals.IsValidIndex(R) ? Vals[R] : -1.f;
}
// 🔴 tune7 段 A-7 対策 ①（Ric 2026-12-11）: ロールごとにカメラの注視点を上げる（tune8 2026-12-12 に全ロールの既定へ焼いた = 下の RoleCamUpM）。自機が画面の下へ下がり、照準（画面の真ん中）が船体から外れる。
//    照準 = 画面の真ん中・撃つ向き = カメラの真ん中の線が当たった点へ砲口から = この関係は変わらない（カメラの位置だけ上がる）
static int32 GXGearCCOpFix = 0;
static FAutoConsoleVariableRef CVarXGearCCOpFix(TEXT("xgear.CCOpFix"), GXGearCCOpFix,
	TEXT("CC Ric 2026-12-11: オペレーターとジャマーの「照準と自機の重なり」の対策。3 = 照準の近くだけ自機を透かす / 4 = 3 と同じ / 0・1 = 透かさない（既定 0）。🔴 tune8 2026-12-12: カメラの上げ幅は全ロールの既定に焼いた（A 0.15・D 0.35・S 0.30・O 0.40・J 0.20 m・H で前の視点）= 1（オペレーターとジャマーだけ上げる）は効かない。細かい数 = xgear.CCHullHole*"));
// 🔴 tune8（Ric 2026-12-12 15:07「カメラの上げ幅 A 0.15・D 0.35・S 0.30・O 0.40・J 0.20 m を既定に焼く。H の切り替えだけ残す」）
//    = 上げ幅はコードの値（組を選ぶ口 xgear.CCCamUpSet・ロールごとの口 xgear.CCRoleCamUp・測る口 xgear.CCCamUpAll は外した）。残すのは H = xgear.CCCamViewLow だけ
//    値の出どころ: O・J = Ric が tune7 で見た値・A・D・S = 枚で測って、照準の下の端から船体の上端までの空きをジャマーの +58 画素（900p）にそろえた値（tools/look/beta/tune8/scripts/t8_cam_gap.py）
static int32 GXGearCCCamViewLow = 0;
static FAutoConsoleVariableRef CVarXGearCCCamViewLow(TEXT("xgear.CCCamViewLow"), GXGearCCCamViewLow,
	TEXT("CC Ric 2026-12-12: 1 = 前の視点（カメラを上げない）/ 0 = 既定 = 上げた視点。試合中と確認部屋の H キーが入れ替える"));
static float RoleCamUpM(int32 R)
{
	static const float Baked[5] = { 0.15f, 0.35f, 0.30f, 0.40f, 0.20f };   // アサルト・ディフェンダー・サポート・オペレーター・ジャマー（m）
	if (GXGearCCCamViewLow != 0) { return 0.f; }                         // H = 前の視点（上げない）
	return (R >= 0 && R < 5) ? Baked[R] : 0.f;
}
// 🔴 tune7 段 A-7 対策 ③: 照準の近くだけ自機を透かす（手元の自機の胴体だけ）
static int32 GXGearCCHullHole = 0;
static FAutoConsoleVariableRef CVarXGearCCHullHole(TEXT("xgear.CCHullHole"), GXGearCCHullHole,
	TEXT("CC Ric 2026-12-11: 1 = 照準（画面の真ん中）の近くだけ、手元の自機の胴体を透かす（材 M_CC_HullHole = 親の材の写し + ディザ）/ 0 = 既定 = 透かさない。ほかの機体・サーバー・弾には触らない"));
static float GXGearCCHullHoleR0 = 0.035f;
static FAutoConsoleVariableRef CVarXGearCCHullHoleR0(TEXT("xgear.CCHullHoleR0"), GXGearCCHullHoleR0, TEXT("CC: 自機を透かす円の内側の半径（画面の高さの比・既定 0.035 = ここまではいちばん薄い）"));
static float GXGearCCHullHoleR1 = 0.110f;
static FAutoConsoleVariableRef CVarXGearCCHullHoleR1(TEXT("xgear.CCHullHoleR1"), GXGearCCHullHoleR1, TEXT("CC: 自機を透かす円の外側の半径（画面の高さの比・既定 0.110 = ここから外は透かさない）"));
static float GXGearCCHullHoleMin = 0.f;
static FAutoConsoleVariableRef CVarXGearCCHullHoleMin(TEXT("xgear.CCHullHoleMin"), GXGearCCHullHoleMin, TEXT("CC: 円の真ん中に残す自機の濃さ（0 = 全部抜く = 既定・0.3 = 3 割残す）"));
// 🔴 C-4H 段 5（測る用）: 胴体を隠す = 同じ框の「出す / 隠す」の差で、胴体が画面に占める画素を数える（灯・当たり・カメラは変えない）
// 🔴 docs/93 P0-1（Ric 2026-11-22）: 走行跡（光の尾 2 本 + 床の筋）= 既定で出さない。帯の材の発光が繋がっていない = 明るい床の上で黒い帯 3 本に写っていた
static int32 GXGearCCTrail = 0;
static FAutoConsoleVariableRef CVarXGearCCTrail(TEXT("xgear.CCTrail"), GXGearCCTrail,
	TEXT("CC 走行跡（L-A ビット 32 の光の尾 2 本 + 床の筋）: 0 = 出さない（既定・Ric 2026-11-22 = 黒い三本線は不要）/ 1 = 前の形（docs/70 §9）"));
static int32 GXGearCCShipHide = 0;
static FAutoConsoleVariableRef CVarXGearCCShipHide(TEXT("xgear.CCShipHide"), GXGearCCShipHide,
	TEXT("CC C-4H 段 5（測る用）: 1 = 自機の胴体を隠す / 2 = 全部の機体の胴体を隠す / 3 = 自機の胴体を真っ黒の光らない材で描く（形を切り出す）/ 0 = 既定。灯・当たり・カメラは変えない = 出す / 隠すの差 = 胴体の画素"));
static int32 GXGearCCCamCfgSerial = 0;
static FAutoConsoleCommand CmdXGearCCCamApply(TEXT("xgear.CCCamApply"),
	TEXT("CC: xgear.CCCam* を変えたあとに呼ぶ（次のフレームで反映）"),
	FConsoleCommandDelegate::CreateLambda([]() { ++GXGearCCCamCfgSerial; }));

static UStaticMesh* CCLoadMeshIn(const FString& Dir)
{
	// 素材の回（重さの名指し）: 同じ置き場の探しを覚える。前 = 機体が生まれるたび（復帰・影分身）に資産の一覧を引いていた（Insights: UAssetRegistryImpl::GetAssets の山 10 ms）
	static TMap<FString, TWeakObjectPtr<UStaticMesh>> Seen;
	if (const TWeakObjectPtr<UStaticMesh>* Hit = Seen.Find(Dir)) { if (Hit->IsValid()) { return Hit->Get(); } }
	TArray<FAssetData> Found;
	if (IAssetRegistry* AR = IAssetRegistry::Get())
	{
		AR->GetAssetsByPath(FName(*Dir), Found, true);
	}
	for (const FAssetData& A : Found)
	{
		if (A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh")))
		{
			UStaticMesh* Sm = Cast<UStaticMesh>(A.GetAsset());
			if (Sm) { Seen.Add(Dir, Sm); }
			return Sm;
		}
	}
	return nullptr;
}

AXGearCCPawn::AXGearCCPawn()
{
	PrimaryActorTick.bCanEverTick = true;

	Hull = CreateDefaultSubobject<UBoxComponent>(TEXT("Hull"));
	Hull->SetCollisionProfileName(TEXT("Pawn"));
	Hull->SetBoxExtent(FVector(160.f, 100.f, 42.f));
	SetRootComponent(Hull);

	VisRoot = CreateDefaultSubobject<USceneComponent>(TEXT("VisRoot"));
	VisRoot->SetupAttachment(Hull);

	TiltRoot = CreateDefaultSubobject<USceneComponent>(TEXT("TiltRoot"));
	TiltRoot->SetupAttachment(VisRoot);

	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(TiltRoot);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 当たりは船体の箱だけ
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Body->SetStaticMesh(Cube.Object);   // 資産が無いときの仮の形（箱）。ApplyGear が差し替える
	}

	UnderGlow = CreateDefaultSubobject<UPointLightComponent>(TEXT("UnderGlow"));
	UnderGlow->SetupAttachment(VisRoot);
	UnderGlow->SetCastShadows(false);
	UnderGlow->SetIntensity(UnderGlowLm);
	UnderGlow->SetAttenuationRadius(UnderGlowRadiusM * M2Cm);
	UnderGlow->SetSourceRadius(40.f);

	Headlight = CreateDefaultSubobject<USpotLightComponent>(TEXT("Headlight"));
	Headlight->SetupAttachment(VisRoot);
	Headlight->SetCastShadows(false);
	Headlight->SetIntensity(HeadlightLm * HeadlightOtherMul);
	Headlight->SetAttenuationRadius(HeadlightRangeM * M2Cm);
	Headlight->SetInnerConeAngle(HeadlightInnerDeg);
	Headlight->SetOuterConeAngle(HeadlightOuterDeg);
	Headlight->SetRelativeRotation(FRotator(HeadlightPitchDeg, 0.f, 0.f));

	Arm = CreateDefaultSubobject<UXGearSpringArm>(TEXT("Arm"));
	Arm->SetupAttachment(VisRoot);
	Arm->bUsePawnControlRotation = false;
	Arm->bInheritPitch = false;
	Arm->bInheritRoll = false;
	Arm->bInheritYaw = true;
	Arm->bEnableCameraLag = true;
	Arm->bEnableCameraRotationLag = true;
	Arm->CameraLagSpeed = CamLagSpeed;
	Arm->CameraRotationLagSpeed = CamRotLagSpeed;
	Arm->LagCompFwd = 1.f;                 // 前後の遅れは打ち消す（PRISMFALL の候補 4 と同じ扱い）

	Cam = CreateDefaultSubobject<UCameraComponent>(TEXT("Cam"));
	Cam->SetupAttachment(Arm);

	Move = CreateDefaultSubobject<UXGearCCMovement>(TEXT("Move"));
	Move->UpdatedComponent = Hull;

	bUseControllerRotationYaw = false;
	AutoPossessAI = EAutoPossessAI::Disabled;
	// 🔴 完成フェーズ 段 2（監査 D-2）: エンジンの既定の動きの複製は切る = 自前の姿（NetState）を 30 /s で配る。8 機 = 全員に配る
	SetReplicatingMovement(false);
	SetNetUpdateFrequency(120.f);   // 毎回り見る。配る回数は TickNet が 1/30 秒ごとに写す事で決める（下の注）
	//   // 🔴 監査 D-1: 上限 30 はサーバーの回り 60 /s の切れ目で 3 回に 1 回 = 実測 20 /s だった → 上限 40 = 2 回に 1 回 = 30 /s
	bAlwaysRelevant = true;
}

UPawnMovementComponent* AXGearCCPawn::GetMovementComponent() const
{
	return Move;
}

void AXGearCCPawn::Configure(int32 InTeam, int32 InRole, const FString& InGearKey)
{
	Team = InTeam;
	GearKey = InGearKey;
	if (HasAuthority()) { ++ConfigSerial; }   // 🔴 段 2: 設定の版（クライアントは届いてから予測を始める）
	ApplyRole(InRole);
	ApplyGear(GearKey);
	ApplyTeamLook();
}

void AXGearCCPawn::BeginPlay()
{
	Super::BeginPlay();
	ApplyRole(RoleIdx);
	// 自機の BeginPlay はフレーム 0 = 資産の登録簿がまだ答えないことがある。ここで見つからなくても行は出さない
	// （GameMode の最初の Tick と、下の再試行が入れ直す。最終の状態は GameMode の [CC-GEAR-SUM] が数える）
	ApplyGear(GearKey, true);
	ApplyCameraCfg();
	SnapToFloor();
}

void AXGearCCPawn::ApplyRole(int32 InRole)
{
	RoleIdx = FMath::Clamp(InRole, 0, RoleCount() - 1);
	// 上限は挙動の組（🔴 完成フェーズ 段 1 ④-1: XGearCCCfg = GameMode の無いクライアントにも在る。前の「GameMode が無い場面だけ表の値」の枝は外した）
	XGearCCCfg::FillMove(RoleIdx, Move);   // 🔴 C-4H: 挙動の組（xgear.CCRide / CCHand）の数を全部ここで配る
}

float AXGearCCPawn::HullK() const
{
	static_assert(UE_ARRAY_COUNT(RoleHullK) == UE_ARRAY_COUNT(Roles), "RoleHullK は役割の数だけ");
	const int32 R = FMath::Clamp(RoleIdx, 0, RoleCount() - 1);
	const float KCv = RoleHullKFromCvar(R);   // 🔴 C-4H 段 8: xgear.CCRoleHullK（> 0 のとき）
	if (KCv > 0.f) { return FMath::Clamp(KCv, 0.3f, 2.f); }
	if (R == 0 && GXGearCCAssaultHullK > 0.f) { return FMath::Clamp(GXGearCCAssaultHullK, 0.3f, 2.f); }
	return RoleHullK[R];
}

float AXGearCCPawn::CamK() const
{
	static_assert(UE_ARRAY_COUNT(RoleCamK) == UE_ARRAY_COUNT(Roles), "RoleCamK は役割の数だけ（C-4H 段 9）");
	const int32 R = FMath::Clamp(RoleIdx, 0, RoleCount() - 1);
	const float KCv = RoleCamKFromCvar(R);   // 🔴 C-4H 段 9: xgear.CCRoleCamK（> 0 のとき）
	if (KCv > 0.f) { return FMath::Clamp(KCv, 0.3f, 2.f); }
	return RoleCamK[R];
}

void AXGearCCPawn::ApplyGear(const FString& Key, bool bQuietIfMissing)
{
	const float HK = HullK();   // 🔴 C-4H 段 5: 役割の船体の倍率（見た目と当たりの箱を一緒に）
	UXGearCCBoard* CCB = UXGearCCBoard::Get(GetWorld());   // 🔴 完成フェーズ 段 1 ④-1: 機体の資産の表
	FString K = Key;
	bool bSub = false;
	if (K.IsEmpty() && CCB)
	{
		K = CCB->GearKeyForRole(RoleIdx, &bSub);
	}
	GearKey = K;
	UStaticMesh* M = K.IsEmpty() ? nullptr : CCLoadMeshIn(FString::Printf(TEXT("/Game/XGear/AI/%s"), *K));
	float YawFix = 0.f;
	const bool bHaveFix = (CCB && M) ? CCB->GearYawFix(K, YawFix) : false;
	FVector Org = FVector::ZeroVector, Ext(50.0, 31.0, 13.0);
	if (M)
	{
		Body->SetStaticMesh(M);
		const FBoxSphereBounds B = M->GetBounds();
		Org = B.Origin;
		Ext = B.BoxExtent;
		bGearLoaded = true;
	}
	else
	{
		// 仮の形（箱 100cm 立方）: ASSAULT の比（長 0.983 : 幅 0.625 : 高 0.263）に合わせる
		Ext = FVector(50.f, 50.f, 50.f);
		bGearLoaded = false;
	}
	GearYawFixDeg = YawFix;
	const float C = FMath::Abs(FMath::Cos(FMath::DegreesToRadians(YawFix)));
	const float S = FMath::Abs(FMath::Sin(FMath::DegreesToRadians(YawFix)));
	FVector Scale3(1.f);
	float ExL, ExW, ExH;
	if (M)
	{
		const float EX = float(Ext.X), EY = float(Ext.Y), EZ = float(Ext.Z);
		const float RX = C * EX + S * EY;             // 機首の向き（+X）に沿った半長
		const float RY = S * EX + C * EY;
		const float Sc = HullLongestM * HK * M2Cm / (2.f * FMath::Max3(RX, RY, EZ));
		Scale3 = FVector(Sc);
		ExL = RX * Sc; ExW = RY * Sc; ExH = EZ * Sc;
	}
	else
	{
		ExL = HullLongestM * HK * M2Cm * 0.5f; ExW = ExL * (0.625f / 0.983f); ExH = ExL * (0.263f / 0.983f);
		Scale3 = FVector(ExL / 50.f, ExW / 50.f, ExH / 50.f);
	}
	const float BoxH = FMath::Max(ExH, HullMinHalfHM * M2Cm);
	Hull->SetBoxExtent(FVector(ExL, ExW, BoxH), false);
	Body->SetRelativeScale3D(Scale3);
	Body->SetRelativeRotation(FRotator(0.f, YawFix, 0.f));
	const FVector OrgS = FRotator(0.f, YawFix, 0.f).RotateVector(Org * Scale3);
	Body->SetRelativeLocation(FVector(-OrgS.X, -OrgS.Y, -OrgS.Z + double(ExH - BoxH)));
	HullLenM = 2.f * ExL / M2Cm;
	HullWidM = 2.f * ExW / M2Cm;
	HullHgtM = 2.f * ExH / M2Cm;
	AppliedHullK = HK;
	NomHullLenM = HullLenM / FMath::Max(HK, 0.01f);   // 🔴 C-4H 段 5: カメラのアームはこの（倍率の前の）船体で決める
	NomHullWidM = HullWidM / FMath::Max(HK, 0.01f);
	NomBoxHCm = FMath::Max(ExH / FMath::Max(HK, 0.01f), HullMinHalfHM * M2Cm);   // 🔴 C-4H 段 5: 倍率の前の箱の半高
	Move->HalfHeightCm = BoxH;
	Move->HalfLenCm = ExL;           // 足元の標本の位置（C-2N-B）
	Move->HalfWidCm = ExW;
	UnderGlow->SetRelativeLocation(FVector(0.f, 0.f, -BoxH + UnderGlowZM * M2Cm));
	Headlight->SetRelativeLocation(FVector(ExL - 15.f, 0.f, 0.f));
	ApplyCameraCfg();
	if (XGearCCProbe::On())
	{
		// PKG1（計器）: 機体ごとのメッシュと材（製品の版で仮の箱・既定の材になっていないかの証人）
		UMaterialInterface* M0 = Body ? Body->GetMaterial(0) : nullptr;
		XGearCCProbe::Fact(*FString::Printf(TEXT("gear %s/%s"), Roles[RoleIdx].Key, M ? *M->GetName() : TEXT("none")), FString::Printf(TEXT("役割 %s ｜ 鍵 %s ｜ メッシュ %s ｜ 材 0 = %s"), Roles[RoleIdx].Key, K.IsEmpty() ? TEXT("(無し)") : *K,
			M ? *M->GetName() : TEXT("🔴 無い（仮の箱）"), M0 ? *M0->GetName() : TEXT("(無し)")));
	}
	if (!M && bQuietIfMissing)
	{
		return;
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[CC-GEAR] %s 役割=%s 鍵=%s%s ｜ メッシュ=%s ｜ 機首の補正 %.0f°%s ｜ 船体 長 %.2f × 幅 %.2f × 高 %.2f m（最長辺 %.2fm へ等倍 ×%.3f）")
	       TEXT(" ｜ 当たりの箱 半 %.2f × %.2f × %.2f m ｜ 胴体の相対ヨー %.1f°（動かさない = 自転なし）")
	       TEXT(" ｜ 船体の倍率 ×%.3f（%s）・倍率の前 長 %.2f × 幅 %.2f m（カメラのアームはこちら）"),
	       *GetName(), Roles[RoleIdx].Key, K.IsEmpty() ? TEXT("(無し)") : *K,
	       bSub ? TEXT("（🔴 この役割の資産が無い → ASSAULT の資産で代用）") : TEXT(""),
	       M ? *M->GetName() : TEXT("🔴 無い（仮の箱）"), YawFix,
	       (M && !bHaveFix) ? TEXT("（🔴 cc_gears.txt に無い = 0 と置いた）") : TEXT(""),
	       HullLenM, HullWidM, HullHgtM, HullLongestM * HK, Scale3.X, ExL / M2Cm, ExW / M2Cm, BoxH / M2Cm,
	       BodyRelYawDeg(), HK, (RoleHullKFromCvar(RoleIdx) > 0.f) ? TEXT("xgear.CCRoleHullK") : ((RoleIdx == 0 && GXGearCCAssaultHullK > 0.f) ? TEXT("xgear.CCAssaultHullK") : TEXT("役割の表 RoleHullK")),
	       NomHullLenM, NomHullWidM);
}

// 🔴 DIST1 4（Ric 2026-12-19・docs/78 §5z-60・台帳 C-411）: 網のクライアントの他機の傾き・機首の上下（と速さで変わる上下の揺れの幅）を、届いた姿（速度と向き）から手元で作る。
//    足元の灯は作らない（サーバーでも bot は一定 = LAGlowMul の注）。1 = 作る（既定）/ 0 = 前（他機は傾かない）。[配る版で閉じた口] 配る版（旗 XGEAR_WITH_PROBE = 0）は 1 に固定。新しく配る物は無い（N-10）
#if XGEAR_WITH_PROBE
static int32 GXGearCCProxyMotion = 1;
static FAutoConsoleVariableRef CVarXGearCCProxyMotion(TEXT("xgear.CCProxyMotion"), GXGearCCProxyMotion,
	TEXT("CC DIST1（C-411）: 網のクライアントの他機の挙動（旋回の傾き・加速の機首・速さで変わる上下の揺れの幅）を、全員に届いている姿の速度と向きから作る。1 = 作る（既定）/ 0 = 前（傾き 0）。見た目だけ"));
#else
static const int32 GXGearCCProxyMotion = 1;   // [配る版で閉じた口] xgear.CCProxyMotion
#endif
#if !UE_BUILD_SHIPPING
static float GXGearCCLAMotionLog = 0.f;
static FAutoConsoleVariableRef CVarXGearCCLAMotionLog(TEXT("xgear.CCLAMotionLog"), GXGearCCLAMotionLog,
	TEXT("CC DIST1（C-411・診断だけ）: N > 0 = N 秒ごとに [LA-MOTION]（機体ごとの傾き・機首・灯の倍率・速さ・舵の利き・スロットル）。サーバーとクライアントの同じ機体を突き合わせる用。既定 0"));
#endif

float AXGearCCPawn::LAGlowMul() const
{
	// 足元の灯（エンジンの光の代わり）: スロットルに比例して強く（挙動のビット 16 が入っているとき）
	const float Base = XGearCCCfg::GlowMul();
	if (!XGearLookLA::OnFor(GetWorld(), XGearLookLA::Motion) || !Move) { return Base; }
	// 🔴 DIST1 4（C-411）: 灯はスロットル（入力）のまま = クライアントの他機は入力が届かない（N-10）= 0 = 0.8 倍で一定。
	//    実測（形 A・bot 7 機・同じ機体の 8,000 行）: サーバー（= 確認部屋と同じ道）でも bot の灯は 0.80 倍で一定（bot の入力は運動の刻みの中でだけ効き、
	//    この関数を呼ぶ前に機体の Tick が SetDrive(0) で 0 に戻す）= 一定でそろっている。速さから推すと bot の灯が明るくなってずれた（差の平均 0.26 倍）= 推さない
	return Base * (XGearTuning::LA::CC::EngineGlowIdle + (XGearTuning::LA::CC::EngineGlowFull - XGearTuning::LA::CC::EngineGlowIdle) * FMath::Clamp(Move->Throttle, 0.f, 1.f));
}

void AXGearCCPawn::ApplyCameraCfg()
{
	const float ArmK = GXGearCCCamArmK > 0.f ? GXGearCCCamArmK : CamArmK;
	const float HgtM = GXGearCCCamHeight > -900.f ? GXGearCCCamHeight : CamHeightM;
	const float Pitch = GXGearCCCamPitch > -900.f ? GXGearCCCamPitch : CamPitchDeg;
	const float Fov = GXGearCCCamFov > 0.f ? GXGearCCCamFov : CamFovDeg;
	const float CK = CamK();               // 🔴 C-4H 段 9: ロールのアームの倍率（1 = 前のまま）
	AppliedCamK = CK;
	Arm->TargetArmLength = ArmK * CK * FMath::Max(NomHullWidM, 0.6f * NomHullLenM) * M2Cm;   // 🔴 C-4H 段 5: 倍率の前の船体 = 縮めてもアームは前のまま
	// 🔴 C-4H 段 5: 根（箱の中心）は箱を縮めた分だけ床へ下がる = 注視点を (前の半高 − 今の半高) だけ上げる = 床から見て前と同じ高さ（カメラは前のまま）
	const float PivotLiftCm = FMath::Max(0.f, NomBoxHCm - (Move ? Move->HalfHeightCm : NomBoxHCm));
	const float RoleUpM = RoleCamUpM(FMath::Clamp(RoleIdx, 0, RoleCount() - 1));   // 🔴 tune7 対策 ① → tune8 で既定に焼いた: ロールごとの持ち上げ（H = 0）
	AppliedCamUp = RoleUpM;
	Arm->SetRelativeLocation(FVector(0.f, 0.f, HgtM * M2Cm + PivotLiftCm + RoleUpM * M2Cm));
	BasePivotRel = Arm->GetRelativeLocation();   // 🔴 §5t: スコープを抜けたらここへ戻す
	bScopePivotDirty = false;
	if (Arm->IsUsingAbsoluteRotation())
	{
		// 🔴 C-4H 段 5: 絶対 → 相対の切り替えは世界の変換を作り直してから（作り直さないと SetRelativeRotation が早抜けし、相対に世界のヨーが残る = ヨーが 2 倍）
		Arm->SetUsingAbsoluteRotation(false);
		Arm->UpdateComponentToWorld();
	}
	Arm->SetRelativeRotation(FRotator(Pitch, 0.f, 0.f));
	BaseArmCm = Arm->TargetArmLength;      // 🔴 C-4H: エイムとブーストの画面側はこの基底に足す
	BaseFovDeg = Fov;
	BasePitchDeg = Pitch;
	AimModeSeen = -1;                      // 基底を置き直した = エイムの側も次のフレームで掛け直す
	Arm->bDoCollisionTest = (GXGearCCCamCollide != 0);
	Arm->ProbeSize = 14.f;
	Cam->SetFieldOfView(Fov);
	CamCfgSeen = GXGearCCCamCfgSerial;
	if (IsPlayerControlled())
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[CC-CAM] アーム %.2fm（= %.2f × max(船幅 %.2f, 0.6 × 船長 %.2f)・倍率の前の船体）/ 注視点の高さ %.2fm（+ 縮めた箱の分 %.2fm = 床から前と同じ）/ ピッチ %.1f° / 画角 %.1f° / 壁で止まる=%d ｜ 船体の倍率 ×%.3f ｜ ロールのアームの倍率 ×%.3f（%s）｜ ロールの持ち上げ +%.2fm（焼いた値・H = 0）"),
		       Arm->TargetArmLength / M2Cm, ArmK * CK, NomHullWidM, NomHullLenM, HgtM, PivotLiftCm / M2Cm, Pitch, Fov, GXGearCCCamCollide, AppliedHullK, CK,
		       (RoleCamKFromCvar(FMath::Clamp(RoleIdx, 0, RoleCount() - 1)) > 0.f) ? TEXT("xgear.CCRoleCamK") : TEXT("役割の表 RoleCamK"), RoleUpM);
	}
}

void AXGearCCPawn::ApplyTeamLook()
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Pawn_ApplyTeamLook);
	// 🔴 完成フェーズ 段 1 ④-1: 色は手元の自機のチームに対する相対色（XGearCCCfg::LocalTeam = 最初のローカルのコントローラーの機体の Team・居なければ 0）
	const FLinearColor Col = bHasColorOverride ? ColorOverride : XGearCCCfg::TeamColor(Team, XGearCCCfg::LocalTeam(GetWorld()));
	LATeamCol = Col;
	const bool bMe = IsLocallyControlled();   // 🔴 監査 段 4 波 4 B-1 (d): 「自機」= この機械で操っている機体（前 = IsPlayerControlled = 人の機体なら他人の機体でも自機の灯だった）
	bLookLocalSeen = bMe;
	UnderGlow->SetLightColor(Col, true);
	UnderGlow->SetIntensity(UnderGlowLm * XGearCCCfg::GlowMul());
	const FLinearColor Hl = FMath::Lerp(Neutral, Col, HeadlightTeamMix);
	Headlight->SetLightColor(Hl, true);
	Headlight->SetIntensity(HeadlightLm * (bMe ? 1.f : HeadlightOtherMul) * XGearCCCfg::HeadMul());
	if (!bMe)
	{
		UnderGlow->SetMaxDrawDistance(LightCullM * M2Cm);
		UnderGlow->SetMaxDistanceFadeRange(50.f * M2Cm);
		Headlight->SetMaxDrawDistance(LightCullM * M2Cm);
		Headlight->SetMaxDistanceFadeRange(50.f * M2Cm);
	}
	else
	{
		UnderGlow->SetMaxDrawDistance(0.f);
		Headlight->SetMaxDrawDistance(0.f);
	}
	bLookApplied = true;   // 🔴 完成フェーズ 段 1 ④-1: 前は GameMode が居るときだけ真（居ない = 次の Tick で塗り直す）。設定は Cfg = 必ず在る
	// 🔴 段 7（K10 の F 軸）: 輪郭をチームの色で（体の材は触らない）。色分け（xgear.CCFxP1 のビット 4）= 殻の部品・自機にも付ける / ビット 4 なし = 前の重ね描き（Nanite の機体では描かれない・自機には付けない）・描かないサーバーでは作らない・影分身も同じ
	bTeamRimOn = WantTeamRim();
	bTeamTintOn = (XGearCCCfg::FxP1() & 4) != 0;
	TintKeySeen = XGearCCTintKey();   // p226（監査 L-1）: 材が無くても鍵は書く = 毎フレーム塗り直さない
	// P1 VFX（docs/78 §5z-8 ②）: 輪郭の形。0 = 何も無し / 1 = 今の色の殻（下の前からの道）/ 2 = 新しい輪郭線（外周だけ・面は塗らない）
	const int32 Ol = XGearCCFx2::OutlineFor(GetWorld(), CloakLookSeen == 2);   // 🔴 RI1 段 2c: 透明の間（自分と味方の画面）= 前の色の殻
	OutlineSeen = Ol; OutlineKeySeen = XGearCCFx2::OutlinePx() * 100.f + XGearCCFx2::OutlineGlow();
	if (Ol == 2 && bTeamRimOn && Body && GetNetMode() != NM_DedicatedServer)   // 前の形と同じ門（縁の光の口が切 = 出さない）
	{
		static TWeakObjectPtr<UMaterialInterface> OlMat;
		if (!OlMat.IsValid()) { OlMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX2/M_X1_Outline.M_X1_Outline"), nullptr, LOAD_NoWarn | LOAD_Quiet); }
		if (OlMat.IsValid())
		{
			const bool bMineO = IsLocallyControlled() && IsPlayerControlled();
			if (!OutlineMID || OutlineMID->Parent != OlMat.Get()) { OutlineMID = UMaterialInstanceDynamic::Create(OlMat.Get(), this); }
			OutlineMID->SetVectorParameterValue(TEXT("TeamColor"), Col);
			OutlineMID->SetScalarParameterValue(TEXT("Glow"), XGearCCFx2::OutlineGlow() * XGearCCVfx::ExpK(GetWorld()) * (bMineO ? 0.6f : 1.f));
			OutlineMID->SetScalarParameterValue(TEXT("ThPx"), XGearCCFx2::OutlinePx() * (bMineO ? 0.7f : 1.f));
			if (!TeamShell)
			{
				TeamShell = NewObject<UStaticMeshComponent>(this);
				TeamShell->SetupAttachment(Body);
				TeamShell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				TeamShell->SetGenerateOverlapEvents(false);
				TeamShell->SetCastShadow(false);
				TeamShell->SetCanEverAffectNavigation(false);
				TeamShell->RegisterComponent();
			}
			TeamShell->SetForceDisableNanite(true);   // 輪郭線の材（裏の面だけ・外へ押し出す）は Nanite で描けない
			if (TeamShell->GetStaticMesh() != Body->GetStaticMesh()) { TeamShell->SetStaticMesh(Body->GetStaticMesh()); }
			for (int32 mi = 0; mi < TeamShell->GetNumMaterials(); ++mi) { TeamShell->SetMaterial(mi, OutlineMID); }
			TeamShell->SetVisibility(Body->IsVisible());
			Body->SetOverlayMaterial(nullptr);
			static int32 OlLogN = 0;
			if (OlLogN < 12) { ++OlLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 新しい輪郭線を付けた %s（xgear.CCOutline 2・太さ %.1f px・明るさ %.1f）"), *GetName(), XGearCCFx2::OutlinePx(), XGearCCFx2::OutlineGlow()); }
			return;
		}
		static bool bOlWarned = false;
		if (!bOlWarned) { bOlWarned = true; UE_LOG(LogTemp, Error, TEXT("[CC-LOOK] 🔴 輪郭線の材が無い（M_X1_Outline）= 今の色の殻で出す・content の工程 30 を回す")); }
	}
	if (TeamShell) { TeamShell->SetForceDisableNanite(false); }
	if (Body && GetNetMode() != NM_DedicatedServer)
	{
		UMaterialInterface* Tint = (bTeamRimOn && bTeamTintOn && Ol != 0) ? XGearCCTeamTintMat() : nullptr;   // p219: 色の膜（半透明）。無ければ前の縁の光（xgear.CCOutline 0 = 何も付けない）
		const bool bMine = IsLocallyControlled() && IsPlayerControlled();   // p226（監査 L-4）: 人が操る手元の機体だけ（bot と分身は同じ道）
		UMaterialInterface* Rim = Tint ? Tint : ((bTeamRimOn && !bMine && Ol != 0) ? XGearCCTeamRimMat() : nullptr);
		if (Rim)
		{
			if (!TeamRimMID || TeamRimMID->Parent != Rim) { TeamRimMID = UMaterialInstanceDynamic::Create(Rim, this); }
			TeamRimMID->SetVectorParameterValue(TEXT("TeamColor"), Col);
			if (Tint)
			{
				TeamRimMID->SetScalarParameterValue(TEXT("Wash"), FMath::Clamp(bMine ? GXGearCCTintWashMine : GXGearCCTintWash, 0.f, 1.f));   // 自機 = 膜は薄く（Ric の資産の色を残す）
				TeamRimMID->SetScalarParameterValue(TEXT("NearFadeM"), bMine ? 0.f : 1.5f);      // 自機 = 近くで薄れない
				TeamRimMID->SetScalarParameterValue(TEXT("RimOp"), FMath::Clamp(GXGearCCTintRimOp, 0.f, 1.f) * (bMine ? 0.55f : 1.f));   // p225: 自機は弱く
				TeamRimMID->SetScalarParameterValue(TEXT("Glow"), FMath::Clamp(GXGearCCTintGlow, 0.f, 12.f) * XGearCCVfx::ExpK(GetWorld()));   // p235: 露出に合わせる
				TeamRimMID->SetScalarParameterValue(TEXT("RimPow"), FMath::Clamp(GXGearCCTintRimPow, 0.5f, 8.f));
				TintKeySeen = XGearCCTintKey();
			}
			TeamRimMID->SetScalarParameterValue(TEXT("Intensity"), FMath::Clamp(GXGearCCTeamRimK, 0.f, 2.5f) / (Tint ? 1.2f : 1.f));   // 色の膜 = 既定 1.2 を 1 に読む   // 監査 段 7 b L-4: 上限（敵の輪郭だけを強く光らせない）
			if (Tint)
			{
				// p222: 色の膜 = 体と同じメッシュの殻の部品に付ける（機体は Nanite = 重ね描きは描かれない。測った = t3_check.jpg）
				if (!TeamShell)
				{
					TeamShell = NewObject<UStaticMeshComponent>(this);
					TeamShell->SetupAttachment(Body);
					TeamShell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					TeamShell->SetGenerateOverlapEvents(false);
					TeamShell->SetCastShadow(false);
					TeamShell->SetCanEverAffectNavigation(false);
					TeamShell->RegisterComponent();
					static int32 ShellLogN = 0;
					if (ShellLogN < 12) { ++ShellLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 色の殻を作った %s: 当たり %d（0 = 無し）・重なり %d・登録 %d・複製 %d・影 %d"), *GetName(),
						int32(TeamShell->GetCollisionEnabled()), TeamShell->GetGenerateOverlapEvents() ? 1 : 0, TeamShell->IsRegistered() ? 1 : 0, TeamShell->GetIsReplicated() ? 1 : 0, TeamShell->CastShadow ? 1 : 0); }
				}
				if (TeamShell->GetStaticMesh() != Body->GetStaticMesh()) { TeamShell->SetStaticMesh(Body->GetStaticMesh()); }
				for (int32 mi = 0; mi < TeamShell->GetNumMaterials(); ++mi) { TeamShell->SetMaterial(mi, TeamRimMID); }
				TeamShell->SetVisibility(Body->IsVisible());
				Body->SetOverlayMaterial(nullptr);
			}
			else
			{
				if (TeamShell) { TeamShell->SetVisibility(false); }
				Body->SetOverlayMaterial(TeamRimMID);
			}
		}
		else
		{
			if (TeamShell) { TeamShell->SetVisibility(false); }
			Body->SetOverlayMaterial(nullptr);
		}
		static int32 RimLogN = 0;
		if (RimLogN < 40) { ++RimLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] チームの縁の光 %s: %s（色 %.2f %.2f %.2f）"), *GetName(), (Rim && bTeamRimOn) ? (Tint ? TEXT("付けた（色の殻）") : TEXT("付けた（重ね描き = Nanite の機体では描かれない）")) : TEXT("付けない"), Col.R, Col.G, Col.B); }
	}
}

// 🔴 p228（Ric 2026-11-23・docs/78 §5p-3）: 壁越しの味方 = 機体の影。毎フレーム（描く機械だけ）:
//    対象 = 手元のチームの味方（人が操る手元の自機・味方の影分身・敵・倒れた機体・隠した胴体は外）。
//    部品を出すのは、船体の 3 点への見通しが 1 本でも塞がれている間だけ（全部見えている味方には部品ごと出さない = 手前に立つ敵を塗らない）。
//    画素ごとの門は材（M_CC_AllySil）: 「手前の物が、機体の手前の端（ObjPos から Radius 手前）より近い」画素だけ塗る = 機体の自分の面は塗らない。
//    見通しの本数は AllyLosN / AllyLosFrame に控える = HUD（味方の名札）が同じ数を読む（線を二度引かない）。
void AXGearCCPawn::TickAllySil()
{
	UWorld* W = GetWorld();
	if (!W || GetNetMode() == NM_DedicatedServer || !Body) { return; }
	{
		// p231: どの機体の胴体も CustomDepth に描く（味方の影の材が「手前の物が機体か」を読む）。口が切なら描かない = 重さ 0
		const bool bWantCD = (GXGearCCAllySil == 2) && XGearCCCfg::FxLook() >= 2;   // p233: 画素ごとに除く方式のときだけ（既定 1 = 描かない = 重さ 0）
		if (bool(Body->bRenderCustomDepth) != bWantCD) { Body->SetRenderCustomDepth(bWantCD); }
	}
	static int32 SilShownAcc = 0, SilClearAcc = 0, SilOutAcc = 0, SilFlipLogN = 0;
	static double SilLogT = -99.0;
	// 🔴 手元の人の機体が居て、そのチームと同じときだけ（居ない間は誰にも付けない = 参加の直後・持ち主が届く前に、敵へ付く道を作らない = docs/86 N-10）
	APlayerController* PC = W->GetFirstPlayerController();
	const AXGearCCPawn* MeP = (PC && PC->IsLocalController()) ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;
	const int32 Lt = MeP ? MeP->Team : -1;
	bool bWant = GXGearCCAllySil != 0 && XGearCCCfg::FxLook() >= 2 && MeP && MeP->ConfigSerial > 0 && MeP != this && Team == Lt && !bDead && !bShipHidden && Body->IsVisible();   // p238（監査 L-3）: 手元の機体の設定が届いた後だけ
	if (bWant)
	{
		const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(W, Lt);
		if (Ts && Ts->Decoys.Contains(this)) { bWant = false; }   // 味方の影分身には付けない
	}
	FVector CamP = FVector::ZeroVector;
	FRotator CamR = FRotator::ZeroRotator;
	int32 LosN = 3;
	if (bWant)
	{
		PC->GetPlayerViewPoint(CamP, CamR);
		LosN = XGearCCVfx::HullLosN(W, this, CamP);
		AllyLosN = LosN;
		AllyLosFrame = GFrameCounter;
	}
	else { AllyLosN = -1; }
	UMaterialInterface* Mat = (bWant && LosN < 3) ? XGearCCAllySilMat() : nullptr;
	bool bFrontPawn = false;
	if (Mat && GXGearCCAllySil == 1)
	{
		// p233: この味方より手前の機体（自機・敵・味方）が画面で重なる = 影を出さない（影が手前の機体を塗らない）。角の大きさで比べる = 視野に依らない
		const FBoxSphereBounds Bs = Body->Bounds;
		const double Ds = FVector::Dist(CamP, Bs.Origin);
		const FVector FwdC = CamR.Vector();
		const FVector ToS = (Bs.Origin - CamP).GetSafeNormal();
		const double Rs = FMath::Atan2(double(Bs.SphereRadius), FMath::Max(Ds, 1.0));
		// p239: 箱の 8 つの角をカメラの座標へ移した矩形（tan の空間 = 視野に依らない）。角が 1 つでもカメラの後ろ・すぐ前なら作れない = 球で比べる
		auto TanRect = [&CamP, &CamR](const FBoxSphereBounds& B, FBox2D& Out) -> bool
		{
			Out = FBox2D(ForceInit);
			for (int32 k = 0; k < 8; ++k)
			{
				const FVector C = B.Origin + FVector((k & 1) ? B.BoxExtent.X : -B.BoxExtent.X, (k & 2) ? B.BoxExtent.Y : -B.BoxExtent.Y, (k & 4) ? B.BoxExtent.Z : -B.BoxExtent.Z);
				const FVector V = CamR.UnrotateVector(C - CamP);
				if (V.X <= 10.0) { return false; }
				Out += FVector2D(V.Y / V.X, V.Z / V.X);
			}
			return true;
		};
		FBox2D RectS(ForceInit);
		const bool bRectS = GXGearCCAllySilRect != 0 && TanRect(Bs, RectS);
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			const AXGearCCPawn* Q = *It;
			if (Q == this || !Q->Body || Q->bDead || !Q->Body->IsVisible()) { continue; }
			const FBoxSphereBounds Bq = Q->Body->Bounds;
			const double Dq = FVector::Dist(CamP, Bq.Origin);
			if (Dq >= Ds - 100.0 || FVector::DotProduct(Bq.Origin - CamP, FwdC) <= 10.0) { continue; }   // 手前で、カメラの前に居る機体だけ
			const double Ang = FMath::Acos(FMath::Clamp(FVector::DotProduct(ToS, (Bq.Origin - CamP).GetSafeNormal()), -1.0, 1.0));
			if (Ang >= Rs + FMath::Atan2(double(Bq.SphereRadius), FMath::Max(Dq, 1.0))) { continue; }
			if (bRectS)
			{
				FBox2D RectQ(ForceInit);
				if (TanRect(Bq, RectQ) && !RectS.Intersect(RectQ.ExpandBy(0.01))) { ++GXGearCCSilRectPass; continue; }   // 球では重なるが、箱の矩形は重ならない
			}
			// p238（監査 β P3a B-1）: 敵は見通しの門を通った時だけ数える（見えていない敵で影を消すと、その方位に敵が居ると教える）
			if (Q->Team == Lt) { ++GXGearCCSilFrontAlly; bFrontPawn = true; break; }   // 🔴 p243: 対象の側は ConfigSerial を見ない（bot の機体は Configure を通らない = 版 0 のまま・Team は生む前に置かれて最初の束で届く）
			if (XGearCCVfx::FoeSeen(W, Q, Lt)) { ++GXGearCCSilFrontSeenFoe; bFrontPawn = true; break; }
			static int32 SilWhyLogN = 0;
			if (GXGearCCAllySilFoeLos == 0)
			{
				if (GXGearCCAllySilWhy != 0 && SilWhyLogN < 40 && (GXGearCCSilFrontUnseenHid % 60) == 0) { ++SilWhyLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影 %s: 🔴 見通しの無い敵 %s が手前に重なる = 影を出さなかった（直す前の振る舞い・xgear.CCAllySilFoeLos 0・t %.2f）"), *GetName(), *Q->GetName(), W->GetTimeSeconds()); }
				++GXGearCCSilFrontUnseenHid; bFrontPawn = true; break;   // 直す前の振る舞い（陰性対照）
			}
			if (GXGearCCAllySilWhy != 0 && SilWhyLogN < 40 && (GXGearCCSilFrontUnseenSkip % 60) == 0) { ++SilWhyLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影 %s: 見通しの無い敵 %s が手前に重なったが数えない = 影はそのまま（p238・t %.2f）"), *GetName(), *Q->GetName(), W->GetTimeSeconds()); }
			++GXGearCCSilFrontUnseenSkip;   // 見通しの無い敵 = 数えない（影はそのまま出す）
		}
		static int32 SilFrontLogN = 0;
		if (bFrontPawn && SilFrontLogN < 30 && (!AllySil || AllySil->IsVisible())) { ++SilFrontLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影 %s: 手前に機体が重なる = 出さない（p233・xgear.CCAllySil 1・t %.2f）"), *GetName(), W->GetTimeSeconds()); }
	}
	const bool bShow = Mat != nullptr && !bFrontPawn;
	if (bShow)
	{
		if (!AllySil)
		{
			AllySil = NewObject<UStaticMeshComponent>(this);
			AllySil->SetupAttachment(Body);
			AllySil->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			AllySil->SetGenerateOverlapEvents(false);
			AllySil->SetCastShadow(false);
			AllySil->SetCanEverAffectNavigation(false);
			AllySil->RegisterComponent();
			AllySil->SetVisibility(false);   // 下の「出した」の行が最初の 1 回も出る
			static int32 SilMakeLogN = 0;
			if (SilMakeLogN < 12) { ++SilMakeLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影の部品を作った %s: 当たり %d（0 = 無し）・重なり %d・登録 %d・複製 %d・影 %d"), *GetName(),
				int32(AllySil->GetCollisionEnabled()), AllySil->GetGenerateOverlapEvents() ? 1 : 0, AllySil->IsRegistered() ? 1 : 0, AllySil->GetIsReplicated() ? 1 : 0, AllySil->CastShadow ? 1 : 0); }
		}
		bool bRepaint = false;
		if (!AllySilMID || AllySilMID->Parent != Mat) { AllySilMID = UMaterialInstanceDynamic::Create(Mat, this); bRepaint = true; }
		if (AllySil->GetStaticMesh() != Body->GetStaticMesh()) { AllySil->SetStaticMesh(Body->GetStaticMesh()); bRepaint = true; }
		if (bRepaint) { for (int32 mi = 0; mi < AllySil->GetNumMaterials(); ++mi) { AllySil->SetMaterial(mi, AllySilMID); } }
		// 機体の手前の端 = 体の部品の箱（世界の軸）の、カメラの向きへの張り出し
		const FBoxSphereBounds Bd = Body->Bounds;
		const FVector Dir = (CamP - Bd.Origin).GetSafeNormal();
		const float Rad = float(FMath::Abs(Dir.X) * Bd.BoxExtent.X + FMath::Abs(Dir.Y) * Bd.BoxExtent.Y + FMath::Abs(Dir.Z) * Bd.BoxExtent.Z);
		AllySilMID->SetVectorParameterValue(TEXT("ObjPos"), FLinearColor(float(Bd.Origin.X), float(Bd.Origin.Y), float(Bd.Origin.Z), 0.f));
		AllySilMID->SetScalarParameterValue(TEXT("Radius"), Rad);
		AllySilMID->SetVectorParameterValue(TEXT("TeamColor"), XGearCCCfg::TeamColor(Team, Lt));
		AllySilMID->SetScalarParameterValue(TEXT("Opacity"), FMath::Clamp(GXGearCCAllySilOp, 0.f, 1.f));
		AllySilMID->SetScalarParameterValue(TEXT("Glow"), FMath::Clamp(GXGearCCAllySilGlow, 0.f, 12.f) * XGearCCVfx::ExpK(W));   // p235
	}
	if (AllySil && AllySil->IsVisible() != bShow)
	{
		AllySil->SetVisibility(bShow);
		if (SilFlipLogN < 120) { ++SilFlipLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影 %s: %s（見通し %d / 3・t %.2f）"), *GetName(), bShow ? TEXT("出した") : TEXT("隠した"), LosN, W->GetTimeSeconds()); }
	}
	if (bShow) { ++SilShownAcc; } else if (bWant) { ++SilClearAcc; } else { ++SilOutAcc; }
	const double Now = FPlatformTime::Seconds();
	if (Now - SilLogT >= 10.0)
	{
		if (SilLogT > 0.0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影（p228・xgear.CCAllySil %d・濃さ %.2f）: この 10 秒の 機体 × フレーム = 影を出した %d・全部見えていて出さなかった %d・対象の外（自機・敵・分身・倒れた・切）%d ｜ 材 %s"),
				   GXGearCCAllySil, GXGearCCAllySilOp, SilShownAcc, SilClearAcc, SilOutAcc, (GXGearCCAllySil != 0) ? (XGearCCAllySilMat() ? TEXT("在る") : TEXT("🔴 無い")) : TEXT("—（切）"));
		}
		if (SilLogT > 0.0 && GXGearCCAllySilWhy != 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影を出さなかった理由（p238・この 10 秒の 機体 × フレーム）: 手前に自機か味方 %d・手前に見えている敵 %d・🔴 見通しの無い敵で隠した %d（0 が要る・xgear.CCAllySilFoeLos %d）｜ 見通しの無い敵が重なったが数えなかった %d"),
			       GXGearCCSilFrontAlly, GXGearCCSilFrontSeenFoe, GXGearCCSilFrontUnseenHid, GXGearCCAllySilFoeLos, GXGearCCSilFrontUnseenSkip);
		}
		if (GXGearCCSilRectPass > 0 && GXGearCCAllySilWhy != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影（p239・xgear.CCAllySilRect %d）: 球では重なるが箱の矩形では重ならない = 数えなかった %d（この 10 秒の 機体 × フレーム）"), GXGearCCAllySilRect, GXGearCCSilRectPass); }
		GXGearCCSilRectPass = 0;
		GXGearCCSilFrontAlly = 0; GXGearCCSilFrontSeenFoe = 0; GXGearCCSilFrontUnseenHid = 0; GXGearCCSilFrontUnseenSkip = 0;
		SilLogT = Now;
		SilShownAcc = 0; SilClearAcc = 0; SilOutAcc = 0;
	}
}

bool AXGearCCPawn::WantTeamRim() const
{
	// p219: 色の膜（ビット 4）のときは自機にも付ける
	return GXGearCCTeamRim != 0 && XGearCCCfg::FxLook() >= 2 && (!(IsLocallyControlled() && IsPlayerControlled()) || (XGearCCCfg::FxP1() & 4) != 0) && GetNetMode() != NM_DedicatedServer;
}

void AXGearCCPawn::SetHeadlightOn(bool bOn)
{
	Headlight->SetVisibility(bOn);
}

bool AXGearCCPawn::IsFrozenByShell() const
{
	// 🔴 段 6: CORE CONQUEST の導線のロール選択とリザルトの間は止まる（手元の段 = 親の機械だけ・離れたクライアントは導線の外 = Off）
	if (XGearCCFlow::IsMenu()) { return true; }   // 2026-11-24: タイトル・試合の用意・設定も（画面の段）
	// シェルが居るなら、確認部屋か試合のときだけ動く（選択画面・終了画面では止まる）。
	// シェルの凍結（SetPawnsFrozen）は AXGearPawn しか数えないので、CC の機体は自分でシェルを読む
	for (TActorIterator<AXGearShell> It(GetWorld()); It; ++It)
	{
		return !(It->IsPracticeLive() || It->IsMatchLive());
	}
	return false;
}

void AXGearCCPawn::SetDrive(float Throttle, float Steer, bool bBrake, bool bBoost)
{
	Move->Throttle = Throttle;
	Move->Steer = Steer;
	Move->bBrake = bBrake;
	Move->bBoost = bBoost;
	Move->bAimSteer = false;   // 🔴 完成フェーズ 段 1: 照準へ舵は PollInput が後から入れる（リグの SetDrive は舵をそのまま）
}

// ════ 🔴 C-4H: エイム（docs/84 §3）════
float AXGearCCPawn::ViewYawRelDeg() const
{
	return FRotator::NormalizeAxis(ViewYawW - GetActorRotation().Yaw);
}

void AXGearCCPawn::ResetAim()
{
	if (FreeLook != EFreeLook::Off || bFreeLookToggled)
	{
		EndFreeLook(TEXT("置き直し・エイムの組の切り替え"));   // 🔴 C-4H 段 2: 進行方向の固定を残さない
	}
	AimYawOffDeg = 0.f;
	AimPitchDeg = 0.f;
	bAimNoseLock = true;
	AimIdleT = 0.f;
	bAimInit = false;      // 次の TickAim でカメラの向きを船首へ置き直す（滑って戻さない）
}

void AXGearCCPawn::AimRecenter()
{
	// 中クリック: 照準を船首・基底のピッチへ。追従の時定数で戻る（置き直しと違い、滑って戻る）
	if (FreeLook == EFreeLook::On)
	{
		// 🔴 C-4H 段 2: 自由アングルの間 = 視点を船首へ（自由アングルのまま = 進行方向の固定は続く）
		FreeLookYawW = GetActorRotation().Yaw;
		FreeLookPitch = 0.f;
		++AimRecenters;
		return;
	}
	AimYawOffDeg = 0.f;
	AimPitchDeg = 0.f;
	bAimNoseLock = true;
	++AimRecenters;
}

void AXGearCCPawn::EndFreeLook(const TCHAR* Why)
{
	const bool bWas = (FreeLook != EFreeLook::Off) || bFreeLookToggled;
	FreeLook = EFreeLook::Off;
	bFreeLookWant = false;
	bFreeLookToggled = false;
	if (Move) { Move->bHeadingLock = false; }
	AimYawOffDeg = 0.f;
	AimPitchDeg = 0.f;
	bAimNoseLock = true;
	AimIdleT = 0.f;
	bAimInit = false;    // カメラは次の TickAim で船首へ置き直す
	if (bWas)
	{
		++FreeLookEnds;
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] 自由アングルを止めた（%s）= 進行方向の固定を外し、照準とカメラを船首へ"), Why);
	}
}

const TCHAR* AXGearCCPawn::FreeLookStateName() const
{
	switch (FreeLook)
	{
	case EFreeLook::On:     return TEXT("入（進行方向を固定）");
	case EFreeLook::Return: return TEXT("戻り中（カメラだけ・舵は返した）");
	default:                return TEXT("切");
	}
}

void AXGearCCPawn::TickMouseCapture()
{
	// マウスを捕まえる（カーソルを隠し、動いた量を読む）のは「エイムの組が 1 以上・自機・シェルの画面が出ていない」間だけ。
	// シェルは画面を出すときに自分でカーソルを出す（XGearShell::ShowScreen）= 画面の間はここでは触らない
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) { return; }
	const bool bStore = IsLocallyControlled() && XGearCCCfg::StoreOpen();   // 🔴 HUD4 段 B: R のストアの画面 = マウスは選ぶのに使う（カーソルを出す）
	const bool bWant = XGearCCCfg::Aim().Mode != 0 && !IsFrozenByShell() && !bStore;
	CapRetryT -= GetWorld()->GetDeltaSeconds();
	if (bWant)
	{
		// シェルのフォーカス返還（GameAndUI・カーソルは出たまま）が後から来る = カーソルが出ていたら掛け直す
		if (MouseCapState != 1 || PC->bShowMouseCursor || CapRetryT <= 0.f)
		{
			const bool bLog = (MouseCapState != 1 || PC->bShowMouseCursor);
			PC->bShowMouseCursor = false;
			FInputModeGameOnly Mode;
			PC->SetInputMode(Mode);
			MouseCapState = 1;
			CapRetryT = 1.0f;
			if (bLog)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] マウスを捕まえた（カーソルを隠す・入力 = ゲームだけ）｜ エイムの組 %s"), XGearCCCfg::Aim().Name);
			}
		}
	}
	else if (!bWant && IsLocallyControlled() && (XGearCCFlow::IsMenu() || bStore) && !PC->bShowMouseCursor)
	{
		// 🔴 段 6 ①: ロール選択とリザルト（2026-11-24 = タイトル・試合の用意・設定も）の間はカーソルを出す（クリックで選ぶ）。試合に戻ると上の枝が捕まえ直す
		MouseCapState = 0;
		PC->bShowMouseCursor = true;
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		PC->SetInputMode(Mode);
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] カーソルを出した（%s = クリックで選ぶ）"), XGearCCFlow::StageName(XGearCCFlow::Stage()));
	}
	else if (MouseCapState == 1)
	{
		MouseCapState = 0;
		if (XGearCCCfg::Aim().Mode == 0 && !IsFrozenByShell())
		{
			// エイム無し（C-4H の前）へ戻した = 前の入力の形へ（カーソルを出す）
			PC->bShowMouseCursor = true;
			FInputModeGameAndUI Mode;
			Mode.SetHideCursorDuringCapture(false);
			Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
			PC->SetInputMode(Mode);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] マウスを返した ｜ エイムの組 %s"), XGearCCCfg::Aim().Name);
	}
}

void AXGearCCPawn::TickAim(float Dt)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !Arm || !Cam) { return; }
	const FAimSet& A = XGearCCCfg::Aim();
	const float HullYaw = GetActorRotation().Yaw;
	// ---- ブーストの画面側（画角・距離。🔴 揺れは無い）。エイムの組に依らない ----
	{
		const bool bOn = Move && Move->bBoosting;
		const float Rate = bOn ? (1.f / BoostFovInSec) : (1.f / BoostFovOutSec);
		BoostVis = FMath::FInterpConstantTo(BoostVis, bOn ? 1.f : 0.f, Dt, Rate);
		const float FovAdd = (GXGearCCBoostFov >= 0.f ? GXGearCCBoostFov : BoostFovDeg) * FMath::SmoothStep(0.f, 1.f, BoostVis);
		Cam->SetFieldOfView(BaseFovDeg + FovAdd);
		Arm->TargetArmLength = BaseArmCm + BoostArmM * M2Cm * FMath::SmoothStep(0.f, 1.f, BoostVis);
	}
	// ---- 🔴 docs/78 §5t: アサルトのスコープ = 主観視点（アームを縮めて根を機首の上へ）+ 画角を絞る。毎フレーム基底から作る = 抜けると前のアーム・画角・根へ戻る ----
	{
		const float Rate = bScopeWant ? (1.f / XGearCC::Alt::ScopeInSec) : (1.f / XGearCC::Alt::ScopeOutSec);
		ScopeVis = FMath::FInterpConstantTo(ScopeVis, bScopeWant ? 1.f : 0.f, Dt, Rate);
		const float Sv = FMath::SmoothStep(0.f, 1.f, ScopeVis);
		if (Sv > 0.f)
		{
			const FVector Nose(HullLenM * M2Cm * 0.30f, 0.f, HullHgtM * M2Cm * 0.55f + 18.f);   // 機首の少し上（胴体は隠す = TickAltLook）
			Cam->SetFieldOfView(FMath::Lerp(Cam->FieldOfView, XGearCC::Alt::ScopeFovDeg, Sv));
			Arm->TargetArmLength = FMath::Lerp(Arm->TargetArmLength, 0.f, Sv);
			Arm->SetRelativeLocation(FMath::Lerp(BasePivotRel, Nose, Sv));
			bScopePivotDirty = true;
		}
		else if (bScopePivotDirty)
		{
			Arm->SetRelativeLocation(BasePivotRel);
			bScopePivotDirty = false;
			UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] スコープを抜けた: アーム %.1f m（基底 %.1f）・画角 %.1f°（基底 %.1f）・根 %.0f cm（基底 %.0f）"), Arm->TargetArmLength / M2Cm, BaseArmCm / M2Cm, Cam->FieldOfView, BaseFovDeg, Arm->GetRelativeLocation().Z, BasePivotRel.Z);
		}
	}
	if (A.Mode == 0)
	{
		if (AimModeSeen != 0)
		{
			// エイム無し = C-4H の前のカメラ（船首の後ろ・アームが船体のヨーを継ぐ・向きの遅れはアームの物）
			AimModeSeen = 0;
			if (Arm->IsUsingAbsoluteRotation())
			{
				Arm->SetUsingAbsoluteRotation(false);
				Arm->UpdateComponentToWorld();   // 🔴 C-4H 段 5: 切り替えの直後の早抜けを避ける（ApplyCameraCfg と同じ）
			}
			Arm->SetRelativeRotation(FRotator(BasePitchDeg, 0.f, 0.f));
			Cam->SetRelativeRotation(FRotator::ZeroRotator);
			ResetAim();
		}
		if (FreeLook != EFreeLook::Off || bFreeLookToggled) { EndFreeLook(TEXT("エイムの組 0 = 無し")); }
		ViewYawW = HullYaw; ViewPitch = BasePitchDeg;
		return;
	}
	if (AimModeSeen != A.Mode)
	{
		AimModeSeen = A.Mode;
		ResetAim();   // 🔴 C-4H 段 2: 自由アングルも止める（ResetAim の中）
	}
	// ---- 入力（マウスの動いた量）。🔴 リグ・框の撮影（bRigDriven）・シェルの画面の間は読まず、照準は船首・基底のまま ----
	float MX = 0.f, MY = 0.f;
	const bool bRead = !bRigDriven && !IsFrozenByShell();
	if (bRead)
	{
		// 🔴 生のカウントを読む: GetInputMouseDelta は「軸の感度 × 画角の倍率」を掛け、平滑化（bEnableMouseSmoothing）を通した値 =
		//    止めた後も値が続き、入れた量と合わない（実走 a2: 上下に 239 カウント入れて 203 を受け取った）。視点が定まらない元を入口で断つ
		if (PC->PlayerInput && !XGearCCCfg::StoreOpen() && !XGearCCCfg::MapStopsAim())   // 🔴 HUD4 段 B: R のストアの画面 = 照準は止まる（今の向きのまま）/ 🔴 HUD4b 段 H2: 全体の地図の間も
		{
			MX = PC->PlayerInput->GetRawKeyValue(EKeys::MouseX);
			MY = PC->PlayerInput->GetRawKeyValue(EKeys::MouseY);
		}
		if (ScopeVis > 0.f) { const float SensK = ScopeSensK(); MX *= SensK; MY *= SensK; }   // 🔴 §5t: スコープの間は画角の比で感度を下げる（同じ量のマウスで画面の同じ割合が動く）
		const bool bMMB = PC->IsInputKeyDown(EKeys::MiddleMouseButton);
		if (bMMB && !bPrevMMB) { AimRecenter(); }
		bPrevMMB = bMMB;
	}
	else
	{
		AimYawOffDeg = 0.f; AimPitchDeg = 0.f; bAimNoseLock = true;
		if (FreeLook != EFreeLook::Off || bFreeLookToggled) { EndFreeLook(bRigDriven ? TEXT("リグ（bRigDriven）") : TEXT("シェルの画面（Esc など）")); }
	}
	const bool bMoved = !FMath::IsNearlyZero(MX) || !FMath::IsNearlyZero(MY);
	const float Sens = XGearCCCfg::AimSensDeg();
	if (bMoved)
	{
		AimInX += MX; AimInY += MY; ++AimInFrames;
		AimIdleT = 0.f;
	}
	else if (Move && FMath::Abs(Move->YawRateDeg) >= AimRelockCalmDps)
	{
		AimIdleT = 0.f;      // 船体が回っている間は「止まっている」に数えない（保持の付き直しの条件）
	}
	else
	{
		AimIdleT += Dt;
	}
	// ---- 船体のヨーへの追従（船首に付いている間のカメラの遅れ = 前のアームの向きの遅れと同じ速さ）----
	if (!bAimInit || LagHoldFrames > 0)
	{
		FollowYawW = HullYaw;
	}
	else
	{
		FollowYawW += FRotator::NormalizeAxis(HullYaw - FollowYawW) * FMath::Clamp(Dt * CamRotLagSpeed, 0.f, 1.f);
	}
	// ---- 🔴 C-4H 段 2: 自由アングル（Shift）の入り・離し ----
	if (bRead)
	{
		if (bFreeLookWant && FreeLook != EFreeLook::On)
		{
			const bool bAgain = (FreeLook == EFreeLook::Return);
			FreeLook = EFreeLook::On;
			FreeLookYawW = bAimInit ? ViewYawW : HullYaw;                                  // いまのカメラの向きから始める（跳ばない）
			FreeLookPitch = (bAimInit ? ViewPitch : BasePitchDeg) - BasePitchDeg;
			FreeLookHull0 = HullYaw;
			FreeLookT = 0.f;
			++FreeLookStarts;
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] 自由アングル 入（%s・%s）｜ 進行方向を固定（船体の向き %.1f°）・カメラ − 船首 %+.1f° から ｜ 数 = %s（感度 %.4f °/カウント・追従 %.3f s・左右 ±%.0f°）"),
			       XGearCCCfg::FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"), bAgain ? TEXT("戻りの途中から") : TEXT("新しく"), MapYawDeg(),
			       FRotator::NormalizeAxis(FreeLookYawW - HullYaw), XGearCCCfg::FreeLookNums() == 1 ? TEXT("今のエイムの組と同じ") : TEXT("保持の組（エイム 2）"),
			       XGearCCCfg::FreeLookSens(), XGearCCCfg::FreeLookTau(), XGearCCCfg::FreeLookYawLimit());
		}
		else if (!bFreeLookWant && FreeLook == EFreeLook::On)
		{
			const int32 Ret = XGearCCCfg::FreeLookReturn();
			const float OnSec = FreeLookT;
			const float RelAtRelease = FRotator::NormalizeAxis(ViewYawW - HullYaw);
			const float PitchAtRelease = FreeLookPitch;
			if (Ret == 2)
			{
				// 船体がその向きへ向き直る: 照準を自由アングルの向きに置く（照準へ舵 = 船体がそこへ切る・ほかの組 = 視点がそのまま残る）
				const float Off = FMath::Clamp(FRotator::NormalizeAxis(FreeLookYawW - HullYaw), -A.YawLimitDeg, A.YawLimitDeg);
				AimYawOffDeg = Off;
				AimWorldYaw = HullYaw + Off;
				AimPitchDeg = FMath::Clamp(FreeLookPitch, -A.PitchDownDeg - BasePitchDeg, A.PitchUpDeg - BasePitchDeg);
				bAimNoseLock = false;
				AimIdleT = 0.f;
				FreeLook = EFreeLook::Off;
				FreeLookReturnSec = 0.f;
				++FreeLookEnds;
			}
			else
			{
				AimYawOffDeg = 0.f; AimPitchDeg = 0.f; bAimNoseLock = true; AimIdleT = 0.f;   // 照準 = 船首へ
				if (Ret == 0)
				{
					bAimInit = false;              // すぐ = カメラも次で船首へ
					FreeLook = EFreeLook::Off;
					FreeLookReturnSec = 0.f;
					++FreeLookEnds;
				}
				else
				{
					FreeLook = EFreeLook::Return;  // なめらか = カメラだけが時定数で戻る。🔴 舵は離した時に返す（戻り切るまで待たせると、振り向いた後 最大 0.6 秒 A / D が効かない）
					FreeLookT = 0.f;
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] 自由アングル 離した（戻り = %s）｜ 離したとき カメラ − 船首 %+.1f°・上下 %+.1f° ｜ 入っていた %.2f 秒・その間の船体の向きの変化 %+.2f°"),
			       XGearCCCfg::FreeLookReturnName(Ret), RelAtRelease, PitchAtRelease, OnSec, FRotator::NormalizeAxis(HullYaw - FreeLookHull0));
		}
	}
	// ---- 左右・上下の目標 ----
	float TargetYawW, TargetPitch, TauUse;
	if (FreeLook == EFreeLook::On)
	{
		// 🔴 自由アングル = 保持の組の「エイム自由」をそのまま: 視点は世界に対して持つ・マウスで動かす・船体とは独立（Ric 2026-11-17）
		const FAimSet& FS = XGearCCCfg::FreeLookSet();
		const float FSens = XGearCCCfg::FreeLookSens();
		FreeLookYawW += MX * FSens;
		const float Lim = XGearCCCfg::FreeLookYawLimit();
		if (Lim < 179.9f)
		{
			float Off = FRotator::NormalizeAxis(FreeLookYawW - HullYaw);
			if (FMath::Abs(Off) > Lim) { Off = FMath::Clamp(Off, -Lim, Lim); FreeLookYawW = HullYaw + Off; }
		}
		FreeLookPitch = FMath::Clamp(FreeLookPitch + MY * FSens * FS.PitchK, -FS.PitchDownDeg - BasePitchDeg, FS.PitchUpDeg - BasePitchDeg);
		TargetYawW = FreeLookYawW;
		TargetPitch = BasePitchDeg + FreeLookPitch;
		TauUse = XGearCCCfg::FreeLookTau();
		FreeLookT += Dt;
	}
	else
	{
		// ---- 左右（切 と 戻り中 = 前と同じ作り）----
		if (A.Mode == 2)
		{
			// 保持: マウスを動かしたら、その向きを世界に対して保つ
			if (!FMath::IsNearlyZero(MX) && bAimNoseLock)      // 🔴 外すのは左右の動きだけ（上下だけなら船首に付いたまま）
			{
				bAimNoseLock = false;
				AimWorldYaw = bAimInit ? ViewYawW : (HullYaw + AimYawOffDeg);   // いまのカメラの向きから始める（跳ばない）
			}
			if (!bAimNoseLock)
			{
				AimWorldYaw += MX * Sens;
				float Off = FRotator::NormalizeAxis(AimWorldYaw - HullYaw);
				if (FMath::Abs(Off) > A.YawLimitDeg)
				{
					Off = FMath::Clamp(Off, -A.YawLimitDeg, A.YawLimitDeg);   // 限りに当たった = 船体が照準を引きずる
					AimWorldYaw = HullYaw + Off;
				}
				AimYawOffDeg = Off;
				// 照準が船首の近くにあり、マウスも船体の向きも RelockIdleSec 止まっている = 船首に付き直す（角はそのまま持つ = 視点は跳ばない・滑らない）
				if (FMath::Abs(Off) <= A.RelockDeg && AimIdleT >= A.RelockIdleSec)
				{
					bAimNoseLock = true;
				}
				TargetYawW = AimWorldYaw;
			}
			else
			{
				TargetYawW = FollowYawW + AimYawOffDeg;
			}
		}
		else if (A.Mode == 3)
		{
			// 照準へ舵: 照準の向きは世界に対して持つ（船体がそこへ舵を切る = PollInput）。A / D を押している間は照準が船体と一緒に回る
			if (!bAimInit) { AimWorldYaw = HullYaw; }
			if (bRead && !FMath::IsNearlyZero(KeySteerIn)) { AimWorldYaw += FRotator::NormalizeAxis(HullYaw - PrevHullYaw); }
			if (bAimNoseLock) { AimWorldYaw = HullYaw; bAimNoseLock = false; }   // 中クリック・置き直し・自由アングルを離した = 船首へ
			AimWorldYaw += MX * Sens;
			float Off = FRotator::NormalizeAxis(AimWorldYaw - HullYaw);
			if (FMath::Abs(Off) > A.YawLimitDeg)
			{
				Off = FMath::Clamp(Off, -A.YawLimitDeg, A.YawLimitDeg);
				AimWorldYaw = HullYaw + Off;
			}
			AimYawOffDeg = Off;
			TargetYawW = AimWorldYaw;
		}
		else
		{
			// 船首基準（1）: 角は船体に対して持つ
			AimYawOffDeg = FMath::Clamp(AimYawOffDeg + MX * Sens, -A.YawLimitDeg, A.YawLimitDeg);
			TargetYawW = FollowYawW + AimYawOffDeg;
		}
		// ---- 上下（世界のピッチ = 基底 + 照準）----
		AimPitchDeg = FMath::Clamp(AimPitchDeg + MY * Sens * A.PitchK, -A.PitchDownDeg - BasePitchDeg, A.PitchUpDeg - BasePitchDeg);
		TargetPitch = BasePitchDeg + AimPitchDeg;
		TauUse = (FreeLook == EFreeLook::Return) ? XGearCCCfg::FreeLookReturnTau() : XGearCCCfg::AimTauSec();
	}
	PrevHullYaw = HullYaw;
	// ---- 追従（時定数・0 = 遅れなし）----
	if (!bAimInit || LagHoldFrames > 0)
	{
		ViewYawW = TargetYawW; ViewPitch = TargetPitch;
		bAimInit = true;
	}
	else
	{
		const float K = (TauUse > 1e-4f) ? (1.f - FMath::Exp(-Dt / TauUse)) : 1.f;
		ViewYawW += FRotator::NormalizeAxis(TargetYawW - ViewYawW) * K;
		ViewPitch += (TargetPitch - ViewPitch) * K;
	}
	// ---- 🔴 戻り切った = 進行方向の固定を外す（戻りの間のマウスは照準へ足してある = 画面の中心が照準のまま）----
	if (FreeLook == EFreeLook::Return)
	{
		FreeLookT += Dt;
		if (FMath::Abs(FRotator::NormalizeAxis(TargetYawW - ViewYawW)) < FreeLookDoneDeg && FMath::Abs(TargetPitch - ViewPitch) < FreeLookDoneDeg)
		{
			FreeLook = EFreeLook::Off;
			FreeLookReturnSec = FreeLookT;
			++FreeLookEnds;
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] 自由アングル 戻り切った（%.2f 秒・時定数 %.2f s）= カメラが船首へ戻った（舵は離した時に返してある）"), FreeLookT, XGearCCCfg::FreeLookReturnTau());
		}
	}
	if (Move) { Move->bHeadingLock = (FreeLook == EFreeLook::On) || bFreeLookWant; }
	// ---- カメラへ: アーム（カメラの位置）は AimArmPitchMaxDeg までしか上を向かない。それより上はカメラだけが見上げる ----
	const float ArmPitch = FMath::Min(ViewPitch, FMath::Max(AimArmPitchMaxDeg, BasePitchDeg));
	Arm->bEnableCameraRotationLag = false;      // 向きの遅れはここで持つ（アームの遅れと二重にしない）
	if (!Arm->IsUsingAbsoluteRotation())
	{
		Arm->SetUsingAbsoluteRotation(true);
		Arm->UpdateComponentToWorld();   // 🔴 C-4H 段 5: 相対 → 絶対の切り替えも作り直してから（SetWorldRotation が早抜けすると古い世界の変換が残る）
	}
	Arm->SetWorldRotation(FRotator(ArmPitch, ViewYawW, 0.f));
	Cam->SetRelativeRotation(FRotator(ViewPitch - ArmPitch, 0.f, 0.f));
	// ---- 証人（1 秒に 1 行）----
	AimLogT -= Dt;
	if (AimLogT <= 0.f)
	{
		AimLogT = 1.f;
		UE_LOG(LogTemp, Log,
		       TEXT("[CC-AIM] t=%.1f 組 %s ｜ 読む=%d（リグ %d・シェルで止まる %d）｜ 照準 左右 %+.2f° 上下 %+.2f°（船首に付く %d）｜ カメラ − 船首 %+.2f°・ピッチ %+.2f°（基底 %+.1f°）")
		       TEXT(" ｜ マウスの入力 累計 x %.1f y %.1f カウント（%d フレーム）｜ 感度 %.3f °/カウント・追従 %.3f s ｜ 中クリック %d 回 ｜ マウスの捕まえ %d ｜ 自由アングル %s（入 %d 回・直近の戻り %.2f 秒）"),
		       GetWorld()->GetTimeSeconds(), A.Name, bRead ? 1 : 0, bRigDriven ? 1 : 0, IsFrozenByShell() ? 1 : 0, AimYawOffDeg, AimPitchDeg, bAimNoseLock ? 1 : 0,
		       ViewYawRelDeg(), ViewPitch, BasePitchDeg, AimInX, AimInY, AimInFrames, Sens, TauUse, AimRecenters, MouseCapState,
		       FreeLookStateName(), FreeLookStarts, FreeLookReturnSec);
	}
}

// 🔴 監査 β §5t 破-1: 前の xgear.CCWaveLeadK（進む壁の予測の先行分の倍率）は外した = 押しの時刻は刻みの時計（状態）で両側が同じ値を読む
// ════ 🔴 docs/78 §5t: 右クリックのアビリティの手元の見え ════
float AXGearCCPawn::ScopeSensK() const
{
	const float Sv = FMath::SmoothStep(0.f, 1.f, ScopeVis);
	const float F1 = FMath::Lerp(BaseFovDeg, XGearCC::Alt::ScopeFovDeg, Sv);
	return FMath::Clamp(FMath::Tan(FMath::DegreesToRadians(F1 * 0.5f)) / FMath::Max(FMath::Tan(FMath::DegreesToRadians(BaseFovDeg * 0.5f)), 1e-3f), 0.1f, 1.f);
}

#if !UE_BUILD_SHIPPING
// 🔴 RI1 段 2c（網の監査 1 巡目 気づき 1 の陽性対照）: 1 = 「手元の人の機体が届く前」の状態を作る（透明の機体が自分と味方でも描かれない事を枚で見る）
static int32 GXGearCCCloakRigNoMe = 0;
static FAutoConsoleVariableRef CVarXGearCCCloakRigNoMe(TEXT("xgear.CCCloakRigNoMe"), GXGearCCCloakRigNoMe, TEXT("CC test rig (RI1 s2c): 1 = treat the local pawn as not yet arrived for the cloak look (all cloaked pawns are not drawn). 0 = off"), ECVF_Cheat);
#endif
// 🔴 RI1 段 5c A（DESIGN_ri1.md §16.21 C）: 出撃の前の秒読みの間の手元の門。1 = 買う長押しを始めない（TickRdmInput）/ 2 = スコープに入らない（下）/ 4 = 秒読みの間に開いた R の画面を出撃の瞬間に閉じる（実装の監査 1 巡目 4）。外す = 陰性対照（買う方はサーバーの守りだけで買えない事を見る）
#if !UE_BUILD_SHIPPING
static int32 GXGearCCPreGate = 7;
static FAutoConsoleVariableRef CVarXGearCCPreGate(TEXT("xgear.CCPreGate"), GXGearCCPreGate, TEXT("CC RI1 段 5c A の陰性対照（手元・開発の版だけ）: 出撃の前の門のビット 1 = 買う長押しを始めない / 2 = スコープに入らない / 4 = 秒読みの間に開いた R の画面を出撃で閉じる（既定 7 = 全部・0 = 外す）"), ECVF_Cheat);
#else
static const int32 GXGearCCPreGate = 7;
#endif
void AXGearCCPawn::TickAltLook(float Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Pawn_TickAltLook);
	UWorld* W = GetWorld();
	if (!W || W->GetNetMode() == NM_DedicatedServer || !Body) { return; }
	const AXGearCCGameState* GSa = AXGearCCGameState::Get(W);
	const uint8 R5 = GSa ? uint8(GSa->Rule5t & 255) : 0;
	const bool bMine = IsLocallyControlled() && IsPlayerControlled();
	// スコープ（手元の自機・アサルト）: 右クリックを押している間。EN が 0 になったら離すまで入らない（サーバーの規則と同じ決まり）
	if (bMine && Move)
	{
		const bool bHeld = Move->bSkillAlt;
		if (!bHeld) { bScopeLatch = false; }
		if (bHeld && NetSkill.EN == 0) { bScopeLatch = true; }
		const bool bWas = bScopeWant;
		const bool bPreSc = (GXGearCCPreGate & 2) != 0 && GSa && GSa->RuleRi != 0 && GSa->Phase == EXGearCCPhase::PreMatch;   // 🔴 RI1 段 5c A（§16.21 C ④）: 写しが秒読みの間から届く = 出撃の前は寄らない（前と同じ）。RuleRi 0（口 0・規則の無い世界）= 前の式のまま
		bScopeWant = (R5 & 1) != 0 && RoleIdx == 0 && bHeld && !bScopeLatch && !bDead && (StatusBits & 1) == 0 && !bPreSc && !IsFrozenByShell();   // 撮るリグ（skill:alt:0）でも入る = 枚で確かめる
		if (bScopeWant != bWas) { UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] スコープ %s（EN %d）"), bScopeWant ? TEXT("入") : TEXT("切"), int32(NetSkill.EN)); }
	}
	else { bScopeWant = false; ScopeVis = 0.f; }
	// 透明: 0 普通 / 1 敵の画面 = 何も描かない（胴体・灯・尾ごと）/ 2 味方と自分 = 胴体を隠して色の殻だけ（半透明）・前照灯なし / 3 スコープの自機 = 胴体を隠す（主観視点）
	const int32 LocalT = XGearCCCfg::LocalTeam(W);
	int32 Want = 0;
	// 🔴 RI1 段 2c（網の監査 1 巡目 気づき 1・docs/86 N-10）: 手元の人の機体と設定が届く前（と、手元に機体が無い観戦）は、透明の機体を全部「描かない」に。
	//    前 = LocalTeam が 0 を返す間、チーム 0 の透明の機体が殻で見えた（チーム 1 で入った手元に、敵の透明が自機の届くまで見える）。TickAllySil と同じ守り
	bool bLocalKnown = false;
	{
		APlayerController* PcL = W->GetFirstPlayerController();
		const AXGearCCPawn* MeL = (PcL && PcL->IsLocalController()) ? Cast<AXGearCCPawn>(PcL->GetPawn()) : nullptr;
		bLocalKnown = MeL && MeL->ConfigSerial > 0;
#if !UE_BUILD_SHIPPING
		if (GXGearCCCloakRigNoMe != 0) { bLocalKnown = false; }   // 陽性対照: 届く前の状態を作る
#endif
	}
	if (IsCloaked() && !bDead) { Want = (Team != LocalT || !bLocalKnown) ? 1 : 2; }
	else if (bMine && ScopeVis > 0.5f) { Want = 3; }
	if (Want != CloakLookSeen)
	{
		const int32 Was = CloakLookSeen;
		CloakLookSeen = Want;
		// 🔴 監査 β §5t 破-2（N-14）: 透明の隠しは手元の部品の見えで（胴体と子・灯）。アクタの隠し（bHidden）は全員へ複製される =
		//    リッスンの親の手元の見えが、離れた持ち主と味方の画面まで消していた。アクタの隠しは撃破だけ（OnRep_Dead）。光の尾は Tick で止める
		if (Want == 1) { Body->SetVisibility(false, true); }
		if (UnderGlow) { UnderGlow->SetVisibility(Want != 1); }
		if (Headlight) { Headlight->SetVisibility(Want == 0 || Want == 3); }
		if (Was == 1 && Want != 1) { if (!bShipHidden) { Body->SetVisibility(true, true); } ApplyTeamLook(); }
		else if (Want == 0 && Was > 0) { if (!bShipHidden) { Body->SetVisibility(true, true); } ApplyTeamLook(); }
		else if ((Want == 2) != (Was == 2)) { ApplyTeamLook(); }   // 🔴 RI1 段 2c: 半透明（2）へ入る・出る時に、殻の材を同じフレームで替える（1 フレームの塊を出さない）。下の Want == 2 の枝が殻を出す
		static int32 LookLogN = 0;
		if (LookLogN < 40) { ++LookLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] 見え %s: %d → %d（0 普通 / 1 敵の画面 = 描かない / 2 味方 = 半透明 / 3 スコープ）%s"), *GetName(), Was, Want, (Want == 1 && !bLocalKnown) ? TEXT(" ｜ 手元の機体が届く前 = 描かない") : TEXT("")); }
	}
	{
		// 🔴 監査 β §5t 破-3（形 A の証人）: 手元で見た他機のバリアの変わり目（AltBits 2・向き AltYaw8）。最初の 40 行
		const bool bBarNow = (AltBits & 2) != 0 && !bMine;
		if (bBarNow != bBarrierSeenLook)
		{
			bBarrierSeenLook = bBarNow;
			static int32 BarLogN = 0;
			if (BarLogN < 40) { ++BarLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] バリア %s: %s（向き %.0f°・%s）"), *GetName(), bBarNow ? TEXT("入") : TEXT("切"), float(AltYaw8) * 360.f / 256.f, (Team != LocalT) ? TEXT("敵") : TEXT("味方")); }
		}
	}
	if (Want == 2 && !bShipHidden)
	{
		Body->SetVisibility(false, false);
		// 🔴 RI1 段 2c（網の監査 1 巡目 気づき 2）: 殻の材が輪郭線の材のまま（色の膜が切 = xgear.CCFxP1 のビット 4 なし）なら出さない = 胴体を隠した殻は全面の塊になる
		if (TeamShell) { const bool bOlShell = OutlineMID && TeamShell->GetNumMaterials() > 0 && TeamShell->GetMaterial(0) == OutlineMID; TeamShell->SetVisibility(!bOlShell || XGearCCFx2::OutlineFor(W, true) == 2); }   // 口 xgear.CCCloakShell 0（直す前の見えを比べる用）の時だけは、輪郭線の殻をそのまま出す
	}
	else if (Want == 3 && !bShipHidden) { Body->SetVisibility(false, true); }
}

void AXGearCCPawn::SnapToFloor()
{
	FHitResult Hit;
	FCollisionQueryParams P(SCENE_QUERY_STAT(XGearCCSnap), false, this);
	const FVector L = GetActorLocation();
	const float Half = Hull->GetScaledBoxExtent().Z;
	bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, FVector(L.X, L.Y, L.Z + 2000.f), FVector(L.X, L.Y, L.Z - 5000.f),
	                                                 ECC_Visibility, P);
	if (!bHit)
	{
		// 🔴 C-2P: 床が見つからない = 今の高さが盤面のはるか下（空洞へ落ちた後）。盤面の上（+400m = 立った葉の頂 178m より上）から探し直す
		bHit = GetWorld()->LineTraceSingleByChannel(Hit, FVector(L.X, L.Y, 40000.f), FVector(L.X, L.Y, -10000.f), ECC_Visibility, P);
	}
	if (bHit)
	{
		float FloorZ = float(Hit.ImpactPoint.Z);
		if (UXGearCCMovement::GroundFollowOn())
		{
			// 🔴 C-2N-B: 坂の上に置くときも足元 3 × 3 点のいちばん高い床へ（真下 1 本だと前の角が坂に刺さったまま始まる）
			const UXGearCCMovement::FFloor F = Move->SampleFloor(FVector(L.X, L.Y, FloorZ + Move->HoverCm() + Half), GetActorRotation().Yaw);
			if (F.NHit > 0)
			{
				FloorZ = F.Z;
				Move->FloorNormalW = F.N;
			}
		}
		SetActorLocation(FVector(L.X, L.Y, FloorZ + Move->HoverCm() + Half), false, nullptr,
		                 ETeleportType::TeleportPhysics);
	}
}

void AXGearCCPawn::ResetSlopeStats()
{
	StallCount = 0; FallCount = 0; StallT = 0.f; bInStall = false; bFell = false;
	RampTimeS = 0.f; RampMaxSpeedMps = 0.f; RampTurnN = 0; RampTurnRSum = 0.0; RampTurnRMin = 1e9f;
	RampSpeedSamples.Reset(); RampSampleT = 0.f; SeamExcessMaxCm = 0.f; SeamExcessN = 0; bPrevLocValid = false;
}

float AXGearCCPawn::ArmTargetM() const { return Arm ? Arm->TargetArmLength / M2Cm : 0.f; }

// 🔴 C-4H 段 6: 内部の段差の帯と戻りの待ち（Ric 2026-11-18 = 遮蔽の上・結晶の輪の根元に乗るのは受け入れ。閉じ込めは 🔴）
static constexpr float FallStepMaxM = 8.0f;    // 内部の床からこの高さ以内の面 = 内部の段差（遮蔽 1.8m・結晶の輪の斜面 4.3m を見た = hatch_k084_b45 の試し 6）。床板 +25.9m・挟まり 19.8m は外
static constexpr float FallRingTolM = 3.0f;    // 内部の半径 + これ = 結晶の輪の根元〜斜面まで（ブーストの斜めは口から 7.5〜8.9m 運ばれて r 30.2〜31.7）
static constexpr float FallReturnSec = 6.0f;   // 内部の段差に着地してから内部の床へ戻るまでの待ち

bool AXGearCCPawn::InteriorFloorZM(float& OutZF) const
{
	FVector2D C = FVector2D::ZeroVector; float ZT = 0.f, ZF = 0.f, Sz = 0.f;
	if (XGearCCExt::NumHatches() > 0 && XGearCCExt::GetHatch(0, C, ZT, ZF, Sz)) { OutZF = ZF; return true; }
	return false;
}

void AXGearCCPawn::TickFallLog(float Dt)
{
	// 🔴 C-4H 段 3（Ric 2026-11-17 = 筒の撤去・自由落下）: 降下ごとに 3 行。数は動きの記録（UXGearCCMovement::BeginFall・着地）から写すだけ
	if (!Move) { return; }
	const UXGearCCBoard* CCB = UXGearCCBoard::Get(GetWorld());
	// 🔴 完成フェーズ 段 1: 「縁へ戻った」の行（下の 2 か所から呼ぶ = 出来事の番号の順に出すため）
	auto LogLipReturn = [this]()
	{
		FallLipSeen = Move->LipReturns;
		const FVector2D Q = MapXY();
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 縁へ戻った %s ｜ 落差 %.2fm（%.1fm 未満 = 降下に数えない）・位置 (%.2f, %.2f) 高さ %.2fm ｜ 落とし口 %s ｜ 支えられた刻み %d・縁から穴へ押した刻み %d"),
		       *GetName(), Move->LastLipM, 1.0f, Q.X, Q.Y, GetActorLocation().Z / M2Cm, FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : TEXT("外"), Move->FallBlockedSub, Move->FallTipSub);
		FallPostT = (Move->MoveKind == 1) ? 3.0f : 1.0f;   // 🔴 tune9 段 2 監査 s2b Lb2: 型 1 = 3 秒で 3 m（型 0 = 前の 1 秒で 1 m）
		FallPostXY = Q;
		FallPostWall0 = Move->WallHits;
	};
	// 同じフレームに「縁へ戻った」→「落ち始め」の順で起きた = 先に「縁へ戻った」を出す（起きた順）
	if (Move->LipReturns != FallLipSeen && Move->FallStarts != FallStartsSeen && Move->LipReturnSeq < Move->FallStartSeq) { LogLipReturn(); }
	if (Move->FallStarts != FallStartsSeen)
	{
		FallStartsSeen = Move->FallStarts;
		const FVector2D S = UXGearCCBoard::WorldToMap(Move->FallStartPosCm);
		const FVector2D V(Move->FallStartVelCm.X / M2Cm, -Move->FallStartVelCm.Y / M2Cm);
		FallHatchIdx = XGearCCExt::HatchAt(S, 1.0f);
		FallBlockLogged = 0;
		// 🔴 C-4H 段 6: 落とし口の外の落ち始めでも、内部の中（r ≤ 内部の半径 + 2m）で内部の床から 3.5m 以内 = 内部の段差（遮蔽の上・結晶の輪の根元）から降りる
		bFallStep = false;
		{
			float ZF0 = 0.f;
			const float ZoneR0 = CCB ? CCB->ZoneRM : 0.f;
			if (FallHatchIdx < 0 && ZoneR0 > 0.f && InteriorFloorZM(ZF0) && S.Size() <= ZoneR0 + FallRingTolM && Move->FallStartPosCm.Z / M2Cm - ZF0 <= FallStepMaxM + 1.0f) { bFallStep = true; }   // 落ち始めの高さ = 機体の箱の中心（面 + 0.5〜0.8m）
		}
		if (FallHatchIdx < 0 && !bFallStep) { ++FallBad; }
		{   // 🔴 段 3 の追い: 落とし口の中心を降下に渡す（挟まったら当たりを掃かずにここへ滑らせる = xgear.CCWedgeSlide）
			// 🔴 段 2: 中心は運動の刻み（BeginFall）が入れる = ここでは書かない（機体のフレームの関数が運動の状態を書かない）
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 落ち始め %s ｜ 位置 (%.2f, %.2f) 高さ %.2fm・r %.1fm ｜ 水平の速さ %.2f m/s（進む向き %.0f°・機首 %.0f°）｜ 落とし口 %s ｜ xgear.CCHatchFall %d・xgear.CCAirRule %d"),
		       *GetName(), S.X, S.Y, Move->FallStartPosCm.Z / M2Cm, S.Size(), V.Size(), FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)),
		       FRotator::NormalizeAxis(-Move->FallStartYawDeg), FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : (bFallStep ? TEXT("内部の段差から降りる（遮蔽の上・結晶の輪の根元）") : TEXT("🔴 落とし口の外")),
		       XGearCCExt::HatchFall(), UXGearCCMovement::AirRule());
	}
	if (Move->DropCount != FallLandsSeen)
	{
		FallLandsSeen = Move->DropCount;
		const FVector2D S = UXGearCCBoard::WorldToMap(Move->FallStartPosCm);
		const FVector2D L = UXGearCCBoard::WorldToMap(Move->LandPosCm);
		const float VH0 = FVector2D(Move->FallStartVelCm.X, Move->FallStartVelCm.Y).Size() / M2Cm;
		const float VH1 = FVector2D(Move->LandVelCm.X, Move->LandVelCm.Y).Size() / M2Cm;
		// 着地の床 = 真下の線が当たった物の類・高さ
		FString FloorWhat = TEXT("（当たらない）");
		float FloorZM = -1e4f;
		{
			FHitResult H;
			FCollisionQueryParams Pq(SCENE_QUERY_STAT(XGearCCFallFloor), false, this);
			const FVector A = Move->LandPosCm + FVector(0.f, 0.f, 200.f), B = Move->LandPosCm - FVector(0.f, 0.f, 3000.f);
			if (GetWorld()->LineTraceSingleByChannel(H, A, B, ECC_Visibility, Pq))
			{
				FloorZM = float(H.ImpactPoint.Z) / M2Cm;
				FloorWhat = TEXT("?");
				if (const AActor* HA = H.GetActor())
				{
					FloorWhat = HA->GetName();
					for (const FName& TagN : HA->Tags) { const FString TS = TagN.ToString(); if (TS.StartsWith(TEXT("CCK_CLS_")) || TS.StartsWith(TEXT("CCK_AKEY_"))) { FloorWhat = TS; break; } }
				}
			}
		}
		FVector2D HC = FVector2D::ZeroVector; float HZTop = 0.f, HZFloor = 0.f, HSize = 0.f;
		const bool bHatch = (FallHatchIdx >= 0) && XGearCCExt::GetHatch(FallHatchIdx, HC, HZTop, HZFloor, HSize);
		const float ZoneR = CCB ? CCB->ZoneRM : 0.f;
		const float R = L.Size();
		const bool bInZone = (ZoneR > 0.f) && (R + 0.5f * HullLenM <= ZoneR);
		// 🔴 段 3（批評の後）: 判定は中心の線では決めない（穴の上・遮蔽の脇を通る）= 落差 ≈ 床板 − 内部の床・着地した床の高さ（足元の標本）= 内部の床 ± 0.3m
		const float LandFloorM = Move->LandFloorZCm / M2Cm;
		const bool bDropOk = bHatch && Move->LastDropM >= 0.9f * (HZTop - HZFloor);
		const bool bFloorOk = bHatch && FMath::Abs(LandFloorM - HZFloor) <= 0.3f && !FloorWhat.Contains(TEXT("COVER"));
		// 🔴 C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）への着地 = ⚪ 保留（内部の床へ戻るのを待つ）/ 段差から内部の床へ = ✅ / それ以外は前と同じ
		float ZFi = HZFloor;
		const bool bZFi = bHatch || InteriorFloorZM(ZFi);
		const bool bBand = bZFi && ZoneR > 0.f && (R <= ZoneR + FallRingTolM) && (LandFloorM - ZFi <= FallStepMaxM);
		const bool bFloorIn = bZFi && bInZone && FMath::Abs(LandFloorM - ZFi) <= 0.3f && !FloorWhat.Contains(TEXT("COVER"));
		bool bResolved = false;
		if (bHatch && bInZone && bFloorOk && bDropOk) { LastFallVerdict = TEXT("✅ 内部の床"); }
		else if (bHatch && bBand)   // 段差の上へ着地 = 落差は床板 − 段差の高さ（0.9 倍の条件は掛けない）
		{
			FallPendWhat = FloorWhat.Contains(TEXT("COVER")) ? TEXT("内部の遮蔽の上")
			             : (FMath::Abs(LandFloorM - ZFi) <= 0.3f ? TEXT("内部の床の外寄り（結晶の輪の根元）")
			             : (FloorWhat.Contains(TEXT("CORE")) ? TEXT("結晶の輪の斜面") : TEXT("内部の段差の上")));
			LastFallVerdict = FString::Printf(TEXT("⚪ %s = 保留（内部の床へ戻るのを待つ・%.0f 秒）"), *FallPendWhat, FallReturnSec);
			FallPend = 1; FallPendT = 0.f;
		}
		else if (bFallStep && bFloorIn) { LastFallVerdict = TEXT("✅ 内部の床（段差から）"); bResolved = (FallPend == 1); }
		else if (bFallStep && bBand)
		{
			LastFallVerdict = TEXT("⚪ 内部の段差の上（まだ内部の床でない）= 保留");
			if (FallPend == 0) { FallPend = 1; FallPendT = 0.f; FallPendWhat = TEXT("内部の段差の上"); }
		}
		else { LastFallVerdict = (!bHatch && !bFallStep) ? TEXT("🔴 落とし口の外から落ちた") : TEXT("🔴 内部の床の外"); ++FallBad; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 着地 %s ｜ 落差 %.1fm（床板 − 内部の床 %.1f の 0.9 倍以上）・%.2f 秒 ｜ 着地 (%.2f, %.2f) r %.1fm（内部の半径 %.0f・機体の半長 %.1f）・着地した床 %.2fm（内部の床 %.2f ± 0.3）・真下の線 %.2fm %s ｜ 落とし口から水平に %.1fm ｜ 縦の速さ %.1f m/s・水平の速さ %.1f → %.1f m/s ｜ 落ちている間の壁 %d 回（%s）｜ %s"),
		       *GetName(), Move->LastDropM, bHatch ? HZTop - HZFloor : 0.f, Move->LastDropSec, L.X, L.Y, R, ZoneR, 0.5f * HullLenM, LandFloorM, bZFi ? ZFi : 0.f, FloorZM, *FloorWhat,
		       FVector2D::Distance(S, L), -Move->LandVelCm.Z / M2Cm, VH0, VH1, Move->FallWallHits, Move->FallWallWhat.IsEmpty() ? TEXT("無し") : *Move->FallWallWhat, *LastFallVerdict);
		FallPostT = (Move->MoveKind == 1) ? 3.0f : 1.0f;   // 🔴 tune9 段 2 監査 s2b Lb2
		FallPostXY = MapXY();
		FallPostWall0 = Move->WallHits;
		if (bResolved)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 内部の床へ戻った %s ｜ %s に着地してから %.1f 秒・段差から降りて内部の床 ｜ ✅"), *GetName(), *FallPendWhat, FallPendT);
			FallPend = 0; ++FallReturns;
		}
	}
	if (Move->FallUnwedges != FallUnwedgeSeen)
	{
		FallUnwedgeSeen = Move->FallUnwedges;
		const FVector2D Q = MapXY();
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 挟まりを解いた %s ｜ 降下の途中で 0.25 秒 2cm 未満 = 水平の速さを 0 にした・位置 (%.2f, %.2f) 高さ %.2fm ｜ 落とし口 %s ｜ 累計 %d 回"),
		       *GetName(), Q.X, Q.Y, GetActorLocation().Z / M2Cm, FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : TEXT("外"), Move->FallUnwedges);
	}
	if (Move->FallSlides != FallSlideSeen)
	{
		FallSlideSeen = Move->FallSlides;
		const FVector2D Q = MapXY();
		const FVector2D QC = UXGearCCBoard::WorldToMap(Move->FallHatchCenterW);
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 挟まりから口の中心へ滑らせた %s ｜ 位置 (%.2f, %.2f) 高さ %.2fm ｜ 落とし口 %s（中心 (%.2f, %.2f)・%.2fm 先）｜ xgear.CCWedgeSlide %.1f m/s ｜ 累計 %d 回"),
		       *GetName(), Q.X, Q.Y, GetActorLocation().Z / M2Cm, FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : TEXT("外"), QC.X, QC.Y,
		       FVector2D::Distance(Q, QC), UXGearCCMovement::WedgeSlideMps(), Move->FallSlides);
	}
	if (Move->LipReturns != FallLipSeen) { LogLipReturn(); }
	if (Move->bDropping && Move->FallBlockedSub >= 10 && FallBlockLogged == 0)
	{
		// 🔴 段 3 の計器: 降下の途中なのに 0.2 秒ぶん下へ進めない = 何に支えられているか
		FallBlockLogged = 1;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 落ちる途中で支えられている %s ｜ 支えた物 %s・面の上向き %.2f ｜ 機体の高さ %.2fm・中心の床の標本 %.2fm（標本 %d/9）= %s ｜ 落ちている秒 %.2f・積んだ縦の速さ %.1f m/s ｜ xgear.CCAirSupport %d・縁から穴へ押した刻み %d"),
		       *GetName(), *Move->FallBlockWhat, Move->FallBlockNz, Move->FallBlockZCm / M2Cm, Move->FallBlockFloorZCm / M2Cm, Move->FallBlockSamples,
		       (Move->FallBlockZCm - Move->FallBlockFloorZCm) / M2Cm > 1.5f ? TEXT("穴（床は下）") : TEXT("床板（足元に床）"),
		       Move->DropT, -Move->FallVzPublic() / M2Cm, UXGearCCMovement::AirSupport(), Move->FallTipSub);
	}
	if (FallPostT > 0.f)
	{
		FallPostT -= Dt;
		if (FallPostT <= 0.f)
		{
			const float Moved = FVector2D::Distance(MapXY(), FallPostXY);
			UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 着地の %d 秒後 %s ｜ 速さ %.1f m/s・動いた %.1fm・その間の壁 %d 回・胴体の沈み（見た目）最大 %.1f cm ｜ %s"),
			       (Move->MoveKind == 1) ? 3 : 1, *GetName(), SpeedMps(), Moved, Move->WallHits - FallPostWall0, -LandSinkMin, (Move->MoveKind == 1) ? (Moved >= 3.0f ? TEXT("✅ 動けている（型 1 = 3 秒で 3 m）") : TEXT("🔴 動けていない（型 1 = 3 秒で 3 m に届かない・挟まり?）")) : (Moved >= 1.0f ? TEXT("✅ 動けている") : TEXT("🔴 動けていない（挟まり?）")));   // 🔴 監査 s2 L8: 速さの式は甘い = 外した。🔴 監査 s2b Lb2: 型 1 = 3 秒の行（1 秒の ⚪ は赤にならない = ゲートの空振りだった）
		}
	}
	// 🔴 C-4H 段 6: 保留（内部の段差に着地）= 内部の床（± 0.3m・遮蔽でない・機体が内部の半径の内）へ戻ったか / 6 秒で戻らない = 🔴（閉じ込め）
	if (FallPend == 1)
	{
		FallPendT += Dt;
		float ZF = 0.f;
		const float ZoneR1 = CCB ? CCB->ZoneRM : 0.f;
		bool bBack = false;
		float Zh = -1e4f;
		FString What2 = TEXT("（当たらない）");
		if (!Move->bDropping && InteriorFloorZM(ZF) && ZoneR1 > 0.f && MapXY().Size() + 0.5f * HullLenM <= ZoneR1)
		{
			FHitResult H;
			FCollisionQueryParams Pq(SCENE_QUERY_STAT(XGearCCFallBack), false, this);
			if (GetWorld()->LineTraceSingleByChannel(H, GetActorLocation() + FVector(0.f, 0.f, 50.f), GetActorLocation() - FVector(0.f, 0.f, 500.f), ECC_Visibility, Pq))
			{
				Zh = float(H.ImpactPoint.Z) / M2Cm;
				if (const AActor* HA = H.GetActor())
				{
					What2 = HA->GetName();
					for (const FName& TagN : HA->Tags) { const FString TS = TagN.ToString(); if (TS.StartsWith(TEXT("CCK_CLS_")) || TS.StartsWith(TEXT("CCK_AKEY_"))) { What2 = TS; break; } }
				}
				bBack = FMath::Abs(Zh - ZF) <= 0.3f && !What2.Contains(TEXT("COVER"));
			}
		}
		const FVector2D Q = MapXY();
		if (bBack)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 内部の床へ戻った %s ｜ %s に着地してから %.1f 秒・位置 (%.2f, %.2f) r %.1fm・真下の床 %.2fm（内部の床 %.2f ± 0.3）%s ｜ ✅"),
			       *GetName(), *FallPendWhat, FallPendT, Q.X, Q.Y, Q.Size(), Zh, ZF, *What2);
			FallPend = 0; ++FallReturns;
		}
		else if (FallPendT > FallReturnSec)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 🔴 内部の床へ戻らない %s ｜ %s に着地してから %.0f 秒・位置 (%.2f, %.2f) r %.1fm 高さ %.2fm・真下 %.2fm %s ｜ 閉じ込め?"),
			       *GetName(), *FallPendWhat, FallReturnSec, Q.X, Q.Y, Q.Size(), GetActorLocation().Z / M2Cm, Zh, *What2);
			FallPend = 0; ++FallBad;
		}
	}
}

void AXGearCCPawn::TickSlopeStats(float Dt)
{
	XGEAR_GT_SCOPE("CCPawn.TickSlopeStats");
	if (!bSlopeStatsOn)
	{
		bPrevLocValid = false;
		return;
	}
	// 🔴 C-2N-B の計器: stall = 前へ進む入力（スロットル > 0.1・ブレーキなし）で 0.5 m/s 未満が 2 秒以上。1 回の stall は 1 回だけ数える（1 m/s を超えたら次を数える）
	const float V = SpeedMps();
	const bool bPush = Move && Move->Throttle > 0.1f && !Move->bBrake;
	if (bPush && V < 0.5f && !Move->bDropping)   // C-2P: a hatch drop (falling inside the chain tube) is not a stall
	{
		StallT += Dt;
		if (StallT >= 2.f && !bInStall)
		{
			bInStall = true;
			++StallCount;
			LastStallXY = MapXY();
			UE_LOG(LogTemp, Warning, TEXT("[CC-STALL] %s 位置 (%.1f, %.1f) 高さ %.2fm ｜ 足元の床の傾き %.1f°・床の標本 %d/9 ｜ 壁 %d 回・床に近い面 %d 回 ｜ xgear.CCGroundFollow %d"),
			       *GetName(), LastStallXY.X, LastStallXY.Y, GetActorLocation().Z / M2Cm, Move->FloorTiltDeg, Move->FloorSamplesHit,
			       Move->WallHits, Move->FloorHits, UXGearCCMovement::GroundFollowOn() ? 1 : 0);
		}
	}
	else if (V > 1.f || !bPush)
	{
		StallT = 0.f;
		bInStall = false;
	}
	const float ZM = GetActorLocation().Z / M2Cm;
	if (ZM < FallZM && !bFell)
	{
		bFell = true;
		++FallCount;
		const FVector2D P = MapXY();
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] %s 位置 (%.1f, %.1f) 高さ %.2fm < 下限 %.1fm"), *GetName(), P.X, P.Y, ZM, FallZM);
	}
	else if (ZM > FallZM + 1.f)
	{
		bFell = false;
	}
	// 継ぎ目の段差: 置き直し（PlaceAt）は LagHoldFrames が立つ = その間は数えない
	{
		const FVector L = GetActorLocation();
		const bool bDropNow = Move && (Move->bDropping || Move->DropCount != SeamDropSeen);   // C-2P: drop through a hatch is not a seam
		if (Move) { SeamDropSeen = Move->DropCount; }
		if (bPrevLocValid && LagHoldFrames <= 0 && !bDropNow)
		{
			const float Dxy = FVector2D(L.X - PrevLoc.X, L.Y - PrevLoc.Y).Size();
			const float Ex = FMath::Abs(L.Z - PrevLoc.Z) - FMath::Tan(FMath::DegreesToRadians(10.f)) * Dxy;
			if (Ex > SeamExcessMaxCm) { SeamExcessMaxCm = Ex; SeamExcessXY = MapXY(); }
			if (Ex > 2.f)
			{
				++SeamExcessN;
				if (SeamExcessN <= 12)
				{
					// 🔴 C-4H の計器: 超過したフレームの中身（どこで・上下に何 cm・水平に何 cm・足元の標本・床の高さ・落とし口の縁の保持の刻み・床に近い面に当たった数）
					const FVector2D Q = MapXY();
					UE_LOG(LogTemp, Warning, TEXT("[CC-SEAM] %s (%.2f, %.2f) 高さ %.3fm ｜ 上下 %+.1fcm・水平 %.1fcm（超過 %.1fcm）｜ 速さ %.2f m/s・フレーム %.4fs ｜ 足元の標本 %d/9・床 %.3fm・傾き %.1f° ｜ 縁の保持の刻み %d・床に近い面 %d 回・壁 %d 回・降下 %d 回"),
					       *GetName(), Q.X, Q.Y, L.Z / M2Cm, L.Z - PrevLoc.Z, Dxy, Ex, V, Dt, Move->FloorSamplesHit, Move->FloorZCm / M2Cm, Move->FloorTiltDeg,
					       Move->DropEdgeHoldTicks, Move->FloorHits, Move->WallHits, Move->DropCount);
				}
			}
		}
		PrevLoc = L;
		bPrevLocValid = true;
	}
	if (Move && (Move->FloorTiltDeg > 3.f || bCountFlat))
	{
		RampTimeS += Dt;
		RampMaxSpeedMps = FMath::Max(RampMaxSpeedMps, V);
		RampSampleT += Dt;
		if (RampSampleT >= 0.1f && Move->Throttle >= 0.5f && !Move->bBrake)
		{
			RampSampleT = 0.f;
			RampSpeedSamples.Add(V);
		}
		const float W = FMath::Abs(Move->YawRateDeg);
		if (W > 10.f && V > 2.f)
		{
			const float R = V / FMath::DegreesToRadians(W);
			++RampTurnN;
			RampTurnRSum += R;
			RampTurnRMin = FMath::Min(RampTurnRMin, R);
		}
	}
}

void AXGearCCPawn::PlaceAt(const FVector2D& InMapXY, float InMapYawDeg)
{
	Rew.Reset();   // 🔴 監査 段 5 a L-5: 置き直し = 巻き戻しの控え（前の場所の姿）を消す
	if (FallPend == 1)
	{
		// 🔴 C-4H 段 6: 内部の段差に着地したまま置き直された（リグの段の始め・出撃点へ）= 戻りの判定はしない（ゲートの降下の行は「切れた」に数える）
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 置き直しで保留が切れた %s ｜ %s に着地してから %.1f 秒（内部の床へ戻る前に置き直した）"), *GetName(), *FallPendWhat, FallPendT);
		FallPend = 0;
	}
	Move->StopNow();
	const FVector W = UXGearCCBoard::MapToWorld(InMapXY, GetActorLocation().Z);
	SetActorLocationAndRotation(W, FRotator(0.f, UXGearCCBoard::MapYawToWorld(InMapYawDeg), 0.f), false, nullptr,
	                            ETeleportType::TeleportPhysics);
	SnapToFloor();
	LagHoldFrames = 3;
	ResetAim();            // 🔴 C-4H: 置き直し = 照準も船首へ（カメラは滑らずに置き直す）
}

void AXGearCCPawn::ResetDropCount()
{
	// 🔴 C-4H 段 4（Ric 2026-11-17 の判定 4・台帳 C-312）: リグの段の始めが降下の数だけを 0 に戻すと、機体の見た数が古いまま残り、
	//   次の刻みで前の着地をもう一度出す（[CC-FALL] 着地 の重複 +3）・着地の沈みも 2 度掛かる（27.6〜30.0cm）。見た数も一緒に戻す。
	if (Move) { Move->DropCount = 0; }
	FallLandsSeen = 0;
	LandSinkSeen = 0;
}
void AXGearCCPawn::PlaceAtLevel(const FVector2D& InMapXY, float InMapYawDeg, float InZM)
{
	// 🔴 C-2P: 層のある盤面（可動橋の葉の上・コアの内部）。PlaceAt は「今の高さ + 20m」から下へ床を探す
	//    = 前に居た高さ次第で、上の層（葉）にも下の層（内部）にも置かれる（1 回目の撮影 = 葉の上の框の後、内部の框が全部 空の中だった）。
	//    → 今の高さを「手掛かりの 3m 上 − 20m」へ移してから置く = 手掛かりの 3m 上から探す
	FVector L = GetActorLocation();
	L.Z = InZM * 100.f + 300.f - 2000.f;
	SetActorLocation(L, false, nullptr, ETeleportType::TeleportPhysics);
	PlaceAt(InMapXY, InMapYawDeg);
}

FVector2D AXGearCCPawn::MapXY() const
{
	return UXGearCCBoard::WorldToMap(GetActorLocation());
}

float AXGearCCPawn::MapYawDeg() const
{
	return FRotator::NormalizeAxis(-GetActorRotation().Yaw);
}

float AXGearCCPawn::SpeedMps() const
{
	return Move ? Move->Velocity.Size2D() / M2Cm : 0.f;
}

float AXGearCCPawn::BodyRelYawDeg() const
{
	return Body ? FRotator::NormalizeAxis(Body->GetRelativeRotation().Yaw - GearYawFixDeg) : 0.f;
}

// ════ 🔴 tune7 段 B（Ric 2026-12-11 16:37）: 操作の試作の口と組 ════
//   xgear.CCProto 1 = 入（既定 0 = 今の操作）。人が乗る手元の自機だけ（網の役 Local）。数の口は −1 = 組の値。組 = xgear.CCProtoSet 0 おとなしい / 1 既定 / 2 強い
static int32 GXGearCCProto = 0;
static FAutoConsoleVariableRef CVarXGearCCProto(TEXT("xgear.CCProto"), GXGearCCProto,
	TEXT("CC Ric 2026-12-11 操作の試作: 1 = 入（無操作 = 牛歩・W = 加速・Ctrl = ブレーキ〔B は読まない〕・Space = 押している間ずっとブースト〔残量なし・滑る・壁で跳ね返る〕・Shift = 前と同じ）/ 0 = 既定 = 今の操作。人が乗る手元の自機だけ・スタンドアロンの世界で 1 人の時だけ効く（親・サーバー・クライアントの世界では効かない）・出荷の版では入れられない"), ECVF_Cheat);   // 🔴 監査 tune7 破 1: チートの口
static int32 GXGearCCProtoSet = -1;   // 🔴 tune8 4 回目: 既定 = −1 = ロールごと（組 9〜11）。7 = 3 回目の既定・3 = 2 回目の既定・1 = tune7 の既定
static FAutoConsoleVariableRef CVarXGearCCProtoSet(TEXT("xgear.CCProtoSet"), GXGearCCProtoSet, TEXT("CC 操作の試作の組: −1 = 既定 = 4 回目のロールごと（アサルト・ディフェンダー・オペレーター = 組 11〔最高速 = 組 4 の 80%〕/ サポート = 組 9〔100%〕/ ジャマー = 組 10〔90%〕。Space = 止まった所から 2.0 秒で上限・着いたらその速さのまま・周期の加速なし・Space なしでも跳ね返る）/ 9・10・11 = 4 回目の 100%・90%・80% を全ロールに / 6・7・8 = 3 回目（一定の押す力 + 周期の加速）の 100%・90%・80% / 3・4・5 = 2 回目（速いほど強く押す）の既定・おとなしい・強い / 0・1・2 = tune7 のおとなしい・既定・強い。数の口（−1 でない物）が勝つ"));
static float GXGearCCProtoIdle = -1.f, GXGearCCProtoNormK = -1.f, GXGearCCProtoAccK = -1.f, GXGearCCProtoThrust = -1.f, GXGearCCProtoBoostK = -1.f, GXGearCCProtoSlide = -1.f;
static float GXGearCCProtoBrakeK = -1.f, GXGearCCProtoBounce = -1.f, GXGearCCProtoReturnK = -1.f, GXGearCCProtoTurnK = -1.f, GXGearCCProtoLift = -1.f, GXGearCCProtoCoast = -1.f;
static int32 GXGearCCProtoAssist = -1, GXGearCCProtoBoostFx = 1, GXGearCCProtoLog = 1;
static float GXGearCCProtoBounceMin = -1.f;
#if !UE_BUILD_SHIPPING
static TAutoConsoleVariable<FString> CVarXGearCCScriptAt(TEXT("xgear.CCScriptAt"), TEXT(""), TEXT("CC 証人のリグ（tune8 3 回目）: 決まった入力の台本（xgear.CCScript）を始める刻みに、その機体を置く点 = x:y:向き（盤面の m と °・空 = 置かない）"));
#endif
static int32 GXGearCCProtoMode = -1;
// 🔴 tune9 段 1 の測る道具（診断だけ・既定 0 = 出さない）
static int32 GXGearCCSpdLog = 0, GXGearCCHitLog = 0, GXGearCCProxyLog = 0;
// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3 (a)）: クライアントの他機の姿の船体の箱が静的な壁（床・天井でない面）に入ったら、入った分だけ外へ戻して置く（見えだけ）
static int32 GXGearCCProxyDepen = 1;
static FAutoConsoleVariableRef CVarXGearCCProxyDepen(TEXT("xgear.CCProxyDepen"), GXGearCCProxyDepen, TEXT("CC tune9 段 2（docs/78 §5z-36）: クライアントの他機の姿が静的な壁に入っていたら外へ戻して置く（見えだけ・規則と当たりは変えない）。1 = 既定 / 0 = 前（入ったまま置く）。量は xgear.CCProxyLog 1 の [CC-PROXY] pen（戻す前）/ fix（戻した後）"));
static FAutoConsoleVariableRef CVarXGearCCSpdLog(TEXT("xgear.CCSpdLog"), GXGearCCSpdLog, TEXT("CC tune9 道具 ②: N > 0 = N 刻みごとに [CC-SPD]（速さ・入力・窓・位置）を出す = サーバーの遠くの機体・自機の予測・台本の機体だけ（既定 0）"), ECVF_Cheat);   // 🔴 監査 s1 L6: 診断だけ = 出荷の版では入れられない
static FAutoConsoleVariableRef CVarXGearCCHitLog(TEXT("xgear.CCHitLog"), GXGearCCHitLog, TEXT("CC tune9 道具 ②: 1 = 型 1 の当たり [CC-HIT] と跳ね返り [CC-BOUNCE] を出す（サーバー・スタンドアロン = 刻む全機体・既定 0）"), ECVF_Cheat);   // 🔴 監査 s1 L6: 診断だけ = 出荷の版では入れられない
#if !UE_BUILD_SHIPPING
// 🔴 tune9 段 2 監査 s2b Lb1 の測り（クライアント・台本の機体だけ・出荷の版に無い）: 台本の刻み N から M 刻みの間、入力の包みを送らない（全部欠けた形 = サーバーは入力の途切れで踏む）
static int32 GXGearCCNetDropAt = 0, GXGearCCNetDropLen = 180, GXGearCCNetDropN = 0;
static FAutoConsoleVariableRef CVarXGearCCNetDropAt(TEXT("xgear.CCNetDropAt"), GXGearCCNetDropAt, TEXT("CC tune9 段 2 監査 s2b の測り（クライアント・台本の機体だけ）: 台本の刻み N から xgear.CCNetDropLen 刻みの間、入力の包みを送らない（0 = 切・既定）"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCNetDropLen(TEXT("xgear.CCNetDropLen"), GXGearCCNetDropLen, TEXT("CC tune9 段 2 監査 s2b の測り: 包みを送らない刻みの数（既定 180 = 1.5 秒）"), ECVF_Cheat);
#endif
static FAutoConsoleVariableRef CVarXGearCCProxyLog(TEXT("xgear.CCProxyLog"), GXGearCCProxyLog, TEXT("CC tune9 他機の見えの測り: 1 = クライアントが置いた他機の位置を毎フレーム [CC-PROXY]（既定 0）"), ECVF_Cheat);   // 🔴 監査 s1 L6: 診断だけ = 出荷の版では入れられない
static float GXGearCCProtoPeriod = -1.f, GXGearCCProtoPulseSec = -1.f, GXGearCCProtoBaseAcc = -1.f, GXGearCCProtoCruise = -1.f, GXGearCCProtoPulseK = -1.f, GXGearCCProtoOverDec = -1.f, GXGearCCProtoLogSec = 0.5f;
static int32 GXGearCCProtoBounceAlways = -1, GXGearCCProtoZoneBounce = -1;
static FAutoConsoleVariableRef CVarXGearCCProtoPeriod(TEXT("xgear.CCProtoPeriod"), GXGearCCProtoPeriod, TEXT("CC 試作 3 回目: Space の周期の加速の周期 秒（−1 = 組 = 2.4・もう 1 つの候補 = 2.0）"));
static FAutoConsoleVariableRef CVarXGearCCProtoPulseSec(TEXT("xgear.CCProtoPulseSec"), GXGearCCProtoPulseSec, TEXT("CC 試作 3 回目: 周期の加速の長さ 秒（−1 = 組 = 0.25）"));
static FAutoConsoleVariableRef CVarXGearCCProtoPulseK(TEXT("xgear.CCProtoPulseK"), GXGearCCProtoPulseK, TEXT("CC 試作 3 回目: 周期の加速の強さ = 今の操作のブーストの加速 × これ（−1 = 組 = 1.0）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBaseAcc(TEXT("xgear.CCProtoBaseAcc"), GXGearCCProtoBaseAcc, TEXT("CC 試作 3 回目: Space の一定の押す力 = 役の加速 × これ（−1 = 組 = 0.16）"));
static FAutoConsoleVariableRef CVarXGearCCProtoCruise(TEXT("xgear.CCProtoCruise"), GXGearCCProtoCruise, TEXT("CC 試作 3 回目: 一定の押す力が届く速さ = 上限 × これ（−1 = 組 = 0.88・1.0 = 上限まで一定の押す力だけで届く）"));
static FAutoConsoleVariableRef CVarXGearCCProtoOverDec(TEXT("xgear.CCProtoOverDec"), GXGearCCProtoOverDec, TEXT("CC 試作 3 回目: 巡航より速い間に落ちる率 = 役の加速 × これ（−1 = 組 = 0.08）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBounceAlways(TEXT("xgear.CCProtoBounceAlways"), GXGearCCProtoBounceAlways, TEXT("CC 試作 3 回目: 1 = Space を押していなくても跳ね返る / 0 = Space の間だけ（tune7・2 回目）/ −1 = 組"));
static FAutoConsoleVariableRef CVarXGearCCProtoZoneBounce(TEXT("xgear.CCProtoZoneBounce"), GXGearCCProtoZoneBounce, TEXT("CC 試作 3 回目: 1 = 敵の拠点の手前の見えない壁でも跳ね返る / 0 = 止まる（前）/ −1 = 組"));
static FAutoConsoleVariableRef CVarXGearCCProtoLogSec(TEXT("xgear.CCProtoLogSec"), GXGearCCProtoLogSec, TEXT("CC 試作: 速さと状態の行 [CC-PROTO] の間隔 秒（既定 0.5・測りのランは 0.1）"));
// 🔴 tune8 4 回目
static float GXGearCCProtoRampSec = -1.f;
static int32 GXGearCCProtoPulse = -1;
static FAutoConsoleVariableRef CVarXGearCCProtoRampSec(TEXT("xgear.CCProtoRampSec"), GXGearCCProtoRampSec, TEXT("CC 試作 4 回目: Space で止まった所（牛歩）から上限に着く秒（一定の押す力 = (上限 − 牛歩) ÷ これ・−1 = 組 = 4 回目の組 2.0・0 = 3 回目の一定の押す力 = 役の加速 × xgear.CCProtoBaseAcc）"));
static FAutoConsoleVariableRef CVarXGearCCProtoPulse(TEXT("xgear.CCProtoPulse"), GXGearCCProtoPulse, TEXT("CC 試作 4 回目: 周期の加速 1 = 入 / 0 = 切 / −1 = 組（4 回目の組 = 切・3 回目の組 = 入）。周期 = xgear.CCProtoPeriod（4 回目の組の値 = 80% 2.0・90%・100% 2.4）"));
static float GXGearCCProtoFbBase = -1.f, GXGearCCProtoFbGain = -1.f, GXGearCCProtoCap = -1.f, GXGearCCProtoBounceMax = -1.f;
static FAutoConsoleVariableRef CVarXGearCCProtoMode(TEXT("xgear.CCProtoMode"), GXGearCCProtoMode, TEXT("CC 試作 tune8: ブーストの形（−1 = 組）: 1 = 押す力が速さに応じて強くなる + 速さの上限 / 0 = tune7（一定の押す力 − 抗力）"));
static FAutoConsoleVariableRef CVarXGearCCProtoFbBase(TEXT("xgear.CCProtoFbBase"), GXGearCCProtoFbBase, TEXT("CC 試作 tune8: ブーストの押す力の元 = 役の加速 × これ（止まっている時の押す力・−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoFbGain(TEXT("xgear.CCProtoFbGain"), GXGearCCProtoFbGain, TEXT("CC 試作 tune8: 速いほど強くなる分 = 役の加速 × これ × 速さ ÷ 役の最高速（0 = 一定の押す力・−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoCap(TEXT("xgear.CCProtoCap"), GXGearCCProtoCap, TEXT("CC 試作 tune8: 速さの上限 = 役の最高速 × これ（0 = 上限なし = 技術の天井 60 m/s・−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBounceMax(TEXT("xgear.CCProtoBounceMax"), GXGearCCProtoBounceMax, TEXT("CC 試作 tune8: 跳ね返りで戻る速さの上限 m/s（999 = 無し・−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBounceMin(TEXT("xgear.CCProtoBounceMin"), GXGearCCProtoBounceMin, TEXT("CC 試作: 跳ね返る当たりの速さの下限 m/s（面へ向かう速さ・これより遅い = 前の壁の応答・−1 = 4.0）"));
static FAutoConsoleVariableRef CVarXGearCCProtoIdle(TEXT("xgear.CCProtoIdle"), GXGearCCProtoIdle, TEXT("CC 試作: 牛歩の速さ m/s（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoNormK(TEXT("xgear.CCProtoNormK"), GXGearCCProtoNormK, TEXT("CC 試作: 通常（W）の最高速 = 役の最高速 × これ（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoAccK(TEXT("xgear.CCProtoAccK"), GXGearCCProtoAccK, TEXT("CC 試作: W の加速 = 役の加速 × これ（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoThrust(TEXT("xgear.CCProtoThrust"), GXGearCCProtoThrust, TEXT("CC 試作: ブーストの押す力 m/s²（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBoostK(TEXT("xgear.CCProtoBoostK"), GXGearCCProtoBoostK, TEXT("CC 試作: ブーストの行き着く速さ = 役の最高速 × これ（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoSlide(TEXT("xgear.CCProtoSlide"), GXGearCCProtoSlide, TEXT("CC 試作: 滑りの強さ = ブーストの間の横すべりの収まり /s（小さい = よく滑る・−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBrakeK(TEXT("xgear.CCProtoBrakeK"), GXGearCCProtoBrakeK, TEXT("CC 試作: ブレーキの効き = 組のブレーキ × これ（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBounce(TEXT("xgear.CCProtoBounce"), GXGearCCProtoBounce, TEXT("CC 試作: 跳ね返りの強さ 0〜1（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoReturnK(TEXT("xgear.CCProtoReturnK"), GXGearCCProtoReturnK, TEXT("CC 試作: Shift を離した後 0.6 秒の舵の利きの倍率 = 向き直りの速さ（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoTurnK(TEXT("xgear.CCProtoTurnK"), GXGearCCProtoTurnK, TEXT("CC 試作: 舵の利きの倍率（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoLift(TEXT("xgear.CCProtoLift"), GXGearCCProtoLift, TEXT("CC 試作: ブーストの浮く高さ cm（見た目だけ = 当たり・カメラは動かない・−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoCoast(TEXT("xgear.CCProtoCoast"), GXGearCCProtoCoast, TEXT("CC 試作: 目標より速い時に落ちる率 m/s²（Space・W を離した後・−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoAssist(TEXT("xgear.CCProtoAssist"), GXGearCCProtoAssist, TEXT("CC 試作: 補助のビット（−1 = 組の値 = 組 0〜5 は 15・組 6〜8 は 7）: 1 跳ね返った直後 0.45 秒は押さない / 2 滑りすぎの抑え / 4 跳ね返った直後は舵の利き × 1.5 / 8 続けて跳ね返るほど下限を上げる（押し付けたまま跳ね続けない）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBoostFx(TEXT("xgear.CCProtoBoostFx"), GXGearCCProtoBoostFx, TEXT("CC 試作: 1 = Space の間 今のブーストの見え（画角 +8°・アーム +0.4 m・ブラー）を出す（既定）/ 2 = 加速している間だけ出す（周期の加速あり = 周期の加速の間・周期なし〔4 回目の組〕= その時の行き着く速さ〔4 回目の組 = 上限〕に着くまで〔その 90% を切る・前の刻みを試作の式で踏んでいないとまた出る〕・形 0・1 の組 = 1 と同じ）/ 0 = 出さない"));
static FAutoConsoleVariableRef CVarXGearCCProtoLog(TEXT("xgear.CCProtoLog"), GXGearCCProtoLog, TEXT("CC 試作: 1 = 0.5 秒ごとに速さと状態の行 [CC-PROTO] を出す（既定・口が入の間だけ）/ 2 = 口が切でも出す（今の操作の速さを同じ行で測る）/ 0 = 出さない"));
namespace
{
	struct FCCProtoSet { const TCHAR* Name; float Idle, NormK, AccK, Thrust, BoostK, Slide, BrakeK, Bounce, ReturnK, TurnK, LiftCm, Coast; int32 Assist; int32 Mode; float FbBase, FbGain, CapK, BounceMax; float BaseAcc, PulseSec, Period, Cruise, OverDec; int32 BounceAlways, ZoneBounce; float RampSec; int32 PulseOff; };
	//                                         牛歩  通常  加速  押す   行き着く 滑り  ブレーキ 跳ね返り 向き直り 舵   浮き  落ちる率 補助
	//   🔴 tune8: 組 3〜5 = 強い組（組 2）の浮き・滑り・跳ね返り・落ちる率・向き直り・牛歩のまま + 通常の速さと加速 = 今の操作（× 1.0）+ ブーストの形 1（押す力 = 役の加速 × (元 + 伸び × 速さ ÷ 役の最高速)・上限 = 役の最高速 × 上限）
	//                                                                                                                 形  元    伸び  上限  戻る速さの上限
	//   🔴 tune8 3 回目: 組 6〜8 は補助 = 7（補助 8「続けて跳ね返るほど下限を上げる」を外した = 押し続けた 2 回目以降の当たりで止まらない）
	//   🔴 tune8 3 回目: 組 6〜8 = 組 4 の浮きと滑りのまま + ブーストの形 2（一定の押す力 + 周期の加速）+ Space なしでも跳ね返る + 見えない壁でも跳ね返る + 戻る速さの上限なし。最高速 = 組 4（× 1.5）の 100% / 90% / 80%
	//      組 0〜5 の行の末尾（一定の押す力〜見えない壁）は書いていない = 0 = 使わない / 前のまま
	const FCCProtoSet GCCProtoSets[12] = {
		{ TEXT("tune7 おとなしい"), 1.2f, 0.70f, 1.0f, 14.f, 1.05f, 3.0f, 1.0f, 0.35f, 1.0f, 1.0f, 8.f, 10.f, 15, 0, 1.f, 0.5f, 1.8f, -1.f },
		{ TEXT("tune7 既定"),       1.5f, 0.70f, 1.0f, 16.f, 1.15f, 1.2f, 1.0f, 0.55f, 1.0f, 1.0f, 12.f, 8.f, 15, 0, 1.f, 0.5f, 1.8f, -1.f },
		{ TEXT("tune7 強い"),       2.0f, 0.75f, 1.2f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 0, 1.f, 0.5f, 1.8f, -1.f },
		{ TEXT("tune8 既定"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 1, 1.f, 0.50f, 1.8f, 16.f },
		{ TEXT("tune8 おとなしい"), 2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 1, 1.f, 0.25f, 1.5f, 16.f },
		{ TEXT("tune8 強い"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 1, 1.f, 1.00f, 2.2f, 16.f },
		//                                                                                                                形 （元 伸び = 使わない）上限 戻る上限 ｜ 一定  脈の秒 周期  巡航   落ち   Space なし 見えない壁
		{ TEXT("3 回目 100%"),      2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7, 2, 1.f, 0.f, 1.50f, -1.f,   0.16f, 0.25f, 2.4f, 0.88f, 0.08f, 1, 1 },
		{ TEXT("3 回目 90%（既定）"), 2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7, 2, 1.f, 0.f, 1.35f, -1.f,   0.16f, 0.25f, 2.4f, 0.88f, 0.08f, 1, 1 },
		{ TEXT("3 回目 80%"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7, 2, 1.f, 0.f, 1.20f, -1.f,   0.16f, 0.25f, 2.4f, 0.88f, 0.08f, 1, 1 },
		//   🔴 tune8 4 回目（Ric 2026-12-12）: 組 9〜11 = 組 6〜8（3 回目）+ 巡航 1.0（上限まで押し切ってその速さのまま）+ 周期の加速なし + 止まった所（牛歩）から 2.0 秒で上限
		//      （一定の押す力 = (上限 − 牛歩) ÷ 2.0）。周期の値は周期の加速を入れた時（xgear.CCProtoPulse 1）だけ使う = Ric が試した値（80% = 2.0・90% と 100% = 2.4）
		//                                                                                                                                                              ｜ 上がる秒 周期なし
		{ TEXT("4 回目 100%"),      2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7, 2, 1.f, 0.f, 1.50f, -1.f,   0.16f, 0.25f, 2.4f, 1.00f, 0.08f, 1, 1,   2.0f, 1 },
		{ TEXT("4 回目 90%"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7, 2, 1.f, 0.f, 1.35f, -1.f,   0.16f, 0.25f, 2.4f, 1.00f, 0.08f, 1, 1,   2.0f, 1 },
		{ TEXT("4 回目 80%"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7, 2, 1.f, 0.f, 1.20f, -1.f,   0.16f, 0.25f, 2.0f, 1.00f, 0.08f, 1, 1,   2.0f, 1 } };
	float GCCProtoLiftCm = 12.f;
	// 試作を掛ける機体か = 口が入・手元で人が操る・網の役 Local・bot が動かしていない
	bool CCProtoWanted(const AXGearCCPawn* P)
	{
		if (GXGearCCProto == 0 || !P || !P->Move) { return false; }
		// 🔴 tune8（監査 tune7 軽い 6）: スタンドアロンの世界でだけ掛ける = 人が途中で入れる世界（親・サーバー・クライアント）では最初から掛けない（入ったフレームの境目・その時に生きている分身の食い違いが無くなる）
		if (const UWorld* Ws = P->GetWorld())
		{
			if (Ws->GetNetMode() != NM_Standalone)
			{
				static bool bWarnedNet = false;
				if (!bWarnedNet) { bWarnedNet = true; UE_LOG(LogTemp, Error, TEXT("[CC-PROTO] 🔴 スタンドアロンの世界でない（網の形 %d = 親・サーバー・クライアント）= 操作の試作は効かない（今の操作のまま）。試作はスタンドアロンの世界で 1 人の時だけ"), int32(Ws->GetNetMode())); }
				return false;
			}
		}
		if (P->Move->NetMode != UXGearCCMovement::ECCNetMode::Local)
		{
			static bool bWarned = false;
			if (!bWarned) { bWarned = true; UE_LOG(LogTemp, Error, TEXT("[CC-PROTO] 🔴 網の役が Local でない（クライアント・サーバーの遠くの機体）= 操作の試作は効かない（今の操作のまま）。試作はスタンドアロンの世界で 1 人の時だけ")); }
			return false;
		}
		// 🔴 監査 tune7 破 1・破 2（N-14・N-10）: 繋いできた人（手元でない PlayerController）が 1 人でも居る世界では掛けない = 親だけ別の式で動かない・分身と本体の動きの差を人に配らない
		if (const UWorld* Wp = P->GetWorld())
		{
			for (FConstPlayerControllerIterator It = Wp->GetPlayerControllerIterator(); It; ++It)
			{
				const APlayerController* Pc = It->Get();
				if (Pc && !Pc->IsLocalController())
				{
					static bool bWarnedRemote = false;
					if (!bWarnedRemote) { bWarnedRemote = true; UE_LOG(LogTemp, Error, TEXT("[CC-PROTO] 🔴 繋いできた人が居る（手元でない PlayerController）= 操作の試作は効かない（今の操作のまま）。試作は 1 人（bot との試合・確認部屋）の時だけ")); }
					return false;
				}
			}
		}
		return !P->Move->bBotIn && P->IsLocallyControlled() && P->IsPlayerControlled();
	}
	// 🔴 tune8 4 回目（Ric 2026-12-12）: 組の番号。xgear.CCProtoSet −1（既定）= ロールごと = アサルト・ディフェンダー・オペレーター 組 11（80%）/ サポート 組 9（100%）/ ジャマー 組 10（90%）。0〜11 = 全ロールにその組
	int32 CCProtoSetFor(int32 Role)
	{
		if (GXGearCCProtoSet >= 0) { return FMath::Clamp(GXGearCCProtoSet, 0, int32(UE_ARRAY_COUNT(GCCProtoSets)) - 1); }
		return (Role == 2) ? 9 : ((Role == 4) ? 10 : 11);   // ロールの番号 = 0 アサルト・1 ディフェンダー・2 サポート・3 オペレーター・4 ジャマー（XGearCC::Roles）
	}
	void CCProtoFill(UXGearCCMovement::FProtoCfg& C, int32 RoleIdx)
	{
		const FCCProtoSet& S = GCCProtoSets[CCProtoSetFor(RoleIdx)];
		auto Pick = [](float Cv, float Dv) { return Cv >= 0.f ? Cv : Dv; };
		C.IdleMps = Pick(GXGearCCProtoIdle, S.Idle); C.NormK = Pick(GXGearCCProtoNormK, S.NormK); C.AccK = Pick(GXGearCCProtoAccK, S.AccK);
		C.ThrustMps2 = Pick(GXGearCCProtoThrust, S.Thrust); C.BoostK = Pick(GXGearCCProtoBoostK, S.BoostK); C.SlideGrip = Pick(GXGearCCProtoSlide, S.Slide);
		C.BrakeK = Pick(GXGearCCProtoBrakeK, S.BrakeK); C.Bounce = Pick(GXGearCCProtoBounce, S.Bounce); C.ReturnK = Pick(GXGearCCProtoReturnK, S.ReturnK);
		C.TurnK = Pick(GXGearCCProtoTurnK, S.TurnK); C.CoastMps2 = Pick(GXGearCCProtoCoast, S.Coast);
		C.Assist = GXGearCCProtoAssist >= 0 ? GXGearCCProtoAssist : S.Assist;
		C.bBoostFx = GXGearCCProtoBoostFx != 0;
		C.BounceMinMps = Pick(GXGearCCProtoBounceMin, 4.f);
		// 🔴 tune8
		C.BoostMode = GXGearCCProtoMode >= 0 ? GXGearCCProtoMode : S.Mode;
		C.FbBaseK = Pick(GXGearCCProtoFbBase, S.FbBase); C.FbGain = Pick(GXGearCCProtoFbGain, S.FbGain); C.CapK = Pick(GXGearCCProtoCap, S.CapK);
		C.BounceMaxMps = GXGearCCProtoBounceMax >= 0.f ? ((GXGearCCProtoBounceMax >= 998.f) ? -1.f : GXGearCCProtoBounceMax) : S.BounceMax;
		// 🔴 tune8 3 回目
		C.BaseAccK = Pick(GXGearCCProtoBaseAcc, S.BaseAcc); C.PulseSec = Pick(GXGearCCProtoPulseSec, S.PulseSec); C.PeriodSec = (GXGearCCProtoPeriod > 0.f) ? GXGearCCProtoPeriod : ((S.Period > 0.f) ? S.Period : 2.4f);
		C.PulseK = Pick(GXGearCCProtoPulseK, 1.f); C.CruiseK = Pick(GXGearCCProtoCruise, (S.Cruise > 0.f) ? S.Cruise : 0.88f); C.OverDecK = Pick(GXGearCCProtoOverDec, S.OverDec);
		C.bBounceAlways = (GXGearCCProtoBounceAlways >= 0) ? (GXGearCCProtoBounceAlways != 0) : (S.BounceAlways != 0);
		C.bZoneBounce = (GXGearCCProtoZoneBounce >= 0) ? (GXGearCCProtoZoneBounce != 0) : (S.ZoneBounce != 0);
		C.BoostFxMode = (GXGearCCProtoBoostFx == 2) ? 2 : 1;
		// 🔴 tune8 4 回目
		C.RampSec = Pick(GXGearCCProtoRampSec, S.RampSec);
		C.bPulseOn = (GXGearCCProtoPulse >= 0) ? (GXGearCCProtoPulse != 0) : (S.PulseOff == 0);
		GCCProtoLiftCm = Pick(GXGearCCProtoLift, S.LiftCm);
	}
	// 🔴 tune9 段 1（docs/78 §5z-34・案 B・N-3）: 型 1 の組 = コードの表だけ（cvar を読まない = サーバーとクライアントで同じ値）。ロール → 組 = 4 回目の既定（アサルト・ディフェンダー・オペレーター 11 / サポート 9 / ジャマー 10）
	//    = CCProtoFill の口が全部 既定のときと同じ値（docs/78 §5z-34: 2.0 秒で各ロールの最高速・保つ・周期なし・Space なしでも跳ね返る・見えない壁でも・戻る速さの上限なし・4 m/s より遅い当たりは前の応答・浮き 18 cm）
	int32 CCProtoSetTable(int32 Role) { return (Role == 2) ? 9 : ((Role == 4) ? 10 : 11); }
	void CCProtoFillTable(UXGearCCMovement::FProtoCfg& C, int32 RoleIdx)
	{
		const FCCProtoSet& S = GCCProtoSets[CCProtoSetTable(RoleIdx)];
		C.IdleMps = S.Idle; C.NormK = S.NormK; C.AccK = S.AccK; C.ThrustMps2 = S.Thrust; C.BoostK = S.BoostK; C.SlideGrip = S.Slide;
		C.BrakeK = S.BrakeK; C.Bounce = S.Bounce; C.ReturnK = S.ReturnK; C.TurnK = S.TurnK; C.CoastMps2 = S.Coast;
		C.Assist = S.Assist; C.bBoostFx = true; C.BounceMinMps = 4.f;
		C.BoostMode = S.Mode; C.FbBaseK = S.FbBase; C.FbGain = S.FbGain; C.CapK = S.CapK; C.BounceMaxMps = S.BounceMax;
		C.BaseAccK = S.BaseAcc; C.PulseSec = S.PulseSec; C.PeriodSec = (S.Period > 0.f) ? S.Period : 2.4f;
		C.PulseK = 1.f; C.CruiseK = (S.Cruise > 0.f) ? S.Cruise : 0.88f; C.OverDecK = S.OverDec;
		C.bBounceAlways = S.BounceAlways != 0; C.bZoneBounce = S.ZoneBounce != 0; C.BoostFxMode = 1;
		C.RampSec = S.RampSec; C.bPulseOn = (S.PulseOff == 0);
		GCCProtoLiftCm = S.LiftCm;   // 見た目の浮き（4 回目の組 = 18 cm・全部の組で同じ）
		ensureMsgf((C.Assist & 8) == 0 && !C.bPulseOn && C.BoostFxMode != 2, TEXT("[CC-MOVEKIND] 型 1 の組が状態の一覧の外の欄（補助 8 の熱・周期の時計・着いた印）を使う = N-4"));   // 🔴 監査 s1 L5
	}
#if !UE_BUILD_SHIPPING
	// 撮るリグ（実キーの口 = PlayerController::InputKey）: xgear.CCProtoKeys "w space shift ctrl lmb s a d b"（空 = 全部離す）・xgear.CCProtoTurn <カウント/秒> <秒>（マウスの左右を入れ続ける = 照準を回す）
	FString GCCProtoKeysWant;
	// 🔴 tune8 3 回目の測り: 直線の上の踏み車 = 盤面の y が y1 を越えたら y0 へ戻す（速度と向きはそのまま）= 25 秒 押し続けた時の速さの時間の流れを、平らな直線 80 m で測るため
	FString GCCProtoWrap;
	FAutoConsoleCommand CmdCCProtoWrap(TEXT("xgear.CCProtoWrap"), TEXT("CC 試作の測りのリグ: <y0> <y1> = 自機の盤面の y が y1 を越えたら y0 へ戻す（速度はそのまま・引数なし = 切）"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& A)
		{
			GCCProtoWrap = (A.Num() >= 2) ? (A[0] + TEXT(":") + A[1]) : FString();
			UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO-WRAP] 測りの踏み車 = %s（試作が掛かっている自機だけ・盤面の y が 2 つ目を越えたら 1 つ目へ戻す）"), GCCProtoWrap.IsEmpty() ? TEXT("切") : *GCCProtoWrap);
		}));
	bool bCCProtoKeysDirty = false;
	// 🔴 RI1 段 2（形 A の 3 行・§14.14）: 時刻を決めて実キーの口へ入れる = "秒:キー|秒:キー"（秒 = 手元の自機が試合の中に居ると初めて分かった時からの秒・
	//    キーは xgear.CCProtoKeys と同じ名前を + でつなぐ・空 = 全部離す）。手元の自機だけ = 形 A のクライアントでも効く（GameMode に依らない）。
	//    -ExecCmds はカンマで割る = 区切りに空白と ; を使わない（| と +）
	TAutoConsoleVariable<FString> CVarXGearCCProtoKeysAt(TEXT("xgear.CCProtoKeysAt"), TEXT(""),
		TEXT("CC RI1 段 2（開発の版だけ）: \"秒:キー|秒:キー\" = 手元の自機が試合の中に居ると分かってからの秒がその秒を越えたら、押し続けるキーを置き換える（キーは xgear.CCProtoKeys と同じ名前を + でつなぐ・空 = 全部離す）。秒の形: 「秒」= 基準から /「+秒」= 前のキーが入ってから /「s秒」= 手元の予測で杭の遅さの残りがその秒を切った時（場を離れた後）/「m秒」= 試合の秒"), ECVF_Cheat);
	FString GCCProtoKeysAtOld;
	int32 GCCProtoKeysAtNext = 0;
	float GCCProtoKeysAtPrevT = 0.f;   // 前のキーが入った時（基準からの秒・「+秒」の形が読む）
	float GCCProtoKeysAtBase = -1.f;   // 時刻の基準 = 手元の自機が試合の中（経過 > 0）に居ると初めて分かった時の経過
	double GCCProtoTurnCps = 0.0;
	float GCCProtoTurnLeft = 0.f;
	FAutoConsoleCommand CmdCCProtoKeys(TEXT("xgear.CCProtoKeys"), TEXT("CC 試作の撮るリグ: 押し続けるキーの一覧（w s a d space shift ctrl b lmb・空 = 全部離す）= 実キーの口へ入れる"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& A) { GCCProtoKeysWant = FString::Join(A, TEXT(" ")).ToLower(); bCCProtoKeysDirty = true; }));
	FAutoConsoleCommand CmdCCProtoTurn(TEXT("xgear.CCProtoTurn"), TEXT("CC 試作の撮るリグ: <カウント/秒> <秒> = マウスの左右のカウントを入れ続ける（正 = 右）"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& A) { GCCProtoTurnCps = A.IsValidIndex(0) ? FCString::Atod(*A[0]) : 0.0; GCCProtoTurnLeft = A.IsValidIndex(1) ? FCString::Atof(*A[1]) : 0.f; }));
#endif
}

// 🔴 tune7 段 B: 人が乗る手元の自機の毎フレーム（入力を読んだ後）= 撮るリグのキー・記録の行・見た目の浮き
void AXGearCCPawn::TickProto(float Dt)
{
	const bool bOn = Move && Move->bProto;
#if !UE_BUILD_SHIPPING
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (IsLocallyControlled())
		{
			// 🔴 RI1 段 2（形 A の 3 行）: 時刻を決めたキー（xgear.CCProtoKeysAt）・手元の自機の行（xgear.CCRiCliLog 1 = XGearCCTestRi::TickOwner）
			const FString KeysAt = CVarXGearCCProtoKeysAt.GetValueOnGameThread();
			if (KeysAt != GCCProtoKeysAtOld) { GCCProtoKeysAtOld = KeysAt; GCCProtoKeysAtNext = 0; GCCProtoKeysAtBase = -1.f; GCCProtoKeysAtPrevT = 0.f; }
			const AXGearCCGameState* GsKeys = KeysAt.IsEmpty() ? nullptr : AXGearCCGameState::Get(GetWorld());
			if (GsKeys && GsKeys->Elapsed() > 0.f && !bDead)
			{
				const float TeK = GsKeys->Elapsed();
				if (GCCProtoKeysAtBase < 0.f) { GCCProtoKeysAtBase = TeK; UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 時刻のキーの基準 = 試合 %.3f 秒（手元の自機 %s・役 %d）"), TeK, *GetName(), RoleIdx); }
				TArray<FString> Ev; KeysAt.ParseIntoArray(Ev, TEXT("|"), true);
				while (GCCProtoKeysAtNext < Ev.Num())
				{
					FString Ts, Ks;
					if (!Ev[GCCProtoKeysAtNext].Split(TEXT(":"), &Ts, &Ks)) { Ts = Ev[GCCProtoKeysAtNext]; Ks.Reset(); }
					// 秒の形:「秒」= 基準から /「+秒」= 前のキーが入ってから /「s秒」= 手元の予測で杭の遅さの残りがその秒を切った時（台本 74 のジャマー = 場を離れてから押す）
					const float RelK = TeK - GCCProtoKeysAtBase;
					const float LeftK = Move ? Move->StakeSlowLeftSec() : 0.f;
					bool bGoK = false;
					if (Ts.StartsWith(TEXT("s"))) { bGoK = LeftK > 0.f && LeftK < FCString::Atof(*Ts.Mid(1)); }
					else if (Ts.StartsWith(TEXT("m"))) { bGoK = TeK >= FCString::Atof(*Ts.Mid(1)); }   // 🔴 RI1 段 2b: 「m秒」= 試合の秒（台本 76 = サーバーの台本と同じ時計）
					else if (Ts.StartsWith(TEXT("+"))) { bGoK = RelK >= GCCProtoKeysAtPrevT + FCString::Atof(*Ts.Mid(1)); }
					else { bGoK = RelK >= FCString::Atof(*Ts); }
					if (!bGoK) { break; }
					GCCProtoKeysAtPrevT = RelK;
					GCCProtoKeysWant = Ks.Replace(TEXT("+"), TEXT(" ")).TrimStartAndEnd().ToLower();
					bCCProtoKeysDirty = true;
					++GCCProtoKeysAtNext;
					UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 時刻のキー %d 番目: 基準 + %.3f 秒（決めた %s・試合 %.3f・杭の遅さの残り %.2f 秒）・押し続けるキー = 「%s」"), GCCProtoKeysAtNext, RelK, *Ts, TeK, LeftK, *GCCProtoKeysWant);
				}
			}
			XGearCCTestRi::TickOwner(this);
		}
		if (IsLocallyControlled() && bCCProtoKeysDirty)
		{
			bCCProtoKeysDirty = false;
			static const TCHAR* Names[] = { TEXT("w"), TEXT("s"), TEXT("a"), TEXT("d"), TEXT("space"), TEXT("shift"), TEXT("ctrl"), TEXT("b"), TEXT("lmb"), TEXT("rmb"), TEXT("q"), TEXT("e"), TEXT("f"), TEXT("h") };
			const FKey Keys[] = { EKeys::W, EKeys::S, EKeys::A, EKeys::D, EKeys::SpaceBar, EKeys::LeftShift, EKeys::LeftControl, EKeys::B, EKeys::LeftMouseButton, EKeys::RightMouseButton, EKeys::Q, EKeys::E, EKeys::F, EKeys::H };
			TArray<FString> Want;
			GCCProtoKeysWant.ParseIntoArray(Want, TEXT(" "), true);
			for (int32 i = 0; i < UE_ARRAY_COUNT(Names); ++i)
			{
				const bool bDown = Want.Contains(FString(Names[i]));
				if (bDown != PC->IsInputKeyDown(Keys[i])) { PC->InputKey(FInputKeyParams(Keys[i], bDown ? IE_Pressed : IE_Released, bDown ? 1.0 : 0.0, false)); }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] リグ: 実キーの口へ入れた = 「%s」"), *GCCProtoKeysWant);
		}
		if (IsLocallyControlled() && Move && Move->bProto && !GCCProtoWrap.IsEmpty() && GetNetMode() == NM_Standalone)   // 🔴 試作が掛かっている機体だけ（口が切・bot が操る機体・スタンドアロンでない世界では働かない = 監査 軽い 3）
		{
			FString W0, W1;
			if (GCCProtoWrap.Split(TEXT(":"), &W0, &W1))
			{
				const float Y0 = FCString::Atof(*W0), Y1 = FCString::Atof(*W1);
				if (Y1 > Y0 && MapXY().Y > Y1) { SetActorLocation(GetActorLocation() + FVector(0.f, (Y1 - Y0) * 100.f, 0.f), false, nullptr, ETeleportType::TeleportPhysics); }   // 盤面の +y = 世界の −Y
			}
		}
		if (IsLocallyControlled() && GCCProtoTurnLeft > 0.f)
		{
			GCCProtoTurnLeft -= Dt;
			PC->InputKey(FInputKeyParams(EKeys::MouseX, GCCProtoTurnCps * double(Dt), Dt, 1));
		}
	}
#endif
	// 見た目の浮き（胴体の根だけ = 当たりの箱・カメラは動かない）
	const float LiftWant = (bOn && Move->bProtoBoost) ? GCCProtoLiftCm : 0.f;
	ProtoLiftZ += (LiftWant - ProtoLiftZ) * (1.f - FMath::Exp(-Dt * 6.f));
	if (FMath::Abs(ProtoLiftZ) < 0.01f && LiftWant == 0.f) { ProtoLiftZ = 0.f; }
	const bool bK1Log = Move && Move->MoveKind == 1;   // 🔴 tune9 段 1（監査 s1 L2）: 型 1 = 組はコードの表（口の試作の数は効かない）= 記録の行は効いている組を書く
	const int32 SetLog = bK1Log ? CCProtoSetTable(RoleIdx) : CCProtoSetFor(RoleIdx);
	if (bK1Log)
	{
		const bool bKnob = GXGearCCProto != 0 || GXGearCCProtoSet >= 0 || GXGearCCProtoRampSec >= 0.f || GXGearCCProtoCruise >= 0.f || GXGearCCProtoBounce >= 0.f || GXGearCCProtoCap >= 0.f || GXGearCCProtoAssist >= 0 || GXGearCCProtoPulse >= 0
			|| GXGearCCProtoPeriod > 0.f || GXGearCCProtoIdle >= 0.f || GXGearCCProtoNormK >= 0.f || GXGearCCProtoAccK >= 0.f || GXGearCCProtoSlide >= 0.f || GXGearCCProtoBounceMin >= 0.f || GXGearCCProtoBounceMax >= 0.f || GXGearCCProtoLift >= 0.f || GXGearCCProtoMode >= 0 || GXGearCCProtoBoostFx != 1
			|| GXGearCCProtoThrust >= 0.f || GXGearCCProtoBoostK >= 0.f || GXGearCCProtoBrakeK >= 0.f || GXGearCCProtoReturnK >= 0.f || GXGearCCProtoTurnK >= 0.f || GXGearCCProtoCoast >= 0.f || GXGearCCProtoFbBase >= 0.f
			|| GXGearCCProtoFbGain >= 0.f || GXGearCCProtoBaseAcc >= 0.f || GXGearCCProtoPulseSec >= 0.f || GXGearCCProtoPulseK >= 0.f || GXGearCCProtoOverDec >= 0.f || GXGearCCProtoBounceAlways >= 0 || GXGearCCProtoZoneBounce >= 0;   // 🔴 監査 s1b L2 の残り: 口の試作 32 個を全部見る（前は 18 個 = 残りは替えても黙って効かなかった）
		static bool bKnobWarned = false;
		if (bKnob && !bKnobWarned) { bKnobWarned = true; UE_LOG(LogTemp, Error, TEXT("[CC-MOVEKIND] 🔴 型 1 では口の試作の数（xgear.CCProto*）は効かない = 組はコードの表（ロール %d → 組 %d）。数を試すなら xgear.CCMoveKind 0 + xgear.CCProto 1（スタンドアロンだけ）"), RoleIdx, SetLog); }
		if (!bKnob) { bKnobWarned = false; }
	}
	if (bOn != bProtoWas)
	{
		bProtoWas = bOn;
		const UXGearCCMovement::FProtoCfg& C = Move->Proto;
		if (bOn)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 入（xgear.CCProto %d・組 %d = %s）: 牛歩 %.1f m/s・通常の最高速 %.1f m/s（役 %.1f × %.2f）・W の加速 %.1f m/s²・ブースト = 押す力 %.1f m/s²・行き着く速さ %.1f m/s（× %.2f・形 1・2 の組では横すべりの抗力と、Space なしで跳ね返った直後 0.45 秒の収まりにだけ使う = 実際の押す力と上限は「入の続き」の行）・滑り %.2f /s（地上のグリップ %.1f）・ブレーキ %.1f m/s²・落ちる率 %.1f・跳ね返り %.2f（%.1f m/s より速い当たり）・向き直り × %.2f・舵 × %.2f・浮き %.0f cm（見た目）・補助 %d・ブーストの見え %d ｜ 前の操作の数: 最高速 %.1f・ブーストの最高速 %.1f m/s"),
			       GXGearCCProto, SetLog, GCCProtoSets[SetLog].Name, C.IdleMps, Move->VMaxMps * C.NormK, Move->VMaxMps, C.NormK, Move->AccMps2 * C.AccK, C.ThrustMps2, Move->VMaxMps * C.BoostK, C.BoostK,
			       C.SlideGrip, Move->GripK, Move->BrakeAccMps2 * C.BrakeK, C.CoastMps2, C.Bounce, C.BounceMinMps, C.ReturnK, C.TurnK, GCCProtoLiftCm, C.Assist, C.bBoostFx ? 1 : 0, Move->VMaxMps, Move->BoostVMaxMps);
		}
		if (bOn)
		{
			const UXGearCCMovement::FProtoCfg C8 = Move->Proto;   // 🔴 監査 s1 L2: 効いている組（型 1 = 表・型 0 の口の試作 = PollInput が書いた値）
			const float Cap8 = (C8.CapK > 0.01f) ? Move->VMaxMps * C8.CapK : FMath::Max(Move->VMaxMps, C8.CeilMps);
			if (C8.BoostMode == 1) { UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 入の続き（tune8）: ブーストの形 %d（1 = 押す力が速さに応じて強くなる・0 = tune7）・押す力 = 役の加速 %.1f m/s² × (%.2f + %.2f × 速さ ÷ %.2f m/s) = 止まっている時 %.1f・役の最高速で %.1f・上限の 85%% で %.1f m/s² ｜ 速さの上限 %.2f m/s（役の最高速 × %.2f・0 = 上限なし = 天井 %.0f m/s）｜ 指数の時定数 %.2f 秒 ｜ 跳ね返りで戻る速さの上限 %.1f m/s（負 = 無し）"),
			       C8.BoostMode, Move->AccMps2, C8.FbBaseK, C8.FbGain, Move->VMaxMps, Move->AccMps2 * C8.FbBaseK, Move->AccMps2 * (C8.FbBaseK + C8.FbGain), Move->AccMps2 * (C8.FbBaseK + C8.FbGain * 0.85f * Cap8 / FMath::Max(1.f, Move->VMaxMps)),
			       Cap8, C8.CapK, C8.CeilMps, Move->VMaxMps / FMath::Max(0.01f, Move->AccMps2 * C8.FbGain), C8.BounceMaxMps); }
		}
		if (bOn)
		{
			const UXGearCCMovement::FProtoCfg C9 = Move->Proto;
			const float Cap9 = (C9.CapK > 0.01f) ? Move->VMaxMps * C9.CapK : FMath::Max(Move->VMaxMps, C9.CeilMps);
			if (C9.BoostMode == 2 && C9.RampSec <= 0.01f) { UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 入の続き（3 回目）: ブーストの形 %d（2 = 一定の押す力 + 周期の加速）・一定の押す力 %.2f m/s²（役の加速 %.1f × %.2f・巡航 %.2f m/s = 上限 × %.2f まで）・周期 %.1f 秒ごとに %.2f 秒の加速 %.1f m/s²（今の操作のブーストの加速 = 役の加速 × %.2f・さらに × %.2f）・上限 %.2f m/s（役の最高速 × %.2f）・巡航より速い間に落ちる率 %.2f m/s² ｜ Space なしの跳ね返り %d・見えない壁の跳ね返り %d・戻る速さの上限 %.1f m/s（負 = 無し）・見えの出し方 %d"),
			       C9.BoostMode, Move->AccMps2 * C9.BaseAccK, Move->AccMps2, C9.BaseAccK, Cap9 * C9.CruiseK, C9.CruiseK, C9.PeriodSec, C9.PulseSec, Move->AccMps2 * Move->BoostAccK * C9.PulseK, Move->BoostAccK, C9.PulseK,
			       Cap9, C9.CapK, Move->AccMps2 * C9.OverDecK, C9.bBounceAlways ? 1 : 0, C9.bZoneBounce ? 1 : 0, C9.BounceMaxMps, C9.BoostFxMode); }
			if (C9.BoostMode == 2 && C9.RampSec > 0.01f)
			{
				const float A9 = FMath::Max(0.f, Cap9 - FMath::Clamp(C9.IdleMps, 0.f, Cap9)) / C9.RampSec;
				UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 入の続き（4 回目）: ロール %d・組 %d（xgear.CCProtoSet %d・−1 = ロールごと）・Space = 止まった所（牛歩 %.1f m/s）から上限 %.2f m/s（役の最高速 × %.2f）まで %.2f 秒 = 一定の押す力 %.2f m/s²・着いた後はその速さのまま（巡航 × %.2f）・周期の加速 %d（1 = 入・周期 %.1f 秒）・W の加速 %.1f m/s² ｜ Space なしの跳ね返り %d・見えない壁の跳ね返り %d・戻る速さの上限 %.1f m/s（負 = 無し）・補助 %d・見えの出し方 %d"),
				       RoleIdx, SetLog, GXGearCCProtoSet, C9.IdleMps, Cap9, C9.CapK, C9.RampSec, A9, C9.CruiseK, C9.bPulseOn ? 1 : 0, C9.PeriodSec, Move->AccMps2 * C9.AccK,
				       C9.bBounceAlways ? 1 : 0, C9.bZoneBounce ? 1 : 0, C9.BounceMaxMps, C9.Assist, C9.BoostFxMode);
			}
		}
		else { UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 切（今の操作へ戻った）: 試作の式で踏んだ刻み %lld・そのうち Space %lld・跳ね返り %d 回"), Move ? Move->ProtoSteps : 0, Move ? Move->ProtoBoostSteps : 0, Move ? Move->ProtoBounces : 0); }
	}
	if (bOn && Move && GXGearCCProtoLog != 0)
	{
		// 🔴 tune8 3 回目: 当たり 1 回ごとの行（面へ 1 m/s より速い当たり）と、周期の加速 1 回ごとの行
		// 🔴 tune8 4 回目: 組が替わった時の行（ロールが替わった・xgear.CCProtoSet を替えた）
		{
			const int32 SetNow = SetLog;
			if (SetNow != ProtoSetSeen)
			{
				ProtoSetSeen = SetNow;
				UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO-SET] ロール %d → 組 %d = %s（xgear.CCProtoSet %d・−1 = ロールごと）・上限 %.2f m/s・止まった所から上限まで %.2f 秒（0 = 3 回目の一定の押す力）・周期の加速 %d"),
				       RoleIdx, SetNow, GCCProtoSets[SetNow].Name, GXGearCCProtoSet, Move->VMaxMps * Move->Proto.CapK, Move->Proto.RampSec, Move->Proto.bPulseOn ? 1 : 0);
			}
		}
		if (Move->ProtoHitSerial != ProtoHitSeen)
		{
			ProtoHitSeen = Move->ProtoHitSerial;
			const FVector2D Mh = MapXY();
			UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO-HIT] n=%d 種類 %s ｜ 当たる前 %.2f m/s（面へ %.2f）→ 後 %.2f m/s ｜ 跳ね返った %d・Space %d ｜ 位置 (%.1f, %.1f) 高さ %.2f m ｜ 縁 %d・進む壁 %d"),   // 🔴 監査 s2 L3: 縁・進む壁（クライアントの側の証人）
			       Move->ProtoHitSerial, Move->ProtoHitKind == 2 ? TEXT("見えない壁") : (Move->ProtoHitKind == 3 ? TEXT("進む壁") : TEXT("壁")), Move->ProtoHitInMps, Move->ProtoHitIntoMps, Move->Velocity.Size2D() / M2Cm,
			       Move->bProtoHitBounced ? 1 : 0, Move->bProtoHitSpace ? 1 : 0, Mh.X, Mh.Y, GetActorLocation().Z / M2Cm, Move->bProtoHitRim ? 1 : 0, Move->ProtoWaveBounces);
		}
		if (Move->ProtoPulses != ProtoPulseSeen)
		{
			ProtoPulseSeen = Move->ProtoPulses;
			UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO-PULSE] n=%d ｜ 速さ %.2f m/s・周期の時計 %.2f 秒"), Move->ProtoPulses, Move->Velocity.Size2D() / M2Cm, Move->ProtoPulseClk);
		}
	}
	if ((bOn && GXGearCCProtoLog != 0) || (GXGearCCProtoLog == 2 && Move && IsLocallyControlled() && IsPlayerControlled() && !Move->bBotIn))
	{
		ProtoLogT += Dt;
		if (ProtoLogT >= FMath::Max(0.05f, GXGearCCProtoLogSec))
		{
			ProtoLogT = 0.f;
			const APlayerController* PC = Cast<APlayerController>(GetController());
			const FVector V = Move->Velocity;
			const float Sp = V.Size2D() / M2Cm;
			const float HullYaw = GetActorRotation().Yaw, VelYaw = (Sp > 0.3f) ? FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)) : HullYaw;
			const FVector2D Mp = MapXY();
			float StkDp = -1.f;
			const int32 StkInP = Move->StakeGeoDiag(StkDp) != 0 ? 1 : 0;   // 🔴 RI1 段 2b: スローフィールドの円の内か・倍率・残り（速さが付いて来たかを、倍率が立ったかと別の欄で見る）
			UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 速さ %.2f m/s（前後 %.2f・横 %.2f）・船体の向き %.0f°・進む向き %.0f°（差 %.0f°）・照準 %.0f° ｜ W %d S %d Space %d Shift %d Ctrl %d ｜ 浮いている %d・固定 %d・跳ね返り %d 回（最後 %.1f m/s）・壁 %d・縁 %d・降下 %d ｜ 位置 (%.1f, %.1f) 高さ %.2f m ｜ 計器 %.2f・点火 %d・押す力 %.1f m/s²・上限 %.1f m/s ｜ 場の円の内 %d（中心から %.1f m・−1 = 場なし）・場の倍率 × %.2f・遅さの残り %.2f 秒"),
			       Sp, Move->FwdSpeedMps, Move->SideSpeedMps, HullYaw, VelYaw, FRotator::NormalizeAxis(VelYaw - HullYaw), FRotator::NormalizeAxis(HullYaw + AimYawOffDeg),
			       (PC && PC->IsInputKeyDown(EKeys::W)) ? 1 : 0, (PC && PC->IsInputKeyDown(EKeys::S)) ? 1 : 0, Move->bBoost ? 1 : 0, Move->bHeadingLock ? 1 : 0, Move->bBrake ? 1 : 0,
			       Move->bProtoBoost ? 1 : 0, Move->bHeadingLock ? 1 : 0, Move->ProtoBounces, Move->ProtoLastBounceMps, Move->WallHits, Move->EdgeHits, Move->DropCount, Mp.X, Mp.Y, GetActorLocation().Z / M2Cm, Move->BoostMeter, Move->BoostStarts, Move->bProtoBoost ? Move->ProtoLastPushMps2 : 0.f, Move->ProtoCapMps, StkInP, StkDp, Move->StakeKStep, Move->StakeSlowLeftSec());
		}
	}
}

// 🔴 C-441 ①②: 網のクライアントで、倒れている間と復帰の置き直しを待つ間は「照準へ舵」を送らない。
//    サーバーが復帰させてから手元が姿を受けるまで（往復の遅れ・知らせの遅れ）に届く入力が、倒れた所の照準へ、置き直した船体を回していた（測った数 = 0.3 秒の遅れで 53°）
static int32 XGearCCSnapAimMode();
static bool XGearCCSnapAimHold(const AXGearCCPawn* P)
{
	return XGearCCSnapAimMode() == 1 && P->GetNetMode() == NM_Client && (P->bDead || P->bSnapAimOwed);
}
void AXGearCCPawn::PollInput(float Dt)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		SetDrive(0.f, 0.f, true);
		return;
	}
	float T = (PC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) + (PC->IsInputKeyDown(EKeys::S) ? -1.f : 0.f);
	float St = (PC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f);
	// 🔴 C-4H 段 2（Ric 2026-11-17）: ブレーキ = B（前 = Alt・Space）/ ブースト = Space（前 = Shift）/ Shift = 自由アングル。
	//    CORE CONQUEST の入力だけ（PRISMFALL の入力は別のクラス = 変えていない）
	// 🔴 tune7 段 B（操作の試作・xgear.CCProto 1 の間だけ）: ブレーキ = Ctrl（B は読まない）・牛歩は運動の中（スロットル 0 のまま渡す）。口が切 = 前のまま
	const bool bKind1 = Move && Move->MoveKind == 1;   // 🔴 tune9 段 1: 型 1 = 新しい走行の入力の読み（4 回目の試作と同じ = Ctrl = ブレーキ・B は読まない・牛歩は運動の中・飛行中は Space だけでも前へ）
	const bool bProtoMe = !bKind1 && CCProtoWanted(this);   // 型 0 の口の試作（xgear.CCProto・スタンドアロンの人の機体だけ = 前のまま）
	const bool bKeysNew = bKind1 || bProtoMe;
	const bool bBr = bKeysNew ? (PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::RightControl)) : PC->IsInputKeyDown(EKeys::B);
	if (!bKeysNew && FMath::IsNearlyZero(T) && !bBr && XGearCCCfg::IdleFwdOn())
	{
		T = XGearCCCfg::Hand().IdleFwdK;   // アイドリング前進（操縦されている機体だけ）。🔴 C-4H: 割合は挙動の組から
	}
	// 🔴 tune8 段 A-3: H = 視点の切り替え（上げた視点 ↔ 前の視点）。手元の見えだけ = 口 xgear.CCCamViewLow を入れ替える（カメラは下の Tick が値の違いを見て置き直す）
	{
		const bool bViewKey = PC->IsInputKeyDown(EKeys::H);
		if (bViewKey && !bViewKeyPrev)
		{
			GXGearCCCamViewLow = (GXGearCCCamViewLow != 0) ? 0 : 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] H → 視点 = %s（xgear.CCCamViewLow %d・この役の上げ幅 %.2f m）"), GXGearCCCamViewLow != 0 ? TEXT("前（カメラを上げない）") : TEXT("上げた視点（既定）"),
			       GXGearCCCamViewLow, RoleCamUpM(FMath::Clamp(RoleIdx, 0, RoleCount() - 1)));
		}
		bViewKeyPrev = bViewKey;
	}
	const bool bBoostKey = PC->IsInputKeyDown(EKeys::SpaceBar);
	if (bKeysNew && Move && Move->bFlying && FMath::IsNearlyZero(T) && bBoostKey && !bBr) { T = 1.f; }   // 🔴 tune7 段 B: 飛行中（前の式で踏む）= Space だけでも前へ進む（最低限の合わせ）
	const bool bShift = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);
	if (XGearCCCfg::Aim().Mode != 0)
	{
		if (XGearCCCfg::FreeLookToggle() == 1)
		{
			if (bShift && !bShiftPrev) { bFreeLookToggled = !bFreeLookToggled; }   // 押すたびに入れ替わる
			bFreeLookWant = bFreeLookToggled;
		}
		else
		{
			bFreeLookToggled = false;
			bFreeLookWant = bShift;                                                  // 押している間だけ
		}
	}
	else
	{
		bFreeLookWant = false;
		bFreeLookToggled = false;
	}
	bShiftPrev = bShift;
	const bool bLock = bFreeLookWant || IsFreeLookLocked();
	if (bLock)
	{
		St = 0.f;            // 🔴 進行方向を固定 = A / D も照準の舵も効かない（押している間だけ。離したらすぐ舵が効く）
		KeySteerIn = 0.f;
	}
	else
	{
		KeySteerIn = St;
		// エイムの組「照準へ舵」: 船体が照準の向きへ舵を切る（A / D はその上乗せ）
	}
	if (Move) { Move->bHeadingLock = bLock; }
	if (Move && !bKind1) { Move->bProto = bProtoMe; if (bProtoMe) { CCProtoFill(Move->Proto, RoleIdx); } }   // 🔴 tune7 段 B: 人が乗る手元の自機だけ（ほかの機体は Tick の頭で偽へ戻る）
	SetDrive(T, St, bBr, bBoostKey);
	// エイムの組「照準へ舵」: 船体が照準の向きへ舵を切る（A / D はその上乗せ）。🔴 完成フェーズ 段 1: 変換は運動の刻みの中（docs/86 §3-2）= ここは狙う向きを渡すだけ
	if (Move && !bLock && XGearCCCfg::Aim().Mode == 3 && XGearCCCfg::Aim().SteerDeg > 0.f && !XGearCCSnapAimHold(this))
	{
		Move->bAimSteer = true;
		Move->AimWorldYawDeg = Hull->GetComponentRotation().Yaw + AimYawOffDeg;
		Move->AimSteerFullDeg = XGearCCCfg::Aim().SteerDeg;
	}
}


// 🔴 p229（宿題 = 形 A の戻しの原因の札）: 1 回ごとの行 [CC-NETCAUSE] 戻し の上限（集計の行は上限に関係なく出す）。手元の診断だけ
// 🔴 p248（docs/59 C-352・試しの口）: クライアントの自機のフレームをわざと止める（ゲームスレッドを眠らせる）= 止まった後にサーバーの入力の列が戻るかを測る。出荷の版では閉じる
static float GCCNetHitchMs = 0.f;
static FAutoConsoleVariableRef CVarCCNetHitchMs(TEXT("xgear.CCNetHitchMs"), GCCNetHitchMs, TEXT("CC test (C-352): stall the owning client's game thread for this many ms (0 = off). With xgear.CCNetHitchAt / CCNetHitchN / CCNetHitchEvery"), ECVF_Cheat);
static float GCCNetHitchAt = 30.f;
static FAutoConsoleVariableRef CVarCCNetHitchAt(TEXT("xgear.CCNetHitchAt"), GCCNetHitchAt, TEXT("CC test (C-352): client world seconds of the first stall (default 30)"), ECVF_Cheat);
static int32 GCCNetHitchN = 1;
static FAutoConsoleVariableRef CVarCCNetHitchN(TEXT("xgear.CCNetHitchN"), GCCNetHitchN, TEXT("CC test (C-352): number of stalls (default 1)"), ECVF_Cheat);
static float GCCNetHitchEvery = 10.f;
static FAutoConsoleVariableRef CVarCCNetHitchEvery(TEXT("xgear.CCNetHitchEvery"), GCCNetHitchEvery, TEXT("CC test (C-352): seconds between stalls (default 10)"), ECVF_Cheat);
static int32 GXGearCCNetCauseMax = 400;
static FAutoConsoleVariableRef CVarXGearCCNetCauseMax(TEXT("xgear.CCNetCauseMax"), GXGearCCNetCauseMax,
	TEXT("CC 形 A: 自機の戻しの原因の札 [CC-NETCAUSE] の 1 回ごとの行の上限（既定 400・0 = 集計の行だけ）。札 = 切り替え / 入力の欠け / 接触 / 外力 / その他。読む道具 = tools/net/xgear_corr_cause.py"));

// 🔴 段 4（docs/86 N-9）: 機体どうしの当たり。1 = 掃きで止めず、重なりを離す（既定）/ 0 = 前（掃きで止まる）
static int32 GXGearCCPawnPush = 1;
static FAutoConsoleVariableRef CVarXGearCCPawnPush(TEXT("xgear.CCPawnPush"), GXGearCCPawnPush,
	TEXT("CC 機体どうしの当たり（完成フェーズ 段 4）: 1 = 掃きで止めず、重なりの深さに比例して離す（サーバーとクライアントが同じ式）/ 0 = 前（掃きで止まる）。サーバーとクライアントで同じ値にする"));

// ════ 🔴 完成フェーズ 段 2（docs/86 §3）: 網 ════
void AXGearCCPawn::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AXGearCCPawn, Team);
	DOREPLIFETIME(AXGearCCPawn, RoleIdx);
	DOREPLIFETIME(AXGearCCPawn, GearKey);
	DOREPLIFETIME(AXGearCCPawn, ConfigSerial);
	DOREPLIFETIME(AXGearCCPawn, NetPose);
	DOREPLIFETIME_CONDITION(AXGearCCPawn, HP, COND_OwnerOnly);   // 🔴 段 4（docs/78 §5i-3・N-10）: 持ち主だけ。他機の HP はこの欄では届かない（0 のまま）
	DOREPLIFETIME(AXGearCCPawn, StatusBits);
	DOREPLIFETIME(AXGearCCPawn, AltBits);   // 🔴 docs/78 §5t: 透明・バリアの見え（全員）
	DOREPLIFETIME(AXGearCCPawn, AltYaw8);   // 🔴 docs/78 §5t: バリアの向き（全員 = 敵にも向きが見えないと読めない）
	DOREPLIFETIME(AXGearCCPawn, BeamAlly);
	DOREPLIFETIME(AXGearCCPawn, BeamFoe);
	// 🔴 RI1 段 2（DESIGN_ri1.md §14.3）: 回復の弾（全員 = 弾は全員に見える物・敵の画面は弾の今の位置への見通しの内だけ描く）
	DOREPLIFETIME(AXGearCCPawn, HealTo);
	DOREPLIFETIME(AXGearCCPawn, HealT0);
	DOREPLIFETIME(AXGearCCPawn, HealDur);
	DOREPLIFETIME(AXGearCCPawn, HealSeq);
	DOREPLIFETIME(AXGearCCPawn, HealHitSeq);
	DOREPLIFETIME_CONDITION(AXGearCCPawn, NetSkill, COND_OwnerOnly);   // 🔴 持ち主だけ（N-10）
	DOREPLIFETIME(AXGearCCPawn, MaxHP);
	DOREPLIFETIME(AXGearCCPawn, NameTag);
	DOREPLIFETIME_CONDITION(AXGearCCPawn, HitFrom, COND_OwnerOnly);   // 🔴 段 6 ③: 被弾の向き（持ち主だけ）
	DOREPLIFETIME_CONDITION(AXGearCCPawn, CCStats, COND_OwnerOnly);   // 🔴 監査 段 6 B-1: 持ち主だけ（全員へ配ると分身が見分けられる = N-10）。リザルトは GameState::FinalRows
	DOREPLIFETIME(AXGearCCPawn, bDead);
	DOREPLIFETIME_CONDITION(AXGearCCPawn, NetOwn, COND_OwnerOnly);   // 🔴 持ち主だけ（N-10）
	// 🔴 監査 段 4 波 4 B-1 (c): エンジンが全員に配る PlayerState・Controller・Owner は人の機体だけ非 null = 影分身（null）と見分けられた → 持ち主だけへ
	//    （他機の手元では、ほかの人の機体も bot と同じに見える。名札を作るときは CC の欄で配り、分身にも写す）
	ResetReplicatedLifetimeProperty(StaticClass(), APawn::StaticClass(), FName(TEXT("PlayerState")), COND_OwnerOnly, OutLifetimeProps);
	ResetReplicatedLifetimeProperty(StaticClass(), APawn::StaticClass(), FName(TEXT("Controller")), COND_OwnerOnly, OutLifetimeProps);
	ResetReplicatedLifetimeProperty(StaticClass(), AActor::StaticClass(), FName(TEXT("Owner")), COND_OwnerOnly, OutLifetimeProps);
}

namespace
{
	FXGearCCNetInput CCToNet(const UXGearCCMovement::FCCInput& In)
	{
		FXGearCCNetInput N;
		N.Seq = In.Seq;
		N.Throttle = int8(FMath::RoundToInt(FMath::Clamp(In.Throttle, -1.f, 1.f) * 127.f));
		N.Steer = int8(FMath::RoundToInt(FMath::Clamp(In.Steer, -1.f, 1.f) * 127.f));
		N.Bits = (In.bBrake ? 1 : 0) | (In.bBoost ? 2 : 0) | (In.bHeadingLock ? 4 : 0) | (In.bAimSteer ? 8 : 0) | (In.bFire ? 16 : 0);
		N.FireYaw = uint16(FMath::RoundToInt(FRotator::ClampAxis(In.FireYawDeg) / 360.f * 65536.f) & 0xFFFF);
		N.FirePitch = int16(FMath::Clamp(FMath::RoundToInt(In.FirePitchDeg * 100.f), -9000, 9000));
		N.Bits |= (In.bSkillQ ? 32 : 0) | (In.bSkillE ? 64 : 0) | (In.bSkillF ? 128 : 0);
		N.Bits2 = (In.bSkillAlt ? 1 : 0) | (In.bRdmUse ? 2 : 0) | ((In.bRdmBuy && In.RdmItem != 0) ? 4 : 0);   // 🔴 RI1 段 4
		N.Rdm = (N.Bits2 & 4) ? In.RdmItem : uint8(0);
		N.AimYaw = uint16(FMath::RoundToInt(FRotator::ClampAxis(In.AimWorldYawDeg) / 360.f * 65536.f) & 0xFFFF);
		N.AimFull = uint8(FMath::Clamp(FMath::RoundToInt(In.AimSteerFullDeg * 2.f), 0, 255));
		return N;
	}
	UXGearCCMovement::FCCInput CCFromNet(const FXGearCCNetInput& N)
	{
		UXGearCCMovement::FCCInput In;
		In.Seq = N.Seq;
		In.Throttle = float(N.Throttle) / 127.f;
		In.Steer = float(N.Steer) / 127.f;
		In.bBrake = (N.Bits & 1) != 0;
		In.bBoost = (N.Bits & 2) != 0;
		In.bHeadingLock = (N.Bits & 4) != 0;
		In.bAimSteer = (N.Bits & 8) != 0;
		In.bFire = (N.Bits & 16) != 0;
		In.FireYawDeg = float(N.FireYaw) * (360.f / 65536.f);
		In.FirePitchDeg = float(FMath::Clamp(int32(N.FirePitch), -9000, 9000)) / 100.f;
		In.bSkillQ = (N.Bits & 32) != 0;
		In.bSkillE = (N.Bits & 64) != 0;
		In.bSkillF = (N.Bits & 128) != 0;
		In.bSkillAlt = (N.Bits2 & 1) != 0;
		In.bRdmUse = (N.Bits2 & 2) != 0; In.bRdmBuy = (N.Bits2 & 4) != 0 && N.Rdm != 0; In.RdmItem = In.bRdmBuy ? N.Rdm : uint8(0);   // 🔴 RI1 段 4
		In.AimWorldYawDeg = float(N.AimYaw) * (360.f / 65536.f);
		In.AimSteerFullDeg = float(N.AimFull) * 0.5f;
		return In;
	}
}

void AXGearCCPawn::SetDead(bool bIn)
{
	if (!HasAuthority()) { return; }   // 🔴 監査 B-4: 書くのはサーバーの規則だけ（クライアントは OnRep_Dead で受ける）
	bDead = bIn;
	OnRep_Dead();
}

// 🔴 C-441 ②: 復帰の知らせ（bDead = false）の包みが落ちて、置き直しの番号より後に届いた時の戻し（本体は OnRep_NetOwn の上）
static void XGearCCSnapAimOnPlace(AXGearCCPawn* P, const TCHAR* Where);
#if !UE_BUILD_SHIPPING
static float GXGearCCRigDeadRepLate = 0.f;
static FAutoConsoleVariableRef CVarXGearCCRigDeadRepLate(TEXT("xgear.CCRigDeadRepLate"), GXGearCCRigDeadRepLate,
	TEXT("CC test rig (C-441 2, owning client only): act as if the respawn notice (bDead = false) arrived N seconds after the placement (0 = off)"), ECVF_Cheat);
// 試しの口: 復帰の知らせだけが N 秒遅れて届いた形を作る = 配られた bDead は書かず、手元の印（RigDeadLate 1）で「まだ届いていない」とみなす（網の決まり N-1）。
//   知らせの順は 2 通り = ① 復帰が先・置き直しの番号が次の束（NetOwn は 30 /秒で書く = ふだんはこちら・測った差 23 ms）② 同じ束（番号の知らせが先 = 欄の置き場所の順）→ 両方の所から呼ぶ
static bool XGearCCRigHoldRespawn(AXGearCCPawn* P)   // true = 復帰の知らせは、まだ届いていない事にする
{
	if (!P || P->RigDeadLate == 2) { return false; }
	if (P->RigDeadLate == 1) { return true; }
	if (GXGearCCRigDeadRepLate <= 0.f || P->bDead || !P->bVfxPrevDead || P->HasAuthority() || !P->IsLocallyControlled()) { return false; }
	P->RigDeadLate = 1;
	UE_LOG(LogTemp, Warning, TEXT("[CC-NETSNAP] %s 試しの口: 復帰の知らせを %.2f 秒遅らせる（xgear.CCRigDeadRepLate）"), *P->GetName(), GXGearCCRigDeadRepLate);
	FTimerHandle Th;
	P->GetWorldTimerManager().SetTimer(Th, FTimerDelegate::CreateWeakLambda(P, [P]() { P->RigDeadLate = 2; P->OnRep_Dead(); P->RigDeadLate = 0; }), GXGearCCRigDeadRepLate, false);
	return true;
}
#endif
void AXGearCCPawn::OnRep_Dead()
{
#if !UE_BUILD_SHIPPING
	if (XGearCCRigHoldRespawn(this)) { return; }
#endif
	// 🔴 段 6 c（docs/92 §6.3）: 倒れた = 砕ける（見えだけ・試合が始まった後）。影分身はここを通らない（割れても消えても Destroy = 監査 段 6 c C-2。割れた事は撃破の列で元から分かる）
	// 🔴 離れたクライアントでは「隠れた」の欄が同じ束で先に届く = IsHidden() で見ると 1 回も出なかった（形 A のラン: 撃破 0）→ 手元で前の状態を覚えて変わり目を拾う
	// 🔴 段 7（Ric の判定 docs/78 §5m-4）: 敵の撃破の効果 = 見通しのある時だけ（XGearCCVfx::KillPawn が物差しを通す）
	if (bDead && !bVfxPrevDead && MaxHP > 0.f && GetWorld() && GetWorld()->GetTimeSeconds() > 1.f) { XGearCCVfx::KillPawn(GetWorld(), this, XGearCCCfg::LocalTeam(GetWorld())); }
	const bool bRevived = !bDead && bVfxPrevDead;
	bVfxPrevDead = bDead;
	SetActorHiddenInGame(bDead);       // 胴体・灯・光の尾ごと隠す
	SetActorEnableCollision(!bDead);   // 倒れた機体は当たらない（弾も通る）
	if (bRevived && !HasAuthority() && IsLocallyControlled())
	{
		if (bSnapAimOwed) { XGearCCSnapAimOnPlace(this, TEXT("復帰の知らせが届いた（倒れている間に置き直しを受けていた）")); }   // 🔴 C-441 ②
		SnapAimProbeAt = GetWorld() ? GetWorld()->GetTimeSeconds() + 0.6f : -1.f;   // 計器
	}
}

// 🔴 段 6 ②: ロールの依頼の口（サーバー）= 番号の範囲と回数だけここで見て、残りの確かめは GameMode（N-2 = 機体は GameMode を読まない）
static int32 GXGearCCRoleReq = -1;
static float GXGearCCRoleReqAt = 8.f;
static FAutoConsoleVariableRef CVarXGearCCRoleReqAt(TEXT("xgear.CCRoleReqAt"), GXGearCCRoleReqAt,
	TEXT("CC 段 6 ② の台本（クライアント）: xgear.CCRoleReq を頼む手元の時刻（既定 8 秒）"));
static FAutoConsoleVariableRef CVarXGearCCRoleReq(TEXT("xgear.CCRoleReq"), GXGearCCRoleReq,
	TEXT("CC 段 6 ② の台本（クライアント）: 0〜4 = 8 秒にそのロールを 1 回だけ頼む（ServerRequestRole）。既定 -1"));
void AXGearCCPawn::ServerRequestRole_Implementation(uint8 R)
{
	const float T = GetWorld()->GetTimeSeconds();
	if (T - LastRoleReqT < 0.5f || int32(R) >= RoleCount())
	{
		++NetRoleRej;   // [CC-NET-REJECT] に出す（監査 段 6 b C-5）
		if (NetRoleRej <= 3) { UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 依頼を退けた %s（%s・番号 %d）%s"), *GetName(), int32(R) >= RoleCount() ? TEXT("番号の外") : TEXT("0.5 秒に 1 回まで"), int32(R), NetRoleRej == 3 ? TEXT("・以後は [CC-NET-REJECT] の数だけ") : TEXT("")); }
		return;
	}
	LastRoleReqT = T;
	PendingRoleReq = int32(R);
	UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 依頼が届いた %s → %s（確かめは GameMode）"), *GetName(), Roles[int32(R)].Name);
}

void AXGearCCPawn::OnRep_Config()
{
	ApplyRole(RoleIdx);
	ApplyGear(GearKey, true);
	ApplyTeamLook();
	if (IsLocallyControlled())
	{
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { It->ApplyTeamLook(); }   // 自機のチームが決まった = 全機の相対色を塗り直す
	}
	if (IsLocallyControlled() && GetNetMode() == NM_Client) { UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 手元: 自機のロール = %s（チーム %d）"), Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name, Team); }   // 🔴 段 6 ②
	if (IsLocallyControlled() && GetNetMode() == NM_Client && !bSettingsApplied) { bSettingsApplied = true; XGearCCCfg::ApplySettings(TEXT("自機が手元に来た（クライアント）")); }   // 🔴 監査 段 6 a C-5
	UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 設定が届いた %s ｜ チーム %d・役割 %s・鍵 %s・版 %d"), *GetName(), Team, Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name, *GearKey, int32(ConfigSerial));
}

// 🔴 段 4: 入力の包みの差分の形（docs/86 §9）。省く欄 = サーバーの刻みが読まない欄だけ
namespace
{
	bool CCNeedAim(const FXGearCCNetInput& I) { return (I.Bits & 8) != 0; }   // 照準へ舵
	bool CCNeedDir(const FXGearCCNetInput& I) { return (I.Bits & (16 | 32 | 64 | 128)) != 0 || (I.Bits2 & 1) != 0; }   // 射撃・スキル
	bool CCSameForNet(const FXGearCCNetInput& A, const FXGearCCNetInput& B)
	{
		if (A.Throttle != B.Throttle || A.Steer != B.Steer || A.Bits != B.Bits || A.Bits2 != B.Bits2 || A.Rdm != B.Rdm) { return false; }
		if (CCNeedAim(A) && (A.AimYaw != B.AimYaw || A.AimFull != B.AimFull)) { return false; }
		if (CCNeedDir(A) && (A.FireYaw != B.FireYaw || A.FirePitch != B.FirePitch)) { return false; }
		return true;
	}
}

bool FXGearCCNetInputPack::NetSerialize(FArchive& Ar, UPackageMap* Map, bool& bOutSuccess)
{
	bOutSuccess = true;
	auto Bit = [&Ar](bool& b) { uint8 v = b ? 1 : 0; Ar.SerializeBits(&v, 1); b = (v & 1) != 0; };
	uint8 N = uint8(FMath::Min(Ins.Num(), 31));
	Ar.SerializeBits(&N, 5);
	if (Ar.IsLoading()) { N &= 31; bOver = N > 16; Ins.Reset(); Ins.SetNum(N); }
	if (N == 0) { return true; }
	uint32 First = Ar.IsSaving() ? Ins[0].Seq : 0;
	Ar.SerializeIntPacked(First);
	bool bConsec = true;
	if (Ar.IsSaving()) { for (int32 i = 0; i < N; ++i) { if (Ins[i].Seq != First + uint32(i)) { bConsec = false; } } }
	Bit(bConsec);
	for (int32 i = 0; i < N; ++i)
	{
		FXGearCCNetInput& I = Ins[i];
		if (bConsec) { if (Ar.IsLoading()) { I.Seq = First + uint32(i); } }
		else { Ar.SerializeIntPacked(I.Seq); }
		if (i > 0)
		{
			bool bSame = Ar.IsSaving() ? CCSameForNet(I, Ins[i - 1]) : false;
			Bit(bSame);
			if (bSame)
			{
				if (Ar.IsLoading()) { const uint32 S = I.Seq; I = Ins[i - 1]; I.Seq = S; }
				continue;
			}
		}
		Ar << I.Throttle; Ar << I.Steer; Ar << I.Bits;
		bool bB2 = I.Bits2 != 0;
		Bit(bB2);
		if (bB2) { Ar << I.Bits2; } else if (Ar.IsLoading()) { I.Bits2 = 0; }
		if ((I.Bits2 & (4 | 8)) != 0) { Ar << I.Rdm; } else if (Ar.IsLoading()) { I.Rdm = 0; }   // 🔴 RI1 段 4: 品の番号 + 1（買う長押し・基金の長押しの時だけ 1 バイト）
		if (CCNeedAim(I)) { Ar << I.AimYaw; Ar << I.AimFull; } else if (Ar.IsLoading()) { I.AimYaw = 0; I.AimFull = 0; }
		if (CCNeedDir(I)) { Ar << I.FireYaw; Ar << I.FirePitch; } else if (Ar.IsLoading()) { I.FireYaw = 0; I.FirePitch = 0; }
	}
	return !Ar.IsError();
}

void AXGearCCPawn::ServerMove_Implementation(const FXGearCCNetInputPack& InPack)
{
	const TArray<FXGearCCNetInput>& Ins = InPack.Ins;
	// 確かめ: 1 包みの入力は 16 まで・番号は増える方だけ（重なりは捨てる）・値は型で範囲の内（int8・uint16）・1 刻みに使うのは 1 つ（列の上限 12 = 時間の水増しは捨てられる）
	if (!Move) { return; }
	if (Ins.Num() > 16 || InPack.bOver) { ++NetOver16; return; }   // 退けた数は [CC-NET-REJECT] に出す
	++NetPacketsRecv;
	for (const FXGearCCNetInput& N : Ins) { Move->QueueServerInput(CCFromNet(N)); }
}

void AXGearCCPawn::OnRep_NetPose()
{
	NetState.Pos = NetPose.Pos; NetState.Yaw = NetPose.Yaw; NetState.Vel = NetPose.Vel; NetState.Serial = NetPose.Serial;
	if (!IsLocallyControlled()) { NetState.Flags = NetPose.Flags; }
	bNetStateSeen = true;
	++NetSnapsRecv;
	FCCSnap Sn;
	Sn.RecvT = FPlatformTime::Seconds();
	Sn.Pos = NetState.Pos; Sn.Yaw = NetState.Yaw; Sn.Vel = NetState.Vel;
	Snaps.Add(Sn);
	if (Snaps.Num() > 40) { Snaps.RemoveAt(0, Snaps.Num() - 40); }
}

// 🔴 RI1 段 2（形 A 台本 74a の 🔴・2026-12-22）: 持ち主のクライアントで、サーバーが機体を置き直した（復帰・出撃・台本の置き直し）のを受けたら、
//    照準を船首へ戻す = ホストの PlaceAt / PlaceAtLevel が呼ぶ ResetAim と同じ。前は手元の照準が前の向き（組 3 = 世界の向き）に残り、
//    照準へ舵で W の間に前の向きへ曲がった（74a = 出撃の向き 90° へ曲がって 8 m 先の壁へ）。倒れた時の止め（StopNow）では戻さない（ホストも戻さない）。
//    手元の見えと入力の作り方だけ = サーバーの状態は書かない（N-1）・刻みの外（N-3）・複製の欄は足さない（N-12）
static int32 GXGearCCSnapAim = 1;
static FAutoConsoleVariableRef CVarXGearCCSnapAim(TEXT("xgear.CCSnapAim"), GXGearCCSnapAim,
	TEXT("CC RI1 stage 2: on the owning client, reset the aim to the nose when the server places the machine (respawn / spawn / script placement) = same as the host's PlaceAt. 1 = on (default, also when the respawn notice arrives later, and for the input made in that very frame) / 2 = RI1 stage 2 form (only when the placement arrives while alive) / 0 = previous (keep the old aim)"));
static int32 GXGearCCSnapAimLines = 0;
static int32 XGearCCSnapAimMode() { return GXGearCCSnapAim; }
static void XGearCCSnapAimOnPlace(AXGearCCPawn* P, const TCHAR* Where)
{
	if (!P || !P->Hull) { return; }
	const float HullYawNow = P->Hull->GetComponentRotation().Yaw;
	const float OffWas = FRotator::NormalizeAxis(P->AimWorldYaw - HullYawNow);   // 組 3 の照準の世界の向き − 置き直した後の船首
	const float SideWas = P->AimYawOffDeg;
	const bool bDeadSeen = P->bDead || P->RigDeadLate == 1;   // 手元から見て倒れている（1 = 試しの口 = 復帰の知らせがまだ届いていない事にしている）
	const bool bReset = (GXGearCCSnapAim != 0) && !bDeadSeen;
	if (bReset) { P->ResetAim(); }
	if (bReset && GXGearCCSnapAim == 1 && P->Move) { P->Move->AimWorldYawDeg = HullYawNow; }   // 🔴 C-441 ③: このフレームに作る入力も船首の向きで送る（次のフレームからは TickAim が書く）
	P->SnapPlacedYaw = HullYawNow;   // 計器
	P->bSnapAimOwed = bDeadSeen && GXGearCCSnapAim == 1;   // 🔴 C-441 ②: 倒れている = 戻さなかった → 復帰の知らせで戻す（生きている = 済み）。🔴 監査 段 2b 1 巡目 気づき 8: 口の値に関係なく書く（倒れている間に口を替えると印が残った）
	if (GXGearCCSnapAimLines < 40)
	{
		++GXGearCCSnapAimLines;
		UE_LOG(LogTemp, Warning, TEXT("[CC-NETSNAP] %s %s ｜ %s ｜ 前の照準の世界の向き − 置き直した船首 %+.1f°・前の左右の値 %+.1f° ｜ xgear.CCSnapAim %d・倒れている %d"),
		       *P->GetName(), Where,
		       bReset ? TEXT("照準を船首へ戻した（ホストの置き直しと同じ）") : (bDeadSeen ? TEXT("倒れている = 戻さない（復帰の置き直しで戻す）") : TEXT("戻さない = 前の形（xgear.CCSnapAim 0）")),
		       OffWas, SideWas, GXGearCCSnapAim, bDeadSeen ? 1 : 0);
	}
}

void AXGearCCPawn::OnRep_NetOwn()
{
	// 持ち主だけに届く欄（番号つき）= 照合。同じ包みの NetPose はもう入っている（RepNotify は全部の欄を書いた後に呼ばれる）
	NetState.Pos = NetPose.Pos; NetState.Yaw = NetPose.Yaw; NetState.Vel = NetPose.Vel; NetState.Serial = NetPose.Serial;
	NetState.Seq = NetOwn.Seq; NetState.Rep = NetOwn.Rep; NetState.YawRate = NetOwn.YawRate; NetState.EnvMps = NetOwn.EnvMps;
	NetState.BoostMeter = NetOwn.BoostMeter; NetState.BoostIdleT = NetOwn.BoostIdleT; NetState.FallVz = NetOwn.FallVz; NetState.DropT = NetOwn.DropT;
	NetState.Flags = NetOwn.Flags;
	NetState.Flags2 = NetOwn.Flags2;
	NetState.SpeedPct = NetOwn.SpeedPct;
	NetState.FlyBaseZ = NetOwn.FlyBaseZ; NetState.FlyEN = NetOwn.FlyEN; NetState.FlyGraceT = NetOwn.FlyGraceT; NetState.LandX = NetOwn.LandX; NetState.LandY = NetOwn.LandY; NetState.FlyAutoT = NetOwn.FlyAutoT;
	NetState.ExtVX = NetOwn.ExtVX; NetState.ExtVY = NetOwn.ExtVY; NetState.ExtT = NetOwn.ExtT; NetState.ExtT0 = NetOwn.ExtT0;
	NetState.DashT = NetOwn.DashT; NetState.DashCdT = NetOwn.DashCdT; NetState.DashDirX = NetOwn.DashDirX; NetState.DashDirY = NetOwn.DashDirY;
	NetState.ClkStep = NetOwn.ClkStep;   // 🔴 監査 β §5t 破-1
	NetState.OwnStopClk = NetOwn.OwnStopClk; NetState.OwnStopT0 = NetOwn.OwnStopT0;   // 🔴 監査 β §5t 破-A
	NetState.PanT = NetOwn.PanT; NetState.PanCdT = NetOwn.PanCdT; NetState.PanOwnT = NetOwn.PanOwnT;   // 🔴 docs/78 §5z-17
	NetState.PBounceN = NetOwn.PBounceN; NetState.PReturnN = NetOwn.PReturnN;   // 🔴 tune9 段 1
	NetState.StakeSlowClk = NetOwn.StakeSlowClk; NetState.StakeSlowPct = NetOwn.StakeSlowPct;   // 🔴 RI1 段 2: 杭の減速の残り
	NetState.PanV = NetOwn.PanV;   // 🔴 RI1 段 5b A-1
	if (Move && bNetReady && Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn)
	{
#if !UE_BUILD_SHIPPING
		if (NetState.Serial != SeenPlaceSerial) { XGearCCRigHoldRespawn(this); }   // 試しの口（C-441 ②）: 同じ束で届いた時
#endif
		if (NetState.Serial != SeenPlaceSerial)
		{
			SeenPlaceSerial = NetState.Serial;   // サーバーが置き直した = 控えを捨てて跳ぶ
			Move->SnapToNet(NetState);
			VisOffset = FVector::ZeroVector;
			VisYawOff = 0.f;
			++NetHardSnaps;
			XGearCCSnapAimOnPlace(this, TEXT("置き直しの番号が変わった"));   // 🔴 RI1 段 2: ホストの PlaceAt と同じく照準を船首へ
			return;
		}
		const FVector Before = Hull->GetComponentLocation();
		const float BeforeYaw = Hull->GetComponentRotation().Yaw;
		float Err = 0.f, Shift = 0.f;
		int32 Replayed = 0;
		if (Move->Reconcile(NetState, Err, Shift, Replayed))
		{
			// 🔴 p229: 戻しの原因の札（1 回ごと・上限つき）。🔴 書式は tools/net/xgear_corr_cause.py が読む = 変えたら道具も直す
			if (Move->NetCauseLogged < GXGearCCNetCauseMax)
			{
				++Move->NetCauseLogged;
				const UXGearCCMovement::FCCCorrCause& Cz = Move->LastCause;
				const AXGearCCGameState* GSc = AXGearCCGameState::Get(GetWorld());
				UE_LOG(LogTemp, Warning, TEXT("[CC-NETCAUSE] 戻し t=%.2f 機体=%s seq=%u cm=%.1f 札=%s err=%.1f yaw=%.2f rep=%d sw=%d push=%d/%d/%d gap=%.0f/%.0f others=%d ext=%.2f/%.2f v=%.1f replay=%d ev=%d hitch=%.0f/%.2f drop=%d spd=%.2f/%.2f dz=%.1f prev=%u clk=%.2f wave=%d"),
				       GSc ? GSc->Elapsed() : 0.f, *GetName(), Cz.Seq, Cz.ShiftCm, (Cz.Cause == 0) ? TEXT("切り替え") : ((Cz.Cause == 1) ? TEXT("入力の欠け") : ((Cz.Cause == 2) ? TEXT("接触") : ((Cz.Cause == 3) ? TEXT("外力") : TEXT("その他")))), Cz.ErrCm, Cz.YawErrDeg, int32(Cz.Rep), int32(Cz.Sw),
				       Cz.PushPre, Cz.PushPost, Cz.PushReplay, Cz.GapNowCm, Cz.GapAckCm, Cz.Others, Cz.ExtMine, Cz.ExtSrv, Cz.VelMps, Cz.Replayed, int32(Cz.Ev),
				       Cz.HitchMs, Cz.HitchAgeS, Cz.DropIn, Cz.SpdMine, Cz.SpdSrv, Cz.ErrZCm, Cz.PrevSeq, Cz.ClockS, Cz.WavePush);   // 🔴 tune2: 後ろに足した欄（道具 xgear_corr_cause.py は ev= までを読む）
			}
			// 🔴 段 4 波 4: 寄せる上限 3 m → 15 m。相手から押された（突進が触れた 4.8 m・ゲートインパクト 14 m）ときの戻しは 3〜9 m（形 A・遅れ 100 ms）= 一瞬で跳ばず、押されて滑るように見せる
			VisOffset = (Shift < 1500.f) ? (VisOffset + Before - Hull->GetComponentLocation()) : FVector::ZeroVector;   // 15 m 超は即座に置く
			VisYawOff = (Shift < 1500.f) ? FMath::Clamp(VisYawOff + FMath::FindDeltaAngleDegrees(Hull->GetComponentRotation().Yaw, BeforeYaw), -45.f, 45.f) : 0.f;   // 🔴 段 4: 向きの段差も寄せる
		}
	}
}

void AXGearCCPawn::LogParity(const TCHAR* Side)
{
	// 🔴 食い違いの証人: 刻みが読むのに状態の構造体に入っていない物（運動の数・箱・cvar）。サーバーとクライアントの行を道具が比べる（tools/net/xgear_net_parity.py）
	static const TCHAR* Names[] = {
		TEXT("xgear.CCSimHz"), TEXT("xgear.CCGrip"), TEXT("xgear.CCRudderLag"), TEXT("xgear.CCRudderKV"), TEXT("xgear.CCRudderVRef"), TEXT("xgear.CCGroundFollow"),
		TEXT("xgear.CCHover"), TEXT("xgear.CCStepMax"), TEXT("xgear.CCFall"), TEXT("xgear.CCFallMin"), TEXT("xgear.CCAirSupport"), TEXT("xgear.CCWedgeSlide"),
		TEXT("xgear.CCTipMps"), TEXT("xgear.CCAirRule"), TEXT("xgear.CCEdgeScrub"), TEXT("xgear.CCEdgeAlign"), TEXT("xgear.CCDropEdgeHold"),
		TEXT("xgear.CCRide"), TEXT("xgear.CCHand"), TEXT("xgear.CCMobK"), TEXT("xgear.CCVMax"), TEXT("xgear.CCAcc"), TEXT("xgear.CCOmega0"), TEXT("xgear.CCBoostInf"),
		TEXT("xgear.CCRoleHullK"), TEXT("xgear.CCAssaultHullK"), TEXT("xgear.CCKitAsset"), TEXT("xgear.CCCoreScale"), TEXT("xgear.CCBridge"), TEXT("xgear.CCPawnPush") };   // 🔴 tune9 段 1（監査 e-9）: 押し合いの口
	FString Cv;
	for (const TCHAR* N : Names)
	{
		const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(N);
		Cv += FString::Printf(TEXT("%s=%s;"), N + 6, V ? *V->GetString() : TEXT("?"));
	}
	const FVector E = Hull->GetUnscaledBoxExtent();
	const UXGearCCMovement::FProtoCfg& Pk = Move->Proto;
	const FString Kind = FString::Printf(TEXT("型 %d・組 Idle=%.4f;Norm=%.4f;AccK=%.4f;Thr=%.4f;BstK=%.4f;Slide=%.4f;BrkK=%.4f;Cst=%.4f;Bnc=%.4f;BMin=%.4f;BMax=%.4f;Cut=%.4f;Ret=%.4f;Turn=%.4f;SCap=%.4f;Ast=%d;Fx=%d;Mode=%d;FbB=%.4f;FbG=%.4f;Cap=%.4f;Ceil=%.4f;Base=%.4f;PlsS=%.4f;Per=%.4f;PlsK=%.4f;Crs=%.4f;Ovr=%.4f;FxM=%d;Alw=%d;Zon=%d;Ramp=%.4f;Pls=%d;Lift=%.1f"), int32(Move->MoveKind),   // 🔴 tune9 段 1（監査 s1 L3）: 組の全部の欄（両側で同じはず・構造体の CRC は詰め物が不定 = 使わない）
		Pk.IdleMps, Pk.NormK, Pk.AccK, Pk.ThrustMps2, Pk.BoostK, Pk.SlideGrip, Pk.BrakeK, Pk.CoastMps2, Pk.Bounce, Pk.BounceMinMps, Pk.BounceMaxMps, Pk.BounceCutS, Pk.ReturnK, Pk.TurnK, Pk.SlideCapK, Pk.Assist, Pk.bBoostFx ? 1 : 0, Pk.BoostMode,
		Pk.FbBaseK, Pk.FbGain, Pk.CapK, Pk.CeilMps, Pk.BaseAccK, Pk.PulseSec, Pk.PeriodSec, Pk.PulseK, Pk.CruiseK, Pk.OverDecK, Pk.BoostFxMode, Pk.bBounceAlways ? 1 : 0, Pk.bZoneBounce ? 1 : 0, Pk.RampSec, Pk.bPulseOn ? 1 : 0, Move->MoveKind == 1 ? GCCProtoLiftCm : 0.f);
	UE_LOG(LogTemp, Warning, TEXT("[CC-PARITY] %s ｜ %s ｜ 役割 %d ｜ %s ｜ 数 VMax=%.4f;Acc=%.4f;Om=%.4f;Leg=%d;Brk=%.4f;Cst=%.4f;Ovr=%.4f;Rev=%.4f;VRef=%.4f;StopK=%.4f;KV=%.4f;Lag=%.4f;Grip=%.4f;BrkT=%.4f;BVMax=%.4f;BAcc=%.4f;BTurn=%.4f;BSec=%.4f;BReg=%.4f;BDel=%.4f;BMin=%.4f;BInf=%d ｜ 箱 %.3f×%.3f×%.3f（運動 %.3f・%.3f・%.3f）｜ cvar %s"),
	       Side, *GetName(), RoleIdx, *Kind, Move->VMaxMps, Move->AccMps2, Move->Omega0Deg, Move->bLegacy ? 1 : 0, Move->BrakeAccMps2, Move->CoastAccMps2, Move->OverBleedMps2, Move->RevRatioK,
	       Move->RudderVRefMps, Move->StopK, Move->RudderKVK, Move->RudderLagS, Move->GripK, Move->BrakeTurnK, Move->BoostVMaxMps, Move->BoostAccK, Move->BoostTurnK,
	       Move->BoostSec, Move->BoostRegenSec, Move->BoostRegenDelay, Move->BoostMinStart, Move->bBoostInfinite ? 1 : 0,
	       E.X, E.Y, E.Z, Move->HalfLenCm, Move->HalfWidCm, Move->HalfHeightCm, *Cv);
}

// ════ 🔴 段 3: 主射撃（docs/89 §3）════
FVector AXGearCCPawn::MuzzleWorld(const FVector& Dir) const
{
	return Hull->GetComponentLocation() + FVector(0.f, 0.f, 30.f) + Dir * ((Move ? Move->HalfLenCm : 160.f) + 60.f);
}

float AXGearCCPawn::NetLeadSec() const
{
	// 控えの数 = サーバーがまだ知らせてこない入力の数 ≈ 行きの遅れ + サーバーの溜め + 帰りの遅れ。手元のサーバーの時刻は帰りの遅れの分だけ古い = 足すとちょうど合う（実測 = docs/86 §4.1）
	//   上限 60 刻み（0.5 秒）= 知らせが欠けて控えが伸びたときに、先行分が伸び続けない
	if (!Move || Move->NetMode != UXGearCCMovement::ECCNetMode::ClientOwn) { return 0.f; }
	return float(FMath::Min(Move->History.Num(), 60)) * Move->FixedDt * XGearCCSimStat::LeadK();
}

bool AXGearCCPawn::InOwnBaseZone() const
{
	const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	if (!B) { return false; }
	const FVector2D Here = MapXY();
	for (const FXGearCCSite& S : B->Sites)
	{
		if (S.Kind == TEXT("base") && S.Team == Team && FVector2D::Distance(Here, S.P) <= BaseZoneRM) { return true; }
	}
	return false;
}

bool AXGearCCPawn::MuzzleBlocked(const FVector& Muzzle) const
{
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCMuzzle), false, this);
	FHitResult H;
	return GetWorld()->LineTraceSingleByObjectType(H, Hull->GetComponentLocation() + FVector(0.f, 0.f, 30.f), Muzzle, Obj, Q);
}

// 🔴 RI1 段 4（DESIGN_ri1.md §16.17 C）: ストアの入力を運動の欄へ入れる（HUD の描画の中で作らない = xgear.CCHud 0 でも買える）。口の 16 が切 = 何も入れない
#if !UE_BUILD_SHIPPING
static FString GXGearCCRdmRigHold;
static FString GXGearCCRdmRigDrop;
static FAutoConsoleVariableRef CVarXGearCCRdmRigDrop(TEXT("xgear.CCRdmRigDrop"), GXGearCCRdmRigDrop, TEXT("CC RI1 段 4 のリグ（手元・開発の版だけ）: 試合の時計の窓の間、入力の包みを送らない（入力の途切れ）。形 = <始まりの秒>:<秒>[/...]"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCRdmRigHold(TEXT("xgear.CCRdmRigHold"), GXGearCCRdmRigHold, TEXT("CC RI1 段 4 のリグ（手元・開発の版だけ）: 試合の時計で買う長押し / V を押す。形 = <始まりの秒>:<秒>:<品の番号 + 1 か v>[/...]（例 40:1.5:1/50:0.2:v）"), ECVF_Cheat);
#endif
FXGearCCStoreUi& AXGearCCPawn::StoreUi() { static FXGearCCStoreUi S; return S; }

void AXGearCCPawn::TickRdmInput(APlayerController* PC)
{
	if (!Move) { return; }
	const AXGearCCGameState* Gs = AXGearCCGameState::Get(GetWorld());
	if (!Gs || (Gs->RuleRi & 16) == 0) { Move->bRdmUse = false; Move->bRdmBuy = false; Move->RdmItem = 0; return; }
	// 🔴 RI1 段 4・ビルド 3（DESIGN_ri1.md §16.3・§16.17 C・G）: 手元のストアの状態（選び・R の画面・長押し）をここで回す = HUD は読んで描くだけ（xgear.CCHud 0 でも買える）。
	//    🔴 段 4b（§16.18 B・F・docs/100 §18）: 枠・並び・空の 5 秒はサーバーが持つ = ここは持ち主だけの欄 RdmSlots を読むだけ（手元で枠を回さない・先読みしない）。
	//    サーバーへ送るのは「買う長押し + 品の番号」と「V」だけ（上りの欄は段 4 のまま）。0.8 秒・残高・条件・枠に出ているかはサーバーが決める（手元の輪は見えだけ）。
	//    数字キーのタップ = 枠を選ぶだけ（「もう一度タップで次の品へ」は無い）。R の画面 = 枠 0〜2 だけ指せる（枠に出ていない品は買えない）。空の枠は長押しが始まらない。
	//    出来事（買えた・退けた・使った）= 持ち主だけの欄の回数が「進んだ」時だけ読む（初めて届いた値・試合の外の値・戻った値は黙って合わせる = 設計の監査 F-4）
	namespace Rdm = XGearCC::Rdm;
	FXGearCCStoreUi& U = StoreUi();
	UWorld* Wd = GetWorld();
	const double Now = Wd->GetRealTimeSeconds();
	auto KeyOf = [](uint8 It1) -> const TCHAR* { const Rdm::FItem* It = It1 ? Rdm::Find(int32(It1) - 1) : nullptr; return It ? It->Key : TEXT("-"); };
	const uint32 SlotsNet = NetSkill.RdmSlots;   // 🔴 段 4b: 枠 = サーバーが持つ（持ち主だけの欄）
	// 🔴 RI1 段 5c A（DESIGN_ri1.md §16.21 C・Rb 2026-12-27）: 出撃の前の秒読みの間 = 枠は見える・選べる・R の画面は開く（説明を読む）。買う長押しは始まらない・上りの 3 欄は 0（下の終わり）
	const bool bPre = (Gs->Phase == EXGearCCPhase::PreMatch) && (GXGearCCPreGate & 1) != 0;
	if (U.World.Get() != Wd)
	{
		U = FXGearCCStoreUi();
		U.World = Wd;
		for (int32 k = 0; k < 3; ++k) { U.Raw[k] = uint8((SlotsNet >> (8 * k)) & 255); U.Slot[k] = (U.Raw[k] == Rdm::SlotWait) ? uint8(0) : U.Raw[k]; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: 枠 = サーバーの欄を読む（初めて）= [%s・%s・%s]（値段の組 %d・試しの行 %d・シールドの口 %d・ロール %d）"),
		       KeyOf(U.Slot[0]), KeyOf(U.Slot[1]), KeyOf(U.Slot[2]), Gs->RdmCfg & 1, (Gs->RdmCfg >> 1) & 1, (Gs->RuleRi >> 3) & 1, RoleIdx);
#if !UE_BUILD_SHIPPING
		{
			// 並びの式の確かめ（🔴 段 5a = 枠ごとの並び・docs/100 §19 の 1）: 枠 2 = [メガ・砂時計] → メガの次 = 砂時計 → 砂時計の次 = メガ ／ 砂時計を飛ばす間 = メガの次もメガ ／ 並びが 1 品 = 同じ品 ／ 並びが砂時計だけで飛ばす = 出せる品が無い（0）／ 頭から置く = メガ
			const uint8 L2[2] = { 2, 3 }; const uint8 L1[1] = { 1 }; const uint8 LH[1] = { 3 };
			const bool b1 = (Rdm::NextInSlot(L2, 2, 2, 0) == 3), b2 = (Rdm::NextInSlot(L2, 2, 3, 0) == 2), b3 = (Rdm::NextInSlot(L2, 2, 2, 3) == 2), b4 = (Rdm::NextInSlot(L1, 1, 1, 0) == 1), b5 = (Rdm::NextInSlot(LH, 1, 3, 3) == 0), b6 = (Rdm::NextInSlot(L2, 2, 0, 0) == 2);
			UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 並びの式の確かめ（枠ごとの並び: 交互・交互・飛ばす・1 品・出せる品が無い・頭から）: %s（%d %d %d %d %d %d）"), (b1 && b2 && b3 && b4 && b5 && b6) ? TEXT("✅ 同じ") : TEXT("❌ 違う"), b1 ? 1 : 0, b2 ? 1 : 0, b3 ? 1 : 0, b4 ? 1 : 0, b5 ? 1 : 0, b6 ? 1 : 0);
		}
#endif
	}
	const bool bGap = (GFrameCounter - U.Frame) > 2;   // 入力を読まない回りが挟まった（Esc の画面・シェル）= 押した瞬間を作らない
	U.Frame = GFrameCounter;
	bool bPractice = false;
	for (TActorIterator<AXGearShell> It(Wd); It; ++It) { bPractice = It->IsPracticeLive(); break; }
	const bool bOff = XGearCCFlow::IsMenu() || XGearCCFlow::LeaveConfirm() || XGearCCCfg::StoreKeysOff() || (bPractice && XGearCCCfg::StoreKeysPractice() == 0);
	static const FKey K[7] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::R, EKeys::Escape, EKeys::LeftMouseButton, EKeys::V };
	bool Dn[7], Pr[7], Rl[7];
	for (int32 i = 0; i < 7; ++i)
	{
		Dn[i] = !bOff && PC->IsInputKeyDown(K[i]);
		Pr[i] = Dn[i] && !U.Key[i] && !bGap;
		Rl[i] = !Dn[i] && U.Key[i];
		U.Key[i] = Dn[i];
	}
	if (bOff || bGap)
	{
		if (U.bOpen) { U.bOpen = false; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: 画面を閉じた（%s）"), bOff ? TEXT("画面の段・抜ける確かめ・キーを止める口") : TEXT("入力を読まない回りが挟まった")); }
		if (U.HoldKind != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: 長押しを止めた（%s・品 %s）"), bOff ? TEXT("画面の段・抜ける確かめ・キーを止める口") : TEXT("入力を読まない回りが挟まった"), KeyOf(U.HoldItem)); }
		U.HoldKind = 0; U.HoldItem = 0; U.HoldSlot = -1;
	}
	// 🔴 段 5c A（実装の監査 1 巡目 4）: 秒読みの間に開いた R の画面は、出撃の瞬間に閉じる = 暗い画面・止まった照準で試合を始めない。出撃の後に自分で開いた画面には触らない
	const bool bPreNow = Gs->Phase == EXGearCCPhase::PreMatch;
	const bool bDeployClose = U.bWasPre && !bPreNow && U.bOpen && (GXGearCCPreGate & 4) != 0;
	U.bWasPre = bPreNow;
	if (bDeployClose) { U.bOpen = false; ++U.LogN[0]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: 出撃 = 秒読みの間に開いた画面を閉じた")); }
	// 🔴 段 4b: 枠の変わり目（届いた欄 → 前の回りの写し）。空になった = その時から表の 5 秒を実時間で数える（サーバーの時刻と比べない）/ 品が出た = 滑り込む動き
	//    🔴 §16.18 H の F-2: 5 秒を数え始めるのは「品 → 255（買った後の空）」を、入力を読んでいる回りに見た時だけ。途中から見た 255 = 輪だけ・数字なし（EmptyT −1）。
	//       0（品が無い = 2 試合目の 0 戻り・口の切・並びが 3 品より少ない）= 待っていない = 輪も数字も出さない
	for (int32 k = 0; k < 3; ++k)
	{
		const uint8 Raw = uint8((SlotsNet >> (8 * k)) & 255);
		if (Raw == U.Raw[k]) { continue; }
		const uint8 WasRaw = U.Raw[k], Was = U.Slot[k];
		const uint8 Cur = (Raw == Rdm::SlotWait) ? uint8(0) : Raw;
		const double EmptyAt = U.EmptyT[k];
		U.Raw[k] = Raw; U.Slot[k] = Cur; ++U.LogN[2];
		if (Raw == Rdm::SlotWait) { U.EmptyWas[k] = Was; U.EmptyT[k] = (Was != 0 && U.bSeen && !bGap) ? Now : -1.0; }
		else if (Cur != 0) { U.RollT[k] = Now; U.EmptyT[k] = -1.0; }
		else { U.EmptyWas[k] = 0; U.EmptyT[k] = -1.0; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: %d 番の枠が替わった（サーバーの欄）%s → %s = [%s・%s・%s]%s"), k + 1, WasRaw == Rdm::SlotWait ? TEXT("空（待っている）") : (Was ? KeyOf(Was) : TEXT("品が無い")),
		       Raw == Rdm::SlotWait ? TEXT("空（次の品を待っている）") : (Cur ? KeyOf(Cur) : TEXT("品が無い")), KeyOf(U.Slot[0]), KeyOf(U.Slot[1]), KeyOf(U.Slot[2]),
		       (Raw == Rdm::SlotWait && U.EmptyT[k] < 0.0) ? TEXT("（いつ空になったか分からない = 残りの数字は出さない）") : (Cur != 0 && WasRaw == Rdm::SlotWait && EmptyAt >= 0.0) ? *FString::Printf(TEXT("（空が届いてから %.2f 秒）"), Now - EmptyAt) : TEXT(""));
	}
	if (bGap) { for (int32 k = 0; k < 3; ++k) { U.EmptyT[k] = -1.0; } }
	// 長押しの途中で、その枠の品が替わった・空になった（答えが来る前）= 長押しを止める（見ていない品を買わない）。
	//   🔴 同じ回りに「買えた」の答えが届いている時は止めない（買うと枠が空になる = 答えと一緒に届く。止めると、下の答えの枝が「押してから」を読めない）
	const bool bBuyAnsNow = U.bSeen && uint8(NetSkill.RdmSeq - U.SeqSeen) != 0;
	if (U.HoldKind != 0 && !U.bHoldAns && !bBuyAnsNow && (U.HoldSlot < 0 || U.HoldSlot > 2 || U.Slot[U.HoldSlot] != U.HoldItem)) { U.HoldKind = 0; }
	if (Pr[3] && !bDeployClose)
	{
		U.bOpen = !U.bOpen; ++U.LogN[0];
		if (U.bOpen && U.Sel < 0) { U.Sel = 0; }
		U.SelT = Now;
		XGearCCSound::Play(U.bOpen ? XGearCCSound::EId::UiOpen : XGearCCSound::EId::UiBack);
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: R = 画面を%s"), U.bOpen ? TEXT("開いた（照準と射撃は止まる・移動はできる）") : TEXT("閉じた"));
	}
	else if (Pr[4] && U.bOpen)
	{
		U.bOpen = false; XGearCCCfg::SetStoreEscEaten(); ++U.LogN[0];
		XGearCCSound::Play(XGearCCSound::EId::UiBack);
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: Esc = 画面を閉じた"));
	}
	// 指す所（R の画面の間）: 枠 0〜2 だけ（HUD が置いた箱）。🔴 段 4b: 並びの品を真ん中に並べない = 枠に出ていない品は指せない
	U.HovSlot = -1;
	if (U.bOpen)
	{
		float Mx = 0.f, My = 0.f;
		if (PC->GetMousePosition(Mx, My))
		{
			for (int32 k = 0; k < 3; ++k) { const FVector4f R = XGearCCCfg::StoreRect(k); if (R.Z > R.X && Mx >= R.X && Mx <= R.Z && My >= R.Y && My <= R.W) { U.HovSlot = k; } }
		}
		if (U.HovSlot >= 0 && U.HovSlot != U.Sel) { U.Sel = U.HovSlot; U.SelT = Now; ++U.LogN[1]; XGearCCSound::Play(XGearCCSound::EId::UiMove); }
	}
	auto EmptyPress = [&](int32 k, const TCHAR* How)
	{
		U.WaitT = Now; U.WaitSlot = k; U.WaitKind = bPre ? 3 : ((U.Raw[k] == Rdm::SlotWait) ? 1 : 2); ++U.LogN[7];
		XGearCCSound::Play(XGearCCSound::EId::UiDeny);
		if (bPre) { UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: %s = %d 番の枠（品 %s）= 出撃の前は買えない = 長押しは始まらない"), How, k + 1, KeyOf(U.Slot[k])); return; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: %s = %d 番の枠は空（%s）= 長押しは始まらない"), How, k + 1, U.WaitKind == 1 ? TEXT("次の品を待っている") : TEXT("品が無い"));
	};
	// 数字キー: 押す = 枠を選ぶ + 買う長押しを始める（品は押した時に留める・空の枠は始まらない）。🔴 段 4b: 短く離す = 何も起きない（選んだまま）
	for (int32 k = 0; k < 3; ++k)
	{
		if (Pr[k])
		{
			const bool bWasSel = (U.Sel == k);
			U.Sel = k; U.SelT = Now;
			if (!bWasSel) { ++U.LogN[1]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: %d キー = %d 番の枠を選んだ（品 %s）"), k + 1, k + 1, KeyOf(U.Slot[k])); }
			if (U.Slot[k] != 0 && !bPre)
			{
				U.HoldKind = 1; U.HoldSlot = k; U.HoldItem = U.Slot[k]; U.HoldT0 = Now; U.bHoldAns = false;
				if (!bWasSel) { XGearCCSound::Play(XGearCCSound::EId::UiMove); }
			}
			else { U.HoldKind = 0; EmptyPress(k, TEXT("数字キー")); }
		}
		if (Rl[k] && U.HoldKind == 1 && U.HoldSlot == k)
		{
			if (!U.bHoldAns) { UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: %d キーを離した（%.0f ms・満ちる前）= 何も起きない（枠 [%s・%s・%s] のまま）"), k + 1, (Now - U.HoldT0) * 1000.0, KeyOf(U.Slot[0]), KeyOf(U.Slot[1]), KeyOf(U.Slot[2])); }
			U.HoldKind = 0;
		}
	}
	if (U.HoldKind == 1 && (U.HoldSlot < 0 || !Dn[U.HoldSlot])) { U.HoldKind = 0; }
	// R の画面: 指している枠の品を左の長押しで買う。指す枠が替わったら止める
	if (U.bOpen && Pr[5] && U.HoldKind == 0 && U.HovSlot >= 0)
	{
		if (U.Slot[U.HovSlot] != 0 && !bPre) { U.HoldKind = 2; U.HoldSlot = U.HovSlot; U.HoldItem = U.Slot[U.HovSlot]; U.HoldT0 = Now; U.bHoldAns = false; }
		else { EmptyPress(U.HovSlot, TEXT("左クリック")); }
	}
	else if (U.HoldKind == 2 && (!Dn[5] || !U.bOpen || (!U.bHoldAns && U.HovSlot != U.HoldSlot))) { U.HoldKind = 0; }
	if (U.HoldKind != 0) { U.SelT = Now; }
	if (U.Sel >= 0 && !U.bOpen && Now - U.SelT > 10.0) { U.Sel = -1; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: 選択が外れた（10 秒）")); }
	// サーバーの答え（持ち主だけの欄）
	{
		const uint32 Pouch = NetSkill.RdmPouch;
		const bool bPlay = (Gs->Phase == EXGearCCPhase::Playing || Gs->Phase == EXGearCCPhase::Endgame || Gs->Phase == EXGearCCPhase::Overtime);
		if (bGap) { U.bSeen = false; }   // 🔴 監査 2 巡目 判断できない 6: 入力を読まない回りが挟まった後（シェル・2 試合目の間）は、届いている回数に黙って合わせ直す（前の試合の回数を出来事と読まない）
		if (U.bSeen && bPlay)
		{
			const uint8 dS = uint8(NetSkill.RdmSeq - U.SeqSeen), dD = uint8(NetSkill.RdmDeny - U.DenySeen), dU = uint8(NetSkill.RdmUseSeq - U.UseSeen);
			auto PouchN = [](uint32 Pk) { int32 N = 0; for (int32 i = 0; i < 3; ++i) { if ((Pk >> (8 * i)) & 255) { ++N; } } return N; };
			if (dS >= 1 && dS < 128)
			{
				const uint8 It1 = NetSkill.RdmLast & 127; const bool bToPouch = (NetSkill.RdmLast & 128) != 0;
				// 🔴 段 4b: 買えた枠 = この回りに空になった枠（同じ器で一緒に届く）。無ければ長押しの枠。どちらも無い = 試しの口で渡した（枠を通らない）
				int32 At = -1;
				for (int32 k = 0; k < 3; ++k) { if (U.Slot[k] == 0 && U.EmptyWas[k] == It1 && U.EmptyT[k] == Now) { At = k; break; } }
				if (At < 0 && U.HoldKind != 0 && U.HoldItem == It1) { At = U.HoldSlot; }
				U.BuyT = Now; U.BuyItem = It1; U.bBuyPouch = bToPouch; U.BuySlot = At; U.BuyPouchAt = FMath::Max(0, PouchN(Pouch) - 1);
				U.bHoldAns = true; ++U.LogN[3];
				XGearCCSound::Play(XGearCCSound::EId::Confirm);
				UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: 買えた（サーバーの答え・回数 %d → %d）品 %s = %s ｜ 残高 %d・ポーチ %06x ｜ 押してから %.0f ms"),
				       U.SeqSeen, NetSkill.RdmSeq, KeyOf(It1), bToPouch ? TEXT("ポーチへ") : TEXT("その場で使った"), NetSkill.Hash, Pouch, U.HoldKind != 0 ? (Now - U.HoldT0) * 1000.0 : -1.0);
			}
			if (dD >= 1 && dD < 128)
			{
				const int32 Why = NetSkill.RdmDenyWhy;
				U.DenyT = Now; U.DenyWhy = uint8(Why); ++U.LogN[4];
				if (Why == 6) { U.DenyItem = 0; U.DenySlot = -2; }
				else
				{
					U.DenyItem = U.HoldItem; U.DenySlot = (U.HoldKind != 0) ? U.HoldSlot : -1;
					if (U.DenySlot < 0) { for (int32 k = 0; k < 3; ++k) { if (U.Slot[k] == U.HoldItem && U.HoldItem != 0) { U.DenySlot = k; break; } } }
					U.bHoldAns = true;
				}
				XGearCCSound::Play(XGearCCSound::EId::UiDeny);
				UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: 退けられた（サーバーの答え・回数 %d → %d）理由 %d ｜ 品 %s ｜ 残高 %d・ポーチ %06x"), U.DenySeen, NetSkill.RdmDeny, Why, KeyOf(U.DenyItem), NetSkill.Hash, Pouch);
			}
			if (dU >= 1 && dU < 128)
			{
				U.UseT = Now; U.UseItem = NetSkill.RdmUseItem; U.UseAt = -1; ++U.LogN[5];
				if (PouchN(Pouch) < PouchN(U.PouchSeen)) { for (int32 i = 0; i < 3; ++i) { if (((Pouch >> (8 * i)) & 255) != ((U.PouchSeen >> (8 * i)) & 255)) { U.UseAt = i; break; } } }
				if (U.UseAt >= 0) { XGearCCSound::Play(XGearCCSound::EId::UiTick); }
				UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: 使われた（サーバーの答え・回数 %d → %d）品 %s = %s ｜ ポーチ %06x → %06x"), U.UseSeen, NetSkill.RdmUseSeq, KeyOf(U.UseItem),
				       U.UseAt >= 0 ? *FString::Printf(TEXT("ポーチの口 %d から"), U.UseAt + 1) : TEXT("買ってその場で"), U.PouchSeen, Pouch);
			}
		}
		U.bSeen = true; U.SeqSeen = NetSkill.RdmSeq; U.DenySeen = NetSkill.RdmDeny; U.UseSeen = NetSkill.RdmUseSeq; U.PouchSeen = Pouch;
	}
#if !UE_BUILD_SHIPPING
	if (Now - U.NetLogT >= 10.0 || Now < U.NetLogT)
	{
		// 証人の行（開発の版だけ）: この手元に届いている「ほかの機体」の持ち主だけの欄。クライアント = 全部 0 のはず（敵にも味方にも配らない）/ サーバー・スタンドアロン = 0 でない（計器が働く事の対照）
		U.NetLogT = Now;
		int32 OthN = 0, OthHashN = 0, OthPouchN = 0, OthSeqN = 0, OthSlotN = 0, OthFxN = 0; int64 OthHash = 0;
		for (TActorIterator<AXGearCCPawn> It(Wd); It; ++It)
		{
			if (*It == this) { continue; }
			++OthN; OthHash += It->NetSkill.Hash;
			if (It->NetSkill.Hash != 0) { ++OthHashN; }
			if (It->NetSkill.RdmPouch != 0) { ++OthPouchN; }
			if (It->NetSkill.RdmSeq != 0 || It->NetSkill.RdmDeny != 0 || It->NetSkill.RdmUseSeq != 0) { ++OthSeqN; }
			if (It->NetSkill.RdmSlots != 0) { ++OthSlotN; }
			if (It->NetSkill.RdmFx != 0) { ++OthFxN; }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-NET4B] 手元に届いている枠と効果の欄（%s・t=%.1f）: 自分 = 枠 %06x・効果 %d ｜ ほかの機体 %d 機 = 枠が 0 でない %d 機・効果が 0 でない %d 機"),
		       GetNetMode() == NM_Client ? TEXT("クライアント") : TEXT("サーバー / スタンドアロン"), Gs->Elapsed(), NetSkill.RdmSlots, int32(NetSkill.RdmFx), OthN, OthSlotN, OthFxN);
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-NET] 手元に届いている持ち主だけの欄（%s・t=%.1f）: 自分 = 残高 %d・ポーチ %06x・買えた %d・退けた %d・使われた %d ｜ ほかの機体 %d 機 = 残高が 0 でない %d 機（和 %lld）・ポーチが空でない %d 機・回数が 0 でない %d 機"),
		       GetNetMode() == NM_Client ? TEXT("クライアント") : TEXT("サーバー / スタンドアロン"), Gs->Elapsed(), NetSkill.Hash, NetSkill.RdmPouch, NetSkill.RdmSeq, NetSkill.RdmDeny, NetSkill.RdmUseSeq, OthN, OthHashN, OthHash, OthPouchN, OthSeqN);
	}
#endif
	bool bUse = Dn[6], bBuy = (U.HoldKind != 0 && U.HoldItem != 0); uint8 Item = bBuy ? U.HoldItem : uint8(0);
	if (Pr[6]) { ++U.LogN[6]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16: V を押した（ポーチ %06x）"), NetSkill.RdmPouch); }
#if !UE_BUILD_SHIPPING
	if (!GXGearCCRdmRigHold.IsEmpty())
	{
		const float Tm = (Gs->MatchStartTime < 0.f && Gs->PreEndTime >= 0.f) ? FMath::Min(Gs->Now() - Gs->PreEndTime, -0.001f) : Gs->Elapsed();   // 🔴 段 5c A: 出撃の前 = 負の秒（−1.5 = 出撃の 1.5 秒前）
		TArray<FString> Parts; GXGearCCRdmRigHold.ParseIntoArray(Parts, TEXT("/"));
		for (const FString& Pt : Parts)
		{
			TArray<FString> F; Pt.ParseIntoArray(F, TEXT(":"));
			if (F.Num() < 3) { continue; }
			const float T0 = FCString::Atof(*F[0]), Du = FCString::Atof(*F[1]);
			if (Tm < T0 || Tm >= T0 + Du) { continue; }
			if (F[2] == TEXT("v")) { bUse = true; } else { bBuy = true; Item = uint8(FMath::Clamp(FCString::Atoi(*F[2]), 0, 255)); }
		}
	}
#endif
	if (bPre) { bUse = false; bBuy = false; Item = 0; }   // 🔴 段 5c A: 出撃の前 = 上りの 3 欄は 0（前と同じ包み）。リグの買う印もここで止まる
	Move->bRdmUse = bUse; Move->bRdmBuy = bBuy && Item != 0; Move->RdmItem = Move->bRdmBuy ? Item : uint8(0);
	XGearCCCfg::SetStoreOpen(U.bOpen || XGearCCCfg::StoreOpenForce() != 0);
}

void AXGearCCPawn::TickFireInput()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !Move || !Cam) { return; }
	bool bWant = PC->IsInputKeyDown(EKeys::LeftMouseButton) && !XGearCCCfg::StoreOpen() && !XGearCCCfg::MapStopsAim();   // 🔴 HUD4 段 B: R のストアの画面 = 射撃は止まる（左長押し = 買う見え）
	// 照準の先 = カメラの中心の線が最初に当たる所（無ければ 300 m 先）→ 砲口からそこへの向き
	const FVector CL = Cam->GetComponentLocation(), CF = Cam->GetForwardVector();
	FVector Target = CL + CF * 30000.f;
	{
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
		Obj.AddObjectTypesToQuery(ECC_Pawn);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCAim), false, this);
		FHitResult H;
		const float Skip = float(FVector::Dist(CL, Hull->GetComponentLocation())) + 250.f;   // 自機の手前（カメラと船体の間の物）は狙わない
		if (GetWorld()->LineTraceSingleByObjectType(H, CL + CF * Skip, Target, Obj, Q)) { Target = H.ImpactPoint; }
	}
	if (XGearCCSimStat::NetAutoFire())
	{
		// 試し（T3）: いちばん近い敵（射程の内）の中心を自動で狙って撃つ
		const float Range = XGearCCCfg::WeaponOf(RoleIdx, XGearCCCfg::TuneOf(GetWorld())).RangeM * 100.f;
		float Best = Range;
		bWant = false;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
		{
			if (It->Team == Team || It->bDead) { continue; }
			const float D = float(FVector::Dist(It->GetActorLocation(), GetActorLocation()));
			if (D < Best)
			{
				Best = D; Target = It->GetActorLocation(); bWant = true;
				// 🔴 段 5（動く的の T3）: 届いた速度 × 弾が届くまでの秒 だけ先を狙う
				if (XGearCCSimStat::NetAutoFireMode() >= 2) { Target += It->NetPose.Vel * (D / FMath::Max(XGearCCCfg::WeaponOf(RoleIdx, XGearCCCfg::TuneOf(GetWorld())).SpeedMps * 100.f, 1.f)); }
			}
		}
	}
	if (XGearCCFeel::RigFire()) { bWant = true; }   // 試し用（基準 M8）: 狙いは上のカメラの中心の線のまま = 実の入力の道
	const FVector From = Hull->GetComponentLocation() + FVector(0.f, 0.f, 30.f);
	const FRotator R = (Target - From).GetSafeNormal().Rotation();
	Move->bFire = bWant && !bDead;
	// 🔴 段 4: スキルの入力（Q・E・F・右クリック）。押している間 = 真（立ち上がりはサーバーが入力の列で見る）
	Move->bSkillQ = PC->IsInputKeyDown(EKeys::Q);
	Move->bSkillE = PC->IsInputKeyDown(EKeys::E);
	Move->bSkillF = PC->IsInputKeyDown(EKeys::F);
	Move->bSkillAlt = PC->IsInputKeyDown(EKeys::RightMouseButton) && !XGearCCCfg::StoreOpen() && !XGearCCCfg::MapStopsAim();   // 🔴 HUD4 段 B: 右長押し = 予約の見え
	TickRdmInput(PC);   // 🔴 RI1 段 4: ストアの入力（V・買う長押し・品の番号）
	if (XGearCCSimStat::NetAutoSkill())
	{
		// 試し（段 4）: 試合の時計の 12 秒の周期で押す（サーバーの台本 5 の 減速 3〜6・麻痺 8〜9.5 と重ならない所）
		const AXGearCCGameState* GSa = AXGearCCGameState::Get(GetWorld());
		const float Ct = (GSa && GSa->MatchStartTime >= 0.f) ? FMath::Fmod(GSa->Elapsed(), 12.f) : -1.f;
		Move->bSkillQ = (Ct >= 0.5f && Ct < 2.5f);
		Move->bSkillF = (Ct >= 10.f && Ct < 10.3f);
		Move->bSkillE = (Ct >= 11.f && Ct < 11.8f);
	}
	Move->FireYawDeg = R.Yaw;
	Move->FirePitchDeg = R.Pitch;
	if (XGearCCSimStat::NetAutoSkillMode() == 3)
	{
		// 試し（段 4 波 3・形 A の T4a）: 試合の時計の 12 秒の周期で、1.0 秒に右クリック（飛ぶ）・7.0 秒に右クリック（切る）
		const AXGearCCGameState* GS3 = AXGearCCGameState::Get(GetWorld());
		const float C3 = (GS3 && GS3->MatchStartTime >= 0.f) ? FMath::Fmod(GS3->Elapsed(), 12.f) : -1.f;
		Move->bSkillQ = false; Move->bSkillE = false; Move->bSkillF = false;
		Move->bSkillAlt = (C3 >= 1.f && C3 < 1.1f) || (C3 >= 7.f && C3 < 7.1f);
	}
	if (XGearCCSimStat::NetAutoSkillMode() == 6)
	{
		// 🔴 監査 β §5t 破-3（形 A の証拠）: 試合の時計の 12 秒の周期 = 0.5〜2.5 秒 右クリック（スコープ・バリア・透明・道）/ 4.0 秒 Q（進む壁・影分身・リペア）/
		//    4.6 秒 もう一度 Q（進む壁を途中で止める）/ 10.0 秒 F（奥の手 = 溜まっていれば）。向き = 機体の向き（道・壁は前へ）
		const AXGearCCGameState* GS6 = AXGearCCGameState::Get(GetWorld());
		const float C6 = (GS6 && GS6->MatchStartTime >= 0.f) ? FMath::Fmod(GS6->Elapsed(), 12.f) : -1.f;
		Move->bSkillAlt = (C6 >= 0.5f && C6 < 2.5f);
		Move->bSkillQ = (C6 >= 4.0f && C6 < 4.1f) || (C6 >= 4.6f && C6 < 4.7f);
		Move->bSkillE = false;
		Move->bSkillF = (C6 >= 10.f && C6 < 10.1f);
		Move->FireYawDeg = float(GetActorRotation().Yaw);
		Move->FirePitchDeg = 0.f;
	}
	if (XGearCCSimStat::NetAutoSkillMode() == 5)
	{
		// 試し（段 4 波 4・形 A の T4a）: 12 秒の周期で 1.0 秒に Q（突進）。向き = 機体の向き
		const AXGearCCGameState* GS5 = AXGearCCGameState::Get(GetWorld());
		const float C5 = (GS5 && GS5->MatchStartTime >= 0.f) ? FMath::Fmod(GS5->Elapsed(), 12.f) : -1.f;
		Move->bSkillE = false; Move->bSkillF = false; Move->bSkillAlt = false;
		Move->bSkillQ = (C5 >= 1.f && C5 < 1.1f);
		Move->FireYawDeg = float(GetActorRotation().Yaw);
		Move->FirePitchDeg = 0.f;
	}
	if (XGearCCSimStat::NetAutoSkillMode() == 7) { XGearCCTestWall::ClientDrive(this, 0.f); }   // RI1 段 1d: 台本 63 のクライアントの側（壁へ向かって走る）
	if (XGearCCSimStat::NetAutoSkillMode() == 4)
	{
		// 試し（段 4 波 3・形 A）: 30 秒の周期。1 秒 = 飛ぶ・前へ全開 → 7 秒 = 切る（空洞の上なら猶予）→ 指さない = 猶予が切れて自動着地
		const AXGearCCGameState* GS4 = AXGearCCGameState::Get(GetWorld());
		const float C4 = (GS4 && GS4->MatchStartTime >= 0.f) ? FMath::Fmod(GS4->Elapsed(), 30.f) : -1.f;
		Move->bSkillQ = false; Move->bSkillE = false; Move->bSkillF = false;
		Move->bSkillAlt = (C4 >= 1.f && C4 < 1.1f) || (C4 >= 7.f && C4 < 7.1f);
		Move->Throttle = (C4 >= 1.5f && C4 < 7.f) ? 1.f : 0.f;
		Move->Steer = 0.f;
		Move->bBrake = !(C4 >= 1.5f && C4 < 7.f);
		Move->bAimSteer = false;
	}
	if (XGearCCSimStat::NetAutoSkillMode() == 2)
	{
		// 試し（段 4・上りの量の重い側）: 照準へ舵 入・射撃を押したまま・照準を振り続ける（狙う向き 3 B + 撃つ向き 4 B が毎刻み変わる）
		const float Tm = GetWorld()->GetTimeSeconds();
		const float Sw = FMath::Fmod(Tm * 40.f, 360.f);
		Move->bSkillQ = false; Move->bSkillE = false; Move->bSkillF = false; Move->bSkillAlt = false;
		Move->bFire = !bDead;
		Move->FireYawDeg = Sw;
		Move->FirePitchDeg = 5.f * FMath::Sin(Tm * 3.f);
		Move->bAimSteer = true;
		Move->AimWorldYawDeg = Sw;
		if (Move->AimSteerFullDeg <= 0.f) { Move->AimSteerFullDeg = 30.f; }
	}
}

void AXGearCCPawn::MultiFire_Implementation(FVector_NetQuantize Origin, FVector_NetQuantizeNormal Dir, uint8 Weapon)
{
	if (GetNetMode() == NM_Client && IsLocallyControlled()) { return; }   // 自分の弾は手元で先に出してある（TickNet）
	if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld())) { CV->AddShot(this, Origin, Dir, Weapon); }
}

void AXGearCCPawn::ClientHit_Implementation(AXGearCCPawn* Target, float Damage, bool bKill)
{
	++SrvHits;
	++HitSeq;
	if (GetWorld()) { LastHitTarget = Target; LastHitPosT = GetWorld()->GetTimeSeconds(); }   // 🔴 音の空間（手元に居る相手だけ）
	if (bKill) { ++KillSeq; }
	XGearCCFeel::Confirm(this, Target, Damage, bKill);   // P1 VFX 手触り: 重い一撃の止まりと揺れ・合図のフレームの記録（見えだけ）
	HitPopT = 0.f;
	HitFlashT = 0.25f;
	HitNum = (HitNumT > 0.f) ? HitNum + Damage : Damage;   // 続けて当てている間は足していく
	if (IsLocallyControlled() && IsPlayerControlled()) { XGearCCFeel::Mark(TEXT("hit"), TEXT("num")); }   // C-360: 数字を出したコマ（印・音・機体の光と同じ呼び出し）
	HitLastDmg = Damage;
	{ const int32 Nm = XGearCCFeel::NumMode(GetWorld()); HitNumLife = (Nm == 1) ? 0.50f : (Nm == 2) ? 0.15f : 1.2f; }   // P1 VFX: 数字の長さ（docs/78 §5z-9 ②）
	HitNumT = HitNumLife;
	if (bKill) { KillFlashT = 2.5f; }
}

void AXGearCCPawn::ClientFoeHP_Implementation(AXGearCCPawn* Target, int32 HPq)
{
	// 🔴 RI1 段 3: 詰めた値 = 下 15 ビット HP・16〜29 シールド・30「割れた」（口の 8 が切 = 上は 0 = 前と同じ値）
	if (!Target) { return; }
	const int32 Hq = HPq & 0x7FFF, Shq = (HPq >> 16) & 0x3FFF;
	const bool bBrk = (HPq & (1 << 30)) != 0;
	HitSeen.Add(Target, FVector2f(2.f, float(Hq)));
	const FVector2f* Prev = HitSeenSh.Find(Target);
	const float PrevBrk = Prev ? Prev->Y : -1000.f;
	const float Rt = GetWorld() ? float(GetWorld()->GetRealTimeSeconds()) : 0.f;
	const bool bNewBrk = bBrk && Rt - PrevBrk > 1.f;   // 同じ割れの 2 つ目の包みは数えない
	if (Shq > 0 || bBrk || Prev) { HitSeenSh.Add(Target, FVector2f(float(Shq), bNewBrk ? Rt : PrevBrk)); }
	if (bNewBrk)
	{
		++ShieldBrokeFoeSeq; ShieldBrokeFoe = Target;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SH] 手元（%s の機体へ届いた包み）: %s のシールドを割った（届いた HP %d）"), *NameTag, *Target->NameTag, Hq);
	}   // 当てた敵の棒を 2 秒出す（値 = 当てたときに届いた HP）
}

void AXGearCCPawn::NetAutoFollow()
{
	// リグの LoopFollow（規則の側）と同じ追い方を、盤面の表（UXGearCCBoard = クライアントにも在る）で
	UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	const int32 AL = XGearCCSimStat::NetAutoLoop();
	if (!B || AL <= 0 || B->Loops.Num() == 0) { SetDrive(0.f, 0.f, true); return; }
	const FXGearCCRoute& L = B->Loops[(AL - 1) % B->Loops.Num()];
	const int32 N = L.Pts.Num();
	if (N < 2) { SetDrive(0.f, 0.f, true); return; }
	const FVector2D Pos = MapXY();
	if (AutoSeg < 0 || AutoSeg >= N)
	{
		float Best = 1e12f;
		for (int32 i = 0; i < N; ++i) { const float D = FVector2D::DistSquared(Pos, L.Pts[i]); if (D < Best) { Best = D; AutoSeg = i; } }
	}
	for (int32 Guard = 0; Guard < N; ++Guard)
	{
		const FVector2D A = L.Pts[AutoSeg], Bp = L.Pts[(AutoSeg + 1) % N];
		const FVector2D AB = Bp - A;
		if (AB.SizeSquared() < 0.01f) { AutoSeg = (AutoSeg + 1) % N; continue; }
		if (FVector2D::DotProduct(Pos - A, AB) / AB.SizeSquared() < 1.f) { break; }
		AutoSeg = (AutoSeg + 1) % N;
	}
	const FVector2D A = L.Pts[AutoSeg], Bp = L.Pts[(AutoSeg + 1) % N];
	const FVector2D AB = Bp - A;
	const float T = FMath::Clamp(FVector2D::DotProduct(Pos - A, AB) / FMath::Max(AB.SizeSquared(), 1e-4f), 0.f, 1.f);
	FVector2D Cur = A + AB * T;
	float Left = 6.f;
	int32 S = AutoSeg;
	for (int32 Guard = 0; Left > 0.f && Guard < N; ++Guard)
	{
		const FVector2D E = L.Pts[(S + 1) % N];
		const float D = FVector2D::Distance(Cur, E);
		if (D >= Left) { Cur += (E - Cur).GetSafeNormal() * Left; Left = 0.f; }
		else { Left -= D; Cur = E; S = (S + 1) % N; }
	}
	const FVector2D To = Cur - Pos;
	const float Want = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
	const float Err = FRotator::NormalizeAxis(Want - MapYawDeg());
	const float Steer = FMath::Clamp(-Err / RigSteerDeg, -1.f, 1.f);
	const float Thr = FMath::Clamp(1.f - FMath::Abs(Err) / RigSlowDeg, RigMinThrottle, 1.f);
	SetDrive(Thr, Steer, false, FMath::Abs(Err) < 6.f && Thr > 0.95f);
}

// 🔴 tune9 段 2（docs/78 §5z-36 の 3 (a)）: 置く姿の船体の箱が静的な壁（床・天井でない面・機体と技の壁を除く）に入っている量（cm）= 「壁に潜って見える」を直に測る。
//    bFix = 入った分だけ外へ戻す。OutPen = 戻す前の最大の入り / OutAfter = 戻した後にもう一度測った最大の入り（戻さない時 = OutPen）
static void CCProxyWallPen(UWorld* W, const UBoxComponent* Hb, const AActor* Self, FVector& Pos, const FQuat& Rot, bool bFix, float& OutPen, float& OutAfter, int32& OutMov)
{
	OutPen = 0.f; OutAfter = 0.f; OutMov = 0;   // 🔴 監査 s2b: OutMov = 可動橋で除いた入り（1 cm 超・戻す前）の数 = 除いた証人
	if (!W || !Hb) { return; }
	const FCollisionShape Sh = FCollisionShape::MakeBox(Hb->GetScaledBoxExtent());
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCProxyPen), false, Self);
	FCollisionObjectQueryParams Obj; Obj.AddObjectTypesToQuery(ECC_WorldStatic); Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
	const ECollisionChannel Ch = Hb->GetCollisionObjectType();
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		TArray<FOverlapResult> Ov;
		W->OverlapMultiByObjectType(Ov, Pos, Rot, Obj, Sh, Q);
		FVector Sum = FVector::ZeroVector, SumNeg = FVector::ZeroVector;   // 🔴 監査 s2 L5: 成分ごとの最大（同じ向きの面の重なりで 2 倍に押さない）
		float MaxD = 0.f;
		for (const FOverlapResult& O : Ov)
		{
			UPrimitiveComponent* C = O.GetComponent();
			if (!C || C->GetCollisionResponseToChannel(Ch) != ECR_Block) { continue; }
			const AActor* A = O.GetActor();
			if (A && (A->IsA(AXGearCCPawn::StaticClass()) || A->ActorHasTag(TEXT("CCWall")))) { continue; }   // 機体・技の壁（動く当たり）は数えない
			if (A) { bool bMov = false; for (const FName& Tg : A->Tags) { const FString Ts = Tg.ToString(); if (Ts.StartsWith(TEXT("CCK_CLS_BR_")) || Ts.StartsWith(TEXT("CCK_MOVE_"))) { bMov = true; break; } } if (bMov) { if (Pass == 0) { FMTDResult Mm; if (C->ComputePenetration(Mm, Sh, Pos, Rot) && FMath::Abs(float(Mm.Direction.Z)) <= 0.5f && Mm.Distance * float(FVector2D(Mm.Direction.X, Mm.Direction.Y).Size()) > 1.f) { ++OutMov; } } continue; } }   // 🔴 監査 s2 L5: 可動橋（葉・閂・筒）= 姿は 100 ms 前・橋は今の角 = 数えない（🔴 監査 s2b: 除いた入りは数える = 証人）
			FMTDResult M;
			if (!C->ComputePenetration(M, Sh, Pos, Rot)) { continue; }
			if (FMath::Abs(float(M.Direction.Z)) > 0.5f) { continue; }   // 床・天井に近い面 = 数えない
			const FVector Hz(M.Direction.X, M.Direction.Y, 0.f);
			const float D = M.Distance * float(Hz.Size());
			if (D <= 1.f) { continue; }
			MaxD = FMath::Max(MaxD, D);
			const FVector Pd = Hz.GetSafeNormal() * D;
			Sum.X = FMath::Max(Sum.X, Pd.X); Sum.Y = FMath::Max(Sum.Y, Pd.Y); SumNeg.X = FMath::Min(SumNeg.X, Pd.X); SumNeg.Y = FMath::Min(SumNeg.Y, Pd.Y);
		}
		if (Pass == 0) { OutPen = MaxD; } else { OutAfter = MaxD; }
		if (Pass == 0 && (!bFix || MaxD <= 0.f)) { OutAfter = MaxD; break; }
		if (Pass == 0) { Pos += Sum + SumNeg; }
	}
}

void AXGearCCPawn::TickNet(float Dt)
{
	if (!Move) { return; }
	using EM = UXGearCCMovement::ECCNetMode;
	const ENetMode NM = GetNetMode();
	EM Want = EM::Local;
	if (NM == NM_Client)
	{
		Want = EM::ClientProxy;
		if (IsLocallyControlled())
		{
			if (!bNetReady)
			{
				if (!bViewReady)
				{
					for (TActorIterator<AXGearCCBoardView> It(GetWorld()); It; ++It) { if (It->bSelfInit) { bViewReady = true; } }
				}
				// 🔴 tune2（docs/78 §5z-19）: 予測を始めるのは、手元のフレームが落ち着いてから（入った直後の長いフレームの間に入力を作り始めない）
				const AXGearCCGameState* GSg = AXGearCCGameState::Get(GetWorld());
				const bool bNetGate0 = bViewReady && ConfigSerial > 0 && bNetStateSeen && GSg && GSg->MoveKind != 255;   // 🔴 tune9 段 1（監査 e-1）: 走行の型が届いてから（途中参加もこの門）
				if (bViewReady && ConfigSerial > 0 && bNetStateSeen && !bNetGate0) { T9KindWaitS += Dt; if (T9KindWaitS >= 5.f && !bT9KindWarned) { bT9KindWarned = true; UE_LOG(LogTemp, Error, TEXT("[CC-NET] 🔴 走行の型が届かない（5 秒・GameState %s・型 %d）= 自機の予測を始めない"), GSg ? TEXT("在る") : TEXT("無い"), GSg ? int32(GSg->MoveKind) : -1); } }   // 🔴 監査 s1 L8
				if (bNetGate0) { NetWarmWaitS += Dt; NetWarmFrames = (Dt <= 0.05f) ? NetWarmFrames + 1 : 0; }
				const int32 WarmNeed = XGearCCCfg::NetWarmFrames();
				if (bNetGate0 && (WarmNeed <= 0 || NetWarmFrames >= WarmNeed || NetWarmWaitS >= 5.f))
				{
					UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 自機の予測の前の待ち（xgear.CCNetWarmFrames %d）: 待った %.2f 秒・続けて短かったフレーム %d%s"), WarmNeed, NetWarmWaitS, NetWarmFrames, (WarmNeed > 0 && NetWarmFrames < WarmNeed) ? TEXT(" 🔴 上限の 5 秒で始めた") : TEXT(""));
					// 🔴 当たり（盤面の見えの最初の適用）と箱（ロール）が決まってから予測を始める。始まりの姿 = サーバーの姿
					bNetReady = true;
					SeenPlaceSerial = NetState.Serial;
					Move->ResetNet();
					Move->SnapToNet(NetState);
					XGearCCSnapAimOnPlace(this, TEXT("予測を始めた（最初の姿）"));   // 🔴 RI1 段 2（74a）: 待ちの間の置き直しはここで吸われる
					UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 自機の予測を始める %s ｜ 順の証人: 盤面の見え 済み・設定の版 %d・最初の姿 済み・走行の型 %d ｜ 位置 (%.1f, %.1f, %.1f) cm・役割 %s"),
					       *GetName(), int32(ConfigSerial), int32(GSg->MoveKind), NetState.Pos.X, NetState.Pos.Y, NetState.Pos.Z, Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name);
				}
			}
			if (bNetReady) { Want = EM::ClientOwn; }
		}
	}
	else if (NM != NM_Standalone)
	{
		const APlayerController* PC = Cast<APlayerController>(GetController());
		if (PC && !PC->IsLocalController()) { Want = EM::ServerRemote; }
	}
	if (Move->NetMode != Want)
	{
		if (Want == EM::ServerRemote) { Move->ResetNet(); }
		Move->NetMode = Want;
		Move->RdmReset();   // 🔴 RI1 段 4（設計の監査 F-3）: 役が替わった = 長押しの数を消す
	}
	if (Want == EM::ServerRemote) { Move->bNetWaitAllow = XGearCCCfg::NetWaitAllow(); Move->bNetFirstHold = XGearCCCfg::NetFirstHold(); }   // p250c: 口は設定の表・運動は欄だけ読む
	NetAge += Dt;
	// ---- サーバー: 姿を書く（複製は 30 /s）----
	if (NM != NM_Client && NM != NM_Standalone)
	{
		NetState.Seq = (Want == EM::ServerRemote) ? Move->AckSeq : 0;
		NetState.Rep = uint8(FMath::Min(Move->RepSince, 255));
		NetState.Pos = Hull->GetComponentLocation();
		NetState.Yaw = float(Hull->GetComponentRotation().Yaw);
		NetState.Vel = Move->Velocity;
		NetState.YawRate = Move->YawRateDeg;
		NetState.EnvMps = Move->EnvMps;
		NetState.BoostMeter = Move->BoostMeter;
		NetState.BoostIdleT = Move->BoostIdleT;
		NetState.FallVz = Move->FallVzPublic();
		NetState.DropT = Move->DropT;
		NetState.Flags = (Move->bBoosting ? 1 : 0) | (Move->bBoostLock ? 2 : 0) | (Move->bDropping ? 4 : 0) | (Move->bFallSupported ? 8 : 0) | (Move->bFallTipping ? 16 : 0) | (Move->bWedgeSlide ? 32 : 0) | (Move->bFrozen ? 64 : 0) | (Move->bStun ? 128 : 0);
		NetState.Flags2 = (Move->bNoBoost ? 1 : 0) | (Move->bFlying ? 2 : 0) | (Move->bAutoLand ? 4 : 0) | (Move->bFlyDesc ? 8 : 0) | (Move->bSilence ? 16 : 0) | (Move->bProtoPrevLock ? 32 : 0);   // 🔴 tune9 段 1: 32 = 型 1 の前の刻みの Shift（持ち主だけ）
		NetState.ExtVX = Move->ExtVX; NetState.ExtVY = Move->ExtVY; NetState.ExtT = Move->ExtT; NetState.ExtT0 = Move->ExtT0;
		NetState.DashT = Move->DashT; NetState.DashCdT = Move->DashCdT; NetState.DashDirX = Move->DashDirX; NetState.DashDirY = Move->DashDirY;
		NetState.FlyBaseZ = Move->FlyBaseZCm; NetState.FlyEN = Move->FlyEN; NetState.FlyGraceT = Move->FlyGraceT; NetState.LandX = Move->LandXCm; NetState.LandY = Move->LandYCm; NetState.FlyAutoT = Move->FlyAutoT;
		NetState.SpeedPct = uint8(FMath::Clamp(FMath::RoundToInt(Move->SpeedK * 100.f), 0, 255));
		NetState.Serial = Move->PlaceSerial;
		NetState.ClkStep = Move->ClkStep;   // 🔴 監査 β §5t 破-1: この番号を踏んだ刻みの時計
		NetState.OwnStopClk = Move->OwnStopClk; NetState.OwnStopT0 = Move->OwnStopT0;   // 🔴 監査 β §5t 破-A
		NetState.PanT = Move->PanT; NetState.PanCdT = (Move->PanCdT > 0.5f) ? FMath::CeilToFloat(Move->PanCdT * 4.f) / 4.f : Move->PanCdT;   /* 監査 4 軽い 6: 0.25 秒刻み（照合の線 0.3 秒・残り 0.5 秒からはそのまま）*/ NetState.PanOwnT = Move->PanOwnT;   // 🔴 docs/78 §5z-17: 加速パネル（持ち主だけ）
		NetState.StakeSlowClk = Move->StakeSlowClk; NetState.StakeSlowPct = uint8(FMath::Clamp(Move->StakeSlowPct, 0, 255));   // 🔴 RI1 段 2: 杭の減速の残り（運動の状態・持ち主だけ）
		NetState.PanV = Move->bPanVOn ? uint8(FMath::Clamp(Move->PanStock, 0, 3) | (Move->bPrevPanV ? 4 : 0)) : uint8(0);   // 🔴 RI1 段 5b A-1: 品の加速パネルの先読み（持ち主だけ・切 = 0）
		NetState.PBounceN = uint8(FMath::Clamp(Move->ProtoBounceN, 0, 255)); NetState.PReturnN = uint8(FMath::Clamp(Move->ProtoReturnN, 0, 255));   // 🔴 tune9 段 1（N-4）: 型 1 の窓（刻みの数・持ち主だけ）
		// 配る形へ写す: 全員 = 姿と見えの旗だけ / 持ち主だけ = 番号と照合の欄。🔴 1/30 秒ごと（エンジンの上限に任せると乱数が足されて 20〜24 /s になった = 監査 D-1）
		NetPoseWait += Dt;
		if (NetPoseWait >= 1.f / 30.f - 1e-4f)
		{
		NetPoseWait = FMath::Min(NetPoseWait - 1.f / 30.f, 1.f / 30.f);
		NetPose.Pos = NetState.Pos; NetPose.Yaw = NetState.Yaw; NetPose.Vel = NetState.Vel; NetPose.Flags = NetState.Flags & (1 | 4); NetPose.Serial = NetState.Serial;
		NetOwn.Seq = NetState.Seq; NetOwn.Rep = NetState.Rep; NetOwn.YawRate = NetState.YawRate; NetOwn.EnvMps = NetState.EnvMps;
		NetOwn.BoostMeter = NetState.BoostMeter; NetOwn.BoostIdleT = NetState.BoostIdleT; NetOwn.FallVz = NetState.FallVz; NetOwn.DropT = NetState.DropT;
		NetOwn.Flags = NetState.Flags;
		NetOwn.Flags2 = NetState.Flags2;
		NetOwn.SpeedPct = NetState.SpeedPct;
		NetOwn.FlyBaseZ = NetState.FlyBaseZ; NetOwn.FlyEN = NetState.FlyEN; NetOwn.FlyGraceT = NetState.FlyGraceT; NetOwn.LandX = NetState.LandX; NetOwn.LandY = NetState.LandY; NetOwn.FlyAutoT = NetState.FlyAutoT;
		NetOwn.ExtVX = NetState.ExtVX; NetOwn.ExtVY = NetState.ExtVY; NetOwn.ExtT = NetState.ExtT; NetOwn.ExtT0 = NetState.ExtT0;
		NetOwn.DashT = NetState.DashT; NetOwn.DashCdT = NetState.DashCdT; NetOwn.DashDirX = NetState.DashDirX; NetOwn.DashDirY = NetState.DashDirY;
		NetOwn.ClkStep = NetState.ClkStep;
		NetOwn.OwnStopClk = NetState.OwnStopClk; NetOwn.OwnStopT0 = NetState.OwnStopT0;
		NetOwn.PanT = NetState.PanT; NetOwn.PanCdT = NetState.PanCdT; NetOwn.PanOwnT = NetState.PanOwnT;
		NetOwn.PBounceN = NetState.PBounceN; NetOwn.PReturnN = NetState.PReturnN;   // 🔴 tune9 段 1
		NetOwn.StakeSlowClk = NetState.StakeSlowClk; NetOwn.StakeSlowPct = NetState.StakeSlowPct;   // 🔴 RI1 段 2
		NetOwn.PanV = NetState.PanV;   // 🔴 RI1 段 5b A-1
		}
	}
	// ---- クライアントの他機（と、予測を始める前の自機）: 届いた姿を 100 ms 遅らせて置く ----
	if (Want == EM::ClientProxy && Snaps.Num() > 0)
	{
		const double Tr = FPlatformTime::Seconds() - 0.1;
		FVector P = Snaps[0].Pos, V = Snaps[0].Vel;
		float Y = Snaps[0].Yaw;
		const FCCSnap& Last = Snaps.Last();
		if (Tr >= Last.RecvT)
		{
			const float Ex = float(FMath::Min(Tr - Last.RecvT, 0.25));   // 届かない間は 0.25 秒だけ速度で先へ
			P = Last.Pos + Last.Vel * Ex; Y = Last.Yaw; V = Last.Vel;
		}
		else
		{
			for (int32 i = Snaps.Num() - 2; i >= 0; --i)
			{
				if (Snaps[i].RecvT <= Tr)
				{
					const FCCSnap& A = Snaps[i];
					const FCCSnap& B = Snaps[i + 1];
					const float K = float((Tr - A.RecvT) / FMath::Max(B.RecvT - A.RecvT, 1e-4));
					P = FMath::Lerp(A.Pos, B.Pos, K);
					Y = A.Yaw + FMath::FindDeltaAngleDegrees(A.Yaw, B.Yaw) * K;
					V = FMath::Lerp(A.Vel, B.Vel, K);
					break;
				}
			}
		}
		float PenCm = 0.f, PenAfterCm = 0.f; int32 PenMovN = 0;   // 🔴 tune9 段 2（docs/78 §5z-36 の 3 (a)）: 壁に入った量（戻す前 / 戻した後）
		if (GXGearCCProxyDepen != 0 || GXGearCCProxyLog != 0) { CCProxyWallPen(GetWorld(), Hull, this, P, FRotator(0.f, Y, 0.f).Quaternion(), GXGearCCProxyDepen != 0, PenCm, PenAfterCm, PenMovN); }
		Hull->SetWorldLocationAndRotation(P, FRotator(0.f, Y, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
		Move->Velocity = V;
		if (GXGearCCProxyLog != 0)   // 🔴 tune9 段 1（診断だけ）: 他機の見えの測り = 置いた位置（盤面の m）と試合の時刻
		{
			const AXGearCCGameState* GSp = AXGearCCGameState::Get(GetWorld());
			UE_LOG(LogTemp, Warning, TEXT("[CC-PROXY] gt=%.3f %s x=%.3f y=%.3f ex=%.3f up=%d pen=%.3f fix=%.3f mov=%d"), GSp ? GSp->Elapsed() : 0.f, *NameTag, float(P.X) / 100.f, float(-P.Y) / 100.f, float(FMath::Max(0.0, Tr - Last.RecvT)), (NetState.Flags & 1) != 0 ? 1 : 0, PenCm / 100.f, PenAfterCm / 100.f, PenMovN);
		}
	}
	// ---- クライアントの自機: 入力を送る（60 包み /s = 新しい分 + 前の 2 つ）----
	if (Want == EM::ClientOwn)
	{
		SendWait += Dt;
		if (Move->Outbox.Num() >= 2 || (Move->Outbox.Num() >= 1 && SendWait >= 1.f / 60.f))
		{
			TArray<FXGearCCNetInput> Pack = SentTail;
			for (const UXGearCCMovement::FCCInput& In : Move->Outbox) { Pack.Add(CCToNet(In)); }
			const int32 NewFrom = Pack.Num() - Move->Outbox.Num();   // ここから後ろが新しい分
			if (Pack.Num() > 16) { Pack.RemoveAt(0, Pack.Num() - 16); }
			NetInputsSent += Move->Outbox.Num();
			FXGearCCNetInputPack Wire;
			Wire.Ins = Pack;
			bool bDropPk = false;
#if !UE_BUILD_SHIPPING
			if (GXGearCCNetDropAt > 0 && Move->bScript) { const int64 DropRel = Move->SimSteps - Move->ScriptStep0; bDropPk = DropRel >= GXGearCCNetDropAt && DropRel < int64(GXGearCCNetDropAt) + GXGearCCNetDropLen; }   // 🔴 監査 s2b Lb1 の測り
			if (!bDropPk && !GXGearCCRdmRigDrop.IsEmpty())   // 🔴 RI1 段 4 のリグ: 試合の時計の窓で送らない
			{
				const AXGearCCGameState* GsD = AXGearCCGameState::Get(GetWorld());
				TArray<FString> Pd; GXGearCCRdmRigDrop.ParseIntoArray(Pd, TEXT("/"));
				for (const FString& Pt : Pd) { TArray<FString> Fd; Pt.ParseIntoArray(Fd, TEXT(":")); if (GsD && Fd.Num() >= 2) { const float Td = GsD->Elapsed(), Td0 = FCString::Atof(*Fd[0]); if (Td >= Td0 && Td < Td0 + FCString::Atof(*Fd[1])) { bDropPk = true; } } }
			}
			if (bDropPk) { ++GXGearCCNetDropN; UE_LOG(LogTemp, Warning, TEXT("[CC-NET-DROP] 包みを送らない（台本の刻み %lld・この包みの新しい入力 %d・累計 %d 包み）"), Move->SimSteps - Move->ScriptStep0, Move->Outbox.Num(), GXGearCCNetDropN); }
#endif
			if (!bDropPk) { ServerMove(Wire); ++NetPackets; }
			SentTail.Reset();
			// 🔴 次の包みに重ねるのは「この包みの新しい分の全部」（最大 6）= この包みが欠けても次の包みで全部届く
			for (int32 i = FMath::Max(FMath::Max(0, NewFrom), Pack.Num() - 6); i < Pack.Num(); ++i) { SentTail.Add(Pack[i]); }
			Move->Outbox.Reset();
			SendWait = 0.f;
		}
		{
			const float VisK = (VisOffset.SizeSquared() > 900.f || FMath::Abs(VisYawOff) > 3.f) ? 6.f : 10.f;   // 🔴 段 4: 大きい段差（サーバーが決めた切り替え）は少しゆっくり寄せる
			VisOffset = FMath::VInterpTo(VisOffset, FVector::ZeroVector, Dt, VisK);   // 0.1 秒で寄せる
			VisYawOff = FMath::FInterpTo(VisYawOff, 0.f, Dt, VisK);
		}
		// 🔴 段 3: 自分の見せ弾は手元で先に出す（サーバーと同じ間隔の式。当たりとダメージはサーバーが決める）
		{
			const FWeapon& Wp = XGearCCCfg::WeaponOf(RoleIdx, XGearCCCfg::TuneOf(GetWorld()));   // 🔴 docs/78 §5z-15: サーバーと同じ行（撃つ間隔）
			if (bDead || Move->bFrozen || MaxHP <= 0.f) { LocalFireCredit = 0.f; }
			else
			{
				const bool bMirNoFire = (RoleIdx == 4) && (XGearCCCfg::TuneOf(GetWorld()) & 16) != 0 && (AltBits & 1) != 0 && NetSkill.AltOn == 0;   /* 🔴 docs/78 §5z-15: 奥の手の間（透明・右クリックは効いていない）= 手元でも撃たない（サーバーと同じ） */ const bool bCanFire = Move->bFire && !Move->bStun && !InOwnBaseZone() && !bMirNoFire;   // サーバーの規則と同じ確かめ・同じ数え方（余りを持ち越す）
				// 🔴 RI1 段 2（§14.2・§14.14 問い 3 ④）: オーバードライブ = 間隔 ÷ 1.5・過熱は撃たない。時刻はサーバーが自機の入力を使う時刻（Now + 先行分）で比べる（先読みはしない）
				const AXGearCCGameState* GsOd = ((RoleIdx == 0) && (XGearCCCfg::RiOf(GetWorld()) & 1) != 0) ? AXGearCCGameState::Get(GetWorld()) : nullptr;
				const float TnOd = GsOd ? GsOd->Now() + NetLeadSec() : 0.f;
				const bool bHeatOd = GsOd && TnOd >= NetSkill.OdUntil && TnOd < NetSkill.HeatUntil;
				const float IvOd = (GsOd && TnOd < NetSkill.OdUntil) ? Wp.Interval / Ri::OdFireK : Wp.Interval;
				const bool bCanFireOd = bCanFire && !bHeatOd;
				LocalFireCredit = bCanFireOd ? (LocalFireCredit + Dt) : FMath::Min(LocalFireCredit + Dt, IvOd);
				for (int32 Guard = 0; bCanFireOd && LocalFireCredit >= IvOd && Guard < 4; ++Guard)
				{
					LocalFireCredit -= IvOd;
					const FVector D = FRotator(Move->FirePitchDeg, Move->FireYawDeg, 0.f).Vector();
					if (!MuzzleBlocked(MuzzleWorld(D))) { if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld())) { CV->AddShot(this, MuzzleWorld(D), D, RoleIdx); XGearCCTestRi::NoteOwnShot(this); } }   // 🔴 RI1 段 2: 数えるだけ（xgear.CCRiCliLog 1 の間・製品の版では空）
				}
			}
		}
		// 台本（xgear.CCScript 1）= 刻みの番号で決まる入力を、予測の道（番号つき・送る）に載せる
		if (!bNetScriptOn && XGearCCSimStat::NetAutoLoop() > 0 && Move->NetOwnSteps >= 600)
		{
			bNetScriptOn = true;   // 自動操縦は始めから効いている。T2 の窓の始まりの印だけ出す（出だしの 5 秒は数えない）
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 自機の台本を始める %s ｜ 予測の刻み %lld から（自動操縦 = 周回の道 %d 本目）"), *GetName(), Move->NetOwnSteps, XGearCCSimStat::NetAutoLoop());
		}
		if (!bNetScriptOn && XGearCCSimStat::ScriptMode() != 0 && Move->NetOwnSteps >= 600)
		{
			bNetScriptOn = true;
#if !UE_BUILD_SHIPPING
			{
				// 🔴 tune8 3 回目の証人のリグ: 台本を決めた点から始める（xgear.CCScriptAt "x:y:向き"・空 = 前のまま）
				static const auto* CvAt = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCScriptAt"));
				const FString At = CvAt ? CvAt->GetString() : FString();
				TArray<FString> Fa; At.ParseIntoArray(Fa, TEXT(":"), true);
				if (Fa.Num() >= 3)
				{
					PlaceAt(FVector2D(FCString::Atof(*Fa[0]), FCString::Atof(*Fa[1])), FCString::Atof(*Fa[2]));
					UE_LOG(LogTemp, Warning, TEXT("[CC-SCRIPT-AT] %s を台本の始めに (%s, %s) 向き %s° へ置いた"), *GetName(), *Fa[0], *Fa[1], *Fa[2]);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SCRIPT-AT] 🔴 クライアントの側の置き直し = 手元の予測の機体だけ（サーバーは同じ機体を置き直すとは限らない = 照合で戻る）= 形 A の置き場の証人には使わない（監査 r3 軽い 5・r4 軽い 6）"));
				}
			}
#endif
			Move->bScript = true;
			Move->ScriptStep0 = Move->SimSteps;
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 自機の台本を始める %s ｜ 予測の刻み %lld から・入力の番号 %u（台本の刻み 0 = 次の番号）"), *GetName(), Move->NetOwnSteps, Move->InSeq);   // 🔴 tune9 段 1: 置き直しの番号の表と並べる
		}
	}
	// ---- 食い違いの証人（1 回）----
	if (!bParityDone && NetAge >= 4.f)
	{
		if (Want == EM::ClientOwn && Move->NetOwnSteps >= 240) { bParityDone = true; LogParity(TEXT("クライアント")); }
		else if (Want == EM::ServerRemote && Move->NetUsed >= 240) { bParityDone = true; LogParity(TEXT("サーバー")); }
	}
	// ---- 計器（5 秒ごと・累計）----
	NetLogT += Dt;
	Move->bTestNoSkillCmp = XGearCCSimStat::NoSkillCmp();
	// 🔴 段 4（docs/78 §5i-3）: HP の届き方の計器（xgear.CCSkillProbe 1・2 Hz）。敵の機体の欄の HP（届かない = 0）・敵の器から読める HP（届かない = 0）・当てた記録・印・味方の器
	if (Want == EM::ClientOwn && XGearCCSimStat::SkillProbe())
	{
		HpProbeT += Dt;
		if (HpProbeT >= 0.5f)
		{
			HpProbeT = 0.f;
			const AXGearCCGameState* GSh = AXGearCCGameState::Get(GetWorld());
			const float NowH = GSh ? GSh->Now() : 0.f;
			const AXGearCCTeamState* MineTs = AXGearCCTeamState::Get(GetWorld(), Team);
			int32 NFoe = 0, NFoeRaw = 0, NFoeCont = 0, NAlly = 0, NAllyCont = 0;
			FString HitS, MarkS, AllyS;
			for (TActorIterator<AXGearCCPawn> Pi(GetWorld()); Pi; ++Pi)
			{
				const AXGearCCPawn* O = *Pi;
				if (O == this || O->bDead || O->MaxHP <= 0.f) { continue; }
				const FString Tg = FString::Printf(TEXT("T%dR%d"), O->Team, O->RoleIdx);
				if (O->Team != Team)
				{
					++NFoe;
					if (O->HP != 0.f) { ++NFoeRaw; }
					for (TActorIterator<AXGearCCTeamState> Ti(GetWorld()); Ti; ++Ti) { if (int32(Ti->Team) != Team && Ti->FindHP(O) >= 0) { ++NFoeCont; break; } }
					if (const FVector2f* Hs = HitSeen.Find(const_cast<AXGearCCPawn*>(O))) { HitS += FString::Printf(TEXT(" %s:%.0f"), *Tg, Hs->Y); }
					if (MineTs) { const int32 Mh = MineTs->MarkHP(O, NowH); if (Mh >= 0) { MarkS += FString::Printf(TEXT(" %s:%d"), *Tg, Mh); } }
				}
				else
				{
					++NAlly;
					const int32 Ah = MineTs ? MineTs->FindHP(O) : -1;
					if (Ah >= 0) { ++NAllyCont; AllyS += FString::Printf(TEXT(" %s:%d"), *Tg, Ah); }
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-HPV] t=%.2f 自機 HP %.0f / %.0f ｜ 敵 %d 機: 機体の欄の HP が 0 でない %d・敵の器から読めた %d ｜ 当てた記録 %d:%s ｜ 印の HP:%s ｜ 味方 %d 機: 器の HP %d:%s"),
			       GSh ? GSh->Elapsed() : 0.f, HP, MaxHP, NFoe, NFoeRaw, NFoeCont, HitSeen.Num(), *HitS, *MarkS, NAlly, NAllyCont, *AllyS);
			{
				// 🔴 RI1 段 3: エナジーシールドの届き方（敵の機体の欄・敵の器 = 届かない = 0 のはず / 当てた記録 = 当てた相手だけ / 味方 = 器）
				int32 NFoeSh = 0, NFoeShRaw = 0, NFoeShCont = 0, NAllySh = 0, NMarkSh = 0, NFoeMarkCont = 0;
				FString HitSh, AllySh, MarkSh;
				for (TActorIterator<AXGearCCPawn> Pi(GetWorld()); Pi; ++Pi)
				{
					const AXGearCCPawn* O = *Pi;
					if (O == this || O->MaxHP <= 0.f) { continue; }
					const FString Tg = FString::Printf(TEXT("T%dR%d"), O->Team, O->RoleIdx);
					if (O->Team != Team)
					{
						++NFoeSh;
						if (O->NetSkill.Shield != 0 || O->NetSkill.ShieldBreakSeq != 0) { ++NFoeShRaw; }
						for (TActorIterator<AXGearCCTeamState> Ti(GetWorld()); Ti; ++Ti) { if (int32(Ti->Team) != Team && Ti->FindSh(O) > 0) { ++NFoeShCont; break; } }
						if (const FVector2f* Hs = HitSeenSh.Find(const_cast<AXGearCCPawn*>(O))) { HitSh += FString::Printf(TEXT(" %s:%.0f"), *Tg, Hs->X); }
						if (MineTs) { const int32 Ms = MineTs->MarkSh(O, NowH); if (Ms >= 0) { ++NMarkSh; MarkSh += FString::Printf(TEXT(" %s:%d(HP %d)"), *Tg, Ms, MineTs->MarkHP(O, NowH)); } }   // 🔴 RI1 段 4 の頭: 印のシールド（スキャンの印の間だけ ≥ 0・その時は印の HP も ≥ 0 のはず）
					}
					else { const int32 As = MineTs ? MineTs->FindSh(O) : -1; if (As >= 0) { ++NAllySh; AllySh += FString::Printf(TEXT(" %s:%d"), *Tg, As); } }
				}
				for (TActorIterator<AXGearCCTeamState> Ti(GetWorld()); Ti; ++Ti) { if (int32(Ti->Team) != Team) { for (const FXGearCCMark& Mk : Ti->Marks) { if (Mk.TargetSh >= 0 || Mk.TargetHP >= 0) { ++NFoeMarkCont; } } } }   // 敵の器の印（届かない = 0 のはず）
				UE_LOG(LogTemp, Warning, TEXT("[CC-SHV] t=%.2f 自機 シールドの欄 %d・割れた回数 %d ｜ 敵 %d 機: 機体の欄のシールドが 0 でない %d・敵の器から読めた %d ｜ 当てた記録のシールド %d:%s ｜ 割った知らせ %d ｜ 味方 %d 機の器のシールド:%s ｜ 印のシールド %d:%s ｜ 敵の器の印から読めた %d"),
				       GSh ? GSh->Elapsed() : 0.f, int32(NetSkill.Shield), int32(NetSkill.ShieldBreakSeq), NFoeSh, NFoeShRaw, NFoeShCont, HitSeenSh.Num(), *HitSh, int32(ShieldBrokeFoeSeq), NAllySh, *AllySh, NMarkSh, *MarkSh, NFoeMarkCont);
			}
		}
	}
	if (Want == EM::ClientOwn && XGearCCSimStat::SkillProbe())
	{
		SkillProbeT += Dt;
		if (SkillProbeT >= 0.25f)
		{
			SkillProbeT = 0.f;
			const AXGearCCGameState* GSp = AXGearCCGameState::Get(GetWorld());
			const UNetDriver* ND = GetWorld()->GetNetDriver();
			int32 TsOwn = 0, TsFoe = 0, TsMarks = 0, NDrone = 0, NWall = 0;
			int32 TsLands = 0;
			for (TActorIterator<AXGearCCTeamState> Ti(GetWorld()); Ti; ++Ti) { if (int32(Ti->Team) == Team) { ++TsOwn; TsMarks += Ti->Marks.Num(); TsLands += Ti->Lands.Num(); } else { ++TsFoe; } }
			for (TActorIterator<AXGearCCDrone> Di(GetWorld()); Di; ++Di) { ++NDrone; }
			for (TActorIterator<AXGearCCWall> Wi(GetWorld()); Wi; ++Wi) { ++NWall; }
			// 🔴 段 4 波 4: 敵のジャマーに見える機体の数と、その欄の種類（HP の上限・HP・機体の鍵）。分身が出ている間は 3 機・欄は 1 種類 = 手元の欄からは見分けられない
			int32 NFoeJam = 0, NPawn = 0;
			TSet<FString> JamKinds;
			for (TActorIterator<AXGearCCPawn> Pi(GetWorld()); Pi; ++Pi)
			{
				++NPawn;
				if (Pi->Team != Team && Pi->RoleIdx == 4 && !Pi->bDead) { ++NFoeJam; JamKinds.Add(FString::Printf(TEXT("%.0f/%.0f/%s/%d"), Pi->HP, Pi->MaxHP, *Pi->GearKey, int32(Pi->StatusBits))); }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILLV] t=%.2f 速さ %.2f ヨー %.2f ｜ 状態 %d・倍率 %.2f・麻痺 %d ｜ EN %d・奥の手 %d・区画 %d ｜ 戻し %lld（切り替え %lld・最大 %.1f cm ｜ ほか 最大 %.1f cm）・跳んだ %lld ｜ 押し Q%d E%d F%d ｜ 上り %d B/s・下り %d B/s ｜ 他機に押された刻み %d ｜ 最後の戻し %.1f cm・控え %d ｜ 器: 自チーム %d（印 %d）・敵チーム %d ｜ ドローン %d・壁 %d ｜ 飛行 %d・高さ %.1f m・飛行の EN %.0f・猶予 %.1f・自動 %d・始めた %d・降りた %d・着地の予定 %d・探した %d ｜ 突進 %d・受けた押し %d ｜ 機体 %d・敵のジャマーに見える機体 %d（欄の種類 %d）"),
			       GSp ? GSp->Elapsed() : 0.f, Move->FwdSpeedMps, float(GetActorRotation().Yaw), int32(StatusBits), Move->SpeedK, Move->bStun ? 1 : 0, int32(NetSkill.EN), int32(NetSkill.Ult), GSp ? GSp->Fields.Num() : 0,
			       Move->NetCorr, Move->NetCorrSwitch, Move->NetCorrSwitchMaxCm, Move->NetCorrOtherMaxCm, int64(NetHardSnaps), Move->bSkillQ ? 1 : 0, Move->bSkillE ? 1 : 0, Move->bSkillF ? 1 : 0,
			       (ND && ND->ServerConnection) ? int32(ND->ServerConnection->OutBytesPerSecond) : -1, (ND && ND->ServerConnection) ? int32(ND->ServerConnection->InBytesPerSecond) : -1, Move->PushSteps, Move->NetCorrLastCm, Move->History.Num(), TsOwn, TsMarks, TsFoe, NDrone, NWall, Move->bFlying ? 1 : 0, (float(GetActorLocation().Z) - Move->FlyBaseZCm) / 100.f, Move->FlyEN, Move->FlyGraceT, Move->bAutoLand ? 1 : 0, Move->FlyStarts, Move->FlyLands, TsLands, Move->FlyAutoFinds, Move->DashStarts, Move->PushesIn, NPawn, NFoeJam, JamKinds.Num());
		}
	}
	if (NetLogT >= 5.f)
	{
		NetLogT = 0.f;
		if (Want == EM::ClientOwn)
		{
			int32 NProxy = 0;
			int64 ProxySteps = 0, ProxySnaps = 0;
			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
			{
				if (*It != this && It->Move) { ++NProxy; ProxySteps += It->Move->SimSteps; ProxySnaps += It->NetSnapsRecv; }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-CLK] 自機 %s ｜ 刻みの時計 %d ｜ 正解の時計を受け取ってずらした %d 回 ｜ 自分の壁の止めを予測 %d 回"), *GetName(), Move->ClkStep, Move->ClkAdopts, Move->OwnStopPreds);   // 🔴 監査 β §5t 2 巡目
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 自機 %s ｜ 予測の刻み %lld・送った包み %lld（入力 %lld）・届いた姿 %lld・照合 %lld（番号が控えに無い %lld）｜ 戻し %lld 回（平均 %.2f cm・最大 %.2f cm・30 cm 超 %lld）・踏み直した刻み %lld・跳んだ %lld ｜ 照合の差の最大 %.3f cm ｜ この窓: 戻しの最大 %.2f cm・照合の差の最大 %.3f cm・戻しの合計 %.2f cm ｜ 控え %d ｜ 他機 %d 機の刻み %lld（0 が条件）・届いた姿 %lld ｜ 動けない %d・区画で押し戻された刻み %d"),
			       *GetName(), Move->NetOwnSteps, NetPackets, NetInputsSent, NetSnapsRecv, Move->NetAcks, Move->NetAckMiss,
			       Move->NetCorr, Move->NetCorr > 0 ? Move->NetCorrSumCm / double(Move->NetCorr) : 0.0, Move->NetCorrMaxCm, Move->NetCorrBig, Move->NetReplayed, NetHardSnaps,
			       Move->NetErrMaxCm, Move->NetCorrWinMaxCm, Move->NetErrWinMaxCm, float(Move->NetCorrSumCm), Move->History.Num(), NProxy, ProxySteps, ProxySnaps, Move->bFrozen ? 1 : 0, Move->ZoneHits);
			{
				// 🔴 p229: 戻しの原因の札の集計（札の和 = 戻しの数・切り替えの札 = 前からの計器 NetCorrSwitch を、行の中と道具の両方で確かめる）
				const int64 CzSum = Move->NetCauseN[0] + Move->NetCauseN[1] + Move->NetCauseN[2] + Move->NetCauseN[3] + Move->NetCauseN[4];
				const AXGearCCGameState* GSc = AXGearCCGameState::Get(GetWorld());
				UE_LOG(LogTemp, Warning, TEXT("[CC-NETCAUSE] 集計 t=%.2f %s ｜ 戻し %lld 回 ｜ 切り替え %lld（%.1f cm）・入力の欠け %lld（%.1f cm）・接触 %lld（%.1f cm）・外力 %lld（%.1f cm）・その他 %lld（%.1f cm）｜ 札の和 %lld %s ｜ 切り替えの計器 %lld %s ｜ 行 %d / 上限 %d"),
				       GSc ? GSc->Elapsed() : 0.f, *GetName(), Move->NetCorr,
				       Move->NetCauseN[0], float(Move->NetCauseCm[0]), Move->NetCauseN[1], float(Move->NetCauseCm[1]), Move->NetCauseN[2], float(Move->NetCauseCm[2]),
				       Move->NetCauseN[3], float(Move->NetCauseCm[3]), Move->NetCauseN[4], float(Move->NetCauseCm[4]),
				       CzSum, (CzSum == Move->NetCorr) ? TEXT("✅") : TEXT("🔴"), Move->NetCorrSwitch, (Move->NetCauseN[0] == Move->NetCorrSwitch) ? TEXT("✅") : TEXT("🔴"),
				       Move->NetCauseLogged, GXGearCCNetCauseMax);
			}
			if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld()))
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SHOT] 自機 %s ｜ 見せ弾 %lld 発・手元で敵に当たって見えた %lld・サーバーから届いた当たり %lld ｜ HP %.0f / %.0f"), *GetName(), CV->LocalShots, CV->LocalHits, SrvHits, HP, MaxHP);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-NETV] 自機 %s ｜ 照合（Rep 0）%lld 回 ｜ 速さの差 m/s: 最大 %.4f（この窓 %.4f）・平均 %.4f・0.05 を越えた %lld ｜ 走行の型 %d"), *GetName(), Move->NetV0N, Move->NetV0Max, Move->NetV0WinMax,
			       Move->NetV0N > 0 ? Move->NetV0Sum / double(Move->NetV0N) : 0.0, Move->NetV0Over, int32(Move->MoveKind));   // 🔴 tune9 段 1 の道具 ④
			Move->NetV0WinMax = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-NETQ] 自機 %s ｜ この窓: いちばん長いフレーム %.1f ms・50 ms を越えたフレーム %d ｜ 累計: 1 フレームの上限（12 刻み）を越えて作らなかった入力 %lld・わざと止めた %d 回"),
			       *GetName(), Move->CliFrameMaxMs, Move->CliFrameOver50, Move->NetStepCapped, Move->CliHitchDone);
						UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] 自機 %s の加速パネル（累計・踏み直しの刻みも数える）: 踏んだ %d 回・加速していた刻み %lld・踏んだ瞬間に速さを上げた %d 回 ｜ 形 %d（1 = 踏んだ瞬間が最大）・長さ %.2f 秒 ｜ うち敵の物 %d 回（満へ戻った %d 回）・いま運動に入っている %d 枚（敵の物 %d）"),
						       *GetName(), Move->PanEnters, Move->PanSteps, Move->PanSnaps, Move->bPanShort ? 1 : 0, Move->PanSecIn, Move->PanFoeEnters, Move->PanFoeRefills, Move->NPan, Move->NPanFoe);
			Move->ResetNetQWindow();
			Move->NetCorrWinMaxCm = 0.f;
			Move->NetErrWinMaxCm = 0.f;
		}
		else if (Want == EM::ServerRemote)
		{
			// 🔴 p248（docs/59 C-352 の計器）: 入力の列の、この窓（5 秒）の数。貸しが上限に張り付いて列が空のまま = 当て推量 → 遅れて捨てる のくり返しを名指す
			UE_LOG(LogTemp, Warning, TEXT("[CC-NETQ] サーバー %s ｜ この窓: 列の深さ 平均 %.2f（最小 %d・最大 %d）・空だった割合 %.1f%%・当て推量 %lld 刻み（続けて最大 %d）・待った %lld 刻み・遅れて捨てた %lld 個（遅れ 平均 %.1f・最大 %d 刻み）｜ 累計: 当て推量の区間 %lld・貸し %d / 12・遅い時計の許し %d / 2・許しで待った %lld"),
			       *GetName(), Move->QwN > 0 ? double(Move->QwSum) / double(Move->QwN) : 0.0, Move->QwMin == 9999 ? 0 : Move->QwMin, Move->QwMax, Move->QwN > 0 ? 100.0 * double(Move->QwEmpty) / double(Move->QwN) : 0.0,
			       Move->QwGuess, Move->QwGuessRunMax, Move->QwSkip, Move->QwLate, Move->QwLate > 0 ? double(Move->QwLateSum) / double(Move->QwLate) : 0.0, Move->QwLateMax, Move->NetGuessRuns, Move->SkipDebt, Move->ClockAllow, Move->NetWaitAllow);
			Move->ResetNetQWindow();
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET] サーバー %s ｜ 届いた包み %lld・使った入力 %lld・くり返した刻み %lld・溜め直し %lld 回・溢れて捨てた %lld・重なり %lld ｜ 列 %d・最後に使った番号 %u ｜ 待った刻み %lld・追い付いた刻み %lld・遅れて届いて捨てた %lld・抜けを埋めた %lld"),
			       *GetName(), NetPacketsRecv, Move->NetUsed, Move->NetStarve, Move->NetRebuffers, Move->NetDropOver, Move->NetDup, Move->InQueue.Num(), Move->AckSeq, Move->NetSkip, Move->NetCatchUp, Move->NetLate, Move->NetGapFill);
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET-REJECT] サーバー %s ｜ 退けた物（累計）: ロールの依頼 %lld・16 を越えた包み %lld・重なり %lld・溢れて捨てた入力 %lld・遅れて届いて捨てた入力 %lld・飛ばした抜け %lld 回 ｜ 貸し %d / 12・遅い時計の許し %d / 2 ｜ 表の外の品の番号 %lld"),
			       *GetName(), NetRoleRej, NetOver16, Move->NetDup, Move->NetDropOver, Move->NetLate, Move->NetGapJump, Move->SkipDebt, Move->ClockAllow, NetRdmRej);
		}
	}
}

void AXGearCCPawn::Tick(float DeltaSeconds)
{
	XGearCCFrameRec::FScope RecSc(TEXT("pawn_tick"));   // LOAD1（計器 2・製品の版でも動く・計器が切 = 何もしない）
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Pawn_Tick);
	if (IsLocallyControlled() && IsPlayerControlled() && GetNetMode() != NM_DedicatedServer) { XGearCCJam::SetLocal((NetSkill.RdmFx & 4) != 0 && !bDead); }   // 🔴 RI1 段 5a: ノイズの中（持ち主だけの欄）= 手元の読み手が地図の敵の点と印を止める
	if (SnapAimProbeAt > 0.f && GetWorld()->GetTimeSeconds() >= SnapAimProbeAt)   // 🔴 C-441 の計器（持ち主のクライアントだけが立てる）
	{
		SnapAimProbeAt = -1.f;
		if (Hull)
		{
			const float Hy = Hull->GetComponentRotation().Yaw;
			UE_LOG(LogTemp, Warning, TEXT("[CC-NETSNAP] %s 復帰の 0.6 秒後: 船体が置き直しの向き（%.1f°）から曲がった %+.1f° ｜ 照準の世界の向き − 船首 %+.1f° ｜ xgear.CCSnapAim %d・倒れている %d"), *GetName(), SnapPlacedYaw, FRotator::NormalizeAxis(Hy - SnapPlacedYaw), FRotator::NormalizeAxis(AimWorldYaw - Hy), XGearCCSnapAimMode(), bDead ? 1 : 0);
		}
	}
	// 🔴 段 6 ② の台本（クライアント）: xgear.CCRoleReq <r> = 設定が届いた後の 8 秒に 1 回だけ頼む
	if (GXGearCCRoleReq >= 0 && !bRoleReqSent && GetNetMode() == NM_Client && IsLocallyControlled() && ConfigSerial > 0 && GetWorld()->GetTimeSeconds() >= GXGearCCRoleReqAt)
	{
		bRoleReqSent = true;
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 手元: ロールを頼んだ → %s（今 %s）｜ 手元の PlayerState の名前 = %s"), Roles[FMath::Clamp(GXGearCCRoleReq, 0, RoleCount() - 1)].Name, Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name,
		       GetPlayerState() ? *GetPlayerState()->GetPlayerName() : TEXT("?"));
		ServerRequestRole(uint8(FMath::Clamp(GXGearCCRoleReq, 0, RoleCount() - 1)));
	}
#if !UE_BUILD_SHIPPING   // 監査 β P3b L-3: 試しの口のコードは出荷の版に入れない
	if (GCCNetHitchMs > 0.f && Move && Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn && Move->CliHitchDone < GCCNetHitchN
	    && GetWorld()->GetTimeSeconds() >= GCCNetHitchAt + float(Move->CliHitchDone) * GCCNetHitchEvery)
	{
		// p250b: 試しの口（C-352）。時刻を読むのは機体の側（運動の中では読まない = N-3）
		++Move->CliHitchDone;
		UE_LOG(LogTemp, Warning, TEXT("[CC-NETQ] 自機 %s: わざと止める %.0f ms（%d / %d 回目・xgear.CCNetHitchMs = 試しの口）｜ t=%.2f・送った入力の番号 %u"),
		       *GetName(), GCCNetHitchMs, Move->CliHitchDone, GCCNetHitchN, GetWorld()->GetTimeSeconds(), Move->InSeq);
		FPlatformProcess::Sleep(GCCNetHitchMs / 1000.f);
	}
#endif
	XGEAR_GT_SCOPE("CCPawn.Tick");
	Super::Tick(DeltaSeconds);
	TickNet(DeltaSeconds);   // 🔴 段 2: 網の役を決める・他機の姿を置く・入力を送る（スタンドアロンでは何もしない）
	// 🔴 完成フェーズ 段 1（docs/86 §3-1）: 見えの根 = 直前の 2 つの刻みの間（運動は機体より先に刻む = ここでは今のフレームの刻みが済んでいる）
	if (VisRoot && Move)
	{
		if (Move->FixedDt > 0.f && Move->bSimPrevValid)
		{
			const float A = Move->SimAlpha();
			const FVector CurP = Hull->GetComponentLocation();
			const float CurY = Hull->GetComponentRotation().Yaw;
			const float Y = Move->PrevSimYaw + FMath::FindDeltaAngleDegrees(Move->PrevSimYaw, CurY) * A;
			VisRoot->SetWorldLocationAndRotation(FMath::Lerp(Move->PrevSimPos, CurP, A) + VisOffset, FRotator(0.f, Y + VisYawOff, 0.f));   // VisOffset = 戻したときの段差（段 2・普段は 0）
		}
		else
		{
			VisRoot->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
		}
	}
	if (XGearCCSimStat::SmoothOn() && IsLocallyControlled() && VisRoot && Move && DeltaSeconds > 1e-5f)
	{
		// 🔴 段 2 の計器: 見えの位置が 1 フレームに動いた距離 −（運動の速さ × フレームの時間）
		const FVector Vp = VisRoot->GetComponentLocation();
		const float Sp = float(Move->Velocity.Size2D());
		if (bSmoothPrev && Sp >= 500.f)
		{
			const float D = float(FVector::Dist2D(Vp, SmoothPrev));
			const float Ex = Sp * DeltaSeconds;
			const float E = D - Ex;
			++SmoothN;
			SmoothSq += double(E) * E;
			SmoothRelSq += double(E / Ex) * (E / Ex);
			SmoothMax = FMath::Max(SmoothMax, FMath::Abs(E));
		}
		SmoothPrev = Vp;
		bSmoothPrev = true;
		SmoothT += DeltaSeconds;
		if (SmoothT >= 5.f)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SMOOTH] %s ｜ 刻み %.0f /s ｜ フレーム %d（%.0f fps）｜ 見えの移動 − 速さ × 時間: 二乗平均 %.3f cm（1 フレームの移動の %.2f%%）・最大 %.2f cm"),
			       *GetName(), UXGearCCMovement::SimHz(), SmoothN, float(SmoothN) / SmoothT, SmoothN > 0 ? FMath::Sqrt(SmoothSq / SmoothN) : 0.0,
			       SmoothN > 0 ? 100.0 * FMath::Sqrt(SmoothRelSq / SmoothN) : 0.0, SmoothMax);
			SmoothN = 0; SmoothSq = 0.0; SmoothRelSq = 0.0; SmoothMax = 0.f; SmoothT = 0.f;
		}
	}
	// 🔴 段 4: 他機の位置を運動へ入れる（押し合い）。倒れている機体・別の階（高さ 3 m 超）は入れない
	if (Move && Hull)
	{
		const bool bPush = GXGearCCPawnPush != 0;
		if (PushApplied != (bPush ? 1 : 0))
		{
			PushApplied = bPush ? 1 : 0;
			Hull->SetCollisionResponseToChannel(ECC_Pawn, bPush ? ECR_Ignore : ECR_Block);
		}
		Move->bPushOn = bPush && !bDead;
		Move->NOthers = 0;
		PushListDbg.Reset();
		const FVector Em = Hull->GetScaledBoxExtent();
		Move->PushRCm = 0.5f * float(Em.X + Em.Y);
		if (Move->bPushOn)
		{
			const FVector Here = Hull->GetComponentLocation();
			// 🔴 監査 段 4 波 4 B-2: 相手 = 届く距離（半径の和 + 4 m）の内を近い順に 8 機（前 = アクタの並びの先頭から 8 機 = 分身で 9 機を越えると接している機体が落ち、並びは両側で違った）
			struct FPushCand { float D2; FVector2D P; float R; AXGearCCPawn* Who; };
			TArray<FPushCand, TInlineAllocator<24>> Cand;
			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
			{
				if (*It == this || It->bDead || !It->Hull) { continue; }
				const FVector Op = It->Hull->GetComponentLocation();
				if (FMath::Abs(Op.Z - Here.Z) > 300.f) { continue; }
				const FVector Eo = It->Hull->GetScaledBoxExtent();
				const float Ro = 0.5f * float(Eo.X + Eo.Y);
				const float D2 = float(FVector2D::DistSquared(FVector2D(Op.X, Op.Y), FVector2D(Here.X, Here.Y)));
				const float Reach = Move->PushRCm + Ro + XGearCC::Skill::PushListReachCm;
				if (D2 > Reach * Reach) { continue; }
				Cand.Add(FPushCand{ D2, FVector2D(Op.X, Op.Y), Ro, *It });
			}
			Cand.Sort([](const FPushCand& A, const FPushCand& B) { return A.D2 < B.D2; });
			for (const FPushCand& Cn : Cand)
			{
				if (Move->NOthers >= 8) { break; }
				Move->OtherCm[Move->NOthers] = Cn.P;
				Move->OtherRCm[Move->NOthers] = Cn.R;
				PushListDbg.Add(Cn.Who);
				++Move->NOthers;
			}
		}
	}
	// 🔴 段 4 波 3: 飛行の設定（飛べる役・コアの周りの飛べない円）= 盤面の表とロールから（両側で同じ）
	if (Move)
	{
		Move->bFlightRole = (RoleIdx == 3) && (MaxHP > 0.f);
		Move->bDashRole = (RoleIdx == 0) && (MaxHP > 0.f);
		Move->bFlyTune = (XGearCCCfg::TuneOf(GetWorld()) & 4) != 0;   /* 🔴 docs/78 §5z-15: 配られたビット（両側で同じ）*/ Move->bNoFlyOn = !Move->bFlyTune;   // 低空飛行 = 飛行禁止の円をやめる
		Move->NoFlyCm = FVector2D::ZeroVector;   // コアの中心 = 盤面の原点
		Move->NoFlyRCm = Skill::FlyNoFlyRM * 100.f;
		Move->FlyLowRCm = Tune::FlyLowRM * 100.f; Move->FlyLowBlendCm = Tune::FlyLowBlendM * 100.f; Move->FlyLowHCm = Tune::FlyLowHeightM * 100.f;
		Move->FlyRingInCm = Tune::FlyRingInM * 100.f; Move->FlyRingOutCm = Tune::FlyRingOutM * 100.f; Move->FlyRingHalfDeg = Tune::FlyRingHalfDeg; Move->FlyGiveUpSec = Tune::FlyAutoGiveUpSec;
		if (const UXGearCCBoard* Bf = UXGearCCBoard::Get(GetWorld()))
		{
			// 盤面の境界（param bounds・m）→ 世界（x × 100・y × −100）。5 m 内側
			Move->bBoundsOn = true;
			// 🔴 監査 段 4 波 3 の B-4: param bounds が入るのは WalkMin / WalkMax（BoundsMin / Max は既定の四角のまま = 盤面 B で y ±115 m で止まっていた）
			const bool bWalk = Bf->WalkMin.X < Bf->WalkMax.X && Bf->WalkMin.Y < Bf->WalkMax.Y;
			const FVector2D Bmin = bWalk ? Bf->WalkMin : Bf->BoundsMin, Bmax = bWalk ? Bf->WalkMax : Bf->BoundsMax;
			Move->BoundsMinCm = FVector2D((Bmin.X + 5.f) * 100.f, -(Bmax.Y - 5.f) * 100.f);
			Move->BoundsMaxCm = FVector2D((Bmax.X - 5.f) * 100.f, -(Bmin.Y + 5.f) * 100.f);
		}
		if (!Move->bFlightRole && Move->bFlying && HasAuthority()) { Move->bFlying = false; Move->bAutoLand = false; Move->bFlyDesc = false; }
	}
	// 🔴 段 4 波 2: 敵のアンカーフィールド（減速 + ブースト不可）を運動へ入れる = 刻みの中で両側が同じ判定をする。自陣の拠点の区画の中では効かない
	if (Move)
	{
		Move->NSlow = 0;
		const AXGearCCGameState* GSf = AXGearCCGameState::Get(GetWorld());
		if (GSf && !bDead && !InOwnBaseZone())
		{
			const float LeadF = NetLeadSec();
			for (const FXGearCCField& Fd : GSf->Fields)
			{
				if (Fd.Kind != 2 || int32(Fd.Team) == Team || GSf->Now() + LeadF >= Fd.EndTime || Move->NSlow >= 4) { continue; }
				Move->SlowCm[Move->NSlow] = FVector2D(Fd.Pos.X, Fd.Pos.Y);
				Move->SlowRCm[Move->NSlow] = Fd.R * 100.f;
				Move->SlowZCm[Move->NSlow] = float(Fd.Pos.Z);
				++Move->NSlow;
			}
		}
	}
	// 🔴 docs/78 §5t: 追い風の道（区画の種類 6）と進む壁を運動へ入れる（配られた値 = 両側で同じ判定）。クライアントの自機はサーバーより先を踏んでいる分の時刻で読む
	if (Move)
	{
		Move->NRoad = 0;
		Move->NWave = 0;
		// 🔴 docs/78 §5z-17（ビット 128）: 加速パネル（区画の種類 7・味方の物 + 敵も踏める物〔Rb 2026-12-28 23:27〕）を運動へ入れる = 刻みの中で両側が同じ判定をする。数は機体が入れる（運動は cvar を読まない）
		{
			const int32 TbP = XGearCCCfg::TuneOf(GetWorld());
			Move->bPanTune = (TbP & 128) != 0 && (TbP & 32) != 0;
			Move->bPanRole = (RoleIdx == 2) && (MaxHP > 0.f) && (XGearCCCfg::RiOf(GetWorld()) & 2) == 0;   // 🔴 RI1 段 2: 口 2 = サポートの Q は回復の弾（加速パネルの先読みを切る = 配られた値で両側が同じ）
			// 🔴 RI1 段 5b A-1（J の F9・L5）: 品の加速パネル（V）の先読み = ビット 128 と 32・口 16 と 32・サポート・Q が加速パネルでない（口 2 が入 = 製品の形）。口 2 が切 = Q が同じ欄を使う = V は前の道（規則が置く）
			Move->bPanVOn = Move->bPanTune && !Move->bPanRole && (RoleIdx == 2) && (MaxHP > 0.f) && (XGearCCCfg::RiOf(GetWorld()) & 48) == 48 && UXGearCCMovement::PanVBug == 0;   // 🔴 実装の監査 1 巡目 後で 4: 口 16（ストア）も見る = 口 16 を途中で切った時に、規則の確かめ（TickRedeem）の無い先読みを残さない
			Move->NPan = 0; Move->NPanFoe = 0;
			if (Move->bPanTune)
			{
				Move->PanKIn = XGearCCCfg::AltP(TEXT("PanelK"), Tune::PanelK2);
				Move->bPanShort = XGearCCCfg::AltP(TEXT("PanelShape"), 1.f) > 0.5f;   // 🔴 tune3（docs/78 §5z-20）: 1 = 踏んだ瞬間が最大・減速の形で戻る（既定）/ 0 = 前
				Move->PanSecIn = XGearCCCfg::AltP(TEXT("PanelSec"), Move->bPanShort ? Tune::PanelSecShort : Tune::PanelSec);
				Move->PanBleedIn = FMath::Max(XGearCCCfg::AltP(TEXT("PanelBleed"), Tune::PanelShortBleedMps2), 6.f);
				Move->PanKickCms = XGearCCCfg::AltP(TEXT("PanelKickMps"), Tune::PanelKickMps) * 100.f; Move->PanKickS = Tune::PanelKickSec;
				Move->PanCdIn = XGearCCCfg::AltP(TEXT("PanelCdSec"), Tune::PanelCdSec);
				Move->PanArmS = Tune::PanelArmSec; Move->PanOwnHoldS = Tune::PanelOwnHoldSec; Move->PanTopCm = Tune::PanelTopM * 100.f;
				Move->PanOwnHalfLenCm = Tune::PanelLenM * 50.f; Move->PanOwnHalfWCm = Tune::PanelHalfWM * 100.f;
			}
		}
		const AXGearCCGameState* GSr = AXGearCCGameState::Get(GetWorld());
		Move->ClkNowS = GSr ? GSr->Now() + NetLeadSec() : -1.f;   // 🔴 監査 β §5t 破-1: 刻みの時計の手掛かり（サーバー = 合わせ直しの基準 / 自機 = 正解が来る前の最初の値）
		if (GSr && !bDead)
		{
			const float Tn = GSr->Now() + NetLeadSec();
			for (const FXGearCCField& Fd : GSr->Fields)
			{
				if (Fd.Kind != 6 || Move->NRoad >= 4 || Tn < Fd.StartTime - 0.5f || Tn >= Fd.EndTime + 0.5f) { continue; }   // 🔴 監査 β §5t 判-4: 効き始めと終わりは刻みの時計で（RoadFactor）= ここは広く入れる
				const bool bAlly = int32(Fd.Team) == Team;   // 自陣の拠点の区画の中では敵の減速は効かない（アンカーと同じ）= 判定は刻みの中（RoadFactor）
				const float K = float(bAlly ? Fd.AllyPct : Fd.FoePct) / 100.f;
				if (FMath::IsNearlyEqual(K, 1.f)) { continue; }
				const float Yr = FMath::DegreesToRadians(Fd.Yaw);
				const int32 i = Move->NRoad++;
				Move->RoadCm[i] = FVector2D(Fd.Pos.X, Fd.Pos.Y);
				Move->RoadDirW[i] = FVector2D(FMath::Cos(Yr), FMath::Sin(Yr));
				Move->RoadLenCm[i] = Fd.Len * 100.f;
				Move->RoadHalfWCm[i] = Fd.R * 100.f;
				Move->RoadZCm[i] = float(Fd.Pos.Z);
				Move->RoadK[i] = K;
				Move->RoadStartS[i] = Fd.StartTime;
				Move->RoadEndS[i] = Fd.EndTime;
			}
			if (Move->bPanTune)
			{
				for (const FXGearCCField& Fd : GSr->Fields)
				{
					if (Fd.Kind != 7 || Move->NPan >= UXGearCCMovement::PanSlots) { continue; }
					const bool bPanMine = int32(Fd.Team) == Team;
					if (!bPanMine && Fd.FoePct <= 100) { continue; }   // 🔴 Rb 2026-12-28 23:27: 敵の物は、配られた敵の倍率が 100 を越える時だけ踏める（規則が置く時に決める = 口 xgear.CCPanelAll。手元はこの配られた値だけを読む）
					const float Yr = FMath::DegreesToRadians(Fd.Yaw);
					const int32 i = Move->NPan++;
					Move->PanCm[i] = FVector2D(Fd.Pos.X, Fd.Pos.Y);
					Move->PanDirW[i] = FVector2D(FMath::Cos(Yr), FMath::Sin(Yr));
					Move->PanHalfLenCm[i] = Fd.Len * 50.f;
					Move->PanHalfWCm[i] = Fd.R * 100.f;
					Move->PanZCm[i] = float(Fd.Pos.Z);
					Move->PanStartS[i] = Fd.StartTime; Move->PanEndS[i] = Fd.EndTime;
					Move->PanFoe[i] = !bPanMine;
					if (!bPanMine) { ++Move->NPanFoe; }
					if (i == 0) { Move->PanKIn = float(bPanMine ? Fd.AllyPct : Fd.FoePct) / 100.f; }   // 配られた倍率（サーバーの上書きが手元へ届く道）
				}
			}
			// 🔴 監査 β §5t 判-3（CC の推し）: 自陣の拠点の区画の中の機体は進む壁に押されない（道・アンカーと同じ = 拠点は守られる）= 押せない所なので壁はそこで止まる。
			//    判定は運動の刻みの中（WavePush = 位置で毎刻み）。前へ戻す = xgear.CC5t にビット 16（拠点の中でも押す）
			Move->bWaveBaseImmune = (GSr->Rule5t & 16) == 0;
			Move->bWaveRuns = (GSr->Rule5t & 64) == 0;   // 🔴 RI1 段 1d: 押し出し = 生きている節の並びごと（前へ戻す = xgear.CC5t にビット 64）
			for (TActorIterator<AXGearCCWall> Wt(GetWorld()); Wt && Move->NWave < 4; ++Wt)
			{
				const AXGearCCWall* Wl = *Wt;
				if (!Wl->bWave || Wl->Mask == 0 || Tn >= Wl->EndTime + 0.5f) { continue; }   // 🔴 形 A f8: 崩れるまで入れる（押すかは刻みの時計で WavePush が決める）
				if (XGearCCTestWall::PushOffSolid() && Tn >= Wl->SolidTime) { continue; }   // RI1 段 1d の切り分けの口（計器・既定 切）= 固まった後は当たりの箱だけ
				const int32 i = Move->NWave++;
				Move->WaveOrgCm[i] = FVector2D(Wl->WaveOrigin.X, Wl->WaveOrigin.Y);
				Move->WaveDirW[i] = Wl->WaveDir2();
				Move->WaveT0S[i] = Wl->WaveT0;   // 🔴 監査 β §5t 破-1: 進みは刻みの時計で読む（運動の中）
				Move->WaveEndS[i] = Wl->EndTime;
				Move->WaveMine[i] = (Wl->GetOwner() == this);   // 🔴 監査 β §5t 破-A: 自分が出した壁（持ち主 = 配られる）
				Move->WaveStopped[i] = (Wl->WaveStopCm >= 0.f);
				Move->WaveSpeedCms[i] = Wl->WaveSpeedCm;
				Move->WaveLimitCm[i] = (Wl->WaveStopCm >= 0.f) ? Wl->WaveStopCm : Wl->WaveMaxCm;
				Move->WaveHalfSpanCm[i] = Wl->WaveHalfSpanCm();
				Move->WaveMask[i] = Wl->Mask;
				Move->WaveCrest[i] = Wl->IsCrest();   // 🔴 RI1 段 1d: 新しい形
				Move->WaveHalfThickCm[i] = Skill::WallThickM * 50.f;
				Move->WaveZCm[i] = Wl->WaveFloorZ;
				Move->WaveTopCm[i] = Alt::WaveTopM * 100.f;   // 表の値（両側で同じ・cvar で動かさない）
			}
		}
	}
	// 🔴 RI1 段 2（DESIGN_ri1.md §14.4・§14.14 破-2）: スローフィールド（区画の種類 8）を運動へ入れる = 刻みの中で両側が同じ判定（🔴 段 2b: XGearCCStake::OnField = 床の上に居るか）。
	//    窓は道と同じ形（刻みの時刻が 始め − 0.5 〜 終わり + 0.5 秒の内 = 広く入れ、決めは刻みの中）。本人の場（自チーム・終わりの時刻が持ち主の器の SlowOwnEnd と同じ）は入れない
	if (Move)
	{
		Move->NStake = 0;
		const AXGearCCGameState* GSk = AXGearCCGameState::Get(GetWorld());
		if (GSk && !bDead)
		{
			const float TnK = GSk->Now() + NetLeadSec();
			for (const FXGearCCField& Fd : GSk->Fields)
			{
				if (Fd.Kind != 8 || Move->NStake >= 4 || TnK < Fd.StartTime - 0.5f || TnK >= Fd.EndTime + 0.5f) { continue; }
				if (int32(Fd.Team) == Team && NetSkill.SlowOwnEnd > 0.f && Fd.EndTime == NetSkill.SlowOwnEnd && !(XGearCCTestRi::OwnExclOff() && GetNetMode() != NM_Client)) { continue; }   // 本人の場（ディフェンダー自身は遅くならない）。陰性対照の口 = サーバーだけ切る（既定 0・製品の版は常に除外）
				const int32 i = Move->NStake++;
				Move->StakePosCm[i] = FVector(Fd.Pos);
				Move->StakeRm[i] = Fd.R;
				Move->StakeT0S[i] = Fd.StartTime;
				Move->StakeEndS[i] = Fd.EndTime;
				Move->StakeHoldS[i] = Fd.Len;
				Move->StakePctIn[i] = int32((int32(Fd.Team) == Team) ? Fd.AllyPct : Fd.FoePct);
			}
		}
	}
	// 🔴 段 3: 相手の拠点の区画を運動へ入れる（盤面の表 + 自分のチーム = 両側で同じ）。試合のとき（HP の上限が配られている）だけ効かせる
	if (Move)
	{
		Move->bZonesOn = (MaxHP > 0.f);
		if (Move->bZonesOn && ZonesTeam != Team)
		{
			ZonesTeam = Team;
			Move->NEnemyBase = 0;
			Move->NOwnBase = 0;
			Move->EnemyBaseRCm = BaseZoneRM * M2Cm;
			Move->OwnBaseRCm = BaseZoneRM * M2Cm;
			if (const UXGearCCBoard* Bz = UXGearCCBoard::Get(GetWorld()))
			{
				for (const FXGearCCSite& S : Bz->Sites)
				{
					if (S.Kind == TEXT("base") && S.Team >= 0 && S.Team != Team && Move->NEnemyBase < 2)
					{
						const FVector Wp = UXGearCCBoard::MapToWorld(S.P);
						Move->EnemyBaseCm[Move->NEnemyBase++] = FVector2D(Wp.X, Wp.Y);
					}
					else if (S.Kind == TEXT("base") && S.Team == Team && Move->NOwnBase < 2)   // 🔴 監査 β §5t 判-3: 自陣の拠点（進む壁に押されない区画）
					{
						const FVector Wp = UXGearCCBoard::MapToWorld(S.P);
						Move->OwnBaseCm[Move->NOwnBase++] = FVector2D(Wp.X, Wp.Y);
					}
				}
			}
		}
	}
	for (auto It = HitSeen.CreateIterator(); It; ++It) { It.Value().X -= DeltaSeconds; if (It.Value().X <= 0.f || !It.Key().IsValid()) { It.RemoveCurrent(); } }
	for (auto It = HitSeenSh.CreateIterator(); It; ++It) { if (!It.Key().IsValid() || !HitSeen.Contains(It.Key())) { It.RemoveCurrent(); } }   // 🔴 RI1 段 3: 棒の 2 秒と同じ寿命
	// 🔴 段 4: 見えの器（弾・帯・区画）は、手元の自機が居れば必ず在る（前は最初の 1 発で作った = 撃つ前は帯も区画も描かれなかった）
	if (IsLocallyControlled() && IsPlayerControlled()) { AXGearCCCombatView::Get(GetWorld()); }
	if (bLookApplied && IsLocallyControlled() != bLookLocalSeen) { ApplyTeamLook(); }   // 持ち主が届いた・外れた = 灯を塗り直す
	HitFlashT = FMath::Max(0.f, HitFlashT - DeltaSeconds);
	HitPopT += DeltaSeconds;
	HitNumT = FMath::Max(0.f, HitNumT - DeltaSeconds);
	KillFlashT = FMath::Max(0.f, KillFlashT - DeltaSeconds);
	XGearLookLB::TickGearShadow(this);   // 🔴 Ric 2026-11-13: 機体は影を落とさない
	if (!bLookApplied)
	{
		ApplyRole(RoleIdx);
		ApplyTeamLook();
	}
	if (CamCfgSeen != GXGearCCCamCfgSerial || !FMath::IsNearlyEqual(CamK(), AppliedCamK, 1e-4f) || !FMath::IsNearlyEqual(RoleCamUpM(FMath::Clamp(RoleIdx, 0, RoleCount() - 1)), AppliedCamUp, 1e-4f))   // 🔴 C-4H 段 9: ロールのアームの倍率が変わっても置き直す
	{
		ApplyCameraCfg();
	}
	// 🔴 C-4H 段 5: 船体の倍率（xgear.CCAssaultHullK・役割の表）が変わった = 形と当たりの箱を置き直す（カメラのアームは倍率の前の船体 = 変わらない）
	if (!FMath::IsNearlyEqual(HullK(), AppliedHullK, 1e-4f))
	{
		ApplyGear(GearKey, true);
	}
	// 🔴 C-4H 段 5（測る用）: xgear.CCShipHide = 胴体だけ隠す（灯・当たり・カメラはそのまま）
	{
		const bool bHide = (GXGearCCShipHide == 2) || (GXGearCCShipHide == 1 && IsPlayerControlled());
		if (bHide != bShipHidden)
		{
			Body->SetVisibility(!bHide, true);
			bShipHidden = bHide;
			UE_LOG(LogTemp, Warning, TEXT("[CC-GEAR] %s 胴体を%s（xgear.CCShipHide %d・測る用）"), *GetName(), bHide ? TEXT("隠した") : TEXT("出した"), GXGearCCShipHide);
		}
		// 3 = 真っ黒の光らない材（毎フレーム確かめる = 役割・倍率の置き直しで形が替わっても全部の枠を黒に）
		const bool bBlack = (GXGearCCShipHide == 3) && IsPlayerControlled();
		if (bBlack)
		{
			static TWeakObjectPtr<UMaterialInterface> GBlack;
			if (!GBlack.IsValid())
			{
				GBlack = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineDebugMaterials/BlackUnlitMaterial.BlackUnlitMaterial"));
			}
			if (UMaterialInterface* Bk = GBlack.Get())
			{
				for (int32 i = 0; i < Body->GetNumMaterials(); ++i)
				{
					if (Body->GetMaterial(i) != Bk) { Body->SetMaterial(i, Bk); }
				}
			}
			if (!bShipBlack)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-GEAR] %s 胴体 = 真っ黒の光らない材（xgear.CCShipHide 3・測る用）%s"), *GetName(), GBlack.IsValid() ? TEXT("") : TEXT(" 🔴 材が読めない = 元の材のまま"));
			}
		}
		else if (bShipBlack)
		{
			Body->EmptyOverrideMaterials();   // 資産の材へ戻す（CC の胴体は材を上書きしていない）
			UE_LOG(LogTemp, Warning, TEXT("[CC-GEAR] %s 胴体の材を資産の材へ戻した"), *GetName());
		}
		bShipBlack = bBlack;
	}
	// 🔴 tune7 段 A-7 対策 ③（xgear.CCHullHole 1）: 手元の自機の胴体の材を「親の材の写し + 画面の真ん中からの距離のディザ」に替える = 照準の近くだけ自機が透ける。
	//    資産の材（MI_XGear_<鍵>）の欄（絵・数・色）を動的な材へ写す = 見えは同じ。形が替わったら掛け直す。口を切る = 資産の材へ戻す。ほかの機体・サーバーには掛けない
	{
		const bool bHoleFix = (GXGearCCOpFix == 3 || GXGearCCOpFix == 4) && (RoleIdx == 3 || RoleIdx == 4);   // まとめの口 = オペレーターとジャマーだけ
		const bool bHole = (GXGearCCHullHole != 0 || bHoleFix) && !bShipBlack && !bDead && Body && Body->GetStaticMesh() && IsLocallyControlled() && IsPlayerControlled();   // 🔴 監査 tune7 軽い 4: 倒れている間は外す（破片が透かしの材を写さない）
		if (bHole)
		{
			static TWeakObjectPtr<UMaterialInterface> GHole;
			static bool bHoleTried = false;
			if (!GHole.IsValid() && !bHoleTried)
			{
				bHoleTried = true;
				GHole = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/CC/Look/M_CC_HullHole.M_CC_HullHole"), nullptr, LOAD_NoWarn | LOAD_Quiet);
				if (GHole.IsValid()) { GHole->AddToRoot(); }
				else { UE_LOG(LogTemp, Error, TEXT("[CC-HULLHOLE] 🔴 材が無い: /Game/XGear/CC/Look/M_CC_HullHole（tools/ue/33_build_cc_hull_hole.py が作る）→ 透かさない")); }
			}
			UMaterialInterface* Par = GHole.Get();
			UStaticMesh* Sm = Body->GetStaticMesh();
			if (Par && (!bHullHoleOn || HullHoleMesh.Get() != Sm))
			{
				Body->EmptyOverrideMaterials();
				int32 NSet = 0, NSkip = 0;
				for (int32 i = 0; i < Body->GetNumMaterials(); ++i)
				{
					UMaterialInterface* Org = Sm->GetMaterial(i);
					const UMaterial* BaseM = Org ? Org->GetMaterial() : nullptr;
					if (!Org || !BaseM || BaseM->GetName() != TEXT("M_XGear_Crystal")) { ++NSkip; continue; }   // 親が違う枠は替えない（見えが変わる）
					UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Par, this);
					if (!D) { ++NSkip; continue; }
					TArray<FMaterialParameterInfo> Infos;
					TArray<FGuid> Ids;
					Org->GetAllTextureParameterInfo(Infos, Ids);
					for (const FMaterialParameterInfo& In : Infos) { UTexture* Tx = nullptr; if (Org->GetTextureParameterValue(In, Tx) && Tx) { D->SetTextureParameterValueByInfo(In, Tx); } }
					Org->GetAllScalarParameterInfo(Infos, Ids);
					for (const FMaterialParameterInfo& In : Infos) { float V = 0.f; if (Org->GetScalarParameterValue(In, V)) { D->SetScalarParameterValueByInfo(In, V); } }
					Org->GetAllVectorParameterInfo(Infos, Ids);
					for (const FMaterialParameterInfo& In : Infos) { FLinearColor V = FLinearColor::Black; if (Org->GetVectorParameterValue(In, V)) { D->SetVectorParameterValueByInfo(In, V); } }
					Body->SetMaterial(i, D);
					++NSet;
				}
				bHullHoleOn = true;
				HullHoleMesh = Sm;
				UE_LOG(LogTemp, Warning, TEXT("[CC-HULLHOLE] %s 手元の自機の胴体に掛けた（xgear.CCHullHole %d）: 替えた枠 %d・替えなかった枠 %d（親が M_XGear_Crystal でない）・形 %s"), *GetName(), GXGearCCHullHole, NSet, NSkip, *Sm->GetName());
			}
			if (bHullHoleOn)
			{
				// 殻（輪郭線・色の膜 = 胴体と同じ形）は抜けた所から内側が見える = 透かしている間は隠す（胴体が隠れている間 = 透明・スコープ は触らない）
				if (TeamShell && Body->IsVisible() && TeamShell->IsVisible()) { TeamShell->SetVisibility(false); bHullHoleShellHid = true; }
				for (int32 i = 0; i < Body->GetNumMaterials(); ++i)
				{
					if (UMaterialInstanceDynamic* D = Cast<UMaterialInstanceDynamic>(Body->GetMaterial(i)))
					{
						if (D->Parent != Par) { continue; }
						D->SetScalarParameterValue(TEXT("HoleR0"), FMath::Clamp(GXGearCCHullHoleR0, 0.f, 0.5f));
						D->SetScalarParameterValue(TEXT("HoleR1"), FMath::Clamp(GXGearCCHullHoleR1, 0.005f, 0.8f));
						D->SetScalarParameterValue(TEXT("HoleMin"), FMath::Clamp(GXGearCCHullHoleMin, 0.f, 1.f));
						D->SetScalarParameterValue(TEXT("HoleK"), bDead ? 0.f : 1.f);
					}
				}
			}
		}
		else if (bHullHoleOn)
		{
			if (Body) { Body->EmptyOverrideMaterials(); }
			bHullHoleOn = false;
			HullHoleMesh = nullptr;
			if (bHullHoleShellHid) { bHullHoleShellHid = false; ApplyTeamLook(); }   // 殻の見えを掛け直す
			UE_LOG(LogTemp, Warning, TEXT("[CC-HULLHOLE] %s 胴体の材を資産の材へ戻した"), *GetName());
		}
	}
	// 資産の形がまだ無い（鍵は在る）→ 0.5 秒おきに探し直す。最後の 1 回だけ行を出す（見つからなければ 🔴 の行が残る）
	if (!bGearLoaded && !GearKey.IsEmpty() && GearRetryLeft > 0)
	{
		GearRetryT -= DeltaSeconds;
		if (GearRetryT <= 0.f)
		{
			GearRetryT = 0.5f;
			--GearRetryLeft;
			ApplyGear(GearKey, GearRetryLeft > 0);
		}
	}
	// 置き直しの直後の数フレームはカメラの遅れを切る（アームは遅れが切れている間、前の位置を今の位置で上書きする）
	const bool bLag = (LagHoldFrames <= 0);
	if (LagHoldFrames > 0) { --LagHoldFrames; }
	Arm->bEnableCameraLag = bLag;
	{
		// 🔴 C-4H 段 3: 落ちている間はカメラの位置の遅れを短く（並べ撮り = 遅れ 9 では落ちて 1.6 秒で機体が画の下へ外れた）→ 着地の後 0.5 秒で前の遅れへ戻す
		const float Base = CamLagSpeed;
		const float Fall = (GXGearCCFallCamLag > 0.f) ? GXGearCCFallCamLag : Base;
		const float Want = (Move && Move->bDropping) ? Fall : Base;
		if (CamLagNow <= 0.f) { CamLagNow = Base; }
		CamLagNow = (Want >= CamLagNow) ? Want : FMath::FInterpConstantTo(CamLagNow, Want, DeltaSeconds, FMath::Max(Fall - Base, 1.f) / 0.5f);
		Arm->CameraLagSpeed = CamLagNow;
	}
	Arm->bEnableCameraRotationLag = bLag;
	const bool bMe = IsLocallyControlled();   // 🔴 段 2: 手元で操縦している機体だけがキーを読む（サーバーの、遠くの持ち主の機体は届いた入力で動く）
	if (Move)
	{
		// 🔴 tune9 段 1（docs/78 §5z-34・案 B・N-14）: 走行の型 = GameState::MoveKind（サーバーが試合ごとに決めて全員に配った値・255 = 未定 = 前の走行）。
		//    刻む機体は全部同じ型（人・bot・分身・台本・リグ・仮配置）= 型 1 の組はコードの表をロールで引く（N-3）。型 0 = 前のまま（試作の旗は下の PollInput が人の機体にだけ立てる）
		const AXGearCCGameState* GSk = AXGearCCGameState::Get(GetWorld());
		Move->MoveKind = (GSk && GSk->MoveKind == 1) ? 1 : 0;
		Move->bProto = (Move->MoveKind == 1);
		if (Move->bProto) { CCProtoFillTable(Move->Proto, RoleIdx); }
		Move->SpdLogEvery = (GXGearCCSpdLog > 0 && (Move->NetMode == UXGearCCMovement::ECCNetMode::ServerRemote || Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn || Move->bScript || (Move->NetMode == UXGearCCMovement::ECCNetMode::Local && bMe && IsPlayerControlled() && !Move->bBotIn))) ? GXGearCCSpdLog : 0;   // 🔴 tune9 段 1 の道具 ②
	}
	// 🔴 RI1 段 4（設計の監査 F-3）: ストアの入力は毎回り消してから、入力を読む枝（TickFireInput → TickRdmInput）が入れ直す = Esc の画面・リグ・持ち主の居ない機体に古い「買う長押し」が残らない
	if (Move) { Move->bRdmUse = false; Move->bRdmBuy = false; Move->RdmItem = 0; }
	if (IsFrozenByShell())
	{
		SetDrive(0.f, 0.f, true);
		if (FreeLook != EFreeLook::Off || bFreeLookToggled) { EndFreeLook(TEXT("シェルの画面（Esc など）")); }
	}
	else if (!bRigDriven)
	{
		if (bMe && Move && Move->bBotIn)
		{
			// xgear.CCBotPlayer: bot が操縦している = 入力の欄は回す役が置く
		}
		else if (bMe)
		{
			if (XGearCCSimStat::NetAutoLoop() > 0 && Move && Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn) { NetAutoFollow(); }   // 🔴 段 2・T2: 周回の道を追う自動操縦（既定 切）
			else { PollInput(DeltaSeconds); }
			TickFireInput();   // 🔴 段 3: 左クリックと照準の先 → 入力の欄
		}
		else
		{
			SetDrive(0.f, 0.f, true);   // 置いてあるだけの機体は動かない（bot は C-3）
		}
	}
	else if (bMe && XGearCCFeel::RigFire()) { TickFireInput(); }   // 試し用（基準 M8）: 框のリグが自機を止めている間も、撃つ入力だけは実の道で読む（xgear.CCFeelRigFire 1 の間だけ）
	if (bMe || ((!Move || Move->MoveKind != 1) && (bProtoWas || ProtoLiftZ != 0.f))) { TickProto(DeltaSeconds); }
	if (!bMe && Move && Move->MoveKind == 1)
	{
		// 🔴 tune9 段 1（監査 a の足す事実・N-10）: 他機の見た目の浮き = 新しく配る物は無い（全員への姿の旗 1「点火中」= 型 1 の地上では Space で浮いている・旗 4 = 降下中は浮かせない）
		const bool bUp = (Move->NetMode == UXGearCCMovement::ECCNetMode::ClientProxy) ? ((NetState.Flags & 1) != 0 && (NetState.Flags & 4) == 0) : Move->bProtoBoost;
		const float LiftWant = bUp ? GCCProtoLiftCm : 0.f;
		ProtoLiftZ += (LiftWant - ProtoLiftZ) * (1.f - FMath::Exp(-DeltaSeconds * 6.f));
		if (FMath::Abs(ProtoLiftZ) < 0.01f && LiftWant == 0.f) { ProtoLiftZ = 0.f; }
	}   // 🔴 tune7 段 B: 撮るリグのキー・記録の行・見た目の浮き（口が切で浮きも 0 = 何もしない）
#if !UE_BUILD_SHIPPING
if (GXGearCCHitLog != 0 && Move && Move->MoveKind == 1 && HasAuthority() && Move->NetMode != UXGearCCMovement::ECCNetMode::ClientProxy)
{
	// 🔴 tune9 段 1 の道具 ②（診断だけ）: 当たり（面へ 1 m/s より速い）と跳ね返り。gt = 試合の時刻（他機の見えの測りでクライアントの行と並べる）
	const AXGearCCGameState* GSh = AXGearCCGameState::Get(GetWorld());
	const float Gt = GSh ? GSh->Elapsed() : 0.f;
	if (Move->ProtoHitSerial != T9SeenHit)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-HIT] gt=%.3f %s %s 通し %d（+%d）種類 %d 速さ %.2f 面へ %.2f 跳ね返った %d Space %d step=%lld seq=%u x=%.2f y=%.2f 縁 %d 進む壁 %d"), Gt, *NameTag, *GetName(), Move->ProtoHitSerial, Move->ProtoHitSerial - T9SeenHit, Move->ProtoHitKind,
		       Move->ProtoHitInMps, Move->ProtoHitIntoMps, Move->bProtoHitBounced ? 1 : 0, Move->bProtoHitSpace ? 1 : 0, Move->SimSteps, Move->AckSeq, MapXY().X, MapXY().Y, Move->bProtoHitRim ? 1 : 0, Move->ProtoWaveBounces);   // 🔴 tune9 段 2: 縁で滑った・進む壁で跳ね返った回（後ろに足す = 前の読む道具の式のまま）
		T9SeenHit = Move->ProtoHitSerial;
	}
	if (Move->ProtoBounces != T9SeenBounce)
	{
		const FVector Bp = Move->ProtoLastBouncePos;
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOUNCE] gt=%.3f %s %s 回 %d（+%d）位置 x=%.3f y=%.3f 面 nx=%.3f ny=%.3f 戻る速さ %.2f step=%lld seq=%u"), Gt, *NameTag, *GetName(), Move->ProtoBounces, Move->ProtoBounces - T9SeenBounce,
		       float(Bp.X) / 100.f, float(-Bp.Y) / 100.f, Move->ProtoLastBounceNrm.X, -Move->ProtoLastBounceNrm.Y, Move->ProtoLastBounceMps, Move->SimSteps, Move->AckSeq);
		T9SeenBounce = Move->ProtoBounces;
	}
}
	if (Move && RigSkillMask != 0)
	{
		// p252b: 撮るリグがスキルの鍵を押す（入力の欄を書くだけ）。框のリグは自機を止める = 入力を読む関数が走らないので、ここで書いて、押し終わりで戻す
		const bool bRigOn = RigSkillUntil > GetWorld()->GetTimeSeconds();
		if (RigSkillMask & 1) { Move->bSkillQ = bRigOn; }
		if (RigSkillMask & 2) { Move->bSkillE = bRigOn; }
		if (RigSkillMask & 4) { Move->bSkillF = bRigOn; }
		if (RigSkillMask & 8) { Move->bSkillAlt = bRigOn; }
		if (bRigDriven) { Move->FireYawDeg = float(GetActorRotation().Yaw); Move->FirePitchDeg = RigPitchDeg; }   // 狙う向き = 機体の向き・少し下（床を指す技）。上下は撮るリグの aimpitch:（既定 −3°）
		if (bRigAimSkill && (RigSkillMask & 15) != 0) { const FRotator Ra = (RigAimPt - GetActorLocation()).Rotation(); Move->FireYawDeg = float(Ra.Yaw); Move->FirePitchDeg = float(Ra.Pitch); }   // P1 VFX 第 2 段のリグ: 的を狙う技（麻痺のビーム・ドローン・レイ）
		if (RigSkillMask & 16)
		{
			// P1 VFX の撮るリグ: 本物の主射撃（入力の欄を書くだけ = 弾・当たり・ダメージ・知らせは規則の道を通る）。砲口から的への向き
			Move->bFire = bRigOn;
			FVector Dr = (RigAimPt - GetActorLocation()).GetSafeNormal();
			for (int32 It = 0; It < 3; ++It) { Dr = (RigAimPt - MuzzleWorld(Dr)).GetSafeNormal(); }
			const FRotator Rr = Dr.Rotation();
			Move->FireYawDeg = float(Rr.Yaw); Move->FirePitchDeg = float(Rr.Pitch);
		}
		if (!bRigOn) { RigSkillMask = 0; }
	}
#endif
	if (bMe)
	{
		TickMouseCapture();
	}
	else if (Move)
	{
		Move->bHeadingLock = false;   // 🔴 C-4H 段 2: 自由アングルは操縦している機体だけ
	}
	// 🔴 C-2N-B: 胴体の見た目だけを足元の床の面に沿って傾ける（当たりの箱とカメラは傾けない）。0.12 秒ほどで追い付く
	if (TiltRoot && Move)
	{
		FQuat Want = FQuat::Identity;
		if (GXGearCCTilt != 0)
		{
			const FVector NL = GetActorTransform().InverseTransformVectorNoScale(Move->FloorNormalW).GetSafeNormal();
			if (!NL.IsNearlyZero())
			{
				Want = FQuat::FindBetweenNormals(FVector::UpVector, NL);
			}
		}
		const FQuat CurQ = TiltRoot->GetRelativeRotation().Quaternion();
		// 🔴 L-A ビット 16（docs/80 §8）: 旋回で傾き（遅れ 0.2s）・加速で機首が沈む・上下の揺れ（速いほど小さく）。見た目だけ
		const bool bLAMotion = XGearLookLA::OnFor(GetWorld(), XGearLookLA::Motion);
		float LAZ = 0.f;
		if (bLAMotion)
		{
			namespace LAC = XGearTuning::LA::CC;
			const float Dt = FMath::Max(DeltaSeconds, 1e-4f);
			// 🔴 DIST1 4（Ric 2026-12-19・§5z-60・台帳 C-411）: 網のクライアントの他機（ClientProxy）は運動を刻まない = Move の前後の速さ・舵の利き・スロットルは 0 のまま
			//    （前 = 他機は傾かない・機首も動かない・灯は一定の 0.8 倍）。全員に届いている姿（TickNet が置いた今の姿 = 速度と向き）から手元で作る:
			//    前後の速さ = 速度を機首の向きへ / 舵の利き = 向きの変わる速さ（0.1 秒でならす）。灯（スロットル）は推さない（LAGlowMul の注 = サーバーでも bot は一定）。
			//    置き直し（姿の番号 Serial が変わった = リスポーン・瞬間の移動）は前の値を捨てる。新しく配る物は無い（N-10）。戻す口 xgear.CCProxyMotion 0（配る版は閉じた口）
			float InFwd = Move->FwdSpeedMps, InYawRate = Move->YawRateDeg;
			const bool bProxyMot = Move->NetMode == UXGearCCMovement::ECCNetMode::ClientProxy && GXGearCCProxyMotion != 0;
			if (bProxyMot)
			{
				const float Yaw = GetActorRotation().Yaw;
				InFwd = FVector::DotProduct(Move->Velocity, FRotator(0.f, Yaw, 0.f).Vector()) / M2Cm;
				const FVector Pn = GetActorLocation();
				if (NetPose.Serial != PxSerialSeen) { PxSerialSeen = NetPose.Serial; bPxPrevValid = false; }
				if (bPxPrevValid && FVector::DistSquared(Pn, PxPrevPos) > FMath::Square(500.f)) { bPxPrevValid = false; }   // 置いた姿が 1 フレームで 5 m 跳んだ = 置き直しが 100 ms 遅れて届いた
				PxPrevPos = Pn;
				if (!bPxPrevValid) { PxPrevYaw = Yaw; PxYawRate = 0.f; LAPrevFwd = InFwd; bPxPrevValid = true; }
				const float DYaw = FMath::FindDeltaAngleDegrees(PxPrevYaw, Yaw);
				const float RawRate = (FMath::Abs(DYaw) > 60.f) ? PxYawRate : DYaw / Dt;   // 1 フレームで 60° を越える = 置き直し（上の番号より先に届いた姿）= 前の値のまま
				PxYawRate += (RawRate - PxYawRate) * (1.f - FMath::Exp(-Dt / 0.10f));
				PxPrevYaw = Yaw;
				InYawRate = PxYawRate;
			}
			else { bPxPrevValid = false; }
			const float S01 = FMath::Clamp(FMath::Abs(InFwd) / FMath::Max(Move->VMaxMps, 0.1f), 0.f, 1.f);
			LAAccel += ((InFwd - LAPrevFwd) / Dt - LAAccel) * (1.f - FMath::Exp(-Dt / 0.10f));
			LAPrevFwd = InFwd;
			const float K = 1.f - FMath::Exp(-Dt / LAC::MotionLagSec);
			const float RollT = FMath::Clamp(InYawRate * LAC::RollPerYawRate, -LAC::RollMaxDeg, LAC::RollMaxDeg);
			const float PitchT = FMath::Clamp(-LAAccel * LAC::PitchPerAccel, -LAC::PitchAccelMaxDeg, LAC::PitchDecelMaxDeg);
			LARollDeg += (RollT - LARollDeg) * K;
			LAPitchDeg += (PitchT - LAPitchDeg) * K;
			LAClock += Dt;
			LAZ = LAC::BobAmpM * (1.f - LAC::BobSpeedDamp * S01) * FMath::Sin(2.f * PI * LAC::BobHz * LAClock) * M2Cm;
			Want = Want * FQuat(FRotator(LAPitchDeg, 0.f, LARollDeg));
			if (bMe)
			{
				XGearLookLA::NoteTurbo(Move->bLegacy ? S01 : BoostVis);   // 🔴 C-4H: 組 1 以降 = ブーストの間だけ（巡航で常に全開のモーションブラーにしない）
				// カメラの微小な揺れ（低い周波数・速さに比例）。🔴 0.5° 以内 = 夕暮れの太陽の余白（1.5°）の内
				// 🔴 Ric 2026-11-13（docs/80 §8.1）: 加速時のカメラの揺れは無し（全モード・画面酔い）。ここに在った「速さの割合 0.6 → 1 で 0 → 0.5° の揺れ（4〜7Hz）」を外した（CFG も残さない）。
				//    加速の感じは FOV・カメラの距離のラグ・流線（XGearLookLA の Turbo）で出す
				Cam->SetRelativeRotation(FRotator::ZeroRotator);
			}
		}
		else if (bLAMotionWas)
		{
			LARollDeg = LAPitchDeg = 0.f;
			if (Cam) { Cam->SetRelativeRotation(FRotator::ZeroRotator); }
		}
		if (bLAMotion != bLAMotionWas || bLAMotion)
		{
			UnderGlow->SetIntensity(UnderGlowLm * LAGlowMul());
		}
		bLAMotionWas = bLAMotion;
#if !UE_BUILD_SHIPPING
		if (GXGearCCLAMotionLog > 0.f && bLAMotion)   // 🔴 DIST1 4（診断だけ）: サーバー（bot = 運動を刻む）とクライアント（他機 = 届いた姿から作る）の同じ機体の値を突き合わせる
		{
			LAMotionLogT -= DeltaSeconds;
			if (LAMotionLogT <= 0.f)
			{
				LAMotionLogT = GXGearCCLAMotionLog;
				const AXGearCCGameState* GSm = AXGearCCGameState::Get(GetWorld());
				const bool bPx = Move->NetMode == UXGearCCMovement::ECCNetMode::ClientProxy;
				UE_LOG(LogTemp, Log, TEXT("[LA-MOTION] gt=%.3f wall=%.3f %s team=%d net=%d px=%d roll=%.2f pitch=%.2f glow=%.3f fwd=%.2f yr=%.1f thr=%.2f boost=%d"),
				       GSm ? GSm->Elapsed() : 0.f, FPlatformTime::Seconds(), *NameTag, Team, int32(Move->NetMode), (bPx && GXGearCCProxyMotion != 0) ? 1 : 0, LARollDeg, LAPitchDeg, LAGlowMul() / FMath::Max(XGearCCCfg::GlowMul(), 1e-4f),
				       bPx ? FVector::DotProduct(Move->Velocity, GetActorForwardVector()) / M2Cm : Move->FwdSpeedMps, bPx ? PxYawRate : Move->YawRateDeg,
				       Move->Throttle, bPx ? ((NetPose.Flags & 1) != 0 ? 1 : 0) : (Move->bProtoBoost ? 1 : 0));
			}
		}
#endif
		// 🔴 L-A ビット 32（docs/80 §9）: 光の尾（エンジン = 左右）+ 床の筋。見た目だけ
		{
			namespace LAC = XGearTuning::LA::CC;
			if (!bLATrailInit && GXGearCCTrail != 0)   // 出さない間は帯の部品も作らない
			{
				bLATrailInit = true;
				FXGearLATrailParams T;
				T.LifeSec = LAC::TrailLifeSec; T.WidthM = LAC::TrailWidthM; T.HeightM = LAC::TrailHeightM; T.BackM = 0.5f * HullLenM;
				T.SideM = -LAC::TrailSideK * HullWidM; T.Emis = LAC::TrailEmis; T.Alpha = LAC::TrailAlpha; T.MinSpeedMps = LAC::TrailMinSpeed; T.bFloor = false;
				LATrailL.Init(this, T, TEXT("LATrailL"));
				T.SideM = LAC::TrailSideK * HullWidM;
				LATrailR.Init(this, T, TEXT("LATrailR"));
				FXGearLATrailParams F;
				F.LifeSec = LAC::StreakLifeSec; F.WidthM = LAC::StreakWidthK * HullWidM; F.HeightM = 0.03f; F.BackM = 0.2f * HullLenM;
				F.Emis = LAC::StreakEmis; F.Alpha = LAC::StreakAlpha; F.MinSpeedMps = LAC::TrailMinSpeed; F.bFloor = true;
				LAStreak.Init(this, F, TEXT("LAStreak"));
			}
			const bool bLAVfx = GXGearCCTrail != 0 && XGearLookLA::OnFor(GetWorld(), XGearLookLA::Vfx) && CloakLookSeen != 1;   // 🔴 監査 β §5t 破-2: 敵の画面の透明 = 尾も出さない（前はアクタごと隠していた）
			const FVector P = GetActorLocation();
			const float FloorZ = P.Z - Move->HalfHeightCm;
			const float Spd = FMath::Abs(Move->FwdSpeedMps);
			LATrailL.Tick(DeltaSeconds, P, GetActorRotation().Yaw, Spd, FloorZ, LATeamCol, bLAVfx);
			LATrailR.Tick(DeltaSeconds, P, GetActorRotation().Yaw, Spd, FloorZ, LATeamCol, bLAVfx);
			LAStreak.Tick(DeltaSeconds, P, GetActorRotation().Yaw, Spd, FloorZ, LATeamCol, bLAVfx);
			LATrailLogT -= DeltaSeconds;
			if (bMe && LATrailLogT <= 0.f)
			{
				LATrailLogT = 2.f;
				UE_LOG(LogTemp, Log, TEXT("[LA-TRAIL] CC 自機 ｜ VFX %s（xgear.CCTrail %d）｜ 速さ %.1f m/s ｜ 光の尾 点 %d/%d（見え %d/%d）・床の筋 点 %d（見え %d）"),
				       bLAVfx ? TEXT("入") : TEXT("切"), GXGearCCTrail, Spd, LATrailL.NumPoints(), LATrailR.NumPoints(), LATrailL.IsVisible() ? 1 : 0, LATrailR.IsVisible() ? 1 : 0,
				       LAStreak.NumPoints(), LAStreak.IsVisible() ? 1 : 0);
			}
		}
		// 🔴 C-4H 段 3: 着地の沈み（見た目だけ）
		if (Move->DropCount != LandSinkSeen)
		{
			LandSinkSeen = Move->DropCount;
			const float Vz = FMath::Max(0.f, -Move->LandVelCm.Z / M2Cm);
			LandSinkV = -FMath::Min(Vz * 0.35f, 8.f) * FMath::Max(GXGearCCLandSink, 0.f) * M2Cm;
			LandSinkMin = 0.f;
		}
		if (LandSinkV != 0.f || LandSinkZ != 0.f)
		{
			const float Wn = 12.f;
			const float Dt = FMath::Min(DeltaSeconds, 0.05f);
			LandSinkV += (-Wn * Wn * LandSinkZ - 2.f * Wn * LandSinkV) * Dt;
			LandSinkZ = FMath::Clamp(LandSinkZ + LandSinkV * Dt, -30.f, 5.f);
			LandSinkMin = FMath::Min(LandSinkMin, LandSinkZ);
			if (FMath::Abs(LandSinkZ) < 0.05f && FMath::Abs(LandSinkV) < 1.f) { LandSinkZ = 0.f; LandSinkV = 0.f; }
		}
		// P1 VFX 手触り（docs/78 §5z-8）: 被弾ののけぞり・足回りの沈み・撃った反動 = 見た目の根だけ（当たりの箱・位置・カメラの根は動かさない）
		FRotator FeelRot = FRotator::ZeroRotator; float FeelZ = 0.f;
		XGearCCFeel::Pose(this, DeltaSeconds, FeelRot, FeelZ);
		const bool bFeelNow = !FeelRot.IsNearlyZero(1e-4) || FMath::Abs(FeelZ) > 1e-3f;
		if (bFeelNow || bFeelWas)
		{
			// 床に沿う傾きの追従（前と同じ Slerp）は「基の姿勢」で続け、のけぞりはその上に足す（追従の遅れで鈍らせない）
			if (!bFeelWas) { FeelBaseQ = CurQ; }
			FeelBaseQ = FQuat::Slerp(FeelBaseQ, Want, FMath::Clamp(DeltaSeconds * 8.f, 0.f, 1.f));
			TiltRoot->SetRelativeLocation(FVector(0.f, 0.f, LAZ + LandSinkZ + FeelZ + ProtoLiftZ));
			TiltRoot->SetRelativeRotation(FeelBaseQ * FeelRot.Quaternion());
		}
		else
		{
		TiltRoot->SetRelativeLocation(FVector(0.f, 0.f, LAZ + LandSinkZ + ProtoLiftZ));
		TiltRoot->SetRelativeRotation(FQuat::Slerp(CurQ, Want, FMath::Clamp(DeltaSeconds * 8.f, 0.f, 1.f)));
		}
		bFeelWas = bFeelNow;
	}
	if (bLookApplied && (WantTeamRim() != bTeamRimOn || ((XGearCCCfg::FxP1() & 4) != 0) != bTeamTintOn
	                     || (TeamShell && bTeamTintOn && bTeamRimOn && Body && TeamShell->GetStaticMesh() != Body->GetStaticMesh())   // p226（監査 L-3）
	                     || (bTeamTintOn && bTeamRimOn && TintKeySeen != XGearCCTintKey())
	                     || OutlineSeen != XGearCCFx2::OutlineFor(GetWorld(), CloakLookSeen == 2) || (OutlineSeen == 2 && OutlineKeySeen != XGearCCFx2::OutlinePx() * 100.f + XGearCCFx2::OutlineGlow()))) { ApplyTeamLook(); }   // p222: 体のメッシュが替わったら殻も替える   // 🔴 段 7: 縁の光の切り替え（xgear.CCTeamRim・CCFxLook）を試合の途中でも効かせる
	if (Cam && IsLocallyControlled() && IsPlayerControlled()) { XGearCCFeel::CameraTick(this, Cam, DeltaSeconds); }   // P1 VFX 手触り: 画面の揺れ（カメラの見えに足すだけ = 撃つ向きは変えない）
	TickAllySil();   // p228: 壁越しの味方の影（胴体を隠す口・縁の光の塗り直しの後）
	TickAltLook(DeltaSeconds);   // 🔴 docs/78 §5t: 透明・スコープの見え（縁の光の塗り直しの後 = 毎フレーム当て直す）
	TickSlopeStats(DeltaSeconds);
	TickFallLog(DeltaSeconds);
	if (bMe && Cam)
	{
		TickAim(DeltaSeconds);   // 🔴 C-4H: エイムとブーストの画面側（上の L-A の挙動のビットが置いたカメラの相対回転を、エイムの組が 1 以上なら上書きする）
		// 世界の見え（質感の版）は全モード共通。項目ごとに「上書きする / しない」を毎回書く
		const bool bLook = XGearLook::WantsCameraPP();
		Cam->PostProcessBlendWeight = bLook ? 1.f : 0.f;
		if (bLook)
		{
			XGearLook::ApplyCameraPP(Cam->PostProcessSettings, GetWorld());
			// 🔴 段 7（K10 の G 軸）: 終盤・延長・決着で画の色を区切る（見えだけ・盤面は読める範囲）。上の層が毎回書く値に掛ける = 積み上がらない
			float WantG = 0.f, WantE = 0.f;
			if (GXGearCCPhaseGrade != 0 && XGearCCCfg::FxLook() >= 2)
			{
				if (const AXGearCCGameState* Gp = AXGearCCGameState::Get(GetWorld()))
				{
					if (Gp->Phase == EXGearCCPhase::Endgame || Gp->Phase == EXGearCCPhase::Overtime) { WantG = 1.f; }
					else if (Gp->Phase == EXGearCCPhase::Ended) { WantE = 1.f; }
				}
			}
			PhaseGradeG = FMath::FInterpConstantTo(PhaseGradeG, WantG, DeltaSeconds, 1.f / 1.5f);
			PhaseGradeE = FMath::FInterpConstantTo(PhaseGradeE, WantE, DeltaSeconds, 1.f / 1.5f);
			if (GXGearCCPhaseGradeSnap != 0) { PhaseGradeG = WantG; PhaseGradeE = WantE; }   // p183: 撮影のリグ = 即時
			FPostProcessSettings& Ps = Cam->PostProcessSettings;
			if (PhaseGradeG > 0.001f || PhaseGradeE > 0.001f)
			{
				const float Sat = FMath::Lerp(1.f, 1.08f, PhaseGradeG) * FMath::Lerp(1.f, 0.45f, PhaseGradeE);
				const FVector4 S0 = Ps.bOverride_ColorSaturation ? Ps.ColorSaturation : FVector4(1.f, 1.f, 1.f, 1.f);
				Ps.bOverride_ColorSaturation = true;
				Ps.ColorSaturation = FVector4(S0.X * Sat, S0.Y * Sat, S0.Z * Sat, S0.W);
				const float V0 = Ps.bOverride_VignetteIntensity ? Ps.VignetteIntensity : 0.4f;
				Ps.bOverride_VignetteIntensity = true;
				Ps.VignetteIntensity = V0 + 0.15f * PhaseGradeG + 0.25f * PhaseGradeE;
				Ps.bOverride_WhiteTemp = true;
				Ps.WhiteTemp = 6500.f + 600.f * PhaseGradeG;
			}
			else
			{
				Ps.bOverride_WhiteTemp = false;
			}
			const int32 PhaseNow = WantE > 0.5f ? 2 : (WantG > 0.5f ? 1 : 0);
			if (PhaseNow != PhaseGradeLogged)
			{
				PhaseGradeLogged = PhaseNow;
				UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 相の色: %s（xgear.CCPhaseGrade %d・1.5 秒で移る）"), PhaseNow == 2 ? TEXT("決着 = 彩度 ×0.45・周辺減光 +0.25") : (PhaseNow == 1 ? TEXT("終盤 = 少し暖かく・彩度 ×1.08・周辺減光 +0.15") : TEXT("通常")), GXGearCCPhaseGrade);
			}
		}
		LogT -= DeltaSeconds;
		if (LogT <= 0.f)
		{
			LogT = 1.f;
			const FVector2D P = MapXY();
			UE_LOG(LogTemp, Log,
			       TEXT("[CC-PAWN] t=%.1f 位置 (%.1f, %.1f) 向き %.1f° 速さ %.2f m/s（前後 %.2f / 横 %.2f）舵 %.1f°/s 入力 T=%.2f S=%.2f B=%d")
			       TEXT(" ｜ 胴体の相対ヨー %.2f° ｜ 壁 %d 回 ｜ 役割 %s"),
			       GetWorld()->GetTimeSeconds(), P.X, P.Y, MapYawDeg(), SpeedMps(), Move->FwdSpeedMps, Move->SideSpeedMps,
			       Move->YawRateDeg, Move->Throttle, Move->SteerOut, Move->bBrake ? 1 : 0, BodyRelYawDeg(), Move->WallHits,
			       Roles[RoleIdx].Key);
		}
	}
}
