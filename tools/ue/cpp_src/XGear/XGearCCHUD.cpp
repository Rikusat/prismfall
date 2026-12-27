#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"
#include "XGearCCHUD.h"
#include "XGearCCDark.h"   // 🔴 HUD4b 段 G1: 終盤の暗闇の始まり
#include "XGearCCDrone.h"   // 🔴 docs/78 §5z-15: 衛星攻撃の対象（自チームのドローン）
#include "XGearCCVfx.h"   // 段 7: 見通しの物差し（FoeSeen）
#include "XGearCCFx2.h"  // P1 VFX: 合図のフレームの計器（C-360）
#include "XGearCCGameState.h"   // 🔴 段 3: 試合の状態（配られた物）
#include "XGearCCFrameRec.h"    // LOAD1（計器）
#include "XGearCCPreload.h"     // LOAD1 直し 4: 入りの暗い画面
#include "XGearGTProbe.h"
#include "XGearCCBoard.h"          // 🔴 完成フェーズ 段 1 ④-1: 盤面の表（param board_label）
#include "XGearCCCfg.h"            // 🔴 完成フェーズ 段 1 ④-1: 挙動の組・エイム・色の設定
#include "XGearCCExt.h"
#include "GameFramework/PlayerState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTeamState.h"   // 段 4 波 3: 見えている敵の印（味方だけに届く）
#include "XGearCCTuning.h"
#include "XGearShell.h"
#include "XGearCCFlow.h"   // 🔴 段 6: 導線の段
#include "XGearCCMeet.h"   // 🔴 HUD4 段 D: 作戦会議
#include "XGearPlatform.h" // docs/93 P0-3: bot の強さ（設定）
#include "XGearCCSound.h"  // 🔴 段 6: 仮の音
#include "Camera/PlayerCameraManager.h"
#include "XGearCCWall.h"
#include "Components/BoxComponent.h"   // 監査 段 6 b A-1: 船体の箱の高さ
#include "EngineUtils.h"
#include "Misc/ScopeExit.h"
#include "Engine/Canvas.h"
#include "CanvasItem.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Engine/Texture2D.h"   // β P2: 部品のテクスチャ（役の印 = 右クリックの絵）
#include "XGearCCHudPartsGen.h"   // Ric 2026-12-10: 試合中の HUD の部品の数（絵の箱・棒の芯）
#include "RenderCore.h"         // β P2（測り）: GRenderThreadTime（xgear.CCHudSeq の段ごとの平均）
#include "RHI.h"                // β P2（測り）: GGPUFrameTime

using namespace XGearCC;

static int32 GXGearCCHudKillMark = 1;
namespace { bool GKmOn = false; double GKmT0 = 0.0, GKmT1 = 0.0; float GKmKt0 = 0.f, GKmKt1 = 0.f, GKmA1 = 0.f, GKmFlash1 = 0.f; }   // 🔴 HUD4i（計器）: 撃破の印の出た時・消えた時
static FAutoConsoleVariableRef CVarXGearCCHudKillMark(TEXT("xgear.CCHudKillMark"), GXGearCCHudKillMark,
	TEXT("CC 段 7（K10 の B 軸）: 倒した相手の位置に「撃破」の印（UMG の版だけ）。出せたフレームは中央下の板を出さない。1 = 既定 / 0 = 前の板だけ"));
static int32 GXGearCCHudCoreMark = 1;
static FAutoConsoleVariableRef CVarXGearCCHudCoreMark(TEXT("xgear.CCHudCoreMark"), GXGearCCHudCoreMark,
	TEXT("CC p183: コアの方向の印（コアの外に居る間・コアの位置か画面の端に小さい菱形と距離・UMG の版だけ）。1 = 既定 / 0 = 前の形"));
static int32 GXGearCCHudKillMarkAny = 0;
static FAutoConsoleVariableRef CVarXGearCCHudKillMarkAny(TEXT("xgear.CCHudKillMarkAny"), GXGearCCHudKillMarkAny,
	TEXT("CC の試し（監査 段 7 b D-2）: 1 = 味方の撃破も『撃破の印』の決めに入れる（見通しの無い敵の撃破が画面の内で起きる場面を作る = 見通しの門の証人）/ 0 = 既定 = 自分の撃破だけ"), ECVF_Cheat);
static int32 GXGearCCHudKillMarkLos = 1;
static FAutoConsoleVariableRef CVarXGearCCHudKillMarkLos(TEXT("xgear.CCHudKillMarkLos"), GXGearCCHudKillMarkLos,
	TEXT("CC 段 7（Ric の判定 §5m-4）: 撃破の印を相手の位置に出すのは見通しのある時だけ。1 = 既定 / 0 = 見通しを見ない（陰性対照）"), ECVF_Cheat);
static int32 GXGearCCHudLosHi = 1;
static FAutoConsoleVariableRef CVarXGearCCHudLosHi(TEXT("xgear.CCHudLosHi"), GXGearCCHudLosHi,
	TEXT("CC: 敵の印の見通しの 2 本目（新しい見えだけ）: 1 = 既定 = 船体の箱の中の点（中心・上端の少し下）/ 2 = 前の作り = 機体の +2.0 m の空中（監査 段 6 b A-1 の陰性対照）/ 0 = 低い点だけ"), ECVF_Cheat);
// ════ 🔴 Ric 2026-12-10（docs/94 §2.12）: 試合中の HUD の部品 = クロスヘア（自分のロール）と敵の印（相手のロール）+ 体力の棒 ════
static int32 GXGearCCHudMatchParts = 1;
static FAutoConsoleVariableRef CVarXGearCCHudMatchParts(TEXT("xgear.CCHudMatchParts"), GXGearCCHudMatchParts,
	TEXT("CC Ric 2026-12-10: 1 = 照準と敵の印を部品の絵で描く（既定・照準 = 自分のロールの形 / 敵の印 = 相手のロールの印 + 体力の棒）/ 0 = 前の線の形"));
static int32 GXGearCCHudTeamArt = 0;
static FAutoConsoleVariableRef CVarXGearCCHudTeamArt(TEXT("xgear.CCHudTeamArt"), GXGearCCHudTeamArt,
	TEXT("CC Ric 2026-12-10: 部品の色の決め方。0 = 画面の色の決まりに合わせる（既定・自分のチーム = 青の絵・相手 = 赤の絵 = 機体の光・括弧と同じ色）/ 1 = 相対色の絵（自分 = 青の絵・相手 = 赤の絵）/ 2 = 確かめの口 = 絵だけ逆（自分 = 赤の絵・相手 = 青の絵）"), ECVF_Cheat);
static float GXGearCCHudXhairK = 1.f;
static FAutoConsoleVariableRef CVarXGearCCHudXhairK(TEXT("xgear.CCHudXhairK"), GXGearCCHudXhairK, TEXT("CC Ric 2026-12-10: 部品の照準の大きさの倍率（既定 1.0 = 板の一辺が画面の高さの 0.105）"));
static float GXGearCCHudMarkK = 1.f;
static FAutoConsoleVariableRef CVarXGearCCHudMarkK(TEXT("xgear.CCHudMarkK"), GXGearCCHudMarkK, TEXT("CC Ric 2026-12-10: 部品の敵の印の大きさの倍率（既定 1.0 = 絵の幅が画面の高さの 0.080〔40 m の内〕〜 0.050〔遠く〕）"));
static float GXGearCCHudPartShadow = 0.80f;
static FAutoConsoleVariableRef CVarXGearCCHudPartShadow(TEXT("xgear.CCHudPartShadow"), GXGearCCHudPartShadow, TEXT("CC Ric 2026-12-10: 部品の照準と敵の印の暗い下敷き（同じ絵を暗い一色で少し大きく先に描く = 明るい床の上で沈まない）の濃さ。既定 0.80・0 = 下敷きなし"));
static int32 GXGearCCHudMatchN[4] = { 0, 0, 0, 0 };   // 記録: 部品の照準を描いたフレーム・部品の敵の印・部品の体力の棒・前の線の形の敵の印
static double GXGearCCHudMatchSec = 0.0;   // 記録（網の監査 h1 指摘 6）: 部品を Canvas へ渡す呼びに掛かった時間の和（ゲームスレッド・秒）
// 色の番号（0 = 青の絵 / 1 = 赤の絵）
static int32 XGearCCHudArtCol(int32 Team, int32 LocalTeam)
{
	if (GXGearCCHudTeamArt == 1) { return (Team == LocalTeam) ? 0 : 1; }   // 相対色の絵（自分 = 青の絵・相手 = 赤の絵）= 網の監査 c1 軽い 6: 前の「A = 青の絵」の決め打ちをやめた
	const int32 Rel = XGearCCCfg::TeamIsBlue(Team, LocalTeam) ? 0 : 1;   // 🔴 docs/100 §7.1: 画面の色の決まり（既定 = 実際のチームの色 = 青のチームなら青の絵 / 相対色の口 = 自分のチーム = 青）
	return (GXGearCCHudTeamArt == 2) ? (1 - Rel) : Rel;          // 2 = 絵だけ逆（確かめの口 = 自分が赤チームの時の絵）
}
// 🔴 tune6 段 4a（Ric 2026-12-11・docs/94 §2.14）: 照準と印 v5 を使うか = HUD3 で描くフレーム + v5 の絵が在る（1 回だけ調べる・資産は世界をまたいで同じ）
static bool XGearCCHudV5()
{
	static int32 Has = -1;
	if (Has < 0)
	{
		Has = (UXGearCCHudWidget::PartTex(FName(TEXT("H5X_blue_assault"))) && UXGearCCHudWidget::PartTex(FName(TEXT("H5M_blue_assault"))) && UXGearCCHudWidget::PartTex(FName(TEXT("H5B_blue")))) ? 1 : 0;
		if (Has == 0) { UE_LOG(LogTemp, Error, TEXT("[CC-HUD] 🔴 照準と印 v5 の絵が無い（T_CC_H5X_ / H5M_ / H5B_ = tools/ue/25_import_cc_ui_parts.py が取り込む）→ v2 の絵で描く")); }
	}
	return Has == 1 && XGearCCCfg::Hud3Live();
}
// 印の絵の箱・棒の芯の箱（板の画素）= 版ごとの測りの数
static const float* XGearCCHudMBox(int32 Ci, int32 Ri) { return XGearCCHudV5() ? XGearCCHudPartsGen::H5M_Box[Ci][Ri] : XGearCCHudPartsGen::HM_Box[Ci][Ri]; }
extern int32 GXGearCCShieldHud;   // RI1 段 3（XGearCCHUDLook.cpp）
static const float* XGearCCHudBCore(int32 Ci) { return XGearCCHudV5() ? XGearCCHudPartsGen::H5B_Core[Ci] : XGearCCHudPartsGen::HB_Core[Ci]; }
// 部品の絵（Kind 0 = 照準 HX / 1 = 敵の印 HM / 2 = 体力の棒 HB〔Role は見ない〕）。無い = 🔴 を 1 回出して nullptr（呼ぶ側は前の線の形で描く）
static UTexture2D* XGearCCHudMatchTex(int32 Kind, int32 Col, int32 Role)
{
	// 🔴 tune6 段 4a（Ric 2026-12-11）: HUD3 の間は v5 の絵（T_CC_H5X_ / H5M_ / H5B_）。前の HUD（xgear.CCHud3 0）・v5 が無い = v2 の絵
	static UTexture2D* Tex[2][3][2][5] = {};
	static bool bTried[2][3][2][5] = {};
	static bool bSaid = false;
	static const TCHAR* const PreV[2][3] = { { TEXT("HX"), TEXT("HM"), TEXT("HB") }, { TEXT("H5X"), TEXT("H5M"), TEXT("H5B") } };
	const int32 V = XGearCCHudV5() ? 1 : 0;
	const TCHAR* const* Pre = PreV[V];
	static const TCHAR* const RoleKey[5] = { TEXT("assault"), TEXT("defender"), TEXT("support"), TEXT("operator"), TEXT("jammer") };   // XGearCC::Roles の順
	const int32 K = FMath::Clamp(Kind, 0, 2), C = FMath::Clamp(Col, 0, 1), R = (K == 2) ? 0 : FMath::Clamp(Role, 0, 4);
	if (!bTried[V][K][C][R])
	{
		bTried[V][K][C][R] = true;
		const FString Nm = (K == 2) ? FString::Printf(TEXT("%s_%s"), Pre[K], C == 0 ? TEXT("blue") : TEXT("red")) : FString::Printf(TEXT("%s_%s_%s"), Pre[K], C == 0 ? TEXT("blue") : TEXT("red"), RoleKey[R]);
		Tex[V][K][C][R] = UXGearCCHudWidget::PartTex(FName(*Nm));
		if (!Tex[V][K][C][R] && !bSaid) { bSaid = true; UE_LOG(LogTemp, Error, TEXT("[CC-HUD] 🔴 試合中の HUD の部品が無い: T_CC_%s（tools/ue/25_import_cc_ui_parts.py が取り込む）→ この所は前の線の形で描く"), *Nm); }
	}
	return Tex[V][K][C][R];
}
static void XGearCCHudTexTile(UCanvas* C, UTexture2D* Tx, float X, float Y, float Wd, float Ht, float U0, float V0, float U1, float V1, const FLinearColor& Col)
{
	if (!C || !Tx || !Tx->GetResource() || Wd <= 0.f || Ht <= 0.f) { return; }
	const double T0 = FPlatformTime::Seconds();
	FCanvasTileItem Ti(FVector2D(X, Y), Tx->GetResource(), FVector2D(Wd, Ht), FVector2D(U0, V0), FVector2D(U1, V1), Col);
	Ti.BlendMode = SE_BLEND_Translucent;
	C->DrawItem(Ti);
	GXGearCCHudMatchSec += FPlatformTime::Seconds() - T0;
}
// 影つき（Ric 2026-12-10・1 回目の枚の直し）: 同じ絵を暗い一色で Grow 画素ずつ外へ広げて先に描く → 絵を描く
static void XGearCCHudTexTileSh(UCanvas* C, UTexture2D* Tx, float X, float Y, float Wd, float Ht, float U0, float V0, float U1, float V1, const FLinearColor& Col, float Grow)
{
	const float Ka = FMath::Clamp(GXGearCCHudPartShadow, 0.f, 1.f) * Col.A;
	if (Ka > 0.01f && Wd > 0.f && Ht > 0.f)
	{
		const FLinearColor Sc(0.f, 0.f, 0.03f, Ka);
		XGearCCHudTexTile(C, Tx, X - Grow, Y - Grow, Wd + Grow * 2.f, Ht + Grow * 2.f, U0, V0, U1, V1, Sc);
		XGearCCHudTexTile(C, Tx, X, Y + FMath::Max(1.f, Grow * 0.5f), Wd, Ht, U0, V0, U1, V1, Sc);   // 少し下へずらしたもう 1 枚 = 線の芯の下にも暗さが入る
	}
	XGearCCHudTexTile(C, Tx, X, Y, Wd, Ht, U0, V0, U1, V1, Col);
}
// 🔴 Ric 2026-12-10 20:05（追記 2）: 部品の印の名前（自分のパネル・キルログ = XGearCCHUDLook.cpp が描く）。チームが分からない（−1）・部品が無い・口 0 = NAME_None
FName AXGearCCHUD::HudMarkPart(int32 Team, int32 LocalTeam, int32 Role)
{
	if (GXGearCCHudMatchParts == 0 || Team < 0 || Role < 0) { return NAME_None; }
	static const FName Nm[2][5] = {
		{ FName(TEXT("HM_blue_assault")), FName(TEXT("HM_blue_defender")), FName(TEXT("HM_blue_support")), FName(TEXT("HM_blue_operator")), FName(TEXT("HM_blue_jammer")) },
		{ FName(TEXT("HM_red_assault")), FName(TEXT("HM_red_defender")), FName(TEXT("HM_red_support")), FName(TEXT("HM_red_operator")), FName(TEXT("HM_red_jammer")) } };
	static const FName Nm5[2][5] = {
		{ FName(TEXT("H5M_blue_assault")), FName(TEXT("H5M_blue_defender")), FName(TEXT("H5M_blue_support")), FName(TEXT("H5M_blue_operator")), FName(TEXT("H5M_blue_jammer")) },
		{ FName(TEXT("H5M_red_assault")), FName(TEXT("H5M_red_defender")), FName(TEXT("H5M_red_support")), FName(TEXT("H5M_red_operator")), FName(TEXT("H5M_red_jammer")) } };
	const int32 C = XGearCCHudArtCol(Team, LocalTeam), R = FMath::Clamp(Role, 0, 4);
	return XGearCCHudMatchTex(1, C, R) ? (XGearCCHudV5() ? Nm5[C][R] : Nm[C][R]) : NAME_None;
}
int32 GXGearCCHudNoSigN = 0;   // 🔴 RI1 段 5b A-4: 計器 = 衛星攻撃の枠を「NO SIGNAL」で描いた回り（手元）
// 🔴 docs/78 §5z-15: 衛星攻撃の対象が在るか（手元で分かる物だけ = 味方に届いている印・自チームのドローン）。決めるのはサーバー
bool XGearCCHudBarrageTarget(const UWorld* W, int32 Team, float Now)
{
	// 🔴 RI1 段 5a 監査 1 巡目 後で 1: ノイズの中 = 印が読めない = 「対象なし」と言わない（枠の「—」も拒否の音も出さない）。サーバーはノイズを見ずに決める = 印が在れば撃つ。前 = 印を「無い」と読んで「—」を出した（読めないのに「無い」と言う形）
	if (XGearCCJam::Local()) { return true; }
	if (const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(W, Team))
	{
		for (const FXGearCCMark& M : XGearCCJam::Marks(Ts)) { if (M.Target && !M.Target->bDead && Now < M.EndTime) { return true; } }
	}
	for (TActorIterator<AXGearCCDrone> It(W); It; ++It) { if (int32(It->Team) == Team) { return true; } }
	return false;
}
static int32 GXGearCCHudAllyHP = 1;
static FAutoConsoleVariableRef CVarXGearCCHudAllyHP(TEXT("xgear.CCHudAllyHP"), GXGearCCHudAllyHP,
	TEXT("CC docs/78 §5z-15（Ric 2026-12-07）: 味方の体力の棒を機体の上の札の所に出す。1 = 既定 = サポートに乗っている人にだけ / 2 = 全員 / 0 = 出さない（前の見え）。60 m の内は壁越しでも棒だけ出す。読む値 = 味方だけに届いている体力（TeamState::AllyHP）"));
static int32 GXGearCCHudAllyHPN = 0;   // 計器: 描いた棒の延べの数
static int32 GXGearCCHudAllyLook = 1;
static FAutoConsoleVariableRef CVarXGearCCHudAllyLook(TEXT("xgear.CCHudAllyLook"), GXGearCCHudAllyLook,
	TEXT("CC p228（Ric 2026-11-23・docs/78 §5p-3）: 味方の名札の見え。1 = 既定 = 見えている間は役の字と名前だけ（菱形・四角い囲い・HP の棒なし）・壁越しは HUD に何も描かない（機体の影 = xgear.CCAllySil）/ 0 = 前の見え。UMG の版（xgear.CCHudLook 2）だけ"));
static int32 GXGearCCHud = 1;
static FAutoConsoleVariableRef CVarXGearCCHud(TEXT("xgear.CCHud"), GXGearCCHud,
	TEXT("CC: 確認部屋のキー案内と自機の計器（1 = 既定 / 0 = 描かない = 撮影用）"));

// 🔴 β P2（測り）: 見えを実秒で切り替える（[PERFW2] の 30 秒窓と同じ刻み = 同じランの A-B-A）。例 "2:3:2:3"。既定 空 = 切り替えない
static FString GXGearCCHudSeq;
static FAutoConsoleVariableRef CVarXGearCCHudSeq(TEXT("xgear.CCHudSeq"), GXGearCCHudSeq,
	TEXT("CC β P2（測り）: xgear.CCHudLook を実秒で順に切り替える（例 2:3:2:3・1 段 = xgear.CCHudSeqSec 秒）。既定 空"), ECVF_Cheat);
static float GXGearCCHudSeqSec = 30.f;
static FAutoConsoleVariableRef CVarXGearCCHudSeqSec(TEXT("xgear.CCHudSeqSec"), GXGearCCHudSeqSec, TEXT("CC β P2（測り）: xgear.CCHudSeq の 1 段の実秒（既定 30 = [PERFW2] の 1 窓）"), ECVF_Cheat);
// 🔴 docs/78 §5t（測り）: xgear.CCHudSeq が切り替える cvar（既定 = xgear.CCHudLook = 見え）。例 xgear.CC5t = 右クリック・ジャマー・進む壁の重さを同じランの A-B-A で
static FString GXGearCCHudSeqVar = TEXT("xgear.CCHudLook");
static FAutoConsoleVariableRef CVarXGearCCHudSeqVar(TEXT("xgear.CCHudSeqVar"), GXGearCCHudSeqVar,
	TEXT("CC §5t（測り）: xgear.CCHudSeq が切り替える cvar の名前（既定 xgear.CCHudLook。例 xgear.CC5t = 15:0:15:0 で §5t の重さ / + で並べると同時に = xgear.CCHudFontSet+xgear.CCHudGlassIn と 1|0.40:7|0.70）"), ECVF_Cheat);

