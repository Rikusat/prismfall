// XGearCCRedeem — RI1 段 4（DESIGN_ri1.md §4・§16.1〜§16.6・§16.17）: 財布・購入・ポーチ。🔴 サーバーだけ。
//   口 xgear.CCRi のビット 16（規則が毎回り読む値 RRi）。口 16 が切 = このファイルの関数は呼ばれない（同じ種の試合が基準と文字まで同じ）。
//   書くのは規則だけ（N-1）: 残高・ポーチ・復帰の時刻。上り = 入力の包みの Bits2（2 V / 4 買う長押し）+ 品の番号 1 バイト（新しい口は 0）。
//   長押しの 0.8 秒 = 運動の刻みが「本物の入力の刻み」を数え（RdmHoldN）、96 に届いた刻みで留める（RdmFullItem）。ここは留めを読んで決める（DESIGN_redeem §6.1b の a〜g・網の監査 2 巡目 破り 1）。乱数 0・手元の時計 0。
//   下り = 持ち主だけの器 NetSkill の 8 欄（残高・ポーチ・回数）と、全員に届く GameState の RdmCfg（値段の組・試しの行の入）。敵にも味方にも残高とポーチは配らない。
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

// 🔴 値段の組 = 製品の版にも在るサーバーの口（xgear.CCRi と同じ類 = §16.17 K の F-11）。出撃の瞬間に 1 回読んで留める
static int32 GXGearCCRdmPrice = 0;
static FAutoConsoleVariableRef CVarXGearCCRdmPrice(TEXT("xgear.CCRdmPrice"), GXGearCCRdmPrice,
	TEXT("CC RI1 段 4（サーバー）: ストアの値段の組。0 = 10 倍の組（既定 = コンデンサ 3,000 / メガコンデンサ 8,000 / リスポーン砂時計 12,000）/ 1 = 1 倍の組（300 / 800 / 1,200）。出撃の瞬間に 1 回読み、試合の間は変えない"), ECVF_Default);
#if !UE_BUILD_SHIPPING
static int32 GXGearCCRdmTest = 0;
static FAutoConsoleVariableRef CVarXGearCCRdmTest(TEXT("xgear.CCRdmTest"), GXGearCCRdmTest,
	TEXT("CC RI1 段 4 の試しの口（サーバー・開発の版だけ）: 1 = 試しの行 2 つ（t_now = 買った瞬間の品・t_v = V の品。効き目は記録 1 行だけ）を並びに入れる。既定 0。出撃の瞬間に 1 回読む"), ECVF_Cheat);
static float GXGearCCRdmIncomeK = 1.f;
static FAutoConsoleVariableRef CVarXGearCCRdmIncomeK(TEXT("xgear.CCRdmIncomeK"), GXGearCCRdmIncomeK,
	TEXT("CC RI1 段 4 の試しの口（サーバー・開発の版だけ）: ハッシュの入りの倍率（既定 1 = 1 人 50 /秒）"), ECVF_Cheat);
static int32 GXGearCCRdmStart = 0;
static FAutoConsoleVariableRef CVarXGearCCRdmStart(TEXT("xgear.CCRdmStart"), GXGearCCRdmStart,
	TEXT("CC RI1 段 4 の試しの口（サーバー・開発の版だけ）: 出撃の瞬間に全員の残高へ足す額（既定 0）。確認部屋で残高を足しておくため"), ECVF_Cheat);
static FString GXGearCCRdmOff;
static FAutoConsoleVariableRef CVarXGearCCRdmOff(TEXT("xgear.CCRdmOff"), GXGearCCRdmOff,
	TEXT("CC RI1 段 4 の試しの口（サーバー・開発の版だけ）: 切る品の鍵（/ で区切る。例 mega/hglass）= その品は「品が無い」で退ける"), ECVF_Cheat);
static FString GXGearCCRdmP;
static FAutoConsoleVariableRef CVarXGearCCRdmP(TEXT("xgear.CCRdmP"), GXGearCCRdmP,
	TEXT("CC RI1 段 4 の試しの口（サーバー・開発の版だけ）: 品の効き目の数の差し替え。形 = <鍵>.<番号>=<値>[;…]（例 hglass.0=7 = 砂時計の縮める秒を 7 に）"), ECVF_Cheat);
