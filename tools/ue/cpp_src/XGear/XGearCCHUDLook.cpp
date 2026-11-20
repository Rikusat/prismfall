// XGearCCHUDLook — CORE CONQUEST の試合の HUD の見え（完成フェーズ 段 6 b・docs/89 §7・docs/88 §4 の 8 軸）。
//
//   🔴 切り替え = xgear.CCHudLook（既定 1 = この見え / 0 = 前の見え = 段 6 の定位置だけの版）。置く場所（docs/89 §7.1）は変えない = 大きさ・色・下地・並びだけ。
//   🔴 読む値は前と同じ器（配られた試合の状態・持ち主だけの計器・味方だけの器）。足した値 = 持ち主だけの計器の「状態の終わりの時刻」「復帰の時刻」（docs/86 §6）。
//   寸法は画面の比（docs/64: 固定 px を置かない）。批評役の 1 ラウンド目（tools/look/cc_final/crit/README.md）の「直すべき物」への答え:
//     ① 上中央 = 下地 + 点を大きく + 拠点の札  ② 状態 = 残り秒  ③ 当たりの数を大きく  ④ 被弾の向き = 太い弧  ⑤ 地図 = 盤面の形  ⑥ 倒された時の画  ⑦ 区切りの帯
#include "XGearCCHUD.h"
#include "XGearCCGameState.h"
#include "XGearCCBoard.h"
#include "XGearCCCfg.h"
#include "XGearCCFlow.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTeamState.h"
#include "XGearCCTuning.h"
#include "EngineUtils.h"
#include "Engine/Canvas.h"
#include "CanvasItem.h"
#include "Engine/Engine.h"

using namespace XGearCC;

namespace
{
	// Align: 0 = 左 / 1 = 中央 / 2 = 右
	float LText(UCanvas* C, UFont* F, float X, float Y, const FString& S, const FLinearColor& Col, float Scale, int32 Align = 0)
	{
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
		double TW = 0.0, TH = 0.0;
		C->StrLen(F, S, TW, TH);
		return float(TW) * Scale;
	}
	float LTextH(UCanvas* C, UFont* F, float Scale)
	{
		double TW = 0.0, TH = 0.0;
		C->StrLen(F, TEXT("Ag"), TW, TH);
		return float(TH) * Scale;
	}
	void LTile(UCanvas* C, float X, float Y, float W, float H, const FLinearColor& Col)
	{
		if (W <= 0.f || H <= 0.f) { return; }
		FCanvasTileItem Ti(FVector2D(X, Y), FVector2D(W, H), Col);
		Ti.BlendMode = SE_BLEND_Translucent;
		C->DrawItem(Ti);
	}
	void LLine(UCanvas* C, float X0, float Y0, float X1, float Y1, const FLinearColor& Col, float Th)
	{
		FCanvasLineItem Ln(FVector2D(X0, Y0), FVector2D(X1, Y1));
		Ln.SetColor(Col);
		Ln.LineThickness = Th;
		C->DrawItem(Ln);
	}
	FLinearColor Lift(const FLinearColor& C, float K)   // 白へ寄せる（字の色 = 下地の上で読める明るさ）
	{
		return FLinearColor(C.R + (1.f - C.R) * K, C.G + (1.f - C.G) * K, C.B + (1.f - C.B) * K, 1.f);
	}
	const FLinearColor Panel(0.02f, 0.03f, 0.06f, 0.56f);
	const FLinearColor Amber(1.f, 0.78f, 0.28f, 1.f);
	const FLinearColor Hot(1.f, 0.42f, 0.34f, 1.f);
}

const TCHAR* AXGearCCHUD::LookRoleGlyph(int32 R)
{
	static const TCHAR* G[5] = { TEXT("突"), TEXT("盾"), TEXT("癒"), TEXT("探"), TEXT("幻") };
	return G[FMath::Clamp(R, 0, 4)];
}

