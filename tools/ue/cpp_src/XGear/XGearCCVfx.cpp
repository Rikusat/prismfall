#include "XGearCCVfx.h"
#include "XGearCCCfg.h"
#include "XGearCCPawn.h"        // 段 7: 見通しの物差し（船体の箱）
#include "XGearCCTeamState.h"   // 段 7: 印つき
#include "XGearCCGameState.h"
#include "XGearCCCombatView.h"   // docs/93 P1: 残骸と白い写し（見せ弾の器が持つ）
#include "XGearCCFx2.h"          // P1 VFX 第 1 段
#include "Components/BoxComponent.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Engine/World.h"
#include "Engine/PostProcessVolume.h"   // p235: 盤面の露出の偏り
#include "XGearCCTuning.h"
#include "GameFramework/PlayerController.h"   // p210: 砲口の系をカメラからの距離で選ぶ
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
	// 出どころ: 1 = 既定 = /Game/XGear/VFX の物（tools/ue/22_build_cc_vfx.py が作る・無ければ 🔴 を出して雛形）/ 0 = エンジンの雛形だけ（段 a の試し）
	int32 GSrc = 1;
	FAutoConsoleVariableRef CVarSrc(TEXT("xgear.CCVfxSrc"), GSrc, TEXT("CC: Niagara の効果の出どころ（1 = 既定 = /Game/XGear/VFX の物 / 0 = エンジンの雛形だけ = 試し）"));
	int32 GStage = 0;   // 🔴 関数の中の static にしない（起動の引数の時点で登録されていない = 効かなかった）
	FAutoConsoleVariableRef CVarStage(TEXT("xgear.CCVfxStage"), GStage, TEXT("CC の試し: 1 = 効果の見本の台（並べて撮る）/ 2 = 重さの台本（出し続ける）。既定 0"));
	float GStageDistM = 9.f;
	FAutoConsoleVariableRef CVarStageDist(TEXT("xgear.CCVfxStageDistM"), GStageDistM, TEXT("CC の試し: 見本の台のカメラからの距離 m（既定 9）"));
	FString GSeq;
	FAutoConsoleVariableRef CVarSeq(TEXT("xgear.CCVfxSeq"), GSeq, TEXT("CC docs/93 P1 (measure): switch xgear.CCFxP1 by elapsed real seconds, e.g. 0:15:0:15:0 (with xgear.CCVfxSeqSec). Empty = off"), ECVF_Cheat);
	float GSeqSec = 30.f;
	FAutoConsoleVariableRef CVarSeqSec(TEXT("xgear.CCVfxSeqSec"), GSeqSec, TEXT("CC docs/93 P1 (measure): seconds per step of xgear.CCVfxSeq (default 30 = one [PERFW2] window)"), ECVF_Cheat);
	int32 GFxExpAuto = 1;
	FAutoConsoleVariableRef CVarFxExpAuto(TEXT("xgear.CCFxExpAuto"), GFxExpAuto, TEXT("CC p235: 効果・色の殻・味方の影の明るさを盤面の露出に合わせる（1 = 既定 = 2^（−0.75 − 露出の偏り）を掛ける・盤面 B = 1 / 0 = 前の定数のまま）"));
	float GExpKCached = 1.f;
	int32 GMaxLive = 96;
	FAutoConsoleVariableRef CVarMaxLive(TEXT("xgear.CCVfxMaxLive"), GMaxLive, TEXT("CC: 同時に生きている効果の部品の上限（越えたら床・壁への小さい当たりから出さない・既定 96）"));

	int32 NSpawn[6] = { 0, 0, 0, 0, 0, 0 };      // 砲口・当たり・撃破・状態・区画・スキルの光（監査 段 6 c C-5: 分けて数える）
	int32 NNull = 0, NCapped = 0, NMissing = 0, NEngineFallback = 0;
	float LastLog = -99.f, LastMpc = -99.f;
	// docs/93 P1 の計器
	int32 NTracerFx = 0, NTracerEnd = 0, NTracerRel = 0, NWreck = 0, NWreckFloor = 0, NWreckChunks = 0, NGhost = 0;
	struct FRetire { TWeakObjectPtr<UNiagaraComponent> C; float At = 0.f; };
	TArray<FRetire> Retire;
	TMap<FString, TWeakObjectPtr<UNiagaraSystem>> Cache;
	TSet<FString> Missing;

	UNiagaraSystem* Load(const FString& GamePath, const TCHAR* EnginePath)
	{
		// 監査 β P1a L-2: 既定の出どころ（X-GEAR の物）では鍵に雛形の道を入れない = 先読みと使う所で同じ鍵（2 度 読まない）
		const FString Key = (GSrc != 0) ? (GamePath + TEXT("|1")) : (GamePath + TEXT("|") + EnginePath + TEXT("|0"));
		if (const TWeakObjectPtr<UNiagaraSystem>* F = Cache.Find(Key)) { if (F->IsValid()) { return F->Get(); } }
		UNiagaraSystem* S = nullptr;
		if (GSrc != 0 && !GamePath.IsEmpty()) { S = LoadObject<UNiagaraSystem>(nullptr, *GamePath, nullptr, LOAD_NoWarn | LOAD_Quiet); }
		if (!S && GSrc != 0 && !Missing.Contains(Key))
		{
			// 🔴 資産の欠けは黙って雛形にしない（content の工程 22 が走っていない = 名指しして数える）
			Missing.Add(Key); ++NMissing;
			UE_LOG(LogTemp, Error, TEXT("[CC-VFX] 🔴 効果の資産が無い: %s（tools/ue/22_build_cc_vfx.py が作る）→ エンジンの雛形で代える"), *GamePath);
		}
		if (!S && EnginePath && *EnginePath) { S = LoadObject<UNiagaraSystem>(nullptr, EnginePath, nullptr, LOAD_NoWarn | LOAD_Quiet); if (S && GSrc != 0) { ++NEngineFallback; } }
		if (!S) { return nullptr; }
		S->AddToRoot();
		Cache.Add(Key, S);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] 読んだ: %s"), *S->GetPathName());
		return S;
	}

	FString GameP(const TCHAR* Name, int32 Team, int32 LocalTeam)
	{
		const TCHAR* Sfx = (Team == LocalTeam) ? TEXT("A") : TEXT("F");   // A = 味方の色 / F = 相手の色（相対色）
		return FString::Printf(TEXT("/Game/XGear/VFX/NS_CC_%s_%s.NS_CC_%s_%s"), Name, Sfx, Name, Sfx);
	}

	// p235: 効果の明るさの倍率 = 2^（基準の偏り − この盤面の偏り）。偏り = 境界なしの後処理の AutoExposureBias（手動の露出）
	float ExpKImpl(UWorld* W)
	{
		static double LastT = -10.0;
		static TWeakObjectPtr<const UWorld> Wc;
		const double NowT = FPlatformTime::Seconds();
		if (Wc.Get() == W && NowT - LastT < 1.0) { return GExpKCached; }
		Wc = W;
		LastT = NowT;
		float K = 1.f, Bias = XGearCC::FxRefEV;
		int32 NPpv = 0;
		if (GFxExpAuto != 0 && W)
		{
			for (TActorIterator<APostProcessVolume> It(W); It; ++It)
			{
				if (!It->bUnbound || !It->bEnabled || !It->Settings.bOverride_AutoExposureBias) { continue; }
				if (NPpv == 0) { Bias = It->Settings.AutoExposureBias; }
				++NPpv;
			}
			K = FMath::Clamp(FMath::Pow(2.f, XGearCC::FxRefEV - Bias), 0.1f, 4.f);
		}
		static bool bLogged = false;
		if (!bLogged || !FMath::IsNearlyEqual(K, GExpKCached, 1e-3f))
		{
			bLogged = true;
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] 効果の明るさの倍率（p235・xgear.CCFxExpAuto %d）: %.3f（前 %.3f）= 2^（基準の偏り %.2f − この盤面の露出の偏り %.2f）・境界なしの後処理 %d 個"),
			       GFxExpAuto, K, GExpKCached, XGearCC::FxRefEV, Bias, NPpv);
		}
		GExpKCached = K;
		return K;
	}

	// チームの色を材の表（MPC）へ: 青の候補を替えても効果の色が付いて来る
	void PushTeamColors(UWorld* W)
	{
		const float T = W->GetTimeSeconds();
		if (FMath::Abs(T - LastMpc) < 2.f) { return; }
		LastMpc = T;
		static TWeakObjectPtr<UMaterialParameterCollection> Mpc;
		if (!Mpc.IsValid()) { Mpc = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/VFX/MPC_XGearCCVfx.MPC_XGearCCVfx"), nullptr, LOAD_NoWarn | LOAD_Quiet); }
		if (!Mpc.IsValid()) { return; }
		const int32 Lt = XGearCCCfg::LocalTeam(W);
		UKismetMaterialLibrary::SetVectorParameterValue(W, Mpc.Get(), TEXT("TeamAlly"), XGearCCCfg::TeamColor(Lt, Lt));
		UKismetMaterialLibrary::SetVectorParameterValue(W, Mpc.Get(), TEXT("TeamFoe"), XGearCCCfg::TeamColor(1 - Lt, Lt));
		UKismetMaterialLibrary::SetScalarParameterValue(W, Mpc.Get(), TEXT("ExpK"), ExpKImpl(W));   // p235
	}

	int32 LiveCount(const UWorld* W)
	{
		// 1 フレームに 1 回だけ数える（当たりのたびに全部の部品を回さない）
		static uint64 Frame = 0; static int32 Cached = 0; static TWeakObjectPtr<const UWorld> Wc;
		if (Frame == GFrameCounter && Wc.Get() == W) { return Cached; }
		Frame = GFrameCounter; Wc = W;
		int32 N = 0;
		for (TObjectIterator<UNiagaraComponent> It; It; ++It) { if (It->GetWorld() == W && It->IsActive()) { ++N; } }
		Cached = N;
		return N;
	}

	UNiagaraComponent* Spawn(UWorld* W, UNiagaraSystem* S, const FVector& Pos, const FRotator& Rot, float Scale, int32 Kind)
	{
		if (!S) { return nullptr; }
		PushTeamColors(W);
		UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, S, Pos, Rot, FVector(Scale), /*bAutoDestroy=*/true, /*bAutoActivate=*/true, ENCPoolMethod::AutoRelease, /*bPreCullCheck=*/true);
		if (!C) { ++NNull; return nullptr; }   // 描かない所・間引き = null（docs/92 §10）
		++NSpawn[FMath::Clamp(Kind, 0, 5)];
		return C;
	}

	const TCHAR* WeaponKey(int32 Weapon)
	{
		static const TCHAR* K[5] = { TEXT("Pulse"), TEXT("Heavy"), TEXT("Needle"), TEXT("Dart"), TEXT("Arc") };
		return K[FMath::Clamp(Weapon, 0, 4)];
	}
}