static int32 GXGearCCRdmBug = 0;
static FAutoConsoleVariableRef CVarXGearCCRdmBug(TEXT("xgear.CCRdmBug"), GXGearCCRdmBug,
	TEXT("CC RI1 段 4 の台本 80 の陰性対照（サーバー・開発の版だけ）: 1 = 買っても払わない / 2 = ポーチの 0.8 秒の間を見ない / 3 = ポーチが埋まっていても買える / 4 = 砂時計の「1 回の待ちに 1 つ」を見ない / 5 = 倒されるとポーチが消える / 6 = 入りが倒れている間に止まる"), ECVF_Cheat);
#endif

namespace
{
	int32 RdmBugNow()
	{
#if !UE_BUILD_SHIPPING
		return GXGearCCRdmBug;
#else
		return 0;
#endif
	}
	// 効き目の数（開発の版だけ xgear.CCRdmP で差し替え）
	float RdmPar(const Rdm::FItem& It, int32 i)
	{
		float V = It.P[FMath::Clamp(i, 0, 3)];
#if !UE_BUILD_SHIPPING
		if (!GXGearCCRdmP.IsEmpty())
		{
			TArray<FString> Parts;
			GXGearCCRdmP.ParseIntoArray(Parts, TEXT(";"));
			const FString Key = FString::Printf(TEXT("%s.%d="), It.Key, i);
			for (const FString& Pt : Parts) { const FString Tt = Pt.TrimStartAndEnd(); if (Tt.StartsWith(Key)) { V = FCString::Atof(*Tt.Mid(Key.Len())); } }
		}
#endif
		return V;
	}
	bool RdmOffByMouth(const Rdm::FItem& It)
	{
#if !UE_BUILD_SHIPPING
		if (!GXGearCCRdmOff.IsEmpty())
		{
			TArray<FString> Parts;
			GXGearCCRdmOff.ParseIntoArray(Parts, TEXT("/"));
			for (const FString& Pt : Parts) { if (Pt.TrimStartAndEnd() == It.Key) { return true; } }
		}
#endif
		return false;
	}
	int32 PouchNum(const FXGearCCRdmState& S) { int32 N = 0; for (int32 i = 0; i < Rdm::PouchMax; ++i) { if (S.Pouch[i] != 0) { ++N; } } return N; }
	void PouchRemove(FXGearCCRdmState& S, int32 i)
	{
		for (int32 k = i; k < Rdm::PouchMax - 1; ++k) { S.Pouch[k] = S.Pouch[k + 1]; }   // 左詰め = 入れた順のまま
		S.Pouch[Rdm::PouchMax - 1] = 0;
	}
	FString PouchStr(const FXGearCCRdmState& S)
	{
		FString R;
		for (int32 i = 0; i < Rdm::PouchMax; ++i)
		{
			if (S.Pouch[i] == 0) { break; }
			const Rdm::FItem* It = Rdm::Find(int32(S.Pouch[i]) - 1);
			R += (i > 0 ? TEXT("・") : TEXT(""));
			R += It ? It->Key : TEXT("?");
		}
		return R.IsEmpty() ? FString(TEXT("空")) : R;
	}
	const TCHAR* RdmWhyStr(int32 Why)
	{
		switch (Why)
		{
		case 1: return TEXT("品が無い");
		case 2: return TEXT("今は買えない");
		case 3: return TEXT("倒れている間は買えない");
		case 4: return TEXT("足りない");
		case 5: return TEXT("ポーチが埋まっている");
		case 6: return TEXT("今使える V の品が無い");
		default: return TEXT("?");
		}
	}
}

bool UXGearCCRules::RdmItemOn(int32 Item, const AXGearCCPawn* P) const
{
	const Rdm::FItem* It = Rdm::Find(Item);
	if (!It) { return false; }
	if ((It->Flags & Rdm::FTestRow) != 0 && (RdmCfgV & 2) == 0) { return false; }       // 試しの行は口が入の時だけ
	if ((It->Flags & Rdm::FShield) != 0 && (RRi & 8) == 0) { return false; }             // 効き目がシールドの品 = 口 8 が切なら「品が無い」（F-8）
	if (P && ((It->RoleMask >> FMath::Clamp(int32(P->RoleIdx), 0, 7)) & 1) == 0) { return false; }   // そのロールが買えない
	if (RdmOffByMouth(*It)) { return false; }
	return true;
}