void AXGearCCHUD::DrawHUD()
{
	XGearCCFrameRec::FScope RecSc(TEXT("hud_draw"));   // LOAD1（計器 2・製品の版でも動く・計器が切 = 何もしない）
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_HUD_DrawHUD);
	XGEAR_GT_SCOPE("CCHUD.DrawHUD");
	Super::DrawHUD();
	XGearCCFlow::TickMenuFps(GetWorld());   // 🔴 docs/78 §5z-29 段 2: 試合の外の画面だけ fps の上限（手元だけ）
	XGearCCCfg::SyncBlueTeam(GetWorld());   // 🔴 docs/100 §7.1: 青のチームの番号（サーバーが配る）を写す
	XGearCCClockTick(GetWorld(), 1);   // 🔴 HUD4h（計器・製品では無い・既定は何もしない）
	XGearCCEntry::NoteHudDraw();        // 🔴 LOAD1 直し 4: 入りの暗い画面が明ける条件（HUD が描いた回数）
	if (!GXGearCCHudSeq.IsEmpty())
	{
		static double SeqT0 = -1.0; static int32 SeqIdx = -1;
		// 段ごとの平均（段の頭の 3 秒は捨てる = 切り替えの直後の読み込みを混ぜない）。[CC-HUD-SEQ-MS] = 1 段 1 行
		static double AccSec = 0.0, AccGame = 0.0, AccRender = 0.0, AccGpu = 0.0; static int32 AccN = 0, AccH33 = 0; static double StepT0 = 0.0;
		const double NowS = FPlatformTime::Seconds();
		if (SeqT0 < 0.0) { SeqT0 = NowS; StepT0 = NowS; }
		if (NowS - StepT0 >= 3.0 && GetWorld())
		{
			const float Dt = GetWorld()->GetDeltaSeconds();
			AccSec += Dt; ++AccN; AccH33 += (Dt > 0.0333f) ? 1 : 0;
			AccGame += FPlatformTime::ToMilliseconds(GGameThreadTime); AccRender += FPlatformTime::ToMilliseconds(GRenderThreadTime); AccGpu += FPlatformTime::ToMilliseconds(GGPUFrameTime);
		}
		TArray<FString> Vals;
		GXGearCCHudSeq.Replace(TEXT("\""), TEXT("")).ParseIntoArray(Vals, TEXT(":"), true);
		const int32 Idx = FMath::Min(int32((FPlatformTime::Seconds() - SeqT0) / FMath::Max(1.0, double(GXGearCCHudSeqSec))), Vals.Num() - 1);
		if (Idx != SeqIdx && Vals.IsValidIndex(Idx))
		{
			if (SeqIdx >= 0 && AccN > 0 && Vals.IsValidIndex(SeqIdx))
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-SEQ-MS] 段 %d 見え %s ｜ フレーム %d・%.2f 秒 ｜ frame_ms %.3f・game_ms %.3f・render_ms %.3f・gpu_ms %.3f ｜ 33 ms 超 %d ｜ ガラスの板 %d・ぼかし %d"),
				       SeqIdx, *Vals[SeqIdx], AccN, AccSec, AccSec / AccN * 1000.0, AccGame / AccN, AccRender / AccN, AccGpu / AccN, AccH33, HudW ? HudW->NumGlass() : -1, HudW ? HudW->NumBlur() : -1);
			}
			AccSec = AccGame = AccRender = AccGpu = 0.0; AccN = AccH33 = 0; StepT0 = NowS;
			SeqIdx = Idx;
			if (GXGearCCHudSeqVar != TEXT("xgear.CCHudLook"))   // 🔴 §5t（測り）: 見え以外の cvar を切り替える
			{
				// 🔴 2026-11-25: cvar を + で並べて同時に（値は | で並べる）= 例 xgear.CCHudFontSet+xgear.CCHudGlassIn と 1|0.40:7|0.70（文字のまま置く = 小数も効く）
				//    🔴 区切りは + （, は起動の命令 -ExecCmds の区切りと同じ = 命令が 2 つに割れる）。コンソールから打つときの , も受ける
				TArray<FString> Names, Vs;
				GXGearCCHudSeqVar.Replace(TEXT(","), TEXT("+")).ParseIntoArray(Names, TEXT("+"), true);
				Vals[Idx].ParseIntoArray(Vs, TEXT("|"), true);
				FString Miss;
				for (int32 n = 0; n < Names.Num(); ++n)
				{
					IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(*Names[n].TrimStartAndEnd());
					if (Cv && Vs.IsValidIndex(n)) { Cv->Set(*Vs[n], ECVF_SetByConsole); } else { Miss += Names[n] + TEXT(" "); }
				}
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-SEQ] 実秒 %.1f → %s %s（段 %d）%s"), FPlatformTime::Seconds() - SeqT0, *GXGearCCHudSeqVar, *Vals[Idx], Idx,
				       Miss.IsEmpty() ? TEXT("") : *FString::Printf(TEXT(" 🔴 無い・値が足りない cvar: %s"), *Miss));
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-SEQ-RT] 段 %d ｜ HUD の時計 %.3f 秒（xgear.CCHudStamp の枚と同じ時計）"), Idx, GetWorld() ? double(GetWorld()->GetRealTimeSeconds()) : -1.0);   // 🔴 HUD4b 段 G 直し 10（計器）
			}
			else
			{
			// 🔴 β P2（§5u-1 ぼかしの重さ）: 「4b0」= 見え 4 でぼかさない / 「4」= ぼかす（既定）
			FString Lk = Vals[Idx], Bl = TEXT("1");
			int32 Bi = INDEX_NONE;
			if (Lk.FindChar(TEXT('b'), Bi)) { Bl = Lk.Mid(Bi + 1); Lk = Lk.Left(Bi); }
			if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCHudLook"))) { Cv->Set(FCString::Atoi(*Lk), ECVF_SetByConsole); }
			if (IConsoleVariable* Cb = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCHudBlur"))) { Cb->Set(FCString::Atoi(*Bl), ECVF_SetByConsole); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-SEQ] 実秒 %.1f → xgear.CCHudLook %s（段 %d）"), FPlatformTime::Seconds() - SeqT0, *Vals[Idx], Idx);
			}
		}
	}
	bLookFrameOpen = false;
	ON_SCOPE_EXIT { LookFrameEnd(); };   // 🔴 段 6 b: どの出口でも描く一覧を閉じる（開いていなければ UMG のウィジェットを空にする）
	if (GXGearCCHud == 0 || !Canvas || !GEngine)
	{
		return;
	}
	// 🔴 完成フェーズ 段 1 ④-1: GameMode（クライアントには無い）を読まない = 盤面の表は Board・設定は Cfg・自機は HUD の持ち主の機体
	const UXGearCCBoard* CCB = UXGearCCBoard::Get(GetWorld());
	AXGearCCPawn* Me = Cast<AXGearCCPawn>(GetOwningPawn());
	if (XGearCCFrameRec::On())
	{
		// 🔴 LOAD1（計器）: HUD の最初の描き・自機を動かせる最初のフレーム
		const bool bCl = GetNetMode() == NM_Client;
		XGearCCFrameRec::Mark(bCl ? TEXT("hud_first_client") : TEXT("hud_first_local"));
		if (Me && !Me->bDead && Me->Move && !Me->Move->bFrozen) { XGearCCFrameRec::Mark(bCl ? TEXT("can_move_client") : TEXT("can_move_local")); }
	}
	if (!CCB || !Me)
	{
		return;
	}
	// シェルが居るなら確認部屋のときだけ描く（選択画面の上に重ねない）
	for (TActorIterator<AXGearShell> It(GetWorld()); It; ++It)
	{
		if (!It->IsPracticeLive() && !It->IsMatchLive()) { return; }
		break;
	}
	ON_SCOPE_EXIT { DrawFlowOverlay(Me); };   // 🔴 段 6: 導線の画面はいちばん上（途中の return でも描く）
	// 🔴 段 6 b: UMG の版 = この後の新しい見えの描きは一覧へ。
	// 🔴 Ric 2026-11-24: ロール選択の間は機体の HP がまだ 0（役が決まる前）= それでも一覧を開く（導線の画面をガラスの板で描く = DrawFlowOverlay が一覧をこの画面だけにする）
	const bool bFlowGlass = XGearCCFlow::IsMenu();   // 2026-11-24: タイトル・試合の用意・設定も
	LookFrameBegin(XGearCCCfg::HudLook() >= 2 && (Me->MaxHP > 0.f || bFlowGlass));
	if (DrawH4Victory(Me, AXGearCCGameState::Get(GetWorld())))   // 🔴 HUD4b 段 G 直し 14: 演出の間も音の毎フレームの処理は回す（前 = 止まった = 勝利の声と試合の終わりの数の記録が出なかった = 入口のゲートの 1 行が落ちた）
	{
		bLookHitAtTarget = false;
		{ const uint64 SndC0 = FPlatformTime::Cycles64(); TickSounds(Me); XGearCCSound::NoteFrameCost(FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - SndC0)); }
		return;
	}   // 🔴 HUD4b 段 G3: 勝利の演出の間 = ほかの HUD は描かない（導線の画面 = 出口で描く）
	if (XGearCCCfg::Hud4Live() && Me->MaxHP > 0.f && XGearCCCfg::HudLook() != 0)   // 🔴 HUD4 段 C: リスポーン待ちの下地 = 残す HUD（撃破の札 = DrawMatchExtras・上の得点・味方の列・ストア）より先に上の層へ
	{
		if (const AXGearCCGameState* GSr = AXGearCCGameState::Get(GetWorld())) { DrawH4Respawn(Me, GSr); }
	}
	bLookHitAtTarget = false;
	{ const uint64 SndC0 = FPlatformTime::Cycles64(); TickSounds(Me); XGearCCSound::NoteFrameCost(FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - SndC0)); }   // 🔴 段 6: 仮の音（docs/89 §9）/ 🔴 tune5: 音の処理の重さ（手元のゲームスレッド = [CC-SOUND-COST]）
	DrawMatchExtras(Me);   // 🔴 段 6 ③
	ON_SCOPE_EXIT { DrawTabBoard(Me); };   // 🔴 §5k-3: Tab の得点表（導線の画面の下・ほかの HUD の上）
	UFont* F = XGearCCCfg::HudFont();   // 🔴 段 6: 書体を明示（日本語 = DroidSansFallback か置き場の書体）
	const float H = Canvas->ClipY, W = Canvas->ClipX;
	const bool bV2 = XGearCCCfg::HudLook() != 0 && Me->MaxHP > 0.f;   // 🔴 段 6 b: 試合の HUD の見え（0 = 前の見え）
	// 🔴 段 3: 試合の最小の表示（上の中央）= 配られた試合の状態（GameState）と自機の HP だけを読む。形は段 6 で作り直す
	if (const AXGearCCGameState* GSm = AXGearCCGameState::Get(GetWorld()))
	{
		if (Me->MaxHP > 0.f)
		{
			const float ScM = FMath::Max(1.f, H / 720.f) * 1.4f;
			auto Mid = [&](float YK, const FString& S, const FLinearColor& C)
			{
				double TW = 0.0, TH = 0.0;
				Canvas->StrLen(F, S, TW, TH);
				FCanvasTextItem T(FVector2D(W * 0.5f - float(TW) * ScM * 0.5f, H * YK), FText::FromString(S), F, C);
				T.Scale = FVector2D(ScM, ScM);
				T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
				Canvas->DrawItem(T);
			};
			const int32 Mine = Me->Team, Theirs = 1 - Me->Team;
			const float Rem = (GSm->MatchStartTime >= 0.f) ? GSm->Remaining() : GSm->MatchLengthSec;
			const TCHAR* Ph = GSm->Phase == EXGearCCPhase::PreMatch ? TEXT("出撃の準備") : (GSm->Phase == EXGearCCPhase::Endgame ? TEXT("終盤") : (GSm->Phase == EXGearCCPhase::Overtime ? TEXT("延長") :
			                  (GSm->Phase == EXGearCCPhase::Ended ? (GSm->Winner == Mine ? TEXT("勝ち") : (GSm->Winner == Theirs ? TEXT("負け") : TEXT("引き分け"))) : TEXT(""))));
			if (bV2) { DrawLookTop(Me, GSm); }
			if (!bV2) Mid(0.02f, FString::Printf(TEXT("味方 %d   %d:%02d   %d 相手   %s"), FMath::FloorToInt(GSm->Score(Mine)), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60,
			                           FMath::FloorToInt(GSm->Score(Theirs)), Ph), FLinearColor::White);
			const FString CoreS = GSm->bCoreContested ? FString(TEXT("コア: 争奪")) :
				(GSm->CoreCapTeam >= 0 ? FString::Printf(TEXT("コア: %s が制圧中 %d%%"), GSm->CoreCapTeam == Mine ? TEXT("味方") : TEXT("相手"), FMath::RoundToInt(GSm->CoreProgress * 100.f)) :
				 (GSm->CoreOwner < 0 ? FString(TEXT("コア: 中立")) : FString::Printf(TEXT("コア: %s が保持"), GSm->CoreOwner == Mine ? TEXT("味方") : TEXT("相手"))));
			if (!bV2) Mid(0.055f, CoreS, GSm->bCoreContested ? FLinearColor(1.f, 0.85f, 0.3f) : FLinearColor(0.85f, 0.9f, 1.f));
			// ---- 🔴 段 6（docs/89 §7.1 上中央）: サブ拠点 2 つ・終盤まで ----
			{
				auto SubS = [&](int8 O, int8 Cap, float Pg)
				{
					if (O == Mine) { return FString(TEXT("味方")); }
					if (O == Theirs) { return FString(TEXT("相手")); }
					return Cap >= 0 ? FString::Printf(TEXT("%s %d%%"), Cap == Mine ? TEXT("味方") : TEXT("相手"), FMath::RoundToInt(Pg * 100.f)) : FString(TEXT("中立"));
				};
				const float ToEnd = GSm->EndgameAtSec - GSm->Elapsed();
				const FString EndS = (GSm->MatchStartTime >= 0.f && ToEnd > 0.f) ? FString::Printf(TEXT(" ・ 終盤まで %d:%02d"), FMath::FloorToInt(ToEnd) / 60, FMath::FloorToInt(ToEnd) % 60) : FString();
				if (!bV2) Mid(0.088f, FString::Printf(TEXT("サブ 1: %s ・ サブ 2: %s%s"), *SubS(GSm->SubOwner0, GSm->SubCapTeam0, GSm->SubProgress0), *SubS(GSm->SubOwner1, GSm->SubCapTeam1, GSm->SubProgress1), *EndS),
				    FLinearColor(0.8f, 0.85f, 0.95f));
			}
			// ---- 🔴 段 6（docs/89 §7.2・17 項の 17）: 中央上の知らせの行（2.5 秒ずつ順に）= 変わり目を手元で拾う。機械の読み = [CC-EVENT] ----
			{
				auto Push = [&](const FString& Sx, int32 Kd, int32 Va, int32 Vb)
				{
					EventQ.Add(TPair<FString, float>(Sx, 2.5f));
					EventK.Add(FIntVector(Kd, Va, Vb));   // 🔴 β P2（§5u-3）: 見え 4 は種類から印で描く（字と [CC-EVENT] の行は前のまま）
					UE_LOG(LogTemp, Warning, TEXT("[CC-EVENT] t=%.2f %s"), GSm->Elapsed(), *Sx);
				};
				if (GSm->MatchStartTime >= 0.f)
				{
					if (SeenCoreOwner != -2 && GSm->CoreOwner != SeenCoreOwner)
					{
						Push(GSm->CoreOwner < 0 ? FString(TEXT("コアが中立に戻った")) : (GSm->CoreOwner == Mine ? FString(TEXT("コアを取った")) : FString(TEXT("コアを取られた"))), 1, GSm->CoreOwner, 0);
					}
					SeenCoreOwner = GSm->CoreOwner;
					const int8 SubNow[2] = { GSm->SubOwner0, GSm->SubOwner1 };
					for (int32 k = 0; k < 2; ++k)
					{
						if (SeenSub[k] != -2 && SubNow[k] != SeenSub[k] && SubNow[k] >= 0)
						{
							Push(FString::Printf(TEXT("サブ拠点 %d を%s"), k + 1, SubNow[k] == Mine ? TEXT("取った") : TEXT("取られた")), 2, k, SubNow[k]);
						}
						SeenSub[k] = SubNow[k];
					}
					if (!bSeenBridgeWarn && GSm->Elapsed() >= GSm->EndgameAtSec - 20.f && GSm->Elapsed() < GSm->EndgameAtSec && GSm->Phase != EXGearCCPhase::Ended)
					{
						bSeenBridgeWarn = true;
						Push(TEXT("終盤まで 20 秒 — 可動橋が倒れる（床の印の内から離れて）"), 3, 20, 0);
					}
					if (SeenPhase != 255 && uint8(GSm->Phase) != SeenPhase)
					{
						if (GSm->Phase == EXGearCCPhase::Endgame) { Push(TEXT("終盤 — 橋 → 落とし口 → コアの内部へ降りられる"), 4, 0, 0); }
						if (GSm->Phase == EXGearCCPhase::Overtime) { Push(TEXT("延長"), 5, 0, 0); }
					}
					SeenPhase = uint8(GSm->Phase);
					if (!bSeenBridge && GSm->BridgeFallTime >= 0.f)
					{
						bSeenBridge = true;
						Push(TEXT("可動橋が倒れる — 下に居ると外へ押し出される"), 6, 0, 0);
					}
					for (int32 t = 0; t < 2; ++t)
					{
						if (!bSeen100[t] && GSm->TargetScore > 100.f && GSm->Score(t) >= GSm->TargetScore - 100.f)
						{
							bSeen100[t] = true;
							Push(t == Mine ? FString(TEXT("味方 あと 100 P")) : FString(TEXT("相手 あと 100 P")), 7, t, 0);
						}
					}
				}
				if (EventQ.Num() > 0)
				{
					EventQ[0].Value -= GetWorld()->GetDeltaSeconds();
					if (EventQ[0].Value <= 0.f) { EventQ.RemoveAt(0); if (EventK.Num() > 0) { EventK.RemoveAt(0); } }
					else if (bV2 && LookIsGlass() && EventK.Num() == EventQ.Num()) { DrawGlassEvent(EventK[0].X, EventK[0].Y, EventK[0].Z, FMath::Clamp(EventQ[0].Value / 0.4f, 0.f, 1.f), Mine); }   // 🔴 §5u-3: 印で
					else if (bV2) { DrawLookEvent(EventQ[0].Key, FMath::Clamp(EventQ[0].Value / 0.4f, 0.f, 1.f)); }
					else { Mid(0.125f, EventQ[0].Key, FLinearColor(1.f, 0.92f, 0.6f, FMath::Clamp(EventQ[0].Value / 0.4f, 0.f, 1.f))); }
				}
			}
			// ==== 🔴 段 6（docs/89 §7.1）: 左上 = 味方 3 機 / 左下 = 自機 / 下中央 = スキル 3 枠。見た目（大きさ・色・並び）は後で決める ====
			const float ScL = FMath::Max(1.f, H / 720.f) * 1.1f;
			auto Left = [&](float X, float Y, const FString& S, const FLinearColor& C, float K)
			{
				FCanvasTextItem T(FVector2D(X, Y), FText::FromString(S), F, C);
				T.Scale = FVector2D(ScL * K, ScL * K);
				T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
				Canvas->DrawItem(T);
			};
			auto Bar = [&](float X, float Y, float Bw, float Bh, float Frac, const FLinearColor& C)
			{
				FCanvasTileItem Bg(FVector2D(X, Y), FVector2D(Bw, Bh), FLinearColor(0.12f, 0.13f, 0.16f, 0.85f));
				Bg.BlendMode = SE_BLEND_Translucent;
				Canvas->DrawItem(Bg);
				FCanvasTileItem Fg(FVector2D(X, Y), FVector2D(Bw * FMath::Clamp(Frac, 0.f, 1.f), Bh), C);
				Fg.BlendMode = SE_BLEND_Translucent;
				Canvas->DrawItem(Fg);
			};
			// 左上: 味方 3 機（HP = 味方だけに届く AllyHP）
			if (bV2) { DrawLookSelf(Me, GSm); }
			if (!bV2)
			{
				const AXGearCCTeamState* MyTs = nullptr;
				for (TActorIterator<AXGearCCTeamState> It(GetWorld()); It; ++It) { if (It->Team == Mine) { MyTs = *It; } }
				TArray<AXGearCCPawn*> Al;
				for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(MyTs && MyTs->Decoys.Contains(*It)) && It->MaxHP > 0.f) { Al.Add(*It); } }   // 🔴 監査 段 6 C-3: 分身は味方だけの器で見分ける
				Al.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.NameTag < B.NameTag; });
				for (int32 i = 0; i < Al.Num(); ++i)
				{
					const AXGearCCPawn* A = Al[i];
					int32 Hp = -1;
					if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
					const float X0 = W * 0.015f, Y0 = H * (0.03f + 0.06f * float(i));
					Left(X0, Y0, FString::Printf(TEXT("%s  %s"), Roles[FMath::Clamp(int32(A->RoleIdx), 0, RoleCount() - 1)].Name, *A->NameTag), A->bDead ? FLinearColor(0.6f, 0.6f, 0.65f) : FLinearColor::White, 1.f);
					if (A->bDead) { Left(X0, Y0 + H * 0.026f, TEXT("撃破 — 復帰を待っている"), FLinearColor(1.f, 0.45f, 0.4f), 0.9f); }
					else { Bar(X0, Y0 + H * 0.03f, W * 0.12f, H * 0.008f, Hp >= 0 ? float(Hp) / FMath::Max(1.f, A->MaxHP) : 0.f, FLinearColor(0.45f, 0.75f, 1.f, 0.95f)); }
				}
			}
			// 左下: 自機
			if (!bV2)
			{
				const float X0 = W * 0.015f, Y0 = H * 0.80f;
				Left(X0, Y0, FString::Printf(TEXT("%s  %s"), Roles[FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1)].Name, *Me->NameTag), FLinearColor::White, 1.1f);
				if (Me->bDead)
				{
					Left(X0, Y0 + H * 0.04f, TEXT("撃破された"), FLinearColor(1.f, 0.4f, 0.35f), 1.f);
					Mid(0.42f, TEXT("撃破された — 復帰を待っている"), FLinearColor(1.f, 0.4f, 0.35f));
				}
				else
				{
					Left(X0, Y0 + H * 0.04f, FString::Printf(TEXT("HP %d / %d"), FMath::CeilToInt(Me->HP), FMath::RoundToInt(Me->MaxHP)), FLinearColor::White, 1.f);
					Bar(X0, Y0 + H * 0.075f, W * 0.16f, H * 0.012f, Me->HP / FMath::Max(1.f, Me->MaxHP), FLinearColor(0.45f, 0.85f, 0.55f, 0.95f));
					const int32 Meter = Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN));
					Left(X0, Y0 + H * 0.095f, FString::Printf(TEXT("%s %d   奥の手 %d%%   ブースト %d%%"), Me->RoleIdx == 1 ? TEXT("壁") : (Me->RoleIdx == 3 ? TEXT("飛行") : TEXT("EN")), Meter,
					     int32(Me->NetSkill.Ult), FMath::RoundToInt((Me->Move ? Me->Move->BoostMeter : Me->NetOwn.BoostMeter) * 100.f)), FLinearColor(0.8f, 0.9f, 1.f), 0.95f);   // 🔴 監査 段 6 C-2: 手元の運動
				}
			}
			// 下中央: スキル 3 枠（キー・名前・使えない理由。F = 奥の手のたまり）
			if (!bV2)
			{
				static const TCHAR* Keys[3] = { TEXT("Q"), TEXT("E"), TEXT("F") };
				const float Bw = W * 0.11f, Bh = H * 0.07f, Gap = W * 0.008f;
				const float X0 = W * 0.5f - (3.f * Bw + 2.f * Gap) * 0.5f, Y0 = H * 0.80f;   // 前から在る下中央の棒（0.90）に重ならない高さ
				for (int32 k = 0; k < 3; ++k)
				{
					const float Xk = X0 + float(k) * (Bw + Gap);
					const bool bUltReady = (k == 2 && Me->NetSkill.Ult >= 100);
					FCanvasTileItem Bx(FVector2D(Xk, Y0), FVector2D(Bw, Bh), bUltReady ? FLinearColor(0.35f, 0.3f, 0.1f, 0.8f) : FLinearColor(0.06f, 0.07f, 0.10f, 0.75f));
					Bx.BlendMode = SE_BLEND_Translucent;
					Canvas->DrawItem(Bx);
					Left(Xk + Bw * 0.06f, Y0 + Bh * 0.08f, FString::Printf(TEXT("%s  %s"), Keys[k], XGearCCFlow::RoleSkillW(GetWorld(), Me->RoleIdx, k)), FLinearColor::White, 0.9f);
					FString Why;
					if (Me->bDead) { Why = TEXT("撃破"); }
					else if (Me->StatusBits & 4) { Why = TEXT("封印"); }
					else if (Me->StatusBits & 1) { Why = TEXT("麻痺"); }
					else if (k == 2) { Why = bUltReady ? FString(TEXT("使える")) : FString::Printf(TEXT("奥の手 %d%%"), int32(Me->NetSkill.Ult)); }
					else if (Me->RoleIdx == 1 && k == 0) { Why = FString::Printf(TEXT("残り %d 回"), int32(Me->NetSkill.Charges)); }
					else
					{
						// 🔴 段 6 ③: 残り秒（持ち主だけの ReadyQ / ReadyE = サーバーの時刻・突進は手元の運動）
						const float RemS = (k == 0 && Me->RoleIdx == 0) ? (Me->Move ? Me->Move->DashCdT : 0.f) : ((k == 0 ? Me->NetSkill.ReadyQ : Me->NetSkill.ReadyE) - GSm->Now());
						if (RemS > 0.05f) { Why = FString::Printf(TEXT("%.1f 秒"), RemS); }
					}
					Left(Xk + Bw * 0.06f, Y0 + Bh * 0.52f, Why, bUltReady ? FLinearColor(1.f, 0.9f, 0.4f) : FLinearColor(0.75f, 0.8f, 0.9f), 0.85f);
				}
			}
			// 🔴 段 4: 持ち主の計器（EN・奥の手）と自分の状態。形は段 6 で作り直す
			if (!Me->bDead)
			{
				// 🔴 段 6: EN・奥の手の行は左下（自機）とスキルの F 枠へ移した
				if (Me->Move && Me->Move->bFlying && Me->Move->FlyGraceT > 0.f)
				{
					Mid(0.56f, Me->Move->bAutoLand ? FString(TEXT("着地へ向かっている")) : FString::Printf(TEXT("着地の場所を照準で指す（右クリック）  %.1f"), Me->Move->FlyGraceT), FLinearColor(1.f, 0.9f, 0.4f));
				}
				if ((Me->StatusBits & (15 | 128)) != 0 && !bV2)
				{
					Mid(0.60f, FString::Printf(TEXT("%s%s%s"), (Me->StatusBits & 1) ? TEXT("麻痺 ") : TEXT(""), (Me->StatusBits & (2 | 128)) ? TEXT("減速 ") : TEXT(""), (Me->StatusBits & 4) ? TEXT("封印 ") : TEXT("")) + FString((Me->StatusBits & 8) ? TEXT("破甲") : TEXT("")),
					    FLinearColor(1.f, 0.72f, 0.25f));
				}
			}
			LookWorldMark(true);   // 🔴 §5v-2: ここから世界に付く印（UI の面積の計器が定位置と分ける）
			// 🔴 仮のチームの印（docs/89 §6）: 機体の頭上に菱形（相対色）+ HP の棒。敵は見通しが在るときだけ（壁越しに位置を漏らさない）
			{
				FVector CamP = FVector::ZeroVector;
				FRotator CamR = FRotator::ZeroRotator;
				if (APlayerController* PCm = GetOwningPlayerController()) { PCm->GetPlayerViewPoint(CamP, CamR); }
				FCollisionObjectQueryParams ObjW;
				ObjW.AddObjectTypesToQuery(ECC_WorldStatic);
				for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
				{
					const AXGearCCPawn* Ot = *It;
					if (Ot == Me || Ot->bDead || Ot->MaxHP <= 0.f) { continue; }
					const FVector Top = Ot->GetActorLocation() + FVector(0.f, 0.f, bV2 ? 185.f : 230.f);
					const float DistM = float(FVector::Dist(CamP, Top)) / 100.f;
					if (DistM > 260.f) { continue; }
					if (Me->bDead && XGearCCCfg::Hud3Live() && XGearCCCfg::Hud3RingClear() != 0)
					{
						// 🔴 tune7（批評）: 復帰待ちの輪（中心 = 画面の真ん中・高さ 447 / 900・半径 128 U）の中に写る機体の印・名札・棒は描かない = 残り秒の数字に重ならない
						const FVector SpR = Project(Top);
						const float Ur = H / 900.f, Dxr = float(SpR.X) - W * 0.5f, Dyr = float(SpR.Y) - 447.f * Ur, Rr = 128.f * Ur + H * 0.075f;
						if (SpR.Z > 0.f && Dxr * Dxr + Dyr * Dyr < Rr * Rr) { continue; }
					}
					const bool bAlly = (Ot->Team == Me->Team);
					// 🔴 段 4 波 3: 印の付いた敵（スキャン・ドローン = 味方だけに届く器）は、壁越しでも印と HP の棒を出す
					const AXGearCCTeamState* TsH = AXGearCCTeamState::Get(GetWorld(), Me->Team);
					const AXGearCCGameState* GsH = AXGearCCGameState::Get(GetWorld());
					const bool bMarked = !bAlly && TsH && GsH && !XGearCCJam::Local() && TsH->IsMarked(Ot, GsH->Now());   /* 🔴 RI1 段 5a: ノイズの中 = 印（と印が載せる HP・シールド）を読まない */
					if (!bAlly && Ot->IsCloaked() && !bMarked) { continue; }   // 🔴 docs/78 §5t: 透明の敵 = 名札も HP の棒も出さない（スキャンの印だけ見える）
					if (!bAlly && !bMarked)
					{
						FHitResult Hv;
						FCollisionQueryParams Qv(SCENE_QUERY_STAT(XGearCCMarkLOS), false);
						const bool bLosLo = !GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation() + FVector(0.f, 0.f, 60.f), ObjW, Qv);
						// 🔴 段 6 b: 新しい見え = 高い点（+2.0 m）へも引く。画面に上半分が写っている機体（床の縁の向こう）に印が付く
						// 🔴 監査 段 6 b A-1: 2 本目は船体の箱の中の点へ（中心・上端の少し下）。+2.0 m の空中は船体の外 = 全身が隠れた敵にも印が付いた
						bool bLosHi = false;
						if (bV2 && !bLosLo && GXGearCCHudLosHi != 0)
						{
							const FHitResult HvLo = Hv;   // 低い点を塞いだ物（名指し）
							const float TopZ = Ot->Hull ? FMath::Max(4.f, float(Ot->Hull->GetScaledBoxExtent().Z) - 6.f) : 30.f;
							const bool bMid = !GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation(), ObjW, Qv);
							const bool bTop = bMid || !GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation() + FVector(0.f, 0.f, TopZ), ObjW, Qv);
							const bool bAir = !GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation() + FVector(0.f, 0.f, 200.f), ObjW, Qv);
							if (bTop) { ++LookLosHiN; }
							if (bAir && !bTop)
							{
								++LookLosAirOnlyN;   // 船体の中の点は全部塞がれているのに、上の空中だけが通った = 前の作りはここで印を付けた
								const FString Bn = FString::Printf(TEXT("%s / %s"), HvLo.GetActor() ? *HvLo.GetActor()->GetName() : TEXT("—"), HvLo.GetComponent() ? *HvLo.GetComponent()->GetName() : TEXT("—"));
								if (LookLosBlockers.Num() < 6) { LookLosBlockers.AddUnique(Bn); }
							}
							bLosHi = (GXGearCCHudLosHi == 2) ? bAir : bTop;
							if (bLosHi && !bTop) { ++LookLosAirMarkN; }
						}
						if (!bLosLo && !bLosHi) { continue; }
					}
					// 🔴 p228（Ric 2026-11-23・docs/78 §5p-3）: 味方の新しい見え = 菱形・四角い囲い・HP の棒を描かない。
					//    見えている間（船体の点への見通しが 1 本でも通る = 敵の印と同じ 3 点）= 役の字と名前だけ / 壁越し = HUD には何も描かない（機体の影だけ）。
					//    味方の影分身 = 何も描かない（名前が無い = 分身）。読む値は前と同じ（味方の位置・役・名札 = 元から味方に届いている物）
					if (bAlly && LookIsList() && GXGearCCHudAllyLook != 0)
					{
						if (TsH && TsH->Decoys.Contains(Ot)) { ++LookAllyDecoyN; continue; }
						const int32 LosA = (Ot->AllyLosN >= 0 && Ot->AllyLosFrame + 2 >= GFrameCounter) ? Ot->AllyLosN : XGearCCVfx::HullLosN(GetWorld(), Ot, CamP);
						// 🔴 docs/78 §5z-15（Ric 2026-12-07）: 味方の体力の棒（サポートに乗っている人にだけ・60 m の内は壁越しでも棒だけ）
						const bool bHpShow = (GXGearCCHudAllyHP == 2) || (GXGearCCHudAllyHP == 1 && Me->RoleIdx == 2);
						const float HpA = (bHpShow && TsH) ? float(TsH->FindHP(Ot)) : -1.f;
						auto AllyHpBar = [&](float Bxc, float Byt)
						{
							if (HpA < 0.f || Ot->MaxHP <= 0.f) { return; }
							const float Kh = FMath::Clamp(HpA / Ot->MaxHP, 0.f, 1.f);
							const float Bw = H * 0.052f, Bh = H * 0.0065f, Bx = Bxc - Bw * 0.5f;
							const FLinearColor Cf = (Kh > 0.5f) ? FLinearColor(0.90f, 0.96f, 1.f, 0.95f) : ((Kh > 0.25f) ? FLinearColor(1.f, 0.78f, 0.28f, 0.95f) : FLinearColor(1.f, 0.36f, 0.30f, 0.95f));
							DrawRect(FLinearColor(0.f, 0.f, 0.03f, 0.60f), Bx - 1.f, Byt - 1.f, Bw + 2.f, Bh + 2.f);
							if (XGearCCFx2::TuneLook(GetWorld()))
							{
								// 🔴 docs/78 §5z-15 段 2: 減った分の白い残り（0.35 /s で追う = 今 削られた量が読める）+ 4 等分の刻み（残りの割合が読める）
								static TMap<uint32, float> HpLag;
								float& Lg = HpLag.FindOrAdd(Ot->GetUniqueID(), Kh);
								Lg = FMath::Clamp(FMath::Max(Kh, Lg - GetWorld()->GetDeltaSeconds() * 0.35f), 0.f, 1.f);
								if (HpLag.Num() > 64) { HpLag.Reset(); }
								if (Lg > Kh + 0.004f) { DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.80f), Bx + Bw * Kh, Byt, Bw * (Lg - Kh), Bh); }
								DrawRect(Cf, Bx, Byt, Bw * Kh, Bh);
								for (int32 q = 1; q < 4; ++q) { DrawRect(FLinearColor(0.f, 0.f, 0.03f, 0.55f), Bx + Bw * 0.25f * float(q) - 0.5f, Byt, 1.f, Bh); }
							}
							else
							{
							DrawRect(Cf, Bx, Byt, Bw * Kh, Bh);
							}
							if (Kh <= 0.5f)
							{
								// 半分を切った味方 = 棒の横で「＋」が脈打つ（誰を治すかが読める）
								const float Pk = 0.55f + 0.45f * FMath::Sin(GetWorld()->GetTimeSeconds() * 6.f);
								const float Ps = Bh * 1.5f, Px = Bx + Bw + Ps * 1.2f, Py = Byt + Bh * 0.5f;
								const FLinearColor Cg(0.35f, 0.95f, 0.55f, 0.55f + 0.40f * Pk);
								DrawRect(Cg, Px - Ps, Py - Ps * 0.28f, Ps * 2.f, Ps * 0.56f);
								DrawRect(Cg, Px - Ps * 0.28f, Py - Ps, Ps * 0.56f, Ps * 2.f);
							}
							++GXGearCCHudAllyHPN;
						};
						if (LosA <= 0)
						{
							++LookAllyHiddenN;
							if (HpA >= 0.f && DistM <= 60.f)
							{
								const FVector SpH = Project(Top);
								if (SpH.Z > 0.f && SpH.X >= 0.f && SpH.X <= W && SpH.Y >= 0.f && SpH.Y <= H) { AllyHpBar(float(SpH.X), float(SpH.Y)); }
							}
							continue;
						}
						const FVector SpA = Project(Top);
						if (SpA.Z <= 0.f || SpA.X < 0.f || SpA.X > W || SpA.Y < 0.f || SpA.Y > H) { continue; }
						float Xc = float(SpA.X), Yt = float(SpA.Y);
						if (Ot->Hull)
						{
							// 字の置き場 = 船体の箱の画面の上の辺のすぐ上（囲いは描かない）
							const FVector ExA = Ot->Hull->GetScaledBoxExtent();
							const FTransform TfA = Ot->Hull->GetComponentTransform();
							float AX0 = 1e9f, AY0 = 1e9f, AX1 = -1e9f;
							bool bAllA = true;
							for (int32 c = 0; c < 8; ++c)
							{
								const FVector Pc = Project(TfA.TransformPosition(FVector((c & 1) ? ExA.X : -ExA.X, (c & 2) ? ExA.Y : -ExA.Y, (c & 4) ? ExA.Z : -ExA.Z)));
								if (Pc.Z <= 0.f) { bAllA = false; break; }
								AX0 = FMath::Min(AX0, float(Pc.X)); AX1 = FMath::Max(AX1, float(Pc.X)); AY0 = FMath::Min(AY0, float(Pc.Y));
							}
							if (bAllA && AX1 - AX0 < W * 0.6f) { Xc = (AX0 + AX1) * 0.5f; Yt = AY0 - H * 0.006f; }
						}
						if (Me->bDead && XGearCCCfg::Hud3Live() && XGearCCCfg::Hud3RingClear() != 0)
						{
							// 🔴 tune8（監査 tune8 軽い 6）: 船体の上へ置き直した味方の名札も、復帰待ちの輪の中では描かない（敵の印と同じ判定）
							const float UrA = H / 900.f, DxA = Xc - W * 0.5f, DyA = Yt - 447.f * UrA, RrA = 128.f * UrA + H * 0.060f;
							if (DxA * DxA + DyA * DyA < RrA * RrA) { continue; }
						}
						const float NPxA = (LookNamePx() > 0.f) ? LookNamePx() : H * 0.0205f;
						const FString NmA = (DistM > 45.f || Ot->NameTag.IsEmpty()) ? FString(LookRoleGlyph(Ot->RoleIdx)) : FString::Printf(TEXT("%s %s"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag);
						const FLinearColor TcA = XGearCCCfg::TeamColor(Ot->Team, Me->Team);
						const float YA = FMath::Max(Yt - NPxA * 1.45f, H * 0.01f);
						if (LookIsGlass()) { LookTagAt(Xc, Yt, Ot->RoleIdx, (DistM > 45.f) ? FString() : Ot->NameTag, TcA, int32(Ot->Team)); }   // 🔴 §5u-3: 役の字 → 紋章（チームの色）+ 名前（45 m の内だけ）
						else if (LookNamePx() > 0.f) { LookNameAt(Xc, YA, NmA, TcA); } else { LookTextAt(Xc, YA, NmA, TcA, 1.7f * H / 1080.f, 1); }
						AllyHpBar(Xc, Yt + H * 0.004f);   // 🔴 docs/78 §5z-15: 札のすぐ下（船体の上の辺との間）
						++LookAllyNameN;
						continue;
					}
					FVector Sp = Project(Top);
					if (Sp.Z <= 0.f || Sp.X < 0.f || Sp.X > W || Sp.Y < 0.f || Sp.Y > H) { continue; }
					if (LookIsList() && Ot->Hull)
					{
						// 🔴 批評役 4 ラウンド目（LookBracket）: 機体を囲む四隅の枠 = チームの色を機体に付ける（機体の材は触らない）。印は枠のすぐ上へ = 機体から離れて浮かない
						const FVector Ex = Ot->Hull->GetScaledBoxExtent();
						const FTransform Tf = Ot->Hull->GetComponentTransform();
						float X0 = 1e9f, Y0 = 1e9f, X1 = -1e9f, Y1 = -1e9f;
						bool bAll = true;
						for (int32 c = 0; c < 8; ++c)
						{
							const FVector Pc = Project(Tf.TransformPosition(FVector((c & 1) ? Ex.X : -Ex.X, (c & 2) ? Ex.Y : -Ex.Y, (c & 4) ? Ex.Z : -Ex.Z)));
							if (Pc.Z <= 0.f) { bAll = false; break; }
							X0 = FMath::Min(X0, float(Pc.X)); X1 = FMath::Max(X1, float(Pc.X)); Y0 = FMath::Min(Y0, float(Pc.Y)); Y1 = FMath::Max(Y1, float(Pc.Y));
						}
						if (bAll && X1 - X0 > H * 0.012f && X1 - X0 < W * 0.6f)
						{
							const float Pad = H * 0.006f;
							X0 -= Pad; X1 += Pad; Y0 -= Pad; Y1 += Pad;
							const float Lx = FMath::Clamp((X1 - X0) * 0.22f, H * 0.006f, H * 0.035f), Ly = FMath::Clamp((Y1 - Y0) * 0.30f, H * 0.005f, H * 0.030f);
							const FLinearColor Bc = XGearCCCfg::TeamColor(Ot->Team, Me->Team);
							for (int32 Pass = 0; Pass < 2; ++Pass)
							{
								const FLinearColor Cc = Pass == 0 ? FLinearColor(0.f, 0.f, 0.02f, 0.6f) : Bc;
								const float Th = Pass == 0 ? 5.f : 2.5f;
								DrawLine(X0, Y0, X0 + Lx, Y0, Cc, Th); DrawLine(X0, Y0, X0, Y0 + Ly, Cc, Th);
								DrawLine(X1, Y0, X1 - Lx, Y0, Cc, Th); DrawLine(X1, Y0, X1, Y0 + Ly, Cc, Th);
								DrawLine(X0, Y1, X0 + Lx, Y1, Cc, Th); DrawLine(X0, Y1, X0, Y1 - Ly, Cc, Th);
								DrawLine(X1, Y1, X1 - Lx, Y1, Cc, Th); DrawLine(X1, Y1, X1, Y1 - Ly, Cc, Th);
							}
							Sp.X = (X0 + X1) * 0.5f;
							Sp.Y = FMath::Max(Y0 - H * 0.022f, H * 0.02f);   // 印 = 枠の上の辺のすぐ上
							++LookBracketN;
						}
					}
					// 🔴 段 4 波 4: 味方の影分身は、味方の画面では薄い印（HP の棒なし）。敵の画面では本物と同じ（器が届かない）
					const bool bDecoyAlly = bAlly && TsH && TsH->Decoys.Contains(Ot);
					if (Me->bDead && XGearCCCfg::Hud3Live() && XGearCCCfg::Hud3RingClear() != 0)
					{
						// 🔴 tune8: 印を置き直した後の位置でも見る（近い機体 = 頭上の点は輪の外でも、枠の上へ置き直した印が輪の中に入る = tune7 の判定をすり抜けた）
						const float Ur2 = H / 900.f, Dx2 = float(Sp.X) - W * 0.5f, Dy2 = float(Sp.Y) - 447.f * Ur2, Rr2 = 128.f * Ur2 + H * 0.060f;
						if (Dx2 * Dx2 + Dy2 * Dy2 < Rr2 * Rr2) { continue; }
					}
					const FLinearColor Tc = XGearCCCfg::TeamColor(Ot->Team, Me->Team) * (bDecoyAlly ? 0.45f : 1.f);
					const float R = bV2 ? H * FMath::Clamp(0.017f * 40.f / FMath::Max(DistM, 20.f), 0.008f, 0.017f) : H * FMath::Clamp(0.011f * 40.f / FMath::Max(DistM, 20.f), 0.005f, 0.011f);
					const float MkT = bV2 ? 4.f : 2.5f;
					// 🔴 Ric 2026-12-10（docs/94 §2.12）: 敵の印 = 部品（相手のロールの印つきの盾 + 体力の棒）。出る条件（透明・見通し・印・当てた 2 秒）と値の出どころは上と下のまま = 描く形だけ替える
					//    影分身も本物と同じ絵（読むのは前と同じ Ot->RoleIdx・Ot->Team）。大きさ = 距離で変える（40 m の内 = 絵の幅 0.080 H・遠く = 0.050 H が下限）
					UTexture2D* MkTex = (GXGearCCHudMatchParts != 0 && LookIsList() && LookIsGlass() && !bAlly) ? XGearCCHudMatchTex(1, XGearCCHudArtCol(Ot->Team, Me->Team), Ot->RoleIdx) : nullptr;
					UTexture2D* MkBar = MkTex ? XGearCCHudMatchTex(2, XGearCCHudArtCol(Ot->Team, Me->Team), 0) : nullptr;
					if (!MkBar) { MkTex = nullptr; }   // 網の監査 h1 指摘 1: 棒の絵が無い = 印も前の線の形へ丸ごと戻す（半分だけ部品にしない）
					const int32 MkCi = XGearCCHudArtCol(Ot->Team, Me->Team), MkRi = FMath::Clamp(int32(Ot->RoleIdx), 0, 4);
					const float MkW = H * FMath::Clamp(0.080f * 40.f / FMath::Max(DistM, 20.f), 0.050f, 0.080f) * FMath::Clamp(GXGearCCHudMarkK, 0.3f, 3.f);   // 絵の幅（画素）= 40 m の内 0.080 H・64 m から先 0.050 H（下限 = 役の印が読める大きさ）
					const float MkBarS = MkW * 0.92f * 256.f / FMath::Max(1.f, XGearCCHudBCore(MkCi)[2] - XGearCCHudBCore(MkCi)[0]);   // 棒の板（256 × 64）の幅 = 芯の幅が絵の幅の 0.92
					const float MkBarH = MkBarS * (XGearCCHudBCore(MkCi)[3] - XGearCCHudBCore(MkCi)[1]) / 256.f;   // 棒の芯の高さ
					const float MkArtH = MkW * (XGearCCHudMBox(MkCi, MkRi)[3] - XGearCCHudMBox(MkCi, MkRi)[1]) / FMath::Max(1.f, XGearCCHudMBox(MkCi, MkRi)[2] - XGearCCHudMBox(MkCi, MkRi)[0]);   // 印の絵の高さ
					const float MkBarTop = FMath::Max(float(Sp.Y) + R - MkBarH, MkArtH + H * 0.016f);   // 棒の芯の上の端（下の端 = 前の ▽ の下の端 = 括弧の上の辺のすぐ上）。棒が出ていない間も場所は空けておく = 印が上下に跳ねない。網の監査 h1 指摘 3: 画面の上の端の敵 = 絵の上が切れない所まで棒と印を一緒に下へ寄せる
					if (MkTex)
					{
						// 当てた直後（0.25 秒）= 印が 1.3 倍（前の「白く大きい菱形」の代わり = 当たった相手の側に出る手応え）
						float MkPop = 1.f;
						if (bV2) { if (const FVector2f* HsP = Me->HitSeen.Find(const_cast<AXGearCCPawn*>(Ot))) { if (HsP->X > 1.75f) { MkPop = 1.3f; } } }
						const float* Bx4 = XGearCCHudMBox(MkCi, MkRi);
						const float MkS = MkW * 256.f / FMath::Max(1.f, Bx4[2] - Bx4[0]);          // 印の板（256 四方）の一辺
						const float ArtH = MkS * (Bx4[3] - Bx4[1]) / 256.f;
						const float ArtCy = MkBarTop - H * 0.003f - ArtH * 0.5f;                  // 絵の真ん中（絵の下の先 = 棒の芯のすぐ上）
						const float Sd = MkS * MkPop;
						XGearCCHudTexTileSh(Canvas, MkTex, float(Sp.X) - Sd * (Bx4[0] + Bx4[2]) * 0.5f / 256.f, ArtCy - Sd * (Bx4[1] + Bx4[3]) * 0.5f / 256.f, Sd, Sd, 0.f, 0.f, 1.f, 1.f, FLinearColor::White, FMath::Max(1.5f, H / 540.f));
						++GXGearCCHudMatchN[1];
					}
					else if (LookIsList())
					{
						if (!bAlly) { ++GXGearCCHudMatchN[3]; }
						// 🔴 批評役 3 ラウンド目: 相手 = 逆三角 ▽・味方 = 菱形 ◇（色を抜いても分かる = docs/92 §2）。暗い下線を先に引く（白い結晶の前でも立つ）
						const FLinearColor Dk(0.f, 0.f, 0.02f, 0.75f);
						for (int32 Pass = 0; Pass < 2; ++Pass)
						{
							const FLinearColor Cc = Pass == 0 ? Dk : Tc;
							const float Th = Pass == 0 ? MkT + 3.f : MkT;
							if (bAlly) { DrawLine(Sp.X, Sp.Y - R, Sp.X + R, Sp.Y, Cc, Th); DrawLine(Sp.X + R, Sp.Y, Sp.X, Sp.Y + R, Cc, Th); DrawLine(Sp.X, Sp.Y + R, Sp.X - R, Sp.Y, Cc, Th); DrawLine(Sp.X - R, Sp.Y, Sp.X, Sp.Y - R, Cc, Th); }
							else { const float Rw = R * 1.15f; DrawLine(Sp.X - Rw, Sp.Y - R * 0.8f, Sp.X + Rw, Sp.Y - R * 0.8f, Cc, Th); DrawLine(Sp.X + Rw, Sp.Y - R * 0.8f, Sp.X, Sp.Y + R, Cc, Th); DrawLine(Sp.X, Sp.Y + R, Sp.X - Rw, Sp.Y - R * 0.8f, Cc, Th); }
						}
					}
					else
					{
					DrawLine(Sp.X, Sp.Y - R, Sp.X + R, Sp.Y, Tc, MkT); DrawLine(Sp.X + R, Sp.Y, Sp.X, Sp.Y + R, Tc, MkT);
					DrawLine(Sp.X, Sp.Y + R, Sp.X - R, Sp.Y, Tc, MkT); DrawLine(Sp.X - R, Sp.Y, Sp.X, Sp.Y - R, Tc, MkT);
					}
					if (LookIsList() && !bAlly && Me->HitNumT > 0.f)
					{
						// 🔴 批評役 4 ラウンド目: 当たりの数は当てた相手の横に出す（何に当たった数かが分かる）。中央の板はこのフレームは出さない
						if (const FVector2f* Hs3 = Me->HitSeen.Find(const_cast<AXGearCCPawn*>(Ot)))
						{
							if (Hs3->X > 1.3f && !bLookHitAtTarget)
							{
								bLookHitAtTarget = true;
								if (!LookHitNum(Me, FMath::Min(Sp.X + (MkTex ? MkW * 0.72f : R * 1.8f), W * 0.94f), Sp.Y - R * 1.6f, H, false))   // P1 VFX 手触り: 新しい出方（相手の横）。前の出方なら下
								{
								const FString HsN = FString::Printf(TEXT("%d"), FMath::RoundToInt(Me->HitNum));
								float XhN = Sp.X + (MkTex ? MkW * 0.72f : R * 1.8f);
								if (LookIsGlass5()) { XhN = FMath::Min(XhN, W * 0.994f - LookTextW(HsN, 2.4f * H / 900.f)); }   // 🔴 §5v-3: 画面の右の端で切れない
								LookTextAt(XhN, Sp.Y - R * 1.2f, HsN, FLinearColor(1.f, 0.93f, 0.5f, FMath::Min(1.f, Me->HitNumT * 2.f)), 2.4f * H / 900.f, 0);
								}
							}
						}
					}
					if (bV2 && !bAlly && !MkTex)
					{
						// 🔴 段 6 b: 当てた直後（0.25 秒）= 印が白く大きく（当たった相手の側に出る手応え）
						if (const FVector2f* Hs2 = Me->HitSeen.Find(const_cast<AXGearCCPawn*>(Ot)))
						{
							if (Hs2->X > 1.75f)
							{
								const float R2 = R * 1.7f;
								const FLinearColor Wc(1.f, 0.97f, 0.8f);
								DrawLine(Sp.X, Sp.Y - R2, Sp.X + R2, Sp.Y, Wc, 3.f); DrawLine(Sp.X + R2, Sp.Y, Sp.X, Sp.Y + R2, Wc, 3.f);
								DrawLine(Sp.X, Sp.Y + R2, Sp.X - R2, Sp.Y, Wc, 3.f); DrawLine(Sp.X - R2, Sp.Y, Sp.X, Sp.Y - R2, Wc, 3.f);
							}
						}
					}
					const float Bw = H * (bV2 ? 0.060f : 0.045f), Bh = H * (bV2 ? 0.007f : 0.005f), Bx = Sp.X - Bw * 0.5f, By = Sp.Y - R - Bh * 2.2f;
					if (bDecoyAlly) { continue; }
					// 🔴 段 4（docs/78 §5i-3・docs/86 §6）: 棒の値の出どころ = 味方 → 味方の器 / 印の付いた敵 → 器の印 / 当てた敵 → 当てたときに届いた値。機体の欄の HP は持ち主だけに届く（他機は 0）
					float BarHP = -1.f;
					if (bAlly) { BarHP = TsH ? float(TsH->FindHP(Ot)) : -1.f; }
					else
					{
						if (bMarked && TsH && GsH) { BarHP = float(TsH->MarkHP(Ot, GsH->Now())); }
						if (BarHP < 0.f) { if (const FVector2f* Hs = Me->HitSeen.Find(const_cast<AXGearCCPawn*>(Ot))) { BarHP = Hs->Y; } }
					}
					if (bV2 && BarHP < 0.f)
					{
						// 🔴 段 6 b: 役の字（役は機体の姿で全員に見える物 = 名札・HP と違って隠さない）
						if (MkTex) { }   /* 部品の印に役の印が入っている = 紋章は出さない */ else if (LookIsGlass()) { LookTagAt(Sp.X, Sp.Y - R - H * 0.004f, Ot->RoleIdx, FString(), Tc); }   // 🔴 §5u-3: 役の字 → 紋章（相手の色）
						else if (LookIsList()) { if (LookNamePx() > 0.f) { LookNameAt(Sp.X, Sp.Y - R - LookNamePx() * 1.45f - H * 0.004f, LookRoleGlyph(Ot->RoleIdx), Tc); }   // p228: 名札の字 = 細い書体・小さく
						                     else { LookTextAt(Sp.X, Sp.Y - R - H * 0.038f, LookRoleGlyph(Ot->RoleIdx), Tc, 1.9f * H / 1080.f, 1); } } else {
						FCanvasTextItem Gt(FVector2D(Sp.X, Sp.Y - R - H * 0.028f), FText::FromString(LookRoleGlyph(Ot->RoleIdx)), XGearCCCfg::HudFont(), Tc);
						Gt.bCentreX = true;
						Gt.Scale = FVector2D(1.3f * H / 1080.f, 1.3f * H / 1080.f);
						Gt.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.8f));
						Canvas->DrawItem(Gt); }
					}
					if (BarHP < 0.f) { continue; }   // 🔴 敵の棒は「自分が 2 秒以内に当てた敵」と「スキャン中の敵」だけ（docs/89 §7.3）
					if (!Ot->NameTag.IsEmpty())
					{
						// 🔴 段 6: 名札（棒の上・棒と同じ出る条件 = 味方は常時・敵は当てた / スキャン中だけ）
						if (MkTex) { } else if (LookIsGlass()) { LookTagAt(Sp.X, By - Bh * 1.2f, Ot->RoleIdx, (bAlly && DistM <= 45.f) ? Ot->NameTag : FString(), Tc, bAlly ? int32(Ot->Team) : -1); }   // 🔴 §5u-3: 紋章 + 名前は味方だけ（敵の名前は出さない）
						else if (LookIsList()) { const FString NmE = (bAlly && DistM > 45.f) ? FString(LookRoleGlyph(Ot->RoleIdx)) : FString::Printf(TEXT("%s %s"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag);
						                     if (LookNamePx() > 0.f) { LookNameAt(Sp.X, By - Bh * 1.2f - LookNamePx() * 1.45f, NmE, Tc); }   // p228: 名札の字 = 細い書体・小さく
						                     else { LookTextAt(Sp.X, By - Bh * 1.2f - H * 0.026f, NmE, Tc, 1.7f * H / 1080.f, 1); } } else {
						FCanvasTextItem Nt(FVector2D(Sp.X, By - Bh * 1.2f - H * 0.016f), FText::FromString(bV2 ? FString::Printf(TEXT("%s %s"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag) : Ot->NameTag), XGearCCCfg::HudFont(), Tc);
						Nt.bCentreX = true;
						Nt.Scale = FVector2D((bV2 ? 1.3f : 1.f) * H / 1080.f, (bV2 ? 1.3f : 1.f) * H / 1080.f);
						Nt.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.8f));
						Canvas->DrawItem(Nt); }
					}
					// 🔴 RI1 段 3（仮の見え）: エナジーシールドの段 = HP の棒のすぐ下の細い棒（氷の白・刻み 2 本）。味方 = 味方だけに届く器の Sh / 敵 = 自分が当てたときに届いた値（2 秒）。割れた = 0.45 秒の白い光
					{
						float BarSh = 0.f, ShBrk = 99.f;
						if (bAlly) { BarSh = TsH ? float(FMath::Max(TsH->FindSh(Ot), 0)) : 0.f; }
						else if (const FVector2f* Hs4 = Me->HitSeenSh.Find(const_cast<AXGearCCPawn*>(Ot))) { BarSh = Hs4->X; ShBrk = (float(GetWorld()->GetRealTimeSeconds()) - Hs4->Y) / 0.45f; }
						// 🔴 RI1 段 4 の頭（Rb 2026-12-25）: スキャンの印の間 = 器の印のシールド（サーバーが毎刻み書く値 = 当てた時に届いた値より新しい）。割れた光は当てた本人の道のまま
						if (!bAlly && bMarked && TsH && GsH) { const int32 Ms4 = TsH->MarkSh(Ot, GsH->Now()); if (Ms4 >= 0) { BarSh = float(Ms4); } }
						if (GXGearCCShieldHud != 0 && (BarSh > 0.f || (ShBrk >= 0.f && ShBrk < 1.f)))
						{
							float Hx = Bx, Hy = By, Hw = Bw, Hh = Bh;
							if (MkTex && MkBar) { const float* Cr4 = XGearCCHudBCore(MkCi); Hw = MkBarS * (Cr4[2] - Cr4[0]) / 256.f; Hh = MkBarS * (Cr4[3] - Cr4[1]) / 256.f; Hx = float(Sp.X) - Hw * 0.5f; Hy = MkBarTop; }
							const float Sh4 = FMath::Max(3.f, Hh * 0.8f), Sy4 = Hy + Hh + 2.f, Ks4 = FMath::Clamp(BarSh / XGearCC::Ri::ShieldMax, 0.f, 1.f);
							DrawRect(FLinearColor(0.f, 0.f, 0.02f, 0.60f), Hx - 1.f, Sy4 - 1.f, Hw + 2.f, Sh4 + 2.f);
							if (Ks4 > 0.f) { DrawRect(FLinearColor(0.86f, 0.95f, 1.f, 0.96f), Hx, Sy4, Hw * Ks4, Sh4); }
							for (int32 g = 1; g <= 2; ++g) { const float Kg = float(g) * XGearCC::Ri::ShieldGauge / XGearCC::Ri::ShieldMax; if (Kg < Ks4) { DrawRect(FLinearColor(0.f, 0.f, 0.02f, 0.75f), Hx + Hw * Kg - 0.5f, Sy4, 1.f, Sh4); } }
							if (ShBrk >= 0.f && ShBrk < 1.f) { const float Ab = FMath::Square(1.f - ShBrk), Eb = 8.f * (1.f - FMath::Square(1.f - ShBrk)); DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.92f * Ab), Hx - Eb, Sy4 - Eb, Hw + Eb * 2.f, Sh4 + Eb * 2.f); }
						}
					}
					if (MkTex && MkBar)
					{
						// 体力の棒 = 部品（満タンの絵を薄く下に敷き、塗りの割合の所まで左から切って重ねる）。値 = 上の BarHP（前と同じ出どころ）
						const float* Cr = XGearCCHudBCore(MkCi);
						const float Kb = FMath::Clamp(BarHP / Ot->MaxHP, 0.f, 1.f);
						const float BX0 = float(Sp.X) - MkBarS * (Cr[0] + Cr[2]) * 0.5f / 256.f, BY0 = MkBarTop - MkBarS * Cr[1] / 256.f, BHt = MkBarS * 0.25f;
						XGearCCHudTexTile(Canvas, MkBar, BX0 - 1.5f, BY0 - 1.5f, MkBarS + 3.f, BHt + 3.f, 0.f, 0.f, 1.f, 1.f, FLinearColor(0.f, 0.f, 0.03f, FMath::Clamp(GXGearCCHudPartShadow, 0.f, 1.f)));   // 暗い下敷き
						XGearCCHudTexTile(Canvas, MkBar, BX0, BY0, MkBarS, BHt, 0.f, 0.f, 1.f, 1.f, FLinearColor(0.35f, 0.35f, 0.40f, 0.55f));
						const float Ucut = (Cr[0] + (Cr[2] - Cr[0]) * Kb) / 256.f;
						if (Kb > 0.f) { XGearCCHudTexTile(Canvas, MkBar, BX0, BY0, MkBarS * Ucut, BHt, 0.f, 0.f, Ucut, 1.f, FLinearColor::White); }
						++GXGearCCHudMatchN[2];
					}
					else
					{
					DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), Bx - 1.f, By - 1.f, Bw + 2.f, Bh + 2.f);
					DrawRect(Tc, Bx, By, Bw * FMath::Clamp(BarHP / Ot->MaxHP, 0.f, 1.f), Bh);
					}
				}
			}
			// 🔴 p183（批評役 6 ラウンド目・A 軸）: コアの方向の印。コアの外に居る間、コアの位置（画面の外なら端）に小さい菱形と距離
			if (LookIsList() && GXGearCCHudCoreMark != 0 && CCB && !Me->bDead && Me->MaxHP > 0.f)
			{
				const float CoreDistM = float(Me->MapXY().Size());
				if (CoreDistM > CCB->ZoneRM + 4.f)
				{
					float Zc = 0.f;
					if (!Me->InteriorFloorZM(Zc)) { Zc = 0.f; }
					const FVector CoreW = UXGearCCBoard::MapToWorld(FVector2D::ZeroVector, (Zc + 6.f) * 100.f);
					const AXGearCCGameState* GSc = AXGearCCGameState::Get(GetWorld());
					const int32 OwnC = GSc ? int32(GSc->CoreOwner) : -1;
					FLinearColor Mc = (GSc && GSc->bCoreContested) ? FLinearColor(1.f, 0.78f, 0.28f, 1.f) : (OwnC >= 0 ? XGearCCCfg::TeamColor(OwnC, Me->Team) : FLinearColor(0.92f, 0.94f, 1.f, 1.f));
					Mc.A = 0.92f;
					const FVector Sc0 = Project(CoreW);
					float Mx = Sc0.X, My = Sc0.Y;
					if (Sc0.Z > 0.f) { Mx = FMath::Clamp(Mx, W * 0.07f, W * 0.93f); My = FMath::Clamp(My, H * 0.17f, H * 0.78f); }
					else
					{
						// カメラの後ろ = 左右の端へ（カメラの向きに対するコアの向き）
						FVector CamPc = FVector::ZeroVector; FRotator CamRc = FRotator::ZeroRotator;
						if (PlayerOwner) { PlayerOwner->GetPlayerViewPoint(CamPc, CamRc); }
						const float RelYaw = FRotator::NormalizeAxis(float((CoreW - CamPc).GetSafeNormal2D().Rotation().Yaw) - float(CamRc.Yaw));
						Mx = (RelYaw >= 0.f) ? W * 0.93f : W * 0.07f; My = H * 0.50f;
					}
					// 🔴 HUD4c 4（見本の場面・xgear.CCHudCoreMarkMock 1）: Ric の確認部屋の 3 枚目 = 左の端に留めたコアの方向の印（争奪中 = 金）が味方の列と撃破の札の間に来た瞬間
					if (XGearCCCfg::HudCoreMarkMock() != 0) { Mx = W * 0.07f; My = H * FMath::Clamp(XGearCCCfg::HudCoreMarkMockY(), 0.f, 1.f); Mc = FLinearColor(1.f, 0.78f, 0.28f, 0.92f); }
					// p184: 照準（画面の中央）に重ならない = 中央の近くでは上へずらす
					if (FMath::Abs(Mx - W * 0.5f) < W * 0.07f && FMath::Abs(My - H * 0.5f) < H * 0.09f) { My = H * 0.5f - H * 0.115f; }
					const float Rm = H * 0.011f;
					const FLinearColor Md(0.f, 0.f, 0.02f, 0.75f);
					if (LookIsGlass() && LookIconAt(Mx, My, H * 0.032f, TEXT("U62"), Mc, 0.85f, 0.95f, false))
					{
						// 🔴 §5u-3: 「コア」の字 → コアの印（持ち主の色）+ 距離の数だけ
						LookTextAt(Mx, My + H * 0.020f, FString::Printf(TEXT("%d m"), FMath::RoundToInt(CoreDistM)), LookIsGlass5() ? FLinearColor(0.95f, 0.97f, 1.f, 1.f) : Mc, 1.15f * H / 900.f, 1);   // 見え 5 = 距離の字は白（批評役: 赤の字が桃の結晶に溶ける）・色は印が持つ
					}
					else
					{
					for (int32 Pass = 0; Pass < 2; ++Pass)
					{
						const FLinearColor Cm = Pass == 0 ? Md : Mc;
						const float Tm = Pass == 0 ? 5.f : 2.5f;
						DrawLine(Mx, My - Rm, Mx + Rm, My, Cm, Tm); DrawLine(Mx + Rm, My, Mx, My + Rm, Cm, Tm);
						DrawLine(Mx, My + Rm, Mx - Rm, My, Cm, Tm); DrawLine(Mx - Rm, My, Mx, My - Rm, Cm, Tm);
					}
					LookTextAt(Mx, My + Rm + H * 0.004f, FString::Printf(TEXT("コア %d m"), FMath::RoundToInt(CoreDistM)), Mc, 1.15f * H / 900.f, 1);
					}
				}
			}
			// 🔴 段 7（K10 の B 軸）: 倒した相手の位置に「撃破」の印（割れて離れる菱形 + 名前）。出せたフレームは中央下の板を出さない（2 度言わない）
			bLookKillAnchored = false;
			if (LookIsList() && GXGearCCHudKillMark != 0 && (Me->KillFlashT > 0.f || GXGearCCHudKillMarkAny != 0))
			{
				if (const AXGearCCGameState* GSk = AXGearCCGameState::Get(GetWorld()))
				{
					FString Vn;
					float Kt = -1.f;
					for (int32 i = GSk->KillFeed.Num() - 1; i >= 0; --i) { if ((GSk->KillFeed[i].Killer == Me->NameTag || (GXGearCCHudKillMarkAny != 0 && int32(GSk->KillFeed[i].KillerTeam) == int32(Me->Team))) && GSk->Now() - GSk->KillFeed[i].Time < 3.f) { Vn = GSk->KillFeed[i].Victim; Kt = GSk->Now() - GSk->KillFeed[i].Time; break; } }
					if (!Vn.IsEmpty() && Kt >= 0.f && Kt < 1.8f)
					{
						for (TActorIterator<AXGearCCPawn> Ik(GetWorld()); Ik; ++Ik)
						{
							const AXGearCCPawn* Vk = *Ik;
							if (!Vk || Vk == Me || !Vk->bDead || Vk->NameTag != Vn) { continue; }   // 倒れている機体だけ（全員に見える欄）= 分身の真偽の欄は読まない
							// 🔴 Ric の判定 docs/78 §5m-4: 見通しのある時だけ（状態の効果・撃破の効果と同じ物差し）。見通しが無ければ前どおり中央下の板
							const bool bKmFirst = (Kt < LookKillMarkLastKt);
							if (bKmFirst)
							{
								// 🔴 p182: 倒れた瞬間の位置と見通しを控える（倒れた機体は当たりが切れて位置が動く = 生の位置を追うと数フレームで見通しが切れ、印が板へ戻った）
								LookKillMarkPos = Vk->GetActorLocation();
								bLookKillMarkSeenAtDeath = (Vk->Team == Me->Team) || XGearCCVfx::FoeSeen(GetWorld(), Vk, Me->Team);
							}
							const FVector Sk = Project(LookKillMarkPos + FVector(0.f, 0.f, 60.f));
							const bool bKmOff = (Sk.Z <= 0.f || Sk.X < W * 0.04f || Sk.X > W * 0.96f || Sk.Y < H * 0.08f || Sk.Y > H * 0.92f);
							const bool bKmHid = !bKmOff && !bLookKillMarkSeenAtDeath;
							if (bKmFirst)
							{
								// 計器: 撃破 1 回につき 1 行（決めと累計）。陰性対照 = xgear.CCHudKillMarkLos 0 →「見通しが無いのに出した」が 1 以上
								if (bKmOff) { ++LookKillMarkOffN; }
								else if (bKmHid) { ++LookKillMarkHiddenN; if (GXGearCCHudKillMarkLos == 0) { ++LookKillMarkHiddenShownN; } }
								else { ++LookKillMarkSeenN; }
								UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 撃破の印の決め（xgear.CCHudKillMarkLos %d）: %s = %s ｜ 累計: 見通しが在って相手の位置に出した %d・画面の外 = 板 %d・見通しが無い %d（そのうち相手の位置に出した %d = 0 であるべき）"),
								       GXGearCCHudKillMarkLos, *Vn, bKmOff ? TEXT("画面の外 → 中央下の板") : (bKmHid ? (GXGearCCHudKillMarkLos != 0 ? TEXT("見通しが無い → 中央下の板") : TEXT("🔴 見通しが無いのに相手の位置に出した（陰性対照）")) : TEXT("相手の位置に出した")),
								       LookKillMarkSeenN, LookKillMarkOffN, LookKillMarkHiddenN, LookKillMarkHiddenShownN);
							}
							if (bKmOff || (bKmHid && GXGearCCHudKillMarkLos != 0)) { LookKillMarkLastKt = Kt; break; }
							const float Life = FMath::Clamp(Kt / 1.8f, 0.f, 1.f);
							const float Ak = 1.f - Life * Life;
							const float Pop = FMath::Min(1.f, Kt / 0.25f);
							const float Rk = H * (0.026f + 0.014f * Pop);   // p183: 大きく
							const float Gk = Rk * 0.45f * Pop;   // 4 つの辺が外へ離れる（切り子が砕ける形 = docs/92 §6.3）
							const FLinearColor Kc(1.f, 0.72f, 0.45f, Ak), Kd(0.f, 0.f, 0.02f, 0.75f * Ak);
							if (LookIsParts() && UXGearCCHudWidget::PartTex(FName(TEXT("U65")))) { LookKillMarkAt(Sk.X, Sk.Y, Rk + Gk, Ak); }   // 🔴 β P2: 撃破の印 = 部品 U65（砕ける結晶）
							else for (int32 Pass = 0; Pass < 2; ++Pass)
							{
								const FLinearColor Cc = Pass == 0 ? Kd : Kc;
								const float Th = Pass == 0 ? 9.f : 5.f;   // p183: 太く（白い結晶の前で沈まない）
								DrawLine(Sk.X + Gk, Sk.Y - Rk - Gk, Sk.X + Rk + Gk, Sk.Y - Gk, Cc, Th);
								DrawLine(Sk.X + Rk + Gk, Sk.Y + Gk, Sk.X + Gk, Sk.Y + Rk + Gk, Cc, Th);
								DrawLine(Sk.X - Gk, Sk.Y + Rk + Gk, Sk.X - Rk - Gk, Sk.Y + Gk, Cc, Th);
								DrawLine(Sk.X - Rk - Gk, Sk.Y - Gk, Sk.X - Gk, Sk.Y - Rk - Gk, Cc, Th);
							}
							if (!LookIsGlass())   // 🔴 §5u-3: 見え 4 = 砕けた結晶の印だけ（「撃破」の字と名前は出さない）
							{
								// p183: 字を大きく + 暗い下地（白い結晶の前で読める）
								const FString Ks = FString::Printf(TEXT("撃破  %s"), *Vn);
								const float Ss = 1.9f * H / 900.f, Twk = LookTextW(Ks, Ss), Thk = LookTextH(Ss);
								const float Yk = Sk.Y - Rk - Gk - H * 0.064f;
								LookTileAt(Sk.X - Twk * 0.5f - H * 0.010f, Yk - H * 0.003f, Twk + H * 0.020f, Thk + H * 0.008f, FLinearColor(0.02f, 0.03f, 0.06f, 0.62f * Ak), true);
								LookTextAt(Sk.X, Yk, Ks, Kc, Ss, 1);
							}
							bLookKillAnchored = true;
							{
								// 🔴 HUD4i（計器）: 撃破の印（相手の位置）の出た時と消えた時。歳 = 手元の時計 − 撃破の行の時刻
								const double NowW = FPlatformTime::Seconds();
								if (!GKmOn || Kt < LookKillMarkLastKt)
								{
									GKmOn = true; GKmT0 = NowW; GKmKt0 = Kt;
									UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-KM] 撃破の印 出た: %s ｜ 歳 %.3f 秒・手元の撃破の残り %.3f 秒（2.5 から減る）・役 %d（1 権限 / 3 クライアント）"), *Vn, Kt, Me->KillFlashT, int32(GetNetMode()));
								}
								GKmT1 = NowW; GKmKt1 = Kt; GKmA1 = Ak; GKmFlash1 = Me->KillFlashT;
							}
							if (Kt < LookKillMarkLastKt) { ++LookKillAnchoredN; UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 撃破の印を相手の位置に出した（%s・画面 %.0f, %.0f・累計 %d・見通しが無くて板にした %d）"), *Vn, Sk.X, Sk.Y, LookKillAnchoredN, LookKillMarkHiddenN); }
							LookKillMarkLastKt = Kt;
							break;
						}
					}
					else
					{
						LookKillMarkLastKt = 99.f;
					}
				}
			}
			if (GKmOn && !bLookKillAnchored)
			{
				GKmOn = false;
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-KM] 撃破の印 消えた: 出ていた実時間 %.3f 秒 ｜ 歳 %.3f → %.3f 秒・最後の不透明度 %.2f・最後の手元の撃破の残り %.3f 秒 ｜ この瞬間の手元の撃破の残り %.3f 秒"),
				       GKmT1 - GKmT0, GKmKt0, GKmKt1, GKmA1, GKmFlash1, Me->KillFlashT);
			}
			LookWorldMark(false);   // 🔴 §5v-2: 世界に付く印はここまで
			// 照準（画面の中央）と当たりの印（サーバーから届いた当たり = ClientHit）
			if (!Me->bDead)
			{
				const float Cx = W * 0.5f, Cy = H * 0.5f, Lr = H * 0.012f;
				const FLinearColor Cc = (Me->HitFlashT > 0.f) ? FLinearColor(1.f, 0.9f, 0.4f) : FLinearColor(1.f, 1.f, 1.f, 0.85f);
				DrawLine(Cx - Lr, Cy, Cx - Lr * 0.35f, Cy, Cc, 2.f); DrawLine(Cx + Lr * 0.35f, Cy, Cx + Lr, Cy, Cc, 2.f);
				DrawLine(Cx, Cy - Lr, Cx, Cy - Lr * 0.35f, Cc, 2.f); DrawLine(Cx, Cy + Lr * 0.35f, Cx, Cy + Lr, Cc, 2.f);
				if (Me->HitFlashT > 0.f)
				{
					const float Xr = Lr * (bV2 ? 2.2f : 1.5f);
					DrawLine(Cx - Xr, Cy - Xr, Cx - Xr * 0.5f, Cy - Xr * 0.5f, Cc, 2.5f); DrawLine(Cx + Xr, Cy - Xr, Cx + Xr * 0.5f, Cy - Xr * 0.5f, Cc, 2.5f);
					DrawLine(Cx - Xr, Cy + Xr, Cx - Xr * 0.5f, Cy + Xr * 0.5f, Cc, 2.5f); DrawLine(Cx + Xr, Cy + Xr, Cx + Xr * 0.5f, Cy + Xr * 0.5f, Cc, 2.5f);
				}
				if (bV2)
				{
					// 🔴 段 6 b: 当たりの数 = 照準の右上・大きく・下地つき / 撃破 = 相手の名前つき
					if (Me->HitNumT > 0.f)
					{
						const FString Hn = FString::Printf(TEXT("%d"), FMath::RoundToInt(Me->HitNum));
						const float Sn = ScM * 1.5f, An = FMath::Min(1.f, Me->HitNumT * 2.f);
						double TWn = 0.0, THn = 0.0;
						Canvas->StrLen(F, Hn, TWn, THn);
						if (LookIsList() && bLookHitAtTarget) { }   // 相手の横に出した
						else if (LookIsList() && LookHitNum(Me, Cx + H * 0.036f, Cy - H * 0.078f, H, true)) { }   // P1 VFX 手触り: 新しい出方（照準の右上）
						else if (LookIsList())
						{
							LookTileAt(Cx + H * 0.030f, Cy - H * 0.074f, LookTextW(Hn, Sn) + H * 0.018f, LookTextH(Sn) + H * 0.006f, FLinearColor(0.02f, 0.03f, 0.06f, 0.55f * An), true);
							LookTextAt(Cx + H * 0.039f, Cy - H * 0.071f, Hn, FLinearColor(1.f, 0.93f, 0.5f, An), Sn, 0);
						}
						else {
						DrawRect(FLinearColor(0.02f, 0.03f, 0.06f, 0.5f * An), Cx + H * 0.030f, Cy - H * 0.072f, float(TWn) * Sn + H * 0.016f, float(THn) * Sn + H * 0.006f);
						FCanvasTextItem Tn(FVector2D(Cx + H * 0.038f, Cy - H * 0.069f), FText::FromString(Hn), F, FLinearColor(1.f, 0.93f, 0.5f, An));
						Tn.Scale = FVector2D(Sn, Sn);
						Tn.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
						Canvas->DrawItem(Tn); }
					}
					if (Me->KillFlashT > 0.f)
					{
						FString Kn = TEXT("撃破"), Kv;
						int32 Kvt = 1 - Me->Team;
						for (int32 i = GSm->KillFeed.Num() - 1; i >= 0; --i) { if (GSm->KillFeed[i].Killer == Me->NameTag && GSm->Now() - GSm->KillFeed[i].Time < 3.f) { Kn = FString::Printf(TEXT("撃破  %s"), *GSm->KillFeed[i].Victim); Kv = GSm->KillFeed[i].Victim; Kvt = GSm->KillFeed[i].VictimTeam; break; } }
						const float Sk = ScM * 1.6f;
						double TWk = 0.0, THk = 0.0;
						Canvas->StrLen(F, Kn, TWk, THk);
						if (LookIsList() && bLookKillAnchored) { }   // 🔴 段 7: 相手の位置に出した（2 度言わない）
						else if (LookIsGlass()) { if (!XGearCCCfg::Hud3Live()) { LookKillPopAt(Cx, H * 0.722f, Kv, Kvt, Me->Team); } }   // 🔴 tune6 段 4b: HUD3 = 中央の撃破の札は出さない（声と音は TickSounds = そのまま）/ 前の HUD =   // 🔴 §5u-3: 砕けた結晶 + 倒した相手の紋章（字なし）
						else if (LookIsList())
						{
							const float Wk2 = LookTextW(Kn, Sk);
							LookTileAt(Cx - Wk2 * 0.5f - H * 0.016f, H * 0.700f, Wk2 + H * 0.032f, LookTextH(Sk) + H * 0.012f, FLinearColor(0.015f, 0.025f, 0.055f, 0.70f), true);   // 中央下（docs/89 §7.2）・ほかの板と同じ色
							LookTextAt(Cx, H * 0.705f, Kn, FLinearColor(1.f, 0.72f, 0.45f), Sk, 1);
						}
						else {
						DrawRect(FLinearColor(0.08f, 0.02f, 0.01f, 0.55f), Cx - float(TWk) * Sk * 0.5f - H * 0.014f, H * 0.385f - H * 0.004f, float(TWk) * Sk + H * 0.028f, float(THk) * Sk + H * 0.008f);
						FCanvasTextItem Tk(FVector2D(Cx - float(TWk) * Sk * 0.5f, H * 0.385f), FText::FromString(Kn), F, FLinearColor(1.f, 0.6f, 0.35f));
						Tk.Scale = FVector2D(Sk, Sk);
						Tk.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
						Canvas->DrawItem(Tk); }
					}
				}
				else
				{
				if (Me->HitNumT > 0.f) { Mid(0.5f + 0.035f, FString::Printf(TEXT("%d"), FMath::RoundToInt(Me->HitNum)), FLinearColor(1.f, 0.9f, 0.4f, FMath::Min(1.f, Me->HitNumT * 2.f))); }
				if (Me->KillFlashT > 0.f) { Mid(0.5f + 0.07f, FString(TEXT("撃破")), FLinearColor(1.f, 0.5f, 0.3f)); }
				}
			}
		}
	}
	const float Sc = FMath::Max(1.f, H / 720.f);            // 文字の大きさは画面の高さに比例
	const float X = W * 0.015f;
	float Y = H * 0.02f;
	const float Line = H * 0.026f;
	auto Put = [&](const FString& S, const FLinearColor& C)
	{
		if (Me->MaxHP > 0.f || XGearCCFlow::Stage() != XGearCCFlow::EStage::Off) { return; }   // 🔴 段 3: 試合のとき・🔴 段 6: 導線の間は確認部屋の文字（左上）を出さない
		FCanvasTextItem T(FVector2D(X, Y), FText::FromString(S), F, C);
		T.Scale = FVector2D(Sc, Sc);
		T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.85f));
		Canvas->DrawItem(T);
		Y += Line;
	};
	const FLinearColor Dim(0.72f, 0.76f, 0.82f), Txt(0.93f, 0.95f, 0.97f);
	// 盤面の名前は配置ファイルの param board_label（C-2N-B: 新盤面で「盤面 A」と出ていた。無ければ盤面 A = 従来の表示）
	const FString* BL = CCB->Params.Find(TEXT("board_label"));
	Put(FString::Printf(TEXT("CORE CONQUEST — 確認部屋（%s）"), BL ? **BL : TEXT("盤面 A")), Txt);
	Put(FString::Printf(TEXT("役割 %s ｜ 速さ %.1f / %.1f m/s ｜ 舵 %.0f °/s ｜ 船体 %.2f × %.2f m"),
	                    Roles[Me->RoleIdx].Name, Me->SpeedMps(), Me->Move->VMaxMps, Me->Move->YawRateDeg,
	                    Me->HullLenM, Me->HullWidM), Txt);
	Put(FString::Printf(TEXT("チーム色（%s）: 青 = チーム %s〔%s〕/ 赤 = チーム %s ｜ 自チーム = %s ｜ 口 xgear.CCTeamColor（0 ランダム・1 自チーム青・2 自チーム赤）"), XGearCCCfg::TeamColorAbs() ? TEXT("実際の色") : TEXT("相対色"), XGearCCCfg::ColorTeam(GetWorld()) == 0 ? TEXT("A") : TEXT("B"), BlueCands[XGearCCCfg::BlueCandIdx()].Name, XGearCCCfg::ColorTeam(GetWorld()) == 0 ? TEXT("B") : TEXT("A"), XGearCCCfg::TeamIsBlue(Me->Team, Me->Team) ? TEXT("青") : TEXT("赤")), Txt);
	// 🔴 C-4H: 挙動の組・エイムの組（確認部屋で乗り比べる）
	{
		const UXGearCCMovement* Mv = Me->Move;
		const float Rc = Mv->DesignTurnRadiusM(Mv->VMaxMps, Mv->VMaxMps);
		Put(FString::Printf(TEXT("挙動の組 %s ｜ 最高速 %.1f（ブースト %.1f）m/s ・ 旋回半径 %.1f m（最高速）｜ ブースト %s %3.0f%%"),
		                    XGearCCCfg::Hand().Name, Mv->VMaxMps, Mv->HasBoost() ? Mv->BoostVMaxMps : Mv->VMaxMps, Rc,
		                    Mv->bBoosting ? TEXT("点火") : (Mv->bBoostLock ? TEXT("空（Shift を離す）") : TEXT("　　")), Mv->BoostMeter * 100.f), Txt);
		Put(FString::Printf(TEXT("エイムの組 %s ｜ 感度 %.3f °/カウント（段 %d）・追従 %.2f s ｜ 照準 左右 %+.0f° 上下 %+.0f°%s"),
		                    XGearCCCfg::Aim().Name, XGearCCCfg::AimSensDeg(), XGearCCCfg::AimSensStep(), XGearCCCfg::AimTauSec(), Me->AimYawOffDeg, Me->AimPitchDeg,
		                    (XGearCCCfg::Aim().Mode == 2) ? (Me->bAimNoseLock ? TEXT("（船首に付いている）") : TEXT("（向きを保っている）")) : TEXT("")), Txt);
	}
	// 🔴 C-4H 段 2: 自由アングル（Shift）の設定と状態
	if (XGearCCCfg::Aim().Mode == 0)
	{
		Put(TEXT("自由アングル（Shift）: エイムの組 0（前）には無い = Shift は何もしない"), Txt);
	}
	else
	{
		Put(FString::Printf(TEXT("自由アングル（Shift）: %s ・ 離したとき %s ・ 数 = %s（感度 %.3f °/カウント）｜ いま %s"),
		                    XGearCCCfg::FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"), XGearCCCfg::FreeLookReturnName(XGearCCCfg::FreeLookReturn()),
		                    XGearCCCfg::FreeLookNums() == 1 ? TEXT("照準と同じ") : TEXT("保持の組"), XGearCCCfg::FreeLookSens(), Me->FreeLookStateName()), Txt);
	}
	// 🔴 2026-11-24: CC の入口（xgear.CCFront 1）では部屋の Esc = CC のタイトルへ（XGearShell.cpp の RequestBack）
	Put((XGearCCFlow::Front() && XGearShellCCFrontSession()) ? TEXT("W / S 前後 ・ A / D 舵 ・ Space ブースト ・ B ブレーキ ・ Shift 自由アングル（進行方向を固定）・ マウス 照準 ・ 中クリック 照準を船首へ ・ Esc タイトルへ")
	                         : TEXT("W / S 前後 ・ A / D 舵 ・ Space ブースト ・ B ブレーキ ・ Shift 自由アングル（進行方向を固定）・ マウス 照準 ・ 中クリック 照準を船首へ ・ Esc ステージ選択へ"), Dim);
	Put(TEXT("1 2 3 青の候補 ・ 4 役割 ・ 5 色見本（出撃点へ戻り、前に並ぶ） ・ 6 コアの灯 ・ R 出撃点へ"), Dim);
	Put(TEXT("7 採用の組 ↔ 前 ・ 8 挙動 2 ↔ 3 ・ 9 エイムの組 ・ 0 感度の段 ・ T 自由アングルの方式 ・ Y 離したときの戻り方 ・ U 自由アングルの数 ・ H 落とし口の練習（盤面 B）"), Dim);
	if (XGearCCExt::NumBridges() > 0 || XGearCCExt::NumPlaceholders() > 0)
	{
		// 🔴 C-2P: 増築の確認（可動橋の姿・仮の形の数）
		const float Up = XGearCCExt::BridgeUpFrac(0);
		Put(FString::Printf(TEXT("可動橋 %d 本: %s（xgear.CCBridge 0 立つ / 1 倒れた姿 / 2 倒す）・仮の形 %d 個 = 黄の札（xgear.CCPlaceholder 0 で消す）"),
		                    XGearCCExt::NumBridges(), Up < 0.f ? TEXT("—") : (Up <= 0.001f ? TEXT("倒れた姿") : (Up >= 0.999f ? TEXT("立った姿") : TEXT("動いている"))),
		                    XGearCCExt::NumPlaceholders()), Dim);
	}
	if (!bV2) { XGearCCExt::DrawLabels(Canvas, GetOwningPlayerController()); }   // 🔴 段 6 b: 仮の札（作業用の字）は試合に出さない（確認部屋では出る）
	// ════ 🔴 C-4H: 照準（画面の中心 = カメラの向き）・船首の印・ブーストの計器。製品の表示（エイムの組が 1 以上のとき）════
	//   色 = 中立の冷白（チーム色・金・黄は使わない）。寸法は画面の高さに対する比（絶対 px で持たない = docs/64）
	if (XGearCCCfg::Aim().Mode != 0)
	{
		const FLinearColor Ret(0.92f, 0.95f, 1.0f, 0.85f), Sh(0.f, 0.f, 0.f, 0.55f);
		const float Cx = W * 0.5f, Cy = H * 0.5f, G = H * 0.008f, L = H * 0.014f, Th = FMath::Max(1.f, H / 540.f);
		auto Seg = [&](float X0, float Y0, float X1, float Y1, const FLinearColor& C, float T)
		{
			FCanvasLineItem Ln(FVector2D(X0, Y0), FVector2D(X1, Y1));
			Ln.SetColor(C); Ln.LineThickness = T;
			Canvas->DrawItem(Ln);
		};
		const float D4[4][4] = { { -G - L, 0.f, -G, 0.f }, { G, 0.f, G + L, 0.f }, { 0.f, -G - L, 0.f, -G }, { 0.f, G, 0.f, G + L } };
		// 🔴 Ric 2026-12-10（docs/94 §2.12）: 照準 = 部品（自分のロールの形・色 = 自分のチーム）。位置は画面の中心のまま（狙いの決まり = 動かさない）。
		//    絵の狙いの点は板の真ん中に在る（道具が 1 枚ずつ測って置いた）・一辺は偶数の画素 = 板の真ん中が中心の画素の境に乗る。当たりの印・右クリックの線・被弾の弧は前のまま（別の所で描く）
		bool bPartX = false;
		if (Me->bDead && XGearCCCfg::Hud3Live()) { bPartX = true; }   // 🔴 tune6 段 4b: 復帰待ちの間は照準を描かない（輪の中の数字に重なる・完成の画にも無い）/ 前の HUD = 前のまま
		else if (GXGearCCHudMatchParts != 0 && LookIsGlass5())
		{
			if (UTexture2D* TxX = XGearCCHudMatchTex(0, XGearCCHudArtCol(Me->Team, Me->Team), Me->RoleIdx))
			{
				// 🔴 tune6 段 4a: v5 = 画 256 × 256 の真ん中が狙う点・大きさ = 画 × xgear.CCHudXhair5（既定 0.35 = 1600 × 900 で約 90 px）。一辺は偶数の画素
				const float Sx = XGearCCHudV5() ? 2.f * FMath::RoundToFloat(256.f * XGearCCCfg::HudXhair5() * (H / 900.f) * 0.5f) : 2.f * FMath::RoundToFloat(H * 0.105f * FMath::Clamp(GXGearCCHudXhairK, 0.3f, 3.f) * 0.5f);
				XGearCCHudTexTileSh(Canvas, TxX, Cx - Sx * 0.5f, Cy - Sx * 0.5f, Sx, Sx, 0.f, 0.f, 1.f, 1.f, FLinearColor::White, FMath::Max(1.f, FMath::RoundToFloat(H / 720.f)));
				bPartX = true;
				++GXGearCCHudMatchN[0];
				// 記録（10 秒ごと・世界が替わると時刻が 0 へ戻る = 小さくなったら数え直す）
				static double NextLog = 0.0;
				const double NowL = GetWorld()->GetTimeSeconds();
				if (NowL < NextLog - 11.0) { NextLog = 0.0; }
				if (NowL >= NextLog)
				{
					NextLog = NowL + 10.0;
					UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 試合中の HUD の部品（xgear.CCHudMatchParts %d・色の決め方 xgear.CCHudTeamArt %d）: 照準 = 役 %d・%s の絵・一辺 %.0f px（画面 %.0f × %.0f・中心 %.1f, %.1f）｜ この 10 秒: 照準 %d フレーム・敵の印 %d・体力の棒 %d・前の線の形の敵の印 %d ｜ 部品を描く呼びの重さ（ゲームスレッド）= 1 フレームあたり %.4f ms"),
						GXGearCCHudMatchParts, GXGearCCHudTeamArt, int32(Me->RoleIdx), XGearCCHudArtCol(Me->Team, Me->Team) == 0 ? TEXT("青") : TEXT("赤"), Sx, W, H, Cx, Cy, GXGearCCHudMatchN[0], GXGearCCHudMatchN[1], GXGearCCHudMatchN[2], GXGearCCHudMatchN[3], GXGearCCHudMatchSec * 1000.0 / double(FMath::Max(1, GXGearCCHudMatchN[0])));
					GXGearCCHudMatchN[0] = GXGearCCHudMatchN[1] = GXGearCCHudMatchN[2] = GXGearCCHudMatchN[3] = 0;
					GXGearCCHudMatchSec = 0.0;
				}
			}
		}
		if (bPartX) { }
		else if (LookIsGlass5())
		{
			// 🔴 見え 5（お手本の照準）= 細い輪 + 外へ 4 本の短い線（真ん中は空ける）。位置は画面の中心のまま（狙いの決まり = 動かさない）
			const float Rr = H * 0.016f, T0 = H * 0.020f, T1 = H * 0.028f;
			for (int32 Pass = 0; Pass < 2; ++Pass)
			{
				const FLinearColor Cc = Pass == 0 ? Sh : Ret;
				const float Tt = Pass == 0 ? Th + 2.f : Th;
				for (int32 k = 0; k < 24; ++k)
				{
					const float A0 = UE_TWO_PI * float(k) / 24.f, A1 = UE_TWO_PI * float(k + 1) / 24.f;
					Seg(Cx + FMath::Cos(A0) * Rr, Cy + FMath::Sin(A0) * Rr, Cx + FMath::Cos(A1) * Rr, Cy + FMath::Sin(A1) * Rr, Cc, Tt);
				}
				Seg(Cx - T1, Cy, Cx - T0, Cy, Cc, Tt); Seg(Cx + T0, Cy, Cx + T1, Cy, Cc, Tt); Seg(Cx, Cy - T1, Cx, Cy - T0, Cc, Tt); Seg(Cx, Cy + T0, Cx, Cy + T1, Cc, Tt);
			}
		}
		else
		{
		for (int32 i = 0; i < 4; ++i) { Seg(Cx + D4[i][0], Cy + D4[i][1], Cx + D4[i][2], Cy + D4[i][3], Sh, Th + 2.f); }
		for (int32 i = 0; i < 4; ++i) { Seg(Cx + D4[i][0], Cy + D4[i][1], Cx + D4[i][2], Cy + D4[i][3], Ret, Th); }
		}
		// 🔴 C-4H 段 2: 自由アングルの間 = 照準の下に「進行方向を固定」の札（製品の表示・入っている間だけ）
		if (Me->IsFreeLookLocked() && LookIsGlass())
		{
			// 🔴 §5u-3: 「自由アングル・進行方向を固定」の字 → 照準の下の錠の印（入っている間だけ）
			const float Lw = H * 0.016f, Lh = H * 0.012f, Ly = Cy + H * 0.040f, Rr = Lw * 0.32f;
			for (int32 Pass = 0; Pass < 2; ++Pass)
			{
				const FLinearColor Cc = Pass == 0 ? Sh : Ret;
				const float Tt = Pass == 0 ? Th + 2.f : Th;
				Seg(Cx - Lw * 0.5f, Ly, Cx + Lw * 0.5f, Ly, Cc, Tt); Seg(Cx + Lw * 0.5f, Ly, Cx + Lw * 0.5f, Ly + Lh, Cc, Tt);
				Seg(Cx + Lw * 0.5f, Ly + Lh, Cx - Lw * 0.5f, Ly + Lh, Cc, Tt); Seg(Cx - Lw * 0.5f, Ly + Lh, Cx - Lw * 0.5f, Ly, Cc, Tt);
				for (int32 k = 0; k < 6; ++k)
				{
					const float A0 = UE_PI + UE_PI * float(k) / 6.f, A1 = UE_PI + UE_PI * float(k + 1) / 6.f;
					Seg(Cx + FMath::Cos(A0) * Rr, Ly + FMath::Sin(A0) * Rr * 1.3f, Cx + FMath::Cos(A1) * Rr, Ly + FMath::Sin(A1) * Rr * 1.3f, Cc, Tt);
				}
			}
		}
		else if (Me->IsFreeLookLocked())
		{
			const FString Lab = TEXT("自由アングル ・ 進行方向を固定");   // 🔴 段 2 p23: 固定は押している間だけ = 札も入っている間だけ
			float TW = 0.f, TH = 0.f;
			Canvas->TextSize(F, Lab, TW, TH, Sc, Sc);
			FCanvasTextItem T(FVector2D(Cx - 0.5f * TW, Cy + H * 0.035f), FText::FromString(Lab), F, Ret);
			T.Scale = FVector2D(Sc, Sc);
			T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.85f));
			Canvas->DrawItem(T);
		}
		// 船首の印: 船首の 60m 先の点を画面へ写す（照準と船首がずれているとき、船体がどちらを向いているかが読める）。画面の外 = 端に寄せる
		if (APlayerController* PC = GetOwningPlayerController())
		{
			const FVector Nose = Me->GetActorLocation() + Me->GetActorForwardVector() * 6000.f;
			FVector2D Sp;
			const bool bOn = PC->ProjectWorldLocationToScreen(Nose, Sp, false);
			const float Rel = Me->ViewYawRelDeg();
			float Nx = bOn ? float(Sp.X) : (Rel > 0.f ? 0.f : W);     // 照準が右へずれている = 船首は画面の左
			if (FMath::Abs(Rel) > 100.f) { Nx = (Rel > 0.f) ? 0.f : W; }
			Nx = FMath::Clamp(Nx, W * 0.03f, W * 0.97f);
			const float Ny = H * 0.60f, S2 = H * 0.012f;
			if (FMath::Abs(Rel) > 1.5f)
			{
				Seg(Nx - S2, Ny + S2, Nx, Ny, Sh, Th + 2.f); Seg(Nx, Ny, Nx + S2, Ny + S2, Sh, Th + 2.f);
				Seg(Nx - S2, Ny + S2, Nx, Ny, Ret, Th); Seg(Nx, Ny, Nx + S2, Ny + S2, Ret, Th);
				if (LookIsList() && !LookIsGlass()) { LookTextAt(Nx, Ny + S2 * 1.4f, TEXT("機首"), FLinearColor(0.92f, 0.95f, 1.f, 0.9f), 1.f, 1); }   // §5u-3: 見え 4 = 字を消す（山形の印だけ）   // 批評役 4 ラウンド目: 何の印かを書く
			}
		}
	}
	// ブーストの計器（画面の下・中央）。ブーストのある組だけ
	if (Me->Move && Me->Move->HasBoost() && !bV2 && !XGearCCFlow::IsMenu())   // 🔴 段 6 b: 試合ではスキルの枠の上へ（名前つき）。🔴 2026-11-24: 画面の段（ロール選択の間は HP が 0 = bV2 が偽）に下の棒が透けて出ていた = 出さない
	{
		const float BW = W * 0.16f, BH = H * 0.010f, BX = W * 0.5f - BW * 0.5f, BY = H * 0.90f;
		FCanvasTileItem Bg(FVector2D(BX - 2.f, BY - 2.f), FVector2D(BW + 4.f, BH + 4.f), FLinearColor(0.f, 0.f, 0.f, 0.45f));
		Bg.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Bg);
		const bool bLow = Me->Move->BoostMeter < Me->Move->BoostMinStart || Me->Move->bBoostLock;
		FCanvasTileItem Fg(FVector2D(BX, BY), FVector2D(BW * FMath::Clamp(Me->Move->BoostMeter, 0.f, 1.f), BH),
		                   bLow ? FLinearColor(0.55f, 0.58f, 0.64f, 0.9f) : (Me->Move->bBoosting ? FLinearColor(1.f, 1.f, 1.f, 0.95f) : FLinearColor(0.85f, 0.88f, 1.0f, 0.9f)));
		Fg.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Fg);
		// 点火に要る量の印
		FCanvasLineItem Mk(FVector2D(BX + BW * Me->Move->BoostMinStart, BY - 3.f), FVector2D(BX + BW * Me->Move->BoostMinStart, BY + BH + 3.f));
		Mk.SetColor(FLinearColor(0.f, 0.f, 0.f, 0.8f));
		Canvas->DrawItem(Mk);
	}
}

