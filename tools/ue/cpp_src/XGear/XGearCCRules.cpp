#include "XGearCCRules.h"
#include "XGearCCCfg.h"   // 段 7: xgear.CCBalance の値を記録の行に
#include "XGearCCBoard.h"
#include "XGearCCExt.h"     // 台本 33 ④: 落とし口の表
#include "XGearCCSoundAmb.h"   // 台本 61（環境音の確かめ）= 場所の音の点を読むだけ
#include "GameFramework/WorldSettings.h"   // 台本 40〜52: 速い場面を撮る間だけ時間を 1/4 に
#include "UnrealClient.h"                 // 台本 40〜52: 試合の秒で撮る（FScreenshotRequest）
static FString GXGearCCTestShots;
static FAutoConsoleVariableRef CVarXGearCCTestShots(TEXT("xgear.CCTestShots"), GXGearCCTestShots, TEXT("CC 台本 40〜52（段 2 の見えを撮る場面）: 撮る時刻（試合の秒・; 区切り）。枚 = Saved/Screenshots/XGearAuto/tn_<番号>_t<秒>.png"), ECVF_Cheat);
#include "XGearCCTeamState.h"
#include "XGearCCWall.h"
#include "XGearCCFx2.h"   // 🔴 実装の監査（RI1 段 2）: 盾と壁の新しい資産をサーバーで試合の始めに先に読む
#include "XGearCCDrone.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "Engine/World.h"
#include "Components/PrimitiveComponent.h"
#include "GameFramework/WorldSettings.h"   // p253r
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"

using namespace XGearCC;

// ════ CFG（数は全部ここ。Ric が遊んでから直す = docs/89 §1・§2）════
static int32 GXGearCCMatch = 0;
static FAutoConsoleVariableRef CVarXGearCCMatch(TEXT("xgear.CCMatch"), GXGearCCMatch,
	TEXT("CC 試合の規則（完成フェーズ 段 3）: 1 = 規則を動かす（時計・HP・復帰・制圧・得点・勝敗）/ 0 = 規則なし（確認部屋・ゲート = 既定）"));
static float GXGearCCMatchSec = 480.f;
static FAutoConsoleVariableRef CVarXGearCCMatchSec(TEXT("xgear.CCMatchSec"), GXGearCCMatchSec, TEXT("CC 試合の長さ 秒（既定 480 = 8:00）"));
static float GXGearCCTargetScore = 600.f;
static FAutoConsoleVariableRef CVarXGearCCTargetScore(TEXT("xgear.CCTargetScore"), GXGearCCTargetScore, TEXT("CC 勝利の点（既定 600）"));
static float GXGearCCEndgameSec = 300.f;
static FAutoConsoleVariableRef CVarXGearCCEndgameSec(TEXT("xgear.CCEndgameSec"), GXGearCCEndgameSec, TEXT("CC 終盤の始まり 秒（既定 300 = 5:00）"));
static float GXGearCCPreSec = 5.f;
static FAutoConsoleVariableRef CVarXGearCCPreSec(TEXT("xgear.CCPreSec"), GXGearCCPreSec, TEXT("CC 出撃の秒読み 秒（既定 5）"));
static float GXGearCCRespawnSec = 8.f;
static FAutoConsoleVariableRef CVarXGearCCRespawnSec(TEXT("xgear.CCRespawnSec"), GXGearCCRespawnSec, TEXT("CC 復帰までの秒（既定 8）"));
// 🔴 段 8（Ric 2026-11-22）: 候補の口。どれも既定 = 前と同じ規則（測るだけ・既定にしない = Ric の判定）
static int32 GXGearCCDecoyPopHits = 1;
static FAutoConsoleVariableRef CVarXGearCCDecoyPopHits(TEXT("xgear.CCDecoyPopHits"), GXGearCCDecoyPopHits,
	TEXT("CC 候補（ジャマーの件）: 影分身が割れるまでの当たりの回数。1 = 既定 = 1 回で割れる / N = N 回目で割れる"));
static float GXGearCCTrailRespawnK = 1.f;
static FAutoConsoleVariableRef CVarXGearCCTrailRespawnK(TEXT("xgear.CCTrailRespawnK"), GXGearCCTrailRespawnK,
	TEXT("CC 候補（接戦の件）: 点差が xgear.CCTrailGap 以上で負けている側の、復帰までの秒 × この値。1.0 = 既定 = 同じ"));
static float GXGearCCTrailGap = 30.f;
static FAutoConsoleVariableRef CVarXGearCCTrailGap(TEXT("xgear.CCTrailGap"), GXGearCCTrailGap, TEXT("CC 候補（接戦の件）: 負けている側と数える点差（既定 30）"));
static float GXGearCCEndgameScoreK = 1.f;
static FAutoConsoleVariableRef CVarXGearCCEndgameScoreK(TEXT("xgear.CCEndgameScoreK"), GXGearCCEndgameScoreK,
	TEXT("CC 候補（接戦の件）: 終盤・延長の点の入り × この値。1.0 = 既定 = 同じ"));
static float GXGearCCRespawnEndSec = 10.f;
static FAutoConsoleVariableRef CVarXGearCCRespawnEndSec(TEXT("xgear.CCRespawnEndSec"), GXGearCCRespawnEndSec, TEXT("CC 終盤の復帰までの秒（既定 10）"));
static float GXGearCCCoreNeutSec = 4.f;
static FAutoConsoleVariableRef CVarXGearCCCoreNeutSec(TEXT("xgear.CCCoreNeutSec"), GXGearCCCoreNeutSec, TEXT("CC コアの中立化 秒（1 機・既定 4）"));
static float GXGearCCCoreCapSec = 6.f;
static FAutoConsoleVariableRef CVarXGearCCCoreCapSec(TEXT("xgear.CCCoreCapSec"), GXGearCCCoreCapSec, TEXT("CC コアの制圧 秒（1 機・既定 6）"));
static float GXGearCCCoreH = 2.5f;
static FAutoConsoleVariableRef CVarXGearCCCoreH(TEXT("xgear.CCCoreH"), GXGearCCCoreH, TEXT("CC コアの内部に数える高さ m（内部の床から・既定 2.5）"));
static float GXGearCCSubNeutSec = 3.f;
static FAutoConsoleVariableRef CVarXGearCCSubNeutSec(TEXT("xgear.CCSubNeutSec"), GXGearCCSubNeutSec, TEXT("CC サブ拠点の中立化 秒（既定 3）"));
static float GXGearCCSubCapSec = 5.f;
static FAutoConsoleVariableRef CVarXGearCCSubCapSec(TEXT("xgear.CCSubCapSec"), GXGearCCSubCapSec, TEXT("CC サブ拠点の制圧 秒（既定 5）"));
static float GXGearCCSubR = 18.f;
static FAutoConsoleVariableRef CVarXGearCCSubR(TEXT("xgear.CCSubR"), GXGearCCSubR, TEXT("CC サブ拠点の区画の半径 m（既定 18）"));
static float GXGearCCCapDecaySec = 5.f;
static FAutoConsoleVariableRef CVarXGearCCCapDecaySec(TEXT("xgear.CCCapDecaySec"), GXGearCCCapDecaySec, TEXT("CC 誰も居なくなってから、途中の制圧が 0 に戻るまでの秒（既定 5）"));
static float GXGearCCOvertimeSec = 60.f;
static float GXGearCCContestMajorityK = 0.f;
static FAutoConsoleVariableRef CVarXGearCCContestMajorityK(TEXT("xgear.CCContestMajorityK"), GXGearCCContestMajorityK,
	TEXT("CC 候補の規則（既定 0 = 切 = 争奪の間は得点が止まる）: > 0 = 争奪の間でも、コアの持ち主の機体の方が内部に多ければ、得点を K 倍で入れる（docs/90 K2 の 600 P の決着の候補・Ric の判定待ち）"));
static FAutoConsoleVariableRef CVarXGearCCOvertimeSec(TEXT("xgear.CCOvertimeSec"), GXGearCCOvertimeSec, TEXT("CC 延長の上限 秒（既定 60）"));
static float GXGearCCOvertimeGap = 60.f;
static FAutoConsoleVariableRef CVarXGearCCOvertimeGap(TEXT("xgear.CCOvertimeGap"), GXGearCCOvertimeGap, TEXT("CC 延長に入る点差の上限（既定 60）"));
// 🔴 RI1 段 3: エナジーシールドの試しの口（開発の版だけ・サーバー）
#if UE_BUILD_SHIPPING
static const int32 GXGearCCShieldBug = 0, GXGearCCShieldDemo = 0;
#else
static int32 GXGearCCShieldBug = 0;
static FAutoConsoleVariableRef CVarXGearCCShieldBug(TEXT("xgear.CCShieldBug"), GXGearCCShieldBug,
	TEXT("CC RI1 段 3（開発の版だけ・サーバー・規則の台本 78 の陰性対照）: わざと壊す。1 = 越えた分を HP へ通さない / 2 = 撃破でシールドを 0 にしない / 3 = 門と量を HP の分だけで読む（シールドが全部吸った当たりが 0 を返す）/ 4 = 割れを数えない・知らせない / 5 = 漏らす（当てていない敵のシールドの量を、人の機体へ毎秒 送る = 手元の計器 [CC-SHV] が漏れを見つける事の陰性対照）。0 = 既定"), ECVF_Cheat);
static int32 GXGearCCShieldDemo = 0;
static FAutoConsoleVariableRef CVarXGearCCShieldDemo(TEXT("xgear.CCShieldDemo"), GXGearCCShieldDemo,
	TEXT("CC RI1 段 3（開発の版だけ・サーバー・試しの口）: 全部の機体に、出撃のたびに 1 回 この量のシールドを足す（口 xgear.CCRi の 8 が入の時だけ）。0 = 既定 = 足さない"), ECVF_Cheat);
#endif
static int32 GXGearCCRuleTest = 0;
// 🔴 段 5 の前 ①: 誤射の試し（陰性対照・サーバー・既定 0）
static int32 GXGearCCRoleCarry = 1;
static FAutoConsoleVariableRef CVarXGearCCRoleCarry(TEXT("xgear.CCRoleCarry"), GXGearCCRoleCarry,
	TEXT("CC docs/78 §5l-1: 1 = 乗り換えは再使用の時間と回数を持ち越す・奥の手だけ 0（既定 = Ric の判定）/ 0 = 陰性対照 = 持ち越さない（乗り換えのたびに全部明ける = 前の作り）"));
static int32 GXGearCCHitSrcOld = 0;
static FAutoConsoleVariableRef CVarXGearCCHitSrcOld(TEXT("xgear.CCHitSrcOld"), GXGearCCHitSrcOld,
	TEXT("CC 監査 段 6 c C-1 の陰性対照: 1 = 前の作り（当たりの源の近い点をそのまま配る = 手元の自機が動くと弧がずれる）。既定 0"));
static int32 GXGearCCHitTestNear = 0;
static FAutoConsoleVariableRef CVarXGearCCHitTestNear(TEXT("xgear.CCHitTestNear"), GXGearCCHitTestNear,
	TEXT("CC 監査 段 6 c C-1 の台本: 1 = 被弾の台本の当たりの源を弾のように 3 m 手前（撃った機体の側）に置く"));
static float GXGearCCHitTestDmg = 50.f;
static FAutoConsoleVariableRef CVarXGearCCHitTestDmg(TEXT("xgear.CCHitTestDmg"), GXGearCCHitTestDmg,
	TEXT("CC 段 6 ③ の確かめ: xgear.CCHitTest のダメージ（既定 50 / 5000 = 倒す = 倒れている人の依頼の試し）"));
static float GXGearCCHitTest = 0.f;
#if !UE_BUILD_SHIPPING
static float GXGearCCKillTest = 0.f;   // 🔴 HUD4f（計器）
static int32 GXGearCCKillTestNear = 0;   // 🔴 HUD4i（計器）
static FAutoConsoleVariableRef CVarXGearCCKillTestNear(TEXT("xgear.CCKillTestNear"), GXGearCCKillTestNear, TEXT("CC HUD4i（計器）: 2 = 置くだけで倒さない（HUD4k: その敵の HP を 1 にして止める = 人が本物の弾で倒す）/ 1 = 撃破の手柄の台本（xgear.CCKillTest）の 0.3 秒前に、いちばん近い敵を人の機体の前 30 m に置く（撃破の印が画面の内に出る）。既定 0・製品では無い"), ECVF_Cheat);
static int32 GXGearCCKillTestFrom = 0;   // 🔴 HUD4k（計器）
static FAutoConsoleVariableRef CVarXGearCCKillTestFrom(TEXT("xgear.CCKillTestFrom"), GXGearCCKillTestFrom, TEXT("CC HUD4k（計器・開発の版だけ読む）: 撃破の手柄の台本（xgear.CCKillTest）の秒の数え始め。0 = 試合の頭から（既定・前の作り）/ 1 = 人の機体が自分の拠点の安全地帯を初めて出た時から（手で起こす対戦の形は入る時刻がばらつく・拠点の中からは弾が効かない）。人が 1 人の形で使う計器（2 人以上では、起点は最初に出た人・撃つ役は並びの最後の人）"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCKillTest(TEXT("xgear.CCKillTest"), GXGearCCKillTest, TEXT("CC HUD4f（計器）: 試合の頭から <秒> に、人の機体がいちばん近い敵を倒す（撃破の手柄 = 撃破の知らせが形 A のクライアントに届くかの確かめ）。既定 0・製品では無い"), ECVF_Cheat);
#endif
static FAutoConsoleVariableRef CVarXGearCCHitTest(TEXT("xgear.CCHitTest"), GXGearCCHitTest,
	TEXT("CC 段 6 ③ の確かめ: 試合の頭から <秒> に、人の機体へいちばん近い敵の bot から 50 をダメージの口で当てる（被弾の向き）。既定 0"));
static int32 GXGearCCTabAll = 0;
static FAutoConsoleVariableRef CVarXGearCCTabAll(TEXT("xgear.CCTabAll"), GXGearCCTabAll,
	TEXT("CC 段 6（docs/78 §5k-3）の陰性対照: 1 = 試合中の得点表の敵の行に制圧の秒・与ダメ・回復も配る（= 分身を見分けられる版）。既定 0 = 撃破・アシスト・被撃破だけ"));
static int32 GXGearCCFFTest = 0;
static FAutoConsoleVariableRef CVarXGearCCFFTest(TEXT("xgear.CCFFTest"), GXGearCCFFTest,
	TEXT("CC 誤射の試し（陰性対照・17 項の 6）: 1 = 誤射の守りを外す（同じチームと自分にも効く・弾が味方に当たる・爆風が味方と撃った本人に入る）= [CC-FF] の行が誤射を名指しできる事を確かめる。既定 0"));
static float GXGearCCRuleTestSide = -90.f;
static FAutoConsoleVariableRef CVarXGearCCRuleTestSide(TEXT("xgear.CCRuleTestSide"), GXGearCCRuleTestSide,
	TEXT("CC 規則の台本 10（飛行）: 機体を道の向きから何度 回して置くか（−90 = 右・90 = 左）。既定 −90"));
static FAutoConsoleVariableRef CVarXGearCCRuleTest(TEXT("xgear.CCRuleTest"), GXGearCCRuleTest,
	TEXT("CC 規則の台本（無人・サーバー）: 1 = 機体をコアとサブ拠点へ置いたり倒したりして、制圧・争奪・得点・復帰の時刻を [CC-RULE] に出す（道具 tools/net/xgear_rule_check.py が設計の数と比べる）"));

bool UXGearCCRules::MatchWanted() { return GXGearCCMatch != 0; }

float UXGearCCRules::Now() const
{
	return GS ? GS->Now() : 0.f;
}

float UXGearCCRules::MatchT() const
{
	if (!GS) { return 0.f; }
	return (GS->MatchStartTime >= 0.f) ? GS->Elapsed() : (Now() - PreEndTime);
}

bool UXGearCCRules::InPlay() const
{
	return bOn && GS && (GS->Phase == EXGearCCPhase::Playing || GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime);
}

void UXGearCCRules::SetFrozenAll(bool bFrozen)
{
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->Move) { It->Move->bFrozen = bFrozen || It->bDead; }
	}
}

void UXGearCCRules::Begin()
{
	R5t = XGearCCCfg::Skill5t() & 255;   // 🔴 docs/78 §5t
	RTune = TuneNow();    // 🔴 docs/78 §5z-15（式 = XGearCCSkills.cpp の TuneNow の 1 か所）
	UWorld* W = GetWorld();
	GS = AXGearCCGameState::Get(W);
	if (!W || !GS) { return; }
	bOn = true;
	Homes.Reset();
	DetDecoySerial = 0;   // 🔴 C-381: 分身の番号は試合ごとに数え直す
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		FHome H;
		H.P = P;
		H.XY = P->MapXY();
		H.Yaw = P->MapYawDeg();
		Homes.Add(H);
		P->DetSerial = Homes.Num();   // 🔴 C-381: 機体の番号 = 並べた順（1〜）
		P->MaxHP = RoleHP[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];
		P->HP = P->MaxHP;
		P->SetDead(false);
	}
	SubXY.Reset();
	if (UXGearCCBoard* B = UXGearCCBoard::Get(W))
	{
		for (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT("sub") && SubXY.Num() < 2) { SubXY.Add(S.P); } }
		for (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT("base") && S.Team >= 0 && S.Team < 2) { BaseXY[S.Team] = S.P; bBase[S.Team] = true; } }
		RepairXY.Reset();
		for (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT("res")) { RepairXY.Add(S.P); } }
	}
	GS->Phase = EXGearCCPhase::PreMatch;
	GS->MatchStartTime = -1.f;
	GS->MatchLengthSec = GXGearCCMatchSec;
	GS->EndgameAtSec = GXGearCCEndgameSec;
	GS->EndedTime = -1.f;
	GS->ScoreA = 0.f;
	GS->ScoreB = 0.f;
	GS->TargetScore = GXGearCCTargetScore;
	GS->CoreOwner = -1;
	GS->CoreCapTeam = -1;
	GS->CoreProgress = 0.f;
	GS->bCoreContested = false;
	GS->SubOwner0 = -1; GS->SubOwner1 = -1;
	GS->SubCapTeam0 = -1; GS->SubCapTeam1 = -1;
	GS->SubProgress0 = 0.f; GS->SubProgress1 = 0.f;
	GS->Winner = -1;
	GS->BridgeFallTime = -1.f;
	{
		// 🔴 tune9 段 1（docs/78 §5z-34・案 B）: 走行の型 = 試合ごとにサーバーが決めて全員に配る（この後 SetFrozenAll(true) = 出撃の秒読みの間は全機が動けない = 替わった型で踏む刻みは出撃から）
		const TCHAR* WhyK = TEXT("");
		const uint8 Kind = uint8(XGearCCCfg::MoveKindWant(WhyK));
		const bool bChg = GS->MoveKind != Kind;
		GS->MoveKind = Kind;
		UE_LOG(LogTemp, Warning, TEXT("[CC-MOVEKIND] 走行の型 = %d（%s・試合の始め%s）"), int32(Kind), WhyK, bChg ? TEXT("・替わった") : TEXT(""));
	}
	ClearSkillView();
	for (const FHome& H : Homes) { ResetSkill(H.P.Get(), false); }
	RdmBegin();   // 🔴 RI1 段 4: ストアの控えを 0 に（口が切でも呼ぶ = 0 を 0 にするだけ）
	PreEndTime = Now() + GXGearCCPreSec;
	GS->PreEndTime = PreEndTime;   // 🔴 段 6: 手元の秒読み
	{
		// 🔴 Ric 2026-11-20: 実際に使う数（規則 = GameState に書いた値）と、配置ファイルの表示用の数（使っていない）を 1 行に並べる
		int32 Na = 0, Nb = 0;
		for (const FHome& H : Homes) { if (H.P.IsValid()) { (H.P->Team == 0 ? Na : Nb) += 1; } }
		const UXGearCCBoard* Bn = UXGearCCBoard::Get(GetWorld());
		auto Prm = [&](const TCHAR* K) { const FString* V = Bn ? Bn->Params.Find(K) : nullptr; return V ? *V : FString(TEXT("?")); };
		UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] 試合の数（実際に使う）: %d 対 %d・試合 %.0f 秒・勝利 %.0f P・終盤 %.0f 秒 ｜ 配置ファイルの表示用の数（試合では使っていない）= players_per_team %s・session_sec %s・target_score %s"),
		       Na, Nb, GS->MatchLengthSec, GS->TargetScore, GS->EndgameAtSec, *Prm(TEXT("players_per_team")), *Prm(TEXT("session_sec")), *Prm(TEXT("target_score")));
	}
	SetFrozenAll(true);
	// 🔴 実装の監査（RI1 段 2・判断できない (4)）: 描かないサーバーには見えの器（X2Keep）が無い = 盾と壁の新しい資産 18 個を最初の進む壁のフレームで同期で読んでいた
	//    = 試合の始め（出撃の前）に先に読む。xgear.CCFxDefPreload 0 = 前の読み方（比べの口）。資産の読みは試合の計算に触れない（番号は DetSerial）
	if (XGearCCFx2::DefPreload() != 0 && GetWorld() && GetWorld()->GetNetMode() != NM_Client) { XGearCCFx2::DefAssetsOk(TEXT("試合の始め")); }
	{
		// 🔴 C-381（網の監査 f1 L-f3）: 番号を振った証人（番号=名前/名札/チーム/役）= 同じプロセスの 2 試合目でも同じ並びかを見る
		FString Dl;
		for (const FHome& Hd : Homes) { if (const AXGearCCPawn* Hp = Hd.P.Get()) { Dl += FString::Printf(TEXT(" %d=%s/%s/%s/%d"), Hp->DetSerial, *Hp->GetName(), *Hp->NameTag, Hp->Team == 0 ? TEXT("A") : TEXT("B"), int32(Hp->RoleIdx)); } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-DET] 試合の始めの番号（%d 機）:%s"), Homes.Num(), *Dl);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] 試合を始める ｜ 機体 %d（チーム A %d・B %d）・サブ拠点 %d ｜ 長さ %.0f 秒・勝利 %.0f P・終盤 %.0f 秒・出撃の秒読み %.0f 秒 ｜ xgear.CCRuleTest %d"),
	       Homes.Num(), Homes.FilterByPredicate([](const FHome& H) { return H.P.IsValid() && H.P->Team == 0; }).Num(),
	       Homes.FilterByPredicate([](const FHome& H) { return H.P.IsValid() && H.P->Team == 1; }).Num(), SubXY.Num(),
	       GXGearCCMatchSec, GXGearCCTargetScore, GXGearCCEndgameSec, GXGearCCPreSec, GXGearCCRuleTest);
}

void UXGearCCRules::StartPlaying()
{
	GS->Phase = EXGearCCPhase::Playing;
	GS->MatchStartTime = Now();
	SetFrozenAll(false);
	// 🔴 監査 段 4 波 1: 出撃の秒読みの間に溜まった押し（刻みは秒読みの間も留める）を消す = 押していないのに出撃の瞬間にスキルが出ない
	RdmSyncBug();
	for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->Move) { P->Move->SkillEdge = 0; P->Move->RdmReset(); P->Move->RdmMeterZero(); } } }   // 🔴 RI1 段 4（設計の監査 F-4）: 秒読みの間の長押しも消す（3 巡目 気づき 3: 計器もここで 0 = 秒読みの間に届いた留めを「満ちたのに決まらなかった」と数えない）
	UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=0.00 相 = 試合（出撃）"));
}

void UXGearCCRules::EnterEndgame()
{
	GS->Phase = EXGearCCPhase::Endgame;
	GS->BridgeFallTime = Now();   // 🔴 可動橋が倒れ始めた時刻（サーバーの時刻）を配る = 角は時刻の関数（XGearCCExt::SetNetBridge・両側で同じ式）
	UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 相 = 終盤（橋が倒れ始める・復帰 %.0f 秒）"), MatchT(), GXGearCCRespawnEndSec);
}

void UXGearCCRules::EndMatch(const TCHAR* Why)
{
	GS->Phase = EXGearCCPhase::Ended;
	GS->EndedTime = Now();
	EndWhy = Why;
	UE_LOG(LogTemp, Warning, TEXT("[CC-JOBS] 試合の終わり: 壁が止めた弾 %lld・壁が受けたダメージ %.0f・天蓋が止めた弾 %lld・置いた壁 %d ｜ 突進が触れた %d・ゲートインパクトが当たった %d ｜ 割れた分身 %d / 出した %d ｜ 付けた印 %d ｜ 落とされたドローン %d / 出した %d"),
	       WallHits, WallDamage, CanopyHits, WallsPlaced, DashHits, ImpactHits, DecoysPopped, DecoysMade, MarksMade, DronesDown, DronesSent);   // 🔴 段 7（docs/90 K3）: 記録の行だけ
	UE_LOG(LogTemp, Warning, TEXT("[CC-RULE8] 試合の終わり・候補の口: 分身が割れるまでの当たり xgear.CCDecoyPopHits %d（割れずに受けた当たり %d）・負けている側の復帰 xgear.CCTrailRespawnK %.2f（点差 %.0f 以上・短くした回数 %d）・終盤の点 xgear.CCEndgameScoreK %.2f・オペレーターの終盤の上乗せ xgear.CCOperatorEndgame %d"),
	       GXGearCCDecoyPopHits, DecoySoakN, GXGearCCTrailRespawnK, GXGearCCTrailGap, TrailRespawnN, GXGearCCEndgameScoreK, XGearCCCfg::OperatorEndgame());
	UE_LOG(LogTemp, Warning, TEXT("[CC-RULE7] 試合の終わり: 本物が倒れた刻みに消した分身 %d・争奪の間に持ち主へ入った秒 %.1f（xgear.CCContestMajorityK %.2f）・消えかけの機体を的から外した %d（うち巻き戻しの箱 %d・残り = 誘導の的）・外さなかった %d（うち巻き戻しの箱 %d・xgear.CCSkipDying 0 の陰性対照）・数の調整 xgear.CCBalance %d"), DecoyGoneWithOwner, ContestMajoritySec, GXGearCCContestMajorityK, DyingSkipped, DyingSkippedRew, DyingKept, DyingKeptRew, XGearCCCfg::Balance());
	int32 Win = (GS->ScoreA > GS->ScoreB) ? 0 : ((GS->ScoreB > GS->ScoreA) ? 1 : -1);
	if (Win < 0) { Win = (CoreLastOwner >= 0) ? CoreLastOwner : 2; }   // 同点 = コアを最後に持っていた側 → それも無ければ引き分け
	GS->Winner = int8(Win);
	// 🔴 監査 段 6 B-1: リザルトの個人の表 = 最終の行を 1 回だけ書く（分身は入れない・成績は持ち主だけの欄なので、ここで全員へ配る）
	GS->FinalRows.Reset();
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->bIsDecoy || It->MaxHP <= 0.f) { continue; }
		FXGearCCFinalRow& R = GS->FinalRows.AddDefaulted_GetRef();
		R.Name = It->NameTag;
		R.Team = int8(It->Team);
		R.Role = uint8(It->RoleIdx);
		R.Stats = It->CCStats;
		R.Stats.CaptureSec = FMath::FloorToFloat(It->StatCapAcc);
		R.Stats.Healing = FMath::FloorToFloat(It->StatHealAcc);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] リザルトの個人の表 = 最終の行 %d（分身は入れない）"), GS->FinalRows.Num());
	SetFrozenAll(true);
	ClearSkillView();   // 🔴 終了で見えの欄（帯・状態・区画）を畳む
	UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 相 = 終了（%s）｜ 得点 A %.1f・B %.1f ｜ 勝ち = %s"), MatchT(), Why, GS->ScoreA, GS->ScoreB,
	       Win == 0 ? TEXT("A") : (Win == 1 ? TEXT("B") : TEXT("引き分け")));
	LogFF(TEXT("試合の終わり"));
	Log5t(TEXT("試合の終わり"));   // 🔴 docs/78 §5t の計器
	LogTune(TEXT("試合の終わり"));   // 🔴 docs/78 §5z-15 の計器
	if (PanAllMade > 0) { LogPanelFoe(TEXT("試合の終わり")); }   // 🔴 Rb 2026-12-28 23:27: 敵の加速パネルを踏んだ回数
	if ((RRi & 7) != 0) { LogRi(TEXT("試合の終わり")); }   // 🔴 RI1 段 2 の計器
	if ((RRi & 8) != 0 || ShGrantN > 0) { LogShield(TEXT("試合の終わり")); }   // 🔴 RI1 段 3 の計器と記録 M4
	if ((RRi & 16) != 0) { LogRdm(TEXT("試合の終わり")); }   // 🔴 RI1 段 4 の記録 M1・M2・M3・M8・M12
	LogTtk(TEXT("試合の終わり"));   // 🔴 RI1 段 2（§14.12）: 撃破までの時間（どの口でも）
	LogDecoyRepSend(TEXT("試合の終わり"));
	LogDecoyTab(TEXT("試合の終わり"));
}

int32 UXGearCCRules::RuleTestMode() const { return GXGearCCRuleTest; }
int32 UXGearCCRules::FFTestMode() { return GXGearCCFFTest; }

void UXGearCCRules::LogFF(const TCHAR* Why)
{
	// 🔴 17 項の 6: 誤射なしの行（台本も無人の試合も同じ行 = tools/net/xgear_ff_check.py が読む）。場面の証人が 0 なら「誤射なし」は確かめていない
	UE_LOG(LogTemp, Warning, TEXT("[CC-FF] t=%.2f（%s）味方と自分に入ったダメージ %.1f・味方と自分に掛かった効果 %d ｜ 誤射が起きうる場面: 弾の道に味方 %d・爆風の内に味方 %d・爆風の内に撃った本人 %d・範囲のスキルの内に味方 %d ｜ 敵に入ったダメージ %.1f ｜ 誤射の試し xgear.CCFFTest = %d"),
	       MatchT(), Why, FFDamage, FFEffect, FFPathAlly, FFSplashAlly, FFSplashSelf, FFSkillAlly, FoeDamage, GXGearCCFFTest);
}

bool UXGearCCRules::CanHarm(const AXGearCCPawn* From, const AXGearCCPawn* Target) const
{
	if (!Target || Target->bDead) { return false; }
	if (From && (From == Target || From->Team == Target->Team) && GXGearCCFFTest == 0) { return false; }   // 味方への誤射なし・自分の物で自分は傷つかない（xgear.CCFFTest 1 = 陰性対照で外す）
	// 🔴 docs/89 §13.4-15（監査 B-3）: 拠点の安全地帯 = 外からは中に効かない・中から外へも効かない
	if (Target->InOwnBaseZone() || (From && From->InOwnBaseZone())) { return false; }
	return true;
}

// ════ 🔴 RI1 段 3（DESIGN_ri1.md §16.9・docs/100 §1）: エナジーシールド ════
//   量はサーバーだけ（AXGearCCPawn::ShieldL）。配る先 = 持ち主（NetSkill.Shield）・味方（器の AllyHP.Sh）・当てた本人（ClientFoeHP の詰めた値）。全員に見える欄・見えは作らない（分身の見分けになる）
float UXGearCCRules::ShieldGrant(AXGearCCPawn* P, float Amount, int32 Layer)
{
	if ((RRi & 8) == 0 || !P || P->bDead || P->bIsDecoy || P->MaxHP <= 0.f || Amount <= 0.f) { return 0.f; }
	const int32 L = FMath::Clamp(Layer, 0, 1);
	const float Add = FMath::Clamp(Amount, 0.f, FMath::Max(0.f, Ri::ShieldMax - P->ShieldSum()));   // 最大 600（層の和）
	P->ShieldL[L] += Add;
	++ShGrantN; ShGrantAll += Add;
	return Add;
}

float UXGearCCRules::ShieldTake(AXGearCCPawn* T, float Amount, AXGearCCPawn* From, bool& bOutBroke)
{
	const float Before = T->ShieldSum();
	const float Absorb = FMath::Min(Amount, Before);
	float Left = Absorb;
	for (int32 L = 1; L >= 0 && Left > 0.f; --L) { const float D = FMath::Min(Left, T->ShieldL[L]); T->ShieldL[L] -= D; Left -= D; }   // 層 1 → 層 0
	if (Absorb >= Before || T->ShieldSum() < 0.001f) { T->ShieldL[0] = 0.f; T->ShieldL[1] = 0.f; }   // 端数を残さない（0 か、1 以上か）
	T->ShieldAbsorbed += Absorb; ShAbsorbAll += Absorb; ++ShHitsN;
	if (T->ShieldSum() <= 0.f && GXGearCCShieldBug != 4)
	{
		bOutBroke = true;   // 割れた（> 0 → 0）= 持ち主（NetSkill.ShieldBreakSeq）と撃った本人（ClientFoeHP の 30 ビット目）だけに知らせる
		++T->ShieldBreakN; ++T->ShieldBreaks; ++ShBreaksN;
		if (ShLogN < 400) { ++ShLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-SH] t=%.2f 割れた %s ← %s（前 %.0f・当たり %.0f・越えた分 %.0f）"), MatchT(), *T->NameTag, From ? *From->NameTag : TEXT("—"), Before, Amount, Amount - Absorb); }
	}
	return Absorb;
}

void UXGearCCRules::TickShield(float Dt)
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	const bool bShOn = (RRi & 8) != 0;
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (P->bIsDecoy || P->MaxHP <= 0.f) { continue; }
		if (!bShOn && P->ShieldSum() > 0.f) { P->ShieldL[0] = 0.f; P->ShieldL[1] = 0.f; }   // 口が試合の途中で切られた = 0（割れに数えない）
		if (bShOn && GXGearCCShieldDemo > 0 && InPlay() && !P->bDead && !P->bShDemoDone) { P->bShDemoDone = true; ShieldGrant(P, float(GXGearCCShieldDemo)); }
		const uint16 Q = uint16(FMath::Clamp(FMath::CeilToInt(P->ShieldSum()), 0, 16383));
		if (P->NetSkill.Shield != Q) { P->NetSkill.Shield = Q; }   // 変わり目だけ書く（持ち主だけに届く）
		if (P->NetSkill.ShieldBreakSeq != P->ShieldBreakN) { P->NetSkill.ShieldBreakSeq = P->ShieldBreakN; }
		if (InPlay() && !P->bDead) { P->ShieldAliveSec += Dt; if (Q >= 1) { P->ShieldSec += Dt; } }
	}
#if !UE_BUILD_SHIPPING
	if (GXGearCCShieldBug == 5 && bShOn)
	{
		static float LeakT = 0.f;
		LeakT += Dt;
		if (LeakT >= 1.f)
		{
			LeakT = 0.f;
			int32 Nl = 0;
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
			{
				if (!It->IsPlayerControlled()) { continue; }
				for (TActorIterator<AXGearCCPawn> Jt(W); Jt; ++Jt) { if (Jt->Team != It->Team && !Jt->bIsDecoy && Jt->ShieldSum() > 0.f) { It->ClientFoeHP(*Jt, FMath::Clamp(FMath::CeilToInt(Jt->HP), 0, 32767) | (FMath::Clamp(FMath::CeilToInt(Jt->ShieldSum()), 0, 16383) << 16)); ++Nl; } }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SH] 🔴 漏らす口（xgear.CCShieldBug 5）: 当てていない敵のシールドを人の機体へ送った %d 個"), Nl);
		}
	}
#endif
	ShLogT += Dt;
	if (ShLogT >= 30.f) { ShLogT = 0.f; LogShield(TEXT("30 秒ごと")); }
}