namespace XGearCCVfx
{
float ExpK(UWorld* W) { return ExpKImpl(W); }   // p235: 効果の明るさの倍率（盤面の露出の偏りから）
float ExpKLast() { return GExpKCached; }
void ForceTeamColors() { LastMpc = -100.f; }   // 🔴 docs/100 §7.1
void PushTeamColorsNow(UWorld* W) { if (W && On(W)) { LastMpc = -100.f; PushTeamColors(W); } }

bool On(const UWorld* W)
{
	return W && XGearCCCfg::FxLook() >= 2 && W->GetNetMode() != NM_DedicatedServer && FApp::CanEverRender();
}

void Muzzle(UWorld* W, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon, float DistToCamCm)
{
	if (!On(W)) { return; }
	// p210: カメラから 12 m より近い砲口（= 自機を後ろから見る）は小さい版。r2 = 76 で「照準の所の棘の星」・r3 = 54 で「砲口の光が無い」= 分けるのは大きさでなく近さ
	const TCHAR* MuzzleKey = TEXT("Muzzle");
	if (XGearCCCfg::FxP1() & 2)
	{
		MuzzleKey = TEXT("Muzzle2");
		if (const APlayerController* PC = W->GetFirstPlayerController())
		{
			FVector Cp; FRotator Cr; PC->GetPlayerViewPoint(Cp, Cr);
			if (FVector::DistSquared(Cp, Pos) < FMath::Square(1200.0)) { MuzzleKey = TEXT("Muzzle2o"); }
		}
	}
	UNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT("%s_%s"), MuzzleKey, WeaponKey(Weapon)), Team, LocalTeam), TEXT("/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight.DirectionalBurstLightweight"));
	Spawn(W, S, Pos, Dir.Rotation(), 1.f, 0);
}

