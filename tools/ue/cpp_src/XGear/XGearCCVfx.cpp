#include "XGearCCVfx.h"
#include "XGearCCCfg.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"

namespace
{
	// 段 a（試し）: エンジンの雛形をそのまま出す。段 b 以降で /Game/XGear/VFX の物へ替える（xgear.CCVfxSrc 0 = エンジンの雛形 / 1 = X-GEAR の物）
	int32 GSrc = 1;
	FAutoConsoleVariableRef CVarSrc(TEXT("xgear.CCVfxSrc"), GSrc, TEXT("CC: Niagara の効果の出どころ（1 = 既定 = /Game/XGear/VFX の物・無ければエンジンの雛形 / 0 = エンジンの雛形だけ = 試し）"));
	int32 GMaxLive = 96;
	FAutoConsoleVariableRef CVarMaxLive(TEXT("xgear.CCVfxMaxLive"), GMaxLive, TEXT("CC: 同時に生きている効果の部品の上限（越えたら小さい効果から出さない・既定 96）"));

	int32 NSpawn[4] = { 0, 0, 0, 0 };      // 砲口・当たり・撃破・ほか
	int32 NNull = 0, NCapped = 0, NMissing = 0;
	float LastLog = -99.f;
	TMap<FString, TWeakObjectPtr<UNiagaraSystem>> Cache;
	TSet<FString> Missing;

	UNiagaraSystem* Load(const TCHAR* GamePath, const TCHAR* EnginePath)
	{
		const FString Key = FString(GamePath) + TEXT("|") + EnginePath;
		if (const TWeakObjectPtr<UNiagaraSystem>* F = Cache.Find(Key)) { if (F->IsValid()) { return F->Get(); } }
		UNiagaraSystem* S = nullptr;
		if (GSrc != 0 && GamePath && *GamePath) { S = LoadObject<UNiagaraSystem>(nullptr, GamePath, nullptr, LOAD_NoWarn | LOAD_Quiet); }
		if (!S && EnginePath && *EnginePath) { S = LoadObject<UNiagaraSystem>(nullptr, EnginePath, nullptr, LOAD_NoWarn | LOAD_Quiet); }
		if (!S)
		{
			if (!Missing.Contains(Key)) { Missing.Add(Key); ++NMissing; UE_LOG(LogTemp, Error, TEXT("[CC-VFX] 🔴 効果の資産が無い: %s / %s"), GamePath ? GamePath : TEXT("—"), EnginePath ? EnginePath : TEXT("—")); }
			return nullptr;
		}
		S->AddToRoot();
		Cache.Add(Key, S);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] 読んだ: %s"), *S->GetPathName());
		return S;
	}

	int32 LiveCount(const UWorld* W)
	{
		int32 N = 0;
		for (TObjectIterator<UNiagaraComponent> It; It; ++It) { if (It->GetWorld() == W && It->IsActive()) { ++N; } }
		return N;
	}

	UNiagaraComponent* Spawn(UWorld* W, UNiagaraSystem* S, const FVector& Pos, const FRotator& Rot, float Scale, int32 Kind, const FLinearColor& Col)
	{
		if (!S) { return nullptr; }
		UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, S, Pos, Rot, FVector(Scale), /*bAutoDestroy=*/true, /*bAutoActivate=*/true, ENCPoolMethod::AutoRelease, /*bPreCullCheck=*/true);
		if (!C) { ++NNull; return nullptr; }   // 描かない所・間引き = null（docs/92 §10）
		C->SetVariableLinearColor(TEXT("User.Color"), Col);   // 無い値は無視される（雛形のまま）
		++NSpawn[FMath::Clamp(Kind, 0, 3)];
		return C;
	}
}

