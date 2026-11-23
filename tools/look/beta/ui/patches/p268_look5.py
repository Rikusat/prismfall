# -*- coding: utf-8 -*-
# p268: 見え 5（Ric 2026-11-24・docs/78 §5v）= 左下と右下の枠を外してガラスへ・全部を小さく端へ・帯を印と動きに・名札を画面の内へ・キーの札・UI の面積の計器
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


# ---------------------------------------------------------------- 既定 = 見え 5
edit(os.path.join(X, "XGearCCCfg.cpp"), [
("""static int32 GXGearCCHudLook = 4;   // 🔴 β P2（Ric 2026-11-24・docs/78 §5u）: ガラスの見えを既定に（推し・戻す = xgear.CCHudLook 3 = 部品の見え / 2 = 前の UMG の見え）""",
 """static int32 GXGearCCHudLook = 5;   // 🔴 β P2（Ric 2026-11-24・docs/78 §5v）: 最小のガラスの見えを既定に（推し・戻す = xgear.CCHudLook 4 = §5u のガラス / 3 = 部品の見え / 2 = 前の UMG の見え）"""),
("""	TEXT("CC: 試合の HUD の見え（4 = 既定 = ガラスの見え〔§5u = 上の部品はガラスの板・言葉は印と色・書体の組 xgear.CCHudFontSet〕/ 3 = 部品の見え〔docs/94〕/ 2 = UMG と UI 用の材の版〔docs/92〕/ 1 = 画面に直に描く版 / 0 = 最初の見え）"));""",
 """	TEXT("CC: 試合の HUD の見え（5 = 既定 = 最小のガラスの見え〔§5v = 左下と右下もガラス・全部を小さく端へ・帯は印と動き・名札は画面の内〕/ 4 = ガラスの見え〔§5u〕/ 3 = 部品の見え〔docs/94〕/ 2 = UMG と UI 用の材の版〔docs/92〕/ 1 = 画面に直に描く版 / 0 = 最初の見え）"));"""),
])

# ---------------------------------------------------------------- HUD の宣言
edit(os.path.join(X, "XGearCCHUD.h"), [
("""	TArray<FIntVector> EventK;          // §5u-3: 知らせの種類（EventQ と同じ並び）X = 種類・Y / Z = 値""",
 """	TArray<FIntVector> EventK;          // §5u-3: 知らせの種類（EventQ と同じ並び）X = 種類・Y / Z = 値
	// 🔴 β P2（Ric 2026-11-24・docs/78 §5v・xgear.CCHudLook 5）: 最小のガラスの見え
	bool LookIsGlass5() const;
	void DrawGlassSelf(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 左下 = 枠を外したガラスの板（小さく角へ）
	void LookWorldMark(bool bBegin);    // §5v-2: 世界に付く印を描く区間の頭と終わり（UI の面積の計器が定位置と分ける）
	static void RequestAreaLog(const FString& Tag);   // §5v-2: 次のフレームの UI の面積を名前つきで記録（撮る口が枚の名前で呼ぶ）
	int32 LookWorldIdx[8] = { -1, -1, -1, -1, -1, -1, -1, -1 };
	int32 LookTagClampN = 0, LookTagCrossN = 0;   // §5v-3: 札が画面の端で切れる所を内へ寄せた回数・寄せずに切れた回数（xgear.CCHudTagClamp 0 = 陰性対照）
	float LookTagLogT = -99.f, LookAreaLogT = -99.f;"""),
])

