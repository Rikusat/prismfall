// XGearCCFlow — CORE CONQUEST の試合の導線。設計 = XGearCCFlow.h の頭。
#include "XGearCCFlow.h"
#include "HAL/IConsoleManager.h"

// 🔴 Ric 2026-11-24（指示 7・9）: 入口 = CC のタイトル（1 = 既定）/ 0 = 前の入口（PRISMFALL のタイトル → モード選択 → 盤面 → ロール選択）
static int32 GXGearCCFront = 1;
static FAutoConsoleVariableRef CVarXGearCCFront(TEXT("xgear.CCFront"), GXGearCCFront,
	TEXT("CC の入口（Ric 2026-11-24）: 1 = 盤面へ着いたら CC のタイトル → 試合の用意 → ロール選択（既定・配る版）/ 0 = 前の入口（PRISMFALL のタイトルとモード選択から・直に起動 = 確認部屋）"));

namespace
{
	XGearCCFlow::EStage GStage = XGearCCFlow::EStage::Off;
	int32 GKeptRole = -1;
	bool GLeaveConfirm = false;
	bool GFlowSetMatch = false;
	TArray<FBox2D> GHitBox;
	TArray<int32> GHitAct;
	bool GRigClick = false;
	int32 GBotForced[2] = { -1, -1 };
	FVector2D GRigClickAt = FVector2D::ZeroVector;

	// docs/89 §4（4.1〜4.5）の表の写し。0 = アサルト / 1 = ディフェンダー / 2 = サポート / 3 = オペレーター / 4 = ジャマー
	const TCHAR* GLine[5] = { TEXT("突破"), TEXT("防衛"), TEXT("支援"), TEXT("索敵・誘導・飛行"), TEXT("妨害") };
	const TCHAR* GSkill[5][3] = {
		{ TEXT("ブレードラッシュ"), TEXT("アーマーブレイク"), TEXT("ゲートインパクト") },
		{ TEXT("結晶の壁"), TEXT("結晶の天蓋"), TEXT("アンカーフィールド") },
		{ TEXT("リペアビーム"), TEXT("スタンビーム"), TEXT("リカバリーフィールド") },
		{ TEXT("リコンスキャン"), TEXT("追尾ドローン"), TEXT("サテライトレイ") },
		{ TEXT("影分身"), TEXT("ジャミングパルス"), TEXT("ミラージュ") },
	};
	const TCHAR* GTrait[5] = { TEXT("追い風"), TEXT("守りの構え"), TEXT("自己修復"), TEXT("終盤の過負荷・飛行"), TEXT("薄い影") };
}

XGearCCFlow::EStage XGearCCFlow::Stage() { return GStage; }

void XGearCCFlow::SetStage(EStage S, const TCHAR* Why)
{
	if (S == GStage) { return; }
	UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] %s → %s（%s）"), StageName(GStage), StageName(S), Why ? Why : TEXT(""));
	GStage = S;
	if (S != EStage::Live) { GLeaveConfirm = false; }
	GHitBox.Reset(); GHitAct.Reset();   // 段が変わったら前の画面の枠は捨てる
}

const TCHAR* XGearCCFlow::StageName(EStage S)
{
	switch (S)
	{
	case EStage::Off: return TEXT("導線の外");
	case EStage::RoleSelect: return TEXT("ロール選択");
	case EStage::Live: return TEXT("試合");
	case EStage::Result: return TEXT("リザルト");
	case EStage::Title: return TEXT("タイトル");
	case EStage::Setup: return TEXT("試合の用意");
	case EStage::Settings: return TEXT("設定");
	default: return TEXT("?");
	}
}

bool XGearCCFlow::Front() { return GXGearCCFront != 0; }
bool XGearCCFlow::IsFrontMenu() { return GStage == EStage::Title || GStage == EStage::Setup || GStage == EStage::Settings; }
bool XGearCCFlow::IsMenu() { return GStage == EStage::RoleSelect || GStage == EStage::Result || IsFrontMenu(); }

int32 XGearCCFlow::KeptRole() { return GKeptRole; }
void XGearCCFlow::SetKeptRole(int32 R) { GKeptRole = R; }
bool XGearCCFlow::LeaveConfirm() { return GLeaveConfirm; }
void XGearCCFlow::SetLeaveConfirm(bool b) { GLeaveConfirm = b; }
bool XGearCCFlow::FlowSetMatch() { return GFlowSetMatch; }
void XGearCCFlow::SetFlowSetMatch(bool b) { GFlowSetMatch = b; }
const TCHAR* XGearCCFlow::RoleLine(int32 R) { return GLine[FMath::Clamp(R, 0, 4)]; }
const TCHAR* XGearCCFlow::RoleSkill(int32 R, int32 Slot) { return GSkill[FMath::Clamp(R, 0, 4)][FMath::Clamp(Slot, 0, 2)]; }
const TCHAR* XGearCCFlow::RoleTrait(int32 R) { return GTrait[FMath::Clamp(R, 0, 4)]; }

void XGearCCFlow::SetHits(const TArray<FBox2D>& Boxes, const TArray<int32>& Acts) { GHitBox = Boxes; GHitAct = Acts; }
int32 XGearCCFlow::HitAt(const FVector2D& P)
{
	for (int32 i = 0; i < GHitBox.Num() && i < GHitAct.Num(); ++i) { if (GHitBox[i].IsInside(P)) { return GHitAct[i]; } }
	return 0;
}
bool XGearCCFlow::HitCenter(int32 Act, FVector2D& Out)
{
	for (int32 i = 0; i < GHitBox.Num() && i < GHitAct.Num(); ++i) { if (GHitAct[i] == Act) { Out = GHitBox[i].GetCenter(); return true; } }
	return false;
}
void XGearCCFlow::SetRigClick(const FVector2D& P) { GRigClick = true; GRigClickAt = P; }
void XGearCCFlow::SetBotLevelForced(int32 TeamA, int32 TeamB) { GBotForced[0] = TeamA; GBotForced[1] = TeamB; }
int32 XGearCCFlow::BotLevelForced(int32 Team) { return GBotForced[Team == 0 ? 0 : 1]; }
bool XGearCCFlow::TakeRigClick(FVector2D& Out)
{
	if (!GRigClick) { return false; }
	GRigClick = false;
	Out = GRigClickAt;
	return true;
}
