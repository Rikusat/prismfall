// XGearCCTestRi — RI1 段 2 の台本 70〜73（作りの説明 = XGearCCTestRi.h の頭）。測るだけ = 規則と運動の式は読むだけ（入力・置き場・HP の減り〔ApplyDamage の口〕・奥の手・封印だけを台本が書く）
#include "XGearCCTestRi.h"
#include "XGearCCBoard.h"
#include "XGearCCCfg.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCNet.h"
#include "XGearCCPawn.h"
#include "XGearCCRules.h"
#include "XGearCCStake.h"
#include "XGearCCTeamState.h"
#include "XGearCCTuning.h"
#include "XGearCCWall.h"
#include "Components/BoxComponent.h"   // 段 5a: 台本 81 が壁の節の箱を DamageNode へ渡す
#include "CollisionQueryParams.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"

using namespace XGearCC;

#if UE_BUILD_SHIPPING

bool XGearCCTestRi::DecoyNoCopy() { return false; }
bool XGearCCTestRi::OwnExclOff() { return false; }
bool UXGearCCRules::TickTestRi() { return false; }
void XGearCCTestRi::TickOwner(AXGearCCPawn*) {}
void XGearCCTestRi::NoteOwnShot(AXGearCCPawn*) {}

#else

static int32 GXGearCCRiDecoyNoCopy = 0;
static FAutoConsoleVariableRef CVarXGearCCRiDecoyNoCopy(TEXT("xgear.CCRiDecoyNoCopy"), GXGearCCRiDecoyNoCopy,
	TEXT("CC RI1 段 2 の台本 73 の陰性対照（サーバー）: 1 = 分身を出す時、杭の減速の残りと回復の弾の 5 欄を本物から写さない。既定 0 = 写す"), ECVF_Cheat);
bool XGearCCTestRi::DecoyNoCopy() { return GXGearCCRiDecoyNoCopy != 0; }
static int32 GXGearCCRiOwnExclOff = 0;
static FAutoConsoleVariableRef CVarXGearCCRiOwnExclOff(TEXT("xgear.CCRiOwnExclOff"), GXGearCCRiOwnExclOff,
	TEXT("CC RI1 段 2 の台本 74 の役 1 の陰性対照（サーバーの命令にだけ置く）: 1 = スローフィールドの本人の除外を切る = 持ち主が自分の杭で遅くなる（手元は除外したまま = 札 256 の戻しが出るはず）。既定 0"), ECVF_Cheat);
bool XGearCCTestRi::OwnExclOff() { return GXGearCCRiOwnExclOff != 0; }

static int32 GXGearCCRiFieldC0 = 0;
static FAutoConsoleVariableRef CVarXGearCCRiFieldC0(TEXT("xgear.CCRiFieldC0"), GXGearCCRiFieldC0,
	TEXT("CC RI1 段 2b の台本 76: 始める回（0 = 場なし 3 回 → 場あり 3 回 = 既定 / 3 = 場ありの 3 回だけ）"), ECVF_Cheat);
static float GXGearCCRi74Late = 0.f;
static FAutoConsoleVariableRef CVarXGearCCRi74Late(TEXT("xgear.CCRi74Late"), GXGearCCRi74Late,
	TEXT("CC RI1 段 2b の台本 74（サーバーの命令にだけ置く）: 敵のディフェンダー E の F を N 秒遅らせる = 人の機体が走り込んだ所で突き出しの 150 を当てる回（74p = 2.7）。既定 0 = 人は突き出しの後に着く"), ECVF_Cheat);
static float GXGearCCRiFieldT0 = 8.f;
static FAutoConsoleVariableRef CVarXGearCCRiFieldT0(TEXT("xgear.CCRiFieldT0"), GXGearCCRiFieldT0,
	TEXT("CC RI1 段 2b の台本 76（場の外と中の速さ）: 1 回目を始める試合の秒（形 A = クライアントが入った後 = 28）。1 回 13 秒 × 6 回（場なし W・W+Space・無操作 → 場あり 同じ 3 つ）。キー = xgear.CCProtoKeysAt の m秒"), ECVF_Cheat);
// ---- 形 A の 3 行（§14.14）の手元の行 [CC-RICLI]（xgear.CCRiCliLog 1 の間だけ・手元の自機だけ・測るだけ）----
static int32 GXGearCCRiCliLog = 0;
static FAutoConsoleVariableRef CVarXGearCCRiCliLog(TEXT("xgear.CCRiCliLog"), GXGearCCRiCliLog,
	TEXT("CC RI1 段 2（開発の版だけ）: 1 = 手元の自機の行 [CC-RICLI]（Q を押した / ロックの相手が届いた / オーバードライブの知らせが届いた / 窓の中の見せ弾の数 / 杭の減速の出入り）= 形 A の 3 行。既定 0"), ECVF_Cheat);
namespace
{
	struct FRiCli
	{
		TWeakObjectPtr<UWorld> W;
		bool bPrevQ = false; float QDownTl = -1.f;
		TWeakObjectPtr<AXGearCCPawn> PrevLock; bool bLockInit = false; int32 NLock = 0;
		float OdSeen = 0.f, OdArriveTl = -1.f; bool bOdOpen = false; int32 NOd = 0;
		TArray<float> ShotTl;   // 手元の見せ弾を出した刻みの時刻（Now + 先行分 = サーバーがその入力を使う時刻）
		bool bPrevSlow = false; int32 NSlowOn = 0; double SlowSec = 0.0, PrevTl = -1.0;
	};
	FRiCli GRiCli;
}

void XGearCCTestRi::NoteOwnShot(AXGearCCPawn* Me)
{
	if (GXGearCCRiCliLog == 0 || !Me) { return; }
	if (const AXGearCCGameState* G = AXGearCCGameState::Get(Me->GetWorld())) { GRiCli.ShotTl.Add(G->Now() + Me->NetLeadSec()); }
}

void XGearCCTestRi::TickOwner(AXGearCCPawn* Me)
{
	if (GXGearCCRiCliLog == 0 || !Me || !Me->Move) { return; }
	UWorld* Wd = Me->GetWorld();
	const AXGearCCGameState* G = AXGearCCGameState::Get(Wd);
	if (!Wd || !G) { return; }
	if (GRiCli.W.Get() != Wd) { GRiCli = FRiCli(); GRiCli.W = Wd; }   // 世界が替わった = 初めから
	const float Te = G->Elapsed();
	const float Tl = G->Now() + Me->NetLeadSec();   // 刻みの時刻 = サーバーがこの入力を使う時刻（手元のオーバードライブの比べと同じ時計 = Pawn.cpp の見せ弾）
	// ① Q（手元の入力の欄 = 押した・離した）
	const bool bQ = Me->Move->bSkillQ;
	if (bQ && !GRiCli.bPrevQ) { GRiCli.QDownTl = Tl; UE_LOG(LogTemp, Warning, TEXT("[CC-RICLI] 試合 %.3f Q を押した（刻みの時刻 %.3f・役 %d）"), Te, Tl, Me->RoleIdx); }
	if (!bQ && GRiCli.bPrevQ) { UE_LOG(LogTemp, Warning, TEXT("[CC-RICLI] 試合 %.3f Q を離した（押していた %.3f 秒）"), Te, GRiCli.QDownTl >= 0.f ? Tl - GRiCli.QDownTl : -1.f); }
	GRiCli.bPrevQ = bQ;
	// ② ロックの相手（持ち主だけに届く NetSkill.QLock = ロックの印が読む欄）
	AXGearCCPawn* L = Me->NetSkill.QLock.Get();
	if (!GRiCli.bLockInit || L != GRiCli.PrevLock.Get())
	{
		if (GRiCli.bLockInit)
		{
			++GRiCli.NLock;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RICLI] 試合 %.3f ロックの相手が届いた %d 回目: %s → %s ｜ Q を押してから %.3f 秒（刻みの時刻の差・押している %d）"),
			       Te, GRiCli.NLock, GRiCli.PrevLock.IsValid() ? *GRiCli.PrevLock->GetName() : TEXT("無し"), L ? *L->GetName() : TEXT("無し"),
			       (bQ && GRiCli.QDownTl >= 0.f) ? Tl - GRiCli.QDownTl : -1.f, bQ ? 1 : 0);
		}
		GRiCli.bLockInit = true; GRiCli.PrevLock = L;
	}
	// ③ オーバードライブ（持ち主だけに届く NetSkill.OdUntil）と、窓の中の手元の見せ弾の数（サーバーの弾は台本 74 の [CC-RITEST]）
	const float Od = Me->NetSkill.OdUntil;
	if (Od > GRiCli.OdSeen + 0.01f)
	{
		GRiCli.OdSeen = Od; GRiCli.OdArriveTl = Tl; GRiCli.bOdOpen = true; ++GRiCli.NOd;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RICLI] 試合 %.3f オーバードライブの知らせ %d 回目が届いた: 始め %.3f・終わり %.3f・過熱の終わり %.3f ｜ 届いたのは始めの %.3f 秒後（刻みの時刻）"),
		       Te, GRiCli.NOd, Od - Ri::OdSec, Od, Me->NetSkill.HeatUntil, Tl - (Od - Ri::OdSec));
	}
	if (GRiCli.bOdOpen && Tl >= GRiCli.OdSeen + Ri::HeatSec + 0.5f)
	{
		GRiCli.bOdOpen = false;
		const float S0 = GRiCli.OdSeen - Ri::OdSec, S1 = GRiCli.OdSeen, S2 = GRiCli.OdSeen + Ri::HeatSec;
		int32 NPre = 0, NOdW = 0, NHeat = 0, NLate = 0;
		for (const float S : GRiCli.ShotTl)
		{
			if (S >= S0 - 2.f && S < S0) { ++NPre; }
			else if (S >= S0 && S < S1) { ++NOdW; if (S < GRiCli.OdArriveTl) { ++NLate; } }
			else if (S >= S1 && S < S2) { ++NHeat; }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-RICLI] 試合 %.3f オーバードライブ %d 回目の手元の見せ弾: 前の 2 秒 %d ｜ 効き目の 4 秒 %d（うち知らせが届く前 %d）｜ 過熱の 1.5 秒 %d"),
		       Te, GRiCli.NOd, NPre, NOdW, NLate, NHeat);
	}
	GRiCli.ShotTl.RemoveAll([Tl](float S) { return S < Tl - 30.f; });
	// ④ 杭の減速（手元の予測 = 運動の状態）の出入り
	const bool bSlow = Me->Move->StakeSlowNow();
	if (GRiCli.PrevTl >= 0.0 && GRiCli.bPrevSlow) { GRiCli.SlowSec += double(Tl) - GRiCli.PrevTl; }
	if (bSlow && !GRiCli.bPrevSlow) { ++GRiCli.NSlowOn; UE_LOG(LogTemp, Warning, TEXT("[CC-RICLI] 試合 %.3f 杭の減速が始まった（手元の予測・%d 回目）"), Te, GRiCli.NSlowOn); }
	if (!bSlow && GRiCli.bPrevSlow) { UE_LOG(LogTemp, Warning, TEXT("[CC-RICLI] 試合 %.3f 杭の減速が切れた（手元の予測・遅かった計 %.2f 秒）"), Te, GRiCli.SlowSec); }
	GRiCli.bPrevSlow = bSlow; GRiCli.PrevTl = double(Tl);
}

namespace
{
	// 機体ごとの控え（台本 72・73）
	struct FRiMon
	{
		TWeakObjectPtr<AXGearCCPawn> P;
		FString Who;
		float Hp0 = -1.f;              // 台本が置いた時の HP（-1 = まだ数えない）
		float HpMin = 1.0e9f;          // 数えている間のいちばん低い HP（サポートは自己修復で戻る = 終わりの HP で減りを数えない）
		double TouchSec = 0.0;         // フレームの時刻で杭に触れていた秒（規則のダメージと同じ関数・同じ時刻）
		double SlowSec = 0.0;          // 運動が遅かった秒（StakeSlowNow）
		float MinK = 1.f;              // 杭の倍率のいちばん小さい値（StakeKStep）
		int32 StepNotFrame = 0, FrameNotStep = 0, Both = 0;   // 刻みの「触れた」とフレームの「触れた」の食い違い（§14.14 問い 3 ⑥）
		int32 LastTouchClk = 0, LastSlowClk = 0;              // 最後に刻みが触れたフレームの刻みの時計・その時の StakeSlowClk
		float LastTouchNow = -1.f;     // その時のサーバーの時刻
		float SlowEndNow = -1.f;       // 遅さが切れたサーバーの時刻
		int32 SlowEndClk = 0;
		bool bPrevSlow = false;
		bool bEverTouch = false;
		float FirstTouchNow = -1.f;
		float VFree = 0.f, VSlowMin = 1.0e9f, VSlowLast = 0.f, VAfter = -1.f;   // 速さ m/s（走る機体）
	};

	struct FRiState
	{
		TWeakObjectPtr<UWorld> W;
		int32 Mode = 0;
		int32 Step = 0;
		bool bFail = false;
		FVector C = FVector::ZeroVector;   // 測る場所（世界・床）
		float Yaw = 0.f;                   // 測る向き（世界のヨー）
		float NextLogT = -1.f;
		double PrevNow = -1.0, PrevPrevNow = -1.0;
		TArray<FRiMon> M;
		// 70
		int64 Shots0 = 0; bool bFirePrev = false;
		int64 NShot[3] = { 0, 0, 0 }; double PhSec[3] = { 0.0, 0.0, 0.0 };   // 0 ふつう / 1 オーバードライブ / 2 過熱（撃っていたフレームだけ）
		int64 NShotOd[2] = { 0, 0 }, NShotHeat[2] = { 0, 0 }; double SecOd[2] = { 0.0, 0.0 }, SecHeat[2] = { 0.0, 0.0 };
		float LastOdUntil = 0.f; int32 NOd = 0; float OdStart[2] = { -1.f, -1.f };
		int32 Rej0 = 0, RejSeal = -1, RejCd = -1;
		// 71
		float Base1 = -1.f, Base2 = -1.f;   // 1 回目・2 回目を撃ったサーバーの時刻（撃たなかった = 決めた時刻で続ける）
		float FireT[3] = { -1.f, -1.f, -1.f }, DurS[3] = { 0.f, 0.f, 0.f }, DistM[3] = { 0.f, 0.f, 0.f }, ArriveT[3] = { -1.f, -1.f, -1.f }, Healed[3] = { 0.f, 0.f, 0.f };
		uint8 Seq0 = 0, HitSeq0 = 0; int32 NFire = 0, NHit = 0;
		float HpPrev = 0.f;
		int32 LockA1 = 0, LockFrames = 0, TapFrames = 0;
		bool bLosDone = false, bWallBlocks = false; FString WallHit;
		bool bDmg2 = false, bTapDown = false, bTapDone = false, bInjDone = false, bInjLogged = false; float InjT = -1.f, InjReady0 = 0.f; uint8 InjSeq0 = 0; bool bInjFired = false, bInjCd = false;
		bool bKillDone = false; float ReadyAtKill = -1.f;
		int32 Rej0Heal = 0, NoLock0 = 0, Lost0 = 0;
		TWeakObjectPtr<AXGearCCWall> Wall;
		// 72・73
		bool bHaveField = false; FXGearCCField Fd; float Ts = -1.f; FVector PredPos = FVector::ZeroVector; float PredYaw = 0.f;
		float LineBack = 0.f, LineFwd = 0.f, RunY = 0.f; bool bRun = false;
		float BaseUlt = -1.f; int32 BaseRej = -1, BaseFields = -1; bool bBaseIn = false;
		bool bGoneChecked = false; bool bGoneOk = false;
		// 78（RI1 段 3・エナジーシールド）
		float ShT0 = 0.f, ShHp0 = 0.f, ShHold0 = 0.f; int32 ShOk = 0, ShNg = 0; uint8 ShBrk0 = 0;
		// 80
		int32 RdBase = 0, RdSec0 = 0, RdSpent = 0, RdI[10] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 }; float RdT[12] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f }, RdW0 = 0.f;
		int32 MkLag = 0, MkSeen = 0, MkSeenOff = 0, MkLagOff = 0, MkSkip = 0; float MkT0 = 0.f, MkEnd = 0.f;   // 79（RI1 段 4 の頭）: 印のシールドが本当の量と違った刻み・比べた刻み
		int32 SelfTouchFrames = 0, SelfSlowFrames = 0;
		// 73
		TArray<TWeakObjectPtr<AXGearCCPawn>> Dec; float DecT = -1.f;
		int32 DecFrames = 0, DecSlowDiff[2] = { 0, 0 }, DecBitDiff[2] = { 0, 0 };
		float SlowEndJ = -1.f, SlowEndD[2] = { -1.f, -1.f }; bool bPrevSlowJ = false, bPrevSlowD[2] = { false, false };
		int32 LeftJ0 = 0, LeftD0[2] = { 0, 0 }; float LeftSecJ0 = 0.f;
		// 74
		TWeakObjectPtr<AXGearCCPawn> H, E, A; float T0 = -1.f; bool bAPlaced = false; float HpA0 = -1.f;
		TWeakObjectPtr<AXGearCCPawn> PrevLock74; bool bLock74Init = false; int32 NLock74 = 0, Fired0 = 0, Hits0 = 0, NoLock0_74 = 0, NFired74 = 0, NHits74 = 0;
		float LastOd74 = 0.f, Od74S = -1.f, Od74E = -1.f, Heat74E = -1.f; bool bOd74Open = false; int32 NOd74 = 0; int64 N74[3] = { 0, 0, 0 };   // 0 前の 2 秒 / 1 効き目 / 2 過熱
		double Touch74 = 0.0, Slow74 = 0.0; bool bPrevSlow74 = false; int32 SlowOn74 = 0;
		double InCircle74 = 0.0;   // 🔴 実装の監査 2 巡目 破-1: H が場の円（中心 = 場 / 無ければ測る所・半径 14 m）の内に居た秒（区画の種類に依らない = 陰性対照の経路の証人）
		// 74 の役 4（ジャマーの分身・73 の欄も使う）
		bool bJam74Done = false; bool bPrevBitJ = false, bPrevBitD[2] = { false, false }; float BitEndJ = -1.f, BitEndD[2] = { -1.f, -1.f };
		int32 ClkD0[2] = { 0, 0 }, ClkDiffMax[2] = { 0, 0 }, Reanch0D[2] = { 0, 0 }; int64 TouchD0[2] = { 0, 0 };
		// 75（確認部屋）
		FVector Start75 = FVector::ZeroVector; float Next75 = 0.f, AFull75 = -1.f; int32 N75 = 0; bool bPlace75 = false; float Lane75 = 0.f; int32 Drift75 = 0;
		// 76（場の外と中の速さ）
		int32 Cyc76 = -1; bool bCast76 = false;
		int32 WhereBad = -1;   // 72（段 2b）: 「床の上に居るか」の表の外れた行
		// 77（飛んでいる機体）
		double Air77 = 0.0; float HpAir77 = 0.f, HMin77 = 1.0e9f, HMax77 = 0.f, LandT77 = -1.f; int32 SlowAir77 = 0;
		// 82（Rb 2026-12-28 23:27・敵も踏める加速パネル）: 走って踏む 1 本ごとの控え（0 = 味方 / 1 = 敵 / 2 = 敵のジャマー）
		struct FPan82 { int32 En0 = 0, Fe0 = 0; float T0 = -1.f, TIn = -1.f, TOut = -1.f, VPrev = 0.f, VIn = 0.f, VPk = 0.f, KickDeg = -1.f, VRef = 0.f; bool bFlag = false; };
		FPan82 P82[3]; FVector Home82[5]; float HomeYaw82[5] = { 0.f, 0.f, 0.f, 0.f, 0.f };
		float T82 = 0.f, Qt82 = -1.f, DPan82 = 0.f, DExt82 = 0.f, DVf82 = -1.f, DEnv82 = 0.f, VBorn82 = 0.f; int32 Cap82[3] = { 0, 0, 0 }; float Adv82[3] = { 0.f, 0.f, 0.f }; FVector P082[3]; FVector2D N82 = FVector2D(1.f, 0.f); bool bAdv82 = false; int32 Fr82 = 0, FlagBad82 = 0, On82[2] = { 0, 0 }; float PanTAt82[2] = { 0.f, 0.f };
	};
	FRiState GRi;

	FVector RiTFieldLocalToWorld(const FVector& Pos, float YawDeg, float Rm, float Lx, float Ly)
	{
		const float Sc = Rm / Ri::SlowRM;
		const float Yr = FMath::DegreesToRadians(YawDeg);
		const float Cy = FMath::Cos(Yr), Sy = FMath::Sin(Yr);
		return FVector(Pos.X + (Cy * Lx - Sy * Ly) * Sc, Pos.Y + (Sy * Lx + Cy * Ly) * Sc, Pos.Z);
	}
	float RiTFieldLocalX(const FVector& Pos, float YawDeg, float Rm, const FVector& Wp)
	{
		const float Yr = FMath::DegreesToRadians(YawDeg);
		return (FMath::Cos(Yr) * float(Wp.X - Pos.X) + FMath::Sin(Yr) * float(Wp.Y - Pos.Y)) * Ri::SlowRM / FMath::Max(Rm, 0.1f);
	}
	XGearCCStake::FField RiTStakeField(const FXGearCCField& Fd)   // 波括弧の初期化 = 写しへの代入を網の監査の N-1（区画の終わる時刻）と取り違えさせない（XGearCCMovement.cpp のループと同じ）
	{
		return XGearCCStake::FField{ FVector(Fd.Pos), Fd.R, Fd.StartTime, Fd.EndTime };
	}
	bool RiTOnField(const FXGearCCField& Fd, const AXGearCCPawn* P, float Tn)   // このフレームの時刻で場の床の上に居るか（規則と同じ関数）
	{
		return P && P->Move && XGearCCStake::OnField(RiTStakeField(Fd), P->GetActorLocation(), P->Move->HalfHeightCm, P->Move->bFlying || P->Move->bDropping, Tn);
	}
	// 🔴 段 2b: 「場の床の上に居るか」の表（作り物の位置・時刻・高さ）= 縁・時刻・宙・上の階の陰性対照をまとめて見る。返り = 外れた行の数
	int32 RiTWhereTable(FString& Out)
	{
		using namespace XGearCCStake;
		const XGearCCStake::FField F{ FVector(1000.f, 2000.f, 300.f), 14.f, 100.f, 108.f };   // 名前 FField は UE の物とぶつかる = 書き切る
		struct FRow { const TCHAR* N; float Dx, Dz; bool bAir; float T; EAt Want; };
		const FRow Rows[] = {
			{ TEXT("真ん中"), 0.f, 0.f, false, 103.f, EAt::On }, { TEXT("縁の内 13.9 m"), 1390.f, 0.f, false, 103.f, EAt::On }, { TEXT("縁の外 14.1 m"), 1410.f, 0.f, false, 103.f, EAt::Out },
			{ TEXT("予告の間 1.39 秒"), 0.f, 0.f, false, 101.39f, EAt::Time }, { TEXT("効き始め 1.41 秒"), 0.f, 0.f, false, 101.41f, EAt::On }, { TEXT("終わり"), 0.f, 0.f, false, 108.f, EAt::Time },
			{ TEXT("飛行・降下中"), 0.f, 0.f, true, 103.f, EAt::Air }, { TEXT("床 + 1.9 m"), 0.f, 190.f, false, 103.f, EAt::On }, { TEXT("上の階 + 2.1 m"), 0.f, 210.f, false, 103.f, EAt::Height },
			{ TEXT("床 − 1.4 m"), 0.f, -140.f, false, 103.f, EAt::On }, { TEXT("下の階 − 1.6 m"), 0.f, -160.f, false, 103.f, EAt::Height } };
		int32 Bad = 0;
		for (const FRow& R : Rows)
		{
			const EAt G = Where(F, FVector(1000.f + R.Dx, 2000.f, 300.f + 42.f + R.Dz), 42.f, R.bAir, R.T);
			if (G != R.Want) { ++Bad; Out += FString::Printf(TEXT(" ✗%s（%d・線 %d）"), R.N, int32(G), int32(R.Want)); }
		}
		Out += FString::Printf(TEXT(" %d 行のうち外れ %d"), int32(UE_ARRAY_COUNT(Rows)), Bad);
		return Bad;
	}
	float RiTSpeedMps(const AXGearCCPawn* P) { return float(P->GetVelocity().Size2D()) / 100.f; }
	const TCHAR* RiTYN(bool b) { return b ? TEXT("はい") : TEXT("いいえ"); }

	// 拠点の区画 + 16 m・コアのまわり 55 m（盤面の m）= 台本の機体を置かない（拠点の中は効果もダメージも効かない・自然に回復する）
	bool RiTBadSpot(const UXGearCCBoard* B, const FVector2D& Mp)
	{
		if (Mp.Size() < 55.f) { return true; }
		for (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT("base") && FVector2D::Distance(S.P, Mp) < 26.f + 16.f) { return true; } }
		return false;
	}

	// 盤面の格子から、平らで物の無い所を探す（拠点の区画 + 16 m・コアのまわり 55 m を除く = XGearCCTestWall.cpp の FindSites と同じ作り）。
	//   DiskM = 中心のまわりの床が平ら（± 40 cm・4 m の格子）/ BackM・FwdM = 向きの線（機体の通る幅 5 m）が平らで物が無い
	bool RiTFindSite(UWorld* W, float DiskM, float BackM, float FwdM, FVector& OutC, float& OutYaw, int64& OutTraces)
	{
		const UXGearCCBoard* B = UXGearCCBoard::Get(W);
		if (!W || !B) { return false; }
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCRiTestSite), false);
		auto Bad = [&](const FVector2D& Mp) -> bool { return RiTBadSpot(B, Mp); };
		auto Floor = [&](const FVector& P, float Z0, float& OutZ) -> bool
		{
			FHitResult H;
			++OutTraces;
			if (!W->LineTraceSingleByObjectType(H, FVector(P.X, P.Y, Z0 + 600.f), FVector(P.X, P.Y, Z0 - 400.f), Obj, Q)) { return false; }
			if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }
			OutZ = float(H.ImpactPoint.Z);
			return true;
		};
		const float Yaws[8] = { 0.f, 90.f, 180.f, 270.f, 45.f, 135.f, 225.f, 315.f };
		for (int32 Iy = -192; Iy <= 192; Iy += 8)
		{
			for (int32 Ix = -224; Ix <= 224; Ix += 8)
			{
				if (OutTraces > 400000) { return false; }
				const FVector2D Mp{ double(Ix), double(Iy) };   // 波括弧 = 「関数の宣言」と読まれない（f1c で落ちた）
				if (Bad(Mp)) { continue; }
				const FVector Wc = UXGearCCBoard::MapToWorld(Mp);
				FHitResult H;
				++OutTraces;
				if (!W->LineTraceSingleByObjectType(H, Wc + FVector(0.f, 0.f, 900.f), Wc - FVector(0.f, 0.f, 900.f), Obj, Q)) { continue; }
				if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { continue; }
				const float Z0 = float(H.ImpactPoint.Z);
				bool bOk = true;
				for (float a = -DiskM; a <= DiskM + 0.1f && bOk; a += 4.f)
				{
					for (float b = -DiskM; b <= DiskM + 0.1f && bOk; b += 4.f)
					{
						if (a * a + b * b > DiskM * DiskM + 0.1f) { continue; }
						const FVector P = Wc + FVector(a * 100.f, b * 100.f, 0.f);
						if (Bad(UXGearCCBoard::WorldToMap(P))) { bOk = false; break; }
						float Z = 0.f;
						bOk = Floor(P, Z0, Z) && FMath::Abs(Z - Z0) <= 40.f;
					}
				}
				if (!bOk) { continue; }
				for (const float Yaw : Yaws)
				{
					const float Yr = FMath::DegreesToRadians(Yaw);
					const FVector D(FMath::Cos(Yr), FMath::Sin(Yr), 0.f);
					bool bLine = true;
					for (float s = -BackM; s <= FwdM + 0.1f && bLine; s += 4.f)
					{
						const FVector P = FVector(Wc.X, Wc.Y, Z0) + D * (s * 100.f);
						if (Bad(UXGearCCBoard::WorldToMap(P))) { bLine = false; break; }
						float Z = 0.f;
						bLine = Floor(P, Z0, Z) && FMath::Abs(Z - Z0) <= 40.f;
						if (bLine)
						{
							++OutTraces;
							bLine = !W->OverlapAnyTestByObjectType(FVector(P.X, P.Y, Z0 + 140.f), FQuat(FRotator(0.f, Yaw, 0.f)), Obj, FCollisionShape::MakeBox(FVector(220.f, 260.f, 80.f)), Q);
						}
					}
					if (!bLine) { continue; }
					OutC = FVector(Wc.X, Wc.Y, Z0);
					OutYaw = Yaw;
					return true;
				}
			}
		}
		return false;
	}
	// 🔴 RI1 段 2b: 走る線を横へ Off m ずらした帯も平らで物が無いか（RiTFindSite の線と同じ見方）
	bool RiTLaneOk(UWorld* W, const FVector& C, float YawDeg, float OffM, float BackM, float FwdM)
	{
		const UXGearCCBoard* B = UXGearCCBoard::Get(W);
		if (!W || !B) { return false; }
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCRiTestLane), false);
		const FVector D = FRotator(0.f, YawDeg, 0.f).Vector();
		const FVector Rt(-D.Y, D.X, 0.f);
		for (float s = -BackM; s <= FwdM + 0.1f; s += 4.f)
		{
			const FVector P = C + D * (s * 100.f) + Rt * (OffM * 100.f);
			if (RiTBadSpot(B, UXGearCCBoard::WorldToMap(P))) { return false; }
			FHitResult H;
			if (!W->LineTraceSingleByObjectType(H, FVector(P.X, P.Y, C.Z + 600.f), FVector(P.X, P.Y, C.Z - 400.f), Obj, Q)) { return false; }
			if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }
			if (FMath::Abs(float(H.ImpactPoint.Z) - float(C.Z)) > 40.f) { return false; }
			if (W->OverlapAnyTestByObjectType(FVector(P.X, P.Y, C.Z + 140.f), FQuat(FRotator(0.f, YawDeg, 0.f)), Obj, FCollisionShape::MakeBox(FVector(220.f, 260.f, 80.f)), Q)) { return false; }
		}
		return true;
	}
}

bool UXGearCCRules::TickTestRi()
{
	const int32 Mode = RuleTestMode();
	if (Mode < 70 || Mode > 82) { return false; }
	UWorld* W = GetWorld();
	if (!W || !GS) { return true; }
	if (GRi.W.Get() != W || GRi.Mode != Mode) { GRi = FRiState(); GRi.W = W; GRi.Mode = Mode; }   // 世界が替わった = 初めから（静的な控えを前の世界から持ち越さない）
	if (!InPlay()) { return false; }   // 試合の前と後 = 台本 62・63 と同じ（何もしない）
	if (GRi.bFail) { return true; }
	const float T = GS->Elapsed();
	const float Tn = Now();
	auto Fail = [&](const TCHAR* Why)
	{
		GRi.bFail = true;
		UE_LOG(LogTemp, Error, TEXT("[CC-RITEST] 🔴 台本 %d（口 %d）: %s = 何も測っていない"), Mode, RRi, Why);
	};
	auto Pick = [&](int32 Role, int32 Team, const TArray<AXGearCCPawn*>& Not) -> AXGearCCPawn*
	{
		for (const FHome& H : Homes)
		{
			AXGearCCPawn* P = H.P.Get();
			if (!P || !P->Move || P->bDead || P->bIsDecoy || P->IsPlayerControlled() || Not.Contains(P)) { continue; }
			if ((Role >= 0 && P->RoleIdx != Role) || (Team >= 0 && P->Team != Team)) { continue; }
			return P;
		}
		return nullptr;
	};
	auto Quiet = [](AXGearCCPawn* P)
	{
		P->Move->bFire = false; P->Move->bSkillQ = false; P->Move->bSkillE = false; P->Move->bSkillF = false; P->Move->bSkillAlt = false;
	};
	auto Put = [&](AXGearCCPawn* P, const FVector& Wp, float WYaw)
	{
		P->PlaceAtLevel(UXGearCCBoard::WorldToMap(Wp), -WYaw, float(Wp.Z) / 100.f);   // 盤面のヨー = − 世界のヨー
		P->SetDrive(0.f, 0.f, true);
		Quiet(P);
	};
	auto Mine = [&](const AXGearCCPawn* P) -> bool
	{
		for (const FRiMon& Mn : GRi.M) { if (Mn.P.Get() == P) { return true; } }
		return false;
	};
	auto HoldOthers = [&]()   // 台本の機体・人・分身のほかは止めて撃たない
	{
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			AXGearCCPawn* P = *It;
			if (!P->Move || P->IsPlayerControlled() || P->bIsDecoy || Mine(P)) { continue; }
			P->SetDrive(0.f, 0.f, true);
			Quiet(P);
		}
	};
	auto AddMon = [&](AXGearCCPawn* P, const TCHAR* Who) { FRiMon Mn; Mn.P = P; Mn.Who = Who; Mn.Hp0 = P->HP; GRi.M.Add(Mn); };
	auto MonP = [&](int32 i) -> AXGearCCPawn* { return GRi.M.IsValidIndex(i) ? GRi.M[i].P.Get() : nullptr; };
	auto Nm = [](const AXGearCCPawn* P) -> FString { return P ? FString::Printf(TEXT("%s〔役 %d・チーム %d〕"), *P->GetName(), P->RoleIdx, P->Team) : FString(TEXT("—")); };
	auto MapS = [](const FVector& Wp) -> FString { const FVector2D Mp = UXGearCCBoard::WorldToMap(Wp); return FString::Printf(TEXT("盤面 %.1f, %.1f"), Mp.X, Mp.Y); };

	// ════ 台本 78 エナジーシールド（RI1 段 3・DESIGN_ri1.md §16.9 の段 3 の行）════
	//   M[0] A = 撃つ側（アサルト）/ M[1] V = 受ける側（相手チーム・ディフェンダーでない = 守りの構えとバリアが掛からない）。当たりは規則のダメージの口を台本が直に呼ぶ（弾は撃たない）
	//   置いてからの秒 0.3 足す（400・+300 = 上限 600）/ 0.6 当てる 150（全部吸う）/ 0.9 破甲の中で 100 / 1.2 当てる 500（越える = 割れる）/ 1.5 足す 200・回復 100 / 7.7 当てる 200（1 発で割れる）/ 8.0 足す 300 → 規則の「倒す」/ 復帰の後 まとめ
	//   🔴 口の 8 が切の時 = 陰性対照（足せない・ダメージは前の式で HP へ）。壊す口 xgear.CCShieldBug 1〜4 = 決まった行が ❌ になる事を見る
	if (Mode == 78)
	{
		auto Chk = [&](bool bOk, const TCHAR* What, const FString& Val)
		{
			if (bOk) { ++GRi.ShOk; } else { ++GRi.ShNg; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 78 %s %s ｜ %s"), T, bOk ? TEXT("✅") : TEXT("❌"), What, *Val);
		};
		auto Eq = [](float A, float B) { return FMath::Abs(A - B) < 0.01f; };
		if (GRi.Step == 0)
		{
			if (T < 4.f) { return true; }
			AXGearCCPawn* A = Pick(0, -1, {});
			if (!A) { Fail(TEXT("アサルトの bot が居ない")); return true; }
			AXGearCCPawn* V = nullptr;
			for (int32 Rl : { 2, 3, 0, 4 }) { V = Pick(Rl, 1 - A->Team, { A }); if (V) { break; } }
			if (!V) { Fail(TEXT("受ける側の bot（相手チーム・ディフェンダーでない）が居ない")); return true; }
			int64 Tr = 0;
			if (!RiTFindSite(W, 6.f, 0.f, 14.f, GRi.C, GRi.Yaw, Tr)) { Fail(TEXT("置く所が見つからない")); return true; }
			AddMon(A, TEXT("撃つ側")); AddMon(V, TEXT("受ける側"));
			Put(A, GRi.C, GRi.Yaw);
			Put(V, GRi.C + FRotator(0.f, GRi.Yaw, 0.f).Vector() * 1200.f, GRi.Yaw + 180.f);
			GRi.ShT0 = Tn; GRi.Step = 1;   // 🔴 網の道具 N-1: 台本は HP を直に書かない（仮配置の機体は満タンで始まる・始めの HP は下で控える）
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 78（口 %d）: 撃つ側 %s・受ける側 %s を %s に置いた（12 m 離す・線の引き %lld 本）｜ 最大 %.0f・1 ゲージ %.0f"), T, RRi, *Nm(A), *Nm(V), *MapS(GRi.C), Tr, Ri::ShieldMax, Ri::ShieldGauge);
			return true;
		}
		AXGearCCPawn* A = MonP(0); AXGearCCPawn* V = MonP(1);
		if (!A || !V || !A->Move || !V->Move) { Fail(TEXT("台本の機体が居なくなった")); return true; }
		HoldOthers();
		if (!A->bDead) { A->SetDrive(0.f, 0.f, true); Quiet(A); }
		if (!V->bDead) { V->SetDrive(0.f, 0.f, true); Quiet(V); }
		const float Tl = Tn - GRi.ShT0;
		const AXGearCCTeamState* TsV = TeamSt[FMath::Clamp(int32(V->Team), 0, 1)].Get();
		auto SlotOf = [&]() -> const FXGearCCSkillState::FFoeHpSlot* { for (const FXGearCCSkillState::FFoeHpSlot& Sl : A->Sk.FoeHp) { if (Sl.T.Get() == V) { return &Sl; } } return nullptr; };
		auto End = [&](const TCHAR* Kind)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 78 まとめ（%s・口 %d）: %s ✅ %d / %d ｜ ❌ %d"), T, Kind, RRi, GRi.ShNg == 0 ? TEXT("✅") : TEXT("❌"), GRi.ShOk, GRi.ShOk + GRi.ShNg, GRi.ShNg);
			LogShield(TEXT("台本 78 の終わり"));
			GRi.Step = 99;
		};
		if (GRi.Step == 1 && Tl >= 0.3f)
		{
			if ((RRi & 8) == 0)
			{
				// 陰性対照: 口が切 = 足せない・ダメージは前の式で HP へ
				const float G0 = ShieldGrant(V, 400.f);
				const float Hp0 = V->HP;
				const float R0 = ApplyDamage(V, 150.f, A, TEXT("台本 78"));
				Chk(Eq(G0, 0.f) && Eq(V->ShieldSum(), 0.f), TEXT("口が切 = 足せない"), FString::Printf(TEXT("足す 400 の返り %.0f・シールド %.0f"), G0, V->ShieldSum()));
				Chk(Eq(R0, 150.f) && Eq(Hp0 - V->HP, 150.f), TEXT("口が切 = ダメージは HP へ（前の式）"), FString::Printf(TEXT("当てる 150 の返り %.0f・HP %.0f → %.0f"), R0, Hp0, V->HP));
				Chk(ShPkN == 0 && ShHitsN == 0, TEXT("口が切 = シールドの道を 1 回も通らない"), FString::Printf(TEXT("シールドに当たった %d・詰めた包み %d"), ShHitsN, ShPkN));
				End(TEXT("陰性対照 = 口の 8 が切"));
				return true;
			}
			const float G1 = ShieldGrant(V, 400.f), G2 = ShieldGrant(V, 300.f);
			Chk(Eq(G1, 400.f) && Eq(G2, 200.f) && Eq(V->ShieldSum(), 600.f), TEXT("足す（上限 600）"), FString::Printf(TEXT("足す 400 の返り %.0f・続けて 300 の返り %.0f・シールド %.0f"), G1, G2, V->ShieldSum()));
			GRi.Step = 2;
		}
		else if (GRi.Step == 2 && Tl >= 0.6f)
		{
			Chk(V->NetSkill.Shield == 600 && TsV && TsV->FindSh(V) == 600, TEXT("配る値（持ち主の欄・味方の器）"), FString::Printf(TEXT("NetSkill.Shield %d・器の Sh %d"), int32(V->NetSkill.Shield), TsV ? TsV->FindSh(V) : -9));
			const float Hp0 = V->HP, Ult0 = A->Sk.UltAcc, Dm0 = A->CCStats.Damage;
			const uint8 Ser0 = V->HitFrom.Serial, Brk0 = V->ShieldBreakN;
			const float R = ApplyDamage(V, 150.f, A, TEXT("台本 78"));
			Chk(Eq(R, 150.f), TEXT("全部吸った当たりの返り = 当たった量（> 0 = 破甲の付与と当たりの知らせが働く）"), FString::Printf(TEXT("返り %.0f"), R));
			Chk(Eq(V->ShieldSum(), 450.f) && Eq(V->HP, Hp0), TEXT("シールドから先に引く"), FString::Printf(TEXT("シールド 600 → %.0f・HP %.0f → %.0f"), V->ShieldSum(), Hp0, V->HP));
			Chk(V->HitFrom.Serial == uint8(Ser0 + 1), TEXT("全部吸った当たりで被弾の向きが出る"), FString::Printf(TEXT("HitFrom.Serial %d → %d"), int32(Ser0), int32(V->HitFrom.Serial)));
			Chk(Eq(A->Sk.UltAcc - Ult0, 150.f / Skill::UltPerAmount) && Eq(A->CCStats.Damage - Dm0, 150.f), TEXT("奥の手と成績 = 当たった量で数える"), FString::Printf(TEXT("奥の手 +%.3f（150 ÷ %.0f = %.3f）・成績 +%.0f"), A->Sk.UltAcc - Ult0, Skill::UltPerAmount, 150.f / Skill::UltPerAmount, A->CCStats.Damage - Dm0));
			const FXGearCCSkillState::FFoeHpSlot* Sl = SlotOf();
			Chk(Sl && Sl->Sent == FMath::CeilToInt(V->HP) && Sl->SentSh == 450 && (ShLastPk & 0x7FFF) == Sl->Sent && ((ShLastPk >> 16) & 0x3FFF) == 450 && (ShLastPk & (1 << 30)) == 0, TEXT("当てた本人への包み（HP・シールド・割れていない）"),
			    FString::Printf(TEXT("枠 Sent %d・SentSh %d・包み 0x%08X"), Sl ? Sl->Sent : -9, Sl ? Sl->SentSh : -9, ShLastPk));
			Chk(V->ShieldBreakN == Brk0, TEXT("割れていない"), FString::Printf(TEXT("割れた回数 %d → %d"), int32(Brk0), int32(V->ShieldBreakN)));
			GRi.Step = 3;
		}
		else if (GRi.Step == 3 && Tl >= 0.9f)
		{
			const float Hp0 = V->HP;
			V->Sk.ArmorBreakUntil = Tn + 5.f;
			const float R = ApplyDamage(V, 100.f, A, TEXT("台本 78"));
			V->Sk.ArmorBreakUntil = 0.f;
			Chk(Eq(R, 100.f * Skill::BreakK) && Eq(V->ShieldSum(), 450.f - 100.f * Skill::BreakK) && Eq(V->HP, Hp0), TEXT("破甲の中（× 1.25）= シールドにも掛かる（今の作り = Rb が決める事）"),
			    FString::Printf(TEXT("当てる 100 の返り %.0f・シールド 450 → %.0f・HP %.0f → %.0f"), R, V->ShieldSum(), Hp0, V->HP));
			GRi.Step = 4;
		}
		else if (GRi.Step == 4 && Tl >= 1.2f)
		{
			const float Hp0 = V->HP, Sh0 = V->ShieldSum();
			const uint8 Brk0 = V->ShieldBreakN;
			const int32 Pb0 = ShPkBrokeN;
			const float R = ApplyDamage(V, 500.f, A, TEXT("台本 78"));
			Chk(Eq(R, 500.f) && Eq(V->ShieldSum(), 0.f) && Eq(Hp0 - V->HP, 500.f - Sh0), TEXT("越えた分は HP へ"), FString::Printf(TEXT("当てる 500 の返り %.0f・シールド %.0f → %.0f・HP %.0f → %.0f（越えた分 %.0f）"), R, Sh0, V->ShieldSum(), Hp0, V->HP, 500.f - Sh0));
			Chk(V->ShieldBreakN == uint8(Brk0 + 1) && (ShLastPk & (1 << 30)) != 0 && ShPkBrokeN == Pb0 + 1 && ((ShLastPk >> 16) & 0x3FFF) == 0, TEXT("割れた合図（持ち主の回数 + 撃った本人への包み）"),
			    FString::Printf(TEXT("割れた回数 %d → %d・包み 0x%08X・「割れた」入りの包み %d → %d"), int32(Brk0), int32(V->ShieldBreakN), ShLastPk, Pb0, ShPkBrokeN));
			GRi.ShBrk0 = V->ShieldBreakN;
			GRi.Step = 5;
		}
		else if (GRi.Step == 5 && Tl >= 1.5f)
		{
			Chk(V->NetSkill.Shield == 0 && V->NetSkill.ShieldBreakSeq == GRi.ShBrk0 && TsV && TsV->FindSh(V) == 0, TEXT("配る値（割れた後）"), FString::Printf(TEXT("NetSkill.Shield %d・ShieldBreakSeq %d・器の Sh %d"), int32(V->NetSkill.Shield), int32(V->NetSkill.ShieldBreakSeq), TsV ? TsV->FindSh(V) : -9));
			Chk(ShPkBrokeN >= 2, TEXT("「割れた」の包みは 2 回 送る（落ちる口）"), FString::Printf(TEXT("「割れた」入りの包み %d"), ShPkBrokeN));
			const float G = ShieldGrant(V, 200.f);
			const float Hp0 = V->HP;
			const float Hd = Heal(V, 100.f, nullptr);
			Chk(Eq(G, 200.f) && Eq(V->ShieldSum(), 200.f) && Hd > 0.f && Eq(V->HP - Hp0, Hd), TEXT("回復はシールドを戻さない（HP だけ）"), FString::Printf(TEXT("足す 200・回復 100 の返り %.0f ｜ シールド %.0f・HP %.0f → %.0f"), Hd, V->ShieldSum(), Hp0, V->HP));
			GRi.ShHold0 = Tn;
			GRi.Step = 6;
		}
		else if (GRi.Step == 6 && Tl >= 7.7f)
		{
			Chk(Eq(V->ShieldSum(), 200.f), TEXT("時間で回復も減りもしない"), FString::Printf(TEXT("%.1f 秒の後のシールド %.0f（自己修復の待ち %.0f 秒を越えた）"), Tn - GRi.ShHold0, V->ShieldSum(), Skill::SelfRepairWaitSec));
			const float Hp0 = V->HP;
			const uint8 Brk0 = V->ShieldBreakN;
			const float R = ApplyDamage(V, 200.f, A, TEXT("台本 78"));
			Chk(Eq(R, 200.f) && Eq(V->ShieldSum(), 0.f) && Eq(V->HP, Hp0) && V->ShieldBreakN == uint8(Brk0 + 1) && (ShLastPk & (1 << 30)) != 0, TEXT("1 発目でちょうど割れた（HP は減らない・合図は出る）"),
			    FString::Printf(TEXT("当てる 200 の返り %.0f・シールド %.0f・HP %.0f → %.0f・割れた回数 %d → %d・包み 0x%08X"), R, V->ShieldSum(), Hp0, V->HP, int32(Brk0), int32(V->ShieldBreakN), ShLastPk));
			GRi.Step = 7;
		}
		else if (GRi.Step == 7 && Tl >= 8.0f)
		{
			const float G = ShieldGrant(V, 300.f);
			const uint8 Brk0 = V->ShieldBreakN;
			GRi.ShBrk0 = Brk0;
			Kill(V, A, TEXT("台本 78"));
			Chk(Eq(G, 300.f) && V->bDead && Eq(V->ShieldSum(), 0.f) && V->ShieldBreakN == Brk0, TEXT("撃破でシールドは 0（割れに数えない）"), FString::Printf(TEXT("足す 300 → 倒す ｜ シールド %.0f・割れた回数 %d → %d"), V->ShieldSum(), int32(Brk0), int32(V->ShieldBreakN)));
			const float Gd = ShieldGrant(V, 100.f);
			Chk(Eq(Gd, 0.f), TEXT("倒れている間は足せない"), FString::Printf(TEXT("返り %.0f"), Gd));
			GRi.Step = 8;
		}
		else if (GRi.Step == 8 && (!V->bDead || Tl >= 40.f))
		{
			Chk(!V->bDead && Eq(V->ShieldSum(), 0.f) && V->NetSkill.Shield == 0 && V->NetSkill.ShieldBreakSeq == GRi.ShBrk0, TEXT("復帰の後もシールドは 0"), FString::Printf(TEXT("復帰 %s（置いてから %.1f 秒）・シールド %.0f・NetSkill.Shield %d・ShieldBreakSeq %d"), V->bDead ? TEXT("していない") : TEXT("した"), Tl, V->ShieldSum(), int32(V->NetSkill.Shield), int32(V->NetSkill.ShieldBreakSeq)));
			End(TEXT("口の 8 が入"));
		}
		return true;
	}

	// ════ 台本 79 スキャンの印のエナジーシールド（RI1 段 4 の頭・Rb 2026-12-25・DESIGN_ri1.md §16.15）════
	//   M[0] A = 見る側（アサルト）/ M[1] V = 印を付けられる側（相手チーム・ディフェンダーでない）。印 = スキャンと同じ口（MarkFor・HP を載せてよい印）を台本が直に呼ぶ
	//   置いてからの秒 0.3 足す 400 → スキャンの印 3.0 秒 / 0.5 当てる 150 / 0.7 当てる 400（割れる）/ 0.9 HP の無い印 6 秒で延ばす + 足す 300 / 1.2 まだスキャンの印の内 / 3.8 スキャンの印が切れた後（印は残る）/ 4.0 印を付けられた側の器
	//   🔴 期待の値は載せ方から決める: 口の 8 が切・xgear.CCMarkSh 0・xgear.CCMarkHP 0 = どこでも −1（前の作り）。漏らす口 xgear.CCMarkShBug 1 = 3.8 の行が ❌（陰性対照）
	if (Mode == 79)
	{
		auto Chk = [&](bool bOk, const TCHAR* What, const FString& Val)
		{
			if (bOk) { ++GRi.ShOk; } else { ++GRi.ShNg; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 79 %s %s ｜ %s"), T, bOk ? TEXT("✅") : TEXT("❌"), What, *Val);
		};
		if (GRi.Step == 0)
		{
			if (T < 4.f) { return true; }
			// 🔴 監査 1 巡目 記録 5: 本物のスキャンの段のために、スキャンする側（オペレーター）を先に選び、見る側は同じチームから選ぶ（オペレーターの居ないチームが在る）
			AXGearCCPawn* Op0 = Pick(3, -1, {});
			if (!Op0) { Fail(TEXT("オペレーターの bot が居ない（本物のスキャンの段）")); return true; }
			AXGearCCPawn* A = nullptr;
			for (int32 Rl : { 0, 1, 2, 4, 3 }) { A = Pick(Rl, Op0->Team, { Op0 }); if (A) { break; } }
			if (!A) { Fail(TEXT("見る側の bot（オペレーターと同じチーム）が居ない")); return true; }
			AXGearCCPawn* V = nullptr;
			for (int32 Rl : { 2, 3, 0, 4 }) { V = Pick(Rl, 1 - A->Team, { A, Op0 }); if (V) { break; } }
			if (!V) { Fail(TEXT("印を付けられる側の bot（相手チーム・ディフェンダーでない）が居ない")); return true; }
			int64 Tr = 0;
			if (!RiTFindSite(W, 6.f, 0.f, 14.f, GRi.C, GRi.Yaw, Tr)) { Fail(TEXT("置く所が見つからない")); return true; }
			AddMon(A, TEXT("見る側")); AddMon(V, TEXT("印を付けられる側")); AddMon(Op0, TEXT("スキャンする側"));
			Put(A, GRi.C, GRi.Yaw);
			Put(V, GRi.C + FRotator(0.f, GRi.Yaw, 0.f).Vector() * 1200.f, GRi.Yaw + 180.f);
			GRi.ShT0 = Tn; GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 79（口 %d・印の HP の載せ方 %d・印のシールドの載せ方 %d）: 見る側 %s・印を付けられる側 %s を %s に置いた（12 m 離す・線の引き %lld 本）"), T, RRi, MarkHpModeNow(), MarkShModeNow(), *Nm(A), *Nm(V), *MapS(GRi.C), Tr);
			return true;
		}
		AXGearCCPawn* A = MonP(0); AXGearCCPawn* V = MonP(1);
		if (!A || !V || !A->Move || !V->Move) { Fail(TEXT("台本の機体が居なくなった")); return true; }
		HoldOthers();
		if (!A->bDead) { A->SetDrive(0.f, 0.f, true); Quiet(A); }
		if (!V->bDead) { V->SetDrive(0.f, 0.f, true); Quiet(V); }
		if (AXGearCCPawn* Op79 = MonP(2)) { if (!Op79->bDead && Op79->Move) { Op79->SetDrive(0.f, 0.f, true); Quiet(Op79); } }   // スキャンする側（段 7 から）
		const float Tl = Tn - GRi.ShT0;
		const AXGearCCTeamState* TsA = TeamSt[FMath::Clamp(int32(A->Team), 0, 1)].Get();   // 見る側の器（ここに印が載る）
		const AXGearCCTeamState* TsV = TeamSt[FMath::Clamp(int32(V->Team), 0, 1)].Get();   // 印を付けられた側の器（何も足されない）
		if (!TsA || !TsV) { Fail(TEXT("チームの器が無い")); return true; }
		const bool bShOn = ((RRi & 8) != 0);                                    // シールドが足せる
		const bool bHpOn = (MarkHpModeNow() == 1 || MarkHpModeNow() == 2);     // 印に HP を載せる設定（1 = スキャンの印だけ / 2 = 印の全部。ほかの値 = 載せない = 監査 1 巡目 直し 3）
		const bool bMkOn = (MarkShModeNow() != 0 && bHpOn);      // 印にシールドを載せる（期待は「スキャンの印だけ」の形 = 漏らす口でも期待は変えない）
		const int32 ShNow = FMath::Clamp(FMath::CeilToInt(V->ShieldSum()), 0, 16383);
		auto Exp = [&](int32 X) -> int32 { return bMkOn ? X : -1; };
		const FXGearCCMark* Mk = nullptr;
		for (const FXGearCCMark& M : TsA->Marks) { if (M.Target == V) { Mk = &M; break; } }
		const int32 MSh = Mk ? int32(Mk->TargetSh) : -9, MHp = Mk ? Mk->TargetHP : -9;
		// 毎刻み: スキャンの印の内（置いてから 0.3〜3.3 秒）は、印のシールド = 本当の量（前の刻みに書かれた値が、この刻みの量と違う = 遅れ）
		// 🔴 監査 1 巡目 記録 2・4: 印の切れ目をまたいで毎刻み比べる。HP を載せてよい印の内（MkT0〜MkEnd）= 本当の量 / 外・載せない設定 = −1。置いた直後と切れ目の ±0.05 秒は数えない（前の回りに書かれた値を読むので）
		if (GRi.Step >= 2 && GRi.Step <= 10 && Mk && !V->bDead)
		{
			const bool bEdge = (Tn < GRi.MkT0 + 0.05f) || (FMath::Abs(Tn - GRi.MkEnd) <= 0.05f);
			if (bEdge) { ++GRi.MkSkip; }
			else if (Tn < GRi.MkEnd && bMkOn) { ++GRi.MkSeen; if (MSh != ShNow) { ++GRi.MkLag; } }
			else { ++GRi.MkSeenOff; if (MSh != -1) { ++GRi.MkLagOff; } }
		}
		// 🔴 監査 1 巡目 記録 3: 相手の器（印を付けられた側のチーム）= 見る側に HP の無い印が付いている。そこにシールドは載らない（xgear.CCMarkHP 2 で HP は載るが、シールドは広げない）・印を付けられた側の自分の行は無い
		auto ChkOther = [&](const TCHAR* What)
		{
			const int32 ASh = FMath::Clamp(FMath::CeilToInt(A->ShieldSum()), 0, 16383), AHp = FMath::CeilToInt(FMath::Max(A->HP, 0.f));
			const int32 OSh = TsV->MarkSh(A, Tn), OHp = TsV->MarkHP(A, Tn);
			Chk(TsV->IsMarked(A, Tn) && OSh == -1 && OHp == ((MarkHpModeNow() == 2) ? AHp : -1) && ASh == (bShOn ? 200 : 0) && TsV->MarkSh(V, Tn) < 0 && TsV->MarkHP(V, Tn) < 0, What,
			    FString::Printf(TEXT("相手の器: 見る側の印が在る %d・その印のシールド %d（−1 のはず・本当の量 %d）・その印の HP %d（本当 %d）｜ 自分の行: シールド %d・HP %d ｜ 印の数 %d"),
			                    TsV->IsMarked(A, Tn) ? 1 : 0, OSh, ASh, OHp, AHp, TsV->MarkSh(V, Tn), TsV->MarkHP(V, Tn), TsV->Marks.Num()));
		};
		auto End = [&](const TCHAR* Kind)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 79 まとめ（%s・口 %d・印の HP の載せ方 %d・印のシールドの載せ方 %d）: %s ✅ %d / %d ｜ ❌ %d ｜ 印のシールドを毎刻み比べた %d 刻み・違った %d 刻み ｜ 印の外か載せない設定で −1 を比べた %d 刻み・違った %d 刻み ｜ 境目で数えなかった %d 刻み"), T, Kind, RRi, MarkHpModeNow(), MarkShModeNow(),
			       GRi.ShNg == 0 ? TEXT("✅") : TEXT("❌"), GRi.ShOk, GRi.ShOk + GRi.ShNg, GRi.ShNg, GRi.MkSeen, GRi.MkLag, GRi.MkSeenOff, GRi.MkLagOff, GRi.MkSkip);
			GRi.Step = 99;
		};
		if (GRi.Step == 1 && Tl >= 0.3f)
		{
			const float G = ShieldGrant(V, 400.f);
			MarkFor(A->Team, V, 3.0f, true); GRi.MkT0 = Tn; GRi.MkEnd = Tn + 3.0f * ((V->RoleIdx == 4) ? Skill::ThinShadowK : 1.f);   // スキャンと同じ口（HP を載せてよい印）
			const float Ga = ShieldGrant(A, 200.f);
			MarkFor(V->Team, A, 6.0f, false);   // 🔴 監査 1 巡目 記録 3: 見る側にも、相手のチームから HP の無い印 6.0 秒（+ シールド 200）= 相手の器の印にシールドが載らない事を、印が在る形で確かめる
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 79: 見る側に足す 200 の返り %.0f（シールド %.0f）・相手のチームから HP の無い印 6.0 秒"), T, Ga, A->ShieldSum());
			Chk(bShOn ? FMath::IsNearlyEqual(G, 400.f, 0.01f) : FMath::IsNearlyEqual(G, 0.f, 0.01f), TEXT("足す 400 → スキャンの印 3.0 秒"), FString::Printf(TEXT("足す 400 の返り %.0f・シールド %.0f（口の 8 %s）"), G, V->ShieldSum(), bShOn ? TEXT("入") : TEXT("切")));
			GRi.Step = 2;
		}
		else if (GRi.Step == 2 && Tl >= 0.5f)
		{
			const int32 HpC = FMath::CeilToInt(FMath::Max(V->HP, 0.f));
			Chk(Mk && MHp == (bHpOn ? HpC : -1) && MSh == Exp(bShOn ? 400 : 0), TEXT("印に HP とシールドが載った"), FString::Printf(TEXT("印の HP %d（本当 %d）・印のシールド %d（本当 %d・期待 %d）"), MHp, HpC, MSh, ShNow, Exp(bShOn ? 400 : 0)));
			ChkOther(TEXT("相手の器: HP の無い印（見る側に付けた）にシールドは載らない・自分の行は無い"));
			GRi.ShHp0 = V->HP;
			ApplyDamage(V, 150.f, A, TEXT("台本 79"));
			GRi.Step = 3;
		}
		else if (GRi.Step == 3 && Tl >= 0.7f)
		{
			Chk(Mk && MSh == Exp(bShOn ? 250 : 0) && MSh == Exp(ShNow), TEXT("当てて減らす = 印のシールドが追う"), FString::Printf(TEXT("当てる 150 の後: 印のシールド %d（本当 %d・期待 %d）・HP %.0f → %.0f"), MSh, ShNow, Exp(bShOn ? 250 : 0), GRi.ShHp0, V->HP));
			ApplyDamage(V, 400.f, A, TEXT("台本 79"));
			GRi.Step = 4;
		}
		else if (GRi.Step == 4 && Tl >= 0.9f)
		{
			const int32 HpC = FMath::CeilToInt(FMath::Max(V->HP, 0.f));
			Chk(Mk && MSh == Exp(0) && ShNow == 0 && MHp == (bHpOn ? HpC : -1), TEXT("割れた = 印のシールド 0（HP は載ったまま）"), FString::Printf(TEXT("当てる 400 の後: 印のシールド %d（本当 %d・期待 %d）・印の HP %d（本当 %d）"), MSh, ShNow, Exp(0), MHp, HpC));
			MarkFor(A->Team, V, 6.0f, false);   // HP の無い印（ドローンの張り付き・分身の割れと同じ）で延ばす = 印は 6.9 秒まで・スキャンの印は 3.3 秒まで
			const float G = ShieldGrant(V, 300.f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 79: HP の無い印 6.0 秒で延ばした・足す 300 の返り %.0f（シールド %.0f）"), T, G, V->ShieldSum());
			GRi.Step = 5;
		}
		else if (GRi.Step == 5 && Tl >= 1.2f)
		{
			Chk(Mk && MSh == Exp(bShOn ? 300 : 0) && MSh == Exp(ShNow), TEXT("スキャンの印の内 = 足した分も追う"), FString::Printf(TEXT("印のシールド %d（本当 %d・期待 %d）"), MSh, ShNow, Exp(bShOn ? 300 : 0)));
			GRi.Step = 6;
		}
		else if (GRi.Step == 6 && Tl >= 3.8f)
		{
			// スキャンの印（3.3 秒まで）が切れた・印そのものは残る（6.9 秒まで）= シールドは −1。xgear.CCMarkHP 2 = HP は載るが、シールドは広げない
			const int32 HpC = FMath::CeilToInt(FMath::Max(V->HP, 0.f));
			const int32 HpExp = (MarkHpModeNow() == 2) ? HpC : -1;
			Chk(Mk && TsA->IsMarked(V, Tn) && MSh == -1 && MHp == HpExp && ShNow == (bShOn ? 300 : 0), TEXT("スキャンの印が切れた後 = 印は残るがシールドは −1"),
			    FString::Printf(TEXT("印が在る %d・印のシールド %d（−1 のはず・本当の量 %d は残っている）・印の HP %d（期待 %d）"), (Mk && TsA->IsMarked(V, Tn)) ? 1 : 0, MSh, ShNow, MHp, HpExp));
			GRi.Step = 7;
		}
		else if (GRi.Step == 7 && Tl >= 4.0f)
		{
			ChkOther(TEXT("相手の器: 最後まで HP の無い印にシールドは載らない"));
			// 🔴 監査 1 巡目 記録 5: 本物のスキャン（オペレーターの Q）と、印の間に倒れる場面
			AXGearCCPawn* Op = MonP(2);
			if (!Op || !Op->Move || Op->bDead) { Fail(TEXT("スキャンする側が居なくなった")); return true; }
			Put(Op, GRi.C + FRotator(0.f, GRi.Yaw + 90.f, 0.f).Vector() * 400.f, GRi.Yaw);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 79: スキャンする側 %s を見る側の横 4 m に置いた"), T, *Nm(Op));
			GRi.Step = 8;
		}
		else if (GRi.Step == 8 && Tl >= 4.4f)
		{
			AXGearCCPawn* Op = MonP(2);
			if (!Op || !Op->Move || Op->bDead) { Fail(TEXT("スキャンする側が居なくなった")); return true; }
			Op->Sk.ScanReadyAt = 0.f;
			Op->Move->SkillEdge |= uint8(1 | 16);   // 押した印と離した印を同じ回りに入れる（台本 71 と同じ = 規則のスキャンの道を通る）
			GRi.MkT0 = Tn; GRi.MkEnd = Tn + Skill::ScanSec * ((V->RoleIdx == 4) ? Skill::ThinShadowK : 1.f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 79: 本物のスキャン = %s の Q の押しを入れた ｜ 的まで %.1f m（r %.0f m の内のはず）・的のシールド %.0f"), T, *Nm(Op),
			       FVector::Dist(Op->GetActorLocation(), V->GetActorLocation()) / 100.f, Skill::ScanRM, V->ShieldSum());
			GRi.Step = 9;
		}
		else if (GRi.Step == 9 && Tl >= 4.8f)
		{
			AXGearCCPawn* Op = MonP(2);
			const int32 HpC = FMath::CeilToInt(FMath::Max(V->HP, 0.f));
			const bool bFired = (Op && Op->Sk.ScanReadyAt > Tn);   // 再使用の待ちが始まった = スキャンが本当に出た（証人）
			Chk(bFired && Mk && MSh == Exp(ShNow) && ShNow == (bShOn ? 300 : 0) && MHp == (bHpOn ? HpC : -1), TEXT("本物のスキャン（オペレーターの Q）= 印に HP とシールドが載った"),
			    FString::Printf(TEXT("スキャンが出た %d（再使用まで %.1f 秒）・印のシールド %d（本当 %d・期待 %d）・印の HP %d（本当 %d）"), bFired ? 1 : 0, Op ? Op->Sk.ScanReadyAt - Tn : -1.f, MSh, ShNow, Exp(bShOn ? 300 : 0), MHp, HpC));
			Kill(V, A, TEXT("台本 79"));
			GRi.Step = 10;
		}
		else if (GRi.Step == 10 && Tl >= 5.0f)
		{
			Chk(V->bDead && (!Mk || (MSh == -1 && MHp == -1)) && TsA->MarkSh(V, Tn) == -1 && TsA->MarkHP(V, Tn) == -1, TEXT("印の間に倒れた = 印のシールドも HP も届かない"),
			    FString::Printf(TEXT("倒れている %d・印が残っている %d（シールド %d・HP %d）｜ 読み口: シールド %d・HP %d"), V->bDead ? 1 : 0, Mk ? 1 : 0, MSh, MHp, TsA->MarkSh(V, Tn), TsA->MarkHP(V, Tn)));
			Chk(GRi.MkLag == 0 && GRi.MkLagOff == 0 && (GRi.MkSeen > 0 || !bMkOn) && GRi.MkSeenOff > 0, TEXT("毎刻み: スキャンの印の内 = 本当の量と同じ / 印の外・載せない設定 = −1"),
			    FString::Printf(TEXT("内で比べた %d 刻み・違った %d ｜ 外で比べた %d 刻み・違った %d ｜ 境目で数えなかった %d"), GRi.MkSeen, GRi.MkLag, GRi.MkSeenOff, GRi.MkLagOff, GRi.MkSkip));
			End(!bShOn ? TEXT("陰性対照 = 口の 8 が切") : !bMkOn ? TEXT("載せない設定（xgear.CCMarkSh 0 か xgear.CCMarkHP が 1・2 でない）") : TEXT("口の 8 が入"));
		}
		return true;
	}

	// ════ 台本 82 加速パネルは敵も味方も踏んで加速できる（Rb 2026-12-28 23:27・口 xgear.CCPanelAll）════
	//   M[0] Sp = 置くサポート / M[1] Al = 同じチームのディフェンダー / M[2] Fo = 相手チームのディフェンダー（同じ役 = 同じ速さの表・アサルトは片方が自機の枠なので使わない）/ M[3] Fs = 相手チームのサポート / M[4] Jm = 相手チームのジャマー
	//   ① 品の道（V）で置いた区画の倍率 ② 味方が 14 m 手前から走って踏む = 計器の陽性対照 ③ 敵が同じ線を走って踏む = 同じ強さ・同じ長さ・同じ向き
	//   ④ 敵のジャマーが踏み、加速の間に影分身を出す / 本体と分身を並べてパネルへ置く = 差が無い ⑤ 両チーム 3 枚ずつ = 6 枚とも運動に入る・4 枚目は自分のチームの古い 1 枚だけ消える
	//   🔴 陰性対照 = 口 0: ③ 加速しない ④ 本体も分身も加速しない ⑤ 運動に入るのは自分のチームの 3 枚だけ
	if (Mode == 82)
	{
		auto Chk = [&](bool bOk, const TCHAR* What, const FString& Val)
		{
			if (bOk) { ++GRi.ShOk; } else { ++GRi.ShNg; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 82 %s %s ｜ %s"), T, bOk ? TEXT("✅") : TEXT("❌"), What, *Val);
		};
		const bool bAll = XGearCCCfg::PanelAll() != 0;
		if (GRi.Step == 0)
		{
			if (T < 4.f) { return true; }
			if ((RRi & 48) != 48 || (RTune & 160) != 160) { Fail(TEXT("口の 16・32（ストアと専用アイテム）か、調整の口の 32・128 が切 = 品の加速パネルが無い")); return true; }
			AXGearCCPawn* Jm = Pick(4, -1, {});
			AXGearCCPawn* Fo = Jm ? Pick(1, Jm->Team, { Jm }) : nullptr;
			AXGearCCPawn* Fs = Jm ? Pick(2, Jm->Team, { Jm }) : nullptr;
			AXGearCCPawn* Al = Jm ? Pick(1, 1 - Jm->Team, {}) : nullptr;
			AXGearCCPawn* Sp = Jm ? Pick(2, 1 - Jm->Team, {}) : nullptr;
			if (!Sp || !Al || !Fo || !Fs || !Jm) { Fail(TEXT("両チームのディフェンダーとサポート・片方のジャマーがそろわない")); return true; }
			int64 Tr = 0;
			if (!RiTFindSite(W, 6.f, 16.f, 28.f, GRi.C, GRi.Yaw, Tr)) { Fail(TEXT("走る線が見つからない")); return true; }
			AddMon(Sp, TEXT("置くサポート")); AddMon(Al, TEXT("味方のディフェンダー")); AddMon(Fo, TEXT("敵のディフェンダー")); AddMon(Fs, TEXT("敵のサポート")); AddMon(Jm, TEXT("敵のジャマー"));
			for (int32 i = 0; i < 5; ++i) { const AXGearCCPawn* Pp = MonP(i); GRi.Home82[i] = Pp->GetActorLocation(); GRi.HomeYaw82[i] = float(Pp->GetActorRotation().Yaw); }
			for (AXGearCCPawn* Pp : { Sp, Fs }) { RdmAddHash(Pp, 200000, false); }
			Put(Sp, GRi.C, GRi.Yaw);
			GRi.ShT0 = Tn; GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 82（口 xgear.CCPanelAll %d・xgear.CCRi %d・走行の型 %d）: 置くサポート %s・味方 %s・敵 %s・敵のサポート %s・敵のジャマー %s ｜ 置く所 %s・向き %.0f°（線 −16〜+28 m・線の引き %lld 本）"), T, bAll ? 1 : 0, RRi, int32(Al->Move->MoveKind), *Nm(Sp), *Nm(Al), *Nm(Fo), *Nm(Fs), *Nm(Jm), *MapS(GRi.C), GRi.Yaw, Tr);
			return true;
		}
		AXGearCCPawn* Sp = MonP(0); AXGearCCPawn* Al = MonP(1); AXGearCCPawn* Fo = MonP(2); AXGearCCPawn* Fs = MonP(3); AXGearCCPawn* Jm = MonP(4);
		if (!Sp || !Al || !Fo || !Fs || !Jm || !Sp->Move || !Al->Move || !Fo->Move || !Fs->Move || !Jm->Move) { Fail(TEXT("台本の機体が居なくなった")); return true; }
		HoldOthers();
		for (AXGearCCPawn* Pp : { Sp, Al, Fo, Fs, Jm }) { if (!Pp->bDead) { Pp->SetDrive(0.f, 0.f, true); Quiet(Pp); } }
		const FVector Fw = FRotator(0.f, GRi.Yaw, 0.f).Vector(), Rt = FRotator(0.f, GRi.Yaw + 90.f, 0.f).Vector();
		const float Tl = Tn - GRi.ShT0;
		auto PutHome = [&](int32 i) { if (AXGearCCPawn* Pp = MonP(i)) { Put(Pp, GRi.Home82[i], GRi.HomeYaw82[i]); } };
		auto PanN = [&](int32 Team) -> int32 { int32 Nn = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7 && int32(Fd.Team) == Team && !PanelEnding(Fd)) { ++Nn; } } return Nn; };
		auto PanAt = [&](float Xm, int32 Team) -> const FXGearCCField* { const FVector Wp = GRi.C + Fw * (Xm * 100.f); for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7 && int32(Fd.Team) == Team && FVector::Dist2D(FVector(Fd.Pos), Wp) < 30.f) { return &Fd; } } return nullptr; };
		// 買って V で置く（規則の道 2 本 = 網の道具が数える行をここに寄せる）。bKey = 置く所まで（V は運動の刻みの道で押す = 人の道）
		auto PlacePan = [&](AXGearCCPawn* P, float Xm, bool bKey) -> int32 { Put(P, GRi.C + Fw * (Xm * 100.f), GRi.Yaw); const int32 R = RdmBuy(P, 5, Rdm::BuyNoSlot); if (!bKey) { RdmUseV(P); } return R; };
		auto StartRun = [&](AXGearCCPawn* P, int32 k)
		{
			Put(P, GRi.C - Fw * 1400.f, GRi.Yaw);
			FRiState::FPan82& R = GRi.P82[k];
			R = FRiState::FPan82();
			R.En0 = P->Move->PanEnters; R.Fe0 = P->Move->PanFoeEnters; R.VRef = P->Move->VMaxMps; R.T0 = Tn;
		};
		// 14 m 手前から前へ走る。返り = 終わった（加速の残りが 0 に戻った / 24 m 先まで行った / 12 秒）
		auto Run = [&](AXGearCCPawn* P, int32 k) -> bool
		{
			FRiState::FPan82& R = GRi.P82[k];
			UXGearCCMovement* M = P->Move;
			const bool bGo = Tn >= R.T0 + 0.3f;
			P->SetDrive(bGo ? 1.f : 0.f, 0.f, !bGo, bGo && M->MoveKind == 1);
			const float X = float(FVector::DotProduct(P->GetActorLocation() - GRi.C, Fw)) / 100.f, V = M->FwdSpeedMps;
			if (R.TIn < 0.f && M->PanEnters > R.En0)
			{
				R.TIn = Tn; R.VIn = R.VPrev;
				const FVector2D Kd(M->ExtVX, M->ExtVY), Nd(P->GetActorForwardVector());
				R.KickDeg = (M->ExtT > 0.f && Kd.Size() > 1.0) ? float(FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector2D::DotProduct(Kd.GetSafeNormal(), Nd.GetSafeNormal()), -1.0, 1.0)))) : -1.f;
			}
			if (X > -3.6f) { R.VPk = FMath::Max(R.VPk, V); }
			if ((P->StatusBits & 32) != 0) { R.bFlag = true; }
			if (R.TIn >= 0.f && R.TOut < 0.f && M->PanT <= 0.f) { R.TOut = Tn; }
			R.VPrev = V;
			return R.TOut >= 0.f || X > 24.f || Tn >= R.T0 + 12.f;
		};
		auto RunS = [&](int32 k, const AXGearCCPawn* P) -> FString
		{
			const FRiState::FPan82& R = GRi.P82[k];
			return FString::Printf(TEXT("加速が始まった +%d（うち敵の物 +%d）・踏む直前 %.1f m/s → 最高 %.1f m/s（表の最高速 %.1f）・加速の長さ %.2f 秒・押す向きと機首の差 %.1f°・旗 32 %d"),
			                       P->Move->PanEnters - R.En0, P->Move->PanFoeEnters - R.Fe0, R.VIn, R.VPk, R.VRef, (R.TIn >= 0.f && R.TOut >= 0.f) ? R.TOut - R.TIn : -1.f, R.KickDeg, R.bFlag ? 1 : 0);
		};
		auto End = [&](const TCHAR* Kind)
		{
			LogPanelFoe(TEXT("台本 82 の終わり"));
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 82 まとめ（%s・口 xgear.CCPanelAll %d・xgear.CCRi %d・走行の型 %d）: %s ✅ %d / %d ｜ ❌ %d"), T, Kind, bAll ? 1 : 0, RRi, int32(Al->Move->MoveKind), GRi.ShNg == 0 ? TEXT("✅") : TEXT("❌"), GRi.ShOk, GRi.ShOk + GRi.ShNg, GRi.ShNg);
			GRi.Step = 99;
		};
		if (GRi.Step == 1 && Tl >= 0.3f)
		{
			const int32 R0 = PlacePan(Sp, 0.f, false);
			const FXGearCCField* Fp = PanAt(0.f, Sp->Team);
			const int32 Want = bAll ? 200 : 100;
			Chk(R0 == 0 && Fp && int32(Fp->AllyPct) == 200 && int32(Fp->FoePct) == Want && PanAllMade == (bAll ? 1 : 0), TEXT("① 品の道（V）で置いた区画の倍率: 味方 200%・敵 = 口が入 200% / 切 100%"),
			    FString::Printf(TEXT("買えた %d・区画 %d・味方 %d%%・敵 %d%%（%d）・敵も踏める枚数 %d"), R0, Fp ? 1 : 0, Fp ? int32(Fp->AllyPct) : -1, Fp ? int32(Fp->FoePct) : -1, Want, PanAllMade));
			PutHome(0);
			StartRun(Al, 0); GRi.Step = 2;
		}
		else if (GRi.Step == 2)
		{
			if (Run(Al, 0))
			{
				const FRiState::FPan82& R = GRi.P82[0];
				Chk(Al->Move->PanEnters == R.En0 + 1 && Al->Move->PanFoeEnters == R.Fe0 && R.bFlag && R.TOut > 0.f && FMath::Abs(R.TOut - R.TIn - Al->Move->PanSecIn) <= 0.06f && R.VPk >= R.VIn * (Al->Move->MoveKind == 1 ? 1.3f : 1.5f) && R.KickDeg >= 0.f && R.KickDeg <= 1.f,
				    TEXT("② 味方が踏む = 加速する（計器の陽性対照・敵の物とは数えない）"), RunS(0, Al));
				PutHome(1); StartRun(Fo, 1); GRi.Step = 3;
			}
		}
		else if (GRi.Step == 3)
		{
			if (Run(Fo, 1))
			{
				const FRiState::FPan82& A = GRi.P82[0]; const FRiState::FPan82& R = GRi.P82[1];
				if (bAll)
				{
					Chk(Fo->Move->PanEnters == R.En0 + 1 && Fo->Move->PanFoeEnters == R.Fe0 + 1 && R.bFlag && R.TOut > 0.f && FMath::Abs((R.TOut - R.TIn) - (A.TOut - A.TIn)) <= 0.05f && FMath::Abs(R.VPk - A.VPk) <= 0.5f && FMath::Abs(R.KickDeg - A.KickDeg) <= 1.f,
					    TEXT("③ 敵が踏む = 味方と同じ強さ・同じ長さ・同じ向きで加速する"), FString::Printf(TEXT("敵: %s ｜ 味方: %s ｜ 差 = 長さ %.3f 秒・最高 %.2f m/s"), *RunS(1, Fo), *RunS(0, Al), (R.TOut - R.TIn) - (A.TOut - A.TIn), R.VPk - A.VPk));
				}
				else
				{
					Chk(Fo->Move->PanEnters == R.En0 && Fo->Move->PanFoeEnters == R.Fe0 && !R.bFlag && Fo->Move->PanT <= 0.f && R.VPk > 1.f && R.VPk <= A.VIn * 1.05f + 0.3f,
					    TEXT("③ 陰性対照（口 0）: 敵が踏んでも加速しない"), FString::Printf(TEXT("敵: %s ｜ 味方: %s"), *RunS(1, Fo), *RunS(0, Al)));
				}
				PutHome(2); StartRun(Jm, 2); GRi.Dec.Reset(); GRi.Qt82 = -1.f; GRi.DExt82 = 0.f; GRi.DVf82 = -1.f; GRi.DEnv82 = 0.f; GRi.VBorn82 = 0.f; GRi.bAdv82 = false; GRi.Step = 4;
			}
		}
		else if (GRi.Step == 4)
		{
			// 敵のジャマーが踏む → 加速の間に影分身（口 0 = パネルの真ん中を過ぎた所で出す）
			Run(Jm, 2);
			const FRiState::FPan82& R = GRi.P82[2];
			const float X = float(FVector::DotProduct(Jm->GetActorLocation() - GRi.C, Fw)) / 100.f;
			if (GRi.Qt82 < 0.f && ((bAll && R.TIn >= 0.f && Tn >= R.TIn + 0.15f) || (!bAll && X > 0.f))) { GRi.Qt82 = Tn; }
			Jm->Move->bSkillQ = (GRi.Qt82 >= 0.f && Tn < GRi.Qt82 + 0.15f);
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { AXGearCCPawn* Dd = Dw.Get(); if (Dd && Dd->Move && Dd->DecoyOf.Get() == Jm && !GRi.Dec.Contains(Dd)) { GRi.Dec.Add(Dd); GRi.DecT = Tn; if (GRi.Dec.Num() <= 2) { GRi.P082[GRi.Dec.Num()] = Dd->GetActorLocation(); } GRi.P082[0] = Jm->GetActorLocation(); GRi.N82 = FVector2D(Jm->GetActorForwardVector()).GetSafeNormal(); } }
			if (GRi.Dec.Num() >= 2 && !GRi.bAdv82)
			{
				// ④a2: 出た回りの位置から、本体の機首の向きへ何 m 進んだか（本体・分身 2 体）と、入りの蹴りの残りの差
				const AXGearCCPawn* Pq[3] = { Jm, GRi.Dec[0].Get(), GRi.Dec[1].Get() };
				for (int32 k = 0; k < 3; ++k) { if (Pq[k] && Pq[k]->Move) { GRi.Adv82[k] = float(FVector2D::DotProduct(FVector2D(Pq[k]->GetActorLocation() - GRi.P082[k]), GRi.N82)) / 100.f; if (k > 0) { GRi.DExt82 = FMath::Max(GRi.DExt82, FMath::Abs(Pq[k]->Move->ExtT - Jm->Move->ExtT)); } } }
				GRi.bAdv82 = Tn >= GRi.DecT + 0.3f;
				if (Tn <= GRi.DecT) { for (int32 k = 1; k < 3; ++k) { if (Pq[k] && Pq[k]->Move) { GRi.DVf82 = FMath::Max(GRi.DVf82, FMath::Abs(Pq[k]->Move->FwdSpeedMps - Jm->Move->FwdSpeedMps)); GRi.DEnv82 = FMath::Max(GRi.DEnv82, FMath::Abs(Pq[k]->Move->EnvMps - Jm->Move->EnvMps)); } } GRi.VBorn82 = Jm->Move->FwdSpeedMps; }
				// 記録だけ: 生まれてから 0.3 秒の、本体と分身 2 体の 前向きの速さ・頭打ち・加速の残り・蹴りの残り・舵（どの刻みで差が出るかを名指すため）
				FString Ln;
				for (int32 k = 0; k < 3; ++k) { if (Pq[k] && Pq[k]->Move) { const UXGearCCMovement* Mk = Pq[k]->Move; Ln += FString::Printf(TEXT(" ｜ %s 前 %.1f 横 %.1f 頭打ち %.1f 残り %.3f 蹴り %.3f 絞り %.2f 舵 %.2f 押す %d"), k == 0 ? TEXT("本体") : TEXT("分身"), Mk->FwdSpeedMps, Mk->SideSpeedMps, Mk->EnvMps, Mk->PanT, Mk->ExtT, Mk->Throttle, Mk->Steer, Mk->NOthers); } }
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 続き ④a2 +%.3f 秒%s"), Tn - GRi.DecT, *Ln);
			}
			if (GRi.Dec.Num() >= 2 && Tn < GRi.DecT + 0.4f)
			{
				// 分身が出てから 0.4 秒 = 本体も分身も、残りが半分を切る前（その後は、パネルの上に居るかどうかで満へ戻る = 位置の差で、正体の差ではない）
				++GRi.Fr82;
				for (int32 k = 0; k < 2; ++k)
				{
					const AXGearCCPawn* Dd = GRi.Dec[k].Get();
					if (!Dd || !Dd->Move) { continue; }
					GRi.DPan82 = FMath::Max(GRi.DPan82, FMath::Abs(Dd->Move->PanT - Jm->Move->PanT));
					if (((Dd->StatusBits ^ Jm->StatusBits) & 32) != 0) { ++GRi.FlagBad82; }
				}
			}
			if (Tn >= R.T0 + 14.f && GRi.Dec.Num() < 2) { Fail(TEXT("影分身が出ない")); return true; }
			if (GRi.Dec.Num() >= 2 && Tn >= GRi.DecT + 0.4f)
			{
				Chk(GRi.Fr82 > 5 && GRi.DPan82 <= 0.034f && GRi.FlagBad82 <= 2 && (bAll ? (R.TIn >= 0.f && R.bFlag) : (R.TIn < 0.f && !R.bFlag)), TEXT("④a 敵のジャマーが踏んで、その間に影分身を出す = 加速の残りと旗 32 が本体と同じ（口 0 = どれも加速しない）"),
				    FString::Printf(TEXT("比べたフレーム %d・加速の残りの差 最大 %.3f 秒・旗 32 の食い違い %d（分身 2 体の延べ・生まれた回りの 1 フレームまで）・本体: %s"), GRi.Fr82, GRi.DPan82, GRi.FlagBad82, *RunS(2, Jm)));
				// 🔴 進み（m）は書くだけ: 分身は生まれた時から本体と別の向き（± 40°・塞がっていればさらに 55°）へ、向きの差が 70° を越えれば絞り 0.45 で動く作り（docs/78 §5z-17）= 本体と同じ進みにはならない
				Chk(GRi.bAdv82 && GRi.VBorn82 > Jm->Move->VMaxMps * (bAll ? 1.15f : 0.8f) && GRi.DVf82 >= 0.f && GRi.DVf82 <= 1.5f && GRi.DEnv82 <= 1.f && GRi.DExt82 <= 0.034f, TEXT("④a2 影分身が生まれた回りの前向きの速さと頭打ち・入りの蹴りの残りが本体と同じ（陰性対照 = xgear.CCRiDecoyNoCopy 1）"),
				    FString::Printf(TEXT("本体 %.1f m/s・速さの差 最大 %.2f m/s（線 1.5）・頭打ちの差 最大 %.2f m/s（線 1.0）・蹴りの残りの差 最大 %.3f 秒（線 0.034）・写さない口 %d ｜ 参考 = 0.3 秒の前への進み 本体 %.2f m・分身 %.2f・%.2f m（分身は別の向きへ動く作り = 比べない）"), GRi.VBorn82, GRi.DVf82, GRi.DEnv82, GRi.DExt82, XGearCCTestRi::DecoyNoCopy() ? 1 : 0, GRi.Adv82[0], GRi.Adv82[1], GRi.Adv82[2]));
				GRi.T82 = Tn; GRi.Step = 5;
			}
		}
		else if (GRi.Step == 5)
		{
			// 加速の残りが全部 0 になってから、本体と分身 1 体をパネルの上へ並べて置く（同じ回り・横 1.5 m ずつ）
			AXGearCCPawn* D0 = GRi.Dec.Num() > 0 ? GRi.Dec[0].Get() : nullptr;
			if (!D0 || !D0->Move) { Fail(TEXT("影分身が居なくなった")); return true; }
			if (Tn >= GRi.T82 + 1.0f && Jm->Move->PanT <= 0.f && D0->Move->PanT <= 0.f)
			{
				Put(Jm, GRi.C + Rt * 150.f, GRi.Yaw); Put(D0, GRi.C - Rt * 150.f, GRi.Yaw);
				GRi.On82[0] = Jm->Move->PanFoeEnters; GRi.On82[1] = D0->Move->PanFoeEnters; GRi.T82 = Tn; GRi.Step = 6;
			}
			else if (Tn >= GRi.T82 + 4.f) { Fail(TEXT("加速の残りが 0 に戻らない")); return true; }
		}
		else if (GRi.Step == 6 && Tn >= GRi.T82 + 0.12f)
		{
			AXGearCCPawn* D0 = GRi.Dec.Num() > 0 ? GRi.Dec[0].Get() : nullptr;
			if (!D0 || !D0->Move) { Fail(TEXT("影分身が居なくなった")); return true; }
			const int32 Nj = Jm->Move->PanFoeEnters - GRi.On82[0], Nd = D0->Move->PanFoeEnters - GRi.On82[1];
			const bool bFj = (Jm->StatusBits & 32) != 0, bFd = (D0->StatusBits & 32) != 0;
			Chk(Nj == (bAll ? 1 : 0) && Nd == Nj && bFj == bAll && bFd == bFj && FMath::Abs(Jm->Move->PanT - D0->Move->PanT) <= 0.034f, TEXT("④b 本体と影分身を敵のパネルの上へ同時に置く = どちらも同じに加速する（口 0 = どちらも加速しない）"),
			    FString::Printf(TEXT("敵の物を踏んだ 本体 +%d・分身 +%d・旗 32 本体 %d・分身 %d・加速の残り %.2f・%.2f 秒"), Nj, Nd, bFj ? 1 : 0, bFd ? 1 : 0, Jm->Move->PanT, D0->Move->PanT));
			PutHome(4);
			// ⑤ 両チーム 3 枚ずつ（0・8・16 m = 置いたチーム / −8・−14・24 m = 相手チーム）
			int32 Rr[5];
			Rr[0] = PlacePan(Sp, 8.f, false); Rr[1] = PlacePan(Sp, 16.f, false); Rr[2] = PlacePan(Fs, -8.f, false); Rr[3] = PlacePan(Fs, -14.f, false); Rr[4] = PlacePan(Fs, 24.f, false);
			PutHome(0); PutHome(3);
			Chk(Rr[0] == 0 && Rr[1] == 0 && Rr[2] == 0 && Rr[3] == 0 && Rr[4] == 0 && PanN(Sp->Team) == 3 && PanN(Fs->Team) == 3, TEXT("⑤a 両チームが 3 枚ずつ置ける"), FString::Printf(TEXT("買えた %d %d %d %d %d・枚数 %d / %d"), Rr[0], Rr[1], Rr[2], Rr[3], Rr[4], PanN(Sp->Team), PanN(Fs->Team)));
			GRi.T82 = Tn; GRi.Step = 7;
		}
		else if (GRi.Step == 9 && Tn < GRi.T82 + 0.8f) { Fs->Move->bRdmUse = (Tn >= GRi.T82 + 0.25f && Tn < GRi.T82 + 0.45f); }   // V を 0.2 秒 押す
		else if (GRi.Step == 7 && Tn >= GRi.T82 + 0.6f)
		{
			const int32 Wn = bAll ? 6 : 3, Wf = bAll ? 3 : 0;
			Chk(Al->Move->NPan == Wn && Al->Move->NPanFoe == Wf && Fo->Move->NPan == Wn && Fo->Move->NPanFoe == Wf, TEXT("⑤b 運動に入る枚数 = 口が入 6 枚（うち敵の物 3）/ 切 = 自分のチームの 3 枚だけ"), FString::Printf(TEXT("味方の機体 %d 枚（敵の物 %d）・敵の機体 %d 枚（敵の物 %d）"), Al->Move->NPan, Al->Move->NPanFoe, Fo->Move->NPan, Fo->Move->NPanFoe));
			Put(Al, GRi.C + Fw * 2400.f, GRi.Yaw); Put(Fo, GRi.C + Fw * 1600.f, GRi.Yaw);
			GRi.On82[0] = Al->Move->PanFoeEnters; GRi.On82[1] = Fo->Move->PanFoeEnters; GRi.T82 = Tn; GRi.Step = 8;
		}
		else if (GRi.Step == 8 && Tn >= GRi.T82 + 0.12f)
		{
			const int32 Na = Al->Move->PanFoeEnters - GRi.On82[0], Nf = Fo->Move->PanFoeEnters - GRi.On82[1], Wk = bAll ? 1 : 0;
			Chk(Na == Wk && Nf == Wk && (Al->Move->PanT > 0.f) == bAll && (Fo->Move->PanT > 0.f) == bAll, TEXT("⑤c 6 枚のうち、並びの後ろの敵のパネルも踏める（口 0 = 踏めない）"), FString::Printf(TEXT("味方の機体が相手の 3 枚目を踏んだ +%d・敵の機体がこちらの 3 枚目を踏んだ +%d（%d）・加速の残り %.2f・%.2f 秒"), Na, Nf, Wk, Al->Move->PanT, Fo->Move->PanT));
			PutHome(1); PutHome(2);
			const int32 R4 = PlacePan(Sp, 11.f, false);
			PutHome(0);
			const FXGearCCField* Fz = PanAt(0.f, Sp->Team);
			Chk(R4 == 0 && PanN(Sp->Team) == 3 && PanN(Fs->Team) == 3 && (bAll ? (Fz && PanelEnding(*Fz) && FMath::Abs(Fz->EndTime - Now() - Tune::PanelArmSec) <= 0.01f) : !Fz) && PanAt(8.f, Sp->Team) && PanAt(11.f, Sp->Team), TEXT("⑤d 4 枚目 = 自分のチームのいちばん古い 1 枚だけが消える（口が入 = 新しい 1 枚が踏めるようになる 0.30 秒後 / 切 = その場。相手チームの 3 枚はそのまま）"), FString::Printf(TEXT("買えた %d・枚数 %d / %d・いちばん古い 1 枚（0 m）が残っている %d（0）"), R4, PanN(Sp->Team), PanN(Fs->Team), PanAt(0.f, Sp->Team) ? 1 : 0));
			// ⑥ 人の道 = 運動の刻みが V を受ける（先読み）→ 規則が確かめて置く。相手チームのサポートが 20 m に
			GRi.On82[0] = RdmPanVN; GRi.On82[1] = PlacePan(Fs, 20.f, true);
			GRi.T82 = Tn; GRi.Step = 9;
		}
		else if (GRi.Step == 9 && Tn >= GRi.T82 + 0.8f)
		{
			Fs->Move->bRdmUse = false;
			const FXGearCCField* Fp = PanAt(20.f, Fs->Team);
			const int32 Want = bAll ? 200 : 100;
			Chk(GRi.On82[1] == 0 && RdmPanVN == GRi.On82[0] + 1 && Fp && int32(Fp->AllyPct) == 200 && int32(Fp->FoePct) == Want && PanN(Fs->Team) == 3, TEXT("⑥ 人の道（運動の刻みが V を受ける = 先読み）で置いた区画も同じ倍率"),
			    FString::Printf(TEXT("買えた %d・刻みの道で置いた %d → %d・区画 %d・味方 %d%%・敵 %d%%（%d）・そのチームの枚数 %d"), GRi.On82[1], GRi.On82[0], RdmPanVN, Fp ? 1 : 0, Fp ? int32(Fp->AllyPct) : -1, Fp ? int32(Fp->FoePct) : -1, Want, PanN(Fs->Team)));
			PutHome(3);
			GRi.T82 = Tn; GRi.Step = 10;
		}
		else if (GRi.Step == 10 && Tn >= GRi.T82 + 1.4f)
		{
			// ⑦ 加速の残りが全部 0 になってから、もう 1 枚（−3 m）= いちばん古い 8 m の板が終わる。その瞬間に 1 機・終わった後にもう 1 機を、8 m の板だけが在る所（6.5 m）へ置く（口が切 = 板はその場で消える = どちらも味方の機体で）
			const int32 R7 = PlacePan(Sp, -3.f, false);
			PutHome(0);
			if (bAll) { Put(Fo, GRi.C + Fw * 650.f, GRi.Yaw); }
			GRi.Cap82[0] = (bAll ? Fo : Al)->Move->PanEnters; GRi.Cap82[2] = R7; GRi.T82 = Tn; GRi.Step = 11;
		}
		else if (GRi.Step == 11 && !bAll && Tn >= GRi.T82 + 0.04f && Tn < GRi.T82 + 0.10f) { Put(Al, GRi.C + Fw * 650.f, GRi.Yaw); }   // 口が切 = その場で消える。同じ回りに置くと、機体の運動がまだ前の一覧で踏む = 0.04 秒後に置く
		else if (GRi.Step == 11 && Tn >= GRi.T82 + 0.15f)
		{
			AXGearCCPawn* Pa = bAll ? Fo : Al;
			GRi.Cap82[0] = Pa->Move->PanEnters - GRi.Cap82[0];
			PutHome(bAll ? 2 : 1); GRi.Step = 12;
		}
		else if (GRi.Step == 12 && Tn >= GRi.T82 + 0.40f)
		{
			AXGearCCPawn* Pb = bAll ? Jm : Al;
			Put(Pb, GRi.C + Fw * 650.f, GRi.Yaw); GRi.Cap82[1] = Pb->Move->PanEnters; GRi.Step = 13;
		}
		else if (GRi.Step == 13 && Tn >= GRi.T82 + 0.95f)
		{
			const int32 Nb = (bAll ? Jm : Al)->Move->PanEnters - GRi.Cap82[1];
			int32 Raw = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7 && int32(Fd.Team) == Sp->Team) { ++Raw; } }
			Chk(GRi.Cap82[2] == 0 && GRi.Cap82[0] == (bAll ? 1 : 0) && Nb == 0 && Raw == 3 && !PanAt(8.f, Sp->Team), TEXT("⑦ 4 枚目で消える板 = 終わりの時刻までは踏める・その後は踏めない・並びからも外れる（口が切 = その場で消える）"),
			    FString::Printf(TEXT("買えた %d・置いた瞬間に踏んだ機体の加速 +%d（%d）・0.40 秒後に踏んだ機体の加速 +%d（0）・0.95 秒後の並びの枚数 %d（3）"), GRi.Cap82[2], GRi.Cap82[0], bAll ? 1 : 0, Nb, Raw));
			PutHome(1); PutHome(2); PutHome(4);
			End(bAll ? TEXT("口が入 = 敵も味方も踏める") : TEXT("陰性対照 = 口が切 = 前の規則"));
		}
		return true;
	}

	// ════ 台本 81 ロール専用アイテム（RI1 段 5a・DESIGN_ri1.md §16.19）════
	//   M[0] A = アサルト（防御崩し）/ M[1] S = サポート（加速パネル・A と同じチーム）/ M[2] E = 相手チーム。買う道は規則の RdmBuy・V は規則の RdmUseV を台本が直に呼ぶ（キーの道は形 A で見る）。
	//   口の 32 が切 = 陰性対照（専用アイテムは「品が無い」・枠 3 に出ない）
	if (Mode == 81)
	{
		auto Chk = [&](bool bOk, const TCHAR* What, const FString& Val)
		{
			if (bOk) { ++GRi.ShOk; } else { ++GRi.ShNg; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 81 %s %s ｜ %s"), T, bOk ? TEXT("✅") : TEXT("❌"), What, *Val);
		};
		auto Eq = [](float A, float B, float Tol) { return FMath::Abs(A - B) <= Tol; };
		if (GRi.Step == 0)
		{
			if (T < 4.f) { return true; }
			AXGearCCPawn* A = Pick(0, -1, {});
			if (!A) { Fail(TEXT("アサルトの bot が居ない")); return true; }
			AXGearCCPawn* Sp = Pick(2, A->Team, { A });
			if (!Sp) { Fail(TEXT("同じチームのサポートの bot が居ない")); return true; }
			AXGearCCPawn* E = nullptr;
			E = Pick(3, 1 - A->Team, { A, Sp });
			if (!E) { Fail(TEXT("相手チームのオペレーターの bot が居ない")); return true; }
			AXGearCCPawn* Jm = Pick(4, A->Team, { A, Sp });
			AXGearCCPawn* Xx = Pick(-1, E->Team, { E });
			AXGearCCPawn* Df = Pick(1, A->Team, { A, Sp });
			if (!Jm || !Xx || !Df) { Fail(TEXT("同じチームのジャマー・ディフェンダー / 相手チームのもう 1 機 が居ない")); return true; }
			int64 Tr = 0;
			if (!RiTFindSite(W, 8.f, 0.f, 14.f, GRi.C, GRi.Yaw, Tr)) { Fail(TEXT("置く所が見つからない")); return true; }
			AddMon(A, TEXT("アサルト")); AddMon(Sp, TEXT("サポート")); AddMon(E, TEXT("相手（オペレーター）")); AddMon(Jm, TEXT("ジャマー")); AddMon(Xx, TEXT("相手 2")); AddMon(Df, TEXT("ディフェンダー"));
			for (AXGearCCPawn* Pp : { Jm, Xx, Df }) { RdmAddHash(Pp, 200000, false); }
			Put(A, GRi.C, GRi.Yaw);
			Put(Sp, GRi.C + FRotator(0.f, GRi.Yaw + 90.f, 0.f).Vector() * 500.f, GRi.Yaw);
			Put(E, GRi.C + FRotator(0.f, GRi.Yaw, 0.f).Vector() * 1200.f, GRi.Yaw + 180.f);
			for (AXGearCCPawn* Pp : { A, Sp, E }) { RdmAddHash(Pp, 200000, false); }
			GRi.ShT0 = Tn; GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 81（口 %d・値段の組 %d）: アサルト %s・サポート %s・相手 %s を %s に置いた"), T, RRi, RdmCfgV & 1, *Nm(A), *Nm(Sp), *Nm(E), *MapS(GRi.C));
			return true;
		}
		AXGearCCPawn* A = MonP(0); AXGearCCPawn* Sp = MonP(1); AXGearCCPawn* E = MonP(2); AXGearCCPawn* Jm = MonP(3); AXGearCCPawn* Xx = MonP(4); AXGearCCPawn* Df = MonP(5);
		if (!A || !Sp || !E || !Jm || !Xx || !Df || !A->Move || !Sp->Move || !E->Move || !Jm->Move || !Xx->Move || !Df->Move) { Fail(TEXT("台本の機体が居なくなった")); return true; }
		HoldOthers();
		for (AXGearCCPawn* Pp : { A, Sp, E, Jm, Xx, Df }) { if (!Pp->bDead) { Pp->SetDrive(0.f, 0.f, true); Quiet(Pp); } }
		AXGearCCWall* Kw = GRi.Wall.Get();
		// 壁の残っている節（1〜4）を同じ量ずつ削る（相手チームの弾として）
		auto HitNodes = [&](float Amt) { if (!Kw) { return; } for (int32 i = 1; i < AXGearCCWall::NodeN; ++i) { bool bBr = false; Kw->DamageNode(Kw->DebugBox(i), Amt, 1 - Df->Team, bBr); } };
		auto Hp8Min = [&]() -> int32 { int32 Mn = 255; if (Kw) { for (int32 i = 1; i < AXGearCCWall::NodeN; ++i) { Mn = FMath::Min(Mn, int32(Kw->Hp8[i])); } } return Mn; };
		const FVector Fw = FRotator(0.f, GRi.Yaw, 0.f).Vector(), Rt = FRotator(0.f, GRi.Yaw + 90.f, 0.f).Vector();
		auto FieldOf = [&](int32 Kind, const AXGearCCPawn* Ow) -> int32 { for (int32 f = GS->Fields.Num() - 1; f >= 0; --f) { if (int32(GS->Fields[f].Kind) == Kind && FieldOwners.IsValidIndex(f) && FieldOwners[f].Get() == Ow) { return f; } } return INDEX_NONE; };
		auto FieldN = [&](int32 Kind, const AXGearCCPawn* Ow) -> int32 { int32 Nn = 0; for (int32 f = 0; f < GS->Fields.Num(); ++f) { if (int32(GS->Fields[f].Kind) == Kind && FieldOwners.IsValidIndex(f) && FieldOwners[f].Get() == Ow) { ++Nn; } } return Nn; };
		auto SeenBy = [&](int32 Team, const AXGearCCPawn* Who) -> bool { const AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(Team, 0, 1)].Get(); return Ts && Ts->Spotted.ContainsByPredicate([Who](const TObjectPtr<AXGearCCPawn>& V) { return V.Get() == Who; }); };
		const float Tl = Tn - GRi.ShT0;
		const bool bOn32 = (RRi & 48) == 48;
		const int32 PrR = (RdmCfgV & 1) ? 600 : 6000;
		const FXGearCCRdmState& Sa = A->RdmS; const FXGearCCRdmState& Ss = Sp->RdmS; const FXGearCCRdmState& Se = E->RdmS; const FXGearCCRdmState& Sj = Jm->RdmS; const FXGearCCRdmState& Sx = Xx->RdmS; const FXGearCCRdmState& Sd = Df->RdmS;   // 読むだけ
		auto BuyR = [&](AXGearCCPawn* Pp, int32 Item, int32 Fl) -> int32 { return RdmBuy(Pp, Item, Fl); };   // 買う道は規則の 1 本（網の道具が数える行をここに寄せる）
		auto PanN = [&]() -> int32 { int32 Nn = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7 && int32(Fd.Team) == Sp->Team && !PanelEnding(Fd)) { ++Nn; } } return Nn; };
		auto End = [&](const TCHAR* Kind)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 81 まとめ（%s・口 %d・値段の組 %d）: %s ✅ %d / %d ｜ ❌ %d"), T, Kind, RRi, RdmCfgV & 1, GRi.ShNg == 0 ? TEXT("✅") : TEXT("❌"), GRi.ShOk, GRi.ShOk + GRi.ShNg, GRi.ShNg);
			LogRdm(TEXT("台本 81 の終わり"));
			GRi.Step = 99;
		};
		if (GRi.Step == 1 && Tl >= 0.3f)
		{
			if (!bOn32)
			{
				const int32 H0 = Sa.Hash;
				const int32 R0 = BuyR(A, 3, Rdm::BuyNoSlot), R1 = BuyR(Sp, 5, Rdm::BuyNoSlot);
				Chk(R0 == 1 && R1 == 1 && Sa.Hash == H0 && Sa.Slot[2] != 4 && Ss.Slot[2] != 6, TEXT("口 32 が切: 専用アイテムは「品が無い」（払わない・枠 3 に出ない）"), FString::Printf(TEXT("返り %d・%d（1・1）・残高 %d → %d・枠 3 = %d / %d"), R0, R1, H0, Sa.Hash, int32(Sa.Slot[2]), int32(Ss.Slot[2])));
				End(TEXT("陰性対照 = 口の 32 が切"));
				return true;
			}
			Chk(Sa.Slot[2] == 4 && Ss.Slot[2] == 6, TEXT("枠 3 = そのロールの専用アイテム（アサルト = 防御崩し・サポート = 加速パネル）"), FString::Printf(TEXT("枠 3 = %d（4）/ %d（6）"), int32(Sa.Slot[2]), int32(Ss.Slot[2])));
			const int32 Rx = BuyR(A, 5, Rdm::BuyNoSlot);
			Chk(Rx == 1, TEXT("ほかのロールの専用アイテムは買えない（品が無い）"), FString::Printf(TEXT("アサルトが加速パネル: 返り %d（1）"), Rx));
			const int32 H0 = Sa.Hash, U0 = int32(Sa.UseSeq);
			const int32 R0 = BuyR(A, 3, 0);
			Chk(R0 == 0 && Sa.Hash == H0 - PrR && Eq(A->Sk.BreakBuffUntil - Tn, Skill::BreakBuffSec, 0.02f) && Sa.Pouch[0] == 0 && Sa.Slot[2] == 0 && Sa.SlotWas[2] == 4 && uint8(U0 + 1) == Sa.UseSeq && Sa.UseItem == 4,
			    TEXT("防御崩し = 買った瞬間に構え 6 秒（ポーチに入らない・枠 3 が空・持ち主への知らせ）"), FString::Printf(TEXT("返り %d・残高 %d → %d（値段 %d）・構えの残り %.2f 秒（%.0f）・ポーチ %d・枠 3 = %d（前 %d）・知らせ %d → %d（品 %d）"), R0, H0, Sa.Hash, PrR, A->Sk.BreakBuffUntil - Tn, Skill::BreakBuffSec, int32(Sa.Pouch[0]), int32(Sa.Slot[2]), int32(Sa.SlotWas[2]), U0, int32(Sa.UseSeq), int32(Sa.UseItem)));
			const int32 R1 = BuyR(A, 3, 0);
			Chk(R1 == 9, TEXT("空の枠の専用アイテムは買えない（理由 9）"), FString::Printf(TEXT("返り %d（9）"), R1));
			GRi.RdI[0] = int32(A->NetSkill.UseE);
			GRi.Step = 2;
		}
		else if (GRi.Step == 2 && Tl >= 0.8f)
		{
			const bool bTn = (RTune & 128) != 0;
			Chk(((A->StatusBits & 16) != 0) == bTn && int32(A->NetSkill.UseE) == GRi.RdI[0], TEXT("構えの旗（全員に見える在る旗 16）が立つ・技の数え UseE は進まない"), FString::Printf(TEXT("旗 %d（調整の口 128 = %d）・UseE %d → %d"), (A->StatusBits & 16) ? 1 : 0, bTn ? 1 : 0, GRi.RdI[0], int32(A->NetSkill.UseE)));
			Kill(A, E, TEXT("台本 81"));
			const int32 H0 = Sa.Hash;
			const int32 R0 = BuyR(A, 3, Rdm::BuyNoSlot);
			Chk(A->bDead && R0 == 3 && Sa.Hash == H0, TEXT("防御崩し = 倒れている間は買えない（理由 3・払わない）"), FString::Printf(TEXT("倒れている %d・返り %d（3）・残高 %d → %d"), A->bDead ? 1 : 0, R0, H0, Sa.Hash));
			// 加速パネル: 買う → ポーチ → V で置く
			const int32 Hs = Ss.Hash, Q0 = int32(Sp->NetSkill.UseQ), P0 = PanN(), Mk0 = RdmPanN;
			const int32 R2 = BuyR(Sp, 5, 0);
			Chk(R2 == 0 && Ss.Hash == Hs - PrR && Ss.Pouch[0] == 6 && PanN() == P0, TEXT("加速パネル = 買うとポーチへ（まだ置かれない）"), FString::Printf(TEXT("返り %d・残高 %d → %d・ポーチ %d（6）・チームのパネル %d → %d"), R2, Hs, Ss.Hash, int32(Ss.Pouch[0]), P0, PanN()));
			RdmUseV(Sp);
			const FXGearCCField* Fp = nullptr;
			for (int32 f = GS->Fields.Num() - 1; f >= 0; --f) { if (GS->Fields[f].Kind == 7 && FieldOwners.IsValidIndex(f) && FieldOwners[f].Get() == Sp) { Fp = &GS->Fields[f]; break; } }
			const float Dm = Fp ? float(FVector::Dist2D(FVector(Fp->Pos), Sp->GetActorLocation())) / 100.f : -1.f;
			Chk(Fp && Dm >= 0.f && Dm < 0.05f && Ss.Pouch[0] == 0 && Ss.UseVN == 1 && PanN() == P0 + 1 && RdmPanN == Mk0 + 1 && Sp->Move->PanOwnT > 0.f && int32(Sp->NetSkill.UseQ) == Q0,
			    TEXT("V = 足元に加速パネルが 1 枚（区画の種類 7・持ち主 = 本人）・ポーチから消える・置いた本人が踏める・技の数え UseQ は進まない"), FString::Printf(TEXT("区画 %d・足元からの距離 %.2f m・ポーチ %d・V で使った %d・チームのパネル %d → %d・自分で踏める残り %.2f 秒・UseQ %d → %d"), Fp ? 1 : 0, Dm, int32(Ss.Pouch[0]), Ss.UseVN, P0, PanN(), Sp->Move->PanOwnT, Q0, int32(Sp->NetSkill.UseQ)));
			GRi.RdI[1] = P0;
			GRi.Step = 3;
		}
		else if (GRi.Step == 3 && Tl >= 1.3f)
		{
			const bool bPanOn = (RTune & 160) == 160;
			Chk((Sp->Move->PanT > 0.f) == bPanOn, TEXT("置いた本人が、置いた刻みから加速している（加速の残り > 0）"), FString::Printf(TEXT("加速の残り %.2f 秒（調整の口 128 + 32 = %d）"), Sp->Move->PanT, bPanOn ? 1 : 0));
			// 置けない時 = 品はポーチに残る（倒れている = 置けない）
			const int32 R0 = BuyR(Sp, 5, Rdm::BuyNoSlot);
			Kill(Sp, E, TEXT("台本 81"));
			const int32 D0 = Ss.DenyN[6], Pn = PanN();
			RdmUseV(Sp);
			Chk(R0 == 0 && Sp->bDead && Ss.Pouch[0] == 6 && Ss.DenyN[6] == D0 + 1 && PanN() == Pn, TEXT("置けない時（倒れている）= 理由 6・品はポーチに残る・パネルは増えない"), FString::Printf(TEXT("買えた %d・倒れている %d・ポーチ %d（6）・理由 6 の回数 %d → %d・チームのパネル %d → %d"), R0, Sp->bDead ? 1 : 0, int32(Ss.Pouch[0]), D0, Ss.DenyN[6], Pn, PanN()));
			GRi.Step = 4;
		}
		else if (GRi.Step == 4 && !Sp->bDead && !A->bDead && Tl >= 1.5f)
		{
			// 復帰した（出撃点）→ 台本の所へ戻して、残りの 1 枚を置く + 上限（チームで 3 枚）
			Put(Sp, GRi.C + FRotator(0.f, GRi.Yaw + 90.f, 0.f).Vector() * 500.f, GRi.Yaw);
			Put(A, GRi.C, GRi.Yaw);
			GRi.RdT[0] = Tl; GRi.Step = 5;
		}
		else if (GRi.Step == 5 && Tl >= GRi.RdT[0] + 0.3f)
		{
			const int32 Dr0 = TunePanelDrops;
			RdmUseV(Sp);
			int32 Rr[3] = { -1, -1, -1 };
			for (int32 i = 0; i < 3; ++i) { Rr[i] = BuyR(Sp, 5, Rdm::BuyNoSlot); RdmUseV(Sp); }
			Chk(Ss.Pouch[0] == 0 && Rr[0] == 0 && Rr[1] == 0 && Rr[2] == 0 && PanN() == Tune::PanelMax && TunePanelDrops >= Dr0 + 1, TEXT("復帰してから V で置ける・チームで 3 枚まで（古い 1 枚が消える = Q の道と同じ上限）"), FString::Printf(TEXT("ポーチ %d・買えた %d %d %d・チームのパネル %d（%d）・古い 1 枚が消えた回数 %d → %d"), int32(Ss.Pouch[0]), Rr[0], Rr[1], Rr[2], PanN(), Tune::PanelMax, Dr0, TunePanelDrops));
			Chk(Sa.Hash + Sa.Out - Sa.In - Sa.Rig == 0 && Ss.Hash + Ss.Out - Ss.In - Ss.Rig == 0, TEXT("残高の保存の式（残高 = 入り + 足した額 − 払った額）"), FString::Printf(TEXT("アサルト %d・サポート %d（0・0）"), Sa.Hash + Sa.Out - Sa.In - Sa.Rig, Ss.Hash + Ss.Out - Ss.In - Ss.Rig));
			// ---- 監視センサー（オペレーター = 相手チームの E）: 買う → ポーチ → V で置く・1 人 1 つ ----
			Put(E, GRi.C + Fw * 1200.f, GRi.Yaw + 180.f);
			const int32 R0 = BuyR(E, 6, Rdm::BuyNoSlot);
			RdmUseV(E);
			const int32 F0 = FieldOf(10, E);
			const FXGearCCField Fs = GS->Fields.IsValidIndex(F0) ? GS->Fields[F0] : FXGearCCField();
			Chk(R0 == 0 && F0 != INDEX_NONE && Eq(Fs.R, 12.f, 0.01f) && Eq(Fs.EndTime - Tn, 40.f, 0.05f) && int32(Fs.Team) == E->Team && FieldHP.IsValidIndex(F0) && Eq(FieldHP[F0], 200.f, 0.01f) && Se.Pouch[0] == 0 && FVector::Dist2D(FVector(Fs.Pos), E->GetActorLocation()) < 5.f,
			    TEXT("監視センサー = V で足元に区画 10（半径 12 m・40 秒・耐久 200・持ち主 = 本人）"), FString::Printf(TEXT("買えた %d・区画 %d・半径 %.0f・残り %.1f 秒・チーム %d・耐久 %.0f・ポーチ %d"), R0, F0, Fs.R, Fs.EndTime - Tn, int32(Fs.Team), FieldHP.IsValidIndex(F0) ? FieldHP[F0] : -1.f, int32(Se.Pouch[0])));
			const int32 R1 = BuyR(E, 6, Rdm::BuyNoSlot);
			RdmUseV(E);
			Chk(R1 == 0 && FieldN(10, E) == 1 && RdmDepReplaced[1] == 1 && RdmDepPlaced[1] == 2, TEXT("1 人 1 つ = 2 つ目を置くと、前の 1 つが消える"), FString::Printf(TEXT("買えた %d・自分のセンサー %d（1）・置き直しで消えた %d（1）・置いた %d（2）"), R1, FieldN(10, E), RdmDepReplaced[1], RdmDepPlaced[1]));
			// 弾の球（置いた点の上 0.8 m・半径 0.9 m）: 敵の弾は止まる・味方の弾は素通り・横を通る弾は当たらない
			const int32 F1 = FieldOf(10, E);
			const FVector Bc = (GS->Fields.IsValidIndex(F1) ? FVector(GS->Fields[F1].Pos) : FVector::ZeroVector) + FVector(0.f, 0.f, Rdm::DeployBallUpM * 100.f);
			FVector Bf = Bc + Fw * 600.f, Ba = Bc + Fw * 600.f, Bs = Bc + Fw * 600.f + Rt * 200.f;
			const int32 Hf = RdmDeployBallHit(Bc - Fw * 600.f, Bf, 1 - E->Team), Ha = RdmDeployBallHit(Bc - Fw * 600.f, Ba, E->Team), Hs = RdmDeployBallHit(Bc - Fw * 600.f + Rt * 200.f, Bs, 1 - E->Team);
			Chk(Hf == F1 && F1 != INDEX_NONE && Eq(float(FVector::Dist(Bf, Bc)), Rdm::DeployBallRM * 100.f, 1.f) && Ha == INDEX_NONE && Hs == INDEX_NONE, TEXT("弾の球: 敵チームの弾は球の面で止まる・味方の弾は素通り・2 m 横の弾は当たらない"), FString::Printf(TEXT("敵の弾 %d（区画 %d）・止まった点から中心 %.0f cm（%.0f）・味方の弾 %d（-1）・横の弾 %d（-1）"), Hf, F1, float(FVector::Dist(Bf, Bc)), Rdm::DeployBallRM * 100.f, Ha, Hs));
			// 敵（A）をセンサーの内へ・置いた本人を倒す（見通しで見る味方を減らす・置いた本人が倒れても残る）
			Put(A, GRi.C + Fw * 1200.f + Rt * 400.f, GRi.Yaw);
			Put(Jm, GRi.C + Fw * 1200.f - Rt * 400.f, GRi.Yaw);   // 置いた側から見た敵のジャマーも内へ（透明の手に使う）
			Put(Sp, GRi.C - Fw * 800.f - Rt * 500.f, GRi.Yaw);    // センサーから 20 m より遠く = 範囲の外
			Kill(E, A, TEXT("台本 81"));
			GRi.RdI[2] = RdmSenSeenN; GRi.RdT[1] = Tl; GRi.Step = 6;
		}
		else if (GRi.Step == 6 && Tl >= GRi.RdT[1] + 0.7f)
		{
			const int32 F1 = FieldOf(10, E);
			Chk(E->bDead && F1 != INDEX_NONE && SeenBy(E->Team, A) && RdmSenSeenN > GRi.RdI[2], TEXT("センサーが範囲の内の敵を映す（置いた本人が倒れても残る・見通しで決まらなかった回りに、センサーの枝が決めた）"), FString::Printf(TEXT("置いた本人が倒れている %d・区画 %d・味方だけの器に敵が居る %d・センサーだけで映した延べ %d → %d"), E->bDead ? 1 : 0, F1, SeenBy(E->Team, A) ? 1 : 0, GRi.RdI[2], RdmSenSeenN));
			{
				// 透明の敵は映らない（同じ機体・同じ位置で、透明の旗だけを立てて同じ関数を呼ぶ = 旗はすぐ戻す）
				const bool bPlain = RdmSensorSees(E->Team, Jm);
				const uint8 Ab = Jm->AltBits;
				Jm->AltBits = uint8(Ab | 1);
				const bool bCl = RdmSensorSees(E->Team, Jm);
				Jm->AltBits = Ab;
				const bool bOwn = RdmSensorSees(A->Team, Jm), bFar = RdmSensorSees(E->Team, Sp);
				Chk(bPlain && !bCl && !bOwn && !bFar, TEXT("センサー: 透明でない敵は映る・透明の敵は映らない・置いた側でないチームのセンサーには数えない・範囲の外の敵は映らない"), FString::Printf(TEXT("透明でない %d（1）・透明 %d（0）・相手チームの目で %d（0）・範囲の外 %d（0）"), bPlain ? 1 : 0, bCl ? 1 : 0, bOwn ? 1 : 0, bFar ? 1 : 0));
			}
			// 弾で壊れる（耐久 200 = 120 を 2 回）
			RdmDeployDamage(F1, 120.f);
			const bool bStill = FieldOf(10, E) != INDEX_NONE;
			RdmDeployDamage(FieldOf(10, E), 120.f);
			Chk(bStill && FieldOf(10, E) == INDEX_NONE && RdmDepBroken[1] == 1, TEXT("耐久 200: 120 では残る・もう 120 で壊れる"), FString::Printf(TEXT("1 回目の後に残っている %d・2 回目の後の区画 %d（-1）・壊れた %d（1）"), bStill ? 1 : 0, FieldOf(10, E), RdmDepBroken[1]));
			GRi.RdI[3] = RdmSenSeenN;
			// ---- ノイズビーコン（ジャマー = A のチーム）: 相手チームの Xx を内へ ----
			Put(Jm, GRi.C - Fw * 800.f, GRi.Yaw);
			GRi.RdT[2] = Tl; GRi.Step = 7;
		}
		else if (GRi.Step == 7 && Tl >= GRi.RdT[2] + 0.2f)
		{
			const int32 R0 = BuyR(Jm, 7, Rdm::BuyNoSlot);
			{
				// 🔴 段 5b A-5（docs/100 §20 の ④）: 透明の間は置けない = V は理由 12・品はポーチに残る・区画は増えない。透明の旗（サーバーの欄 AltBits の 1）を台本が一瞬 立てて戻す
				const FXGearCCRdmState& Sq = Jm->RdmS;
				const uint8 Dj = Sq.Deny, Pj = Sq.Pouch[0]; const uint8 Alt0 = Jm->AltBits;
				Jm->AltBits = uint8(Alt0 | 1);
				RdmUseV(Jm);
				const bool bNoField = (FieldOf(9, Jm) == INDEX_NONE);
				Jm->AltBits = Alt0;
				Chk(R0 == 0 && bNoField && uint8(Dj + 1) == Sq.Deny && Sq.DenyWhy == 12 && Sq.Pouch[0] == Pj && Pj == 8, TEXT("透明の間はノイズビーコンを置けない（理由 12・品はポーチに残る・区画は増えない）"),
				    FString::Printf(TEXT("買えた %d・区画が無い %d・退けた回数 %d → %d・理由 %d（12）・ポーチの頭 %d → %d（8 のまま）"), R0, bNoField ? 1 : 0, int32(Dj), int32(Sq.Deny), int32(Sq.DenyWhy), int32(Pj), int32(Sq.Pouch[0])));
			}
			RdmUseV(Jm);
			const int32 F0 = FieldOf(9, Jm);
			const FXGearCCField Fb = GS->Fields.IsValidIndex(F0) ? GS->Fields[F0] : FXGearCCField();
			Chk(R0 == 0 && F0 != INDEX_NONE && Eq(Fb.R, 15.f, 0.01f) && Eq(Fb.EndTime - Tn, 20.f, 0.05f) && FieldHP.IsValidIndex(F0) && Eq(FieldHP[F0], 300.f, 0.01f) && int32(Fb.Team) == Jm->Team, TEXT("ノイズビーコン = V で足元に区画 9（半径 15 m・20 秒・耐久 300）"), FString::Printf(TEXT("買えた %d・区画 %d・半径 %.0f・残り %.1f 秒・耐久 %.0f・チーム %d"), R0, F0, Fb.R, Fb.EndTime - Tn, FieldHP.IsValidIndex(F0) ? FieldHP[F0] : -1.f, int32(Fb.Team)));
			Put(Xx, GRi.C - Fw * 800.f + Rt * 500.f, GRi.Yaw);   // ビーコンから 5 m = 内
			Put(Sp, GRi.C - Fw * 800.f - Rt * 500.f, GRi.Yaw);   // 置いた側の味方も 5 m = 内（立たないはず）
			GRi.RdT[3] = Tl; GRi.Step = 8;
		}
		else if (GRi.Step == 8 && Tl >= GRi.RdT[3] + 0.3f)
		{
			Chk(Sx.bJam && (Xx->NetSkill.RdmFx & 4) != 0 && !Ss.bJam && (Sp->NetSkill.RdmFx & 4) == 0 && !Sj.bJam && Sx.JamSec > 0.f, TEXT("ノイズの中の敵 = 持ち主だけの欄のビット 4 が立つ（置いた側の味方と本人には立たない）"), FString::Printf(TEXT("敵: 控え %d・欄 %d ｜ 置いた側の味方: 控え %d・欄 %d ｜ 本人 %d ｜ 中に居た秒 %.2f"), Sx.bJam ? 1 : 0, int32(Xx->NetSkill.RdmFx), Ss.bJam ? 1 : 0, int32(Sp->NetSkill.RdmFx), Sj.bJam ? 1 : 0, Sx.JamSec));
			Put(Xx, GRi.C + Fw * 1200.f, GRi.Yaw);   // ビーコンから 20 m = 外
			GRi.RdT[4] = Tl; GRi.Step = 9;
		}
		else if (GRi.Step == 9 && Tl >= GRi.RdT[4] + 0.3f)
		{
			Chk(!Sx.bJam && (Xx->NetSkill.RdmFx & 4) == 0, TEXT("範囲の外へ出た = ビットが消える"), FString::Printf(TEXT("控え %d・欄 %d"), Sx.bJam ? 1 : 0, int32(Xx->NetSkill.RdmFx)));
			Put(Xx, GRi.C - Fw * 800.f + Rt * 500.f, GRi.Yaw);
			GRi.RdT[5] = Tl; GRi.Step = 10;
		}
		else if (GRi.Step == 10 && Tl >= GRi.RdT[5] + 0.3f)
		{
			const bool bIn = Sx.bJam;
			Kill(Xx, A, TEXT("台本 81"));
			GRi.RdI[4] = bIn ? 1 : 0; GRi.RdT[6] = Tl; GRi.Step = 11;
		}
		else if (GRi.Step == 11 && Tl >= GRi.RdT[6] + 0.3f)
		{
			Chk(GRi.RdI[4] == 1 && Xx->bDead && !Sx.bJam && (Xx->NetSkill.RdmFx & 4) == 0, TEXT("中で倒れた = ビットが消える（倒れている機体には立たない）"), FString::Printf(TEXT("倒れる前 %d・倒れている %d・控え %d・欄 %d"), GRi.RdI[4], Xx->bDead ? 1 : 0, Sx.bJam ? 1 : 0, int32(Xx->NetSkill.RdmFx)));
			// ---- 補修キット（ディフェンダー）: 自分の壁を 1 枚（進まない壁・固まる直前）・キットとコンデンサをポーチで待たせる ----
			Put(Df, GRi.C, GRi.Yaw);
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			if (AXGearCCWall* Wl = W->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), GRi.C + Fw * 600.f, FRotator(0.f, GRi.Yaw, 0.f), SP))
			{
				Wl->ServerInit(Df->Team, Tn + 0.05f, Tn + 0.05f + Skill::WallLifeSec, 31);
				Wl->KitOwner = Df;
				GRi.Wall = Wl;
			}
			ShieldGrant(Df, Ri::ShieldMax);
			const int32 Rk = BuyR(Df, 4, Rdm::BuyNoSlot), Rc = BuyR(Df, 0, Rdm::BuyNoSlot);
			Chk(Rk == 0 && Rc == 0 && GRi.Wall.IsValid(), TEXT("補修キットとコンデンサを買えた・自分の壁が 1 枚"), FString::Printf(TEXT("返り %d %d・壁 %d"), Rk, Rc, GRi.Wall.IsValid() ? 1 : 0));
			GRi.RdT[7] = Tl; GRi.Step = 12;
		}
		else if (GRi.Step == 12 && Tl >= GRi.RdT[7] + 0.4f)
		{
			Chk(Kw && Sd.Pouch[0] == 5 && Sd.Pouch[1] == 1 && RdmKitN == 0, TEXT("壁が満 = 補修キットはポーチで待つ（コンデンサもシールドが満で待つ）"), FString::Printf(TEXT("壁 %d・ポーチ %d %d（5 1）・働いた %d（0）"), Kw ? 1 : 0, int32(Sd.Pouch[0]), int32(Sd.Pouch[1]), RdmKitN));
			{
				// 🔴 段 5b A-3（docs/100 §20 の ②）: 補修キットはポーチに 1 つまで = 持っている間は買えない（理由 11・払わない・ポーチは変わらない）
				const int32 Hk = Sd.Hash; const uint8 Dk = Sd.Deny;
				const int32 Rk2 = BuyR(Df, 4, Rdm::BuyNoSlot);
				Chk(Rk2 == 11 && Sd.Hash == Hk && uint8(Dk + 1) == Sd.Deny && Sd.DenyWhy == 11 && Sd.Pouch[0] == 5 && Sd.Pouch[1] == 1 && Sd.Pouch[2] == 0, TEXT("補修キットを持っている間は、もう 1 つ買えない（理由 11・払わない・ポーチは変わらない）"),
				    FString::Printf(TEXT("返り %d（11 のはず）・残高 %d → %d・退けた回数 %d → %d・理由 %d・ポーチ %d %d %d（5 1 0）"), Rk2, Hk, Sd.Hash, int32(Dk), int32(Sd.Deny), int32(Sd.DenyWhy), int32(Sd.Pouch[0]), int32(Sd.Pouch[1]), int32(Sd.Pouch[2])));
			}
			// 節 0 を割る + 残りの 4 枚を 500 ずつ = 残り 2,800 / 満 4,800 = 58 %（割れた節を分母に入れると 2,800 / 6,000 = 47 % = 働いてしまう）
			if (Kw) { bool bBr = false; Kw->DamageNode(Kw->DebugBox(0), Skill::WallNodeHP, 1 - Df->Team, bBr); }
			HitNodes(500.f);
			GRi.RdT[8] = Tl; GRi.Step = 13;
		}
		else if (GRi.Step == 13 && Tl >= GRi.RdT[8] + 0.3f)
		{
			float Hs = 0.f, Ms = 0.f;
			const bool bOwn = RdmKitSum(Df, Hs, Ms);
			Chk(Kw && bOwn && Eq(Hs, 2800.f, 1.f) && Eq(Ms, 4800.f, 1.f) && int32(Kw->Mask) == 30 && Sd.Pouch[0] == 5 && RdmKitN == 0, TEXT("割れた節は分母に入れない = 残り 58 % では働かない（まだポーチ）"), FString::Printf(TEXT("残り %.0f / 満 %.0f（2800 / 4800）・節のビット %d（30）・ポーチ %d（5）・働いた %d（0）"), Hs, Ms, Kw ? int32(Kw->Mask) : -1, int32(Sd.Pouch[0]), RdmKitN));
			// 同じ刻みに 2 つの条件を満たす: 壁をもう 200 ずつ（2,000 / 4,800 = 42 %）+ シールドを 0 に
			HitNodes(200.f);
			AXGearCCPawn* Ey = Pick(-1, 1 - Df->Team, {});
			if (Ey) { Put(Ey, GRi.C - Rt * 1500.f, GRi.Yaw); ApplyDamage(Df, Ri::ShieldMax, Ey, TEXT("台本 81")); }   // 当てる側を拠点の安全地帯の外へ（中からは効かない）   // シールドは満（600）= ちょうど 0 へ（HP は減らない）
			GRi.RdT[10] = Kw ? Kw->EndTime : 0.f;
			GRi.RdI[5] = Hp8Min();
			GRi.RdT[9] = Tl; GRi.Step = 14;
		}
		else if (GRi.Step == 14 && Tl >= GRi.RdT[9] + 0.3f)
		{
			Chk(Kw && RdmKitN == 1 && Hp8Min() == 255 && int32(Kw->Mask) == 30 && Eq(Kw->EndTime - GRi.RdT[10], 5.f, 0.01f) && Eq(Kw->KitExtSec, 5.f, 0.01f) && GRi.RdI[5] < 255,
			    TEXT("補修キットが働く = 残っている節が満へ・割れた節は戻らない・終わりの時刻 +5 秒"), FString::Printf(TEXT("働いた %d（1）・節の段のいちばん低い物 %d → %d（255）・節のビット %d（30）・終わり %+.2f 秒（+5）・延ばした合計 %.1f"), RdmKitN, GRi.RdI[5], Hp8Min(), Kw ? int32(Kw->Mask) : -1, Kw ? Kw->EndTime - GRi.RdT[10] : 0.f, Kw ? Kw->KitExtSec : 0.f));
			Chk(Sd.Pouch[0] == 0 && Sd.Pouch[1] == 0 && Sd.UsedN[Rdm::IndexOf(0)] == 1 && Sd.UsedN[Rdm::IndexOf(4)] == 1, TEXT("同じ刻みに条件を満たしたコンデンサは、キットの 0.8 秒の間を待たない（効果の類が別）"), FString::Printf(TEXT("0.3 秒後のポーチ %d %d（0 0）・使った回数 コンデンサ %d・キット %d（1・1）"), int32(Sd.Pouch[0]), int32(Sd.Pouch[1]), int32(Sd.UsedN[Rdm::IndexOf(0)]), int32(Sd.UsedN[Rdm::IndexOf(4)])));
			// 2 つ目: +5 秒（合計 10）
			BuyR(Df, 4, Rdm::BuyNoSlot);
			HitNodes(700.f);
			GRi.RdT[7] = Tl; GRi.Step = 15;
		}
		else if (GRi.Step == 15 && Tl >= GRi.RdT[7] + 1.0f)
		{
			const bool bOk2 = Kw && RdmKitN == 2 && Eq(Kw->EndTime - GRi.RdT[10], 10.f, 0.01f);
			// 3 つ目: 耐久は戻る・秒は延びない（1 つの壁につき合計 10 秒まで）
			BuyR(Df, 4, Rdm::BuyNoSlot);
			HitNodes(700.f);
			GRi.RdI[6] = bOk2 ? 1 : 0; GRi.RdT[8] = Tl; GRi.Step = 16;
		}
		else if (GRi.Step == 16 && Tl >= GRi.RdT[8] + 1.0f && Tn >= Df->Sk.CanopyReadyAt)   // 天蓋の再使用の待ちが残っていれば明けるまで待つ（壁は +18 秒まで在る）
		{
			Chk(Kw && GRi.RdI[6] == 1 && RdmKitN == 3 && Hp8Min() == 255 && Eq(Kw->EndTime - GRi.RdT[10], 10.f, 0.01f) && Eq(Kw->KitExtSec, 10.f, 0.01f), TEXT("2 つ目で合計 +10 秒・3 つ目は耐久だけ戻る（1 つの壁につき合計 10 秒まで）"), FString::Printf(TEXT("2 つ目の後 %d・働いた %d（3）・節の段 %d（255）・終わり %+.2f 秒（+10）・延ばした合計 %.1f（10）"), GRi.RdI[6], RdmKitN, Hp8Min(), Kw ? Kw->EndTime - GRi.RdT[10] : 0.f, Kw ? Kw->KitExtSec : 0.f));
			// 天蓋: 本物の道で出す（E の押し）→ キットをもう 1 つ → 壁 2,000 / 4,800 + 天蓋 1,100 / 1,500 = 3,100 / 6,300 = 49 %
			TickDefenderFields(Df, true, 2);
			const int32 Fd0 = FieldOf(3, Df);
			BuyR(Df, 4, Rdm::BuyNoSlot);
			HitNodes(700.f);
			if (FieldHP.IsValidIndex(Fd0)) { FieldHP[Fd0] -= 400.f; }
			GRi.RdT[11] = GS->Fields.IsValidIndex(Fd0) ? GS->Fields[Fd0].EndTime : 0.f;
			GRi.RdI[7] = Fd0;
			GRi.RdT[9] = Tl; GRi.Step = 17;
		}
		else if (GRi.Step == 17 && Tl >= GRi.RdT[9] + 1.0f)
		{
			const int32 Fd0 = FieldOf(3, Df);
			const float De = GS->Fields.IsValidIndex(Fd0) ? GS->Fields[Fd0].EndTime : 0.f;
			Chk(GRi.RdI[7] != INDEX_NONE && Fd0 != INDEX_NONE && RdmKitN == 4 && RdmKitDomes == 1 && FieldHP.IsValidIndex(Fd0) && Eq(FieldHP[Fd0], Skill::CanopyHP, 0.01f) && Eq(De - GRi.RdT[11], 5.f, 0.01f) && Eq(Df->Sk.KitDomeExt, 5.f, 0.01f) && Kw && Eq(Kw->EndTime - GRi.RdT[10], 10.f, 0.01f) && Hp8Min() == 255,
			    TEXT("天蓋も直る = 耐久が満へ・終わりの時刻 +5 秒（壁は耐久だけ = もう延びない）"), FString::Printf(TEXT("天蓋の区画 %d → %d・働いた %d（4）・直した天蓋 %d（1）・天蓋の耐久 %.0f（1500）・天蓋の終わり %+.2f 秒（+5）・天蓋を延ばした合計 %.1f・壁の終わり %+.2f（+10）・節の段 %d"),
			    GRi.RdI[7], Fd0, RdmKitN, RdmKitDomes, FieldHP.IsValidIndex(Fd0) ? FieldHP[Fd0] : -1.f, De - GRi.RdT[11], Df->Sk.KitDomeExt, Kw ? Kw->EndTime - GRi.RdT[10] : 0.f, Hp8Min()));
			GRi.RdT[7] = Tl; GRi.Step = 18;
		}
		else if (GRi.Step == 18 && Tl >= GRi.RdT[7] + 4.5f)
		{
			const int32 Fd0 = FieldOf(3, Df);
			const float Org = GRi.RdT[11];
			Chk(Fd0 != INDEX_NONE && Tn > Org + 0.2f && Tn < Org + 5.f, TEXT("天蓋が、元の終わりの時刻を過ぎても在る（延びた 5 秒の内）"), FString::Printf(TEXT("区画 %d・元の終わりから %+.2f 秒"), Fd0, Tn - Org));
			GRi.RdT[8] = Tl; GRi.Step = 19;
		}
		else if (GRi.Step == 19 && Tl >= GRi.RdT[8] + 5.1f)
		{
			// 延びた終わりの時刻の後 = 寿命で消えた（手元の「割れた」の計器は [CC-FX2] の行で読む = 既定で 0・壊す口 23 で 1）
			Chk(FieldOf(3, Df) == INDEX_NONE && Tn > GRi.RdT[11] + 5.f, TEXT("天蓋が寿命で消えた（延びた終わりの時刻の後）"), FString::Printf(TEXT("区画 %d（-1）・元の終わりから %+.2f 秒"), FieldOf(3, Df), Tn - GRi.RdT[11]));
			Put(Sp, GRi.C - Fw * 800.f, GRi.Yaw);   // ジャマーがビーコンを置けた所（床が在る・置ける）
			Put(E, GRi.C - Rt * 1500.f, GRi.Yaw);   // 当てる側は拠点の安全地帯の外
			ShieldGrant(Sp, Ri::ShieldMax);
			GRi.RdT[8] = Tl; GRi.Step = 20;
		}
		else if (GRi.Step == 20 && Tl >= GRi.RdT[8] + 0.6f)
		{
			// 🔴 段 5a D（試しの品 62・63 が見ていた事を本物の V の品で）
			const int32 N0 = (Ss.Pouch[0] != 0 ? 1 : 0) + (Ss.Pouch[1] != 0 ? 1 : 0) + (Ss.Pouch[2] != 0 ? 1 : 0);
			const int32 R0 = BuyR(Sp, 5, Rdm::BuyNoSlot), R1 = BuyR(Sp, 5, Rdm::BuyNoSlot), R2 = BuyR(Sp, 5, Rdm::BuyNoSlot);
			const int32 H0 = Ss.Hash, D5 = Ss.DenyN[5];
			const int32 R3 = BuyR(Sp, 5, Rdm::BuyNoSlot);
			Chk(N0 == 0 && !Sp->bDead && R0 == 0 && R1 == 0 && R2 == 0 && R3 == 5 && Ss.Pouch[0] == 6 && Ss.Pouch[1] == 6 && Ss.Pouch[2] == 6 && Ss.Hash == H0 && Ss.DenyN[5] == D5 + 1, TEXT("V の品もポーチが埋まっていれば買えない（理由 5・払わない）"),
			    FString::Printf(TEXT("始めのポーチ %d 個・倒れている %d・返り %d %d %d %d（0 0 0 5）・ポーチ %d %d %d（6 6 6）・残高 %d → %d・理由 5 の回数 %d → %d"), N0, Sp->bDead ? 1 : 0, R0, R1, R2, R3, int32(Ss.Pouch[0]), int32(Ss.Pouch[1]), int32(Ss.Pouch[2]), H0, Ss.Hash, D5, Ss.DenyN[5]));
			Chk(Sa.Slot[2] == 4 && Ss.Slot[2] == 6, TEXT("枠 3 = 買った 5 秒の後に、同じ専用アイテムが戻っている（並びが 1 品の枠）"), FString::Printf(TEXT("アサルトの枠 3 = %d（4）・サポートの枠 3 = %d（6）"), int32(Sa.Slot[2]), int32(Ss.Slot[2])));
			const int32 Uv = Ss.UseVN, Pm = RdmPanN;
			RdmUseV(Sp);
			Chk(Ss.UseVN == Uv + 1 && RdmPanN == Pm + 1 && Ss.Pouch[0] == 6 && Ss.Pouch[1] == 6 && Ss.Pouch[2] == 0, TEXT("V = 1 回に 1 つ（いちばん古い V の品）・残りは左へ詰まる"),
			    FString::Printf(TEXT("V で使った %d → %d・品のパネル %d → %d・ポーチ %d %d %d（6 6 0）・置ける %d（飛んでいる %d・降りている %d）"), Uv, Ss.UseVN, Pm, RdmPanN, int32(Ss.Pouch[0]), int32(Ss.Pouch[1]), int32(Ss.Pouch[2]), RdmCanPlace(Sp) ? 1 : 0, Sp->Move->bFlying ? 1 : 0, Sp->Move->bDropping ? 1 : 0));
			const int32 Au = Ss.AutoN;
			const int32 R4 = BuyR(Sp, 0, Rdm::BuyNoSlot);
			Chk(R4 == 0 && Ss.Pouch[2] == 1 && Ss.AutoN == Au, TEXT("シールドが満 = コンデンサはポーチで待つ（前に V の品が 2 つ）"), FString::Printf(TEXT("返り %d・ポーチ %d %d %d（6 6 1）・自動で働いた %d → %d"), R4, int32(Ss.Pouch[0]), int32(Ss.Pouch[1]), int32(Ss.Pouch[2]), Au, Ss.AutoN));
			ApplyDamage(Sp, 300.f, E, TEXT("台本 81"));   // シールド 600 → 300 = コンデンサの条件（≤ 540）を満たす
			GRi.RdI[1] = Ss.AutoN; GRi.RdT[8] = Tl; GRi.Step = 21;
		}
		else if (GRi.Step == 21 && Tl >= GRi.RdT[8] + 0.4f)
		{
			Chk(Ss.AutoN == GRi.RdI[1] + 1 && Ss.Pouch[0] == 6 && Ss.Pouch[1] == 6 && Ss.Pouch[2] == 0 && Ss.UsedN[FMath::Clamp(Rdm::IndexOf(0), 0, 11)] >= 1, TEXT("前に V の品が在っても、後ろのコンデンサが働く（先の品が後ろの品を止めない）"),
			    FString::Printf(TEXT("自動で働いた %d → %d・ポーチ %d %d %d（6 6 0 = V の品 2 つは残る）"), GRi.RdI[1], Ss.AutoN, int32(Ss.Pouch[0]), int32(Ss.Pouch[1]), int32(Ss.Pouch[2])));
			End(TEXT("口の 32 が入"));
		}
		return true;
	}

	// ════ 台本 70 オーバードライブ（アサルトの E）════
	//   4.0 撃ち始め（最後まで押し続ける）/ 6.0 封印 1.0 秒 / 6.3 E（封印 = 退ける）/ 8.0 E（1 回目）/ 1 回目 + 13.0 E（再使用 = 退ける）/ + 14.1 E（2 回目）
	//   弾 = ShotsFired の増え（台本の機体のほかは撃たない）。前のフレームの TickCombat が撃った弾を、そのフレームの時刻の相（ふつう / 効き目 / 過熱）へ足す
	// ════ 台本 80 ストア（RI1 段 4・DESIGN_ri1.md §16.17 E・§16.9 の段 4 の行）════
	//   M[0] A = 買う側（アサルト）/ M[1] E = 当てる側（相手チーム）。買う道は規則の RdmBuy を台本が直に呼ぶ（人の長押しと同じ関数。0.8 秒の数えは形 A のゲートで見る）+ 「長押しが満ちた」形（RdmHoldN = 96）を 3 回。
	//   当たりは規則のダメージの口・倒すのは規則の Kill。口の 16 が切 = 陰性対照（買えない・入りが無い）/ 口の 8 が切 = シールドの品は「品が無い」/ 試しの行（xgear.CCRdmTest 1）= V と「倒れている間は買えない」
	//   壊す口 xgear.CCRdmBug 1〜6 = 決まった行が ❌ になる事を見る
	//   🔴 段 4b（DESIGN_ri1.md §16.18）: 効き目とポーチの手は「枠を見ない」で買う（Flags 2）/ 枠の手（段 34〜37）は「枠を通る」で買う（Flags 0 = 人の長押しと同じ道）
	//      B-2 順位を問わない（段 12〜18）・B-1 砂時計 = 買った瞬間に消費・効果が残る（段 21・24・240・26）・B-4 枠の 5 秒（段 34〜37）。壊す口 7〜12
	//   🔴 段 5a（DESIGN_ri1.md §16.19 B・docs/100 §19 の 1）: 枠の手（段 34〜46）= 枠ごとの並び。枠 1 コンデンサ（5 秒おきに続けて買える）/ 枠 2 メガ → 砂時計 → メガ → メガ（効果を持っている間は砂時計を飛ばす）→ 効果を使った後に買うと砂時計 / 枠 3 = 試しの行（専用アイテム）。壊す口 12（付け替え）・13・14
	if (Mode == 80)
	{
		auto Chk = [&](bool bOk, const TCHAR* What, const FString& Val)
		{
			if (bOk) { ++GRi.ShOk; } else { ++GRi.ShNg; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 80 %s %s ｜ %s"), T, bOk ? TEXT("✅") : TEXT("❌"), What, *Val);
		};
		auto Eq = [](float A, float B, float Tol) { return FMath::Abs(A - B) <= Tol; };
		auto PK = [](int32 a, int32 b, int32 c) -> uint32 { return uint32(a) | (uint32(b) << 8) | (uint32(c) << 16); };
		if (GRi.Step == 0)
		{
			if (T < 4.f) { return true; }
			AXGearCCPawn* A = Pick(0, -1, {});
			if (!A) { Fail(TEXT("アサルトの bot が居ない")); return true; }
			AXGearCCPawn* E = nullptr;
			for (int32 Rl : { 2, 3, 0, 4, 1 }) { E = Pick(Rl, 1 - A->Team, { A }); if (E) { break; } }
			if (!E) { Fail(TEXT("当てる側の bot（相手チーム）が居ない")); return true; }
			int64 Tr = 0;
			if (!RiTFindSite(W, 6.f, 0.f, 14.f, GRi.C, GRi.Yaw, Tr)) { Fail(TEXT("置く所が見つからない")); return true; }
			AddMon(A, TEXT("買う側")); AddMon(E, TEXT("当てる側"));
			Put(A, GRi.C, GRi.Yaw);
			Put(E, GRi.C + FRotator(0.f, GRi.Yaw, 0.f).Vector() * 1200.f, GRi.Yaw + 180.f);
			GRi.ShT0 = Tn; GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 80（口 %d・値段の組 %d・試しの行 %d）: 買う側 %s・当てる側 %s を %s に置いた"), T, RRi, RdmCfgV & 1, (RdmCfgV & 2) ? 1 : 0, *Nm(A), *Nm(E), *MapS(GRi.C));
			return true;
		}
		AXGearCCPawn* A = MonP(0); AXGearCCPawn* E = MonP(1);
		if (!A || !E || !A->Move || !E->Move) { Fail(TEXT("台本の機体が居なくなった")); return true; }
		HoldOthers();
		if (!A->bDead) { A->SetDrive(0.f, 0.f, true); Quiet(A); }
		if (!E->bDead) { E->SetDrive(0.f, 0.f, true); Quiet(E); }
		const float Tl = Tn - GRi.ShT0;
		const bool bOn16 = (RRi & 16) != 0, bSh = (RRi & 8) != 0, bTest = false;   /* 🔴 段 5a D: 試しの行（62・63）は行ごと消した = この枝は通らない（同じ事は台本 81 が本物の品で見る）*/
		const int32 PrC = (RdmCfgV & 1) ? 300 : 3000, PrM = (RdmCfgV & 1) ? 800 : 8000, PrH = (RdmCfgV & 1) ? 1200 : 12000, PrT = (RdmCfgV & 1) ? 600 : 6000;
		const int32 IdC = 1, IdM = 2, IdH = 3, IdV = 64;   // ポーチの口の値 = 品の番号 + 1
		const FXGearCCRdmState& S = A->RdmS;   // 読むだけ（書くのは規則 = XGearCCRedeem.cpp）
		const FXGearCCNetSkill& N = A->NetSkill;
		auto Pk = [&]() -> uint32 { return PK(S.Pouch[0], S.Pouch[1], S.Pouch[2]); };
		auto Exp = [&]() -> int32 { return GRi.RdBase + Rdm::IncomePerSec * (RdmLastSec - GRi.RdSec0) - GRi.RdSpent; };
		auto Buy = [&](int32 Item, int32 Price) -> int32 { const int32 R = RdmBuy(A, Item, Rdm::BuyNoSlot); if (R == 0) { GRi.RdSpent += Price; } return R; };   // 効き目とポーチの手 = 枠を見ない
		auto BuyS = [&](int32 Item) -> int32 { const int32 R = RdmBuy(A, Item, 0); if (R == 0) { GRi.RdSpent += RdmPrice(Item); } return R; };      // 枠の手 = 枠を通る（人の長押しと同じ道）
		// 🔴 段 5a: 枠ごとの並びの期待（台本が自分で持つ = 規則の式を呼ばない）。枠 1 = コンデンサ（口 8 が入の時）/ 枠 2 = メガコンデンサ（口 8 が入の時）・砂時計 / 枠 3 = 試しの行 2 つ（口が入の時）
		const uint8 IdT = 63;   // 試しの行（買った瞬間）= 品の番号 62 + 1
		uint8 L1[1] = { 0 }, L2[2] = { 0, 0 }, L3[2] = { 0, 0 }; int32 N1 = 0, N2 = 0, N3 = 0;
		if (bSh) { L1[N1++] = 1; L2[N2++] = 2; }   // 🔴 段 5b A-2: 生きている間の枠 2 = メガコンデンサだけ（砂時計は倒れている間だけ = 下の手で見る）
		if (bTest) { L3[N3++] = IdT; L3[N3++] = 64; }
		const uint8 E0[3] = { L1[0], L2[0], L3[0] };   // 始めの枠 = 枠ごとの並びの頭（砂時計の効果は持っていない）
		auto Sh0 = [&]() { ApplyDamage(A, A->ShieldSum(), E, TEXT("台本 80")); };   // シールドを 0 に（コンデンサもメガコンデンサも、買ったその場で働く形にする）
		auto SlIs = [&](uint8 a, uint8 b, uint8 c) -> bool { return S.Slot[0] == a && S.Slot[1] == b && S.Slot[2] == c; };
		// 🔴 段 5b A-2: 「本物の刻み」を数えの関数に直に入れる（台本の機体は bot = 入力は回す役が置く）。It1 = 品の番号 + 1（0 = 買うビットが 0 = 指を離した）
		auto Burst = [&](uint8 It1, int32 Nn) { for (int32 i = 0; i < Nn; ++i) { A->Move->bRdmBuy = It1 != 0; A->Move->RdmItem = It1; A->Move->bStepReal = true; A->Move->RdmCountStep(); } A->Move->bRdmBuy = false; A->Move->RdmItem = 0; };
		auto SlPk = [&](const uint8* V) -> uint32 { return uint32(V[0]) | (uint32(V[1]) << 8) | (uint32(V[2]) << 16); };
		auto SlStr = [&]() -> FString { return FString::Printf(TEXT("枠 %d・%d・%d（前 %d・%d・%d）・欄 %06x・効果 %d / 欄 %d"), int32(S.Slot[0]), int32(S.Slot[1]), int32(S.Slot[2]), int32(S.SlotWas[0]), int32(S.SlotWas[1]), int32(S.SlotWas[2]), N.RdmSlots, int32(S.HgHeld), int32(N.RdmFx)); };
		float HgP0 = 3.f;   // 砂時計の縮める秒（xgear.CCRdmP hglass.0=<値> で差し替えた時は、その値で待つ形を決める）
		if (const IConsoleVariable* Cp = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCRdmP"))) { const FString Sp = Cp->GetString(); const int32 Ix = Sp.Find(TEXT("hglass.0=")); if (Ix >= 0) { HgP0 = FCString::Atof(*Sp.Mid(Ix + 9)); } }
		auto End = [&](const TCHAR* Kind)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 80 まとめ（%s・口 %d・値段の組 %d・試しの行 %d）: %s ✅ %d / %d ｜ ❌ %d"), T, Kind, RRi, RdmCfgV & 1, bTest ? 1 : 0, GRi.ShNg == 0 ? TEXT("✅") : TEXT("❌"), GRi.ShOk, GRi.ShOk + GRi.ShNg, GRi.ShNg);
			LogRdm(TEXT("台本 80 の終わり"));
			GRi.Step = 99;
		};
		if (GRi.Step == 1 && Tl >= 0.3f)
		{
			if (!bOn16)
			{
				// 陰性対照: 口が切 = 入りが無い・買えない（払わずに渡す道でも）・持ち主の欄は 0
				const int32 R0 = RdmBuy(A, 2, Rdm::BuyFree | Rdm::BuyNoSlot);   // 払わない + 枠を見ない（どの道でも渡せない）
				Chk(N.RdmSlots == 0 && (N.RdmFx & 3) == 0 && S.SlotSig == -1 && S.Slot[0] == 0 && S.HgHeld == 0, TEXT("口が切: 枠と効果の欄は 0・枠は置かれない"), SlStr());
				Chk(S.Hash == 0 && S.In == 0, TEXT("口が切: 入りが無い"), FString::Printf(TEXT("残高 %d・入り %d"), S.Hash, S.In));
				Chk(R0 != 0 && Pk() == 0 && S.Seq == 0, TEXT("口が切: 砂時計を渡せない"), FString::Printf(TEXT("返り %d・ポーチ %u・買えた回数 %d"), R0, Pk(), int32(S.Seq)));
				Chk(N.Hash == 0 && N.RdmPouch == 0 && N.RdmSeq == 0 && GS->RdmCfg == 0, TEXT("口が切: 持ち主の欄と値段の組の欄は 0"), FString::Printf(TEXT("残高の欄 %d・ポーチの欄 %u・回数の欄 %d・値段の組の欄 %d"), N.Hash, N.RdmPouch, int32(N.RdmSeq), int32(GS->RdmCfg)));
				End(TEXT("口が切 = 陰性対照"));
				return true;
			}
			Chk(S.Hash == Rdm::IncomePerSec * RdmLastSec && S.In == S.Hash && RdmLastSec >= 4, TEXT("入り = 秒の境目ごとに 50"), FString::Printf(TEXT("残高 %d・入りの和 %d・数えた秒 %d（× 50 = %d）"), S.Hash, S.In, RdmLastSec, Rdm::IncomePerSec * RdmLastSec));
			const int32 H0 = S.Hash; const uint8 D0 = S.Deny;
			const int32 W0 = bSh ? 4 : 10;   // 🔴 段 5b A-2: 生きている間の砂時計は理由 10（足りないより先）= 足りないの手は、口 8 が入ならコンデンサで見る。口 8 が切 = 生きている間に買える品が無い = 砂時計の理由 10 を見る
			const int32 R0 = RdmBuy(A, bSh ? 0 : 2, Rdm::BuyNoSlot);
			Chk(R0 == W0 && S.Hash == H0 && uint8(D0 + 1) == S.Deny && S.DenyWhy == W0 && Pk() == 0, bSh ? TEXT("足りない = 退ける（払わない）") : TEXT("生きている間の砂時計 = 退ける（理由 10・払わない）"), FString::Printf(TEXT("返り %d（%d のはず）・残高 %d → %d・退けた回数 %d → %d・理由 %d"), R0, W0, H0, S.Hash, int32(D0), int32(S.Deny), int32(S.DenyWhy)));
			Chk(GS->RdmCfg == RdmCfgV && RdmPrice(0) == PrC && RdmPrice(1) == PrM && RdmPrice(2) == PrH, TEXT("値段の組"), FString::Printf(TEXT("組 %d（全員に届く欄 %d）: コンデンサ %d・メガコンデンサ %d・砂時計 %d"), RdmCfgV & 1, int32(GS->RdmCfg), RdmPrice(0), RdmPrice(1), RdmPrice(2)));
			RdmAddHash(A, 200000, false);
			GRi.RdBase = S.Hash; GRi.RdSec0 = RdmLastSec; GRi.RdSpent = 0;
			GRi.Step = 2;
		}
		else if (GRi.Step == 2 && Tl >= 0.5f)
		{
			const uint8 Q0 = S.Seq, U0 = S.UseSeq;
			const int32 R0 = Buy(0, PrC);
			if (bSh)
			{
				Chk(R0 == 0 && S.Hash == Exp() && Eq(A->ShieldSum(), 200.f, 0.01f) && Pk() == 0 && uint8(Q0 + 1) == S.Seq && S.Last == IdC && uint8(U0 + 1) == S.UseSeq && S.UseItem == IdC, TEXT("買う → 条件を満たす = その場で使う"),
				    FString::Printf(TEXT("返り %d・残高 %d（%d のはず）・シールド %.0f（200）・ポーチ %u（0）・買えた回数 %d → %d・買えた品 %d・使った回数 %d → %d"), R0, S.Hash, Exp(), A->ShieldSum(), Pk(), int32(Q0), int32(S.Seq), int32(S.Last), int32(U0), int32(S.UseSeq)));
				GRi.Step = 3;
			}
			else
			{
				Chk(R0 == 1 && S.Hash == Exp() && Pk() == 0 && S.Seq == Q0 && S.DenyWhy == 1, TEXT("口 8 が切: コンデンサは「品が無い」（払わない）"), FString::Printf(TEXT("返り %d（1 のはず）・残高 %d（%d）・理由 %d"), R0, S.Hash, Exp(), int32(S.DenyWhy)));
				const int32 R1 = Buy(1, PrM);
				Chk(R1 == 1 && S.Hash == Exp(), TEXT("口 8 が切: メガコンデンサも「品が無い」"), FString::Printf(TEXT("返り %d・残高 %d（%d）"), R1, S.Hash, Exp()));
				GRi.RdT[7] = Tn; GRi.Step = 19;
			}
		}
		else if (GRi.Step == 3 && Tl >= 0.7f)
		{
			const int32 R0 = Buy(1, PrM);
			Chk(R0 == 0 && S.Hash == Exp() && Pk() == PK(IdM, 0, 0) && S.Last == (IdM | 128) && Eq(A->ShieldSum(), 200.f, 0.01f), TEXT("買う → 条件を満たさない = ポーチへ"),
			    FString::Printf(TEXT("返り %d・残高 %d（%d）・ポーチ %u（%u）・買えた品 %d（%d = ポーチへの印つき）・シールド %.0f"), R0, S.Hash, Exp(), Pk(), PK(IdM, 0, 0), int32(S.Last), IdM | 128, A->ShieldSum()));
			GRi.Step = 4;
		}
		else if (GRi.Step == 4 && Tl >= 0.9f)
		{
			const int32 R0 = Buy(1, PrM), R1 = Buy(1, PrM);
			Chk(R0 == 0 && R1 == 0 && Pk() == PK(IdM, IdM, IdM) && S.Hash == Exp(), TEXT("ポーチ 3 つまで入る"), FString::Printf(TEXT("返り %d・%d・ポーチ %u（%u）・残高 %d（%d）"), R0, R1, Pk(), PK(IdM, IdM, IdM), S.Hash, Exp()));
			const int32 R2 = Buy(1, PrM);
			Chk(R2 == 5 && S.Hash == Exp() && Pk() == PK(IdM, IdM, IdM) && S.DenyWhy == 5, TEXT("ポーチが埋まっている = 条件を満たさない品は買えない（払わない）"), FString::Printf(TEXT("返り %d（5 のはず）・残高 %d（%d）・ポーチ %u・理由 %d"), R2, S.Hash, Exp(), Pk(), int32(S.DenyWhy)));
			const int32 R3 = Buy(0, PrC);
			Chk(R3 == 0 && S.Hash == Exp() && Pk() == PK(IdM, IdM, IdM) && Eq(A->ShieldSum(), 400.f, 0.01f), TEXT("ポーチが埋まっていても、条件を満たす品は買ってその場で使える"), FString::Printf(TEXT("返り %d・残高 %d（%d）・シールド %.0f（400）"), R3, S.Hash, Exp(), A->ShieldSum()));
			GRi.Step = 5;
		}
		else if (GRi.Step == 5 && Tl >= 1.1f)
		{
			Chk(N.Hash == S.Hash && N.RdmPouch == PK(IdM, IdM, IdM) && N.RdmSeq == S.Seq && N.RdmLast == IdC && N.RdmDeny == S.Deny && N.RdmDenyWhy == 5 && N.RdmUseSeq == S.UseSeq && N.RdmUseItem == IdC, TEXT("持ち主だけの欄 = 規則の値と同じ"),
			    FString::Printf(TEXT("残高 %d / %d・ポーチ %u / %u・買えた回数 %d / %d・買えた品 %d・退けた回数 %d / %d・理由 %d・使った回数 %d / %d・使った品 %d"), N.Hash, S.Hash, N.RdmPouch, Pk(), int32(N.RdmSeq), int32(S.Seq), int32(N.RdmLast), int32(N.RdmDeny), int32(S.Deny), int32(N.RdmDenyWhy), int32(N.RdmUseSeq), int32(S.UseSeq), int32(N.RdmUseItem)));
			ApplyDamage(A, A->ShieldSum(), E, TEXT("台本 80"));   // シールド 0 = メガコンデンサの条件を満たす → この回りに 1 つ目が働く
			GRi.RdT[0] = Tn; GRi.Step = 6;
		}
		else if (GRi.Step == 6 && Tl >= 1.3f)
		{
			Chk(Eq(A->ShieldSum(), 600.f, 0.01f) && Pk() == PK(IdM, IdM, 0) && S.AutoN == 1 && Eq(S.LastAutoT, GRi.RdT[0], 0.03f), TEXT("ポーチの品が条件を満たした回りに自動で働く"),
			    FString::Printf(TEXT("シールド %.0f（600）・ポーチ %u（%u）・自動で働いた %d・働いた時刻 − 当てた時刻 %.3f 秒"), A->ShieldSum(), Pk(), PK(IdM, IdM, 0), S.AutoN, S.LastAutoT - GRi.RdT[0]));
			GRi.RdT[1] = S.LastAutoT;
			ApplyDamage(A, A->ShieldSum(), E, TEXT("台本 80"));   // また 0 = 2 つ目は、1 つ目から 0.8 秒たつまで待つ
			GRi.Step = 7;
		}
		else if (GRi.Step == 7 && Tl >= 1.6f)
		{
			Chk(Eq(A->ShieldSum(), 0.f, 0.01f) && Pk() == PK(IdM, IdM, 0) && S.AutoN == 1, TEXT("0.8 秒の間: 条件を満たしていても、まだ働かない"), FString::Printf(TEXT("前に働いてから %.2f 秒・シールド %.0f（0）・ポーチ %u・自動で働いた %d（1）"), Tn - GRi.RdT[1], A->ShieldSum(), Pk(), S.AutoN));
			GRi.Step = 8;
		}
		else if (GRi.Step == 8 && Tl >= 2.2f)
		{
			const float Gap = S.LastAutoT - GRi.RdT[1];
			Chk(Eq(A->ShieldSum(), 600.f, 0.01f) && Pk() == PK(IdM, 0, 0) && S.AutoN == 2 && Gap >= Rdm::PouchGapSec - 0.0005f && Gap <= Rdm::PouchGapSec + 0.05f, TEXT("0.8 秒たった回りに次が働く"), FString::Printf(TEXT("間 %.3f 秒（0.80〜0.85）・シールド %.0f・ポーチ %u・自動で働いた %d（2）"), Gap, A->ShieldSum(), Pk(), S.AutoN));
			GRi.RdT[2] = S.LastAutoT;
			const int32 R0 = Buy(0, PrC), R1 = Buy(0, PrC);   // シールド 600 = 条件を満たさない → ポーチ [メガ・コンデンサ・コンデンサ]
			Chk(R0 == 0 && R1 == 0 && Pk() == PK(IdM, IdC, IdC) && S.Hash == Exp(), TEXT("満タンで買ったコンデンサ 2 つはポーチへ（入れた順）"), FString::Printf(TEXT("返り %d・%d・ポーチ %u（%u）・残高 %d（%d）"), R0, R1, Pk(), PK(IdM, IdC, IdC), S.Hash, Exp()));
			ApplyDamage(A, A->ShieldSum(), E, TEXT("台本 80"));   // 0 = 3 つとも条件を満たす → 先頭（メガ）が先
			GRi.Step = 9;
		}
		else if (GRi.Step == 9 && Tl >= 3.0f)
		{
			Chk(Eq(A->ShieldSum(), 600.f, 0.01f) && Pk() == PK(IdC, IdC, 0) && S.AutoN == 3, TEXT("3 つとも条件を満たした時 = 入れた順の先頭が働く"), FString::Printf(TEXT("シールド %.0f（600 = メガ・200 ならコンデンサが先）・ポーチ %u（%u）・自動で働いた %d（3）"), A->ShieldSum(), Pk(), PK(IdC, IdC, 0), S.AutoN));
			GRi.RdT[3] = S.LastAutoT;
			ApplyDamage(A, A->ShieldSum(), E, TEXT("台本 80"));
			GRi.Step = 10;
		}
		else if (GRi.Step == 10 && Tl >= 3.9f)
		{
			Chk(Eq(A->ShieldSum(), 200.f, 0.01f) && Pk() == PK(IdC, 0, 0) && S.AutoN == 4, TEXT("1 つずつ: 1 つ目のコンデンサだけが働いた"), FString::Printf(TEXT("前から %.3f 秒・シールド %.0f（200）・ポーチ %u・自動で働いた %d（4）"), S.LastAutoT - GRi.RdT[3], A->ShieldSum(), Pk(), S.AutoN));
			GRi.RdT[4] = S.LastAutoT;
			GRi.Step = 11;
		}
		else if (GRi.Step == 11 && Tl >= 4.7f)
		{
			const float Gap = S.LastAutoT - GRi.RdT[4];
			Chk(Eq(A->ShieldSum(), 400.f, 0.01f) && Pk() == 0 && S.AutoN == 5 && Gap >= Rdm::PouchGapSec - 0.0005f && Gap <= Rdm::PouchGapSec + 0.05f, TEXT("0.8 秒おきに 2 つ目のコンデンサ"), FString::Printf(TEXT("間 %.3f 秒・シールド %.0f（400）・ポーチ %u（0）・自動で働いた %d（5）"), Gap, A->ShieldSum(), Pk(), S.AutoN));
			GRi.RdT[7] = Tn; GRi.Step = 12;
		}
		// ---- 🔴 段 4b（docs/100 §18 の 2 = B-2）: ポーチの発動は順位を問わない ----
		else if (GRi.Step == 12 && Tn - GRi.RdT[7] >= 0.9f)
		{
			// 手 1 = [メガ（条件を満たさない）・コンデンサ] でシールドが 90 % 以下 → コンデンサが働く
			ShieldGrant(A, 600.f);   // 満タン = どちらの条件も満たさない → 買うとポーチへ
			const int32 R0 = Buy(1, PrM), R1 = Buy(0, PrC);
			Chk(R0 == 0 && R1 == 0 && Pk() == PK(IdM, IdC, 0) && Eq(A->ShieldSum(), 600.f, 0.01f) && S.Hash == Exp(), TEXT("順位を問わない・手 1 の用意: ポーチ [メガ・コンデンサ]・シールド満タン"), FString::Printf(TEXT("返り %d・%d・ポーチ %u（%u）・シールド %.0f・残高 %d（%d）"), R0, R1, Pk(), PK(IdM, IdC, 0), A->ShieldSum(), S.Hash, Exp()));
			GRi.RdI[3] = S.AutoN; GRi.RdT[8] = S.GapWaitSec; GRi.RdI[5] = S.GapWaitN;
			ApplyDamage(A, 300.f, E, TEXT("台本 80"));   // コンデンサの条件（≤ 540）だけを満たす・メガ（≤ 60）は満たさない
			GRi.RdT[9] = A->ShieldSum();
			GRi.RdT[7] = Tn; GRi.Step = 13;
		}
		else if (GRi.Step == 13 && Tn - GRi.RdT[7] >= 0.2f)
		{
			const float ExpSh = FMath::Min(GRi.RdT[9] + 200.f, 600.f);
			Chk(GRi.RdT[9] > 60.5f && GRi.RdT[9] <= 540.f && Eq(A->ShieldSum(), ExpSh, 0.01f) && Pk() == PK(IdM, 0, 0) && S.AutoN == GRi.RdI[3] + 1, TEXT("順位を問わない・手 1: 前の品（メガ）が条件を満たさなくても、後ろのコンデンサが働く"),
			    FString::Printf(TEXT("当てた後のシールド %.0f（60 より上・540 以下）→ %.0f（%.0f のはず）・ポーチ %u（%u = メガが残る）・自動で働いた %d → %d"), GRi.RdT[9], A->ShieldSum(), ExpSh, Pk(), PK(IdM, 0, 0), GRi.RdI[3], S.AutoN));
			ApplyDamage(A, A->ShieldSum(), E, TEXT("台本 80"));   // 0 = メガの条件を満たす → 前に働いてから 0.8 秒の間は待つ（計器 = 間で待った秒）
			GRi.RdT[7] = Tn; GRi.Step = 14;
		}
		else if (GRi.Step == 14 && Tn - GRi.RdT[7] >= 1.6f)
		{
			const float Wt = S.GapWaitSec - GRi.RdT[8];
			Chk(Eq(A->ShieldSum(), 600.f, 0.01f) && Pk() == 0 && S.AutoN == GRi.RdI[3] + 2 && Wt >= 0.5f && Wt <= 0.7f && S.GapWaitN == GRi.RdI[5] + 1, TEXT("0.8 秒の間の計器: 条件を満たしてから働くまで待った秒（0.8 − 0.2 = 0.6）"),
			    FString::Printf(TEXT("間で待った %.3f 秒（0.5〜0.7）・回数 %d → %d・シールド %.0f（600）・ポーチ %u（0）・自動で働いた %d（%d）"), Wt, GRi.RdI[5], S.GapWaitN, A->ShieldSum(), Pk(), S.AutoN, GRi.RdI[3] + 2));
			// 手 2 = [コンデンサ・メガ] で両方が条件を満たす → 左（コンデンサ）が先
			const int32 R0 = Buy(0, PrC), R1 = Buy(1, PrM);
			Chk(R0 == 0 && R1 == 0 && Pk() == PK(IdC, IdM, 0), TEXT("順位を問わない・手 2 の用意: ポーチ [コンデンサ・メガ]・シールド満タン"), FString::Printf(TEXT("返り %d・%d・ポーチ %u（%u）・シールド %.0f"), R0, R1, Pk(), PK(IdC, IdM, 0), A->ShieldSum()));
			GRi.RdI[3] = S.AutoN;
			ApplyDamage(A, A->ShieldSum(), E, TEXT("台本 80"));   // 0 = 両方が条件を満たす
			GRi.RdT[7] = Tn; GRi.Step = 15;
		}
		else if (GRi.Step == 15 && Tn - GRi.RdT[7] >= 0.2f)
		{
			Chk(Eq(A->ShieldSum(), 200.f, 0.01f) && Pk() == PK(IdM, 0, 0) && S.AutoN == GRi.RdI[3] + 1, TEXT("順位を問わない・手 2: 2 つとも条件を満たす = 左（コンデンサ）が先"),
			    FString::Printf(TEXT("シールド %.0f（200 = コンデンサが先・600 ならメガが先）・ポーチ %u（%u）・自動で働いた %d → %d"), A->ShieldSum(), Pk(), PK(IdM, 0, 0), GRi.RdI[3], S.AutoN));
			GRi.RdT[7] = Tn; GRi.Step = 16;
		}
		else if (GRi.Step == 16 && Tn - GRi.RdT[7] >= 1.0f)
		{
			if (bTest)
			{
				// 手 3 = [メガ（条件を満たさない）・試しの V の品・コンデンサ] → コンデンサが働く
				const int32 R0 = Buy(63, PrT);
				ShieldGrant(A, 600.f);
				const int32 R1 = Buy(0, PrC);
				Chk(R0 == 0 && R1 == 0 && Pk() == PK(IdM, IdV, IdC) && Eq(A->ShieldSum(), 600.f, 0.01f), TEXT("順位を問わない・手 3 の用意: ポーチ [メガ・V の品・コンデンサ]・シールド満タン"), FString::Printf(TEXT("返り %d・%d・ポーチ %u（%u）・シールド %.0f"), R0, R1, Pk(), PK(IdM, IdV, IdC), A->ShieldSum()));
				GRi.RdI[3] = S.AutoN;
				ApplyDamage(A, 300.f, E, TEXT("台本 80"));
				GRi.RdT[9] = A->ShieldSum();
			}
			GRi.RdT[7] = Tn; GRi.Step = 17;
		}
		else if (GRi.Step == 17 && Tn - GRi.RdT[7] >= 0.2f)
		{
			if (bTest)
			{
				const float ExpSh = FMath::Min(GRi.RdT[9] + 200.f, 600.f);
				Chk(GRi.RdT[9] > 60.5f && GRi.RdT[9] <= 540.f && Eq(A->ShieldSum(), ExpSh, 0.01f) && Pk() == PK(IdM, IdV, 0) && S.AutoN == GRi.RdI[3] + 1, TEXT("順位を問わない・手 3: 前に条件を満たさない品と V の品が在っても、後ろのコンデンサが働く"),
				    FString::Printf(TEXT("当てた後のシールド %.0f → %.0f（%.0f のはず）・ポーチ %u（%u = メガと V の品が残る）・自動で働いた %d → %d"), GRi.RdT[9], A->ShieldSum(), ExpSh, Pk(), PK(IdM, IdV, 0), GRi.RdI[3], S.AutoN));
				A->Move->RdmUseEdge = 1;   // V = 試しの V の品を使う（片付け）
			}
			GRi.RdI[4] = S.UseVN;
			Sh0();   // 0 = 残ったメガが働く（片付け）
			GRi.RdT[7] = Tn; GRi.Step = 18;
		}
		else if (GRi.Step == 18 && Tn - GRi.RdT[7] >= 1.2f)
		{
			Chk(Eq(A->ShieldSum(), 600.f, 0.01f) && Pk() == 0 && S.UseVN == GRi.RdI[4] + (bTest ? 1 : 0), TEXT("片付け: 残ったメガが働いてポーチが空（試しの行が入 = V で試しの品も使った）"), FString::Printf(TEXT("シールド %.0f（600）・ポーチ %u（0）・V で使った %d → %d"), A->ShieldSum(), Pk(), GRi.RdI[4], S.UseVN));
			ApplyDamage(A, 200.f, E, TEXT("台本 80"));   // 400 = メガの条件を満たさない
			const int32 R0 = Buy(1, PrM);   // ポーチへ（倒されても残る事と、復帰の直後に働く事を見る）
			Chk(R0 == 0 && Pk() == PK(IdM, 0, 0), TEXT("買い置き: メガコンデンサをポーチへ"), FString::Printf(TEXT("返り %d・ポーチ %u・シールド %.0f"), R0, Pk(), A->ShieldSum()));
			GRi.RdT[7] = Tn; GRi.Step = 19;
		}
		else if (GRi.Step == 19 && Tn - GRi.RdT[7] >= 0.3f)
		{
			const uint32 P0 = Pk();
			Kill(A, E, TEXT("台本 80"));
			GRi.RdT[5] = Tn; GRi.RdW0 = RespawnInOf(A);
			Chk(A->bDead && GRi.RdW0 >= 7.9f && Pk() == P0 && S.Hash == Exp() && S.HgUsed == 0, TEXT("倒されてもポーチと残高は残る（砂時計が無い = 待ちは縮まない）"), FString::Printf(TEXT("倒れている %d・復帰まで %.2f 秒・ポーチ %u → %u・残高 %d（%d）"), A->bDead ? 1 : 0, GRi.RdW0, P0, Pk(), S.Hash, Exp()));
			GRi.Step = 21;
		}
		// ---- 🔴 段 4b（docs/100 §18 の 1 = B-1）: 砂時計 = 買った瞬間に消費・効果が残る・ポーチに入らない ----
		else if (GRi.Step == 21 && Tn - GRi.RdT[5] >= 0.5f)
		{
			const float ExpWait = FMath::Max(GRi.RdW0 - HgP0, 2.f);   // 待ちの全体（下限 2 秒）
			const uint32 P0 = Pk(); const uint8 U0 = S.UseSeq;
			const int32 R0 = Buy(2, PrH);
			const float In0 = RespawnInOf(A);
			Chk(R0 == 0 && S.Hash == Exp() && Pk() == P0 && S.HgUsed == 1 && S.HgHeld == 0 && uint8(U0 + 1) == S.UseSeq && S.UseItem == IdH && Eq(In0, ExpWait - (Tn - GRi.RdT[5]), 0.03f), TEXT("倒れている間に買った砂時計 = その場で効く"),
			    FString::Printf(TEXT("返り %d・残高 %d（%d）・復帰まで %.2f 秒（%.2f のはず = 待ちの全体 %.1f → %.1f）・この回の待ちに効いた数 %d・持っている効果 %d（0）・ポーチ %u（変わらない %u）"), R0, S.Hash, Exp(), In0, ExpWait - (Tn - GRi.RdT[5]), GRi.RdW0, ExpWait, int32(S.HgUsed), int32(S.HgHeld), Pk(), P0));
			const int32 H1 = S.Hash; const uint8 D1 = S.Deny;
			const int32 R1 = Buy(2, PrH);
			Chk(R1 == 8 && S.Hash == H1 && S.Hash == Exp() && Pk() == P0 && S.HgUsed == 1 && S.HgHeld == 0 && uint8(D1 + 1) == S.Deny && S.DenyWhy == 8 && Eq(RespawnInOf(A), In0, 0.001f), TEXT("同じ待ちの 2 つ目の砂時計 = 買えない（理由 8・払わない・1 回の待ちに 1 つ）"),
			    FString::Printf(TEXT("返り %d（8 のはず）・残高 %d → %d・退けた回数 %d → %d・理由 %d・ポーチ %u・復帰まで %.2f 秒（変わらない %.2f）・持っている効果 %d"), R1, H1, S.Hash, int32(D1), int32(S.Deny), int32(S.DenyWhy), Pk(), RespawnInOf(A), In0, int32(S.HgHeld)));
			const int32 R2 = Buy(62, PrT);
			Chk(R2 == (bTest ? 3 : 1) && S.Hash == Exp(), bTest ? TEXT("倒れている間は買えない品 = 退ける（払わない）") : TEXT("試しの行が切 = 「品が無い」"), FString::Printf(TEXT("返り %d（%d のはず）・残高 %d（%d）"), R2, bTest ? 3 : 1, S.Hash, Exp()));
			if (bSh)
			{
				const int32 R3 = Buy(0, PrC);
				Chk(R3 == 0 && Pk() == PK(IdM, IdC, 0) && S.Hash == Exp(), TEXT("倒れている間に買ったコンデンサ = ポーチへ"), FString::Printf(TEXT("返り %d・ポーチ %u（%u）"), R3, Pk(), PK(IdM, IdC, 0)));
			}
			GRi.Step = 22;
		}
		else if (GRi.Step == 22 && Tn - GRi.RdT[5] >= 1.6f)
		{
			Chk(A->bDead && S.Hash == Exp() && N.Hash == S.Hash, TEXT("倒れている間も入りは続く"), FString::Printf(TEXT("倒れている %d・残高 %d（%d のはず）・持ち主の欄 %d"), A->bDead ? 1 : 0, S.Hash, Exp(), N.Hash));
			GRi.Step = 23;
		}
		else if (GRi.Step == 23 && !A->bDead)
		{
			const float ExpWait = FMath::Max(GRi.RdW0 - HgP0, 2.f);
			Chk(Eq(Tn - GRi.RdT[5], ExpWait, 0.08f), TEXT("復帰した時刻 = 縮んだ待ちどおり"), FString::Printf(TEXT("倒れてから %.2f 秒で復帰（%.2f のはず = %.1f − %.1f・下限 2）"), Tn - GRi.RdT[5], ExpWait, GRi.RdW0, HgP0));
			GRi.RdT[6] = Tn; GRi.Step = 24;
		}
		else if (GRi.Step == 24 && Tn - GRi.RdT[6] >= 1.2f)
		{
			if (bSh) { Chk(Eq(A->ShieldSum(), 600.f, 0.01f) && Pk() == PK(IdC, 0, 0), TEXT("復帰の直後に、買い置きのメガコンデンサが働く"), FString::Printf(TEXT("シールド %.0f（600）・ポーチ %u（%u）"), A->ShieldSum(), Pk(), PK(IdC, 0, 0))); }
			else { Chk(Pk() == 0 && S.HgHeld == 0, TEXT("復帰した後: ポーチに砂時計は無い（ポーチに入らない品）"), FString::Printf(TEXT("ポーチ %u（0）・持っている効果 %d"), Pk(), int32(S.HgHeld))); }
			// 🔴 段 5b A-2（docs/100 §20 の 1）: 生きている間は砂時計を買えない（枠を見ない道でも理由 10・払わない・効果を持たない）
			const uint32 Pq = Pk(); const uint8 U0 = S.UseSeq, Q0 = S.Seq;
			const int32 H1 = S.Hash; const uint8 D1 = S.Deny;
			const int32 R0 = Buy(2, PrH);
			Chk(R0 == 10 && S.Hash == H1 && S.Hash == Exp() && Pk() == Pq && S.HgHeld == 0 && S.UseSeq == U0 && S.Seq == Q0 && uint8(D1 + 1) == S.Deny && S.DenyWhy == 10, TEXT("生きている間は砂時計を買えない（理由 10・払わない・効果を持たない）"),
			    FString::Printf(TEXT("返り %d（10 のはず）・残高 %d → %d（式 %d）・持っている効果 %d（0）・ポーチ %u（変わらない %u）・買えた回数 %d → %d・退けた回数 %d → %d・理由 %d"), R0, H1, S.Hash, Exp(), int32(S.HgHeld), Pk(), Pq, int32(Q0), int32(S.Seq), int32(D1), int32(S.Deny), int32(S.DenyWhy)));
			GRi.RdT[6] = Tn; GRi.Step = 240;
		}
		else if (GRi.Step == 240 && Tn - GRi.RdT[6] >= 0.2f)
		{
			Chk((N.RdmFx & 3) == 0 && N.RdmDenyWhy == 10, TEXT("持ち主だけの欄: 砂時計の効果は持っていない・退けた理由 10 が届く"), FString::Printf(TEXT("効果の欄 %d（0）・理由の欄 %d（10）・規則の値 %d"), int32(N.RdmFx), int32(N.RdmDenyWhy), int32(S.HgHeld)));
			// 待ちを縮められない時（待ちの下限が待ちより長い = 開発の口 xgear.CCRdmP の尻に hglass.1=99 を足して作る = 復帰の直前と同じ形）に倒れて、その待ちの間に買う = 効果として持つ（待ちは縮まない）
			IConsoleVariable* CpP = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCRdmP"));
			const FString P0s = CpP ? CpP->GetString() : FString();
			if (CpP) { CpP->Set(*(P0s + TEXT(";hglass.1=99")), ECVF_SetByConsole); }
			const uint32 P1 = Pk(); const uint8 U0 = S.UseSeq, Q0 = S.Seq;
			Kill(A, E, TEXT("台本 80"));
			const float In0 = RespawnInOf(A);
			const int32 R0 = Buy(2, PrH);
			Chk(CpP && A->bDead && R0 == 0 && S.Hash == Exp() && Pk() == P1 && S.HgUsed == 0 && S.HgHeld == 1 && S.UseSeq == U0 && uint8(Q0 + 1) == S.Seq && S.Last == IdH && Eq(RespawnInOf(A), In0, 0.001f) && Eq(In0, GRi.RdW0, 0.03f), TEXT("倒れている間・縮む量が 0 の時に買った砂時計 = 効果を持つ（待ちは縮まない・ポーチに入らない）"),
			    FString::Printf(TEXT("返り %d・残高 %d（%d）・復帰まで %.2f 秒（%.2f のはず = 縮まない）・持っている効果 %d（1）・この回の待ちに効いた数 %d（0）・使った回数 %d → %d（進まない）・買えた品 %d（%d = ポーチへの印なし）・ポーチ %u（変わらない %u）"), R0, S.Hash, Exp(), RespawnInOf(A), GRi.RdW0, int32(S.HgHeld), int32(S.HgUsed), int32(U0), int32(S.UseSeq), int32(S.Last), IdH, Pk(), P1));
			const int32 H1 = S.Hash; const uint8 D1 = S.Deny;
			const int32 R1 = Buy(2, PrH);
			Chk(R1 == 7 && S.Hash == H1 && S.HgHeld == 1 && uint8(D1 + 1) == S.Deny && S.DenyWhy == 7, TEXT("倒れていても、効果を持っている間はもう 1 つ買えない（理由 7・払わない）"), FString::Printf(TEXT("返り %d（7 のはず）・残高 %d → %d・理由 %d・持っている効果 %d"), R1, H1, S.Hash, int32(S.DenyWhy), int32(S.HgHeld)));
			if (CpP) { CpP->Set(*P0s, ECVF_SetByConsole); }
			GRi.RdT[5] = Tn; GRi.Step = 25;
		}
		else if (GRi.Step == 25 && !A->bDead)
		{
			Chk(Eq(Tn - GRi.RdT[5], GRi.RdW0, 0.08f), TEXT("2 回目の復帰 = 縮まない待ちどおり（砂時計の効果は使われていない）"), FString::Printf(TEXT("倒れてから %.2f 秒で復帰（%.2f のはず）"), Tn - GRi.RdT[5], GRi.RdW0));
			GRi.RdT[6] = Tn; GRi.Step = 26;
		}
		else if (GRi.Step == 26 && Tn - GRi.RdT[6] >= 1.2f)
		{
			if (bSh) { Chk(Eq(A->ShieldSum(), 200.f, 0.01f) && Pk() == 0, TEXT("復帰の直後に、倒れている間に買ったコンデンサが働く"), FString::Printf(TEXT("シールド %.0f（200）・ポーチ %u（0）"), A->ShieldSum(), Pk())); }
			Chk(S.HgHeld == 1 && S.HgUsed == 0 && (N.RdmFx & 3) == 1, TEXT("復帰しても、使われなかった砂時計の効果は持ったまま"), FString::Printf(TEXT("持っている効果 %d（1）・効果の欄 %d（1）・この回の待ちに効いた数 %d（0）"), int32(S.HgHeld), int32(N.RdmFx), int32(S.HgUsed)));
			// 長押しが満ちた形（運動の数えを台本が置く）→ この回りの TickRedeem が買う
			GRi.RdI[0] = S.Seq; GRi.RdI[1] = S.Deny; GRi.RdI[2] = int32(A->NetRdmRej);
			A->Move->RdmFullItem = 1; A->Move->RdmFullN = Rdm::HoldSteps;   // 刻みが留めた「満ちた」の形（監査 2 巡目 破り 1 の直しに合わせた）
			GRi.RdSpent += bSh ? PrC : 0;
			GRi.RdT[7] = Tn; GRi.Step = 27;
		}
		else if (GRi.Step == 27 && Tn - GRi.RdT[7] >= 0.2f)
		{
			if (bSh) { Chk(uint8(GRi.RdI[0] + 1) == S.Seq && Eq(A->ShieldSum(), 400.f, 0.01f) && S.Hash == Exp() && A->Move->RdmFullItem == 0, TEXT("長押しが満ちた（96 刻み）= 買う"), FString::Printf(TEXT("買えた回数 %d → %d・シールド %.0f（400）・残高 %d（%d）・留めは 0 に戻った %d"), GRi.RdI[0], int32(S.Seq), A->ShieldSum(), S.Hash, Exp(), int32(A->Move->RdmFullItem))); }
			else { Chk(uint8(GRi.RdI[1] + 1) == S.Deny && S.DenyWhy == 1 && S.Hash == Exp(), TEXT("長押しが満ちた・口 8 が切 = 「品が無い」"), FString::Printf(TEXT("退けた回数 %d → %d・理由 %d・残高 %d（%d）"), GRi.RdI[1], int32(S.Deny), int32(S.DenyWhy), S.Hash, Exp())); }
			GRi.RdI[1] = S.Deny;
			A->Move->RdmFullItem = 100; A->Move->RdmFullN = Rdm::HoldSteps;   // 表の外の番号 99
			GRi.RdT[7] = Tn; GRi.Step = 28;
		}
		else if (GRi.Step == 28 && Tn - GRi.RdT[7] >= 0.2f)
		{
			Chk(uint8(GRi.RdI[1] + 1) == S.Deny && S.DenyWhy == 1 && int32(A->NetRdmRej) == GRi.RdI[2] + 1 && S.Hash == Exp(), TEXT("表の外の品の番号（99）= 退けて数える"), FString::Printf(TEXT("退けた回数 %d → %d・理由 %d・表の外の数 %d → %d・残高 %d（%d）"), GRi.RdI[1], int32(S.Deny), int32(S.DenyWhy), GRi.RdI[2], int32(A->NetRdmRej), S.Hash, Exp()));
			GRi.RdI[1] = S.Deny;
			A->Move->RdmFullItem = 4; A->Move->RdmFullN = Rdm::HoldSteps;   // 品の番号 3（防御崩し = 🔴 段 5a で行ができた。この台本は口 32 が切 = 「品が無い」で退く）
			GRi.RdT[7] = Tn; GRi.Step = 29;
		}
		else if (GRi.Step == 29 && Tn - GRi.RdT[7] >= 0.2f)
		{
			Chk(uint8(GRi.RdI[1] + 1) == S.Deny && S.DenyWhy == 1 && S.Hash == Exp(), TEXT("行の無い品の番号（3）= 退ける"), FString::Printf(TEXT("退けた回数 %d → %d・理由 %d・残高 %d（%d）"), GRi.RdI[1], int32(S.Deny), int32(S.DenyWhy), S.Hash, Exp()));
			if (bTest)
			{
				const int32 R0 = Buy(63, PrT), R1 = Buy(63, PrT);
				Chk(R0 == 0 && R1 == 0 && Pk() == PK(IdV, IdV, 0) && S.Hash == Exp(), TEXT("V の品 = 買うと必ずポーチへ"), FString::Printf(TEXT("返り %d・%d・ポーチ %u（%u）・残高 %d（%d）"), R0, R1, Pk(), PK(IdV, IdV, 0), S.Hash, Exp()));
			}
			else
			{
				const int32 R0 = Buy(63, PrT), R1 = Buy(62, PrT);
				Chk(R0 == 1 && R1 == 1 && Pk() == 0 && S.Hash == Exp(), TEXT("試しの行が切 = V の品も買った瞬間の品も「品が無い」"), FString::Printf(TEXT("返り %d・%d・ポーチ %u・残高 %d（%d）"), R0, R1, Pk(), S.Hash, Exp()));
			}
			GRi.RdI[0] = S.UseSeq; GRi.RdI[1] = S.Deny; GRi.RdI[4] = S.UseVN;
			A->Move->RdmUseEdge = 1;   // V を押した形 → この回りの TickRedeem が使う
			GRi.RdT[7] = Tn; GRi.Step = 30;
		}
		else if (GRi.Step == 30 && Tn - GRi.RdT[7] >= 0.2f)
		{
			if (bTest)
			{
				Chk(Pk() == PK(IdV, 0, 0) && uint8(GRi.RdI[0] + 1) == S.UseSeq && S.UseItem == IdV && S.UseVN == GRi.RdI[4] + 1, TEXT("V = いちばん古い V の品を 1 つ使う"), FString::Printf(TEXT("ポーチ %u（%u）・使った回数 %d → %d・使った品 %d・V で使った %d"), Pk(), PK(IdV, 0, 0), GRi.RdI[0], int32(S.UseSeq), int32(S.UseItem), S.UseVN));
				const int32 R0 = Buy(62, PrT);
				Chk(R0 == 0 && Pk() == PK(IdV, 0, 0) && S.UseItem == 63 && S.Hash == Exp(), TEXT("買った瞬間の品 = 生きていれば、その場で使う"), FString::Printf(TEXT("返り %d・ポーチ %u・使った品 %d（63）・残高 %d（%d）"), R0, Pk(), int32(S.UseItem), S.Hash, Exp()));
				const int32 R1 = Buy(63, PrT), R2 = Buy(63, PrT), R3 = Buy(63, PrT);
				Chk(R1 == 0 && R2 == 0 && R3 == 5 && Pk() == PK(IdV, IdV, IdV) && S.Hash == Exp(), TEXT("V の品もポーチが埋まっていれば買えない"), FString::Printf(TEXT("返り %d・%d・%d（5 のはず）・ポーチ %u・残高 %d（%d）"), R1, R2, R3, Pk(), S.Hash, Exp()));
			}
			else
			{
				Chk(Pk() == 0 && S.UseSeq == uint8(GRi.RdI[0]) && S.Deny == uint8(GRi.RdI[1]), TEXT("V = ポーチに V の品が無ければ何も起きない"), FString::Printf(TEXT("ポーチ %u・使った回数 %d → %d・退けた回数 %d → %d"), Pk(), GRi.RdI[0], int32(S.UseSeq), GRi.RdI[1], int32(S.Deny)));
			}
			GRi.RdT[7] = Tn; GRi.Step = 31;
		}
		else if (GRi.Step == 31 && Tn - GRi.RdT[7] >= 0.2f)
		{
			Chk(N.Hash == S.Hash && N.RdmPouch == Pk() && N.RdmSeq == S.Seq && N.RdmLast == S.Last && N.RdmDeny == S.Deny && N.RdmDenyWhy == S.DenyWhy && N.RdmUseSeq == S.UseSeq && N.RdmUseItem == S.UseItem && S.Hash == Exp(), TEXT("終わり: 持ち主だけの欄 = 規則の値と同じ・残高は式どおり"),
			    FString::Printf(TEXT("残高 %d / %d（式 %d）・ポーチ %u / %u・買えた %d / %d・退けた %d / %d・使った %d / %d ｜ 入りの和 %d・出の和 %d"), N.Hash, S.Hash, Exp(), N.RdmPouch, Pk(), int32(N.RdmSeq), int32(S.Seq), int32(N.RdmDeny), int32(S.Deny), int32(N.RdmUseSeq), int32(S.UseSeq), S.In, S.Out));
			// 🔴 網の監査 4 巡目（判断できない 1 の測り A）: 満ちた留めが在る回りに倒される = この回りの TickRedeem が留めを捨てる（台本は TickRedeem より前に回る）
			GRi.RdI[0] = S.Seq; GRi.RdI[1] = S.Deny; GRi.RdI[2] = A->Move->RdmFullDropN; GRi.RdI[3] = RdmHoldResetN;
			A->Move->RdmFullItem = 1; A->Move->RdmFullN = Rdm::HoldSteps; A->Move->bRdmNeedRel = true;   // 刻みが留めた形（満ちた刻みは「離すまで数えない」も立てる）
			GRi.RdI[4] = S.UseSeq;
			Kill(A, E, TEXT("台本 80"));
			GRi.RdT[7] = Tn; GRi.Step = 32;
		}
		else if (GRi.Step == 32 && Tn - GRi.RdT[7] >= 0.2f)
		{
			Chk(A->bDead && S.Seq == uint8(GRi.RdI[0]) && S.Deny == uint8(GRi.RdI[1]) && S.Hash == Exp() && A->Move->RdmFullItem == 0 && !A->Move->bRdmNeedRel && A->Move->RdmFullDropN == GRi.RdI[2] + 1 && RdmHoldResetN == GRi.RdI[3] + 1,
			    TEXT("満ちた留めが在る回りに倒された = 留めを捨てる（買わない・退けない・数え直せる）"),
			    FString::Printf(TEXT("倒れている %d・買えた %d → %d・退けた %d → %d・残高 %d（%d）・留め %d・離すまで数えない %d・捨てた留め %d → %d・0 に戻した %d → %d"), A->bDead ? 1 : 0, GRi.RdI[0], int32(S.Seq), GRi.RdI[1], int32(S.Deny), S.Hash, Exp(),
			                    int32(A->Move->RdmFullItem), A->Move->bRdmNeedRel ? 1 : 0, GRi.RdI[2], A->Move->RdmFullDropN, GRi.RdI[3], RdmHoldResetN));
			{
				// 🔴 段 4b: 持っていた砂時計の効果 = 倒された刻みに働く（待ちが縮む・使った回数が進む）。その待ちの間は買えない（理由 8）
				const float ExpIn = FMath::Max(GRi.RdW0 - HgP0, 2.f) - (Tn - GRi.RdT[7]);
				const float In0 = RespawnInOf(A);
				Chk(S.HgHeld == 0 && S.HgUsed == 1 && uint8(GRi.RdI[4] + 1) == S.UseSeq && S.UseItem == IdH && (N.RdmFx & 3) == 2 && Eq(In0, ExpIn, 0.03f), TEXT("持っていた砂時計の効果 = 倒された刻みに働く"),
				    FString::Printf(TEXT("復帰まで %.2f 秒（%.2f のはず）・持っている効果 %d（0）・この回の待ちに効いた数 %d（1）・使った回数 %d → %d・使った品 %d（%d）・効果の欄 %d（2 = この待ちにもう効いている）"), In0, ExpIn, int32(S.HgHeld), int32(S.HgUsed), GRi.RdI[4], int32(S.UseSeq), int32(S.UseItem), IdH, int32(N.RdmFx)));
				const int32 H1 = S.Hash;
				const int32 R1 = Buy(2, PrH);
				Chk(R1 == 8 && S.Hash == H1 && S.HgHeld == 0 && S.DenyWhy == 8 && Eq(RespawnInOf(A), In0, 0.001f), TEXT("効果が働いた待ちの間は買えない（理由 8・払わない）"), FString::Printf(TEXT("返り %d（8 のはず）・残高 %d → %d・理由 %d・復帰まで %.2f 秒（変わらない）"), R1, H1, S.Hash, int32(S.DenyWhy), RespawnInOf(A)));
			}
			GRi.Step = 33;
		}
		// ---- 🔴 段 4b（docs/100 §18 の 4 = B-4）→ 段 5a（docs/100 §19 の 1）: 枠はサーバーが持つ・並びは枠ごと。ここからの買い物は「枠を通る」（Flags 0 = 人の長押しと同じ道）----
		else if (GRi.Step == 33 && !A->bDead)
		{
			Put(A, GRi.C, GRi.Yaw);   // 🔴 段 5a: 復帰した所 = 自分の拠点の安全地帯（ダメージが効かない）= 台本の場所へ戻す（シールドを 0 にする手のため）
			GRi.RdT[7] = Tn; GRi.Step = 34;
		}
		else if (GRi.Step == 34 && Tn - GRi.RdT[7] >= 3.0f)
		{
			// 🔴 段 5b A-2（docs/100 §20 の 1・DESIGN_ri1.md §16.20 A-2・J の F11）: 枠 2 = 生きている間はメガコンデンサ・倒れている間は砂時計。「メガ ⇄ 砂時計の交互」は無い
			Chk(SlIs(E0[0], E0[1], E0[2]) && N.RdmSlots == SlPk(E0) && S.SlotBuyN == (bSh ? 1 : 0) && S.SlotRefillN == (bSh ? 1 : 0) && S.HgHeld == 0, TEXT("枠 = 枠ごとの並びの頭（枠 1 コンデンサ・枠 2 = 生きている間はメガコンデンサ・枠 3 専用）。長押しの手で買ったコンデンサの枠には、同じ品が戻っている"),
			    FString::Printf(TEXT("%s ｜ 期待 %d・%d・%d（並び %d・%d・%d 品）｜ 買って空にした %d・次の品を出した %d（どちらも %d のはず = 長押しの手のコンデンサ）"), *SlStr(), int32(E0[0]), int32(E0[1]), int32(E0[2]), N1, N2, N3, S.SlotBuyN, S.SlotRefillN, bSh ? 1 : 0));
			if (bSh)
			{
				Sh0();   // シールド 0 = コンデンサはその場で働く（ポーチに触らない）
				const int32 R0 = BuyS(0);
				Chk(R0 == 0 && S.Slot[0] == 0 && S.SlotWas[0] == 1 && Eq(S.SlotAt[0], Tn + Rdm::SlotRefillSec, 0.02f) && S.Hash == Exp(), TEXT("枠を通って買う = その枠が空になる（5 秒）"),
				    FString::Printf(TEXT("返り %d・%s・次の品の時刻 − 今 %.3f 秒（%.1f）・残高 %d（%d）"), R0, *SlStr(), S.SlotAt[0] - Tn, Rdm::SlotRefillSec, S.Hash, Exp()));
				const int32 H1 = S.Hash; const uint8 D1 = S.Deny;
				const int32 R1 = BuyS(0);
				Chk(R1 == 9 && S.Hash == H1 && uint8(D1 + 1) == S.Deny && S.DenyWhy == 9, TEXT("空の枠の品は買えない（理由 9・払わない）"), FString::Printf(TEXT("返り %d（9 のはず）・残高 %d → %d・退けた回数 %d → %d・理由 %d"), R1, H1, S.Hash, int32(D1), int32(S.Deny), int32(S.DenyWhy)));
			}
			{
				const int32 H2 = S.Hash; const uint8 D2 = S.Deny;
				const int32 R2 = BuyS(2);   // 砂時計 = 生きている間は枠 2 に出ていない
				Chk(R2 == 9 && S.Hash == H2 && uint8(D2 + 1) == S.Deny && S.DenyWhy == 9, TEXT("生きている間は、砂時計は枠に出ていない = 買えない（理由 9・払わない）"), FString::Printf(TEXT("返り %d（9 のはず）・残高 %d → %d・%s"), R2, H2, S.Hash, *SlStr()));
			}
			GRi.RdT[10] = Tn; GRi.Step = 35;
		}
		else if (GRi.Step == 35 && Tn - GRi.RdT[10] >= (bSh ? 4.8f : 0.1f))
		{
			if (bSh) { Chk(S.Slot[0] == 0 && S.SlotWas[0] == 1 && (N.RdmSlots & 255u) == uint32(Rdm::SlotWait), TEXT("5 秒の途中（4.8 秒）= 枠は空のまま（持ち主だけの欄 = 待っている空 255）"), FString::Printf(TEXT("買ってから %.2f 秒・%s"), Tn - GRi.RdT[10], *SlStr())); }
			GRi.Step = 36;
		}
		else if (GRi.Step == 36 && Tn - GRi.RdT[10] >= (bSh ? 5.2f : 0.2f))
		{
			if (bSh)
			{
				// 枠 1 = 並びが 1 品 = 同じ品が戻る → 続けて買える（5 秒おき）
				Chk(SlIs(1, 2, E0[2]) && S.SlotWas[0] == 0 && N.RdmSlots == SlPk(E0) && S.SlotRefillN == 2, TEXT("並びが 1 品の枠（コンデンサ）= 5 秒の後に同じ品が戻る"), FString::Printf(TEXT("買ってから %.2f 秒・%s・次の品を出した %d（2）"), Tn - GRi.RdT[10], *SlStr(), S.SlotRefillN));
				const int32 R0 = BuyS(0); const int32 NowN0 = S.NowN;
				Chk(R0 == 0 && S.Slot[0] == 0 && S.SlotWas[0] == 1 && S.Hash == Exp(), TEXT("コンデンサを続けて買える（5 秒おき）"), FString::Printf(TEXT("返り %d・%s・残高 %d（%d）"), R0, *SlStr(), S.Hash, Exp()));
				Sh0();   // シールド 0 = メガコンデンサもその場で働く
				const int32 R1 = BuyS(1);
				Chk(R1 == 0 && S.Slot[1] == 0 && S.SlotWas[1] == 2 && S.Slot[0] == 0 && S.Hash == Exp() && S.NowN == NowN0 + 1, TEXT("枠 2 のメガコンデンサを買う = その場で働く・枠 2 が空（枠 1 も空のまま = 2 つの枠が同時に空）"), FString::Printf(TEXT("返り %d・%s・残高 %d（%d）・その場で使った %d → %d"), R1, *SlStr(), S.Hash, Exp(), NowN0, S.NowN));
				// キー 2（メガコンデンサ）を押したまま倒れる形 = 数えの途中を台本が置く（品の番号 + 1 = 2・40 刻み）。この回りの TickRedeem が状態の替わりを見る（台本は TickRedeem より前に回る）
				A->Move->RdmHoldItem = 2; A->Move->RdmHoldN = 40;
			}
			// メガコンデンサを買った直後（空の 5 秒の頭）に倒れる
			GRi.RdI[4] = S.UseSeq; GRi.RdI[6] = RdmStateRelN; GRi.RdI[8] = S.SlotStateDropN;
			Kill(A, E, TEXT("台本 80"));
			GRi.RdT[10] = Tn; GRi.Step = 37;
		}
		else if (GRi.Step == 37 && Tn - GRi.RdT[10] >= 0.3f)
		{
			Chk(A->bDead && S.Slot[1] == 3 && S.SlotWas[1] == 0 && ((N.RdmSlots >> 8) & 255u) == 3u && S.SlotStateDropN == GRi.RdI[8] + (bSh ? 1 : 0),
			    bSh ? TEXT("メガコンデンサを買った直後に倒れた = 枠 2 にすぐ砂時計が出る（空の 5 秒を持ち越さない）") : TEXT("倒れた = 枠 2 に砂時計が出る"),
			    FString::Printf(TEXT("倒れてから %.2f 秒・倒れている %d・%s・状態の替わりで空を捨てた %d → %d"), Tn - GRi.RdT[10], A->bDead ? 1 : 0, *SlStr(), GRi.RdI[8], S.SlotStateDropN));
			if (bSh) { Chk(RdmStateRelN == GRi.RdI[6] + 1 && A->Move->RdmHoldN == 0, TEXT("キー 2（メガコンデンサ）を押したまま倒れた = 離すまで数えない（押し直し）"), FString::Printf(TEXT("立てた回数 %d → %d・数え %d（0）"), GRi.RdI[6], RdmStateRelN, A->Move->RdmHoldN)); }
			const float ExpIn = FMath::Max(GRi.RdW0 - HgP0, 2.f) - (Tn - GRi.RdT[10]);
			const uint8 U0 = S.UseSeq;
			const int32 R0 = BuyS(2);
			GRi.RdT[11] = Tn;   // 砂時計を買った時刻（復帰の時に、空の 5 秒の途中だったかを決める）
			const float In0 = RespawnInOf(A);
			Chk(R0 == 0 && S.HgUsed == 1 && S.HgHeld == 0 && uint8(U0 + 1) == S.UseSeq && S.UseItem == IdH && S.Slot[1] == 0 && S.SlotWas[1] == 3 && S.Hash == Exp() && Eq(In0, ExpIn, 0.03f), TEXT("倒れている間に枠 2 の砂時計を買う = 今の待ちがその場で縮む・枠 2 が空"),
			    FString::Printf(TEXT("返り %d・%s・残高 %d（%d）・復帰まで %.2f 秒（%.2f のはず = 待ちの全体 %.1f − %.1f・下限 2）・この回の待ちに効いた数 %d（1）・使った回数 %d → %d"), R0, *SlStr(), S.Hash, Exp(), In0, ExpIn, GRi.RdW0, HgP0, int32(S.HgUsed), int32(U0), int32(S.UseSeq)));
			const int32 H1 = S.Hash;
			const int32 R1 = Buy(2, PrH);
			Chk(R1 == 8 && S.Hash == H1 && S.DenyWhy == 8 && Eq(RespawnInOf(A), In0, 0.001f), TEXT("同じ待ちの 2 つ目の砂時計 = 買えない（理由 8・払わない）"), FString::Printf(TEXT("返り %d（8 のはず）・残高 %d → %d・理由 %d・復帰まで %.2f 秒（変わらない）"), R1, H1, S.Hash, int32(S.DenyWhy), RespawnInOf(A)));
			GRi.Step = 38;
		}
		else if (GRi.Step == 38 && !A->bDead)
		{
			const float ExpWait = FMath::Max(GRi.RdW0 - HgP0, 2.f);
			Chk(Eq(Tn - GRi.RdT[10], ExpWait, 0.08f), TEXT("復帰した時刻 = 枠 2 の砂時計で縮んだ待ちどおり"), FString::Printf(TEXT("倒れてから %.2f 秒で復帰（%.2f のはず = %.1f − %.1f・下限 2）"), Tn - GRi.RdT[10], ExpWait, GRi.RdW0, HgP0));
			Put(A, GRi.C, GRi.Yaw);   // 復帰した所 = 自分の拠点の安全地帯 = 台本の場所へ戻す
			// キー 2（砂時計）を押したまま復帰する形（砂時計を買った後の空の 5 秒の途中でもある）
			A->Move->RdmHoldItem = 3; A->Move->RdmHoldN = 40;
			GRi.RdI[6] = RdmStateRelN; GRi.RdI[8] = S.SlotStateDropN;
			GRi.RdI[9] = (Tn - GRi.RdT[11] < Rdm::SlotRefillSec - 0.1f) ? 1 : 0;   // 1 = 砂時計を買った後の空の 5 秒の途中で復帰した（待ちの長さの口を差し替えたランでは 0 にもなる）
			GRi.RdT[10] = Tn; GRi.Step = 39;
		}
		else if (GRi.Step == 39 && Tn - GRi.RdT[10] >= 0.3f)
		{
			const uint8 M2 = bSh ? uint8(2) : uint8(0);
			Chk(S.Slot[1] == M2 && S.SlotWas[1] == 0 && ((N.RdmSlots >> 8) & 255u) == uint32(M2) && S.SlotStateDropN == GRi.RdI[8] + GRi.RdI[9],
			    bSh ? TEXT("砂時計を買った後に復帰した = 枠 2 がすぐメガコンデンサに戻る（空の 5 秒を持ち越さない）") : TEXT("復帰した = 枠 2 は空（待っていない・口 8 が切 = メガコンデンサが無い）"),
			    FString::Printf(TEXT("復帰してから %.2f 秒・%s・状態の替わりで空を捨てた %d → %d（空の 5 秒の途中だった %d）"), Tn - GRi.RdT[10], *SlStr(), GRi.RdI[8], S.SlotStateDropN, GRi.RdI[9]));
			Chk(RdmStateRelN == GRi.RdI[6] + 1, TEXT("キー 2（砂時計）を押したまま復帰した = 離すまで数えない（押し直し）"), FString::Printf(TEXT("立てた回数 %d → %d"), GRi.RdI[6], RdmStateRelN));
			Chk(S.HgHeld == 0 && (N.RdmFx & 3) == 0, TEXT("復帰した後: 砂時計の効果は持っていない（倒れている間に買った分は、その待ちで使った）"), FString::Printf(TEXT("持っている効果 %d（0）・効果の欄 %d（0）"), int32(S.HgHeld), int32(N.RdmFx)));
			if (bSh)
			{
				Sh0();
				const int32 R0 = BuyS(1);
				Chk(R0 == 0 && S.Slot[1] == 0 && S.SlotWas[1] == 2 && S.Hash == Exp(), TEXT("復帰した後にメガコンデンサを買う"), FString::Printf(TEXT("返り %d・%s・残高 %d（%d）"), R0, *SlStr(), S.Hash, Exp()));
			}
			GRi.RdT[10] = Tn; GRi.Step = 40;
		}
		else if (GRi.Step == 40 && Tn - GRi.RdT[10] >= (bSh ? 5.2f : 0.1f))
		{
			if (bSh) { Chk(SlIs(1, 2, E0[2]) && S.SlotWas[1] == 0, TEXT("生きている間: メガコンデンサを買う → 5 秒の後に同じメガコンデンサが戻る（砂時計と交互にならない）"), FString::Printf(TEXT("買ってから %.2f 秒・%s"), Tn - GRi.RdT[10], *SlStr())); }
			// 🔴 段 5b A-2（設計の監査 F11 c）: 振る舞いの証人 = キー 2（メガコンデンサ）を押したまま倒れ、指の下の品が砂時計に替わった形。
			//    台本の機体は bot（入力は回す役が置く = 買うビットは 0）= 「本物の刻み」を台本が数えの関数 RdmCountStep に直に入れる（入力を運ぶ道は通らない = 数えと規則の振る舞いの証人）。
			//    人の手元は、枠の品が替わると自分で長押しを止める = この形は台本でしか作れない。直し = 離すまで数えない = 砂時計は買われない / 壊す口 27 = 砂時計（12,000）が勝手に買われる
			GRi.RdT[10] = Tn; GRi.Step = bSh ? 41 : 44;
		}
		else if (GRi.Step == 41 && Tn - GRi.RdT[10] >= 0.1f)
		{
			Burst(2, 40);   // キー 2（メガコンデンサ = 品の番号 + 1 = 2）を 40 刻み 押した所
			Chk(A->Move->RdmHoldItem == 2 && A->Move->RdmHoldN == 40 && !A->Move->bRdmNeedRel, TEXT("キー 2（メガコンデンサ）の長押しが数えの途中（40 刻み・満ちる前）"), FString::Printf(TEXT("数えている品 %d（2）・数え %d 刻み（40）・離すまで数えない %d"), int32(A->Move->RdmHoldItem), A->Move->RdmHoldN, A->Move->bRdmNeedRel ? 1 : 0));
			GRi.RdI[0] = S.Seq; GRi.RdI[2] = A->Move->RdmInHeldN; GRi.RdI[6] = RdmStateRelN;
			Kill(A, E, TEXT("台本 80"));
			// 台本の機体は bot = 倒れている間の刻みは「買うビットが 0 の本物の刻み」になる（= 指を離した事になる・人の機体では起きない）= 次の回りを待たずに、この回りの中で規則の回りを 1 回 回して（状態の替わりを見せる）から押し続ける
			TickRedeem(0.f);
			Burst(3, 110);   // 指は離さない = 品の番号だけ 3（砂時計）に替わって 110 刻み（数えていれば 96 刻みで満ちる）→ この回りの後ろの TickRedeem が留めを読む
			GRi.RdI[3] = A->Move->bRdmNeedRel ? 1 : 0;
			GRi.RdI[5] = A->Move->RdmInHeldN;
			GRi.RdT[10] = Tn; GRi.Step = 420;
		}
		else if (GRi.Step == 420 && Tn - GRi.RdT[10] >= 0.4f)
		{
			Chk(A->bDead && S.Seq == uint8(GRi.RdI[0]) && S.HgUsed == 0 && S.HgHeld == 0 && S.Slot[1] == 3 && S.Hash == Exp() && GRi.RdI[3] == 1 && RdmStateRelN == GRi.RdI[6] + 1 && GRi.RdI[5] == GRi.RdI[2] + 110,
			    TEXT("キー 2 を押したまま倒れ、指の下の品が砂時計に替わった = 押し続けても砂時計は買われない（離すまで数えない）"),
			    FString::Printf(TEXT("倒れてから %.2f 秒・倒れている %d・買えた回数 %d → %d（進まない）・砂時計が効いた数 %d（0）・枠 2 の品 %d（3 = 出たまま）・残高 %d（式 %d）・押し続けた直後の「離すまで数えない」 %d（1）・立てた回数 %d → %d・数えなかった刻み %d → %d（+110）"),
			                    Tn - GRi.RdT[10], A->bDead ? 1 : 0, GRi.RdI[0], int32(S.Seq), int32(S.HgUsed), int32(S.Slot[1]), S.Hash, Exp(), GRi.RdI[3], GRi.RdI[6], RdmStateRelN, GRi.RdI[2], GRi.RdI[5]));
			Burst(0, 1);     // 指を離した（買うビットが 0 の本物の刻み 1 つ）
			GRi.RdI[1] = A->Move->bRdmNeedRel ? 1 : 0;
			Burst(3, 96);    // 押し直して 96 刻み = 満ちる → この回りの TickRedeem が買う
			GRi.RdT[11] = Tn; GRi.Step = 421;
		}
		else if (GRi.Step == 421 && Tn - GRi.RdT[11] >= 0.3f)
		{
			if (S.Seq != uint8(GRi.RdI[0])) { GRi.RdSpent += RdmPrice(2); }   // 砂時計 1 つぶん（壊す口のラン = 上の手で勝手に買われた 1 つ・2 つ目は理由 8 で退く）
			Chk(GRi.RdI[1] == 0 && uint8(GRi.RdI[0] + 1) == S.Seq && S.HgUsed == 1 && S.Hash == Exp(), TEXT("離して押し直す = 砂時計を買える（待ちが縮む）"),
			    FString::Printf(TEXT("離した後の「離すまで数えない」 %d（0）・買えた回数 %d → %d（+1）・砂時計が効いた数 %d（1）・残高 %d（式 %d）・復帰まで %.2f 秒"), GRi.RdI[1], GRi.RdI[0], int32(S.Seq), int32(S.HgUsed), S.Hash, Exp(), RespawnInOf(A)));
			GRi.Step = 43;
		}
		else if (GRi.Step == 43 && !A->bDead)
		{
			Put(A, GRi.C, GRi.Yaw);
			GRi.RdT[10] = Tn; GRi.Step = 44;
		}
		else if (GRi.Step == 44 && Tn - GRi.RdT[10] >= 0.2f)
		{
			Chk(N.RdmSlots == (uint32(S.Slot[0]) | (uint32(S.Slot[1]) << 8) | (uint32(S.Slot[2]) << 16)) && (N.RdmFx & 3) == uint8(S.HgHeld ? 1 : 0) && N.Hash == S.Hash && S.Hash == Exp(), TEXT("終わり（枠の手）: 持ち主だけの欄（枠・効果・残高）= 規則の値"),
			    FString::Printf(TEXT("%s ｜ 残高 %d / %d（式 %d）・買って空にした %d・次の品を出した %d・状態の替わりで空を捨てた %d"), *SlStr(), N.Hash, S.Hash, Exp(), S.SlotBuyN, S.SlotRefillN, S.SlotStateDropN));
			// 🔴 §16.18 H の F-1: 並びが変わっても、並びに残る品の枠は動かない。枠 1 のコンデンサを開発の口で並びから外す → 戻す（口がもう使われているラン・口 8 が切のランでは、この手を飛ばす）
			//    🔴 段 5b: 枠ごとの並びはどれも 1 品になった = 壊す口 13（並びが変わると全部の枠を頭から置き直す）は、置き直しても同じ品が出る = この台本では差が出ない
			IConsoleVariable* CpO = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCRdmOff"));
			GRi.RdI[7] = int32(S.Slot[0]) | (int32(S.Slot[1]) << 8) | (int32(S.Slot[2]) << 16);
			if (CpO && CpO->GetString().IsEmpty() && bSh && S.Slot[0] == 1 && S.Slot[1] == 2) { CpO->Set(TEXT("cond"), ECVF_SetByConsole); GRi.RdT[10] = Tn; GRi.Step = 45; }
			else { UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 80: 並びが変わる手は飛ばした（開発の口 xgear.CCRdmOff がもう使われている・口 8 が切・または枠 1・2 に品が出ていない）")); End(TEXT("口が入")); }
		}
		else if (GRi.Step == 45 && Tn - GRi.RdT[10] >= 0.2f)
		{
			// コンデンサを外した = 枠 1 は片付く（並びが空）・枠 2 のメガコンデンサは並びに残る = 動かない
			const uint8 F2 = uint8((GRi.RdI[7] >> 16) & 255);
			Chk(SlIs(0, 2, F2) && S.SlotWas[0] == 0 && S.SlotWas[1] == 0, TEXT("並びから品が消えた = その品の枠だけ片付く（並びに残る品の枠は動かない・頭から置き直さない）"),
			    FString::Printf(TEXT("%s ｜ 期待 0・2・%d"), *SlStr(), int32(F2)));
			if (IConsoleVariable* CpO = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCRdmOff"))) { CpO->Set(TEXT(""), ECVF_SetByConsole); }
			GRi.RdT[10] = Tn; GRi.Step = 46;
		}
		else if (GRi.Step == 46 && Tn - GRi.RdT[10] >= 0.2f)
		{
			const uint8 G2 = uint8((GRi.RdI[7] >> 16) & 255);
			Chk(SlIs(1, 2, G2), TEXT("並びへ品が戻った = 出ている品の枠は動かない（空いた枠にだけ、その枠の並びの頭が入る）"),
			    FString::Printf(TEXT("%s ｜ 期待 1・2・%d"), *SlStr(), int32(G2)));
			End(TEXT("口が入"));
		}
		return true;
	}

	if (Mode == 70)
	{
		if (GRi.Step == 0)
		{
			if (T < 3.f) { return true; }
			AXGearCCPawn* As = Pick(0, -1, {});
			if (!As) { Fail(TEXT("アサルトの bot が居ない")); return true; }
			int64 Tr = 0;
			if (!RiTFindSite(W, 6.f, 0.f, 0.f, GRi.C, GRi.Yaw, Tr)) { Fail(TEXT("置く所が見つからない")); return true; }
			AddMon(As, TEXT("アサルト"));
			Put(As, GRi.C, GRi.Yaw);
			GRi.Shots0 = ShotsFired;
			GRi.Step = 1;
			const FWeapon& Wp = XGearCCCfg::WeaponOf(As->RoleIdx, RTune);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 70（口 %d）: %s を %s・向き %.0f° に置いた（線の引き %lld 本）｜ 表の間隔 %.4f 秒（%.2f /秒）・1 回に %d 発 ｜ 4.0 撃ち始め・6.0 封印 1 秒・6.3 E・8.0 E・1 回目 + 13.0 E・+ 14.1 E"),
			       T, RRi, *Nm(As), *MapS(GRi.C), GRi.Yaw, Tr, Wp.Interval, 1.f / FMath::Max(Wp.Interval, 0.001f), Wp.Count);
			return true;
		}
		AXGearCCPawn* As = MonP(0);
		if (!As || !As->Move || As->bDead) { Fail(TEXT("アサルトが居なくなった")); return true; }
		HoldOthers();
		const FXGearCCSkillState& K = As->Sk;
		// 効き目の始まり（前のフレームの規則が書いた）= 前のフレームの弾を数えるより先に
		if (K.OdUntil != GRi.LastOdUntil && K.OdUntil > 0.f)
		{
			GRi.LastOdUntil = K.OdUntil;
			if (GRi.NOd < 2) { GRi.OdStart[GRi.NOd] = K.OdUntil - Ri::OdSec; }
			++GRi.NOd;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 70: オーバードライブ %d 回目が始まった（始め %.3f・効き目の終わり %.3f・過熱の終わり %.3f・再使用が明ける %.3f・旗 %d）"),
			       T, GRi.NOd, K.OdUntil - Ri::OdSec, K.OdUntil, K.HeatUntil, K.OdReadyAt, int32(As->StatusBits));
		}
		if (GRi.PrevNow >= 0.0)
		{
			const int64 Dr = ShotsFired - GRi.Shots0;
			const double Tp = GRi.PrevNow;
			const int32 Ph = (Tp < double(K.OdUntil)) ? 1 : ((Tp < double(K.HeatUntil)) ? 2 : 0);
			const double Dtp = (GRi.PrevPrevNow >= 0.0) ? (GRi.PrevNow - GRi.PrevPrevNow) : 0.0;
			if (GRi.bFirePrev)
			{
				GRi.NShot[Ph] += Dr; GRi.PhSec[Ph] += Dtp;
				const int32 Oi = FMath::Clamp(GRi.NOd - 1, 0, 1);
				if (Ph == 1) { GRi.NShotOd[Oi] += Dr; GRi.SecOd[Oi] += Dtp; }
				if (Ph == 2) { GRi.NShotHeat[Oi] += Dr; GRi.SecHeat[Oi] += Dtp; }
			}
			else if (Dr != 0) { UE_LOG(LogTemp, Error, TEXT("[CC-RITEST] 🔴 t=%.2f 台本 70: 撃っていないフレームに弾が %lld 発（台本の機体のほかが撃った = 数えが濁る）"), T, Dr); }
		}
		GRi.Shots0 = ShotsFired;
		GRi.PrevPrevNow = GRi.PrevNow; GRi.PrevNow = double(Tn);
		const bool bFireNow = (T >= 4.0f) && GRi.Step < 9;
		As->SetDrive(0.f, 0.f, true);
		As->Move->bFire = bFireNow;
		GRi.bFirePrev = bFireNow;
		As->Move->FireYawDeg = GRi.Yaw; As->Move->FirePitchDeg = 3.f;
		As->Move->bSkillQ = false; As->Move->bSkillF = false; As->Move->bSkillAlt = false;
		if (GRi.Step == 1 && T >= 6.0f)
		{
			As->Sk.SilenceT = 1.0f;
			GRi.Rej0 = RiOdRejects;
			GRi.Step = 2;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 70: 封印 1.0 秒を掛けた（6.3 秒の E = 退けるはず）"), T);
		}
		if (GRi.Step == 2 && T >= 7.5f)
		{
			GRi.RejSeal = RiOdRejects - GRi.Rej0;
			GRi.Step = 3;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 70: 封印中の E → 退けた %d・始まり %d 回（封印の残り %.2f 秒）"), T, GRi.RejSeal, GRi.NOd, FMath::Max(K.SilenceT, 0.f));
		}
		bool bE = (T >= 6.3f && T < 6.45f) || (T >= 8.0f && T < 8.15f);
		if (GRi.NOd >= 1)
		{
			const float S1 = GRi.OdStart[0];
			if (Tn >= S1 + 13.0f && Tn < S1 + 13.15f) { bE = true; }
			if (Tn >= S1 + 14.1f && Tn < S1 + 14.25f) { bE = true; }
			if (GRi.Step == 3 && Tn >= S1 + 13.6f)
			{
				GRi.RejCd = RiOdRejects - GRi.Rej0 - FMath::Max(GRi.RejSeal, 0);
				GRi.Step = 4;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 70: 1 回目 + 13.0 秒の E → 退けた %d・始まり %d 回（再使用が明けるまで %.2f 秒）"), T, GRi.RejCd, GRi.NOd, K.OdReadyAt - Tn);
			}
		}
		As->Move->bSkillE = bE;
		const float EndAt = (GRi.NOd >= 2) ? GRi.OdStart[1] + Ri::OdSec + Ri::HeatSec + 2.0f : -1.f;
		if (GRi.Step < 9 && ((EndAt > 0.f && Tn >= EndAt) || T >= 34.f))
		{
			GRi.Step = 9;
			As->Move->bFire = false;
			auto Rate = [](int64 N, double S) { return S > 0.0 ? double(N) / S : 0.0; };
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 70 まとめ（口 %d）: ふつう %lld 発 / %.2f 秒 = %.2f /秒 ｜ オーバードライブ 1 回目 %lld 発 / %.2f 秒 = %.2f /秒・2 回目 %lld 発 / %.2f 秒 = %.2f /秒 ｜ 過熱 1 回目 %lld 発 / %.2f 秒・2 回目 %lld 発 / %.2f 秒 ｜ 始まり %d 回（1 回目 → 2 回目 %.2f 秒）｜ 退けた: 封印中 %d・1 回目 + 13 秒 %d"),
			       RRi, GRi.NShot[0], GRi.PhSec[0], Rate(GRi.NShot[0], GRi.PhSec[0]),
			       GRi.NShotOd[0], GRi.SecOd[0], Rate(GRi.NShotOd[0], GRi.SecOd[0]), GRi.NShotOd[1], GRi.SecOd[1], Rate(GRi.NShotOd[1], GRi.SecOd[1]),
			       GRi.NShotHeat[0], GRi.SecHeat[0], GRi.NShotHeat[1], GRi.SecHeat[1],
			       GRi.NOd, (GRi.NOd >= 2) ? GRi.OdStart[1] - GRi.OdStart[0] : -1.f, GRi.RejSeal, GRi.RejCd);
			LogRi(TEXT("台本 70 の終わり"));
		}
		return true;
	}

	// ════ 台本 71 回復の弾（サポートの Q）════
	//   S = サポート・A1 = 20 m 先の味方（間に止めた結晶の壁）・A2 = 向きから 45° の 50 m の味方
	//   4.0〜5.0 A1 を狙って押す → 離す（1 回目）/ 1 回目 + 2.0 押す（再使用 = 退ける）/ + 11.5 押す（残り 0.5 秒 = 退ける）/ + 12.3 空へ向けて押す・離す（ロック無し）
	//   + 13.0 短い押し（刻みが押しを 1 度見たら離す = 2 回目）/ 2 回目 + 12.3 押した印と離した印を同じ回りに注入 / + 13.0 A2 を狙う（3 回目）→ 撃って 0.6 秒で A2 を倒す
	if (Mode == 71)
	{
		if (GRi.Step == 0)
		{
			if (T < 3.f) { return true; }
			AXGearCCPawn* S = Pick(2, -1, {});
			AXGearCCPawn* A1 = S ? Pick(-1, S->Team, { S }) : nullptr;
			AXGearCCPawn* A2 = (S && A1) ? Pick(-1, S->Team, { S, A1 }) : nullptr;
			if (!S || !A1 || !A2) { Fail(TEXT("サポートと味方 2 機がそろわない")); return true; }
			int64 Tr = 0;
			if (!RiTFindSite(W, 0.f, 0.f, 52.f, GRi.C, GRi.Yaw, Tr)) { Fail(TEXT("線 52 m の置く所が見つからない")); return true; }
			const FVector D = FRotator(0.f, GRi.Yaw, 0.f).Vector();
			FCollisionObjectQueryParams Ob;
			Ob.AddObjectTypesToQuery(ECC_WorldStatic);
			const FCollisionQueryParams Qa(SCENE_QUERY_STAT(XGearCCRiTestA2), false);
			FVector A2p = FVector::ZeroVector;
			float A2Deg = 0.f;
			bool bA2 = false;
			const float Tries[4] = { 45.f, -45.f, 60.f, -60.f };   // 照準の 15° の内で A1 と重ならない向き
			for (const float Da : Tries)
			{
				const FVector P = GRi.C + FRotator(0.f, GRi.Yaw + Da, 0.f).Vector() * 5000.f;
				FHitResult H;
				if (!W->LineTraceSingleByObjectType(H, P + FVector(0.f, 0.f, 600.f), P - FVector(0.f, 0.f, 600.f), Ob, Qa)) { continue; }
				if (FMath::Abs(float(H.ImpactPoint.Z) - float(GRi.C.Z)) > 300.f) { continue; }
				if (const UXGearCCBoard* Bd = UXGearCCBoard::Get(W)) { if (RiTBadSpot(Bd, UXGearCCBoard::WorldToMap(P))) { continue; } }   // 拠点の中ではダメージが効かない = 届く前に倒せない
				if (W->OverlapAnyTestByObjectType(FVector(P.X, P.Y, H.ImpactPoint.Z + 140.f), FQuat::Identity, Ob, FCollisionShape::MakeBox(FVector(220.f, 220.f, 80.f)), Qa)) { continue; }
				A2p = FVector(P.X, P.Y, H.ImpactPoint.Z);
				A2Deg = Da;
				bA2 = true;
				break;
			}
			if (!bA2) { Fail(TEXT("A2 を置く所（50 m・± 45〜60°）が見つからない")); return true; }
			AddMon(S, TEXT("サポート")); AddMon(A1, TEXT("A1 味方（20 m・壁の向こう）")); AddMon(A2, TEXT("A2 味方（50 m・届く前に倒す）"));
			Put(S, GRi.C, GRi.Yaw);
			Put(A1, GRi.C + D * 2000.f, GRi.Yaw + 180.f);
			Put(A2, A2p, GRi.Yaw + 180.f);
			// 見通しを塞ぐ結晶の壁 = サポートと A1 の真ん中に止めて置く（XGearCCTestWall.cpp の SpawnStopped と同じ道・置いて 1.0 秒で固まる）
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			const FVector Wp = GRi.C + D * 1000.f;
			if (AXGearCCWall* Wl = W->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), Wp, FRotator(0.f, GRi.Yaw, 0.f), SP))
			{
				Wl->WaveOwner = S;
				Wl->ServerInitWave(S->Team, Wp, GRi.Yaw, Tn, Alt::WaveSpeedMps * 100.f, Alt::WaveMaxM * 100.f);
				Wl->ServerStopWave(Tn, 0.f, TEXT("台本 71 = 見通しを塞ぐ"));
				GRi.Wall = Wl;
			}
			// A1 の HP を上限 − 400 へ（規則の ApplyDamage の口・撃った者なし）
			const float Cut = A1->HP - (A1->MaxHP - 400.f);
			if (Cut > 0.f) { ApplyDamage(A1, Cut, nullptr, TEXT("台本 71")); }
			GRi.HpPrev = A1->HP;
			GRi.Seq0 = S->HealSeq; GRi.HitSeq0 = S->HealHitSeq;
			GRi.Rej0Heal = RiHealRejects; GRi.NoLock0 = RiHealNoLock; GRi.Lost0 = RiHealLost;
			GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71（口 %d）: S %s を %s・向き %.0f°（線の引き %lld 本）｜ A1 %s 20 m 先（HP %.0f / %.0f）｜ A2 %s 向き %+.0f° の 50 m ｜ 壁 %s（10 m 先）"),
			       T, RRi, *Nm(S), *MapS(GRi.C), GRi.Yaw, Tr, *Nm(A1), A1->HP, A1->MaxHP, *Nm(A2), A2Deg, GRi.Wall.IsValid() ? TEXT("置いた") : TEXT("🔴 出せなかった"));
			return true;
		}
		AXGearCCPawn* S = MonP(0);
		AXGearCCPawn* A1 = MonP(1);
		AXGearCCPawn* A2 = MonP(2);
		if (!S || !S->Move || S->bDead || !A1 || !A1->Move || A1->bDead) { Fail(TEXT("サポートか A1 が居なくなった")); return true; }
		HoldOthers();
		S->SetDrive(0.f, 0.f, true); S->Move->bFire = false; S->Move->bSkillE = false; S->Move->bSkillF = false; S->Move->bSkillAlt = false;
		A1->SetDrive(0.f, 0.f, true); Quiet(A1);
		if (A2 && A2->Move && !A2->bDead) { A2->SetDrive(0.f, 0.f, true); Quiet(A2); }
		// 撃った・届いた（前のフレームの規則が書いた全員向けの欄 = 手元の見えと同じ物）
		if (S->HealSeq != GRi.Seq0)
		{
			GRi.Seq0 = S->HealSeq;
			const AXGearCCPawn* To = S->HealTo.Get();
			const float Dm = To ? float(FVector::Dist(S->GetActorLocation(), To->GetActorLocation())) / 100.f : 0.f;
			if (GRi.NFire < 3) { GRi.FireT[GRi.NFire] = S->HealT0; GRi.DurS[GRi.NFire] = S->HealDur; GRi.DistM[GRi.NFire] = Dm; }
			++GRi.NFire;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71: 撃った %d 回目（相手 %s・撃った時刻 %.3f・飛ぶ %.3f 秒・今の距離 %.1f m ÷ 22.5 = %.3f）"),
			       T, GRi.NFire, *Nm(To), S->HealT0, S->HealDur, Dm, Dm / 22.5f);
		}
		if (S->HealHitSeq != GRi.HitSeq0)
		{
			GRi.HitSeq0 = S->HealHitSeq;
			const int32 i = GRi.NHit;
			++GRi.NHit;
			const float Got = A1->HP - GRi.HpPrev;
			if (i < 3) { GRi.ArriveT[i] = Tn; GRi.Healed[i] = Got; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71: 届いた %d 回目（このフレームの時刻 − 撃った時刻 = %.3f 秒・数の上の飛ぶ秒 %.3f）・A1 の HP %.0f → %.0f（%+.0f）"),
			       T, GRi.NHit, (GRi.NFire >= 1) ? Tn - GRi.FireT[FMath::Clamp(GRi.NFire - 1, 0, 2)] : -1.f, (GRi.NFire >= 1) ? GRi.DurS[FMath::Clamp(GRi.NFire - 1, 0, 2)] : -1.f, GRi.HpPrev, A1->HP, Got);
		}
		GRi.HpPrev = A1->HP;
		if (GRi.Base1 < 0.f && GRi.NFire >= 1) { GRi.Base1 = GRi.FireT[0]; }
		if (GRi.Base1 < 0.f && T >= 6.0f) { GRi.Base1 = Tn - 1.0f; UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71: 1 回目が出なかった = 決めた時刻（離した 5.0 秒）で続ける"), T); }
		if (GRi.Base1 >= 0.f && GRi.Base2 < 0.f && GRi.NFire >= 2) { GRi.Base2 = GRi.FireT[1]; }
		if (GRi.Base1 >= 0.f && GRi.Base2 < 0.f && Tn >= GRi.Base1 + 14.5f) { GRi.Base2 = GRi.Base1 + 13.05f; UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71: 2 回目が出なかった = 決めた時刻で続ける"), T); }
		auto YawTo = [&](const AXGearCCPawn* Tg) { return float((Tg->GetActorLocation() - S->GetActorLocation()).Rotation().Yaw); };
		float AimYaw = YawTo(A1), AimPitch = 0.f;
		bool bQ = (T >= 4.0f && T < 5.0f);   // 1 回目（壁越しの A1）
		if (bQ)
		{
			++GRi.LockFrames;
			if (S->Sk.QLock.Get() == A1) { ++GRi.LockA1; }
		}
		if (T >= 4.5f && !GRi.bLosDone)
		{
			GRi.bLosDone = true;
			FHitResult H;
			FCollisionObjectQueryParams Ob;
			Ob.AddObjectTypesToQuery(ECC_WorldStatic);
			Ob.AddObjectTypesToQuery(ECC_WorldDynamic);
			FCollisionQueryParams Qp(SCENE_QUERY_STAT(XGearCCRiTestLos), false);
			Qp.AddIgnoredActor(S);
			Qp.AddIgnoredActor(A1);
			GRi.bWallBlocks = W->LineTraceSingleByObjectType(H, S->GetActorLocation() + FVector(0.f, 0.f, 60.f), A1->GetActorLocation() + FVector(0.f, 0.f, 60.f), Ob, Qp);
			GRi.WallHit = (GRi.bWallBlocks && H.GetActor()) ? FString::Printf(TEXT("%s %s"), *H.GetActor()->GetClass()->GetName(), *H.GetActor()->GetName()) : FString(TEXT("なし"));
			const AXGearCCPawn* Ln = S->NetSkill.QLock.Get();
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71: 見通し（S の目 → A1 の目）= %s（当たった物 %s）｜ 規則のロック %s・持ち主の器のロック %s"),
			       T, GRi.bWallBlocks ? TEXT("塞がれている") : TEXT("通っている"), *GRi.WallHit, *Nm(S->Sk.QLock.Get()), *Nm(Ln));
		}
		if (GRi.Base1 >= 0.f)
		{
			const float B1 = GRi.Base1;
			if (Tn >= B1 + 2.0f && Tn < B1 + 2.3f) { bQ = true; }   // 再使用の中に押す（退ける）・離す（何も出ない）
			if (Tn >= B1 + 11.0f && !GRi.bDmg2)
			{
				GRi.bDmg2 = true;
				const float Cut = A1->HP - (A1->MaxHP - 400.f);
				if (Cut > 0.f) { ApplyDamage(A1, Cut, nullptr, TEXT("台本 71")); }
				GRi.HpPrev = A1->HP;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71: A1 の HP を上限 − 400 へ戻した（%.0f）"), T, A1->HP);
			}
			if (Tn >= B1 + 11.5f && Tn < B1 + 11.65f) { bQ = true; }   // 再使用の残り 0.5 秒（退ける）
			if (Tn >= B1 + 12.3f && Tn < B1 + 12.7f) { bQ = true; AimYaw = GRi.Yaw; AimPitch = 75.f; }   // 空へ向けて押す・離す = ロック無し
			if (Tn >= B1 + 13.0f && !GRi.bTapDone)   // 短い押し: 刻みが押しを 1 度見たら離す
			{
				bQ = true;
				++GRi.TapFrames;
				if (S->Move->bPrevSkQ)
				{
					bQ = false;
					GRi.bTapDone = true;
					UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71: 短い押し = 刻みが押しを見た → 離す（押していたフレーム %d・規則のロック %s）"), T, GRi.TapFrames, *Nm(S->Sk.QLock.Get()));
				}
			}
		}
		if (GRi.Base2 >= 0.f)
		{
			const float B2 = GRi.Base2;
			if (Tn >= B2 + 12.3f && !GRi.bInjDone)
			{
				GRi.bInjDone = true;
				GRi.InjT = Tn; GRi.InjReady0 = S->Sk.HealReadyAt; GRi.InjSeq0 = S->HealSeq;
				S->Move->SkillEdge |= uint8(1 | 16);   // 押した印と離した印を同じ回りに入れる（入力の経路は通らない = 規則の決まりだけを見る）
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71: 印の注入 = 押した + 離したを同じ回りに（照準 = A1・刻みの押し %d・前のロック %s・再使用が明ける %.3f）"),
				       T, S->Move->bPrevSkQ ? 1 : 0, *Nm(S->Sk.QLock.Get()), S->Sk.HealReadyAt);
			}
			if (GRi.bInjDone && !GRi.bInjLogged && Tn >= GRi.InjT + 0.4f)
			{
				GRi.bInjLogged = true;
				GRi.bInjFired = S->HealSeq != GRi.InjSeq0;
				GRi.bInjCd = S->Sk.HealReadyAt != GRi.InjReady0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71: 印の注入の結果 = 撃った %s（撃った数 %d → %d）・再使用が始まった %s（明け %.3f → %.3f）"),
				       T, RiTYN(GRi.bInjFired), int32(GRi.InjSeq0), int32(S->HealSeq), RiTYN(GRi.bInjCd), GRi.InjReady0, S->Sk.HealReadyAt);
			}
			if (Tn >= B2 + 13.0f && Tn < B2 + 13.4f && A2 && !A2->bDead) { bQ = true; AimYaw = YawTo(A2); }   // 3 回目（A2・50 m）
		}
		if (GRi.NFire >= 3 && !GRi.bKillDone && Tn >= GRi.FireT[2] + 0.6f && A2 && !A2->bDead)
		{
			GRi.bKillDone = true;
			GRi.ReadyAtKill = S->Sk.HealReadyAt;
			ApplyDamage(A2, 1.0e6f, nullptr, TEXT("台本 71（届く前に倒す）"));
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 71: A2 を倒した（3 回目は撃って %.2f 秒で届くはずだった・倒れた %d）・再使用が明ける %.3f"), T, GRi.DurS[2], A2->bDead ? 1 : 0, S->Sk.HealReadyAt);
		}
		S->Move->bSkillQ = bQ && GRi.Step < 9;
		S->Move->FireYawDeg = AimYaw; S->Move->FirePitchDeg = AimPitch;
		if (GRi.Step < 9 && ((GRi.NFire >= 3 && Tn >= GRi.FireT[2] + 4.0f) || T >= 45.f))
		{
			GRi.Step = 9;
			const bool bRefund = GRi.ReadyAtKill >= 0.f && S->Sk.HealReadyAt != GRi.ReadyAtKill;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 71 まとめ（口 %d）: 撃った %d・届いた %d・ロック無しで離した %d・押した時に退けた %d・届く前に消えた %d ｜ 1 回目: 見通し %s（%s）・押していた %d フレームのうち A1 にロック %d・距離 %.1f m・飛ぶ %.3f 秒（÷ 22.5 = %.3f）・届いたフレーム − 撃った = %.3f 秒・回復 %+.0f"),
			       RRi, GRi.NFire, GRi.NHit, RiHealNoLock - GRi.NoLock0, RiHealRejects - GRi.Rej0Heal, RiHealLost - GRi.Lost0,
			       GRi.bWallBlocks ? TEXT("塞がれている") : TEXT("通っている"), *GRi.WallHit, GRi.LockFrames, GRi.LockA1, GRi.DistM[0], GRi.DurS[0], GRi.DistM[0] / 22.5f,
			       GRi.ArriveT[0] >= 0.f ? GRi.ArriveT[0] - GRi.FireT[0] : -1.f, GRi.Healed[0]);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 71 まとめ（続き）: 2 回目（短い押し %d フレーム）= 1 回目から %.2f 秒・回復 %+.0f ｜ 注入（押した + 離したを同じ回り）= 撃った %s・再使用が始まった %s ｜ 3 回目（A2・%.1f m・飛ぶ %.2f 秒）= 届く前に倒した → 届いた数 %d（3 なら 🔴）・再使用の明けが変わった %s（変わらない = 戻らない）"),
			       GRi.TapFrames, (GRi.FireT[1] >= 0.f && GRi.FireT[0] >= 0.f) ? GRi.FireT[1] - GRi.FireT[0] : -1.f, GRi.Healed[1],
			       RiTYN(GRi.bInjFired), RiTYN(GRi.bInjCd), GRi.DistM[2], GRi.DurS[2], GRi.NHit, RiTYN(bRefund));
			LogRi(TEXT("台本 71 の終わり"));
		}
		return true;
	}

	// ════ 台本 72 スローフィールド（ディフェンダーの F）════
	//   🔴 段 2b（docs/100 §12.3 = 場の床の上に居る間）: M[0] D 本人（真ん中に居続ける = 遅くならない）・M[1] F1 敵（突き出す前から床の上で止まっている = 150 + 毎秒 40 → 場 + 4 秒で縁の外 15.6 m へ = 2 秒は遅い）・
	//   M[2] F2 敵（場 + 3 秒に床の上 = 後から入った = 150 なし・毎秒 40）・M[3] F3 敵（外から走り抜ける）・M[4] F4 敵（縁のすぐ外 14.5 m = 何も起きない）・M[5] A1 味方（床の上 = 遅い・ダメージなし）
	//   3.0 D は出撃点（自陣の拠点の区画の中）で奥の手 100 → 3.5 F（出せないはず）/ 4.0 場所 / 4.5 F（場）/ 場 + 1.0 F3 走る / + 3.0 F2 を床の上へ / + 4.0 F1 を縁の外へ / + 8.0 場の終わり / + 11.5 まとめ
	if (Mode == 72)
	{
		if (GRi.Step == 0)
		{
			if (T < 3.f) { return true; }
			AXGearCCPawn *D = nullptr, *F1 = nullptr, *F2 = nullptr, *F3 = nullptr, *F4 = nullptr, *A1 = nullptr;
			for (int32 Tm = 0; Tm < 2; ++Tm)   // 人の機体（bot でない）が入るチームでも組めるよう、両チームのディフェンダーを試す
			{
				D = Pick(1, Tm, {});
				if (!D) { continue; }
				F1 = Pick(-1, 1 - Tm, {});
				F2 = F1 ? Pick(-1, 1 - Tm, { F1 }) : nullptr;
				F3 = F2 ? Pick(-1, 1 - Tm, { F1, F2 }) : nullptr;
				F4 = F3 ? Pick(-1, 1 - Tm, { F1, F2, F3 }) : nullptr;
				A1 = Pick(-1, Tm, { D });
				if (F1 && F2 && F3 && F4 && A1) { break; }
				D = nullptr;
			}
			if (!D) { Fail(TEXT("ディフェンダー・敵 4 機・味方 1 機がそろわない")); return true; }
			AddMon(D, TEXT("D 本人・真ん中")); AddMon(F1, TEXT("F1 敵・突き出す前から床の上")); AddMon(F2, TEXT("F2 敵・後から床の上")); AddMon(F3, TEXT("F3 敵・走り抜ける"));
			AddMon(F4, TEXT("F4 敵・縁のすぐ外")); AddMon(A1, TEXT("A1 味方・床の上"));
			D->Sk.Ult = 100.f;
			GRi.bBaseIn = D->InOwnBaseZone();
			GRi.Rej0 = RiSlowRejects;
			GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72（口 %d）: D %s は出撃点（自陣の拠点の区画の中 = %s）・奥の手 100 → 3.5 F = 出せないはず"), T, RRi, *Nm(D), RiTYN(GRi.bBaseIn));
			FString Tb; GRi.WhereBad = RiTWhereTable(Tb);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: 「場の床の上に居るか」の表 =%s %s"), T, *Tb, GRi.WhereBad == 0 ? TEXT("✅") : TEXT("❌"));
			return true;
		}
		HoldOthers();
		AXGearCCPawn* D = MonP(0);
		if (!D || !D->Move || D->bDead) { Fail(TEXT("D が居なくなった")); return true; }
		for (int32 i = 0; i < GRi.M.Num(); ++i)
		{
			AXGearCCPawn* P = MonP(i);
			if (!P || !P->Move || P->bDead) { continue; }
			Quiet(P);
			if (!(i == 3 && GRi.bRun)) { P->SetDrive(0.f, 0.f, true); }
		}
		// 場の局所の置き場（cm）: F1 → 縁の外・F2・F4（縁のすぐ外 14.5 m）・A1・F3 の線の横
		constexpr float F1x = 600.f, F1y = 500.f, F1ox = 0.f, F1oy = -1560.f, F2x = -600.f, F2y = 500.f, F4x = 0.f, F4y = 1450.f, A1x = 0.f, A1y = 900.f, RunLy = -500.f;
		if (GRi.Step == 1)
		{
			D->Move->bSkillF = (T >= 3.5f && T < 3.65f);
			if (T >= 4.0f)
			{
				GRi.BaseRej = RiSlowRejects - GRi.Rej0;
				GRi.BaseUlt = D->Sk.Ult;
				GRi.BaseFields = 0;
				for (int32 i = 0; i < GS->Fields.Num(); ++i) { if (FieldOwners.IsValidIndex(i) && FieldOwners[i].Get() == D) { ++GRi.BaseFields; } }
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: 拠点の中の F → 退けた %d・奥の手 %.0f（減っていない = 100）・D の場 %d"), T, GRi.BaseRej, GRi.BaseUlt, GRi.BaseFields);
				GRi.Step = 2;
			}
			return true;
		}
		if (GRi.Step == 2)
		{
			int64 Tr = 0;
			const float Lines[3][2] = { { 45.f, 55.f }, { 35.f, 45.f }, { 22.f, 30.f } };
			bool bSite = false;
			for (int32 Li = 0; Li < 3 && !bSite; ++Li)
			{
				bSite = RiTFindSite(W, 13.f, Lines[Li][0], Lines[Li][1], GRi.C, GRi.Yaw, Tr);
				if (bSite) { GRi.LineBack = Lines[Li][0]; GRi.LineFwd = Lines[Li][1]; }
			}
			if (!bSite) { Fail(TEXT("場（半径 13 m）と走る線の置く所が見つからない")); return true; }
			AXGearCCPawn* F1 = MonP(1); AXGearCCPawn* F3 = MonP(3); AXGearCCPawn* F4 = MonP(4); AXGearCCPawn* A1 = MonP(5);
			if (!F1 || !F3 || !F4 || !A1) { Fail(TEXT("台本の機体が居なくなった")); return true; }
			Put(D, GRi.C, GRi.Yaw);
			D->Sk.Ult = 100.f;
			GRi.PredPos = FVector(FMath::RoundToFloat(GRi.C.X), FMath::RoundToFloat(GRi.C.Y), GRi.C.Z);
			GRi.PredYaw = float(FMath::RoundToInt(FRotator::ClampAxis(GRi.Yaw)));
			auto At = [&](float Lx, float Ly) { return RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, Lx, Ly); };
			GRi.RunY = RunLy;
			Put(F1, At(F1x, F1y), GRi.Yaw);
			Put(A1, At(A1x, A1y), GRi.Yaw);
			Put(F4, At(F4x, F4y), GRi.Yaw);
			Put(F3, At(-GRi.LineBack * 100.f, GRi.RunY), GRi.Yaw);
			for (FRiMon& Mn : GRi.M) { if (const AXGearCCPawn* P = Mn.P.Get()) { Mn.Hp0 = P->HP; } }
			GRi.M[2].Hp0 = -1.f;   // F2 は床の上に置いた時から
			GRi.Step = 3;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: 場所 %s・向き %.0f°（走る線 後ろ %.0f m・前 %.0f m・線の引き %lld 本）｜ F1・A1 → 床の上・F3 → 線の始め（局所 Y %.0f cm）・F4 → 縁のすぐ外 %.2f m"),
			       T, *MapS(GRi.C), GRi.Yaw, GRi.LineBack, GRi.LineFwd, Tr, GRi.RunY, F4y / 100.f);
			return true;
		}
		if (GRi.Step == 3)
		{
			D->Move->bSkillF = (T >= 4.5f && T < 4.65f);
			for (int32 i = 0; i < GS->Fields.Num(); ++i)
			{
				if (!FieldOwners.IsValidIndex(i) || FieldOwners[i].Get() != D) { continue; }
				if (GS->Fields[i].Kind == 8 && FVector::Dist2D(FVector(GS->Fields[i].Pos), GRi.C) > 600.f) { continue; }   // 出撃点で置けてしまった場（拠点の外だった時）と見分ける
				GRi.Fd = GS->Fields[i];
				GRi.bHaveField = true;
				GRi.Ts = (GRi.Fd.Kind == 8) ? GRi.Fd.StartTime : Tn;   // アンカー（口 0）= 置いた時刻の欄が無い = 見つけた時刻
				GRi.Step = 4;
				GRi.PrevNow = double(Tn);
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: 場が置かれた = 種類 %d・床 (%.0f, %.0f, %.0f)（予想との差 %.1f cm）・向き %.0f°（予想 %.0f°）・半径 %.1f m・始め %.3f・終わり %.3f（%.2f 秒）・離れて %.2f 秒・味方 %d %%・敵 %d %%"),
				       T, int32(GRi.Fd.Kind), GRi.Fd.Pos.X, GRi.Fd.Pos.Y, GRi.Fd.Pos.Z, float(FVector::Dist2D(FVector(GRi.Fd.Pos), GRi.PredPos)), GRi.Fd.Yaw, GRi.PredYaw, GRi.Fd.R,
				       GRi.Fd.StartTime, GRi.Fd.EndTime, GRi.Fd.EndTime - GRi.Ts, GRi.Fd.Len, int32(GRi.Fd.AllyPct), int32(GRi.Fd.FoePct));
				break;
			}
			if (GRi.Step == 3 && T >= 6.5f) { Fail(TEXT("場が置かれない")); }
			return true;
		}
		// ---- 場の間（Step 4〜）----
		if (GRi.Step >= 9) { return true; }   // まとめの後は何もしない（口 0 で 0.5 秒ごとの行が出続けた）
		const bool b8 = GRi.Fd.Kind == 8;
		const FVector FPos = b8 ? FVector(GRi.Fd.Pos) : GRi.PredPos;
		const float FYaw = b8 ? GRi.Fd.Yaw : GRi.PredYaw;
		auto At = [&](float Lx, float Ly) { return RiTFieldLocalToWorld(FPos, FYaw, Ri::SlowRM, Lx, Ly); };
		const float Age = Tn - GRi.Ts;
		AXGearCCPawn* F1 = MonP(1); AXGearCCPawn* F2 = MonP(2); AXGearCCPawn* F3 = MonP(3);
		if (GRi.Step == 4 && Age >= 1.0f) { GRi.bRun = true; GRi.Step = 5; UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: 場 + %.2f 秒 F3 が走り始めた（表の最高速 %.1f m/s）"), T, Age, F3 ? F3->Move->VMaxMps : 0.f); }
		if (GRi.Step == 5 && Age >= 3.0f)
		{
			if (F2) { Put(F2, At(F2x, F2y), GRi.Yaw); GRi.M[2].Hp0 = F2->HP; }
			GRi.Step = 6;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: 場 + %.2f 秒 F2 を床の上へ（後から入った = 150 は受けないはず）"), T, Age);
		}
		if (GRi.Step == 6 && Age >= 4.0f)
		{
			if (F1) { Put(F1, At(F1ox, F1oy), GRi.Yaw); }
			GRi.Step = 7;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: 場 + %.2f 秒 F1 を縁の外 %.1f m へ移した（出て 2 秒は遅いはず・ダメージは止まるはず）"), T, Age, FMath::Abs(F1oy) / 100.f);
		}
		if (GRi.bRun && F3 && !F3->bDead)
		{
			if (RiTFieldLocalX(FPos, FYaw, Ri::SlowRM, F3->GetActorLocation()) >= GRi.LineFwd * 100.f)
			{
				GRi.bRun = false;
				F3->SetDrive(0.f, 0.f, true);
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: F3 が線の端（前 %.0f m）= 止める"), T, GRi.LineFwd);
			}
			else { F3->SetDrive(1.f, 0.f, false); }
		}
		// 毎フレームの控え（規則のダメージ = このフレームの時刻で床の上か・運動 = 最後の刻みの床の上か・遅さ）
		const double Dt = (GRi.PrevNow >= 0.0) ? double(Tn) - GRi.PrevNow : 0.0;
		GRi.PrevNow = double(Tn);
		for (int32 i = 0; i < GRi.M.Num(); ++i)
		{
			FRiMon& Mn = GRi.M[i];
			AXGearCCPawn* P = Mn.P.Get();
			if (!P || !P->Move || P->bDead || Mn.Hp0 < 0.f) { continue; }
			const bool bFrame = b8 && RiTOnField(GRi.Fd, P, Tn);
			const bool bStep = P->Move->bStakeTouchStep;
			const bool bSlow = P->Move->StakeSlowNow();
			if (bFrame) { Mn.TouchSec += Dt; if (!Mn.bEverTouch) { Mn.bEverTouch = true; Mn.FirstTouchNow = Tn; } }
			if (bSlow) { Mn.SlowSec += Dt; }
			Mn.MinK = FMath::Min(Mn.MinK, P->Move->StakeKStep);
			Mn.HpMin = FMath::Min(Mn.HpMin, P->HP);
			if (i != 0)
			{
				if (bStep && !bFrame) { ++Mn.StepNotFrame; }
				else if (!bStep && bFrame) { ++Mn.FrameNotStep; }
				else if (bStep && bFrame) { ++Mn.Both; }
			}
			else
			{
				if (bFrame) { ++GRi.SelfTouchFrames; }
				if (bSlow) { ++GRi.SelfSlowFrames; }
			}
			if (bStep) { Mn.LastTouchClk = P->Move->ClkStep; Mn.LastSlowClk = P->Move->StakeSlowClk; Mn.LastTouchNow = Tn; }
			if (Mn.bPrevSlow && !bSlow)
			{
				Mn.SlowEndNow = Tn; Mn.SlowEndClk = P->Move->ClkStep;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: 遅さが切れた %s ｜ 最後に触れた刻み %d → 切れた刻み %d（%d 刻み = %.3f 秒）・触れた時の終わりの刻み − 触れた刻み = %d（= %.3f 秒）・フレームの時刻の差 %.3f 秒"),
				       T, *Mn.Who, Mn.LastTouchClk, Mn.SlowEndClk, Mn.SlowEndClk - Mn.LastTouchClk, float(Mn.SlowEndClk - Mn.LastTouchClk) * P->Move->FixedDt,
				       Mn.LastSlowClk - Mn.LastTouchClk, float(Mn.LastSlowClk - Mn.LastTouchClk) * P->Move->FixedDt, Mn.LastTouchNow >= 0.f ? Tn - Mn.LastTouchNow : -1.f);
			}
			Mn.bPrevSlow = bSlow;
			const float V = RiTSpeedMps(P);
			if (!Mn.bEverTouch && !bSlow) { Mn.VFree = FMath::Max(Mn.VFree, V); }
			if (bSlow) { Mn.VSlowMin = FMath::Min(Mn.VSlowMin, V); Mn.VSlowLast = V; }
			if (Mn.SlowEndNow > 0.f && Mn.VAfter < 0.f && Tn >= Mn.SlowEndNow + 1.0f) { Mn.VAfter = V; }
		}
		if (Age >= GRi.NextLogT)
		{
			GRi.NextLogT = FMath::FloorToFloat(Age * 2.f) / 2.f + 0.5f;
			FString Row;
			for (int32 i = 0; i < GRi.M.Num(); ++i)
			{
				const AXGearCCPawn* P = MonP(i);
				if (!P || !P->Move) { continue; }
				const bool bFrame = b8 && RiTOnField(GRi.Fd, P, Tn);
				Row += FString::Printf(TEXT(" ｜ %s 触%d 遅%d k%.2f 区%d SpK%.2f v%.1f HP%.0f r%.2f"), (i == 0) ? TEXT("D") : (i == 5 ? TEXT("A1") : *FString::Printf(TEXT("F%d"), i)),
				                       bFrame ? 1 : 0, P->Move->StakeSlowNow() ? 1 : 0, P->Move->StakeKStep, P->Move->bInSlowField ? 1 : 0, P->Move->SpeedK, RiTSpeedMps(P), P->HP, float(FVector::Dist2D(P->GetActorLocation(), FVector(GRi.Fd.Pos))) / 100.f);   // r = 場の真ん中からの水平の距離 m
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72 場 + %.1f 秒%s"), T, Age, *Row);
		}
		if (!GRi.bGoneChecked && Tn >= GRi.Fd.EndTime + 0.65f)
		{
			GRi.bGoneChecked = true;
			int32 Still = 0;
			for (int32 i = 0; i < GS->Fields.Num(); ++i) { if (FieldOwners.IsValidIndex(i) && FieldOwners[i].Get() == D) { ++Still; } }
			GRi.bGoneOk = Still == 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 72: 終わり + 0.65 秒 = D の場が配列に %d（0 = 外れた）"), T, Still);
		}
		if (GRi.Step < 9 && Tn >= GRi.Fd.EndTime + 3.5f)
		{
			GRi.Step = 9;
			for (int32 i = 0; i < GRi.M.Num(); ++i)
			{
				const FRiMon& Mn = GRi.M[i];
				const AXGearCCPawn* P = Mn.P.Get();
				if (!P || !P->Move) { continue; }
				const bool bBurst = b8 && P->Sk.StakeBurstAt >= GRi.Fd.StartTime;
				const float HpLow = (Mn.HpMin < 1.0e8f) ? FMath::Min(Mn.HpMin, P->HP) : P->HP;
				const float Lost = (Mn.Hp0 >= 0.f) ? Mn.Hp0 - HpLow : 0.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 72 まとめ %s（%s）: HP %.0f → 最小 %.0f（減り %.0f・まとめの時 %.0f）・突き出しを受けた %s ｜ 触れていた %.2f 秒（× 40 = %.0f）・遅かった %.2f 秒・倍率の最小 %.2f ｜ 刻みだけ触れた %d・フレームだけ %d・両方 %d ｜ 速さ: 触れる前の最大 %.1f・遅い間の最後 %.1f（比 %.3f）・遅い間の最小 %.1f・切れて 1 秒後 %.1f m/s・表の最高速 %.1f"),
				       *Mn.Who, *Nm(P), Mn.Hp0, HpLow, Lost, P->HP, RiTYN(bBurst), Mn.TouchSec, Mn.TouchSec * Ri::SlowDps, Mn.SlowSec, Mn.MinK, Mn.StepNotFrame, Mn.FrameNotStep, Mn.Both,
				       Mn.VFree, Mn.VSlowLast, Mn.VFree > 0.f ? Mn.VSlowLast / Mn.VFree : 0.f, Mn.VSlowMin < 1.0e8f ? Mn.VSlowMin : -1.f, Mn.VAfter, P->Move->VMaxMps);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 72 まとめ（口 %d）: 拠点の中の F → 退けた %d・奥の手 %.0f・場 %d ｜ 場の種類 %d ｜ 本人: 床の上に居たフレーム %d のうち遅かった %d ｜ 表の外れ %d 行 ｜ 終わり + 0.5 秒で配列から外れた %s"),
			       RRi, GRi.BaseRej, GRi.BaseUlt, GRi.BaseFields, int32(GRi.Fd.Kind), GRi.SelfTouchFrames, GRi.SelfSlowFrames, GRi.WhereBad, RiTYN(GRi.bGoneOk));
			LogRi(TEXT("台本 72 の終わり"));
		}
		return true;
	}

	// ════ 台本 73 分身（杭の減速の残りの写し = 監査 破-1）════
	//   M[0] D・M[1] J（相手のチームのジャマー）。J を束 24 に置く → 場 + 2.0 秒で場の外（局所 15.5 m）へ移す（触れていない・遅さは 2 秒残る）→ + 2.3 秒 Q（分身）・前へ走る
	//   分身が出てから 2.5 秒、本物と分身 2 体の遅さ（刻み）・旗 128・倍率・速さを毎フレーム比べる。陰性対照 = xgear.CCRiDecoyNoCopy 1
	if (Mode == 73)
	{
		if (GRi.Step == 0)
		{
			if (T < 3.f) { return true; }
			AXGearCCPawn *D = nullptr, *J = nullptr;
			for (int32 Tm = 0; Tm < 2 && !(D && J); ++Tm)   // 相手のジャマーが人の機体なら、もう一方のチームの組で
			{
				D = Pick(1, Tm, {});
				J = D ? Pick(4, 1 - Tm, {}) : nullptr;
			}
			if (!D || !J) { Fail(TEXT("ディフェンダーと相手のジャマーがそろわない")); return true; }
			int64 Tr = 0;
			bool bSite = RiTFindSite(W, 13.f, 0.f, 55.f, GRi.C, GRi.Yaw, Tr);
			if (!bSite) { bSite = RiTFindSite(W, 13.f, 0.f, 40.f, GRi.C, GRi.Yaw, Tr); }
			if (!bSite) { Fail(TEXT("場と走る線の置く所が見つからない")); return true; }
			AddMon(D, TEXT("D")); AddMon(J, TEXT("J 本物"));
			Put(D, GRi.C, GRi.Yaw);
			D->Sk.Ult = 100.f;
			GRi.PredPos = FVector(FMath::RoundToFloat(GRi.C.X), FMath::RoundToFloat(GRi.C.Y), GRi.C.Z);
			GRi.PredYaw = float(FMath::RoundToInt(FRotator::ClampAxis(GRi.Yaw)));
			Put(J, RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, 600.f, 500.f), GRi.Yaw);   // 🔴 段 2b: 床の上（真ん中から 7.8 m）
			GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 73（口 %d・写さない口 %d）: D %s を %s・向き %.0f°（線の引き %lld 本）・J %s を床の上へ"),
			       T, RRi, XGearCCTestRi::DecoyNoCopy() ? 1 : 0, *Nm(D), *MapS(GRi.C), GRi.Yaw, Tr, *Nm(J));
			return true;
		}
		HoldOthers();
		AXGearCCPawn* D = MonP(0);
		AXGearCCPawn* J = MonP(1);
		if (!D || !D->Move || D->bDead || !J || !J->Move || J->bDead) { Fail(TEXT("D か J が居なくなった")); return true; }
		D->SetDrive(0.f, 0.f, true); Quiet(D);
		Quiet(J);
		if (GRi.Step == 1)
		{
			J->SetDrive(0.f, 0.f, true);
			D->Move->bSkillF = (T >= 3.5f && T < 3.65f);
			for (int32 i = 0; i < GS->Fields.Num(); ++i)
			{
				if (!FieldOwners.IsValidIndex(i) || FieldOwners[i].Get() != D) { continue; }
				GRi.Fd = GS->Fields[i];
				GRi.bHaveField = true;
				GRi.Ts = (GRi.Fd.Kind == 8) ? GRi.Fd.StartTime : Tn;
				GRi.Step = 2;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 73: 場が置かれた = 種類 %d・始め %.3f・終わり %.3f"), T, int32(GRi.Fd.Kind), GRi.Fd.StartTime, GRi.Fd.EndTime);
				break;
			}
			if (GRi.Step == 1 && T >= 5.5f) { Fail(TEXT("場が置かれない")); }
			return true;
		}
		const float Age = Tn - GRi.Ts;
		if (GRi.Step == 2)
		{
			J->SetDrive(0.f, 0.f, true);
			if (Age >= 2.0f)
			{
				Put(J, RiTFieldLocalToWorld(FVector(GRi.Fd.Pos), GRi.Fd.Yaw, FMath::Max(GRi.Fd.R, 1.f), 1550.f, 500.f), GRi.Yaw);
				GRi.Step = 3;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 73: 場 + %.2f 秒 J を場の外（局所 15.5 m）へ ｜ J の遅さ %d（残り %.2f 秒・倍率 %.2f）・突き出し %s"),
				       T, Age, J->Move->StakeSlowNow() ? 1 : 0, J->Move->StakeSlowLeftSec(), J->Move->StakeKStep, RiTYN(J->Sk.StakeBurstAt >= GRi.Fd.StartTime));
			}
			return true;
		}
		if (GRi.Step == 3)
		{
			J->Move->bSkillQ = (Age >= 2.3f && Age < 2.45f);
			J->SetDrive(Age >= 2.3f ? 1.f : 0.f, 0.f, Age < 2.3f);
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
			{
				AXGearCCPawn* Dd = Dw.Get();
				if (Dd && Dd->DecoyOf.Get() == J && !GRi.Dec.Contains(Dd)) { GRi.Dec.Add(Dd); }
			}
			if (GRi.Dec.Num() >= 2)
			{
				GRi.DecT = Tn;
				GRi.Step = 4;
				GRi.bPrevSlowJ = J->Move->StakeSlowNow();
				GRi.LeftJ0 = J->Move->StakeSlowClk - J->Move->ClkStep;
				GRi.LeftSecJ0 = J->Move->StakeSlowLeftSec();
				FString Rw;
				for (int32 k = 0; k < 2; ++k)
				{
					const AXGearCCPawn* Dd = GRi.Dec[k].Get();
					if (!Dd || !Dd->Move) { continue; }
					GRi.bPrevSlowD[k] = Dd->Move->StakeSlowNow();
					GRi.LeftD0[k] = Dd->Move->StakeSlowClk - Dd->Move->ClkStep;
					Rw += FString::Printf(TEXT(" ｜ 分身 %d %s: 遅さ %d・刻みの時計 %d・終わりの刻み %d（残り %d 刻み）"), k + 1, *Dd->GetName(), Dd->Move->StakeSlowNow() ? 1 : 0, Dd->Move->ClkStep, Dd->Move->StakeSlowClk, GRi.LeftD0[k]);
				}
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 73: 分身が出た（場 + %.2f 秒）｜ 本物: 遅さ %d・刻みの時計 %d・終わりの刻み %d（残り %d 刻み = %.2f 秒）%s"),
				       T, Age, GRi.bPrevSlowJ ? 1 : 0, J->Move->ClkStep, J->Move->StakeSlowClk, GRi.LeftJ0, GRi.LeftSecJ0, *Rw);
			}
			if (GRi.Step == 3 && Age >= 3.5f) { Fail(TEXT("分身が出ない")); }
			return true;
		}
		J->SetDrive(1.f, 0.f, false);
		if (GRi.Step == 4)
		{
			const bool bSJ = J->Move->StakeSlowNow();
			const bool bBJ = (J->StatusBits & 128) != 0;
			++GRi.DecFrames;
			if (GRi.bPrevSlowJ && !bSJ) { GRi.SlowEndJ = Tn; }
			GRi.bPrevSlowJ = bSJ;
			FString Rw;
			for (int32 k = 0; k < 2; ++k)
			{
				const AXGearCCPawn* Dd = GRi.Dec[k].Get();
				if (!Dd || !Dd->Move) { continue; }
				const bool bSD = Dd->Move->StakeSlowNow();
				const bool bBD = (Dd->StatusBits & 128) != 0;
				if (bSD != bSJ) { ++GRi.DecSlowDiff[k]; }
				if (bBD != bBJ) { ++GRi.DecBitDiff[k]; }
				if (GRi.bPrevSlowD[k] && !bSD) { GRi.SlowEndD[k] = Tn; }
				GRi.bPrevSlowD[k] = bSD;
				Rw += FString::Printf(TEXT(" ｜ 分身 %d 遅%d 旗%d k%.2f v%.1f"), k + 1, bSD ? 1 : 0, bBD ? 1 : 0, Dd->Move->StakeKStep, RiTSpeedMps(Dd));
			}
			if (Tn >= GRi.NextLogT)
			{
				GRi.NextLogT = Tn + 0.25f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 73 分身 + %.2f 秒 ｜ 本物 遅%d 旗%d k%.2f v%.1f%s"), T, Tn - GRi.DecT, bSJ ? 1 : 0, bBJ ? 1 : 0, J->Move->StakeKStep, RiTSpeedMps(J), *Rw);
			}
			if (Tn >= GRi.DecT + 2.5f)
			{
				GRi.Step = 9;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 73 まとめ（口 %d・写さない口 %d）: 分身 %d 体 ｜ 出た時の残り: 本物 %d 刻み（%.2f 秒）・分身 %d・%d 刻み ｜ 比べたフレーム %d・遅さの食い違い 分身 1 = %d・分身 2 = %d ｜ 旗 128 の食い違い %d・%d ｜ 遅さが切れた時刻: 本物 %.3f・分身 %.3f・%.3f（差 %.3f・%.3f 秒）"),
				       RRi, XGearCCTestRi::DecoyNoCopy() ? 1 : 0, GRi.Dec.Num(), GRi.LeftJ0, GRi.LeftSecJ0, GRi.LeftD0[0], GRi.LeftD0[1], GRi.DecFrames, GRi.DecSlowDiff[0], GRi.DecSlowDiff[1], GRi.DecBitDiff[0], GRi.DecBitDiff[1],
				       GRi.SlowEndJ, GRi.SlowEndD[0], GRi.SlowEndD[1], (GRi.SlowEndJ > 0.f && GRi.SlowEndD[0] > 0.f) ? GRi.SlowEndD[0] - GRi.SlowEndJ : -99.f, (GRi.SlowEndJ > 0.f && GRi.SlowEndD[1] > 0.f) ? GRi.SlowEndD[1] - GRi.SlowEndJ : -99.f);
				LogRi(TEXT("台本 73 の終わり"));
			}
		}
		return true;
	}

	// ════ 台本 74 形 A の 3 行（§14.14）════
	//   人の機体 H（形 A のクライアントの自機）を開けた所の線の始めへ置き、敵のディフェンダー E の場（杭）を線の上に置く。E は置いたら場の床の上の、線の横（局所 Y -10 m）へ退ける。
	//     🔴 網の監査 段 2b 1 巡目: 前は E を出撃点へ戻していた = 自陣の拠点の内 = CanHarm が偽 = 形 A で場のダメージが 1 度も入っていなかった（減速だけ見て通していた）
	//   xgear.CCRi74Late N = E の F を N 秒遅らせる（74p = 3.2 = 人が床に乗ってから突き出す = 150 を受ける・余白 0.45 秒）
	//   キーはクライアントの xgear.CCProtoKeysAt（サーバーは H の入力に触らない = 置く時〔Put の SetDrive・Quiet〕を除いて・次に使う入力で上書きされる）。時刻は H を見つけた時からの秒（Tr）。手元の行 = クライアントの [CC-RICLI]
	//   H の役 0 = オーバードライブの窓のサーバーの弾 / 役 2 = 味方 A を Tr 13 に H の前 20 m へ置き HP を 400 減らす（ロックの相手・H の惰性が止まった後）
	//   役 1（ディフェンダー）= 人が測る所で F（自分の場）→ 止まって押した = 台本が自分の場の線の始め（見つけた線の後ろの長さ・束 24 の Y）へ置き直す / 動きながら押した（2 m/s 以上）= 置き直さない
	//     （場の知らせと本人の除外の欄が届く順の差の窓に自分の杭へ走り込む）→ 自分の杭を通る = 本人の除外（遅くならない・札 256 の戻し 0）の証人
	//   役 4（ジャマー）= 人の Q（クライアントの時刻表「s1.6:w+q」= 場を離れて 0.4 秒）で出た分身 2 体の旗 128・遅さを、本物とフレームごとに 3 秒比べる（実装の監査 判断できない ④）
	if (Mode == 74)
	{
		if (GRi.Step == 0)
		{
			AXGearCCPawn* Hf = nullptr;
			for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled() && P->Move && !P->bIsDecoy && !P->bDead) { Hf = P; break; } } }
			if (!Hf) { if (T >= 60.f) { Fail(TEXT("人の機体が 60 秒 現れない（形 A のクライアントが入っていない）")); } return true; }
			if (GRi.T0 < 0.f) { GRi.T0 = T; UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74（口 %d）: 人の機体 %s を見つけた = 時刻の基準（Tr 0）"), T, RRi, *Nm(Hf)); }
			if (T - GRi.T0 < 1.0f) { return true; }
			AXGearCCPawn* E = Pick(1, 1 - Hf->Team, {});
			AXGearCCPawn* A = Pick(-1, Hf->Team, {});
			if (!E || !A) { Fail(TEXT("相手のディフェンダーか味方の機体が居ない")); return true; }
			int64 Tr0 = 0; bool bSite = false;
			const float Lines[3][2] = { { 45.f, 55.f }, { 35.f, 45.f }, { 22.f, 30.f } };
			for (int32 Li = 0; Li < 3 && !bSite; ++Li) { bSite = RiTFindSite(W, 13.f, Lines[Li][0], Lines[Li][1], GRi.C, GRi.Yaw, Tr0); if (bSite) { GRi.LineBack = Lines[Li][0]; GRi.LineFwd = Lines[Li][1]; } }
			if (!bSite) { Fail(TEXT("場（半径 13 m）と走る線の置く所が見つからない")); return true; }
			GRi.H = Hf; GRi.E = E; GRi.A = A;
			GRi.PredPos = FVector(FMath::RoundToFloat(GRi.C.X), FMath::RoundToFloat(GRi.C.Y), GRi.C.Z);
			GRi.PredYaw = float(FMath::RoundToInt(FRotator::ClampAxis(GRi.Yaw)));
			GRi.RunY = 500.f;   // 🔴 段 2b: 線 = 真ん中から横 5 m
			if (Hf->RoleIdx == 1) { Put(Hf, GRi.C, GRi.Yaw); Hf->Sk.Ult = 100.f; }   // 役 1: 人が測る所で自分の場を置く（E は出撃点のまま・止めておく）
			else
			{
				Put(E, GRi.C, GRi.Yaw);
				E->Sk.Ult = 100.f;
				Put(Hf, RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, -GRi.LineBack * 100.f, GRi.RunY), GRi.Yaw);
			}
			GRi.Fired0 = RiHealFired; GRi.Hits0 = RiHealHits; GRi.NoLock0_74 = RiHealNoLock;
			GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74: 場所 %s・向き %.0f°（走る線 後ろ %.0f m・前 %.0f m・線の引き %lld 本）｜ H %s → 線の始め（局所 Y %.0f cm）・E %s → 場の中心・A %s"),
			       T, *MapS(GRi.C), GRi.Yaw, GRi.LineBack, GRi.LineFwd, Tr0, *Nm(Hf), GRi.RunY, *Nm(E), *Nm(A));
			return true;
		}
		AXGearCCPawn* H = GRi.H.Get(); AXGearCCPawn* E = GRi.E.Get(); AXGearCCPawn* A = GRi.A.Get();
		if (!H || !H->Move || !E || !E->Move || !A || !A->Move) { Fail(TEXT("台本の機体が居なくなった")); return true; }
		const float Tr = T - GRi.T0;
		HoldOthers();   // 人のほか（E・A を含む）は止めて撃たない = サーバーの弾は H の物だけ
		if (GRi.Step == 1)
		{
			AXGearCCPawn* const Ow = (H->RoleIdx == 1) ? H : E;   // 役 1 = 人の場（クライアントの F）/ ほか = E の場（台本が押す）
			const float Late74 = FMath::Clamp(GXGearCCRi74Late, 0.f, 8.f);
			if (Ow == E) { E->Move->bSkillF = (Tr >= 1.5f + Late74 && Tr < 1.65f + Late74); }
			for (int32 i = 0; i < GS->Fields.Num(); ++i)
			{
				if (!FieldOwners.IsValidIndex(i) || FieldOwners[i].Get() != Ow) { continue; }
				if (FVector::Dist2D(FVector(GS->Fields[i].Pos), GRi.C) > 600.f) { continue; }
				GRi.Fd = GS->Fields[i]; GRi.bHaveField = true; GRi.Ts = (GRi.Fd.Kind == 8) ? GRi.Fd.StartTime : Tn;
				const bool bStill74 = RiTSpeedMps(H) < 2.f;   // 役 1: 止まって F（置き直す）/ 動きながら F（置き直さない）
				if (Ow == E) { Put(E, RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, 0.f, -1000.f), GRi.Yaw); }   // 線（局所 Y +5 m）の横 15 m へ退ける（🔴 出撃点へ戻さない = 拠点の内からは CanHarm が偽）
				else if (bStill74) { Put(H, RiTFieldLocalToWorld(FVector(GRi.Fd.Pos), GRi.Fd.Yaw, Ri::SlowRM, -GRi.LineBack * 100.f, GRi.RunY), GRi.Fd.Yaw); }   // 役 1: 自分の場の線の始め（見つけた線の後ろの長さ）へ置き直す（置く時だけ入力の欄を書く）
				GRi.Step = 2;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74: 場が置かれた（Tr %.2f）= 種類 %d・半径 %.1f m・始め %.3f・終わり %.3f ｜ %s"),
				       T, Tr, int32(GRi.Fd.Kind), GRi.Fd.R, GRi.Fd.StartTime, GRi.Fd.EndTime, (Ow == E) ? (E->InOwnBaseZone() ? TEXT("🔴 E が自陣の拠点の内に居る = ダメージが入らない") : TEXT("E は線の横 15 m へ退けた（拠点の外）")) : (bStill74 ? TEXT("人の場・止まって押した = H を線の始めへ置き直した") : TEXT("人の場・動きながら押した = 置き直さない（自分の杭へ走り込む）")));
				break;
			}
			if (GRi.Step == 1 && Tr >= ((Ow == H) ? 8.0f : 4.0f + Late74)) { Fail((Ow == H) ? TEXT("人の場が置かれない（クライアントの F が届かない）") : TEXT("場が置かれない")); }
			return true;
		}
		if (GRi.Step >= 9) { return true; }
		// 杭（サーバーの判定 = 運動の状態・フレームの触れた）
		const double Dt74 = (GRi.PrevNow >= 0.0) ? double(Tn) - GRi.PrevNow : 0.0;
		if (GRi.Fd.Kind == 8 && RiTOnField(GRi.Fd, H, Tn)) { GRi.Touch74 += Dt74; }
		if (FVector::Dist2D(H->GetActorLocation(), GRi.bHaveField ? FVector(GRi.Fd.Pos) : GRi.C) <= Ri::SlowRM * 100.f) { GRi.InCircle74 += Dt74; }   // 破-1 の証人（種類に依らない）
		const bool bSlow74 = H->Move->StakeSlowNow();
		if (GRi.bPrevSlow74) { GRi.Slow74 += Dt74; }
		if (bSlow74 && !GRi.bPrevSlow74) { ++GRi.SlowOn74; UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74: H の杭の減速が始まった（サーバー・Tr %.2f・%d 回目）"), T, Tr, GRi.SlowOn74); }
		if (!bSlow74 && GRi.bPrevSlow74) { UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74: H の杭の減速が切れた（サーバー・Tr %.2f・遅かった計 %.2f 秒）"), T, Tr, GRi.Slow74); }
		GRi.bPrevSlow74 = bSlow74;
		// ロック（サーバーの Sk.QLock）・回復の弾
		AXGearCCPawn* L74 = H->Sk.QLock.Get();
		if (!GRi.bLock74Init || L74 != GRi.PrevLock74.Get())
		{
			if (GRi.bLock74Init) { ++GRi.NLock74; UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74: サーバーのロック %d 回目: %s（Tr %.2f）"), T, GRi.NLock74, L74 ? *L74->GetName() : TEXT("無し"), Tr); }
			GRi.bLock74Init = true; GRi.PrevLock74 = L74;
		}
		if (RiHealFired - GRi.Fired0 != GRi.NFired74) { GRi.NFired74 = RiHealFired - GRi.Fired0; UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74: 回復の弾を撃った %d 回目（Tr %.2f）"), T, GRi.NFired74, Tr); }
		if (RiHealHits - GRi.Hits0 != GRi.NHits74) { GRi.NHits74 = RiHealHits - GRi.Hits0; UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74: 回復の弾が届いた %d 回目（Tr %.2f・A の HP %.0f）"), T, GRi.NHits74, Tr, A->HP); }
		// オーバードライブの窓のサーバーの弾（前のフレームの TickCombat の弾を、そのフレームの時刻の相へ = 台本 70 と同じ）
		const FXGearCCSkillState& K74 = H->Sk;
		if (K74.OdUntil != GRi.LastOd74 && K74.OdUntil > 0.f)
		{
			GRi.LastOd74 = K74.OdUntil; GRi.Od74S = K74.OdUntil - Ri::OdSec; GRi.Od74E = K74.OdUntil; GRi.Heat74E = K74.HeatUntil; GRi.bOd74Open = true; ++GRi.NOd74;
			GRi.N74[1] = 0; GRi.N74[2] = 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74: オーバードライブ %d 回目が始まった（サーバー・始め %.3f・終わり %.3f・過熱の終わり %.3f・Tr %.2f）"), T, GRi.NOd74, GRi.Od74S, GRi.Od74E, GRi.Heat74E, Tr);
		}
		if (GRi.PrevNow >= 0.0)
		{
			const int64 Dr = ShotsFired - GRi.Shots0;
			const double Tp = GRi.PrevNow;
			if (GRi.bOd74Open && Tp >= double(GRi.Od74S) && Tp < double(GRi.Od74E)) { GRi.N74[1] += Dr; }
			else if (GRi.bOd74Open && Tp >= double(GRi.Od74E) && Tp < double(GRi.Heat74E)) { GRi.N74[2] += Dr; }
		}
		GRi.Shots0 = ShotsFired;
		GRi.PrevNow = double(Tn);
		if (GRi.bOd74Open && Tn >= GRi.Heat74E + 0.5f)
		{
			GRi.bOd74Open = false;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74: オーバードライブ %d 回目のサーバーの弾: 効き目の 4 秒 %lld（12 /秒 × 4 = 48）｜ 過熱の 1.5 秒 %lld"), T, GRi.NOd74, GRi.N74[1], GRi.N74[2]);
		}
		// 役 2: 味方 A を H の前 20 m へ（Tr 13 = 走り終えて惰性が止まった後）
		if (H->RoleIdx == 2 && !GRi.bAPlaced && Tr >= 13.0f)
		{
			GRi.bAPlaced = true;
			const FVector Fw = FRotator(0.f, H->GetActorRotation().Yaw, 0.f).Vector();
			Put(A, H->GetActorLocation() + Fw * 2000.f, float(H->GetActorRotation().Yaw) + 180.f);
			const float Cut = A->HP - (A->MaxHP - 400.f);
			if (Cut > 0.f) { ApplyDamage(A, Cut, nullptr, TEXT("台本 74")); }
			GRi.HpA0 = A->HP;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74: 味方 A %s を H の前 20 m へ置いた（Tr %.2f・HP %.0f / %.0f・H との間 %.1f m）"),
			       T, *Nm(A), Tr, A->HP, A->MaxHP, float(FVector::Dist(A->GetActorLocation(), H->GetActorLocation())) / 100.f);
		}
		// 役 4（ジャマー）: 人が動かすジャマーの分身が、杭の減速の残り・旗 128 を本物と同じに持つか（実装の監査 判断できない ④ = 形 A・サーバーの人の時計）
		//   比べるのはサーバーの値（旗 128 = 全員の画面に届く値・遅さ = 運動の状態）。陰性対照 = サーバーに xgear.CCRiDecoyNoCopy 1（写さない = 食い違う）
		if (H->RoleIdx == 4 && !GRi.bJam74Done)
		{
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
			{
				AXGearCCPawn* Dd = Dw.Get();
				if (!Dd || !Dd->Move || Dd->DecoyOf.Get() != H || GRi.Dec.Contains(Dd) || GRi.Dec.Num() >= 2) { continue; }
				const int32 k = GRi.Dec.Num();
				GRi.Dec.Add(Dd);
				GRi.bPrevSlowD[k] = Dd->Move->StakeSlowNow(); GRi.bPrevBitD[k] = (Dd->StatusBits & 128) != 0;
				GRi.LeftD0[k] = Dd->Move->StakeSlowClk - Dd->Move->ClkStep; GRi.ClkD0[k] = Dd->Move->ClkStep - H->Move->ClkStep;
				GRi.Reanch0D[k] = Dd->Move->ClkReanchors; GRi.TouchD0[k] = Dd->Move->StakeTouchSteps;
				if (GRi.DecT < 0.f)
				{
					GRi.DecT = Tn; GRi.NextLogT = -1.f;
					GRi.bPrevSlowJ = H->Move->StakeSlowNow(); GRi.bPrevBitJ = (H->StatusBits & 128) != 0;
					GRi.LeftJ0 = H->Move->StakeSlowClk - H->Move->ClkStep; GRi.LeftSecJ0 = H->Move->StakeSlowLeftSec();
				}
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74 ジャマー: 分身 %d %s が出た（Tr %.2f）｜ 本物 H: 遅さ %d・旗 %d・刻みの時計 %d・終わりの刻み %d（残り %d 刻み = %.2f 秒）｜ 分身: 遅さ %d・旗 %d・刻みの時計 %d（H との差 %+d）・終わりの刻み %d（残り %d 刻み）"),
				       T, k + 1, *Dd->GetName(), Tr, H->Move->StakeSlowNow() ? 1 : 0, (H->StatusBits & 128) ? 1 : 0, H->Move->ClkStep, H->Move->StakeSlowClk, H->Move->StakeSlowClk - H->Move->ClkStep, H->Move->StakeSlowLeftSec(),
				       Dd->Move->StakeSlowNow() ? 1 : 0, (Dd->StatusBits & 128) ? 1 : 0, Dd->Move->ClkStep, GRi.ClkD0[k], Dd->Move->StakeSlowClk, GRi.LeftD0[k]);
			}
			if (GRi.DecT >= 0.f)
			{
				const bool bSJ = H->Move->StakeSlowNow();
				const bool bBJ = (H->StatusBits & 128) != 0;
				++GRi.DecFrames;
				if (GRi.bPrevSlowJ && !bSJ && GRi.SlowEndJ < 0.f) { GRi.SlowEndJ = Tn; }
				if (GRi.bPrevBitJ && !bBJ && GRi.BitEndJ < 0.f) { GRi.BitEndJ = Tn; }
				GRi.bPrevSlowJ = bSJ; GRi.bPrevBitJ = bBJ;
				FString Rw;
				for (int32 k = 0; k < GRi.Dec.Num() && k < 2; ++k)
				{
					const AXGearCCPawn* Dd = GRi.Dec[k].Get();
					if (!Dd || !Dd->Move) { continue; }
					const bool bSD = Dd->Move->StakeSlowNow();
					const bool bBD = (Dd->StatusBits & 128) != 0;
					if (bSD != bSJ) { ++GRi.DecSlowDiff[k]; }
					if (bBD != bBJ) { ++GRi.DecBitDiff[k]; }
					if (GRi.bPrevSlowD[k] && !bSD && GRi.SlowEndD[k] < 0.f) { GRi.SlowEndD[k] = Tn; }
					if (GRi.bPrevBitD[k] && !bBD && GRi.BitEndD[k] < 0.f) { GRi.BitEndD[k] = Tn; }
					GRi.bPrevSlowD[k] = bSD; GRi.bPrevBitD[k] = bBD;
					const int32 Cd = Dd->Move->ClkStep - H->Move->ClkStep;
					GRi.ClkDiffMax[k] = FMath::Max(GRi.ClkDiffMax[k], FMath::Abs(Cd));
					Rw += FString::Printf(TEXT(" ｜ 分身 %d 遅%d 旗%d 時計の差 %+d"), k + 1, bSD ? 1 : 0, bBD ? 1 : 0, Cd);
				}
				if (Tn >= GRi.NextLogT)
				{
					GRi.NextLogT = Tn + 0.25f;
					UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 74 ジャマー 分身 + %.2f 秒 ｜ 本物 遅%d 旗%d 残り %.2f 秒%s"), T, Tn - GRi.DecT, bSJ ? 1 : 0, bBJ ? 1 : 0, H->Move->StakeSlowLeftSec(), *Rw);
				}
				if (Tn >= GRi.DecT + 3.0f)
				{
					GRi.bJam74Done = true;
					int32 Re[2] = { -1, -1 }; int64 Tc[2] = { -1, -1 }; float DtE[2] = { -99.f, -99.f };
					for (int32 k = 0; k < GRi.Dec.Num() && k < 2; ++k)
					{
						if (const AXGearCCPawn* Dd = GRi.Dec[k].Get()) { if (Dd->Move) { Re[k] = Dd->Move->ClkReanchors - GRi.Reanch0D[k]; Tc[k] = Dd->Move->StakeTouchSteps - GRi.TouchD0[k]; } }
						if (GRi.BitEndJ > 0.f && GRi.BitEndD[k] > 0.f) { DtE[k] = GRi.BitEndD[k] - GRi.BitEndJ; }
					}
					UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 74 ジャマーのまとめ（口 %d・写さない口 %d）: 分身 %d 体 ｜ 出た時の残り: 本物 %d 刻み（%.2f 秒）・分身 %d・%d 刻み ｜ 出た時の時計の差 %+d・%+d（比べた間の最大 %d・%d 刻み）｜ "
					                                  "比べたフレーム %d・旗 128 の食い違い 分身 1 %d・分身 2 %d・遅さの食い違い %d・%d ｜ 旗が消えた時刻 本物 %.3f・分身 %.3f・%.3f（差 %+.3f・%+.3f 秒）｜ 分身の時計の合わせ直し %d・%d 回・分身が杭に触れた刻み %lld・%lld"),
					       RRi, XGearCCTestRi::DecoyNoCopy() ? 1 : 0, GRi.Dec.Num(), GRi.LeftJ0, GRi.LeftSecJ0, GRi.LeftD0[0], GRi.LeftD0[1], GRi.ClkD0[0], GRi.ClkD0[1], GRi.ClkDiffMax[0], GRi.ClkDiffMax[1],
					       GRi.DecFrames, GRi.DecBitDiff[0], GRi.DecBitDiff[1], GRi.DecSlowDiff[0], GRi.DecSlowDiff[1], GRi.BitEndJ, GRi.BitEndD[0], GRi.BitEndD[1], DtE[0], DtE[1], Re[0], Re[1], Tc[0], Tc[1]);
				}
			}
		}
		if (Tr >= 36.0f)
		{
			GRi.Step = 9;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 74 まとめ（口 %d）: H %s ｜ 場の円の内に居た %.2f 秒（場の種類 %d・持ち主 %s）｜ 杭: フレームで触れていた %.2f 秒・遅かった %.2f 秒・減速が始まった %d 回 ｜ ロック %d 回・回復の弾 撃った %d・届いた %d・ロック無し %d（A の HP %.0f → %.0f）｜ オーバードライブ %d 回"),
			       RRi, *Nm(H), GRi.InCircle74, int32(GRi.Fd.Kind), (H->RoleIdx == 1) ? TEXT("人") : TEXT("E"), GRi.Touch74, GRi.Slow74, GRi.SlowOn74, GRi.NLock74, GRi.NFired74, GRi.NHits74, RiHealNoLock - GRi.NoLock0_74, GRi.HpA0, A->HP, GRi.NOd74);
			LogRi(TEXT("台本 74 の終わり"));
		}
		return true;
	}

	// ════ 台本 76 場の外と中の速さ（RI1 段 2b・人の実キー・測るのは [CC-SPD] の行 = tools/net/xgear_ri_field_speed.py）════
	//   1 回 13 秒 × 6 回 = 場なし（W・W + Space・無操作）→ 場あり（同じ 3 つ）。回の始め Tc = xgear.CCRiFieldT0 + 13 × 回
	//   Tc + 0.0 人 H を線の始めへ（W・Space = 中心の 34.5 m 手前・無操作 = 型 1 は 16 m・型 0 は 24 m 手前）/ + 0.4 敵のディフェンダー E が中心で F（場あり）→ 置かれたら E を線の横 10 m へ（🔴 出撃点 = 拠点の内 = ダメージ 0 だった・網の監査 段 2b 1 巡目）/ + 2.2 キー（xgear.CCProtoKeysAt の m秒）/ + 9.2 ブレーキ
	if (Mode == 76)
	{
		AXGearCCPawn* H = GRi.H.Get();
		if (GRi.Step == 0)
		{
			if (!H) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled() && P->Move && !P->bIsDecoy && !P->bDead) { H = P; break; } } } }
			HoldOthers();
			if (!H) { if (T > GXGearCCRiFieldT0) { Fail(TEXT("人の機体が居ない")); } return true; }
			GRi.H = H;
			if (T < GXGearCCRiFieldT0 - 2.f) { return true; }
			int64 Tr0 = 0; bool bSite = false;
			const float Lines[2][2] = { { 45.f, 55.f }, { 35.f, 45.f } };
			for (int32 Li = 0; Li < 2 && !bSite; ++Li) { bSite = RiTFindSite(W, 13.f, Lines[Li][0], Lines[Li][1], GRi.C, GRi.Yaw, Tr0); if (bSite) { GRi.LineBack = Lines[Li][0]; GRi.LineFwd = Lines[Li][1]; } }
			if (!bSite) { Fail(TEXT("走る線（後ろ 35 m・前 45 m）が見つからない")); return true; }
			AXGearCCPawn* E = Pick(1, 1 - H->Team, {});
			if (!E) { Fail(TEXT("相手のディフェンダーが居ない")); return true; }
			GRi.E = E; GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 76（口 %d・型 %d）: 人 %s・敵のディフェンダー %s・中心 %s（世界 %.0f, %.0f）・向き %.0f°（走る線 後ろ %.0f m・前 %.0f m）・1 回目 = 試合 %.1f 秒"),
			       T, RRi, int32(H->Move->MoveKind), *Nm(H), *Nm(E), *MapS(GRi.C), GRi.C.X, GRi.C.Y, GRi.Yaw, GRi.LineBack, GRi.LineFwd, GXGearCCRiFieldT0);
			return true;
		}
		AXGearCCPawn* E = GRi.E.Get();
		if (!H || !H->Move || !E || !E->Move) { Fail(TEXT("台本の機体が居なくなった")); return true; }
		HoldOthers();
		if (H->HP < 400.f && !H->bDead) { Heal(H, H->MaxHP - H->HP, nullptr); }
		if (GRi.Step >= 9) { return true; }
		const float Tr = T - GXGearCCRiFieldT0;
		const int32 C6 = (Tr >= 0.f) ? FMath::FloorToInt(Tr / 13.f) + FMath::Clamp(GXGearCCRiFieldC0, 0, 5) : -1;
		if (C6 >= 6)
		{
			GRi.Step = 9;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 76 の終わり（6 回）"), T);
			LogRi(TEXT("台本 76 の終わり"));
			return true;
		}
		if (C6 < 0) { return true; }
		const float Tl6 = Tr - 13.f * float(C6 - FMath::Clamp(GXGearCCRiFieldC0, 0, 5));
		const int32 Kd6 = C6 % 3;   // 0 W / 1 W + Space / 2 無操作
		if (C6 != GRi.Cyc76)
		{
			GRi.Cyc76 = C6; GRi.bCast76 = false;
			const FVector F6 = FRotator(0.f, GRi.Yaw, 0.f).Vector();
			const float Bk = (Kd6 == 2) ? ((H->Move->MoveKind == 1) ? 16.f : 24.f) : FMath::Min(GRi.LineBack - 0.5f, 44.f);
			Put(H, GRi.C - F6 * (Bk * 100.f), GRi.Yaw);
			if (C6 >= 3) { Put(E, GRi.C, GRi.Yaw + 180.f); }
			static const TCHAR* const Kn[3] = { TEXT("W"), TEXT("W + Space"), TEXT("無操作") };
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 76 回 %d: 種類 %d（%s）・場 %d・始め %.1f m 手前・サーバーの時刻 %.3f"), T, C6, Kd6, Kn[Kd6], C6 >= 3 ? 1 : 0, Bk, Tn);
		}
		if (C6 >= 3 && !GRi.bCast76)
		{
			E->Sk.Ult = 100.f;
			E->Move->bSkillF = (Tl6 >= 0.4f && Tl6 < 0.55f);
			for (int32 i = 0; i < GS->Fields.Num(); ++i)
			{
				if (!FieldOwners.IsValidIndex(i) || FieldOwners[i].Get() != E || GS->Fields[i].Kind != 8 || GS->Fields[i].StartTime < Tn - 1.f) { continue; }
				GRi.bCast76 = true;
				Put(E, RiTFieldLocalToWorld(GRi.C, GRi.Yaw, Ri::SlowRM, 0.f, -1000.f), GRi.Yaw);   // 線（真ん中）の横 10 m へ退ける
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 76 回 %d: 場が置かれた 中心 %.0f, %.0f・半径 %.1f m・始め %.3f・終わり %.3f"), T, C6, GS->Fields[i].Pos.X, GS->Fields[i].Pos.Y, GS->Fields[i].R, GS->Fields[i].StartTime, GS->Fields[i].EndTime);
				break;
			}
			if (!GRi.bCast76 && Tl6 > 1.5f) { Fail(TEXT("場が置かれない")); }
		}
		return true;
	}

	// ════ 台本 77 飛んでいる機体（オペレーターの右クリックの飛行）を場の上に留める（RI1 段 2b・網の監査 1 巡目の後 = 「飛んでいる機体には効かない」の証拠）════
	//   M[0] D ディフェンダー = 場の真ん中から F / M[1] O 相手チームのオペレーター（役 3）= 場の上（局所 0, -6 m）で飛び始めて宙に留まる → 場 + 5.0 秒に右クリック = 降りて、場の床に着く
	//   M[2] G 同じチームの地上の機体 = 突き出す前から床の上（陽性の対照）。O も着いた後は毎秒 40 と遅さが始まるはず = 同じ機体・同じ計器の陽性の対照
	//   Tl（置いてからの秒）0.8 O の右クリック / 2.4 D の F / 場 + 5.0 O の右クリック / 場の終わり + 2.5 まとめ
	if (Mode == 77)
	{
		if (GRi.Step == 0)
		{
			if (T < 3.f) { return true; }
			AXGearCCPawn *D = nullptr, *O = nullptr, *G = nullptr;
			for (int32 Tm = 0; Tm < 2 && !G; ++Tm)
			{
				D = Pick(1, Tm, {});
				O = D ? Pick(3, 1 - Tm, {}) : nullptr;
				G = O ? Pick(-1, 1 - Tm, { O }) : nullptr;
			}
			if (!D || !O || !G) { Fail(TEXT("ディフェンダー・相手のオペレーター・相手の地上の機体がそろわない")); return true; }
			int64 Tr = 0;
			if (!RiTFindSite(W, 13.f, 22.f, 30.f, GRi.C, GRi.Yaw, Tr)) { Fail(TEXT("場（半径 13 m）の置く所が見つからない")); return true; }
			AddMon(D, TEXT("D 本人・真ん中")); AddMon(O, TEXT("O 敵・場の上の空")); AddMon(G, TEXT("G 敵・床の上"));
			GRi.PredPos = FVector(FMath::RoundToFloat(GRi.C.X), FMath::RoundToFloat(GRi.C.Y), GRi.C.Z);
			GRi.PredYaw = float(FMath::RoundToInt(FRotator::ClampAxis(GRi.Yaw)));
			Put(D, GRi.C, GRi.Yaw);
			D->Sk.Ult = 100.f;
			Put(O, RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, 0.f, -600.f), GRi.Yaw);
			Put(G, RiTFieldLocalToWorld(GRi.PredPos, GRi.PredYaw, Ri::SlowRM, 600.f, 500.f), GRi.Yaw);
			GRi.T0 = T;
			GRi.Rej0 = O->Move->FlyStarts; GRi.BaseRej = O->Move->FlyLands;
			GRi.Step = 1;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 77（口 %d）: 場所 %s・向き %.0f°｜ D %s → 真ん中・O %s → 局所 (0, -6 m)・飛行の EN %.0f・G %s → 局所 (6, 5 m)"), T, RRi, *MapS(GRi.C), GRi.Yaw, *Nm(D), *Nm(O), O->Move->FlyEN, *Nm(G));
			return true;
		}
		HoldOthers();
		AXGearCCPawn* D = MonP(0); AXGearCCPawn* O = MonP(1); AXGearCCPawn* G = MonP(2);
		if (!D || !D->Move || !O || !O->Move || !G || !G->Move || D->bDead || O->bDead || G->bDead) { Fail(TEXT("台本の機体が居なくなった")); return true; }
		if (GRi.Step >= 9) { return true; }
		const float Tl = T - GRi.T0;
		const float Age = GRi.bHaveField ? Tn - GRi.Ts : -1.f;
		for (AXGearCCPawn* P : { D, O, G }) { Quiet(P); P->SetDrive(0.f, 0.f, true); }
		O->Move->bSkillAlt = (Tl >= 0.8f && Tl < 0.9f) || (Age >= 5.0f && Age < 5.1f);
		D->Move->bSkillF = !GRi.bHaveField && Tl >= 2.4f && Tl < 2.55f;
		if (!GRi.bHaveField)
		{
			for (int32 i = 0; i < GS->Fields.Num(); ++i)
			{
				if (!FieldOwners.IsValidIndex(i) || FieldOwners[i].Get() != D) { continue; }
				GRi.Fd = GS->Fields[i]; GRi.bHaveField = true; GRi.Ts = (GRi.Fd.Kind == 8) ? GRi.Fd.StartTime : Tn;
				for (FRiMon& Mn : GRi.M) { if (const AXGearCCPawn* P = Mn.P.Get()) { Mn.Hp0 = P->HP; } }
				GRi.HpAir77 = O->HP;
				GRi.PrevNow = double(Tn);
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 77: 場が置かれた = 種類 %d・半径 %.1f m・始め %.3f・終わり %.3f ｜ O 飛んでいる %d・床からの高さ %.1f m"),
				       T, int32(GRi.Fd.Kind), GRi.Fd.R, GRi.Fd.StartTime, GRi.Fd.EndTime, O->Move->bFlying ? 1 : 0, (float(O->GetActorLocation().Z) - O->Move->HalfHeightCm - float(GRi.Fd.Pos.Z)) / 100.f);
				break;
			}
			if (!GRi.bHaveField && Tl >= 4.5f) { Fail(TEXT("場が置かれない")); }
			return true;
		}
		const double Dt = (GRi.PrevNow >= 0.0) ? double(Tn) - GRi.PrevNow : 0.0;
		GRi.PrevNow = double(Tn);
		const bool bLive = Tn >= GRi.Fd.StartTime + XGearCCStake::EffectSec && Tn < GRi.Fd.EndTime;   // 場が効いている間
		const bool bAir = O->Move->bFlying || O->Move->bDropping;
		const float Hm77 = (float(O->GetActorLocation().Z) - O->Move->HalfHeightCm - float(GRi.Fd.Pos.Z)) / 100.f;
		const bool bInR = FVector::Dist2D(O->GetActorLocation(), FVector(GRi.Fd.Pos)) <= Ri::SlowRM * 100.f;
		if (bAir)
		{
			GRi.HpAir77 = O->HP;   // 宙に居た最後のフレームの HP
			if (bLive && bInR) { GRi.Air77 += Dt; GRi.HMax77 = FMath::Max(GRi.HMax77, Hm77); GRi.HMin77 = FMath::Min(GRi.HMin77, Hm77); if (O->Move->StakeSlowNow()) { ++GRi.SlowAir77; } }
		}
		else if (GRi.LandT77 < 0.f && Age > 5.f)
		{
			GRi.LandT77 = Tn;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 77: O が床に着いた（場 + %.2f 秒・HP %.0f）"), T, Age, O->HP);
		}
		for (int32 i = 1; i < 3; ++i)
		{
			FRiMon& Mn = GRi.M[i];
			AXGearCCPawn* P = Mn.P.Get();
			if (RiTOnField(GRi.Fd, P, Tn)) { Mn.TouchSec += Dt; }
			if (P->Move->StakeSlowNow()) { Mn.SlowSec += Dt; }
			Mn.HpMin = FMath::Min(Mn.HpMin, P->HP);
		}
		if (Age >= GRi.NextLogT)
		{
			GRi.NextLogT = FMath::FloorToFloat(Age * 2.f) / 2.f + 0.5f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 77 場 + %.1f 秒 ｜ O 飛%d 降%d 高さ %.1f m 円の内 %d 遅%d HP %.0f EN %.0f ｜ G 床%d 遅%d HP %.0f"), T, Age, O->Move->bFlying ? 1 : 0, O->Move->bDropping ? 1 : 0, Hm77, bInR ? 1 : 0,
			       O->Move->StakeSlowNow() ? 1 : 0, O->HP, O->Move->FlyEN, RiTOnField(GRi.Fd, G, Tn) ? 1 : 0, G->Move->StakeSlowNow() ? 1 : 0, G->HP);
		}
		if (Tn >= GRi.Fd.EndTime + 2.5f)
		{
			GRi.Step = 9;
			const FRiMon& Mo = GRi.M[1]; const FRiMon& Mg = GRi.M[2];
			const float HpO = FMath::Min(Mo.HpMin, O->HP), HpG = FMath::Min(Mg.HpMin, G->HP);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 77 まとめ（口 %d）: O %s ｜ 飛び始めた %d・降りた %d ｜ 効いている間に円の内の宙に居た %.2f 秒（床からの高さ %.1f〜%.1f m）・その間の HP の減り %.0f・遅かったフレーム %d・突き出しを受けた %s ｜ 着いた後: 床の上に居た %.2f 秒（× 40 = %.0f）・HP の減り %.0f・遅かった %.2f 秒"),
			       RRi, *Nm(O), O->Move->FlyStarts - GRi.Rej0, O->Move->FlyLands - GRi.BaseRej, GRi.Air77, GRi.HMin77 < 1.0e8f ? GRi.HMin77 : -1.f, GRi.HMax77, Mo.Hp0 - GRi.HpAir77, GRi.SlowAir77, RiTYN(O->Sk.StakeBurstAt >= GRi.Fd.StartTime),
			       Mo.TouchSec, Mo.TouchSec * Ri::SlowDps, GRi.HpAir77 - HpO, Mo.SlowSec);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] 台本 77 まとめ（対照）: G %s ｜ 突き出しを受けた %s・床の上に居た %.2f 秒（× 40 = %.0f）・HP の減り %.0f・遅かった %.2f 秒 ｜ 場の種類 %d"),
			       *Nm(G), RiTYN(G->Sk.StakeBurstAt >= GRi.Fd.StartTime), Mg.TouchSec, Mg.TouchSec * Ri::SlowDps, Mg.Hp0 - HpG, Mg.SlowSec, int32(GRi.Fd.Kind));
			LogRi(TEXT("台本 77 の終わり"));
		}
		return true;
	}

	// ════ 台本 75 確認部屋（Ric が窓で触る・測らない・終わらない）════
	//   人の機体 H の役で場面を決める。どの役でも、ほかの bot は止めて撃たない。H の HP は 300 を切ったら上限へ戻す（杭の 150・毎秒 40 で倒れない）
	//   役 2（サポート）= H の前 20 m に味方 A（止まっている・HP を上限 − 400 に保つ = 回復されて 3 秒たったら戻す）。Q を押してロック → 離して回復の弾
	//   ほかの役 = 場の真ん中に敵のディフェンダー D（止まって撃たない・HP は半分を切ったら戻す）。D は 12 秒ごとに F = H の前に杭が立つ（8 秒）。
	//              H は場の手前 22 m から走って場の上の遅さを感じる。アサルトは E（オーバードライブ）と左クリックで D を撃つ
	//   H が倒れて戻った時・始めの時に、H と相手を置き直す
	if (Mode == 75)
	{
		AXGearCCPawn* H = GRi.H.Get();
		if (GRi.Step == 0)
		{
			if (!H)
			{
				for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled() && P->Move && !P->bIsDecoy && !P->bDead) { H = P; break; } } }
				if (!H) { return true; }
				GRi.H = H; GRi.T0 = T;
			}
			HoldOthers();
			if (T - GRi.T0 < 1.0f) { return true; }
			int64 Tr0 = 0; bool bSite = false;
			const float Lines[3][2] = { { 45.f, 55.f }, { 35.f, 45.f }, { 22.f, 30.f } };
			for (int32 Li = 0; Li < 3 && !bSite; ++Li) { bSite = RiTFindSite(W, 13.f, Lines[Li][0], Lines[Li][1], GRi.C, GRi.Yaw, Tr0); if (bSite) { GRi.LineBack = Lines[Li][0]; GRi.LineFwd = Lines[Li][1]; } }
			if (!bSite) { Fail(TEXT("確認部屋の置く所（半径 13 m と走る線）が見つからない")); return true; }
			GRi.Lane75 = 0.f;
			if (H->RoleIdx != 2) { for (const float Of : { 5.f, -5.f }) { if (RiTLaneOk(W, GRi.C, GRi.Yaw, Of, FMath::Min(GRi.LineBack, 24.f), FMath::Min(GRi.LineFwd, 30.f))) { GRi.Lane75 = Of; break; } } }   // 🔴 RI1 段 2b: 人の線 = 横 5 m（真ん中の線だと、牛歩でも相手のディフェンダーを押して場ごと動かした = 段 2 の窓 room_s2b）
			{ const FVector F7 = FRotator(0.f, GRi.Yaw, 0.f).Vector(); GRi.Start75 = GRi.C - F7 * (FMath::Min(GRi.LineBack, 22.f) * 100.f) + FVector(-F7.Y, F7.X, 0.f) * (GRi.Lane75 * 100.f); }
			if (H->RoleIdx == 2)
			{
				AXGearCCPawn* A = Pick(-1, H->Team, {});
				if (!A) { Fail(TEXT("味方の機体が居ない")); return true; }
				GRi.A = A;
			}
			else
			{
				AXGearCCPawn* D = Pick(1, 1 - H->Team, {});
				if (!D) { Fail(TEXT("相手のディフェンダーが居ない")); return true; }
				GRi.E = D;
			}
			GRi.Step = 1; GRi.bPlace75 = true;
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 75（確認部屋・口 %d）: 人 %s・場所 %s・向き %.0f°（走る線 後ろ %.0f m・横 %+.0f m）｜ %s %s"),
			       T, RRi, *Nm(H), *MapS(GRi.C), GRi.Yaw, GRi.LineBack, GRi.Lane75, H->RoleIdx == 2 ? TEXT("前 20 m の味方 =") : TEXT("場の真ん中の敵のディフェンダー ="),
			       *Nm(H->RoleIdx == 2 ? GRi.A.Get() : GRi.E.Get()));
			return true;
		}
		if (!H) { return true; }
		HoldOthers();
		AXGearCCPawn* D = GRi.E.Get(); AXGearCCPawn* A = GRi.A.Get();
		const FVector Fw75 = FRotator(0.f, GRi.Yaw, 0.f).Vector();
		if (H->bDead) { GRi.bPlace75 = true; return true; }   // 倒れた = 戻るのを待って置き直す
		if (GRi.bPlace75)
		{
			GRi.bPlace75 = false;
			Put(H, GRi.Start75, GRi.Yaw);
			if (D) { if (D->bDead) { RigRevive(D); } Put(D, GRi.C, GRi.Yaw + 180.f); }
			if (A) { if (A->bDead) { RigRevive(A); } Put(A, GRi.Start75 + Fw75 * 2000.f, GRi.Yaw + 180.f); const float Cut = A->HP - (A->MaxHP - 400.f); if (Cut > 0.f) { ApplyDamage(A, Cut, nullptr, TEXT("台本 75")); } }
			GRi.Next75 = T + 1.0f;
			if (H->RoleIdx == 1) { H->Sk.Ult = 100.f; }   // 🔴 RI1 VFX の磨き込み: 自分の F をすぐ押せる
			UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 75: 人と相手を置いた（人の HP %.0f / %.0f）"), T, H->HP, H->MaxHP);
		}
		if (H->HP < 300.f) { Heal(H, H->MaxHP - H->HP, nullptr); }   // 規則の Heal の口（撃った者なし = 成績・奥の手に入らない）
		if (D && D->Move)
		{
			if (D->bDead) { RigRevive(D); Put(D, GRi.C, GRi.Yaw + 180.f); }
			if (D->HP < D->MaxHP * 0.5f) { Heal(D, D->MaxHP - D->HP, nullptr); }
			if (T >= GRi.Next75 && !D->Move->bSkillF && FVector::Dist2D(D->GetActorLocation(), GRi.C) > 150.f)   // 🔴 RI1 段 2b: 押されて流れていたら、F の前に真ん中へ置き直す（場の位置 = 毎回同じ）
			{
				++GRi.Drift75;
				UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 75: 相手のディフェンダーが %.1f m 流れていた = 真ん中へ置き直した（%d 回目）"), T, float(FVector::Dist2D(D->GetActorLocation(), GRi.C)) / 100.f, GRi.Drift75);
				Put(D, GRi.C, GRi.Yaw + 180.f);
			}
			if (T >= GRi.Next75)
			{
				D->Sk.Ult = 100.f;
				D->Move->bSkillF = true;
				if (T >= GRi.Next75 + 0.15f)
				{
					if (H->RoleIdx == 1) { H->Sk.Ult = 100.f; }
					D->Move->bSkillF = false; GRi.Next75 = T + 9.f; ++GRi.N75;   // 🔴 RI1 段 2b: 12 → 9 秒（場 8 秒 + 片付け 0.5 秒 = 場の無い間を短く）
					UE_LOG(LogTemp, Warning, TEXT("[CC-RITEST] t=%.2f 台本 75: ディフェンダーの F %d 回目（場の数 %d）"), T, GRi.N75, GS->Fields.Num());
				}
			}
		}
		if (A && A->Move)
		{
			if (A->bDead) { RigRevive(A); Put(A, GRi.Start75 + Fw75 * 2000.f, GRi.Yaw + 180.f); }
			if (A->HP > A->MaxHP - 399.f)
			{
				if (GRi.AFull75 < 0.f) { GRi.AFull75 = T; }
				else if (T - GRi.AFull75 >= 3.f) { const float Cut = A->HP - (A->MaxHP - 400.f); if (Cut > 0.f) { ApplyDamage(A, Cut, nullptr, TEXT("台本 75")); } GRi.AFull75 = -1.f; }
			}
			else { GRi.AFull75 = -1.f; }
		}
		return true;
	}
	return true;
}

#endif
