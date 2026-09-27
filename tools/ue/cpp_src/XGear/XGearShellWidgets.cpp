#include "XGearShellWidgets.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "EngineUtils.h"   // TActorIterator（RESULT の順位表）
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "XGearF1GameMode.h"
#include "XGearPawn.h"
#include "XGearPlatform.h"
#include "XGearCaptureNet.h"   // RESULT: セッション合計の捕獲数
#include "XGearShell.h"
#include "XGearTuning.h"

// 🔴 v64a: ヘッダから移した（不完全型のままヘッダで代入していた = 潜在欠陥）。
void UXGearShellScreen::Attach(AXGearShell* InShell)
{
	Shell = InShell;
}


using namespace XGearTuning;

// 参照色（機体選択で確立した語彙 = シアン発光・暗い半透明）
static const FLinearColor kCyan(0.20f, 0.85f, 1.00f);
static const FLinearColor kInk(0.04f, 0.06f, 0.10f, 0.86f);
static const FLinearColor kText(0.92f, 0.96f, 1.00f);
static const FLinearColor kDim(0.62f, 0.72f, 0.86f);

// ---------------------------------------------------------------- 基底: 構築ヘルパ
void UXGearShellScreen::PlaceAt(UWidget* W, FVector2D Anchor, FVector2D Pos, FVector2D Size,
                                FVector2D Align)
{
	if (UCanvasPanelSlot* S = Cast<UCanvasPanelSlot>(Root->AddChild(W)))
	{
		S->SetAnchors(FAnchors(Anchor.X, Anchor.Y));
		S->SetAlignment(Align);
		S->SetPosition(Pos);
		S->SetSize(Size);
	}
}

UTextBlock* UXGearShellScreen::MkText(const TCHAR* Name, int32 Size, const FLinearColor& Col)
{
	UTextBlock* T = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
	FSlateFontInfo Fi = T->GetFont();
	if (UFont* F = GEngine ? GEngine->GetSmallFont() : nullptr)
	{
		Fi.FontObject = F;
		Fi.TypefaceFontName = NAME_None;
	}
	Fi.Size = float(Size);
	T->SetFont(Fi);
	T->SetColorAndOpacity(FSlateColor(Col));
	return T;
}

UButton* UXGearShellScreen::MkButton(const TCHAR* Name, const TCHAR* Label, int32 Idx, int32 FontSize)
{
	UButton* B = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass(), Name);
	B->SetBackgroundColor(FLinearColor(0.06f, 0.10f, 0.16f, 0.80f));
	UTextBlock* T = MkText(*FString::Printf(TEXT("%s_T"), Name), FontSize, kText);
	T->SetText(FText::FromString(Label));
	T->SetJustification(ETextJustify::Center);
	B->AddChild(T);
	while (Buttons.Num() <= Idx) { Buttons.Add(nullptr); ButtonTexts.Add(nullptr); }
	Buttons[Idx] = B;
	ButtonTexts[Idx] = T;
	// 🔴 配線は必ずここを通る（基底の UFUNCTION → HandleButton → フォーカス返還 → OnButton）
	switch (Idx)
	{
	case 0: B->OnClicked.AddDynamic(this, &UXGearShellScreen::OnBtn0); break;
	case 1: B->OnClicked.AddDynamic(this, &UXGearShellScreen::OnBtn1); break;
	case 2: B->OnClicked.AddDynamic(this, &UXGearShellScreen::OnBtn2); break;
	case 3: B->OnClicked.AddDynamic(this, &UXGearShellScreen::OnBtn3); break;
	case 4: B->OnClicked.AddDynamic(this, &UXGearShellScreen::OnBtn4); break;
	default: B->OnClicked.AddDynamic(this, &UXGearShellScreen::OnBtn5); break;
	}
	return B;
}