void UXGearCCRules::LogShield(const TCHAR* Why)
{
	UE_LOG(LogTemp, Warning, TEXT("[CC-SH] %s（口 %d・試しの口 Demo %d・Bug %d）: 足した %d 回 %.0f ｜ シールドに当たった %d 回・吸った %.0f・割れた %d 回 ｜ 当てた本人へ送った包み %d（うち「割れた」入り %d）"),
	       Why, RRi, GXGearCCShieldDemo, GXGearCCShieldBug, ShGrantN, ShGrantAll, ShHitsN, ShAbsorbAll, ShBreaksN, ShPkN, ShPkBrokeN);
	if (FCString::Strcmp(Why, TEXT("試合の終わり")) != 0) { return; }
	// 記録 M4（docs/102 §7.2）: 1 人 1 行 = シールドが 1 以上あった秒の割合・割れた回数・吸った量
	TArray<AXGearCCPawn*> L;
	for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (!P->bIsDecoy) { L.Add(P); } } }
	for (AXGearCCPawn* P : L)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-SH] M4 %s〔役 %d・チーム %d〕: シールドが 1 以上あった %.1f 秒 / 生きていた %.1f 秒（%.1f%%）・割れた %d 回・吸った %.0f"),
		       *P->NameTag, P->RoleIdx, P->Team, P->ShieldSec, P->ShieldAliveSec, P->ShieldAliveSec > 0.f ? 100.f * P->ShieldSec / P->ShieldAliveSec : 0.f, P->ShieldBreaks, P->ShieldAbsorbed);
	}
}

float UXGearCCRules::ApplyDamage(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From, const TCHAR* Kind)
{
	const bool bSrc = bPendingHitSrc;   // 🔴 監査 段 6 b C-4: 当たりの源（呼ぶ側が置いた物は 1 回だけ使う）
	const FVector Src = PendingHitSrc;
	bPendingHitSrc = false;
	if (!InPlay() || !Target || Target->bDead || Amount <= 0.f) { return 0.f; }
	if (!CanHarm(From, Target)) { return 0.f; }   // 🔴 敵対の効果の口（スキルの状態の付与も同じ関数を通る）
	if (Target->bIsDecoy)
	{
		// 🔴 段 8 の候補: 既定（1）= 1 回当たると割れる。N > 1 = N 回目で割れる（それまでは当たりを吸うだけ）
		if (GXGearCCDecoyPopHits > 1 && ++DecoyHitN.FindOrAdd(Target) < GXGearCCDecoyPopHits) { ++DecoySoakN; return 0.f; }
		DecoyHitN.Remove(Target);
		PopDecoy(Target, From);
		return 0.f;
	}   // 🔴 段 4 波 4: 影分身は 1 回当たると割れる（撃った敵に印）
	if (Target->RoleIdx == 1 && int32(GS->CoreOwner) == Target->Team && InCore(Target)) { Amount *= Skill::GuardDamageK; }   // 🔴 段 4 波 2: 守りの構え
	if (Now() < Target->Sk.ArmorBreakUntil) { Amount *= Skill::BreakK; }   // 🔴 段 4 波 4: 破甲（受けるダメージ +25%・誰の弾でも）
	if (From)
	{
		// アシストの記録（8 秒以内に当てた敵 = 追い風）
		const int32 Ih = Target->Sk.HitBy.IndexOfByKey(From);
		if (Ih == INDEX_NONE) { Target->Sk.HitBy.Add(From); Target->Sk.HitByT.Add(Now()); }
		else { Target->Sk.HitByT[Ih] = Now(); }
	}
	if (From && From->Sk.bDmgBuff) { Amount *= Skill::RepairDamageK; }   // 🔴 段 4: リペアビームで繋がれている = 与ダメ +15%
	// 🔴 docs/78 §5t: ディフェンダーのバリア = 照準の向き ±55° の内から来た当たり × 0.30（当たりの源 = 呼ぶ側が置いた点・2 m 未満 = 撃った機体）
	if ((R5t & 1) != 0 && Target->RoleIdx == 1 && Target->Sk.bAltOn)
	{
		const FVector Tl = Target->GetActorLocation();
		FVector Dv = (bSrc ? Src : (From ? From->GetActorLocation() : Tl)) - Tl;
		Dv.Z = 0.f;
		if (Dv.SizeSquared() < FMath::Square(200.f) && From) { Dv = From->GetActorLocation() - Tl; Dv.Z = 0.f; }
		if (Dv.SizeSquared() > 1.f)
		{
			const float Yd = FMath::RadiansToDegrees(FMath::Atan2(Dv.Y, Dv.X));
			if (FMath::Abs(FMath::FindDeltaAngleDegrees(Target->Sk.BarrierYaw, Yd)) <= XGearCCCfg::AltP(TEXT("BarrierHalfDeg"), Alt::BarrierHalfDeg))
			{
				const float Kb = XGearCCCfg::AltP(TEXT("BarrierDamageK"), Alt::BarrierDamageK);
				BarrierAbsorbed += Amount * (1.f - Kb);
				++BarrierHits;
				Target->Sk.BarrierAbsorbed += Amount * (1.f - Kb);
				++Target->Sk.BarrierHits;
				Amount *= Kb;
			}
		}
	}
	// 🔴 RI1 段 3（DESIGN_redeem.md §6.4b の表）: シールドから先に引く・越えた分は HP へ。口の 8 が切・シールドが 0 = 前の式のまま（枝で分ける = 同じ種の試合が前と文字まで同じ）
	//    Absorb = 吸った分 / Dealt = HP の分 / Landed = 当たった量。門（透明の解け・被弾の向き・当てた本人への送り）と量（奥の手・成績・戻り値）は Landed で読む
	const bool bSh = (RRi & 8) != 0 && Target->ShieldSum() > 0.f;
	bool bShBroke = false;
	const float Absorb = bSh ? ShieldTake(Target, Amount, From, bShBroke) : 0.f;
	const float Dealt = bSh ? FMath::Min((GXGearCCShieldBug == 1) ? 0.f : (Amount - Absorb), Target->HP) : FMath::Min(Amount, Target->HP);
	const float Landed = (bSh && GXGearCCShieldBug != 3) ? (Absorb + Dealt) : Dealt;
	if (Landed > 0.f && From && From->Team != Target->Team)   // 🔴 RI1 段 2（§14.12）: 交戦の始め（測るだけ）
	{
		float& E0 = TtkEngageT0.FindOrAdd(Target, -1.f);
		if (E0 < 0.f || Now() - Target->Sk.LastHurtTime >= Skill::SelfRepairWaitSec) { E0 = Now(); }
	}
	Target->Sk.LastHurtTime = Now();
	if (From) { From->Sk.UltAcc += Landed / Skill::UltPerAmount; }   // 与ダメ 40 ごとに奥の手 +1
	Target->HP -= Dealt;
	// 🔴 docs/78 §5t: ジャマーは攻撃を受けると 3 秒 透明になれない（右クリックの透明は解ける・ミラージュの透明は解けない）
	if ((R5t & 1) != 0 && Target->RoleIdx == 4 && Landed > 0.f)
	{
		Target->Sk.CloakLockUntil = Now() + XGearCCCfg::AltP(TEXT("CloakHitLockSec"), Alt::CloakHitLockSec);
		if (Target->Sk.bCloakOn)
		{
			Target->Sk.bCloakOn = false; Target->Sk.bAltOn = false; Target->Sk.bAltNeedRelease = true;
			++Target->Sk.CloakBreaksHit; ++CloakHitBreaks;
			if (Now() >= Target->Sk.MirageCloakUntil) { Target->AltBits &= ~uint8(1); }
			if (AltLogN < 600) { ++AltLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] t=%.2f %s 透明 切（攻撃を受けた ← %s・%.0f）= %.0f 秒 なれない"), MatchT(), *Target->GetName(), From ? *From->GetName() : TEXT("—"), Landed, XGearCCCfg::AltP(TEXT("CloakHitLockSec"), Alt::CloakHitLockSec)); }
		}
	}
	if (From && From != Target && Landed > 0.f && Now() - Target->HitFromT >= 0.1f)   // 🔴 段 6 ③: 被弾の向き（持ち主だけ）・監査 段 6 b C-4 = 当たりの源・10 回/秒まで
	{
		// 🔴 監査 段 6 c C-1: 向きはサーバーで当たった時に出し、その向きの 30 m 先の点を配る（源が水平 2 m 未満 = 撃った機体の向き）
		const FVector Tl = Target->GetActorLocation();
		const FVector S0 = bSrc ? Src : From->GetActorLocation();
		FVector Dv = S0 - Tl;
		Dv.Z = 0.f;
		const TCHAR* SrcKind = bSrc ? TEXT("当たりの源") : TEXT("撃った機体");
		if (Dv.SizeSquared() < FMath::Square(200.f)) { Dv = From->GetActorLocation() - Tl; Dv.Z = 0.f; SrcKind = TEXT("源が 2 m 未満 = 撃った機体"); }
		Target->HitFrom.Origin = (GXGearCCHitSrcOld != 0) ? S0 : (Tl + Dv.GetSafeNormal() * 3000.f);
		Target->HitFrom.Serial += 1;
		Target->HitFrom.FromRole = uint8(FMath::Clamp(From->RoleIdx, 0, 254));   // 🔴 tune5（docs/78 §5z-28 の 23）: 撃った機体の役（分身の弾 = 弾の持ち主は本物〔FireDecoyShots・DecoyAct の Pr.Owner〕= From も本物 = 本物の弾と同じ値・役は全員に見える = 敵に配らない値でない・網の監査 r1 L-r1）
		Target->HitFromT = Now();
		if (Now() - HitLogT >= 1.f)
		{
			HitLogT = Now();
			FVector Df = From->GetActorLocation() - Tl;
			Df.Z = 0.f;
			const float Ang = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(FVector::DotProduct(Dv.GetSafeNormal(), Df.GetSafeNormal())), -1.f, 1.f)));
			UE_LOG(LogTemp, Warning, TEXT("[CC-HIT] t=%.2f 被弾の向き %s ← %s（%s）: 配った向きと撃った機体への方位の差 %.0f°・配った点まで %.0f m%s"), MatchT(), *Target->NameTag, *From->NameTag, SrcKind, Ang,
			       float(FVector::Dist2D(Target->HitFrom.Origin, Tl)) / 100.f, GXGearCCHitSrcOld != 0 ? TEXT("（xgear.CCHitSrcOld = 前の作り）") : TEXT(""));
		}
	}
	if (From && (From == Target || From->Team == Target->Team)) { FFDamage += Landed; } else if (From) { FoeDamage += Landed; From->CCStats.Damage += Landed; }   // 🔴 [CC-FF] の数・成績
	if (From && Landed > 0.f) { SendFoeHP(From, Target, Target->HP <= 0.f || bShBroke, bShBroke); }   // 🔴 docs/78 §5i-3: 敵の HP は当てた本人だけに届く（棒の 2 秒）
	if (Target->HP <= 0.f) { Kill(Target, From, Kind); }
	return Landed;
}

void UXGearCCRules::RigRevive(AXGearCCPawn* P)
{
	if (!P) { return; }
	for (FHome& H : Homes) { if (H.P.Get() == P) { H.RespawnAt = -1.f; } }
	P->HP = P->MaxHP;
	if (P->bDead) { P->SetDead(false); }
	ResetSkill(P, true);
	if (P->Move) { P->Move->bFrozen = false; }
}

void UXGearCCRules::LogTtk(const TCHAR* Why)
{
	TArray<float> S = TtkSec;
	S.Sort();
	auto Q = [&S](float P) -> float { if (S.Num() == 0) { return -1.f; } const float X = P * float(S.Num() - 1); const int32 I = FMath::FloorToInt(X); const int32 J = FMath::Min(I + 1, S.Num() - 1); return S[I] + (S[J] - S[I]) * (X - float(I)); };
	double Sum = 0.0; for (const float V : S) { Sum += V; }
	UE_LOG(LogTemp, Warning, TEXT("[CC-TTK] %s t=%.2f 口 %d ｜ 敵による撃破 %d（交戦の始めが無い %d）｜ 交戦の始め（%.0f 秒 被弾が無かった後の最初の被弾）から撃破まで: 中央値 %.2f 秒・平均 %.2f・25%% %.2f・75%% %.2f・最短 %.2f・最長 %.2f"),
	       Why, MatchT(), RRi, S.Num() + TtkNoStart, TtkNoStart, Skill::SelfRepairWaitSec, Q(0.5f), S.Num() ? float(Sum / S.Num()) : -1.f, Q(0.25f), Q(0.75f), S.Num() ? S[0] : -1.f, S.Num() ? S.Last() : -1.f);
}

void UXGearCCRules::Kill(AXGearCCPawn* Target, AXGearCCPawn* From, const TCHAR* Kind)
{
	const bool bRdmWasDead = Target->bDead;   // 🔴 RI1 段 4: 入った時にもう倒れていたら、ポーチの砂時計を見張らない（F-9）
	Target->HP = 0.f;
	if (GXGearCCShieldBug != 2) { Target->ShieldL[0] = 0.f; Target->ShieldL[1] = 0.f; }   // 🔴 RI1 段 3: 撃破でシールドは 0（割れに数えない・復帰でも戻らない）
	Target->bShDemoDone = false;
	Target->SetDead(true);
	// 🔴 段 7: 本物が倒れた瞬間に、その分身も同じ刻みで消す（前 = 次の影分身の回り = 送る直前の比べに 1 刻み「本物は倒れた・分身は生きている」が写った）
	for (int32 i = DecoyList.Num() - 1; i >= 0; --i)
	{
		AXGearCCPawn* Dc = DecoyList[i].Get();
		if (Dc && !Dc->IsActorBeingDestroyed() && Dc->DecoyOf.Get() == Target)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 影分身が消えた（本体が倒れた・同じ刻み）"), MatchT());
			Dc->Destroy();
			DecoyList.RemoveAt(i);
			++DecoyGoneWithOwner;
		}
	}
	if (Target->Move) { Target->Move->bFrozen = true; Target->Move->StopNow(); Target->Move->bFlying = false; Target->Move->bAutoLand = false; Target->Move->bFlyDesc = false; Target->Move->FlyGraceT = 0.f; Target->Move->ExtT = 0.f; Target->Move->DashT = 0.f; }   // 🔴 監査 C-1: 撃破で押しと突進も消す
	// 🔴 段 4 波 4: 追い風（アサルト）= 撃破かアシストで突進の再使用が半分
	{
		TArray<AXGearCCPawn*> Cred;
		if (From) { Cred.Add(From); }
		for (int32 i = 0; i < Target->Sk.HitBy.Num(); ++i) { AXGearCCPawn* Hb = Target->Sk.HitBy[i].Get(); if (Hb && Hb != From && Now() - Target->Sk.HitByT[i] <= Skill::AssistSec) { Cred.Add(Hb); } }
		for (AXGearCCPawn* C : Cred) { if (C->RoleIdx == 0 && C->Move && !C->bDead) { C->Move->DashCdT *= Skill::TailwindK; ++Tailwinds; } }
		// 🔴 段 6: 成績（撃破 = とどめ・アシスト = 8 秒以内に当てた味方・被撃破）
		if (From && From->Team != Target->Team) { ++From->CCStats.Kills; TeamKillCall(From); }
		if (From && From->Team != Target->Team) { if (const float* E0 = TtkEngageT0.Find(Target)) { if (*E0 >= 0.f) { TtkSec.Add(Now() - *E0); } else { ++TtkNoStart; } } else { ++TtkNoStart; } }   // 🔴 RI1 段 2（§14.12）
		TtkEngageT0.Remove(Target);
		for (AXGearCCPawn* C : Cred) { if (C != From && C->Team != Target->Team) { ++C->CCStats.Assists; } }
		++Target->CCStats.Deaths;
	}
	{
		// 🔴 段 6 ③: 撃破の列（全員・最後の 6 行）
		FXGearCCKillRow Kr;
		Kr.Killer = From ? From->NameTag : FString(TEXT("—"));
		Kr.Victim = Target->NameTag;
		Kr.KillerTeam = From ? int8(From->Team) : int8(-1);
		Kr.VictimTeam = int8(Target->Team);
		Kr.Time = Now();
		GS->KillFeed.Add(Kr);
		while (GS->KillFeed.Num() > 6) { GS->KillFeed.RemoveAt(0); }
	}
	float Wait = (GS->Phase == EXGearCCPhase::Playing) ? GXGearCCRespawnSec : GXGearCCRespawnEndSec;
	if (GXGearCCTrailRespawnK != 1.f && GS->Score(Target->Team) + GXGearCCTrailGap <= GS->Score(1 - Target->Team)) { Wait *= FMath::Clamp(GXGearCCTrailRespawnK, 0.2f, 2.f); ++TrailRespawnN; }   // 段 8 の候補
	for (FHome& H : Homes) { if (H.P.Get() == Target) { H.RespawnAt = Now() + Wait; if ((RRi & 16) != 0 && !bRdmWasDead) { RdmOnKill(Target, From); } } }   // 🔴 RI1 段 4: 復帰の待ちを決めた直後 = ポーチの砂時計（口 16 が切 = 呼ばない）
	UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 撃破 %s（チーム %s）← %s（%s）｜ 復帰まで %.0f 秒"), MatchT(), *Target->GetName(), Target->Team == 0 ? TEXT("A") : TEXT("B"),
	       From ? *From->GetName() : TEXT("—"), Kind ? Kind : TEXT("?"), Wait);
}

void UXGearCCRules::TickRespawn()
{
	// 🔴 段 4 波 3: 安全の網。落下の下限（param fall_z）より 30 m 下へ落ちた機体は、出撃点へ戻す（倒した数に数えない）
	if (const UXGearCCBoard* Bz = UXGearCCBoard::Get(GetWorld()))
	{
		for (FHome& H : Homes)
		{
			AXGearCCPawn* P = H.P.Get();
			if (!P || P->bDead || float(P->GetActorLocation().Z) / 100.f >= Bz->FallZM - 30.f) { continue; }
			++FellOut;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 落ちた機体 %s（高さ %.1f m）を出撃点へ戻した"), MatchT(), *P->GetName(), float(P->GetActorLocation().Z) / 100.f);
			if (P->Move) { P->Move->bFlying = false; P->Move->bAutoLand = false; P->Move->bFlyDesc = false; P->Move->FlyGraceT = 0.f; }
			P->PlaceAt(H.XY, H.Yaw);
		}
	}
	for (FHome& H : Homes)
	{
		AXGearCCPawn* P = H.P.Get();
		if (!P || H.RespawnAt < 0.f || Now() < H.RespawnAt) { continue; }
		H.RespawnAt = -1.f;
		P->PlaceAt(H.XY, H.Yaw);
		P->HP = P->MaxHP;
		P->SetDead(false);
		ResetSkill(P, true);   // 復帰: EN・繋がり・状態を戻す（奥の手のたまりは持ち越す）
		if (P->Move) { P->Move->bFrozen = false; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 復帰 %s（チーム %s）→ 出撃点 (%.1f, %.1f)・向き 盤面 %.1f°（世界 %.1f°）"), MatchT(), *P->GetName(), P->Team == 0 ? TEXT("A") : TEXT("B"), H.XY.X, H.XY.Y, H.Yaw, FRotator::NormalizeAxis(-H.Yaw));
	}
}

bool UXGearCCRules::InCore(const AXGearCCPawn* P) const
{
	const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	if (!B || !P || P->bDead) { return false; }
	if (P->Move && P->Move->bFlying) { return false; }   // 🔴 段 4 波 3: 飛んでいる機体は制圧に数えない
	if (P->bIsDecoy) { return false; }                   // 🔴 段 4 波 4: 影分身は数えない
	if (P->MapXY().Size() > B->ZoneRM) { return false; }
	float ZF = 0.f;
	if (!P->InteriorFloorZM(ZF)) { ZF = 0.f; }   // くり抜いた内部の無い盤面（盤面 A）= 床 0
	const float Z = float(P->GetActorLocation().Z) / 100.f;
	return Z >= ZF - 1.f && Z <= ZF + GXGearCCCoreH + 1.5f;   // 機体の箱の中心は床 + 約 1 m（浮き + 半高）
}

#if !UE_BUILD_SHIPPING
// 試しの口（tune2・docs/78 §5z-19 の 5）: 試合の N 秒目に、人が操る機体を規則の撃破の道で倒す = 「倒されている間に決着した時の声」の証人
static float GXGearCCRigKillHumanAt = 0.f;
static FAutoConsoleVariableRef CVarXGearCCRigKillHumanAt(TEXT("xgear.CCRigKillHumanAt"), GXGearCCRigKillHumanAt, TEXT("CC test rig (tune2): from this match second on, keep player-controlled pawns dead (kill again on every respawn; 0 = off)"), ECVF_Cheat);
// p253r: 撮るリグ = 制圧の場面を本物の規則の道で起こす（数えた機体の数だけを差し替える）
// RI1 段 2b（C-441 の計器）: 試合の N 秒目に、人が操る機体を 1 回だけ倒す（復帰の後はそのまま）
static float GXGearCCRigKillHumanOnce = 0.f; static TWeakObjectPtr<UWorld> GXGearCCRigKillOnceW;   // 🔴 網の監査 段 2b 1 巡目 気づき 10: 済んだ世界（前 = 世界をまたいで戻らない印 1 つ = 2 試合目に倒れない）
static FAutoConsoleVariableRef CVarXGearCCRigKillHumanOnce(TEXT("xgear.CCRigKillHumanOnce"), GXGearCCRigKillHumanOnce, TEXT("CC test rig (C-441): kill the player-controlled pawns once at this match second (0 = off)"), ECVF_Cheat);
static int32 GXGearCCRigCapShow = 0;
static FAutoConsoleVariableRef CVarXGearCCRigCapShow(TEXT("xgear.CCRigCapShow"), GXGearCCRigCapShow,
	TEXT("CC 撮るリグ: 制圧の場面を順に流す（数字の並び・例 12345）。1 無制圧 → A / 2 無制圧 → B / 3 A の物を B が取り返す / 4 B の物を A が取り返す / 5 = 3 + 進み 50% で 5 秒 止まる。0 = 切"), ECVF_Cheat);
static float GXGearCCRigCapDil = 1.f;
static FAutoConsoleVariableRef CVarXGearCCRigCapDil(TEXT("xgear.CCRigCapDil"), GXGearCCRigCapDil,
	TEXT("CC 撮るリグ: 制圧の場面を流している間の時間の倍率（0.25 = 4 倍ゆっくり）"), ECVF_Cheat);
namespace
{
	struct FXGearRigCap { int32 Show = 0; int32 Digits[8] = { 0 }; int32 NDig = 0; int32 Idx = 0; int32 Ph = 0; float T = 0.f; float StallT = 0.f; bool bActive = false; int32 NA = 0, NB = 0;
	                      TWeakObjectPtr<UWorld> World; float PrevDil = 1.f; };   // 監査 3 巡目 L-2・L-3: 世界が替わったら戻す・時間の倍率は流す前の値へ
	FXGearRigCap GRigCap;
}
#endif

#if !UE_BUILD_SHIPPING
// P1 VFX 第 3 段: 撮るリグ = 可動橋を本物の道（倒れ始めた時刻を配る）で倒す・立て直す。1 = 倒す / 2 = 立て直す（流したら 0 に戻る）
static int32 GXGearCCRigBridge = 0;
static FAutoConsoleVariableRef CVarXGearCCRigBridge(TEXT("xgear.CCRigBridge"), GXGearCCRigBridge, TEXT("CC 撮るリグ: 可動橋を 1 = 倒す / 2 = 立て直す（倒れ始めた時刻を書く = 終盤と同じ道）"), ECVF_Cheat);
#endif

void UXGearCCRules::RigCapTick(float Dt)
{
#if !UE_BUILD_SHIPPING
	RigKill2Tick();   // tune4: 試しの口 xgear.CCRigKill2（Tick には足さない = 同じ種の一致を守る。出荷の版では呼ばない）
	RigDroneTick();   // tune4 の 2 つ目の追記: 試しの口 xgear.CCRigDroneHuman（同じ所 = Tick に足さない）
	if (GXGearCCRigBridge != 0 && GS)
	{
		GS->BridgeFallTime = (GXGearCCRigBridge == 1) ? Now() : -1.f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] 可動橋: %s"), GXGearCCRigBridge == 1 ? TEXT("倒す") : TEXT("立て直す"));
		GXGearCCRigBridge = 0;
	}
	FXGearRigCap& R = GRigCap;
	UWorld* W = GetWorld();
	if (R.World.Get() != W) { R = FXGearRigCap(); R.World = W; }   // L-2: 前の世界の流しを持ち越さない
	if (GXGearCCRigCapShow != R.Show)
	{
		const float KeepDil = R.bActive ? R.PrevDil : ((W && W->GetWorldSettings()) ? W->GetWorldSettings()->TimeDilation : 1.f);
		R = FXGearRigCap();
		R.World = W;
		R.PrevDil = KeepDil;
		R.Show = GXGearCCRigCapShow;
		TArray<int32> D;
		for (int32 v = R.Show; v > 0; v /= 10) { D.Insert(v % 10, 0); }
		for (int32 d : D) { if (d >= 1 && d <= 5 && R.NDig < 8) { R.Digits[R.NDig++] = d; } }
		R.bActive = R.NDig > 0;
		if (W && W->GetWorldSettings()) { W->GetWorldSettings()->SetTimeDilation(R.bActive ? FMath::Clamp(GXGearCCRigCapDil, 0.05f, 4.f) : R.PrevDil); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 流す場面 %d（%d 個）・時間の倍率 %.2f"), MatchT(), R.Show, R.NDig, R.bActive ? GXGearCCRigCapDil : 1.f);
	}
	if (!R.bActive || !GS) { return; }
	static const int32 OwnerOf[6] = { -1, -1, -1, 0, 1, 0 }, CapOf[6] = { -1, 0, 1, 1, 0, 1 };
	const int32 Sc = R.Digits[R.Idx];
	const int32 C = CapOf[Sc];
	R.T += Dt;
	if (R.Ph == 0)
	{
		const int8 O = int8(OwnerOf[Sc]);
		GS->CoreOwner = O; GS->CoreCapTeam = -1; GS->CoreProgress = 0.f; CoreNeut = 0.f; CoreCap = 0.f; bCoreNeedNeut = false;
		GS->SubOwner0 = O; GS->SubOwner1 = O; GS->SubCapTeam0 = -1; GS->SubCapTeam1 = -1;
		for (int32 i = 0; i < 2; ++i) { SubNeut[i] = 0.f; SubCap[i] = 0.f; }
		R.NA = 0; R.NB = 0; R.StallT = 0.f; R.Ph = 1; R.T = 0.f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 場面 %d 始め: 持ち主 %d・制圧する側 %d"), MatchT(), Sc, int32(O), C);
	}
	else if (R.Ph == 1)
	{
		if (R.T >= 1.f) { R.Ph = 2; R.T = 0.f; UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 場面 %d 制圧を始めた"), MatchT(), Sc); }
	}
	else if (R.Ph == 2)
	{
		R.NA = (C == 0) ? 1 : 0; R.NB = (C == 1) ? 1 : 0;
		if (Sc == 5 && GS->CoreProgress >= 0.5f && R.StallT < 5.f)
		{
			if (R.StallT <= 0.f) { UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 場面 %d 両方が居る = 止まる（進み %.2f）"), MatchT(), Sc, GS->CoreProgress); }
			R.StallT += Dt; R.NA = 1; R.NB = 1;
			if (R.StallT >= 5.f) { UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 場面 %d 止まりが解けた"), MatchT(), Sc); }
		}
		if (int32(GS->CoreOwner) == C) { R.Ph = 3; R.T = 0.f; R.NA = 0; R.NB = 0; UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 場面 %d 制圧が済んだ"), MatchT(), Sc); }
	}
	else if (R.T >= 1.5f)
	{
		R.Ph = 0; R.T = 0.f;
		if (++R.Idx >= R.NDig)
		{
			R.bActive = false; R.Show = 0; GXGearCCRigCapShow = 0;
			if (W && W->GetWorldSettings()) { W->GetWorldSettings()->SetTimeDilation(R.PrevDil); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RIGCAP] t=%.2f 流し終わった"), MatchT());
		}
	}
#endif
}

void UXGearCCRules::RigCapN(int32 N[2]) const
{
#if !UE_BUILD_SHIPPING
	if (GRigCap.bActive) { N[0] = GRigCap.NA; N[1] = GRigCap.NB; }
#endif
}

void UXGearCCRules::TickCore(float Dt)
{
	int32 N[2] = { 0, 0 };
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (InCore(*It)) { ++N[FMath::Clamp(It->Team, 0, 1)]; It->StatCapAcc += Dt; const float Qc = FMath::FloorToFloat(It->StatCapAcc); if (It->CCStats.CaptureSec != Qc) { It->CCStats.CaptureSec = Qc; } } }   // 🔴 段 6: 制圧の秒（成績）・監査 段 6 B-2 = 整数に丸めて書く
	RigCapN(N);   // p253r
	GS->CoreInsideCountA = uint8(N[0]);
	GS->CoreInsideCountB = uint8(N[1]);
	const bool bContest = (N[0] > 0 && N[1] > 0);
	if (bContest != GS->bCoreContested)
	{
		GS->bCoreContested = bContest;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f コア: %s（内部 A %d・B %d）"), MatchT(), bContest ? TEXT("争奪") : TEXT("争奪が解けた"), N[0], N[1]);
	}
	int32 Owner = GS->CoreOwner;
	if (bContest) { CoreEmptyT = 0.f; }
	else if (N[0] == 0 && N[1] == 0)
	{
		CoreEmptyT += Dt;
		if (CoreEmptyT >= GXGearCCCapDecaySec && (CoreNeut > 0.f || CoreCap > 0.f))
		{
			CoreNeut = 0.f; CoreCap = 0.f;
			GS->CoreCapTeam = -1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f コア: 途中の制圧が 0 に戻った（%.0f 秒 誰も居ない）"), MatchT(), GXGearCCCapDecaySec);
		}
	}
	else
	{
		CoreEmptyT = 0.f;
		const int32 T = (N[0] > 0) ? 0 : 1;
		if (T == Owner)
		{
			if (CoreNeut > 0.f || CoreCap > 0.f) { CoreNeut = 0.f; CoreCap = 0.f; GS->CoreCapTeam = -1; }   // 持ち主だけが居る = 相手の途中の制圧は消える
		}
		else
		{
			const float K = ((N[T] >= 3) ? 1.5f : ((N[T] == 2) ? 1.25f : 1.f)) * ((Now() < CapBoostUntil[T]) ? Skill::ImpactCapK : 1.f);   // 🔴 段 4 波 4: ゲートインパクトの後 6 秒 = × 2
			if (GS->CoreCapTeam != T)
			{
				GS->CoreCapTeam = int8(T);
				CoreNeut = 0.f; CoreCap = 0.f;
				bCoreNeedNeut = (Owner != -1);
				UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f コア: 制圧が始まった チーム %s（%d 機 = ×%.2f・%s）"), MatchT(), T == 0 ? TEXT("A") : TEXT("B"), N[T], K,
				       bCoreNeedNeut ? TEXT("中立化から") : TEXT("中立 = 制圧から"));
			}
			if (Owner != -1)
			{
				CoreNeut += Dt * K / FMath::Max(GXGearCCCoreNeutSec, 0.01f);
				if (CoreNeut >= 1.f)
				{
					CoreNeut = 1.f;
					GS->CoreOwner = -1;
					Owner = -1;
					UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f コア: 中立化（チーム %s が剥がした）"), MatchT(), T == 0 ? TEXT("A") : TEXT("B"));
				}
			}
			else
			{
				CoreCap += Dt * K / FMath::Max(GXGearCCCoreCapSec, 0.01f);
				if (CoreCap >= 1.f)
				{
					GS->CoreOwner = int8(T);
					Owner = T;
					CoreLastOwner = T;
					CoreNeut = 0.f; CoreCap = 0.f;
					GS->CoreCapTeam = -1;
					UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f コア: 制圧 = チーム %s の物"), MatchT(), T == 0 ? TEXT("A") : TEXT("B"));
				}
			}
		}
	}
	// 進み（HUD の棒）: 中立化 4 + 制圧 6 を 1 本に（中立から始めたときは制圧だけ）
	const float NS = GXGearCCCoreNeutSec, CS = GXGearCCCoreCapSec;
	GS->CoreProgress = (GS->CoreCapTeam < 0) ? 0.f : (bCoreNeedNeut ? (CoreNeut * NS + CoreCap * CS) / FMath::Max(NS + CS, 0.01f) : CoreCap);
	// 得点: コアを持ち・内部に味方が居て・敵が居ない間 1 P/s + 持っているサブ拠点 1 つごとに +1
	if (Owner >= 0 && N[Owner] > 0 && N[1 - Owner] == 0)
	{
		float Rate = 1.f + ((GS->SubOwner0 == Owner) ? 1.f : 0.f) + ((GS->SubOwner1 == Owner) ? 1.f : 0.f);
		if (GXGearCCEndgameScoreK != 1.f && (GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime)) { Rate *= FMath::Clamp(GXGearCCEndgameScoreK, 0.25f, 4.f); }   // 段 8 の候補
		if (Owner == 0) { GS->ScoreA += Rate * Dt; } else { GS->ScoreB += Rate * Dt; }
	}
	else if (GXGearCCContestMajorityK > 0.f && Owner >= 0 && N[Owner] > N[1 - Owner] && N[1 - Owner] > 0)
	{
		// 🔴 候補の規則（既定 切）: 争奪でも、持ち主の方が多ければ K 倍で入る
		const float Rate = (1.f + ((GS->SubOwner0 == Owner) ? 1.f : 0.f) + ((GS->SubOwner1 == Owner) ? 1.f : 0.f)) * GXGearCCContestMajorityK;
		if (Owner == 0) { GS->ScoreA += Rate * Dt; } else { GS->ScoreB += Rate * Dt; }
		ContestMajoritySec += Dt;
	}
}

void UXGearCCRules::TickSubs(float Dt)
{
	for (int32 i = 0; i < SubXY.Num() && i < 2; ++i)
	{
		int32 N[2] = { 0, 0 };
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
		{
			if (!It->bDead && !It->bIsDecoy && !(It->Move && It->Move->bFlying) && FVector2D::Distance(It->MapXY(), SubXY[i]) <= GXGearCCSubR) { ++N[FMath::Clamp(It->Team, 0, 1)]; }
		}
		RigCapN(N);   // p253r
		int8& Owner = (i == 0) ? GS->SubOwner0 : GS->SubOwner1;
		int8& CapTeam = (i == 0) ? GS->SubCapTeam0 : GS->SubCapTeam1;
		float& Prog = (i == 0) ? GS->SubProgress0 : GS->SubProgress1;
		if (N[0] > 0 && N[1] > 0) { SubEmptyT[i] = 0.f; }
		else if (N[0] == 0 && N[1] == 0)
		{
			SubEmptyT[i] += Dt;
			if (SubEmptyT[i] >= GXGearCCCapDecaySec && (SubNeut[i] > 0.f || SubCap[i] > 0.f)) { SubNeut[i] = 0.f; SubCap[i] = 0.f; CapTeam = -1; }
		}
		else
		{
			SubEmptyT[i] = 0.f;
			const int32 T = (N[0] > 0) ? 0 : 1;
			if (T == Owner) { SubNeut[i] = 0.f; SubCap[i] = 0.f; CapTeam = -1; }
			else
			{
				if (CapTeam != T) { CapTeam = int8(T); SubNeut[i] = 0.f; SubCap[i] = 0.f; bSubNeedNeut[i] = (Owner != -1); }
				if (Owner != -1)
				{
					SubNeut[i] += Dt / FMath::Max(GXGearCCSubNeutSec, 0.01f);
					if (SubNeut[i] >= 1.f) { SubNeut[i] = 1.f; Owner = -1; UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f サブ拠点 %d: 中立化（チーム %s）"), MatchT(), i, T == 0 ? TEXT("A") : TEXT("B")); }
				}
				else
				{
					SubCap[i] += Dt / FMath::Max(GXGearCCSubCapSec, 0.01f);
					if (SubCap[i] >= 1.f)
					{
						Owner = int8(T);
						SubNeut[i] = 0.f; SubCap[i] = 0.f; CapTeam = -1;
						UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f サブ拠点 %d: 制圧 = チーム %s の物（居なくても持ったまま）"), MatchT(), i, T == 0 ? TEXT("A") : TEXT("B"));
					}
				}
			}
		}
		const float NS = GXGearCCSubNeutSec, CS = GXGearCCSubCapSec;
		Prog = (CapTeam < 0) ? 0.f : (bSubNeedNeut[i] ? (SubNeut[i] * NS + SubCap[i] * CS) / FMath::Max(NS + CS, 0.01f) : SubCap[i]);
	}
}

void UXGearCCRules::TickClock(float Dt)
{
	const float T = GS->Elapsed();
	if (GS->ScoreA >= GS->TargetScore || GS->ScoreB >= GS->TargetScore) { EndMatch(TEXT("勝利の点に届いた")); return; }
	if (GS->Phase == EXGearCCPhase::Playing && T >= GS->EndgameAtSec) { EnterEndgame(); }
	if (GS->Phase != EXGearCCPhase::Overtime && T >= GS->MatchLengthSec)
	{
		// 延長: 点差 ≤ 上限で、負けている側がコアの内部に居る
		const float Gap = FMath::Abs(GS->ScoreA - GS->ScoreB);
		const int32 Loser = (GS->ScoreA < GS->ScoreB) ? 0 : ((GS->ScoreB < GS->ScoreA) ? 1 : -1);
		const bool bLoserIn = (Loser == 0) ? (GS->CoreInsideCountA > 0) : ((Loser == 1) ? (GS->CoreInsideCountB > 0) : false);
		if (Loser >= 0 && Gap <= GXGearCCOvertimeGap && bLoserIn)
		{
			GS->Phase = EXGearCCPhase::Overtime;
			OvertimeStart = Now();
			LoserOutT = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 相 = 延長（点差 %.1f ≤ %.0f・負けているチーム %s が内部に居る）"), MatchT(), Gap, GXGearCCOvertimeGap, Loser == 0 ? TEXT("A") : TEXT("B"));
		}
		else { EndMatch(TEXT("時間切れ")); return; }
	}
	if (GS->Phase == EXGearCCPhase::Overtime)
	{
		const int32 Loser = (GS->ScoreA < GS->ScoreB) ? 0 : ((GS->ScoreB < GS->ScoreA) ? 1 : -1);
		const bool bLoserIn = (Loser == 0) ? (GS->CoreInsideCountA > 0) : ((Loser == 1) ? (GS->CoreInsideCountB > 0) : false);
		LoserOutT = bLoserIn ? 0.f : (LoserOutT + Dt);
		if (Now() - OvertimeStart >= GXGearCCOvertimeSec) { EndMatch(TEXT("延長の上限")); }
		else if (LoserOutT >= 3.f) { EndMatch(TEXT("延長: 負けている側が内部から 3 秒 居なくなった")); }
	}
}

void UXGearCCRules::TickBases(float Dt)
{
	// 自陣の拠点の区画で回復（docs/89 §2: 200 HP/s）
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (P->bDead || P->HP >= P->MaxHP || !InBase(P->Team, P->MapXY())) { continue; }
		P->HP = FMath::Min(P->MaxHP, P->HP + BaseHealPerSec * Dt);
	}
	// 🔴 段 5（docs/89 §2）: 修理点（資源点）= 2 秒被弾が無ければ 120 HP/s + EN の回復。どちらのチームも使える・影分身は数えない
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (P->bDead || P->bIsDecoy || P->MaxHP <= 0.f || Now() - P->Sk.LastHurtTime < RepairDelaySec) { continue; }
		const FVector2D XY = P->MapXY();
		bool bAt = false;
		for (const FVector2D& R : RepairXY) { if (FVector2D::DistSquared(XY, R) <= RepairRM * RepairRM) { bAt = true; break; } }
		if (!bAt) { continue; }
		const float H0 = P->HP;
		P->HP = FMath::Min(P->MaxHP, P->HP + RepairHPPerSec * Dt);
		RepairHealed += double(P->HP - H0);
		P->Sk.EN = FMath::Min(100.f, P->Sk.EN + RepairENPerSec * Dt);
	}
}

void UXGearCCRules::AdoptLateJoiners()
{
	// 後から入ってきた持ち主の機体（描かないサーバーに繋いだクライアント）を規則に載せる: 規則の側が出撃点へ置いた後（bSpawnPlaced）
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (!P->bSpawnPlaced || Homes.ContainsByPredicate([P](const FHome& H) { return H.P.Get() == P; })) { continue; }
		FHome H;
		H.P = P;
		H.XY = P->MapXY();
		H.Yaw = P->MapYawDeg();
		Homes.Add(H);
		P->DetSerial = Homes.Num();   // 🔴 C-381: 機体の番号 = 並べた順（1〜）
		P->MaxHP = RoleHP[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];
		P->HP = P->MaxHP;
		P->SetDead(false);
		ResetSkill(P, false);
		if (P->Move) { P->Move->bFrozen = !InPlay(); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-DET] 後から入った機体の番号: %d=%s/%s"), P->DetSerial, *P->GetName(), *P->NameTag);
		UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 後から入った機体を載せた %s（チーム %s・%s・HP %.0f）"), MatchT(), *P->GetName(), P->Team == 0 ? TEXT("A") : TEXT("B"),
		       Roles[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)].Name, P->MaxHP);
	}
}

