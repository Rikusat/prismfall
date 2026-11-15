#include "XGearCCHUD.h"
#include "XGearGTProbe.h"
#include "XGearCCGameMode.h"
#include "XGearCCExt.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearShell.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"

using namespace XGearCC;

static int32 GXGearCCHud = 1;
static FAutoConsoleVariableRef CVarXGearCCHud(TEXT("xgear.CCHud"), GXGearCCHud,
	TEXT("CC: 確認部屋のキー案内と自機の計器（1 = 既定 / 0 = 描かない = 撮影用）"));

void AXGearCCHUD::DrawHUD()
{
	XGEAR_GT_SCOPE("CCHUD.DrawHUD");
	Super::DrawHUD();
	if (GXGearCCHud == 0 || !Canvas || !GEngine)
	{
		return;
	}
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	AXGearCCPawn* Me = GM ? GM->PlayerPawn() : nullptr;
	if (!GM || !Me)
	{
		return;
	}
	// シェルが居るなら確認部屋のときだけ描く（選択画面の上に重ねない）
	for (TActorIterator<AXGearShell> It(GetWorld()); It; ++It)
	{
		if (!It->IsPracticeLive() && !It->IsMatchLive()) { return; }
		break;
	}
	UFont* F = GEngine->GetSmallFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX;
	const float Sc = FMath::Max(1.f, H / 720.f);            // 文字の大きさは画面の高さに比例
	const float X = W * 0.015f;
	float Y = H * 0.02f;
	const float Line = H * 0.026f;
	auto Put = [&](const FString& S, const FLinearColor& C)
	{
		FCanvasTextItem T(FVector2D(X, Y), FText::FromString(S), F, C);
		T.Scale = FVector2D(Sc, Sc);
		T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.85f));
		Canvas->DrawItem(T);
		Y += Line;
	};
	const FLinearColor Dim(0.72f, 0.76f, 0.82f), Txt(0.93f, 0.95f, 0.97f);
	// 盤面の名前は配置ファイルの param board_label（C-2N-B: 新盤面で「盤面 A」と出ていた。無ければ盤面 A = 従来の表示）
	const FString* BL = GM->Params.Find(TEXT("board_label"));
	Put(FString::Printf(TEXT("CORE CONQUEST — 確認部屋（%s）"), BL ? **BL : TEXT("盤面 A")), Txt);
	Put(FString::Printf(TEXT("役割 %s ｜ 速さ %.1f / %.1f m/s ｜ 舵 %.0f °/s ｜ 船体 %.2f × %.2f m"),
	                    Roles[Me->RoleIdx].Name, Me->SpeedMps(), Me->Move->VMaxMps, Me->Move->YawRateDeg,
	                    Me->HullLenM, Me->HullWidM), Txt);
	Put(FString::Printf(TEXT("チーム色: 自分 = %s / 相手 = 赤"), BlueCands[GM->BlueCandIdx()].Name), Txt);
	Put(TEXT("W / S 前後 ・ A / D 舵 ・ Alt か Space ブレーキ ・ Esc ステージ選択へ"), Dim);
	Put(TEXT("1 2 3 青の候補 ・ 4 役割 ・ 5 色見本（出撃点へ戻り、前に並ぶ） ・ 6 コアの灯 ・ R 出撃点へ"), Dim);
	if (XGearCCExt::NumBridges() > 0 || XGearCCExt::NumPlaceholders() > 0)
	{
		// 🔴 C-2P: 増築の確認（可動橋の姿・仮の形の数）
		const float Up = XGearCCExt::BridgeUpFrac(0);
		Put(FString::Printf(TEXT("可動橋 %d 本: %s（xgear.CCBridge 0 立つ / 1 倒れた姿 / 2 倒す）・仮の形 %d 個 = 黄の札（xgear.CCPlaceholder 0 で消す）"),
		                    XGearCCExt::NumBridges(), Up < 0.f ? TEXT("—") : (Up <= 0.001f ? TEXT("倒れた姿") : (Up >= 0.999f ? TEXT("立った姿") : TEXT("動いている"))),
		                    XGearCCExt::NumPlaceholders()), Dim);
	}
	XGearCCExt::DrawLabels(Canvas, GetOwningPlayerController());
}
