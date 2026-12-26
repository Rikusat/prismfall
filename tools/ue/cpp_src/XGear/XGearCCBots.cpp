// XGearCCBots — bot を回す役（完成フェーズ 段 5・docs/89 §10.1）。🔴 サーバーだけ（規則の側 = AXGearCCGameMode が持って回す）。
//   する事: 人でない機体に頭を付ける・試合の種・目を回す（敵の見通しは 10 回/秒・ずらして）・頭の操縦を人と同じ入力の構造体（FCCInput）にして運動へ置く・
//           記録の行（[CC-BOT] 始め / [CC-DIGEST] 10 秒ごと / [CC-MATCH] 結果）。
//   🔴 機体の位置・速度・HP は書かない（置くのは入力だけ = docs/86 N-6）。手元の時計は読まない（歩調と種の時計は XGearCCSimStat）。
#include "XGearCCBot.h"
#include "XGearCCBotEye.h"
#include "XGearCCPawn.h"
#include "XGearCCMovement.h"
#include "XGearCCRules.h"
#include "XGearCCGameState.h"
#include "XGearCCGameMode.h"
#include "XGearCCBoard.h"
#include "XGearCCFlow.h"
#include "XGearCCSimStat.h"
#include "XGearCCTuning.h"
#include "XGearCCExt.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "Misc/App.h"

using namespace XGearCCBot;
using namespace XGearCC;

static int32 GXGearCCBots = -1;
static FAutoConsoleVariableRef CVarXGearCCBots(TEXT("xgear.CCBots"), GXGearCCBots,
	TEXT("CC bot（完成フェーズ 段 5）: -1 = 導線の試合（タイトル → ロール選択）だけ入れる（既定）/ 0 = 入れない / 1 = 入れる（無人の試合）。生の xgear.CCMatch 1 は bot なし = 今ある台本のまま"));
static int32 GXGearCCBotFill = 0;
static FAutoConsoleVariableRef CVarXGearCCBotFill(TEXT("xgear.CCBotFill"), GXGearCCBotFill,
	TEXT("CC bot: 1 = 自機の出撃点にも bot を置く（人の居ない無人の試合 = 8 機）。既定 0"));
// 🔴 段 7（赤の有利の名指し）: 並びの番号（出撃点の並び = A・B・A・B…）の偶奇で決まる 2 つの切り替え口。既定で変えたのは乱数の種の混ぜだけ（巡回の向きは測って原因でなかった）
// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3 (d)）: bot の型 1 の跳ね返りの後の舵と詰まりの逃げ（XGearCCBotBrain.cpp K1Guide）。1 = 使う（既定）/ 0 = 前
static int32 GXGearCCBotK1Guide = 1;
static FAutoConsoleVariableRef CVarXGearCCBotK1Guide(TEXT("xgear.CCBotK1Guide"), GXGearCCBotK1Guide, TEXT("CC tune9 段 2（docs/78 §5z-36）: bot の型 1 の跳ね返りの後、1.5 秒か跳ね返った所から 5 m 離れるまでは、壁に沿う向きへ舵・速さ 3.5 m/s 以下（7 m/s 超はブレーキ）・同じ所で 3 回目の跳ね返り = 0.6 秒後退して道を取り直す。1 = 既定 / 0 = 前"));
bool XGearCCBot::K1GuideOn() { return GXGearCCBotK1Guide != 0; }
static int32 GXGearCCBotPatrolDir = 1;
static FAutoConsoleVariableRef CVarXGearCCBotPatrolDir(TEXT("xgear.CCBotPatrolDir"), GXGearCCBotPatrolDir,
	TEXT("CC bot: 巡回の輪を回る向きの決め方。1 = 既定 = チームの中の並びの偶奇（どちらのチームも 2 機ずつ）/ 0 = 前の作り = 並びの番号の偶奇（チーム A は全機 減る向き・B は全機 増える向き）/ 2 = 前の作りの逆（試し）。🔴 段 8 で測った: 乱数の種を直した後、減る向きのチームが最初のコアの取り合いに勝つ（0 = 青 9 / 10・2 = 赤 8 / 10）= チームごとに同じ向きにしない"));
static int32 GXGearCCBotRngMix = 1;
static FAutoConsoleVariableRef CVarXGearCCBotRngMix(TEXT("xgear.CCBotRngMix"), GXGearCCBotRngMix,
	TEXT("CC bot: 個性の乱数の種の作り。1 = 既定 = 種と並びの番号を混ぜてから種にする / 0 = 前の作り = 足し算のまま（番号ごとの乱数が等差で並ぶ = チームの間で個性が系統的にずれる）"));
static float GXGearCCBotLevelGapK = 0.33f;
static FAutoConsoleVariableRef CVarXGearCCBotLevelGapK(TEXT("xgear.CCBotLevelGapK"), GXGearCCBotLevelGapK,
	TEXT("CC bot: 強さの段の幅（弱い・強いの数を、普通の数からどれだけ離すか）。1.0 = 前の表のまま（1 段の差で 3 戦 3 勝・点差 150〜330 = 急すぎた）/ 既定は段 8 で測って決めた値。普通（段 1）は変わらない"));
static int32 GXGearCCBotSlotFlip = 0;
static FAutoConsoleVariableRef CVarXGearCCBotSlotFlip(TEXT("xgear.CCBotSlotFlip"), GXGearCCBotSlotFlip,
	TEXT("CC の試し（無人の束）: 1 = bot の並びの番号を 2 機ずつ入れ替える（個性の乱数の流れと回す順を、チーム A と B で入れ替える）/ 0 = 既定"));
static int32 GXGearCCBotComp = 0;
static FAutoConsoleVariableRef CVarXGearCCBotComp(TEXT("xgear.CCBotComp"), GXGearCCBotComp,
	TEXT("CC bot: 1 = チームの編成を入れ替える（A = A・D・S・J / B = A・D・S・O）。既定 0 = A = A・D・S・O / B = A・D・S・J"));
static int32 GXGearCCBotSeed = -1;
static FAutoConsoleVariableRef CVarXGearCCBotSeed(TEXT("xgear.CCBotSeed"), GXGearCCBotSeed,
	TEXT("CC bot: 試合の種（-1 = サーバーが決めてログに出す）。bot の乱数はこの種だけから"));
