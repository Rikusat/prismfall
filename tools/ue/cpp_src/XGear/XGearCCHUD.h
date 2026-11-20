// XGearCCHUD — CORE CONQUEST の HUD の置き場（C-2 は確認部屋のキー案内と自機の計器だけ）。
//
//   🔴 AXGearHUD（PRISMFALL の HUD）を継がない。CC の HUD の本体（Ric の参照画 = concept/ref/CORE_CONQUEST/hud_core_conquest_ref.png）は C-6。
//   文字は補助。所属・位置は光で読ませる（docs/13 §25y）。寸法は画面の高さに対する比（docs/64 §2: 固定 px を置かない）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "XGearCCHUD.generated.h"

UCLASS()
class XGEAR5_API AXGearCCHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;
private:
	void DrawFlowOverlay(class AXGearCCPawn* Me);   // 🔴 段 6: CORE CONQUEST の導線の画面（XGearCCFlow の段を読む）
	// 🔴 段 6（docs/89 §7.2）: 中央上の知らせの行（2.5 秒ずつ順に）。配られた試合の状態の変わり目を手元で拾う
	TArray<TPair<FString, float>> EventQ;
	int8 SeenCoreOwner = -2, SeenSub[2] = { -2, -2 };
	uint8 SeenPhase = 255;
	bool bSeenBridgeWarn = false, bSeenBridge = false, bSeen100[2] = { false, false };
};
