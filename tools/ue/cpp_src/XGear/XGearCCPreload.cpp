// 🔴 LOAD1 直し 1（Ric 2026-12-17・docs/78 §5z-48・原因 = tools/look/beta/load1/REPORT_load1.md §1・2）:
//   試合の見えの役（AXGearCCCombatView）が最初の Tick でしていた効果の先読み（同期の読み込み 約 430 個）を、**世界を読み込んだ直後・画が出る前**に済ませる。
//   場所 = FCoreUObjectDelegates::PostLoadMapWithWorld（UEngine::LoadMap の終わり = 1 人・親・クライアントのどれでも、新しい世界の最初の描きより前）。
//   CORE CONQUEST の世界だけ（マップの既定の GameMode が AXGearCCGameMode の子 = マップに焼いてある値 = クライアントでも読める）・描かない機械（専用サーバー）は何もしない。
//   読む物は前と同じ関数（XGearCCVfx::Preload・PreloadP3・XGearCCFx2::Preload = 読んだ物は覚える = 見えの役が後で呼んでもすぐ返る）+ 見えの役が自分で読む小さな物（同じ道）。
//   役は生まない（生む順を変えない）。切る口 = xgear.CCPreloadEarly 0（前 = 最初の Tick で読む）・起動の引数 -XGearPreloadEarly=0（製品の版の測り用）。
#include "CoreMinimal.h"
#include "XGearCCProbe.h"   // 🔴 DIST1: 旗 XGEAR_WITH_PROBE
#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/IAssetRegistry.h"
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
#include "XGearCCPreload.h"
#include "XGearCCGameState.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Widgets/Colors/SColorBlock.h"

static int32 GXGearCCPreloadEarly = 1;
static FAutoConsoleVariableRef CVarXGearCCPreloadEarly(TEXT("xgear.CCPreloadEarly"), GXGearCCPreloadEarly, TEXT("CC LOAD1: 効果の先読みを、世界を読み込んだ直後（画が出る前）に済ませる（既定 1）。0 = 前（試合の見えの役の最初の Tick = 画が出た直後に止まる）。次に世界を読み込む時から効く"));

static int32 GXGearCCEntryCover = 1;
static FAutoConsoleVariableRef CVarXGearCCEntryCover(TEXT("xgear.CCEntryCover"), GXGearCCEntryCover, TEXT("CC LOAD1: 世界を読み込んだ直後の暗い画面を、準備のフレームが落ち着くまで保つ（既定 1）。0 = 前（読み込みが終わった最初のフレームから画が出る = 直後に長いフレームが見える）"));
static float GXGearCCEntryCoverFade = 0.2f;
static FAutoConsoleVariableRef CVarXGearCCEntryCoverFade(TEXT("xgear.CCEntryCoverFade"), GXGearCCEntryCoverFade, TEXT("CC LOAD1: 暗い画面が明ける秒（既定 0.2・0 = すぐ）"));
static float GXGearCCEntryCoverMax = 4.f;
static FAutoConsoleVariableRef CVarXGearCCEntryCoverMax(TEXT("xgear.CCEntryCoverMax"), GXGearCCEntryCoverMax, TEXT("CC LOAD1: 暗い画面を保つ上限の秒（既定 4 = 準備が落ち着かなくても明ける）"));

namespace
{
	// ════ 直し 4: 入りの暗い画面 ════
	struct FXGearCCEntryCoverSt
	{
		TSharedPtr<SWidget> Widget;
		TWeakObjectPtr<UWorld> World;
		TWeakObjectPtr<UGameViewportClient> Vp;
		double T0 = 0., LastT = 0., FadeT0 = -1., Waited = 0.;   // Waited = 直し 5: 準備を待った時間（長いフレームは 0.1 秒までしか数えない）
		bool bTicked = false;
		int32 Good = 0, HudDraws = 0;
		float Alpha = 1.f;
		FTSTicker::FDelegateHandle Tick;
	};
	FXGearCCEntryCoverSt GCover;

	void XGearCCEntryCoverOff()
	{
		if (GCover.Widget.IsValid() && GCover.Vp.IsValid()) { GCover.Vp->RemoveViewportWidgetContent(GCover.Widget.ToSharedRef()); }
		GCover.Widget.Reset();
		if (GCover.Tick.IsValid()) { FTSTicker::GetCoreTicker().RemoveTicker(GCover.Tick); GCover.Tick.Reset(); }
	}

