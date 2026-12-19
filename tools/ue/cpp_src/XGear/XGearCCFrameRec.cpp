// 🔴 LOAD1（Ric 2026-12-17・docs/78 §5z-48）: フレームの時間の計器。**製品の版（shipping）でも動く**（製品の版は UE_LOG が出ない = ファイルへ書く）。
//   起動の引数 -XGearFrameRec=<ファイル> を付けた時だけ働く（付けない = エンジンの始まりに 1 回 引数を見るだけ・何も足さない）。
//   書く行（CSV・壁の時計 = FPlatformTime::Seconds の起動からの秒）:
//     F,<番号>,<秒>,<前のフレームの長さ ms>,<残りの PSO の先作りの数>   フレームの始まり（FCoreDelegates::OnBeginFrame）
//     L,<秒>,<パッケージ>            同期の読み込みが始まる（FCoreDelegates::OnSyncLoadPackage = ゲームスレッド）
//     A,<秒>                         非同期の読み込みを待って流し切る（FCoreDelegates::OnAsyncLoadingFlush）
//     G,<秒>,pre|post                ゴミ集めの前と後
//   -XGearJoin=<行き先> [-XGearJoinAt=<秒>] = 計器の時だけ: 起動のマップが立った後、その秒にサーバーへ入る（製品の版の測り用）
//     M,<秒>,<名前>                  印（XGearCCFrameRec::Mark = 世界が始まった・HUD の最初の描き・自機を動かせる ほか）
//   読む道具 = tools/net/xgear_frame_rec.py。配る物・口・型は足さない（UCLASS / USTRUCT なし）。
#include "XGearCCFrameRec.h"
#include "CoreMinimal.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "HAL/PlatformTime.h"
#include "UObject/UObjectGlobals.h"
#include "ShaderPipelineCache.h"
#include "RenderCore.h"
#include "RenderTimer.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include <cstdio>    // DIST1 3a（計器）: C++ の終わりの処理で 1 行足す
#include <cstdlib>

namespace
{
	struct FXGearCCFrameRecSt
	{
		bool bOn = false;
		FString Path;
		double T0 = 0., LastBegin = 0., LastFlush = 0.;
		uint64 Frame = 0;
		TArray<FString> Lines;
		TSet<FName> Marked;
		FString JoinAddr;      // 🔴 直し 1 ②: 計器の時だけ働く「入る口」
		double JoinAt = 0.;
		bool bJoined = false;
	};
	FXGearCCFrameRecSt GRec;

	double RecNow() { return FPlatformTime::Seconds() - GRec.T0; }