static int32 GXGearCCBotLevel = 1;
static FAutoConsoleVariableRef CVarXGearCCBotLevel(TEXT("xgear.CCBotLevel"), GXGearCCBotLevel, TEXT("CC bot: 強さ 0 = 弱い / 1 = 普通（既定）/ 2 = 強い"));
static int32 GXGearCCBotLevelA = -1;
static FAutoConsoleVariableRef CVarXGearCCBotLevelA(TEXT("xgear.CCBotLevelA"), GXGearCCBotLevelA, TEXT("CC bot: チーム A の強さ（-1 = xgear.CCBotLevel）"));
static int32 GXGearCCBotLevelB = -1;
static FAutoConsoleVariableRef CVarXGearCCBotLevelB(TEXT("xgear.CCBotLevelB"), GXGearCCBotLevelB, TEXT("CC bot: チーム B の強さ（-1 = xgear.CCBotLevel）"));
// 🔴 docs/93 P0-3: ロール選択の画面で選んだ強さ（チーム A / B へ写した後の値・−1 = なし）。導線の試合だけが書く
static int32 GXGearCCFlowLevel[2] = { -1, -1 };
int32 UXGearCCBots::LevelFor(int32 Team)
{
	const int32 Cv = (Team == 0) ? GXGearCCBotLevelA : GXGearCCBotLevelB;
	if (Cv >= 0) { return Cv; }
	const int32 Fl = GXGearCCFlowLevel[Team == 0 ? 0 : 1];
	return (Fl >= 0) ? Fl : GXGearCCBotLevel;
}
int32 UXGearCCBots::CvarLevel(int32 Team) { const int32 Cv = (Team == 0) ? GXGearCCBotLevelA : GXGearCCBotLevelB; return Cv >= 0 ? FMath::Clamp(Cv, 0, 2) : -1; }
void UXGearCCBots::SetFlowLevels(int32 LevelA, int32 LevelB)
{
	GXGearCCFlowLevel[0] = (LevelA < 0) ? -1 : FMath::Clamp(LevelA, 0, 2);
	GXGearCCFlowLevel[1] = (LevelB < 0) ? -1 : FMath::Clamp(LevelB, 0, 2);
}
static int32 GXGearCCBotCheat = 0;
static FAutoConsoleVariableRef CVarXGearCCBotCheat(TEXT("xgear.CCBotCheat"), GXGearCCBotCheat,
	TEXT("CC bot の目の陰性対照: 1 = 目が分身の真偽を頭へ渡す（= 分身を撃たなくなる事を計器が名指しする）。既定 0"));
static int32 GXGearCCDigest = 0;
static FAutoConsoleVariableRef CVarXGearCCDigest(TEXT("xgear.CCDigest"), GXGearCCDigest,
	TEXT("CC 記録: 1 = 10 秒ごとに [CC-DIGEST]（全機の位置・向き・HP・得点を細かい桁で）= 同じ結果の比べに使う。既定 0"));
static int32 GXGearCCBotSwap = 1;
static FAutoConsoleVariableRef CVarXGearCCBotSwap(TEXT("xgear.CCBotSwap"), GXGearCCBotSwap,
	TEXT("CC bot のロールの乗り換え: 1 = 決まりどおり（60 P 以上負け・3 回倒された・復帰の待ちの間・余っているロール・1 試合に 1 回 = 既定）/ 0 = 乗り換えない / 2 = 台本（1 回倒されたら乗り換える = 持ち越しの証人を起こす）"));
static int32 GXGearCCBotDummy = 0;
static FAutoConsoleVariableRef CVarXGearCCBotDummy(TEXT("xgear.CCBotDummy"), GXGearCCBotDummy,
	TEXT("CC bot の試し（動く的の T3）: 1 = bot は頭の無い的（コアの内部の輪を回るだけ・撃たない・スキルを使わない）・人の味方の bot は動かない。既定 0"));
static int32 GXGearCCBotPlayer = 0;
static FAutoConsoleVariableRef CVarXGearCCBotPlayer(TEXT("xgear.CCBotPlayer"), GXGearCCBotPlayer,
	TEXT("CC bot の試し（枚を撮る・無人の導線）: 1 = 手元の自機も bot が操縦する（カメラは bot の狙いへ向く）。既定 0 = 人の機体には頭を付けない"));
static int32 GXGearCCBotEyeHpLive = 0;
static FAutoConsoleVariableRef CVarXGearCCBotEyeHpLive(TEXT("xgear.CCBotEyeHpLive"), GXGearCCBotEyeHpLive,
	TEXT("CC bot の目の陰性対照（監査 段 5 a B-3）: 1 = 敵の HP を今の値で読む（前の作り）= 計器が「届いた数と違った」を名指しする。既定 0 = 当てた本人へ届いた数だけ"));
static int32 GXGearCCBotFreeze = -1;
static FAutoConsoleVariableRef CVarXGearCCBotFreeze(TEXT("xgear.CCBotFreeze"), GXGearCCBotFreeze,
	TEXT("CC bot の陰性対照: 0 / 1 = そのチーム（A / B）の bot は何も押さない（K2 = 片方を動かさない試合）。既定 -1"));

bool UXGearCCBots::Wanted() { return GXGearCCBots > 0 || (GXGearCCBots < 0 && XGearCCFlow::FlowSetMatch()); }
bool UXGearCCBots::FillWanted() { return GXGearCCBotFill != 0; }
int32 UXGearCCBots::CompSwap() { return GXGearCCBotComp; }