	bool XGearCCEntryCoverTick(float)
	{
		const double N = FPlatformTime::Seconds();
		const double Dt = GCover.bTicked ? N - GCover.LastT : 1.0;   // 最初の Tick = 板を置いたフレーム（読み込み・先読み）の後 = 長いフレームとして扱う
		GCover.bTicked = true;
		GCover.LastT = N;
		GCover.Waited += FMath::Min(Dt, 0.1);
		UWorld* W = GCover.World.Get();
		if (!W || !GCover.Widget.IsValid()) { XGearCCEntryCoverOff(); return false; }
		if (GCover.FadeT0 < 0.)
		{
			const bool bReady = AXGearCCGameState::Get(W) != nullptr && GCover.HudDraws >= 2;
			GCover.Good = (bReady && Dt < 0.060) ? GCover.Good + 1 : 0;
			const bool bTimeout = GCover.Waited > double(FMath::Max(0.2f, GXGearCCEntryCoverMax));
			if (GCover.Good >= 3 || bTimeout)
			{
				GCover.FadeT0 = N;
				XGearCCFrameRec::Mark(TEXT("cover_off"), false);
				UE_LOG(LogTemp, Warning, TEXT("[CC-ENTRY] 入りの暗い画面を明ける: 保った %.2f 秒（%s）・HUD の描き %d 回"), N - GCover.T0, bTimeout ? TEXT("🔴 上限で明けた") : TEXT("準備のフレームが落ち着いた"), GCover.HudDraws);
			}
			return true;
		}
		const float Fd = FMath::Max(0.f, GXGearCCEntryCoverFade);
		const float U = Fd > 0.001f ? FMath::Clamp(float(N - GCover.FadeT0) / Fd, 0.f, 1.f) : 1.f;
		GCover.Alpha = (1.f - U) * (1.f - U);   // 画が現れる = 減速で明ける
		if (U >= 1.f) { XGearCCEntryCoverOff(); return false; }
		return true;
	}

