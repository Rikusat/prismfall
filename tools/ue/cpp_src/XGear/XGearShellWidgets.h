// XGearShellWidgets — v54 §3: シェルの各画面（正典 = docs/53 §3）
//
// 共通言語（既存の到達点を継承 / docs/53 §3 冒頭）:
//   暗い半透明・面取り枠・**結晶ファセットのブラケット**・**十二宮の装飾円**・シアン発光・
//   機体選択で確立したタイポ階層（巨大な見出し × 小さな肩書き）。
//   実装は **C++ 構築 UMG（.uasset なし）** = v42.1 の方式（XGearGearSelectWidget と同じ流儀）。
//
// 🔴 docs/13 §21「UI はフォーカスを返す」を**基底クラスで構造的に保証する**:
//   ボタンは必ず `BindButton()` 経由で配線し、クリックは基底の `HandleButton()` を通る。
//   `HandleButton()` が**先にフォーカスをビューポートへ返してから**派生の `OnButton()` を呼ぶ。
//   → 画面を何枚足しても「返し忘れ」が起きない（不具合54 の再来を作らない）。
//     v48.1 は PickThumb の末尾に 1 箇所書いたが、画面が 6 枚になると
//     「各画面で書く」規律は必ず破れる。**書き忘れられない場所に移す**のが正しい対処。
#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "XGearShellWidgets.generated.h"

class AXGearShell;
class UCanvasPanel;
class UButton;
class UTextBlock;
class UBorder;
class UImage;
class UXGearBtnRelay;   // v196 / C-67 根治: ボタンごとの中継（配線の上限なし）

// ---------------------------------------------------------------- 基底
UCLASS()
class UXGearShellScreen : public UUserWidget
{
	GENERATED_BODY()

public:
	// 🔴 v64a: ヘッダ内で `TWeakObjectPtr<AXGearShell> = 生ポインタ` を書いていたが、
	//   `AXGearShell` はここでは**前方宣言のみ**で不完全型だった。
	//   ユニティビルドの組分けに救われて通っていただけで、**潜在的な欠陥**である
	//   （v64a で XGearPhoenix.cpp を足して組分けが変わった瞬間にコンパイルが落ちた）。
	//   → 実装を .cpp へ出す（ヘッダは宣言だけにする）。
	void Attach(AXGearShell* InShell);
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull,
	                          FSlateWindowElementList& Out, int32 Layer,
	                          const FWidgetStyle& Style, bool bParentEnabled) const override;
	virtual void NativeTick(const FGeometry& G, float Dt) override;

	// リグ用: 実クリック経路（Slate フォーカス窃取込み）を再現する（docs/53 §4）
	void RigClick(int32 Idx);
	int32 ButtonCount() const { return Buttons.Num(); }
	// 🔴 v196 / C-67 根治: 中継オブジェクト（UXGearBtnRelay）からの入口。HandleButton へ渡すだけ。
	void RelayClick(int32 Idx);
	// 🔴 リグが押すべき「前進」ボタン。-1 = 押さない（画面が自分で進む）。
	//   LOBBY のボタン0 は CANCEL なので、押すと MODE_SELECT へ戻って**永久に往復する**
	//   （実測で踏んだ）。画面の意味はその画面が知っているので、ここで宣言させる。
	virtual int32 RigAdvanceButton() const { return 0; }