int32 UXGearCCRules::RdmPrice(int32 Item) const
{
	const Rdm::FItem* It = Rdm::Find(Item);
	return It ? ((RdmCfgV & 1) != 0 ? It->Price1 : It->Price10) : 0;
}

// 砂時計が今 縮められる秒（0 以下 = 条件を満たさない）。下限 = 待ちの全体（倒れた時刻 + 2 秒）・今より前へは縮まない（F-9・F-10）
float UXGearCCRules::RdmHgShrink(const AXGearCCPawn* P) const
{
	const Rdm::FItem* It = Rdm::Find(2);
	if (!P || !It) { return 0.f; }
	for (const FHome& H : Homes)
	{
		if (H.P.Get() != P) { continue; }
		if (H.RespawnAt < 0.f) { return 0.f; }
		const float NewAt = FMath::Max3(H.RespawnAt - RdmPar(*It, 0), P->RdmS.DeadT + RdmPar(*It, 1), Now());
		return H.RespawnAt - NewAt;
	}
	return 0.f;
}

// 発動の条件（満たさなければポーチで待つ）。V の品 = V を押した時に「今使えるか」
bool UXGearCCRules::RdmCond(const AXGearCCPawn* P, int32 Item) const
{
	const Rdm::FItem* It = Rdm::Find(Item);
	if (!P || !It) { return false; }
	switch (Item)
	{
	case 0:   // コンデンサ: シールドに 10 % 以上の余地（≤ 540）
	case 1:   // メガコンデンサ: 90 % 以上の余地（≤ 60）
		return (RRi & 8) != 0 && !P->bDead && P->MaxHP > 0.f && P->ShieldSum() <= Ri::ShieldMax * RdmPar(*It, 1) + 0.001f;
	case 2:   // リスポーン砂時計: 倒れて待っている・この回の待ちにまだ効いていない・縮む量が在る
		return P->bDead && (RdmBugNow() == 4 || int32(P->RdmS.HgUsed) < FMath::RoundToInt(RdmPar(*It, 2))) && RdmHgShrink(P) > 0.001f;
	case 62:  // 試しの行（買った瞬間）
		return true;
	case 63:  // 試しの行（V の品）: 生きていて地上
		return !P->bDead && P->Move && !P->Move->bFlying;
	default:
		return false;
	}
}

// 効き目（その場・ポーチから・倒された刻み・V のどれも同じ関数）
void UXGearCCRules::RdmApply(AXGearCCPawn* P, int32 Item, const TCHAR* How)
{
	const Rdm::FItem* It = Rdm::Find(Item);
	if (!P || !It) { return; }
	FXGearCCRdmState& S = P->RdmS;
	float Got = 0.f;
	switch (Item)
	{
	case 0:
	case 1:
		Got = ShieldGrant(P, RdmPar(*It, 0));
		break;
	case 2:
	{
		const float Sh = RdmHgShrink(P);
		for (FHome& H : Homes) { if (H.P.Get() == P && Sh > 0.f) { H.RespawnAt -= Sh; ++S.HgUsed; ++RdmHgN; Got = Sh; } }   // 復帰の時刻を書くのは Homes の側だけ（持ち主の欄 RespawnAt はスキルの回りが写す）
		break;
	}
	default:
		break;   // 試しの行 = 記録だけ
	}
	++S.UseSeq; S.UseItem = uint8(Item + 1);
	if (RdmLogN < 800)
	{
		++RdmLogN;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 使った %s（%s）｜ 効いた量 %.2f ｜ シールド %.0f・倒れている %d・復帰まで %.2f 秒 ｜ ポーチ [%s]"),
		       MatchT(), *P->NameTag, It->Key, How, Got, P->ShieldSum(), P->bDead ? 1 : 0, P->bDead ? RespawnInOf(P) : -1.f, *PouchStr(S));
	}
}

void UXGearCCRules::RdmAddHash(AXGearCCPawn* P, int32 Amount, bool bIncome)
{
	if (!P || P->bIsDecoy) { return; }
	FXGearCCRdmState& S = P->RdmS;
	S.Hash = int32(FMath::Clamp<int64>(int64(S.Hash) + int64(Amount), 0, 9999999));
	if (bIncome) { S.In += Amount; } else { S.Rig += Amount; }
}

