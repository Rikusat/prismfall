// XGearCCFlow — CORE CONQUEST の試合の導線（完成フェーズ 段 6・docs/89 §5・§8）= この機械で遊ぶ人（親）の画面の段だけ。
//   タイトル → モード（シェル = CORE CONQUEST の行）→ 盤面へ着く → ロール選択（この段）→ 秒読み 5 秒 → 試合 → リザルト（この段）
//   → もう一度（同じロール）/ ロールを変えて / タイトル。試合の途中の Esc =「タイトルへ戻る？」（Enter で抜ける）。
//   🔴 規則は変えない（得点・時計・相はサーバーの規則のまま）。ここは「いつ試合を始めるか」と「どの画面を出すか」だけ。
//   🔴 段は手元だけの物（配らない）。HUD はここを読む（GameMode を読まない = docs/86 N-2）。キーを読むのは GameMode（親の機械）。
//   🔴 離れたクライアント（形 A）がロールを選ぶ口 = AXGearCCPawn::ServerRequestRole（段 6 ②・確かめは GameMode の AssignRole）。
//      離れたクライアントの画面（ロール選択・復帰の画面）から口へ繋ぐのはオンラインの段（今は台本 xgear.CCRoleReq だけが呼ぶ）。
#pragma once

#include "CoreMinimal.h"

namespace XGearCCFlow
{
	enum class EStage : uint8 { Off = 0, RoleSelect = 1, Live = 2, Result = 3 };
	EStage Stage();
	void SetStage(EStage S, const TCHAR* Why);
	const TCHAR* StageName(EStage S);
	int32 KeptRole();            // もう一度 = 同じロール（−1 = ロール選択から）。マップの読み直しをまたいで残る
	void SetKeptRole(int32 R);
	bool LeaveConfirm();         // 試合の途中で Esc =「タイトルへ戻る？」を出している
	void SetLeaveConfirm(bool b);
	bool FlowSetMatch();         // 導線が xgear.CCMatch を立てた（導線の外の盤面へ着いたら戻す）
	void SetFlowSetMatch(bool b);
	// ロール選択の画面の文字（docs/89 §4 の表の写し）
	const TCHAR* RoleLine(int32 R);                 // 役の一言
	const TCHAR* RoleSkill(int32 R, int32 Slot);    // 0 = Q / 1 = E / 2 = F
	const TCHAR* RoleTrait(int32 R);                // 特性
	// 🔴 段 6 ①（Ric 2026-11-20）: マウスのクリック。HUD が描いた枠を毎回書き、GameMode が左クリックの位置で当てる
	//   動き = 1〜5 ロール / 11 もう一度 / 12 ロールを変えて / 13 タイトルへ
	void SetHits(const TArray<FBox2D>& Boxes, const TArray<int32>& Acts);
	int32 HitAt(const FVector2D& P);
	bool HitCenter(int32 Act, FVector2D& Out);       // 台本: その動きの枠の中心
	void SetRigClick(const FVector2D& P);            // 台本: 画面の無いランの次のクリックの位置（押すのは実キーの口）
	bool TakeRigClick(FVector2D& Out);
	// docs/93 P0-3（監査 β P0 L-3）: 試しの口 xgear.CCBotLevelA / B が効いている間の実際の強さ（チームごと・−1 = 画面の選びが効く）。GameMode が書き、HUD が読む
	void SetBotLevelForced(int32 TeamA, int32 TeamB);
	int32 BotLevelForced(int32 Team);
}
