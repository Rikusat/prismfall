#include "XGearCCGameState.h"
#include "XGearCCBoard.h"
#include "XGearCCBoardView.h"
#include "Engine/World.h"
#include "Net/UnrealNetwork.h"

AXGearCCGameState::AXGearCCGameState()
{
}

void AXGearCCGameState::BeginPlay()
{
	Super::BeginPlay();
	UWorld* W = GetWorld();
	if (!W) { return; }
	if (UXGearCCBoard* B = UXGearCCBoard::Get(W)) { B->EnsureLayout(); }   // 遅延の読み込み = 規則の側が先に読んでいれば何もしない
	if (W->GetNetMode() == NM_Client)
	{
		// 規則の側（GameMode）が居ない世界 = 手元の見えは自分で立つ。規則の側が居る世界では規則の側が生む（順番を保つ）
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AXGearCCBoardView* V = W->SpawnActor<AXGearCCBoardView>(AXGearCCBoardView::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP))
		{
			V->SetSelfDrive();
		}
	}
}

AXGearCCGameState* AXGearCCGameState::Get(const UWorld* W)
{
	return W ? Cast<AXGearCCGameState>(W->GetGameState()) : nullptr;
}

void AXGearCCGameState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AXGearCCGameState, Phase);
	DOREPLIFETIME(AXGearCCGameState, MatchStartTime);
	DOREPLIFETIME(AXGearCCGameState, MatchLengthSec);
	DOREPLIFETIME(AXGearCCGameState, EndgameAtSec);
	DOREPLIFETIME(AXGearCCGameState, EndedTime);
	DOREPLIFETIME(AXGearCCGameState, ScoreA);
	DOREPLIFETIME(AXGearCCGameState, ScoreB);
	DOREPLIFETIME(AXGearCCGameState, TargetScore);
	DOREPLIFETIME(AXGearCCGameState, CoreOwner);
	DOREPLIFETIME(AXGearCCGameState, CoreCapTeam);
	DOREPLIFETIME(AXGearCCGameState, CoreProgress);
	DOREPLIFETIME(AXGearCCGameState, bCoreContested);
	DOREPLIFETIME(AXGearCCGameState, SubOwner0);
	DOREPLIFETIME(AXGearCCGameState, SubOwner1);
	DOREPLIFETIME(AXGearCCGameState, SubCapTeam0);
	DOREPLIFETIME(AXGearCCGameState, SubCapTeam1);
	DOREPLIFETIME(AXGearCCGameState, SubProgress0);
	DOREPLIFETIME(AXGearCCGameState, SubProgress1);
	DOREPLIFETIME(AXGearCCGameState, Winner);
	DOREPLIFETIME(AXGearCCGameState, PreEndTime);
	DOREPLIFETIME(AXGearCCGameState, FinalRows);
	DOREPLIFETIME(AXGearCCGameState, TabRows);
	DOREPLIFETIME(AXGearCCGameState, KillFeed);
	DOREPLIFETIME(AXGearCCGameState, ScoreHistA);
	DOREPLIFETIME(AXGearCCGameState, ScoreHistB);
	DOREPLIFETIME(AXGearCCGameState, BridgeFallTime);
	DOREPLIFETIME(AXGearCCGameState, Fields);
	DOREPLIFETIME(AXGearCCGameState, Rule5t);   // 🔴 docs/78 §5t: 右クリックのアビリティ・ジャマーの強化・進む壁のビット（サーバーの xgear.CC5t の写し = 手元の見えとカメラが読む）
	DOREPLIFETIME(AXGearCCGameState, BlueTeam);   // 🔴 docs/100 §7.1: 青のチームの番号（見えだけ）
	DOREPLIFETIME(AXGearCCGameState, MoveKind);   // 🔴 tune9 段 1: 走行の型（全員・試合ごとに 1 回 = 1 バイト）
}

AXGearCCPlayerState::AXGearCCPlayerState()
{
	SetNetUpdateFrequency(10.f);   // 台帳（data/cc_net_registry.json）の頻度と同じ数
}

