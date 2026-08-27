// XGearGearSelectWidget.cpp — 🔴 v43 §6a 機体選択画面 v2（C++ プログラム構築 UMG / docs/43 §6）
#include "XGearGearSelectWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Components/Border.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/Font.h"
#include "Engine/Engine.h"
#include "Rendering/DrawElements.h"
#include "XGearPawn.h"   // XGearProfiles
#include "XGearTuning.h"

using namespace XGearTuning;

// 8px グリッド（docs/42 §3a-2）: 位置・寸法は 8 の倍数へ載せる
static UCanvasPanelSlot* PlaceOn(UCanvasPanel* Root, UWidget* W, FVector2D Pos, FVector2D Size)
{
	UCanvasPanelSlot* S = Cast<UCanvasPanelSlot>(Root->AddChild(W));
	if (S)
	{
		S->SetAnchors(FAnchors(0.5f, 0.5f));   // 画面中央基準（解像度非依存）
		S->SetAlignment(FVector2D(0.5f, 0.5f));
		S->SetPosition(Pos);
		S->SetSize(Size);
	}
	return S;
}

TSharedRef<SWidget> UXGearGearSelectWidget::RebuildWidget()
{
	if (!bBuilt && WidgetTree)
	{
		bBuilt = true;
		Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("Root"));
		WidgetTree->RootWidget = Root;

		const FLinearColor Cyan(0.2f, 0.85f, 1.0f, 1.f);
		UFont* F = GEngine ? GEngine->GetSmallFont() : nullptr;

		// パネル（960×560 = 8px グリッド）: 2 層（本体 + ヘッダ帯）= 奥行き（§3a-4）
		Panel = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("Panel"));
		Panel->SetBrushColor(FLinearColor(0.015f, 0.025f, 0.055f, 0.88f));
		PlaceOn(Root, Panel, FVector2D(0.f, -24.f), FVector2D(960.f, 560.f));
		HeaderBand = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("Header"));
		HeaderBand->SetBrushColor(FLinearColor(0.05f, 0.09f, 0.16f, 0.55f));
		PlaceOn(Root, HeaderBand, FVector2D(0.f, -272.f), FVector2D(960.f, 64.f));

		// 左 40%: ヒーロー画像（384×384）
		Hero = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), TEXT("Hero"));
		PlaceOn(Root, Hero, FVector2D(-264.f, -16.f), FVector2D(384.f, 384.f));
		// 右下: ライブ回転小窓（実メッシュ = 退行の可視化・160×128）
		Live = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), TEXT("Live"));
		PlaceOn(Root, Live, FVector2D(336.f, 96.f), FVector2D(160.f, 128.f));

		auto MkText = [&](const TCHAR* Name, int32 Size, const FLinearColor& Col) -> UTextBlock*
		{
			UTextBlock* T = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
			FSlateFontInfo Fi = T->GetFont();
			if (F) { Fi.FontObject = F; Fi.TypefaceFontName = NAME_None; }
			Fi.Size = float(Size);
			T->SetFont(Fi);
			T->SetColorAndOpacity(FSlateColor(Col));
			return T;
		};
		// 階層タイポ（§3a-1）: 見出し 22 / 機体名 26 / 型名 15 / 本文 11
		TitleText = MkText(TEXT("Title"), 22, FLinearColor(0.92f, 0.95f, 1.f));
		PlaceOn(Root, TitleText, FVector2D(-296.f, -272.f), FVector2D(360.f, 40.f));
		RemainText = MkText(TEXT("Remain"), 11, FLinearColor(0.62f, 0.72f, 0.86f));
		PlaceOn(Root, RemainText, FVector2D(224.f, -272.f), FVector2D(400.f, 24.f));
		NameText = MkText(TEXT("Name"), 26, FLinearColor(0.95f, 0.97f, 1.f));
		PlaceOn(Root, NameText, FVector2D(200.f, -184.f), FVector2D(432.f, 40.f));
		TypeTag = MkText(TEXT("Type"), 15, Cyan);
		PlaceOn(Root, TypeTag, FVector2D(200.f, -144.f), FVector2D(432.f, 24.f));
		DescText = MkText(TEXT("Desc"), 11, FLinearColor(0.82f, 0.86f, 0.92f));
		PlaceOn(Root, DescText, FVector2D(200.f, -112.f), FVector2D(432.f, 24.f));
		AxisText = MkText(TEXT("Axis"), 12, FLinearColor(0.78f, 0.84f, 0.74f));
		PlaceOn(Root, AxisText, FVector2D(200.f, -8.f), FVector2D(432.f, 176.f));

		// 下部: 7 サムネ（UButton = クリック選択の復活。各 120×56・8px 間隔）
		const int32 N = FMath::Min(7, XGearProfiles::Num());
		for (int32 i = 0; i < N; ++i)
		{
			UButton* B = WidgetTree->ConstructWidget<UButton>(
				UButton::StaticClass(), *FString::Printf(TEXT("Thumb%d"), i));
			B->SetBackgroundColor(FLinearColor(0.10f, 0.16f, 0.26f, 0.85f));
			UTextBlock* T = MkText(*FString::Printf(TEXT("ThumbT%d"), i), 11,
			                       FLinearColor(0.85f, 0.90f, 0.98f));
			T->SetJustification(ETextJustify::Center);
			B->AddChild(T);
			const float X0 = -3.f * 128.f;
			PlaceOn(Root, B, FVector2D(X0 + i * 128.f, 224.f), FVector2D(120.f, 56.f));
			Thumbs.Add(B);
			ThumbTexts.Add(T);
		}
		if (Thumbs.Num() > 0) { Thumbs[0]->OnClicked.AddDynamic(this, &UXGearGearSelectWidget::OnThumb0); }
		if (Thumbs.Num() > 1) { Thumbs[1]->OnClicked.AddDynamic(this, &UXGearGearSelectWidget::OnThumb1); }
		if (Thumbs.Num() > 2) { Thumbs[2]->OnClicked.AddDynamic(this, &UXGearGearSelectWidget::OnThumb2); }
		if (Thumbs.Num() > 3) { Thumbs[3]->OnClicked.AddDynamic(this, &UXGearGearSelectWidget::OnThumb3); }
		if (Thumbs.Num() > 4) { Thumbs[4]->OnClicked.AddDynamic(this, &UXGearGearSelectWidget::OnThumb4); }
		if (Thumbs.Num() > 5) { Thumbs[5]->OnClicked.AddDynamic(this, &UXGearGearSelectWidget::OnThumb5); }
		if (Thumbs.Num() > 6) { Thumbs[6]->OnClicked.AddDynamic(this, &UXGearGearSelectWidget::OnThumb6); }

		// 確定フラッシュ（全面・白・普段は透明）
		Flash = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("Flash"));
		Flash->SetBrushColor(FLinearColor(1.f, 1.f, 1.f, 0.f));
		Flash->SetVisibility(ESlateVisibility::HitTestInvisible);
		PlaceOn(Root, Flash, FVector2D(0.f, -24.f), FVector2D(960.f, 560.f));
	}
	return Super::RebuildWidget();
}

