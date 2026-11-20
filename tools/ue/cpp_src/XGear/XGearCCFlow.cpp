// XGearCCFlow — CORE CONQUEST の試合の導線。設計 = XGearCCFlow.h の頭。
#include "XGearCCFlow.h"

namespace
{
	XGearCCFlow::EStage GStage = XGearCCFlow::EStage::Off;
	int32 GKeptRole = -1;
	bool GLeaveConfirm = false;
	bool GFlowSetMatch = false;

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
}

const TCHAR* XGearCCFlow::StageName(EStage S)
{
	switch (S)
	{
	case EStage::Off: return TEXT("導線の外");
	case EStage::RoleSelect: return TEXT("ロール選択");
	case EStage::Live: return TEXT("試合");
	case EStage::Result: return TEXT("リザルト");
	default: return TEXT("?");
	}
}

int32 XGearCCFlow::KeptRole() { return GKeptRole; }
void XGearCCFlow::SetKeptRole(int32 R) { GKeptRole = R; }
bool XGearCCFlow::LeaveConfirm() { return GLeaveConfirm; }
void XGearCCFlow::SetLeaveConfirm(bool b) { GLeaveConfirm = b; }
bool XGearCCFlow::FlowSetMatch() { return GFlowSetMatch; }
void XGearCCFlow::SetFlowSetMatch(bool b) { GFlowSetMatch = b; }
const TCHAR* XGearCCFlow::RoleLine(int32 R) { return GLine[FMath::Clamp(R, 0, 4)]; }
const TCHAR* XGearCCFlow::RoleSkill(int32 R, int32 Slot) { return GSkill[FMath::Clamp(R, 0, 4)][FMath::Clamp(Slot, 0, 2)]; }
const TCHAR* XGearCCFlow::RoleTrait(int32 R) { return GTrait[FMath::Clamp(R, 0, 4)]; }
