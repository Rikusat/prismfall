// Copyright X-GEAR
#pragma once
#include "CoreMinimal.h"

// 🔴 HUD4 段 D（Ric 2026-12-14・docs/94 §2.18・assets/ui/core_conquest/hud4_meeting の README と layout.json）: 作戦会議（出撃前・ロール選択を含む）の状態。
//   流れ = 試合の用意 → 作戦会議（前のロール選択の段 EStage::RoleSelect を置き換える・口 xgear.CCMeet 0 = 前のロール選択）→ 出撃。
//   画面 = HUD（DrawH4Meeting）/ 入力・時計・ロール・出撃 = GameMode（TickMeet）/ 両方が読むのはこの名前空間（手元の状態 = 網の値ではない）。
//   盤面の座標 = 盤面の絵の正方形の中の 0〜1（u = 右へ・v = 下へ・自チームの出撃が下）。線とステッカーは会議の間ずっと残り、出撃で消える。
//   上限（layout.json の rules.online の案 = 網へ出す時の上限と同じ）= 1 人 12 本 × 200 点・ステッカー 8 個・点は 6 px 以上動いた時だけ・1 秒 20 点まで。bot は描かない。
namespace XGearCCMeet
{
	struct FLine { int32 Owner = 0; int32 Role = -1; FString Name; TArray<FVector2f> Pts; bool bOpen = false; float T0 = 0.f; float LastPtT = -99.f; };
	struct FSticker { int32 Owner = 0; int32 Kind = 0; FVector2f P = FVector2f::ZeroVector; FString Name; float T0 = 0.f; };
	struct FPtr { int32 Owner = 0; int32 Role = -1; FString Name; FVector2f P = FVector2f::ZeroVector; bool bDown = false; bool bOn = false; };
	struct FMember { FString Name; int32 Role = -1; bool bHuman = false; bool bReady = false; bool bMe = false; float ReadyT = -99.f; };

	constexpr int32 MaxLines = 12, MaxPts = 200, MaxStickers = 8;
	constexpr float MinStepPx = 6.f, MinPtSec = 0.05f;   // 1080 の画面の画素・1 秒 20 点まで

	bool Live();
	void Begin(float NowR, int32 InitRole);
	void End(const TCHAR* Why, float NowR);   // 出撃・戻る = 線・ステッカー・ポインターを全部消す
	float FadeOutK(float NowR);               // 出撃の後の 250 ms（ease-in で消える）= 1 → 0
	float BeginT();
	float EndAt();          // 出撃の時刻（実時間）
	float EndAt0();         // 縮める前の出撃の時刻
	float ShortFrom();      // 縮める直前の残り（動き 300 ms）
	float ShortT();         // 縮めた時刻（−99 = 縮めていない）
	void Shorten(float NowR, bool bOn);   // 全員の準備完了で残り 5 秒（口 xgear.CCMeetShortSec）/ 取り消しで戻す
	float Remaining(float NowR);

	TArray<FMember>& Members();
	TArray<FLine>& Lines();
	TArray<FSticker>& Stickers();
	TArray<FPtr>& Ptrs();

	int32 SelSticker();
	void SetSelSticker(int32 K);
	int32 MyRole();
	void SetMyRole(int32 R);
	bool MyReady();
	void SetMyReady(bool b, float NowR);
	float MyReadyT();

	// 盤面の絵の正方形（画面の画素）= HUD が毎フレーム置く・GameMode が読む
	void SetBoardRect(const FBox2D& B);
	FBox2D BoardRect();
	void SetPxPerUnit(float K);   // 1080 の画面の 1 画素 = 画面の何画素（H / 1080）
	float PxPerUnit();
	float DimK();   // 🔴 段 D 批評役 1 回目: 暗い板の上に足す一様な暗さ（xgear.CCMeetDim・既定 0.35）

	// 自分（Owner 0）の物を足す・消す（上限を超えたら自分のいちばん古い物を消す）
	int32 AddLine(int32 Owner, int32 Role, const FString& Name, const FVector2f& P, float NowR);
	bool AddPoint(int32 LineIdx, const FVector2f& P, float NowR);   // 間引き（6 px・1 秒 20 点）を通った = true
	void CloseLine(int32 LineIdx);
	void AddSticker(int32 Owner, int32 Kind, const FVector2f& P, const FString& Name, float NowR);
	bool EraseNear(int32 Owner, const FVector2f& P, float RadiusU, FString& What);
	bool Undo(int32 Owner, FString& What);
	int32 ClearMine(int32 Owner);
	int32 CountLines(int32 Owner);
	int32 CountStickers(int32 Owner);
	int32 CountPts(int32 Owner);
	int32 OpenLine();      // 描いている途中の自分の線（−1 = 無い）
	void SetOpenLine(int32 I);
}
