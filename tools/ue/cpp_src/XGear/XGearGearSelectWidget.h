// XGearGearSelectWidget — 🔴 v44 §8 機体選択画面 v3「Apex 参照トレース」（正典 = docs/44 §8）
//
// トレース対象は**レイアウト構造のみ**（絵柄は複製しない）。参照 = assets/reference/ui/select_screen_apex_ref.jpg
// 採寸（1600×900 基準・参照画像の実測比から換算）:
//   ① 左 6 割のヒーロー支配 = パネル枠なしの**フルブリード**。ヒーロー像は左 60% 域・高さ 78%・中心 x≈30%
//   ② タイポ落差 = 巨大な機体名（64px・x62%・y9%）× 小さな型名一行（12px・直下）+ 細い下線（幅 420）
//   ③ 右の斜めカード格子 = 7 枚 × 88×66・間隔 8・シア −6°・数字キーバッジ・選択リング（シアン 2px）
//   ④ 背景 = **機体 tint 色のワッシュ**（中央明 → 縁暗の 2 層・全面）
//   ⑤ 3 軸バーは型名の下に**小さく従属**（10px・幅 200）
// X-GEAR アイデンティティ維持: 結晶ファセット（画面四隅）・十二宮円（ヒーロー背後・薄く回転）・シアン発光・
//   ライブ回転小窓（実メッシュ = 退行の可視化）。基盤 = C++ 構築 UMG（.uasset なし・v42.1 確定）。
// 運用（§8）: CHANGE ログ = assets/preview/select/CHANGES.md / 版別スクショ = 同 v<NN>.png。

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "XGearGearSelectWidget.generated.h"

class UCanvasPanel;
class UImage;
class UTextBlock;
class UBorder;
class UButton;
class UTexture2D;
class UTextureRenderTarget2D;
class AXGearPawn;

UCLASS()
class UXGearGearSelectWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	// 🔴 v48.1 不具合54 リグ: クリックの本質（Slate キーボードフォーカス移動 + 選択確定）を実経路で再現
	void RigStealFocusAndPick(int32 Idx);

	virtual TSharedRef<SWidget> RebuildWidget() override;
	void Refresh(AXGearPawn* P, int32 SelIdx, bool bDying, float RemainSec, float RemainFrac,
	             UTextureRenderTarget2D* LiveRT);
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry,
	                          const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	                          int32 LayerId, const FWidgetStyle& InWidgetStyle,
	                          bool bParentEnabled) const override;

private:
	UFUNCTION() void OnThumb0();
	UFUNCTION() void OnThumb1();
	UFUNCTION() void OnThumb2();
	UFUNCTION() void OnThumb3();
	UFUNCTION() void OnThumb4();
	UFUNCTION() void OnThumb5();
	UFUNCTION() void OnThumb6();
	// 🔴 v111 §1: 8 機目（SIEGE）のクリック配線。枠は出ていても**押せなければ選べない**
	//   （docs/56 §3-M = 実装 → 表示は直したが、表示 → 操作が残っていた）。
	UFUNCTION() void OnThumb7();
	// 🔴 v115: 9 機目（CORONA）。ハンドラ数が足りなくなると実行時に 🔴 Error が出る
	UFUNCTION() void OnThumb8();
	void PickThumb(int32 Idx);

	UPROPERTY() TObjectPtr<UCanvasPanel> Root = nullptr;
	UPROPERTY() TObjectPtr<UBorder> WashFar = nullptr;    // ④ 全面ワッシュ（縁 = 暗）
	UPROPERTY() TObjectPtr<UBorder> WashNear = nullptr;   // ④ 中央左 = 明（機体 tint）
	UPROPERTY() TObjectPtr<UBorder> WashFloor = nullptr;  // 下辺の沈み（奥行き）
	UPROPERTY() TObjectPtr<UImage> Hero = nullptr;        // ① 左 60% のヒーロー
	UPROPERTY() TObjectPtr<UImage> Live = nullptr;        // ライブ回転小窓（X-GEAR 維持）
	UPROPERTY() TObjectPtr<UTextBlock> NameBig = nullptr; // ② 巨大な機体名
	UPROPERTY() TObjectPtr<UTextBlock> TypeLine = nullptr;// ② 小さな型名一行（+ 一行の戦い方）
	UPROPERTY() TObjectPtr<UTextBlock> AxisSmall = nullptr;   // ⑤ 3 軸（小さく従属）
	UPROPERTY() TObjectPtr<UTextBlock> RemainText = nullptr;
	UPROPERTY() TObjectPtr<UTextBlock> TitleSmall = nullptr;  // 「機体を選べ」（小・左上）
	UPROPERTY() TObjectPtr<UBorder> Flash = nullptr;
	UPROPERTY() TArray<TObjectPtr<UButton>> Thumbs;       // ③ カード格子（7）
	UPROPERTY() TArray<TObjectPtr<UTextBlock>> ThumbTexts;

	TWeakObjectPtr<AXGearPawn> PawnRef;
	bool bBuilt = false;
	int32 LastSel = -1;
	float ShowT = 0.f;
	float PulseT = 0.f;
	float FlashT = 0.f;
	float SpinPhase = 0.f;
	float RemainFracNow = 1.f;
	FLinearColor AccentNow = FLinearColor(0.2f, 0.85f, 1.f);
	double LastRefreshRT = 0.0;
};