void Hit(UWorld* W, const FVector& Pos, const FVector& Normal, int32 Team, int32 LocalTeam, int32 Weapon, bool bOnPawn, float SplashRM)
{
	if (!On(W)) { return; }
	if (!bOnPawn && SplashRM <= 0.f && LiveCount(W) - FMath::Max(0, NTracerFx - NTracerEnd) >= GMaxLive) { ++NCapped; return; }   // 監査 β P1a D-8: 飛んでいる弾の筋は上限に数えない   // 上限: 床・壁への小さい当たりから出さない（機体への当たりと爆ぜる弾は出す）
	const TCHAR* HitKey = ((XGearCCCfg::FxP1() & 18) == 18) ? TEXT("Hit3") : (XGearCCCfg::FxP1() & 2) ? (XGearCCCfg::FxShard() != 0 ? TEXT("Hit2g") : TEXT("Hit2")) : TEXT("Hit");   // p251: 薄い剥片の写し   // p237: ビット 16 = 素材つきの版
	UNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT("%s_%s"), HitKey, WeaponKey(Weapon)), Team, LocalTeam), TEXT("/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst.DirectionalBurst"));
	const FVector N = Normal.IsNearlyZero() ? FVector::UpVector : Normal;
	Spawn(W, S, Pos + N * 6.f, N.Rotation(), 1.f, 1);
}