// 🔴 買う道は 1 本（人の長押しも、試しの口も、台本も）。返り 0 = 買えた / 1〜5 = 退けた理由
int32 UXGearCCRules::RdmBuy(AXGearCCPawn* P, int32 Item, bool bFree)
{
	if (!P || !GS) { return 2; }
	FXGearCCRdmState& S = P->RdmS;
	const Rdm::FItem* It = Rdm::Find(Item);
	const int32 Bug = RdmBugNow();
	const bool bItemOn = It && RdmItemOn(Item, P);
	const bool bCond = bItemOn && RdmCond(P, Item);
	const bool bToPouch = bItemOn && (It->Use == Rdm::UseV || (It->Use == Rdm::UseAuto && !bCond));
	int32 Why = 0;
	if (!bItemOn) { Why = 1; }
	else if ((RRi & 16) == 0 || !InPlay() || P->bIsDecoy) { Why = 2; }
	else if ((It->Flags & Rdm::FNoBuyDead) != 0 && P->bDead) { Why = 3; }
	else if (!bFree && S.Hash < RdmPrice(Item)) { Why = 4; }
	else if (bToPouch && PouchNum(S) >= Rdm::PouchMax && Bug != 3) { Why = 5; }
	if (Why != 0)
	{
		++S.Deny; S.DenyWhy = uint8(Why); ++S.DenyN[FMath::Clamp(Why, 0, 7)]; ++RdmDenyAllN;
		if (!It) { ++P->NetRdmRej; }   // 表の外の番号 = [CC-NET-REJECT] に数える（F-7）
		if (RdmLogN < 800)
		{
			++RdmLogN;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 退けた 品の番号 %d（%s）= %d %s ｜ 残高 %d・値段 %d・倒れている %d・ポーチ [%s]"),
			       MatchT(), *P->NameTag, Item, It ? It->Key : TEXT("表の外"), Why, RdmWhyStr(Why), S.Hash, RdmPrice(Item), P->bDead ? 1 : 0, *PouchStr(S));
		}
		return Why;
	}
	const int32 Price = bFree ? 0 : RdmPrice(Item);
	if (Bug != 1) { S.Hash -= Price; }
	S.Out += Price;
	++S.Bought[FMath::Clamp(Rdm::IndexOf(Item), 0, 7)]; ++RdmBuyN;
	++S.Seq; S.Last = uint8((Item + 1) | (bToPouch ? 128 : 0));
	if (RdmLogN < 800)
	{
		++RdmLogN;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 買えた %s（%d%s）→ %s ｜ 残高 %d・倒れている %d"),
		       MatchT(), *P->NameTag, It->Key, Price, bFree ? TEXT("・試しの口 = 払わない") : TEXT(""), bToPouch ? TEXT("ポーチへ") : TEXT("その場で使う"), S.Hash, P->bDead ? 1 : 0);
	}
	if (bToPouch)
	{
		const int32 N = FMath::Min(PouchNum(S), Rdm::PouchMax - 1);   // 埋まっていたら最後の口へ（陰性対照 3 の時だけ通る）
		S.Pouch[N] = uint8(Item + 1);
		++S.PouchInN;
	}
	else
	{
		++S.NowN;
		RdmApply(P, Item, TEXT("買ってその場で"));
	}
	return 0;
}

// 出来事の見張り（旗「間を待たない」= この段は砂時計だけ）: Kill() が復帰の待ちを決めた直後に呼ぶ
void UXGearCCRules::RdmOnKill(AXGearCCPawn* Target)
{
	if (!Target || Target->bIsDecoy) { return; }
	FXGearCCRdmState& S = Target->RdmS;
	S.HgUsed = 0;          // この回の待ちに効いた砂時計の数
	S.DeadT = Now();       // 倒れた時刻（下限 = 待ちの全体）
	if (RdmBugNow() == 5) { for (int32 i = 0; i < Rdm::PouchMax; ++i) { S.Pouch[i] = 0; } }
	for (int32 i = 0; i < Rdm::PouchMax; ++i)
	{
		const int32 Item = int32(S.Pouch[i]) - 1;
		if (Item < 0) { break; }
		const Rdm::FItem* It = Rdm::Find(Item);
		if (!It || It->Use != Rdm::UseAuto || (It->Flags & Rdm::FNoGap) == 0 || !RdmCond(Target, Item)) { continue; }
		PouchRemove(S, i);
		++S.AutoN; ++RdmAutoAllN;
		RdmApply(Target, Item, TEXT("倒された刻みにポーチから"));
		--i;   // 詰めた口をもう一度見る
	}
}