// 🔴 段 5（動く的の T3）: 人（クライアント）を内部の真ん中へ 1 回置き、相手のチームの HP を満のままにする（倒れて標本が減らない）。的の動きは bot の側（xgear.CCBotDummy 1）
static int32 GXGearCCMoveTargets = 0;
static FAutoConsoleVariableRef CVarXGearCCMoveTargets(TEXT("xgear.CCMoveTargets"), GXGearCCMoveTargets,
	TEXT("CC 規則の試し（動く的の T3）: 1 = 人の機体を内部の真ん中へ置き、相手のチームの機体の HP を満のままにする。既定 0"));

// 🔴 docs/78 §5z-16（段 1）: 機体とスキルの調整の台本。真 = この回りは台本が持った
bool UXGearCCRules::TickTestTune()
{
	if ((GXGearCCRuleTest == 28 || GXGearCCRuleTest == 29) && InPlay())
	{
		// 🔴 docs/78 §5z-16 段 1 の診断（直す前に再現・振る舞いは変えない）
		//   台本 28 = 着地の硬直の再現: Ric の 12-07 のログで、飛んでいたオペレーターが盤面 (−112.3, −98.5) で入力ありのまま 8 秒動かなかった所。
		//     段 1: その点の飛ぶ高さから、機体の当たりを 5° 刻みに水平へ 40 m・真下へ掃いて、止める物の名前と類を出す（床の読みも出す）
		//     段 2〜: 手前から飛んで来て（向き = ログの 149°）その点で EN を切らす。変種 = xgear.CCRuleTestSide（0 = 何も押さない / 1 = EN 切れの 0.3 秒後に中州の中心の床を指して右クリック / 2 = 北 12 m の床を指す）
		//     状態（飛行・自動・降下・猶予・落下・支え）が変わるたびに 1 行・自動の着地で 1 秒 動かなければ、行く先と真下へ掃いて止めた物を出す
		//   台本 29 = コアの結晶の輪の走査: 機体の当たりを r 44 → 26 m へ水平に、1° 刻み × 高さの組で掃く。地上の高さで開く角度の帯 = 入口 4 つ（計器の証人）・床 + 4〜5 m で開く帯 = すき間
		AXGearCCPawn* O = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (!P->IsPlayerControlled() && P->Team == 0 && P->RoleIdx == 3) { O = P; break; } } }
		UPrimitiveComponent* Pc = (O && O->Move) ? Cast<UPrimitiveComponent>(O->Move->UpdatedComponent) : nullptr;
		if (!O || !O->Move || !Pc)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 %d: A のオペレーターが居ない = 何も測っていない"), GXGearCCRuleTest); }
			return true;
		}
		const float T = GS->Elapsed();
		UXGearCCMovement* M = O->Move;
		UWorld* Wd = GetWorld();
		auto Desc = [](const FHitResult& H) -> FString
		{
			const AActor* A = H.GetActor();
			FString Tg;
			if (A) { int32 n = 0; for (const FName& N : A->Tags) { const FString S = N.ToString(); if (S.StartsWith(TEXT("CC"))) { Tg += (n ? TEXT(",") : TEXT("")) + S; if (++n >= 4) { break; } } } }
			const UPrimitiveComponent* C = H.GetComponent();
			return FString::Printf(TEXT("%s〔%s〕/%s・種類 %d・印 %s・当たった点 z %.2f m"), A ? *A->GetName() : TEXT("?"), A ? *A->GetClass()->GetName() : TEXT("?"), C ? *C->GetName() : TEXT("?"),
			                       C ? int32(C->GetCollisionObjectType()) : -1, Tg.IsEmpty() ? TEXT("—") : *Tg, float(H.ImpactPoint.Z) / 100.f);
		};
		auto HullSweep = [&](const FVector& A, const FVector& B, float WorldYaw, FHitResult& Out) -> bool
		{
			TArray<FHitResult> Hits;
			FComponentQueryParams Q(SCENE_QUERY_STAT(XGearCCTest28), O);
			Wd->ComponentSweepMulti(Hits, Pc, A, B, FQuat(FRotator(0.f, WorldYaw, 0.f)), Q);
			float Best = 2.f; bool bAny = false;
			for (const FHitResult& H : Hits) { if (H.bBlockingHit && H.Time < Best) { Best = H.Time; Out = H; bAny = true; } }
			return bAny;
		};
		if (GXGearCCRuleTest == 29)
		{
			O->SetDrive(0.f, 0.f, true); M->bSkillAlt = false;
			if (TestStep == 0 && T >= 3.f)
			{
				++TestStep;
				static const float Zs[] = { -5.35f, -4.0f, -3.0f, -2.0f, -1.4f, -0.85f, -0.3f, 0.5f, 1.5f, 2.5f, 3.2f, 3.8f, 4.5f, 5.5f, 7.0f, 9.0f };
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 29: コアの結晶の輪を掃く（機体の当たり 半 %.2f × %.2f × %.2f m・r 44 → 26 m・1° 刻み・高さ %d 通り = 機体の中心の世界の高さ）"), T, M->HalfLenCm / 100.f, M->HalfWidCm / 100.f, M->HalfHeightCm / 100.f, int32(UE_ARRAY_COUNT(Zs)));
				for (const float Zm : Zs)
				{
					bool Open[360]; int32 NOpen = 0, NStart = 0;
					for (int32 k = 0; k < 360; ++k)
					{
						const float A = FMath::DegreesToRadians(float(k));
						const FVector P0 = UXGearCCBoard::MapToWorld(FVector2D(44.f * FMath::Cos(A), 44.f * FMath::Sin(A)), Zm * 100.f);
						const FVector P1 = UXGearCCBoard::MapToWorld(FVector2D(26.f * FMath::Cos(A), 26.f * FMath::Sin(A)), Zm * 100.f);
						FHitResult H;
						const bool bHit = HullSweep(P0, P1, float((P1 - P0).Rotation().Yaw), H);
						if (bHit && H.bStartPenetrating) { ++NStart; }
						Open[k] = !bHit;
						if (Open[k]) { ++NOpen; }
					}
					FString Spans; int32 NSpan = 0;
					if (NOpen == 360) { Spans = TEXT("全周"); NSpan = 1; }
					else
					{
						int32 k0 = 0; while (k0 < 360 && Open[k0]) { ++k0; }   // 閉じている所から始める（帯が 0° をまたいでも 1 つに数える）
						for (int32 i = 0; i < 360; )
						{
							const int32 k = (k0 + i) % 360;
							if (!Open[k]) { ++i; continue; }
							int32 Len = 0; while (Len < 360 && Open[(k + Len) % 360]) { ++Len; }
							++NSpan;
							if (NSpan <= 14) { Spans += FString::Printf(TEXT("%s%d〜%d°"), Spans.IsEmpty() ? TEXT("") : TEXT("・"), k, (k + Len - 1) % 360); }
							i += Len;
						}
					}
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 29 高さ z %.2f m: 開いている %d°・帯 %d 個（%s）・始点が物の中 %d°"), Zm, NOpen, NSpan, Spans.IsEmpty() ? TEXT("なし") : *Spans, NStart);
				}
			}
			return true;
		}
		// ---- 台本 28 ----
		const FVector2D Bm(-112.3f, -98.5f);
		const int32 Var = FMath::Clamp(FMath::RoundToInt(GXGearCCRuleTestSide), 0, 2);   // 既定の −90 は 0 と読む
		const float YawM = 149.f;
		const FVector2D DirM(FMath::Cos(FMath::DegreesToRadians(YawM)), FMath::Sin(FMath::DegreesToRadians(YawM)));
		auto PlaceFlying = [&](const FVector2D& Mp, float En)
		{
			O->PlaceAt(Mp, YawM);
			FVector L = O->GetActorLocation();
			const float FloorZ = float(L.Z) - M->HoverCm() - M->HalfHeightCm;
			L.Z += Skill::FlyHeightM * 100.f;
			O->SetActorLocation(L, false, nullptr, ETeleportType::TeleportPhysics);
			M->bFlying = true; M->bAutoLand = false; M->bFlyDesc = false; M->bFlyGraced = false; M->FlyGraceT = 0.f; M->FlyAutoT = 0.f; M->bDropping = false; M->bFallSupported = false;
			M->FlyBaseZCm = FloorZ; M->FlyEN = En;
			return FloorZ;
		};
		static int32 St28 = -1; static FVector Pos1s = FVector::ZeroVector; static float Pos1sT = 0.f, EnOutT = -1.f; static bool bStuckLogged = false;
		M->bSkillAlt = false;
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			O->SetDrive(0.f, 0.f, true);
			const float Fz = PlaceFlying(Bm, 100.f);
			const FVector L = O->GetActorLocation();
			float Zf = 0.f, Zc = 0.f;
			const bool bAny = M->FlyFloorBelow(L, O->GetActorRotation().Yaw, Zf), bClear = M->FlyClearAt(L, O->GetActorRotation().Yaw, Zc);
			FHitResult Hd; FCollisionQueryParams Qd(SCENE_QUERY_STAT(XGearCCTest28d), false, O);
			const bool bLine = Wd->LineTraceSingleByChannel(Hd, L, L - FVector(0.f, 0.f, 5000.f), ECC_Visibility, Qd);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 段 1: 盤面 (%.1f, %.1f) の飛ぶ高さに置いた（置いた床 z %.2f m・機体 z %.2f m）｜ 飛行の床の読み = 下に床 %d（z %.2f m）・降りてよい床 %d ｜ 真下の線: %s"), T,
			       Bm.X, Bm.Y, Fz / 100.f, float(L.Z) / 100.f, bAny ? 1 : 0, Zf / 100.f, bClear ? 1 : 0, bLine ? *Desc(Hd) : TEXT("何にも当たらない"));
			FHitResult Hv;
			if (HullSweep(L, FVector(L.X, L.Y, Fz + M->HoverCm() + M->HalfHeightCm), O->GetActorRotation().Yaw, Hv)) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 28 段 1 真下へ掃く: 止まった（高さ %.2f m で）= %s"), float(Hv.Location.Z) / 100.f, *Desc(Hv)); }
			else { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 28 段 1 真下へ掃く: 床まで何にも当たらない")); }
			TMap<FString, FVector2D> Who;   // 物 → (数, いちばん近い距離 m)
			TMap<FString, FString> WhoDeg;
			int32 NBlock = 0;
			for (int32 k = 0; k < 72; ++k)
			{
				const float A = FMath::DegreesToRadians(float(k) * 5.f);
				const FVector2D To = Bm + FVector2D(FMath::Cos(A), FMath::Sin(A)) * 40.f;
				const FVector P1 = UXGearCCBoard::MapToWorld(To, float(L.Z));
				FHitResult H;
				if (!HullSweep(L, P1, float((P1 - L).Rotation().Yaw), H)) { continue; }
				++NBlock;
				const FString Key = Desc(H).Left(Desc(H).Find(TEXT("・当たった点")));
				FVector2D& V = Who.FindOrAdd(Key, FVector2D(0.f, 1e9f));
				V.X += 1.f; V.Y = FMath::Min(V.Y, double(H.Time * 40.f));
				FString& Dg = WhoDeg.FindOrAdd(Key); if (Dg.Len() < 60) { Dg += FString::Printf(TEXT("%s%d"), Dg.IsEmpty() ? TEXT("") : TEXT(" "), k * 5); }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 28 段 1 水平へ掃く（飛ぶ高さ・5° 刻み 72 本・各 40 m）: 止められた %d 本・止めた物 %d 種"), NBlock, Who.Num());
			for (const TPair<FString, FVector2D>& Kv : Who) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 　止めた物: %s ｜ %d 本・いちばん近い %.1f m・向き（盤面の角）%s"), *Kv.Key, int32(Kv.Value.X), float(Kv.Value.Y), *WhoDeg[Kv.Key]); }
		}
		static TArray<FVector2D> Bad28;   // 止まる着地の点（盤面）
		auto ColumnBlock = [&](const FVector2D& ArrW, float FromZ, float FloorZ, FHitResult& Out) -> bool
		{
			// 降りる柱（今の高さ → 床 + 浮き + 半高）を機体の当たりで掃く。着く高さより 6 cm 以上 上で止まれば「止まる」
			const float EndZ = FloorZ + M->HoverCm() + M->HalfHeightCm;
			if (!HullSweep(FVector(ArrW.X, ArrW.Y, FromZ), FVector(ArrW.X, ArrW.Y, EndZ), 0.f, Out)) { return false; }
			return Out.Location.Z > EndZ + 6.f;
		};
		if (TestStep == 1 && T >= 6.f)
		{
			++TestStep;
			O->SetDrive(0.f, 0.f, true);
			Bad28.Reset();
			int32 NStart = 0, NFound = 0, NBlock = 0, NClear = 0, NClearBlock = 0;
			TMap<FString, int32> Who, WhoC;
			for (int32 ix = -22; ix <= 22; ++ix) { for (int32 iy = -20; iy <= 20; ++iy)
			{
				const FVector2D Mp(float(ix) * 10.f, float(iy) * 10.f);
				FVector From = UXGearCCBoard::MapToWorld(Mp, 4000.f);
				float Zf = 0.f;
				if (!M->FlyFloorBelow(From, 0.f, Zf)) { continue; }   // 下に床の在る出発点だけ
				From.Z = Zf + Skill::FlyHeightM * 100.f + M->HoverCm() + M->HalfHeightCm;
				++NStart;
				// 手で降りる（右クリック）: その場が「降りてよい床」なら、その柱
				float Zc = 0.f;
				if (M->FlyClearAt(From, 0.f, Zc))
				{
					++NClear;
					FHitResult Hc;
					if (ColumnBlock(FVector2D(From.X, From.Y), float(From.Z), Zc, Hc)) { ++NClearBlock; WhoC.FindOrAdd(Desc(Hc).Left(Desc(Hc).Find(TEXT("・当たった点")))) += 1; }
				}
				// 自動の着地: 選んだ点の 1 m 手前（到着の許し）の柱
				FVector2D Pt;
				if (!M->FlyFindLanding(From, Pt)) { continue; }
				++NFound;
				const FVector2D To(Pt.X - From.X, Pt.Y - From.Y);
				const float Dl = float(To.Size());
				const FVector2D Arr = (Dl > 100.f) ? Pt - To / Dl * 100.f : FVector2D(From.X, From.Y);
				float Za = 0.f;
				if (!M->FlyFloorBelow(FVector(Arr.X, Arr.Y, From.Z), 0.f, Za)) { continue; }
				FHitResult Hb;
				if (ColumnBlock(Arr, float(From.Z), Za, Hb))
				{
					++NBlock;
					Who.FindOrAdd(Desc(Hb).Left(Desc(Hb).Find(TEXT("・当たった点")))) += 1;
					if (Bad28.Num() < 2) { Bad28.Add(UXGearCCBoard::WorldToMap(FVector(Pt.X, Pt.Y, 0.f))); Bad28.Add(Mp); }   // 着地の点・出発点
				}
			} }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 走査: 床の上の出発点 %d（盤面 10 m 刻み・飛ぶ高さ）→ 自動の着地の点が見つかった %d・着く位置の柱で機体が止まる %d %s ｜ その場が「降りてよい床」 %d・その柱で止まる %d %s"), T,
			       NStart, NFound, NBlock, (NBlock == 0 && NFound > 0) ? TEXT("✅") : TEXT("🔴"), NClear, NClearBlock, (NClearBlock == 0 && NClear > 0) ? TEXT("✅") : TEXT("🔴"));
			for (const TPair<FString, int32>& Kv : Who) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 　自動の着地を止める物: %s ｜ %d 点"), *Kv.Key, Kv.Value); }
			for (const TPair<FString, int32>& Kv : WhoC) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 　手の降下を止める物: %s ｜ %d 点"), *Kv.Key, Kv.Value); }
			if (Bad28.Num() >= 2) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 　最初の 1 つ: 出発 盤面 (%.1f, %.1f) → 着地の点 (%.1f, %.1f)"), Bad28[1].X, Bad28[1].Y, Bad28[0].X, Bad28[0].Y); }
		}
		// 段 3・4（8 秒 / 26 秒）= 走査が見つけた出発点から、EN 切れ・猶予を使った後の姿で置く → 運動が自分で着地の点を選んで降りる（台本は点を入れない）。2 回
		if ((TestStep == 2 && T >= 8.f) || (TestStep == 4 && T >= 26.f))
		{
			++TestStep;
			{
				// 🔴 直した後は走査で止まる点が 0 = 直す前に止まった出発点（t1_28b.log）から同じ姿で置く
				const FVector2D Base28 = (Bad28.Num() >= 2) ? Bad28[1] : FVector2D(-100.f, 0.f);
				const FVector2D St = (TestStep == 3) ? Base28 : (Base28 + FVector2D(0.6f, -0.4f));   // 2 回目は出発点を少しずらす
				PlaceFlying(St, 0.f);
				M->bFlyGraced = true; M->FlyGraceT = 0.05f;
				St28 = -1; bStuckLogged = false; Pos1s = O->GetActorLocation(); Pos1sT = T; EnOutT = T;
				TestStartCm = FVector(float(M->FlyAutoGiveUps), float(M->FlyLands), T);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 再現 %d: 盤面 (%.1f, %.1f) の飛ぶ高さに EN 0・猶予を使った後の姿で置いた（着地の点は運動が自分で選ぶ）"), T, (TestStep == 3) ? 1 : 2, St.X, St.Y);
			}
		}
		if (TestStep == 3 || TestStep == 5)
		{
			O->SetDrive(1.f, 0.f, false);   // 🔴 Ric のログと同じ = 前へ入れたまま（自動の着地の間は運動が入力を捨てる）
			const FVector2D Mp = O->MapXY();
			const int32 Code = (M->bFlying ? 1 : 0) | (M->bAutoLand ? 2 : 0) | (M->bFlyDesc ? 4 : 0) | (M->FlyGraceT > 0.f ? 8 : 0) | (M->bDropping ? 16 : 0) | (M->bFallSupported ? 32 : 0);
			if (Code != St28)
			{
				St28 = Code;
				const FVector2D Ld = UXGearCCBoard::WorldToMap(FVector(M->LandXCm, M->LandYCm, 0.f));
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 状態: 飛行 %d・自動 %d・降下 %d・猶予 %.2f・落下 %d・支え %d ｜ 盤面 (%.1f, %.1f)・基準の床からの高さ %.2f m・速さ %.1f ｜ 着地の点 (%.1f, %.1f) まで %.1f m ｜ 降りた %d・自動で探した %d・やめた %d・戻した %d"), T,
				       M->bFlying ? 1 : 0, M->bAutoLand ? 1 : 0, M->bFlyDesc ? 1 : 0, M->FlyGraceT, M->bDropping ? 1 : 0, M->bFallSupported ? 1 : 0, Mp.X, Mp.Y, (float(O->GetActorLocation().Z) - M->FlyBaseZCm) / 100.f, M->FwdSpeedMps,
				       Ld.X, Ld.Y, float(FVector2D::Distance(Ld, Mp)), M->FlyLands, M->FlyAutoFinds, M->FlyAutoGiveUps, M->FlyUnstucks);
			}
			if (T - Pos1sT >= 1.f)
			{
				const FVector Lc = O->GetActorLocation();
				const float Mv = float(FVector::Dist(Lc, Pos1s));
				if (M->bFlying && M->bAutoLand && Mv < 20.f)
				{
					FHitResult Hv;
					const bool bV = HullSweep(Lc, FVector(Lc.X, Lc.Y, M->FlyBaseZCm + M->HoverCm() + M->HalfHeightCm), O->GetActorRotation().Yaw, Hv);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 🔴 止まっている（1 秒で動いた %.2f m・入力 前へ 1.00・降下 %d・自動の秒 %.1f・基準の床からの高さ %.2f m）｜ 真下へ掃く: %s"), T, Mv / 100.f, M->bFlyDesc ? 1 : 0, M->FlyAutoT,
					       (float(Lc.Z) - M->FlyBaseZCm) / 100.f, bV ? *Desc(Hv) : TEXT("当たらない"));
					bStuckLogged = true;
				}
				Pos1s = Lc; Pos1sT = T;
			}
			if (T >= TestStartCm.Z + 16.f)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 再現 %d の結果: 飛行 %d・盤面 (%.1f, %.1f)・降りた +%d・やめた +%d・止まりの行 %d %s"), T, (TestStep == 3) ? 1 : 2, M->bFlying ? 1 : 0, Mp.X, Mp.Y,
				       M->FlyLands - int32(TestStartCm.Y), M->FlyAutoGiveUps - int32(TestStartCm.X), bStuckLogged ? 1 : 0,
				       (!M->bFlying && M->FlyAutoGiveUps == int32(TestStartCm.X) && !bStuckLogged) ? TEXT("✅ 止まらずに降りた") : TEXT("🔴 止まった（再現）"));
				++TestStep;
			}
		}
		return true;
	}
	if (GXGearCCRuleTest == 30 && InPlay())
	{
		// 台本 30（docs/78 §5z-15・加速パネル）。S = サポートの bot・Al = 同じチームの別の機体（アサルトが居ればアサルト）・Fo = 相手のチームの機体
		AXGearCCPawn* S = nullptr; AXGearCCPawn* Al = nullptr; AXGearCCPawn* Fo = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 2 && P->Move) { S = P; break; } } }
		if (S)
		{
			for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P != S && P->Team == S->Team && P->Move && (!Al || P->RoleIdx == 0)) { Al = P; } } }
			for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != S->Team && P->Move) { Fo = P; break; } } }
		}
		if (!S || !Al || !Fo)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 30: サポートの bot・味方・相手がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		auto NPan = [&]() { int32 N = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7 && int32(Fd.Team) == S->Team) { ++N; } } return N; };
		auto PanAt = [&](const FVector2D& Mp) { for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7 && FVector2D::Distance(UXGearCCBoard::WorldToMap(FVector(Fd.Pos)), Mp) < 2.f) { return true; } } return false; };
		static float PressAt = -1.f; static int32 Rej0 = 0; static float VMax = 0.f, RMax = 0.f; static bool bFell = false;
		S->Move->bSkillQ = (PressAt >= 0.f && T >= PressAt && T < PressAt + 0.15f);
		auto Step = [&](int32 N, float At) { return TestStep == N && T >= At; };
		if (TestStep == 2) { S->SetDrive(1.f, 0.f, false); }   // ① の続き: 毎回り前へ（リグの入力は回りごとに入れる）
		AXGearCCPawn* Aq = nullptr;   // ⑥ のアサルト（どちらのチームでも）
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 0 && P->Move) { Aq = P; break; } } }
		if (!Aq) { Aq = Al; }
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		const FVector2D P0(125.f, 0.f);
		if (Step(0, 3.f))
		{
			++TestStep;
			S->PlaceAt(P0, 0.f); S->SetDrive(0.f, 0.f, true);
			Al->PlaceAt(FVector2D(30.f, -150.f), 90.f); Al->SetDrive(0.f, 0.f, true);
			Fo->PlaceAt(FVector2D(-30.f, -150.f), 90.f); Fo->SetDrive(0.f, 0.f, true);
			S->Sk.PanelReadyAt = 0.f; PressAt = T + 0.5f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30: 置いた（サポート %s 盤面 125, 0 東向き・味方 %s〔役 %d〕・相手 %s）・ビット %d"), T, *S->GetName(), *Al->GetName(), Al->RoleIdx, *Fo->GetName(), RTune);
		}
		else if (Step(1, 4.3f))
		{
			++TestStep;
			const bool b = NPan() == 1 && PanAt(P0) && Now() < S->Sk.PanelUntil && FMath::IsNearlyEqual(S->Move->SpeedK, Tune::PanelK, 0.011f) && Now() < S->Sk.PanelReadyAt;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ① 置く + 自分も加速: パネル %d 枚・その場に在る %d・サポートの速さの倍率 %.2f・加速の残り %.1f 秒・再使用まで %.0f 秒 %s"), T,
			       NPan(), PanAt(P0) ? 1 : 0, S->Move->SpeedK, S->Sk.PanelUntil - Now(), S->Sk.PanelReadyAt - Now(), Ok(b));
			S->SetDrive(1.f, 0.f, false);
		}
		else if (Step(2, 6.0f))
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ① の続き: サポートの速さ %.1f m/s（巡航 15.0 × 1.5 = 22.5 が頭打ち）%s"), T, S->Move->FwdSpeedMps, Ok(S->Move->FwdSpeedMps > 15.0f * 1.25f));
			S->SetDrive(0.f, 0.f, true);
		}
		else if (Step(3, 8.5f)) { ++TestStep; S->PlaceAt(FVector2D(60.f, -150.f), 90.f); Al->PlaceAt(P0, 90.f); }
		else if (Step(4, 9.1f))
		{
			++TestStep;
			const bool b = Now() < Al->Sk.PanelUntil && FMath::IsNearlyEqual(Al->Move->SpeedK, Tune::PanelK, 0.011f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ② 味方が踏む: 加速の残り %.1f 秒・速さの倍率 %.2f %s"), T, Al->Sk.PanelUntil - Now(), Al->Move->SpeedK, Ok(b));
			Al->PlaceAt(FVector2D(30.f, -150.f), 90.f); Fo->PlaceAt(P0, 90.f);
		}
		else if (Step(5, 9.9f))
		{
			++TestStep;
			const bool b = Fo->Sk.PanelUntil <= 0.f && FMath::IsNearlyEqual(Fo->Move->SpeedK, 1.f, 0.011f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ③ 敵が踏む: 加速の終わり %.1f（0 = 何も起きない）・速さの倍率 %.2f %s"), T, Fo->Sk.PanelUntil, Fo->Move->SpeedK, Ok(b));
			Fo->PlaceAt(FVector2D(-30.f, -150.f), 90.f);
		}
		else if (TestStep >= 6 && TestStep <= 8 && T >= 10.5f + 1.0f * float(TestStep - 6))
		{
			// 2〜4 枚目（再使用を 0 にして置く）
			const float Y = -140.f + 10.f * float(TestStep - 6);
			S->PlaceAt(FVector2D(0.f, Y), 90.f); S->Sk.PanelReadyAt = 0.f; PressAt = T + 0.3f;
			++TestStep;
		}
		else if (Step(9, 14.0f))
		{
			++TestStep;
			const bool b = NPan() == 3 && !PanAt(P0) && PanAt(FVector2D(0.f, -140.f)) && PanAt(FVector2D(0.f, -130.f)) && PanAt(FVector2D(0.f, -120.f));
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ④ 4 枚目で 1 枚目が消える: パネル %d 枚・1 枚目（125, 0）が在る %d・2〜4 枚目が在る %d %d %d・消えた計器 %d %s"), T,
			       NPan(), PanAt(P0) ? 1 : 0, PanAt(FVector2D(0.f, -140.f)) ? 1 : 0, PanAt(FVector2D(0.f, -130.f)) ? 1 : 0, PanAt(FVector2D(0.f, -120.f)) ? 1 : 0, TunePanelDrops, Ok(b));
			S->PlaceAtLevel(FVector2D(0.f, -12.f), 90.f, -5.9f); S->Sk.PanelReadyAt = 0.f; PressAt = T + 0.4f; Rej0 = TunePanelRejects;
		}
		else if (Step(10, 15.2f))
		{
			++TestStep;
			const bool b = NPan() == 3 && TunePanelRejects == Rej0 + 1 && !PanAt(FVector2D(0.f, -12.f));
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ⑤ コアの内部には置けない: サポートの盤面 %.1f, %.1f（中心から %.1f m）・パネル %d 枚・置けなかった +%d %s"), T, S->MapXY().X, S->MapXY().Y, float(S->MapXY().Size()), NPan(), TunePanelRejects - Rej0, Ok(b));
			// ⑥ 最高速で縁の柵へ: 東の広場（108, 0）から外環（r 211〜218）へ向かう道にパネルを置き、アサルト（か味方）がブーストで踏む
			{
				// 台本だけ: アサルトのチームのパネルを直に置く（サポートが居ないチームでも試せる）
				Aq->PlaceAt(FVector2D(132.f, 0.f), 0.f);
				AddPanel(Aq->Team, Aq->GetActorLocation(), float(Aq->GetActorRotation().Yaw), 60.f, nullptr);
				Aq->PlaceAt(FVector2D(108.f, 0.f), 0.f); Aq->Sk.PanelUntil = 0.f;
			}
		}
		else if (Step(11, 16.4f))
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ⑥ の用意: 盤面 132, 0 にパネル %d（チーム %d 枚）→ 役 %d の機体が 108, 0 から東へブースト"), T, PanAt(FVector2D(132.f, 0.f)) ? 1 : 0, NPan(), Aq->RoleIdx);
			S->PlaceAt(FVector2D(60.f, -150.f), 90.f);
			Aq->PlaceAt(FVector2D(108.f, 0.f), 0.f); Aq->Sk.PanelUntil = 0.f;
			VMax = 0.f; RMax = 0.f; bFell = false;
		}
		else if (TestStep == 12)
		{
			Aq->SetDrive(1.f, 0.f, false, true);
			VMax = FMath::Max(VMax, Aq->Move->FwdSpeedMps);
			RMax = FMath::Max(RMax, float(Aq->MapXY().Size()));
			if (Aq->Move->bDropping || Aq->bDead) { bFell = true; }
			if (T >= 23.0f)
			{
				++TestStep;
				Aq->SetDrive(0.f, 0.f, true);
				const bool b = !bFell && VMax > ((Aq->RoleIdx == 0) ? 38.f : 28.f) && !Aq->Move->bDropping;   // 落ちない・倒れない・速さが出た（アサルトのブースト 27.2 × 1.5 = 40.8）
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ⑥ 最高速で縁の柵へ: いちばん速かった %.1f m/s・中心からいちばん遠かった %.1f m・落ちた / 倒れた %d・今の盤面 %.1f, %.1f・壁に当たった %d 回 %s"), T, VMax, RMax, bFell ? 1 : 0, Aq->MapXY().X, Aq->MapXY().Y, Aq->Move->WallHits, Ok(b));
				Kill(S, nullptr, TEXT("台本 30"));
			}
		}
		else if (Step(13, 24.0f))
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ⑦ サポートが倒れても残る: サポートが倒れている %d・パネル %d 枚 %s ｜ 計器: 置いた %d・置けなかった %d・消えた %d・踏まれた %d"), T, S->bDead ? 1 : 0, NPan(), Ok(S->bDead && NPan() == 3),
			       TunePanelsMade, TunePanelRejects, TunePanelDrops, TunePanelSteps);
		}
		return true;
	}
	if (GXGearCCRuleTest == 31 && InPlay())
	{
		// 台本 31（docs/78 §5z-15・衛星攻撃）: O = オペレーターの bot・F1 = 相手（止まったまま）・F2 = 相手（東へ走り続ける）
		AXGearCCPawn* O = nullptr; AXGearCCPawn* F1 = nullptr; AXGearCCPawn* F2 = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 3 && P->Move) { O = P; break; } } }
		if (O) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != O->Team && P->Move) { if (!F1) { F1 = P; } else if (!F2) { F2 = P; } } } } }
		if (!O || !F1 || !F2)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 31: オペレーターの bot と相手 2 機がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressAt = -1.f, Hp1 = 0.f, Hp2 = 0.f; static int32 No0 = 0, St0 = 0, Hit0 = 0;
		O->Move->bSkillF = (PressAt >= 0.f && T >= PressAt && T < PressAt + 0.15f);
		O->Move->bSkillQ = false; O->Move->bSkillE = false; O->Move->bSkillAlt = false;
		O->SetDrive(0.f, 0.f, true); F1->SetDrive(0.f, 0.f, true);
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		auto N4 = [&]() { int32 N = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 4) { ++N; } } return N; };
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			O->PlaceAt(FVector2D(95.f, 0.f), 0.f); F1->PlaceAt(FVector2D(125.f, 0.f), 0.f); F2->PlaceAt(FVector2D(112.f, 0.f), 0.f);
			F2->SetDrive(0.f, 0.f, true);
			O->Sk.Ult = 100.f; PressAt = T + 0.5f; No0 = TuneBarrageNoTarget;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 31: 置いた（オペレーター %s・相手 %s〔止まる〕・%s〔走る〕）・ビット %d・印なしで F を押す"), T, *O->GetName(), *F1->GetName(), *F2->GetName(), RTune);
		}
		else if (TestStep == 1 && T >= 4.5f)
		{
			++TestStep;
			const bool b = TuneBarrageNoTarget == No0 + 1 && O->Sk.Ult >= 100.f && N4() == 0 && TuneBarrageCasts == 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 31 ① 対象 0 = 使えない: 使えなかった +%d・たまり %.0f・予告の区画 %d・使った %d %s"), T, TuneBarrageNoTarget - No0, O->Sk.Ult, N4(), TuneBarrageCasts, Ok(b));
			MarkFor(O->Team, F1, 12.f, true); MarkFor(O->Team, F2, 12.f, true);
			Hp1 = F1->HP; Hp2 = F2->HP; St0 = TuneBarrageStrikes; Hit0 = TuneBarrageHits;
			PressAt = T + 0.5f;
		}
		else if (TestStep == 2)
		{
			if (T >= 5.0f) { F2->SetDrive(1.f, 0.f, false); } else { F2->SetDrive(0.f, 0.f, true); }
			if (T >= 11.5f)
			{
				++TestStep;
				F2->SetDrive(0.f, 0.f, true);
				const int32 Ns = TuneBarrageStrikes - St0;
				const bool b = TuneBarrageCasts == 1 && O->Sk.Ult < 60.f && Ns == Tune::BarrageN && (Hp1 - F1->HP) >= Tune::BarrageDamage * 2.f && N4() == 0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 31 ② 印を付けて F: 使った %d・たまり %.0f・予告 %d 発（表 %d）・当たった +%d・続けざまで外した %d ｜ 止まっていた相手が受けた %.0f・走っていた相手が受けた %.0f（速さ %.1f m/s）・残っている予告 %d %s"), T,
				       TuneBarrageCasts, O->Sk.Ult, Ns, Tune::BarrageN, TuneBarrageHits - Hit0, TuneBarrageGapSkips, Hp1 - F1->HP, Hp2 - F2->HP, F2->Move->FwdSpeedMps, N4(), Ok(b));
			}
		}
		return true;
	}
	if (GXGearCCRuleTest == 32 && InPlay())
	{
		// 台本 32（docs/78 §5z-15・ジャマーの分身）: J = ジャマーの bot・E1 = 相手（20 m 先・止まったまま）
		AXGearCCPawn* J = nullptr; AXGearCCPawn* E1 = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 4 && P->Move) { J = P; break; } } }
		if (J) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != J->Team && P->Move && P->RoleIdx == 1) { E1 = P; break; } } } }
		if (J && !E1) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != J->Team && P->Move) { E1 = P; break; } } } }
		if (!J || !E1)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 32: ジャマーの bot と相手がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressQ = -1.f, PressF = -1.f, Hp0 = 0.f, LastFire0 = 0.f, VDecoyRun = 0.f, VDecoyStop = 0.f; static int64 Auto0 = 0; static float Born5 = 0.f; static int32 NoFire0 = 0, Mir0 = 0;
		J->Move->bSkillQ = (PressQ >= 0.f && T >= PressQ && T < PressQ + 0.15f);
		J->Move->bSkillF = (PressF >= 0.f && T >= PressF && T < PressF + 0.15f);
		J->Move->bSkillE = false; J->Move->bSkillAlt = (TestStep == 5);   // ② の間は右クリックも押し続ける（監査 1 = ミラージュの間は入らない）
		E1->SetDrive(0.f, 0.f, true);
		E1->HP = FMath::Max(E1->HP, 600.f);   // 台本の間に倒れないように（分身の弾の当たりは受けた量で数える）
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		auto DecoySpeed = [&]() { float V = 0.f; int32 N = 0; for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && Dw->DecoyOf.Get() == J && Dw->Move) { V += FMath::Abs(Dw->Move->FwdSpeedMps); ++N; } } return N ? V / float(N) : -1.f; };
		auto NDecoy = [&]() { int32 N = 0; for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && Dw->DecoyOf.Get() == J) { ++N; } } return N; };
		const bool bFireHeld = (TestStep >= 5 && TestStep <= 7);
		J->Move->bFire = bFireHeld;
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			J->PlaceAt(FVector2D(125.f, 0.f), 0.f); E1->PlaceAt(FVector2D(146.f, 0.f), 180.f);
			J->SetDrive(0.f, 0.f, true);
			J->Sk.CloneReadyAt = 0.f; PressQ = T + 1.0f;   // 1 秒待つ = 相手が「見えている敵」の器に入る（0.25 秒ごと）
			Hp0 = E1->HP; Auto0 = TuneCloneAutoShots;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32: 置いた（ジャマー %s 盤面 125, 0・相手 %s〔役 %d〕21 m 先）・ビット %d"), T, *J->GetName(), *E1->GetName(), E1->RoleIdx, RTune);
		}
		else if (TestStep == 1)
		{
			// 4.2〜5.6 秒: 本体は前へ → 分身も進む / 5.6〜7.4 秒: 本体はブレーキ → 分身も止まる（本体は一度も撃たない）
			if (T >= 4.3f && T < 5.6f) { J->SetDrive(1.f, 0.f, false); VDecoyRun = FMath::Max(VDecoyRun, DecoySpeed()); }
			else { J->SetDrive(0.f, 0.f, true); }
			if (T >= 7.4f) { ++TestStep; VDecoyStop = DecoySpeed(); }
		}
		else if (TestStep == 2 && T >= 9.5f)
		{
			++TestStep;
			const int64 dA = TuneCloneAutoShots - Auto0;
			const bool b = dA > 0 && (Hp0 - E1->HP) > 0.f && VDecoyRun > 4.f && VDecoyStop >= 0.f && VDecoyStop < 3.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ① Q の分身（本体は撃っていない）: 自律で撃った %lld 粒・相手が受けた %.0f ｜ 真似る: 本体が進む間の分身の速さ %.1f m/s・本体が止まった後 %.1f m/s（−1 = 分身がもう居ない）%s ｜ 計器: 自チームに見えている敵 %d・分身が的を持った %d 回"), T, dA, Hp0 - E1->HP, VDecoyRun, VDecoyStop, Ok(b), TeamSt[FMath::Clamp(J->Team, 0, 1)].IsValid() ? TeamSt[FMath::Clamp(J->Team, 0, 1)]->Spotted.Num() : -1, TuneCloneTargets);
		}
		else if (TestStep == 3 && T >= 14.5f)
		{
			// Q の分身（6 秒）が消えた後に奥の手
			++TestStep;
			J->PlaceAt(FVector2D(125.f, 0.f), 0.f); J->SetDrive(0.f, 0.f, true);
			J->Sk.Ult = 100.f; PressF = T + 0.3f;
			Hp0 = E1->HP; Auto0 = TuneCloneAutoShots; NoFire0 = TuneMirageNoFireTicks; Mir0 = MirageCasts;
		}
		else if (TestStep == 4 && T >= 15.3f)
		{
			++TestStep;
			LastFire0 = J->LastFireT;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ② の用意: ミラージュ +%d・分身 %d 体・ここから本体は射撃を押し続ける"), T, MirageCasts - Mir0, NDecoy());
		}
		else if (TestStep == 5 && T >= 19.5f)
		{
			++TestStep;
			const int64 dA = TuneCloneAutoShots - Auto0;
			const bool b = (MirageCasts - Mir0) == 1 && J->LastFireT == LastFire0 && (TuneMirageNoFireTicks - NoFire0) > 0 && dA > 0 && (Hp0 - E1->HP) > 0.f && (J->AltBits & 1) != 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ② 奥の手の間: 本体が撃った %d（0 = 撃てない）・射撃を止めた回り +%d・本体は透明のまま %d ｜ 分身が自律で撃った %lld 粒・相手が受けた %.0f %s"), T,
			       (J->LastFireT == LastFire0) ? 0 : 1, TuneMirageNoFireTicks - NoFire0, int32(J->AltBits & 1), dA, Hp0 - E1->HP, Ok(b));
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 32 ② 右クリックを押し続けた: 奥の手の間に右クリックの透明が入った回り %d（0 = 入らない）・持ち主に配る「右クリックが効いている」%d・EN %.0f %s"), TuneMirageAltOnTicks, int32(J->NetSkill.AltOn), J->Sk.EN, Ok(TuneMirageAltOnTicks == 0 && J->NetSkill.AltOn == 0));
		}
		else if (TestStep == 6 && T >= 23.0f)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ③ 奥の手が終わった後（射撃は押したまま）: 本体が撃った %d（1 = 撃てる）・透明 %d %s ｜ 計器: 射撃の入力 %d・麻痺 %d・動けない %d・撃つ間隔の溜まり %.2f・拠点の中 %d"), T, (J->LastFireT > LastFire0) ? 1 : 0, int32(J->AltBits & 1), Ok(J->LastFireT > LastFire0 && (J->AltBits & 1) == 0), J->Move->bFire ? 1 : 0, J->Move->bStun ? 1 : 0, J->Move->bFrozen ? 1 : 0, J->FireCredit, J->InOwnBaseZone() ? 1 : 0);
		}
		else if (TestStep == 7 && T >= 30.0f)
		{
			// ④ 監査 1 破-3: パネルを踏んだ直後（加速の残り 3 秒）+ ブーストの計器が空で鍵を押したまま → Q。分身と本体の速さの倍率・点火が同じか
			++TestStep;
			J->PlaceAt(FVector2D(125.f, 0.f), 0.f);
			J->Sk.PanelUntil = Now() + 3.f; J->Move->BoostMeter = 0.f;
			J->Sk.CloneReadyAt = 0.f; PressQ = T + 0.2f;
		}
		else if (TestStep == 8)
		{
			J->Move->BoostMeter = 0.f;
			J->SetDrive(1.f, 0.f, false, true);
			if (T >= 31.6f)
			{
				++TestStep;
				float Ks = 0.f; int32 Nd = 0, Nb = 0;
				for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && Dw->DecoyOf.Get() == J && Dw->Move) { Ks += Dw->Move->SpeedK; ++Nd; if (Dw->Move->bBoosting) { ++Nb; } } }
				const float Kd = Nd ? Ks / float(Nd) : -1.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ④ パネルの加速の間 + 計器が空で Q: 本体の速さの倍率 %.2f・分身 %d 体の倍率の平均 %.2f ｜ 本体の点火 %d・点火している分身 %d %s"), T, J->Move->SpeedK, Nd, Kd, J->Move->bBoosting ? 1 : 0, Nb,
				       Ok(Nd == 2 && FMath::IsNearlyEqual(Kd, J->Move->SpeedK, 0.011f) && J->Move->SpeedK > 1.4f && !J->Move->bBoosting && Nb == 0));
				J->SetDrive(0.f, 0.f, true);
			}
		}
		else if (TestStep == 9 && T >= 33.0f)
		{
			// ⑤ 監査 2 破-2: 本体が点火中・残量 0.12（点火の線 0.25 の下）で Q → 分身も点火しているか（前 = 分身は点火できない）
			++TestStep;
			J->PlaceAt(FVector2D(125.f, 0.f), 0.f);
			J->Sk.PanelUntil = 0.f; J->Move->BoostMeter = 0.12f; J->Move->bBoosting = true; J->Move->bBoostLock = false;
			J->SetDrive(1.f, 0.f, false, true);
			J->Sk.CloneReadyAt = 0.f; PressQ = T + 0.03f; Born5 = Now();
		}
		else if (TestStep == 10)
		{
			J->SetDrive(1.f, 0.f, false, true);
			if (T >= 33.2f)
			{
				++TestStep;
				int32 Nd = 0, Nb = 0; float Md = 0.f;
				for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && Dw->DecoyOf.Get() == J && Dw->Move && Dw->DecoyBornAt >= Born5) { ++Nd; Md += Dw->Move->BoostMeter; if (Dw->Move->bBoosting) { ++Nb; } } }
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ⑤ 本体が点火中・残量が点火の線の下で Q: 本体の点火 %d・残量 %.3f ｜ 新しい分身 %d 体・点火している %d・残量の平均 %.3f %s"), T, J->Move->bBoosting ? 1 : 0, J->Move->BoostMeter, Nd, Nb, Nd ? Md / float(Nd) : -1.f,
				       Ok(Nd == 2 && J->Move->bBoosting && Nb == 2));
				J->SetDrive(0.f, 0.f, true);
			}
		}
		return true;
	}
	if (GXGearCCRuleTest == 33 && InPlay())
	{
		// 台本 33（docs/78 §5z-15・§5z-16・低空飛行）: O = オペレーターの bot
		//   ① 東の道（110, 0）から西へ飛ぶ: 97 → 85 m で高さ 12 → 4 m・ハローの梁（r 75〜82 m）の下を通る・東の入口（0°）から内部へ入る（飛行禁止の押し戻し 0）
		//   ② 輪の帯の規則: 点の表（帯の中 × 入口の外 = 止める / 入口の内・帯の外 = 止めない）+ 東側のすき間の方位（35°）へ外から飛ぶ → 輪の外の縁 41.5 m で止まる
		//   ③ 内部（前の飛行禁止の円の中）で飛び始めて、降りる
		AXGearCCPawn* O = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 3 && P->Move) { O = P; break; } } }
		if (!O)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 33: オペレーターの bot が居ない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		UXGearCCMovement* M = O->Move;
		static float AltAt = -1.f, HAt[6] = { -1.f, -1.f, -1.f, -1.f, -1.f, -1.f }, RMin = 1e9f; static int32 NoFly0 = 0, Ring0 = 0, Lands0 = 0, Starts0 = 0; static bool bInFly = false;
		M->bSkillAlt = (AltAt >= 0.f && T >= AltAt && T < AltAt + 0.1f);
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		const float Rm = float(O->MapXY().Size());
		const float Hm = (float(O->GetActorLocation().Z) - M->FlyBaseZCm - M->HoverCm() - M->HalfHeightCm) / 100.f;   // 船底の、基準の床からの高さ
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			O->PlaceAt(FVector2D(112.f, 0.f), 180.f); O->SetDrive(0.f, 0.f, true);
			AltAt = T + 0.3f; NoFly0 = M->FlyNoFlyHits; Ring0 = M->FlyRingStops;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ①: 盤面 112, 0 から西へ飛ぶ（ビット %d・低空 %d）"), T, RTune, M->bFlyTune ? 1 : 0);
		}
		else if (TestStep == 1)
		{
			M->FlyEN = 100.f;
			if (T >= 4.5f) { O->SetDrive(1.f, 0.f, false); } else { O->SetDrive(0.f, 0.f, true); }
			static const float Rs[6] = { 105.f, 91.f, 78.f, 60.f, 36.f, 20.f };
			for (int32 k = 0; k < 6; ++k) { if (HAt[k] < 0.f && M->bFlying && Rm <= Rs[k]) { HAt[k] = Hm; } }
			if (M->bFlying && Rm < 28.f) { bInFly = true; }
			if (T >= 16.f)
			{
				++TestStep;
				O->SetDrive(0.f, 0.f, true);
				const bool b = M->bFlyTune && HAt[0] > 10.5f && HAt[2] > 3.f && HAt[2] < 5.2f && HAt[3] > 3.f && HAt[3] < 5.2f && bInFly && M->FlyNoFlyHits == NoFly0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ① 高さ（船底・基準の床から）: 105 m で %.1f・91 m で %.1f・78 m（梁の下）で %.1f・60 m で %.1f・36 m（輪）で %.1f・20 m（内部）で %.1f m ｜ 飛んだまま内部へ入った %d・飛行禁止の押し戻し +%d・輪で止めた +%d・今の中心からの距離 %.1f m %s"), T,
				       HAt[0], HAt[1], HAt[2], HAt[3], HAt[4], HAt[5], bInFly ? 1 : 0, M->FlyNoFlyHits - NoFly0, M->FlyRingStops - Ring0, Rm, Ok(b));
				// ② 点の表
				auto Bl = [&](float R, float Deg) { const float A = FMath::DegreesToRadians(Deg); const FVector Wp = UXGearCCBoard::MapToWorld(FVector2D(R * FMath::Cos(A), R * FMath::Sin(A)), 0.f); return M->FlyRingBlocked(FVector2D(Wp.X, Wp.Y)) ? 1 : 0; };
				const int32 B1 = Bl(36.f, 35.f), B2 = Bl(36.f, 325.f), B3 = Bl(36.f, 5.f), B4 = Bl(36.f, 95.f), B5 = Bl(36.f, 180.f), B6 = Bl(50.f, 35.f), B7 = Bl(25.f, 35.f), B8 = Bl(36.f, 135.f);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 33 ② 輪の帯の表（1 = 止める）: 36 m・35° %d / 36 m・325° %d / 36 m・135° %d ｜ 入口: 36 m・5° %d / 95° %d / 180° %d ｜ 帯の外: 50 m・35° %d / 25 m・35° %d %s"),
				       B1, B2, B8, B3, B4, B5, B6, B7, Ok(B1 == 1 && B2 == 1 && B8 == 1 && B3 == 0 && B4 == 0 && B5 == 0 && B6 == 0 && B7 == 0));
				// ② 動き: 35° の方位の 47 m（輪の外）へ、飛んだ姿で置いて中心へ向かう
				const float A35 = FMath::DegreesToRadians(35.f);
				const FVector Wp = UXGearCCBoard::MapToWorld(FVector2D(47.f * FMath::Cos(A35), 47.f * FMath::Sin(A35)), 450.f);
				O->SetActorLocationAndRotation(Wp, FRotator(0.f, UXGearCCBoard::MapYawToWorld(215.f), 0.f), false, nullptr, ETeleportType::TeleportPhysics);
				M->StopNow();
				M->bFlying = true; M->bAutoLand = false; M->bFlyDesc = false; M->bFlyGraced = false; M->FlyGraceT = 0.f; M->bDropping = false;
				M->FlyBaseZCm = float(Wp.Z) - M->FlyLowHCm - M->HoverCm() - M->HalfHeightCm;
				RMin = 1e9f; Ring0 = M->FlyRingStops;
			}
		}
		else if (TestStep == 2)
		{
			M->FlyEN = 100.f;
			O->SetDrive(1.f, 0.f, false);
			RMin = FMath::Min(RMin, Rm);
			if (T >= 20.f)
			{
				++TestStep;
				O->SetDrive(0.f, 0.f, true);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ② 35° のすき間へ外から飛ぶ: 中心にいちばん近づいた %.1f m（輪の外の縁 %.1f m で止まる）・輪で止めた刻み +%d・機体の高さ z %.2f m %s"), T, RMin, M->FlyRingOutCm / 100.f, M->FlyRingStops - Ring0,
				       float(O->GetActorLocation().Z) / 100.f, Ok(RMin >= M->FlyRingOutCm / 100.f - 0.3f && M->FlyRingStops > Ring0));
				// ③ 内部で飛び始める
				M->bFlying = false; M->bAutoLand = false; M->bFlyDesc = false; M->FlyGraceT = 0.f;
				O->PlaceAtLevel(FVector2D(0.f, -22.f), 90.f, -5.9f);
				Starts0 = M->FlyStarts; Lands0 = M->FlyLands; AltAt = T + 0.5f;
			}
		}
		else if (TestStep == 3 && T >= 22.5f)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ③ 内部（中心から %.1f m）で飛び始める: 飛んでいる %d・始めた +%d・船底の高さ %.1f m %s"), T, Rm, M->bFlying ? 1 : 0, M->FlyStarts - Starts0, Hm, Ok(M->bFlying && M->FlyStarts == Starts0 + 1 && Hm > 3.f && Hm < 5.2f));
			AltAt = T + 0.3f;   // もう一度 右クリック = 降りる
		}
		else if (TestStep == 4 && T >= 26.f)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ③ 内部で降りる: 飛んでいる %d・降りた +%d・やめた %d・戻した %d %s"), T, M->bFlying ? 1 : 0, M->FlyLands - Lands0, M->FlyAutoGiveUps, M->FlyUnstucks, Ok(!M->bFlying && M->FlyLands == Lands0 + 1));
			// ④ 監査 2 判断できない 2: 落とし口の上は「降りに行ってよい点」「降りてよい床」に数えない
			int32 NH = 0, NBad = 0; FString Hs;
			for (int32 i = 0; i < 8; ++i)
			{
				FVector2D C2; float Zt = 0.f, Zf = 0.f, Sz = 0.f;
				if (!XGearCCExt::GetHatch(i, C2, Zt, Zf, Sz)) { continue; }
				++NH;
				const FVector Wp(C2.X * 100.f, -C2.Y * 100.f, O->GetActorLocation().Z + 600.f);
				float Zc2 = 0.f;
				const bool bAl = M->FlyPointAllowed(FVector2D(Wp.X, Wp.Y)), bCl = M->FlyClearAt(Wp, 0.f, Zc2);
				if (bAl || bCl) { ++NBad; }
				Hs += FString::Printf(TEXT(" #%d（%.1f, %.1f・r %.1f m・辺 %.1f）行ってよい %d・降りてよい床 %d"), i, C2.X, C2.Y, C2.Size(), Sz, bAl ? 1 : 0, bCl ? 1 : 0);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 33 ④ 落とし口 %d 個の中心:%s %s"), NH, *Hs, Ok(NH > 0 && NBad == 0));
			// ⑤ 監査 2 判断できない 3: 輪の帯（36 m・35° = 入口の外）の中では飛び始められない
			M->bFlying = false; M->bAutoLand = false; M->bFlyDesc = false; M->FlyGraceT = 0.f; M->FlyEN = 100.f;
			O->PlaceAt(FVector2D(36.f * FMath::Cos(FMath::DegreesToRadians(35.f)), 36.f * FMath::Sin(FMath::DegreesToRadians(35.f))), 0.f);
			Starts0 = M->FlyStarts; AltAt = T + 0.4f;
		}
		else if (TestStep == 5 && T >= 27.3f)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ⑤ 輪の帯の中（中心から %.1f m・35°）で右クリック: 飛んでいる %d・始めた +%d（0 = 飛び始められない）・帯の中と読む %d %s"), T, Rm, M->bFlying ? 1 : 0, M->FlyStarts - Starts0,
			       M->FlyRingBlocked(FVector2D(O->GetActorLocation().X, O->GetActorLocation().Y)) ? 1 : 0, Ok(!M->bFlying && M->FlyStarts == Starts0));
		}
		return true;
	}
	if (GXGearCCRuleTest == 34 && InPlay())
	{
		// 台本 34（docs/78 §5z-15・味方の体力の棒の画）: Hu = 人の機体・A1 / A2 = 同じチームの bot（前 10 m と 18 m・HP 40% と 90%）
		AXGearCCPawn* Hu = nullptr; AXGearCCPawn* A1 = nullptr; AXGearCCPawn* A2 = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled() && P->Move) { Hu = P; break; } } }
		if (Hu) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team == Hu->Team && P->Move) { if (!A1) { A1 = P; } else if (!A2) { A2 = P; } } } } }
		if (!Hu || !A1 || !A2)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 34: 人の機体と味方 2 機がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCHudAllyHP"));
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			Hu->PlaceAt(FVector2D(108.f, 0.f), 0.f); A1->PlaceAt(FVector2D(118.f, -2.5f), 0.f); A2->PlaceAt(FVector2D(126.f, 3.f), 0.f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 34: 置いた（人 = 役 %d・盤面 108, 0・味方 %s〔役 %d・HP 40%%〕10 m 先・%s〔役 %d・HP 90%%〕18 m 先）・xgear.CCHudAllyHP %d"), T, Hu->RoleIdx, *A1->GetName(), A1->RoleIdx, *A2->GetName(), A2->RoleIdx, Cv ? Cv->GetInt() : -1);
		}
		if (TestStep >= 1)
		{
			Hu->SetDrive(0.f, 0.f, true); A1->SetDrive(0.f, 0.f, true); A2->SetDrive(0.f, 0.f, true);
			A1->HP = A1->MaxHP * 0.4f; A2->HP = A2->MaxHP * 0.9f;
		}
		if (TestStep == 1 && T >= 12.f) { ++TestStep; if (Cv) { Cv->Set(0); } UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 34: xgear.CCHudAllyHP → 0（棒を出さない）"), T); }
		if (TestStep == 2 && T >= 18.f) { ++TestStep; if (Cv) { Cv->Set(1); } UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 34: xgear.CCHudAllyHP → 1（サポートにだけ）"), T); }
		return true;
	}
	if (GXGearCCRuleTest == 35 && InPlay())
	{
		// 台本 35（docs/78 §5z-17・アサルトの E で色が付くのは誰か）: Hu = 人の機体。人がアサルト = 本人の画面 / それ以外 = 3 人目の画面（味方のアサルトの bot が使う）。Fo = 相手 1 機（止まったまま）
		AXGearCCPawn* Hu = nullptr; AXGearCCPawn* As = nullptr; AXGearCCPawn* Fo = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled() && P->Move) { Hu = P; break; } } }
		if (Hu && Hu->RoleIdx == 0) { As = Hu; }
		if (Hu && !As) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Move && P->RoleIdx == 0) { As = P; break; } } } }
		if (As) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Move && P != As && P->Team != As->Team) { Fo = P; break; } } } }
		if (!Hu || !As || !Fo)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 35: 人の機体・アサルト・相手がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		As->Move->bSkillE = (T >= 8.0f && T < 8.15f);
		As->Move->bSkillQ = false; As->Move->bSkillF = false; As->Move->bSkillAlt = false;
		if (As != Hu) { As->Move->bFire = (T >= 10.0f && T < 12.0f); }   // 人 = xgear.CCFeelRigFire 1（撃ち続ける）
		As->SetDrive(0.f, 0.f, true); Fo->SetDrive(0.f, 0.f, true);
		if (Hu != As) { Hu->SetDrive(0.f, 0.f, true); }
		Fo->HP = FMath::Max(Fo->HP, 600.f);
		auto Row = [&](const TCHAR* What)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 35 %s: 使った本人 %s の旗 %d（16 = 構え）・構えの残り %.1f 秒 ｜ 当てられた相手 %s の旗 %d（8 = 破甲）・破甲の残り %.1f 秒・HP %.0f"), T, What,
			       *As->GetName(), int32(As->StatusBits), FMath::Max(As->Sk.BreakBuffUntil - Now(), 0.f), *Fo->GetName(), int32(Fo->StatusBits), FMath::Max(Fo->Sk.ArmorBreakUntil - Now(), 0.f), Fo->HP);
		};
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			As->PlaceAt(FVector2D(108.f, 0.f), 0.f); Fo->PlaceAt(FVector2D((Hu == As) ? 117.f : 122.f, 0.f), 180.f);
			if (Hu != As) { Hu->PlaceAt(FVector2D(115.f, -13.f), 90.f); }
			As->Sk.BreakReadyAt = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 35: 置いた（アサルト %s%s 盤面 108, 0・相手 %s〔役 %d〕14 m 先）・ビット %d ｜ 8.0 秒 = E・10〜12 秒 = 撃つ"), T, *As->GetName(), (Hu == As) ? TEXT("〔人〕") : TEXT("〔bot・人は横から見る〕"), *Fo->GetName(), Fo->RoleIdx, RTune);
		}
		else if (TestStep == 1 && T >= 6.0f) { ++TestStep; Row(TEXT("① 何もしていない")); }
		else if (TestStep == 2 && T >= 9.0f) { ++TestStep; Row(TEXT("② E を押した後・撃つ前")); }
		else if (TestStep == 3 && T >= 11.0f) { ++TestStep; Row(TEXT("③ 撃っている最中")); }
		else if (TestStep == 4 && T >= 13.0f) { ++TestStep; Row(TEXT("④ 撃ち終わり")); }
		else if (TestStep == 5 && T >= 17.5f) { ++TestStep; Row(TEXT("⑤ 全部 切れた後")); }
		return true;
	}
	if (GXGearCCRuleTest == 36 && InPlay())
	{
		// 台本 36（docs/78 §5z-17・分身）: ① 結晶の輪の入口の端で Q × 4 か所 = 分身が輪の上に乗らないか / ② 本体が止まったまま Q = 分身が自分で進むか / ③ 見えている敵へ寄って撃つか
		AXGearCCPawn* J = nullptr; AXGearCCPawn* E1 = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 4 && P->Move) { J = P; break; } } }
		if (J) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != J->Team && P->Move) { E1 = P; break; } } } }
		if (!J || !E1)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 36: ジャマーの bot と相手がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressQ = -1.f, Hp0 = 0.f, D0 = 0.f; static int32 NBadZ = 0, NSeen = 0, Mv0 = 0, Fl0 = 0; static int64 Auto0 = 0; static FVector2D Born[2]; static double Pm0 = 0.0;
		J->Move->bSkillQ = (PressQ >= 0.f && T >= PressQ && T < PressQ + 0.15f);
		J->Move->bSkillE = false; J->Move->bSkillF = false; J->Move->bSkillAlt = false; J->Move->bFire = false;
		J->SetDrive(0.f, 0.f, true); E1->SetDrive(0.f, 0.f, true);
		E1->HP = FMath::Max(E1->HP, 600.f);
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		const FVector2D Spots[4] = { FVector2D(35.65f, 5.01f), FVector2D(35.65f, -5.01f), FVector2D(33.6f, 5.3f), FVector2D(37.7f, 4.6f) };   // 東の入口（0°）の端 = 中心から 36 m・±8° ほか
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			E1->PlaceAt(FVector2D(-150.f, 0.f), 0.f);   // 遠く（見えない）
			NBadZ = 0; NSeen = 0; Mv0 = TuneDecoySpotMoves; Fl0 = TuneDecoySpotFails;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 36: ジャマー %s・相手 %s〔役 %d〕・ビット %d・切り分け %d"), T, *J->GetName(), *E1->GetName(), E1->RoleIdx, RTune, XGearCCCfg::TuneB());
		}
		else if (TestStep >= 1 && TestStep <= 8)
		{
			// 1・3・5・7 = 置いて Q / 2・4・6・8 = 1.2 秒後に分身の高さを読む（分身は 6 秒で消える = 次の場所の前に片づく…待たずに読む = 生まれた直後の高さ）
			const int32 k = (TestStep - 1) / 2;
			const float At = 3.5f + 3.0f * float(k);
			if ((TestStep % 2) == 1 && T >= At)
			{
				++TestStep;
				EndDecoysOf(J);   // 前の場所の分身を片づける
				J->PlaceAt(Spots[k], (Spots[k].Y >= 0.f) ? 180.f : 180.f);
				J->Sk.CloneReadyAt = 0.f; PressQ = T + 0.6f;
			}
			else if ((TestStep % 2) == 0 && T >= At + 1.8f)
			{
				++TestStep;
				const FVector Jl = J->GetActorLocation();
				for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
				{
					AXGearCCPawn* D = Dw.Get();
					if (!D || D->DecoyOf.Get() != J) { continue; }
					const FVector Dl = D->GetActorLocation();
					const FVector2D Dm = D->MapXY();
					const float Dz = float(Dl.Z - Jl.Z) / 100.f;
					++NSeen; if (FMath::Abs(Dz) > 1.0f) { ++NBadZ; }
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 36 ① 場所 %d（本体 盤面 %.1f, %.1f）: 分身 %s 盤面 %.1f, %.1f（中心から %.1f m）・本体との高さの差 %+.1f m %s"), T, k, Spots[k].X, Spots[k].Y, *D->GetName(), Dm.X, Dm.Y, Dm.Size(), Dz, Ok(FMath::Abs(Dz) <= 1.0f));
				}
			}
		}
		else if (TestStep == 9)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 36 ① まとめ: 分身 %d 体のうち 本体より 1 m 以上 高い・低い = %d ｜ 生まれる場所を変えた +%d・見つからず +%d %s"), T, NSeen, NBadZ, TuneDecoySpotMoves - Mv0, TuneDecoySpotFails - Fl0, Ok(NSeen >= 8 && NBadZ == 0));
			EndDecoysOf(J);
		}
		else if (TestStep == 10 && T >= 16.5f)
		{
			++TestStep;
			J->PlaceAt(FVector2D(125.f, 0.f), 0.f);
			J->Sk.CloneReadyAt = 0.f; PressQ = T + 0.6f; Pm0 = TunePatrolM;
		}
		else if (TestStep == 11 && T >= 17.5f)
		{
			++TestStep;
			int32 n = 0;
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (D->DecoyOf.Get() == J && n < 2) { Born[n++] = D->MapXY(); } } }
		}
		else if (TestStep == 12 && T >= 21.5f)
		{
			++TestStep;
			int32 n = 0; float MinMove = 1e9f; FString Rows;
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
			{
				AXGearCCPawn* D = Dw.Get();
				if (!D || D->DecoyOf.Get() != J || n >= 2) { continue; }
				const FVector2D Mv = D->MapXY() - Born[n];
				const float Dir = FMath::RadiansToDegrees(FMath::Atan2(float(Mv.Y), float(Mv.X)));
				MinMove = FMath::Min(MinMove, float(Mv.Size()));
				Rows += FString::Printf(TEXT(" %s 4 秒で %.1f m（盤面の向き %+.0f°・速さ %.1f m/s）"), *D->GetName(), Mv.Size(), Dir, D->Move->FwdSpeedMps);
				++n;
			}
			const bool bPat = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 2) != 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 36 ② 本体は止まったまま（速さ %.1f m/s・盤面の向き 0°）: 分身 %d 体 =%s ｜ 巡回で進んだ +%.0f m %s"), T, J->Move->FwdSpeedMps, n, *Rows, TunePatrolM - Pm0,
			       Ok(n == 2 && (bPat ? MinMove >= 12.f : MinMove < 3.f)));
			EndDecoysOf(J);
		}
		else if (TestStep == 13 && T >= 23.0f)
		{
			++TestStep;
			J->PlaceAt(FVector2D(125.f, 0.f), 0.f); E1->PlaceAt(FVector2D(160.f, 6.f), 180.f);
			J->Sk.CloneReadyAt = 0.f; PressQ = T + 1.2f;   // 1 秒待つ = 相手が「見えている敵」の器に入る
			Hp0 = E1->HP; Auto0 = TuneCloneAutoShots; D0 = 35.f;
		}
		else if (TestStep == 14 && T >= 29.5f)
		{
			++TestStep;
			float MinD = 1e9f; int32 n = 0;
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (D->DecoyOf.Get() == J) { MinD = FMath::Min(MinD, float((D->MapXY() - E1->MapXY()).Size())); ++n; } } }
			const bool bPat = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 2) != 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 36 ③ 見えている敵（35 m 先）: 分身 %d 体・いちばん近い分身から敵まで %.1f m（始め 約 35 m）・自律で撃った +%lld 粒・敵が受けた %.0f %s"), T, n, MinD, TuneCloneAutoShots - Auto0, Hp0 - E1->HP,
			       Ok(n >= 1 && (bPat ? (MinD < 28.f && TuneCloneAutoShots > Auto0) : true)));
		}
		return true;
	}
	if (GXGearCCRuleTest == 54 && InPlay())
	{
		// 台本 54（tune3 段 1・docs/78 §5z-20）: 加速パネルを踏んだ味方の速さの跡。S = サポートの bot が盤面 (60, 0) で西向きに Q → 退く（東の拠点の前 = x 100 の辺りは、待っている機体に当たって止まった）。
		//   Al = 味方が 14 m 東から西へ全開で走って踏む → そのまま西へまっすぐ。踏んでから 7 秒の速さを 0.1 秒ごとに出し、最後に 最高・戻るまでの秒・余分に進んだ距離 を出す
		AXGearCCPawn* S = nullptr; AXGearCCPawn* Al = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 2 && P->Move) { S = P; break; } } }
		if (S) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P != S && P->Move && P->Team == S->Team && P->RoleIdx != 3 && !Al) { Al = P; } } } }
		if (!S || !Al)
		{
			if (TestSlot != -54) { TestSlot = -54; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 54: サポートの bot と味方がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressQ = -1.f, TEnter = -1.f, VRef = 0.f, VPrev = 0.f, VIn = 0.f, VPeak = 0.f, TPeak = 0.f, TBack = -1.f, Extra = 0.f, TLast = 0.f, NextRow = 0.f;
		static int32 En0 = 0; static FVector2D P0;
		S->Move->bSkillQ = (PressQ >= 0.f && T >= PressQ && T < PressQ + 0.15f);
		S->Move->bSkillE = false; S->Move->bSkillF = false; S->Move->bSkillAlt = false; S->Move->bFire = false;
		Al->Move->bSkillQ = false; Al->Move->bSkillE = false; Al->Move->bSkillF = false; Al->Move->bSkillAlt = false; Al->Move->bFire = false;
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			S->PlaceAt(FVector2D(60.f, 0.f), 180.f); Al->PlaceAt(FVector2D(60.f, 30.f), 0.f);
			S->Move->PanCdT = 0.f; PressQ = T + 1.0f; VRef = Al->Move->VMaxMps;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 54: サポート %s を盤面 (60, 0) 西向きに置いた・踏む役 %s〔役 %d・表の最高速 %.1f m/s〕｜ 形 %d・長さ %.2f 秒・倍率 %.2f・付いて行く速さ %.0f m/s²"),
			       T, *S->GetName(), *Al->GetName(), Al->RoleIdx, VRef, Al->Move->bPanShort ? 1 : 0, Al->Move->PanSecIn, Al->Move->PanKIn, Al->Move->PanBleedIn);
		}
		else if (TestStep == 1)
		{
			S->SetDrive(0.f, 0.f, true); Al->SetDrive(0.f, 0.f, true);
			if (T >= 5.0f)
			{
				++TestStep;
				P0 = FVector2D(S->Move->PanOwnX / 100.f, -S->Move->PanOwnY / 100.f);
				S->PlaceAt(FVector2D(60.f, 60.f), 0.f);
				Al->PlaceAt(P0 + FVector2D(14.f, 0.f), 180.f); En0 = Al->Move->PanEnters; TEnter = -1.f; VPrev = 0.f; TLast = T;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 54: パネル（盤面 %.1f, %.1f）・踏む役を 14 m 東に置いた"), T, P0.X, P0.Y);
			}
		}
		else if (TestStep == 2)
		{
			S->SetDrive(0.f, 0.f, true); Al->SetDrive(1.f, 0.f, false);
			const float V = Al->Move->FwdSpeedMps, DtT = FMath::Max(0.f, T - TLast);
			TLast = T;
			if (TEnter < 0.f)
			{
				if (Al->Move->PanEnters > En0) { TEnter = T; VIn = VPrev; VPeak = V; TPeak = 0.f; TBack = -1.f; Extra = 0.f; NextRow = 0.f; }
				else if (T >= 5.0f + 6.f) { ++TestStep; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 54: 6 秒 走っても踏まなかった = 何も測っていない ｜ 踏む役 盤面 (%.1f, %.1f)・高さ %.1f m・速さ %.1f m/s・パネルの表 %d 枚・加速パネル v2 %d・動けない %d・倒れている %d"), Al->MapXY().X, Al->MapXY().Y, float(Al->GetActorLocation().Z) / 100.f, Al->Move->FwdSpeedMps, Al->Move->NPan, Al->Move->bPanTune ? 1 : 0, Al->Move->bFrozen ? 1 : 0, Al->bDead ? 1 : 0); }
				VPrev = V;
			}
			if (TEnter >= 0.f)
			{
				const float Ts = T - TEnter;
				if (V > VPeak) { VPeak = V; TPeak = Ts; }
				Extra += FMath::Max(0.f, V - VRef) * DtT;
				if (TBack < 0.f && Ts > 0.10f && V <= VRef * 1.05f) { TBack = Ts; }
				if (Ts >= NextRow)
				{
					NextRow += 0.1f;
					UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] 台本 54 跡 +%.2f 秒 v=%.1f m/s・加速の残り %.2f 秒・盤面 x %.1f"), Ts, V, Al->Move->PanT, Al->MapXY().X);
				}
				if (Ts >= 7.f)
				{
					++TestStep;
					UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] 台本 54 まとめ: 形 %d・長さ %.2f 秒 ｜ 踏む直前 %.1f m/s（表の最高速 %.1f）・最高 %.1f m/s（踏んでから %.2f 秒）・表の最高速の 5%% の内へ戻るまで %.2f 秒・表の最高速より余分に進んだ %.1f m ｜ 踏んだ +%d・速さを上げた刻み %d"),
					       Al->Move->bPanShort ? 1 : 0, Al->Move->PanSecIn, VIn, VRef, VPeak, TPeak, TBack, Extra, Al->Move->PanEnters - En0, Al->Move->PanSnaps);
				}
			}
		}
		else { S->SetDrive(0.f, 0.f, true); Al->SetDrive(0.f, 0.f, true); }
		return true;
	}
	if (GXGearCCRuleTest == 37 && InPlay())
	{
		// 台本 37（docs/78 §5z-17・加速パネル v2）: S = サポートの bot・Al = 味方・Fo = 相手。① コアの内部で Q（走りながら）② 速さ ③ 味方が踏む ④ 相手が踏む ⑤ 落とし口の上 = 規則が退けて取り消す
		AXGearCCPawn* S = nullptr; AXGearCCPawn* Al = nullptr; AXGearCCPawn* Fo = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 2 && P->Move) { S = P; break; } } }
		if (S) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P != S && P->Move) { if (!Al && P->Team == S->Team && P->RoleIdx != 3) { Al = P; } else if (!Fo && P->Team != S->Team && P->RoleIdx != 3) { Fo = P; } } } } }
		if (!S || !Al || !Fo)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 37: サポートの bot・味方・相手がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressQ = -1.f, VMax = 0.f, VBase = 0.f; static int32 St0 = 0, En0 = 0, Can0 = 0, Rej0 = 0, Made0 = 0; static FVector2D P0;
		static float TEnter7 = -1.f, VPre7 = 0.f, T7 = 0.f; static int32 Snap0 = 0, Undo0 = 0;
		static float TEnter8 = -1.f, VPre8 = 0.f, T8 = -1.f, Fps8 = 0.f, VTr8 = 0.f;   // 🔴 監査 tune3_d 破-1c: ⑧ = 残りが半分をわずかに越える時の押し   // 🔴 監査 tune3_c 破-1b: ⑦ = 加速の残りが半分以下の時の押し
		S->Move->bSkillQ = (PressQ >= 0.f && T >= PressQ && T < PressQ + 0.15f);
		S->Move->bSkillE = false; S->Move->bSkillF = false; S->Move->bSkillAlt = false; S->Move->bFire = false;
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		auto NPan = [&]() { int32 N = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7) { ++N; } } return N; };
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			S->PlaceAt(FVector2D(26.f, 0.f), 180.f); Al->PlaceAt(FVector2D(60.f, 30.f), 0.f); Fo->PlaceAt(FVector2D(60.f, -30.f), 0.f);
			S->Move->PanCdT = 0.f; PressQ = T + 1.5f; St0 = S->Move->PanStarts; Made0 = TunePanelsMade; VBase = S->Move->VMaxMps; VMax = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37: 置いた（サポート %s 盤面 26, 0 = コアの内部・西向き・走りながら Q）・ビット %d・倍率の表 %.2f・最高速の表 %.1f m/s"), T, *S->GetName(), RTune, S->Move->PanKIn, VBase);
		}
		else if (TestStep == 1)
		{
			S->SetDrive(1.f, 0.f, false);
			if (PressQ >= 0.f && T >= PressQ) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }   // 🔴 tune3: 新しい形の山は踏んだ刻み = 押した時から数える
			if (T >= 4.9f)
			{
				++TestStep;
				P0 = FVector2D(S->Move->PanOwnX / 100.f, -S->Move->PanOwnY / 100.f);
				bool bAt = false; float Kf = 0.f;
				for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7) { const FVector2D Mp = UXGearCCBoard::WorldToMap(FVector(Fd.Pos)); if ((Mp - P0).Size() < 0.05f) { bAt = true; Kf = float(Fd.AllyPct) / 100.f; } } }
				const bool b = S->Move->PanStarts == St0 + 1 && TunePanelsMade == Made0 + 1 && NPan() == 1 && bAt && S->Move->PanT > 0.f && (S->StatusBits & 32) != 0 && S->Move->PanCdT > 100.f && P0.Size() < 31.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ① コアの内部で Q: 運動が受けた +%d・置いた +%d・パネル %d 枚（押した刻みの位置 盤面 %.1f, %.1f = 中心から %.1f m に在る %d・倍率 %.2f）・加速の残り %.2f 秒・旗 %d（32 = 加速中）・再使用の残り %.1f 秒 %s"), T,
				       S->Move->PanStarts - St0, TunePanelsMade - Made0, NPan(), P0.X, P0.Y, P0.Size(), bAt ? 1 : 0, Kf, S->Move->PanT, int32(S->StatusBits), S->Move->PanCdT, Ok(b));
			}
		}
		else if (TestStep == 2)
		{
			S->SetDrive(1.f, 0.f, false);
			VMax = FMath::Max(VMax, S->Move->FwdSpeedMps);
			if (T >= 8.4f)
			{
				++TestStep;
				const bool b = VMax >= VBase * (S->Move->PanKIn - 0.25f) && S->Move->PanT <= 0.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ② 速さ: 加速の間の最高 %.1f m/s（表の最高速 %.1f × %.2f = %.1f）・今 %.1f m/s・加速の残り %.2f 秒（明けている）%s"), T, VMax, VBase, S->Move->PanKIn, VBase * S->Move->PanKIn, S->Move->FwdSpeedMps, S->Move->PanT, Ok(b));
				S->PlaceAt(FVector2D(60.f, 60.f), 0.f);
				// ③ 味方が踏む: パネル（P0・西向き）の 14 m 東から西へ走る
				Al->PlaceAt(P0 + FVector2D(14.f, 0.f), 180.f); En0 = Al->Move->PanEnters;
			}
		}
		else if (TestStep == 3)
		{
			S->SetDrive(0.f, 0.f, true); Al->SetDrive(1.f, 0.f, false);
			if (T >= 11.1f)
			{
				++TestStep;
				const bool b = Al->Move->PanEnters == En0 + 1;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ③ 味方 %s〔役 %d〕が踏む: 加速が始まった +%d・加速の残り %.2f 秒・速さ %.1f m/s（表 %.1f）%s"), T, *Al->GetName(), Al->RoleIdx, Al->Move->PanEnters - En0, Al->Move->PanT, Al->Move->FwdSpeedMps, Al->Move->VMaxMps, Ok(b));
				Al->PlaceAt(FVector2D(60.f, 30.f), 0.f);
				Fo->PlaceAt(P0 + FVector2D(14.f, 0.f), 180.f); En0 = Fo->Move->PanEnters;
			}
		}
		else if (TestStep == 4)
		{
			S->SetDrive(0.f, 0.f, true); Al->SetDrive(0.f, 0.f, true); Fo->SetDrive(1.f, 0.f, false);
			if (T >= 13.8f)
			{
				++TestStep;
				const bool b = Fo->Move->PanEnters == En0 && Fo->Move->PanT <= 0.f && (Fo->StatusBits & 32) == 0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ④ 相手 %s が踏む: 加速が始まった +%d・加速の残り %.2f 秒・旗 %d %s"), T, *Fo->GetName(), Fo->Move->PanEnters - En0, Fo->Move->PanT, int32(Fo->StatusBits), Ok(b));
				Fo->PlaceAt(FVector2D(60.f, -30.f), 0.f);
				// ⑤ 落とし口の上で Q = 運動は受ける → 規則が退ける → 取り消し
				FVector2D Hc(0.f, 0.f); float Zt = 0.f, Zf = 0.f, Sz = 0.f;
				if (XGearCCExt::NumHatches() > 0 && XGearCCExt::GetHatch(0, Hc, Zt, Zf, Sz)) { S->PlaceAtLevel(Hc, 0.f, Zt); }
				S->Move->PanCdT = 0.f; PressQ = T + 0.8f; St0 = S->Move->PanStarts; Can0 = TunePanelCancels; Rej0 = TunePanelRejects; Made0 = TunePanelsMade;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑤ 落とし口 %s（盤面 %.1f, %.1f）の上へ置いた"), T, *XGearCCExt::HatchName(0), Hc.X, Hc.Y);
			}
		}
		else if (TestStep == 5)
		{
			S->SetDrive(0.f, 0.f, true); Al->SetDrive(0.f, 0.f, true); Fo->SetDrive(0.f, 0.f, true);
			if (T >= 15.6f)
			{
				++TestStep;
				const bool b = S->Move->PanStarts == St0 && TunePanelRejects == Rej0 && TunePanelsMade == Made0 && S->Move->PanT <= 0.f && S->Move->PanCdT <= 0.f && S->Move->ExtT <= 0.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑤ 落とし口の上で Q（監査 4 破-1 = 運動が受けない）: 運動が受けた +%d・規則が退けた +%d・置いた +%d・加速の残り %.2f・蹴りの残り %.2f・再使用の残り %.1f %s"), T,
				       S->Move->PanStarts - St0, TunePanelRejects - Rej0, TunePanelsMade - Made0, S->Move->PanT, S->Move->ExtT, S->Move->PanCdT, Ok(b));
				// ⑥ 規則が退ける枝（台本の口）: 走りながら Q → 運動は受ける → 規則が退ける → この押しの加速と蹴りを消す・再使用 1 秒
				S->PlaceAt(FVector2D(125.f, 0.f), 0.f);
				S->Move->PanCdT = 0.f; PressQ = T + 1.2f; St0 = S->Move->PanStarts; Can0 = TunePanelCancels; Rej0 = TunePanelRejects; Made0 = TunePanelsMade; VMax = 0.f;
				bTestPanelReject = true;
			}
		}
		else if (TestStep == 6)
		{
			S->SetDrive(1.f, 0.f, false); Al->SetDrive(0.f, 0.f, true); Fo->SetDrive(0.f, 0.f, true);
			if (T >= PressQ && TunePanelCancels > Can0) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }   // 規則が退けた後の最高（退ける前の 1 フレームは、運動が先に上げている = ⑧ の注）
			if (T >= PressQ + 0.60f)
			{
				++TestStep;
				bTestPanelReject = false;
				{
					// ⑦ の用意: ① で置いたパネル（P0・西向き）の 14 m 東から西へ走る → 踏んで 0.8 秒後に Q（台本の口 = 規則が退ける）
					S->PlaceAt(P0 + FVector2D(14.f, 0.f), 180.f); En0 = S->Move->PanEnters; TEnter7 = -1.f; PressQ = -1.f; T7 = T;
				}
				const bool b = S->Move->PanStarts == St0 + 1 && TunePanelRejects == Rej0 + 1 && TunePanelCancels == Can0 + 1 && TunePanelsMade == Made0 && S->Move->PanT <= 0.f && S->Move->ExtT <= 0.f
				               && S->Move->PanCdT > 0.2f && S->Move->PanCdT <= Tune::PanelRejectCdSec && VMax <= VBase * 1.05f && (S->StatusBits & 32) == 0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑥ 規則が退けた Q（台本の口）: 運動が受けた +%d・規則が退けた +%d・取り消した +%d・置いた +%d・加速の残り %.2f・蹴りの残り %.2f・再使用の残り %.2f 秒（1 秒から減る）・押した後の最高 %.1f m/s（表 %.1f）・速さを戻した 累計 %d %s"), T,
				       S->Move->PanStarts - St0, TunePanelRejects - Rej0, TunePanelCancels - Can0, TunePanelsMade - Made0, S->Move->PanT, S->Move->ExtT, S->Move->PanCdT, VMax, VBase, S->Move->PanUndos, Ok(b));
			}
		}
		else if (TestStep == 7)
		{
			// ⑦（監査 tune3_c 破-1b）: 在るパネルを踏む → 0.8 秒後（加速の残り ≒ 0.4 秒 = 半分以下 = 押すと踏み直しになる）に Q → 規則が退ける
			S->SetDrive(1.f, 0.f, false); Al->SetDrive(0.f, 0.f, true); Fo->SetDrive(0.f, 0.f, true);
			if (TEnter7 < 0.f && S->Move->PanEnters > En0) { TEnter7 = T; }
			if (TEnter7 >= 0.f && PressQ < 0.f && T >= TEnter7 + 0.8f)
			{
				VPre7 = S->Move->FwdSpeedMps; S->Move->PanCdT = 0.f; PressQ = T; VMax = 0.f; bTestPanelReject = true;
				St0 = S->Move->PanStarts; Can0 = TunePanelCancels; Rej0 = TunePanelRejects; Made0 = TunePanelsMade; Snap0 = S->Move->PanSnaps; Undo0 = S->Move->PanUndos;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑦ 踏んで %.2f 秒後に Q を押す: 押す直前の速さ %.1f m/s・加速の残り %.2f 秒（長さ %.2f の半分以下か）"), T, T - TEnter7, VPre7, S->Move->PanT, S->Move->PanSecIn);
			}
			if (PressQ >= 0.f && TunePanelCancels > Can0) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }   // 規則が退けた後の最高
			if ((PressQ >= 0.f && T >= PressQ + 0.60f) || T >= T7 + 8.f)
			{
				++TestStep;
				bTestPanelReject = false;
				const bool bRan = PressQ >= 0.f;
				if (!S->Move->bPanShort)
				{
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑦ = 測らない（前の形 xgear.CC5tP PanelShape=0 = 踏んだ刻みに速さを上げない・在るパネルの加速が続く = この線は新しい形だけ）"), T);
					return true;
				}
				const bool b = bRan && S->Move->PanStarts == St0 + 1 && TunePanelRejects == Rej0 + 1 && TunePanelCancels == Can0 + 1 && TunePanelsMade == Made0
				               && S->Move->PanSnaps == Snap0 + 1 && S->Move->PanUndos == Undo0 + 1 && VMax <= VPre7 * 1.05f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑦ 加速の残りが半分以下の時に、規則が退けた Q: %s・運動が受けた +%d・規則が退けた +%d・取り消した +%d・置いた +%d・踏んだ刻みに速さを上げた +%d（線 1 = 上げが起きた回だけ通す）・速さを戻した +%d（線 1）・押した後の最高 %.1f m/s（押す直前 %.1f・線 ≤ × 1.05）%s"), T,
				       bRan ? TEXT("押した") : TEXT("🔴 パネルを踏めなかった = 押していない"), S->Move->PanStarts - St0, TunePanelRejects - Rej0, TunePanelCancels - Can0, TunePanelsMade - Made0,
				       S->Move->PanSnaps - Snap0, S->Move->PanUndos - Undo0, VMax, VPre7, Ok(b));
			}
		}
		else if (TestStep == 8)
		{
			// ⑧（監査 tune3_d 破-1c）: 在るパネルを踏む → 0.3 秒後に、加速の残りを「半分 + 半刻み」に置き続けて Q → Q を受けた刻みは踏み直しにならない
			//    → 規則が読む前の次の刻みで「自分で置いた所」を踏み直して速さが上がる → 規則が退ける。1 フレームに 2 刻み以上 要る = この段の間だけ 40 fps
			if (!S->Move->bPanShort) { ++TestStep; return true; }   // 前の形 = 測らない（⑦ と同じ）
			IConsoleVariable* CvFps = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"));
			if (T8 < 0.f)
			{
				T8 = T; TEnter8 = -1.f; PressQ = -1.f; VTr8 = 0.f;
				S->PlaceAt(P0 + FVector2D(14.f, 0.f), 180.f); En0 = S->Move->PanEnters;
				if (CvFps) { Fps8 = CvFps->GetFloat(); CvFps->Set(40.f, ECVF_SetByConsole); }
			}
			S->SetDrive(1.f, 0.f, false); Al->SetDrive(0.f, 0.f, true); Fo->SetDrive(0.f, 0.f, true);
			if (TEnter8 < 0.f && S->Move->PanEnters > En0) { TEnter8 = T; }
			const float Pin8 = S->Move->PanSecIn * 0.5f + 0.5f * ((S->Move->FixedDt > 0.f) ? S->Move->FixedDt : (1.f / 120.f));
			if (TEnter8 >= 0.f && PressQ < 0.f && T >= TEnter8 + 0.3f)
			{
				S->Move->PanCdT = 0.f; PressQ = T; VMax = 0.f; bTestPanelReject = true;
				St0 = S->Move->PanStarts; Can0 = TunePanelCancels; Rej0 = TunePanelRejects; Made0 = TunePanelsMade; Snap0 = S->Move->PanSnaps; Undo0 = S->Move->PanUndos;
			}
			if (PressQ >= 0.f && S->Move->PanStarts == St0) { S->Move->PanT = Pin8; S->Move->PanCdT = 0.f; VPre8 = S->Move->FwdSpeedMps; Snap0 = S->Move->PanSnaps; }   // Q が受けられる刻みまで、残りを置き続ける
			else if (PressQ >= 0.f && TunePanelCancels > Can0) { VMax = FMath::Max(VMax, S->Move->FwdSpeedMps); }   // 規則が退けた後の最高 = 線
			else if (PressQ >= 0.f) { VTr8 = FMath::Max(VTr8, S->Move->FwdSpeedMps); }                            // 運動が受けてから規則が退けるまで（1 フレーム）の最高 = 行に出すだけ
			if ((PressQ >= 0.f && T >= PressQ + 0.70f) || T >= T8 + 8.f)
			{
				++TestStep;
				bTestPanelReject = false;
				if (CvFps) { CvFps->Set(Fps8, ECVF_SetByConsole); }
				const bool bRan8 = PressQ >= 0.f && S->Move->PanStarts == St0 + 1;
				const bool b8 = bRan8 && TunePanelRejects == Rej0 + 1 && TunePanelCancels == Can0 + 1 && TunePanelsMade == Made0
				                && S->Move->PanSnaps == Snap0 + 1 && S->Move->PanUndos == Undo0 + 1 && VMax <= VPre8 * 1.05f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑧ 加速の残りが半分をわずかに越える時（%.4f 秒・半分 %.3f）に、規則が退けた Q: %s・規則が退けた +%d・取り消した +%d・置いた +%d・押した後に速さを上げた +%d（線 1 = 上げが起きた回だけ通す）・速さを戻した +%d（線 1）・退けた後の最高 %.1f m/s（押す直前 %.1f・線 ≤ × 1.05）・規則が退けるまでの 1 フレームの最高 %.1f m/s（運動が先に上げる = 線の外）%s"), T,
				       Pin8, S->Move->PanSecIn * 0.5f, bRan8 ? TEXT("運動が受けた") : TEXT("🔴 パネルを踏めなかった / 受けなかった"), TunePanelRejects - Rej0, TunePanelCancels - Can0, TunePanelsMade - Made0,
				       S->Move->PanSnaps - Snap0, S->Move->PanUndos - Undo0, VMax, VPre8, VTr8, Ok(b8));
			}
		}
		return true;
	}
	if (GXGearCCRuleTest == 38 && InPlay())
	{
		// 台本 38（docs/78 §5z-17・衛星攻撃 v2）: O = オペレーターの bot・F1 = 相手（止まったまま）・F2 = 相手（東へ走り続ける）。予告の広がり・着弾までの秒・受けた量
		AXGearCCPawn* O = nullptr; AXGearCCPawn* F1 = nullptr; AXGearCCPawn* F2 = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 3 && P->Move) { O = P; break; } } }
		if (O) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != O->Team && P->Move) { if (!F1) { F1 = P; } else if (!F2) { F2 = P; } } } } }
		if (!O || !F1 || !F2)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 38: オペレーターの bot と相手 2 機がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressAt = -1.f, Hp1 = 0.f, Hp2 = 0.f, CastT = -1.f, FirstHitT = -1.f, FirstRingT = -1.f; static int32 St0 = 0, Hit0 = 0, Ld0 = 0, Sc0 = 0, MaxLive = 0; static FVector2D Bmin, Bmax; static float RSeen = 0.f;
		O->Move->bSkillF = (PressAt >= 0.f && T >= PressAt && T < PressAt + 0.15f);
		O->Move->bSkillQ = false; O->Move->bSkillE = false; O->Move->bSkillAlt = false;
		O->SetDrive(0.f, 0.f, true); F1->SetDrive(0.f, 0.f, true);
		static float Last1 = 0.f, Last2 = 0.f, Acc1 = 0.f, Acc2 = 0.f; static int32 NHit1 = 0, NHit2 = 0;
		if (TestStep == 1) { if (F1->HP < Last1 - 1.f) { Acc1 += Last1 - F1->HP; ++NHit1; } if (F2->HP < Last2 - 1.f) { Acc2 += Last2 - F2->HP; ++NHit2; } }
		F1->HP = FMath::Max(F1->HP, 400.f); F2->HP = FMath::Max(F2->HP, 400.f);
		Last1 = F1->HP; Last2 = F2->HP;
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		auto N4 = [&]() { int32 N = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 4) { ++N; } } return N; };
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			O->PlaceAt(FVector2D(95.f, 0.f), 0.f); F1->PlaceAt(FVector2D(125.f, 0.f), 0.f); F2->PlaceAt(FVector2D(112.f, 4.5f), 0.f);
			F2->SetDrive(0.f, 0.f, true);
			O->Sk.Ult = 100.f;
			MarkFor(O->Team, F1, 14.f, true); MarkFor(O->Team, F2, 14.f, true);
			F1->HP = F1->MaxHP; F2->HP = F2->MaxHP; Hp1 = F1->HP; Hp2 = F2->HP; St0 = TuneBarrageStrikes; Hit0 = TuneBarrageHits; Ld0 = TuneBarrageLead; Sc0 = TuneBarrageScatter;
			PressAt = T + 1.5f; CastT = -1.f; FirstHitT = -1.f; FirstRingT = -1.f; MaxLive = 0; RSeen = 0.f; Acc1 = 0.f; Acc2 = 0.f; NHit1 = 0; NHit2 = 0; Last1 = F1->HP; Last2 = F2->HP;
			Bmin = FVector2D(1e9f, 1e9f); Bmax = FVector2D(-1e9f, -1e9f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 38: 置いた（オペレーター %s・相手 %s〔止まる・HP %.0f〕・%s〔4.5 秒から東へ走る・HP %.0f〕）・ビット %d・切り分け %d"), T, *O->GetName(), *F1->GetName(), Hp1, *F2->GetName(), Hp2, RTune, XGearCCCfg::TuneB());
		}
		else if (TestStep == 1)
		{
			if (T >= 4.0f) { F2->SetDrive(1.f, 0.f, false); } else { F2->SetDrive(0.f, 0.f, true); }
			if (CastT < 0.f && TuneBarrageCasts > 0) { CastT = T; }
			if (FirstHitT < 0.f && TuneBarrageHits > Hit0) { FirstHitT = T; }
			int32 Live = 0;
			for (const FXGearCCField& Fd : GS->Fields)
			{
				if (Fd.Kind != 4) { continue; }
				++Live;
				if (FirstRingT < 0.f) { FirstRingT = T; }
				const FVector2D Mp = UXGearCCBoard::WorldToMap(FVector(Fd.Pos));
				Bmin = FVector2D(FMath::Min(Bmin.X, Mp.X), FMath::Min(Bmin.Y, Mp.Y)); Bmax = FVector2D(FMath::Max(Bmax.X, Mp.X), FMath::Max(Bmax.Y, Mp.Y));
				RSeen = Fd.R;
			}
			MaxLive = FMath::Max(MaxLive, Live);
			if (T >= 13.0f)
			{
				++TestStep;
				F2->SetDrive(0.f, 0.f, true);
				const int32 Ns = TuneBarrageStrikes - St0;
				const bool bV2 = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 1) != 0;
				const float Wait = FirstHitT - FirstRingT;
				const bool b = TuneBarrageCasts == 1 && N4() == 0 && (bV2 ? (Ns == Tune::Barrage2N && Wait > 1.85f && Wait < 2.25f && NHit1 >= 2 && Acc1 >= Tune::BarrageDamage * 2.f - 1.f && (Bmax - Bmin).GetMax() >= 20.f && TuneBarrageScatter > Sc0)
				                                                          : (Ns == Tune::BarrageN && Wait > 1.15f && Wait < 1.55f));
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 38 印を付けて F: 予告 %d 発（今の位置 %d・先回り %d・散らした %d）・輪の半径 %.1f m・同時に出ていた輪の最大 %d・輪の中心の広がり 東西 %.1f m × 南北 %.1f m ｜ 最初の輪 → 最初の着弾 %.2f 秒 ｜ 当たった +%d・続けざまで外した %d ｜ 止まっていた相手が受けた %.0f（%d 回）・走っていた相手が受けた %.0f（%d 回・速さ %.1f m/s）・残っている予告 %d %s"), T,
				       Ns, Ns - (TuneBarrageLead - Ld0) - (TuneBarrageScatter - Sc0), TuneBarrageLead - Ld0, TuneBarrageScatter - Sc0, RSeen, MaxLive, Bmax.X - Bmin.X, Bmax.Y - Bmin.Y, Wait, TuneBarrageHits - Hit0, TuneBarrageGapSkips, Acc1, NHit1, Acc2, NHit2, F2->Move->FwdSpeedMps, N4(), Ok(b));
			}
		}
		return true;
	}
	if (((GXGearCCRuleTest >= 40 && GXGearCCRuleTest <= 52) || (GXGearCCRuleTest >= 55 && GXGearCCRuleTest <= 61)) && InPlay())
	{
		// 台本 40〜52（docs/78 §5z-15・§5z-17 段 2 の見えを撮る場面）
		AXGearCCPawn* Hu = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled() && P->Move) { Hu = P; break; } } }
		if (!Hu)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 %d: 人の機体が居ない = 何も撮っていない"), GXGearCCRuleTest); }
			return true;
		}
		static TArray<TWeakObjectPtr<AXGearCCPawn>> Used;
		auto Bot = [&](int32 Role, bool bAllyOfHu) -> AXGearCCPawn*
		{
			for (const FHome& Hm : Homes)
			{
				AXGearCCPawn* P = Hm.P.Get();
				if (!P || P->IsPlayerControlled() || !P->Move || P->bIsDecoy || (Role >= 0 && P->RoleIdx != Role) || ((P->Team == Hu->Team) != bAllyOfHu) || Used.Contains(P)) { continue; }
				Used.Add(P);
				return P;
			}
			return nullptr;
		};
		const float T = GS->Elapsed();
		const int32 Sc = GXGearCCRuleTest - 40;
		{
			static TArray<float> ShotT; static int32 ShotI = 0; static bool bShotInit = false;
			if (!bShotInit) { bShotInit = true; TArray<FString> Ps; GXGearCCTestShots.Replace(TEXT("\""), TEXT("")).ParseIntoArray(Ps, TEXT(";"), true); for (const FString& Pt : Ps) { ShotT.Add(FCString::Atof(*Pt)); } ShotT.Sort(); }
			if (ShotI < ShotT.Num() && T >= ShotT[ShotI])
			{
				const FString File = FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/XGearAuto/tn_%02d_t%05.2f.png"), ShotI, ShotT[ShotI]);
				FScreenshotRequest::RequestScreenshot(File, true, false);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 %d: 撮った %d 枚目（指定 %.2f 秒）"), T, GXGearCCRuleTest, ShotI, ShotT[ShotI]);
				++ShotI;
			}
		}
		{
			// 撮影は 0.7 秒より細かく撮れない = 速い場面の間だけ時間を 1/4 に（撮る道具 cap.sh が同じ表で時刻を換える）
			const bool bSlow = TestStep >= 1 && ((Sc == 3 && T >= 11.9f && T < 13.0f) || (Sc == 4 && T >= 4.95f && T < 6.6f) || ((Sc == 5 || Sc == 6) && T >= 6.8f && T < 7.8f) || (Sc == 7 && T >= 4.9f && T < 5.6f) || ((Sc == 11 || Sc == 12) && T >= 4.95f && T < 6.2f));
			if (Sc < 15) { if (AWorldSettings* Ws = GetWorld()->GetWorldSettings()) { Ws->SetTimeDilation(bSlow ? 0.25f : 1.f); } }   // 🔴 tune3: 場面 15〜18 は時間の伸び縮みに触らない（撮る口 11・12 が時間を止める）
		}
		auto Press = [&](AXGearCCPawn* P, int32 Key, float At) { if (!P || !P->Move) { return; } const bool b = T >= At && T < At + 0.15f; if (Key == 0) { P->Move->bSkillQ = b; } else if (Key == 1) { P->Move->bSkillE = b; } else if (Key == 2) { P->Move->bSkillF = b; } else { P->Move->bSkillAlt = b; } };
		auto Hold = [&](AXGearCCPawn* P) { if (P) { P->SetDrive(0.f, 0.f, true); P->HP = FMath::Max(P->HP, P->MaxHP * 0.6f); } };
		static AXGearCCPawn* B[4] = { nullptr, nullptr, nullptr, nullptr };
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			Used.Reset();
			for (int32 i = 0; i < 4; ++i) { B[i] = nullptr; }
			// 使わない bot は遠くへ（画に入らない・撃って来ない）
			switch (Sc)
			{
			case 0: B[0] = Bot(2, true); B[1] = Bot(2, false); Hu->PlaceAt(FVector2D(100.f, 0.f), 0.f); if (B[0]) { B[0]->PlaceAt(FVector2D(119.f, 0.f), 180.f); B[0]->Sk.Ult = 100.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(-150.f, 0.f), 0.f); B[1]->Sk.Ult = 100.f; } break;
			case 1: case 2: B[0] = Bot(1, false); if (B[0]) { B[0]->PlaceAt(FVector2D(116.f, 0.f), 180.f); B[0]->Sk.CanopyReadyAt = 0.f; } Hu->PlaceAt((Sc == 1) ? FVector2D(98.f, 0.f) : FVector2D(111.f, 2.f), 0.f); break;
			case 3: B[0] = Bot(0, true); if (!B[0]) { B[0] = Bot(0, false); } B[1] = B[0] ? Bot(-1, B[0]->Team != Hu->Team) : nullptr; if (B[0]) { B[0]->PlaceAt(FVector2D(106.f, 0.f), 0.f); B[0]->Sk.BreakReadyAt = 0.f; B[0]->Move->DashCdT = 0.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(120.f, 0.f), 180.f); } Hu->PlaceAt(FVector2D(112.f, -9.f), 90.f); break;
			case 4: B[0] = Bot(-1, false); B[1] = Bot(-1, false); Hu->PlaceAt(FVector2D(100.f, 0.f), 0.f); Hu->Sk.ScanReadyAt = 0.f; if (B[0]) { B[0]->PlaceAt(FVector2D(122.f, 3.f), 180.f); } if (B[1]) { B[1]->PlaceAt(FVector2D(138.f, -4.f), 180.f); } break;
			case 5: B[0] = Bot(3, false); B[1] = Bot(-1, true); Hu->PlaceAt(FVector2D(108.f, 0.f), 0.f); if (B[1]) { B[1]->PlaceAt(FVector2D(117.f, 5.f), 0.f); } if (B[0]) { B[0]->PlaceAt(FVector2D(150.f, 0.f), 180.f); B[0]->Sk.Ult = 100.f; MarkFor(B[0]->Team, Hu, 14.f, true); if (B[1]) { MarkFor(B[0]->Team, B[1], 14.f, true); } } break;
			case 6: B[0] = Bot(3, true); B[1] = Bot(-1, false); B[2] = Bot(-1, false); Hu->PlaceAt(FVector2D(98.f, 0.f), 0.f); if (B[0]) { B[0]->PlaceAt(FVector2D(92.f, 6.f), 0.f); B[0]->Sk.Ult = 100.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(122.f, 0.f), 180.f); if (B[0]) { MarkFor(B[0]->Team, B[1], 14.f, true); } } if (B[2]) { B[2]->PlaceAt(FVector2D(116.f, 6.f), 180.f); if (B[0]) { MarkFor(B[0]->Team, B[2], 14.f, true); } } break;
			case 7: B[0] = Bot(2, true); B[1] = Bot(-1, true); B[2] = Bot(2, false); Hu->PlaceAt(FVector2D(112.f, -12.f), 90.f); if (B[0]) { B[0]->PlaceAt(FVector2D(104.f, 0.f), 0.f); B[0]->Move->PanCdT = 0.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(92.f, 0.f), 0.f); } if (B[2]) { B[2]->PlaceAt(FVector2D(122.f, 6.f), 180.f); B[2]->Move->PanCdT = 0.f; } break;
			case 8: case 9: B[0] = Bot(4, Sc == 8); Hu->PlaceAt(FVector2D(98.f, -7.f), 15.f); if (B[0]) { B[0]->PlaceAt(FVector2D(106.f, 0.f), 0.f); B[0]->Sk.CloneReadyAt = 0.f; } break;
			case 10: B[0] = Bot(3, true); Hu->PlaceAt(FVector2D(100.f, -15.f), 90.f);   /* 横から（前 = 壁の前で正面 = 切り替えが写らなかった）*/ if (B[0]) { B[0]->PlaceAt(FVector2D(120.f, 2.f), 180.f); } break;
			case 11: B[0] = Bot(1, true); B[1] = Bot(-1, false); Hu->PlaceAt(FVector2D(113.f, -12.f), 90.f); if (B[0]) { B[0]->PlaceAt(FVector2D(107.f, 0.f), 0.f); } if (B[1]) { B[1]->PlaceAt(FVector2D(119.f, 0.f), 180.f); } break;
			case 12: B[1] = Bot(-1, false); Hu->PlaceAt(FVector2D(108.f, 0.f), 0.f); if (B[1]) { B[1]->PlaceAt(FVector2D(117.f, 0.f), 180.f); } break;
			// 🔴 tune3（docs/78 §5z-20）の場面: 15 = 相手のドームを外から・味方のアサルトが撃つ / 16 = 味方のドームを中から・相手のアサルトが外から撃つ / 17 = 味方の加速パネルを 56 m 先から / 18 = 味方の加速パネルを 25 m 先の横から
			case 15: B[0] = Bot(1, false); B[1] = Bot(-1, true);   /* 撃つ味方 = 役を選ばない（人が役 0 の時、味方に役 0 がもう 1 機 居ない = 撃つ役が空だった）*/ if (B[0]) { B[0]->PlaceAt(FVector2D(116.f, 0.f), 180.f); B[0]->Sk.CanopyReadyAt = 0.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(104.f, -5.f), 0.f); } Hu->PlaceAt(FVector2D(100.f, 0.f), 0.f); break;   /* 人は盤面 x 100 より東（x 98 の辺りに壁が在る = 96 では壁しか写らなかった）*/
			case 16: B[0] = Bot(1, true); B[1] = Bot(0, false); if (B[0]) { B[0]->PlaceAt(FVector2D(116.f, 0.f), 180.f); B[0]->Sk.CanopyReadyAt = 0.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(132.f, -3.f), 180.f); } Hu->PlaceAt(FVector2D(112.f, 2.f), 0.f); break;
			case 17: B[0] = Bot(2, true); if (B[0]) { B[0]->PlaceAt(FVector2D(40.f, 0.f), 180.f); B[0]->Move->PanCdT = 0.f; } Hu->PlaceAt(FVector2D(96.f, 0.f), 180.f); break;   /* 56 m 先（人を x 120 に置くと、x 98 の辺りの壁に隠れた）*/
			case 18: B[0] = Bot(2, true); if (B[0]) { B[0]->PlaceAt(FVector2D(104.f, 0.f), 0.f); B[0]->Move->PanCdT = 0.f; } Hu->PlaceAt(FVector2D(104.f, -25.f), 90.f); break;
			case 19: B[0] = Bot(2, false); if (B[0]) { B[0]->PlaceAt(FVector2D(104.f, 0.f), 0.f); B[0]->Move->PanCdT = 0.f; } Hu->PlaceAt(FVector2D(104.f, -25.f), 90.f); break;   // 台本 59: 敵のパネル（味方だけの見えは出ない）
			case 20: B[0] = Bot(2, true); if (B[0]) { B[0]->PlaceAt(FVector2D(104.f, 0.f), 0.f); B[0]->Move->PanCdT = 0.f; } Hu->PlaceAt(FVector2D(97.f, 0.f), 0.f); break;   // 台本 60: 味方のパネルの手前（乗る人の目 = 柱と縁が前を塞がないか）
			case 21: B[0] = Bot(1, false); B[1] = Bot(2, true); if (B[0]) { B[0]->PlaceAt(FVector2D(45.f, 12.f), 180.f); B[0]->Sk.CanopyReadyAt = 0.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(-150.f, 60.f), 0.f); B[1]->Move->PanCdT = 0.f; } Hu->PlaceAt(FVector2D(60.f, 0.f), 0.f); break;   // 台本 61: 環境音の聴く順（外の bot = コアの外から撃つ役）
			default: break;
			}
			for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Move && !Used.Contains(P)) { P->PlaceAt(FVector2D(-150.f + 6.f * float(Used.Num() % 5), (P->Team == Hu->Team) ? 40.f : -40.f), 0.f); Used.Add(P); } } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 %d（場面 %d）: 置いた（人 = 役 %d・使う機体 %s〔役 %d〕%s %s %s）・ビット %d ｜ 5.0 秒に技"), T, GXGearCCRuleTest, Sc, Hu->RoleIdx,
			       B[0] ? *B[0]->GetName() : TEXT("-"), B[0] ? B[0]->RoleIdx : -1, B[1] ? *B[1]->GetName() : TEXT("-"), B[2] ? *B[2]->GetName() : TEXT("-"), B[3] ? *B[3]->GetName() : TEXT("-"), RTune);
		}
		if (TestStep >= 1)
		{
			// 遠くへ置いた bot と、場面の機体を止める（場面ごとに動かす物は下で上書き）
			for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Move && !P->bIsDecoy) { Hold(P); P->Move->bSkillQ = false; P->Move->bSkillE = false; P->Move->bSkillF = false; P->Move->bSkillAlt = false; P->Move->bFire = false; } } }
			Hu->HP = FMath::Max(Hu->HP, Hu->MaxHP * 0.6f);
			if (Sc != 4 && Sc != 12) { Hu->SetDrive(0.f, 0.f, true); }
			switch (Sc)
			{
			case 0: Press(B[0], 2, 5.0f); if (TestStep == 1 && T >= 14.0f) { ++TestStep; if (B[0]) { B[0]->PlaceAt(FVector2D(-150.f, 12.f), 0.f); } if (B[1]) { B[1]->PlaceAt(FVector2D(119.f, 0.f), 180.f); } } Press(B[1], 2, 15.0f); break;
			case 1: case 2: Press(B[0], 1, 5.0f); break;
			case 3: Press(B[0], 1, 5.0f); if (B[0]) { B[0]->Move->bFire = (T >= 7.0f && T < 9.0f); } Press(B[0], 0, 12.0f); break;
			case 4: Press(Hu, 0, 5.0f); break;
			case 5: case 6: Press(B[0], 2, 5.0f); break;
			case 7: if (B[0] && T >= 4.6f && T < 6.2f) { B[0]->SetDrive(1.f, 0.f, false); } Press(B[0], 0, 5.0f); Press(B[2], 0, 5.0f); if (B[1] && T >= 6.4f && T < 9.5f) { B[1]->SetDrive(1.f, 0.f, false); } break;
			case 8: case 9: Press(B[0], 0, 5.0f); break;
			case 10: if (B[0]) { Press(B[0], 3, 4.0f); if (T >= 5.0f && T < 11.0f) { B[0]->SetDrive(1.f, 0.f, false); } } break;
			case 11: if (B[0]) { B[0]->Move->bFire = (T >= 5.0f && T < 8.0f); } break;
			case 15: case 16: Press(B[0], 1, 5.0f); if (B[1] && B[0]) { B[1]->Move->bFire = (T >= 6.5f && T < 13.0f); const FRotator Rf = (B[0]->GetActorLocation() - B[1]->GetActorLocation()).Rotation(); B[1]->Move->FireYawDeg = float(Rf.Yaw); B[1]->Move->FirePitchDeg = float(Rf.Pitch); } break;   // 狙う向き = ドームの持ち主へ（置かないと弾が出なかった）
			case 17: case 18: case 19: case 20: Press(B[0], 0, 5.0f); if (B[0] && T >= 5.6f && T < 6.4f) { B[0]->SetDrive(1.f, 0.f, false); } break;
			case 21:
			{
				// 台本 61: 場 → 島の縁 → 可動橋 → サブ拠点の結晶 → コアの中 → コアの外（6 秒ずつ）。場所の音の点は環境音の部品が置いた物を読む
				static const float At61[6] = { 4.f, 10.f, 16.f, 22.f, 28.f, 34.f };
				const int32 K61 = TestStep - 1;
				if (K61 >= 0 && K61 < 6 && T >= At61[K61])
				{
					++TestStep;
					FVector Pw = FVector::ZeroVector;
					const FVector From = Hu->GetActorLocation();
					const TCHAR* Nm = TEXT("場（0, 120 = 北の道の真ん中）");
					bool bOk = true;
					if (K61 == 0) { Hu->PlaceAt(FVector2D(0.f, 120.f), 0.f); }
					else if (K61 <= 3)
					{
						Nm = (K61 == 1) ? TEXT("島の縁") : ((K61 == 2) ? TEXT("可動橋") : TEXT("サブ拠点の結晶"));
						bOk = XGearCCSoundAmb::NearestPoint(K61 - 1, From, Pw);
	if (const UXGearCCBoard* Brd = (K61 == 2) ? UXGearCCBoard::Get(GetWorld()) : nullptr)
	{
		// 橋 = 軸の拠点（配置ファイルの bridge の site）の床。橋の線の下は谷 = 点の真下に床が無い
		float Bd = 1.e12f;
		for (const FXGearCCSite& St : Brd->Sites) { if (St.Kind != TEXT("bridge")) { continue; } const FVector Sw = UXGearCCBoard::MapToWorld(St.P); const float D = float(FVector::DistSquared2D(Sw, From)); if (D < Bd) { Bd = D; Pw = FVector(Sw.X, Sw.Y, 150.f); bOk = true; } }
	}
						if (bOk) { Hu->PlaceAtLevel(UXGearCCBoard::WorldToMap(Pw) + ((K61 == 3) ? FVector2D(5.f, 0.f) : FVector2D::ZeroVector), 0.f, float(Pw.Z) / 100.f - 1.5f); }   // 点の高さを手掛かりに床を探す（上から探すと、立った橋の葉の天辺に乗った）
					}
					else if (K61 == 4) { Nm = TEXT("コアの中（0, 0）"); float ZF = 0.f; if (Hu->InteriorFloorZM(ZF)) { Hu->PlaceAtLevel(FVector2D(0.f, 0.f), 0.f, ZF); } else { Hu->PlaceAt(FVector2D(0.f, 0.f), 0.f); } if (B[1]) { if (Hu->InteriorFloorZM(ZF)) { B[1]->PlaceAtLevel(FVector2D(10.f, 6.f), 0.f, ZF); } else { B[1]->PlaceAt(FVector2D(10.f, 6.f), 0.f); } } }
					else { Nm = TEXT("コアの外（45, 0）"); Hu->PlaceAt(FVector2D(45.f, 0.f), 0.f); if (B[1]) { B[1]->PlaceAt(FVector2D(-150.f, 60.f), 0.f); } }
					const FVector2D Mh = UXGearCCBoard::WorldToMap(Hu->GetActorLocation());
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 61: %d = %s へ置いた（盤面 %.1f, %.1f・高さ %.1f m）%s"), T, K61, Nm, Mh.X, Mh.Y, float(Hu->GetActorLocation().Z) / 100.f, bOk ? TEXT("") : TEXT(" 🔴 場所の音の点が無い（置き終わっていない）"));
				}
				Press(B[0], 1, 30.0f);   // コアの外（45, 12）の守り手のドーム = 人がコアの中に居る間 = 外から届く音（削る側の証人）
				Press(B[1], 0, 30.5f);   // コアの中（10, 6）の味方のサポートの加速パネル = コアの中の音（削らない側の証人）
				break;
			}
			default: break;
			}
		}
		return true;
	}
	return false;
}

