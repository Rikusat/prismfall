#include "XGearCCVfx.h"
#include "XGearCCCfg.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "GameFramework/PlayerController.h"

namespace
{
	// 段 a（試し）: エンジンの雛形をそのまま出す。段 b 以降で /Game/XGear/VFX の物へ替える（xgear.CCVfxSrc 0 = エンジンの雛形 / 1 = X-GEAR の物）
	int32 GSrc = 1;
	FAutoConsoleVariableRef CVarSrc(TEXT("xgear.CCVfxSrc"), GSrc, TEXT("CC: Niagara の効果の出どころ（1 = 既定 = /Game/XGear/VFX の物・無ければエンジンの雛形 / 0 = エンジンの雛形だけ = 試し）"));
	int32 GStage = 0;   // 🔴 関数の中の static にしない（起動の引数の時点で登録されていない = 効かなかった）
	FAutoConsoleVariableRef CVarStage(TEXT("xgear.CCVfxStage"), GStage, TEXT("CC の試し: 1 = 効果の見本の台（並べて撮る）/ 2 = 重さの台本（出し続ける）。既定 0"));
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

// ════ 見本の台（xgear.CCVfxStage 1）: 効果だけを決まった位置に並べて撮る = 撃ち合いの運に依らない枚 + いちばん重い場面の台本 ════
//   カメラの前 14 m に、上の段 = 砲口 5 種・下の段 = 当たり 5 種・真ん中の上 = 撃破。1.2 秒ごとに全部を同時に出し、0.08 秒後と 0.30 秒後に枚を撮る（vfx_<巡>_a / _b）。
//   xgear.CCVfxStage 2 = 重さの台本: 同じ並びを 0.15 秒ごとに出し続ける（8 機が撃ち合う量より多い）。
void StageTick(UWorld* W, float Dt)
{
	static float T = 0.f, Next = 1.5f;
	static int32 Cycle = 0, ShotMask = 0;
	if (GStage == 0 || !On(W)) { return; }
	APlayerController* PC = W->GetFirstPlayerController();
	if (!PC) { return; }
	FVector CamP; FRotator CamR;
	PC->GetPlayerViewPoint(CamP, CamR);
	const FVector Fw = FRotationMatrix(FRotator(0.f, CamR.Yaw, 0.f)).GetUnitAxis(EAxis::X), Rt = FRotationMatrix(FRotator(0.f, CamR.Yaw, 0.f)).GetUnitAxis(EAxis::Y);
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	T += Dt;
	if (T >= Next)
	{
		Next = T + (GStage == 2 ? 0.15f : 1.2f);
		++Cycle; ShotMask = 0;
		const FVector Base = CamP + Fw * 1400.f - FVector(0.f, 0.f, 120.f);
		for (int32 k = 0; k < 5; ++k)
		{
			const FVector Col = Base + Rt * (float(k - 2) * 280.f);
			Muzzle(W, Col + FVector(0.f, 0.f, 260.f), Rt, k % 2, Lt, k, 1400.f);
			Hit(W, Col + FVector(0.f, 0.f, 30.f), -Fw, k % 2, Lt, k, k == 2, k == 1 ? 3.5f : 0.f);
		}
		Kill(W, Base + FVector(0.f, 0.f, 480.f), 1, Lt);
		if (GStage == 2) { for (int32 k = 0; k < 5; ++k) { Hit(W, Base + Fw * 600.f + Rt * (float(k - 2) * 400.f), FVector::UpVector, (k + 1) % 2, Lt, k, true, 0.f); } }
	}
	if (GStage == 1 && Cycle >= 2 && Cycle <= 4)
	{
		const float Since = T - (Next - 1.2f);
		auto Shot = [&](int32 Bit, const TCHAR* Suf)
		{
			if (ShotMask & Bit) { return; }
			ShotMask |= Bit;
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/XGearAuto/vfx_%d_%s.png"), Cycle, Suf), false, false);
		};
		if (Since >= 0.08f) { Shot(1, TEXT("a")); }
		if (Since >= 0.30f && (ShotMask & 1)) { Shot(2, TEXT("b")); }
	}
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
