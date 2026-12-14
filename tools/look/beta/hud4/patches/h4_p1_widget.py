# -*- coding: utf-8 -*-
"""HUD4 段 A の差し込み 1: UI のウィジェット（XGearCCHudWidget）= 板の種類 9（すりガラス = 板の形 + 縁の照り + 白の混ぜ + 暗い色 + 斜めの反射・post buffer のぼかし）。
   板の欄 Tex2（2 枚目の絵）・V2（4 つの数）を足す（USTRUCT ではない = 型は増えない）。種類 2 の鏡・種類 8 の板ごとの強さ・種類 5 の枠の差し替え。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = "XGearCCHudWidget.h"
s = load(H)
s = rep(s, "\tfloat P0 = 0.f, P1 = 0.f, P2 = 0.f, P3 = 0.f;   // Style 4:",
        "\tFName Tex2 = NAME_None;                   // 🔴 HUD4（Ric 2026-12-14）: 2 枚目の絵（種類 9 = 縁の照り・種類 5 = 枠の差し替え）\n"
        "\tFVector4f V2 = FVector4f(0.f, 0.f, 0.f, 0.f);   // 🔴 HUD4: 種類 9 = 斜めの反射（向き x, y・位置・幅）/ 種類 5 = 枠の穴の角の落とし\n"
        "\tfloat P0 = 0.f, P1 = 0.f, P2 = 0.f, P3 = 0.f;   // Style 4:")
s = rep(s, "\t\treturn Style == O.Style && Tex == O.Tex && Tint == O.Tint",
        "\t\treturn Style == O.Style && Tex == O.Tex && Tex2 == O.Tex2 && V2 == O.V2 && Margin == O.Margin && bMirrorX == O.bMirrorX && Tint == O.Tint")
s = rep(s, "\t                   //    ・P0 = 中の不透明度・P1 = 明るさ・P2 = 全体の不透明度）/ 8 = 後ろのぼかしだけ（角の丸い四角・Chamfer = 角の半径 px）",
        "\t                   //    ・P0 = 中の不透明度・P1 = 明るさ・P2 = 全体の不透明度）/ 8 = 後ろのぼかしだけ（角の丸い四角・Chamfer = 角の半径 px・🔴 HUD4: Fill > 0 = その板のぼかしの強さ）\n"
        "\t                   // 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15）: 9 = すりガラスの層（Tex = 板の形 mask・Tex2 = 縁の照り glint・P0 白の混ぜ・P1 暗い色の濃さ・P2 照り・P3 斜めの反射・FillCol = 暗い色・Tint.A = 全体・\n"
        "\t                   //    V2 = 反射の帯（向き x, y・位置・幅）・Sweep 1 = post buffer の試合の画を板の形でぼかして敷く（Fill = ぼかしの σ px）・Axis 0 = 横に 3 つに割る〔Margin の左右〕/ -1 = 伸ばさない・bMirrorX）")
s = rep(s, "\tstatic bool GlassMatReady();                               // 同じ問いを、ウィジェットを持たない所から（材を 1 回だけ読む）",
        "\tstatic bool GlassMatReady();                               // 同じ問いを、ウィジェットを持たない所から（材を 1 回だけ読む）\n"
        "\tstatic bool Glass4Ready();                                 // 🔴 HUD4: すりガラスの材 M_CC_UI_Glass4 が在るか（無い = HUD3 のまま）\n"
        "\tint32 NumH4() const { return LastH4; }                     // 🔴 HUD4: 前のフレームに描いたすりガラスの層の数（うち post buffer を読んだ数 = NumH4Post）\n"
        "\tint32 NumH4Post() const { return LastH4Post; }")
s = rep(s, "\tUPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> GlassMat;",
        "\tUPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> GlassMat;\n"
        "\tUPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> Glass4Mat;    // 🔴 HUD4: すりガラス（ぼかしは Slate の板ごと = 種類 8）\n"
        "\tUPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> Glass4PMat;   // 🔴 HUD4: すりガラス（post buffer = 試合の画を 1 回写して材でぼかす）\n"
        "\tUPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> G4Mids;\n"
        "\tUPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> G4PMids;")
s = rep(s, "\tmutable TArray<FSlateBrush> Brushes, IconBrushes, SkillBrushes, GlassBrushes;",
        "\tmutable TArray<FSlateBrush> Brushes, IconBrushes, SkillBrushes, GlassBrushes, G4Brushes, G4PBrushes;")
s = rep(s, "\tmutable TArray<FXGearCCHudPlate> LastSet, IconLast, SkillLast, GlassLast;",
        "\tmutable TArray<FXGearCCHudPlate> LastSet, IconLast, SkillLast, GlassLast, G4Last, G4PLast;")
s = rep(s, "\tmutable int32 LastGlass = 0, LastBlur = 0;",
        "\tmutable int32 LastGlass = 0, LastBlur = 0, LastH4 = 0, LastH4Post = 0;\n"
        "\tmutable FVector2f LastScr = FVector2f::ZeroVector;   // 🔴 HUD4: 画面の画素の大きさ（post buffer の座標 = 材の InvScr）")
save(H, s)

C = "XGearCCHudWidget.cpp"
c = load(C)
# 種類 8: 板ごとの強さ
c = rep(c, """			if (GXGearCCHudBlur != 0 && GXGearCCHudBlurStr > 0.f)
			{
				const float Rad = FMath::Max(0.f, P.Chamfer);
				const FGeometry Child = G.MakeChild(FVector2f(P.Size.X * Inv, P.Size.Y * Inv), FSlateLayoutTransform(FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
				const FSlateRect Rr = Child.GetRenderBoundingRect();
				const FPaintGeometry Bg(Rr.GetTopLeft(), Rr.GetSize(), Child.GetAccumulatedLayoutTransform().GetScale());
				int32 RtW = FMath::RoundToInt(Rr.GetSize().X), RtH = FMath::RoundToInt(Rr.GetSize().Y);
				int32 Kernel = FMath::RoundToInt(GXGearCCHudBlurStr * 3.f), Down = 0;
				if (Kernel > 9) { Down = Kernel >= 64 ? (Kernel >= 96 ? 4 : 3) : 2; Kernel /= Down; }
				if (Kernel % 2 == 0) { ++Kernel; }
				Kernel = FMath::Clamp(Kernel, 3, 255);
				float Str = FMath::Max(0.5f, GXGearCCHudBlurStr);""",
        """			const float BlurStr8 = (P.Fill > 0.f) ? P.Fill : GXGearCCHudBlurStr;   // 🔴 HUD4: 板ごとの強さ（Fill > 0）= 画面の高さに合わせた σ
			if (GXGearCCHudBlur != 0 && BlurStr8 > 0.f)
			{
				const float Rad = FMath::Max(0.f, P.Chamfer);
				const FGeometry Child = G.MakeChild(FVector2f(P.Size.X * Inv, P.Size.Y * Inv), FSlateLayoutTransform(FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
				const FSlateRect Rr = Child.GetRenderBoundingRect();
				const FPaintGeometry Bg(Rr.GetTopLeft(), Rr.GetSize(), Child.GetAccumulatedLayoutTransform().GetScale());
				int32 RtW = FMath::RoundToInt(Rr.GetSize().X), RtH = FMath::RoundToInt(Rr.GetSize().Y);
				int32 Kernel = FMath::RoundToInt(BlurStr8 * 3.f), Down = 0;
				if (Kernel > 9) { Down = Kernel >= 64 ? (Kernel >= 96 ? 4 : 3) : 2; Kernel /= Down; }
				if (Kernel % 2 == 0) { ++Kernel; }
				Kernel = FMath::Clamp(Kernel, 3, 255);
				float Str = FMath::Max(0.5f, BlurStr8);""")
# 種類 9（すりガラス）= 種類 7 の前に置く
c = rep(c, """		// ---- 🔴 見え 6: ガラスの板の部品（7）= 絵を材 M_CC_UI_Glass で描く""",
        """		// ---- 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15）: すりガラスの層（9）= 板の形（Tex）+ 縁の照り（Tex2）を材で。Sweep 1 = post buffer の試合の画を板の形でぼかして敷く（1 枚のぼかし）----
		if (P.Style == 9)
		{
			UTexture2D* Tm = PartTex(P.Tex);
			UTexture2D* Tg = PartTex(P.Tex2);
			const bool bPost = P.Sweep > 0.5f && Glass4PMat != nullptr;
			UMaterialInterface* Mat = bPost ? Glass4PMat.Get() : Glass4Mat.Get();
			if (!Tm || !Mat) { continue; }
			const int32 k = bPost ? Pool(Glass4PMat, G4PMids, G4PBrushes, G4PLast, NH4P++) : Pool(Glass4Mat, G4Mids, G4Brushes, G4Last, NH4++);
			UMaterialInstanceDynamic* M = bPost ? G4PMids[k] : G4Mids[k];
			FXGearCCHudPlate& Lk = bPost ? G4PLast[k] : G4Last[k];
			const FVector2f Scr(FMath::Max(1.f, G.GetLocalSize().X * G.Scale), FMath::Max(1.f, G.GetLocalSize().Y * G.Scale));
			if (M && (!Lk.SameLook(P) || Lk.Fill != P.Fill || LastScr != Scr))
			{
				Lk = P;
				M->SetTextureParameterValue(TEXT("Mask"), Tm);
				if (Tg) { M->SetTextureParameterValue(TEXT("Glint"), Tg); }
				M->SetScalarParameterValue(TEXT("WhiteK"), P.P0);
				M->SetScalarParameterValue(TEXT("DarkK"), P.P1);
				M->SetScalarParameterValue(TEXT("GlintK"), Tg ? P.P2 : 0.f);
				M->SetScalarParameterValue(TEXT("ReflK"), P.P3);
				M->SetScalarParameterValue(TEXT("Alpha"), P.Tint.A);
				M->SetVectorParameterValue(TEXT("DarkCol"), P.FillCol);
				M->SetVectorParameterValue(TEXT("Diag"), FLinearColor(P.V2.X, P.V2.Y, P.V2.Z, P.V2.W));
				if (bPost)
				{
					M->SetScalarParameterValue(TEXT("BlurPx"), P.Fill);
					M->SetVectorParameterValue(TEXT("InvScr"), FLinearColor(1.f / Scr.X, 1.f / Scr.Y, 0.f, 0.f));
				}
			}
			++LastPartDraws;
			++LastH4;
			if (bPost) { ++LastH4Post; }
			FSlateBrush& Br = bPost ? G4PBrushes[k] : G4Brushes[k];
			const float Tw = float(FMath::Max(1, Tm->GetSizeX())), Th = float(FMath::Max(1, Tm->GetSizeY()));
			Br.ImageSize = FVector2D(Tw, Th);
			Br.Mirroring = P.bMirrorX ? ESlateBrushMirrorType::Horizontal : ESlateBrushMirrorType::NoMirror;
			if (P.Axis == 0)
			{
				const float K = P.Size.Y / Th;
				if (K <= 0.f) { continue; }
				Br.DrawAs = ESlateBrushDrawType::Box;
				Br.Margin = FMargin(P.Margin.X, P.Margin.Y, P.Margin.Z, P.Margin.W);
				const FPaintGeometry Pk = G.ToPaintGeometry(FVector2f(P.Size.X / K, P.Size.Y / K), FSlateLayoutTransform(K * Inv, FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
				FSlateDrawElement::MakeBox(Out, L, Pk, &Br, ESlateDrawEffect::None, FLinearColor::White);
			}
			else
			{
				Br.DrawAs = ESlateBrushDrawType::Image;
				Br.Margin = FMargin(0.f);
				FSlateDrawElement::MakeBox(Out, L, Pg, &Br, ESlateDrawEffect::None, FLinearColor::White);
			}
			Br.Mirroring = ESlateBrushMirrorType::NoMirror;
			continue;
		}
		// ---- 🔴 見え 6: ガラスの板の部品（7）= 絵を材 M_CC_UI_Glass で描く""")
# 種類 2・3: 鏡（HUD4 の得点の紋・自チームが赤 = 左が赤の筋）
c = rep(c, """			if (P.Style == 2)
			{
				Br.DrawAs = ESlateBrushDrawType::Image;
				Br.Margin = FMargin(0.f);
				if (P.Angle != 0.f)""",
        """			Br.Mirroring = P.bMirrorX ? ESlateBrushMirrorType::Horizontal : ESlateBrushMirrorType::NoMirror;   // 🔴 HUD4: 鏡（既定 = 鏡でない = 前と同じ）
			if (P.Style == 2)
			{
				Br.DrawAs = ESlateBrushDrawType::Image;
				Br.Margin = FMargin(0.f);
				if (P.Angle != 0.f)""")
# 種類 5: 枠の差し替え（HUD4 のスキルの枠 = Tex2・穴 = Margin・角の落とし = V2・Pad = Fill）
c = rep(c, """			UTexture2D* Fr = PartTex(FName(TEXT("U51")));""",
        """			UTexture2D* Fr = PartTex(P.Tex2.IsNone() ? FName(TEXT("U51")) : P.Tex2);   // 🔴 HUD4: 枠の差し替え（H4_skill_slot）""")
c = rep(c, """				M->SetVectorParameterValue(TEXT("PlateCol"), P.Tint);
				M->SetVectorParameterValue(TEXT("GlowCol"), P.EdgeCol);""",
        """				M->SetVectorParameterValue(TEXT("PlateCol"), P.Tint);
				M->SetVectorParameterValue(TEXT("GlowCol"), P.EdgeCol);
				if (!P.Tex2.IsNone())
				{
					// 🔴 HUD4: 枠の穴（UV）・角の落とし・枠の大きさ（Pad = 板の一辺 ÷ 枠の絵の一辺）= 生成物 H4_SKILL_Hole / HoleCh
					M->SetVectorParameterValue(TEXT("Hole"), FLinearColor(P.Margin.X, P.Margin.Y, P.Margin.Z, P.Margin.W));
					M->SetVectorParameterValue(TEXT("HoleCh"), FLinearColor(P.V2.X, P.V2.Y, P.V2.Z, P.V2.W));
					if (P.Fill > 0.f) { M->SetScalarParameterValue(TEXT("Pad"), P.Fill); }
				}""")
# 材を読む
c = rep(c, """		GlassMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Glass.M_CC_UI_Glass"), nullptr, LOAD_NoWarn | LOAD_Quiet);""",
        """		GlassMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Glass.M_CC_UI_Glass"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		Glass4Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Glass4.M_CC_UI_Glass4"), nullptr, LOAD_NoWarn | LOAD_Quiet);     // 🔴 HUD4
		Glass4PMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Glass4P.M_CC_UI_Glass4P"), nullptr, LOAD_NoWarn | LOAD_Quiet);  // 🔴 HUD4（post buffer）
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4] すりガラスの材: 板ごとのぼかし %s・post buffer %s（tools/ue/25_import_cc_ui_parts.py が作る）"), Glass4Mat ? TEXT("在る") : TEXT("🔴 無い"), Glass4PMat ? TEXT("在る") : TEXT("🔴 無い"));""")
c = rep(c, """	LastGlass = LastBlur = 0;
	int32 NPlate = 0, NIcon = 0, NSkill = 0, NGlassP = 0;""",
        """	LastGlass = LastBlur = 0;
	LastH4 = LastH4Post = 0;
	int32 NPlate = 0, NIcon = 0, NSkill = 0, NGlassP = 0;""")
c = rep(c, """	if (List.Over.Num() > 0) { L = PaintPlates(List.Over, G, Out, L, NPlate, NIcon, NSkill, NGlassP); }""",
        """	if (List.Over.Num() > 0) { L = PaintPlates(List.Over, G, Out, L, NPlate, NIcon, NSkill, NGlassP); }
	LastScr = FVector2f(G.GetLocalSize().X * G.Scale, G.GetLocalSize().Y * G.Scale);   // 🔴 HUD4: 次のフレームの材の画面の大きさ（変わった時だけ書き直す）""")
# 数え: NH4 / NH4P（PaintPlates の引数を増やさず、メンバーの数え = フレームの頭で 0）
c = rep(c, """int32 UXGearCCHudWidget::PaintPlates(const TArray<FXGearCCHudPlate>& Arr, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const
{""",
        """int32 UXGearCCHudWidget::PaintPlates(const TArray<FXGearCCHudPlate>& Arr, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const
{
	int32& NH4 = G4Pool[0];    // 🔴 HUD4: 種類 9 のプールの何番目（板ごと / post buffer）= フレームの頭で 0
	int32& NH4P = G4Pool[1];""")
c = rep(c, """	LastH4 = LastH4Post = 0;
	int32 NPlate = 0, NIcon = 0, NSkill = 0, NGlassP = 0;""",
        """	LastH4 = LastH4Post = 0;
	G4Pool[0] = G4Pool[1] = 0;
	int32 NPlate = 0, NIcon = 0, NSkill = 0, NGlassP = 0;""")
c = rep(c, """int32 UXGearCCHudWidget::PartsMissing() { return GPartMissing; }""",
        """int32 UXGearCCHudWidget::PartsMissing() { return GPartMissing; }
bool UXGearCCHudWidget::Glass4Ready()
{
	static int32 GState4 = -1;
	if (GState4 < 0)
	{
		UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Glass4.M_CC_UI_Glass4"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		GState4 = M ? 1 : 0;
		if (!M) { UE_LOG(LogTemp, Error, TEXT("[CC-HUD4] 🔴 すりガラスの材が無い: /Game/XGear/UI/CC/M_CC_UI_Glass4（tools/ue/25_import_cc_ui_parts.py が作る）→ HUD3 のまま描く")); }
	}
	return GState4 == 1;
}""")
save(C, c)
H2 = load(H)
H2 = rep(H2, "\tmutable int32 LastGlass = 0, LastBlur = 0, LastH4 = 0, LastH4Post = 0;",
         "\tmutable int32 LastGlass = 0, LastBlur = 0, LastH4 = 0, LastH4Post = 0;\n\tmutable int32 G4Pool[2] = { 0, 0 };   // 🔴 HUD4: 種類 9 のプールの数え（フレームの頭で 0）")
save(H, H2)
commit()