void UXGearCCRules::TickTest()
{
	if (GXGearCCMoveTargets != 0 && InPlay())
	{
		AXGearCCPawn* Hm = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled() && !P->bDead) { Hm = P; } } }
		if (Hm)
		{
			if (!bMoveTgtPlaced)
			{
				bMoveTgtPlaced = true;
				float ZF = 0.f;
				if (Hm->InteriorFloorZM(ZF)) { Hm->PlaceAtLevel(FVector2D(0.f, 0.f), 0.f, ZF); } else { Hm->PlaceAt(FVector2D(0.f, 0.f), 0.f); }
				UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 動く的の台本: 人の機体 %s を内部の真ん中へ置いた（的 = 相手のチームの bot・HP は満のまま）"), MatchT(), *Hm->NameTag);
			}
			Hm->HP = Hm->MaxHP;
			for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->Team != Hm->Team && !P->bDead) { P->HP = P->MaxHP; } } }
		}
	}
	if (GXGearCCRuleTest == 21 && InPlay())
	{
		// 台本 21（docs/78 §5k-3 の陰性対照の場面）: 本物のジャマーだけがコアの内部・名札の同じ分身はコアの外
		AXGearCCPawn* J = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (!P->IsPlayerControlled() && P->Team == 1 && P->RoleIdx == 4 && !J) { J = P; } } }
		if (!J || !J->Move) { return; }
		const float T = GS->Elapsed();
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P != J && !P->IsPlayerControlled()) { P->SetDrive(0.f, 0.f, true); if (P->Move) { P->Move->bFire = false; } } } }   // ほかの bot は止める（分身を撃ち割らない）
		J->SetDrive(0.f, 0.f, true);
		J->Move->bSkillQ = (T >= 4.f && T < 4.1f);
		if (TestStep == 0 && T >= 3.f)
		{
			float ZF = 0.f;
			if (J->InteriorFloorZM(ZF)) { J->PlaceAtLevel(FVector2D(4.f, 0.f), 180.f, ZF); } else { J->PlaceAt(FVector2D(4.f, 0.f), 180.f); }
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 21: J（%s）をコアの内部の床に置いた（内部 %d）"), MatchT(), *J->NameTag, InCore(J) ? 1 : 0);
		}
		else if (TestStep == 1 && T >= 4.3f)
		{
			int32 K = 0;
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
			{
				AXGearCCPawn* D = Dw.Get();
				if (!D || D->DecoyOf.Get() != J) { continue; }
				D->PlaceAt(FVector2D(30.f + 4.f * float(K), 20.f), 0.f);
				D->SetDrive(0.f, 0.f, true);
				++K;
			}
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 21: 分身 %d 体をコアの外へ置いた（本物だけが内部 = 内部 %d）"), MatchT(), K, InCore(J) ? 1 : 0);
		}
		else if (TestStep == 2 && T >= 10.5f)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 21: 台本の終わり（分身は 6 秒で消える）"), MatchT());
			LogDecoyTab(TEXT("台本 21 の終わり"));
		}
		for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (TestStep >= 2) { D->SetDrive(0.f, 0.f, true); } } }
		return;
	}
	if (GXGearCCRuleTest == 14 && InPlay())
	{
		// 台本 14（スキル 波 4 = ジャマー）: B のジャマー（J）・B のアサルト（Ba）・A の人でない 3 機（E0 = 撃つ役・E1 = サポート・Eo = オペレーター）。コアの内部
		//   4 = J が Q（分身 2）/ 5〜6 = E0 が分身を撃つ（割れる → E0 に 3 秒の印）/ 10 = 残りの分身が消える（6 秒）
		//   12 = J が E（パルス: E1 は 11.7 m = 封印・E0 は 30 m = 掛からない）/ 13 = E1 が Q（封印の内 = 出ない）/ 16 = E1 が Q（出る）
		//   20 = J が F（ミラージュ: J と Ba に分身 1 体ずつ + 速さ × 1.25 を 3 秒）/ 26 = Eo が Q（スキャン: J の印は半分 = 2.5 秒）
		TArray<AXGearCCPawn*> A, B;
		AXGearCCPawn* Human = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } else { (P->Team == 0 ? A : B).Add(P); } } }
		AXGearCCPawn* J = nullptr; AXGearCCPawn* Ba = nullptr; AXGearCCPawn* E1 = nullptr; AXGearCCPawn* Eo = nullptr; AXGearCCPawn* E0 = nullptr;
		for (AXGearCCPawn* P : B) { if (P->RoleIdx == 4 && !J) { J = P; } else if (P->RoleIdx == 0 && !Ba) { Ba = P; } }
		for (AXGearCCPawn* P : A) { if (P->RoleIdx == 2 && !E1) { E1 = P; } else if (P->RoleIdx == 3 && !Eo) { Eo = P; } else if (!E0) { E0 = P; } }
		if (!J || !Ba || !E0 || !E1 || !Eo || !J->Move) { return; }
		const float T = GS->Elapsed();
		float ZF = 0.f;
		const bool bLevel = J->InteriorFloorZM(ZF);
		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };
		AXGearCCPawn* D0 = nullptr;
		int32 NDec = 0;
		for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid()) { ++NDec; if (!D0) { D0 = Dw.Get(); } } }
		const AXGearCCTeamState* TsA = TeamSt[0].Get();
		const AXGearCCTeamState* TsB = TeamSt[1].Get();
		auto Mark = [&](const TCHAR* What)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 %d: %s ｜ 分身 %d（出した %d・割れた %d）・B の器の印 %d・E0 の HP %.1f・E1 の状態 %d・封印した %d・Ba の速さ %.2f（最高速 %.2f）・A の器: J の印 %d・Ba の印 %d・味方に見える分身 %d"), T, TestStep, What,
			       NDec, DecoysMade, DecoysPopped, TsB ? TsB->Marks.Num() : -1, E0->HP, int32(E1->StatusBits), Silenced, (TestStep == 10) ? TestMaxV[0] : ((TestStep == 11) ? TestMaxV[1] : (Ba->Move ? Ba->Move->FwdSpeedMps : 0.f)), Ba->Move ? Ba->Move->VMaxMps : 0.f,
			       (TsA && TsA->IsMarked(J, Now())) ? 1 : 0, (TsA && TsA->IsMarked(Ba, Now())) ? 1 : 0, TsB ? TsB->Decoys.Num() : -1);
			++TestStep;
		};
		auto PutAll = [&]() { Put(J, 14.f, 0.f, 180.f); Put(Ba, 14.f, 8.f, 180.f); Put(E0, -16.f, 0.f, 0.f); Put(E1, 4.f, 6.f, 0.f); Put(Eo, -16.f, 10.f, 0.f); if (Human) { Put(Human, 26.f, -8.f, 180.f); } Ba->SetDrive(0.f, 0.f, true); };
		if (TestStep == 0 && T >= 3.f) { PutAll(); Mark(TEXT("置いた")); }
		else if (TestStep == 1 && T >= 4.5f) { Mark(TEXT("J が Q を押した後（分身 2）")); }
		else if (TestStep == 2 && T >= 6.3f) { Mark(TEXT("E0 が分身を撃った後（1 体 割れる・E0 に印・E0 の弾は J に当たっていない）")); }
		else if (TestStep == 3 && T >= 9.6f) { Mark(TEXT("印の 3 秒の後")); }
		else if (TestStep == 4 && T >= 10.4f) { Mark(TEXT("分身の 6 秒の後（分身 0）")); }
		else if (TestStep == 5 && T >= 11.8f) { PutAll(); Mark(TEXT("置き直した")); }
		else if (TestStep == 6 && T >= 13.5f) { Mark(TEXT("J が E を押した後・E1 が Q を押した後（E1 は封印 = ビームは出ない）")); }
		else if (TestStep == 7 && T >= 15.6f) { Mark(TEXT("封印の 3 秒の後")); }
		else if (TestStep == 8 && T >= 16.5f) { Mark(TEXT("E1 が Q を押した後（ビームが出る = 陽性対照）")); }
		else if (TestStep == 9 && T >= 19.8f) { PutAll(); J->Sk.Ult = 100.f; Mark(TEXT("置き直した・J の奥の手を満に")); }
		else if (TestStep == 10 && T >= 22.4f) { Mark(TEXT("J が F を押して 2.4 秒（分身 2・Ba が真っすぐ走る速さ = 最高速 × 1.25）")); Ba->SetDrive(0.f, 0.f, true); }
		else if (TestStep == 11 && T >= 25.5f) { Mark(TEXT("ミラージュの 3 秒の後（Ba の速さは最高速）")); Ba->SetDrive(0.f, 0.f, true); }
		else if (TestStep == 12 && T >= 25.8f) { PutAll(); Mark(TEXT("置き直した（スキャンの前）")); }
		else if (TestStep == 13 && T >= 27.f) { Mark(TEXT("Eo がスキャンした 1 秒後（J も Ba も印）")); }
		else if (TestStep == 14 && T >= 29.f) { Mark(TEXT("3 秒後（J の印は消えている = 半分・Ba は残る）")); }
		else if (TestStep == 15 && T >= 31.5f) { Mark(TEXT("5.5 秒後（Ba の印も消えている）")); }
		else if (TestStep == 16 && T >= 32.f) { Mark(TEXT("台本の終わり")); }
		J->Move->bSkillQ = (T >= 4.f && T < 4.1f);
		J->Move->bSkillE = (T >= 12.f && T < 12.1f);
		J->Move->bSkillF = (T >= 20.f && T < 20.1f);
		J->Move->FireYawDeg = 180.f; J->Move->FirePitchDeg = 0.f;
		if (E1->Move) { E1->Move->bSkillQ = (T >= 13.f && T < 13.3f) || (T >= 16.f && T < 16.3f); const FRotator Re = (Eo->GetActorLocation() - E1->GetActorLocation()).Rotation(); E1->Move->FireYawDeg = Re.Yaw; E1->Move->FirePitchDeg = Re.Pitch; }
		if (Eo->Move) { Eo->Move->bSkillQ = (T >= 26.f && T < 26.1f); }
		if (E0->Move)
		{
			E0->Move->bFire = (T >= 5.f && T < 6.f) && D0 != nullptr;
			if (D0) { const FRotator Rb = (D0->GetActorLocation() - (E0->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation(); E0->Move->FireYawDeg = Rb.Yaw; E0->Move->FirePitchDeg = Rb.Pitch; }
		}
		// Ba は真っすぐ走る（1 本目は円を描かせて、旋回で速さが落ちていた = 測れていなかった）。20.3〜22.4 秒 = ミラージュの間 / 23.4 秒に置き直して 23.5〜25.5 秒 = 切れた後
		if (T >= 20.3f && T < 22.4f) { Ba->SetDrive(1.f, 0.f, false); if (Ba->Move) { TestMaxV[0] = FMath::Max(TestMaxV[0], Ba->Move->FwdSpeedMps); } }   // 🔴 速さは窓の中の最大（内部の壁に着いた後は 0 に近い = 終わりの値では測れない）
		if (T >= 23.4f && T < 23.5f && TestStep == 11) { Put(Ba, 14.f, 8.f, 180.f); }
		if (T >= 23.5f && T < 25.5f) { Ba->SetDrive(1.f, 0.f, false); if (Ba->Move) { TestMaxV[1] = FMath::Max(TestMaxV[1], Ba->Move->FwdSpeedMps); } }
		return;
	}
	if (GXGearCCRuleTest == 27 && InPlay())
	{
		// 台本 27（docs/78 §5z-4 ③ = 姿を消したジャマーが E を使うと透明が解ける）: B のジャマー（J）・A の人でない 1 機（E1 = J から 11.7 m = パルスの内）。コアの内部
		//   4〜7.9 = J が右クリックを押し続ける（透明）/ 6 = J が E（パルス）→ 透明が解ける・E1 は封印 / 7.8 まで押したまま = 入らない（離して押し直すまで）
		//   8.4〜10 = 押し直す → 透明が入る（待ちの 3 秒は付かない）/ 9.6 = 再使用の待ちの間の E → 出ない = 解けない/ 12 = J が F（ミラージュの透明 6 秒）/ 13 = E → ミラージュの透明は解けない
		//   14〜16 = 右クリックも重ねる / 15 = E → 右クリックの透明は解けるが、全員に見える欄はミラージュの間 立ったまま / 18 = ミラージュが切れる → 欄が下りる
		TArray<AXGearCCPawn*> A, B;
		AXGearCCPawn* Human = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } else { (P->Team == 0 ? A : B).Add(P); } } }
		AXGearCCPawn* J = nullptr; AXGearCCPawn* E1 = nullptr;
		for (AXGearCCPawn* P : B) { if (P->RoleIdx == 4 && !J) { J = P; } }
		for (AXGearCCPawn* P : A) { if (!E1) { E1 = P; } }
		if (!J || !E1 || !J->Move)
		{
			if (TestSlot != -27) { TestSlot = -27; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 27: B のジャマーか A の機体が居ない = 何も測っていない")); }
			return;
		}
		const float T = GS->Elapsed();
		float ZF = 0.f;
		const bool bLevel = J->InteriorFloorZM(ZF);
		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };
		auto Mark = [&](const TCHAR* What)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 27 段 %d: %s ｜ 規則のビット %d・J の全員に見える透明の欄 %d・右クリックの透明 %d・ミラージュの透明 %d・E で解けた %d・撃って解けた %d・被弾で解けた %d・封印した %d・E1 の状態 %d・J の EN %.0f・E の再使用まで %.1f・J と E1 の距離 %.1f m"),
			       T, TestStep, What, R5t, int32(J->AltBits & 1), J->Sk.bCloakOn ? 1 : 0, (Now() < J->Sk.MirageCloakUntil) ? 1 : 0, CloakPulseBreaks, CloakFireBreaks, CloakHitBreaks, Silenced, int32(E1->StatusBits),
			       J->Sk.EN, FMath::Max(0.f, J->Sk.PulseReadyAt - Now()), float(FVector::Dist2D(J->GetActorLocation(), E1->GetActorLocation())) / 100.f);
			++TestStep;
		};
		auto PutAll = [&]() { Put(J, 14.f, 0.f, 180.f); Put(E1, 4.f, 6.f, 0.f); if (Human) { Put(Human, -30.f, -20.f, 0.f); } for (AXGearCCPawn* P : A) { if (P != E1) { Put(P, -30.f, 20.f, 0.f); } } for (AXGearCCPawn* P : B) { if (P != J) { Put(P, 30.f, 20.f, 180.f); } } };
		if (TestStep == 0 && T >= 3.f) { PutAll(); J->Sk.EN = 100.f; J->Sk.PulseReadyAt = 0.f; J->Sk.CloakLockUntil = 0.f; Mark(TEXT("置いた")); }
		else if (TestStep == 1 && T >= 5.f) { Mark(TEXT("右クリックを押して 1 秒（透明が入っている）")); }
		else if (TestStep == 2 && T >= 6.5f) { Mark(TEXT("透明の間に E を押した後（押したまま）")); }
		else if (TestStep == 3 && T >= 7.8f) { Mark(TEXT("右クリックを押したまま 1.8 秒（離すまで入らない）")); }
		else if (TestStep == 4 && T >= 9.4f) { Mark(TEXT("離して押し直して 1 秒（透明が入る = 待ちの 3 秒は付かない）")); }
		else if (TestStep == 5 && T >= 9.9f) { Mark(TEXT("透明の間に、再使用の待ちの E を押した後（出ない E では解けない）")); }
		else if (TestStep == 6 && T >= 11.f) { PutAll(); J->Sk.Ult = 100.f; J->Sk.PulseReadyAt = 0.f; J->Sk.EN = 100.f; Mark(TEXT("置き直した・奥の手と E の再使用を満に（右クリックは離している）")); }
		else if (TestStep == 7 && T >= 12.6f) { Mark(TEXT("F を押した後（ミラージュの透明）")); }
		else if (TestStep == 8 && T >= 13.5f) { J->Sk.PulseReadyAt = 0.f; Mark(TEXT("ミラージュの透明の間に E を押した後（解けない）")); }
		else if (TestStep == 9 && T >= 14.8f) { Mark(TEXT("ミラージュの間に右クリックも押して 0.8 秒")); }
		else if (TestStep == 10 && T >= 15.5f) { Mark(TEXT("両方の透明の間に E を押した後（右クリックの透明だけ解ける・欄は立ったまま）")); }
		else if (TestStep == 11 && T >= 18.6f) { Mark(TEXT("ミラージュが切れた後（欄が下りる）")); }
		else if (TestStep == 12 && T >= 19.f) { Mark(TEXT("台本の終わり")); }
		J->Move->bSkillAlt = (T >= 4.f && T < 7.9f) || (T >= 8.4f && T < 10.f) || (T >= 14.f && T < 16.f);
		J->Move->bSkillE = (T >= 6.f && T < 6.1f) || (T >= 9.6f && T < 9.7f) || (T >= 13.f && T < 13.1f) || (T >= 15.f && T < 15.1f);
		J->Move->bSkillF = (T >= 12.f && T < 12.1f);
		J->Move->bSkillQ = false;
		J->Move->bFire = false;
		J->Move->FireYawDeg = 180.f; J->Move->FirePitchDeg = 0.f;
		return;
	}
	if (GXGearCCRuleTest == 11 && InPlay())
	{
		// 台本 11（スキル 波 4 = アサルト）: コアの内部に A のアサルト（As）と B の 2 機。
		//   4 = Q 突進（B0 が進む線の上 14 m 先）/ 5 = Q（再使用の内 = 出ない）/ 13 = Q（8 秒後 = 出る）/ 16 = E → 16.5〜18.5 B1 を撃つ（破甲）
		//   25 = F ゲートインパクト（B0 6 m・B1 10 m）/ 25.5 = Q → 26 = B0・B1 を倒す（追い風 × 2・コアを A が × 2 で制圧 = 3 秒）
		TArray<AXGearCCPawn*> A, B;
		AXGearCCPawn* Human = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } else { (P->Team == 0 ? A : B).Add(P); } } }
		// 🔴 単独のランでは A のアサルトは人の機体 = 台本は B のアサルト（人でない）を使い、的は A の人でない 2 機
		AXGearCCPawn* As = nullptr;
		for (AXGearCCPawn* P : B) { if (P->RoleIdx == 0) { As = P; break; } }
		if (!As || A.Num() < 2 || !As->Move) { return; }
		AXGearCCPawn* B0 = A[0];
		AXGearCCPawn* B1 = A[1];
		const float T = GS->Elapsed();
		float ZF = 0.f;
		const bool bLevel = As->InteriorFloorZM(ZF);
		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };
		auto Mark = [&](const TCHAR* What)
		{
			const FVector2D Pa = As->MapXY(), P0 = B0->MapXY(), P1 = B1->MapXY();
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 %d: %s ｜ As (%.2f, %.2f)・B0 (%.2f, %.2f) HP %.1f・B1 (%.2f, %.2f) HP %.1f ｜ 突進 %d 回（当てた %d）・再使用の残り %.2f・衝撃で当てた %d・追い風 %d・当たった弾 %lld・コアの持ち主 %d"), T, TestStep, What,
			       Pa.X, Pa.Y, P0.X, P0.Y, B0->HP, P1.X, P1.Y, B1->HP, As->Move->DashStarts, DashHits, As->Move->DashCdT, ImpactHits, Tailwinds, ShotsHit, int32(GS->CoreOwner));
			++TestStep;
		};
		auto AimBody = [&](AXGearCCPawn* To) { const FRotator R = (To->GetActorLocation() - As->GetActorLocation()).Rotation(); As->Move->FireYawDeg = R.Yaw; As->Move->FirePitchDeg = R.Pitch; };
		if (TestStep == 0 && T >= 3.f) { Put(As, 14.f, 0.f, 180.f); Put(B0, 0.f, 0.f, 0.f); Put(B1, -16.f, 0.f, 0.f); if (Human) { Put(Human, 26.f, 8.f, 180.f); } B0->HP = B0->MaxHP; B1->HP = B1->MaxHP; Mark(TEXT("置いた")); }
		else if (TestStep == 1 && T >= 4.6f) { Mark(TEXT("Q の 0.6 秒後（突進 22 m・B0 に 120 + 横へ押す）")); }
		else if (TestStep == 2 && T >= 5.6f) { Mark(TEXT("再使用の内の Q の後（出ない）")); }
		else if (TestStep == 3 && T >= 12.8f) { Put(As, 14.f, 0.f, 180.f); Put(B0, 0.f, 12.f, 0.f); Put(B1, -16.f, 0.f, 0.f); Mark(TEXT("置き直した（B0 は線の外）")); }
		else if (TestStep == 4 && T >= 13.7f) { Mark(TEXT("8 秒後の Q の後（出る・誰にも触れない）")); }
		else if (TestStep == 5 && T >= 15.8f) { Put(As, 14.f, 0.f, 180.f); Put(B1, -16.f, 0.f, 0.f); B1->HP = B1->MaxHP; Mark(TEXT("置き直した（破甲の前）")); }
		else if (TestStep == 6 && T >= 19.5f) { Mark(TEXT("E の後に B1 を 2 秒 撃った後（1 発目 35・2 発目から × 1.25）")); }
		else if (TestStep == 7 && T >= 24.8f) { Put(As, 14.f, 0.f, 180.f); Put(B0, 8.f, 0.f, 0.f); Put(B1, 14.f, 10.f, 0.f); B0->HP = B0->MaxHP; B1->HP = B1->MaxHP; As->Sk.Ult = 100.f; Mark(TEXT("置き直した（B0 6 m・B1 10 m）・奥の手を満に")); }
		else if (TestStep == 8 && T >= 25.45f) { Mark(TEXT("F の 0.45 秒後（150 + 外へ 14 m）")); }
		else if (TestStep == 9 && T >= 26.f) { Mark(TEXT("Q の 0.5 秒後・B0 と B1 を倒す前")); Kill(B0, As, TEXT("台本")); Kill(B1, As, TEXT("台本")); if (Human && !Human->bDead) { Kill(Human, As, TEXT("台本")); } }   // 人の機体もコアの内部に置いてある = 残すと争奪のまま（1 本目）
		else if (TestStep == 10 && T >= 26.2f) { Mark(TEXT("倒した 0.2 秒後（追い風 = 倒した数だけ再使用が半分）")); }
		else if (TestStep == 11 && T >= 33.f) { Mark(TEXT("台本の終わり（コアは A の物）")); }
		As->Move->bSkillQ = (T >= 4.f && T < 4.1f) || (T >= 5.f && T < 5.1f) || (T >= 13.f && T < 13.1f) || (T >= 25.5f && T < 25.6f);
		As->Move->bSkillE = (T >= 16.f && T < 16.1f);
		As->Move->bSkillF = (T >= 25.f && T < 25.1f);
		As->Move->bFire = (T >= 16.5f && T < 18.5f);
		if (T >= 15.8f && T < 19.f) { AimBody(B1); }
		else if (T >= 25.3f) { As->Move->FireYawDeg = 90.f; As->Move->FirePitchDeg = 0.f; }
		else { As->Move->FireYawDeg = 180.f; As->Move->FirePitchDeg = 0.f; }
		return;
	}
	if (GXGearCCRuleTest == 10 && InPlay())
	{
		// 台本 10（スキル 波 3 = 飛行）: A のオペレーター（O）を周回の道の 1 点に、道の横向きに置く。
		//   4 秒 = 右クリックで飛ぶ → 前へ全開（EN 切れ 12.3 秒 → 下に床が無ければ猶予 5 秒 → 自動で近い足場へ）
		//   40 秒 = 出発点に置き直して飛ぶ → 43.5 秒 = 右クリック（空洞の上なら猶予）→ 44.5 秒 = 出発点を指して右クリック（着地の指定）
		AXGearCCPawn* O = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (!P->IsPlayerControlled() && P->Team == 0 && P->RoleIdx == 3) { O = P; break; } } }
		const UXGearCCBoard* Bd = UXGearCCBoard::Get(GetWorld());
		if (!O || !O->Move || !Bd || Bd->Loops.Num() < 1 || Bd->Loops[0].Pts.Num() < 2) { return; }
		const float T = GS->Elapsed();
		const FVector2D S0 = Bd->Loops[0].Pts[0], S1 = Bd->Loops[0].Pts[1];
		const float RoadYaw = FMath::RadiansToDegrees(FMath::Atan2(S1.Y - S0.Y, S1.X - S0.X));
		UXGearCCMovement* M = O->Move;
		if (TestStep == 0 && T >= 3.f) { O->PlaceAt(S0, RoadYaw + GXGearCCRuleTestSide); TestStartCm = O->GetActorLocation(); TestFwd = O->GetActorForwardVector(); ++TestStep; UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 10: 置いた（道の向き %.0f°・機体の向き %.0f°）"), T, RoadYaw, RoadYaw + GXGearCCRuleTestSide); }
		else if (TestStep == 1 && T >= 40.f) { O->SetDrive(0.f, 0.f, true); O->PlaceAt(S0, RoadYaw + GXGearCCRuleTestSide); ++TestStep; UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 10: 出発点に置き直した"), T); }
		// 入力
		// 2 回目: 41 秒 = 飛ぶ・46.5 秒 = 空洞の上で切る（猶予）・47.5 秒 = 出発点から 50 m の床を指す
		M->bSkillAlt = (T >= 4.f && T < 4.1f) || (T >= 41.f && T < 41.1f) || (T >= 46.5f && T < 46.6f) || (T >= 47.5f && T < 47.6f);
		if ((T >= 4.5f && T < 20.f) || (T >= 41.5f && T < 46.5f)) { O->SetDrive(1.f, 0.f, false); }
		else if (T >= 20.f && T < 40.f) { O->SetDrive(0.f, 0.f, true); }
		else if (T >= 46.5f) { O->SetDrive(0.f, 0.f, true); }
		if (T >= 47.f)
		{
			const FVector Pd = TestStartCm + TestFwd * 5000.f - FVector(0.f, 0.f, 100.f);
			const FRotator R = (Pd - (O->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation();
			M->FireYawDeg = R.Yaw; M->FirePitchDeg = R.Pitch;
		}
		// 0.5 秒ごとの行
		const int32 Slot = FMath::FloorToInt(T * 2.f);
		if (Slot != TestSlot && T >= 3.f && T < 60.f)
		{
			TestSlot = Slot;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 飛行: 飛んでいる %d・基準の床からの高さ %.2f m・EN %.1f・下に床 %d・猶予 %.2f・自動 %d・速さ %.1f・出発点から %.1f m・落下中 %d ｜ 始めた %d・降りた %d・指した %d・自動で探した %d・引っ掛かりから戻した %d・HP %.0f"), T,
			       M->bFlying ? 1 : 0, (float(O->GetActorLocation().Z) - M->FlyBaseZCm) / 100.f, M->FlyEN, M->bFlyFloor ? 1 : 0, M->FlyGraceT, M->bAutoLand ? 1 : 0, M->FwdSpeedMps,
			       float(FVector::Dist2D(O->GetActorLocation(), TestStartCm)) / 100.f, M->bDropping ? 1 : 0, M->FlyStarts, M->FlyLands, M->FlyDesignates, M->FlyAutoFinds, M->FlyUnstucks, O->HP);
		}
		return;
	}
	if (GXGearCCRuleTest == 22 && InPlay())
	{
		// 台本 22（β F3 の続き・監査役 J-2）: A のオペレーターを、南の途切れ目（270°）を繋ぐ梁の真上（盤面 0, −78 = 輪の芯）へ、
		//   高い床（可動橋の床板 = 床 + 19 m）から飛んで来た姿（飛行中・EN 0・基準の床 = 床 + 19 m）で置く → すぐ自動で近い足場を探して降りる。
		//   ✅ = 降りた 1・梁の輪（r 75〜81 m）の外。陰性対照 = 直しの無い版（ビルド n0_build1 の n0_j2neg = 梁の箱の上で降下が止まったまま = 降りた 0・機体 z 12.64 m）
		AXGearCCPawn* O = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (!P->IsPlayerControlled() && P->Team == 0 && P->RoleIdx == 3) { O = P; break; } } }
		if (!O || !O->Move)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 22: A のオペレーターの bot が居ない = 何も測っていない（xgear.CCMatch 1 と bot の編成を確かめる）")); }   // 段は進めない（bot が後から現れたら「置いた」から始まる）
			return;
		}
		const float T = GS->Elapsed();
		UXGearCCMovement* M = O->Move;
		O->SetDrive(0.f, 0.f, true);
		M->bSkillAlt = false;
		if (TestStep == 0 && T >= 3.f)
		{
			O->PlaceAt(FVector2D(0.f, -78.f), 90.f);
			FVector L = O->GetActorLocation();
			const float FloorZ = float(L.Z) - M->HoverCm() - M->HalfHeightCm;
			L.Z += 1500.;
			O->SetActorLocation(L, false, nullptr, ETeleportType::TeleportPhysics);
			M->bFlying = true; M->bAutoLand = false; M->bFlyDesc = false; M->bFlyGraced = true; M->FlyGraceT = 0.f; M->FlyAutoT = 0.f; M->bDropping = false;
			M->FlyBaseZCm = FloorZ + 1900.f;
			M->FlyEN = 0.f;
			TestStartCm = L;
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 22: 置いた（盤面 0, −78・床 z %.2f m・機体 z %.2f m・基準の床 z %.2f m・EN 0・飛行中）"), T, FloorZ / 100.f, float(L.Z) / 100.f, M->FlyBaseZCm / 100.f);
		}
		if (TestStep == 1 && T >= 14.f)
		{
			// 走査（監査役の計器）: 梁の輪の上（列の芯 r 76.35 / 79.65・1° 刻み）× 高さ 2 つ（梁の上すれすれ z 13.2 m / 可動橋の床板から来た高さ z 31 m）から自動の探しを呼び、
			//   得た点の「実際に降り始める位置」（点の 1 m 手前 = 到着の許し）の柱に梁の箱が在る数を数える（飛ばさずに数える）。✅ = 0
			++TestStep;
			int32 NFrom = 0, NFound = 0, NBlock = 0;
			FVector2D FirstFrom(0.f, 0.f), FirstPt(0.f, 0.f);
			static const float Rr[2] = { 76.35f, 79.65f }, Zz[2] = { 1320.f, 3100.f };
			for (int32 zi = 0; zi < 2; ++zi) { for (int32 ri = 0; ri < 2; ++ri) { for (int32 k = 0; k < 360; ++k)
			{
				const float A = FMath::DegreesToRadians(float(k));
				const FVector2D Mp(Rr[ri] * FMath::Cos(A), Rr[ri] * FMath::Sin(A));
				const FVector From = UXGearCCBoard::MapToWorld(Mp, Zz[zi]);
				++NFrom;
				FVector2D Pt;
				if (!M->FlyFindLanding(From, Pt)) { continue; }
				++NFound;
				const FVector2D To(Pt.X - From.X, Pt.Y - From.Y);
				const float Dl = float(To.Size());
				const FVector2D Arr = (Dl > 100.f) ? Pt - To / Dl * 100.f : FVector2D(From.X, From.Y);
				float Zf = 0.f;
				if (!M->FlyFloorBelow(FVector(Arr.X, Arr.Y, From.Z), 0.f, Zf)) { continue; }
				if (M->FlyBeamColumn(FVector(Arr.X, Arr.Y, From.Z), Zf, 10.f))
				{
					if (NBlock == 0) { FirstFrom = Mp; FirstPt = UXGearCCBoard::WorldToMap(FVector(Arr.X, Arr.Y, 0.f)); }
					++NBlock;
				}
			} } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 22 走査: 梁の輪の上の出発点 %d（列 2 × 1° 刻み × 高さ 2）→ 足場が見つかった %d・降り始める位置（点の 1 m 手前）の柱に梁の箱 %d %s ｜ 最初の 1 つ: 出発 盤面 %.1f, %.1f → 降り始め %.1f, %.1f（余白の定数 %.0f cm）"), T,
			       NFrom, NFound, NBlock, (NBlock == 0 && NFound > 0) ? TEXT("✅") : TEXT("🔴"), FirstFrom.X, FirstFrom.Y, FirstPt.X, FirstPt.Y, UXGearCCMovement::FlyBeamMarginCm);
		}
		if (TestStep == 2 && T >= 16.f)
		{
			// 走査 2（監査役の「判断できない 2」）: 梁の輪のすぐ内と外（r 72.0 / 84.0・1° 刻み）× 梁の高さの帯の中の飛ぶ高さ 2 つ（機体の中心 z 10.9 / 11.9 m）から自動の探しを呼び、
			//   得た点までの水平の道（今の高さ）が梁の箱を横切る数 = 側面で止められ、8 秒ごとに同じ点を選び直し得る場面。✅ = 0
			++TestStep;
			int32 NFrom = 0, NFound = 0, NCross = 0;
			FVector2D FirstFrom(0.f, 0.f), FirstPt(0.f, 0.f);
			static const float Rr[2] = { 72.0f, 84.0f }, Zz[2] = { 1090.f, 1190.f };
			for (int32 zi = 0; zi < 2; ++zi) { for (int32 ri = 0; ri < 2; ++ri) { for (int32 k = 0; k < 360; ++k)
			{
				const float A = FMath::DegreesToRadians(float(k));
				const FVector2D Mp(Rr[ri] * FMath::Cos(A), Rr[ri] * FMath::Sin(A));
				const FVector From = UXGearCCBoard::MapToWorld(Mp, Zz[zi]);
				++NFrom;
				FVector2D Pt;
				if (!M->FlyFindLanding(From, Pt)) { continue; }
				++NFound;
				if (M->FlyBeamPath(From, Pt))
				{
					if (NCross == 0) { FirstFrom = Mp; FirstPt = UXGearCCBoard::WorldToMap(FVector(Pt.X, Pt.Y, 0.f)); }
					++NCross;
				}
			} } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 22 走査 2: 梁の輪のすぐ内と外の出発点 %d（r 72 / 84 × 1° 刻み × 高さ 2）→ 足場が見つかった %d・そこまでの水平の道が梁の箱を横切る %d %s ｜ 最初の 1 つ: 出発 盤面 %.1f, %.1f → 点 %.1f, %.1f"), T,
			       NFrom, NFound, NCross, (NCross == 0 && NFound > 0) ? TEXT("✅") : TEXT("🔴"), FirstFrom.X, FirstFrom.Y, FirstPt.X, FirstPt.Y);
		}
		// 🔴 中間の監査（判断できない 3）: 足した枝 2 つの陽性対照（走査は枝を通らない）
		//   枝 1（18 秒）= 梁の真上で「自動の着地・着地の点 = 今の位置（梁の真下の道）」を直に入れる → 到着の柱の確かめが梁を見つけて降下に入らず探し直す（やめた +1）→ 別の足場へ降りる
		//   枝 2（28 秒）= 梁の真上で「自動の降下中」を直に入れる → 梁の箱の上で止まる → 8 秒で諦めて（やめた +1）その刻みで別の足場を探し、降りる
		if ((TestStep == 3 && T >= 18.f) || (TestStep == 5 && T >= 28.f))
		{
			const bool bBranch2 = (TestStep == 5);
			// 🔴 置き場 = 梁の外の縁（盤面 1.5, −81.7 = 直しの無い版 n0_j2neg が止まった点）: 床は読める（道）が機体の体が梁の箱に掛かる。
			//    梁の芯の真上（0, −78）は床の読みが「床なし」を返す = 降下に入らず別の道で探し直すので、足した枝を通らない（n2_j2c で見た）
			O->PlaceAt(FVector2D(1.5f, -81.7f), 90.f);
			FVector L = O->GetActorLocation();
			const float FloorZ = float(L.Z) - M->HoverCm() - M->HalfHeightCm;
			L.Z += 1500.;
			O->SetActorLocation(L, false, nullptr, ETeleportType::TeleportPhysics);
			M->bFlying = true; M->bAutoLand = true; M->bFlyDesc = bBranch2; M->bFlyGraced = true; M->FlyGraceT = 0.f; M->FlyAutoT = 0.f; M->bDropping = false;
			M->FlyBaseZCm = FloorZ;
			M->LandXCm = float(L.X); M->LandYCm = float(L.Y);
			TestStartCm = FVector(float(M->FlyAutoGiveUps), float(M->FlyLands), 0.f);
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 22 枝 %d: 梁の外の縁の真上に置いた（盤面 1.5, −81.7・自動の着地%s・着地の点 = 真下の道）"), T, bBranch2 ? 2 : 1, bBranch2 ? TEXT("・降下中") : TEXT(""));
		}
		if ((TestStep == 4 && T >= 27.5f) || (TestStep == 6 && T >= 46.f))
		{
			const bool bBranch2 = (TestStep == 6);
			const int32 dG = M->FlyAutoGiveUps - int32(TestStartCm.X), dL = M->FlyLands - int32(TestStartCm.Y);
			const FVector2D Mp2 = O->MapXY();
			const bool bOk = dG >= 1 && dL >= 1 && !M->bFlying && (Mp2.Size() > 81.3f + 2.f || Mp2.Size() < 74.7f - 2.f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 22 枝 %d の結果: やめた +%d・降りた +%d・飛んでいる %d・盤面 %.1f, %.1f（中心から %.1f m = 梁の輪 74.7〜81.3 m の外）%s"), T,
			       bBranch2 ? 2 : 1, dG, dL, M->bFlying ? 1 : 0, Mp2.X, Mp2.Y, float(Mp2.Size()), bOk ? TEXT("✅") : TEXT("🔴"));
			++TestStep;
		}
		if (TestStep >= 4 && TestStep <= 6) { M->FlyEN = 100.f; }   // 枝の間は EN 切れを混ぜない
		const int32 Slot = FMath::FloorToInt(T * 2.f);
		if (Slot != TestSlot && TestStep >= 1 && (T < 14.f || (T >= 18.f && T < 46.f)))
		{
			TestSlot = Slot;
			const FVector2D Mp = O->MapXY();
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 梁の上: 飛んでいる %d・降下 %d・自動 %d・機体 z %.2f m・盤面 %.1f, %.1f（中心から %.1f m）・下に床 %d ｜ 降りた %d・自動で探した %d・やめた %d・引っ掛かりから戻した %d"), T,
			       M->bFlying ? 1 : 0, M->bFlyDesc ? 1 : 0, M->bAutoLand ? 1 : 0, float(O->GetActorLocation().Z) / 100.f, Mp.X, Mp.Y, float(Mp.Size()), M->bFlyFloor ? 1 : 0,
			       M->FlyLands, M->FlyAutoFinds, M->FlyAutoGiveUps, M->FlyUnstucks);
		}
		return;
	}
	if (TickTestTune()) { return; }   // 🔴 docs/78 §5z-16: 段 1 の台本（28〜）は別の関数（この関数を大きくしない）
	if (TickTestWall()) { return; }   // RI1 段 1d: 台本 62・63
	if (TickTestRi()) { return; }     // 🔴 RI1 段 2: 台本 70〜73（XGearCCTestRi.cpp・製品の版では空）
	if (GXGearCCRuleTest == 8 && InPlay())
	{
		// 台本 8（スキル 波 3 = オペレーター）: コアの内部に A のオペレーター（O）と B の 2 機（B0・B1）。xgear.CCEndgameSec 60 と一緒に回す（60 秒から終盤）
		//   4 = Q スキャン / 10 = E ドローン（B0 へ・張り付いて 160）/ 27 = E 2 機目（B0 を 54 m に離して、B0 がドローンを撃ち落とす）/ 36 = F レイ（B0 の足元・B1 は 5 m 横）
		//   62 = F（終盤の 1 発目）・64 = F（奥の手なしの 2 発目）・66 = F（3 発目 = 出ない）/ 68〜70.5 = O が B1 を撃つ（過負荷 ×1.4）
		TArray<AXGearCCPawn*> A, B;
		AXGearCCPawn* Human = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } else { (P->Team == 0 ? A : B).Add(P); } } }
		AXGearCCPawn* O = nullptr;
		for (AXGearCCPawn* P : A) { if (P->RoleIdx == 3) { O = P; break; } }
		if (!O || B.Num() < 2 || !O->Move) { return; }
		AXGearCCPawn* B0 = B[0];
		AXGearCCPawn* B1 = B[1];
		const float T = GS->Elapsed();
		float ZF = 0.f;
		const bool bLevel = O->InteriorFloorZM(ZF);
		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };
		const AXGearCCTeamState* TsA = TeamSt[0].Get();
		auto Mark = [&](const TCHAR* What)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 %d: %s ｜ 印 %d・B0 の HP %.1f・B1 の HP %.1f・出したドローン %d・落とされた %d・レイ %d 発（当たり %d）・O の奥の手 %.0f・当たった弾 %lld・相 %d"), T, TestStep, What,
			       TsA ? TsA->Marks.Num() : -1, B0->HP, B1->HP, DronesSent, DronesDown, RayCasts, RayHits, O->Sk.Ult, ShotsHit, int32(GS->Phase));
			++TestStep;
		};
		auto PutAll = [&]() { Put(O, 14.f, 0.f, 180.f); Put(B0, -16.f, 0.f, 0.f); Put(B1, -16.f, 5.f, 0.f); if (Human) { Put(Human, 26.f, 7.f, 180.f); } };
		auto AimFloor = [&](AXGearCCPawn* To) { const FRotator R = ((To->GetActorLocation() - FVector(0.f, 0.f, 100.f)) - (O->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation(); O->Move->FireYawDeg = R.Yaw; O->Move->FirePitchDeg = R.Pitch; };
		auto AimBody = [&](AXGearCCPawn* To) { const FRotator R = (To->GetActorLocation() - O->GetActorLocation()).Rotation(); O->Move->FireYawDeg = R.Yaw; O->Move->FirePitchDeg = R.Pitch; };
		if (TestStep == 0 && T >= 3.f) { PutAll(); Mark(TEXT("置いた")); }
		else if (TestStep == 1 && T >= 4.5f) { Mark(TEXT("O が Q を押した後（スキャン = 印 2）")); }
		else if (TestStep == 2 && T >= 9.6f) { Mark(TEXT("5 秒の後（印 0）")); }
		else if (TestStep == 3 && T >= 12.f) { Mark(TEXT("ドローンが張り付いている所（印 1）")); }
		else if (TestStep == 4 && T >= 16.5f) { Mark(TEXT("ドローンの終わりの後（B0 に 4 秒 × 40）")); }
		else if (TestStep == 5 && T >= 26.5f) { Put(B0, -40.f, 0.f, 0.f); Mark(TEXT("B0 を 54 m に離した")); }
		else if (TestStep == 6 && T >= 30.f) { Mark(TEXT("2 機目を B0 が撃ち落とした後（B0 の HP は変わらない）")); }
		else if (TestStep == 7 && T >= 35.5f) { PutAll(); O->Sk.Ult = 100.f; B0->HP = B0->MaxHP; B1->HP = B1->MaxHP; Mark(TEXT("置き直した・奥の手を満に・HP を満に")); }
		else if (TestStep == 8 && T >= 38.f) { Mark(TEXT("レイの着弾の後（B0 = 中心 350・B1 = 5 m 横）")); }
		else if (TestStep == 9 && T >= 61.f) { PutAll(); O->Sk.Ult = 100.f; B0->HP = B0->MaxHP; B1->HP = B1->MaxHP; Mark(TEXT("終盤・置き直した・奥の手を満に・HP を満に")); }
		else if (TestStep == 10 && T >= 67.5f) { Mark(TEXT("終盤の F を 3 回 押した後（2 発だけ出る）")); }
		else if (TestStep == 11 && T >= 71.5f) { Mark(TEXT("O が B1 を 2.5 秒 撃った後（過負荷 × 1.4）")); }
		else if (TestStep == 12 && T >= 72.f) { Mark(TEXT("台本の終わり")); }
		O->Move->bSkillQ = (T >= 4.f && T < 4.2f);
		O->Move->bSkillE = (T >= 10.f && T < 10.2f) || (T >= 27.f && T < 27.2f);
		O->Move->bSkillF = (T >= 36.f && T < 36.2f) || (T >= 62.f && T < 62.2f) || (T >= 64.f && T < 64.2f) || (T >= 66.f && T < 66.2f);
		O->Move->bFire = (T >= 68.f && T < 70.5f);
		if (T >= 68.f && T < 70.5f) { AimBody(B1); }
		else if (T >= 35.9f && T < 67.f) { AimBody(B0); }   // 照準を機体に乗せる = その足元の床に落ちる（1 本目は床の下を狙って、手前 20.7 m の床に落ちた = 台本の誤り）
		else { AimBody(B0); }
		// B0 は 27.2〜29.5 秒、飛んでくるドローンを撃つ
		if (B0->Move)
		{
			AXGearCCDrone* Dr = nullptr;
			for (const TWeakObjectPtr<AXGearCCDrone>& Dw : Drones) { if (Dw.IsValid()) { Dr = Dw.Get(); break; } }
			B0->Move->bFire = (T >= 27.2f && T < 29.5f) && Dr != nullptr;
			if (Dr) { const FRotator Rb = (Dr->GetActorLocation() - (B0->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation(); B0->Move->FireYawDeg = Rb.Yaw; B0->Move->FirePitchDeg = Rb.Pitch; }
		}
		return;
	}
	if (GXGearCCRuleTest == 6 && InPlay())
	{
		// 台本 6（スキル 波 2 = ディフェンダーの壁）: コアの内部に A のディフェンダー（D）と B の 1 機（B0）を 30 m 離して置く。
		//   4.0〜4.5 秒 = D が B0 の向き・下向き 4° で Q（下見）→ 離して置く / 6〜13 秒 = B0 が D を撃ち続ける（壁が止める → 節が割れた後は D に当たる）
		//   20.0〜20.5 秒 = 2 枚目 / 22〜32 秒 = B0 が D へ向かって走る（壁で止まる → 崩れた後に進む）
		TArray<AXGearCCPawn*> A, B;
		AXGearCCPawn* Human = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } else { (P->Team == 0 ? A : B).Add(P); } } }
		AXGearCCPawn* D = nullptr;
		for (AXGearCCPawn* P : A) { if (P->RoleIdx == 1) { D = P; break; } }
		if (!D || B.Num() < 1 || !D->Move) { return; }
		AXGearCCPawn* B0 = B[0];
		const float T = GS->Elapsed();
		float ZF = 0.f;
		const bool bLevel = D->InteriorFloorZM(ZF);
		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };
		auto Mark = [&](const TCHAR* What)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 %d: %s ｜ D の HP %.1f・壁の残り %d・置いた壁 %d・壁に当たった弾 %lld（削った %.0f）・B0 と D の間隔 %.1f m・B0 の速さ %.1f ｜ 天蓋に当たった弾 %lld・区画 %d・B0 は敵の区画の中 %d・B0 の最高速 %.2f"), T, TestStep, What,
			       D->HP, D->Sk.WallCharges, WallsPlaced, WallHits, WallDamage, float(FVector::Dist2D(B0->GetActorLocation(), D->GetActorLocation())) / 100.f, B0->Move ? B0->Move->FwdSpeedMps : 0.f,
			       CanopyHits, GS->Fields.Num(), (B0->Move && B0->Move->bInSlowField) ? 1 : 0, B0->Move ? B0->Move->VMaxMps : 0.f);
			++TestStep;
		};
		auto PutAll = [&]() { Put(D, 14.f, 0.f, 180.f); Put(B0, -16.f, 0.f, 0.f); if (Human) { Put(Human, 26.f, 7.f, 180.f); } B0->SetDrive(0.f, 0.f, true); };
		auto AimD = [&]() { const FRotator R = (B0->GetActorLocation() - D->GetActorLocation()).Rotation(); D->Move->FireYawDeg = R.Yaw; D->Move->FirePitchDeg = -4.f; };
		if (TestStep == 0 && T >= 3.f) { PutAll(); Mark(TEXT("置いた")); }
		else if (TestStep == 1 && T >= 4.6f) { Mark(TEXT("D が Q を 0.5 秒 押して離した後")); }
		else if (TestStep == 2 && T >= 5.9f) { Mark(TEXT("固まった後・B0 が撃ち始める前")); }
		else if (TestStep == 3 && T >= 8.f) { Mark(TEXT("B0 が 2 秒 撃った所（壁が止めている = D の HP は満）")); }
		else if (TestStep == 4 && T >= 13.f) { Mark(TEXT("B0 が 7 秒 撃った所（節が割れた後は D に当たる）")); }
		else if (TestStep == 5 && T >= 17.f) { PutAll(); Mark(TEXT("壁が崩れた後・12 秒で 1 回分 戻る")); }
		else if (TestStep == 6 && T >= 21.7f) { Mark(TEXT("2 枚目が固まった後・B0 が走り始める前")); }
		else if (TestStep == 7 && T >= 27.f) { Mark(TEXT("B0 が 5 秒 D へ向かって走った所（壁で止まる）")); }
		else if (TestStep == 8 && T >= 33.f) { Mark(TEXT("壁が崩れた後に 3 秒（B0 は進む）")); B0->SetDrive(0.f, 0.f, true); }
		else if (TestStep == 9 && T >= 35.5f) { PutAll(); D->HP = D->MaxHP; Mark(TEXT("置き直した・D の HP を満に")); }
		else if (TestStep == 10 && T >= 36.3f) { Mark(TEXT("D が E を押した後（天蓋）")); }
		else if (TestStep == 11 && T >= 40.f) { Mark(TEXT("B0 が外から 3 秒 撃った所（天蓋が止める = D の HP は満）")); }
		else if (TestStep == 12 && T >= 43.f) { Mark(TEXT("天蓋が消えた後も 1.8 秒 撃った所（D に当たる）")); }
		else if (TestStep == 13 && T >= 44.9f) { PutAll(); D->Sk.Ult = 100.f; Mark(TEXT("置き直した・奥の手を満に")); }
		else if (TestStep == 14 && T >= 45.3f) { Mark(TEXT("D が F を押した後（アンカーフィールド）")); }
		else if (TestStep == 15 && T >= 48.0f) { Mark(TEXT("B0 がブーストを押して区画の中を走っている所（頭打ち × 0.65・ブースト不可）")); }
		else if (TestStep == 16 && T >= 52.5f) { Mark(TEXT("区画が消えた後")); B0->SetDrive(0.f, 0.f, true); }
		else if (TestStep == 17 && T >= 55.5f) { PutAll(); Mark(TEXT("置き直した（3 枚目の前）")); }
		else if (TestStep >= 18 && TestStep <= 20)
		{
			// 監査役の「測っていない所」: 生えている途中（節を決めた後・固まる 0.3 秒前）の壁の中心へ B0 を置く → 固まった後に動けるか
			AXGearCCWall* Wl = nullptr;
			for (TActorIterator<AXGearCCWall> Wt(GetWorld()); Wt; ++Wt) { Wl = *Wt; break; }
			auto Where = [&](const TCHAR* What)
			{
				if (!Wl) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本: 壁の中の B0（%s）= 壁が無い"), T, What); return; }
				const FVector L = Wl->GetActorTransform().InverseTransformPosition(B0->GetActorLocation());
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本: 壁の中の B0（%s）= 壁の中心から 厚さの向き %.2f m・長さの向き %.2f m・速さ %.1f・節のビット %d"), T, What, float(L.X) / 100.f, float(L.Y) / 100.f,
				       B0->Move ? B0->Move->FwdSpeedMps : 0.f, int32(Wl->Mask));
			};
			if (TestStep == 18 && T >= 57.2f)
			{
				if (Wl) { const FVector Wp = Wl->GetActorLocation(); Put(B0, float(Wp.X) / 100.f, -float(Wp.Y) / 100.f, 0.f); }
				Where(TEXT("置いた = 固まる 0.3 秒前"));
				Mark(TEXT("B0 を生えている途中の壁の中心へ置いた"));
			}
			else if (TestStep == 19 && T >= 58.5f) { Where(TEXT("固まって 1 秒後・止まったまま")); Mark(TEXT("固まって 1 秒後")); }
			else if (TestStep == 20 && T >= 60.5f) { Where(TEXT("前へ 2 秒 走らせた後")); Mark(TEXT("前へ 2 秒 走らせた後")); B0->SetDrive(0.f, 0.f, true); }
			if (T >= 58.5f && T < 60.5f) { B0->SetDrive(1.f, 0.f, false); }
		}
		else if (TestStep == 21 && T >= 61.f) { Mark(TEXT("台本の終わり")); }
		D->Move->bSkillE = (T >= 36.f && T < 36.2f);
		D->Move->bSkillF = (T >= 45.f && T < 45.2f);
		D->Move->bSkillQ = (T >= 4.f && T < 4.5f) || (T >= 20.f && T < 20.5f) || (T >= 56.f && T < 56.5f);
		if ((T >= 3.9f && T < 21.f) || (T >= 55.6f && T < 57.f)) { AimD(); }
		// B0 の射撃（6〜13 秒）: D を狙う
		if (B0->Move)
		{
			B0->Move->bFire = (T >= 6.f && T < 13.f) || (T >= 37.f && T < 43.f);
			const FRotator Rb = (D->GetActorLocation() - B0->GetActorLocation()).Rotation();
			B0->Move->FireYawDeg = Rb.Yaw; B0->Move->FirePitchDeg = Rb.Pitch;
		}
		if (T >= 22.f && T < 33.f) { B0->SetDrive(1.f, 0.f, false); }
		if (T >= 45.5f && T < 52.5f) { B0->SetDrive(1.f, 0.f, false, true); }
		return;
	}
	if (GXGearCCRuleTest == 4 && InPlay())
	{
		// 台本 4（スキル 波 1 = サポート）: コアの内部に A のアサルト（A0）・A のサポート（S）・B の 1 機（B0）を置き、S の入力を台本で入れる。
		//   3 秒 = 置く・A0 の HP を 300 に / 4〜7 秒 = S が Q を押す（リペアビーム）/ 10 秒〜 = S が B0 を狙って E を押し続ける（スタンビーム）/ 20 秒 = S の奥の手を満にして F
		TArray<AXGearCCPawn*> A, B;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (!P->IsPlayerControlled()) { (P->Team == 0 ? A : B).Add(P); } } }   // 🔴 人の機体は使わない（框のリグの空ぶかしで走っていく = 1 本目の混入）
		AXGearCCPawn* S = nullptr;
		AXGearCCPawn* A0 = nullptr;
		for (AXGearCCPawn* P : A) { if (P->RoleIdx == 2 && !S) { S = P; } else if (!A0) { A0 = P; } }
		if (!S || !A0 || B.Num() < 1 || !S->Move) { return; }
		AXGearCCPawn* B0 = B[0];
		const float T = GS->Elapsed();
		float ZF = 0.f;
		const bool bLevel = S->InteriorFloorZM(ZF);
		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };
		auto AimAt = [&](AXGearCCPawn* To) { const FRotator R = (To->GetActorLocation() - S->GetActorLocation()).Rotation(); S->Move->FireYawDeg = R.Yaw; S->Move->FirePitchDeg = R.Pitch; };
		auto Mark = [&](const TCHAR* What) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 %d: %s ｜ A0 の HP %.1f・S の HP %.1f・S の EN %.1f・奥の手 %.1f・B0 の麻痺 %d・速さの倍率 %.2f・繋がり %d"), T, TestStep, What, A0->HP, S->HP, S->Sk.EN, S->Sk.Ult, B0->Move->bStun ? 1 : 0, B0->Move->SpeedK, S->Sk.BeamFoe.IsValid() ? 1 : 0); ++TestStep; };
		AXGearCCPawn* Human = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } } }
		// 人の機体は場面の横に、場面へ向けて置く（見えの枚を撮るため。台本の 3 機には入れない）
		auto PutAll = [&]() { Put(A0, 8.f, 0.f, 0.f); Put(S, 8.f, 10.f, 0.f); Put(B0, -8.f, 10.f, 0.f); if (Human) { Put(Human, 24.f, 5.f, 180.f); } };
		// 拠点の安全地帯の場面: B の拠点の中心からコアの向きへ、B0 = 20 m（区画の中）・S = 32 m（区画の外・B0 から 12 m）
		FVector2D BaseB = FVector2D::ZeroVector;
		if (const UXGearCCBoard* Bd = UXGearCCBoard::Get(GetWorld())) { for (const FXGearCCSite& St : Bd->Sites) { if (St.Kind == TEXT("base") && St.Team == B0->Team) { BaseB = St.P; break; } } }
		const FVector2D ToCore = (-BaseB).GetSafeNormal();
		if (TestStep == 0 && T >= 3.f) { PutAll(); A0->HP = 300.f; S->HP = 500.f; S->Sk.LastHurtTime = Now(); Mark(TEXT("置いた・A0 の HP を 300 に・S の HP を 500 に")); }
		else if (TestStep == 1 && T >= 4.f) { Mark(TEXT("S が Q を押す（リペアビーム）")); }
		else if (TestStep == 2 && T >= 6.f) { Mark(TEXT("2 秒 当てた所")); }
		else if (TestStep == 3 && T >= 7.f) { Mark(TEXT("S が Q を離す")); }
		else if (TestStep == 4 && T >= 10.f) { PutAll(); Mark(TEXT("S が B0 を狙って E を押す（スタンビーム）")); }
		else if (TestStep == 5 && T >= 10.5f) { Mark(TEXT("0.5 秒 当てた所（減速だけ）")); }
		else if (TestStep == 6 && T >= 11.5f) { Mark(TEXT("1.5 秒 当てた所（麻痺の途中）")); }
		else if (TestStep == 7 && T >= 13.f) { Mark(TEXT("3 秒 当てた所（麻痺は切れている・免疫）")); }
		else if (TestStep == 8 && T >= 16.f) { Mark(TEXT("S が E を離した後")); }
		else if (TestStep == 9 && T >= 20.f) { PutAll(); S->Sk.Ult = 100.f; A0->HP = 300.f; Mark(TEXT("奥の手を満にして F（リカバリーフィールド）・A0 の HP を 300 に")); }
		else if (TestStep == 10 && T >= 22.f) { Mark(TEXT("区画の 2 秒後")); }
		else if (TestStep == 11 && T >= 33.f)
		{
			// 陽性対照: B0 = 区画のすぐ外（27 m）・S = 32 m → 繋がるのが正しい（同じ線の上 = 見通しの条件を揃える）
			B0->PlaceAt(BaseB + ToCore * 27.f, 0.f); S->PlaceAt(BaseB + ToCore * 32.f, 0.f); S->Sk.EN = 100.f;
			Mark(TEXT("B0 を自陣の拠点の区画のすぐ外（27 m）へ・S を 32 m に置いた"));
		}
		else if (TestStep == 12 && T >= 35.5f) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本: 区画の場面（外）= S から B0 まで %.1f m・B0 は自陣の区画の中 %d・S は自陣の区画の中 %d"), T, float(FVector::Dist(S->GetActorLocation(), B0->GetActorLocation())) / 100.f, B0->InOwnBaseZone() ? 1 : 0, S->InOwnBaseZone() ? 1 : 0); Mark(TEXT("区画の外の B0 に 1.5 秒 押し続けた所（繋がるのが正しい）")); }
		else if (TestStep == 13 && T >= 37.f) { B0->PlaceAt(BaseB + ToCore * 20.f, 0.f); S->Sk.EN = 100.f; Mark(TEXT("B0 を自陣の拠点の区画の中（20 m）へ置いた")); }
		else if (TestStep == 14 && T >= 39.5f) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本: 区画の場面（中）= S から B0 まで %.1f m・B0 は自陣の区画の中 %d・S は自陣の区画の中 %d"), T, float(FVector::Dist(S->GetActorLocation(), B0->GetActorLocation())) / 100.f, B0->InOwnBaseZone() ? 1 : 0, S->InOwnBaseZone() ? 1 : 0); Mark(TEXT("区画の中の B0 に 1.5 秒 押し続けた所（繋がらないのが正しい）")); }
		else if (TestStep == 15 && T >= 41.f) { Mark(TEXT("台本の終わり")); }
		// 入力（刻みが読む欄へ直に = 置いてあるだけの機体は Local の役）
		S->Move->bSkillQ = (T >= 4.f && T < 7.f);
		S->Move->bSkillE = (T >= 10.f && T < 15.f) || (T >= 34.f && T < 36.f) || (T >= 38.f && T < 40.f);
		S->Move->bSkillF = (T >= 20.f && T < 20.5f);
		if (T >= 4.f && T < 7.f) { AimAt(A0); }
		if ((T >= 10.f && T < 15.f) || (T >= 34.f && T < 36.f) || (T >= 38.f && T < 40.f)) { AimAt(B0); }
		return;
	}
	if (GXGearCCRuleTest == 3 && InPlay())
	{
		// 台本 3: 人の機体を 12 秒ごとに倒す（撃破 → 動けない → 復帰の置き直し、の道を形 A で踏む）。拠点の区画の外へ出てから（中は安全）
		AXGearCCPawn* Me = nullptr;
		AXGearCCPawn* Foe = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Me = P; } } }
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (Me && P->Team != Me->Team) { Foe = P; break; } } }
		const int32 Want = FMath::FloorToInt(GS->Elapsed() / 12.f);
		if (Me && Foe && !Me->bDead && Want > TestStep && !Me->InOwnBaseZone())
		{
			TestStep = Want;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 台本 3: 人の機体 %s を倒す"), MatchT(), *Me->GetName());
			// 🔴 ダメージの口（ApplyDamage）は通さない: 倒す側の機体が自陣の拠点の区画の中に居る = 決まりどおり 0 になる（1 本目で撃破 0 回だった）。規則の「倒す」を直に呼ぶ
			Kill(Me, Foe, TEXT("台本"));
		}
		return;
	}
	if (GXGearCCRuleTest == 2 && InPlay())
	{
		// 的の台本（T3）: 人の機体（居なければ A の 1 機目）の前 50〜80 m に、相手のチームの機体を並べ続ける（倒れて復帰したら置き直す）
		AXGearCCPawn* Me = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Me = P; break; } } }
		if (!Me) { return; }
		const FHome* MyHome = Homes.FindByPredicate([Me](const FHome& H) { return H.P.Get() == Me; });
		const float Yaw = FMath::DegreesToRadians(MyHome->Yaw);
		const FVector2D Fwd(FMath::Cos(Yaw), FMath::Sin(Yaw)), Side(-FMath::Sin(Yaw), FMath::Cos(Yaw));
		int32 k = 0;
		for (const FHome& H : Homes)
		{
			AXGearCCPawn* P = H.P.Get();
			if (!P || P->Team == Me->Team || P->bDead) { continue; }
			const FVector2D Slot = MyHome->XY + Fwd * (50.f + 10.f * float(k)) + Side * (8.f * (float(k) - 1.5f));
			if (FVector2D::Distance(P->MapXY(), Slot) > 3.f) { P->PlaceAt(Slot, MyHome->Yaw + 180.f); }
			++k;
		}
		return;
	}
	// 規則の台本（無人）: 設計の数（docs/89 §1.1）と時刻が合うかを道具が見る。機体は置くだけ（動かさない）
	if (GXGearCCRuleTest != 1 || !InPlay()) { return; }
	TArray<AXGearCCPawn*> A, B;
	for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { (P->Team == 0 ? A : B).Add(P); } }
	if (A.Num() < 3 || B.Num() < 2) { return; }
	const float T = GS->Elapsed();
	float ZF = 0.f;
	const bool bLevel = A[0]->InteriorFloorZM(ZF);
	auto PutCore = [&](AXGearCCPawn* P, float X, float Y) { if (bLevel) { P->PlaceAtLevel(FVector2D(X, Y), 0.f, ZF); } else { P->PlaceAt(FVector2D(X, Y), 0.f); } };
	auto Mark = [&](const TCHAR* What) { UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 台本 %d: %s ｜ 得点 A %.2f・B %.2f"), T, TestStep, What, GS->ScoreA, GS->ScoreB); ++TestStep; };
	if (TestStep == 0 && T >= 3.f) { PutCore(A[0], 6.f, 0.f); Mark(TEXT("A の 1 機をコアの内部へ")); }
	else if (TestStep == 1 && T >= 20.f) { PutCore(B[0], -6.f, 0.f); Mark(TEXT("B の 1 機をコアの内部へ（争奪）")); }
	else if (TestStep == 2 && T >= 26.f) { Mark(TEXT("A の機体を倒す")); Kill(A[0], B[0], TEXT("台本")); }   // 🔴 規則の「倒す」を直に（ダメージの口は拠点の安全地帯の決まりで 0 になりうる = 台本 3 と同じ）
	else if (TestStep == 3 && T >= 40.f && SubXY.Num() > 0) { B[1]->PlaceAt(SubXY[0], 0.f); Mark(TEXT("B の 2 機目をサブ拠点 0 へ")); }
	else if (TestStep == 3 && T >= 40.f) { Mark(TEXT("（サブ拠点の無い盤面 = 飛ばす）")); }
	else if (TestStep == 4 && T >= 60.f)
	{
		Mark(TEXT("B の機体を倒し、A の 3 機をコアの内部へ"));
		Kill(B[0], A[1], TEXT("台本"));   // 🔴 段 3 の締め（p38）の後、ここは 0 になっていた = 倒す側 A[1] が自陣の拠点の区画に居る（規則の台本を取り直していなかった）
		PutCore(A[0], 6.f, 0.f); PutCore(A[1], 0.f, 6.f); PutCore(A[2], 0.f, -6.f);
	}
	else if (TestStep == 5 && T >= 80.f) { Mark(TEXT("台本の終わり")); }
}