void UXGearCCBots::Begin(UXGearCCRules* InRules)
{
	Rules = InRules;
	bBegun = true;
	Seed = (GXGearCCBotSeed >= 0) ? GXGearCCBotSeed : XGearCCSimStat::EntropySeed();
	Bots.Reset();
	// 道の網（盤面の経路と周回の折れ線から・試合の頭で 1 回）+ 到達の行
	if (const UXGearCCBoard* Bd = UXGearCCBoard::Get(GetWorld()))
	{
		Nav = MakeShared<FNav>();
		BuildNav(GetWorld(), *Bd, *Nav);
		float Zi = 0.f;
		{ FVector2D Hc; float Zt = 0.f, Sz = 0.f; if (XGearCCExt::NumHatches() > 0) { XGearCCExt::GetHatch(0, Hc, Zt, Zi, Sz); } }
		TArray<FWallSeg, TInlineAllocator<4>> NoWalls;
		for (int32 t = 0; t < 2; ++t)
		{
			FVector2D Sp = FVector2D::ZeroVector, Base = FVector2D::ZeroVector;
			for (const FXGearCCSpawn& S : Bd->Spawns) { if (S.Team == t) { Sp = S.P; break; } }
			FString Row;
			auto Reach = [&](const TCHAR* Name, const FVector2D& To, float ToZ, bool bBridge)
			{
				TArray<FVector2D> Pth; float Len = 0.f;
				const bool bOk = Nav->Path(Sp, 0.f, To, ToZ, bBridge, bBridge, NoWalls, Pth, Len);
				const float End = (bOk && Pth.Num() > 0) ? float(FVector2D::Distance(Pth.Last(), To)) : -1.f;
				Row += FString::Printf(TEXT(" %s %s %.0f m（終わりの節から %.1f m）"), Name, bOk ? TEXT("届く") : TEXT("🔴 届かない"), Len, End);
			};
			Reach(TEXT("コアの内部"), Sp.GetSafeNormal() * 22.f, Zi, false);
			int32 Ks = 0;
			for (const FXGearCCSite& S : Bd->Sites) { if (S.Kind == TEXT("sub")) { Reach(*FString::Printf(TEXT("｜ サブ %d"), Ks++), S.P, 0.f, false); } }
			int32 Kr = 0;
			for (const FXGearCCSite& S : Bd->Sites) { if (S.Kind == TEXT("res")) { Reach(*FString::Printf(TEXT("｜ 修理点 %d"), Kr++), S.P, 0.f, false); } }
			Reach(TEXT("｜ 橋 → 落とし口 → 内部"), FVector2D(22.f, 0.f), Zi, true);
			UE_LOG(LogTemp, Warning, TEXT("[CC-NAV] 到達（チーム %s の出撃点から）:%s"), t == 0 ? TEXT("A") : TEXT("B"), *Row);
			if (t == 1)
			{
				// 🔴 段 7（Ric 2026-11-21）: 左右（南 = y < 0 / 北 = y > 0）の道の長さを並べる。サブ拠点は配置ファイルの順（0 = 南西・1 = 北西）
				TArray<FVector2D> SubP;
				for (const FXGearCCSite& S : Bd->Sites) { if (S.Kind == TEXT("sub")) { SubP.Add(S.P); } }
				auto Len2 = [&](const FVector2D& From, float FromZ, const FVector2D& To, float ToZ) -> float
				{
					TArray<FVector2D> Pth; float Len = 0.f;
					return Nav->Path(From, FromZ, To, ToZ, false, false, NoWalls, Pth, Len) ? Len : -1.f;
				};
				if (SubP.Num() >= 2)
				{
					const int32 iS = (SubP[0].Y < SubP[1].Y) ? 0 : 1, iN = 1 - iS;
					UE_LOG(LogTemp, Warning, TEXT("[CC-NAV] 左右（南 / 北）: 内部の南の点 → 南のサブ %.0f m / 内部の北の点 → 北のサブ %.0f m ｜ 内部の西の点 → 南のサブ %.0f / 北のサブ %.0f ｜ 南のサブ → 内部 %.0f / 北のサブ → 内部 %.0f ｜ 南のサブ → 北のサブ %.0f / 北のサブ → 南のサブ %.0f ｜ 内部の南の点 → 北のサブ %.0f / 内部の北の点 → 南のサブ %.0f"),
					       Len2(FVector2D(0.f, -22.f), Zi, SubP[iS], 0.f), Len2(FVector2D(0.f, 22.f), Zi, SubP[iN], 0.f),
					       Len2(FVector2D(-22.f, 0.f), Zi, SubP[iS], 0.f), Len2(FVector2D(-22.f, 0.f), Zi, SubP[iN], 0.f),
					       Len2(SubP[iS], 0.f, FVector2D(-22.f, 0.f), Zi), Len2(SubP[iN], 0.f, FVector2D(-22.f, 0.f), Zi),
					       Len2(SubP[iS], 0.f, SubP[iN], 0.f), Len2(SubP[iN], 0.f, SubP[iS], 0.f),
					       Len2(FVector2D(0.f, -22.f), Zi, SubP[iN], 0.f), Len2(FVector2D(0.f, 22.f), Zi, SubP[iS], 0.f));
				}
			}
		}
	}
	Attach();
	int32 Na = 0, Nb = 0;
	for (const FBot& B : Bots) { if (B.P.IsValid()) { (B.P->Team == 0 ? Na : Nb) += 1; } }
	const int32 La = LevelFor(0), Lb = LevelFor(1);
	UE_LOG(LogTemp, Warning, TEXT("[CC-BOT] 始め: 種 %d（%s）・bot %d 機（A %d / B %d）・強さ A %d / B %d・編成の入れ替え %d・固定の刻み %d（%.1f /s）・歩調 %.1f・目の陰性対照 %d・動かさないチーム %d"),
	       Seed, GXGearCCBotSeed >= 0 ? TEXT("引数") : TEXT("サーバーが決めた"), Bots.Num(), Na, Nb, La, Lb, GXGearCCBotComp,
	       FApp::UseFixedTimeStep() ? 1 : 0, FApp::UseFixedTimeStep() ? 1.0 / FApp::GetFixedDeltaTime() : 0.0, XGearCCSimStat::PaceK(), GXGearCCBotCheat, GXGearCCBotFreeze);
}