TSharedRef<SWidget> UXGearShellScreen::RebuildWidget()
{
	if (!bBuilt && WidgetTree)
	{
		bBuilt = true;
		Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("Root"));
		WidgetTree->RootWidget = Root;
		// 暗い半透明の下地（共通言語）。v56 §1b: TITLE では敷かない（青幕の削除）
		if (WantInk())
		{
			UBorder* Ink = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("Ink"));
			Ink->SetBrushColor(kInk);
			Ink->SetVisibility(ESlateVisibility::HitTestInvisible);
			PlaceAt(Ink, FVector2D(0.5f, 0.5f), FVector2D(0, 0), FVector2D(4000, 2400),
			        FVector2D(0.5f, 0.5f));
		}
		BuildScreen();
	}
	return Super::RebuildWidget();
}

// 🔴 docs/13 §21 の**構造的な保証**。全画面のクリックがここを通り、
//    派生の反応より **先に** フォーカスをビューポートへ返す。
//    （v48.1 は PickThumb の末尾 1 箇所だったが、画面が増えると「各画面で書く」規律は破れる）
void UXGearShellScreen::HandleButton(int32 Idx)
{
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
	UE_LOG(LogTemp, Log, TEXT("[SHELL-UI] %s ボタン%d クリック → フォーカス返還（docs/13 §21）"),
	       ScreenName(), Idx);
	OnButton(Idx);
}

void UXGearShellScreen::OnBtn0() { HandleButton(0); }
void UXGearShellScreen::OnBtn1() { HandleButton(1); }
void UXGearShellScreen::OnBtn2() { HandleButton(2); }
void UXGearShellScreen::OnBtn3() { HandleButton(3); }
void UXGearShellScreen::OnBtn4() { HandleButton(4); }
void UXGearShellScreen::OnBtn5() { HandleButton(5); }

// リグ: 実クリックの本質（Slate キーボードフォーカスの移動）を再現してから押す
void UXGearShellScreen::RigClick(int32 Idx)
{
	if (Buttons.IsValidIndex(Idx) && Buttons[Idx])
	{
		Buttons[Idx]->SetKeyboardFocus();   // ← ここが不具合54 の「奪う」側
	}
	HandleButton(Idx);
}

void UXGearShellScreen::NativeTick(const FGeometry& G, float Dt)
{
	Super::NativeTick(G, Dt);
	ShowT = FMath::Min(ShowT + Dt, 10.f);
	SpinT += Dt;
	// 出現イージング（docs/53 §3a「静止した UI は安く見える」）: 0.45s の ease-out
	const float E = FMath::Clamp(ShowT / 0.45f, 0.f, 1.f);
	const float Ease = 1.f - FMath::Pow(1.f - E, 3.f);
	SetRenderOpacity(Ease);
	SetRenderTranslation(FVector2D(0.f, (1.f - Ease) * 26.f));
}