void AXGearCCPlayerState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AXGearCCPlayerState, Team);
	DOREPLIFETIME(AXGearCCPlayerState, RoleIdx);
	DOREPLIFETIME_CONDITION(AXGearCCPlayerState, Kills, COND_OwnerOnly);   // 🔴 監査 段 6 b C-7: 書く所 0 の欄 = 全員へ配らない（人ごとの成績は TabRows / FinalRows）
	DOREPLIFETIME_CONDITION(AXGearCCPlayerState, Assists, COND_OwnerOnly);   // 🔴 監査 段 6 b C-7: 書く所 0 の欄 = 全員へ配らない（人ごとの成績は TabRows / FinalRows）
	DOREPLIFETIME_CONDITION(AXGearCCPlayerState, Deaths, COND_OwnerOnly);   // 🔴 監査 段 6 b C-7: 書く所 0 の欄 = 全員へ配らない（人ごとの成績は TabRows / FinalRows）
	DOREPLIFETIME_CONDITION(AXGearCCPlayerState, CaptureSec, COND_OwnerOnly);   // 🔴 監査 段 6 b C-7: 書く所 0 の欄 = 全員へ配らない（人ごとの成績は TabRows / FinalRows）
	DOREPLIFETIME_CONDITION(AXGearCCPlayerState, DamageDealt, COND_OwnerOnly);   // 🔴 監査 段 6 b C-7: 書く所 0 の欄 = 全員へ配らない（人ごとの成績は TabRows / FinalRows）
	DOREPLIFETIME_CONDITION(AXGearCCPlayerState, HealingDone, COND_OwnerOnly);   // 🔴 監査 段 6 b C-7: 書く所 0 の欄 = 全員へ配らない（人ごとの成績は TabRows / FinalRows）
	DOREPLIFETIME_CONDITION(AXGearCCPlayerState, RespawnAtTime, COND_OwnerOnly);   // 🔴 監査 段 6 b C-7: 書く所 0 の欄 = 全員へ配らない（人ごとの成績は TabRows / FinalRows）
	DOREPLIFETIME(AXGearCCPlayerState, bIsBot);
}

// ════ 🔴 HUD4h（計器・製品では無い）: 時計の行 ════
#if !UE_BUILD_SHIPPING
static float GXGearCCClockLog = 0.f;
static FAutoConsoleVariableRef CVarXGearCCClockLog(TEXT("xgear.CCClockLog"), GXGearCCClockLog, TEXT("CC HUD4h（計器）: 時計の行 [CC-CLOCK] を出す間隔（秒・既定 0 = 出さない・製品では無い）。サーバーとクライアントで同じ壁の時計（FPlatformTime）と世界の時計・Now()・差しを並べる"), ECVF_Cheat);
#endif
float XGearCCClockLogSec()
{
#if !UE_BUILD_SHIPPING
	return GXGearCCClockLog;
#else
	return 0.f;
#endif
}
void XGearCCClockTick(const UWorld* W, int32 Role)
{
#if !UE_BUILD_SHIPPING
	if (GXGearCCClockLog <= 0.f || !W) { return; }
	const AXGearCCGameState* G = AXGearCCGameState::Get(W);
	if (!G) { return; }
	struct FClockSt { const UWorld* World = nullptr; double Real0 = 0., World0 = 0., LastReal = 0., LastLog = -1e9, MaxFrame = 0.; int32 Frames = 0, LongFrames = 0; };
	static FClockSt St[2];
	FClockSt& S = St[Role & 1];
	const double Real = FPlatformTime::Seconds(), Wt = W->GetTimeSeconds();
	if (S.World != W) { S = FClockSt(); S.World = W; S.Real0 = Real; S.World0 = Wt; S.LastReal = Real; }   // 世界ごとに始める
	const double Fr = Real - S.LastReal;
	S.LastReal = Real;
	++S.Frames;
	if (Fr > S.MaxFrame) { S.MaxFrame = Fr; }
	if (Fr > 0.4)
	{
		++S.LongFrames;
		UE_LOG(LogTemp, Warning, TEXT("[CC-CLOCK] 🔴 長いフレーム（%s）: 実 %.3f 秒（世界の時計は 1 フレームに 0.4 秒までしか進まない）｜ 壁 %.3f・世界 %.3f"), Role == 0 ? TEXT("サーバー") : TEXT("クライアント"), Fr, Real, Wt);
	}
	if (Real - S.LastLog < double(GXGearCCClockLog)) { return; }
	S.LastLog = Real;
	double Dl = 0., Rp = 0., Sm = 0.; uint32 Nm = 0;
	G->ClockProbe(Dl, Rp, Sm, Nm);
	UE_LOG(LogTemp, Warning, TEXT("[CC-CLOCK] 役 %s（%s）｜ 壁 %.3f ｜ 世界 %.3f ｜ Now %.3f ｜ 差し %.4f ｜ 配られた世界 %.3f ｜ 標本の平均 %.4f（数 %u）｜ 世界の遅れ %.3f 秒（壁の進み − 世界の進み）｜ 長いフレーム %d・最長 %.3f ｜ フレーム %d"),
	       Role == 0 ? TEXT("サーバー") : TEXT("クライアント"), W->GetNetMode() == NM_Client ? TEXT("クライアントの世界") : (W->GetNetMode() == NM_DedicatedServer ? TEXT("専用サーバー") : TEXT("1 人 / 親")),
	       Real, Wt, double(G->Now()), Dl, Rp, Nm > 0 ? Sm / double(Nm) : 0., Nm, (Real - S.Real0) - (Wt - S.World0), S.LongFrames, S.MaxFrame, S.Frames);
#endif
}