void UXGearCCBots::Attach()
{
	UWorld* W = GetWorld();
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(W);
	if (!W || !Rules) { return; }
	for (int32 i = 0; i < Rules->NumHomes(); ++i)
	{
		// 🔴 段 7 の試しの口（xgear.CCBotSlotFlip）: 2 機ずつ入れ替えた順で付ける = 並びの番号（個性の乱数・回す順）がチームの間で入れ替わる
		const int32 Hi = (GXGearCCBotSlotFlip != 0 && (i ^ 1) < Rules->NumHomes()) ? (i ^ 1) : i;
		AXGearCCPawn* P = Rules->HomePawn(Hi);
		if (!P || !P->Move || (P->IsPlayerControlled() && !(GXGearCCBotPlayer != 0 && P->IsLocallyControlled()))) { continue; }
		if (P->bIsDecoy) { continue; }   // [BOT-EYE-OWN] 分身に頭は付けない（分身は規則が動かす）
		if (Bots.ContainsByPredicate([P](const FBot& B) { return B.P.Get() == P; })) { continue; }
		FBot& B = Bots.AddDefaulted_GetRef();
		B.P = P;
		const int32 Slot = Bots.Num() - 1;
		const int32 Lv = LevelFor(P->Team);
		B.Par = MakeParams(Lv, GXGearCCBotLevelGapK);
		if (GXGearCCBotRngMix != 0)
		{
			// 🔴 段 7: 種と番号を混ぜる（32 ビットの混ぜ = murmur3 の仕上げ）。前の作りは番号の倍数を足すだけ = 線形合同法の出力が番号で等差に並んだ
			uint32 H = (uint32(Seed) * 0x9E3779B1u) ^ ((uint32(Slot) + 0x7F4A7C15u) * 0x85EBCA6Bu);
			H ^= H >> 16; H *= 0x85EBCA6Bu; H ^= H >> 13; H *= 0xC2B2AE35u; H ^= H >> 16;
			B.Mem.Rng.Initialize(int32(H & 0x7FFFFFFFu));
		}
		else
		{
			B.Mem.Rng.Initialize(int32((uint32(Seed) * 7919u + uint32(Slot) * 104729u + 17u) & 0x7FFFFFFFu));   // 前の作り（符号なしで計算 = 大きい種で int32 を越えない）
		}
		{
			// 🔴 段 7: 巡回の向きの番号。チームの中の並び = 先に付けた同じチームの bot の数
			int32 TeamIdx = 0;
			for (int32 bi = 0; bi < Slot; ++bi) { const AXGearCCPawn* Bp = Bots[bi].P.Get(); if (Bp && Bp->Team == P->Team) { ++TeamIdx; } }
			FBot& Bn = Bots[Slot];
			Bn.Mem.PatrolSlot = (GXGearCCBotPatrolDir == 1) ? TeamIdx : ((GXGearCCBotPatrolDir == 2) ? (Slot + 1) : Slot);
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOT] 番号 %d（チーム %s・チームの中の並び %d）: 巡回の向きの番号 %d（%s）・xgear.CCBotPatrolDir %d・xgear.CCBotRngMix %d"), Slot, P->Team == 0 ? TEXT("A") : TEXT("B"), TeamIdx,
			       Bn.Mem.PatrolSlot, (Bn.Mem.PatrolSlot & 1) ? TEXT("輪の番号の増える向き") : TEXT("減る向き"), GXGearCCBotPatrolDir, GXGearCCBotRngMix);
		}
		B.EyeT = float(Slot) * 0.0125f;
		{
			// 段 7: ロールごとの区間の頭（監査 段 7 b L-3: 途中で付けた bot = 付けた時刻から）
			const AXGearCCGameState* GSa = AXGearCCGameState::Get(W);
			B.SegRole = P->RoleIdx; B.SegT0 = GSa ? FMath::Max(0.f, GSa->Elapsed()) : 0.f; SegSnap(P, B.Seg0);
		}
		B.Mem.SwapDeaths = (GXGearCCBotSwap == 0) ? 0 : ((GXGearCCBotSwap == 2) ? 1 : Bot::SwapDeaths);
		B.Mem.SwapDeficit = (GXGearCCBotSwap == 2) ? -100000.f : Bot::SwapDeficit;
		// 🔴 入力を置く順をそろえる: 規則の側（GameMode）→ 運動 → 機体。bot の入力は規則の側の Tick で置き、同じフレームの運動の刻みが使う
		if (GM) { P->Move->PrimaryComponentTick.AddPrerequisite(GM, GM->PrimaryActorTick); }
		if (Slot == 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-BOT] 強さの段の幅 xgear.CCBotLevelGapK %.2f（1.0 = 前の表）"), GXGearCCBotLevelGapK); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOT] 付けた: 番号 %d = %s（チーム %s・%s・強さ %d）"), Slot, *P->NameTag, P->Team == 0 ? TEXT("A") : TEXT("B"),
		       Roles[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)].Name, Lv);
	}
}