void UXGearCCRules::Tick(float Dt)
{
	if (!bOn || !GS) { return; }
	if (GS->Phase == EXGearCCPhase::Ended) { return; }
	if (GS->Phase == EXGearCCPhase::PreMatch)
	{
		AdoptLateJoiners();
		DealPre();   // 🔴 RI1 段 5c A（DESIGN_ri1.md §16.21）: 秒読みの間から口の写しと初めの枠を配る。口 0 = 何も書かない。規則の控え RRi・R5t・RTune は触らない = 出撃の後の順は前と同じ
		if (Now() >= PreEndTime) { StartPlaying(); }
		return;
	}
	AdoptLateJoiners();
	TickTest();
	if ((RRi & 16) != 0) { TickRedeem(Dt); }   // 🔴 RI1 段 4: ストア（復帰の処理の前 = DESIGN_ri1.md §16.17 E）。口 16 が切 = 呼ばない
	else if (bRdmWasOn) { bRdmWasOn = false; RdmOff(); }   // 口 16 が試合の途中で切られた = 持ち主の欄だけ 1 度 0 に
	TickRespawn();
	TickBases(Dt);
	TickSkills(Dt);
	TickCombat(Dt);
	RigCapTick(Dt);   // p253r
	#if !UE_BUILD_SHIPPING
	if (GXGearCCRigKillHumanAt > 0.f && MatchT() >= GXGearCCRigKillHumanAt)
	{
		for (FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled() && !P->bDead && P->MaxHP > 0.f) { UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 試しの口: 人の機体 %s を倒す（xgear.CCRigKillHumanAt）"), MatchT(), *P->GetName()); Kill(P, nullptr, TEXT("試しの口")); } } }
	}
	if (GXGearCCRigKillHumanOnce > 0.f && GXGearCCRigKillOnceW.Get() != GetWorld() && MatchT() >= GXGearCCRigKillHumanOnce)
	{
		for (FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled() && !P->bDead && P->MaxHP > 0.f) { GXGearCCRigKillOnceW = GetWorld(); UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 試しの口: 人の機体 %s を 1 回だけ倒す（xgear.CCRigKillHumanOnce）"), MatchT(), *P->GetName()); Kill(P, nullptr, TEXT("試しの口")); } } }
	}
	#endif
	TickCore(Dt);
	TickSubs(Dt);
#if !UE_BUILD_SHIPPING
	AuditDecoyRepSend();   // 🔴 監査 段 6 B-1: 送る直前に毎回り比べる（🔴 監査 段 6 b C-8 = 製品では回さない）
#endif
	TickTabRows();         // 🔴 docs/78 §5k-3: 試合中の得点表
	TickSpotted();         // 🔴 段 6 ③: 地図の見えている敵
	if (PanAllMade > 0) { TickPanelFoe(); }   // 🔴 Rb 2026-12-28 23:27: 敵の加速パネルを踏んだ所の記録（口 0 = 呼ばない）
	AXGearCCPawn* HmT = nullptr;
	if (GXGearCCHitTest > 0.f && !bHitTestDone) { for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled() && !P->bDead) { HmT = P; } } } }
	if (GXGearCCHitTest > 0.f && !bHitTestDone && InPlay() && MatchT() >= GXGearCCHitTest && HmT)   // 人が居てから（形 A = クライアントが入ってから）
	{
		bHitTestDone = true;
		AXGearCCPawn* Hm = HmT;
		AXGearCCPawn* En = nullptr;
		float Bd = 1e18f;
		if (Hm) { for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->Team != Hm->Team && !P->bDead) { const float D2 = FVector::DistSquared(P->GetActorLocation(), Hm->GetActorLocation()); if (D2 < Bd) { Bd = D2; En = P; } } } } }
		if (Hm && En) { Hm->PlaceAt(FVector2D(-30.f, 0.f), 0.f); En->PlaceAt(FVector2D(30.f, 0.f), 180.f); Bd = FMath::Square(6000.f); }
		if (Hm && En && GXGearCCHitTestNear != 0) { SetHitSource(Hm->GetActorLocation() + FVector(300.f, 0.f, 0.f)); }   // 🔴 監査 段 6 c C-1 の台本: 弾のように 3 m 手前が源   // 拠点の安全地帯の外（中央の左右）= 人は +X を向き、敵は前に居る
		const float Dd = (Hm && En) ? ApplyDamage(Hm, GXGearCCHitTestDmg, En, TEXT("台本 被弾の向き")) : 0.f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 被弾の向きの台本: %s ← %s（%.0f m）に %.0f"), MatchT(), Hm ? *Hm->NameTag : TEXT("—"), En ? *En->NameTag : TEXT("—"), FMath::Sqrt(Bd) / 100.f, Dd);
	}
