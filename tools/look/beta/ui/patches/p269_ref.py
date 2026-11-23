# -*- coding: utf-8 -*-
# p269: 見え 5（Ric 2026-11-24・docs/78 §5v + 追記「お手本の配置に寄せる」）
#   = お手本（concept/ref/CORE_CONQUEST/hud_goal_ref.png）の配置・大きさ・並び・余白に寄せる + 左下と右下の枠を外してガラスへ（§5v-1）
#   + 帯を印と動きに・名札を画面の内へ（§5v-3）+ UI の面積の計器（§5v-2）。見え 4 は凍結（戻す口）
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


# ================================================================ 既定 = 見え 5
edit(os.path.join(X, "XGearCCCfg.cpp"), [
("""static int32 GXGearCCHudLook = 4;   // 🔴 β P2（Ric 2026-11-24・docs/78 §5u）: ガラスの見えを既定に（推し・戻す = xgear.CCHudLook 3 = 部品の見え / 2 = 前の UMG の見え）""",
 """static int32 GXGearCCHudLook = 5;   // 🔴 β P2（Ric 2026-11-24・docs/78 §5v + お手本の配置）: お手本の配置のガラスの見えを既定に（推し・戻す = xgear.CCHudLook 4 = §5u のガラス / 3 = 部品の見え）"""),
("""	TEXT("CC: 試合の HUD の見え（4 = 既定 = ガラスの見え〔§5u = 上の部品はガラスの板・言葉は印と色・書体の組 xgear.CCHudFontSet〕/ 3 = 部品の見え〔docs/94〕/ 2 = UMG と UI 用の材の版〔docs/92〕/ 1 = 画面に直に描く版 / 0 = 最初の見え）"));""",
 """	TEXT("CC: 試合の HUD の見え（5 = 既定 = お手本の配置のガラスの見え〔§5v = 左下と右下もガラス・帯は印と動き・名札は画面の内・配置は hud_goal_ref.png〕/ 4 = ガラスの見え〔§5u〕/ 3 = 部品の見え〔docs/94〕/ 2 = UMG と UI 用の材の版〔docs/92〕/ 1 = 画面に直に描く版 / 0 = 最初の見え）"));"""),
])

# ================================================================ HUD の宣言
edit(os.path.join(X, "XGearCCHUD.h"), [
("""	TArray<FIntVector> EventK;          // §5u-3: 知らせの種類（EventQ と同じ並び）X = 種類・Y / Z = 値""",
 """	TArray<FIntVector> EventK;          // §5u-3: 知らせの種類（EventQ と同じ並び）X = 種類・Y / Z = 値
	// 🔴 β P2（Ric 2026-11-24・docs/78 §5v + お手本の配置・xgear.CCHudLook 5）
	bool LookIsGlass5() const;
	void DrawRefTop(class AXGearCCPawn* Me, const class AXGearCCGameState* G);    // 上 = 得点の帯 + 拠点の印 + コアの制圧の棒（お手本の上中央）
	void DrawGlassSelf(class AXGearCCPawn* Me, const class AXGearCCGameState* G);  // 左下 = 枠を外したガラスの板（お手本の自機の板）
	void LookWorldMark(bool bBegin);    // §5v-2: 世界に付く印を描く区間の頭と終わり（UI の面積の計器が定位置と分ける）
	static void RequestAreaLog(const FString& Tag);   // §5v-2: 次のフレームの UI の面積を名前つきで記録（撮る口が枚の名前で呼ぶ）
	int32 LookWorldIdx[8] = { -1, -1, -1, -1, -1, -1, -1, -1 };
	int32 LookTagClampN = 0, LookTagCrossN = 0;   // §5v-3: 札が画面の端を越える所を内へ寄せた回数・寄せずに切れた回数（xgear.CCHudTagClamp 0 = 陰性対照）
	float LookTagLogT = -99.f, LookAreaLogT = -99.f;"""),
])