void UXGearCCBots::Tick(float Dt)
{
	UWorld* W = GetWorld();
	if (!W || !Rules || !Rules->IsOn() || Dt <= 0.f) { return; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	if (!GS) { return; }
	if (Rules->TestModeOf() != 0)
	{
		// 🔴 監査 段 5 a L-7: 止まる道では、置いてあった入力を戻す（最後の入力を続けさせない）
		for (FBot& B : Bots) { if (AXGearCCPawn* Pp = B.P.Get()) { if (Pp->Move) { Pp->Move->bBotIn = false; } } }
		// 🔴 台本（xgear.CCRuleTest）が動いている = bot は入れない（台本は置いてあるだけの機体が前提）。黙って切らない = 1 行出す
		if (!bOffLogged) { bOffLogged = true; UE_LOG(LogTemp, Warning, TEXT("[CC-BOT] 🔴 台本 %d が動いている = bot を入れない"), Rules->TestModeOf()); }
		return;
	}
	AttachT -= Dt;
	if (AttachT <= 0.f) { AttachT = 1.f; Attach(); }
	XGearCCBotEye::FCtx C;
	C.W = W;
	C.Rules = Rules;
	C.GS = GS;
	C.Board = UXGearCCBoard::Get(W);
	C.Now = GS->Now();
	C.bCheat = GXGearCCBotCheat != 0;
	C.bHpLive = GXGearCCBotEyeHpLive != 0;
	C.HpReads = &EyeHpReads;
	C.HpDiffs = &EyeHpDiffs;
	if (Nav.IsValid() && (Nav->Gaps.Num() > 0 || (GS->Rule5t & 64) == 0)) { UpdateGaps(W, C.Now, (GS->Rule5t & 64) == 0, *Nav); }   // 🔴 RI1 段 1d: 割れた壁の隙間
	// 目
	for (int32 i = 0; i < Bots.Num(); ++i)
	{
		FBot& B = Bots[i];
		AXGearCCPawn* P = B.P.Get();
		if (!P || !P->Move) { continue; }
		XGearCCBotEye::FillSelf(C, P, i, B.View.Me);
		XGearCCBotEye::FillWorld(C, P->Team, B.View.W);
		XGearCCBotEye::FillAllies(C, P, B.View.Allies);
		B.EyeT -= Dt;
		const bool bTrace = B.EyeT <= 0.f;
		if (bTrace) { B.EyeT += 1.f / Bot::EyeHz; }
		XGearCCBotEye::FillFoes(C, P, B.Mem.bAimInit ? B.Mem.AimYawDeg : P->MapYawDeg(), bTrace, B.View.Foes);
		if (bTrace)
		{
			// 計器（公平の証人・頭へは渡さない）: 見えている分身の数・本物と同時に見えていれば写しの欄を比べる・分身を狙って撃っているか
			for (const FFoe& F : B.View.Foes)
			{
				int32 OfId = -1;
				if (!F.bLos) { continue; }
				if (!XGearCCBotEye::IsDecoyId(W, F.Id, &OfId))
				{
					// 本物（比べる相手 = 監査 段 5 a L-10）: 見えていた機会・狙って撃った
					++EyeRealSeen;
					if (B.Cmd.bFire && B.Mem.TargetId == F.Id) { ++EyeRealShot; }
					continue;
				}
				++EyeDecoySeen;
				if (B.Cmd.bFire && B.Mem.TargetId == F.Id) { ++EyeDecoyShot; }
				if (const FFoe* Real = B.View.Foes.FindByPredicate([OfId](const FFoe& X) { return X.Id == OfId; }))
				{
					++EyeBoth;
					FString What;
					const int32 Nd = XGearCCBotEye::CompareDecoyViews(F, *Real, &What);
					if (Nd > 0) { EyeDiff += Nd; if (EyeDiffWhat.IsEmpty()) { EyeDiffWhat = What; } }
				}
			}
		}
	}
	// 味方の bot の今の目的（味方どうしは声を掛け合える = 写しに載せる）
	for (FBot& B : Bots)
	{
		for (FAlly& A : B.View.Allies)
		{
			for (const FBot& O : Bots) { if (O.P.IsValid() && int32(O.P->GetUniqueID()) == A.Id) { A.Objective = O.Mem.Objective; break; } }
		}
	}
	int32 HumanTeam = -1;
	for (int32 hi = 0; hi < Rules->NumHomes(); ++hi) { const AXGearCCPawn* Hp = Rules->HomePawn(hi); if (Hp && Hp->IsPlayerControlled()) { HumanTeam = Hp->Team; } }
	// 頭 → 入力
	for (FBot& B : Bots)
	{
		AXGearCCPawn* P = B.P.Get();
		if (!P || !P->Move) { continue; }
		const bool bDrivePlayer = GXGearCCBotPlayer != 0 && P->IsPlayerControlled() && P->IsLocallyControlled();
		if (P->IsPlayerControlled() && !bDrivePlayer) { P->Move->bBotIn = false; continue; }   // 人が乗った = 頭を外す
		const int32 Stuck0 = B.Mem.StuckN;
		if (B.SegRole >= 0 && int32(P->RoleIdx) != B.SegRole)
		{
			// 🔴 監査 段 7 b L-3: 外からロールが替わった（人がこの bot のロールを取った = AssignRole が書き換える）= 前のロールの区間を閉じる
			SegClose(B, P, GS->Elapsed());
			B.SegRole = P->RoleIdx; B.SegT0 = GS->Elapsed(); SegSnap(P, B.Seg0);
		}
		const int32 Obj0 = B.Mem.Objective;
		B.Mem.bDummy = GXGearCCBotDummy != 0;
		if (GXGearCCBotFreeze == P->Team || (GXGearCCBotDummy != 0 && P->Team == HumanTeam)) { B.Cmd = FCmd(); B.Cmd.bBrake = true; }
		else { Think(B.View, Nav.Get(), B.Par, B.Mem, Dt, B.Cmd); }
		{
			// 🔴 段 4 の計器（数えるだけ）: 予告の輪から出ようとした直後（1.5 秒の内）に落ち始めた回数
			if (B.Mem.DodgeN != B.Mem.DodgeSeen) { B.Mem.DodgeSeen = B.Mem.DodgeN; B.Mem.DodgeAgo = 0.f; } else { B.Mem.DodgeAgo += Dt; }
			if (B.Mem.FallSeen < 0) { B.Mem.FallSeen = P->Move->FallStarts; }
			if (P->Move->FallStarts != B.Mem.FallSeen) { B.Mem.FallSeen = P->Move->FallStarts; ++B.Mem.FallAllN; if (B.Mem.DodgeAgo < 1.5f) { ++B.Mem.DodgeFallN; } }
		}
		if (GXGearCCBotDummy != 0) { B.Cmd.bFire = false; B.Cmd.bQ = false; B.Cmd.bE = false; B.Cmd.bF = false; B.Cmd.bAlt = false; B.Cmd.WantRole = -1; B.Cmd.BuyItem = -1; B.Cmd.bUseV = false; }
		// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 F）: 頭の出した「買う品」と V を、人と同じ道へ渡す（枠・5 秒・残高・ポーチ・倒れている間の決まりは買う道が見る。0.8 秒の長押しは人の誤操作を防ぐ間 = bot は通らない）
		if (B.Cmd.BuyItem >= 0 || B.Cmd.bUseV) { Rules->BotStore(P, B.Cmd.BuyItem, B.Cmd.bUseV); }
		if (B.Mem.Objective != Obj0 && (B.Mem.Objective == OBridge || Obj0 == OBridge) && ObjLogged < 120)
		{
			++ObjLogged;
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOT] t=%.2f OBJ %s team %d role %d: %d -> %d | pos (%.1f, %.1f) z %.1f | score %.0f:%.0f core %d cont %d bridgeIn %.1f | path %d hasGoal %d noPath %d"), GS->Elapsed(), *P->NameTag, P->Team, P->RoleIdx, Obj0, B.Mem.Objective,
			       B.View.Me.Pos.X, B.View.Me.Pos.Y, B.View.Me.Z, B.View.W.ScoreMine, B.View.W.ScoreFoe, B.View.W.CoreOwn, B.View.W.bContested ? 1 : 0, B.View.W.BridgeDownIn, B.Mem.Path.Num(), B.Mem.bHasGoal ? 1 : 0, B.Mem.NoPathN);
		}
		// 🔴 RI1 段 5b A-7（設計の監査 F6 b）: 口 32 が入 = 試合中のロールの乗り換えは閉じている（頭が出さない + ここでも退ける）
		if (B.Cmd.WantRole >= 0 && (GS->RuleRi & 32) != 0) { ++RoleSwapClosed; B.Cmd.WantRole = -1; }
		if (B.Cmd.WantRole >= 0)
		{
			// 🔴 口へ渡す前に: いま味方（分身でない）がそのロールを使っていない事・チームの前の乗り換えから 45 秒 空いている事（同じフレームの 2 機が押し出し合わない）
			bool bUsedNow = false;
			for (const FBot& Ob : Bots) { const AXGearCCPawn* Op = Ob.P.Get(); if (Op && Op != P && Op->Team == P->Team && Op->RoleIdx == B.Cmd.WantRole) { bUsedNow = true; } }
			for (int32 hi = 0; hi < Rules->NumHomes(); ++hi) { const AXGearCCPawn* Hp = Rules->HomePawn(hi); if (Hp && Hp != P && Hp->Team == P->Team && Hp->RoleIdx == B.Cmd.WantRole) { bUsedNow = true; } }
			const int32 Tm = FMath::Clamp(P->Team, 0, 1);
			if (bUsedNow || C.Now - LastSwapT[Tm] < 45.f)
			{
				++RoleSwapHeld;
				B.Mem.bSwapped = false; B.Mem.DeathsAtSwap = B.View.Me.NDeaths - B.Mem.SwapDeaths + 1;   // 次に倒されたときにもう一度
				B.Cmd.WantRole = -1;
			}
		}
		if (B.Cmd.WantRole >= 0)
		{
			LastSwapT[FMath::Clamp(P->Team, 0, 1)] = C.Now;
			// 🔴 bot のロールの乗り換え = 人と同じ口（AssignRole）を通す → 再使用の持ち越し・奥の手 0（docs/78 §5l-1）が bot でも守られる
			auto CdSum = [&C](const FXGearCCSkillState& K)
			{
				float S = 0.f;
				for (const float T : { K.BreakReadyAt, K.CanopyReadyAt, K.ScanReadyAt, K.DroneReadyAt, K.CloneReadyAt, K.PulseReadyAt }) { S += FMath::Max(0.f, T - C.Now); }
				return S;
			};
			const float S0 = CdSum(P->Sk), U0 = P->Sk.Ult;
			const int32 R0 = FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1), R1 = FMath::Clamp(B.Cmd.WantRole, 0, RoleCount() - 1);
			AXGearCCGameMode* GMr = AXGearCCGameMode::Get(W);
			SegClose(B, P, GS->Elapsed());   // 🔴 段 7: 乗り換える前のロールの区間を閉じる（口が退けたら、同じロールの次の区間として続く）
			const bool bOk = GMr && GMr->AssignRole(P, R1, TEXT("bot の乗り換え"), false);
			B.SegRole = P->RoleIdx; B.SegT0 = GS->Elapsed(); SegSnap(P, B.Seg0);
			const float S1 = CdSum(P->Sk);
			const bool bWit = S0 > 0.5f;
			const bool bCarried = bOk && bWit && FMath::Abs(S1 - S0) < 0.2f;
			if (bOk) { ++RoleSwaps; if (bCarried) { ++RoleSwapCarried; } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOT-ROLE] t=%.2f %s: %s → %s %s ｜ 再使用の残りの合計 %.1f 秒 → %.1f 秒（%s）・奥の手 %.0f → %.0f ｜ 点 %.0f 対 %.0f・倒された %d 回"),
			       GS->Elapsed(), *P->NameTag, Roles[R0].Name, Roles[R1].Name, bOk ? TEXT("認められた") : TEXT("退けられた"), S0, S1,
			       !bWit ? TEXT("再使用が残っていなかった = 証人にならない") : (bCarried ? TEXT("持ち越した") : TEXT("🔴 持ち越さなかった")), U0, P->Sk.Ult,
			       B.View.W.ScoreMine, B.View.W.ScoreFoe, B.View.Me.NDeaths);
		}
		if (B.Mem.StuckN != Stuck0 && StuckLogged < 40)
		{
			++StuckLogged;
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOT] t=%.2f 動けない: %s（%s）位置 (%.1f, %.1f) 高さ %.1f・目的 %d → 後退して道を取り直す"), GS->Elapsed(), *P->NameTag,
			       Roles[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)].Name, B.Mem.LastStuckXY.X, B.Mem.LastStuckXY.Y, B.View.Me.Z, B.Mem.Objective);
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOT] 　道: 点 %d・区間 %d・狙い (%.1f, %.1f)・行き先 (%.1f, %.1f)・道あり %d・道が無かった %d・向き %.0f・飛行 %d・葉の上 %d"), B.Mem.Path.Num(), B.Mem.PathSeg, B.Mem.LastTo.X, B.Mem.LastTo.Y, B.Mem.Goal.X, B.Mem.Goal.Y, B.Mem.bHasGoal ? 1 : 0, B.Mem.NoPathN, B.View.Me.YawDeg, B.View.Me.bAir ? 1 : 0, B.View.Me.bOnLeaf ? 1 : 0);
		}
		// 計器: 行った所（1 コアの内部 / 2 自陣のサブ / 4 敵のサブ / 8 橋の上）
		if (!P->bDead)
		{
			if (B.View.Me.bInCore) { B.Visit |= 1; }
			for (int32 s = 0; s < B.View.W.NSub; ++s)
			{
				if (FVector2D::Distance(B.View.Me.Pos, B.View.W.SubXY[s]) > 18.f) { continue; }
				const bool bOwn = FVector2D::DistSquared(B.View.W.SubXY[s], B.View.W.BaseMine) <= FVector2D::DistSquared(B.View.W.SubXY[1 - s], B.View.W.BaseMine);
				B.Visit |= bOwn ? 2 : 4;
			}
			if (B.View.Me.Z > 10.f && !B.View.Me.bAir && XGearCCExt::InBridgeFall(FVector2D(P->GetActorLocation().X, P->GetActorLocation().Y), 0.f)) { B.Visit |= 8; }
		}
		UXGearCCMovement::FCCInput In;
		In.Throttle = FMath::Clamp(B.Cmd.Throttle, -1.f, 1.f);
		In.Steer = FMath::Clamp(B.Cmd.Steer, -1.f, 1.f);
		In.bBrake = B.Cmd.bBrake;
		In.bBoost = B.Cmd.bBoost;
		In.bFire = B.Cmd.bFire;
		In.FireYawDeg = UXGearCCBoard::MapYawToWorld(B.Cmd.AimYawDeg);
		In.FirePitchDeg = FMath::Clamp(B.Cmd.AimPitchDeg, -89.f, 89.f);
		In.bSkillQ = B.Cmd.bQ; In.bSkillE = B.Cmd.bE; In.bSkillF = B.Cmd.bF; In.bSkillAlt = B.Cmd.bAlt;
		P->Move->BotIn = In;
		P->Move->bBotIn = true;
		if (bDrivePlayer)
		{
			// 枚を撮る用: カメラ（照準）を bot の狙いへ向ける
			P->AimYawOffDeg = FRotator::NormalizeAxis(In.FireYawDeg - float(P->GetActorRotation().Yaw));
			P->AimPitchDeg = FMath::Clamp(In.FirePitchDeg - P->BasePitch(), -20.f, 20.f);
		}
		// 計器: 走った道のり（置き直しの跳びは数えない）
		const FVector2D XY = P->MapXY();
		if (B.bPrevXY && !P->bDead) { const float D = float(FVector2D::Distance(XY, B.PrevXY)); if (D < 3.f) { B.Mem.DistM += D; } }
		B.PrevXY = XY;
		B.bPrevXY = true;
	}
	// 記録
	if (GXGearCCDigest != 0 && GS->MatchStartTime >= 0.f && GS->Phase != EXGearCCPhase::Ended)
	{
		const int32 Want = FMath::FloorToInt(GS->Elapsed() / 10.f);
		if (Want > DigestN) { DigestN = Want; LogDigest(GS); }
	}
	if (GS->Phase == EXGearCCPhase::Ended && !bResultLogged) { bResultLogged = true; LogDigest(GS); LogResult(GS); }
}

