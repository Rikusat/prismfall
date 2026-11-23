# -*- coding: utf-8 -*-
# p264: ウィジェットにガラスの板（Style 6）・書体の組・数字の字（同じ幅の升）
import os

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(p, pairs):
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:80])
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(X, "XGearCCHudWidget.h"), [
("""	int32 Style = 0;   // 0 = 無地の四角（Tint）/ 1 = 切り子の板の材 / 2 = 絵 / 3 = 9 スライスの枠 / 4 = 紋章の材 / 5 = スキルの枠の材""",
 """	int32 Style = 0;   // 0 = 無地の四角（Tint）/ 1 = 切り子の板の材 / 2 = 絵 / 3 = 9 スライスの枠 / 4 = 紋章の材 / 5 = スキルの枠の材 / 6 = ガラスの板（§5u: 後ろをぼかす + 角の丸い半透明 + 細い光の縁・Chamfer = 角の半径 px・EdgeW = 縁の太さ px・Ghost 1 = ぼかさない）"""),
("""struct FXGearCCHudText { FVector2f Pos = FVector2f::ZeroVector; FString S; float Px = 16.f; FLinearColor Col = FLinearColor::White; int32 Align = 0; int32 Face = 0; };   // p228: Face 1 = 名札の細い書体""",
 """struct FXGearCCHudText { FVector2f Pos = FVector2f::ZeroVector; FString S; float Px = 16.f; FLinearColor Col = FLinearColor::White; int32 Align = 0; int32 Face = 0; };   // p228: Face 1 = 名札の細い書体 / β P2: Face 2 = 数字（書体の組の数字の字・桁は同じ幅の升）"""),
("""	static FVector2f MeasurePx(const FString& S, float Px, int32 Face = 0);""",
 """	static FVector2f MeasurePx(const FString& S, float Px, int32 Face = 0);
	// β P2（§5u-2）: 書体の組（0 = 前の書体 / 1〜3 = 候補）= HUD がフレームの頭で置く（見え 4 のときだけ 1〜3）
	static void SetFontSet(int32 Set);
	static int32 FontSet();
	// β P2（§5u-1）: ガラスの板の数・ぼかした数（前のフレーム）
	int32 NumGlass() const { return LastGlass; }
	int32 NumBlur() const { return LastBlur; }"""),
("""	mutable bool bMatTried = false;
	mutable int32 LastPartDraws = 0;""", """	mutable bool bMatTried = false;
	mutable int32 LastPartDraws = 0;
	mutable int32 LastGlass = 0, LastBlur = 0;"""),
])