// ════ 🔴 段 6: CORE CONQUEST の導線の画面（docs/89 §5・§8）= ロール選択・秒読み・抜ける確認・リザルト ════
//   🔴 見やすさ（大きさ・色・並び）は決めない = 段 6 の残り。寸法は画面の比（docs/64）。キーを読むのは GameMode。
void AXGearCCHUD::DrawFlowOverlay(AXGearCCPawn* Me)
{
	using namespace XGearCCFlow;
	const EStage St = Stage();
	if (St != EStage::RoleSelect) { DrawH4MeetingOverlay(Me); }   // 🔴 HUD4 段 D: 見本の場面 5・出撃の後の消える動き
	if (St == EStage::Off || !Canvas || !Me || !GEngine) { return; }
	UFont* F = XGearCCCfg::HudFont();   // 🔴 段 6: 書体を明示（日本語 = DroidSansFallback か置き場の書体）
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sc = FMath::Max(1.f, H / 720.f);
	const FLinearColor Wt(0.95f, 0.96f, 0.98f), Dim(0.70f, 0.74f, 0.80f), Acc(1.f, 0.85f, 0.45f);
	// 🔴 Ric 2026-11-24（docs/94 の古い枠と紋章の撤廃）: 枠が要る画面（ロール選択の札・決着の帯）= 当面は試合と同じガラスの板（見え 4 の板）。U81〜U89 が届いたら差し替える。
	//    ガラスの板は UMG（後ろをぼかす）= キャンバスの上に描かれる → ロール選択とリザルトは字も板も描く一覧へ入れる（LookOverlayBegin = この画面だけの一覧）。
	//    一覧が無い見え（xgear.CCHudLook 0・1）はキャンバスの前の形
	const bool bGlassUI = LookIsList() && IsMenu();   // 2026-11-24: 画面の段は全部（タイトル・試合の用意・設定・ロール選択・リザルト）
	if (bGlassUI) { LookOverlayBegin(); }
	auto Text = [&](float X, float Y, const FString& S, const FLinearColor& C, float K, bool bCenter)
	{
		if (bGlassUI) { LookTextAt(X, Y, S, C, Sc * K, bCenter ? 1 : 0); return; }
		FCanvasTextItem T(FVector2D(X, Y), FText::FromString(S), F, C);
		T.Scale = FVector2D(Sc * K, Sc * K);
		T.bCentreX = bCenter;
		T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
		Canvas->DrawItem(T);
	};
	auto Box = [&](float X, float Y, float Bw, float Bh, const FLinearColor& C)
	{
		if (bGlassUI) { LookTileAt(X, Y, Bw, Bh, C, false); return; }
		FCanvasTileItem Ti(FVector2D(X, Y), FVector2D(Bw, Bh), C);
		Ti.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Ti);
	};
	const AXGearCCGameState* GSf = AXGearCCGameState::Get(GetWorld());
	const int32 Mine = Me->Team;
	const FLinearColor GlassE(0.80f, 0.92f, 1.0f, 0.72f);   // ガラスの板の縁（見え 5 と同じ冷たい白）
	// 🔴 Ric 2026-11-24（指示 9）: CC の入口の画面（タイトル・試合の用意・設定）= 試合と同じ言葉（暗い藍のガラスの板・細い光の縁・字は少なく）= XGearCCHUDLook.cpp の DrawFrontMenu
	if (IsFrontMenu())
	{
		if (bGlassUI) { DrawFrontMenu(int32(St), Me); }
		else { Box(0.f, 0.f, W, H, FLinearColor(0.02f, 0.03f, 0.05f, 0.92f)); Text(W * 0.5f, H * 0.45f, TEXT("CORE CONQUEST（xgear.CCHudLook 2 以上で入口の画面が出る）"), Wt, 1.2f, true); }
		return;
	}
	if (St == EStage::RoleSelect && XGearCCCfg::Meet() != 0 && bGlassUI && XGearCCCfg::Hud4() != 0)   // 🔴 HUD4 段 D: 作戦会議（前のロール選択を置き換える）
	{
		HudListTop.Reset();
		HudListStore.Reset();
		DrawH4Meeting(Me, 0.f);
		return;
	}
	if (St == EStage::RoleSelect)
	{
		Box(0.f, 0.f, W, H, FLinearColor(0.02f, 0.03f, 0.05f, 0.72f));
		Text(W * 0.5f, H * 0.08f, TEXT("ロールを選ぶ（1〜5）"), Wt, 1.6f, true);
		Text(W * 0.5f, H * 0.15f, TEXT("同じチームでロールは被らない ・ 選んだロールを持つ味方の bot は、空いた役へ譲る"), Dim, 1.f, true);
		// 札 = ガラスの板 + 上の真ん中に役の印（右クリックの絵）。字は印の下から（Oy）・間は少し詰める（Ky）
		const float Cw = W * 0.17f, Ch = H * (bGlassUI ? 0.62f : 0.56f), Gap = W * 0.012f;
		const float Oy = bGlassUI ? H * 0.072f : 0.f, Ky = bGlassUI ? 0.92f : 1.f;
		TArray<FBox2D> HitB;
		TArray<int32> HitA;
		const float X0 = W * 0.5f - (5.f * Cw + 4.f * Gap) * 0.5f, Y0 = H * (bGlassUI ? 0.19f : 0.22f);
		static const TCHAR* Lab[4] = { TEXT("火力"), TEXT("耐久"), TEXT("機動"), TEXT("支援") };
		for (int32 r = 0; r < 5; ++r)
		{
			const float Xc = X0 + float(r) * (Cw + Gap);
			if (bGlassUI)
			{
				LookGlassAt(Xc, Y0, Cw, Ch, H * 0.014f, GlassE);
				LookInPlateBegin(Xc, Y0, Cw, Ch);   // 🔴 監査（Ric 2026-11-25 の 4）: 札の字・印・棒 = 札の箱の内（書体を替えて出ないか）
				const float Es = H * 0.058f;   // 役の印 = 札の上の真ん中（番号と役の名の行の上）
				LookIconAt(Xc + Cw * 0.5f, Y0 + H * 0.040f, Es, LookRoleMark(r), FLinearColor::White, 0.f, 1.f, false);
			}
			else { Box(Xc, Y0, Cw, Ch, FLinearColor(0.08f, 0.10f, 0.14f, 0.92f)); }
			HitB.Add(FBox2D(FVector2D(Xc, Y0), FVector2D(Xc + Cw, Y0 + Ch)));   // 🔴 段 6 ①: クリックの枠
			HitA.Add(r + 1);
			if (bGlassUI) { Text(Xc + Cw * 0.12f, Y0 + Oy + H * 0.004f, FString::Printf(TEXT("%d"), r + 1), Acc, 1.25f, true); }   // 番号 = 名前の左
			else { Text(Xc + Cw * 0.5f, Y0 + H * 0.012f, FString::Printf(TEXT("%d"), r + 1), Acc, 1.6f, true); }
			Text(Xc + Cw * 0.5f, Y0 + Oy + H * (bGlassUI ? 0.004f : 0.065f), Roles[r].Name, Wt, 1.25f, true);
			Text(Xc + Cw * 0.5f, Y0 + Oy + H * (bGlassUI ? 0.044f : 0.105f), RoleLine(r), Dim, 1.f, true);
			static const TCHAR* Keys[3] = { TEXT("Q"), TEXT("E"), TEXT("F") };
			for (int32 k = 0; k < 3; ++k) { Text(Xc + Cw * (bGlassUI ? 0.12f : 0.07f), Y0 + Oy + H * ((bGlassUI ? 0.090f : 0.155f) + 0.038f * Ky * float(k)), FString::Printf(TEXT("%s  %s"), Keys[k], RoleSkillW(GetWorld(), r, k)), Wt, 0.92f, false); }
			Text(Xc + Cw * (bGlassUI ? 0.12f : 0.07f), Y0 + Oy + H * (bGlassUI ? 0.200f : 0.27f), FString::Printf(TEXT("特性  %s"), RoleTrait(r)), Dim, 0.88f, false);
			const float Vals[4] = { Roles[r].Fire * XGearCCCfg::BalDmgK(r), Roles[r].Dur, Roles[r].Mob, Roles[r].Sup };   // 🔴 監査 段 7 a L-2: 火力の棒は数の調整の倍率を追う
			for (int32 k = 0; k < 4; ++k)
			{
				const float By = Y0 + Oy + H * ((bGlassUI ? 0.248f : 0.33f) + 0.04f * Ky * float(k));
				Text(Xc + Cw * 0.07f, By, Lab[k], Dim, 0.88f, false);
				const float Bx = Xc + Cw * 0.34f, Bw = Cw * 0.58f;
				Box(Bx, By + H * 0.007f, Bw, H * 0.012f, FLinearColor(0.20f, 0.22f, 0.26f, 0.9f));
				Box(Bx, By + H * 0.007f, Bw * FMath::Clamp(Vals[k] / 1.6f, 0.f, 1.f), H * 0.012f, FLinearColor(0.55f, 0.75f, 1.f, 0.95f));
			}
			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
			{
				if (*It != Me && !It->IsPlayerControlled() && It->Team == Mine && It->RoleIdx == r)
				{
					Text(Xc + Cw * 0.5f, Y0 + Ch - H * (bGlassUI ? 0.115f : 0.045f), FString::Printf(TEXT("選ぶと %s（bot）が譲る"), *It->NameTag), Dim, 0.85f, true);
					break;
				}
			}
			if (bGlassUI) { LookInPlateEnd(); }
		}
		// 🔴 docs/93 P0-3（Ric 2026-11-22）: bot の強さ = 味方と相手を別々に（既定 = どちらも普通）。色だけで伝えない = 選んだ札に ◆
		//    🔴 2026-11-24: CC の入口（xgear.CCFront 1）では「試合の用意」の画面で選ぶ = ロール選択には出さない
		if (GetWorld() && GetWorld()->GetNetMode() != NM_Client && !Front())
		{
			const FXGearSettings& Bs = XGearSettings();
			static const TCHAR* Ln[3] = { TEXT("弱い"), TEXT("普通"), TEXT("強い") };
			const float Bw = W * 0.085f, Bh = H * 0.038f, Bg = W * 0.008f, Bx0 = W * 0.5f - (3.f * Bw + 2.f * Bg) * 0.5f + W * 0.07f;
			for (int32 Row = 0; Row < 2; ++Row)
			{
				const float By = H * ((bGlassUI ? 0.828f : 0.800f) + 0.047f * float(Row));
				const int32 Forced = BotLevelForced(Row == 0 ? Mine : 1 - Mine);   // 監査 β P0 L-3: 試しの口 xgear.CCBotLevelA / B が効いている = 実際の強さを出す（計器に嘘を出さない）
				const int32 Sel = Forced >= 0 ? Forced : FMath::Clamp(Row == 0 ? Bs.BotLevelAlly : Bs.BotLevelFoe, 0, 2);
				const FLinearColor Tc = XGearCCCfg::TeamColor(Row == 0 ? Mine : 1 - Mine, Mine);
				Text(Bx0 - W * 0.175f, By + H * 0.004f, Row == 0 ? TEXT("味方の bot の強さ（Z）") : TEXT("相手の bot の強さ（X）"), Wt, 1.f, false);
				if (Forced >= 0) { Text(Bx0 + 3.f * (Bw + Bg) + W * 0.004f, By + H * 0.004f, TEXT("試しの口が効いている（画面の選びは効かない）"), Acc, 0.88f, false); }
				for (int32 k = 0; k < 3; ++k)
				{
					const float Bx = Bx0 + float(k) * (Bw + Bg);
					const bool bOn = (k == Sel);
					if (bGlassUI)
					{
						// ガラスの札（ぼかさない = 軽い）: 選んだ札 = チームの色の地と縁 / ほか = 淡い縁
						LookGlassAt(Bx, By, Bw, Bh, H * 0.008f, bOn ? FLinearColor(Tc.R, Tc.G, Tc.B, 0.95f) : FLinearColor(0.70f, 0.78f, 0.90f, 0.35f), bOn ? 0.85f : 0.55f, false,
						            bOn ? FLinearColor(Tc.R * 0.45f, Tc.G * 0.45f, Tc.B * 0.45f, 1.f) : FLinearColor(0.010f, 0.016f, 0.045f, 1.f));
					}
					else
					{
						Box(Bx, By, Bw, Bh, bOn ? FLinearColor(Tc.R * 0.55f, Tc.G * 0.55f, Tc.B * 0.55f, 0.95f) : FLinearColor(0.10f, 0.12f, 0.16f, 0.92f));
						if (bOn) { Box(Bx, By, Bw, H * 0.003f, FLinearColor(Tc.R, Tc.G, Tc.B, 1.f)); }
					}
					Text(Bx + Bw * 0.5f, By + H * 0.004f, bOn ? FString::Printf(TEXT("◆ %s"), Ln[k]) : FString(Ln[k]), bOn ? Wt : Dim, 1.f, true);
					HitB.Add(FBox2D(FVector2D(Bx, By), FVector2D(Bx + Bw, By + Bh)));
					HitA.Add((Row == 0 ? 21 : 31) + k);
				}
			}
		}
		Text(W * 0.5f, H * (bGlassUI ? (Front() ? 0.865f : 0.938f) : 0.925f), KeptRole() >= 0 ? FString(TEXT("同じロールで出撃する…"))
		     : FString(Front() ? TEXT("1〜5 か カードをクリック = 選んで出撃（秒読み 5 秒）  ／  Esc = 戻る") : TEXT("1〜5 か カードをクリック = 選んで出撃（秒読み 5 秒）  ／  Esc = タイトルへ")), Dim, 1.f, true);
		SetHits(HitB, HitA);
		return;
	}
	if (St == EStage::Live && GSf)
	{
		if (GSf->Phase == EXGearCCPhase::PreMatch && GSf->PreEndTime > 0.f)
		{
			const int32 N = FMath::Max(1, FMath::CeilToInt(GSf->PreEndTime - GSf->Now()));
			Text(W * 0.5f, H * 0.30f, FString::Printf(TEXT("%d"), N), Wt, 4.f, true);
			Text(W * 0.5f, H * 0.47f, FString::Printf(TEXT("出撃まで ・ %s"), Roles[FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1)].Name), Dim, 1.2f, true);
		}
		if (LeaveConfirm())
		{
			Box(W * 0.30f, H * 0.38f, W * 0.40f, H * 0.18f, FLinearColor(0.03f, 0.04f, 0.06f, 0.92f));
			Text(W * 0.5f, H * 0.41f, TEXT("試合を抜けてタイトルへ戻る？"), Wt, 1.3f, true);
			Text(W * 0.5f, H * 0.48f, TEXT("Enter = 抜ける  ／  Esc = 続ける"), Dim, 1.f, true);
		}
		return;
	}
	if (St == EStage::Result && GSf)
	{
		Box(0.f, 0.f, W, H, FLinearColor(0.02f, 0.03f, 0.05f, 0.82f));
		const TCHAR* Res = (GSf->Winner == Mine) ? TEXT("勝ち") : ((GSf->Winner == 1 - Mine) ? TEXT("負け") : TEXT("引き分け"));
		bool bEndPlate = false;
		float EndPlateBottom = 0.f;
		if (bGlassUI)
		{
			// 🔴 Ric 2026-11-24: 決着の帯の絵は撤廃 = 題の後ろはガラスの板（縁 = 勝ち 自分の色・負け 赤・引き分け 白）。U81〜U89 が届いたら差し替える
			const FLinearColor Mc = XGearCCCfg::TeamColor(Mine, Mine);
			const FLinearColor Ec = (GSf->Winner == Mine) ? FLinearColor(Mc.R + (1.f - Mc.R) * 0.3f, Mc.G + (1.f - Mc.G) * 0.3f, Mc.B + (1.f - Mc.B) * 0.3f, 0.90f)
			                        : ((GSf->Winner == 1 - Mine) ? FLinearColor(1.f, 0.42f, 0.34f, 0.90f) : FLinearColor(0.86f, 0.90f, 0.98f, 0.80f));
			// 🔴 見え 6（Ric 2026-11-25）: 題の後ろ = 決着の帯のガラスの板（勝ち U72・負け U73）。引き分け・部品が無い = 前のガラスの板
			// 🔴 2026-11-25: 勝ちか負けのときだけ帯の板（前 = Winner >= 0 = 引き分けに負けの板 U73）。引き分け = 前のガラスの板（縁 白）
			if ((GSf->Winner == 0 || GSf->Winner == 1) && LookEndPlateAt(GSf->Winner == Mine ? 1 : 0, W * 0.5f, H * 0.106f, W * (GSf->Winner == Mine ? 0.34f : 0.29f), EndPlateBottom)) { bEndPlate = true; }
			else { LookGlassAt(W * 0.5f - W * 0.11f, H * 0.052f, W * 0.22f, H * 0.130f, H * 0.016f, Ec); }
		}
		if (bGlassUI) { LookInPlateBegin(0.f, 0.f, 0.f, 0.f); }   // 🔴 監査: 題の字 = 決着の帯の板の中（画素で確かめる）
		Text(W * 0.5f, H * (bGlassUI ? 0.078f : 0.05f), Res, GSf->Winner == Mine ? Acc : Wt, 2.4f, true);
		if (bGlassUI) { LookInPlateEnd(); }
		// 点 = 題の板の中（b296 まで = 0.198 H は個人の表の見出し「名前」と同じ行で重なっていた = 2026-11-24 に板の中へ）/ 見え 6 = 板の下
		{
			const float Yt = bEndPlate ? EndPlateBottom + H * 0.004f : H * (bGlassUI ? 0.142f : 0.15f);
			const int32 Sa = FMath::FloorToInt(GSf->Score(Mine)), Sb2 = FMath::FloorToInt(GSf->Score(1 - Mine));
			if (bGlassUI)
			{
				// 🔴 Ric 2026-11-25（docs/78 §5z）: 決着の帯の点数 = Kanit（数字だけ）/「味方」「相手」= IBM Plex（日本語の字）= 3 つに分けて並べる
				const float Ks = Sc * 1.3f;
				const FString SL = TEXT("味方  "), SR = TEXT("  相手"), SN = FString::Printf(TEXT("%d — %d"), Sa, Sb2);
				LookBigNum(true); const float Wn = LookTextW(SN, Ks); LookBigNum(false);
				const float Wl = LookTextW(SL, Ks), Wr = LookTextW(SR, Ks), X0 = W * 0.5f - (Wl + Wn + Wr) * 0.5f;
				LookTextAt(X0, Yt, SL, Wt, Ks, 0);
				LookBigNum(true); LookTextAt(X0 + Wl, Yt, SN, Wt, Ks, 0); LookBigNum(false);
				LookTextAt(X0 + Wl + Wn, Yt, SR, Wt, Ks, 0);
			}
			else { Text(W * 0.5f, Yt, FString::Printf(TEXT("味方 %d  —  %d 相手"), Sa, Sb2), Wt, 1.3f, true); }
		}
		// 点の推移（10 秒ごと = GameState::ScoreHistA / B）
		const float Gx = W * 0.06f, Gy = H * 0.24f, Gw = W * 0.36f, Gh = H * 0.34f;
		if (bGlassUI) { LookGlassAt(Gx, Gy, Gw, Gh, H * 0.012f, GlassE); }
		else { Box(Gx, Gy, Gw, Gh, FLinearColor(0.06f, 0.07f, 0.10f, 0.9f)); }
		// 見出し = 板の上（板の外に置く作り）= 板の中の字の監査に入れない（g7_lose 2026-11-25: 入れていたので、板の外の見出しを はみ出し 2416 画素と数えた）
		Text(Gx, Gy - H * 0.035f, TEXT("点の推移（10 秒ごと）"), Dim, 0.95f, false);
		if (bGlassUI) { LookInPlateBegin(Gx, Gy, Gw, Gh); }   // 🔴 監査: 点の推移の線 = 板の中
		const TArray<uint16>* Hs[2] = { &GSf->ScoreHistA, &GSf->ScoreHistB };
		float Mx = FMath::Max(100.f, GSf->TargetScore);
		for (int32 t = 0; t < 2; ++t) { for (uint16 V : *Hs[t]) { Mx = FMath::Max(Mx, float(V)); } }
		const int32 NS = FMath::Max(GSf->ScoreHistA.Num(), GSf->ScoreHistB.Num());
		for (int32 t = 0; t < 2; ++t)
		{
			const TArray<uint16>& Hv = *Hs[t];
			const FLinearColor Lc = XGearCCCfg::TeamColor(t, Mine);
			for (int32 k = 1; k < Hv.Num(); ++k)
			{
				const float X1 = Gx + Gw * float(k - 1) / float(FMath::Max(1, NS - 1)), X2 = Gx + Gw * float(k) / float(FMath::Max(1, NS - 1));
				const float Y1 = Gy + Gh * (1.f - float(Hv[k - 1]) / Mx), Y2 = Gy + Gh * (1.f - float(Hv[k]) / Mx);
				if (bGlassUI) { LookLineAt(X1, Y1, X2, Y2, Lc, 2.5f); }   // 一覧（キャンバスの線はガラスの板の下に隠れる）
				else { DrawLine(X1, Y1, X2, Y2, Lc, 2.5f); }
			}
		}
		if (bGlassUI) { LookInPlateEnd(); }
		// 個人の表（8 機 = 機体の成績 CCStats）
		const float Tx = W * 0.46f, Ty = H * 0.24f, Rh = H * 0.034f;
		if (bGlassUI) { LookGlassAt(Tx - W * 0.012f, Ty - H * 0.045f, W * 0.535f, H * 0.045f + Rh * 8.f + H * 0.012f, H * 0.012f, GlassE); }
		if (bGlassUI) { LookInPlateBegin(Tx - W * 0.012f, Ty - H * 0.045f, W * 0.535f, H * 0.045f + Rh * 8.f + H * 0.012f); }   // 🔴 監査: 表の字 = 表の板の内
		static const float Cx[8] = { 0.f, 0.11f, 0.20f, 0.25f, 0.30f, 0.36f, 0.42f, 0.48f };
		static const TCHAR* Hd[8] = { TEXT("名前"), TEXT("ロール"), TEXT("撃破"), TEXT("アシ"), TEXT("被撃"), TEXT("制圧 s"), TEXT("与ダメ"), TEXT("回復") };
		for (int32 c = 0; c < 8; ++c) { Text(Tx + W * Cx[c], Ty - H * 0.035f, Hd[c], Dim, 0.9f, false); }
		// 🔴 監査 段 6 B-1・C-3: リザルトの個人の表 = 規則が試合の終わりに 1 回書いた最終の行（GameState::FinalRows = 分身は入れない・親とクライアントで同じ）
		TArray<FXGearCCFinalRow> Ps = GSf->FinalRows;
		Ps.Sort([Mine](const FXGearCCFinalRow& A, const FXGearCCFinalRow& B) { if ((A.Team == Mine) != (B.Team == Mine)) { return A.Team == Mine; } return A.Name < B.Name; });
		if (Ps.Num() == 0) { Text(Tx, Ty, TEXT("集計を待っている"), Dim, 0.9f, false); }
		for (int32 i = 0; i < Ps.Num(); ++i)
		{
			const FXGearCCFinalRow& P = Ps[i];
			const float Ry = Ty + Rh * float(i);
			const FLinearColor Tc = XGearCCCfg::TeamColor(P.Team, Mine);
			const FXGearCCStats& St2 = P.Stats;
			const bool bMe = (P.Team == Mine && P.Name == Me->NameTag);
			const FString Cells[8] = { bMe ? FString::Printf(TEXT("%s（自分）"), *P.Name) : P.Name, Roles[FMath::Clamp(int32(P.Role), 0, RoleCount() - 1)].Name,
			                           FString::FromInt(St2.Kills), FString::FromInt(St2.Assists), FString::FromInt(St2.Deaths), FString::FromInt(FMath::RoundToInt(St2.CaptureSec)),
			                           FString::FromInt(FMath::RoundToInt(St2.Damage)), FString::FromInt(FMath::RoundToInt(St2.Healing)) };
			for (int32 c = 0; c < 8; ++c) { Text(Tx + W * Cx[c], Ry, Cells[c], c == 0 ? Tc : Wt, 0.9f, false); }
		}
		if (bGlassUI) { LookInPlateEnd(); }
		// 🔴 段 6 ①: 3 つの選び方を押せる枠に（キー 1・2・3 はそのまま）
		{
			static const TCHAR* Lb[3] = { TEXT("1  もう一度（同じロール）"), TEXT("2  ロールを変えて"), TEXT("3  タイトルへ") };
			const float Bw = W * 0.2f, Bh = H * 0.06f, Gp = W * 0.015f, Bx0 = W * 0.5f - (3.f * Bw + 2.f * Gp) * 0.5f, By = H * 0.84f;
			TArray<FBox2D> HitB;
			TArray<int32> HitA;
			for (int32 k = 0; k < 3; ++k)
			{
				const float Bx = Bx0 + float(k) * (Bw + Gp);
				if (bGlassUI) { LookGlassAt(Bx, By, Bw, Bh, H * 0.010f, FLinearColor(1.f, 0.85f, 0.45f, 0.60f), 0.70f, false); }   // 押せる札 = 琥珀の縁・ぼかさない（軽い）
				else { Box(Bx, By, Bw, Bh, FLinearColor(0.10f, 0.12f, 0.17f, 0.95f)); }
				if (bGlassUI) { LookInPlateBegin(Bx, By, Bw, Bh); }   // 🔴 監査: 札の字 = 札の箱の内
				Text(Bx + Bw * 0.5f, By + Bh * 0.22f, Lb[k], Acc, 1.05f, true);
				if (bGlassUI) { LookInPlateEnd(); }
				HitB.Add(FBox2D(FVector2D(Bx, By), FVector2D(Bx + Bw, By + Bh)));
				HitA.Add(11 + k);
			}
			SetHits(HitB, HitA);
		}
	}
}

