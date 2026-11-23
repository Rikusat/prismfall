# -*- coding: utf-8 -*-
# p264: 見え 4（§5u = ガラスの板・言葉を印へ・書体の組）= XGearCCHUDLook.cpp / XGearCCHUD.h / XGearCCHudWidget.h/.cpp
import os

X = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def edit(p, pairs):
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (os.path.basename(p), s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


def append(p, text):
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    s = s.rstrip("\n") + "\n" + text
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


# ---------------------------------------------------------------- widget: ぼかしの有無を外へ
edit(os.path.join(X, "XGearCCHudWidget.h"), [
("""	static void SetFontSet(int32 Set);
	static int32 FontSet();""", """	static void SetFontSet(int32 Set);
	static int32 FontSet();
	static bool BlurOn();   // §5u-1: ガラスの板の後ろをぼかすか（xgear.CCHudBlur）"""),
])
edit(os.path.join(X, "XGearCCHudWidget.cpp"), [
("""void UXGearCCHudWidget::SetFontSet(int32 Set) { GFontSet = FMath::Clamp(Set, 0, 3); }""",
 """void UXGearCCHudWidget::SetFontSet(int32 Set) { GFontSet = FMath::Clamp(Set, 0, 3); }
bool UXGearCCHudWidget::BlurOn() { return GXGearCCHudBlur != 0 && GXGearCCHudBlurStr > 0.f; }"""),
])

# ---------------------------------------------------------------- HUD の宣言
edit(os.path.join(X, "XGearCCHUD.h"), [
("""	void LookNineAt(float X, float Y, float W, float H, const TCHAR* Id);   // 部品の枠（U55 = 警告の帯・横に伸ばす）を描く一覧へ""",
 """	void LookNineAt(float X, float Y, float W, float H, const TCHAR* Id);   // 部品の枠（U55 = 警告の帯・横に伸ばす）を描く一覧へ
	// 🔴 β P2（Ric 2026-11-24・docs/78 §5u・xgear.CCHudLook 4）: ガラスの見え（本体 = XGearCCHUDLook.cpp の DrawGlass*）
	bool LookIsGlass() const;
	void DrawGlassTop(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawGlassAllies(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	int32 DrawGlassFeed(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawGlassEvent(int32 Kind, int32 A, int32 B, float Alpha, int32 Mine);
	void LookTagAt(float Xc, float Yb, int32 Role, const FString& Name, const FLinearColor& Col);   // 機体の上の札 = 紋章（役）+ 名前（細い書体・空 = 紋章だけ）。Yb = 札の下の端
	bool LookIconAt(float Cx, float Cy, float S, const TCHAR* Id, const FLinearColor& Col, float TintK, float Alpha, bool bOver);   // 部品の印（無い = false）
	void LookKillPopAt(float Cx, float Cy, const FString& Victim, int32 VictimTeam, int32 Mine);   // 撃破（中央下）= 砕けた結晶 + 倒した相手の紋章
	TArray<FIntVector> EventK;          // §5u-3: 知らせの種類（EventQ と同じ並び）X = 種類・Y / Z = 値
	TSet<FString> LookWordsSeen;        // §5u-4 (c): 初めて出た言葉
	float LookWordsLogT = -99.f;"""),
])

L = os.path.join(X, "XGearCCHUDLook.cpp")
edit(L, [
# ---- 濃さの CFG
("""	TEXT("CC p228: 名札（機体の上の役の字と名前・味方と敵）の字の大きさ = 1080p の画素（em）。既定 15・下限 9。0 以下 = 前の書体（Regular）と前の大きさ（陰性対照）"));""",
 """	TEXT("CC p228: 名札（機体の上の役の字と名前・味方と敵）の字の大きさ = 1080p の画素（em）。既定 15・下限 9。0 以下 = 前の書体（Regular）と前の大きさ（陰性対照）"));
// 🔴 β P2（Ric 2026-11-24・docs/78 §5u-1）: ガラスの板の濃さ = 明るい結晶の前でも数字が読める最小（ぼかすとき / ぼかさないとき）
static float GXGearCCHudGlassA = 0.40f;
static FAutoConsoleVariableRef CVarXGearCCHudGlassA(TEXT("xgear.CCHudGlassA"), GXGearCCHudGlassA,
	TEXT("CC β P2: 見え 4 のガラスの板の濃さ（後ろをぼかすとき・既定 0.40）"));
static float GXGearCCHudGlassA0 = 0.55f;
static FAutoConsoleVariableRef CVarXGearCCHudGlassA0(TEXT("xgear.CCHudGlassA0"), GXGearCCHudGlassA0,
	TEXT("CC β P2: 見え 4 のガラスの板の濃さ（xgear.CCHudBlur 0 = ぼかさないとき・既定 0.55）"));"""),
# ---- 字: 数字は数字の字（見え 4）
("""	float LookMinPx = 0.f;           // 一覧の字の下限（em の画素）= 画面の高さ × 0.0205（900 p で 18.5 = 字の高さ 13 px・docs/92 §3）。フレームの頭で置く

	// Align: 0 = 左 / 1 = 中央 / 2 = 右。返り値 = 字の幅（画素）
	float LText(UCanvas* C, UFont* F, float X, float Y, const FString& S, const FLinearColor& Col, float Scale, int32 Align = 0)
	{
		if (GL)
		{
			FXGearCCHudText T;
			T.Pos = FVector2f(X, Y); T.S = S; T.Px = FMath::Max(KPx * Scale, LookMinPx); T.Col = Col; T.Align = Align;
			GL->Texts.Add(T);
			return UXGearCCHudWidget::MeasurePx(S, T.Px).X;
		}""",
 """	float LookMinPx = 0.f;           // 一覧の字の下限（em の画素）= 画面の高さ × 0.0205（900 p で 18.5 = 字の高さ 13 px・docs/92 §3）。フレームの頭で置く
	bool G4 = false;                 // 🔴 β P2（§5u）: このフレームはガラスの見え（見え 4）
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
	int32 FaceOf(const FString& S) { return (GL && G4 && IsNumStr(S)) ? 2 : 0; }

	// Align: 0 = 左 / 1 = 中央 / 2 = 右。返り値 = 字の幅（画素）
	float LText(UCanvas* C, UFont* F, float X, float Y, const FString& S, const FLinearColor& Col, float Scale, int32 Align = 0)
	{
		if (GL)
		{
			FXGearCCHudText T;
			T.Pos = FVector2f(X, Y); T.S = S; T.Px = FMath::Max(KPx * Scale, LookMinPx); T.Col = Col; T.Align = Align; T.Face = FaceOf(S);
			GL->Texts.Add(T);
			return UXGearCCHudWidget::MeasurePx(S, T.Px, T.Face).X;
		}"""),
("""		if (GL) { return UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx)).X; }""",
 """		if (GL) { return UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx), FaceOf(S)).X; }"""),
# ---- ガラスの手・線の印
("""	const FLinearColor StatCol[4] = { FLinearColor(1.f, 0.78f, 0.28f), FLinearColor(0.55f, 0.85f, 1.0f), FLinearColor(0.72f, 0.52f, 1.0f), FLinearColor(1.f, 0.52f, 0.30f) };""",
 """	const FLinearColor StatCol[4] = { FLinearColor(1.f, 0.78f, 0.28f), FLinearColor(0.55f, 0.85f, 1.0f), FLinearColor(0.72f, 0.52f, 1.0f), FLinearColor(1.f, 0.52f, 0.30f) };

	// ════ 🔴 β P2（Ric 2026-11-24・docs/78 §5u・xgear.CCHudLook 4）: ガラスの見えの手 ════
	const FLinearColor GlassEdge(0.78f, 0.88f, 1.0f, 0.42f);   // 縁の細い光（冷たい白・薄く）
	float GlassA() { return UXGearCCHudWidget::BlurOn() ? GXGearCCHudGlassA : GXGearCCHudGlassA0; }
	// ガラスの板 = 後ろをぼかす角の丸い半透明の板 + 板の内側の細い光の縁（Slate の角の丸い箱は縁を内側に描く = 板の外へ出ない）。A < 0 = 既定の濃さ
	void LGlass(float X, float Y, float W, float H, float Rad, const FLinearColor& Edge = GlassEdge, float A = -1.f, bool bBlur = true)
	{
		if (!GL || W <= 0.f || H <= 0.f) { return; }
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 6;
		P.Tint = FLinearColor(0.010f, 0.016f, 0.045f, A >= 0.f ? A : GlassA());
		P.EdgeCol = Edge; P.Chamfer = Rad; P.EdgeW = 1.f; P.Ghost = (bBlur && UXGearCCHudWidget::BlurOn()) ? 0.f : 1.f;
		GL->Plates.Add(P);
	}
	// 影つきの線（暗い太い線を先に = 明るい結晶の前でも立つ）
	void LLine2(float X0, float Y0, float X1, float Y1, const FLinearColor& Col, float Th)
	{
		LLine(nullptr, X0, Y0, X1, Y1, FLinearColor(0.f, 0.f, 0.02f, 0.70f * Col.A), Th + 2.f);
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
	// 名前の字（Face 1 = 細い書体）を一覧へ（左ぞろえも）
	void LName(float X, float Y, const FString& S, const FLinearColor& Col, float Px, int32 Align = 0)
	{
		if (!GL || S.IsEmpty()) { return; }
		FXGearCCHudText T; T.Pos = FVector2f(X, Y); T.S = S; T.Px = Px; T.Col = Col; T.Align = Align; T.Face = 1;
		GL->Texts.Add(T);
	}"""),
# ---- フレームの頭
("""	GP = bList && XGearCCCfg::HudLook() >= 3;   // 🔴 β P2: 部品の見え（docs/94）""",
 """	GP = bList && XGearCCCfg::HudLook() >= 3;   // 🔴 β P2: 部品の見え（docs/94）
	G4 = GP && XGearCCCfg::HudLook() >= 4;      // 🔴 β P2（§5u）: ガラスの見え = 書体の組もこのフレームから
	UXGearCCHudWidget::SetFontSet(G4 ? XGearCCCfg::HudFontSet() : 0);"""),
("""TEXT("U51"), TEXT("U52"), TEXT("U53_L"),""", """TEXT("U51"), TEXT("U52"), TEXT("U52_Fill"), TEXT("U53_L"),"""),
# ---- フレームの終わり: 言葉の数の計器
("""	const int32 NP = HudList.Plates.Num(), NT = HudList.Texts.Num(), NL = HudList.Lines.Num();""",
 """	// 🔴 β P2（§5u-3・§5u-4 の (c)）: 言葉の数の計器 = 一覧の字のうち、数字と記号だけでない物（キーの字 1 つは別に数える）。
	//    🔴 数えていない字 = 画面に直に描く字（導線の画面・得点表・確認部屋の字）。10 秒ごとに 1 行 + 初めて出た言葉を 1 回ずつ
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
	const int32 NP = HudList.Plates.Num(), NT = HudList.Texts.Num(), NL = HudList.Lines.Num();"""),
# ---- 上中央
("""	if (GP) { DrawPartsTop(Me, G); }   // 🔴 β P2: 部品の見え（帯 U53・時計・拠点の札・終盤まで）""",
 """	if (G4) { DrawGlassTop(Me, G); }   // 🔴 β P2（§5u）: ガラスの見え（板 1 枚・点・時計・拠点の印と輪・相の印）
	else if (GP) { DrawPartsTop(Me, G); }   // 🔴 β P2: 部品の見え（帯 U53・時計・拠点の札・終盤まで）"""),
# ---- 区切りの帯
("""			LText(Canvas, F, W * 0.5f, H * 0.296f, FString::Printf(TEXT("%d — %d"), FMath::FloorToInt(G->Score(Mine)), FMath::FloorToInt(G->Score(Theirs))), FLinearColor::White, Sb * 1.6f, 1);
		}
		else if (GP)
		{""",
 """			LText(Canvas, F, W * 0.5f, H * 0.296f, FString::Printf(TEXT("%d — %d"), FMath::FloorToInt(G->Score(Mine)), FMath::FloorToInt(G->Score(Theirs))), FLinearColor::White, Sb * 1.6f, 1);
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
		{"""),
# ---- 味方の一覧
("""	// ---- 左上: 味方 3 機 = 札 U54（左の窓 = 役の紋章・右の窓 = 名前と HP の棒）----
	{""",
 """	// ---- 左上: 味方 3 機 = 札 U54（左の窓 = 役の紋章・右の窓 = 名前と HP の棒）/ 🔴 見え 4 = ガラスの板 1 枚（§5u-1）----
	if (G4) { DrawGlassAllies(Me, G); }
	else
	{"""),
# ---- 自機の板: 暗い板を枠の穴の形で（四角い板の角が枠の外へはみ出した = Ric の判定）
("""		LPlate(Canvas, Fx + Nat * 0.050f, Fy + Fht * 0.115f, Fwid - Nat * 0.100f, Fht * 0.775f, Panel, FLinearColor(CM.R, CM.G, CM.B, 0.f), 0.10f);""",
 """		if (G4 && bFrame && HasPart(TEXT("U52_Fill"))) { LNine(Fx, Fy, Fwid, Fht, TEXT("U52_Fill"), FVector4f(0.30f, 0.5f, 0.30f, 0.5f), 0, Panel); }   // 🔴 §5u（Ric: 左下の板の黒い縁がはみ出る）= 暗い板を枠の穴の形（U52_Fill・余白は枠と同じ）で
		else { LPlate(Canvas, Fx + Nat * 0.050f, Fy + Fht * 0.115f, Fwid - Nat * 0.100f, Fht * 0.775f, Panel, FLinearColor(CM.R, CM.G, CM.B, 0.f), 0.10f); }"""),
("""		LText(Canvas, F, Xn, Y0 + E * 0.42f - LTextH(Canvas, F, Sb * 1.1f) * 0.5f, FString::Printf(TEXT("%s  %s"), Roles[Ri].Name, *Me->NameTag), Lift(CM, 0.5f), Sb * 1.1f);""",
 """		if (!G4) { LText(Canvas, F, Xn, Y0 + E * 0.42f - LTextH(Canvas, F, Sb * 1.1f) * 0.5f, FString::Printf(TEXT("%s  %s"), Roles[Ri].Name, *Me->NameTag), Lift(CM, 0.5f), Sb * 1.1f); }   // §5u-3: 見え 4 = 紋章だけ（役の名前と自分の名前は出さない）"""),
("""			LText(Canvas, F, X0 + Wn + W * 0.005f, Y0 + H * 0.054f, FString::Printf(TEXT("/ %d  HP"), FMath::RoundToInt(Me->MaxHP)), FLinearColor(0.8f, 0.85f, 0.92f), Sb * 1.0f);""",
 """			LText(Canvas, F, X0 + Wn + W * 0.005f, Y0 + H * 0.054f, G4 ? FString::Printf(TEXT("/ %d"), FMath::RoundToInt(Me->MaxHP)) : FString::Printf(TEXT("/ %d  HP"), FMath::RoundToInt(Me->MaxHP)), FLinearColor(0.8f, 0.85f, 0.92f), Sb * 1.0f);   // §5u-3: 見え 4 = 「HP」の字を落とす（数と棒）"""),
("""			LText(Canvas, F, X0, Y0 + H * 0.100f, MeterName, FLinearColor(0.8f, 0.9f, 1.f), Sb * 0.95f);""",
 """			if (G4)
			{
				// 🔴 §5u-3: 計器の名前 = 線の印（EN = 稲妻・壁 = 立つ結晶・飛行 = 上向きの山形）
				const float Gr = H * 0.0085f, Gx = X0 + Lw * 0.40f, Gyc = Y0 + H * 0.111f;
				const FLinearColor Gc(0.80f, 0.90f, 1.f, 1.f);
				if (Me->RoleIdx == 1) { GlyphWall(Gx, Gyc, Gr, Gc, 1.6f); }
				else if (Me->RoleIdx == 3) { GlyphWing(Gx, Gyc, Gr, Gc, 1.6f); }
				else { GlyphBolt(Gx, Gyc, Gr, Gc, 1.8f); }
			}
			else { LText(Canvas, F, X0, Y0 + H * 0.100f, MeterName, FLinearColor(0.8f, 0.9f, 1.f), Sb * 0.95f); }"""),
("""				LText(Canvas, F, X0, Y0 + H * 0.126f, TEXT("ブースト"), bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), Sb * 0.95f);""",
 """				if (G4) { GlyphBoost(X0 + Lw * 0.40f, Y0 + H * 0.137f, H * 0.0085f, bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), 1.8f); }   // §5u-3: 「ブースト」の字 → 右向きの山形
				else { LText(Canvas, F, X0, Y0 + H * 0.126f, TEXT("ブースト"), bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), Sb * 0.95f); }"""),
# ---- スキル: 封印・麻痺の字 → 状態の印 / スキル名を消す
("""			FLinearColor WhyC = FLinearColor(0.95f, 0.97f, 1.f);
			if (Me->bDead) { Why = TEXT(""); }
			else if (Me->StatusBits & 4) { Why = TEXT("封印"); WhyC = StatCol[2]; }
			else if (Me->StatusBits & 1) { Why = TEXT("麻痺"); WhyC = StatCol[0]; }""",
 """			FLinearColor WhyC = FLinearColor(0.95f, 0.97f, 1.f);
			int32 WhyIcon = -1;   // §5u-3: 見え 4 = 封印・麻痺の字の代わりに状態の印（U43・U41）
			if (Me->bDead) { Why = TEXT(""); }
			else if (Me->StatusBits & 4) { Why = TEXT("封印"); WhyC = StatCol[2]; WhyIcon = 2; }
			else if (Me->StatusBits & 1) { Why = TEXT("麻痺"); WhyC = StatCol[0]; WhyIcon = 0; }"""),
("""			if (!Why.IsEmpty())
			{""", """			if (G4 && WhyIcon >= 0 && HasPart(StatusIcon(WhyIcon))) { LIcon(Xc, Ys + S * 0.5f, S * 0.46f, StatusIcon(WhyIcon), StatCol[WhyIcon], 0.70f, 1.2f, 0.f, false, 1.f, 0.7f); }
			else if (!Why.IsEmpty())
			{"""),
("""			LText(Canvas, F, Xc, Ky + Kw + H * 0.001f, XGearCCFlow::RoleSkill(Me->RoleIdx, k), bReady ? FLinearColor::White : FLinearColor(0.72f, 0.76f, 0.84f), Sb * 0.9f, 1);""",
 """			if (!G4) { LText(Canvas, F, Xc, Ky + Kw + H * 0.001f, XGearCCFlow::RoleSkill(Me->RoleIdx, k), bReady ? FLinearColor::White : FLinearColor(0.72f, 0.76f, 0.84f), Sb * 0.9f, 1); }   // §5u-3: 見え 4 = スキル名を消す（キーの字だけ）"""),
# ---- 状態: ガラスの板 1 枚に「印 + 残り秒」
("""		const float Sc = Sb * 1.45f, Th = LTextH(Canvas, F, Sc), Ic = Th * 1.05f;
		const bool bCard = HasPart(TEXT("U54"));""",
 """		if (G4)
		{
			// 🔴 §5u-1・§5u-3: 状態 = ガラスの板 1 枚に「状態の印 + 残り秒」だけ（言葉なし）。見られている = U45（ドローン = 印の周りに脈打つ輪）
			struct FIt { int32 Kind; float Left; };
			TArray<FIt> Its;
			if (Me->StatusBits & 1) { Its.Add({ 0, Left(Me->NetSkill.StunUntil) }); }
			if (Me->StatusBits & 2) { Its.Add({ 1, -1.f }); }
			if (Me->StatusBits & 4) { Its.Add({ 2, Left(Me->NetSkill.SealUntil) }); }
			if (Me->StatusBits & 8) { Its.Add({ 3, Left(Me->NetSkill.BreakUntil) }); }
			if (Me->NetSkill.SeenBits != 0) { Its.Add({ 4, -1.f }); }
			const float Ig = H * 0.034f, Sn = Sb * 1.35f, Gap = W * 0.010f, Pgh = H * 0.048f, Yg = H * 0.768f;
			TArray<float> Wg; TArray<FString> Ng; float Tg = 0.f;
			for (const FIt& It : Its)
			{
				const FString Nn = It.Left > 0.05f ? FString::Printf(TEXT("%.1f"), It.Left) : FString();
				const float Wd = Ig + (Nn.IsEmpty() ? 0.f : W * 0.004f + LTextW(Canvas, F, Nn, Sn));
				Ng.Add(Nn); Wg.Add(Wd); Tg += Wd;
			}
			Tg += Gap * float(FMath::Max(0, Its.Num() - 1));
			const float Pgw = Tg + H * 0.030f, Pgx = W * 0.5f - Pgw * 0.5f;
			const FLinearColor E0 = Its.Num() > 0 ? KCol(Its[0].Kind) : GlassEdge;
			LGlass(Pgx, Yg, Pgw, Pgh, H * 0.010f, FLinearColor(E0.R, E0.G, E0.B, 0.60f));
			float Xg = Pgx + H * 0.015f;
			for (int32 i = 0; i < Its.Num(); ++i)
			{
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
		const float Sc = Sb * 1.45f, Th = LTextH(Canvas, F, Sc), Ic = Th * 1.05f;
		const bool bCard = HasPart(TEXT("U54"));"""),
("""			X += Ws[i] + W * 0.006f;
		}
		if (Rt - LookStatusLogT >= 1.f)""",
 """			X += Ws[i] + W * 0.006f;
		}
		}   // G4 でない（見え 3 の札）
		if (Rt - LookStatusLogT >= 1.f)"""),
# ---- 倒された時: ガラスの板に「砕けた結晶 + 復帰までの秒 + 倒した相手の紋章」
("""		const float Pw = W * 0.36f, Ph = H * 0.150f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.650f;   // 批評 1（役 B）: 中央の域の下半分に入った（0.60）→ 下へ・低く""",
 """		if (G4)
		{
			// 🔴 §5u-1・§5u-3: 倒された時 = ガラスの板に「砕けた結晶の印 + 復帰までの秒（大きく）+ 倒した相手の紋章（相手の色）」= 言葉なし
			const float Pw = W * 0.200f, Ph = H * 0.110f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.655f;
			LGlass(Px, Py, Pw, Ph, H * 0.014f, FLinearColor(Hot.R, Hot.G, Hot.B, 0.70f));
			const float Cyd = Py + Ph * 0.5f, Isd = Ph * 0.62f;
			if (HasPart(TEXT("U65"))) { LIcon(Px + Ph * 0.55f, Cyd, Isd, TEXT("U65"), FLinearColor(1.f, 0.62f, 0.30f, 1.f), 0.90f, 1.f, 0.f, false, 1.f, 0.8f); }
			const float Snd = Sb * 3.2f;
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
		const float Pw = W * 0.36f, Ph = H * 0.150f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.650f;   // 批評 1（役 B）: 中央の域の下半分に入った（0.60）→ 下へ・低く"""),
("""		if (!Killer.IsEmpty()) { LText(Canvas, F, W * 0.5f, Py + H * 0.104f, FString::Printf(TEXT("あなたを倒した相手: %s"), *Killer), Lift(XGearCCCfg::TeamColor(1 - Mine, Mine), 0.4f), Sb * 1.1f, 1); }""",
 """		if (!Killer.IsEmpty()) { LText(Canvas, F, W * 0.5f, Py + H * 0.104f, FString::Printf(TEXT("あなたを倒した相手: %s"), *Killer), Lift(XGearCCCfg::TeamColor(1 - Mine, Mine), 0.4f), Sb * 1.1f, 1); }
		}   // G4 でない（見え 3 の板）"""),
])

append(L, r'''
// ════════════════════════════════════════════════════════════════════════════════════════════════
// 🔴 β P2（Ric 2026-11-24・docs/78 §5u・xgear.CCHudLook 4）: ガラスの見え
//   §5u-1 上の部品（点・時計・コアとサブの札・味方の一覧・撃破の列）に細い枠（U53〜U55 を伸ばした物）を当てない
//         → ガラスの板（後ろをぼかす・半透明・縁に細い光 = 板の内側）。ぼかしの数を抑えるため塊ごとに 1 枚
//   §5u-2 書体 = 書体の組（xgear.CCHudFontSet）・数字は斜めの Bold で桁が同じ幅（IsNumStr の字は自動で数字の字）
//   §5u-3 言葉 → 印と色（味方 / 相手 → チームの色・拠点 → 拠点の印・制圧 → 輪のゲージ + %・終盤まで → 砂時計 + 時計・
//         ロール名 → 紋章・「撃破」→ 砕けた結晶の印・名前は味方の一覧と味方の札（45 m の内）だけ）
//   左下の自機の板・スキルの枠・地図 = Ric の合格のまま（自機の板の暗い板だけ枠の穴の形 = U52_Fill）
// ════════════════════════════════════════════════════════════════════════════════════════════════
bool AXGearCCHUD::LookIsGlass() const { return GL != nullptr && G4; }

bool AXGearCCHUD::LookIconAt(float Cx, float Cy, float S, const TCHAR* Id, const FLinearColor& Col, float TintK, float Alpha, bool bOver)
{
	if (!GL || !HasPart(Id)) { return false; }
	LIcon(Cx, Cy, S, Id, Col, TintK, 1.15f, 0.f, bOver, Alpha, 0.7f);
	return true;
}

void AXGearCCHUD::LookTagAt(float Xc, float Yb, int32 Role, const FString& Name, const FLinearColor& Col)
{
	// 機体の上の札（§5u-3）= 紋章（役 = 字の代わり・チームの色）+ 名前（細い書体・空 = 紋章だけ）を横に並べる。Yb = 札の下の端
	const float H = Canvas->ClipY;
	const float Es = H * 0.026f, Px = FMath::Max(LookNamePx(), 9.f);
	const float Tw = Name.IsEmpty() ? 0.f : UXGearCCHudWidget::MeasurePx(Name, Px, 1).X, Gap = Name.IsEmpty() ? 0.f : H * 0.004f;
	const float X0 = Xc - (Es + Gap + Tw) * 0.5f, Cy = FMath::Max(Yb - Es * 0.55f, H * 0.02f);
	const int32 Ri = FMath::Clamp(Role, 0, RoleCount() - 1);
	if (HasPart(RoleEmblem(Ri))) { LIcon(X0 + Es * 0.5f, Cy, Es, RoleEmblem(Ri), Col, 0.55f, 1.15f, 0.f, false, Col.A, 0.75f); }
	else { LName(X0 + Es * 0.5f, Cy - Px * 0.65f, LookRoleGlyph(Ri), Col, Px, 1); }
	if (!Name.IsEmpty()) { LName(X0 + Es + Gap, Cy - Px * 0.65f, Name, Col, Px, 0); }
}

void AXGearCCHUD::LookKillPopAt(float Cx, float Cy, const FString& Victim, int32 VictimTeam, int32 Mine)
{
	// 撃破（相手の位置に出せない時の中央下）= 小さいガラスの板に「砕けた結晶 + 倒した相手の紋章」（「撃破」の字と名前は出さない）
	const float H = Canvas->ClipY;
	int32 Ro = -1;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (!Victim.IsEmpty() && It->NameTag == Victim) { Ro = It->RoleIdx; break; } }
	const float Is = H * 0.040f, Pw = Is * 2.f + H * 0.040f, Ph = H * 0.056f;
	LGlass(Cx - Pw * 0.5f, Cy - Ph * 0.5f, Pw, Ph, H * 0.010f, FLinearColor(1.f, 0.62f, 0.30f, 0.65f));
	if (HasPart(TEXT("U65"))) { LIcon(Cx - Is * 0.55f, Cy, Is, TEXT("U65"), FLinearColor(1.f, 0.62f, 0.30f, 1.f), 0.90f, 1.f, 0.f, false, 1.f, 0.7f); }
	if (Ro >= 0 && HasPart(RoleEmblem(Ro))) { LIcon(Cx + Is * 0.60f, Cy, Is * 0.9f, RoleEmblem(Ro), XGearCCCfg::TeamColor(VictimTeam, Mine), 0.55f, 0.8f, 0.f, false, 0.9f, 0.6f); }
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
	const float Pw = W * 0.300f, Ph = H * 0.100f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.010f;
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
	Site(W * 0.5f - W * 0.068f, TEXT("U63"), 1, G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
	Site(W * 0.5f, TEXT("U62"), 0, G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
	Site(W * 0.5f + W * 0.068f, TEXT("U63"), 2, G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);
	// ---- 板の下: 相の印（砂時計）+ 終盤までの時計（板を作らない = 字の暗い縁で読む）。帯が出ている間は出さない ----
	if (!bLookBannerOn)
	{
		const float ToEnd = G->EndgameAtSec - G->Elapsed(), Yp = Py + Ph + H * 0.008f, Gr = H * 0.0095f;
		const float Sc2 = Sb * 1.15f, Th2 = LTextH(Canvas, F, Sc2);
		if (G->Phase == EXGearCCPhase::Playing && G->MatchStartTime >= 0.f && ToEnd > 0.f)
		{
			const FLinearColor C = ToEnd <= 20.f ? Amber : FLinearColor(0.82f, 0.87f, 0.96f, 1.f);
			const FString S = FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(ToEnd) / 60, FMath::FloorToInt(ToEnd) % 60);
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
		if (HasPart(RoleEmblem(Ri))) { LIcon(Ex, Cy, Es, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.40f : 1.1f, 0.f, false, A->bDead ? 0.7f : 1.f, 0.5f); }
		else { LName(Ex, Yr + Rh * 0.12f, LookRoleGlyph(Ri), FLinearColor::White, Npx, 1); }
		const float Nx = Ex + Es * 0.5f + W * 0.005f, Nx1 = X0 + Aw - W * 0.008f;
		LName(Nx, Yr + Rh * 0.04f, A->NameTag, A->bDead ? FLinearColor(0.60f, 0.62f, 0.68f, 1.f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f), Npx, 0);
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
	const float Rh = H * 0.038f, Fw = W * 0.090f, Fx = W * 0.992f - Fw, Fy = H * 0.012f, Fh = Rh * float(Rows.Num()) + H * 0.010f;
	LGlass(Fx, Fy, Fw, Fh, H * 0.010f);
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
		auto Emb = [&](float Cx, int32 Ro, const FLinearColor& C, float Br, float Al)
		{
			if (Ro >= 0 && HasPart(RoleEmblem(Ro))) { LIcon(Cx, Cy, Es, RoleEmblem(Ro), C, 0.55f, Br, 0.f, false, Al, 0.5f); }
			else { GlyphDiamond(Cx, Cy, Es * 0.35f, FLinearColor(C.R, C.G, C.B, Al), 2.f); }
		};
		Emb(Fx + Fw * 0.20f, RoleOf(K.Killer), Kc, 1.15f, 1.f);
		if (HasPart(TEXT("U65"))) { LIcon(Fx + Fw * 0.50f, Cy, Es * 0.78f, TEXT("U65"), FLinearColor(1.f, 0.62f, 0.30f, 1.f), 0.90f, 1.f, 0.f, false, 1.f, 0.6f); }
		else { LLine2(Fx + Fw * 0.46f, Cy - Es * 0.2f, Fx + Fw * 0.54f, Cy + Es * 0.2f, Amber, 2.f); LLine2(Fx + Fw * 0.54f, Cy - Es * 0.2f, Fx + Fw * 0.46f, Cy + Es * 0.2f, Amber, 2.f); }
		Emb(Fx + Fw * 0.80f, RoleOf(K.Victim), Vc, 0.75f, 0.85f);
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
	const float Is = H * 0.032f, Sn = Sb * 1.4f, Ph = H * 0.048f, Yc = H * 0.160f;
	const float Tw = Num.IsEmpty() ? 0.f : LTextW(Canvas, F, Num, Sn) + W * 0.005f;
	const float Pw = Is + Tw + H * 0.034f, Px = W * 0.5f - Pw * 0.5f;
	LGlass(Px, Yc - Ph * 0.5f, Pw, Ph, H * 0.010f, FLinearColor(C.R, C.G, C.B, 0.65f * Alpha), GlassA() * Alpha, Alpha > 0.5f);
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
''')
print("ok")