// V = ポーチの V の品のうち、いちばん古い「今使える」品
void UXGearCCRules::RdmUseV(AXGearCCPawn* P)
{
	FXGearCCRdmState& S = P->RdmS;
	bool bHasV = false;
	for (int32 i = 0; i < Rdm::PouchMax; ++i)
	{
		const int32 Item = int32(S.Pouch[i]) - 1;
		if (Item < 0) { break; }
		const Rdm::FItem* It = Rdm::Find(Item);
		if (!It || It->Use != Rdm::UseV) { continue; }
		bHasV = true;
		if (!InPlay() || !RdmCond(P, Item)) { continue; }
		PouchRemove(S, i);
		++S.UseVN;
		RdmApply(P, Item, TEXT("V で"));
		return;
	}
	if (bHasV)
	{
		++S.Deny; S.DenyWhy = 6; ++S.DenyN[6]; ++RdmDenyAllN;
		if (RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: V = 退けた（6 %s）｜ ポーチ [%s]・倒れている %d"), MatchT(), *P->NameTag, RdmWhyStr(6), *PouchStr(S), P->bDead ? 1 : 0); }
	}
}

// 持ち主だけの欄へ写す（変わった時だけ）。bClear = 口が途中で切られた = 欄だけ 0（規則の残高とポーチは持ったまま）
void UXGearCCRules::RdmNet(AXGearCCPawn* P, bool bClear)
{
	if (!P) { return; }
	const FXGearCCRdmState Z;
	const FXGearCCRdmState& S = bClear ? Z : P->RdmS;
	const uint32 Pk = uint32(S.Pouch[0]) | (uint32(S.Pouch[1]) << 8) | (uint32(S.Pouch[2]) << 16);
	if (P->NetSkill.Hash != S.Hash) { P->NetSkill.Hash = S.Hash; }
	if (P->NetSkill.RdmPouch != Pk) { P->NetSkill.RdmPouch = Pk; }
	if (P->NetSkill.RdmSeq != S.Seq) { P->NetSkill.RdmSeq = S.Seq; }
	if (P->NetSkill.RdmLast != S.Last) { P->NetSkill.RdmLast = S.Last; }
	if (P->NetSkill.RdmDeny != S.Deny) { P->NetSkill.RdmDeny = S.Deny; }
	if (P->NetSkill.RdmDenyWhy != S.DenyWhy) { P->NetSkill.RdmDenyWhy = S.DenyWhy; }
	if (P->NetSkill.RdmUseSeq != S.UseSeq) { P->NetSkill.RdmUseSeq = S.UseSeq; }
	if (P->NetSkill.RdmUseItem != S.UseItem) { P->NetSkill.RdmUseItem = S.UseItem; }
}

// 試合の始め（Begin）: 残高・ポーチ・印・回数を 0 に（2 試合目に前の試合の物を持ち越さない = F-4）
void UXGearCCRules::RdmBegin()
{
	bRdmCfgRead = false; bRdmStartGiven = false; RdmCfgV = 0; RdmLastSec = -1; RdmMinN = 0; RdmLogN = 0;
	RdmBuyN = 0; RdmDenyAllN = 0; RdmAutoAllN = 0; RdmHgN = 0; RdmHoldDoneN = 0; RdmHoldDeadN = 0; RdmHoldResetN = 0;
	for (FHome& H : Homes)
	{
		AXGearCCPawn* P = H.P.Get();
		if (!P) { continue; }
		P->RdmS = FXGearCCRdmState();
		P->bRdmPrevDead = P->bDead;
		if (P->Move) { P->Move->RdmMeterZero(); }
		RdmNet(P, true);
	}
	if (GS && GS->RdmCfg != 0) { GS->RdmCfg = 0; }
}

// 口 16 が試合の途中で切られた = 持ち主の欄だけ 1 度 0 に（F-8・シールドの前例と同じ）
void UXGearCCRules::RdmOff()
{
	for (FHome& H : Homes) { RdmNet(H.P.Get(), true); }
	if (GS && GS->RdmCfg != 0) { GS->RdmCfg = 0; }
	bRdmCfgRead = false;   // 🔴 監査 2 巡目 気づき 1: もう一度 入った時に、値段の組の写しと入りの秒を読み直す（前 = 写しが 0 のまま・切っていた間の入りがまとめて入った）
	UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f 口 16 が切られた = 持ち主の欄を 0 に（規則の残高とポーチは持ったまま）"), MatchT());
}

void UXGearCCRules::TickRedeem(float Dt)
{
	if (!GS) { return; }
	bRdmWasOn = true;
	const int32 Bug = RdmBugNow();
	if (!bRdmCfgRead)
	{
		// 🔴 出撃の後の最初の回り = 値段の組と試しの行を 1 回読んで留める（-ExecCmds は最初のフレームの後に走る = Begin で読むと取りこぼす）
		bRdmCfgRead = true;
		int32 Cfg = (GXGearCCRdmPrice == 1) ? 1 : 0;
		int32 Start = 0;
#if !UE_BUILD_SHIPPING
		if (GXGearCCRdmTest != 0) { Cfg |= 2; }
		Start = FMath::Max(0, GXGearCCRdmStart);
#endif
		RdmCfgV = uint8(Cfg);
		if (GS->RdmCfg != RdmCfgV) { GS->RdmCfg = RdmCfgV; }
		RdmLastSec = FMath::FloorToInt(MatchT());
		if (Start > 0 && !bRdmStartGiven) { for (FHome& H : Homes) { RdmAddHash(H.P.Get(), Start, false); } }
		bRdmStartGiven = true;   // 始めに足す額は 1 試合に 1 回（途中で切 → 入 でもう一度 足さない）
		for (FHome& H : Homes) { if (AXGearCCPawn* Pq = H.P.Get()) { if (Pq->Move) { Pq->Move->RdmReset(); } } }   // 口が切の間に溜まった数えと留めを捨てる（押したままなら 1 度 離すまで数えない）
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f ストアが入（口 %d）: 値段の組 %d（コンデンサ %d・メガコンデンサ %d・砂時計 %d）・試しの行 %d・入り %d /秒・始めに足す額 %d ｜ 長押し %d 刻み・ポーチ %d つ・間 %.1f 秒"),
		       MatchT(), RRi, RdmCfgV & 1, RdmPrice(0), RdmPrice(1), RdmPrice(2), (RdmCfgV & 2) ? 1 : 0, Rdm::IncomePerSec, Start, Rdm::HoldSteps, Rdm::PouchMax, Rdm::PouchGapSec);
	}
	// 1. 入り = 試合の時計の秒の境目ごと（得点が動く相の間・倒れていても入る）
	if (InPlay())
	{
		const int32 SecNow = FMath::FloorToInt(MatchT());
		float K = 1.f;
#if !UE_BUILD_SHIPPING
		K = FMath::Clamp(GXGearCCRdmIncomeK, 0.f, 100.f);
#endif
		const int32 Inc = FMath::RoundToInt(float(Rdm::IncomePerSec) * K);
		while (RdmLastSec < SecNow)
		{
			++RdmLastSec;
			for (FHome& H : Homes) { AXGearCCPawn* P = H.P.Get(); if (P && !P->bIsDecoy && !(Bug == 6 && P->bDead)) { RdmAddHash(P, Inc, true); } }
		}
	}
	const float Tn = Now();
	// 2. 機体ごと・試合の番号の若い順（Homes = 並べた順 = DetSerial の順）
	for (FHome& H : Homes)
	{
		AXGearCCPawn* P = H.P.Get();
		if (!P || !P->Move || P->bIsDecoy) { continue; }
		UXGearCCMovement* M = P->Move;
		FXGearCCRdmState& S = P->RdmS;
		// c: 撃破の刻みと復帰の刻みに数を 0 に戻す（離すまで数えない印は立てない = 押したままなら 0 から数え直す）
		if (P->bDead != P->bRdmPrevDead)
		{
			P->bRdmPrevDead = P->bDead;
			// 3 巡目 気づき 1: この回りまでに届いていた留めも捨てる（前の状態で満ちた長押しを、新しい状態で決めない）
			const bool bHadFull = M->RdmFullItem != 0;
			const int32 WasN = bHadFull ? M->RdmFullN : M->RdmHoldN;
			if (WasN > 0) { ++RdmHoldResetN; if (RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 長押しの数を 0 に戻した（%s・数えていた %d 刻み・満ちていた留め %d）"), MatchT(), *P->NameTag, P->bDead ? TEXT("撃破") : TEXT("復帰"), WasN, bHadFull ? 1 : 0); } }
			M->RdmHoldN = 0; M->RdmHoldGuessN = 0; M->RdmDropFull();
		}
		// 🔴 網の監査 段 4 の 2 巡目 破り 1: 刻みが留めた「満ちた」を 1 つ読む（前 = ここで RdmHoldN >= 96 を読んでいた = 読む前に離すと消えた）。「離すまで数えない」は刻みが留めた時に立てている
		if (M->RdmFullItem != 0)
		{
			const int32 Item = int32(M->RdmFullItem) - 1;
			++RdmHoldDoneN; if (P->bDead) { ++RdmHoldDeadN; }
			if (RdmLogN < 800)
			{
				++RdmLogN;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 長押しが満ちた（品の番号 %d・%d 刻み・数えなかった刻み %d・倒れている %d・入力の番号 %u）｜ 通し %d 回・倒れている間 %d 回"),
				       MatchT(), *P->NameTag, Item, M->RdmFullN, M->RdmFullGuessN, P->bDead ? 1 : 0, M->AckSeq, RdmHoldDoneN, RdmHoldDeadN);
			}
			M->RdmFullItem = 0; M->RdmFullN = 0; M->RdmFullGuessN = 0;
			RdmBuy(P, Item, false);
		}
		if (M->RdmUseEdge > 0)
		{
			M->RdmUseEdge = 0;   // 同じ回りに何度立っていても 1 回（1 回りに 1 つ）
			RdmUseV(P);
		}
		// ポーチの回りの見張り: 先頭から・条件を満たした最初の「条件で自動」の品を 1 つ（1 回りに 1 つ・前に使ってから 0.8 秒）。倒れている持ち主は「倒れている間も働く」品だけ
		if (InPlay())
		{
			for (int32 i = 0; i < Rdm::PouchMax; ++i)
			{
				const int32 Item = int32(S.Pouch[i]) - 1;
				if (Item < 0) { break; }
				const Rdm::FItem* It = Rdm::Find(Item);
				if (!It || It->Use != Rdm::UseAuto) { continue; }
				if (P->bDead && (It->Flags & Rdm::FDeadWorks) == 0) { continue; }
				const bool bNoGap = (It->Flags & Rdm::FNoGap) != 0;
				if (!bNoGap && Tn < S.AutoNextT && Bug != 2) { continue; }
				if (!RdmCond(P, Item)) { continue; }
				PouchRemove(S, i);
				++S.AutoN; ++RdmAutoAllN;
				if (!bNoGap) { S.AutoNextT = Tn + Rdm::PouchGapSec; S.LastAutoT = Tn; }
				RdmApply(P, Item, TEXT("ポーチから自動で"));
				break;
			}
			// 記録 M3: 一番安い品に届いていなかった秒（生きている・倒れているを分ける）
			int32 Cheap = MAX_int32;
			for (const Rdm::FItem& Ci : Rdm::Items) { if (RdmItemOn(Ci.Id, P)) { Cheap = FMath::Min(Cheap, RdmPrice(Ci.Id)); } }
			const bool bPoor = S.Hash < Cheap;
			if (P->bDead) { S.DeadSec += Dt; if (bPoor) { S.PoorDeadSec += Dt; } } else { S.AliveSec += Dt; if (bPoor) { S.PoorAliveSec += Dt; } }
		}
		// 3. 持ち主だけの欄へ写す
		RdmNet(P, false);
	}
	if (RdmLastSec >= 0 && RdmLastSec / 60 > RdmMinN) { RdmMinN = RdmLastSec / 60; LogRdm(TEXT("60 秒ごと")); }
}

// 記録 [CC-RDM-M]: 1 人 1 行 + まとめ 1 行（M1 入り・出・残り / M2 品ごとの買った数 / M3 届いていなかった秒の割合 / M8 使われずに残った品 / M12 埋まっていて買えなかった回数・自動で働いた回数）
void UXGearCCRules::LogRdm(const TCHAR* Why)
{
	int64 InAll = 0, OutAll = 0, LeftAll = 0; int32 PouchAll = 0, FullAll = 0, AutoAll = 0, Np = 0, ReachAll = 0, DropAll = 0, BusyAll = 0;
	for (const FHome& H : Homes)
	{
		const AXGearCCPawn* P = H.P.Get();
		if (!P || P->bIsDecoy) { continue; }
		const FXGearCCRdmState& S = P->RdmS;
		FString Bt;
		for (int32 i = 0; i < Rdm::ItemN; ++i) { Bt += FString::Printf(TEXT("%s%s %d"), i > 0 ? TEXT("・") : TEXT(""), Rdm::Items[i].Key, S.Bought[i]); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM-M] %s t=%.0f ｜ %s（チーム %d・役 %d・%s）｜ M1 入り %d・出 %d・残り %d（試しの口で足した %d）｜ M2 買った: %s ｜ M3 届いていない秒: 生きている %.1f / %.1f・倒れている %.1f / %.1f ｜ M8 ポーチに残り %d [%s] ｜ M12 埋まっていて買えない %d・自動で働いた %d・V で使った %d・その場で使った %d・ポーチへ入れた %d ｜ 退けた: 品が無い %d・今は買えない %d・倒れている %d・足りない %d・V が使えない %d"),
		       Why, MatchT(), *P->NameTag, int32(P->Team), int32(P->RoleIdx), P->IsPlayerControlled() ? TEXT("人") : TEXT("bot"), S.In, S.Out, S.Hash, S.Rig, *Bt,
		       S.PoorAliveSec, S.AliveSec, S.PoorDeadSec, S.DeadSec, PouchNum(S), *PouchStr(S), S.DenyN[5], S.AutoN, S.UseVN, S.NowN, S.PouchInN, S.DenyN[1], S.DenyN[2], S.DenyN[3], S.DenyN[4], S.DenyN[6]);
		InAll += S.In; OutAll += S.Out; LeftAll += S.Hash; PouchAll += PouchNum(S); FullAll += S.DenyN[5]; AutoAll += S.AutoN; ++Np; if (P->Move) { ReachAll += P->Move->RdmReachN; DropAll += P->Move->RdmFullDropN; BusyAll += P->Move->RdmFullBusyN; }
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-RDM-M] %s t=%.0f まとめ（口 %d・値段の組 %d）: 機体 %d ｜ 入り %lld・出 %lld・残り %lld ｜ 買えた %d 回・退けた %d 回・自動で働いた %d 回（うち砂時計が効いた %d 回）・ポーチに残り %d・埋まっていて買えない %d ｜ 長押しが満ちた %d 回（倒れている間 %d）・撃破と復帰で 0 に戻した %d 回 ｜ 刻みの数が 96 に届いた %d 回（「満ちた」+ 捨てた留め %d 回 と同じはず・留めが埋まっていて足さなかった %d 回）"),
	       Why, MatchT(), RRi, RdmCfgV & 1, Np, InAll, OutAll, LeftAll, RdmBuyN, RdmDenyAllN, RdmAutoAllN, RdmHgN, PouchAll, FullAll, RdmHoldDoneN, RdmHoldDeadN, RdmHoldResetN, ReachAll, DropAll, BusyAll);
}