void Kill(UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam)
{
	if (!On(W)) { return; }
	UNiagaraSystem* S = Load(GameP(((XGearCCCfg::FxP1() & 17) == 17) ? TEXT("Kill3") : (XGearCCCfg::FxP1() & 1) ? (XGearCCCfg::FxShard() != 0 ? TEXT("Kill2g") : TEXT("Kill2")) : TEXT("Kill"), VictimTeam, LocalTeam), TEXT("/Niagara/DefaultAssets/Templates/Systems/SimpleExplosion.SimpleExplosion"));
	Spawn(W, S, Pos, FRotator(90.f, 0.f, 0.f), 1.f, 2);
}

UNiagaraComponent* TracerBegin(UWorld* W, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon)
{
	if (!On(W) || (XGearCCCfg::FxP1() & 2) == 0) { return nullptr; }
	const FString TrKey = (XGearCCCfg::FxP1() & 16) ? FString::Printf(TEXT("Tracer3_%s"), WeaponKey(Weapon)) : FString::Printf(TEXT("Tracer_%s"), WeaponKey(Weapon));   // p237: ビット 16 = 尾の絵
	UNiagaraSystem* S = Load(GameP(*TrKey, Team, LocalTeam), TEXT(""));
	if (!S) { return nullptr; }
	PushTeamColors(W);
	// 🔴 毎フレーム動かす部品 = 自分で返す（AutoRelease だと、効果が終わった後に別の効果へ使い回された部品を動かす事になる）
	UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, S, Pos, Dir.Rotation(), FVector(1.f), /*bAutoDestroy=*/false, /*bAutoActivate=*/true, ENCPoolMethod::ManualRelease, /*bPreCullCheck=*/true);
	if (!C) { ++NNull; return nullptr; }
	++NTracerFx;
	return C;
}

void TracerEnd(UWorld* W, UNiagaraComponent* C)
{
	if (!C || !W) { return; }
	C->DeactivateImmediate();   // 弾が止まった = 筋の粒も即座に消す（当たった先へ突き抜けて見えない）
	FRetire R; R.C = C; R.At = W->GetTimeSeconds() + 0.05f;
	Retire.Add(R);
	++NTracerEnd;
}

int32 Preload(UWorld* W)
{
	if (!On(W)) { return 0; }
	const double T0 = FPlatformTime::Seconds();
	int32 N = 0, NMiss0 = NMissing;
	static const TCHAR* Team2[] = { TEXT("Muzzle_Pulse"), TEXT("Muzzle_Heavy"), TEXT("Muzzle_Needle"), TEXT("Muzzle_Dart"), TEXT("Muzzle_Arc"),
	                                TEXT("Hit_Pulse"), TEXT("Hit_Heavy"), TEXT("Hit_Needle"), TEXT("Hit_Dart"), TEXT("Hit_Arc"),
	                                TEXT("Kill"), TEXT("Field_Canopy"), TEXT("Cast"),
	                                TEXT("Tracer_Pulse"), TEXT("Tracer_Heavy"), TEXT("Tracer_Needle"), TEXT("Tracer_Dart"), TEXT("Tracer_Arc"),
	                                TEXT("Muzzle2_Pulse"), TEXT("Muzzle2_Heavy"), TEXT("Muzzle2_Needle"), TEXT("Muzzle2_Dart"), TEXT("Muzzle2_Arc"),
	                                TEXT("Muzzle2o_Pulse"), TEXT("Muzzle2o_Heavy"), TEXT("Muzzle2o_Needle"), TEXT("Muzzle2o_Dart"), TEXT("Muzzle2o_Arc"),
	                                };   // p248: 素材つきの版（Kill3・Hit3・Tracer3）は PreloadP3 へ / p251: 撃破と当たり（Kill2・Hit2_*）= 破片の形で読む物が違う（下）
	for (const TCHAR* Nm : Team2) { for (int32 t = 0; t < 2; ++t) { if (Load(GameP(Nm, t, 0), TEXT(""))) { ++N; } } }
	{
		// p251: 使う方だけ読む（薄い剥片の写し = Kill2g・Hit2g_* / 前 = Kill2・Hit2_*）。部屋で口を切り替えた時は、最初に使う瞬間に読む
		const bool bG = XGearCCCfg::FxShard() != 0;
		static const TCHAR* Wk[] = { TEXT("Pulse"), TEXT("Heavy"), TEXT("Needle"), TEXT("Dart"), TEXT("Arc") };
		for (int32 t = 0; t < 2; ++t)
		{
			if (Load(GameP(bG ? TEXT("Kill2g") : TEXT("Kill2"), t, 0), TEXT(""))) { ++N; }
			for (const TCHAR* K : Wk) { if (Load(GameP(*FString::Printf(TEXT("%s_%s"), bG ? TEXT("Hit2g") : TEXT("Hit2"), K), t, 0), TEXT(""))) { ++N; } }
		}
	}
	static const TCHAR* Neutral[] = { TEXT("Status_Stun"), TEXT("Status_Slow"), TEXT("Status_Seal"), TEXT("Status_Break"), TEXT("Field_Heal"), TEXT("Field_Anchor") };
	for (const TCHAR* Nm : Neutral) { if (Load(FString::Printf(TEXT("/Game/XGear/VFX/NS_CC_%s_N.NS_CC_%s_N"), Nm, Nm), TEXT(""))) { ++N; } }
	PushTeamColors(W);
	UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] 先読み: 効果の系 %d 個を読んだ（無い %d 種）・%.0f ms"), N, NMissing - NMiss0, (FPlatformTime::Seconds() - T0) * 1000.0);
	return N;
}

