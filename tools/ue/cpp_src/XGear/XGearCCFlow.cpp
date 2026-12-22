// XGearCCFlow — CORE CONQUEST の試合の導線。設計 = XGearCCFlow.h の頭。
#include "XGearCCFlow.h"
#include "XGearCCCfg.h"   // 🔴 HUD4 段 D: 作戦会議の口
#include "HAL/IConsoleManager.h"
#include "Engine/World.h"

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
	case EStage::RoleSelect: return XGearCCCfg::Meet() != 0 ? TEXT("作戦会議") : TEXT("ロール選択");   // 🔴 HUD4 段 D: 会議の口が 1 = 作戦会議（ロール選択を含む）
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
const TCHAR* XGearCCFlow::RoleSkillW(const UWorld* W, int32 R, int32 Slot)
{
	const int32 Rb = XGearCCCfg::RiOf(W);
	if ((Rb & 1) != 0 && R == 0 && Slot == 1) { return TEXT("オーバードライブ"); }
	if ((Rb & 2) != 0 && R == 2 && Slot == 0 && (XGearCCCfg::TuneOf(W) & 32) != 0) { return TEXT("リペアショット"); }   // 🔸 仮の名前【CC】（DESIGN_ri1.md §14.7）
	if ((Rb & 4) != 0 && R == 1 && Slot == 2) { return TEXT("スローフィールド"); }
	return RoleSkill(R, Slot);
}
const TCHAR* XGearCCFlow::RoleSkillArtW(const UWorld* W, int32 R, int32 Slot)   // 条件は RoleSkillW（名前）と同じ = 絵と名前が食い違わない
{
	const int32 Rb = XGearCCCfg::RiOf(W);
	if ((Rb & 1) != 0 && R == 0 && Slot == 1) { return TEXT("U56"); }
	if ((Rb & 2) != 0 && R == 2 && Slot == 0 && (XGearCCCfg::TuneOf(W) & 32) != 0) { return TEXT("U57"); }
	if ((Rb & 4) != 0 && R == 1 && Slot == 2) { return TEXT("U58"); }
	return nullptr;
}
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

// ════ 🔴 docs/78 §5z-29 段 2（Ric 2026-12-10）: 試合の外の画面にだけ fps の上限 ════
//   タイトルなどは世界を描かず約 660 fps で回りっぱなしだった（GPU と CPU の 1 コアを使い切る）。試合の中（Live）・導線の外（確認部屋・リグ）は上限を付けない。
static int32 GXGearCCMenuFps = 60;
static FAutoConsoleVariableRef CVarXGearCCMenuFps(TEXT("xgear.CCMenuFps"), GXGearCCMenuFps,
	TEXT("CC docs/78 §5z-29: 試合の外の画面（タイトル・試合の用意・設定・ロール選択・リザルト）の fps の上限。既定 60・0 = 付けない（前の作り = 上限なし）。試合の中は変えない"));
namespace
{
	bool bGMenuFpsOn = false;      // いま上限を付けている
	float GMenuFpsPrev = 0.f;      // 付ける前の t.MaxFPS（試合へ入る時に戻す値）
	float GMenuFpsSet = 0.f;       // 付けた値
}
void XGearCCFlow::TickMenuFps(UWorld* W)
{
	if (!W || W->GetNetMode() == NM_DedicatedServer) { return; }   // 描かないサーバーでは触らない
	IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"));
	if (!Cv) { return; }
	const bool bWant = GXGearCCMenuFps > 0 && IsMenu();
	if (bWant)
	{
		if (!bGMenuFpsOn) { GMenuFpsPrev = Cv->GetFloat(); }
		// 前から低い上限が入っていれば、それより上げない
		const float Want = (GMenuFpsPrev > 0.f) ? FMath::Min(GMenuFpsPrev, float(GXGearCCMenuFps)) : float(GXGearCCMenuFps);
		if (!bGMenuFpsOn || FMath::Abs(GMenuFpsSet - Want) > 0.01f)
		{
			Cv->SetWithCurrentPriority(Want);
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] fps の上限: 付けた %.0f（試合の外 = %s・口 xgear.CCMenuFps %d・前の t.MaxFPS %.0f）→ 効いている t.MaxFPS %.0f"),
			       Want, StageName(GStage), GXGearCCMenuFps, GMenuFpsPrev, Cv->GetFloat());
			bGMenuFpsOn = true; GMenuFpsSet = Want;
		}
	}
	else if (bGMenuFpsOn)
	{
		// 🔴 網の監査 f1 L-f5: 上限の間に t.MaxFPS が変えられていたら（コンソールなど）、その値を潰さない
		if (FMath::Abs(Cv->GetFloat() - GMenuFpsSet) < 0.01f)
		{
			Cv->SetWithCurrentPriority(GMenuFpsPrev);
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] fps の上限: 戻した %.0f（%s へ = 試合の中・導線の外は上限を付けない）→ 効いている t.MaxFPS %.0f"), GMenuFpsPrev, StageName(GStage), Cv->GetFloat());
		}
		else { UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] fps の上限: 外した（%s へ・上限の間に t.MaxFPS が %.0f へ変えられていた = 触らない）"), StageName(GStage), Cv->GetFloat()); }
		bGMenuFpsOn = false; GMenuFpsSet = 0.f;
	}
}