// ════ 上中央: 点（大きく・チームの色）・時計・点の棒・拠点の札 3 つ・終盤まで ════
void AXGearCCHUD::DrawLookTop(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team, Theirs = 1 - Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine), CT = XGearCCCfg::TeamColor(Theirs, Mine);
	const float Pw = W * 0.34f, Ph = H * 0.128f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.008f;
	LTile(Canvas, Px, Py, Pw, Ph, Panel);
	// 1 行目: 点 — 時計 — 点
	const float Rem = (G->MatchStartTime >= 0.f) ? G->Remaining() : G->MatchLengthSec;
	const bool bEndg = G->Phase == EXGearCCPhase::Endgame, bOver = G->Phase == EXGearCCPhase::Overtime;
	const FLinearColor ClockC = bOver ? Hot : (bEndg ? Amber : FLinearColor::White);
	const float Y1 = Py + H * 0.004f;
	LText(Canvas, F, W * 0.5f, Y1 + H * 0.008f, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, Sb * 1.9f, 1);
	LText(Canvas, F, W * 0.5f - W * 0.050f, Y1, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Mine))), Lift(CM, 0.35f), Sb * 2.7f, 2);
	LText(Canvas, F, W * 0.5f + W * 0.050f, Y1, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Theirs))), Lift(CT, 0.35f), Sb * 2.7f, 0);
	LText(Canvas, F, Px + W * 0.010f, Y1 + H * 0.014f, TEXT("味方"), Lift(CM, 0.55f), Sb * 1.05f, 0);
	LText(Canvas, F, Px + Pw - W * 0.010f, Y1 + H * 0.014f, TEXT("相手"), Lift(CT, 0.55f), Sb * 1.05f, 2);
	// 2 行目: 点の棒（勝利の点まで）
	const float Yb = Py + H * 0.058f, Bw = Pw * 0.5f - W * 0.014f, Bh = H * 0.006f;
	const float Tg = FMath::Max(1.f, G->TargetScore);
	LTile(Canvas, Px + W * 0.010f, Yb, Bw, Bh, FLinearColor(0.12f, 0.13f, 0.16f, 0.85f));
	LTile(Canvas, Px + W * 0.010f + Bw * (1.f - FMath::Clamp(G->Score(Mine) / Tg, 0.f, 1.f)), Yb, Bw * FMath::Clamp(G->Score(Mine) / Tg, 0.f, 1.f), Bh, FLinearColor(CM.R, CM.G, CM.B, 0.95f));   // 味方 = 中央へ向かって伸びる
	LTile(Canvas, W * 0.5f + W * 0.004f, Yb, Bw, Bh, FLinearColor(0.12f, 0.13f, 0.16f, 0.85f));
	LTile(Canvas, W * 0.5f + W * 0.004f, Yb, Bw * FMath::Clamp(G->Score(Theirs) / Tg, 0.f, 1.f), Bh, FLinearColor(CT.R, CT.G, CT.B, 0.95f));
	// 3 行目: 拠点の札（サブ 1・コア・サブ 2）= 持ち主の色・進み・争奪
	auto Chip = [&](float Xc, float Wc, const FString& Name, int8 Owner, int8 Cap, float Pg, bool bContest)
	{
		const float Yc = Py + H * 0.070f, Hc = H * 0.030f, X0 = Xc - Wc * 0.5f;
		const FLinearColor Base = Owner == Mine ? FLinearColor(CM.R * 0.55f, CM.G * 0.55f, CM.B * 0.55f, 0.85f) : (Owner == Theirs ? FLinearColor(CT.R * 0.55f, CT.G * 0.55f, CT.B * 0.55f, 0.85f) : FLinearColor(0.20f, 0.21f, 0.25f, 0.80f));
		LTile(Canvas, X0, Yc, Wc, Hc, Base);
		if (Cap >= 0 && Owner != Cap && Pg > 0.f)
		{
			const FLinearColor Cc = XGearCCCfg::TeamColor(Cap, Mine);
			LTile(Canvas, X0, Yc + Hc * 0.82f, Wc * FMath::Clamp(Pg, 0.f, 1.f), Hc * 0.18f, FLinearColor(Cc.R, Cc.G, Cc.B, 0.95f));
		}
		FString St = Owner == Mine ? TEXT("味方") : (Owner == Theirs ? TEXT("相手") : TEXT("中立"));
		FLinearColor Tc = FLinearColor::White;
		if (bContest) { St = TEXT("争奪"); Tc = Amber; LTile(Canvas, X0, Yc, Wc, H * 0.003f, Amber); }
		else if (Cap >= 0 && Owner != Cap) { St = FString::Printf(TEXT("%s %d%%"), Cap == Mine ? TEXT("味方") : TEXT("相手"), FMath::RoundToInt(Pg * 100.f)); }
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
		else if (bOver) { S = TEXT("延長 — 負けている側がコアの内部を離れると終わる"); C = Hot; }
		else if (bEndg) { S = TEXT("終盤 — 橋が倒れた・上からコアへ降りられる"); C = Amber; }
		else if (G->MatchStartTime >= 0.f && ToEnd > 0.f) { S = FString::Printf(TEXT("終盤まで %d:%02d"), FMath::FloorToInt(ToEnd) / 60, FMath::FloorToInt(ToEnd) % 60); if (ToEnd <= 20.f) { C = Amber; } }
		if (!S.IsEmpty()) { LText(Canvas, F, W * 0.5f, Py + H * 0.103f, S, C, Sb * 0.95f, 1); }
	}
	// 区切りの帯（開始・終盤・延長・決着）= 3 秒（決着は残す）
	if (LookSeenPhase != 255 && uint8(G->Phase) != LookSeenPhase)
	{
		LookBannerT = GetWorld()->GetTimeSeconds();
		LookBannerC = FLinearColor::White;
		if (G->Phase == EXGearCCPhase::Playing) { LookBanner = TEXT("試合開始 — コアの内部を取れ"); }
		else if (G->Phase == EXGearCCPhase::Endgame) { LookBanner = TEXT("終盤 — 橋が倒れる"); LookBannerC = Amber; }
		else if (G->Phase == EXGearCCPhase::Overtime) { LookBanner = TEXT("延長"); LookBannerC = Hot; }
		else if (G->Phase == EXGearCCPhase::Ended) { LookBanner = G->Winner == Mine ? TEXT("勝ち") : (G->Winner == Theirs ? TEXT("負け") : TEXT("引き分け")); LookBannerC = G->Winner == Mine ? Lift(CM, 0.4f) : Hot; }
		else { LookBanner.Reset(); }
		if (!LookBanner.IsEmpty()) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 区切りの帯: %s（t=%.1f）"), *LookBanner, G->Elapsed()); }
	}
	LookSeenPhase = uint8(G->Phase);
	const float Age = GetWorld()->GetTimeSeconds() - LookBannerT;
	const bool bStay = G->Phase == EXGearCCPhase::Ended;
	if (!LookBanner.IsEmpty() && (Age < 3.f || bStay) && XGearCCFlow::Stage() != XGearCCFlow::EStage::Result)
	{
		const float A = bStay ? 1.f : FMath::Clamp((3.f - Age) / 0.5f, 0.f, 1.f);
		LTile(Canvas, 0.f, H * 0.205f, W, H * 0.085f, FLinearColor(0.01f, 0.02f, 0.04f, 0.50f * A));
		LTile(Canvas, 0.f, H * 0.205f, W, H * 0.004f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.9f * A));
		LText(Canvas, F, W * 0.5f, H * 0.218f, LookBanner, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, A), Sb * 2.7f, 1);
	}
}