// ---------------------------------------------------------------- 基底: 共通の描き物
int32 UXGearShellScreen::NativePaint(const FPaintArgs& Args, const FGeometry& G,
                                     const FSlateRect& Cull, FSlateWindowElementList& Out,
                                     int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const int32 L = Super::NativePaint(Args, G, Cull, Out, Layer, Style, bParentEnabled);
	const FVector2D Sz = G.GetLocalSize();
	const float A = FMath::Clamp(ShowT / 0.6f, 0.f, 1.f);

	// ---- 結晶ファセットのブラケット（四隅）= 既存 UI の共通語彙 ----
	{
		const float M = 26.f, Len = 86.f;
		TArray<FVector2D> C0 = {FVector2D(M, M + Len), FVector2D(M, M), FVector2D(M + Len, M)};
		TArray<FVector2D> C1 = {FVector2D(Sz.X - M - Len, M), FVector2D(Sz.X - M, M),
		                        FVector2D(Sz.X - M, M + Len)};
		TArray<FVector2D> C2 = {FVector2D(Sz.X - M, Sz.Y - M - Len), FVector2D(Sz.X - M, Sz.Y - M),
		                        FVector2D(Sz.X - M - Len, Sz.Y - M)};
		TArray<FVector2D> C3 = {FVector2D(M + Len, Sz.Y - M), FVector2D(M, Sz.Y - M),
		                        FVector2D(M, Sz.Y - M - Len)};
		const FLinearColor Bc = kCyan.CopyWithNewOpacity(0.55f * A);
		FSlateDrawElement::MakeLines(Out, L + 1, G.ToPaintGeometry(), C0, ESlateDrawEffect::None, Bc, true, 2.f);
		FSlateDrawElement::MakeLines(Out, L + 1, G.ToPaintGeometry(), C1, ESlateDrawEffect::None, Bc, true, 2.f);
		FSlateDrawElement::MakeLines(Out, L + 1, G.ToPaintGeometry(), C2, ESlateDrawEffect::None, Bc, true, 2.f);
		FSlateDrawElement::MakeLines(Out, L + 1, G.ToPaintGeometry(), C3, ESlateDrawEffect::None, Bc, true, 2.f);
	}

	// ---- 十二宮の装飾円（微速で回る）= docs/53 §3a ----
	if (WantZodiac())
	{
		const FVector2D Ctr(Sz.X * 0.30f, Sz.Y * 0.50f);
		const float R = FMath::Min(Sz.X, Sz.Y) * 0.30f;
		const float Rot = SpinT * 0.055f;   // 微速
		TArray<FVector2D> Ring;
		for (int32 i = 0; i <= 96; ++i)
		{
			const float T = 2.f * PI * float(i) / 96.f + Rot;
			Ring.Add(Ctr + FVector2D(FMath::Cos(T) * R, FMath::Sin(T) * R));
		}
		FSlateDrawElement::MakeLines(Out, L + 1, G.ToPaintGeometry(), Ring, ESlateDrawEffect::None,
		                             kCyan.CopyWithNewOpacity(0.16f * A), true, 1.f);
		for (int32 i = 0; i < 12; ++i)
		{
			const float T = 2.f * PI * float(i) / 12.f + Rot;
			const FVector2D P0 = Ctr + FVector2D(FMath::Cos(T), FMath::Sin(T)) * (R - 12.f);
			const FVector2D P1 = Ctr + FVector2D(FMath::Cos(T), FMath::Sin(T)) * (R + 12.f);
			TArray<FVector2D> Tick = {P0, P1};
			FSlateDrawElement::MakeLines(Out, L + 1, G.ToPaintGeometry(), Tick, ESlateDrawEffect::None,
			                             kCyan.CopyWithNewOpacity(0.30f * A), true, 1.6f);
		}
	}

	// ---- 画面下端を流れる Traffic の光条（既存シェーダ資産の"読み替え"・軽量）----
	//   本物の M_XG_Traffic はワールドのリボン材なので、ここでは同じ**言語**（流れる細い光条）を
	//   Slate の線で軽く再現する。UI に材を持ち込まない（.uasset なしの方針を崩さない）。
	if (WantStreaks())
	{
		const float Y0 = Sz.Y * 0.90f;
		for (int32 i = 0; i < 7; ++i)
		{
			const float Ph = float(i) * 0.37f;
			const float Sp = 190.f + float(i % 3) * 70.f;
			float X = FMath::Fmod(SpinT * Sp + Ph * Sz.X, Sz.X + 320.f) - 160.f;
			const float Y = Y0 + FMath::Sin(SpinT * 0.9f + Ph * 6.28f) * 9.f + float(i % 4) * 7.f;
			TArray<FVector2D> Seg = {FVector2D(X, Y), FVector2D(X + 150.f, Y)};
			const float Al = (0.10f + 0.16f * FMath::Abs(FMath::Sin(Ph * 3.1f + SpinT))) * A;
			FSlateDrawElement::MakeLines(Out, L + 1, G.ToPaintGeometry(), Seg, ESlateDrawEffect::None,
			                             FLinearColor(1.f, 0.96f, 0.86f, Al), true, 2.2f);
		}
	}
	return L + 2;
}

