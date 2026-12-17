// 🔴 LOAD1（Ric 2026-12-17・docs/78 §5z-48）: フレームの時間の計器。**製品の版（shipping）でも動く**（製品の版は UE_LOG が出ない = ファイルへ書く）。
//   起動の引数 -XGearFrameRec=<ファイル> を付けた時だけ働く（付けない = エンジンの始まりに 1 回 引数を見るだけ・何も足さない）。
//   書く行（CSV・壁の時計 = FPlatformTime::Seconds の起動からの秒）:
//     F,<番号>,<秒>,<前のフレームの長さ ms>,<残りの PSO の先作りの数>   フレームの始まり（FCoreDelegates::OnBeginFrame）
//     L,<秒>,<パッケージ>            同期の読み込みが始まる（FCoreDelegates::OnSyncLoadPackage = ゲームスレッド）
//     A,<秒>                         非同期の読み込みを待って流し切る（FCoreDelegates::OnAsyncLoadingFlush）
//     G,<秒>,pre|post                ゴミ集めの前と後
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
		GRec.Lines.Add(FString::Printf(TEXT("F,%llu,%.4f,%.2f,%d"), GRec.Frame, N - GRec.T0, Dt, FShaderPipelineCache::NumPrecompilesRemaining()));
		++GRec.Frame;
		RecFlush(false);
	}

	FDelayedAutoRegisterHelper GXGearCCFrameRecInit(EDelayedRegisterRunPhase::EndOfEngineInit, []()
	{
		FString P;
		if (!FParse::Value(FCommandLine::Get(), TEXT("-XGearFrameRec="), P) || P.IsEmpty()) { return; }
		GRec.bOn = true;
		GRec.Path = P;
		GRec.T0 = FPlatformTime::Seconds();
		GRec.LastFlush = GRec.T0;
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
		FCoreDelegates::OnEnginePreExit.AddLambda([]() { GRec.Lines.Add(FString::Printf(TEXT("M,%.4f,exit"), RecNow())); RecFlush(true); });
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