// 試しの口（開発の版だけ働く）: hash <額> = 残高を足す（負で引く）/ give <鍵> = 払わずに渡す（買った時と同じ道）/ buy <鍵> = 払って買う
void UXGearCCRules::RigRdm(AXGearCCPawn* P, const FString& Verb, const FString& Arg)
{
#if !UE_BUILD_SHIPPING
	if (!P || P->bIsDecoy) { return; }
	int32 Rv = -1; int32 Item = -1;
	if (Verb == TEXT("hash")) { RdmAddHash(P, FCString::Atoi(*Arg), false); Rv = 0; }
	else if (Verb == TEXT("give") || Verb == TEXT("buy"))
	{
		for (const Rdm::FItem& It : Rdm::Items) { if (Arg == It.Key) { Item = It.Id; } }
		if (Item < 0 && Arg.IsNumeric()) { Item = FCString::Atoi(*Arg); }
		Rv = RdmBuy(P, Item, Verb == TEXT("give"));
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f リグ %s %s → %s: 返り %d ｜ 残高 %d・ポーチ [%s]・シールド %.0f・倒れている %d（口 %d）"),
	       MatchT(), *Verb, *Arg, *P->NameTag, Rv, P->RdmS.Hash, *PouchStr(P->RdmS), P->ShieldSum(), P->bDead ? 1 : 0, RRi);
#endif
}
