// XGearCCTeamState — 味方だけに配る器。設計 = XGearCCTeamState.h の頭。
#include "XGearCCTeamState.h"
#include "XGearCCPawn.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"
#include "HAL/IConsoleManager.h"
#include "XGearCCCfg.h"

// 試し（陰性対照・サーバー・既定 0）: 1 = 器を全員に配る（敵のクライアントにも届く = 計器が漏れを見つけられる事を確かめる）
static int32 GXGearCCTeamStateAll = 0;
static FAutoConsoleVariableRef CVarXGearCCTeamStateAll(TEXT("xgear.CCTeamStateAll"), GXGearCCTeamStateAll,
	TEXT("CC 網の試し（完成フェーズ 段 4 波 3・陰性対照）: 1 = 味方だけに配る器を全員に配る。既定 0"), ECVF_Cheat);

AXGearCCTeamState::AXGearCCTeamState()
{
	bReplicates = true;
	bAlwaysRelevant = false;   // 🔴 全員には配らない（下の IsNetRelevantFor が決める）
	SetNetUpdateFrequency(10.f);
	PrimaryActorTick.bCanEverTick = false;
}

void AXGearCCTeamState::BeginPlay()
{
	Super::BeginPlay();
	// 🔴 tune4（docs/78 §5z-24）: チームの共有の印の初めの値 = サーバーの口 xgear.CCVoKillTeam。撃破のたびに規則（TeamKillCall）が読み直す
	if (HasAuthority()) { KillCallOn = (XGearCCCfg::VoKillTeam() != 0) ? 1 : 0; }
}

void AXGearCCTeamState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AXGearCCTeamState, Team);
	DOREPLIFETIME(AXGearCCTeamState, Marks);
	DOREPLIFETIME(AXGearCCTeamState, Lands);
	DOREPLIFETIME(AXGearCCTeamState, Decoys);
	DOREPLIFETIME(AXGearCCTeamState, AllyHP);
	DOREPLIFETIME(AXGearCCTeamState, AllyTabRows);
	DOREPLIFETIME(AXGearCCTeamState, Spotted);
	DOREPLIFETIME(AXGearCCTeamState, KillCallSeq);
	DOREPLIFETIME(AXGearCCTeamState, KillCallN);
	DOREPLIFETIME(AXGearCCTeamState, KillCallKiller);
	DOREPLIFETIME(AXGearCCTeamState, KillCallOn);
}

bool AXGearCCTeamState::IsNetRelevantFor(const AActor* RealViewer, const AActor* ViewTarget, const FVector& SrcLocation) const
{
	// 見る側 = 接続の持ち主（プレイヤーコントローラ）。その機体のチームが同じときだけ届く
	if (GXGearCCTeamStateAll != 0) { return true; }
	const APlayerController* PC = Cast<APlayerController>(RealViewer);
	const AXGearCCPawn* VP = PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : Cast<AXGearCCPawn>(ViewTarget);
	return VP && VP->ConfigSerial > 0 && Team >= 0 && VP->Team == int32(Team);   // 🔴 監査 段 4 波 4 C-13: 設定が済んだ機体だけ（Team の既定 0 の窓 = 器に味方の HP が乗ったので閉じる）
}

AXGearCCTeamState* AXGearCCTeamState::Get(const UWorld* W, int32 InTeam)
{
	if (!W) { return nullptr; }
	for (TActorIterator<AXGearCCTeamState> It(W); It; ++It) { if (int32(It->Team) == InTeam) { return *It; } }
	return nullptr;
}

bool AXGearCCTeamState::IsMarked(const AXGearCCPawn* P, float Now) const
{
	for (const FXGearCCMark& M : Marks) { if (M.Target == P && Now < M.EndTime) { return true; } }
	return false;
}

