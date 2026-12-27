// XGearCCRedeem — RI1 段 4（DESIGN_ri1.md §4・§16.1〜§16.6・§16.17）: 財布・購入・ポーチ。🔴 サーバーだけ。
//   口 xgear.CCRi のビット 16（規則が毎回り読む値 RRi）。口 16 が切 = 試合の間はこのファイルの関数は呼ばれない（同じ種の試合が基準と文字まで同じ）。🔴 段 5c A: 出撃の前の秒読みの間だけは、口が 0 でなければ RdmPreShow と RdmNet が呼ばれる（口 16 が切なら欄は 0 のまま・口 0 = 何も呼ばれない）。
//   書くのは規則だけ（N-1）: 残高・ポーチ・復帰の時刻。上り = 入力の包みの Bits2（2 V / 4 買う長押し）+ 品の番号 1 バイト（新しい口は 0）。
//   長押しの 0.8 秒 = 運動の刻みが「本物の入力の刻み」を数え（RdmHoldN）、96 に届いた刻みで留める（RdmFullItem）。ここは留めを読んで決める（DESIGN_redeem §6.1b の a〜g・網の監査 2 巡目 破り 1）。乱数 0・手元の時計 0。
//   下り = 持ち主だけの器 NetSkill の 8 欄（残高・ポーチ・回数）と、全員に届く GameState の RdmCfg（値段の組・試しの行の入）。敵にも味方にも残高とポーチは配らない。
//   🔴 段 4b（DESIGN_ri1.md §16.18・docs/100 §18）: 枠・並び・空の 5 秒をサーバーが持つ（枠に出ていない品と空の枠の買い物を退ける = 理由 9）。砂時計 = 買った瞬間に消費・効果が残る（HgHeld・理由 7・8）。
//   下りに持ち主だけの平たい欄 2 つ（RdmSlots・RdmFx）。上りは品の番号のまま（新しい欄 0）。
#include "XGearCCRules.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearCCCfg.h"
#include "XGearCCNet.h"
#include "XGearCCBoard.h"
#include "XGearCCExt.h"
#include "XGearCCWall.h"
#include "Components/BoxComponent.h"
#include "EngineUtils.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"

using namespace XGearCC;
static_assert(XGearCC::Rdm::ItemN <= 12, "FXGearCCRdmState の Bought / UsedN の器（12）を品の表の行の数が越えた");

// 🔴 値段の組 = サーバーの口（出撃の後の最初の回りに 1 回読んで留める・出撃の前の秒読みの間は RdmPreShow が同じ式で先に配る = 段 5c A）。前 = 製品の版にも在った（§16.17 K の F-11）→ 下の段 5b A-8 で開発の版だけに
// 🔴 段 5b A-8（Rb 2026-12-27・DESIGN_ri1.md §16.20）: 値段の組の口は開発の版だけ。出荷の版 = 口を登録せず、10 倍の組（0）で固定
#if UE_BUILD_SHIPPING
static const int32 GXGearCCRdmPrice = 0;
#else
static int32 GXGearCCRdmPrice = 0;
static FAutoConsoleVariableRef CVarXGearCCRdmPrice(TEXT("xgear.CCRdmPrice"), GXGearCCRdmPrice,
	TEXT("CC RI1 段 4（サーバー・開発の版だけ = 段 5b A-8）: ストアの値段の組。0 = 10 倍の組（既定 = コンデンサ 3,000 / メガコンデンサ 8,000 / リスポーン砂時計 12,000）/ 1 = 1 倍の組（300 / 800 / 1,200）。出撃の瞬間に 1 回読み、試合の間は変えない。出荷の版 = 10 倍の組で固定"), ECVF_Default);
#endif
#if !UE_BUILD_SHIPPING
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
	TEXT("CC RI1 段 4 の台本 80 の陰性対照（サーバー・開発の版だけ）: 1 = 買っても払わない / 2 = ポーチの 0.8 秒の間を見ない / 3 = ポーチが埋まっていても買える / 4 = 砂時計の「1 回の待ちに 1 つ」を見ない / 5 = 倒されるとポーチが消える / 6 = 入りが倒れている間に止まる"
	     " / 段 4b: 7 = ポーチの見張りが、条件を満たさない品・V の品で止まる / 8 = 枠に出ていない品も買える / 9 = 買っても枠が空にならない / 10 = 砂時計の効果を持っていても買える / 11 = 5 秒を待たずに次の品が出る / 12 = 枠ごとの並びを見ない（3 枠とも全部の品の 1 本の並び）/ 13 = 並びが変わると全部の枠を頭から置き直す / 段 5b: 14 = 付け替え = 枠 2 の旗（生きている間だけ / 倒れている間だけ）を見ない（前の形 = メガコンデンサと砂時計が交互・生きていても砂時計を買える）/ 25 = 加速パネルの先読みを切る / 26 = 状態が替わっても、買った後の空の 5 秒を捨てない / 27 = 状態が替わっても「離すまで数えない」を立てない / 28 = 補修キットの「ポーチに 1 つまで」を見ない / 29 = 透明の間でもビーコンとセンサーを置ける / 30 = 規則が、刻みが受けた加速パネルの先読みをいつも退ける（退けた時の戻しを測る）/ 31 = いつも退ける + 退けた後 1 秒の歯止めを立てない（実装の監査 1 巡目 破り 1 の直す前の形 = 30 と比べる）"), ECVF_Cheat);
#endif

int32 GXGearCCFieldKeyEnd3 = 0;   // 🔴 段 5a: 手元の区画の鍵の陰性対照（XGearCCNet.h）。壊す口 23 の時だけ 1（下の TickRedeem が毎回り書く）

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
		case 7: return TEXT("砂時計の効果をもう持っている");
		case 8: return TEXT("この待ちにはもう砂時計が効いている");
		case 9: return TEXT("枠に出ていない");
		case 10: return TEXT("倒れている間だけ買える");
		case 11: return TEXT("もう 1 つ持っている");
		case 12: return TEXT("透明の間は置けない");
		default: return TEXT("?");
		}
	}
	// 持ち主だけの欄の値: 1〜64 = 品の番号 + 1 / 255 = 買った後の空（次の品を待っている）/ 0 = 品が無い（§16.18 H の F-2）
	uint32 SlotPack(const FXGearCCRdmState& S)
	{
		uint32 V = 0;
		for (int32 k = 0; k < 3; ++k) { V |= uint32(S.Slot[k] != 0 ? S.Slot[k] : (S.SlotWas[k] != 0 ? Rdm::SlotWait : uint8(0))) << (8 * k); }
		return V;
	}
	FString SlotStr(const FXGearCCRdmState& S)
	{
		FString R;
		for (int32 k = 0; k < 3; ++k)
		{
			const uint8 V = S.Slot[k] ? S.Slot[k] : S.SlotWas[k];
			const Rdm::FItem* It = V ? Rdm::Find(int32(V) - 1) : nullptr;
			R += (k > 0 ? TEXT("・") : TEXT(""));
			if (S.Slot[k]) { R += It ? It->Key : TEXT("?"); }
			else if (S.SlotWas[k]) { R += FString::Printf(TEXT("空（前 %s）"), It ? It->Key : TEXT("?")); }
			else { R += TEXT("-"); }
		}
		return R;
	}
}

// 🔴 段 5a（DESIGN_ri1.md §16.19 B・docs/100 §19 の 1）: 並びは枠ごと = 品の表の列 Slot（1〜3）がその枠で、その機体が買える品（表の順）。枠どうしで品は重ならない
//    壊す口 12 = 枠ごとの並びを見ない（3 枠とも、全部の品の 1 本の並び）
int32 UXGearCCRules::RdmLineOf(const AXGearCCPawn* P, int32 K, uint8* Line, int32 RiB) const
{
	int32 N = 0;
	const bool bAll = (RdmBugNow() == 12), bNoState = (RdmBugNow() == 14);
	// 🔴 段 5b A-2（docs/100 §20 の 1）: 旗 FAliveSlot・FDeadSlot の品は、持ち主の今の状態に合う時だけ並びに入る = 枠 2 は 生きている間 メガコンデンサ / 倒れている間 砂時計。壊す口 14 = 旗を見ない（前の形 = 交互）
	for (const Rdm::FItem& It : Rdm::Items) { if ((bAll || It.Slot == K + 1) && RdmItemOn(It.Id, P, RiB) && (bNoState || !P || Rdm::SlotStateOk(It, P->bDead))) { Line[N++] = uint8(It.Id + 1); } }
	return N;
}

