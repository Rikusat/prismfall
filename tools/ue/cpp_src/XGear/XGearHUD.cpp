#include "XGearHUD.h"
#include "XGearVisualProbe.h"
#include "XGearData.h"   // 🔴 v126 docs/56 §4: 検査が読む値は文から取らない   // 🔴 v114 docs/65 §3: 見えの精査


// v77 docs/63 §3.1: 段に載るものの名前（XGearPawn.cpp に実体）
extern const TCHAR* XGearKsTierName(int32 K);
// 🔴 v123 / docs/66 §4: 種別の実効件数（8 種目の有無を含む単一真実源）
extern int32 XGearKsKindNEff();
extern int32 XGearPracItemN();            // 🔴 v140: 確認部屋の品目数
extern const TCHAR* XGearPracItemName(int32 I);
extern const TCHAR* XGearPracItemDesc(int32 I);
extern const TCHAR* XGearKsTierDesc(int32 K);   // v92 / docs/64 §4(b): 一行の効果説明
extern int32 XGearStoreSynthN();                // v113 / docs/65 §1.2: 合成件数（0=実件数）

// v92: DrawActionBar（B ストアの添え書き）から参照するので**ファイル上部**へ移した
static int32 GXGearGaugePos = 1;   // 0=中央下部 / 1=右下（既定）/ 2=左下 / 3=右中
static FAutoConsoleVariableRef CVarXGearGaugePos(
	TEXT("xgear.GaugePos"), GXGearGaugePos,
	TEXT("v40 §1 射撃ゲージの配置: 0=中央下部(旧) / 1=右下(既定) / 2=左下 / 3=右中"), ECVF_Cheat);

#include "XGearF1GameMode.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/TextureRenderTarget2D.h"   // v41 §3: 機体選択プレビューの RenderTarget
#include "Engine/Texture2D.h"               // v42 §2: 機体選択のヒーロー画像
#include "CanvasItem.h"                      // v41 §3: FCanvasTileItem で RT を貼る
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "XGearGearPreview.h"                // v41 §3: SceneCapture プレビュー actor
#include "XGearGearSelectWidget.h"           // 🔴 v42.1 F-2: 機体選択の UMG 化
#include "Blueprint/UserWidget.h"
#include "XGearGameMode.h"
#include "XGearMob.h"
#include "XGearOrb.h"
#include "XGearPerf.h"                       // v53 §1a: HUD カテゴリの A/B
#include "XGearShell.h"                      // v54 §1: シェル表示中は試合 HUD を描かない
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVSGameMode.h"
#include "XGearWarden.h"

using namespace XGearTuning;

// 🔴 v17: 新 UI の在/不在を 1 スイッチで切り替える（v10 の極小 HUD へ即戻せる）。
//    「戻せない変更をしない」= v9.2 の HandlingPreset・v8 の VisualV8 と同じ運用。
static int32 GXGearHudV17 = 1;
static FAutoConsoleVariableRef CVarXGearHudV17(
	TEXT("xgear.HudV17"), GXGearHudV17,
	TEXT("1 = v17 game UI (default), 0 = v10 minimal HUD"));

// 🔴 レーダーに 1 位を映す例外は **docs/30（王の視線）に従属**する。
//    docs/30 は未裁定なので**既定 OFF**。裁定 K-2 が通ったら 1 にする（Ric 指示どおり CFG で分離）。
static int32 GXGearRadarRank1 = 0;
static FAutoConsoleVariableRef CVarXGearRadarRank1(
	TEXT("xgear.RadarRank1"), GXGearRadarRank1,
	TEXT("1 = show the rank-1 player on radar (depends on docs/30 ruling K-2), 0 = off (default)"));

static FColor CyanC(uint8 A = 255) { return FColor(UI_CyanR, UI_CyanG, UI_CyanB, A); }

// 🔴 v113 / docs/56: **重なり検査の陰性対照**（既定 0）。
//   「重なり 0 件」は、検出器が壊れていても同じ値を返す（docs/56 §3-D = 空振りの合格）。
//   1 = 「試合は進行中」の帯を**v112 までの右端位置**へ戻す。
//   そこはレーダーの真下であり、実際に踏まれていた位置なので、
//   **検出器が生きていれば必ず ≥1 件を報告する**（報告しなければ検査の方が壊れている）。
// 🔴 v118 §2 の**陽性対照**（既定 0 = 製品は不変）:
//   1 = HERO のポートレートを**枠いっぱいに引き伸ばす**（アスペクト比を無視）。
//   独立経路の検査（画素から測る）が**これを検出できること**を示すために使う。
//   検出できない検査は「潰れていない」を証明できていない。
static int32 GXGearStoreStretch = 0;
static FAutoConsoleVariableRef CVarXGearStoreStretch(
	TEXT("xgear.StoreStretch"), GXGearStoreStretch,
	TEXT("v118: 検査の陽性対照 — 1 = HERO を枠いっぱいに伸ばす（比を無視）"), ECVF_Cheat);

static int32 GXGearStoreLapProbe = 0;
static FAutoConsoleVariableRef CVarXGearStoreLapProbe(
	TEXT("xgear.StoreLapProbe"), GXGearStoreLapProbe,
	TEXT("v113: 検査専用 — 進行中の帯を旧位置（右端 = レーダーの下）へ戻す陰性対照"), ECVF_Cheat);
static FColor AmberC(uint8 A = 255) { return FColor(UI_AmberR, UI_AmberG, UI_AmberB, A); }
static FColor WarnC(uint8 A = 255) { return FColor(UI_WarnR, UI_WarnG, UI_WarnB, A); }

// ================= 描画プリミティブ =================================================
void AXGearHUD::DrawPanel(float X, float Y, float W, float H, float Alpha)
{
	const float A = (Alpha < 0.f) ? UI_PanelAlpha : Alpha;
	DrawRect(FLinearColor(0.02f, 0.03f, 0.05f, A), X, Y, W, H);
	DrawFrameLine(X, Y, W, H, CyanC(), UI_LineAlpha);
}

void AXGearHUD::DrawFrameLine(float X, float Y, float W, float H, const FColor& C, float A)
{
	// 参考画像の「角ばった枠」= 四隅を面取りした細線。角丸ではなく**斜めに落とす**
	const float K = UI_Chamfer;
	FLinearColor L(C);
	L.A = A;
	DrawLine(X + K, Y, X + W - K, Y, L, 1.f);                 // 上
	DrawLine(X + K, Y + H, X + W - K, Y + H, L, 1.f);         // 下
	DrawLine(X, Y + K, X, Y + H - K, L, 1.f);                 // 左
	DrawLine(X + W, Y + K, X + W, Y + H - K, L, 1.f);         // 右
	DrawLine(X, Y + K, X + K, Y, L, 1.f);                     // 面取り 4 隅
	DrawLine(X + W - K, Y, X + W, Y + K, L, 1.f);
	DrawLine(X, Y + H - K, X + K, Y + H, L, 1.f);
	DrawLine(X + W - K, Y + H, X + W, Y + H - K, L, 1.f);
}

void AXGearHUD::DrawBar(float X, float Y, float W, float H, float Frac,
                        const FColor& Fill, const FColor& Back)
{
	DrawRect(FLinearColor(Back), X, Y, W, H);
	DrawRect(FLinearColor(Fill), X + 1, Y + 1, (W - 2) * FMath::Clamp(Frac, 0.f, 1.f), H - 2);
}

void AXGearHUD::DrawRing(float CX, float CY, float R, const FColor& C, float A, int32 Seg)
{
	FLinearColor L(C);
	L.A = A;
	float PX = CX + R, PY = CY;
	for (int32 i = 1; i <= Seg; ++i)
	{
		const float T = 2.f * PI * i / Seg;
		const float NX = CX + R * FMath::Cos(T), NY = CY + R * FMath::Sin(T);
		DrawLine(PX, PY, NX, NY, L, 1.f);
		PX = NX;
		PY = NY;
	}
}

void AXGearHUD::DrawPlate(const FVector& WorldPos, const FString& Name, const FColor& Color,
                          float HpFrac)
{
	const FVector S = Project(WorldPos);
	if (S.Z <= 0.f)
	{
		return;
	}
	UFont* Font = GEngine->GetSmallFont();
	float TW = 0.f, TH = 0.f;
	GetTextSize(Name, TW, TH, Font);
	const float X = S.X - TW * 0.5f;
	const float Y = S.Y - TH;
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), X - 8, Y - 3, TW + 16, TH + 5);
	// 参考画像のネームプレートは左右が斜めに落ちている → 上下線 + 面取りで近似
	DrawFrameLine(X - 8, Y - 3, TW + 16, TH + 5, Color, 0.45f);
	DrawText(Name, FLinearColor(Color), X, Y, Font);
	if (HpFrac >= 0.f)
	{
		DrawBar(X - 8, Y + TH + 3, TW + 16, 4.f, HpFrac, Color, FColor(20, 20, 20, 180));
	}
}

// ================= 左上: 機体ステータス =============================================
// ══════════ 🔴 v194 §1（docs/74 §2.5 / Ric 裁定）: 試合中 HUD の撤廃 ══════════
//   撤廃する 4 件 = DrawIdleFwd / DrawMarked / DrawRanking / DrawStatusPanel。
//   🔴 **残す 2 件** = DrawCrosshair（撤廃すると狙えない）/ DrawSessionBar（時計は光にできない）。
//   🔴 資産もコードも消さない。**参照を外し、CFG で戻せること**（docs/70）。
//     `xgear.HudLegacy 1` で 4 件とも元どおり描く（既定 0 = 撤廃後）。
// ══════════ 🔴 v195 §1（Ric 判定 v194 = HUD 不合格「試合に UI が出ている」）══════════
//   残り **全部**を同じ門で外す: DrawRadar / DrawActionBar / DrawWarnings（build tag 含む）/
//   DrawShotGauge / DrawCaptureBanner / 敵機の名札（DrawPlate）/ LOCK ▶ の画面端表示。
//   残すのは**照準と時計の 2 件だけ**。戻すコマンドは同じ `xgear.HudLegacy 1`（docs/70 §5.6〜）。
//   🔴 名札は v62-16 ■5 で [Q] 未裁定のまま既定 1 だったが、「全撤廃」の指示が上位なので
//      既定を 0 へ（`xgear.NameTagGear 1` で単独で戻る = 1 変数の対照 / docs/56 §5.14）。
int32 GXGearHudLegacy = 0;
static FAutoConsoleVariableRef CVarXGearHudLegacy(
	TEXT("xgear.HudLegacy"), GXGearHudLegacy,
	TEXT("v194 §1 / v195 §1: 撤廃した試合中 HUD を戻す。0 = 撤廃（既定 = 照準と時計のみ）/ 1 = 旧 HUD 全部"),
	ECVF_Default);
// 🔴 v195 §1: 残った要素の**実矩形**を 1 Hz でログに出す（[HUD-RECT]）。
//   計器（glow_check / rift_pixel）の除外は、帯（下 15% / 上 12%）ではなく**この矩形**を読む。
//   帯のままだと「世界の光」まで除外してしまう（v194 §1-c の理由が消えた今、帯は残せない）。
float GXGearHudRectLogT = 0.f;

void AXGearHUD::DrawStatusPanel(AXGearPawn* P)
{
	// 🔴 v194 §1 撤廃（docs/74 §2.5）: evo 段は機体の見た目で読める（R-3）。HP/RPM は新 HUD のゲージへ
	//   戻すなら `xgear.HudLegacy 1`。コードは消していない。
	if (GXGearHudLegacy == 0) { return; }
	UFont* F = GEngine->GetSmallFont();
	const float X = UI_Margin, Y = UI_Margin;
	const float W = UI_StatusW;
	const float RowH = 16.f;
	const float H = 26.f + RowH * 3.f + 22.f;
	DrawPanel(X, Y, W, H);
	NoteHudBlock(X, Y, W, H, TEXT("HP パネル"));

	// ヘッダ: ロゴ + X-GEAR（参考画像の 1 行目）
	DrawRect(FLinearColor(CyanC(60)), X + 8, Y + 8, 10, 10);
	DrawText(TEXT("X-GEAR"), FLinearColor(FColor(232, 240, 255)), X + 26, Y + 6, F);
	if (P->EvoStage > 1)
	{
		const FString Ev = FString::Printf(TEXT("EVO %d"), P->EvoStage);
		float TW = 0.f, TH = 0.f;
		GetTextSize(Ev, TW, TH, F);
		DrawText(Ev, FLinearColor(CyanC()), X + W - TW - 10, Y + 6, F);
	}

	float RY = Y + 26.f;
	auto Row = [&](const TCHAR* Label, float Frac, const FColor& Fill, const FString& Val)
	{
		DrawText(Label, FLinearColor(FColor(150, 160, 180)), X + 8, RY - 1, F);
		const float BX = X + 52.f, BW = W - 52.f - UI_ValueW;
		DrawBar(BX, RY + 2, BW, UI_BarH, Frac, Fill, FColor(12, 14, 20, 210));
		// 🔴 v114 docs/65 §3: 実際に描いた Frac を記録（計器は動いているはず）
		XGearVis::Note(*FString::Printf(TEXT("hud:%s"), Label), 1.f,
		               FMath::Clamp(Frac, 0.f, 1.f), BX, RY + 2, BW, UI_BarH, Fill);
		float TW = 0.f, TH = 0.f;
		GetTextSize(Val, TW, TH, F);
		DrawText(Val, FLinearColor(FColor(200, 210, 230)), X + W - TW - 8, RY - 1, F);
		RY += RowH;
	};
	const float HpMaxV = FMath::Max(P->HP / FMath::Max(P->HPn(), 0.0001f), 1.f);
	Row(TEXT("HP"), P->HPn(), P->HPn() < 0.35f ? WarnC() : CyanC(),
	    FString::Printf(TEXT("%.0f / %.0f"), FMath::Max(P->HP, 0.f), HpMaxV));
	Row(TEXT("EN"), P->Energy / EnergyMax, AmberC(),
	    FString::Printf(TEXT("%.0f / %.0f"), P->Energy, EnergyMax));

	// v35 §3（docs/36）: 旧 BLADES 刃アイコン列は**スピードメーター型ゲージへ置換**
	//（DrawShotGauge = Ric 指定の円弧計器。RPM の真実のみを表示 = §2.1）。行スタックからは撤去。
	RY += 4.f;

	// オーブ進行（「進化が近い」が読める = Ric 要求）。位置は CC 判断でステータス直下
	const int32 Need = (P->EvoStage == 1) ? ORB_ToEvo2 : (P->EvoStage == 2 ? ORB_ToEvo3 : 0);
	const FString Ob = Need > 0
		? FString::Printf(TEXT("ORB  %d / %d   → EVO %d"), P->OrbCount, Need, P->EvoStage + 1)
		: TEXT("ORB  MAX");
	DrawText(Ob, FLinearColor(Need > 0 && P->OrbCount >= Need - 1 ? AmberC() : FColor(140, 200, 230)),
	         X + 8, RY, F);
	if (P->HasParasite())
	{
		DrawText(TEXT("PARASITE"), FLinearColor(FColor(190, 110, 255)), X + W - 62.f, RY, F);
	}
}

// ================= 上中央: セッション ================================================
void AXGearHUD::DrawSessionBar(AXGearPawn* P)
{
	UFont* F = GEngine->GetSmallFont();
	AXGearVSGameMode* VS = AXGearVSGameMode::Get(GetWorld());
	AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld());
	const float CX = Canvas->SizeX * 0.5f;
	const float W = 260.f, H = 30.f;
	DrawPanel(CX - W * 0.5f, UI_Margin - 6.f, W, H);
	// 🔴 v195 §1: 矩形は**要素の実寸**で控える = 板 + 下の 2 行（幕名 / 予告）まで。
	//   予告文は 260px より長くなり得るので、幅は実測の最大で取る（固定 px を信じない）。
	{
		UFont* Fm = GEngine->GetSmallFont();
		float ThM = 0.f, TwM = 0.f;
		GetTextSize(TEXT("Hg"), TwM, ThM, Fm);
		const float ExtentW = FMath::Max(W, SessionBlockW);
		const float ExtentH = (UI_Margin + H + 16.f + ThM + 2.f) - (UI_Margin - 6.f);
		NoteHudBlock(CX - ExtentW * 0.5f, UI_Margin - 6.f, ExtentW, ExtentH, TEXT("時計"));
		SessionBlockW = W;   // 下で描く文字の幅で更新する（次フレームの矩形に反映）
	}
	// 🔴 v114: スコアは ScoreDisp でカウントアップする = 動いているはずの代表格
	XGearVis::Note(TEXT("hud:session"), 1.f, ScoreDisp, CX - W * 0.5f, UI_Margin - 6.f, W, H,
	               FColor(225, 236, 252));

	const float Rem = VS ? VS->SessionRemaining() : -1.f;
	// 🔴 v195 §1: 時計は**毎秒変わる**要素 = 静止検出器の陰性対照（hud:gauge は撤廃された）。
	XGearVis::Note(TEXT("hud:clock"), 1.f, FMath::Max(0.f, Rem), CX - W * 0.5f, UI_Margin - 6.f,
	               W, H, FColor(240, 244, 255));
	const FString T = Rem < 0.f ? FString(TEXT("--:--"))
	                            : FString::Printf(TEXT("%d:%02d"), int32(Rem) / 60, int32(Rem) % 60);
	// 参考画像の「12 | 04:32 | 08」= FFA では **自分のスコア | 残時間 | 順位**
	// 🔴 v43 §6b: スコアのカウントアップ（表示値が実値へ滑らかに追いつく = 獲得が「動いて」見える）
	const float ScoreDt = GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.016f;
	if (ScoreDisp < 0.f) { ScoreDisp = P->Score; }
	if (P->Score > ScoreDisp + 0.5f)
	{
		ScorePopT = 0.4f;
		ScoreDisp += FMath::Max((P->Score - ScoreDisp) * FMath::Min(1.f, ScoreDt * 6.f),
		                        ScoreDt * 30.f);
		ScoreDisp = FMath::Min(ScoreDisp, P->Score);
	}
	else if (P->Score < ScoreDisp) { ScoreDisp = P->Score; }   // リセット/減少は即時（嘘をつかない）
	ScorePopT = FMath::Max(0.f, ScorePopT - ScoreDt);
	const FString SL = FString::Printf(TEXT("%.0f"), ScoreDisp);
	const FString SR = F1 ? FString::Printf(TEXT("%d/%d"), F1->RankOf(P), F1->RankTotal())
	                      : FString(TEXT("-"));
	float TW = 0.f, TH = 0.f;
	GetTextSize(T, TW, TH, F);
	DrawText(T, FLinearColor(FColor(240, 244, 255)), CX - TW * 0.5f, UI_Margin, F);
	float LW = 0.f;
	GetTextSize(SL, LW, TH, F);
	DrawText(SL, FLinearColor(CyanC()), CX - 62.f - LW, UI_Margin, F);
	DrawText(SR, FLinearColor(FColor(255, 150, 120)), CX + 62.f, UI_Margin, F);
	FLinearColor Div(FColor(90, 110, 140, 160));
	DrawLine(CX - 46.f, UI_Margin - 2.f, CX - 46.f, UI_Margin + 16.f, Div, 1.f);
	DrawLine(CX + 46.f, UI_Margin - 2.f, CX + 46.f, UI_Margin + 16.f, Div, 1.f);

	if (!F1)
	{
		return;
	}
	// フェーズ名（収集期 / 圧縮期 / 収束期）— docs/26 §1a
	const FString Ph = F1->PhaseName();
	float PW = 0.f;
	GetTextSize(Ph, PW, TH, F);
	DrawText(Ph, FLinearColor(F1->IsConvergePhase() ? FColor(255, 120, 90) : FColor(170, 180, 205)),
	         CX - PW * 0.5f, UI_Margin + H, F);
	SessionBlockW = FMath::Max(SessionBlockW, PW + 8.f);

	// 🔴 フェーズ内の重要イベントを時計まわりで予告（Ric 要求）。30s 前から（SES_CloseWarnSec）
	FString EvName;
	float EvSec = 0.f;
	if (F1->NextSessionEvent(EvName, EvSec))
	{
		const float Pulse = 0.55f + 0.45f * FMath::Sin(GetWorld()->GetTimeSeconds() * 6.f);
		const FString E = FString::Printf(TEXT("%s まで %ds"), *EvName, FMath::CeilToInt(EvSec));
		float EW = 0.f;
		GetTextSize(E, EW, TH, F);
		DrawText(E, FLinearColor(FColor(255, uint8(190 * Pulse), 60)), CX - EW * 0.5f,
		         UI_Margin + H + 16.f, F);
		SessionBlockW = FMath::Max(SessionBlockW, EW + 8.f);
	}
	else if (F1->IsBlackout())
	{
		const FString E = TEXT("BLACKOUT");
		float EW = 0.f;
		GetTextSize(E, EW, TH, F);
		DrawText(E, FLinearColor(FColor(120, 180, 255)), CX - EW * 0.5f, UI_Margin + H + 16.f, F);
	}
}

// ================= 右上: レーダー ====================================================
bool AXGearHUD::RadarProject(const FVector& WorldCm, const FVector& SelfCm, float SelfYaw,
                             float CX, float CY, float& OutX, float& OutY) const
{
	const FVector D = (WorldCm - SelfCm) / M2CM;
	const float S = FMath::Sin(FMath::DegreesToRadians(-SelfYaw));
	const float C = FMath::Cos(FMath::DegreesToRadians(-SelfYaw));
	const float RX = D.X * C - D.Y * S;      // 自機の向きが常に上（進行方向 = 画面上）
	const float RY = D.X * S + D.Y * C;
	const float K = UI_RadarR / UI_RadarRangeM;
	OutX = CX + RY * K;
	OutY = CY - RX * K;
	return FMath::Square(OutX - CX) + FMath::Square(OutY - CY) <= FMath::Square(UI_RadarR - 2.f);
}

void AXGearHUD::DrawRadar(AXGearPawn* P)
{
	// 🔴 v195 §1 撤廃（docs/70 §5.7）: 周囲の機体・PE の方角は、ルナ（1 位）/ 巣リング /
	//   PE の階級発光が運ぶ。🔴 **背後の情報は光では運べない**（撤廃で失われる情報として報告）。
	//   戻すなら `xgear.HudLegacy 1`。コードは消していない。
	if (GXGearHudLegacy == 0) { return; }
	UFont* F = GEngine->GetSmallFont();
	const float CX = Canvas->SizeX - UI_Margin - UI_RadarR;
	const float CY = UI_Margin + UI_RadarR;
	const FVector Self = P->GetActorLocation();
	const float Yaw = P->GetActorRotation().Yaw;

	// 円板の塗り（Canvas に円の塗り潰しが無いので走査線で描く。3px 刻み = 約 60 矩形/フレーム）
	for (float dy = -UI_RadarR; dy <= UI_RadarR; dy += 3.f)
	{
		const float hw = FMath::Sqrt(FMath::Max(UI_RadarR * UI_RadarR - dy * dy, 0.f));
		DrawRect(FLinearColor(0.02f, 0.03f, 0.05f, UI_PanelAlpha), CX - hw, CY + dy, hw * 2.f, 3.f);
	}
	NoteHudBlock(CX - UI_RadarR, CY - UI_RadarR, UI_RadarR * 2.f, UI_RadarR * 2.f,
	             TEXT("レーダー"));
	// 🔴 v114: 自機の向きで中身が回る = 動いているはず（Scale に yaw を正規化して入れる）
	XGearVis::Note(TEXT("hud:radar"), 1.f, FMath::Fmod(Yaw + 720.f, 360.f) / 360.f,
	               CX - UI_RadarR, CY - UI_RadarR, UI_RadarR * 2.f, UI_RadarR * 2.f,
	               FColor(UI_CyanR, UI_CyanG, UI_CyanB));
	DrawRing(CX, CY, UI_RadarR, CyanC(), UI_LineAlpha);
	DrawRing(CX, CY, UI_RadarR * 0.66f, CyanC(), 0.18f, 32);
	DrawRing(CX, CY, UI_RadarR * 0.33f, CyanC(), 0.18f, 28);
	DrawText(TEXT("N"), FLinearColor(FColor(210, 225, 245)), CX - 4.f, CY - UI_RadarR - 14.f, F);

	auto Dot = [&](float X, float Y, float R, const FColor& C)
	{
		DrawRect(FLinearColor(C), X - R, Y - R, R * 2.f, R * 2.f);
	};
	float AX = 0.f, AY = 0.f, BX = 0.f, BY = 0.f;

	// ---- 地形: コースの形（F-2 角丸正方形）。10_build_f2.py の LOOP_A/LOOP_RC と対の写し ----
	{
		FLinearColor L(FColor(120, 150, 190, 120));
		const int32 N = 72;
		bool bHavePrev = false;
		for (int32 i = 0; i <= N; ++i)
		{
			const float T = 2.f * PI * i / N;
			// 角丸正方形の輪郭（超楕円で近似 = 直線 + 角 R を 1 本の式で描く）
			const float c = FMath::Cos(T), s = FMath::Sin(T);
			const float n = 4.f;   // 指数が大きいほど角が立つ（LOOP_RC 55 / A 120 に見合う丸み）
			const float K = FMath::Pow(FMath::Pow(FMath::Abs(c), n) + FMath::Pow(FMath::Abs(s), n),
			                           1.f / n);
			const FVector W(F2_LoopA * c / K * M2CM, F2_LoopA * s / K * M2CM, Self.Z);
			const bool bIn = RadarProject(W, Self, Yaw, CX, CY, BX, BY);
			if (bHavePrev && bIn)
			{
				DrawLine(AX, AY, BX, BY, L, 1.f);
			}
			AX = BX;
			AY = BY;
			bHavePrev = bIn;
		}
	}
	// ---- 弦（封鎖状況が読めること）----
	if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
	{
		for (int32 c = 0; c < 2; ++c)
		{
			const bool bClosed = F1->ChordClosed(c);
			FLinearColor L(bClosed ? FColor(255, 90, 70, 210) : FColor(120, 200, 255, 130));
			const FVector A0 = (c == 0) ? FVector(0, -F2_ChordHalf * M2CM, Self.Z)
			                            : FVector(-F2_ChordHalf * M2CM, 0, Self.Z);
			const FVector A1 = (c == 0) ? FVector(0, F2_ChordHalf * M2CM, Self.Z)
			                            : FVector(F2_ChordHalf * M2CM, 0, Self.Z);
			const bool i0 = RadarProject(A0, Self, Yaw, CX, CY, AX, AY);
			const bool i1 = RadarProject(A1, Self, Yaw, CX, CY, BX, BY);
			if (i0 && i1)
			{
				DrawLine(AX, AY, BX, BY, L, bClosed ? 2.f : 1.f);
			}
		}
	}
	// ---- 管轄（収束期の拡大が見えること = docs/26 の ×2.8 が目で分かる）----
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (!It->bTerritorial)
		{
			continue;
		}
		const float R = It->JurisdictionR();
		const int32 N = 28;
		bool bHavePrev = false;
		FLinearColor L(FColor(190, 110, 255, 150));   // Guardian の色言語 = 紫（**位置は出さない**）
		for (int32 i = 0; i <= N; ++i)
		{
			const float T = 2.f * PI * i / N;
			const FVector W(It->PatrolCenter.X + R * M2CM * FMath::Cos(T),
			                It->PatrolCenter.Y + R * M2CM * FMath::Sin(T), Self.Z);
			const bool bIn = RadarProject(W, Self, Yaw, CX, CY, BX, BY);
			if (bHavePrev && bIn)
			{
				DrawLine(AX, AY, BX, BY, L, 1.f);
			}
			AX = BX;
			AY = BY;
			bHavePrev = bIn;
		}
	}
	// ---- オーブ（光の柱と同じ告知機能。**アイテムは出す / 敵は出さない**）----
	for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
	{
		if (!It->IsOrbActive())
		{
			continue;
		}
		if (RadarProject(It->GetActorLocation(), Self, Yaw, CX, CY, BX, BY))
		{
			Dot(BX, BY, 2.5f, FColor(120, 245, 255, 230));
		}
	}
	// ---- 例外的に映すもの（「呪いと標的の可視化」/ Ric 裁定）----
	//   🔴 敵機・PE・Guardian は**出さない**。光で読む（消灯 A-1 を殺さないため）。
	{
		int32 Rank1 = 0;
		TArray<AXGearF1GameMode::FRankRow> Rows;
		if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
		{
			F1->GetRanking(Rows, P);
		}
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			AXGearPawn* A = *It;
			if (!A || A == P || A->IsDying())
			{
				continue;
			}
			const bool bPara = A->HasParasite();
			// 🔴 v18 判断（docs/16 §9.4 の CFG を実装で確定）: 1 位をレーダーに出すのは
			//    **王の視線が発動している間だけ**。理由 = 視線が出た時点でその機体は
			//    「世界の中」で既に光の輪に晒されている。**世界で見えているものを HUD で隠す方が不整合**。
			//    視線の前は従来どおり出さない（消灯 A-1 の価値を守る）。
			//    `xgear.RadarRank1 1` を立てれば視線に関係なく常時出す（検証用の上書き）。
			AXGearF1GameMode* F1g = AXGearF1GameMode::Get(GetWorld());
			const bool bGazeOn = F1g && F1g->IsGazeActive();
			// v32 §3 賞金首: 成立中は視線と無関係に**全員のレーダー**へ（王の視線と同じ例外枠 =
			//   世界の側で既に金の光に晒されている者を HUD で隠す方が不整合。§2.1 適合）
			const bool bBountyOn = F1g && F1g->BountyPawn() == A;
			const bool bRank1 = ((GXGearRadarRank1 != 0 || bGazeOn || bBountyOn) && Rows.Num() > 0
			                     && Rows[0].Pawn == A);
			if (!bPara && !bRank1)
			{
				continue;
			}
			if (RadarProject(A->GetActorLocation(), Self, Yaw, CX, CY, BX, BY))
			{
				// 賞金首はひと回り大きい金ドット（= 標的の格）
				Dot(BX, BY, bBountyOn ? 4.5f : 3.f,
				    bPara ? FColor(200, 110, 255, 235) : FColor(255, 200, 80, 235));
			}
		}
		(void)Rank1;
	}
	// ---- 自機（消灯中は自分の点も消える = 情報の対称性）----
	if (!P->IsStealth())
	{
		FLinearColor S(CyanC());
		DrawLine(CX, CY - 7.f, CX - 5.f, CY + 5.f, S, 2.f);
		DrawLine(CX, CY - 7.f, CX + 5.f, CY + 5.f, S, 2.f);
		DrawLine(CX - 5.f, CY + 5.f, CX + 5.f, CY + 5.f, S, 2.f);
	}
	else
	{
		DrawText(TEXT("DARK"), FLinearColor(FColor(90, 110, 140)), CX - 14.f, CY - 5.f, F);
	}
}