void AXGearCCTeamState::ServerMark(AXGearCCPawn* Target, float EndTime, bool bWithHP)
{
	if (!HasAuthority() || !Target) { return; }
	for (FXGearCCMark& M : Marks) { if (M.Target == Target) { M.EndTime = FMath::Max(M.EndTime, EndTime); if (bWithHP) { M.HpEndTime = FMath::Max(M.HpEndTime, EndTime); } return; } }
	FXGearCCMark M;
	M.Target = Target;
	M.EndTime = EndTime;
	M.HpEndTime = bWithHP ? EndTime : 0.f;
	Marks.Add(M);
}

void AXGearCCTeamState::ServerKillCall(AXGearCCPawn* Killer, int32 N)
{
	if (!HasAuthority()) { return; }
	KillCallSeq = uint8(KillCallSeq + 1); if (KillCallSeq == 0) { KillCallSeq = 1; }   // 0 = まだ無い
	KillCallN = uint8(FMath::Clamp(N, 1, 255));
	KillCallKiller = Killer;
	ForceNetUpdate();   // 撃破の知らせ（機体の持ち主への知らせ）と同じ回りに出す = 音が遅れない
}

void AXGearCCTeamState::ServerKillCallOn(bool bOn)
{
	if (!HasAuthority()) { return; }
	const uint8 V = bOn ? 1 : 0;
	if (KillCallOn != V) { KillCallOn = V; ForceNetUpdate(); }   // 監査 tune4_b 無-2: 変わった時はすぐ配る（手元が前の印のまま待つ窓を短く）
}

void AXGearCCTeamState::ServerLand(AXGearCCPawn* Who, const FVector& Pos, float EndTime)
{
	if (!HasAuthority() || !Who) { return; }
	for (FXGearCCLandPlan& L : Lands) { if (L.Who == Who) { L.Pos = Pos; L.EndTime = EndTime; return; } }
	FXGearCCLandPlan L;
	L.Who = Who;
	L.Pos = Pos;
	L.EndTime = EndTime;
	Lands.Add(L);
}

void AXGearCCTeamState::ServerPrune(float Now)
{
	if (!HasAuthority()) { return; }
	for (int32 i = Marks.Num() - 1; i >= 0; --i) { if (!Marks[i].Target || Marks[i].Target->bDead || Marks[i].Target->IsActorBeingDestroyed() || Now >= Marks[i].EndTime) { Marks.RemoveAt(i); } }
	for (int32 i = Lands.Num() - 1; i >= 0; --i) { if (!Lands[i].Who || Lands[i].Who->bDead || Now >= Lands[i].EndTime) { Lands.RemoveAt(i); } }
}

int32 AXGearCCTeamState::FindHP(const AXGearCCPawn* P) const
{
	for (const FXGearCCTeamHP& E : AllyHP) { if (E.Who == P) { return E.HP; } }
	return -1;
}

int32 AXGearCCTeamState::FindSh(const AXGearCCPawn* P) const
{
	for (const FXGearCCTeamHP& E : AllyHP) { if (E.Who == P) { return int32(E.Sh); } }
	return -1;
}

int32 AXGearCCTeamState::MarkHP(const AXGearCCPawn* P, float Now) const
{
	for (const FXGearCCMark& M : Marks) { if (M.Target == P && Now < M.EndTime) { return M.TargetHP; } }
	return -1;
}

int32 AXGearCCTeamState::MarkSh(const AXGearCCPawn* P, float Now) const
{
	for (const FXGearCCMark& M : Marks) { if (M.Target == P && Now < M.EndTime) { return int32(M.TargetSh); } }
	return -1;
}

