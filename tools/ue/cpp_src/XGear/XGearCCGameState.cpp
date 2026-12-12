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
