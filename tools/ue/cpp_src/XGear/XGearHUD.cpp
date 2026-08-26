#include "XGearHUD.h"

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
#include "XGearGameMode.h"
#include "XGearMob.h"
#include "XGearOrb.h"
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
	const FString SL = FString::Printf(TEXT("%.0f"), P->Score);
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
void AXGearHUD::DrawGearSelect(AXGearPawn* P)
{
	if (!P || !Canvas)
	{
		return;
	}
	const bool bStartWin = GetWorld() && GetWorld()->GetTimeSeconds() < 8.f;
	if (!P->IsDying() && !bStartWin)
	{
		return;   // 待機中でも開始窓でもなければ出さない（プレイ中は非表示）
	}
	UFont* F = GEngine->GetSmallFont();
	const int32 N = FMath::Min(7, XGearProfiles::Num());
	const int32 Sel = FMath::Clamp(P->PendingProfileIdx, 0, N - 1);
	const XGearProfiles::FProfile& Cur = XGearProfiles::Get(Sel);

	// ---- パネル（v17 意匠: 暗い半透明・面取り枠・シアングロー）+ v42 §3 フレーム意匠（結晶の隅ブラケット）----
	const float PanW = 660.f, PanH = 384.f;
	const float X = Canvas->SizeX * 0.5f - PanW * 0.5f;
	const float Y = Canvas->SizeY * 0.15f;
	// §3a-4 奥行き: 背景を上下グラデ（濃→やや薄）の 2 段で重ね、面が「浮いて」見えるように
	DrawRect(FLinearColor(0.02f, 0.03f, 0.06f, 0.86f), X, Y, PanW, PanH);
	DrawRect(FLinearColor(0.05f, 0.08f, 0.14f, 0.35f), X, Y, PanW, 40.f);   // ヘッダ帯（層）
	DrawFrameLine(X, Y, PanW, PanH, CyanC(), 0.9f);
	// 🔴 v42 §3a-5 フレーム意匠 = 結晶のファセット（docs/42 §3b）: 四隅に L 字ブラケット（世界観のモチーフ）
	{
		const FLinearColor BCL(CyanC());   // FColor→FLinearColor（(FColor,float) コンストラクタは無い）
		const float L = 22.f;   // ブラケットの腕の長さ
		DrawRect(BCL, X - 1.f, Y - 1.f, L, 2.f);          DrawRect(BCL, X - 1.f, Y - 1.f, 2.f, L);
		DrawRect(BCL, X + PanW - L + 1.f, Y - 1.f, L, 2.f); DrawRect(BCL, X + PanW - 1.f, Y - 1.f, 2.f, L);
		DrawRect(BCL, X - 1.f, Y + PanH - 1.f, L, 2.f);     DrawRect(BCL, X - 1.f, Y + PanH - L + 1.f, 2.f, L);
		DrawRect(BCL, X + PanW - L + 1.f, Y + PanH - 1.f, L, 2.f); DrawRect(BCL, X + PanW - 1.f, Y + PanH - L + 1.f, 2.f, L);
	}
	// §3a-1 タイポグラフィ階層: 見出しは大フォント（名前・説明・数値と weight/size を変える）
	UFont* FL = GEngine->GetLargeFont() ? GEngine->GetLargeFont() : F;
	DrawText(P->IsDying() ? TEXT("次に乗る機体を選べ") : TEXT("機体を選べ"),
	         FLinearColor(FColor(230, 240, 255)), X + 16.f, Y + 9.f, FL);
	const float Remain = bStartWin ? (8.f - GetWorld()->GetTimeSeconds()) : P->DyingRemainSec();
	DrawText(FString::Printf(TEXT("残り %.0f 秒 — 数字キー 1〜%d / クリックで選択"),
	                         FMath::Max(0.f, Remain), N),
	         FLinearColor(FColor(150, 180, 210)), X + 16.f, Y + 30.f, F);

	// アクセント色（支配軸で色付け = 機体ごとに映えが違う。均衡は中立）
	FLinearColor Accent(0.55f, 0.8f, 1.4f);
	{
		const int32 mx = FMath::Max3(Cur.Speed, Cur.Net, Cur.Shot);
		if (Cur.Speed == mx && Cur.Net < mx && Cur.Shot < mx) { Accent = FLinearColor(0.35f, 1.6f, 0.6f); }
		else if (Cur.Net == mx && Cur.Speed < mx && Cur.Shot < mx) { Accent = FLinearColor(0.35f, 1.0f, 2.0f); }
		else if (Cur.Shot == mx && Cur.Speed < mx && Cur.Net < mx) { Accent = FLinearColor(2.0f, 0.9f, 0.35f); }
	}

	// ---- 中央: §2 高品質ヒーロー画像を優先。無ければライブ SceneCapture へフォールバック（+ 🔴）----
	const float PvX = X + 20.f, PvY = Y + 54.f, PvW = 300.f, PvH = 244.f;
	bool bHeroDrawn = false;
	if (Cur.Image != TEXT("-") && !Cur.Image.IsEmpty())
	{
		const FString TexPath = FString::Printf(
			TEXT("/Game/XGear/UI/GearSelect/T_%s.T_%s"), *Cur.Image, *Cur.Image);
		if (UTexture2D* Hero = LoadObject<UTexture2D>(nullptr, *TexPath))
		{
			if (Hero->GetResource())
			{
				FCanvasTileItem Tile(FVector2D(PvX, PvY), Hero->GetResource(),
				                     FVector2D(PvW, PvH), FLinearColor::White);
				Tile.BlendMode = SE_BLEND_Opaque;
				Canvas->DrawItem(Tile);
				bHeroDrawn = true;
			}
		}
	}
	// ライブ回転プレビュー（実メッシュ = 退行の可視化）: ヒーロー画像があれば**右下の小窓**、無ければ主描画。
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
		GearPreview->Ping(Accent, P->PreviewBodyMesh(), P->PreviewBodySpanM());
		if (UTextureRenderTarget2D* RT = GearPreview->GetRT())
		{
			if (RT->GetResource())
			{
				const float lw = bHeroDrawn ? 96.f : PvW;
				const float lh = bHeroDrawn ? 78.f : PvH;
				const float lx = bHeroDrawn ? (PvX + PvW - lw - 4.f) : PvX;
				const float ly = bHeroDrawn ? (PvY + PvH - lh - 4.f) : PvY;
				FCanvasTileItem Tile(FVector2D(lx, ly), RT->GetResource(),
				                     FVector2D(lw, lh), FLinearColor::White);
				Tile.BlendMode = SE_BLEND_Opaque;
				Canvas->DrawItem(Tile);
				if (bHeroDrawn) { DrawFrameLine(lx, ly, lw, lh, CyanC(), 0.6f); }
			}
		}
	}
	if (!bHeroDrawn && !bGearHeroMissLogged)
	{
		bGearHeroMissLogged = true;   // 🔴 欠落を silent にしない（画像キー "-" もライブ描画へ）
		UE_LOG(LogTemp, Warning,
		       TEXT("[UI] 🔴 機体選択ヒーロー画像なし: %s（画像キー=%s / T_ 未取込 or '-'）→ ライブ描画へフォールバック"),
		       *Cur.Name, *Cur.Image);
	}
	DrawFrameLine(PvX, PvY, PvW, PvH, Accent.ToFColor(true), 0.7f);

	// ---- 右: パラメータ（名 + 一行説明 + 3 軸 bar+数値+意味 + 合計 9）----
	const float ParX = X + 340.f, ParY = Y + 54.f;
	DrawText(FString::Printf(TEXT("%d  %s"), Sel + 1, *Cur.Name), Accent, ParX, ParY, F);
	DrawText(Cur.Desc, FLinearColor(FColor(205, 214, 228)), ParX, ParY + 22.f, F);
	const int32 Ax[3] = {Cur.Speed, Cur.Net, Cur.Shot};
	const TCHAR* AxName[3] = {TEXT("速度"), TEXT("ネット"), TEXT("射撃")};
	const TCHAR* AxMean[3] = {TEXT("最高速"), TEXT("浮上の速さ"), TEXT("弾の大きさと押し出し")};
	const FColor AxC[3] = {FColor(120, 220, 140), FColor(120, 200, 255), FColor(255, 180, 110)};
	for (int32 a = 0; a < 3; ++a)
	{
		const float ry = ParY + 54.f + a * 44.f;
		DrawText(FString::Printf(TEXT("%s %d"), AxName[a], Ax[a]), FLinearColor(AxC[a]), ParX, ry, F);
		for (int32 s = 0; s < 5; ++s)
		{
			DrawRect(FLinearColor(s < Ax[a] ? AxC[a] : FColor(50, 55, 65)),
			         ParX + 92.f + s * 24.f, ry + 2.f, 20.f, 12.f);
		}
		DrawText(AxMean[a], FLinearColor(FColor(145, 155, 170)), ParX, ry + 18.f, F);
	}
	DrawText(FString::Printf(TEXT("合計 %d（全機体 同じ = 課金で強くならない）"), Ax[0] + Ax[1] + Ax[2]),
	         FLinearColor(FColor(160, 200, 180)), ParX, ParY + 54.f + 3 * 44.f + 2.f, F);

	// ---- 下: 7 サムネ（名 + ミニ 3 軸バー・選択強調・ホバー/クリック）----
	const float TbY = Y + PanH - 54.f, TbW = (PanW - 40.f) / N, TbH = 46.f;
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	float MX = 0.f, MY = 0.f;
	bool bClickDown = false;
	if (PC) { PC->GetMousePosition(MX, MY); bClickDown = PC->IsInputKeyDown(EKeys::LeftMouseButton); }
	const bool bClickEdge = bClickDown && !bPrevGearClick;
	for (int32 i = 0; i < N; ++i)
	{
		const XGearProfiles::FProfile& Pr = XGearProfiles::Get(i);
		const float tx = X + 20.f + i * TbW;
		const bool bSel = (i == Sel);
		const bool bHover = (MX >= tx && MX < tx + TbW - 4.f && MY >= TbY && MY < TbY + TbH);
		DrawRect(FLinearColor(bSel ? FColor(90, 170, 255, 95)
		                           : (bHover ? FColor(70, 90, 120, 90) : FColor(20, 26, 36, 120))),
		         tx, TbY, TbW - 4.f, TbH);
		if (bSel) { DrawFrameLine(tx, TbY, TbW - 4.f, TbH, CyanC(), 0.9f); }
		DrawText(FString::Printf(TEXT("%d %s"), i + 1, *Pr.Name),
		         FLinearColor(bSel ? FColor(150, 210, 255) : FColor(190, 200, 215)),
		         tx + 6.f, TbY + 4.f, F);
		const int32 Mi[3] = {Pr.Speed, Pr.Net, Pr.Shot};
		const FColor MiC[3] = {FColor(120, 220, 140), FColor(120, 200, 255), FColor(255, 180, 110)};
		for (int32 a = 0; a < 3; ++a)
		{
			for (int32 s = 0; s < 5; ++s)
			{
				DrawRect(FLinearColor(s < Mi[a] ? MiC[a] : FColor(45, 50, 60)),
				         tx + 6.f + s * 7.f, TbY + 24.f + a * 6.f, 5.f, 4.f);
			}
		}
		// クリックで選択（押下エッジ 1 回のみ = ApplyProfile を連打しない）
		if (bClickEdge && bHover && i != P->PendingProfileIdx)
		{
			P->PendingProfileIdx = i;
			if (!P->IsDying()) { P->ApplyProfile(i, TEXT("選択画面クリック（即時）")); }
		}
	}
	bPrevGearClick = bClickDown;
	if (!bGearSelLogged)
	{
		bGearSelLogged = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[UI] 機体選択画面 v41 §3: SceneCapture プレビュー + 7 機サムネ + 3 軸(合計9)+説明 描画（選択=%s）"),
		       *Cur.Name);
	}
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
	// 🔴 v39 §0c 不具合42: 近接ブレード（V）のアイコンが**HUD に無かった** = Ric が「存在しない」と
	//   判断した一因（入力バインドは生きていた）。CD 満/展開中で状態を示す + v41.1 拒否明滅
	DrawActionIcon(X, Y, TEXT("V"), TEXT("近接刃"),
	               P->BladeMeleeCd <= 0.f ? 1.f : 1.f - P->BladeMeleeCd / XGearTuning::BLADE_MeleeCdSec,
	               P->BladeMeleeActiveT > 0.f, FColor(200, 240, 255), RejF(TEXT("V")), RR);
	X += S + G;
	// v35 docs/35: G = セムテックス（保持中のみ点灯 = 「光で満杯表示」）
	DrawActionIcon(X, Y, TEXT("G"), TEXT("ボム"),
	               P->bSemtexHeld ? 1.f : 0.f, P->SemtexChargeT > 0.f, FColor(235, 235, 235),
	               RejF(TEXT("G")), RR);
	X += S + G;
	DrawActionIcon(X, Y, TEXT("E"), TEXT("縄張り"),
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
	DrawActionIcon(X, Y, TEXT("B"), TEXT("ブレーキ"), 1.f, P->bHndBrake, FColor(200, 210, 230));
}

