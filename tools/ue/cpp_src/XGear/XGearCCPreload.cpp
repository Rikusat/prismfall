// 🔴 LOAD1 直し 1（Ric 2026-12-17・docs/78 §5z-48・原因 = tools/look/beta/load1/REPORT_load1.md §1・2）:
//   試合の見えの役（AXGearCCCombatView）が最初の Tick でしていた効果の先読み（同期の読み込み 約 430 個）を、**世界を読み込んだ直後・画が出る前**に済ませる。
//   場所 = FCoreUObjectDelegates::PostLoadMapWithWorld（UEngine::LoadMap の終わり = 1 人・親・クライアントのどれでも、新しい世界の最初の描きより前）。
//   CORE CONQUEST の世界だけ（マップの既定の GameMode が AXGearCCGameMode の子 = マップに焼いてある値 = クライアントでも読める）・描かない機械（専用サーバー）は何もしない。
//   読む物は前と同じ関数（XGearCCVfx::Preload・PreloadP3・XGearCCFx2::Preload = 読んだ物は覚える = 見えの役が後で呼んでもすぐ返る）+ 見えの役が自分で読む小さな物（同じ道）。
//   役は生まない（生む順を変えない）。切る口 = xgear.CCPreloadEarly 0（前 = 最初の Tick で読む）・起動の引数 -XGearPreloadEarly=0（製品の版の測り用）。
#include "CoreMinimal.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/Parse.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/UObjectGlobals.h"
#include "XGearCCCfg.h"
#include "XGearCCFrameRec.h"
#include "XGearCCFx2.h"
#include "XGearCCGameMode.h"
#include "XGearCCTuning.h"
#include "XGearCCVfx.h"

static int32 GXGearCCPreloadEarly = 1;
static FAutoConsoleVariableRef CVarXGearCCPreloadEarly(TEXT("xgear.CCPreloadEarly"), GXGearCCPreloadEarly, TEXT("CC LOAD1: 効果の先読みを、世界を読み込んだ直後（画が出る前）に済ませる（既定 1）。0 = 前（試合の見えの役の最初の Tick = 画が出た直後に止まる）。次に世界を読み込む時から効く"));

namespace
{
	void XGearCCPreloadEarlyRun(UWorld* W)
	{
		if (!W || !W->IsGameWorld()) { return; }
		static int32 CmdV = -2;
		if (CmdV == -2) { CmdV = -1; int32 V = 0; if (FParse::Value(FCommandLine::Get(), TEXT("-XGearPreloadEarly="), V)) { CmdV = V; } }
		if ((CmdV >= 0 ? CmdV : GXGearCCPreloadEarly) == 0) { return; }
		const AWorldSettings* Ws = W->GetWorldSettings();
		if (!Ws || !Ws->DefaultGameMode || !Ws->DefaultGameMode->IsChildOf(AXGearCCGameMode::StaticClass())) { return; }   // CORE CONQUEST のマップだけ
		if (!XGearCCVfx::On(W)) { return; }                                                                                 // 描かない機械・効果を出さない設定
		const double T0 = FPlatformTime::Seconds();
		XGearCCFrameRec::Mark(TEXT("preload_early_begin"), false);
		const int32 N1 = XGearCCVfx::Preload(W);
		const int32 N3 = ((XGearCCCfg::FxP1() & 16) != 0) ? XGearCCVfx::PreloadP3(W) : 0;
		XGearCCFx2::Preload(W);
		// 見えの役が最初の Tick で自分の欄へ読む小さな物（XGearCCCombatView.cpp の LoadWreckAssets・LoadP3Assets・XGearCCCombatView2.cpp の TickFx2 と同じ道）。
		//   ここでは覚えるだけ（役が読む時にメモリから返る）。世界ごとに取り直す
		static TArray<TStrongObjectPtr<UObject>> Keep;
		Keep.Reset();
		int32 Nx = 0;
		auto Ld = [&](const FString& P) { if (UObject* O = LoadObject<UObject>(nullptr, *P, nullptr, LOAD_NoWarn | LOAD_Quiet)) { Keep.Add(TStrongObjectPtr<UObject>(O)); ++Nx; } };
		static const TCHAR* Extra[] = {
			TEXT("/Game/XGear/VFX/SM_CC_VfxShard.SM_CC_VfxShard"), TEXT("/Game/XGear/VFX/M_CC_Vfx_ShardMesh_A.M_CC_Vfx_ShardMesh_A"), TEXT("/Game/XGear/VFX/M_CC_Vfx_ShardMesh_F.M_CC_Vfx_ShardMesh_F"),
			TEXT("/Game/XGear/VFX/SM_CC_VfxShard2.SM_CC_VfxShard2"), TEXT("/Game/XGear/VFX/M_CC_Vfx_ShardGlass_A.M_CC_Vfx_ShardGlass_A"), TEXT("/Game/XGear/VFX/M_CC_Vfx_ShardGlass_F.M_CC_Vfx_ShardGlass_F"),
			TEXT("/Game/XGear/VFX/M_CC_Vfx_Ghost_A.M_CC_Vfx_Ghost_A"), TEXT("/Game/XGear/VFX/M_CC_Vfx_Ghost_F.M_CC_Vfx_Ghost_F"), TEXT("/Game/XGear/VFX/M_CC_VfxWhite.M_CC_VfxWhite"),
			TEXT("/Game/XGear/VFX2/M_X1_HullGlow.M_X1_HullGlow"), TEXT("/Game/XGear/VFX2/SM_X1_Shard.SM_X1_Shard"), TEXT("/Game/XGear/VFX2/M_X1_Shard_A.M_X1_Shard_A"), TEXT("/Game/XGear/VFX2/M_X1_Shard_F.M_X1_Shard_F"),
			TEXT("/Game/XGear/Materials/M_XG_CCViewEmissive.M_XG_CCViewEmissive") };
		for (const TCHAR* P : Extra) { Ld(P); }
		for (int32 r = 0; r < XGearCC::RoleCount(); ++r) { for (int32 k = 0; k < 7; ++k) { const FString N = FString::Printf(TEXT("SM_CC_Part_%s_%d"), XGearCC::Roles[r].Key, k); Ld(FString::Printf(TEXT("/Game/XGear/VFX/%s.%s"), *N, *N)); } }
		XGearCCFrameRec::Mark(TEXT("preload_early_end"), false);
		UE_LOG(LogTemp, Warning, TEXT("[CC-PRELOAD] 効果の先読みを画が出る前に済ませた（%s）: 前の効果 %d 個・素材つきの版 %d 個・役の小さな物 %d 個・%.0f ms（xgear.CCPreloadEarly 1・0 = 前 = 最初の Tick）"),
		       W->GetNetMode() == NM_Client ? TEXT("クライアント") : TEXT("1 人 / 親"), N1, N3, Nx, (FPlatformTime::Seconds() - T0) * 1000.0);
	}

	// 🔴 ObjectSystemReady = 起動のマップを読む前（EndOfEngineInit だと起動のマップの分を取りこぼす）。モジュールが後から読まれた時はその場で走る
	FDelayedAutoRegisterHelper GXGearCCPreloadInit(EDelayedRegisterRunPhase::ObjectSystemReady, []() { FCoreUObjectDelegates::PostLoadMapWithWorld.AddStatic(&XGearCCPreloadEarlyRun); });
}