void UXGearGearSelectWidget::PickThumb(int32 Idx)
{
	AXGearPawn* P = PawnRef.Get();
	if (!P)
	{
		return;
	}
	const int32 N = FMath::Min(7, XGearProfiles::Num());
	Idx = FMath::Clamp(Idx, 0, N - 1);
	if (Idx != P->PendingProfileIdx)
	{
		P->PendingProfileIdx = Idx;
		if (!P->IsDying())
		{
			P->ApplyProfile(Idx, TEXT("選択画面クリック（即時・UMG v2）"));
		}
		FlashT = 0.18f;   // 確定フラッシュ（§6a モーション）
	}
}

void UXGearGearSelectWidget::OnThumb0() { PickThumb(0); }
void UXGearGearSelectWidget::OnThumb1() { PickThumb(1); }
void UXGearGearSelectWidget::OnThumb2() { PickThumb(2); }
void UXGearGearSelectWidget::OnThumb3() { PickThumb(3); }
void UXGearGearSelectWidget::OnThumb4() { PickThumb(4); }
void UXGearGearSelectWidget::OnThumb5() { PickThumb(5); }
void UXGearGearSelectWidget::OnThumb6() { PickThumb(6); }

void UXGearGearSelectWidget::Refresh(AXGearPawn* P, int32 SelIdx, bool bDying, float RemainSec,
                                     float RemainFrac, UTextureRenderTarget2D* LiveRT)
{
	if (!bBuilt)
	{
		return;
	}
	PawnRef = P;
	RemainFracNow = FMath::Clamp(RemainFrac, 0.f, 1.f);
	const int32 N = FMath::Min(7, XGearProfiles::Num());
	SelIdx = FMath::Clamp(SelIdx, 0, N - 1);
	const XGearProfiles::FProfile& Cur = XGearProfiles::Get(SelIdx);
	const XGearProfiles::FProfile& Bal = XGearProfiles::Get(0);   // 均衡 3/3/3 = Δ の基準

	// ---- モーション（§3a-3: 静止画面を作らない）----
	const double NowRT = FPlatformTime::Seconds();
	const float Dt = (LastRefreshRT > 0.0) ? float(FMath::Min(0.1, NowRT - LastRefreshRT)) : 0.016f;
	LastRefreshRT = NowRT;
	ShowT = FMath::Min(ShowT + Dt, 0.2f);
	SpinPhase += Dt * 12.f;   // 装飾円 12°/s（NativePaint が読む）
	if (SelIdx != LastSel)
	{
		if (LastSel >= 0) { PulseT = 0.22f; }
		LastSel = SelIdx;
	}
	PulseT = FMath::Max(0.f, PulseT - Dt);
	FlashT = FMath::Max(0.f, FlashT - Dt);
	// スライドイン 200ms（上 40px → 0・イーズアウト）
	const float K = FMath::InterpEaseOut(0.f, 1.f, ShowT / 0.2f, 2.f);
	SetRenderTranslation(FVector2D(0.f, (1.f - K) * -40.f));
	SetRenderOpacity(K);
	// 選択パルス（ヒーローの一瞬の拡大）
	if (Hero)
	{
		const float PK = 1.f + 0.06f * FMath::Square(PulseT / 0.22f);
		Hero->SetRenderScale(FVector2D(PK, PK));
	}
	if (Flash)
	{
		Flash->SetBrushColor(FLinearColor(1.f, 1.f, 1.f, 0.35f * (FlashT / 0.18f)));
	}

	// ---- テキスト（階層タイポ + Δ均衡比）----
	if (TitleText) { TitleText->SetText(FText::FromString(bDying ? TEXT("次に乗る機体を選べ") : TEXT("機体を選べ"))); }
	if (RemainText)
	{
		RemainText->SetText(FText::FromString(
			FString::Printf(TEXT("残り %.0f 秒 — 数字 1〜%d / クリック"), FMath::Max(0.f, RemainSec), N)));
	}
	if (NameText) { NameText->SetText(FText::FromString(FString::Printf(TEXT("%d  %s"), SelIdx + 1, *Cur.Name))); }
	if (TypeTag)
	{
		// アクセント色 = 支配軸（速度=緑/ネット=シアン/射撃=橙/均衡=白青）
		FLinearColor Ac(0.65f, 0.8f, 1.2f);
		const int32 mx = FMath::Max3(Cur.Speed, Cur.Net, Cur.Shot);
		if (Cur.Speed == mx && Cur.Net < mx && Cur.Shot < mx) { Ac = FLinearColor(0.35f, 1.5f, 0.6f); }
		else if (Cur.Net == mx && Cur.Speed < mx && Cur.Shot < mx) { Ac = FLinearColor(0.3f, 1.0f, 1.8f); }
		else if (Cur.Shot == mx && Cur.Speed < mx && Cur.Net < mx) { Ac = FLinearColor(1.8f, 0.9f, 0.35f); }
		TypeTag->SetColorAndOpacity(FSlateColor(Ac));
		TypeTag->SetText(FText::FromString(FString::Printf(TEXT("―― %s 型 ――"), *Cur.Id)));
	}
	if (DescText) { DescText->SetText(FText::FromString(Cur.Desc)); }
	if (AxisText)
	{
		auto Bar = [](int32 v) { FString s; for (int32 i = 0; i < 5; ++i) { s += (i < v) ? TEXT("■") : TEXT("□"); } return s; };
		auto Delta = [](int32 v, int32 b) { const int32 d = v - b; return d == 0 ? FString(TEXT("±0")) : FString::Printf(TEXT("%+d"), d); };
		AxisText->SetText(FText::FromString(FString::Printf(
			TEXT("速度   %s %d（均衡%s）  最高速 ×%.2f\nネット %s %d（均衡%s）  浮上 ×%.2f・上限 Lv%d\n射撃   %s %d（均衡%s）  KB ×%.2f・弾倉 %+.0f%%\n\n合計 %d（全機体 同じ = 課金で強くならない）"),
			*Bar(Cur.Speed), Cur.Speed, *Delta(Cur.Speed, Bal.Speed), ProfileSpeedMul(Cur.Speed),
			*Bar(Cur.Net), Cur.Net, *Delta(Cur.Net, Bal.Net), ProfileNetRiseMul(Cur.Net), ProfileNetCap(Cur.Net),
			*Bar(Cur.Shot), Cur.Shot, *Delta(Cur.Shot, Bal.Shot), ProfileShotMul(Cur.Shot),
			(ProfileMagMul(Cur.Shot) - 1.f) * 100.f,
			Cur.Speed + Cur.Net + Cur.Shot)));
	}

	// ---- ヒーロー画像 + ライブ RT ----
	if (Hero)
	{
		bool bTex = false;
		if (Cur.Image != TEXT("-") && !Cur.Image.IsEmpty())
		{
			const FString Path = FString::Printf(
				TEXT("/Game/XGear/UI/GearSelect/T_%s.T_%s"), *Cur.Image, *Cur.Image);
			if (UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, *Path))
			{
				Hero->SetBrushFromTexture(Tex);
				Hero->SetColorAndOpacity(FLinearColor::White);
				bTex = true;
			}
		}
		if (!bTex)
		{
			Hero->SetColorAndOpacity(FLinearColor(0.1f, 0.12f, 0.16f, 0.55f));
		}
	}
	if (Live)
	{
		if (LiveRT)
		{
			// UImage に RT 直指定 API は無い → ブラシの ResourceObject へ差す（確実な最小経路）
			FSlateBrush B = Live->GetBrush();
			B.SetResourceObject(LiveRT);
			B.ImageSize = FVector2D(160.f, 128.f);
			Live->SetBrush(B);
			Live->SetColorAndOpacity(FLinearColor::White);
			Live->SetVisibility(ESlateVisibility::HitTestInvisible);
		}
		else
		{
			Live->SetColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.f));
		}
	}

	// ---- 7 サムネ（選択 = シアン強調 / 非選択 = 暗色。状態が読める = §3a-6）----
	for (int32 i = 0; i < Thumbs.Num(); ++i)
	{
		const XGearProfiles::FProfile& Pr = XGearProfiles::Get(i);
		if (Thumbs[i])
		{
			Thumbs[i]->SetBackgroundColor(i == SelIdx
				? FLinearColor(0.16f, 0.42f, 0.66f, 0.95f)
				: FLinearColor(0.07f, 0.11f, 0.18f, 0.85f));
		}
		if (ThumbTexts[i])
		{
			ThumbTexts[i]->SetText(FText::FromString(
				FString::Printf(TEXT("%d %s\n%d/%d/%d"), i + 1, *Pr.Name, Pr.Speed, Pr.Net, Pr.Shot)));
		}
	}
}