// ================= 右下: 順位 ========================================================
void AXGearHUD::DrawRanking(AXGearPawn* P)
{
	// 🔴 v194 §1 撤廃（docs/74 §2.5）: 1 位はルナ・マータが示す（docs/72 §3）。2 位以下は docs/74 §2.5 の新 HUD へ
	//   戻すなら `xgear.HudLegacy 1`。コードは消していない。
	if (GXGearHudLegacy == 0) { return; }
	AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld());
	if (!F1)
	{
		return;
	}
	UFont* F = GEngine->GetSmallFont();
	TArray<AXGearF1GameMode::FRankRow> Rows;
	F1->GetRanking(Rows, P);   // Guardian は母集団に居ない（構造的除外 / Ric 裁定）

	const int32 Top = FMath::Min(int32(UI_RankRows), Rows.Num());
	int32 SelfIdx = INDEX_NONE;
	for (int32 i = 0; i < Rows.Num(); ++i)
	{
		if (Rows[i].bSelf)
		{
			SelfIdx = i;
			break;
		}
	}
	const bool bSelfOut = (SelfIdx != INDEX_NONE && SelfIdx >= Top);
	const int32 N = Top + (bSelfOut ? 1 : 0);
	const float RowH = 18.f, W = 210.f;
	const float X = Canvas->SizeX - UI_Margin - W;
	const float Y = Canvas->SizeY - UI_Margin - 28.f - RowH * N;
	DrawPanel(X, Y, W, RowH * N + 8.f);

	auto Row = [&](const AXGearF1GameMode::FRankRow& R, float RY)
	{
		const bool bAbove = (SelfIdx != INDEX_NONE && R.Rank < Rows[SelfIdx].Rank);
		// 🔴 自分より上位 = 下剋上（D-2）の対象。**狙う側にも狙われる側にも読めるよう強調**
		//    （蟲毒 原則2「不快は削除せず設計する」= 首位でいることの緊張を可視化）
		if (R.bSelf)
		{
			DrawRect(FLinearColor(CyanC(38)), X + 2, RY - 2, W - 4, RowH);
		}
		else if (bAbove)
		{
			DrawRect(FLinearColor(FColor(255, 90, 60, 34)), X + 2, RY - 2, W - 4, RowH);
		}
		DrawText(FString::Printf(TEXT("%d"), R.Rank),
		         FLinearColor(R.bSelf ? CyanC() : FColor(170, 180, 200)), X + 8, RY, F);
		const FString Name = R.bSelf ? TEXT("X-GEAR")
		                             : (bAbove ? TEXT("▲ RIVAL") : TEXT("RIVAL"));
		DrawText(Name, FLinearColor(R.bSelf ? FColor(235, 245, 255)
		                                    : (bAbove ? FColor(255, 150, 120) : FColor(180, 190, 210))),
		         X + 28, RY, F);
		const FString Sc = FString::Printf(TEXT("%.0f"), R.Score);
		float TW = 0.f, TH = 0.f;
		GetTextSize(Sc, TW, TH, F);
		DrawText(Sc, FLinearColor(R.bSelf ? CyanC() : FColor(200, 208, 225)), X + W - TW - 8, RY, F);
	};
	float RY = Y + 6.f;
	for (int32 i = 0; i < Top; ++i)
	{
		Row(Rows[i], RY);
		RY += RowH;
	}
	if (bSelfOut)
	{
		FLinearColor L(FColor(90, 110, 140, 140));
		DrawLine(X + 8, RY - 3, X + W - 8, RY - 3, L, 1.f);
		Row(Rows[SelfIdx], RY);
	}
}

// ================= 左下: アクション ==================================================
// 🔴 v89 / docs/64 §3.2: **動詞アイコンを手続きで描く**（新規アセットに依存しない）。
//   参照 `assets/reference/ui/valorant_hud.jpg` から採ったのは**情報設計のみ** —
//   ①キー文字でなく動詞の図形で表す ②状態は塗りで読ませる ③キー文字は小さく隅に添える。
//   🔴 意匠は複製していない（形・配色は X-GEAR 独自に起こした / docs/64 §2）。
enum EXGearVerb : int32
{
	VB_Shot = 0, VB_Net, VB_Tier, VB_TierSel, VB_Store,
	VB_Shield, VB_Blackout, VB_Flare, VB_Lock,
	VB_Boost, VB_Dash, VB_Brake, VB_Drift,
	VB_RearView, VB_ViewReset,
	// 🔴 v113 / docs/65 §2.2: キルストリーク 7 種のアイコン（**手続きで描く** = 新規アセット不要）。
	//   32 始まりにして既存の動詞と**番号空間を分ける**（足しても衝突しない）。
	VB_KS0 = 32
};

void AXGearHUD::DrawVerbGlyph(int32 Verb, float CX, float CY, float R, const FColor& C, float A)
{
	const FLinearColor L(C.R / 255.f, C.G / 255.f, C.B / 255.f, A);
	const float W = FMath::Max(1.8f, R * 0.185f);          // 線幅も R に比例 = 画面比で太る
	auto Ln = [&](float ax, float ay, float bx, float by, float k = 1.f)
	{
		DrawLine(CX + ax * R, CY + ay * R, CX + bx * R, CY + by * R, L, W * k);
	};
	switch (Verb)
	{
	case VB_Shot:        // 射撃 = 弾頭 + 後曳き（右へ飛ぶ）
		Ln(0.15f, -0.45f, 0.75f, 0.f); Ln(0.75f, 0.f, 0.15f, 0.45f); Ln(0.15f, 0.45f, 0.15f, -0.45f);
		Ln(-0.80f, -0.30f, -0.15f, -0.30f, 0.7f); Ln(-0.80f, 0.f, -0.25f, 0.f, 0.7f);
		Ln(-0.80f, 0.30f, -0.15f, 0.30f, 0.7f);
		break;
	case VB_Net:         // ネット = 菱形の網目
		Ln(0.f, -0.80f, 0.80f, 0.f); Ln(0.80f, 0.f, 0.f, 0.80f);
		Ln(0.f, 0.80f, -0.80f, 0.f); Ln(-0.80f, 0.f, 0.f, -0.80f);
		Ln(-0.40f, -0.40f, 0.40f, 0.40f, 0.6f); Ln(0.40f, -0.40f, -0.40f, 0.40f, 0.6f);
		break;
	case VB_Tier:        // 統一発射 = 射出（上向きの矢 + 発射台の弧）
		Ln(0.f, -0.80f, -0.45f, -0.10f); Ln(0.f, -0.80f, 0.45f, -0.10f);
		Ln(0.f, -0.80f, 0.f, 0.35f);
		Ln(-0.65f, 0.60f, -0.30f, 0.72f, 0.7f); Ln(-0.30f, 0.72f, 0.30f, 0.72f, 0.7f);
		Ln(0.30f, 0.72f, 0.65f, 0.60f, 0.7f);
		break;
	case VB_TierSel:     // 段を選ぶ = 高さの違う 3 本（階段）
		Ln(-0.60f, 0.70f, -0.60f, 0.10f); Ln(0.f, 0.70f, 0.f, -0.25f); Ln(0.60f, 0.70f, 0.60f, -0.65f);
		Ln(-0.80f, 0.78f, 0.80f, 0.78f, 0.6f);
		break;
	case VB_Store:       // ストア = 品目の格子（2×2）
		Ln(-0.70f, -0.70f, -0.10f, -0.70f); Ln(-0.70f, -0.10f, -0.10f, -0.10f);
		Ln(-0.70f, -0.70f, -0.70f, -0.10f); Ln(-0.10f, -0.70f, -0.10f, -0.10f);
		Ln(0.15f, -0.70f, 0.72f, -0.70f); Ln(0.15f, -0.10f, 0.72f, -0.10f);
		Ln(0.15f, -0.70f, 0.15f, -0.10f); Ln(0.72f, -0.70f, 0.72f, -0.10f);
		Ln(-0.70f, 0.18f, -0.10f, 0.18f); Ln(-0.70f, 0.72f, -0.10f, 0.72f);
		Ln(-0.70f, 0.18f, -0.70f, 0.72f); Ln(-0.10f, 0.18f, -0.10f, 0.72f);
		Ln(0.15f, 0.18f, 0.72f, 0.18f); Ln(0.15f, 0.72f, 0.72f, 0.72f);
		Ln(0.15f, 0.18f, 0.15f, 0.72f); Ln(0.72f, 0.18f, 0.72f, 0.72f);
		break;
	case VB_Shield:      // シールド = 盾（上辺 + 両肩 + 下の尖り）
		Ln(-0.62f, -0.55f, 0.62f, -0.55f); Ln(-0.62f, -0.55f, -0.62f, 0.10f);
		Ln(0.62f, -0.55f, 0.62f, 0.10f); Ln(-0.62f, 0.10f, 0.f, 0.80f); Ln(0.62f, 0.10f, 0.f, 0.80f);
		break;
	case VB_Blackout:    // 消灯 = 灯を斜線で断つ
		DrawRing(CX, CY, R * 0.62f, C, A, 28);
		Ln(-0.62f, 0.62f, 0.62f, -0.62f, 1.15f);
		break;
	case VB_Flare:       // フレア = 偽の光（中心 + 放射 6 本）
		for (int32 i = 0; i < 6; ++i)
		{
			const float Ang = FMath::DegreesToRadians(60.f * i);
			Ln(FMath::Cos(Ang) * 0.30f, FMath::Sin(Ang) * 0.30f,
			   FMath::Cos(Ang) * 0.82f, FMath::Sin(Ang) * 0.82f);
		}
		DrawRing(CX, CY, R * 0.20f, C, A, 16);
		break;
	case VB_Lock:        // ロック = 四隅の括り
		Ln(-0.75f, -0.42f, -0.75f, -0.75f); Ln(-0.75f, -0.75f, -0.42f, -0.75f);
		Ln(0.42f, -0.75f, 0.75f, -0.75f); Ln(0.75f, -0.75f, 0.75f, -0.42f);
		Ln(0.75f, 0.42f, 0.75f, 0.75f); Ln(0.75f, 0.75f, 0.42f, 0.75f);
		Ln(-0.42f, 0.75f, -0.75f, 0.75f); Ln(-0.75f, 0.75f, -0.75f, 0.42f);
		DrawRing(CX, CY, R * 0.22f, C, A, 16);
		break;
	case VB_Boost:       // ブースト = 二重シェブロン（上へ）
		Ln(-0.62f, 0.15f, 0.f, -0.45f); Ln(0.f, -0.45f, 0.62f, 0.15f);
		Ln(-0.62f, 0.72f, 0.f, 0.12f); Ln(0.f, 0.12f, 0.62f, 0.72f);
		break;
	case VB_Dash:        // ダッシュ = 矢 + 速度線
		Ln(-0.20f, 0.f, 0.72f, 0.f); Ln(0.72f, 0.f, 0.30f, -0.38f); Ln(0.72f, 0.f, 0.30f, 0.38f);
		Ln(-0.82f, -0.40f, -0.30f, -0.40f, 0.65f); Ln(-0.82f, 0.40f, -0.30f, 0.40f, 0.65f);
		break;
	case VB_Brake:       // ブレーキ = 床に突き当てて止める
		Ln(0.f, -0.78f, 0.f, 0.18f); Ln(0.f, 0.18f, -0.40f, -0.22f); Ln(0.f, 0.18f, 0.40f, -0.22f);
		Ln(-0.76f, 0.56f, 0.76f, 0.56f, 1.25f);
		break;
	case VB_Drift:       // ドリフト = 弧 + 接線（滑り）
		for (int32 i = 0; i < 10; ++i)
		{
			const float a0 = FMath::DegreesToRadians(200.f + 10.f * i);
			const float a1 = FMath::DegreesToRadians(200.f + 10.f * (i + 1));
			Ln(FMath::Cos(a0) * 0.72f, FMath::Sin(a0) * 0.72f,
			   FMath::Cos(a1) * 0.72f, FMath::Sin(a1) * 0.72f);
		}
		Ln(0.20f, 0.72f, 0.85f, 0.30f, 0.75f);
		break;
	case VB_RearView:    // 後方視点 = U ターン
		for (int32 i = 0; i < 10; ++i)
		{
			const float a0 = FMath::DegreesToRadians(180.f + 18.f * i);
			const float a1 = FMath::DegreesToRadians(180.f + 18.f * (i + 1));
			Ln(FMath::Cos(a0) * 0.55f, FMath::Sin(a0) * 0.55f - 0.10f,
			   FMath::Cos(a1) * 0.55f, FMath::Sin(a1) * 0.55f - 0.10f);
		}
		Ln(-0.55f, -0.10f, -0.55f, 0.62f); Ln(-0.55f, 0.62f, -0.86f, 0.24f);
		Ln(-0.55f, 0.62f, -0.24f, 0.24f);
		break;
	// ── 🔴 v113: キルストリーク 7 種（VB_KS0 + 中身）─────────────────
	case VB_KS0 + 0:     // ブレード = 前方の扇 + 2 枚の刃
		Ln(-0.70f, 0.60f, 0.70f, 0.60f, 0.6f);
		Ln(-0.75f, -0.10f, -0.30f, -0.60f); Ln(-0.30f, -0.60f, 0.30f, -0.60f);
		Ln(0.30f, -0.60f, 0.75f, -0.10f);
		Ln(0.f, 0.45f, -0.35f, -0.35f); Ln(0.f, 0.45f, 0.35f, -0.35f);
		break;
	case VB_KS0 + 1:     // マッシュ = 壁 + 押し出す矢
		Ln(-0.30f, -0.80f, -0.30f, 0.80f); Ln(0.05f, -0.80f, 0.05f, 0.80f);
		Ln(-0.30f, -0.80f, 0.05f, -0.80f); Ln(-0.30f, 0.80f, 0.05f, 0.80f);
		Ln(0.25f, 0.f, 0.80f, 0.f, 0.8f); Ln(0.80f, 0.f, 0.52f, -0.24f, 0.8f);
		Ln(0.80f, 0.f, 0.52f, 0.24f, 0.8f);
		break;
	case VB_KS0 + 2:     // セントリーガン = 三脚 + 銃身
		Ln(-0.65f, 0.78f, 0.f, 0.10f); Ln(0.65f, 0.78f, 0.f, 0.10f);
		Ln(0.f, 0.78f, 0.f, 0.10f, 0.6f);
		Ln(-0.32f, -0.22f, 0.26f, -0.22f); Ln(-0.32f, -0.22f, -0.32f, 0.12f);
		Ln(0.26f, -0.22f, 0.26f, 0.12f); Ln(-0.32f, 0.12f, 0.26f, 0.12f);
		Ln(0.26f, -0.06f, 0.86f, -0.06f, 0.8f);
		break;
	case VB_KS0 + 3:     // 4WayGun = 中心から水平 4 方向
		Ln(0.f, 0.f, 0.f, -0.82f); Ln(0.f, -0.82f, -0.18f, -0.54f); Ln(0.f, -0.82f, 0.18f, -0.54f);
		Ln(0.f, 0.f, 0.f, 0.82f);  Ln(0.f, 0.82f, -0.18f, 0.54f);  Ln(0.f, 0.82f, 0.18f, 0.54f);
		Ln(0.f, 0.f, -0.82f, 0.f); Ln(-0.82f, 0.f, -0.54f, -0.18f); Ln(-0.82f, 0.f, -0.54f, 0.18f);
		Ln(0.f, 0.f, 0.82f, 0.f);  Ln(0.82f, 0.f, 0.54f, -0.18f);  Ln(0.82f, 0.f, 0.54f, 0.18f);
		break;
	case VB_KS0 + 4:     // フォックスハウンド = 走る四足 + 尖った耳
		Ln(-0.78f, 0.05f, -0.28f, -0.12f); Ln(-0.28f, -0.12f, 0.34f, -0.12f);
		Ln(0.34f, -0.12f, 0.64f, -0.36f);
		Ln(0.64f, -0.36f, 0.78f, -0.62f, 0.8f); Ln(0.64f, -0.36f, 0.48f, -0.60f, 0.8f);
		Ln(-0.28f, -0.12f, -0.44f, 0.56f); Ln(0.06f, -0.12f, -0.02f, 0.62f);
		Ln(0.30f, -0.12f, 0.44f, 0.56f);
		Ln(-0.78f, 0.05f, -0.88f, -0.46f, 0.7f);
		break;
	case VB_KS0 + 5:     // 不死鳥 = V 字の翼 + 下向きの光条
		Ln(-0.86f, -0.46f, -0.26f, -0.06f); Ln(-0.26f, -0.06f, 0.26f, -0.06f);
		Ln(0.26f, -0.06f, 0.86f, -0.46f);
		Ln(-0.26f, -0.06f, 0.f, 0.26f, 0.7f); Ln(0.26f, -0.06f, 0.f, 0.26f, 0.7f);
		Ln(0.f, 0.30f, -0.34f, 0.86f, 0.55f); Ln(0.f, 0.30f, 0.f, 0.86f, 0.55f);
		Ln(0.f, 0.30f, 0.34f, 0.86f, 0.55f);
		break;
	case VB_KS0 + 6:     // 這い寄る鎖 = 波打つ環の列（地を這う）
	{
		for (int32 i = 0; i < 3; ++i)
		{
			const float x = -0.75f + 0.50f * float(i);
			const float y = (i % 2 == 0) ? -0.18f : 0.22f;
			Ln(x, y, x + 0.20f, y - 0.22f, 0.8f); Ln(x + 0.20f, y - 0.22f, x + 0.40f, y, 0.8f);
			Ln(x + 0.40f, y, x + 0.20f, y + 0.22f, 0.8f); Ln(x + 0.20f, y + 0.22f, x, y, 0.8f);
		}
		break;
	}
	case VB_ViewReset:   // 視点リセット = 照準を中心へ戻す
		Ln(0.f, -0.82f, 0.f, -0.36f); Ln(0.f, 0.36f, 0.f, 0.82f);
		Ln(-0.82f, 0.f, -0.36f, 0.f); Ln(0.36f, 0.f, 0.82f, 0.f);
		DrawRing(CX, CY, R * 0.26f, C, A, 20);
		break;
	default: break;
	}
}

void AXGearHUD::DrawActionIcon(float X, float Y, const TCHAR* Key, const TCHAR* Name,
                               float ReadyFrac, bool bActive, const FColor& Tint,
                               float RejectFlash, int32 RejectReason,
                               int32 Verb, bool bLack, float Tile)
{
	using namespace XGearTuning;
	UFont* F = GEngine->GetSmallFont();
	const float S = (Tile > 0.f) ? Tile : UI_ActionSize;
	DrawRect(FLinearColor(0.02f, 0.03f, 0.05f, UI_PanelAlpha), X, Y, S, S);

	// 🔴 v89 docs/64 §3.2: 状態を**形と色**で読ませる（使用可 / CD 中 / 資源不足 / 選択中）。
	//   既存の個別色（動詞の識別色）は「使用可」の色として温存し、状態がそれを上書きする。
	const bool bCD = (ReadyFrac < 1.f);
	FColor GC = Tint;
	if (bActive)    { GC = FColor(V89::ColSelR,  V89::ColSelG,  V89::ColSelB);  }
	else if (bLack) { GC = FColor(V89::ColLackR, V89::ColLackG, V89::ColLackB); }
	else if (bCD)   { GC = FColor(V89::ColDimR,  V89::ColDimG,  V89::ColDimB);  }
	if (HudIconN < 16)
	{
		HudIconState[HudIconN++] = bActive ? 3 : (bLack ? 2 : (bCD ? 1 : 0));
	}

	// CD は「残量を**充填**で」= 下から溜まる（黒で覆うのではなく、満ちていく量を描く）
	if (bCD && !bLack)
	{
		const float FH = (S - 2.f) * FMath::Clamp(ReadyFrac, 0.f, 1.f);
		DrawRect(FLinearColor(FColor(Tint.R, Tint.G, Tint.B, 52)), X + 1, Y + S - 1 - FH, S - 2, FH);
	}
	if (bActive)
	{
		DrawRect(FLinearColor(FColor(GC.R, GC.G, GC.B, 56)), X + 1, Y + 1, S - 2, S - 2);
	}
	DrawFrameLine(X, Y, S, S, GC, bActive ? 0.95f : (bCD ? 0.45f : 0.80f));

	// 動詞グリフ（手続き描画 / 中央・タイル比）
	const float GlyphA = bActive ? 1.f : (bCD ? 0.55f : 0.92f);
	if (Verb >= 0)
	{
		DrawVerbGlyph(Verb, X + S * 0.5f, Y + S * 0.46f, S * V89::HudGlyphFrac, GC, GlyphA);
	}
	// 🔴 v114 docs/65 §3: 見えの標本（描画は変えない）。
	//   Scale に ReadyFrac を入れてあるので、**CD の充填が連続量として記録される**。
	XGearVis::Note(*FString::Printf(TEXT("action:%s"), Key), GlyphA,
	               FMath::Clamp(ReadyFrac, 0.f, 1.f), X, Y, S, S, GC);

	// 🔴 v41.1: 拒否明滅（押したのに出ない理由）。CD/前提未達=赤 / 資源不足=橙
	if (RejectFlash > 0.f)
	{
		const FColor RC = (RejectReason == 1) ? FColor(255, 170, 60) : FColor(255, 70, 70);
		const uint8 A = (uint8)FMath::Clamp(RejectFlash * 200.f, 0.f, 200.f);
		DrawRect(FLinearColor(FColor(RC.R, RC.G, RC.B, (uint8)(A / 2))), X + 1, Y + 1, S - 2, S - 2);
		DrawFrameLine(X - 1, Y - 1, S + 2, S + 2, RC, FMath::Clamp(RejectFlash, 0.f, 1.f));
		DrawFrameLine(X, Y, S, S, RC, FMath::Clamp(RejectFlash, 0.f, 1.f));
	}

	// 🔴 キー文字は**消さずに隅へ小さく**（覚えるまでの橋渡し / docs/64 §3.2）
	if (Key && *Key)
	{
		const float Pad = S * V89::HudKeyPadFrac;
		DrawText(Key, FLinearColor(FColor(bCD ? 110 : 170, bCD ? 120 : 185, bCD ? 142 : 210)),
		         X + Pad, Y + S - Pad - 11.f, F);
	}
	// 名札は**既定で出さない**（これが列を詰まらせていた）。G の段名+コストだけが渡してくる
	if (Name && *Name)
	{
		float TW = 0.f, TH = 0.f;
		GetTextSize(Name, TW, TH, F);
		DrawText(Name, FLinearColor(GC), X + S * 0.5f - TW * 0.5f, Y - TH - 2.f, F);
	}
}

// 🔴 v40 §3: リスポーン/開始の機体選択パネル（名 + 三軸バー・数字キーで選択・選択中を強調）
//   死んでいる 15s を作戦会議に（docs/27 §15）。無選択なら PendingProfileIdx は前回のまま = 前回機体。
// ---- 🔴 v58 §4c: MARKED HUD（最小構成 / docs/58 指示）--------------------------------
//   縮むリング（残り猶予に比例）+ 「MARKED」+ 脈動音。**方向ヒントは出さない**
//   （どこから来るかを教えない = 探して見上げる、が §2b.2 の三段予告の読み方）。
// ══════ 🔴 v177: アイドリング前進の**到達を画面に出す** ══════
//   自動ランでは永久に分からない（自機が台本だから / §5.53）。
//   Ric が 1 回走れば「呼ばれているか」が分かる形にする。
//   🔴 これは診断表示であり製品 HUD ではない（`xgear.IdleFwdHud 0` で消える）。
void AXGearHUD::DrawIdleFwd(AXGearPawn* P)
{
	// 🔴 v194 §1 撤廃（docs/74 §2.5）: v177 の検収用。製品の情報ではない（撤廃しても失われる情報なし）
	//   戻すなら `xgear.HudLegacy 1`。コードは消していない。
	if (GXGearHudLegacy == 0) { return; }
	extern int32 GXGearIdleFwdHud;
	if (!P || !Canvas || GXGearIdleFwdHud == 0) { return; }
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	const float X = Canvas->SizeX * 0.5f, Y = Canvas->SizeY * 0.80f;
	const bool bOn = P->bIdleFwdNow;
	// 🔴 v178 §1c: **回転速度も同じ 1 行に出す**（docs/66 §7 = 確認部屋で判定できること）。
	//   スロットルを変えながら ω が付いてくるか・ブレーキで死なないかが、
	//   この 1 行だけで分かる（自動ランでは判定できない / §5.53）。
	const FString S = FString::Printf(
		TEXT("IDLE FWD %s（スロットル %.2f / 速度 %.1f m/s / 旋回 %.0f°/s ×%.2f）"),
		bOn ? TEXT("到達") : TEXT("未到達"),
		P->HndThrottle, P->GetVelocity().Size2D() / 100.f,
		P->OmegaEffNow, P->OmegaThrKNow);
	float TW = 0.f, TH = 0.f;
	GetTextSize(S, TW, TH, F);
	DrawRect(FLinearColor(FColor(0, 0, 0, 170)), X - TW * 0.5f - 8.f, Y - 4.f, TW + 16.f, TH + 8.f);
	DrawText(S, FLinearColor(bOn ? FColor(120, 255, 150) : FColor(255, 140, 140)),
	         X - TW * 0.5f, Y, F);
}

void AXGearHUD::DrawMarked(AXGearPawn* P)
{
	// 🔴 v194 §1 撤廃（docs/74 §2.5）: v188 で既に機構を止めている（情報はルナの姿が運ぶ）
	//   戻すなら `xgear.HudLegacy 1`。コードは消していない。
	if (GXGearHudLegacy == 0) { return; }
	if (!P || !P->IsMarked() || !Canvas)
	{
		MarkPulseT = 0.f;
		bMarkDrawLogged = false;   // 次の捕捉でまた 1 行出す
		return;
	}
	// ══════ 🔴 v163 §3: **「王に狙われている」が読めているか**を実測する ══════
	//   v162 で王の視線の見え（瞳＋眼の光）を止めた。情報は光が運ぶ（光源の法則）ので、
	//   代わりに MARKED が読めていなければ**執行が理不尽になる**。
	//   → 捕捉のたびに「HUD が実際に描いた」を 1 行出し、[KING] の捕捉件数と突き合わせる。
	//     描画関数の中で出す = 「出したつもり」ではなく「描いた」を主張する。
	if (!bMarkDrawLogged)
	{
		bMarkDrawLogged = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[MARK-HUD] MARKED を描画（縮むリング + 文字 + 脈動音 / 残り猶予 %.1fs）"
		            " — 王の視線の見えを止めた後の**唯一の告知**"),
		       P->MarkLeft());
	}
	const float CX = Canvas->SizeX * 0.5f;
	const float CY = Canvas->SizeY * 0.42f;
	const float K = FMath::Clamp(P->MarkLeft() / XGearTuning::V57::MarkGraceSec, 0.f, 1.f);
	const float R = FMath::Lerp(XGearTuning::V58::MarkHudRMin, XGearTuning::V58::MarkHudRMax, K);
	// 残りが減るほど赤へ・脈動が詰まる（読める緊張。数値は出さない = 最小構成）
	const FColor C = FColor(255, uint8(120 + 100 * K), uint8(60 + 80 * K));
	DrawRing(CX, CY, R, C, 0.85f, 48);
	DrawRing(CX, CY, R + 2.f, C, 0.35f, 48);
	// 🔴 v114 docs/65 §3: リングの半径が猶予に比例して縮む = 連続遷移を持つはず
	XGearVis::Note(TEXT("hud:marked"), 0.85f, K, CX - R, CY - R, R * 2.f, R * 2.f, C);
	UFont* F = GEngine->GetMediumFont();
	float TW = 0.f, TH = 0.f;
	Canvas->TextSize(F, TEXT("MARKED"), TW, TH);
	DrawText(TEXT("MARKED"), FLinearColor(C), CX - TW * 0.5f, CY - R - TH - 6.f, F);
	// 脈動音（残 5s で間隔が半分に詰まる）
	MarkPulseT += GetWorld()->GetDeltaSeconds();
	const float Interval = (P->MarkLeft() <= 5.f)
		? XGearTuning::V58::MarkHudPulseS * 0.5f : XGearTuning::V58::MarkHudPulseS;
	if (MarkPulseT >= Interval)
	{
		MarkPulseT = 0.f;
		P->PlayFeedbackThump(0.35f, 340.f, TEXT("MARKED 脈動"));
	}
}