L = os.path.join(X, "XGearCCHUDLook.cpp")
edit(L, [
# ---- CFG
("""static float GXGearCCHudGlassA0 = 0.55f;""",
 """// 🔴 β P2（§5v-3）: 名札（機体の上の札）と当たりの数を画面の内へ寄せる（0 = 寄せない = 陰性対照 = 端で切れる）
static int32 GXGearCCHudTagClamp = 1;
static FAutoConsoleVariableRef CVarXGearCCHudTagClamp(TEXT("xgear.CCHudTagClamp"), GXGearCCHudTagClamp,
	TEXT("CC β P2 §5v: 機体の上の札と当たりの数を画面の内へ寄せる（1 = 既定 / 0 = 寄せない = 端で切れる・陰性対照）"));
// 🔴 β P2（§5v-2）: UI の面積の計器（升 横 160 × 縦 90）を 10 秒ごとに記録する（0 = 撮る口の枚だけ）
static int32 GXGearCCHudAreaLog = 1;
static FAutoConsoleVariableRef CVarXGearCCHudAreaLog(TEXT("xgear.CCHudAreaLog"), GXGearCCHudAreaLog,
	TEXT("CC β P2 §5v: UI の面積の計器 [CC-HUD-AREA] を 10 秒ごとに出す（1 = 既定 / 0 = 撮る口の枚の時だけ）"));
static FString GXGearCCHudAreaTag;   // 撮る口が枚の名前を置く（次の描きで 1 回だけ記録して空に戻す）
static float GXGearCCHudGlassA0 = 0.55f;"""),
# ---- 旗
("""	bool G4 = false;                 // 🔴 β P2（§5u）: このフレームはガラスの見え（見え 4）""",
 """	bool G4 = false;                 // 🔴 β P2（§5u）: このフレームはガラスの見え（見え 4）
	bool G5 = false;                 // 🔴 β P2（§5v + お手本の配置）: このフレームは見え 5"""),
("""	G4 = GP && XGearCCCfg::HudLook() >= 4;      // 🔴 β P2（§5u）: ガラスの見え = 書体の組もこのフレームから""",
 """	G4 = GP && XGearCCCfg::HudLook() >= 4;      // 🔴 β P2（§5u）: ガラスの見え = 書体の組もこのフレームから
	G5 = G4 && XGearCCCfg::HudLook() >= 5;      // 🔴 β P2（§5v + お手本の配置）
	for (int32& Ix : LookWorldIdx) { Ix = -1; }"""),
# ---- ガラスの手: 板の色（チームの色の板）を選べる
("""	void LGlass(float X, float Y, float W, float H, float Rad, const FLinearColor& Edge = GlassEdge, float A = -1.f, bool bBlur = true)
	{
		if (!GL || W <= 0.f || H <= 0.f) { return; }
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 6;
		P.Tint = FLinearColor(0.010f, 0.016f, 0.045f, A >= 0.f ? A : GlassA());""",
 """	void LGlass(float X, float Y, float W, float H, float Rad, const FLinearColor& Edge = GlassEdge, float A = -1.f, bool bBlur = true, const FLinearColor& Base = FLinearColor(0.010f, 0.016f, 0.045f, 1.f))
	{
		if (!GL || W <= 0.f || H <= 0.f) { return; }
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 6;
		P.Tint = FLinearColor(Base.R, Base.G, Base.B, A >= 0.f ? A : GlassA());"""),
("""	// 名前の字（Face 1 = 細い書体）を一覧へ（左ぞろえも）""",
 """	// 塗った菱形（横の線を重ねる = 小さい印・お手本の得点の下の ◆）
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
	// 名前の字（Face 1 = 細い書体）を一覧へ（左ぞろえも）"""),
# ---- フレームの終わり: UI の面積の計器 + 札の計器
("""	const int32 NP = HudList.Plates.Num(), NT = HudList.Texts.Num(), NL = HudList.Lines.Num();""",
 """	// 🔴 β P2（§5v-2）: UI の面積の計器 = 描く一覧の板・字・線・折れ線の外接の四角を 160 × 90 の升に塗って数える。
	//   定位置の HUD と、機体に付く印（世界の印の区間 = 名札・コアの方向・撃破の印）を分ける・中央の域（横 0.30〜0.70・縦 0.25〜0.75）は別に。
	//   🔴 数えない物 = 画面に直に描く物（照準・機首の山形・錠・敵の ▽ と括弧と HP の棒）。HUD を切った枚 = 一覧が空 = 0（陰性対照）
	if (Canvas && (!GXGearCCHudAreaTag.IsEmpty() || (GXGearCCHudAreaLog != 0 && GetWorld() && GetWorld()->GetTimeSeconds() - LookAreaLogT >= 10.f)))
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
	const int32 NP = HudList.Plates.Num(), NT = HudList.Texts.Num(), NL = HudList.Lines.Num();"""),
# ---- 上: 見え 5 = お手本の配置
("""	if (G4) { DrawGlassTop(Me, G); }   // 🔴 β P2（§5u）: ガラスの見え（板 1 枚・点・時計・拠点の印と輪・相の印）""",
 """	if (G5) { DrawRefTop(Me, G); }     // 🔴 β P2（§5v + お手本の配置）: 得点の帯・拠点の印・コアの制圧の棒
	else if (G4) { DrawGlassTop(Me, G); }   // 🔴 β P2（§5u）: ガラスの見え（板 1 枚・点・時計・拠点の印と輪・相の印）"""),
# ---- 区切りの帯（見え 5 = 印と動き）
("""		else if (G4)
		{
			// 🔴 β P2（§5u-1・§5u-3）: 開始・終盤・延長 = ガラスの板 + 1 語（「— 説明」は落とす）+ 相の印（砂時計）。記録の行（[CC-HUD] 区切りの帯）は前の字のまま""",
 """		else if (G5)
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
			// 🔴 β P2（§5u-1・§5u-3）: 開始・終盤・延長 = ガラスの板 + 1 語（「— 説明」は落とす）+ 相の印（砂時計）。記録の行（[CC-HUD] 区切りの帯）は前の字のまま"""),
# ---- 自機の板: 見え 5 = DrawGlassSelf
("""	// ---- 左下: 自機 = 枠 U52（9 スライス・横に伸ばす）+ 暗いガラスの板 + 役の紋章 + HP・計器。上下の辺の真ん中の光の点 = 光の部品（焼き込みの点は消した）----
	{""",
 """	// ---- 左下: 自機 = 枠 U52（9 スライス・横に伸ばす）+ 暗いガラスの板 + 役の紋章 + HP・計器。上下の辺の真ん中の光の点 = 光の部品（焼き込みの点は消した）----
	//      🔴 見え 5（§5v-1 + お手本の配置）= 枠を外したガラスの板（お手本の自機の板の位置と並び）= DrawGlassSelf
	if (G5) { DrawGlassSelf(Me, G); }
	else
	{"""),
# ---- スキル: 見え 5 = お手本のスキルの並び（4 枠の幅に 3 枠）+ キーは枠の下の小札 + 右に溜まりの円
("""		const float S = H * 0.100f, Pitch = W * 0.112f, Ys = H * 0.824f;   // 最初の版（0.088）は小さく画面の下で散って見えた""",
 """		const float S = H * (G5 ? 0.080f : 0.100f), Pitch = W * (G5 ? 0.078f : 0.112f), Ys = H * (G5 ? 0.855f : 0.824f);   // 最初の版（0.088）は小さく画面の下で散って見えた / 🔴 見え 5 = お手本の 4 枠の幅（横 0.302〜0.534）に 3 枠"""),
("""			const float Xc = W * 0.5f + float(k - 1) * Pitch, Xs = Xc - S * 0.5f;""",
 """			const float Xc = G5 ? W * 0.340f + float(k) * Pitch : W * 0.5f + float(k - 1) * Pitch, Xs = Xc - S * 0.5f;"""),
("""			else if (k == 2) { bReady = bUltReady; CdK = float(Me->NetSkill.Ult) / 100.f; Why = bUltReady ? FString() : FString::Printf(TEXT("%d%%"), int32(Me->NetSkill.Ult)); WhyC = FLinearColor(1.f, 0.9f, 0.55f); }""",
 """			else if (k == 2) { bReady = bUltReady; CdK = float(Me->NetSkill.Ult) / 100.f; Why = (bUltReady || G5) ? FString() : FString::Printf(TEXT("%d%%"), int32(Me->NetSkill.Ult)); WhyC = FLinearColor(1.f, 0.9f, 0.55f); }   // 見え 5 = % は右の円へ"""),
("""			const float Kw = H * 0.030f, Ky = Ys + S - Kw * 0.40f;
			LPlate(Canvas, Xc - Kw * 0.5f, Ky, Kw, Kw, bReady ? FLinearColor(0.88f, 0.93f, 1.f, 0.96f) : FLinearColor(0.22f, 0.24f, 0.30f, 0.92f), FLinearColor(1.f, 1.f, 1.f, 0.f), 0.30f);
			LText(Canvas, F, Xc, Ky + Kw * 0.5f - LTextH(Canvas, F, Sb * 1.0f) * 0.5f, Keys[k], bReady ? FLinearColor(0.03f, 0.04f, 0.07f) : FLinearColor(0.82f, 0.85f, 0.92f), Sb * 1.0f, 1);""",
 """			const float Kw = H * (G5 ? 0.026f : 0.030f), Ky = G5 ? Ys + S + H * 0.004f : Ys + S - Kw * 0.40f;   // 見え 5 = お手本どおり枠の下に離して
			if (G5)
			{
				// 🔴 §5v（批評 2 人: 使えるキーの白い札で斜体の Q が「0」に見え E が潰れる）= 暗いガラスの小札に白い字・使える = 縁が光る
				LGlass(Xc - Kw * 0.5f, Ky, Kw, Kw, Kw * 0.22f, bReady ? FLinearColor(0.85f, 0.95f, 1.f, 0.95f) : FLinearColor(0.60f, 0.66f, 0.78f, 0.45f), 0.80f, false);
				LText(Canvas, F, Xc, Ky + Kw * 0.5f - LTextH(Canvas, F, Sb * 1.0f) * 0.5f, Keys[k], bReady ? FLinearColor::White : FLinearColor(0.62f, 0.66f, 0.74f), Sb * 1.0f, 1);
			}
			else
			{
			LPlate(Canvas, Xc - Kw * 0.5f, Ky, Kw, Kw, bReady ? FLinearColor(0.88f, 0.93f, 1.f, 0.96f) : FLinearColor(0.22f, 0.24f, 0.30f, 0.92f), FLinearColor(1.f, 1.f, 1.f, 0.f), 0.30f);
			LText(Canvas, F, Xc, Ky + Kw * 0.5f - LTextH(Canvas, F, Sb * 1.0f) * 0.5f, Keys[k], bReady ? FLinearColor(0.03f, 0.04f, 0.07f) : FLinearColor(0.82f, 0.85f, 0.92f), Sb * 1.0f, 1);
			}"""),
("""	// ---- 状態（名前 + 残り秒 + 状態の印 U41〜U45）= スキルの枠の上の短い札（自機を隠さない）----""",
 """	// ---- 見え 5: スキルの右の円 = 奥の手（F）の溜まり（お手本の「再使用の円」の所・輪 + %・使える = 金の輪が脈打つ）----
	if (G5 && !Me->bDead)
	{
		const float Cx5 = W * 0.570f, Cy5 = H * 0.895f, R5 = H * 0.040f;
		const int32 Ult = FMath::Clamp(int32(Me->NetSkill.Ult), 0, 100);
		const bool bUltOk = Ult >= 100;
		LGlass(Cx5 - R5, Cy5 - R5, R5 * 2.f, R5 * 2.f, R5, FLinearColor(0.70f, 0.85f, 1.f, 0.35f), 0.55f, false);
		LArc(Cx5, Cy5, R5 * 0.84f, 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.55f), 4.f);
		if (bUltOk) { const float Pu = 0.65f + 0.35f * FMath::Sin(Rt * 5.f); LArc(Cx5, Cy5, R5 * 0.84f, 1.f, FLinearColor(1.f, 0.85f, 0.40f, Pu), 3.5f); }
		else { LArc(Cx5, Cy5, R5 * 0.84f, float(Ult) / 100.f, FLinearColor(0.45f, 0.85f, 1.f, 0.95f), 3.f); }
		const float Sn5 = Sb * 1.45f;
		LText(Canvas, F, Cx5, Cy5 - LTextH(Canvas, F, Sn5) * 0.50f, FString::Printf(TEXT("%d"), Ult), bUltOk ? FLinearColor(1.f, 0.88f, 0.45f) : FLinearColor::White, Sn5, 1);
	}
	// ---- 状態（名前 + 残り秒 + 状態の印 U41〜U45）= スキルの枠の上の短い札（自機を隠さない）----"""),
# ---- 状態の板: 見え 5 = スキルの並びの上
("""			const float Ig = H * 0.034f, Sn = Sb * 1.35f, Gap = W * 0.010f, Pgh = H * 0.048f, Yg = H * 0.768f;""",
 """			const float Ig = H * (G5 ? 0.030f : 0.034f), Sn = Sb * (G5 ? 1.15f : 1.35f), Gap = W * 0.010f, Pgh = H * (G5 ? 0.042f : 0.048f), Yg = H * (G5 ? 0.806f : 0.768f);   // 見え 5 = スキルの並びのすぐ上"""),
("""			const float Pgw = Tg + H * 0.030f, Pgx = W * 0.5f - Pgw * 0.5f;""",
 """			const float Pgw = Tg + H * 0.030f, Pgx = W * (G5 ? 0.455f : 0.5f) - Pgw * 0.5f;   // 見え 5 = スキルと円の並びの真ん中（枠 0.3175〜円 0.5925）"""),
# ---- 倒された時: 見え 5 = 小さく
("""			const float Pw = W * 0.200f, Ph = H * 0.110f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.655f;
			LGlass(Px, Py, Pw, Ph, H * 0.014f, FLinearColor(Hot.R, Hot.G, Hot.B, 0.70f));""",
 """			const float Pw = W * (G5 ? 0.160f : 0.200f), Ph = H * (G5 ? 0.085f : 0.110f), Px = W * 0.5f - Pw * 0.5f, Py = H * (G5 ? 0.700f : 0.655f);   // 見え 5 = 小さく
			LGlass(Px, Py, Pw, Ph, H * 0.014f, FLinearColor(Hot.R, Hot.G, Hot.B, 0.70f));"""),
("""			const float Snd = Sb * 3.2f;""", """			const float Snd = Sb * (G5 ? 2.6f : 3.2f);"""),
# ---- 地図: 見え 5 = 枠を外して八角のガラス（お手本の地図の位置と大きさ）
("""	const bool bMapFrame = GP && HasPart(TEXT("U61"));
	const float Fw = W * 0.170f, Fh = Fw / PartAR(TEXT("U61"), 1.f), Fx = W * 0.990f - Fw, Fy = H * 0.985f - Fh;
	const float HoleW = Fw * 0.80f, HoleH = Fh * 0.738f, Ar = float(Sz.Y / Sz.X);
	const float MwF = FMath::Min(HoleW, HoleH / FMath::Max(0.1f, Ar));
	const float Mw = bMapFrame ? MwF : W * 0.150f, Mh = Mw * Ar;
	const float Mx = bMapFrame ? Fx + Fw * 0.100f + (HoleW - Mw) * 0.5f : W * 0.992f - Mw;
	const float My = bMapFrame ? Fy + Fh * 0.166f + (HoleH - Mh) * 0.5f : H * 0.985f - Mh;""",
 """	const bool bMapFrame = GP && !G5 && HasPart(TEXT("U61"));   // 🔴 §5v-1: 見え 5 = 枠（U61）を外す
	const bool bMapIcons = GP && (bMapFrame || G5);              // 印（コア U62・サブ U63・自機 U64）は見え 5 でも使う
	const float Fw = W * 0.170f, Fh = Fw / PartAR(TEXT("U61"), 1.f), Fx = W * 0.990f - Fw, Fy = H * 0.985f - Fh;
	const float HoleW = Fw * 0.80f, HoleH = Fh * 0.738f, Ar = float(Sz.Y / Sz.X);
	const float MwF = FMath::Min(HoleW, HoleH / FMath::Max(0.1f, Ar));
	// 見え 5 = お手本の八角（右 0.997・下 0.985・幅 0.169 W = 画素で正方形）。中の盤面 = 八角の内の 0.80
	const float Ow5 = W * 0.169f, Oh5 = Ow5, Ox5 = W * 0.997f - Ow5, Oy5 = H * 0.985f - Oh5;
	const float Mw5 = FMath::Min(Ow5 * 0.78f, Oh5 * 0.78f / FMath::Max(0.1f, Ar));
	const float Mw = G5 ? Mw5 : (bMapFrame ? MwF : W * 0.150f), Mh = Mw * Ar;
	const float Mx = G5 ? Ox5 + (Ow5 - Mw) * 0.5f : (bMapFrame ? Fx + Fw * 0.100f + (HoleW - Mw) * 0.5f : W * 0.992f - Mw);
	const float My = G5 ? Oy5 + (Oh5 - Mh) * 0.5f : (bMapFrame ? Fy + Fh * 0.166f + (HoleH - Mh) * 0.5f : H * 0.985f - Mh);"""),
("""	if (bMapFrame)
	{
		// 暗い板 = 枠の穴そのものの形（T_CC_U61_Fill = xgear_ui_prep の穴の塗り）。🔴 批評 1（役 C）: 四角い板は角が八角の枠の外へはみ出した・3 本の帯は内側に四角い切り欠きが見えた""",
 """	if (G5)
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
		// 暗い板 = 枠の穴そのものの形（T_CC_U61_Fill = xgear_ui_prep の穴の塗り）。🔴 批評 1（役 C）: 四角い板は角が八角の枠の外へはみ出した・3 本の帯は内側に四角い切り欠きが見えた"""),
("""	if (!bMapFrame) { Dot(FVector2D::ZeroVector, 2.5f * Sb, CoreC); }""",
 """	if (!bMapIcons) { Dot(FVector2D::ZeroVector, 2.5f * Sb, CoreC); }"""),
("""			if (bMapFrame) { LText(Canvas, F, Q.X + H * 0.021f, Q.Y - H * 0.024f, FString::Printf(TEXT("%d"), Ks + 1), Lift(C, 0.3f), Sb * 0.8f, 1); }   // β P2: 印の右上（印に重ねない）""",
 """			if (bMapIcons) { LText(Canvas, F, Q.X + H * 0.021f, Q.Y - H * 0.024f, FString::Printf(TEXT("%d"), Ks + 1), Lift(C, 0.3f), Sb * 0.8f, 1); }   // β P2: 印の右上（印に重ねない）"""),
("""	const bool bSelfPart = bMapFrame && HasPart(TEXT("U64"));""",
 """	const bool bSelfPart = bMapIcons && HasPart(TEXT("U64"));"""),
("""	if (bMapFrame)
	{
		// 🔴 β P2: 枠と印は道の折れ線と線の上（一覧の Over）。順 = 枠 → コア → サブ拠点 → 自機
		LTex(Fx, Fy, Fw, Fh, TEXT("U61"), FLinearColor::White, 0.f, true);
		const float Sk = H * 0.032f;   // 印の大きさ（1080p で 35 px）""",
 """	if (bMapIcons)
	{
		// 🔴 β P2: 枠と印は道の折れ線と線の上（一覧の Over）。順 = 枠 → コア → サブ拠点 → 自機。🔴 §5v-1: 見え 5 = 枠なし
		if (bMapFrame) { LTex(Fx, Fy, Fw, Fh, TEXT("U61"), FLinearColor::White, 0.f, true); }
		const float Sk = H * (G5 ? 0.030f : 0.032f);   // 印の大きさ（1080p で 35 px / 見え 5 = 32 px）"""),
# ---- 味方の一覧: 見え 5 = お手本の名簿（左上・1 行 0.060 H・顔の窓 + 名前 + HP の棒）
("""	// 板 1 枚（後ろをぼかす）: 1 行 = 紋章（役 = ロール名の代わり）・名前（細い書体）・HP の棒。倒れている = 紋章を暗く + 砕けた結晶の印（「撃破」の字の代わり）
	const float Rh = H * 0.050f, X0 = W * 0.008f, Y0 = H * 0.012f, Aw = W * 0.140f, Ah = Rh * float(Al.Num()) + H * 0.010f;
	LGlass(X0, Y0, Aw, Ah, H * 0.010f);""",
 """	// 板 1 枚（後ろをぼかす）: 1 行 = 紋章（役 = ロール名の代わり）・名前（細い書体）・HP の棒。倒れている = 紋章を暗く + 砕けた結晶の印（「撃破」の字の代わり）
	if (G5)
	{
		// 🔴 見え 5 = お手本の名簿: 左上（横 0.005〜0.122・縦 0.067 から 1 行 0.060 H）。1 行 = 顔の窓（お手本は機体の絵 = 🔴 素材が要る → 今は役の紋章を大きく）+ 名前 + HP の棒（お手本の役の名の行は紋章が顔の窓へ入った = 字を出さない）
		const float Rp = H * 0.060f, Rh5 = H * 0.048f, Y05 = H * 0.067f, Fw5 = W * 0.037f;
		LGlass(W * 0.003f, Y05 - H * 0.005f, W * 0.120f, Rp * float(Al.Num()) - (Rp - Rh5) + H * 0.010f, H * 0.008f, GlassEdge, GlassA() * 0.70f);
		const float Npx5 = FMath::Max(LookMinPx, 9.f);
		for (int32 i = 0; i < Al.Num(); ++i)
		{
			const AXGearCCPawn* A = Al[i];
			int32 Hp = -1;
			if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
			const float Yr = Y05 + Rp * float(i);
			const int32 Ri = FMath::Clamp(int32(A->RoleIdx), 0, RoleCount() - 1);
			LGlass(W * 0.006f, Yr, Fw5, Rh5, H * 0.006f, FLinearColor(CM.R, CM.G, CM.B, A->bDead ? 0.25f : 0.60f), 0.55f, false);   // 顔の窓
			if (HasPart(RoleEmblem(Ri))) { LIcon(W * 0.006f + Fw5 * 0.5f, Yr + Rh5 * 0.5f, Rh5 * 0.86f, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.40f : 1.15f, 0.f, false, A->bDead ? 0.7f : 1.f, 0.5f); }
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
	LGlass(X0, Y0, Aw, Ah, H * 0.010f);"""),
# ---- 撃破の列: 見え 5 = 右上（お手本の右上の札の所の上の端）
("""	const float Rh = H * 0.038f, Fw = W * 0.090f, Fx = W * 0.992f - Fw, Fy = H * 0.012f, Fh = Rh * float(Rows.Num()) + H * 0.010f;""",
 """	const float Rh = H * (G5 ? 0.034f : 0.038f), Fw = W * (G5 ? 0.084f : 0.090f), Fx = W * 0.992f - Fw, Fy = H * (G5 ? 0.060f : 0.012f), Fh = Rh * float(Rows.Num()) + H * 0.010f;   // 見え 5 = お手本の右上の札の高さから"""),
# ---- 知らせ: 見え 5 = コアの棒の下
("""	const float Is = H * 0.032f, Sn = Sb * 1.4f, Ph = H * 0.048f, Yc = H * 0.160f;""",
 """	const float Is = H * (G5 ? 0.028f : 0.032f), Sn = Sb * (G5 ? 1.2f : 1.4f), Ph = H * (G5 ? 0.042f : 0.048f), Yc = H * (G5 ? 0.178f : 0.160f);   // 見え 5 = コアの制圧の棒と相の時計の下"""),
# ---- 撃破（中央下）: 見え 5 = 小さく
("""	const float Is = H * 0.040f, Pw = Is * 2.f + H * 0.040f, Ph = H * 0.056f;""",
 """	const float Is = H * (G5 ? 0.034f : 0.040f), Pw = Is * 2.f + H * 0.040f, Ph = H * (G5 ? 0.048f : 0.056f);"""),
# ---- 機体の上の札: 画面の内へ寄せる（§5v-3）
("""	const float X0 = Xc - (Es + Gap + Tw) * 0.5f, Cy = FMath::Max(Yb - Es * 0.55f, H * 0.02f);""",
 """	float X0 = Xc - (Es + Gap + Tw) * 0.5f;
	const float Cy = FMath::Max(Yb - Es * 0.55f, H * 0.02f);
	{
		// 🔴 §5v-3（Ric の画: 右の端で味方の名札が「HARRO」と切れた）= 札の箱ごと画面の内へ寄せる（見え 5・xgear.CCHudTagClamp 0 = 寄せない = 陰性対照）
		const float Wsc = Canvas->ClipX, Mg = Wsc * 0.006f, Tot = Es + Gap + Tw;
		if (X0 < Mg || X0 + Tot > Wsc - Mg)
		{
			if (G5 && GXGearCCHudTagClamp != 0) { X0 = FMath::Clamp(X0, Mg, Wsc - Mg - Tot); ++LookTagClampN; }
			else if (X0 < 0.f || X0 + Tot > Wsc) { ++LookTagCrossN; }
		}
	}"""),
])

