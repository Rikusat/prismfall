// XGearCCFlow — CORE CONQUEST の試合の導線（完成フェーズ 段 6・docs/89 §5・§8）= この機械で遊ぶ人（親）の画面の段だけ。
//   🔴 Ric 2026-11-24（指示 7・9 = CORE CONQUEST・ハローベイスンだけを配る）: 入口 = **CC のタイトル**（xgear.CCFront 1 = 既定）
//      起動（ハローベイスン）→ タイトル（プレイ / 設定 / 終了 + 開発の版だけ 確認部屋）→ 試合の用意（味方と相手の bot の強さ）→ ロール選択 → 秒読み 5 秒 → 試合 → リザルト
//      → もう一度（同じロール）/ ロールを変えて / タイトル（= マップを読み直してタイトル）。PRISMFALL のタイトルとモード選択は通らない。
//      xgear.CCFront 0 = 前の入口（PRISMFALL のタイトル → モード選択 → 盤面へ着く → ロール選択・bot の強さもロール選択の画面）
//   🔴 規則は変えない（得点・時計・相はサーバーの規則のまま）。ここは「いつ試合を始めるか」と「どの画面を出すか」だけ。
//   🔴 段は手元だけの物（配らない）。HUD はここを読む（GameMode を読まない = docs/86 N-2）。キーを読むのは GameMode（親の機械）。
//   🔴 離れたクライアント（形 A）がロールを選ぶ口 = AXGearCCPawn::ServerRequestRole（段 6 ②・確かめは GameMode の AssignRole）。
//      離れたクライアントの画面（ロール選択・復帰の画面）から口へ繋ぐのはオンラインの段（今は台本 xgear.CCRoleReq だけが呼ぶ）。
#pragma once

#include "CoreMinimal.h"

class UWorld;   // RI1 段 2: RoleSkillW の引数（名前空間の中の「class UWorld」が別の型を生まないように大域で先に宣言する = XGearCCCfg.h と同じ）

namespace XGearCCFlow
{
	// 🔴 番号は動かさない（4 以降は 2026-11-24 に足した）
	enum class EStage : uint8 { Off = 0, RoleSelect = 1, Live = 2, Result = 3, Title = 4, Setup = 5, Settings = 6 };
	EStage Stage();
	void SetStage(EStage S, const TCHAR* Why);
	const TCHAR* StageName(EStage S);
	bool Front();                // xgear.CCFront（1 = CC のタイトルから = 既定 / 0 = 前の入口）
	bool IsMenu();               // 画面の段（機体は止まる・カーソルを出す・HUD はこの画面だけ）= ロール選択・リザルト・タイトル・試合の用意・設定
	bool IsFrontMenu();          // 入口の画面（世界を描かない = 背景はゲームの中で撮った静止画）= タイトル・試合の用意・設定
	int32 KeptRole();            // もう一度 = 同じロール（−1 = ロール選択から）。マップの読み直しをまたいで残る
	void SetKeptRole(int32 R);
	bool LeaveConfirm();         // 試合の途中で Esc =「タイトルへ戻る？」を出している
	void TickMenuFps(class UWorld* W);   // 🔴 docs/78 §5z-29: 試合の外の画面だけ fps の上限（xgear.CCMenuFps・手元の HUD が毎フレーム呼ぶ）
	void SetLeaveConfirm(bool b);
	bool FlowSetMatch();         // 導線が xgear.CCMatch を立てた（導線の外の盤面へ着いたら戻す）
	void SetFlowSetMatch(bool b);
	// ロール選択の画面の文字（docs/89 §4 の表の写し）
	const TCHAR* RoleLine(int32 R);                 // 役の一言
	const TCHAR* RoleSkill(int32 R, int32 Slot);    // 0 = Q / 1 = E / 2 = F
	const TCHAR* RoleSkillArtW(const UWorld* W, int32 R, int32 Slot);   // 🔴 RI1 段 2b（docs/94 §2.26）: 口が入の新しい技の絵の番号（U56〜U58）。口が切・ほかの技 = nullptr = 前の絵
	const TCHAR* RoleSkillW(const UWorld* W, int32 R, int32 Slot);   // 🔴 RI1 段 2: 口（xgear.CCRi = GameState::RuleRi）が入の技は新しい名前（口 0 = RoleSkill と同じ）
	const TCHAR* RoleTrait(int32 R);                // 特性
	// 🔴 段 6 ①（Ric 2026-11-20）: マウスのクリック。HUD が描いた枠を毎回書き、GameMode が左クリックの位置で当てる
	//   動き = 1〜5 ロール / 11 もう一度 / 12 ロールを変えて / 13 タイトルへ / 21〜23・31〜33 bot の強さ（味方・相手）
	//          41 プレイ / 42 設定 / 43 終了 / 44 確認部屋（開発の版）/ 45 試合の用意の次へ / 46 戻る / 59 設定の戻る / 60 + 行 × 2（−）・61 + 行 × 2（+）
	void SetHits(const TArray<FBox2D>& Boxes, const TArray<int32>& Acts);
	int32 HitAt(const FVector2D& P);
	bool HitCenter(int32 Act, FVector2D& Out);       // 台本: その動きの枠の中心
	void SetRigClick(const FVector2D& P);            // 台本: 画面の無いランの次のクリックの位置（押すのは実キーの口）
	bool TakeRigClick(FVector2D& Out);
	// docs/93 P0-3（監査 β P0 L-3）: 試しの口 xgear.CCBotLevelA / B が効いている間の実際の強さ（チームごと・−1 = 画面の選びが効く）。GameMode が書き、HUD が読む
	void SetBotLevelForced(int32 TeamA, int32 TeamB);
	int32 BotLevelForced(int32 Team);
}