	void XGearCCEntryCoverOn(UWorld* W)
	{
		XGearCCEntryCoverOff();
		static int32 CmdV = -2;
#if XGEAR_WITH_PROBE   // 🔴 DIST1 [配る版で外した起動の引数] -XGearEntryCover=（測る版の A/B 用 = 配る版は口の既定だけ）
		if (CmdV == -2) { CmdV = -1; int32 V = 0; if (FParse::Value(FCommandLine::Get(), TEXT("-XGearEntryCover="), V)) { CmdV = V; } }
#endif
		if ((CmdV >= 0 ? CmdV : GXGearCCEntryCover) == 0) { return; }
		if (!W || !W->IsGameWorld() || W->GetNetMode() == NM_DedicatedServer || !GEngine || !GEngine->GameViewport || !FApp::CanEverRender()) { return; }
		const AWorldSettings* Ws = W->GetWorldSettings();
		if (!Ws || !Ws->DefaultGameMode || !Ws->DefaultGameMode->IsChildOf(AXGearCCGameMode::StaticClass())) { return; }
		GCover = FXGearCCEntryCoverSt();
		GCover.World = W;
		GCover.Vp = GEngine->GameViewport;
		GCover.T0 = GCover.LastT = FPlatformTime::Seconds();
		GCover.Widget = SNew(SColorBlock).Color_Lambda([]() { return FLinearColor(0.f, 0.f, 0.f, GCover.Alpha); }).Visibility(EVisibility::HitTestInvisible);
		GEngine->GameViewport->AddViewportWidgetContent(GCover.Widget.ToSharedRef(), 32000);
		GCover.Tick = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&XGearCCEntryCoverTick));
		XGearCCFrameRec::Mark(TEXT("cover_on"), false);
	}

	void XGearCCPreloadEarlyRun(UWorld* W)
	{
		XGearCCEntryCoverOn(W);   // 🔴 直し 4: 先に暗い画面（先読みと同じフレームの中 = 間に画は出ない）
		if (!W || !W->IsGameWorld()) { return; }
		static int32 CmdV = -2;
#if XGEAR_WITH_PROBE   // 🔴 DIST1 [配る版で外した起動の引数] -XGearPreloadEarly=（測る版の A/B 用 = 配る版は口の既定だけ）
		if (CmdV == -2) { CmdV = -1; int32 V = 0; if (FParse::Value(FCommandLine::Get(), TEXT("-XGearPreloadEarly="), V)) { CmdV = V; } }
#endif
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
			TEXT("/Game/XGear/Materials/M_XG_CCViewEmissive.M_XG_CCViewEmissive"),
			// 🔴 直し 3: 盤面の見えの役と機体が最初に読む材（製品の版の画の直後のフレームに在った 4 つ + 空の材の置き場）
			TEXT("/Game/XGear/VFX2/M_X1_Outline.M_X1_Outline"), TEXT("/Game/XGear/CC/Materials/MPC_XGearCC.MPC_XGearCC"), TEXT("/Game/XGear/CC/KitMaterials/M_CCK_MARK.M_CCK_MARK"),
			TEXT("/Game/XGear/CC/Sky/M_CC_NeonRing.M_CC_NeonRing"), TEXT("/Game/XGear/CC/Sky/M_CC_SkyCloud.M_CC_SkyCloud"), TEXT("/Game/XGear/CC/Sky/MPC_XGearCCSky.MPC_XGearCCSky"),
			TEXT("/Game/XGear/CC/Sky/M_CC_Lightning.M_CC_Lightning"), TEXT("/Game/XGear/CC/Sky/MPC_XGearCCDark.MPC_XGearCCDark") };
		for (const TCHAR* P : Extra) { Ld(P); }
		for (int32 r = 0; r < XGearCC::RoleCount(); ++r) { for (int32 k = 0; k < 7; ++k) { const FString N = FString::Printf(TEXT("SM_CC_Part_%s_%d"), XGearCC::Roles[r].Key, k); Ld(FString::Printf(TEXT("/Game/XGear/VFX/%s.%s"), *N, *N)); } }
		// 🔴 直し 2: スキルと場の見えのメッシュと材（SM_X2_*・M_X2_*）= 役が最初の Tick で読む残り（31 個・開発の版で 348 ms）。資産の台帳から頭の字で拾う
		int32 Nx2 = 0;
		if (IAssetRegistry* AR = IAssetRegistry::Get())
		{
#if WITH_EDITOR
			AR->ScanPathsSynchronous({ FString(TEXT("/Game/XGear/VFX2")) });   // 開発の版は台帳の読みが裏で進む = この置き場だけ先に読ませる（焼いた版は台帳が最初から在る）
#endif
			TArray<FAssetData> As;
			AR->GetAssetsByPath(FName(TEXT("/Game/XGear/VFX2")), As, false);
			for (const FAssetData& A : As)
			{
				const FString N = A.AssetName.ToString();
				if (N.StartsWith(TEXT("SM_X2_")) || N.StartsWith(TEXT("M_X2_"))) { const int32 B = Nx; Ld(A.GetObjectPathString()); Nx2 += Nx - B; }
			}
		}
		XGearCCFrameRec::Mark(TEXT("preload_early_end"), false);
		UE_LOG(LogTemp, Warning, TEXT("[CC-PRELOAD] 効果の先読みを画が出る前に済ませた（%s）: 前の効果 %d 個・素材つきの版 %d 個・役の小さな物 %d 個（うちスキルと場の見え %d 個）・%.0f ms（xgear.CCPreloadEarly 1・0 = 前 = 最初の Tick）"),
		       W->GetNetMode() == NM_Client ? TEXT("クライアント") : TEXT("1 人 / 親"), N1, N3, Nx, Nx2, (FPlatformTime::Seconds() - T0) * 1000.0);
	}

	// 🔴 ObjectSystemReady = 起動のマップを読む前（EndOfEngineInit だと起動のマップの分を取りこぼす）。モジュールが後から読まれた時はその場で走る
	FDelayedAutoRegisterHelper GXGearCCPreloadInit(EDelayedRegisterRunPhase::ObjectSystemReady, []() { FCoreUObjectDelegates::PostLoadMapWithWorld.AddStatic(&XGearCCPreloadEarlyRun); });
}

void XGearCCEntry::NoteHudDraw() { if (GCover.Widget.IsValid()) { ++GCover.HudDraws; } }
