// XGearHUD — v8 動画準拠 UI（docs/21 G-6 ネームプレート / G-8 極小 HUD。xgear.VisualV8 ゲート）
//
// 方針（docs/21 §3h）: 画面内 UI は「敵ネームプレート + HP バー」を主とし、自機情報は極小バー数本。
// R-3 は死守 — VULNERABLE / WARDEN 接近の警告はこの HUD が引き継ぐ（Pawn のデバッグ文は F1 で復帰）。
// UMG アセットを使わず Canvas 直描画（アセットパイプライン非依存 = 07 再実行との独立性）。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "XGearHUD.generated.h"

UCLASS()
class XGEAR5_API AXGearHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	// 頭上ネームプレート（種別色分け = docs/21 G-6: 敵機=赤 / PE=橙 / Guardian=紫）
	void DrawPlate(const FVector& WorldPos, const FString& Name, const FColor& Color,
	               float HpFrac /* <0 = バー無し */);
	void DrawBar(float X, float Y, float W, float H, float Frac,
	             const FColor& Fill, const FColor& Back);
	void DrawMinimalPlayerHud();
};
