#include "XGearCCHudWidget.h"
#include "XGearCCCfg.h"
#include "Engine/Font.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"

namespace
{
	// Px（em の画素）→ Slate の字の大きさ（pt・96 dpi）
	// p228: Face 1 = 名札の細い書体（XGearCCCfg::HudFontLight・無ければ Regular へ落ちる）
	FSlateFontInfo FontOf(float Px, int32 OutlinePx, int32 Face = 0)
	{
		FSlateFontInfo Fi((Face == 1) ? XGearCCCfg::HudFontLight() : XGearCCCfg::HudFont(), FMath::Max(1.f, Px * 0.75f));
		if (OutlinePx > 0) { Fi.OutlineSettings = FFontOutlineSettings(OutlinePx, FLinearColor(0.f, 0.f, 0.01f, 0.85f)); }
		return Fi;
	}
}

FVector2f UXGearCCHudWidget::MeasurePx(const FString& S, float Px, int32 Face)
{
	if (!FSlateApplication::IsInitialized() || !FSlateApplication::Get().GetRenderer()) { return FVector2f(float(S.Len()) * Px * 0.6f, Px * 1.25f); }
	const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	const FVector2D Sz = Fm->Measure(S, FontOf(Px, 0, Face), 1.f);
	return FVector2f(float(Sz.X), float(Sz.Y));
}

