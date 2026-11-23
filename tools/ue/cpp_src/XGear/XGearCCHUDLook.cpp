// XGearCCHUDLook — CORE CONQUEST の試合の HUD の見え（完成フェーズ 段 6 b・docs/89 §7・docs/92）。
//
//   🔴 切り替え = xgear.CCHudLook: 0 = 最初の見え（定位置だけ）/ 1 = 画面に直に描くまま大きさ・下地・残り秒を直した版 / 2 = UMG と UI 用の材の版（docs/92・既定）。
//   1 と 2 は同じ並びの関数を通る。違いは描く先: 1 = Canvas へ直に / 2 = 描く一覧（板・字・線）へ足して UXGearCCHudWidget が描く（切り子の板の材・にじまない字・計器）。
//   🔴 読む値は前と同じ器（配られた試合の状態・持ち主だけの計器・味方だけの器）。置く場所は docs/89 §7.1 のまま。寸法は画面の比（docs/64）。
#include "XGearCCHUD.h"
#include "XGearCCHudWidget.h"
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
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"   // p228: xgear.CCHudNamePx
#include "Engine/Texture2D.h"       // β P2: 部品の縦横の比

using namespace XGearCC;

// 🔴 p228（Ric 2026-11-23・docs/78 §5p-3・§5p-4）: 名札の字（味方と敵）= 細い書体・小さく。ほかの HUD の字の下限（LookMinPx）は変えない
static float GXGearCCHudNamePx = 15.f;
static FAutoConsoleVariableRef CVarXGearCCHudNamePx(TEXT("xgear.CCHudNamePx"), GXGearCCHudNamePx,
	TEXT("CC p228: 名札（機体の上の役の字と名前・味方と敵）の字の大きさ = 1080p の画素（em）。既定 15・下限 9。0 以下 = 前の書体（Regular）と前の大きさ（陰性対照）"));

namespace
{
	FXGearCCHudList* GL = nullptr;   // 0 以外 = 描く一覧へ足す（xgear.CCHudLook 2）/ 0 = Canvas へ直に描く
	const float KPx = 13.f;          // Canvas の倍率 1 の字 ≒ em 13 画素（一覧の字の大きさへの換算）
	float LookMinPx = 0.f;           // 一覧の字の下限（em の画素）= 画面の高さ × 0.0205（900 p で 18.5 = 字の高さ 13 px・docs/92 §3）。フレームの頭で置く