// ══════ 🔴 v162 §3（Ric 裁定）: **試合開始後の機体変更を廃止** ══════
//   機体は**試合開始時に 1 回だけ**選ぶ。したがって試合中に機体選択を描く画面を外す。
//   🔴 portrait を描いていた画面は 2 つ（v108 の「2 画面」事故の再発防止に列挙する）:
//     ① 開幕 8s 窓の機体選択パネル（UXGearGearSelectWidget / `xgear.Shell 0` の旧経路）
//     ② ストア左列最下段「GEAR — 機体」（= リスポーン時機体選択 / docs/64 §4.2）
//   🔴 シェルの GEAR_SELECT（試合前に 1 回選ぶ画面）は**残す** — これが唯一の選択機会。
//   🔴 資産（assets/ui/gear_select/*.png → /Game/XGear/UI/GearSelect/T_*）は消していない。
//   ⚪ `xgear.InMatchGearSelect 1` で戻る。
int32 GXGearInMatchGearSelect = 0;
static FAutoConsoleVariableRef CVarXGearInMatchGearSelect(
	TEXT("xgear.InMatchGearSelect"), GXGearInMatchGearSelect,
	TEXT("v162 §3: 試合中の機体選択（開幕 8s 窓 / ストアの機体列）。既定 0 = 出さない / 1 = 戻す"));


void AXGearHUD::DrawGearSelect(AXGearPawn* P)
{
	// 🔴 v42.1 F-2（docs/42 §3 / Ric 裁定 B 段階移行）: 機体選択画面のみ UMG 化。
	//   HUD 本体（ステータス/セッション/レーダー/アクション）は Canvas 直描画のまま（条件①）。
	//   選択窓の間だけ UMG widget をビューポートに載せ、毎フレーム Refresh。窓外では外す。
	if (!P)
	{
		return;
	}
	// v56 §5: シェルの GEAR_SELECT 中は**状態で**開く（時刻窓に頼らない）。
	//   xgear.Shell 0（シェル無し）では従来どおり「起動 8 秒窓」で開く = 旧経路は不変。
	// 🔴 v93: **シェルが有効なら「起動 8 秒窓」は使わない**（状態機械が窓を持つ）。
	//   v56 §5 は「時刻窓に頼らない」と書いたが `||` で**時刻窓が生き残っており**、
	//   LOBBY を撮った実写で機体選択パネル（大書きの機体名・3 軸・7 機タイル）が
	//   ロビーの裏に重なって写った（v93 の重なり検査で発見）。
	//   旧経路（`xgear.Shell 0`）は不変 = 従来どおり 8 秒窓で開く。
	// 🔴 v162 §3: 開幕 8s 窓は**試合中の選択**なので外す（機体は試合前に 1 回）。
	const bool bStartWin = (GXGearInMatchGearSelect != 0)
	                       && !AXGearShell::ShellEnabled()
	                       && GetWorld() && GetWorld()->GetTimeSeconds() < 8.f;
	const bool bShellPick = AXGearShell::GearSelectOpen(GetWorld());
	// ══════ 🔴 v160 §3 裁定: **執行時の機体選択を出さない** ══════
	//   執行のたびに選択画面が薄く重なり、**実走の判定を妨げていた**（Ric 実走）。
	//   🔴 本版は「出さない」だけ。完全な削除と画面の列挙は v161。
	//   🔴 併せて記録: **試合開始後の機体変更は廃止**（Ric 裁定）。
	//      機体は**試合開始時に 1 回だけ**選ぶ形になる。
	//      → 執行（IsDying）での再選択はそもそも要らない。
	const bool bShow = bStartWin || bShellPick;   // 🔴 P->IsDying() を外した
	if (!bShow)
	{
		if (GearSelWidget.IsValid())   // 窓外: widget を外す（プレイ中は非表示）
		{
			GearSelWidget->RemoveFromParent();
			GearSelWidget.Reset();
		}
		return;
	}

	// 生成（1 度）: PlayerController 所有で CreateWidget → ビューポート（ZOrder 50 = 最前）。
	if (!GearSelWidget.IsValid())
	{
		if (APlayerController* PC = GetOwningPlayerController())
		{
			if (UXGearGearSelectWidget* W = CreateWidget<UXGearGearSelectWidget>(
				    PC, UXGearGearSelectWidget::StaticClass()))
			{
				W->AddToViewport(50);
				GearSelWidget = W;
			}
		}
	}

	// 🔴 v111 §1: 機体数を決め打ちしない（registry の数をそのまま使う）。
	const int32 N = XGearProfiles::Num();
	const int32 Sel = FMath::Clamp(P->PendingProfileIdx, 0, N - 1);
	const float Remain = bStartWin ? (8.f - GetWorld()->GetTimeSeconds()) : P->DyingRemainSec();
	const float RemainMax = bStartWin ? 8.f : 15.f;
	// 🔴 v43 §6a: ライブ回転小窓の RT（実メッシュ = 退行の可視化・v41 §3 の存置）。選択窓の間だけ Ping
	UTextureRenderTarget2D* LiveRT = nullptr;
	{
		if (!GearPreview.IsValid())
		{
			for (TActorIterator<AXGearGearPreview> It(GetWorld()); It; ++It) { GearPreview = *It; break; }
			if (!GearPreview.IsValid())
			{
				FActorSpawnParameters SP;
				SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				GearPreview = GetWorld()->SpawnActor<AXGearGearPreview>(
					AXGearGearPreview::StaticClass(), FVector(0.f, 0.f, 60000.f), FRotator::ZeroRotator, SP);
			}
		}
		if (GearPreview.IsValid())
		{
			GearPreview->Ping(FLinearColor(0.55f, 0.8f, 1.4f), P->PreviewBodyMesh(), P->PreviewBodySpanM());
			LiveRT = GearPreview->GetRT();
		}
	}
	if (GearSelWidget.IsValid())
	{
		GearSelWidget->Refresh(P, Sel, P->IsDying(), Remain,
		                       RemainMax > 0.f ? Remain / RemainMax : 0.f, LiveRT);
	}

	// 🔴 [FEAT] UI 実在検査（条件② / 不具合27 型の退行防止）:
	//   「選択窓で UMG widget が生成され、実際にビューポートに在る」ことを製品起動時に 1 度ログ。
	//   生成失敗 or 非ビューポートなら 🔴 Error を出す（silent に Canvas へ戻さない = 甘くしない）。
	if (!bUmgFeatLogged)
	{
		bUmgFeatLogged = true;
		const bool bValid = GearSelWidget.IsValid();
		const bool bInVp = bValid && GearSelWidget->IsInViewport();
		if (bValid && bInVp)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] UI 実在検査 v42.1 F-2: 機体選択 UMG widget 生成=1 / ビューポート在=1（選択=%s / HUD本体はCanvas維持）"),
			       *XGearProfiles::Get(Sel).Name);
		}
		else
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[FEAT] 🔴 UI 実在検査 v42.1 F-2 失敗: 機体選択 UMG widget 生成=%d / ビューポート在=%d（不具合27型 = widget が実行時に不在）"),
			       bValid ? 1 : 0, bInVp ? 1 : 0);
		}
	}
}

// 🔴 v43 §6b: 捕獲完了バナー（級と点を大きく 0.8s・中央上 = スコア獲得の瞬間の演出）
static void DrawCaptureBanner(AXGearHUD* H, UCanvas* Canvas, AXGearPawn* P)
{
	// 🔴 v195 §1 撤廃（docs/70 §5.10）: 捕獲の成立はバルーンの浮上と破裂で読める。
	//   🔴 **得点の数値は光では運べない**（撤廃で失われる情報として報告）。
	//   戻すなら `xgear.HudLegacy 1`。コードは消していない。
	if (GXGearHudLegacy == 0) { return; }
	// 🔴 v62-16 仕上げ ■4: 描画経路に到達しているかを確定させる（docs/56 類型B = 在る vs 効く）。
	if (!P || P->CaptureBannerT <= 0.f || P->CaptureBannerText.IsEmpty())
	{
		static double sLastNo = 0.0;
		if (P && P->CaptureBannerT > 0.f && FPlatformTime::Seconds() - sLastNo > 1.0)
		{
			sLastNo = FPlatformTime::Seconds();
			UE_LOG(LogTemp, Warning, TEXT("[SCOREPOP] 描画スキップ: T=%.2f 文字列空=%d"),
			       P->CaptureBannerT, P->CaptureBannerText.IsEmpty() ? 1 : 0);
		}
		return;
	}
	{
		static double sLastYes = 0.0;
		if (FPlatformTime::Seconds() - sLastYes > 0.2)
		{
			sLastYes = FPlatformTime::Seconds();
			UE_LOG(LogTemp, Warning, TEXT("[SCOREPOP] 描画到達: %s T=%.2f"),
			       *P->CaptureBannerText, P->CaptureBannerT);
		}
	}
	using namespace XGearTuning;
	const float K = FMath::Clamp(P->CaptureBannerT / V62Q::ScorePopSec, 0.f, 1.f);
	UFont* FL = GEngine->GetLargeFont() ? GEngine->GetLargeFont() : GEngine->GetSmallFont();
	float TW = 0.f, TH = 0.f;
	H->GetTextSize(P->CaptureBannerText, TW, TH, FL);
	// 🔴 v62-16 ■4: **数値が主役**（級名は落とした）。大きく出て、わずかに上がりながら消える。
	//   照準（画面中央）を覆わないよう、中央のやや上に置く = CoD 系の作法。
	const float Scale = V62Q::ScorePopScale + 0.45f * FMath::Square(K);
	const float X = Canvas->SizeX * 0.5f - TW * Scale * 0.5f;
	const float Rise = (1.f - K) * V62Q::ScorePopRisePx;   // 消えながら上へ
	const float Y = Canvas->SizeY * V62Q::ScorePopYFrac - Rise;
	FLinearColor C(1.f, 0.86f, 0.35f, FMath::Min(1.f, K * 2.f));   // 金系 = 獲得の色
	H->DrawText(P->CaptureBannerText, C, X, Y, FL, Scale);
}

void AXGearHUD::DrawActionBar(AXGearPawn* P)
{
	using namespace XGearTuning;
	if (!P || !Canvas)
	{
		return;
	}
	// 🔴 v195 §1 撤廃（docs/70 §5.8）: ネット CD / キルストリーク在庫 / シールド / 消灯 /
	//   フレア / ロック / 拒否の短文。🔴 **在庫と CD は光では運べない**（失われる情報として報告）。
	//   拒否の明滅（docs/41 §1d）は**音**（低音）が残るので、拒否されたこと自体は分かる。
	//   戻すなら `xgear.HudLegacy 1`。コードは消していない。
	if (GXGearHudLegacy == 0) { return; }
	// 🔴 v92 / docs/64 §3 改訂（Ric 実走 = 画面が圧迫されている）: **14 枠 → 6 枠**。
	//   残す基準 = **状態を持つものだけ**（残量・クールダウン・選択状態があるもの）。
	//   外した 8 つ（LMB 射撃 / B ストア / Shift ブースト / Space ダッシュ /
	//   Alt ブレーキ / Ctrl ドリフト / T 後方視点 / V 視点リセット）は
	//   **常に使えて状態を持たない**ので、枠を占める価値より圧迫の害が勝る。
	//   🔴 機能は残す。表示から外すだけ。
	//   🔴 docs/56 §3-N（画面に無い操作は関係者全員にとって存在しない）との衝突は、
	//      **ストア画面の全キー一覧**で解消する（DrawStore の帯）。
	HudIconN = 0;   // v89: 本フレームの状態記録をリセット
	const float SW = Canvas->SizeX, SH = Canvas->SizeY;
	const float Gap = SW * V89::HudGapFrac;
	const float Sep = SW * V89::HudSepFrac;
	const float S   = (SW * V89::HudRowWFrac - Gap * (V89::HudN - 1) - Sep * V89::HudSepN)
	                  / float(V89::HudN);
	float X = UI_Margin;
	const float Y = SH - SH * V89::HudBotFrac - S;
	NoteHudBlock(UI_Margin, Y, SW * V89::HudRowWFrac, S, TEXT("アクション列"));
	// 🔴 v120 §2: 拒否の**理由を短文で**出す（明滅だけでは「何が足りないか」が判らない）。
	//   Ric 実走では G を押しても**何も返らなかった**（TryFireTier が NotifyReject を
	//   呼んでいなかった = docs/65 §3.2「触れば応える」の違反）。
	//   短文は**アクション列のすぐ上**に 1.6s だけ出す（計器は増やさない）。
	if (P->LastRejectT > 0.f && !P->LastRejectReason.IsEmpty())
	{
		const float A = FMath::Clamp(P->LastRejectT / 0.5f, 0.f, 1.f);
		const FString Msg = FString::Printf(TEXT("✖ %s"), *P->LastRejectReason);
		float TWr = 0.f, THr = 0.f;
		GetTextSize(Msg, TWr, THr, GEngine->GetMediumFont());
		DrawText(Msg, FLinearColor(1.f, 0.45f, 0.38f, A),
		         UI_Margin, Y - THr - SH * 0.008f, GEngine->GetMediumFont());
		// 三検査の対象にする（反応検査が「応えた」と読めるように）
		XGearVis::Note(TEXT("hud:reject"), A, 1.f, UI_Margin, Y - THr - SH * 0.008f,
		               TWr, THr, FColor(255, 115, 97));
	}

	auto RejF = [P](const TCHAR* K) -> float
	{
		return (P->RejectFlashT > 0.f && P->RejectKey == K)
		           ? FMath::Clamp(P->RejectFlashT / 0.35f, 0.f, 1.f) : 0.f;
	};
	const int32 RR = P->RejectReason;
	auto Adv = [&]() { X += S + Gap; };

	// ① ネット（CD を持つ = 収入の動詞）
	DrawActionIcon(X, Y, TEXT("RMB"), TEXT(""),
	               P->NetCdT <= 0.f ? 1.f : 1.f - P->NetCdT / XGearTuning::NET_CdSec,
	               false, FColor(120, 255, 190), RejF(TEXT("右クリック")), RR,
	               VB_Net, false, S);
	Adv();
	// ② キルストリーク（pt の充足 = 資源不足を持つ / セット中の名が出る）
	{
		const int32 Sel = FMath::Clamp(P->KsTierSel, 0, V77::TierN - 1);
		const float Cost = P->KsTierCostEff(Sel);
		const bool bUsable = (P->KsPtCur >= Cost);
		DrawActionIcon(X, Y, TEXT("G"),
		               *FString::Printf(TEXT("%s %.0fpt"),
		                                XGearKsTierName(P->KsTierKind[Sel]), Cost),
		               1.f, false, FColor(255, 215, 120), RejF(TEXT("G")), RR,
		               VB_Tier, !bUsable, S);
	}
	Adv();
	// ③ シールド（CD / 発動中）
	DrawActionIcon(X, Y, TEXT("E"), TEXT(""),
	               P->TurfCdT <= 0.f ? 1.f : 1.f - P->TurfCdT / XGearTuning::TURF_CDSec,
	               P->TurfActive > 0, FColor(120, 200, 255), RejF(TEXT("E")), RR,
	               VB_Shield, false, S);
	Adv();
	// ④ 消灯（CD 18s / 発動中）— 残りが読めること（Ric 要求）
	{
		const float RF = P->StealthReadyFrac();
		DrawActionIcon(X, Y, TEXT("C"), TEXT(""), RF, P->IsStealth(), FColor(150, 120, 255),
		               RejF(TEXT("C")), RR, VB_Blackout, false, S);
		if (RF < 1.f)
		{
			UFont* F = GEngine->GetSmallFont();
			const FString Rm = FString::Printf(TEXT("%.0f"), (1.f - RF) * STL_CdSec);
			float TW = 0.f, TH = 0.f;
			GetTextSize(Rm, TW, TH, F);
			DrawText(Rm, FLinearColor(FColor(200, 190, 255)),
			         X + S * 0.5f - TW * 0.5f, Y + S * 0.74f, F);
		}
	}
	Adv();
	// ⑤ フレア（消灯ゲート = 前提未達を持つ）
	{
		const bool bGateOpen = XGearTuning::FLARE_NeedStealth == 0 || P->IsStealth();
		const float RF = P->FlareCdT <= 0.f ? 1.f : 1.f - P->FlareCdT / XGearTuning::FLARE_CdSec;
		DrawActionIcon(X, Y, TEXT("F"), TEXT(""), bGateOpen ? RF : 1.f,
		               bGateOpen && RF >= 1.f, FColor(255, 120, 200), RejF(TEXT("F")), RR,
		               VB_Flare, !bGateOpen, S);
	}
	Adv();
	// ⑥ ロック（選択状態を持つ = 対象の有無）
	DrawActionIcon(X, Y, TEXT("R"), TEXT(""), 1.f, P->GetLockTarget() != nullptr,
	               FColor(255, 200, 80), 0.f, RR, VB_Lock, false, S);

	// 🔴 v92 §1: **B（ストア）はキルストリーク計器の近くに小さく添える**（発見できること）。
	//   枠は持たせない（状態を持たないため）が、存在が読めないと誰も開けない。
	{
		UFont* F = GEngine->GetSmallFont();
		const float GX = (GXGearGaugePos == 1) ? SW - SW * 0.094f : SW * 0.5f;
		const float GY = (GXGearGaugePos == 1) ? SH - SH * 0.055f : SH - SH * 0.038f;
		float TW = 0.f, TH = 0.f;
		GetTextSize(TEXT("B  ストア"), TW, TH, F);
		DrawText(TEXT("B  ストア"), FLinearColor(FColor(205, 215, 240)), GX - TW * 0.5f, GY, F);
	}

	// 🔴 v89 検証: 枠の状態を 1Hz で census（画素ではなく**描画の入力**を測る）。
	HudStateLogT -= GetWorld()->GetDeltaSeconds();
	if (HudStateLogT <= 0.f)
	{
		HudStateLogT = 1.0f;
		static const TCHAR* SN[4] = { TEXT("使用可"), TEXT("CD中"), TEXT("不足"), TEXT("選択中") };
		// v92: 6 枠（状態を持つものだけ）
		static const TCHAR* ICN[6] = { TEXT("RMBネット"), TEXT("Gキルストリーク"), TEXT("Eシールド"),
			TEXT("C消灯"), TEXT("Fフレア"), TEXT("Rロック") };
		FString L;
		for (int32 i = 0; i < FMath::Min(HudIconN, 6); ++i)
		{
			L += FString::Printf(TEXT("%s=%s "), ICN[i], SN[FMath::Clamp(HudIconState[i], 0, 3)]);
		}
		UE_LOG(LogTemp, Warning, TEXT("[HUDSTATE] 枠=%d 辺=%.1fpx(画面幅の%.2f%%) 列幅=%.0fpx(%.1f%%) | %s"),
		       HudIconN, S, S / SW * 100.f,
		       S * V89::HudN + Gap * (V89::HudN - 1),
		       (S * V89::HudN + Gap * (V89::HudN - 1)) / SW * 100.f, *L);
	}
}

// ================= 中央下: 警告（R-3 の死守分） ======================================
void AXGearHUD::DrawWarnings(AXGearPawn* P)
{
	// 🔴 v195 §1 撤廃（docs/70 §5.9）: 戦況アナウンス / VULNERABLE / 獲物警報 / 王の視線 /
	//   build tag。失速は回転の見た目と音、捕捉はルナの姿、視線は視線ライトが運ぶ。
	//   🔴 **アナウンスの文面（誰が何をしたか）と build tag は光では運べない**。
	//   build tag の役（Ric が古い版を走らせない）は v62-17 §1 の dll/HEAD ゲートと
	//   タイトル画面の Ver 表示が担う。戻すなら `xgear.HudLegacy 1`。コードは消していない。
	if (GXGearHudLegacy == 0) { return; }
	UFont* F = GEngine->GetSmallFont();
	// 🔴 v47 §8 戦況アナウンス: 画面上部（フェーズ表示の下）に短文 2.5s（優先度キュー = GameMode）
	if (AXGearF1GameMode* AGm = AXGearF1GameMode::Get(GetWorld()))
	{
		if (AGm->AnnounceT > 0.f && !AGm->AnnounceText.IsEmpty())
		{
			float TW = 0.f, TH = 0.f;
			GetTextSize(AGm->AnnounceText, TW, TH, F);
			const float A = FMath::Clamp(AGm->AnnounceT / 0.4f, 0.f, 1.f);   // 末尾 0.4s でフェード
			DrawText(AGm->AnnounceText,
			         FLinearColor(0.85f, 0.92f, 1.f, A),
			         (Canvas->SizeX - TW) * 0.5f, 64.f, F);
			// 🔴 v114: 出るときは? 消えるときは末尾 0.4s フェードがある（出現側を見る）
			XGearVis::Note(TEXT("hud:announce"), A, 1.f,
			               (Canvas->SizeX - TW) * 0.5f, 64.f, TW, TH,
			               FColor(217, 235, 255));
		}
	}
	FString Warn;
	FColor WC = FColor::Red;
	if (P->IsImmune())
	{
		Warn = TEXT("IMMUNITY");
		WC = FColor(120, 170, 255);
	}
	else if (P->IsVulnerable())
	{
		Warn = P->IsChasedByAnyWarden() ? TEXT("!!! GUARDIAN が来る — 回転を上げろ (Shift) !!!")
		                                : TEXT("!! VULNERABLE — 回転を上げろ (Shift) !!");
		const float Pulse = 0.6f + 0.4f * FMath::Sin(GetWorld()->GetTimeSeconds() * 8.f);
		WC = FColor(255, uint8(60 * Pulse), 40);
	}
	if (!Warn.IsEmpty())
	{
		float TW = 0.f, TH = 0.f;
		GetTextSize(Warn, TW, TH, F);
		DrawText(Warn, FLinearColor(WC), (Canvas->SizeX - TW) * 0.5f, Canvas->SizeY - 132.f, F);
	}
	// 🔴 v46 §3b-3 獲物警報: バルーン被弾の瞬間から 2.2s 明滅（VULNERABLE と別段 = 重なっても読める）
	if (P->PreyAlarmT > 0.f)
	{
		const FString A = TEXT("!! 獲物が撃たれた — 守るか、捨てるか !!");
		const float Pulse = 0.55f + 0.45f * FMath::Sin(GetWorld()->GetTimeSeconds() * 10.f);
		float TW = 0.f, TH = 0.f;
		GetTextSize(A, TW, TH, F);
		DrawText(A, FLinearColor(FColor(255, uint8(150 * Pulse), uint8(40 * Pulse))),
		         (Canvas->SizeX - TW) * 0.5f, Canvas->SizeY - 150.f, F);
	}
	// 🔴 v18 王の視線（docs/30 §3.2 の核）: **狙われている本人にだけ**この文言を出す。
	//    他者には「世界の中」の光の輪が見える（HUD で他人の状況を説明しない = docs/30 §9.8 の原則）。
	//    首位でいる限り消えない = 「降りる」という選択肢を突きつける装置。
	if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
	{
		if (F1->IsGazedBy(P))
		{
			const float Pulse = 0.55f + 0.45f * FMath::Sin(GetWorld()->GetTimeSeconds() * 4.f);
			const FString G = TEXT("◉ 王に見られている — 1 位である限り追われる");
			float TW = 0.f, TH = 0.f;
			GetTextSize(G, TW, TH, F);
			DrawText(G, FLinearColor(FColor(255, uint8(200 * Pulse), 60)),
			         (Canvas->SizeX - TW) * 0.5f, Canvas->SizeY - 150.f, F);
		}
	}
	// build tag（検収の生命線 — D-3 の教訓により常時）
	const FString Tag = FString(BuildTag);
	float TW = 0.f, TH = 0.f;
	GetTextSize(Tag, TW, TH, F);
	DrawText(Tag, FLinearColor(FColor(110, 115, 130)), Canvas->SizeX - TW - 10.f,
	         Canvas->SizeY - 20.f, F);
}

// ================= エントリ ==========================================================
// 🔴 v62-16 ■5（Ric 裁定）: ネームタグの秘匿。
//   GUARDIAN = 既定 0（秘匿）。PE は v51 §4 で既に名前なし。
//   機体（ENEMY X-GEAR）は **[Q] 未裁定**のため既定 1（現状維持）。
static int32 GXGearNameTagGuardian = 0;
static FAutoConsoleVariableRef CVarXGearNameTagGuardian(
	TEXT("xgear.NameTagGuardian"), GXGearNameTagGuardian,
	TEXT("v62-16 ■5: GUARDIAN の名札 1=出す / 0=秘匿（既定）"), ECVF_Default);
// 🔴 v195 §1: 既定 1 → **0**（試合中 UI の全撤廃 = docs/74 §2.5。v193 の census に載っていなかった
//   要素で、実写で名指しした）。[Q] の裁定そのものは据え置き = 戻すのは 1 変数で済む。
static int32 GXGearNameTagGear = 0;
static FAutoConsoleVariableRef CVarXGearNameTagGear(
	TEXT("xgear.NameTagGear"), GXGearNameTagGear,
	TEXT("v62-16 ■5 [Q] / v195 §1: 敵機の名札 1=出す / 0=秘匿（既定 = 全撤廃）"), ECVF_Default);