int32 UXGearGearSelectWidget::NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry,
                                          const FSlateRect& MyCullingRect,
                                          FSlateWindowElementList& OutDrawElements, int32 LayerId,
                                          const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	const int32 L = Super::NativePaint(Args, AllottedGeometry, MyCullingRect, OutDrawElements,
	                                   LayerId, InWidgetStyle, bParentEnabled);
	// ---- §3a-5 意匠 = 結晶ファセットの隅ブラケット + 十二宮の装飾円 + 残り時間リング（Slate 直描画）----
	const FVector2D Sz = AllottedGeometry.GetLocalSize();
	const FVector2D C = Sz * 0.5f + FVector2D(0.f, -24.f);   // パネル中心（Panel 位置と一致）
	const FVector2D Half(480.f, 280.f);                       // パネル 960×560 の半分
	const FLinearColor Cy(0.25f, 0.85f, 1.f, 0.9f);
	auto Line = [&](const FVector2D& A, const FVector2D& B, const FLinearColor& Col, float Th)
	{
		TArray<FVector2D> Pts{A, B};
		FSlateDrawElement::MakeLines(OutDrawElements, L + 1, AllottedGeometry.ToPaintGeometry(),
		                             Pts, ESlateDrawEffect::None, Col, true, Th);
	};
	// 結晶ブラケット（四隅の L 字 + 45° ファセット）
	const float Arm = 26.f;
	for (int32 sx = -1; sx <= 1; sx += 2)
	{
		for (int32 sy = -1; sy <= 1; sy += 2)
		{
			const FVector2D Corner = C + FVector2D(Half.X * sx, Half.Y * sy);
			Line(Corner, Corner - FVector2D(Arm * sx, 0.f), Cy, 2.f);
			Line(Corner, Corner - FVector2D(0.f, Arm * sy), Cy, 2.f);
			Line(Corner - FVector2D(Arm * sx, 0.f), Corner - FVector2D(Arm * sx * 0.55f, Arm * sy * 0.45f),
			     FLinearColor(Cy.R, Cy.G, Cy.B, 0.5f), 1.f);
		}
	}
	// 十二宮の装飾円（ヒーローの背後・12 分割の目盛り・ゆっくり回る = 静止画面を作らない）
	{
		const FVector2D HC = C + FVector2D(-264.f, 8.f);
		const float R0 = 208.f, R1 = 220.f;
		for (int32 i = 0; i < 12; ++i)
		{
			const float A0 = FMath::DegreesToRadians(i * 30.f + SpinPhase);
			const FVector2D D0(FMath::Cos(A0), FMath::Sin(A0));
			Line(HC + D0 * R0, HC + D0 * R1, FLinearColor(0.5f, 0.4f, 1.f, 0.45f), 2.f);
			const float A1 = FMath::DegreesToRadians(i * 30.f + SpinPhase + 15.f);
			const FVector2D D1(FMath::Cos(A1), FMath::Sin(A1));
			Line(HC + D1 * (R0 + 4.f), HC + D1 * (R1 - 4.f), FLinearColor(0.5f, 0.4f, 1.f, 0.22f), 1.f);
		}
	}
	// 残り時間リング（右上・減っていく弧 = 状態の可視化 §3a-6）
	{
		const FVector2D TC = C + FVector2D(Half.X - 48.f, -Half.Y + 32.f);
		const float R = 18.f;
		const int32 Seg = 28;
		const int32 Lit = FMath::RoundToInt(Seg * RemainFracNow);
		for (int32 i = 0; i < Seg; ++i)
		{
			const float A0 = FMath::DegreesToRadians(-90.f + 360.f * i / Seg);
			const float A1 = FMath::DegreesToRadians(-90.f + 360.f * (i + 1) / Seg);
			const FLinearColor Col = (i < Lit)
				? FLinearColor(0.3f, 0.9f, 1.f, 0.9f)
				: FLinearColor(0.2f, 0.25f, 0.35f, 0.5f);
			Line(TC + FVector2D(FMath::Cos(A0), FMath::Sin(A0)) * R,
			     TC + FVector2D(FMath::Cos(A1), FMath::Sin(A1)) * R, Col, 3.f);
		}
	}
	return L + 2;
}