// ════ 🔴 段 6: 仮の音（docs/89 §9）= 配られた値の変わり目を手元で拾う ════
// 🔴 β 音の作り直し（Ric 2026-11-28・docs/78 §5z-3）: 出来事ごとに新しい音を鳴らす。前の音（xgear.CCSfxSet 0）では、前の版がその出来事に鳴らしていた音を前の倍率で（FOld）。
//    前の版で鳴っていなかった出来事 = FOld::None()（前の音では鳴らさない）。世界の出来事（他の機体の技・壁・橋・灯・環境）= XGearCCSound::Tick。
void AXGearCCHUD::TickSounds(AXGearCCPawn* Me)
{
	using XGearCCSound::EId;
	using XGearCCSound::FOld;
	using XGearCCSound::Play;
	UWorld* W = GetWorld();
	if (!W || !Me) { return; }
	if (!Sfx)
	{
		Sfx = NewObject<UXGearCCSfxSynth>(this, TEXT("CCSfx"));
		if (!GetRootComponent()) { SetRootComponent(Sfx); }
		Sfx->RegisterComponent();
		Sfx->bAllowSpatialization = false;
		Sfx->Start();
		XGearCCSound::SetSink(Sfx);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 受け口を作った（HUD・2D・前の合成の声 12・名前の表 %d・口 xgear.CCSfxSet %d）"), int32(EId::Count), XGearCCSound::IsStage3() ? 3 : (XGearCCSound::IsStage2() ? 2 : (XGearCCSound::IsNew() ? 1 : 0)));
	}
	const float Now = W->GetTimeSeconds();
	const bool bNew = XGearCCSound::IsNew();
	auto Own = [&](EId Id, float G, FOld O) { Play(Id, G, nullptr, O); XGearCCSound::NoteOwn(Id); };
	// 試し（xgear.CCSoundTest 1）: 名前の表を 0.8 秒ずつ順に → 数える（ループは一発の口では鳴らない = 数えない）
	if (XGearCCSound::TestOn())
	{
		if (SndTestNext < 0.f) { SndTestNext = Now + 1.f; }
		while (SndTestIdx < int32(EId::Count) && (XGearCCSound::IsLoop(EId(SndTestIdx)) || (!bNew && SndTestIdx >= XGearCCSound::OldCount)
		                                         || (!XGearCCSound::IsStage2() && SndTestIdx >= XGearCCSound::Stage1Count))) { ++SndTestIdx; }   // ループ = 一発の口では鳴らない / 前の音 = 前の 33 個だけ / 第 2 段だけの音 = 口 2 の時だけ
		if (SndTestIdx < int32(EId::Count) && Now >= SndTestNext)
		{
			const EId Id = EId(SndTestIdx);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-TEST] %d %s（%s）"), SndTestIdx, XGearCCSound::Name(Id), XGearCCSound::Label(Id));
			Play(Id);
			++SndTestIdx;
			SndTestNext = Now + ((SndTestIdx == int32(EId::Count)) ? 2.f : 0.8f);   // 最後の音を出し切ってから数える
		}
		else if (SndTestIdx == int32(EId::Count) && Now >= SndTestNext)
		{
			++SndTestIdx;
			XGearCCSound::LogCounts(TEXT("試し（名前の表を順に）"));
		}
	}
	const FXGearCCNetSkill& Sk = Me->NetSkill;
	if (!bSndInit2)
	{
		bSndInit2 = true;
		SndPrevAlt = Me->AltBits; SndPrevSeen = Sk.SeenBits; SndPrevUseAlt = Sk.UseAlt;
		bSndPrevScope = Me->bScopeWant; bSndPrevFly = Me->Move && Me->Move->bFlying; bSndPrevGrace = Me->Move && Me->Move->FlyGraceT > 0.f;
		bSndPrevUltFull = Sk.Ult >= 100;
	}
	// ---- 自機 ----
	// 🔴 音の空間: 当てた確定音・撃破の音 = 当たった相手の位置から（知らせで届いた相手・0.3 秒の内。無ければ自機の位置）
	FVector HitPosV = FVector::ZeroVector;
	// 🔴 監査 8: 相手の位置を使うのは、機体の光と同じ門（透明でない・見通しか印）の内だけ。門の外・相手が手元に無い = 自機の位置（鳴らす時にだけ門を見る = 数える）
	auto HitAtNow = [&]() -> const FVector*
	{
		if (!XGearCCSound::SpaceOn() || W->GetTimeSeconds() - Me->LastHitPosT >= 0.3f) { return nullptr; }
		const AXGearCCPawn* Tg = Me->LastHitTarget.Get();
		if (!XGearCCSound::HitPosGate(W, Tg, Me)) { return nullptr; }
		HitPosV = Tg->GetActorLocation();
		return &HitPosV;
	};
	if (SndPrevHP >= 0.f && Me->HP < SndPrevHP - 0.5f && !Me->bDead && Now - SndHurtT > 0.08f) { if (XGearCCSound::RepHitTaken(Me)) { Play(EId::HitTaken); XGearCCFeel::Mark(TEXT("hurt"), TEXT("sound")); } SndHurtT = Now; }   // 🔴 tune5（docs/78 §5z-28 の 23）: 被弾の音 = 撃ってきた相手のロール（持ち主だけの HitFrom.FromRole）・ディフェンダーの散弾は 1 発につき 1 回
	SndPrevHP = Me->HP;
	if (XGearCCFeel::Bits(GetWorld()) != 0)
	{
		// P1 VFX（C-360）: 当てた音 = 当たりの知らせ（ClientHit）が届いたフレーム = 印・数字・機体の光と同じ。知らせの無いダメージ（スキル）は、数の欄が増えてから 0.10 秒 待って鳴らす
		const bool bStat = SndPrevDamage >= 0.f && Me->CCStats.Damage > SndPrevDamage + 0.5f;
		if (Me->HitSeq != SndHitSeq)
		{
			SndHitSeq = Me->HitSeq; SndHitSeqT = Now; SndHitPendT = -1.f;
			if (Now - SndHitT > 0.06f) { Play(EId::HitDealt, 1.f, HitAtNow()); SndHitT = Now; XGearCCFeel::Mark(TEXT("hit"), TEXT("sound")); }
		}
		else if (bStat && Now - SndHitSeqT > 0.25f && SndHitPendT < 0.f) { SndHitPendT = Now; }
		if (SndHitPendT >= 0.f && Now - SndHitPendT >= 0.10f)
		{
			SndHitPendT = -1.f;
			if (Now - SndHitT > 0.06f) { Play(EId::HitDealt, 1.f, HitAtNow()); SndHitT = Now; XGearCCFeel::Mark(TEXT("hit"), TEXT("sound")); }
		}
	}
	else if (SndPrevDamage >= 0.f && Me->CCStats.Damage > SndPrevDamage + 0.5f && Now - SndHitT > 0.06f) { Play(EId::HitDealt, 1.f, HitAtNow()); SndHitT = Now; XGearCCFeel::Mark(TEXT("hit"), TEXT("sound")); }
	SndPrevDamage = Me->CCStats.Damage;
	// 🔴 docs/78 §5z-18: 撃破の音 + 撃破の声（撃破した本人 = 手元で操る自機の時だけ・声が鳴る時は撃破の音を少し下げる）。音の空間 = 当たった相手の位置から
	auto KillSnd = [&]()
	{
		const bool bMine = Me->IsLocallyControlled() || Me == GetOwningPawn();
		const bool bTpl = bMine && XGearCCSound::KillTplOn();
		if (!bTpl) { Play(EId::Kill, bMine ? XGearCCSound::KillVoiceDuck() : 1.f, HitAtNow()); XGearCCFeel::Mark(TEXT("kill"), TEXT("sound")); }   // 🔴 docs/78 §5z-23: 型の間は金属音が替わり（二重にしない）
		if (!bMine) { return; }
		if (SndKcTs.IsValid() && SndKcTs->KillCallOn != 0)
		{
			// 🔴 tune4（docs/78 §5z-24・監査 tune4_a 直-2・直-3）: チームの共有の間、型を鳴らすのは器の通し番号の変わり目（下）だけ = ここは計器だけ（差の ms）。
			//    前の版 = 0.35 秒 待って来なければ前の道で鳴らす作り → 同じ刻みの 2 機で 1 つ多い段を鳴らし直し、次の撃破が無音になった（再現済み）= 待ち切れで鳴らす道をやめた
			if (Now - SndKcSelfT < 0.50f) { if (!bSndKcNoted) { bSndKcNoted = true; XGearCCSound::NoteTeamKillOwn(-(Now - SndKcSelfT) * 1000.f, false); } }
			else if (SndKcOwnPendT < 0.f) { SndKcOwnPendT = Now; }
			return;
		}
		if (bTpl) { XGearCCFeel::Mark(TEXT("kill"), TEXT("sound")); }
		XGearCCSound::Announce(XGearCCSound::EVo::Kill);
	};
	if (XGearCCFeel::Bits(GetWorld()) != 0 && XGearCCFeel::KillSndAtNotice())
	{
		// 締める回（C-360）: 撃破の音 = 撃破の知らせ（ClientHit の bKill）が届いたフレーム = 撃破の印と同じ。数の欄（複製）が先に届いた回は 0.10 秒まで知らせを待つ・知らせの無い撃破（スキル）は 0.10 秒 後に鳴らす
		if (SndKillPawn.Get() != Me) { SndKillPawn = Me; SndKillSeq = Me->KillSeq; SndKillPendT = -1.f; SndKillCredit = 0; SndPrevKills = int32(Me->CCStats.Kills); }   // 機体が替わった（次の試合・観る相手）= 数をそろえ直す
		const int32 KillUp = (SndPrevKills >= 0) ? FMath::Max(0, int32(Me->CCStats.Kills) - SndPrevKills) : 0;
		if (Me->KillSeq != SndKillSeq)
		{
			SndKillSeq = Me->KillSeq; SndKillSeqT = Now;
			// 数の欄が先に届いて待っていた = その撃破（今 鳴らす）/ 待ち切れて（0.10 秒）もう鳴らした = 鳴らさない（監査 軽-3: 2 回 鳴らない）/ まだ = 今 鳴らし、後から届く数の欄 1 つぶんを鳴らさない
			if (SndKillPendT >= 0.f) { SndKillPendT = -1.f; KillSnd(); }
			else if (Now - SndKillFallT < 0.60f) { SndKillFallT = -9.f; }
			else { ++SndKillCredit; KillSnd(); }
		}
		if (KillUp > 0)
		{
			const int32 Use = (Now - SndKillSeqT < 0.60f) ? FMath::Min(SndKillCredit, KillUp) : 0;   // 監査 軽-3: 知らせで鳴らした分だけ差し引く（同じ時に届いた、知らせの無い撃破は鳴らす）
			SndKillCredit -= Use;
			if (KillUp - Use > 0 && SndKillPendT < 0.f) { SndKillPendT = Now; }
		}
		if (SndKillCredit > 0 && Now - SndKillSeqT >= 0.60f) { SndKillCredit = 0; }
		if (SndKillPendT >= 0.f && Now - SndKillPendT >= 0.10f) { SndKillPendT = -1.f; SndKillFallT = Now; KillSnd(); }
	}
	else if (SndPrevKills >= 0 && int32(Me->CCStats.Kills) > SndPrevKills) { KillSnd(); }
	SndPrevKills = Me->CCStats.Kills;
	{
		// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ = 味方だけに配る器の通し番号が変わった → 型を鳴らす（自分の撃破 = 段 2 / 味方の撃破 = 段 3）。
		//    Me = この画面の持ち主の機体（倒れている間も同じ機体）= 自分のチームの器だけを見る（敵の器は、ネットワークでは届かず、1 台の試合でも読まない）。
		//    チームの共有が効いているか = サーバーが器に載せる印（KillCallOn）。器が無い・印が 0 = 前の道（上の KillSnd が本人の数で鳴らす）
		AXGearCCTeamState* Kts = (SndKcTs.IsValid() && int32(SndKcTs->Team) == Me->Team) ? SndKcTs.Get() : AXGearCCTeamState::Get(GetWorld(), Me->Team);
		const bool bStale = Now - SndKcTickT > 1.0f;   // 監査 tune4_a 軽-5: 1 秒より長く回っていなかった = その間の知らせは古い = 鳴らさない
		SndKcTickT = Now;
		const bool bTeamOn = Kts && Kts->KillCallOn != 0;
		XGearCCSound::SetTeamKillMode(bTeamOn);
		if (bStale && bTeamOn && Kts == SndKcTs.Get() && SndKcSeq != 0 && Kts->KillCallSeq != SndKcSeq) { XGearCCSound::NoteTeamKill(0); }   // 監査 tune4_b 軽-1: 飲んだ知らせを数える（計器）
		if (!bTeamOn && Kts && Kts == SndKcTs.Get() && SndKcOwnPendT >= 0.f) { XGearCCSound::NoteTeamKill(2); }   // 監査 tune4_e 軽-e3: 印が 0 に替わって待ちを消した（自分の撃破が鳴らない）
		if (Kts != SndKcTs.Get() || bStale || !bTeamOn) { SndKcTs = Kts; SndKcSeq = Kts ? Kts->KillCallSeq : 0; SndKcOwnPendT = -1.f; SndKcSelfT = -9.f; }   // 初めて見えた器・止まっていた後・印が 0 = 今の番号から
		else if (Kts->KillCallSeq != SndKcSeq)
		{
			// 番号は 1〜255 を回る（0 = まだ無い）。跳び = 同じ回りにまとまって届いた撃破の数（器には後の 1 つだけが載る）
			const int32 Jump = (SndKcSeq == 0) ? int32(Kts->KillCallSeq) : FMath::Max(1, ((int32(Kts->KillCallSeq) - int32(SndKcSeq)) % 255 + 255) % 255);
			SndKcSeq = Kts->KillCallSeq;
			const bool bPend = SndKcOwnPendT >= 0.f && Now - SndKcOwnPendT < 0.50f;
			const bool bOwnIn = Kts->KillCallKiller.Get() == Me || (Jump >= 2 && bPend);   // 自分の撃破が入っている（まとまった知らせの名義が味方でも、自分の撃破の知らせが来ていれば自分の撃破）
			if (XGearCCSound::AnnounceTeamKill(int32(Kts->KillCallN), bOwnIn, Me->bDead, Jump - 1) && bOwnIn) { XGearCCFeel::Mark(TEXT("kill"), TEXT("sound")); }
			if (bOwnIn && Kts->KillCallKiller.Get() != Me) { XGearCCSound::NoteTeamKill(1); }   // 計器: 味方名義のまとまりに自分の撃破が入っていた
			if (bOwnIn)
			{
				if (SndKcOwnPendT >= 0.f) { XGearCCSound::NoteTeamKillOwn((Now - SndKcOwnPendT) * 1000.f, false); bSndKcNoted = true; }   // 撃破の知らせが先 → チームの知らせが後
				else { bSndKcNoted = false; }                                                                                          // チームの知らせが先（差は KillSnd が書く）
				SndKcSelfT = Now; SndKcOwnPendT = -1.f;
			}
		}
		if (SndKcOwnPendT >= 0.f && Now - SndKcOwnPendT >= 1.0f) { SndKcOwnPendT = -1.f; XGearCCSound::NoteTeamKillOwn(0.f, true); }   // 計器だけ: 自分の撃破のチームの知らせが 1 秒の内に来なかった（鳴らさない = 遅れて届けばその時に鳴る）
	}
	if (!bSndPrevDead && Me->bDead && Me->MaxHP > 0.f) { Play(EId::Killed); }
	if (bSndPrevDead && !Me->bDead && Me->MaxHP > 0.f) { Play(EId::Respawn, 1.f, nullptr, FOld::None()); }   // 新: 復帰した
	bSndPrevDead = Me->bDead;
	if ((Me->StatusBits & 1) && !(SndPrevStatus & 1)) { Play(EId::Stunned); }
	if ((Me->StatusBits & 4) && !(SndPrevStatus & 4)) { Play(EId::Sealed); }
	if ((Me->StatusBits & (2 | 128)) && !(SndPrevStatus & (2 | 128))) { Play(EId::Slowed, 1.f, nullptr, FOld::None()); }        // 新: 減速
	if ((Me->StatusBits & 8) && !(SndPrevStatus & 8)) { Play(EId::ArmorBroken, 1.f, nullptr, FOld::None()); }   // 新: 破甲を受けた
	SndPrevStatus = Me->StatusBits;
	if ((Sk.SeenBits & ~SndPrevSeen & XGearCCSound::RoleSeenMask()) != 0 && Me->MaxHP > 0.f) { Play(EId::Tracked, 1.f, nullptr, FOld::None()); }   // 新: 見られている（印 / ドローン）
	SndPrevSeen = Sk.SeenBits;
	const bool bUltFull = Sk.Ult >= 100;
	if (bUltFull && !bSndPrevUltFull && Me->MaxHP > 0.f) { Play(EId::UltReady, 1.f, nullptr, FOld::None()); }      // 新: 奥の手がたまった
	bSndPrevUltFull = bUltFull;
	// 自機のスキル（持ち主だけに届く NetSkill の「使った回数」の変わり目・アサルトの Q = 手元の突進の立ち上がり）
	const AXGearCCGameState* GsTune = AXGearCCGameState::Get(GetWorld());
	const bool bT32s = GsTune && (GsTune->TuneBits() & 32) != 0;   // 🔴 docs/78 §5z-15: サポートの鍵の付け替え（音も入れ替える・加速パネルの音は仮 = 道の音）
	auto Skill = [&](int32 Slot)
	{
		switch (Me->RoleIdx)
		{
		case 0:
			if (Slot == 0) { Own(EId::Rush, 1.f, FOld::Same()); }                                   // 🔴 Q は突進の立ち上がりで呼ぶ（UseQ は書かれない）
			else if (Slot == 1) { Own(EId::ArmorBreak, 1.f, FOld::As(EId::Impact, 0.7f)); }        // 前 = 衝撃 × 0.7
			else { Own(EId::Impact, 1.f, FOld::Same()); }
			break;
		case 1:
			if (Slot == 0) { Own(EId::WallPush, 1.f, FOld::As(EId::CrystalGrow)); }                // 前 = 生える
			else if (Slot == 1) { Own(EId::Canopy, 1.f, FOld::As(EId::CrystalGrow)); }
			else { Own(EId::AnchorField, 1.f, FOld::As(EId::Impact, 0.8f)); }                      // 前 = 衝撃 × 0.8
			break;
		case 2:
			if (Slot == 0) { if (bT32s && (XGearCCCfg::RiOf(GetWorld()) & 2) == 0) { if (!XGearCCSound::RoleSkipRoad()) { Own(EId::Road, 1.f, FOld::None()); } }   /* 🔴 docs/78 §5z-26: パネルを置く音 = 区画 7 の新しい音（パネルの位置）*/ else { Own(EId::BeamRepair, 1.f, FOld::Same()); } }
			else if (Slot == 1) { Own(EId::BeamStun, 1.f, FOld::Same()); }
			else { Own(EId::RecoveryField, 1.f, FOld::As(EId::BeamRepair)); }                      // 前 = リペア
			break;
		case 3:
			if (Slot == 0) { Own(EId::Scan, 1.f, FOld::Same()); }
			else if (Slot == 1) { Own(EId::Drone, 1.f, FOld::Same()); }
			else { Own(EId::RayWarn, 1.f, FOld::Same()); if (!bNew) { SndRayAt = Now + XGearCC::Skill::RayWindupSec; } }   // 新しい音の着弾 = 区画 4 の終わりの時刻（世界の出来事）
			break;
		case 4:
			if (Slot == 0) { Own(EId::DecoyOut, 1.f, FOld::Same()); }
			else if (Slot == 1) { Own(EId::JamPulse, 1.f, FOld::As(EId::Sealed)); }               // 前 = 封印（掛けられた音と同じだった）
			else { Own(EId::Mirage, 1.f, FOld::As(EId::DecoyOut)); SndMirageT = Now; }             // 前 = 影分身
			break;
		default: break;
		}
	};
	const int32 UseNow[3] = { int32(Sk.UseQ), int32(Sk.UseE), int32(Sk.UseF) };
	for (int32 k = 0; k < 3; ++k)
	{
		if (SndPrevUse[k] >= 0 && UseNow[k] != SndPrevUse[k] && Me->MaxHP > 0.f) { Skill(k); }
		SndPrevUse[k] = UseNow[k];
	}
	const float DashNow = Me->Move ? Me->Move->DashT : 0.f;
	if (Me->RoleIdx == 0 && DashNow > 0.f && SndPrevDash <= 0.f && Me->MaxHP > 0.f) { Skill(0); }   // アサルトの Q（突進は運動の刻み = 予測）
	SndPrevDash = DashNow;
	SndPrevReadyQ = Sk.ReadyQ;
	SndPrevReadyE = Sk.ReadyE;
	SndPrevUlt = Sk.Ult;
	if (!bNew && SndRayAt > 0.f && Now >= SndRayAt) { Play(EId::RayLand); SndRayAt = -1.f; }   // 前の音 = 前の作り（溜めの秒の後）
	if (bNew) { SndRayAt = -1.f; }
	// 🔴 新: 右クリックのアビリティ（入 / 切）
	if (Me->MaxHP > 0.f && !Me->bDead)
	{
		switch (Me->RoleIdx)
		{
		case 0: if (Me->bScopeWant != bSndPrevScope) { Play(Me->bScopeWant ? EId::ScopeIn : EId::ScopeOut, 1.f, nullptr, FOld::None()); } break;
		case 1: if (((Me->AltBits ^ SndPrevAlt) & 2) != 0) { Play((Me->AltBits & 2) ? EId::BarrierOn : EId::BarrierOff, 1.f, nullptr, FOld::None()); } break;
		case 2: if (Sk.UseAlt != SndPrevUseAlt) { if (bT32s) { Own(EId::BeamRepair, 1.f, FOld::Same()); } else { Own(EId::Road, 1.f, FOld::None()); } } break;
		case 3:
		{
			const bool bFly = Me->Move && Me->Move->bFlying;
			if (bFly != bSndPrevFly) { Play(bFly ? EId::FlyUp : EId::FlyDown, 1.f, nullptr, FOld::None()); }
			const bool bGrace = Me->Move && Me->Move->FlyGraceT > 0.f;
			if (bGrace && !bSndPrevGrace) { Play(EId::FlyLow, 1.f, nullptr, FOld::None()); }   // EN が切れた = 着地を指す時間
			bSndPrevGrace = bGrace;
			break;
		}
		case 4:
			if (((Me->AltBits ^ SndPrevAlt) & 1) != 0 && Now - SndMirageT > 0.6f) { Play((Me->AltBits & 1) ? EId::CloakOn : EId::CloakOff, 1.f, nullptr, FOld::None()); }
			break;
		default: break;
		}
	}
	SndPrevAlt = Me->AltBits;
	bSndPrevScope = Me->bScopeWant;
	bSndPrevFly = Me->Move && Me->Move->bFlying;
	SndPrevUseAlt = Sk.UseAlt;
	// 🔴 新: 使えないキーを押した（再使用中・封印中・麻痺中・EN 切れ）= 押して 0.15 秒の内に「使った回数」が変わらなければ鳴らす（誤って鳴らさない）
	if (bNew && Me->Move && Me->MaxHP > 0.f && !Me->bDead && !XGearCCFlow::IsMenu())
	{
		const AXGearCCGameState* GSd = AXGearCCGameState::Get(W);
		const float SNow = GSd ? GSd->Now() : Now;
		const bool Keys[3] = { Me->Move->bSkillQ, Me->Move->bSkillE, Me->Move->bSkillF };
		const bool bLocked = (Me->StatusBits & (1 | 4)) != 0;
		for (int32 k = 0; k < 3; ++k)
		{
			if (Keys[k] && !bSndPrevKey[k])
			{
				bool bDeny = bLocked;
				float Rem = 0.f;   // 再使用の残り（秒）= 明け際の押しは、サーバーの「使った」が届くまで待つ
				if (k == 2) { bDeny |= Sk.Ult < 100; if (Me->RoleIdx == 3 && GsTune && (GsTune->TuneBits() & 8) != 0 && !XGearCCHudBarrageTarget(GetWorld(), Me->Team, SNow)) { bDeny = true; } }   // 🔴 docs/78 §5z-15: 対象なし = 使えない
				else if (Me->RoleIdx == 1 && k == 0) { bDeny |= Sk.Charges == 0; }
				else if (Me->RoleIdx == 2 && !(bT32s && k == 0)) { bDeny |= Sk.EN < 5; }   // 🔴 docs/78 §5z-15: サポートの Q = 加速パネル = 下の再使用の枝で決める
				else if (Me->RoleIdx != 0 || k != 0) { Rem = (k == 0 ? Sk.ReadyQ : Sk.ReadyE) - SNow; bDeny |= Rem > 0.05f; }
				else { Rem = Me->Move->DashCdT; bDeny |= Rem > 0.05f; }   // アサルトの Q = 突進の再使用（運動の DashCdT）
				// 🔴 監査（網 N-13 の判断できない ③）: サーバーが決めた切り替えが持ち主に届くまで 0.25〜0.3 秒（docs/86 §10.1）= 明け際（残り < 0.35 秒）は 0.35 秒まで待ってから「使えない」を決める（使えたのに鳴らさない）
				if (bDeny) { SndDenyAt[k] = Now + ((!bLocked && Rem > 0.f && Rem < 0.35f) ? 0.35f : 0.15f); SndDenyUse[k] = UseNow[k]; }
				// 🔴 RI1 段 5b A-4（docs/100 §20 の ③・設計の監査 F8）: ノイズの中で衛星攻撃を押した = 手元は印が読めない（撃てるかはサーバーが決める）= 待つ秒（Q の前例と同じ式）の内に「使った回数」が進まなければ、在る「使えない」の合図（音 + 枠の揺れ）。
				//    訳を言う字は足さない（進まない訳はノイズのほかにも在る）。進めば何も足さない（撃った見えが出る）
				else if (k == 2 && Me->RoleIdx == 3 && GsTune && (GsTune->TuneBits() & 8) != 0 && XGearCCJam::Local())
				{
					const float PingF = Me->GetPlayerState() ? Me->GetPlayerState()->GetPingInMilliseconds() * 0.001f : 0.f;
					const float WaitF = FMath::Clamp(FMath::Max(0.45f, PingF + 0.35f), 0.45f, 1.5f);
					SndDenyAt[k] = Now + WaitF; SndDenyUse[k] = UseNow[k]; ++JamFPress;
					if (JamFPress <= 20) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] ノイズの中で衛星攻撃（F）を押した = %.2f 秒 待って、使った回数が進まなければ「使えない」の合図 ｜ 通し %d 回・枠を NO SIGNAL で描いた回り %d"), WaitF, JamFPress, GXGearCCHudNoSigN); }
				}
				// 🔴 tune2（docs/78 §5z-19）: サポートの Q = 加速パネル。再使用が明けていて押した = 手元の運動が受けたか（60 ms 後）→ サーバーが置いたか（0.45 秒 か 往復の遅れ + 0.35 秒 の大きい方）を見て、置けなければ合図
				else if (k == 0 && Me->RoleIdx == 2 && bT32s && (XGearCCCfg::RiOf(W) & 2) == 0 && GsTune && GsTune->Phase != EXGearCCPhase::PreMatch /* 🔴 RI1 段 5c A: 写しが秒読みの間から届く = 出撃の前は前と同じ（合図を出さない）*/ && (GsTune->TuneBits() & 128) != 0 && XGearCCCfg::HudDenyFx() != 0 && Me->Move->NetMode != UXGearCCMovement::ECCNetMode::ClientProxy)
				{
					// 🔴 監査 tune2_a 判-1: サーバーが置いたかを待つ秒 = 0.45 秒 か「往復の遅れ + 0.35 秒」の大きい方（遅い回線で、置けたのに鳴らさない）
					const float PingS = Me->GetPlayerState() ? Me->GetPlayerState()->GetPingInMilliseconds() * 0.001f : 0.f;
					PanWaitS = FMath::Clamp(FMath::Max(0.45f, PingS + 0.35f), 0.45f, 1.5f);
					PanChkStage = 1; PanChkAt = Now + 0.06f; PanChkAt2 = Now + PanWaitS; PanChkStarts = HudPrevPanStarts; PanChkUse = UseNow[0]; ++PanQPress;
				}
			}
			bSndPrevKey[k] = Keys[k];
			if (SndDenyAt[k] > 0.f && Now >= SndDenyAt[k])
			{
				const bool bUsed = (UseNow[k] != SndDenyUse[k]) || (k == 0 && Me->RoleIdx == 0 && DashNow > 0.f);
				if (!bUsed) { Play(EId::UiDeny, 1.f, nullptr, FOld::None()); if (XGearCCCfg::HudDenyFx() >= 2) { DenyFxAt[k] = Now; } }
				SndDenyAt[k] = -1.f;
			}
		}
		// 🔴 tune2: 置けない Q の合図（1 回の押しに 1 回）。音 = 今ある「使えない」の音（自機から）・見え = スキルの枠の揺れ（HUDLook）
		// 🔴 監査 tune2_a 軽い 4: 期限（待つ秒 + 0.6 秒）を過ぎた確かめは鳴らさずに捨てる = 押した直後に倒されて、復帰した時に遅れて鳴る事が無い
		if (PanChkStage != 0 && Now > PanChkAt2 + 0.6f)
		{
			PanChkStage = 0; ++PanDropped;
			if (PanCueLogged < 60) { ++PanCueLogged; UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 置けない Q の確かめを捨てた（期限 = 待つ秒 + 0.6 秒を過ぎた・鳴らさない）｜ 押してから %.2f 秒 ｜ 累計: 押した %d・合図 手元 %d・サーバー %d・置けた %d・捨てた %d"), Now - (PanChkAt - 0.06f), PanQPress, PanDenyLocal, PanDenySrv, PanOk, PanDropped); }   // 監査 tune2_b 軽い 6
		}
		if (PanChkStage != 0)
		{
			auto PanCue = [&](bool bLocal)
			{
				Play(EId::UiDeny, 1.f, nullptr, FOld::None());
				DenyFxAt[0] = Now;
				if (bLocal) { ++PanDenyLocal; } else { ++PanDenySrv; }
				PanChkStage = 0;
				if (PanCueLogged < 60)
				{
					++PanCueLogged;
					const FVector Lq = Me->GetActorLocation();
					UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 置けない Q の合図（%s）｜ 累計: 押した %d・合図 手元 %d・サーバー %d・置けた %d ｜ 今の欄: 地上 %d（飛行 %d・降下 %d）・動けない %d・麻痺 %d・封印 %d・再使用の残り %.2f 秒・落とし口 %d・橋の倒れる先 %d ｜ 押してから %.2f 秒（サーバーを待つ秒 %.2f・捨てた確かめ %d）"),
					       bLocal ? TEXT("手元の運動が受けなかった") : TEXT("サーバーの規則が退けた"), PanQPress, PanDenyLocal, PanDenySrv, PanOk,
					       (!Me->Move->bFlying && !Me->Move->bDropping) ? 1 : 0, Me->Move->bFlying ? 1 : 0, Me->Move->bDropping ? 1 : 0, Me->Move->bFrozen ? 1 : 0, Me->Move->bStun ? 1 : 0, Me->Move->bSilence ? 1 : 0, Me->Move->PanCdT,
					       XGearCCExt::HatchAt(FVector2D(Lq.X / 100.f, -Lq.Y / 100.f), 0.f), XGearCCExt::InBridgeFall(FVector2D(Lq.X, Lq.Y), 300.f) ? 1 : 0, Now - (PanChkAt - 0.06f), PanWaitS, PanDropped);
				}
			};
			if (UseNow[0] != PanChkUse)
			{
				++PanOk; PanChkStage = 0;
				if (PanCueLogged < 60) { ++PanCueLogged; UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] Q の加速パネル: 置けた（合図なし）｜ 累計: 押した %d・合図 手元 %d・サーバー %d・置けた %d"), PanQPress, PanDenyLocal, PanDenySrv, PanOk); }
			}
			else if (PanChkStage == 1 && Now >= PanChkAt) { if (Me->Move->PanStarts == PanChkStarts) { PanCue(true); } else { PanChkStage = 2; } }
			else if (PanChkStage == 2 && Now >= PanChkAt2) { PanCue(false); }
		}
		HudPrevPanStarts = Me->Move->PanStarts;
	}
	// ブースト（持ち主だけの計器が減り始めた）
	const float Bm = Me->Move ? Me->Move->BoostMeter : Me->NetOwn.BoostMeter;   // 🔴 監査 段 6 C-2: 手元の運動（NetOwn は親 = Standalone では書かれない）
	if (SndPrevBoost >= 0.f && Bm < SndPrevBoost - 0.0005f)
	{
		if (Now - SndBoostT > 0.5f && Now - SndBoostPlayT >= XGearCCSound::BoostGap()) { Play(EId::Boost); SndBoostPlayT = Now; }   // 連打で同じ音を繰り返さない（敵対役の指摘）
		SndBoostT = Now;
	}
	SndPrevBoost = Bm;
	// ---- 全員に見える物の数（壁と節・分身）----
	int32 Walls = 0, Segs = 0, Decoys = 0;
	for (TActorIterator<AXGearCCWall> It(W); It; ++It) { ++Walls; Segs += FMath::CountBits(uint64(It->Mask)); }
	for (TActorIterator<AXGearCCTeamState> It(W); It; ++It) { if (It->Team == Me->Team) { Decoys = It->Decoys.Num(); } }   // 🔴 監査 段 6 C-3: 味方の分身だけ（味方だけに届く器 = 親とクライアントで同じ）
	if (!bNew && SndPrevSegs >= 0 && Segs < SndPrevSegs) { Play(EId::CrystalBreak); }   // 前の音 = 前の作り（盤面の全部の壁・距離なし）/ 新しい音 = 世界の出来事（壁ごと・距離）
	if (SndPrevDecoys >= 0 && Decoys < SndPrevDecoys) { Play(EId::DecoyPop); }
	SndPrevWalls = Walls;
	SndPrevSegs = Segs;
	SndPrevDecoys = Decoys;
	// 🔴 新: 画面の操作（Tab の得点表を開いた・メニューでなぞる枠が変わった）
	APlayerController* PCs = GetOwningPlayerController();
	if (PCs && !XGearCCFlow::IsMenu() && Me->MaxHP > 0.f && PCs->WasInputKeyJustPressed(EKeys::Tab)) { Play(EId::UiOpen, 1.f, nullptr, FOld::None()); }
	if (PCs && XGearCCFlow::IsMenu())
	{
		float Mx = 0.f, My = 0.f;
		const int32 Hov = PCs->GetMousePosition(Mx, My) ? XGearCCFlow::HitAt(FVector2D(Mx, My)) : 0;
		if (Hov != SndPrevHover && Hov != 0) { Play(EId::UiMove, 1.f, nullptr, FOld::None()); }
		SndPrevHover = Hov;
	}
	else { SndPrevHover = 0; }
	// ---- 試合の状態 ----
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	if (GS && Me->MaxHP > 0.f)
	{
		const int32 Mine = Me->Team;
		if (GS->CoreCapTeam == Mine && FMath::FloorToInt(GS->CoreProgress * 10.f) > FMath::FloorToInt(SndPrevCoreProg * 10.f))
		{
			const int32 Step = FMath::Clamp(FMath::FloorToInt(GS->CoreProgress * 10.f), 1, 10);   // 10% ごとの段 = 進みを耳で読む（R-3・敵対役の指摘）
			Play(EId::CapTick, 1.f, nullptr, FOld::Same(), 0.f, FMath::Pow(2.f, XGearCCSound::CapTickRise() * float(Step - 1) / 12.f));
		}
		SndPrevCoreProg = GS->CoreProgress;
		// 🔴 音の第 3 段（docs/78 §5z-5 = 拠点の「中立に戻る」）+ 批評 第 1 ラウンドの直し（役 B 3 = 自分の側 → 中立で「取られた」が鳴らず、
		//    中立の音〔いつもの音の最大 + 1.8 LU〕だけだった = 大事な音の窓が消えていた）。口 3 の時だけ（口 2 以下 = 前の割り当て）:
		//    xgear.CCSfxCapNeutral 1（既定）= 相手の側 → 中立だけ「中立に戻る」（コア 0.85・サブ 0.7）・自分の側 → 中立 = 「取られた」
		//    2 = 第 1 ラウンドの割り当て（どちらの側から戻っても中立の音・自分の側だった 1.0 / 0.85）/ 0 = 第 2 段（相手の側 → 中立 = 鳴らさない）
		const int32 NeuMode = XGearCCSound::IsStage3() ? XGearCCSound::CapNeutralMode() : 0;
		auto CapLog = [&](const TCHAR* Which, int32 From, int32 To, const TCHAR* Snd)
		{
			if (XGearCCSound::LogOn()) { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-CAP] %s 持ち主 %d → %d（自分 %d・口 xgear.CCSfxCapNeutral %d）= %s"), Which, From, To, Mine, NeuMode, Snd); }
		};
		if (SndPrevCore != -2 && GS->CoreOwner != SndPrevCore)
		{
			// 🔴 HUD4b 段 G1: 出来事の帯 = コアの制圧と奪われ（自チームが取った = 自チームの色・ほか = 白）
			if (XGearCCCfg::Hud4Live())
			{
				if (GS->CoreOwner == Mine) { H4BandPush(4, TEXT("コアを制圧"), TEXT("・味方"), true); }
				else if (GS->CoreOwner >= 0 && SndPrevCore == Mine) { H4BandPush(4, TEXT("コアを奪われた"), TEXT("・敵"), false); }
				else if (GS->CoreOwner >= 0) { H4BandPush(4, TEXT("コアを敵が制圧"), FString(), false); }
				else if (SndPrevCore == Mine) { H4BandPush(4, TEXT("コアが中立に戻った"), FString(), false); }
			}
			const bool bNeu = GS->CoreOwner < 0 && (NeuMode == 2 || (NeuMode == 1 && SndPrevCore != Mine));
			if (GS->CoreOwner == Mine) { XGearCCSound::Announce(XGearCCSound::EVo::CoreUp); Play(EId::CapTaken); CapLog(TEXT("コア"), SndPrevCore, GS->CoreOwner, TEXT("cap_taken")); }
			else if (bNeu) { Play(EId::CapNeutral, (NeuMode == 2 && SndPrevCore == Mine) ? 1.f : 0.85f, nullptr, FOld::None()); CapLog(TEXT("コア"), SndPrevCore, GS->CoreOwner, TEXT("cap_neutral")); }
			else if (SndPrevCore == Mine || GS->CoreOwner >= 0) { Play(EId::CapLost); CapLog(TEXT("コア"), SndPrevCore, GS->CoreOwner, TEXT("cap_lost")); }
			else { CapLog(TEXT("コア"), SndPrevCore, GS->CoreOwner, TEXT("鳴らさない")); }
		}
		if (SndPrevCore != -2 && GS->CoreOwner != SndPrevCore && SndPrevCore == Mine) { XGearCCSound::Announce(XGearCCSound::EVo::CoreDown); }   // 🔴 声: 自分のチームのコアを取られた（中立へ戻された時も）
		SndPrevCore = GS->CoreOwner;
		const int8 SubNow[2] = { GS->SubOwner0, GS->SubOwner1 };
		for (int32 k = 0; k < 2; ++k)
		{
			if (SndPrevSub[k] != -2 && SubNow[k] != SndPrevSub[k])
			{
				if (XGearCCCfg::Hud4Live())   // 🔴 HUD4b 段 G1: 出来事の帯 = サブ拠点（番号 = 地図の印の 1 / 2）
				{
					const FString Sn = FString::Printf(TEXT("サブ拠点 %d"), k + 1);
					if (SubNow[k] == Mine) { H4BandPush(5 + k, Sn + TEXT(" を制圧"), TEXT("・味方"), true); }
					else if (SubNow[k] >= 0 && SndPrevSub[k] == Mine) { H4BandPush(5 + k, Sn + TEXT(" を奪われた"), TEXT("・敵"), false); }
					else if (SubNow[k] >= 0) { H4BandPush(5 + k, Sn + TEXT(" を敵が制圧"), FString(), false); }
				}
				const TCHAR* SubName = k == 0 ? TEXT("サブ 0") : TEXT("サブ 1");
				const bool bNeuS = SubNow[k] < 0 && (NeuMode == 2 || (NeuMode == 1 && SndPrevSub[k] != Mine));
				if (SubNow[k] == Mine) { Play(EId::CapTaken, 0.7f); CapLog(SubName, SndPrevSub[k], SubNow[k], TEXT("cap_taken")); }
				else if (bNeuS) { Play(EId::CapNeutral, (NeuMode == 2 && SndPrevSub[k] == Mine) ? 0.85f : 0.7f, nullptr, FOld::None()); CapLog(SubName, SndPrevSub[k], SubNow[k], TEXT("cap_neutral")); }
				else if (SndPrevSub[k] == Mine || SubNow[k] >= 0) { Play(EId::CapLost, 0.85f); CapLog(SubName, SndPrevSub[k], SubNow[k], TEXT("cap_lost")); }   // 大事な音 = サブ拠点でも撃ち合いの束に負けない（敵対役の指摘 = 0.7 で −3.1 dB）
				else { CapLog(SubName, SndPrevSub[k], SubNow[k], TEXT("鳴らさない")); }
			}
			SndPrevSub[k] = SubNow[k];
		}
		if (!bSndWarn && GS->MatchStartTime >= 0.f && GS->Elapsed() >= GS->EndgameAtSec - 20.f && GS->Elapsed() < GS->EndgameAtSec && GS->Phase != EXGearCCPhase::Ended)
		{
			bSndWarn = true;
			Play(EId::EndgameWarn);
		}
		if (!bSndBridge && GS->BridgeFallTime >= 0.f) { bSndBridge = true; Play(EId::Bridge); if (XGearCCCfg::Hud4Live()) { H4BandPush(7, TEXT("可動橋が倒れる"), FString(), false); } }   // 🔴 HUD4b 段 G1
		{
			// 🔴 HUD4b 段 G1: 終盤の暗闇の始まり（暗闇の口が入・試合の秒が暗くなり始めを越えた時に 1 回）
			static TWeakObjectPtr<const UWorld> DarkBandW;
			static bool bDarkBand = false;
			if (DarkBandW.Get() != GetWorld()) { DarkBandW = GetWorld(); bDarkBand = false; }
			if (!bDarkBand && XGearCCDark::On() && GS->MatchStartTime >= 0.f && GS->Elapsed() >= XGearCCDark::StartTEff() && GS->Phase != EXGearCCPhase::Ended)
			{
				bDarkBand = true;
				if (XGearCCCfg::Hud4Live()) { H4BandPush(8, TEXT("終盤の暗闇"), FString(), false); }
			}
		}
		if (GS->Phase == EXGearCCPhase::PreMatch && SndPrevPhase != uint8(EXGearCCPhase::PreMatch)) { bSndCueGo = false; }
		if (GS->Phase == EXGearCCPhase::PreMatch && GS->PreEndTime > 0.f)
		{
			const float Left = GS->PreEndTime - GS->Now();
			const int32 N = FMath::CeilToInt(Left);
			if (XGearCCSound::MatchCueOn())
			{
				// 🔴 docs/78 §5z-25: 3・2・1（声 + 秒読みの音・1 秒おき）。途中から入った時 = 境から 0.25 秒より後の数は鳴らさない（次の境から）
				if (N != SndPrevCount && N >= 1 && N <= 3 && Left > float(N) - 0.25f) { XGearCCSound::MatchCueCount(N); }
				if (Left <= 0.f && !bSndCueGo) { bSndCueGo = true; XGearCCSound::MatchCueGo(0); UE_LOG(LogTemp, Warning, TEXT("[CC-CUE] 0 の合図 = 時計で（出撃の秒読みの残り %.3f 秒・相は まだ出撃前）"), Left); }
			}
			else if (N != SndPrevCount && N >= 1 && N <= 5) { Play(EId::Countdown); }
			SndPrevCount = N;
		}
		if (SndPrevPhase == uint8(EXGearCCPhase::PreMatch) && GS->Phase == EXGearCCPhase::Playing)
		{
			if (XGearCCSound::MatchCueOn())
			{
				// 🔴 docs/78 §5z-25: 0 = 機体が動ける瞬間。時計で鳴らせなかった時（相の知らせが先に届いた・秒読みが短い）= 相が替わった時に
				if (!bSndCueGo) { bSndCueGo = true; XGearCCSound::MatchCueGo(1); UE_LOG(LogTemp, Warning, TEXT("[CC-CUE] 0 の合図 = 相が替わった時に")); }
			}
			else { Play(EId::Countdown, 1.3f); XGearCCSound::Announce(XGearCCSound::EVo::Start); }   // 前: 0 の音 + 女性の開始の声（高台の山びこ）
		}
		{
			// 🔴 声: 残り 1 分（1 試合に 1 回・延長では鳴らさない）
			static bool bVoOneMin = false;
			if (GS->Phase == EXGearCCPhase::PreMatch) { bVoOneMin = false; }
			const float Left = GS->MatchLengthSec - GS->Elapsed();
			if (!bVoOneMin && GS->MatchStartTime >= 0.f && GS->MatchLengthSec > 90.f && Left <= 60.f && Left > 50.f && GS->Phase != EXGearCCPhase::Ended && GS->Phase != EXGearCCPhase::Overtime && GS->Phase != EXGearCCPhase::PreMatch) { bVoOneMin = true; XGearCCSound::Announce(XGearCCSound::EVo::OneMin); }
		}
		if (GS->Phase == EXGearCCPhase::Overtime && SndPrevPhase != uint8(EXGearCCPhase::Overtime) && SndPrevPhase != 255) { Play(EId::Overtime, 1.f, nullptr, FOld::None()); }   // 新: 延長に入った
		if (!bSndEnded && GS->Phase == EXGearCCPhase::Ended)
		{
			bSndEnded = true;
			const bool bDraw = (GS->Winner != Mine && GS->Winner != 1 - Mine);
			Play(EId::MatchEnd, 1.f, nullptr, FOld::None());   // 新: 決着の 1 打（勝敗の音は表の頭 0.7 秒の後）
			if (bDraw) { Play(EId::Draw, 1.f, nullptr, FOld::As(EId::Lose, 0.6f)); }   // 前 = 負けの音 × 0.6
			else { Play(GS->Winner == Mine ? EId::Win : EId::Lose); XGearCCSound::AnnounceAfter(GS->Winner == Mine ? XGearCCSound::EVo::Win : XGearCCSound::EVo::Lose, XGearCCSound::MatchEndVoSec()); }   // 🔴 docs/78 §5z-25: 終了の音 → その後に勝敗の声（口が切・終了の音が無い = 前のとおり同時）   // 🔴 声: 勝利・敗北
			SndEndLogAt = Now + 2.5f;   // 最後の音を出し切ってから数える
		}
		SndPrevPhase = uint8(GS->Phase);
	}
	if (SndEndLogAt > 0.f && Now >= SndEndLogAt) { SndEndLogAt = -1.f; XGearCCSound::LogCounts(TEXT("試合の終わり")); }
	XGearCCSound::Tick(W, Me, W->GetDeltaSeconds());   // 🔴 新: 頭の遅らせ・ループ・世界の出来事・聴き比べ・録音
}