// 🔴 段 7（Ric 2026-11-21）: ロールごとの区間。結果の行（[CC-MATCH]）は機体の最後のロールに全部を付ける = 乗り換えた試合では役ごとの数が読めない → 区間で分ける
void UXGearCCBots::SegSnap(const AXGearCCPawn* P, FBot::FSnap& Out)
{
	Out = FBot::FSnap();
	if (!P) { return; }
	Out.K = int32(P->CCStats.Kills); Out.A = int32(P->CCStats.Assists); Out.D = int32(P->CCStats.Deaths);
	Out.Dmg = P->CCStats.Damage; Out.Heal = P->StatHealAcc; Out.Cap = P->StatCapAcc;
	Out.Q = P->NetSkill.UseQ; Out.E = P->NetSkill.UseE; Out.F = P->NetSkill.UseF;
	Out.Dash = P->Move ? P->Move->DashStarts : 0; Out.Fly = P->Move ? P->Move->FlyStarts : 0;
}

void UXGearCCBots::SegClose(FBot& B, const AXGearCCPawn* P, float TNow)
{
	if (!P || B.SegRole < 0) { return; }
	FBot::FSnap N;
	SegSnap(P, N);
	const FBot::FSnap& O = B.Seg0;
	// 使った回数は 8 ビットで回る = 差も 8 ビットで取る。アサルトの Q = ダッシュの回数（結果の行と同じ読み）
	const int32 Q = (B.SegRole == 0) ? (N.Dash - O.Dash) : int32(uint8(N.Q - O.Q));
	B.SegRows += FString::Printf(TEXT(" seg=%s,%d,%d,%.1f,%.1f,%d,%d,%d,%.0f,%.0f,%.0f,%d,%d,%d,%d"), *P->NameTag, P->Team, B.SegRole, B.SegT0, TNow,
	                             N.K - O.K, N.A - O.A, N.D - O.D, N.Dmg - O.Dmg, N.Heal - O.Heal, N.Cap - O.Cap, Q, int32(uint8(N.E - O.E)), int32(uint8(N.F - O.F)), N.Fly - O.Fly);
}