append(L, r'''
// ════════════════════════════════════════════════════════════════════════════════════════════════
// 🔴 β P2（Ric 2026-11-24・docs/78 §5v + 追記「お手本の配置に寄せる」・xgear.CCHudLook 5）
//   お手本 = concept/ref/CORE_CONQUEST/hud_goal_ref.png（Ric 自身の目標の画像 = 配置と見た目を写してよい）。配置の監査 = tools/look/beta/ui/layout_audit.md
//   §5v-1 左下（U52）と右下（U61）の枠を外してガラス（中身はそのまま）/ スキルの枠 U51 は残す（Ric が細い線の枠に作り直す = 差し替えは 1 枚）
//   §5v-3 区切りの帯 = 印と動き / 名札は画面の内 / キーの札 = 暗いガラスの小札に白い字
//   🔴 お手本にあってゲームに無い物（レベル・資源 3 つ・チャット・システムの流れの文・通信の強さ・右上の作戦の札・ロゴ）は作らない。字の多い所は印と数字で同じ場所を占める（§5u）
//   🔴 字の大きさの下限（LookMinPx = 画面の高さ × 0.0205）は変えない = お手本の小さい字（「100 / 100」ほか）の所は下限の字で置く
// ════════════════════════════════════════════════════════════════════════════════════════════════
bool AXGearCCHUD::LookIsGlass5() const { return GL != nullptr && G5; }

void AXGearCCHUD::RequestAreaLog(const FString& Tag) { GXGearCCHudAreaTag = Tag; }

void AXGearCCHUD::LookWorldMark(bool bBegin)
{
	if (!GL) { return; }
	const int32 O = bBegin ? 0 : 4;
	LookWorldIdx[O + 0] = GL->Plates.Num(); LookWorldIdx[O + 1] = GL->Texts.Num(); LookWorldIdx[O + 2] = GL->Over.Num(); LookWorldIdx[O + 3] = GL->Lines.Num();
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
	const float Hb = H * 0.042f;
	LGlass(W * 0.330f, 0.f, W * 0.144f, Hb, H * 0.006f, FLinearColor(CM.R, CM.G, CM.B, 0.85f), -1.f, true, FLinearColor(CM.R * 0.20f, CM.G * 0.20f, CM.B * 0.30f, 1.f));
	LGlass(W * 0.526f, 0.f, W * 0.144f, Hb, H * 0.006f, FLinearColor(CT.R, CT.G, CT.B, 0.85f), -1.f, true, FLinearColor(CT.R * 0.30f, CT.G * 0.16f, CT.B * 0.20f, 1.f));
	LGlass(W * 0.474f, 0.f, W * 0.052f, Hb * 0.88f, H * 0.006f, FLinearColor(1.f, 1.f, 1.f, 0.18f), 0.55f, false);
	LLine(Canvas, W * 0.315f, Hb + 1.f, W * 0.685f, Hb + 1.f, FLinearColor(0.80f, 0.90f, 1.f, 0.35f), 1.f);
	const float Sc = Sb * 2.15f, Ys = Hb * 0.5f - LTextH(Canvas, F, Sc) * 0.52f;
	LText(Canvas, F, W * 0.462f, Ys, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Mine))), Lift(CM, 0.35f), Sc, 2);
	LText(Canvas, F, W * 0.538f, Ys, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Theirs))), Lift(CT, 0.35f), Sc, 0);
	const FLinearColor ClockC = bOver ? Hot : (bEndg ? Amber : FLinearColor::White);
	LText(Canvas, F, W * 0.5f, Hb * 0.44f - LTextH(Canvas, F, Sc) * 0.52f, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, Sc, 1);
	// ② ◆◆◆ = 拠点 3 つ（サブ 1・コア・サブ 2）の持ち主: 左の 3 つ = 味方が持っている所が塗り / 右の 3 つ = 相手が持っている所が塗り
	{
		const int8 Own[3] = { G->SubOwner0, G->CoreOwner, G->SubOwner1 };
		const float Yd = Hb + H * 0.011f, Rd = H * 0.0068f;
		for (int32 s = 0; s < 3; ++s)
		{
			const float Xl = W * (0.362f + 0.015f * float(s)), Xr = W * (0.608f + 0.015f * float(s));
			if (Own[s] == Mine) { FillDiamond(Xl, Yd, Rd, FLinearColor(Lift(CM, 0.25f).R, Lift(CM, 0.25f).G, Lift(CM, 0.25f).B, 0.95f)); } else { GlyphDiamond(Xl, Yd, Rd, FLinearColor(CM.R, CM.G, CM.B, 0.45f), 1.2f); }
			if (Own[s] == Theirs) { FillDiamond(Xr, Yd, Rd, FLinearColor(Lift(CT, 0.25f).R, Lift(CT, 0.25f).G, Lift(CT, 0.25f).B, 0.95f)); } else { GlyphDiamond(Xr, Yd, Rd, FLinearColor(CT.R, CT.G, CT.B, 0.45f), 1.2f); }
		}
	}
	// ③ 見出し = 拠点の印 3 つ（お手本の「中央コアの制圧（争奪）」の所を印で）
	LGlass(W * 0.405f, H * 0.058f, W * 0.190f, H * 0.040f, H * 0.008f);
	const float Yi = H * 0.078f, Is = H * 0.030f, Rr = Is * 0.72f;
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
	Site(W * 0.450f, TEXT("U63"), 1, G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
	Site(W * 0.500f, TEXT("U62"), 0, G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
	Site(W * 0.550f, TEXT("U63"), 2, G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);
	// ④ コアの制圧の棒（綱引き）: 味方の分 = 左から青 / 相手の分 = 右から赤。持ち主が居る = 持ち主が 100%・相手が制圧中ならその分だけ相手の色が食い込む
	{
		LGlass(W * 0.345f, H * 0.100f, W * 0.310f, H * 0.033f, H * 0.008f);
		const int8 OwnC = G->CoreOwner, Cap = G->CoreCapTeam;
		const float Pg = FMath::Clamp(G->CoreProgress, 0.f, 1.f);
		float Km = 0.f, Kt = 0.f;
		if (OwnC == Mine) { Km = 1.f; if (Cap == Theirs) { Kt = Pg; Km = 1.f - Pg; } }
		else if (OwnC == Theirs) { Kt = 1.f; if (Cap == Mine) { Km = Pg; Kt = 1.f - Pg; } }
		else { if (Cap == Mine) { Km = Pg; } else if (Cap == Theirs) { Kt = Pg; } }
		const float Bx0 = W * 0.398f, Bx1 = W * 0.602f, By = H * 0.110f, Bh = H * 0.013f, Bl = Bx1 - Bx0;
		LTile(Canvas, Bx0, By, Bl, Bh, FLinearColor(0.f, 0.f, 0.02f, 0.50f));
		LTile(Canvas, Bx0, By, Bl * Km, Bh, FLinearColor(CM.R, CM.G, CM.B, 0.95f));
		LTile(Canvas, Bx1 - Bl * Kt, By, Bl * Kt, Bh, FLinearColor(CT.R, CT.G, CT.B, 0.95f));
		LLine(Canvas, W * 0.5f, By - H * 0.003f, W * 0.5f, By + Bh + H * 0.003f, FLinearColor(1.f, 1.f, 1.f, 0.85f), 1.5f);
		if (G->bCoreContested)
		{
			const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f));
			const FLinearColor Ac(Amber.R, Amber.G, Amber.B, Pu);
			LLine(Canvas, Bx0, By - 1.f, Bx1, By - 1.f, Ac, 2.f); LLine(Canvas, Bx0, By + Bh + 1.f, Bx1, By + Bh + 1.f, Ac, 2.f);
		}
		const float Sp = Sb * 1.10f, Yp = By + Bh * 0.5f - LTextH(Canvas, F, Sp) * 0.5f;
		LText(Canvas, F, W * 0.392f, Yp, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Km * 100.f)), Lift(CM, 0.35f), Sp, 2);
		LText(Canvas, F, W * 0.608f, Yp, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Kt * 100.f)), Lift(CT, 0.35f), Sp, 0);
	}
	// ⑤ 相（砂時計）+ 終盤までの時計 = 棒の下（板を作らない）。帯が出ている間は出さない
	if (!bLookBannerOn)
	{
		const float ToEnd = G->EndgameAtSec - G->Elapsed(), Yp = H * 0.138f, Gr = H * 0.0085f;
		const float Sc2 = Sb * 1.0f, Th2 = LTextH(Canvas, F, Sc2);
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
	// 札（役）
	LGlass(W * 0.014f, H * 0.806f, W * 0.104f, H * 0.042f, H * 0.008f, FLinearColor(CM.R, CM.G, CM.B, 0.75f), -1.f, true, FLinearColor(CM.R * 0.20f, CM.G * 0.20f, CM.B * 0.30f, 1.f));
	if (HasPart(RoleEmblem(Ri))) { LIcon(W * 0.047f, H * 0.827f, H * 0.034f, RoleEmblem(Ri), CM, 0.30f, 1.15f, 0.f, false, 1.f, 0.5f); }
	// 板
	LGlass(W * 0.005f, H * 0.848f, W * 0.275f, H * 0.128f, H * 0.012f);
	// 顔の窓
	LGlass(W * 0.013f, H * 0.858f, W * 0.059f, H * 0.108f, H * 0.008f, FLinearColor(CM.R, CM.G, CM.B, 0.55f), 0.55f, false);
	if (HasPart(RoleEmblem(Ri))) { LIcon(W * 0.0425f, H * 0.912f, H * 0.078f, RoleEmblem(Ri), CM, 0.30f, 1.2f, 0.f, false, 1.f, 0.5f); }
	// HP の数（右ぞろえ = お手本の「9,820 / 10,500」の所）
	const float K = Me->HP / FMath::Max(1.f, Me->MaxHP);
	LookHpGhost = (K >= LookHpGhost) ? K : FMath::Max(K, LookHpGhost - Dt * 0.6f);
	const FString S1 = FString::Printf(TEXT("%d"), FMath::CeilToInt(Me->HP)), S2 = FString::Printf(TEXT(" / %d"), FMath::RoundToInt(Me->MaxHP));
	const float Sh = Sb * 1.40f, Sm = Sb * 0.95f;
	const float W2 = LTextW(Canvas, F, S2, Sm), W1 = LTextW(Canvas, F, S1, Sh), Xr = W * 0.258f;
	const float Yh = H * 0.861f, Th = LTextH(Canvas, F, Sh);
	LText(Canvas, F, Xr - W2 - W1, Yh, S1, K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f), Sh, 0);
	LText(Canvas, F, Xr - W2, Yh + (Th - LTextH(Canvas, F, Sm)) * 0.78f, S2, FLinearColor(0.82f, 0.87f, 0.94f), Sm, 0);
	// 棒 3 本: 印の列 = 0.092 W（お手本の「HP」「EN」「BOOST」の字の所）
	const float Gx = W * 0.092f, Bx0 = W * 0.105f;
	GlyphPlus(Gx, H * 0.903f, H * 0.0060f, FLinearColor(0.80f, 0.95f, 0.85f, 1.f), 1.8f);
	LGauge(Canvas, Bx0, H * 0.896f, W * 0.258f - Bx0, H * 0.014f, K, HpCol(K), LookHpGhost);
	if (K < 0.25f)
	{
		const float Pu = 0.35f + 0.30f * (0.5f + 0.5f * FMath::Sin(Rt * 12.57f));
		LTile(Canvas, 0.f, H * 0.992f, W, H * 0.008f, FLinearColor(1.f, 0.30f, 0.25f, Pu));
		LTile(Canvas, 0.f, 0.f, W, H * 0.006f, FLinearColor(1.f, 0.30f, 0.25f, Pu * 0.8f));
	}
	// EN（ディフェンダー = 壁の回数・オペレーター = 飛行）= 棒 + 右の数（お手本の「100 / 100」は字の下限で棒の右へ）
	{
		const int32 Meter = Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN));
		const float MeterK = Me->RoleIdx == 1 ? float(Meter) / 2.f : float(Meter) / 100.f;
		const float Cyr = H * 0.929f;
		if (Me->RoleIdx == 1) { GlyphWall(Gx, Cyr, H * 0.0075f, FLinearColor(0.80f, 0.90f, 1.f, 1.f), 1.6f); }
		else if (Me->RoleIdx == 3) { GlyphWing(Gx, Cyr, H * 0.0075f, FLinearColor(0.80f, 0.90f, 1.f, 1.f), 1.6f); }
		else { GlyphBolt(Gx, Cyr, H * 0.0075f, FLinearColor(0.80f, 0.90f, 1.f, 1.f), 1.8f); }
		const float NumW = LTextW(Canvas, F, TEXT("100"), Sm) + W * 0.006f;
		LGauge(Canvas, Bx0, Cyr - H * 0.0045f, (W * 0.258f - NumW) - Bx0, H * 0.009f, MeterK, FLinearColor(0.40f, 0.80f, 1.f, 0.95f));
		LText(Canvas, F, W * 0.258f, Cyr - LTextH(Canvas, F, Sm) * 0.5f, FString::Printf(TEXT("%d"), Meter), FLinearColor(0.9f, 0.95f, 1.f), Sm, 2);
	}
	// ブースト = 6 つに区切った棒（お手本の「BOOST」の段の作り・% の数は出さない）
	if (Me->Move && Me->Move->HasBoost())
	{
		const bool bLow = Me->Move->BoostMeter < Me->Move->BoostMinStart || Me->Move->bBoostLock;
		const float Cyr = H * 0.953f, Bw = W * 0.250f - Bx0, Gp = W * 0.003f, Sw = (Bw - Gp * 5.f) / 6.f, Sh2 = H * 0.010f;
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
	static bool bFitLogged = false;
	if (!bFitLogged)
	{
		bFitLogged = true;
		const float Wmax = LTextW(Canvas, F, TEXT("1600"), Sh) + LTextW(Canvas, F, TEXT(" / 1600"), Sm);
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 見え 5 の自機の板の収まり（1 回）: HP の数の最悪「1600 / 1600」= %.0f px・置ける幅（顔の窓の右 〜 0.258 W）= %.0f px %s"),
		       Wmax, W * 0.258f - W * 0.080f, (Wmax <= W * 0.258f - W * 0.080f) ? TEXT("= 収まる") : TEXT("🔴 はみ出す"));
	}
}
''')
print("ok")