// ════ 🔴 docs/78 §5k-3: Tab の得点表（見た目の判断はしない = 定位置に置くだけ）════
void AXGearCCHUD::DrawTabBoard(AXGearCCPawn* Me)
{
	APlayerController* PCx = GetOwningPlayerController();
	const AXGearCCGameState* GSt = AXGearCCGameState::Get(GetWorld());
	if (!Canvas || !Me || !PCx || !GSt || Me->MaxHP <= 0.f || !PCx->IsInputKeyDown(EKeys::Tab)) { return; }
	if (XGearCCFlow::IsMenu()) { return; }   // 画面の段（2026-11-24 = 入口の画面も）
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sc = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team;
	auto Text = [&](float X, float Y, const FString& S, const FLinearColor& C)
	{
		FCanvasTextItem T(FVector2D(X, Y), FText::FromString(S), F, C);
		T.Scale = FVector2D(Sc, Sc);
		T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
		Canvas->DrawItem(T);
	};
	FCanvasTileItem Bg(FVector2D(W * 0.18f, H * 0.18f), FVector2D(W * 0.64f, H * 0.52f), FLinearColor(0.02f, 0.03f, 0.05f, 0.78f));
	Bg.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Bg);
	Text(W * 0.2f, H * 0.2f, TEXT("得点表（Tab）  ・  相手の行は 撃破・アシスト・被撃破 だけ（ほかは試合の後のリザルトで）"), FLinearColor(0.85f, 0.88f, 0.95f));
	static const float Cx[8] = { 0.f, 0.12f, 0.22f, 0.27f, 0.32f, 0.38f, 0.45f, 0.52f };
	static const TCHAR* Hd[8] = { TEXT("名前"), TEXT("ロール"), TEXT("撃破"), TEXT("アシ"), TEXT("被撃"), TEXT("制圧 s"), TEXT("与ダメ"), TEXT("回復") };
	const float X0 = W * 0.2f, Y0 = H * 0.25f, Rh = H * 0.04f;
	for (int32 c = 0; c < 8; ++c) { Text(X0 + W * Cx[c], Y0, Hd[c], FLinearColor(0.7f, 0.74f, 0.8f)); }
	// 味方 = 味方だけの器（全部の欄）。届いていなければ全員の行（撃破・アシスト・被撃破）
	TArray<FXGearCCFinalRow> Al;
	for (TActorIterator<AXGearCCTeamState> It(GetWorld()); It; ++It) { if (It->Team == Mine) { Al = It->AllyTabRows; } }
	const bool bAllyFull = Al.Num() > 0;
	if (!bAllyFull) { for (const FXGearCCFinalRow& R : GSt->TabRows) { if (R.Team == Mine) { Al.Add(R); } } }
	TArray<FXGearCCFinalRow> En;
	for (const FXGearCCFinalRow& R : GSt->TabRows) { if (R.Team != Mine) { En.Add(R); } }
	int32 Row = 1;
	auto Line = [&](const FXGearCCFinalRow& R, bool bFull)
	{
		const float Y = Y0 + Rh * float(Row++);
		const FXGearCCStats& St = R.Stats;
		const FString Cells[8] = { (R.Team == Mine && R.Name == Me->NameTag) ? FString::Printf(TEXT("%s（自分）"), *R.Name) : R.Name, Roles[FMath::Clamp(int32(R.Role), 0, RoleCount() - 1)].Name,
		                           FString::FromInt(St.Kills), FString::FromInt(St.Assists), FString::FromInt(St.Deaths),
		                           bFull ? FString::FromInt(FMath::FloorToInt(St.CaptureSec)) : FString(TEXT("—")), bFull ? FString::FromInt(FMath::FloorToInt(St.Damage)) : FString(TEXT("—")),
		                           bFull ? FString::FromInt(FMath::FloorToInt(St.Healing)) : FString(TEXT("—")) };
		for (int32 c = 0; c < 8; ++c) { Text(X0 + W * Cx[c], Y, Cells[c], c == 0 ? XGearCCCfg::TeamColor(R.Team, Mine) : FLinearColor::White); }
	};
	for (const FXGearCCFinalRow& R : Al) { Line(R, bAllyFull); }
	Row += 1;
	for (const FXGearCCFinalRow& R : En) { Line(R, false); }
}