// ================================================================ §3a TITLE
void UXGearTitleScreen::BuildScreen()
{
	// 🔴 v56 §1a 改題（Ric 裁定・確定）: **ゲームタイトル = X-GEAR**。
	//   docs/53 §7-1 の推奨（ゲーム名 = PRISMFALL）は**誤り**だった。
	//   PRISMFALL は**ゲームモード名**へ回す（MODE_SELECT のカード）。
	Logo = MkText(TEXT("Logo"), 72, FLinearColor(0.97f, 0.99f, 1.f));
	Logo->SetText(FText::FromString(TEXT("X-GEAR")));
	PlaceAt(Logo, FVector2D(0.30f, 0.40f), FVector2D(0, 0), FVector2D(900, 100),
	        FVector2D(0.5f, 0.5f));

	Sub = MkText(TEXT("Sub"), 13, kDim);
	Sub->SetText(FText::FromString(TEXT("FREE FALL - OPEN WORLD ARENA")));
	PlaceAt(Sub, FVector2D(0.30f, 0.40f), FVector2D(0, 58), FVector2D(900, 24),
	        FVector2D(0.5f, 0.5f));

	const TCHAR* Labels[3] = {TEXT("START"), TEXT("SETTINGS"), TEXT("QUIT")};
	for (int32 i = 0; i < 3; ++i)
	{
		UButton* B = MkButton(*FString::Printf(TEXT("TBtn%d"), i), Labels[i], i, 22);
		PlaceAt(B, FVector2D(0.30f, 0.62f), FVector2D(0, float(i) * 62.f), FVector2D(300, 50),
		        FVector2D(0.5f, 0.f));
	}

	Ver = MkText(TEXT("Ver"), 10, kDim.CopyWithNewOpacity(0.7f));
	Ver->SetText(FText::FromString(FString::Printf(TEXT("%s"), BuildTag)));
	PlaceAt(Ver, FVector2D(0.02f, 0.97f), FVector2D(0, 0), FVector2D(1100, 20), FVector2D(0.f, 1.f));
}

void UXGearTitleScreen::OnButton(int32 Idx)
{
	AXGearShell* S = Shell.Get();
	if (!S) { return; }
	if (Idx == 0) { S->RequestStart(); }
	else if (Idx == 1) { S->RequestSettings(); }
	else { S->RequestQuit(); }
}

int32 UXGearTitleScreen::NativePaint(const FPaintArgs& Args, const FGeometry& G,
                                     const FSlateRect& Cull, FSlateWindowElementList& Out,
                                     int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const int32 L = Super::NativePaint(Args, G, Cull, Out, Layer, Style, bParentEnabled);
	const FVector2D Sz = G.GetLocalSize();
	const float A = FMath::Clamp(ShowT / 0.6f, 0.f, 1.f);
	// ロゴ下の細い下線（機体選択で確立した「巨大な見出し + 細い下線」）
	TArray<FVector2D> Ln = {FVector2D(Sz.X * 0.30f - 230.f, Sz.Y * 0.40f + 46.f),
	                        FVector2D(Sz.X * 0.30f + 230.f, Sz.Y * 0.40f + 46.f)};
	FSlateDrawElement::MakeLines(Out, L + 1, G.ToPaintGeometry(), Ln, ESlateDrawEffect::None,
	                             kCyan.CopyWithNewOpacity(0.75f * A), true, 1.6f);
	return L + 2;
}