protected:
	virtual void BuildScreen() {}           // 派生がここで中身を組む
	virtual void OnButton(int32 Idx) {}     // 派生がここで反応する（フォーカスは基底が返し済み）
	virtual const TCHAR* ScreenName() const { return TEXT("SHELL"); }
	virtual bool WantZodiac() const { return true; }
	// 🔴 v56 §1b: **全面の下地（青幕）を出すか。**
	//   Ric「薄い青の幕は不要 → 削除」。タイトルは**世界を見せる画面**なので、
	//   世界の上に半透明の板を敷くと、そこで世界観の提示が死ぬ。
	//   メニュー系（文字を読ませる画面）では従来どおり敷く。
	virtual bool WantInk() const { return true; }
	virtual bool WantStreaks() const { return true; }

	UTextBlock* MkText(const TCHAR* Name, int32 Size, const FLinearColor& Col);
	UButton* MkButton(const TCHAR* Name, const TCHAR* Label, int32 Idx, int32 FontSize = 20);
	void PlaceAt(class UWidget* W, FVector2D Anchor, FVector2D Pos, FVector2D Size,
	             FVector2D Align = FVector2D(0.f, 0.f));
	// 🔴 v93 / docs/64 §5: **寸法を画面比で定義する**（PlaceAt は絶対 px なので併設）。
	//   アンカーの min/max を 0〜1 で与え、オフセットを 0 にする = どの解像度でも同じ割付。
	//   v89 以降の UI 規約（絶対 px にしない）をシェル側にも適用するための入口。
	void PlaceFrac(class UWidget* W, FVector2D AMin, FVector2D AMax);

	UPROPERTY() TObjectPtr<UCanvasPanel> Root = nullptr;
	UPROPERTY() TArray<TObjectPtr<UButton>> Buttons;
	UPROPERTY() TArray<TObjectPtr<UTextBlock>> ButtonTexts;
	// 🔴 v196 / C-67 根治: ボタン 1 個につき中継 1 個（UFUNCTION を持つ UObject）。
	//   v181 までは基底の UFUNCTION が OnBtn0〜5 の 6 本で、index 5 以上が全部 OnBtn5 に落ちた。
	//   ステージ選択は登録簿の件数（合成 N=16/32 で検査）なので、上限そのものを無くす。
	UPROPERTY() TArray<TObjectPtr<UXGearBtnRelay>> Relays;
	TWeakObjectPtr<AXGearShell> Shell;

	float ShowT = 0.f;     // 出現イージング（docs/53 §3a「静止した UI は安く見える」）
	float SpinT = 0.f;     // 十二宮の環の回転
	int32 HoverIdx = -1;

private:
	// 🔴 ここが唯一のクリック入口。フォーカス返還を**構造的に**保証する。
	//   v196: OnBtn0〜5（6 本の UFUNCTION）は撤去。配線は UXGearBtnRelay::Fire → RelayClick → ここ。
	void HandleButton(int32 Idx);
	bool bBuilt = false;
};

// ---------------------------------------------------------------- §3a TITLE
UCLASS()
class UXGearTitleScreen : public UXGearShellScreen
{
	GENERATED_BODY()
protected:
	virtual void BuildScreen() override;
	virtual void OnButton(int32 Idx) override;
	virtual const TCHAR* ScreenName() const override { return TEXT("TITLE"); }
	virtual bool WantInk() const override { return false; }   // v56 §1b: 青幕を敷かない
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull,
	                          FSlateWindowElementList& Out, int32 Layer,
	                          const FWidgetStyle& Style, bool bParentEnabled) const override;
private:
	UPROPERTY() TObjectPtr<UTextBlock> Logo = nullptr;
	UPROPERTY() TObjectPtr<UTextBlock> Sub = nullptr;
	UPROPERTY() TObjectPtr<UTextBlock> Ver = nullptr;
};

// ---------------------------------------------------------------- §3b MODE_SELECT
UCLASS()
class UXGearModeSelectScreen : public UXGearShellScreen
{
	GENERATED_BODY()
protected:
	virtual void BuildScreen() override;
	virtual void OnButton(int32 Idx) override;
	virtual const TCHAR* ScreenName() const override { return TEXT("MODE_SELECT"); }
private:
	UPROPERTY() TArray<TObjectPtr<UTextBlock>> CardBlurbs;
};