// 🔴 段 4b（§16.18 B・H の F-1）→ 段 5a（§16.19 B）: 枠はサーバーが持つ。毎回り・枠ごとに
//    ① 出ている品がその枠の並びから消えた = その枠だけ片付ける ② 控えの無い空の枠 = その枠の並びの頭から、今 飛ばす品でない最初の品
//    ③ 買った後の空の枠 = 5 秒（Rdm::SlotRefillSec）の後に、その枠の並びの次の品（前の品の次から 1 周・今 飛ばす品でない最初の品。並びが 1 品 = 同じ品が戻る）。
//       出せる品が無い（並びが砂時計だけ・効果を持っている）= 待っている空のまま毎回り見直し、出せる品ができた回りに出す
//    飛ばす品 = 砂時計で、持ち主が効果を持っている間（買えない品で枠を止めない = docs/100 §19 の 1）。壊す口 14 = 飛ばさない
//    🔴 出ている品が替わるのは買った時だけ（並びが変わっても・効果が使われても、出ている品は動かない）。倒れていても・得点が動かない相でも進む
void UXGearCCRules::RdmSlotsStep(AXGearCCPawn* P)
{
	if (!P || P->bIsDecoy) { return; }
	FXGearCCRdmState& S = P->RdmS;
	const int32 Bug = RdmBugNow();
	uint8 Line[3][Rdm::ItemN]; int32 LineN[3] = { 0, 0, 0 }; int32 LineAll = 0;
	uint32 SigU = 0;
	for (int32 k = 0; k < 3; ++k)
	{
		LineN[k] = RdmLineOf(P, k, Line[k], RRi); LineAll += LineN[k];
		SigU = SigU * 131u + uint32(LineN[k]) + 7u;
		for (int32 i = 0; i < LineN[k]; ++i) { SigU = SigU * 131u + uint32(Line[k][i]); }
	}
	const int32 Sig = int32(SigU & 0x3fffffffu);   // −1 にならない（−1 = まだ見ていない）
	const bool bFirst = (S.SlotSig == -1), bLineChg = (S.SlotSig != Sig);
	S.SlotSig = Sig;
	const uint8 SkipC = 0;   // 🔴 段 5b A-2: 「砂時計の効果を持っている間は砂時計を飛ばす」（段 5a）は無くした = 生きている間の枠 2 はいつもメガコンデンサ（旗で決まる）。飛ばす品は無い
	bool bMoved = false;
	for (int32 k = 0; k < 3; ++k)
	{
		// ① 出ている品がその枠の並びから消えた = その枠だけ片付ける（控えなしの空）。壊す口 13 = 並びが変わったら全部の枠を片付ける（= 頭から置き直す = 段 4b の監査 F-1 の形）
		bool bIn = false;
		for (int32 i = 0; i < LineN[k]; ++i) { if (Line[k][i] == S.Slot[k]) { bIn = true; } }
		if (S.Slot[k] != 0 && (!bIn || (Bug == 13 && bLineChg))) { S.Slot[k] = 0; S.SlotWas[k] = 0; bMoved = true; }
		// 🔴 段 5b A-2（設計の監査 F11 a）: 買った後の空の枠で、控えの品（状態の旗つき）が並びから消えた = 状態が替わった = 控えを捨てる（空の 5 秒を持ち越さない）→ 下の ② が同じ回りに、新しい状態の品を置く。
		//    訳 = 5 秒を持ち越すと、メガコンデンサを買った直後に倒れた時、砂時計の使える窓の大半を空が食う（先の品が後ろの品を止める形）。壊す口 26 = 捨てない
		if (S.Slot[k] == 0 && S.SlotWas[k] != 0 && Bug != 26)
		{
			const Rdm::FItem* Iw = Rdm::Find(int32(S.SlotWas[k]) - 1);
			bool bWasIn = false;
			for (int32 i = 0; i < LineN[k]; ++i) { if (Line[k][i] == S.SlotWas[k]) { bWasIn = true; } }
			if (Iw && (Iw->Flags & (Rdm::FAliveSlot | Rdm::FDeadSlot)) != 0 && !bWasIn) { S.SlotWas[k] = 0; S.SlotStuck[k] = 0; ++S.SlotStateDropN; bMoved = true; }
		}
		// ② 控えの無い空の枠 = その枠の並びの頭から、今 飛ばす品でない最初の品（無ければ空のまま = 次の回りにまた見る）
		if (S.Slot[k] == 0 && S.SlotWas[k] == 0)
		{
			const uint8 C0 = Rdm::NextInSlot(Line[k], LineN[k], 0, SkipC);
			if (C0 != 0) { S.Slot[k] = C0; bMoved = true; }
		}
	}
	if (bMoved && RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 枠を置いた（%s・並び %d + %d + %d 品）= [%s]"), MatchT(), *P->NameTag, bFirst ? TEXT("初めて") : (bLineChg ? TEXT("並びが変わった") : TEXT("空いた枠")), LineN[0], LineN[1], LineN[2], *SlotStr(S)); }
	const float Tn = Now();
	for (int32 k = 0; k < 3; ++k)
	{
		if (S.Slot[k] != 0 || S.SlotWas[k] == 0 || Tn < S.SlotAt[k]) { continue; }
		const uint8 Was = S.SlotWas[k];
		const Rdm::FItem* I0 = Rdm::Find(int32(Was) - 1);
		if (LineN[k] == 0)
		{
			// その枠の並びが空になった（途中で切られた品が戻る所だった）= 空のまま・待たない
			S.SlotWas[k] = 0; S.SlotStuck[k] = 0;
			if (RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: %d 番の枠 = 並びが空になった（前 %s）= 空のまま・待たない = [%s]"), MatchT(), *P->NameTag, k + 1, I0 ? I0->Key : TEXT("?"), *SlotStr(S)); }
			continue;
		}
		const uint8 Nx = Rdm::NextInSlot(Line[k], LineN[k], Was, SkipC);
		if (Nx == 0)
		{
			// 出せる品が無い（並びが砂時計だけ・効果を持っている）= 待っている空のまま（記録は 1 回）
			if (S.SlotStuck[k] == 0 && RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: %d 番の枠 = 出せる品が無い（前 %s・砂時計の効果を持っている %d）= 待っている空のまま = [%s]"), MatchT(), *P->NameTag, k + 1, I0 ? I0->Key : TEXT("?"), int32(S.HgHeld), *SlotStr(S)); }
			S.SlotStuck[k] = 1;
			continue;
		}
		const bool bSkipped = (SkipC != 0 && Rdm::NextInSlot(Line[k], LineN[k], Was, 0) != Nx);
		if (bSkipped) { ++S.SlotSkipN; }
		S.Slot[k] = Nx; S.SlotWas[k] = 0; S.SlotStuck[k] = 0; ++S.SlotRefillN;
		if (RdmLogN < 800)
		{
			++RdmLogN;
			const Rdm::FItem* I1 = Rdm::Find(int32(Nx) - 1);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: %d 番の枠に次の品（前 %s → %s%s・決めた時刻から %.3f 秒おくれ）= [%s]"), MatchT(), *P->NameTag, k + 1, I0 ? I0->Key : TEXT("?"), I1 ? I1->Key : TEXT("?"), bSkipped ? TEXT("・砂時計を飛ばした") : TEXT(""), Tn - S.SlotAt[k], *SlotStr(S));
		}
	}
}

bool UXGearCCRules::RdmItemOn(int32 Item, const AXGearCCPawn* P, int32 RiB) const
{
	const Rdm::FItem* It = Rdm::Find(Item);
	if (!It) { return false; }
	if ((It->Flags & Rdm::FShield) != 0 && (RiB & 8) == 0) { return false; }             // 効き目がシールドの品 = 口 8 が切なら「品が無い」（F-8）
	if ((It->Flags & Rdm::FRole) != 0 && (RiB & 32) == 0) { return false; }              // 🔴 段 5a: ロール専用アイテム = 口 32 が切なら「品が無い」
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
	case 2:   // リスポーン砂時計: 倒れて待っている・この回の待ちにまだ効いていない・縮む量が在る（段 4b = 「今の待ちをその場で縮められるか」。違えば効果として持つ）
		return P->bDead && (RdmBugNow() == 4 || int32(P->RdmS.HgUsed) < FMath::RoundToInt(RdmPar(*It, 2))) && RdmHgShrink(P) > 0.001f;
	case 3:   // 🔴 段 5a 防御崩し: 生きている（倒れている間は買う道が理由 3 で退ける）
		return !P->bDead;
	case 4:   // 🔴 段 5a 補修キット: 生きている・自分の壁か天蓋が在る・残っている耐久の和 ≤ 満の和 × P0（割れた節は分母に入れない）。壊す口 15 = 満でも働く
	{
		float Hp = 0.f, Mx = 0.f;
		if (P->bDead || !RdmKitSum(P, Hp, Mx) || Mx <= 0.f) { return false; }
		return RdmBugNow() == 15 || Hp <= Mx * RdmPar(*It, 0);
	}
	case 5:   // 🔴 段 5a 加速パネル = V の品: 今 足元に置けるか（壊す口 16 = 置けなくても使う）
		return RdmCanPlace(P) || RdmBugNow() == 16;
	case 6:   // 監視センサー
	case 7:   // ノイズビーコン。🔴 段 5b A-5（docs/100 §20 の ④）: 透明の間は置けない（サーバーの欄 AltBits = ミラージュの透明も）。壊す口 29 = 透明でも置ける
		return (RdmCanPlace(P) && (!P->IsCloaked() || RdmBugNow() == 29)) || RdmBugNow() == 16;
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
	bool bKept = false;
	switch (Item)
	{
	case 0:
	case 1:
		Got = ShieldGrant(P, RdmPar(*It, 0));
		break;
	case 2:
	{
		// 🔴 段 4b（docs/100 §18 の 1）: 倒れていて今 縮められる = その場で縮める ／ そうでない（生きている・復帰の回りで縮む量が 0）= 効果として持つ（1 つまで = 買う道が確かめている）
		if (RdmCond(P, 2))
		{
			const float Sh = RdmHgShrink(P);
			for (FHome& H : Homes) { if (H.P.Get() == P && Sh > 0.f) { H.RespawnAt -= Sh; ++S.HgUsed; ++RdmHgN; Got = Sh; } }   // 復帰の時刻を書くのは Homes の側だけ（持ち主の欄 RespawnAt はスキルの回りが写す）
		}
		else
		{
			S.HgHeld = 1; bKept = true;
		}
		break;
	}
	case 3:   // 🔴 段 5a 防御崩し = 構え 6 秒（在る欄。構えの間にもう 1 つ = 残りを 6 秒に戻す・重ねない）。当てた弾の破甲は在る枝（XGearCCCombat.cpp）。技の数え UseE は進めない
		RdmBreakBuff(P); Got = Skill::BreakBuffSec;
		break;
	case 4:   // 🔴 段 5a 補修キット（半径は無い = 自分の物の全部）
		Got = RdmKitApply(P, RdmPar(*It, 1), RdmPar(*It, 2));
		break;
	case 5:   // 🔴 段 5a 加速パネル
		RdmPlacePanel(P); Got = 1.f;
		break;
	case 6:   // 🔴 段 5a 監視センサー = 区画の種類 10（半径 P0・秒 P1・耐久 P2）
		RdmPlaceField(P, 10, RdmPar(*It, 0), RdmPar(*It, 1), RdmPar(*It, 2), RdmBugNow() == 17); Got = RdmPar(*It, 1);
		break;
	case 7:   // 🔴 段 5a ノイズビーコン = 区画の種類 9
		RdmPlaceField(P, 9, RdmPar(*It, 0), RdmPar(*It, 1), RdmPar(*It, 2), RdmBugNow() == 17); Got = RdmPar(*It, 1);
		break;
	default:
		break;   // 試しの行 = 記録だけ
	}
	if ((It->Flags & Rdm::FRole) != 0) { S.LastRoleUseT = Now(); }
	if (bKept)
	{
		// 効果として持った = まだ使っていない（使った回数は、倒された刻みに効いた時に進める）
		if (RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: %s の効果を持った（%s）｜ 倒れている %d・復帰まで %.2f 秒"), MatchT(), *P->NameTag, It->Key, How, P->bDead ? 1 : 0, P->bDead ? RespawnInOf(P) : -1.f); }
		return;
	}
	++S.UseSeq; S.UseItem = uint8(Item + 1);
	++S.UsedN[FMath::Clamp(Rdm::IndexOf(Item), 0, 11)];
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

// 🔴 買う道は 1 本（人の長押しも、試しの口も、台本も）。返り 0 = 買えた / 1〜9 = 退けた理由
//    🔴 段 4b（DESIGN_ri1.md §16.18 B・H の F-5）: Flags = Rdm::BuyFree（払わない）| Rdm::BuyNoSlot（枠を見ない = 試しの口 give と、規則の台本の「効き目とポーチ」の手だけ）。
//       人の長押し・bot は 0 = 枠に出ている品だけ買える・買うと枠が 5 秒 空。出荷の版は BuyNoSlot を読まない（コンパイルで偽）
int32 UXGearCCRules::RdmBuy(AXGearCCPawn* P, int32 Item, int32 Flags)
{
	if (!P || !GS) { return 2; }
	const bool bFree = (Flags & Rdm::BuyFree) != 0;
#if !UE_BUILD_SHIPPING
	const bool bNoSlot = (Flags & Rdm::BuyNoSlot) != 0;
#else
	const bool bNoSlot = false;
#endif
	FXGearCCRdmState& S = P->RdmS;
	const Rdm::FItem* It = Rdm::Find(Item);
	const int32 Bug = RdmBugNow();
	int32 SlotK = -1;
	for (int32 k = 0; k < 3; ++k) { if (It && S.Slot[k] == uint8(Item + 1)) { SlotK = k; break; } }
	const bool bItemOn = It && RdmItemOn(Item, P, RRi);
	const bool bCond = bItemOn && RdmCond(P, Item);
	const bool bToPouch = bItemOn && (It->Use == Rdm::UseV || (It->Use == Rdm::UseAuto && !bCond));
	bool bKitHave = false;   // 🔴 段 5b A-3: ポーチに補修キットがもう在る
	for (int32 i = 0; i < Rdm::PouchMax; ++i) { if (S.Pouch[i] == uint8(4 + 1)) { bKitHave = true; } }
	int32 Why = 0;
	if (!bItemOn) { Why = 1; }
	else if ((RRi & 16) == 0 || !InPlay() || P->bIsDecoy) { Why = 2; }
	else if (!bNoSlot && SlotK < 0 && Bug != 8) { Why = 9; }
	else if ((It->Flags & Rdm::FNoBuyDead) != 0 && P->bDead) { Why = 3; }
	else if ((It->Flags & Rdm::FDeadSlot) != 0 && !P->bDead && Bug != 14) { Why = 10; }   // 🔴 段 5b A-2: 砂時計 = 倒れている間だけ買える（生きている間は枠に出ない = 上の理由 9。枠を見ない試しの道でもここで退ける）
	else if ((It->Flags & Rdm::FKeep) != 0 && S.HgHeld != 0 && Bug != 10) { Why = 7; }
	else if ((It->Flags & Rdm::FKeep) != 0 && P->bDead && int32(S.HgUsed) >= FMath::RoundToInt(RdmPar(*It, 2)) && Bug != 4) { Why = 8; }
	else if (Item == 4 && bToPouch && bKitHave && Bug != 28) { Why = 11; }   // 🔴 段 5b A-3（docs/100 §20 の ②）: 補修キットはポーチに 1 つまで（条件を満たしていればその場で働く = ポーチの 1 つはそのまま）
	else if (!bFree && S.Hash < RdmPrice(Item)) { Why = 4; }
	else if (bToPouch && PouchNum(S) >= Rdm::PouchMax && Bug != 3) { Why = 5; }
	if (Why != 0)
	{
		++S.Deny; S.DenyWhy = uint8(Why); ++S.DenyN[FMath::Clamp(Why, 0, Rdm::WhyCap - 1)]; ++RdmDenyAllN;
		if (!It) { ++P->NetRdmRej; }   // 表の外の番号 = [CC-NET-REJECT] に数える（F-7）
		if (RdmLogN < 800)
		{
			++RdmLogN;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 退けた 品の番号 %d（%s）= %d %s ｜ 残高 %d・値段 %d・倒れている %d・ポーチ [%s]・枠 [%s]・砂時計の効果 %d"),
			       MatchT(), *P->NameTag, Item, It ? It->Key : TEXT("表の外"), Why, RdmWhyStr(Why), S.Hash, RdmPrice(Item), P->bDead ? 1 : 0, *PouchStr(S), *SlotStr(S), int32(S.HgHeld));
		}
		return Why;
	}
	// 🔴 段 4b: 買えた = その品が出ている枠を空に（5 秒の後に次の品）。枠を見ない道（Flags 2）は枠に触らない
	if (!bNoSlot && SlotK >= 0 && Bug != 9)
	{
		S.Slot[SlotK] = 0; S.SlotWas[SlotK] = uint8(Item + 1); S.SlotAt[SlotK] = Now() + (Bug == 11 ? 0.f : Rdm::SlotRefillSec); ++S.SlotBuyN;
	}
	const int32 Price = bFree ? 0 : RdmPrice(Item);
	if (Bug != 1) { S.Hash -= Price; }
	S.Out += Price;
	++S.Bought[FMath::Clamp(Rdm::IndexOf(Item), 0, 11)]; ++RdmBuyN;
	++S.Seq; S.Last = uint8((Item + 1) | (bToPouch ? 128 : 0));
	if (RdmLogN < 800)
	{
		++RdmLogN;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 買えた %s（%d%s%s）→ %s ｜ 残高 %d・倒れている %d・枠 [%s]"),
		       MatchT(), *P->NameTag, It->Key, Price, bFree ? TEXT("・試しの口 = 払わない") : TEXT(""), bNoSlot ? TEXT("・枠を見ない") : TEXT(""), bToPouch ? TEXT("ポーチへ") : TEXT("その場で使う"), S.Hash, P->bDead ? 1 : 0, *SlotStr(S));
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
// 🔴 段 5a C（DESIGN_ri1.md §16.19 F）: bot の回す役（XGearCCBots.cpp）の口。人と同じ買う道（旗 0 = 枠・5 秒・残高・ポーチ・倒れている間の決まりを通る）と V の道へ渡すだけ
void UXGearCCRules::RdmSyncBug()
{
	const uint8 Bg = uint8((RdmBugNow() == 22 ? 1 : 0) | (RdmBugNow() == 24 ? 2 : 0));
	UXGearCCMovement::RdmResetBug = Bg;
	UXGearCCMovement::PanVBug = (RdmBugNow() == 25) ? 1 : 0;   // 🔴 段 5b A-1: 壊す口 25 = 加速パネルの先読みを切る（機体が bPanVOn に読む）
}

void UXGearCCRules::BotStore(AXGearCCPawn* P, int32 BuyItem, bool bUseV)
{
	if (!P || P->bIsDecoy || P->IsPlayerControlled() || (RRi & 32) == 0) { return; }
	if (BuyItem >= 0) { RdmBuy(P, BuyItem, 0); }
	if (bUseV) { RdmUseV(P); }
}

void UXGearCCRules::RdmOnKill(AXGearCCPawn* Target, AXGearCCPawn* From)
{
	if (!Target || Target->bIsDecoy) { return; }
	FXGearCCRdmState& S = Target->RdmS;
	// 記録 M11: 専用アイテムを使ってから 10 秒の内の撃破・被撃破（数えるだけ = 規則を変えない）
	if (Now() - S.LastRoleUseT <= 10.f) { ++S.DeathAfterUse; }
	if (From && From != Target && !From->bIsDecoy) { FXGearCCRdmState& Sf = From->RdmS; if (Now() - Sf.LastRoleUseT <= 10.f) { ++Sf.KillAfterUse; } }
	S.HgUsed = 0;          // この回の待ちに効いた砂時計の数
	S.DeadT = Now();       // 倒れた時刻（下限 = 待ちの全体）
	if (RdmBugNow() == 5) { for (int32 i = 0; i < Rdm::PouchMax; ++i) { S.Pouch[i] = 0; } }
	// 🔴 段 4b（docs/100 §18 の 1）: 持っていた砂時計の効果 = この待ちに効く（縮む量が在る時だけ。待ちが下限より短ければ持ったまま）
	if (S.HgHeld != 0 && RdmCond(Target, 2))
	{
		S.HgHeld = 0;
		RdmApply(Target, 2, TEXT("倒された刻みに、持っていた効果から"));
	}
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
void UXGearCCRules::RdmUseV(AXGearCCPawn* P, bool bSkipPan)
{
	FXGearCCRdmState& S = P->RdmS;
	bool bHasV = false, bCloakNo = false;
	for (int32 i = 0; i < Rdm::PouchMax; ++i)
	{
		const int32 Item = int32(S.Pouch[i]) - 1;
		if (Item < 0) { break; }
		const Rdm::FItem* It = Rdm::Find(Item);
		if (!It || It->Use != Rdm::UseV) { continue; }
		bHasV = true;
		if (bSkipPan && Item == 5) { continue; }   // 🔴 段 5b A-1: 加速パネルは刻みの先読みの道が置く（この押しを刻みが受けなかった = 置けない所・0.5 秒の内）= ここでは使わない
		if (!InPlay() || !RdmCond(P, Item))
		{
			if ((Item == 6 || Item == 7) && InPlay() && P->IsCloaked() && RdmCanPlace(P)) { bCloakNo = true; }   // 🔴 段 5b A-5: 退けた元が透明だけ（場所は置ける）
			continue;
		}
		PouchRemove(S, i);
		++S.UseVN;
		RdmApply(P, Item, TEXT("V で"));
		return;
	}
	if (bHasV)
	{
		const int32 Wv = bCloakNo ? 12 : 6;   // 🔴 段 5b A-5: 理由 12「透明の間は置けない」（品はポーチに残る）
		++S.Deny; S.DenyWhy = uint8(Wv); ++S.DenyN[Wv]; ++RdmDenyAllN;
		if (RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: V = 退けた（%d %s）｜ ポーチ [%s]・倒れている %d・透明 %d"), MatchT(), *P->NameTag, Wv, RdmWhyStr(Wv), *PouchStr(S), P->bDead ? 1 : 0, P->IsCloaked() ? 1 : 0); }
	}
}

// 🔴 段 5b A-1（DESIGN_ri1.md §16.20 A-1・J の F2）: 運動の刻み（PanVStep）が受けた V の加速パネルを、規則が確かめる。
//    確かめ = 得点が動く相・生きている・ポーチに加速パネルが在る・押した刻みの位置（PanOwnX / Y）が置ける所（PlaceWhy = 表 + 下に床 + 動く物の上でない）。
//    通る = ポーチから消す・チームの上限・押した刻みの位置と向きに 1 枚 ／ 退ける = Q の取り消しと同じ道 + 理由 6。壊す口 16 = 置けなくても使う（V の道と同じ口）
void UXGearCCRules::RdmPanFromStep(AXGearCCPawn* P)
{
	if (!P || !P->Move) { return; }
	UXGearCCMovement* M = P->Move;
	FXGearCCRdmState& S = P->RdmS;
	const Rdm::FItem* It = Rdm::Find(5);
	int32 At = -1;
	for (int32 i = 0; i < Rdm::PouchMax; ++i) { if (S.Pouch[i] == uint8(5 + 1)) { At = i; break; } }
	const FVector L(M->PanOwnX, M->PanOwnY, P->GetActorLocation().Z);
	const TCHAR* Why = nullptr;
	if (!It) { Why = TEXT("品が無い"); }
	else if (!InPlay()) { Why = TEXT("得点が動かない相"); }
	else if (P->bDead) { Why = TEXT("倒れている"); }
	else if (At < 0) { Why = TEXT("ポーチに加速パネルが無い"); }
	else if (RdmBugNow() == 30 || RdmBugNow() == 31) { Why = TEXT("壊す口 30・31 = 規則が先読みを退ける（退けた時の戻しを測る）"); }
	else if (RdmBugNow() != 16) { Why = PlaceWhy(P, L); }
	if (Why)
	{
		RdmPanelStepCancel(P);
		// 🔴 段 5b（実装の監査 1 巡目 破り 1 = N-8）: 退けた後 1 秒は刻みが受けない（下の「PanStock を書く所」が 0 のままにする）。無いと、規則だけが退ける所で V を押し直すたびに入りの蹴りだけ貰える（Q の道の監査 4 破-1 と同じ形）。
		//    Q の再使用の欄 PanCdT は使わない（Q を使った後の 120 秒の間 V が止まる）。壊す口 31 = 立てない（直す前の形）
		if (RdmBugNow() != 31) { S.PanRejUntil = Now() + Tune::PanelRejectCdSec; }
		++S.Deny; S.DenyWhy = 6; ++S.DenyN[6]; ++RdmDenyAllN;
		if (RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: V = 刻みが受けた加速パネルを退けた（%s）= 取り消し・理由 6 ｜ ポーチ [%s]・倒れている %d ｜ 通し 置いた %d・退けた %d ｜ 盤面 (%.2f, %.2f)・前向きの速さ %.2f m/s"), MatchT(), *P->NameTag, Why, *PouchStr(S), P->bDead ? 1 : 0, RdmPanVN, RdmPanVRejN, P->MapXY().X, P->MapXY().Y, M->FwdSpeedMps); }
		return;
	}
	PouchRemove(S, At);
	++S.UseVN;
	RdmPanelStepPlace(P);
	if ((It->Flags & Rdm::FRole) != 0) { S.LastRoleUseT = Now(); }
	++S.UseSeq; S.UseItem = uint8(5 + 1);
	++S.UsedN[FMath::Clamp(Rdm::IndexOf(5), 0, 11)];
	if (RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 使った %s（V で・刻みの先読み）｜ ポーチ [%s] ｜ 通し 置いた %d・退けた %d"), MatchT(), *P->NameTag, It->Key, *PouchStr(S), RdmPanVN, RdmPanVRejN); }
}

// 🔴 段 5a（DESIGN_ri1.md §16.19 D-3・D-4）: 置く物を今 足元に置けるか = 加速パネルの Q の道（TryPlacePanel）と同じ確かめ。3 つの置く物（加速パネル・センサー・ビーコン）が同じ関数を読む
bool UXGearCCRules::RdmCanPlace(const AXGearCCPawn* P) const
{
	if (!P || P->bDead || !P->Move || P->Move->bFlying || P->Move->bDropping || !GetWorld()) { return false; }
	return PlaceWhy(P, P->GetActorLocation()) == nullptr;   // 🔴 段 5b A-6: 置ける場所の式は 1 か所
}

// 🔴 段 5b A-6（DESIGN_ri1.md §16.20）: 置ける場所の式（1 か所）。表だけの部分 = XGearCCExt::PlaceTableOk（運動の刻みと同じ関数）+ 下に床が在る + 動く物の上でない。
//    生きている・地上 は呼ぶ側が見る（Q の道 = 運動の刻み / 品 = RdmCanPlace）。返り = 置けない理由の字（記録用）/ 置ける = nullptr
const TCHAR* UXGearCCRules::PlaceWhy(const AXGearCCPawn* P, const FVector& L) const
{
	if (!GetWorld()) { return TEXT("世界が無い"); }
	if (!XGearCCExt::PlaceTableOk(L)) { return XGearCCExt::HatchAt(UXGearCCBoard::WorldToMap(L), 0.f) >= 0 ? TEXT("落とし口の上") : TEXT("可動橋・橋の倒れる先"); }
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCPlaceFloor), false, P);
	if (!GetWorld()->LineTraceSingleByChannel(H, L, L - FVector(0.f, 0.f, 400.f), ECC_Visibility, Q)) { return TEXT("下に床が無い"); }
	if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return TEXT("動く物の上"); }
	return nullptr;
}

// 🔴 段 5a（§16.19 D-4）: 置く物の弾の当たり = 敵チームの弾だけが「置いた点の上 0.8 m・半径 0.9 m の球」で止まる（ドームの球の面と同じ式・効きの半径 Fd.R ではない）。
//    球の中から撃った弾は止めない。壊す口 18 = 味方の弾でも止まる
int32 UXGearCCRules::RdmDeployBallHit(const FVector& A, FVector& B2, int32 ShotTeam) const
{
	if (!GS) { return INDEX_NONE; }
	int32 Best = INDEX_NONE;
	const float Rc = Rdm::DeployBallRM * 100.f;
	for (int32 f = 0; f < GS->Fields.Num(); ++f)
	{
		const FXGearCCField& Fd = GS->Fields[f];
		if ((Fd.Kind != 9 && Fd.Kind != 10) || (int32(Fd.Team) == ShotTeam && RdmBugNow() != 18) || Now() >= Fd.EndTime) { continue; }
		const FVector Cc = FVector(Fd.Pos) + FVector(0.f, 0.f, Rdm::DeployBallUpM * 100.f);
		const FVector Mv = A - Cc, Dv = B2 - A;
		const float Cq = float(Mv.SizeSquared()) - Rc * Rc;
		if (Cq <= 0.f) { continue; }
		const float Aq = float(Dv.SizeSquared()), Bq = float(FVector::DotProduct(Mv, Dv));
		const float Disc = Bq * Bq - Aq * Cq;
		if (Aq < 1.f || Disc < 0.f) { continue; }
		const float Tq = (-Bq - FMath::Sqrt(Disc)) / Aq;
		if (Tq >= 0.f && Tq <= 1.f) { B2 = A + Dv * Tq; Best = f; }
	}
	return Best;
}

// 🔴 段 5a（§16.19 D-4）: 監視センサー = 見る側のチームの区画 10 の範囲（水平の距離 ≤ 半径・高さの差 ≤ 6 m）の内に居る敵（透明でない）を「見えている敵」に数える。見通しは見ない。
//    分身と本体を分ける条件は書かない。配る先は呼ぶ側（TickSpotted）の味方だけの器のまま。壊す口 19 = 透明も映す
FORCENOINLINE bool UXGearCCRules::RdmSensorSees(int32 Team, const AXGearCCPawn* E)
{
	if (!GS || !E) { return false; }
	if (E->IsCloaked() && RdmBugNow() != 19) { return false; }
	const FVector Pe = E->GetActorLocation();
	for (const FXGearCCField& Fd : GS->Fields)
	{
		if (Fd.Kind != 10 || int32(Fd.Team) != Team || Now() >= Fd.EndTime) { continue; }
		const FVector Pc(Fd.Pos);
		if (FVector::DistSquared2D(Pe, Pc) <= FMath::Square(Fd.R * 100.f) && FMath::Abs(float(Pe.Z - Pc.Z)) <= Rdm::DeployZM * 100.f) { ++RdmSenSeenN; return true; }
	}
	return false;
}

// 🔴 段 5a（§16.19 D-5）: 機体が敵チームのノイズビーコン（区画 9）の範囲の内に居るか（センサーと同じ距離の式）
bool UXGearCCRules::RdmInFoeBeacon(const AXGearCCPawn* P) const
{
	if (!GS || !P) { return false; }
	const FVector Pe = P->GetActorLocation();
	for (const FXGearCCField& Fd : GS->Fields)
	{
		if (Fd.Kind != 9 || int32(Fd.Team) == P->Team || Now() >= Fd.EndTime) { continue; }
		const FVector Pc(Fd.Pos);
		if (FVector::DistSquared2D(Pe, Pc) <= FMath::Square(Fd.R * 100.f) && FMath::Abs(float(Pe.Z - Pc.Z)) <= Rdm::DeployZM * 100.f) { return true; }
	}
	return false;
}

// 持ち主だけの欄へ写す（変わった時だけ）。bClear = 口が途中で切られた = 欄だけ 0（規則の残高とポーチは持ったまま）
void UXGearCCRules::RdmNet(AXGearCCPawn* P, bool bClear, uint32 PreSlots)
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
	// 🔴 段 4b: 枠の中身と砂時計の効果（持ち主だけ）。ビット 2 = 倒れていて、この回の待ちにもう効いている（= 今は買えない）
	const uint32 Sl = (PreSlots != 0) ? PreSlots : SlotPack(S);   // 🔴 段 5c A: 出撃の前 = 規則が初めに置く枠（規則の控え S はまだ空）
	const Rdm::FItem* Hg = Rdm::Find(2);
	const uint8 Fx = bClear ? uint8(0) : uint8((S.HgHeld != 0 ? 1 : 0) | ((P->bDead && Hg && int32(S.HgUsed) >= FMath::RoundToInt(RdmPar(*Hg, 2))) ? 2 : 0) | (S.bJam ? 4 : 0));   // 🔴 段 5a: ビット 4 = 敵のノイズビーコンの中（読み手は & 3 と & 4 で分ける）
	if (P->NetSkill.RdmSlots != Sl) { P->NetSkill.RdmSlots = Sl; }
	if (P->NetSkill.RdmFx != Fx) { P->NetSkill.RdmFx = Fx; }
}

// 値段の組 = サーバーの口（出撃の前の見せる枠と、ストアの最初の回りが同じ式を読む）
int32 UXGearCCRules::RdmCfgWant() const { return (GXGearCCRdmPrice == 1) ? 1 : 0; }

// 🔴 RI1 段 5c A（DESIGN_ri1.md §16.21 B・Rb 2026-12-27）: 出撃の前の秒読みの間 = 規則が初めに置く枠（その枠の並びの頭 = RdmSlotsStep の ② と同じ式）を、持ち主だけの欄へ先に見せる。
//    規則の控え RdmS（枠・残高・ポーチ）は触らない = 出撃の後の置き方・入りの始まりは前と同じ・bot の目（控えだけを読む）には見えない。
//    口 16 が切（Ri = 0 を含む）= 欄と値段の組を 0 に。ロールの選び直しと途中で入った人は、次の回りにここが書く
int32 UXGearCCRules::RdmPreShow(int32 Ri)
{
	if (!GS) { return 0; }
	const bool bShow = (Ri & 16) != 0;
	const uint8 Cfg = bShow ? uint8(RdmCfgWant()) : uint8(0);
	if (GS->RdmCfg != Cfg) { GS->RdmCfg = Cfg; }
	int32 N = 0;
	for (FHome& H : Homes)
	{
		AXGearCCPawn* P = H.P.Get();
		if (!P || P->bIsDecoy) { continue; }
		uint32 V = 0;
		for (int32 k = 0; bShow && k < 3; ++k)
		{
			uint8 Line[Rdm::ItemN];
			const int32 Ln = RdmLineOf(P, k, Line, Ri);
			V |= uint32(Rdm::NextInSlot(Line, Ln, 0, 0)) << (8 * k);
		}
		RdmNet(P, !bShow, V);
		if (P->NetSkill.RdmSlots != 0) { ++N; }   // 書いた後の欄を読み返す（記録の行に出す）
	}
	return N;
}

// 試合の始め（Begin）: 残高・ポーチ・印・回数を 0 に（2 試合目に前の試合の物を持ち越さない = F-4）
void UXGearCCRules::RdmBegin()
{
	bRdmCfgRead = false; bRdmStartGiven = false; RdmCfgV = 0; RdmLastSec = -1; RdmMinN = 0; RdmLogN = 0;
	RdmBuyN = 0; RdmDenyAllN = 0; RdmAutoAllN = 0; RdmHgN = 0; RdmHoldDoneN = 0; RdmHoldDeadN = 0; RdmHoldResetN = 0;
	RdmKitN = 0; RdmKitWalls = 0; RdmKitDomes = 0; RdmKitHp = 0.f; RdmKitSecAdded = 0.f; RdmDepHits = 0; RdmSenSeenN = 0; RdmPanN = 0; RdmBrkN = 0; RdmDepMax = 0; RdmPanVN = 0; RdmPanVRejN = 0; RdmStateRelN = 0;
	for (int32 i = 0; i < 2; ++i) { RdmDepPlaced[i] = 0; RdmDepBroken[i] = 0; RdmDepReplaced[i] = 0; }
	for (FHome& H : Homes)
	{
		AXGearCCPawn* P = H.P.Get();
		if (!P) { continue; }
		P->RdmS = FXGearCCRdmState();
		if (P->Move && P->Move->PanStock != 0) { P->Move->PanStock = 0; }   // 🔴 実装の監査 2 巡目 後で 4: 同じ世界の 2 試合目に、前の試合の数を最初の回りまで残さない（違う時だけ書く = 口 0 では触らない）
		P->bRdmPrevDead = P->bDead;
		if (P->Move) { P->Move->RdmMeterZero(); }
		RdmNet(P, true);
	}
	if (GS && GS->RdmCfg != 0) { GS->RdmCfg = 0; }
}

// 口 16 が試合の途中で切られた = 持ち主の欄だけ 1 度 0 に（F-8・シールドの前例と同じ）
void UXGearCCRules::RdmOff()
{
	for (FHome& H : Homes) { RdmNet(H.P.Get(), true); if (AXGearCCPawn* Pz = H.P.Get()) { if (Pz->Move && Pz->Move->PanStock != 0) { Pz->Move->PanStock = 0; } } }   // 🔴 実装の監査 2 巡目 後で 4: 口 16 を切った = 先読みの数も 0（入れ直した時に前の数を残さない）
	if (GS && GS->RdmCfg != 0) { GS->RdmCfg = 0; }
	bRdmCfgRead = false;   // 🔴 監査 2 巡目 気づき 1: もう一度 入った時に、値段の組の写しと入りの秒を読み直す（前 = 写しが 0 のまま・切っていた間の入りがまとめて入った）
	UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f 口 16 が切られた = 持ち主の欄を 0 に（規則の残高とポーチは持ったまま）"), MatchT());
}

void UXGearCCRules::TickRedeem(float Dt)
{
	if (!GS) { return; }
	bRdmWasOn = true;
	const int32 Bug = RdmBugNow();
	const bool bFirstRound = !bRdmCfgRead && !bRdmStartGiven;   // 🔴 段 5c A: その試合で枠を初めて置く回り = 秒読みの間に見せた枠と比べる（証人の行。途中で切 → 入 の回りは数えない）
	int32 PreSame = 0, PreDiff = 0, PreNone = 0; FString PreBad;
#if !UE_BUILD_SHIPPING
	RdmSyncBug();   // 🔴 段 5a D: 壊す口 22・24 が試合の途中で入っても、次の数え直し（役の替わり・予測の始まり）が読む前に写す（開発の版だけ・出荷の版の欄は 0 のまま）
#endif
	if (!bRdmCfgRead)
	{
		// 🔴 出撃の後の最初の回り = 値段の組と始めに足す額を 1 回読んで留める（-ExecCmds は最初のフレームの後に走る = Begin で読むと取りこぼす）。値段の組の写しは、秒読みの間に RdmPreShow が同じ式で先に配っている（段 5c A）
		bRdmCfgRead = true;
		const int32 Cfg = RdmCfgWant();
		int32 Start = 0;
#if !UE_BUILD_SHIPPING
		Start = FMath::Max(0, GXGearCCRdmStart);
#endif
		RdmCfgV = uint8(Cfg);
		if (GS->RdmCfg != RdmCfgV) { GS->RdmCfg = RdmCfgV; }
		RdmLastSec = FMath::FloorToInt(MatchT());
		if (Start > 0 && !bRdmStartGiven) { for (FHome& H : Homes) { RdmAddHash(H.P.Get(), Start, false); } }
		if (!bRdmStartGiven) { for (FHome& H : Homes) { if (AXGearCCPawn* Pq = H.P.Get()) { FXGearCCRdmState& Sq = Pq->RdmS; for (int32 k = 0; k < 3; ++k) { Sq.Slot[k] = 0; Sq.SlotWas[k] = 0; Sq.SlotAt[k] = 0.f; } Sq.SlotSig = -1; } } }   // 🔴 段 4b: ここで並びが決まる（規則の枠は RdmBegin が 0 にしたまま = 0 を 0 にするだけ。🔴 段 5c A: 秒読みの間は、規則の枠は置かず、持ち主の欄へ見せるだけ = RdmPreShow）
		bRdmStartGiven = true;   // 始めに足す額は 1 試合に 1 回（途中で切 → 入 でもう一度 足さない）
		RdmSyncBug();
		for (FHome& H : Homes) { if (AXGearCCPawn* Pq = H.P.Get()) { if (Pq->Move) { Pq->Move->RdmReset(); Pq->RdmS.PanVSeen = Pq->Move->PanVStarts; } } }   // 口が切の間に溜まった数えと留めを捨てる（押したままなら 1 度 離すまで数えない）。🔴 段 5b A-1: 刻みが受けた V の数も今の値から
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
	GXGearCCFieldKeyEnd3 = (RdmBugNow() == 23) ? 1 : 0;
	// 2. 機体ごと・試合の番号の若い順（Homes = 並べた順 = DetSerial の順）
	for (FHome& H : Homes)
	{
		AXGearCCPawn* P = H.P.Get();
		if (!P || !P->Move || P->bIsDecoy) { continue; }
		UXGearCCMovement* M = P->Move;
		FXGearCCRdmState& S = P->RdmS;
		// 🔴 段 5a（設計の監査 7）: ロールが替わった回り = ポーチの「今のロールが買えない専用アイテム」を払い戻して消す（払って何も得ない道を作らない・ポーチの口を塞がない）
		if (S.RoleWas != uint8(P->RoleIdx))
		{
			if (S.RoleWas != 255)
			{
				for (int32 i = 0; i < Rdm::PouchMax; ++i)
				{
					const Rdm::FItem* Ri0 = (S.Pouch[i] != 0) ? Rdm::Find(int32(S.Pouch[i]) - 1) : nullptr;
					if (!Ri0 || (Ri0->Flags & Rdm::FRole) == 0 || ((Ri0->RoleMask >> FMath::Clamp(int32(P->RoleIdx), 0, 7)) & 1) != 0) { continue; }
					const int32 Back = RdmPrice(Ri0->Id);
					S.Hash += Back; S.Out -= Back; ++S.RoleDropN; S.RoleRefund += Back;
					UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: ロールが替わった（%d → %d）= ポーチの %s を払い戻して消した（%d）｜ 残高 %d"), MatchT(), *P->NameTag, int32(S.RoleWas), int32(P->RoleIdx), Ri0->Key, Back, S.Hash);
					PouchRemove(S, i); --i;
				}
			}
			S.RoleWas = uint8(P->RoleIdx);
		}
		RdmSlotsStep(P);   // 🔴 段 4b: 枠を置く・空の枠に次の品（満ちた留めを読む前 = この回りの買い物は、この回りの枠で決める）
		if (bFirstRound)
		{
			const uint32 Shown = P->NetSkill.RdmSlots, Placed = SlotPack(S);   // 欄はまだ書いていない（下の 3 で写す）= 秒読みの間に見せた物のまま
			if (Shown == 0) { ++PreNone; }
			else if (Shown == Placed) { ++PreSame; }
			else { ++PreDiff; PreBad += FString::Printf(TEXT(" %s 見せた %06x / 置いた %06x"), *P->NameTag, Shown, Placed); }
		}
		// c: 撃破の刻みと復帰の刻みに数を 0 に戻す（離すまで数えない印は立てない。留めが在れば捨てて印も解く = 押したままなら 0 から数え直す / 留めがもう読まれていれば印は残る = 押し直し）
		if (P->bDead != P->bRdmPrevDead)
		{
			P->bRdmPrevDead = P->bDead;
			// 3 巡目 気づき 1: この回りまでに届いていた留めも捨てる（前の状態で満ちた長押しを、新しい状態で決めない）
			const bool bHadFull = M->RdmFullItem != 0;
			const int32 WasN = bHadFull ? M->RdmFullN : M->RdmHoldN;
			const uint8 HeldC = bHadFull ? M->RdmFullItem : ((M->RdmHoldN > 0) ? M->RdmHoldItem : uint8(0));   // 🔴 段 5b A-2: 状態が替わる前に数えていた・留めていた品（品の番号 + 1・0 = 無い）
			if (WasN > 0) { ++RdmHoldResetN; if (RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 長押しの数を 0 に戻した（%s・数えていた %d 刻み・満ちていた留め %d）"), MatchT(), *P->NameTag, P->bDead ? TEXT("撃破") : TEXT("復帰"), WasN, bHadFull ? 1 : 0); } }
			M->RdmHoldN = 0; M->RdmHoldGuessN = 0; M->RdmDropFull();
			// 🔴 段 5b A-2（設計の監査 F11 b）: 枠 2 は状態が替わると指の下で品が替わる（メガコンデンサ 8,000 ⇄ 砂時計 12,000）= その品を数えていた・留めていた時は「離すまで数えない」（押し直し）。枠 1・3 は今のまま（品が替わらない = 0 から数え直す）。壊す口 27 = 立てない
			const Rdm::FItem* Hi = (HeldC != 0) ? Rdm::Find(int32(HeldC) - 1) : nullptr;
			if (Hi && (Hi->Flags & (Rdm::FAliveSlot | Rdm::FDeadSlot)) != 0 && Bug != 27)
			{
				M->bRdmNeedRel = true; M->RdmRelItem = 0; ++RdmStateRelN;
				if (RdmLogN < 800) { ++RdmLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: %s で枠 2 の品が替わる = 数えていた %s は「離すまで数えない」（押し直し）｜ 通し %d 回"), MatchT(), *P->NameTag, P->bDead ? TEXT("撃破") : TEXT("復帰"), Hi->Key, RdmStateRelN); }
			}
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
			RdmBuy(P, Item, 0);   // 人の長押し = 枠を通る（旗 0）
		}
		// 🔴 段 5b A-1: 運動の刻みが V の加速パネルを受けた（変わり目）= ここで確かめる。同じ押しを下の V の道でもう一度使わない
		if (M->PanVStarts != S.PanVSeen)
		{
			S.PanVSeen = M->PanVStarts;
			M->RdmUseEdge = 0;
			RdmPanFromStep(P);
		}
		if (M->RdmUseEdge > 0)
		{
			M->RdmUseEdge = 0;   // 同じ回りに何度立っていても 1 回（1 回りに 1 つ）
			RdmUseV(P, M->bPanVOn);   // 先読みが入 = 加速パネルは刻みの道が置く（ここへ来た = 刻みが受けなかった押し）
		}
		// ポーチの回りの見張り: 先頭から・条件を満たした最初の「条件で自動」の品を 1 つ（1 回りに 1 つ・前に使ってから 0.8 秒）。倒れている持ち主は「倒れている間も働く」品だけ
		if (InPlay())
		{
			// 🔴 段 4b（docs/100 §18 の 2・B-2）: 順位を問わない = 条件で自動でない品（V の品）・条件を満たさない品は飛ばして次を見る（前の品が後ろの品を止めない）。2 つ以上が満たす時は左から
			bool bGapNow = false;
			for (int32 i = 0; i < Rdm::PouchMax; ++i)
			{
				const int32 Item = int32(S.Pouch[i]) - 1;
				if (Item < 0) { break; }
				const Rdm::FItem* It = Rdm::Find(Item);
				if (!It || It->Use != Rdm::UseAuto) { if (Bug == 7) { break; } continue; }
				if (P->bDead && (It->Flags & Rdm::FDeadWorks) == 0) { continue; }
				const bool bNoGap = (It->Flags & Rdm::FNoGap) != 0;
				const int32 FxK = (Bug == 21) ? 0 : FMath::Clamp(int32(It->Fx), 0, Rdm::FxN - 1);   // 🔴 段 5a: 0.8 秒の間は効果の類ごと（補修キットが働いてもコンデンサは待たない）。壊す口 21 = 類で分けない
				if (!bNoGap && Tn < S.AutoNextT[FxK] && Bug != 2) { if (RdmCond(P, Item)) { bGapNow = true; } continue; }   // 計器: 条件は満たしているが 0.8 秒の間で待っている
				if (!RdmCond(P, Item)) { if (Bug == 7) { break; } continue; }
				PouchRemove(S, i);
				++S.AutoN; ++RdmAutoAllN;
				if (!bNoGap) { S.AutoNextT[FxK] = Tn + Rdm::PouchGapSec; S.LastAutoT = Tn; }
				RdmApply(P, Item, TEXT("ポーチから自動で"));
				break;
			}
			if (bGapNow) { S.GapWaitSec += Dt; if (!S.bGapWait) { ++S.GapWaitN; } }
			S.bGapWait = bGapNow;
			// 記録 M3: 一番安い品に届いていなかった秒（生きている・倒れているを分ける）
			int32 Cheap = MAX_int32;
			for (const Rdm::FItem& Ci : Rdm::Items) { if (RdmItemOn(Ci.Id, P, RRi)) { Cheap = FMath::Min(Cheap, RdmPrice(Ci.Id)); } }
			const bool bPoor = S.Hash < Cheap;
			if (P->bDead) { S.DeadSec += Dt; if (bPoor) { S.PoorDeadSec += Dt; } } else { S.AliveSec += Dt; if (bPoor) { S.PoorAliveSec += Dt; } }
		}
		// 🔴 段 5a（§16.19 D-5）: 敵のノイズビーコンの中に居るか（生きている機体だけ・分身はこの輪の頭で飛ばしている = 立たない）→ 持ち主だけの欄 RdmFx のビット 4
		S.bJam = (RRi & 32) != 0 && !P->bDead && RdmInFoeBeacon(P);
		if (S.bJam) { S.JamSec += Dt; }
		// 🔴 段 5b A-1: 運動の欄 PanStock = ポーチの加速パネルの数（違う時だけ書く・先読みが切の間は 0 のまま）。押した刻みは運動が先に 1 減らしている = 置けた回りは同じ数・退けた回りは 0 のまま（歯止め PanRejUntil = 1 秒）→ 明けた回りにここで戻る
		{
			int32 Np = 0;
			if (M->bPanVOn && Now() >= S.PanRejUntil) { for (int32 i = 0; i < Rdm::PouchMax; ++i) { if (S.Pouch[i] == uint8(5 + 1)) { ++Np; } } }   // 🔴 退けた後 1 秒（PanRejUntil）は 0 のまま = 刻みが受けない
			if (M->PanStock != Np) { M->PanStock = Np; }
		}
		// 3. 持ち主だけの欄へ写す
		RdmNet(P, false);
	}
	if (bFirstRound) { UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f 出撃の前に見せた枠と、規則が置いた枠: 同じ %d 機・違う %d 機・見せていない %d 機 %s%s"), MatchT(), PreSame, PreDiff, PreNone, (PreRi & 16) == 0 ? TEXT("🔸 秒読みの間は配っていない（口 16 が切か xgear.CCPreDeal 0）") : ((PreDiff == 0 && PreSame > 0) ? (PreNone == 0 ? TEXT("✅") : TEXT("✅（見せていない = 出撃の回りより後に載った機体のはず）")) : TEXT("❌")), *PreBad); }
	if ((RRi & 32) != 0 && GS) { int32 Nd = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7 || Fd.Kind == 9 || Fd.Kind == 10) { ++Nd; } } RdmDepMax = FMath::Max(RdmDepMax, Nd); }   // 記録 M9
	if (RdmLastSec >= 0 && RdmLastSec / 60 > RdmMinN) { RdmMinN = RdmLastSec / 60; LogRdm(TEXT("60 秒ごと")); }
}

// 記録 [CC-RDM-M]: 1 人 1 行 + まとめ 1 行（M1 入り・出・残り / M2 品ごとの買った数 / M3 届いていなかった秒の割合 / M8 使われずに残った品 / M12 埋まっていて買えなかった回数・自動で働いた回数）
void UXGearCCRules::LogRdm(const TCHAR* Why)
{
	int64 InAll = 0, OutAll = 0, LeftAll = 0; int32 PouchAll = 0, FullAll = 0, AutoAll = 0, Np = 0, ReachAll = 0, DropAll = 0, BusyAll = 0;
	int32 SlotBuyAll = 0, SlotRefAll = 0, D7 = 0, D8 = 0, D9 = 0, HeldAll = 0, GapNAll = 0; float GapAll = 0.f;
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
		SlotBuyAll += S.SlotBuyN; SlotRefAll += S.SlotRefillN; D7 += S.DenyN[7]; D8 += S.DenyN[8]; D9 += S.DenyN[9]; HeldAll += S.HgHeld; GapNAll += S.GapWaitN; GapAll += S.GapWaitSec;
		// 🔴 段 4b の行（前の行の形は変えない = 読む道具がそのまま読める）
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM-S] %s t=%.0f ｜ %s ｜ 枠 [%s]・買って空にした %d・次の品を出した %d ｜ 砂時計の効果 %d・この待ちに効いた %d ｜ 退けた: 効果をもう持っている %d・この待ちにはもう効いている %d・枠に出ていない %d ｜ 0.8 秒の間で待った %d 回・%.2f 秒"),
		       Why, MatchT(), *P->NameTag, *SlotStr(S), S.SlotBuyN, S.SlotRefillN, int32(S.HgHeld), int32(S.HgUsed), S.DenyN[7], S.DenyN[8], S.DenyN[9], S.GapWaitN, S.GapWaitSec);
		// 🔴 段 5b の行（前の行の形は変えない）
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM-S5B] %s t=%.0f ｜ %s ｜ 退けた: 倒れている間だけ買える %d・もう 1 つ持っている %d・透明の間は置けない %d ｜ 状態が替わって空の 5 秒を捨てた %d ｜ 全機の通し: 離すまで数えないを立てた %d・先読みで置いた加速パネル %d・規則が退けた %d"),
		       Why, MatchT(), *P->NameTag, S.DenyN[10], S.DenyN[11], S.DenyN[12], S.SlotStateDropN, RdmStateRelN, RdmPanVN, RdmPanVRejN);
	}
#if !UE_BUILD_SHIPPING
	// 🔴 段 5a D: 買うビットと V がサーバーへ届いた事を出す行（人の機体だけ・開発の版だけ）= 運動の刻みの中の計器
	for (const FHome& H : Homes)
	{
		const AXGearCCPawn* P = H.P.Get();
		if (!P || P->bIsDecoy || !P->Move || !P->IsPlayerControlled()) { continue; }
		const UXGearCCMovement* Mv = P->Move;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM-IN] %s t=%.0f ｜ %s ｜ 買うビットが届いた刻み %d・そのうち「離すまで数えない」で数えなかった %d・品の番号が替わって解いた %d ｜ 刻みの数が 96 に届いた %d 回 ｜ V が届いた刻み %d ｜ 数え直し %d 回・機体に写っている壊す口の欄 %d ｜ 壊す口 %d"),
		       Why, MatchT(), *P->NameTag, Mv->RdmInBuyN, Mv->RdmInHeldN, Mv->RdmRelItemN, Mv->RdmReachN, Mv->RdmInUseN, Mv->RdmResetCnt, int32(Mv->RdmResetBug), RdmBugNow());
	}
#endif
	// 🔴 段 5a の行 [CC-RDM-I]（DESIGN_ri1.md §16.19 G）: 品ごとの使った回数・M11・ノイズの中の秒・ロールの替わりで消えた品 / まとめ = 置く物・キット・センサー・M9
	if ((RRi & 32) != 0)
	{
		int32 UseAll[12] = { 0 }, K11 = 0, D11 = 0, DropN = 0; float JamAll = 0.f;
		for (const FHome& H : Homes)
		{
			const AXGearCCPawn* P = H.P.Get();
			if (!P || P->bIsDecoy) { continue; }
			const FXGearCCRdmState& S = P->RdmS;
			FString Ut;
			for (int32 i = 0; i < Rdm::ItemN; ++i) { Ut += FString::Printf(TEXT("%s%s %d"), i > 0 ? TEXT("・") : TEXT(""), Rdm::Items[i].Key, S.UsedN[i]); UseAll[i] += S.UsedN[i]; }
			K11 += S.KillAfterUse; D11 += S.DeathAfterUse; DropN += S.RoleDropN; JamAll += S.JamSec;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RDM-I] %s t=%.0f ｜ %s（チーム %d・役 %d・%s）｜ 使った: %s ｜ M11 専用を使ってから 10 秒の内: 撃破 %d・被撃破 %d ｜ ノイズの中 %.1f 秒 ｜ ロールの替わりで消えた %d（払い戻し %d）｜ 退けた: 枠に出ていない %d・埋まっている %d・V が使えない %d"),
			       Why, MatchT(), *P->NameTag, int32(P->Team), int32(P->RoleIdx), P->IsPlayerControlled() ? TEXT("人") : TEXT("bot"), *Ut, S.KillAfterUse, S.DeathAfterUse, S.JamSec, S.RoleDropN, S.RoleRefund, S.DenyN[9], S.DenyN[5], S.DenyN[6]);
		}
		int32 Live[2] = { 0, 0 }, PanLive = 0;
		if (GS) { for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 9) { ++Live[0]; } else if (Fd.Kind == 10) { ++Live[1]; } else if (Fd.Kind == 7) { ++PanLive; } } }
		FString Ua;
		for (int32 i = 0; i < Rdm::ItemN; ++i) { Ua += FString::Printf(TEXT("%s%s %d"), i > 0 ? TEXT("・") : TEXT(""), Rdm::Items[i].Key, UseAll[i]); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM-I] %s t=%.0f まとめ: 使った: %s ｜ M11 撃破 %d・被撃破 %d ｜ ビーコン: 置いた %d・弾で壊れた %d・置き直しで消えた %d・時間切れ %d・今 %d ｜ センサー: 置いた %d・弾で壊れた %d・置き直しで消えた %d・時間切れ %d・今 %d ｜ 品のパネル %d（今 場に %d）・防御崩し %d ｜ M9 同時に在った置く物の最大 %d ｜ 置く物に当たった弾 %d ｜ キット: 働いた %d 回・壁 %d・天蓋 %d・戻した耐久 %.0f・延ばした秒 %.1f ｜ センサーが決めた延べ %d ｜ ノイズの中 延べ %.1f 秒 ｜ ロールの替わりで消えた %d"),
		       Why, MatchT(), *Ua, K11, D11,
		       RdmDepPlaced[0], RdmDepBroken[0], RdmDepReplaced[0], FMath::Max(0, RdmDepPlaced[0] - RdmDepBroken[0] - RdmDepReplaced[0] - Live[0]), Live[0],
		       RdmDepPlaced[1], RdmDepBroken[1], RdmDepReplaced[1], FMath::Max(0, RdmDepPlaced[1] - RdmDepBroken[1] - RdmDepReplaced[1] - Live[1]), Live[1],
		       RdmPanN, PanLive, RdmBrkN, RdmDepMax, RdmDepHits, RdmKitN, RdmKitWalls, RdmKitDomes, RdmKitHp, RdmKitSecAdded, RdmSenSeenN, JamAll, DropN);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-RDM-S] %s t=%.0f まとめ: 機体 %d ｜ 買って空にした枠 %d 回・次の品を出した %d 回（5 秒 = %.1f）｜ 砂時計の効果を持っている %d 機 ｜ 退けた: 効果をもう持っている %d・この待ちにはもう効いている %d・枠に出ていない %d ｜ 0.8 秒の間で待った %d 回・%.2f 秒（1 回の平均 %.2f 秒）"),
	       Why, MatchT(), Np, SlotBuyAll, SlotRefAll, Rdm::SlotRefillSec, HeldAll, D7, D8, D9, GapNAll, GapAll, GapNAll > 0 ? GapAll / float(GapNAll) : 0.f);
	UE_LOG(LogTemp, Warning, TEXT("[CC-RDM-M] %s t=%.0f まとめ（口 %d・値段の組 %d）: 機体 %d ｜ 入り %lld・出 %lld・残り %lld ｜ 買えた %d 回・退けた %d 回・自動で働いた %d 回（うち砂時計が効いた %d 回）・ポーチに残り %d・埋まっていて買えない %d ｜ 長押しが満ちた %d 回（倒れている間 %d）・撃破と復帰で 0 に戻した %d 回 ｜ 刻みの数が 96 に届いた %d 回（「満ちた」+ 捨てた留め %d 回 と同じはず・留めが埋まっていて足さなかった %d 回）"),
	       Why, MatchT(), RRi, RdmCfgV & 1, Np, InAll, OutAll, LeftAll, RdmBuyN, RdmDenyAllN, RdmAutoAllN, RdmHgN, PouchAll, FullAll, RdmHoldDoneN, RdmHoldDeadN, RdmHoldResetN, ReachAll, DropAll, BusyAll);
}

