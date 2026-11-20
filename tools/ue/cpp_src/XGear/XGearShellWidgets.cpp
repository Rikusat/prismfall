#include "XGearShellWidgets.h"
#include "XGearGTProbe.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Misc/PackageName.h"   // v196 §2: マップの実在（[未配置] 表示）

extern const TCHAR* XGearKsTierName(int32 K);
extern const TCHAR* XGearKsTierDesc(int32 K);
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "EngineUtils.h"   // TActorIterator（RESULT の順位表）
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "XGearF1GameMode.h"
#include "XGearPawn.h"
#include "XGearPlatform.h"
#include "XGearCCCfg.h"   // 🔴 段 6: 設定の画面の CC の行とボタン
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
// v93: 見出し/強調（承認済みの見え = 金〜琥珀。紫〜桃・シアンと衝突しない）
static const FLinearColor kAccent(1.00f, 0.84f, 0.47f);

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

// 🔴 v93 / docs/64 §5: 画面比で置く（アンカー min/max・オフセット 0）。
void UXGearShellScreen::PlaceFrac(UWidget* W, FVector2D AMin, FVector2D AMax)
{
	if (!W) { return; }
	if (UCanvasPanelSlot* S = Cast<UCanvasPanelSlot>(W->Slot))
	{
		S->SetAnchors(FAnchors(AMin.X, AMin.Y, AMax.X, AMax.Y));
		S->SetOffsets(FMargin(0.f, 0.f, 0.f, 0.f));
		S->SetAlignment(FVector2D(0.f, 0.f));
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
	// 🔴 配線は必ずここを通る（中継 Fire → RelayClick → HandleButton → フォーカス返還 → OnButton）。
	//   v196 / C-67 根治: ボタンごとに中継を 1 つ作る = 配線できる個数に上限が無い
	//   （v181 までは index 5 以上が全部 OnBtn5 に落ちた = 7 個目から黙ってクリックが混ざった）。
	UXGearBtnRelay* Rl = NewObject<UXGearBtnRelay>(this);
	Rl->Idx = Idx;
	Rl->Owner = this;
	Relays.Add(Rl);
	B->OnClicked.AddDynamic(Rl, &UXGearBtnRelay::Fire);
	return B;
}

void UXGearBtnRelay::Fire()
{
	if (UXGearShellScreen* S = Owner.Get()) { S->RelayClick(Idx); }
}

void UXGearShellScreen::RelayClick(int32 Idx)
{
	HandleButton(Idx);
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
	XGEAR_GT_SCOPE("ShellScreen.NativeTick");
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

	// 🔴 v123: **件数を決め打ちしない**（docs/65 §1.2 / v111 の `Min(7,...)` と同じ型）。
	//   PRACTICE を足すので 3 → 4 だが、配列長から回して次に足すときも直さなくて済む形にする。
	//   🔴 v181 / docs/68 §0b.1: **INSPECT をタイトルから直接**。
	//   🔴 基底 `MkButton` が別々に配線できるのは **6 個まで**（index 5 以上は全部 OnBtn5）。
	//      ここは 5 個なので収まっているが、**7 個目を足すと黙ってクリックが混ざる**。
	//      足すときは基底の配線を先に増やすこと（v181 で名指しした既知の限界）。
	static const TCHAR* Labels[] = {TEXT("START"), TEXT("PRACTICE"), TEXT("INSPECT"),
	                                TEXT("SETTINGS"), TEXT("QUIT")};
	const int32 NBtn = (int32)UE_ARRAY_COUNT(Labels);
	for (int32 i = 0; i < NBtn; ++i)
	{
		UButton* B = MkButton(*FString::Printf(TEXT("TBtn%d"), i), Labels[i], i, 22);
		PlaceAt(B, FVector2D(0.30f, 0.62f), FVector2D(0, float(i) * 62.f), FVector2D(300, 50),
		        FVector2D(0.5f, 0.f));
	}
	UE_LOG(LogTemp, Warning, TEXT("[SHELL] TITLE ボタン **%d 個**（配列長から生成）"), NBtn);

	Ver = MkText(TEXT("Ver"), 10, kDim.CopyWithNewOpacity(0.7f));
	Ver->SetText(FText::FromString(FString::Printf(TEXT("%s"), BuildTag)));
	PlaceAt(Ver, FVector2D(0.02f, 0.97f), FVector2D(0, 0), FVector2D(1100, 20), FVector2D(0.f, 1.f));
}

void UXGearTitleScreen::OnButton(int32 Idx)
{
	AXGearShell* S = Shell.Get();
	if (!S) { return; }
	// 🔴 v123: 上の Labels[] と**同じ並び**で分岐する（添字を合わせる = docs/56 §3-Q の操作段）
	if (Idx == 0)      { S->RequestStart(); }
	else if (Idx == 1) { S->RequestPractice(); }
	else if (Idx == 2) { S->RequestInspect(); }    // 🔴 v181 / docs/68 §0b.1
	else if (Idx == 3) { S->RequestSettings(); }
	else               { S->RequestQuit(); }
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

	// 🔴 v93 / docs/64 §5「選択」: **将来の追加枠**を 1 つ出しておく（docs/64 §5.2）。
	//   「ここに増える」が読めること自体が情報設計（空白は増える余地を語らない）。
	{
		const float X = (float(N) - (float(N) - 1.f) * 0.5f) * 350.f;
		UTextBlock* F = MkText(TEXT("FutureSlot"), 14, kDim);
		F->SetText(FText::FromString(TEXT("＋\n（今後のモード）")));
		F->SetJustification(ETextJustify::Center);
		PlaceAt(F, FVector2D(0.5f, 0.32f), FVector2D(X, 80), FVector2D(320, 60), FVector2D(0.5f, 0.f));
	}

	// 🔴 docs/64 §5.3: どの画面でも「次にすること」が **1 つだけ**強調されていること。
	{
		UTextBlock* NA = MkText(TEXT("ModeNext"), 20, kAccent);
		NA->SetText(FText::FromString(TEXT("▶  モードを選んでください")));
		NA->SetJustification(ETextJustify::Center);
		PlaceAt(NA, FVector2D(0.5f, 0.74f), FVector2D(0, 0), FVector2D(900, 30), FVector2D(0.5f, 0.f));
	}
}

void UXGearModeSelectScreen::OnButton(int32 Idx)
{
	if (AXGearShell* S = Shell.Get()) { S->RequestMode(Idx); }
}

// ================================================================ §3c LOBBY
void UXGearLobbyScreen::BuildScreen()
{
	// 🔴 v93 / docs/64 §5「集合」: 自機と装備 / 待機部屋 / フレンド の三区画。
	//   🔴 既存シェルの**状態と遷移は変えていない**（docs/53・54 の構造を壊さない）。
	//   拡張したのはこの画面の中身だけ。
	//   寸法は **PlaceFrac（画面比）**で割り付ける（v89 以降の UI 規約）。
	//   重なりは**区画の比を先に決めて逆算**している（v92 で 5 件出した反省）:
	//     見出し 0.10〜0.16 / 本体 0.20〜0.78 / 次の一手 0.82〜0.90
	//     左 0.05〜0.32 ／ 中央 0.355〜0.645 ／ 右 0.68〜0.95（横の隙間 3.5%）
	Status = MkText(TEXT("Status"), 28, kText);
	Status->SetText(FText::FromString(TEXT("SEARCHING...")));
	Status->SetJustification(ETextJustify::Center);
	PlaceAt(Status, FVector2D(0.5f, 0.10f), FVector2D(0, 0), FVector2D(800, 40), FVector2D(0.5f, 0.f));
	PlaceFrac(Status, FVector2D(0.30f, 0.100f), FVector2D(0.70f, 0.155f));

	auto Head = [&](const TCHAR* Nm, const TCHAR* S, float X0, float X1)
	{
		UTextBlock* T = MkText(Nm, 15, kAccent);
		T->SetText(FText::FromString(S));
		PlaceAt(T, FVector2D(X0, 0.20f), FVector2D(0, 0), FVector2D(300, 22), FVector2D(0.f, 0.f));
		PlaceFrac(T, FVector2D(X0, 0.200f), FVector2D(X1, 0.235f));
	};

	// ── 左: 自分の機体と装備（🔴 ストアと同じ情報源を読む = 二重定義にしない）──
	Head(TEXT("HGear"), TEXT("YOUR GEAR"), 0.05f, 0.32f);
	MyGear = MkText(TEXT("MyGear"), 20, kText);
	PlaceAt(MyGear, FVector2D(0.05f, 0.25f), FVector2D(0, 0), FVector2D(320, 28), FVector2D(0.f, 0.f));
	PlaceFrac(MyGear, FVector2D(0.05f, 0.250f), FVector2D(0.32f, 0.295f));
	MyAxes = MkText(TEXT("MyAxes"), 13, kDim);
	PlaceAt(MyAxes, FVector2D(0.05f, 0.30f), FVector2D(0, 0), FVector2D(320, 24), FVector2D(0.f, 0.f));
	PlaceFrac(MyAxes, FVector2D(0.05f, 0.300f), FVector2D(0.32f, 0.340f));
	MyKs = MkText(TEXT("MyKs"), 13, kDim);
	PlaceAt(MyKs, FVector2D(0.05f, 0.35f), FVector2D(0, 0), FVector2D(320, 48), FVector2D(0.f, 0.f));
	PlaceFrac(MyKs, FVector2D(0.05f, 0.350f), FVector2D(0.32f, 0.430f));

	// ── 中央: 待機部屋（7 席 = 既存のロスター。docs/53 §3c の作法のまま）──
	Head(TEXT("HRoom"), TEXT("ROOM"), 0.355f, 0.645f);
	for (int32 i = 0; i < 7; ++i)
	{
		const float Y0 = 0.250f + 0.062f * float(i);
		UBorder* Bd = WidgetTree->ConstructWidget<UBorder>(
			UBorder::StaticClass(), *FString::Printf(TEXT("Seat%d"), i));
		Bd->SetBrushColor(FLinearColor(0.06f, 0.09f, 0.14f, 0.55f));
		Bd->SetVisibility(ESlateVisibility::HitTestInvisible);
		PlaceAt(Bd, FVector2D(0.5f, Y0), FVector2D(0, 0), FVector2D(460, 40), FVector2D(0.5f, 0.f));
		PlaceFrac(Bd, FVector2D(0.355f, Y0), FVector2D(0.645f, Y0 + 0.052f));
		Seats.Add(Bd);

		UTextBlock* T = MkText(*FString::Printf(TEXT("SeatT%d"), i), 15, kDim);
		T->SetText(FText::FromString(TEXT("—")));
		PlaceAt(T, FVector2D(0.5f, Y0), FVector2D(0, 10), FVector2D(440, 24), FVector2D(0.5f, 0.f));
		PlaceFrac(T, FVector2D(0.370f, Y0 + 0.010f), FVector2D(0.640f, Y0 + 0.050f));
		SeatTexts.Add(T);
	}

	// ── 右: フレンド（🔴 通信機能が無いので**枠と表示のみ**。実データは後続）──
	Head(TEXT("HFriend"), TEXT("FRIENDS"), 0.68f, 0.95f);
	static const TCHAR* FriendRows[8] = {
		TEXT("オンライン"), TEXT("   —  （未接続）"),
		TEXT("他ゲーム中"), TEXT("   —  （未接続）"),
		TEXT("オフライン"), TEXT("   —  （未接続）"),
		TEXT(""), TEXT("※ 通信は未実装。枠のみ（docs/53 §2 の抽象層に後日つなぐ）") };
	for (int32 i = 0; i < 8; ++i)
	{
		const float Y0 = 0.250f + 0.046f * float(i);
		UTextBlock* T = MkText(*FString::Printf(TEXT("Fr%d"), i), (i % 2 == 0) ? 14 : 13,
		                       (i % 2 == 0) ? kAccent : kDim);
		T->SetText(FText::FromString(FriendRows[i]));
		PlaceAt(T, FVector2D(0.68f, Y0), FVector2D(0, 0), FVector2D(320, 22), FVector2D(0.f, 0.f));
		PlaceFrac(T, FVector2D(0.68f, Y0), FVector2D(0.95f, Y0 + 0.040f));
		FriendTexts.Add(T);
	}

	// ── 🔴 次にすること（1 つだけ強調 / docs/64 §5.3）──
	NextAction = MkText(TEXT("NextAction"), 22, kAccent);
	NextAction->SetJustification(ETextJustify::Center);
	PlaceAt(NextAction, FVector2D(0.5f, 0.82f), FVector2D(0, 0), FVector2D(900, 34), FVector2D(0.5f, 0.f));
	PlaceFrac(NextAction, FVector2D(0.22f, 0.820f), FVector2D(0.78f, 0.870f));

	UButton* B = MkButton(TEXT("Cancel"), TEXT("CANCEL"), 0, 15);
	PlaceAt(B, FVector2D(0.5f, 0.90f), FVector2D(0, 0), FVector2D(200, 36), FVector2D(0.5f, 0.f));
	PlaceFrac(B, FVector2D(0.44f, 0.900f), FVector2D(0.56f, 0.950f));
}

void UXGearLobbyScreen::OnButton(int32 Idx)
{
	if (AXGearShell* S = Shell.Get()) { S->RequestBack(); }
}

void UXGearLobbyScreen::NativeTick(const FGeometry& G, float Dt)
{
	XGEAR_GT_SCOPE("LobbyScreen.NativeTick");
	Super::NativeTick(G, Dt);
	// 🔴 ロスターは **IXGearSession 経由でしか**取らない（docs/53 §3c 実装上の要点）。
	//    bot 名簿を返すか実プレイヤーを返すかは実装差だけ = 画面側は変更不要。
	const TArray<FXGearRosterEntry>& R = XGearSession().GetRoster();
	const int32 Want = XGearSession().DesiredPlayers();

	// 🔴 v93 / docs/64 §5.2: 自分の機体と装備は **ストアと同じ情報源を読む**（二重定義にしない）。
	//   機体 = `XGearProfiles`（ストアの右列と同一）/ 装備 = pawn の KsTierSel（中央 EQUIPPED と同一）。
	//   ここで独自の名簿や既定値を持つと、片方を直したときに必ず食い違う（v91 の矩形と同じ原則）。
	int32 ProfIdx = 0;
	bool bHasPawn = false;
	if (AXGearPawn* MyP = XGearLocalViewPawn(GetWorld()))
	{
		bHasPawn = true;
		ProfIdx = FMath::Clamp(MyP->PendingProfileIdx, 0, FMath::Max(0, XGearProfiles::Num() - 1));
		if (MyKs)
		{
			const int32 Sel = FMath::Clamp(MyP->KsTierSel, 0, V77::TierN - 1);
			MyKs->SetText(FText::FromString(FString::Printf(
				TEXT("KILLSTREAK  %s  （%.0f pt）\n%s"),
				XGearKsTierName(MyP->KsTierKind[Sel]), MyP->KsTierCostEff(Sel),
				XGearKsTierDesc(MyP->KsTierKind[Sel]))));
		}
	}
	else if (MyKs)
	{
		MyKs->SetText(FText::FromString(TEXT("KILLSTREAK  —  （試合に入ると決まります）")));
	}
	if (XGearProfiles::Num() > 0)
	{
		const XGearProfiles::FProfile& Pr = XGearProfiles::Get(ProfIdx);
		if (MyGear) { MyGear->SetText(FText::FromString(Pr.Name)); }
		if (MyAxes)
		{
			MyAxes->SetText(FText::FromString(FString::Printf(
				TEXT("速 %d   網 %d   射 %d   （合計 %d）\n%s"),
				Pr.Speed, Pr.Net, Pr.Shot, Pr.Speed + Pr.Net + Pr.Shot, *Pr.Desc)));
		}
	}

	// 🔴 docs/64 §5.3: 「次にすること」は **1 つだけ**強調する。
	//   未設定・未解放があればそれを優先して出す（視線の通り道に置く）。
	if (NextAction)
	{
		FString Msg;
		if (!bHasPawn)                      { Msg = TEXT("▶  席が揃うのを待っています"); }
		else if (Countdown >= 0.f)          { Msg = FString::Printf(TEXT("▶  まもなく出撃（%.0f）"), FMath::Max(0.f, Countdown)); }
		else if (R.Num() < Want)            { Msg = FString::Printf(TEXT("▶  席が揃うのを待っています（%d / %d）"), R.Num(), Want); }
		else                                { Msg = TEXT("▶  出撃します"); }
		NextAction->SetText(FText::FromString(Msg));
	}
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
	XGEAR_GT_SCOPE("ResultScreen.NativeTick");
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
	PlaceAt(Body, FVector2D(0.5f, 0.20f), FVector2D(-260, 0), FVector2D(620, 300));   // 🔴 段 6: 行が増えた（CC の 5 行）
	RefreshBody();

	// 🔴 段 6（CORE CONQUEST・docs/89 §8）: 感度・自由アングル・音量 2 つを足す。番号 0〜2 は前のまま（作る順 = 番号の順 = RigClick の添字）。
	//   並び・大きさ・色は段 6 の残り（見た目の判断は後）
	struct FSB { const TCHAR* Name; const TCHAR* Label; float Row; float Col; };
	static const FSB Bs[] = {
		{TEXT("Vol"), TEXT("全体 +"), 0, 0}, {TEXT("Qual"), TEXT("画質 切替"), 0, 3}, {TEXT("Back"), TEXT("戻る"), 2, 3},
		{TEXT("Sfx"), TEXT("効果 +"), 0, 1}, {TEXT("Cue"), TEXT("知らせ +"), 0, 2},
		{TEXT("AimDn"), TEXT("照準の感度 −"), 1, 0}, {TEXT("AimUp"), TEXT("照準の感度 +"), 1, 1},
		{TEXT("FlDn"), TEXT("自由の感度 −"), 1, 2}, {TEXT("FlUp"), TEXT("自由の感度 +"), 1, 3},
		{TEXT("FlTog"), TEXT("自由 押す/切替"), 2, 0}, {TEXT("FlRet"), TEXT("離したとき"), 2, 1},
	};
	for (int32 i = 0; i < int32(UE_ARRAY_COUNT(Bs)); ++i)
	{
		UButton* Bt = MkButton(Bs[i].Name, Bs[i].Label, i, 15);
		PlaceAt(Bt, FVector2D(0.5f, 0.62f + 0.06f * Bs[i].Row), FVector2D(-320.f + 160.f * Bs[i].Col, 0), FVector2D(150, 38), FVector2D(0.f, 0.f));
	}
}

void UXGearSettingsScreen::RefreshBody()
{
	if (!Body) { return; }
	const FXGearSettings& S = XGearSettings();
	static const TCHAR* Q[3] = {TEXT("軽量"), TEXT("標準"), TEXT("高品質")};
	Body->SetText(FText::FromString(FString::Printf(
		TEXT("プレイヤー名      %s\n")
		TEXT("音量（全体）      %.0f %%\n")
		TEXT("画質              %s\n")
		TEXT("ウィンドウ        %s（Steam オーバーレイ互換）\n\n%s\n\n")
		TEXT("キー（表示のみ）  WASD 移動 / 左 ショット / 右 ネット / E シールド / G アイテム\n")
		TEXT("                  Shift ブースト / Space ダッシュ / V ブレード / R ロック\n\n")
		TEXT("保存先            %s"),
		*S.PlayerName, S.MasterVolume * 100.f,
		Q[FMath::Clamp(S.QualityPreset, 0, 2)],
		S.bBorderless ? TEXT("ボーダーレス") : TEXT("排他フルスクリーン"),
		*XGearCCCfg::SettingsLines(),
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
	else if (Idx >= 3 && Idx <= 10)
	{
		// 🔴 段 6: 3 効果+ / 4 知らせ+ / 5 照準− / 6 照準+ / 7 自由− / 8 自由+ / 9 方式 / 10 戻り方
		static const int32 Map[8] = { 6, 7, 0, 1, 2, 3, 4, 5 };
		XGearCCCfg::SettingsButton(Map[Idx - 3]);
		RefreshBody();
	}
	else if (AXGearShell* Sh = Shell.Get())
	{
		Sh->RequestBack();
	}
}

// ================================================================ v196 §2 STAGE_SELECT（門）
void UXGearStageSelectScreen::BuildScreen()
{
	UTextBlock* H = MkText(TEXT("H"), 30, kText);
	H->SetText(FText::FromString(TEXT("PRACTICE  —  STAGE")));
	H->SetJustification(ETextJustify::Center);
	PlaceAt(H, FVector2D(0.5f, 0.10f), FVector2D(0, 0), FVector2D(900, 44), FVector2D(0.5f, 0.f));
	UTextBlock* Sb = MkText(TEXT("Sb"), 13, kDim);
	Sb->SetText(FText::FromString(TEXT("過去ステージの呼び戻し — 選んだステージで確認部屋に入ります（制作インスピレーション用）")));
	Sb->SetJustification(ETextJustify::Center);
	PlaceAt(Sb, FVector2D(0.5f, 0.10f), FVector2D(0, 50), FVector2D(1000, 24), FVector2D(0.5f, 0.f));

	// 🔴 一覧は登録簿の実数から（件数をべた書きしない）。tool 種別は出さない（XGearStagesShown）。
	const TArray<FXGearStageRow> Rows = XGearStagesShown();
	const int32 N = Rows.Num();
	int32 NAll = 0, NTool = 0;
	for (const FXGearStageRow& Q : XGearStages()) { ++NAll; if (Q.Kind != TEXT("stage")) { ++NTool; } }
	if (N == 0)
	{
		UTextBlock* E = MkText(TEXT("Empty"), 18, FLinearColor(1.f, 0.47f, 0.47f));
		E->SetText(FText::FromString(TEXT("[!] 登録簿が空（data/stages.txt）= 入れるステージがありません")));
		E->SetJustification(ETextJustify::Center);
		PlaceAt(E, FVector2D(0.5f, 0.40f), FVector2D(0, 0), FVector2D(900, 30), FVector2D(0.5f, 0.f));
		UE_LOG(LogTemp, Error, TEXT("[STAGE-SELECT] 🔴 一覧 0 件（登録簿 %d / tool %d）= 無いものは無いと表示した"),
		       NAll, NTool);
	}
	// 🔴 格子は件数から導く: 1 列 8 行まで、超えたら列を右へ増やす（増加耐性 / 合成 N=16・32 で検査）。
	//   寸法は画面比（PlaceFrac）。固定 px を置かない（docs/64 §2）。
	const int32 RowsMax = 8;
	const int32 Cols = FMath::Max(1, FMath::DivideAndRoundUp(N, RowsMax));
	const int32 RowsN = FMath::Max(1, FMath::DivideAndRoundUp(N, Cols));
	const float X0 = 0.18f, X1 = 0.82f, Y0 = 0.22f, Y1 = 0.78f;
	const float CW = (X1 - X0) / float(Cols), CH = (Y1 - Y0) / float(RowsN);
	int32 NMissing = 0;
	for (int32 i = 0; i < N; ++i)
	{
		const int32 c = i / RowsN, r = i % RowsN;
		// 🔴 docs/68 §3.4: 無いものは無いと表示する（マップの実在を**ここで**確かめ、無ければ名指し）
		const bool bHave = FPackageName::DoesPackageExist(Rows[i].Path);
		if (!bHave) { ++NMissing; }
		FString Label = FString::Printf(TEXT("%d.  %s%s"), i + 1, *Rows[i].Name,
		                                bHave ? TEXT("") : TEXT("   [未配置: マップが無い]"));
		if (CH >= 0.10f && !Rows[i].Note.IsEmpty())
		{
			Label += FString::Printf(TEXT("\n%s"), *Rows[i].Note);   // 註（出典）はセルに余裕があるときだけ
		}
		UButton* B = MkButton(*FString::Printf(TEXT("Stage%d"), i), *Label, i, (CH >= 0.10f) ? 18 : 14);
		PlaceAt(B, FVector2D(X0 + float(c) * CW, Y0 + float(r) * CH), FVector2D(0, 0),
		        FVector2D(300, 40), FVector2D(0.f, 0.f));
		PlaceFrac(B, FVector2D(X0 + float(c) * CW + CW * 0.03f, Y0 + float(r) * CH + CH * 0.08f),
		          FVector2D(X0 + float(c + 1) * CW - CW * 0.03f, Y0 + float(r + 1) * CH - CH * 0.08f));
		if (!bHave)
		{
			B->SetBackgroundColor(FLinearColor(0.09f, 0.05f, 0.05f, 0.70f));
			if (ButtonTexts.IsValidIndex(i) && ButtonTexts[i])
			{
				ButtonTexts[i]->SetColorAndOpacity(FSlateColor(FLinearColor(1.f, 0.55f, 0.55f)));
			}
		}
	}
	// 🔴 docs/64 §5.3: 「次にすること」は 1 つだけ強調
	UTextBlock* NA = MkText(TEXT("StageNext"), 20, kAccent);
	NA->SetText(FText::FromString(TEXT("▶  ステージを選んでください")));
	NA->SetJustification(ETextJustify::Center);
	PlaceAt(NA, FVector2D(0.5f, 0.82f), FVector2D(0, 0), FVector2D(900, 30), FVector2D(0.5f, 0.f));
	UTextBlock* Hint = MkText(TEXT("Hint"), 11, kDim.CopyWithNewOpacity(0.7f));
	Hint->SetText(FText::FromString(TEXT("Esc = タイトルへ戻る   /   部屋の中からは Esc でこの画面へ戻ります")));
	Hint->SetJustification(ETextJustify::Center);
	PlaceAt(Hint, FVector2D(0.5f, 0.88f), FVector2D(0, 0), FVector2D(900, 22), FVector2D(0.5f, 0.f));
	UE_LOG(LogTemp, Warning,
	       TEXT("[STAGE-SELECT] 一覧 **%d 件**（登録簿 %d / tool %d は出さない / 合成N=%d）"
	            " ｜ 格子 %d列x%d行（画面比・固定 px なし）｜ 未配置 %d 件%s ｜ ボタン %d 個 = 一覧と同数 %s"),
	       N, NAll, NTool, FMath::Max(0, N - (NAll - NTool)), Cols, RowsN, NMissing,
	       NMissing ? TEXT("（[未配置] と表示）") : TEXT(""), ButtonCount(),
	       (ButtonCount() == N) ? TEXT("✅") : TEXT("🔴"));
}

void UXGearStageSelectScreen::OnButton(int32 Idx)
{
	if (AXGearShell* S = Shell.Get()) { S->RequestStage(Idx); }
}
