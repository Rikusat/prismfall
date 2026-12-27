// XGearCCHUDLook — CORE CONQUEST の試合の HUD の見え（完成フェーズ 段 6 b・docs/89 §7・docs/92）。
//
//   🔴 切り替え = xgear.CCHudLook: 0 = 最初の見え（定位置だけ）/ 1 = 画面に直に描くまま大きさ・下地・残り秒を直した版 / 2 = UMG と UI 用の材の版（docs/92・既定）。
//   1 と 2 は同じ並びの関数を通る。違いは描く先: 1 = Canvas へ直に / 2 = 描く一覧（板・字・線）へ足して UXGearCCHudWidget が描く（切り子の板の材・にじまない字・計器）。
//   🔴 読む値は前と同じ器（配られた試合の状態・持ち主だけの計器・味方だけの器）。置く場所は docs/89 §7.1 のまま。寸法は画面の比（docs/64）。
#include "XGearCCHUD.h"
#include "XGearCCFx2.h"   // P1 VFX 手触り: 当てた数字の出方
#include "XGearCCHudWidget.h"
#include "XGearCCDark.h"   // tune6 段 4: 暗闇の重み（HUD の明るさの口）
#include "XGearCCGameState.h"
#include "XGearCCBoard.h"
#include "XGearCCProbe.h"   // HUD4i（計器の 1 行）
#include "XGearCCCfg.h"
#include "XGearCCFlow.h"
#include "XGearCCMeet.h"   // 🔴 HUD4 段 D: 作戦会議
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTeamState.h"
#include "XGearCCTuning.h"
#include "XGearCCSound.h"   // RI1 段 3: シールドが割れた合図の仮の音
#include "XGearCCVfx.h"     // RI1 段 3: 割った敵の所の粒 = 見通しの門
#include "EngineUtils.h"
#include "Engine/Canvas.h"
#include "CanvasItem.h"
#include "Engine/Engine.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"   // p228: xgear.CCHudNamePx
#include "XGearCCHudPartsGen.h"    // 🔴 見え 6: ガラスの板の数（生成物 = tools/ui/xgear_ui_prep.py）
#include "Engine/Texture2D.h"       // β P2: 部品の縦横の比
#include "XGearPlatform.h"          // 🔴 2026-11-24: 試合の用意の bot の強さ（設定）
#include "Engine/GameViewportClient.h"   // 🔴 2026-11-24: 入口の画面の記録（世界の描画を止めているか）
#include "Slate/SPostBufferUpdate.h"     // 🔴 HUD4: すりガラスの 1 枚のぼかし（試合の画を post buffer へ写す）
#include "XGearShell.h"                 // 🔴 HUD4 段 B: 確認部屋か（ストアのキーと練習の口の重なり）
#include "Camera/CameraActor.h"            // 🔴 HUD4b 段 G3: 勝ちのカメラ
#include "Camera/CameraComponent.h"
#include "SlateRHIRendererSettings.h"    // 🔴 HUD4: post buffer の解像度（半分）

using namespace XGearCC;
void XGearCCHudRadialEnsure(const TCHAR* Why);   // 🔴 HUD4i（XGearCCHudWidget.cpp）

// 🔴 p228（Ric 2026-11-23・docs/78 §5p-3・§5p-4）: 名札の字（味方と敵）= 細い書体・小さく。ほかの HUD の字の下限（LookMinPx）は変えない
static float GXGearCCHudNamePx = 15.f;
static FAutoConsoleVariableRef CVarXGearCCHudNamePx(TEXT("xgear.CCHudNamePx"), GXGearCCHudNamePx,
	TEXT("CC p228: 名札（機体の上の役の字と名前・味方と敵）の字の大きさ = 1080p の画素（em）。既定 15・下限 9。0 以下 = 前の書体（Regular）と前の大きさ（陰性対照）"));
// 🔴 β P2（Ric 2026-11-24・docs/78 §5u-1）: ガラスの板の濃さ = 明るい結晶の前でも数字が読める最小（ぼかすとき / ぼかさないとき）
static float GXGearCCHudGlassA = 0.40f;
static FAutoConsoleVariableRef CVarXGearCCHudGlassA(TEXT("xgear.CCHudGlassA"), GXGearCCHudGlassA,
	TEXT("CC β P2: 見え 4 のガラスの板の濃さ（後ろをぼかすとき・既定 0.40）"));
// 🔴 β P2（§5v-3）: 名札（機体の上の札）と当たりの数を画面の内へ寄せる（0 = 寄せない = 陰性対照 = 端で切れる）
static int32 GXGearCCHudTagClamp = 1;
static FAutoConsoleVariableRef CVarXGearCCHudTagClamp(TEXT("xgear.CCHudTagClamp"), GXGearCCHudTagClamp,
	TEXT("CC β P2 §5v: 機体の上の札と当たりの数を画面の内へ寄せる（1 = 既定 / 0 = 寄せない = 端で切れる・陰性対照）"));
// 🔴 β P2（§5v-2）: UI の面積の計器（升 横 160 × 縦 90）を 10 秒ごとに記録する（0 = 撮る口の枚だけ）
static int32 GXGearCCHudAreaLog = 1;
static FAutoConsoleVariableRef CVarXGearCCHudAreaLog(TEXT("xgear.CCHudAreaLog"), GXGearCCHudAreaLog,
	TEXT("CC β P2 §5v: UI の面積の計器 [CC-HUD-AREA] を 10 秒ごとに出す（1 = 既定 / 0 = 撮る口の枚の時だけ）"));
static FString GXGearCCHudAreaTag;   // 撮る口が枚の名前を置く（次の描きで 1 回だけ記録して空に戻す）
// 🔴 Ric 2026-11-24（docs/94 §2.10「CC は組んだ後、同じ並べ方で撮って、この見本と見比べる」）: 部品の並べ（確かめ専用・既定 0 = 出さない）
static int32 GXGearCCHudPartSheet = 0;
static FAutoConsoleVariableRef CVarXGearCCHudPartSheet(TEXT("xgear.CCHudPartSheet"), GXGearCCHudPartSheet,
	TEXT("CC 確かめ: 1 = 試合の HUD の代わりに部品の並べを描く（上 = 右クリックの絵 5 つを枠に入れて 240 px・見本 RMB_in_U51C_A4 と同じ並び / 中 = 同じ 5 つを 48 px / "
	     "下 = 役ごとの Q・E・F・右クリックを試合の大きさで + 役の印を名簿・自機の板・名札の大きさで）。0 = 既定（出さない）"));
// 🔴 見え 6（Ric 2026-11-25・docs/94 §2.8 の追記 2・docs/92 §8.7）= Ric のガラスの板（U81・U83〜U89・U72・U73）で組む
static float GXGearCCHudGlassIn = 0.70f;
static FAutoConsoleVariableRef CVarXGearCCHudGlassIn(TEXT("xgear.CCHudGlassIn"), GXGearCCHudGlassIn,
	TEXT("CC 見え 6: ガラスの板の「中」の不透明度（縁と光は明るいまま）。既定 0.70 = Ric 2026-11-25（docs/78 §5z・P7_2 のいちばん濃い版）/ 前 0.40"));
static int32 GXGearCCHudPctOut = 1;
static FAutoConsoleVariableRef CVarXGearCCHudPctOut(TEXT("xgear.CCHudPctOut"), GXGearCCHudPctOut,
	TEXT("CC 見え 6: コアの制圧の % の置き場（1 = 板の外の左右 = 既定 / 0 = 溝の端に乗せる）"));
static int32 GXGearCCHudTabMode = 0;
static FAutoConsoleVariableRef CVarXGearCCHudTabMode(TEXT("xgear.CCHudTabMode"), GXGearCCHudTabMode,
	TEXT("CC 見え 6: 左下の自機の板の左上の札に置く物（0 = 役の印 = 既定 / 1 = 空 / 2 = HP の数）"));
static int32 GXGearCCHudSkillGlow = -1;
static FAutoConsoleVariableRef CVarXGearCCHudSkillGlow(TEXT("xgear.CCHudSkillGlow"), GXGearCCHudSkillGlow,
	TEXT("CC: スキルの枠の外側の「使える光」（-1 = 見えに従う = 見え 6 は無し・見え 5 以下は有り / 0 = 無し / 1 = 有り = 前の見え）"));
static int32 GXGearCCHudPartHide = 0;
static FAutoConsoleVariableRef CVarXGearCCHudPartHide(TEXT("xgear.CCHudPartHide"), GXGearCCHudPartHide,
	TEXT("CC の監査（はみ出しと要らない光）: 部品の群を描かない（ビット 1 U81・2 U83・4 U84・8 U85・16 U86・32 U87・64 U88・128 U89・256 U51・512 U72 / U73・1024 窓の中の印"
	     "・2048 板の中の字・4096 板の中の棒・線・弧・印〔Ric 2026-11-25 の 4 = 群に入っていなかった描く物〕・8192 ストアの見え（口 16・RI1 段 5a = 丸ごと描かない）・16384 ストアの中身だけ描かない（R の画面の暗い幕は残す = RI1 段 5b C））"), ECVF_Cheat);
static int32 GXGearCCHudAuditBad = 0;
static FAutoConsoleVariableRef CVarXGearCCHudAuditBad(TEXT("xgear.CCHudAuditBad"), GXGearCCHudAuditBad,
	TEXT("CC の監査の陰性対照（ビット）: 1 = キーの小札 U88 を記録の箱の 1.6 倍に描く / 2 = 得点の帯 U81 の左の 40〜95 px に薄い光（遠い光）/ 4 = 自機の板 U86 の中から外へ出る字 / 8 = 置けない Q の揺れに四角の赤い被せを重ねる（枠の八角の外に出る = tune2 の最初の描き方）/ 16 = 仮のブーストの計器（tune9）の外へ赤い光をはみ出させる（監査が落とす事を見せる）/ 128 = ストアのポーチの箱の左の外へ赤い板（RI1 段 5a・tools/ui/xgear_ui_bleed_store.py が落とす事を見せる）"), ECVF_Cheat);
// 🔴 Ric 2026-11-25 の 4（はみ出しの監査で見つけた）: コアの見出し U83 の拠点の印と輪を板の高さに収める（前 = 輪の外の端が板の上下へ 1〜3 px 出ていた）
static int32 GXGearCCHudSiteFit = 1;
static FAutoConsoleVariableRef CVarXGearCCHudSiteFit(TEXT("xgear.CCHudSiteFit"), GXGearCCHudSiteFit,
	TEXT("CC 見え 6: コアの見出しの拠点の印と輪を板の高さに収める（1 = 既定 / 0 = 前の大きさ = 輪が板の上下へ出る）"));
static FString GXGearCCHudRectTag;   // 撮る口が枚の名前を置く（次の描きで部品の箱を 1 回だけ記録して空に戻す）
static float GXGearCCHudGlassA0 = 0.55f;
static FAutoConsoleVariableRef CVarXGearCCHudGlassA0(TEXT("xgear.CCHudGlassA0"), GXGearCCHudGlassA0,
	TEXT("CC β P2: 見え 4 のガラスの板の濃さ（xgear.CCHudBlur 0 = ぼかさないとき・既定 0.55）"));

// 🔴 RI1 段 3: エナジーシールドの HUD（左下の値と刻み・味方の行の値・頭上の棒・割れた合図）。1 = 既定 / 0 = 描かない・鳴らさない（重さの A-B-A・前の HUD へ戻す口）。XGearCCHUD.cpp も読む
// 🔴 RI1 段 3（監査 1 巡目 気づき 2）: 割った知らせの行の名前と紋章。0 = 見通しの門を通った相手だけ（既定・見えない相手は「敵」）/ 1 = いつも名前
int32 GXGearCCShieldBreakName = 0;
FAutoConsoleVariableRef CVarXGearCCShieldBreakName(TEXT("xgear.CCShieldBreakName"), GXGearCCShieldBreakName, TEXT("CC RI1 段 3: 割った知らせの行の名前。0 = 見えている相手だけ（既定）/ 1 = いつも名前"));
int32 GXGearCCShieldHud = 1;
FAutoConsoleVariableRef CVarXGearCCShieldHud(TEXT("xgear.CCShieldHud"), GXGearCCShieldHud, TEXT("CC RI1 段 3: エナジーシールドの HUD（左下の値・味方の行の値・頭上の棒・割れた合図）。1 = 既定 / 0 = 描かない（重さの A-B-A）"));
namespace
{
	FXGearCCHudList* GL = nullptr;   // 0 以外 = 描く一覧へ足す（xgear.CCHudLook 2）/ 0 = Canvas へ直に描く
	FXGearCCHudList* GLWorldPrev = nullptr;   // 🔴 HUD4c 4: 世界の印の区間の前の一覧（区間の終わりで戻す）
	int32 GXGearCCHudWorldUnder = 1;
	FAutoConsoleVariableRef CVarXGearCCHudWorldUnder(TEXT("xgear.CCHudWorldUnder"), GXGearCCHudWorldUnder, TEXT("CC HUD4c 4（Ric の確認部屋の 3 枚目・docs/94 §2.22）: 世界に付く印（コアの方向の印と距離・名札・敵の印・撃破の印）を定位置の HUD の板の下へ描く（1 = 既定 = 別の一覧を先に描く / 0 = 前 = 同じ一覧の後ろ = 板と字の上）"));
	const float KPx = 13.f;          // Canvas の倍率 1 の字 ≒ em 13 画素（一覧の字の大きさへの換算）
	float GTextHollow = 0.f;         // 🔴 HUD4b 段 G 直し 7: 字の輪郭だけ（0 = 塗る / 1 = 輪郭だけ）
	bool GTextBold = false;          // 🔴 HUD4b 段 G 直し 2: 太らせる字（帯の主の字が置いて戻す）
	bool GTextNoEdge = false;        // 🔴 HUD4f 直し 2: この間に足す字は暗い縁取りなし（撃破の知らせ）
	int32 GFaceForce = -1;           // 🔴 HUD4b 段 G 直し 3 / HUD4c 3: 字の種類を名指し（4 = 題字 = Chakra Petch の太い斜体）・−1 = 字から選ぶ
	float GTextClipX1 = 0.f;           // 🔴 HUD4f: > 0 = この間に足す字を画素の x < これだけ描く（撃破の知らせの字を左から拭き出す）
	float GH4DarkOv = -1.f;            // 🔴 HUD4f: ≥ 0 = この間のすりガラスの暗い色の濃さ（撃破の知らせ = 0.28・ほかの板 = xgear.CCHud4Dark 0.18）
	float GTextMinK = 1.f;           // 🔴 HUD4b 段 F2: 字の下限の倍率（ストアの字 = xgear.CCHud4StoreK まで下げる・H4Text が置いて戻す）
	float GH4RingCx = -1.f, GH4RingCy = -1.f;   // 🔴 HUD4b 段 F1: スキルを大きくした時の右の丸の中心（スキルの塊が置く = 同じフレームの丸が読む）
	float LookMinPx = 0.f;           // 一覧の字の下限（em の画素）= 画面の高さ × 0.0205（900 p で 18.5 = 字の高さ 13 px・docs/92 §3）。フレームの頭で置く
	bool G4 = false;                 // 🔴 β P2（§5u）: このフレームはガラスの見え（見え 4）
	bool G5 = false;                 // 🔴 β P2（§5v + お手本の配置）: このフレームは見え 5
	// 🔴 監査（はみ出しと要らない光・Ric 2026-11-25 の 4）の記録と隠す口 = 字・線・板の手がここを読む（手より先に置く）
	bool GRectOn = false;            // このフレームは部品の箱を記録する（撮る口が札を置いた）
	TArray<FString> GRectRows;
	bool PartHidden(int32 Bit) { return (GXGearCCHudPartHide & Bit) != 0; }
	// 部品の箱の記録（監査の「決めた形」を置く所）。Kind: img = 伸ばさない / five = 5 つに分けた / blur = ぼかしの形 / win = 印を入れる窓 / skill = スキルの枠 / glass = ガラスの板（Slate）/ cont = 入れ物の札 / text = 板の中の字
	void RectLog(const TCHAR* Id, const TCHAR* Kind, float X, float Y, float Wd, float Hd)
	{
		if (GRectOn) { GRectRows.Add(FString::Printf(TEXT("id=%s kind=%s x=%.2f y=%.2f w=%.2f h=%.2f"), Id, Kind, X, Y, Wd, Hd)); }
	}
	// 板の中に描く物（字 = 群 11・ビット 2048 / 棒・線・弧・印 = 群 12・ビット 4096）。GInPlate の間に描いた物の決めた形 = 板の和（道具 tools/ui/xgear_ui_bleed_screen.py）
	//   GInCont = 入れ物の札（メニューの札・板 = 箱で記録 = 字がその箱の内かを道具が確かめる）/ 空 = 部品の板（画素だけで確かめる）
	int32 GInPlate = 0, GContN = 0;
	FString GInCont;
	struct FInPlate
	{
		int32 PrevIn; FString PrevCont;
		FInPlate() : PrevIn(GInPlate), PrevCont(GInCont) { GInPlate = 1; }
		FInPlate(float X, float Y, float Wd, float Hd) : PrevIn(GInPlate), PrevCont(GInCont)
		{
			GInPlate = 1;
			if (Wd > 0.f && Hd > 0.f) { GInCont = FString::Printf(TEXT("C%d"), ++GContN); RectLog(*GInCont, TEXT("cont"), X, Y, Wd, Hd); }
		}
		~FInPlate() { GInPlate = PrevIn; GInCont = PrevCont; }
	};
	struct FOutPlate { int32 PrevIn; FString PrevCont; FOutPlate() : PrevIn(GInPlate), PrevCont(GInCont) { GInPlate = 0; GInCont.Reset(); } ~FOutPlate() { GInPlate = PrevIn; GInCont = PrevCont; } };
	bool InHidden(int32 Bit) { return GInPlate != 0 && PartHidden(Bit); }
	// 🔴 Ric 2026-11-25（docs/78 §5z）: 得点・時計・上の大きな数字・決着の点数 = Kanit = 字の種類 3（書体の組 7 の大きな数字）
	bool GBig = false;
	struct FBigNum { bool Prev; FBigNum() : Prev(GBig) { GBig = true; } ~FBigNum() { GBig = Prev; } };
	// 🔴 HUD4: 字間（em の比）= 次の字に掛ける（数字の升の字には掛けない）
	float GTrack = 0.f;
	bool GTrackChar = false;   // 🔴 HUD4b 段 G 直し 13: 字間を 1 字ずつ置いて効かせる（FTrackChar の間）
	struct FTrackChar { bool Prev; FTrackChar() : Prev(GTrackChar) { GTrackChar = true; } ~FTrackChar() { GTrackChar = Prev; } };
	struct FTrack { float Prev; explicit FTrack(float K) : Prev(GTrack) { GTrack = K; } ~FTrack() { GTrack = Prev; } };
	// 🔴 HUD4 段 B: 上の層へ描く間（GL = HUD の HudListTop）。一覧が無いフレーム（GL = nullptr）は何もしない
	struct FTopLayer { FXGearCCHudList* Prev; explicit FTopLayer(FXGearCCHudList* T) : Prev(GL) { if (GL && T) { GL = T; } } ~FTopLayer() { GL = Prev; } };
	// HUD の外（導線の画面の描き = XGearCCHUD.cpp）から板の中を開く・閉じる（入れ子 8 段まで）
	TArray<TPair<int32, FString>> GInStack;
	// 数字と記号だけの字（点・時計・秒・%・距離の m・×2・12 — 8）= 見え 4 は書体の組の数字の字（Face 2 = 斜めの Bold・桁は同じ幅の升）で描く
	bool IsNumStr(const FString& S)
	{
		bool bDigit = false;
		for (const TCHAR c : S)
		{
			if (c >= TEXT('0') && c <= TEXT('9')) { bDigit = true; continue; }
			if (c == TEXT(' ') || c == TEXT(':') || c == TEXT('.') || c == TEXT(',') || c == TEXT('%') || c == TEXT('/') || c == TEXT('+') || c == TEXT('-') || c == TEXT('m')
			    || c == TEXT('(') || c == TEXT(')') || c == TCHAR(0x00D7) || c == TCHAR(0x2212) || c == TCHAR(0x2014)) { continue; }
			return false;
		}
		return bDigit;
	}
	int32 FaceOf(const FString& S) { if (GFaceForce >= 0) { return GFaceForce; } return (GL && G4 && IsNumStr(S)) ? (GBig ? 3 : 2) : 0; }

	// Align: 0 = 左 / 1 = 中央 / 2 = 右。返り値 = 字の幅（画素）
	float LText(UCanvas* C, UFont* F, float X, float Y, const FString& S, const FLinearColor& Col, float Scale, int32 Align = 0)
	{
		if (GL)
		{
			FXGearCCHudText T;
			T.Pos = FVector2f(X, Y); T.S = S; T.Px = FMath::Max(KPx * Scale, LookMinPx * GTextMinK); T.bSmall = T.Px < LookMinPx - 0.01f; T.Col = Col; T.Align = Align; T.Face = FaceOf(S); T.bBold = GTextBold; T.bNoEdge = GTextNoEdge; T.bTrackChar = GTrackChar; T.Hollow = GTextHollow;
			T.Track = (T.Face < 2 || T.Face >= 4) ? GTrack : 0.f; T.ClipX1 = GTextClipX1;   // 🔴 HUD4: 字間（🔴 HUD4c 直し 4: 題字 = 字の種類 4 も）
			const float Wd = UXGearCCHudWidget::MeasurePx(S, T.Px, T.Face, T.Track, T.bTrackChar).X;
			if (GInPlate)
			{
				// 🔴 監査（Ric 2026-11-25 の 4）: 板の中の字 = 箱（測った幅 × 字の大きさ）と入れ物の札を記録・隠す口 = ビット 2048
				if (GRectOn)
				{
					GRectRows.Add(FString::Printf(TEXT("id=TXT kind=text x=%.2f y=%.2f w=%.2f h=%.2f cont=%s face=%d s=%s"), X - (Align == 1 ? Wd * 0.5f : (Align == 2 ? Wd : 0.f)), Y, Wd, T.Px,
					                              GInCont.IsEmpty() ? TEXT("-") : *GInCont, T.Face, *S.Replace(TEXT(" "), TEXT("_"))));
				}
				if (PartHidden(2048)) { return Wd; }
			}
			GL->Texts.Add(T);
			return Wd;
		}
		double TW = 0.0, TH = 0.0;
		C->StrLen(F, S, TW, TH);
		const float Wd = float(TW) * Scale;
		const float X0 = X - (Align == 1 ? Wd * 0.5f : (Align == 2 ? Wd : 0.f));
		FCanvasTextItem T(FVector2D(X0, Y), FText::FromString(S), F, Col);
		T.Scale = FVector2D(Scale, Scale);
		T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
		C->DrawItem(T);
		return Wd;
	}
	float LTextW(UCanvas* C, UFont* F, const FString& S, float Scale)
	{
		if (GL) { const int32 Fc = FaceOf(S); return UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx), Fc, (Fc < 2 || Fc >= 4) ? GTrack : 0.f, GTrackChar).X; }
		double TW = 0.0, TH = 0.0;
		C->StrLen(F, S, TW, TH);
		return float(TW) * Scale;
	}
	float LTextH(UCanvas* C, UFont* F, float Scale)
	{
		if (GL) { return FMath::Max(KPx * Scale, LookMinPx) * 1.3f; }
		double TW = 0.0, TH = 0.0;
		C->StrLen(F, TEXT("Ag"), TW, TH);
		return float(TH) * Scale;
	}
	void LTile(UCanvas* C, float X, float Y, float W, float H, const FLinearColor& Col)
	{
		if (W <= 0.f || H <= 0.f) { return; }
		if (GL) { if (InHidden(4096)) { return; } FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 0; P.Tint = Col; GL->Plates.Add(P); return; }
		FCanvasTileItem Ti(FVector2D(X, Y), FVector2D(W, H), Col);
		Ti.BlendMode = SE_BLEND_Translucent;
		C->DrawItem(Ti);
	}
	bool GLineUnder = false;   // LLine2 の影の線の間だけ真 = 線の層の 1 つ下に描く（xgear.CCHudLineUnder）
	void LLine(UCanvas* C, float X0, float Y0, float X1, float Y1, const FLinearColor& Col, float Th)
	{
		if (GL) { if (InHidden(4096)) { return; } FXGearCCHudLine L; L.A = FVector2f(X0, Y0); L.B = FVector2f(X1, Y1); L.Col = Col; L.Th = Th; L.bUnder = GLineUnder; GL->Lines.Add(L); return; }
		FCanvasLineItem Ln(FVector2D(X0, Y0), FVector2D(X1, Y1));
		Ln.SetColor(Col);
		Ln.LineThickness = Th;
		C->DrawItem(Ln);
	}
	const FLinearColor EdgeLit(0.85f, 0.92f, 1.0f, 0.70f);
	// 切り子の板（一覧 = UI 用の材 / Canvas = 無地の四角）。Sweep ≥ 0 = 光の走りの位置
	void LPlate(UCanvas* C, float X, float Y, float W, float H, const FLinearColor& Tint, const FLinearColor& Edge = EdgeLit, float Chamfer = 0.18f, float Sweep = -1.f, float Rainbow = 0.f,
	            float Fill = 0.f, const FLinearColor& FillCol = FLinearColor(0.f, 0.f, 0.f, 0.f))
	{
		if (W <= 0.f || H <= 0.f) { return; }
		if (!GL) { LTile(C, X, Y, W, H, Tint); return; }
		if (InHidden(4096)) { return; }
		FXGearCCHudPlate P;
		P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 1; P.Tint = Tint; P.EdgeCol = Edge; P.Chamfer = Chamfer; P.Sweep = Sweep; P.Rainbow = Rainbow;
		P.Fill = FMath::Clamp(Fill, 0.f, 1.f); P.FillCol = FillCol;
		P.EdgeW = FMath::Clamp(2.2f / FMath::Max(H, 1.f), 0.02f, 0.25f);   // 縁の線 ≒ 2 画素
		GL->Plates.Add(P);
	}
	// 計器（一覧 = 材の満ち + 先端の光 + 残像 / Canvas = 四角 3 枚）
	void LGauge(UCanvas* C, float X, float Y, float W, float H, float Frac, const FLinearColor& FillCol, float Ghost = 0.f)
	{
		Frac = FMath::Clamp(Frac, 0.f, 1.f);
		if (!GL)
		{
			LTile(C, X - 1.f, Y - 1.f, W + 2.f, H + 2.f, FLinearColor(0.f, 0.f, 0.f, 0.55f));
			LTile(C, X, Y, W, H, FLinearColor(0.12f, 0.13f, 0.16f, 0.85f));
			LTile(C, X, Y, W * Frac, H, FillCol);
			return;
		}
		if (InHidden(4096)) { return; }
		FXGearCCHudPlate P;
		P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 1;
		P.Tint = FLinearColor(0.05f, 0.06f, 0.09f, 0.88f); P.EdgeCol = FLinearColor(0.85f, 0.92f, 1.0f, 0.30f);
		P.Fill = Frac; P.Ghost = FMath::Clamp(Ghost, 0.f, 1.f); P.FillCol = FillCol; P.Chamfer = 0.55f;
		P.EdgeW = FMath::Clamp(1.2f / FMath::Max(H, 1.f), 0.04f, 0.30f);
		GL->Plates.Add(P);
	}
	// ════ β P2（docs/94・xgear.CCHudLook 3）: Ric の UI の部品を描く手 = 一覧の板の種類 2〜5（UXGearCCHudWidget が描く）════
	bool GP = false;   // このフレームは部品の見え
	bool GH4Live = false;    // 🔴 HUD4: このフレームは HUD4 で描く（LookFrameBegin が決める）
	float GH4Scale = 1.f;    // 🔴 HUD4: 見本 1672 × 941 の 1 画素 = 画面の画素（画面の高さ ÷ 941）
	bool GH4PostOk = true;   // 🔴 HUD4: post buffer が使える（設定と post RT が在る）= 無ければ板ごとのぼかしへ落ちる
	bool HasPart(const TCHAR* Id) { return UXGearCCHudWidget::PartTex(FName(Id)) != nullptr; }
	float PartAR(const TCHAR* Id, float Fallback)   // 部品の幅 ÷ 高さ（テクスチャの実寸）
	{
		const UTexture2D* T = UXGearCCHudWidget::PartTex(FName(Id));
		return (T && T->GetSizeY() > 0) ? float(T->GetSizeX()) / float(T->GetSizeY()) : Fallback;
	}
	void LTex(float X, float Y, float W, float H, const TCHAR* Id, const FLinearColor& Tint = FLinearColor::White, float Angle = 0.f, bool bOver = false)
	{
		if (!GL || W <= 0.f || H <= 0.f) { return; }
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 2; P.Tex = FName(Id); P.Tint = Tint; P.Angle = Angle;
		(bOver ? GL->Over : GL->Plates).Add(P);
	}
	// 🔴 Ric 2026-11-24: 9 スライスで伸ばす枠の部品（自機の板・得点の板・名札・警告の帯・ロール選択の札）は撤廃 = 9 スライスを描く手も外した（ウィジェットの種類 3 は残る）
	// 役の印・印: 中心 (Cx, Cy)・一辺 S。TintK = チームの色へ付け替える強さ（0 = 絵の色のまま）
	void LIcon(float Cx, float Cy, float S, const TCHAR* Id, const FLinearColor& Team, float TintK, float Bright = 1.f, float Angle = 0.f, bool bOver = false, float Alpha = 1.f, float Shadow = 0.f)
	{
		if (!GL || S <= 0.f || InHidden(4096)) { return; }
		if (Shadow > 0.f)
		{
			// 影 = 同じ形を暗い一色で少し大きく先に描く（白い結晶の前で印が沈まない = docs/92 §4 の縁 + 影）
			const float Ss = S * 1.16f;
			FXGearCCHudPlate Q; Q.Pos = FVector2f(Cx - Ss * 0.5f, Cy - Ss * 0.5f + S * 0.03f); Q.Size = FVector2f(Ss, Ss); Q.Style = 4; Q.Tex = FName(Id);
			Q.Tint = FLinearColor(0.01f, 0.01f, 0.03f, Alpha * Shadow); Q.P0 = 1.f; Q.P1 = 1.f; Q.P2 = 1.f; Q.Angle = Angle;
			(bOver ? GL->Over : GL->Plates).Add(Q);
		}
		FXGearCCHudPlate P; P.Pos = FVector2f(Cx - S * 0.5f, Cy - S * 0.5f); P.Size = FVector2f(S, S); P.Style = 4; P.Tex = FName(Id);
		P.Tint = FLinearColor(Team.R, Team.G, Team.B, Alpha); P.P0 = TintK; P.P1 = Bright; P.Angle = Angle;
		(bOver ? GL->Over : GL->Plates).Add(P);
	}
	// ════ 🔴 tune7（Ric 2026-12-11 17:21・docs/94 §2.14 の末尾）: HUD3 の直しの手 ════
	bool GH3Red = false;            // このフレームは枠を赤の版で描く（自チームが赤で描かれる・xgear.CCHud3TeamFrame 1）= LookFrameBegin が決める
	int32 GH3ChibiN[4] = { 0, 0, 0, 0 };   // 記録: デフォルメの画を描いた数（味方の列・自分のパネル・キルログ・名札）
	int32 GH3KillerN = 0;           // 記録: 復帰の輪に「倒した敵の印」を描いたフレーム
	int32 GH3KillerChibiN = 0;      // 記録: そのうち、デフォルメの機体で描いたフレーム（tune8）
	// 赤の版が在る枠（hud3/parts_red/ のうちゲームが描く物）。在る名前だけを探す = 「部品が無い」の行を出さない
	const TCHAR* H3RedId(const TCHAR* Id)
	{
		static const TCHAR* Pairs[][2] = { { TEXT("H3_ally_row"), TEXT("H3_ally_row_red") }, { TEXT("H3_killlog_row"), TEXT("H3_killlog_row_red") }, { TEXT("H3_player_panel"), TEXT("H3_player_panel_red") },
		                                     { TEXT("H3_player_panel2"), TEXT("H3_player_panel2_red") }, { TEXT("H3_respawn_socket"), TEXT("H3_respawn_socket_red") } };
		if (!GH3Red) { return Id; }
		for (const auto& Pr : Pairs) { if (FCString::Strcmp(Id, Pr[0]) == 0) { return HasPart(Pr[1]) ? Pr[1] : Id; } }
		return Id;
	}
	// 横に 3 つに割って真ん中だけ伸ばす絵: 左の端 CapL・右の端 CapR（絵の画素）は伸ばさない = 角の切り欠きを保つ。Hd = 描く高さ（倍率 = Hd ÷ 絵の高さ）
	void LTex3(float X, float Y, float Wd, float Hd, const TCHAR* Id, float CapL, float CapR, const FLinearColor& Tint = FLinearColor::White, bool bOver = false)
	{
		const UTexture2D* Tx = UXGearCCHudWidget::PartTex(FName(Id));
		if (!GL || !Tx || Wd <= 0.f || Hd <= 0.f) { return; }
		const float Tw = float(FMath::Max(1, Tx->GetSizeX()));
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Wd, Hd); P.Style = 3; P.Axis = 0; P.Tex = FName(Id); P.Tint = Tint;
		P.Margin = FVector4f(CapL / Tw, 0.f, CapR / Tw, 0.f);
		(bOver ? GL->Over : GL->Plates).Add(P);
	}
	// デフォルメの機体の画（1 ロール 1 枚・256 × 256・ひし形に切り出し済み）。Place = 場所のビット（1 味方の列 / 2 自分のパネル / 4 キルログ / 8 味方の頭上の名札）。
	//   返り = 部品の名前・nullptr = その場所は口で切ってある か その役の画が無い（呼ぶ側は今のひし形の印を出す）。画の数が 0 の組は探さない
	const TCHAR* H3ChibiId(int32 Role, int32 Place)
	{
		static const TCHAR* Real[5] = { TEXT("HC_assault"), TEXT("HC_defender"), TEXT("HC_support"), TEXT("HC_operator"), TEXT("HC_jammer") };
		static const TCHAR* Test[5] = { TEXT("HCT_assault"), TEXT("HCT_defender"), TEXT("HCT_support"), TEXT("HCT_operator"), TEXT("HCT_jammer") };
		if ((XGearCCCfg::HudChibi() & Place) == 0 || Role < 0) { return nullptr; }
		const int32 Ri = FMath::Clamp(Role, 0, 4), NReal = XGearCCHudPartsGen::HudChibi_N, NTest = XGearCCHudPartsGen::HudChibiTest_N;
		if (XGearCCCfg::HudChibiTest() != 0 && NTest > 0 && HasPart(Test[Ri])) { return Test[Ri]; }
		if (NReal > 0 && HasPart(Real[Ri])) { return Real[Ri]; }
		return nullptr;
	}
	// デフォルメの画を置く: 中心・ひし形の半分の対角 R（画の頂点が (±R, 0)・(0, ±R) に来る）
	void H3ChibiAt(const TCHAR* Id, float Cx, float Cy, float R, float Alpha, float Bright = 1.f, bool bOver = false)
	{
		if (R > 0.5f) { LTex(Cx - R, Cy - R, R * 2.f, R * 2.f, Id, FLinearColor(Bright, Bright, Bright, Alpha), 0.f, bOver); }
	}
	// 🔴 デフォルメの機体 v5（Ric 2026-12-11 20:59）= 2 層。true = この場所は v5 で描く（口・場所のビット・その役の 2 層が在る）。試しの画の口が入の間は v1 の道（試しの画）
	bool H3Chibi5(int32 Role, int32 Place, const TCHAR*& OutBase, const TCHAR*& OutFront)
	{
		// 🔴 tune8（Ric 2026-12-12 00:34）: 版 6 = v6（アサルトとジャマーの画を正しい役へ）= 既定。版 5 = v5（入れ替わったまま = 前へ戻す口）。作りは同じ 2 層
		static const TCHAR* Bs[2][5] = { { TEXT("HC5B_assault"), TEXT("HC5B_defender"), TEXT("HC5B_support"), TEXT("HC5B_operator"), TEXT("HC5B_jammer") },
		                                  { TEXT("HC6B_assault"), TEXT("HC6B_defender"), TEXT("HC6B_support"), TEXT("HC6B_operator"), TEXT("HC6B_jammer") } };
		static const TCHAR* Fs[2][5] = { { TEXT("HC5F_assault"), TEXT("HC5F_defender"), TEXT("HC5F_support"), TEXT("HC5F_operator"), TEXT("HC5F_jammer") },
		                                  { TEXT("HC6F_assault"), TEXT("HC6F_defender"), TEXT("HC6F_support"), TEXT("HC6F_operator"), TEXT("HC6F_jammer") } };
		const int32 Ver = XGearCCCfg::HudChibiVer();
		const int32 Vi = (Ver == 6) ? 1 : 0;
		const int32 N5 = (Ver == 6) ? int32(XGearCCHudPartsGen::HudChibi6_N) : int32(XGearCCHudPartsGen::HudChibi5_N);
		if ((Ver != 5 && Ver != 6) || XGearCCCfg::HudChibiTest() != 0 || N5 <= 0 || (XGearCCCfg::HudChibi() & Place) == 0 || Role < 0) { return false; }
		const int32 Ri = FMath::Clamp(Role, 0, 4);
		if (!HasPart(Bs[Vi][Ri]) || !HasPart(Fs[Vi][Ri])) { return false; }
		OutBase = Bs[Vi][Ri]; OutFront = Fs[Vi][Ri];
		return true;
	}
	// v5 の 1 層を置く: 中心・ひし形の半分の対角 R（ひし形 = 画の半分 = 画は 4R 四方）
	void H3Chibi5At(const TCHAR* Id, float Cx, float Cy, float R, float Alpha, float Bright = 1.f, bool bOver = false)
	{
		if (R > 0.5f) { LTex(Cx - R * 2.f, Cy - R * 2.f, R * 4.f, R * 4.f, Id, FLinearColor(Bright, Bright, Bright, Alpha), 0.f, bOver); }
	}
	// ════ 🔴 見え 6（Ric 2026-11-25・docs/94 §2.8 の追記 2）: ガラスの板の部品を描く手 ════
	bool G6 = false;                 // このフレームは見え 6（ガラスの板の材が在るときだけ）
	float GlassIn() { return FMath::Clamp(GXGearCCHudGlassIn, 0.05f, 1.f); }
	bool HasPart5(const TCHAR* Id)
	{
		return UXGearCCHudWidget::PartTex(FName(*FString::Printf(TEXT("%s_L"), Id))) != nullptr && UXGearCCHudWidget::PartTex(FName(*FString::Printf(TEXT("%s_R"), Id))) != nullptr;
	}
	// 後ろのぼかしだけ（角の丸い四角）= 部品の芯の内に収まる箱を渡す
	void LBlur(const TCHAR* Id, int32 Bit, float X, float Y, float Wd, float Hd, float Rad)
	{
		if (!GL || Wd <= 0.f || Hd <= 0.f || PartHidden(Bit)) { return; }
		RectLog(Id, TEXT("blur"), X, Y, Wd, Hd);
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Wd, Hd); P.Style = 8; P.Chamfer = Rad;
		GL->Plates.Add(P);
	}
	// 芯の箱の比（x0, y0, x1, y1）の所をぼかす
	void LBlurIn(const TCHAR* Id, int32 Bit, float X, float Y, float Wd, float Hd, const float R[4], float Rad)
	{
		LBlur(Id, Bit, X + Wd * R[0], Y + Hd * R[1], Wd * (R[2] - R[0]), Hd * (R[3] - R[1]), Rad);
	}
	// 伸ばさない板: 芯の箱 (X, Y, Wd, Hd)・Box = 芯の箱のテクスチャの UV（生成物）。InK < 0 = 既定の中の不透明度
	bool GLMirrorNext = false;   // 🔴 docs/100 §7.1: 次の LPart を左右の鏡で描く（得点の帯 U81 = 左が青・右が赤の絵 → 自チームが赤の時は左 = 赤）
	void LPart(const TCHAR* Id, int32 Bit, float X, float Y, float Wd, float Hd, const float Box[4], float Alpha = 1.f, float Bright = 1.f, float InK = -1.f, float Grow = 1.f)
	{
		const bool bMir = GLMirrorNext; GLMirrorNext = false;   // 🔴 網の監査 c1（直してから）: 旗は頭で読んで消す（板を隠した時に次の板へ漏れた）
		if (!GL || Wd <= 0.f || Hd <= 0.f || PartHidden(Bit)) { return; }
		RectLog(Id, TEXT("img"), X, Y, Wd, Hd);
		if (Grow != 1.f) { X -= Wd * (Grow - 1.f) * 0.5f; Y -= Hd * (Grow - 1.f) * 0.5f; Wd *= Grow; Hd *= Grow; }   // 監査の陰性対照だけ（記録の箱より大きく描く）
		const float Sx = Wd / FMath::Max(0.001f, Box[2] - Box[0]), Sy = Hd / FMath::Max(0.001f, Box[3] - Box[1]);
		FXGearCCHudPlate P; P.Pos = FVector2f(X - (bMir ? (1.f - Box[2]) : Box[0]) * Sx, Y - Box[1] * Sy); P.Size = FVector2f(Sx, Sy); P.Style = 7; P.Axis = -1; P.Tex = FName(Id); P.bMirrorX = bMir;
		P.P0 = InK >= 0.f ? InK : GlassIn(); P.P1 = Bright; P.P2 = Alpha;
		GL->Plates.Add(P);
	}
	// 5 つに分けた板（端・間・光の点・間・端）: 芯の箱 (X, Y, Wd, Hd)。左右の半分のテクスチャ（Id_L・Id_R = 幅 TexW・高さ TexH・周りに透明の 1 画素）を箱（余白 左右）で描く = 端と光の点は高さの比のまま・間だけ伸びる
	void LPart5(const TCHAR* Id, int32 Bit, float X, float Y, float Wd, float Hd, float TexW, float TexH, float CapL, float CapR, float SpotL, float SpotR, float Alpha = 1.f, float Bright = 1.f, float InK = -1.f)
	{
		if (!GL || Wd <= 0.f || Hd <= 0.f || PartHidden(Bit)) { return; }
		RectLog(Id, TEXT("five"), X, Y, Wd, Hd);
		const float K = Hd / FMath::Max(1.f, TexH - 2.f), Half = (Wd + 2.f * K) * 0.5f, Hp = Hd + 2.f * K;
		for (int32 s = 0; s < 2; ++s)
		{
			FXGearCCHudPlate P; P.Pos = FVector2f(X - K + (s == 0 ? 0.f : Half), Y - K); P.Size = FVector2f(Half, Hp); P.Style = 7; P.Axis = 0;
			P.Tex = FName(*FString::Printf(TEXT("%s_%s"), Id, s == 0 ? TEXT("L") : TEXT("R")));
			P.Margin = (s == 0) ? FVector4f(CapL / TexW, 0.f, SpotL / TexW, 0.f) : FVector4f(SpotR / TexW, 0.f, CapR / TexW, 0.f);
			P.P0 = InK >= 0.f ? InK : GlassIn(); P.P1 = Bright; P.P2 = Alpha;
			GL->Plates.Add(P);
		}
	}
	// スキルの枠: 枠の見えの一辺 S（材は光の分だけ大きい四角 = 1.22 倍で描く）。Art = 絵の部品（NAME_None = 板と枠だけ）
	const float SkillPad = 1.22f;
	void LSkill(float X, float Y, float S, FName Art, float CdK, float Ready, float Flash, float Dim, float Sweep, float Ult)
	{
		if (!GL || S <= 0.f || PartHidden(256)) { return; }
		RectLog(TEXT("U51"), TEXT("skill"), X, Y, S, S);
		const float Q = S * SkillPad;
		FXGearCCHudPlate P; P.Pos = FVector2f(X - (Q - S) * 0.5f, Y - (Q - S) * 0.5f); P.Size = FVector2f(Q, Q); P.Style = 5; P.Tex = Art;
		P.P0 = FMath::Clamp(CdK, 0.f, 1.f); P.P1 = Ready; P.P2 = FMath::Clamp(Flash, 0.f, 1.f); P.P3 = FMath::Clamp(Dim, 0.f, 1.f); P.Sweep = Sweep; P.Rainbow = Ult;
		P.Tint = FLinearColor(0.010f, 0.016f, 0.060f, 0.92f);   // 暗い藍の板（絵ごとの背景の板の形のばらつきを隠す = Ric の指示）
		// 🔴 Ric 2026-11-25（はみ出しと要らない光）: 枠の外側の白っぽい帯 = 材の「使える光」（枠のアルファをぼかして枠の外へ描く層・色 = この EdgeCol）だった → 見え 6 は不透明度 0 = 描かない。
		//    使える / 使えないは、枠と絵の明るさ・再使用の扇・暗さ（Dim）で見分ける（材の Ready は枠の明るさ 1.55 倍に効いたまま）
		const bool bGlow = GXGearCCHudSkillGlow < 0 ? !G6 : (GXGearCCHudSkillGlow != 0);
		P.EdgeCol = FLinearColor(0.80f, 0.93f, 1.0f, bGlow ? 1.0f : 0.f);
		if (GH4Live)
		{
			// 🔴 HUD4: 枠 = H4_skill_slot（白い線・穴と角の落とし = 生成物の測り）・Pad 1.13 = 線の箱の大きさを HUD3 の枠の線にそろえる・板 = #0A0E16 の暗いガラス
			using namespace XGearCCHudPartsGen;
			P.Tex2 = FName(TEXT("H4_skill_slot"));
			P.Margin = FVector4f(H4_SKILL_Hole[0], H4_SKILL_Hole[1], H4_SKILL_Hole[2], H4_SKILL_Hole[3]);
			P.V2 = FVector4f(H4_SKILL_HoleCh[0], H4_SKILL_HoleCh[1], H4_SKILL_HoleCh[2], H4_SKILL_HoleCh[3]);
			P.Fill = 1.13f;
			P.Tint = FLinearColor(0.0030f, 0.0044f, 0.0080f, 0.82f);
		}
		GL->Plates.Add(P);
	}
	FLinearColor Lift(const FLinearColor& C, float K)   // 白へ寄せる（字の色 = 下地の上で読める明るさ）
	{
		return FLinearColor(C.R + (1.f - C.R) * K, C.G + (1.f - C.G) * K, C.B + (1.f - C.B) * K, 1.f);
	}
	const FLinearColor Panel(0.015f, 0.025f, 0.055f, 0.64f);   // 板の暗さ（docs/92 §3: 65% まで）
	const FLinearColor Amber(1.f, 0.78f, 0.28f, 1.f);
	const FLinearColor Hot(1.f, 0.42f, 0.34f, 1.f);
	// 状態の色（docs/92 §2）: 麻痺 = 琥珀 / 減速 = 水色 / 封印 = 紫 / 破甲 = 橙赤
	const FLinearColor StatCol[4] = { FLinearColor(1.f, 0.78f, 0.28f), FLinearColor(0.55f, 0.85f, 1.0f), FLinearColor(0.72f, 0.52f, 1.0f), FLinearColor(1.f, 0.52f, 0.30f) };
	// ════ 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.16・assets/ui/core_conquest/hud4/README.txt）の手 ════
	//   重ねる順（下から）= 景色 → 板の形にすりガラス（ぼかし = xgear.CCHud4Blur）→ 縁の照り → 線（parts・自チームが赤 = parts_red）→ 字
	float GH4Dim = 0.f;   // 🔴 HUD4 段 B: R の画面の暗い幕の濃さ（上の層のすりガラス = post buffer は幕の前の画を読む = 板の暗さへ足す）
	int32 GXGearCCH4MotionK();   // 🔴 HUD4b 段 G4: xgear.CCH4Motion の値（定義 = 段 G の塊）
	bool GH4VicOn = false;     // 🔴 HUD4b 段 G3: 勝利の演出の間（HUD4 の口が切れても post buffer を写す）
	float GXGearCCShotBannerAge = -1.f;   // 🔴 HUD4i
	FAutoConsoleVariableRef CVarXGearCCShotBannerAge(TEXT("xgear.CCShotBannerAge"), GXGearCCShotBannerAge, TEXT("CC HUD4i（撮る口 17）: 区切りの帯（試合開始・終盤・延長の合図 = 印 + 広がる輪）の歳をこの秒へそろえる（見た目だけ・既定 −1 = そろえない）。値が 0 以上の間ずっと効く = 合図が消えず、その間は中央上の知らせと終盤までの時計も出ない（撮りのランだけで置く）"), ECVF_Cheat);
	float GShotBannerAgeLogged = -99.f;
	// 🔴 HUD4i 直し ③（HG_parts_audit.md #16）: 倒された時の前の板（見え 4・見え 3 の板）は、リスポーンの画面が出ている間は描かない（前 = 画面のぼかしと暗い板の下に描かれていた）
	int32 GXGearCCH4DeadOld = 0;
	FAutoConsoleVariableRef CVarXGearCCH4DeadOld(TEXT("xgear.CCH4DeadOld"), GXGearCCH4DeadOld, TEXT("CC HUD4i: 倒された時の前の板を、リスポーンの画面（HUD4）が出ている間も描くか。0 = 既定 = 描かない / 1 = 前の作り = 画面の下に描く"));
	int32 GDeadOldDrawn = 0, GDeadOldSkipped = 0; double GDeadOldLogT = -99.0;
	// 🔴 HUD4i 直し ①（HG_parts_audit.md #3）: 細い全円（H3Arc の折れ線 1 本）の 12 時の 1 px の切れ目を閉じる重ね（画面の画素）
	float GXGearCCH4ArcClose = 1.5f;
	FAutoConsoleVariableRef CVarXGearCCH4ArcClose(TEXT("xgear.CCH4ArcClose"), GXGearCCH4ArcClose, TEXT("CC HUD4i: 細い全円（ミニマップの丸の縁・全体の地図の丸・作戦会議の輪・与えたダメージの印の丸・コアの争奪の金の輪 ほか）の 12 時の切れ目を閉じる重ね（画面の画素・既定 1.5 = リスポーンの外の輪と同じ / 0 = 前 = 1 px の切れ目）"));
	bool GH4RespTop = false;   // 🔴 HUD4 段 C: リスポーン待ちの画面が出ている = 残す HUD（上の得点・味方の列・撃破の札・ストア）は上の層へ
	float GH4RespDim = 0.f;    // その間の残す HUD のすりガラスへ足す暗さ（板の濃さ）
	float GH4RespK = 0.f;      // 🔴 段 C: リスポーン待ちの入りの濃さ（0〜1）= 残す HUD の不透明度 1 − 0.14 × これ
	// 🔴 段 C: 残す HUD = 不透明度 0.86。作った時から後に一覧へ足した部品の不透明度を、Apply（か終わり）で K 倍する
	struct FKeepDim
	{
		FXGearCCHudList* L = nullptr; int32 N0[5] = { 0, 0, 0, 0, 0 }; float K = 1.f; bool bDone = false;
		FKeepDim(FXGearCCHudList* InL, float InK) : L(InL), K(InK) { if (L) { N0[0] = L->Plates.Num(); N0[1] = L->Polys.Num(); N0[2] = L->Lines.Num(); N0[3] = L->Over.Num(); N0[4] = L->Texts.Num(); } }
		void Apply()
		{
			if (bDone) { return; }
			bDone = true;
			if (!L || K >= 0.999f) { return; }
			for (int32 i = N0[0]; i < L->Plates.Num(); ++i) { L->Plates[i].Tint.A *= K; }
			for (int32 i = N0[1]; i < L->Polys.Num(); ++i) { L->Polys[i].Col.A *= K; }
			for (int32 i = N0[2]; i < L->Lines.Num(); ++i) { L->Lines[i].Col.A *= K; }
			for (int32 i = N0[3]; i < L->Over.Num(); ++i) { L->Over[i].Tint.A *= K; }
			for (int32 i = N0[4]; i < L->Texts.Num(); ++i) { L->Texts[i].Col.A *= K; }
		}
		~FKeepDim() { Apply(); }
	};
	struct FDimScope { float Prev; explicit FDimScope(float D) : Prev(GH4Dim) { if (D > 0.f) { GH4Dim = FMath::Max(GH4Dim, D); } } ~FDimScope() { GH4Dim = Prev; } };
	int32 GH4N[6] = { 0, 0, 0, 0, 0, 0 };   // 記録（10 秒ごとに 0）: 部品・板ごとのぼかし・ロゴ・品の絵・撃破の札・名札の札
	FName H4Nm(const TCHAR* Core, const TCHAR* Suf = TEXT("")) { return FName(*FString::Printf(TEXT("H4_%s%s"), Core, Suf)); }
	FName H4LineNm(const TCHAR* Core, int32 Ix) { return (GH3Red && Ix >= 0 && XGearCCHudPartsGen::H4HasRed[Ix]) ? H4Nm(Core, TEXT("_red")) : H4Nm(Core); }
	FName H4LogoNm(int32 Role) { static const FName N[5] = { FName(TEXT("H4L_assault")), FName(TEXT("H4L_defender")), FName(TEXT("H4L_support")), FName(TEXT("H4L_operator")), FName(TEXT("H4L_jammer")) }; return N[FMath::Clamp(Role, 0, 4)]; }
	FName H4LogoTeamNm(int32 Role, bool bBlue)
	{
		static const FName N[2][5] = { { FName(TEXT("H4LT_assault_blue")), FName(TEXT("H4LT_defender_blue")), FName(TEXT("H4LT_support_blue")), FName(TEXT("H4LT_operator_blue")), FName(TEXT("H4LT_jammer_blue")) },
		                                { FName(TEXT("H4LT_assault_red")), FName(TEXT("H4LT_defender_red")), FName(TEXT("H4LT_support_red")), FName(TEXT("H4LT_operator_red")), FName(TEXT("H4LT_jammer_red")) } };
		return N[bBlue ? 0 : 1][FMath::Clamp(Role, 0, 4)];
	}
	FName H4ChipNm(int32 Role, bool bBlue)
	{
		static const FName N[2][5] = { { FName(TEXT("H4C_assault_blue")), FName(TEXT("H4C_defender_blue")), FName(TEXT("H4C_support_blue")), FName(TEXT("H4C_operator_blue")), FName(TEXT("H4C_jammer_blue")) },
		                                { FName(TEXT("H4C_assault_red")), FName(TEXT("H4C_defender_red")), FName(TEXT("H4C_support_red")), FName(TEXT("H4C_operator_red")), FName(TEXT("H4C_jammer_red")) } };
		return N[bBlue ? 0 : 1][FMath::Clamp(Role, 0, 4)];
	}
	// すりガラス = ぼかし（xgear.CCHud4Blur 1 = 板の形の外接の箱を角の落としの分だけ内へ = Slate のぼかし 1 つ / 2 = 材が post buffer を読む）+ 板の層（種類 9）
	//   箱 (X, Y, Wd, Hd) = 部品の絵の外枠。CapL・CapR（絵の画素）≥ 0 = 横に 3 つに割って真ん中だけ伸ばす
	void H4Glass(const TCHAR* Core, int32 Ix, float X, float Y, float Wd, float Hd, float Alpha, float CapL, float CapR, bool bMirror, bool bOver)
	{
		using namespace XGearCCHudPartsGen;
		if (!GL || Ix < 0 || Ix >= Hud4_N || !H4HasMask[Ix] || Wd <= 0.f || Hd <= 0.f || Alpha <= 0.01f) { return; }
		const float Tw = H4W[Ix], Th = H4H[Ix], Ky = Hd / FMath::Max(1.f, Th);
		const float* Mb = H4MB[Ix];
		const int32 Mode = (XGearCCCfg::Hud4Blur() == 2 && !GH4PostOk) ? 1 : XGearCCCfg::Hud4Blur();   // post buffer が使えない = 板ごと
		const float Sig = XGearCCCfg::Hud4BlurPx() * GH4Scale;
		TArray<FXGearCCHudPlate>& Arr = bOver ? GL->Over : GL->Plates;
		if (Mode == 1 && Sig > 0.f)
		{
			auto MapX = [&](float u)
			{
				if (CapL < 0.f) { const float Kx = Wd / FMath::Max(1.f, Tw); return X + (bMirror ? (Tw - u) : u) * Kx; }
				if (u <= CapL) { return X + u * Ky; }
				if (u >= Tw - CapR) { return X + Wd - (Tw - u) * Ky; }
				const float Mid = (Wd - (CapL + CapR) * Ky) / FMath::Max(1.f, Tw - CapL - CapR);
				return X + CapL * Ky + (u - CapL) * Mid;
			};
			if (XGearCCCfg::Hud4BlurBand() != 0)   // 🔴 HUD4b 段 F4（Ric 2026-12-15）: 形の内の横の帯 3 本（H4MBand・形の外 0 画素）
			{
				for (int32 b = 0; b < 3; ++b)
				{
					const float* Bd = H4MBand[Ix][b];
					if (Bd[2] <= Bd[0] + 1.f || Bd[3] <= Bd[1] + 1.f) { continue; }
					const float Ux = MapX(Bd[0]), Vx = MapX(Bd[2]);
					FXGearCCHudPlate Pq; Pq.Pos = FVector2f(FMath::Min(Ux, Vx), Y + Bd[1] * Ky); Pq.Size = FVector2f(FMath::Abs(Vx - Ux), (Bd[3] - Bd[1]) * Ky); Pq.Style = 8; Pq.Chamfer = 0.f; Pq.Fill = Sig;
					if (Pq.Size.X > 2.f && Pq.Size.Y > 2.f) { Arr.Add(Pq); ++GH4N[1]; }
				}
			}
			else
			{
			const float Ax = MapX(Mb[0]), Bx = MapX(Mb[2]);
			const float Bx0 = FMath::Min(Ax, Bx), Bx1 = FMath::Max(Ax, Bx), By0 = Y + Mb[1] * Ky, By1 = Y + Mb[3] * Ky;
			const float Ch = H4MC[Ix] * Ky, In = Ch * 0.30f;
			FXGearCCHudPlate Pb; Pb.Pos = FVector2f(Bx0 + In, By0 + In); Pb.Size = FVector2f(Bx1 - Bx0 - In * 2.f, By1 - By0 - In * 2.f); Pb.Style = 8; Pb.Chamfer = Ch * 0.70f; Pb.Fill = Sig;
			if (Pb.Size.X > 2.f && Pb.Size.Y > 2.f) { Arr.Add(Pb); ++GH4N[1]; }
			}
		}
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Wd, Hd); P.Style = 9;
		P.Tex = H4Nm(Core, TEXT("_mask")); P.Tex2 = H4HasGlint[Ix] ? H4Nm(Core, TEXT("_glint")) : NAME_None;
		P.P0 = XGearCCCfg::Hud4White(); P.P1 = (GH4DarkOv >= 0.f) ? GH4DarkOv : XGearCCCfg::Hud4Dark(); P.P2 = XGearCCCfg::Hud4Glint(); P.P3 = XGearCCCfg::Hud4Refl();
		if (Mode == 2 && GH4Dim > 0.f) { P.P1 = 1.f - (1.f - P.P1) * (1.f - GH4Dim); }   // 🔴 段 B: R の画面の上の層 = 幕の暗さを足す
		P.FillCol = FLinearColor(0.039f, 0.055f, 0.086f, 1.f);   // #0A0E16（画面の色の数 = 材は画面の色の空間で重ねる）
		P.Tint = FLinearColor(1.f, 1.f, 1.f, Alpha);
		P.V2 = FVector4f(0.75f, 0.45f, 0.42f, 0.10f);              // 斜めの反射の帯 = 向き（x, y）・位置・幅（絵の UV）
		P.Sweep = (Mode == 2) ? 1.f : 0.f; P.Fill = Sig;
		P.bMirrorX = bMirror;
		if (CapL >= 0.f) { P.Axis = 0; P.Margin = FVector4f(CapL / FMath::Max(1.f, Tw), 0.f, CapR / FMath::Max(1.f, Tw), 0.f); } else { P.Axis = -1; }
		Arr.Add(P);
	}
	// 線の層（白い線・節・チームの色の帯）
	void H4Lines(const TCHAR* Core, int32 Ix, float X, float Y, float Wd, float Hd, const FLinearColor& Tint, float CapL, float CapR, bool bMirror, bool bOver)
	{
		using namespace XGearCCHudPartsGen;
		if (!GL || Ix < 0 || Ix >= Hud4_N || Wd <= 0.f || Hd <= 0.f) { return; }
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Wd, Hd); P.Tex = H4LineNm(Core, Ix); P.Tint = Tint; P.bMirrorX = bMirror;
		if (CapL >= 0.f) { P.Style = 3; P.Axis = 0; P.Margin = FVector4f(CapL / FMath::Max(1.f, H4W[Ix]), 0.f, CapR / FMath::Max(1.f, H4W[Ix]), 0.f); } else { P.Style = 2; }
		(bOver ? GL->Over : GL->Plates).Add(P);
		++GH4N[0];
	}
	// 部品 = すりガラス + 線（S = 絵の 1 画素の画面の画素）
	void H4Part(const TCHAR* Core, int32 Ix, float X, float Y, float S, float Alpha = 1.f, float Bright = 1.f, bool bMirror = false, bool bOver = false)
	{
		if (Ix < 0 || Ix >= XGearCCHudPartsGen::Hud4_N) { return; }
		const float Wd = XGearCCHudPartsGen::H4W[Ix] * S, Hd = XGearCCHudPartsGen::H4H[Ix] * S;
		H4Glass(Core, Ix, X, Y, Wd, Hd, Alpha, -1.f, -1.f, bMirror, bOver);
		H4Lines(Core, Ix, X, Y, Wd, Hd, FLinearColor(Bright, Bright, Bright, Alpha), -1.f, -1.f, bMirror, bOver);
	}
	void H4Part3(const TCHAR* Core, int32 Ix, float X, float Y, float Wd, float Hd, float CapL, float CapR, float Alpha = 1.f, float Bright = 1.f, bool bOver = false)
	{
		H4Glass(Core, Ix, X, Y, Wd, Hd, Alpha, CapL, CapR, false, bOver);
		H4Lines(Core, Ix, X, Y, Wd, Hd, FLinearColor(Bright, Bright, Bright, Alpha), CapL, CapR, false, bOver);
	}
	// 正方形の絵（ロゴ・札・品）: 中心・一辺（ロゴの絵の箱 = ひし形の外接の箱 = README）
	void H4Img(FName Id, float Cx, float Cy, float S, float Alpha = 1.f, bool bOver = false, float Bright = 1.f)
	{
		if (!GL || S <= 0.f || Id.IsNone()) { return; }
		FXGearCCHudPlate P; P.Pos = FVector2f(Cx - S * 0.5f, Cy - S * 0.5f); P.Size = FVector2f(S, S); P.Style = 2; P.Tex = Id; P.Tint = FLinearColor(Bright, Bright, Bright, Alpha);
		(bOver ? GL->Over : GL->Plates).Add(P);
	}
	// 字（字の後ろの淡い暗い影 = xgear.CCHud4TextShadow > 0 の時だけ）
	float H4Text(UCanvas* C, float X, float Cy, const FString& S, const FLinearColor& Col, float Px, int32 Align = 0, float MinK = 1.f)
	{
		const float Sh = XGearCCCfg::Hud4TextShadow();
		const float PxE = FMath::Max(Px, LookMinPx * MinK);
		const float PrevMinK = GTextMinK;
		GTextMinK = MinK;   // 🔴 HUD4b 段 F2: この字だけ下限を倍率まで下げる   // H3Text と同じ式（字の縦の真ん中 Cy・字の下限）
		if (Sh > 0.01f) { LText(C, XGearCCCfg::HudFont(), X + 1.5f, Cy + 1.5f - PxE * 0.63f, S, FLinearColor(0.f, 0.f, 0.02f, Col.A * Sh), Px / KPx, Align); }
		const float Wd = LText(C, XGearCCCfg::HudFont(), X, Cy - PxE * 0.63f, S, Col, Px / KPx, Align);
		GTextMinK = PrevMinK;
		return Wd;
	}
	// キーの札 = keycap（絵 100 × 56・線の箱 16〜83 × 9〜43 = 中心 49.5, 26）: 線の箱の高さ = Kw × 1.25
	void H4Key(float Xc, float Ky, float Kw, bool bOn)
	{
		const float S = Kw * 1.25f / 34.f;
		H4Part(TEXT("keycap"), XGearCCHudPartsGen::H4I_keycap, Xc - 49.5f * S, Ky + Kw * 0.5f - 26.f * S, S, 1.f, bOn ? 1.f : 0.55f);
	}
	FString H4Num(int32 V) { return V >= 1000 ? FString::Printf(TEXT("%d,%03d"), V / 1000, V % 1000) : FString::Printf(TEXT("%d"), V); }
	// 🔴 段 B: 輪の満ち（種類 10 = 材で 12 時から時計回り）: 正方形の絵の中心・一辺・満ち 0〜1・色
	void H4Radial(const TCHAR* Id, float Cx, float Cy, float S, float Frac, const FLinearColor& Col)
	{
		if (!GL || S <= 0.f || Frac <= 0.0005f) { return; }
		XGearCCHudRadialEnsure(TEXT("初めて輪を描く時"));   // 🔴 HUD4i: 開発の版だけ（製品の版は何もしない）
		FXGearCCHudPlate P; P.Pos = FVector2f(Cx - S * 0.5f, Cy - S * 0.5f); P.Size = FVector2f(S, S); P.Style = 10; P.Tex = FName(Id); P.P0 = FMath::Clamp(Frac, 0.f, 1.f); P.Tint = Col;
		GL->Plates.Add(P);
	}
	// 🔴 批評役 2 回目: 台形の中身（kL・kR = 左右の端を傾ける量 1 = 下の辺が外へ Sl・−1 = 平行四辺形の右の端 / 0 = 縦）。整数の画素の 1 画素の帯（重ねない = 半透明でも縞にならない）
	void H4Trap(UCanvas* C, float X, float Y, float Wd, float Hd, float Sl, float kL, float kR, const FLinearColor& Col)
	{
		if (Wd <= 0.5f || Hd <= 0.5f || Col.A <= 0.01f) { return; }
		const float Y0 = FMath::RoundToFloat(Y), Y1 = FMath::Max(Y0 + 1.f, FMath::RoundToFloat(Y + Hd));
		const int32 N = FMath::Clamp(int32(Y1 - Y0), 1, 96);
		for (int32 i = 0; i < N; ++i)
		{
			const float Tm = (float(i) + 0.5f) / float(N), D = Sl * (1.f - Tm);
			const float X0 = X + D * kL, X1 = X + Wd - D * kR;
			if (X1 - X0 > 0.25f) { LTile(C, X0, Y0 + float(i), X1 - X0, 1.f, Col); }
		}
	}
	// 丸い点（Slate の角の丸い箱・ぼかし無し = 縁が滑らか）: 制圧の棒の玉と光
	void H4Dot(float Cx, float Cy, float R, const FLinearColor& Col)
	{
		if (!GL || R <= 0.5f || Col.A <= 0.01f) { return; }
		FXGearCCHudPlate P; P.Pos = FVector2f(Cx - R, Cy - R); P.Size = FVector2f(R * 2.f, R * 2.f); P.Style = 6; P.Ghost = 1.f; P.Chamfer = R; P.Tint = Col;
		GL->Plates.Add(P);
	}
	// ════ 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23・部品 v3.3）════
	int32 GXGearCCHud4Snap = 3;
	FAutoConsoleVariableRef CVarXGearCCHud4Snap(TEXT("xgear.CCHud4Snap"), GXGearCCHud4Snap, TEXT("CC HUD4e: 1080p で等倍に描く（部品 v3.3 = 線と板の縁が画素の境に乗る = 等倍・整数の画素の位置の時だけ効く）。ビット 1 = 味方の列（前 0.918 倍）/ 2 = 自分の板（前 1.092 倍）・既定 3 = 両方 / 0 = 前"));
	float GXGearCCH4SubMarkK = 0.8f;
	FAutoConsoleVariableRef CVarXGearCCH4SubMarkK(TEXT("xgear.CCH4SubMarkK"), GXGearCCH4SubMarkK, TEXT("CC HUD4e: 得点板の下のサブ拠点の印（左右の 2 つ）の大きさの倍率（既定 0.8 / 1 = 前）。コアの印は変えない"));
	float GXGearCCH4SubMarkDY = -6.f;
	FAutoConsoleVariableRef CVarXGearCCH4SubMarkDY(TEXT("xgear.CCH4SubMarkDY"), GXGearCCH4SubMarkDY, TEXT("CC HUD4e: サブ拠点の印の中心を縦にずらす（1080p の画素・既定 −6 = 上へ 6 / 0 = 前）"));
	int32 GXGearCCH4CapClip = 1;
	FAutoConsoleVariableRef CVarXGearCCH4CapClip(TEXT("xgear.CCH4CapClip"), GXGearCCH4CapClip, TEXT("CC HUD4e: 制圧の棒とブーストの計器の中身（色の棒・争奪中の金の線・白い玉・区切り・始められる所の印）を枠の内の形（線の内の縁から 1.5 px〔1080p〕内・尖った端は 45°）で切る（1 = 既定 / 0 = 前 = 枠の外の節の上まで出る）"));
	float GXGearCCH4CapMockK = -1.f;
	FAutoConsoleVariableRef CVarXGearCCH4CapMockK(TEXT("xgear.CCH4CapMockK"), GXGearCCH4CapMockK, TEXT("CC HUD4e（撮る）: 見本の場面の制圧の棒の自チームの割合（0〜1・相手 = 1 − これ・既定 −1 = 0.62 / 0.38）"));
	int32 GXGearCCH4CapMockC = 0;
	FAutoConsoleVariableRef CVarXGearCCH4CapMockC(TEXT("xgear.CCH4CapMockC"), GXGearCCH4CapMockC, TEXT("CC HUD4e（撮る）: 見本の場面でコアを争奪中にする（棒の金の線・コアの印の金の輪）。1 = 争奪中 / 0 = 既定"));
	float GXGearCCHudMockShield = -1.f;
	FAutoConsoleVariableRef CVarXGearCCHudMockShield(TEXT("xgear.CCHudMockShield"), GXGearCCHudMockShield, TEXT("CC HUD4e（見本の場面）: 味方の行のシールドの残り（0〜1 = 4 人とも・既定 −1 = 見本の値 1.0 / 0.5 / 0 / 0.7）"));
	float GXGearCCHudMockAllyHp = -1.f;
	FAutoConsoleVariableRef CVarXGearCCHudMockAllyHp(TEXT("xgear.CCHudMockAllyHp"), GXGearCCHudMockAllyHp, TEXT("CC HUD4e（見本の場面）: 味方の行の HP の残り（0〜1 = 4 人とも・既定 −1 = 1.0）"));
	float LookH4AllyLogT = -99.f;
int32 GXGearCCHudAllyShieldBar = 1;
FAutoConsoleVariableRef CVarXGearCCHudAllyShieldBar(TEXT("xgear.CCHudAllyShieldBar"), GXGearCCHudAllyShieldBar, TEXT("CC HUD4f（測り）: 味方の行のシールドの棒（溝と中身）。1 = 既定 / 0 = 描かない（重さの A-B-A）"));
int32 GXGearCCHudMockAllyN = 4;
FAutoConsoleVariableRef CVarXGearCCHudMockAllyN(TEXT("xgear.CCHudMockAllyN"), GXGearCCHudMockAllyN, TEXT("CC HUD4e（見本の場面）: 味方の数（0〜4・既定 4 = 束 / 3 以下 = 1 行ずつの形と撃破の札の位置を撮る）"));
int32 GXGearCCHudPreFull = 1;
FAutoConsoleVariableRef CVarXGearCCHudPreFull(TEXT("xgear.CCHudPreFull"), GXGearCCHudPreFull, TEXT("CC（Rb 2026-12-28・台帳 C-481）: 出撃の秒読みの間、まだ届いていない味方の HP を満タン・ディフェンダーの壁の個数を始めの数で描く（手元の HUD だけ・届いた後は届いた値だけ）。1 = 既定 / 0 = 前の見え（棒が空・×0）/ 2 = 陰性対照（開発の版だけ = 秒読みを見ていない人にも仮の満タンを出す = 嘘の見え）"));
	// 🔴 HUD4e: エナジーシールドの残り（0〜1）= 自分の板と味方の行が同じ所から読む。今は試合にシールドの値が無い（docs/100 = 実装の前）= 0。
	//    値ができた時はここだけを直す（味方の分は AllyHP と同じく配る値が要る）
	//    🔴 RI1 段 3: 値が入った。自分 = 持ち主だけの欄 NetSkill.Shield / 味方 = 味方だけに届く器の AllyHP.Sh。敵の分はここで読まない（頭上の棒 = 当てたときに届いた値）。最大 = Ri::ShieldMax
	float H4ShieldOf(const AXGearCCPawn* P)
	{
		if (!P || GXGearCCShieldHud == 0) { return 0.f; }
		if (P->IsLocallyControlled() && P->IsPlayerControlled()) { return FMath::Clamp(float(P->NetSkill.Shield) / XGearCC::Ri::ShieldMax, 0.f, 1.f); }
		const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(P->GetWorld(), P->Team);
		const int32 Sh = Ts ? Ts->FindSh(P) : -1;
		return Sh > 0 ? FMath::Clamp(float(Sh) / XGearCC::Ri::ShieldMax, 0.f, 1.f) : 0.f;
	}
	// 🔴 HUD4e: 味方の列の倍率と左上（DrawH4Allies と DrawH4Feed が同じ物を使う）。xgear.CCHud4Snap & 1 = 1080p で等倍（S = 高さ / 1080）・左上を整数の画素へ
	bool H4AllySnap() { return (GXGearCCHud4Snap & 1) != 0; }
	void H4AllyFrame(float H, float& S, float& X0, float& Y0)
	{
		const float U = H / 900.f;
		S = H4AllySnap() ? H / 1080.f : 0.765f * U;
		X0 = 14.f * U - 9.f * S; Y0 = 36.7f * U - 13.f * S;   // 線の箱の左上（絵の 9, 13）= HUD3 の列の左上（14 U, 36.7 U）
		if (H4AllySnap()) { X0 = FMath::RoundToFloat(X0); Y0 = FMath::RoundToFloat(Y0); }
	}
	// 🔴 HUD4e: 尖った端の棒の枠の内の形（行ごとの左右）。Hex = 生成物（絵の画素の境）= 左の先 x・右の先 x・上 y・下 y・上の行で先から入る画素。
	//    部品は左右の端 70 画素を伸ばさない（H4Part3 の 70・70）= 先と肩は端の内 = 画面の x は左の端から Sc 倍・右の端から Sc 倍。In = 線の内の縁から内へ（画面の画素）
	struct FH4Hex
	{
		float XL = 0.f, XR = 0.f, YT = 0.f, YB = 0.f, Yc = 0.f, Fl = 0.f, In = 0.f;
		FH4Hex(float Xp, float Y0, float Wp, float Tw, float Sc, const float* Hex, float InPx)
		{
			XL = Xp + Hex[0] * Sc; XR = Xp + Wp - (Tw - Hex[1]) * Sc;
			YT = Y0 + Hex[2] * Sc; YB = Y0 + Hex[3] * Sc; Yc = (YT + YB) * 0.5f;
			Fl = FMath::Max(0.f, ((Hex[3] - Hex[2]) * 0.5f - Hex[4]) * Sc);   // 先の縦の短い辺の半分
			In = InPx;
		}
		// 行（画面の y）の内の左右 = In だけ内へ寄せた形（斜めは 45° のまま In × √2 横へ・先の縦の辺は In 横へ）
		void Span(float Y, float& L, float& R) const
		{
			const float Dy = FMath::Abs(Y - Yc);
			L = FMath::Max(XL + In, XL + In * UE_SQRT_2 + (Dy - Fl));
			R = FMath::Min(XR - In, XR - In * UE_SQRT_2 - (Dy - Fl));
		}
		int32 Row0() const { return FMath::RoundToInt(YT + In); }
		int32 Row1() const { return FMath::RoundToInt(YB - In); }
		float SpanL() const { return XL + In; }   // 真ん中の行の左の先（中身の 0 %）
		float SpanR() const { return XR - In; }
		float ShL() const { float A, B; Span(float(Row0()) + 0.5f, A, B); return A; }   // 肩 = 上の行の左右（ここから内は全部の行が満ちる）
		float ShR() const { float A, B; Span(float(Row0()) + 0.5f, A, B); return B; }
	};
	// 🔴 HUD4e: 1 行（画面の y = 整数）を [A, B) で塗る。端の画素は覆う割合で薄く（縁を滑らかに）・行どうし重ねない
	void H4RowAA(UCanvas* C, float A, float B, int32 Y, const FLinearColor& Col)
	{
		if (B - A <= 0.02f || Col.A <= 0.005f) { return; }
		const float Ai = FMath::CeilToFloat(A), Bi = FMath::FloorToFloat(B), Yf = float(Y);
		if (Bi < Ai) { LTile(C, Bi, Yf, 1.f, 1.f, FLinearColor(Col.R, Col.G, Col.B, Col.A * (B - A))); return; }
		if (Ai - A > 0.02f) { LTile(C, Ai - 1.f, Yf, 1.f, 1.f, FLinearColor(Col.R, Col.G, Col.B, Col.A * (Ai - A))); }
		if (Bi > Ai) { LTile(C, Ai, Yf, Bi - Ai, 1.f, Col); }
		if (B - Bi > 0.02f) { LTile(C, Bi, Yf, 1.f, 1.f, FLinearColor(Col.R, Col.G, Col.B, Col.A * (B - Bi))); }
	}
	// 見本の場面（xgear.CCHudMock 1）の味方 4 人 = 見本の名前とロール（HARROW ディフェンダー・KLIO サポート・ORRERY オペレーター・VEX ジャマー）
	struct FH4MockAlly { const TCHAR* Name; int32 Role; float Hp; };
	const FH4MockAlly H4MockAllies[4] = { { TEXT("HARROW"), 1, 1.f }, { TEXT("KLIO"), 2, 1.f }, { TEXT("ORRERY"), 3, 1.f }, { TEXT("VEX"), 4, 1.f } };

	// ════ 🔴 β P2（Ric 2026-11-24・docs/78 §5u・xgear.CCHudLook 4）: ガラスの見えの手 ════
	const FLinearColor GlassEdge(0.78f, 0.88f, 1.0f, 0.42f);   // 縁の細い光（冷たい白・薄く）
	const FLinearColor GlassEdge5(0.80f, 0.92f, 1.0f, 0.72f);  // p272: 見え 5 の縁の光（最後の批評 =「縁の無い灰色の箱」= 0.42 では見えなかった）
	float GlassA() { return UXGearCCHudWidget::BlurOn() ? GXGearCCHudGlassA : GXGearCCHudGlassA0; }
	// ガラスの板 = 後ろをぼかす角の丸い半透明の板 + 板の内側の細い光の縁（Slate の角の丸い箱は縁を内側に描く = 板の外へ出ない）。A < 0 = 既定の濃さ
	void LGlass(float X, float Y, float W, float H, float Rad, const FLinearColor& Edge = GlassEdge, float A = -1.f, bool bBlur = true, const FLinearColor& Base = FLinearColor(0.010f, 0.016f, 0.045f, 1.f))
	{
		if (!GL || W <= 0.f || H <= 0.f) { return; }
		RectLog(TEXT("GLASS"), TEXT("glass"), X, Y, W, H);
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 6;
		P.Tint = FLinearColor(Base.R, Base.G, Base.B, A >= 0.f ? A : GlassA());
		P.EdgeCol = (G5 && Edge.Equals(GlassEdge)) ? GlassEdge5 : Edge; P.Chamfer = Rad; P.EdgeW = G5 ? 1.5f : 1.f; P.Ghost = (bBlur && UXGearCCHudWidget::BlurOn()) ? 0.f : 1.f;   // p272: 見え 5 = 縁 1.5 画素・濃く
		GL->Plates.Add(P);
	}
	// 影つきの線（暗い太い線を先に = 明るい結晶の前でも立つ）
	void LLine2(float X0, float Y0, float X1, float Y1, const FLinearColor& Col, float Th)
	{
		GLineUnder = true;    // 🔴 2026-11-25: 影 = 線の層の 1 つ下（延長の砂時計で影が色の線の上に乗って黒い塊に見えた）
		LLine(nullptr, X0, Y0, X1, Y1, FLinearColor(0.f, 0.f, 0.02f, 0.70f * Col.A), Th + 2.f);
		GLineUnder = false;
		LLine(nullptr, X0, Y0, X1, Y1, Col, Th);
	}
	// 輪（上から時計回りに Frac の分）= 制圧の進み・争奪の脈
	void LArc(float Cx, float Cy, float R, float Frac, const FLinearColor& Col, float Th)
	{
		Frac = FMath::Clamp(Frac, 0.f, 1.f);
		if (Frac <= 0.f) { return; }
		const int32 N = FMath::Max(2, FMath::CeilToInt(36.f * Frac));
		for (int32 k = 0; k < N; ++k)
		{
			const float A0 = -UE_HALF_PI + UE_TWO_PI * Frac * float(k) / float(N), A1 = -UE_HALF_PI + UE_TWO_PI * Frac * float(k + 1) / float(N);
			LLine(nullptr, Cx + FMath::Cos(A0) * R, Cy + FMath::Sin(A0) * R, Cx + FMath::Cos(A1) * R, Cy + FMath::Sin(A1) * R, Col, Th);
		}
	}
	// 線の印（§5u-3: 言葉の代わり・部品の無い物は線の形）。中心 (Cx, Cy)・半径 R
	void GlyphHourglass(float Cx, float Cy, float R, const FLinearColor& C, float Th)   // 相（終盤まで・終盤・延長）= 砂時計
	{
		LLine2(Cx - R * 0.62f, Cy - R, Cx + R * 0.62f, Cy - R, C, Th); LLine2(Cx - R * 0.62f, Cy + R, Cx + R * 0.62f, Cy + R, C, Th);
		LLine2(Cx - R * 0.50f, Cy - R, Cx + R * 0.50f, Cy + R, C, Th); LLine2(Cx + R * 0.50f, Cy - R, Cx - R * 0.50f, Cy + R, C, Th);
	}
	void GlyphBridge(float Cx, float Cy, float R, const FLinearColor& C, float Th)      // 倒れる橋 = 傾いた床 + 2 本の脚 + 地面
	{
		LLine2(Cx - R, Cy - R * 0.35f, Cx + R, Cy + R * 0.15f, C, Th);
		LLine2(Cx - R * 0.55f, Cy - R * 0.22f, Cx - R * 0.55f, Cy + R, C, Th);
		LLine2(Cx + R * 0.45f, Cy + R * 0.02f, Cx + R * 0.45f, Cy + R, C, Th);
		LLine2(Cx - R, Cy + R, Cx + R, Cy + R, C, Th);
	}
	void GlyphFlag(float Cx, float Cy, float R, const FLinearColor& C, float Th)        // 勝ちの点が近い = 旗
	{
		LLine2(Cx - R * 0.55f, Cy + R, Cx - R * 0.55f, Cy - R, C, Th);
		LLine2(Cx - R * 0.55f, Cy - R, Cx + R * 0.75f, Cy - R * 0.50f, C, Th);
		LLine2(Cx + R * 0.75f, Cy - R * 0.50f, Cx - R * 0.55f, Cy, C, Th);
	}
	void GlyphBolt(float Cx, float Cy, float R, const FLinearColor& C, float Th)        // EN = 稲妻
	{
		LLine2(Cx + R * 0.35f, Cy - R, Cx - R * 0.40f, Cy + R * 0.10f, C, Th);
		LLine2(Cx - R * 0.40f, Cy + R * 0.10f, Cx + R * 0.40f, Cy - R * 0.10f, C, Th);
		LLine2(Cx + R * 0.40f, Cy - R * 0.10f, Cx - R * 0.35f, Cy + R, C, Th);
	}
	void GlyphWing(float Cx, float Cy, float R, const FLinearColor& C, float Th)        // 飛行 = 上向きの山形 2 つ
	{
		LLine2(Cx - R, Cy + R * 0.10f, Cx, Cy - R * 0.70f, C, Th); LLine2(Cx, Cy - R * 0.70f, Cx + R, Cy + R * 0.10f, C, Th);
		LLine2(Cx - R, Cy + R * 0.80f, Cx, Cy, C, Th); LLine2(Cx, Cy, Cx + R, Cy + R * 0.80f, C, Th);
	}
	void GlyphBoost(float Cx, float Cy, float R, const FLinearColor& C, float Th)       // ブースト = 右向きの山形 2 つ
	{
		LLine2(Cx - R, Cy - R * 0.65f, Cx - R * 0.25f, Cy, C, Th); LLine2(Cx - R * 0.25f, Cy, Cx - R, Cy + R * 0.65f, C, Th);
		LLine2(Cx - R * 0.05f, Cy - R * 0.65f, Cx + R * 0.70f, Cy, C, Th); LLine2(Cx + R * 0.70f, Cy, Cx - R * 0.05f, Cy + R * 0.65f, C, Th);
	}
	void GlyphWall(float Cx, float Cy, float R, const FLinearColor& C, float Th)        // 壁の回数 = 立つ結晶（スキルの印と同じ形）
	{
		LLine2(Cx - R, Cy + R * 0.7f, Cx + R, Cy + R * 0.7f, C, Th);
		LLine2(Cx - R * 0.8f, Cy + R * 0.7f, Cx - R * 0.45f, Cy - R * 0.5f, C, Th); LLine2(Cx - R * 0.45f, Cy - R * 0.5f, Cx - R * 0.1f, Cy + R * 0.7f, C, Th);
		LLine2(Cx - R * 0.15f, Cy + R * 0.7f, Cx + R * 0.2f, Cy - R * 0.9f, C, Th); LLine2(Cx + R * 0.2f, Cy - R * 0.9f, Cx + R * 0.55f, Cy + R * 0.7f, C, Th);
	}
	void GlyphDiamond(float Cx, float Cy, float R, const FLinearColor& C, float Th)     // 部品の無い印の代わり
	{
		LLine2(Cx, Cy - R, Cx + R, Cy, C, Th); LLine2(Cx + R, Cy, Cx, Cy + R, C, Th); LLine2(Cx, Cy + R, Cx - R, Cy, C, Th); LLine2(Cx - R, Cy, Cx, Cy - R, C, Th);
	}
	// 塗った菱形（横の線を重ねる = 小さい印・お手本の得点の下の ◆）
	void FillDiamond(float Cx, float Cy, float R, const FLinearColor& C)
	{
		const int32 N = FMath::Max(2, FMath::CeilToInt(R * 0.6f));
		for (int32 i = -N; i <= N; ++i)
		{
			const float Hw = R * (1.f - FMath::Abs(float(i)) / float(N + 1));
			LLine(nullptr, Cx - Hw, Cy + R * float(i) / float(N + 1), Cx + Hw, Cy + R * float(i) / float(N + 1), C, FMath::Max(1.f, R / float(N + 1) * 1.3f));
		}
	}
	void GlyphPlus(float Cx, float Cy, float R, const FLinearColor& C, float Th)       // HP = 十字（お手本の「HP」の字の所を印で）
	{
		LLine2(Cx - R, Cy, Cx + R, Cy, C, Th); LLine2(Cx, Cy - R, Cx, Cy + R, C, Th);
	}
	// 名前の字（Face 1 = 細い書体）を一覧へ（左ぞろえも）
	void LName(float X, float Y, const FString& S, const FLinearColor& Col, float Px, int32 Align = 0)
	{
		if (!GL || S.IsEmpty()) { return; }
		FXGearCCHudText T; T.Pos = FVector2f(X, Y); T.S = S; T.Px = Px; T.Col = Col; T.Align = Align; T.Face = 1;
		GL->Texts.Add(T);
	}

	// 🔴 docs/78 §5t: 右クリックの技の線の印（部品 U46〜U50 が届くまで）: アサルト = 照準の輪と十字 / ディフェンダー = 六角の板 / サポート = 進む山形の道 / オペレーター = 飛行 / ジャマー = 破線の輪郭
	void AltGlyph(int32 Role, float Cx, float Cy, float R, const FLinearColor& Col, float Th)
	{
		auto Seg = [&](float X0, float Y0, float X1, float Y1) { LLine(nullptr, Cx + X0 * R, Cy + Y0 * R, Cx + X1 * R, Cy + Y1 * R, Col, Th); };
		switch (FMath::Clamp(Role, 0, 4))
		{
		case 0: { for (int32 k = 0; k < 16; ++k) { const float A0 = UE_TWO_PI * float(k) / 16.f, A1 = UE_TWO_PI * float(k + 1) / 16.f; Seg(FMath::Cos(A0) * 0.75f, FMath::Sin(A0) * 0.75f, FMath::Cos(A1) * 0.75f, FMath::Sin(A1) * 0.75f); }
		          Seg(-1.f, 0.f, -0.35f, 0.f); Seg(0.35f, 0.f, 1.f, 0.f); Seg(0.f, -1.f, 0.f, -0.35f); Seg(0.f, 0.35f, 0.f, 1.f); break; }
		case 1: Seg(-0.9f, 0.f, -0.5f, -0.8f); Seg(-0.5f, -0.8f, 0.5f, -0.8f); Seg(0.5f, -0.8f, 0.9f, 0.f); Seg(0.9f, 0.f, 0.5f, 0.8f); Seg(0.5f, 0.8f, -0.5f, 0.8f); Seg(-0.5f, 0.8f, -0.9f, 0.f); break;
		case 2: Seg(-0.9f, -0.75f, 0.9f, -0.75f); Seg(-0.9f, 0.75f, 0.9f, 0.75f); Seg(-0.7f, -0.4f, -0.2f, 0.f); Seg(-0.2f, 0.f, -0.7f, 0.4f); Seg(0.1f, -0.4f, 0.6f, 0.f); Seg(0.6f, 0.f, 0.1f, 0.4f); break;
		case 3: Seg(-0.9f, 0.1f, 0.f, -0.7f); Seg(0.f, -0.7f, 0.9f, 0.1f); Seg(-0.9f, 0.8f, 0.f, 0.f); Seg(0.f, 0.f, 0.9f, 0.8f); break;
		default: { for (int32 k = 0; k < 12; k += 2) { const float A0 = UE_TWO_PI * float(k) / 12.f, A1 = UE_TWO_PI * float(k + 1) / 12.f; Seg(FMath::Cos(A0) * 0.85f, FMath::Sin(A0) * 0.85f, FMath::Cos(A1) * 0.85f, FMath::Sin(A1) * 0.85f); }
		           Seg(-0.3f, -0.3f, 0.3f, 0.3f); break; }
		}
	}
	// 右クリックのキーの札の印 = マウスの輪郭 + 右のボタンを塗る（キーの字の代わり）
	void MouseGlyph(float Cx, float Cy, float R, const FLinearColor& Col, float Th)
	{
		auto Seg = [&](float X0, float Y0, float X1, float Y1) { LLine(nullptr, Cx + X0 * R, Cy + Y0 * R, Cx + X1 * R, Cy + Y1 * R, Col, Th); };
		Seg(-0.6f, -0.3f, -0.6f, 0.55f); Seg(0.6f, -0.3f, 0.6f, 0.55f); Seg(-0.6f, 0.55f, -0.3f, 0.95f); Seg(-0.3f, 0.95f, 0.3f, 0.95f); Seg(0.3f, 0.95f, 0.6f, 0.55f);
		Seg(-0.6f, -0.3f, -0.3f, -0.95f); Seg(-0.3f, -0.95f, 0.3f, -0.95f); Seg(0.3f, -0.95f, 0.6f, -0.3f); Seg(-0.6f, -0.3f, 0.6f, -0.3f); Seg(0.f, -0.95f, 0.f, -0.3f);
		for (int32 k = 0; k < 4; ++k) { const float Y = -0.85f + 0.14f * float(k); Seg(0.08f, Y, 0.5f, Y); }   // 右のボタン = 塗る
	}
	// スキルの印（線の幾何・docs/92 §1）: 中心 (Cx, Cy)・半径 R の内に描く
	void SkillGlyph(UCanvas* C, int32 Role, int32 Slot, float Cx, float Cy, float R, const FLinearColor& Col, float Th)
	{
		auto Seg = [&](float X0, float Y0, float X1, float Y1) { LLine(C, Cx + X0 * R, Cy + Y0 * R, Cx + X1 * R, Cy + Y1 * R, Col, Th); };
		auto Dia = [&](float X, float Y, float Rr) { Seg(X, Y - Rr, X + Rr * 0.7f, Y); Seg(X + Rr * 0.7f, Y, X, Y + Rr); Seg(X, Y + Rr, X - Rr * 0.7f, Y); Seg(X - Rr * 0.7f, Y, X, Y - Rr); };
		auto Arc = [&](float X, float Y, float Rr, float A0, float A1, int32 N)
		{
			for (int32 k = 0; k < N; ++k)
			{
				const float B0 = FMath::DegreesToRadians(A0 + (A1 - A0) * float(k) / float(N)), B1 = FMath::DegreesToRadians(A0 + (A1 - A0) * float(k + 1) / float(N));
				Seg(X + FMath::Cos(B0) * Rr, Y - FMath::Sin(B0) * Rr, X + FMath::Cos(B1) * Rr, Y - FMath::Sin(B1) * Rr);
			}
		};
		auto Plus = [&](float X, float Y, float Rr) { Seg(X - Rr, Y, X + Rr, Y); Seg(X, Y - Rr, X, Y + Rr); };
		switch (Role * 3 + Slot)
		{
		case 0:  Seg(-0.8f, -0.6f, -0.1f, 0.f); Seg(-0.1f, 0.f, -0.8f, 0.6f); Seg(0.f, -0.6f, 0.7f, 0.f); Seg(0.7f, 0.f, 0.f, 0.6f); break;                    // ブレードラッシュ = 進む山形 2 つ
		case 1:  Dia(0.f, 0.f, 0.9f); Seg(-0.15f, -0.5f, 0.15f, -0.1f); Seg(0.15f, -0.1f, -0.15f, 0.2f); Seg(-0.15f, 0.2f, 0.1f, 0.55f); break;               // アーマーブレイク = 割れた菱形
		case 2:  for (int32 k = 0; k < 8; ++k) { const float A = float(k) * PI / 4.f; Seg(FMath::Cos(A) * 0.35f, FMath::Sin(A) * 0.35f, FMath::Cos(A) * 0.95f, FMath::Sin(A) * 0.95f); } break;   // ゲートインパクト = 外へ走る筋
		case 3:  Seg(-0.9f, 0.7f, 0.9f, 0.7f); Seg(-0.9f, 0.7f, -0.6f, -0.5f); Seg(-0.6f, -0.5f, -0.3f, 0.7f); Seg(-0.3f, 0.7f, 0.f, -0.8f); Seg(0.f, -0.8f, 0.3f, 0.7f); Seg(0.3f, 0.7f, 0.6f, -0.5f); Seg(0.6f, -0.5f, 0.9f, 0.7f); break;   // 結晶の壁 = 立つ結晶
		case 4:  Arc(0.f, 0.6f, 0.9f, 0.f, 180.f, 8); Seg(-0.9f, 0.6f, 0.9f, 0.6f); break;                                                                      // 結晶の天蓋 = 半球
		case 5:  Dia(0.f, -0.1f, 0.85f); Seg(0.f, -0.45f, 0.f, 0.3f); Seg(-0.25f, 0.05f, 0.f, 0.3f); Seg(0.25f, 0.05f, 0.f, 0.3f); break;                       // アンカーフィールド = 輪郭 + 下向き
		case 6:  Seg(-0.9f, 0.6f, 0.2f, -0.2f); Plus(0.5f, -0.45f, 0.4f); break;                                                                                  // リペアビーム = 帯 + ＋
		case 7:  Seg(-0.9f, 0.5f, -0.3f, -0.2f); Seg(-0.3f, -0.2f, 0.1f, 0.3f); Seg(0.1f, 0.3f, 0.9f, -0.6f); break;                                             // スタンビーム = 折れ線
		case 8:  Dia(0.f, 0.f, 0.9f); Plus(0.f, 0.f, 0.4f); break;                                                                                                // リカバリーフィールド = 輪郭 + ＋
		case 9:  Arc(-0.7f, 0.7f, 0.5f, 0.f, 90.f, 4); Arc(-0.7f, 0.7f, 1.0f, 0.f, 90.f, 6); Arc(-0.7f, 0.7f, 1.5f, 0.f, 90.f, 8); break;                        // リコンスキャン = 広がる波面
		case 10: Dia(0.3f, -0.2f, 0.5f); Seg(-0.9f, 0.7f, -0.05f, 0.1f); Seg(-0.9f, 0.3f, -0.2f, 0.f); break;                                                    // 追尾ドローン = 機影 + 尾
		case 11: Seg(0.f, -0.95f, 0.f, 0.5f); Seg(-0.3f, 0.15f, 0.f, 0.5f); Seg(0.3f, 0.15f, 0.f, 0.5f); Seg(-0.7f, 0.8f, 0.7f, 0.8f); break;                    // サテライトレイ = 縦の光 + 床
		case 12: Dia(-0.3f, 0.f, 0.75f); Dia(0.35f, 0.f, 0.75f); break;                                                                                           // 影分身 = 重なる菱形
		case 13: Arc(0.f, 0.f, 0.85f, 0.f, 360.f, 10); Seg(-0.6f, 0.6f, 0.6f, -0.6f); break;                                                                      // ジャミングパルス = 斜線の輪
		default: Dia(-0.6f, 0.2f, 0.45f); Dia(0.f, -0.25f, 0.45f); Dia(0.6f, 0.2f, 0.45f); break;                                                                 // ミラージュ = 3 つの菱形
		}
	}
}

const TCHAR* AXGearCCHUD::LookRoleGlyph(int32 R)
{
	static const TCHAR* G[5] = { TEXT("突"), TEXT("盾"), TEXT("癒"), TEXT("探"), TEXT("幻") };
	return G[FMath::Clamp(R, 0, 4)];
}

// 🔴 Ric 2026-11-24（docs/94 §2.10 の後の判定）: 役の印 = 当面その役の右クリックの絵（icon_skill/new_ability/）。紋章（前の役の絵）は撤廃した。
//    アサルト = U47（スコープ）・ディフェンダー = U48（バリア）・サポート = U49（追い風の道）・オペレーター = U46（飛行）・ジャマー = U50（透明）
//    出す所 = 左上の味方の一覧・左下の自機の板と小札・機体の上の名札・撃破の列・倒された時の板・ロール選択の札（どれもこの 1 つの表を読む）
// ════ 🔴 Ric 2026-12-10 20:05（追記 2）: 自分のパネルの印・キルログの印と置き場・丸 = 右クリックの残量・右クリックの押し込み ════
static int32 GXGearCCHudSelfMark = 1;
static FAutoConsoleVariableRef CVarXGearCCHudSelfMark(TEXT("xgear.CCHudSelfMark"), GXGearCCHudSelfMark, TEXT("CC Ric 2026-12-10: 1 = 左下の自分のパネルのロールの印を部品の印（ひし形の枠 + 役の印）で描く（既定）/ 0 = 前の印"));
static int32 GXGearCCHudFeedMark = 1;
static FAutoConsoleVariableRef CVarXGearCCHudFeedMark(TEXT("xgear.CCHudFeedMark"), GXGearCCHudFeedMark, TEXT("CC Ric 2026-12-10: 1 = キルログの倒した側・倒された側の印を部品の印で描く（既定）/ 0 = 前の印"));
static int32 GXGearCCHudFeedLeft = 1;
static FAutoConsoleVariableRef CVarXGearCCHudFeedLeft(TEXT("xgear.CCHudFeedLeft"), GXGearCCHudFeedLeft, TEXT("CC Ric 2026-12-10: 1 = キルログを左の味方の列の下に出す（既定・右上を空ける）/ 0 = 右上（前）"));
static int32 GXGearCCHudRingAlt = 1;
static FAutoConsoleVariableRef CVarXGearCCHudRingAlt(TEXT("xgear.CCHudRingAlt"), GXGearCCHudRingAlt, TEXT("CC Ric 2026-12-10: 1 = スキルの列の右の丸 = 右クリックの資源の残量 %（既定・奥の手の % は F の枠の真ん中へ）/ 0 = 丸 = 奥の手の進み（前）"));
static int32 GXGearCCHudAltPress = 1;
static FAutoConsoleVariableRef CVarXGearCCHudAltPress(TEXT("xgear.CCHudAltPress"), GXGearCCHudAltPress, TEXT("CC Ric 2026-12-10: 1 = 右クリックを押している間、右クリックの枠が少し沈む（縮む + 暗く・既定）/ 0 = 前"));
static int32 GXGearCCHudAllyMark = 1;
static FAutoConsoleVariableRef CVarXGearCCHudAllyMark(TEXT("xgear.CCHudAllyMark"), GXGearCCHudAllyMark, TEXT("CC docs/100 §7: 1 = 味方の列と味方の頭上の名札の印を、ひし形のロールの印（部品の印・自チームの色）で描く（既定）/ 0 = 前の印"));
static int32 GXGearCCHudUltPulse = 1;
static FAutoConsoleVariableRef CVarXGearCCHudUltPulse(TEXT("xgear.CCHudUltPulse"), GXGearCCHudUltPulse, TEXT("CC docs/100 §7: 1 = 奥の手が満ちたら F の枠に金の縁の脈（既定）/ 0 = 無し（前）"));
static int32 GXGearCCHudAllyN[3] = { 0, 0, 0 };   // 記録: 味方の列の印（部品）・味方の名札の印（部品）・奥の手の脈のフレーム
static int32 GXGearCCHudP2N[4] = { 0, 0, 0, 0 };   // 記録: 自分のパネルの印（部品）・キルログの印（部品）・キルログの行（左）・右クリックを押していたフレーム
// 部品の印を、中心 (Cx, Cy)・絵の幅 Wd で描く（板 256 四方の中の絵の幅 ≒ 203・絵の真ん中 = 板の真ん中）。返り = 描けたか
static bool XGearCCHudMarkAt(FName Part, float Cx, float Cy, float Wd, float Alpha = 1.f)
{
	if (Part.IsNone() || Wd <= 0.f) { return false; }
	const float Sc = Wd * 256.f / 203.f;
	LTex(Cx - Sc * 0.5f, Cy - Sc * 0.5f, Sc, Sc, *Part.ToString(), FLinearColor(1.f, 1.f, 1.f, Alpha));
	return true;
}
const TCHAR* AXGearCCHUD::LookRoleMark(int32 R)
{
	static const TCHAR* M[5] = { TEXT("U47"), TEXT("U48"), TEXT("U49"), TEXT("U46"), TEXT("U50") };
	return M[FMath::Clamp(R, 0, 4)];
}

// ════ 1 フレームの枠: 描く一覧を開く / 閉じて UMG のウィジェットへ渡す ════
void AXGearCCHUD::LookFrameBegin(bool bList)
{
	HudList.Reset();
	HudListTop.Reset();   // 🔴 HUD4 段 B: 上の層
	HudListStore.Reset();   // 🔴 HUD4 段 C: 3 段目
	HudListWorld.Reset();   // 🔴 HUD4c 4: 世界に付く印の層
	GLWorldPrev = nullptr;
	GH4RespTop = false;   // 🔴 HUD4 段 C
	GH4RespDim = 0.f;
	GH4RespK = 0.f;
	GL = bList ? &HudList : nullptr;
	LookMinPx = (bList && Canvas) ? Canvas->ClipY * 0.0205f : 0.f;
	bLookFrameOpen = bList;
	GP = bList && XGearCCCfg::HudLook() >= 3;   // 🔴 β P2: 部品の見え（docs/94）
	G4 = GP && XGearCCCfg::HudLook() >= 4;      // 🔴 β P2（§5u）: ガラスの見え = 書体の組もこのフレームから
	G5 = G4 && XGearCCCfg::HudLook() >= 5;      // 🔴 β P2（§5v + お手本の配置）
	G6 = G5 && XGearCCCfg::HudLook() >= 6 && UXGearCCHudWidget::GlassMatReady();   // 🔴 見え 6（Ric 2026-11-25）= Ric のガラスの板（材が無い = 見え 5 の板で描く）
	GRectRows.Reset();
	GRectOn = false;
	GInPlate = 0; GContN = 0; GInCont.Reset(); GBig = false; GInStack.Reset();
	if (!GXGearCCHudRectTag.IsEmpty())
	{
		if (bList) { GRectOn = true; }
		else { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-RECT] %s 見え %d 部品の箱 0 行 ｜ HUD を描いていない（一覧が無い）"), *GXGearCCHudRectTag, XGearCCCfg::HudLook()); GXGearCCHudRectTag.Reset(); }
	}
	bLookOverlayList = false;                    // 🔴 Ric 2026-11-24: 導線の画面（ロール選択・リザルト）がこのフレームの一覧を使ったか
	for (int32& Ix : LookWorldIdx) { Ix = -1; }
	{
		// 🔴 tune6 段 4（Ric 2026-12-11）: このフレームは HUD3 で描くか = 口 + 見え 6 + 部品が在る + 試合の中（役が決まっている・導線の画面でない・決着の前）
		const AXGearCCGameState* Gh = AXGearCCGameState::Get(GetWorld());
		const AXGearCCPawn* Pm = Cast<AXGearCCPawn>(GetOwningPawn());
		static int32 H3Parts = -1;
		if (H3Parts < 0 && G6) { H3Parts = (HasPart(TEXT("H3_score_plate")) && HasPart(TEXT("H3_capture_bar")) && HasPart(TEXT("H3_ally_row")) && HasPart(TEXT("H3_player_panel")) && HasPart(TEXT("H3_respawn_ring_track"))) ? 1 : 0;
			if (H3Parts == 0) { UE_LOG(LogTemp, Error, TEXT("[CC-HUD3] 🔴 HUD3 の部品が無い（T_CC_H3_* = tools/ue/25_import_cc_ui_parts.py が取り込む）→ 前の HUD で描く")); } }
		XGearCCCfg::SetHud3Live(G6 && XGearCCCfg::Hud3() != 0 && H3Parts == 1 && Gh && Gh->Phase != EXGearCCPhase::Ended && Pm && Pm->MaxHP > 0.f && !XGearCCFlow::IsMenu());
		GH3Red = XGearCCCfg::Hud3Live() && XGearCCCfg::Hud3TeamFrame() != 0 && Pm && !XGearCCCfg::TeamIsBlue(Pm->Team, Pm->Team);   // 🔴 tune7: 枠の色 = 自チームの色
		// 🔴 HUD4（Ric 2026-12-14）: HUD3 で描くフレーム + 口 + 部品が在る + すりガラスの材が在る = HUD4 で描く（部品か材が無い = HUD3 のまま・名指しの行 1 回）
		static int32 H4Parts = -1;
		if (H4Parts < 0 && XGearCCCfg::Hud3Live())
		{
			H4Parts = (XGearCCHudPartsGen::Hud4_N > 0 && HasPart(TEXT("H4_player_panel")) && HasPart(TEXT("H4_score_emblem_mask")) && HasPart(TEXT("H4L_assault")) && HasPart(TEXT("H4I_condenser"))) ? 1 : 0;
			if (H4Parts == 0) { UE_LOG(LogTemp, Error, TEXT("[CC-HUD4] 🔴 HUD4 の部品が無い（T_CC_H4_* = tools/ue/25_import_cc_ui_parts.py が取り込む）→ HUD3 で描く")); }
		}
		XGearCCCfg::SetHud4Live(XGearCCCfg::Hud3Live() && XGearCCCfg::Hud4() != 0 && H4Parts == 1 && UXGearCCHudWidget::Glass4Ready());
		GH4Live = XGearCCCfg::Hud4Live();
		GH4Scale = Canvas ? Canvas->ClipY / 941.f : 1.f;
	}
	UXGearCCHudWidget::SetFontSet(G4 ? XGearCCCfg::HudFontSet() : 0);
}

void AXGearCCHUD::LookFrameEnd()
{
	H4JamPost();   // 🔴 HUD4b 段 G4: 妨害の乱れ（一覧を閉じる前）
	if (bLookFrameOpen && GXGearCCHudPartSheet != 0 && Canvas) { DrawPartsSheet(); }   // 確かめの並べ（既定 0 = 出さない）
	GL = nullptr;
	if (GRectOn && !GXGearCCHudRectTag.IsEmpty())
	{
		// 🔴 見え 6 の監査（はみ出しと要らない光）: この枚のフレームで描いた部品の芯の箱・ぼかしの形・窓（画面の画素）。読む道具 = tools/ui/xgear_ui_bleed.py --screen
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-RECT] %s 見え %d 画面 %.0f x %.0f 部品の箱 %d 行 ｜ 中の不透明度 %.2f・隠した群 %d・使える光 %d・陰性対照 %d"), *GXGearCCHudRectTag, XGearCCCfg::HudLook(),
		       Canvas ? Canvas->ClipX : 0.f, Canvas ? Canvas->ClipY : 0.f, GRectRows.Num(), GlassIn(), GXGearCCHudPartHide, GXGearCCHudSkillGlow, GXGearCCHudAuditBad);
		for (const FString& R : GRectRows) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-RECT] %s %s"), *GXGearCCHudRectTag, *R); }
		GXGearCCHudRectTag.Reset();
		GRectOn = false;
	}
	if (!bLookFrameOpen)
	{
		if (HudW) { HudW->ClearList(); }   // 見えが 2 でない・HUD を描かない・試合でない = ウィジェットは空
		if (!GXGearCCHudAreaTag.IsEmpty())
		{
			// 🔴 p271（§5v-2 の計器の穴）: HUD を切った枚 = 一覧が空 = 面積 0 をこの枚の名前で出す（b270 は次の描いた枚の値がこの名前に付いた = 陰性対照が出なかった）
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-AREA] 見え %d（%s）: 画面の 0.0%% = 定位置 0.0%% + 機体に付く印だけ 0.0%% ｜ 中央の域 0.0%%（うち定位置 0.0%%）｜ HUD を描いていない（一覧が空 = 陰性対照）"),
			       XGearCCCfg::HudLook(), *GXGearCCHudAreaTag);
			GXGearCCHudAreaTag.Reset();
		}
		return;
	}
	bLookFrameOpen = false;
	H4PostSync();   // 🔴 HUD4: xgear.CCHud4Blur 2 の間だけ post buffer の写しを置く
	APlayerController* PC = GetOwningPlayerController();
	if (!HudW && PC)
	{
		HudW = CreateWidget<UXGearCCHudWidget>(PC, UXGearCCHudWidget::StaticClass());
		if (HudW)
		{
			HudW->AddToViewport(-5);
			HudW->SetVisibility(ESlateVisibility::HitTestInvisible);
			// 🔴 β P2: 部品の見えなら、部品のテクスチャを先に全部読む（初めて描くフレームで 34 枚を同期で読まない）
			if (XGearCCCfg::HudLook() >= 6)
			{
				// 🔴 見え 6（Ric 2026-11-25）: ガラスの板（frame/new_frame/）
				static const TCHAR* Gs[] = { TEXT("U72"), TEXT("U73"), TEXT("U81"), TEXT("U83_L"), TEXT("U83_R"), TEXT("U84_L"), TEXT("U84_R"), TEXT("U85_L"), TEXT("U85_R"), TEXT("U86"), TEXT("U87"), TEXT("U88"), TEXT("U89") };
				for (const TCHAR* Id : Gs) { UXGearCCHudWidget::PartTex(FName(Id)); }
			}
			if (XGearCCCfg::HudLook() >= 3)
			{
				// 🔴 Ric 2026-11-24: 古い枠と紋章を撤廃 = 表から外した。スキル U21〜U35・右クリック U46〜U50（= 役の印）・状態 U41〜U45・スキルの枠 U51（案 C）・地図 U61〜U65
				static const TCHAR* Ids[] = { TEXT("U21"), TEXT("U22"), TEXT("U23"), TEXT("U24"), TEXT("U25"), TEXT("U26"), TEXT("U27"), TEXT("U28"), TEXT("U29"), TEXT("U30"), TEXT("U31"),
				                              TEXT("U32"), TEXT("U33"), TEXT("U34"), TEXT("U35"), TEXT("U41"), TEXT("U42"), TEXT("U43"), TEXT("U44"), TEXT("U45"), TEXT("U46"), TEXT("U47"), TEXT("U48"),
				                              TEXT("U49"), TEXT("U50"), TEXT("U51"), TEXT("U56"), TEXT("U57"), TEXT("U58"), TEXT("U61"), TEXT("U61_Fill"), TEXT("U62"), TEXT("U63"), TEXT("U64"), TEXT("U65") };
				const double T0 = FPlatformTime::Seconds();
				for (const TCHAR* Id : Ids) { UXGearCCHudWidget::PartTex(FName(Id)); }
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-PARTS] 部品のテクスチャを先に読んだ: 在る %d・無い %d（%.1f ms）"), UXGearCCHudWidget::PartsLoaded(), UXGearCCHudWidget::PartsMissing(), (FPlatformTime::Seconds() - T0) * 1000.0);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] UMG のウィジェットを作った（xgear.CCHudLook 2・持ち主 %s・%s）"), *PC->GetName(), GetNetMode() == NM_Client ? TEXT("クライアント") : TEXT("親"));
		}
	}
	// 上に重なる画面（抜ける確認・Tab の得点表 = Canvas）の間は、ウィジェットを空にする（UMG は Canvas の上に描かれる）。
	// 🔴 Ric 2026-11-24: ロール選択・リザルトは試合と同じガラスの板で描く = DrawFlowOverlay が一覧をこの画面だけに入れ替えた（bLookOverlayList）= 空にせず渡す
	const bool bOverlay = XGearCCFlow::IsMenu() || XGearCCFlow::LeaveConfirm()
	                      || (PC && PC->IsInputKeyDown(EKeys::Tab));
	// 🔴 β P2（§5u-3・§5u-4 の (c)）: 言葉の数の計器 = 一覧の字のうち、数字と記号だけでない物（キーの字 1 つは別に数える）。
	//    🔴 数えていない字 = 画面に直に描く字（得点表・確認部屋の字）と導線の画面の字（一覧で描くが試合の HUD の言葉ではない = 数えない）。10 秒ごとに 1 行 + 初めて出た言葉を 1 回ずつ
	if (!bLookOverlayList)
	{
		int32 NWord = 0, NNum = 0, NKey = 0;
		for (const FXGearCCHudText& T : HudList.Texts)
		{
			if (T.S.IsEmpty()) { continue; }
			if (IsNumStr(T.S)) { ++NNum; continue; }
			if (T.S.Len() == 1 && FChar::IsAlpha(T.S[0])) { ++NKey; continue; }
			++NWord;
			if (LookWordsSeen.Num() < 300 && !LookWordsSeen.Contains(T.S))
			{
				LookWordsSeen.Add(T.S);
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-WORDS] 初めて出た言葉（見え %d）: 「%s」"), XGearCCCfg::HudLook(), *T.S);
			}
		}
		if (GetWorld() && GetWorld()->GetTimeSeconds() - LookWordsLogT >= 10.f)
		{
			LookWordsLogT = GetWorld()->GetTimeSeconds();
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-WORDS] 見え %d・書体の組 %d: このフレームの字 %d = 言葉 %d・数字 %d・キー %d（画面に直に描く字 = 導線の画面・得点表は数えていない）｜ ガラスの板 %d（ぼかし %d・前のフレーム）"),
			       XGearCCCfg::HudLook(), UXGearCCHudWidget::FontSet(), HudList.Texts.Num(), NWord, NNum, NKey, HudW ? HudW->NumGlass() : -1, HudW ? HudW->NumBlur() : -1);
		}
	}
	// 🔴 β P2（§5v-2）: UI の面積の計器 = 描く一覧の板・字・線・折れ線の外接の四角を 160 × 90 の升に塗って数える。
	//   定位置の HUD と、機体に付く印（世界の印の区間 = 名札・コアの方向・撃破の印）を分ける・中央の域（横 0.30〜0.70・縦 0.25〜0.75）は別に。
	//   🔴 数えない物 = 画面に直に描く物（照準・機首の山形・錠・敵の ▽ と括弧と HP の棒）。HUD を切った枚 = 一覧が空 = 0（陰性対照）
	if (Canvas && !bLookOverlayList && (!GXGearCCHudAreaTag.IsEmpty() || (GXGearCCHudAreaLog != 0 && GetWorld() && GetWorld()->GetTimeSeconds() - LookAreaLogT >= 10.f)))   // 導線の画面の一覧は試合の UI の面積に数えない
	{
		const int32 GW = 160, GH = 90;
		const float Cw = Canvas->ClipX / float(GW), Chh = Canvas->ClipY / float(GH);
		TArray<uint8> Grid;
		Grid.SetNumZeroed(GW * GH);   // 1 = 定位置・2 = 機体に付く印（両方 = 3）
		auto Mark = [&](float X0, float Y0, float X1, float Y1, uint8 Bit)
		{
			const int32 A0 = FMath::Clamp(FMath::FloorToInt(X0 / Cw), 0, GW), A1 = FMath::Clamp(FMath::CeilToInt(X1 / Cw), 0, GW);
			const int32 B0 = FMath::Clamp(FMath::FloorToInt(Y0 / Chh), 0, GH), B1 = FMath::Clamp(FMath::CeilToInt(Y1 / Chh), 0, GH);
			for (int32 y = B0; y < B1; ++y) { for (int32 x = A0; x < A1; ++x) { Grid[y * GW + x] |= Bit; } }
		};
		auto InW = [&](int32 i, int32 k) { return LookWorldIdx[k] >= 0 && LookWorldIdx[k + 4] >= 0 && i >= LookWorldIdx[k] && i < LookWorldIdx[k + 4]; };
		auto PlateRect = [&](const FXGearCCHudPlate& P, uint8 Bit)
		{
			if (P.Size.X <= 0.f || P.Size.Y <= 0.f) { return; }
			if (P.Style == 6 && P.Tint.A <= 0.01f && P.EdgeCol.A <= 0.01f) { return; }   // ぼかしだけの四角（地図の八角の内）= 見える板は別に数える
			FVector2f Pos = P.Pos, Sz = P.Size;
			if (P.Style == 5) { const FVector2f C = Pos + Sz * 0.5f; Sz = Sz / SkillPad; Pos = C - Sz * 0.5f; }   // スキルの枠の材は光の分だけ大きい四角 = 枠の大きさで数える
			Mark(Pos.X, Pos.Y, Pos.X + Sz.X, Pos.Y + Sz.Y, Bit);
		};
		for (int32 i = 0; i < HudList.Plates.Num(); ++i) { PlateRect(HudList.Plates[i], InW(i, 0) ? 2 : 1); }
		for (int32 i = 0; i < HudList.Over.Num(); ++i) { PlateRect(HudList.Over[i], InW(i, 2) ? 2 : 1); }
		for (int32 i = 0; i < HudList.Texts.Num(); ++i)
		{
			const FXGearCCHudText& T = HudList.Texts[i];
			if (T.S.IsEmpty()) { continue; }
			const float Tw = UXGearCCHudWidget::MeasurePx(T.S, T.Px, T.Face).X;
			const float X0 = T.Pos.X - (T.Align == 1 ? Tw * 0.5f : (T.Align == 2 ? Tw : 0.f));
			Mark(X0, T.Pos.Y, X0 + Tw, T.Pos.Y + T.Px * 1.25f, InW(i, 1) ? 2 : 1);
		}
		for (int32 i = 0; i < HudList.Lines.Num(); ++i)
		{
			const FXGearCCHudLine& Ln = HudList.Lines[i];
			const float Hw = FMath::Max(1.f, Ln.Th) * 0.5f;
			Mark(FMath::Min(Ln.A.X, Ln.B.X) - Hw, FMath::Min(Ln.A.Y, Ln.B.Y) - Hw, FMath::Max(Ln.A.X, Ln.B.X) + Hw, FMath::Max(Ln.A.Y, Ln.B.Y) + Hw, InW(i, 3) ? 2 : 1);
		}
		// 🔴 HUD4c 4: 世界に付く印の層（xgear.CCHudWorldUnder 1）= 全部 機体に付く印
		for (const FXGearCCHudPlate& P : HudListWorld.Plates) { PlateRect(P, 2); }
		for (const FXGearCCHudPlate& P : HudListWorld.Over) { PlateRect(P, 2); }
		for (const FXGearCCHudText& T : HudListWorld.Texts) { if (T.S.IsEmpty()) { continue; } const float Tw = UXGearCCHudWidget::MeasurePx(T.S, T.Px, T.Face).X; const float X0 = T.Pos.X - (T.Align == 1 ? Tw * 0.5f : (T.Align == 2 ? Tw : 0.f)); Mark(X0, T.Pos.Y, X0 + Tw, T.Pos.Y + T.Px * 1.25f, 2); }
		for (const FXGearCCHudLine& Ln : HudListWorld.Lines) { const float Hw = FMath::Max(1.f, Ln.Th) * 0.5f; Mark(FMath::Min(Ln.A.X, Ln.B.X) - Hw, FMath::Min(Ln.A.Y, Ln.B.Y) - Hw, FMath::Max(Ln.A.X, Ln.B.X) + Hw, FMath::Max(Ln.A.Y, Ln.B.Y) + Hw, 2); }
		for (const FXGearCCHudPoly& Pl : HudList.Polys)
		{
			if (Pl.Pts.Num() < 2) { continue; }
			FVector2f Mn = Pl.Pts[0], Mx = Pl.Pts[0];
			for (const FVector2f& Q : Pl.Pts) { Mn = FVector2f(FMath::Min(Mn.X, Q.X), FMath::Min(Mn.Y, Q.Y)); Mx = FVector2f(FMath::Max(Mx.X, Q.X), FMath::Max(Mx.Y, Q.Y)); }
			Mark(Mn.X, Mn.Y, Mx.X, Mx.Y, 1);
		}
		int32 NAll = 0, NFix = 0, NWld = 0, NC = 0, NCFix = 0, NCTot = 0;
		for (int32 y = 0; y < GH; ++y)
		{
			for (int32 x = 0; x < GW; ++x)
			{
				const uint8 V = Grid[y * GW + x];
				const bool bC = x >= 48 && x < 112 && y >= 22 && y < 68;   // 中央の域 = 横 0.30〜0.70・縦 0.25〜0.75
				NCTot += bC ? 1 : 0;
				if (V == 0) { continue; }
				++NAll; NFix += (V & 1) ? 1 : 0; NWld += (V == 2) ? 1 : 0;
				if (bC) { ++NC; NCFix += (V & 1) ? 1 : 0; }
			}
		}
		const float K = 100.f / float(GW * GH), Kc = 100.f / float(FMath::Max(1, NCTot));
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-AREA] 見え %d（%s）: 画面の %.1f%% = 定位置 %.1f%% + 機体に付く印だけ %.1f%% ｜ 中央の域 %.1f%%（うち定位置 %.1f%%）｜ 升 160 × 90・数えない物 = 画面に直に描く照準・機首・錠・敵の ▽ と括弧と HP の棒"),
		       XGearCCCfg::HudLook(), GXGearCCHudAreaTag.IsEmpty() ? TEXT("10 秒ごと") : *GXGearCCHudAreaTag, float(NAll) * K, float(NFix) * K, float(NWld) * K, float(NC) * Kc, float(NCFix) * Kc);
		GXGearCCHudAreaTag.Reset();
		if (GetWorld()) { LookAreaLogT = GetWorld()->GetTimeSeconds(); }
	}
	if (GetWorld() && GetWorld()->GetTimeSeconds() - LookTagLogT >= 10.f && (LookTagClampN + LookTagCrossN) > 0)
	{
		LookTagLogT = GetWorld()->GetTimeSeconds();
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 札と当たりの数が画面の端を越える所（§5v-3・xgear.CCHudTagClamp %d）: 内へ寄せた %d 回・寄せずに端で切れた %d 回（寄せる = 0 であるべき）"), GXGearCCHudTagClamp, LookTagClampN, LookTagCrossN);
	}
	// 🔴 Ric 2026-11-24（指示 9）: 入口・ロール選択・リザルトの画面の字 = 1080p で 22 px 以上。下限（LookMinPx）に頼らず、描く一覧の字の最小を測って出す（10 秒ごと）
	if (bLookOverlayList && HudList.Texts.Num() > 0)
	{
		static double LastMinLog = -99.0;
		static int32 LastMinStage = -1;   // 画面が替わった最初のフレームでも出す（10 秒より短い画面 = 試合の用意・設定・ロール選択を取りこぼさない）
		const double Now = FPlatformTime::Seconds();
		const int32 StNow = int32(XGearCCFlow::Stage());
		if (Now - LastMinLog >= 10.0 || StNow != LastMinStage)
		{
			LastMinLog = Now;
			LastMinStage = StNow;
			float MinPx = TNumericLimits<float>::Max();
			FString MinS;
			int32 NName = 0;
			float MinName = TNumericLimits<float>::Max();
			int32 NSmall = 0;
			for (const FXGearCCHudText& T : HudList.Texts) { if (T.bSmall && !T.bName) { ++NSmall; ++NName; MinName = FMath::Min(MinName, T.Px); continue; } if (T.bName) { ++NName; MinName = FMath::Min(MinName, T.Px); continue; } if (T.Px < MinPx) { MinPx = T.Px; MinS = T.S; } }   // 🔴 HUD4 段 D: 名札（p228）は数えない = 別に書く
			const float Hh = Canvas ? float(Canvas->ClipY) : 1080.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] %s の画面の字: 最小 em %.1f px（画面の高さ %.0f）= 1080p 換算 %.1f px（決まり ≥ 22）・字 %d 個・最小の字「%s」｜ 名札（p228 = 下限の外・数えない）%d 個・最小 1080p 換算 %.1f px ｜ うち小さい字（HUD4b F2 = ストアの字・下限 × xgear.CCHud4StoreK）%d 個"),
			       XGearCCFlow::StageName(XGearCCFlow::Stage()), MinPx, Hh, MinPx * 1080.f / FMath::Max(1.f, Hh), HudList.Texts.Num() - NName, *MinS.Left(16), NName, NName > 0 ? MinName * 1080.f / FMath::Max(1.f, Hh) : 0.f, NSmall);
		}
	}
	const int32 NP = HudList.Plates.Num(), NT = HudList.Texts.Num(), NL = HudList.Lines.Num();
	{
		// 🔴 tune6 段 4b（Ric 2026-12-11）: 終盤の暗闇の中で HUD の明るさを下げる案（xgear.CCHudDarkDim・既定 1.0 = 変えない）= 板・字・線の色に掛ける。照準と敵の印（Canvas）は下げない
		const float Dk = FMath::Lerp(1.f, XGearCCCfg::HudDarkDim(), FMath::Clamp(XGearCCDark::Shown(), 0.f, 1.f));
		if (Dk < 0.999f)
		{
			auto Dm = [Dk](FLinearColor& C) { C.R *= Dk; C.G *= Dk; C.B *= Dk; };
			for (FXGearCCHudPlate& P : HudList.Plates) { Dm(P.Tint); Dm(P.FillCol); Dm(P.EdgeCol); }
			for (FXGearCCHudPlate& P : HudList.Over) { Dm(P.Tint); Dm(P.FillCol); Dm(P.EdgeCol); }
			for (FXGearCCHudText& Tx : HudList.Texts) { Dm(Tx.Col); }
			for (FXGearCCHudLine& Ln : HudList.Lines) { Dm(Ln.Col); }
			for (FXGearCCHudPoly& Po : HudList.Polys) { Dm(Po.Col); }
			for (FXGearCCHudPlate& P : HudListWorld.Plates) { Dm(P.Tint); Dm(P.FillCol); Dm(P.EdgeCol); }   // 🔴 HUD4c 4: 世界に付く印の層も
			for (FXGearCCHudPlate& P : HudListWorld.Over) { Dm(P.Tint); Dm(P.FillCol); Dm(P.EdgeCol); }
			for (FXGearCCHudText& Tx : HudListWorld.Texts) { Dm(Tx.Col); }
			for (FXGearCCHudLine& Ln : HudListWorld.Lines) { Dm(Ln.Col); }
		}
	}
	// 🔴 HUD4c 4（計器・xgear.CCHudLayerLog 1）: 世界に付く印と定位置の HUD（板・字）の重なりを名指しする = [CC-HUD-LAYER]。重なり始め = 撮る口 15 の合図（XGearCCCfg::NoteHudLayerHit）
	if (XGearCCCfg::HudLayerLog() != 0 && Canvas && !bLookOverlayList && GetWorld())
	{
		const float Wc = Canvas->ClipX, Hc = Canvas->ClipY;
		struct FLr { FBox2f B; FString Nm; bool bText; };
		TArray<FLr> Wl, Fx;
		auto TxBox = [](const FXGearCCHudText& T) { const float Tw = UXGearCCHudWidget::MeasurePx(T.S, T.Px, T.Face).X; const float X0 = T.Pos.X - (T.Align == 1 ? Tw * 0.5f : (T.Align == 2 ? Tw : 0.f)); return FBox2f(FVector2f(X0, T.Pos.Y), FVector2f(X0 + Tw, T.Pos.Y + T.Px * 1.25f)); };
		auto PlNm = [](const FXGearCCHudPlate& P) { return P.Tex.IsNone() ? FString::Printf(TEXT("板（形 %d）"), P.Style) : FString::Printf(TEXT("絵 %s"), *P.Tex.ToString()); };
		auto Skip = [&](const FXGearCCHudPlate& P) { return P.Size.X <= 0.f || P.Size.Y <= 0.f || P.Size.X > Wc * 0.5f || P.Size.Y > Hc * 0.5f || P.Style == 8 || (P.Tint.A <= 0.01f && P.EdgeCol.A <= 0.01f && P.FillCol.A <= 0.01f); };
		auto InWr = [&](int32 i, int32 k) { return LookWorldIdx[k] >= 0 && LookWorldIdx[k + 4] >= 0 && i >= LookWorldIdx[k] && i < LookWorldIdx[k + 4]; };
		auto AddFrom = [&](const FXGearCCHudList& Li, bool bWorldList)
		{
			for (int32 i = 0; i < Li.Plates.Num(); ++i) { const FXGearCCHudPlate& P = Li.Plates[i]; if (Skip(P)) { continue; } ((bWorldList || InWr(i, 0)) ? Wl : Fx).Add({ FBox2f(P.Pos, P.Pos + P.Size), PlNm(P), false }); }
			for (int32 i = 0; i < Li.Over.Num(); ++i) { const FXGearCCHudPlate& P = Li.Over[i]; if (Skip(P)) { continue; } ((bWorldList || InWr(i, 2)) ? Wl : Fx).Add({ FBox2f(P.Pos, P.Pos + P.Size), PlNm(P), false }); }
			for (int32 i = 0; i < Li.Texts.Num(); ++i) { const FXGearCCHudText& T = Li.Texts[i]; if (T.S.IsEmpty() || T.Col.A <= 0.02f) { continue; } ((bWorldList || InWr(i, 1)) ? Wl : Fx).Add({ TxBox(T), FString::Printf(TEXT("字「%s」"), *T.S.Left(16)), true }); }
		};
		AddFrom(HudListWorld, true);
		AddFrom(HudList, false);
		auto Ov = [](const FBox2f& A, const FBox2f& B) { const float X0 = FMath::Max(A.Min.X, B.Min.X), Y0 = FMath::Max(A.Min.Y, B.Min.Y), X1 = FMath::Min(A.Max.X, B.Max.X), Y1 = FMath::Min(A.Max.Y, B.Max.Y); return (X1 > X0 && Y1 > Y0) ? (X1 - X0) * (Y1 - Y0) : 0.f; };
		int32 NPair = 0, NTT = 0;
		TArray<FString> Rows;
		for (const FLr& A : Wl)
		{
			for (const FLr& B : Fx)
			{
				const float Ar = Ov(A.B, B.B);
				if (Ar < 16.f) { continue; }   // 4 × 4 画素より小さい接触は数えない
				++NPair;
				if (Rows.Num() < 6) { Rows.Add(FString::Printf(TEXT("世界の %s (%.0f, %.0f)〜(%.0f, %.0f) × 定位置の %s (%.0f, %.0f)〜(%.0f, %.0f)・重なり %.0f px²"), *A.Nm, A.B.Min.X, A.B.Min.Y, A.B.Max.X, A.B.Max.Y, *B.Nm, B.B.Min.X, B.B.Min.Y, B.B.Max.X, B.B.Max.Y, Ar)); }
			}
		}
		// 定位置の字どうし（2 つの字や行が重なる不具合）= 小さい方の字の箱の 3 割より多く重なる組（同じ字の二重描き = 影や輪郭は数えない）
		for (int32 i = 0; i < Fx.Num(); ++i)
		{
			if (!Fx[i].bText) { continue; }
			for (int32 j = i + 1; j < Fx.Num(); ++j)
			{
				if (!Fx[j].bText || (Fx[i].Nm == Fx[j].Nm && FVector2f::Distance(Fx[i].B.Min, Fx[j].B.Min) < 24.f)) { continue; }   // 🔴 直し 2: 同じ字の写し（妨害の色ずれ 8 px・影）は数えない
				const float Ar = Ov(Fx[i].B, Fx[j].B), Sm = FMath::Min(Fx[i].B.GetArea(), Fx[j].B.GetArea());
				if (Sm <= 1.f || Ar < 0.3f * Sm) { continue; }
				++NTT;
				if (Rows.Num() < 9) { Rows.Add(FString::Printf(TEXT("定位置の字どうし %s (%.0f, %.0f) × %s (%.0f, %.0f)・重なり %.0f %%"), *Fx[i].Nm, Fx[i].B.Min.X, Fx[i].B.Min.Y, *Fx[j].Nm, Fx[j].B.Min.X, Fx[j].B.Min.Y, 100.f * Ar / Sm)); }
			}
		}
		static float LayLogT = -99.f, LaySumT = -99.f;
		static int32 LayFrHit = 0, LayFrAll = 0, LayPrev = 0, LayTT = 0;
		const float Tn = GetWorld()->GetRealTimeSeconds();
		if (Tn < LaySumT - 1.f) { LayLogT = LaySumT = -99.f; LayFrHit = LayFrAll = LayTT = 0; LayPrev = 0; }   // 世界が替わった（時計が 0 から）
		++LayFrAll; LayFrHit += NPair > 0 ? 1 : 0; LayTT += NTT > 0 ? 1 : 0;
		if (NPair > 0 && LayPrev == 0) { XGearCCCfg::NoteHudLayerHit(); }   // 重なりの始まり
		LayPrev = NPair;
		if ((NPair > 0 || NTT > 0) && Tn - LayLogT >= 1.f)
		{
			LayLogT = Tn;
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-LAYER] 重なり 世界の印 × 定位置 %d 組・定位置の字どうし %d 組（世界の印 %d・定位置 %d）｜ 世界の印の層 = %s（xgear.CCHudWorldUnder %d）"),
			       NPair, NTT, Wl.Num(), Fx.Num(), GXGearCCHudWorldUnder != 0 ? TEXT("板の下（別の一覧を先に描く）") : TEXT("板の上（前 = 同じ一覧の後ろ）"), GXGearCCHudWorldUnder);
			for (const FString& R : Rows) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-LAYER]   %s"), *R); }
		}
		if (Tn - LaySumT >= 10.f)
		{
			LaySumT = Tn;
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-LAYER] まとめ（10 秒）: 世界の印が定位置と重なったフレーム %d / %d・定位置の字どうしが重なったフレーム %d・重なりの始まりの数 %d（累計）・世界の印の層 %d"), LayFrHit, LayFrAll, LayTT, XGearCCCfg::HudLayerHits(), GXGearCCHudWorldUnder);
			LayFrHit = LayFrAll = LayTT = 0;
		}
	}
	if (HudW) { if (bOverlay && !bLookOverlayList) { HudW->ClearList(); } else { HudW->SetWorld(MoveTemp(HudListWorld)); HudW->SetList(MoveTemp(HudList)); HudW->SetTop(MoveTemp(HudListTop)); HudW->SetStore(MoveTemp(HudListStore)); } }   // 🔴 HUD4c 4: 世界に付く印の層（いちばん下）   // 🔴 HUD4 段 B: 上の層も渡す
	HudList.Reset();
	if (GetWorld() && GetWorld()->GetTimeSeconds() - LookUmgLogT >= 10.f)
	{
		LookUmgLogT = GetWorld()->GetTimeSeconds();
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] UMG: 板 %d・字 %d・線 %d（+ 地図の道の折れ線）｜ 材の動的インスタンス %d・UI 用の材 %s ｜ 上に重なる画面 %s"), NP, NT, NL,
		       HudW ? HudW->NumMids() : 0, (HudW && HudW->HasPlateMat()) ? TEXT("在る") : TEXT("まだ / 無い"),
		       bLookOverlayList ? TEXT("在る = ガラスの板の一覧で描いた（ロール選択・リザルト）") : (bOverlay ? TEXT("在る = 空にした") : TEXT("無い")));
	}
}

void AXGearCCHUD::LookTextAt(float X, float Y, const FString& S, const FLinearColor& Col, float Scale, int32 Align)
{
	LText(Canvas, XGearCCCfg::HudFont(), X, Y, S, Col, Scale, Align);
}
// 🔴 p228: 名札の字 = 細い書体（XGearCCCfg::HudFontLight）・名札だけの大きさ（xgear.CCHudNamePx × 画面の高さ ÷ 1080）。中央ぞろえ・Y = 字の上端
float AXGearCCHUD::LookNamePx() const
{
	if (GXGearCCHudNamePx <= 0.f) { return 0.f; }
	return FMath::Max(GXGearCCHudNamePx, 9.f) * (Canvas ? float(Canvas->ClipY) : 1080.f) / 1080.f;
}
void AXGearCCHUD::LookNameAt(float X, float Y, const FString& S, const FLinearColor& Col)
{
	const float Px = FMath::Max(LookNamePx(), 9.f);
	if (GL)
	{
		FXGearCCHudText Tn;
		Tn.Pos = FVector2f(X, Y); Tn.S = S; Tn.Px = Px; Tn.Col = Col; Tn.Align = 1; Tn.Face = 1; Tn.bName = true;
		GL->Texts.Add(Tn);
		return;
	}
	if (!Canvas) { return; }
	FCanvasTextItem It(FVector2D(X, Y), FText::FromString(S), XGearCCCfg::HudFontLight(), Col);
	It.bCentreX = true;
	It.Scale = FVector2D(Px / KPx, Px / KPx);
	It.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.8f));
	Canvas->DrawItem(It);
}
// P1 VFX 手触り（docs/78 §5z-9 ②・docs/93 §5）: 当てた数字。出る動き = 0.12 秒で大きい姿から定位置の大きさへ（減速）・連射は足し上げ・
//   最後の 0.14 秒で縮みながら上へ消える（加速）。大事な変化を透明度だけで見せない = 大きさと位置も動く。書体 = 大きな数字（Kanit）
bool AXGearCCHUD::LookHitNum(AXGearCCPawn* Me, float X, float Y, float H, bool bPlate)
{
	const int32 Nm = Me ? XGearCCFeel::NumMode(GetWorld()) : 0;
	if (Nm == 0 || !Me || Me->HitNumT <= 0.f) { return false; }
	const float PopSec = (Nm == 2) ? 0.08f : 0.12f, OutSec = (Nm == 2) ? 0.05f : 0.14f;
	const float Up = FMath::Clamp(Me->HitPopT / PopSec, 0.f, 1.f);
	const float Pop = FMath::Pow(1.f - Up, 3.f);                                   // 1 → 0（減速）
	const float Ou = 1.f - FMath::Clamp(Me->HitNumT / OutSec, 0.f, 1.f);
	const float Out = Ou * Ou;                                                    // 0 → 1（加速）
	const bool bBig = Me->HitLastDmg >= 100.f;                                    // 重い一撃は一回り大きく
	const float Px = H * (bBig ? 0.046f : 0.037f) * (1.f + 0.50f * Pop) * (1.f - 0.30f * Out);
	const float Yy = Y - H * 0.010f * Pop - H * 0.014f * Out;
	const FLinearColor Col(1.f, bBig ? 0.86f : 0.93f, bBig ? 0.36f : 0.50f, 1.f - Out);
	const FString S = FString::Printf(TEXT("%d"), FMath::RoundToInt(Me->HitNum));
	if (GL)
	{
		FXGearCCHudText T;
		T.Pos = FVector2f(X, Yy); T.S = S; T.Px = Px; T.Col = Col; T.Align = 0; T.Face = 3;
		GL->Texts.Add(T);
		return true;
	}
	LText(Canvas, XGearCCCfg::HudFontOfSet(XGearCCCfg::HudFontSet(), 3), X, Yy, S, Col, Px / KPx, 0);
	return true;
}
float AXGearCCHUD::LookTextW(const FString& S, float Scale) { return LTextW(Canvas, XGearCCCfg::HudFont(), S, Scale); }
float AXGearCCHUD::LookTextH(float Scale) { return LTextH(Canvas, XGearCCCfg::HudFont(), Scale); }
void AXGearCCHUD::LookTileAt(float X, float Y, float W, float H, const FLinearColor& Col, bool bPlate)
{
	if (bPlate) { LPlate(Canvas, X, Y, W, H, Col); } else { LTile(Canvas, X, Y, W, H, Col); }
}
bool AXGearCCHUD::LookIsList() const { return GL != nullptr; }
bool AXGearCCHUD::LookIsParts() const { return GL != nullptr && GP; }
// 🔴 Ric 2026-11-24（docs/94 の古い枠の撤廃・枠が要る画面は当面ガラスの板）: 導線の画面（ロール選択・リザルト）を描く一覧へ。
//    このフレームの試合の HUD の分を捨てて、上に重なる画面だけを一覧に入れる（LookFrameEnd が空にせずウィジェットへ渡す）
void AXGearCCHUD::LookOverlayBegin()
{
	if (!GL) { return; }
	HudList.Reset();
	GRectRows.Reset();   // 🔴 監査: 捨てた試合の HUD の箱も捨てる（この画面の箱だけを記録する）
	for (int32& Ix : LookWorldIdx) { Ix = -1; }
	bLookOverlayList = true;
}
// ガラスの板（見え 4 の板 = 後ろをぼかす角の丸い半透明の板 + 内側の細い光の縁）。A < 0 = 既定の濃さ・bBlur = false はぼかさない（小さい札 = 軽い）
void AXGearCCHUD::LookGlassAt(float X, float Y, float W, float H, float Rad, const FLinearColor& Edge, float A, bool bBlur, const FLinearColor& Base)
{
	LGlass(X, Y, W, H, Rad, Edge, A, bBlur, Base);
}
void AXGearCCHUD::LookLineAt(float X0, float Y0, float X1, float Y1, const FLinearColor& Col, float Th)
{
	LLine(Canvas, X0, Y0, X1, Y1, Col, Th);
}
// 🔴 Ric 2026-11-25（docs/78 §5z の 3・§5z の 4）: 導線の画面（XGearCCHUD.cpp）から = 大きな数字の書体・板の中（入れ物の箱。W ≤ 0 = 箱なし = 画素だけ）
void AXGearCCHUD::LookBigNum(bool bOn) { GBig = bOn; }
void AXGearCCHUD::LookInPlateBegin(float X, float Y, float W, float H)
{
	if (GInStack.Num() >= 8) { return; }
	GInStack.Add(TPair<int32, FString>(GInPlate, GInCont));
	GInPlate = 1;
	if (W > 0.f && H > 0.f) { GInCont = FString::Printf(TEXT("C%d"), ++GContN); RectLog(*GInCont, TEXT("cont"), X, Y, W, H); }
}
void AXGearCCHUD::LookInPlateEnd()
{
	if (GInStack.Num() == 0) { return; }
	const TPair<int32, FString> P = GInStack.Pop();
	GInPlate = P.Key; GInCont = P.Value;
}

// ════ 上中央: 点（大きく・チームの色）・時計・点の棒・拠点の札 3 つ・終盤まで ════
void AXGearCCHUD::DrawLookTop(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team, Theirs = 1 - Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine), CT = XGearCCCfg::TeamColor(Theirs, Mine);
	const float Pw = W * 0.34f, Ph = H * 0.128f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.008f;
	if (XGearCCCfg::Hud4Live()) { DrawH4Top(Me, G); DrawH4Band(Me, G); DrawH4KillNotice(Me, G); DrawH4Small(Me, G); DrawH4FullMap(Me, G); }   // 🔴 HUD4: 得点の紋・コアの印・制圧の棒・右上のストア / 🔴 HUD4b 段 G1: 出来事の帯
	else if (XGearCCCfg::Hud3Live()) { DrawH3Top(Me, G); }   // 🔴 tune6 段 4b: HUD3 = 得点の板・コアの印・制圧の棒
	else if (G5) { DrawRefTop(Me, G); }     // 🔴 β P2（§5v + お手本の配置）: 得点の帯・拠点の印・コアの制圧の棒
	else if (G4) { DrawGlassTop(Me, G); }   // 🔴 β P2（§5u）: ガラスの見え（板 1 枚・点・時計・拠点の印と輪・相の印）
	else if (GP) { DrawPartsTop(Me, G); }   // 🔴 β P2: 部品の見え（帯・時計・拠点の札・終盤まで）
	else {
	LPlate(Canvas, Px, Py, Pw, Ph, Panel, EdgeLit, 0.16f);
	// 1 行目: 点 — 時計 — 点
	const float Rem = (G->MatchStartTime >= 0.f) ? G->Remaining() : G->MatchLengthSec;
	const bool bEndg = G->Phase == EXGearCCPhase::Endgame, bOver = G->Phase == EXGearCCPhase::Overtime;
	const FLinearColor ClockC = bOver ? Hot : (bEndg ? Amber : FLinearColor::White);
	const float Y1 = Py + H * 0.004f;
	LText(Canvas, F, W * 0.5f, Y1 + H * 0.008f, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, Sb * 2.4f, 1);   // p183: 時計を補足の字（1.05）の 2 倍以上に（批評役 6 ラウンド目・点検 1）
	LText(Canvas, F, W * 0.5f - W * 0.050f, Y1, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Mine))), Lift(CM, 0.35f), Sb * 2.7f, 2);
	LText(Canvas, F, W * 0.5f + W * 0.050f, Y1, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Theirs))), Lift(CT, 0.35f), Sb * 2.7f, 0);
	LText(Canvas, F, Px + W * 0.010f, Y1 + H * 0.014f, TEXT("味方"), Lift(CM, 0.55f), Sb * 1.05f, 0);
	LText(Canvas, F, Px + Pw - W * 0.010f, Y1 + H * 0.014f, TEXT("相手"), Lift(CT, 0.55f), Sb * 1.05f, 2);
	// 2 行目: 点の棒（勝利の点まで）
	const float Yb = Py + H * 0.058f, Bw = Pw * 0.5f - W * 0.014f, Bh = H * 0.006f;
	const float Tg = FMath::Max(1.f, G->TargetScore);
	LGauge(Canvas, Px + W * 0.010f, Yb, Bw, Bh, G->Score(Mine) / Tg, FLinearColor(CM.R, CM.G, CM.B, 0.95f));
	LGauge(Canvas, W * 0.5f + W * 0.004f, Yb, Bw, Bh, G->Score(Theirs) / Tg, FLinearColor(CT.R, CT.G, CT.B, 0.95f));
	// 3 行目: 拠点の札（サブ 1・コア・サブ 2）= 持ち主の色・進み・争奪
	auto Chip = [&](float Xc, float Wc, const FString& Name, int8 Own, int8 Cap, float Pg, bool bContest)
	{
		const float Yc = Py + H * 0.070f, Hc = H * 0.030f, X0 = Xc - Wc * 0.5f;
		const float Kc = GL ? 0.38f : 0.55f;
		const FLinearColor Base = Own == Mine ? FLinearColor(CM.R * Kc, CM.G * Kc, CM.B * Kc, GL ? 0.92f : 0.85f) : (Own == Theirs ? FLinearColor(CT.R * Kc, CT.G * Kc, CT.B * Kc, GL ? 0.92f : 0.85f) : (GL ? FLinearColor(0.09f, 0.10f, 0.13f, 0.90f) : FLinearColor(0.20f, 0.21f, 0.25f, 0.80f)));
		const FLinearColor BaseC = (GL && bContest) ? FLinearColor(0.42f, 0.30f, 0.06f, 0.88f) : Base;   // 争奪 = 札の地は琥珀（持ち主の色を混ぜない = 批評役 4 ラウンド目）
		const bool bCap = Cap >= 0 && Own != Cap && Pg > 0.f && !(GL && bContest);   // 新しい見え: 争奪の間は満ちを出さない（何の量か読めない）
		const FLinearColor Cc = bCap ? XGearCCCfg::TeamColor(Cap, Mine) : FLinearColor(0.f, 0.f, 0.f, 0.f);
		const FLinearColor Ec = bContest ? Amber : (Own == Mine ? Lift(CM, 0.5f) : (Own == Theirs ? Lift(CT, 0.5f) : EdgeLit));
		LPlate(Canvas, X0, Yc, Wc, Hc, BaseC, FLinearColor(Ec.R, Ec.G, Ec.B, 0.9f), 0.30f, -1.f, 0.f, bCap ? Pg : 0.f, FLinearColor(Cc.R * 0.8f, Cc.G * 0.8f, Cc.B * 0.8f, 0.85f));
		if (!GL && bCap) { LTile(Canvas, X0, Yc + Hc * 0.82f, Wc * FMath::Clamp(Pg, 0.f, 1.f), Hc * 0.18f, FLinearColor(Cc.R, Cc.G, Cc.B, 0.95f)); }
		FString St = Own == Mine ? TEXT("味方") : (Own == Theirs ? TEXT("相手") : TEXT("中立"));
		FLinearColor Tc = FLinearColor::White;
		if (bContest) { St = TEXT("争奪"); Tc = Amber; if (!GL) { LTile(Canvas, X0, Yc, Wc, H * 0.003f, Amber); } }
		else if (bCap) { St = FString::Printf(TEXT("%s %d%%"), Cap == Mine ? TEXT("味方") : TEXT("相手"), FMath::RoundToInt(Pg * 100.f)); }
		LText(Canvas, F, Xc, Yc + H * 0.003f, FString::Printf(TEXT("%s  %s"), *Name, *St), Tc, Sb * 1.05f, 1);
	};
	const float Cw = Pw * 0.31f;
	Chip(W * 0.5f - Cw - W * 0.004f, Cw, TEXT("サブ 1"), G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
	Chip(W * 0.5f, Cw, TEXT("コア"), G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
	Chip(W * 0.5f + Cw + W * 0.004f, Cw, TEXT("サブ 2"), G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);
	// 4 行目: 区切り（終盤まで・終盤・延長・決着）
	{
		const float ToEnd = G->EndgameAtSec - G->Elapsed();
		FString S;
		FLinearColor C(0.82f, 0.87f, 0.96f);
		if (G->Phase == EXGearCCPhase::PreMatch) { S = TEXT("出撃の準備"); }
		else if (G->Phase == EXGearCCPhase::Ended) { S = G->Winner == Mine ? TEXT("勝ち") : (G->Winner == Theirs ? TEXT("負け") : TEXT("引き分け")); C = G->Winner == Mine ? Lift(CM, 0.4f) : Hot; }
		else if (bOver) { S = GL ? TEXT("延長") : TEXT("延長 — 負けている側がコアの内部を離れると終わる"); C = Hot; }
		else if (bEndg) { S = GL ? TEXT("終盤") : TEXT("終盤 — 橋が倒れた・上からコアへ降りられる"); C = Amber; }
		else if (G->MatchStartTime >= 0.f && ToEnd > 0.f) { S = FString::Printf(TEXT("終盤まで %d:%02d"), FMath::FloorToInt(ToEnd) / 60, FMath::FloorToInt(ToEnd) % 60); if (ToEnd <= 20.f) { C = Amber; } }
		if (!S.IsEmpty() && !(GL && bLookBannerOn)) { LText(Canvas, F, W * 0.5f, Py + H * 0.101f, S, C, Sb * (GL ? 1.15f : 0.95f), 1); }   // 帯が出ている間は同じ知らせを出さない
	}
	}   // GP でない（前の見え）
	// 区切りの帯（開始・終盤・延長・決着）= 3 秒（決着は残す）
	if (LookSeenPhase != 255 && uint8(G->Phase) != LookSeenPhase)
	{
		LookBannerT = GetWorld()->GetTimeSeconds();
		LookBannerC = FLinearColor::White;
		if (G->Phase == EXGearCCPhase::Playing) { LookBanner = TEXT("試合開始 — コアの内部を取れ"); }
		else if (G->Phase == EXGearCCPhase::Endgame) { LookBanner = TEXT("終盤 — 橋が倒れる"); LookBannerC = Amber; }
		else if (G->Phase == EXGearCCPhase::Overtime) { LookBanner = TEXT("延長"); LookBannerC = Hot; }
		else if (G->Phase == EXGearCCPhase::Ended) { LookBanner = G->Winner == Mine ? TEXT("勝ち") : (G->Winner == Theirs ? TEXT("負け") : TEXT("引き分け")); LookBannerC = G->Winner == Mine ? Lift(CM, 0.6f) : (G->Winner == Theirs ? Hot : FLinearColor(0.86f, 0.90f, 0.98f, 1.f)); }   // 🔴 2026-11-25: 引き分け = 白（Ric 2026-11-24「勝ち 自分の色・負け 赤・引き分け 白」。前 = 勝ち以外は赤）
		else { LookBanner.Reset(); }
		if (!LookBanner.IsEmpty()) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 区切りの帯: %s（t=%.1f）"), *LookBanner, G->Elapsed()); }
	}
	LookSeenPhase = uint8(G->Phase);
	const float AgeLive = GetWorld()->GetTimeSeconds() - LookBannerT;
	// 🔴 HUD4i（Ric 2026-12-18・REPORT_hud4i.md §1）: 撮る口 17 が時間を止める瞬間の「合図の歳」は、ランごとに 0〜1 フレーム分ずれる（広がる輪は 10 ms で 0.83 px）
	//    → 撮る時だけ、歳を決まった値へそろえる（見た目だけ・既定 −1 = そろえない = 製品の見えは前のまま）
	const float Age = (GXGearCCShotBannerAge >= 0.f) ? GXGearCCShotBannerAge : AgeLive;
	if (GXGearCCShotBannerAge >= 0.f && !LookBanner.IsEmpty() && FMath::Abs(GXGearCCShotBannerAge - GShotBannerAgeLogged) > 1e-5f)
	{
		GShotBannerAgeLogged = GXGearCCShotBannerAge;
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 合図の歳をそろえた（撮る口・xgear.CCShotBannerAge）: 手元 %.4f 秒 → %.4f 秒（%s）"), AgeLive, GXGearCCShotBannerAge, *LookBanner);
		if (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT("banner"), FString::Printf(TEXT("合図の歳 手元 %.4f 秒 → そろえた %.4f 秒"), AgeLive, GXGearCCShotBannerAge)); }
	}
	const bool bStay = G->Phase == EXGearCCPhase::Ended;
	bLookBannerOn = !LookBanner.IsEmpty() && (Age < 3.f || bStay) && !XGearCCFlow::IsMenu();   // 2026-11-24: 画面の段では出さない（前 = リザルトだけ）
	if (bLookBannerOn)
	{
		const float A = bStay ? 1.f : FMath::Clamp(FMath::Min(Age / 0.2f, (3.f - Age) / 0.5f), 0.f, 1.f);
		if (GP && bStay)
		{
			// 🔴 Ric 2026-11-24: 決着の帯の絵は撤廃 = 当面はガラスの板（見え 4 の板）。縁 = 勝ち 自分の色・負け 赤・引き分け 白（U81〜U89 が届いたら差し替える）
			//    + 薄い全幅の暗がり（中央は覆わない = 上 3 分の 1）
			const bool bWin = G->Winner == Mine;
			LTile(Canvas, 0.f, H * 0.150f, W, H * 0.200f, FLinearColor(0.01f, 0.015f, 0.04f, 0.42f));
			float EndBottom = 0.f;
			// 🔴 2026-11-25: 勝ちか負けのときだけ帯の板（前 = Winner >= 0 で選んでいた = 引き分け〔Winner 2〕に負けの板 U73 が出ていた）。引き分け = 前のガラスの板（縁 白）
			if (G6 && (G->Winner == 0 || G->Winner == 1) && LookEndPlateAt(bWin ? 1 : 0, W * 0.5f, H * 0.250f, W * (bWin ? 0.42f : 0.36f), EndBottom))
			{
				// 🔴 見え 6（Ric 2026-11-25）: 決着の帯 = ガラスの板（勝ち = U72 光の翼 / 負け = U73 砕けた破片）。字は板の真ん中・点は板の下
				const float Sw6 = Sb * 3.3f;
				{ FInPlate Ip; LText(Canvas, F, W * 0.5f, H * 0.250f - LTextH(Canvas, F, Sw6) * 0.52f, LookBanner, Lift(LookBannerC, 0.35f), Sw6, 1); }
				{ FBigNum Bn; LText(Canvas, F, W * 0.5f, EndBottom + H * 0.006f, FString::Printf(TEXT("%d — %d"), FMath::FloorToInt(G->Score(Mine)), FMath::FloorToInt(G->Score(Theirs))), FLinearColor::White, Sb * 1.6f, 1); }
			}
			else {
			{
				// 🔴 2026-11-25: 引き分け = 白（前 = Winner < 0 で見ていた = 引き分け〔Winner 2〕は赤だった）
				const FLinearColor Ec = bWin ? Lift(CM, 0.30f) : ((G->Winner == 0 || G->Winner == 1) ? Hot : FLinearColor(0.86f, 0.90f, 0.98f, 1.f));
				const float Bw = W * 0.30f, Bh = H * 0.165f;
				if (G4) { LGlass(W * 0.5f - Bw * 0.5f, H * 0.1755f, Bw, Bh, H * 0.016f, FLinearColor(Ec.R, Ec.G, Ec.B, 0.85f)); }
				else { LPlate(Canvas, W * 0.5f - Bw * 0.5f, H * 0.1755f, Bw, Bh, Panel, FLinearColor(Ec.R, Ec.G, Ec.B, 0.85f), 0.16f); }
			}
			{ FInPlate Ip; LText(Canvas, F, W * 0.5f, H * 0.192f, LookBanner, Lift(LookBannerC, 0.35f), Sb * 4.4f, 1); }
			{ FInPlate Ip; FBigNum Bn; LText(Canvas, F, W * 0.5f, H * 0.296f, FString::Printf(TEXT("%d — %d"), FMath::FloorToInt(G->Score(Mine)), FMath::FloorToInt(G->Score(Theirs))), FLinearColor::White, Sb * 1.6f, 1); }
			}   // 見え 6 でない / 引き分け = 前のガラスの板
		}
		else if (G5)
		{
			// 🔴 β P2（§5v-3）: 開始・終盤・延長 = 字を出さず「印 + 広がる輪」の動き（帯の歳で動く・3 秒）。開始 = コアの印（目指す所）/ 終盤 = 砂時計（琥珀）/ 延長 = 砂時計（赤）。
			//    記録の行（[CC-HUD] 区切りの帯）は前の字のまま
			const bool bStart = G->Phase == EXGearCCPhase::Playing;
			const FLinearColor Bc = Lift(LookBannerC, 0.10f);
			const float Cx = W * 0.5f, Cy = H * 0.255f, Is = H * 0.060f;
			const float Pop = 1.f + 0.30f * FMath::Clamp(1.f - Age / 0.30f, 0.f, 1.f);   // 出た瞬間に少し大きく → 落ち着く
			LGlass(Cx - Is * 0.85f, Cy - Is * 0.85f, Is * 1.70f, Is * 1.70f, Is * 0.85f, FLinearColor(Bc.R, Bc.G, Bc.B, 0.55f * A), GlassA() * A, A > 0.5f);   // 丸いガラス（角の半径 = 半分）
			for (int32 k = 0; k < 2; ++k)
			{
				const float Ph5 = FMath::Fmod(Age * 0.80f + float(k) * 0.5f, 1.f);   // 広がる輪 2 本（1.25 秒で 1 周）
				LArc(Cx, Cy, Is * (0.80f + Ph5 * 1.60f), 1.f, FLinearColor(Bc.R, Bc.G, Bc.B, A * (1.f - Ph5) * 0.85f), 2.5f);
			}
			if (bStart && HasPart(TEXT("U62"))) { LIcon(Cx, Cy, Is * Pop, TEXT("U62"), FLinearColor(0.92f, 0.94f, 1.f, 1.f), 0.85f, 1.25f, 0.f, false, A, 0.6f); }
			else { GlyphHourglass(Cx, Cy, Is * 0.38f * Pop, FLinearColor(Bc.R, Bc.G, Bc.B, A), 3.f); }
		}
		else if (G4)
		{
			// 🔴 β P2（§5u-1・§5u-3）: 開始・終盤・延長 = ガラスの板 + 1 語（「— 説明」は落とす）+ 相の印（砂時計）。記録の行（[CC-HUD] 区切りの帯）は前の字のまま
			FString Wd = LookBanner;
			const int32 Ix = Wd.Find(TEXT(" — "));
			if (Ix != INDEX_NONE) { Wd = Wd.Left(Ix); }
			const bool bGly = G->Phase == EXGearCCPhase::Endgame || G->Phase == EXGearCCPhase::Overtime;
			const float Sc = Sb * 2.2f, Tw = LTextW(Canvas, F, Wd, Sc), Th2 = LTextH(Canvas, F, Sc);
			const float Gr = H * 0.016f, Gw = bGly ? Gr * 2.f + W * 0.008f : 0.f;
			const float Bh = H * 0.068f, Bw = Tw + Gw + H * 0.070f, Bx = W * 0.5f - Bw * 0.5f, By = H * 0.200f;
			const FLinearColor Bc = Lift(LookBannerC, 0.15f);
			LGlass(Bx, By, Bw, Bh, H * 0.012f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.60f * A), GlassA() * A, A > 0.5f);
			const float X0 = W * 0.5f - (Gw + Tw) * 0.5f;
			if (bGly) { GlyphHourglass(X0 + Gr, By + Bh * 0.5f, Gr, FLinearColor(Bc.R, Bc.G, Bc.B, A), 2.5f); }
			LText(Canvas, F, X0 + Gw, By + Bh * 0.5f - Th2 * 0.5f, Wd, FLinearColor(Bc.R, Bc.G, Bc.B, A), Sc, 0);
		}
		else if (GP)
		{
			// 🔴 β P2: 開始・終盤・延長の帯（見え 3）= 字の幅に合わせた板（全幅の帯をやめた・中央の上を細く）。🔴 Ric 2026-11-24: 警告の帯の絵は撤廃 = 縁の光る板だけ
			const float Sc = Sb * 2.4f, Tw = LTextW(Canvas, F, LookBanner, Sc);
			const float Bh = H * 0.090f, Bw = FMath::Max(W * 0.30f, Tw + Bh * 2.4f), Bx = W * 0.5f - Bw * 0.5f, By = H * 0.212f;
			LPlate(Canvas, Bx + Bh * 0.35f, By + Bh * 0.22f, Bw - Bh * 0.70f, Bh * 0.56f, FLinearColor(0.01f, 0.02f, 0.05f, 0.72f * A), FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.85f * A), 0.16f);
			LText(Canvas, F, W * 0.5f, By + Bh * 0.5f - LTextH(Canvas, F, Sc) * 0.5f, LookBanner, FLinearColor(Lift(LookBannerC, 0.15f).R, Lift(LookBannerC, 0.15f).G, Lift(LookBannerC, 0.15f).B, A), Sc, 1);
		}
		else if (GL && bStay)
		{
			// 決着 = 開始や終盤の帯より重く（高さ 2 倍・字 1.6 倍・チームの色の面）
			LTile(Canvas, 0.f, H * 0.170f, W, H * 0.160f, FLinearColor(LookBannerC.R * 0.10f, LookBannerC.G * 0.10f, LookBannerC.B * 0.12f, 0.78f));
			LTile(Canvas, 0.f, H * 0.170f, W, H * 0.006f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.95f));
			LTile(Canvas, 0.f, H * 0.324f, W, H * 0.006f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.95f));
			LText(Canvas, F, W * 0.5f, H * 0.186f, LookBanner, Lift(LookBannerC, 0.35f), Sb * 4.4f, 1);
			LText(Canvas, F, W * 0.5f, H * 0.282f, FString::Printf(TEXT("%d — %d"), FMath::FloorToInt(G->Score(Mine)), FMath::FloorToInt(G->Score(Theirs))), FLinearColor::White, Sb * 1.6f, 1);
		}
		else
		{
		LTile(Canvas, 0.f, H * 0.205f, W, H * 0.085f, FLinearColor(0.01f, 0.02f, 0.04f, (GL ? 0.70f : 0.50f) * A));
		LTile(Canvas, 0.f, H * 0.205f, W, H * 0.004f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.9f * A));
		if (GL) { LTile(Canvas, 0.f, H * 0.286f, W, H * 0.002f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.45f * A)); }
		LText(Canvas, F, W * 0.5f, H * 0.218f, LookBanner, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, A), Sb * 2.7f, 1);
		}
	}
}

// 中央上の知らせの行（下地つき）。🔴 docs/92 §3: 同じ知らせは 1 か所 = 区切りの帯が出ている間は出さない（新しい見え）
void AXGearCCHUD::DrawLookEvent(const FString& S, float Alpha)
{
	if (GL && bLookBannerOn) { return; }
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f), Sc = Sb * 1.35f;
	const float Tw = LTextW(Canvas, F, S, Sc), Th = LTextH(Canvas, F, Sc);
	const float Ye = GP ? H * 0.222f : H * 0.146f;   // 🔴 β P2: 部品の見えは上の塊が 0.20 まで下りる = 知らせはその下
	{ LPlate(Canvas, W * 0.5f - Tw * 0.5f - W * 0.010f, Ye, Tw + W * 0.020f, Th + H * 0.010f, FLinearColor(0.02f, 0.03f, 0.06f, 0.60f * Alpha), FLinearColor(1.f, 0.92f, 0.6f, 0.8f * Alpha), 0.30f); }
	LText(Canvas, F, W * 0.5f, Ye + H * 0.004f, S, FLinearColor(1.f, 0.92f, 0.6f, Alpha), Sc, 1);
}

// ════ 左上 = 味方 3 機 / 左下 = 自機 / 下中央 = スキル 3 枠 / 状態（残り秒）/ 倒された時 ════
void AXGearCCHUD::DrawLookSelf(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	if (GP) { DrawPartsSelf(Me, G); return; }   // 🔴 β P2: 部品の見え（味方・自機・スキル U51 + 絵・状態 U41〜U45）
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	const float Now = G->Now(), Rt = GetWorld()->GetTimeSeconds(), Dt = GetWorld()->GetDeltaSeconds();
	const bool b2 = GL != nullptr;
	auto HpCol = [](float K) { return K > 0.5f ? FLinearColor(0.45f, 0.88f, 0.55f, 0.95f) : (K > 0.25f ? FLinearColor(1.f, 0.78f, 0.28f, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f)); };
	// ---- 左上: 味方 3 機（役の印・名前・太い HP の棒）----
	{
		const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine);
		TArray<AXGearCCPawn*> Al;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(MyTs && MyTs->Decoys.Contains(*It)) && It->MaxHP > 0.f) { Al.Add(*It); } }
		Al.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.NameTag < B.NameTag; });
		const float Pitch = b2 ? 0.056f : 0.052f;
		if (Al.Num() > 0) { LPlate(Canvas, W * 0.008f, H * 0.020f, W * (b2 ? 0.185f : 0.165f), H * (0.014f + Pitch * float(Al.Num())), Panel, EdgeLit, 0.10f); }
		for (int32 i = 0; i < Al.Num(); ++i)
		{
			const AXGearCCPawn* A = Al[i];
			int32 Hp = -1;
			if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
			const float X0 = W * 0.014f, Y0 = H * (0.028f + Pitch * float(i));
			const int32 Ri = FMath::Clamp(int32(A->RoleIdx), 0, RoleCount() - 1);
			const FLinearColor Nc = A->bDead ? FLinearColor(0.6f, 0.6f, 0.65f) : FLinearColor::White;
			float Xn = X0;
			if (b2)
			{
				// 役の印 = 小さい切り子の板 + 1 字
				const float Bs = H * 0.040f;
				LPlate(Canvas, X0, Y0 + H * 0.002f, Bs, Bs, FLinearColor(CM.R * 0.35f, CM.G * 0.35f, CM.B * 0.35f, A->bDead ? 0.4f : 0.85f), FLinearColor(CM.R, CM.G, CM.B, 0.9f), 0.28f);
				LText(Canvas, F, X0 + Bs * 0.5f, Y0 + H * 0.007f, LookRoleGlyph(Ri), Nc, Sb * 1.25f, 1);
				Xn = X0 + Bs + W * 0.006f;
				LText(Canvas, F, Xn, Y0, FString::Printf(TEXT("%s  %s"), Roles[Ri].Name, *A->NameTag), Nc, Sb * 1.0f);
			}
			else { LText(Canvas, F, X0, Y0, FString::Printf(TEXT("%s %s  %s"), LookRoleGlyph(Ri), Roles[Ri].Name, *A->NameTag), Nc, Sb * 1.0f); }
			if (A->bDead) { LText(Canvas, F, Xn, Y0 + H * 0.024f, TEXT("撃破 — 復帰を待っている"), Hot, Sb * 0.9f); }
			else
			{
				const float K = Hp >= 0 ? float(Hp) / FMath::Max(1.f, A->MaxHP) : 0.f;
				LGauge(Canvas, Xn, Y0 + H * 0.029f, W * (b2 ? 0.185f : 0.150f) - (Xn - X0) - W * 0.012f, H * (b2 ? 0.012f : 0.009f), K, K > 0.25f ? FLinearColor(CM.R, CM.G, CM.B, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f));
			}
		}
	}
	// ---- 左下: 自機（役・名前・HP の数と棒 + 残像・EN か役の計器・ブースト = 全部 棒）----
	{
		const float X0 = W * 0.014f, Y0 = H * (b2 ? 0.818f : 0.842f);
		const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
		LPlate(Canvas, W * 0.008f, Y0 - H * 0.008f, W * 0.205f, H * (b2 ? 0.176f : 0.150f), Panel, FLinearColor(CM.R, CM.G, CM.B, 0.8f), 0.12f);
		LText(Canvas, F, X0, Y0, FString::Printf(TEXT("%s %s  %s"), LookRoleGlyph(Ri), Roles[Ri].Name, *Me->NameTag), Lift(CM, 0.5f), Sb * 1.1f);
		if (Me->bDead)
		{
			if (!b2) { LText(Canvas, F, X0, Y0 + H * 0.040f, TEXT("撃破された"), Hot, Sb * 1.5f); }   // 新しい見え = 中央下の板 1 か所だけ（docs/92 §3）
			LookHpGhost = 0.f;
		}
		else
		{
			const float K = Me->HP / FMath::Max(1.f, Me->MaxHP);
			LookHpGhost = (K >= LookHpGhost) ? K : FMath::Max(K, LookHpGhost - Dt * 0.6f);   // 残像 = 減った分が 0.5 秒ほどで追う
			const float Wn = LText(Canvas, F, X0, Y0 + H * 0.030f, FString::Printf(TEXT("%d"), FMath::CeilToInt(Me->HP)), K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f), Sb * 2.0f);
			LText(Canvas, F, X0 + Wn + W * 0.005f, Y0 + H * 0.046f, FString::Printf(TEXT("/ %d  HP"), FMath::RoundToInt(Me->MaxHP)), FLinearColor(0.8f, 0.85f, 0.92f), Sb * 1.0f);
			LGauge(Canvas, X0, Y0 + H * 0.080f, W * 0.192f, H * 0.016f, K, HpCol(K), LookHpGhost);
			if (b2 && K < 0.25f)
			{
				// 危険（docs/92 §2）: 画面の下の縁に赤い帯・1 秒に 2 回の明滅
				const float Pu = 0.35f + 0.30f * (0.5f + 0.5f * FMath::Sin(Rt * 12.57f));
				LTile(Canvas, 0.f, H * 0.992f, W, H * 0.008f, FLinearColor(1.f, 0.30f, 0.25f, Pu));
				LTile(Canvas, 0.f, 0.f, W, H * 0.006f, FLinearColor(1.f, 0.30f, 0.25f, Pu * 0.8f));
			}
			const int32 Meter = Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN));
			const float MeterK = Me->RoleIdx == 1 ? float(Meter) / 2.f : float(Meter) / 100.f;
			const TCHAR* MeterName = Me->RoleIdx == 1 ? TEXT("壁") : (Me->RoleIdx == 3 ? TEXT("飛行") : TEXT("EN"));
			if (b2)
			{
				// 計器 2 本 = 名前（左）・棒（中）・数（右）
				const float Lw = W * 0.046f, Gw = W * 0.112f, Xg = X0 + Lw, Xr = X0 + W * 0.192f;
				LText(Canvas, F, X0, Y0 + H * 0.102f, MeterName, FLinearColor(0.8f, 0.9f, 1.f), Sb * 0.95f);
				LGauge(Canvas, Xg, Y0 + H * 0.108f, Gw, H * 0.010f, MeterK, FLinearColor(0.45f, 0.75f, 1.f, 0.95f));
				LText(Canvas, F, Xr, Y0 + H * 0.102f, FString::Printf(TEXT("%d"), Meter), FLinearColor(0.9f, 0.95f, 1.f), Sb * 0.95f, 2);
				if (Me->Move && Me->Move->HasBoost())
				{
					const bool bLow = Me->Move->BoostMeter < Me->Move->BoostMinStart || Me->Move->bBoostLock;
					LText(Canvas, F, X0, Y0 + H * 0.131f, TEXT("ブースト"), bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), Sb * 0.95f);
					LGauge(Canvas, Xg, Y0 + H * 0.137f, Gw, H * 0.010f, Me->Move->BoostMeter, bLow ? FLinearColor(0.55f, 0.58f, 0.64f, 0.9f) : (Me->Move->bBoosting ? FLinearColor(1.f, 1.f, 1.f, 0.98f) : FLinearColor(0.80f, 0.86f, 1.0f, 0.92f)));
					LLine(Canvas, Xg + Gw * Me->Move->BoostMinStart, Y0 + H * 0.135f, Xg + Gw * Me->Move->BoostMinStart, Y0 + H * 0.149f, FLinearColor(0.f, 0.f, 0.f, 0.9f), 1.5f);   // 点火に要る量の印
					LText(Canvas, F, Xr, Y0 + H * 0.131f, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Me->Move->BoostMeter * 100.f)), FLinearColor(0.9f, 0.95f, 1.f), Sb * 0.95f, 2);
				}
			}
			else
			{
				LGauge(Canvas, X0, Y0 + H * 0.104f, W * 0.192f, H * 0.007f, MeterK, FLinearColor(0.45f, 0.75f, 1.f, 0.95f));
				LText(Canvas, F, X0, Y0 + H * 0.115f, FString::Printf(TEXT("%s %d"), Me->RoleIdx == 1 ? TEXT("壁の残り") : MeterName, Meter), FLinearColor(0.8f, 0.9f, 1.f), Sb * 0.95f);
			}
		}
	}
	// ---- 下中央: スキル 3 枠（キーの印・スキルの印・再使用の満ち・使えるときの光・使えない理由）----
	{
		static const TCHAR* Keys[3] = { TEXT("Q"), TEXT("E"), TEXT("F") };
		const float Bw = W * (b2 ? 0.132f : 0.108f), Bh = H * (b2 ? 0.078f : 0.064f), Gap = W * 0.006f, Tot = 3.f * Bw + 2.f * Gap;
		const float X0 = W * 0.5f - Tot * 0.5f, Y0 = H * (b2 ? 0.908f : 0.918f);
		if (!b2 && Me->Move && Me->Move->HasBoost() && !Me->bDead)
		{
			const float BY = H * 0.900f, BH = H * 0.008f;
			const bool bLow = Me->Move->BoostMeter < Me->Move->BoostMinStart || Me->Move->bBoostLock;
			LGauge(Canvas, X0, BY, Tot, BH, Me->Move->BoostMeter, bLow ? FLinearColor(0.55f, 0.58f, 0.64f, 0.9f) : (Me->Move->bBoosting ? FLinearColor(1.f, 1.f, 1.f, 0.98f) : FLinearColor(0.80f, 0.86f, 1.0f, 0.92f)));
			LLine(Canvas, X0 + Tot * Me->Move->BoostMinStart, BY - 2.f, X0 + Tot * Me->Move->BoostMinStart, BY + BH + 2.f, FLinearColor(0.f, 0.f, 0.f, 0.8f), 1.f);
			LText(Canvas, F, X0 - W * 0.006f, BY - H * 0.008f, FString::Printf(TEXT("ブースト %d%%"), FMath::RoundToInt(Me->Move->BoostMeter * 100.f)), bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), Sb * 0.95f, 2);
		}
		for (int32 k = 0; k < 3; ++k)
		{
			const float Xk = X0 + float(k) * (Bw + Gap);
			const bool bUltReady = (k == 2 && Me->NetSkill.Ult >= 100);
			FString Why;
			bool bReady = false;
			float CdK = 0.f;   // 再使用の満ち（0 = 始まったばかり → 1 = 明ける）
			if (Me->bDead) { Why = b2 ? TEXT("") : TEXT("撃破"); }
			else if (Me->StatusBits & 4) { Why = TEXT("封印"); }
			else if (Me->StatusBits & 1) { Why = TEXT("麻痺"); }
			else if (k == 2) { bReady = bUltReady; CdK = float(Me->NetSkill.Ult) / 100.f; Why = bUltReady ? FString(TEXT("使える")) : FString::Printf(TEXT("%d%%"), int32(Me->NetSkill.Ult)); }
			else if (Me->RoleIdx == 1 && k == 0) { bReady = Me->NetSkill.Charges > 0; Why = FString::Printf(TEXT("残り %d 回"), int32(Me->NetSkill.Charges)); }
			else
			{
				const float RemS = (k == 0 && Me->RoleIdx == 0) ? (Me->Move ? Me->Move->DashCdT : 0.f) : ((k == 0 ? Me->NetSkill.ReadyQ : Me->NetSkill.ReadyE) - Now);
				if (RemS > LookCdPrev[k] + 0.5f) { LookCdTotal[k] = RemS; }   // 再使用が始まった = 全体の長さを控える（手元で数える・配られた値は残りだけ）
				LookCdPrev[k] = RemS;
				if (RemS > 0.05f) { Why = FString::Printf(TEXT("%.1f 秒"), RemS); CdK = LookCdTotal[k] > 0.1f ? FMath::Clamp(1.f - RemS / LookCdTotal[k], 0.f, 1.f) : 0.f; }
				else { bReady = true; Why = TEXT("使える"); }
			}
			if (bReady && !bLookPrevReady[k]) { LookReadyT[k] = Rt; }
			bLookPrevReady[k] = bReady;
			if (b2)
			{
				// 板: 使える = 明るい縁 + 使えるようになった瞬間に光が 1 回走る（0.35 秒）/ 奥の手が使える = 金 + 虹の走り（0.9 秒ごと）/ 再使用の間 = 暗い板に満ちる
				float Sweep = -1.f, Rainbow = 0.f;
				if (bUltReady) { Sweep = FMath::Fmod(Rt, 1.8f) / 1.8f * 1.6f - 0.3f; Rainbow = 1.f; }   // 1.8 秒ごとにゆっくり 1 本（docs/92 §2 の表は 0.9 秒 → 落ち着かないので倍へ）
				else if (bReady && Rt - LookReadyT[k] < 0.35f) { Sweep = (Rt - LookReadyT[k]) / 0.35f * 1.4f - 0.2f; }
				const FLinearColor Tint = bUltReady ? FLinearColor(0.20f, 0.155f, 0.03f, 0.90f) : (bReady ? FLinearColor(0.025f, 0.045f, 0.085f, 0.86f) : FLinearColor(0.012f, 0.02f, 0.04f, 0.80f));
				const FLinearColor Edge = bUltReady ? FLinearColor(1.f, 0.9f, 0.4f, 1.f) : (bReady ? FLinearColor(0.85f, 0.94f, 1.f, 0.95f) : FLinearColor(0.5f, 0.55f, 0.62f, 0.35f));
				LPlate(Canvas, Xk, Y0, Bw, Bh, Tint, Edge, 0.20f, Sweep, Rainbow, (!bReady && CdK > 0.f) ? CdK : 0.f, k == 2 ? FLinearColor(0.55f, 0.46f, 0.14f, 0.55f) : FLinearColor(0.20f, 0.30f, 0.42f, 0.55f));
				// スキルの印（線の幾何）
				const FLinearColor Ic = bUltReady ? FLinearColor(1.f, 0.92f, 0.5f) : (bReady ? FLinearColor(0.92f, 0.97f, 1.f) : FLinearColor(0.55f, 0.6f, 0.68f));
				SkillGlyph(Canvas, FMath::Clamp(int32(Me->RoleIdx), 0, 4), k, Xk + Bw * 0.17f, Y0 + Bh * 0.58f, Bh * 0.26f, Ic, H / 450.f);
				// キーの印（左上の小さい板）
				const float Kw = Bh * 0.36f;
				LPlate(Canvas, Xk + Bw * 0.015f, Y0 + Bh * 0.05f, Kw, Kw, bReady ? FLinearColor(0.88f, 0.93f, 1.f, 0.95f) : FLinearColor(0.30f, 0.32f, 0.38f, 0.85f), FLinearColor(1.f, 1.f, 1.f, 0.f), 0.30f);
				LText(Canvas, F, Xk + Bw * 0.015f + Kw * 0.5f, Y0 + Bh * 0.045f, Keys[k], bReady ? FLinearColor(0.03f, 0.04f, 0.07f) : FLinearColor(0.80f, 0.83f, 0.9f), Sb * 1.1f, 1);
				LText(Canvas, F, Xk + Bw * 0.34f, Y0 + Bh * 0.10f, XGearCCFlow::RoleSkillW(GetWorld(), Me->RoleIdx, k), bReady ? FLinearColor::White : FLinearColor(0.75f, 0.78f, 0.85f), Sb * 0.9f);
				LText(Canvas, F, Xk + Bw * 0.34f, Y0 + Bh * 0.46f, (k == 2 && !bUltReady && !Why.IsEmpty() && !(Me->StatusBits & 5)) ? FString::Printf(TEXT("奥の手 %s"), *Why) : Why, bUltReady ? FLinearColor(1.f, 0.9f, 0.4f) : (bReady ? FLinearColor(0.6f, 0.95f, 0.7f) : FLinearColor(0.95f, 0.97f, 1.f)), Sb * ((bReady || k == 2) ? 1.15f : 1.4f));
			}
			else
			{
				LTile(Canvas, Xk, Y0, Bw, Bh, bUltReady ? FLinearColor(0.34f, 0.28f, 0.08f, 0.80f) : (bReady ? FLinearColor(0.05f, 0.07f, 0.11f, 0.68f) : FLinearColor(0.03f, 0.04f, 0.06f, 0.50f)));
				if (bReady) { LTile(Canvas, Xk, Y0, Bw, H * 0.004f, bUltReady ? FLinearColor(1.f, 0.9f, 0.4f, 0.95f) : FLinearColor(0.85f, 0.92f, 1.f, 0.9f)); }
				if (k == 2 && !bUltReady) { LTile(Canvas, Xk, Y0 + Bh - H * 0.004f, Bw * FMath::Clamp(float(Me->NetSkill.Ult) / 100.f, 0.f, 1.f), H * 0.004f, FLinearColor(1.f, 0.9f, 0.4f, 0.8f)); }
				const float Kw = Bh * 0.42f;
				LTile(Canvas, Xk + Bw * 0.04f, Y0 + Bh * 0.14f, Kw, Kw, bReady ? FLinearColor(0.85f, 0.9f, 1.f, 0.9f) : FLinearColor(0.35f, 0.37f, 0.42f, 0.8f));
				LText(Canvas, F, Xk + Bw * 0.04f + Kw * 0.5f, Y0 + Bh * 0.13f, Keys[k], bReady ? FLinearColor(0.03f, 0.04f, 0.07f) : FLinearColor(0.75f, 0.78f, 0.84f), Sb * 1.0f, 1);
				LText(Canvas, F, Xk + Bw * 0.04f + Kw + W * 0.005f, Y0 + Bh * 0.12f, XGearCCFlow::RoleSkillW(GetWorld(), Me->RoleIdx, k), bReady ? FLinearColor::White : FLinearColor(0.72f, 0.75f, 0.82f), Sb * 0.9f);
				LText(Canvas, F, Xk + Bw * 0.04f, Y0 + Bh * 0.58f, k == 2 && !bUltReady && !Me->bDead && !(Me->StatusBits & 5) ? FString::Printf(TEXT("奥の手 %s"), *Why) : Why,
				      bUltReady ? FLinearColor(1.f, 0.9f, 0.4f) : (bReady ? FLinearColor(0.6f, 0.95f, 0.7f) : FLinearColor(0.85f, 0.88f, 0.95f)), Sb * 0.9f);
			}
		}
	}
	// ---- 状態（名前 + 残り秒）: 新しい見え = スキルの枠の上に短い札（自機を隠さない）/ 前 = 画面の中央下に行 ----
	if (!Me->bDead && (Me->StatusBits & (15 | 128)) != 0)
	{
		auto Left = [&](float Until) { return Until - Now; };
		struct FRow { FString S; int32 Kind; };
		TArray<FRow> Rows;
		if (Me->StatusBits & 1) { const float L = Left(Me->NetSkill.StunUntil); Rows.Add({ L > 0.05f ? (b2 ? FString::Printf(TEXT("麻痺 %.1f 秒・舵が効かない"), L) : FString::Printf(TEXT("麻痺  最長 %.1f 秒（舵とブーストが止まる）"), L)) : FString(TEXT("麻痺・舵が効かない")), 0 }); }
		if (Me->StatusBits & 2) { Rows.Add({ FString(b2 ? TEXT("減速・ビームか区画の内に居る間") : TEXT("減速（ビームか区画の内に居る間）")), 1 }); }
		if (Me->StatusBits & 128) { Rows.Add({ (Me->Move && Me->Move->bStakeTouchStep) ? FString(TEXT("減速・スローフィールドの上")) : FString::Printf(TEXT("減速・あと %.1f 秒"), Me->Move ? Me->Move->StakeSlowLeftSec() : 0.f), 1 }); }   // 🔴 RI1 段 2（§14.5）
		if (Me->StatusBits & 4) { const float L = Left(Me->NetSkill.SealUntil); Rows.Add({ L > 0.05f ? (b2 ? FString::Printf(TEXT("封印 %.1f 秒・スキル不可"), L) : FString::Printf(TEXT("封印  %.1f 秒（スキルが使えない）"), L)) : FString(TEXT("封印・スキル不可")), 2 }); }
		if (Me->StatusBits & 8) { const float L = Left(Me->NetSkill.BreakUntil); Rows.Add({ L > 0.05f ? (b2 ? FString::Printf(TEXT("破甲 %.1f 秒・被ダメージ +25%%"), L) : FString::Printf(TEXT("破甲  %.1f 秒（受けるダメージ +25%%）"), L)) : FString(TEXT("破甲・被ダメージ +25%")), 3 }); }
		const float Sc = Sb * (b2 ? 1.45f : 1.25f), Th = LTextH(Canvas, F, Sc);
		if (b2)
		{
			// 横に並べる（中央寄せ）・色は状態ごと（docs/92 §2）
			float Tot = 0.f;
			TArray<float> Ws;
			for (const FRow& R : Rows) { const float Wd = LTextW(Canvas, F, R.S, Sc) + W * 0.020f; Ws.Add(Wd); Tot += Wd + W * 0.006f; }
			float X = W * 0.5f - Tot * 0.5f;
			const float Yr = H * 0.842f;
			// 画面の左右の縁に、いちばん重い状態の色の細い帯（撃たれている最中でも目の端に入る・中央は覆わない）
			if (Rows.Num() > 0)
			{
				const FLinearColor Ce = StatCol[Rows[0].Kind];
				const float Pu = 0.55f + 0.25f * FMath::Sin(Rt * 6.f);
				LTile(Canvas, 0.f, H * 0.20f, W * 0.006f, H * 0.60f, FLinearColor(Ce.R, Ce.G, Ce.B, Pu));
				LTile(Canvas, W * 0.994f, H * 0.20f, W * 0.006f, H * 0.60f, FLinearColor(Ce.R, Ce.G, Ce.B, Pu));
			}
			for (int32 i = 0; i < Rows.Num(); ++i)
			{
				const FLinearColor Cs = StatCol[Rows[i].Kind];
				LPlate(Canvas, X, Yr, Ws[i], Th + H * 0.010f, FLinearColor(Cs.R * 0.16f, Cs.G * 0.16f, Cs.B * 0.16f, 0.80f), FLinearColor(Cs.R, Cs.G, Cs.B, 0.95f), 0.30f);
				LText(Canvas, F, X + Ws[i] * 0.5f, Yr + H * 0.004f, Rows[i].S, Lift(Cs, 0.25f), Sc, 1);
				X += Ws[i] + W * 0.006f;
			}
		}
		else
		{
			for (int32 i = 0; i < Rows.Num(); ++i)
			{
				const float Tw = LTextW(Canvas, F, Rows[i].S, Sc), Yr = H * 0.615f + float(i) * (Th + H * 0.012f);
				LTile(Canvas, W * 0.5f - Tw * 0.5f - W * 0.010f, Yr - H * 0.004f, Tw + W * 0.020f, Th + H * 0.008f, FLinearColor(0.10f, 0.06f, 0.01f, 0.62f));
				LTile(Canvas, W * 0.5f - Tw * 0.5f - W * 0.010f, Yr - H * 0.004f, W * 0.003f, Th + H * 0.008f, Amber);
				LText(Canvas, F, W * 0.5f, Yr, Rows[i].S, Amber, Sc, 1);
			}
		}
		if (Rt - LookStatusLogT >= 1.f)
		{
			LookStatusLogT = Rt;
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 状態の残り（持ち主だけ）: 欄 %d ｜ 麻痺の終わりまで %.1f・封印 %.1f・破甲 %.1f 秒"), int32(Me->StatusBits), Left(Me->NetSkill.StunUntil), Left(Me->NetSkill.SealUntil), Left(Me->NetSkill.BreakUntil));
		}
	}
	// ---- 倒された時: 復帰までの秒 + 倒した相手。新しい見え = 下 3 分の 1 の板（中央を覆わない = docs/92 §3）/ 前 = 全幅の帯 ----
	if (Me->bDead && G->Phase != EXGearCCPhase::Ended)
	{
		const float RemR = Me->NetSkill.RespawnAt - Now;
		FString Killer;
		for (int32 i = G->KillFeed.Num() - 1; i >= 0; --i)
		{
			const FXGearCCKillRow& K = G->KillFeed[i];
			if (K.Victim == Me->NameTag && Now - K.Time < 20.f) { Killer = K.Killer; break; }
		}
		const FString Line2 = RemR > 0.05f ? FString::Printf(TEXT("復帰まで %.0f 秒 — 拠点から出る"), FMath::CeilToFloat(RemR)) : FString(TEXT("復帰を待っている"));
		if (b2)
		{
			const float Pw = W * 0.36f, Ph = H * 0.170f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.655f;
			LPlate(Canvas, Px, Py, Pw, Ph, FLinearColor(0.07f, 0.015f, 0.015f, 0.72f), FLinearColor(Hot.R, Hot.G, Hot.B, 0.95f), 0.14f);
			LText(Canvas, F, W * 0.5f, Py + H * 0.010f, TEXT("撃破された"), Hot, Sb * 2.4f, 1);
			LText(Canvas, F, W * 0.5f, Py + H * 0.072f, Line2, FLinearColor::White, Sb * 1.5f, 1);
			if (!Killer.IsEmpty()) { LText(Canvas, F, W * 0.5f, Py + H * 0.120f, FString::Printf(TEXT("あなたを倒した相手: %s"), *Killer), Lift(XGearCCCfg::TeamColor(1 - Mine, Mine), 0.4f), Sb * 1.15f, 1); }
		}
		else
		{
			LTile(Canvas, 0.f, H * 0.345f, W, H * 0.165f, FLinearColor(0.05f, 0.01f, 0.01f, 0.52f));
			LTile(Canvas, 0.f, H * 0.345f, W, H * 0.004f, FLinearColor(Hot.R, Hot.G, Hot.B, 0.9f));
			LText(Canvas, F, W * 0.5f, H * 0.358f, TEXT("撃破された"), Hot, Sb * 2.6f, 1);
			LText(Canvas, F, W * 0.5f, H * 0.422f, Line2, FLinearColor::White, Sb * 1.5f, 1);
			if (!Killer.IsEmpty()) { LText(Canvas, F, W * 0.5f, H * 0.468f, FString::Printf(TEXT("倒した相手: %s"), *Killer), Lift(XGearCCCfg::TeamColor(1 - Mine, Mine), 0.4f), Sb * 1.2f, 1); }
		}
		if (Rt - LookDeadLogT >= 2.f)
		{
			LookDeadLogT = Rt;
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 倒された時の帯: 復帰まで %.1f 秒（持ち主だけの計器）"), RemR);
		}
	}
}

// ════ 右下: 地図（盤面の形 = 道の線・コアの輪・サブ拠点の印・拠点・味方・見えている敵・自機の向き）════
int32 AXGearCCHUD::DrawLookMap(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	int32 NSpot = 0;
	const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	if (!B) { return 0; }
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team;
	const bool bWalk = B->WalkMin.X < B->WalkMax.X && B->WalkMin.Y < B->WalkMax.Y;
	const FVector2D Bm = bWalk ? B->WalkMin : B->BoundsMin, BM = bWalk ? B->WalkMax : B->BoundsMax, Sz = BM - Bm;
	if (Sz.X <= 1.f || Sz.Y <= 1.f) { return 0; }
	// 🔴 β P2: 部品の見え = 地図の枠 U61（八角）の穴に盤面を収める。穴 = tools/ui/xgear_ui_prep.py の測り（x 0.100〜0.900・y 0.166〜0.904）
	const bool bMapFrame = GP && !G5 && HasPart(TEXT("U61"));   // 🔴 §5v-1: 見え 5 = 枠（U61）を外す
	const bool bMapIcons = GP && (bMapFrame || G5);              // 印（コア U62・サブ U63・自機 U64）は見え 5 でも使う
	const float Fw = W * 0.170f, Fh = Fw / PartAR(TEXT("U61"), 1.f), Fx = W * 0.990f - Fw, Fy = H * 0.985f - Fh;
	const float HoleW = Fw * 0.80f, HoleH = Fh * 0.738f, Ar = float(Sz.Y / Sz.X);
	const float MwF = FMath::Min(HoleW, HoleH / FMath::Max(0.1f, Ar));
	// 見え 5 = お手本の八角（右 0.997・下 0.985・幅 0.169 W = 画素で正方形）。中の盤面 = 八角の内の 0.80
	const float Ow5 = W * 0.169f, Oh5 = Ow5, Ox5 = W * 0.997f - Ow5, Oy5 = H * 0.985f - Oh5;
	const float Mw5 = FMath::Min(Ow5 * 0.78f, Oh5 * 0.78f / FMath::Max(0.1f, Ar));
	const float Mw = G5 ? Mw5 : (bMapFrame ? MwF : W * 0.150f), Mh = Mw * Ar;
	const float Mx = G5 ? Ox5 + (Ow5 - Mw) * 0.5f : (bMapFrame ? Fx + Fw * 0.100f + (HoleW - Mw) * 0.5f : W * 0.992f - Mw);
	const float My = G5 ? Oy5 + (Oh5 - Mh) * 0.5f : (bMapFrame ? Fy + Fh * 0.166f + (HoleH - Mh) * 0.5f : H * 0.985f - Mh);
	const FLinearColor Edge(0.75f, 0.80f, 0.92f, 0.55f);
	if (GH4Live && XGearCCCfg::H4MapV() != 0 && HudW && HudW->MapReady() && HasPart(TEXT("H4MP_map_halo_b"))) { return DrawH4MapV2(Me, G); }   // 🔴 HUD4b 段 H1
	if (GH4Live)
	{
		// 🔴 HUD4: 地図の枠 = minimap_frame（八角）を八角の箱に合わせる + すりガラス。🔴 HUD4d: 中心 = v3 の内の八角の中心 (217.4, 216.4)（前 = v2 の線の箱 8〜422 × 13〜422 の中心 215, 217.5）
		const float Sm = FMath::Min(Ow5 / 414.f, Oh5 / 409.f);
		H4Part(TEXT("minimap_frame"), XGearCCHudPartsGen::H4I_minimap_frame, Ox5 + Ow5 * 0.5f - 217.4f * Sm, Oy5 + Oh5 * 0.5f - 216.4f * Sm, Sm);
	}
	else if (G6 && HasPart(TEXT("U87")))
	{
		// 🔴 見え 6（Ric 2026-11-25）: 地図 = ガラスの八角 U87（縁 2 本は絵に入っている・正方形に合わせた）。ぼかし = 八角の内の四角
		LBlurIn(TEXT("U87"), 32, Ox5, Oy5, Ow5, Oh5, XGearCCHudPartsGen::U87_BlurA, Ow5 * 0.04f);
		LPart(TEXT("U87"), 32, Ox5, Oy5, Ow5, Oh5, XGearCCHudPartsGen::U87_Box);
	}
	else if (G5)
	{
		// 🔴 §5v-1 + お手本の地図 = 八角のガラス: 後ろのぼかし（八角の内の角の丸い四角 = 八角の外へ出ない）+ 八角の暗い板（U61_Fill の穴の形 = 角の落とし 0.235）+ 細い光の縁 2 本
		LGlass(Ox5 + Ow5 * 0.12f, Oy5 + Oh5 * 0.13f, Ow5 * 0.76f, Oh5 * 0.74f, Ow5 * 0.06f, FLinearColor(0.f, 0.f, 0.f, 0.f), 0.f, true);
		if (HasPart(TEXT("U61_Fill")))
		{
			// U61_Fill の塗りの外接 = 512 の内の x 45〜467・y 79〜469 → その外接が八角の箱に重なるように絵を置く
			const float Tw = Ow5 * 512.f / 422.f, Th = Oh5 * 512.f / 390.f;
			LTex(Ox5 - Ow5 * 45.f / 422.f, Oy5 - Oh5 * 79.f / 390.f, Tw, Th, TEXT("U61_Fill"), FLinearColor(0.012f, 0.020f, 0.050f, 0.62f));
		}
		const float Cx8 = Ow5 * 0.235f, Cy8 = Oh5 * 0.255f;
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			const float In = Pass == 0 ? 0.f : H * 0.004f;   // 2 本目 = 内へ 4 画素
			const FLinearColor Ec = Pass == 0 ? FLinearColor(0.78f, 0.88f, 1.0f, 0.75f) : FLinearColor(0.60f, 0.80f, 1.0f, 0.30f);
			const float X0 = Ox5 + In, Y0 = Oy5 + In, X1 = Ox5 + Ow5 - In, Y1 = Oy5 + Oh5 - In, Cx = Cx8 - In * 0.41f, Cy = Cy8 - In * 0.41f;
			const FVector2f V[8] = { {X0 + Cx, Y0}, {X1 - Cx, Y0}, {X1, Y0 + Cy}, {X1, Y1 - Cy}, {X1 - Cx, Y1}, {X0 + Cx, Y1}, {X0, Y1 - Cy}, {X0, Y0 + Cy} };
			for (int32 i = 0; i < 8; ++i) { const FVector2f& A = V[i]; const FVector2f& Bq = V[(i + 1) % 8]; LLine(Canvas, A.X, A.Y, Bq.X, Bq.Y, Ec, Pass == 0 ? 1.6f : 1.f); }
		}
	}
	else if (bMapFrame)
	{
		// 暗い板 = 枠の穴そのものの形（T_CC_U61_Fill = xgear_ui_prep の穴の塗り）。🔴 批評 1（役 C）: 四角い板は角が八角の枠の外へはみ出した・3 本の帯は内側に四角い切り欠きが見えた
		if (HasPart(TEXT("U61_Fill"))) { LTex(Fx, Fy, Fw, Fh, TEXT("U61_Fill"), FLinearColor(0.012f, 0.020f, 0.050f, 0.72f)); }
		else { LTile(Canvas, Fx + Fw * 0.20f, Fy + Fh * 0.25f, Fw * 0.60f, Fh * 0.58f, FLinearColor(0.012f, 0.020f, 0.050f, 0.70f)); }
	}
	else if (GL) { LPlate(Canvas, Mx, My, Mw, Mh, FLinearColor(0.015f, 0.025f, 0.055f, 0.64f), EdgeLit, 0.08f); }
	else
	{
		LTile(Canvas, Mx, My, Mw, Mh, FLinearColor(0.02f, 0.03f, 0.06f, 0.46f));
		LLine(Canvas, Mx, My, Mx + Mw, My, Edge, 1.f); LLine(Canvas, Mx, My + Mh, Mx + Mw, My + Mh, Edge, 1.f);
		LLine(Canvas, Mx, My, Mx, My + Mh, Edge, 1.f); LLine(Canvas, Mx + Mw, My, Mx + Mw, My + Mh, Edge, 1.f);
	}
	FInPlate IpMap;   // 🔴 監査（Ric 2026-11-25 の 4）: 地図の中身（道・輪・点・印・番号）= 八角の板の中
	auto ToMap = [&](const FVector2D& P) { return FVector2D(Mx + Mw * FMath::Clamp(float((P.X - Bm.X) / Sz.X), 0.f, 1.f), My + Mh * FMath::Clamp(float(1.0 - (P.Y - Bm.Y) / Sz.Y), 0.f, 1.f)); };
	const float MPerPx = float(Sz.X) / Mw;   // 1 px が何 m か
	auto Ring = [&](const FVector2D& P, float RM, const FLinearColor& C, float Th)
	{
		const FVector2D Q = ToMap(P);
		const float R = RM / MPerPx;
		for (int32 k = 0; k < 20; ++k)
		{
			const float A0 = 2.f * PI * float(k) / 20.f, A1 = 2.f * PI * float(k + 1) / 20.f;
			LLine(Canvas, Q.X + FMath::Cos(A0) * R, Q.Y + FMath::Sin(A0) * R, Q.X + FMath::Cos(A1) * R, Q.Y + FMath::Sin(A1) * R, C, Th);
		}
	};
	auto Dot = [&](const FVector2D& P, float R, const FLinearColor& C) { const FVector2D Q = ToMap(P); LTile(Canvas, Q.X - R, Q.Y - R, 2.f * R, 2.f * R, C); };
	// 敵 = 逆三角・味方 = 菱形（色を抜いても分かる = docs/92 §2）
	auto Tri = [&](const FVector2D& P, float R, const FLinearColor& C)
	{
		const FVector2D Q = ToMap(P);
		LLine(Canvas, Q.X - R, Q.Y - R * 0.8f, Q.X + R, Q.Y - R * 0.8f, C, 2.f); LLine(Canvas, Q.X + R, Q.Y - R * 0.8f, Q.X, Q.Y + R, C, 2.f); LLine(Canvas, Q.X, Q.Y + R, Q.X - R, Q.Y - R * 0.8f, C, 2.f);
	};
	auto Dia = [&](const FVector2D& P, float R, const FLinearColor& C)
	{
		const FVector2D Q = ToMap(P);
		LLine(Canvas, Q.X, Q.Y - R, Q.X + R, Q.Y, C, 2.f); LLine(Canvas, Q.X + R, Q.Y, Q.X, Q.Y + R, C, 2.f); LLine(Canvas, Q.X, Q.Y + R, Q.X - R, Q.Y, C, 2.f); LLine(Canvas, Q.X - R, Q.Y, Q.X, Q.Y - R, C, 2.f);
	};
	// 道の線（盤面の形）= 薄く
	const FLinearColor Road(0.70f, 0.76f, 0.90f, GL ? 0.50f : 0.30f);
	auto Poly = [&](const TArray<FVector2D>& Pts, bool bClosed)
	{
		for (int32 i = 0; i + 1 < Pts.Num(); ++i) { const FVector2D A = ToMap(Pts[i]), Bq = ToMap(Pts[i + 1]); LLine(Canvas, A.X, A.Y, Bq.X, Bq.Y, Road, 1.f); }
		if (bClosed && Pts.Num() > 2) { const FVector2D A = ToMap(Pts.Last()), Bq = ToMap(Pts[0]); LLine(Canvas, A.X, A.Y, Bq.X, Bq.Y, Road, 1.f); }
	};
	if (GL)
	{
		// 🔴 一覧のとき = 折れ線のまま渡す（1 本の道 = 1 回の描き）。点は間引いて盤面ごとに 1 回だけ作る（0〜1 の地図の座標）
		if (LookRoadBoard != B)
		{
			LookRoadBoard = B;
			LookRoads.Reset();
			int32 NIn = 0, NOut = 0;
			auto AddRoad = [&](const TArray<FVector2D>& Pts, bool bClosed)
			{
				TArray<FVector2f> O;
				for (int32 i = 0; i < Pts.Num(); ++i)
				{
					const FVector2f Q(FMath::Clamp(float((Pts[i].X - Bm.X) / Sz.X), 0.f, 1.f), FMath::Clamp(float(1.0 - (Pts[i].Y - Bm.Y) / Sz.Y), 0.f, 1.f));
					++NIn;
					if (O.Num() == 0 || i == Pts.Num() - 1 || FVector2f::Distance(O.Last(), Q) >= 0.006f) { O.Add(Q); }
				}
				if (bClosed && O.Num() > 2) { const FVector2f First = O[0]; O.Add(First); }   // 自分の要素の参照を足さない（配列が伸びると落ちる）
				NOut += O.Num();
				if (O.Num() >= 2) { LookRoads.Add(MoveTemp(O)); }
			};
			for (const FXGearCCRoute& R : B->Routes) { AddRoad(R.Pts, false); }
			for (const FXGearCCRoute& R : B->Loops) { AddRoad(R.Pts, true); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 地図の道: 折れ線 %d 本・点 %d → %d（間引いた）"), LookRoads.Num(), NIn, NOut);
		}
		for (const TArray<FVector2f>& Rd : LookRoads)
		{
			if (InHidden(4096)) { break; }
			FXGearCCHudPoly Pl;
			Pl.Col = Road; Pl.Th = 1.f;
			Pl.Pts.Reserve(Rd.Num());
			for (const FVector2f& Q : Rd) { Pl.Pts.Add(FVector2f(Mx + Mw * Q.X, My + Mh * Q.Y)); }
			GL->Polys.Add(MoveTemp(Pl));
		}
	}
	else
	{
		for (const FXGearCCRoute& R : B->Routes) { Poly(R.Pts, false); }
		for (const FXGearCCRoute& R : B->Loops) { Poly(R.Pts, true); }
	}
	// コア = 輪（持ち主の色・争奪 = 琥珀）
	const FLinearColor CoreC = G->bCoreContested ? Amber : (G->CoreOwner >= 0 ? XGearCCCfg::TeamColor(G->CoreOwner, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f));
	Ring(FVector2D::ZeroVector, B->ZoneRM, CoreC, 2.f);
	if (!bMapIcons) { Dot(FVector2D::ZeroVector, 2.5f * Sb, CoreC); }
	int32 Ks = 0;
	for (const FXGearCCSite& St : B->Sites)
	{
		if (St.Kind == TEXT("base")) { const FLinearColor C = St.Team >= 0 ? XGearCCCfg::TeamColor(St.Team, Mine) : FLinearColor::Gray; Ring(St.P, 9.f, FLinearColor(C.R, C.G, C.B, 0.8f), 1.5f); }
		else if (St.Kind == TEXT("sub"))
		{
			const int8 O = Ks == 0 ? G->SubOwner0 : G->SubOwner1;
			const FLinearColor C = O >= 0 ? XGearCCCfg::TeamColor(O, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f);
			Ring(St.P, 8.f, C, 1.5f);
			const FVector2D Q = ToMap(St.P);
			if (bMapIcons) { LText(Canvas, F, Q.X + H * 0.021f, Q.Y - H * 0.024f, FString::Printf(TEXT("%d"), Ks + 1), Lift(C, 0.3f), Sb * 0.8f, 1); }   // β P2: 印の右上（印に重ねない）
			else { LText(Canvas, F, Q.X, Q.Y - H * 0.011f, FString::Printf(TEXT("%d"), Ks + 1), Lift(C, 0.3f), Sb * 0.8f, 1); }
			++Ks;
		}
	}
	const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine);
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->Team == Mine && !It->bDead && It->MaxHP > 0.f && *It != Me)
		{
			if (GL) { Dia(It->MapXY(), 3.2f * Sb, XGearCCCfg::TeamColor(Mine, Mine)); } else { Dot(It->MapXY(), 2.6f * Sb, XGearCCCfg::TeamColor(Mine, Mine)); }
		}
	}
	if (MyTs)
	{
		for (const TObjectPtr<AXGearCCPawn>& E : XGearCCJam::Seen(MyTs))
		{
			if (!E) { continue; }
			if (GL) { Tri(E->MapXY(), 3.4f * Sb, XGearCCCfg::TeamColor(1 - Mine, Mine)); } else { Dot(E->MapXY(), 2.6f * Sb, XGearCCCfg::TeamColor(1 - Mine, Mine)); }
			++NSpot;
		}
	}
	// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 E・仮の見え）: 監視センサー（自チームの区画 10）= 範囲の輪（橙）+ 範囲の内の敵の点に橙の輪（届いている欄だけで決まる）。
	//    ノイズの中（持ち主だけの欄のビット）= 地図の内に砂嵐と NO SIGNAL（敵の点は上の Seen が空 = 描かれない。偽の点・偽の数は出さない）
	if (G && (G->RuleRi & 32) != 0)
	{
		const FLinearColor Co(1.f, 0.55f, 0.12f, 0.9f);
		for (const FXGearCCField& Fd : G->Fields)
		{
			if (Fd.Kind != 10 || int32(Fd.Team) != Mine || G->Now() >= Fd.EndTime) { continue; }
			const FVector2D Pm = UXGearCCBoard::WorldToMap(FVector(Fd.Pos));
			Ring(Pm, Fd.R, FLinearColor(Co.R, Co.G, Co.B, 0.55f), 1.f);
			for (const TObjectPtr<AXGearCCPawn>& E : XGearCCJam::Seen(MyTs)) { if (E && FVector2D::Distance(E->MapXY(), Pm) <= Fd.R) { Ring(E->MapXY(), 4.f, Co, 1.5f); } }
		}
		if (XGearCCJam::Local())
		{
			const FLinearColor Cm(1.f, 0.24f, 0.85f, 1.f);
			const int32 Fr = int32(GetWorld()->GetTimeSeconds() * 8.f);   // 8 回 / 秒（細かい点滅にしない）
			for (int32 i = 0; i < 36; ++i)
			{
				const uint32 Hs = HashCombine(GetTypeHash(Fr), GetTypeHash(i * 7919));
				const float Rx = float(Hs & 1023) / 1023.f, Ry = float((Hs >> 10) & 1023) / 1023.f, Rl = float((Hs >> 20) & 255) / 255.f;
				const float X0 = Mx + Mw * Rx * 0.88f, Y0 = My + Mh * Ry;
				LLine(Canvas, X0, Y0, X0 + Mw * (0.03f + 0.09f * Rl), Y0, FLinearColor(Cm.R, Cm.G, Cm.B, 0.25f + 0.35f * Rl), 1.5f);
			}
			H4Text(Canvas, Mx + Mw * 0.5f, My + Mh * 0.5f, TEXT("NO SIGNAL"), FLinearColor(1.f, 0.78f, 0.96f, 1.f), H * (17.f / 1080.f), 1);
			H4Text(Canvas, W * 0.5f, H * 0.165f, TEXT("ノイズ: 地図と印が止まっている"), FLinearColor(1.f, 0.78f, 0.96f, 0.95f), H * (15.f / 1080.f), 1);
		}
	}
	// 自機 = 白い矢（向き）
	const bool bSelfPart = bMapIcons && HasPart(TEXT("U64"));
	if (!bSelfPart)
	{
		const FVector2D Q = ToMap(Me->MapXY());
		const float Yw = FMath::DegreesToRadians(Me->MapYawDeg());
		const FVector2D Fw2(FMath::Cos(Yw), -FMath::Sin(Yw)), Rt(-Fw2.Y, Fw2.X);
		const float L = 6.f * Sb;
		const FVector2D Tip = Q + Fw2 * L, A = Q - Fw2 * (L * 0.6f) + Rt * (L * 0.6f), Bq = Q - Fw2 * (L * 0.6f) - Rt * (L * 0.6f);
		LLine(Canvas, Tip.X, Tip.Y, A.X, A.Y, FLinearColor::White, 2.f); LLine(Canvas, Tip.X, Tip.Y, Bq.X, Bq.Y, FLinearColor::White, 2.f); LLine(Canvas, A.X, A.Y, Bq.X, Bq.Y, FLinearColor::White, 2.f);
	}
	if (bMapIcons)
	{
		// 🔴 β P2: 枠と印は道の折れ線と線の上（一覧の Over）。順 = 枠 → コア → サブ拠点 → 自機。🔴 §5v-1: 見え 5 = 枠なし
		if (bMapFrame) { LTex(Fx, Fy, Fw, Fh, TEXT("U61"), FLinearColor::White, 0.f, true); }
		const float Sk = H * (G5 ? 0.030f : 0.032f);   // 印の大きさ（1080p で 35 px / 見え 5 = 32 px）
		if (HasPart(TEXT("U62"))) { const FVector2D Qc = ToMap(FVector2D::ZeroVector); LIcon(Qc.X, Qc.Y, Sk * 1.15f, TEXT("U62"), CoreC, 0.85f, 1.15f, 0.f, false); }   // 監査 β P2: 線の下 = コアの近くの敵の ▽ を隠さない
		int32 Ks2 = 0;
		for (const FXGearCCSite& St : B->Sites)
		{
			if (St.Kind != TEXT("sub")) { continue; }
			const int8 O = Ks2 == 0 ? G->SubOwner0 : G->SubOwner1;
			const FLinearColor C = O >= 0 ? XGearCCCfg::TeamColor(O, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f);
			if (HasPart(TEXT("U63"))) { const FVector2D Qs = ToMap(St.P); LIcon(Qs.X, Qs.Y, Sk, TEXT("U63"), C, 0.85f, 1.1f, 0.f, false); }
			++Ks2;
		}
		if (bSelfPart)
		{
			const FVector2D Q = ToMap(Me->MapXY());
			const float Yw = FMath::DegreesToRadians(Me->MapYawDeg());
			LIcon(Q.X, Q.Y, Sk * 0.85f, TEXT("U64"), FLinearColor::White, 0.f, 1.3f, UE_HALF_PI - Yw, true);   // 絵の矢は上向き = 時計回りに 90° − 向き
		}
	}
	return NSpot;
}

// ════ 照準の周り: 被弾の向き = 太い弧（1.5 秒で消える）════
void AXGearCCHUD::DrawLookHitArc(float RelRad, float Age)
{
	const float H = Canvas->ClipY, W = Canvas->ClipX;
	const float A = FMath::Clamp(1.f - Age / 1.5f, 0.f, 1.f);
	const FLinearColor C(1.f, 0.30f, 0.25f, 0.35f + 0.65f * A);
	const float R = H * 0.165f, Half = FMath::DegreesToRadians(GL ? 24.f : 20.f);
	const FVector2D Cn(W * 0.5f, H * 0.5f);
	if (GL)
	{
		// 白い結晶の前でも沈まない: 暗い下線を先に引く
		for (int32 k = 0; k < 8; ++k)
		{
			const float A0 = RelRad - Half + 2.f * Half * float(k) / 8.f, A1 = RelRad - Half + 2.f * Half * float(k + 1) / 8.f;
			LLine(Canvas, Cn.X + FMath::Sin(A0) * R, Cn.Y - FMath::Cos(A0) * R, Cn.X + FMath::Sin(A1) * R, Cn.Y - FMath::Cos(A1) * R, FLinearColor(0.05f, 0.f, 0.f, 0.55f * A), H * 0.018f);
		}
	}
	for (int32 Layer = 0; Layer < 2; ++Layer)
	{
		const float Rr = R + float(Layer) * H * 0.014f, Hf = Half * (Layer == 0 ? 1.f : 0.6f);
		for (int32 k = 0; k < 8; ++k)
		{
			const float A0 = RelRad - Hf + 2.f * Hf * float(k) / 8.f, A1 = RelRad - Hf + 2.f * Hf * float(k + 1) / 8.f;
			LLine(Canvas, Cn.X + FMath::Sin(A0) * Rr, Cn.Y - FMath::Cos(A0) * Rr, Cn.X + FMath::Sin(A1) * Rr, Cn.Y - FMath::Cos(A1) * Rr, C, H * (Layer == 0 ? (GL ? 0.012f : 0.009f) : 0.005f));
		}
	}
	if (GL)
	{
		// 向きの先に短い矢（どちらから撃たれたかを、弧の外へ指す）
		const float Rt = R + H * 0.034f;
		const FVector2D Tip(Cn.X + FMath::Sin(RelRad) * Rt, Cn.Y - FMath::Cos(RelRad) * Rt);
		const float Aw = FMath::DegreesToRadians(7.f), Rb = R + H * 0.020f;
		LLine(Canvas, Tip.X, Tip.Y, Cn.X + FMath::Sin(RelRad - Aw) * Rb, Cn.Y - FMath::Cos(RelRad - Aw) * Rb, C, H * 0.006f);
		LLine(Canvas, Tip.X, Tip.Y, Cn.X + FMath::Sin(RelRad + Aw) * Rb, Cn.Y - FMath::Cos(RelRad + Aw) * Rb, C, H * 0.006f);
	}
}

// ════════════════════════════════════════════════════════════════════════════════════════════════
// 🔴 β P2（docs/94・Ric 2026-11-23・xgear.CCHudLook 3）: Ric の UI の部品で組んだ見え。置く場所は docs/89 §7.1 のまま・読む値は前と同じ器。
//   部品が届いていない所は、今の線と面の形のまま（スキルの枠の中に線の印）。
//   🔴 Ric 2026-11-24: 古い枠（自機の板・得点の板・名札・警告の帯・ロール選択の札・決着の帯）と紋章を撤廃 = 枠の所は縁の光る板・役の印は右クリックの絵（LookRoleMark）
//   光る線・計器の満ち引き・暗いガラスの板 = UI の材（M_CC_UI_Plate）。役の印・印 = 明るさからチームの色を付ける材（M_CC_UI_Icon）。
// ════════════════════════════════════════════════════════════════════════════════════════════════
namespace
{
	const TCHAR* RoleEmblem(int32 R) { return AXGearCCHUD::LookRoleMark(R); }   // 役の印（右クリックの絵）
	const TCHAR* StatusIcon(int32 Kind)
	{
		static const TCHAR* E[5] = { TEXT("U41"), TEXT("U42"), TEXT("U43"), TEXT("U44"), TEXT("U45") };
		return E[FMath::Clamp(Kind, 0, 4)];
	}
}

void AXGearCCHUD::DrawPartsTop(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team, Theirs = 1 - Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine), CT = XGearCCCfg::TeamColor(Theirs, Mine);
	const float Rem = (G->MatchStartTime >= 0.f) ? G->Remaining() : G->MatchLengthSec;
	const bool bEndg = G->Phase == EXGearCCPhase::Endgame, bOver = G->Phase == EXGearCCPhase::Overtime;
	// ---- 帯（左右の翼 + 真ん中のコアの印）。🔴 Ric 2026-11-24: 得点の板の絵・警告の帯の絵は撤廃 = 帯は細い縁の板・時計と拠点の札は縁の光る板 ----
	//   寸法は絵の測りの数のまま（翼の中 = 帯の高さの 42〜83% / 真ん中の口 = 端 0.17・口 0.26 × 半分の比 1.517）
	const float Bw = W * 0.38f, Bh = H * 0.095f, Bx = W * 0.5f - Bw * 0.5f, By = 0.f;
	const float HalfAr = 1.517f;
	const float EndW = 0.17f * HalfAr * Bh, Ex = 0.26f * HalfAr * Bh;   // 端の幅・真ん中の口の半分の幅（画面の画素）
	const float Iy0 = By + Bh * 0.42f, Iy1 = By + Bh * 0.83f;
	const float Lx0 = Bx + EndW * 0.55f, Lx1 = W * 0.5f - Ex * 0.55f, Rx0 = W * 0.5f + Ex * 0.55f, Rx1 = Bx + Bw - EndW * 0.55f;
	// 時計の板（帯の下）
	const float Cw = W * 0.086f, Chh = H * 0.050f, Cy = By + Bh * 0.86f;   // 批評 1: 時計が得点と一組に読めない・補足の 2 倍に届かない → 大きく
	LPlate(Canvas, W * 0.5f - Cw * 0.5f, Cy, Cw, Chh, FLinearColor(0.012f, 0.02f, 0.05f, 0.80f), FLinearColor(0.85f, 0.92f, 1.0f, 0.45f), 0.30f);
	// 翼の中の暗いガラス + チームの色を薄く（字の下地 = docs/92 §4）
	LTile(Canvas, Lx0, Iy0, Lx1 - Lx0, Iy1 - Iy0, FLinearColor(0.012f, 0.02f, 0.05f, 0.70f));
	LTile(Canvas, Rx0, Iy0, Rx1 - Rx0, Iy1 - Iy0, FLinearColor(0.012f, 0.02f, 0.05f, 0.70f));
	LTile(Canvas, Lx0, Iy0, Lx1 - Lx0, Iy1 - Iy0, FLinearColor(CM.R * 0.25f, CM.G * 0.25f, CM.B * 0.25f, 0.30f));
	LTile(Canvas, Rx0, Iy0, Rx1 - Rx0, Iy1 - Iy0, FLinearColor(CT.R * 0.25f, CT.G * 0.25f, CT.B * 0.25f, 0.30f));
	// 点の棒（勝利の点まで）= 翼の中の下の辺に沿う
	const float Tg = FMath::Max(1.f, G->TargetScore), Gh = H * 0.006f, Gy = Iy1 - Gh - H * 0.004f;
	LGauge(Canvas, Lx0 + W * 0.004f, Gy, (Lx1 - Lx0) - W * 0.008f, Gh, G->Score(Mine) / Tg, FLinearColor(CM.R, CM.G, CM.B, 0.95f));
	LGauge(Canvas, Rx0 + W * 0.004f, Gy, (Rx1 - Rx0) - W * 0.008f, Gh, G->Score(Theirs) / Tg, FLinearColor(CT.R, CT.G, CT.B, 0.95f));
	LPlate(Canvas, Bx, By + Bh * 0.30f, Bw, Bh * 0.60f, FLinearColor(0.f, 0.f, 0.f, 0.f), EdgeLit, 0.16f);   // 帯 = 細い縁だけ
	// 真ん中の口 = コアの印（持ち主の色・争奪 = 琥珀・中立 = 白）
	const FLinearColor CoreC = G->bCoreContested ? Amber : (G->CoreOwner >= 0 ? XGearCCCfg::TeamColor(G->CoreOwner, Mine) : FLinearColor(0.88f, 0.90f, 0.95f, 1.f));
	if (HasPart(TEXT("U62"))) { LIcon(W * 0.5f, By + Bh * 0.434f, Bh * 0.34f, TEXT("U62"), CoreC, 0.85f, 1.15f); }
	// 字: 点（大きく・紋章の両脇）・味方 / 相手（翼の外寄り）・時計（帯の下の板）
	const float Sc = Sb * 2.5f, Th = LTextH(Canvas, F, Sc), Yc = (Iy0 + Iy1) * 0.5f - Th * 0.52f;
	LText(Canvas, F, W * 0.5f - Ex - W * 0.010f, Yc, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Mine))), Lift(CM, 0.35f), Sc, 2);
	LText(Canvas, F, W * 0.5f + Ex + W * 0.010f, Yc, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Theirs))), Lift(CT, 0.35f), Sc, 0);
	const float Ls = Sb * 1.0f, Ly = (Iy0 + Iy1) * 0.5f - LTextH(Canvas, F, Ls) * 0.55f;
	LText(Canvas, F, Lx0 + W * 0.008f, Ly, TEXT("味方"), Lift(CM, 0.55f), Ls, 0);
	LText(Canvas, F, Rx1 - W * 0.008f, Ly, TEXT("相手"), Lift(CT, 0.55f), Ls, 2);
	const FLinearColor ClockC = bOver ? Hot : (bEndg ? Amber : FLinearColor::White);
	const float Ck = Sb * 2.6f;
	LText(Canvas, F, W * 0.5f, Cy + Chh * 0.5f - LTextH(Canvas, F, Ck) * 0.5f, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, Ck, 1);
	// 拠点の札（サブ 1・コア・サブ 2）= 前の見えと同じ札（持ち主の色・進み・争奪）
	const float YcC = Cy + Chh + H * 0.004f, Hc = H * 0.030f, CwC = W * 0.112f;
	auto Chip = [&](float Xc, const FString& Name, int8 Own, int8 Cap, float Pg, bool bContest)
	{
		const float X0 = Xc - CwC * 0.5f, Kc = 0.38f;
		const FLinearColor Base = Own == Mine ? FLinearColor(CM.R * Kc, CM.G * Kc, CM.B * Kc, 0.92f) : (Own == Theirs ? FLinearColor(CT.R * Kc, CT.G * Kc, CT.B * Kc, 0.92f) : FLinearColor(0.09f, 0.10f, 0.13f, 0.90f));
		const FLinearColor BaseC = bContest ? FLinearColor(0.42f, 0.30f, 0.06f, 0.88f) : Base;
		const bool bCap = Cap >= 0 && Own != Cap && Pg > 0.f && !bContest;
		const FLinearColor Cc = bCap ? XGearCCCfg::TeamColor(Cap, Mine) : FLinearColor(0.f, 0.f, 0.f, 0.f);
		const FLinearColor Ec = bContest ? Amber : (Own == Mine ? Lift(CM, 0.5f) : (Own == Theirs ? Lift(CT, 0.5f) : EdgeLit));
		LPlate(Canvas, X0, YcC, CwC, Hc, BaseC, FLinearColor(Ec.R, Ec.G, Ec.B, 0.9f), 0.30f, -1.f, 0.f, bCap ? Pg : 0.f, FLinearColor(Cc.R * 0.8f, Cc.G * 0.8f, Cc.B * 0.8f, 0.85f));
		FString St = Own == Mine ? TEXT("味方") : (Own == Theirs ? TEXT("相手") : TEXT("中立"));
		FLinearColor Tc = FLinearColor::White;
		if (bContest) { St = TEXT("争奪"); Tc = Amber; }
		else if (bCap) { St = FString::Printf(TEXT("%s %d%%"), Cap == Mine ? TEXT("味方") : TEXT("相手"), FMath::RoundToInt(Pg * 100.f)); }
		LText(Canvas, F, Xc, YcC + Hc * 0.5f - LTextH(Canvas, F, Sb * 1.05f) * 0.5f, FString::Printf(TEXT("%s  %s"), *Name, *St), Tc, Sb * 1.05f, 1);
	};
	Chip(W * 0.5f - CwC - W * 0.002f, TEXT("サブ 1"), G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
	Chip(W * 0.5f, TEXT("コア"), G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
	Chip(W * 0.5f + CwC + W * 0.002f, TEXT("サブ 2"), G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);
	// 区切り（終盤まで・終盤・延長・決着）= 札の下
	{
		const float ToEnd = G->EndgameAtSec - G->Elapsed();
		FString S;
		FLinearColor C(0.82f, 0.87f, 0.96f);
		if (G->Phase == EXGearCCPhase::PreMatch) { S = TEXT("出撃の準備"); }
		else if (G->Phase == EXGearCCPhase::Ended) { S = G->Winner == Mine ? TEXT("勝ち") : (G->Winner == Theirs ? TEXT("負け") : TEXT("引き分け")); C = G->Winner == Mine ? Lift(CM, 0.4f) : Hot; }
		else if (bOver) { S = TEXT("延長"); C = Hot; }
		else if (bEndg) { S = TEXT("終盤"); C = Amber; }
		else if (G->MatchStartTime >= 0.f && ToEnd > 0.f) { S = FString::Printf(TEXT("終盤まで %d:%02d"), FMath::FloorToInt(ToEnd) / 60, FMath::FloorToInt(ToEnd) % 60); if (ToEnd <= 20.f) { C = Amber; } }
		if (!S.IsEmpty() && !bLookBannerOn) { LText(Canvas, F, W * 0.5f, YcC + Hc + H * 0.004f, S, C, Sb * 1.15f, 1); }
	}
}

void AXGearCCHUD::LookKillMarkAt(float X, float Y, float R, float Alpha)
{
	// 世界に付く撃破の印 = 部品 U65（砕ける結晶）。色 = 撃破の橙（前の線の印と同じ色）
	LIcon(X, Y, R * 2.6f, TEXT("U65"), FLinearColor(1.f, 0.62f, 0.30f, 1.f), 0.90f, 1.0f, 0.f, true, Alpha, 0.85f);   // 影つき・橙を濃く（最初の版 = 白い結晶の前で白く沈んだ）
}

void AXGearCCHUD::DrawPartsSelf(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	const float Now = G->Now(), Rt = GetWorld()->GetTimeSeconds(), Dt = GetWorld()->GetDeltaSeconds();
	auto HpCol = [](float K) { return K > 0.5f ? FLinearColor(0.45f, 0.88f, 0.55f, 0.95f) : (K > 0.25f ? FLinearColor(1.f, 0.78f, 0.28f, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f)); };
	// ---- 左上: 味方 3 機 = 札（左の窓 = 役の印・右の窓 = 名前と HP の棒）/ 🔴 見え 4 = ガラスの板 1 枚（§5u-1）----
	//      🔴 Ric 2026-11-24: 名札の絵は撤廃 = 見え 3 の札は縁の光る板（窓の寸法は絵の測りの数のまま）
	if (XGearCCCfg::Hud4Live()) { DrawH4Allies(Me, G); }   // 🔴 HUD4: 味方の列 = ally_list4 / ally_row + ロゴ（自チームの色）
	else if (XGearCCCfg::Hud3Live()) { DrawH3Allies(Me, G); }   // 🔴 tune6 段 4b
	else if (G4) { DrawGlassAllies(Me, G); }
	else
	{
		const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine);
		TArray<AXGearCCPawn*> Al;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(MyTs && MyTs->Decoys.Contains(*It)) && It->MaxHP > 0.f) { Al.Add(*It); } }
		Al.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.NameTag < B.NameTag; });
		const float Ch = H * 0.066f, Cw = W * 0.200f, X0 = W * 0.008f, Nat = 2.735f * Ch;   // 窓: 顔 x 0.072〜0.294・y 0.214〜0.803 / 名前 x 0.328〜0.934・y 0.274〜0.752（札の幅の比）
		for (int32 i = 0; i < Al.Num(); ++i)
		{
			const AXGearCCPawn* A = Al[i];
			int32 Hp = -1;
			if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
			const float Y0 = H * (0.016f + 0.072f * float(i));
			const float Px0 = X0 + Nat * 0.072f, Px1 = X0 + Nat * 0.294f, Py0 = Y0 + Ch * 0.214f, Py1 = Y0 + Ch * 0.803f;
			const float Nx0 = X0 + Nat * 0.328f, Nx1 = X0 + Cw - Nat * 0.066f, Ny0 = Y0 + Ch * 0.274f, Ny1 = Y0 + Ch * 0.752f;
			const int32 Ri = FMath::Clamp(int32(A->RoleIdx), 0, RoleCount() - 1);
			const float Dk = A->bDead ? 0.5f : 1.f;
			LTile(Canvas, Px0, Py0, Px1 - Px0, Py1 - Py0, FLinearColor(CM.R * 0.10f, CM.G * 0.10f, CM.B * 0.14f, 0.80f));
			LTile(Canvas, Nx0 - W * 0.002f, Y0 + Ch * 0.20f, (Nx1 - Nx0) + W * 0.004f, Ch * 0.60f, FLinearColor(0.012f, 0.02f, 0.05f, 0.66f));
			LPlate(Canvas, X0, Y0, Cw, Ch, Panel, FLinearColor(EdgeLit.R * Dk, EdgeLit.G * Dk, EdgeLit.B * Dk, EdgeLit.A), 0.10f);
			if (HasPart(RoleEmblem(Ri))) { LIcon((Px0 + Px1) * 0.5f, (Py0 + Py1) * 0.5f, FMath::Min(Px1 - Px0, Py1 - Py0) * 1.10f, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.55f : 1.1f); }   // 批評 1（役 B）: 0.55 では 5 つの印が同じ青に見えた
			else { LText(Canvas, F, (Px0 + Px1) * 0.5f, Py0, LookRoleGlyph(Ri), A->bDead ? FLinearColor(0.6f, 0.6f, 0.65f) : FLinearColor::White, Sb * 1.25f, 1); }
			const FLinearColor Nc = A->bDead ? FLinearColor(0.6f, 0.6f, 0.65f) : FLinearColor::White;
			LText(Canvas, F, Nx0 + W * 0.003f, Ny0 - H * 0.004f, FString::Printf(TEXT("%s  %s"), Roles[Ri].Name, *A->NameTag), Nc, Sb * 1.0f);
			if (A->bDead) { LText(Canvas, F, Nx1 - W * 0.004f, Ny0 - H * 0.004f, TEXT("撃破"), Hot, Sb * 1.0f, 2); LGauge(Canvas, Nx0 + W * 0.003f, Ny1 - H * 0.011f, (Nx1 - Nx0) - W * 0.008f, H * 0.009f, 0.f, Hot); }   // 最初の版 = 2 行目が名前に重なった
			else
			{
				const float K = Hp >= 0 ? float(Hp) / FMath::Max(1.f, A->MaxHP) : 0.f;
				LGauge(Canvas, Nx0 + W * 0.003f, Ny1 - H * 0.011f, (Nx1 - Nx0) - W * 0.008f, H * 0.009f, K, K > 0.25f ? FLinearColor(CM.R, CM.G, CM.B, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f));
			}
		}
	}
	// ---- 左下: 自機 = 暗い板 + 役の印 + HP・計器（見え 3・4）----
	//      🔴 見え 5（§5v-1 + お手本の配置）= 枠を外したガラスの板（お手本の自機の板の位置と並び）= DrawGlassSelf
	//      🔴 Ric 2026-11-24: 自機の板の絵（枠・穴の塗り・光の点）は撤廃 = 見え 3・4 は縁の光る板（寸法は絵の測りの数のまま）
	if (XGearCCCfg::Hud3Live()) { DrawH3Self(Me, G); }   // 🔴 tune6 段 4b: 自分のパネル = HP とエナジーシールドの棒だけ
	else if (G5) { DrawGlassSelf(Me, G); }
	else
	{
		const float Fx = W * 0.008f, Fht = H * 0.228f, Fy = H * 0.986f - Fht, Fwid = W * 0.215f, Nat = 1.636f * Fht;   // 内側 x 0.076〜0.926・y 0.147〜0.863（板の幅の比）
		LPlate(Canvas, Fx + Nat * 0.050f, Fy + Fht * 0.115f, Fwid - Nat * 0.100f, Fht * 0.775f, Panel, FLinearColor(CM.R, CM.G, CM.B, 0.f), 0.10f);
		LPlate(Canvas, Fx, Fy, Fwid, Fht, FLinearColor(0.f, 0.f, 0.f, 0.f), FLinearColor(CM.R, CM.G, CM.B, 0.8f), 0.12f);
		const float X0 = Fx + Nat * 0.085f + W * 0.003f, Xr = Fx + Fwid - Nat * 0.085f - W * 0.003f, Y0 = Fy + Fht * 0.155f;
		const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
		const float E = H * 0.038f;
		float Xn = X0;
		if (HasPart(RoleEmblem(Ri))) { LIcon(X0 + E * 0.5f, Y0 + E * 0.42f, E * 1.05f, RoleEmblem(Ri), CM, 0.30f, 1.15f); Xn = X0 + E + W * 0.004f; }
		if (!G4) { LText(Canvas, F, Xn, Y0 + E * 0.42f - LTextH(Canvas, F, Sb * 1.1f) * 0.5f, FString::Printf(TEXT("%s  %s"), Roles[Ri].Name, *Me->NameTag), Lift(CM, 0.5f), Sb * 1.1f); }   // §5u-3: 見え 4 = 紋章だけ（役の名前と自分の名前は出さない）
		if (Me->bDead) { LookHpGhost = 0.f; }
		else
		{
			const float K = Me->HP / FMath::Max(1.f, Me->MaxHP);
			LookHpGhost = (K >= LookHpGhost) ? K : FMath::Max(K, LookHpGhost - Dt * 0.6f);
			const float Wn = LText(Canvas, F, X0, Y0 + H * 0.038f, FString::Printf(TEXT("%d"), FMath::CeilToInt(Me->HP)), K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f), Sb * 2.0f);
			LText(Canvas, F, X0 + Wn + W * 0.005f, Y0 + H * 0.054f, G4 ? FString::Printf(TEXT("/ %d"), FMath::RoundToInt(Me->MaxHP)) : FString::Printf(TEXT("/ %d  HP"), FMath::RoundToInt(Me->MaxHP)), FLinearColor(0.8f, 0.85f, 0.92f), Sb * 1.0f);   // §5u-3: 見え 4 = 「HP」の字を落とす（数と棒）
			LGauge(Canvas, X0, Y0 + H * 0.084f, Xr - X0, H * 0.014f, K, HpCol(K), LookHpGhost);
			if (K < 0.25f)
			{
				const float Pu = 0.35f + 0.30f * (0.5f + 0.5f * FMath::Sin(Rt * 12.57f));
				LTile(Canvas, 0.f, H * 0.992f, W, H * 0.008f, FLinearColor(1.f, 0.30f, 0.25f, Pu));
				LTile(Canvas, 0.f, 0.f, W, H * 0.006f, FLinearColor(1.f, 0.30f, 0.25f, Pu * 0.8f));
			}
			const int32 Meter = Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN));
			const float MeterK = Me->RoleIdx == 1 ? float(Meter) / 2.f : float(Meter) / 100.f;
			const TCHAR* MeterName = Me->RoleIdx == 1 ? TEXT("壁") : (Me->RoleIdx == 3 ? TEXT("飛行") : TEXT("EN"));
			const float Lw = W * 0.046f, Xg = X0 + Lw, Gw = (Xr - X0) - Lw - W * (G4 ? 0.050f : 0.032f);   // p266: 見え 4 の数字は幅が広い = 計器を短く
			const float Xrn = G4 ? Xr - W * 0.008f : Xr;   // p266: 数字の右の端（見え 4 = 右下の角の飾りから離す）
			if (G4)
			{
				// 🔴 §5u-3: 計器の名前 = 線の印（EN = 稲妻・壁 = 立つ結晶・飛行 = 上向きの山形）
				const float Gr = H * 0.0085f, Gx = X0 + Lw * 0.40f, Gyc = Y0 + H * 0.111f;
				const FLinearColor Gc(0.80f, 0.90f, 1.f, 1.f);
				if (Me->RoleIdx == 1) { GlyphWall(Gx, Gyc, Gr, Gc, 1.6f); }
				else if (Me->RoleIdx == 3) { GlyphWing(Gx, Gyc, Gr, Gc, 1.6f); }
				else { GlyphBolt(Gx, Gyc, Gr, Gc, 1.8f); }
			}
			else { LText(Canvas, F, X0, Y0 + H * 0.100f, MeterName, FLinearColor(0.8f, 0.9f, 1.f), Sb * 0.95f); }
			LGauge(Canvas, Xg, Y0 + H * 0.106f, Gw, H * 0.010f, MeterK, FLinearColor(0.45f, 0.75f, 1.f, 0.95f));
			LText(Canvas, F, Xrn, Y0 + H * 0.100f, FString::Printf(TEXT("%d"), Meter), FLinearColor(0.9f, 0.95f, 1.f), Sb * 0.95f, 2);
			if (Me->Move && Me->Move->HasBoost())
			{
				const bool bLow = Me->Move->BoostMeter < Me->Move->BoostMinStart || Me->Move->bBoostLock;
				if (G4) { GlyphBoost(X0 + Lw * 0.40f, Y0 + H * 0.137f, H * 0.0085f, bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), 1.8f); }   // §5u-3: 「ブースト」の字 → 右向きの山形
				else { LText(Canvas, F, X0, Y0 + H * 0.126f, TEXT("ブースト"), bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), Sb * 0.95f); }
				LGauge(Canvas, Xg, Y0 + H * 0.132f, Gw, H * 0.010f, Me->Move->BoostMeter, bLow ? FLinearColor(0.55f, 0.58f, 0.64f, 0.9f) : (Me->Move->bBoosting ? FLinearColor(1.f, 1.f, 1.f, 0.98f) : FLinearColor(0.80f, 0.86f, 1.0f, 0.92f)));
				LLine(Canvas, Xg + Gw * Me->Move->BoostMinStart, Y0 + H * 0.130f, Xg + Gw * Me->Move->BoostMinStart, Y0 + H * 0.144f, FLinearColor(0.f, 0.f, 0.f, 0.9f), 1.5f);
				LText(Canvas, F, Xrn, Y0 + H * 0.126f, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Me->Move->BoostMeter * 100.f)), FLinearColor(0.9f, 0.95f, 1.f), Sb * 0.95f, 2);
			}
		}
	}
	// ---- 下中央: スキル 3 枠 = 枠 U51 1 枚 + 暗い藍の板 + 絵（U21〜）+ 再使用の扇 + 使える光（材）。絵が無い役 = 線の印（前の形）----
	{
		static const TCHAR* Keys[3] = { TEXT("Q"), TEXT("E"), TEXT("F") };
		const AXGearCCGameState* G5t = AXGearCCGameState::Get(GetWorld());
		const bool bAlt5 = G5t && (G5t->Rule5t & 1) != 0;   // 🔴 docs/78 §5t: 右クリックの技 = 4 枠目（お手本の 4 枠の幅 = 横 0.302〜0.534）
		const int32 NSl = bAlt5 ? 4 : 3;
		const bool bT32h = G5t && (G5t->TuneBits() & 32) != 0;   // 🔴 docs/78 §5z-15: サポート = 右クリック リペアビーム・Q 加速パネル
		extern bool XGearCCHudBarrageTarget(const UWorld* W, int32 Team, float Now);
		const bool bNoTgt = (FMath::Clamp(int32(Me->RoleIdx), 0, 4) == 3) && G5t && (G5t->TuneBits() & 8) != 0 && !Me->bDead && !XGearCCHudBarrageTarget(GetWorld(), Me->Team, Now);   // 🔴 docs/78 §5z-15: 衛星攻撃の対象なし
		// 🔴 RI1 段 5b A-4（docs/100 §20 の ③）: ノイズの中 = 印が読めない = 衛星攻撃の枠を「使える」に見せない・「対象なし（—）」とも言わない = 第 3 の見え「NO SIGNAL」。嘘の数・嘘の対象は出さない（サーバーはノイズを見ずに決める）
		const bool bNoSig = (FMath::Clamp(int32(Me->RoleIdx), 0, 4) == 3) && G5t && (G5t->TuneBits() & 8) != 0 && !Me->bDead && XGearCCJam::Local();
		extern int32 GXGearCCHudNoSigN;   // 計器（XGearCCHUD.cpp）
		const float SkK = (GH4Live && G5) ? XGearCCCfg::Hud4SkillK() : 1.f;   // 🔴 HUD4b 段 F1（Ric 2026-12-15）: 絵・キーの札・間隔の倍率
		const float S0k = H * (G5 ? 0.080f : 0.100f), P0k = W * (G5 ? (bAlt5 ? 0.058f : 0.078f) : (bAlt5 ? 0.096f : 0.112f)), Ys0k = H * (G5 ? 0.855f : 0.824f);
		const float S = S0k * SkK, Pitch = P0k * SkK, Ys = (SkK == 1.f) ? Ys0k : (Ys0k + S0k + H * 0.030f) - (H * 0.030f * SkK + S);   // キーの札の下の端（枠 + 0.004 + 札 0.026）は前の位置のまま
		if (SkK != 1.f && G5)
		{
			const float Xa = bAlt5 ? W * 0.331f : W * 0.340f, XcL0 = Xa + float(NSl - 1) * P0k, XcL = Xa + float(NSl - 1) * Pitch;
			const float Gap0 = (W * 0.570f - H * 0.040f) - (XcL0 + S0k * 0.5f);   // 前 = 最後の枠と右の丸の間
			GH4RingCx = XcL + S * 0.5f + Gap0 * SkK + H * 0.040f; GH4RingCy = Ys + S * 0.5f;
		}
		else { GH4RingCx = GH4RingCy = -1.f; }   // 最初の版（0.088）は小さく画面の下で散って見えた / 🔴 見え 5 = お手本の 4 枠の幅（横 0.302〜0.534）に 3 枠 → §5t で 4 枠
		const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, 4);
		const int32 ChN = HudCharges(Me, G5t);   // 🔴 VFX の外しの回 B: 壁の個数 = 秒読みの間は始めの数（届いた後は届いた値）
		if (Me->RoleIdx == 1 && G5t)
		{
			const bool bPrePh = G5t->Phase == EXGearCCPhase::PreMatch;
			if (Me->NetSkill.Charges == 0) { ++HudPreN[ChN > 0 ? (bPrePh ? 3 : 4) : 5]; }
			else if ((HudPreLog & 2) == 0)
			{
				HudPreLog |= 2;   // 証人（1 回だけ）
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4-ALLY] 秒読みの仮の値: 壁の個数が届いた = %d ｜ 秒読みを見ていた %d ｜ 試合 %.2f 秒 ｜ 描いた回り = 仮の %d 個 秒読み %d・出撃の後 %d / 0 のまま %d ｜ 口 xgear.CCHudPreFull %d・%s"),
				       int32(Me->NetSkill.Charges), HudPreSeenT >= 0.f ? 1 : 0, G5t->MatchStartTime >= 0.f ? G5t->Elapsed() : -1.f, int32(XGearCC::Skill::WallChargeN), HudPreN[3], HudPreN[4], HudPreN[5], GXGearCCHudPreFull, GetNetMode() == NM_Client ? TEXT("クライアント") : TEXT("手元"));
			}
		}
		for (int32 k = 0; k < NSl; ++k)
		{
			const float Xc0 = G5 ? (bAlt5 ? W * 0.331f : W * 0.340f) + float(k) * Pitch : W * 0.5f + (float(k) - 0.5f * float(NSl - 1)) * Pitch;
			if (k == 0) { LookSkillX0 = Xc0 - S * 0.5f; LookSkillGap = Pitch - S; }   // 🔴 tune7: 自分のパネルの右の端を決める（次のフレームが読む）
			// 🔴 tune2（docs/78 §5z-19）: 押せなかった枠の小さな揺れ = 160 ms・左右に 2 往復して減速で止まる（位置 + 枠の材の「暗くする」の欄 = 透明度だけで見せない・四角の板は重ねない）
			float DenyU = -1.f;
			if (k < 3 && XGearCCCfg::HudDenyFx() != 0 && GetWorld()) { const float Ago = GetWorld()->GetTimeSeconds() - DenyFxAt[k]; if (Ago >= 0.f && Ago < 0.16f) { DenyU = Ago / 0.16f; } }
			if (k == 0 && XGearCCCfg::HudDenyHold() >= 0.f) { DenyU = FMath::Clamp(XGearCCCfg::HudDenyHold(), 0.f, 0.999f); }   // 確かめ: 止めた姿（画素の差を撮る）
			const float Xc = Xc0 + ((DenyU >= 0.f) ? S * 0.07f * FMath::Sin(DenyU * 12.566f) * FMath::Square(1.f - DenyU) : 0.f), Xs = Xc - S * 0.5f;
			const float DenyDim = (DenyU >= 0.f) ? 0.60f * FMath::Square(1.f - DenyU) : 0.f;   // 🔴 監査 tune2_a 破-1: 枠の材の「暗くする」の欄 = 枠の形の内だけが一瞬 暗くなる（四角の板を重ねない）
			FInPlate IpSk;   // 🔴 監査（Ric 2026-11-25 の 4）: 枠の中の秒・印・キーの字 = 板の中（枠 U51 とキーの小札 U88 そのものは自分の群）
			if (k == 3)
			{
				// ---- 🔴 docs/78 §5t: 4 枠目 = 右クリックの技（使える = 明るい / 効いている = 光が回る / ジャマーの攻撃を受けた 3 秒 = 残り秒 / EN の足りない道 = 暗い）----
				const bool bOn = Me->NetSkill.AltOn != 0 || (Ri == 3 && Me->Move && Me->Move->bFlying) || (Ri == 2 && bT32h && Me->BeamAlly != nullptr);
				const float LockS = (Ri == 4) ? FMath::Max(0.f, Me->NetSkill.AltLockUntil - Now) : 0.f;
				const float EnNow = (Ri == 3 && Me->Move) ? Me->Move->FlyEN : float(Me->NetSkill.EN);
				const bool bReadyA = !Me->bDead && (Me->StatusBits & 5) == 0 && LockS <= 0.05f && ((Ri == 2 && !bT32h) ? (EnNow >= Alt::RoadEnCost && Me->NetSkill.AltReady <= Now) : EnNow > 1.f);
				const FString ArtA = FString::Printf(TEXT("U%d"), Ri == 3 ? 46 : (Ri == 0 ? 47 : (Ri == 1 ? 48 : (Ri == 2 ? (bT32h ? 27 : 49) : 50))));   // 🔴 docs/78 §5z-15: サポートの右クリック = リペアビームの絵 U27
				const bool bArtA = HasPart(*ArtA);
				const float SweepA = bOn ? FMath::Fmod(Rt, 1.2f) / 1.2f * 1.6f - 0.3f : -1.f;
				// 🔴 Ric 2026-12-10 20:05: 押している間 = 少し沈む（7% 縮む + 暗く）。押す = 100 ms で減速して沈む / 離す = 150 ms で戻る（docs/92 の動きの決まり = 小さな反応 80〜180 ms・等速にしない）
				static float AltPressK = 0.f;
				const bool bHeldA = GXGearCCHudAltPress != 0 && !Me->bDead && ((PlayerOwner && PlayerOwner->IsInputKeyDown(EKeys::RightMouseButton)) || ((Me->RigSkillMask & 8) != 0 && GetWorld()->GetTimeSeconds() < Me->RigSkillUntil));
				AltPressK = FMath::Clamp(AltPressK + GetWorld()->GetDeltaSeconds() * (bHeldA ? 1.f / 0.10f : -1.f / 0.15f), 0.f, 1.f);
				const float PeA = bHeldA ? 1.f - FMath::Square(1.f - AltPressK) : FMath::Square(AltPressK);
				const float SpA = S * (1.f - 0.07f * PeA), OfA = (S - SpA) * 0.5f;
				if (bHeldA) { ++GXGearCCHudP2N[3]; }
				LSkill(Xs + OfA, Ys + OfA, SpA, bArtA ? FName(*ArtA) : NAME_None, bReadyA ? 0.f : FMath::Clamp(1.f - EnNow / 100.f, 0.f, 1.f), bReadyA ? 1.f : 0.f, 0.f, FMath::Max(bReadyA ? 0.f : 0.55f, 0.24f * PeA), SweepA, 0.f);
				if (!bArtA) { AltGlyph(Ri, Xc, Ys + S * 0.5f, S * 0.27f, bOn ? FLinearColor(1.f, 0.95f, 0.75f) : (bReadyA ? FLinearColor(0.92f, 0.97f, 1.f) : FLinearColor(0.55f, 0.6f, 0.68f)), H / 450.f); }
				if (LockS > 0.05f)
				{
					const FString Ls = FString::Printf(TEXT("%.1f"), LockS);
					const float Sw = Sb * 1.55f * SkK, Tw = LTextW(Canvas, F, Ls, Sw), Tht = LTextH(Canvas, F, Sw);
					LTile(Canvas, Xc - Tw * 0.5f - W * 0.004f, Ys + S * 0.5f - Tht * 0.5f, Tw + W * 0.008f, Tht, FLinearColor(0.f, 0.f, 0.02f, 0.45f));
					LText(Canvas, F, Xc, Ys + S * 0.5f - Tht * 0.5f, Ls, FLinearColor(1.f, 0.66f, 0.90f), Sw, 1);
				}
				const float Kw = H * (G5 ? 0.026f : 0.030f) * SkK, Ky = G5 ? Ys + S + H * 0.004f * SkK : Ys + S - Kw * 0.40f;   // 🔴 HUD4b 段 F1: 札も倍率
				if (GH4Live) { H4Key(Xc, Ky, Kw, bReadyA); }   // 🔴 HUD4: キーの札 = keycap
				else if (G6 && HasPart(TEXT("U88"))) { LPart(TEXT("U88"), 64, Xc - Kw * XGearCCHudPartsGen::U88_Aspect * 0.5f, Ky, Kw * XGearCCHudPartsGen::U88_Aspect, Kw, XGearCCHudPartsGen::U88_Box, 1.f, bReadyA ? 1.f : 0.50f, 0.85f, (GXGearCCHudAuditBad & 1) ? 1.6f : 1.f); }   // 🔴 見え 6: キーの小札 = U88
				else { LGlass(Xc - Kw * 0.5f, Ky, Kw, Kw, Kw * 0.22f, bReadyA ? FLinearColor(0.85f, 0.95f, 1.f, 0.95f) : FLinearColor(0.60f, 0.66f, 0.78f, 0.45f), 0.80f, false); }
				MouseGlyph(Xc, Ky + Kw * 0.5f, Kw * 0.36f, bReadyA ? FLinearColor::White : FLinearColor(0.62f, 0.66f, 0.74f), 1.4f);
				continue;
			}
			const bool bUltReady = (k == 2 && Me->NetSkill.Ult >= 100 && !bNoTgt && !bNoSig);
			const bool bNoSigK = (k == 2 && bNoSig && Me->NetSkill.Ult >= 100 && (Me->StatusBits & 5) == 0);   // 🔴 段 5b A-4
			FString Why;
			bool bReady = false;
			float CdK = 0.f;
			bool bSec = false;
			FLinearColor WhyC = FLinearColor(0.95f, 0.97f, 1.f);
			int32 WhyIcon = -1;   // §5u-3: 見え 4 = 封印・麻痺の字の代わりに状態の印（U43・U41）
			if (Me->bDead) { Why = TEXT(""); }
			else if (Me->StatusBits & 4) { Why = TEXT("封印"); WhyC = StatCol[2]; WhyIcon = 2; }
			else if (Me->StatusBits & 1) { Why = TEXT("麻痺"); WhyC = StatCol[0]; WhyIcon = 0; }
			else if (bNoSigK) { WhyC = FLinearColor(0.72f, 0.76f, 0.84f); }   /* 🔴 段 5b A-4: 字は下の専用の枝が描く（NO SIGNAL）*/
			else if (k == 2 && bNoTgt && Me->NetSkill.Ult >= 100) { Why = TEXT("—"); WhyC = FLinearColor(0.62f, 0.66f, 0.74f); }   /* 🔴 docs/78 §5z-15: たまりは満・対象なし = 使えない */ else if (k == 2) { bReady = bUltReady; CdK = float(Me->NetSkill.Ult) / 100.f; Why = (bUltReady || (G5 && GXGearCCHudRingAlt == 0)) ? FString() : FString::Printf(TEXT("%d%%"), int32(Me->NetSkill.Ult)); WhyC = FLinearColor(1.f, 0.9f, 0.55f); }   // 見え 5 = % は右の円へ
			else if (Me->RoleIdx == 1 && k == 0) { bReady = ChN > 0; if (!bReady) { Why = G5 ? FString() : FString(TEXT("0")); bSec = true; } }   // 批評 1: 0 回でも絵が明るい = 押せると読み違える → 暗く + 0 / p272: 見え 5 = 「×0」の札と二重 = 真ん中の「0」は出さない
			else
			{
				const float RemS = (k == 0 && Me->RoleIdx == 0) ? (Me->Move ? Me->Move->DashCdT : 0.f) : ((k == 0 ? Me->NetSkill.ReadyQ : Me->NetSkill.ReadyE) - Now);
				if (RemS > LookCdPrev[k] + 0.5f) { LookCdTotal[k] = RemS; }
				LookCdPrev[k] = RemS;
				if (RemS > 0.05f) { Why = FString::Printf(TEXT("%.1f"), RemS); bSec = true; CdK = LookCdTotal[k] > 0.1f ? FMath::Clamp(1.f - RemS / LookCdTotal[k], 0.f, 1.f) : 0.f; }
				else { bReady = true; }
			}
			// 🔴 RI1 段 2（DESIGN_ri1.md §14.7）: オーバードライブが効いている間 = E の枠の真ん中に残り秒（金）+ 枠に金の縁（再使用の残りは切れた後に出る）
			bool bOdOn = false;
			if (k == 1 && Me->RoleIdx == 0 && !Me->bDead && (Me->StatusBits & 5) == 0 && (XGearCCCfg::RiOf(GetWorld()) & 1) != 0 && Now < Me->NetSkill.OdUntil && (XGearCCCfg::RiLook() & 4) != 0)   // 🔴 xgear.CCRiLook の 4 = 金の縁と秒
			{
				bOdOn = true;
				Why = FString::Printf(TEXT("%.1f"), Me->NetSkill.OdUntil - Now); bSec = true; WhyC = FLinearColor(1.f, 0.85f, 0.40f); WhyIcon = -1; bReady = false; CdK = 0.f;
			}
			if (bReady && !bLookPrevReady[k]) { LookReadyT[k] = Rt; }
			bLookPrevReady[k] = bReady;
			const float Since = Rt - LookReadyT[k];
			const float Flash = (bReady && Since < 0.35f) ? (1.f - Since / 0.35f) : 0.f;
			float Sweep = -1.f;
			if (bUltReady) { Sweep = FMath::Fmod(Rt, 1.8f) / 1.8f * 1.6f - 0.3f; }
			else if (bReady && Since < 0.35f) { Sweep = Since / 0.35f * 1.4f - 0.2f; }
			const float Dim = (Me->bDead || (Me->StatusBits & 5)) ? 0.75f : (k == 2 && (bNoTgt || bNoSig) && Me->NetSkill.Ult >= 100) ? 0.55f : ((Me->RoleIdx == 1 && k == 0 && ChN == 0) ? 0.6f : 0.f);
			const TCHAR* ArtNew = XGearCCFlow::RoleSkillArtW(GetWorld(), Ri, k);   // 🔴 RI1 段 2b（docs/94 §2.26）: 新しい技の絵 U56〜U58（xgear.CCRi が切 = 前の絵）
			const FString ArtId = ArtNew ? FString(ArtNew) : (Ri == 2 && k == 0 && bT32h) ? FString(TEXT("U49")) : FString::Printf(TEXT("U%d"), 21 + Ri * 3 + k);   // 🔴 docs/78 §5z-15: サポートの Q = 加速パネル（絵は U49）
			const bool bArt = HasPart(*ArtId);
			{
				// 証人: 枠に入れた絵の番号（変わった時だけ・部品が無い = 線の印に落ちた事も書く）
				static FString ArtSeen[3];
				const FString Seen = ArtId + (bArt ? TEXT("") : TEXT("（🔴 部品が無い = 線の印）"));
				if (ArtSeen[k] != Seen) { ArtSeen[k] = Seen; UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-PARTS] 技の絵 役 %d の %s = %s ｜ 名前 %s・口 xgear.CCRi %d"), Ri, k == 0 ? TEXT("Q") : (k == 1 ? TEXT("E") : TEXT("F")), *Seen, XGearCCFlow::RoleSkillW(GetWorld(), Ri, k), XGearCCCfg::RiOf(GetWorld())); }
			}
			LSkill(Xs, Ys, S, bArt ? FName(*ArtId) : NAME_None, (!bReady && CdK > 0.f) ? CdK : 0.f, bReady ? 1.f : 0.f, Flash, FMath::Max(Dim, DenyDim), Sweep, bUltReady ? 1.f : 0.f);
			if (bOdOn)
			{
				RectLog(TEXT("ODEDGE"), TEXT("cont"), Xs - S * 0.03f, Ys - S * 0.03f, S * 1.06f, S * 1.06f);   // 枠の外へ 3% 出る縁 = それ自身が入れ物（奥の手の金の縁と同じ形）
				LPlate(Canvas, Xs - S * 0.03f, Ys - S * 0.03f, S * 1.06f, S * 1.06f, FLinearColor(1.f, 0.85f, 0.40f, 0.f), FLinearColor(1.f, 0.85f, 0.40f, 0.95f), 0.30f);
			}
			if (k == 2 && bUltReady && GXGearCCHudUltPulse != 0 && G5)
			{
				// 🔴 docs/100 §7（Ric 2026-12-10）: 奥の手が満ちた合図 = F の枠に金の縁の脈（丸が右クリックの残量になり、丸の金の脈が無くなった分）。脈 = sine（docs/92 の動きの決まり = 繰り返す脈）
				const float PuU = 0.50f + 0.50f * FMath::Sin(Rt * 5.f);
				RectLog(TEXT("ULTEDGE"), TEXT("cont"), Xs - S * 0.03f, Ys - S * 0.03f, S * 1.06f, S * 1.06f);   // 枠の外へ 3% 出る縁 = それ自身が入れ物（網の監査 c1 U-1）
				LPlate(Canvas, Xs - S * 0.03f, Ys - S * 0.03f, S * 1.06f, S * 1.06f, FLinearColor(1.f, 0.85f, 0.40f, 0.f), FLinearColor(1.f, 0.85f, 0.40f, 0.35f + 0.65f * PuU), 0.30f);
				++GXGearCCHudAllyN[2];
			}
			#if !UE_BUILD_SHIPPING   // 監査 tune2_b 軽い 1: 陰性対照は監査の口（Cheat の印）へ移し、出荷の版に入れない
			if (DenyU >= 0.f && (GXGearCCHudAuditBad & 8)) { LTile(Canvas, Xs, Ys, S, S, FLinearColor(1.f, 0.22f, 0.18f, 0.38f * FMath::Square(1.f - DenyU))); }   // 陰性対照だけ（監査 tune2_a 破-1: 四角の被せは枠の八角の外に出る）
#endif
			if (!bArt)
			{
				const FLinearColor Ic = bUltReady ? FLinearColor(1.f, 0.92f, 0.5f) : (bReady ? FLinearColor(0.92f, 0.97f, 1.f) : FLinearColor(0.55f, 0.6f, 0.68f));
				SkillGlyph(Canvas, Ri, k, Xc, Ys + S * 0.5f, S * 0.27f, Ic, H / 450.f);   // 部品が届いていない = 前の線の印（枠と板は部品）
			}
			// 真ん中の字: 再使用の残り秒（大きく）/ 封印・麻痺 / 奥の手のたまり
			if (G4 && WhyIcon >= 0 && HasPart(StatusIcon(WhyIcon))) { LIcon(Xc, Ys + S * 0.5f, S * 0.46f, StatusIcon(WhyIcon), StatCol[WhyIcon], 0.70f, 1.2f, 0.f, false, 1.f, 0.7f); }
			else if (bNoSigK)
			{
				// 🔴 段 5b A-4: 「読めない」の見え = 暗い敷き + 細い横線（ゆっくり流れる・点滅しない）+ 字 NO / SIGNAL。枠の八角の内に収める（敷きは内へ 14 %・18 %）
				const float Tx0 = Xs + S * 0.14f, Ty0 = Ys + S * 0.18f, Tw0 = S * 0.72f, Th0 = S * 0.64f;
				LTile(Canvas, Tx0, Ty0, Tw0, Th0, FLinearColor(0.f, 0.f, 0.02f, 0.58f));
				const float Ph = FMath::Fmod(Rt * 0.30f, 1.f);
				for (int32 li = 0; li < 4; ++li) { const float Ul = FMath::Fmod(float(li) * 0.25f + Ph, 1.f); LTile(Canvas, Tx0, Ty0 + Th0 * Ul, Tw0, FMath::Max(1.f, H / 1080.f), FLinearColor(0.70f, 0.74f, 0.82f, 0.20f)); }
				const float Sw = FMath::Min(Sb * 0.80f * SkK, Sb * 0.80f * SkK * (Tw0 * 0.94f) / FMath::Max(1.f, LTextW(Canvas, F, TEXT("SIGNAL"), Sb * 0.80f * SkK))), Tht = LTextH(Canvas, F, Sw);
				LText(Canvas, F, Xc, Ys + S * 0.5f - Tht * 1.02f, TEXT("NO"), WhyC, Sw, 1);
				LText(Canvas, F, Xc, Ys + S * 0.5f + Tht * 0.02f, TEXT("SIGNAL"), WhyC, Sw, 1);
				++GXGearCCHudNoSigN;
			}
			else if (!Why.IsEmpty())
			{
				const float Sw = Sb * (bSec ? 1.55f : 1.15f) * SkK, Tw = LTextW(Canvas, F, Why, Sw), Tht = LTextH(Canvas, F, Sw);
				LTile(Canvas, Xc - Tw * 0.5f - W * 0.004f, Ys + S * 0.5f - Tht * 0.5f, Tw + W * 0.008f, Tht, FLinearColor(0.f, 0.f, 0.02f, 0.45f));
				LText(Canvas, F, Xc, Ys + S * 0.5f - Tht * 0.5f, Why, WhyC, Sw, 1);
			}
			if (((Me->RoleIdx == 1) || (Me->RoleIdx == 2 && bT32h && (XGearCCCfg::RiOf(GetWorld()) & 2) == 0)) && k == 0 && !Me->bDead)   // 壁の残りの回数 = 右上の小さな札
			{
				const FString Cs = (Me->RoleIdx == 2) ? FString::Printf(TEXT("%d/%d"), int32(Me->NetSkill.Charges), XGearCC::Tune::PanelMax) : FString::Printf(TEXT("×%d"), ChN);   // 🔴 docs/78 §5z-15: サポート = 置いてあるパネルの枚数
				const float Bs = Sb * 0.95f, Bw2 = LTextW(Canvas, F, Cs, Bs) + W * 0.006f;
				RectLog(TEXT("BADGE"), TEXT("cont"), Xs + S - Bw2 * 0.8f, Ys - H * 0.006f, Bw2, LTextH(Canvas, F, Bs));   // 枠の角に掛ける札（わざと枠から出る）= それ自身が入れ物
				LPlate(Canvas, Xs + S - Bw2 * 0.8f, Ys - H * 0.006f, Bw2, LTextH(Canvas, F, Bs), FLinearColor(0.03f, 0.05f, 0.10f, 0.90f), FLinearColor(0.85f, 0.94f, 1.f, 0.8f), 0.30f);
				LText(Canvas, F, Xs + S - Bw2 * 0.3f, Ys - H * 0.006f, Cs, FLinearColor::White, Bs, 1);
			}
			// キーの札（枠の下の辺にかかる）+ 名前（その下）
			const float Kw = H * (G5 ? 0.026f : 0.030f) * SkK, Ky = G5 ? Ys + S + H * 0.004f * SkK : Ys + S - Kw * 0.40f;   // 🔴 HUD4b 段 F1: 札も倍率   // 見え 5 = お手本どおり枠の下に離して
			if (G5)
			{
				// 🔴 §5v（批評 2 人: 使えるキーの白い札で斜体の Q が「0」に見え E が潰れる）= 暗いガラスの小札に白い字・使える = 縁が光る
				if (GH4Live) { H4Key(Xc, Ky, Kw, bReady); }   // 🔴 HUD4: キーの札 = keycap
				else if (G6 && HasPart(TEXT("U88"))) { LPart(TEXT("U88"), 64, Xc - Kw * XGearCCHudPartsGen::U88_Aspect * 0.5f, Ky, Kw * XGearCCHudPartsGen::U88_Aspect, Kw, XGearCCHudPartsGen::U88_Box, 1.f, bReady ? 1.f : 0.50f, 0.85f, (GXGearCCHudAuditBad & 1) ? 1.6f : 1.f); }   // 🔴 見え 6: キーの小札 = U88
				else { LGlass(Xc - Kw * 0.5f, Ky, Kw, Kw, Kw * 0.22f, bReady ? FLinearColor(0.85f, 0.95f, 1.f, 0.95f) : FLinearColor(0.60f, 0.66f, 0.78f, 0.45f), 0.80f, false); }
				LText(Canvas, F, Xc, Ky + Kw * 0.5f - LTextH(Canvas, F, Sb * 1.0f) * 0.5f, Keys[k], bReady ? FLinearColor::White : FLinearColor(0.62f, 0.66f, 0.74f), Sb * 1.0f * SkK, 1);
			}
			else
			{
			LPlate(Canvas, Xc - Kw * 0.5f, Ky, Kw, Kw, bReady ? FLinearColor(0.88f, 0.93f, 1.f, 0.96f) : FLinearColor(0.22f, 0.24f, 0.30f, 0.92f), FLinearColor(1.f, 1.f, 1.f, 0.f), 0.30f);
			LText(Canvas, F, Xc, Ky + Kw * 0.5f - LTextH(Canvas, F, Sb * 1.0f) * 0.5f, Keys[k], bReady ? FLinearColor(0.03f, 0.04f, 0.07f) : FLinearColor(0.82f, 0.85f, 0.92f), Sb * 1.0f, 1);
			}
			if (!G4) { LText(Canvas, F, Xc, Ky + Kw + H * 0.001f, XGearCCFlow::RoleSkillW(GetWorld(), Me->RoleIdx, k), bReady ? FLinearColor::White : FLinearColor(0.72f, 0.76f, 0.84f), Sb * 0.9f, 1); }   // §5u-3: 見え 4 = スキル名を消す（キーの字だけ）
		}
	}
	// ---- 見え 5: スキルの右の円 = 奥の手（F）の溜まり（お手本の「再使用の円」の所・輪 + %・使える = 金の輪が脈打つ）----
	if (G5 && !Me->bDead)
	{
		const bool bRingK = GH4Live && GH4RingCx > 0.f;   // 🔴 HUD4b 段 F1: スキルを大きくした = 丸は最後の枠から同じ割合で離す（丸の大きさは前のまま）
		const float Cx5 = bRingK ? GH4RingCx : W * 0.570f, Cy5 = bRingK ? GH4RingCy : H * 0.895f, R5 = H * 0.040f;
		// 🔴 Ric 2026-12-10 20:05: 丸 = 右クリックの資源の残量（EN・オペレーターは手元の飛行の EN = 右クリックの枠と同じ出どころ）。口 0 = 奥の手の進み（前）
		const bool bRingAlt = GXGearCCHudRingAlt != 0;
		const float EnRing = (Me->RoleIdx == 3 && Me->Move) ? Me->Move->FlyEN : float(Me->NetSkill.EN);
		const int32 Ult = bRingAlt ? FMath::Clamp(FMath::RoundToInt(EnRing), 0, 100) : FMath::Clamp(int32(Me->NetSkill.Ult), 0, 100);
		const bool bUltOk = !bRingAlt && Ult >= 100;
		const bool bU89 = G6 && HasPart(TEXT("U89"));
		float Ra = R5 * 0.84f;
		if (GH4Live)
		{
			// 🔴 HUD4: 右の丸 = ult_ring（点線の輪・輪の中心と半径 = 生成物の測り）+ すりガラス。溜まりの弧は輪の内（半径 0.80）
			using namespace XGearCCHudPartsGen;
			const float Sr = R5 / FMath::Max(1.f, H4_ULT_Ring[2]);
			H4Part(TEXT("ult_ring"), H4I_ult_ring, Cx5 - H4_ULT_Ring[0] * Sr, Cy5 - H4_ULT_Ring[1] * Sr, Sr);
			Ra = R5 * 0.80f;
		}
		else if (bU89)
		{
			// 🔴 見え 6: 右の円 = ガラスの輪 U89（目盛り 12）。絵の真ん中は完全に抜けている = 暗いガラスの円を敷く（明るい床の上で % が読めない = Ric の決まり）。溜まりの弧は輪の帯の真ん中
			using namespace XGearCCHudPartsGen;
			const float Rd = R5 * U89_DiscR;
			if (!PartHidden(128))
			{
				RectLog(TEXT("DISC89"), TEXT("win"), Cx5 - Rd, Cy5 - Rd, Rd * 2.f, Rd * 2.f);
				LGlass(Cx5 - Rd, Cy5 - Rd, Rd * 2.f, Rd * 2.f, Rd, FLinearColor(0.f, 0.f, 0.f, 0.f), FMath::Max(0.55f, GlassIn()), false);
			}
			LPart(TEXT("U89"), 128, Cx5 - R5, Cy5 - R5, R5 * 2.f, R5 * 2.f, U89_Box, 1.f, 1.f, 0.85f);
			Ra = R5 * (U89_RingIn + U89_RingOut) * 0.5f;
		}
		else
		{
		LGlass(Cx5 - R5, Cy5 - R5, R5 * 2.f, R5 * 2.f, R5, FLinearColor(0.70f, 0.85f, 1.f, 0.35f), 0.55f, false);
		LArc(Cx5, Cy5, R5 * 0.84f, 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.55f), 4.f);
		}
		FInPlate IpUlt;   // 🔴 監査（Ric 2026-11-25 の 4）: 溜まりの弧と % = 輪の板の中
		if (bUltOk) { const float Pu = 0.65f + 0.35f * FMath::Sin(Rt * 5.f); LArc(Cx5, Cy5, Ra, 1.f, FLinearColor(1.f, 0.85f, 0.40f, Pu), 3.5f); }
		else { LArc(Cx5, Cy5, Ra, float(Ult) / 100.f, FLinearColor(0.45f, 0.85f, 1.f, 0.95f), 3.f); }
		const float Sn5 = Sb * 1.20f;   // p272: 単位の % を付けた（最後の批評 =「70」に単位が無い）
		LText(Canvas, F, Cx5, Cy5 - LTextH(Canvas, F, Sn5) * 0.50f, FString::Printf(TEXT("%d%%"), Ult), bUltOk ? FLinearColor(1.f, 0.88f, 0.45f) : FLinearColor::White, Sn5, 1);
		{
			// 記録（10 秒ごと・世界が替わると時刻が 0 へ戻る = 小さくなったら数え直す）
			static double NextP2 = 0.0;
			const double NowP2 = GetWorld()->GetTimeSeconds();
			if (NowP2 < NextP2 - 11.0) { NextP2 = 0.0; }
			if (NowP2 >= NextP2)
			{
				NextP2 = NowP2 + 10.0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 追記 2 の HUD（口: 自分の印 %d・キルログの印 %d・キルログ左 %d・丸 = 右クリック %d・押し込み %d）: 役 %d・丸の値 %d%%（EN %d・奥の手 %d）｜ この 10 秒: 自分のパネルの印（部品）%d・キルログの印（部品）%d・キルログの行（左）%d・右クリックを押していたフレーム %d"),
					GXGearCCHudSelfMark, GXGearCCHudFeedMark, GXGearCCHudFeedLeft, GXGearCCHudRingAlt, GXGearCCHudAltPress, int32(Me->RoleIdx), Ult, int32(Me->NetSkill.EN), int32(Me->NetSkill.Ult),
					GXGearCCHudP2N[0], GXGearCCHudP2N[1], GXGearCCHudP2N[2], GXGearCCHudP2N[3]);
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 色と味方の印（口: 実際の色 %d・味方の印 %d・奥の手の脈 %d）: 青で描くチーム = %s・自チーム = %s ｜ この 10 秒: 味方の列の印（部品）%d・味方の名札の印（部品）%d・奥の手の脈 %d フレーム"), XGearCCCfg::TeamColorAbs() ? 1 : 0, GXGearCCHudAllyMark, GXGearCCHudUltPulse, XGearCCCfg::BlueTeamNow() == 0 ? TEXT("A") : TEXT("B"), XGearCCCfg::TeamIsBlue(Me->Team, Me->Team) ? TEXT("青") : TEXT("赤"), GXGearCCHudAllyN[0], GXGearCCHudAllyN[1], GXGearCCHudAllyN[2]);
				GXGearCCHudAllyN[0] = GXGearCCHudAllyN[1] = GXGearCCHudAllyN[2] = 0;
				GXGearCCHudP2N[0] = GXGearCCHudP2N[1] = GXGearCCHudP2N[2] = GXGearCCHudP2N[3] = 0;
			}
		}
	}
	// ---- 状態（名前 + 残り秒 + 状態の印 U41〜U45）= スキルの枠の上の短い札（自機を隠さない）----
	//   🔴 β P2: 5 つ目 = 見られている（U45・NetSkill.SeenBits = 持ち主だけ）。秒は出さない（減速と同じ = 間だけ）。色 = 淡い桃（ほかの 4 色と別・赤を使わない = 敵の色と混ぜない）
	// 🔴 網の監査 f D-2（tune4 の 2 つ目の追記）: 札はビット 1（印）・2（ドローンが張り付いた）だけ = 4（ドローンに狙われて近い・docs/78 §5z-26）は音だけ（札の文と中身が合わない・Ric の判定 ④ の外）
	if (!Me->bDead && ((Me->StatusBits & (15 | 128)) != 0 || (Me->NetSkill.SeenBits & 3) != 0))
	{
		auto Left = [&](float Until) { return Until - Now; };
		struct FRow { FString S; int32 Kind; };
		TArray<FRow> Rows;
		if (Me->StatusBits & 1) { const float L = Left(Me->NetSkill.StunUntil); Rows.Add({ L > 0.05f ? FString::Printf(TEXT("麻痺 %.1f 秒・舵が効かない"), L) : FString(TEXT("麻痺・舵が効かない")), 0 }); }
		if (Me->StatusBits & 2) { Rows.Add({ FString(TEXT("減速・ビームか区画の内に居る間")), 1 }); }
		if (Me->StatusBits & 128) { Rows.Add({ (Me->Move && Me->Move->bStakeTouchStep) ? FString(TEXT("減速・スローフィールドの上")) : FString::Printf(TEXT("減速・あと %.1f 秒"), Me->Move ? Me->Move->StakeSlowLeftSec() : 0.f), 1 }); }   // 🔴 RI1 段 2（§14.5）・段 2b: 場の上に居る間 = 秒なし / 出た後 = 残りの 2.0 → 0
		if (Me->StatusBits & 4) { const float L = Left(Me->NetSkill.SealUntil); Rows.Add({ L > 0.05f ? FString::Printf(TEXT("封印 %.1f 秒・スキル不可"), L) : FString(TEXT("封印・スキル不可")), 2 }); }
		if (Me->StatusBits & 8) { const float L = Left(Me->NetSkill.BreakUntil); Rows.Add({ L > 0.05f ? FString::Printf(TEXT("破甲 %.1f 秒・被ダメージ +25%%"), L) : FString(TEXT("破甲・被ダメージ +25%")), 3 }); }
		if ((Me->NetSkill.SeenBits & 3) != 0) { Rows.Add({ FString((Me->NetSkill.SeenBits & 2) ? TEXT("見られている・ドローン") : TEXT("見られている・位置が相手に")), 4 }); }
		const FLinearColor SeenCol(1.0f, 0.66f, 0.90f);
		auto KCol = [&](int32 Kd) { return Kd == 4 ? SeenCol : StatCol[Kd]; };
		if (G4)
		{
			// 🔴 §5u-1・§5u-3: 状態 = ガラスの板 1 枚に「状態の印 + 残り秒」だけ（言葉なし）。見られている = U45（ドローン = 印の周りに脈打つ輪）
			struct FIt { int32 Kind; float Left; };
			TArray<FIt> Its;
			if (Me->StatusBits & 1) { Its.Add({ 0, Left(Me->NetSkill.StunUntil) }); }
			if (Me->StatusBits & 2) { Its.Add({ 1, -1.f }); } else if (Me->StatusBits & 128) { Its.Add({ 1, (Me->Move && !Me->Move->bStakeTouchStep) ? Me->Move->StakeSlowLeftSec() : -1.f }); }   /* 🔴 RI1 段 2・段 2b: 場の減速 = 同じ印（場の上 = 秒なし・出た後 = 残り秒）*/
			if (Me->StatusBits & 4) { Its.Add({ 2, Left(Me->NetSkill.SealUntil) }); }
			if (Me->StatusBits & 8) { Its.Add({ 3, Left(Me->NetSkill.BreakUntil) }); }
			if ((Me->NetSkill.SeenBits & 3) != 0) { Its.Add({ 4, -1.f }); }
			const float Ig = H * (G5 ? 0.030f : 0.034f), Sn = Sb * (G5 ? 1.15f : 1.35f), Gap = W * 0.010f, Pgh = H * (G5 ? 0.042f : 0.048f), Yg = H * (G5 ? 0.806f : 0.768f);   // 見え 5 = スキルの並びのすぐ上
			TArray<float> Wg; TArray<FString> Ng; float Tg = 0.f;
			for (const FIt& It : Its)
			{
				const FString Nn = It.Left > 0.05f ? FString::Printf(TEXT("%.1f"), It.Left) : FString();
				const float Wd = Ig + (Nn.IsEmpty() ? 0.f : W * 0.004f + LTextW(Canvas, F, Nn, Sn));
				Ng.Add(Nn); Wg.Add(Wd); Tg += Wd;
			}
			Tg += Gap * float(FMath::Max(0, Its.Num() - 1));
			const float Pgw = Tg + H * 0.030f, Pgx = W * (G5 ? 0.455f : 0.5f) - Pgw * 0.5f;   // 見え 5 = スキルと円の並びの真ん中（枠 0.3175〜円 0.5925）
			const FLinearColor E0 = Its.Num() > 0 ? KCol(Its[0].Kind) : GlassEdge;
			LGlass(Pgx, Yg, Pgw, Pgh, H * 0.010f, FLinearColor(E0.R, E0.G, E0.B, 0.60f));
			float Xg = Pgx + H * 0.015f;
			for (int32 i = 0; i < Its.Num(); ++i)
			{
				FInPlate IpSt;   // 🔴 監査: 状態の印・秒・輪 = 状態の札（ガラス）の中
				const FLinearColor Cs = KCol(Its[i].Kind);
				const float Cxg = Xg + Ig * 0.5f, Cyg = Yg + Pgh * 0.5f;
				if (HasPart(StatusIcon(Its[i].Kind))) { LIcon(Cxg, Cyg, Ig, StatusIcon(Its[i].Kind), Cs, 0.70f, 1.2f, 0.f, false, 1.f, 0.6f); }
				else { GlyphDiamond(Cxg, Cyg, Ig * 0.4f, Cs, 2.f); }
				if (Its[i].Kind == 4 && (Me->NetSkill.SeenBits & 2)) { const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 9.f)); LArc(Cxg, Cyg, Ig * 0.64f, 1.f, FLinearColor(Cs.R, Cs.G, Cs.B, Pu), 2.f); }
				if (!Ng[i].IsEmpty()) { LText(Canvas, F, Xg + Ig + W * 0.004f, Cyg - LTextH(Canvas, F, Sn) * 0.5f, Ng[i], Lift(Cs, 0.25f), Sn, 0); }
				Xg += Wg[i] + Gap;
			}
			if (Its.Num() > 0 && Its[0].Kind < 4)   // 画面の縁の帯 = 操作に効く状態だけ（見られているは出さない）= 見え 3 と同じ
			{
				const FLinearColor Ce = StatCol[Its[0].Kind];
				const float Pu = 0.55f + 0.25f * FMath::Sin(Rt * 6.f);
				LTile(Canvas, 0.f, H * 0.20f, W * 0.006f, H * 0.60f, FLinearColor(Ce.R, Ce.G, Ce.B, Pu));
				LTile(Canvas, W * 0.994f, H * 0.20f, W * 0.006f, H * 0.60f, FLinearColor(Ce.R, Ce.G, Ce.B, Pu));
			}
		}
		else
		{
		const float Sc = Sb * 1.45f, Th = LTextH(Canvas, F, Sc), Ic = Th * 1.05f;   // 🔴 Ric 2026-11-24: 名札の絵は撤廃 = 状態の札は縁の光る板だけ
		float Tot = 0.f;
		TArray<float> Ws;
		for (const FRow& R : Rows) { const float Wd = LTextW(Canvas, F, R.S, Sc) + W * 0.020f + Ic; Ws.Add(Wd); Tot += Wd + W * 0.006f; }
		float X = W * 0.5f - Tot * 0.5f;
		const float Yr = H * 0.772f;
		if (Rows.Num() > 0 && Rows[0].Kind < 4)   // 画面の縁の帯 = 操作に効く状態だけ（見られているは出さない）
		{
			const FLinearColor Ce = StatCol[Rows[0].Kind];
			const float Pu = 0.55f + 0.25f * FMath::Sin(Rt * 6.f);
			LTile(Canvas, 0.f, H * 0.20f, W * 0.006f, H * 0.60f, FLinearColor(Ce.R, Ce.G, Ce.B, Pu));
			LTile(Canvas, W * 0.994f, H * 0.20f, W * 0.006f, H * 0.60f, FLinearColor(Ce.R, Ce.G, Ce.B, Pu));
		}
		for (int32 i = 0; i < Rows.Num(); ++i)
		{
			const FLinearColor Cs = KCol(Rows[i].Kind);
			LPlate(Canvas, X, Yr, Ws[i], Th + H * 0.010f, FLinearColor(Cs.R * 0.16f, Cs.G * 0.16f, Cs.B * 0.16f, 0.80f), FLinearColor(Cs.R, Cs.G, Cs.B, 0.95f), 0.30f);
			if (HasPart(StatusIcon(Rows[i].Kind))) { LIcon(X + W * 0.006f + Ic * 0.5f, Yr + (Th + H * 0.010f) * 0.5f, Ic, StatusIcon(Rows[i].Kind), Cs, 0.70f, 1.2f); }
			LText(Canvas, F, X + Ic + W * 0.010f + (Ws[i] - Ic - W * 0.010f) * 0.5f, Yr + H * 0.004f, Rows[i].S, Lift(Cs, 0.25f), Sc, 1);
			X += Ws[i] + W * 0.006f;
		}
		}   // G4 でない（見え 3 の札）
		if (Rt - LookStatusLogT >= 1.f)
		{
			LookStatusLogT = Rt;
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 状態の残り（持ち主だけ）: 欄 %d ｜ 麻痺の終わりまで %.1f・封印 %.1f・破甲 %.1f 秒 ｜ 見られている %d（1 印・2 ドローン）"), int32(Me->StatusBits), Left(Me->NetSkill.StunUntil), Left(Me->NetSkill.SealUntil), Left(Me->NetSkill.BreakUntil), int32(Me->NetSkill.SeenBits));
		}
	}
	// ---- 倒された時: 下 3 分の 1 の板（前の見えと同じ）----
	if (Me->bDead && G->Phase != EXGearCCPhase::Ended)
	{
		const float RemR = Me->NetSkill.RespawnAt - Now;
		FString Killer;
		for (int32 i = G->KillFeed.Num() - 1; i >= 0; --i)
		{
			const FXGearCCKillRow& K = G->KillFeed[i];
			if (K.Victim == Me->NameTag && Now - K.Time < 20.f) { Killer = K.Killer; break; }
		}
		const FString Line2 = RemR > 0.05f ? FString::Printf(TEXT("復帰まで %.0f 秒 — 拠点から出る"), FMath::CeilToFloat(RemR)) : FString(TEXT("復帰を待っている"));
		const bool bDeadOldHide = GH4RespTop && GXGearCCH4DeadOld == 0;   // 🔴 HUD4i 直し ③
		if (GH4RespTop) { if (bDeadOldHide) { ++GDeadOldSkipped; } else { ++GDeadOldDrawn; } }
		if (GH4RespTop && FPlatformTime::Seconds() - GDeadOldLogT >= 2.0)
		{
			GDeadOldLogT = FPlatformTime::Seconds();
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 倒された時の前の板（リスポーンの画面の下）: %s（xgear.CCH4DeadOld %d）｜ 累計 = 描いたフレーム %d・描かなかったフレーム %d"), bDeadOldHide ? TEXT("描かない") : TEXT("🔴 描いた（前の作り）"), GXGearCCH4DeadOld, GDeadOldDrawn, GDeadOldSkipped);
		}
		if (XGearCCCfg::Hud3Live() && !GH4RespTop) { DrawH3Respawn(Me, G, RemR); }
		else if (bDeadOldHide) { }   // 🔴 HUD4 段 C: リスポーン待ちの画面が出ている間は段 A の輪を描かない   // 🔴 tune6 段 4b: 円のゲージ
		else if (G4)
		{
			// 🔴 §5u-1・§5u-3: 倒された時 = ガラスの板に「砕けた結晶の印 + 復帰までの秒（大きく）+ 倒した相手の紋章（相手の色）」= 言葉なし
			const float Pw = W * (G5 ? 0.160f : 0.200f), Ph = H * (G5 ? 0.085f : 0.110f), Px = W * 0.5f - Pw * 0.5f, Py = H * (G5 ? 0.700f : 0.655f);   // 見え 5 = 小さく
			LGlass(Px, Py, Pw, Ph, H * 0.014f, FLinearColor(Hot.R, Hot.G, Hot.B, 0.70f));
			FInPlate IpDead;   // 🔴 監査: 倒された時の板の中身（砕けた結晶・復帰の秒・倒した相手の印）
			const float Cyd = Py + Ph * 0.5f, Isd = Ph * 0.62f;
			if (HasPart(TEXT("U65"))) { LIcon(Px + Ph * 0.55f, Cyd, Isd, TEXT("U65"), FLinearColor(1.f, 0.62f, 0.30f, 1.f), 0.90f, 1.f, 0.f, false, 1.f, 0.8f); }
			const float Snd = Sb * (G5 ? 2.6f : 3.2f);
			LText(Canvas, F, W * 0.5f, Cyd - LTextH(Canvas, F, Snd) * 0.52f, FString::Printf(TEXT("%d"), FMath::Max(0, FMath::CeilToInt(RemR))), FLinearColor::White, Snd, 1);
			if (!Killer.IsEmpty())
			{
				int32 Kr = -1;
				for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->NameTag == Killer) { Kr = It->RoleIdx; break; } }
				if (Kr >= 0 && HasPart(RoleEmblem(Kr))) { LIcon(Px + Pw - Ph * 0.55f, Cyd, Isd, RoleEmblem(Kr), XGearCCCfg::TeamColor(1 - Mine, Mine), 0.55f, 1.1f, 0.f, false, 1.f, 0.6f); }
			}
		}
		else
		{
		const float Pw = W * 0.36f, Ph = H * 0.150f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.650f;   // 批評 1（役 B）: 中央の域の下半分に入った（0.60）→ 下へ・低く
		LPlate(Canvas, Px, Py, Pw, Ph, FLinearColor(0.07f, 0.015f, 0.015f, 0.72f), FLinearColor(Hot.R, Hot.G, Hot.B, 0.95f), 0.14f);   // 🔴 Ric 2026-11-24: 警告の帯の絵は撤廃 = 縁の光る板
		LText(Canvas, F, W * 0.5f, Py + H * 0.006f, TEXT("撃破された"), Hot, Sb * 2.2f, 1);
		LText(Canvas, F, W * 0.5f, Py + H * 0.062f, Line2, FLinearColor::White, Sb * 1.4f, 1);
		if (!Killer.IsEmpty()) { LText(Canvas, F, W * 0.5f, Py + H * 0.104f, FString::Printf(TEXT("あなたを倒した相手: %s"), *Killer), Lift(XGearCCCfg::TeamColor(1 - Mine, Mine), 0.4f), Sb * 1.1f, 1); }
		}   // G4 でない（見え 3 の板）
		if (Rt - LookDeadLogT >= 2.f)
		{
			LookDeadLogT = Rt;
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 倒された時の帯: 復帰まで %.1f 秒（持ち主だけの計器）"), RemR);
		}
	}
	// 計器: 部品の見え（10 秒ごと 1 行 = 在る部品・無い部品・描いた部品の数）
	if (Rt - PartsLogT >= 10.f)
	{
		PartsLogT = Rt;
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-PARTS] 部品の見え（xgear.CCHudLook 3）: 役 %s ｜ 部品 在る %d・無い %d（無い所は前の線と面の形）｜ 前のフレームで描いた部品 %d"),
		       Roles[FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1)].Key, UXGearCCHudWidget::PartsLoaded(), UXGearCCHudWidget::PartsMissing(), HudW ? HudW->NumPartDraws() : -1);
	}
}

// ════════════════════════════════════════════════════════════════════════════════════════════════
// 🔴 β P2（Ric 2026-11-24・docs/78 §5u・xgear.CCHudLook 4）: ガラスの見え
//   §5u-1 上の部品（点・時計・コアとサブの札・味方の一覧・撃破の列）に細い枠（9 スライスで伸ばした枠の絵 = 2026-11-24 に撤廃）を当てない
//         → ガラスの板（後ろをぼかす・半透明・縁に細い光 = 板の内側）。ぼかしの数を抑えるため塊ごとに 1 枚
//   §5u-2 書体 = 書体の組（xgear.CCHudFontSet）・数字は斜めの Bold で桁が同じ幅（IsNumStr の字は自動で数字の字）
//   §5u-3 言葉 → 印と色（味方 / 相手 → チームの色・拠点 → 拠点の印・制圧 → 輪のゲージ + %・終盤まで → 砂時計 + 時計・
//         ロール名 → 紋章・「撃破」→ 砕けた結晶の印・名前は味方の一覧と味方の札（45 m の内）だけ）
//   左下の自機の板・スキルの枠・地図 = Ric の合格のまま（🔴 2026-11-24: 自機の板の枠の絵は撤廃 = 見え 4 の左下は縁の光る板）
// ════════════════════════════════════════════════════════════════════════════════════════════════
bool AXGearCCHUD::LookIsGlass() const { return GL != nullptr && G4; }

bool AXGearCCHUD::LookIconAt(float Cx, float Cy, float S, const TCHAR* Id, const FLinearColor& Col, float TintK, float Alpha, bool bOver)
{
	if (!GL || !HasPart(Id)) { return false; }
	LIcon(Cx, Cy, S, Id, Col, TintK, 1.15f, 0.f, bOver, Alpha, 0.7f);
	return true;
}

void AXGearCCHUD::LookTagAt(float Xc, float Yb, int32 RoleI, const FString& Name, const FLinearColor& Col, int32 MarkTeam)
{
	// 機体の上の札（§5u-3）= 紋章（役 = 字の代わり・チームの色）+ 名前（細い書体・空 = 紋章だけ）を横に並べる。Yb = 札の下の端
	const float H = Canvas->ClipY;
	const float Es = H * 0.026f, Px = FMath::Max(LookNamePx(), 9.f);
	const float Tw = Name.IsEmpty() ? 0.f : UXGearCCHudWidget::MeasurePx(Name, Px, 1).X, Gap = Name.IsEmpty() ? 0.f : H * 0.004f;
	float X0 = Xc - (Es + Gap + Tw) * 0.5f;
	const float Cy = FMath::Max(Yb - Es * 0.55f, H * 0.02f);
	{
		// 🔴 §5v-3（Ric の画: 右の端で味方の名札が「HARRO」と切れた）= 札の箱ごと画面の内へ寄せる（見え 5・xgear.CCHudTagClamp 0 = 寄せない = 陰性対照）
		const float Wsc = Canvas->ClipX, Mg = Wsc * 0.006f, Tot = Es + Gap + Tw;
		if (X0 < Mg || X0 + Tot > Wsc - Mg)
		{
			if (G5 && GXGearCCHudTagClamp != 0) { X0 = FMath::Clamp(X0, Mg, Wsc - Mg - Tot); ++LookTagClampN; }
			else if (X0 < 0.f || X0 + Tot > Wsc) { ++LookTagCrossN; }
		}
	}
	const int32 Ri = FMath::Clamp(RoleI, 0, RoleCount() - 1);
	// 🔴 tune7（Ric 2026-12-11 17:30）: 味方の頭上の名札 = デフォルメの機体の画 + チームの色の小さなひし形の枠（画が無い・xgear.CCHudChibi のビット 8 を切った = 下の今の印）
	const TCHAR* C5bT = nullptr; const TCHAR* C5fT = nullptr;
	const bool b5T = XGearCCCfg::Hud3Live() && MarkTeam >= 0 && H3Chibi5(Ri, 8, C5bT, C5fT);
	const TCHAR* ChbT = (XGearCCCfg::Hud3Live() && MarkTeam >= 0) ? H3ChibiId(Ri, 8) : nullptr;
	if (XGearCCCfg::Hud4Live() && MarkTeam >= 0) { H4Img(H4ChipNm(Ri, XGearCCCfg::TeamIsBlue(MarkTeam, XGearCCCfg::LocalTeam(GetWorld()))), X0 + Es * 0.5f, Cy, Es * 1.32f, Col.A); ++GH4N[5]; }   // 🔴 HUD4（Ric 2026-12-14 02:02）: 味方の名札 = ロゴの札 chip/（自チームの色）
	else if (b5T) { const float ThT = FMath::Max(1.5f, H * 0.0018f), R5 = Es * 0.66f; H3Chibi5At(C5bT, X0 + Es * 0.5f, Cy, R5, Col.A); GlyphDiamond(X0 + Es * 0.5f, Cy, R5, Col, ThT); H3Chibi5At(C5fT, X0 + Es * 0.5f, Cy, R5, Col.A, 1.f, true); ++GH3ChibiN[3]; }   // 🔴 v5: 地 → 枠の線 → 機首の側（線の上の層）
	else if (ChbT) { const float ThT = FMath::Max(1.5f, H * 0.0018f); H3ChibiAt(ChbT, X0 + Es * 0.5f, Cy, Es * 0.66f, Col.A); GlyphDiamond(X0 + Es * 0.5f, Cy, Es * 0.66f + ThT * 0.5f, Col, ThT); ++GH3ChibiN[3]; }   // 枠の線の内側の縁 = 画の縁
	else if (GXGearCCHudAllyMark != 0 && MarkTeam >= 0 && XGearCCHudMarkAt(HudMarkPart(MarkTeam, XGearCCCfg::LocalTeam(GetWorld()), Ri), X0 + Es * 0.5f, Cy, Es * 1.30f, Col.A)) { ++GXGearCCHudAllyN[1]; }   // 🔴 docs/100 §7: 味方の名札の印 = ひし形の部品の印（自チームの色の版）
	else if (HasPart(RoleEmblem(Ri))) { LIcon(X0 + Es * 0.5f, Cy, Es, RoleEmblem(Ri), Col, 0.55f, 1.15f, 0.f, false, Col.A, 0.75f); }
	else { LName(X0 + Es * 0.5f, Cy - Px * 0.65f, LookRoleGlyph(Ri), Col, Px, 1); }
	if (!Name.IsEmpty()) { LName(X0 + Es + Gap, Cy - Px * 0.65f, Name, Col, Px, 0); }
}

void AXGearCCHUD::LookKillPopAt(float Cx, float Cy, const FString& Victim, int32 VictimTeam, int32 Mine)
{
	// 撃破（相手の位置に出せない時の中央下）= 小さいガラスの板に「砕けた結晶 + 倒した相手の紋章」（「撃破」の字と名前は出さない）
	const float H = Canvas->ClipY;
	int32 Ro = -1;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (!Victim.IsEmpty() && It->NameTag == Victim) { Ro = It->RoleIdx; break; } }
	const float Is = H * (G5 ? 0.034f : 0.040f), Pw = Is * 2.f + H * 0.040f, Ph = H * (G5 ? 0.048f : 0.056f);
	LGlass(Cx - Pw * 0.5f, Cy - Ph * 0.5f, Pw, Ph, H * 0.010f, FLinearColor(1.f, 0.62f, 0.30f, 0.65f));
	if (HasPart(TEXT("U65"))) { LIcon(Cx - Is * 0.55f, Cy, Is, TEXT("U65"), FLinearColor(1.f, 0.62f, 0.30f, 1.f), 0.90f, 1.f, 0.f, false, 1.f, 0.7f); }
	if (GXGearCCHudFeedMark != 0 && XGearCCHudMarkAt(HudMarkPart(VictimTeam, Mine, Ro), Cx + Is * 0.60f, Cy, Is * 1.10f, 0.9f)) { ++GXGearCCHudP2N[1]; }   // 🔴 Ric 2026-12-10: 倒された側の印 = 部品の印
	else if (Ro >= 0 && HasPart(RoleEmblem(Ro))) { LIcon(Cx + Is * 0.60f, Cy, Is * 0.9f, RoleEmblem(Ro), XGearCCCfg::TeamColor(VictimTeam, Mine), 0.55f, 0.8f, 0.f, false, 0.9f, 0.6f); }
}

void AXGearCCHUD::DrawGlassTop(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f), Rt = GetWorld()->GetTimeSeconds();
	const int32 Mine = Me->Team, Theirs = 1 - Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine), CT = XGearCCCfg::TeamColor(Theirs, Mine);
	const float Rem = (G->MatchStartTime >= 0.f) ? G->Remaining() : G->MatchLengthSec;
	const bool bEndg = G->Phase == EXGearCCPhase::Endgame, bOver = G->Phase == EXGearCCPhase::Overtime;
	// ---- 板 1 枚（後ろをぼかす）: 1 段目 = 点・時計・点 / 2 段目 = サブ 1・コア・サブ 2 の印 ----
	const float Pw = W * 0.320f, Ph = H * 0.100f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.010f;   // p266: 0.30 → 0.32（拠点の印の間隔を広げた分）
	LGlass(Px, Py, Pw, Ph, H * 0.012f);
	// 時計の内の板（ぼかさない・少し濃い = 時計が 2 つの点の間で 1 目で読める）
	const float Cw = W * 0.076f, Ch = H * 0.050f, Cy0 = Py + H * 0.007f;
	LGlass(W * 0.5f - Cw * 0.5f, Cy0, Cw, Ch, H * 0.008f, FLinearColor(1.f, 1.f, 1.f, 0.16f), 0.30f, false);
	// 点（チームの色 = 「味方」「相手」の字の代わり）
	const float Sc = Sb * 2.4f, Ys = Cy0 + Ch * 0.5f - LTextH(Canvas, F, Sc) * 0.52f;
	LText(Canvas, F, W * 0.5f - Cw * 0.5f - W * 0.012f, Ys, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Mine))), Lift(CM, 0.30f), Sc, 2);
	LText(Canvas, F, W * 0.5f + Cw * 0.5f + W * 0.012f, Ys, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Theirs))), Lift(CT, 0.30f), Sc, 0);
	// 点の棒（勝利の点まで）= 時計の脇から外へ満ちる・細い
	{
		const float Tg = FMath::Max(1.f, G->TargetScore), Gy = Cy0 + Ch + H * 0.004f, Gh = H * 0.004f;
		const float In = W * 0.5f - Cw * 0.5f - W * 0.004f, Out = Px + W * 0.014f, Len = In - Out;
		const float Km = FMath::Clamp(G->Score(Mine) / Tg, 0.f, 1.f), Kt = FMath::Clamp(G->Score(Theirs) / Tg, 0.f, 1.f);
		LTile(Canvas, Out, Gy, Len, Gh, FLinearColor(0.f, 0.f, 0.02f, 0.45f));
		LTile(Canvas, In - Len * Km, Gy, Len * Km, Gh, FLinearColor(CM.R, CM.G, CM.B, 0.95f));
		const float In2 = W * 0.5f + Cw * 0.5f + W * 0.004f;
		LTile(Canvas, In2, Gy, Len, Gh, FLinearColor(0.f, 0.f, 0.02f, 0.45f));
		LTile(Canvas, In2, Gy, Len * Kt, Gh, FLinearColor(CT.R, CT.G, CT.B, 0.95f));
	}
	// 時計
	const FLinearColor ClockC = bOver ? Hot : (bEndg ? Amber : FLinearColor::White);
	const float Ck = Sb * 2.5f;
	LText(Canvas, F, W * 0.5f, Cy0 + Ch * 0.5f - LTextH(Canvas, F, Ck) * 0.52f, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, Ck, 1);
	// ---- 2 段目: 拠点の印（持ち主の色）+ 制圧の輪（進み）+ 制圧の % ・ 争奪 = 琥珀の輪が脈打つ ----
	const float Yi = Py + Ph - H * 0.023f, Is = H * 0.030f, Rr = Is * 0.72f;
	auto Site = [&](float Xc, const TCHAR* Id, int32 Num, int8 Own, int8 Cap, float Pg, bool bContest)
	{
		const FLinearColor Oc = Own == Mine ? CM : (Own == Theirs ? CT : FLinearColor(0.80f, 0.83f, 0.90f, 1.f));
		const bool bCap = Cap >= 0 && Own != Cap && Pg > 0.f && !bContest;
		LArc(Xc, Yi, Rr, 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.55f), 4.f);
		if (bContest) { const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f)); LArc(Xc, Yi, Rr, 1.f, FLinearColor(Amber.R, Amber.G, Amber.B, Pu), 2.5f); }
		else if (bCap) { const FLinearColor Cc = XGearCCCfg::TeamColor(Cap, Mine); LArc(Xc, Yi, Rr, Pg, FLinearColor(Cc.R, Cc.G, Cc.B, 0.98f), 2.5f); }
		else if (Own >= 0) { LArc(Xc, Yi, Rr, 1.f, FLinearColor(Oc.R, Oc.G, Oc.B, 0.60f), 1.5f); }
		const FLinearColor Ic = bContest ? Amber : Oc;
		if (HasPart(Id)) { LIcon(Xc, Yi, Is, Id, Ic, 0.85f, 1.15f, 0.f, false, 1.f, 0.6f); }
		else { GlyphDiamond(Xc, Yi, Is * 0.40f, Ic, 2.f); }
		if (Num > 0) { LText(Canvas, F, Xc - Rr - W * 0.003f, Yi - LTextH(Canvas, F, Sb * 0.80f) * 0.5f, FString::Printf(TEXT("%d"), Num), FLinearColor(0.80f, 0.84f, 0.92f, 0.85f), Sb * 0.80f, 2); }
		if (bCap)
		{
			const FLinearColor Cc = Lift(XGearCCCfg::TeamColor(Cap, Mine), 0.30f);
			LText(Canvas, F, Xc + Rr + W * 0.004f, Yi - LTextH(Canvas, F, Sb * 0.95f) * 0.5f, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Pg * 100.f)), Cc, Sb * 0.95f, 0);
		}
	};
	// p266: 間隔 ±0.068 → ±0.080（b265 の決着の枚でコアの「47%」とサブ 2 の番号「2」が詰まって「47%2」に読めた）
	Site(W * 0.5f - W * 0.080f, TEXT("U63"), 1, G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
	Site(W * 0.5f, TEXT("U62"), 0, G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
	Site(W * 0.5f + W * 0.080f, TEXT("U63"), 2, G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);
	// ---- 板の下: 相の印（砂時計）+ 終盤までの時計（板を作らない = 字の暗い縁で読む）。帯が出ている間は出さない ----
	if (!bLookBannerOn)
	{
		const float ToEnd = G->EndgameAtSec - G->Elapsed(), Yp = Py + Ph + H * 0.008f, Gr = H * 0.0095f;
		const float Sc2 = Sb * 1.15f, Th2 = LTextH(Canvas, F, Sc2);
		if (G->Phase == EXGearCCPhase::Playing && G->MatchStartTime >= 0.f && ToEnd > 0.f)
		{
			const FLinearColor C = ToEnd <= 20.f ? Amber : FLinearColor(0.82f, 0.87f, 0.96f, 1.f);
			const FString S = FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(ToEnd) / 60, FMath::FloorToInt(ToEnd) % 60);
			FBigNum Bn;   // 🔴 Ric 2026-11-25（docs/78 §5z）: 上の大きな数字（拠点の残り時間 = 終盤までの時計）= Kanit
			const float Tw = LTextW(Canvas, F, S, Sc2), X0 = W * 0.5f - (Gr * 2.f + W * 0.005f + Tw) * 0.5f;
			GlyphHourglass(X0 + Gr, Yp + Th2 * 0.5f, Gr, C, 2.f);
			LText(Canvas, F, X0 + Gr * 2.f + W * 0.005f, Yp, S, C, Sc2, 0);
		}
		else if (bEndg) { GlyphHourglass(W * 0.5f, Yp + Th2 * 0.5f, Gr, Amber, 2.5f); }
		else if (bOver) { const float Pu = 0.6f + 0.4f * FMath::Sin(Rt * 6.f); GlyphHourglass(W * 0.5f, Yp + Th2 * 0.5f, Gr, FLinearColor(Hot.R, Hot.G, Hot.B, Pu), 2.5f); }
	}
}

void AXGearCCHUD::DrawGlassAllies(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	const float H = Canvas->ClipY, W = Canvas->ClipX;
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine);
	TArray<AXGearCCPawn*> Al;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(MyTs && MyTs->Decoys.Contains(*It)) && It->MaxHP > 0.f) { Al.Add(*It); } }
	Al.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.NameTag < B.NameTag; });
	if (Al.Num() == 0) { return; }
	// 板 1 枚（後ろをぼかす）: 1 行 = 紋章（役 = ロール名の代わり）・名前（細い書体）・HP の棒。倒れている = 紋章を暗く + 砕けた結晶の印（「撃破」の字の代わり）
	if (G5)
	{
		// 🔴 見え 5 = お手本の名簿: 左上（横 0.005〜0.122・縦 0.067 から 1 行 0.060 H）。1 行 = 顔の窓（お手本は機体の絵 = 🔴 素材が要る → 今は役の紋章を大きく）+ 名前 + HP の棒（お手本の役の名の行は紋章が顔の窓へ入った = 字を出さない）
		const float Rp = H * 0.060f, Rh5 = H * 0.048f, Y05 = H * 0.067f, Fw5 = W * 0.037f;
		using namespace XGearCCHudPartsGen;
		const bool bU85 = G6 && HasPart5(TEXT("U85"));
		if (!bU85) { LGlass(W * 0.003f, Y05 - H * 0.005f, W * 0.120f, Rp * float(Al.Num()) - (Rp - Rh5) + H * 0.010f, H * 0.008f, GlassEdge, GlassA() * 0.70f); }
		const float Npx5 = FMath::Max(LookMinPx, 9.f);
		for (int32 i = 0; i < Al.Num(); ++i)
		{
			const AXGearCCPawn* A = Al[i];
			int32 Hp = -1;
			if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
			const float Yr = Y05 + Rp * float(i);
			const int32 Ri = FMath::Clamp(int32(A->RoleIdx), 0, RoleCount() - 1);
			if (bU85)
			{
				// 🔴 見え 6: 味方の一覧の 1 行 = ガラスの板 U85（左に角を落とした窓 = 役の印・両端が尖る・光の点は弱めた = 縦に並ぶ）。行の位置と大きさは前と同じ（0.003〜0.123 W・高さ 0.048 H）
				const float Xr0 = W * 0.003f, Wr = W * 0.120f, Ku = U85_Aspect * Rh5;   // Ku = 芯の幅の比 → 画素（端は伸びない = 高さの比のまま）
				const float In = U85_BlurIn * Ku;
				LBlur(TEXT("U85"), 8, Xr0 + In, Yr + Rh5 * U85_BlurY0, Wr - In * 2.f, Rh5 * (U85_BlurY1 - U85_BlurY0), H * 0.003f);
				LPart5(TEXT("U85"), 8, Xr0, Yr, Wr, Rh5, U85_TexW, U85_TexH, U85_CapL, U85_CapR, U85_SpotL, U85_SpotR, 1.f, A->bDead ? 0.60f : 1.f);
				FInPlate IpRow;   // 🔴 監査（Ric 2026-11-25 の 4）: 名前・体力の棒・倒れた印 = 行の板の中
				const float Wx0 = Xr0 + U85_WinX0 * Ku, Wx1 = Xr0 + U85_WinX1 * Ku, Wy0 = Yr + Rh5 * U85_WinY0, Wy1 = Yr + Rh5 * U85_WinY1;
				RectLog(TEXT("WIN85"), TEXT("win"), Wx0, Wy0, Wx1 - Wx0, Wy1 - Wy0);
				if (GXGearCCHudAllyMark != 0 && !PartHidden(1024) && XGearCCHudMarkAt(HudMarkPart(A->Team, Mine, Ri), (Wx0 + Wx1) * 0.5f, (Wy0 + Wy1) * 0.5f, FMath::Min(Wx1 - Wx0, Wy1 - Wy0) * 1.10f, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }   // 🔴 docs/100 §7: 味方の列の印 = ひし形の部品の印
				else if (HasPart(RoleEmblem(Ri)) && !PartHidden(1024)) { LIcon((Wx0 + Wx1) * 0.5f, (Wy0 + Wy1) * 0.5f, FMath::Min(Wx1 - Wx0, Wy1 - Wy0) * 0.94f, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.40f : 1.15f, 0.f, false, A->bDead ? 0.7f : 1.f); }
				const float Nx = Xr0 + U85_TextX0 * Ku + W * 0.002f, Nx1 = Xr0 + Wr - U85_TextIn * Ku;
				LText(Canvas, XGearCCCfg::HudFont(), Nx, Yr + Rh5 * 0.06f, A->NameTag, A->bDead ? FLinearColor(0.60f, 0.62f, 0.68f, 1.f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f), Npx5 / KPx, 0);
				const float By = Yr + Rh5 * 0.72f, Bh = H * 0.006f;
				LTile(Canvas, Nx, By, Nx1 - Nx, Bh, FLinearColor(0.f, 0.f, 0.02f, 0.50f));
				if (A->bDead) { if (HasPart(TEXT("U65"))) { LIcon(Nx1 - H * 0.010f, Yr + Rh5 * 0.36f, H * 0.022f, TEXT("U65"), FLinearColor(1.f, 0.62f, 0.30f, 1.f), 0.90f, 1.f, 0.f, false, 1.f, 0.7f); } }
				else
				{
					const float K = Hp >= 0 ? FMath::Clamp(float(Hp) / FMath::Max(1.f, A->MaxHP), 0.f, 1.f) : 0.f;
					LTile(Canvas, Nx, By, (Nx1 - Nx) * K, Bh, K > 0.25f ? FLinearColor(0.40f, 0.95f, 0.75f, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f));
				}
				continue;
			}
			LGlass(W * 0.006f, Yr, Fw5, Rh5, H * 0.006f, FLinearColor(CM.R, CM.G, CM.B, A->bDead ? 0.25f : 0.60f), 0.55f, false);   // 顔の窓
			if (GXGearCCHudAllyMark != 0 && XGearCCHudMarkAt(HudMarkPart(A->Team, Mine, Ri), W * 0.006f + Fw5 * 0.5f, Yr + Rh5 * 0.5f, Rh5 * 1.00f, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }
			else if (HasPart(RoleEmblem(Ri))) { LIcon(W * 0.006f + Fw5 * 0.5f, Yr + Rh5 * 0.5f, Rh5 * 0.86f, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.40f : 1.15f, 0.f, false, A->bDead ? 0.7f : 1.f, 0.5f); }
			const float Nx = W * 0.049f, Nx1 = W * 0.118f;
			LText(Canvas, XGearCCCfg::HudFont(), Nx, Yr - H * 0.002f, A->NameTag, A->bDead ? FLinearColor(0.60f, 0.62f, 0.68f, 1.f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f), Npx5 / KPx, 0);
			const float By = Yr + Rh5 * 0.80f, Bh = H * 0.006f;
			LTile(Canvas, Nx, By, Nx1 - Nx, Bh, FLinearColor(0.f, 0.f, 0.02f, 0.50f));
			if (A->bDead) { if (HasPart(TEXT("U65"))) { LIcon(Nx1 - H * 0.010f, Yr + Rh5 * 0.40f, H * 0.022f, TEXT("U65"), FLinearColor(1.f, 0.62f, 0.30f, 1.f), 0.90f, 1.f, 0.f, false, 1.f, 0.7f); } }
			else
			{
				const float K = Hp >= 0 ? FMath::Clamp(float(Hp) / FMath::Max(1.f, A->MaxHP), 0.f, 1.f) : 0.f;
				LTile(Canvas, Nx, By, (Nx1 - Nx) * K, Bh, K > 0.25f ? FLinearColor(0.40f, 0.95f, 0.75f, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f));   // お手本 = 緑の棒
			}
		}
		return;
	}
	const float Rh = H * 0.050f, X0 = W * 0.008f, Y0 = H * 0.012f, Aw = W * 0.140f, Ah = Rh * float(Al.Num()) + H * 0.010f;
	LGlass(X0, Y0, Aw, Ah, H * 0.010f);
	const float Es = Rh * 0.80f, Npx = FMath::Max(LookMinPx, 9.f);
	for (int32 i = 0; i < Al.Num(); ++i)
	{
		const AXGearCCPawn* A = Al[i];
		int32 Hp = -1;
		if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
		const float Yr = Y0 + H * 0.005f + Rh * float(i), Cy = Yr + Rh * 0.5f;
		const int32 Ri = FMath::Clamp(int32(A->RoleIdx), 0, RoleCount() - 1);
		const float Ex = X0 + H * 0.008f + Es * 0.5f;
		if (GXGearCCHudAllyMark != 0 && XGearCCHudMarkAt(HudMarkPart(A->Team, Mine, Ri), Ex, Cy, Es * 1.20f, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }
		else if (HasPart(RoleEmblem(Ri))) { LIcon(Ex, Cy, Es, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.40f : 1.1f, 0.f, false, A->bDead ? 0.7f : 1.f, 0.5f); }
		else { LName(Ex, Yr + Rh * 0.12f, LookRoleGlyph(Ri), FLinearColor::White, Npx, 1); }
		const float Nx = Ex + Es * 0.5f + W * 0.005f, Nx1 = X0 + Aw - W * 0.008f;
		// p266: 名前 = 斜めの SemiBold（細い Light は最も明るい結晶の前で弱かった = 板を濃くせず字を太く）
		LText(Canvas, XGearCCCfg::HudFont(), Nx, Yr + Rh * 0.02f, A->NameTag, A->bDead ? FLinearColor(0.60f, 0.62f, 0.68f, 1.f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f), Npx / KPx, 0);
		const float By = Yr + Rh * 0.66f, Bh = H * 0.0065f;
		LTile(Canvas, Nx, By, Nx1 - Nx, Bh, FLinearColor(0.f, 0.f, 0.02f, 0.50f));
		if (A->bDead)
		{
			if (HasPart(TEXT("U65"))) { LIcon(Nx1 - H * 0.011f, Yr + Rh * 0.30f, H * 0.024f, TEXT("U65"), FLinearColor(1.f, 0.62f, 0.30f, 1.f), 0.90f, 1.f, 0.f, false, 1.f, 0.7f); }
		}
		else
		{
			const float K = Hp >= 0 ? FMath::Clamp(float(Hp) / FMath::Max(1.f, A->MaxHP), 0.f, 1.f) : 0.f;
			LTile(Canvas, Nx, By, (Nx1 - Nx) * K, Bh, K > 0.25f ? FLinearColor(CM.R, CM.G, CM.B, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f));
		}
	}
}

int32 AXGearCCHUD::DrawGlassFeed(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	if (XGearCCCfg::Hud4Live()) { return DrawH4Feed(Me, G); }   // 🔴 HUD4: 撃破の札 = 行の板 + ロゴの札（それぞれのチームの色）
	if (XGearCCCfg::Hud3Live()) { return DrawH3Feed(Me, G); }   // 🔴 tune6 段 4b
	// 撃破の列（右上・8 秒以内・5 行まで）= ガラスの板 1 枚に「倒した側の紋章 → 砕けた結晶 → 倒された側の紋章」（名前は出さない = §5u-3）。
	//   自分が倒した行 = 行の地を自分の色で薄く / 倒された行 = 赤を薄く（名前なしで「自分の事」を読ませる）
	const float H = Canvas->ClipY, W = Canvas->ClipX, Now = G->Now();
	const int32 Mine = Me->Team;
	TArray<const FXGearCCKillRow*> Rows;
	for (int32 i = G->KillFeed.Num() - 1; i >= 0 && Rows.Num() < 5; --i) { if (Now - G->KillFeed[i].Time <= 8.f) { Rows.Add(&G->KillFeed[i]); } }
	if (Rows.Num() == 0) { return 0; }
	auto RoleOf = [this](const FString& Nm) -> int32
	{
		if (Nm.IsEmpty()) { return -1; }
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->NameTag == Nm) { return int32(It->RoleIdx); } }
		return -1;
	};
	// 🔴 Ric 2026-12-10 20:05: 置き場 = 右上 → 左の味方の列の下（右上は後で入れる仕組みのために空ける）。味方の列（見え 5・6）= 0.067 H から 1 行 0.060 H・下の端 = 0.055 + 0.060 × 人数 → その 0.016 H 下から
	const bool bFeedL = GXGearCCHudFeedLeft != 0 && G5;
	int32 NAlF = 0;
	if (bFeedL)
	{
		const AXGearCCTeamState* TsF = AXGearCCTeamState::Get(GetWorld(), Mine);
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(TsF && TsF->Decoys.Contains(*It)) && It->MaxHP > 0.f) { ++NAlF; } }   // 味方の列と同じ数え方
		GXGearCCHudP2N[2] += Rows.Num();
	}
	const float Rh = H * (bFeedL ? 0.042f : (G5 ? 0.034f : 0.038f)), Fw = W * (bFeedL ? 0.100f : (G5 ? 0.084f : 0.090f)), Fx = bFeedL ? W * 0.004f : W * 0.992f - Fw, Fy = bFeedL ? H * (0.071f + 0.060f * float(NAlF)) : H * (G5 ? 0.060f : 0.012f), Fh = Rh * float(Rows.Num()) + H * 0.010f;   // 見え 5 = お手本の右上の札の高さから
	LGlass(Fx, Fy, Fw, Fh, H * 0.010f);
	FInPlate IpFeed;   // 🔴 監査: 撃破の列の中身
	const float Es = Rh * 0.82f;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	for (int32 r = 0; r < Rows.Num(); ++r)
	{
		const FXGearCCKillRow& K = *Rows[r];
		const float Cy = Fy + H * 0.005f + Rh * (float(r) + 0.5f);
		if (K.Killer == Me->NameTag) { LTile(Canvas, Fx + H * 0.005f, Cy - Rh * 0.44f, Fw - H * 0.010f, Rh * 0.88f, FLinearColor(CM.R, CM.G, CM.B, 0.22f)); }
		else if (K.Victim == Me->NameTag) { LTile(Canvas, Fx + H * 0.005f, Cy - Rh * 0.44f, Fw - H * 0.010f, Rh * 0.88f, FLinearColor(Hot.R, Hot.G, Hot.B, 0.22f)); }
		const FLinearColor Kc = K.KillerTeam >= 0 ? XGearCCCfg::TeamColor(K.KillerTeam, Mine) : FLinearColor(0.85f, 0.87f, 0.92f, 1.f);
		const FLinearColor Vc = XGearCCCfg::TeamColor(K.VictimTeam, Mine);
		auto Emb = [&](float Cx, int32 Ro, const FLinearColor& C, float Br, float Al, int32 Tm)
		{
			if (GXGearCCHudFeedMark != 0 && XGearCCHudMarkAt(HudMarkPart(Tm, Mine, Ro), Cx, Cy, Es * 1.22f, Al)) { ++GXGearCCHudP2N[1]; return; }   // 🔴 Ric 2026-12-10: 部品の印（それぞれのチームの色）
			if (Ro >= 0 && HasPart(RoleEmblem(Ro))) { LIcon(Cx, Cy, Es, RoleEmblem(Ro), C, 0.55f, Br, 0.f, false, Al, 0.5f); }
			else { GlyphDiamond(Cx, Cy, Es * 0.35f, FLinearColor(C.R, C.G, C.B, Al), 2.f); }
		};
		Emb(Fx + Fw * 0.20f, RoleOf(K.Killer), Kc, 1.15f, 1.f, int32(K.KillerTeam));
		if (HasPart(TEXT("U65"))) { LIcon(Fx + Fw * 0.50f, Cy, Es * 0.78f, TEXT("U65"), FLinearColor(1.f, 0.62f, 0.30f, 1.f), 0.90f, 1.f, 0.f, false, 1.f, 0.6f); }
		else { LLine2(Fx + Fw * 0.46f, Cy - Es * 0.2f, Fx + Fw * 0.54f, Cy + Es * 0.2f, Amber, 2.f); LLine2(Fx + Fw * 0.54f, Cy - Es * 0.2f, Fx + Fw * 0.46f, Cy + Es * 0.2f, Amber, 2.f); }
		Emb(Fx + Fw * 0.80f, RoleOf(K.Victim), Vc, 0.75f, 0.85f, int32(K.VictimTeam));
	}
	return Rows.Num();
}

void AXGearCCHUD::DrawGlassEvent(int32 Kind, int32 A, int32 B, float Alpha, int32 Mine)
{
	// 中央上の知らせ（2.5 秒）= 小さいガラスの板に「印 + 数」（言葉なし・§5u-3）。記録の行（[CC-EVENT]）は前の字のまま
	//   1 コア（持ち主の色の印 + 脈打つ輪）/ 2 サブ（印 + 番号）/ 3 終盤まで 20 秒（倒れる橋 + 20）/ 4 終盤（砂時計）/ 5 延長（砂時計・赤）/ 6 橋が倒れる（橋・赤）/ 7 あと 100 P（旗 + 100・チームの色）
	if (bLookBannerOn) { return; }
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f), Rt = GetWorld()->GetTimeSeconds();
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine), CT = XGearCCCfg::TeamColor(1 - Mine, Mine);
	auto TeamC = [&](int32 T) { return T == Mine ? CM : (T == 1 - Mine ? CT : FLinearColor(0.82f, 0.85f, 0.92f, 1.f)); };
	FString Num;
	FLinearColor C(1.f, 0.92f, 0.6f, 1.f);
	switch (Kind)
	{
	case 1: C = TeamC(A); break;
	case 2: Num = FString::Printf(TEXT("%d"), A + 1); C = TeamC(B); break;
	case 3: Num = FString::Printf(TEXT("%d"), A); C = Amber; break;
	case 4: C = Amber; break;
	case 5: case 6: C = Hot; break;
	case 7: Num = TEXT("100"); C = TeamC(A); break;
	default: break;
	}
	const float Is = H * (G5 ? 0.028f : 0.032f), Sn = Sb * (G5 ? 1.2f : 1.4f), Ph = H * (G5 ? 0.042f : 0.048f), Yc = H * (G5 ? 0.198f : 0.160f);   // 見え 5 = コアの制圧の棒と相の時計の下（p272: 0.178 は相の時計と 0.005 H 重なった）
	const float Tw = Num.IsEmpty() ? 0.f : LTextW(Canvas, F, Num, Sn) + W * 0.005f;
	const float Pw = Is + Tw + H * 0.034f, Px = W * 0.5f - Pw * 0.5f;
	LGlass(Px, Yc - Ph * 0.5f, Pw, Ph, H * 0.010f, FLinearColor(C.R, C.G, C.B, 0.65f * Alpha), GlassA() * Alpha, Alpha > 0.5f);
	FInPlate IpEv;   // 🔴 監査: 知らせの印・数
	const float Ix = Px + H * 0.017f + Is * 0.5f;
	const FLinearColor Ca(C.R, C.G, C.B, Alpha);
	switch (Kind)
	{
	case 1:
		if (HasPart(TEXT("U62"))) { LIcon(Ix, Yc, Is, TEXT("U62"), C, 0.85f, 1.2f, 0.f, false, Alpha, 0.6f); } else { GlyphDiamond(Ix, Yc, Is * 0.4f, Ca, 2.f); }
		LArc(Ix, Yc, Is * 0.70f, 1.f, FLinearColor(C.R, C.G, C.B, Alpha * (0.45f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 10.f)))), 2.5f);
		break;
	case 2: if (HasPart(TEXT("U63"))) { LIcon(Ix, Yc, Is, TEXT("U63"), C, 0.85f, 1.2f, 0.f, false, Alpha, 0.6f); } else { GlyphDiamond(Ix, Yc, Is * 0.4f, Ca, 2.f); } break;
	case 3: case 6: GlyphBridge(Ix, Yc, Is * 0.45f, Ca, 2.2f); break;
	case 4: case 5: GlyphHourglass(Ix, Yc, Is * 0.42f, Ca, 2.4f); break;
	case 7: GlyphFlag(Ix, Yc, Is * 0.42f, Ca, 2.4f); break;
	default: GlyphDiamond(Ix, Yc, Is * 0.4f, Ca, 2.f); break;
	}
	if (!Num.IsEmpty())
	{
		const FLinearColor Cl = Lift(C, 0.25f);
		LText(Canvas, F, Ix + Is * 0.5f + W * 0.005f, Yc - LTextH(Canvas, F, Sn) * 0.5f, Num, FLinearColor(Cl.R, Cl.G, Cl.B, Alpha), Sn, 0);
	}
}

// ════════════════════════════════════════════════════════════════════════════════════════════════
// 🔴 β P2（Ric 2026-11-24・docs/78 §5v + 追記「お手本の配置に寄せる」・xgear.CCHudLook 5）
//   お手本 = concept/ref/CORE_CONQUEST/hud_goal_ref.png（Ric 自身の目標の画像 = 配置と見た目を写してよい）。配置の監査 = tools/look/beta/ui/layout_audit.md
//   §5v-1 左下と右下（U61）の枠を外してガラス（中身はそのまま）/ スキルの枠 U51 は残す（🔴 2026-11-24 = 案 C の絵 U51_frame_skill_new.png に差し替えた）
//   §5v-3 区切りの帯 = 印と動き / 名札は画面の内 / キーの札 = 暗いガラスの小札に白い字
//   🔴 お手本にあってゲームに無い物（レベル・資源 3 つ・チャット・システムの流れの文・通信の強さ・右上の作戦の札・ロゴ）は作らない。字の多い所は印と数字で同じ場所を占める（§5u）
//   🔴 字の大きさの下限（LookMinPx = 画面の高さ × 0.0205）は変えない = お手本の小さい字（「100 / 100」ほか）の所は下限の字で置く
// ════════════════════════════════════════════════════════════════════════════════════════════════
bool AXGearCCHUD::LookIsGlass5() const { return GL != nullptr && G5; }

// 🔴 見え 6（Ric 2026-11-25）: 決着の帯のガラスの板（Win 1 = 勝ち U72 / 0 = 負け U73）を、芯の幅 Wd・中心 (Cx, Cy) = 字の所の真ん中 に置く。返り = 描いたか・OutBottom = 板の下の端
bool AXGearCCHUD::LookEndPlateAt(int32 Win, float Cx, float Cy, float Wd, float& OutBottom)
{
	using namespace XGearCCHudPartsGen;
	const TCHAR* Id = Win ? TEXT("U72") : TEXT("U73");
	if (!GL || !G6 || !HasPart(Id)) { return false; }
	const float Asp = Win ? U72_Aspect : U73_Aspect;
	const float* Box = Win ? U72_Box : U73_Box;
	const float* Tx = Win ? U72_Text : U73_Text;
	const float* Bl = Win ? U72_BlurA : U73_BlurA;
	const float Hd = Wd / Asp;
	const float X = Cx - Wd * 0.5f, Y = Cy - Hd * (Tx[1] + Tx[3]) * 0.5f;   // 字の所の縦の真ん中を Cy に
	LBlurIn(Id, 512, X, Y, Wd, Hd, Bl, Hd * 0.03f);
	LPart(Id, 512, X, Y, Wd, Hd, Box, 1.f, 1.f, FMath::Max(0.55f, GlassIn()));
	OutBottom = Y + Hd * (Win ? Tx[3] + 0.04f : 1.f);
	return true;
}

void AXGearCCHUD::RequestAreaLog(const FString& Tag) { GXGearCCHudAreaTag = Tag; GXGearCCHudRectTag = Tag; }   // 見え 6: 同じ枚の名前で部品の箱も記録する

void AXGearCCHUD::LookWorldMark(bool bBegin)
{
	if (!bBegin && GLWorldPrev) { GL = GLWorldPrev; GLWorldPrev = nullptr; }   // 🔴 HUD4c 4: 区間の終わり = 元の一覧へ戻す
	if (!GL) { return; }
	const int32 O = bBegin ? 0 : 4;
	LookWorldIdx[O + 0] = GL->Plates.Num(); LookWorldIdx[O + 1] = GL->Texts.Num(); LookWorldIdx[O + 2] = GL->Over.Num(); LookWorldIdx[O + 3] = GL->Lines.Num();
	// 🔴 HUD4c 4（Ric の確認部屋の 3 枚目・docs/94 §2.22）: 世界に付く印は定位置の HUD の板の下へ = 別の一覧（ウィジェットが先に描く）。
	//    前 = 同じ一覧の後ろに積んだ = 板と字の上に描かれた（左の端に留めたコアの方向の印と距離の字が、撃破の札と味方の列の上に重なった）
	if (bBegin && GXGearCCHudWorldUnder != 0 && GL == &HudList) { GLWorldPrev = GL; GL = &HudListWorld; }
}

void AXGearCCHUD::DrawRefTop(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// お手本の上中央: ① 得点の帯（縦 0〜0.042・味方の色の板 0.330〜0.474 / 時計 / 相手の色の板 0.526〜0.670）② 板の下の ◆◆◆（= 拠点 3 つの持ち主・味方の分 / 相手の分）
	//                 ③ コアの制圧の見出し（0.405〜0.595 × 0.058〜0.098 = 字の代わりに サブ 1・コア・サブ 2 の印）④ 制圧の棒（0.345〜0.655 × 0.100〜0.133 = 味方の % ・ 青と赤の棒 ・ 相手の %）
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f), Rt = GetWorld()->GetTimeSeconds();
	const int32 Mine = Me->Team, Theirs = 1 - Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine), CT = XGearCCCfg::TeamColor(Theirs, Mine);
	const float Rem = (G->MatchStartTime >= 0.f) ? G->Remaining() : G->MatchLengthSec;
	const bool bEndg = G->Phase == EXGearCCPhase::Endgame, bOver = G->Phase == EXGearCCPhase::Overtime;
	// ① 得点の帯
	// 🔴 見え 6（Ric 2026-11-25）: 得点の帯 + 時計 = ガラスの板 U81 の 1 枚（左 = 青・真ん中 = 暗い時計の板・右 = 赤 = 色は絵に入っている）。幅は前と同じ 0.330〜0.670 W・高さは絵の比（前 0.050 H → 約 0.045 H）
	using namespace XGearCCHudPartsGen;
	const bool bU81 = G6 && HasPart(TEXT("U81"));
	const float Hb = bU81 ? W * 0.340f / U81_Aspect : H * 0.050f;   // p272: 0.042 → 0.050（得点と時計を補足の字の 2 倍へ = 点検 1）
	if (bU81)
	{
		LBlurIn(TEXT("U81"), 1, W * 0.330f, 0.f, W * 0.340f, Hb, U81_BlurA, H * 0.004f);
		LBlurIn(TEXT("U81"), 1, W * 0.330f, 0.f, W * 0.340f, Hb, U81_BlurB, H * 0.003f);
		GLMirrorNext = !XGearCCCfg::TeamIsBlue(Mine, Mine);   // 🔴 docs/100 §7.1: 得点は自チームをいつも左・色は自チームの色 = 自チームが赤なら絵を鏡に（左 = 赤・右 = 青）
		LPart(TEXT("U81"), 1, W * 0.330f, 0.f, W * 0.340f, Hb, U81_Box);
		// 🔴 監査の陰性対照（ビット 2）: 帯の左の外 40〜95 px（決めた形 + 27 px の帯より遠い）に薄い光 = 「遠い光」を道具が落とすか（U81 の群 = ビット 1 で一緒に隠れる）
		if ((GXGearCCHudAuditBad & 2) && !PartHidden(1)) { const float K9 = H / 900.f; LTile(Canvas, W * 0.330f - 95.f * K9, Hb * 0.10f, 55.f * K9, Hb * 0.70f, FLinearColor(1.f, 1.f, 1.f, 0.30f)); }
	}
	else
	{
	// p270: お手本の帯はチームの色が鮮やか（b269 = 色を 0.2 倍まで落として鈍かった）= 0.45 倍 + 濃さ 0.55 + 縁 0.95
	LGlass(W * 0.330f, 0.f, W * 0.144f, Hb, H * 0.006f, FLinearColor(Lift(CM, 0.30f).R, Lift(CM, 0.30f).G, Lift(CM, 0.30f).B, 0.95f), 0.55f, true, FLinearColor(CM.R * 0.45f, CM.G * 0.45f, CM.B * 0.60f, 1.f));
	LGlass(W * 0.526f, 0.f, W * 0.144f, Hb, H * 0.006f, FLinearColor(Lift(CT, 0.30f).R, Lift(CT, 0.30f).G, Lift(CT, 0.30f).B, 0.95f), 0.55f, true, FLinearColor(CT.R * 0.60f, CT.G * 0.40f, CT.B * 0.45f, 1.f));
	LGlass(W * 0.474f, 0.f, W * 0.052f, Hb * 0.88f, H * 0.006f, FLinearColor(1.f, 1.f, 1.f, 0.18f), 0.55f, false);
	LLine(Canvas, W * 0.330f, Hb + 1.f, W * 0.670f, Hb + 1.f, FLinearColor(0.80f, 0.90f, 1.f, 0.35f), 1.f);   // p272: 板の幅の内（0.315〜0.685 は板の外へ約 20 px 出た = 点検 14）
	}
	const float Sc = Sb * 2.35f, Ys = Hb * 0.5f - LTextH(Canvas, F, Sc) * 0.52f;   // p272: 2.15 → 2.35（補足の字の 2.05 倍）
	{
		// 🔴 Ric 2026-11-25（docs/78 §5z）: 得点・試合時間 = Kanit（字の種類 3）/ 監査: 帯の板の中
		FInPlate Ip; FBigNum Bn;
		LText(Canvas, F, W * 0.462f, Ys, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Mine))), Lift(CM, 0.35f), Sc, 2);
		LText(Canvas, F, W * 0.538f, Ys, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Theirs))), Lift(CT, 0.35f), Sc, 0);
		const FLinearColor ClockC = bOver ? Hot : (bEndg ? Amber : FLinearColor::White);
		LText(Canvas, F, W * 0.5f, Hb * (bU81 ? 0.50f : 0.44f) - LTextH(Canvas, F, Sc) * 0.52f, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, Sc, 1);
	}
	// ② ◆◆◆ = 拠点 3 つ（サブ 1・コア・サブ 2）の持ち主: 左の 3 つ = 味方が持っている所が塗り / 右の 3 つ = 相手が持っている所が塗り
	{
		const int8 Own[3] = { G->SubOwner0, G->CoreOwner, G->SubOwner1 };
		const float Yd = (bU81 ? Hb * U81_OuterH : Hb) + H * 0.009f, Rd = H * 0.0068f;   // 見え 6: 帯の外側は一段薄い（下の縁が上がる）= ◆ をその段の下へ
		for (int32 s = 0; s < 3; ++s)
		{
			const float Xl = W * (0.362f + 0.015f * float(s)), Xr = W * (0.608f + 0.015f * float(s));
			if (Own[s] == Mine) { FillDiamond(Xl, Yd, Rd, FLinearColor(Lift(CM, 0.25f).R, Lift(CM, 0.25f).G, Lift(CM, 0.25f).B, 0.95f)); } else { GlyphDiamond(Xl, Yd, Rd, FLinearColor(CM.R, CM.G, CM.B, 0.45f), 1.2f); }
			if (Own[s] == Theirs) { FillDiamond(Xr, Yd, Rd, FLinearColor(Lift(CT, 0.25f).R, Lift(CT, 0.25f).G, Lift(CT, 0.25f).B, 0.95f)); } else { GlyphDiamond(Xr, Yd, Rd, FLinearColor(CT.R, CT.G, CT.B, 0.45f), 1.2f); }
		}
	}
	// ③ 見出し = 拠点の印 3 つ（お手本の「中央コアの制圧（争奪）」の所を印で）
	if (G6 && HasPart5(TEXT("U83")))
	{
		// 🔴 見え 6: コアの見出し = ガラスの板 U83（両端が尖る・5 つに分けて間だけ伸ばす）。ぼかし = 尖った端の内側の四角
		const float Xp = W * 0.405f, Yp = H * 0.066f, Wp = W * 0.190f, Hp = H * 0.040f, In = U83_BlurIn * U83_Aspect * Hp;
		LBlur(TEXT("U83"), 2, Xp + In, Yp + Hp * U83_BlurY0, Wp - In * 2.f, Hp * (U83_BlurY1 - U83_BlurY0), H * 0.003f);
		LPart5(TEXT("U83"), 2, Xp, Yp, Wp, Hp, U83_TexW, U83_TexH, U83_CapL, U83_CapR, U83_SpotL, U83_SpotR);
	}
	else { LGlass(W * 0.405f, H * 0.066f, W * 0.190f, H * 0.040f, H * 0.008f); }   // p272: 帯を高くした分だけ下へ（+0.008）
	// 🔴 Ric 2026-11-25 の 4（監査で見つけた）: 見え 6 = 印と輪を板の高さ（0.040 H）に収める = 輪の外の端（半径 + 線の半分 2 px）を板の上下の端から 1.5 px 内へ（前 = 輪が板の上下へ 1〜3 px 出た）
	const bool bSiteFit = G6 && HasPart5(TEXT("U83")) && GXGearCCHudSiteFit != 0;
	const float Yi = H * 0.086f, Rr = bSiteFit ? H * 0.040f * 0.5f - 3.5f : H * 0.030f * 0.72f, Is = bSiteFit ? (Rr - 2.5f) * 2.f : H * 0.030f;
	auto Site = [&](float Xc, const TCHAR* Id, int32 Num, int8 OwnS, int8 Cap, float Pg, bool bContest)
	{
		const FLinearColor Oc = OwnS == Mine ? CM : (OwnS == Theirs ? CT : FLinearColor(0.80f, 0.83f, 0.90f, 1.f));
		const bool bCap = Cap >= 0 && OwnS != Cap && Pg > 0.f && !bContest;
		LArc(Xc, Yi, Rr, 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.55f), 4.f);
		if (bContest) { const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f)); LArc(Xc, Yi, Rr, 1.f, FLinearColor(Amber.R, Amber.G, Amber.B, Pu), 2.5f); }
		else if (bCap) { const FLinearColor Cc = XGearCCCfg::TeamColor(Cap, Mine); LArc(Xc, Yi, Rr, Pg, FLinearColor(Cc.R, Cc.G, Cc.B, 0.98f), 2.5f); }
		else if (OwnS >= 0) { LArc(Xc, Yi, Rr, 1.f, FLinearColor(Oc.R, Oc.G, Oc.B, 0.60f), 1.5f); }
		const FLinearColor Ic = bContest ? Amber : Oc;
		if (HasPart(Id)) { LIcon(Xc, Yi, Is, Id, Ic, 0.85f, 1.15f, 0.f, false, 1.f, 0.6f); } else { GlyphDiamond(Xc, Yi, Is * 0.40f, Ic, 2.f); }
		if (Num > 0) { LText(Canvas, F, Xc - Rr - W * 0.003f, Yi - LTextH(Canvas, F, Sb * 0.80f) * 0.5f, FString::Printf(TEXT("%d"), Num), FLinearColor(0.80f, 0.84f, 0.92f, 0.85f), Sb * 0.80f, 2); }
	};
	{
		FInPlate IpSite;   // 🔴 監査: 拠点の輪・印・番号 = 見出しの板の中
		Site(W * 0.450f, TEXT("U63"), 1, G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
		Site(W * 0.500f, TEXT("U62"), 0, G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
		Site(W * 0.550f, TEXT("U63"), 2, G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);
	}
	// ④ コアの制圧の棒（綱引き）: 味方の分 = 左から青 / 相手の分 = 右から赤。持ち主が居る = 持ち主が 100%・相手が制圧中ならその分だけ相手の色が食い込む
	{
		// 🔴 見え 6: 制圧の棒 = ガラスの板 U84（両端が尖る・中に溝 = 進みの棒の通り道）。棒は溝の中（溝の箱 = 絵で測った数）= 前より長く・細い
		const bool bU84 = G6 && HasPart5(TEXT("U84"));
		const float Xp = W * 0.345f, Yp = H * 0.108f, Wp = W * 0.310f, Hp = H * 0.033f;
		if (bU84)
		{
			const float In = U84_BlurIn * U84_Aspect * Hp;
			LBlur(TEXT("U84"), 4, Xp + In, Yp + Hp * U84_BlurY0, Wp - In * 2.f, Hp * (U84_BlurY1 - U84_BlurY0), H * 0.003f);
			LPart5(TEXT("U84"), 4, Xp, Yp, Wp, Hp, U84_TexW, U84_TexH, U84_CapL, U84_CapR, U84_SpotL, U84_SpotR);
		}
		else { LGlass(W * 0.345f, H * 0.108f, W * 0.310f, H * 0.033f, H * 0.008f); }
		const int8 OwnC = G->CoreOwner, Cap = G->CoreCapTeam;
		const float Pg = FMath::Clamp(G->CoreProgress, 0.f, 1.f);
		float Km = 0.f, Kt = 0.f;
		if (OwnC == Mine) { Km = 1.f; if (Cap == Theirs) { Kt = Pg; Km = 1.f - Pg; } }
		else if (OwnC == Theirs) { Kt = 1.f; if (Cap == Mine) { Km = Pg; Kt = 1.f - Pg; } }
		else { if (Cap == Mine) { Km = Pg; } else if (Cap == Theirs) { Kt = Pg; } }
		const float GIn = U84_GrooveIn * U84_Aspect * Hp;
		const float Bx0 = bU84 ? Xp + GIn : W * 0.398f, Bx1 = bU84 ? Xp + Wp - GIn : W * 0.602f, By = bU84 ? Yp + Hp * U84_GrooveY0 : H * 0.118f, Bh = bU84 ? Hp * (U84_GrooveY1 - U84_GrooveY0) : H * 0.013f, Bl = Bx1 - Bx0;
		if (bU84) { RectLog(TEXT("GROOVE"), TEXT("win"), Bx0, By, Bl, Bh); }
		{
		FInPlate IpBar;   // 🔴 監査（Ric 2026-11-25 の 4）: 制圧の棒・真ん中の線・争奪の線 = 棒の板の中
		LTile(Canvas, Bx0, By, Bl, Bh, FLinearColor(0.f, 0.f, 0.02f, bU84 ? 0.35f : 0.50f));
		LTile(Canvas, Bx0, By, Bl * Km, Bh, FLinearColor(CM.R, CM.G, CM.B, 0.95f));
		LTile(Canvas, Bx1 - Bl * Kt, By, Bl * Kt, Bh, FLinearColor(CT.R, CT.G, CT.B, 0.95f));
		LLine(Canvas, W * 0.5f, By - H * 0.003f, W * 0.5f, By + Bh + H * 0.003f, FLinearColor(1.f, 1.f, 1.f, 0.85f), 1.5f);
		if (G->bCoreContested)
		{
			const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f));
			const FLinearColor Ac(Amber.R, Amber.G, Amber.B, Pu);
			LLine(Canvas, Bx0, By - 1.f, Bx1, By - 1.f, Ac, 2.f); LLine(Canvas, Bx0, By + Bh + 1.f, Bx1, By + Bh + 1.f, Ac, 2.f);
		}
		}
		const float Sp = Sb * 1.10f, Ypc = By + Bh * 0.5f - LTextH(Canvas, F, Sp) * 0.5f;
		// 🔴 見え 6: % の置き場 = 板の外の左右（xgear.CCHudPctOut 1 = 既定）/ 溝の端に乗せる（0）= Ric が画で決める
		const float Xl = !bU84 ? W * 0.392f : (GXGearCCHudPctOut != 0 ? Xp - W * 0.004f : Bx0 + W * 0.003f), Xrr = !bU84 ? W * 0.608f : (GXGearCCHudPctOut != 0 ? Xp + Wp + W * 0.004f : Bx1 - W * 0.003f);
		const int32 Al = (!bU84 || GXGearCCHudPctOut != 0) ? 2 : 0, Ar = (!bU84 || GXGearCCHudPctOut != 0) ? 0 : 2;
		{
			// 🔴 Ric 2026-11-25（docs/78 §5z）: 制圧の % = Kanit（上の大きな数字）。板の外（既定）= 板の中の字ではない / 溝の端（xgear.CCHudPctOut 0）= 板の中
			FBigNum Bn;
			if (bU84 && GXGearCCHudPctOut == 0) { GInPlate = 1; }
			LText(Canvas, F, Xl, Ypc, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Km * 100.f)), Lift(CM, 0.35f), Sp, Al);
			LText(Canvas, F, Xrr, Ypc, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Kt * 100.f)), Lift(CT, 0.35f), Sp, Ar);
			GInPlate = 0;
		}
	}
	// ⑤ 相（砂時計）+ 終盤までの時計 = 棒の下（板を作らない）。帯が出ている間は出さない
	if (!bLookBannerOn)
	{
		const float ToEnd = G->EndgameAtSec - G->Elapsed(), Yp = H * 0.146f, Gr = H * 0.0085f;
		const float Sc2 = Sb * 1.0f, Th2 = LTextH(Canvas, F, Sc2);
		if (G->Phase == EXGearCCPhase::Playing && G->MatchStartTime >= 0.f && ToEnd > 0.f)
		{
			const FLinearColor C = ToEnd <= 20.f ? Amber : FLinearColor(0.82f, 0.87f, 0.96f, 1.f);
			const FString S = FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(ToEnd) / 60, FMath::FloorToInt(ToEnd) % 60);
			FBigNum Bn;   // 🔴 Ric 2026-11-25（docs/78 §5z）: 上の大きな数字（拠点の残り時間 = 終盤までの時計）= Kanit
			const float Tw = LTextW(Canvas, F, S, Sc2), X0 = W * 0.5f - (Gr * 2.f + W * 0.005f + Tw) * 0.5f;
			GlyphHourglass(X0 + Gr, Yp + Th2 * 0.5f, Gr, C, 2.f);
			LText(Canvas, F, X0 + Gr * 2.f + W * 0.005f, Yp, S, C, Sc2, 0);
		}
		else if (bEndg) { GlyphHourglass(W * 0.5f, Yp + Th2 * 0.5f, Gr, Amber, 2.5f); }
		else if (bOver) { const float Pu = 0.6f + 0.4f * FMath::Sin(Rt * 6.f); GlyphHourglass(W * 0.5f, Yp + Th2 * 0.5f, Gr, FLinearColor(Hot.R, Hot.G, Hot.B, Pu), 2.5f); }
	}
}

void AXGearCCHUD::DrawGlassSelf(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// お手本の自機の板: 札（役 = 0.014〜0.118 × 0.806〜0.848 = 「⚠ アサルト」の所を紋章で）+ 板（0.005〜0.280 × 0.848〜0.976）
	//   顔の窓（0.013〜0.072 × 0.858〜0.966 = お手本は機体の絵 = 🔴 素材が要る → 今は役の紋章を大きく）+ HP の数（右ぞろえ 0.258）+ 棒 3 本（HP・EN・ブースト = 字の所は印）
	//   🔴 倒れている間は出さない（批評 2 人: 空の箱だけが残る）
	if (Me->bDead) { LookHpGhost = 0.f; return; }
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f), Rt = GetWorld()->GetTimeSeconds(), Dt = GetWorld()->GetDeltaSeconds();
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	auto HpCol = [](float K) { return K > 0.5f ? FLinearColor(0.40f, 0.95f, 0.60f, 0.95f) : (K > 0.25f ? FLinearColor(1.f, 0.78f, 0.28f, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f)); };
	const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
	using namespace XGearCCHudPartsGen;
	const bool bU86 = G6 && HasPart(TEXT("U86"));
	// 🔴 見え 6（Ric 2026-11-25）: 自機の板 = ガラスの板 U86 の 1 枚（左上の札・左の窓・右の端が斜め）。左下の角と幅は前と同じ（0.005〜0.280 W・下 0.976 H）・高さは絵の比（前の札 + 板 0.170 H → 約 0.161 H）
	const float Pxs = W * 0.005f, Pws = W * 0.275f, Phs = Pws / U86_Aspect, Pys = H * 0.976f - Phs;
	float XrEnd = W * 0.258f;   // 数字と棒の右の端
	bool bHpInTab = false;
	if (bU86)
	{
		LBlurIn(TEXT("U86"), 16, Pxs, Pys, Pws, Phs, U86_BlurA, H * 0.006f);
		LBlurIn(TEXT("U86"), 16, Pxs, Pys, Pws, Phs, U86_BlurB, H * 0.004f);
		LPart(TEXT("U86"), 16, Pxs, Pys, Pws, Phs, U86_Box);
		// 窓 = 役の印
		FInPlate IpWin;   // 🔴 監査: 窓と札の印 = 板の中（窓の中の印の群 = ビット 1024 にも入る）
		const float Wx0 = Pxs + Pws * U86_Win[0], Wy0 = Pys + Phs * U86_Win[1], Wx1 = Pxs + Pws * U86_Win[2], Wy1 = Pys + Phs * U86_Win[3];
		RectLog(TEXT("WIN86"), TEXT("win"), Wx0, Wy0, Wx1 - Wx0, Wy1 - Wy0);
		if (GXGearCCHudSelfMark != 0 && !PartHidden(1024) && XGearCCHudMarkAt(HudMarkPart(Mine, Mine, Ri), (Wx0 + Wx1) * 0.5f, (Wy0 + Wy1) * 0.5f, FMath::Min(Wx1 - Wx0, Wy1 - Wy0) * 0.96f)) { ++GXGearCCHudP2N[0]; }   // 🔴 Ric 2026-12-10: 部品の印（自分のチームの色）
		else if (HasPart(RoleEmblem(Ri)) && !PartHidden(1024)) { LIcon((Wx0 + Wx1) * 0.5f, (Wy0 + Wy1) * 0.5f, FMath::Min(Wx1 - Wx0, Wy1 - Wy0) * 0.94f, RoleEmblem(Ri), CM, 0.30f, 1.2f); }
		// 左上の札 = 🔴 Ric が画で決める（xgear.CCHudTabMode: 0 = 役の印〔小さく・左寄せ〕= 既定 / 1 = 空 / 2 = HP の数）
		const float Tx0 = Pxs + Pws * U86_Tab[0], Ty0 = Pys + Phs * U86_Tab[1], Tx1 = Pxs + Pws * U86_Tab[2], Ty1 = Pys + Phs * U86_Tab[3];
		RectLog(TEXT("TAB86"), TEXT("win"), Tx0, Ty0, Tx1 - Tx0, Ty1 - Ty0);
		if (GXGearCCHudTabMode == 0 && HasPart(RoleEmblem(Ri)) && !PartHidden(1024)) { const float Ts = (Ty1 - Ty0) * 0.96f; if (!(GXGearCCHudSelfMark != 0 && XGearCCHudMarkAt(HudMarkPart(Mine, Mine, Ri), Tx0 + Ts * 0.62f, (Ty0 + Ty1) * 0.5f, Ts * 1.15f))) { LIcon(Tx0 + Ts * 0.62f, (Ty0 + Ty1) * 0.5f, Ts, RoleEmblem(Ri), CM, 0.30f, 1.15f); } }
		bHpInTab = GXGearCCHudTabMode == 2;
		XrEnd = FMath::Min(XrEnd, Pxs + Pws * U86_Body[2] - W * 0.003f);
	}
	else
	{
	// 札（役）
	// p270: 札 = 紋章の幅（b269 = お手本の幅 0.104 W に印 1 つで空に見えた = お手本の「アサルト」の字は消した分だけ縮める）
	LGlass(W * 0.014f, H * 0.806f, W * 0.040f, H * 0.042f, H * 0.008f, FLinearColor(CM.R, CM.G, CM.B, 0.80f), 0.55f, true, FLinearColor(CM.R * 0.40f, CM.G * 0.40f, CM.B * 0.55f, 1.f));
	if (GXGearCCHudSelfMark != 0 && XGearCCHudMarkAt(HudMarkPart(Mine, Mine, Ri), W * 0.034f, H * 0.827f, H * 0.040f)) { } else if (HasPart(RoleEmblem(Ri))) { LIcon(W * 0.034f, H * 0.827f, H * 0.034f, RoleEmblem(Ri), CM, 0.30f, 1.15f, 0.f, false, 1.f, 0.5f); }
	// 板
	LGlass(W * 0.005f, H * 0.848f, W * 0.275f, H * 0.128f, H * 0.012f);
	// 顔の窓
	LGlass(W * 0.013f, H * 0.858f, W * 0.059f, H * 0.108f, H * 0.008f, FLinearColor(CM.R, CM.G, CM.B, 0.55f), 0.55f, false);
	if (GXGearCCHudSelfMark != 0 && XGearCCHudMarkAt(HudMarkPart(Mine, Mine, Ri), W * 0.0425f, H * 0.912f, H * 0.090f)) { ++GXGearCCHudP2N[0]; } else if (HasPart(RoleEmblem(Ri))) { LIcon(W * 0.0425f, H * 0.912f, H * 0.078f, RoleEmblem(Ri), CM, 0.30f, 1.2f, 0.f, false, 1.f, 0.5f); }
	}
	// HP の数（右ぞろえ = お手本の「9,820 / 10,500」の所）
	FInPlate IpSelf;   // 🔴 監査（Ric 2026-11-25 の 4）: 数・棒・印 = 自機の板の中（下の体力の少ない時の画面の縁の光だけは外 = FOutPlate）
	const float K = Me->HP / FMath::Max(1.f, Me->MaxHP);
	LookHpGhost = (K >= LookHpGhost) ? K : FMath::Max(K, LookHpGhost - Dt * 0.6f);
	const FString S1 = FString::Printf(TEXT("%d"), FMath::CeilToInt(Me->HP)), S2 = FString::Printf(TEXT(" / %d"), FMath::RoundToInt(Me->MaxHP));
	const float Sh = Sb * 1.40f, Sm = Sb * 0.95f;
	const float W2 = LTextW(Canvas, F, S2, Sm), W1 = LTextW(Canvas, F, S1, Sh), Xr = XrEnd;
	const float Yh = H * 0.861f, Th = LTextH(Canvas, F, Sh);
	if (bHpInTab)
	{
		// 札の中に HP の数（札の高さは字の下限ちょうど = 1 つの大きさで）
		const float Tx0 = Pxs + Pws * U86_Tab[0], Ty0 = Pys + Phs * U86_Tab[1], Ty1 = Pys + Phs * U86_Tab[3];
		const FString S12 = S1 + S2;
		LText(Canvas, F, Tx0 + W * 0.004f, (Ty0 + Ty1) * 0.5f - LTextH(Canvas, F, Sm) * 0.5f, S12, K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f), Sm, 0);
	}
	else
	{
	LText(Canvas, F, Xr - W2 - W1, Yh, S1, K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f), Sh, 0);
	LText(Canvas, F, Xr - W2, Yh + (Th - LTextH(Canvas, F, Sm)) * 0.78f, S2, FLinearColor(0.82f, 0.87f, 0.94f), Sm, 0);
	}
	// 棒 3 本: 印の列 = 0.092 W（お手本の「HP」「EN」「BOOST」の字の所）
	const float Gx = W * 0.092f, Bx0 = W * 0.105f;
	GlyphPlus(Gx, H * 0.903f, H * 0.0060f, FLinearColor(0.80f, 0.95f, 0.85f, 1.f), 1.8f);
	LGauge(Canvas, Bx0, H * 0.896f, XrEnd - Bx0, H * 0.014f, K, HpCol(K), LookHpGhost);
	if (K < 0.25f)
	{
		FOutPlate Op;   // 画面の上下の縁の光 = 板の外（体力の少ない知らせ）
		const float Pu = 0.35f + 0.30f * (0.5f + 0.5f * FMath::Sin(Rt * 12.57f));
		LTile(Canvas, 0.f, H * 0.992f, W, H * 0.008f, FLinearColor(1.f, 0.30f, 0.25f, Pu));
		LTile(Canvas, 0.f, 0.f, W, H * 0.006f, FLinearColor(1.f, 0.30f, 0.25f, Pu * 0.8f));
	}
	// EN（ディフェンダー = 壁の回数・オペレーター = 飛行）= 棒 + 右の数（お手本の「100 / 100」は字の下限で棒の右へ）
	{
		const AXGearCCGameState* G5e = AXGearCCGameState::Get(GetWorld());
		const bool bDefEn = (Me->RoleIdx == 1) && G5e && (G5e->Rule5t & 1) != 0;   // 🔴 docs/78 §5t: ディフェンダーも EN を使う（バリア）= 棒は EN・壁の回数は Q の枠の札「×N」
		const int32 Meter = (Me->RoleIdx == 1 && !bDefEn) ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN));
		const float MeterK = (Me->RoleIdx == 1 && !bDefEn) ? float(Meter) / 2.f : float(Meter) / 100.f;
		const float Cyr = H * 0.929f;
		if (Me->RoleIdx == 1 && !bDefEn) { GlyphWall(Gx, Cyr, H * 0.0075f, FLinearColor(0.80f, 0.90f, 1.f, 1.f), 1.6f); }
		else if (Me->RoleIdx == 3) { GlyphWing(Gx, Cyr, H * 0.0075f, FLinearColor(0.80f, 0.90f, 1.f, 1.f), 1.6f); }
		else { GlyphBolt(Gx, Cyr, H * 0.0075f, FLinearColor(0.80f, 0.90f, 1.f, 1.f), 1.8f); }
		const float NumW = LTextW(Canvas, F, TEXT("100"), Sm) + W * 0.006f;
		LGauge(Canvas, Bx0, Cyr - H * 0.0045f, (XrEnd - NumW) - Bx0, H * 0.009f, MeterK, FLinearColor(0.40f, 0.80f, 1.f, 0.95f));
		LText(Canvas, F, XrEnd, Cyr - LTextH(Canvas, F, Sm) * 0.5f, FString::Printf(TEXT("%d"), Meter), FLinearColor(0.9f, 0.95f, 1.f), Sm, 2);
	}
	// ブースト = 6 つに区切った棒（お手本の「BOOST」の段の作り・% の数は出さない）
	if (Me->Move && Me->Move->HasBoost())
	{
		const bool bLow = Me->Move->BoostMeter < Me->Move->BoostMinStart || Me->Move->bBoostLock;
		const float Cyr = H * 0.953f, Bw = (XrEnd - W * 0.008f) - Bx0, Gp = W * 0.003f, Sw = (Bw - Gp * 5.f) / 6.f, Sh2 = H * 0.010f;
		GlyphBoost(Gx, Cyr, H * 0.0075f, bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), 1.8f);
		const float M = FMath::Clamp(Me->Move->BoostMeter, 0.f, 1.f) * 6.f;
		for (int32 s = 0; s < 6; ++s)
		{
			const float Xs = Bx0 + float(s) * (Sw + Gp), Fk = FMath::Clamp(M - float(s), 0.f, 1.f);
			LTile(Canvas, Xs, Cyr - Sh2 * 0.5f, Sw, Sh2, FLinearColor(0.f, 0.f, 0.02f, 0.50f));
			if (Fk > 0.f) { LTile(Canvas, Xs, Cyr - Sh2 * 0.5f, Sw * Fk, Sh2, bLow ? FLinearColor(0.55f, 0.58f, 0.64f, 0.9f) : (Me->Move->bBoosting ? FLinearColor(1.f, 1.f, 1.f, 0.98f) : FLinearColor(0.45f, 0.85f, 1.0f, 0.95f))); }
		}
		const float Xm = Bx0 + Bw * Me->Move->BoostMinStart;
		LLine(Canvas, Xm, Cyr - Sh2 * 0.8f, Xm, Cyr + Sh2 * 0.8f, FLinearColor(1.f, 1.f, 1.f, 0.7f), 1.5f);
	}
	// 🔴 監査の陰性対照（ビット 4）: 板の中から右の外へ出る字（板の中の字の群 = ビット 2048 で隠れる）= 道具が「板の中の字」を落とすか
	if (GXGearCCHudAuditBad & 4) { LText(Canvas, F, XrEnd - W * 0.030f, H * 0.905f, TEXT("8888888888"), FLinearColor(1.f, 0.9f, 0.5f, 1.f), Sm, 0); }
	static bool bFitLogged = false;
	if (!bFitLogged)
	{
		bFitLogged = true;
		const float Wmax = LTextW(Canvas, F, TEXT("1600"), Sh) + LTextW(Canvas, F, TEXT(" / 1600"), Sm);
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 見え 5 の自機の板の収まり（1 回）: HP の数の最悪「1600 / 1600」= %.0f px・置ける幅（顔の窓の右 〜 0.258 W）= %.0f px %s"),
		       Wmax, W * 0.258f - W * 0.080f, (Wmax <= W * 0.258f - W * 0.080f) ? TEXT("= 収まる") : TEXT("🔴 はみ出す"));
	}
}

// ════════════════════════════════════════════════════════════════════════════════════════════════
// 🔴 確かめ（Ric 2026-11-24・docs/94 §2.10）: 部品の並べ（xgear.CCHudPartSheet 1・既定 0）。試合の HUD の代わりに描く = 試合と同じ材・同じ書き方で枠に入った絵を撮る
//   上 = 右クリックの絵 5 つ（見本 RMB_in_U51C_A4 と同じ並び = アサルト・ディフェンダー・サポート・オペレーター・ジャマー）を枠 U51 に組み方 A で入れて 240 px（中心 x 160 + 320 k・y 190・使える光なし）
//   中 = 同じ 5 つを 38.4 px（見本の下の段 = 升 48 px に 0.8 倍を 3 倍に拡げた物の元。拡げるのは撮った後の道具 rmb_sheet_cmp.py）
//   下 = 役ごとの Q・E・F・右クリックを試合の大きさ（画面の高さ × 0.080・使える光あり = 試合の見え）+ 役の印（右クリックの絵）を名簿・自機の板・名札の大きさで（味方の色・相手の色）
// ════════════════════════════════════════════════════════════════════════════════════════════════
void AXGearCCHUD::DrawPartsSheet()
{
	if (!GL || !Canvas) { return; }
	LookOverlayBegin();
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = W / 1600.f;
	LTile(Canvas, 0.f, 0.f, W, H, FLinearColor(0.013f, 0.014f, 0.019f, 1.f));   // 見本の地（暗い灰紺）
	static const int32 Order[5] = { 0, 1, 2, 3, 4 };   // 見本の並び = 役の番号の順（アサルト・ディフェンダー・サポート・オペレーター・ジャマー）
	int32 NHave = 0, NMiss = 0;
	auto Art = [&](const TCHAR* Id) { if (HasPart(Id)) { ++NHave; return FName(Id); } ++NMiss; return FName(NAME_None); };
	// 上と中 = 見本と同じ「升 300 px / 48 px に枠を 0.8 倍」（見本の見出し: icon scale 0.8）= 枠 240 px / 38.4 px。使える光は出さない（見本は止まった絵 = 光の外の並びを比べる）
	for (int32 k = 0; k < 5; ++k)
	{
		const float S = 240.f * K, Cx = (160.f + 320.f * float(k)) * K, Cy = 190.f * K;
		LSkill(Cx - S * 0.5f, Cy - S * 0.5f, S, Art(LookRoleMark(Order[k])), 0.f, 0.f, 0.f, 0.f, -1.f, 0.f);
	}
	for (int32 k = 0; k < 5; ++k)
	{
		const float S = 48.f * 0.8f * K, Cx = (90.f + 180.f * float(k)) * K, Cy = 430.f * K;
		LSkill(Cx - S * 0.5f, Cy - S * 0.5f, S, Art(LookRoleMark(Order[k])), 0.f, 0.f, 0.f, 0.f, -1.f, 0.f);
	}
	// 下: 役ごとに Q・E・F・右クリック（試合の見え 5 の大きさ）
	const float S3 = H * 0.080f, P3 = S3 * 1.06f, Y3 = 560.f * K;
	for (int32 r = 0; r < 5; ++r)
	{
		const float X0 = (40.f + 312.f * float(r)) * K;
		for (int32 s = 0; s < 4; ++s)
		{
			const TCHAR* IdNew = (s < 3) ? XGearCCFlow::RoleSkillArtW(GetWorld(), r, s) : nullptr;   // 🔴 RI1 段 2b: 口が入 = 新しい技の絵
			const FString Id = IdNew ? FString(IdNew) : (s < 3) ? FString::Printf(TEXT("U%d"), 21 + r * 3 + s) : FString(LookRoleMark(r));
			LSkill(X0 + P3 * float(s), Y3, S3, Art(*Id), 0.f, 1.f, 0.f, 0.f, -1.f, 0.f);
		}
		// 役の印（右クリックの絵）= 自機の板の顔の窓（0.078 H・味方の色 0.30）・名簿（0.041 H・同じ）・名札（0.026 H・味方 / 相手の色 0.55）
		const float Y4 = Y3 + S3 + H * 0.090f;
		const FLinearColor Ca = XGearCCCfg::TeamColor(0, 0), Ce = XGearCCCfg::TeamColor(1, 0);
		const TCHAR* Mk = LookRoleMark(r);
		if (HasPart(Mk))
		{
			LIcon(X0 + H * 0.045f, Y4, H * 0.078f, Mk, Ca, 0.30f, 1.2f, 0.f, false, 1.f, 0.5f);
			LIcon(X0 + H * 0.125f, Y4, H * 0.041f, Mk, Ca, 0.30f, 1.15f, 0.f, false, 1.f, 0.5f);
			LIcon(X0 + H * 0.180f, Y4, H * 0.026f, Mk, Ca, 0.55f, 1.15f, 0.f, false, 1.f, 0.75f);
			LIcon(X0 + H * 0.220f, Y4, H * 0.026f, Mk, Ce, 0.55f, 1.15f, 0.f, false, 1.f, 0.75f);
		}
	}
	static double LastLog = -99.0;
	if (FPlatformTime::Seconds() - LastLog > 10.0)
	{
		LastLog = FPlatformTime::Seconds();
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-SHEET] 部品の並べ（xgear.CCHudPartSheet 1）: 枠に入れた絵 在る %d・無い %d（無い = 板と枠だけ）｜ 画面 %.0f × %.0f ｜ 枠 U51 %s"),
		       NHave, NMiss, W, H, HasPart(TEXT("U51")) ? TEXT("在る") : TEXT("🔴 無い"));
	}
}

// ════════════════════════════════════════════════════════════════════════════════════════════════
// 🔴 Ric 2026-11-24（指示 9）: CC の入口の画面 = タイトル・試合の用意・設定（xgear.CCFront 1）。意匠は CC に任された。
//   言葉 = 試合の画面と同じ（暗い藍のガラスの板・細い光の縁・字は少なく・字は LookMinPx 以上 = 1080p で 22 px・書体は今の既定 A）。
//   背景 = ハローベイスンの静止画 1 枚（T_CC_TitleBG = ゲームの中で撮った物）。入口の画面の間は世界を描かない（GameMode が止める）= 重い 3D を回さない。
//   名前 = X-GEAR（ゲーム）と CORE CONQUEST（モード）。押せる物 = 枠（XGearCCFlow::SetHits）+ キー（GameMode が読む）。マウスの下の札は縁を明るく（触れて分かる）。
//   🔴 寸法は画面の比（docs/64・固定 px を置かない）
// ════════════════════════════════════════════════════════════════════════════════════════════════
void AXGearCCHUD::DrawFrontMenu(int32 StageIdx, AXGearCCPawn* Me)
{
	using namespace XGearCCFlow;
	if (!GL || !Canvas) { return; }
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Rt = GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f;
	const EStage St = EStage(StageIdx);
	float Mx = -1.f, My = -1.f;
	if (APlayerController* PC = GetOwningPlayerController()) { PC->GetMousePosition(Mx, My); }
	auto Hover = [&](float X, float Y, float Bw, float Bh) { return Mx >= X && Mx <= X + Bw && My >= Y && My <= Y + Bh; };
	TArray<FBox2D> HitB;
	TArray<int32> HitA;
	auto Sc = [&](float Hk) { return (H * Hk) / KPx; };   // 字の高さ（画面の高さの比）→ LText の倍率
	const FLinearColor Ink(0.95f, 0.97f, 1.0f, 1.f), Dim(0.72f, 0.78f, 0.88f, 1.f), Cyan(0.55f, 0.86f, 1.0f, 1.f), Gold(1.f, 0.85f, 0.45f, 1.f);
	const FLinearColor EdgeN(0.80f, 0.92f, 1.0f, 0.55f), EdgeH(0.70f, 0.95f, 1.0f, 1.0f);
	// 押せる札 = ガラスの板（ぼかさない = 板の上の札）+ 字。Prime = 主の札（金の縁・ゆっくり脈打つ）。Key = 右の端の小さなキーの字（空 = 出さない）
	auto Button = [&](float X, float Y, float Bw, float Bh, const TCHAR* Label, const TCHAR* Key, int32 Act, bool bPrime, const FLinearColor& BaseIn = FLinearColor(0.010f, 0.016f, 0.045f, 1.f), bool bOn = false)
	{
		const bool bHov = Hover(X, Y, Bw, Bh);
		const float Pu = bPrime ? 0.78f + 0.17f * (0.5f + 0.5f * FMath::Sin(Rt * 2.6f)) : 1.f;
		FLinearColor E = bHov ? EdgeH : (bPrime ? FLinearColor(Gold.R, Gold.G, Gold.B, Pu) : EdgeN);
		if (bOn) { E = FLinearColor(BaseIn.R * 2.2f + 0.25f, BaseIn.G * 2.2f + 0.25f, BaseIn.B * 2.2f + 0.25f, 1.f); }
		const FLinearColor Base = bHov ? FLinearColor(BaseIn.R + 0.03f, BaseIn.G + 0.05f, BaseIn.B + 0.08f, 1.f) : BaseIn;
		LGlass(X, Y, Bw, Bh, H * 0.010f, E, bHov ? 0.82f : 0.70f, false, Base);
		FInPlate IpB(X, Y, Bw, Bh);   // 🔴 監査（Ric 2026-11-25 の 3・4）: 札の字 = 札の箱の内（書体を替えて出ないか）
		const float Ts = Sc(0.028f), Th = LTextH(Canvas, F, Ts);
		LText(Canvas, F, X + Bw * 0.5f, Y + Bh * 0.5f - Th * 0.52f, Label, bOn || bHov ? FLinearColor::White : Ink, Ts, 1);
		if (Key && *Key) { LText(Canvas, F, X + Bw - H * 0.012f, Y + Bh * 0.5f - LTextH(Canvas, F, Sc(0.018f)) * 0.52f, Key, FLinearColor(Dim.R, Dim.G, Dim.B, 0.85f), Sc(0.018f), 2); }
		HitB.Add(FBox2D(FVector2D(X, Y), FVector2D(X + Bw, Y + Bh)));
		HitA.Add(Act);
	};
	// ---- 背景 = ハローベイスンの静止画（入口の画面の外へは出さない）。試合の用意・設定は少し沈める（字の板が主）----
	//    ガラスの板（左）は、この絵をぼかして写す（枚の画素で確かめた = 導線のゲートの「板の下の帯と背景の相関」0.99・陰性対照つき）
	if (HasPart(TEXT("TitleBG"))) { LTex(0.f, 0.f, W, H, TEXT("TitleBG"), St == EStage::Title ? FLinearColor::White : FLinearColor(0.58f, 0.60f, 0.66f, 1.f)); }
	else { LTile(Canvas, 0.f, 0.f, W, H, FLinearColor(0.012f, 0.016f, 0.040f, 1.f)); }
	if (St == EStage::Title)
	{
		// 左のガラスの板 1 枚（後ろをぼかす）= 名前と札。右は背景（盤面）を見せる
		const float Px0 = W * 0.045f, Py0 = H * 0.13f, Pw = W * 0.285f, Ph = H * 0.74f;
		LGlass(Px0, Py0, Pw, Ph, H * 0.018f, FLinearColor(0.80f, 0.92f, 1.0f, 0.60f), 0.46f, true);
		FInPlate IpP(Px0, Py0, Pw, Ph);
		const float X0 = Px0 + W * 0.030f;
		LText(Canvas, F, X0, Py0 + H * 0.050f, TEXT("X-GEAR"), Ink, Sc(0.088f), 0);
		LText(Canvas, F, X0 + W * 0.003f, Py0 + H * 0.165f, TEXT("CORE CONQUEST"), Cyan, Sc(0.034f), 0);
		LLine(Canvas, X0, Py0 + H * 0.228f, Px0 + Pw - W * 0.030f, Py0 + H * 0.228f, FLinearColor(0.60f, 0.86f, 1.0f, 0.55f), 1.5f);
		const float Bw = Pw - W * 0.060f, Bh = H * 0.072f, Gp = H * 0.020f;
		float Y = Py0 + H * 0.285f;
		Button(X0, Y, Bw, Bh, TEXT("プレイ"), TEXT("1"), 41, true); Y += Bh + Gp;
		Button(X0, Y, Bw, Bh, TEXT("設定"), TEXT("2"), 42, false); Y += Bh + Gp;
		Button(X0, Y, Bw, Bh, TEXT("終了"), TEXT("3"), 43, false); Y += Bh + Gp;
#if !UE_BUILD_SHIPPING
		// 開発の版だけ = Ric の確認部屋（配る版〔Shipping〕には出さない）
		Button(X0, Y + H * 0.010f, Bw, Bh * 0.80f, TEXT("確認部屋（開発の版）"), TEXT("4"), 44, false, FLinearColor(0.020f, 0.018f, 0.030f, 1.f));
#endif
	}
	else if (St == EStage::Setup)
	{
		const float Pw = W * 0.46f, Ph = H * 0.50f, Px0 = W * 0.5f - Pw * 0.5f, Py0 = H * 0.21f;
		LGlass(Px0, Py0, Pw, Ph, H * 0.018f, FLinearColor(0.80f, 0.92f, 1.0f, 0.60f), 0.52f, true);
		FInPlate IpP(Px0, Py0, Pw, Ph);
		LText(Canvas, F, W * 0.5f, Py0 + H * 0.030f, TEXT("試合の用意"), Ink, Sc(0.036f), 1);
		const FXGearSettings& Bs = XGearSettings();
		const int32 Mine = Me ? Me->Team : 0;
		static const TCHAR* Ln[3] = { TEXT("弱い"), TEXT("普通"), TEXT("強い") };
		for (int32 Row = 0; Row < 2; ++Row)
		{
			const float Ry = Py0 + H * (0.135f + 0.115f * float(Row));
			const int32 Forced = BotLevelForced(Row == 0 ? Mine : 1 - Mine);   // 試しの口が効いている = 実際の強さを出す（計器に嘘を出さない）
			const int32 Sel = Forced >= 0 ? Forced : FMath::Clamp(Row == 0 ? Bs.BotLevelAlly : Bs.BotLevelFoe, 0, 2);
			const FLinearColor Tc = XGearCCCfg::TeamColor(Row == 0 ? Mine : 1 - Mine, Mine);
			LText(Canvas, F, Px0 + W * 0.025f, Ry + H * 0.012f, Row == 0 ? TEXT("味方の bot") : TEXT("相手の bot"), Lift(Tc, 0.35f), Sc(0.027f), 0);
			const float Bw = W * 0.082f, Bh = H * 0.062f, Gp = W * 0.008f, Bx0 = Px0 + Pw - W * 0.025f - (3.f * Bw + 2.f * Gp);
			for (int32 k = 0; k < 3; ++k)
			{
				const bool bOn = (k == Sel);
				const FString Lb = bOn ? FString::Printf(TEXT("◆ %s"), Ln[k]) : FString(Ln[k]);   // 色だけで伝えない
				Button(Bx0 + float(k) * (Bw + Gp), Ry, Bw, Bh, *Lb, TEXT(""), (Row == 0 ? 21 : 31) + k, false,
				       bOn ? FLinearColor(Tc.R * 0.40f, Tc.G * 0.40f, Tc.B * 0.40f, 1.f) : FLinearColor(0.010f, 0.016f, 0.045f, 1.f), bOn);
			}
			if (Forced >= 0) { LText(Canvas, F, Px0 + W * 0.025f, Ry + Bh + H * 0.004f, TEXT("試しの口が効いている"), Gold, Sc(0.020f), 0); }
		}
		// 次へ（主）・戻る
		const float Bw = W * 0.150f, Bh = H * 0.068f, Y = Py0 + Ph - Bh - H * 0.040f;
		Button(W * 0.5f - Bw - W * 0.010f, Y, Bw, Bh, TEXT("戻る"), TEXT("Esc"), 46, false);
		Button(W * 0.5f + W * 0.010f, Y, Bw, Bh, TEXT("次へ"), TEXT("Enter"), 45, true);
	}
	else if (St == EStage::Settings)
	{
		const int32 N = XGearCCCfg::SettingsRowCount();
		const float Rp = H * 0.066f, Pw = W * 0.50f, Ph = H * 0.20f + Rp * float(N), Px0 = W * 0.5f - Pw * 0.5f, Py0 = H * 0.5f - Ph * 0.5f;
		LGlass(Px0, Py0, Pw, Ph, H * 0.018f, FLinearColor(0.80f, 0.92f, 1.0f, 0.60f), 0.56f, true);
		FInPlate IpP(Px0, Py0, Pw, Ph);
		LText(Canvas, F, W * 0.5f, Py0 + H * 0.025f, TEXT("設定"), Ink, Sc(0.036f), 1);
		const float Bs = H * 0.050f;
		for (int32 r = 0; r < N; ++r)
		{
			const float Ry = Py0 + H * 0.095f + Rp * float(r), Cy = Ry + Bs * 0.5f;
			const float Ts = Sc(0.024f), Th = LTextH(Canvas, F, Ts);
			LText(Canvas, F, Px0 + W * 0.025f, Cy - Th * 0.52f, XGearCCCfg::SettingsRowName(r), Dim, Ts, 0);
			const float Bp = Px0 + Pw - W * 0.025f - Bs, Bm = Bp - Bs - W * 0.006f;
			LText(Canvas, F, Bm - W * 0.012f, Cy - Th * 0.52f, XGearCCCfg::SettingsRowValue(r), Ink, Ts, 2);
			Button(Bm, Ry, Bs, Bs, TEXT("−"), TEXT(""), 60 + r * 2, false);
			Button(Bp, Ry, Bs, Bs, TEXT("+"), TEXT(""), 61 + r * 2, false);
		}
		const float Bw = W * 0.180f, Bh = H * 0.064f;
		Button(W * 0.5f - Bw * 0.5f, Py0 + Ph - Bh - H * 0.030f, Bw, Bh, TEXT("戻る（保存）"), TEXT("Esc"), 59, true);
	}
	SetHits(HitB, HitA);
	static float LastLog = -99.f;
	if (Rt - LastLog > 10.f)
	{
		LastLog = Rt;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FRONT] %s を描いた: 押せる札 %d・背景の絵 %s・世界の描画 %s"), StageName(St), HitB.Num(),
		       HasPart(TEXT("TitleBG")) ? TEXT("在る") : TEXT("🔴 無い（暗い地）"),
		       (GetWorld() && GetWorld()->GetGameViewport() && GetWorld()->GetGameViewport()->bDisableWorldRendering) ? TEXT("止めている") : TEXT("描いている"));
	}
}


// ═════════════════════════════════════════════════════════════════════
// 🔴 tune6 段 4b（Ric 2026-12-11・docs/94 §2.14・docs/78 §5z-31）: HUD の全刷新（HUD3）
//   部品 = assets/ui/core_conquest/hud3/（T_CC_H3_<名前>・枠の下に敷く暗い板 = T_CC_H3_<名前>_back）。字と棒の中身と輪の満ちはゲームが描く（絵に字は無い）。
//   寸法の単位 U = 画面の高さ ÷ 900（完成の画 1600 × 900 の 1 画素）。左の物は左の端から・真ん中の物は画面の中心から置く。
//   色 = 実際のチームの色（得点の板は自チームがいつも左 = 自チームが赤なら鏡の絵・コアの印と輪は青 / 赤 / 中立の絵）。枠の色は絵のまま（チームで変えない）。
//   作り直さない物 = スキルの列・右の丸・マップ（前の描きのまま）。口 xgear.CCHud3 0 = 前の HUD 全体。
// ═════════════════════════════════════════════════════════════════════
namespace
{
	// 枠の部品: 絵の左上 (X, Y)・絵の 1 画素 = S 画素。暗い板（在れば）を先に敷く
	//   Bright < 1 = 枠の色だけ暗くする（倒れている間）= 下の暗い板は薄くしない（批評: 全体を半透明にすると白い床の上で乳白色に見えた）
	void H3PartBack(const TCHAR* Id, float X, float Y, float S, float Alpha = 1.f, bool bOver = false)
	{
		const UTexture2D* Tx = UXGearCCHudWidget::PartTex(FName(H3RedId(Id)));
		if (!Tx || S <= 0.f) { return; }
		const float Wd = float(Tx->GetSizeX()) * S, Hd = float(Tx->GetSizeY()) * S;
		const FString Bk = FString(Id).EndsWith(TEXT("_m")) ? FString(Id).LeftChop(2) + TEXT("_back_m") : FString(Id) + TEXT("_back");
		const float Ba = XGearCCCfg::Hud3Back();
		if (Ba > 0.01f && HasPart(*Bk)) { LTex(X, Y, Wd, Hd, *Bk, FLinearColor(1.f, 1.f, 1.f, Alpha * Ba), 0.f, bOver); }
	}
	void H3PartFrame(const TCHAR* Id, float X, float Y, float S, float Alpha = 1.f, bool bOver = false, float Bright = 1.f)
	{
		const TCHAR* Fr = H3RedId(Id);   // 🔴 tune7: 枠の色 = 自チームの色（赤の版が在る枠だけ・暗い板は同じ物）
		const UTexture2D* Tx = UXGearCCHudWidget::PartTex(FName(Fr));
		if (!Tx || S <= 0.f) { return; }
		LTex(X, Y, float(Tx->GetSizeX()) * S, float(Tx->GetSizeY()) * S, Fr, FLinearColor(Bright, Bright, Bright, Alpha), 0.f, bOver);
	}
	// 暗い板 → 枠の絵（デフォルメの機体 v5 の地は、この 2 つの間に挟む = H3PartBack → 地 → H3PartFrame → 機首の側）
	void H3Part(const TCHAR* Id, float X, float Y, float S, float Alpha = 1.f, bool bOver = false, float Bright = 1.f)
	{
		H3PartBack(Id, X, Y, S, Alpha, bOver);
		H3PartFrame(Id, X, Y, S, Alpha, bOver, Bright);
	}
	// 塗った円（下敷き）= 3 画素の横の帯を重ねずに並べる
	void H3Disc(UCanvas* C, float Cx, float Cy, float R, const FLinearColor& Col)
	{
		if (R <= 2.f || Col.A <= 0.01f) { return; }
		const float Step = 3.f;
		for (float Y = FMath::FloorToFloat(Cy - R); Y < Cy + R; Y += Step)
		{
			const float Dy = (Y + Step * 0.5f) - Cy;
			if (FMath::Abs(Dy) >= R) { continue; }
			const float Hf = FMath::Sqrt(R * R - Dy * Dy);
			LTile(C, FMath::RoundToFloat(Cx - Hf), Y, FMath::RoundToFloat(Hf * 2.f), Step, Col);
		}
	}
	// 字: 縦の真ん中 Cy・em の画素 Px（字の下限 LookMinPx より小さくはならない）
	float H3Text(UCanvas* C, float X, float Cy, const FString& S, const FLinearColor& Col, float Px, int32 Align = 0)
	{
		const float PxE = FMath::Max(Px, LookMinPx);
		return LText(C, XGearCCCfg::HudFont(), X, Cy - PxE * 0.63f, S, Col, Px / KPx, Align);
	}
	float H3TextW(UCanvas* C, const FString& S, float Px) { return LTextW(C, XGearCCCfg::HudFont(), S, Px / KPx); }
	// 斜めの棒の中身（平行四辺形）: 下の辺の左の端 X・上の端 Y・幅 Wd・高さ Hd・上の辺は右へ Sl ずれる。細い横の帯を重ねて描く
	void H3Bar(UCanvas* C, float X, float Y, float Wd, float Hd, float Sl, const FLinearColor& Col)
	{
		if (Wd <= 0.5f || Hd <= 0.5f) { return; }
		if (GH4Live) { H4Trap(C, X, Y, Wd, Hd, Sl, 1.f, -1.f, Col); return; }   // 🔴 HUD4（批評役 2 回目 = 端の段差）: 1 画素の帯の平行四辺形
		const int32 N = FMath::Clamp(FMath::CeilToInt(Hd / 2.f), 2, 10);
		for (int32 i = 0; i < N; ++i)
		{
			const float Tm = (float(i) + 0.5f) / float(N);
			LTile(C, X + Sl * (1.f - Tm), Y + Hd * float(i) / float(N), Wd, Hd / float(N) + 0.35f, Col);
		}
	}
	// 輪の弧（上から時計回りに Frac の分）。細い線 = 折れ線 1 本（継ぎ目が出ない）/ 太い線（3 画素より太い）= 短い線を少し重ねて並べる（Slate の太い折れ線は短い区間で消える = 1 回目の枚）
	void H3Arc(float Cx, float Cy, float R, float Frac, const FLinearColor& Col, float Th, float CloseOvPx = 0.f)
	{
		Frac = FMath::Clamp(Frac, 0.f, 1.f);
		if (!GL || Frac <= 0.002f) { return; }
		if (Th > 3.f)
		{
			const int32 Ns = FMath::Max(2, FMath::CeilToInt(140.f * Frac));
			const float Da = UE_TWO_PI * Frac / float(Ns), Ov = Da * 0.55f;   // 2 回目の枚: 0.18 では継ぎ目が粒に見えた = 重ねを増やす
			for (int32 k = 0; k < Ns; ++k)
			{
				const float A0 = -UE_HALF_PI + Da * float(k) - (k > 0 ? Ov : 0.f), A1 = -UE_HALF_PI + Da * float(k + 1) + (k < Ns - 1 ? Ov : 0.f);
				FXGearCCHudLine Ln; Ln.A = FVector2f(Cx + FMath::Cos(A0) * R, Cy + FMath::Sin(A0) * R); Ln.B = FVector2f(Cx + FMath::Cos(A1) * R, Cy + FMath::Sin(A1) * R); Ln.Col = Col; Ln.Th = Th;
				GL->Lines.Add(Ln);
			}
			return;
		}
		FXGearCCHudPoly Po; Po.Col = Col; Po.Th = Th;
		const int32 N = FMath::Max(3, FMath::CeilToInt(120.f * Frac));
		Po.Pts.Reserve(N + 1);
		// 🔴 HUD4g 直し 3: 全円の細い線 = 始まりと終わり（12 時）の端のぼかしが両方から掛かって 1 画素の暗い切れ目になる → CloseOvPx 画素だけ先まで描いて閉じる（既定 0 = 前と同じ点の並び）
		// 🔴 HUD4i 直し ①: 呼ぶ側が渡さない全円も閉じる（0 = 前）。太さ 1.2 px 以下の線は重ね 1.0 px まで（1.5 px では薄い 1 px の線の継ぎ目が明るい点になった = build_i1 の測り）
		const float ClosePx = (CloseOvPx > 0.f) ? CloseOvPx : FMath::Max(0.f, (Th <= 1.2f) ? FMath::Min(GXGearCCH4ArcClose, 1.0f) : GXGearCCH4ArcClose);
		const float Sw = UE_TWO_PI * Frac + ((Frac >= 0.999f && ClosePx > 0.f && R > 1.f) ? ClosePx / R : 0.f);
		for (int32 k = 0; k <= N; ++k) { const float A = -UE_HALF_PI + Sw * float(k) / float(N); Po.Pts.Add(FVector2f(Cx + FMath::Cos(A) * R, Cy + FMath::Sin(A) * R)); }
		GL->Polys.Add(MoveTemp(Po));
	}
	// ひし形の印（v5）: 中心・絵の幅 Wd。無い = 前の役の印
	bool H3Mark(FName Part, float Cx, float Cy, float Wd, float Alpha, bool bOver = false)
	{
		if (Part.IsNone() || Wd <= 0.f) { return false; }
		const float Sc = Wd * 256.f / 203.f;
		LTex(Cx - Sc * 0.5f, Cy - Sc * 0.5f, Sc, Sc, *Part.ToString(), FLinearColor(1.f, 1.f, 1.f, Alpha), 0.f, bOver);
		return true;
	}
	// 🔴 tune7（Ric「左下のアイコンがずれている」）: v5 の印は逆三角の宝石の形 = 絵の中心で置くと、ひし形の受けの中で上へ寄って見える。
	//   → 印の形がちょうど収まるひし形の中心と半径（生成物 H5M_Fit = 絵から測った数）を、受けの中心と内側の半径 R に合わせて置く。v5 の絵でない時 = false（呼ぶ側が前の置き方で描く）
	bool H3MarkFit(int32 Team, int32 Mine, int32 Role, float Cx, float Cy, float R, float Alpha, bool bOver = false)
	{
		if (XGearCCCfg::Hud3Fit() == 0 || R <= 0.5f || Role < 0) { return false; }
		const FName Part = AXGearCCHUD::HudMarkPart(Team, Mine, Role);
		if (Part.IsNone() || !Part.ToString().StartsWith(TEXT("H5M_"))) { return false; }
		const float* F = XGearCCHudPartsGen::H5M_Fit[XGearCCCfg::TeamIsBlue(Team, Mine) ? 0 : 1][FMath::Clamp(Role, 0, 4)];
		const float Sc = R / FMath::Max(1.f, F[2]);   // 絵の 1 画素 = Sc 画素
		LTex(Cx - F[0] * Sc, Cy - F[1] * Sc, 256.f * Sc, 256.f * Sc, *Part.ToString(), FLinearColor(1.f, 1.f, 1.f, Alpha), 0.f, bOver);
		return true;
	}
	const FLinearColor H3Ice(0.86f, 0.93f, 1.f, 1.f);      // 字の色（名前・見出し）
	const FLinearColor H3Sub(0.66f, 0.76f, 0.90f, 1.f);    // 補足の字
}

void AXGearCCHUD::DrawH3Top(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	const float H = Canvas->ClipY, W = Canvas->ClipX, U = H / 900.f, Cx = W * 0.5f, Rt = GetWorld()->GetTimeSeconds();
	const int32 Mine = Me->Team, Theirs = 1 - Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine), CT = XGearCCCfg::TeamColor(Theirs, Mine);
	const bool bMineBlue = XGearCCCfg::TeamIsBlue(Mine, Mine);
	const float Rem = (G->MatchStartTime >= 0.f) ? G->Remaining() : G->MatchLengthSec;
	const bool bEndg = G->Phase == EXGearCCPhase::Endgame, bOver = G->Phase == EXGearCCPhase::Overtime;
	// ① 得点の板（絵 778 × 120・青が左 = 自チームが青 / 鏡の絵 = 自チームが赤）+ 得点 2 つ + 時計
	{
		const float Ss = 0.784f * U, Px0 = Cx - 389.f * Ss, Py0 = -18.f * U;
		H3Part(bMineBlue ? TEXT("H3_score_plate") : TEXT("H3_score_plate_m"), Px0, Py0, Ss);
		FBigNum Bn;
		const float Ys = Py0 + 62.f * Ss;
		H3Text(Canvas, Cx - 105.f * U, Ys, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Mine))), Lift(CM, 0.45f), 31.f * U, 1);
		H3Text(Canvas, Cx + 105.f * U, Ys, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Theirs))), Lift(CT, 0.45f), 31.f * U, 1);
		const FLinearColor ClockC = bOver ? Hot : (bEndg ? Amber : FLinearColor::White);
		H3Text(Canvas, Cx, Ys - 4.f * U, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, 29.f * U, 1);
	}
	// ② コアの印 3 つ（サブ 1・コア・サブ 2 の持ち主 = 青 / 赤 / 中立の絵）。制圧の進み = 印の周りの弧（制圧している側の色）・争奪 = 琥珀色の脈
	{
		const float Yc = 78.f * U;
		auto Mark = [&](float Xc, float Sz, int8 OwnS, int8 Cap, float Pg, bool bContest)
		{
			const TCHAR* Id = OwnS < 0 ? TEXT("H3_coremark_neutral") : (XGearCCCfg::TeamIsBlue(OwnS, Mine) ? TEXT("H3_coremark_blue") : TEXT("H3_coremark_red"));
			LTex(Xc - Sz * 0.5f, Yc - Sz * 0.5f, Sz, Sz, Id);
			const float Rr = Sz * 0.31f;
			if (bContest) { const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f)); H3Arc(Xc, Yc, Rr, 1.f, FLinearColor(Amber.R, Amber.G, Amber.B, Pu), 2.f * U); }
			else if (Cap >= 0 && OwnS != Cap && Pg > 0.f) { const FLinearColor Cc = XGearCCCfg::TeamColor(Cap, Mine); H3Arc(Xc, Yc, Rr, Pg, FLinearColor(Cc.R, Cc.G, Cc.B, 0.98f), 2.f * U); }
		};
		Mark(Cx - 60.f * U, 68.f * U, G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
		Mark(Cx, 76.f * U, G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
		Mark(Cx + 60.f * U, 68.f * U, G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);
	}
	// ③ コアの制圧の棒（絵 605 × 84 = 枠だけ・見本の中身は抜いてある）。中身 = 自チームが左から・相手が右から（前の棒と同じ数え方）
	{
		const float Sb2 = 0.78f * U, X0 = Cx - 302.5f * Sb2, Y0 = 85.f * U;
		H3Part(TEXT("H3_capture_bar"), X0, Y0, Sb2);
		const int8 OwnC = G->CoreOwner, Cap = G->CoreCapTeam;
		const float Pg = FMath::Clamp(G->CoreProgress, 0.f, 1.f);
		float Km = 0.f, Kt = 0.f;
		if (OwnC == Mine) { Km = 1.f; if (Cap == Theirs) { Kt = Pg; Km = 1.f - Pg; } }
		else if (OwnC == Theirs) { Kt = 1.f; if (Cap == Mine) { Km = Pg; Kt = 1.f - Pg; } }
		else { if (Cap == Mine) { Km = Pg; } else if (Cap == Theirs) { Kt = Pg; } }
		const float Fx = X0 + 40.f * Sb2, Fw = 516.f * Sb2, Fy = Y0 + 36.5f * Sb2, Fh = 12.f * Sb2, Sl = 6.f * Sb2;
		H3Bar(Canvas, Fx, Fy, Fw, Fh, Sl, FLinearColor(0.f, 0.f, 0.02f, 0.45f));
		H3Bar(Canvas, Fx, Fy, Fw * Km, Fh, Sl, FLinearColor(CM.R, CM.G, CM.B, 0.96f));
		H3Bar(Canvas, Fx + Fw * (1.f - Kt), Fy, Fw * Kt, Fh, Sl, FLinearColor(CT.R, CT.G, CT.B, 0.96f));
		if (Km > 0.005f && Km < 0.995f) { const float Xm = Fx + Fw * Km; LLine(Canvas, Xm + Sl + 1.f, Fy - 2.f * U, Xm - 1.f, Fy + Fh + 2.f * U, FLinearColor(1.f, 1.f, 1.f, 0.92f), 2.f * U); }
		if (G->bCoreContested)
		{
			const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f));
			const FLinearColor Ac(Amber.R, Amber.G, Amber.B, Pu);
			LLine(Canvas, Fx + Sl, Fy - 2.f, Fx + Sl + Fw, Fy - 2.f, Ac, 2.f); LLine(Canvas, Fx, Fy + Fh + 2.f, Fx + Fw, Fy + Fh + 2.f, Ac, 2.f);
		}
		FBigNum Bn;
		const float Yp = Y0 + 42.f * Sb2;
		H3Text(Canvas, X0 + 12.f * Sb2, Yp, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Km * 100.f)), Lift(CM, 0.35f), 22.f * U, 2);
		H3Text(Canvas, X0 + 593.f * Sb2, Yp, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Kt * 100.f)), Lift(CT, 0.35f), 22.f * U, 0);
	}
	// ④ 終盤までの時計（砂時計 + 残り）= 棒の下。🔴 tune7（Ric 2026-12-11 16:45「砂時計は外す」）: 既定は出さない（xgear.CCHud3Hourglass 1 = 前 = 出す）。帯が出ている間は出さない
	if (!bLookBannerOn && XGearCCCfg::Hud3Hourglass() != 0)
	{
		const float ToEnd = G->EndgameAtSec - G->Elapsed(), Yc = 152.f * U, Gr = 7.f * U;
		if (G->Phase == EXGearCCPhase::Playing && G->MatchStartTime >= 0.f && ToEnd > 0.f)
		{
			const FLinearColor C = ToEnd <= 20.f ? Amber : FLinearColor(0.82f, 0.87f, 0.96f, 1.f);
			const FString S = FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(ToEnd) / 60, FMath::FloorToInt(ToEnd) % 60);
			const float Tw = H3TextW(Canvas, S, 18.f * U), X0 = Cx - (Gr * 2.f + 6.f * U + Tw) * 0.5f;
			GlyphHourglass(X0 + Gr, Yc, Gr, C, 2.f);
			H3Text(Canvas, X0 + Gr * 2.f + 6.f * U, Yc, S, C, 18.f * U, 0);
		}
		else if (bEndg) { GlyphHourglass(Cx, Yc, Gr, Amber, 2.5f); }
		else if (bOver) { const float Pu = 0.6f + 0.4f * FMath::Sin(Rt * 6.f); GlyphHourglass(Cx, Yc, Gr, FLinearColor(Hot.R, Hot.G, Hot.B, Pu), 2.5f); }
	}
	#if !UE_BUILD_SHIPPING
	{
		// 🔴 確かめの並べ（xgear.CCHudChibiSheet 1・出荷の版に無い）: 5 ロールのデフォルメの機体 v5 を、出す 4 か所の大きさ（自分のパネル・味方の列・名札・キルログ）で、
		//   左 = 自チームの色の枠・右 = 相手チームの色の枠で並べる = アサルトとジャマーの見分け・小さい所の読みやすさを、今の場面の上で見る
		static int32 GSheet = 0;
		static FAutoConsoleVariableRef CVarSheet(TEXT("xgear.CCHudChibiSheet"), GSheet, TEXT("CC 確かめ: 1 = デフォルメの機体 v5 の 5 ロールを 4 つの大きさ・2 つの枠の色で画面に並べる（既定 0）"));
		if (GSheet != 0)
		{
			const float Rs[4] = { XGearCCHudPartsGen::H3_PP2_Sock[2] * 1.05f * U, XGearCCHudPartsGen::H3_AR_Sock[2] * 0.635f * U, H * 0.026f * 0.66f, 12.f * U };
			const float Ys[4] = { 300.f * U, 425.f * U, 495.f * U, 550.f * U };
			for (int32 g = 0; g < 2; ++g)
			{
				const FLinearColor Cg = g == 0 ? CM : CT;
				for (int32 r = 0; r < 5; ++r)
				{
					const TCHAR* Sb = nullptr; const TCHAR* Sf = nullptr;
					if (!H3Chibi5(r, 15, Sb, Sf)) { continue; }
					const float Xc = Cx + (g == 0 ? -545.f : 45.f) * U + float(r) * 112.f * U + 28.f * U;
					for (int32 k = 0; k < 4; ++k)
					{
						H3Chibi5At(Sb, Xc, Ys[k], Rs[k], 1.f);
						GlyphDiamond(Xc, Ys[k], Rs[k], Cg, FMath::Max(1.5f, (k == 0 ? 2.6f : 1.6f) * U));
						H3Chibi5At(Sf, Xc, Ys[k], Rs[k], 1.f, 1.f, true);
					}
				}
			}
		}
	}
	#endif
	if (Rt < LookH3LogT - 11.f) { LookH3LogT = -99.f; }   // 世界が替わると時刻が 0 へ戻る
	if (Rt - LookH3LogT >= 10.f)
	{
		LookH3LogT = Rt;
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD3] HUD の全刷新で描いた（xgear.CCHud3 %d・暗い板 %.2f・書体の組 %d・暗闇の中の明るさ × %.2f〔暗闇の重み %.2f〕）: 画面 %.0f × %.0f・単位 U %.3f・自チーム = %s（得点の板 = %s）・復帰待ち %d ｜ tune7: 枠 = %s（口 %d）・砂時計 %d・照準 × %.3f・パネル %d（右の線 %.0f px）・当てはめ %d・デフォルメ（口 %d・試し %d・画 v1 %d・版 %d・その版の役 %d）この 10 秒に描いた数 列 %d / パネル %d / キルログ %d / 名札 %d・倒した敵の印（口 %d）%d フレーム（うちデフォルメの機体 %d）"),
		       XGearCCCfg::Hud3(), XGearCCCfg::Hud3Back(), UXGearCCHudWidget::FontSet(), XGearCCCfg::HudDarkDim(), XGearCCDark::Shown(), W, H, U,
		       bMineBlue ? TEXT("青") : TEXT("赤"), bMineBlue ? TEXT("そのまま") : TEXT("鏡の絵"), Me->bDead ? 1 : 0,
		       GH3Red ? TEXT("赤の版") : TEXT("青の版"), XGearCCCfg::Hud3TeamFrame(), XGearCCCfg::Hud3Hourglass(), XGearCCCfg::HudXhair5(), XGearCCCfg::Hud3Panel(), LookPanelRightPx, XGearCCCfg::Hud3Fit(),
		       XGearCCCfg::HudChibi(), XGearCCCfg::HudChibiTest(), int32(XGearCCHudPartsGen::HudChibi_N), XGearCCCfg::HudChibiVer(), (XGearCCCfg::HudChibiVer() == 6) ? int32(XGearCCHudPartsGen::HudChibi6_N) : int32(XGearCCHudPartsGen::HudChibi5_N), GH3ChibiN[0], GH3ChibiN[1], GH3ChibiN[2], GH3ChibiN[3], XGearCCCfg::Hud3Killer(), GH3KillerN, GH3KillerChibiN);
		GH3ChibiN[0] = GH3ChibiN[1] = GH3ChibiN[2] = GH3ChibiN[3] = 0; GH3KillerN = 0; GH3KillerChibiN = 0;
	}
}

void AXGearCCHUD::DrawH3Allies(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// 左上: 味方の列 = 1 行 = 枠 ally_row + ひし形の印（v5・自チームの色）+ 名前 + 細い体力の棒。🔴 行の数は居る味方の数（今 3・5 対 5 なら 4 = 同じ刻みで下へ伸びる・キルログはその下）
	const float H = Canvas->ClipY, U = H / 900.f;
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine);
	TArray<AXGearCCPawn*> Al;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(MyTs && MyTs->Decoys.Contains(*It)) && It->MaxHP > 0.f) { Al.Add(*It); } }
	Al.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.NameTag < B.NameTag; });
	const float Sa = 0.635f * U, Pitch = 57.f * U, X0 = 14.f * U;
	for (int32 i = 0; i < Al.Num(); ++i)
	{
		const AXGearCCPawn* A = Al[i];
		int32 Hp = -1;
		if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
		const float Y0 = 36.7f * U + Pitch * float(i);
		const int32 Ri = FMath::Clamp(int32(A->RoleIdx), 0, RoleCount() - 1);
		H3PartBack(TEXT("H3_ally_row"), X0, Y0, Sa);   // 🔴 v5: 暗い板 → 機体の地 → 枠の絵（受けの線）→ 機首の側。枠の絵は下で描く
		// 🔴 tune7: 受けの中 = デフォルメの画（在れば・ビット 1）/ v5 の印を受けに当てはめる（xgear.CCHud3Fit 1）/ 前の置き方
		const bool bFitA = XGearCCCfg::Hud3Fit() != 0;
		const float* SkA = XGearCCHudPartsGen::H3_AR_Sock;
		const float Mx = X0 + (bFitA ? SkA[0] : 66.f) * Sa, My = Y0 + (bFitA ? SkA[1] : 65.f) * Sa, Mr = SkA[2] * Sa;
		const TCHAR* ChbA = H3ChibiId(Ri, 1);
		const TCHAR* C5bA = nullptr; const TCHAR* C5fA = nullptr;
		const bool b5A = H3Chibi5(Ri, 1, C5bA, C5fA);
		const float AlA = A->bDead ? 0.55f : 1.f, BrA = A->bDead ? 0.55f : 1.f;
		if (b5A) { H3Chibi5At(C5bA, Mx, My, Mr, AlA, BrA); }
		H3PartFrame(TEXT("H3_ally_row"), X0, Y0, Sa, 1.f, false, A->bDead ? 0.50f : 1.f);   // 倒れている行 = 枠の色だけ暗く
		if (b5A) { H3Chibi5At(C5fA, Mx, My, Mr, AlA, BrA); ++GH3ChibiN[0]; }
		else if (ChbA) { H3ChibiAt(ChbA, Mx, My, Mr - 1.2f * Sa, A->bDead ? 0.50f : 1.f, A->bDead ? 0.60f : 1.f); ++GH3ChibiN[0]; }   // 受けの線の内側の縁まで（線は絵の縁の上）
		else if (H3MarkFit(A->Team, Mine, Ri, Mx, My, (Mr - 3.f * Sa) * 0.92f, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }
		else if (H3Mark(HudMarkPart(A->Team, Mine, Ri), Mx, My, 40.f * U, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }
		else if (HasPart(RoleEmblem(Ri))) { LIcon(Mx, My, 30.f * U, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.40f : 1.15f, 0.f, false, A->bDead ? 0.7f : 1.f, 0.5f); }
		const float Nx = X0 + 128.f * Sa, Nx1 = X0 + 342.f * Sa;
		H3Text(Canvas, Nx, Y0 + 53.f * Sa, A->NameTag, A->bDead ? FLinearColor(0.60f, 0.62f, 0.68f, 1.f) : H3Ice, 17.f * U, 0);
		const float By = Y0 + 79.f * Sa, Bh = 5.f * U, Sl = 4.f * U;
		H3Bar(Canvas, Nx - 4.f * U, By, Nx1 - Nx, Bh, Sl, FLinearColor(0.f, 0.f, 0.02f, 0.55f));
		if (A->bDead) { if (HasPart(TEXT("H3_destroyed_glyph"))) { const float Gs = 34.f * U; LTex(Nx1 - Gs * 0.8f, Y0 + 50.f * Sa - Gs * 0.5f, Gs * 110.f / 104.f, Gs, TEXT("H3_destroyed_glyph"), FLinearColor(1.f, 1.f, 1.f, 0.9f)); } }
		else
		{
			const float K = Hp >= 0 ? FMath::Clamp(float(Hp) / FMath::Max(1.f, A->MaxHP), 0.f, 1.f) : 0.f;
			H3Bar(Canvas, Nx - 4.f * U, By, (Nx1 - Nx) * K, Bh, Sl, K > 0.25f ? FLinearColor(0.30f, 0.95f, 0.78f, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f));
		}
	}
}

int32 AXGearCCHUD::DrawH3Feed(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// キルログ = 味方の列の下（8 秒以内・5 行まで = 前と同じ決まり）。1 行 = 枠 killlog_row + 倒した側の印と名前 + 撃破の印 destroyed_glyph + 倒された側の印と名前
	const float H = Canvas->ClipY, U = H / 900.f, Now = G->Now();
	const int32 Mine = Me->Team;
	TArray<const FXGearCCKillRow*> Rows;
	for (int32 i = G->KillFeed.Num() - 1; i >= 0 && Rows.Num() < 5; --i) { if (Now - G->KillFeed[i].Time <= 8.f) { Rows.Add(&G->KillFeed[i]); } }
	if (Rows.Num() == 0) { return 0; }
	auto RoleOf = [this](const FString& Nm) -> int32
	{
		if (Nm.IsEmpty()) { return -1; }
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->NameTag == Nm) { return int32(It->RoleIdx); } }
		return -1;
	};
	int32 NAl = 0;
	{
		const AXGearCCTeamState* TsF = AXGearCCTeamState::Get(GetWorld(), Mine);
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(TsF && TsF->Decoys.Contains(*It)) && It->MaxHP > 0.f) { ++NAl; } }   // 味方の列と同じ数え方
	}
	GXGearCCHudP2N[2] += Rows.Num();
	const float Sk = 0.64f * U, Pitch = 36.f * U, Cy0 = (91.f + 57.f * float(NAl)) * U, X0 = 10.f * U;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	for (int32 r = 0; r < Rows.Num(); ++r)
	{
		const FXGearCCKillRow& K = *Rows[r];
		const float Cy = Cy0 + Pitch * float(r);
		H3Part(TEXT("H3_killlog_row"), X0, Cy - 54.5f * Sk, Sk);
		if (K.Killer == Me->NameTag) { LTile(Canvas, X0 + 27.f * Sk, Cy - 15.f * U, 336.f * Sk, 30.f * U, FLinearColor(CM.R, CM.G, CM.B, 0.16f)); }
		else if (K.Victim == Me->NameTag) { LTile(Canvas, X0 + 27.f * Sk, Cy - 15.f * U, 336.f * Sk, 30.f * U, FLinearColor(Hot.R, Hot.G, Hot.B, 0.16f)); }
		auto Emb = [&](float Xc, int32 Ro, int32 Tm, float Al1)
		{
			// 🔴 tune7: デフォルメの画（在れば・ビット 4）+ そのチームの色の小さなひし形の枠
			const TCHAR* C5bK = nullptr; const TCHAR* C5fK = nullptr;
			if (Tm >= 0 && Ro >= 0 && H3Chibi5(Ro, 4, C5bK, C5fK))
			{
				// 🔴 v5: 地 → そのチームの色のひし形の枠の線 → 機首の側（線の上の層）
				const FLinearColor Ck5 = XGearCCCfg::TeamColor(Tm, Mine); const float ThK5 = FMath::Max(1.5f, 1.6f * U), R5 = 12.f * U;
				H3Chibi5At(C5bK, Xc, Cy, R5, Al1); GlyphDiamond(Xc, Cy, R5, FLinearColor(Ck5.R, Ck5.G, Ck5.B, Al1), ThK5); H3Chibi5At(C5fK, Xc, Cy, R5, Al1, 1.f, true);
				++GH3ChibiN[2]; return;
			}
			const TCHAR* ChbK = (Tm >= 0 && Ro >= 0) ? H3ChibiId(Ro, 4) : nullptr;
			if (ChbK) { const FLinearColor Ck = XGearCCCfg::TeamColor(Tm, Mine); const float ThK = FMath::Max(1.5f, 1.6f * U); H3ChibiAt(ChbK, Xc, Cy, 12.f * U, Al1); GlyphDiamond(Xc, Cy, 12.f * U + ThK * 0.5f, FLinearColor(Ck.R, Ck.G, Ck.B, Al1), ThK); ++GH3ChibiN[2]; return; }   // 枠の線の内側の縁 = 画の縁
			if (Tm >= 0 && Ro >= 0 && H3Mark(HudMarkPart(Tm, Mine, Ro), Xc, Cy, 22.f * U, Al1)) { ++GXGearCCHudP2N[1]; return; }
			const FLinearColor C = Tm >= 0 ? XGearCCCfg::TeamColor(Tm, Mine) : FLinearColor(0.85f, 0.87f, 0.92f, 1.f);
			GlyphDiamond(Xc, Cy, 8.f * U, FLinearColor(C.R, C.G, C.B, Al1), 2.f);
		};
		float X = X0 + 40.f * U;
		Emb(X, RoleOf(K.Killer), int32(K.KillerTeam), 1.f);
		X += 18.f * U;
		X += H3Text(Canvas, X, Cy, K.Killer.IsEmpty() ? FString(TEXT("—")) : K.Killer, H3Ice, 15.f * U, 0);
		X = FMath::Max(X + 22.f * U, X0 + 145.f * U);
		if (HasPart(TEXT("H3_destroyed_glyph"))) { const float Gs = 34.f * U; LTex(X - Gs * 0.53f, Cy - Gs * 0.5f, Gs * 110.f / 104.f, Gs, TEXT("H3_destroyed_glyph")); }
		else { LLine2(X - 5.f * U, Cy - 5.f * U, X + 5.f * U, Cy + 5.f * U, Amber, 2.f); LLine2(X + 5.f * U, Cy - 5.f * U, X - 5.f * U, Cy + 5.f * U, Amber, 2.f); }
		X += 40.f * U;
		Emb(X, RoleOf(K.Victim), int32(K.VictimTeam), 0.90f);
		X += 18.f * U;
		H3Text(Canvas, X, Cy, K.Victim, FLinearColor(H3Ice.R, H3Ice.G, H3Ice.B, 0.92f), 15.f * U, 0);
	}
	return Rows.Num();
}

// 🔴 tune9 段 1（Ric 2026-12-13 08:05）: 新しい走行（型 1）の仮のブーストの計器（飛行・突進の間だけ）。置き場の案 2 つ = Ric が画で決める
static int32 GXGearCCBoostGaugePos = 2, GXGearCCBoostGaugeShow = 0;
static FAutoConsoleVariableRef CVarXGearCCBoostGaugePos(TEXT("xgear.CCBoostGaugePos"), GXGearCCBoostGaugePos, TEXT("CC tune9 仮のブーストの計器（型 1 の飛行・突進の間だけ）の置き場: 1 = 照準の右の弧 / 2 = スキルの列の上の棒（既定）/ 0 = 出さない"));
static FAutoConsoleVariableRef CVarXGearCCBoostGaugeShow(TEXT("xgear.CCBoostGaugeShow"), GXGearCCBoostGaugeShow, TEXT("CC tune9 仮のブーストの計器: 1 = 型 1 なら地上でも出す（置き場の画を撮る時だけ・既定 0）"), ECVF_Cheat);   // 🔴 監査 s1 L6

void AXGearCCHUD::DrawH3Self(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// 左下: 自分のパネル = 枠 player_panel + 大きなひし形の印（v5・自分のロール）+ HP の棒 + エナジーシールドの棒だけ（ターボの棒は無い・EN は右の丸）。
	//   棒 = bar_track の上に中身をゲームが描く。🔴 エナジーシールドは今は値が無い = 0 のまま出す（docs/100・新しく配る値は足していない）。倒れている間 = 暗くして残す（復帰待ちの画）
	const float H = Canvas->ClipY, W = Canvas->ClipX, U = H / 900.f, Rt = GetWorld()->GetTimeSeconds(), Dt = GetWorld()->GetDeltaSeconds();
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	const bool bDead = Me->bDead;
	if (!bDead) { LookRespawnTot = 0.f; LookDeadT = -1.f; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); }
	if (XGearCCCfg::Hud4Live()) { DrawH4Panel(Me, G); }   // 🔴 HUD4: 自分のパネル（下のブーストの計器は共通）
	else
	{
	const float Al1 = bDead ? 0.50f : 1.f;
	const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
	const float Sp = 1.05f * U, X0 = -1.f * U, Y0 = 691.f * U;
	// 🔴 tune7（Ric 2026-12-11 17:21）: 新しい形（xgear.CCHud3Panel 1）= ひし形の受けを左へ寄せた絵（T_CC_H3_player_panel2）を 3 つに割り、真ん中だけ伸ばして、
	//   板の右の線を「Q のスキルの枠の左の端 − 枠どうしのすき間」まで伸ばす（角の切り欠き = 左右の端は伸ばさない）。空いた分 HP と SHIELD の棒を伸ばす。0 = 前の形
	const float* Frm = XGearCCHudPartsGen::H3_PP_Frame;
	const bool bWide = XGearCCCfg::Hud3Panel() != 0 && XGearCCHudPartsGen::H3_PP2_N > 0 && HasPart(TEXT("H3_player_panel2"));
	const bool bFitS = XGearCCCfg::Hud3Fit() != 0;
	float PanelW = 395.f * Sp;
	// 🔴 v5: 受けの中心と、デフォルメの機体の 2 層（枠の絵の前に地・後に機首の側を描くので、枠を描く前に決める）
	const float* SkE = bWide ? XGearCCHudPartsGen::H3_PP2_Sock : XGearCCHudPartsGen::H3_PP_Sock;
	const float MxE = X0 + ((bWide || bFitS) ? SkE[0] : 107.f) * Sp, MyE = Y0 + ((bWide || bFitS) ? SkE[1] : 95.f) * Sp, MrE = SkE[2] * Sp;
	const TCHAR* C5bS = nullptr; const TCHAR* C5fS = nullptr;
	const bool b5S = H3Chibi5(Ri, 2, C5bS, C5fS);
	const float AlS = bDead ? 0.55f : 1.f, BrS = bDead ? 0.55f : 1.f;
	if (bWide)
	{
		const bool bAlt5 = G && (G->Rule5t & 1) != 0;
		const float Xq = LookSkillX0 > 0.f ? LookSkillX0 : (bAlt5 ? W * 0.331f : W * 0.340f) - H * 0.040f;        // スキルの列が前のフレームに置いた所（まだ無い = 同じ式）
		const float Gq = LookSkillGap > 0.f ? LookSkillGap : W * (bAlt5 ? 0.058f : 0.078f) - H * 0.080f;
		const float XrLine = FMath::Max(X0 + Frm[2] * Sp, Xq - Gq);   // 伸ばすだけ（狭い画面で縮めない）
		PanelW = (XrLine - X0) + (395.f - Frm[2]) * Sp;
		const float Ba = XGearCCCfg::Hud3Back();
		if (Ba > 0.01f && HasPart(TEXT("H3_player_panel_back"))) { LTex3(X0, Y0, PanelW, 194.f * Sp, TEXT("H3_player_panel_back"), 190.f, 65.f, FLinearColor(1.f, 1.f, 1.f, Ba)); }
		if (b5S) { H3Chibi5At(C5bS, MxE, MyE, MrE, AlS, BrS); }
		LTex3(X0, Y0, PanelW, 194.f * Sp, H3RedId(TEXT("H3_player_panel2")), 190.f, 65.f, FLinearColor(Al1, Al1, Al1, 1.f));   // 倒れている間 = 枠の色だけ暗く（暗い板はそのまま）
	}
	else { H3PartBack(TEXT("H3_player_panel"), X0, Y0, Sp); if (b5S) { H3Chibi5At(C5bS, MxE, MyE, MrE, AlS, BrS); } H3PartFrame(TEXT("H3_player_panel"), X0, Y0, Sp, 1.f, false, Al1); }
	const float XrLine = X0 + PanelW - (395.f - Frm[2]) * Sp;
	LookPanelRightPx = XrLine;
	const float* SkS = bWide ? XGearCCHudPartsGen::H3_PP2_Sock : XGearCCHudPartsGen::H3_PP_Sock;
	const float Mx = X0 + ((bWide || bFitS) ? SkS[0] : 107.f) * Sp, My = Y0 + ((bWide || bFitS) ? SkS[1] : 95.f) * Sp, Mr = SkS[2] * Sp;
	const TCHAR* ChbS = H3ChibiId(Ri, 2);
	if (b5S) { H3Chibi5At(C5fS, Mx, My, Mr, AlS, BrS); ++GH3ChibiN[1]; }   // 🔴 v5: 機首の側 = 枠の絵の後
	else if (ChbS) { H3ChibiAt(ChbS, Mx, My, Mr - 1.5f * Sp, bDead ? 0.50f : 1.f, bDead ? 0.60f : 1.f); ++GH3ChibiN[1]; }   // 🔴 tune7: デフォルメの画（在れば・ビット 2）= 受けの枠の内側に頂点が付く
	else if (H3MarkFit(Mine, Mine, Ri, Mx, My, (Mr - 3.f * Sp) * 0.92f, bDead ? 0.45f : 1.f)) { ++GXGearCCHudP2N[0]; }
	else if (H3Mark(HudMarkPart(Mine, Mine, Ri), Mx, My, 84.f * U, bDead ? 0.45f : 1.f)) { ++GXGearCCHudP2N[0]; }
	else if (HasPart(RoleEmblem(Ri))) { LIcon(Mx, My, 70.f * U, RoleEmblem(Ri), CM, 0.30f, bDead ? 0.5f : 1.2f); }
	const float K = bDead ? 0.f : FMath::Clamp(Me->HP / FMath::Max(1.f, Me->MaxHP), 0.f, 1.f);
	LookHpGhost = (K >= LookHpGhost) ? K : FMath::Max(K, LookHpGhost - Dt * 0.6f);
	// 棒: 新しい形 = 受けの右の頂点の少し右から、板の右の線の手前まで（太さは前のまま = 長さだけ伸ばす・棒の受け bar_track も 3 つに割って伸ばす）
	const float Lx = bWide ? Mx + Mr + 22.f * Sp : X0 + 172.f * Sp, Rx = bWide ? XrLine - 16.f * Sp : X0 + 352.f * Sp, St = bWide ? (180.f * Sp / 294.f) : (Rx - Lx) / 294.f;
	if (bWide) { const float Xd = Mx + Mr + 10.f * Sp; LLine(Canvas, Xd, Y0 + (Frm[1] + 26.f) * Sp, Xd, Y0 + (Frm[3] - 26.f) * Sp, FLinearColor(0.80f, 0.90f, 1.f, 0.34f * Al1), FMath::Max(1.f, 1.2f * U)); }   // 受けと棒の間の細い仕切り（完成の画）
	const FLinearColor Lab = bDead ? FLinearColor(0.55f, 0.60f, 0.68f, 1.f) : H3Sub, Num = bDead ? FLinearColor(0.62f, 0.66f, 0.74f, 1.f) : (K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f));
	auto Row = [&](float Yt, float Yb, const TCHAR* Label, const FString& S1, const FString& S2, float Kf, float Kg, const FLinearColor& Fc)
	{
		H3Text(Canvas, Lx + 6.f * U, Yt, Label, Lab, 17.f * U, 0);
		const float W2 = S2.IsEmpty() ? 0.f : H3TextW(Canvas, S2, 16.f * U);
		if (!S2.IsEmpty()) { H3Text(Canvas, Rx, Yt + 1.f * U, S2, FLinearColor(Lab.R, Lab.G, Lab.B, 0.95f), 16.f * U, 2); }
		H3Text(Canvas, Rx - W2, Yt - 1.f * U, S1, Num, 21.f * U, 2);
		const float Tx = Lx - 22.f * St, Ty = Yb - 28.f * St, Tw = (Rx - Lx) + 43.f * St;   // 棒の受けの絵 337 × 55 = 中身の溝 27〜303（前の形: Rx − Lx = 294 × St → 幅 337 × St = 前と同じ）
		if (bWide) { LTex3(Tx, Ty, Tw, 55.f * St, TEXT("H3_bar_track"), 48.f, 48.f, FLinearColor(Al1, Al1, Al1, 1.f)); }
		else { LTex(Tx, Ty, 337.f * St, 55.f * St, TEXT("H3_bar_track"), FLinearColor(Al1, Al1, Al1, 1.f)); }
		const float Fx = Tx + 27.f * St, Fw = bWide ? Tw - 61.f * St : 276.f * St, Fy = Ty + 22.f * St, Fh = 13.f * St, Sl = 7.6f * St;
		if (Kg > Kf) { H3Bar(Canvas, Fx, Fy, Fw * Kg, Fh, Sl, FLinearColor(1.f, 1.f, 1.f, 0.30f)); }
		H3Bar(Canvas, Fx, Fy, Fw * Kf, Fh, Sl, Fc);
	};
	const FLinearColor HpC = K > 0.5f ? FLinearColor(0.30f, 0.95f, 0.62f, 0.96f) : (K > 0.25f ? FLinearColor(1.f, 0.78f, 0.28f, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f));
	Row(Y0 + 62.f * Sp, Y0 + 84.f * Sp, TEXT("HP"), FString::Printf(TEXT("%d"), bDead ? 0 : FMath::CeilToInt(Me->HP)), FString::Printf(TEXT(" / %d"), FMath::RoundToInt(Me->MaxHP)), K, LookHpGhost, HpC);
	const float Ks = 0.f;   // エナジーシールド = 今は値が無い（docs/100 = 実装の前）= 0 のまま出す
	Row(Y0 + 112.f * Sp, Y0 + 134.f * Sp, TEXT("SHIELD"), FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Ks * 100.f)), FString(), Ks, 0.f, FLinearColor(0.35f, 0.80f, 1.f, 0.96f));
	if (!bDead && K < 0.25f)
	{
		// 体力の少ない知らせ = 画面の上下の縁の光（前と同じ）
		const float Pu = 0.35f + 0.30f * (0.5f + 0.5f * FMath::Sin(Rt * 12.57f));
		LTile(Canvas, 0.f, H * 0.992f, W, H * 0.008f, FLinearColor(1.f, 0.30f, 0.25f, Pu));
		LTile(Canvas, 0.f, 0.f, W, H * 0.006f, FLinearColor(1.f, 0.30f, 0.25f, Pu * 0.8f));
	}
	}   // 🔴 HUD4: ここまで HUD3 の自分のパネル
	// 🔴 tune9 段 1（Ric 2026-12-13 08:05・docs/78 §5z-34 末尾）: 新しい走行（型 1）の仮のブーストの計器 = 飛行・突進の間だけ（地上の Space は残量を使わない = 出さない）。
	//    置き場 = xgear.CCBoostGaugePos（1 = 照準の右の弧 / 2 = スキルの列の上の棒）。HUD3 の部品と色（電光の青・Space の間 = 芯の色・点火できない = 灰）。照準と左下のパネルにかぶらない
	{
		static float GBtA = 0.f, GBtHold = 0.f;
		const UXGearCCMovement* Mb = Me->Move;
		const bool bKind1 = Mb && Mb->MoveKind == 1 && Mb->HasBoost() && GXGearCCBoostGaugePos != 0;
		const bool bOnB = bKind1 && !bDead && (Mb->bFlying || Mb->DashT > 0.f || GXGearCCBoostGaugeShow != 0);
		if (bOnB) { GBtHold = 0.6f; GBtA = FMath::Min(1.f, GBtA + Dt / 0.15f); }
		else if (GBtHold > 0.f && bKind1) { GBtHold -= Dt; }
		else { GBtHold = 0.f; GBtA = FMath::Max(0.f, GBtA - Dt / 0.35f); }
		if (GBtA > 0.001f && Mb && bKind1)
		{
			const float Ae = bOnB ? (1.f - FMath::Square(1.f - GBtA)) : (GBtA * GBtA);   // 出る = 減速・消える = 加速
			const float Km = FMath::Clamp(Mb->BoostMeter, 0.f, 1.f);
			const bool bLowB = Mb->BoostMeter < Mb->BoostMinStart || Mb->bBoostLock;
			const FLinearColor FillB = bLowB ? FLinearColor(0.55f, 0.58f, 0.64f, 0.92f * Ae) : (Mb->bBoosting ? FLinearColor(0.65f, 1.f, 1.f, 0.98f * Ae) : FLinearColor(0.28f, 0.63f, 0.99f, 0.95f * Ae));
			if (GXGearCCBoostGaugePos == 1)
			{
				// 案 1 = 照準の右の弧: 中心 = 画面の中心（照準）・半径 = 高さ × 0.085（照準 v5 の 0.175 倍 = 幅 1600 で約 45 px の外）・右の −35°〜+35°・6 つに区切って下から満ちる
				const float Cx = W * 0.5f, Cy = H * 0.5f, R = H * 0.085f, Th = FMath::Max(2.5f, 4.5f * U);   // 🔴 tune9 段 1: 3.2 → 4.5 px（細い線の継ぎ目で縞に見えた）
				const float A0 = FMath::DegreesToRadians(35.f), Seg = FMath::DegreesToRadians(70.f) / 6.f, Gp = FMath::DegreesToRadians(2.f);
				auto ArcSeg = [&](float From, float To, const FLinearColor& Cl, float Tk)
				{
					for (int32 q = 0; q < 16; ++q) { const float B0 = From + (To - From) * float(q) / 16.f, B1 = From + (To - From) * float(q + 1) / 16.f; LLine(Canvas, Cx + FMath::Cos(B0) * R, Cy + FMath::Sin(B0) * R, Cx + FMath::Cos(B1) * R, Cy + FMath::Sin(B1) * R, Cl, Tk); }
				};
				for (int32 Sg = 0; Sg < 6; ++Sg)
				{
					const float Sa = A0 - float(Sg) * Seg, Sb = Sa - Seg + Gp;   // 画面の y は下向き = +35° が下 → 下から上へ満ちる
					const float Fk = FMath::Clamp(Km * 6.f - float(Sg), 0.f, 1.f);
					ArcSeg(Sa, Sb, FLinearColor(0.f, 0.f, 0.02f, 0.60f * Ae), Th + 3.f);
					if (Fk > 0.f) { ArcSeg(Sa, Sa - (Seg - Gp) * Fk, FillB, Th); }
				}
				GlyphBoost(Cx + R * FMath::Cos(A0) + 10.f * U, Cy + R * FMath::Sin(A0) + 8.f * U, H * 0.0065f, FLinearColor(0.80f, 0.90f, 1.f, Ae), 1.6f);
				if (GXGearCCHudAuditBad & 16) { LTile(Canvas, Cx + R * FMath::Cos(A0) - 14.f * U, Cy - R * FMath::Sin(A0) - 14.f * U, R * (1.f - FMath::Cos(A0)) + 34.f * U, 2.f * R * FMath::Sin(A0) + 28.f * U, FLinearColor(1.f, 0.22f, 0.18f, 0.40f * Ae)); }   // 🔴 監査 s1b U-1 の陰性対照（はみ出し）
			}
			else
			{
				// 案 2 = スキルの列の上の棒: 左 = スキルの列の左の端・幅 = 列の幅・列の上（棒の受け H3_bar_track + 斜めの棒 = HP と同じ作り・6 つに区切る線）
				const bool bAlt5b = G && (G->Rule5t & 1) != 0;
				const float Sk = H * 0.080f, Pitch = W * (bAlt5b ? 0.058f : 0.078f), Ys = H * 0.855f;
				const float Xb0 = (LookSkillX0 > 0.f) ? LookSkillX0 : ((bAlt5b ? W * 0.331f : W * 0.340f) - Sk * 0.5f);
				const float Wb = float(bAlt5b ? 3 : 2) * Pitch + Sk;
				const float Stb = 0.55f * U, Ty = Ys - 12.f * U - 55.f * Stb, Tx = Xb0, Tw = Wb;
				const FLinearColor Tr(Ae, Ae, Ae, Ae);
				if (GH4Live) { const float Sg = (13.f * Stb) / 28.f; H4Part3(TEXT("boost_gauge"), XGearCCHudPartsGen::H4I_boost_gauge, Tx + 27.f * Stb - 16.f * Sg, Ty + 22.f * Stb - 15.f * Sg, (Tw - 61.f * Stb) + 32.f * Sg, 59.f * Sg, 70.f, 70.f, Ae); }   /* 🔴 HUD4d: v3 の端の形 = 69 画素まで */   // 🔴 HUD4: 溝 = 中身の箱
					else if (HasPart(TEXT("H3_bar_track"))) { LTex3(Tx, Ty, Tw, 55.f * Stb, TEXT("H3_bar_track"), 48.f, 48.f, Tr); }
				else { LTile(Canvas, Tx, Ty + 18.f * Stb, Tw, 21.f * Stb, FLinearColor(0.f, 0.f, 0.02f, 0.55f * Ae)); }
				const float Fx = Tx + 27.f * Stb, Fw = Tw - 61.f * Stb, Fy = Ty + 22.f * Stb, Fh = 13.f * Stb, Sl = 7.6f * Stb;
				if (GH4Live && GXGearCCH4CapClip != 0)
				{
					// 🔴 HUD4e: 中身・区切り・始められる所の印を枠（boost_gauge）の内の形で切る（制圧の棒と同じ作り = 前は左右の節の上まで出た）
					const float Sg2 = (13.f * Stb) / 28.f;
					const FH4Hex Hx(Tx + 27.f * Stb - 16.f * Sg2, Ty + 22.f * Stb - 15.f * Sg2, (Tw - 61.f * Stb) + 32.f * Sg2, XGearCCHudPartsGen::H4W[XGearCCHudPartsGen::H4I_boost_gauge], Sg2, XGearCCHudPartsGen::H4_BOOST_Hex, 1.5f * H / 1080.f);
					const int32 R0 = Hx.Row0(), R1 = Hx.Row1();
					const float SpL = Hx.SpanL(), SpW = Hx.SpanR() - Hx.SpanL(), Hr = FMath::Max(1.f, float(R1 - R0)), Sh = 0.5f * Hr * 7.6f / 13.f, Tk = FMath::Max(1.f, 2.f * U);
					for (int32 y = R0; y < R1 && Km > 0.002f; ++y) { float L, R; Hx.Span(float(y) + 0.5f, L, R); H4RowAA(Canvas, L, FMath::Min(R, SpL + SpW * Km), y, FillB); }
					// 区切り 5 本 = 帯の高さいっぱいの斜めの線（前と同じ傾き 7.6 / 13）を行ごとに枠の内で切って描く（🔴 直し 2: 上下 1 px 短い線は細い帯で点に見えた）
					for (int32 Sg = 1; Sg < 6; ++Sg)
					{
						const float Xs = SpL + SpW * float(Sg) / 6.f;
						for (int32 y = R0; y < R1; ++y) { const float Xc = Xs + Sh * (1.f - 2.f * (float(y - R0) + 0.5f) / Hr); float L, R; Hx.Span(float(y) + 0.5f, L, R); H4RowAA(Canvas, FMath::Max(L, Xc - Tk * 0.5f), FMath::Min(R, Xc + Tk * 0.5f), y, FLinearColor(0.f, 0.f, 0.02f, 0.85f * Ae)); }
					}
					const float Xm = SpL + SpW * Mb->BoostMinStart;
					LLine(Canvas, Xm, float(R0), Xm, float(R1), FLinearColor(1.f, 1.f, 1.f, 0.7f * Ae), 1.5f);
				}
				else
				{
				H3Bar(Canvas, Fx, Fy, Fw * Km, Fh, Sl, FillB);
				for (int32 Sg = 1; Sg < 6; ++Sg) { const float Xs = Fx + Fw * float(Sg) / 6.f; LLine(Canvas, Xs + Sl * 0.5f, Fy - 1.f, Xs - Sl * 0.5f, Fy + Fh + 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.85f * Ae), FMath::Max(1.f, 2.f * U)); }
				const float Xm = Fx + Fw * Mb->BoostMinStart;
				LLine(Canvas, Xm, Fy - 3.f * U, Xm, Fy + Fh + 3.f * U, FLinearColor(1.f, 1.f, 1.f, 0.7f * Ae), 1.5f);
				}
				H3Text(Canvas, Fx, Ty + 4.f * U, TEXT("BOOST"), FLinearColor(H3Sub.R, H3Sub.G, H3Sub.B, Ae), 15.f * U, 0);
				H3Text(Canvas, Fx + Fw, Ty + 4.f * U, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Km * 100.f)), FLinearColor(1.f, 1.f, 1.f, Ae), 15.f * U, 2);
				if (GXGearCCHudAuditBad & 16) { LTile(Canvas, Tx - 10.f * U, Ty - 22.f * U, Tw + 20.f * U, 55.f * Stb + 32.f * U, FLinearColor(1.f, 0.22f, 0.18f, 0.40f * Ae)); }   // 🔴 監査 s1b U-1 の陰性対照（はみ出し）
			}
		}
	}
}

void AXGearCCHUD::DrawH3Respawn(AXGearCCPawn* Me, const AXGearCCGameState* G, float RemR)
{
	// 復帰待ち = 円のゲージ: 輪の軌道 respawn_ring_track の上に自チームの色の輪（上から時計回り）・輪の中に残り秒の大きな数字と「RESPAWN」・輪の上に respawn_socket + 自分のロールの印。
	//   輪の満ち = 1 − 残り ÷ 倒された時の残り（手元で覚える = 新しく配る値は無い）。xgear.CCHud3Ring 1 = 残りの分だけ光る
	const float H = Canvas->ClipY, W = Canvas->ClipX, U = H / 900.f, Cx = W * 0.5f, Cy = 447.f * U, Rr = 128.f * U;
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	const float Rem = FMath::Max(0.f, RemR);
	if (Rem > LookRespawnTot) { LookRespawnTot = Rem; }
	const bool bKnown = LookRespawnTot > 0.1f;   // 倒された最初のフレーム = 復帰の時刻がまだ届いていない（残りが負）= 数字と輪を出さない
	const float K0 = bKnown ? FMath::Clamp(1.f - Rem / LookRespawnTot, 0.f, 1.f) : 0.f, Frac = !bKnown ? 0.f : (XGearCCCfg::Hud3Ring() == 1 ? 1.f - K0 : K0);
	{
		// 🔴 批評（明るい床の上で数字と輪が沈む）: 暗い下敷き = 輪の内側の暗い円 + 輪の下の暗い縁。濃さは枠の下の暗い板の口（xgear.CCHud3Back）に比例（0 = 敷かない）
		const float Ba = XGearCCCfg::Hud3Back();
		if (Ba > 0.01f)
		{
			H3Disc(Canvas, Cx, Cy, Rr - 2.f * U, FLinearColor(0.f, 0.01f, 0.04f, Ba * 0.62f));
			H3Arc(Cx, Cy, Rr, 1.f, FLinearColor(0.f, 0.f, 0.02f, Ba * 0.80f), 13.f * U);
		}
	}
	{
		const float Sr = Rr / 119.f, Tw = 283.f * Sr, Th = 284.f * Sr;
			if (XGearCCCfg::Hud4Live())
			{
				// 🔴 HUD4: 復帰の輪 = respawn_ring（二重の輪 + 角だけのひし形の台・輪の中心と半径 = 生成物の測り）+ すりガラス
				using namespace XGearCCHudPartsGen;
				const float S4 = Rr / FMath::Max(1.f, H4_RR_Ring[2]);
				const float Rx = Cx - H4_RR_Ring[0] * S4, Ry = Cy - H4_RR_Ring[1] * S4, Rw = H4W[H4I_respawn_ring] * S4, Rh = H4H[H4I_respawn_ring] * S4;
				H4Glass(TEXT("respawn_ring"), H4I_respawn_ring, Rx, Ry, Rw, Rh, 1.f, -1.f, -1.f, false, true);
				H4Lines(TEXT("respawn_ring_ring"), H4I_respawn_ring_ring, Rx, Ry, Rw, Rh, FLinearColor::White, -1.f, -1.f, false, true);
				// 台（角だけのひし形 + 小さな三角）= 倒した敵のチームの色（白 15 % 混ぜ = ロゴと同じ数）・相手が居ない（落下など）= 白
				const bool bKs = LookKillerRole >= 0 && LookKillerTeam >= 0 && LookKillerTeam != Mine;
				const FLinearColor Ksc = bKs ? Lift(XGearCCCfg::Hud4TeamColor(LookKillerTeam, Mine), 0.15f) : FLinearColor::White;
				H4Lines(TEXT("respawn_ring_sock"), H4I_respawn_ring_sock, Rx, Ry, Rw, Rh, Ksc, -1.f, -1.f, false, true);
			}
			else { LTex(Cx - 141.f * Sr, Cy - 141.f * Sr, Tw, Th, TEXT("H3_respawn_ring_track")); }
	}
	H3Arc(Cx, Cy, Rr, Frac, FLinearColor(CM.R, CM.G, CM.B, 0.22f), 11.f * U);
	H3Arc(Cx, Cy, Rr, Frac, FLinearColor(Lift(CM, 0.15f).R, Lift(CM, 0.15f).G, Lift(CM, 0.15f).B, 0.98f), 5.f * U);
	H3Arc(Cx, Cy, Rr, Frac, FLinearColor(1.f, 1.f, 1.f, 0.80f), 1.6f * U);
	{
		// 🔴 tune8（監査 tune7 軽い 7）: 輪を 0.5 秒より長く描いていなかった = 別の倒れ（生きている間ずっと HUD3 が描かれず、控えを消す枝を通らなかった時）= 控えを消す。口の枝の外 = 口を途中で切り替えても消えない
		// 🔴 tune8（監査 tune8 軽い 5）: 別の倒れの見分け = 自機の復帰の時刻（NetSkill.RespawnAt = 持ち主だけに届く計器・残り秒の計算が前から読んでいる欄）が変わった時。前の形（輪を 0.5 秒 描かなかったら消す）は、同じ倒れの中で輪が隠れた時（Esc の画面など）にも控えを消し、残りの復帰待ちの間 印が出なかった
		const float RaK = Me->NetSkill.RespawnAt;
		if (FMath::Abs(RaK - LookRingDrawT) > 0.25f)
		{
			// RI1 段 4（監査 2 巡目 気づき 5）: 待ちの間に砂時計で復帰が早まった = 同じ倒れ（HUD4 の道の bSameWait と同じ・口 16 の時だけ）
			const bool bSameWait3 = G && (G->RuleRi & 16) != 0 && LookDeadT >= 0.f && LookRingDrawT > 0.f && RaK > 0.f && RaK < LookRingDrawT;
			if (!bSameWait3) { LookDeadT = -1.f; }
			LookRingDrawT = RaK;
		}
	}
	if (XGearCCCfg::Hud3Killer() != 0)
	{
		// 🔴 tune7（Ric 2026-12-11 17:30「自機アイコンではなく撃破された敵機体の新アイコンにすること」「表示をもう少し上にする（被らない）」）:
		//   自分を倒した敵のロールの印（敵チームの色の v5 の印）を、輪の上に離して出す。倒した相手が居ない（落下など）・味方 = 出さない。
		//   出どころ = キルログと同じ GameState の KillFeed（新しく配る値は無い）。倒された時刻にいちばん近い「倒されたのが自分の名前」の行を、倒されてから 1.5 秒の間だけ探して控える
		//   = 行が 1 フレーム遅れて届いても拾う・復帰待ちが行の寿命より長くても消えない・後から来た同じ名前の行に替わらない（分身が割れても行は出ない = 規則の Kill の中だけ）
		const float NowK = G->Now();
		if (LookDeadT < 0.f) { LookDeadT = NowK; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); }
		if (NowK - LookDeadT <= 1.5f)
		{
			for (int32 i = G->KillFeed.Num() - 1; i >= 0; --i)
			{
				const FXGearCCKillRow& Kr = G->KillFeed[i];
				const float Dk = FMath::Abs(Kr.Time - LookDeadT);
				if (Kr.Victim == Me->NameTag && Dk <= 1.5f && Dk < LookKillerDt) { LookKillerDt = Dk; LookKillerName = Kr.Killer; LookKillerTeam = Kr.Killer.IsEmpty() ? -1 : int32(Kr.KillerTeam); LookKillerRole = -1; }
			}
			if (LookKillerRole < 0 && LookKillerTeam >= 0 && LookKillerTeam != Mine)
			{
				for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->NameTag == LookKillerName && int32(It->Team) == LookKillerTeam) { LookKillerRole = int32(It->RoleIdx); break; } }
			}
		}
			if (LookKillerRole >= 0 && LookKillerTeam >= 0 && LookKillerTeam != Mine && XGearCCCfg::Hud4Live())
			{
				// 🔴 HUD4（Ric 2026-12-14 02:02）: 復帰の輪の印 = 自分を倒した敵のロールの logo_team/（その敵のチームの色）を、輪の上のひし形の台の中へ
				using namespace XGearCCHudPartsGen;
				const float S4 = Rr / FMath::Max(1.f, H4_RR_Ring[2]);
				const float Sx = Cx + (H4_RR_Sock[0][0] - H4_RR_Ring[0]) * S4, Sy4 = Cy + (H4_RR_Sock[0][1] - H4_RR_Ring[1]) * S4;
				H4Img(H4LogoTeamNm(LookKillerRole, XGearCCCfg::TeamIsBlue(LookKillerTeam, Mine)), Sx, Sy4, H4_RR_Sock[0][2] * 2.f * 0.86f * S4, 1.f, true);
				++GH3KillerN; ++GH4N[2];
			}
			else if (LookKillerRole >= 0 && LookKillerTeam >= 0 && LookKillerTeam != Mine)
			{
				const float* SkR = XGearCCHudPartsGen::H3_RS_Sock;
			const float Ss = 0.85f * U, Sy = Cy - Rr - (SkR[2] + 14.f) * Ss - 8.f * U;   // 受けの下の頂点（にじみ込み）が、輪の外の縁から 8 U 離れる
			// 🔴 tune8（Ric 2026-12-12 00:34「青のディフェンダーに倒されたのであれば青枠のディフェンダーが真ん中中央に映る、が正です。やっぱり新アイコンではなくデフォルメアイコンにしてよいです。」）:
			//   口 2（既定）= 枠 = 倒した敵のチームの色（キルログと同じ道 = TeamIsBlue(倒した敵, 自分)）・中身 = 倒した敵のデフォルメの機体（今の版）。描く順 = 暗い板 → 地 → 枠 → 機首の側。口 1 = tune7（自チームの色の枠 + v5 のひし形の印）
			const bool bK2 = XGearCCCfg::Hud3Killer() >= 2;
			const bool bKeepRed = GH3Red;
			if (bK2) { GH3Red = !XGearCCCfg::TeamIsBlue(LookKillerTeam, Mine); }
			const TCHAR* K5b = nullptr; const TCHAR* K5f = nullptr;
			const bool bK5 = bK2 && H3Chibi5(LookKillerRole, 15, K5b, K5f);
			H3PartBack(TEXT("H3_respawn_socket"), Cx - SkR[0] * Ss, Sy - SkR[1] * Ss, Ss, 1.f, true);
			if (bK5) { H3Chibi5At(K5b, Cx, Sy, SkR[2] * Ss, 1.f, 1.f, true); }
			H3PartFrame(TEXT("H3_respawn_socket"), Cx - SkR[0] * Ss, Sy - SkR[1] * Ss, Ss, 1.f, true);
			GH3Red = bKeepRed;
			if (bK5) { H3Chibi5At(K5f, Cx, Sy, SkR[2] * Ss, 1.f, 1.f, true); ++GH3KillerChibiN; }
			else if (!H3MarkFit(LookKillerTeam, Mine, LookKillerRole, Cx, Sy, (SkR[2] - 3.f) * Ss * 0.92f, 1.f, true)) { H3Mark(HudMarkPart(LookKillerTeam, Mine, LookKillerRole), Cx, Sy, 58.f * U, 1.f, true); }
			++GH3KillerN;
		}
	}
	else
	{
		const float Ss = 0.85f * U, Sy = Cy - Rr;
		H3Part(TEXT("H3_respawn_socket"), Cx - 70.7f * Ss, Sy - 69.2f * Ss, Ss, 1.f, true);
		const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
		if (!H3Mark(HudMarkPart(Mine, Mine, Ri), Cx, Sy, 58.f * U, 1.f, true) && HasPart(RoleEmblem(Ri))) { LIcon(Cx, Sy, 44.f * U, RoleEmblem(Ri), CM, 0.30f, 1.2f, 0.f, true); }
	}
	{
		FBigNum Bn;
		if (bKnown) { H3Text(Canvas, Cx, Cy - 22.f * U, FString::Printf(TEXT("%d"), FMath::Max(0, FMath::CeilToInt(Rem))), FLinearColor::White, 104.f * U, 1); }
	}
	LLine(Canvas, Cx - 72.f * U, Cy + 40.f * U, Cx + 72.f * U, Cy + 40.f * U, FLinearColor(0.80f, 0.90f, 1.f, 0.55f), 1.5f);
	H3Text(Canvas, Cx, Cy + 62.f * U, TEXT("RESPAWN"), H3Ice, 21.f * U, 1);
}

// ═════════════════════════════════════════════════════════════════════
// 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.16・assets/ui/core_conquest/hud4/README.txt）
//   配置・情報・見やすさ = HUD3 のまま（置く所の基準 = HUD3 の数・U = 画面の高さ ÷ 900）。見え = HUD4 の部品（白い線・すりガラス・ロールのロゴ・ストアの品の絵）。
//   部品の大きさ = 見本（hud4_store_icons_v5_mock = 1672 × 941）の中の倍率（tools/look/beta/hud4/scripts/h4_fit.py で測った）を U に直した数。
//   口: xgear.CCHud4 0 = HUD3 / xgear.CCHud4Blur 1 = 板ごと・2 = 1 枚（post buffer）・0 = ぼかさない / xgear.CCHudMock 1 = 見本の数と名前（比べの画）
// ═════════════════════════════════════════════════════════════════════
void AXGearCCHUD::DrawH4Top(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	FTopLayer TlResp(GH4RespTop ? &HudListTop : nullptr);   // 🔴 HUD4 段 C: リスポーン待ちの間は上の層（暗い板の上）
	FDimScope DsResp(GH4RespTop ? GH4RespDim : 0.f);
	FKeepDim KdResp(GH4RespTop ? &HudListTop : nullptr, 1.f - 0.14f * GH4RespK);   // 🔴 段 C: 残す HUD = 0.86
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, U = H / 900.f, Cx = W * 0.5f, Rt = GetWorld()->GetTimeSeconds();
	const bool bMock = XGearCCCfg::HudMock() != 0;
	const int32 Mine = Me->Team, Theirs = 1 - Me->Team;
	const FLinearColor CM = XGearCCCfg::Hud4TeamColor(Mine, Mine), CT = XGearCCCfg::Hud4TeamColor(Theirs, Mine);
	const bool bMineBlue = XGearCCCfg::TeamIsBlue(Mine, Mine);
	const float Rem = bMock ? 84.f : ((G->MatchStartTime >= 0.f) ? G->Remaining() : G->MatchLengthSec);
	const bool bEndg = !bMock && G->Phase == EXGearCCPhase::Endgame, bOver = !bMock && G->Phase == EXGearCCPhase::Overtime;
	// ① 得点の紋（絵 864 × 167・左 = 青の筋・右 = 赤の筋 = 自チームが赤なら鏡 = 自チームはいつも左 = docs/100 §7.1）。
	//    1 画素 = 0.46 U = 時計（真ん中の台形）・得点（左右の翼）・下の ▼ が HUD3 の時計・得点・コアの印の上に来る大きさ
	{
		// 🔴 5 つ割り（shot_a1 = 線 386 U で HUD3 の得点の板 578 U より狭い）: 左右の半分（432 画素ずつ）を、翼の真ん中（絵の x 140〜235 = 上下の辺が水平な所）だけ伸ばす
		const float S = 0.46f * U, Y0 = -4.f * U, Hd = H4H[H4I_score_emblem_L] * S;
		const float HalfW = 432.f * S + (578.f * U - 838.f * S) * 0.5f;   // 半分の箱の幅 = 伸ばした分を左右に半分ずつ（線の幅 578 U = HUD3 の得点の板の線）
		const float CapOut = 140.f, CapIn = 432.f - 235.f;
		if (bMineBlue) { H4Part3(TEXT("score_emblem_L"), H4I_score_emblem_L, Cx - HalfW, Y0, HalfW, Hd, CapOut, CapIn); H4Part3(TEXT("score_emblem_R"), H4I_score_emblem_R, Cx, Y0, HalfW, Hd, CapIn, CapOut); }
		else { H4Part3(TEXT("score_emblem_ML"), H4I_score_emblem_ML, Cx - HalfW, Y0, HalfW, Hd, CapOut, CapIn); H4Part3(TEXT("score_emblem_MR"), H4I_score_emblem_MR, Cx, Y0, HalfW, Hd, CapIn, CapOut); }   // 自チームが赤 = 鏡の絵（左が赤の筋）
		FBigNum Bn;
		const int32 Sm = bMock ? 24 : FMath::FloorToInt(G->Score(Mine)), St = bMock ? 22 : FMath::FloorToInt(G->Score(Theirs));
		const float Xw = Cx - HalfW + CapOut * S + (HalfW - (CapOut + CapIn) * S) * 0.5f;   // 左の翼の窓の真ん中（伸ばした所の真ん中）
		H4Text(Canvas, Xw, Y0 + 62.f * S, FString::Printf(TEXT("%d"), Sm), Lift(CM, 0.15f), 40.f * U, 1);   // 🔴 見本 = 大きく・チームの色を濃く
		H4Text(Canvas, 2.f * Cx - Xw, Y0 + 62.f * S, FString::Printf(TEXT("%d"), St), Lift(CT, 0.15f), 40.f * U, 1);
		const FLinearColor ClockC = bOver ? Hot : (bEndg ? Amber : FLinearColor::White);
		H4Text(Canvas, Cx, Y0 + 58.f * S, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, 46.f * U, 1);
	}
	// ② コアの印 3 つ（HUD3 と同じ所・大きさ = HUD3 の印の見えの大きさ）。制圧の進み = 周りの弧・争奪 = 琥珀色の脈（HUD3 のまま）
	{
		const float Yc = (XGearCCCfg::Hud4MarkV() != 0 ? 86.f : 78.f) * U;   // 🔴 HUD4b 段 F 直し 3: 細い印は 8 U 下（真ん中の印の上の先が得点板の V の先に接していた）
		auto Mark = [&](float Xc, float Sz, int8 OwnS, int8 Cap, float Pg, bool bContest, bool bSub)
		{
			const float Ym = Yc + (bSub ? GXGearCCH4SubMarkDY * H / 1080.f : 0.f), Ks = bSub ? FMath::Max(0.1f, GXGearCCH4SubMarkK) : 1.f;   // 🔴 HUD4e: サブ拠点 = 0.8 倍・上へ 6 px（1080p）・コアは前のまま
			const bool bB = OwnS >= 0 && XGearCCCfg::TeamIsBlue(OwnS, Mine);
			const int32 Ix = OwnS < 0 ? H4I_coremark_neutral : (bB ? H4I_coremark_blue : H4I_coremark_red);
			const TCHAR* Nm = OwnS < 0 ? TEXT("H4_coremark_neutral") : (bB ? TEXT("H4_coremark_blue") : TEXT("H4_coremark_red"));
			float Rr = Sz * Ks * 0.31f;
			if (XGearCCCfg::Hud4MarkV() != 0)
			{
				// 🔴 HUD4b 段 F3（Ric 2026-12-15・見本 hud4_store_icons_v5_mock）: 細い線のひし形 + 淡い光（外へ 2 重の太い薄い線）+ 中心の小さな塗り・中の暗い塗りは薄く。一辺 = xgear.CCHud4MarkPx（1080p）
				const float Kh = H / 1080.f, R = XGearCCCfg::Hud4MarkPx() * Kh * 0.5f * Ks;
				const FLinearColor Lc = OwnS < 0 ? FLinearColor(0.80f, 0.85f, 0.92f, 1.f) : XGearCCCfg::Hud4TeamColor(OwnS, Mine);
				// 🔴 直し 5: 絵で描く（線の端の細りで角や始まりに切れ目が出ない）= 塗り → 外の光 → 色の線 → 白い芯 → 中の小さなひし形
				const float Bx = R * 2.56f;   // 絵の箱 = ひし形の先から先（200 / 256）
				auto Lay = [&](const TCHAR* Id, const FLinearColor& Tc) { LTex(Xc - Bx * 0.5f, Ym - Bx * 0.5f, Bx, Bx, Id, Tc); };
				const bool bBlueM = OwnS >= 0 && bB;
				const FLinearColor Ll = Lift(Lc, 0.08f), Lw2 = bBlueM ? FLinearColor(0.445f, 0.947f, 0.922f, 1.f) : Lift(Lc, 0.85f);   /* 🔴 直し 6: 青の中 = 見本から測った水色 sRGB (178, 249, 246) */   // 線 = 色を濃く・中 = 青は鮮やかな水色 / 赤と中立は白（見本）
				Lay(TEXT("H4MO_mark_fill"), FLinearColor(0.039f, 0.055f, 0.086f, 0.28f));   // 中の暗い塗り = 薄く
				Lay(TEXT("H4MO_mark_glow"), FLinearColor(Lc.R, Lc.G, Lc.B, 0.70f));            // 外の淡い光
				Lay(TEXT("H4MO_mark_line"), FLinearColor(Ll.R, Ll.G, Ll.B, 1.f));              // 色の線
				Lay(TEXT("H4MO_mark_white"), FLinearColor(0.96f, 0.98f, 1.f, 0.90f));          // 白い芯
				Lay(TEXT("H4MO_mark_core"), FLinearColor(Lw2.R, Lw2.G, Lw2.B, 1.f));            // 中の小さなひし形
				Rr = R * 1.25f;
			}
			else
			{
			const float D = Sz * Ks * 0.87f, Dh = D * H4H[Ix] / FMath::Max(1.f, H4W[Ix]);
			LTex(Xc - D * 0.5f, Ym - Dh * 0.5f, D, Dh, Nm);
			}
			if (bContest) { const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f)); H3Arc(Xc, Ym, Rr, 1.f, FLinearColor(Amber.R, Amber.G, Amber.B, Pu), 2.f * U); }
			else if (Cap >= 0 && OwnS != Cap && Pg > 0.f) { const FLinearColor Cc = XGearCCCfg::Hud4TeamColor(Cap, Mine); H3Arc(Xc, Ym, Rr, Pg, FLinearColor(Cc.R, Cc.G, Cc.B, 0.98f), 2.f * U); }
		};
		const int8 S0 = bMock ? int8(Mine) : G->SubOwner0, C0 = bMock ? int8(Mine) : G->CoreOwner, S1 = bMock ? int8(Theirs) : G->SubOwner1;
		Mark(Cx - 60.f * U, 68.f * U, S0, bMock ? int8(-1) : G->SubCapTeam0, G->SubProgress0, false, true);
		Mark(Cx, 76.f * U, C0, bMock ? int8(-1) : G->CoreCapTeam, G->CoreProgress, bMock ? (GXGearCCH4CapMockC != 0) : G->bCoreContested, false);   // 🔴 HUD4e: 見本の場面の争奪中 = 撮る口
		Mark(Cx + 60.f * U, 68.f * U, S1, bMock ? int8(-1) : G->SubCapTeam1, G->SubProgress1, false, true);
	}
	// ③ コアの制圧の棒 = capture_bar の溝（生成物 H4_CAP_Hole）を HUD3 の中身の箱（左 Cx − 204.75 U・幅 402.5 U・高さの真ん中 118.2 U）に合わせる。縦 = 溝の高さ 12 U
	{
		const float Fx = Cx - 204.75f * U, Fw = 402.5f * U, FyC = 118.2f * U;
		const float Tw = H4W[H4I_capture_bar], Th = H4H[H4I_capture_bar];
		const float Sc = 12.f * U / FMath::Max(1.f, (H4_CAP_Hole[3] - H4_CAP_Hole[1]) * Th);
		const float GxL = H4_CAP_Hole[0] * Tw, GxR = (1.f - H4_CAP_Hole[2]) * Tw;
		const float Hd = Th * Sc, Y0 = FyC - Hd * (H4_CAP_Hole[1] + H4_CAP_Hole[3]) * 0.5f;
		H4Part3(TEXT("capture_bar"), H4I_capture_bar, Fx - GxL * Sc, Y0, Fw + (GxL + GxR) * Sc, Hd, 70.f, 70.f);   /* 🔴 HUD4d: v3 の端の形 = 69 画素まで */
		const int8 OwnC = bMock ? int8(-1) : G->CoreOwner, Cap = bMock ? int8(-1) : G->CoreCapTeam;
		const float Pg = FMath::Clamp(G->CoreProgress, 0.f, 1.f);
		float Km = 0.f, Kt = 0.f;
		if (bMock) { Km = 0.62f; Kt = 0.38f; if (GXGearCCH4CapMockK >= 0.f) { Km = FMath::Clamp(GXGearCCH4CapMockK, 0.f, 1.f); Kt = 1.f - Km; } }   // 🔴 HUD4e: 撮る口
		else if (OwnC == Mine) { Km = 1.f; if (Cap == Theirs) { Kt = Pg; Km = 1.f - Pg; } }
		else if (OwnC == Theirs) { Kt = 1.f; if (Cap == Mine) { Km = Pg; Kt = 1.f - Pg; } }
		else { if (Cap == Mine) { Km = Pg; } else if (Cap == Theirs) { Kt = Pg; } }
		// 🔴 批評役 2 回目（見本 3 枚とも同じ）: 中身 = 下の辺が広い台形・玉の側へ明るくなる色の流れ・白い丸い玉 + 淡い光・棒の下に節つきの短い線 2 本
		const float In = 1.5f * U, Fy = FyC - 6.f * U + In, Fh = 12.f * U - In * 2.f, Fx1 = Fx + In, Fw1 = Fw - In * 2.f, Sl = Fh * 0.9f;
		const bool bCapCont = bMock ? (GXGearCCH4CapMockC != 0) : G->bCoreContested;
		if (GXGearCCH4CapClip == 0)   // 前（xgear.CCH4CapClip 0）= 台形の中身・金の線は棒の外の上下・玉は丸のまま（尖った端と節の上まで出る）
		{
		H4Trap(Canvas, Fx1, Fy, Fw1, Fh, Sl, 1.f, 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.40f));
		const float Xk = Fx1 + Fw1 * Km, Xe = Fx1 + Fw1 * (1.f - Kt);   // 玉 = 自チームの中身の右の端 / 相手の中身の左の端
		if (Km > 0.002f) { H4Trap(Canvas, Fx1, Fy, Fw1 * Km, Fh, Sl, 1.f, Km >= 0.998f ? 1.f : 0.f, FLinearColor(CM.R, CM.G, CM.B, 0.96f)); }
		if (Kt > 0.002f) { H4Trap(Canvas, Xe, Fy, Fw1 * Kt, Fh, Sl, Kt >= 0.998f ? 1.f : 0.f, 1.f, FLinearColor(CT.R, CT.G, CT.B, 0.96f)); }
		{
			// 色の流れ = 玉の側の 8 本の縦の帯（白を 0 → 0.38）。端の傾きの所には掛けない
			const int32 Ng = 8;
			const float Gm = FMath::Min(Fw1 * 0.30f, Fw1 * Km - Sl), Gt = FMath::Min(Fw1 * 0.30f, Fw1 * Kt - Sl);
			for (int32 j = 0; j < Ng; ++j)
			{
				const float A = 0.38f * FMath::Pow((float(j) + 1.f) / float(Ng), 1.5f);   // j = 0 が玉から遠い
				if (Gm > 2.f) { LTile(Canvas, Xk - Gm + Gm * float(j) / float(Ng), Fy, Gm / float(Ng), Fh, FLinearColor(1.f, 1.f, 1.f, A)); }
				if (Gt > 2.f) { LTile(Canvas, Xe + Gt - Gt * float(j + 1) / float(Ng), Fy, Gt / float(Ng), Fh, FLinearColor(1.f, 1.f, 1.f, A)); }
			}
		}
		if (Km > 0.005f && Km < 0.995f)   // 境 = 白い丸い玉（見本 = 直径 ≈ 18 画素 / 941）+ 淡い光 2 重
		{
			H4Dot(Xk, FyC, 14.f * U, FLinearColor(1.f, 1.f, 1.f, 0.08f));
			H4Dot(Xk, FyC, 10.5f * U, FLinearColor(1.f, 1.f, 1.f, 0.18f));
			H4Dot(Xk, FyC, 8.f * U, FLinearColor(1.f, 1.f, 1.f, 0.97f));
		}
		}
		else
		{
			// 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23）: 中身の色の棒・争奪中の金の線・白い玉を、枠の内の形（線の内の縁から 1.5 px〔1080p〕内・尖った端は枠の 45°）で切る。
			//    枠の内の縁 = 生成物 H4_CAP_Hex（絵の画素）を部品の置き方（左右の端 70 画素は伸ばさない）で画面へ写す。1 画素の行で描く（行の端の画素は覆う割合で薄く）
			const FH4Hex Hx(Fx - GxL * Sc, Y0, Fw + (GxL + GxR) * Sc, Tw, Sc, H4_CAP_Hex, 1.5f * H / 1080.f);
			const int32 R0 = Hx.Row0(), R1 = Hx.Row1();
			const float SpL = Hx.SpanL(), SpW = Hx.SpanR() - Hx.SpanL(), ShL = Hx.ShL(), ShR = Hx.ShR();
			const float Xk = SpL + SpW * Km, Xe = SpL + SpW * (1.f - Kt);   // 玉 = 自チームの中身の右の端 / 相手の中身の左の端（中身の 0〜100 % = 左の先〜右の先）
			const FLinearColor Gc(0.f, 0.f, 0.02f, 0.40f), Mc(CM.R, CM.G, CM.B, 0.96f), Tc(CT.R, CT.G, CT.B, 0.96f);
			for (int32 y = R0; y < R1; ++y)
			{
				float L, R;
				Hx.Span(float(y) + 0.5f, L, R);
				H4RowAA(Canvas, L, R, y, Gc);
				if (Km > 0.002f) { H4RowAA(Canvas, L, FMath::Min(R, Xk), y, Mc); }
				if (Kt > 0.002f) { H4RowAA(Canvas, FMath::Max(L, Xe), R, y, Tc); }
			}
			{
				// 色の流れ = 玉の側の 8 本の縦の帯（白を 0 → 0.38）= 肩の内（全部の行が満ちる所）だけ
				const int32 Ng = 8;
				const float Gm = FMath::Min(SpW * 0.30f, Xk - ShL), Gt = FMath::Min(SpW * 0.30f, ShR - Xe), Yb = float(R0), Hb = float(R1 - R0);
				for (int32 j = 0; j < Ng; ++j)
				{
					const float A = 0.38f * FMath::Pow((float(j) + 1.f) / float(Ng), 1.5f);   // j = 0 が玉から遠い
					if (Gm > 2.f && Km > 0.002f) { const float A0 = Xk - Gm + Gm * float(j) / float(Ng), A1 = FMath::Min(A0 + Gm / float(Ng), ShR); if (A1 > A0) { LTile(Canvas, A0, Yb, A1 - A0, Hb, FLinearColor(1.f, 1.f, 1.f, A)); } }
					if (Gt > 2.f && Kt > 0.002f) { const float A1 = Xe + Gt - Gt * float(j) / float(Ng), A0 = FMath::Max(A1 - Gt / float(Ng), ShL); if (A1 > A0) { LTile(Canvas, A0, Yb, A1 - A0, Hb, FLinearColor(1.f, 1.f, 1.f, A)); } }
				}
			}
			if (bCapCont)
			{
				// 争奪中の金の線 = 内の形の上と下の 2 px（1080p）の行（前 = 棒の外の上下 = 尖った端の先まで出た）
				const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f));
				const FLinearColor Ac(Amber.R, Amber.G, Amber.B, Pu);
				const int32 Gn = FMath::Max(1, FMath::RoundToInt(2.f * H / 1080.f));
				for (int32 y = R0; y < R1; ++y)
				{
					if (y >= R0 + Gn && y < R1 - Gn) { continue; }
					float L, R;
					Hx.Span(float(y) + 0.5f, L, R);
					H4RowAA(Canvas, L, R, y, Ac);
				}
			}
			if (Km > 0.005f && Km < 0.995f)
			{
				// 境 = 白い丸い玉 + 淡い光 2 重（大きさは前のまま）を内の形で切る
				auto Dot = [&](float Rr, const FLinearColor& Cd)
				{
					for (int32 y = R0; y < R1; ++y)
					{
						const float Yy = float(y) + 0.5f, Dy = Yy - Hx.Yc;
						if (FMath::Abs(Dy) >= Rr) { continue; }
						const float Hw = FMath::Sqrt(Rr * Rr - Dy * Dy);
						float L, R;
						Hx.Span(Yy, L, R);
						H4RowAA(Canvas, FMath::Max(Xk - Hw, L), FMath::Min(Xk + Hw, R), y, Cd);
					}
				};
				Dot(14.f * U, FLinearColor(1.f, 1.f, 1.f, 0.08f));
				Dot(10.5f * U, FLinearColor(1.f, 1.f, 1.f, 0.18f));
				Dot(8.f * U, FLinearColor(1.f, 1.f, 1.f, 0.97f));
			}
		}
		{
			// 棒の下の節つきの短い線 2 本（見本 = 棒 448 画素の時 左 −20〜+86・右 −81.5〜+21・棒の真ん中の 21 画素下・節 = 内の端）。部品 node_line_short（節 = 左の端）= 左は鏡
			const float K = Fw1 / 448.f, Ly = FyC + 21.f * K, Sn = 106.f * K / 135.f;   // 線の長さ = 絵の線（x 12〜147）を 106 画素へ
			const float Wn = H4W[H4I_node_line_short] * Sn, Hn = H4H[H4I_node_line_short] * Sn;
			const FLinearColor Tn(1.f, 1.f, 1.f, 0.85f);
			H4Lines(TEXT("node_line_short"), H4I_node_line_short, Fx1 - 20.f * K - 16.f * Sn, Ly - 17.5f * Sn, Wn, Hn, Tn, -1.f, -1.f, true, false);
			H4Lines(TEXT("node_line_short"), H4I_node_line_short, Fx1 + Fw1 - 81.5f * K - 12.f * Sn, Ly - 17.5f * Sn, Wn, Hn, Tn, -1.f, -1.f, false, false);
		}
		if (GXGearCCH4CapClip == 0 && bCapCont)   // 🔴 HUD4e: 前の金の線（棒の外の上下）= 口 0 の時だけ
		{
			const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f));
			const FLinearColor Ac(Amber.R, Amber.G, Amber.B, Pu);
			LLine(Canvas, Fx1, Fy - 2.f, Fx1 + Fw1, Fy - 2.f, Ac, 2.f); LLine(Canvas, Fx1, Fy + Fh + 2.f, Fx1 + Fw1, Fy + Fh + 2.f, Ac, 2.f);
		}
		FBigNum Bn;
		H4Text(Canvas, Fx - 16.f * U, FyC, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Km * 100.f)), FLinearColor(0.92f, 0.94f, 0.97f, 1.f), 22.f * U, 2);   // 🔴 批評役 2 回目: 白（見本 3 枚とも）
		H4Text(Canvas, Fx + Fw + 16.f * U, FyC, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Kt * 100.f)), FLinearColor(0.92f, 0.94f, 0.97f, 1.f), 22.f * U, 0);
	}
	// ④ 右上のストア（ガワ）
	KdResp.Apply();   // 🔴 段 C: ここまでの上の得点 = 0.86（ストアは自分で決める = R の画面は 100 %）
	DrawH4Store(Me, G);
	if (Rt < LookH4LogT - 11.f) { LookH4LogT = -99.f; }
	if (Rt - LookH4LogT >= 10.f)
	{
		LookH4LogT = Rt;
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4] HUD4 で描いた（xgear.CCHud4 %d・ぼかし %d〔σ %.1f px〕・白 %.2f・暗 %.2f・照り %.2f・反射 %.2f・字の影 %.2f・見本の場面 %d）: 画面 %.0f × %.0f・自チーム = %s ｜ この 10 秒: 部品の線 %d・板ごとのぼかし %d・倒した敵のロゴ %d・品の絵 %d・撃破の札 %d・名札の札 %d ｜ 前のフレームのすりガラス %d（うち post buffer %d）・Slate のぼかし %d ｜ ブラシの握りの取り直し %d（xgear.CCHudBrushFix %d）"),
		       XGearCCCfg::Hud4(), XGearCCCfg::Hud4Blur(), XGearCCCfg::Hud4BlurPx() * GH4Scale, XGearCCCfg::Hud4White(), XGearCCCfg::Hud4Dark(), XGearCCCfg::Hud4Glint(), XGearCCCfg::Hud4Refl(), XGearCCCfg::Hud4TextShadow(), XGearCCCfg::HudMock(),
		       W, H, bMineBlue ? TEXT("青") : TEXT("赤"), GH4N[0], GH4N[1], GH4N[2], GH4N[3], GH4N[4], GH4N[5], HudW ? HudW->NumH4() : -1, HudW ? HudW->NumH4Post() : -1, HudW ? HudW->NumBlur() : -1,
		       UXGearCCHudWidget::TakeBrushResets(), IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCHudBrushFix")) ? IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCHudBrushFix"))->GetInt() : -1);
		for (int32& N : GH4N) { N = 0; }
	}
}

void AXGearCCHUD::H4StoreInput(AXGearCCPawn* Me)
{
	// 🔴 HUD4 段 B（docs/100 §9.6・§9.7・store_v1 の README）: ストアのガワの入力（手元だけ・購入の仕組みは無い = 残高・シールド・復帰の時間には何も効かない）。
	//   数字キー: 押す = 選ぶ（白い枠・R の画面の外では 10 秒で外れる）/ 0.8 秒 = 輪（自チームの色）→ 枠が 1 回光る（仮）。R = ストアの画面（1 番を選んだ状態）・R / Esc = 閉じる。
	//   画面の間: マウスで指す = 選ぶ・左 0.8 秒 = 自チームの色の輪 → 光る（仮）・右 0.8 秒 = 白い輪 → 予約（弧で左下の口へ）/ 予約中の品か口の品 = 外す。
	//   G 0.8 秒 = 基金の帯（20 秒・区切り 5）・帯の間の G のタップ = 区切り 1 つ（仮・お金は動かない）
	APlayerController* PC = GetOwningPlayerController();
	UWorld* Wd = GetWorld();
	const float Now = Wd ? Wd->GetRealTimeSeconds() : 0.f;
	const float Slow = FMath::Max(0.05f, XGearCCCfg::StoreFlySlow());
	bool bPractice = false;
	if (Wd) { for (TActorIterator<AXGearShell> It(Wd); It; ++It) { bPractice = It->IsPracticeLive(); break; } }
	const TCHAR* Off = nullptr;
	if (!PC) { Off = TEXT("操作の口が無い"); }
	else if (!XGearCCCfg::Hud4Live()) { Off = TEXT("HUD4 でない"); }
	else if (XGearCCCfg::StoreKeysOff()) { Off = TEXT("実キーのリグの間 = 練習の口のキーを試す"); }
	else if (bPractice && XGearCCCfg::StoreKeysPractice() == 0) { Off = TEXT("確認部屋の練習の口 = xgear.CCStoreKeysPractice 0"); }
	else if (XGearCCFlow::IsMenu() || XGearCCFlow::LeaveConfirm()) { Off = TEXT("画面の段・抜ける確かめの間"); }
	if (Off)
	{
		if (bStOpen) { bStOpen = false; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 画面を閉じた（%s）"), Off); }
		for (bool& B : bStKey) { B = false; }
		StHoldKind = 0; StHoldAt = -1; bStHoldDone = false;
		XGearCCCfg::SetStoreOpen(false);
		return;
	}
	// 口 xgear.CCStoreRsvNow（1〜3 = その品の予約を足す / 外す = 右長押しと同じ・確認部屋と撮影で動きを見る）= 値が変わった時に 1 回
	{
		const int32 Rn = XGearCCCfg::StoreRsvNow();
		if (Rn != StRsvNowLast)
		{
			StRsvNowLast = Rn;
			if (Rn >= 1 && Rn <= 3)
			{
				const int32 It = Rn - 1;
				if (StRsv.Contains(It)) { StRsv.Remove(It); ++StLogN[4]; }
				else if (StRsv.Num() < 3) { StRsv.Add(It); StFlyT0 = Now; StFlyItem = It; StFlySlot = StRsv.Num() - 1; ++StLogN[3]; }
				UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 xgear.CCStoreRsvNow %d = %d 番の予約を%s（予約 %d）"), Rn, Rn, StRsv.Contains(It) ? TEXT("足した = 弧で左下の口へ") : TEXT("外した"), StRsv.Num());
			}
		}
	}
	static const FKey K[8] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::R, EKeys::G, EKeys::Escape, EKeys::LeftMouseButton, EKeys::RightMouseButton };
	bool Dn[8], Pr[8], Rl[8];
	for (int32 i = 0; i < 8; ++i)
	{
		Dn[i] = PC->IsInputKeyDown(K[i]);
		Pr[i] = Dn[i] && !bStKey[i];
		Rl[i] = !Dn[i] && bStKey[i];
		if (Pr[i]) { StKeyT[i] = Now; }
		bStKey[i] = Dn[i];
	}
	if (Pr[3]) { bStOpen = !bStOpen; if (bStOpen) { StSel = 0; StSelT = Now; } ++StLogN[0]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] R = 画面を%s"), bStOpen ? TEXT("開いた（1 番を選んだ状態・照準と射撃は止まる・移動はできる）") : TEXT("閉じた")); }
	else if (Pr[5] && bStOpen) { bStOpen = false; XGearCCCfg::SetStoreEscEaten(); ++StLogN[0]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] Esc = 画面を閉じた")); }
	for (int32 k = 0; k < 3; ++k) { if (Pr[k]) { StSel = k; StSelT = Now; ++StLogN[1]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] %d キー = %d 番を選んだ（白い枠）"), k + 1, k + 1); } }
	StHov = -1;
	if (bStOpen)
	{
		float Mx = 0.f, My = 0.f;
		if (PC->GetMousePosition(Mx, My))
		{
			for (int32 k = 0; k < 3; ++k) { const FVector4f& R = StItemR[k]; if (Mx >= R.X && Mx <= R.Z && My >= R.Y && My <= R.W) { StHov = k; } }
			for (int32 k = 0; k < 3; ++k) { const FVector4f& R = StSlotR[k]; if (Mx >= R.X && Mx <= R.Z && My >= R.Y && My <= R.W) { StHov = 10 + k; } }
		}
		if (StHov >= 0 && StHov < 3 && StHov != StSel) { StSel = StHov; StSelT = Now; ++StLogN[1]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] マウスで指した = %d 番を選んだ（白い枠）"), StSel + 1); }
	}
	if (StSel >= 0 && !bStOpen && Now - StSelT > 10.f) { StSel = -1; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 選択が外れた（10 秒）")); }
	// 長押し（同時に 1 つ）: 数字キー（いつでも）・左 / 右（画面の間・指す所）・G
	int32 Kind = 0, At = -1;
	float T0 = 0.f;
	for (int32 k = 0; k < 3; ++k) { if (Dn[k]) { Kind = 1; At = k; T0 = StKeyT[k]; } }
	if (bStOpen && Dn[6] && StHov >= 0 && StHov < 3) { Kind = 2; At = StHov; T0 = StKeyT[6]; }
	if (bStOpen && Dn[7] && StHov >= 0) { Kind = 3; At = StHov; T0 = StKeyT[7]; }
	if (Dn[4]) { Kind = 4; At = -1; T0 = StKeyT[4]; }
	if (Kind != StHoldKind || At != StHoldAt) { bStHoldDone = false; }
	StHoldKind = Kind; StHoldAt = At;
	StHoldT = Kind ? FMath::Max(0.f, Now - T0) : 0.f;
	if (Kind && !bStHoldDone && StHoldT >= 0.8f)
	{
		bStHoldDone = true;
		if (Kind == 1 || Kind == 2) { StFlashT = Now; StFlashAt = At; ++StLogN[2]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] %s 0.8 秒 = %d 番の枠が光った（買った見えの仮・残高は動かない）"), Kind == 1 ? TEXT("数字キーの長押し") : TEXT("左長押し"), At + 1); }
		else if (Kind == 3)
		{
			const int32 Item = (At >= 10) ? (StRsv.IsValidIndex(At - 10) ? StRsv[At - 10] : -1) : At;
			if (Item >= 0 && StRsv.Contains(Item)) { StRsv.Remove(Item); ++StLogN[4]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 右長押し = %d 番の予約を外した（残り %d）"), Item + 1, StRsv.Num()); }
			else if (Item >= 0 && StRsv.Num() < 3) { StRsv.Add(Item); StFlyT0 = Now; StFlyItem = Item; StFlySlot = StRsv.Num() - 1; ++StLogN[3]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 右長押し = %d 番を予約した（#%d・弧で左下の口へ）"), Item + 1, StRsv.Num()); }
		}
		else if (Kind == 4 && !bStFund) { bStFund = true; StFundT0 = Now; StFundN = 0; ++StLogN[5]; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] G 長押し = 基金の帯（20 秒・区切り 5・お金は動かない）")); }
	}
	if (Rl[4] && bStFund && Now - StKeyT[4] < 0.8f && Now - StFundT0 > 0.05f && StFundN < 5) { ++StFundN; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] G のタップ = 区切りを 1 つ埋めた（%d / 5・仮）"), StFundN); }
	if (bStFund && Now - StFundT0 > 20.f) { bStFund = false; UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 基金の帯 = 20 秒で閉じた（%d / 5）"), StFundN); }
	if (StFlyItem >= 0 && Now - StFlyT0 > 0.55f * Slow) { StFlyItem = -1; }
	XGearCCCfg::SetStoreOpen(bStOpen || XGearCCCfg::StoreOpenForce() != 0);
}

// 🔴 PKG1（Ric 2026-12-18・docs/78 §5z-53）: ストアの長押しの輪の先読み。輪の絵（T_CC_H4S_store_hold_ring_track / _fill）は、初めて輪を出した時に読んでいた
//    = 開発の版はその回だけ満ち（材 M_CC_UI_Radial）が写らなかった（同じランの 2 回目からは写る・製品の版は 1 回目から写る = REPORT_pkg1.md §11）。
//    製品の側は直さない（既定 0 = 前の作り）: 1 = 絵を先に読むだけでは初回は直らず、2 = 見えない色で描く先読みは初回が直るが、ほかの HUD の細い線に 32〜35 画素の差が出た。
//    直したのは撮る側 = 見本の場面の台本がストアの場面の前に待ちの項目を 2 つ置く（tools/xgear_cc_hudfreeze.py の WARM_SCENE）。口は測った記録として残す
static int32 GXGearCCH4RadialWarm = 0;
static FAutoConsoleVariableRef CVarXGearCCH4RadialWarm(TEXT("xgear.CCH4RadialWarm"), GXGearCCH4RadialWarm, TEXT("CC PKG1: ストアの長押しの輪の先読み。0 = 前の作り（初めて輪を出した時に読む・既定）/ 1 = 世界の始めに輪の絵 2 つを読むだけ（輪の初回は直らなかった）/ 2 = 読む + 満ちを見えない色で最初の 30 回描く（輪の初回は直るが、ほかの線に 32〜35 画素の差が出た）。どれも既定にしない = 測った記録（REPORT_pkg1.md §11）"));
void AXGearCCHUD::DrawH4Store(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// 右上のストア（docs/100 §8.9・§9・§9.6・§9.7・hud4_items / hud4_store の README）= 残高の板 + 正方形の枠 3 つ（線の箱で等間隔）+ 品の絵（線の箱の中央に一辺の 95 %）+ [キー] と値段（枠の下）。
	//   + 段 B のガワ: 選んだ品 = 白い枠 / 長押しの輪（材で 12 時から時計回り）/ 光る / 予約（濃いすりガラス + RESERVED #n・左下の予約の口・弧の動き）/ 買った後 / 基金の帯 / R の画面（暗い幕・STORE の帯・説明の欄 = 上の層）。
	//   🔴 購入の仕組みはまだ無い = 描くだけ。見えの状態 = 口（xgear.CCStore*）> 見本の場面（xgear.CCHudMock 1 / 2）> ガワの状態（入力）。置き場の数 = 見本 1672 × 941 の画素（Kp）
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, U = H / 900.f, Kp = H / 941.f;
	const float Now = GetWorld()->GetRealTimeSeconds();
	const float Slow = FMath::Max(0.05f, XGearCCCfg::StoreFlySlow());
	const int32 Mock = XGearCCCfg::HudMock();
	const FLinearColor CM = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team);
	{
		static TWeakObjectPtr<UWorld> WarmW; static int32 WarmN = 0;
		if (WarmW.Get() != GetWorld()) { WarmW = GetWorld(); WarmN = 0; }
		if (GXGearCCH4RadialWarm >= 1 && WarmN < 30 && GL)   // 描く一覧が無い回は数えない（監査 pkg1b 問い d）
		{
			++WarmN;
			if (WarmN == 1)
			{
				UTexture2D* Wt = UXGearCCHudWidget::PartTex(FName(TEXT("H4S_store_hold_ring_track")));
				UTexture2D* Wf = UXGearCCHudWidget::PartTex(FName(TEXT("H4S_store_hold_ring_fill")));
				UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 長押しの輪の先読み（xgear.CCH4RadialWarm %d）: 輪の絵 2 つを読んだ（枠 %s・満ち %s）%s"), GXGearCCH4RadialWarm, Wt ? TEXT("在る") : TEXT("🔴 無い"), Wf ? TEXT("在る") : TEXT("🔴 無い"),
				       GXGearCCH4RadialWarm >= 2 ? TEXT("・満ちを見えない色で 30 回描く") : TEXT("・描かない"));
			}
			if (GXGearCCH4RadialWarm >= 2) { H4Radial(TEXT("H4S_store_hold_ring_fill"), 80.f * Kp, 80.f * Kp, 54.f * Kp, 0.6f, FLinearColor(1.f, 1.f, 1.f, 0.f)); }
		}
	}
	if (GetWorld()->GetRealTimeSeconds() > 1.0f) { XGearCCHudRadialEnsure(TEXT("世界の始めから 1 秒の後")); }   // 🔴 HUD4i: 開発の版だけ（製品の版は何もしない）
	if (G && Me && (G->RuleRi & 16) != 0) { DrawH4StoreRdm(Me, G); return; }   // 🔴 RI1 段 4・ビルド 3: 口の 16 = 財布・購入・ポーチの道（下の予約のガワは通らない）
	H4StoreInput(Me);
	int32 Bal = 0, Rate = 0, Sel = StSel, Bought = 0, FundN = bStFund ? StFundN : -1, HoldKind = StHoldKind, HoldAt = StHoldAt;
	float HoldK = (StHoldKind >= 1 && StHoldKind <= 3 && !bStHoldDone) ? FMath::Clamp(StHoldT / 0.8f, 0.f, 1.f) : 0.f;
	float FundLeft = bStFund ? FMath::Max(0.f, 20.f - (Now - StFundT0)) : 0.f;
	bool bOpen = bStOpen;
	TArray<int32> Rsv = StRsv;
	if (Mock == 1 || Mock >= 3) { Bal = 650; Rate = 50; Sel = 1; }   // 3・4 = リスポーン待ちの見本の場面（ストアは 1 と同じ）
	if (Mock == 2) { Bal = 950; Rate = 50; Sel = 1; Rsv.Reset(); Rsv.Add(0); bOpen = true; HoldKind = 2; HoldAt = 1; HoldK = 0.6f; }   // 見本 hud4_store_rmode_mock（R の画面・1 番 = RESERVED #1・2 番を左長押し 60 %）
	if (XGearCCCfg::StoreBal() >= 0) { Bal = XGearCCCfg::StoreBal(); }
	if (XGearCCCfg::StoreRate() > 0) { Rate = XGearCCCfg::StoreRate(); }
	if (XGearCCCfg::StoreBought() >= 0) { Bought = XGearCCCfg::StoreBought(); }
	{
		const FString Rs = XGearCCCfg::StoreRsv();
		if (!Rs.IsEmpty()) { Rsv.Reset(); for (const TCHAR Ch : Rs) { const int32 V = int32(Ch) - int32(TEXT('1')); if (V >= 0 && V <= 2 && !Rsv.Contains(V) && Rsv.Num() < 3) { Rsv.Add(V); } } }
	}
	if (XGearCCCfg::StoreFund() >= 0) { FundN = FMath::Min(XGearCCCfg::StoreFund(), 5); FundLeft = 14.f; }
	if (XGearCCCfg::StoreSel() >= 0) { Sel = FMath::Min(XGearCCCfg::StoreSel(), 2); }
	if (XGearCCCfg::StoreOpenForce() != 0) { bOpen = true; }
	if (XGearCCCfg::StoreHold() >= 0.f) { HoldKind = XGearCCCfg::StoreHoldKind(); HoldAt = FMath::Max(Sel, 0); HoldK = FMath::Clamp(XGearCCCfg::StoreHold(), 0.f, 1.f); }
	if (bOpen && Sel < 0) { Sel = 0; }
	FKeepDim KdStore((GH4RespTop && !bOpen) ? &HudListTop : nullptr, 1.f - 0.14f * GH4RespK);   // 🔴 段 C: リスポーン待ちの間の閉じたストア = 0.86（開いた R の画面は 100 %）
	const bool bShowRsv = bOpen || Rsv.Num() > 0;   // 予約の口 = R の画面の間・予約が 1 つでも在る間
	FXGearCCHudList* const PrevGL = GL;
	const float PrevDim = GH4Dim;
	if (bOpen && GL)
	{
		// R の画面 = 上の層（HUD の字より上）: 画面全体に #03050A を 60 %（見本 hud4_store_rmode_mock）→ その上にストア・説明の欄・予約の口・STORE の帯
		GL = &HudListStore;   // 🔴 HUD4 段 C: 3 段目（リスポーン待ちの「倒されました」・数より上）
		GH4Dim = 1.f - (1.f - GH4Dim) * (1.f - 0.6f);   // 🔴 段 C: 重ねて合成（リスポーン待ちの板 0.62 の上 = 0.85）   // すりガラス（post buffer）の板は写した試合の画を読む = 幕の暗さを板の暗さに足す
		FXGearCCHudPlate Dk; Dk.Pos = FVector2f(0.f, 0.f); Dk.Size = FVector2f(W, H); Dk.Style = 0; Dk.Tint = FLinearColor(0.0009f, 0.0015f, 0.0030f, 0.60f);
		GL->Plates.Add(Dk);
		if (Me && Me->bDead && Mock == 0)   // 🔴 段 C 批評役 2 回目: 倒れて待っている間 = 帯の題（STORE）だけ（絵の上 70 / 120）+ 注記は字（移動・照準の文は待ちの間に合わない）
		{
			FXGearCCHudPlate Pt; Pt.Pos = FVector2f(W * 0.5f - 260.f * Kp, 281.5f * Kp); Pt.Size = FVector2f(520.f * Kp, 35.f * Kp); Pt.Style = 2; Pt.Tex = FName(TEXT("H4S_store_store_banner")); Pt.Tint = FLinearColor::White; Pt.Uv = FVector4f(0.f, 0.f, 1.f, 70.f / 120.f);
			if (GL) { GL->Plates.Add(Pt); }
			H4Text(Canvas, W * 0.5f, 331.f * Kp, TEXT("リスポーンまで買い物と予約ができる ・ R / Esc で閉じる"), FLinearColor(0.78f, 0.81f, 0.87f, 1.f), 16.f * Kp, 1);
		}
		else
		{
			LTex(W * 0.5f - 260.f * Kp, 281.5f * Kp, 520.f * Kp, 60.f * Kp, TEXT("H4S_store_store_banner"));   // 焼き込みの字 1040 × 120（2 倍）= 見本の y 289〜340
		}
	}
	static const int32 Price[3] = { 300, 800, 1200 };
	static const TCHAR* ItemId[3] = { TEXT("H4I_condenser"), TEXT("H4I_mega_condenser"), TEXT("H4I_respawn_hourglass") };
	static const TCHAR* InfoId[3] = { TEXT("H4S_store_info_condenser"), TEXT("H4S_store_info_mega_condenser"), TEXT("H4S_store_info_respawn_hourglass") };
	const float Ks = XGearCCCfg::Hud4StoreK();   // 🔴 HUD4b 段 F2（Ric 2026-12-15）: 右上の角（右の余白・残高の板の線の上 18 U）を止めて縮める
	const float Si = 0.94f * U * Ks, Pitch = 129.f * U * Ks, Mr = 24.f * U, Ly0 = 18.f * U + 83.f * U * Ks;
	const float LbX0 = 12.5f, LbY0 = 14.5f, LbX1 = 133.5f, LbY1 = 134.5f;   // item_slot の線の箱（絵の画素・穴の測り + 線の太さの半分）
	const float Lw = (LbX1 - LbX0) * Si, Lh = (LbY1 - LbY0) * Si;
	// 予約の口（store_reserve_slot 88 × 92・線の箱 x 11.5〜79・y 10.5〜79.5）= 見本の線 x 56〜121 / 140〜205 / 224〜289・y 632〜（絵の 0.963 倍）
	const float Ss = 0.963f * Kp;
	auto SlotX0 = [&](int32 i) { return (44.9f + 84.f * float(i)) * Kp; };
	const float SlotY0 = 621.9f * Kp;
	const float FlyT = Now - StFlyT0;
	const bool bFly = StFlyItem >= 0 && FlyT >= 0.f && FlyT < 0.55f * Slow;   // 入力（右長押し・口 xgear.CCStoreRsvNow）で起きる動き = 見本の場面でも描く
	const float Sig = XGearCCCfg::Hud4BlurPx() * GH4Scale;
	for (int32 k = 0; k < 3; ++k)
	{
		const float Lx1 = W - Mr - float(2 - k) * Pitch, Lx0 = Lx1 - Lw;
		const float X = Lx0 - LbX0 * Si, Y = Ly0 - LbY0 * Si;
		StItemR[k] = FVector4f(Lx0, Ly0, Lx0 + Lw, Ly0 + Lh);
		XGearCCCfg::SetStoreRect(k, StItemR[k]);
		const bool bCan = Bal >= Price[k], bBought = (Bought & (1 << k)) != 0, bFlyK = bFly && StFlyItem == k;
		const int32 Ri = Rsv.Find(k);
		H4Part(bBought ? TEXT("item_slot_bought") : TEXT("item_slot"), bBought ? H4I_item_slot_bought : H4I_item_slot, X, Y, Si);
		const float Icx = Lx0 + Lw * 0.5f, Icy = Ly0 + Lh * 0.5f, Is = Lw * 0.95f;
		// 品の絵（買えない = 暗く・買った後 = 35 %・飛んでいる間 = 抜けた後の淡い影 25 %）
		const bool bDimK = !bBought && !bCan && !bFlyK;
		H4Img(FName(ItemId[k]), Icx, Icy, Is, bFlyK ? 0.25f : (bDimK ? 0.45f : 1.f), false, bDimK ? 0.55f : 1.f);   // 🔴 批評役 B 2 回目: 買えない = 透けるほど薄く（下見）   // 🔴 批評役 B 1 回目: 買えない = 0.30（下見）・買った後 = 暗くしない（チェックの印だけ）
		++GH4N[3];
		if (bBought) { H4Lines(TEXT("item_slot_bought"), H4I_item_slot_bought, X, Y, H4W[H4I_item_slot_bought] * Si, H4H[H4I_item_slot_bought] * Si, FLinearColor::White, -1.f, -1.f, false, false); }   // 🔴 批評役 B 2 回目: チェックの箱は絵の上（下見）
		if (Ri != INDEX_NONE && !bFlyK)
		{
			// 予約中 = 後ろのぼかし（品の絵ごと = Slate のぼかしは先に描いた物を読む）+ 濃いすりガラス（#0A0E16 72 %）+ RESERVED の印 + 予約の順 #n（UE）
			if (XGearCCCfg::Hud4Blur() >= 1 && Sig > 0.f)
			{
				if (XGearCCCfg::Hud4BlurBand() != 0)   // 🔴 HUD4b 段 F4: 形の内の横の帯 3 本（形の外へ出さない）
				{
					for (int32 b = 0; b < 3; ++b)
					{
						const float* Bd = H4MBand[H4I_item_slot][b];
						if (Bd[2] <= Bd[0] + 1.f || Bd[3] <= Bd[1] + 1.f) { continue; }
						FXGearCCHudPlate Pb; Pb.Pos = FVector2f(X + Bd[0] * Si, Y + Bd[1] * Si); Pb.Size = FVector2f((Bd[2] - Bd[0]) * Si, (Bd[3] - Bd[1]) * Si); Pb.Style = 8; Pb.Chamfer = 0.f; Pb.Fill = Sig * 0.35f;
						if (GL && Pb.Size.X > 2.f && Pb.Size.Y > 2.f) { GL->Plates.Add(Pb); ++GH4N[1]; }
					}
				}
				else
				{
				const float* Mb = H4MB[H4I_item_slot];
				const float Ch = H4MC[H4I_item_slot] * Si, In = Ch * 0.30f;
				FXGearCCHudPlate Pb; Pb.Pos = FVector2f(X + Mb[0] * Si + In, Y + Mb[1] * Si + In); Pb.Size = FVector2f((Mb[2] - Mb[0]) * Si - In * 2.f, (Mb[3] - Mb[1]) * Si - In * 2.f);
				Pb.Style = 8; Pb.Chamfer = Ch * 0.70f; Pb.Fill = Sig * 0.35f;   // 🔴 部品の下見（store_shell_check）= 品の形が暗く見える程度の軽いぼかし（1.5 倍では形が消えた）
				if (GL && Pb.Size.X > 2.f && Pb.Size.Y > 2.f) { GL->Plates.Add(Pb); ++GH4N[1]; }
				}
			}
			LTex(X, Y, H4W[H4I_item_slot] * Si, H4H[H4I_item_slot] * Si, TEXT("H4S_item_slot_reserved_glass"));
			H4Lines(TEXT("item_slot"), H4I_item_slot, X, Y, H4W[H4I_item_slot] * Si, H4H[H4I_item_slot] * Si, FLinearColor::White, -1.f, -1.f, false, false);   // 🔴 批評役 B 1 回目: 線と節はガラスの上（下見）
			LTex(Lx0, Ly0, Lw, Lh, TEXT("H4S_store_reserved_stamp"));
			H4Text(Canvas, Icx, Ly0 + Lh * 0.70f, FString::Printf(TEXT("#%d"), Ri + 1), FLinearColor(0.70f, 0.75f, 0.84f, 1.f), 10.f * U * Ks, 1, Ks);   // 🔴 批評役 B 2 回目: 控えめ   // 小さく細い字（下見）
		}
		if (k == Sel) { LTex(X, Y, H4W[H4I_item_slot] * Si, H4H[H4I_item_slot] * Si, TEXT("H4S_item_slot_select_white")); }
		const float Ft = Now - StFlashT;
		if (StFlashAt == k && Ft >= 0.f && Ft < 0.35f)
		{
			// 光る（仮）= 白い枠をもう 1 枚・絵を明るく少し大きく（出は速く・消えは 0.35 秒の ease-in）
			const float A = FMath::Square(1.f - Ft / 0.35f);
			LTex(X, Y, H4W[H4I_item_slot] * Si, H4H[H4I_item_slot] * Si, TEXT("H4S_item_slot_select_white"), FLinearColor(1.f, 1.f, 1.f, A));
			H4Img(FName(ItemId[k]), Icx, Icy, Is * (1.f + 0.06f * A), 0.6f * A, false, 1.6f);
		}
		FBigNum Bn;
		H4Text(Canvas, Icx, Ly0 + Lh + 17.f * U * Ks, FString::Printf(TEXT("[%d] %s"), k + 1, *H4Num(Price[k])), (bCan && !bBought) ? FLinearColor::White : FLinearColor(0.80f, 0.84f, 0.90f, 1.f), 17.f * U * Ks, 1, Ks);   // 🔴 HUD4b 段 F 直し 3: 買えない灰を明るく（明るい空の上で読めない）   // 🔴 批評役 B 2 回目: 買えない・買った後 = 暗い灰
		// 長押しの輪（線の箱の 68 % / 60 % の所・絵 108 × 108 の 2 倍 = 半径 22・太さ 5）: 左 / 数字キー = 自チームの色・右 = 白。満ちは材で 12 時から時計回り
		if (HoldK > 0.001f && HoldAt == k && HoldKind >= 1 && HoldKind <= 3)
		{
			const float Rx = Lx0 + Lw * 0.68f, Ry = Ly0 + Lh * 0.60f, Rs = 54.f * Kp * Ks;
			LTex(Rx - Rs * 0.5f, Ry - Rs * 0.5f, Rs, Rs, TEXT("H4S_store_hold_ring_track"));
			H4Radial(TEXT("H4S_store_hold_ring_fill"), Rx, Ry, Rs, HoldK, (HoldKind == 3) ? FLinearColor(1.f, 1.f, 1.f, 1.f) : FLinearColor(CM.R, CM.G, CM.B, 1.f));
			H4Text(Canvas, Rx + Rs * 0.5f + 3.f * Kp * Ks, Ry, TEXT("0.8s"), FLinearColor(0.86f, 0.90f, 0.96f, 0.92f), 13.f * U * Ks, 0, Ks);
		}
	}
	// 残高の板 = 線の箱の右端を 3 つ目の枠の線の箱の右端にそろえる（README）
	{
		const float Sc = 0.93f * U * Ks, Xc0 = (W - Mr) - 360.f * Sc, Yc0 = 18.f * U - 13.f * Sc;
		H4Part(TEXT("currency_plate"), H4I_currency_plate, Xc0, Yc0, Sc);
		FBigNum Bn;
		H4Text(Canvas, Xc0 + 92.f * Sc, Yc0 + 46.f * Sc, FString::Printf(TEXT("%s HSH"), *H4Num(Bal)), FLinearColor::White, 24.f * U * Ks, 0, Ks);
		if (Rate > 0) { H4Text(Canvas, Xc0 + 340.f * Sc, Yc0 + 46.f * Sc, FString::Printf(TEXT("+%d/s"), Rate), H3Sub, 15.f * U * Ks, 2, Ks); }
	}
	// 説明の欄（R の画面の間 = 選んだ品・字は焼き込み）= 枠 store_info_panel（すりガラスの部品・2 倍の絵の 0.5）= 見本の板の形 x 1244〜1646・y 262〜543
	if (bOpen && Sel >= 0)
	{
		const float Ki = XGearCCCfg::Hud4StoreInfoK();   // 🔴 HUD4b 段 F2: 欄の大きさ（既定 1 = 前 = 焼き込みの字が読める）
		const float Sp = 0.5f * Kp * Ki, Px = W - 5.f * Kp - 886.f * Sp, Py = (Ly0 + Lh + 17.f * U * Ks) + (242.f * Kp - (101.f * U + 120.f * 0.94f * U + 17.f * U));   // 置き場 = 縮めた枠の値段の字の下（字の真ん中から欄の上の端までの間は前と同じ）・右の端は前の W − 5 Kp
		H4Part(TEXT("store_info_panel"), H4I_store_info_panel, Px, Py, Sp);
		LTex(Px, Py, 886.f * Sp, 644.f * Sp, InfoId[Sel]);
		FBigNum Bn;
		H4Text(Canvas, Px + 810.f * Sp, Py + 98.f * Sp, FString::Printf(TEXT("%s HSH"), *H4Num(Price[Sel])), FLinearColor::White, 21.f * U * Ki, 2, FMath::Min(1.f, Ki));   // layout.json の price = 欄の右端から 18・上から 18・NUMB 22（1 倍）
	}
	// 予約の口 = 左下・体力の枠の上（3 つ・空の口は不透明度 0.4）+ 見出し（焼き込み 600 × 44 の 2 倍）。口の番号は UE
	if (bShowRsv)
	{
		LTex(50.f * Kp, 603.f * Kp, 300.f * Kp, 22.f * Kp, TEXT("H4S_store_reserve_label"));
		for (int32 i = 0; i < 3; ++i)
		{
			const float X0 = SlotX0(i);
			StSlotR[i] = FVector4f(X0 + 11.5f * Ss, SlotY0 + 10.5f * Ss, X0 + 79.f * Ss, SlotY0 + 79.5f * Ss);
			XGearCCCfg::SetStoreRect(10 + i, StSlotR[i]);
			const bool bHas = Rsv.IsValidIndex(i) && !(bFly && StFlySlot == i);
			LTex(X0, SlotY0, 88.f * Ss, 92.f * Ss, TEXT("H4S_store_reserve_slot"), FLinearColor(1.f, 1.f, 1.f, bHas ? 1.f : 0.4f));
			FBigNum Bn;
			H4Text(Canvas, X0 + 11.5f * Ss - 6.f * Kp, SlotY0 + 10.5f * Ss + 2.f * Kp, FString::Printf(TEXT("%d"), i + 1), FLinearColor(0.70f, 0.75f, 0.84f, bHas ? 1.f : 0.5f), 9.f * U, 2);   // 🔴 批評役 B 2 回目: 小さく灰   // 🔴 批評役 B 1 回目: 枠の左上の外（下見・見本）
			const float Cx = X0 + 45.25f * Ss, Cy = SlotY0 + 45.f * Ss;
			if (bHas) { H4Img(FName(ItemId[Rsv[i]]), Cx, Cy, 64.f * Ss, 1.f, false, 0.85f); }   // 🔴 批評役 B 2 回目: 少し抑える
			if (HoldK > 0.001f && HoldKind == 3 && HoldAt == 10 + i)
			{
				const float Rs = 40.f * Kp;
				LTex(Cx + 12.f * Kp - Rs * 0.5f, Cy + 8.f * Kp - Rs * 0.5f, Rs, Rs, TEXT("H4S_store_hold_ring_track"));
				H4Radial(TEXT("H4S_store_hold_ring_fill"), Cx + 12.f * Kp, Cy + 8.f * Kp, Rs, HoldK, FLinearColor(1.f, 1.f, 1.f, 1.f));
			}
		}
	}
	// 予約の動き（見本 hud4_store_reserve_motion）: 0〜150 ms = 枠から浮く（ease-out）→ 150〜550 ms = 左へ流れてから下へ曲がる弧で左下の口へ（ease-in-out・小さくなる・残像 4 つ）
	if (bFly)
	{
		const int32 k = StFlyItem;
		const float Lx0 = W - Mr - float(2 - k) * Pitch - Lw;
		const FVector2f P0(Lx0 + Lw * 0.5f, Ly0 + Lh * 0.5f);
		const float S0 = Lw * 0.95f;
		const int32 Sl = FMath::Clamp(StFlySlot, 0, 2);
		const FVector2f P2(SlotX0(Sl) + 45.25f * Ss, SlotY0 + 45.f * Ss);
		const float S2 = 64.f * Ss, Lift = 14.f * U * Ks;
		auto At = [&](float T, FVector2f& P, float& Sz)
		{
			const float T1 = 0.15f * Slow, T2 = 0.55f * Slow;
			if (T < T1) { const float A = 1.f - FMath::Square(1.f - FMath::Clamp(T / T1, 0.f, 1.f)); P = P0 - FVector2f(0.f, Lift * A); Sz = S0 * (1.f + 0.06f * A); return; }   // 浮く = 枠の中で持ち上がる
			const float Tn = FMath::Clamp((T - T1) / (T2 - T1), 0.f, 1.f), E = Tn * Tn * (3.f - 2.f * Tn);
			const FVector2f A0 = P0 - FVector2f(0.f, Lift);
			const FVector2f C1(FMath::Lerp(P2.X, A0.X, 0.50f), FMath::Lerp(A0.Y, P2.Y, 0.25f));   // 🔴 批評役 B 1 回目: 膨らみを弱める（見本の途中 = 斜めに左下寄り）
			P = (1.f - E) * (1.f - E) * A0 + 2.f * (1.f - E) * E * C1 + E * E * P2;
			Sz = FMath::Lerp(S0 * 1.06f, S2, E);
		};
		static const float TrailDt[4] = { 0.16f, 0.12f, 0.08f, 0.04f };
		static const float TrailA[4] = { 0.08f, 0.15f, 0.25f, 0.38f };
		for (int32 j = 0; j < 4; ++j)
		{
			const float Tj = FlyT - TrailDt[j] * Slow;
			if (Tj <= 0.15f * Slow) { continue; }   // 残像 = 弧の間だけ
			FVector2f Pj; float Sj;
			At(Tj, Pj, Sj);
			H4Img(FName(ItemId[k]), Pj.X, Pj.Y, Sj * 0.94f, TrailA[j], true);
		}
		FVector2f P; float Sz;
		At(FlyT, P, Sz);
		const float Gl = (FlyT < 0.15f * Slow) ? FMath::Clamp(FlyT / (0.15f * Slow), 0.f, 1.f) : FMath::Clamp(1.f - (FlyT - 0.15f * Slow) / (0.20f * Slow), 0.f, 1.f);   // 浮く間に光る → 弧の初めで消える
		if (Gl > 0.01f) { H4Img(FName(ItemId[k]), P.X, P.Y, Sz * 1.16f, 0.16f * Gl, true, 1.25f); }   // 🔴 批評役 B 2 回目: 控えめ   // 🔴 批評役 B 1 回目: 淡い光（一回り大きく明るい写し）
		H4Img(FName(ItemId[k]), P.X, P.Y, Sz, 1.f, true, 1.f + 0.12f * Gl);
	}
	// 基金の帯（G 長押し = gather_strip・区切り 5・20 秒の秒読み・G のタップで区切り 1 つ = 仮）= 上の真ん中・制圧の棒の下
	if (FundN >= 0)
	{
		const float Sg = 0.80f * Kp, Gw = H4W[H4I_gather_strip] * Sg, Gh = H4H[H4I_gather_strip] * Sg, Gx = W * 0.5f - Gw * 0.5f, Gy = 150.f * U;
		H4Part(TEXT("gather_strip"), H4I_gather_strip, Gx, Gy, Sg);
		const float Hx0 = Gx + H4_GATHER_Hole[0] * Gw, Hx1 = Gx + H4_GATHER_Hole[2] * Gw, Hy0 = Gy + H4_GATHER_Hole[1] * Gh, Hy1 = Gy + H4_GATHER_Hole[3] * Gh;
		const float Cw = (Hx1 - Hx0) / 5.f, In = 3.f * Kp;
		if (GXGearCCH4CapClip != 0)
		{
			// 🔴 HUD4e（制圧の棒と同じ作り = 前は帯の尖った端・節・線の上まで出た）: 中身 = v3.3 の 5 つの区切り（平行四辺形の線・頂点の表 = 上の左 x 140.3 + 63.75 k・
			//    上 y 22.2・下 y 49.9・幅 57・傾き 10・線 2）の内 = 線の内の縁から 1.5 px（1080p）内（斜めの辺は直角に寄せる = 横へ × 1 / cos 19.9°）
			const float Tt = 1.f + 1.5f * H / 1080.f / FMath::Max(0.01f, Sg), Kc2 = 10.f / 27.7f, Sx = Tt * 1.0632f, Hh = 27.7f - 2.f * Tt;
			for (int32 i = 0; i < FundN && Hh > 0.5f; ++i)
			{
				const float Xb = 130.3f + 63.75f * float(i) + Tt * Kc2 + Sx;
				H3Bar(Canvas, Gx + Xb * Sg, Gy + (22.2f + Tt) * Sg, (57.f - 2.f * Sx) * Sg, Hh * Sg, Kc2 * Hh * Sg, FLinearColor(CM.R, CM.G, CM.B, 0.92f));
			}
		}
		else { for (int32 i = 0; i < FundN; ++i) { H3Bar(Canvas, Hx0 + Cw * float(i) + In, Hy0 + In, Cw - In * 2.f - 6.f * Kp, (Hy1 - Hy0) - In * 2.f, 6.f * Kp, FLinearColor(CM.R, CM.G, CM.B, 0.92f)); } }   // 前（xgear.CCH4CapClip 0）
		FBigNum Bn;
		H4Text(Canvas, Gx + Gw + 10.f * U, Gy + Gh * 0.5f, FString::Printf(TEXT("%ds"), FMath::CeilToInt(FundLeft)), FLinearColor::White, 18.f * U, 0);
		H4Text(Canvas, Gx - 10.f * U, Gy + Gh * 0.5f, FString::Printf(TEXT("%d / 5"), FundN), H3Sub, 16.f * U, 2);
	}
	GL = PrevGL;
	GH4Dim = PrevDim;
	if (Now < StoreLogT - 11.f) { StoreLogT = -99.f; }
	if (Now - StoreLogT >= 10.f)
	{
		StoreLogT = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] ガワの状態: 画面 %d・選ぶ %d・残高 %d・予約 %d（%s）・買った後のビット %d・基金 %d / 5・長押し %d（%.2f）｜ 累計 = 開閉 %d・選んだ %d・光った %d・予約 %d・外した %d・基金 %d ｜ 見本の場面 %d・遅く %.1f"),
		       bOpen ? 1 : 0, Sel + 1, Bal, Rsv.Num(), *FString::JoinBy(Rsv, TEXT(","), [](int32 V) { return FString::FromInt(V + 1); }), Bought, FundN, HoldKind, HoldK,
		       StLogN[0], StLogN[1], StLogN[2], StLogN[3], StLogN[4], StLogN[5], Mock, Slow);
	}
}

// ════ 🔴 RI1 段 4・ビルド 3（DESIGN_ri1.md §16.3・§16.17 G・§9.2）: ストアの HUD = 口 xgear.CCRi の 16 の道（口が切 = 上の DrawH4Store のまま = 1 行も通らない）════
//   右上の 3 枠 = 手元の枠の品を表から（絵・値段 = 組の列）/ 左下 = ポーチの口 3 つ（空でも薄く出す・見出しは UE の字 = 仮）/ R の画面 = 並びの全部の品 + 説明の欄（UE の字 = 仮）。
//   状態（枠・選び・長押し・出来事）は機体の入力の側（AXGearCCPawn::StoreUi）が持つ = ここは読んで描くだけ。残高・ポーチ = 持ち主だけの欄（NetSkill）。予約の見え・RESERVE の字・白い輪は通らない
#if !UE_BUILD_SHIPPING
static FString GXGearCCStorePouch, GXGearCCStoreSlots;
static float GXGearCCStoreEmpty = -1.f;
static int32 GXGearCCStoreFx = -1;
static FAutoConsoleVariableRef CVarXGearCCStoreEmpty(TEXT("xgear.CCStoreEmpty"), GXGearCCStoreEmpty, TEXT("CC RI1 段 4b（手元・見えだけ・開発の版だけ）: 空の枠の残りの秒の見えを置く（0〜5・xgear.CCStoreSlots で - にした枠に出る）。−1 = 手元の数えのまま"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCStoreFx(TEXT("xgear.CCStoreFx"), GXGearCCStoreFx, TEXT("CC RI1 段 4b（手元・見えだけ・開発の版だけ）: 砂時計の効果の印の見えを置く（1 = 効果を持っている / 2 = この待ちにもう効いている）。−1 = 持ち主の欄のまま"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCStorePouch(TEXT("xgear.CCStorePouch"), GXGearCCStorePouch, TEXT("CC RI1 段 4（手元・見えだけ・開発の版だけ）: ポーチの口の見えを置く。形 = <鍵>/<鍵>/<鍵>（例 cond/hglass・- = 空）。空 = 持ち主の欄のまま"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCStoreSlots(TEXT("xgear.CCStoreSlots"), GXGearCCStoreSlots, TEXT("CC RI1 段 4（手元・見えだけ・開発の版だけ）: 右上の 3 枠の品の見えを置く。形 = <鍵>/<鍵>/<鍵>（例 hglass/mega/cond）。空 = 手元の枠のまま"), ECVF_Cheat);
#endif
namespace
{
	uint8 RdmItemOfKey(const FString& K) { for (const XGearCC::Rdm::FItem& It : XGearCC::Rdm::Items) { if (K.Equals(It.Key, ESearchCase::IgnoreCase)) { return uint8(It.Id + 1); } } return 0; }
	const TCHAR* RdmIconOf(int32 Id) { return Id == 0 ? TEXT("H4I_condenser") : Id == 1 ? TEXT("H4I_mega_condenser") : Id == 2 ? TEXT("H4I_respawn_hourglass") : Id == 3 ? TEXT("H4I_breacher") : Id == 4 ? TEXT("H4I_repair_kit") : Id == 5 ? TEXT("H4I_boost_pad") : Id == 6 ? TEXT("H4I_watch_sensor") : Id == 7 ? TEXT("H4I_noise_beacon") : nullptr; }   // 🔴 RI1 段 5a: ロール専用アイテム 5 つ（束 XGEAR_HUD4_role_items_v2）
	FString RdmNum(int32 V) { return V >= 1000000 ? FString::Printf(TEXT("%d,%03d,%03d"), V / 1000000, (V / 1000) % 1000, V % 1000) : V >= 1000 ? FString::Printf(TEXT("%d,%03d"), V / 1000, V % 1000) : FString::Printf(TEXT("%d"), V); }
	// 説明の欄の字（仮 = 焼き直しの部品が届いたら替える）: 日本語の名前・効き目・使われ方。数は品の表から
	void RdmTx(const XGearCC::Rdm::FItem& It, FString& Jp, FString& Fx, FString& How, FString& How2)
	{
		// 🔴 1 行 = 欄の内の幅（1080p で約 418 画素）= 15 px の字で 21 字まで（撮って測った）
		How2.Reset();
		switch (It.Id)
		{
		case 0: Jp = TEXT("コンデンサ"); Fx = FString::Printf(TEXT("エナジーシールド +%d"), FMath::RoundToInt(It.P[0])); How = FString::Printf(TEXT("シールドが %d%% 以下の時に自動で使う"), FMath::RoundToInt(It.P[1] * 100.f)); How2 = TEXT("それまではポーチで待つ"); break;
		case 1: Jp = TEXT("メガコンデンサ"); Fx = FString::Printf(TEXT("エナジーシールド +%d（満タン）"), FMath::RoundToInt(It.P[0])); How = FString::Printf(TEXT("シールドが %d%% 以下の時に自動で使う"), FMath::RoundToInt(It.P[1] * 100.f)); How2 = TEXT("それまではポーチで待つ"); break;
		case 2: Jp = TEXT("リスポーン砂時計"); Fx = FString::Printf(TEXT("リスポーンの待ち −%d 秒"), FMath::RoundToInt(It.P[0])); How = TEXT("倒れている間だけ買える"); How2 = TEXT("買った瞬間に効く ・ 1 回の待ちに 1 つ"); break;   // 🔴 RI1 段 5b A-2（docs/100 §20 の 1）
		// 🔴 RI1 段 5a: ロール専用アイテム 5 つ（数は品の表から）
		case 3: Jp = TEXT("防御崩し"); Fx = FString::Printf(TEXT("構え %d 秒 → 当てた敵は破甲 %d 秒"), FMath::RoundToInt(It.P[0]), FMath::RoundToInt(It.P[1])); How = TEXT("買った瞬間に使う"); How2 = TEXT("倒れている間は買えない"); break;
		case 4: Jp = TEXT("補修キット"); Fx = FString::Printf(TEXT("自分の壁と天蓋を満へ ・ 残り +%d 秒"), FMath::RoundToInt(It.P[1])); How = FString::Printf(TEXT("耐久が %d%% 以下の時に自動で使う"), FMath::RoundToInt(It.P[0] * 100.f)); How2 = TEXT("ポーチで待つ ・ 持てるのは 1 つ"); break;   // 🔴 RI1 段 5b A-3
		case 5: Jp = TEXT("加速パネル"); Fx = TEXT("足元に加速パネルを 1 枚 置く"); How = TEXT("ポーチに入る ・ 地上で V"); How2 = TEXT("チームで 3 枚まで"); break;
		case 6: Jp = TEXT("監視センサー"); Fx = FString::Printf(TEXT("半径 %d m の敵を地図に映す"), FMath::RoundToInt(It.P[0])); How = TEXT("ポーチに入る ・ 地上で V"); How2 = FString::Printf(TEXT("%d 秒 ・ 1 人 1 つ ・ 透明は映らない"), FMath::RoundToInt(It.P[1])); break;   // 透明の間は置けない = 退けた理由の字 12 で出す（この欄は 2 行まで）
		case 7: Jp = TEXT("ノイズビーコン"); Fx = FString::Printf(TEXT("半径 %d m の敵の地図と印を止める"), FMath::RoundToInt(It.P[0])); How = TEXT("ポーチに入る ・ 地上で V"); How2 = FString::Printf(TEXT("%d 秒 ・ 1 人 1 つ ・ 弾で壊れる"), FMath::RoundToInt(It.P[1])); break;
		default: Jp = TEXT("?"); Fx.Reset(); How.Reset(); break;
		}
	}
	const TCHAR* RdmWhyTx(int32 W)
	{
		// 🔴 段 5b: 字 10〜12 = サーバーの RdmWhyStr と同じ番号
		switch (W)
		{
		case 1: return TEXT("この品は今は買えない");
		case 2: return TEXT("今は買えない");
		case 3: return TEXT("倒れている間は買えない");
		case 4: return TEXT("ハッシュが足りない");
		case 5: return TEXT("ポーチが埋まっている");
		case 6: return TEXT("今使える V の品が無い");
		case 7: return TEXT("砂時計の効果をもう持っている");
		case 8: return TEXT("この待ちにはもう効いている");
		case 9: return TEXT("この品は今は枠に出ていない");
		case 10: return TEXT("倒れている間だけ買える");
		case 11: return TEXT("もう 1 つ持っている");
		case 12: return TEXT("透明の間は置けない");
		default: return TEXT("");
		}
	}
}
void AXGearCCHUD::DrawH4StoreRdm(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	using namespace XGearCCHudPartsGen;
	namespace Rdm = XGearCC::Rdm;
	if (PartHidden(8192)) { return; }   // 🔴 段 5a D（台帳 C-472）: はみ出しの監査の隠す口 = ストアの見えを丸ごと描かない（撮る口 17 が同じ瞬間の 有り / 無し を撮る）
	const float H = Canvas->ClipY, W = Canvas->ClipX, U = H / 900.f, Kp = H / 941.f;
	const double Now = GetWorld()->GetRealTimeSeconds();
	const float Slow = FMath::Max(0.05f, XGearCCCfg::StoreFlySlow());
	const FLinearColor CM = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team);
	const FXGearCCStoreUi& S = AXGearCCPawn::StoreUi();
	const bool bFresh = S.World.Get() == GetWorld() && (GFrameCounter - S.Frame) <= 2;   // 入力の枝がこの 2 フレームに回った（Esc の画面・シェルの間は回らない = 閉じた見え）
	const int32 Cfg = G->RdmCfg;
	const bool bPreS = G->Phase == EXGearCCPhase::PreMatch;   // 🔴 RI1 段 5c A（§16.21 C）: 出撃の前の秒読み = 枠・残高・ポーチは見える・買えない（理由の行をずっと出す）
	// 🔴 段 4b（DESIGN_ri1.md §16.18 B・F）: 枠 = サーバーが持つ・持ち主だけの欄 RdmSlots を読むだけ。手元の状態 S は 選び・長押し・出来事 と「空が届いた時刻」だけ
	int32 LineN = 0;   // 並びの品の数（記録の行だけが使う）
	for (int32 i = 0; i < Rdm::ItemN; ++i) { if (Rdm::ShownFor(Rdm::Items[i], G->RuleRi, Cfg, Me->RoleIdx)) { ++LineN; } }
	//    🔴 §16.18 H の F-2: 欄の値 1〜64 = 品 / 255 = 買った後の空（次の品を待っている）/ 0 = 品が無い（待っていない = 輪も数字も出さない）
	uint8 Slot[3]; bool bWaitS[3];
	for (int32 k = 0; k < 3; ++k) { const uint8 Raw = uint8((Me->NetSkill.RdmSlots >> (8 * k)) & 255); bWaitS[k] = (Raw == Rdm::SlotWait); Slot[k] = bWaitS[k] ? uint8(0) : Raw; }
	int32 HgFx = Me->NetSkill.RdmFx & 3;   // 🔴 段 5a: ビット 4（ノイズの中）は別の読み手 // ビット 1 砂時計の効果を持っている / ビット 2 倒れていて、この回の待ちにもう効いている
	float EmptyLeft[3];              // 待っている空の枠の残りの秒（−1 = いつ空になったか分からない = 数字を出さない）。0 で止めて待つ（負の数を出さない）
	for (int32 k = 0; k < 3; ++k) { EmptyLeft[k] = (bFresh && bWaitS[k] && S.EmptyT[k] >= 0.0) ? FMath::Max(0.f, Rdm::SlotRefillSec - float(Now - S.EmptyT[k])) : -1.f; }
	int32 Sel = bFresh ? S.Sel : -1, Bal = Me->NetSkill.Hash;
	uint32 Pouch = Me->NetSkill.RdmPouch;
	bool bOpen = bFresh && S.bOpen, bMockLook = false;
	int32 HoldKind = bFresh ? S.HoldKind : 0, HoldSlot = S.HoldSlot;
	uint8 HoldItem = S.HoldItem;
	float HoldK = (HoldKind != 0 && !S.bHoldAns && Now - S.HoldT0 > 0.12) ? float(FMath::Clamp((Now - S.HoldT0) / 0.8, 0.0, 1.0)) : 0.f;   // 短いタップ（0.12 秒まで）は輪を出さない
	// 見えを置く口（撮るため・手元だけ）
	if (XGearCCCfg::StoreBal() >= 0) { Bal = XGearCCCfg::StoreBal(); }
	if (XGearCCCfg::StoreSel() >= 0) { Sel = FMath::Min(XGearCCCfg::StoreSel(), 2); }
	if (XGearCCCfg::StoreOpenForce() != 0) { bOpen = true; }
#if !UE_BUILD_SHIPPING
	if (!GXGearCCStoreSlots.IsEmpty()) { TArray<FString> Ks2; GXGearCCStoreSlots.ParseIntoArray(Ks2, TEXT("/")); for (int32 k = 0; k < 3; ++k) { Slot[k] = Ks2.IsValidIndex(k) ? RdmItemOfKey(Ks2[k]) : uint8(0); bWaitS[k] = Ks2.IsValidIndex(k) && Ks2[k] == TEXT("-"); EmptyLeft[k] = bWaitS[k] ? GXGearCCStoreEmpty : -1.f; } bMockLook = true; }   // 「-」= 待っている空 / ほかの知らない字 = 品が無い
	if (!GXGearCCStorePouch.IsEmpty()) { TArray<FString> Ks2; GXGearCCStorePouch.ParseIntoArray(Ks2, TEXT("/")); Pouch = 0; int32 n = 0; for (const FString& Kx : Ks2) { const uint8 I1 = RdmItemOfKey(Kx); if (I1 && n < 3) { Pouch |= uint32(I1) << (8 * n++); } } bMockLook = true; }
	if (GXGearCCStoreFx >= 0) { HgFx = GXGearCCStoreFx; }
#endif
	if (XGearCCCfg::StoreHold() >= 0.f) { HoldKind = 1; HoldSlot = FMath::Max(Sel, 0); HoldItem = Slot[HoldSlot]; HoldK = FMath::Clamp(XGearCCCfg::StoreHold(), 0.f, 1.f); }
	if (bOpen && Sel < 0) { Sel = 0; }
	const uint8 Info = (Sel >= 0 && Sel < 3) ? Slot[Sel] : uint8(0);
	FKeepDim KdStore((GH4RespTop && !bOpen) ? &HudListTop : nullptr, 1.f - 0.14f * GH4RespK);
	FXGearCCHudList* const PrevGL = GL;
	const float PrevDim = GH4Dim;
	if (bOpen && GL)
	{
		// R の画面 = 上の層: 画面全体に暗い幕 → その上に 3 枠・並びの品・説明の欄・ポーチ・STORE の帯
		GL = &HudListStore;
		GH4Dim = 1.f - (1.f - GH4Dim) * (1.f - 0.6f);
		FXGearCCHudPlate Dk; Dk.Pos = FVector2f(0.f, 0.f); Dk.Size = FVector2f(W, H); Dk.Style = 0; Dk.Tint = FLinearColor(0.0009f, 0.0015f, 0.0030f, 0.60f);
		GL->Plates.Add(Dk);
		// 🔴 段 4b（docs/100 §18 の 5）: STORE の帯と真ん中の並びは無い = 暗転だけ。右上の 3 枠はそのままの場所・その下に説明の欄
	}
	if (PartHidden(16384)) { GL = PrevGL; GH4Dim = PrevDim; return; }   // 🔴 段 5b C: はみ出しの監査の隠す口 = ストアの中身だけ描かない（R の画面の暗い幕は残す = 幕の上に描いた物だけを 有り / 無し の差で取り出す）
	const float Ks = XGearCCCfg::Hud4StoreK();
	const float Si = 0.94f * U * Ks, Pitch = 129.f * U * Ks, Mr = 24.f * U, Ly0 = 18.f * U + 83.f * U * Ks;
	const float LbX0 = 12.5f, LbY0 = 14.5f, LbX1 = 133.5f, LbY1 = 134.5f;   // item_slot の線の箱（絵の画素）
	const float Lw = (LbX1 - LbX0) * Si, Lh = (LbY1 - LbY0) * Si;
	const float Ss = 0.963f * Kp;
	auto SlotX0 = [&](int32 i) { return (44.9f + 84.f * float(i)) * Kp; };
	const float SlotY0 = 621.9f * Kp;
	auto Icon = [&](uint8 It1, float Cx, float Cy, float Sz, float A, bool bOver, float Br)
	{
		const Rdm::FItem* It = It1 ? Rdm::Find(int32(It1) - 1) : nullptr;
		if (!It || A <= 0.01f) { return; }
		const TCHAR* Ic = RdmIconOf(It->Id);
		if (Ic && !HasPart(Ic)) { static bool bSaid = false; if (!bSaid) { bSaid = true; UE_LOG(LogTemp, Error, TEXT("[CC-STORE] 🔴 品の絵が無い: %s（品 %s）= 鍵の字で描く（content の工程 25 が要る）"), Ic, It->Key); } }
		if (Ic && HasPart(Ic)) { H4Img(FName(Ic), Cx, Cy, Sz, A, bOver, Br); ++GH4N[3]; }   // 絵がまだ取り込まれていない = 下の鍵の字
		else { H4Text(Canvas, Cx, Cy, FString(It->Key).ToUpper(), FLinearColor(Br, Br, Br, A), Sz * 0.22f, 1, 0.5f); }   // 絵の無い品（試しの行）= 鍵の字
	};
	auto Shake = [&](double T0) { const float t = float(Now - T0); return (t >= 0.f && t < 0.16f) ? FMath::Sin(t * 2.f * PI * 18.75f) * 5.f * U * (1.f - t / 0.16f) : 0.f; };   // 買えない = 小さく横に 3 往復・0.16 秒
	auto Ring = [&](float Rx, float Ry, float Rs)
	{
		LTex(Rx - Rs * 0.5f, Ry - Rs * 0.5f, Rs, Rs, TEXT("H4S_store_hold_ring_track"));
		H4Radial(TEXT("H4S_store_hold_ring_fill"), Rx, Ry, Rs, HoldK, FLinearColor(CM.R, CM.G, CM.B, 1.f));
	};
	FVector2f BuyFrom(W - Mr - Pitch - Lw * 0.5f, Ly0 + Lh * 0.5f);   // ポーチへ飛ぶ弧の出発点（既定 = 真ん中の枠）
	// ① 右上の 3 枠
	for (int32 k = 0; k < 3; ++k)
	{
		const float Dx = (bFresh && S.DenySlot == k) ? Shake(S.DenyT) * Ks : ((bPreS && bFresh && S.WaitKind == 3 && S.WaitSlot == k) ? Shake(S.WaitT) * Ks : 0.f);   // 🔴 段 5c A: 出撃の前に押した = 退けた時と同じ横揺れ
		const float Lx1 = W - Mr - float(2 - k) * Pitch, Lx0b = Lx1 - Lw, Lx0 = Lx0b + Dx;
		const float X = Lx0 - LbX0 * Si, Y = Ly0 - LbY0 * Si;
		StItemR[k] = FVector4f(Lx0b, Ly0, Lx0b + Lw, Ly0 + Lh);
		XGearCCCfg::SetStoreRect(k, StItemR[k]);
		const Rdm::FItem* It = Slot[k] ? Rdm::Find(int32(Slot[k]) - 1) : nullptr;
		const int32 Price = It ? Rdm::Price(*It, Cfg) : 0;
		const bool bKeepNo = It && (It->Flags & Rdm::FKeep) != 0 && HgFx != 0;   // 🔴 段 4b: 砂時計の効果を持っている・この待ちにもう効いている = 買えない見え
		const bool bKitNo = It && It->Id == 4 && ((Pouch & 255u) == 5u || ((Pouch >> 8) & 255u) == 5u || ((Pouch >> 16) & 255u) == 5u);   // 🔴 RI1 段 5b A-3: 補修キットをポーチに持っている = 買えない見え（押すと理由 11）
		const bool bCan = It && Bal >= Price && !bKeepNo && !bKitNo && !bPreS;
		// 🔴 段 4b（B-6）: 選んだ枠・空の枠 = 暗い下敷き（明るい空の上で白い枠が沈まない・空の枠が読める）
		if (GL && (k == Sel || bWaitS[k]))
		{
			FXGearCCHudPlate Ud; Ud.Pos = FVector2f(Lx0 - 3.f * U, Ly0 - 3.f * U); Ud.Size = FVector2f(Lw + 6.f * U, Lh + 6.f * U); Ud.Style = 0;
			Ud.Tint = FLinearColor(0.0009f, 0.0015f, 0.0030f, bWaitS[k] ? 0.62f : 0.42f);
			GL->Plates.Add(Ud);
		}
		H4Part(TEXT("item_slot"), H4I_item_slot, X, Y, Si);
		const float Icx = Lx0 + Lw * 0.5f, Icy = Ly0 + Lh * 0.5f, Is = Lw * 0.95f;
		if (bFresh && S.BuySlot == k && S.BuyItem != 0) { BuyFrom = FVector2f(Icx, Icy); }
		// 品の絵。回ってくる動き = 上から滑り込んで止まる（0.28 秒・行き過ぎ 3.7 %）。買った直後は 0.15 秒 待ってから出る
		float Ry = 0.f, Ra = 1.f;
		if (bFresh && !bMockLook)
		{
			const float Tr = float(Now - S.RollT[k]);
			if (Tr < 0.f) { Ra = 0.f; }
			else if (Tr < 0.28f) { const float t = Tr / 0.28f, q = t - 1.f, e = 1.f + 2.f * q * q * q + q * q; Ry = -Lh * 0.42f * (1.f - e); Ra = FMath::Clamp(t / 0.45f, 0.f, 1.f); }
		}
		Icon(Slot[k], Icx, Icy + Ry, Is, (bCan ? 1.f : 0.45f) * Ra, false, bCan ? 1.f : 0.55f);
		if (!It && bWaitS[k])
		{
			// 🔴 段 4b（docs/100 §18 の 4）: 買った後の空 = 輪の枠。いつ空になったかが分かる時だけ、残りの輪（時計回りに減る）+ 残りの秒（切り上げ・0 で止めて待つ）
			const float Rs = 62.f * Kp * Ks;
			LTex(Icx - Rs * 0.5f, Icy - Rs * 0.5f, Rs, Rs, TEXT("H4S_store_hold_ring_track"));
			if (EmptyLeft[k] >= 0.f)
			{
				H4Radial(TEXT("H4S_store_hold_ring_fill"), Icx, Icy, Rs, FMath::Clamp(EmptyLeft[k] / Rdm::SlotRefillSec, 0.f, 1.f), FLinearColor(0.80f, 0.84f, 0.90f, 1.f));
				FBigNum Bn;
				H4Text(Canvas, Icx, Icy, FString::Printf(TEXT("%d"), FMath::CeilToInt(EmptyLeft[k])), FLinearColor(0.90f, 0.93f, 0.98f, 1.f), 20.f * U * Ks, 1, Ks);
			}
		}
		if (k == Sel) { LTex(X, Y, H4W[H4I_item_slot] * Si, H4H[H4I_item_slot] * Si, TEXT("H4S_item_slot_select_white")); }
		if (bFresh && S.BuySlot == k && !S.bBuyPouch)
		{
			// 買ってその場で使った = 枠が 1 度光る（出は速く・消えは 0.35 秒）
			const float Ft = float(Now - S.BuyT);
			if (Ft >= 0.f && Ft < 0.35f)
			{
				const float A = FMath::Square(1.f - Ft / 0.35f);
				LTex(X, Y, H4W[H4I_item_slot] * Si, H4H[H4I_item_slot] * Si, TEXT("H4S_item_slot_select_white"), FLinearColor(1.f, 1.f, 1.f, A));
				Icon(S.BuyItem, Icx, Icy, Is * (1.f + 0.06f * A), 0.6f * A, false, 1.6f);
			}
		}
		{
			FBigNum Bn;
			H4Text(Canvas, Icx, Ly0 + Lh + 17.f * U * Ks, It ? FString::Printf(TEXT("[%d] %s"), k + 1, *RdmNum(Price)) : FString::Printf(TEXT("[%d] -"), k + 1), bCan ? FLinearColor::White : FLinearColor(0.80f, 0.84f, 0.90f, 1.f), 17.f * U * Ks, 1, Ks);
		}
		if (HoldK > 0.001f && HoldSlot == k && (HoldKind == 1 || HoldKind == 2))
		{
			const float Rx = Lx0 + Lw * 0.68f, Ryy = Ly0 + Lh * 0.60f, Rs = 54.f * Kp * Ks;
			Ring(Rx, Ryy, Rs);
			H4Text(Canvas, Rx + Rs * 0.5f + 3.f * Kp * Ks, Ryy, TEXT("0.8s"), FLinearColor(0.86f, 0.90f, 0.96f, 0.92f), 13.f * U * Ks, 0, Ks);
		}
	}
	// 退けた理由（1.6 秒・枠の下・右寄せ）。R の画面の間は説明の欄の下の行に出す
	const float DenyAge = bFresh ? float(Now - S.DenyT) : 99.f;
	const float DenyA = (DenyAge >= 0.f && DenyAge < 1.6f) ? FMath::Clamp((1.6f - DenyAge) / 0.35f, 0.f, 1.f) : 0.f;
	// 🔴 段 4b（B-6）: 値段の行（中心 +17・字 17 × Ks）に掛からない所へ = 行の下端 + 字の半分 + 余白（前 = +40 × Ks の固定 = 少し掛かった）
	const float DenyY = Ly0 + Lh + (30.f * Ks + 14.f) * U;
	// 🔴 段 5a D（台帳 C-472）: はみ出しの道具（tools/ui/xgear_ui_bleed_store.py）が読む「決めた形」= 閉じた時のストアの箱 2 つ（右上 = 残高の板 + 3 枠 + 値段 + 退けた理由の 1 行 / 左下 = POUCH の字 + 口 3 つ + 砂時計の印）。
	//   🔴 段 5b C: R の画面の間も同じ箱を出す（幕は隠す口 16384 で残す = 幕の上の物だけを測る）+ 説明の欄の箱 STORE_INFO。買ってポーチへ飛ぶ絵 = 箱 STORE_FLY（下の ⑤）。使われた時の膨らみは撮る瞬間に入れない
	{
		const float Tx0 = W - Mr - 2.f * Pitch - Lw - 30.f * U * Ks;
		RectLog(TEXT("STORE_TOP"), TEXT("store"), Tx0, 0.f, W - Tx0, DenyY + 14.f * U);
		const float Px0 = SlotX0(0) - 6.f * Kp, Px1 = SlotX0(3) + 4.f * Kp;   // 砂時計の印は別の箱 STORE_HG（字の幅から = 下の印の所）
		RectLog(TEXT("STORE_POUCH"), TEXT("store"), Px0, 600.f * Kp, Px1 - Px0, SlotY0 + 94.f * Ss - 600.f * Kp);
		if (GXGearCCHudAuditBad & 128) { LTile(Canvas, Px0 - 34.f * Kp, SlotY0 + 20.f * Ss, 26.f * Kp, 40.f * Ss, FLinearColor(1.f, 0.22f, 0.18f, 0.60f)); }   // 陰性対照 = ポーチの箱の左の外へ赤い板（道具が名指しで落とす事を見る）
		if (bOpen)
		{
			// 説明の欄の箱 = 枠の部品 + 下の案内の 2 行（部品の下端より下に出る = 高さは案内の行まで）
			const float Ki2 = XGearCCCfg::Hud4StoreInfoK();
			const float Sp2 = 0.5f * Kp * Ki2, Px2 = W - 5.f * Kp - 886.f * Sp2, Py2 = (Ly0 + Lh + 17.f * U * Ks) + (242.f * Kp - (101.f * U + 120.f * 0.94f * U + 17.f * U));
			RectLog(TEXT("STORE_INFO"), TEXT("store"), Px2, Py2, FMath::Max(XGearCCHudPartsGen::H4W[H4I_store_info_panel], 886.f) * Sp2, FMath::Max(XGearCCHudPartsGen::H4H[H4I_store_info_panel], 690.f) * Sp2);
		}
	}
	const TCHAR* PreTx = TEXT("出撃の前は買えない");   // 🔴 段 5c A: 在る字「倒れている間は買えない」と同じ言い方
	if (bPreS && !bOpen) { H4Text(Canvas, W - Mr, DenyY, PreTx, FLinearColor(0.96f, 0.88f, 0.62f, 1.f), 14.f * U, 2); }
	else if (DenyA > 0.01f && !bOpen && S.DenyWhy != 6) { H4Text(Canvas, W - Mr, DenyY, RdmWhyTx(S.DenyWhy), FLinearColor(0.96f, 0.88f, 0.62f, DenyA), 14.f * U, 2); }
	// ② 残高の板
	{
		const float Sc = 0.93f * U * Ks, Xc0 = (W - Mr) - 360.f * Sc, Yc0 = 18.f * U - 13.f * Sc;
		H4Part(TEXT("currency_plate"), H4I_currency_plate, Xc0, Yc0, Sc);
		FBigNum Bn;
		H4Text(Canvas, Xc0 + 92.f * Sc, Yc0 + 46.f * Sc, FString::Printf(TEXT("%s HSH"), *RdmNum(Bal)), FLinearColor::White, 24.f * U * Ks, 0, Ks);
		if (!bPreS) { H4Text(Canvas, Xc0 + 340.f * Sc, Yc0 + 46.f * Sc, FString::Printf(TEXT("+%d/s"), Rdm::IncomePerSec), H3Sub, 15.f * U * Ks, 2, Ks); }   // 🔴 段 5c A: 出撃の前 = まだ入っていない = 出さない（計器に嘘を出さない）
	}
	// ③ R の画面: 説明の欄（右上の 3 枠の下）。🔴 段 4b（docs/100 §18 の 5）: 品を真ん中に並べない = 枠に出ていない品は指せない・買えない
	const float WaitAge = bFresh ? float(Now - S.WaitT) : 99.f;
	const float WaitA = (WaitAge >= 0.f && WaitAge < 1.6f && S.WaitKind != 3) ? FMath::Clamp((1.6f - WaitAge) / 0.35f, 0.f, 1.f) : 0.f;   // 🔴 段 5c A: 3 = 出撃の前 = 字は PreTx がずっと出ている（出撃をまたいで残さない）
	const TCHAR* WaitTx = (bFresh && S.WaitKind == 2) ? TEXT("この枠に品は無い") : TEXT("次の品を待っている");
	if (WaitA > 0.01f && !bOpen && !bPreS) { H4Text(Canvas, W - Mr, DenyY, WaitTx, FLinearColor(0.96f, 0.88f, 0.62f, WaitA), 14.f * U, 2); }
	if (bOpen)
	{
		for (int32 i = 0; i < 16; ++i) { XGearCCCfg::SetStoreRect(20 + i, FVector4f(0.f, 0.f, 0.f, 0.f)); }   // 前の並びの箱は無い（実キーのリグも指せない）
		{
			// 閉じ方の案内（説明の欄の下・小さく）。倒れている間 = 待ちの間に買える事
			const float Ki = XGearCCCfg::Hud4StoreInfoK();
			const float Sp = 0.5f * Kp * Ki, Px = W - 5.f * Kp - 886.f * Sp, Py = (Ly0 + Lh + 17.f * U * Ks) + (242.f * Kp - (101.f * U + 120.f * 0.94f * U + 17.f * U));
			// 🔴 段 4b（確認部屋 ③ を窓で見た気づき）: 1 行のままだと欄の下の線に重なり、画面の右端で切れた（1600 × 900 で「R / Esc で閉じ」まで）→ 欄の線の下へ 2 行に分ける
			H4Text(Canvas, Px + 78.f * Sp, Py + 626.f * Sp, bPreS ? TEXT("出撃の前 ・ 品の説明を読める") : (Me->bDead ? TEXT("リスポーンまで買い物ができる") : TEXT("移動はできる ・ 照準と射撃は止まる")), FLinearColor(0.78f, 0.81f, 0.87f, 1.f), 12.f * Kp * Ki, 0, FMath::Min(1.f, Ki));
			H4Text(Canvas, Px + 78.f * Sp, Py + 666.f * Sp, TEXT("R / Esc で閉じる"), FLinearColor(0.78f, 0.81f, 0.87f, 1.f), 12.f * Kp * Ki, 0, FMath::Min(1.f, Ki));
			if (!Info && Sel >= 0 && Sel < 3)
			{
				// 選んだ枠が空 = 欄に「次の品を待っている」（買った後の 5 秒）/「この枠に品は無い」（品が無い）
				H4Part(TEXT("store_info_panel"), H4I_store_info_panel, Px, Py, Sp);
				const float Tx = Px + 78.f * Sp, Fk = Kp * Ki;
				H4Text(Canvas, Tx, Py + 98.f * Sp, bWaitS[Sel] ? TEXT("次の品を待っている") : TEXT("この枠に品は無い"), FLinearColor::White, 19.f * Fk, 0, FMath::Min(1.f, Ki));
				if (bWaitS[Sel])
				{
					if (EmptyLeft[Sel] >= 0.f) { FBigNum Bn; H4Text(Canvas, Tx, Py + 226.f * Sp, FString::Printf(TEXT("あと %d 秒"), FMath::CeilToInt(EmptyLeft[Sel])), FLinearColor::White, 17.f * Fk, 0, FMath::Min(1.f, Ki)); }
					H4Text(Canvas, Tx, Py + 282.f * Sp, FString::Printf(TEXT("買った枠は %d 秒 空になる"), FMath::RoundToInt(Rdm::SlotRefillSec)), FLinearColor(0.78f, 0.81f, 0.87f, 1.f), 14.f * Fk, 0, FMath::Min(1.f, Ki));
					H4Text(Canvas, Tx, Py + 326.f * Sp, TEXT("品が出てから、もう一度 押す"), FLinearColor(0.78f, 0.81f, 0.87f, 1.f), 14.f * Fk, 0, FMath::Min(1.f, Ki));
				}
			}
		}
		if (const Rdm::FItem* It = Info ? Rdm::Find(int32(Info) - 1) : nullptr)
		{
			// 説明の欄 = 枠の部品 store_info_panel + UE の字（仮）: 名前・値段・効き目・使われ方・操作（前の焼き込みの説明の絵 3 枚は予約の字が入っている = この道では使わない）
			const float Ki = XGearCCCfg::Hud4StoreInfoK();
			const float Sp = 0.5f * Kp * Ki, Px = W - 5.f * Kp - 886.f * Sp, Py = (Ly0 + Lh + 17.f * U * Ks) + (242.f * Kp - (101.f * U + 120.f * 0.94f * U + 17.f * U));
			H4Part(TEXT("store_info_panel"), H4I_store_info_panel, Px, Py, Sp);
			FString Jp, Fx, How, How2;
			RdmTx(*It, Jp, Fx, How, How2);
			const int32 Price = Rdm::Price(*It, Cfg);
			const float Tx = Px + 78.f * Sp, Fk = Kp * Ki;
			const FLinearColor Gray(0.78f, 0.81f, 0.87f, 1.f);
			H4Text(Canvas, Tx, Py + 98.f * Sp, It->Name, FLinearColor::White, 21.f * Fk, 0, FMath::Min(1.f, Ki));
			{
				FBigNum Bn;
				H4Text(Canvas, Px + 810.f * Sp, Py + 98.f * Sp, FString::Printf(TEXT("%s HSH"), *RdmNum(Price)), Bal >= Price ? FLinearColor::White : Gray, 21.f * Fk, 2, FMath::Min(1.f, Ki));
			}
			H4Text(Canvas, Tx, Py + 150.f * Sp, Jp, H3Sub, 15.f * Fk, 0, FMath::Min(1.f, Ki));
			H4Text(Canvas, Tx, Py + 226.f * Sp, Fx, FLinearColor::White, 17.f * Fk, 0, FMath::Min(1.f, Ki));
			H4Text(Canvas, Tx, Py + 282.f * Sp, How, Gray, 14.f * Fk, 0, FMath::Min(1.f, Ki));
			if (!How2.IsEmpty()) { H4Text(Canvas, Tx, Py + 326.f * Sp, How2, Gray, 14.f * Fk, 0, FMath::Min(1.f, Ki)); }
			H4Text(Canvas, Tx, Py + 400.f * Sp, TEXT("数字キー / 左クリックを長押し = 買う"), Gray, 13.f * Fk, 0, FMath::Min(1.f, Ki));
			H4Text(Canvas, Tx, Py + 442.f * Sp, FString::Printf(TEXT("買うと %d 秒後に次の品が出る"), FMath::RoundToInt(Rdm::SlotRefillSec)), Gray, 13.f * Fk, 0, FMath::Min(1.f, Ki));
			if (bPreS) { H4Text(Canvas, Tx, Py + 516.f * Sp, PreTx, FLinearColor(0.96f, 0.88f, 0.62f, 1.f), 15.f * Fk, 0, FMath::Min(1.f, Ki)); }   // 🔴 段 5c A
			else if (DenyA > 0.01f && S.DenyWhy != 6) { H4Text(Canvas, Tx, Py + 516.f * Sp, RdmWhyTx(S.DenyWhy), FLinearColor(0.96f, 0.88f, 0.62f, DenyA), 15.f * Fk, 0, FMath::Min(1.f, Ki)); }
			else if (WaitA > 0.01f) { H4Text(Canvas, Tx, Py + 516.f * Sp, WaitTx, FLinearColor(0.96f, 0.88f, 0.62f, WaitA), 15.f * Fk, 0, FMath::Min(1.f, Ki)); }
			else if ((It->Flags & Rdm::FKeep) != 0 && HgFx != 0) { H4Text(Canvas, Tx, Py + 516.f * Sp, RdmWhyTx((HgFx & 1) ? 7 : 8), Gray, 15.f * Fk, 0, FMath::Min(1.f, Ki)); }
			else if (Bal < Price) { FBigNum Bn; H4Text(Canvas, Tx, Py + 516.f * Sp, FString::Printf(TEXT("あと %s HSH"), *RdmNum(Price - Bal)), Gray, 15.f * Fk, 0, FMath::Min(1.f, Ki)); }
		}
	}
	// ④ ポーチ = 左下・体力の枠の上（口 3 つ・空でも薄く常に出す・入れた順に左から・自動の品 = 順の番号 / V の品 = 「V」）
	const float FlyT = bFresh ? float(Now - S.BuyT) : 99.f;
	const bool bFly = bFresh && S.bBuyPouch && S.BuyItem != 0 && FlyT >= 0.f && FlyT < 0.55f * Slow;
	const float UseAge = bFresh ? float(Now - S.UseT) : 99.f;
	{
		const float Dxv = (bFresh && S.DenySlot == -2) ? Shake(S.DenyT) : 0.f;
		H4Text(Canvas, 52.f * Kp, 612.f * Kp, TEXT("POUCH"), FLinearColor(H3Sub.R, H3Sub.G, H3Sub.B, 0.85f), 12.f * U, 0);
		bool bHasV = false;   // 🔴 RI1 段 5a: V の品を持っているのに退けた = 「今は置けない」（飛んでいる・床が無い・倒れている）
		for (int32 i = 0; i < 3; ++i) { const uint8 Pi = uint8((Pouch >> (8 * i)) & 255); const Rdm::FItem* Pt = Pi ? Rdm::Find(int32(Pi) - 1) : nullptr; if (Pt && Pt->Use == Rdm::UseV) { bHasV = true; } }
		if (DenyA > 0.01f && bFresh && S.DenyWhy == 6) { H4Text(Canvas, 120.f * Kp, 612.f * Kp, bHasV ? TEXT("今は置けない") : RdmWhyTx(6), FLinearColor(0.96f, 0.88f, 0.62f, DenyA), 13.f * U, 0); }
		for (int32 i = 0; i < 3; ++i)
		{
			const float X0 = SlotX0(i) + Dxv;
			StSlotR[i] = FVector4f(SlotX0(i) + 11.5f * Ss, SlotY0 + 10.5f * Ss, SlotX0(i) + 79.f * Ss, SlotY0 + 79.5f * Ss);
			XGearCCCfg::SetStoreRect(10 + i, StSlotR[i]);
			const uint8 It1 = uint8((Pouch >> (8 * i)) & 255);
			const Rdm::FItem* It = It1 ? Rdm::Find(int32(It1) - 1) : nullptr;
			const bool bHas = It != nullptr && !(bFly && S.BuyPouchAt == i);
			LTex(X0, SlotY0, 88.f * Ss, 92.f * Ss, TEXT("H4S_store_reserve_slot"), FLinearColor(1.f, 1.f, 1.f, bHas ? 1.f : 0.4f));
			{
				FBigNum Bn;
				H4Text(Canvas, X0 + 11.5f * Ss - 6.f * Kp, SlotY0 + 10.5f * Ss + 2.f * Kp, (It && It->Use == Rdm::UseV) ? FString(TEXT("V")) : FString::Printf(TEXT("%d"), i + 1), FLinearColor(0.70f, 0.75f, 0.84f, bHas ? 1.f : 0.5f), 9.f * U, 2);
			}
			if (bHas)
			{
				// 前の品が使われた = 後ろの品が左へ詰まる（0.2 秒・減速）
				float Sx = 0.f;
				if (S.UseAt >= 0 && i >= S.UseAt && UseAge >= 0.f && UseAge < 0.2f) { const float t = UseAge / 0.2f; Sx = 84.f * Kp * FMath::Square(1.f - t); }
				Icon(It1, X0 + 45.25f * Ss + Sx, SlotY0 + 45.f * Ss, 64.f * Ss, 1.f, false, 0.85f);
			}
		}
		if (bFresh && S.UseAt >= 0 && S.UseItem != 0 && UseAge >= 0.f && UseAge < 0.25f)
		{
			// ポーチの品が使われた = その口で 1 度 明るく膨らんで消える（0.25 秒）
			const float t = UseAge / 0.25f, e = 1.f - FMath::Square(1.f - t);
			Icon(S.UseItem, SlotX0(S.UseAt) + 45.25f * Ss, SlotY0 + 45.f * Ss - 8.f * Kp * e, 64.f * Ss * (1.f + 0.45f * e), 1.f - e, true, 1.5f);
		}
	}
	// 🔴 段 4b（docs/100 §18 の 1）: 砂時計の効果の印（仮の見え）= ポーチの右。本人にだけ（持ち主だけの欄 RdmFx）= 敵にも味方にも出ない
	if (HgFx != 0)
	{
		const Rdm::FItem* Hg = Rdm::Find(2);
		const float Mx0 = SlotX0(3) + 4.f * Kp, Myc = SlotY0 + 45.f * Ss;
		Icon(uint8(3), Mx0 + 24.f * Ss, Myc, 50.f * Ss, 1.f, false, 1.f);
		float Hw1 = 0.f;
		{
			FBigNum Bn;
			Hw1 = H4Text(Canvas, Mx0 + 52.f * Ss, Myc - 9.f * Kp, (HgFx & 1) ? FString::Printf(TEXT("次の復帰 −%d 秒"), Hg ? FMath::RoundToInt(Hg->P[0]) : 0) : FString(TEXT("この復帰に使った")), FLinearColor::White, 14.f * U, 0);
		}
		const float Hw2 = H4Text(Canvas, Mx0 + 52.f * Ss, Myc + 10.f * Kp, (HgFx & 1) ? TEXT("砂時計の効果を持っている") : TEXT("砂時計が効いた"), FLinearColor(H3Sub.R, H3Sub.G, H3Sub.B, 0.9f), 11.f * U, 0);
		{ RectLog(TEXT("STORE_HG"), TEXT("store"), Mx0, Myc - 28.f * Ss, 52.f * Ss + FMath::Max(Hw1, Hw2) + 4.f * U, 56.f * Ss); }   // 🔴 段 5a D: 砂時計の印の決めた形 = 絵 + 字 2 行（幅 = 描いた字の幅）
	}
	// ⑤ 買ってポーチへ入る動き = 枠から浮く（0.15 秒・減速）→ 弧で左下の口へ（0.40 秒・小さくなる・残像 4 つ）= 前の予約の弧と同じ式
	if (bFly)
	{
		const FVector2f P0 = BuyFrom;
		const float S0 = Lw * 0.95f;
		const int32 Sl = FMath::Clamp(S.BuyPouchAt, 0, 2);
		const FVector2f P2(SlotX0(Sl) + 45.25f * Ss, SlotY0 + 45.f * Ss);
		const float S2 = 64.f * Ss, Lift = 14.f * U * Ks;
		auto At = [&](float T, FVector2f& P, float& Sz)
		{
			const float T1 = 0.15f * Slow, T2 = 0.55f * Slow;
			if (T < T1) { const float A = 1.f - FMath::Square(1.f - FMath::Clamp(T / T1, 0.f, 1.f)); P = P0 - FVector2f(0.f, Lift * A); Sz = S0 * (1.f + 0.06f * A); return; }
			const float Tn = FMath::Clamp((T - T1) / (T2 - T1), 0.f, 1.f), E = Tn * Tn * (3.f - 2.f * Tn);
			const FVector2f A0 = P0 - FVector2f(0.f, Lift);
			const FVector2f C1(FMath::Lerp(P2.X, A0.X, 0.50f), FMath::Lerp(A0.Y, P2.Y, 0.25f));
			P = (1.f - E) * (1.f - E) * A0 + 2.f * (1.f - E) * E * C1 + E * E * P2;
			Sz = FMath::Lerp(S0 * 1.06f, S2, E);
		};
		static const float TrailDt[4] = { 0.16f, 0.12f, 0.08f, 0.04f };
		static const float TrailA[4] = { 0.08f, 0.15f, 0.25f, 0.38f };
		float Fx0 = 1.e9f, Fy0 = 1.e9f, Fx1 = -1.e9f, Fy1 = -1.e9f;   // 🔴 段 5b C: 飛ぶ絵（残像 4 つ + 本体 + にじみ）の箱 = はみ出しの道具の「決めた形」
		auto FlyBox = [&](const FVector2f& Pc, float Sd) { Fx0 = FMath::Min(Fx0, Pc.X - Sd * 0.5f); Fy0 = FMath::Min(Fy0, Pc.Y - Sd * 0.5f); Fx1 = FMath::Max(Fx1, Pc.X + Sd * 0.5f); Fy1 = FMath::Max(Fy1, Pc.Y + Sd * 0.5f); };
		for (int32 j = 0; j < 4; ++j)
		{
			const float Tj = FlyT - TrailDt[j] * Slow;
			if (Tj <= 0.15f * Slow) { continue; }
			FVector2f Pj; float Sj;
			At(Tj, Pj, Sj);
			Icon(S.BuyItem, Pj.X, Pj.Y, Sj * 0.94f, TrailA[j], true, 1.f);
			FlyBox(Pj, Sj * 0.94f);
		}
		FVector2f P; float Sz;
		At(FlyT, P, Sz);
		FlyBox(P, Sz * 1.16f);
		RectLog(TEXT("STORE_FLY"), TEXT("store"), Fx0, Fy0, Fx1 - Fx0, Fy1 - Fy0);
		const float Gl = (FlyT < 0.15f * Slow) ? FMath::Clamp(FlyT / (0.15f * Slow), 0.f, 1.f) : FMath::Clamp(1.f - (FlyT - 0.15f * Slow) / (0.20f * Slow), 0.f, 1.f);
		if (Gl > 0.01f) { Icon(S.BuyItem, P.X, P.Y, Sz * 1.16f, 0.16f * Gl, true, 1.25f); }
		Icon(S.BuyItem, P.X, P.Y, Sz, 1.f, true, 1.f + 0.12f * Gl);
	}
	GL = PrevGL;
	GH4Dim = PrevDim;
	if (Now < StoreLogT - 11.f) { StoreLogT = -99.f; }
	if (Now - StoreLogT >= 10.f)
	{
		StoreLogT = float(Now);
		auto Kn = [](uint8 It1) -> const TCHAR* { const Rdm::FItem* It = It1 ? Rdm::Find(int32(It1) - 1) : nullptr; return It ? It->Key : TEXT("-"); };
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE] 口 16 の HUD: 画面 %d・選ぶ %d・枠 [%s・%s・%s]・残高 %d・ポーチ [%s・%s・%s]・長押し %d（%.2f）・並び %d 品・値段の組 %d・入力の枝 %s ｜ 累計 = 開閉 %d・選んだ %d・送った %d・買えた %d・退けた %d・使われた %d・V %d ｜ 段 4b: 空の枠の残り %.1f / %.1f / %.1f（−1 = 空でない・分からない）・砂時計の効果 %d・空の枠を押した %d"),
		       bOpen ? 1 : 0, Sel + 1, Kn(Slot[0]), Kn(Slot[1]), Kn(Slot[2]), Bal, Kn(uint8(Pouch & 255)), Kn(uint8((Pouch >> 8) & 255)), Kn(uint8((Pouch >> 16) & 255)), HoldKind, HoldK, LineN, Cfg & 1, bFresh ? TEXT("回っている") : TEXT("止まっている"),
		       S.LogN[0], S.LogN[1], S.LogN[2], S.LogN[3], S.LogN[4], S.LogN[5], S.LogN[6], EmptyLeft[0], EmptyLeft[1], EmptyLeft[2], HgFx, S.LogN[7]);
	}
}

// 🔴 VFX の外しの回 B（Rb 2026-12-28・台帳 C-481）: 味方の HP と壁の個数は、出撃の後の技の回りが初めて配る = 秒読みの間は「まだ届いていない」だけで、空でも 0 でもない。
//    出撃の瞬間から最初の値が届くまで（往復の遅れ + 0.1 秒）は、秒読みを見ていた画面だけ 1.0 秒まで続ける = 満タン → 空 → 満タン と瞬かない。
//    秒読みを見ていない人（試合の途中で入った人）= 何も足さない = 届いた値だけ（届くまでは前と同じ空）
bool AXGearCCHUD::PreHold(const AXGearCCGameState* G)
{
	const UWorld* W = GetWorld();
	if (!G || !W || GXGearCCHudPreFull == 0) { return false; }
	const float Nw = W->GetTimeSeconds();
	const bool bPre = G->Phase == EXGearCCPhase::PreMatch && G->PreEndTime > 0.f;   // PreEndTime = 秒読みが始まってから入る値（段の既定の値だけでは「秒読み」と読まない）
	if (bPre) { HudPreSeenT = Nw; }
#if !UE_BUILD_SHIPPING
	if (GXGearCCHudPreFull == 2) { return true; }   // 陰性対照: 見ていない人にも出す（嘘の満タン）
#endif
	return bPre || (HudPreSeenT >= 0.f && Nw - HudPreSeenT < 1.0f);
}

int32 AXGearCCHUD::HudCharges(const AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	const int32 C = int32(Me->NetSkill.Charges);
	if (Me->RoleIdx != 1 || !GetWorld()) { return C; }
	const float Nw = GetWorld()->GetTimeSeconds();
	if (C > 0) { HudPreChT = Nw; }
	const bool bHold = C == 0 && PreHold(G) && (HudPreChT < HudPreSeenT || GXGearCCHudPreFull == 2);   // 秒読みの後に一度でも届いた = もう仮の数は出さない
	return bHold ? int32(XGearCC::Skill::WallChargeN) : C;
}

void AXGearCCHUD::DrawH4Allies(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	FTopLayer TlResp(GH4RespTop ? &HudListTop : nullptr);   // 🔴 HUD4 段 C: リスポーン待ちの間は上の層（暗い板の上）
	FDimScope DsResp(GH4RespTop ? GH4RespDim : 0.f);
	FKeepDim KdResp(GH4RespTop ? &HudListTop : nullptr, 1.f - 0.14f * GH4RespK);   // 🔴 段 C: 残す HUD = 0.86
	// 左上: 味方の列 = 4 人 = ally_list4（束）/ ほか = ally_row を同じ刻みで（README）。印 = logo_team/（自チームの色）・名前 = 棒の上・棒 = 自チームの色（HP）
	//   置く所 = HUD3 の列の左上（線の箱の左上 = 14 U, 36.7 U）・大きさ = 見本の倍率（0.765 U / 画素）
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, U = H / 900.f;
	const bool bMock = XGearCCCfg::HudMock() != 0;
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::Hud4TeamColor(Mine, Mine);
	const bool bMineBlue = XGearCCCfg::TeamIsBlue(Mine, Mine);
	struct FRowA { FString Name; int32 Role; float K; bool bDead; float Ks; };   // 🔴 HUD4e: Ks = シールドの残り
	TArray<FRowA> Rows;
	if (bMock)
	{
		static const float MockSh[4] = { 1.f, 0.5f, 0.f, 0.7f };   // 🔴 HUD4e: 見本のシールド（満タン・半分・0・7 割）
		int32 Im = 0;
		for (const FH4MockAlly& A : H4MockAllies)
		{
			Rows.Add({ FString(A.Name), A.Role, GXGearCCHudMockAllyHp >= 0.f ? FMath::Clamp(GXGearCCHudMockAllyHp, 0.f, 1.f) : A.Hp, false, GXGearCCHudMockShield >= 0.f ? FMath::Clamp(GXGearCCHudMockShield, 0.f, 1.f) : MockSh[FMath::Min(Im, 3)] });
			++Im;
		}
		const int32 Nm = FMath::Clamp(GXGearCCHudMockAllyN, 0, 4);
		if (Rows.Num() > Nm) { Rows.SetNum(Nm); }   // 🔴 HUD4e: 1 行ずつの形を撮る（xgear.CCHudMockAllyN）
	}
	else
	{
		const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine);
		TArray<AXGearCCPawn*> Al;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(MyTs && MyTs->Decoys.Contains(*It)) && It->MaxHP > 0.f) { Al.Add(*It); } }
		Al.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.NameTag < B.NameTag; });
		// 🔴 VFX の外しの回 B: 器の HP がまだ 1 つも届いていない秒読みの間 = 満タン（届いた後は、届いた値だけ）
		const bool bGotHp = MyTs && MyTs->AllyHP.Num() > 0;
		const bool bHoldHp = PreHold(G) && (!bGotHp || GXGearCCHudPreFull == 2);
		const bool bPrePh = G->Phase == EXGearCCPhase::PreMatch;
		for (const AXGearCCPawn* A : Al)
		{
			int32 Hp = -1;
			if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
			const float Kempty = (bHoldHp && !A->bDead) ? 1.f : 0.f;
			Rows.Add({ A->NameTag, FMath::Clamp(int32(A->RoleIdx), 0, 4), Hp >= 0 ? FMath::Clamp(float(Hp) / FMath::Max(1.f, A->MaxHP), 0.f, 1.f) : Kempty, A->bDead, H4ShieldOf(A) });   // 🔴 HUD4e: シールド = 自分の板と同じ元（今は 0）
			if (Hp < 0) { ++HudPreN[Kempty > 0.f ? (bPrePh ? 0 : 1) : 2]; }
		}
		if (bGotHp && (HudPreLog & 1) == 0 && Al.Num() > 0)
		{
			HudPreLog |= 1;   // 証人（1 回だけ）: 最初の値が届いた時
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4-ALLY] 秒読みの仮の値: 味方の HP が届いた ｜ 秒読みを見ていた %d ｜ 試合 %.2f 秒 ｜ 描いた回り = 仮の満タン 秒読み %d・出撃の後 %d / 空のまま %d ｜ 口 xgear.CCHudPreFull %d・%s"),
			       HudPreSeenT >= 0.f ? 1 : 0, G->MatchStartTime >= 0.f ? G->Elapsed() : -1.f, HudPreN[0], HudPreN[1], HudPreN[2], GXGearCCHudPreFull, GetNetMode() == NM_Client ? TEXT("クライアント") : TEXT("手元"));
		}
	}
	float S = 0.f, X0 = 0.f, Y0 = 0.f;
	H4AllyFrame(H, S, X0, Y0);   // 🔴 HUD4e: 1080p で等倍（xgear.CCHud4Snap & 1）・左上を整数の画素へ / 前 = 0.765 U
	auto RowAt = [&](const FRowA& R, float Ox, float Oy, const float* Sock, const float* Bar, const float* BarH)
	{
		const float Mx = Ox + Sock[0] * S, My = Oy + Sock[1] * S, Mr = Sock[2] * S;
		H4Img(H4LogoTeamNm(R.Role, bMineBlue), Mx, My, Mr * 2.f * 0.86f, R.bDead ? 0.45f : 1.f);
		++GH4N[2];
		const float Bx0 = Ox + Bar[0] * S, By0 = Oy + Bar[1] * S, Bx1 = Ox + Bar[2] * S, By1 = Oy + Bar[3] * S, Sl = Bar[4] * S;   // 🔴 HUD4e: 上の棒 = シールド（名前は前と同じくこの上）
		const float Hx0 = Ox + BarH[0] * S, Hy0 = Oy + BarH[1] * S, Hx1 = Ox + BarH[2] * S, Hy1 = Oy + BarH[3] * S, Hsl = BarH[4] * S;   // 下の棒 = HP（高さ = シールドの 2 倍・横幅は同じ）
		FTrack Tk(0.30f);   // 名前 = 字間を広げる（見本・批評 1 回目 = 0.14 では詰まって見えた）
		H4Text(Canvas, Bx0 + Sl + 3.f * U, By0 - 12.f * S, R.Name, R.bDead ? FLinearColor(0.60f, 0.62f, 0.68f, 1.f) : H3Ice, 17.f * U, 0);
		const float Fw = (Bx1 - Bx0) - Sl, Fh = By1 - By0;
		const float Hfw = (Hx1 - Hx0) - Hsl, Hfh = Hy1 - Hy0;
		if (GXGearCCHudAllyShieldBar != 0) { H3Bar(Canvas, Bx0, By0, Fw, Fh, Sl, FLinearColor(0.f, 0.f, 0.02f, 0.50f)); }   // 空の所 = 暗い溝（シールド）
		H3Bar(Canvas, Hx0, Hy0, Hfw, Hfh, Hsl, FLinearColor(0.f, 0.f, 0.02f, 0.50f));   // 暗い溝（HP）
		if (R.bDead) { if (HasPart(TEXT("H3_destroyed_glyph"))) { const float Gs = 30.f * U; LTex(Bx1 - Gs * 0.9f, By0 - 14.f * S - Gs * 0.5f, Gs * 110.f / 104.f, Gs, TEXT("H3_destroyed_glyph"), FLinearColor(1.f, 1.f, 1.f, 0.9f)); } }
		else
		{
			// 🔴 HUD4e（一問一答 C = 自分の板と同じ配色）: シールド = チームの色 / HP = 緑。🔴 HUD4f（Ric 2026-12-16・docs/94 §2.24）: 0.25 以下 = 琥珀 #FFB030（赤だと赤チームのシールドの棒と同じ色）
			if (R.Ks > 0.002f && GXGearCCHudAllyShieldBar != 0) { H3Bar(Canvas, Bx0, By0, Fw * R.Ks, Fh, Sl, FLinearColor(CM.R, CM.G, CM.B, 0.96f)); }
			const FLinearColor HcLow = FLinearColor::FromSRGBColor(FColor(255, 176, 48, 245));   // #FFB030（Slate の色は線形 = sRGB から写す）
			const FLinearColor Hc = R.K > 0.25f ? FLinearColor(0.42f, 0.92f, 0.70f, 0.96f) : HcLow;   // 緑 = 自分の板の HP と同じ色
			H3Bar(Canvas, Hx0, Hy0, Hfw * R.K, Hfh, Hsl, Hc);
		}
	};
	if (Rows.Num() == 4)
	{
		H4Part(TEXT("ally_list4"), H4I_ally_list4, X0, Y0, S);
		for (int32 i = 0; i < 4; ++i) { RowAt(Rows[i], X0, Y0, H4_AL4_Sock[i], H4_AL4_Bars[i * 2], H4_AL4_Bars[i * 2 + 1]); }   // 🔴 HUD4e: 行ごとに 上 = シールド・下 = HP
	}
	else
	{
		// 🔴 HUD4e: 1 行ずつ = 刻み 78（v3.3 の行の板は縁の 1 px の線で閉じた形・線の外の端 y 12〜85 = 74 画素 + 間 4。束の刻み 74 では板が接して線が 2 重に見えた）。
		//    行の受けの中心 = 束の 1 行目の受けの中心 + 78 k
		for (int32 i = 0; i < Rows.Num(); ++i)
		{
			float Oy = Y0 + (H4_AL4_Sock[0][1] + 78.f * float(i) - H4_AR_Sock[0][1]) * S, Ox = X0 + (H4_AL4_Sock[0][0] - H4_AR_Sock[0][0]) * S;
			if (H4AllySnap()) { Ox = FMath::RoundToFloat(Ox); Oy = FMath::RoundToFloat(Oy); }
			H4Part(TEXT("ally_row"), H4I_ally_row, Ox, Oy, S, 1.f, Rows[i].bDead ? 0.55f : 1.f);
			RowAt(Rows[i], Ox, Oy, H4_AR_Sock[0], H4_AR_Bars[0], H4_AR_Bars[1]);
		}
	}
	// 🔴 HUD4e: 記録（10 秒に 1 行）= 手元の味方の行の値（網で届いたか = クライアントの記録で読む）
	{
		const float NowL = GetWorld()->GetRealTimeSeconds();
		if (NowL < LookH4AllyLogT - 11.f) { LookH4AllyLogT = -99.f; }
		if (NowL - LookH4AllyLogT >= 10.f)
		{
			LookH4AllyLogT = NowL;
			FString Rs;
			for (const FRowA& Ra : Rows) { Rs += FString::Printf(TEXT(" [%s HP %.2f シールド %.2f%s]"), *Ra.Name, Ra.K, Ra.Ks, Ra.bDead ? TEXT(" 倒れ") : TEXT("")); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4-ALLY] 味方の行 %d（%s）・倍率 %.3f（等倍の口 %d）・左上 %.1f, %.1f・%s・見本 %d ｜%s"), Rows.Num(), Rows.Num() == 4 ? TEXT("束") : TEXT("1 行ずつ"), S, GXGearCCHud4Snap, X0, Y0,
			       GetNetMode() == NM_Client ? TEXT("クライアント") : (GetNetMode() == NM_Standalone ? TEXT("1 人") : TEXT("サーバー")), bMock ? 1 : 0, *Rs);
		}
	}
}

int32 AXGearCCHUD::DrawH4Feed(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	FTopLayer TlResp(GH4RespTop ? &HudListTop : nullptr);   // 🔴 HUD4 段 C: リスポーン待ちの間は上の層（暗い板の上）
	FDimScope DsResp(GH4RespTop ? GH4RespDim : 0.f);
	FKeepDim KdResp(GH4RespTop ? &HudListTop : nullptr, 1.f - 0.14f * GH4RespK);   // 🔴 段 C: 残す HUD = 0.86
	// 撃破の札 = 味方の列の下（8 秒以内・5 行まで = 前と同じ決まり）。1 行 = 行の板（feed_row = 味方の行の枠から CC が作った）+ 倒した側の札 chip/ と名前 + 撃破の印 + 倒された側の札と名前
	//   札の色 = それぞれのチームの色（Ric 2026-12-14 02:02）
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, U = H / 900.f, Now = G->Now();
	const bool bMock = XGearCCCfg::HudMock() != 0;
	const int32 Mine = Me->Team;
	struct FRowK { FString Killer, Victim; int32 KT, VT, KR, VR; };
	TArray<FRowK> Rows;
	auto RoleOf = [this](const FString& Nm) -> int32
	{
		if (Nm.IsEmpty()) { return -1; }
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->NameTag == Nm) { return int32(It->RoleIdx); } }
		return -1;
	};
	if (bMock) { Rows.Add({ XGearCCCfg::HudCoreMarkMock() != 0 ? TEXT("HARROW") : TEXT("KLIO"), TEXT("REON"), Mine, 1 - Mine, 2, XGearCCCfg::HudMock() >= 3 ? 4 : 0 });   // 🔴 段 C: 見本の場面 3 以上 = 真ん中の台の REON（ジャマー）と合わせる
		 Rows.Add({ TEXT("ORRERY"), TEXT("VEX"), Mine, 1 - Mine, 3, 4 }); }
	else
	{
		for (int32 i = G->KillFeed.Num() - 1; i >= 0 && Rows.Num() < 5; --i)
		{
			const FXGearCCKillRow& K = G->KillFeed[i];
			if (Now - K.Time <= 8.f) { Rows.Add({ K.Killer, K.Victim, int32(K.KillerTeam), int32(K.VictimTeam), RoleOf(K.Killer), RoleOf(K.Victim) }); }
		}
		{
			// 🔴 HUD4h（計器・製品では無い）: 撃破の札の行の数が変わった時（出た・消えた）
			static int32 ClkFeedN = 0;
			if (XGearCCClockLogSec() > 0.f && Rows.Num() != ClkFeedN)
			{
				float Told = -1.f, Tnew = -1.f;
				for (const FXGearCCKillRow& Kq : G->KillFeed) { if (Now - Kq.Time <= 8.f) { if (Told < 0.f) { Told = Kq.Time; } Tnew = Kq.Time; } }
				UE_LOG(LogTemp, Warning, TEXT("[CC-CLOCK-FEED] 撃破の札の行 %d → %d ｜ 出ている行の時刻 古い %.3f・新しい %.3f ｜ Now %.3f ｜ 壁 %.3f"), ClkFeedN, Rows.Num(), Told, Tnew, Now, FPlatformTime::Seconds());
				ClkFeedN = Rows.Num();
			}
		}
	}
	if (Rows.Num() == 0) { return 0; }
	int32 NAl = FMath::Clamp(GXGearCCHudMockAllyN, 0, 4);   // 🔴 HUD4e: 見本の場面の味方の数（xgear.CCHudMockAllyN）
	if (!bMock)
	{
		NAl = 0;
		const AXGearCCTeamState* TsF = AXGearCCTeamState::Get(GetWorld(), Mine);
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(TsF && TsF->Decoys.Contains(*It)) && It->MaxHP > 0.f) { ++NAl; } }   // 味方の列と同じ数え方
	}
	float S = 0.f, Lx0 = 0.f, Ly0 = 0.f;
	H4AllyFrame(H, S, Lx0, Ly0);   // 🔴 HUD4e: 味方の列と同じ倍率と左上
	(void)Lx0;
	// 🔴 HUD4e（v3.3 = 行が 9 画素高い）: 列の下の端 = 束 = 左下のかぎの線（頂点 y 332.4）+ 前と同じ 1.1 / 1 行ずつ = 最後の行の受け（刻み 78）+ 前と同じ 40 + 行の差 9
	const float ListBot = Ly0 + ((NAl == 4) ? 333.5f : (H4_AL4_Sock[0][1] + 78.f * float(FMath::Max(NAl, 1) - 1) + 49.f)) * S;
	const float Sf = 0.44f * U, Hd = H4H[H4I_feed_row] * Sf, Wd = 290.f * U, X0 = 14.f * U - 9.f * Sf, Pitch = 36.f * U + 9.f * Sf;   // 🔴 HUD4e: 行の板が 9 画素高い = 行どうしの間を前と同じに
	const FLinearColor CM = XGearCCCfg::Hud4TeamColor(Mine, Mine);
	for (int32 r = 0; r < Rows.Num(); ++r)
	{
		const FRowK& K = Rows[r];
		const float Yt = ListBot + 4.f * U + Pitch * float(r), Cy = Yt + 50.5f * Sf;   // 🔴 HUD4e: 板の真ん中が 4.5 画素下（行が 9 画素高い）
		H4Part3(TEXT("feed_row"), H4I_feed_row, X0, Yt, Wd, Hd, 108.f, 70.f);   /* 🔴 HUD4d: v3 の板の形と照りの伸ばしてよい列 = 106〜362 */
		if (!bMock && K.Killer == Me->NameTag) { LTile(Canvas, X0 + 30.f * Sf, Cy - 13.f * U, Wd - 60.f * Sf, 26.f * U, FLinearColor(CM.R, CM.G, CM.B, 0.14f)); }
		else if (!bMock && K.Victim == Me->NameTag) { LTile(Canvas, X0 + 30.f * Sf, Cy - 13.f * U, Wd - 60.f * Sf, 26.f * U, FLinearColor(Hot.R, Hot.G, Hot.B, 0.14f)); }
		auto Chip = [&](float Xc, int32 Ro, int32 Tm, float Al1)
		{
			if (Tm >= 0 && Ro >= 0) { H4Img(H4ChipNm(Ro, XGearCCCfg::TeamIsBlue(Tm, Mine)), Xc, Cy, 27.f * U, Al1); ++GH4N[4]; return; }
			const FLinearColor C = Tm >= 0 ? XGearCCCfg::Hud4TeamColor(Tm, Mine) : FLinearColor(0.85f, 0.87f, 0.92f, 1.f);
			GlyphDiamond(Xc, Cy, 8.f * U, FLinearColor(C.R, C.G, C.B, Al1), 2.f);
		};
		float X = X0 + 40.f * U;
		Chip(X, K.KR, K.KT, 1.f);
		X += 18.f * U;
		{ FTrack Tk(0.14f); X += H4Text(Canvas, X, Cy, K.Killer.IsEmpty() ? FString(TEXT("—")) : K.Killer, H3Ice, 15.f * U, 0); }
		X = FMath::Max(X + 22.f * U, X0 + 145.f * U);
		if (HasPart(TEXT("H3_destroyed_glyph"))) { const float Gs = 30.f * U; LTex(X - Gs * 0.53f, Cy - Gs * 0.5f, Gs * 110.f / 104.f, Gs, TEXT("H3_destroyed_glyph")); }
		X += 38.f * U;
		Chip(X, K.VR, K.VT, 0.92f);
		X += 18.f * U;
		{ FTrack Tk(0.14f); H4Text(Canvas, X, Cy, K.Victim, FLinearColor(H3Ice.R, H3Ice.G, H3Ice.B, 0.92f), 15.f * U, 0); }
	}
	return Rows.Num();
}

void AXGearCCHUD::DrawH4Panel(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// 左下: 自分のパネル = player_panel（線・すりガラス）を 3 つに割って、右の線を Q のスキルの手前の余白まで伸ばす（HUD3 と同じ決まり）+ ロゴ（白 = logo/）+ HP と SHIELD の棒（見本の棒を抜いた所）
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, U = H / 900.f, Rt = GetWorld()->GetTimeSeconds(), Dt = GetWorld()->GetDeltaSeconds();
	const bool bMock = XGearCCCfg::HudMock() != 0;
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::Hud4TeamColor(Mine, Mine);
	const bool bDead = Me->bDead && !bMock;
	const float Al1 = bDead ? 0.50f : 1.f;
	const int32 Ri = bMock ? 0 : FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
	const bool bSnapP = (GXGearCCHud4Snap & 2) != 0;   // 🔴 HUD4e: 1080p で等倍（前 0.91 U = 1.092 倍）・左上と右の線を整数の画素へ
	const float S = bSnapP ? H / 1080.f : 0.91f * U;
	float X0 = 26.f * U - 12.f * S, Y0 = 856.9f * U - 167.f * S;
	if (bSnapP) { X0 = FMath::RoundToFloat(X0); Y0 = FMath::RoundToFloat(Y0); }   // 線の箱の左 = HUD3 の枠の左（26 U）・線の箱の下 = HUD3 の枠の下（856.9 U）・大きさ = 見本の倍率
	const bool bAlt5 = G && (G->Rule5t & 1) != 0;
	const float Xq = LookSkillX0 > 0.f ? LookSkillX0 : (bAlt5 ? W * 0.331f : W * 0.340f) - H * 0.040f;
	const float Gq = LookSkillGap > 0.f ? LookSkillGap : W * (bAlt5 ? 0.058f : 0.078f) - H * 0.080f;
	const float Tw = H4W[H4I_player_panel], Th = H4H[H4I_player_panel];
	const float XrLine = bSnapP ? FMath::RoundToFloat(FMath::Max(X0 + 451.f * S, Xq - Gq)) : FMath::Max(X0 + 451.f * S, Xq - Gq);   // 伸ばすだけ（狭い画面で縮めない）
	const float Wd = (XrLine - X0) + (Tw - 451.f) * S, Hd = Th * S;
	const float CapL = 150.f, CapR = 66.f;   /* 🔴 HUD4d: v3 の伸ばしてよい列 = 150〜399 */
	H4Part3(TEXT("player_panel"), H4I_player_panel, X0, Y0, Wd, Hd, CapL, CapR, 1.f, Al1);
	LookPanelRightPx = XrLine;
	auto MapX = [&](float u)
	{
		if (u <= CapL) { return X0 + u * S; }
		if (u >= Tw - CapR) { return X0 + Wd - (Tw - u) * S; }
		const float Mid = (Wd - (CapL + CapR) * S) / FMath::Max(1.f, Tw - CapL - CapR);
		return X0 + CapL * S + (u - CapL) * Mid;
	};
	const float* Sk = H4_PP_Sock[0];
	H4Img(H4LogoNm(Ri), X0 + Sk[0] * S, Y0 + Sk[1] * S, Sk[2] * 2.f * 0.86f * S, bDead ? 0.45f : 1.f);
	++GH4N[2];
	const float K = bMock ? 1549.f / 1600.f : (bDead ? 0.f : FMath::Clamp(Me->HP / FMath::Max(1.f, Me->MaxHP), 0.f, 1.f));
	LookHpGhost = (K >= LookHpGhost) ? K : FMath::Max(K, LookHpGhost - Dt * 0.6f);
	const float Ks = bMock ? 0.70f : H4ShieldOf(Me);   // 🔴 HUD4e: 味方の行と同じ元   // エナジーシールド = まだ値が無い（docs/100 = 実装の前）= 0 のまま出す
	const FLinearColor Lab = bDead ? FLinearColor(0.55f, 0.60f, 0.68f, 1.f) : FLinearColor(0.80f, 0.85f, 0.92f, 1.f);   // 🔴 見本 = 冷たい灰と銀
	auto Bar = [&](const float* B, float Kf, float Kg, const FLinearColor& Fc, const TCHAR* Label, const FString& S1, const FString& S2)
	{
		const float Bx0 = MapX(B[0]), Bx1 = MapX(H4_PP_Bars[0][2]), By0 = Y0 + B[1] * S, By1 = Y0 + B[3] * S, Sl = B[4] * S;   // 右の端 = HP の棒の右の端（SHIELD の見本は 70 % で切れている）
		const float Fw = (Bx1 - Bx0) - Sl, Fh = By1 - By0;
		H3Bar(Canvas, Bx0, By0, Fw, Fh, Sl, FLinearColor(0.f, 0.f, 0.02f, 0.50f));
		if (Kg > Kf) { H3Bar(Canvas, Bx0, By0, Fw * Kg, Fh, Sl, FLinearColor(1.f, 1.f, 1.f, 0.30f)); }
		H3Bar(Canvas, Bx0, By0, Fw * Kf, Fh, Sl, Fc);
		const float Yt = By0 - 17.f * S;
		{ FTrack Tk(0.30f); H4Text(Canvas, Bx0 + Sl + 8.f * U, Yt, Label, Lab, 17.f * U, 0); }   // 見出し = 字間を広げる（見本）
		const float W2 = S2.IsEmpty() ? 0.f : H3TextW(Canvas, S2, 16.f * U);
		if (!S2.IsEmpty()) { H4Text(Canvas, Bx1 - 4.f * U, Yt + 1.f * U, S2, FLinearColor(Lab.R, Lab.G, Lab.B, 0.95f), 16.f * U, 2); }
		FBigNum Bn;
		H4Text(Canvas, Bx1 - 4.f * U - W2, Yt - 1.f * U, S1, bDead ? FLinearColor(0.62f, 0.66f, 0.74f, 1.f) : (Kf > 0.25f || &B[0] != &H4_PP_Bars[0][0] ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f)), 22.f * U, 2);
	};
	const FLinearColor HpC = K > 0.5f ? FLinearColor(0.42f, 0.92f, 0.70f, 0.96f) : (K > 0.25f ? FLinearColor(1.f, 0.78f, 0.28f, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f));
	Bar(H4_PP_Bars[0], K, LookHpGhost, HpC, TEXT("HP"), FString::Printf(TEXT("%d"), bMock ? 1549 : (bDead ? 0 : FMath::CeilToInt(Me->HP))), FString::Printf(TEXT(" / %d"), bMock ? 1600 : FMath::RoundToInt(Me->MaxHP)));
	Bar(H4_PP_Bars[1], Ks, 0.f, FLinearColor(CM.R, CM.G, CM.B, 0.96f), TEXT("SHIELD"), FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Ks * 100.f)), FString());
	{
		// 🔴 RI1 段 3（仮の見え）: ゲージの刻み（1 ゲージ 200 = 3 つ）と、自分のシールドが割れた合図（持ち主だけの欄 NetSkill.ShieldBreakSeq の変わり目）
		const float* Bs = H4_PP_Bars[1];
		const float Sx0 = MapX(Bs[0]), Sx1 = MapX(H4_PP_Bars[0][2]), Sy0 = Y0 + Bs[1] * S, Sy1 = Y0 + Bs[3] * S, Ssl = Bs[4] * S, Sfw = (Sx1 - Sx0) - Ssl, Sfh = Sy1 - Sy0;
		if (!bMock && Ks > 0.002f) { for (int32 g = 1; g <= 2; ++g) { const float Kg = float(g) * XGearCC::Ri::ShieldGauge / XGearCC::Ri::ShieldMax; if (Kg < Ks) { H3Bar(Canvas, Sx0 + Sfw * Kg - 1.f, Sy0, 2.f, Sfh, Ssl, FLinearColor(0.f, 0.f, 0.02f, 0.70f)); } } }
		static TWeakObjectPtr<const AXGearCCPawn> GShMe; static uint8 GShSeq = 0; static float GShBrkT0 = -99.f;
		const float RtS = float(GetWorld()->GetRealTimeSeconds());
		if (GShMe.Get() != Me) { GShMe = Me; GShSeq = Me->NetSkill.ShieldBreakSeq; GShBrkT0 = -99.f; }
		if (Me->NetSkill.ShieldBreakSeq != GShSeq && GXGearCCShieldHud == 0) { GShSeq = Me->NetSkill.ShieldBreakSeq; }
		if (Me->NetSkill.ShieldBreakSeq != GShSeq)
		{
			GShSeq = Me->NetSkill.ShieldBreakSeq; GShBrkT0 = RtS;
			XGearCCSound::Play(XGearCCSound::EId::CrystalBreak, 0.9f, nullptr, XGearCCSound::FOld::None(), 0.f, 0.80f);   // 仮の音（低い方 = 自分の物が割れた）
			XGearCCFx2::GapFx(GetWorld(), TEXT("SkillHit"), Me->GetActorLocation() + FVector(0.f, 0.f, 70.f), FRotator(90.f, 0.f, 0.f), true);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SH] 手元: 自分のシールドが割れた（合図 = 棒の光・画面の縁・音）ShieldBreakSeq %d"), int32(GShSeq));
		}
		const float Pb = (RtS - GShBrkT0) / 0.60f;
		if (!bMock && Pb >= 0.f && Pb < 1.f)
		{
			const float Ab = FMath::Square(1.f - Pb), Eb = 5.f * U * (1.f - FMath::Square(1.f - Pb));   // 減速で広がりながら消える（透明度だけで見せない）
			// 🔴 淡い板の上で白い光が沈む（窓の枚）= 暗い下敷きを先に・光は氷の色（濃い）→ 白へ・画面の縁は太く
			const float Wb = FMath::Clamp(Pb / 0.35f, 0.f, 1.f);
			H3Bar(Canvas, Sx0 - Eb - 2.f * U, Sy0 - Eb - 2.f * U, Sfw + (Eb + 2.f * U) * 2.f, Sfh + (Eb + 2.f * U) * 2.f, Ssl, FLinearColor(0.03f, 0.06f, 0.12f, 0.62f * Ab));
			H3Bar(Canvas, Sx0 - Eb, Sy0 - Eb, Sfw + Eb * 2.f, Sfh + Eb * 2.f, Ssl, FLinearColor(FMath::Lerp(0.42f, 0.92f, Wb), FMath::Lerp(0.86f, 0.97f, Wb), 1.f, 0.95f * Ab));
			LTile(Canvas, 0.f, 0.f, W, H * 0.012f, FLinearColor(0.62f, 0.90f, 1.f, 0.70f * Ab));
			LTile(Canvas, 0.f, H * 0.988f, W, H * 0.012f, FLinearColor(0.62f, 0.90f, 1.f, 0.70f * Ab));
		}
	}
	if (!bDead && K < 0.25f && (XGearCCCfg::H4Danger() == 0 || GXGearCCH4MotionK() == 0))   // 🔴 HUD4b 段 G4: 危険の縁が入なら前の赤い縁は出さない
	{
		// 体力の少ない知らせ = 画面の上下の縁の光（HUD3 と同じ）
		const float Pu = 0.35f + 0.30f * (0.5f + 0.5f * FMath::Sin(Rt * 12.57f));
		LTile(Canvas, 0.f, H * 0.992f, W, H * 0.008f, FLinearColor(1.f, 0.30f, 0.25f, Pu));
		LTile(Canvas, 0.f, 0.f, W, H * 0.006f, FLinearColor(1.f, 0.30f, 0.25f, Pu * 0.8f));
	}
}

// ════ 🔴 HUD4b 段 G（Ric 2026-12-15・docs/94 §2.19・見本 hud4_motion_*_20261215.mp4）: 動く HUD ════
static int32 GXGearCCH4Motion = 1;
static FAutoConsoleVariableRef CVarXGearCCH4Motion(TEXT("xgear.CCH4Motion"), GXGearCCH4Motion, TEXT("CC HUD4b 段 G: 動く HUD（出来事の帯・リスポーンの秒読み v4・勝利・ダメージの合計・知らせの行・妨害・危険の縁）。1 = 既定 / 0 = 全部切る（前の HUD4）"));
static float GXGearCCH4MotionSlow = 1.f;
static FAutoConsoleVariableRef CVarXGearCCH4MotionSlow(TEXT("xgear.CCH4MotionSlow"), GXGearCCH4MotionSlow, TEXT("CC HUD4b 段 G: 動く HUD の長さの倍率（1 = 既定 / 10 = 10 倍遅く = 撮って確かめる）"));
static int32 GXGearCCH4BandMock = 0;
static FAutoConsoleVariableRef CVarXGearCCH4BandMock(TEXT("xgear.CCH4BandMock"), GXGearCCH4BandMock, TEXT("CC HUD4b 段 G1: 値を変えた時に見本の帯を足す（確認部屋）。1 レリック出現・東の門 / 2 レリック出現・西の門 / 3 レリックを確保 / 4 レリックを奪われた / 5 コアを制圧 / 6 コアを奪われた / 7 サブ拠点を制圧 / 8 可動橋が倒れる / 9 終盤の暗闇・0 = 何もしない"));
static float GXGearCCH4BandHold = 2.7f;   // 🔴 直し 2: 見本の実測（字が出きる 0.62 秒から字が消え始めるまで）
static float GXGearCCH4BandDark = 0.50f;
static bool bGDangerOn = false;   // 🔴 直し 8: 危険の縁が始まった時刻（脈を始まりから数える）
static float GDangerT0 = 0.f;
static int32 GXGearCCH4BandGlass = 0;
static FAutoConsoleVariableRef CVarXGearCCH4BandGlass(TEXT("xgear.CCH4BandGlass"), GXGearCCH4BandGlass, TEXT("CC HUD4b 段 G 直し 7: 出来事の帯の板のすりガラス（0 = 既定 = 線だけ = 見本の板はほぼ透明 / 1 = 前 = すりガラス + 暗さ）"));
// 🔴 HUD4g（Ric 2026-12-17・docs/94 §2.25）: リスポーンの画面の秒読みの輪の組を下へ（1080p の画素）。既定 48 = 外の輪とロールの印の組の間 10 画素以上（測り = REPORT_hud4g.md）・0 = 前の並び
static float GXGearCCResp4RingDY = 48.f;
static FAutoConsoleVariableRef CVarXGearCCResp4RingDY(TEXT("xgear.CCResp4RingDY"), GXGearCCResp4RingDY, TEXT("CC HUD4g: リスポーンの画面の秒読みの輪の組（輪・外の輪・数・輪の高さの左右の線・下段 2 行・出撃の帯）を下へ（1080p の画素・既定 48・0 = 前の並び）。見出し・倒された時の札・ロールの印の組は動かさない"));
static float GXGearCCResp4OuterOv = 1.5f;   // 🔴 HUD4g 直し 3・4（画面の画素・1080p と 1440p で 1.5 が揃う）
static FAutoConsoleVariableRef CVarXGearCCResp4OuterOv(TEXT("xgear.CCResp4OuterOv"), GXGearCCResp4OuterOv, TEXT("CC HUD4g 直し 3: リスポーンの外の輪（細い全円）の 12 時の切れ目を閉じる重ね（画面の画素 = 解像度で掛けない・既定 1.5・0 = 前の切れ目）。下げ 0（xgear.CCResp4RingDY 0）の時は使わない"));
static float GXGearCCResp4AfterK = 0.5f;   // 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23）: 既定 0.5（前 = 1 = 見本）
static FAutoConsoleVariableRef CVarXGearCCResp4AfterK(TEXT("xgear.CCResp4AfterK"), GXGearCCResp4AfterK, TEXT("CC HUD4b 段 G 直し 3: リスポーンの秒読み v4 の 0 の後（保つ・溶ける・出撃の帯・暗い板が消える）の長さの倍率（🔴 HUD4e: 既定 0.5 = Ric 2026-12-16 / 1 = 前 = 見本 = 暗い板は 1.34 秒で消える）"));
static FAutoConsoleVariableRef CVarXGearCCH4BandDark(TEXT("xgear.CCH4BandDark"), GXGearCCH4BandDark, TEXT("CC HUD4b 段 G 直し 2: 出来事の帯の板に足す暗さ（既定 0.50 = 見本の暗い紺 / 0 = 前 = ほかの板と同じ）"));
static int32 GXGearCCH4BandBold = 0;   /* 🔴 直し 13: 見本 = 太らせない（線 5 px / 太らせると 6〜7 px）*/
static FAutoConsoleVariableRef CVarXGearCCH4BandBold(TEXT("xgear.CCH4BandBold"), GXGearCCH4BandBold, TEXT("CC HUD4b 段 G 直し 2: 出来事の帯の主の字を太らせる（1 = 既定 = 見本の太字 / 0 = 前）"));
static FAutoConsoleVariableRef CVarXGearCCH4BandHold(TEXT("xgear.CCH4BandHold"), GXGearCCH4BandHold, TEXT("CC HUD4b 段 G1: 出来事の帯を保つ秒（字が出きってから・既定 2.7 = 見本の動画を画素で測った）"));
namespace
{
	struct FH4BandItem { int32 Kind = 0; FString A, B; bool bOwn = false; float T0 = -1.f, Pushed = -1.f; };
	FH4BandItem GBandCur;
	bool bGBandCur = false;
	TArray<FH4BandItem> GBandQ;
	int32 GBandMockLast = 0;
	int32 GBandN[4] = { 0, 0, 0, 0 };   // 記録: 足した・入れ替えた・古くて捨てた・出した
	float GBandLogT = -99.f;
	FH4BandItem GBandC;                // 真ん中の帯（出撃）
	bool bGBandC = false;
	float GBandCHold = 1.2f;
	float H4Slow() { return FMath::Max(0.05f, GXGearCCH4MotionSlow); }
	int32 GXGearCCH4MotionK() { return GXGearCCH4Motion; }
	float H4EaseO(float X) { X = FMath::Clamp(X, 0.f, 1.f); return 1.f - (1.f - X) * (1.f - X); }
	float H4EaseI(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X; }
	// 斜線 1 本 = 1 画素の横の帯で描く平行四辺形（Dir = +1 = 「/」上が右・−1 = 「\」上が左）
	void H4Slash(UCanvas* C, float X, float Y, float Wd, float Hd, float Sl, float Dir, const FLinearColor& Col)
	{
		if (Col.A <= 0.01f || Hd < 1.f) { return; }
		const int32 N = FMath::Clamp(FMath::RoundToInt(Hd), 1, 96);
		for (int32 i = 0; i < N; ++i)
		{
			const float V = (float(i) + 0.5f) / float(N);
			const float Off = (Dir > 0.f) ? Sl * (1.f - V) : Sl * V;
			LTile(C, X + Off, Y + float(i), Wd, 1.f, Col);
		}
	}
}

namespace
{
	// ════ 🔴 HUD4f（Ric 2026-12-16・docs/94 §2.24・部品 kill_notice v1）: 撃破の知らせ「敵の名前 撃破」・倒された時の札「敵の名前 に撃破された」════
	int32 GXGearCCH4KillNotice = 1;
	FAutoConsoleVariableRef CVarXGearCCH4KillNotice(TEXT("xgear.CCH4KillNotice"), GXGearCCH4KillNotice, TEXT("CC HUD4f: 撃破の知らせ（自分が敵を倒した時 = 撃破の手柄が自分に付いた時・画面の中央の照準の少し下に「敵の名前 撃破」）。1 = 既定 / 0 = 出さない"));
	int32 GXGearCCH4DeathPlate = 1;
	FAutoConsoleVariableRef CVarXGearCCH4DeathPlate(TEXT("xgear.CCH4DeathPlate"), GXGearCCH4DeathPlate, TEXT("CC HUD4f: 倒された時の札（リスポーンの画面の見出しの上に「敵の名前 に撃破された」）。1 = 既定 / 0 = 出さない"));
	int32 GXGearCCH4KillMock = 0;
	FAutoConsoleVariableRef CVarXGearCCH4KillMock(TEXT("xgear.CCH4KillMock"), GXGearCCH4KillMock, TEXT("CC HUD4f（見本の場面）: 1 = 撃破の知らせを 1 つ（SABLE・3 秒ごとに入る → 留まる → 出る）/ 2 = 見本の動画の流れ（0 秒 SABLE → 1.20 秒 VESPER で入れ替え → 出る・4 秒ごと）。1 以上 = リスポーンの見本の場面（xgear.CCHudMock 3）の倒した敵も SABLE（サポート）"));
	float GXGearCCH4KillAt = -1.f;
	FAutoConsoleVariableRef CVarXGearCCH4KillAt(TEXT("xgear.CCH4KillAt"), GXGearCCH4KillAt, TEXT("CC HUD4f（撮る）: 見本の流れ（xgear.CCH4KillMock）の時刻を止める（秒・既定 −1 = 動く）"));
	float GXGearCCH4KillDark = 0.28f;
	FAutoConsoleVariableRef CVarXGearCCH4KillDark(TEXT("xgear.CCH4KillDark"), GXGearCCH4KillDark, TEXT("CC HUD4f: 撃破の知らせ・倒された時の札のすりガラスの暗い色（既定 0.28 = README・ほかの板は 0.18 = xgear.CCHud4Dark）"));
	float GXGearCCResp4KillerWin = 1.5f;
	FAutoConsoleVariableRef CVarXGearCCResp4KillerWin(TEXT("xgear.CCResp4KillerWin"), GXGearCCResp4KillerWin, TEXT("CC HUD4f 直し 3: リスポーンの画面で倒した敵（撃破の列の自分が倒された行）を探す窓 = 倒れを見てからの秒（既定 1.5 = 前のまま）。行の時刻と倒れの差 1.5 秒以内の条件は変えない"));
	int32 GRespKillerLog = 0;   // 🔴 HUD4f 直し 3: この倒れで出した計器の行（1 = 見つけた・2 = 窓が閉じても無い）
	int32 GXGearCCResp4KillerMatch = 1;
	FAutoConsoleVariableRef CVarXGearCCResp4KillerMatch(TEXT("xgear.CCResp4KillerMatch"), GXGearCCResp4KillerMatch, TEXT("CC HUD4f 直し 4: 倒した敵の探し方。1 = 既定 = 自分が倒された行のうち前の倒れで使った行より新しい、いちばん新しい行（サーバーの時計どうしで比べる・倒れの間ずっと探す）/ 0 = 前 = 行の時刻と手元の時計の差 1.5 秒以内（形 A のクライアントでは時計が 2.7 秒ずれて外れた）"));
	float GRespPrevDeathRowT = -1e9f, GRespCurDeathRowT = -1e9f;   // 前の倒れ・今の倒れで使った撃破の列の行の時刻（サーバーの時計）
	TWeakObjectPtr<const AXGearCCGameState> GRespDeathGs;          // 試合（GameState）が替わったら控えを捨てる
	float GXGearCCH4KillY = 72.f;
	FAutoConsoleVariableRef CVarXGearCCH4KillY(TEXT("xgear.CCH4KillY"), GXGearCCH4KillY, TEXT("CC HUD4f: 撃破の知らせの縦の位置 = 照準の中心から下へ（1080p の画素・既定 72）"));
	float GXGearCCH4DeathY = 213.f;
	FAutoConsoleVariableRef CVarXGearCCH4DeathY(TEXT("xgear.CCH4DeathY"), GXGearCCH4DeathY, TEXT("CC HUD4f: 倒された時の札の縦の位置（板の真ん中・1080p の画素・既定 213）"));
	int32 GXGearCCH4KillEdge = 0;
	FAutoConsoleVariableRef CVarXGearCCH4KillEdge(TEXT("xgear.CCH4KillEdge"), GXGearCCH4KillEdge, TEXT("CC HUD4f: 撃破の知らせ・倒された時の札の字の暗い縁取り（0 = 既定 = 見本どおり縁なし = 暗い板が読ませる / 1 = HUD のふつうの縁取り）"));
	int32 GXGearCCH4KillJpFace = 5;
	FAutoConsoleVariableRef CVarXGearCCH4KillJpFace(TEXT("xgear.CCH4KillJpFace"), GXGearCCH4KillJpFace, TEXT("CC HUD4f: 「撃破」「に撃破された」の字の種類（5 = 既定 = 日本語の太字 = BIZ UDPゴシック Bold / 0 = HUD のふつうの字 = IBM Plex Sans JP Medium）"));
	struct FH4KnLook { float Ag = 1.f, Al = 1.f, At = 1.f, Sx = 1.f, K = 1.f, Wp = 1.f, Dy = 0.f; };   // すりガラス・線・字の濃さ / 横の大きさ / 線の見える割合（真ん中から）/ 字の見える割合（左から）/ 縦のずれ（画素）
	// README: 入る = すりガラス 0 → 1 を 0.12 秒・横 0.92 → 1.00 を 0.20 秒・線は真ん中から両端へ 0.16 秒・字は 0.08 秒から 0.16 秒で左から（どれも減速）/
	//         入り終わって 1.6 秒留まる / 出る = 0.20 秒（加速）で濃さ 1 → 0・横 1.00 → 0.96
	FH4KnLook H4KnLookAt(float T, bool bExit = true)
	{
		FH4KnLook L;
		L.Ag = H4EaseO(T / 0.12f); L.Sx = 0.92f + 0.08f * H4EaseO(T / 0.20f); L.K = H4EaseO(T / 0.16f); L.Wp = H4EaseO((T - 0.08f) / 0.16f);
		if (bExit && T >= 1.80f) { const float E = H4EaseI((T - 1.80f) / 0.20f); L.Ag *= 1.f - E; L.Al = 1.f - E; L.At = 1.f - E; L.Sx = 1.f - 0.04f * E; }
		return L;
	}
	// 入れ替え = 古い方は 0.12 秒（減速）で 6 px 上へ動きながら消え、横の大きさ 0.94 へ（B = 入れ替えた瞬間の姿）
	FH4KnLook H4KnLookOld(const FH4KnLook& B, float U, float K)
	{
		FH4KnLook L = B;
		const float E = H4EaseO(U / 0.12f);
		L.Ag *= 1.f - E; L.Al *= 1.f - E; L.At *= 1.f - E;
		L.Sx = B.Sx + (0.94f - B.Sx) * E; L.Dy = -6.f * K * E;
		return L;
	}
	// 板の線の層（3 つ割り = 左の端 0〜70・右の端 370〜440 は伸ばさない）を、真ん中から Kr の割合だけ描く（入る時に線が真ん中から両端へ伸びる）
	void H4KnLines(float X, float Y, float Wd, float Hd, float Kr, const FLinearColor& Tint)
	{
		using namespace XGearCCHudPartsGen;
		const int32 Ix = H4I_kill_notice;
		if (!GL || Kr <= 0.001f || Tint.A <= 0.005f) { return; }
		const float Tw = H4W[Ix], Th = H4H[Ix], Ky = Hd / FMath::Max(1.f, Th), Cap = 70.f, Cw = Cap * Ky;
		const float Cx = X + Wd * 0.5f, Hw = Wd * 0.5f * FMath::Clamp(Kr, 0.f, 1.f), V0 = Cx - Hw, V1 = Cx + Hw;
		const float Sx[4] = { X, X + Cw, X + Wd - Cw, X + Wd };   // 画面の区切り
		const float Su[4] = { 0.f, Cap, Tw - Cap, Tw };          // 絵の区切り
		for (int32 s = 0; s < 3; ++s)
		{
			const float A = FMath::Max(Sx[s], V0), B = FMath::Min(Sx[s + 1], V1);
			if (B - A <= 0.01f || Sx[s + 1] - Sx[s] <= 0.01f) { continue; }
			const float Ka = (A - Sx[s]) / (Sx[s + 1] - Sx[s]), Kb = (B - Sx[s]) / (Sx[s + 1] - Sx[s]);
			FXGearCCHudPlate P; P.Pos = FVector2f(A, Y); P.Size = FVector2f(B - A, Hd); P.Style = 2; P.Tex = H4LineNm(TEXT("kill_notice"), Ix); P.Tint = Tint;
			P.Uv = FVector4f((Su[s] + (Su[s + 1] - Su[s]) * Ka) / Tw, 0.f, (Su[s] + (Su[s + 1] - Su[s]) * Kb) / Tw, 1.f);
			GL->Plates.Add(P);
		}
		++GH4N[0];
	}
	// 板 + 字（名前 = 敵のチームの色・字の種類 4 = Chakra Petch Bold Italic 30 px / 続き = 白・日本語の太字）。字の並びの中心 = 板の中心・名前との間 14 px。
	//   板の幅 = 字の幅 + 124 px・高さ 60 px（1080p で等倍）。Cx, Cy = 板の真ん中（画面の画素）・K = 高さ / 1080
	void H4KnDraw(UCanvas* C, float Cx, float Cy, float K, const FString& Name, const FLinearColor& NameCol, const FString& Suf, float SufPx, const FH4KnLook& L)
	{
		using namespace XGearCCHudPartsGen;
		if (!GL || (L.Ag <= 0.005f && L.Al <= 0.005f && L.At <= 0.005f)) { return; }
		const float PxN = 30.f * K, PxS = SufPx * K, Gap = Name.IsEmpty() ? 0.f : 14.f * K;
		const int32 Fj = FMath::Clamp(GXGearCCH4KillJpFace, 0, 5);
		GFaceForce = 4;
		const float Wn = Name.IsEmpty() ? 0.f : LTextW(C, XGearCCCfg::HudFont(), Name, PxN / KPx);
		GFaceForce = Fj;
		const float Ws = LTextW(C, XGearCCCfg::HudFont(), Suf, PxS / KPx);
		GFaceForce = -1;
		const float Tw = Wn + Gap + Ws;
		const float W0 = FMath::Max(140.f * K, FMath::RoundToFloat(Tw + 124.f * K)), Hd = FMath::RoundToFloat(60.f * K), Wd = W0 * L.Sx;
		const float X = (L.Sx >= 0.999f) ? FMath::RoundToFloat(Cx - Wd * 0.5f) : Cx - Wd * 0.5f, Y = FMath::RoundToFloat(Cy + L.Dy - Hd * 0.5f);   // 留まる間は整数の画素
		{
			const float Pd = GH4DarkOv;
			GH4DarkOv = FMath::Clamp(GXGearCCH4KillDark, 0.f, 1.f);   // README: 暗い色 28 %（後ろが何でも字が読めるように）
			H4Glass(TEXT("kill_notice"), H4I_kill_notice, X, Y, Wd, Hd, L.Ag, 70.f, 70.f, false, false);
			GH4DarkOv = Pd;
		}
		H4KnLines(X, Y, Wd, Hd, L.K, FLinearColor(1.f, 1.f, 1.f, L.Al));
		if ((GXGearCCHudAuditBad & 64) != 0 && L.Ag > 0.5f) { LTile(C, X + Wd + 6.f * K, Y + 10.f * K, 26.f * K, Hd - 20.f * K, FLinearColor(1.f, 0.22f, 0.18f, 0.60f)); }   // 🔴 直し 5: U-1 の陰性対照（板の外へはみ出す赤い四角）
		if (L.At > 0.005f && L.Wp > 0.001f)
		{
			const float Xt = FMath::RoundToFloat(X + Wd * 0.5f - Tw * 0.5f), Yc = Y + Hd * 0.5f;
			const float Pc = GTextClipX1;
			const bool Pe = GTextNoEdge;
			GTextNoEdge = (GXGearCCH4KillEdge == 0);   // 🔴 直し 2: 見本 = 縁なし
			GTextClipX1 = (L.Wp < 0.999f) ? FMath::Max(0.5f, Xt + Tw * L.Wp) : 0.f;   // 左から拭き出す
			if (!Name.IsEmpty()) { GFaceForce = 4; H4Text(C, Xt, Yc, Name, FLinearColor(NameCol.R, NameCol.G, NameCol.B, L.At), PxN, 0); }
			GFaceForce = Fj;
			H4Text(C, Xt + Wn + Gap, Yc, Suf, FLinearColor(1.f, 1.f, 1.f, L.At), PxS, 0);
			GFaceForce = -1;
			GTextClipX1 = Pc;
			GTextNoEdge = Pe;
		}
	}
	// 撃破の知らせの状態（本物）: 今の 1 つと、入れ替えで出る古い方。時刻 = 動きの時計（実時間 ÷ xgear.CCH4MotionSlow）
	struct FH4KnItem { FString Name; int32 Team = -1; float T0 = 0.f, TL = 0.f; FH4KnLook LAt; };
	FH4KnItem GKnCur, GKnOld;
	bool bGKnCur = false, bGKnOld = false;
	TWeakObjectPtr<AXGearCCPawn> GKnPawn;
	int32 GKnPrevKills = -1, GKnPend = 0;
	float GKnLastRowT = -1e9f, GKnPendT = -1.f, GKnLogT = -99.f;
	int32 GKnN[4] = { 0, 0, 0, 0 };   // 記録: 出した・入れ替えた・名前が届かず捨てた・手柄の数
	void H4KnStart(const FString& Name, int32 Team, float Now)
	{
		if (bGKnCur && Now - GKnCur.T0 < 2.f)   // まだ出ている = 入れ替え（中央にはいつも 1 つ）
		{
			GKnOld = GKnCur; GKnOld.TL = Now; GKnOld.LAt = H4KnLookAt(Now - GKnCur.T0); bGKnOld = true; ++GKnN[1];
		}
		GKnCur.Name = Name; GKnCur.Team = Team; GKnCur.T0 = Now; bGKnCur = true; ++GKnN[0];
	}
}

void AXGearCCHUD::H4BandPush(int32 Kind, const FString& A, const FString& B, bool bOwn)
{
	if (GXGearCCH4Motion == 0 || A.IsEmpty()) { return; }
	const float Now = GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f;
	for (FH4BandItem& It : GBandQ)
	{
		if (It.Kind == Kind) { It.A = A; It.B = B; It.bOwn = bOwn; It.Pushed = Now; ++GBandN[1]; UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 待ちの同じ種類 %d を入れ替えた: %s%s"), Kind, *A, *B); return; }
	}
	FH4BandItem N; N.Kind = Kind; N.A = A; N.B = B; N.bOwn = bOwn; N.Pushed = Now;
	GBandQ.Add(N);
	++GBandN[0];
	while (GBandQ.Num() > 2) { UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 待ちが 2 を越えた = いちばん古い %s を捨てた"), *GBandQ[0].A); GBandQ.RemoveAt(0); ++GBandN[2]; }
	UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 足した: 種類 %d「%s%s」（%s）・待ち %d"), Kind, *A, *B, bOwn ? TEXT("自チームの色") : TEXT("白"), GBandQ.Num());
}

void AXGearCCHUD::H4CenterBand(const FString& A, const FString& B, bool bOwn, float Hold)
{
	if (GXGearCCH4Motion == 0) { return; }
	GBandC.A = A; GBandC.B = B; GBandC.bOwn = bOwn; GBandC.T0 = GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f;
	GBandCHold = Hold;
	bGBandC = true;
	UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 真ん中の帯: 「%s%s」（保つ %.2f 秒・遅く %.1f）"), *A, *B, Hold, H4Slow());
}

bool AXGearCCHUD::H4BandDraw(float Cy, const FString& A, const FString& B, const FLinearColor& Ca, float T, float Hold, float HalfLine)
{
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, Cx = W * 0.5f;
	const float Th = 0.62f + Hold, Tend = Th + 0.24f;   // 🔴 直し 2: 出ていく = 字 0.06 秒 → 0.08 秒から線と板 0.14 秒（見本の実測）
	if (T >= Tend) { return false; }
	if (T < 0.f) { return true; }
	const float OutTxt = 1.f - FMath::Clamp((T - Th + 0.01f) / 0.07f, 0.f, 1.f);   // 🔴 直し 13: 見本 = 3.85〜3.93 秒で直線に薄れる
	const float OutAll = 1.f - H4EaseI((T - Th - 0.09f) / 0.15f), RingK = 1.f - FMath::Clamp((T - Th - 0.09f) / 0.06f, 0.f, 1.f);   // 🔴 直し 10（30 fps のコマ）: 見本 = 線は 0.09 秒まで全長 → 0.15 秒で縮む・端の丸は縮み始めの 0.06 秒で消える
	//   // 🔴 直し 6: 見本 = 線は 0.12 秒まで全長 → 0.10 秒で一気に縮む
	// ① 上下の線（真ん中から伸びる・下は 1 コマ遅れ）+ 真ん中の切り欠き + 端の節の丸
	const float L1 = H4EaseO(T / 0.17f) * OutAll, L2 = H4EaseO((T - 0.033f) / 0.17f) * OutAll;   // 🔴 直し 6: 見本 = 0.17 秒で伸びる
	const float Ty = Cy - 52.f * K, By = Cy + 52.f * K, Th1 = FMath::Max(1.f, 3.6f * K);   // 🔴 直し 3: 見本の線 = 4 px
	const FLinearColor Lc(0.90f, 0.94f, 1.f, 0.95f);
	// 🔴 直し 13: 端の丸 = 内側（線とつながる側）を中心に左右へ伸びる弧 = 出る時は線から回り込み、出ていく時は外側の半分から消える（見本）
	auto CArc = [&](float Ax, float Ay, float Ang0, float Fr, float Rn)
	{
		if (Fr <= 0.002f) { return; }
		const int32 Ns = FMath::Max(4, FMath::CeilToInt(32.f * Fr));
		const float Sp = UE_PI * Fr, Da = 2.f * Sp / float(Ns);
		for (int32 k = 0; k < Ns; ++k)
		{
			const float A0 = Ang0 - Sp + Da * float(k) - (k > 0 ? Da * 0.3f : 0.f), A1 = Ang0 - Sp + Da * float(k + 1) + (k < Ns - 1 ? Da * 0.3f : 0.f);
			LLine(nullptr, Ax + FMath::Cos(A0) * Rn, Ay + FMath::Sin(A0) * Rn, Ax + FMath::Cos(A1) * Rn, Ay + FMath::Sin(A1) * Rn, Lc, Th1 * 0.85f);
		}
	};
	auto Rule = [&](float Y, float Kx, float Dir)
	{
		if (Kx <= 0.002f) { return; }
		const float Hw = HalfLine * K * Kx, Nw = FMath::Min(Hw, 22.f * K), Nd = 18.f * K * Dir;   // 🔴 直し 3: 切り欠き = 見本の幅 44 × 深さ 18
		LLine(nullptr, Cx - Hw, Y, Cx - Nw, Y, Lc, Th1); LLine(nullptr, Cx + Nw, Y, Cx + Hw, Y, Lc, Th1);
		LLine(nullptr, Cx - Nw, Y, Cx, Y + Nd * (Nw / (22.f * K)), Lc, Th1); LLine(nullptr, Cx, Y + Nd * (Nw / (22.f * K)), Cx + Nw, Y, Lc, Th1);
		if (Kx > 0.95f && RingK > 0.f)   // 🔴 直し 13（30 fps のコマ）: 見本 = 丸は線が伸びきった時（0.63〜0.67 秒）に一気に出る（前 = 6 割で描き始めた）
		{
			const float Fr = FMath::Clamp((Kx - 0.95f) / 0.05f, 0.f, 1.f) * RingK, Rn = 10.f * K;   // 🔴 直し 7: 見本 = 端の丸は C 字に描かれて閉じ・出ていく時に C 字に開く（半径 10）
			CArc(Cx - Hw - Rn, Y, 0.f, Fr, Rn);
			CArc(Cx + Hw + Rn, Y, UE_PI, Fr, Rn);
		}
	};
	Rule(Ty, L1, 1.f);
	Rule(By, L2, -1.f);
	// ② 板（0.30〜0.42 秒・横 0.94 → 1.0 倍・下にすりガラス）= band_plate（形の行 24〜160 = 2 倍の絵）を高さ 72 画素へ
	const float Pk = H4EaseO((T - 0.30f) / 0.12f) * OutAll;
	const float PwFull = (HalfLine * 2.f - 36.f) * K;   // 🔴 直し 8: 見本 = 板は 30 px 広い
	if (Pk > 0.01f && H4I_band_plate >= 0)
	{
		const float Sc = (72.f * K) / 136.f, Pw = PwFull * (0.94f + 0.06f * Pk);
		if (GXGearCCH4BandGlass != 0)
		{
			const float PrevDim = GH4Dim;
			GH4Dim = FMath::Max(GH4Dim, FMath::Clamp(GXGearCCH4BandDark, 0.f, 0.95f));   // 🔴 直し 2: 帯の板だけ暗い紺へ
			H4Part3(TEXT("band_plate"), H4I_band_plate, Cx - Pw * 0.5f, Cy - 92.f * Sc, Pw, H4H[H4I_band_plate] * Sc, 110.f, 110.f, Pk);
			GH4Dim = PrevDim;
		}
		else   // 🔴 直し 7・8: 見本 = ぼかさない暗い半透明の板（線の間の明るさ 64 → 39 = 約 4 割暗く）+ 板の線は淡い灰・9 px 下
		{
			const float Yp = Cy - 92.f * Sc + 9.f * K, Hp = H4H[H4I_band_plate] * Sc, Mg = 110.f / FMath::Max(1.f, H4W[H4I_band_plate]);
			FXGearCCHudPlate Pd; Pd.Pos = FVector2f(Cx - Pw * 0.5f, Yp); Pd.Size = FVector2f(Pw, Hp); Pd.Style = 3; Pd.Axis = 0; Pd.Margin = FVector4f(Mg, 0.f, Mg, 0.f);
			Pd.Tex = H4Nm(TEXT("band_plate"), TEXT("_mask")); Pd.Tint = FLinearColor(0.003f, 0.0045f, 0.008f, 0.60f * Pk);   /* 🔴 直し 9: 線形の #0A0E16（Slate の色は線形 = 0.039 は画面で 56 の灰紺だった）*/
			GL->Plates.Add(Pd);
			H4Lines(TEXT("band_plate"), H4I_band_plate, Cx - Pw * 0.5f, Yp, Pw, Hp, FLinearColor(0.30f, 0.32f, 0.36f, 0.85f * Pk), 110.f, 110.f, false, false);   /* 🔴 直し 9: 線形の灰（画面で約 150）*/
		}
	}
	// ③ 字（0.45〜0.62 秒・左から開く）= 主（32 px）+ 添え（22 px・淡い灰）
	const float Rv = FMath::Clamp((T - 0.43f) / 0.08f, 0.f, 1.f);   /* 🔴 直し 8: 添えの字も早く（見本）*/   // 🔴 直し 5: 見本 = 0.11 秒で開く
	if (Rv > 0.f && OutTxt > 0.01f)
	{
		const float PxA = 38.f * K, PxB = 25.f * K, Gap = 3.f * K;   /* 🔴 直し 13: 見本の高さ 36 / UE 38 */   // 🔴 直し 2: 見本 = 主 約 1.25 倍・添え 約 1.15 倍
		const float Wa = H3TextW(Canvas, A, PxA), Wb = B.IsEmpty() ? 0.f : H3TextW(Canvas, B, PxB);
		const float X0 = Cx - (Wa + (Wb > 0.f ? Gap + Wb : 0.f)) * 0.5f;
		const int32 Na = A.Len(), Nb = B.Len(), Nn = FMath::CeilToInt(Rv * float(Na + Nb));
		GTextBold = GXGearCCH4BandBold != 0;   // 🔴 直し 2: 主の字 = 太字（見本）
		H4Text(Canvas, X0, Cy, A.Left(FMath::Min(Nn, Na)), FLinearColor(Ca.R, Ca.G, Ca.B, OutTxt), PxA, 0);
		GTextBold = false;
		if (Nn > Na && Nb > 0) { H4Text(Canvas, X0 + Wa + Gap, Cy + 2.f * K, B.Left(Nn - Na), FLinearColor(0.78f, 0.82f, 0.88f, OutTxt), PxB, 0); }
	}
	// ④ 斜線（板の左右）= 🔴 直し 10（見本を 30 fps のコマで測った）: 出たままでなく約 1 秒ごとの脈 = 右が 0.46 秒から・左は 0.10 秒後・上り 0.22・下り 0.24 秒。
	//    字が消える 0.40 秒前より後には始めない（見本 = 字が消える時には斜線は無い）/ 位置 = 中心から 369 px（前 = 388・399 px = 外寄り）/ 色は灰（前 = 白）
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const float Dir = Side == 0 ? -1.f : 1.f;
		for (int32 i = 0; i < 3; ++i)
		{
			float Pu = 0.f;
			for (int32 p = 0; p < 12; ++p)
			{
				const float P0 = 0.46f + 0.98f * float(p) + (Side == 0 ? 0.10f : 0.f) + 0.03f * float(i);
				if (P0 > Th - 0.40f) { break; }
				const float Up = T - P0;
				if (Up > 0.f && Up < 0.46f) { Pu = FMath::Max(Pu, Up < 0.22f ? H4EaseO(Up / 0.22f) : 1.f - H4EaseI((Up - 0.22f) / 0.24f)); }
			}
			Pu *= OutTxt;
			if (Pu <= 0.01f) { continue; }
			const float Xs = Cx + Dir * (PwFull * 0.5f + (36.f + 18.f * float(i)) * K) - (Dir < 0.f ? 10.f * K : 9.f * K);
			H4Slash(Canvas, Xs, Cy - 21.f * K, 8.4f * K, 42.f * K, 17.f * K, Dir, FLinearColor(0.80f, 0.84f, 0.90f, 0.85f * Pu));
		}
	}
	return true;
}

void AXGearCCHUD::DrawH4Band(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	if (!GL || !Me || GXGearCCH4Motion == 0) { return; }
	const float Now = GetWorld()->GetRealTimeSeconds(), K = Canvas->ClipY / 1080.f;
	// 見本の口（値を変えた時に 1 回）
	if (GXGearCCH4BandMock != GBandMockLast)
	{
		GBandMockLast = GXGearCCH4BandMock;
		switch (GXGearCCH4BandMock)
		{
		case 1: H4BandPush(1, TEXT("レリック出現"), TEXT("・東の門"), false); break;
		case 2: H4BandPush(1, TEXT("レリック出現"), TEXT("・西の門"), false); break;
		case 3: H4BandPush(2, TEXT("レリックを確保"), TEXT("・味方"), true); break;
		case 4: H4BandPush(2, TEXT("レリックを奪われた"), TEXT("・敵"), false); break;
		case 5: H4BandPush(4, TEXT("コアを制圧"), TEXT("・味方"), true); break;
		case 6: H4BandPush(4, TEXT("コアを奪われた"), TEXT("・敵"), false); break;
		case 7: H4BandPush(5, TEXT("サブ拠点 1 を制圧"), TEXT("・味方"), true); break;
		case 8: H4BandPush(7, TEXT("可動橋が倒れる"), FString(), false); break;
		case 9: H4BandPush(8, TEXT("終盤の暗闇"), FString(), false); break;
		default: break;
		}
	}
	// 待ちで 10 秒を越えた物は捨てる（古い知らせを今の事として出さない）
	for (int32 i = GBandQ.Num() - 1; i >= 0; --i) { if (Now - GBandQ[i].Pushed > 10.f) { UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 待ちで 10 秒を越えた = %s を捨てた"), *GBandQ[i].A); GBandQ.RemoveAt(i); ++GBandN[2]; } }
	const bool bBlock = GH4RespTop || XGearCCCfg::StoreOpen();   // リスポーン待ちの画面・R の画面の間は始めない
	if (!bGBandCur && GBandQ.Num() > 0 && !bBlock)
	{
		GBandCur = GBandQ[0];
		GBandQ.RemoveAt(0);
		GBandCur.T0 = Now;
		bGBandCur = true;
		++GBandN[3];
		UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 出した: 種類 %d「%s%s」・待ちから %.2f 秒・残りの待ち %d・遅く %.1f"), GBandCur.Kind, *GBandCur.A, *GBandCur.B, Now - GBandCur.Pushed, GBandQ.Num(), H4Slow());
	}
	if (bGBandCur && bBlock)   // 出ている間に倒れた・R の画面を開いた = 描かない（時間は進む = 開けた時にまだ保つ間なら続きから）
	{
		if ((Now - GBandCur.T0) / H4Slow() > 0.62f + FMath::Clamp(GXGearCCH4BandHold, 0.5f, 10.f) + 0.24f) { bGBandCur = false; }
	}
	else if (bGBandCur)
	{
		FXGearCCHudList Hidden;   // 🔴 段 H 直し 1: 全体の地図の間は帯を捨てる一覧へ描く（見本 = 上の得点と体力の板だけ・帯の時間は進む）
		FTopLayer Tl(XGearCCCfg::MapOpen() ? &Hidden : &HudListTop);
		const FLinearColor Co = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team);
		const FLinearColor Ca = GBandCur.bOwn ? Lift(Co, 0.85f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f);   // 🔴 直し 6: 見本 = 味方の出来事も白に近い
		if (!H4BandDraw(298.f * K, GBandCur.A, GBandCur.B, Ca, (Now - GBandCur.T0) / H4Slow(), FMath::Clamp(GXGearCCH4BandHold, 0.5f, 10.f), 330.f)) { bGBandCur = false; }
	}
	if (bGBandC)   // 真ん中の帯（出撃）= いちばん上の層（リスポーン待ちの画面の上）
	{
		FTopLayer Tc(&HudListStore);
		const FLinearColor Co = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team);
		const FLinearColor Ca = GBandC.bOwn ? Lift(Co, 0.85f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f);   // 🔴 直し 6: 見本 = 出撃の字は白
		if (!H4BandDraw((640.f + GXGearCCResp4RingDY) * K, GBandC.A, GBandC.B, Ca, (Now - GBandC.T0) / H4Slow(), GBandCHold, 330.f)) { bGBandC = false; }   // 🔴 直し 3: 輪の中心（見本 y 639）/ 🔴 HUD4g: 輪の組と一緒に下へ
	}
	if (Now - GBandLogT >= 10.f)
	{
		GBandLogT = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-H4BAND] 記録: 足した %d・入れ替えた %d・捨てた %d・出した %d ｜ 今 %s・待ち %d"), GBandN[0], GBandN[1], GBandN[2], GBandN[3], bGBandCur ? *GBandCur.A : TEXT("無し"), GBandQ.Num());
	}
}

// 🔴 HUD4f（Ric 2026-12-16・docs/94 §2.24）: 撃破の知らせ = 自分が敵を倒した時（撃破の手柄が自分に付いた時 = 成績の撃破 CCStats.Kills が増えた時・持ち主だけに配る）、
//   画面の中央・照準の中心 + 72 px（1080p）に「敵の名前 撃破」。名前 = 撃破の列（KillFeed）の自分の行の倒された側（届くまで 1 秒待つ）。続けて倒した = 新しい方で入れ替える。
//   R のストア・M の全体図・リスポーン待ちの画面の間は出さない（ほかの知らせと同じ = 時間は進む）
void AXGearCCHUD::DrawH4KillNotice(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	if (!GL || !Me || !G || GXGearCCH4KillNotice == 0 || GXGearCCH4Motion == 0) { return; }
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, NowR = GetWorld()->GetRealTimeSeconds(), Now = NowR / H4Slow();
	auto NetNm = [this]() -> const TCHAR* { return GetNetMode() == NM_Client ? TEXT("クライアント") : (GetNetMode() == NM_Standalone ? TEXT("1 人") : TEXT("サーバー")); };   // 記録の行だけ（毎フレームの文字の操作をしない）
	// ① 手柄を数える（見本の場面の間も数える）
	const int32 Kc = int32(Me->CCStats.Kills);
	if (GKnPawn.Get() != Me)
	{
		GKnPawn = Me; GKnPrevKills = Kc; GKnPend = 0; GKnPendT = -1.f; GKnLastRowT = -1e9f; bGKnCur = bGKnOld = false;
		for (const FXGearCCKillRow& Rw : G->KillFeed) { if (Rw.Killer == Me->NameTag) { GKnLastRowT = FMath::Max(GKnLastRowT, Rw.Time); } }   // 前からの行は使わない
	}
	if (Kc > GKnPrevKills) { GKnPend += Kc - GKnPrevKills; GKnN[3] += Kc - GKnPrevKills; if (GKnPendT < 0.f) { GKnPendT = NowR; } }
	GKnPrevKills = Kc;
	if (GKnPend > 0)
	{
		const FXGearCCKillRow* Rw = nullptr;
		for (int32 i = G->KillFeed.Num() - 1; i >= 0; --i) { const FXGearCCKillRow& Q = G->KillFeed[i]; if (Q.Killer == Me->NameTag && int32(Q.KillerTeam) == int32(Me->Team) && Q.Time > GKnLastRowT + 0.0001f) { Rw = &Q; break; } }
		if (Rw)
		{
			GKnLastRowT = Rw->Time;
			const bool bRep = bGKnCur && Now - GKnCur.T0 < 2.f;
			H4KnStart(Rw->Victim, int32(Rw->VictimTeam), Now);
			UE_LOG(LogTemp, Warning, TEXT("[CC-H4KILL] 撃破の知らせ: 出した「%s 撃破」（%s・手柄 +%d = 撃破 %d・撃破の列の時刻 %.2f・届くまで %.2f 秒・入れ替え %d）"), *Rw->Victim, NetNm(), GKnPend, Kc, Rw->Time, NowR - GKnPendT, bRep ? 1 : 0);
			GKnPend = 0; GKnPendT = -1.f;
		}
		else if (NowR - GKnPendT > 1.f)
		{
			++GKnN[2];
			UE_LOG(LogTemp, Warning, TEXT("[CC-H4KILL] 🔴 撃破の知らせ: 手柄 +%d（撃破 %d）の撃破の列の行が 1 秒で届かなかった = 出さない（%s）"), GKnPend, Kc, NetNm());
			GKnPend = 0; GKnPendT = -1.f;
		}
	}
	// ② 描く物 = 今（A）と入れ替えで出る古い方（B）
	const FLinearColor Ce = XGearCCCfg::Hud4TeamColor(1 - Me->Team, Me->Team);
	FString An, Bn; FLinearColor Ac = Ce, Bc = Ce; FH4KnLook Al, Bl; bool bA = false, bB = false;
	if (GXGearCCH4KillMock >= 1)
	{
		// 見本の場面: 1 = SABLE を 3 秒ごと / 2 = 見本の動画の流れ（0 秒 SABLE → 1.20 秒 VESPER で入れ替え = 見本の動画のコマ 37・96）を 4 秒ごと
		const float Cyc = (GXGearCCH4KillMock >= 2) ? 4.f : 3.f;
		const float Tm = (GXGearCCH4KillAt >= 0.f) ? GXGearCCH4KillAt : FMath::Fmod(Now, Cyc);
		if (GXGearCCH4KillMock >= 2 && Tm >= 1.20f)
		{
			An = TEXT("VESPER"); Al = H4KnLookAt(Tm - 1.20f); bA = Tm - 1.20f < 2.f;
			if (Tm - 1.20f < 0.12f) { Bn = TEXT("SABLE"); Bl = H4KnLookOld(H4KnLookAt(1.20f), Tm - 1.20f, K); bB = true; }
		}
		else { An = TEXT("SABLE"); Al = H4KnLookAt(Tm); bA = Tm < 2.f; }
	}
	else
	{
		if (bGKnCur) { const float T = Now - GKnCur.T0; if (T >= 2.f) { bGKnCur = false; } else { An = GKnCur.Name; Ac = XGearCCCfg::Hud4TeamColor(GKnCur.Team, Me->Team); Al = H4KnLookAt(T); bA = true; } }
		if (bGKnOld) { const float U = Now - GKnOld.TL; if (U >= 0.12f) { bGKnOld = false; } else { Bn = GKnOld.Name; Bc = XGearCCCfg::Hud4TeamColor(GKnOld.Team, Me->Team); Bl = H4KnLookOld(GKnOld.LAt, U, K); bB = true; } }
	}
	// ③ 出さない間（時間は進む）
	const bool bBlock = GH4RespTop || XGearCCCfg::StoreOpen() || XGearCCCfg::MapOpen();
	if ((bA || bB) && !bBlock)
	{
		FTopLayer Tl(&HudListTop);
		const float Cx = W * 0.5f, Cy = H * 0.5f + GXGearCCH4KillY * K;
		if (bB) { H4KnDraw(Canvas, Cx, Cy, K, Bn, Bc, TEXT("撃破"), 26.f, Bl); }
		if (bA) { H4KnDraw(Canvas, Cx, Cy, K, An, Ac, TEXT("撃破"), 26.f, Al); }
	}
	if (NowR < GKnLogT - 11.f) { GKnLogT = -99.f; }
	if (NowR - GKnLogT >= 10.f)
	{
		GKnLogT = NowR;
		UE_LOG(LogTemp, Warning, TEXT("[CC-H4KILL] 記録（%s）: 手柄 %d・出した %d・入れ替えた %d・名前が届かず捨てた %d ｜ 今 %s・見本 %d・止めた時刻 %.2f・出さない間 %d"), NetNm(), GKnN[3], GKnN[0], GKnN[1], GKnN[2],
		       bA ? *An : TEXT("無し"), GXGearCCH4KillMock, GXGearCCH4KillAt, bBlock ? 1 : 0);
	}
}

static int32 GXGearCCResp4V4 = 1;
static int32 GXGearCCResp4Sweep = 1;   // 🔴 HUD4c 2（ディレクターの訂正）: 見本 v3・v4 に在る = 既定 1（前の版の「見本に無い」は読み違い）
static FAutoConsoleVariableRef CVarXGearCCResp4Sweep(TEXT("xgear.CCResp4Sweep"), GXGearCCResp4Sweep, TEXT("CC HUD4c 2: 残り 5.00 秒で輪を 1 周する白い光（1 = 既定 = 見本 v3・v4 / 0 = 描かない）。0.35 秒・真上から時計回り・ease-in-out・白い頭 + 尾 0.54 rad（6 つ 0.9 → 0.15）・強さ sin(π × 進み)・太さ 4.2 px・半径 111"));
static float GXGearCCResp4SweepK = 1.f;
static FAutoConsoleVariableRef CVarXGearCCResp4SweepK(TEXT("xgear.CCResp4SweepK"), GXGearCCResp4SweepK, TEXT("CC HUD4c 2: 輪を回る白い光の強さの倍率（既定 1 = 仕様の白 = 頭 1.0・尾 0.9〜0.15 / 0.3 前後 = 見本の動画の明るさ〔動く細い線は動画の圧縮で薄くなる〕）"));
static float GXGearCCResp4BlinkPeriod = 2.0f;
static FAutoConsoleVariableRef CVarXGearCCResp4BlinkPeriod(TEXT("xgear.CCResp4BlinkPeriod"), GXGearCCResp4BlinkPeriod, TEXT("CC HUD4c 1（Ric 2026-12-16・docs/94 §2.22）: 見出し「倒されました」の点滅の周期（秒・既定 2.0 = sine で 1 往復）。最も暗い時 = xgear.CCResp4BlinkMin（🔴 HUD4e: 既定 0.20・下段は xgear.CCResp4SubBlinkMin へ分けた）"));
// 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23）:「倒されました」の光のにじみ（Ric の言う「パーティクル」= 字の後ろの光のにじみ・絵に粒は無い）を控えめに・字そのものを点滅
static float GXGearCCResp4GlowK = 0.35f;
static FAutoConsoleVariableRef CVarXGearCCResp4GlowK(TEXT("xgear.CCResp4GlowK"), GXGearCCResp4GlowK, TEXT("CC HUD4e: 見出し「倒されました」の後ろの光のにじみの強さの最大（既定 0.35 = 前の 0.35 倍 / 1 = 前）"));
static float GXGearCCResp4GlowSwing = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCResp4GlowSwing(TEXT("xgear.CCResp4GlowSwing"), GXGearCCResp4GlowSwing, TEXT("CC HUD4e: 光のにじみの点滅の振れ幅 = 字の振れ幅に対する比（既定 0.5 = 字の半分・同じ位相 / 1 = 前 = 字と同じ）"));
static float GXGearCCResp4SubBlinkMin = 0.35f;
static FAutoConsoleVariableRef CVarXGearCCResp4SubBlinkMin(TEXT("xgear.CCResp4SubBlinkMin"), GXGearCCResp4SubBlinkMin, TEXT("CC HUD4e: 下段「リスポーンします」の点滅の最も暗い時（既定 0.35 = 前のまま。見出しは xgear.CCResp4BlinkMin = 0.20 へ分けた）"));
static float GXGearCCResp4BlinkAt = -1.f;
static FAutoConsoleVariableRef CVarXGearCCResp4BlinkAt(TEXT("xgear.CCResp4BlinkAt"), GXGearCCResp4BlinkAt, TEXT("CC HUD4e（撮る）: 見出しと下段の点滅の位相を止める（1 = 最も明るい・0 = 最も暗い・既定 −1 = 動く）"));
static float GXGearCCResp4MockAt = -1.f;
static FAutoConsoleVariableRef CVarXGearCCResp4MockAt(TEXT("xgear.CCResp4MockAt"), GXGearCCResp4MockAt, TEXT("CC HUD4e（撮る）: 見本の場面の流し（xgear.CCResp4MockRun 1）の時刻を止める（秒・0〜12.5 = 10 秒の秒読み → 出撃。8.85 = 残り 1.15 秒・既定 −1 = 動く）"));
static FAutoConsoleVariableRef CVarXGearCCResp4V4(TEXT("xgear.CCResp4V4"), GXGearCCResp4V4, TEXT("CC HUD4b 段 G2（Ric 2026-12-15）: リスポーンの秒読み v4（残り 5 秒から小数 2 桁・外の輪・節の線が外へ・光が 1 周・目盛り 5 本・0 で止まって溶けて出撃の帯）。1 = 既定 / 0 = 段 C の秒読み"));
namespace
{
	float GRespDecT = -1.f;    // 残り 5.00 秒を越えた時刻（実時間・小数が入る瞬間）
	bool bGRespBand = false;   // この出撃で真ん中の帯を出した
	bool bGRespPlateLog = false;   // 🔴 HUD4f: この倒れで倒された時の札の行を出した
	int32 GRespSweepLog = 0;   // 🔴 HUD4c 2: この倒れで輪を回る光の行を出した（1 = 始め・2 = 終わり）
	float GRespTitleBlink = 1.f;   // 🔴 HUD4c 1: 見出しの点滅の今の明るさ（記録の行）
}

void AXGearCCHUD::DrawH4Respawn(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// 🔴 HUD4 段 C（Ric 2026-12-14・docs/94 §2.17・hud4_respawn の README と layout.json）: リスポーン待ちの画面 = 上の層。
	//   重ねる順（下から）= 試合の画と残さない HUD（主の一覧 = 自分のパネル・技・地図・照準）→ 後ろのぼかし（xgear.CCResp4Blur）→ 暗い板（plate・xgear.CCResp4Plate）→ 字と輪
	//   → 残す HUD（上の得点・味方の列と撃破の札・右上のストア = この後に上の層へ描く・すりガラスは板の暗さを足す）。待ちの間もストアは R で開ける（ストアの画面は更に上）。
	//   動き（layout.json の motion）= ぼかしと暗さ 300 ms → 見出し 1.06 → 1.0 倍 250 ms → 輪・線・台を 60 ms ずつずらして 220 ms → 下段 / 数が替わる = 1.10 → 1.0 倍 160 ms /
	//   弧 = 残りに合わせて等速 / 下段 = sine 1.6 秒に 1 往復・100 % ↔ 35 %（口 xgear.CCResp4BlinkSec・CCResp4BlinkMin）/ 出撃 = 250 ms（ease-in）で消える
	using namespace XGearCCHudPartsGen;
	GH4RespTop = false;
	GH4RespDim = 0.f;
	if (!GL || XGearCCCfg::Resp4() == 0) { RespT0 = -1.f; RespEndT = -1.f; return; }
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f;
	const float NowR = GetWorld()->GetRealTimeSeconds();
	const int32 Mock = XGearCCCfg::HudMock();
	const bool bMock3 = Mock == 3 || Mock == 4;   // 見本の場面（3 = REON のジャマーに倒された / 4 = 倒した相手が居ない = 落下など・どちらも残り 7 / 10 秒）
	const bool bDeadNow = (Me->bDead && G->Phase != EXGearCCPhase::Ended) || bMock3;
	if (bDeadNow) { if (RespT0 < 0.f) { RespT0 = NowR; RespLastN = -1; GRespDecT = -1.f; bGRespBand = false; GRespSweepLog = 0; bGRespPlateLog = false; } RespEndT = -1.f; }
	else if (RespT0 >= 0.f && RespEndT < 0.f) { RespEndT = NowR; }
	if (RespT0 < 0.f) { return; }
	const bool bV4 = GXGearCCH4Motion != 0 && GXGearCCResp4V4 != 0;   // 🔴 HUD4b 段 G2
	const float Slow = FMath::Max(0.05f, XGearCCCfg::Resp4Slow()) * (bV4 ? H4Slow() : 1.f);   // 撮る時に動きを遅く（xgear.CCResp4Slow × xgear.CCH4MotionSlow）
	const float T = (NowR - RespT0) / Slow;
	// 🔴 段 G2: 出撃の後の秒 Tp（遅くを割った秒・−1 = まだ待ち）。見本の場面の流し = 10 秒の秒読み → 0 で出撃の流れ（1.05 秒）→ 1.45 秒あけて繰り返す
	float Tp = (RespEndT >= 0.f) ? (NowR - RespEndT) / Slow : -1.f;
	float TmMock = -1.f;
	if (bV4 && bMock3 && XGearCCCfg::Resp4MockRun() != 0)
	{
		TmMock = (GXGearCCResp4MockAt >= 0.f) ? FMath::Clamp(GXGearCCResp4MockAt, 0.f, 12.49f) : FMath::Fmod(T, 12.5f);   // 🔴 HUD4e: 撮る時は止める
		if (TmMock < 10.f) { bGRespBand = false; Tp = -1.f; } else { Tp = TmMock - 10.f; }
		if (Tp >= 1.40f * FMath::Clamp(GXGearCCResp4AfterK, 0.3f, 2.f)) { return; }
	}
	float Out = 1.f, RingA = 1.f, RingS = 1.f, HeadA = 1.f;   // 🔴 直し 7: HeadA = 見出し「倒されました」
	if (bV4)
	{
		const float Ak2 = FMath::Clamp(GXGearCCResp4AfterK, 0.3f, 2.f);   // 🔴 直し 3: 見本の 0 の後（30 fps で測った）
		if (Tp >= 1.40f * Ak2) { RespT0 = -1.f; RespEndT = -1.f; return; }
		if (Tp >= 0.f)
		{
			RingA = 1.f - H4EaseI((Tp - 0.60f * Ak2) / (0.12f * Ak2));   /* 🔴 直し 6: 見本 0.58〜0.71 秒 */           // 0.00 で 0.64 秒止まる → 輪・数・台が 0.16 秒で溶ける
			RingS = 1.f - 0.10f * H4EaseO((Tp - 0.60f * Ak2) / (0.12f * Ak2));
			HeadA = 1.f - H4EaseI((Tp - 0.68f * Ak2) / (0.12f * Ak2));   /* 🔴 直し 13: 0.85 秒の枚でまだ薄く残った */   // 🔴 直し 7: 見本 = 見出しは 0.70〜0.85 秒で消える   // 同じ間に 0.9 倍へ縮む
			Out = 1.f - H4EaseI((Tp - 1.12f * Ak2) / (0.16f * Ak2));   /* 🔴 直し 8: 見本 1.14〜1.28 */             // 暗い板・見出し = 1.17〜1.34 秒で消える
			if (Tp >= 0.64f * Ak2 && !bGRespBand) { bGRespBand = true; H4CenterBand(TEXT("出撃"), TEXT("・リスポーン"), true, 0.84f); }   // 0.70 秒から輪の所に出撃の帯（0.88 秒保つ）
		}
	}
	else
	{
		const float Ot = (RespEndT >= 0.f) ? (NowR - RespEndT) / (0.25f * FMath::Max(0.05f, XGearCCCfg::Resp4Slow())) : 0.f;
		if (Ot >= 1.f) { RespT0 = -1.f; RespEndT = -1.f; return; }
		Out = 1.f - Ot * Ot;   // 出撃 = 250 ms で消える（ease-in）
	}
	auto EaseOut = [](float X) { X = FMath::Clamp(X, 0.f, 1.f); return 1.f - (1.f - X) * (1.f - X); };
	const float Kbg = EaseOut(T / 0.30f) * Out;
	// 🔴 段 C 批評役 2 回目: 待ちの間に R でストアが開いている = 見出し・倒した敵・下段を 150 ms で消す（輪と数は残す）
	{
		const float Dtr = RespStoreLT < 0.f ? 0.f : FMath::Clamp(NowR - RespStoreLT, 0.f, 0.1f);
		RespStoreLT = NowR;
		RespStoreK = FMath::FInterpConstantTo(RespStoreK, XGearCCCfg::StoreOpen() ? 1.f : 0.f, Dtr, 1.f / 0.15f);
	}
	const float Kfg = 1.f - RespStoreK;
	const float Kti = EaseOut((T - 0.30f) / 0.25f) * Out * Kfg * HeadA;
	const float Kr0 = EaseOut((T - 0.55f) / 0.22f) * Out * RingA, Kr1 = EaseOut((T - 0.61f) / 0.22f) * Out * Kfg * RingA, Kr2 = EaseOut((T - 0.67f) / 0.22f) * Out * Kfg * RingA;   // 🔴 段 G2: 輪の組 = 出撃の後に溶ける
	const float Ksub = EaseOut((T - 0.89f) / 0.22f) * Out * Kfg * RingA;
	// 倒した敵 = キルログ（DrawH3Respawn と同じ探し方 = 倒された時刻にいちばん近い「倒されたのが自分」の行を、倒されてから 1.5 秒の間だけ探して控える）
	int32 KTeam = -1, KRole = -1;
	FString KName;
	if (bMock3) { if (Mock == 3) { KTeam = 1 - int32(Me->Team); KRole = (GXGearCCH4KillMock >= 1) ? 2 : 4; KName = (GXGearCCH4KillMock >= 1) ? TEXT("SABLE") : TEXT("REON"); } }   // 🔴 HUD4f: 見本の口 1 以上 = 見本の画と同じ SABLE（サポート）
	else if (Me->bDead)
	{
		const float RaK = Me->NetSkill.RespawnAt;
		if (FMath::Abs(RaK - LookRingDrawT) > 0.25f)
		{
			// 🔴 HUD4f 直し 5（網の監査 HUD4f 決まりの外 1・再現 = shot_Repro1）: 主射撃や台本で倒れた刻みでは復帰の時刻がまだ −1（サーバーが書くのは TickSkills の終わり = 次の刻み）。
			//    −1 から値に変わっただけ = 同じ倒れ（控えを捨てない = 見つけた倒した敵を消さない）。前の値が前の倒れの復帰の時刻（> 0）か初め（−99）= 別の倒れ
			const bool bSameDeath = GXGearCCResp4KillerMatch != 0 && LookDeadT >= 0.f && LookRingDrawT > -1.5f && LookRingDrawT < -0.5f;
			// 🔴 RI1 段 4（設計の監査が挙げた「作る時に確かめる物」・再現 = shot_kC）: 待ちの間にリスポーン砂時計が働くと、復帰の時刻が 3 秒 早まる（> 0.25 秒 動く）。
			//    前は「別の倒れ」と読み、倒した敵の控えを捨てて探し直していた。早まっただけ（前の値 > 0・新しい値がそれより前）= 同じ倒れ。別の倒れの復帰の時刻は必ず前より後。口 16 が切の時は通らない（前のまま）
			const bool bSameWait = (G->RuleRi & 16) != 0 && LookDeadT >= 0.f && LookRingDrawT > 0.f && RaK > 0.f && RaK < LookRingDrawT;
			if (bSameWait) { UE_LOG(LogTemp, Warning, TEXT("[CC-RESP4] 待ちの間に復帰の時刻が早まった（%.2f → %.2f = %.2f 秒・リスポーン砂時計）= 同じ倒れ（控えを残す）"), LookRingDrawT, RaK, LookRingDrawT - RaK); }
			if (!bSameDeath && !bSameWait) { LookDeadT = -1.f; }
			LookRingDrawT = RaK;
		}
		const float NowK = G->Now();
		if (LookDeadT < 0.f)
		{
			LookDeadT = NowK; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); GRespKillerLog = 0;
			if (GRespDeathGs.Get() != G) { GRespDeathGs = G; GRespPrevDeathRowT = -1e9f; GRespCurDeathRowT = -1e9f; }
			GRespPrevDeathRowT = FMath::Max(GRespPrevDeathRowT, GRespCurDeathRowT); GRespCurDeathRowT = -1e9f;   // 🔴 直し 4: 前の倒れの行より新しい行だけ
			int32 Nm0 = 0; float Dm0 = 99.f;
			for (const FXGearCCKillRow& Kq : G->KillFeed) { if (Kq.Victim == Me->NameTag) { ++Nm0; Dm0 = FMath::Min(Dm0, FMath::Abs(Kq.Time - NowK)); } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RESP4] 倒れを見た（%s）: 手元の時刻 %.2f・復帰の時刻 %.2f・撃破の列 %d 行（自分が倒された行 %d・いちばん近い差 %.2f 秒）"), GetNetMode() == NM_Client ? TEXT("クライアント") : TEXT("1 人 / サーバー"), NowK, RaK, G->KillFeed.Num(), Nm0, Dm0);
		}
		const bool bKmNew = GXGearCCResp4KillerMatch != 0;
		if (bKmNew || NowK - LookDeadT <= FMath::Max(0.5f, GXGearCCResp4KillerWin))   // 🔴 HUD4f 直し 3・4: 新しい探し方 = 倒れの間ずっと / 前 = 窓（口・既定 1.5）
		{
			for (int32 i = G->KillFeed.Num() - 1; i >= 0; --i)
			{
				const FXGearCCKillRow& Kr = G->KillFeed[i];
				const float Dk = FMath::Abs(Kr.Time - LookDeadT);
				if (bKmNew)
				{
					if (Kr.Victim == Me->NameTag && int32(Kr.VictimTeam) == int32(Me->Team) && Kr.Time > GRespPrevDeathRowT + 0.0001f && Kr.Time > GRespCurDeathRowT) { GRespCurDeathRowT = Kr.Time; LookKillerDt = Dk; LookKillerName = Kr.Killer; LookKillerTeam = Kr.Killer.IsEmpty() ? -1 : int32(Kr.KillerTeam); LookKillerRole = -1; }
				}
				else if (Kr.Victim == Me->NameTag && Dk <= 1.5f && Dk < LookKillerDt) { LookKillerDt = Dk; LookKillerName = Kr.Killer; LookKillerTeam = Kr.Killer.IsEmpty() ? -1 : int32(Kr.KillerTeam); LookKillerRole = -1; }
			}
			if (GRespKillerLog != 1 && !LookKillerName.IsEmpty()) { GRespKillerLog = 1; UE_LOG(LogTemp, Warning, TEXT("[CC-RESP4] 倒した敵が分かった: %s（チーム %d・倒れを見てから %.2f 秒・行の時刻と倒れの差 %.2f 秒）"), *LookKillerName, LookKillerTeam, NowK - LookDeadT, LookKillerDt); }
			if (LookKillerRole < 0 && LookKillerTeam >= 0 && LookKillerTeam != int32(Me->Team))
			{
				for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->NameTag == LookKillerName && int32(It->Team) == LookKillerTeam) { LookKillerRole = int32(It->RoleIdx); break; } }
			}
		}
		if (GRespKillerLog == 0 && LookKillerName.IsEmpty() && NowK - LookDeadT > FMath::Max(0.5f, GXGearCCResp4KillerWin))   // 🔴 直し 4: 窓を過ぎても無い = 記録だけ（新しい探し方は探し続ける）
		{
			GRespKillerLog = 2;
			int32 Nm1 = 0; float Dm1 = 99.f; FString Kn1;
			for (const FXGearCCKillRow& Kq : G->KillFeed) { if (Kq.Victim == Me->NameTag) { ++Nm1; if (FMath::Abs(Kq.Time - LookDeadT) < Dm1) { Dm1 = FMath::Abs(Kq.Time - LookDeadT); Kn1 = Kq.Killer; } } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RESP4] 🔴 倒した敵が窓（%.1f 秒）の内に見つからなかった: 撃破の列 %d 行・自分が倒された行 %d（いちばん近い = %s・倒れとの差 %.2f 秒）・今 倒れを見てから %.2f 秒"), GXGearCCResp4KillerWin, G->KillFeed.Num(), Nm1, Kn1.IsEmpty() ? TEXT("—") : *Kn1, Dm1, NowK - LookDeadT);
		}
		KTeam = LookKillerTeam; KRole = LookKillerRole; KName = LookKillerName;
		RespKTeam = KTeam; RespKRole = KRole; RespKName = KName;
	}
	else { KTeam = RespKTeam; KRole = RespKRole; KName = RespKName; }   // 出撃の後の 250 ms = 倒れの間の控え
	const bool bKiller = KTeam >= 0 && KTeam != int32(Me->Team);
	const FLinearColor Kc = bKiller ? XGearCCCfg::Hud4TeamColor(KTeam, Me->Team) : FLinearColor(0.84f, 0.87f, 0.92f, 1.f);   // 相手なし = #ECF0F6
	const FLinearColor CM = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team);
	// 残り秒・全体の秒（倒された時の残り = 手元で覚える = 新しく配る値は無い）
	float Rem = 0.f, Tot = 0.f;
	if (bMock3) { Tot = 10.f; Rem = (TmMock >= 0.f) ? FMath::Max(0.f, 10.f - TmMock) : (XGearCCCfg::Resp4MockRun() != 0 ? 10.f - FMath::Fmod(T, 10.f) : 7.f); }
	else if (Me->bDead) { Rem = FMath::Max(0.f, Me->NetSkill.RespawnAt - G->Now()); if (Rem > LookRespawnTot) { LookRespawnTot = Rem; } Tot = LookRespawnTot; RespRemKeep = Rem; RespTotKeep = Tot; }
	else { Rem = 0.f; Tot = RespTotKeep; }
	{
		// 🔴 HUD4h（計器・製品では無い）: 復帰の残り秒（0.5 秒ごと）と、倒れが終わったのを見た時
		static double ClkRespT = -1e9; static bool bClkDead = false;
		if (XGearCCClockLogSec() > 0.f && !bMock3)
		{
			const double Rw = FPlatformTime::Seconds();
			if (Me->bDead && (Rw - ClkRespT >= 0.5 || !bClkDead)) { ClkRespT = Rw; UE_LOG(LogTemp, Warning, TEXT("[CC-CLOCK-RESP] 残り %.3f 秒（復帰の時刻 %.3f − Now %.3f）｜ 壁 %.3f"), Me->NetSkill.RespawnAt - G->Now(), Me->NetSkill.RespawnAt, G->Now(), Rw); }
			if (!Me->bDead && bClkDead) { UE_LOG(LogTemp, Warning, TEXT("[CC-CLOCK-RESP] 倒れが終わったのを見た（復帰）｜ Now %.3f ｜ 壁 %.3f"), G->Now(), Rw); }
			bClkDead = Me->bDead;
		}
	}
	const bool bKnown = Tot > 0.1f;
	// 🔴 段 G2: 残り 5.00 秒からの秒 Td（−1 = まだ）。短い待ち（5 秒より短い）= 始めから 5 秒の所を逆算する
	float Td = -1.f;
	if (bV4 && bKnown)
	{
		if (TmMock >= 0.f) { Td = (TmMock >= 5.f) ? TmMock - 5.f : -1.f; }
		else
		{
			if (Rem <= 5.f && GRespDecT < 0.f) { GRespDecT = NowR - FMath::Max(0.f, 5.f - Rem) * Slow; UE_LOG(LogTemp, Warning, TEXT("[CC-RESP4] v4: 残り 5.00 秒の所（小数が入る）= 残り %.2f 秒で気づいた"), Rem); }
			Td = (GRespDecT >= 0.f) ? (NowR - GRespDecT) / Slow : -1.f;
		}
	}
	FXGearCCHudList* const PrevGL = GL;
	GL = &HudListTop;
	auto PX = [&](float X) { return W * 0.5f + (X - 960.f) * K; };   // layout.json = 1920 × 1080 の座標（真ん中を合わせる・高さで伸ばす）
	auto PY = [&](float Y) { return Y * K; };
	auto Lay = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C, float S)
	{
		const float Cx = PX(X + Wd * 0.5f), Cy = PY(Y + Hd * 0.5f), Ww = Wd * K * S, Hh = Hd * K * S;
		LTex(Cx - Ww * 0.5f, Cy - Hh * 0.5f, Ww, Hh, Id, C);
	};
	// 🔴 段 G2: 輪の組 = 輪の中心（960, 640）へ向けて RingS 倍（出撃の後に 0.9 倍へ縮む）・Uv = 絵の切り取り
	auto PXr = [&](float X) { return PX(960.f) + (PX(X) - PX(960.f)) * RingS; };
	auto PYr = [&](float Y) { return PY(640.f) + (PY(Y) - PY(640.f)) * RingS; };
	// 🔴 HUD4g（Ric 2026-12-17・docs/94 §2.25）: 秒読みの輪の組を下へ DyK（画面の画素）。輪の組 = RingS の縮みを前の中心で掛けてから下げる = 下げた中心で縮むのと同じ
	const float Dy = GXGearCCResp4RingDY, DyK = Dy * K;
	auto LayUvO = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C, const FVector4f& Uv, float Oy)
	{
		if (!GL || C.A <= 0.005f) { return; }
		const float Cx = PXr(X + Wd * 0.5f), Cy = PYr(Y + Hd * 0.5f) + Oy, Ww = Wd * K * RingS, Hh = Hd * K * RingS;
		FXGearCCHudPlate P; P.Pos = FVector2f(Cx - Ww * 0.5f, Cy - Hh * 0.5f); P.Size = FVector2f(Ww, Hh); P.Style = 2; P.Tex = FName(Id); P.Tint = C; P.Uv = Uv;
		GL->Plates.Add(P);
	};
	auto LayUv = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C, const FVector4f& Uv) { LayUvO(Id, X, Y, Wd, Hd, C, Uv, 0.f); };
	auto LayR = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C) { LayUv(Id, X, Y, Wd, Hd, C, FVector4f(0.f, 0.f, 1.f, 1.f)); };
	auto LayRg = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C) { LayUvO(Id, X, Y, Wd, Hd, C, FVector4f(0.f, 0.f, 1.f, 1.f), DyK); };   // 輪の組
	// 1. 後ろのぼかし（Slate の後処理のぼかし = 先に描いた試合の画と残さない HUD を読む）
	const float BlurPx = FMath::Max(0.f, XGearCCCfg::Resp4Blur()) * K * Kbg;
	if (BlurPx > 0.3f)
	{
		FXGearCCHudPlate Pb; Pb.Pos = FVector2f(0.f, 0.f); Pb.Size = FVector2f(W, H); Pb.Style = 8; Pb.Chamfer = 0.f; Pb.Fill = BlurPx;
		GL->Plates.Add(Pb);
	}
	// 2. 暗い板（#0A0E16・真ん中 0.62 → 四隅 0.79 = 絵の不透明度）× 口
	const float PlateK = FMath::Clamp(XGearCCCfg::Resp4Plate(), 0.f, 1.f);
	LTex(0.f, 0.f, W, H, TEXT("H4R_respawn_dark_plate"), FLinearColor(1.f, 1.f, 1.f, PlateK * Kbg));
	// 3. 見出し「倒されました」（光 → 字）= 倒した敵のチームの色（相手なし = 白）・1.06 → 1.0 倍
	{
		const float Sc = 1.f + 0.06f * (1.f - EaseOut((T - 0.30f) / 0.25f));
		// 🔴 HUD4c 1（Ric 2026-12-16・docs/94 §2.22）: 見出しの点滅 = 2.0 秒で 1 往復の sine・最も暗い 0.35・字と後ろの光のにじみを同じ位相。
		//    入り（0.30〜0.55 秒）が終わってから明るい所から始める・小数が入った後も続ける・出る時（出撃）に止める = 出撃の瞬間の明るさのまま溶ける
		const float Tbk = ((Tp >= 0.f) ? (T - Tp) : T) - 0.55f;
		const float Bp = FMath::Max(0.2f, GXGearCCResp4BlinkPeriod), Bmn = FMath::Clamp(XGearCCCfg::Resp4BlinkMin(), 0.f, 1.f);
		// 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23）: 字 = 2.0 秒で 1 往復の sine・最も暗い 0.20（xgear.CCResp4BlinkMin）/ 光のにじみ = 強さの最大を前の 0.35 倍（xgear.CCResp4GlowK）・
		//    字と同じ位相で振れ幅は字の半分（xgear.CCResp4GlowSwing 0.5 = 0.60〜1.00 × 0.35）。GlowK 1・GlowSwing 1・BlinkMin 0.35 = 前と同じ式
		const float Sb = (GXGearCCResp4BlinkAt >= 0.f) ? FMath::Clamp(GXGearCCResp4BlinkAt, 0.f, 1.f) : ((Tbk <= 0.f) ? 1.f : 0.5f + 0.5f * FMath::Cos(UE_TWO_PI * Tbk / Bp));   // 1 = 明るい・0 = 暗い
		const float Bt = Bmn + (1.f - Bmn) * Sb;
		const float Gmn = 1.f - FMath::Clamp(GXGearCCResp4GlowSwing, 0.f, 1.f) * (1.f - Bmn), Gt = FMath::Max(0.f, GXGearCCResp4GlowK) * (Gmn + (1.f - Gmn) * Sb);
		GRespTitleBlink = Bt;
		Lay(TEXT("H4R_respawn_title_glow"), 404.5f, 140.f, 1091.f, 377.f, FLinearColor(Kc.R, Kc.G, Kc.B, Kti * Gt), Sc);
		Lay(TEXT("H4R_respawn_title"), 519.f, 259.f, 872.5f, 138.f, FLinearColor(Kc.R, Kc.G, Kc.B, Kti * Bt), Sc);
	}
		// 🔴 HUD4f（Ric 2026-12-16・docs/94 §2.24）: 倒された時の札 = 見出しの上（1080p で縦 213 px = 制圧の棒と見出しの間）に「敵の名前 に撃破された」（撃破の知らせと同じ板）。
		//    リスポーンの画面の入りと一緒に入る（0 秒から）・点滅しない・見出しと一緒に消える。倒した敵が居ない（落ちた等）= 出さない。輪の上の小さな名前の行は残す
		if (bKiller && !KName.IsEmpty() && GXGearCCH4DeathPlate != 0)
		{
			const float Ka = Out * Kfg * HeadA;
			FH4KnLook Lk = H4KnLookAt(T, false);
			Lk.Ag *= Ka; Lk.Al *= Ka; Lk.At *= Ka;
			H4KnDraw(Canvas, PX(960.f), GXGearCCH4DeathY * K, K, KName, Kc, TEXT("に撃破された"), 24.f, Lk);
			if (!bGRespPlateLog && Ka > 0.5f) { bGRespPlateLog = true; UE_LOG(LogTemp, Warning, TEXT("[CC-H4KILL] 倒された時の札: 「%s に撃破された」（倒した敵 = チーム %d・ロール %d・見本の場面 %d）"), *KName, KTeam, KRole, Mock); }
		}
	// 4. 輪・線・台（60 ms ずつずらす）+ 弧（自チームの色 95 %・残りに合わせて減る・12 時から時計回り）
	LayRg(TEXT("H4R_respawn_ring_track"), 851.f, 531.f, 218.f, 218.f, FLinearColor(1.f, 1.f, 1.f, Kr0));
	if (bKnown && Kr0 > 0.01f) { H3Arc(PX(960.f), PY(640.f) + DyK, 101.f * K * RingS, FMath::Clamp(Rem / Tot, 0.f, 1.f), FLinearColor(CM.R, CM.G, CM.B, 0.95f * Kr0), 12.f * K * RingS); }
	{
		// 🔴 HUD4g: 輪の絵（484 × 674 = 配置 242 × 337 の 2 倍）を印の組（動かさない）と輪の組（DyK）に分けて描く。切り目 = 透明な所か 1080p・1440p で整数の画素（hg_fix1.py）
		const FLinearColor Cr(1.f, 1.f, 1.f, Kr0);
		const float Iw = 484.f, Ih = 674.f;
		if (FMath::Abs(DyK) < 0.01f) { LayR(TEXT("H4R_respawn_ring"), 839.f, 424.f, 242.f, 337.f, Cr); }   // 🔴 直し 2: 下げ 0 = 前の 1 枚（縮みの間も前と同じ画素）
		else
		{
		LayUvO(TEXT("H4R_respawn_ring"), 839.f, 424.f, 100.f, 100.f, Cr, FVector4f(0.f, 0.f, 200.f / Iw, 200.f / Ih), 0.f);                       // 印: 左（<）
		LayUvO(TEXT("H4R_respawn_ring"), 939.f, 424.f, 42.f, 108.f, Cr, FVector4f(200.f / Iw, 0.f, 284.f / Iw, 216.f / Ih), 0.f);                 // 印: 真ん中（^・v・v の先の ▼）
		LayUvO(TEXT("H4R_respawn_ring"), 981.f, 424.f, 100.f, 100.f, Cr, FVector4f(284.f / Iw, 0.f, 1.f, 200.f / Ih), 0.f);                       // 印: 右（>）
		LayUvO(TEXT("H4R_respawn_ring"), 839.f, 524.f, 100.f, 237.f, Cr, FVector4f(0.f, 200.f / Ih, 200.f / Iw, 1.f), DyK);                       // 輪: 左
		LayUvO(TEXT("H4R_respawn_ring"), 939.f, 532.f, 42.f, 229.f, Cr, FVector4f(200.f / Iw, 216.f / Ih, 284.f / Iw, 1.f), DyK);                 // 輪: 真ん中（下の弧）
		LayUvO(TEXT("H4R_respawn_ring"), 981.f, 524.f, 100.f, 237.f, Cr, FVector4f(284.f / Iw, 200.f / Ih, 1.f, 1.f), DyK);                       // 輪: 右
		}
	}
	if (bV4 && Td >= 0.f && Kr0 > 0.01f)
	{
		// 🔴 段 G2: 外の細い輪（121 → 144・0.25 秒）・輪の上を光が 1 周（0〜0.35 秒）・目盛り 5 本（下の弧・右から 1 秒ごとに暗く）
		const float Cx = PX(960.f), Cy = PY(640.f) + DyK, Ko = H4EaseO(Td / 0.25f);   // 🔴 HUD4g: 輪の組
		H3Arc(Cx, Cy, (121.f + 23.f * Ko) * K * RingS, 1.f, FLinearColor(0.92f, 0.95f, 1.f, 0.95f * Ko * Kr0), FMath::Max(1.f, 1.8f * K), (FMath::Abs(DyK) < 0.01f) ? 0.f : FMath::Max(0.f, GXGearCCResp4OuterOv));   // 🔴 HUD4g 直し 3・4: 12 時の切れ目を閉じる（画面の画素）   // 🔴 直し 8: 見本 = 明るい
		if (GXGearCCResp4Sweep != 0 && Td < 0.35f)
		{
			// 🔴 HUD4c 2（ディレクターの訂正・見本 v4 の 1.81〜2.10 秒を画素で測った = 真上から時計回り・半径 110〜113・幅 4.5〜5 px・尾 約 30°・白）:
			//    0.35 秒で 1 周（ease-in-out）・白い頭 + 後ろへ 0.54 rad の尾（6 つ・0.9 から 0.15 ずつ薄く）・全体の強さ sin(π × 進み)・太さ 4.2 px（1080p）・半径 111
			const float U = FMath::Clamp(Td / 0.35f, 0.f, 1.f), Head = -UE_HALF_PI + UE_TWO_PI * (U * U * (3.f - 2.f * U));
			const float Ik = FMath::Sin(UE_PI * U) * Kr0 * FMath::Clamp(GXGearCCResp4SweepK, 0.f, 1.f), Rr = 111.f * K * RingS, Tk = FMath::Max(1.f, 4.2f * K * RingS);
			const float HeadLen = 0.05f, SegLen = 0.54f / 6.f;
			auto Seg = [&](float A0, float A1, float Al)
			{
				if (Al <= 0.005f) { return; }
				LLine(nullptr, Cx + FMath::Cos(A0) * Rr, Cy + FMath::Sin(A0) * Rr, Cx + FMath::Cos(A1) * Rr, Cy + FMath::Sin(A1) * Rr, FLinearColor(1.f, 1.f, 1.f, Al), Tk);
			};
			Seg(Head - HeadLen, Head, Ik);   // 頭
			for (int32 i = 0; i < 6; ++i) { const float A1 = Head - HeadLen - SegLen * float(i), A0 = A1 - SegLen; Seg(A0, A1, (0.9f - 0.15f * float(i)) * Ik); }   // 尾 = 0.9・0.75・0.6・0.45・0.3・0.15
			if (GRespSweepLog == 0) { GRespSweepLog = 1; UE_LOG(LogTemp, Warning, TEXT("[CC-RESP4] 輪を回る光: 始め（残り 5.00 から %.3f 秒・残り %.2f）・半径 %.1f px・太さ %.1f px・0.35 秒で 1 周・頭 + 尾 6 つ（xgear.CCResp4Sweep %d）・5.00 の瞬間 = HUD の時計 %.3f 秒（遅く %.1f）"), Td, Rem, Rr, Tk, GXGearCCResp4Sweep, NowR - Td * Slow, Slow); }
		}
		else if (GXGearCCResp4Sweep != 0 && GRespSweepLog == 1 && Td >= 0.35f) { GRespSweepLog = 2; UE_LOG(LogTemp, Warning, TEXT("[CC-RESP4] 輪を回る光: 終わり（残り 5.00 から %.3f 秒）"), Td); }
		for (int32 j = 0; j < 5; ++j)
		{
			const float Ang = FMath::DegreesToRadians(130.f - 20.f * float(j));   // j = 0 左 … 4 右
			const float Ka = H4EaseO((Td - 0.05f - 0.04f * float(j)) / 0.08f);
			const float Thr = FMath::Max(float(j), 0.001f);                     // 右（j = 4）が残り 4 秒で最初に暗く
			const float Dk = FMath::Clamp((Thr - Rem) / 0.12f, 0.f, 1.f);
			const float Al = (1.0f - 0.65f * Dk) * Ka * Kr0;
			const float R0 = 127.f * K * RingS, R1 = 137.f * K * RingS;
			if (Al > 0.01f) { LLine(nullptr, Cx + FMath::Cos(Ang) * R0, Cy + FMath::Sin(Ang) * R0, Cx + FMath::Cos(Ang) * R1, Cy + FMath::Sin(Ang) * R1, FLinearColor(0.92f, 0.95f, 1.f, Al), FMath::Max(1.f, 2.f * K)); }
		}
	}
	if (bV4)
	{
		// 🔴 段 G2: 小数が入る時に左右の節の線が外へ 22 画素（0.16 秒・減速）= 0 秒まで戻さない・伸びる間は光る（0.30 秒で消える）
		const float E = (Td >= 0.f) ? H4EaseO(Td / 0.16f) : 0.f, Sh = 22.f * E;
		const float Gl = (Td >= 0.f && Td < 0.30f) ? 0.85f * (1.f - Td / 0.30f) : 0.f;
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const float X0 = (Side == 0) ? 538.f - Sh : 960.f + Sh;
			const FVector4f Uv = (Side == 0) ? FVector4f(0.f, 0.f, 0.5f, 1.f) : FVector4f(0.5f, 0.f, 1.f, 1.f);
			// 🔴 HUD4g: 線の絵（1688 × 468）を行 280（1080p で 549・行 147〜406 は透明）で上下に分ける = 上（見出しの下の線・ロール名と名前の線）は動かさない / 下（輪の高さの節の線）は輪の組
			const float Vc = 280.f / 468.f;
			auto Ln = [&](float A)
			{
				if (FMath::Abs(DyK) < 0.01f) { LayUv(TEXT("H4R_respawn_lines"), X0, 409.f, 422.f, 234.f, FLinearColor(1.f, 1.f, 1.f, A), Uv); return; }   // 🔴 直し 2: 下げ 0 = 前の 1 枚
				LayUvO(TEXT("H4R_respawn_lines"), X0, 409.f, 422.f, 140.f, FLinearColor(1.f, 1.f, 1.f, A), FVector4f(Uv.X, 0.f, Uv.Z, Vc), 0.f);
				LayUvO(TEXT("H4R_respawn_lines"), X0, 549.f, 422.f, 94.f, FLinearColor(1.f, 1.f, 1.f, A), FVector4f(Uv.X, Vc, Uv.Z, 1.f), DyK);
			};
			Ln(Kr1);
			if (Gl > 0.01f) { Ln(Gl * Kr1); }   // 光 = もう 1 枚重ねる
		}
	}
	else
	{
		// 🔴 HUD4g: v4 でない版も同じ切り目（RingS = 1 = 前の Lay と同じ画素）・🔴 直し 2: 下げ 0 = 前の 1 枚
		if (FMath::Abs(DyK) < 0.01f) { Lay(TEXT("H4R_respawn_lines"), 538.f, 409.f, 844.f, 234.f, FLinearColor(1.f, 1.f, 1.f, Kr1), 1.f); }
		else {
		LayUvO(TEXT("H4R_respawn_lines"), 538.f, 409.f, 844.f, 140.f, FLinearColor(1.f, 1.f, 1.f, Kr1), FVector4f(0.f, 0.f, 1.f, 280.f / 468.f), 0.f);
		LayUvO(TEXT("H4R_respawn_lines"), 538.f, 549.f, 844.f, 94.f, FLinearColor(1.f, 1.f, 1.f, Kr1), FVector4f(0.f, 280.f / 468.f, 1.f, 1.f), DyK);
		}
	}
	// 5. 倒した敵 = 台のロゴ（logo_team = その敵の色）・台の左の線にロール名（焼き込み・薄い灰 #CDD4E0）・右の線に名前（その敵の色 + 白 15 %）
	if (bKiller && KRole >= 0 && Kr2 > 0.01f)
	{
		H4Img(H4LogoTeamNm(KRole, XGearCCCfg::TeamIsBlue(KTeam, Me->Team)), PX(960.f), PYr(477.2f), 98.9f * K * RingS, Kr2);
		static const TCHAR* RoleTex[5] = { TEXT("H4R_respawn_role_assault"), TEXT("H4R_respawn_role_defender"), TEXT("H4R_respawn_role_support"), TEXT("H4R_respawn_role_operator"), TEXT("H4R_respawn_role_jammer") };
		static const float RoleBox[5][4] = { { 806.5f, 451.5f, 79.5f, 22.5f }, { 747.f, 450.5f, 140.f, 24.f }, { 805.5f, 450.5f, 80.5f, 23.5f }, { 765.5f, 451.f, 121.5f, 23.f }, { 806.5f, 451.5f, 80.5f, 23.f } };
		const int32 Ri = FMath::Clamp(KRole, 0, 4);
		LayR(RoleTex[Ri], RoleBox[Ri][0], RoleBox[Ri][1], RoleBox[Ri][2], RoleBox[Ri][3], FLinearColor(0.62f, 0.67f, 0.75f, Kr2));
		const FLinearColor Kn = Lift(Kc, 0.15f);
		FBigNum Bn;
		H4Text(Canvas, PXr(1033.6f), PYr(460.2f), KName, FLinearColor(Kn.R, Kn.G, Kn.B, Kr2), 24.f * K * RingS, 0);
	}
	// 6. 数字（残り秒・#F0F4FA・数が替わると 1.10 → 1.0 倍 160 ms）
	if (bKnown && Kr0 > 0.01f)
	{
		const bool bDec = bV4 && Td >= 0.f;   // 🔴 段 G2: 残り 5 秒から小数 2 桁（整数 = 切り捨て・5 秒より上 = 切り上げ）
		const int32 N = bDec ? FMath::Max(0, FMath::FloorToInt(Rem + 1e-4f)) : FMath::Max(0, FMath::CeilToInt(Rem));
		if (N != RespLastN) { RespLastN = N; RespNumT = NowR; }
		const float Pop = 1.f + 0.10f * (1.f - EaseOut((NowR - RespNumT) / (0.16f * Slow)));
		FBigNum Bn;
		const FLinearColor Nc(0.871f, 0.905f, 0.955f, Kr0);
		if (bDec)
		{
			const int32 Dd = FMath::Clamp(FMath::FloorToInt((Rem - float(N)) * 100.f + 1e-3f), 0, 99);
			const FString Si = FString::Printf(TEXT("%d"), N), Sd = FString::Printf(TEXT("%02d"), Dd);
			const float Pi = 120.f * K * Pop * RingS, Pd = 50.f * K * RingS, Ke = H4EaseO(Td / 0.25f);   // 小数の入り = 0.25 秒
			const float Wi = H3TextW(Canvas, Si, Pi), Wdd = H3TextW(Canvas, Sd, Pd) * Ke, Gp = 4.f * K;
			const float X0 = PX(957.f) - (Wi + Gp + Wdd) * 0.5f;
			H4Text(Canvas, X0, PYr(642.f) + DyK, Si, Nc, Pi, 0);   // 🔴 HUD4g: 輪の組
			H4Text(Canvas, X0 + Wi + Gp + (1.f - Ke) * 10.f * K, PYr(642.f) + 16.f * K * RingS + DyK, Sd, FLinearColor(Nc.R, Nc.G, Nc.B, Kr0 * Ke), Pd, 0);
		}
		else { H4Text(Canvas, PX(957.f), PYr(642.f) + DyK, FString::Printf(TEXT("%d"), N), Nc, 120.f * K * Pop * RingS, 1); }
	}
	// 7. 下段「リスポーンします」（字と光を一緒に点滅）・案内「[R] ストアで出撃の準備ができます」
	{
		const float Bs = FMath::Max(0.2f, XGearCCCfg::Resp4BlinkSec()), Bm = FMath::Clamp(GXGearCCResp4SubBlinkMin, 0.f, 1.f);   // 🔴 HUD4e: 下段は前のまま 0.35（見出しの 0.20 と口を分けた）
		const float Bl = Bm + (1.f - Bm) * ((GXGearCCResp4BlinkAt >= 0.f) ? FMath::Clamp(GXGearCCResp4BlinkAt, 0.f, 1.f) : (0.5f + 0.5f * FMath::Cos(UE_TWO_PI * FMath::Max(0.f, T - 0.89f) / Bs)));
		Lay(TEXT("H4R_respawn_sub_glow"), 781.f, 787.5f + Dy, 359.f, 74.5f, FLinearColor(1.f, 1.f, 1.f, Ksub * Bl), 1.f);
		Lay(TEXT("H4R_respawn_sub"), 799.f, 803.5f + Dy, 327.f, 40.5f, FLinearColor(1.f, 1.f, 1.f, Ksub * Bl), 1.f);
		Lay(TEXT("H4R_respawn_hint_store"), 791.5f, 858.5f + Dy, 336.f, 31.5f, FLinearColor(1.f, 1.f, 1.f, Ksub), 1.f);
	}
	GL = PrevGL;
	GH4RespTop = true;   // この後の残す HUD（上の得点・味方の列・撃破の札・ストア）は上の層へ
	GH4RespK = Kbg;   // 🔴 残す HUD の不透明度 1 − 0.14 × これ
	GH4RespDim = FMath::Clamp(0.62f * PlateK * Kbg, 0.f, 0.95f);   // 残す HUD のすりガラス（post buffer は板の前の画を読む）= 板の暗さを足す
	if (NowR < RespLogT - 11.f) { RespLogT = -99.f; }
	if (NowR - RespLogT >= 10.f || (T < 0.05f))
	{
		RespLogT = NowR;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RESP4] リスポーン待ちの画面: 倒れから %.1f 秒・残り %.1f / %.1f 秒・倒した敵 %s（チーム %d・ロール %d）・見出しの色 %s ｜ ぼかし %.1f px・板 %.2f・点滅 下段 %.2f 秒（最も暗い %.2f）・見出し %.2f 秒（最も暗い %.2f・今 %.2f・光のにじみ %.2f 倍・振れ %.2f）｜ 見本の場面 %d ｜ 輪の組の下げ %.0f px（1080p・xgear.CCResp4RingDY）｜ HUD の時計 %.3f 秒・倒れの始まり %.3f 秒（遅く %.1f）"),
		       T, Rem, Tot, KName.IsEmpty() ? TEXT("無し") : *KName, KTeam, KRole, bKiller ? (XGearCCCfg::TeamIsBlue(KTeam, Me->Team) ? TEXT("青") : TEXT("赤")) : TEXT("白"),
		       BlurPx, PlateK, XGearCCCfg::Resp4BlinkSec(), GXGearCCResp4SubBlinkMin, GXGearCCResp4BlinkPeriod, XGearCCCfg::Resp4BlinkMin(), GRespTitleBlink, GXGearCCResp4GlowK, GXGearCCResp4GlowSwing, Mock, GXGearCCResp4RingDY, NowR, RespT0, Slow);
	}
}

void AXGearCCHUD::DrawH4Meeting(AXGearCCPawn* Me, float FadeK)
{
	// 🔴 HUD4 段 D（Ric 2026-12-14・docs/94 §2.18・hud4_meeting の README と layout.json = 1920 × 1080 の座標）: 作戦会議の画面。
	//   背景 = 試合の画をぼかし、リスポーン待ちと同じ暗い板 / 上 = 見出し（自チームの色・光）・左上 = モードと盤面・右上 = 出撃までの秒 /
	//   左 = チーム・ステッカーの棚・操作 / 真ん中 = 盤面（真上から写した絵・自チームの出撃が下）+ 軌道・ステッカー・ポインター / 右 = ロールの札 5 枚 + 準備完了。
	//   状態は XGearCCMeet（入力と時計は GameMode の TickMeet）。見本の場面 = xgear.CCHudMock 5（見本の絵に近い線・ステッカー・ポインター）
	using namespace XGearCCHudPartsGen;
	if (!GL || !Me || !Canvas) { return; }
	// 🔴 段 D 批評役 1 回目: 会議の色は画面の色（sRGB・見本と layout.json の値）で書く → 線形へ（FLinearColor は線形 = そのまま書くと暗い地が明るい灰になった）
	auto MeetSRGB = [](float R, float G, float B, float Al) { FLinearColor C = FLinearColor::FromSRGBColor(FColor(uint8(FMath::Clamp(R, 0.f, 1.f) * 255.f + 0.5f), uint8(FMath::Clamp(G, 0.f, 1.f) * 255.f + 0.5f), uint8(FMath::Clamp(B, 0.f, 1.f) * 255.f + 0.5f))); C.A = Al; return C; };
	auto LiftS = [](const FLinearColor& C, float Kw) { const FColor S = C.ToFColor(true); FLinearColor O = FLinearColor::FromSRGBColor(FColor(uint8(S.R + (255 - S.R) * Kw), uint8(S.G + (255 - S.G) * Kw), uint8(S.B + (255 - S.B) * Kw))); O.A = C.A; return O; };
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f;
	const float NowR = GetWorld()->GetRealTimeSeconds();
	const bool bMock = XGearCCCfg::HudMock() == 5;
	if (bMock) { MeetMockFill(Me, NowR); }
	auto PX = [&](float X) { return W * 0.5f + (X - 960.f) * K; };
	auto PY = [&](float Y) { return Y * K; };
	auto EaseOut = [](float X) { X = FMath::Clamp(X, 0.f, 1.f); return 1.f - (1.f - X) * (1.f - X); };
	const float Ka = (FadeK > 0.f ? FadeK : EaseOut((NowR - XGearCCMeet::BeginT()) / 0.30f));   // 入り 300 ms（減速）/ 出撃 250 ms（加速 = FadeK）
	if (Ka <= 0.01f) { return; }
	const int32 Mine = Me->Team;
	const bool bBlue = XGearCCCfg::TeamIsBlue(Mine, Mine);
	const FLinearColor CM = XGearCCCfg::Hud4TeamColor(Mine, Mine), CT = XGearCCCfg::Hud4TeamColor(1 - Mine, Mine);
	const FLinearColor CMl = LiftS(CM, 0.15f);   // 🔴 段 D 批評役 1 回目: 白 15 % 混ぜ = 画面の色の空間で
	const FLinearColor Ink(0.84f, 0.87f, 0.92f, 1.f), Gray(0.588f, 0.620f, 0.675f, 1.f), Gray2(0.47f, 0.50f, 0.557f, 1.f);
	auto A = [&](const FLinearColor& C, float Al) { return FLinearColor(C.R, C.G, C.B, C.A * Al * Ka); };
	auto Lay = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C) { LTex(PX(X), PY(Y), Wd * K, Hd * K, Id, A(C, 1.f)); };
	auto Plate = [&](float X, float Y, float Wd, float Hd, float Rad, const FLinearColor& Fill, const FLinearColor& Edge, float EdgeW)
	{
		// 🔴 段 D 直し 5: 見本の HUD4 の板 = 左上と右下の角を 45° に落とす（Rad = 落とす長さ）。中 = 角の小さい箱 / 縁 = 角を落とした閉じた折れ線
		FXGearCCHudPlate P; P.Pos = FVector2f(PX(X), PY(Y)); P.Size = FVector2f(Wd * K, Hd * K); P.Style = 6; P.Ghost = 1.f; P.Chamfer = 2.f * K;
		P.Tint = A(Fill, 1.f); P.EdgeCol = FLinearColor(0.f, 0.f, 0.f, 0.f); P.EdgeW = 1.f;
		GL->Plates.Add(P);
		const float C = FMath::Min(Rad, FMath::Min(Wd, Hd) * 0.45f);
		FXGearCCHudPoly Po; Po.Col = A(Edge, 1.f); Po.Th = EdgeW * K;
		Po.Pts = { FVector2f(PX(X + C), PY(Y)), FVector2f(PX(X + Wd), PY(Y)), FVector2f(PX(X + Wd), PY(Y + Hd - C)), FVector2f(PX(X + Wd - C), PY(Y + Hd)),
		           FVector2f(PX(X), PY(Y + Hd)), FVector2f(PX(X), PY(Y + C)), FVector2f(PX(X + C), PY(Y)) };
		GL->Polys.Add(Po);
	};
	auto Line = [&](float X0, float Y0, float X1, float Y1, const FLinearColor& C, float Th)
	{
		FXGearCCHudLine Ln; Ln.A = FVector2f(PX(X0), PY(Y0)); Ln.B = FVector2f(PX(X1), PY(Y1)); Ln.Col = A(C, 1.f); Ln.Th = Th * K;
		GL->Lines.Add(Ln);
	};
	auto Head = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, float L0, float L1)
	{
		Lay(Id, X, Y, Wd, Hd, FLinearColor::White);
		const float Ly = Y + Hd * 0.5f + 1.f;
		Line(L0, Ly, L1 - 5.f, Ly, FLinearColor(1.f, 1.f, 1.f, 0.42f), 1.2f);
		H4Dot(PX(L1), PY(Ly), 5.5f * K, A(FLinearColor(1.f, 1.f, 1.f, 0.75f), 1.f));
		H4Dot(PX(L1), PY(Ly), 3.4f * K, A(MeetSRGB(0.04f, 0.055f, 0.086f, 1.f), 1.f));
	};
	TArray<FBox2D> HitB;
	TArray<int32> HitA;
	auto Hit = [&](float X, float Y, float Wd, float Hd, int32 Act) { HitB.Add(FBox2D(FVector2D(PX(X), PY(Y)), FVector2D(PX(X + Wd), PY(Y + Hd)))); HitA.Add(Act); };
	// 名札と同じ扱いの小さい字（p228 = 名札の字は下限の外）: 画面の画素で置く（Cy = 字の真ん中・Face 1 = 細い書体）
	auto SmallText = [&](float Xs, float Cys, const FString& S, const FLinearColor& C, float Px, int32 Align, int32 Face)
	{
		const float Pn = LookNamePx() > 0.f ? LookNamePx() : Px;   // 🔴 名札の大きさ = 試合の機体の上の名札と同じ口（xgear.CCHudNamePx）
		(void)Face;
		FXGearCCHudText T; T.Pos = FVector2f(Xs, Cys - Pn * 0.63f); T.S = S; T.Px = Pn; T.Col = A(C, 1.f); T.Align = Align; T.Face = 1; T.bName = true;
		GL->Texts.Add(T);
		return float(UXGearCCHudWidget::MeasurePx(S, Pn, 1, 0.f).X);
	};
	auto Diamond = [&](float Cx, float Cy, float R, const FLinearColor& C, float Th)   // ひし形の枠（1080 の座標）
	{
		Line(Cx, Cy - R, Cx + R, Cy, C, Th); Line(Cx + R, Cy, Cx, Cy + R, C, Th); Line(Cx, Cy + R, Cx - R, Cy, C, Th); Line(Cx - R, Cy, Cx, Cy - R, C, Th);
	};

	// 1. 後ろのぼかし + 暗い板（リスポーン待ちと同じ部品）
	{
		const float BlurPx = FMath::Max(0.f, XGearCCCfg::Resp4Blur()) * K * Ka;
		if (BlurPx > 0.3f) { FXGearCCHudPlate Pb; Pb.Pos = FVector2f(0.f, 0.f); Pb.Size = FVector2f(W, H); Pb.Style = 8; Pb.Chamfer = 0.f; Pb.Fill = BlurPx; GL->Plates.Add(Pb); }
		LTex(0.f, 0.f, W, H, TEXT("H4R_respawn_dark_plate"), FLinearColor(1.f, 1.f, 1.f, Ka));
		const float Dm = FMath::Clamp(XGearCCMeet::DimK(), 0.f, 0.9f);   // 🔴 段 D 批評役 1 回目: 会議は出撃の場所（昼・明るい）の上 = 一様な暗さを足す（口 xgear.CCMeetDim）
		if (Dm > 0.f) { FXGearCCHudPlate Pd; Pd.Pos = FVector2f(0.f, 0.f); Pd.Size = FVector2f(W, H); Pd.Style = 0; Pd.Tint = MeetSRGB(0.039f, 0.055f, 0.086f, Dm * Ka); GL->Plates.Add(Pd); }
	}
	// 2. 見出し「作戦会議」（自チームの色・光 = 同じ色のぼかし 12 px の 70 % と 40 px の 35 %）+ 左右の線
	Lay(TEXT("H4MC_title_glow"), 800.f - 80.f, 39.5f - 80.f, 321.5f + 160.f, 75.f + 160.f, CM);
	Lay(TEXT("H4M_meeting_title"), 800.f, 39.5f, 321.5f, 75.f, CM);
	{
		const FLinearColor Lc(1.f, 1.f, 1.f, 0.50f);
		Line(490.f, 128.f, 640.f, 128.f, Lc, 1.3f); Line(640.f, 128.f, 668.f, 72.f, Lc, 1.3f); Line(668.f, 72.f, 772.f, 72.f, Lc, 1.3f);
		Line(1430.f, 128.f, 1280.f, 128.f, Lc, 1.3f); Line(1280.f, 128.f, 1252.f, 72.f, Lc, 1.3f); Line(1252.f, 72.f, 1148.f, 72.f, Lc, 1.3f);
		for (float Xd : { 485.f, 1435.f }) { H4Dot(PX(Xd), PY(128.f), 5.5f * K, A(FLinearColor(1.f, 1.f, 1.f, 0.75f), 1.f)); H4Dot(PX(Xd), PY(128.f), 3.4f * K, A(MeetSRGB(0.04f, 0.055f, 0.086f, 1.f), 1.f)); }
	}
	// 3. 左上 = モード・盤面（盤面の行は字 = 本当の人数）
	Lay(TEXT("H4M_meeting_mode"), 41.f, 51.f, 176.f, 26.f, FLinearColor::White);
	const int32 TeamN = FMath::Max(1, XGearCCMeet::Members().Num());
	H4Text(Canvas, PX(39.f), PY(93.5f), FString::Printf(TEXT("ハローベイスン ・ %d 対 %d ・ フリーマッチ"), TeamN, TeamN), A(MeetSRGB(0.60f, 0.63f, 0.68f, 1.f), 1.f), 16.f * K, 0);
	// 4. 右上 = 出撃までの秒（二重の輪・弧 = 自チームの色・全員の準備完了で 5 秒へ 300 ms で縮める）
	{
		Lay(TEXT("H4M_meeting_timer_label"), 1664.f, 61.5f, 82.5f, 25.5f, FLinearColor::White);
		Lay(TEXT("H4M_meeting_timer_note"), 1592.5f, 91.5f, 154.5f, 20.5f, MeetSRGB(0.80f, 0.83f, 0.88f, 1.f));
		const float Tot = FMath::Max(1.f, XGearCCMeet::EndAt0() - XGearCCMeet::BeginT());
		float Rem = bMock ? 48.f : XGearCCMeet::Remaining(NowR);
		const float St = XGearCCMeet::ShortT();
		if (!bMock && St > 0.f && NowR - St < 0.30f) { Rem = FMath::Lerp(XGearCCMeet::ShortFrom(), Rem, EaseOut((NowR - St) / 0.30f)); }
		const float Cx = PX(1812.f), Cy = PY(86.f);
		H3Arc(Cx, Cy, 50.f * K, 1.f, A(FLinearColor(1.f, 1.f, 1.f, 1.f), 1.f), 2.2f * K);
		H3Arc(Cx, Cy, 45.5f * K, 1.f, A(FLinearColor(1.f, 1.f, 1.f, 0.30f), 1.f), 1.0f * K);
		H3Arc(Cx, Cy, 40.f * K, FMath::Clamp(Rem / Tot, 0.f, 1.f), A(CM, 1.f), 7.f * K);
		FBigNum Bn;
		H4Text(Canvas, Cx - 2.f * K, Cy + 1.f * K, FString::Printf(TEXT("%d"), FMath::CeilToInt(Rem)), A(MeetSRGB(0.94f, 0.96f, 0.98f, 1.f), 1.f), 40.f * K, 1);
	}
	// 5. 左 = チーム（ロールのロゴ・名前・あなた・準備完了 / 作戦中 / ロールを選んでいる）
	Head(TEXT("H4M_meeting_head_team"), 39.5f, 166.f, 65.5f, 24.f, 118.f, 435.f);
	const TArray<XGearCCMeet::FMember>& Mem = XGearCCMeet::Members();
	for (int32 i = 0; i < FMath::Min(5, Mem.Num()); ++i)
	{
		const XGearCCMeet::FMember& M = Mem[i];
		const float Y = 206.f + 64.f * float(i);
		Plate(30.f, Y, 410.f, 56.f, 10.f, MeetSRGB(0.035f, 0.05f, 0.08f, 0.62f), M.bMe ? CMl : FLinearColor(1.f, 1.f, 1.f, 0.22f), M.bMe ? 1.6f : 1.0f);
		if (M.Role >= 0) { Diamond(67.f, Y + 28.f, 22.f, CMl, 1.6f); H4Img(H4LogoTeamNm(M.Role, bBlue), PX(67.f), PY(Y + 28.f), 40.f * K, Ka); }   // 🔴 批評役 D 2 回目: 枠 = 自チームの色（見本）
		else
		{
			// ロールを選んでいる = 点線のひし形と「?」
			const float Cx = 67.f, Cy = Y + 28.f, R = 19.f;
			const FVector2f Pt[4] = { FVector2f(Cx, Cy - R), FVector2f(Cx + R, Cy), FVector2f(Cx, Cy + R), FVector2f(Cx - R, Cy) };
			for (int32 e = 0; e < 4; ++e) { const FVector2f P0 = Pt[e], P1 = Pt[(e + 1) % 4]; for (int32 d = 0; d < 4; ++d) { const float a0 = (float(d) + 0.15f) / 4.f, a1 = (float(d) + 0.65f) / 4.f; Line(FMath::Lerp(P0.X, P1.X, a0), FMath::Lerp(P0.Y, P1.Y, a0), FMath::Lerp(P0.X, P1.X, a1), FMath::Lerp(P0.Y, P1.Y, a1), FLinearColor(1.f, 1.f, 1.f, 0.70f), 1.4f); } }
			H4Text(Canvas, PX(Cx), PY(Cy + 1.f), TEXT("?"), A(FLinearColor(1.f, 1.f, 1.f, 0.85f), 1.f), 18.f * K, 1);
		}
		float Nw = 0.f;
		{ FBigNum Bn; Nw = H4Text(Canvas, PX(104.f), PY(Y + 28.f), M.Name, A(MeetSRGB(0.95f, 0.96f, 0.98f, 1.f), 1.f), 24.f * K, 0); }
		if (M.bMe) { LTex(PX(104.f) + Nw + 12.f * K, PY(Y + 20.f), 45.5f * K, 18.5f * K, TEXT("H4M_meeting_you"), A(CMl, 1.f)); }
		const float Rk = EaseOut((NowR - M.ReadyT) / 0.12f);   // ✓ は 120 ms で現れる
		if (M.bReady) { Lay(TEXT("H4M_meeting_status_ready"), 340.f, Y + 20.5f, 88.f, 22.5f, FLinearColor(CMl.R, CMl.G, CMl.B, bMock ? 1.f : Rk)); }
		else if (M.Role < 0) { Lay(TEXT("H4M_meeting_status_choosing"), 291.5f, Y + 22.f, 136.f, 19.5f, Gray); }
		else { Lay(TEXT("H4M_meeting_status_planning"), 376.5f, Y + 21.f, 51.5f, 21.5f, Gray); }
	}
	// 6. ステッカーの棚（六角 = 左右が尖る・半径 36・1〜8）
	Head(TEXT("H4M_meeting_head_sticker"), 39.5f, 537.5f, 107.5f, 25.f, 160.f, 435.f);
	static const TCHAR* SkNm[8] = { TEXT("H4MS_attack"), TEXT("H4MS_defend"), TEXT("H4MS_rally"), TEXT("H4MS_caution"), TEXT("H4MS_enemy"), TEXT("H4MS_ambush"), TEXT("H4MS_relic"), TEXT("H4MS_flank") };
	static const TCHAR* SkLab[8] = { TEXT("H4M_meeting_sticker_name_attack"), TEXT("H4M_meeting_sticker_name_defend"), TEXT("H4M_meeting_sticker_name_rally"), TEXT("H4M_meeting_sticker_name_caution"),
	                                 TEXT("H4M_meeting_sticker_name_enemy"), TEXT("H4M_meeting_sticker_name_ambush"), TEXT("H4M_meeting_sticker_name_relic"), TEXT("H4M_meeting_sticker_name_flank") };
	static const float SkLb[8][4] = { { 59.f, 643.5f, 45.5f, 19.5f }, { 162.5f, 643.5f, 31.f, 19.5f }, { 258.f, 643.5f, 33.5f, 19.5f }, { 354.5f, 643.5f, 32.5f, 19.f },
	                                  { 73.5f, 755.5f, 19.f, 19.5f }, { 148.f, 755.5f, 60.5f, 19.5f }, { 247.f, 756.f, 57.f, 18.5f }, { 341.f, 756.f, 59.5f, 19.f } };
	const int32 Sel = XGearCCMeet::SelSticker();
	for (int32 k = 0; k < 8; ++k)
	{
		const float Cx = 82.f + 96.f * float(k % 4), Cy = 604.f + 112.f * float(k / 4), R = 36.f;
		const bool bSel = (k == Sel);
		if (bSel) { LTex(PX(Cx - R * 1.25f), PY(Cy - R * 1.25f), R * 2.5f * K, R * 2.5f * K, TEXT("H4MC_hex_fill"), A(FLinearColor(CM.R, CM.G, CM.B, 0.22f), 1.f)); }
		LTex(PX(Cx - R), PY(Cy - R), R * 2.f * K, R * 2.f * K, TEXT("H4MC_hex_fill"), A(MeetSRGB(0.039f, 0.055f, 0.086f, 0.82f), 1.f));
		LTex(PX(Cx - R), PY(Cy - R), R * 2.f * K, R * 2.f * K, TEXT("H4MC_hex_line"), A(bSel ? CMl : FLinearColor(1.f, 1.f, 1.f, 0.80f), 1.f));
		H4Img(FName(SkNm[k]), PX(Cx), PY(Cy), R * 2.f * K * 0.92f, Ka);
		H4Text(Canvas, PX(Cx - 31.f), PY(Cy - 34.f), FString::Printf(TEXT("%d"), k + 1), A(MeetSRGB(0.92f, 0.94f, 0.97f, 1.f), 1.f), 14.f * K, 1);
		Lay(SkLab[k], SkLb[k][0], SkLb[k][1], SkLb[k][2], SkLb[k][3], bSel ? CMl : MeetSRGB(0.80f, 0.83f, 0.88f, 1.f));
		Hit(Cx - R, Cy - R, R * 2.f, R * 2.f, 51 + k);
	}
	// 7. 操作（キーの枠 + 焼き込みの字）
	Head(TEXT("H4M_meeting_head_controls"), 38.5f, 838.5f, 46.5f, 26.5f, 98.f, 435.f);
	{
		static const TCHAR* Kc[5] = { TEXT("左ボタン長押し"), TEXT("1~8"), TEXT("右クリック"), TEXT("Z"), TEXT("C") };
		static const float Kw[5] = { 112.f, 44.f, 84.f, 24.f, 24.f };
		static const TCHAR* Hn[5] = { TEXT("H4M_meeting_hint_left_hold"), TEXT("H4M_meeting_hint_num"), TEXT("H4M_meeting_hint_right"), TEXT("H4M_meeting_hint_z"), TEXT("H4M_meeting_hint_c") };
		static const float Hw[5][2] = { { 190.5f, 23.f }, { 279.f, 21.5f }, { 210.f, 21.5f }, { 64.f, 20.5f }, { 146.f, 21.5f } };
		for (int32 j = 0; j < 5; ++j)
		{
			const float Cy = 889.f + 34.f * float(j);
			const float Tw = H4Text(Canvas, PX(40.f) + 7.f * K, PY(Cy + 0.5f), Kc[j], A(MeetSRGB(0.92f, 0.94f, 0.97f, 1.f), 1.f), 14.f * K, 0) / K;   // キーの字 = UI の字 = 下限で描く（枠の幅は字の幅から）
			const float Bw = FMath::Max(24.f, Tw + 14.f);
			(void)Kw;
			Plate(40.f, Cy - 12.f, Bw, 24.f, 3.f, MeetSRGB(0.04f, 0.055f, 0.086f, 0.60f), FLinearColor(1.f, 1.f, 1.f, 0.55f), 1.f);
			Lay(Hn[j], 40.f + Bw + 12.f, Cy - Hw[j][1] * 0.5f, Hw[j][0], Hw[j][1], MeetSRGB(0.84f, 0.87f, 0.92f, 1.f));
		}
	}
	// 8. 盤面（すりガラス + 薄い方眼 + 真上から写した盤面の絵 + 名前）
	Plate(470.f, 150.f, 980.f, 868.f, 18.f, MeetSRGB(0.03f, 0.045f, 0.072f, 0.55f), FLinearColor(1.f, 1.f, 1.f, 0.36f), 1.3f);
	for (float Gx = 470.f + 48.f; Gx < 1450.f; Gx += 48.f) { Line(Gx, 152.f, Gx, 1016.f, FLinearColor(1.f, 1.f, 1.f, 0.06f), 1.f); }
	for (float Gy = 150.f + 48.f; Gy < 1018.f; Gy += 48.f) { Line(472.f, Gy, 1448.f, Gy, FLinearColor(1.f, 1.f, 1.f, 0.06f), 1.f); }
	Lay(TEXT("H4M_meeting_board_name"), 494.5f, 171.f, 136.5f, 22.5f, FLinearColor::White);
	const float BdS = 820.f, BdX = 960.f - BdS * 0.5f, BdY = 592.f - BdS * 0.5f;
	const FBox2D BoardPx(FVector2D(PX(BdX), PY(BdY)), FVector2D(PX(BdX + BdS), PY(BdY + BdS)));
	XGearCCMeet::SetBoardRect(BoardPx);
	XGearCCMeet::SetPxPerUnit(K);
	const bool bFlip = (Mine == 1);   // 自チームの出撃を下 = チーム B は 180° 回す（絵はチーム A の向きで撮った）
	LTex(PX(BdX), PY(BdY), BdS * K, BdS * K, TEXT("H4MC_board_halo_b"), A(FLinearColor(1.f, 1.f, 1.f, 1.f), 1.f), bFlip ? UE_PI : 0.f);
	auto UV = [&](const FVector2f& U) { return FVector2f(PX(BdX + U.X * BdS), PY(BdY + U.Y * BdS)); };
	auto World = [&](float Xm, float Ym)   // 盤面の座標（m）→ 盤面の絵の 0〜1（絵 = 真上・±250 m・北 = 上 = チーム A の向き・h4_meet_assets.py）
	{
		FVector2f U((Xm + 250.f) / 500.f, 1.f - (Ym + 250.f) / 500.f);
		if (bFlip) { U = FVector2f(1.f, 1.f) - U; }
		return U;
	};
	{
		struct FLab { const TCHAR* Id; float Xm, Ym, Wd, Hd, Dy; int32 Col; };   // Col 0 = 白 / 1 = 自チーム / 2 = 相手
		const float Sy = bFlip ? -1.f : 1.f;
		const FLab Labs[] = {
			{ TEXT("H4M_meeting_map_enemy_spawn"), 0.f, 196.f * Sy, 64.5f, 20.5f, -52.f, 2 }, { TEXT("H4M_meeting_map_own_spawn"), 0.f, -196.f * Sy, 33.5f, 20.5f, 52.f, 1 },
			{ TEXT("H4M_meeting_map_west_gate"), -215.f, 0.f, 49.f, 19.5f, 56.f, 0 }, { TEXT("H4M_meeting_map_east_gate"), 215.f, 0.f, 49.5f, 20.5f, 56.f, 0 },
			{ TEXT("H4M_meeting_map_core"), 0.f, 0.f, 33.f, 18.5f, 98.f, 0 },
			{ TEXT("H4M_meeting_map_islet"), -125.9f, -101.95f, 33.5f, 20.5f, -50.f, 0 }, { TEXT("H4M_meeting_map_islet"), -125.9f, 101.95f, 33.5f, 20.5f, -50.f, 0 } };
		for (const FLab& Lb : Labs)
		{
			const FVector2f P = UV(World(Lb.Xm, Lb.Ym));
			const FLinearColor C = Lb.Col == 1 ? CMl : (Lb.Col == 2 ? LiftS(CT, 0.15f) : MeetSRGB(0.86f, 0.89f, 0.93f, 1.f));
			LTex(P.X - Lb.Wd * 0.5f * K, P.Y + Lb.Dy * K - Lb.Hd * 0.5f * K, Lb.Wd * K, Lb.Hd * K, Lb.Id, A(C, 1.f));
		}
	}
	// 9. 盤面の上の物（味方の軌道 → ステッカー → ポインター）
	const FBox2D Clip = BoardPx;
	for (const XGearCCMeet::FLine& L : XGearCCMeet::Lines())
	{
		if (L.Pts.Num() < 2) { continue; }
		TArray<FVector2f> Sp;
		{
			// 🔴 段 D 直し 5: Catmull-Rom で 4 つに割る（線を滑らかに・端は端の点を繰り返す）
			TArray<FVector2f> Raw;
			for (const FVector2f& U : L.Pts) { Raw.Add(UV(U)); }
			const int32 Nr = Raw.Num();
			for (int32 i = 0; i + 1 < Nr; ++i)
			{
				const FVector2f P0 = Raw[FMath::Max(0, i - 1)], P1 = Raw[i], P2 = Raw[i + 1], P3 = Raw[FMath::Min(Nr - 1, i + 2)];
				for (int32 k = 0; k < 4; ++k)
				{
					const float t = float(k) / 4.f, t2 = t * t, t3 = t2 * t;
					Sp.Add(0.5f * ((2.f * P1) + (P2 - P0) * t + (2.f * P0 - 5.f * P1 + 4.f * P2 - P3) * t2 + (3.f * P1 - P0 - 3.f * P2 + P3) * t3));
				}
			}
			if (Nr > 0) { Sp.Add(Raw.Last()); }
		}
		for (int32 g = 0; g < 3; ++g)
		{
			static const float Th[3] = { 12.f, 7.f, 3.4f };
			static const float Al[3] = { 0.12f, 0.22f, 1.f };
			FXGearCCHudPoly Po; Po.Pts = Sp; Po.Col = A(FLinearColor(CMl.R, CMl.G, CMl.B, Al[g]), 1.f); Po.Th = Th[g] * K;
			GL->Polys.Add(Po);
		}
		H4Dot(Sp[0].X, Sp[0].Y, 1.7f * K, A(CMl, 1.f));
		// 始まりから 105 px の所に描いた人のロールの印（ひし形 半径 14）
		float Acc = 0.f;
		for (int32 k = 1; k < Sp.Num(); ++k)
		{
			const float Sg = FVector2f::Distance(Sp[k - 1], Sp[k]);
			if (Acc + Sg >= 105.f * K && L.Role >= 0) { const FVector2f Q = FMath::Lerp(Sp[k - 1], Sp[k], (105.f * K - Acc) / FMath::Max(0.01f, Sg)); { FXGearCCHudPlate Dk; Dk.Pos = FVector2f(Q.X - 9.5f * K, Q.Y - 9.5f * K); Dk.Size = FVector2f(19.f * K, 19.f * K); Dk.Style = 6; Dk.Ghost = 1.f; Dk.Chamfer = 9.5f * K; Dk.Tint = A(MeetSRGB(0.035f, 0.05f, 0.08f, 0.95f), 1.f); GL->Over.Add(Dk); } H4Img(H4LogoTeamNm(L.Role, bBlue), Q.X, Q.Y, 22.f * K, Ka, true); { const float Rq = 14.f * K; FXGearCCHudPoly Dq; Dq.Col = A(CMl, 1.f); Dq.Th = 1.4f * K; Dq.Pts = { FVector2f(Q.X, Q.Y - Rq), FVector2f(Q.X + Rq, Q.Y), FVector2f(Q.X, Q.Y + Rq), FVector2f(Q.X - Rq, Q.Y), FVector2f(Q.X, Q.Y - Rq) }; GL->Polys.Add(Dq); } break; }
			Acc += Sg;
		}
		if (!L.bOpen)   // 離した所に矢印（長さ 22）
		{
			const FVector2f E = Sp.Last();
			FVector2f Pv = Sp[FMath::Max(0, Sp.Num() - 2)];
			for (int32 k = Sp.Num() - 2; k >= 0; --k) { if (FVector2f::Distance(Sp[k], E) >= 6.f * K) { Pv = Sp[k]; break; } }
			const FVector2f D = (E - Pv).GetSafeNormal();
			const float Ang = FMath::Atan2(D.Y, D.X);
			LTex(E.X - 11.f * K, E.Y - 11.f * K, 22.f * K, 22.f * K, TEXT("H4MC_arrow"), A(CMl, 1.f), Ang, true);
		}
	}
	for (const XGearCCMeet::FSticker& Sk : XGearCCMeet::Stickers())
	{
		const FVector2f P = UV(Sk.P);
		const float Sc = bMock ? 1.f : 1.f + 0.25f * (1.f - EaseOut((NowR - Sk.T0) / 0.16f));   // 置いた時 1.25 → 1.0 倍を 160 ms
		const float R = 25.f * K * Sc;
		LTex(P.X - R, P.Y - R, R * 2.f, R * 2.f, TEXT("H4MC_hex_fill"), A(MeetSRGB(0.039f, 0.055f, 0.086f, 0.82f), 1.f), 0.f, true);   // 線の上（Over）
		LTex(P.X - R, P.Y - R, R * 2.f, R * 2.f, TEXT("H4MC_hex_line"), A(CMl, 1.f), 0.f, true);
		H4Img(FName(SkNm[FMath::Clamp(Sk.Kind, 0, 7)]), P.X, P.Y, R * 2.f * 0.92f, Ka, true);
		SmallText(P.X, P.Y + R + 9.f * K, Sk.Name, MeetSRGB(0.84f, 0.87f, 0.92f, 1.f), 12.f * K, 1, 1);
	}
	for (const XGearCCMeet::FPtr& Pt : XGearCCMeet::Ptrs())
	{
		if (!Pt.bOn) { continue; }
		const FVector2f P = UV(Pt.P);
		if (!Clip.IsInside(FVector2D(P.X, P.Y))) { continue; }
		if (Pt.bDown)   // 押している間 = 塗りのある輪（自チームの色 30 %）+ 輪の線
		{
			FXGearCCHudPlate Rg; Rg.Pos = FVector2f(P.X - 22.f * K, P.Y - 22.f * K); Rg.Size = FVector2f(44.f * K, 44.f * K); Rg.Style = 6; Rg.Ghost = 1.f; Rg.Chamfer = 22.f * K; Rg.Tint = A(FLinearColor(CM.R, CM.G, CM.B, 0.30f), 1.f); GL->Over.Add(Rg);
			H3Arc(P.X, P.Y, 22.f * K, 1.f, A(FLinearColor(CMl.R, CMl.G, CMl.B, 0.95f), 1.f), 2.f * K);
		}
		LTex(P.X - 2.f * K, P.Y - 2.f * K, 26.f * K, 26.f * K, TEXT("H4MC_pointer_edge"), A(FLinearColor(1.f, 1.f, 1.f, 0.95f), 1.f), 0.f, true);   // 縁 = 白   // 線の上（Over）
		LTex(P.X - 2.f * K, P.Y - 2.f * K, 26.f * K, 26.f * K, TEXT("H4MC_pointer"), A(CMl, 1.f), 0.f, true);   // 矢印 = 自チームの色（見本）
		// 名前の札（ロールの印 + 名前）
		const float Tx = P.X + 20.f * K, Ty = P.Y + 8.f * K;   // 🔴 批評役 D 2 回目: 指先の右・矢印の中ほど（下の名前とぶつからない）
		const float Tw = float(UXGearCCHudWidget::MeasurePx(Pt.Name, LookNamePx() > 0.f ? LookNamePx() : 14.f * K, 1, 0.f).X);
		FXGearCCHudPlate Tg; Tg.Pos = FVector2f(Tx, Ty - 11.f * K); Tg.Size = FVector2f(Tw + 34.f * K, 22.f * K); Tg.Style = 6; Tg.Ghost = 1.f; Tg.Chamfer = 3.f * K;
		Tg.Tint = A(MeetSRGB(0.035f, 0.05f, 0.08f, 0.82f), 1.f); Tg.EdgeCol = A(CMl, 1.f); Tg.EdgeW = 1.1f * K;
		GL->Over.Add(Tg);   // 線の上（Over）
		if (Pt.Role >= 0) { H4Img(H4LogoTeamNm(Pt.Role, bBlue), Tx + 12.f * K, Ty, 19.f * K, Ka, true); }
		SmallText(Tx + 23.f * K, Ty, Pt.Name, MeetSRGB(0.95f, 0.96f, 0.98f, 1.f), 14.f * K, 0, 0);
	}
	// 10. 右 = ロールの札（自分の選択 = チームの色の枠・「選択中」/ 味方が選んだ = 灰 + 名前 / 空き）
	Head(TEXT("H4M_meeting_head_role"), 1480.5f, 166.5f, 65.5f, 23.f, 1558.f, 1875.f);
	{
		static const TCHAR* RNm[5] = { TEXT("H4M_meeting_role_assault"), TEXT("H4M_meeting_role_defender"), TEXT("H4M_meeting_role_support"), TEXT("H4M_meeting_role_operator"), TEXT("H4M_meeting_role_jammer") };
		static const TCHAR* RDs[5] = { TEXT("H4M_meeting_role_assault_desc"), TEXT("H4M_meeting_role_defender_desc"), TEXT("H4M_meeting_role_support_desc"), TEXT("H4M_meeting_role_operator_desc"), TEXT("H4M_meeting_role_jammer_desc") };
		static const float RNb[5][4] = { { 1591.f, 231.5f, 111.f, 30.5f }, { 1590.f, 359.5f, 195.f, 33.f }, { 1589.5f, 489.5f, 112.5f, 32.5f }, { 1589.5f, 620.5f, 169.5f, 31.5f }, { 1589.5f, 751.f, 112.f, 32.f } };
		static const float RDb[5][4] = { { 1588.5f, 272.5f, 88.5f, 22.5f }, { 1588.f, 402.5f, 70.f, 22.f }, { 1589.f, 533.f, 89.f, 22.f }, { 1588.5f, 662.5f, 89.5f, 22.5f }, { 1588.f, 792.5f, 90.f, 22.5f } };
		for (int32 r = 0; r < 5; ++r)
		{
			const float Y = 200.f + 130.f * float(r);
			FString Holder;
			bool bMineR = false;
			for (const XGearCCMeet::FMember& M : Mem) { if (M.Role == r) { if (M.bMe) { bMineR = true; } else { Holder = M.Name; } } }
			const bool bTaken = !bMineR && !Holder.IsEmpty();
			Plate(1480.f, Y, 400.f, 118.f, 14.f, bMineR ? FLinearColor(CM.R * 0.25f, CM.G * 0.25f, CM.B * 0.25f, 0.55f) : MeetSRGB(0.035f, 0.05f, 0.08f, 0.60f),
			      bMineR ? CMl : FLinearColor(1.f, 1.f, 1.f, bTaken ? 0.16f : 0.75f), bMineR ? 1.8f : 1.3f);   // 空きの札 = 白い枠
			Diamond(1534.f, Y + 59.f, 36.f, bMineR ? CMl : FLinearColor(1.f, 1.f, 1.f, bTaken ? 0.25f : 0.75f), bMineR ? 1.8f : 1.3f);
			H4Img(bMineR ? H4LogoTeamNm(r, bBlue) : H4LogoNm(r), PX(1534.f), PY(Y + 59.f), 56.f * K, Ka, false, bTaken ? 0.90f : 1.f);   // 🔴 批評役 D 2 回目: 取られた札もロゴは白（字は灰）   // 🔴 批評役 1 回目: 選んでいない札の印 = 白（取られた札 = 灰）
			Lay(RNm[r], RNb[r][0], RNb[r][1], RNb[r][2], RNb[r][3], bTaken ? MeetSRGB(0.588f, 0.620f, 0.675f, 1.f) : FLinearColor::White);
			Lay(RDs[r], RDb[r][0], RDb[r][1], RDb[r][2], RDb[r][3], bTaken ? MeetSRGB(0.47f, 0.50f, 0.557f, 1.f) : MeetSRGB(0.80f, 0.83f, 0.88f, 1.f));
			if (bMineR) { Lay(TEXT("H4M_meeting_card_mine"), 1816.f, 215.f + 130.f * float(r), 52.5f, 21.5f, CMl); }
			else if (bTaken) { SmallText(PX(1868.f), PY(226.f + 130.f * float(r)), Holder, MeetSRGB(0.80f, 0.84f, 0.90f, 1.f), 17.f * K, 2, 1); }   // 🔴 段 D 直し 6: 札の味方の名前 = 名札（p228）= 下限の外の大きさ（下限の大きさでは長いロール名ディフェンダーとぶつかった）
			else { Lay(TEXT("H4M_meeting_card_free"), 1832.5f, 215.f + 130.f * float(r), 35.f, 21.f, MeetSRGB(0.84f, 0.87f, 0.92f, 1.f)); }
			Hit(1480.f, Y, 400.f, 118.f, r + 1);
		}
	}
	// 11. 準備完了（Space）= 自チームの色の線 2.4 + 中を自チームの色 20 %（押した = 濃く + ✓）
	{
		const bool bRd = XGearCCMeet::MyReady();
		Plate(1480.f, 874.f, 400.f, 96.f, 16.f, FLinearColor(CM.R, CM.G, CM.B, bRd ? 0.36f : 0.20f), CM, 2.4f);
		{
			const float Tw = H4Text(Canvas, PX(1505.f) + 8.f * K, PY(922.5f), TEXT("Space"), A(MeetSRGB(0.94f, 0.96f, 0.98f, 1.f), 1.f), 15.f * K, 0) / K;
			Plate(1505.f, 907.f, FMath::Max(64.f, Tw + 16.f), 30.f, 4.f, MeetSRGB(0.04f, 0.055f, 0.086f, 0.55f), FLinearColor(1.f, 1.f, 1.f, 0.70f), 1.2f);
		}
		Lay(TEXT("H4M_meeting_ready"), 1620.5f, 905.f, 158.5f, 41.f, FLinearColor::White);
		if (bRd) { FBigNum Bn; H4Text(Canvas, PX(1606.f), PY(925.f), TEXT("✓"), A(FLinearColor(1.f, 1.f, 1.f, 1.f), 1.f), 30.f * K, 2); }
		Lay(TEXT("H4M_meeting_ready_note"), 1503.5f, 981.5f, 354.f, 19.5f, MeetSRGB(0.78f, 0.81f, 0.86f, 1.f));
		Hit(1480.f, 874.f, 400.f, 96.f, 47);
	}
	if (FadeK <= 0.f) { XGearCCFlow::SetHits(HitB, HitA); }
	if (NowR - MeetLogT >= 10.f || NowR < MeetLogT)
	{
		MeetLogT = NowR;
		UE_LOG(LogTemp, Warning, TEXT("[CC-MEET] 作戦会議の画面: 残り %.1f 秒・人数 %d・自分のロール %d・準備 %s・線 %d 本（点 %d）・ステッカー %d・ポインター %d ｜ 盤面の絵 (%.0f, %.0f)〜(%.0f, %.0f)・向き %s・見本の場面 %d"),
		       XGearCCMeet::Remaining(NowR), Mem.Num(), XGearCCMeet::MyRole(), XGearCCMeet::MyReady() ? TEXT("済み") : TEXT("まだ"), XGearCCMeet::Lines().Num(), XGearCCMeet::CountPts(0),
		       XGearCCMeet::Stickers().Num(), XGearCCMeet::Ptrs().Num(), BoardPx.Min.X, BoardPx.Min.Y, BoardPx.Max.X, BoardPx.Max.Y, bFlip ? TEXT("チーム B = 180°") : TEXT("チーム A"), bMock ? 5 : 0);
	}
}

void AXGearCCHUD::MeetMockFill(AXGearCCPawn* Me, float NowR)
{
	// 見本の場面 5（xgear.CCHudMock 5）= 見本の絵 XGEAR_HUD4_meeting_mock に近い会議（1 チーム 4 人 = 本当の人数・VEX はロールを選んでいる）
	if (MeetMockT >= 0.f && NowR - MeetMockT < 0.5f) { return; }
	MeetMockT = NowR;
	if (!XGearCCMeet::Live()) { XGearCCMeet::Begin(NowR - 12.f, 0); }
	XGearCCMeet::SetMyRole(0);
	TArray<XGearCCMeet::FMember>& M = XGearCCMeet::Members();
	M.Reset();
	auto Add = [&](const TCHAR* N, int32 R, bool bReady, bool bMe) { XGearCCMeet::FMember X; X.Name = N; X.Role = R; X.bHuman = true; X.bReady = bReady; X.bMe = bMe; X.ReadyT = -99.f; M.Add(X); };
	Add(TEXT("NOVA"), 0, false, true); Add(TEXT("HARROW"), 1, true, false); Add(TEXT("KLIO"), 2, true, false); Add(TEXT("VEX"), -1, false, false);
	// 見本の絵の座標（盤面の円 = 中心 (960, 585)・半径 390）→ 盤面の絵の 0〜1（中心 0.5・半径 0.5 × 390 / 410）
	auto U = [](float X, float Y) { return FVector2f(0.5f + (X - 960.f) / 820.f * 1.0f, 0.5f + (Y - 585.f) / 820.f * 1.0f); };
	TArray<XGearCCMeet::FLine>& Ls = XGearCCMeet::Lines();
	Ls.Reset();
	auto Ln = [&](const TCHAR* N, int32 R, const float* P, int32 Np) { XGearCCMeet::FLine L; L.Name = N; L.Role = R; L.Owner = 1; L.bOpen = false; L.T0 = 0.f; for (int32 q = 0; q < Np; ++q) { L.Pts.Add(U(P[q * 2], P[q * 2 + 1])); } Ls.Add(L); };
	static const float LnO[] = { 990.f, 900.f, 1040.f, 820.f, 1100.f, 700.f, 1115.f, 560.f, 1080.f, 430.f, 1010.f, 340.f, 960.f, 300.f, 900.f, 290.f };
	static const float LnN[] = { 1010.f, 900.f, 1100.f, 850.f, 1180.f, 780.f, 1240.f, 690.f, 1260.f, 580.f, 1235.f, 490.f, 1190.f, 430.f };
	static const float LnK[] = { 930.f, 900.f, 840.f, 850.f, 740.f, 760.f, 665.f, 660.f, 640.f, 600.f, 690.f, 575.f, 850.f, 562.f };
	static const float LnH[] = { 960.f, 895.f, 962.f, 820.f, 958.f, 760.f, 960.f, 705.f };
	Ln(TEXT("ORRERY"), 3, LnO, UE_ARRAY_COUNT(LnO) / 2);
	Ln(TEXT("NOVA"), 0, LnN, UE_ARRAY_COUNT(LnN) / 2);
	Ln(TEXT("KLIO"), 2, LnK, UE_ARRAY_COUNT(LnK) / 2);
	Ln(TEXT("HARROW"), 1, LnH, UE_ARRAY_COUNT(LnH) / 2);
	TArray<XGearCCMeet::FSticker>& Ss = XGearCCMeet::Stickers();
	Ss.Reset();
	auto Sk = [&](int32 Kd, float X, float Y, const TCHAR* N) { XGearCCMeet::FSticker S; S.Kind = Kd; S.P = U(X, Y); S.Name = N; S.Owner = 1; S.T0 = 0.f; Ss.Add(S); };
	Sk(4, 810.f, 268.f, TEXT("ORRERY")); Sk(3, 962.f, 400.f, TEXT("HARROW")); Sk(2, 625.f, 482.f, TEXT("KLIO")); Sk(0, 1062.f, 512.f, TEXT("NOVA")); Sk(6, 1293.f, 585.f, TEXT("NOVA")); Sk(7, 1221.f, 885.f, TEXT("NOVA")); Sk(5, 747.f, 428.f, TEXT("KLIO"));
	TArray<XGearCCMeet::FPtr>& Ps = XGearCCMeet::Ptrs();
	Ps.Reset();
	auto Pt = [&](const TCHAR* N, int32 R, float X, float Y, bool bDown) { XGearCCMeet::FPtr P; P.Name = N; P.Role = R; P.P = U(X, Y); P.bDown = bDown; P.bOn = true; P.Owner = 1; Ps.Add(P); };
	Pt(TEXT("ORRERY"), 3, 893.f, 288.f, false); Pt(TEXT("NOVA"), 0, 1185.f, 425.f, true); Pt(TEXT("VEX"), -1, 793.f, 718.f, false);
}

void AXGearCCHUD::DrawH4MeetingOverlay(AXGearCCPawn* Me)
{
	// 🔴 HUD4 段 D: 見本の場面 5（試合の上に会議）と出撃の後の 250 ms（消える動き）= 上の層へ描く
	if (!Me || !Canvas || !GL || XGearCCCfg::Hud4() == 0) { return; }   // 🔴 HUD4 で描くフレーム（Hud4Live）は試合の中だけ = 口を見る
	const bool bMock5 = XGearCCCfg::HudMock() == 5;
	const float Fk = bMock5 ? 0.f : XGearCCMeet::FadeOutK(GetWorld()->GetRealTimeSeconds());
	if (!bMock5 && Fk <= 0.f) { return; }
	FXGearCCHudList* const PrevGL = GL;
	GL = &HudListTop;
	DrawH4Meeting(Me, Fk);
	GL = PrevGL;
}

void AXGearCCHUD::H4PostSync()
{
	// 🔴 HUD4（xgear.CCHud4Blur 2）= Slate の post buffer: SPostBufferUpdate を HUD のウィジェット（Z 5 = AddToViewport(-5) + 10）の下（Z −6）に置き、
	//   Slate.CopyBackbufferToSlatePostRenderTargets 1・post buffer 0 を半分の解像度に。すりガラスの材（M_CC_UI_Glass4P）が /Engine/EngineResources/SlatePost0_RT を画面の座標で読み、板の形の内だけ 7 × 7 でぼかす。
	//   口 1・0 の間は置かない（材が post buffer を読まない = 写しも起きない）
	const bool bWant = (XGearCCCfg::Hud4Live() || GH4VicOn) && XGearCCCfg::Hud4Blur() == 2 && GH4PostOk;   // 🔴 段 G3: 勝利の演出の間も
	static IConsoleVariable* CvCopy = IConsoleManager::Get().FindConsoleVariable(TEXT("Slate.CopyBackbufferToSlatePostRenderTargets"));
	if (bWant)
	{
		{
			// 使えるか（1 回だけ）: 設定・写しの cvar・post RT（/Engine/EngineResources/SlatePost0_RT）
			static int32 GChk = -1;
			if (GChk < 0)
			{
				USlateRHIRendererSettings* Rs0 = USlateRHIRendererSettings::GetMutable();
				const bool bRt = Rs0 && Rs0->LoadGetPostBufferRT(ESlatePostRT::ESlatePostRT_0) != nullptr;
				GChk = (Rs0 && CvCopy && bRt) ? 1 : 0;
				if (GChk == 0) { UE_LOG(LogTemp, Error, TEXT("[CC-HUD4] 🔴 post buffer が使えない（設定 %d・cvar %d・post RT %d）→ すりガラスのぼかしは板ごと（xgear.CCHud4Blur 1 と同じ）"), Rs0 ? 1 : 0, CvCopy ? 1 : 0, bRt ? 1 : 0); }
			}
			if (GChk == 0) { GH4PostOk = false; return; }
		}
		if (CvCopy && CvCopy->GetInt() != 1) { CvCopy->Set(1, ECVF_SetByCode); }
		if (USlateRHIRendererSettings* Rs = USlateRHIRendererSettings::GetMutable())
		{
			FSlatePostSettings& Ps = Rs->GetMutableSlatePostSetting(ESlatePostRT::ESlatePostRT_0);
			if (Ps.Resolution != ESlatePostResolution::Half) { Ps.Resolution = ESlatePostResolution::Half; }
		}
		if (!H4PostW.IsValid() && GEngine && GEngine->GameViewport)
		{
			TSharedRef<SPostBufferUpdate> Pw = SNew(SPostBufferUpdate);
			ESlatePostRT Bufs[1] = { ESlatePostRT::ESlatePostRT_0 };
			Pw->SetBuffersToUpdate(TArrayView<ESlatePostRT>(Bufs, 1));
			GEngine->GameViewport->AddViewportWidgetContent(Pw, -6);
			H4PostW = Pw;
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4] post buffer の写しを置いた（Z −6・HUD の下）= すりガラスの 1 枚のぼかし（xgear.CCHud4Blur 2）"));
		}
	}
	else if (H4PostW.IsValid())
	{
		if (GEngine && GEngine->GameViewport) { GEngine->GameViewport->RemoveViewportWidgetContent(H4PostW.ToSharedRef()); }
		H4PostW.Reset();
		if (CvCopy && CvCopy->GetInt() != 0) { CvCopy->Set(0, ECVF_SetByCode); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4] post buffer の写しを外した（xgear.CCHud4Blur %d）"), XGearCCCfg::Hud4Blur());
	}
}

// ════ 🔴 HUD4b 段 G3（Ric 2026-12-15・docs/94 §2.19 C・見本 hud4_motion_victory_v1）: 勝利の演出 ════
namespace
{
	float GVicT0 = -1.f;               // 勝ちを見た時刻（実時間）
	bool bGVicMock = false;            // 見本の口で流している
	int32 GVicMockLast = 0;
	TWeakObjectPtr<ACameraActor> GVicCam;
	float GVicLogT = -99.f;
	float H4EaseIO(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X * (3.f - 2.f * X); }
}

void AXGearCCHUD::H4VicCamera(AXGearCCPawn* Me, bool bOn)
{
	APlayerController* Pc = PlayerOwner;
	if (!bOn)
	{
		if (GVicCam.IsValid())
		{
			if (Pc && Pc->GetViewTarget() == GVicCam.Get()) { Pc->SetViewTargetWithBlend(Pc->GetPawn() ? static_cast<AActor*>(Pc->GetPawn()) : static_cast<AActor*>(Me), 0.f); }
			GVicCam->Destroy();
			UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 勝ちのカメラを戻した"));
		}
		GVicCam.Reset();
		return;
	}
	if (GVicCam.IsValid() || !Pc || !Me || !GetWorld()) { return; }
	const FVector P = Me->GetActorLocation(), Ofs = XGearCCCfg::H4VicCamOfs();
	const FRotator Yaw(0.f, Me->GetActorRotation().Yaw, 0.f);
	const FVector Fw = Yaw.Vector(), Rt = FRotationMatrix(Yaw).GetScaledAxis(EAxis::Y);
	const FVector Look = P + FVector(0.f, 0.f, XGearCCCfg::H4VicCamLookZ());   // 🔴 直し 6: 見る所の高さ（見本 = 機体の下に床の余白）
	FVector Cam = P + Fw * Ofs.X + Rt * Ofs.Y + FVector(0.f, 0.f, Ofs.Z);
	FHitResult Hit;
	FCollisionQueryParams Qp(SCENE_QUERY_STAT(CCVicCam), false, Me);
	const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Look, Cam, ECC_Visibility, Qp);
	if (bHit) { Cam = Hit.Location - (Cam - Look).GetSafeNormal() * 30.f; }
	FActorSpawnParameters Sp;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ACameraActor* Ca = GetWorld()->SpawnActor<ACameraActor>(Cam, (Look - Cam).Rotation(), Sp);
	if (!Ca) { return; }
	if (UCameraComponent* Cc = Ca->GetCameraComponent()) { Cc->SetFieldOfView(50.f); Cc->bConstrainAspectRatio = false; }
	GVicCam = Ca;
	Pc->SetViewTargetWithBlend(Ca, 0.f);
	UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 勝ちのカメラへ切り替えた: 機体の前 %.0f・横 %.0f・上 %.0f cm（壁 %s・機体からの距離 %.0f cm）"), Ofs.X, Ofs.Y, Ofs.Z, bHit ? TEXT("に当たった = 手前へ") : TEXT("なし"), (Cam - Look).Size());
}

bool AXGearCCHUD::DrawH4Victory(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	GH4VicOn = false;
	if (!Me || !G || !GL || GXGearCCH4Motion == 0 || XGearCCCfg::H4Victory() == 0 || XGearCCCfg::Hud4() == 0 || !UXGearCCHudWidget::Glass4Ready() || XGearCCCfg::HudLook() == 0)
	{
		if (GVicT0 >= 0.f) { GVicT0 = -1.f; bGVicMock = false; }
		H4VicCamera(Me, false);
		return false;
	}
	const float Now = GetWorld()->GetRealTimeSeconds();
	const int32 Mk = XGearCCCfg::H4VicMock();
	if (Mk != GVicMockLast) { GVicMockLast = Mk; if (Mk != 0) { bGVicMock = true; GVicT0 = Now; UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 見本の口で流す（xgear.CCH4VicMock %d）"), Mk); } }
	const bool bWin = G->Phase == EXGearCCPhase::Ended && G->Winner == Me->Team;
	if (bWin && !bGVicMock && GVicT0 < 0.f) { GVicT0 = Now; UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 勝ち = 勝利の演出を始めた（チーム %d・ロール %d）"), int32(Me->Team), int32(Me->RoleIdx)); }
	if (!bWin && !bGVicMock)
	{
		if (GVicT0 >= 0.f) { GVicT0 = -1.f; }
		H4VicCamera(Me, false);
		return false;
	}
	const float V = (Now - GVicT0) / H4Slow();
	if (bGVicMock && V > 6.5f) { bGVicMock = false; GVicT0 = -1.f; H4VicCamera(Me, false); UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 見本の口の流しを終えた")); return false; }
	GH4VicOn = true;
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, Cx = W * 0.5f;
	const FLinearColor Co = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team), Cl = Lift(Co, 0.20f);
	// ① 白い閃き（0〜0.12 秒）
	if (V < 0.12f) { LTile(Canvas, 0.f, 0.f, W, H, FLinearColor(1.f, 1.f, 1.f, 0.55f * (1.f - V / 0.12f))); }
	// ② 光の帯が右から左へ 2 本（0.10〜0.27 秒）
	for (int32 i = 0; i < 2; ++i)
	{
		const float U = (V - (i == 0 ? 0.134f : 0.184f)) / 0.081f;   // 🔴 直し 10（30 fps のコマ）: 上 = V 0.134〜0.215・下 = 0.184〜0.265・長さ 1700（半値の幅 840）・山 +122
		//   // 🔴 直し 8（コマごとに見た）: 2 本とも右から左へ一気に横切る（上 = V 0.11〜0.19・下 = V 0.165〜0.245・長さ約 1300）
		if (U > 0.f && U < 1.f)
		{
			const float Bl = 1700.f * K, Xc = FMath::Lerp(W + Bl * 0.5f, -Bl * 0.5f, U), Ya = (i == 0 ? 267.f : 354.f) * K, Hb = (i == 0 ? 103.f : 67.f) * K;
			for (int32 sl = 0; sl < 40; ++sl) { const float U0 = float(sl) / 40.f, Um = (float(sl) + 0.5f) / 40.f, Ab = 0.28f * FMath::Square(FMath::Sin(Um * UE_PI)); LTile(Canvas, Xc - Bl * 0.5f + Bl * U0, Ya, Bl / 40.f + 1.f, Hb, FLinearColor(0.88f, 0.92f, 1.f, Ab)); }   /* 🔴 直し 13: 17 本では明るさの段が見えた */
		}
	}
	// 題字の塊 = 畳む（3.00〜3.32 秒）までは真ん中・畳む間に 0.35 倍へ縮みながら下の真ん中（y 982）へ・溶ける
	const float Fd = FMath::Clamp((V - 3.06f) / 0.21f, 0.f, 1.f);   // 🔴 直し 10（30 fps のコマ）: V 3.065 = 1 倍・3.132 = 0.71 倍 y 610・3.198 = 0.47 倍 y 794・3.265 = 0.27 倍 y 946 → 3.28 で札に溶ける
	//   // 🔴 直し 6・8: 見本 = V 3.05〜3.25 を等速（3.11 = 0.8 倍・3.18 = 0.6 倍・3.25 = 0.4 倍）
	const float Bs = 1.f - 0.73f * Fd, BCy = (372.f + 574.f * (1.f - FMath::Pow(1.f - Fd, 1.4f))) * K, BA = 1.f - FMath::Clamp((V - 3.265f) / 0.03f, 0.f, 1.f);   // 🔴 直し 6・7: 見本 = 不透明のまま縮んで下り、3.25〜3.31 で札と入れ替わる
	auto BX = [&](float X1080) { return Cx + (X1080 - 960.f) * K * Bs; };
	auto BY = [&](float Y1080) { return BCy + (Y1080 - 372.f) * K * Bs; };
	if (BA > 0.01f)
	{
		// ③ 自チームの色の光が題字の後ろで爆ぜる（0.33〜0.75 秒）
		const float Ub = (V - 0.33f) / 0.42f;
		if (Ub > 0.f && Ub < 1.f)
		{
			const float Gs = 0.6f + 0.9f * H4EaseO(Ub), Ga = 0.70f * FMath::Pow(1.f - Ub, 1.5f);
			LTex(Cx - 700.f * K * Gs * Bs, BCy - 150.f * K * Gs * Bs, 1400.f * K * Gs * Bs, 300.f * K * Gs * Bs, TEXT("H4MO_light_band"), FLinearColor(Cl.R, Cl.G, Cl.B, Ga * BA));
		}
		// ④ 題字の板（0.20〜0.32 秒 = 右から滑り込む・下にすりガラス）= title_plate（形の行 60〜224 = 2 倍の絵）を高さ 90 画素へ
		const float Kp = H4EaseO((V - 0.225f) / 0.06f);   /* 🔴 直し 10: 見本 = V 0.215 は無い・0.248 は右へ約 100 px・0.282 で止まる */
		if (Kp > 0.01f && H4I_title_plate >= 0)
		{
			const float Sc = 0.55f * K * Bs, Dx = (1.f - Kp) * 400.f * K;
			const float Wd = 1060.f * K * Bs, Hd = H4H[H4I_title_plate] * Sc;
			const float PrevDim = GH4Dim;
			GH4Dim = FMath::Max(GH4Dim, FMath::Clamp(GXGearCCH4BandDark, 0.f, 0.95f));   // 🔴 直し 3: 題字の板 = 帯と同じ暗い紺（見本）
			H4Part3(TEXT("title_plate"), H4I_title_plate, BX(960.f) - Wd * 0.5f + Dx, BCy - 144.f * Sc, Wd, Hd, 80.f, 80.f, Kp * BA);
			GH4Dim = PrevDim;
			const float Ltk = FMath::Max(1.f, 3.f * K * Bs);   // 🔴 直し 6: 見本 = 題字の板の上下の線 3 px
			LLine(nullptr, BX(474.f) + Dx, BY(306.f), BX(1446.f) + Dx, BY(306.f), FLinearColor(0.92f, 0.95f, 1.f, 0.95f * Kp * BA), Ltk);
			LLine(nullptr, BX(476.f) + Dx, BY(438.f), BX(1446.f) + Dx, BY(438.f), FLinearColor(0.92f, 0.95f, 1.f, 0.95f * Kp * BA), Ltk);
		}
		// ⑤ 題字（0.27〜0.39 秒 = 1.12 倍から）+ CORE CONQUEST
		const float Kt = FMath::Clamp((V - 0.315f) / 0.033f, 0.f, 1.f);   // 🔴 直し 10（30 fps のコマ）: 見本 = V 0.315 は無い → 0.348 で題字も CORE CONQUEST も一気に全部
		if (Kt > 0.01f)
		{
			const float Ts = Bs;   // 🔴 直し 10: 見本 = 入りで大きさは変わらない
			GFaceForce = 4;   // 🔴 HUD4c 3（Ric 2026-12-16）: 題字 = Chakra Petch Bold Italic（見本と HUD の決まり）= 見本の題字 648 × 105 px ← 152 px（PIL で 約 648 × 106）
			{ FTrack TkV(0.030f); FTrackChar TkcV; H4Text(Canvas, BX(942.5f), BY(372.f), TEXT("VICTORY"), FLinearColor(1.f, 1.f, 1.f, Kt * BA), 152.f * K * Ts, 1); }   /* 🔴 HUD4c 直し 2: 見本 = 字の大きさは同じ・字ごとに 4.5 px 広い（0.030 em を 1 字ずつ）・墨の中心 954.5（UE の斜体は 960 の置きで 972）*/   // 🔴 直し 8: 見本の幅 = 1.13 倍
			GFaceForce = -1;
			FTrack Tk(0.14f); FTrackChar Tkc;   // 🔴 直し 13: 字間が描きに効いていなかった = 1 字ずつ・見本の幅 314 px（字間なし 257 px）→ 0.14 em   // 🔴 直し 10: 見本 = 字間が広い（幅 314 px / UE 258 px）
			GTextHollow = 1.f - FMath::Clamp((V - 0.97f) / 0.10f, 0.f, 1.f);   // 🔴 直し 7: 見本 = 最初は輪郭だけ（V 0.37〜0.97）→ V 1.0 で塗る
			H4Text(Canvas, BX(960.f), BY(270.f), TEXT("CORE CONQUEST"), FLinearColor(0.80f, 0.84f, 0.90f, Kt * BA), 32.f * K * Bs, 1);   /* 🔴 直し 8: 見本 = 畳む間も残る・32 px */   // 🔴 直し 3: 約 1.8 倍 / 直し 7: 畳み始めで消える
			GTextHollow = 0.f;
		}
		// ⑥ 光の筋（0.36〜0.56 秒 + 保つ間に 2 回）が題字の上を左 → 右
		const float Gls[3] = { 0.36f, 1.60f, 2.40f };
		for (const float G0 : Gls)
		{
			const float Ug = (V - G0) / 0.20f;
			if (Ug > 0.f && Ug < 1.f) { const float Gx = FMath::Lerp(456.f, 1464.f, H4EaseIO(Ug)); LTex(BX(Gx) - 275.f * K * Bs, BY(372.f) - 61.f * K * Bs, 550.f * K * Bs, 122.f * K * Bs, TEXT("H4MO_glint_star"), FLinearColor(1.f, 1.f, 1.f, 0.9f * FMath::Sin(Ug * UE_PI) * BA)); }
		}
		// ⑦ 斜めの縞（0.45 秒〜・左上と右下・白と灰を交互に 5 本）
		for (int32 g = 0; g < 2; ++g)
		{
			const float X0 = (g == 0) ? 400.f : 1340.f, Y0 = (g == 0) ? 190.f : 444.f;
			for (int32 i = 0; i < 5; ++i)
			{
				const float Ks = H4EaseO((V - 0.45f - 0.03f * float(i)) / 0.10f);
				if (Ks <= 0.01f) { continue; }
				const float Xs = X0 + 44.f * float(i) + (1.f - Ks) * 12.f * (g == 0 ? -1.f : 1.f) - (g == 0 ? 40.f : 0.f);   // 🔴 直し 13: 見本 = 1.28 倍・間も広い
				const float Kg = 1.f - FMath::Clamp((V - 3.05f) / 0.06f, 0.f, 1.f);   // 🔴 直し 7: 見本 = 斜線は畳み始めで消える
				const FLinearColor Sc2 = (i % 2 == 0) ? FLinearColor(0.95f, 0.97f, 1.f, 0.90f * Ks * BA * Kg) : FLinearColor(0.70f, 0.73f, 0.80f, 0.70f * Ks * BA * Kg);
				H4Slash(Canvas, BX(Xs), BY(Y0 - 8.f), 18.f * K * Bs, 74.f * K * Bs, 34.f * K * Bs, 1.f, Sc2);   /* 🔴 直し 13: 見本 = 高さ 74・寝かせる */
			}
		}
		// ⑧ 🔴 直し 6（見本を測った）: 画面を横切る自チームの色の線 3 本 = y 189・529・589 に右の端から左へ 0.06 秒で伸び、0.04 秒保って 0.06 秒で消える（V 0.68・0.76・0.82）
		//    前 = 1 本を y 452 = 題字の板の下の線と同じ高さ = 見えなかった
		const float Lyy[3] = { 189.f, 529.f, 589.f }, Lt0[3] = { 0.68f, 0.76f, 0.82f };
		for (int32 j = 0; j < 3; ++j)
		{
			const float Uj = (V - Lt0[j]) / 0.06f;
			if (Uj <= 0.f || Uj >= 2.67f) { continue; }
			const float Xs = W * 1.02f - (W * 1.02f - 200.f * K) * H4EaseO(FMath::Min(Uj, 1.f));   // 🔴 直し 13（30 fps のコマ）: 見本 = 左端まで行かず x 約 200 で止まる
			const float La = (Uj < 1.67f ? 0.95f : 0.95f * (1.f - (Uj - 1.67f))) * BA;
			if (La > 0.01f)
			{
				LLine(nullptr, Xs, Lyy[j] * K, W * 1.02f, Lyy[j] * K, FLinearColor(Cl.R, Cl.G, Cl.B, La * 0.22f), FMath::Max(1.f, 9.f * K));
				LLine(nullptr, Xs, Lyy[j] * K, W * 1.02f, Lyy[j] * K, FLinearColor(Cl.R, Cl.G, Cl.B, La), FMath::Max(1.f, 4.f * K));   // 🔴 直し 8: 見本 = 4 px
			}
		}
	}
	// ⑨ 小さな札（ロールのロゴ + VICTORY）= 畳む前の 2.95 秒から先に出る・下の真ん中に残る
	const float Kb = H4EaseO((V - 3.21f) / 0.06f);   // 🔴 直し 10（30 fps のコマ）: 見本 = 3.232 で出始め 3.265 でほぼ全部（直し 8 の 3.15 は早い）   // 🔴 直し 6: 見本 = 畳み終わる所で札が出る
	if (Kb > 0.01f && H4I_badge_plate >= 0)
	{
		const float Sc = 0.5f * K, Wd = 330.f * K, Hd = H4H[H4I_badge_plate] * Sc, X0 = Cx - Wd * 0.5f, Y0 = 982.f * K - 106.f * Sc;
		const float PrevDimB = GH4Dim;
		GH4Dim = FMath::Max(GH4Dim, FMath::Clamp(GXGearCCH4BandDark, 0.f, 0.95f));
		H4Part3(TEXT("badge_plate"), H4I_badge_plate, X0, Y0, Wd, Hd, 160.f, 120.f, Kb);
		GH4Dim = PrevDimB;
		H4Img(H4LogoNm(FMath::Clamp(int32(Me->RoleIdx), 0, 4)), X0 + 128.f * Sc, Y0 + 106.f * Sc, 54.f * Sc, Kb);
		FTrack Tk(0.20f);
		H4Text(Canvas, X0 + 200.f * Sc, 982.f * K, TEXT("VICTORY"), FLinearColor(1.f, 1.f, 1.f, Kb), 34.f * K, 0);
	}
	// ⑩ 0.98 秒で自分の機体のカメラへ
	if (V >= 0.98f && XGearCCCfg::H4VicCam() != 0) { H4VicCamera(Me, true); }
	if (Now - GVicLogT >= 2.f) { GVicLogT = Now; UE_LOG(LogTemp, Warning, TEXT("[CC-H4VIC] 勝利の演出 V %.2f 秒（遅く %.1f）・畳み %.2f・小さな札 %.2f・カメラ %s"), V, H4Slow(), Fd, Kb, GVicCam.IsValid() ? TEXT("自分の機体") : TEXT("いつもの")); }
	return true;
}

// ════ 🔴 HUD4b 段 G4（Ric 2026-12-15・docs/94 §2.19 D・見本 hud4_motion_small_v1）: ダメージの合計・シールドを割った知らせの行・妨害・危険の縁 ════
namespace
{
	TWeakObjectPtr<const UWorld> GSmW;
	float GDmgTot = 0.f, GDmgPopT = -99.f, GDmgPrevNum = 0.f, GDmgPrevT = 0.f, GDmgMatchT0 = -99.f;
	uint32 GDmgSeq = 0;
	int32 GDmgMockLast = 0, GShMockLast = 0, GDmgHits = 0;
	struct FH4Notice { FString Name; int32 Role = 0; int32 Team = 0; float T0 = 0.f; };
	TArray<FH4Notice> GNotices;   // [0] = いちばん新しい（上）
	float GJamT0 = -99.f, GJamEnd = -99.f, GJamMockLast = 0.f, GJamI = 0.f;
	bool bGJamPrev = false;
	int32 GJamN = 0;
	float GSmLogT = -99.f;
	int32 GDangerFrames = 0;
	// 危険の縁の稲光（脈ごとに 3 本・縁のどこか）
	void H4Bolt(float X0, float Y0, float X1, float Y1, int32 Seed, float Amp, const FLinearColor& Col, float Th)
	{
		FRandomStream Rs(Seed);
		const int32 N = 7;
		FVector2f Prev(X0, Y0);
		const FVector2f D(X1 - X0, Y1 - Y0), Nrm(-(Y1 - Y0), X1 - X0);
		const float L = FMath::Max(1.f, D.Size());
		for (int32 i = 1; i <= N; ++i)
		{
			const float T = float(i) / float(N);
			const float J = (i == N) ? 0.f : Rs.FRandRange(-1.f, 1.f) * Amp;
			const FVector2f P = FVector2f(X0, Y0) + D * T + Nrm / L * J;
			LLine(nullptr, Prev.X, Prev.Y, P.X, P.Y, Col, Th);
			Prev = P;
		}
	}
}

void AXGearCCHUD::H4ShieldBreakPush(const FString& Name, int32 InRole, int32 Team)
{
	if (GXGearCCH4Motion == 0 || XGearCCCfg::H4Dmg() == 0) { return; }
	FH4Notice N; N.Name = Name; N.Role = InRole; N.Team = Team; N.T0 = GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f;
	GNotices.Insert(N, 0);
	if (GNotices.Num() > 4) { GNotices.SetNum(4); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-H4SMALL] シールドを割った知らせ: %s（役 %d・チーム %d）・行 %d"), *Name, InRole, Team, GNotices.Num());
}

void AXGearCCHUD::DrawH4Small(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	if (!GL || !Me || !G || GXGearCCH4Motion == 0) { GJamI = 0.f; return; }
	if (GSmW.Get() != GetWorld()) { GSmW = GetWorld(); GDmgTot = 0.f; GDmgSeq = Me->HitSeq; GDmgPrevNum = Me->HitNum; GDmgPrevT = Me->HitNumT; GNotices.Reset(); GJamT0 = -99.f; GJamEnd = -99.f; }
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, U = H / 900.f, Now = GetWorld()->GetRealTimeSeconds();
	const float Sl = H4Slow();
	// ---- ① ダメージの合計（試合の始めから）----
	if (G->MatchStartTime != GDmgMatchT0) { GDmgMatchT0 = G->MatchStartTime; GDmgTot = 0.f; GDmgHits = 0; UE_LOG(LogTemp, Warning, TEXT("[CC-H4SMALL] 試合の始め = ダメージの合計を 0 へ")); }
	if (Me->HitSeq != GDmgSeq)
	{
		const float D = (GDmgPrevT > 0.f && Me->HitNum >= GDmgPrevNum) ? (Me->HitNum - GDmgPrevNum) : Me->HitNum;   // 束（続けて当てた間の和）の増え
		GDmgTot += FMath::Max(0.f, D);
		GDmgHits += int32(Me->HitSeq - GDmgSeq);
		GDmgSeq = Me->HitSeq;
		GDmgPopT = Now;
	}
	GDmgPrevNum = Me->HitNum; GDmgPrevT = Me->HitNumT;
	if (XGearCCCfg::H4DmgMock() != GDmgMockLast) { GDmgMockLast = XGearCCCfg::H4DmgMock(); if (GDmgMockLast > 0) { GDmgTot += float(GDmgMockLast); ++GDmgHits; GDmgPopT = Now; } }
	{
		// 🔴 RI1 段 3: 自分が敵のシールドを割った（当てた本人だけに届く包みの 30 ビット目 → AXGearCCPawn::ShieldBrokeFoeSeq）= 知らせの行・仮の音・相手の所の粒（見通しの門）
		static TWeakObjectPtr<const AXGearCCPawn> GShFoeMe; static uint8 GShFoeSeq = 0;
		if (GShFoeMe.Get() != Me || GXGearCCShieldHud == 0) { GShFoeMe = Me; GShFoeSeq = Me->ShieldBrokeFoeSeq; }
		if (Me->ShieldBrokeFoeSeq != GShFoeSeq)
		{
			GShFoeSeq = Me->ShieldBrokeFoeSeq;
			const AXGearCCPawn* Tg = Me->ShieldBrokeFoe.Get();
			// 🔴 監査 1 巡目 気づき 2: 見えない所の当たり（爆風・ドローン・場）で割った時に、相手の名前と役を出さない（既定）= 見通しの門を通った相手だけ名前と紋章。口 xgear.CCShieldBreakName 1 = いつも名前（Rb の判定待ち）
			const bool bSeenT = Tg && !Tg->IsLookGone() && XGearCCVfx::FoeSeen(GetWorld(), Tg, Me->Team);
			if (Tg) { if (bSeenT || GXGearCCShieldBreakName != 0) { H4ShieldBreakPush(Tg->NameTag, FMath::Clamp(int32(Tg->RoleIdx), 0, 4), int32(Tg->Team)); } else { H4ShieldBreakPush(TEXT("敵"), -1, int32(Tg->Team)); } }
			XGearCCSound::Play(XGearCCSound::EId::CrystalBreak, 0.8f, nullptr, XGearCCSound::FOld::None(), 0.f, 1.25f);   // 仮の音（高い方 = 割った）
			if (bSeenT && !Tg->bDead) { XGearCCFx2::GapFx(GetWorld(), TEXT("SkillHit"), Tg->GetActorLocation() + FVector(0.f, 0.f, 70.f), FRotator(90.f, 0.f, 0.f), false); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SH] 手元: 割った合図（知らせの行・音・粒 %s・行の名前 %s）← %s"), bSeenT ? TEXT("出した") : TEXT("見送った = 見通しが無い"), (bSeenT || GXGearCCShieldBreakName != 0) ? TEXT("出した") : TEXT("出さない = 「敵」"), Tg ? *Tg->NameTag : TEXT("—"));
		}
	}
	if (XGearCCCfg::H4ShieldMock() != GShMockLast)
	{
		GShMockLast = XGearCCCfg::H4ShieldMock();
		static const TCHAR* Names[5] = { TEXT("REON"), TEXT("KAEDE"), TEXT("ORSO"), TEXT("VALE"), TEXT("NOX") };
		if (GShMockLast >= 1 && GShMockLast <= 5) { H4ShieldBreakPush(Names[GShMockLast - 1], GShMockLast - 1, 1 - int32(Me->Team)); }
	}
	const bool bStore = XGearCCCfg::StoreOpen();   // R の画面の間は ①② を隠す
	FTopLayer TlResp(GH4RespTop ? &HudListTop : nullptr);   // リスポーン待ちの間 = ストアと同じ上の層
	const float Ks = XGearCCCfg::Hud4StoreK(), Mr = 24.f * U;
	const float Ly0 = 18.f * U + 83.f * U * Ks, Lh = 120.f * 0.94f * U * Ks;
	const float DmgTop = Ly0 + Lh + 17.f * U * Ks + 48.f * K;   // 🔴 直し 6: 見本 = 品の列から約 50 px   // ストアの値段の字の下
	float NotY = DmgTop;
	if (XGearCCCfg::H4Dmg() != 0 && !bStore && H4I_number_plate >= 0)
	{
		const float Ph = 44.f * K, Sc = Ph / 128.f, Pw = H4W[H4I_number_plate] * Sc, X0 = W - Mr - Pw, Y0 = DmgTop - 28.f * Sc;
		const float Pk = FMath::Clamp((Now - GDmgPopT) / (0.12f * Sl), 0.f, 1.f), Pop = 1.f + 0.08f * (1.f - H4EaseO(Pk));
		const float Fl = FMath::Clamp(1.f - (Now - GDmgPopT) / (0.15f * Sl), 0.f, 1.f);
		H4Part(TEXT("number_plate"), H4I_number_plate, X0, Y0, Sc, 1.f, 1.f + 0.6f * Fl);
		if (Fl > 0.01f) { LTex(X0, Y0 + 14.f * Sc, Pw, 140.f * Sc, TEXT("H4MO_light_band"), FLinearColor(1.f, 1.f, 1.f, 0.35f * Fl)); }   // 板が一瞬光る
		FBigNum Bn;
		H4Text(Canvas, X0 + Pw - 80.f * Sc, Y0 + 92.f * Sc + 4.f * K, H4Num(FMath::RoundToInt(GDmgTot)), FLinearColor::White, 26.f * K * Pop, 2);   // 🔴 直し 4: 右の端から約 20 px 内（見本）
		{
			// 🔴 直し 4（見本）: 四角の置き場に照準の印（丸 + 十字）・小さな見出し「与えたダメージ」
			const float Ix = X0 + 87.f * Sc + 5.f * K, Iy = Y0 + 94.f * Sc + 1.f * K, Lw2 = FMath::Max(1.f, 1.8f * K);   // 🔴 直し 10: 見本 = 1.25 倍
			const FLinearColor Ic(0.95f, 0.97f, 1.f, 0.95f);
			H3Arc(Ix, Iy, 6.9f * K, 1.f, Ic, Lw2);
			LLine(nullptr, Ix - 13.1f * K, Iy, Ix - 4.4f * K, Iy, Ic, Lw2); LLine(nullptr, Ix + 4.4f * K, Iy, Ix + 13.1f * K, Iy, Ic, Lw2);
			LLine(nullptr, Ix, Iy - 13.1f * K, Ix, Iy - 4.4f * K, Ic, Lw2); LLine(nullptr, Ix, Iy + 4.4f * K, Ix, Iy + 13.1f * K, Ic, Lw2);
		}
		H4Text(Canvas, X0 + 87.f * Sc + 22.f * K, Y0 + 94.f * Sc - 15.f * K, TEXT("与えたダメージ"), FLinearColor(0.74f, 0.78f, 0.85f, 0.95f), 15.f * K, 0, 0.68f);   /* 🔴 直し 10: 見本 = 14 % 細く少し暗い */
		NotY = Y0 + 190.f * Sc + 0.f * K;   // 🔴 直し 13: 見本 = 板と 1 行目の間 13 px（UE 7 px）   // 🔴 直し 8: 見本 = 12 px 上
	}
	// ---- ② シールドを割った知らせの行（右寄せ・新しい行が上）----
	for (int32 i = GNotices.Num() - 1; i >= 0; --i) { if ((Now - GNotices[i].T0) / Sl > 4.3f) { GNotices.RemoveAt(i); } }
	if (XGearCCCfg::H4Dmg() != 0 && !bStore && H4I_notif_bar >= 0)
	{
		const float Rh = 30.f * K, Pitch = 46.f * K, Sc = Rh / 44.f, Bw = H4W[H4I_notif_bar] * Sc;   // 🔴 直し 5: 見本の間隔 46 px
		for (int32 i = 0; i < GNotices.Num(); ++i)
		{
			const FH4Notice& Nn = GNotices[i];
			const float Age = (Now - Nn.T0) / Sl;
			const float In = H4EaseO(Age / 0.18f);
			// 下へずれる = この行より新しい行が入った時刻（i 個の新しい行）の入りに合わせて 0.18 秒で動く
			float Shift = float(i);
			if (i > 0) { const float NewAge = (Now - GNotices[i - 1].T0) / Sl; Shift = float(i - 1) + H4EaseO(NewAge / 0.18f); }
			const float A = In * (1.f - H4EaseI((Age - 4.0f) / 0.3f));
			if (A <= 0.01f) { continue; }
			const float Y0 = NotY + Pitch * Shift, X1 = W - Mr + (1.f - In) * 24.f * K;
			/* 🔴 直し 7: 行の板は描かない（見本 = 行の後ろに帯は見えない）= 斜めの印の線だけ */
			H4Slash(Canvas, X1 - 26.f * K, Y0 + Rh * 0.5f - 16.f * K, 13.f * K, 24.f * K, 12.f * K, -1.f, FLinearColor(0.95f, 0.97f, 1.f, 0.95f * A));   /* 🔴 直し 13: 見本 = 行の右端は板の右端にそろう・斜線 1.2 倍 */   /* 🔴 直し 10: 見本 = 太い白の平行四辺形・字の 25 px 右 */   // 🔴 直し 8: 見本 = 字と同じ高さの白い斜線 1 本   // 🔴 直し 4: 見本 = 行の板は目立たない   // 左右を返す = 右寄せ（白い印が右）
			const bool bBlueK = XGearCCCfg::TeamIsBlue(Nn.Team, Me->Team);
			const FLinearColor Ec = Lift(XGearCCCfg::Hud4TeamColor(Nn.Team, Me->Team), 0.03f);   // 🔴 直し 13: 見本 = 濃い（247,103,143 / 前 236,131,148）
			const float Tw = H3TextW(Canvas, TEXT("のシールドを割った"), 18.f * K), Nw = H3TextW(Canvas, Nn.Name, 18.f * K);
			const float Xt = X1 - 51.f * K - Tw;   // 🔴 直し 4: 字の終わりは右の斜めの印の手前（見本）
			GTextBold = true;   // 🔴 直し 13: 見本 = 字の線 3 px（UE 2 px）
			H4Text(Canvas, Xt, Y0 + Rh * 0.5f - 4.f * K, TEXT("のシールドを割った"), FLinearColor(0.90f, 0.93f, 0.97f, A), 18.f * K, 0);
			H4Text(Canvas, Xt - 10.f * K - Nw, Y0 + Rh * 0.5f - 4.f * K, Nn.Name, FLinearColor(Ec.R, Ec.G, Ec.B, A), 18.f * K, 0);
			GTextBold = false;
			if (Nn.Role >= 0) H4Img(H4LogoTeamNm(FMath::Clamp(Nn.Role, 0, 4), bBlueK), Xt - 10.f * K - Nw - 22.f * K, Y0 + Rh * 0.5f - 4.f * K, 38.f * K, A);   // 🔴 直し 13: 見本 = 行頭の印 16 px（UE 10 px）
		}
	}
	// ---- ③ ジャマーの妨害（封印 = StatusBits の 4）----
	const bool bSealNow = (Me->StatusBits & 4) != 0 && !Me->bDead;
	if (XGearCCCfg::H4JamMock() != GJamMockLast) { GJamMockLast = XGearCCCfg::H4JamMock(); if (GJamMockLast > 0.f) { GJamT0 = Now; GJamEnd = Now + GJamMockLast * Sl; ++GJamN; UE_LOG(LogTemp, Warning, TEXT("[CC-H4SMALL] 見本の口 = %.1f 秒の封印（妨害の乱れ）"), GJamMockLast); } }
	if (bSealNow && !bGJamPrev) { GJamT0 = Now; ++GJamN; UE_LOG(LogTemp, Warning, TEXT("[CC-H4SMALL] 封印が始まった（ジャマーのジャミングパルス）= 妨害の乱れ")); }
	bGJamPrev = bSealNow;
	if (bSealNow) { GJamEnd = Now + 0.05f; }
	GJamI = 0.f;
	if (XGearCCCfg::H4Jam() != 0 && GJamT0 > -90.f)
	{
		const float Tj = (Now - GJamT0) / Sl;
		const bool bStill = Now < GJamEnd;
		float I = 0.f;
		if (Tj < 0.03f) { I = Tj / 0.03f; } else if (Tj < 0.95f) { I = 1.f; } else if (Tj < 1.75f) { I = 1.f - (Tj - 0.95f) / 0.80f; }   /* 🔴 直し 13: 直し 11 の「1.3 秒で引く」は体力の板だけを見た読み違い（見本は 1.2 秒でも全体が裂けている）= 塊ごとの差の平均の形へ戻す */   /* 🔴 直し 11: 見本の目に見える崩れは 0.85 秒まで → 1.3 秒で引く → 1.75 秒まで細かい粒 */   /* 🔴 直し 10（30 fps のコマ・塊ごと）: 0.02 秒で最も強く・0.95 秒保つ → 1.75 秒で消える（塊ごとの差は無い）*/   /* 🔴 直し 8: 見本（始まり 6.15 秒）= 0.8 秒まで最も強く → 1.9 秒で消える */   // 🔴 直し 6: 見本 = 1.2 秒まで最も強く → 2.4 秒で消える
		if (bStill && Tj >= 1.75f) { I = 0.22f + 0.08f * FMath::Sin(Tj * 23.f); }   // 封印が続く間は弱く続ける
		else if (bStill) { I = FMath::Max(I, 0.22f); }
		GJamI = FMath::Clamp(I, 0.f, 1.f);
		const float TagA = (bStill || Tj < 2.25f) ? H4EaseO(Tj / 0.12f) * (bStill ? 1.f : 1.f - FMath::Clamp((Tj - 1.75f) / 0.5f, 0.f, 1.f)) : 0.f;
		if (TagA > 0.01f && H4I_badge_plate >= 0)
		{
			// 体力の板の上に「妨害」の札（ジャマーのロゴ）
			const float Sc = 0.42f * K, Bx = 48.f * K, By = 826.f * K;   // 🔴 直し 8: 見本 = 1.4 倍・体力の板のすぐ上
			H4Part3(TEXT("badge_plate"), H4I_badge_plate, Bx, By - 106.f * Sc, 212.f * K, H4H[H4I_badge_plate] * Sc, 160.f, 120.f, TagA);
			H4Img(H4LogoTeamNm(4, XGearCCCfg::TeamIsBlue(1 - Me->Team, Me->Team)), Bx + 128.f * Sc, By, 50.f * Sc, TagA);   // 🔴 直し 7: 見本 = 敵の色（赤）のジャマーの印
			H4Text(Canvas, Bx + 200.f * Sc, By, TEXT("妨害"), FLinearColor(0.95f, 0.97f, 1.f, TagA), 20.f * K, 0);   /* 🔴 直し 13: 見本の字の幅 19 px */   // 🔴 直し 8: 見本 = 白い字
		}
		if (!bStill && Tj > 2.3f) { GJamT0 = -99.f; }
	}
	// ---- ④ 危険の縁（シールド 0 = まだ無い・体力 30 % 以下）----
	const float HpK = (XGearCCCfg::H4DangerMock() > 0.f) ? XGearCCCfg::H4DangerMock() : ((Me->bDead || Me->MaxHP <= 0.f) ? 1.f : Me->HP / Me->MaxHP);
	if (XGearCCCfg::H4Danger() != 0 && HpK <= 0.30f && !Me->bDead)
	{
		++GDangerFrames;
		const float Sk0 = 0.75f + 0.25f * FMath::Clamp((0.30f - HpK) / 0.25f, 0.f, 1.f);   // 🔴 直し 3: 強さ（体力 30 % で見本の 75 %・5 % で 100 %）
		if (!bGDangerOn) { bGDangerOn = true; GDangerT0 = Now; }
		const float Tdg = (Now - GDangerT0) / Sl, Ph = FMath::Fmod(FMath::Max(0.f, Tdg - 0.79f), 1.f);
		const float Pulse = (Tdg < 0.79f) ? 0.f : (Ph < 0.13f ? H4EaseIO(Ph / 0.13f) : (Ph < 0.17f ? 1.f : 1.f - H4EaseIO(FMath::Clamp((Ph - 0.17f) / 0.13f, 0.f, 1.f))));   // 🔴 直し 10（30 fps のコマ）: 見本 = 0.79 秒から 1 秒ごとに上り 0.13・頂 0.04・下り 0.13 秒
		//   // 🔴 直し 8: 見本 = 一定 + 始まりの 0.8 秒後から 1 秒ごとに短い光（約 0.2 秒）
		const float Pz = Pulse, Sk = Sk0 * H4EaseO(Tdg / 0.40f);   // 🔴 直し 10: 見本 = 始まりから 0.47 秒で明るくなる
		// 🔴 直し 3（見本 small_v1 の 9.4 秒〜を画素で測った）: 縁の白い帯（縁で 0.59・内へ 30 px で 0・脈の山で 0.82）+ その内の暗い帯（35〜90 px で 0.3・150 px で 0）
		auto Ring4 = [&](TArray<FXGearCCHudPlate>* Arr, float O, float Wd, const FLinearColor& C)
		{
			auto One = [&](float X, float Y, float Ww, float Hh) { if (Ww <= 0.f || Hh <= 0.f) { return; } if (Arr) { FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Ww, Hh); P.Style = 0; P.Tint = C; Arr->Add(P); } else { LTile(Canvas, X, Y, Ww, Hh, C); } };
			One(0.f, O, W, Wd); One(0.f, H - O - Wd, W, Wd); One(O, O + Wd, Wd, H - (O + Wd) * 2.f); One(W - O - Wd, O + Wd, Wd, H - (O + Wd) * 2.f);
		};
		auto Sstep = [](float A, float B, float X) { const float T = FMath::Clamp((X - A) / (B - A), 0.f, 1.f); return T * T * (3.f - 2.f * T); };
		TArray<FXGearCCHudPlate> Dk;
		for (int32 i = 0; i < 24; ++i)   // 内の暗い帯（HUD の板より下 = 一覧のいちばん前）
		{
			const float X = 30.f + 5.f * float(i) + 2.5f, A = 0.30f * Sk * Sstep(25.f, 40.f, X) * (1.f - Sstep(90.f, 150.f, X));
			if (A > 0.004f) { Ring4(&Dk, (30.f + 5.f * float(i)) * K, 5.f * K, FLinearColor(0.f, 0.f, 0.01f, A)); }
		}
		HudList.Plates.Insert(Dk, 0);
		// 六角の線・縁の白い帯・稲光（上の層 = HUD の上）
		FTopLayer Te(&HudListTop);
		{   // 🔴 直し 10（見本をコマで見た）: 六角 = 14〜40 px の白い輪郭 40 個を縁から 70 px の内にまばら・ゆっくり漂って明滅（前 = 全画面の網目の絵 H4MO_danger_hex）
			FRandomStream Hr(424242);
			const float Th2 = FMath::Max(1.f, 1.8f * K), Tn = Now / Sl;
			for (int32 hx = 0; hx < 40; ++hx)
			{
				const int32 Ed = (hx < 14) ? 0 : (hx < 28) ? 1 : (hx < 34) ? 2 : 3;   // 左・右・上・下
				const float R = Hr.FRandRange(7.f, 20.f) * K, In = Hr.FRandRange(4.f, 66.f) * K, Al = Hr.FRandRange(0.f, 1.f), Ph1 = Hr.FRandRange(0.f, 6.28f), Sp = Hr.FRandRange(1.2f, 2.6f), Dr = Hr.FRandRange(0.6f, 1.4f);
				float X = (Ed == 0) ? In : (Ed == 1) ? W - In : FMath::Lerp(120.f * K, W - 120.f * K, Al);
				float Y = (Ed <= 1) ? FMath::Lerp(150.f * K, H - 150.f * K, Al) : (Ed == 2 ? In * 0.8f : H - In * 0.8f);
				X += FMath::Sin(Tn * 0.35f * Dr + Ph1) * 6.f * K; Y += FMath::Cos(Tn * 0.28f * Dr + Ph1) * 6.f * K;
				const float Ah = Sk * FMath::Clamp(0.55f + 0.45f * FMath::Sin(Tn * Sp + Ph1), 0.f, 1.f) * (0.70f + 0.30f * Pz);
				if (Ah < 0.02f) { continue; }
				FXGearCCHudPoly Po; Po.Col = FLinearColor(0.92f, 0.95f, 1.f, Ah); Po.Th = Th2;
				for (int32 v = 0; v <= 6; ++v) { const float An = UE_PI / 3.f * float(v); Po.Pts.Add(FVector2f(X + R * FMath::Cos(An), Y + R * 0.92f * FMath::Sin(An))); }
				GL->Polys.Add(MoveTemp(Po));
			}
		}   // 🔴 直し 8: 見本 = 六角は一定
		const float A0 = Sk * (0.70f + 0.37f * Pz);   /* 🔴 直し 11: 刻みで測った = 定常 137.7 / 見本 146・山 196 / 215 */   // 🔴 直し 10: 見本 = 定常 146（UE 131 = 1 割暗い）・光の山 ×1.47
		for (int32 i = 0; i < 17; ++i)
		{
			const float X = 2.f * float(i) + 1.f, A = A0 * FMath::Pow(FMath::Max(0.f, 1.f - X / 34.f), 1.2f);   // 🔴 直し 6: 少し広く（見本）
			if (A > 0.004f) { Ring4(nullptr, 2.f * float(i) * K, 2.f * K, FLinearColor(0.92f, 0.95f, 1.f, A)); }
		}
		const int32 Beat = FMath::FloorToInt(Now / Sl);
		if (Tdg >= 0.79f && Ph < 0.35f)   // 🔴 直し 10: 最初の光の前は出さない
		{
			const float Ba = (1.f - Ph / 0.35f) * Sk;
			FRandomStream Rs(Beat * 7919 + 13);
			for (int32 b = 0; b < 3; ++b)
			{
				const int32 Side = Rs.RandRange(0, 3);
				const float Tpos = Rs.FRandRange(0.1f, 0.9f), Len = Rs.FRandRange(140.f, 260.f) * K, In = Rs.FRandRange(10.f, 40.f) * K;
				float X0, Y0, X1, Y1;
				if (Side == 0) { X0 = W * Tpos; Y0 = In; X1 = X0 + Len; Y1 = In + Rs.FRandRange(-12.f, 12.f) * K; }
				else if (Side == 1) { X0 = W * Tpos; Y0 = H - In; X1 = X0 + Len; Y1 = H - In + Rs.FRandRange(-12.f, 12.f) * K; }
				else if (Side == 2) { X0 = In; Y0 = H * Tpos; X1 = In + Rs.FRandRange(-12.f, 12.f) * K; Y1 = Y0 + Len; }
				else { X0 = W - In; Y0 = H * Tpos; X1 = W - In + Rs.FRandRange(-12.f, 12.f) * K; Y1 = Y0 + Len; }
				H4Bolt(X0, Y0, X1, Y1, Beat * 31 + b, 14.f * K, FLinearColor(1.f, 1.f, 1.f, 0.85f * Ba), FMath::Max(1.f, 1.6f * K));
			}
		}
	}
	if (!(XGearCCCfg::H4Danger() != 0 && HpK <= 0.30f && !Me->bDead)) { bGDangerOn = false; }
	if (Now - GSmLogT >= 10.f)
	{
		GSmLogT = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-H4SMALL] 記録: ダメージの合計 %.0f（当たり %d）・知らせの行 %d・妨害 %d 回（今の強さ %.2f）・危険の縁のフレーム %d ｜ ストアの画面 %d"), GDmgTot, GDmgHits, GNotices.Num(), GJamN, GJamI, GDangerFrames, bStore ? 1 : 0);
		GDangerFrames = 0;
	}
}

namespace
{
	bool GH4FullMapOn = false;
	// 🔴 段 H 直し 4: 全体の地図が上の層へ描いた範囲（板・字・線・折れ線・Over の始めと終わり）= その外は全体の地図の間は消す
	int32 GFmS[5] = { 0, 0, 0, 0, 0 }, GFmE[5] = { 0, 0, 0, 0, 0 };
	void FmCount(const FXGearCCHudList& Li, int32* Out) { Out[0] = Li.Plates.Num(); Out[1] = Li.Texts.Num(); Out[2] = Li.Lines.Num(); Out[3] = Li.Polys.Num(); Out[4] = Li.Over.Num(); }
	template<typename T> void FmKeep(TArray<T>& A, int32 S0, int32 E0) { const int32 E1 = FMath::Clamp(E0, 0, A.Num()), S1 = FMath::Clamp(S0, 0, E1); if (E1 < A.Num()) { A.RemoveAt(E1, A.Num() - E1); } if (S1 > 0) { A.RemoveAt(0, S1); } }
}
void AXGearCCHUD::H4JamPost()
{
	if (GH4FullMapOn && Canvas)
	{
		GH4FullMapOn = false;
		FmKeep(HudListTop.Plates, GFmS[0], GFmE[0]); FmKeep(HudListTop.Texts, GFmS[1], GFmE[1]); FmKeep(HudListTop.Lines, GFmS[2], GFmE[2]); FmKeep(HudListTop.Polys, GFmS[3], GFmE[3]); FmKeep(HudListTop.Over, GFmS[4], GFmE[4]);   // 🔴 段 H 直し 4: 上の層は地図だけ
		const float Hc = Canvas->ClipY, Wc = Canvas->ClipX, Kc = Hc / 1080.f;
		auto Keep = [&](float X, float Y) { return (Y < 200.f * Kc && FMath::Abs(X - Wc * 0.5f) < 470.f * Kc) || (X < 570.f * Kc && Y > 820.f * Kc); };   // 上の得点・左下の体力の板（1080p の枚で測った = 板 x 30〜550・y 855〜1025 / Q の絵の中心 x 635 は入れない）
		for (int32 i = HudList.Plates.Num() - 1; i >= 0; --i) { const FXGearCCHudPlate& P = HudList.Plates[i]; if (P.Style != 8 && Keep(P.Pos.X + P.Size.X * 0.5f, P.Pos.Y + P.Size.Y * 0.5f)) { HudListStore.Plates.Insert(P, 0); HudList.Plates.RemoveAt(i); } }
		for (int32 i = HudList.Texts.Num() - 1; i >= 0; --i) { if (Keep(HudList.Texts[i].Pos.X, HudList.Texts[i].Pos.Y)) { HudListStore.Texts.Insert(HudList.Texts[i], 0); HudList.Texts.RemoveAt(i); } }
		for (int32 i = HudList.Lines.Num() - 1; i >= 0; --i) { const FXGearCCHudLine& Ln = HudList.Lines[i]; if (Keep((Ln.A.X + Ln.B.X) * 0.5f, (Ln.A.Y + Ln.B.Y) * 0.5f)) { HudListStore.Lines.Insert(Ln, 0); HudList.Lines.RemoveAt(i); } }
		for (int32 i = HudList.Over.Num() - 1; i >= 0; --i) { const FXGearCCHudPlate& P = HudList.Over[i]; if (Keep(P.Pos.X + P.Size.X * 0.5f, P.Pos.Y + P.Size.Y * 0.5f)) { HudListStore.Over.Insert(P, 0); HudList.Over.RemoveAt(i); } }
	}
	if (GJamI <= 0.01f || !Canvas) { return; }
	// 塊ごとに: 横のずれ（50 ms ごとに変わる）・ちらつき・色のずれ（線の絵と字でない物の赤と水色の写し）・走査線・欠け。体力の板は 0.45 倍・字は写さない（読める）
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, Cx = W * 0.5f, I = GJamI;
	const int32 Tick = FMath::FloorToInt(GetWorld()->GetRealTimeSeconds() / (0.05f * H4Slow()));
	auto BlockOf = [&](float X, float Y) -> int32
	{
		if (Y < 200.f * K && FMath::Abs(X - Cx) < 460.f * K) { return 0; }      // 上の得点
		if (X < 470.f * K && Y < 560.f * K) { return 1; }                          // 左の列
		if (X > W - 640.f * K && Y < 560.f * K) { return 2; }                      // 右上のストア
		if (X < 620.f * K && Y > 800.f * K) { return 4; }                          // 体力の板
		if (X > W - 430.f * K && Y > 700.f * K) { return 5; }                      // 地図
		if (Y > 820.f * K) { return 3; }                                           // スキル
		return -1;
	};
	// 🔴 段 G 直し 3（見本 small_v1 の 5.6〜7.6 秒）: 塊ごとに 暗い砂嵐の箱・色のずれ（赤と水色の写し = 絵・紋章・字・線の全部）・横の裂け（絵を横 4 本へ割って別々にずらす）・走査線・明るい粒。体力の板は弱く（数は読める）
	float Dx[6], Fa[6];
	for (int32 b = 0; b < 6; ++b)
	{
		FRandomStream Rs(Tick * 131 + b * 977);
		const float Kb = (b == 4) ? 0.65f : 1.f;   // 🔴 直し 6: 体力の板も乱れる（数は二重にしない = 読める）
		Dx[b] = Rs.FRandRange(-22.f, 22.f) * K * I * Kb;
		Fa[b] = 1.f - 0.35f * I * Kb * Rs.FRand();
	}
	FBox2f Bx[6];
	for (FBox2f& B : Bx) { B = FBox2f(ForceInit); }
	const float Os = 3.5f * K * I;   // 🔴 直し 13: 見本 = 細い 3 色のにじみ（10 px では字が二重に読めた）   // 🔴 直し 6: 見本の色ずれは大きい
	const FLinearColor Rc(1.f, 0.22f, 0.30f, 1.f), Cc(0.25f, 0.95f, 1.f, 1.f);
	auto Apply = [&](FXGearCCHudList& L)
	{
		TArray<FXGearCCHudPlate> Add;
		const int32 NP = L.Plates.Num();
		for (int32 i = 0; i < NP; ++i)
		{
			FXGearCCHudPlate& P = L.Plates[i];
			const int32 b = BlockOf(P.Pos.X + P.Size.X * 0.5f, P.Pos.Y + P.Size.Y * 0.5f);
			if (b < 0) { continue; }
			const float Kb = (b == 4) ? 0.65f : 1.f;
			FRandomStream Re(Tick * 31 + i * 7);
			P.Pos.X += Dx[b] + Re.FRandRange(-6.f, 6.f) * K * I * Kb;
			P.Tint.A *= Fa[b];
			Bx[b] += FBox2f(P.Pos, P.Pos + P.Size);
			if (P.Style == 5 && !P.Tex.IsNone() && I > 0.25f)   // 🔴 直し 6: スキルの絵にも色ずれ（見本 = 形が読めないほど）= 絵の写しを種類 2 で
			{
				FXGearCCHudPlate R = P, C = P;
				R.Style = 2; R.Tex2 = NAME_None; R.Tint = FLinearColor::White;
				{   // 🔴 直し 10: 写しは絵の描かれる所（枠の穴 × 絵の寄せ ArtZoom 1.18）だけ = 前は板の全体へ伸ばした = 一回り大きい残像になった
					const float Pad = (P.Fill > 0.f && !P.Tex2.IsNone()) ? P.Fill : 1.22f, Az = 1.18f;
					const FVector4f Hb = P.Tex2.IsNone() ? FVector4f(0.1171875f, 0.125f, 0.8828125f, 0.87109375f) : P.Margin;
					const float Hs = FMath::Max(0.01f, FMath::Max(Hb.Z - Hb.X, Hb.W - Hb.Y));
					const float Fx0 = 0.5f + (Hb.X - 0.5f) / Pad, Fy0 = 0.5f + (Hb.Y - 0.5f) / Pad, Fx1 = 0.5f + (Hb.Z - 0.5f) / Pad, Fy1 = 0.5f + (Hb.W - 0.5f) / Pad;
					const float Ux = (Hb.Z - Hb.X) / Hs / (2.f * Az), Uy = (Hb.W - Hb.Y) / Hs / (2.f * Az);
					R.Pos = FVector2f(P.Pos.X + P.Size.X * Fx0, P.Pos.Y + P.Size.Y * Fy0); R.Size = FVector2f(P.Size.X * (Fx1 - Fx0), P.Size.Y * (Fy1 - Fy0));
					R.Uv = FVector4f(0.5f - Ux, 0.5f - Uy, 0.5f + Ux, 0.5f + Uy);
				}
				C = R;
				const FXGearCCHudPlate A = R;
				R.Pos.X -= Os; R.Tint = FLinearColor(Rc.R, Rc.G, Rc.B, 0.65f * I);
				C.Pos.X += Os; C.Tint = FLinearColor(Cc.R, Cc.G, Cc.B, 0.65f * I);
				Add.Add(R); Add.Add(C);
				if (I > 0.45f)   // 🔴 直し 11: 絵を横 5 本へ裂いて別々にずらす（見本 = 形が読めないほど崩れる）+ 元の絵は暗く（材の Dim）
				{
					P.P3 = FMath::Max(P.P3, 0.85f * I);
					FRandomStream Rk(Tick * 17 + i * 3);
					for (int32 s5 = 0; s5 < 5; ++s5)
					{
						FXGearCCHudPlate Sl = A;
						const float B0 = float(s5) / 5.f, B1 = float(s5 + 1) / 5.f;
						Sl.Pos.Y = A.Pos.Y + A.Size.Y * B0; Sl.Size.Y = A.Size.Y * (B1 - B0);
						Sl.Uv = FVector4f(A.Uv.X, FMath::Lerp(A.Uv.Y, A.Uv.W, B0), A.Uv.Z, FMath::Lerp(A.Uv.Y, A.Uv.W, B1));
						if (Rk.FRand() < 0.7f) { Sl.Pos.X += Rk.FRandRange(-22.f, 22.f) * K * I; }
						Sl.Tint = FLinearColor(1.f, 1.f, 1.f, 0.92f);
						Add.Add(Sl);
					}
				}
			}
			if ((P.Style == 2 || P.Style == 3 || P.Style == 4) && I > 0.25f)   /* 🔴 直し 10: 体力の板も（見本 = 枠・印・字が乱れて数は読める）*/
			{
				FXGearCCHudPlate R = P, C = P;
				const float Ob = (b == 4) ? Os * 0.6f : Os;
				R.Pos.X -= Ob; R.Tint = FLinearColor(Rc.R, Rc.G, Rc.B, P.Tint.A * 0.70f * I);
				C.Pos.X += Ob; C.Tint = FLinearColor(Cc.R, Cc.G, Cc.B, P.Tint.A * 0.70f * I);
				if (P.Style == 4) { R.P0 = 1.f; C.P0 = 1.f; }
				Add.Add(R); Add.Add(C);
				if (P.Style == 2 && FMath::IsNearlyZero(P.Angle) && P.Size.Y > 10.f * K)   // 横の裂け = 元を 4 本へ割って別々にずらす（元は消す）
				{
					for (int32 s4 = 0; s4 < 6; ++s4)   // 🔴 直し 6: 6 本に裂く
					{
						FXGearCCHudPlate Sl = P;
						const float A0 = float(s4) / 6.f, A1 = float(s4 + 1) / 6.f;
						Sl.Pos.Y = P.Pos.Y + P.Size.Y * A0; Sl.Size.Y = P.Size.Y * (A1 - A0);
						Sl.Uv = FVector4f(P.Uv.X, FMath::Lerp(P.Uv.Y, P.Uv.W, A0), P.Uv.Z, FMath::Lerp(P.Uv.Y, P.Uv.W, A1));
						if (Re.FRand() < 0.7f) { Sl.Pos.X += Re.FRandRange(-30.f, 30.f) * K * I; }
						Add.Add(Sl);
					}
					P.Tint.A = 0.f;
				}
			}
		}
		L.Plates.Append(Add);
		for (FXGearCCHudPlate& P : L.Over) { const int32 b = BlockOf(P.Pos.X + P.Size.X * 0.5f, P.Pos.Y + P.Size.Y * 0.5f); if (b >= 0) { P.Pos.X += Dx[b] * 0.5f; } }
		TArray<FXGearCCHudText> Tx;
		Tx.Reserve(L.Texts.Num() * 3);
		for (FXGearCCHudText& T : L.Texts)
		{
			const int32 b = BlockOf(T.Pos.X, T.Pos.Y);
			if (b < 0) { Tx.Add(T); continue; }
			T.Pos.X += Dx[b];
			T.Col.A *= FMath::Max(0.75f, Fa[b]);
			if (I > 0.25f)   // 🔴 直し 10: 体力の板の字も（ずれと濃さは半分 = 数は読める）
			{
				FXGearCCHudText R = T, C = T;
				const float Ot = (b == 4) ? 0.6f : 1.0f, At = (b == 4) ? 0.45f : 0.75f;
				R.Pos.X -= Os * Ot; R.Col = FLinearColor(Rc.R, Rc.G, Rc.B, T.Col.A * At * I);
				C.Pos.X += Os * Ot; C.Col = FLinearColor(Cc.R, Cc.G, Cc.B, T.Col.A * At * I);
				Tx.Add(R); Tx.Add(C);
			}
			if (I > 0.45f && T.ClipY1 <= T.ClipY0)   // 🔴 直し 11: 横に 3 本の帯へ裂いて別々にずらす（見本 = 字が横の帯で切れてずれる・体力の数はずれを小さく = 読める）
			{
				FRandomStream Rt(Tick * 53 + int32(T.Pos.Y) * 7 + int32(T.Pos.X));
				const float Pt = T.Px, Am = ((b == 4) ? 4.f : 16.f) * K * I;
				const float Cut[4] = { T.Pos.Y - 2.f * Pt, T.Pos.Y + 0.43f * Pt, T.Pos.Y + 0.77f * Pt, T.Pos.Y + 3.f * Pt };
				for (int32 c3 = 0; c3 < 3; ++c3)
				{
					FXGearCCHudText Sl = T; Sl.ClipY0 = Cut[c3]; Sl.ClipY1 = Cut[c3 + 1];
					if (Rt.FRand() < 0.6f) { Sl.Pos.X += Rt.FRandRange(-Am, Am); }
					Tx.Add(Sl);
				}
			}
			else { Tx.Add(T); }
		}
		L.Texts = MoveTemp(Tx);
		TArray<FXGearCCHudLine> Lx;
		for (FXGearCCHudLine& Ln : L.Lines)
		{
			const int32 b = BlockOf((Ln.A.X + Ln.B.X) * 0.5f, (Ln.A.Y + Ln.B.Y) * 0.5f);
			if (b < 0) { continue; }
			Ln.A.X += Dx[b]; Ln.B.X += Dx[b]; Ln.Col.A *= Fa[b];
			if (I > 0.25f)
			{
				FXGearCCHudLine R = Ln, C = Ln;
				const float Ol = (b == 4) ? Os * 0.6f : Os;
				R.A.X -= Ol; R.B.X -= Ol; R.Col = FLinearColor(Rc.R, Rc.G, Rc.B, Ln.Col.A * 0.55f * I);
				C.A.X += Ol; C.B.X += Ol; C.Col = FLinearColor(Cc.R, Cc.G, Cc.B, Ln.Col.A * 0.55f * I);
				Lx.Add(R); Lx.Add(C);
			}
		}
		L.Lines.Append(Lx);
		for (FXGearCCHudPoly& Pl : L.Polys) { if (Pl.Pts.Num() == 0) { continue; } const int32 b = BlockOf(Pl.Pts[0].X, Pl.Pts[0].Y); if (b >= 0) { for (FVector2f& Q : Pl.Pts) { Q.X += Dx[b]; } Pl.Col.A *= Fa[b]; } }
	};
	Apply(HudList);
	Apply(HudListTop);
	// 暗い砂嵐の箱（塊の下）・走査線・裂けの帯・明るい粒（塊の上）。体力の板は弱め
	for (int32 b = 0; b < 6; ++b)
	{
		if (!Bx[b].bIsValid) { continue; }
		const float Kb = (b == 4) ? 0.65f : 1.f;   // 🔴 直し 10: 体力の板も見本と同じくらい
		const FVector2f Mn = Bx[b].Min, Mx = Bx[b].Max;
		{
			FXGearCCHudPlate Dk; Dk.Pos = Mn; Dk.Size = Mx - Mn; Dk.Style = 0; Dk.Tint = FLinearColor(0.01f, 0.015f, 0.03f, 0.22f * I * Kb);   /* 🔴 直し 7: 硬い暗い箱が背景を隠した = 淡く */
			HudList.Plates.Insert(Dk, 0);
		}
		{   // 🔴 直し 11: 細かい明暗の粒（見本 = 塊の上の濃い砂嵐）= 粒の絵 1 枚を 50 ms ごとに場所を変えて白と暗の 2 回（1 粒 = 2 画素）
			FRandomStream Rn(Tick * 29 + b * 101);
			const FVector2f Sz = Mx - Mn;
			const float Uw = FMath::Min(1.f, Sz.X / (1024.f * K)), Uh = FMath::Min(1.f, Sz.Y / (1024.f * K));
			for (int32 nz = 0; nz < 2; ++nz)
			{
				const float U0 = Rn.FRandRange(0.f, 1.f - Uw), V0 = Rn.FRandRange(0.f, 1.f - Uh);
				FXGearCCHudPlate Nz; Nz.Pos = Mn; Nz.Size = Sz; Nz.Style = 2; Nz.Tex = FName(TEXT("H4MO_jam_noise")); Nz.Uv = FVector4f(U0, V0, U0 + Uw, V0 + Uh);
				Nz.Tint = (nz == 0) ? FLinearColor(0.85f, 0.92f, 1.f, 0.22f * I * Kb * (b == 4 ? 0.5f : 1.f)) : FLinearColor(0.f, 0.f, 0.02f, 0.28f * I * Kb * (b == 4 ? 0.5f : 1.f));   /* 🔴 直し 12: 見本の粒は控えめ */
				HudList.Over.Add(Nz);
			}
		}
		for (float Y = Mn.Y; Y < Mx.Y; Y += 3.f * K)
		{
			FXGearCCHudPlate P; P.Pos = FVector2f(Mn.X, Y); P.Size = FVector2f(Mx.X - Mn.X, 1.f); P.Style = 0; P.Tint = FLinearColor(0.f, 0.f, 0.02f, 0.22f * I * Kb);
			HudList.Over.Add(P);
		}
		FRandomStream Rs(Tick * 7 + b * 53);
		for (int32 k = 0; k < 3; ++k)
		{
			const float Hh = Rs.FRandRange(6.f, 14.f) * K, Yy = Rs.FRandRange(Mn.Y, FMath::Max(Mn.Y, Mx.Y - Hh));
			FXGearCCHudPlate P; P.Pos = FVector2f(Mn.X, Yy); P.Size = FVector2f(Mx.X - Mn.X, Hh); P.Style = 0; P.Tint = FLinearColor(0.01f, 0.02f, 0.05f, 0.50f * I * Kb);
			HudList.Over.Add(P);
		}
		for (int32 k = 0; k < 2; ++k)
		{
			const float Hh = Rs.FRandRange(1.f, 3.f) * K, Yy = Rs.FRandRange(Mn.Y, Mx.Y);
			FXGearCCHudPlate P; P.Pos = FVector2f(Mn.X + Rs.FRandRange(-20.f, 20.f) * K, Yy); P.Size = FVector2f(Mx.X - Mn.X, Hh); P.Style = 0; P.Tint = FLinearColor(0.75f, 0.95f, 1.f, 0.35f * I * Kb);
			HudList.Over.Add(P);
		}
		const int32 Ns = FMath::RoundToInt(160.f * I * Kb);   /* 🔴 直し 11: 粒は絵で = 箱の粒は明るい火花だけ */   /* 🔴 直し 10: 見本 = 細かい明暗の粒 */   // 🔴 直し 4: 見本の粒はもっと多い
		for (int32 k = 0; k < Ns; ++k)
		{
			FXGearCCHudPlate P; P.Pos = FVector2f(Rs.FRandRange(Mn.X, Mx.X), Rs.FRandRange(Mn.Y, Mx.Y)); P.Size = FVector2f(Rs.FRandRange(1.f, 3.f) * K, FMath::Max(1.f, K)); P.Style = 0;
			P.Tint = (k % 5 < 2) ? FLinearColor(0.f, 0.f, 0.02f, Rs.FRandRange(0.4f, 0.85f) * I * Kb) : FLinearColor(0.85f, 0.92f, 1.f, Rs.FRandRange(0.35f, 0.8f) * I * Kb);
			HudList.Over.Add(P);
		}
	}
}

// ════ 🔴 HUD4b 段 H（Ric 2026-12-15・docs/94 §2.20）: ミニマップ v2・全体の地図 ════
namespace
{
	float GMapLogT = -99.f;
	int32 GMapPinN = 0, GFullMapFrames = 0;
	const FString& H4MapTex() { static const FString S(TEXT("H4MP_map_halo_b")); return S; }   // 絵 = ±250 m・北が上（scripts/h4_map_assets.py）
	constexpr float H4MapHalfM = 250.f;
	void H4Tri(float X, float Y, const FVector2f& Dir, float S, const FLinearColor& C)   // 外向きの三角（先 = Dir の向き）
	{
		const FVector2f N(-Dir.Y, Dir.X), Tip = FVector2f(X, Y) + Dir * S, A = FVector2f(X, Y) + N * S * 0.6f, B = FVector2f(X, Y) - N * S * 0.6f;
		LLine(nullptr, Tip.X, Tip.Y, A.X, A.Y, C, 1.6f); LLine(nullptr, A.X, A.Y, B.X, B.Y, C, 1.6f); LLine(nullptr, B.X, B.Y, Tip.X, Tip.Y, C, 1.6f);
	}
}

int32 AXGearCCHUD::DrawH4MapV2(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	int32 NSpot = 0;
	const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	if (!B || !GL) { return 0; }
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, Kh = H / 1080.f, Sb = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team;
	// 八角の枠（前と同じ所・すりガラス）
	const float Ow5 = W * 0.169f, Oh5 = Ow5, Ox5 = W * 0.997f - Ow5, Oy5 = H * 0.985f - Oh5;
	const float Sm = FMath::Min(Ow5 / 414.f, Oh5 / 409.f);
	H4Part(TEXT("minimap_frame"), H4I_minimap_frame, Ox5 + Ow5 * 0.5f - 217.4f * Sm, Oy5 + Oh5 * 0.5f - 216.4f * Sm, Sm);
	FInPlate IpMap;
	const float Cx = Ox5 + Ow5 * 0.5f, Cy = Oy5 + Oh5 * 0.5f, D = Ow5 * 0.80f, Rp = D * 0.5f, OwnY = Cy + 0.3f * Rp;
	// 縮尺 = 前の地図（盤面の全体が八角に入る = 1 画素の m）の xgear.CCH4MapZoom 倍に寄せる
	const bool bWalk = B->WalkMin.X < B->WalkMax.X && B->WalkMin.Y < B->WalkMax.Y;
	const FVector2D Sz = bWalk ? (B->WalkMax - B->WalkMin) : (B->BoundsMax - B->BoundsMin);
	const float Ar = float(Sz.Y / FMath::Max(1.0, Sz.X)), MwOld = FMath::Min(Ow5 * 0.78f, Oh5 * 0.78f / FMath::Max(0.1f, Ar));
	const float Mpp = (float(Sz.X) / FMath::Max(1.f, MwOld)) / XGearCCCfg::H4MapZoom();
	const FVector2D Me2 = Me->MapXY();
	const float Th = UE_HALF_PI - FMath::DegreesToRadians(Me->MapYawDeg()), Cs = FMath::Cos(Th), Sn = FMath::Sin(Th);
	// ① 地図の絵（回して寄せて丸く切る）
	FXGearCCHudPlate Pm; Pm.Pos = FVector2f(Cx - Rp, Cy - Rp); Pm.Size = FVector2f(D, D); Pm.Style = 11; Pm.Tex = FName(*H4MapTex());
	Pm.P0 = 0.5f; Pm.P1 = 0.15f;
	Pm.V2 = FVector4f(float((Me2.X + H4MapHalfM) / (H4MapHalfM * 2.f)), float(1.0 - (Me2.Y + H4MapHalfM) / (H4MapHalfM * 2.f)), Th, D * Mpp / (H4MapHalfM * 2.f));
	Pm.Tint = FLinearColor(0.82f, 0.88f, 0.98f, 0.45f); Pm.EdgeCol = FLinearColor(0.008f, 0.011f, 0.020f, 0.78f);   // 🔴 段 H 直し 7: 見本 = 線は縁の 3〜5 割・丸の中は ≒ 黒（赤い光が透けた）
	GL->Plates.Add(Pm);
	H3Arc(Cx, Cy, Rp, 1.f, FLinearColor(0.88f, 0.94f, 1.f, 0.85f), FMath::Max(1.f, 1.8f * Kh));   // 丸の縁（🔴 段 H 直し 5: 見本 = 明るい）
	// 世界 → 画面（自機を中心に回す）・範囲の外 = 縁に留める
	auto ToScr = [&](const FVector2D& Pw) { const float dx = float(Pw.X - Me2.X) / Mpp, dy = -float(Pw.Y - Me2.Y) / Mpp; return FVector2f(Cx + (Cs * dx + Sn * dy), OwnY + (-Sn * dx + Cs * dy)); };
	const float Sk = H * 0.030f, Rpin = Rp - Sk * 0.55f;
	struct FRim { FVector2f P; FVector2f Dir; float Ang; int32 Kind; FLinearColor C; float Dist; int32 Num; };
	TArray<FRim> Rims;
	TArray<FBox2f> LabBox;   // 🔴 段 H 直し 1・5: 距離の字を重ねない所（縁の印・自機・範囲の内のコアとサブ拠点・前に置いた字）
	auto Place = [&](const FVector2D& Pw, int32 Kind, const FLinearColor& C, int32 Num) -> bool   // 戻り = 範囲の内（その場に描く）
	{
		const FVector2f S = ToScr(Pw), Cc(Cx, Cy), O(Cx, OwnY);
		if ((S - Cc).Size() <= Rpin) { return true; }
		FVector2f U = S - O; const float L = U.Size(); U = (L > 1e-3f) ? U / L : FVector2f(0.f, -1.f);
		const FVector2f Wv = O - Cc; const float Bq = FVector2f::DotProduct(U, Wv), Cq = Wv.SizeSquared() - Rpin * Rpin;
		const float T = -Bq + FMath::Sqrt(FMath::Max(0.f, Bq * Bq - Cq));
		FRim R; R.P = O + U * T; R.Dir = (R.P - Cc).GetSafeNormal(); R.Ang = FMath::Atan2(R.Dir.Y, R.Dir.X); R.Kind = Kind; R.C = C; R.Num = Num;
		R.Dist = float(FVector2D::Distance(Pw, Me2));
		Rims.Add(R);
		return false;
	};
	// ② コア・サブ拠点（色 = 持ち主）
	const FLinearColor CoreC = G->bCoreContested ? Amber : (G->CoreOwner >= 0 ? XGearCCCfg::TeamColor(G->CoreOwner, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f));
	if (Place(FVector2D::ZeroVector, 0, CoreC, 0) && HasPart(TEXT("U62"))) { const FVector2f Q = ToScr(FVector2D::ZeroVector); LIcon(Q.X, Q.Y, Sk * 1.15f, TEXT("U62"), CoreC, 0.85f, 1.15f, 0.f, false); LabBox.Add(FBox2f(Q - FVector2f(Sk * 0.62f, Sk * 0.62f), Q + FVector2f(Sk * 0.62f, Sk * 0.62f))); }
	int32 Ks = 0;
	for (const FXGearCCSite& St : B->Sites)
	{
		if (St.Kind != TEXT("sub")) { continue; }
		const int8 O = Ks == 0 ? G->SubOwner0 : G->SubOwner1;
		const FLinearColor C = O >= 0 ? XGearCCCfg::TeamColor(O, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f);
		if (Place(St.P, 1, C, Ks + 1))
		{
			const FVector2f Q = ToScr(St.P);
			LabBox.Add(FBox2f(Q - FVector2f(Sk * 0.55f, Sk * 0.55f), Q + FVector2f(Sk * 0.55f, Sk * 0.55f)));
			if (HasPart(TEXT("U63"))) { LIcon(Q.X, Q.Y, Sk, TEXT("U63"), C, 0.85f, 1.1f, 0.f, false); }
			LText(Canvas, XGearCCCfg::HudFont(), Q.X + H * 0.021f, Q.Y - H * 0.024f, FString::Printf(TEXT("%d"), Ks + 1), Lift(C, 0.3f), Sb * 0.8f, 1);
		}
		++Ks;
	}
	// ③ 味方（範囲の外 = 縁に小さく・距離なし）・見えている敵（範囲の内だけ）
	const FLinearColor Ally = XGearCCCfg::TeamColor(Mine, Mine);
	auto DiaAt = [&](const FVector2f& Q, float R, const FLinearColor& C) { LLine(nullptr, Q.X, Q.Y - R, Q.X + R, Q.Y, C, 2.f); LLine(nullptr, Q.X + R, Q.Y, Q.X, Q.Y + R, C, 2.f); LLine(nullptr, Q.X, Q.Y + R, Q.X - R, Q.Y, C, 2.f); LLine(nullptr, Q.X - R, Q.Y, Q.X, Q.Y - R, C, 2.f); };
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->Team != Mine || It->bDead || It->MaxHP <= 0.f || *It == Me) { continue; }
		if (Place(It->MapXY(), 2, Ally, 0))   // 🔴 段 H 直し 5: 見本 = 小さな矢印（向きつき）
		{
			const FVector2f Qa = ToScr(It->MapXY());
			if (HasPart(TEXT("U64"))) { LIcon(Qa.X, Qa.Y, Sk * 0.46f, TEXT("U64"), Ally, 1.f, 1.1f, UE_HALF_PI - (Th + FMath::DegreesToRadians(It->MapYawDeg())), false); }
			else { DiaAt(Qa, 3.2f * Sb, Ally); }
		}
	}
	if (const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine))
	{
		const FLinearColor Foe = XGearCCCfg::TeamColor(1 - Mine, Mine);
		for (const TObjectPtr<AXGearCCPawn>& E : XGearCCJam::Seen(MyTs))
		{
			if (!E) { continue; }
			++NSpot;   // 🔴 段 H 直し 5（監査役 4 節）: 戻り値 = 届いた一覧の数（前の地図と同じ意味）= 丸の外も数える（[CC-TAB] の「見えている敵」を網の検査が「届いた」の証人として読む）
			const FVector2f Q = ToScr(E->MapXY());
			if ((Q - FVector2f(Cx, Cy)).Size() > Rpin) { continue; }
			if (HasPart(TEXT("U64"))) { LIcon(Q.X, Q.Y, Sk * 0.46f, TEXT("U64"), Foe, 1.f, 1.1f, UE_HALF_PI - (Th + FMath::DegreesToRadians(E->MapYawDeg())), false); }   // 🔴 段 H 直し 5: 見本 = 赤い矢印
			else { const float R = 3.4f * Sb; LLine(nullptr, Q.X - R, Q.Y - R * 0.8f, Q.X + R, Q.Y - R * 0.8f, Foe, 2.f); LLine(nullptr, Q.X + R, Q.Y - R * 0.8f, Q.X, Q.Y + R, Foe, 2.f); LLine(nullptr, Q.X, Q.Y + R, Q.X - R, Q.Y - R * 0.8f, Foe, 2.f); }
		}
	}
	// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 E・仮の見え）: 監視センサー（自チームの区画 10）の範囲の輪と、範囲の内の敵の印に橙の輪・ノイズの中 = 丸の内に砂嵐と NO SIGNAL
	//    （敵の印は上の Seen が空 = 描かれない。偽の点・偽の数は出さない）
	if (G && (G->RuleRi & 32) != 0)
	{
		const FLinearColor Co(1.f, 0.55f, 0.12f, 0.9f);
		const FVector2f C0(Cx, Cy);
		auto RingS = [&](const FVector2D& Pm, float RM, const FLinearColor& Cc, float Th5)
		{
			FVector2f Pv = ToScr(Pm + FVector2D(double(RM), 0.));
			for (int32 k = 1; k <= 24; ++k)
			{
				const float Az = 2.f * PI * float(k) / 24.f;
				const FVector2f Pn = ToScr(Pm + FVector2D(FMath::Cos(Az), FMath::Sin(Az)) * double(RM));
				if ((Pv - C0).Size() <= Rpin && (Pn - C0).Size() <= Rpin) { LLine(nullptr, Pv.X, Pv.Y, Pn.X, Pn.Y, Cc, Th5); }
				Pv = Pn;
			}
		};
		const AXGearCCTeamState* Ts5 = AXGearCCTeamState::Get(GetWorld(), Mine);
		for (const FXGearCCField& Fd : G->Fields)
		{
			if (Fd.Kind != 10 || int32(Fd.Team) != Mine || G->Now() >= Fd.EndTime) { continue; }
			const FVector2D Pm5 = UXGearCCBoard::WorldToMap(FVector(Fd.Pos));
			RingS(Pm5, Fd.R, FLinearColor(Co.R, Co.G, Co.B, 0.55f), 1.f);
			for (const TObjectPtr<AXGearCCPawn>& E : XGearCCJam::Seen(Ts5)) { if (E && FVector2D::Distance(E->MapXY(), Pm5) <= Fd.R) { RingS(E->MapXY(), 4.f, Co, 1.5f); } }
		}
		if (XGearCCJam::Local())
		{
			const FLinearColor Cm(1.f, 0.24f, 0.85f, 1.f);
			const int32 Fr = int32(GetWorld()->GetTimeSeconds() * 8.f);   // 8 回 / 秒（細かい点滅にしない）
			for (int32 i = 0; i < 36; ++i)
			{
				const uint32 Hs = HashCombine(GetTypeHash(Fr), GetTypeHash(i * 7919));
				const float Ra = float(Hs & 1023) / 1023.f, Rr = FMath::Sqrt(float((Hs >> 10) & 1023) / 1023.f), Rl = float((Hs >> 20) & 255) / 255.f;
				const float X0 = Cx + FMath::Cos(Ra * 2.f * PI) * Rr * Rpin * 0.86f, Y0 = Cy + FMath::Sin(Ra * 2.f * PI) * Rr * Rpin * 0.92f;
				LLine(nullptr, X0 - Rpin * 0.07f * (0.4f + Rl), Y0, X0 + Rpin * 0.07f * (0.4f + Rl), Y0, FLinearColor(Cm.R, Cm.G, Cm.B, 0.25f + 0.35f * Rl), 1.5f);
			}
			H4Text(Canvas, Cx, Cy - Rp * 0.42f, TEXT("NO SIGNAL"), FLinearColor(1.f, 0.78f, 0.96f, 1.f), 17.f * Kh, 1);
			H4Text(Canvas, W * 0.5f, H * 0.165f, TEXT("ノイズ: 地図と印が止まっている"), FLinearColor(1.f, 0.78f, 0.96f, 0.95f), 15.f * Kh, 1);
		}
	}
	// ④ 縁の印 = 角度で離す（近い物は最小 14° あける）→ 印 + 外向きの三角 + 距離（コア・サブ拠点）
	Rims.Sort([](const FRim& A, const FRim& Bb) { return A.Ang < Bb.Ang; });
	const float MinGap = FMath::DegreesToRadians(14.f);
	for (int32 i = 1; i < Rims.Num(); ++i) { if (Rims[i].Ang - Rims[i - 1].Ang < MinGap) { Rims[i].Ang = Rims[i - 1].Ang + MinGap; } }
	for (const FRim& R0 : Rims)   // 🔴 段 H 直し 2: 縁の印の箱と自機の矢印の箱 = 距離の字を重ねない所
	{
		const FVector2f Pp = FVector2f(Cx, Cy) + FVector2f(FMath::Cos(R0.Ang), FMath::Sin(R0.Ang)) * Rpin;
		const float S0 = (R0.Kind == 2 ? Sk * 0.55f : Sk * 0.85f) * 0.5f;
		LabBox.Add(FBox2f(Pp - FVector2f(S0, S0), Pp + FVector2f(S0, S0)));
	}
	LabBox.Add(FBox2f(FVector2f(Cx - Sk * 0.6f, OwnY - Sk * 0.7f), FVector2f(Cx + Sk * 0.6f, OwnY + Sk * 0.7f)));
	for (FRim& R : Rims)
	{
		R.Dir = FVector2f(FMath::Cos(R.Ang), FMath::Sin(R.Ang));
		R.P = FVector2f(Cx, Cy) + R.Dir * Rpin;
		const bool bSmall = R.Kind == 2;
		const float Si = bSmall ? Sk * 0.55f : Sk * 0.85f;
		if (R.Kind == 0 && HasPart(TEXT("U62"))) { LIcon(R.P.X, R.P.Y, Si * 1.1f, TEXT("U62"), R.C, 0.85f, 1.15f, 0.f, false); }
		else if (R.Kind == 1 && HasPart(TEXT("U63"))) { LIcon(R.P.X, R.P.Y, Si, TEXT("U63"), R.C, 0.85f, 1.1f, 0.f, false); }
		else { DiaAt(R.P, Si * 0.32f, R.C); }
		{   // 🔴 段 H 直し 5: 外向きの白い矢じり（自機の矢印と同じ絵 U64 を外へ回す = 前の 6 px の中抜きの三角は向きが読めなかった）
			const float Ta = bSmall ? Sk * 0.30f : Sk * 0.42f, Td = Si * 0.5f + Ta * 0.45f + 2.f * Kh;
			if (HasPart(TEXT("U64"))) { LIcon(R.P.X + R.Dir.X * Td, R.P.Y + R.Dir.Y * Td, Ta, TEXT("U64"), FLinearColor::White, 1.f, 1.25f, UE_HALF_PI + R.Ang, false);   /* 🔴 直し 7: 白へ塗る（見本 = 白い矢じり）*/ }
			else { H4Tri(R.P.X + R.Dir.X * (Si * 0.62f + 3.f * Kh), R.P.Y + R.Dir.Y * (Si * 0.62f + 3.f * Kh), R.Dir, (bSmall ? 4.f : 6.f) * Kh, FLinearColor(0.95f, 0.97f, 1.f, 0.95f)); }
		}
		if (!bSmall)
		{
			const FString Ds = FString::Printf(TEXT("%dm"), FMath::RoundToInt(R.Dist));
			const float Tpx = 16.f * Kh, Tw = H3TextW(Canvas, Ds, Tpx), LabH = Tpx;
			// 🔴 段 H 直し 2: 置き場の候補 = 内・横の左右・さらに内・内の斜め左右 → 丸の内に収まり、印・自機の矢印・前に置いた字と重ならない最初の所
			const FVector2f Tg(-R.Dir.Y, R.Dir.X);
			const float Din = Si * 0.5f + LabH * 0.7f + 2.f * Kh, Sd = Si * 0.5f + Tw * 0.5f + 5.f * Kh;   // 🔴 段 H 直し 5: 印のすぐ近く（前 = 40〜50 px 離れてどの印の物か読めなかった）
			const FVector2f Cand[6] = { -R.Dir * Din, Tg * Sd, -Tg * Sd, -R.Dir * Din + Tg * (Tw * 0.4f), -R.Dir * Din - Tg * (Tw * 0.4f), -R.Dir * (Din + LabH * 1.3f) };
			FVector2f Tp = R.P + Cand[0];
			for (int32 t = 0; t < 6; ++t)
			{
				const FVector2f Q = R.P + Cand[t];
				if ((Q - FVector2f(Cx, Cy)).Size() + FMath::Sqrt(Tw * Tw + LabH * LabH) * 0.5f > Rp) { continue; }
				const FBox2f Bb(FVector2f(Q.X - Tw * 0.5f - 5.f * Kh, Q.Y - LabH * 0.6f), FVector2f(Q.X + Tw * 0.5f + 5.f * Kh, Q.Y + LabH * 0.6f));   // 🔴 直し 3: 左右の余白 5 px
				bool bHit = false;
				for (const FBox2f& O : LabBox) { if (O.Intersect(Bb)) { bHit = true; break; } }
				if (!bHit) { Tp = Q; break; }
			}
			LabBox.Add(FBox2f(FVector2f(Tp.X - Tw * 0.5f - 5.f * Kh, Tp.Y - LabH * 0.6f), FVector2f(Tp.X + Tw * 0.5f + 5.f * Kh, Tp.Y + LabH * 0.6f)));
			H4Text(Canvas, Tp.X, Tp.Y, Ds, FLinearColor(0.92f, 0.95f, 1.f, 0.95f), Tpx, 1, 0.73f);   // 🔴 段 H 直し 1: 見本 = 約 16 px（前 = 字の下限の 22 px）
		}
		++GMapPinN;
	}
	// ⑤ 自機 = 上向きの矢（地図が回る）
	{   // 🔴 段 H 直し 7: 自機の前の薄い扇（見本）= 自機から上へ細い放射の線
		const float Rf = Sk * 2.3f, Half = FMath::DegreesToRadians(28.f);
		for (int32 i = 0; i <= 18; ++i) { const float An = -UE_HALF_PI - Half + 2.f * Half * float(i) / 18.f; LLine(nullptr, Cx, OwnY, Cx + FMath::Cos(An) * Rf, OwnY + FMath::Sin(An) * Rf, FLinearColor(0.78f, 0.85f, 0.94f, (i == 0 || i == 18) ? 0.22f : 0.05f), FMath::Max(1.f, (i == 0 || i == 18) ? 1.f : 3.f * Kh)); }
	}
	if (HasPart(TEXT("U64"))) { LIcon(Cx, OwnY, Sk * 0.85f, TEXT("U64"), FLinearColor::White, 1.f, 1.3f, 0.f, true); }   // 🔴 直し 7: 白へ塗る（味方の青い矢と見分ける）
	const float Now = GetWorld()->GetRealTimeSeconds();
	if (Now - GMapLogT >= 10.f)
	{
		GMapLogT = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-H4MAP] ミニマップ v2: 1 画素 %.2f m（前の %.2f m の %.1f 倍に寄せた）・丸の半径 %.0f 画素 = %.0f m・自機の向き %.0f°・縁に留めた印 %d（この 10 秒）・全体の地図のフレーム %d"),
		       Mpp, Mpp * XGearCCCfg::H4MapZoom(), XGearCCCfg::H4MapZoom(), Rp, Rp * Mpp, Me->MapYawDeg(), GMapPinN, GFullMapFrames);
		GMapPinN = 0; GFullMapFrames = 0;
	}
	return NSpot;
}

void AXGearCCHUD::DrawH4FullMap(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// 出す時 = 試合中（出撃の秒読み = 作戦会議・決着の後は出さない）・倒されていない（リスポーン待ちの画面と重ねない）・R のストアが閉じている・画面の段でない
	const bool bWant = XGearCCCfg::H4MapFull() != 0 && !XGearCCCfg::StoreOpen() && !XGearCCFlow::IsMenu() && GL && Me && G && HudW && HudW->MapReady()
	                   && (G->Phase == EXGearCCPhase::Playing || G->Phase == EXGearCCPhase::Endgame || G->Phase == EXGearCCPhase::Overtime) && !Me->bDead && !GH4VicOn   /* 🔴 段 H 直し 5（監査役 7 節）: 終盤と延長でも開く */
	                   && (XGearCCCfg::H4MapMock() != 0 || (PlayerOwner && PlayerOwner->IsInputKeyDown(EKeys::M)));
	XGearCCCfg::SetMapOpen(bWant);
	if (!bWant) { return; }
	++GFullMapFrames;
	GH4FullMapOn = true;   // フレームの終わりに上の得点と体力の板を地図の上へ移す
	const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	if (!B) { return; }
	FTopLayer Tl(&HudListTop);
	FmCount(HudListTop, GFmS);   // 🔴 段 H 直し 4: 地図が描く範囲の始め
	struct FFmEnd { FXGearCCHudList& Li; ~FFmEnd() { FmCount(Li, GFmE); } } FmEnd{ HudListTop };   // 終わり（関数を出る時）
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, Cx = W * 0.5f, Cy = H * 0.565f, Dm = 795.f * K;   /* 🔴 段 H 直し 5: 見本の直径 = 1.1 倍 */
	const int32 Mine = Me->Team;
	// 自チームの出撃が下 = 自チームの出撃点（盤面の Spawns = 規則が機体を置く所と同じ表）が北（+y）なら 180° 回す
	float SpY = -1.f;
	for (const FXGearCCSpawn& Sp : B->Spawns) { if (Sp.Team == Mine) { SpY = float(Sp.P.Y); break; } }
	const float Fl = (SpY > 0.f) ? -1.f : 1.f;
	// ① 後ろ = ぼかして暗く（リスポーン待ちと同じ = 全画面の Slate のぼかし + 暗い板 H4R_respawn_dark_plate・真ん中 0.62 → 四隅 0.79）
	const float BlurPx = FMath::Max(0.f, XGearCCCfg::Resp4Blur()) * K;
	if (BlurPx > 0.3f) { FXGearCCHudPlate Pb; Pb.Pos = FVector2f(0.f, 0.f); Pb.Size = FVector2f(W, H); Pb.Style = 8; Pb.Chamfer = 0.f; Pb.Fill = BlurPx; GL->Plates.Add(Pb); }
	if (HasPart(TEXT("H4R_respawn_dark_plate"))) { LTex(0.f, 0.f, W, H, TEXT("H4R_respawn_dark_plate"), FLinearColor(1.f, 1.f, 1.f, 0.85f)); }
	else { LTile(Canvas, 0.f, 0.f, W, H, FLinearColor(0.039f, 0.055f, 0.086f, 0.60f)); }
	LTile(Canvas, 0.f, 0.f, W, H, FLinearColor(0.004f, 0.006f, 0.012f, 0.45f));   // 🔴 段 H 直し 5: 見本 = 真ん中も暗い（丸の中の明るさの中央値 0.076 / 前 0.155）
	// ② 地図の絵（北が上・回らない = 自チームの出撃が北の時だけ 180° = 角はラジアン）+ 丸の縁
	LTex(Cx - Dm * 0.5f, Cy - Dm * 0.5f, Dm, Dm, *H4MapTex(), FLinearColor(0.82f, 0.88f, 0.98f, 0.85f), Fl < 0.f ? UE_PI : 0.f);
	H3Arc(Cx, Cy, Dm * 0.5f * (238.f / 250.f), 1.f, FLinearColor(0.85f, 0.92f, 1.f, 0.60f), FMath::Max(1.f, 1.6f * K));
	const float S = Dm / (H4MapHalfM * 2.f);
	auto ToF = [&](const FVector2D& Pw) { return FVector2f(Cx + float(Pw.X) * S * Fl, Cy - float(Pw.Y) * S * Fl); };
	// ③ 場所の名前（コア・出撃・敵の出撃・中州 1 / 2・西の門・東の門）
	const FLinearColor Lab(0.86f, 0.90f, 0.96f, 0.95f);
	int32 Ks = 0;
	for (const FXGearCCSite& St : B->Sites)
	{
		FString Nm;
		FLinearColor C = Lab;
		if (St.Kind == TEXT("core")) { Nm = TEXT("コア"); }
		else if (St.Kind == TEXT("base")) { const bool bOwn = St.Team == Mine; Nm = bOwn ? TEXT("出撃") : TEXT("敵の出撃"); C = Lift(XGearCCCfg::Hud4TeamColor(St.Team, Mine), 0.25f); }
		else if (St.Kind == TEXT("sub")) { Nm = FString::Printf(TEXT("中州 %d"), ++Ks); }
		else if (St.Kind == TEXT("gate")) { Nm = St.P.X < 0.0 ? TEXT("西の門") : TEXT("東の門"); }
		if (Nm.IsEmpty()) { continue; }
		const FVector2f Q = ToF(St.P);
		// 🔴 段 H 直し 5: 出撃の丸を色で塗る（見本 = 赤・青の塗り）・名前は地図の内側へ（見本 = 出撃は丸の上・敵の出撃は丸の下・コアは輪の上）
		if (St.Kind == TEXT("base")) { const FLinearColor Cb = XGearCCCfg::Hud4TeamColor(St.Team, Mine); H3Arc(Q.X, Q.Y, 18.f * K, 1.f, FLinearColor(Cb.R, Cb.G, Cb.B, 0.30f), 36.f * K); H3Arc(Q.X, Q.Y, 36.f * K, 1.f, FLinearColor(Lift(Cb, 0.3f).R, Lift(Cb, 0.3f).G, Lift(Cb, 0.3f).B, 0.60f), FMath::Max(1.f, 1.2f * K));   /* 🔴 直し 7: 平たい半透明と細い縁（前 = 光る玉）*/ }
		const float Ly = (St.Kind == TEXT("base")) ? (Q.Y < Cy ? Q.Y + 54.f * K : Q.Y - 54.f * K) : (St.Kind == TEXT("core") ? Q.Y - 46.f * K : Q.Y - 26.f * K);
		const float Lx = (St.Kind == TEXT("gate")) ? Q.X + (Q.X < Cx ? 48.f * K : -48.f * K) : Q.X, Ly2 = (St.Kind == TEXT("gate")) ? Q.Y : Ly;   // 🔴 段 H 直し 7: 門の名前は内側へ（外の輪の線が字を貫いた）
		{ const float Tw2 = H3TextW(Canvas, Nm, 18.f * K); LTile(Canvas, Lx - Tw2 * 0.5f - 5.f * K, Ly2 - 14.f * K, Tw2 + 10.f * K, 26.f * K, FLinearColor(0.006f, 0.009f, 0.016f, 0.62f)); }   // 名前の下に暗い地（線や印が字に重ならない）
		H4Text(Canvas, Lx, Ly2, Nm, C, 18.f * K, 1);
		if (St.Kind == TEXT("core") && HasPart(TEXT("U62"))) { LIcon(Q.X, Q.Y, 34.f * K, TEXT("U62"), G->CoreOwner >= 0 ? XGearCCCfg::TeamColor(G->CoreOwner, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f), 0.85f, 1.15f, 0.f, false); }
		if (St.Kind == TEXT("sub") && HasPart(TEXT("U63"))) { const int8 O = Ks == 1 ? G->SubOwner0 : G->SubOwner1; LIcon(Q.X, Q.Y, 28.f * K, TEXT("U63"), O >= 0 ? XGearCCCfg::TeamColor(O, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f), 0.85f, 1.1f, 0.f, false); }
	}
	// ④ 味方（ロールのロゴ）・見えている敵（逆三角）・自分（矢 + 向きの扇）
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->Team != Mine || It->bDead || It->MaxHP <= 0.f || *It == Me) { continue; }
		const FVector2f Q = ToF(It->MapXY());
		const float Ya = FMath::DegreesToRadians(It->MapYawDeg());   // 🔴 段 H 直し 5: 見本 = 青い矢印（向きつき・前 = 6 px ほどのロゴで線に埋もれた）
		if (HasPart(TEXT("U64"))) { LIcon(Q.X, Q.Y, 24.f * K, TEXT("U64"), XGearCCCfg::TeamColor(Mine, Mine), 1.f, 1.15f, UE_HALF_PI + FMath::Atan2(-FMath::Sin(Ya) * Fl, FMath::Cos(Ya) * Fl), false); }
		else { H4Img(H4LogoTeamNm(FMath::Clamp(int32(It->RoleIdx), 0, 4), true), Q.X, Q.Y, 26.f * K, 1.f); }
	}
	if (const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine))
	{
		const FLinearColor Foe = XGearCCCfg::TeamColor(1 - Mine, Mine);
		for (const TObjectPtr<AXGearCCPawn>& E : XGearCCJam::Seen(MyTs))
		{
			if (!E) { continue; }
			const FVector2f Q = ToF(E->MapXY());
			const float Ye = FMath::DegreesToRadians(E->MapYawDeg());   // 🔴 段 H 直し 5: 見本 = 赤い矢印
			if (HasPart(TEXT("U64"))) { LIcon(Q.X, Q.Y, 24.f * K, TEXT("U64"), Foe, 1.f, 1.15f, UE_HALF_PI + FMath::Atan2(-FMath::Sin(Ye) * Fl, FMath::Cos(Ye) * Fl), false); }
			else { const float R = 7.f * K; LLine(nullptr, Q.X - R, Q.Y - R * 0.8f, Q.X + R, Q.Y - R * 0.8f, Foe, 2.f); LLine(nullptr, Q.X + R, Q.Y - R * 0.8f, Q.X, Q.Y + R, Foe, 2.f); LLine(nullptr, Q.X, Q.Y + R, Q.X - R, Q.Y - R * 0.8f, Foe, 2.f); }
		}
	}
	// 🔴 RI1 段 5a（仮の見え）: 全画面の地図にも、監視センサーの範囲の輪と NO SIGNAL
	if (G && (G->RuleRi & 32) != 0)
	{
		const FLinearColor Co(1.f, 0.55f, 0.12f, 0.9f);
		for (const FXGearCCField& Fd : G->Fields)
		{
			if (Fd.Kind != 10 || int32(Fd.Team) != Mine || G->Now() >= Fd.EndTime) { continue; }
			const FVector2D Pm = UXGearCCBoard::WorldToMap(FVector(Fd.Pos));
			FVector2f Pv = ToF(Pm + FVector2D(double(Fd.R), 0.));
			for (int32 k = 1; k <= 32; ++k) { const float Az = 2.f * PI * float(k) / 32.f; const FVector2f Pn = ToF(Pm + FVector2D(FMath::Cos(Az), FMath::Sin(Az)) * double(Fd.R)); LLine(nullptr, Pv.X, Pv.Y, Pn.X, Pn.Y, FLinearColor(Co.R, Co.G, Co.B, 0.6f), 1.5f); Pv = Pn; }
		}
		if (XGearCCJam::Local()) { H4Text(Canvas, Cx, Cy - Dm * 0.30f, TEXT("NO SIGNAL  ・  ノイズの中: 敵の印が止まっている"), FLinearColor(1.f, 0.78f, 0.96f, 1.f), 20.f * K, 1); }
	}
	{
		const FVector2f Q = ToF(Me->MapXY());
		const float Yw = FMath::DegreesToRadians(Me->MapYawDeg());
		const FVector2f Fw(FMath::Cos(Yw) * Fl, -FMath::Sin(Yw) * Fl);
		const float Rf = 70.f * K, Half = FMath::DegreesToRadians(30.f);
		const float A0 = FMath::Atan2(Fw.Y, Fw.X);
		// 🔴 段 H 直し 7: 向きの扇 = 自機から伸びる直線の縁の扇（見本）= 細い放射の線 + 縁の 2 本 + 弧（前 = 自機から離れた白い塊）
		for (int32 i = 0; i <= 24; ++i)
		{
			const float Aa = A0 - Half + 2.f * Half * float(i) / 24.f, Ab = A0 - Half + 2.f * Half * float(FMath::Min(i + 1, 24)) / 24.f;
			const bool bEdge = (i == 0 || i == 24);
			LLine(nullptr, Q.X, Q.Y, Q.X + FMath::Cos(Aa) * Rf, Q.Y + FMath::Sin(Aa) * Rf, FLinearColor(0.74f, 0.80f, 0.88f, bEdge ? 0.30f : 0.05f), bEdge ? FMath::Max(1.f, 1.2f * K) : FMath::Max(1.f, 3.5f * K));
			if (i < 24) { LLine(nullptr, Q.X + FMath::Cos(Aa) * Rf, Q.Y + FMath::Sin(Aa) * Rf, Q.X + FMath::Cos(Ab) * Rf, Q.Y + FMath::Sin(Ab) * Rf, FLinearColor(0.80f, 0.86f, 0.94f, 0.22f), 1.2f); }
		}
		if (HasPart(TEXT("U64"))) { LIcon(Q.X, Q.Y, 30.f * K, TEXT("U64"), FLinearColor::White, 1.f, 1.3f, UE_HALF_PI + A0, true); }   // 🔴 直し 7: 白へ塗る（味方の青い矢と見分ける）
	}
	// ⑤ 案内（下の真ん中）= キーの札 M + 字（見本 = 「押している間 全体の地図 ・ 移動はできる」）
	{
		const float Kw = 26.f * K, Ky = Cy + Dm * 0.5f + 20.f * K, Xk = Cx - 150.f * K;
		{   // 🔴 段 H 直し 5: 見本 = 線の四角（前 = 青い平行四辺形）
			const FLinearColor Kc(0.86f, 0.90f, 0.96f, 0.85f); const float Lw = FMath::Max(1.f, 1.5f * K), X0 = Xk - Kw * 0.62f, Y0k = Ky + Kw * 0.08f, X1 = Xk + Kw * 0.62f, Y1k = Ky + Kw * 0.92f;   /* 🔴 直し 7: 見本 = 横長 */
			LLine(nullptr, X0, Y0k, X1, Y0k, Kc, Lw); LLine(nullptr, X1, Y0k, X1, Y1k, Kc, Lw); LLine(nullptr, X1, Y1k, X0, Y1k, Kc, Lw); LLine(nullptr, X0, Y1k, X0, Y0k, Kc, Lw);
		}
		H4Text(Canvas, Xk, Ky + Kw * 0.5f, TEXT("M"), FLinearColor::White, 16.f * K, 1);
		H4Text(Canvas, Xk + Kw * 1.0f, Ky + Kw * 0.5f, TEXT("押している間 全体の地図 ・ 移動はできる"), FLinearColor(0.80f, 0.85f, 0.92f, 0.95f), 15.f * K, 0, 0.70f);   /* 🔴 直し 7: 見本 = 15〜20 % 小さい */
	}
}