// 試しの口（開発の版だけ働く）: hash <額> = 残高を足す（負で引く）/ give <鍵> = 払わずに渡す（買った時と同じ道）/ buy <鍵> = 払って買う
void UXGearCCRules::RigRdm(AXGearCCPawn* P, const FString& Verb, const FString& Arg)
{
#if !UE_BUILD_SHIPPING
	if (!P || P->bIsDecoy) { return; }
	if (Verb == TEXT("reset"))
	{
		// 🔴 段 5a D: 数え直し（役の替わり・試合の始め・途中参加が呼ぶのと同じ関数）を、試合の途中で 1 回 入れる = 押したままの V と買う長押しの読みを確かめる
		RdmSyncBug();
		if (P->Move) { P->Move->RdmReset(); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f %s: 数え直し（試しの口 reset・壊す口 %d）｜ ポーチ [%s]"), MatchT(), *P->NameTag, RdmBugNow(), *PouchStr(P->RdmS));
		return;
	}
	// 🔴 段 5a（確認部屋の台本・開発の版だけ）: use = V の道（RdmUseV）をそのまま通る（仮の相手に置かせる）/ role = ロールを替える（仮の相手を専用アイテムのロールへ）/
	//    halve = その機体の「自分の物」（残っている壁の節・天蓋）を満の 45 % まで削る（弾で削れたのと同じ道 DamageNode・天蓋は規則の控え）= 補修キットの条件（≤ 50 %）を作る
	if (Verb == TEXT("use"))
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f リグ use → %s（V の道を通る = 置けた時は下に「置いた」の行）"), MatchT(), *P->NameTag);
		RdmUseV(P);
		return;
	}
	if (Verb == TEXT("clear"))
	{
		// 🔴 VFX の外しの回（確認部屋 ② の台本・開発の版だけ）: 場と置いた物を全部 消す = 前の番号の物が、次の番号の場面に写らない
		const int32 N0 = GS ? GS->Fields.Num() : 0;
		for (int32 i = N0 - 1; i >= 0; --i) { RemoveField(i); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f リグ clear: 場と置いた物 %d 個を消した"), MatchT(), N0);
		return;
	}
	if (Verb == TEXT("role"))
	{
		const int32 Rr = FMath::Clamp(FCString::Atoi(*Arg), 0, RoleCount() - 1), R0 = P->RoleIdx;
		if (Rr != R0) { P->ApplyRole(Rr); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f リグ role → %s: ロール %d → %d"), MatchT(), *P->NameTag, R0, P->RoleIdx);
		return;
	}
	if (Verb == TEXT("halve"))
	{
		int32 Nw = 0, Nd = 0;
		for (TActorIterator<AXGearCCWall> It(GetWorld()); It; ++It)
		{
			if (It->KitOwner.Get() != P || It->IsActorBeingDestroyed()) { continue; }
			for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
			{
				const float Cut = ((It->Mask & (1 << i)) != 0) ? It->NodeHP[i] - Skill::WallNodeHP * 0.45f : 0.f;
				if (Cut > 0.f) { bool bBr = false; It->DamageNode(It->DebugBox(i), Cut, 1 - P->Team, bBr); ++Nw; }
			}
		}
		if (GS)
		{
			for (int32 f = 0; f < GS->Fields.Num(); ++f)
			{
				if (GS->Fields[f].Kind == 3 && FieldOwners.IsValidIndex(f) && FieldOwners[f].Get() == P && FieldHP.IsValidIndex(f) && FieldHP[f] > Skill::CanopyHP * 0.45f) { FieldHP[f] = Skill::CanopyHP * 0.45f; ++Nd; }
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f リグ halve → %s: 削った 壁の節 %d・天蓋 %d（満の 45 %% まで）"), MatchT(), *P->NameTag, Nw, Nd);
		return;
	}
	int32 Rv = -1; int32 Item = -1;
	if (Verb == TEXT("hash")) { RdmAddHash(P, FCString::Atoi(*Arg), false); Rv = 0; }
	else if (Verb == TEXT("give") || Verb == TEXT("buy"))
	{
		for (const Rdm::FItem& It : Rdm::Items) { if (Arg == It.Key) { Item = It.Id; } }
		if (Item < 0 && Arg.IsNumeric()) { Item = FCString::Atoi(*Arg); }
		Rv = RdmBuy(P, Item, Verb == TEXT("give") ? (Rdm::BuyFree | Rdm::BuyNoSlot) : 0);   // give = 払わない + 枠を見ない（確認部屋でポーチを先に埋める）/ buy = 人の長押しと同じ（枠を通る）
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-RDM] t=%.2f リグ %s %s → %s: 返り %d ｜ 残高 %d・ポーチ [%s]・シールド %.0f・倒れている %d（口 %d）・枠 [%s]・砂時計の効果 %d"),
	       MatchT(), *Verb, *Arg, *P->NameTag, Rv, P->RdmS.Hash, *PouchStr(P->RdmS), P->ShieldSum(), P->bDead ? 1 : 0, RRi, *SlotStr(P->RdmS), int32(P->RdmS.HgHeld));
#endif
}
