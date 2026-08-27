// XGearGearSelectWidget — 🔴 v43 §6a 機体選択画面 v2（正典 = docs/43 §6 / 基盤 = v42.1 C++ 構築 UMG）
//
// UMG(UUserWidget) を **C++ でプログラム構築**する（.uasset の WidgetBlueprint を作らない = 不具合27 型の
// 退行を原理的に排除・v42.1 F-2 の確定基盤）。docs/42 §3a の 7 項目を適用:
//   1 階層タイポ（大=機体名 / 中=型名タグ / 小=説明・数値） 2 8px グリッド 3 モーション（スライドイン
//   200ms・選択パルス・確定フラッシュ = **静止画面を作らない**） 4 奥行き（パネル 2 層 + 影帯）
//   5 意匠（結晶ファセットの隅ブラケット + 十二宮の装飾円 = NativePaint） 6 状態（選択/ホバー/残り時間）
//   7 抑制（色は光の言語のみ・装飾は 2 種まで）
// 構成: 左 40% ヒーロー画像 / 右 機体名+型名タグ+3軸バー+数値+均衡比Δ+一行の戦い方 /
//   右下 ライブ回転小窓（実メッシュ = 退行の可視化）/ 下部 7 サムネ（クリック可 = UButton）+ 残り時間リング。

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
	virtual TSharedRef<SWidget> RebuildWidget() override;
	// v43 §6a: 選択中プロファイル・残り時間・ライブ RT を毎フレーム反映（モーションもここで駆動）
	void Refresh(AXGearPawn* P, int32 SelIdx, bool bDying, float RemainSec, float RemainFrac,
	             UTextureRenderTarget2D* LiveRT);
	// 意匠（結晶ブラケット・十二宮円・残り時間リング）= Slate 直描画（アセット 0 で円と線が引ける）
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry,
	                          const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	                          int32 LayerId, const FWidgetStyle& InWidgetStyle,
	                          bool bParentEnabled) const override;

private:
	UFUNCTION() void OnThumb0();   // UButton の OnClicked は引数なし動的デリゲート = 7 本の小関数で受ける
	UFUNCTION() void OnThumb1();
	UFUNCTION() void OnThumb2();
	UFUNCTION() void OnThumb3();
	UFUNCTION() void OnThumb4();
	UFUNCTION() void OnThumb5();
	UFUNCTION() void OnThumb6();
	void PickThumb(int32 Idx);

	UPROPERTY() TObjectPtr<UCanvasPanel> Root = nullptr;
	UPROPERTY() TObjectPtr<UBorder> Panel = nullptr;
	UPROPERTY() TObjectPtr<UBorder> HeaderBand = nullptr;
	UPROPERTY() TObjectPtr<UImage> Hero = nullptr;
	UPROPERTY() TObjectPtr<UImage> Live = nullptr;          // ライブ回転小窓（RT）
	UPROPERTY() TObjectPtr<UTextBlock> TitleText = nullptr;
	UPROPERTY() TObjectPtr<UTextBlock> RemainText = nullptr;
	UPROPERTY() TObjectPtr<UTextBlock> NameText = nullptr;   // 機体名（大）
	UPROPERTY() TObjectPtr<UTextBlock> TypeTag = nullptr;    // 型名タグ（中・アクセント色）
	UPROPERTY() TObjectPtr<UTextBlock> DescText = nullptr;   // 一行の戦い方（小）
	UPROPERTY() TObjectPtr<UTextBlock> AxisText = nullptr;   // 3軸バー+数値+Δ均衡比
	UPROPERTY() TObjectPtr<UBorder> Flash = nullptr;         // 選択確定フラッシュ（全面・白）
	UPROPERTY() TArray<TObjectPtr<UButton>> Thumbs;          // 7 サムネ（クリック選択の復活）
	UPROPERTY() TArray<TObjectPtr<UTextBlock>> ThumbTexts;

	TWeakObjectPtr<AXGearPawn> PawnRef;
	bool bBuilt = false;
	int32 LastSel = -1;
	float ShowT = 0.f;      // スライドイン経過（200ms）
	float PulseT = 0.f;     // 選択パルス残り
	float FlashT = 0.f;     // 確定フラッシュ残り
	float SpinPhase = 0.f;  // 装飾円の回転（静止画面を作らない）
	float RemainFracNow = 1.f;
	double LastRefreshRT = 0.0;
};