// ================================================================ §3b MODE_SELECT
void UXGearModeSelectScreen::BuildScreen()
{
	UTextBlock* H = MkText(TEXT("H"), 30, kText);
	H->SetText(FText::FromString(TEXT("SELECT MODE")));
	PlaceAt(H, FVector2D(0.5f, 0.14f), FVector2D(0, 0), FVector2D(700, 44), FVector2D(0.5f, 0.f));

	const TArray<FXGearModeDef>& M = AXGearShell::Modes();
	const int32 N = FMath::Min(M.Num(), 3);
	for (int32 i = 0; i < N; ++i)
	{
		const float X = (float(i) - (float(N) - 1.f) * 0.5f) * 350.f;
		UButton* B = MkButton(*FString::Printf(TEXT("Card%d"), i),
		                      M[i].bAvailable ? M[i].Name : TEXT("COMING SOON"), i, 20);
		if (!M[i].bAvailable)
		{
			B->SetBackgroundColor(FLinearColor(0.05f, 0.06f, 0.09f, 0.55f));
			if (ButtonTexts.IsValidIndex(i) && ButtonTexts[i])
			{
				ButtonTexts[i]->SetColorAndOpacity(FSlateColor(kDim.CopyWithNewOpacity(0.55f)));
			}
		}
		PlaceAt(B, FVector2D(0.5f, 0.32f), FVector2D(X, 0), FVector2D(320, 200),
		        FVector2D(0.5f, 0.f));

		UTextBlock* Bl = MkText(*FString::Printf(TEXT("Blurb%d"), i), 11, kDim);
		Bl->SetText(FText::FromString(FString::Printf(TEXT("%s\n%s   %s"),
		                                              M[i].Blurb, M[i].Players, M[i].Duration)));
		Bl->SetJustification(ETextJustify::Center);
		PlaceAt(Bl, FVector2D(0.5f, 0.32f), FVector2D(X, 150), FVector2D(320, 60),
		        FVector2D(0.5f, 0.f));
		CardBlurbs.Add(Bl);
	}
	UTextBlock* Hint = MkText(TEXT("Hint"), 11, kDim.CopyWithNewOpacity(0.7f));
	Hint->SetText(FText::FromString(TEXT("Esc = 戻る")));
	PlaceAt(Hint, FVector2D(0.5f, 0.80f), FVector2D(0, 0), FVector2D(400, 22), FVector2D(0.5f, 0.f));
}

void UXGearModeSelectScreen::OnButton(int32 Idx)
{
	if (AXGearShell* S = Shell.Get()) { S->RequestMode(Idx); }
}

// ================================================================ §3c LOBBY
void UXGearLobbyScreen::BuildScreen()
{
	Status = MkText(TEXT("Status"), 28, kText);
	Status->SetText(FText::FromString(TEXT("SEARCHING...")));
	Status->SetJustification(ETextJustify::Center);
	PlaceAt(Status, FVector2D(0.5f, 0.13f), FVector2D(0, 0), FVector2D(800, 40), FVector2D(0.5f, 0.f));

	// 7 席（docs/53 §3c: アイコン / 名前 / 状態）
	for (int32 i = 0; i < 7; ++i)
	{
		UBorder* Bd = WidgetTree->ConstructWidget<UBorder>(
			UBorder::StaticClass(), *FString::Printf(TEXT("Seat%d"), i));
		Bd->SetBrushColor(FLinearColor(0.06f, 0.09f, 0.14f, 0.55f));
		Bd->SetVisibility(ESlateVisibility::HitTestInvisible);
		PlaceAt(Bd, FVector2D(0.5f, 0.28f), FVector2D(0, float(i) * 52.f), FVector2D(520, 44),
		        FVector2D(0.5f, 0.f));
		Seats.Add(Bd);

		UTextBlock* T = MkText(*FString::Printf(TEXT("SeatT%d"), i), 15, kDim);
		T->SetText(FText::FromString(TEXT("—")));
		PlaceAt(T, FVector2D(0.5f, 0.28f), FVector2D(-238, float(i) * 52.f + 12.f),
		        FVector2D(500, 24), FVector2D(0.f, 0.f));
		SeatTexts.Add(T);
	}

	UButton* B = MkButton(TEXT("Cancel"), TEXT("CANCEL"), 0, 15);
	PlaceAt(B, FVector2D(0.5f, 0.86f), FVector2D(0, 0), FVector2D(200, 40), FVector2D(0.5f, 0.f));
}