int32 PreloadP3(UWorld* W)
{
	// p248: 素材つきの版（爆発のコマ送り・当たり・弾の尾の絵）= xgear.CCFxP1 の 16 の位が入のときだけ読む（前は切でも試合の頭で読んでいた = +0.33 秒）
	if (!On(W)) { return 0; }
	const double T0 = FPlatformTime::Seconds();
	int32 N = 0, NMiss0 = NMissing;
	static const TCHAR* Team3[] = { TEXT("Kill3"), TEXT("Hit3_Pulse"), TEXT("Hit3_Heavy"), TEXT("Hit3_Needle"), TEXT("Hit3_Dart"), TEXT("Hit3_Arc"),
	                                TEXT("Tracer3_Pulse"), TEXT("Tracer3_Heavy"), TEXT("Tracer3_Needle"), TEXT("Tracer3_Dart"), TEXT("Tracer3_Arc") };
	for (const TCHAR* Nm : Team3) { for (int32 t = 0; t < 2; ++t) { if (Load(GameP(Nm, t, 0), TEXT(""))) { ++N; } } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] 先読み（素材つきの版・16 の位）: 効果の系 %d 個を読んだ（無い %d 種）・%.0f ms"), N, NMissing - NMiss0, (FPlatformTime::Seconds() - T0) * 1000.0);
	return N;
}

void NoteWreck(bool bFloor, int32 NChunks, bool bGhost)
{
	++NWreck; if (bFloor) { ++NWreckFloor; } NWreckChunks += NChunks; if (bGhost) { ++NGhost; }
}

void Status(UWorld* W, const FVector& Pos, int32 Kind)
{
	if (!On(W)) { return; }
	static const TCHAR* K[4] = { TEXT("Stun"), TEXT("Slow"), TEXT("Seal"), TEXT("Break") };
	const FString P = FString::Printf(TEXT("/Game/XGear/VFX/NS_CC_Status_%s_N.NS_CC_Status_%s_N"), K[FMath::Clamp(Kind, 0, 3)], K[FMath::Clamp(Kind, 0, 3)]);
	Spawn(W, Load(P, TEXT("")), Pos, FRotator(90.f, 0.f, 0.f), 1.f, 3);
}

void Field(UWorld* W, const FVector& Pos, int32 Kind, float RadiusM, int32 Team, int32 LocalTeam)
{
	if (!On(W)) { return; }
	const FString P = Kind == 1 ? FString(TEXT("/Game/XGear/VFX/NS_CC_Field_Heal_N.NS_CC_Field_Heal_N")) : (Kind == 2 ? FString(TEXT("/Game/XGear/VFX/NS_CC_Field_Anchor_N.NS_CC_Field_Anchor_N")) : GameP(TEXT("Field_Canopy"), Team, LocalTeam));
	Spawn(W, Load(P, TEXT("")), Pos + FVector(0.f, 0.f, 80.f), FRotator(90.f, 0.f, 0.f), FMath::Clamp(RadiusM / 14.f, 0.4f, 1.6f), 4);
}

void Cast(UWorld* W, const FVector& Pos, int32 Team, int32 LocalTeam)
{
	if (!On(W)) { return; }
	Spawn(W, Load(GameP(TEXT("Cast"), Team, LocalTeam), TEXT("")), Pos, FRotator(90.f, 0.f, 0.f), 1.f, 5);
}