#if !UE_BUILD_SHIPPING
	// 🔴 HUD4f（計器）: 撃破の手柄の台本 = 試合の頭から <秒> に、人の機体がいちばん近い敵を倒す（撃破の知らせが形 A のクライアントに届くかの確かめ・製品では無い）
	// 🔴 HUD4i（計器）: 撃破の印（相手の位置の印）の測り = 台本の 0.3 秒前に、いちばん近い敵を人の機体の前 30 m に置く（画面の内・見通しの内）
	// 🔴 HUD4k（計器）: 秒の数え始め（xgear.CCKillTestFrom 1 = 人の機体が自分の拠点の安全地帯を初めて出た時から）。0 = 試合の頭から = 前の作りと同じ式
	float KtClock = MatchT();
	static TWeakObjectPtr<AXGearCCPawn> KtPlaced;   // 監査 hud4k 軽 5: 0.3 秒前に前 30 m へ置いた機体（Near 2 の HP 1 はこの機体に掛ける）
	if (GXGearCCKillTestFrom != 0)
	{
		static TWeakObjectPtr<UWorld> FromW;
		static float FromT0 = -1.f;
		if (FromW.Get() != GetWorld()) { FromW = GetWorld(); FromT0 = -1.f; }
		if (FromT0 < 0.f && GXGearCCKillTest > 0.f && InPlay())
		{
			for (const FHome& Hh : Homes)
			{
				AXGearCCPawn* P = Hh.P.Get();
				if (P && P->IsPlayerControlled() && !P->bDead && !P->InOwnBaseZone())
				{
					FromT0 = MatchT();
					UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 撃破の手柄の台本（xgear.CCKillTestFrom 1）: %s が拠点の安全地帯を出た = ここから %.1f 秒を数える"), MatchT(), *P->NameTag, GXGearCCKillTest);
					break;
				}
			}
		}
		KtClock = (FromT0 >= 0.f) ? MatchT() - FromT0 : -1.f;
	}
	if (GXGearCCKillTest > 0.f && GXGearCCKillTestNear != 0 && !bKillTestDone && InPlay() && KtClock >= GXGearCCKillTest - 0.3f)
	{
		static TWeakObjectPtr<UWorld> NearW;
		if (NearW.Get() != GetWorld())
		{
			AXGearCCPawn* Hn = nullptr;
			for (const FHome& Hh : Homes) { if (AXGearCCPawn* P = Hh.P.Get()) { if (P->IsPlayerControlled() && !P->bDead) { Hn = P; } } }
			AXGearCCPawn* En = nullptr;
			float Bn = 1e18f;
			if (Hn) { for (const FHome& Hh : Homes) { if (AXGearCCPawn* P = Hh.P.Get()) { if (P->Team != Hn->Team && !P->bDead && !P->IsPlayerControlled()) { const float D2 = FVector::DistSquared(P->GetActorLocation(), Hn->GetActorLocation()); if (D2 < Bn) { Bn = D2; En = P; } } } } }
			if (Hn && En)
			{
				NearW = GetWorld();
				KtPlaced = En;
				const float Yaw = float(Hn->GetActorRotation().Yaw);
				const FVector2D Fw(FMath::Cos(FMath::DegreesToRadians(Yaw)), FMath::Sin(FMath::DegreesToRadians(Yaw)));
				const FVector Dst = Hn->GetActorLocation() + FVector(Fw.X, Fw.Y, 0.f) * 3000.f;
				En->PlaceAt(UXGearCCBoard::WorldToMap(Dst), Hn->MapYawDeg() + 180.f);
				En->SetDrive(0.f, 0.f, true);
				UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 撃破の手柄の台本（xgear.CCKillTestNear 1）: %s を %s の前 30 m に置いた（向き %.0f°）"), MatchT(), *En->NameTag, *Hn->NameTag, Yaw);
			}
		}
	}
	if (GXGearCCKillTest > 0.f && !bKillTestDone && InPlay() && KtClock >= GXGearCCKillTest)
	{
		AXGearCCPawn* Hk = nullptr;
		for (const FHome& Hh : Homes) { if (AXGearCCPawn* P = Hh.P.Get()) { if (P->IsPlayerControlled() && !P->bDead) { Hk = P; } } }
		AXGearCCPawn* Ek = nullptr;
		float Bk = 1e18f;
		if (Hk) { for (const FHome& Hh : Homes) { if (AXGearCCPawn* P = Hh.P.Get()) { if (P->Team != Hk->Team && !P->bDead) { const float D2 = FVector::DistSquared(P->GetActorLocation(), Hk->GetActorLocation()); if (D2 < Bk) { Bk = D2; Ek = P; } } } } }
		if (Hk && Ek)
		{
			bKillTestDone = true;
			if (GXGearCCKillTestNear == 2)
			{
				// 🔴 HUD4k（計器）: 倒さない。いちばん近い敵（0.3 秒前に前 30 m へ置いた物）の HP を 1 にして止める = 倒すのは人の本物の弾（当たり → 規則の撃破 → 当たりの知らせの本物の道）
				// 監査 hud4k 軽 5: 置いた機体そのものに掛ける（「いちばん近い敵」は人も含む = 人の敵が近くに居ると別の機体になりうる）
				if (AXGearCCPawn* Pl = KtPlaced.Get()) { if (!Pl->bDead && Pl->Team != Hk->Team && Pl->GetWorld() == GetWorld()) { Ek = Pl; Bk = FVector::DistSquared(Pl->GetActorLocation(), Hk->GetActorLocation()); } }
				Ek->HP = 1.f;
				Ek->SetDrive(0.f, 0.f, true);
				UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 撃破の手柄の台本（xgear.CCKillTestNear 2）: %s の HP を 1 にした（%s から %.0f m）= 倒すのは人の本物の弾"), MatchT(), *Ek->NameTag, *Hk->NameTag, FMath::Sqrt(Bk) / 100.f);
			}
			else
			{
				Kill(Ek, Hk, TEXT("台本 撃破の手柄"));
				if (GXGearCCKillTestNear != 0) { Hk->ClientHit(Ek, 1.f, Ek->bDead); }   // 🔴 HUD4i（計器）: 本物の撃破と同じに、当たりの知らせ（撃破）を撃った人へ送る = 手元の撃破の印の時計が始まる
				UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 撃破の手柄の台本: %s が %s を倒した（%.0f m・%s の撃破 %d）"), MatchT(), *Hk->NameTag, *Ek->NameTag, FMath::Sqrt(Bk) / 100.f, *Hk->NameTag, int32(Hk->CCStats.Kills));
			}
		}
	}
