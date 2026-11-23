#include "XGearCCHudWidget.h"
#include "XGearCCCfg.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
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
	// β P2: 部品のテクスチャの表（名前 → テクスチャ）。無い物は nullptr を覚える（毎フレーム探さない）。🔴 GC に拾われないよう根に付ける（UI の小さな絵だけ）
	TMap<FName, UTexture2D*> GPartTex;
	int32 GPartLoaded = 0, GPartMissing = 0;
}

UTexture2D* UXGearCCHudWidget::PartTex(FName Name)
{
	if (Name.IsNone()) { return nullptr; }
	if (UTexture2D** F = GPartTex.Find(Name)) { return *F; }
	const FString S = Name.ToString();
	const FString Path = FString::Printf(TEXT("/Game/XGear/UI/CC/T_CC_%s.T_CC_%s"), *S, *S);
	UTexture2D* T = LoadObject<UTexture2D>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (T) { T->AddToRoot(); ++GPartLoaded; }
	else
	{
		++GPartMissing;
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 部品が無い: %s（tools/ue/25_import_cc_ui_parts.py が取り込む）→ この所は前の線と面の形で描く ｜ 在る %d・無い %d"), *Path, GPartLoaded, GPartMissing);
	}
	GPartTex.Add(Name, T);
	return T;
}
int32 UXGearCCHudWidget::PartsLoaded() { return GPartLoaded; }
int32 UXGearCCHudWidget::PartsMissing() { return GPartMissing; }

FVector2f UXGearCCHudWidget::MeasurePx(const FString& S, float Px, int32 Face)
{
	if (!FSlateApplication::IsInitialized() || !FSlateApplication::Get().GetRenderer()) { return FVector2f(float(S.Len()) * Px * 0.6f, Px * 1.25f); }
	const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	const FVector2D Sz = Fm->Measure(S, FontOf(Px, 0, Face), 1.f);
	return FVector2f(float(Sz.X), float(Sz.Y));
}

