// XGearGearSelectWidget.cpp — 🔴 v44 §8 機体選択 v3「Apex 参照トレース」（docs/44 §8 / 採寸はヘッダ参照）
#include "XGearGearSelectWidget.h"
#include "Framework/Application/SlateApplication.h"   // v48.1 フォーカス返還

// 🔴 v111 §1: **機体数を決め打ちしない**（registry の数をそのまま使う）。
//   v108 でストア側（XGearHUD の GEAR 列）だけを直したが、**機体選択画面は別の描画経路**で
//   `Min(7, ...)` が残っており、**SIEGE が出なかった**（docs/56 §3-M = 同じ型が別の場所に残る）。
//   v111 で**機械列挙**して 5 箇所を一度に潰した（目視では v86 で 2 版かけて 1 件も出せていない）。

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

// 8px グリッド（docs/42 §3a-2 継続）。アンカーは**画面基準**（フルブリード = パネル枠なし）
static UCanvasPanelSlot* PlaceAt(UCanvasPanel* Root, UWidget* W, FVector2D Anchor, FVector2D Pos,
                                 FVector2D Size, FVector2D Align = FVector2D(0.f, 0.f))
{
	UCanvasPanelSlot* S = Cast<UCanvasPanelSlot>(Root->AddChild(W));
	if (S)
	{
		S->SetAnchors(FAnchors(Anchor.X, Anchor.Y));
		S->SetAlignment(Align);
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
		UFont* F = GEngine ? GEngine->GetSmallFont() : nullptr;

		// ---- ④ 背景ワッシュ（機体 tint・全面 = Apex のフルブリード構造）----
		WashFar = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("WashFar"));
		PlaceAt(Root, WashFar, FVector2D(0.5f, 0.5f), FVector2D(0, 0), FVector2D(4000, 2400),
		        FVector2D(0.5f, 0.5f));
		WashNear = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("WashNear"));
		PlaceAt(Root, WashNear, FVector2D(0.30f, 0.42f), FVector2D(0, 0), FVector2D(1400, 1300),
		        FVector2D(0.5f, 0.5f));
		WashFloor = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("WashFloor"));
		PlaceAt(Root, WashFloor, FVector2D(0.5f, 1.0f), FVector2D(0, 0), FVector2D(4000, 260),
		        FVector2D(0.5f, 1.0f));

		// ---- ① 左 60%: ヒーロー支配（高さ 78%・中心 x≈30% = 参照の実測比）----
		Hero = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), TEXT("Hero"));
		PlaceAt(Root, Hero, FVector2D(0.30f, 0.52f), FVector2D(0, 0), FVector2D(704, 704),
		        FVector2D(0.5f, 0.5f));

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

		// ---- ② タイポ落差: 巨大な機体名 × 小さな型名一行（x62%・y9% = 参照の名前位置）----
		NameBig = MkText(TEXT("NameBig"), 64, FLinearColor(0.96f, 0.98f, 1.f));
		PlaceAt(Root, NameBig, FVector2D(0.62f, 0.09f), FVector2D(0, 0), FVector2D(560, 88));
		// 🔴 v45 §5: **3 軸を前面化** — Apex 参照の「肩書き」位置（名前の直下）へ 3 軸を統合。
		//   数値+バー+実効値が一見できる（v44 は型名の下の従属 10px = 読み落とされた）
		AxisSmall = MkText(TEXT("AxisFront"), 14, FLinearColor(0.88f, 0.93f, 0.86f));
		PlaceAt(Root, AxisSmall, FVector2D(0.62f, 0.09f), FVector2D(2, 96), FVector2D(560, 96));
		// 型名一行（和名+戦い方）は 3 軸の下へ従属
		TypeLine = MkText(TEXT("TypeLine"), 11, FLinearColor(0.80f, 0.86f, 0.94f));
		PlaceAt(Root, TypeLine, FVector2D(0.62f, 0.09f), FVector2D(2, 200), FVector2D(560, 24));

		// 左上: 小さな見出し + 残り時間（Apex 同様に周辺情報は小さく）
		TitleSmall = MkText(TEXT("TitleS"), 16, FLinearColor(0.9f, 0.94f, 1.f));
		PlaceAt(Root, TitleSmall, FVector2D(0.02f, 0.03f), FVector2D(0, 0), FVector2D(400, 28));
		RemainText = MkText(TEXT("RemainS"), 11, FLinearColor(0.65f, 0.75f, 0.88f));
		PlaceAt(Root, RemainText, FVector2D(0.02f, 0.03f), FVector2D(0, 30), FVector2D(400, 22));

		// ---- ③ 右の斜めカード格子（7 枚・88×66・間隔 8・シア −6°）----
		const int32 N = XGearProfiles::Num();
		for (int32 i = 0; i < N; ++i)
		{
			UButton* B = WidgetTree->ConstructWidget<UButton>(
				UButton::StaticClass(), *FString::Printf(TEXT("Card%d"), i));
			// 🔴 v48.1（不具合54 真因）: UButton は既定 focusable=true で、クリックが Slate キーボード
			//   フォーカスを**奪ったまま返さない** → 以後 WASD 等のキーが widget に吸われ移動不能
			//   （マウスは GameAndUI 経由で素通り = 射撃だけ効く症状と一致）。
			//   UE5.7 は SetIsFocusable/InitIsFocusable が使えない（不在/protected）ため、
			//   是正は**奪われた瞬間に返す** = PickThumb 末尾の VP フォーカス返還（全クリック経路を被覆）。
			B->SetBackgroundColor(FLinearColor(0.08f, 0.12f, 0.20f, 0.92f));
			UTextBlock* T = MkText(*FString::Printf(TEXT("CardT%d"), i), 10,
			                       FLinearColor(0.88f, 0.92f, 0.98f));
			T->SetJustification(ETextJustify::Center);
			B->AddChild(T);
			// 🔴 v111 §1: 間隔を**機体数で割る**（96px 固定だと 8 機目が画面外へ出る）。
			//   使える幅 = 0.62〜0.98 の 36% = 1600px 画面で 576px。
			const float ThumbStep = (N > 0) ? FMath::Min(96.f, 576.f / float(N)) : 96.f;
			PlaceAt(Root, B, FVector2D(0.62f, 0.30f), FVector2D(float(i) * ThumbStep, 0.f),
			        FVector2D(88, 66));
			B->SetRenderShear(FVector2D(-6.f, 0.f));   // 斜めカード（Apex の格子の傾き）
			Thumbs.Add(B);
			ThumbTexts.Add(T);
		}
		// 🔴 v115 §3（docs/56 §3-Q の第 3 段 = **操作**）:
		//   v111 で「枠は出るのに 8 枠目が押せない」を踏み、`OnThumb7` を**手で足した**。
		//   だがそれは**1 件の対症療法**で、9 機目でまったく同じことが起きる型だった。
		//   UMG の `OnClicked` は引数を取らないので添字を渡せず、ハンドラは個数分要る。
		//   → **配線をループにし、ハンドラ数が足りないときは 🔴 Error で鳴らす**。
		//     黙って押せない枠が出る（= v111 の絵）ことだけは二度と起こさない。
		{
			using FThumbFn = void (UXGearGearSelectWidget::*)();
			static const FThumbFn Fns[] = {
				&UXGearGearSelectWidget::OnThumb0, &UXGearGearSelectWidget::OnThumb1,
				&UXGearGearSelectWidget::OnThumb2, &UXGearGearSelectWidget::OnThumb3,
				&UXGearGearSelectWidget::OnThumb4, &UXGearGearSelectWidget::OnThumb5,
				&UXGearGearSelectWidget::OnThumb6, &UXGearGearSelectWidget::OnThumb7,
				&UXGearGearSelectWidget::OnThumb8,
			};
			const int32 NFn = UE_ARRAY_COUNT(Fns);
			for (int32 i = 0; i < Thumbs.Num() && i < NFn; ++i)
			{
				Thumbs[i]->OnClicked.__Internal_AddDynamic(
					this, Fns[i], FName(*FString::Printf(TEXT("OnThumb%d"), i)));
			}
			if (Thumbs.Num() > NFn)
			{
				UE_LOG(LogTemp, Error,
				       TEXT("[GEARSEL] 🔴 **クリック配線が足りない**: サムネ %d 枠に対しハンドラ %d 個。"
				            "**%d 枠目以降は押せない**。XGearGearSelectWidget に OnThumb%d を足すこと"
				            "（docs/56 §3-Q = 実装/表示/操作の第 3 段）"),
				       Thumbs.Num(), NFn, NFn + 1, NFn);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[GEARSEL] サムネ **%d 枠** / クリック配線 **%d 本**（registry %d 機）"),
			       Thumbs.Num(), FMath::Min(Thumbs.Num(), NFn), XGearProfiles::Num());
		}

		// ライブ回転小窓（X-GEAR 維持: 実メッシュ = 退行の可視化・左下）
		Live = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), TEXT("Live"));
		PlaceAt(Root, Live, FVector2D(0.02f, 0.97f), FVector2D(0, 0), FVector2D(176, 140),
		        FVector2D(0.f, 1.f));

		Flash = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("Flash"));
		Flash->SetBrushColor(FLinearColor(1.f, 1.f, 1.f, 0.f));
		Flash->SetVisibility(ESlateVisibility::HitTestInvisible);
		PlaceAt(Root, Flash, FVector2D(0.5f, 0.5f), FVector2D(0, 0), FVector2D(4000, 2400),
		        FVector2D(0.5f, 0.5f));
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
	const int32 N = XGearProfiles::Num();
	Idx = FMath::Clamp(Idx, 0, N - 1);
	if (Idx != P->PendingProfileIdx)
	{
		P->PendingProfileIdx = Idx;
		if (!P->IsDying())
		{
			P->ApplyProfile(Idx, TEXT("選択画面クリック（即時・v3）"));
		}
		FlashT = 0.18f;
	}
	// 🔴 v48.1（不具合54）: クリックで Slate が奪ったキーボードフォーカスを**即返す**
	//   （「UI がフォーカスを返す」規約 = docs/13 §21。返さない UI は WASD を殺す）
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
}