#endif
	TickClock(Dt);
	LogT += Dt;
	if (LogT >= 10.f && GS->Phase != EXGearCCPhase::Ended)
	{
		LogT = 0.f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 弾（サーバー）: 撃った %lld・敵の機体に当たった %lld・飛んでいる %d"), MatchT(), ShotsFired, ShotsHit, Projs.Num());
		UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 得点 A %.2f・B %.2f ｜ コア = %s%s・進み %.0f%% ｜ サブ拠点 %d・%d"), MatchT(), GS->ScoreA, GS->ScoreB,
		       GS->CoreOwner == 0 ? TEXT("A") : (GS->CoreOwner == 1 ? TEXT("B") : TEXT("中立")), GS->bCoreContested ? TEXT("（争奪）") : TEXT(""), GS->CoreProgress * 100.f,
		       int32(GS->SubOwner0), int32(GS->SubOwner1));
	}
}

// ════ 🔴 docs/78 §5k-3: 試合中の得点表 ════
bool UXGearCCRules::InCoreGeom(const AXGearCCPawn* P) const
{
	const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	if (!B || !P || P->bDead) { return false; }
	if (P->Move && P->Move->bFlying) { return false; }
	if (P->MapXY().Size() > B->ZoneRM) { return false; }
	float ZF = 0.f;
	if (!P->InteriorFloorZM(ZF)) { ZF = 0.f; }
	const float Z = float(P->GetActorLocation().Z) / 100.f;
	return Z >= ZF - 1.f && Z <= ZF + GXGearCCCoreH + 1.5f;
}

