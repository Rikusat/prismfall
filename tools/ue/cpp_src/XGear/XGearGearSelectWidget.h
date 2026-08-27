// XGearGearSelectWidget — 🔴 v42.1 F-2: 機体選択画面の UMG 化（段階移行の実例 / 正典 = docs/42 §3・Ric 裁定）
//
// UMG(UUserWidget) をC++で**プログラム構築**する（.uasset の WidgetBlueprint を作らない）。
// 目的: UMG の品質天井（レイアウト/マテリアル/アニメーション）を得つつ、**バイナリ widget が実行時に
// 消える不具合27 型の退行リスクを排除**する（= F-2 の条件 ②③ が守ろうとしている当のリスクを、
// 「バイナリを持たない」ことで根本から無くす）。HUD 本体は Canvas 維持（①）。実測後に HUD 移行を判断（④）。
//
// [FEAT] 実在検査（②）: GameMode/HUD が「選択窓で widget がビューポートに在る」ことをログで確認する。

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "XGearGearSelectWidget.generated.h"

class UCanvasPanel;
class UImage;
class UTextBlock;
class UBorder;
class UTexture2D;

UCLASS()
class UXGearGearSelectWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	// C++ でツリーを構築（WidgetBlueprint 不要）。RebuildWidget で組む。
	virtual TSharedRef<SWidget> RebuildWidget() override;
	// 選択中プロファイルと残り時間で内容を更新（HUD が毎フレーム呼ぶ）。
	void Refresh(int32 SelIdx, bool bDying, float RemainSec);

private:
	UPROPERTY() TObjectPtr<UCanvasPanel> Root = nullptr;
	UPROPERTY() TObjectPtr<UBorder> Panel = nullptr;
	UPROPERTY() TObjectPtr<UImage> Hero = nullptr;
	UPROPERTY() TObjectPtr<UTextBlock> TitleText = nullptr;
	UPROPERTY() TObjectPtr<UTextBlock> RemainText = nullptr;
	UPROPERTY() TObjectPtr<UTextBlock> NameText = nullptr;
	UPROPERTY() TObjectPtr<UTextBlock> DescText = nullptr;
	UPROPERTY() TObjectPtr<UTextBlock> AxisText = nullptr;   // 3 軸を 1 ブロックで（速度/ネット/射撃 + 合計）
	bool bBuilt = false;
};