int32 UXGearCCHudWidget::NativePaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out,
                                     int32 LayerId, const FWidgetStyle& Style, bool bParentEnabled) const
{
	int32 L = Super::NativePaint(Args, G, Cull, Out, LayerId, Style, bParentEnabled);
	if (List.Num() == 0) { return L; }
	const float Inv = 1.f / FMath::Max(0.01f, G.Scale);   // 画素 → このウィジェットの座標
	if (!bMatTried)
	{
		bMatTried = true;
		PlateMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/M_CC_UI_Plate.M_CC_UI_Plate"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!PlateMat) { UE_LOG(LogTemp, Error, TEXT("[CC-HUD] 🔴 UI 用の材が無い: /Game/XGear/UI/M_CC_UI_Plate（tools/ue/23_build_cc_ui.py が作る）→ 板は無地の四角で描く")); }
	}
	const FSlateBrush* White = FCoreStyle::Get().GetBrush("WhiteBrush");
	// ---- 板（順に 1 層ずつ = 重なりの順を保つ）----
	int32 NMat = 0;
	for (int32 i = 0; i < List.Plates.Num(); ++i)
	{
		const FXGearCCHudPlate& P = List.Plates[i];
		if (P.Size.X <= 0.f || P.Size.Y <= 0.f) { continue; }
		const FPaintGeometry Pg = G.ToPaintGeometry(FVector2f(P.Size.X * Inv, P.Size.Y * Inv), FSlateLayoutTransform(FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
		++L;
		if (P.Style == 0 || !PlateMat)
		{
			FLinearColor C = P.Tint;
			if (P.Style != 0 && P.Fill > 0.f) { C = FLinearColor(P.FillCol.R, P.FillCol.G, P.FillCol.B, P.FillCol.A); }
			FSlateDrawElement::MakeBox(Out, L, Pg, White, ESlateDrawEffect::None, C);
			continue;
		}
		const int32 k = NMat++;
		if (!Mids.IsValidIndex(k))
		{
			Mids.Add(UMaterialInstanceDynamic::Create(PlateMat, const_cast<UXGearCCHudWidget*>(this)));
			FSlateBrush B;
			B.DrawAs = ESlateBrushDrawType::Image;
			B.ImageSize = FVector2D(64.0, 64.0);
			B.SetResourceObject(Mids[k]);
			Brushes.Add(B);
			LastSet.AddDefaulted();
			LastSet[k].Sweep = -12345.f;   // 最初は必ず書く
		}
		UMaterialInstanceDynamic* M = Mids[k];
		if (M && !LastSet[k].SameLook(P))
		{
			LastSet[k] = P;
			M->SetScalarParameterValue(TEXT("Aspect"), P.Size.X / FMath::Max(1.f, P.Size.Y));
			M->SetScalarParameterValue(TEXT("Chamfer"), P.Chamfer);
			M->SetScalarParameterValue(TEXT("EdgeW"), P.EdgeW);
			M->SetScalarParameterValue(TEXT("Fill"), P.Fill);
			M->SetScalarParameterValue(TEXT("Ghost"), P.Ghost);
			M->SetScalarParameterValue(TEXT("Sweep"), P.Sweep);
			M->SetScalarParameterValue(TEXT("Rainbow"), P.Rainbow);
			M->SetVectorParameterValue(TEXT("Tint"), P.Tint);
			M->SetVectorParameterValue(TEXT("FillCol"), P.FillCol);
			M->SetVectorParameterValue(TEXT("EdgeCol"), P.EdgeCol);
		}
		FSlateDrawElement::MakeBox(Out, L, Pg, &Brushes[k], ESlateDrawEffect::None, FLinearColor::White);
	}
	// ---- 折れ線（地図の道）----
	++L;
	for (const FXGearCCHudPoly& Pl : List.Polys)
	{
		if (Pl.Pts.Num() < 2) { continue; }
		TArray<FVector2f> Pts;
		Pts.Reserve(Pl.Pts.Num());
		for (const FVector2f& Q : Pl.Pts) { Pts.Add(FVector2f(Q.X * Inv, Q.Y * Inv)); }
		FSlateDrawElement::MakeLines(Out, L, G.ToPaintGeometry(), Pts, ESlateDrawEffect::None, Pl.Col, true, FMath::Max(1.f, Pl.Th * Inv));
	}
	// ---- 線 ----
	++L;
	for (const FXGearCCHudLine& Ln : List.Lines)
	{
		TArray<FVector2f> Pts;
		Pts.Add(FVector2f(Ln.A.X * Inv, Ln.A.Y * Inv));
		Pts.Add(FVector2f(Ln.B.X * Inv, Ln.B.Y * Inv));
		FSlateDrawElement::MakeLines(Out, L, G.ToPaintGeometry(), Pts, ESlateDrawEffect::None, Ln.Col, true, FMath::Max(1.f, Ln.Th * Inv));
	}
	// ---- 字（暗い縁つき）----
	++L;
	if (FSlateApplication::IsInitialized() && FSlateApplication::Get().GetRenderer())
	{
		const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		// p228: 名札の字（Face 1 = 細い書体）= 1 画素の暗い縁 + 影（1 画素ずらした暗い字を 1 層下に）。太い縁は細い線を呑むので 1 画素まで
		bool bAnyName = false;
		for (const FXGearCCHudText& T : List.Texts)
		{
			if (T.Face != 1 || T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }
			const float PxS = T.Px * Inv;
			const FSlateFontInfo FiS = FontOf(PxS, 0, 1);
			float Xs = T.Pos.X * Inv;
			if (T.Align != 0)
			{
				const float WdS = float(Fm->Measure(T.S, FiS, 1.f).X);
				Xs -= (T.Align == 1) ? WdS * 0.5f : WdS;
			}
			FSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(Xs + 1.f * Inv, T.Pos.Y * Inv + 1.f * Inv))), T.S, FiS, ESlateDrawEffect::None,
										FLinearColor(0.f, 0.f, 0.01f, 0.8f * T.Col.A));
			bAnyName = true;
		}
		if (bAnyName) { ++L; }
		for (const FXGearCCHudText& T : List.Texts)
		{
			if (T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }
			const float PxL = T.Px * Inv;
			const FSlateFontInfo Fi = FontOf(PxL, (T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1), T.Face);
			float X = T.Pos.X * Inv;
			if (T.Align != 0)
			{
				const float Wd = float(Fm->Measure(T.S, FontOf(PxL, 0, T.Face), 1.f).X);
				X -= (T.Align == 1) ? Wd * 0.5f : Wd;
			}
			FSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(X, T.Pos.Y * Inv))), T.S, Fi, ESlateDrawEffect::None, T.Col);
		}
	}
	return L;
}