void AXGearHUD::DrawHUD()
{
	Super::DrawHUD();
	// v53 §1a: 帰属ハーネス（xgear.PerfCat）が HUD カテゴリを計測している間だけ描画を止める。
	//   既定 0 では常に false = Ric の実走・通常ランの見た目は一切変わらない。
	if (XGearPerf::IsHudSuppressed())
	{
		return;
	}
	// 🔴 v54 §1: シェル（TITLE / LOBBY 等）を見ている間は試合 HUD を描かない。
	//   xgear.Shell 0 では ShellEnabled() が false なので**従来どおり常に描く**。
	if (AXGearShell::ShellEnabled())
	{
		if (const AXGearF1GameMode* SGM = GetWorld() ? GetWorld()->GetAuthGameMode<AXGearF1GameMode>() : nullptr)
		{
			if (const AXGearShell* Sh = SGM->Shell())
			{
				// 🔴 v56 §5（不具合61）: **GEAR_SELECT の間は素通りさせない。**
				//   v54 でシェルを足したとき「MATCH 以外は HUD を描かない」にしたため、
				//   機体選択の窓（HUD 側に実装がある）ごと消えていた。
				//   遷移ログは LOBBY→GEAR_SELECT→MATCH と正しく出るので気づけなかった
				//   = v54 の RESULT と同じ「ログは正しいのに機能していない」型。
				if (Sh->IsGearSelectState())
				{
					DrawGearSelect(Cast<AXGearPawn>(GetOwningPawn()));
					return;   // 選択窓だけ描く（試合 HUD は出さない）
				}
				// 🔴 v93: GEAR_SELECT **以外**へ移ったら機体選択 widget を**必ず外す**。
				//   v56 の撤去コードは DrawGearSelect の中にあるが、ここで早期 return するため
				//   **その行に到達せず widget が孤児化**していた（LOBBY の実写で
				//   大書きの機体名・3 軸バーがロビーの裏に残って写った = v93 の重なり検査で発見）。
				//   docs/56 §3-L =「外れるべき時に外れるか」を測る、の実例。
				if (GearSelWidget.IsValid())
				{
					GearSelWidget->RemoveFromParent();
					GearSelWidget.Reset();
					UE_LOG(LogTemp, Warning,
					       TEXT("[SHELL] 機体選択 widget を撤去（GEAR_SELECT 以外へ移行 / 孤児化の防止）"));
				}
				// 🔴 v123 / docs/66: 確認部屋では**試合 HUD をそのまま出す**。
				//   見えを別物にしたら「ここで読めて試合で読めない」を作ってしまう
				//   （docs/56 §1k / docs/66 §1）。HUD も含めて**本番と同じ**にする。
				// 🔴 v181 / docs/68 §0b: INSPECT も通す（ここで弾くと console が描けない）。
				//   ただし INSPECT では**試合 HUD を重ねない**（下で console だけ描いて返す）。
				if (!Sh->IsMatchLive() && !Sh->IsPracticeLive() && !Sh->IsInspectLive())
				{
					return;
				}
			}
		}
	}
	if (!AXGearGameMode::VisualV8Enabled(GetWorld()))
	{
		return;   // VSlice/V0: 何も描かない（既存の AddOnScreenDebugMessage HUD が従来どおり）
	}
	if (PlayerOwner && PlayerOwner->WasInputKeyJustPressed(EKeys::F1))
	{
		AXGearGameMode::ToggleDebugHud();
		UE_LOG(LogTemp, Log, TEXT("[HUD] debug HUD %s（F1）"),
		       AXGearGameMode::DebugHudEnabled() ? TEXT("ON") : TEXT("OFF"));
	}
	if (AXGearGameMode::DebugHudEnabled())
	{
		return;   // デバッグ HUD 中は従来表示（Pawn::DrawDebug）に全面を譲る
	}

	APawn* Own = GetOwningPawn();
	const FVector Eye = Own ? Own->GetActorLocation() : FVector::ZeroVector;
	// 🔴 v71 / docs/62 §4（C-24 根治）: 得点者の判定と**同一の入口**で解決する。
	//   以前は HUD だけ `GetOwningPawn()` を見ており、GameMode 側の判定と
	//   別の機体を指しうる状態だった（docs/56 類型A）。食い違いは黙らせず出す。
	AXGearPawn* P = XGearLocalViewPawn(GetWorld());
	if (P != Cast<AXGearPawn>(Own))
	{
		static double sLastMis = 0.0;
		if (FPlatformTime::Seconds() - sLastMis > 2.0)
		{
			sLastMis = FPlatformTime::Seconds();
			UE_LOG(LogTemp, Warning,
			       TEXT("[SCOREPOP] 🔴 HUD 側の食い違い: GetOwningPawn=%s / 統一参照=%s"),
			       Own ? *Own->GetName() : TEXT("なし"), P ? *P->GetName() : TEXT("なし"));
		}
	}
	AActor* Lock = P ? P->GetLockTarget() : nullptr;

	// --- ネームプレート（docs/21 G-6: 種別色分け / v8.1: ロック対象は ▶名前◀） ---
	auto PlateName = [&](AActor* A, const FString& Name)
	{
		return (A == Lock) ? FString::Printf(TEXT("▶ %s ◀"), *Name) : Name;
	};
	// 🔴 v51 §4（docs/50・Ric 裁定）: **PE の NAME 表示は禁止・全削除** — 名前があると
	//   Point 選定が簡単になりすぎる。価値の読みは階級発光（S橙→XL白熱）のみ =
	//   「あの白熱は XL だ」と光を読む者が良い獲物を先に獲る（蟲毒 原則1）。
	//   機体（ENEMY X-GEAR / RIVAL）・GUARDIAN の名札は現状維持（下のループ）。
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* A = *It;
		if (A == Own || A->IsDying()
			|| FVector::Dist2D(A->GetActorLocation(), Eye) / M2CM > VIS_NameplateRangeM)
		{
			continue;
		}
		if (A->IsStealth())
		{
			continue;   // v14 A-1: 消灯中はネームプレートも消える（情報を漏らさない）
		}
		// 🔴 v62-16 ■5: 機体の名札は **[Q] = 未裁定**のため既定 ON のまま残す。
		//   Ric 裁定待ち: 敵機の位置まで光で読ませるか、名札を残すか。
		//   `xgear.NameTagGear 0` で消せる（裁定が出たら既定を変える）。
		if (GXGearNameTagGear != 0)
		{
			DrawPlate(A->GetActorLocation() + FVector(0, 0, 180.f), PlateName(A, TEXT("ENEMY X-GEAR")),
			          WarnC(), A->HPn());                    // 敵機 = 赤（参考画像の表記）
		}
	}
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (FVector::Dist2D(It->GetActorLocation(), Eye) / M2CM > VIS_NameplateRangeM * 1.6f)
		{
			continue;
		}
		// 🔴 v62-16 ■5（Ric 裁定）: **GUARDIAN の名札は秘匿**（既定 0）。
		//   PE は v51 §4 で既に名前なし。これで「どこに何が居るか」は**光だけ**が語る:
		//   Guardian = 紫の視線ライト（足跡 7.8m）と巣リング / PE = 階級発光（S橙→XL白熱）。
		//   `xgear.NameTagGuardian 1` で復帰可。
		if (GXGearNameTagGuardian != 0)
		{
			const FVector PlateAt(It->GetActorLocation().X, It->GetActorLocation().Y,
			                      It->VisibleTopZCm() + 150.f);
			DrawPlate(PlateAt, PlateName(*It, TEXT("GUARDIAN")),
			          FColor(190, 110, 255), -1.f);          // Guardian = 紫・HP バー無し（不滅の圧）
		}
	}
	// 🔴 v47 §5b: ▲ポイントプレートは**削除**（v46 §3b-2 の撤回・Ric 指定）。
	//   値は PE の**階級発光**（S橙→XL白熱 = 世界が語る）が地上でも空でも担う。

	// v8.1 設計変更5: ロック対象が画面外のとき、画面端に方向インジケータ
	// 🔴 v195 §1 撤廃（docs/70 §5.12）: v193 の census に載っていなかった要素。
	//   ロック対象の方角は**カメラのソフトロック（R）**が機首で運ぶ。戻すなら `xgear.HudLegacy 1`。
	if (Lock && Canvas && P && GXGearHudLegacy != 0)
	{
		const FVector S = Project(Lock->GetActorLocation() + FVector(0, 0, 200.f));
		const bool bOff = S.Z <= 0.f || S.X < 0 || S.X > Canvas->SizeX || S.Y < 0 || S.Y > Canvas->SizeY;
		if (bOff)
		{
			const FVector To = Lock->GetActorLocation() - P->GetActorLocation();
			const float DYaw = FMath::FindDeltaAngleDegrees(
				P->GetActorRotation().Yaw, To.GetSafeNormal2D().Rotation().Yaw);
			UFont* F = GEngine->GetSmallFont();
			const FString Ind = DYaw >= 0 ? TEXT("LOCK ▶") : TEXT("◀ LOCK");
			float TW = 0.f, TH = 0.f;
			GetTextSize(Ind, TW, TH, F);
			DrawText(Ind, FLinearColor(FColor(255, 200, 80)),
			         DYaw >= 0 ? Canvas->SizeX - TW - 8.f : 8.f, Canvas->SizeY * 0.45f, F);
		}
	}

	if (!P || !Canvas)
	{
		return;
	}
	LastCanvasW = Canvas->SizeX;   // v195 §1: DrawHUD の外（xgear.HudPixel）から呼ばれる LogHudRects 用
	LastCanvasH = Canvas->SizeY;
	if (!bUiLogged)
	{
		bUiLogged = true;
		// 無人ランでの突合用（Ric 要求「ログと突合」）。構成と幾何の写しを 1 度だけ出す
		UE_LOG(LogTemp, Warning,
		       TEXT("[UI] v17 %s / canvas %.0fx%.0f / radar R=%.0fpx 射程 %.0fm / "
		            "コース写し LOOP_A=%.0f RC=%.0f（10_build_f2.py と一致すること）/ rank1レーダー=%d"
		            " / 🔴 HudLegacy=%d NameTagGear=%d（HUD が最初に描いた瞬間の実値）"),
		       GXGearHudV17 ? TEXT("ON") : TEXT("OFF（v10 極小 HUD）"),
		       float(Canvas->SizeX), float(Canvas->SizeY), UI_RadarR, UI_RadarRangeM,
		       F2_LoopA, F2_LoopRc, GXGearRadarRank1, GXGearHudLegacy, GXGearNameTagGear);
	}
	if (GXGearHudV17 == 0)
	{
		// v10 極小 HUD へのフォールバック（戻せる変更）
		DrawBar(24.f, Canvas->SizeY - 70.f, 170.f, 7.f, P->HPn(),
		        P->HPn() < 0.35f ? WarnC() : FColor(90, 230, 120), FColor(15, 15, 20, 200));
		DrawWarnings(P);
		DrawCaptureBanner(this, Canvas, P);   // v43 §6b 捕獲バナー（フォールバック側）
		return;
	}
	// 🔴 v72 / C-24 の**真因**（v71 の結論を訂正する）:
	//   canvas HUD は**走っていた**。`DrawCaptureBanner` の呼び出しが
	//   **`GXGearHudV17 == 0` のフォールバック分岐の中にしか無く**、その直後に return
	//   していたため、**既定の v17 HUD では一度も描かれなかった**。
	//   ＝ docs/56 類型B（在る vs 効く）の分岐版。「HUD が走っていない」ではなく
	//     「走っているが、その行に**到達しない枝**に置かれていた」。
	//   → 通常経路でも描く。到達を測るログも通常経路へ移す。
	{
		static double sLastReach = 0.0;
		if (P && P->CaptureBannerT > 0.f && FPlatformTime::Seconds() - sLastReach > 0.5)
		{
			sLastReach = FPlatformTime::Seconds();
			UE_LOG(LogTemp, Warning,
			       TEXT("[SCOREPOP] HUD 描画経路に到達（v17 通常経路）: P=%s / T=%.2f / 文字列=\"%s\""),
			       *P->GetName(), P->CaptureBannerT, *P->CaptureBannerText);
		}
	}
	// 🔴 v125 §1: **舵 → 傾き**の応答を見えの三検査へ載せる（docs/65 §3.3 反応検査）。
	//   Scale = 傾き角。舵を切っても一度も動かなければ「静止」として検出される。
	//   位置・大きさは機体の画面位置ではなく**固定**にする（要素の実在だけを測る）。
	//   🔴 **舵の寄与だけ**を載せる（合計を載せると、薙ぎ払いの傾きが混ざって
	//      `xgear.GearBank 0` の陰性対照でも動いてしまう = 検出力が無くなる）。
	XGearVis::Note(TEXT("gear:bank"), 1.f, FMath::Abs(P->BankSteerDeg),
	               0.f, 0.f, 1.f, 1.f, FColor(128, 128, 128));
	// 🔴 v126: **舵そのもの**も載せる。これが無いと
	//   「舵を切ったのに傾かなかった（= 欠陥）」と
	//   「そもそも舵を切っていない（= 分母 0）」が区別できない。
	//   実際に AutoPilot 0 のランで P-4 が FAIL になり、原因は後者だった
	//   （docs/56 §3-D の裏返し = 0 件で ❌ も、0 件で ✅ と同じくらい嘘）。
	XGearVis::Note(TEXT("gear:steer"), 1.f, FMath::Abs(P->HndSteer),
	               0.f, 0.f, 1.f, 1.f, FColor(96, 96, 96));
	// 🔴 v131 / docs/67 §2.3: **被弾 → 揺れ** の応答を三検査へ載せる。
	//   Scale = 現在の揺れの振幅。被弾していないときは 0 のまま = 静止として検出される
	//   （= 種別ごとの陰性対照「喰らっていなければ揺れない」の機械版）。
	XGearVis::Note(TEXT("gear:impact"), 1.f, P->ImpactAmpNow,
	               0.f, 0.f, 1.f, 1.f, FColor(160, 96, 96));
	// 🔴 v132: **被弾そのもの**も載せる（P-4 の gear:steer と同じ理由）。
	//   揺れが動かない理由が「欠陥」なのか「一度も喰らっていない」のかを区別する。
	XGearVis::Note(TEXT("gear:impactn"), 1.f, float(P->ImpactN),
	               0.f, 0.f, 1.f, 1.f, FColor(96, 64, 64));

	// 🔴 v132 / docs/67 §4.3: **PE が棒立ちでない**ことの静止検査。
	//   個体を 1 体に固定すると、その個体が死ぬ・遠ざかると Note が止まって偽 FAIL になる。
	//   → **全個体のずれの最大**を 1 要素として出す（誰か 1 体でも動いていれば非静止）。
	{
		float MaxDev = 0.f;
		int32 NMob = 0;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			++NMob;
			MaxDev = FMath::Max(MaxDev, It->MotionDev);
		}
		if (NMob > 0)
		{
			XGearVis::Note(TEXT("mob:motion"), 1.f, MaxDev, 0.f, 0.f, 1.f, 1.f,
			               FColor(120, 160, 120));
		}
	}

	// ======== 🔴 v126 §1: C-39 の再評価 — **自機は框に入るのか** ==================
	//   C-39（v81 裁定）の根拠 = v80 の実測「`Body->Bounds` 中心が正規化 (0.500, 1.150)
	//   = 画面下端より下」。そこから「自機の見えは自動検証で測れない」が確定した。
	//   🔴 ところが Ric は確認部屋で「**ボタンが自機の下半分を隠す**」と言っている。
	//      隠れるものは**写っている**ので、少なくとも一部は框に入っている可能性がある。
	//   → **中心だけでなく上端・下端も**射影して測り直す。
	//   🔴 アクタ原点ではなく**描画幾何**（Body->Bounds）で測る
	//      （v80 の「原点は画面内・幾何は框外」= C-34 と同型の取り違えを繰り返さない）。
	if (P->HasGearBody() && PlayerOwner && Canvas)
	{
		const float SW = Canvas->SizeX, SH = Canvas->SizeY;
		const FBoxSphereBounds B = P->GearDrawBounds();
		const FVector C = B.Origin;
		const FVector E = B.BoxExtent;
		// 8 隅を射影して**画面上の上端・下端**を取る（中心 1 点では「半分写る」が分からない）
		float MinY = BIG_NUMBER, MaxY = -BIG_NUMBER, MinX = BIG_NUMBER, MaxX = -BIG_NUMBER;
		int32 NProj = 0;
		for (int32 i = 0; i < 8; ++i)
		{
			const FVector Corner(C.X + ((i & 1) ? E.X : -E.X),
			                     C.Y + ((i & 2) ? E.Y : -E.Y),
			                     C.Z + ((i & 4) ? E.Z : -E.Z));
			FVector2D SP2;
			// 🔴 カメラの**後ろ**にある隅は射影が破れて 79.7 のような値を返す
			//   （実測で 54 標本中 14 件）。中央値なら耐えるが、最大・最小は壊れる。
			//   → 画面 3 枚ぶんより外の値は「射影が破れた」として捨て、件数を数える。
			if (PlayerOwner->ProjectWorldLocationToScreen(Corner, SP2, false)
			    && FMath::Abs(SP2.Y) < SH * 3.f && FMath::Abs(SP2.X) < SW * 3.f)
			{
				MinY = FMath::Min(MinY, (float)SP2.Y); MaxY = FMath::Max(MaxY, (float)SP2.Y);
				MinX = FMath::Min(MinX, (float)SP2.X); MaxX = FMath::Max(MaxX, (float)SP2.X);
				++NProj;
			}
		}
		FVector2D CS;
		const bool bCenter = PlayerOwner->ProjectWorldLocationToScreen(C, CS, false);
		FramingLogT -= GetWorld()->GetDeltaSeconds();
		if (FramingLogT <= 0.f && NProj > 0)
		{
			FramingLogT = 0.5f;
			// 框に入っている縦方向の割合（0 = 全く写らない / 1 = 全部写る）
			const float VisTop = FMath::Max(MinY, 0.f);
			const float VisBot = FMath::Min(MaxY, SH);
			const float VisFrac = (MaxY > MinY)
				? FMath::Clamp((VisBot - VisTop) / (MaxY - MinY), 0.f, 1.f) : 0.f;
			XGearData::FRec(TEXT("selfframe"))
				.Add(TEXT("key"), P->GearModelKey)
				.Add(TEXT("nproj"), NProj)   // 8 未満なら射影の破れがあった
				.Add(TEXT("cy"), bCenter ? float(CS.Y) / SH : -1.f)
				.Add(TEXT("cx"), bCenter ? float(CS.X) / SW : -1.f)
				.Add(TEXT("top"), MinY / SH)       // 正規化 = 0 が画面上端 / 1 が下端
				.Add(TEXT("bot"), MaxY / SH)
				.Add(TEXT("left"), MinX / SW)
				.Add(TEXT("right"), MaxX / SW)
				.Add(TEXT("visfrac"), VisFrac)     // 🔴 これが 0 なら「写らない」= C-39 維持
				.Add(TEXT("immune"), P->IsImmune())
				.Emit();
		}
	}

	// 🔴 v181 docs/68 §0b: モデル確認コンソール。
	//   INSPECT のときは**これだけ**描いて返す（試合 HUD を重ねると細部が見えない）。
	{
		const AXGearF1GameMode* IGM = AXGearF1GameMode::Get(GetWorld());
		const AXGearShell* ISh = IGM ? IGM->Shell() : nullptr;
		if (ISh && ISh->IsInspectLive())
		{
			DrawInspect(P);
			return;
		}
	}
	DrawPracticeBar(P);  // 🔴 v123 docs/66 §4: 確認部屋のキルストリーク・ボタン
	DrawStore(P);        // 🔴 v79 docs/63 §5: ストア（B で開閉・時間は止めない）
	DrawCaptureBanner(this, Canvas, P);   // 🔴 v72: 通常経路でも描く（C-24 の是正）
	DrawStatusPanel(P);
	DrawSessionBar(P);
	DrawRadar(P);
	// 🔴 v92 §2(f): ストアを開いている間は**順位表を伏せる**（ストアの右列と重なって
	//   どちらも読めなくなっていた = Ric 実走の「分かりにくい」の一因）。
	//   盤面の可読性（§2.1）は守る: **残り時間と自分の順位は上部のセッションバーに出たまま**なので、
	//   「時計が狂う」類の情報隠蔽ではない。
	if (!P->bStoreOpen) { DrawRanking(P); }
	DrawActionBar(P);
	DrawWarnings(P);
	DrawShotGauge(P);    // v35 §3（docs/36）: スピードメーター型 射撃ゲージ
	DrawCrosshair(P);    // v35 §1: カーソル照準の照星（画面中央 = 弾の飛ぶ先の真実）
	// 🔴 v113: 常設 HUD の外形を確定（次フレームの DrawStore が障害物として読む）
	HudBlockBoxes = MoveTemp(HudBlockNext);
	HudBlockNext.Reset();
	// 🔴 v195 §1: 残った要素の実矩形を 1 Hz で出す（計器の除外矩形 = これを読む / §5.28 = 写さない）。
	GXGearHudRectLogT -= GetWorld()->GetDeltaSeconds();
	if (GXGearHudRectLogT <= 0.f)
	{
		GXGearHudRectLogT = 1.0f;
		LogHudRects(TEXT("1Hz"));
	}
	// 🔴 v114 docs/65 §3: **フレームの確定**（在/不在 → 生存区間 → ポップ/静止の判定）。
	//   DrawHUD の末尾 = 本フレームに描かれたものが出そろった地点。
	XGearVis::Frame(GetWorld());
	DrawMarked(P);       // v58 §4c: MARKED の最小 HUD（縮むリング + 脈動音 + 文字）
	DrawIdleFwd(P);      // 🔴 v177: アイドリング前進の到達（Ric が 1 回走れば分かる）
	DrawGearSelect(P);   // 🔴 v40 §3: リスポーン/開始の機体選択（名 + 三軸バー・数字キーで選択）

	// 🔴 検証（Ric 要求「無人ランで全 UI 要素が正しい値を表示することをログと突合」）:
	//    **HUD が実際に描いた値だけ**を毎秒 1 行出す。ログ側の独立な出所（[F1]/[SESSION]/[ORB] 等）と
	//    突き合わせれば、UI が嘘をついていないことを機械判定できる。
	//    ⚠ ここで再計算しないこと。再計算すると「HUD の表示」ではなく「別計算」を検証してしまう。
	UiLogT += GetWorld()->GetDeltaSeconds();
	if (UiLogT >= 1.f)
	{
		UiLogT = 0.f;
		AXGearVSGameMode* VS = AXGearVSGameMode::Get(GetWorld());
		AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld());
		int32 NJur = 0, NOrb = 0, NExc = 0;
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (It->bTerritorial) { ++NJur; }
		}
		for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
		{
			if (It->IsOrbActive()) { ++NOrb; }
		}
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			if (*It != P && It->HasParasite()) { ++NExc; }
		}
		FString Ev;
		float EvS = 0.f;
		const bool bEv = F1 && F1->NextSessionEvent(Ev, EvS);
		// v35 §3: ゲージが描いた値そのもの（残弾・状態色）を出す = RPM 実値との一致検査の材料
		const int32 GaugeLeft = FMath::Max(0, FMath::FloorToInt(
			(P->RPMn - SentinelAggroThreshold) / P->ShotCostNow()));
		const TCHAR* GaugeState = (P->RPMn <= SentinelAggroThreshold + 0.10f)
			? TEXT("赤") : (P->ShotRegenLockT <= 0.f ? TEXT("青") : TEXT("加熱"));
		UE_LOG(LogTemp, Warning,
		       TEXT("[UI検証] 残%.0fs %s | SCORE %.0f %d/%d位 | HP %.0f EN %.0f RPMn %.3f ゲージ残弾 %d(%s) "
		            "ORB %d EVO %d | CD dash %.2f burst %.2f 消灯 %.2f(%.0fs) ネット %.2f | SMTX %d FLIP %.1f | "
		            "レーダー 管轄%d オーブ%d 例外%d 敵0 | %s"),
		       VS ? VS->SessionRemaining() : -1.f, F1 ? *F1->PhaseName() : TEXT("-"),
		       P->Score, F1 ? F1->RankOf(P) : 0, F1 ? F1->RankTotal() : 0,
		       FMath::Max(P->HP, 0.f), P->Energy, P->RPMn, GaugeLeft, GaugeState,
		       P->OrbCount, P->EvoStage,
		       P->DashReadyFrac(), P->BurstReadyFrac(), P->StealthReadyFrac(),
		       (1.f - P->StealthReadyFrac()) * STL_CdSec, P->NetCdT,
		       P->bSemtexHeld ? 1 : 0, P->FlipT,
		       NJur, NOrb, NExc, bEv ? *FString::Printf(TEXT("予告 %s %.0fs"), *Ev, EvS) : TEXT("予告なし"));
	}
}

// ---- v35 §3（docs/36）: スピードメーター型 射撃ゲージ --------------------------------------
// 針 = 使用量（連射で進む）。高域 = 赤（失速圏接近の警告と連動）/ 冷却中 = 青へ戻る。
// §2.1 遵守: 表示は RPM の真実のみ（ゲージ残弾 = (RPMn−0.35) ÷ 現 evo 単価 の床値）。
// 🔴 v40 §1（Ric「ゲージが機体と被って見づらい」）: 中央下部 → 移設。候補を拡張し実写比較。
//   既定 = 1（右下）= 機体（中央下）・照準（カーソル）・浮上ドローン（上空）と重ならない。

// 🔴 v79 / docs/63 §5: ストア。段への割り当て（並べ替え）を行う。
//   🔴 **開いている間も試合は進む**（時間を止めない）。
//   🔴 タグは増やさない — 出すのは**自機の段構成だけ**で、他機の情報は一切出さない。
// v91 検証リグ: カーソル位置の差し替え（0〜1 の画面比 / 0 = 無効 = 実カーソル）
float GXGearStoreHoverX = 0.f;   // v196: census リグ（XGearPawn.cpp）からも置く
static FAutoConsoleVariableRef CVarXGearStoreHoverX(
	TEXT("xgear.StoreHoverX"), GXGearStoreHoverX, TEXT("v91: ホバー検証の X（画面比）"), ECVF_Cheat);
float GXGearStoreHoverY = 0.f;
static FAutoConsoleVariableRef CVarXGearStoreHoverY(
	TEXT("xgear.StoreHoverY"), GXGearStoreHoverY, TEXT("v91: ホバー検証の Y（画面比）"), ECVF_Cheat);

// 🔴 v113: 常設 HUD の外形を記録する（ストアとの重なりを測るため）。
void AXGearHUD::NoteHudBlock(float X, float Y, float W, float H, const TCHAR* Tag)
{
	HudBlockNext.Add({ X, Y, W, H, FString(Tag) });
	// 🔴 v114: 見えの精査でも**障害物として数える**（v113 §R の死角 = 後から重なるもの）。
	XGearVis::NoteBlocker(Tag, X, Y, W, H);
}

// 🔴 v195 §1: 直前のフレームで確定した常設 HUD の実矩形を 1 行で出す。
//   書式 = `[HUD-RECT] why=<理由> canvas=WxH n=<件数> | <名> x,y,w,h | ...`（px・整数）。
//   Python（xgear_glow_check / xgear_rift_pixel / xgear_hud_pixel）はこの行だけを読む。
//   🔴 件数 0 のときも行を出す（「出なかった」と「HUD が無かった」を区別する / 類型 D）。
// ══════ 🔴 v196 §2 census: STAGE 窓のセル当たり（計器）══════
int32 AXGearHUD::StageCensusAt(float X, float Y, bool& bInWin) const
{
	auto In = [&](const FXGearUiBox& B)
	{
		return B.W > 0.f && X >= B.X && X <= B.X + B.W && Y >= B.Y && Y <= B.Y + B.H;
	};
	bInWin = In(StageWinBox);
	for (int32 i = 0; i < StageCellBoxes.Num(); ++i)
	{
		if (In(StageCellBoxes[i])) { return i; }
	}
	return -1;
}

int32 AXGearHUD::StageCensusPoints(TArray<FVector2D>& Out) const
{
	Out.Reset();
	if (StageCellBoxes.Num() == 0 || LastCanvasW <= 0.f || LastCanvasH <= 0.f) { return 0; }
	const FXGearUiBox& C0 = StageCellBoxes[0];
	// セル1 の左 1/4 = 列と重なる側 / 右 3/4 = 列の外（同じセルで対照を作る）
	Out.Add(FVector2D((C0.X + C0.W * 0.25f) / LastCanvasW, (C0.Y + C0.H * 0.5f) / LastCanvasH));
	Out.Add(FVector2D((C0.X + C0.W * 0.75f) / LastCanvasW, (C0.Y + C0.H * 0.5f) / LastCanvasH));
	for (int32 i = 1; i < StageCellBoxes.Num(); ++i)
	{
		const FXGearUiBox& C = StageCellBoxes[i];
		Out.Add(FVector2D((C.X + C.W * 0.5f) / LastCanvasW, (C.Y + C.H * 0.5f) / LastCanvasH));
	}
	return Out.Num();
}

void AXGearHUD::LogHudRects(const TCHAR* Why)
{
	FString L;
	for (const FXGearUiBox& B : HudBlockBoxes)
	{
		L += FString::Printf(TEXT(" | %s %.0f,%.0f,%.0f,%.0f"), *B.Tag, B.X, B.Y, B.W, B.H);
	}
	// Canvas は DrawHUD の中でしか有効でない（外から呼ばれると null）ので、最後に描いた寸法を使う
	UE_LOG(LogTemp, Warning, TEXT("[HUD-RECT] why=%s canvas=%.0fx%.0f n=%d HudLegacy=%d%s"),
	       Why, LastCanvasW, LastCanvasH, HudBlockBoxes.Num(), GXGearHudLegacy, *L);
}


// 🔴 v113 / docs/65 §1.2: **件数を決め打ちしない**。N 件を領域へ「割って」並べる。
//   セルは領域を**厳密に分割**するので、セル同士は構造的に重ならない。
//   入り切らないときはセルを潰すのではなく**ページを増やす**（v111 の「8 件で限界」の再発防止）。
struct FXGearGrid
{
	int32 Cols = 1, Rows = 1, PerPage = 1, Pages = 1, Page = 0, First = 0, Count = 0;
	float CW = 0.f, CH = 0.f;
	void Cell(int32 Slot, float X, float Y, float& OX, float& OY) const
	{
		OX = X + CW * float(Slot % Cols);
		OY = Y + CH * float(Slot / Cols);
	}
};
static FXGearGrid XGearLayoutGrid(int32 N, float W, float H, float MinCW, float MinCH, int32 Focus)
{
	FXGearGrid G;
	N = FMath::Max(1, N);
	G.Cols = FMath::Max(1, FMath::FloorToInt(W / FMath::Max(1.f, MinCW)));
	G.Rows = FMath::Max(1, FMath::FloorToInt(H / FMath::Max(1.f, MinCH)));
	G.PerPage = G.Cols * G.Rows;
	G.Pages = FMath::DivideAndRoundUp(N, G.PerPage);
	G.Page = (Focus >= 0) ? FMath::Clamp(Focus / G.PerPage, 0, G.Pages - 1) : 0;
	G.First = G.Page * G.PerPage;
	G.Count = FMath::Clamp(N - G.First, 1, G.PerPage);
	// 入り切るときはセルを**大きく**する（必要な列数・行数まで縮める）
	G.Cols = FMath::Min(G.Cols, G.Count);
	G.Rows = FMath::Max(1, FMath::DivideAndRoundUp(G.Count, G.Cols));
	G.CW = W / float(G.Cols);
	G.CH = H / float(G.Rows);
	return G;
}

// ══════ 🔴 v165 §2: 過去ステージの登録簿（PRACTICE から呼び戻す）══════
//   Ric 依頼「今までに作成したステージを選べるように。制作インスピレーション用」。
//   🔴 件数をコードにべた書きしない。**data/stages.txt の行数が唯一の真実**
//      （docs/65 §1.2 増加耐性）。合成 N は `xgear.StageListN` で水増しして検査する。
struct FXGearStageRow
{
	FString Key, Kind, Name, Path, Note;
};

static int32 GXGearStageListN = 0;
static FAutoConsoleVariableRef CVarXGearStageListN(
	TEXT("xgear.StageListN"), GXGearStageListN,
	TEXT("v165 §2: 一覧の件数を合成で水増しして増加耐性を検査（0=実データ / 16 / 32）"));