void UXGearLobbyScreen::OnButton(int32 Idx)
{
	if (AXGearShell* S = Shell.Get()) { S->RequestBack(); }
}

void UXGearLobbyScreen::NativeTick(const FGeometry& G, float Dt)
{
	Super::NativeTick(G, Dt);
	// 🔴 ロスターは **IXGearSession 経由でしか**取らない（docs/53 §3c 実装上の要点）。
	//    bot 名簿を返すか実プレイヤーを返すかは実装差だけ = 画面側は変更不要。
	const TArray<FXGearRosterEntry>& R = XGearSession().GetRoster();
	const int32 Want = XGearSession().DesiredPlayers();
	for (int32 i = 0; i < SeatTexts.Num(); ++i)
	{
		if (!SeatTexts[i]) { continue; }
		if (R.IsValidIndex(i))
		{
			const FXGearRosterEntry& E = R[i];
			SeatTexts[i]->SetText(FText::FromString(
				FString::Printf(TEXT("[%s]  %s%s        %s"),
				                *E.AvatarId.Left(1), *E.Name,
				                E.bLocal ? TEXT("  (YOU)") : TEXT(""),
				                E.bReady ? TEXT("READY") : TEXT("..."))));
			// 自分の枠は強調（docs/53 §3c）
			SeatTexts[i]->SetColorAndOpacity(FSlateColor(E.bLocal ? kCyan : kText));
			if (Seats.IsValidIndex(i) && Seats[i])
			{
				Seats[i]->SetBrushColor(E.bLocal ? FLinearColor(0.08f, 0.16f, 0.24f, 0.80f)
				                                 : FLinearColor(0.06f, 0.09f, 0.14f, 0.62f));
			}
		}
		else
		{
			SeatTexts[i]->SetText(FText::FromString(TEXT("—")));
			SeatTexts[i]->SetColorAndOpacity(FSlateColor(kDim.CopyWithNewOpacity(0.45f)));
		}
	}
	if (Status)
	{
		if (Countdown >= 0.f)
		{
			Status->SetText(FText::FromString(
				FString::Printf(TEXT("MATCH FOUND    %d"), FMath::Max(1, FMath::CeilToInt(Countdown)))));
			Status->SetColorAndOpacity(FSlateColor(kCyan));
		}
		else
		{
			Status->SetText(FText::FromString(
				FString::Printf(TEXT("SEARCHING...    %d / %d"), R.Num(), Want)));
			Status->SetColorAndOpacity(FSlateColor(kText));
		}
	}
}

// ================================================================ §3e RESULT
void UXGearResultScreen::BuildScreen()
{
	UTextBlock* H = MkText(TEXT("H"), 34, kText);
	H->SetText(FText::FromString(TEXT("RESULT")));
	PlaceAt(H, FVector2D(0.5f, 0.10f), FVector2D(0, 0), FVector2D(600, 46), FVector2D(0.5f, 0.f));

	for (int32 i = 0; i < 7; ++i)
	{
		UTextBlock* T = MkText(*FString::Printf(TEXT("Row%d"), i), 15, kDim);
		PlaceAt(T, FVector2D(0.5f, 0.24f), FVector2D(-230, float(i) * 34.f), FVector2D(560, 26));
		Rows.Add(T);
	}
	Stats = MkText(TEXT("Stats"), 13, kDim);
	Stats->SetJustification(ETextJustify::Center);
	PlaceAt(Stats, FVector2D(0.5f, 0.62f), FVector2D(0, 0), FVector2D(700, 60), FVector2D(0.5f, 0.f));

	// 🔴 docs/53 §3e:「もう一度」を**大きく**置く（V-1 の b を導線で支える）
	UButton* Again = MkButton(TEXT("Again"), TEXT("もう一度"), 0, 24);
	PlaceAt(Again, FVector2D(0.5f, 0.78f), FVector2D(0, 0), FVector2D(360, 62), FVector2D(0.5f, 0.f));
	UButton* ToTitle = MkButton(TEXT("ToTitle"), TEXT("タイトルへ"), 1, 14);
	PlaceAt(ToTitle, FVector2D(0.5f, 0.78f), FVector2D(0, 72), FVector2D(200, 34),
	        FVector2D(0.5f, 0.f));
}

