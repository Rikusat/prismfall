#include "XGearCCGameState.h"
#include "Engine/World.h"
#include "Net/UnrealNetwork.h"

AXGearCCGameState::AXGearCCGameState()
{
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
	DOREPLIFETIME(AXGearCCGameState, CoreInsideA);
	DOREPLIFETIME(AXGearCCGameState, CoreInsideB);
	DOREPLIFETIME(AXGearCCGameState, SubOwner0);
	DOREPLIFETIME(AXGearCCGameState, SubOwner1);
	DOREPLIFETIME(AXGearCCGameState, SubCapTeam0);
	DOREPLIFETIME(AXGearCCGameState, SubCapTeam1);
	DOREPLIFETIME(AXGearCCGameState, SubProgress0);
	DOREPLIFETIME(AXGearCCGameState, SubProgress1);
	DOREPLIFETIME(AXGearCCGameState, Winner);
}

void AXGearCCPlayerState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AXGearCCPlayerState, Team);
	DOREPLIFETIME(AXGearCCPlayerState, RoleIdx);
	DOREPLIFETIME(AXGearCCPlayerState, Kills);
	DOREPLIFETIME(AXGearCCPlayerState, Assists);
	DOREPLIFETIME(AXGearCCPlayerState, Deaths);
	DOREPLIFETIME(AXGearCCPlayerState, CaptureSec);
	DOREPLIFETIME(AXGearCCPlayerState, DamageDealt);
	DOREPLIFETIME(AXGearCCPlayerState, HealingDone);
	DOREPLIFETIME(AXGearCCPlayerState, RespawnAtTime);
	DOREPLIFETIME(AXGearCCPlayerState, bIsBot);
}