// ================= 中央下: 警告（R-3 の死守分） ======================================
void AXGearHUD::DrawWarnings(AXGearPawn* P)
{
	UFont* F = GEngine->GetSmallFont();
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
void AXGearHUD::DrawHUD()
{
	Super::DrawHUD();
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
	AXGearPawn* P = Cast<AXGearPawn>(Own);
	AActor* Lock = P ? P->GetLockTarget() : nullptr;

	// --- ネームプレート（docs/21 G-6: 種別色分け / v8.1: ロック対象は ▶名前◀） ---
	auto PlateName = [&](AActor* A, const FString& Name)
	{
		return (A == Lock) ? FString::Printf(TEXT("▶ %s ◀"), *Name) : Name;
	};
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (It->MobState == EMobState::Dead
			|| FVector::Dist2D(It->GetActorLocation(), Eye) / M2CM > VIS_NameplateRangeM)
		{
			continue;
		}
		FString Name = It->ModelKey;
		Name.RemoveFromStart(TEXT("MON_"));
		DrawPlate(It->GetActorLocation() + FVector(0, 0, 320.f), PlateName(*It, Name),
		          FColor(255, 160, 60), It->MobHpFrac());   // PE = 橙
	}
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
		DrawPlate(A->GetActorLocation() + FVector(0, 0, 180.f), PlateName(A, TEXT("ENEMY X-GEAR")),
		          WarnC(), A->HPn());                        // 敵機 = 赤（参考画像の表記）
	}
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (FVector::Dist2D(It->GetActorLocation(), Eye) / M2CM > VIS_NameplateRangeM * 1.6f)
		{
			continue;
		}
		const FVector PlateAt(It->GetActorLocation().X, It->GetActorLocation().Y,
		                      It->VisibleTopZCm() + 150.f);
		DrawPlate(PlateAt, PlateName(*It, TEXT("GUARDIAN")),
		          FColor(190, 110, 255), -1.f);              // Guardian = 紫・HP バー無し（不滅の圧）
	}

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
		return;
	}
	DrawStatusPanel(P);
	DrawSessionBar(P);
	DrawRadar(P);
	DrawRanking(P);
	DrawActionBar(P);
	DrawWarnings(P);
	DrawShotGauge(P);    // v35 §3（docs/36）: スピードメーター型 射撃ゲージ
	DrawCrosshair(P);    // v35 §1: カーソル照準の照星（画面中央 = 弾の飛ぶ先の真実）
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
	const float NAng = FMath::DegreesToRadians(A0 - Sweep * Heat);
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