// ════ 見本の台（xgear.CCVfxStage 1）: 効果だけを決まった位置に並べて撮る = 撃ち合いの運に依らない枚 + いちばん重い場面の台本 ════
//   カメラの前（既定 9 m）に、上の段 = 砲口 5 種・下の段 = 当たり 5 種（味方の色と相手の色を交互）・真ん中の上 = 撃破。
//   1.2 秒ごとに全部を同時に出し、0.05 秒後と 0.20 秒後に枚を撮る（vfx_<巡>_a / _b）。
//   xgear.CCVfxStage 2 = 重さの台本: 同じ並び + 機体への当たり 5 つを 0.15 秒ごとに出し続ける（8 機が撃ち合う量より多い）。
void StageTick(UWorld* W, float Dt)
{
	// p245: 露出の倍率を毎フレーム読む（中は 1 秒の控え）。変わったら材の表へすぐ書く（誰かが撃つまで前の値が残らない）
	if (W && On(W))
	{
		static float ExpKPushed = -1.f;   // p247（監査 3 巡目 L-3）: 材の表へ最後に書いた値（控えの差で比べると、先に別の所が控えを書き換えた時に飛ぶ）
		const float ExpKNow = ExpKImpl(W);
		if (!FMath::IsNearlyEqual(ExpKPushed, ExpKNow, 1e-3f)) { LastMpc = -100.f; PushTeamColors(W); ExpKPushed = ExpKNow; }
	}
	static float T = 0.f, Next = 1.5f;
	static int32 Cycle = 0, ShotMask = 0;
	// docs/93 P1 (measure): xgear.CCFxP1 を実秒で切り替える（[PERFW2] の 30 秒窓と同じ刻み = 同じランの A-B-A）
	if (!GSeq.IsEmpty() && W)
	{
		static double SeqT0 = -1.0; static int32 SeqIdx = -1;
		if (SeqT0 < 0.0) { SeqT0 = FPlatformTime::Seconds(); }
		TArray<FString> Vals;
		GSeq.Replace(TEXT("\""), TEXT("")).ParseIntoArray(Vals, TEXT(":"), true);
		const int32 Idx = FMath::Min(int32((FPlatformTime::Seconds() - SeqT0) / FMath::Max(1.0, double(GSeqSec))), Vals.Num() - 1);
		if (Idx != SeqIdx && Vals.IsValidIndex(Idx))
		{
			SeqIdx = Idx;
			if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCFxP1"))) { Cv->Set(FCString::Atoi(*Vals[Idx]), ECVF_SetByConsole); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] 順（xgear.CCVfxSeq）: 実秒 %.1f → xgear.CCFxP1 %s（段 %d）"), FPlatformTime::Seconds() - SeqT0, *Vals[Idx], Idx);
		}
	}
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
		const FVector Base = CamP + Fw * (GStageDistM * 100.f) - FVector(0.f, 0.f, 60.f);
		const float Sp = GStageDistM * 22.f;
		for (int32 k = 0; k < 5; ++k)
		{
			const FVector Col = Base + Rt * (float(k - 2) * Sp);
			const int32 Tm = (k % 2 == 0) ? Lt : 1 - Lt;
			Muzzle(W, Col + FVector(0.f, 0.f, Sp * 0.75f), Rt, Tm, Lt, k, GStageDistM * 100.f);
			Hit(W, Col - FVector(0.f, 0.f, Sp * 0.35f), -Fw, Tm, Lt, k, k == 2, k == 1 ? 3.5f : 0.f);
		}
		Kill(W, Base + FVector(0.f, 0.f, Sp * 1.9f), 1 - Lt, Lt);
		if (GStage == 1)
		{
			for (int32 k = 0; k < 4; ++k) { Status(W, Base + Rt * ((float(k) - 1.5f) * Sp * 1.2f) + FVector(0.f, 0.f, Sp * 1.35f), k); }
			if (Cycle % 2 == 0) { Cast(W, Base + Rt * (Sp * 3.2f), Lt, Lt); Cast(W, Base - Rt * (Sp * 3.2f), 1 - Lt, Lt); }
		}
		if (GStage == 2) { for (int32 k = 0; k < 5; ++k) { Hit(W, Base + Fw * 600.f + Rt * (float(k - 2) * 400.f), FVector::UpVector, (k + 1) % 2, Lt, k, true, 0.f); } }
		// docs/93 P1: 重さの台本に、見せ弾 10 発（弾の筋）と残骸（1.2 秒に 1 回）も足す = 製品の口（AddShot・AddWreck）
		if (GStage == 2)
		{
			if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(W))
			{
				for (int32 k = 0; k < 10; ++k) { CV->AddShot(nullptr, Base + Rt * (float(k - 5) * 220.f) + FVector(0.f, 0.f, 120.f + float(k % 3) * 60.f), (Fw + Rt * (float(k - 5) * 0.03f)).GetSafeNormal(), k % 5); }
				if (Cycle % 8 == 0 && (XGearCCCfg::FxP1() & 1) != 0) { if (const AXGearCCPawn* MeP = Cast<AXGearCCPawn>(PC->GetPawn())) { CV->AddWreck(MeP, (Cycle / 8) % 2 == 0 ? Lt : 1 - Lt); } }   // 監査 L-4: 口のビット 1 が入っている間だけ
			}
		}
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
		if (Since >= 0.02f) { Shot(1, TEXT("a")); }
		if (Since >= 0.20f && (ShotMask & 1)) { Shot(2, TEXT("b")); }
	}
}