void UXGearCCBots::LogDigest(const AXGearCCGameState* GS)
{
	FString S = FString::Printf(TEXT("[CC-DIGEST] t=%.2f 得点 %.3f %.3f コア %d %d %.4f サブ %d %d 弾 %lld %lld ｜"), GS->Elapsed(), GS->ScoreA, GS->ScoreB,
	                            int32(GS->CoreOwner), int32(GS->CoreCapTeam), GS->CoreProgress, int32(GS->SubOwner0), int32(GS->SubOwner1), Rules->ShotsFired, Rules->ShotsHit);
	for (int32 i = 0; i < Rules->NumHomes(); ++i)
	{
		const AXGearCCPawn* P = Rules->HomePawn(i);
		if (!P) { continue; }
		const FVector L = P->GetActorLocation();
		S += FString::Printf(TEXT(" %d:%.2f,%.2f,%.2f,%.3f,%.2f,%d"), i, L.X, L.Y, L.Z, P->GetActorRotation().Yaw, P->HP, P->bDead ? 1 : 0);
	}
	UE_LOG(LogTemp, Warning, TEXT("%s"), *S);
	// 🔴 tune8 3 回目（監査の証人）: 敵の拠点の区画の円へ押し戻された刻みの数（全機の合計）。同じ種の試合がこの行（運動の刻みの区画の所）を踏んだかの証人。別の札 = 比べる道具（[CC-DIGEST]・[CC-MATCH]）には入らない・読むだけ
	{
		int32 ZoneSum = 0, ZoneN = 0;
		for (int32 i = 0; i < Rules->NumHomes(); ++i) { if (const AXGearCCPawn* Pz = Rules->HomePawn(i)) { if (Pz->Move && Pz->Move->ZoneHits > 0) { ZoneSum += Pz->Move->ZoneHits; ++ZoneN; } } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-ZONE-WIT] t=%.2f 敵の拠点の区画の円へ押し戻された刻み 合計 %d（%d 機）"), GS->Elapsed(), ZoneSum, ZoneN);
	}
}

