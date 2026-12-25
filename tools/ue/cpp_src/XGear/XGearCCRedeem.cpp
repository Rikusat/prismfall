// XGearCCRedeem — RI1 段 4（DESIGN_ri1.md §4・§16.1〜§16.6・§16.17）: 財布・購入・ポーチ。🔴 サーバーだけ。
//   口 xgear.CCRi のビット 16（規則が毎回り読む値 RRi）。口 16 が切 = このファイルの関数は呼ばれない（同じ種の試合が基準と文字まで同じ）。
//   書くのは規則だけ（N-1）: 残高・ポーチ・復帰の時刻。上り = 入力の包みの Bits2（2 V / 4 買う長押し）+ 品の番号 1 バイト（新しい口は 0）。
//   長押しの 0.8 秒 = 運動の刻みが「本物の入力の刻み」を数え（RdmHoldN）、ここが 96 と比べる（DESIGN_redeem §6.1b の a〜g）。乱数 0・手元の時計 0。
#include "XGearCCRules.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearCCCfg.h"
#include "XGearCCNet.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"

using namespace XGearCC;

void UXGearCCRules::TickRedeem(float Dt)
{
	// 機体ごと・試合の番号の若い順（Homes = 並べた順 = DetSerial の順）
	for (FHome& H : Homes)
	{
		AXGearCCPawn* P = H.P.Get();
		if (!P || !P->Move || P->bIsDecoy) { continue; }
		UXGearCCMovement* M = P->Move;
		// c: 撃破の刻みと復帰の刻みに数を 0 に戻す（離すまで数えない印は立てない = 押したままなら 0 から数え直す）
		if (P->bDead != P->bRdmPrevDead)
		{
			P->bRdmPrevDead = P->bDead;
			if (M->RdmHoldN > 0) { ++RdmHoldResetN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 長押しの数を 0 に戻した（%s・数えていた %d 刻み）"), MatchT(), *P->NameTag, P->bDead ? TEXT("撃破") : TEXT("復帰"), M->RdmHoldN); }
			M->RdmHoldN = 0; M->RdmHoldGuessN = 0;
		}
		if (M->RdmHoldN >= Rdm::HoldSteps)
		{
			const int32 Item = int32(M->RdmHoldItem) - 1;
			++RdmHoldDoneN; if (P->bDead) { ++RdmHoldDeadN; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 長押しが満ちた（品の番号 %d・%d 刻み・数えなかった刻み %d・倒れている %d・入力の番号 %u）｜ 通し %d 回・倒れている間 %d 回"),
			       MatchT(), *P->NameTag, Item, M->RdmHoldN, M->RdmHoldGuessN, P->bDead ? 1 : 0, M->AckSeq, RdmHoldDoneN, RdmHoldDeadN);
			M->bRdmNeedRel = true; M->RdmHoldN = 0; M->RdmHoldGuessN = 0;   // a: 決めた後は、買う長押しのビットが 0 になるまで数えない
		}
		if (M->RdmUseEdge > 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: V を押した（%d 回・倒れている %d）"), MatchT(), *P->NameTag, int32(M->RdmUseEdge), P->bDead ? 1 : 0);
			M->RdmUseEdge = 0;
		}
	}
}
