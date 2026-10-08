#include "XGearHUD.h"


// v77 docs/63 §3.1: 段に載るものの名前（XGearPawn.cpp に実体）
extern const TCHAR* XGearKsTierName(int32 K);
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
void AXGearHUD::DrawStatusPanel(AXGearPawn* P)
{
	UFont* F = GEngine->GetSmallFont();
	const float X = UI_Margin, Y = UI_Margin;
	const float W = UI_StatusW;
	const float RowH = 16.f;
	const float H = 26.f + RowH * 3.f + 22.f;
	DrawPanel(X, Y, W, H);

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

	const float Rem = VS ? VS->SessionRemaining() : -1.f;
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
void AXGearHUD::DrawActionIcon(float X, float Y, const TCHAR* Key, const TCHAR* Name,
                               float ReadyFrac, bool bActive, const FColor& Tint,
                               float RejectFlash, int32 RejectReason)
{
	UFont* F = GEngine->GetSmallFont();
	const float S = UI_ActionSize;
	DrawRect(FLinearColor(0.02f, 0.03f, 0.05f, UI_PanelAlpha), X, Y, S, S);
	DrawFrameLine(X, Y, S, S, bActive ? Tint : CyanC(), bActive ? 0.95f : UI_LineAlpha);
	// CD は**下から満ちる**塗り（リング状より Canvas で安く、視認は同等）= コスト/CD が常に読める
	if (ReadyFrac < 1.f)
	{
		DrawRect(FLinearColor(FColor(0, 0, 0, 165)), X + 1, Y + 1, S - 2, (S - 2) * (1.f - ReadyFrac));
	}
	if (bActive)
	{
		DrawRect(FLinearColor(FColor(Tint.R, Tint.G, Tint.B, 45)), X + 1, Y + 1, S - 2, S - 2);
	}
	// 🔴 v41.1: 拒否明滅（押したのに出ない理由を返す）。CD/前提未達=赤 / 資源不足=橙。太枠 + 下地で明滅。
	if (RejectFlash > 0.f)
	{
		const FColor RC = (RejectReason == 1) ? FColor(255, 170, 60) : FColor(255, 70, 70);
		const uint8 A = (uint8)FMath::Clamp(RejectFlash * 200.f, 0.f, 200.f);
		DrawRect(FLinearColor(FColor(RC.R, RC.G, RC.B, (uint8)(A / 2))), X + 1, Y + 1, S - 2, S - 2);
		DrawFrameLine(X - 1, Y - 1, S + 2, S + 2, RC, FMath::Clamp(RejectFlash, 0.f, 1.f));
		DrawFrameLine(X, Y, S, S, RC, FMath::Clamp(RejectFlash, 0.f, 1.f));
	}
	const FColor TC = (ReadyFrac >= 1.f) ? FColor(225, 235, 250) : FColor(120, 130, 150);
	DrawText(Key, FLinearColor(bActive ? Tint : TC), X + 5, Y + 4, F);
	DrawText(Name, FLinearColor(TC), X + 5, Y + S - 14.f, F);
}

// 🔴 v40 §3: リスポーン/開始の機体選択パネル（名 + 三軸バー・数字キーで選択・選択中を強調）
//   死んでいる 15s を作戦会議に（docs/27 §15）。無選択なら PendingProfileIdx は前回のまま = 前回機体。
// ---- 🔴 v58 §4c: MARKED HUD（最小構成 / docs/58 指示）--------------------------------
//   縮むリング（残り猶予に比例）+ 「MARKED」+ 脈動音。**方向ヒントは出さない**
//   （どこから来るかを教えない = 探して見上げる、が §2b.2 の三段予告の読み方）。
void AXGearHUD::DrawMarked(AXGearPawn* P)
{
	if (!P || !P->IsMarked() || !Canvas)
	{
		MarkPulseT = 0.f;
		return;
	}
	const float CX = Canvas->SizeX * 0.5f;
	const float CY = Canvas->SizeY * 0.42f;
	const float K = FMath::Clamp(P->MarkLeft() / XGearTuning::V57::MarkGraceSec, 0.f, 1.f);
	const float R = FMath::Lerp(XGearTuning::V58::MarkHudRMin, XGearTuning::V58::MarkHudRMax, K);
	// 残りが減るほど赤へ・脈動が詰まる（読める緊張。数値は出さない = 最小構成）
	const FColor C = FColor(255, uint8(120 + 100 * K), uint8(60 + 80 * K));
	DrawRing(CX, CY, R, C, 0.85f, 48);
	DrawRing(CX, CY, R + 2.f, C, 0.35f, 48);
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
	const bool bStartWin = GetWorld() && GetWorld()->GetTimeSeconds() < 8.f;
	const bool bShellPick = AXGearShell::GearSelectOpen(GetWorld());
	const bool bShow = P->IsDying() || bStartWin || bShellPick;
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

	const int32 N = FMath::Min(7, XGearProfiles::Num());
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
	const float S = UI_ActionSize, G = UI_ActionGap;
	float X = UI_Margin;
	const float Y = Canvas->SizeY - UI_Margin - S;
	// 🔴 v41.1: 拒否明滅（押したのに出ない理由）。RejF(key) = そのアイコンの明滅強度（0〜1）。
	auto RejF = [P](const TCHAR* K) -> float
	{
		return (P->RejectFlashT > 0.f && P->RejectKey == K)
		           ? FMath::Clamp(P->RejectFlashT / 0.35f, 0.f, 1.f) : 0.f;
	};
	const int32 RR = P->RejectReason;
	// v34 §6（docs/34）: 表記を **Ric が読める言葉**に統一（LMB 等の略語を廃止）。
	// キー刻印（Shift/Space/C/E/F/R/B）は物理キーの名なので残し、**動作名を日本語**にする。
	// Spin Burst は接触時自動（v34 §3）になったため専用アイコンは撤去（キーがない）。
	DrawActionIcon(X, Y, TEXT("Shift"), TEXT("ブースト"),
	               P->Energy > 1.f ? 1.f : 0.f, P->bHndCharging, CyanC());
	X += S + G;
	DrawActionIcon(X, Y, TEXT("Space"), TEXT("ダッシュ"),
	               P->DashReadyFrac(), P->DashBoostT > 0.f, CyanC(), RejF(TEXT("Space")), RR);
	X += S + G;
	// v35 §1（docs/36）: 左クリック = 押し出す銃（カーソル照準・対機体）。Ready = 残弾あり
	{
		const bool bAmmo = P->RPMn > XGearTuning::SentinelAggroThreshold;
		DrawActionIcon(X, Y, TEXT("左クリック"), TEXT("射撃"), bAmmo ? 1.f : 0.f,
		               bAmmo && P->ShotFireT > 0.f, AmberC(), RejF(TEXT("左クリック")), RR);
	}
	X += S + G;
	// v35 §2（docs/36）: 右クリック = 電磁ネット（狩り = 収入の動詞。CD のみ）
	DrawActionIcon(X, Y, TEXT("右クリック"), TEXT("ネット"),
	               P->NetCdT <= 0.f ? 1.f : 1.f - P->NetCdT / XGearTuning::NET_CdSec,
	               P->NetCdT > 0.f, FColor(120, 255, 190), RejF(TEXT("右クリック")), RR);
	X += S + G;
	// 🔴 v86 §2: **V（近接刃）と G（マッシュ）の枠を削除**した。
	//   docs/63 §1 で両者は廃止され、キルストリーク・ツリーの最下段へ移設済み。
	//   v77 で「廃止」と書いたが**表示も入力バインドも残っており、押せば発動していた**
	//   （Ric 実描画で指摘）。表示を消すだけでなく**入力経路も切った**（XGearPawn 側）。
	// 🔴 代わりに**現行の操作**を出す: 統一発射キー G と、段の選択（1〜6）。
	//   「廃止したものを消す」だけでなく「**新しい操作が読める**」ことが要件（§2）。
	{
		using namespace XGearTuning;
		const int32 Sel = FMath::Clamp(P->KsTierSel, 0, V77::TierN - 1);
		const float Cost = P->KsTierCostEff(Sel);
		const bool bUsable = (P->KsPtCur >= Cost);
		// G = ツリーの統一発射。選択中の段とコストを出す（足りなければ暗い）
		DrawActionIcon(X, Y, TEXT("G"),
		               *FString::Printf(TEXT("%s %.0fpt"),
		                                XGearKsTierName(P->KsTierKind[Sel]), Cost),
		               bUsable ? 1.f : 0.28f, false,
		               bUsable ? FColor(255, 215, 120) : FColor(140, 140, 150),
		               RejF(TEXT("G")), RR);
		X += S + G;
		// 1〜6 = 段の切替（どの段を選んでいるかは計器と上の枠で読める）
		DrawActionIcon(X, Y, TEXT("1-6"), TEXT("段を選ぶ"),
		               1.f, false, FColor(200, 220, 255), 0.f, RR);
		X += S + G;
		// B = ストア（並べ替え・試合は進む）
		// 🔴 v87 §1: 本来の B へ（衝突していたブレーキは左 Ctrl へ移設 = C-42 クローズ）
		DrawActionIcon(X, Y, TEXT("B"), TEXT("ストア"),
		               1.f, P->bStoreOpen, FColor(190, 200, 230), RejF(TEXT("B")), RR);
		X += S + G;
	}
	DrawActionIcon(X, Y, TEXT("E"), TEXT("シールド"),   // v49 §6: turf 転生（縄張り → 輸送護衛）
	               P->TurfCdT <= 0.f ? 1.f : 1.f - P->TurfCdT / XGearTuning::TURF_CDSec,
	               P->TurfActive > 0, FColor(120, 200, 255), RejF(TEXT("E")), RR);
	X += S + G;
	// 消灯は CD 18s と長い → **残りが読めること**が Ric 要求。数字も併記する
	{
		const float RF = P->StealthReadyFrac();
		DrawActionIcon(X, Y, TEXT("C"), TEXT("消灯"), RF, P->IsStealth(), FColor(150, 120, 255),
		               RejF(TEXT("C")), RR);
		if (RF < 1.f)
		{
			UFont* F = GEngine->GetSmallFont();
			const FString R = FString::Printf(TEXT("%.0f"), (1.f - RF) * STL_CdSec);
			float TW = 0.f, TH = 0.f;
			GetTextSize(R, TW, TH, F);
			DrawText(R, FLinearColor(FColor(200, 190, 255)), X + S * 0.5f - TW * 0.5f, Y + S * 0.5f - 6.f, F);
		}
	}
	X += S + G;
	// フレア: 消灯ゲート（v33 §3）— 消灯していない間は CD 満タンでも「撃てない」= 暗色で示す
	{
		const bool bGateOpen = XGearTuning::FLARE_NeedStealth == 0 || P->IsStealth();
		const float RF = P->FlareCdT <= 0.f ? 1.f : 1.f - P->FlareCdT / XGearTuning::FLARE_CdSec;
		DrawActionIcon(X, Y, TEXT("F"), TEXT("フレア"), bGateOpen ? RF : 0.f,
		               bGateOpen && RF >= 1.f, FColor(255, 120, 200), RejF(TEXT("F")), RR);
	}
	X += S + G;
	DrawActionIcon(X, Y, TEXT("R"), TEXT("ロック"), 1.f, P->GetLockTarget() != nullptr,
	               FColor(255, 200, 80));
	X += S + G;
	DrawActionIcon(X, Y, TEXT("Alt"), TEXT("ブレーキ"), 1.f, P->bHndBrake, FColor(200, 210, 230));   // v87 §1: B はストアへ（左 Ctrl はドリフトが占有）
	X += S + G;
	// 🔴 v88 §1（Ric 裁定 = ①追加）: **実装があって表示がない操作**を表示へ出す。
	//   v86 の棚卸しは「表示 → 実装」の片側で、逆向き（実装 → 表示）を見ていなかった。
	//   全入力バインドを機械列挙して洗い出した 3 件 = **Ctrl / T / V**。
	//   規約 = 「キー表示は現行の操作系と一致しているのが正。実装があって表示がないのは欠落」
	DrawActionIcon(X, Y, TEXT("Ctrl"), TEXT("ドリフト"), 1.f, P->bHndDrifting,
	               FColor(200, 210, 230));   // v8.1 設計変更4-3 の「テクニカル」
	X += S + G;
	DrawActionIcon(X, Y, TEXT("T"), TEXT("後方視点"), 1.f, P->IsRearView(),
	               FColor(180, 200, 230));   // v35 移設のまま
	X += S + G;
	// V は瞬間発動（押した瞬間に機首へスナップ）なので点灯状態を持たない = 常時 Ready 表示
	DrawActionIcon(X, Y, TEXT("V"), TEXT("視点リセット"), 1.f, false,
	               FColor(180, 200, 230));   // v9 タスク6 案Y
}

// ================= 中央下: 警告（R-3 の死守分） ======================================
void AXGearHUD::DrawWarnings(AXGearPawn* P)
{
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
static int32 GXGearNameTagGear = 1;
static FAutoConsoleVariableRef CVarXGearNameTagGear(
	TEXT("xgear.NameTagGear"), GXGearNameTagGear,
	TEXT("v62-16 ■5 [Q]: 敵機の名札 1=出す（既定・未裁定）/ 0=秘匿"), ECVF_Default);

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
				if (!Sh->IsMatchLive())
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
	if (Lock && Canvas && P)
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
	if (!bUiLogged)
	{
		bUiLogged = true;
		// 無人ランでの突合用（Ric 要求「ログと突合」）。構成と幾何の写しを 1 度だけ出す
		UE_LOG(LogTemp, Warning,
		       TEXT("[UI] v17 %s / canvas %.0fx%.0f / radar R=%.0fpx 射程 %.0fm / "
		            "コース写し LOOP_A=%.0f RC=%.0f（10_build_f2.py と一致すること）/ rank1レーダー=%d"),
		       GXGearHudV17 ? TEXT("ON") : TEXT("OFF（v10 極小 HUD）"),
		       float(Canvas->SizeX), float(Canvas->SizeY), UI_RadarR, UI_RadarRangeM,
		       F2_LoopA, F2_LoopRc, GXGearRadarRank1);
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
	DrawStore(P);        // 🔴 v79 docs/63 §5: ストア（B で開閉・時間は止めない）
	DrawCaptureBanner(this, Canvas, P);   // 🔴 v72: 通常経路でも描く（C-24 の是正）
	DrawStatusPanel(P);
	DrawSessionBar(P);
	DrawRadar(P);
	DrawRanking(P);
	DrawActionBar(P);
	DrawWarnings(P);
	DrawShotGauge(P);    // v35 §3（docs/36）: スピードメーター型 射撃ゲージ
	DrawCrosshair(P);    // v35 §1: カーソル照準の照星（画面中央 = 弾の飛ぶ先の真実）
	DrawMarked(P);       // v58 §4c: MARKED の最小 HUD（縮むリング + 脈動音 + 文字）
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
static int32 GXGearGaugePos = 1;   // 0=中央下部 / 1=右下（既定）/ 2=左下 / 3=右中
static FAutoConsoleVariableRef CVarXGearGaugePos(
	TEXT("xgear.GaugePos"), GXGearGaugePos,
	TEXT("v40 §1 射撃ゲージの配置: 0=中央下部(旧) / 1=右下(既定) / 2=左下 / 3=右中"), ECVF_Cheat);

// 🔴 v79 / docs/63 §5: ストア。段への割り当て（並べ替え）を行う。
//   🔴 **開いている間も試合は進む**（時間を止めない）。
//   🔴 タグは増やさない — 出すのは**自機の段構成だけ**で、他機の情報は一切出さない。
void AXGearHUD::DrawStore(AXGearPawn* P)
{
	using namespace XGearTuning;
	if (!P || !P->bStoreOpen || !Canvas) { return; }
	UFont* F = GEngine->GetSmallFont();
	const float W = 300.f, RowH = 20.f;
	const float H = RowH * (V77::TierN + 2) + 12.f;
	const float X = Canvas->SizeX * 0.5f - W * 0.5f;
	const float Y = Canvas->SizeY * 0.28f;
	DrawRect(FLinearColor(FColor(10, 12, 18, 215)), X, Y, W, H);
	DrawText(TEXT("STORE  —  1〜6 選択 / Q・E 入替 / B 閉じる"),   // v88 §2: TierN=6 なのに 1〜5 と出ていた（同類の食い違い）
	         FLinearColor(FColor(255, 215, 120)), X + 10.f, Y + 6.f, F);
	DrawText(TEXT("（試合は進行中）"), FLinearColor(FColor(150, 160, 180)),
	         X + 10.f, Y + 6.f + RowH, F);
	for (int32 i = 0; i < V77::TierN; ++i)
	{
		const float RY = Y + 8.f + RowH * (i + 2);
		const bool bCur = (P->StoreCursor == i);
		const bool bUsable = (P->KsPtCur >= P->KsTierCostEff(i));
		if (bCur)
		{
			DrawRect(FLinearColor(FColor(40, 60, 90, 180)), X + 6.f, RY - 2.f, W - 12.f, RowH);
		}
		const FString Row = FString::Printf(TEXT("%s 段%d   %2dpt   %s"),
			bCur ? TEXT("▶") : TEXT("  "), i + 1, V77::TierCost[i],
			XGearKsTierName(P->KsTierKind[i]));
		DrawText(Row, FLinearColor(bUsable ? FColor(255, 235, 170) : FColor(120, 128, 145)),
		         X + 10.f, RY, F);
	}
}

void AXGearHUD::DrawShotGauge(AXGearPawn* P)
{
	using namespace XGearTuning;
	float CX = Canvas->SizeX * 0.5f, CY = Canvas->SizeY - 96.f;   // 0 = 中央下部
	switch (GXGearGaugePos)
	{
	case 1: CX = Canvas->SizeX - 150.f; CY = Canvas->SizeY - 150.f; break;   // 右下
	case 2: CX = 150.f;                 CY = Canvas->SizeY - 150.f; break;   // 左下
	case 3: CX = Canvas->SizeX - 120.f; CY = Canvas->SizeY * 0.5f;  break;   // 右中
	default: break;
	}
	const float R = 44.f;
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
		const float RP = R + 10.f;
		const float PtK = FMath::Clamp(P->KsPtCur / float(V77::TierCost[V77::TierN - 1]), 0.f, 1.f);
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
			const float F0 = FMath::Clamp(Cost / float(V77::TierCost[V77::TierN - 1]), 0.f, 1.f);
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
	DrawLine(CX - 9.f, CY, CX - 3.f, CY, C, 1.5f);
	DrawLine(CX + 3.f, CY, CX + 9.f, CY, C, 1.5f);
	DrawLine(CX, CY - 9.f, CX, CY - 3.f, C, 1.5f);
	DrawLine(CX, CY + 3.f, CX, CY + 9.f, C, 1.5f);
}