// 中央上の知らせの行（下地つき）
void AXGearCCHUD::DrawLookEvent(const FString& S, float Alpha)
{
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f), Sc = Sb * 1.35f;
	const float Tw = LTextW(Canvas, F, S, Sc), Th = LTextH(Canvas, F, Sc);
	LTile(Canvas, W * 0.5f - Tw * 0.5f - W * 0.008f, H * 0.146f, Tw + W * 0.016f, Th + H * 0.008f, FLinearColor(0.02f, 0.03f, 0.06f, 0.55f * Alpha));
	LText(Canvas, F, W * 0.5f, H * 0.150f, S, FLinearColor(1.f, 0.92f, 0.6f, Alpha), Sc, 1);
}

// ════ 左上 = 味方 3 機 / 左下 = 自機 / 下中央 = スキル 3 枠 + ブースト / 中央下 = 状態（残り秒）/ 倒された時 ════
void AXGearCCHUD::DrawLookSelf(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	const float Now = G->Now();
	auto Bar = [&](float X, float Y, float Bw, float Bh, float Frac, const FLinearColor& C)
	{
		LTile(Canvas, X - 1.f, Y - 1.f, Bw + 2.f, Bh + 2.f, FLinearColor(0.f, 0.f, 0.f, 0.55f));
		LTile(Canvas, X, Y, Bw, Bh, FLinearColor(0.12f, 0.13f, 0.16f, 0.85f));
		LTile(Canvas, X, Y, Bw * FMath::Clamp(Frac, 0.f, 1.f), Bh, C);
	};
	auto HpCol = [](float K) { return K > 0.5f ? FLinearColor(0.45f, 0.88f, 0.55f, 0.95f) : (K > 0.25f ? FLinearColor(1.f, 0.78f, 0.28f, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f)); };
	// ---- 左上: 味方 3 機 ----
	{
		const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine);
		TArray<AXGearCCPawn*> Al;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(MyTs && MyTs->Decoys.Contains(*It)) && It->MaxHP > 0.f) { Al.Add(*It); } }
		Al.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.NameTag < B.NameTag; });
		if (Al.Num() > 0) { LTile(Canvas, W * 0.008f, H * 0.020f, W * 0.165f, H * (0.012f + 0.052f * float(Al.Num())), Panel); }
		for (int32 i = 0; i < Al.Num(); ++i)
		{
			const AXGearCCPawn* A = Al[i];
			int32 Hp = -1;
			if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
			const float X0 = W * 0.014f, Y0 = H * (0.028f + 0.052f * float(i));
			const int32 Ri = FMath::Clamp(int32(A->RoleIdx), 0, RoleCount() - 1);
			LText(Canvas, F, X0, Y0, FString::Printf(TEXT("%s %s  %s"), LookRoleGlyph(Ri), Roles[Ri].Name, *A->NameTag), A->bDead ? FLinearColor(0.6f, 0.6f, 0.65f) : FLinearColor::White, Sb * 1.0f);
			if (A->bDead) { LText(Canvas, F, X0, Y0 + H * 0.024f, TEXT("撃破 — 復帰を待っている"), Hot, Sb * 0.9f); }
			else
			{
				const float K = Hp >= 0 ? float(Hp) / FMath::Max(1.f, A->MaxHP) : 0.f;
				Bar(X0, Y0 + H * 0.029f, W * 0.150f, H * 0.009f, K, K > 0.25f ? FLinearColor(CM.R, CM.G, CM.B, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f));
			}
		}
	}
	// ---- 左下: 自機 ----
	{
		const float X0 = W * 0.014f, Y0 = H * 0.842f;
		const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
		LTile(Canvas, W * 0.008f, Y0 - H * 0.008f, W * 0.205f, H * 0.150f, Panel);
		LText(Canvas, F, X0, Y0, FString::Printf(TEXT("%s %s  %s"), LookRoleGlyph(Ri), Roles[Ri].Name, *Me->NameTag), Lift(CM, 0.5f), Sb * 1.1f);
		if (Me->bDead)
		{
			LText(Canvas, F, X0, Y0 + H * 0.040f, TEXT("撃破された"), Hot, Sb * 1.5f);
		}
		else
		{
			const float K = Me->HP / FMath::Max(1.f, Me->MaxHP);
			const float Wn = LText(Canvas, F, X0, Y0 + H * 0.032f, FString::Printf(TEXT("%d"), FMath::CeilToInt(Me->HP)), K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f), Sb * 2.0f);
			LText(Canvas, F, X0 + Wn + W * 0.005f, Y0 + H * 0.047f, FString::Printf(TEXT("/ %d  HP"), FMath::RoundToInt(Me->MaxHP)), FLinearColor(0.8f, 0.85f, 0.92f), Sb * 1.0f);
			Bar(X0, Y0 + H * 0.080f, W * 0.192f, H * 0.016f, K, HpCol(K));
			const int32 Meter = Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN));
			const float MeterK = Me->RoleIdx == 1 ? float(Meter) / 2.f : float(Meter) / 100.f;
			Bar(X0, Y0 + H * 0.104f, W * 0.192f, H * 0.007f, MeterK, FLinearColor(0.45f, 0.75f, 1.f, 0.95f));
			LText(Canvas, F, X0, Y0 + H * 0.115f, FString::Printf(TEXT("%s %d"), Me->RoleIdx == 1 ? TEXT("壁の残り") : (Me->RoleIdx == 3 ? TEXT("飛行") : TEXT("EN")), Meter), FLinearColor(0.8f, 0.9f, 1.f), Sb * 0.95f);
		}
	}
	// ---- 下中央: ブースト（名前つき）+ スキル 3 枠 ----
	{
		static const TCHAR* Keys[3] = { TEXT("Q"), TEXT("E"), TEXT("F") };
		const float Bw = W * 0.108f, Bh = H * 0.064f, Gap = W * 0.006f, Tot = 3.f * Bw + 2.f * Gap;
		const float X0 = W * 0.5f - Tot * 0.5f, Y0 = H * 0.918f;
		if (Me->Move && Me->Move->HasBoost() && !Me->bDead)
		{
			const float BY = H * 0.900f, BH = H * 0.008f;
			const bool bLow = Me->Move->BoostMeter < Me->Move->BoostMinStart || Me->Move->bBoostLock;
			Bar(X0, BY, Tot, BH, Me->Move->BoostMeter, bLow ? FLinearColor(0.55f, 0.58f, 0.64f, 0.9f) : (Me->Move->bBoosting ? FLinearColor(1.f, 1.f, 1.f, 0.98f) : FLinearColor(0.80f, 0.86f, 1.0f, 0.92f)));
			LLine(Canvas, X0 + Tot * Me->Move->BoostMinStart, BY - 2.f, X0 + Tot * Me->Move->BoostMinStart, BY + BH + 2.f, FLinearColor(0.f, 0.f, 0.f, 0.8f), 1.f);
			LText(Canvas, F, X0 - W * 0.006f, BY - H * 0.008f, FString::Printf(TEXT("ブースト %d%%"), FMath::RoundToInt(Me->Move->BoostMeter * 100.f)), bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), Sb * 0.95f, 2);
		}
		for (int32 k = 0; k < 3; ++k)
		{
			const float Xk = X0 + float(k) * (Bw + Gap);
			const bool bUltReady = (k == 2 && Me->NetSkill.Ult >= 100);
			FString Why;
			bool bReady = false;
			if (Me->bDead) { Why = TEXT("撃破"); }
			else if (Me->StatusBits & 4) { Why = TEXT("封印"); }
			else if (Me->StatusBits & 1) { Why = TEXT("麻痺"); }
			else if (k == 2) { bReady = bUltReady; Why = bUltReady ? FString(TEXT("使える")) : FString::Printf(TEXT("奥の手 %d%%"), int32(Me->NetSkill.Ult)); }
			else if (Me->RoleIdx == 1 && k == 0) { bReady = Me->NetSkill.Charges > 0; Why = FString::Printf(TEXT("残り %d 回"), int32(Me->NetSkill.Charges)); }
			else
			{
				const float RemS = (k == 0 && Me->RoleIdx == 0) ? (Me->Move ? Me->Move->DashCdT : 0.f) : ((k == 0 ? Me->NetSkill.ReadyQ : Me->NetSkill.ReadyE) - Now);
				if (RemS > 0.05f) { Why = FString::Printf(TEXT("%.1f 秒"), RemS); }
				else { bReady = true; Why = TEXT("使える"); }
			}
			LTile(Canvas, Xk, Y0, Bw, Bh, bUltReady ? FLinearColor(0.34f, 0.28f, 0.08f, 0.80f) : (bReady ? FLinearColor(0.05f, 0.07f, 0.11f, 0.68f) : FLinearColor(0.03f, 0.04f, 0.06f, 0.50f)));
			if (bReady) { LTile(Canvas, Xk, Y0, Bw, H * 0.004f, bUltReady ? FLinearColor(1.f, 0.9f, 0.4f, 0.95f) : FLinearColor(0.85f, 0.92f, 1.f, 0.9f)); }
			if (k == 2 && !bUltReady) { LTile(Canvas, Xk, Y0 + Bh - H * 0.004f, Bw * FMath::Clamp(float(Me->NetSkill.Ult) / 100.f, 0.f, 1.f), H * 0.004f, FLinearColor(1.f, 0.9f, 0.4f, 0.8f)); }
			const float Kw = Bh * 0.42f;
			LTile(Canvas, Xk + Bw * 0.04f, Y0 + Bh * 0.14f, Kw, Kw, bReady ? FLinearColor(0.85f, 0.9f, 1.f, 0.9f) : FLinearColor(0.35f, 0.37f, 0.42f, 0.8f));
			LText(Canvas, F, Xk + Bw * 0.04f + Kw * 0.5f, Y0 + Bh * 0.13f, Keys[k], bReady ? FLinearColor(0.03f, 0.04f, 0.07f) : FLinearColor(0.75f, 0.78f, 0.84f), Sb * 1.0f, 1);
			LText(Canvas, F, Xk + Bw * 0.04f + Kw + W * 0.005f, Y0 + Bh * 0.12f, XGearCCFlow::RoleSkill(Me->RoleIdx, k), bReady ? FLinearColor::White : FLinearColor(0.72f, 0.75f, 0.82f), Sb * 0.9f);
			LText(Canvas, F, Xk + Bw * 0.04f, Y0 + Bh * 0.58f, Why, bUltReady ? FLinearColor(1.f, 0.9f, 0.4f) : (bReady ? FLinearColor(0.6f, 0.95f, 0.7f) : FLinearColor(0.85f, 0.88f, 0.95f)), Sb * 0.9f);
		}
	}
	// ---- 中央下: 状態（名前 + 残り秒）----
	if (!Me->bDead && Me->StatusBits != 0)
	{
		TArray<FString> Rows;
		auto Left = [&](float Until) { return Until - Now; };
		if (Me->StatusBits & 1) { const float L = Left(Me->NetSkill.StunUntil); Rows.Add(L > 0.05f ? FString::Printf(TEXT("麻痺  最長 %.1f 秒（舵とブーストが止まる）"), L) : FString(TEXT("麻痺（舵とブーストが止まる）"))); }
		if (Me->StatusBits & 2) { Rows.Add(TEXT("減速（ビームか区画の内に居る間）")); }
		if (Me->StatusBits & 4) { const float L = Left(Me->NetSkill.SealUntil); Rows.Add(L > 0.05f ? FString::Printf(TEXT("封印  %.1f 秒（スキルが使えない）"), L) : FString(TEXT("封印（スキルが使えない）"))); }
		if (Me->StatusBits & 8) { const float L = Left(Me->NetSkill.BreakUntil); Rows.Add(L > 0.05f ? FString::Printf(TEXT("破甲  %.1f 秒（受けるダメージ +25%%）"), L) : FString(TEXT("破甲（受けるダメージ +25%）"))); }
		const float Sc = Sb * 1.25f, Th = LTextH(Canvas, F, Sc);
		for (int32 i = 0; i < Rows.Num(); ++i)
		{
			const float Tw = LTextW(Canvas, F, Rows[i], Sc), Yr = H * 0.615f + float(i) * (Th + H * 0.012f);
			LTile(Canvas, W * 0.5f - Tw * 0.5f - W * 0.010f, Yr - H * 0.004f, Tw + W * 0.020f, Th + H * 0.008f, FLinearColor(0.10f, 0.06f, 0.01f, 0.62f));
			LTile(Canvas, W * 0.5f - Tw * 0.5f - W * 0.010f, Yr - H * 0.004f, W * 0.003f, Th + H * 0.008f, Amber);
			LText(Canvas, F, W * 0.5f, Yr, Rows[i], Amber, Sc, 1);
		}
		if (GetWorld()->GetTimeSeconds() - LookStatusLogT >= 1.f)
		{
			LookStatusLogT = GetWorld()->GetTimeSeconds();
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 状態の残り（持ち主だけ）: 欄 %d ｜ 麻痺の終わりまで %.1f・封印 %.1f・破甲 %.1f 秒"), int32(Me->StatusBits), Left(Me->NetSkill.StunUntil), Left(Me->NetSkill.SealUntil), Left(Me->NetSkill.BreakUntil));
		}
	}
	// ---- 倒された時: 帯 + 復帰までの秒 + 倒した相手 ----
	if (Me->bDead && G->Phase != EXGearCCPhase::Ended)
	{
		LTile(Canvas, 0.f, H * 0.345f, W, H * 0.165f, FLinearColor(0.05f, 0.01f, 0.01f, 0.52f));
		LTile(Canvas, 0.f, H * 0.345f, W, H * 0.004f, FLinearColor(Hot.R, Hot.G, Hot.B, 0.9f));
		LText(Canvas, F, W * 0.5f, H * 0.358f, TEXT("撃破された"), Hot, Sb * 2.6f, 1);
		const float RemR = Me->NetSkill.RespawnAt - Now;
		LText(Canvas, F, W * 0.5f, H * 0.422f, RemR > 0.05f ? FString::Printf(TEXT("復帰まで %.0f 秒 — 拠点から出る"), FMath::CeilToFloat(RemR)) : FString(TEXT("復帰を待っている")), FLinearColor::White, Sb * 1.5f, 1);
		for (int32 i = G->KillFeed.Num() - 1; i >= 0; --i)
		{
			const FXGearCCKillRow& K = G->KillFeed[i];
			if (K.Victim == Me->NameTag && Now - K.Time < 20.f)
			{
				LText(Canvas, F, W * 0.5f, H * 0.468f, FString::Printf(TEXT("倒した相手: %s"), *K.Killer), Lift(XGearCCCfg::TeamColor(1 - Mine, Mine), 0.4f), Sb * 1.2f, 1);
				break;
			}
		}
		if (GetWorld()->GetTimeSeconds() - LookDeadLogT >= 2.f)
		{
			LookDeadLogT = GetWorld()->GetTimeSeconds();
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
	const float Mw = W * 0.150f, Mh = Mw * float(Sz.Y / Sz.X), Mx = W * 0.992f - Mw, My = H * 0.985f - Mh;
	LTile(Canvas, Mx, My, Mw, Mh, FLinearColor(0.02f, 0.03f, 0.06f, 0.46f));
	const FLinearColor Edge(0.75f, 0.80f, 0.92f, 0.55f);
	LLine(Canvas, Mx, My, Mx + Mw, My, Edge, 1.f); LLine(Canvas, Mx, My + Mh, Mx + Mw, My + Mh, Edge, 1.f);
	LLine(Canvas, Mx, My, Mx, My + Mh, Edge, 1.f); LLine(Canvas, Mx + Mw, My, Mx + Mw, My + Mh, Edge, 1.f);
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
	// 道の線（盤面の形）= 薄く
	const FLinearColor Road(0.70f, 0.76f, 0.90f, 0.30f);
	auto Poly = [&](const TArray<FVector2D>& Pts, bool bClosed)
	{
		for (int32 i = 0; i + 1 < Pts.Num(); ++i) { const FVector2D A = ToMap(Pts[i]), Bq = ToMap(Pts[i + 1]); LLine(Canvas, A.X, A.Y, Bq.X, Bq.Y, Road, 1.f); }
		if (bClosed && Pts.Num() > 2) { const FVector2D A = ToMap(Pts.Last()), Bq = ToMap(Pts[0]); LLine(Canvas, A.X, A.Y, Bq.X, Bq.Y, Road, 1.f); }
	};
	for (const FXGearCCRoute& R : B->Routes) { Poly(R.Pts, false); }
	for (const FXGearCCRoute& R : B->Loops) { Poly(R.Pts, true); }
	// コア = 輪（持ち主の色・争奪 = 琥珀）
	const FLinearColor CoreC = G->bCoreContested ? Amber : (G->CoreOwner >= 0 ? XGearCCCfg::TeamColor(G->CoreOwner, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f));
	Ring(FVector2D::ZeroVector, B->ZoneRM, CoreC, 2.f);
	Dot(FVector2D::ZeroVector, 2.5f * Sb, CoreC);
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
			LText(Canvas, F, Q.X, Q.Y - H * 0.011f, FString::Printf(TEXT("%d"), Ks + 1), C, Sb * 0.8f, 1);
			++Ks;
		}
	}
	const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine);
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->Team == Mine && !It->bDead && It->MaxHP > 0.f && *It != Me) { Dot(It->MapXY(), 2.6f * Sb, XGearCCCfg::TeamColor(Mine, Mine)); }
	}
	if (MyTs) { for (const TObjectPtr<AXGearCCPawn>& E : MyTs->Spotted) { if (E) { Dot(E->MapXY(), 2.6f * Sb, XGearCCCfg::TeamColor(1 - Mine, Mine)); ++NSpot; } } }
	// 自機 = 白い矢（向き）
	{
		const FVector2D Q = ToMap(Me->MapXY());
		const float Yw = FMath::DegreesToRadians(Me->MapYawDeg());
		const FVector2D Fw(FMath::Cos(Yw), -FMath::Sin(Yw)), Rt(-Fw.Y, Fw.X);
		const float L = 6.f * Sb;
		const FVector2D Tip = Q + Fw * L, A = Q - Fw * (L * 0.6f) + Rt * (L * 0.6f), Bq = Q - Fw * (L * 0.6f) - Rt * (L * 0.6f);
		LLine(Canvas, Tip.X, Tip.Y, A.X, A.Y, FLinearColor::White, 2.f); LLine(Canvas, Tip.X, Tip.Y, Bq.X, Bq.Y, FLinearColor::White, 2.f); LLine(Canvas, A.X, A.Y, Bq.X, Bq.Y, FLinearColor::White, 2.f);
	}
	return NSpot;
}