static const TArray<FXGearStageRow>& XGearStages()
{
	static TArray<FXGearStageRow> Rows;
	static bool bLoaded = false;
	if (!bLoaded)
	{
		bLoaded = true;
		TArray<FString> Lines;
		const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/stages.txt");
		if (FFileHelper::LoadFileToStringArray(Lines, *Path))
		{
			for (const FString& L : Lines)
			{
				if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
				TArray<FString> F;
				L.ParseIntoArray(F, TEXT("|"), false);
				if (F.Num() < 4) { continue; }
				FXGearStageRow R;
				R.Key = F[0].TrimStartAndEnd(); R.Kind = F[1].TrimStartAndEnd();
				R.Name = F[2].TrimStartAndEnd(); R.Path = F[3].TrimStartAndEnd();
				R.Note = (F.Num() > 4) ? F[4].TrimStartAndEnd() : TEXT("");
				Rows.Add(R);
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[STAGE-LIST] 登録簿を読んだ: **%d 件**（%s）"),
		       Rows.Num(), *Path);
	}
	return Rows;
}

// 一覧に出す行（既定 = 遊べる場のみ / 合成 N 指定時は水増し）
static TArray<FXGearStageRow> XGearStagesShown()
{
	TArray<FXGearStageRow> Out;
	for (const FXGearStageRow& R : XGearStages())
	{
		if (R.Kind == TEXT("stage")) { Out.Add(R); }
	}
	// 🔴 合成データ: 件数だけを増やして**器が壊れないか**を見る（中身は複製で足りる）
	if (GXGearStageListN > 0 && Out.Num() > 0)
	{
		const int32 Base = Out.Num();
		while (Out.Num() < GXGearStageListN)
		{
			FXGearStageRow R = Out[Out.Num() % Base];
			R.Name = FString::Printf(TEXT("%s #%d"), *R.Name, Out.Num() + 1);
			Out.Add(R);
		}
		Out.SetNum(GXGearStageListN);
	}
	return Out;
}

// ================= v123 / docs/66 §4: 確認部屋のキルストリーク・ボタン ==============
// 🔴 **pt を消費しない**（経済を迂回する = docs/66 §4）。コスト・CD の検査もしない。
//   ここは「押せば即座に出る」ための場所であり、経済の検査は試合側が持つ。
// 🔴 **件数を決め打ちしない**（docs/65 §1.2）: 種別数は `XGearKsKindNEff()` から取る。
//   `xgear.StoreSynthN` で合成件数に差し替えられる（N=16 で壊れないことを測る）。
// 🔴 **実装 / 表示 / 操作の 3 段**（docs/56 §3-Q）を 1 箇所で満たす:
//   描く矩形・当たり判定・発火を**同じループの同じ矩形**から作る
//   （v111 は「描く側」と「押す側」が別々の配列で、枠は出たのに押せなかった）。
// ══════ 🔴 v165 §2: 過去ステージの一覧（最小の選択画面）══════
//   本版は**列挙 + 最小の選択画面**まで（作り込みはしない / Ric 指示）。
//   🔴 件数は登録簿から。ページ送りは既存の XGearLayoutGrid（ストアで実証済み）を使う。
void AXGearHUD::DrawStageList()
{
	if (!Canvas) { return; }
	const TArray<FXGearStageRow> Rows = XGearStagesShown();
	const float SW = Canvas->SizeX, SH = Canvas->SizeY;
	const float X = SW * 0.04f, Y = SH * 0.16f;
	const float W = SW * 0.34f, H = SH * 0.52f;
	UFont* F = GEngine ? GEngine->GetMediumFont() : nullptr;
	DrawText(TEXT("STAGE — 過去ステージの呼び戻し"),
	         FLinearColor(FColor(232, 240, 255)), X, Y - SH * 0.035f, F);
	if (Rows.Num() == 0)
	{
		// 🔴 v179: 画面テキストから絵文字を外した（小フォントに無く**豆腐**になる）。
		//   §2b で実際に豆腐が写っていたので、横展開として 1 件だけ在ったここも直す。
		DrawText(TEXT("[!] 登録簿が空（data/stages.txt）"),
		         FLinearColor(FColor(255, 120, 120)), X, Y, F);
		return;
	}
	// 🔴 件数をべた書きしない。器がページを決める。
	const FXGearGrid G = XGearLayoutGrid(Rows.Num(), W, H, SW * 0.16f, SH * 0.055f, StageSel);
	// 🔴 v196 §2 census: 窓とセルの矩形を控える（押された点がどのセルか、を同じ矩形で言う）
	StageCellBoxes.Reset();
	StageWinBox.X = X; StageWinBox.Y = Y; StageWinBox.W = W; StageWinBox.H = H;
	StageWinBox.Tag = TEXT("窓");
	for (int32 s = 0; s < G.Count; ++s)
	{
		const int32 Idx = G.First + s;
		if (!Rows.IsValidIndex(Idx)) { continue; }
		float CX = 0.f, CY = 0.f;
		G.Cell(s, X, Y, CX, CY);
		{
			FXGearUiBox CB;
			CB.X = CX; CB.Y = CY; CB.W = G.CW; CB.H = G.CH;
			CB.Tag = FString::Printf(TEXT("セル%d"), Idx + 1);
			StageCellBoxes.Add(CB);
		}
		const bool bSel = (Idx == StageSel);
		DrawRect(FLinearColor(bSel ? FColor(60, 110, 150, 150) : FColor(18, 24, 34, 130)),
		         CX + 2.f, CY + 2.f, G.CW - 4.f, G.CH - 4.f);
		DrawText(FString::Printf(TEXT("%d. %s"), Idx + 1, *Rows[Idx].Name),
		         FLinearColor(bSel ? FColor(255, 255, 255) : FColor(190, 205, 226)),
		         CX + 10.f, CY + G.CH * 0.22f, F);
	}
	DrawText(FString::Printf(TEXT("%d 件 / %d ページ（%d列x%d行）  ページ %d/%d"),
	                         Rows.Num(), G.Pages, G.Cols, G.Rows, G.Page + 1, G.Pages),
	         FLinearColor(FColor(150, 168, 194)), X, Y + H + 6.f, F);
	static int32 LastN = -1;
	if (LastN != Rows.Num())
	{
		LastN = Rows.Num();
		// 🔴 v196 §2 census: 矩形と「入力段の有無」を 1 行で。この窓は v165 で列挙 + 表示まで
		//   （作り込みはしない / Ric 指示）で止まっており、**選択の入力段（クリック → 入室）は書かれていない**
		//   （StageSel を書く箇所 = 0）。= docs/56 §3-Q の 3 段（実装 / 表示 / 操作）のうち操作段が無い。
		{
			FString RL;
			for (const FXGearUiBox& B : StageCellBoxes)
			{
				RL += FString::Printf(TEXT(" | %s %.0f,%.0f,%.0f,%.0f"), *B.Tag, B.X, B.Y, B.W, B.H);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[STAGE-LIST] 矩形（v196 census）: 窓 %.0f,%.0f,%.0f,%.0f%s"
			            " ｜ 🔴 選択の入力段 = **未配線**（v165 = 列挙 + 表示まで / StageSel を書く所 0）"),
			       X, Y, W, H, *RL);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[STAGE-LIST] 一覧 **%d 件** / %d ページ（%d列x%d行・1ページ %d 件）"
		            " ｜ 合成N=%d ｜ 固定 px なし（画面比で配置）%s"),
		       Rows.Num(), G.Pages, G.Cols, G.Rows, G.PerPage, GXGearStageListN,
		       (G.Pages >= 1 && G.Count <= G.PerPage) ? TEXT("✅ 器が追随")
		                                              : TEXT("🔴 器が追随していない"));
	}
}

// ══════════════ 🔴 v181 / docs/68 §0b: モデル確認コンソール（INSPECT）══════════════
//
//   Ric:「機体の確認を PRACTICE 部屋で行うのは限界がありました。
//         簡単に 3D モデルの挙動や細部を確認できるコンソールを作成してください」
//   Ric:「そもそも参照先フォルダパスから呼び出しているかもわからない」
//
//   🔴 **本画面の主たる成果物は「出所の常時表示」である。**
//      フルパス / sha256 / tris / 取込状態 / 段 が、見ている間ずっと読めること。
//
//   不変条:
//   - 🔴 §5.28 真実源を二重に持たない。登録簿（data/evo_models.txt）が唯一の真実で、
//        ここは**読むだけ**。件数も出所も登録簿 → 出所台帳から引く（べた書きしない）。
//   - 🔴 §5.32 在るものを使う: 着せ替えは `ApplyEvoModel`、幕は `xgear.PracticeT`、
//        格子は `XGearLayoutGrid`。二つ目を作らない。
//   - 🔴 黙って別のものを出さない: 未取込は「未取込」と出し、**画面に残っているメッシュ名**も出す。
//   - 🔴 UI の文言に絵文字を入れない（v179 で豆腐になった）。
// 🔴 v181: **選ぶ動作はこの 1 本**（人のクリックも検証リグもここを通る / §5.28）。
//   選択（見るもの）と適用（着せたもの）を**別々に記録**する。
//   混ぜると「選んだ名前」と「画面のもの」が食い違っていても気づけない（= Ric の所見の正体）。
float GXGearInspectTest = 0.f;
// 🔴 v182: 一覧を送る間隔（実写のため既定より伸ばせる）
float GXGearInspectStep = 0.8f;
// ══════ 🔴 v187: 計測のためにターンテーブルを止める ══════
//   ISO 条件を比べたのに値が run ごとに揺れた（leviathan が 幕1 で 差 8.3 ↔ 78.2）。
//   原因は**自分で入れた回転**: 撮る瞬間の向きが run ごとに違い、
//   カメラに向く面が変われば発光画素の色も変わる。= **対照の変数が 1 つではなかった**。
//   → 計測時は角度を固定する（既定 -1 = 回し続ける = 挙動不変）。
float GXGearInspectFixYaw = -1.f;
static FAutoConsoleVariableRef CVarXGearInspectFixYaw(
	TEXT("xgear.InspectFixYaw"), GXGearInspectFixYaw,
	TEXT("v187: INSPECT の被写体をこの角度で固定する（-1 = 回し続ける）"));

// 🔴 v185 §1 リグ: 比較 B に着せる添字（-1 = 比較しない）。実写用。
int32 GXGearInspectCmp = -1;
// 🔴 v187 §3: 段の割当を 1 回実行する（書き戻しの実走確認用・0 = 何もしない）
int32 GXGearInspectAssign = 0;
static FAutoConsoleVariableRef CVarXGearInspectAssign(
	TEXT("xgear.InspectAssign"), GXGearInspectAssign,
	TEXT("v187 §3: いま選んでいる候補をこの段へ割り当てる（1/2/3・0 = しない）"));
static FAutoConsoleVariableRef CVarXGearInspectCmp(
	TEXT("xgear.InspectCmp"), GXGearInspectCmp,
	TEXT("v185 §1: INSPECT の比較 B に着せる一覧の添字（-1 = 比較しない）"));
static FAutoConsoleVariableRef CVarXGearInspectStep(
	TEXT("xgear.InspectStep"), GXGearInspectStep,
	TEXT("v182: INSPECT リグが一覧を送る間隔[秒]（既定 0.8。実写では 3 等に伸ばす）"));
static FAutoConsoleVariableRef CVarXGearInspectTest(
	TEXT("xgear.InspectTest"), GXGearInspectTest,
	TEXT("v181: INSPECT の一覧を順に選ぶ検証リグ（開始時刻[s]・0=無効）"));

// 🔴 v185 §1: **比較 2 体**。B 体は部屋に居る機体を借りる（被写体を新造しない / §5.32）。
//   同じ框・同じ幕で並べるため、A の真横（右 3.2m）に置いて同じ向きにする。
void AXGearHUD::InspectSetCompare(AXGearPawn* P, int32 K)
{
	extern FString XGearEvoCandFile(int32);
	if (!P || !GetWorld()) { return; }
	if (K < 0)
	{
		if (AXGearPawn* Old = InspectPartner.Get()) { Old->SetActorHiddenInGame(true); }
		InspectPartner = nullptr;
		InspectCmpIdx = -1;
		UE_LOG(LogTemp, Warning, TEXT("[INSPECT-CMP] 比較を消した"));
		return;
	}
	AXGearPawn* B = InspectPartner.Get();
	if (!B)
	{
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			if (*It && *It != P) { B = *It; break; }
		}
	}
	if (!B)
	{
		UE_LOG(LogTemp, Error,
		       TEXT("[INSPECT-CMP] 🔴 借りられる機体が居ない = 比較できない（黙って続けない）"));
		return;
	}
	InspectPartner = B;
	B->SetActorHiddenInGame(false);
	B->bSessionFrozen = true;
	const FVector Right = FVector::CrossProduct(FVector::UpVector,
	                                            P->GetActorForwardVector()).GetSafeNormal2D();
	// 🔴 実写で 3 度外した（3.2m 重なる / 右 6.5m は出所パネルの裏 / 左 5.5m は一覧の裏）。
	//   → **кропで当てるのをやめ、画面座標を測って置く**。
	//     空いている帯は x = 一覧の右端 〜 出所パネルの左端。その中へ 2 体を対称に置く。
	//   触るのは**位置だけ**（照明・材には触らない = docs/68 §3.3）。
	const FVector Axis = P->GetActorLocation();
	B->SetActorLocation(Axis + Right * 260.f, false, nullptr, ETeleportType::TeleportPhysics);
	P->SetActorLocation(Axis - Right * 260.f, false, nullptr, ETeleportType::TeleportPhysics);
	// 🔴 置いた結果を**画面座標で**出す（推測で詰めない）。
	if (APlayerController* CPC = Cast<APlayerController>(P->GetController()))
	{
		FVector2D SA, SB;
		const bool bA = CPC->ProjectWorldLocationToScreen(P->GetActorLocation(), SA);
		const bool bB = CPC->ProjectWorldLocationToScreen(B->GetActorLocation(), SB);
		const float W = Canvas ? Canvas->SizeX : 1600.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[INSPECT-CMP] 画面座標 A=(%.0f)%s B=(%.0f)%s ｜ 正規化 A=%.3f B=%.3f"
		            " ｜ 空き帯 = 一覧の右端 0.274 〜 出所パネルの左端 0.620"),
		       SA.X, bA ? TEXT("") : TEXT("[框外]"), SB.X, bB ? TEXT("") : TEXT("[框外]"),
		       SA.X / W, SB.X / W);
	}
	B->SetActorRotation(P->GetActorRotation());
	const FString F = XGearEvoCandFile(K);
	const bool bOk = B->ApplyEvoModel(F, TEXT("INSPECT 比較"));
	InspectCmpIdx = bOk ? K : -1;
	UE_LOG(LogTemp, Warning,
	       TEXT("[INSPECT-CMP] B 体 = %s（%s）→ %s ｜ 画面 **%s** ｜ A = %s"),
	       *B->GetName(), *F, bOk ? TEXT("成功") : TEXT("🔴 失敗（未取込）"),
	       *B->ShownMeshName(), *P->ShownMeshName());
}

void AXGearHUD::InspectPick(AXGearPawn* P, int32 K, const TCHAR* Why)
{
	extern FString XGearEvoCandFile(int32);
	if (!P) { return; }
	InspectSel = K;
	const FString F = XGearEvoCandFile(K);
	const bool bOk = P->ApplyEvoModel(F, TEXT("INSPECT"));
	// 🔴 失敗したら **適用中の添字を更新しない**（画面は前のままなので、そう記録する）
	if (bOk) { InspectApplied = K; }
	UE_LOG(LogTemp, Warning,
	       TEXT("[INSPECT] 選択 %d **%s**（%s）→ 適用 %s ｜ 適用中の添字 %d ｜ 画面 **%s**"),
	       K, *F, Why, bOk ? TEXT("成功") : TEXT("🔴 失敗（未取込）"),
	       InspectApplied, *P->ShownMeshName());
}

void AXGearHUD::DrawInspect(AXGearPawn* P)
{
	using namespace XGearTuning;
	if (!P || !Canvas) { return; }
	const AXGearF1GameMode* GM = AXGearF1GameMode::Get(GetWorld());
	const AXGearShell* Sh = GM ? GM->Shell() : nullptr;
	if (!Sh || !Sh->IsInspectLive())
	{
		InspectHover = -1;
		InspectCtlHover = -1;
		return;
	}
	extern float XGearPracticeLightT();
	extern int32 XGearEvoCandN();
	extern FString XGearEvoCandFile(int32);
	extern bool XGearEvoCandImported(int32);
	extern bool XGearEvoCandAdopted(int32);
	extern int32 XGearEvoCandStage(int32);

	const float SW = Canvas->SizeX, SH = Canvas->SizeY;
	UFont* FS = GEngine->GetSmallFont();
	UFont* FM = GEngine->GetMediumFont();
	const float Dt = GetWorld()->GetDeltaSeconds();

	// 🔴 件数は登録簿から。合成 N（xgear.StoreSynthN）でも壊れないこと（docs/65 §1.2）
	const int32 NReal = FMath::Max(1, XGearEvoCandN());
	const int32 Synth = XGearStoreSynthN();
	const int32 N = (Synth > 0) ? Synth : NReal;

	// ---- 見出し ---------------------------------------------------------------
	DrawRect(FLinearColor(FColor(6, 9, 14, 190)), 0.f, 0.f, SW, SH * 0.085f);
	DrawText(TEXT("INSPECT - モデル確認コンソール"), FLinearColor(FColor(150, 215, 255)),
	         SW * 0.016f, SH * 0.016f, FM);
	DrawText(TEXT("左: 一覧をクリック / 上: 幕と段と挙動 / 右: 出所（Esc でタイトルへ）"),
	         FLinearColor(FColor(130, 160, 196)), SW * 0.016f, SH * 0.050f, FS);

	// ---- カーソル -------------------------------------------------------------
	float MsX = -1.f, MsY = -1.f;
	bool bMouse = false;
	bool bClick = false;
	if (APlayerController* MPC = Cast<APlayerController>(P->GetController()))
	{
		bMouse = P->GetAimScreenPos(MPC, MsX, MsY);
		if (GXGearStoreHoverX > 0.f && GXGearStoreHoverY > 0.f)
		{
			MsX = SW * GXGearStoreHoverX; MsY = SH * GXGearStoreHoverY; bMouse = true;
		}
		bClick = MPC->WasInputKeyJustPressed(EKeys::LeftMouseButton);
	}
	InspectHover = -1;
	InspectCtlHover = -1;

	// ---- 操作列（幕 / 段 / 挙動 / 回転）----------------------------------------
	//   🔴 幕は既存の `xgear.PracticeT` を動かすだけ（照明を複製しない / docs/68 §3.3）
	struct FCtl { const TCHAR* Label; int32 Id; };
	static const FCtl Ctls[] = {
		{ TEXT("幕1 (暗)"),   0 }, { TEXT("王の刻 (明)"), 1 },
		{ TEXT("段1"),        2 }, { TEXT("段2"),         3 }, { TEXT("段3"), 4 },
		{ TEXT("静止"),       5 }, { TEXT("前進"),        6 }, { TEXT("旋回"), 7 },
		{ TEXT("回転 自動/手動"), 8 },
		// 🔴 v185 §1: 比較 2 体 + 段の入れ替え（3 版未着手だったもの）
		{ TEXT("比較に出す/消す"), 9 },
		{ TEXT("段1へ割当"),  10 }, { TEXT("段2へ割当"), 11 }, { TEXT("段3へ割当"), 12 },
	};
	const int32 NCtl = (int32)UE_ARRAY_COUNT(Ctls);
	{
		const float CW = SW * 0.085f, CH = SH * 0.040f;
		const float CX0 = SW * 0.300f, CY0 = SH * 0.012f;
		for (int32 i = 0; i < NCtl; ++i)
		{
			const float cx = CX0 + CW * float(i % 5);
			const float cy = CY0 + CH * 1.15f * float(i / 5);
			const bool bHov = bMouse && MsX >= cx && MsX <= cx + CW - 4.f
			                  && MsY >= cy && MsY <= cy + CH - 4.f;
			if (bHov) { InspectCtlHover = i; }
			DrawRect(FLinearColor(FColor(14, 20, 32, bHov ? 235 : 170)), cx, cy, CW - 4.f, CH - 4.f);
			DrawFrameLine(cx, cy, CW - 4.f, CH - 4.f,
			              bHov ? FColor(235, 245, 255) : CyanC(), bHov ? 1.f : 0.35f);
			float tw = 0.f, th = 0.f;
			GetTextSize(Ctls[i].Label, tw, th, FS);
			const float sc = FMath::Max(0.55f, FMath::Min(1.f, (CW - 14.f) / FMath::Max(1.f, tw)));
			DrawText(Ctls[i].Label,
			         FLinearColor(bHov ? FColor(255, 240, 190) : FColor(186, 202, 226)),
			         cx + 7.f, cy + (CH - 4.f - th * sc) * 0.5f, FS, sc);
			if (bHov && bClick)
			{
				switch (Ctls[i].Id)
				{
				case 0: case 1:
					if (GEngine)
					{
						GEngine->Exec(GetWorld(), Ctls[i].Id == 0 ? TEXT("xgear.PracticeT 0")
						                                          : TEXT("xgear.PracticeT 300"));
					}
					UE_LOG(LogTemp, Warning, TEXT("[INSPECT] 幕を切替: %s"), Ctls[i].Label);
					break;
				case 2: case 3: case 4:
				{
					// 🔴 段の切替も既存の入れ替え機構を通す（2 つ作らない）
					const int32 Want = Ctls[i].Id - 1;
					const FVector Z0 = P->GetActorLocation();
					const FRotator R0 = P->GetActorRotation();
					P->EvoStage = Want;
					const FString F = XGearEvoCandFile(FMath::Clamp(InspectSel, 0, NReal - 1));
					const bool bOk = P->ApplyEvoModel(F, TEXT("INSPECT"));
					UE_LOG(LogTemp, Warning,
					       TEXT("[INSPECT] 段 %d へ（%s）｜ z %.1f→%.1f（Δ%+.1f）"
					            " 回転 Δ(%.1f, %.1f) ｜ %s"),
					       Want, *F, Z0.Z, P->GetActorLocation().Z,
					       P->GetActorLocation().Z - Z0.Z,
					       P->GetActorRotation().Pitch - R0.Pitch,
					       P->GetActorRotation().Roll - R0.Roll,
					       !bOk ? TEXT("🔴 未測定（差し替えが起きていない）")
					            : ((FMath::Abs(P->GetActorLocation().Z - Z0.Z) < 1.f)
					                   ? TEXT("✅ 飛ばない・沈まない・回らない")
					                   : TEXT("🔴 FAIL 入れ替えで動いた")));
					break;
				}
				case 5: case 6: case 7:
					InspectMotion = Ctls[i].Id - 5;
					UE_LOG(LogTemp, Warning, TEXT("[INSPECT] 挙動: %s"), Ctls[i].Label);
					break;
				case 8:
					bInspectAutoTurn = !bInspectAutoTurn;
					UE_LOG(LogTemp, Warning, TEXT("[INSPECT] 回転 = %s"),
					       bInspectAutoTurn ? TEXT("自動") : TEXT("手動"));
					break;
				case 9:
					InspectSetCompare(P, (InspectCmpIdx >= 0) ? -1 : InspectSel);
					break;
				default:
				{
					// 🔴 段の入れ替え: **登録簿へ書き戻す**（真実源は登録簿のまま）
					extern bool XGearEvoAssignStage(const FString&, int32, FString&);
					const int32 WantStage = Ctls[i].Id - 9;   // 10→1 / 11→2 / 12→3
					const FString F2 = XGearEvoCandFile(FMath::Clamp(InspectSel, 0, NReal - 1));
					FString Why2;
					const bool bOk2 = XGearEvoAssignStage(F2, WantStage, Why2);
					UE_LOG(LogTemp, Warning,
					       TEXT("[EVO-STAGE] INSPECT: %s を段%d へ → %s%s"
					            " ｜ 🔴 一覧の再読込は次回起動（登録簿が真実源）"),
					       *F2, WantStage, bOk2 ? TEXT("書き戻した") : TEXT("🔴 失敗: "),
					       bOk2 ? TEXT("") : *Why2);
					break;
				}
				}
			}
		}
	}

	// ---- 左: 一覧（登録簿の全件。採用 / 候補 / 未取込 の区別つき）----------------
	// 🔴 v186 §2: **比較中は一覧と出所パネルを畳み、框を画面いっぱいにする**。
	//   v185 は 2 体の**位置**を 4 度動かして外した（右はパネルの裏 / 左は一覧の裏）。
	//   位置探しをやめ、**邪魔をどかす**（構造で解く）。出所は下に細く 2 体ぶん。
	const bool bCmp = (InspectCmpIdx >= 0);
	const float BX = SW * 0.014f, BY = SH * 0.105f;
	const float BW = SW * 0.260f, BH = SH * 0.840f;
	const float CellH = SH * 0.042f, CellW = SW * 0.260f;
	const int32 RowsFit = FMath::Max(1, FMath::FloorToInt(BH / FMath::Max(1.f, CellH)));
	const int32 ColsNeed = FMath::Max(1, FMath::DivideAndRoundUp(N, RowsFit));
	const FXGearGrid G = XGearLayoutGrid(N, CellW * float(ColsNeed), BH, CellW, CellH,
	                                     InspectSel);
	for (int32 s = 0; s < G.Count && !bCmp; ++s)   // 🔴 比較中は一覧を描かない（框を空ける）
	{
		const int32 Idx = G.First + s;
		const int32 K = Idx % NReal;
		float CX = 0.f, CY = 0.f;
		G.Cell(s, BX, BY, CX, CY);
		const bool bHov = bMouse && MsX >= CX && MsX <= CX + G.CW
		                  && MsY >= CY && MsY <= CY + G.CH;
		if (bHov) { InspectHover = K; }
		const bool bSel = (K == InspectSel);
		const bool bImp = XGearEvoCandImported(K);
		const bool bAdp = XGearEvoCandAdopted(K);
		DrawRect(FLinearColor(FColor(14, 20, 32, bSel ? 240 : (bHov ? 215 : 165))),
		         CX + 2.f, CY + 2.f, G.CW - 6.f, G.CH - 5.f);
		DrawFrameLine(CX + 2.f, CY + 2.f, G.CW - 6.f, G.CH - 5.f,
		              bSel ? FColor(255, 232, 150)
		                   : (bHov ? FColor(235, 245, 255) : CyanC()),
		              bSel ? 1.f : (bHov ? 0.8f : 0.3f));
		// 🔴 ラベルは落とさない（v178 §2）。入らなければ縮める。絵文字は入れない。
		const FString Nm = FString::Printf(TEXT("%s %s%s"),
		                                   bAdp ? TEXT("[採用]") : TEXT("[候補]"),
		                                   *XGearEvoCandFile(K),
		                                   bImp ? TEXT("") : TEXT(" [未取込]"));
		float tw = 0.f, th = 0.f;
		GetTextSize(Nm, tw, th, FS);
		const float Avail = G.CW - 18.f;
		const float sc = FMath::Max(0.55f, FMath::Min(1.f, Avail / FMath::Max(1.f, tw)));
		DrawText(Nm,
		         FLinearColor(!bImp ? FColor(235, 150, 150)
		                            : (bSel ? FColor(255, 240, 190) : FColor(182, 198, 222))),
		         CX + 9.f, CY + (G.CH - 5.f - th * sc) * 0.5f, FS, sc);
		if (bHov && bClick) { InspectPick(P, K, TEXT("クリック")); }
	}

	// ---- 右: 🔴 出所の常時表示（本版の主たる成果物）-----------------------------
	{
		// 🔴 v186 §2: 比較中は**下に細く**（框を空ける）。通常は従来どおり右。
		const float PX = bCmp ? SW * 0.014f : SW * 0.620f;
		const float PY = bCmp ? SH * 0.700f : SH * 0.105f;
		const float PW = bCmp ? SW * 0.972f : SW * 0.366f;
		// 🔴 v185: 比較中は 2 体ぶん入るので縦に伸ばす（件数で高さを決める = 固定 px にしない）
		const float PH = SH * (bCmp ? 0.285f : 0.520f);
		DrawRect(FLinearColor(FColor(8, 12, 18, 215)), PX, PY, PW, PH);
		DrawFrameLine(PX, PY, PW, PH, CyanC(), 0.5f);
		DrawText(TEXT("出所（この画面に出ているモデルの素性）"),
		         FLinearColor(FColor(150, 215, 255)), PX + 12.f, PY + 10.f, FS);

		const int32 ShowIdx = (InspectApplied >= 0) ? InspectApplied : InspectSel;
		const FString File = XGearEvoCandFile(FMath::Clamp(ShowIdx, 0, NReal - 1));
		const FXGearProv& Pv = XGearProvOf(File);
		const int32 UTris = P->ShownTris();
		const int32 UVerts = P->ShownVerts();
		// 🔴 判定は pawn 側の 1 本を呼ぶ（画面とログで指標がずれない / §5.28）
		float RatioErr = -1.f; bool bNameOk = false;
		const bool bGeomOk = P->ProvMatches(Pv, RatioErr, bNameOk);

		TArray<FString> L;
		if (InspectCmpIdx >= 0) { L.Add(TEXT("────── A（左の機体）──────")); }
		L.Add(FString::Printf(TEXT("選択 : %s"), *File));
		L.Add(FString::Printf(TEXT("適用 : %s"),
		                      (InspectApplied >= 0)
		                          ? *XGearEvoCandFile(InspectApplied)
		                          : TEXT("(まだ着せていない)")));
		L.Add(FString::Printf(TEXT("キー : %s"), Pv.bValid ? *Pv.Key : TEXT("(台帳に無い)")));
		L.Add(FString::Printf(TEXT("原本 : %s"),
		                      Pv.Source.IsEmpty() ? TEXT("(不明)") : *Pv.Source));
		L.Add(FString::Printf(TEXT("sha256(原本) : %s"),
		                      Pv.SourceSha.IsEmpty() ? TEXT("(不明)") : *Pv.SourceSha.Left(32)));
		L.Add(FString::Printf(TEXT("            %s"),
		                      Pv.SourceSha.Len() > 32 ? *Pv.SourceSha.Mid(32) : TEXT("")));
		L.Add(FString::Printf(TEXT("取込 glb : %s"),
		                      Pv.Processed.IsEmpty() ? TEXT("[未取込]") : *Pv.Processed));
		L.Add(FString::Printf(TEXT("uasset : %s"),
		                      Pv.UassetPath.IsEmpty() ? TEXT("(不明)") : *Pv.UassetPath));
		L.Add(FString::Printf(TEXT("段 : %s / %s"),
		                      Pv.Stage >= 1.0 ? *FString::Printf(TEXT("%d"), int32(Pv.Stage))
		                                      : TEXT("未定"),
		                      Pv.bAdopted ? TEXT("採用") : TEXT("候補")));
		L.Add(FString::Printf(TEXT("名前 : %s（期待 %s_ai）"),
		                      bNameOk ? TEXT("OK") : TEXT("NG"),
		                      Pv.bValid ? *Pv.Key : TEXT("?")));
		L.Add(FString::Printf(TEXT("バウンズ比 : 誤差 %.3f（0.05 以内が条件）"), RatioErr));
		L.Add(FString::Printf(TEXT("tris : 台帳 %d / 画面 %d（取込で x%.2f・判定には使わない）"),
		                      int32(Pv.Tris), UTris,
		                      Pv.Tris > 0.0 ? double(UTris) / Pv.Tris : 0.0));
		L.Add(FString::Printf(TEXT("verts: 台帳 %d / 画面 %d"), int32(Pv.Verts), UVerts));
		L.Add(FString::Printf(TEXT("画面のメッシュ : %s"), *P->ShownMeshName()));
		// 🔴 判定は **3 状態**。まだ着せていないものを「FAIL」と呼ばない
		//   （それは不一致ではなく「比べるものがまだ無い」= 未測定である / §3-D）。
		if (!Pv.bValid)
		{
			L.Add(TEXT("一致 : 未測定（出所台帳が無い）"));
		}
		else if (InspectApplied < 0 || InspectApplied != ShowIdx)
		{
			L.Add(FString::Printf(
				TEXT("一致 : 未測定（まだ着せていない。画面は %s のまま）"), *P->ShownMeshName()));
		}
		else
		{
			L.Add(bGeomOk ? FString(TEXT("一致 : OK  この glb のメッシュが出ている"))
			              : FString(TEXT("一致 : FAIL  別のメッシュを描いている")));
		}
		// 🔴 v185 §1: **比較中は B 体の出所も同じ枠に出す**（2 体ぶん）。
		//   どちらが A でどちらが B かを必ず書く（並べただけでは区別できない）。
		if (InspectCmpIdx >= 0)
		{
			AXGearPawn* B = InspectPartner.Get();
			const FString BF = XGearEvoCandFile(FMath::Clamp(InspectCmpIdx, 0, NReal - 1));
			const FXGearProv& BPv = XGearProvOf(BF);
			float BErr = -1.f; bool BName = false;
			const bool BOk = B ? B->ProvMatches(BPv, BErr, BName) : false;
			L.Add(TEXT("────── B（右の機体）──────"));
			L.Add(FString::Printf(TEXT("B 選択 : %s"), *BF));
			L.Add(FString::Printf(TEXT("B 原本 : %s"),
			                      BPv.Source.IsEmpty() ? TEXT("(不明)") : *BPv.Source));
			L.Add(FString::Printf(TEXT("B sha256 : %s"),
			                      BPv.SourceSha.IsEmpty() ? TEXT("(不明)") : *BPv.SourceSha.Left(32)));
			L.Add(FString::Printf(TEXT("B 段 : %s / %s"),
			                      BPv.Stage >= 1.0 ? *FString::Printf(TEXT("%d"), int32(BPv.Stage))
			                                       : TEXT("未定"),
			                      BPv.bAdopted ? TEXT("採用") : TEXT("候補")));
			L.Add(FString::Printf(TEXT("B 画面のメッシュ : %s"),
			                      B ? *B->ShownMeshName() : TEXT("(B 体が無い)")));
			L.Add(FString::Printf(TEXT("B 一致 : %s"),
			                      !BPv.bValid ? TEXT("未測定")
			                                  : (BOk ? TEXT("OK") : TEXT("FAIL 別のメッシュ"))));
		}
		for (int32 i = 0; i < L.Num(); ++i)
		{
			const bool bHot = (i == L.Num() - 1);
			FColor Col = FColor(190, 206, 228);
			if (bHot)
			{
				const bool bPending = (InspectApplied < 0 || InspectApplied != ShowIdx);
				Col = !Pv.bValid ? FColor(255, 200, 120)
				                 : (bPending ? FColor(230, 210, 150)
				                             : (bGeomOk ? FColor(150, 235, 170)
				                                        : FColor(255, 140, 140)));
			}
			float tw2 = 0.f, th2 = 0.f;
			GetTextSize(L[i], tw2, th2, FS);
			const float sc2 = FMath::Max(0.55f,
			                             FMath::Min(1.f, (PW - 26.f) / FMath::Max(1.f, tw2)));
			// 🔴 比較中は 2 列（左 = A / 右 = B）。下に細い帯なので縦に積まない。
			float LX2 = PX + 12.f;
			float LY2 = PY + 30.f + float(i) * (SH * 0.0335f);
			if (bCmp)
			{
				const int32 Half = (L.Num() + 1) / 2;
				const bool bRight = (i >= Half);
				LX2 = PX + 12.f + (bRight ? PW * 0.5f : 0.f);
				LY2 = PY + 26.f + float(bRight ? i - Half : i) * (SH * 0.0300f);
			}
			DrawText(L[i], FLinearColor(Col), LX2, LY2, FS, sc2);
		}
	}

	// ---- 挙動の再生（ターンテーブル / 前進 / 旋回）-------------------------------
	//   🔴 値は試合のものを使う（ここで別の速度を作らない）。
	// 🔴 v187: 角度固定が指定されていれば回さない（計測の変数を 1 つにする）
	extern float GXGearInspectFixYaw;
	if (GXGearInspectFixYaw >= 0.f) { InspectTurnDeg = GXGearInspectFixYaw; }
	else if (bInspectAutoTurn) { InspectTurnDeg = FMath::Fmod(InspectTurnDeg + 22.f * Dt, 360.f); }
	P->bSessionFrozen = (InspectMotion == 0);
	if (InspectMotion == 0)
	{
		P->SetActorRotation(FRotator(0.f, InspectTurnDeg, 0.f));
	}
	else
	{
		P->HndThrottle = (InspectMotion == 1) ? V134::IdleFwdK : 0.f;
		P->HndSteer = (InspectMotion == 2) ? 1.f : 0.f;
	}

	// 🔴 v187 §3 リグ: 段の割当を 1 回だけ実行（人のボタンと**同じ関数**を通る）。
	//   「構造で一方向」と書くだけにせず、実際に data/ が書き換わることを示すため。
	{
		extern int32 GXGearInspectAssign;
		extern bool XGearEvoAssignStage(const FString&, int32, FString&);
		static bool bAssignDone = false;
		if (GXGearInspectAssign > 0 && !bAssignDone && GXGearInspectAssign <= 3)
		{
			bAssignDone = true;
			const FString F3 = XGearEvoCandFile(FMath::Clamp(InspectSel, 0, NReal - 1));
			FString Why3;
			const bool bOk3 = XGearEvoAssignStage(F3, GXGearInspectAssign, Why3);
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVO-STAGE] リグ: %s を段%d へ → %s%s"),
			       *F3, GXGearInspectAssign, bOk3 ? TEXT("書き戻した") : TEXT("🔴 失敗: "),
			       bOk3 ? TEXT("") : *Why3);
		}
	}

	// 🔴 v185 §1 リグ: 比較 B を一度だけ立てる（人の「比較に出す」と**同じ関数**を通る）
	{
		extern int32 GXGearInspectCmp;
		static bool bCmpArmed = false;
		if (GXGearInspectCmp >= 0 && !bCmpArmed && GXGearInspectCmp < NReal)
		{
			bCmpArmed = true;
			InspectSetCompare(P, GXGearInspectCmp);
		}
	}

	// ---- 検証リグ: 一覧を順に選ぶ ------------------------------------------------
	//   🔴 **人のクリックと同じ `InspectPick` を通す**（リグ専用の別経路を作らない）。
	//      別経路で発火させると、測っているのは製品の導線ではなくなる（docs/39 §0a）。
	{
		extern float GXGearInspectTest;
		if (GXGearInspectTest > 0.f && GetWorld()->GetTimeSeconds() >= GXGearInspectTest)
		{
			InspectRigT += Dt;
			extern float GXGearInspectStep;
			if (InspectRigT >= FMath::Max(0.2f, GXGearInspectStep) && InspectRigStep < NReal)
			{
				InspectRigT = 0.f;
				InspectPick(P, InspectRigStep, TEXT("リグ"));
				++InspectRigStep;
			}
		}
	}

	// ---- census（1 秒に 1 行）----------------------------------------------------
	InspectLogT -= Dt;
	if (InspectLogT <= 0.f)
	{
		InspectLogT = 1.0f;
		const int32 ShowIdx = (InspectApplied >= 0) ? InspectApplied : InspectSel;
		const FXGearProv& Pv2 = XGearProvOf(XGearEvoCandFile(FMath::Clamp(ShowIdx, 0, NReal - 1)));
		int32 NImp = 0, NAdp = 0;
		for (int32 i = 0; i < NReal; ++i)
		{
			if (XGearEvoCandImported(i)) { ++NImp; }
			if (XGearEvoCandAdopted(i)) { ++NAdp; }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[INSPECT-BAR] 登録簿 **%d**（採用 %d / 取込済み %d）｜ 合成N=%d"
		            " ｜ 描いた枠 **%d**（%d列x%d行 %dページ・セル %.0fx%.0f）"
		            " ｜ 操作 %d 個 ｜ 選択 %d / 適用 %d ｜ 幕=%.0f 段=%d 挙動=%d 回転=%s"
		            " ｜ 出所 %s ｜ 比較 B=%d（実体 %d）｜ 🔴 枠と当たり判定は同じ矩形"),
		       NReal, NAdp, NImp, Synth, G.Count, G.Cols, G.Rows, G.Pages, G.CW, G.CH,
		       NCtl, InspectSel, InspectApplied,
		       XGearPracticeLightT(), P->EvoStage, InspectMotion,
		       bInspectAutoTurn ? TEXT("自動") : TEXT("手動"),
		       Pv2.bValid ? *Pv2.Key : TEXT("🔴 台帳に無い"),
		       InspectCmpIdx, InspectPartner.IsValid() ? 1 : 0);
	}
}