void UXGearGearSelectWidget::OnThumb0() { PickThumb(0); }
void UXGearGearSelectWidget::OnThumb1() { PickThumb(1); }
void UXGearGearSelectWidget::OnThumb2() { PickThumb(2); }
void UXGearGearSelectWidget::OnThumb3() { PickThumb(3); }
void UXGearGearSelectWidget::OnThumb4() { PickThumb(4); }
void UXGearGearSelectWidget::OnThumb5() { PickThumb(5); }
void UXGearGearSelectWidget::OnThumb6() { PickThumb(6); }
void UXGearGearSelectWidget::OnThumb7() { PickThumb(7); }   // v111 §1: 8 機目
void UXGearGearSelectWidget::OnThumb8() { PickThumb(8); }   // v115 §3: 9 機目

void UXGearGearSelectWidget::Refresh(AXGearPawn* P, int32 SelIdx, bool bDying, float RemainSec,
                                     float RemainFrac, UTextureRenderTarget2D* LiveRT)
{
	if (!bBuilt)
	{
		return;
	}
	PawnRef = P;
	RemainFracNow = FMath::Clamp(RemainFrac, 0.f, 1.f);
	const int32 N = XGearProfiles::Num();
	SelIdx = FMath::Clamp(SelIdx, 0, N - 1);
	const XGearProfiles::FProfile& Cur = XGearProfiles::Get(SelIdx);

	// ---- モーション ----
	const double NowRT = FPlatformTime::Seconds();
	const float Dt = (LastRefreshRT > 0.0) ? float(FMath::Min(0.1, NowRT - LastRefreshRT)) : 0.016f;
	LastRefreshRT = NowRT;
	ShowT = FMath::Min(ShowT + Dt, 0.2f);
	SpinPhase += Dt * 9.f;
	if (SelIdx != LastSel)
	{
		if (LastSel >= 0) { PulseT = 0.22f; }
		LastSel = SelIdx;
	}
	PulseT = FMath::Max(0.f, PulseT - Dt);
	FlashT = FMath::Max(0.f, FlashT - Dt);
	const float K = FMath::InterpEaseOut(0.f, 1.f, ShowT / 0.2f, 2.f);
	SetRenderTranslation(FVector2D(0.f, (1.f - K) * -40.f));
	SetRenderOpacity(K);
	if (Hero)
	{
		const float PK = 1.f + 0.05f * FMath::Square(PulseT / 0.22f);
		Hero->SetRenderScale(FVector2D(PK, PK));
	}
	if (Flash)
	{
		Flash->SetBrushColor(FLinearColor(1.f, 1.f, 1.f, 0.30f * (FlashT / 0.18f)));
	}

	// ---- ④ 機体 tint のワッシュ（支配軸のアクセント色 = 型の色で画面が染まる）----
	AccentNow = FLinearColor(0.30f, 0.55f, 0.95f);
	{
		const int32 mx = FMath::Max3(Cur.Speed, Cur.Net, Cur.Shot);
		if (Cur.Speed == mx && Cur.Net < mx && Cur.Shot < mx) { AccentNow = FLinearColor(0.20f, 0.85f, 0.38f); }
		else if (Cur.Net == mx && Cur.Speed < mx && Cur.Shot < mx) { AccentNow = FLinearColor(0.16f, 0.62f, 0.95f); }
		else if (Cur.Shot == mx && Cur.Speed < mx && Cur.Net < mx) { AccentNow = FLinearColor(0.95f, 0.52f, 0.16f); }
	}
	if (WashFar)
	{
		WashFar->SetBrushColor(FLinearColor(AccentNow.R * 0.16f, AccentNow.G * 0.16f,
		                                    AccentNow.B * 0.16f, 0.94f));
	}
	if (WashNear)
	{
		WashNear->SetBrushColor(FLinearColor(AccentNow.R * 0.50f, AccentNow.G * 0.50f,
		                                     AccentNow.B * 0.50f, 0.62f));
	}
	if (WashFloor)
	{
		WashFloor->SetBrushColor(FLinearColor(0.f, 0.f, 0.f, 0.5f));
	}

	// ---- ② テキスト（巨大名 × 小型名 + ⑤ 従属 3 軸）----
	if (TitleSmall) { TitleSmall->SetText(FText::FromString(bDying ? TEXT("次に乗る機体を選べ") : TEXT("機体を選べ"))); }
	if (RemainText)
	{
		RemainText->SetText(FText::FromString(
			FString::Printf(TEXT("残り %.0f 秒 — 数字 1〜%d / クリック"), FMath::Max(0.f, RemainSec), N)));
	}
	if (NameBig) { NameBig->SetText(FText::FromString(Cur.Name)); }
	if (TypeLine)
	{
		TypeLine->SetColorAndOpacity(FSlateColor(AccentNow * 1.6f));
		TypeLine->SetText(FText::FromString(FString::Printf(TEXT("%s 型 — %s"), *Cur.Id, *Cur.Desc)));
	}
	if (AxisSmall)
	{
		auto Bar = [](int32 v) { FString s; for (int32 i = 0; i < 5; ++i) { s += (i < v) ? TEXT("■") : TEXT("□"); } return s; };
		AxisSmall->SetText(FText::FromString(FString::Printf(
			TEXT("速度 %s %d   ネット %s %d（Lv%d）   射撃 %s %d\n最高速 ×%.2f ・ 浮上 ×%.2f ・ KB ×%.2f 弾倉 %+.0f%%"),
			*Bar(Cur.Speed), Cur.Speed, *Bar(Cur.Net), Cur.Net, ProfileNetCap(Cur.Net),
			*Bar(Cur.Shot), Cur.Shot,
			ProfileSpeedMul(Cur.Speed), ProfileNetRiseMul(Cur.Net), ProfileShotMul(Cur.Shot),
			(ProfileMagMul(Cur.Shot) - 1.f) * 100.f)));
	}

	// ---- ① ヒーロー画像 ----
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
			Hero->SetColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.f));   // 画像なし = ライブ小窓が主役
		}
	}
	if (Live)
	{
		if (LiveRT)
		{
			FSlateBrush B = Live->GetBrush();
			B.SetResourceObject(LiveRT);
			B.ImageSize = FVector2D(176.f, 140.f);
			Live->SetBrush(B);
			Live->SetColorAndOpacity(FLinearColor::White);
		}
		else
		{
			Live->SetColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.f));
		}
	}

	// ---- ③ カード格子の状態（選択 = アクセント発光 / 数字キー = テキスト内蔵）----
	for (int32 i = 0; i < Thumbs.Num(); ++i)
	{
		const XGearProfiles::FProfile& Pr = XGearProfiles::Get(i);
		if (Thumbs[i])
		{
			Thumbs[i]->SetBackgroundColor(i == SelIdx
				? FLinearColor(AccentNow.R * 0.75f, AccentNow.G * 0.75f, AccentNow.B * 0.75f, 0.98f)
				: FLinearColor(0.07f, 0.10f, 0.17f, 0.90f));
			Thumbs[i]->SetRenderScale(i == SelIdx ? FVector2D(1.06f, 1.06f) : FVector2D(1.f, 1.f));
		}
		if (ThumbTexts[i])
		{
			ThumbTexts[i]->SetText(FText::FromString(
				FString::Printf(TEXT("%d\n%s"), i + 1, *Pr.Name)));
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
	const FVector2D Sz = AllottedGeometry.GetLocalSize();
	auto Line = [&](const FVector2D& A, const FVector2D& B, const FLinearColor& Col, float Th)
	{
		TArray<FVector2D> Pts{A, B};
		FSlateDrawElement::MakeLines(OutDrawElements, L + 1, AllottedGeometry.ToPaintGeometry(),
		                             Pts, ESlateDrawEffect::None, Col, true, Th);
	};
	const FLinearColor Cy(0.25f, 0.85f, 1.f, 0.85f);
	// 結晶ファセット = 画面四隅（フルブリードなのでパネル枠ではなく**画面の四隅**に打つ）
	const float Arm = 30.f, Inset = 10.f;
	for (int32 sx = 0; sx <= 1; ++sx)
	{
		for (int32 sy = 0; sy <= 1; ++sy)
		{
			const FVector2D C(sx ? Sz.X - Inset : Inset, sy ? Sz.Y - Inset : Inset);
			const float dx = sx ? -1.f : 1.f, dy = sy ? -1.f : 1.f;
			Line(C, C + FVector2D(Arm * dx, 0.f), Cy, 2.f);
			Line(C, C + FVector2D(0.f, Arm * dy), Cy, 2.f);
			Line(C + FVector2D(Arm * dx, 0.f), C + FVector2D(Arm * dx * 0.55f, Arm * dy * 0.45f),
			     FLinearColor(Cy.R, Cy.G, Cy.B, 0.4f), 1.f);
		}
	}
	// 十二宮円（ヒーロー背後・薄く・ゆっくり回る = X-GEAR の意匠。参照の絵柄は複製しない）
	{
		const FVector2D HC(Sz.X * 0.30f, Sz.Y * 0.52f);
		const float R0 = Sz.Y * 0.44f, R1 = R0 + 12.f;
		for (int32 i = 0; i < 12; ++i)
		{
			const float A0 = FMath::DegreesToRadians(i * 30.f + SpinPhase);
			const FVector2D D0(FMath::Cos(A0), FMath::Sin(A0));
			Line(HC + D0 * R0, HC + D0 * R1, FLinearColor(0.5f, 0.42f, 1.f, 0.28f), 2.f);
		}
	}
	// ② 巨大名の下線（細い水平ルール = 参照のタイポ構造）+ 残り時間をルール上の充填で示す
	{
		const FVector2D A(Sz.X * 0.62f, Sz.Y * 0.09f + 92.f);
		Line(A, A + FVector2D(420.f, 0.f), FLinearColor(1.f, 1.f, 1.f, 0.35f), 1.f);
		Line(A, A + FVector2D(420.f * RemainFracNow, 0.f),
		     FLinearColor(AccentNow.R * 1.6f, AccentNow.G * 1.6f, AccentNow.B * 1.6f, 0.9f), 3.f);
	}
	// ③ 選択カードのリング（シアン 2px 枠 = カード格子上の選択状態）
	if (LastSel >= 0 && LastSel < XGearProfiles::Num())
	{
		const FVector2D P0(Sz.X * 0.62f + LastSel * 96.f - 4.f, Sz.Y * 0.30f - 4.f);
		const FVector2D S(96.f, 74.f);
		const FLinearColor RC(0.3f, 0.95f, 1.f, 0.95f);
		Line(P0, P0 + FVector2D(S.X, 0), RC, 2.f);
		Line(P0 + FVector2D(S.X, 0), P0 + S, RC, 2.f);
		Line(P0 + S, P0 + FVector2D(0, S.Y), RC, 2.f);
		Line(P0 + FVector2D(0, S.Y), P0, RC, 2.f);
	}
	return L + 2;
}


// v48.1 不具合54 リグ: フォーカス窃取（focusable=false 化後は Slate が拒否する = 根治の陰性対照）+ 確定
void UXGearGearSelectWidget::RigStealFocusAndPick(int32 Idx)
{
	if (Thumbs.IsValidIndex(Idx) && Thumbs[Idx])
	{
		Thumbs[Idx]->SetKeyboardFocus();   // クリック時に Slate が行うことの再現（実ルーティング）
	}
	PickThumb(Idx);
}