void UXGearResultScreen::OnButton(int32 Idx)
{
	AXGearShell* S = Shell.Get();
	if (!S) { return; }
	if (Idx == 0) { S->RequestRematch(); } else { S->RequestToTitle(); }
}

void UXGearResultScreen::NativeTick(const FGeometry& G, float Dt)
{
	Super::NativeTick(G, Dt);
	if (bFilled)
	{
		return;
	}
	bFilled = true;
	// 順位表（スコア順）+ 自分の行を強調。試合側の値は**読むだけ**（§0a）。
	AXGearF1GameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<AXGearF1GameMode>() : nullptr;
	TArray<AXGearPawn*> Ps;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It) { Ps.Add(*It); }
	Ps.Sort([](const AXGearPawn& A, const AXGearPawn& B) { return A.Score > B.Score; });
	// 🔴 名前は **LOBBY と同じロスター**（IXGearSession）から採る。
	//   ここで `P->GetName()`（XGearPawn_3 のような内部名）を出すと、
	//   「さっきまで VESPER と戦っていたのに結果は XGearPawn_3」になって世界が切れる。
	//   ロスターは抽象層の向こうなので、実プレイヤーに変わっても同じコードで通る。
	const TArray<FXGearRosterEntry>& Roster = XGearSession().GetRoster();
	int32 BotSeat = 0;
	int32 MyRank = 0;
	for (int32 i = 0; i < Rows.Num(); ++i)
	{
		if (!Rows[i]) { continue; }
		if (Ps.IsValidIndex(i))
		{
			AXGearPawn* P = Ps[i];
			const bool bMine = P->IsPlayerControlled();
			FString Nm;
			if (bMine)
			{
				MyRank = i + 1;
				Nm = TEXT("YOU");
			}
			else
			{
				// ロスターの非ローカル席を順に割り当てる（席順 = 名前の出所を 1 本にする）
				while (Roster.IsValidIndex(BotSeat) && Roster[BotSeat].bLocal) { ++BotSeat; }
				Nm = Roster.IsValidIndex(BotSeat) ? Roster[BotSeat].Name : FString(TEXT("RIVAL"));
				++BotSeat;
			}
			Rows[i]->SetText(FText::FromString(FString::Printf(
				TEXT("%d.   %-16s   %6.0f"), i + 1, *Nm, P->Score)));
			Rows[i]->SetColorAndOpacity(FSlateColor(bMine ? kCyan : kDim));
		}
		else
		{
			Rows[i]->SetText(FText::GetEmpty());
		}
	}
	if (Stats)
	{
		// 🔴 出せるのは**セッション合計**であって「あなたの」ではない（捕獲は個人別に
		//   集計されていない）。そこを曖昧にすると嘘の数字になるので、**見出しで明示**する。
		//   個人別の帰属は v55 の課題（REPORT の [F] に起票）。
		const int32 Cap = XGearNet::Stats().Captures;
		const int32 Stl = GM ? GM->V46Steals : 0;
		const float MyScore = Ps.IsValidIndex(MyRank - 1) ? Ps[MyRank - 1]->Score : 0.f;
		Stats->SetText(FText::FromString(
			FString::Printf(TEXT("この試合の合計    捕獲 %d      奪取 %d"), Cap, Stl)
			+ TEXT("\n")
			+ FString::Printf(TEXT("あなたのスコア    %.0f      順位 %d / %d"),
			                  MyScore, MyRank, Ps.Num())));
	}
	// 🔴 §2a のフックをここで呼ぶ（docs/53 §3e 末尾）。現在は no-op だが**呼ぶ場所は本番と同じ**。
	XGearPlatform().UnlockAchievement(XGearAch::FirstMatch);
	XGearPlatform().SubmitStat(XGearStat::Matches, 1.f);
	if (MyRank > 0)
	{
		XGearPlatform().SubmitStat(XGearStat::BestRank, float(MyRank));
		if (MyRank == 1) { XGearPlatform().UnlockAchievement(XGearAch::ComebackWin); }
	}
}