void AXGearHUD::DrawPracticeBar(AXGearPawn* P)
{
	using namespace XGearTuning;
	if (!P || !Canvas) { return; }
	const AXGearF1GameMode* GM = AXGearF1GameMode::Get(GetWorld());
	const AXGearShell* Sh = GM ? GM->Shell() : nullptr;
	if (!Sh || !Sh->IsPracticeLive())
	{
		P->PracticeHover = -1;
		PracticeFadeK = 0.f;   // 🔴 次の入室で**また漸増する**（v114 §3-S = 対照が一度も発火しない型）
		return;
	}
	// 🔴 v195 §1: **門の後ろ**で描く。v165 からここより前にあり、確認部屋の窓のはずが
	//   **本試合でも左半分に描かれていた**（v195 実写 shot_00_t08 で名指し。v193 の census は
	//   DrawPracticeBar を「部屋のみ」と分類していたので取りこぼした = 類型 B の census 版）。
	DrawStageList();   // v165 §2: 過去ステージの一覧（確認部屋の窓で描く）

	const float SW = Canvas->SizeX, SH = Canvas->SizeY;
	UFont* FS = GEngine->GetSmallFont();
	UFont* FM = GEngine->GetMediumFont();

	// 🔴 v140: 部屋は**品目**登録簿から引く（種別 + 追加品目）。
	//   ストアは従来どおり種別だけを並べる = 登録簿が分かれた。
	extern int32 XGearPracVisibleN();
	extern int32 XGearPracVisibleKind(int32);
	// 🔴 v195 §3: 列に出すのは**見える品目**だけ（合格済みの確認専用は xgear.RoomButtons 0 で隠す）。
	//   登録簿の添字は動かさない: 列の添字（Slot）→ 登録簿の添字（Kind）を XGearPracVisibleKind で写す。
	const int32 NReal = XGearPracVisibleN();
	const int32 NHidden = XGearPracItemN() - NReal;
	const int32 Synth = XGearStoreSynthN();          // 合成件数（0 = 実件数）
	const int32 N = (Synth > 0) ? Synth : NReal;

	// 🔴 v126 §0: **画面左端の縦 1 列**（旧 = 中央下の横帯 = 自機を隠していた）。
	//   寸法はすべて画面比（固定 px を置かない = docs/64 §2）。
	const float BandW = SW * V123::PracBarWFrac;
	const float BandH = SH * V123::PracBarHFrac;
	const float BX = SW * V123::PracBarXFrac;
	const float BY = SH * V123::PracBarYFrac;
	// 🔴 v140: Focus に**今指している品目**を渡す（従来は -1 = 常に 1 ページ目）。
	//   件数が増えてページが割れると、2 ページ目の品目は**存在するのに押せない**
	//   （docs/56 類型B「在る ≠ 届く」）。生成器が registry 11 / 枠 9 で検出した。
	//   リグのホバーも人のホバーも同じ変数を通すので、どちらでもページが追う。
	const int32 Focus = (P->PracRigHover >= 0) ? P->PracRigHover
	                    : (P->PracticeHover >= 0 ? P->PracticeHover : -1);
	// ══════ 🔴 v169 §1（Ric 不合格）: **溢れたら右へミラー展開する** ══════
	//   v168 は 14 件を 2 ページに割ったが、Ric は「噴出ボタンが無い」と判断した。
	//   🔴 **ページ送りの存在が読めないなら、届いていないのと同じ。**
	//   → 列の高さに入る行数を先に出し、足りない分だけ**列を右へ増やす**。
	//     全品目が同時に見えるのでページという概念自体が消える。
	//   🔴 件数はべた書きしない。列数は N と行数から導く（増加耐性）。
	const float CellH = SH * V123::PracCellMinHFrac;
	const float CellW = SW * V123::PracCellMinWFrac;
	const int32 RowsFit = FMath::Max(1, FMath::FloorToInt(BandH / FMath::Max(1.f, CellH)));
	const int32 ColsNeed = FMath::Max(1, FMath::DivideAndRoundUp(N, RowsFit));
	const float BandW2 = CellW * float(ColsNeed);
	const FXGearGrid G = XGearLayoutGrid(N, BandW2, BandH, CellW, CellH, Focus);
	// ══════ 🔴 v196 §2 census (a): 列と STAGE 窓の**重なり**を矩形から出す ══════
	//   描画順は 窓 → 列（列が上）。当たり判定は列にしか無い。重なった領域のクリックは列が受ける。
	PracColBox.X = BX; PracColBox.Y = BY; PracColBox.W = BandW2; PracColBox.H = BandH;
	if (!bPracColLogged)
	{
		bPracColLogged = true;
		auto Ov = [](const FXGearUiBox& A, const FXGearUiBox& B)
		{
			const float IX = FMath::Max(0.f, FMath::Min(A.X + A.W, B.X + B.W) - FMath::Max(A.X, B.X));
			const float IY = FMath::Max(0.f, FMath::Min(A.Y + A.H, B.Y + B.H) - FMath::Max(A.Y, B.Y));
			return IX * IY;
		};
		if (NReal <= 0)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[PRAC-COL] 列なし（xgear.RoomButtons 2 = 陰性対照 / 見える品目 0）"
			            " ｜ STAGE 窓 %.0f,%.0f,%.0f,%.0f は列と重ならない"),
			       StageWinBox.X, StageWinBox.Y, StageWinBox.W, StageWinBox.H);
		}
		else
		{
			const float WinA = FMath::Max(1.f, StageWinBox.W * StageWinBox.H);
			const float ColA = FMath::Max(1.f, PracColBox.W * PracColBox.H);
			const float OvW = Ov(PracColBox, StageWinBox);
			FString CL;
			for (const FXGearUiBox& B : StageCellBoxes)
			{
				CL += FString::Printf(TEXT(" %s=%.0f%%"), *B.Tag,
				                      100.f * Ov(PracColBox, B) / FMath::Max(1.f, B.W * B.H));
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[PRAC-COL] 矩形（v196 census）: 列 %.0f,%.0f,%.0f,%.0f（%d 列 x %d 行・見える品目 %d）"
			            " ｜ STAGE 窓 %.0f,%.0f,%.0f,%.0f との重なり **%.0f%%（窓の面積比）/ %.0f%%（列の面積比）**"
			            " ｜ セルごと（列に隠れる面積比）:%s ｜ 描画順 窓→列（列が上）/ 当たり判定は列のみ"),
			       PracColBox.X, PracColBox.Y, PracColBox.W, PracColBox.H, G.Cols, G.Rows, NReal,
			       StageWinBox.X, StageWinBox.Y, StageWinBox.W, StageWinBox.H,
			       100.f * OvW / WinA, 100.f * OvW / ColA, *CL);
		}
	}

	// 🔴 v123: 帯の出現は**漸増**させる（docs/65 §3.1 ポップ検査）。
	//   入室の 1 フレームで全部出ると「出た」ではなく「割り込んだ」に見える。
	//   対照（xgear.VisCtl 2）では遷移を切り、**ポップとして検出されること**を示す。
	PracticeFadeK = (XGearVis::Ctl() == 2)
	                ? 1.f
	                : FMath::Clamp(PracticeFadeK + GetWorld()->GetDeltaSeconds()
	                               / V115::StoreFadeSec, 0.f, 1.f);
	XGearVis::Note(TEXT("prac:bar"), PracticeFadeK, PracticeFadeK, BX, BY, BandW, BandH,
	               FColor(14, 20, 32));
	//   （帯の下地は 1 列ぶんのまま。セルは下で ColsNeed 列に広がる）

	float TWh = 0.f, THh = 0.f;
	// 縦列なので見出しは 2 行に割る（横幅が狭い = 1 行だと列からはみ出す）
	const FString Head = TEXT("PRACTICE");
	const FString Head2 = TEXT("クリックで即発動 / Esc で戻る");
	GetTextSize(Head, TWh, THh, FM);
	DrawText(Head, FLinearColor(FColor(150, 215, 255)), BX, BY - THh * 2.f - SH * 0.010f, FM);
	float TW0 = 0.f, TH0 = 0.f;
	GetTextSize(Head2, TW0, TH0, FS);
	DrawText(Head2, FLinearColor(FColor(120, 160, 200)), BX, BY - TH0 - SH * 0.006f, FS);

	float MsX = -1.f, MsY = -1.f;
	bool bMouse = false;
	if (APlayerController* MPC = Cast<APlayerController>(P->GetController()))
	{
		bMouse = P->GetAimScreenPos(MPC, MsX, MsY);
		if (GXGearStoreHoverX > 0.f && GXGearStoreHoverY > 0.f)
		{
			MsX = SW * GXGearStoreHoverX; MsY = SH * GXGearStoreHoverY; bMouse = true;
		}
	}
	P->PracticeHover = -1;
	// 🔴 v196 §2 census: 指の位置（HUD が当たり判定に使った同じ座標）を pawn へ渡す
	P->PracMouseX = MsX; P->PracMouseY = MsY; P->bPracMouse = bMouse;

	// 🔴 v196: 見える品目 0（陰性対照 RoomButtons 2）のときは列を描かない（Idx % 0 を踏まない）
	for (int32 s = 0; s < ((NReal > 0) ? G.Count : 0); ++s)
	{
		const int32 Idx = G.First + s;
		const int32 Kind = XGearPracVisibleKind(Idx % NReal);   // 合成時は実データを巻く
		float CX = 0.f, CY = 0.f;
		G.Cell(s, BX, BY, CX, CY);
		const float Pad = FMath::Min(G.CW, G.CH) * V113::StCellPad;
		const float IW = G.CW - Pad * 2.f, IH = G.CH - Pad * 2.f;

		// 🔴 当たり判定は**この矩形そのもの**（描く側と押す側を分けない）
		// 🔴 ホバーは**マウス** or **検証リグの指**。どちらも同じ見た目になること
		//   （リグ専用の別経路を作ると、測っているのは製品の見えではなくなる）。
		const bool bHov = (bMouse && MsX >= CX && MsX <= CX + G.CW
		                   && MsY >= CY && MsY <= CY + G.CH)
		                  || (P->PracRigHover == Kind);
		if (bHov) { P->PracticeHover = Kind; }
		// 🔴 反応検査（docs/65 §3.3）: ホバーで**見た目が変わる**ことを標本に残す。
		//   Alpha にホバー差を入れるので、触れば必ず動く = 無反応なら検出される。
		if (s == 0)
		{
			XGearVis::Note(TEXT("prac:cell0"), bHov ? 1.0f : 0.62f, bHov ? 1.0f : 0.0f,
			               CX, CY, G.CW, G.CH, FColor(14, 20, 32));
		}

		DrawRect(FLinearColor(FColor(14, 20, 32, bHov ? 230 : 180)), CX + Pad, CY + Pad, IW, IH);
		DrawFrameLine(CX + Pad, CY + Pad, IW, IH,
		              bHov ? FColor(235, 245, 255) : CyanC(), bHov ? 1.f : 0.35f);
		// 🔴 v126: 横長のセルになったので **左にアイコン・右に名前**（上下に積まない）。
		//   名前が入り切らないときだけ中央のアイコンへ退く（件数が増えてセルが
		//   痩せても「何のボタンか」が消えないようにする = 増加耐性の一部）。
		const float GRad = FMath::Min(IW * 0.30f, IH * 0.42f);
		float TW2 = 0.f, TH2 = 0.f;
		const FString Nm = XGearPracItemName(Kind);
		GetTextSize(Nm, TW2, TH2, FS);
		const float GCx = CX + Pad + GRad + IW * 0.04f;
		// ══════ 🔴 v178 §2: **ラベルを落とさない**（Ric 不合格 = 空白に見えた）══════
		//   v173 は「ラベルで出ています」と報告したが、ログの文字列を見て書いたもので
		//   画素を見ていなかった（§5.31）。実際の仕掛けはここ:
		//   入り切らないときは**文字を描かずアイコンだけ**にしていた。
		//   候補のラベル（`候補 leviathan2-2.glb(段2)`）は幅を超えるので、
		//   **生成されてはいたが 1 画素も描かれていなかった**。
		//   🔴 押せること（当たり判定）と、何のボタンか読めること（画素）は別。
		//   → 落とさず、入る大きさまで縮める。縮小の下限も置く（読めなくなる前に止める）。
		const float AvailW = IW - (GRad * 2.f + IW * 0.10f);
		const float RawScale = (TW2 > 1.f) ? FMath::Min(1.f, AvailW / TW2) : 1.f;
		const float Scale = FMath::Max(RawScale, V178::LabelScaleFloor);
		DrawVerbGlyph(32 + Kind, GCx, CY + Pad + IH * 0.5f, GRad,
		              bHov ? FColor(235, 245, 255) : FColor(206, 220, 242), 1.f);
		const float LX = GCx + GRad + IW * 0.05f;
		const float LY = CY + Pad + IH * 0.5f - TH2 * Scale * 0.5f;
		extern int32 GXGearPracLabel;
		const bool bDrawLabel = (GXGearPracLabel != 0);   // 0 = 画素検査の陰性対照
		if (bDrawLabel)
		{
			DrawText(Nm, FLinearColor(bHov ? FColor(255, 240, 190) : FColor(170, 184, 208)),
			         LX, LY, FS, Scale);
		}
		// 🔴 画素で確かめるための矩形を控える（Python 側が PNG のこの矩形を測る）。
		//   「描いたつもり」ではなく「この矩形に墨があるか」で合否を出す。
		//   🔴 矩形を控えたことと**文字を出したこと**を分けて渡す（控えただけで ✅ にしない）。
		extern void XGearPracLabelNote(int32, const FString&, float, float, float, float, float, bool);
		XGearPracLabelNote(Kind, Nm, LX, LY, TW2 * Scale, TH2 * Scale, Scale, bDrawLabel);
	}

	// 🔴 発動中の状態（docs/66 §4「残り時間・対象・終了が読める」）
	const FString St = P->PracticeStatusLine();
	{
		if (!St.IsEmpty())
		{
			float TW3 = 0.f, TH3 = 0.f;
			GetTextSize(St, TW3, TH3, FM);
			// 🔴 v126: 列が左へ移ったので、状態行は**上部中央の固定位置**へ。
			//   列の真上に置くと左へ寄りすぎて長文が画面外へ出る。
			DrawText(St, FLinearColor(FColor(255, 235, 170)),
			         (SW - TW3) * 0.5f, SH * V123::PracStatusYFrac, FM);
		}
	}

	// 🔴 静止検査（docs/65 §3.2）: 状態行は**発動中に毎フレーム変わる**（残り時間）。
	//   一度も変わらない = 止まった計器なので、長さを連続量として標本に出す。
	XGearVis::Note(TEXT("prac:status"), St.IsEmpty() ? 0.f : 1.f, float(St.Len()),
	               0.f, BY - THh - SH * 0.040f, SW, SH * 0.04f, FColor(255, 235, 170));

	// 🔴 3 段の census（実装 = registry / 表示 = 枠 / 操作 = 配線）を 1 行で出す
	PracticeLogT -= GetWorld()->GetDeltaSeconds();
	if (PracticeLogT <= 0.f)
	{
		PracticeLogT = 1.0f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRACTICE-BAR] 種別 registry **%d**（隠し %d） / 合成N=%d / 描いた枠 **%d**"
		            " ｜ %d列x%d行 %dページ(セル %.0fx%.0f) ｜ ホバー %d ｜ **発火のべ %d 回**"
		            " ｜ 🔴 枠と当たり判定は**同じ矩形**（docs/56 §3-Q）"
		            " ｜ 状態行「%s」"),
		       NReal, NHidden, Synth, (NReal > 0) ? G.Count : 0, G.Cols, G.Rows, G.Pages, G.CW, G.CH,
		       P->PracticeHover,
		       P->PracticeFired,
		       St.IsEmpty() ? TEXT("（発動中なし）") : *St);
		// 🔴 v178 §2: ラベルの census（描画が 1 周した**後**に数える）。
		//   probe の第 2 条件 = 「何のボタンか読める」。件数と矩形を出し、画素は Python が測る。
		extern void XGearPracAuditLabels();
		XGearPracAuditLabels();
	}
}