void AXGearCCTeamState::ServerSetHP(const TArray<FXGearCCTeamHP>& In, int32 MarkHpMode, int32 MarkShMode, float Now)
{
	if (!HasAuthority()) { return; }
	// 並びが同じなら、変わった要素だけ書く（複製は前に送った値と比べて変わった所だけを送る = 毎刻み呼んでも、変わらない回は何も送らない）
	if (AllyHP.Num() != In.Num()) { AllyHP = In; }
	else
	{
		for (int32 i = 0; i < In.Num(); ++i) { if (AllyHP[i].Who != In[i].Who || AllyHP[i].HP != In[i].HP || AllyHP[i].Sh != In[i].Sh) { AllyHP[i] = In[i]; } }
	}
	for (FXGearCCMark& M : Marks)
	{
		// 🔴 R-1 の推し: HP を載せるのはスキャンの印の間だけ（docs/89 §7.3「スキャン中の敵」・docs/86 §6）。ドローンの張り付き・分身の割れの印は印だけ
		const bool bWant = (MarkHpMode == 2) || (MarkHpMode == 1 && Now < M.HpEndTime);
		const int32 H = (bWant && M.Target && !M.Target->bDead) ? FMath::Clamp(FMath::CeilToInt(FMath::Max(M.Target->HP, 0.f)), 0, 32767) : -1;
		if (M.TargetHP != H) { M.TargetHP = H; }
		// 🔴 RI1 段 4 の頭（Rb 2026-12-25・DESIGN_ri1.md §16.15）: スキャンの印（HpEndTime の内）の間だけ、HP と一緒にエナジーシールドの残りも載せる。配る相手 = この器（味方だけ）= HP の棒と同じ
		//   MarkShMode 0 = 載せない（口 xgear.CCRi の 8 が切・xgear.CCMarkSh 0）/ 1 = スキャンの印だけ（xgear.CCMarkHP 2 でも広げない・xgear.CCMarkHP 0 なら載せない）/ 2 = 漏らす口（開発の版だけ = 陰性対照: 印の全部に載せる）
		const bool bWantSh = (MarkShMode == 2) || (MarkShMode == 1 && (MarkHpMode == 1 || MarkHpMode == 2) && Now < M.HpEndTime);
		const int16 S = (bWantSh && M.Target && !M.Target->bDead) ? int16(FMath::Clamp(FMath::CeilToInt(M.Target->ShieldSum()), 0, 16383)) : int16(-1);
		if (M.TargetSh != S) { M.TargetSh = S; }
	}
}

// 🔴 RI1 段 5a: ノイズの中の手元の読み口（XGearCCTeamState.h の説明のとおり）
namespace XGearCCJam
{
	bool GLocal = false;
	uint64 GFrame = 0;
	void SetLocal(bool bOn)
	{
#if !UE_BUILD_SHIPPING
		// 🔴 RI1 段 5a 監査 1 巡目 後で 6（開発の版だけの計器）: 手元（持ち主のクライアント）でノイズが 入 / 切 に替わった時に 1 行 = 形 A で「持ち主に届いて地図と印が止まった」の証人
		static uint64 JamOnFrames = 0;
		if (bOn) { ++JamOnFrames; }
		if (bOn != GLocal) { UE_LOG(LogTemp, Warning, TEXT("[CC-JAM-L] 手元のノイズ %s（フレーム %llu・入っていたフレームの延べ %llu）"), bOn ? TEXT("入 = 地図の敵の点と印を止める") : TEXT("切 = 戻す"), GFrameCounter, JamOnFrames); }
#endif
		GLocal = bOn; GFrame = GFrameCounter;
	}
	bool Local() { return GLocal && GFrameCounter - GFrame <= 2; }
	const TArray<TObjectPtr<AXGearCCPawn>>& Seen(const AXGearCCTeamState* Ts)
	{
		static const TArray<TObjectPtr<AXGearCCPawn>> Empty;
		return (Ts && !Local()) ? Ts->Spotted : Empty;
	}
	const TArray<FXGearCCMark>& Marks(const AXGearCCTeamState* Ts)
	{
		static const TArray<FXGearCCMark> Empty;
		return (Ts && !Local()) ? Ts->Marks : Empty;
	}
}