	// Align: 0 = 左 / 1 = 中央 / 2 = 右。返り値 = 字の幅（画素）
	float LText(UCanvas* C, UFont* F, float X, float Y, const FString& S, const FLinearColor& Col, float Scale, int32 Align = 0)
	{
		if (GL)
		{
			FXGearCCHudText T;
			T.Pos = FVector2f(X, Y); T.S = S; T.Px = FMath::Max(KPx * Scale, LookMinPx); T.Col = Col; T.Align = Align;
			GL->Texts.Add(T);
			return UXGearCCHudWidget::MeasurePx(S, T.Px).X;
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
		if (GL) { return UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx)).X; }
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
		if (GL) { FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 0; P.Tint = Col; GL->Plates.Add(P); return; }
		FCanvasTileItem Ti(FVector2D(X, Y), FVector2D(W, H), Col);
		Ti.BlendMode = SE_BLEND_Translucent;
		C->DrawItem(Ti);
	}
	void LLine(UCanvas* C, float X0, float Y0, float X1, float Y1, const FLinearColor& Col, float Th)
	{
		if (GL) { FXGearCCHudLine L; L.A = FVector2f(X0, Y0); L.B = FVector2f(X1, Y1); L.Col = Col; L.Th = Th; GL->Lines.Add(L); return; }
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
		FXGearCCHudPlate P;
		P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 1;
		P.Tint = FLinearColor(0.05f, 0.06f, 0.09f, 0.88f); P.EdgeCol = FLinearColor(0.85f, 0.92f, 1.0f, 0.30f);
		P.Fill = Frac; P.Ghost = FMath::Clamp(Ghost, 0.f, 1.f); P.FillCol = FillCol; P.Chamfer = 0.55f;
		P.EdgeW = FMath::Clamp(1.2f / FMath::Max(H, 1.f), 0.04f, 0.30f);
		GL->Plates.Add(P);
	}
	// ════ β P2（docs/94・xgear.CCHudLook 3）: Ric の UI の部品を描く手 = 一覧の板の種類 2〜5（UXGearCCHudWidget が描く）════
	bool GP = false;   // このフレームは部品の見え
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
	// 9 スライスの枠（余白 = tools/ui/xgear_ui_prep.py の SPEC と同じ数 = 変えるときは両方）。Axis 0 = 横に伸ばす / 1 = 縦に伸ばす
	void LNine(float X, float Y, float W, float H, const TCHAR* Id, const FVector4f& M, int32 Axis, const FLinearColor& Tint = FLinearColor::White, bool bOver = false)
	{
		if (!GL || W <= 0.f || H <= 0.f) { return; }
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 3; P.Tex = FName(Id); P.Margin = M; P.Axis = Axis; P.Tint = Tint;
		(bOver ? GL->Over : GL->Plates).Add(P);
	}
	// 紋章・印: 中心 (Cx, Cy)・一辺 S。TintK = チームの色へ付け替える強さ（0 = 絵の色のまま）
	void LIcon(float Cx, float Cy, float S, const TCHAR* Id, const FLinearColor& Team, float TintK, float Bright = 1.f, float Angle = 0.f, bool bOver = false, float Alpha = 1.f, float Shadow = 0.f)
	{
		if (!GL || S <= 0.f) { return; }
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
	// スキルの枠: 枠の見えの一辺 S（材は光の分だけ大きい四角 = 1.22 倍で描く）。Art = 絵の部品（NAME_None = 板と枠だけ）
	const float SkillPad = 1.22f;
	void LSkill(float X, float Y, float S, FName Art, float CdK, float Ready, float Flash, float Dim, float Sweep, float Ult)
	{
		if (!GL || S <= 0.f) { return; }
		const float Q = S * SkillPad;
		FXGearCCHudPlate P; P.Pos = FVector2f(X - (Q - S) * 0.5f, Y - (Q - S) * 0.5f); P.Size = FVector2f(Q, Q); P.Style = 5; P.Tex = Art;
		P.P0 = FMath::Clamp(CdK, 0.f, 1.f); P.P1 = Ready; P.P2 = FMath::Clamp(Flash, 0.f, 1.f); P.P3 = FMath::Clamp(Dim, 0.f, 1.f); P.Sweep = Sweep; P.Rainbow = Ult;
		P.Tint = FLinearColor(0.010f, 0.016f, 0.060f, 0.92f);   // 暗い藍の板（絵ごとの背景の板の形のばらつきを隠す = Ric の指示）
		P.EdgeCol = FLinearColor(0.80f, 0.93f, 1.0f, 1.0f);
		GL->Plates.Add(P);
	}
	// 光の点（焼き込みの光の点の代わり = 固定の大きさ・U52 の上下の辺の真ん中ほか）
	void LGlint(float Cx, float Cy, float W, float Alpha)
	{
		LTex(Cx - W * 0.5f, Cy - W * 0.125f, W, W * 0.25f, TEXT("Glint"), FLinearColor(1.f, 1.f, 1.f, Alpha));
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

// ════ 1 フレームの枠: 描く一覧を開く / 閉じて UMG のウィジェットへ渡す ════
void AXGearCCHUD::LookFrameBegin(bool bList)
{
	HudList.Reset();
	GL = bList ? &HudList : nullptr;
	LookMinPx = (bList && Canvas) ? Canvas->ClipY * 0.0205f : 0.f;
	bLookFrameOpen = bList;
	GP = bList && XGearCCCfg::HudLook() >= 3;   // 🔴 β P2: 部品の見え（docs/94）
}

void AXGearCCHUD::LookFrameEnd()
{
	GL = nullptr;
	if (!bLookFrameOpen)
	{
		if (HudW) { HudW->ClearList(); }   // 見えが 2 でない・HUD を描かない・試合でない = ウィジェットは空
		return;
	}
	bLookFrameOpen = false;
	APlayerController* PC = GetOwningPlayerController();
	if (!HudW && PC)
	{
		HudW = CreateWidget<UXGearCCHudWidget>(PC, UXGearCCHudWidget::StaticClass());
		if (HudW)
		{
			HudW->AddToViewport(-5);
			HudW->SetVisibility(ESlateVisibility::HitTestInvisible);
			// 🔴 β P2: 部品の見えなら、部品のテクスチャを先に全部読む（初めて描くフレームで 34 枚を同期で読まない）
			if (XGearCCCfg::HudLook() >= 3)
			{
				static const TCHAR* Ids[] = { TEXT("U11"), TEXT("U12"), TEXT("U13"), TEXT("U14"), TEXT("U15"), TEXT("U21"), TEXT("U22"), TEXT("U23"), TEXT("U24"), TEXT("U25"), TEXT("U26"),
				                              TEXT("U27"), TEXT("U28"), TEXT("U29"), TEXT("U41"), TEXT("U42"), TEXT("U43"), TEXT("U44"), TEXT("U45"), TEXT("U51"), TEXT("U52"), TEXT("U53_L"),
				                              TEXT("U53_R"), TEXT("U54"), TEXT("U55"), TEXT("U61"), TEXT("U62"), TEXT("U63"), TEXT("U64"), TEXT("U65"), TEXT("U71"), TEXT("U72"), TEXT("U73"), TEXT("Glint") };
				const double T0 = FPlatformTime::Seconds();
				for (const TCHAR* Id : Ids) { UXGearCCHudWidget::PartTex(FName(Id)); }
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-PARTS] 部品のテクスチャを先に読んだ: 在る %d・無い %d（%.1f ms）"), UXGearCCHudWidget::PartsLoaded(), UXGearCCHudWidget::PartsMissing(), (FPlatformTime::Seconds() - T0) * 1000.0);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] UMG のウィジェットを作った（xgear.CCHudLook 2・持ち主 %s・%s）"), *PC->GetName(), GetNetMode() == NM_Client ? TEXT("クライアント") : TEXT("親"));
		}
	}
	// 上に重なる画面（ロール選択・リザルト・抜ける確認・Tab の得点表 = Canvas）の間は、ウィジェットを空にする（UMG は Canvas の上に描かれる）
	const bool bOverlay = XGearCCFlow::Stage() == XGearCCFlow::EStage::RoleSelect || XGearCCFlow::Stage() == XGearCCFlow::EStage::Result || XGearCCFlow::LeaveConfirm()
	                      || (PC && PC->IsInputKeyDown(EKeys::Tab));
	const int32 NP = HudList.Plates.Num(), NT = HudList.Texts.Num(), NL = HudList.Lines.Num();
	if (HudW) { if (bOverlay) { HudW->ClearList(); } else { HudW->SetList(MoveTemp(HudList)); } }
	HudList.Reset();
	if (GetWorld() && GetWorld()->GetTimeSeconds() - LookUmgLogT >= 10.f)
	{
		LookUmgLogT = GetWorld()->GetTimeSeconds();
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] UMG: 板 %d・字 %d・線 %d（+ 地図の道の折れ線）｜ 材の動的インスタンス %d・UI 用の材 %s ｜ 上に重なる画面 %s"), NP, NT, NL,
		       HudW ? HudW->NumMids() : 0, (HudW && HudW->HasPlateMat()) ? TEXT("在る") : TEXT("まだ / 無い"), bOverlay ? TEXT("在る = 空にした") : TEXT("無い"));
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
		Tn.Pos = FVector2f(X, Y); Tn.S = S; Tn.Px = Px; Tn.Col = Col; Tn.Align = 1; Tn.Face = 1;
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
float AXGearCCHUD::LookTextW(const FString& S, float Scale) { return LTextW(Canvas, XGearCCCfg::HudFont(), S, Scale); }
float AXGearCCHUD::LookTextH(float Scale) { return LTextH(Canvas, XGearCCCfg::HudFont(), Scale); }
void AXGearCCHUD::LookTileAt(float X, float Y, float W, float H, const FLinearColor& Col, bool bPlate)
{
	if (bPlate) { LPlate(Canvas, X, Y, W, H, Col); } else { LTile(Canvas, X, Y, W, H, Col); }
}
bool AXGearCCHUD::LookIsList() const { return GL != nullptr; }
bool AXGearCCHUD::LookIsParts() const { return GL != nullptr && GP; }