// ---------------------------------------------------------------- §3c LOBBY
UCLASS()
class UXGearLobbyScreen : public UXGearShellScreen
{
	GENERATED_BODY()
public:
	void SetCountdown(float Sec) { Countdown = Sec; }
protected:
	virtual void BuildScreen() override;
	virtual void OnButton(int32 Idx) override;
	virtual void NativeTick(const FGeometry& G, float Dt) override;
	virtual const TCHAR* ScreenName() const override { return TEXT("LOBBY"); }
	// LOBBY は着席が揃えば自動で進む。ボタン0 は CANCEL なのでリグは押さない。
	virtual int32 RigAdvanceButton() const override { return -1; }
private:
	UPROPERTY() TObjectPtr<UTextBlock> Status = nullptr;
	UPROPERTY() TArray<TObjectPtr<UBorder>> Seats;
	UPROPERTY() TArray<TObjectPtr<UTextBlock>> SeatTexts;
	// 🔴 v93 / docs/64 §5「集合」: 自機と装備 / 待機部屋 / フレンド の三区画
	UPROPERTY() TObjectPtr<UTextBlock> MyGear = nullptr;      // 自機（ストアと同じ情報源）
	UPROPERTY() TObjectPtr<UTextBlock> MyAxes = nullptr;      // 3 軸（速 / 網 / 射）
	UPROPERTY() TObjectPtr<UTextBlock> MyKs = nullptr;        // セット中のキルストリーク
	UPROPERTY() TObjectPtr<UTextBlock> NextAction = nullptr;  // 🔴 次にすること（1 つだけ）
	UPROPERTY() TArray<TObjectPtr<UTextBlock>> FriendTexts;   // フレンド（枠のみ・実データは後続）
	float Countdown = -1.f;
};

// ---------------------------------------------------------------- §3e RESULT
UCLASS()
class UXGearResultScreen : public UXGearShellScreen
{
	GENERATED_BODY()
protected:
	virtual void BuildScreen() override;
	virtual void OnButton(int32 Idx) override;
	virtual void NativeTick(const FGeometry& G, float Dt) override;
	virtual const TCHAR* ScreenName() const override { return TEXT("RESULT"); }
	virtual bool WantStreaks() const override { return false; }
private:
	UPROPERTY() TArray<TObjectPtr<UTextBlock>> Rows;
	UPROPERTY() TObjectPtr<UTextBlock> Stats = nullptr;
	bool bFilled = false;
};

// ---------------------------------------------------------------- §3f SETTINGS（スタブ）
UCLASS()
class UXGearSettingsScreen : public UXGearShellScreen
{
	GENERATED_BODY()
protected:
	virtual void BuildScreen() override;
	virtual void OnButton(int32 Idx) override;
	virtual const TCHAR* ScreenName() const override { return TEXT("SETTINGS"); }
	virtual bool WantStreaks() const override { return false; }
private:
	UPROPERTY() TObjectPtr<UTextBlock> Body = nullptr;
	void RefreshBody();
};

// ---------------------------------------------------------------- v196 / C-67 根治: ボタンの中継
// 🔴 UButton::OnClicked は動的デリゲート（UFUNCTION が要る）。画面に N 本の UFUNCTION を並べると
//   N が上限になる（C-67）。ボタンごとに中継オブジェクトを 1 つ作れば上限は消える。
UCLASS()
class UXGearBtnRelay : public UObject
{
	GENERATED_BODY()
public:
	int32 Idx = -1;
	TWeakObjectPtr<UXGearShellScreen> Owner;
	UFUNCTION() void Fire();
};

// ---------------------------------------------------------------- v196 §2 STAGE_SELECT（門）
// 🔴 Ric 裁定: タイトル → PRACTICE → **ステージ選択画面**（過去資産の一覧）→ 入室。部屋の中でステージを変えない。
//   一覧は data/stages.txt の実数から（件数べた書き無し / 格子は件数から導く）。
//   docs/68 §3.4「無いものは無いと表示」: マップが無い行は [未配置] と出し、押しても入室しない。
UCLASS()
class UXGearStageSelectScreen : public UXGearShellScreen
{
	GENERATED_BODY()
protected:
	virtual void BuildScreen() override;
	virtual void OnButton(int32 Idx) override;
	virtual const TCHAR* ScreenName() const override { return TEXT("STAGE_SELECT"); }
	// 全画面ツアーのリグ（ShellFocusTest）はここを通らない（TITLE で START を押す）。押すなら明示（StageEntryTest）。
	virtual int32 RigAdvanceButton() const override { return -1; }
};