void AXGearHUD::DrawStore(AXGearPawn* P)
{
	using namespace XGearTuning;
	if (!P || !P->bStoreOpen || !Canvas) { bStorePrevOpen = false; return; }
	// 🔴 v113 / docs/65 §1.3・§2.2 = ストアの作り直し（Ric 実走の 3 件を先に名指しする）:
	//   ① **左列の文字の重なり** — 7 行 × `StoreRowHFrac2 0.088` を `StoreTopFrac2 0.235` から
	//      並べると下端が **0.835** になり、ALL KEYS の見出し（**0.760**）と区切り線（0.786）を
	//      踏んでいた。6 行で逆算した値に 7 段目を足した時点で溢れていた（v106 の波及）。
	//   ② **右列の画像の潰れ** — 枠が `ColW*0.24 × GRowH*0.78`（比 ≈ **2.4**）で、
	//      原画 1024² = 比 1.00 を**枠に合わせて引き伸ばしていた**（アスペクト比を見ていない）。
	//   ③ **8 件で限界の機体列** — `GRowH *= 7/N` と**行を潰すだけ**だったので、
	//      N=16 で 1 行 ≈ 28px、N=32 で ≈ 14px になり文字が確実に重なる。
	//
	//   処置 = 構成を docs/65 §2.2（CoD の情報設計のみ参照・意匠は複製しない）へ:
	//     **上段** 装備中の並びを横一列（アイコン + コスト / 左 → 右へ段が上がることが矢印で読める）
	//     **中央** 選択中を大きく（名 / コスト / 一行の効果 / 発射キー）
	//     **右**   機体（グリッド・**アスペクト比を保つ**）
	//     **下段** 選べるもの全てをタイルで（装備中に ● の印）
	//   増加耐性（§1.2）= 寸法は件数で割り、入り切らなければページを増やす。
	//   検査は**合成データ**（`xgear.StoreSynthN 16 / 32`）で行う。
	const float SW = Canvas->SizeX, SH = Canvas->SizeY;
	UFont* FS = GEngine->GetSmallFont();
	UFont* FM = GEngine->GetMediumFont();
	StoreBoxes.Reset();

	// (f) 背景を落とす（試合は進行中なので真っ黒にはしない）
	// 🔴 v115 §1（docs/59 **V-c** の処置）: v114 の対照で使った 0.25s のフェードを**既定**にする。
	//   v114 の棚卸しで `store:root` は「**B を押すと 1 フレームで全画面が暗転**」= ポップだった
	//   （docs/65 §3.1「要素が遷移なしで現れ、消える」の典型）。
	//   🔴 対照（`xgear.VisProbeCtl`）側は**逆向き**に意味を変える:
	//     1 = フェードあり（既定と同じ）/ **2 = フェードを切る**（= ポップ検出器の**陽性**対照）。
	//     これで「遷移を切れば ポップ が検出されること」を**是正後も**示し続けられる。
	//   ⚠ v114 の初回実装は `StoreFadeK` を **0 へ戻し忘れ**ており、対照が空振りしていた。
	//     **対照が発火しないことを実測で確かめた**ので気づけた — docs/56 §3-S の実演。
	if (!bStorePrevOpen) { StoreFadeK = 0.f; }
	bStorePrevOpen = true;
	StoreFadeK = (XGearVis::Ctl() == 2)
	             ? 1.f   // 対照（陽性）= 遷移を切る → ポップとして検出されること
	             : FMath::Clamp(StoreFadeK + GetWorld()->GetDeltaSeconds() / V115::StoreFadeSec,
	                            0.f, 1.f);
	const float DimA = V92::StoreDimA2 * StoreFadeK;
	DrawRect(FLinearColor(0.008f, 0.012f, 0.020f, DimA), 0.f, 0.f, SW, SH);
	XGearVis::Note(TEXT("store:root"), DimA, StoreFadeK, 0.f, 0.f, SW, SH,
	               FColor(2, 3, 5));

	const float MX = SW * V90::StoreMarginXFrac;
	const float AllW = SW - MX * 2.f;
	const float PaneGap = AllW * V113::StPaneGap;
	const float LeftW = (AllW - PaneGap) * V113::StLeftFrac;
	const float RightW = (AllW - PaneGap) - LeftW;
	const float XL = MX, XR = MX + LeftW + PaneGap;

	// 🔴 文字は**測ってから**描く。記録もここで一括して行う（漏れを作らない）。
	auto TX = [&](const FString& S, const FColor& C, float X, float Y, UFont* F, const TCHAR* Tag)
	{
		if (S.IsEmpty()) { return; }
		float TW = 0.f, TH = 0.f;
		GetTextSize(S, TW, TH, F);
		DrawText(S, FLinearColor(C), X, Y, F);
		StoreBoxes.Add({ X, Y, TW, TH, FString(Tag) });
	};
	// 入らなければ詰める（入らない語を**そのまま描いて重ねる**ことをしない）
	auto Fit = [&](const FString& S, float MaxW, UFont* F) -> FString
	{
		float TW = 0.f, TH = 0.f;
		GetTextSize(S, TW, TH, F);
		if (TW <= MaxW) { return S; }
		FString Out = S;
		while (Out.Len() > 1)
		{
			Out = Out.Left(Out.Len() - 1);
			const FString Try = Out + TEXT("…");
			GetTextSize(Try, TW, TH, F);
			if (TW <= MaxW) { return Try; }
		}
		return FString();
	};
	auto Head = [&](float X, float W, float BandTop, const TCHAR* S)
	{
		TX(Fit(FString(S), W, FS), FColor(255, 215, 120), X, BandTop - SH * V113::StHeadUp, FS, S);
		DrawLine(X, BandTop - SH * 0.009f, X + W, BandTop - SH * 0.009f,
		         FLinearColor(CyanC(110)), 1.f);
	};
	// コストの**中立ピル**（買える / 買えないで色を変えない = 赤を散らさない / v92 (a)）
	auto Pill = [&](float X, float Y, float W, float H, const FString& S, float A, const TCHAR* Tag)
	{
		DrawRect(FLinearColor(FColor(38, 48, 66, (uint8)(220 * A))), X, Y, W, H);
		DrawFrameLine(X, Y, W, H, FColor(120, 140, 172), 0.55f * A);
		float TW = 0.f, TH = 0.f;
		GetTextSize(S, TW, TH, FS);
		// 🔴 v113 で判明した**既存の欠陥**: `(uint8)(224*1.0+40)` = 264 が 8 へ**あふれて**いて、
		//   A=1.0（= 買える）のときピルの文字が **(250, 8, 29) = 赤**になっていた。
		//   v92 (a)「コストは中立ピル / 赤は 1 箇所に集約」が**実装で裏切られていた**
		//   （暗い行 A=0.42 ではあふれないので、実写でも気づきにくい）。→ clamp する。
		const uint8 CR = (uint8)FMath::Clamp(210.f * A + 40.f, 0.f, 255.f);
		const uint8 CG = (uint8)FMath::Clamp(224.f * A + 40.f, 0.f, 255.f);
		const uint8 CB = (uint8)FMath::Clamp(245.f * A + 40.f, 0.f, 255.f);
		TX(S, FColor(CR, CG, CB), X + W * 0.5f - TW * 0.5f, Y + H * 0.5f - TH * 0.5f, FS, Tag);
	};

	// ── 見出し（HP パネルの下 / 「試合は進行中」は (f) の例外で明るいまま）─────
	TX(TEXT("STORE"), FColor(255, 235, 170), MX, SH * V92::StoreHeadY, FM, TEXT("見出し"));
	TX(TEXT("クリックでセット　/　↑↓ と Enter でも可　/　B 閉じる"), FColor(170, 180, 205),
	   MX + SW * 0.060f, SH * (V92::StoreHeadY + 0.006f), FS, TEXT("操作ヒント"));
	{
		// 🔴 v113: 右端に置くと**レーダー**（右上・DrawStore の後に重ねて描かれる）に
		//   踏まれていた（初回実写で確認）。画面中央へ移す = 左のヒント（〜0.33）と
		//   レーダー（0.79〜）のどちらにも当たらない帯。
		const FString Live = TEXT("🔴 試合は進行中 — 時間は止まりません");
		float TW = 0.f, TH = 0.f;
		GetTextSize(Live, TW, TH, FM);
		// 陰性対照が立っているときだけ旧位置（右端）へ戻す
		const float LX = (GXGearStoreLapProbe != 0) ? (SW - MX - TW - 8.f)
		                                            : (SW * 0.5f - TW * 0.5f);
		DrawRect(FLinearColor(FColor(90, 20, 24, 210)), LX - 8.f,
		         SH * (V92::StoreHeadY - 0.004f), TW + 16.f, TH + 8.f);
		TX(Live, FColor(255, 210, 200), LX, SH * V92::StoreHeadY, FM, TEXT("進行中"));
	}

	// マウスのホバー（HUD が矩形の唯一の真実を持つ = v91）
	float MsX = -1.f, MsY = -1.f;
	bool bMouse = false;
	if (APlayerController* MPC = Cast<APlayerController>(P->GetController()))
	{
		bMouse = P->GetAimScreenPos(MPC, MsX, MsY);
	}
	if (GXGearStoreHoverX > 0.f && GXGearStoreHoverY > 0.f)
	{
		MsX = SW * GXGearStoreHoverX; MsY = SH * GXGearStoreHoverY; bMouse = true;
	}
	// 🔴 v116 の真因: HERO は上段・下段より**先に**描かれる。
	//   ホバーはこの行で -1 に戻されるので、HERO が読む時点では**必ず -1** だった
	//   （= 主役が常に「セット中のもの」になり、指しても変わらなかった）。
	//   → **前フレームの値を取っておいて HERO に渡す**（1 フレーム遅れは目に見えない）。
	//     当たり判定は描画の中で行う設計なので、順序を変えるより素直で安全。
	const int32 PrevHoverKs = P->StoreHoverKs;
	const int32 PrevHoverGear = P->StoreHoverGear;
	const int32 PrevHoverPool = P->StoreHoverPool;
	P->StoreHoverKs = -1;
	P->StoreHoverGear = -1;
	P->StoreHoverPool = -1;

	// 🔴 v116: ポートレートの**原寸**は `GetImportedSize()` から取る。
	//   初版は `FMath::Max(1.f, Tex->GetSurfaceWidth())` を使っていたが、
	//   これは **0 を 1 に化かす**ため、原寸が取れない瞬間に **比 1.000（正方形）**になり、
	//   その比で描けば「原寸の比 == 描画の比」が**構造的に必ず成立**する。
	//   = S-3「画像が潰れていない」が**空振りの合格**を出していた（docs/56 §3-D）。
	//   実測: GEAR_08（原本 1536x1024）が **346x346 / 比 1.000** で描かれていた。
	auto SrcSizeOf = [](UTexture2D* Tx, float& OutW, float& OutH) -> bool
	{
		if (!Tx) { return false; }
		const FIntPoint S = Tx->GetImportedSize();
		if (S.X > 0 && S.Y > 0) { OutW = float(S.X); OutH = float(S.Y); return true; }
		const float W2 = Tx->GetSurfaceWidth(), H2 = Tx->GetSurfaceHeight();
		if (W2 > 0.f && H2 > 0.f) { OutW = W2; OutH = H2; return true; }
		return false;   // 🔴 ここで 1 に化かさない。呼び側が「判定不能」を報告する
	};

	// 🔴 v116: ポートレートの読み口を **1 本**にする（HERO と下段タイルで同じ規約）。
	//   二重に書くと片方だけ古くなる（docs/56 §3-M）。
	auto LoadHeroTex = [](const FString& ImgKey) -> UTexture2D*
	{
		if (ImgKey.IsEmpty()) { return nullptr; }
		UTexture2D* T2 = LoadObject<UTexture2D>(nullptr,
			*FString::Printf(TEXT("/Game/XGear/UI/GearSelect/T_%s_portrait.T_%s_portrait"),
			                 *ImgKey, *ImgKey));
		if (!T2)
		{
			T2 = LoadObject<UTexture2D>(nullptr,
				*FString::Printf(TEXT("/Game/XGear/UI/GearSelect/T_%s.T_%s"), *ImgKey, *ImgKey));
		}
		return T2;
	};

	// 🔴 件数は registry（= 唯一の真実）。合成検査のときだけ N を差し替える。
	const int32 NTierReal = V77::TierN;
	const int32 NKindReal = XGearKsKindNEff();
	const int32 NGearReal = FMath::Max(1, XGearProfiles::Num());
	const int32 Synth = XGearStoreSynthN();
	const int32 NTier = (Synth > 0) ? Synth : NTierReal;
	const int32 NKind = (Synth > 0) ? Synth : NKindReal;
	const int32 NGear = (Synth > 0) ? Synth : NGearReal;

	auto PageTag = [&](const FXGearGrid& G, float X, float Y, float W, const TCHAR* Tag)
	{
		if (G.Pages <= 1) { return; }
		const FString S = FString::Printf(TEXT("◀ %d / %d ▶"), G.Page + 1, G.Pages);
		float TW = 0.f, TH = 0.f;
		GetTextSize(S, TW, TH, FS);
		const float TagY = Y - SH * V113::StHeadUp;
		float RX = X + W - TW;
		// 🔴 右上の予約域（レーダー）に入るなら左へ逃がす。
		//   推測で避けるのではなく、[STORE-HUDLAP] が検出した位置に合わせて予約してある。
		if (TagY < SH * V113::StSafeTopFrac)
		{
			RX = FMath::Min(RX, SW * V113::StSafeRightFrac - TW);
		}
		TX(S, FColor(150, 215, 255), RX, TagY, FS, Tag);
	};

	// ══ 上段: 装備中の並び（横一列 / 左 → 右へ段が上がる）══════════════
	//   🔴 v116: **主役を支える配置へ**。帯を薄くし、画面の縦を HERO に明け渡す。
	const float RowY = SH * V116::StRowTop, RowH = SH * V116::StRowH;
	Head(XL, AllW, RowY, TEXT("LOADOUT — 装備中の並び（左 → 右へ段が上がる）"));
	const FXGearGrid GR = XGearLayoutGrid(NTier, AllW, RowH, SW * V113::StRowMinCW, RowH,
	                                      P->KsTierSel);
	PageTag(GR, XL, RowY, AllW, TEXT("上段ページ"));
	for (int32 s = 0; s < GR.Count; ++s)
	{
		const int32 Idx = GR.First + s;
		const int32 Tr = Idx % NTierReal;                     // 合成時は実データを巻く
		const int32 Kind = FMath::Clamp(P->KsTierKind[Tr], 0, XGearKsKindNEff() - 1);
		float CX = 0.f, CY = 0.f;
		GR.Cell(s, XL, RowY, CX, CY);
		const float Pad = FMath::Min(GR.CW, GR.CH) * V113::StCellPad;
		const float IW = GR.CW - Pad * 2.f, IH = GR.CH - Pad * 2.f;
		if (bMouse && MsX >= CX && MsX <= CX + GR.CW && MsY >= CY && MsY <= CY + GR.CH)
		{
			P->StoreHoverKs = Tr;
			P->StoreFocusGear = 0;      // 🔴 v116: 指したものが主役になる
		}
		const bool bHov = (P->StoreHoverKs == Tr);
		const bool bSet = (P->KsTierSel == Tr);
		const float Cost = P->KsTierCostEff(Tr);
		const float A = (P->KsPtCur >= Cost) ? 1.f : 0.42f;
		if (bHov)       { DrawRect(FLinearColor(FColor(235, 245, 255, 26)), CX + Pad, CY + Pad, IW, IH); }
		else if (bSet)  { DrawRect(FLinearColor(FColor(V89::ColSelR, V89::ColSelG, V89::ColSelB, 44)),
		                           CX + Pad, CY + Pad, IW, IH); }
		DrawFrameLine(CX + Pad, CY + Pad, IW, IH,
		              bHov ? FColor(235, 245, 255)
		                   : (bSet ? FColor(V89::ColSelR, V89::ColSelG, V89::ColSelB) : CyanC()),
		              bHov ? 1.f : (bSet ? 0.90f : 0.22f));
		// アイコン（手続き描画 = 新規アセットに依存しない / docs/64 §3）
		const float GR_ = FMath::Min(IW, IH) * 0.30f;
		DrawVerbGlyph(32 + Kind, CX + Pad + IW * 0.5f, CY + Pad + IH * 0.38f, GR_,
		              bSet ? FColor(V89::ColSelR, V89::ColSelG, V89::ColSelB)
		                   : FColor((uint8)(210 * A), (uint8)(226 * A), (uint8)(248 * A)), 1.f);
		// コスト（セルの下側）
		Pill(CX + Pad + IW * 0.16f, CY + Pad + IH * 0.72f, IW * 0.68f, IH * 0.24f,
		     FString::Printf(TEXT("%.0f pt"), Cost), A, TEXT("上段コスト"));
		// 段番号（左上の隅・小さく）
		TX(FString::Printf(TEXT("%d"), Idx + 1), FColor(128, 146, 176),
		   CX + Pad + IW * 0.06f, CY + Pad + IH * 0.02f, FS, TEXT("段番号"));
	}
	// 🔴「左 → 右へ段が上がる」を矢印で読ませる（帯の下端に沿う 1 本 + 昇る目盛）
	{
		const float AY = RowY + RowH - 1.f;
		DrawLine(XL, AY, XL + AllW, AY, FLinearColor(CyanC(90)), 1.f);
		DrawLine(XL + AllW, AY, XL + AllW - RowH * 0.16f, AY - RowH * 0.10f,
		         FLinearColor(CyanC(140)), 1.6f);
		DrawLine(XL + AllW, AY, XL + AllW - RowH * 0.16f, AY + RowH * 0.10f,
		         FLinearColor(CyanC(140)), 1.6f);
		for (int32 s = 0; s < GR.Count; ++s)
		{
			const float K = (GR.Count > 1) ? float(s) / float(GR.Count - 1) : 1.f;
			const float TXx = XL + GR.CW * (float(s % GR.Cols) + 0.5f);
			DrawLine(TXx, AY, TXx, AY - RowH * (0.04f + 0.10f * K), FLinearColor(CyanC(110)), 1.f);
		}
	}

	// ══ 🔴 v116 / docs/65 §2.2: HERO — 選択中を**画面の主役**にする ═══════
	//   v114 [Q]1 で名指しした「CoD との最大の差」の処置。
	//   v113 の中央は**アイコン + 文字だけ**で、列幅の 1/3 しか占めていなかった。
	//   参照（`assets/reference/ui/cod_killstreak.jpg`）では**選択中の大きな絵が画面の右半分**
	//   を占め、名前・コスト・効果は**その左に小さく**置かれている。
	//   🔴 参照したのは**配置と比率だけ**（意匠は複製しない = docs/64 §2）。
	//
	//   🔴 **主役は「今指しているもの」**。キルストリークと機体のどちらを指しても
	//   同じ舞台に乗る（= 画面に主役が 2 つ並ばない）。
	const float LeftW2 = AllW * V116::StLeftFrac2;
	const float VisX = XL + LeftW2 + AllW * V116::StHeroGap;
	const float VisW = AllW - LeftW2 - AllW * V116::StHeroGap;
	const float HeroY = SH * V116::StHeroTop, HeroH = SH * V116::StHeroH;
	const float InfoY = SH * V116::StInfoTop, InfoH = SH * V116::StInfoH;
	// 🔴 v162 §3: 機体列を出さない間は機体が主役になることもない
	const bool bHeroGear = (GXGearInMatchGearSelect != 0) && (P->StoreFocusGear != 0);
	// 🔴 v116: **主役は「今指しているもの」**。指していなければ「今セットしているもの」。
	//   初版は常に PendingProfileIdx / KsTierSel を描いており、
	//   **タイルを指しても主役が変わらなかった**（指す意味が無い = 操作と表示が繋がっていない）。
	const int32 HeroGearIdx = (PrevHoverGear >= 0)
	                          ? FMath::Clamp(PrevHoverGear, 0, NGearReal - 1)
	                          : FMath::Clamp(P->PendingProfileIdx, 0, NGearReal - 1);
	const int32 HeroTier = (PrevHoverKs >= 0)
	                       ? FMath::Clamp(PrevHoverKs, 0, NTierReal - 1)
	                       : FMath::Clamp(P->KsTierSel, 0, NTierReal - 1);
	// 下段タイル（中身）を指しているときは、その中身が載っている段を主役にする
	int32 HeroKind = FMath::Clamp(P->KsTierKind[HeroTier], 0, XGearKsKindNEff() - 1);
	if (PrevHoverPool >= 0 && PrevHoverPool < XGearKsKindNEff())
	{
		HeroKind = PrevHoverPool;
	}
	Head(VisX, VisW, HeroY, bHeroGear ? TEXT("SELECTED — 機体（次のリスポーンから反映）")
	                                  : TEXT("SELECTED — キルストリーク（G で発射）"));
	{
		DrawRect(FLinearColor(FColor(12, 17, 28, 205)), VisX, HeroY, VisW, HeroH);
		DrawFrameLine(VisX, HeroY, VisW, HeroH,
		              FColor(V89::ColSelR, V89::ColSelG, V89::ColSelB), 0.55f);

		// ── 右: 大きなビジュアル（主役）──────────────────────────
		//   機体 = ポートレートを**アスペクト比を保って**最大化
		//   キルストリーク = 手続きグリフを大きく（新規アセットに依存しない）
		// 🔴 v116 第2版: **帯の全面が絵**（説明は左の列へ出した）。
		const float VPad = FMath::Min(VisW, HeroH) * 0.045f;
		const float BoxX = VisX + VPad, BoxY = HeroY + VPad;
		const float BoxW = VisW - VPad * 2.f, BoxH = HeroH - VPad * 2.f;
		if (bHeroGear)
		{
			const XGearProfiles::FProfile& Pr = XGearProfiles::Get(HeroGearIdx);
			UTexture2D* Tex = LoadHeroTex(Pr.Image);
			float SrcW = 0.f, SrcH = 0.f;
			const bool bSrcOK = SrcSizeOf(Tex, SrcW, SrcH);
			if (Tex && bSrcOK)
			{
				const float AR = SrcW / SrcH;
				float DW = BoxW, DH = BoxW / AR;
				if (DH > BoxH) { DH = BoxH; DW = BoxH * AR; }
				// 🔴 v118 §2 陽性対照: 枠いっぱいに伸ばす（比を壊す）
				if (GXGearStoreStretch != 0) { DW = BoxW; DH = BoxH; }
				const float DX = BoxX + (BoxW - DW) * 0.5f, DY = BoxY + (BoxH - DH) * 0.5f;
				DrawTexture(Tex, DX, DY, DW, DH, 0.f, 0.f, 1.f, 1.f);
				StoreBoxes.Add({ DX, DY, DW, DH, TEXT("HERO:機体画像") });
				HeroPortraitW = DW; HeroPortraitH = DH; HeroPortraitAR = AR;
				HeroSrcW = SrcW; HeroSrcH = SrcH; HeroKeyDbg = Pr.Image;
				HeroRectX = DX; HeroRectY = DY;
			}
			else
			{
				DrawRect(FLinearColor(FColor(16, 20, 30, 190)), BoxX, BoxY, BoxW, BoxH);
				float TW2 = 0.f, TH2 = 0.f;
				GetTextSize(TEXT("—"), TW2, TH2, FM);
				TX(TEXT("—"), FColor(96, 108, 130), BoxX + BoxW * 0.5f - TW2 * 0.5f,
				   BoxY + BoxH * 0.5f - TH2 * 0.5f, FM, TEXT("HERO:画像なし"));
				HeroPortraitW = HeroPortraitH = 0.f;
			}
		}
		else
		{
			// 🔴 グリフは**箱の短辺**から半径を取る = 画面比でそのまま大きくなる
			const float HR = FMath::Min(BoxW, BoxH) * V116::StHeroGlyphFrac;
			DrawVerbGlyph(32 + HeroKind, BoxX + BoxW * 0.5f, BoxY + BoxH * 0.5f, HR,
			              FColor(V89::ColSelR, V89::ColSelG, V89::ColSelB), 1.f);
			HeroGlyphR = HR;
			// 背後に薄い環（主役であることの台座。円盤ではなく**線の環** = docs/13 §25）
			DrawRing(BoxX + BoxW * 0.5f, BoxY + BoxH * 0.5f, HR * 1.35f,
			         FColor(V89::ColSelR, V89::ColSelG, V89::ColSelB), 0.22f, 56);
		}

		// ── 左の列: 名前・コスト・効果・発射キー（主役を説明する）──────────
		// 🔴 v116: **固定比で縦に並べるのをやめ、文字の実高を測って積む。**
		//   中フォントの実高は小フォントの倍以上あるため、枠に比で置くと
		//   **必ずどこかが重なる**（実測 20x12px → 下げ直しても 20x6px で消えなかった）。
		//   「少し下げて測り直す」は v92 で禁じた作法なので、**比を使わない構造**にする。
		//   以後、文言や font が変わっても重ならない。
		DrawRect(FLinearColor(FColor(12, 17, 28, 190)), XL, InfoY, LeftW2, InfoH);
		DrawFrameLine(XL, InfoY, LeftW2, InfoH, CyanC(), 0.30f);
		const float TXx = XL + LeftW2 * 0.055f;
		const float TW_ = LeftW2 * 0.89f;
		float Cur = InfoY + InfoH * 0.05f;
		auto RowT = [&](const FString& S2, UFont* F2, const FColor& C2, const TCHAR* Tag2,
		                float GapK)
		{
			if (S2.IsEmpty()) { return; }
			float TW2 = 0.f, TH2 = 0.f;
			GetTextSize(S2, TW2, TH2, F2);
			TX(Fit(S2, TW_, F2), C2, TXx, Cur, F2, Tag2);
			Cur += TH2 * (1.f + GapK);
		};
		float UnitW = 0.f, UnitH = 0.f;
		GetTextSize(TEXT("0"), UnitW, UnitH, FS);    // 小フォントの実高 = 積む単位
		if (bHeroGear)
		{
			const XGearProfiles::FProfile& Pr = XGearProfiles::Get(HeroGearIdx);
			RowT(Pr.Name, FM, FColor(255, 240, 190), TEXT("HERO:名"), 0.15f);
			RowT(Pr.Desc, FS, FColor(190, 202, 226), TEXT("HERO:効果"), 0.55f);
			const TCHAR* AxN[3] = { TEXT("速"), TEXT("網"), TEXT("射") };
			const int32 AxV[3] = { Pr.Speed, Pr.Net, Pr.Shot };
			const FColor AxC[3] = { FColor(120, 230, 255), FColor(130, 235, 190),
			                        FColor(255, 200, 120) };
			for (int32 ax = 0; ax < 3; ++ax)
			{
				TX(AxN[ax], FColor(150, 162, 184), TXx, Cur, FS, TEXT("HERO:軸名"));
				DrawBar(TXx + TW_ * 0.13f, Cur + UnitH * 0.20f, TW_ * 0.60f, UnitH * 0.58f,
				        AxV[ax] / 5.f, FColor(22, 28, 40), AxC[ax]);
				TX(FString::Printf(TEXT("%d"), AxV[ax]), FColor(210, 222, 242),
				   TXx + TW_ * 0.78f, Cur, FS, TEXT("HERO:軸値"));
				Cur += UnitH * 1.30f;
			}
			Cur += UnitH * 0.25f;
			RowT(TEXT("次のリスポーンから反映"), FS, FColor(140, 230, 255), TEXT("HERO:反映"), 0.25f);
		}
		else
		{
			const int32 Sel = HeroTier;
			const int32 Kind = HeroKind;
			const float Cost = P->KsTierCostEff(Sel);
			const bool bUsable = (P->KsPtCur >= Cost);
			RowT(FString(XGearKsTierName(Kind)), FM, FColor(255, 240, 190), TEXT("HERO:名"), 0.15f);
			Pill(TXx, Cur, TW_ * 0.34f, UnitH * 1.45f,
			     FString::Printf(TEXT("%.0f pt"), Cost), 1.f, TEXT("HERO:コスト"));
			Cur += UnitH * 1.85f;
			RowT(FString(XGearKsTierDesc(Kind)), FS, FColor(190, 202, 226), TEXT("HERO:効果"), 0.40f);
			RowT(FString::Printf(TEXT("段 %d / %d　｜　G キーで発射"), Sel + 1, NTierReal),
			     FS, FColor(140, 230, 255), TEXT("HERO:発射キー"), 0.55f);
			const float BY = Cur;
			const float BW = TW_ * 0.96f, BH = UnitH * 0.95f;
			DrawBar(TXx, BY, BW, BH, Cost > 0.f ? FMath::Clamp(P->KsPtCur / Cost, 0.f, 1.f) : 1.f,
			        FColor(20, 26, 38), FColor(120, 230, 255));
			Cur = BY + BH + UnitH * 0.25f;
			TX(FString::Printf(TEXT("%.0f / %.0f pt"), P->KsPtCur, Cost), FColor(225, 236, 252),
			   TXx, Cur, FS, TEXT("HERO:pt"));
			// 🔴 赤はここ 1 箇所だけ（v92 (a) 維持）
			if (!bUsable)
			{
				TX(FString::Printf(TEXT("あと %.0f pt"), Cost - P->KsPtCur), FColor(255, 110, 96),
				   TXx + TW_ * 0.55f, Cur, FS, TEXT("HERO:不足"));
			}
			else
			{
				TX(TEXT("使用可"), FColor(130, 235, 190), TXx + TW_ * 0.55f, Cur, FS,
				   TEXT("HERO:使用可"));
			}
			Cur += UnitH * 1.25f;
		}
		StoreInfoUsedH = Cur - InfoY;   // 🔴 枠に収まったかを census が鳴らす
	}

	// ══ 下段: 選べるもの全て（左 = キルストリーク / 右 = 機体）════════════
	//   🔴 v116: 機体列を**右の縦列から下段へ移した**（HERO に縦を明け渡すため）。
	//   どちらも増加耐性のあるグリッド + ページ（§1.2）。
	// 🔴 v116 第2版: タイル列も**左の 1 列へ縦に積む**（右は丸ごと主役の絵）。
	const float PoolY = SH * V116::StKsPoolTop, PoolH = SH * V116::StKsPoolH;
	const float KsPoolW = LeftW2;
	const float GearPoolX = XL;
	const float GearPoolW = LeftW2;

	Head(XL, KsPoolW, PoolY, TEXT("ALL KILLSTREAKS — 選べるもの全て（● = 装備中）"));
	const FXGearGrid GP = XGearLayoutGrid(NKind, KsPoolW, PoolH, SW * V116::StKsMinCW,
	                                      SH * V116::StKsMinCH, -1);
	PageTag(GP, XL, PoolY, KsPoolW, TEXT("下段ページ"));
	for (int32 s = 0; s < GP.Count; ++s)
	{
		const int32 Idx = GP.First + s;
		const int32 Kind = Idx % NKindReal;
		float CX = 0.f, CY = 0.f;
		GP.Cell(s, XL, PoolY, CX, CY);
		const float Pad = FMath::Min(GP.CW, GP.CH) * V113::StCellPad;
		const float IW = GP.CW - Pad * 2.f, IH = GP.CH - Pad * 2.f;
		if (bMouse && MsX >= CX && MsX <= CX + GP.CW && MsY >= CY && MsY <= CY + GP.CH)
		{
			P->StoreHoverPool = Kind;
			P->StoreFocusGear = 0;      // 指したものが主役
		}
		int32 OnTier = -1;
		for (int32 i = 0; i < NTierReal; ++i)
		{
			if (P->KsTierKind[i] == Kind) { OnTier = i; break; }
		}
		const bool bHov = (P->StoreHoverPool == Kind);
		const bool bSel = (OnTier >= 0 && P->KsTierSel == OnTier);
		const float Cost = float(V113::KsCostOf(Kind));
		if (bHov)      { DrawRect(FLinearColor(FColor(235, 245, 255, 26)), CX + Pad, CY + Pad, IW, IH); }
		else if (bSel) { DrawRect(FLinearColor(FColor(V89::ColSelR, V89::ColSelG, V89::ColSelB, 36)),
		                          CX + Pad, CY + Pad, IW, IH); }
		DrawFrameLine(CX + Pad, CY + Pad, IW, IH,
		              bHov ? FColor(235, 245, 255)
		                   : (bSel ? FColor(V89::ColSelR, V89::ColSelG, V89::ColSelB)
		                           : FColor(80, 94, 116)),
		              bHov ? 1.f : (bSel ? 0.88f : 0.22f));
		// 🔴 v117 §0: **名前を戻した**（V20 未判定のための保険 = ディレクター裁定）。
		//   🔴 比で縦に並べると必ず重なる（実測 21x3px）ので、**v116 §4e と同じ作法**で
		//   「文字の実高を測って積む」。1 行目 = 名前（全幅）/ 2 行目 = アイコン + コスト。
		const bool bName = (GP.CW >= SW * V113::StTextNameW);
		float NW = 0.f, NH = 0.f;
		GetTextSize(TEXT("0"), NW, NH, FS);
		float RowY2 = CY + Pad;
		if (bName)
		{
			const FString NameS = FString::Printf(TEXT("%s%s"), (OnTier >= 0) ? TEXT("● ") : TEXT(""),
			                                      XGearKsTierName(Kind));
			TX(Fit(NameS, IW, FS), (OnTier >= 0) ? FColor(255, 235, 180)
			                                     : FColor(150, 162, 184),
			   CX + Pad, RowY2, FS, TEXT("下段:名"));
			RowY2 += NH * 1.10f;
		}
		// 2 行目（名前が出ないときはセル中央）
		const float BandH = FMath::Max(NH, (CY + Pad + IH) - RowY2);
		const float GRad = FMath::Min(IW * 0.5f, BandH) * (bName ? 0.42f : 0.60f);
		DrawVerbGlyph(32 + Kind, CX + Pad + IW * 0.11f, RowY2 + BandH * 0.5f, GRad,
		              bSel ? FColor(V89::ColSelR, V89::ColSelG, V89::ColSelB)
		                   : FColor(206, 220, 242), 1.f);
		Pill(CX + Pad + IW * 0.26f, RowY2 + BandH * 0.5f - NH * 0.62f,
		     IW * 0.40f, NH * 1.24f,
		     FString::Printf(TEXT("%.0f pt"), Cost), 1.f, TEXT("下段コスト"));
	}

	// ── 左列の最下段: 機体のタイル ───────────────────────────
	const float GearPoolY = SH * V116::StGearPoolTop, GearPoolH = SH * V116::StGearPoolH;
	// 🔴 v162 §3: リスポーン時の機体選択を外す（機体は試合開始時に 1 回だけ）。
	//   件数を 0 にして列ごと描かない（レイアウト器は残す = 戻すときに形が崩れない）。
	const int32 NGearShown = (GXGearInMatchGearSelect != 0) ? NGear : 0;
	if (NGearShown > 0) { Head(GearPoolX, GearPoolW, GearPoolY, TEXT("GEAR — 機体")); }
	const FXGearGrid GG = XGearLayoutGrid(NGearShown, GearPoolW, GearPoolH, SW * V116::StGearMinCW2,
	                                      SH * V116::StPoolMinCH, P->PendingProfileIdx);
	PageTag(GG, GearPoolX, GearPoolY, GearPoolW, TEXT("機体ページ"));
	int32 PortReal = 0, PortMiss = 0, PortNoSize = 0;
	float PortARErrMax = 0.f;
	FString PortFirst;
	for (int32 s = 0; s < GG.Count; ++s)
	{
		const int32 Idx = GG.First + s;
		const int32 Gi = Idx % NGearReal;
		float CX = 0.f, CY = 0.f;
		GG.Cell(s, GearPoolX, GearPoolY, CX, CY);
		const float Pad = FMath::Min(GG.CW, GG.CH) * V113::StCellPad;
		const float IW = GG.CW - Pad * 2.f, IH = GG.CH - Pad * 2.f;
		if (bMouse && MsX >= CX && MsX <= CX + GG.CW && MsY >= CY && MsY <= CY + GG.CH)
		{
			P->StoreHoverGear = Gi;
			P->StoreFocusGear = 1;      // 🔴 機体を指したら機体が主役
		}
		const bool bHov = (P->StoreHoverGear == Gi);
		const bool bCur = (P->PendingProfileIdx == Gi);
		if (bHov)      { DrawRect(FLinearColor(FColor(235, 245, 255, 26)), CX + Pad, CY + Pad, IW, IH); }
		else if (bCur) { DrawRect(FLinearColor(CyanC(40)), CX + Pad, CY + Pad, IW, IH); }
		DrawFrameLine(CX + Pad, CY + Pad, IW, IH,
		              bHov ? FColor(235, 245, 255) : (bCur ? CyanC() : FColor(80, 94, 116)),
		              bHov ? 1.f : (bCur ? 0.88f : 0.22f));
		const XGearProfiles::FProfile& Pr = XGearProfiles::Get(Gi);
		// 🔴 画像はアスペクト比を保つ（v113 §1.3 の処置を維持）
		const float BoxW = IW, BoxH = IH * 0.70f;
		const float BX = CX + Pad, BY = CY + Pad;
		UTexture2D* Tex = LoadHeroTex(Pr.Image);
		float SrcW = 0.f, SrcH = 0.f;
		const bool bSrcOK = SrcSizeOf(Tex, SrcW, SrcH);
		if (Tex && bSrcOK)
		{
			const float AR = SrcW / SrcH;
			float DW = BoxW, DH = BoxW / AR;
			if (DH > BoxH) { DH = BoxH; DW = BoxH * AR; }
			const float DX = BX + (BoxW - DW) * 0.5f, DY = BY + (BoxH - DH) * 0.5f;
			DrawTexture(Tex, DX, DY, DW, DH, 0.f, 0.f, 1.f, 1.f);
			StoreBoxes.Add({ DX, DY, DW, DH, FString::Printf(TEXT("画像:%s"), *Pr.Name) });
			++PortReal;
			PortARErrMax = FMath::Max(PortARErrMax, FMath::Abs(DW / FMath::Max(1.f, DH) - AR));
			if (PortFirst.IsEmpty())
			{
				PortFirst = FString::Printf(TEXT("%s 原 %.0fx%.0f(比 %.3f) → 描画 %.0fx%.0f(比 %.3f)"),
				                            *Pr.Name, SrcW, SrcH, AR, DW, DH, DW / FMath::Max(1.f, DH));
			}
		}
		else
		{
			if (Tex && !bSrcOK) { ++PortNoSize; }   // 🔴 画像は在るが原寸が取れない
			DrawRect(FLinearColor(FColor(16, 20, 30, 190)), BX, BY, BoxW, BoxH);
			DrawFrameLine(BX, BY, BoxW, BoxH, FColor(80, 94, 116), 0.25f);
			float TW2 = 0.f, TH2 = 0.f;
			GetTextSize(TEXT("—"), TW2, TH2, FS);
			TX(TEXT("—"), FColor(96, 108, 130), BX + BoxW * 0.5f - TW2 * 0.5f,
			   BY + BoxH * 0.5f - TH2 * 0.5f, FS, TEXT("画像なし"));
			++PortMiss;
		}
		if (GG.CW >= SW * V113::StTextNameW)
		{
			TX(Fit(FString::Printf(TEXT("%s%s"), bCur ? TEXT("● ") : TEXT(""), *Pr.Name), IW, FS),
			   bCur ? FColor(225, 242, 255) : FColor(186, 198, 220),
			   BX, BY + BoxH + IH * 0.04f, FS, TEXT("機体名"));
		}
	}

	// 🔴 v92 §1: **全キー一覧**（アイコン列から外した 8 つを含む）。
	//   docs/56 §3-N =「画面に無い操作は関係者全員にとって存在しない」への対処。
	{
		const float KY = SH * V92::StoreKeyBandY;
		const float BandW = SW * V92::StoreKeyBandW;
		DrawLine(MX, KY - SH * 0.014f, MX + BandW, KY - SH * 0.014f, FLinearColor(CyanC(80)), 1.f);
		TX(TEXT("ALL KEYS"), FColor(255, 215, 120), MX, KY - SH * 0.040f, FS, TEXT("ALLKEYS 見出し"));
		// 🔴 v114: **既知の静止要素**（文字列・位置・色がすべて定数）。
		//   静止検出器の陽性対照であり、同時に反応検出器の**陰性**対照でもある
		//   （下段タイルのクリックをここに結び付けてある = 応えないことが正しい）。
		XGearVis::Note(TEXT("ctl:allkeys_head"), 1.f, 1.f, MX, KY - SH * 0.040f,
		               SW * 0.06f, SH * 0.02f, FColor(255, 215, 120));
		static const TCHAR* K1[] = { TEXT("W/A/S/D  移動"), TEXT("Shift  ブースト"),
			TEXT("Space  ダッシュ"), TEXT("Ctrl  ドリフト"), TEXT("Alt  ブレーキ"),
			TEXT("T  後方視点"), TEXT("V  視点リセット") };
		static const TCHAR* K2[] = { TEXT("左クリック  射撃"), TEXT("右クリック  ネット"),
			TEXT("G  キルストリーク"), TEXT("E  シールド"), TEXT("C  消灯"),
			TEXT("F  フレア"), TEXT("R  ロック") };
		// 🔴 件数を決め打ちしない（配列長から取る = docs/56 §3-Q）
		const int32 NK = FMath::Max((int32)UE_ARRAY_COUNT(K1), (int32)UE_ARRAY_COUNT(K2));
		const float KCW = BandW / float(NK);
		for (int32 n = 0; n < NK; ++n)
		{
			const float KX = MX + KCW * float(n);
			if (n < (int32)UE_ARRAY_COUNT(K1))
			{
				TX(Fit(FString(K1[n]), KCW * 0.96f, FS), FColor(168, 180, 204), KX, KY, FS,
				   TEXT("ALLKEYS 上"));
			}
			if (n < (int32)UE_ARRAY_COUNT(K2))
			{
				TX(Fit(FString(K2[n]), KCW * 0.96f, FS), FColor(168, 180, 204), KX,
				   KY + SH * 0.026f, FS, TEXT("ALLKEYS 下"));
			}
		}
		TX(TEXT("B  ストア（この画面）"), FColor(140, 230, 255), MX, KY + SH * 0.052f, FS,
		   TEXT("ALLKEYS B"));
	}

	// v91: ホバーの実測（1Hz）
	StoreHoverLogT -= GetWorld()->GetDeltaSeconds();
	if (StoreHoverLogT <= 0.f)
	{
		StoreHoverLogT = 1.0f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[STORE-HOVER] カーソル有効=%d 位置=(%.0f, %.0f) / 画面=(%.0f, %.0f)"
		            " → ホバー KS=%d GEAR=%d POOL=%d（-1 = どこも指していない）"),
		       bMouse ? 1 : 0, MsX, MsY, SW, SH, P->StoreHoverKs, P->StoreHoverGear,
		       P->StoreHoverPool);
	}

	// 🔴 v113 / docs/65 §1.3: **重なりの実測**（1Hz）。
	//   分母 = 対の総数（C-44 = 分母のない合格を作らない）。
	StoreLayoutLogT -= GetWorld()->GetDeltaSeconds();
	if (StoreLayoutLogT <= 0.f)
	{
		StoreLayoutLogT = 1.0f;
		int32 Pairs = 0, Hits = 0;
		FString Worst;
		for (int32 i = 0; i < StoreBoxes.Num(); ++i)
		{
			for (int32 j = i + 1; j < StoreBoxes.Num(); ++j)
			{
				++Pairs;
				const FXGearUiBox& A = StoreBoxes[i];
				const FXGearUiBox& B = StoreBoxes[j];
				const float OX = FMath::Min(A.X + A.W, B.X + B.W) - FMath::Max(A.X, B.X);
				const float OY = FMath::Min(A.Y + A.H, B.Y + B.H) - FMath::Max(A.Y, B.Y);
				if (OX > 0.5f && OY > 0.5f)
				{
					++Hits;
					if (Hits <= 3)
					{
						Worst += FString::Printf(TEXT(" ｜ %s × %s (%.0fx%.0fpx)"),
						                         *A.Tag, *B.Tag, OX, OY);
					}
				}
			}
		}
		// 🔴 ストア内だけでは**Ric が見る量を測れない**（常設 HUD が後から重なる）。
		int32 HPairs = 0, HHits = 0;
		FString HWorst;
		for (const FXGearUiBox& A : StoreBoxes)
		{
			for (const FXGearUiBox& B : HudBlockBoxes)
			{
				++HPairs;
				const float OX = FMath::Min(A.X + A.W, B.X + B.W) - FMath::Max(A.X, B.X);
				const float OY = FMath::Min(A.Y + A.H, B.Y + B.H) - FMath::Max(A.Y, B.Y);
				if (OX > 0.5f && OY > 0.5f)
				{
					++HHits;
					if (HHits <= 3)
					{
						HWorst += FString::Printf(TEXT(" ｜ %s × %s (%.0fx%.0fpx)"),
						                          *A.Tag, *B.Tag, OX, OY);
					}
				}
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[STORE-LAYOUT] 画面 %.0fx%.0f ｜ 合成N=%d ｜ 要素 **%d** 件 ｜ 分母 **%d** 対"
		            " ｜ 重なり **%d** 件%s"),
		       SW, SH, Synth, StoreBoxes.Num(), Pairs, Hits, *Worst);
		// 🔴 陰性対照の状態を**行に載せる**。載せないと検査側が
		//   「対照が 1 件出たから合格」と**通常の標本の失敗を飲み込む**経路ができる。
		UE_LOG(LogTemp, Warning,
		       TEXT("[STORE-HUDLAP] 常設 HUD **%d** ブロック ｜ 分母 **%d** 対"
		            " ｜ 重なり **%d** 件 ｜ 陰性対照=%d%s"),
		       HudBlockBoxes.Num(), HPairs, HHits, GXGearStoreLapProbe, *HWorst);
		UE_LOG(LogTemp, Warning,
		       TEXT("[STORE-GRID] 上段 N=%d → %d列x%d行 %dページ(セル %.0fx%.0f) ｜"
		            " 下段 N=%d → %d列x%d行 %dページ(セル %.0fx%.0f) ｜"
		            " 機体 N=%d → %d列x%d行 %dページ(セル %.0fx%.0f)"),
		       NTier, GR.Cols, GR.Rows, GR.Pages, GR.CW, GR.CH,
		       NKind, GP.Cols, GP.Rows, GP.Pages, GP.CW, GP.CH,
		       NGear, GG.Cols, GG.Rows, GG.Pages, GG.CW, GG.CH);
		// 🔴 v116: 積んだ結果が枠に収まったかを**実測で**出す（収まらなければ鳴る）
		UE_LOG(LogTemp, Warning,
		       TEXT("[STORE-INFO] 説明ブロック 使用 **%.0fpx** / 枠 **%.0fpx**%s"),
		       StoreInfoUsedH, SH * V116::StInfoH,
		       (StoreInfoUsedH > SH * V116::StInfoH)
		           ? TEXT(" ｜ 🔴 **はみ出している**（次の見出しを踏む）")
		           : TEXT("（収まっている）"));
		// 🔴 v118 §2: **描いた矩形そのもの**を出す。画素側の検査はここを見る。
		//   （検査は描画の計算式を一切経由せず、**スクショの画素**から比を測る）
		if (HeroPortraitW > 0.f)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[STORE-HEROBOX] key=%s ｜ 矩形 **%.0f,%.0f %.0fx%.0f** ｜ "
			            "原寸 %.0fx%.0f ｜ 陽性対照(stretch)=%d"),
			       *HeroKeyDbg, HeroRectX, HeroRectY, HeroPortraitW, HeroPortraitH,
			       HeroSrcW, HeroSrcH, GXGearStoreStretch);
		}
		// 🔴 v116: **HERO がどれだけ画面を占めているか**を実測で出す。
		//   「主役にした」は言葉では証明できない（docs/56 §1b）。面積比で言う。
		{
			const float ScreenA = SW * SH;
			const float HeroA = (HeroPortraitW > 0.f)
			                    ? (HeroPortraitW * HeroPortraitH)
			                    : (HeroGlyphR * HeroGlyphR * 4.f);   // グリフは外接正方形で近似
			UE_LOG(LogTemp, Warning,
			       TEXT("[STORE-HERO] 主役=%s ｜ 実寸 **%.0fx%.0fpx**（比 %.3f）/ グリフ半径 %.0fpx"
			            " ｜ **画面に占める面積 %.2f%%** ｜ 帯 %.0fx%.0fpx"
		            " ｜ 原寸 **%.0fx%.0f**（key=%s）"),
			       bHeroGear ? TEXT("機体") : TEXT("キルストリーク"),
			       HeroPortraitW, HeroPortraitH, HeroPortraitAR, HeroGlyphR,
			       100.f * HeroA / FMath::Max(1.f, ScreenA), VisW, HeroH,
			       HeroSrcW, HeroSrcH, *HeroKeyDbg);   // 🔴 AllW ではない
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[STORE-PORTRAIT] 描いた枠 **%d** 件（実画像 **%d** / 欠落 **%d** / "
		            "🔴 原寸不明 **%d**）｜ 比の誤差 最大 **%.4f**（0 = 潰れていない）｜ 例 %s"),
		       PortReal + PortMiss, PortReal, PortMiss, PortNoSize, PortARErrMax,
		       PortFirst.IsEmpty() ? TEXT("なし") : *PortFirst);
	}

	// UI 上のポインタ
	if (bMouse)
	{
		const float K = SH * 0.014f;
		DrawLine(MsX, MsY, MsX, MsY + K * 1.9f, FLinearColor(FColor(255, 255, 255, 230)), 2.f);
		DrawLine(MsX, MsY, MsX + K * 1.3f, MsY + K * 1.5f, FLinearColor(FColor(255, 255, 255, 230)), 2.f);
		DrawLine(MsX, MsY + K * 1.9f, MsX + K * 1.3f, MsY + K * 1.5f,
		         FLinearColor(FColor(255, 255, 255, 230)), 2.f);
	}
}