// ════ 🔴 段 6 ③: 撃破の列（右上）・地図（右下）・被弾の向きと制圧の輪（照準の周り）= 定位置だけ（見た目の判断はしない）════
void AXGearCCHUD::DrawMatchExtras(AXGearCCPawn* Me)
{
	const AXGearCCGameState* G = AXGearCCGameState::Get(GetWorld());
	if (!Canvas || !Me || !G || Me->MaxHP <= 0.f) { return; }
	if (XGearCCFlow::IsMenu()) { return; }   // 画面の段（2026-11-24 = 入口の画面も）
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sc = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team;
	const float Now = G->Now();
	const bool bV2 = XGearCCCfg::HudLook() != 0;   // 🔴 段 6 b
	auto Text = [&](float Xp, float Yp, const FString& S, const FLinearColor& C)
	{
		if (LookIsList()) { LookTextAt(Xp, Yp, S, C, Sc, 0); return; }
		FCanvasTextItem T(FVector2D(Xp, Yp), FText::FromString(S), F, C);
		T.Scale = FVector2D(Sc, Sc);
		T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
		Canvas->DrawItem(T);
	};
	auto Tile = [&](float Xp, float Yp, float Wp, float Hp, const FLinearColor& C)
	{
		if (LookIsList()) { LookTileAt(Xp, Yp, Wp, Hp, C, false); return; }
		FCanvasTileItem Ti(FVector2D(Xp, Yp), FVector2D(Wp, Hp), C);
		Ti.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Ti);
	};
	// ---- 右上: 撃破の列（8 秒以内）----
	int32 NFeed = 0;
	if (LookIsGlass()) { NFeed = DrawGlassFeed(Me, G); }   // 🔴 §5u-1・§5u-3: ガラスの板 1 枚に「倒した側の紋章 → 砕けた結晶 → 倒された側の紋章」（名前なし）
	else
	for (int32 i = G->KillFeed.Num() - 1; i >= 0 && NFeed < 5; --i)
	{
		const FXGearCCKillRow& K = G->KillFeed[i];
		if (Now - K.Time > 8.f) { continue; }
		const float Yp = H * (0.03f + 0.035f * float(NFeed++));
		if (bV2) { Tile(W * 0.732f, Yp - H * 0.003f, W * 0.262f, H * 0.032f, FLinearColor(0.02f, 0.03f, 0.06f, 0.50f)); }   // 🔴 Ric 2026-11-24: 警告の帯の絵は撤廃（見え 3 の撃破の列も暗い板）
		Text(W * 0.74f, Yp, K.Killer, K.KillerTeam >= 0 ? XGearCCCfg::TeamColor(K.KillerTeam, Mine) : FLinearColor::White);
		Text(W * 0.84f, Yp, TEXT("✕"), FLinearColor(0.9f, 0.9f, 0.9f));
		Text(W * 0.86f, Yp, K.Victim, XGearCCCfg::TeamColor(K.VictimTeam, Mine));
	}
	// ---- 右下: 地図（盤面の範囲・拠点・コア・サブ拠点・味方・見えている敵だけ）----
	int32 NSpot = 0;
	if (bV2) { NSpot = DrawLookMap(Me, G); }
	else if (const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld()))
	{
		const bool bWalk = B->WalkMin.X < B->WalkMax.X && B->WalkMin.Y < B->WalkMax.Y;   // 盤面の歩ける範囲（配置ファイルの bounds）が在ればそれ
		const FVector2D Bm = bWalk ? B->WalkMin : B->BoundsMin, BM = bWalk ? B->WalkMax : B->BoundsMax, Sz = BM - Bm;
		if (Sz.X > 1.f && Sz.Y > 1.f)
		{
			const float Mw = W * 0.18f, Mh = Mw * float(Sz.Y / Sz.X), Mx = W * 0.81f, My = H * 0.97f - Mh;
			Tile(Mx, My, Mw, Mh, FLinearColor(0.03f, 0.04f, 0.06f, 0.7f));
			auto ToMap = [&](const FVector2D& P) { return FVector2D(Mx + Mw * FMath::Clamp(float((P.X - Bm.X) / Sz.X), 0.f, 1.f), My + Mh * FMath::Clamp(float(1.0 - (P.Y - Bm.Y) / Sz.Y), 0.f, 1.f)); };   // 枠の内へ収める
			auto Dot = [&](const FVector2D& P, float R, const FLinearColor& C) { const FVector2D Q = ToMap(P); Tile(Q.X - R, Q.Y - R, 2.f * R, 2.f * R, C); };
			for (const FXGearCCSite& St : B->Sites)
			{
				if (St.Kind == TEXT("base")) { Dot(St.P, 4.f * Sc, St.Team >= 0 ? XGearCCCfg::TeamColor(St.Team, Mine) * 0.7f : FLinearColor::Gray); }
				else if (St.Kind == TEXT("sub")) { Dot(St.P, 3.f * Sc, FLinearColor(0.8f, 0.8f, 0.8f, 0.9f)); }
			}
			Dot(FVector2D::ZeroVector, 4.f * Sc, FLinearColor(1.f, 0.85f, 0.4f, 0.95f));   // コア（盤面の中心）
			const AXGearCCTeamState* MyTs = nullptr;
			for (TActorIterator<AXGearCCTeamState> It(GetWorld()); It; ++It) { if (It->Team == Mine) { MyTs = *It; } }
			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
			{
				if (It->Team == Mine && !It->bDead && It->MaxHP > 0.f && *It != Me) { Dot(It->MapXY(), 2.5f * Sc, XGearCCCfg::TeamColor(Mine, Mine)); }
			}
			if (MyTs) { for (const TObjectPtr<AXGearCCPawn>& E : XGearCCJam::Seen(MyTs)) { if (E) { Dot(E->MapXY(), 2.5f * Sc, XGearCCCfg::TeamColor(1 - Mine, Mine)); ++NSpot; } } }
			Dot(Me->MapXY(), 3.f * Sc, FLinearColor::White);
		}
	}
	// 🔴 docs/78 §5z-15（仮の見え）: ジャマーの奥の手の間 = 主射撃を撃てない = 照準の下に短い棒 2 本
	if (Me && Me->RoleIdx == 4 && !Me->bDead && (XGearCCCfg::TuneOf(GetWorld()) & 16) != 0 && (Me->AltBits & 1) != 0 && Me->NetSkill.AltOn == 0)
	{
		const float Cw = float(Canvas->SizeX), Ch = float(Canvas->SizeY);
		const FLinearColor Cn(1.f, 0.66f, 0.90f, 0.85f);
		DrawRect(Cn, Cw * 0.5f - Ch * 0.022f, Ch * 0.5f + Ch * 0.030f, Ch * 0.016f, Ch * 0.004f);
		DrawRect(Cn, Cw * 0.5f + Ch * 0.006f, Ch * 0.5f + Ch * 0.030f, Ch * 0.016f, Ch * 0.004f);
	}
	// 🔴 RI1 段 2（DESIGN_ri1.md §14.7・仮の見え）: オーバードライブの過熱の間 = 主射撃だけ撃てない = 照準の下の棒 2 本（上のジャマーと同じ形・熱の橙）+ 照準のまわりの輪が 1.5 秒で減る。
	//   読むのは持ち主だけの NetSkill.OdUntil・HeatUntil とサーバーの時刻（GameState::Now）
	if (Me && Me->RoleIdx == 0 && !Me->bDead && (XGearCCCfg::RiOf(GetWorld()) & 1) != 0 && (XGearCCCfg::RiLook() & 8) != 0)   // 🔴 xgear.CCRiLook の 8 = 過熱の輪
	{
		const AXGearCCGameState* GSh = AXGearCCGameState::Get(GetWorld());
		const float NowH = GSh ? GSh->Now() : 0.f;
		const float HeatL = Me->NetSkill.HeatUntil - NowH;
		if (GSh && NowH >= Me->NetSkill.OdUntil && HeatL > 0.f)
		{
			const float Cw = float(Canvas->SizeX), Chh = float(Canvas->SizeY);
			const FLinearColor Hc(1.f, 0.55f, 0.22f, 0.90f);
			DrawRect(Hc, Cw * 0.5f - Chh * 0.022f, Chh * 0.5f + Chh * 0.030f, Chh * 0.016f, Chh * 0.004f);
			DrawRect(Hc, Cw * 0.5f + Chh * 0.006f, Chh * 0.5f + Chh * 0.030f, Chh * 0.016f, Chh * 0.004f);
			const float Kh = FMath::Clamp(HeatL / XGearCC::Ri::HeatSec, 0.f, 1.f), Rr = Chh * 0.048f;
			const int32 Nsg = FMath::CeilToInt(48.f * Kh);
			for (int32 s = 0; s < Nsg; ++s)
			{
				const float A0 = -1.5707963f + 6.2831853f * float(s) / 48.f, A1 = -1.5707963f + 6.2831853f * FMath::Min(float(s + 1) / 48.f, Kh);
				DrawLine(Cw * 0.5f + Rr * FMath::Cos(A0), Chh * 0.5f + Rr * FMath::Sin(A0), Cw * 0.5f + Rr * FMath::Cos(A1), Chh * 0.5f + Rr * FMath::Sin(A1), Hc, FMath::Max(1.5f, Chh * 0.0028f));
			}
			static int32 SRiHeatN = 0; static float SRiHeatLogT = -99.f;
			++SRiHeatN;
			const float Twh = GetWorld()->GetTimeSeconds();
			if (Twh - SRiHeatLogT >= 10.f || Twh < SRiHeatLogT) { SRiHeatLogT = Twh; UE_LOG(LogTemp, Warning, TEXT("[CC-RI] HUD: 過熱の輪を描いた（累計 %d フレーム・残り %.2f 秒）"), SRiHeatN, HeatL); }
		}
	}
	// ---- 照準の周り: 被弾の向き（持ち主だけの HitFrom・1 秒）----
	const FVector2D Cn(W * 0.5f, H * 0.5f);
	if (!bHitSerialInit) { bHitSerialInit = true; HitSerialSeen = Me->HitFrom.Serial; }
	if (Me->HitFrom.Serial != HitSerialSeen)
	{
		HitSerialSeen = Me->HitFrom.Serial;
		HitDirT = GetWorld()->GetTimeSeconds();
		HitDirFrom = Me->HitFrom.Origin;
		{ const FVector D0 = HitDirFrom - Me->GetActorLocation(); HitBear0 = FMath::RadiansToDegrees(FMath::Atan2(D0.Y, D0.X)); HitMe0 = Me->GetActorLocation(); bHitRotLogged = false; }
		if (HitDirT - HitLogT >= 1.f) { HitLogT = HitDirT; UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 被弾の向き（持ち主だけ）= 当たりの源 (%.0f, %.0f)"), HitDirFrom.X / 100.f, HitDirFrom.Y / 100.f); }   // 1 秒に 1 回まで（監査 段 6 b C-4）
	}
	if (!bHitRotLogged && GetWorld()->GetTimeSeconds() - HitDirT >= 0.9f)
	{
		// 🔴 監査 段 6 c C-1 の計器: 弧の向き（世界の方位）が 0.9 秒の間に回った角 = 手元の自機が動いてもずれないか
		bHitRotLogged = true;
		const FVector D1 = HitDirFrom - Me->GetActorLocation();
		const float B1 = FMath::RadiansToDegrees(FMath::Atan2(D1.Y, D1.X));
		const float Rot = FMath::Abs(FMath::FindDeltaAngleDegrees(HitBear0, B1));
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 被弾の向きの弧: 0.9 秒の間に回った角 %.0f°（自機が動いた %.1f m・配った点まで %.0f m）"), Rot, float(FVector::Dist2D(Me->GetActorLocation(), HitMe0)) / 100.f, float(FVector::Dist2D(HitDirFrom, HitMe0)) / 100.f);
	}
	if (GetWorld()->GetTimeSeconds() - HitDirT < (bV2 ? 1.5f : 1.f))
	{
		float CamYaw = Me->GetActorRotation().Yaw;
		if (APlayerController* PCx = GetOwningPlayerController()) { if (PCx->PlayerCameraManager) { CamYaw = PCx->PlayerCameraManager->GetCameraRotation().Yaw; } }
		const FVector D = HitDirFrom - Me->GetActorLocation();
		const float Rel = FMath::DegreesToRadians(FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)) - CamYaw);
		const float R0 = H * 0.08f, R1 = H * 0.11f;
		const FVector2D Dir(FMath::Sin(Rel), -FMath::Cos(Rel));   // 画面の上 = 前
		if (bV2) { DrawLookHitArc(Rel, GetWorld()->GetTimeSeconds() - HitDirT); }
		else { DrawLine(Cn.X + Dir.X * R0, Cn.Y + Dir.Y * R0, Cn.X + Dir.X * R1, Cn.Y + Dir.Y * R1, FLinearColor(1.f, 0.35f, 0.3f), 5.f); }
	}
	// ---- 照準の周り: 制圧の輪（コアの内部に居る間・進み = GameState）----
	if (const UXGearCCBoard* B2 = UXGearCCBoard::Get(GetWorld()))
	{
		const bool bIn = !Me->bDead && Me->MapXY().Size() <= B2->ZoneRM && !(Me->Move && Me->Move->bFlying);
		if (bIn && G->CoreCapTeam >= 0)
		{
			const int32 Seg = 32, Nf = FMath::Clamp(FMath::RoundToInt(G->CoreProgress * float(Seg)), 0, Seg);
			const float Rr = H * 0.06f;
			const FLinearColor Rc = XGearCCCfg::TeamColor(G->CoreCapTeam, Mine);
			for (int32 k = 0; k < Nf; ++k)
			{
				const float A0 = 2.f * PI * float(k) / float(Seg), A1 = 2.f * PI * float(k + 1) / float(Seg);
				DrawLine(Cn.X + FMath::Sin(A0) * Rr, Cn.Y - FMath::Cos(A0) * Rr, Cn.X + FMath::Sin(A1) * Rr, Cn.Y - FMath::Cos(A1) * Rr, Rc, 3.f);
			}
		}
	}
	if (GetWorld()->GetTimeSeconds() - TabLogT >= 10.f)
	{
		// 🔴 形 A の証拠（監査 段 6 D-1）: 手元に届いた得点表 = 敵の行の制圧・与ダメ・回復の合計（0 であるべき）・味方だけの行（全部の欄）
		TabLogT = GetWorld()->GetTimeSeconds();
		float EnSum = 0.f, AlCap = 0.f;
		int32 NEn = 0, NAl = 0;
		for (const FXGearCCFinalRow& R : G->TabRows) { if (R.Team != Mine) { ++NEn; EnSum += R.Stats.CaptureSec + R.Stats.Damage + R.Stats.Healing; } }
		for (TActorIterator<AXGearCCTeamState> It(GetWorld()); It; ++It) { if (It->Team == Mine) { NAl = It->AllyTabRows.Num(); for (const FXGearCCFinalRow& R : It->AllyTabRows) { AlCap += R.Stats.CaptureSec + R.Stats.Damage + R.Stats.Healing; } } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-TAB] 手元（%s）: 全員の行 %d（敵の行 %d・その制圧・与ダメ・回復の合計 %.0f）・味方だけの行 %d（全部の欄の合計 %.0f）・撃破の列 %d 行・見えている敵 %d"),
		       GetNetMode() == NM_Client ? TEXT("クライアント") : TEXT("親"), G->TabRows.Num(), NEn, EnSum, NAl, AlCap, G->KillFeed.Num(), NSpot);
	}
	if (ExtrasLogged % 600 == 0 && bV2) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 機体を囲む枠: 描いた %d 回（累計・見通しの在る機体だけ）"), LookBracketN); }
	if (ExtrasLogged % 600 == 0 && bV2) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 味方の名札（p228・xgear.CCHudAllyLook %d）: 役の字と名前を描いた %d 回・壁越しで描かなかった %d 回・分身で描かなかった %d 回（累計）｜ 名札の字 %.1f px（この画面・0 = 前の書体と大きさ）"),
		GXGearCCHudAllyLook, LookAllyNameN, LookAllyHiddenN, LookAllyDecoyN, LookNamePx()); }
	if (ExtrasLogged % 600 == 0 && bV2) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 印の見通し（2 本目 = %s）: 船体の中の点が通って印が付いた %d 回・空中の点（+2.0 m）だけが通った %d 回・そのうち印を付けた %d 回（全身が隠れた敵への印 = 0 であるべき）｜ 塞いだ物: %s"),
		GXGearCCHudLosHi == 2 ? TEXT("前の作り +2.0 m") : (GXGearCCHudLosHi == 0 ? TEXT("低い点だけ") : TEXT("船体の中")), LookLosHiN, LookLosAirOnlyN, LookLosAirMarkN, LookLosBlockers.Num() ? *FString::Join(LookLosBlockers, TEXT("・")) : TEXT("—")); }
	if (++ExtrasLogged % 600 == 1) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 段 6 ③ の定位置: 撃破の列 %d 行（8 秒以内）・地図の見えている敵 %d・被弾の向き %s"), NFeed, NSpot, (GetWorld()->GetTimeSeconds() - HitDirT < 1.f) ? TEXT("出ている") : TEXT("—")); }
}