static bool SameTabRows(const TArray<FXGearCCFinalRow>& A, const TArray<FXGearCCFinalRow>& B)
{
	if (A.Num() != B.Num()) { return false; }
	for (int32 i = 0; i < A.Num(); ++i)
	{
		const FXGearCCFinalRow& X = A[i];
		const FXGearCCFinalRow& Y = B[i];
		if (X.Name != Y.Name || X.Team != Y.Team || X.Role != Y.Role || X.Stats.Kills != Y.Stats.Kills || X.Stats.Assists != Y.Stats.Assists || X.Stats.Deaths != Y.Stats.Deaths
		    || X.Stats.CaptureSec != Y.Stats.CaptureSec || X.Stats.Damage != Y.Stats.Damage || X.Stats.Healing != Y.Stats.Healing) { return false; }
	}
	return true;
}

void UXGearCCRules::TickTabRows()
{
	if (!GS) { return; }
	TArray<FXGearCCFinalRow> Pub, Ally[2];
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->bIsDecoy || It->MaxHP <= 0.f) { continue; }
		FXGearCCFinalRow R;
		R.Name = It->NameTag;
		R.Team = int8(It->Team);
		R.Role = uint8(It->RoleIdx);
		R.Stats = It->CCStats;
		R.Stats.Damage = FMath::FloorToFloat(R.Stats.Damage);
		Ally[FMath::Clamp(It->Team, 0, 1)].Add(R);
		if (GXGearCCTabAll == 0) { R.Stats.CaptureSec = 0.f; R.Stats.Damage = 0.f; R.Stats.Healing = 0.f; }   // 🔴 敵に配る行 = 撃破・アシスト・被撃破だけ
		Pub.Add(R);
	}
	auto ByName = [](const FXGearCCFinalRow& A, const FXGearCCFinalRow& B) { return (A.Team != B.Team) ? (A.Team < B.Team) : (A.Name < B.Name); };
	Pub.Sort(ByName);
	Ally[0].Sort(ByName);
	Ally[1].Sort(ByName);
	if (!SameTabRows(GS->TabRows, Pub)) { GS->TabRows = Pub; }
	for (int32 t = 0; t < 2; ++t)
	{
		if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { if (!SameTabRows(Ts->AllyTabRows, Ally[t])) { Ts->AllyTabRows = Ally[t]; } }
	}
	{
		// 🔴 監査 段 6 b C-3: 分身が居る間の全員の行の数（分身の行が混ざっていないか = 分身が出る前の 1 行では空振り）
		int32 NDec = 0;
		for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && !Dw->bDead) { ++NDec; } }
		if (NDec > 0) { TabRowsDecMin = (TabRowsDecMin < 0) ? Pub.Num() : FMath::Min(TabRowsDecMin, Pub.Num()); TabRowsDecMax = FMath::Max(TabRowsDecMax, Pub.Num()); TabDecMax = FMath::Max(TabDecMax, NDec); }
	}
	if (!bTabLogged && Pub.Num() > 0)
	{
		bTabLogged = true;
		UE_LOG(LogTemp, Warning, TEXT("[CC-TAB] 得点表 = 全員の行 %d（人ごと・分身の行なし）・敵に配る欄 = %s ｜ 味方だけの行 A %d / B %d（全部の欄）"),
		       Pub.Num(), GXGearCCTabAll == 0 ? TEXT("撃破・アシスト・被撃破") : TEXT("全部（xgear.CCTabAll 1 = 陰性対照）"), Ally[0].Num(), Ally[1].Num());
	}
#if !UE_BUILD_SHIPPING
	// 計器: 敵の手元に届く行（Pub）だけで分身を見分けようとする者（🔴 監査 段 6 b C-8 = 製品では回さない）
	for (const FXGearCCFinalRow& R : Pub)
	{
		const FString Key = FString::Printf(TEXT("%d:%s"), int32(R.Team), *R.Name);
		float& Prev = TabPrevCap.FindOrAdd(Key);
		const bool bUp = R.Stats.CaptureSec > Prev + 0.5f;
		Prev = R.Stats.CaptureSec;
		int32 NSame = 0, NIn = 0;
		const AXGearCCPawn* In = nullptr;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
		{
			if (It->bDead || It->Team != R.Team || It->NameTag != R.Name) { continue; }
			++NSame;
			if (InCoreGeom(*It)) { ++NIn; In = *It; }
		}
		if (NSame < 2) { continue; }   // 分身が居ない
		++TabMulti;
		if (NIn == 0) { ++TabIn0; continue; }
		if (NIn >= 2) { ++TabIn2; continue; }   // 内部がちょうど 1 でない = 機会でない
		++TabOpp;
		if (bUp) { ++TabHit; if (In && !In->bIsDecoy) { ++TabHitReal; } }
	}
#endif
}

void UXGearCCRules::LogDecoyTab(const TCHAR* Why)
{
	UE_LOG(LogTemp, Warning, TEXT("[CC-DECOY-TAB] %s: 敵に見える得点表で分身を見分けた回数 %d（本物を当てた %d）・機会（名札の同じ機体が 2 以上でコアの内部がちょうど 1）%d 回り（名札の同じ機体が 2 以上 %d 回り = 内部 0 が %d・2 以上が %d）｜ 分身が居る間の全員の行 %d〜%d（分身 最大 %d 体）｜ 既定の 0 は構造上の 0（経路が在る事は陰性対照で示す）｜ 敵の行の欄 = %s"),
	       Why, TabHit, TabHitReal, TabOpp, TabMulti, TabIn0, TabIn2, TabRowsDecMin, TabRowsDecMax, TabDecMax, GXGearCCTabAll == 0 ? TEXT("撃破・アシスト・被撃破（xgear.CCTabAll 0）") : TEXT("全部（xgear.CCTabAll 1 = 陰性対照）"));
}

// 🔴 段 6 ②: ロールが変わった（出撃の秒読み・倒れている間）= HP の上限とスキルの状態を新しいロールへ
void UXGearCCRules::OnRoleChanged(AXGearCCPawn* P)
{
	if (!P || P->bIsDecoy) { return; }
	P->MaxHP = RoleHP[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];
	if (!P->bDead) { P->HP = P->MaxHP; }
	if (GXGearCCRoleCarry != 0)
	{
		ResetSkill(P, true);   // 🔴 docs/78 §5l-1（Ric 2026-11-20 = 監査 段 6 b D-3 の推しのとおり）: 乗り換えは再使用と回数を持ち越す（スキルの時刻はロールごとの欄 = 混ざらない）
		P->Sk.Ult = 0.f;       // docs/89 §5【決】乗り換えで奥の手のたまりは 0
	}
	else { ResetSkill(P, false); }   // 陰性対照（xgear.CCRoleCarry 0）= 持ち越さない = 全部明ける
}

// ════ 🔴 段 6 ③: 地図の「見えている敵」= 味方の誰かから 60 m の内で見通しが通る敵・または印の付いた敵（味方だけの器・4 回/秒）════
void UXGearCCRules::TickSpotted()
{
	SpotT += GetWorld()->GetDeltaSeconds();
	if (SpotT < 0.25f) { return; }
	SpotT = 0.f;
	constexpr float SpotRangeCm = 6000.f;
	int32 NSeen[2] = { 0, 0 };
	for (int32 t = 0; t < 2; ++t)
	{
		AXGearCCTeamState* Ts = TeamSt[t].Get();
		if (!Ts) { continue; }
		TArray<TObjectPtr<AXGearCCPawn>> Cur;
		for (TActorIterator<AXGearCCPawn> E(GetWorld()); E; ++E)
		{
			if (E->Team == t || E->bDead || E->MaxHP <= 0.f) { continue; }
			bool bSeen = Ts->IsMarked(*E, Now());
			const float SpotR = E->IsCloaked() ? XGearCCCfg::AltP(TEXT("CloakRevealM"), Alt::CloakRevealM) * 100.f : SpotRangeCm;   // 🔴 §5t: 透明の敵は印か、ぶつかる距離だけ
			for (TActorIterator<AXGearCCPawn> A(GetWorld()); A && !bSeen; ++A)
			{
				if (A->Team != t || A->bDead || A->bIsDecoy || A->MaxHP <= 0.f) { continue; }
				const FVector Pa = A->GetActorLocation() + FVector(0.f, 0.f, 80.f), Pe = E->GetActorLocation() + FVector(0.f, 0.f, 80.f);
				if (FVector::DistSquared(Pa, Pe) > FMath::Square(SpotR)) { continue; }
				FHitResult Hr;
				FCollisionQueryParams Q(SCENE_QUERY_STAT(CCSpot), false);
				Q.AddIgnoredActor(*A);
				Q.AddIgnoredActor(*E);
				bSeen = !GetWorld()->LineTraceSingleByChannel(Hr, Pa, Pe, ECC_Visibility, Q);
			}
			if (!bSeen && (RRi & 32) != 0) { bSeen = RdmSensorSees(t, *E); }   // 🔴 RI1 段 5a: 監視センサーの範囲の内（見通しは見ない・透明は映さない）= 別の関数（在る式に触らない）
			if (bSeen) { Cur.Add(*E); }
		}
		NSeen[t] = Cur.Num();
		if (Cur != Ts->Spotted) { Ts->Spotted = Cur; }
	}
	if (++SpotLogged % 40 == 1) { UE_LOG(LogTemp, Warning, TEXT("[CC-SPOT] t=%.2f 見えている敵（味方だけの器）A %d・B %d"), MatchT(), NSeen[0], NSeen[1]); }
}

// ════ 🔴 段 5: bot の目と回す役が読む口（読むだけ）════
// 試しの口 xgear.CCRigKill2 <秒>: 人の機体が同じ刻みに近い敵 2 機を倒す（規則の Kill を直に呼び、当たった知らせを主射撃と同じ順に送る = 人の機体は自陣の安全地帯に居て ApplyDamage は通らない）→ 段を続ける（監査 tune4_a 直-2・直-3 の再現・tune4_b 判-5 の証人）
FORCENOINLINE void UXGearCCRules::RigKill2Tick()
{
	// 段 0 = <秒> に人の機体が同じ刻みに 2 機 / 1 = +1.5 秒に人の機体が 1 機 / 2 = +3.0 秒に敵が人の機体を倒す / 3 = +4.0 秒に味方の bot が 1 機（人の機体は倒れている）
	//    / 4 = +9.5 秒（敵が 2 機・人の機体が復帰してから）に 人の機体 → 味方の bot の順で同じ刻みに 1 機ずつ（器には味方名義の 1 つだけが載る = 番号の跳び 2）
	const float Sec = XGearCCCfg::RigKill2Sec();
	if (Sec <= 0.f) { return; }
	const float T = MatchT();
	if (RigLateAt >= 0.f && T >= RigLateAt)
	{
		// xgear.CCRigKill2Lag: 後から送る撃破の知らせ / 後からの撃破
		RigLateAt = -1.f;
		AXGearCCPawn* Tg = RigLateTgt.Get(); AXGearCCPawn* Bh = RigLateBy.Get();
		if (Tg && Bh)
		{
			if (bRigLateIsKill) { if (!Tg->bDead) { Kill(Tg, Bh, TEXT("リグ")); } }
			else { Bh->ClientHit(Tg, 1.f, true); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RIG] t=%.2f xgear.CCRigKill2Lag: %s（%s → %s・倒れている %d）"), T, bRigLateIsKill ? TEXT("後からの撃破") : TEXT("後から送った撃破の知らせ"), *Bh->GetName(), *Tg->GetName(), Tg->bDead ? 1 : 0);
		}
	}
	if (RigKill2Step >= 5) { return; }
	static float T1 = 0.f;
	static const float Off[5] = { 0.f, 1.5f, 3.0f, 4.0f, 9.5f };
	if (T < ((RigKill2Step == 0) ? Sec : T1 + Off[RigKill2Step])) { return; }
	AXGearCCPawn* H = nullptr;
	for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled()) { H = P; break; } } }
	if (!H) { return; }
	const int32 Want = (RigKill2Step == 0 || RigKill2Step == 4) ? 2 : 1;
	TArray<AXGearCCPawn*> Fo;
	AXGearCCPawn* Al = nullptr;
	for (const FHome& Hm : Homes)
	{
		AXGearCCPawn* P = Hm.P.Get();
		if (!P || P->bDead || P->bIsDecoy || P->MaxHP <= 0.f) { continue; }
		if (P->Team != H->Team) { Fo.Add(P); } else if (P != H && !Al) { Al = P; }
	}
	if (Fo.Num() < Want || (RigKill2Step >= 3 && !Al) || (RigKill2Step == 4 && H->bDead)) { return; }   // 生きている相手がそろうまで待つ
	const int32 Step = RigKill2Step++;
	if (Step == 0) { T1 = T; }
	const FVector Hp = H->GetActorLocation();
	Fo.Sort([&](const AXGearCCPawn& A, const AXGearCCPawn& B) { return FVector::DistSquared(A.GetActorLocation(), Hp) < FVector::DistSquared(B.GetActorLocation(), Hp); });
	if (Step == 2)
	{
		if (!H->bDead) { Kill(H, Fo[0], TEXT("リグ")); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-RIG] t=%.2f xgear.CCRigKill2 段 2: 敵 %s が人の機体 %s を倒した（倒れている %d）"), T, *Fo[0]->GetName(), *H->GetName(), H->bDead ? 1 : 0);
		return;
	}
	AXGearCCPawn* By = (Step == 3) ? Al : H;
	int32 Done = 0;
	for (int32 i = 0; i < Want && i < Fo.Num(); ++i)
	{
		if (Step == 4) { By = (i == 0) ? H : Al; }   // 人の機体 → 味方の bot の順
		const float Lag = (Step == 1) ? XGearCCCfg::RigKill2LagSec() : 0.f;
		if (Lag > 0.f) { Kill(Fo[i], By, TEXT("リグ")); RigLateAt = T + Lag; bRigLateIsKill = false; RigLateTgt = Fo[i]; RigLateBy = By; }            // 撃破の知らせを後に（チームの知らせが先に届く）
		else if (Lag < 0.f) { By->ClientHit(Fo[i], 1.f, true); RigLateAt = T - Lag; bRigLateIsKill = true; RigLateTgt = Fo[i]; RigLateBy = By; ++Done; continue; }   // 撃破の知らせを先に（撃破 = チームの知らせは後）
		else { Kill(Fo[i], By, TEXT("リグ")); By->ClientHit(Fo[i], 1.f, Fo[i]->bDead); }
		if (Fo[i]->bDead) { ++Done; }
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-RIG] t=%.2f xgear.CCRigKill2 段 %d: %s %s（チーム %d）が同じ刻みに倒した %d 機（狙った %d・生きていた敵 %d・人の機体は倒れている %d）"), T, Step, (Step == 4) ? TEXT("人の機体 → 味方の bot") : ((Step == 3) ? TEXT("味方の bot") : TEXT("人の機体")), *By->GetName(), By->Team, Done, Want, Fo.Num(), H->bDead ? 1 : 0);
}

// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破を数えて、味方だけに配る器へ知らせを書く（敵のチームには届かない）
FORCENOINLINE void UXGearCCRules::TeamKillCall(AXGearCCPawn* From)
{
	if (!From || From->Team < 0 || From->Team > 1) { return; }
	const int32 T = From->Team;
	const float Tn = Now();
	const int32 N = (TeamKillN[T] > 0 && Tn - TeamKillLastT[T] <= XGearCCCfg::KillChainSec()) ? TeamKillN[T] + 1 : 1;
	TeamKillN[T] = N; TeamKillLastT[T] = Tn;
	++TeamKillHist[T][FMath::Min(N, 4) - 1];
	TeamKillMaxN[T] = FMath::Max(TeamKillMaxN[T], N);
	AXGearCCTeamState* Ts = TeamSt[T].Get();
	if (Ts) { Ts->ServerKillCallOn(XGearCCCfg::VoKillTeam() != 0); }   // 印 = 器ができた時（BeginPlay）と撃破のたび（TickSkills の毎刻みには足さない）
	if (XGearCCCfg::VoKillTeam() == 0) { return; }   // 前の形 = 知らせを配らない（手元が本人の数で鳴らす）
	if (Ts) { Ts->ServerKillCall(From, N); }
}

AXGearCCTeamState* UXGearCCRules::TeamStateOf(int32 Team) const { return (Team >= 0 && Team < 2) ? TeamSt[Team].Get() : nullptr; }
AXGearCCPawn* UXGearCCRules::HomePawn(int32 i) const { return Homes.IsValidIndex(i) ? Homes[i].P.Get() : nullptr; }
float UXGearCCRules::RespawnInOf(const AXGearCCPawn* P) const
{
	for (const FHome& H : Homes) { if (H.P.Get() == P) { return (H.RespawnAt >= 0.f) ? FMath::Max(0.f, H.RespawnAt - Now()) : -1.f; } }
	return -1.f;
}
bool UXGearCCRules::HomeOf(const AXGearCCPawn* P, FVector2D& OutXY, float& OutYaw) const
{
	for (const FHome& H : Homes) { if (H.P.Get() == P) { OutXY = H.XY; OutYaw = H.Yaw; return true; } }
	return false;
}
bool UXGearCCRules::LastScanOf(int32 Team, FVector2D& OutXY, float& OutAgo) const
{
	if (Team < 0 || Team > 1 || ScanAt[Team] < -900.f) { return false; }
	OutXY = ScanXY[Team];
	OutAgo = Now() - ScanAt[Team];
	return true;
}