void AXGearHUD::DrawShotGauge(AXGearPawn* P)
{
	using namespace XGearTuning;
	// 🔴 v195 §1 撤廃（docs/70 §5.6）: 残弾 / 過熱 / pt の溜まり / 選択中の段。
	//   失速圏の接近は回転と音、pt の溜まりは機体の発光が運ぶ。🔴 **残弾の数値と次の段までの pt は
	//   光では運べない**（失われる情報として報告）。戻すなら `xgear.HudLegacy 1`。コードは消していない。
	//   ⚠ 初版（v195 の 1 回目のビルド）はここだけ門を入れ忘れ、[HUD-RECT] に「射撃ゲージ」が残って
	//     実写で見つかった（= 計器が自分の漏れを捕まえた / docs/56 §5.78「✅ の後に自分のログを読む」）。
	if (GXGearHudLegacy == 0) { return; }
	float CX = Canvas->SizeX * 0.5f, CY = Canvas->SizeY - 96.f;   // 0 = 中央下部
	switch (GXGearGaugePos)
	{
	case 1: CX = Canvas->SizeX - 150.f; CY = Canvas->SizeY - 150.f; break;   // 右下
	case 2: CX = 150.f;                 CY = Canvas->SizeY - 150.f; break;   // 左下
	case 3: CX = Canvas->SizeX - 120.f; CY = Canvas->SizeY * 0.5f;  break;   // 右中
	default: break;
	}
	const float R = 44.f;
	NoteHudBlock(CX - R * 1.5f, CY - R * 1.5f, R * 3.f, R * 3.f, TEXT("射撃ゲージ"));
	// 🔴 v114: 針は実値へ 12/s で追従する = **連続遷移を持つ数少ない要素**（静止検出の陰性対照）
	XGearVis::Note(TEXT("hud:gauge"), 1.f, FMath::Clamp(GaugeNeedleDisp, 0.f, 1.f),
	               CX - R * 1.5f, CY - R * 1.5f, R * 3.f, R * 3.f, FColor(120, 230, 255));
	const float AmmoFrac = FMath::Clamp((P->RPMn - SentinelAggroThreshold)
	                                    / (HND_BurstCap - SentinelAggroThreshold), 0.f, 1.f);
	const float Heat = 1.f - AmmoFrac;                             // 針 = 使用量（連射で進む）
	const bool bRed = P->RPMn <= SentinelAggroThreshold + 0.10f;   // 高域 = 失速圏接近
	const bool bCooling = P->ShotRegenLockT <= 0.f && !bRed;      // 撃っていない = 冷却 = 青
	const FColor Face = bRed ? FColor(255, 90, 80)
	                         : (bCooling ? FColor(90, 170, 255) : FColor(255, 190, 90));
	// 目盛り弧（左 210° → 右 −30° = 240° スイープ = スピードメーターの文法）
	const float A0 = 210.f, Sweep = 240.f;
	const int32 NTick = 24;
	for (int32 i = 0; i <= NTick; ++i)
	{
		const float Ang = FMath::DegreesToRadians(A0 - Sweep * i / NTick);
		const FVector2D Dir(FMath::Cos(Ang), -FMath::Sin(Ang));
		const bool bZoneRed = (float(i) / NTick) > 0.78f;   // 高域の赤ゾーン（過熱の予告）
		const float L = (i % 4 == 0) ? 9.f : 5.f;
		DrawLine(CX + Dir.X * (R - L), CY + Dir.Y * (R - L), CX + Dir.X * R, CY + Dir.Y * R,
		         FLinearColor(bZoneRed ? FColor(255, 100, 90) : FColor(120, 135, 160)), 2.f);
	}
	// 🔴 v43 §6b: 針のイージング（表示値が実値へ 12/s で追従 = 機械の針の慣性）+
	//   過熱閾値を**跨いだ瞬間**の赤フラッシュ（0.35s・状態変化が体で読める）
	const float NeedleDt = GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.016f;
	GaugeNeedleDisp += (Heat - GaugeNeedleDisp) * FMath::Min(1.f, NeedleDt * 12.f);
	if (bRed && !bGaugePrevRed) { GaugeRedFlashT = 0.35f; }
	bGaugePrevRed = bRed;
	GaugeRedFlashT = FMath::Max(0.f, GaugeRedFlashT - NeedleDt);
	if (GaugeRedFlashT > 0.f)
	{
		const float K = GaugeRedFlashT / 0.35f;
		DrawRing(CX, CY, R + 6.f, FColor(255, 70, 60), 0.85f * K, 36);
	}
	const float NAng = FMath::DegreesToRadians(A0 - Sweep * FMath::Clamp(GaugeNeedleDisp, 0.f, 1.f));
	const FVector2D ND(FMath::Cos(NAng), -FMath::Sin(NAng));
	DrawLine(CX, CY, CX + ND.X * (R - 6.f), CY + ND.Y * (R - 6.f), FLinearColor(Face), 3.f);
	DrawRect(FLinearColor(Face), CX - 2.f, CY - 2.f, 4.f, 4.f);
	UFont* F = GEngine->GetSmallFont();
	const int32 Left = FMath::Max(0, FMath::FloorToInt(
		(P->RPMn - SentinelAggroThreshold) / P->ShotCostNow()));
	const FString V = bRed ? TEXT("過熱") : FString::Printf(TEXT("%d"), Left);
	float TW = 0.f, TH = 0.f;
	GetTextSize(V, TW, TH, F);
	DrawText(V, FLinearColor(Face), CX - TW * 0.5f, CY + 12.f, F);

	// ========================================================================
	// 🔴 v77 / docs/63 §7: **射撃メーターと pt ゲージを一つの計器にまとめる**
	// ========================================================================
	//   表示するもの = 現在 pt / 次の段までの残量 / 使用可能な段 / 選択中の段。
	//   🔴 タグは増やさない（光源の法則）。計器は**自機の情報に限る**。
	//   🔴 既定の選択は「使用可能な最上位」ではなく**直前に選んだ段**（§7 = 緊急射出への配慮）。
	{
		// 外周リング = pt の溜まり（射撃の内弧と同心 = 一つの計器に見えること）
		// 🔴 v113 / docs/65 §2.1: 正規化は「最上段の値」ではなく**価格表の最高額**
		//   （コストが中身に付いたので、最上段が最も高いとは限らない）。
		const float RP = R + 10.f;
		const float PtK = FMath::Clamp(P->KsPtCur / float(V113::KsCostMax()), 0.f, 1.f);
		const int32 NSeg = 36;
		for (int32 i = 0; i < NSeg; ++i)
		{
			const float F0 = float(i) / NSeg;
			const float Ang = FMath::DegreesToRadians(A0 - Sweep * F0);
			const FVector2D D2(FMath::Cos(Ang), -FMath::Sin(Ang));
			const bool bFill = (F0 <= PtK);
			DrawLine(CX + D2.X * RP, CY + D2.Y * RP,
			         CX + D2.X * (RP + (bFill ? 6.f : 3.f)), CY + D2.Y * (RP + (bFill ? 6.f : 3.f)),
			         FLinearColor(bFill ? FColor(255, 215, 120) : FColor(70, 80, 100)), 2.f);
		}
		// 段の刻み（使用可能 = 明るい / 不足 = 暗い / 選択中 = 自機色で長い）
		for (int32 i = 0; i < V77::TierN; ++i)
		{
			const float Cost = P->KsTierCostEff(i);
			const float F0 = FMath::Clamp(Cost / float(V113::KsCostMax()), 0.f, 1.f);
			const float Ang = FMath::DegreesToRadians(A0 - Sweep * F0);
			const FVector2D D2(FMath::Cos(Ang), -FMath::Sin(Ang));
			const bool bUsable = (P->KsPtCur >= Cost);
			const bool bSel = (P->KsTierSel == i);
			const float L = bSel ? 14.f : 9.f;
			const FColor C = bSel ? P->GetTintColor().ToFColor(true)
			                      : (bUsable ? FColor(255, 225, 150) : FColor(80, 85, 100));
			DrawLine(CX + D2.X * (RP - 2.f), CY + D2.Y * (RP - 2.f),
			         CX + D2.X * (RP + L), CY + D2.Y * (RP + L), FLinearColor(C), bSel ? 3.f : 2.f);
		}
		// 数値 = 現在 pt と「次の段まで」。選択中の段の名前も 1 行だけ出す（タグは増やさない）
		int32 NextCost = -1;
		for (int32 i = 0; i < V77::TierN; ++i)
		{
			const float Cost = P->KsTierCostEff(i);
			if (P->KsPtCur < Cost) { NextCost = FMath::CeilToInt(Cost); break; }
		}
		const FString PtS = (NextCost > 0)
			? FString::Printf(TEXT("%.0f pt  (次 %d)"), P->KsPtCur, NextCost)
			: FString::Printf(TEXT("%.0f pt  MAX"), P->KsPtCur);
		// 🔴 v77: 文字は**計器の上**へ置く。下に置くとランキング欄に重なった（実写で確認）。
		//   計器は自機の情報に限る（§7）ので、他の HUD と場所を争わせない。
		float PW = 0.f, PH = 0.f;
		GetTextSize(PtS, PW, PH, F);
		const FString SelS = FString::Printf(TEXT("%d. %s"),
			P->KsTierSel + 1, XGearKsTierName(P->KsTierKind[P->KsTierSel]));
		float SW = 0.f, SH = 0.f;
		GetTextSize(SelS, SW, SH, F);
		const float TopY = CY - RP - 14.f - PH - SH;
		DrawText(PtS, FLinearColor(FColor(255, 215, 120)), CX - PW * 0.5f, TopY, F);
		DrawText(SelS, FLinearColor(P->GetTintColor()), CX - SW * 0.5f, TopY + PH, F);
	}
}

void AXGearHUD::DrawCrosshair(AXGearPawn* P)
{
	using namespace XGearTuning;
	// 🔴 v114: 照星はカーソルに追従する = 位置が動くはず（記録は末尾で行う）
	// v36（docs/37 §2）: 中央固定を廃止 — **カーソル位置**のレティクル（フリーカーソル照準の照星。
	// OS カーソルと二重に見えるのは意匠（照準の意味づけ = ゲーム側の輪が「武器の口径」を語る））
	float CX = Canvas->SizeX * 0.5f, CY = Canvas->SizeY * 0.5f;
	if (APlayerController* PC = Cast<APlayerController>(P->GetController()))
	{
		float MX = 0.f, MY = 0.f;
		if (P->GetAimScreenPos(PC, MX, MY))
		{
			CX = MX;
			CY = MY;
		}
	}
	const bool bAmmo = P->RPMn > SentinelAggroThreshold;
	const FLinearColor C(bAmmo ? FColor(225, 235, 250) : FColor(255, 110, 100));
	// 🔴 v195 §1: 照準の実矩形（18px 四方 + 線幅ぶん）を控える = 計器の除外矩形
	NoteHudBlock(CX - 11.f, CY - 11.f, 22.f, 22.f, TEXT("照準"));
	DrawLine(CX - 9.f, CY, CX - 3.f, CY, C, 1.5f);
	DrawLine(CX + 3.f, CY, CX + 9.f, CY, C, 1.5f);
	DrawLine(CX, CY - 9.f, CX, CY - 3.f, C, 1.5f);
	DrawLine(CX, CY + 3.f, CX, CY + 9.f, C, 1.5f);
}