void LogStat(const UWorld* W, float EveryS)
{
	if (!W || !On(W)) { return; }
	const float T = W->GetTimeSeconds();
	// docs/93 P1 ②: 止めた弾の帯の部品を、帯が消えた頃に置き場へ返す（毎フレーム）
	for (int32 i = Retire.Num() - 1; i >= 0; --i)
	{
		if (!Retire[i].C.IsValid()) { Retire.RemoveAtSwap(i); continue; }
		if (T >= Retire[i].At) { Retire[i].C->ReleaseToPool(); ++NTracerRel; Retire.RemoveAtSwap(i); }
	}
	if (T - LastLog < EveryS) { return; }
	LastLog = T;
	UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] P1（xgear.CCFxP1 %d）: 弾の帯 出した %d・止めた %d・返した %d（返すのを待っている %d）｜ 残骸 %d 回（床あり %d・欠片 %d 個）・白い写し %d"),
	       XGearCCCfg::FxP1(), NTracerFx, NTracerEnd, NTracerRel, Retire.Num(), NWreck, NWreckFloor, NWreckChunks, NGhost);
	UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] 出した: 砲口 %d・当たり %d・撃破 %d・状態 %d・区画 %d・スキルの光 %d ｜ 出せなかった（null）%d・上限で見送った %d ｜ 資産が無い %d 種・雛形で代えた %d 種（0 であるべき）｜ いま生きている部品 %d（上限 %d）｜ 出どころ %s"),
	       NSpawn[0], NSpawn[1], NSpawn[2], NSpawn[3], NSpawn[4], NSpawn[5], NNull, NCapped, NMissing, NEngineFallback, LiveCount(W), GMaxLive, GSrc != 0 ? TEXT("X-GEAR の物") : TEXT("エンジンの雛形"));
}
}

// ════ 段 7: 敵の位置に出す物の物差し（見通し）と、撃破の効果の門 ════
namespace
{
	int32 GKillLos = 1;
	FAutoConsoleVariableRef CVarKillLos(TEXT("xgear.CCVfxKillLos"), GKillLos,
		TEXT("CC: 敵の撃破の効果（上へ抜ける光の筋）に、状態の効果と同じ条件（印つき or 船体の点への見通し）を掛ける（1 = 既定 = Ric の判定 docs/78 §5m-4 / 0 = 前の作り = 陰性対照）"), ECVF_Cheat);
	int32 KillFoeSeenN = 0, KillFoeHiddenN = 0, KillFoeHiddenShownN = 0, KillFoeSkippedN = 0;
	// p220（監査 β P1b E-6）: 当たった機体の白い光にも、同じ門の計器と陰性対照の口
	int32 GHitLos = 1;
	FAutoConsoleVariableRef CVarHitLos(TEXT("xgear.CCVfxHitLos"), GHitLos,
		TEXT("CC: 当たった敵の機体の白い光に、見通しの門を掛ける（1 = 既定 / 0 = 門なし = 陰性対照）"), ECVF_Cheat);
	int32 HitFoeSeenN = 0, HitFoeHiddenN = 0, HitFoeHiddenShownN = 0, HitFoeSkippedN = 0, HitAllyN = 0;
}

namespace XGearCCVfx
{
bool FoeSeen(UWorld* W, const AXGearCCPawn* P, int32 LocalTeam)
{
	if (!W || !P) { return false; }
	const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(W, LocalTeam);
	const AXGearCCGameState* Gs = AXGearCCGameState::Get(W);
	if (Ts && Gs && !XGearCCJam::Local() && Ts->IsMarked(P, Gs->Now())) { return true; }   // 🔴 RI1 段 5a: ノイズの中 = 印で壁越しの敵の効果を通さない
	FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
	if (APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCVfxLos), false);
	FHitResult H;
	const float TopZ = P->Hull ? FMath::Max(4.f, float(P->Hull->GetScaledBoxExtent().Z) - 6.f) : 30.f;
	for (const float Zo : { 60.f, 0.f, TopZ })
	{
		if (!W->LineTraceSingleByObjectType(H, CamP, P->GetActorLocation() + FVector(0.f, 0.f, Zo), Obj, Q)) { return true; }
	}
	return false;
}