namespace XGearCCVfx
{
bool On(const UWorld* W)
{
	return W && XGearCCCfg::FxLook() >= 2 && W->GetNetMode() != NM_DedicatedServer && FApp::CanEverRender();
}

void Muzzle(UWorld* W, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon, float DistToCamCm)
{
	if (!On(W)) { return; }
	static const TCHAR* GameP[5] = { TEXT("/Game/XGear/VFX/NS_CC_Muzzle_Pulse.NS_CC_Muzzle_Pulse"), TEXT("/Game/XGear/VFX/NS_CC_Muzzle_Heavy.NS_CC_Muzzle_Heavy"), TEXT("/Game/XGear/VFX/NS_CC_Muzzle_Needle.NS_CC_Muzzle_Needle"),
	                                 TEXT("/Game/XGear/VFX/NS_CC_Muzzle_Dart.NS_CC_Muzzle_Dart"), TEXT("/Game/XGear/VFX/NS_CC_Muzzle_Arc.NS_CC_Muzzle_Arc") };
	UNiagaraSystem* S = Load(GameP[FMath::Clamp(Weapon, 0, 4)], TEXT("/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight.DirectionalBurstLightweight"));
	Spawn(W, S, Pos, Dir.Rotation(), 1.f, 0, XGearCCCfg::TeamColor(Team, LocalTeam));
}

void Hit(UWorld* W, const FVector& Pos, const FVector& Normal, int32 Team, int32 LocalTeam, int32 Weapon, bool bOnPawn, float SplashRM)
{
	if (!On(W)) { return; }
	static const TCHAR* GameP[5] = { TEXT("/Game/XGear/VFX/NS_CC_Hit_Pulse.NS_CC_Hit_Pulse"), TEXT("/Game/XGear/VFX/NS_CC_Hit_Heavy.NS_CC_Hit_Heavy"), TEXT("/Game/XGear/VFX/NS_CC_Hit_Needle.NS_CC_Hit_Needle"),
	                                 TEXT("/Game/XGear/VFX/NS_CC_Hit_Dart.NS_CC_Hit_Dart"), TEXT("/Game/XGear/VFX/NS_CC_Hit_Arc.NS_CC_Hit_Arc") };
	if (!bOnPawn && SplashRM <= 0.f && LiveCount(W) >= GMaxLive) { ++NCapped; return; }   // 上限: 床・壁への小さい当たりから出さない（機体への当たりと爆ぜる弾は出す）
	UNiagaraSystem* S = Load(GameP[FMath::Clamp(Weapon, 0, 4)], TEXT("/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst.DirectionalBurst"));
	const FVector N = Normal.IsNearlyZero() ? FVector::UpVector : Normal;
	Spawn(W, S, Pos, N.Rotation(), SplashRM > 0.f ? 1.6f : 1.f, 1, XGearCCCfg::TeamColor(Team, LocalTeam));
}

void Kill(UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam)
{
	if (!On(W)) { return; }
	UNiagaraSystem* S = Load(TEXT("/Game/XGear/VFX/NS_CC_Kill.NS_CC_Kill"), TEXT("/Niagara/DefaultAssets/Templates/Systems/SimpleExplosion.SimpleExplosion"));
	Spawn(W, S, Pos, FRotator::ZeroRotator, 1.f, 2, XGearCCCfg::TeamColor(VictimTeam, LocalTeam));
}

void LogStat(const UWorld* W, float EveryS)
{
	if (!W || !On(W)) { return; }
	const float T = W->GetTimeSeconds();
	if (T - LastLog < EveryS) { return; }
	LastLog = T;
	UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] 出した: 砲口 %d・当たり %d・撃破 %d・ほか %d ｜ 出せなかった（null）%d・上限で見送った %d・資産が無い %d 種 ｜ いま生きている部品 %d（上限 %d）｜ 出どころ %s"),
	       NSpawn[0], NSpawn[1], NSpawn[2], NSpawn[3], NNull, NCapped, NMissing, LiveCount(W), GMaxLive, GSrc != 0 ? TEXT("X-GEAR の物（無ければ雛形）") : TEXT("エンジンの雛形"));
}
}
