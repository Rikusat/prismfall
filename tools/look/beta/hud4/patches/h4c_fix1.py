# -*- coding: utf-8 -*-
"""HUD4c（Ric 2026-12-16・docs/94 §2.22・docs/78 §5z-39・40）の直し 1:
  1. リスポーンの見出し「倒されました」の点滅 = 2.0 秒で 1 往復の sine・最も暗い 0.35・字と後ろの光のにじみを同じ位相・
     入り（0.30〜0.55 秒）の後に明るい所から始める・小数が入った後も続ける・出る時（出撃）に止める（口 xgear.CCResp4BlinkPeriod 2.0 / xgear.CCResp4BlinkMin 0.35）
  2. 訂正（ディレクター）: 秒読みの輪を回る白い光 = 見本 v3・v4 に在る → xgear.CCResp4Sweep の既定 1・形を見本へ
     （残り 5.00 で始まり 0.35 秒で 1 周・真上から時計回り・ease-in-out・白い頭 + 後ろへ 0.54 rad の尾 6 つ〔0.9 から 0.15 ずつ〕・強さ sin(π × 進み)・太さ 4.2 px・半径 111 = 見本を画素で測った所）
  3. 勝利の題字 VICTORY = Chakra Petch Bold Italic（組 8 の数字の字）・152 px（見本の題字 648 × 105 px）。Tomorrow の資産は残す（使う所だけ無くす）
  4. 撃破の札の重なり: 世界に付く印（コアの方向の印と距離・名札・敵の印・撃破の印）が定位置の HUD と同じ一覧の後ろに積まれ、板と字の上に描かれた
     → 世界の印を別の一覧（HudListWorld）へ分け、ウィジェットが定位置の HUD より先に描く（xgear.CCHudWorldUnder 1 = 既定 / 0 = 前）
     + 計器 [CC-HUD-LAYER]（xgear.CCHudLayerLog 1 = 重なりを名指し）+ 撮る口 15（xgear.CCShotLayer N = 重なり始めた瞬間を時間を止めて 板の下 / 板の上 で撮る）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after, ins_before, NL  # noqa: E402


def rline(s, frag, new):
    """frag を含む 1 行（1 つだけ）を new で置き換える（先頭のタブは元のまま）"""
    ls = s.split(NL)
    hits = [i for i, l in enumerate(ls) if frag in l]
    assert len(hits) == 1, (frag[:80], len(hits))
    i = hits[0]
    ind = ls[i][:len(ls[i]) - len(ls[i].lstrip("\t"))]
    ls[i] = ind + new
    return NL.join(ls)


# ════ XGearCCHUDLook.cpp ════
L = "XGearCCHUDLook.cpp"
s = load(L)
# ---- 4: 世界の印の層の口と前の一覧の控え（GL の隣）----
s = ins_after(s, "FXGearCCHudList* GL = nullptr;", [
    "FXGearCCHudList* GLWorldPrev = nullptr;   // 🔴 HUD4c 4: 世界の印の区間の前の一覧（区間の終わりで戻す）",
    "int32 GXGearCCHudWorldUnder = 1;",
    "FAutoConsoleVariableRef CVarXGearCCHudWorldUnder(TEXT(\"xgear.CCHudWorldUnder\"), GXGearCCHudWorldUnder, TEXT(\"CC HUD4c 4（Ric の確認部屋の 3 枚目・docs/94 §2.22）: 世界に付く印（コアの方向の印と距離・名札・敵の印・撃破の印）を定位置の HUD の板の下へ描く（1 = 既定 = 別の一覧を先に描く / 0 = 前 = 同じ一覧の後ろ = 板と字の上）\"));",
])
s = rep(s, "\tHudListStore.Reset();   // 🔴 HUD4 段 C: 3 段目\n",
        "\tHudListStore.Reset();   // 🔴 HUD4 段 C: 3 段目\n\tHudListWorld.Reset();   // 🔴 HUD4c 4: 世界に付く印の層\n\tGLWorldPrev = nullptr;\n")
# ---- 4: LookWorldMark = 区間の頭で世界の印の一覧へ・終わりで戻す ----
s = rep(s, "void AXGearCCHUD::LookWorldMark(bool bBegin)\n{\n\tif (!GL) { return; }\n\tconst int32 O = bBegin ? 0 : 4;\n"
           "\tLookWorldIdx[O + 0] = GL->Plates.Num(); LookWorldIdx[O + 1] = GL->Texts.Num(); LookWorldIdx[O + 2] = GL->Over.Num(); LookWorldIdx[O + 3] = GL->Lines.Num();\n}\n",
        "void AXGearCCHUD::LookWorldMark(bool bBegin)\n{\n"
        "\tif (!bBegin && GLWorldPrev) { GL = GLWorldPrev; GLWorldPrev = nullptr; }   // 🔴 HUD4c 4: 区間の終わり = 元の一覧へ戻す\n"
        "\tif (!GL) { return; }\n\tconst int32 O = bBegin ? 0 : 4;\n"
        "\tLookWorldIdx[O + 0] = GL->Plates.Num(); LookWorldIdx[O + 1] = GL->Texts.Num(); LookWorldIdx[O + 2] = GL->Over.Num(); LookWorldIdx[O + 3] = GL->Lines.Num();\n"
        "\t// 🔴 HUD4c 4（Ric の確認部屋の 3 枚目・docs/94 §2.22）: 世界に付く印は定位置の HUD の板の下へ = 別の一覧（ウィジェットが先に描く）。\n"
        "\t//    前 = 同じ一覧の後ろに積んだ = 板と字の上に描かれた（左の端に留めたコアの方向の印と距離の字が、撃破の札と味方の列の上に重なった）\n"
        "\tif (bBegin && GXGearCCHudWorldUnder != 0 && GL == &HudList) { GLWorldPrev = GL; GL = &HudListWorld; }\n}\n")
# ---- 4: UI の面積の計器 = 世界の印の層も「機体に付く印」として数える ----
s = ins_before(s, "for (const FXGearCCHudPoly& Pl : HudList.Polys)", [
    "// 🔴 HUD4c 4: 世界に付く印の層（xgear.CCHudWorldUnder 1）= 全部 機体に付く印",
    "for (const FXGearCCHudPlate& P : HudListWorld.Plates) { PlateRect(P, 2); }",
    "for (const FXGearCCHudPlate& P : HudListWorld.Over) { PlateRect(P, 2); }",
    "for (const FXGearCCHudText& T : HudListWorld.Texts) { if (T.S.IsEmpty()) { continue; } const float Tw = UXGearCCHudWidget::MeasurePx(T.S, T.Px, T.Face).X; const float X0 = T.Pos.X - (T.Align == 1 ? Tw * 0.5f : (T.Align == 2 ? Tw : 0.f)); Mark(X0, T.Pos.Y, X0 + Tw, T.Pos.Y + T.Px * 1.25f, 2); }",
    "for (const FXGearCCHudLine& Ln : HudListWorld.Lines) { const float Hw = FMath::Max(1.f, Ln.Th) * 0.5f; Mark(FMath::Min(Ln.A.X, Ln.B.X) - Hw, FMath::Min(Ln.A.Y, Ln.B.Y) - Hw, FMath::Max(Ln.A.X, Ln.B.X) + Hw, FMath::Max(Ln.A.Y, Ln.B.Y) + Hw, 2); }",
])
# ---- 4: 終盤の暗闇の HUD の暗さ = 世界の印の層にも（前 = 同じ一覧で暗くなっていた）----
s = ins_after(s, "for (FXGearCCHudPoly& Po : HudList.Polys) { Dm(Po.Col); }", [
    "for (FXGearCCHudPlate& P : HudListWorld.Plates) { Dm(P.Tint); Dm(P.FillCol); Dm(P.EdgeCol); }   // 🔴 HUD4c 4: 世界に付く印の層も",
    "for (FXGearCCHudPlate& P : HudListWorld.Over) { Dm(P.Tint); Dm(P.FillCol); Dm(P.EdgeCol); }",
    "for (FXGearCCHudText& Tx : HudListWorld.Texts) { Dm(Tx.Col); }",
    "for (FXGearCCHudLine& Ln : HudListWorld.Lines) { Dm(Ln.Col); }",
])
# ---- 4: 計器 [CC-HUD-LAYER] + ウィジェットへ渡す ----
a = "\tif (HudW) { if (bOverlay && !bLookOverlayList) { HudW->ClearList(); } else { HudW->SetList(MoveTemp(HudList)); HudW->SetTop(MoveTemp(HudListTop)); HudW->SetStore(MoveTemp(HudListStore)); } }"
assert s.count(a) == 1
LAYER = r'''	// 🔴 HUD4c 4（計器・xgear.CCHudLayerLog 1）: 世界に付く印と定位置の HUD（板・字）の重なりを名指しする = [CC-HUD-LAYER]。重なり始め = 撮る口 15 の合図（XGearCCCfg::NoteHudLayerHit）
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
				if (!Fx[j].bText || (Fx[i].Nm == Fx[j].Nm && FVector2f::Distance(Fx[i].B.Min, Fx[j].B.Min) < 6.f)) { continue; }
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
	}'''
s = s.replace(a, LAYER + NL + "\tif (HudW) { if (bOverlay && !bLookOverlayList) { HudW->ClearList(); } else { HudW->SetWorld(MoveTemp(HudListWorld)); HudW->SetList(MoveTemp(HudList)); HudW->SetTop(MoveTemp(HudListTop)); HudW->SetStore(MoveTemp(HudListStore)); } }   // 🔴 HUD4c 4: 世界に付く印の層（いちばん下）" + a[len("\tif (HudW) { if (bOverlay && !bLookOverlayList) { HudW->ClearList(); } else { HudW->SetList(MoveTemp(HudList)); HudW->SetTop(MoveTemp(HudListTop)); HudW->SetStore(MoveTemp(HudListStore)); } }"):])
# ---- 1・2: リスポーンの口（光の尾の既定 1・見出しの点滅の周期）----
s = rep(s, "static int32 GXGearCCResp4Sweep = 0;\n", "static int32 GXGearCCResp4Sweep = 1;   // 🔴 HUD4c 2（ディレクターの訂正）: 見本 v3・v4 に在る = 既定 1（前の版の「見本に無い」は読み違い）\n")
s = rline(s, "CVarXGearCCResp4Sweep(TEXT(\"xgear.CCResp4Sweep\")",
          "static FAutoConsoleVariableRef CVarXGearCCResp4Sweep(TEXT(\"xgear.CCResp4Sweep\"), GXGearCCResp4Sweep, TEXT(\"CC HUD4c 2: 残り 5.00 秒で輪を 1 周する白い光（1 = 既定 = 見本 v3・v4 / 0 = 描かない）。0.35 秒・真上から時計回り・ease-in-out・白い頭 + 尾 0.54 rad（6 つ 0.9 → 0.15）・強さ sin(π × 進み)・太さ 4.2 px・半径 111\"));\n"
          "static float GXGearCCResp4BlinkPeriod = 2.0f;\n"
          "static FAutoConsoleVariableRef CVarXGearCCResp4BlinkPeriod(TEXT(\"xgear.CCResp4BlinkPeriod\"), GXGearCCResp4BlinkPeriod, TEXT(\"CC HUD4c 1（Ric 2026-12-16・docs/94 §2.22）: 見出し「倒されました」の点滅の周期（秒・既定 2.0 = sine で 1 往復）。最も暗い時 = xgear.CCResp4BlinkMin（既定 0.35・下段の点滅と同じ口）\"));")
s = rep(s, "\tbool bGRespBand = false;   // この出撃で真ん中の帯を出した\n",
        "\tbool bGRespBand = false;   // この出撃で真ん中の帯を出した\n\tint32 GRespSweepLog = 0;   // 🔴 HUD4c 2: この倒れで輪を回る光の行を出した（1 = 始め・2 = 終わり）\n\tfloat GRespTitleBlink = 1.f;   // 🔴 HUD4c 1: 見出しの点滅の今の明るさ（記録の行）\n")
s = rep(s, "GRespDecT = -1.f; bGRespBand = false; }", "GRespDecT = -1.f; bGRespBand = false; GRespSweepLog = 0; }")
# ---- 1: 見出しの点滅 ----
s = rep(s, "\t\tLay(TEXT(\"H4R_respawn_title_glow\"), 404.5f, 140.f, 1091.f, 377.f, FLinearColor(Kc.R, Kc.G, Kc.B, Kti), Sc);\n"
           "\t\tLay(TEXT(\"H4R_respawn_title\"), 519.f, 259.f, 872.5f, 138.f, FLinearColor(Kc.R, Kc.G, Kc.B, Kti), Sc);\n",
        "\t\t// 🔴 HUD4c 1（Ric 2026-12-16・docs/94 §2.22）: 見出しの点滅 = 2.0 秒で 1 往復の sine・最も暗い 0.35・字と後ろの光のにじみを同じ位相。\n"
        "\t\t//    入り（0.30〜0.55 秒）が終わってから明るい所から始める・小数が入った後も続ける・出る時（出撃）に止める = 出撃の瞬間の明るさのまま溶ける\n"
        "\t\tconst float Tbk = ((Tp >= 0.f) ? (T - Tp) : T) - 0.55f;\n"
        "\t\tconst float Bp = FMath::Max(0.2f, GXGearCCResp4BlinkPeriod), Bmn = FMath::Clamp(XGearCCCfg::Resp4BlinkMin(), 0.f, 1.f);\n"
        "\t\tconst float Bt = (Tbk <= 0.f) ? 1.f : Bmn + (1.f - Bmn) * (0.5f + 0.5f * FMath::Cos(UE_TWO_PI * Tbk / Bp));\n"
        "\t\tGRespTitleBlink = Bt;\n"
        "\t\tLay(TEXT(\"H4R_respawn_title_glow\"), 404.5f, 140.f, 1091.f, 377.f, FLinearColor(Kc.R, Kc.G, Kc.B, Kti * Bt), Sc);\n"
        "\t\tLay(TEXT(\"H4R_respawn_title\"), 519.f, 259.f, 872.5f, 138.f, FLinearColor(Kc.R, Kc.G, Kc.B, Kti * Bt), Sc);\n")
# ---- 2: 輪を回る白い光（見本 v4 の形）----
a0 = s.index("\t\tif (GXGearCCResp4Sweep != 0 && Td < 0.35f)")
a1 = s.index("\t\tfor (int32 j = 0; j < 5; ++j)", a0)
assert 0 < a1 - a0 < 1500, a1 - a0
SWEEP = r'''		if (GXGearCCResp4Sweep != 0 && Td < 0.35f)
		{
			// 🔴 HUD4c 2（ディレクターの訂正・見本 v4 の 1.81〜2.10 秒を画素で測った = 真上から時計回り・半径 110〜113・幅 4.5〜5 px・尾 約 30°・白）:
			//    0.35 秒で 1 周（ease-in-out）・白い頭 + 後ろへ 0.54 rad の尾（6 つ・0.9 から 0.15 ずつ薄く）・全体の強さ sin(π × 進み)・太さ 4.2 px（1080p）・半径 111
			const float U = FMath::Clamp(Td / 0.35f, 0.f, 1.f), Head = -UE_HALF_PI + UE_TWO_PI * (U * U * (3.f - 2.f * U));
			const float Ik = FMath::Sin(UE_PI * U) * Kr0, Rr = 111.f * K * RingS, Tk = FMath::Max(1.f, 4.2f * K * RingS);
			const float HeadLen = 0.05f, SegLen = 0.54f / 6.f;
			auto Seg = [&](float A0, float A1, float Al)
			{
				if (Al <= 0.005f) { return; }
				LLine(nullptr, Cx + FMath::Cos(A0) * Rr, Cy + FMath::Sin(A0) * Rr, Cx + FMath::Cos(A1) * Rr, Cy + FMath::Sin(A1) * Rr, FLinearColor(1.f, 1.f, 1.f, Al), Tk);
			};
			Seg(Head - HeadLen, Head, Ik);   // 頭
			for (int32 i = 0; i < 6; ++i) { const float A1 = Head - HeadLen - SegLen * float(i), A0 = A1 - SegLen; Seg(A0, A1, (0.9f - 0.15f * float(i)) * Ik); }   // 尾 = 0.9・0.75・0.6・0.45・0.3・0.15
			if (GRespSweepLog == 0) { GRespSweepLog = 1; UE_LOG(LogTemp, Warning, TEXT("[CC-RESP4] 輪を回る光: 始め（残り 5.00 から %.3f 秒・残り %.2f）・半径 %.1f px・太さ %.1f px・0.35 秒で 1 周・頭 + 尾 6 つ（xgear.CCResp4Sweep %d）"), Td, Rem, Rr, Tk, GXGearCCResp4Sweep); }
		}
		else if (GXGearCCResp4Sweep != 0 && GRespSweepLog == 1 && Td >= 0.35f) { GRespSweepLog = 2; UE_LOG(LogTemp, Warning, TEXT("[CC-RESP4] 輪を回る光: 終わり（残り 5.00 から %.3f 秒）"), Td); }
'''
s = s[:a0] + SWEEP + s[a1:]
# ---- 1: 記録の行 ----
s = rep(s, "BlurPx, PlateK, XGearCCCfg::Resp4BlinkSec(), XGearCCCfg::Resp4BlinkMin(), Mock);",
        "BlurPx, PlateK, XGearCCCfg::Resp4BlinkSec(), XGearCCCfg::Resp4BlinkMin(), GXGearCCResp4BlinkPeriod, GRespTitleBlink, Mock);")
s = rep(s, "点滅 %.2f 秒 %.2f ｜ 見本の場面 %d\"),", "点滅 下段 %.2f 秒・最も暗い %.2f・見出し %.2f 秒（今 %.2f）｜ 見本の場面 %d\"),")
# ---- 3: 題字の書体（Chakra Petch Bold Italic・152 px）----
s = rline(s, "int32 GFaceForce = -1;", "int32 GFaceForce = -1;           // 🔴 HUD4b 段 G 直し 3 / HUD4c 3: 字の種類を名指し（4 = 題字 = Chakra Petch の太い斜体）・−1 = 字から選ぶ")
s = rep(s, "\t\t\tGFaceForce = 4;   // 🔴 直し 3: 見本 = 太い斜体 幅 665 × 高さ 107 px → Tomorrow の太い斜体 140 px（661 × 103）\n",
        "\t\t\tGFaceForce = 4;   // 🔴 HUD4c 3（Ric 2026-12-16）: 題字 = Chakra Petch Bold Italic（見本と HUD の決まり）= 見本の題字 648 × 105 px ← 152 px（PIL で 約 648 × 106）\n")
s = rep(s, "TEXT(\"VICTORY\"), FLinearColor(1.f, 1.f, 1.f, Kt * BA), 158.f * K * Ts, 1);",
        "TEXT(\"VICTORY\"), FLinearColor(1.f, 1.f, 1.f, Kt * BA), 152.f * K * Ts, 1);")
save(L, s)

# ════ XGearCCHUD.h ════
Hh = "XGearCCHUD.h"
h = load(Hh)
h = ins_after(h, "FXGearCCHudList HudListTop;", ["FXGearCCHudList HudListWorld;   // 🔴 HUD4c 4: 世界に付く印の層（コアの方向・名札・敵の印・撃破の印）= 定位置の HUD の板の下（ウィジェットが先に描く）"])
save(Hh, h)

# ════ XGearCCHudWidget.h / .cpp ════
Wh = "XGearCCHudWidget.h"
w = load(Wh)
w = rep(w, "\tvoid ClearList() { List.Reset(); Top.Reset(); Store.Reset(); }\n",
        "\tvoid ClearList() { List.Reset(); Top.Reset(); Store.Reset(); World.Reset(); }\n"
        "\tvoid SetWorld(FXGearCCHudList&& In) { World = MoveTemp(In); }   // 🔴 HUD4c 4: 世界に付く印の層（定位置の HUD の板の下 = 先に描く）\n")
w = ins_after(w, "FXGearCCHudList Store;   // 🔴 HUD4 段 C: 3 段目の層（R のストアの画面）", ["FXGearCCHudList World;   // 🔴 HUD4c 4: 世界に付く印の層（いちばん下）"])
save(Wh, w)
Wc = "XGearCCHudWidget.cpp"
c = load(Wc)
c = rep(c, "\tif (List.Num() == 0 && Top.Num() == 0) { return L; }\n", "\tif (List.Num() == 0 && Top.Num() == 0 && World.Num() == 0) { return L; }\n")
c = rep(c, "\tL = PaintList(List, G, Out, L, NPlate, NIcon, NSkill, NGlassP);\n",
        "\tif (World.Num() > 0) { L = PaintList(World, G, Out, L, NPlate, NIcon, NSkill, NGlassP); ++L; }   // 🔴 HUD4c 4: 世界に付く印 = 定位置の HUD の板の下（前 = 同じ一覧の後ろ = 板と字の上に描かれた）\n"
        "\tL = PaintList(List, G, Out, L, NPlate, NIcon, NSkill, NGlassP);\n")
save(Wc, c)

# ════ XGearCCCfg.cpp / .h ════
Cc = "XGearCCCfg.cpp"
g = load(Cc)
g = rep(g, "\tif (Face == 4) { return 0.f; }   // 🔴 HUD4b 段 G 直し 3: 題字 = Tomorrow = 縦の位置の基準\n", "")
g = ins_after(g, "{ -0.1505f, -0.1465f, -0.1465f }, { -0.0445f, -0.0445f, -0.0445f }, { -0.167f, -0.159f, -0.1705f } };",
              ["if (Face == 4) { return Dy[2][2]; }   // 🔴 HUD4c 3: 題字 = Chakra Petch の太い斜体（組 8 = 組 2 と同じ書体の線）"])
g = rep(g, "\tif (Set == 7 && Face == 4) { return HudFontOfSet(1, 2); }   // 🔴 HUD4b 段 G 直し 3: 字の種類 4 = 題字（Tomorrow の太い斜体）\n",
        "\tif (Face == 4) { return HudFontOfSet(8, 2); }   // 🔴 HUD4c 3（Ric 2026-12-16・docs/94 §2.22）: 字の種類 4 = 題字 = Chakra Petch Bold Italic（組 8 の数字の字 = ChakraPetch-Italic-Bold.ttf・SIL OFL）。Tomorrow は使わない（資産は消さない）\n")
g = ins_after(g, "static int32 GXGearCCHudStamp = 0;", [
    "static int32 GXGearCCHudLayerLog = 0;   // 🔴 HUD4c 4（計器）",
    "static FAutoConsoleVariableRef CVarXGearCCHudLayerLog(TEXT(\"xgear.CCHudLayerLog\"), GXGearCCHudLayerLog, TEXT(\"CC HUD4c 4（計器）: 世界に付く印（コアの方向・名札・敵の印・撃破の印）と定位置の HUD（板・字）の重なり・定位置の字どうしの重なりを名指しする行 [CC-HUD-LAYER]（1 = 重なりが在る時に 1 秒ごと + 10 秒のまとめ / 0 = 既定 = 測らない）\"));",
    "static int32 GXGearCCHudLayerHits = 0;   // 重なりの始まりの数（撮る口 15 の合図）",
])
g = ins_after(g, "int32 HudStamp() { return GXGearCCHudStamp; }", [
    "int32 HudLayerLog() { return GXGearCCHudLayerLog; }   // 🔴 HUD4c 4",
    "int32 HudLayerHits() { return GXGearCCHudLayerHits; }",
    "void NoteHudLayerHit() { ++GXGearCCHudLayerHits; }",
])
save(Cc, g)
Ch = "XGearCCCfg.h"
e = load(Ch)
e = ins_after(e, "int32 HudStamp();", [
    "int32 HudLayerLog();                // 🔴 HUD4c 4: xgear.CCHudLayerLog（世界の印と定位置の HUD の重なりを名指しする計器・既定 0）",
    "int32 HudLayerHits();               // 🔴 HUD4c 4: 重なりの始まりの数（撮る口 15 が読む）",
    "void NoteHudLayerHit();",
])
save(Ch, e)

# ════ XGearCCGameMode.cpp: 撮る口 15（重なり始めた瞬間を 板の下 / 板の上 で）════
Gm = "XGearCCGameMode.cpp"
m = load(Gm)
m = ins_after(m, "1 = 出来事の枚も撮る（撃たれた・倒された・倒した・状態が掛かった。種類ごとに 2〜3 枚まで）。既定 0\"));", [
    "// 🔴 HUD4c 4（計器）: 世界の印が定位置の HUD と重なり始めた瞬間を、時間を止めて 板の下 / 板の上 で撮る（口 15）",
    "static int32 GXGearCCShotLayer = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCShotLayer(TEXT(\"xgear.CCShotLayer\"), GXGearCCShotLayer,",
    "\tTEXT(\"CC HUD4c 4（計器）: N > 0 = 世界の印が定位置の HUD と重なり始めた瞬間（xgear.CCHudLayerLog 1 が数える）を N 回まで、時間を止めて 板の下 / 板の上 で撮る（ly_under_ / ly_over_ …・1 人の時だけ・既定 0）\"), ECVF_Cheat);",
    "static TWeakObjectPtr<UWorld> GShotLayerWorld;",
    "static int32 GShotLayerSeen = 0, GShotLayerN = 0;",
    "static float GShotLayerT = -99.f;",
], 0)
m = rep(m, "\tif (GXGearCCShotEvery > 0.f || ShotStep > 0)\n", "\tif (GXGearCCShotEvery > 0.f || ShotStep > 0 || GXGearCCShotLayer > 0)   /* 🔴 HUD4c 4: 撮る口 15 */\n")
m = rep(m, "\t\telse if (ShotStep > 0 && (ShotMode >= 7 && ShotMode <= 14))", "\t\telse if (ShotStep > 0 && (ShotMode >= 7 && ShotMode <= 15))   /* 🔴 HUD4c 4: 15 = 世界の印の層の前と後 */")
m = ins_before(m, "const int32 Nb = Items.Num();", [
    "// 🔴 HUD4c 4（Ric の確認部屋の 3 枚目）: 口 15 = 世界の印が定位置の HUD と重なり始めた瞬間を、同じ瞬間の 板の下（後）・板の上（前）・板の下・板の上",
    "if (ShotMode == 15)",
    "{",
    "\tstatic const FShotItem T15[] = { { TEXT(\"ly_w0\"), TEXT(\"\") }, { TEXT(\"ly_w1\"), TEXT(\"\") }, { TEXT(\"ly_w2\"), TEXT(\"\") },",
    "\t\t{ TEXT(\"ly_under\"), TEXT(\"xgear.CCHudWorldUnder=1\") }, { TEXT(\"ly_over\"), TEXT(\"xgear.CCHudWorldUnder=0\") }, { TEXT(\"ly_under2\"), TEXT(\"xgear.CCHudWorldUnder=1\") }, { TEXT(\"ly_over2\"), TEXT(\"xgear.CCHudWorldUnder=0\") } };",
    "\tfor (const FShotItem& It : T15) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }",
    "}",
])
m = rep(m, "\t\t\tconst int32 Kk = FMath::FloorToInt(El / GXGearCCShotEvery);\n", "\t\t\tconst int32 Kk = GXGearCCShotEvery > 0.f ? FMath::FloorToInt(El / GXGearCCShotEvery) : 0;   // 🔴 HUD4c 4: 口 15 だけの時（定期の枚なし）= 0 で割らない\n")
m = ins_after(m, "else if (ShotEvDue >= 0.f && El >= ShotEvDue) { Nm = ShotEvName;", [
    "// 🔴 HUD4c 4（計器）: 世界の印が定位置の HUD と重なり始めた（HUD の計器 xgear.CCHudLayerLog 1 が数える）= 時間を止めて 板の下（後）/ 板の上（前）を同じ瞬間で撮る（口 15・xgear.CCShotLayer 回まで・3 秒あける・1 人の時だけ）",
    "if (Nm.IsEmpty() && GXGearCCShotLayer > 0 && GetNetMode() == NM_Standalone)",
    "{",
    "\tif (GShotLayerWorld.Get() != GetWorld()) { GShotLayerWorld = GetWorld(); GShotLayerSeen = XGearCCCfg::HudLayerHits(); GShotLayerN = 0; GShotLayerT = -99.f; }",
    "\tif (GShotLayerN < GXGearCCShotLayer && XGearCCCfg::HudLayerHits() > GShotLayerSeen && El - GShotLayerT >= 3.f)",
    "\t{",
    "\t\tGShotLayerSeen = XGearCCCfg::HudLayerHits(); GShotLayerT = El; ++GShotLayerN;",
    "\t\tShotName = FString::Printf(TEXT(\"ly%d_%03d\"), GShotLayerN, FMath::RoundToInt(El)); ShotStep = 1; ShotMode = 15;",
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD-LAYER] 撮る口 15: 重なりの始まりを試合の %.1f 秒（残り %.0f 秒）で撮る（%d / %d 回）= 時間を止めて 板の下・板の上・板の下・板の上（枚 ly_under_%s ほか）\"), El, Gs2->Remaining(), GShotLayerN, GXGearCCShotLayer, *ShotName);",
    "\t}",
    "\telse if (XGearCCCfg::HudLayerHits() > GShotLayerSeen) { GShotLayerSeen = XGearCCCfg::HudLayerHits(); }   // 3 秒の内の始まりは数えだけ進める",
    "}",
])
save(Gm, m)
commit()
print("OK h4c fix1")