	void RecFlush(bool bForce)
	{
		const double N = FPlatformTime::Seconds();
		if (!bForce && N - GRec.LastFlush < 2.0) { return; }
		GRec.LastFlush = N;
		// 🔴 全部を書き直す（追記でなく上書き）= 途中で止められても読める・行は ASCII だけ（パッケージの名前・印）
		FFileHelper::SaveStringArrayToFile(GRec.Lines, *GRec.Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	void RecBeginFrame()
	{
		const double N = FPlatformTime::Seconds();
		const double Dt = (GRec.Frame > 0) ? (N - GRec.LastBegin) * 1000.0 : 0.0;
		GRec.LastBegin = N;
		GRec.Lines.Add(FString::Printf(TEXT("F,%llu,%.4f,%.2f,%d,%.2f,%.2f,%.2f"), GRec.Frame, N - GRec.T0, Dt, FShaderPipelineCache::NumPrecompilesRemaining(),
			FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(GRHIThreadTime)));   // 🔴 計器 2: 前のフレームのスレッドごとの ms
		++GRec.Frame;
		if (!GRec.JoinAddr.IsEmpty() && !GRec.bJoined && GEngine && N - GRec.T0 >= GRec.JoinAt)
		{
			// 🔴 直し 1 ②（計器）: 製品の版は起動の引数の行き先を無視する = 起動のマップが立った後に、ここからサーバーへ入る
			for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
			{
				if (Ctx.WorldType == EWorldType::Game && Ctx.World())
				{
					GRec.bJoined = true;
					GRec.Lines.Add(FString::Printf(TEXT("M,%.4f,join_travel"), N - GRec.T0));
					GEngine->SetClientTravel(Ctx.World(), *GRec.JoinAddr, TRAVEL_Absolute);
					break;
				}
			}
		}
		RecFlush(false);
	}

	FDelayedAutoRegisterHelper GXGearCCFrameRecInit(EDelayedRegisterRunPhase::ObjectSystemReady, []()
	{
		FString P;
		if (!FParse::Value(FCommandLine::Get(), TEXT("-XGearFrameRec="), P) || P.IsEmpty()) { return; }
		GRec.bOn = true;
		GRec.Path = P;
		GRec.T0 = GStartTime;   // 🔴 直し 1 ②: プロセスの始まりからの秒（起動から自機を動かせるまでを同じ物差しで）
		GRec.LastFlush = FPlatformTime::Seconds();
		FParse::Value(FCommandLine::Get(), TEXT("-XGearJoin="), GRec.JoinAddr);
		FParse::Value(FCommandLine::Get(), TEXT("-XGearJoinAt="), GRec.JoinAt);
		GRec.Lines.Reserve(1 << 16);
		GRec.Lines.Add(FString::Printf(TEXT("H,xgear_frame_rec,1,%s"),
#if UE_BUILD_SHIPPING
			TEXT("shipping")
#elif UE_BUILD_TEST
			TEXT("test")
#elif WITH_EDITOR
			TEXT("editor")
#else
			TEXT("development")
#endif
			));
		FCoreDelegates::OnBeginFrame.AddStatic(&RecBeginFrame);
		FCoreDelegates::OnSyncLoadPackage.AddLambda([](const FString& Pk) { GRec.Lines.Add(FString::Printf(TEXT("L,%.4f,%s"), RecNow(), *Pk)); });
		FCoreDelegates::OnAsyncLoadingFlush.AddLambda([]() { GRec.Lines.Add(FString::Printf(TEXT("A,%.4f"), RecNow())); });
		FCoreUObjectDelegates::GetPreGarbageCollectDelegate().AddLambda([]() { GRec.Lines.Add(FString::Printf(TEXT("G,%.4f,pre"), RecNow())); });
		FCoreUObjectDelegates::GetPostGarbageCollect().AddLambda([]() { GRec.Lines.Add(FString::Printf(TEXT("G,%.4f,post"), RecNow())); });
		FCoreUObjectDelegates::PostLoadMapWithWorld.AddLambda([](UWorld* W) { GRec.Marked.Reset(); GRec.Lines.Add(FString::Printf(TEXT("M,%.4f,map_loaded"), RecNow())); });   // 🔴 直し 3: 世界ごとに印を取り直す
		FCoreDelegates::OnEnginePreExit.AddLambda([]() { GRec.Lines.Add(FString::Printf(TEXT("M,%.4f,exit"), RecNow())); RecFlush(true); });
		// 🔴 DIST1 3a（計器）: 窓を閉じた後にプロセスが残る件の名指し = 終わりの段ごとの印（エンジンの AppPreExit の 2 つの合図・C++ の終わりの処理の入り口）。
		//    壁の時計の行（W）= 外の台本の「閉じる合図」の時刻と並べる。どれも計器の引数がある時だけ（無い = 何も足さない）
		{
			const FDateTime Now = FDateTime::Now();
			GRec.Lines.Add(FString::Printf(TEXT("W,%.4f,%02d:%02d:%02d.%03d"), RecNow(), Now.GetHour(), Now.GetMinute(), Now.GetSecond(), Now.GetMillisecond()));
		}
		FCoreDelegates::OnPreExit.AddLambda([]() { GRec.Lines.Add(FString::Printf(TEXT("M,%.4f,app_preexit"), RecNow())); RecFlush(true); });
		FCoreDelegates::OnExit.AddLambda([]() { GRec.Lines.Add(FString::Printf(TEXT("M,%.4f,app_onexit"), RecNow())); RecFlush(true); });
		static wchar_t GRecPathW[1024] = {0};
		FCString::Strncpy(GRecPathW, *GRec.Path, UE_ARRAY_COUNT(GRecPathW));
		static double GRecT0Copy = 0.0;
		GRecT0Copy = GRec.T0;
		// C++ の終わりの処理（atexit = 静的な物の後始末の入り口・ここで登録した物は、ここより前に作られた静的な物の後始末より先に走る）。
		// 🔴 この時はもうエンジンの道具（ファイルの口）が片付いている恐れ = C の stdio で 1 行だけ足す
#if PLATFORM_WINDOWS
		atexit([]()
		{
			FILE* Fp = nullptr;
			if (_wfopen_s(&Fp, GRecPathW, L"ab") == 0 && Fp)
			{
				fprintf(Fp, "M,%.4f,crt_atexit\n", FPlatformTime::Seconds() - GRecT0Copy);
				fclose(Fp);
			}
		});
#endif
	});
}

bool XGearCCFrameRec::On() { return GRec.bOn; }

void XGearCCFrameRec::Mark(const TCHAR* Name, bool bOnce)
{
	if (!GRec.bOn) { return; }
	if (bOnce)
	{
		const FName Key(Name);
		if (GRec.Marked.Contains(Key)) { return; }
		GRec.Marked.Add(Key);
	}
	GRec.Lines.Add(FString::Printf(TEXT("M,%.4f,%s"), RecNow(), Name));
}

XGearCCFrameRec::FScope::FScope(const TCHAR* InName) : Name(InName), T0(GRec.bOn ? FPlatformTime::Seconds() : -1.0) {}
XGearCCFrameRec::FScope::~FScope()
{
	if (T0 < 0.0) { return; }
	const double Ms = (FPlatformTime::Seconds() - T0) * 1000.0;
	if (Ms >= 2.0) { GRec.Lines.Add(FString::Printf(TEXT("S,%.4f,%s,%.2f"), T0 - GRec.T0, Name, Ms)); }
}