edit(os.path.join(X, "XGearCCHudWidget.cpp"), [
("""#include "Styling/CoreStyle.h"

namespace
{
	// Px（em の画素）→ Slate の字の大きさ（pt・96 dpi）
	// p228: Face 1 = 名札の細い書体（XGearCCCfg::HudFontLight・無ければ Regular へ落ちる）
	FSlateFontInfo FontOf(float Px, int32 OutlinePx, int32 Face = 0)
	{
		FSlateFontInfo Fi((Face == 1) ? XGearCCCfg::HudFontLight() : XGearCCCfg::HudFont(), FMath::Max(1.f, Px * 0.75f));""",
 """#include "Styling/CoreStyle.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "HAL/IConsoleManager.h"

// 🔴 β P2（Ric 2026-11-24・docs/78 §5u-1）: ガラスの板の後ろのぼかし（Slate の SBackgroundBlur と同じ式）。重さの比べ = 0 でぼかさない半透明の板だけ
static int32 GXGearCCHudBlur = 1;
static FAutoConsoleVariableRef CVarXGearCCHudBlur(TEXT("xgear.CCHudBlur"), GXGearCCHudBlur,
	TEXT("CC β P2: 見え 4 のガラスの板の後ろをぼかす（1 = 既定 / 0 = ぼかさない半透明の板だけ = 軽い版）"));
static float GXGearCCHudBlurStr = 6.f;
static FAutoConsoleVariableRef CVarXGearCCHudBlurStr(TEXT("xgear.CCHudBlurStr"), GXGearCCHudBlurStr,
	TEXT("CC β P2: ガラスの板のぼかしの強さ（SBackgroundBlur の Strength・既定 6）"));

namespace
{
	int32 GFontSet = 0;   // β P2: 書体の組（0 = 前の書体）= HUD がフレームの頭で置く
	bool IsDigit(TCHAR C) { return C >= TEXT('0') && C <= TEXT('9'); }
	// Px（em の画素）→ Slate の字の大きさ（pt・96 dpi）
	// p228: Face 1 = 名札の細い書体（XGearCCCfg::HudFontLight・無ければ Regular へ落ちる）/ β P2: Face 2 = 数字（書体の組の数字の字）
	FSlateFontInfo FontOf(float Px, int32 OutlinePx, int32 Face = 0)
	{
		UFont* Fo = (GFontSet > 0) ? XGearCCCfg::HudFontOfSet(GFontSet, Face) : ((Face == 1) ? XGearCCCfg::HudFontLight() : XGearCCCfg::HudFont());
		FSlateFontInfo Fi(Fo, FMath::Max(1.f, Px * 0.75f));"""),
("""	TMap<FName, UTexture2D*> GPartTex;
	int32 GPartLoaded = 0, GPartMissing = 0;
}""", """	TMap<FName, UTexture2D*> GPartTex;
	int32 GPartLoaded = 0, GPartMissing = 0;
	// β P2（§5u-2）: 数字の字の置き方 = 桁は同じ幅の升（0〜9 の最も広い字）・ほかの字は自分の幅。戻り = 全体の幅・Adv に字ごとの送り・Ink に字ごとの幅
	float DigitLayout(const TSharedRef<FSlateFontMeasure>& Fm, const FString& S, const FSlateFontInfo& Fi, TArray<float>* Adv, TArray<float>* Ink)
	{
		float Cell = 0.f;
		for (TCHAR C = TEXT('0'); C <= TEXT('9'); ++C) { Cell = FMath::Max(Cell, float(Fm->Measure(FString(1, &C), Fi, 1.f).X)); }
		float Tot = 0.f;
		for (int32 i = 0; i < S.Len(); ++i)
		{
			const TCHAR C = S[i];
			const float W = float(Fm->Measure(FString(1, &C), Fi, 1.f).X);
			const float A = IsDigit(C) ? Cell : W;
			if (Adv) { Adv->Add(A); }
			if (Ink) { Ink->Add(W); }
			Tot += A;
		}
		return Tot;
	}
}

void UXGearCCHudWidget::SetFontSet(int32 Set) { GFontSet = FMath::Clamp(Set, 0, 3); }
int32 UXGearCCHudWidget::FontSet() { return GFontSet; }"""),
("""	const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	const FVector2D Sz = Fm->Measure(S, FontOf(Px, 0, Face), 1.f);
	return FVector2f(float(Sz.X), float(Sz.Y));
}""", """	const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	const FSlateFontInfo Fi = FontOf(Px, 0, Face);
	const FVector2D Sz = Fm->Measure(S, Fi, 1.f);
	if (Face != 2) { return FVector2f(float(Sz.X), float(Sz.Y)); }
	return FVector2f(DigitLayout(Fm, S, Fi, nullptr, nullptr), float(Sz.Y));   // 数字の字 = 描くときと同じ置き方の幅
}"""),
("""		// ---- β P2: 絵（2）・9 スライスの枠（3）----
		if (P.Style == 2 || P.Style == 3)""", """		// ---- β P2（§5u-1）: ガラスの板（6）= 後ろをぼかす（形 = 角の丸い四角 = 板と同じ形）+ 半透明の板 + 細い光の縁（板の内側）----
		if (P.Style == 6)
		{
			++LastGlass;
			const float Rad = FMath::Max(0.f, P.Chamfer);   // 角の半径（画面の画素）
			const FGeometry Child = G.MakeChild(FVector2f(P.Size.X * Inv, P.Size.Y * Inv), FSlateLayoutTransform(FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
			if (GXGearCCHudBlur != 0 && GXGearCCHudBlurStr > 0.f && P.Ghost < 0.5f)
			{
				// SBackgroundBlur::OnPaint（UE 5.7）と同じ式: 描画の空間の四角・強さ → 核の大きさ・縮め・角の半径は描画の画素
				const FSlateRect Rr = Child.GetRenderBoundingRect();
				const FPaintGeometry Bg(Rr.GetTopLeft(), Rr.GetSize(), Child.GetAccumulatedLayoutTransform().GetScale());
				int32 RtW = FMath::RoundToInt(Rr.GetSize().X), RtH = FMath::RoundToInt(Rr.GetSize().Y);
				int32 Kernel = FMath::RoundToInt(GXGearCCHudBlurStr * 3.f), Down = 0;
				if (Kernel > 9) { Down = Kernel >= 64 ? (Kernel >= 96 ? 4 : 3) : 2; Kernel /= Down; }
				if (Kernel % 2 == 0) { ++Kernel; }
				Kernel = FMath::Clamp(Kernel, 3, 255);
				float Str = FMath::Max(0.5f, GXGearCCHudBlurStr);
				if (Down > 0) { RtW = FMath::DivideAndRoundUp(RtW, Down); RtH = FMath::DivideAndRoundUp(RtH, Down); Str /= float(Down); }
				if (RtW > 0 && RtH > 0)
				{
					Out.PushClip(FSlateClippingZone(Child));
					FSlateDrawElement::MakePostProcessBlur(Out, L, Bg, FVector4f(float(Kernel), Str, float(RtW), float(RtH)), Down, FVector4f(Rad, Rad, Rad, Rad));
					Out.PopClip();
					++LastBlur;
				}
				++L;
			}
			// 板 + 縁（Slate の角の丸い箱 = 縁は箱の内側に描かれる = 板の外へはみ出さない）
			const FSlateRoundedBoxBrush Rb(P.Tint, Rad * Inv, P.EdgeCol, FMath::Max(1.f, P.EdgeW) * Inv);
			FSlateDrawElement::MakeBox(Out, L, Child.ToPaintGeometry(), &Rb, ESlateDrawEffect::None, FLinearColor::White);
			continue;
		}
		// ---- β P2: 絵（2）・9 スライスの枠（3）----
		if (P.Style == 2 || P.Style == 3)"""),
("""	LastPartDraws = 0;
	int32 NPlate = 0, NIcon = 0, NSkill = 0;""", """	LastPartDraws = 0;
	LastGlass = LastBlur = 0;
	int32 NPlate = 0, NIcon = 0, NSkill = 0;"""),
("""			const FSlateFontInfo Fi = FontOf(PxL, (T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1), T.Face);
			float X = T.Pos.X * Inv;""", """			const FSlateFontInfo Fi = FontOf(PxL, (T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1), T.Face);
			if (T.Face == 2)
			{
				// 🔴 β P2（§5u-2）: 数字の字 = 桁は同じ幅の升（候補の 3 書体とも数字の幅がそろわない = 時計や点が桁で揺れる・Slate は等幅の数字の機能を選べない）
				TArray<float> Adv, Ink;
				const float Tot = DigitLayout(Fm, T.S, FontOf(PxL, 0, 2), &Adv, &Ink);
				float X0 = T.Pos.X * Inv - ((T.Align == 1) ? Tot * 0.5f : (T.Align == 2 ? Tot : 0.f));
				for (int32 i = 0; i < T.S.Len(); ++i)
				{
					const TCHAR C = T.S[i];
					const float Xc = IsDigit(C) ? X0 + (Adv[i] - Ink[i]) * 0.5f : X0;   // 升の真ん中に置く
					FSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(Xc, T.Pos.Y * Inv))), FString(1, &C), Fi, ESlateDrawEffect::None, T.Col);
					X0 += Adv[i];
				}
				continue;
			}
			float X = T.Pos.X * Inv;"""),
])
print("ok")