// ════ 照準の周り: 被弾の向き = 太い弧（1.5 秒で消える）════
void AXGearCCHUD::DrawLookHitArc(float RelRad, float Age)
{
	const float H = Canvas->ClipY, W = Canvas->ClipX;
	const float A = FMath::Clamp(1.f - Age / 1.5f, 0.f, 1.f);
	const FLinearColor C(1.f, 0.30f, 0.25f, 0.35f + 0.65f * A);
	const float R = H * 0.165f, Half = FMath::DegreesToRadians(20.f);
	const FVector2D Cn(W * 0.5f, H * 0.5f);
	for (int32 Layer = 0; Layer < 2; ++Layer)
	{
		const float Rr = R + float(Layer) * H * 0.012f, Hf = Half * (Layer == 0 ? 1.f : 0.6f);
		for (int32 k = 0; k < 8; ++k)
		{
			const float A0 = RelRad - Hf + 2.f * Hf * float(k) / 8.f, A1 = RelRad - Hf + 2.f * Hf * float(k + 1) / 8.f;
			LLine(Canvas, Cn.X + FMath::Sin(A0) * Rr, Cn.Y - FMath::Cos(A0) * Rr, Cn.X + FMath::Sin(A1) * Rr, Cn.Y - FMath::Cos(A1) * Rr, C, H * (Layer == 0 ? 0.009f : 0.005f));
		}
	}
}