int32 UXGearCCHudWidget::PaintPlates(const TArray<FXGearCCHudPlate>& Arr, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill) const
{
	const float Inv = 1.f / FMath::Max(0.01f, G.Scale);   // 画素 → このウィジェットの座標
	const FSlateBrush* White = FCoreStyle::Get().GetBrush("WhiteBrush");
	// 種類ごとのプールから、その種類の k 番目の動的インスタンスとブラシを引く（無ければ作る）。見えの値が変わったときだけ書く
	auto Pool = [this](UMaterialInterface* Mat, TArray<TObjectPtr<UMaterialInstanceDynamic>>& M, TArray<FSlateBrush>& B, TArray<FXGearCCHudPlate>& Last, int32 k) -> int32
	{
		if (!M.IsValidIndex(k))
		{
			M.Add(UMaterialInstanceDynamic::Create(Mat, const_cast<UXGearCCHudWidget*>(this)));
			FSlateBrush Br;
			Br.DrawAs = ESlateBrushDrawType::Image;
			Br.ImageSize = FVector2D(64.0, 64.0);
			Br.SetResourceObject(M[k]);
			B.Add(Br);
			Last.AddDefaulted();
			Last[k].Sweep = -12345.f;   // 最初は必ず書く
			Last[k].Style = -1;
		}
		return k;
	};
	for (int32 i = 0; i < Arr.Num(); ++i)
	{
		const FXGearCCHudPlate& P = Arr[i];
		if (P.Size.X <= 0.f || P.Size.Y <= 0.f) { continue; }
		const FPaintGeometry Pg = G.ToPaintGeometry(FVector2f(P.Size.X * Inv, P.Size.Y * Inv), FSlateLayoutTransform(FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
		++L;
		// ---- β P2: 絵（2）・9 スライスの枠（3）----
		if (P.Style == 2 || P.Style == 3)
		{
			UTexture2D* T = PartTex(P.Tex);
			if (!T) { continue; }
			FSlateBrush& Br = TexBrushes.FindOrAdd(P.Tex);
			if (Br.GetResourceObject() != T) { Br = FSlateBrush(); Br.SetResourceObject(T); Br.ImageSize = FVector2D(T->GetSizeX(), T->GetSizeY()); }
			++LastPartDraws;
			if (P.Style == 2)
			{
				Br.DrawAs = ESlateBrushDrawType::Image;
				Br.Margin = FMargin(0.f);
				if (P.Angle != 0.f) { FSlateDrawElement::MakeRotatedBox(Out, L, Pg, &Br, ESlateDrawEffect::None, P.Angle, TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, P.Tint); }
				else { FSlateDrawElement::MakeBox(Out, L, Pg, &Br, ESlateDrawEffect::None, P.Tint); }
				continue;
			}
			// 9 スライス: Slate は余白をテクスチャの画素の大きさで描く = 画面の大きさに合わせるため、描く箱を「テクスチャの画素の座標」で作って k 倍する
			//   横に伸ばす（Axis 0）= k = 高さ ÷ テクスチャの高さ / 縦に伸ばす（Axis 1）= k = 幅 ÷ テクスチャの幅
			const float Tw = float(FMath::Max(1, T->GetSizeX())), Th = float(FMath::Max(1, T->GetSizeY()));
			const float K = (P.Axis == 0) ? (P.Size.Y / Th) : (P.Size.X / Tw);
			if (K <= 0.f) { continue; }
			Br.DrawAs = ESlateBrushDrawType::Box;
			Br.Margin = FMargin(P.Margin.X, P.Margin.Y, P.Margin.Z, P.Margin.W);
			const FPaintGeometry Pk = G.ToPaintGeometry(FVector2f(P.Size.X / K, P.Size.Y / K), FSlateLayoutTransform(K * Inv, FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
			FSlateDrawElement::MakeBox(Out, L, Pk, &Br, ESlateDrawEffect::None, P.Tint);
			continue;
		}
		// ---- β P2: 紋章・印（4）= 明るさからチームの色を付ける材 ----
		if (P.Style == 4)
		{
			UTexture2D* T = PartTex(P.Tex);
			if (!T || !IconMat) { continue; }
			const int32 k = Pool(IconMat, IconMids, IconBrushes, IconLast, NIcon++);
			UMaterialInstanceDynamic* M = IconMids[k];
			if (M && !IconLast[k].SameLook(P))
			{
				IconLast[k] = P;
				M->SetTextureParameterValue(TEXT("Tex"), T);
				M->SetVectorParameterValue(TEXT("TeamCol"), P.Tint);
				M->SetScalarParameterValue(TEXT("TintK"), P.P0);
				M->SetScalarParameterValue(TEXT("Bright"), P.P1 > 0.f ? P.P1 : 1.f);
				M->SetScalarParameterValue(TEXT("Sil"), P.P2);
			}
			++LastPartDraws;
			if (P.Angle != 0.f) { FSlateDrawElement::MakeRotatedBox(Out, L, Pg, &IconBrushes[k], ESlateDrawEffect::None, P.Angle, TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, FLinearColor::White); }
			else { FSlateDrawElement::MakeBox(Out, L, Pg, &IconBrushes[k], ESlateDrawEffect::None, FLinearColor::White); }
			continue;
		}
		// ---- β P2: スキルの枠（5）= 藍の板 + 絵 + 再使用の扇 + 枠 U51 + 使える光（材 M_CC_UI_Skill）----
		if (P.Style == 5)
		{
			UTexture2D* Fr = PartTex(FName(TEXT("U51")));
			if (!Fr || !SkillMat) { continue; }
			UTexture2D* Art = PartTex(P.Tex);   // 無い = 板だけ（線の印は呼ぶ側が線で重ねる）
			const int32 k = Pool(SkillMat, SkillMids, SkillBrushes, SkillLast, NSkill++);
			UMaterialInstanceDynamic* M = SkillMids[k];
			if (M && !SkillLast[k].SameLook(P))
			{
				SkillLast[k] = P;
				if (Art) { M->SetTextureParameterValue(TEXT("Art"), Art); }
				M->SetTextureParameterValue(TEXT("Frame"), Fr);
				M->SetScalarParameterValue(TEXT("HasArt"), Art ? 1.f : 0.f);
				M->SetScalarParameterValue(TEXT("CdK"), P.P0);
				M->SetScalarParameterValue(TEXT("Ready"), P.P1);
				M->SetScalarParameterValue(TEXT("Flash"), P.P2);
				M->SetScalarParameterValue(TEXT("Dim"), P.P3);
				M->SetScalarParameterValue(TEXT("Sweep"), P.Sweep);
				M->SetScalarParameterValue(TEXT("Ult"), P.Rainbow);
				M->SetVectorParameterValue(TEXT("PlateCol"), P.Tint);
				M->SetVectorParameterValue(TEXT("GlowCol"), P.EdgeCol);
			}
			++LastPartDraws;
			FSlateDrawElement::MakeBox(Out, L, Pg, &SkillBrushes[k], ESlateDrawEffect::None, FLinearColor::White);
			continue;
		}
		// ---- 板（0 = 無地 / 1 = 切り子の板の材）= 前のまま ----
		if (P.Style == 0 || !PlateMat)
		{
			FLinearColor C = P.Tint;
			if (P.Style != 0 && P.Fill > 0.f) { C = FLinearColor(P.FillCol.R, P.FillCol.G, P.FillCol.B, P.FillCol.A); }
			FSlateDrawElement::MakeBox(Out, L, Pg, White, ESlateDrawEffect::None, C);
			continue;
		}
		const int32 k = Pool(PlateMat, Mids, Brushes, LastSet, NPlate++);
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
	return L;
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
		IconMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Icon.M_CC_UI_Icon"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		SkillMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Skill.M_CC_UI_Skill"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 部品の材（β P2）: 紋章 %s・スキルの枠 %s（tools/ue/25_import_cc_ui_parts.py が作る）"), IconMat ? TEXT("在る") : TEXT("🔴 無い"), SkillMat ? TEXT("在る") : TEXT("🔴 無い"));
	}
	LastPartDraws = 0;
	int32 NPlate = 0, NIcon = 0, NSkill = 0;
	// ---- 板と部品（順に 1 層ずつ = 重なりの順を保つ）----
	L = PaintPlates(List.Plates, G, Out, L, NPlate, NIcon, NSkill);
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
	// ---- β P2: 線の上の板（地図の印・世界に付く撃破の印）----
	if (List.Over.Num() > 0) { L = PaintPlates(List.Over, G, Out, L, NPlate, NIcon, NSkill); }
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