// ════ 上中央: 点（大きく・チームの色）・時計・点の棒・拠点の札 3 つ・終盤まで ════
void AXGearCCHUD::DrawLookTop(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team, Theirs = 1 - Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine), CT = XGearCCCfg::TeamColor(Theirs, Mine);
	const float Pw = W * 0.34f, Ph = H * 0.128f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.008f;
	if (GP) { DrawPartsTop(Me, G); }   // 🔴 β P2: 部品の見え（帯 U53・時計・拠点の札・終盤まで）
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
		else if (G->Phase == EXGearCCPhase::Ended) { LookBanner = G->Winner == Mine ? TEXT("勝ち") : (G->Winner == Theirs ? TEXT("負け") : TEXT("引き分け")); LookBannerC = G->Winner == Mine ? Lift(CM, 0.6f) : Hot; }
		else { LookBanner.Reset(); }
		if (!LookBanner.IsEmpty()) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 区切りの帯: %s（t=%.1f）"), *LookBanner, G->Elapsed()); }
	}
	LookSeenPhase = uint8(G->Phase);
	const float Age = GetWorld()->GetTimeSeconds() - LookBannerT;
	const bool bStay = G->Phase == EXGearCCPhase::Ended;
	bLookBannerOn = !LookBanner.IsEmpty() && (Age < 3.f || bStay) && XGearCCFlow::Stage() != XGearCCFlow::EStage::Result;
	if (bLookBannerOn)
	{
		const float A = bStay ? 1.f : FMath::Clamp(FMath::Min(Age / 0.2f, (3.f - Age) / 0.5f), 0.f, 1.f);
		if (GP && bStay)
		{
			// 🔴 β P2: 決着 = 勝ち U72 / 負け U73 の帯（引き分けは負けの帯を淡く）+ 薄い全幅の暗がり（中央は覆わない = 上 3 分の 1）
			const bool bWin = G->Winner == Mine;
			const TCHAR* Bid = bWin ? TEXT("U72") : TEXT("U73");
			LTile(Canvas, 0.f, H * 0.150f, W, H * 0.200f, FLinearColor(0.01f, 0.015f, 0.04f, 0.42f));
			if (HasPart(Bid))
			{
				const float Bw = W * 0.40f, Bh = Bw / PartAR(Bid, 1.73f);
				LTex(W * 0.5f - Bw * 0.5f, H * 0.250f - Bh * 0.5f, Bw, Bh, Bid, FLinearColor(1.f, 1.f, 1.f, (G->Winner < 0) ? 0.55f : 1.f));
			}
			LText(Canvas, F, W * 0.5f, H * 0.192f, LookBanner, Lift(LookBannerC, 0.35f), Sb * 4.4f, 1);
			LText(Canvas, F, W * 0.5f, H * 0.296f, FString::Printf(TEXT("%d — %d"), FMath::FloorToInt(G->Score(Mine)), FMath::FloorToInt(G->Score(Theirs))), FLinearColor::White, Sb * 1.6f, 1);
		}
		else if (GP)
		{
			// 🔴 β P2: 開始・終盤・延長の帯 = 警告の帯 U55（9 スライス・字の幅に合わせる）。全幅の帯をやめた（中央の上を細く）
			const float Sc = Sb * 2.4f, Tw = LTextW(Canvas, F, LookBanner, Sc);
			const float Bh = H * 0.090f, Bw = FMath::Max(W * 0.30f, Tw + Bh * 2.4f), Bx = W * 0.5f - Bw * 0.5f, By = H * 0.212f;
			LPlate(Canvas, Bx + Bh * 0.35f, By + Bh * 0.22f, Bw - Bh * 0.70f, Bh * 0.56f, FLinearColor(0.01f, 0.02f, 0.05f, 0.72f * A), FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.f), 0.f);
			if (HasPart(TEXT("U55"))) { LNine(Bx, By, Bw, Bh, TEXT("U55"), FVector4f(0.16f, 0.5f, 0.16f, 0.5f), 0, FLinearColor(1.f, 1.f, 1.f, A)); }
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
	if (GP && HasPart(TEXT("U55")))
	{
		// 🔴 β P2（批評 1 の H）: 知らせも警告の帯 U55 の枠（字の幅に合わせる）
		const float Bh = Th + H * 0.026f, Bw = Tw + Bh * 1.9f;
		LTile(Canvas, W * 0.5f - Bw * 0.5f + Bh * 0.45f, Ye - H * 0.004f + Bh * 0.20f, Bw - Bh * 0.90f, Bh * 0.60f, FLinearColor(0.02f, 0.03f, 0.06f, 0.70f * Alpha));
		LNine(W * 0.5f - Bw * 0.5f, Ye - H * 0.008f, Bw, Bh, TEXT("U55"), FVector4f(0.16f, 0.5f, 0.16f, 0.5f), 0, FLinearColor(1.f, 1.f, 1.f, Alpha));
	}
	else { LPlate(Canvas, W * 0.5f - Tw * 0.5f - W * 0.010f, Ye, Tw + W * 0.020f, Th + H * 0.010f, FLinearColor(0.02f, 0.03f, 0.06f, 0.60f * Alpha), FLinearColor(1.f, 0.92f, 0.6f, 0.8f * Alpha), 0.30f); }
	LText(Canvas, F, W * 0.5f, Ye + H * 0.004f, S, FLinearColor(1.f, 0.92f, 0.6f, Alpha), Sc, 1);
}