void UXGearCCBots::LogResult(const AXGearCCGameState* GS)
{
	int32 K[2] = { 0, 0 };
	FString Rows;
	{
		// 🔴 段 7: ロールごとの区間（最後の区間を閉じて 1 行に）。欄 = 名前,チーム,ロール,始まり,終わり,撃破,アシスト,被撃破,ダメージ,回復,制圧の秒,Q,E,F,飛行
		FString Segs;
		int32 NSeg = 0;
		int32 NBotSeg = 0;
		for (FBot& Bm : Bots) { if (const AXGearCCPawn* Pm = Bm.P.Get()) { SegClose(Bm, Pm, GS->Elapsed()); Segs += Bm.SegRows; ++NBotSeg; } }
		for (int32 i = 0; i < Segs.Len(); ++i) { if (Segs.Mid(i, 5) == TEXT(" seg=")) { ++NSeg; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOT-SEG] ロールごとの区間 %d（機体 %d・乗り換え %d 回）｜%s"), NSeg, NBotSeg, RoleSwaps, *Segs);
	}
	for (const FBot& B : Bots)
	{
		const AXGearCCPawn* P = B.P.Get();
		if (!P) { continue; }
		K[FMath::Clamp(P->Team, 0, 1)] += int32(P->CCStats.Kills);
		Rows += FString::Printf(TEXT(" bot=%s,%d,%d,%d,%d,%d,%.0f,%.0f,%.0f,%d,%.1f,%.1f,%.0f,%d,%d,%.0f/%.0f/%.0f/%.0f/%.0f/%.0f/%.0f,%d,%d,%d,%d,%.1f"), *P->NameTag, P->Team, P->RoleIdx, int32(P->CCStats.Kills), int32(P->CCStats.Assists), int32(P->CCStats.Deaths),
		                        P->CCStats.Damage, P->StatHealAcc, P->StatCapAcc, B.Mem.StuckN, B.Mem.IdleSec, B.Mem.AliveSec, B.Mem.DistM, int32(B.Visit), B.Mem.NoPathN,
		                        B.Mem.ObjSec[0], B.Mem.ObjSec[1], B.Mem.ObjSec[2], B.Mem.ObjSec[3], B.Mem.ObjSec[4], B.Mem.ObjSec[5], B.Mem.ObjSec[6],
		                        (P->RoleIdx == 0 && P->Move) ? P->Move->DashStarts : int32(P->NetSkill.UseQ), int32(P->NetSkill.UseE), int32(P->NetSkill.UseF), P->Move ? P->Move->FlyStarts : 0, B.Mem.BlockedSec);
	}
	{
		// 🔴 tune9 段 2（docs/78 §5z-36 の 3 (d)）の計器: bot ごとの 跳ね返りの後に舵を切った回 / 詰まり（同じ所で 3 回目）= 結果の行（同じ種の比べの行）とは別の行
		FString K1;
		int32 KG = 0, KJ = 0;
		for (const FBot& B : Bots) { if (const AXGearCCPawn* P = B.P.Get()) { K1 += FString::Printf(TEXT(" %s=%d/%d"), *P->NameTag, B.Mem.K1GuideN, B.Mem.K1JamN); KG += B.Mem.K1GuideN; KJ += B.Mem.K1JamN; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOT-K1] 試合の終わり: 跳ね返りの後の舵 %d 回・詰まり %d 回（xgear.CCBotK1Guide %d）｜%s"), KG, KJ, GXGearCCBotK1Guide, *K1);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-BOT-EYE] 公平の計器: 分身が見えていた機会 %lld・分身を狙って撃った %lld（本物 = 機会 %lld・撃った %lld）・分身と本物が同時に見えていた %lld・写しの欄の違い %lld%s%s ｜ 比べた欄 = ロール・HP の上限・スキャンの円の内・陰性対照の旗 / 除いた欄 = 位置・向き・速度・高さ・番号・見通し・印・状態の旗・撃った時刻・帯・HP（行動で変わる）｜ 陰性対照 xgear.CCBotCheat %d"),
	       EyeDecoySeen, EyeDecoyShot, EyeRealSeen, EyeRealShot, EyeBoth, EyeDiff, EyeDiffWhat.IsEmpty() ? TEXT("") : TEXT(" ="), *EyeDiffWhat, GXGearCCBotCheat);
	{
		// 🔴 docs/78 §5z-4 ③ の計器: bot のジャマーが透明の間の E をどう扱ったか（規則の側の「E で解けた」は [CC-5T]）
		int32 Held = 0, FromCloak = 0, Nj = 0, HeldUlt = 0;
		for (const FBot& B : Bots) { if (const AXGearCCPawn* P = B.P.Get()) { Held += B.Mem.NPulseHeld; FromCloak += B.Mem.NPulseFromCloak; HeldUlt += B.Mem.NPulseHeldUlt; Nj += (P->RoleIdx == 4) ? 1 : 0; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOT-5Z4] 試合の終わり: ジャマーの bot %d 機 ｜ 逃げの透明（HP < 45%%）の間に E を控えた決めの回り %d（うち奥の手が満 %d = 鎖の外なので F の枝へ落ちる）・透明から E を押した %d 回"), Nj, Held, HeldUlt, FromCloak);
	}
	{
		// 🔴 docs/78 §5z-17 段 4 の計器: bot が新しい仕組みを使った回り（頭の記憶の和・数えるだけ）
		int64 Dg = 0, Ps = 0; int32 NDg = 0, NPs = 0, NFallD = 0, NFallA = 0;
		for (const FBot& B : Bots) { Dg += B.Mem.DodgeN; Ps += B.Mem.PanelStepN; NDg += (B.Mem.DodgeN > 0) ? 1 : 0; NPs += (B.Mem.PanelStepN > 0) ? 1 : 0; NFallD += B.Mem.DodgeFallN; NFallA += B.Mem.FallAllN; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOT-TUNE] 試合の終わり: 敵の予告の輪から出ようとした回り %lld（%d 機）・味方の加速パネルへ寄った回り %lld（%d 機）｜ 落ち始めた %d 回・うち輪から出ようとした直後 1.5 秒の内 %d 回"), Dg, NDg, Ps, NPs, NFallA, NFallD);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-BOT-EYE] 敵の HP の読み（自分が当てた直後 2 秒）: 読んだ %lld 回・そのうち届いた数と違った %lld 回 ｜ 陰性対照 xgear.CCBotEyeHpLive %d"), EyeHpReads, EyeHpDiffs, GXGearCCBotEyeHpLive);
	UE_LOG(LogTemp, Warning, TEXT("[CC-BOT-ROLE] 試合の終わり: bot の乗り換え %d 回・うち再使用が残っていて持ち越した %d 回・見送った %d 回（味方が使っている・チームの前の乗り換えから 45 秒 未満）・修理点で戻した HP %.0f"), RoleSwaps, RoleSwapCarried, RoleSwapHeld, Rules->RepairHealed);
	if ((GS->RuleRi & 32) != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-BOT-SWAPGATE] 口 32 が入 = 試合中の bot の乗り換えは閉じている ｜ 認めた乗り換え %d 回（0 のはず）・回す役が退けた依頼 %d 回（頭が出さない = 0 のはず）"), RoleSwaps, RoleSwapClosed); }
	const int32 La = LevelFor(0), Lb = LevelFor(1);
	UE_LOG(LogTemp, Warning, TEXT("[CC-MATCH] 結果 seed=%d comp=%d levelA=%d levelB=%d winner=%d scoreA=%.1f scoreB=%.1f t=%.2f len=%.0f killsA=%d killsB=%d shots=%lld hits=%lld coreOwner=%d sub0=%d sub1=%d fixed=%d why=%s ｜%s"),
	       Seed, GXGearCCBotComp, La, Lb, int32(GS->Winner), GS->ScoreA, GS->ScoreB, GS->Elapsed(), GS->MatchLengthSec, K[0], K[1], Rules->ShotsFired, Rules->ShotsHit,
	       int32(GS->CoreOwner), int32(GS->SubOwner0), int32(GS->SubOwner1), FApp::UseFixedTimeStep() ? 1 : 0, *Rules->EndWhy.Replace(TEXT(" "), TEXT("_")), *Rows);
}