// ================================================================ §3f SETTINGS（スタブ）
void UXGearSettingsScreen::BuildScreen()
{
	UTextBlock* H = MkText(TEXT("H"), 30, kText);
	H->SetText(FText::FromString(TEXT("SETTINGS")));
	PlaceAt(H, FVector2D(0.5f, 0.12f), FVector2D(0, 0), FVector2D(600, 42), FVector2D(0.5f, 0.f));

	Body = MkText(TEXT("Body"), 14, kDim);
	PlaceAt(Body, FVector2D(0.5f, 0.28f), FVector2D(-260, 0), FVector2D(620, 260));
	RefreshBody();

	UButton* V = MkButton(TEXT("Vol"), TEXT("音量 +"), 0, 15);
	PlaceAt(V, FVector2D(0.5f, 0.62f), FVector2D(-170, 0), FVector2D(150, 38), FVector2D(0.f, 0.f));
	UButton* Q = MkButton(TEXT("Qual"), TEXT("画質 切替"), 1, 15);
	PlaceAt(Q, FVector2D(0.5f, 0.62f), FVector2D(0, 0), FVector2D(150, 38), FVector2D(0.f, 0.f));
	UButton* B = MkButton(TEXT("Back"), TEXT("戻る"), 2, 15);
	PlaceAt(B, FVector2D(0.5f, 0.62f), FVector2D(170, 0), FVector2D(150, 38), FVector2D(0.f, 0.f));
}

void UXGearSettingsScreen::RefreshBody()
{
	if (!Body) { return; }
	const FXGearSettings& S = XGearSettings();
	static const TCHAR* Q[3] = {TEXT("軽量"), TEXT("標準"), TEXT("高品質")};
	Body->SetText(FText::FromString(FString::Printf(
		TEXT("プレイヤー名      %s\n")
		TEXT("音量              %.0f %%\n")
		TEXT("画質              %s\n")
		TEXT("ウィンドウ        %s（Steam オーバーレイ互換）\n\n")
		TEXT("キー（表示のみ）  WASD 移動 / 左 ショット / 右 ネット / E シールド / G アイテム\n")
		TEXT("                  Shift ブースト / Space ダッシュ / V ブレード / R ロック\n\n")
		TEXT("保存先            %s"),
		*S.PlayerName, S.MasterVolume * 100.f,
		Q[FMath::Clamp(S.QualityPreset, 0, 2)],
		S.bBorderless ? TEXT("ボーダーレス") : TEXT("排他フルスクリーン"),
		*XGearSettingsStore().DescribeLocation())));
}

void UXGearSettingsScreen::OnButton(int32 Idx)
{
	FXGearSettings& S = XGearSettings();
	if (Idx == 0)
	{
		S.MasterVolume = FMath::Fmod(S.MasterVolume + 0.1f, 1.05f);
		RefreshBody();
	}
	else if (Idx == 1)
	{
		S.QualityPreset = (S.QualityPreset + 1) % 3;
		RefreshBody();
	}
	else if (AXGearShell* Sh = Shell.Get())
	{
		Sh->RequestBack();
	}
}