// 🔴 p228（docs/78 §5p-3）: 味方の機体の見通し = カメラから船体の箱の中の 3 点（低い点・中心・上端の少し下 = FoeSeen と同じ点）のうち通った本数（0〜3）。
//    0 = 壁越し（名札を描かない）/ 3 未満 = 一部が隠れている（機体の影の部品を出す）。味方だけに使う（敵の物差しは FoeSeen のまま）
int32 HullLosN(UWorld* W, const AXGearCCPawn* P, const FVector& CamP)
{
	if (!W || !P) { return 3; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCAllyLos), false);
	FHitResult H;
	const float TopZ = P->Hull ? FMath::Max(4.f, float(P->Hull->GetScaledBoxExtent().Z) - 6.f) : 30.f;
	int32 N = 0;
	for (const float Zo : { 60.f, 0.f, TopZ })
	{
		if (!W->LineTraceSingleByObjectType(H, CamP, P->GetActorLocation() + FVector(0.f, 0.f, Zo), Obj, Q)) { ++N; }
	}
	return N;
}

void KillPawn(UWorld* W, const AXGearCCPawn* Victim, int32 LocalTeam)
{
	if (!On(W) || !Victim) { return; }
	const bool bAllyK = !XGearCCCfg::LocalUnknown(W) && Victim->Team == LocalTeam;   // 🔴 RI1 段 3（C-458）: 手元の機体が届く前は全部 敵 = 見通しの門へ
	XGearCCCfg::NoMeNote(W, 1, Victim->Team, bAllyK);
	if (!bAllyK)
	{
		const bool bSeen = FoeSeen(W, Victim, LocalTeam);
		if (bSeen) { ++KillFoeSeenN; } else { ++KillFoeHiddenN; }
		if (!bSeen && GKillLos != 0) { ++KillFoeSkippedN; return; }
		if (!bSeen) { ++KillFoeHiddenShownN; }
	}
	XGearCCFeel::Mark(TEXT("kill"), TEXT("light"));   // C-360: 撃破の効果を出したコマ
	if (XGearCCFx2::On(W)) { if (AXGearCCCombatView* CV2 = AXGearCCCombatView::Get(W)) { CV2->AddKill2(Victim, LocalTeam); } return; }   // P1 VFX 第 1 段: 撃破の見せ場（溜め → 砕ける → 余韻）
	Kill(W, Victim->GetActorLocation(), Victim->Team, LocalTeam);
	// docs/93 P1 ①: 倒れた姿の白い写しと、床に残る残骸（上の見通しの門の内側 = 見通しの無い敵の位置を教えない）
	if (XGearCCCfg::FxP1() & 1) { if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(W)) { CV->AddWreck(Victim, LocalTeam); } }
}

bool HitFlashGate(UWorld* W, const AXGearCCPawn* Victim, int32 LocalTeam)
{
	if (!W || !Victim) { return false; }
	const bool bAllyH = !XGearCCCfg::LocalUnknown(W) && Victim->Team == LocalTeam;   // 🔴 RI1 段 3（C-458）: 手元の機体が届く前は全部 敵 = 見通しの門へ
	XGearCCCfg::NoMeNote(W, 0, Victim->Team, bAllyH);
	if (bAllyH) { ++HitAllyN; return true; }
	const bool bSeen = FoeSeen(W, Victim, LocalTeam);
	if (bSeen) { ++HitFoeSeenN; } else { ++HitFoeHiddenN; }
	if (!bSeen && GHitLos != 0) { ++HitFoeSkippedN; return false; }
	if (!bSeen) { ++HitFoeHiddenShownN; }
	return true;
}

void HitLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutAlly, int32& OutCvar)
{
	OutSeen = HitFoeSeenN; OutHidden = HitFoeHiddenN; OutHiddenShown = HitFoeHiddenShownN; OutSkipped = HitFoeSkippedN; OutAlly = HitAllyN; OutCvar = GHitLos;
}

void KillLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutCvar)
{
	OutSeen = KillFoeSeenN; OutHidden = KillFoeHiddenN; OutHiddenShown = KillFoeHiddenShownN; OutSkipped = KillFoeSkippedN; OutCvar = GKillLos;
}
}   // namespace XGearCCVfx
