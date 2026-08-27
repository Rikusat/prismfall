// XGearGearSelectWidget.cpp — v42.1 F-2: 機体選択の UMG 化（C++ プログラム構築・docs/42 §3）
#include "XGearGearSelectWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Components/Border.h"
#include "Engine/Texture2D.h"
#include "Engine/Font.h"
#include "Engine/Engine.h"
#include "XGearPawn.h"   // XGearProfiles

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

		// パネル背景（暗い半透明・v17 意匠）= UBorder。中央 700×410。
		Panel = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("Panel"));
		Panel->SetBrushColor(FLinearColor(0.02f, 0.03f, 0.06f, 0.85f));
		PlaceOn(Root, Panel, FVector2D(0.f, -40.f), FVector2D(700.f, 410.f));

		// ヒーロー画像枠（UImage・左）
		Hero = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), TEXT("Hero"));
		Hero->SetColorAndOpacity(FLinearColor::White);
		PlaceOn(Root, Hero, FVector2D(-165.f, -20.f), FVector2D(320.f, 260.f));

		auto MkText = [&](const TCHAR* Name, int32 Size, const FLinearColor& Col) -> UTextBlock*
		{
			UTextBlock* T = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
			// 🔴 FSlateFontInfo の (UObject*,float) コンストラクタは SlateCore 直リンクが要る（未リンクで LNK2019）。
			//   既定フォント情報をコピー → メンバ代入で **engine の小フォント（CJK 対応・Canvas HUD と同一）** に差し替える。
			//   これで SlateCore コンストラクタを呼ばず（Build.cs 非依存）、日本語がトウフにならない。
			FSlateFontInfo Fi = T->GetFont();
			if (F) { Fi.FontObject = F; Fi.TypefaceFontName = NAME_None; }
			Fi.Size = static_cast<float>(Size);
			T->SetFont(Fi);
			T->SetColorAndOpacity(FSlateColor(Col));
			return T;
		};
		// 見出し（大）+ 残り時間（小）= タイポグラフィ階層（§3a-1）
		TitleText = MkText(TEXT("Title"), 20, FLinearColor(0.9f, 0.95f, 1.f));
		PlaceOn(Root, TitleText, FVector2D(-150.f, -215.f), FVector2D(380.f, 30.f));
		RemainText = MkText(TEXT("Remain"), 11, FLinearColor(0.6f, 0.72f, 0.85f));
		PlaceOn(Root, RemainText, FVector2D(120.f, -210.f), FVector2D(220.f, 24.f));
		// 名前（中）・説明（小）・3 軸（小）= 右カラム
		NameText = MkText(TEXT("Name"), 16, Cyan);
		PlaceOn(Root, NameText, FVector2D(175.f, -150.f), FVector2D(300.f, 28.f));
		DescText = MkText(TEXT("Desc"), 11, FLinearColor(0.8f, 0.84f, 0.9f));
		PlaceOn(Root, DescText, FVector2D(175.f, -120.f), FVector2D(300.f, 24.f));
		AxisText = MkText(TEXT("Axis"), 12, FLinearColor(0.75f, 0.82f, 0.7f));
		PlaceOn(Root, AxisText, FVector2D(175.f, -80.f), FVector2D(300.f, 150.f));
	}
	return Super::RebuildWidget();
}

void UXGearGearSelectWidget::Refresh(int32 SelIdx, bool bDying, float RemainSec)
{
	if (!bBuilt)
	{
		return;
	}
	const int32 N = XGearProfiles::Num();
	SelIdx = FMath::Clamp(SelIdx, 0, N - 1);
	const XGearProfiles::FProfile& Cur = XGearProfiles::Get(SelIdx);
	if (TitleText) { TitleText->SetText(FText::FromString(bDying ? TEXT("次に乗る機体を選べ") : TEXT("機体を選べ"))); }
	if (RemainText)
	{
		RemainText->SetText(FText::FromString(
			FString::Printf(TEXT("残り %.0f 秒 — 数字キー 1〜%d / クリック"), FMath::Max(0.f, RemainSec), N)));
	}
	if (NameText) { NameText->SetText(FText::FromString(FString::Printf(TEXT("%d  %s"), SelIdx + 1, *Cur.Name))); }
	if (DescText) { DescText->SetText(FText::FromString(Cur.Desc)); }
	if (AxisText)
	{
		// 3 軸を bar 風の文字で（■=有効/□=無効）+ 意味 + 合計 9
		auto Bar = [](int32 v) { FString s; for (int32 i = 0; i < 5; ++i) { s += (i < v) ? TEXT("■") : TEXT("□"); } return s; };
		AxisText->SetText(FText::FromString(FString::Printf(
			TEXT("速度 %s %d  最高速\nネット %s %d  浮上の速さ\n射撃 %s %d  弾の大きさ/押し出し\n合計 %d（全機体 同じ）"),
			*Bar(Cur.Speed), Cur.Speed, *Bar(Cur.Net), Cur.Net, *Bar(Cur.Shot), Cur.Shot,
			Cur.Speed + Cur.Net + Cur.Shot)));
	}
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
			// フォールバック（画像なし = RANGER）: 枠を暗くして「画像なし」を示す（🔴 は HUD/[FEAT] がログ）
			Hero->SetColorAndOpacity(FLinearColor(0.1f, 0.12f, 0.16f, 0.6f));
		}
	}
}