L = os.path.join(X, "XGearCCHUDLook.cpp")
edit(L, [
# ---- CFG
("""static float GXGearCCHudGlassA0 = 0.55f;""",
 """// 🔴 β P2（§5v-3）: 名札（機体の上の札）を画面の内へ寄せる（0 = 寄せない = 陰性対照 = 端で切れる）
static int32 GXGearCCHudTagClamp = 1;
static FAutoConsoleVariableRef CVarXGearCCHudTagClamp(TEXT("xgear.CCHudTagClamp"), GXGearCCHudTagClamp,
	TEXT("CC β P2 §5v: 機体の上の札と当たりの数を画面の内へ寄せる（1 = 既定 / 0 = 寄せない = 端で切れる・陰性対照）"));
// 🔴 β P2（§5v-2）: UI の面積の計器の升（横 160 × 縦 90）を 10 秒ごとに記録する（0 = 撮る口の枚だけ）
static int32 GXGearCCHudAreaLog = 1;
static FAutoConsoleVariableRef CVarXGearCCHudAreaLog(TEXT("xgear.CCHudAreaLog"), GXGearCCHudAreaLog,
	TEXT("CC β P2 §5v: UI の面積の計器 [CC-HUD-AREA] を 10 秒ごとに出す（1 = 既定 / 0 = 撮る口の枚の時だけ）"));
static FString GXGearCCHudAreaTag;   // 撮る口が枚の名前を置く（次の描きで 1 回だけ記録して空に戻す）
static float GXGearCCHudGlassA0 = 0.55f;"""),
# ---- 旗
("""	bool G4 = false;                 // 🔴 β P2（§5u）: このフレームはガラスの見え（見え 4）""",
 """	bool G4 = false;                 // 🔴 β P2（§5u）: このフレームはガラスの見え（見え 4）
	bool G5 = false;                 // 🔴 β P2（§5v）: このフレームは最小のガラスの見え（見え 5 = 左下と右下もガラス・小さく端へ）"""),
("""	G4 = GP && XGearCCCfg::HudLook() >= 4;      // 🔴 β P2（§5u）: ガラスの見え = 書体の組もこのフレームから""",
 """	G4 = GP && XGearCCCfg::HudLook() >= 4;      // 🔴 β P2（§5u）: ガラスの見え = 書体の組もこのフレームから
	G5 = G4 && XGearCCCfg::HudLook() >= 5;      // 🔴 β P2（§5v）: 最小のガラスの見え
	for (int32& Ix : LookWorldIdx) { Ix = -1; }"""),
# ---- フレームの終わり: UI の面積の計器
("""	const int32 NP = HudList.Plates.Num(), NT = HudList.Texts.Num(), NL = HudList.Lines.Num();""",
 """	// 🔴 β P2（§5v-2）: UI の面積の計器 = 描く一覧の板・字・線・折れ線の外接の四角を 160 × 90 の升に塗って数える。
	//   定位置の HUD と、機体に付く印（世界の印の区間 = 名札・コアの方向・撃破の印）を分ける・中央の域（横 0.30〜0.70・縦 0.25〜0.75）は別に。
	//   🔴 数えない物 = 画面に直に描く物（照準・機首の山形・錠・敵の ▽ と括弧と HP の棒）。HUD を切った枚 = 0（陰性対照）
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
			const float Cx = W * 0.5f, Cy = H * 0.225f, Is = H * 0.060f;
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
# ---- 自機の板: 見え 5 = ガラスの板（別の関数）
("""	// ---- 左下: 自機 = 枠 U52（9 スライス・横に伸ばす）+ 暗いガラスの板 + 役の紋章 + HP・計器。上下の辺の真ん中の光の点 = 光の部品（焼き込みの点は消した）----
	{""",
 """	// ---- 左下: 自機 = 枠 U52（9 スライス・横に伸ばす）+ 暗いガラスの板 + 役の紋章 + HP・計器。上下の辺の真ん中の光の点 = 光の部品（焼き込みの点は消した）----
	//      🔴 見え 5（§5v-1）= 枠を外してガラスの板 1 枚（小さく角へ・倒れている間は出さない）= DrawGlassSelf
	if (G5) { DrawGlassSelf(Me, G); }
	else
	{"""),
# ---- スキル: 見え 5 = 小さく下へ・キーの札 = 小さいガラスの札に白い字
("""		const float S = H * 0.100f, Pitch = W * 0.112f, Ys = H * 0.824f;   // 最初の版（0.088）は小さく画面の下で散って見えた""",
 """		const float S = H * (G5 ? 0.084f : 0.100f), Pitch = W * (G5 ? 0.086f : 0.112f), Ys = H * (G5 ? 0.874f : 0.824f);   // 最初の版（0.088）は小さく画面の下で散って見えた / 🔴 §5v-2: 見え 5 = 小さく下へ（真ん中を空ける）"""),
("""			const float Kw = H * 0.030f, Ky = Ys + S - Kw * 0.40f;
			LPlate(Canvas, Xc - Kw * 0.5f, Ky, Kw, Kw, bReady ? FLinearColor(0.88f, 0.93f, 1.f, 0.96f) : FLinearColor(0.22f, 0.24f, 0.30f, 0.92f), FLinearColor(1.f, 1.f, 1.f, 0.f), 0.30f);
			LText(Canvas, F, Xc, Ky + Kw * 0.5f - LTextH(Canvas, F, Sb * 1.0f) * 0.5f, Keys[k], bReady ? FLinearColor(0.03f, 0.04f, 0.07f) : FLinearColor(0.82f, 0.85f, 0.92f), Sb * 1.0f, 1);""",
 """			const float Kw = H * (G5 ? 0.028f : 0.030f), Ky = Ys + S - Kw * 0.40f;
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
# ---- 状態の板: 見え 5 = 小さく・スキルのすぐ上
("""			const float Ig = H * 0.034f, Sn = Sb * 1.35f, Gap = W * 0.010f, Pgh = H * 0.048f, Yg = H * 0.768f;""",
 """			const float Ig = H * (G5 ? 0.030f : 0.034f), Sn = Sb * (G5 ? 1.15f : 1.35f), Gap = W * 0.010f, Pgh = H * (G5 ? 0.042f : 0.048f), Yg = H * (G5 ? 0.816f : 0.768f);   // §5v-2: 見え 5 = 小さく・スキルのすぐ上"""),
# ---- 倒された時: 見え 5 = 小さく下へ
("""			const float Pw = W * 0.200f, Ph = H * 0.110f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.655f;
			LGlass(Px, Py, Pw, Ph, H * 0.014f, FLinearColor(Hot.R, Hot.G, Hot.B, 0.70f));""",
 """			const float Pw = W * (G5 ? 0.150f : 0.200f), Ph = H * (G5 ? 0.080f : 0.110f), Px = W * 0.5f - Pw * 0.5f, Py = H * (G5 ? 0.705f : 0.655f);   // §5v-2: 見え 5 = 小さく下へ
			LGlass(Px, Py, Pw, Ph, H * 0.014f, FLinearColor(Hot.R, Hot.G, Hot.B, 0.70f));"""),
("""			const float Snd = Sb * 3.2f;""", """			const float Snd = Sb * (G5 ? 2.5f : 3.2f);"""),
# ---- 地図: 見え 5 = 枠を外してガラスの板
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
	// 見え 5 = ガラスの板（幅 0.125 W・縦は盤面の縦横の比・高さ 0.26 H まで）の内の余白 0.012 H に盤面
	const float Pad5 = H * 0.012f;
	float Mw5 = W * 0.125f - Pad5 * 2.f, Mh5 = Mw5 * Ar;
	if (Mh5 > H * 0.26f) { Mh5 = H * 0.26f; Mw5 = Mh5 / FMath::Max(0.1f, Ar); }
	const float Mw = G5 ? Mw5 : (bMapFrame ? MwF : W * 0.150f), Mh = Mw * Ar;
	const float Mx = G5 ? W * 0.990f - Pad5 - Mw : (bMapFrame ? Fx + Fw * 0.100f + (HoleW - Mw) * 0.5f : W * 0.992f - Mw);
	const float My = G5 ? H * 0.985f - Pad5 - Mh : (bMapFrame ? Fy + Fh * 0.166f + (HoleH - Mh) * 0.5f : H * 0.985f - Mh);"""),
("""	if (bMapFrame)
	{
		// 暗い板 = 枠の穴そのものの形（T_CC_U61_Fill = xgear_ui_prep の穴の塗り）。🔴 批評 1（役 C）: 四角い板は角が八角の枠の外へはみ出した・3 本の帯は内側に四角い切り欠きが見えた""",
 """	if (G5)
	{
		// 🔴 §5v-1: 地図 = ガラスの板 1 枚（ほかの部品と同じ作り・濃さは盤面の道と印が明るい結晶の前で読める分だけ濃い = 0.60）
		LGlass(Mx - Pad5, My - Pad5, Mw + Pad5 * 2.f, Mh + Pad5 * 2.f, H * 0.014f, GlassEdge, FMath::Max(GlassA(), 0.60f));
	}
	else if (bMapFrame)
	{
		// 暗い板 = 枠の穴そのものの形（T_CC_U61_Fill = xgear_ui_prep の穴の塗り）。🔴 批評 1（役 C）: 四角い板は角が八角の枠の外へはみ出した・3 本の帯は内側に四角い切り欠きが見えた"""),
("""	if (!bMapFrame) { Dot(FVector2D::ZeroVector, 2.5f * Sb, CoreC); }""",
 """	if (!bMapIcons) { Dot(FVector2D::ZeroVector, 2.5f * Sb, CoreC); }"""),
("""			if (bMapFrame) { LText(Canvas, F, Q.X + H * 0.021f, Q.Y - H * 0.024f, FString::Printf(TEXT("%d"), Ks + 1), Lift(C, 0.3f), Sb * 0.8f, 1); }   // β P2: 印の右上（印に重ねない）""",
 """			if (bMapIcons) { LText(Canvas, F, Q.X + H * (G5 ? 0.018f : 0.021f), Q.Y - H * (G5 ? 0.021f : 0.024f), FString::Printf(TEXT("%d"), Ks + 1), Lift(C, 0.3f), Sb * 0.8f, 1); }   // β P2: 印の右上（印に重ねない）"""),
("""	const bool bSelfPart = bMapFrame && HasPart(TEXT("U64"));""",
 """	const bool bSelfPart = bMapIcons && HasPart(TEXT("U64"));"""),
("""	if (bMapFrame)
	{
		// 🔴 β P2: 枠と印は道の折れ線と線の上（一覧の Over）。順 = 枠 → コア → サブ拠点 → 自機
		LTex(Fx, Fy, Fw, Fh, TEXT("U61"), FLinearColor::White, 0.f, true);
		const float Sk = H * 0.032f;   // 印の大きさ（1080p で 35 px）""",
 """	if (bMapIcons)
	{
		// 🔴 β P2: 枠と印は道の折れ線と線の上（一覧の Over）。順 = 枠 → コア → サブ拠点 → 自機。🔴 §5v-1: 見え 5 = 枠なし・印は 1080p で 30 px
		if (bMapFrame) { LTex(Fx, Fy, Fw, Fh, TEXT("U61"), FLinearColor::White, 0.f, true); }
		const float Sk = H * (G5 ? 0.028f : 0.032f);   // 印の大きさ（1080p で 35 px / 見え 5 = 30 px）"""),
# ---- 上の塊: 見え 5 = 小さく
("""	const float Pw = W * 0.320f, Ph = H * 0.100f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.010f;   // p266: 0.30 → 0.32（拠点の印の間隔を広げた分）
	LGlass(Px, Py, Pw, Ph, H * 0.012f);""",
 """	const float Pw = W * (G5 ? 0.270f : 0.320f), Ph = H * (G5 ? 0.086f : 0.100f), Px = W * 0.5f - Pw * 0.5f, Py = H * (G5 ? 0.008f : 0.010f);   // p266: 0.30 → 0.32 / 🔴 §5v-2: 見え 5 = 0.27 × 0.086
	LGlass(Px, Py, Pw, Ph, H * 0.012f);"""),
("""	const float Cw = W * 0.076f, Ch = H * 0.050f, Cy0 = Py + H * 0.007f;
	LGlass(W * 0.5f - Cw * 0.5f, Cy0, Cw, Ch, H * 0.008f, FLinearColor(1.f, 1.f, 1.f, 0.16f), 0.30f, false);""",
 """	const float Cw = W * (G5 ? 0.066f : 0.076f), Ch = H * (G5 ? 0.043f : 0.050f), Cy0 = Py + H * (G5 ? 0.006f : 0.007f);
	LGlass(W * 0.5f - Cw * 0.5f, Cy0, Cw, Ch, H * 0.008f, FLinearColor(1.f, 1.f, 1.f, 0.16f), 0.30f, false);"""),
("""	const float Sc = Sb * 2.4f, Ys = Cy0 + Ch * 0.5f - LTextH(Canvas, F, Sc) * 0.52f;""",
 """	const float Sc = Sb * (G5 ? 2.05f : 2.4f), Ys = Cy0 + Ch * 0.5f - LTextH(Canvas, F, Sc) * 0.52f;"""),
("""	const float Ck = Sb * 2.5f;
	LText(Canvas, F, W * 0.5f, Cy0 + Ch * 0.5f - LTextH(Canvas, F, Ck) * 0.52f, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, Ck, 1);
	// ---- 2 段目: 拠点の印（持ち主の色）+ 制圧の輪（進み）+ 制圧の % ・ 争奪 = 琥珀の輪が脈打つ ----
	const float Yi = Py + Ph - H * 0.023f, Is = H * 0.030f, Rr = Is * 0.72f;""",
 """	const float Ck = Sb * (G5 ? 2.15f : 2.5f);
	LText(Canvas, F, W * 0.5f, Cy0 + Ch * 0.5f - LTextH(Canvas, F, Ck) * 0.52f, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, Ck, 1);
	// ---- 2 段目: 拠点の印（持ち主の色）+ 制圧の輪（進み）+ 制圧の % ・ 争奪 = 琥珀の輪が脈打つ ----
	const float Yi = Py + Ph - H * (G5 ? 0.020f : 0.023f), Is = H * (G5 ? 0.026f : 0.030f), Rr = Is * 0.72f;"""),
("""	Site(W * 0.5f - W * 0.080f, TEXT("U63"), 1, G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
	Site(W * 0.5f, TEXT("U62"), 0, G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
	Site(W * 0.5f + W * 0.080f, TEXT("U63"), 2, G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);""",
 """	const float Sx = W * (G5 ? 0.070f : 0.080f);   // §5v-2: 見え 5 = ±0.070（% の字は字の下限 22 px のまま = 詰めすぎると「47%2」に戻る = 最悪の「100%」で 18 px 空く）
	Site(W * 0.5f - Sx, TEXT("U63"), 1, G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
	Site(W * 0.5f, TEXT("U62"), 0, G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
	Site(W * 0.5f + Sx, TEXT("U63"), 2, G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);"""),
("""		const float ToEnd = G->EndgameAtSec - G->Elapsed(), Yp = Py + Ph + H * 0.008f, Gr = H * 0.0095f;
		const float Sc2 = Sb * 1.15f, Th2 = LTextH(Canvas, F, Sc2);""",
 """		const float ToEnd = G->EndgameAtSec - G->Elapsed(), Yp = Py + Ph + H * (G5 ? 0.005f : 0.008f), Gr = H * (G5 ? 0.0085f : 0.0095f);
		const float Sc2 = Sb * (G5 ? 1.0f : 1.15f), Th2 = LTextH(Canvas, F, Sc2);"""),
# ---- 味方の一覧: 見え 5 = 小さく
("""	const float Rh = H * 0.050f, X0 = W * 0.008f, Y0 = H * 0.012f, Aw = W * 0.140f, Ah = Rh * float(Al.Num()) + H * 0.010f;
	LGlass(X0, Y0, Aw, Ah, H * 0.010f);""",
 """	const float Rh = H * (G5 ? 0.040f : 0.050f), X0 = W * 0.008f, Y0 = H * (G5 ? 0.008f : 0.012f), Aw = W * (G5 ? 0.118f : 0.140f), Ah = Rh * float(Al.Num()) + H * 0.010f;   // §5v-2: 見え 5 = 1 行 0.040 H・幅 0.118 W
	LGlass(X0, Y0, Aw, Ah, H * 0.010f);"""),
("""		const float By = Yr + Rh * 0.66f, Bh = H * 0.0065f;""",
 """		const float By = Yr + Rh * (G5 ? 0.72f : 0.66f), Bh = H * (G5 ? 0.0055f : 0.0065f);"""),
# ---- 撃破の列: 見え 5 = 小さく
("""	const float Rh = H * 0.038f, Fw = W * 0.090f, Fx = W * 0.992f - Fw, Fy = H * 0.012f, Fh = Rh * float(Rows.Num()) + H * 0.010f;""",
 """	const float Rh = H * (G5 ? 0.032f : 0.038f), Fw = W * (G5 ? 0.076f : 0.090f), Fx = W * 0.992f - Fw, Fy = H * (G5 ? 0.008f : 0.012f), Fh = Rh * float(Rows.Num()) + H * 0.010f;   // §5v-2"""),
# ---- 知らせ: 見え 5 = 小さく上へ
("""	const float Is = H * 0.032f, Sn = Sb * 1.4f, Ph = H * 0.048f, Yc = H * 0.160f;""",
 """	const float Is = H * (G5 ? 0.026f : 0.032f), Sn = Sb * (G5 ? 1.15f : 1.4f), Ph = H * (G5 ? 0.040f : 0.048f), Yc = H * (G5 ? 0.138f : 0.160f);   // §5v-2"""),
# ---- 撃破（中央下）: 見え 5 = 小さく
("""	const float Is = H * 0.040f, Pw = Is * 2.f + H * 0.040f, Ph = H * 0.056f;""",
 """	const float Is = H * (G5 ? 0.032f : 0.040f), Pw = Is * 2.f + H * 0.040f, Ph = H * (G5 ? 0.046f : 0.056f);   // §5v-2"""),
# ---- 機体の上の札: 画面の内へ寄せる（§5v-3）
("""	const float X0 = Xc - (Es + Gap + Tw) * 0.5f, Cy = FMath::Max(Yb - Es * 0.55f, H * 0.02f);""",
 """	float X0 = Xc - (Es + Gap + Tw) * 0.5f;
	const float Cy = FMath::Max(Yb - Es * 0.55f, H * 0.02f);
	{
		// 🔴 §5v-3（Ric の画: 右の端で味方の名札が「HARRO」と切れた）= 札の箱ごと画面の内へ寄せる（見え 5・xgear.CCHudTagClamp 0 = 寄せない = 陰性対照）
		const float W = Canvas->ClipX, Mg = W * 0.006f, Tot = Es + Gap + Tw;
		const bool bCross = X0 < Mg || X0 + Tot > W - Mg;
		if (bCross)
		{
			if (G5 && GXGearCCHudTagClamp != 0) { X0 = FMath::Clamp(X0, Mg, W - Mg - Tot); ++LookTagClampN; }
			else if (X0 < 0.f || X0 + Tot > W) { ++LookTagCrossN; }
		}
	}"""),
])

append(L, r'''
// ════════════════════════════════════════════════════════════════════════════════════════════════
// 🔴 β P2（Ric 2026-11-24・docs/78 §5v・xgear.CCHudLook 5）: 最小のガラスの見え
//   §5v-1 左下（自機の板 U52）と右下（地図の枠 U61）の枠を外して、上の部品と同じガラスの板に。中身（ゲージ・数字・地図）はそのまま。スキルの枠 U51 は印なので残す
//   §5v-2 UI は最小・画面の端に小さく寄せる・試合の真ん中を空ける（考え方だけ = 写さない線 docs/87 §4）。字の大きさの下限（LookMinPx）は変えない = 小さくするのは板・印・大きい数字
//   §5v-3 区切りの帯 = 印 + 広がる輪の動き（字を出さない）/ 名札は画面の内へ寄せる / 使えるキーの札 = 暗いガラスの小札に白い字
// ════════════════════════════════════════════════════════════════════════════════════════════════
bool AXGearCCHUD::LookIsGlass5() const { return GL != nullptr && G5; }

void AXGearCCHUD::RequestAreaLog(const FString& Tag) { GXGearCCHudAreaTag = Tag; }

void AXGearCCHUD::LookWorldMark(bool bBegin)
{
	if (!GL) { return; }
	const int32 O = bBegin ? 0 : 4;
	LookWorldIdx[O + 0] = GL->Plates.Num(); LookWorldIdx[O + 1] = GL->Texts.Num(); LookWorldIdx[O + 2] = GL->Over.Num(); LookWorldIdx[O + 3] = GL->Lines.Num();
}

void AXGearCCHUD::DrawGlassSelf(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// 左下 = 枠を外したガラスの板（幅 0.165 W・高さ = 中身の行の数で決める・角へ寄せる）。中身 = 紋章・HP の数と棒・EN（壁の回数は Q の札の「×2」と二重 = 出さない）・ブースト。
	//   🔴 倒れている間は出さない（批評 2 人: 空の箱だけが残る）
	if (Me->bDead) { LookHpGhost = 0.f; return; }
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sb = FMath::Max(1.f, H / 720.f), Rt = GetWorld()->GetTimeSeconds(), Dt = GetWorld()->GetDeltaSeconds();
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	auto HpCol = [](float K) { return K > 0.5f ? FLinearColor(0.45f, 0.88f, 0.55f, 0.95f) : (K > 0.25f ? FLinearColor(1.f, 0.78f, 0.28f, 0.95f) : FLinearColor(1.f, 0.38f, 0.32f, 0.95f)); };
	const bool bMeter = Me->RoleIdx != 1;                       // ディフェンダーの壁の回数 = Q の札の「×N」が出す（二重を消す = 批評役 B）
	const bool bBoost = Me->Move && Me->Move->HasBoost();
	const float Pad = H * 0.010f, RowHp = H * 0.040f, BarH = H * 0.011f, RowM = H * 0.022f;
	const float Ph = Pad + RowHp + BarH + H * 0.006f + (bMeter ? RowM : 0.f) + (bBoost ? RowM : 0.f) + Pad * 0.6f;
	const float Pw = W * 0.165f, Px = W * 0.010f, Py = H * 0.985f - Ph;
	LGlass(Px, Py, Pw, Ph, H * 0.012f);
	const float X0 = Px + Pad, Xr = Px + Pw - Pad;
	// 1 行目: 紋章 + HP の数（大きい）+「/ 最大」
	const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
	const float E = H * 0.030f;
	float Xn = X0;
	if (HasPart(RoleEmblem(Ri))) { LIcon(X0 + E * 0.5f, Py + Pad + RowHp * 0.5f, E, RoleEmblem(Ri), CM, 0.30f, 1.15f, 0.f, false, 1.f, 0.5f); Xn = X0 + E + W * 0.005f; }
	const float K = Me->HP / FMath::Max(1.f, Me->MaxHP);
	LookHpGhost = (K >= LookHpGhost) ? K : FMath::Max(K, LookHpGhost - Dt * 0.6f);
	const float Sh = Sb * 1.75f, Th = LTextH(Canvas, F, Sh);
	const float Wn = LText(Canvas, F, Xn, Py + Pad + RowHp * 0.5f - Th * 0.52f, FString::Printf(TEXT("%d"), FMath::CeilToInt(Me->HP)), K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f), Sh);
	const float Sm = Sb * 0.95f;
	LText(Canvas, F, Xn + Wn + W * 0.004f, Py + Pad + RowHp * 0.5f - Th * 0.52f + (Th - LTextH(Canvas, F, Sm)) * 0.80f, FString::Printf(TEXT("/ %d"), FMath::RoundToInt(Me->MaxHP)), FLinearColor(0.8f, 0.85f, 0.92f), Sm);
	// 2 行目: HP の棒（太い）
	float Y = Py + Pad + RowHp;
	LGauge(Canvas, X0, Y, Xr - X0, BarH, K, HpCol(K), LookHpGhost);
	if (K < 0.25f)
	{
		const float Pu = 0.35f + 0.30f * (0.5f + 0.5f * FMath::Sin(Rt * 12.57f));
		LTile(Canvas, 0.f, H * 0.992f, W, H * 0.008f, FLinearColor(1.f, 0.30f, 0.25f, Pu));
		LTile(Canvas, 0.f, 0.f, W, H * 0.006f, FLinearColor(1.f, 0.30f, 0.25f, Pu * 0.8f));
	}
	Y += BarH + H * 0.006f;
	// 3・4 行目: 計器（印 + 棒 + 数）。数の欄 = 最悪の「100%」の幅で取る（字の下限 22 px）
	const float Lw = W * 0.020f, NumW = LTextW(Canvas, F, TEXT("100%"), Sm) + W * 0.004f;
	const float Xg = X0 + Lw, Gw = (Xr - NumW) - Xg - W * 0.004f;
	if (bMeter)
	{
		const int32 Meter = (Me->RoleIdx == 3 && Me->Move) ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN);
		const float Cyr = Y + RowM * 0.5f;
		if (Me->RoleIdx == 3) { GlyphWing(X0 + Lw * 0.40f, Cyr, H * 0.0080f, FLinearColor(0.80f, 0.90f, 1.f, 1.f), 1.6f); }
		else { GlyphBolt(X0 + Lw * 0.40f, Cyr, H * 0.0080f, FLinearColor(0.80f, 0.90f, 1.f, 1.f), 1.8f); }
		LGauge(Canvas, Xg, Cyr - H * 0.0040f, Gw, H * 0.008f, float(Meter) / 100.f, FLinearColor(0.45f, 0.75f, 1.f, 0.95f));
		LText(Canvas, F, Xr, Cyr - LTextH(Canvas, F, Sm) * 0.5f, FString::Printf(TEXT("%d"), Meter), FLinearColor(0.9f, 0.95f, 1.f), Sm, 2);
		Y += RowM;
	}
	if (bBoost)
	{
		const bool bLow = Me->Move->BoostMeter < Me->Move->BoostMinStart || Me->Move->bBoostLock;
		const float Cyr = Y + RowM * 0.5f;
		GlyphBoost(X0 + Lw * 0.40f, Cyr, H * 0.0080f, bLow ? FLinearColor(0.7f, 0.72f, 0.78f) : FLinearColor(0.9f, 0.94f, 1.f), 1.8f);
		LGauge(Canvas, Xg, Cyr - H * 0.0040f, Gw, H * 0.008f, Me->Move->BoostMeter, bLow ? FLinearColor(0.55f, 0.58f, 0.64f, 0.9f) : (Me->Move->bBoosting ? FLinearColor(1.f, 1.f, 1.f, 0.98f) : FLinearColor(0.80f, 0.86f, 1.0f, 0.92f)));
		LLine(Canvas, Xg + Gw * Me->Move->BoostMinStart, Cyr - H * 0.0060f, Xg + Gw * Me->Move->BoostMinStart, Cyr + H * 0.0060f, FLinearColor(0.f, 0.f, 0.f, 0.9f), 1.5f);
		LText(Canvas, F, Xr, Cyr - LTextH(Canvas, F, Sm) * 0.5f, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Me->Move->BoostMeter * 100.f)), FLinearColor(0.9f, 0.95f, 1.f), Sm, 2);
	}
	// 一度だけ: 最悪の数で中身が板の内に収まるかを記録（字の下限があるので小さくできない所の確かめ）
	static bool bFitLogged = false;
	if (!bFitLogged)
	{
		bFitLogged = true;
		const float WnMax = LTextW(Canvas, F, TEXT("1600"), Sh) + W * 0.004f + LTextW(Canvas, F, TEXT("/ 1600"), Sm);
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 見え 5 の自機の板の収まり（1 回）: 板 %.0f × %.0f px ｜ 1 行目の最悪「1600 / 1600」= %.0f px（内の幅 %.0f px）%s ｜ 数の欄「100%%」= %.0f px・棒 %.0f px"),
		       Pw, Ph, (Xn - X0) + WnMax, Xr - X0, ((Xn - X0) + WnMax <= Xr - X0) ? TEXT("= 収まる") : TEXT("🔴 はみ出す"), NumW, Gw);
	}
}
''')
print("ok")