// ════ 左上 = 味方 3 機 / 左下 = 自機 / 下中央 = スキル 3 枠 / 状態（残り秒）/ 倒された時 ════
void AXGearCCHUD::DrawLookSelf(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	if (GP) { DrawPartsSelf(Me, G); return; }   // 🔴 β P2: 部品の見え（味方 U54・自機 U52・スキル U51 + 絵・状態 U41〜U45）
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
				LText(Canvas, F, Xk + Bw * 0.34f, Y0 + Bh * 0.10f, XGearCCFlow::RoleSkill(Me->RoleIdx, k), bReady ? FLinearColor::White : FLinearColor(0.75f, 0.78f, 0.85f), Sb * 0.9f);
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
				LText(Canvas, F, Xk + Bw * 0.04f + Kw + W * 0.005f, Y0 + Bh * 0.12f, XGearCCFlow::RoleSkill(Me->RoleIdx, k), bReady ? FLinearColor::White : FLinearColor(0.72f, 0.75f, 0.82f), Sb * 0.9f);
				LText(Canvas, F, Xk + Bw * 0.04f, Y0 + Bh * 0.58f, k == 2 && !bUltReady && !Me->bDead && !(Me->StatusBits & 5) ? FString::Printf(TEXT("奥の手 %s"), *Why) : Why,
				      bUltReady ? FLinearColor(1.f, 0.9f, 0.4f) : (bReady ? FLinearColor(0.6f, 0.95f, 0.7f) : FLinearColor(0.85f, 0.88f, 0.95f)), Sb * 0.9f);
			}
		}
	}
	// ---- 状態（名前 + 残り秒）: 新しい見え = スキルの枠の上に短い札（自機を隠さない）/ 前 = 画面の中央下に行 ----
	if (!Me->bDead && Me->StatusBits != 0)
	{
		auto Left = [&](float Until) { return Until - Now; };
		struct FRow { FString S; int32 Kind; };
		TArray<FRow> Rows;
		if (Me->StatusBits & 1) { const float L = Left(Me->NetSkill.StunUntil); Rows.Add({ L > 0.05f ? (b2 ? FString::Printf(TEXT("麻痺 %.1f 秒・舵が効かない"), L) : FString::Printf(TEXT("麻痺  最長 %.1f 秒（舵とブーストが止まる）"), L)) : FString(TEXT("麻痺・舵が効かない")), 0 }); }
		if (Me->StatusBits & 2) { Rows.Add({ FString(b2 ? TEXT("減速・ビームか区画の内に居る間") : TEXT("減速（ビームか区画の内に居る間）")), 1 }); }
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
	const bool bMapFrame = GP && HasPart(TEXT("U61"));
	const float Fw = W * 0.170f, Fh = Fw / PartAR(TEXT("U61"), 1.f), Fx = W * 0.990f - Fw, Fy = H * 0.985f - Fh;
	const float HoleW = Fw * 0.80f, HoleH = Fh * 0.738f, Ar = float(Sz.Y / Sz.X);
	const float MwF = FMath::Min(HoleW, HoleH / FMath::Max(0.1f, Ar));
	const float Mw = bMapFrame ? MwF : W * 0.150f, Mh = Mw * Ar;
	const float Mx = bMapFrame ? Fx + Fw * 0.100f + (HoleW - Mw) * 0.5f : W * 0.992f - Mw;
	const float My = bMapFrame ? Fy + Fh * 0.166f + (HoleH - Mh) * 0.5f : H * 0.985f - Mh;
	const FLinearColor Edge(0.75f, 0.80f, 0.92f, 0.55f);
	if (bMapFrame)
	{
		// 暗い板 = 八角の穴に合わせた 3 本の帯（重ならない = 暗さが一様）。🔴 批評 1（役 C）: 1 枚の四角では角が八角の枠の外へはみ出した
		const float X0p = Fx + Fw * 0.090f, X1p = Fx + Fw * 0.910f, Y0p = Fy + Fh * 0.155f, Y1p = Fy + Fh * 0.915f, Cc = Fh * 0.17f;
		const FLinearColor Pc(0.012f, 0.020f, 0.050f, 0.70f);
		LTile(Canvas, X0p + Cc, Y0p, (X1p - X0p) - 2.f * Cc, Y1p - Y0p, Pc);
		LTile(Canvas, X0p, Y0p + Cc, Cc, (Y1p - Y0p) - 2.f * Cc, Pc);
		LTile(Canvas, X1p - Cc, Y0p + Cc, Cc, (Y1p - Y0p) - 2.f * Cc, Pc);
	}
	else if (GL) { LPlate(Canvas, Mx, My, Mw, Mh, FLinearColor(0.015f, 0.025f, 0.055f, 0.64f), EdgeLit, 0.08f); }
	else
	{
		LTile(Canvas, Mx, My, Mw, Mh, FLinearColor(0.02f, 0.03f, 0.06f, 0.46f));
		LLine(Canvas, Mx, My, Mx + Mw, My, Edge, 1.f); LLine(Canvas, Mx, My + Mh, Mx + Mw, My + Mh, Edge, 1.f);
		LLine(Canvas, Mx, My, Mx, My + Mh, Edge, 1.f); LLine(Canvas, Mx + Mw, My, Mx + Mw, My + Mh, Edge, 1.f);
	}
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
	if (!bMapFrame) { Dot(FVector2D::ZeroVector, 2.5f * Sb, CoreC); }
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
			if (bMapFrame) { LText(Canvas, F, Q.X + H * 0.021f, Q.Y - H * 0.024f, FString::Printf(TEXT("%d"), Ks + 1), Lift(C, 0.3f), Sb * 0.8f, 1); }   // β P2: 印の右上（印に重ねない）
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
		for (const TObjectPtr<AXGearCCPawn>& E : MyTs->Spotted)
		{
			if (!E) { continue; }
			if (GL) { Tri(E->MapXY(), 3.4f * Sb, XGearCCCfg::TeamColor(1 - Mine, Mine)); } else { Dot(E->MapXY(), 2.6f * Sb, XGearCCCfg::TeamColor(1 - Mine, Mine)); }
			++NSpot;
		}
	}
	// 自機 = 白い矢（向き）
	const bool bSelfPart = bMapFrame && HasPart(TEXT("U64"));
	if (!bSelfPart)
	{
		const FVector2D Q = ToMap(Me->MapXY());
		const float Yw = FMath::DegreesToRadians(Me->MapYawDeg());
		const FVector2D Fw2(FMath::Cos(Yw), -FMath::Sin(Yw)), Rt(-Fw2.Y, Fw2.X);
		const float L = 6.f * Sb;
		const FVector2D Tip = Q + Fw2 * L, A = Q - Fw2 * (L * 0.6f) + Rt * (L * 0.6f), Bq = Q - Fw2 * (L * 0.6f) - Rt * (L * 0.6f);
		LLine(Canvas, Tip.X, Tip.Y, A.X, A.Y, FLinearColor::White, 2.f); LLine(Canvas, Tip.X, Tip.Y, Bq.X, Bq.Y, FLinearColor::White, 2.f); LLine(Canvas, A.X, A.Y, Bq.X, Bq.Y, FLinearColor::White, 2.f);
	}
	if (bMapFrame)
	{
		// 🔴 β P2: 枠と印は道の折れ線と線の上（一覧の Over）。順 = 枠 → コア → サブ拠点 → 自機
		LTex(Fx, Fy, Fw, Fh, TEXT("U61"), FLinearColor::White, 0.f, true);
		const float Sk = H * 0.032f;   // 印の大きさ（1080p で 35 px）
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
//   部品が届いていない所（U30〜U40・U46 = オペレーターとジャマーのスキル・特性・飛行）は、今の線と面の形のまま（スキルの枠の中に線の印）。
//   光る線・計器の満ち引き・暗いガラスの板 = UI の材（M_CC_UI_Plate）。紋章・印 = 明るさからチームの色を付ける材（M_CC_UI_Icon）。
// ════════════════════════════════════════════════════════════════════════════════════════════════
namespace
{
	const TCHAR* RoleEmblem(int32 R)
	{
		static const TCHAR* E[5] = { TEXT("U11"), TEXT("U12"), TEXT("U13"), TEXT("U14"), TEXT("U15") };
		return E[FMath::Clamp(R, 0, 4)];
	}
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
	const bool bBand = HasPart(TEXT("U53_L")) && HasPart(TEXT("U53_R"));
	// ---- 帯（U53 = 左右の半分を 9 スライスで横に伸ばす。真ん中の紋章の口・両端の飾りは伸ばさない）----
	//   測り（tools/ui/xgear_ui_prep.py）: 翼の中 = 帯の高さの 42〜83% / 紋章の口 = 高さの 30〜57%（真ん中）/ 半分の絵の余白 = 端 0.17・紋章 0.26
	const float Bw = W * 0.38f, Bh = H * 0.095f, Bx = W * 0.5f - Bw * 0.5f, By = 0.f;
	const float HalfAr = PartAR(TEXT("U53_L"), 1.517f);
	const float EndW = 0.17f * HalfAr * Bh, Ex = 0.26f * HalfAr * Bh;   // 端の飾りの幅・紋章の半分の幅（画面の画素）
	const float Iy0 = By + Bh * 0.42f, Iy1 = By + Bh * 0.83f;
	const float Lx0 = Bx + EndW * 0.55f, Lx1 = W * 0.5f - Ex * 0.55f, Rx0 = W * 0.5f + Ex * 0.55f, Rx1 = Bx + Bw - EndW * 0.55f;
	// 時計の板（帯の下・紋章の下の尖りの裏 = 帯より先に描く）
	const float Cw = W * 0.086f, Chh = H * 0.050f, Cy = By + Bh * 0.86f;   // 批評 1: 時計が得点と一組に読めない・補足の 2 倍に届かない → 大きく・紋章の下の尖りに付ける
	const bool bU55 = HasPart(TEXT("U55"));   // 🔴 批評 1 の H（2 人とも）: 時計と拠点の札も部品の枠へ（平たい札と結晶の枠が混ざる = 寄せ集め）
	if (bU55)
	{
		LTile(Canvas, W * 0.5f - Cw * 0.5f + Chh * 0.30f, Cy + Chh * 0.18f, Cw - Chh * 0.60f, Chh * 0.64f, FLinearColor(0.012f, 0.02f, 0.05f, 0.82f));
		LNine(W * 0.5f - Cw * 0.5f - Chh * 0.35f, Cy, Cw + Chh * 0.70f, Chh, TEXT("U55"), FVector4f(0.16f, 0.5f, 0.16f, 0.5f), 0);
	}
	else { LPlate(Canvas, W * 0.5f - Cw * 0.5f, Cy, Cw, Chh, FLinearColor(0.012f, 0.02f, 0.05f, 0.80f), FLinearColor(0.85f, 0.92f, 1.0f, 0.45f), 0.30f); }
	// 翼の中の暗いガラス + チームの色を薄く（字の下地 = docs/92 §4）
	LTile(Canvas, Lx0, Iy0, Lx1 - Lx0, Iy1 - Iy0, FLinearColor(0.012f, 0.02f, 0.05f, 0.70f));
	LTile(Canvas, Rx0, Iy0, Rx1 - Rx0, Iy1 - Iy0, FLinearColor(0.012f, 0.02f, 0.05f, 0.70f));
	LTile(Canvas, Lx0, Iy0, Lx1 - Lx0, Iy1 - Iy0, FLinearColor(CM.R * 0.25f, CM.G * 0.25f, CM.B * 0.25f, 0.30f));
	LTile(Canvas, Rx0, Iy0, Rx1 - Rx0, Iy1 - Iy0, FLinearColor(CT.R * 0.25f, CT.G * 0.25f, CT.B * 0.25f, 0.30f));
	// 点の棒（勝利の点まで）= 翼の中の下の辺に沿う
	const float Tg = FMath::Max(1.f, G->TargetScore), Gh = H * 0.006f, Gy = Iy1 - Gh - H * 0.004f;
	LGauge(Canvas, Lx0 + W * 0.004f, Gy, (Lx1 - Lx0) - W * 0.008f, Gh, G->Score(Mine) / Tg, FLinearColor(CM.R, CM.G, CM.B, 0.95f));
	LGauge(Canvas, Rx0 + W * 0.004f, Gy, (Rx1 - Rx0) - W * 0.008f, Gh, G->Score(Theirs) / Tg, FLinearColor(CT.R, CT.G, CT.B, 0.95f));
	if (bBand)
	{
		LNine(Bx, By, Bw * 0.5f, Bh, TEXT("U53_L"), FVector4f(0.17f, 0.5f, 0.26f, 0.5f), 0);
		LNine(W * 0.5f, By, Bw * 0.5f, Bh, TEXT("U53_R"), FVector4f(0.26f, 0.5f, 0.17f, 0.5f), 0);
	}
	else { LPlate(Canvas, Bx, By + Bh * 0.30f, Bw, Bh * 0.60f, FLinearColor(0.f, 0.f, 0.f, 0.f), EdgeLit, 0.16f); }   // 帯の部品が無い = 細い縁だけ
	// 紋章の口 = コアの印（持ち主の色・争奪 = 琥珀・中立 = 白）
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
	const float YcC = Cy + Chh + H * 0.004f, Hc = H * (bU55 ? 0.040f : 0.030f), CwC = W * 0.112f;
	auto Chip = [&](float Xc, const FString& Name, int8 Own, int8 Cap, float Pg, bool bContest)
	{
		const float X0 = Xc - CwC * 0.5f, Kc = 0.38f;
		const FLinearColor Base = Own == Mine ? FLinearColor(CM.R * Kc, CM.G * Kc, CM.B * Kc, 0.92f) : (Own == Theirs ? FLinearColor(CT.R * Kc, CT.G * Kc, CT.B * Kc, 0.92f) : FLinearColor(0.09f, 0.10f, 0.13f, 0.90f));
		const FLinearColor BaseC = bContest ? FLinearColor(0.42f, 0.30f, 0.06f, 0.88f) : Base;
		const bool bCap = Cap >= 0 && Own != Cap && Pg > 0.f && !bContest;
		const FLinearColor Cc = bCap ? XGearCCCfg::TeamColor(Cap, Mine) : FLinearColor(0.f, 0.f, 0.f, 0.f);
		const FLinearColor Ec = bContest ? Amber : (Own == Mine ? Lift(CM, 0.5f) : (Own == Theirs ? Lift(CT, 0.5f) : EdgeLit));
		if (bU55)
		{
			// 札の中 = 持ち主の色の板（満ち = 制圧の進み）・枠 = U55（両端の結晶の飾り）
			LPlate(Canvas, X0 + Hc * 0.40f, YcC + Hc * 0.20f, CwC - Hc * 0.80f, Hc * 0.60f, BaseC, FLinearColor(Ec.R, Ec.G, Ec.B, 0.f), 0.f, -1.f, 0.f, bCap ? Pg : 0.f, FLinearColor(Cc.R * 0.8f, Cc.G * 0.8f, Cc.B * 0.8f, 0.85f));
			LNine(X0, YcC, CwC, Hc, TEXT("U55"), FVector4f(0.16f, 0.5f, 0.16f, 0.5f), 0, bContest ? FLinearColor(1.f, 0.85f, 0.5f, 1.f) : FLinearColor::White);
		}
		else { LPlate(Canvas, X0, YcC, CwC, Hc, BaseC, FLinearColor(Ec.R, Ec.G, Ec.B, 0.9f), 0.30f, -1.f, 0.f, bCap ? Pg : 0.f, FLinearColor(Cc.R * 0.8f, Cc.G * 0.8f, Cc.B * 0.8f, 0.85f)); }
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

void AXGearCCHUD::LookNineAt(float X, float Y, float W, float H, const TCHAR* Id)
{
	// 余白 = tools/ui/xgear_ui_prep.py の SPEC と同じ（U55 = 端 0.16・U54 = 顔の窓 0.34 / 右 0.16・U52 = 0.30）
	const FVector4f M = FCString::Strcmp(Id, TEXT("U54")) == 0 ? FVector4f(0.34f, 0.5f, 0.16f, 0.5f) : (FCString::Strcmp(Id, TEXT("U52")) == 0 ? FVector4f(0.30f, 0.5f, 0.30f, 0.5f) : FVector4f(0.16f, 0.5f, 0.16f, 0.5f));
	LNine(X, Y, W, H, Id, M, 0);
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
	// ---- 左上: 味方 3 機 = 札 U54（左の窓 = 役の紋章・右の窓 = 名前と HP の棒）----
	{
		const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine);
		TArray<AXGearCCPawn*> Al;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(MyTs && MyTs->Decoys.Contains(*It)) && It->MaxHP > 0.f) { Al.Add(*It); } }
		Al.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.NameTag < B.NameTag; });
		const bool bCard = HasPart(TEXT("U54"));
		const float Ch = H * 0.066f, Cw = W * 0.200f, X0 = W * 0.008f, Nat = PartAR(TEXT("U54"), 2.735f) * Ch;   // 測り: 顔の窓 x 0.072〜0.294・y 0.214〜0.803 / 名前の窓 x 0.328〜0.934・y 0.274〜0.752（元の幅の比）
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
			if (bCard) { LNine(X0, Y0, Cw, Ch, TEXT("U54"), FVector4f(0.34f, 0.5f, 0.16f, 0.5f), 0, FLinearColor(Dk, Dk, Dk * 1.05f, A->bDead ? 0.75f : 1.f)); }
			else { LPlate(Canvas, X0, Y0, Cw, Ch, Panel, EdgeLit, 0.10f); }
			if (HasPart(RoleEmblem(Ri))) { LIcon((Px0 + Px1) * 0.5f, (Py0 + Py1) * 0.5f, FMath::Min(Px1 - Px0, Py1 - Py0) * 1.10f, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.55f : 1.1f); }   // 批評 1（役 B）: 0.55 では 5 つの紋章が同じ青に見えた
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
	// ---- 左下: 自機 = 枠 U52（9 スライス・横に伸ばす）+ 暗いガラスの板 + 役の紋章 + HP・計器。上下の辺の真ん中の光の点 = 光の部品（焼き込みの点は消した）----
	{
		const float Fx = W * 0.008f, Fht = H * 0.228f, Fy = H * 0.986f - Fht, Fwid = W * 0.215f, Nat = PartAR(TEXT("U52"), 1.636f) * Fht;   // 測り: 内側 x 0.076〜0.926・y 0.147〜0.863（元の幅の比）
		const bool bFrame = HasPart(TEXT("U52"));
		LPlate(Canvas, Fx + Nat * 0.050f, Fy + Fht * 0.115f, Fwid - Nat * 0.100f, Fht * 0.775f, Panel, FLinearColor(CM.R, CM.G, CM.B, 0.f), 0.10f);
		if (bFrame)
		{
			LNine(Fx, Fy, Fwid, Fht, TEXT("U52"), FVector4f(0.30f, 0.5f, 0.30f, 0.5f), 0);
			const float Pu = 0.78f + 0.12f * FMath::Sin(Rt * 1.3f);   // ゆっくり（目に優しい = 1 秒に 0.2 回）
			LGlint(Fx + Fwid * 0.5f, Fy + Fht * 0.052f, Fwid * 0.30f, Pu);
			LGlint(Fx + Fwid * 0.5f, Fy + Fht * 0.948f, Fwid * 0.30f, Pu);
		}
		else { LPlate(Canvas, Fx, Fy, Fwid, Fht, FLinearColor(0.f, 0.f, 0.f, 0.f), FLinearColor(CM.R, CM.G, CM.B, 0.8f), 0.12f); }
		const float X0 = Fx + Nat * 0.085f + W * 0.003f, Xr = Fx + Fwid - Nat * 0.085f - W * 0.003f, Y0 = Fy + Fht * 0.155f;
		const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
		const float E = H * 0.038f;
		float Xn = X0;
		if (HasPart(RoleEmblem(Ri))) { LIcon(X0 + E * 0.5f, Y0 + E * 0.42f, E * 1.05f, RoleEmblem(Ri), CM, 0.30f, 1.15f); Xn = X0 + E + W * 0.004f; }
		LText(Canvas, F, Xn, Y0 + E * 0.42f - LTextH(Canvas, F, Sb * 1.1f) * 0.5f, FString::Printf(TEXT("%s  %s"), Roles[Ri].Name, *Me->NameTag), Lift(CM, 0.5f), Sb * 1.1f);
		if (Me->bDead) { LookHpGhost = 0.f; }
		else
		{
			const float K = Me->HP / FMath::Max(1.f, Me->MaxHP);
			LookHpGhost = (K >= LookHpGhost) ? K : FMath::Max(K, LookHpGhost - Dt * 0.6f);
			const float Wn = LText(Canvas, F, X0, Y0 + H * 0.038f, FString::Printf(TEXT("%d"), FMath::CeilToInt(Me->HP)), K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f), Sb * 2.0f);
			LText(Canvas, F, X0 + Wn + W * 0.005f, Y0 + H * 0.054f, FString::Printf(TEXT("/ %d  HP"), FMath::RoundToInt(Me->MaxHP)), FLinearColor(0.8f, 0.85f, 0.92f), Sb * 1.0f);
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
			const float Lw = W * 0.046f, Xg = X0 + Lw, Gw = (Xr - X0) - Lw - W * 0.032f;
			LText(Canvas, F, X0, Y0 + H * 0.100f, MeterName, FLinearColor(0.8f, 0.9f, 1.f), Sb * 0.95f);
			LGauge(Canvas, Xg, Y0 + H * 0.106f, Gw, H * 0.010f, MeterK, FLinearColor(0.45f, 0.75f, 1.f, 0.95f));
			LText(Canvas, F, Xr, Y0 + H * 0.100f, FString::Printf(TEXT("%d"), Meter), FLinearColor(0.9f, 0.95f, 1.f), Sb * 0.95f, 2);
			if (Me->Move && Me->Move->HasBoost())
			{
				const bool bLow = Me->Move->BoostMeter < Me->Move->BoostMinStart || Me->Move->bBoostLock;
				LText(Canvas, F, X0, Y0 + H * 0.126f, TEXT("ブースト"), bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), Sb * 0.95f);
				LGauge(Canvas, Xg, Y0 + H * 0.132f, Gw, H * 0.010f, Me->Move->BoostMeter, bLow ? FLinearColor(0.55f, 0.58f, 0.64f, 0.9f) : (Me->Move->bBoosting ? FLinearColor(1.f, 1.f, 1.f, 0.98f) : FLinearColor(0.80f, 0.86f, 1.0f, 0.92f)));
				LLine(Canvas, Xg + Gw * Me->Move->BoostMinStart, Y0 + H * 0.130f, Xg + Gw * Me->Move->BoostMinStart, Y0 + H * 0.144f, FLinearColor(0.f, 0.f, 0.f, 0.9f), 1.5f);
				LText(Canvas, F, Xr, Y0 + H * 0.126f, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Me->Move->BoostMeter * 100.f)), FLinearColor(0.9f, 0.95f, 1.f), Sb * 0.95f, 2);
			}
		}
	}
	// ---- 下中央: スキル 3 枠 = 枠 U51 1 枚 + 暗い藍の板 + 絵（U21〜）+ 再使用の扇 + 使える光（材）。絵が無い役 = 線の印（前の形）----
	{
		static const TCHAR* Keys[3] = { TEXT("Q"), TEXT("E"), TEXT("F") };
		const float S = H * 0.100f, Pitch = W * 0.112f, Ys = H * 0.824f;   // 最初の版（0.088）は小さく画面の下で散って見えた
		const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, 4);
		for (int32 k = 0; k < 3; ++k)
		{
			const float Xc = W * 0.5f + float(k - 1) * Pitch, Xs = Xc - S * 0.5f;
			const bool bUltReady = (k == 2 && Me->NetSkill.Ult >= 100);
			FString Why;
			bool bReady = false;
			float CdK = 0.f;
			bool bSec = false;
			FLinearColor WhyC = FLinearColor(0.95f, 0.97f, 1.f);
			if (Me->bDead) { Why = TEXT(""); }
			else if (Me->StatusBits & 4) { Why = TEXT("封印"); WhyC = StatCol[2]; }
			else if (Me->StatusBits & 1) { Why = TEXT("麻痺"); WhyC = StatCol[0]; }
			else if (k == 2) { bReady = bUltReady; CdK = float(Me->NetSkill.Ult) / 100.f; Why = bUltReady ? FString() : FString::Printf(TEXT("%d%%"), int32(Me->NetSkill.Ult)); WhyC = FLinearColor(1.f, 0.9f, 0.55f); }
			else if (Me->RoleIdx == 1 && k == 0) { bReady = Me->NetSkill.Charges > 0; if (!bReady) { Why = TEXT("0"); bSec = true; } }   // 批評 1: 0 回でも絵が明るい = 押せると読み違える → 暗く + 0
			else
			{
				const float RemS = (k == 0 && Me->RoleIdx == 0) ? (Me->Move ? Me->Move->DashCdT : 0.f) : ((k == 0 ? Me->NetSkill.ReadyQ : Me->NetSkill.ReadyE) - Now);
				if (RemS > LookCdPrev[k] + 0.5f) { LookCdTotal[k] = RemS; }
				LookCdPrev[k] = RemS;
				if (RemS > 0.05f) { Why = FString::Printf(TEXT("%.1f"), RemS); bSec = true; CdK = LookCdTotal[k] > 0.1f ? FMath::Clamp(1.f - RemS / LookCdTotal[k], 0.f, 1.f) : 0.f; }
				else { bReady = true; }
			}
			if (bReady && !bLookPrevReady[k]) { LookReadyT[k] = Rt; }
			bLookPrevReady[k] = bReady;
			const float Since = Rt - LookReadyT[k];
			const float Flash = (bReady && Since < 0.35f) ? (1.f - Since / 0.35f) : 0.f;
			float Sweep = -1.f;
			if (bUltReady) { Sweep = FMath::Fmod(Rt, 1.8f) / 1.8f * 1.6f - 0.3f; }
			else if (bReady && Since < 0.35f) { Sweep = Since / 0.35f * 1.4f - 0.2f; }
			const float Dim = (Me->bDead || (Me->StatusBits & 5)) ? 0.75f : ((Me->RoleIdx == 1 && k == 0 && Me->NetSkill.Charges == 0) ? 0.6f : 0.f);
			const FString ArtId = FString::Printf(TEXT("U%d"), 21 + Ri * 3 + k);
			const bool bArt = HasPart(*ArtId);
			LSkill(Xs, Ys, S, bArt ? FName(*ArtId) : NAME_None, (!bReady && CdK > 0.f) ? CdK : 0.f, bReady ? 1.f : 0.f, Flash, Dim, Sweep, bUltReady ? 1.f : 0.f);
			if (!bArt)
			{
				const FLinearColor Ic = bUltReady ? FLinearColor(1.f, 0.92f, 0.5f) : (bReady ? FLinearColor(0.92f, 0.97f, 1.f) : FLinearColor(0.55f, 0.6f, 0.68f));
				SkillGlyph(Canvas, Ri, k, Xc, Ys + S * 0.5f, S * 0.27f, Ic, H / 450.f);   // 部品が届いていない = 前の線の印（枠と板は部品）
			}
			// 真ん中の字: 再使用の残り秒（大きく）/ 封印・麻痺 / 奥の手のたまり
			if (!Why.IsEmpty())
			{
				const float Sw = Sb * (bSec ? 1.55f : 1.15f), Tw = LTextW(Canvas, F, Why, Sw), Tht = LTextH(Canvas, F, Sw);
				LTile(Canvas, Xc - Tw * 0.5f - W * 0.004f, Ys + S * 0.5f - Tht * 0.5f, Tw + W * 0.008f, Tht, FLinearColor(0.f, 0.f, 0.02f, 0.45f));
				LText(Canvas, F, Xc, Ys + S * 0.5f - Tht * 0.5f, Why, WhyC, Sw, 1);
			}
			if (Me->RoleIdx == 1 && k == 0 && !Me->bDead)   // 壁の残りの回数 = 右上の小さな札
			{
				const FString Cs = FString::Printf(TEXT("×%d"), int32(Me->NetSkill.Charges));
				const float Bs = Sb * 0.95f, Bw2 = LTextW(Canvas, F, Cs, Bs) + W * 0.006f;
				LPlate(Canvas, Xs + S - Bw2 * 0.8f, Ys - H * 0.006f, Bw2, LTextH(Canvas, F, Bs), FLinearColor(0.03f, 0.05f, 0.10f, 0.90f), FLinearColor(0.85f, 0.94f, 1.f, 0.8f), 0.30f);
				LText(Canvas, F, Xs + S - Bw2 * 0.3f, Ys - H * 0.006f, Cs, FLinearColor::White, Bs, 1);
			}
			// キーの札（枠の下の辺にかかる）+ 名前（その下）
			const float Kw = H * 0.030f, Ky = Ys + S - Kw * 0.40f;
			LPlate(Canvas, Xc - Kw * 0.5f, Ky, Kw, Kw, bReady ? FLinearColor(0.88f, 0.93f, 1.f, 0.96f) : FLinearColor(0.22f, 0.24f, 0.30f, 0.92f), FLinearColor(1.f, 1.f, 1.f, 0.f), 0.30f);
			LText(Canvas, F, Xc, Ky + Kw * 0.5f - LTextH(Canvas, F, Sb * 1.0f) * 0.5f, Keys[k], bReady ? FLinearColor(0.03f, 0.04f, 0.07f) : FLinearColor(0.82f, 0.85f, 0.92f), Sb * 1.0f, 1);
			LText(Canvas, F, Xc, Ky + Kw + H * 0.001f, XGearCCFlow::RoleSkill(Me->RoleIdx, k), bReady ? FLinearColor::White : FLinearColor(0.72f, 0.76f, 0.84f), Sb * 0.9f, 1);
		}
	}
	// ---- 状態（名前 + 残り秒 + 状態の印 U41〜U45）= スキルの枠の上の短い札（自機を隠さない）----
	//   🔴 β P2: 5 つ目 = 見られている（U45・NetSkill.SeenBits = 持ち主だけ）。秒は出さない（減速と同じ = 間だけ）。色 = 淡い桃（ほかの 4 色と別・赤を使わない = 敵の色と混ぜない）
	if (!Me->bDead && (Me->StatusBits != 0 || Me->NetSkill.SeenBits != 0))
	{
		auto Left = [&](float Until) { return Until - Now; };
		struct FRow { FString S; int32 Kind; };
		TArray<FRow> Rows;
		if (Me->StatusBits & 1) { const float L = Left(Me->NetSkill.StunUntil); Rows.Add({ L > 0.05f ? FString::Printf(TEXT("麻痺 %.1f 秒・舵が効かない"), L) : FString(TEXT("麻痺・舵が効かない")), 0 }); }
		if (Me->StatusBits & 2) { Rows.Add({ FString(TEXT("減速・ビームか区画の内に居る間")), 1 }); }
		if (Me->StatusBits & 4) { const float L = Left(Me->NetSkill.SealUntil); Rows.Add({ L > 0.05f ? FString::Printf(TEXT("封印 %.1f 秒・スキル不可"), L) : FString(TEXT("封印・スキル不可")), 2 }); }
		if (Me->StatusBits & 8) { const float L = Left(Me->NetSkill.BreakUntil); Rows.Add({ L > 0.05f ? FString::Printf(TEXT("破甲 %.1f 秒・被ダメージ +25%%"), L) : FString(TEXT("破甲・被ダメージ +25%")), 3 }); }
		if (Me->NetSkill.SeenBits != 0) { Rows.Add({ FString((Me->NetSkill.SeenBits & 2) ? TEXT("見られている・ドローン") : TEXT("見られている・位置が相手に")), 4 }); }
		const FLinearColor SeenCol(1.0f, 0.66f, 0.90f);
		auto KCol = [&](int32 Kd) { return Kd == 4 ? SeenCol : StatCol[Kd]; };
		const float Sc = Sb * 1.45f, Th = LTextH(Canvas, F, Sc), Ic = Th * 1.05f;
		const bool bCard = HasPart(TEXT("U54"));   // 🔴 批評 1 の H: 状態の札も部品の枠（名札 U54 = 顔の窓に状態の印・名前の窓に字）
		const float Ch2 = Th * 1.75f, Nat2 = PartAR(TEXT("U54"), 2.735f) * Ch2;
		float Tot = 0.f;
		TArray<float> Ws;
		for (const FRow& R : Rows) { const float Wd = bCard ? (LTextW(Canvas, F, R.S, Sc) + Nat2 * 0.40f + W * 0.012f) : (LTextW(Canvas, F, R.S, Sc) + W * 0.020f + Ic); Ws.Add(Wd); Tot += Wd + W * 0.006f; }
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
			if (bCard)
			{
				const float Yc2 = Yr - (Ch2 - (Th + H * 0.010f)) * 0.5f;
				const float Px0 = X + Nat2 * 0.072f, Px1 = X + Nat2 * 0.294f, Nx0 = X + Nat2 * 0.328f;
				LTile(Canvas, Px0, Yc2 + Ch2 * 0.21f, Px1 - Px0, Ch2 * 0.59f, FLinearColor(Cs.R * 0.14f, Cs.G * 0.14f, Cs.B * 0.14f, 0.85f));
				LTile(Canvas, Nx0, Yc2 + Ch2 * 0.24f, (X + Ws[i] - Nat2 * 0.066f) - Nx0, Ch2 * 0.52f, FLinearColor(Cs.R * 0.12f, Cs.G * 0.12f, Cs.B * 0.12f, 0.80f));
				LNine(X, Yc2, Ws[i], Ch2, TEXT("U54"), FVector4f(0.34f, 0.5f, 0.16f, 0.5f), 0);
				if (HasPart(StatusIcon(Rows[i].Kind))) { LIcon((Px0 + Px1) * 0.5f, Yc2 + Ch2 * 0.5f, FMath::Min(Px1 - Px0, Ch2 * 0.59f) * 1.15f, StatusIcon(Rows[i].Kind), Cs, 0.70f, 1.2f); }
				LText(Canvas, F, Nx0 + ((X + Ws[i] - Nat2 * 0.066f) - Nx0) * 0.5f, Yr + H * 0.004f, Rows[i].S, Lift(Cs, 0.25f), Sc, 1);
			}
			else
			{
			LPlate(Canvas, X, Yr, Ws[i], Th + H * 0.010f, FLinearColor(Cs.R * 0.16f, Cs.G * 0.16f, Cs.B * 0.16f, 0.80f), FLinearColor(Cs.R, Cs.G, Cs.B, 0.95f), 0.30f);
			if (HasPart(StatusIcon(Rows[i].Kind))) { LIcon(X + W * 0.006f + Ic * 0.5f, Yr + (Th + H * 0.010f) * 0.5f, Ic, StatusIcon(Rows[i].Kind), Cs, 0.70f, 1.2f); }
			LText(Canvas, F, X + Ic + W * 0.010f + (Ws[i] - Ic - W * 0.010f) * 0.5f, Yr + H * 0.004f, Rows[i].S, Lift(Cs, 0.25f), Sc, 1);
			}
			X += Ws[i] + W * 0.006f;
		}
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
		const float Pw = W * 0.36f, Ph = H * 0.150f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.650f;   // 批評 1（役 B）: 中央の域の下半分に入った（0.60）→ 下へ・低く
		if (HasPart(TEXT("U55")))
		{
			// 🔴 批評 1 の H: 倒された時の板も部品の枠（警告の帯 U55）。中 = 暗い赤の板
			LTile(Canvas, Px + Pw * 0.09f, Py + Ph * 0.20f, Pw * 0.82f, Ph * 0.60f, FLinearColor(0.07f, 0.015f, 0.015f, 0.78f));
			LNine(Px - Pw * 0.06f, Py - Ph * 0.08f, Pw * 1.12f, Ph * 1.16f, TEXT("U55"), FVector4f(0.16f, 0.5f, 0.16f, 0.5f), 0);
		}
		else { LPlate(Canvas, Px, Py, Pw, Ph, FLinearColor(0.07f, 0.015f, 0.015f, 0.72f), FLinearColor(Hot.R, Hot.G, Hot.B, 0.95f), 0.14f); }
		LText(Canvas, F, W * 0.5f, Py + H * 0.006f, TEXT("撃破された"), Hot, Sb * 2.2f, 1);
		LText(Canvas, F, W * 0.5f, Py + H * 0.062f, Line2, FLinearColor::White, Sb * 1.4f, 1);
		if (!Killer.IsEmpty()) { LText(Canvas, F, W * 0.5f, Py + H * 0.104f, FString::Printf(TEXT("あなたを倒した相手: %s"), *Killer), Lift(XGearCCCfg::TeamColor(1 - Mine, Mine), 0.4f), Sb * 1.1f, 1); }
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
