// XGearCCHudWidget — CORE CONQUEST の試合の HUD を描く UMG のウィジェット（完成フェーズ 段 6 b・docs/92 §8・xgear.CCHudLook 2）。
//
//   🔴 描く物の一覧（板・字・線）は AXGearCCHUD::DrawHUD が毎フレーム埋めて渡す = 読む値・音・計器の行（[CC-EVENT]・[CC-HUD]・[CC-TAB]）は DrawHUD のまま。
//   ここは描くだけ: 板 = UI 用の材 M_CC_UI_Plate（切り子の板・計器・光の走り）/ 字 = Slate の書体をその大きさで（拡大しない = にじまない）+ 暗い縁 / 線 = なめらかな線。
//   座標は画面の画素（DrawHUD の Canvas と同じ）。寸法は呼ぶ側が画面の比で決める（docs/64）。
#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "XGearCCHudWidget.generated.h"

struct FXGearCCHudPlate
{
	FVector2f Pos = FVector2f::ZeroVector, Size = FVector2f::ZeroVector;
	int32 Style = 0;   // 0 = 無地の四角（Tint）/ 1 = 切り子の板の材
	FLinearColor Tint = FLinearColor::Black, FillCol = FLinearColor::White, EdgeCol = FLinearColor(0.f, 0.f, 0.f, 0.f);
	float Fill = 0.f, Ghost = 0.f, Sweep = -1.f, Rainbow = 0.f, Chamfer = 0.18f, EdgeW = 0.045f;
	bool SameLook(const FXGearCCHudPlate& O) const
	{
		return Tint == O.Tint && FillCol == O.FillCol && EdgeCol == O.EdgeCol && Fill == O.Fill && Ghost == O.Ghost && Sweep == O.Sweep && Rainbow == O.Rainbow
		       && Chamfer == O.Chamfer && EdgeW == O.EdgeW && FMath::IsNearlyEqual(Size.X * O.Size.Y, O.Size.X * Size.Y, 0.5f);
	}
};
struct FXGearCCHudText { FVector2f Pos = FVector2f::ZeroVector; FString S; float Px = 16.f; FLinearColor Col = FLinearColor::White; int32 Align = 0; int32 Face = 0; };   // p228: Face 1 = 名札の細い書体
struct FXGearCCHudLine { FVector2f A = FVector2f::ZeroVector, B = FVector2f::ZeroVector; FLinearColor Col = FLinearColor::White; float Th = 1.f; };
struct FXGearCCHudPoly { TArray<FVector2f> Pts; FLinearColor Col = FLinearColor::White; float Th = 1.f; };   // 折れ線（1 回の描き）
struct FXGearCCHudList
{
	TArray<FXGearCCHudPoly> Polys;
	TArray<FXGearCCHudPlate> Plates;
	TArray<FXGearCCHudText> Texts;
	TArray<FXGearCCHudLine> Lines;
	void Reset() { Plates.Reset(); Texts.Reset(); Lines.Reset(); Polys.Reset(); }
	int32 Num() const { return Plates.Num() + Texts.Num() + Lines.Num() + Polys.Num(); }
};

UCLASS()
class XGEAR5_API UXGearCCHudWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetList(FXGearCCHudList&& In) { List = MoveTemp(In); }
	void ClearList() { List.Reset(); }
	// 字の幅と高さ（画素）= 描くときと同じ書体・同じ大きさで測る（Px = 字の大きさ = em の画素）
	static FVector2f MeasurePx(const FString& S, float Px, int32 Face = 0);
	int32 NumMids() const { return Mids.Num(); }
	bool HasPlateMat() const { return PlateMat != nullptr; }

protected:
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	                          int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	FXGearCCHudList List;
	UPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> PlateMat;
	UPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> Mids;
	mutable TArray<FSlateBrush> Brushes;
	mutable TArray<FXGearCCHudPlate> LastSet;
	mutable bool bMatTried = false;
};
