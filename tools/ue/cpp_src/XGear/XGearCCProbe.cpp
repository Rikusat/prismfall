// XGearCCProbe — 🔴 PKG1（Ric 2026-12-18・docs/78 §5z-51・報告 tools/look/beta/pkg1/REPORT_pkg1.md）: 製品の版（shipping）でも動く計器。
//   起動の引数 -XGearProbe=<置き場> の時だけ働く（無ければ何も登録しない = 配る版の振る舞いは変わらない）。
//   1 事実の記録 <置き場>/probe.txt（2 秒ごとと終わりに全部を書き直す）:
//       F|<鍵>|<値>          1 行の事実（盤面の配置のファイル・機体の表・ステージの登録簿・書体・機体ごとのメッシュと材・入口）
//       H|<種類>|<数>        読めた数（package = 同期の読み込みの後にパッケージが在った）
//       M|<種類>|<名前>      読めなかった物（package = 同期の読み込みを頼んだのに、フレームの終わりにパッケージが無い）
//       X|<命令>|<結果>      -XGearExec の命令ごとの結果（置いた値・実行した・無い）
//     🔴 製品の版は UE_LOG を持たない（NO_LOGGING）= これが「何が読めなかったか」の唯一の証人。開発の版でも同じ引数で動く = 2 つの probe.txt を比べる。
//     🔴 M|package は「在れば使う」の試し（元にも無い名前）も数える = 開発の版にも出る。ゲートは「製品の版だけに出る名前」を数える（tools/net/xgear_pkg_probe.py）。
//   2 命令の口 -XGearExec="a 1,b 2"（開発の版の -ExecCmds と同じ形 = カンマ区切り。製品の版は -ExecCmds を持たない）: 最初のフレームの終わりに 1 回。
//       口（cvar）= 名前で探して値を置く（Cheat の印の口も置ける = 計器の時だけ）/ 命令（FAutoConsoleCommand）= 実行 / どちらでもない = エンジンへ渡す。
//       = 開発の版の撮るリグ（撮る口 17・見本の場面）と、試合を直に始める口（xgear.Shell 0, xgear.CCMatch 1）を製品の版で使う道。
//   3 見本の口 XGearCCCfg::HudMock() = 製品の版では計器の時だけ通す（XGearCCCfg.cpp）。
//   🔴 網: 手元だけ（サーバー向けの口ではない・複製しない・試合の計算に触らない）。-XGearExec は開発の版の -ExecCmds と同じ物を置けるだけ。
//   🔴 配る時: この口は計器 = 配る版から外すかは Ric の判断（LOAD1 の -XGearJoin= と同じ扱い・台帳 C-391）。
#include "XGearCCProbe.h"
#include "HAL/IConsoleManager.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/FileHelper.h"
#include "Misc/OutputDeviceNull.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"
#include "Engine/Engine.h"
#include "Engine/World.h"

namespace
{
	struct FXGearCCProbeSt
	{
		bool bOn = false;
		bool bDirty = false;
		bool bExecDone = false;
		FString Dir, Exec;
		double T0 = 0., LastFlush = 0.;
		uint64 Frame = 0;
		TArray<TPair<FString, FString>> Facts;
		TMap<FString, int32> Hits;
		TMap<FString, TArray<FString>> Misses;
		TArray<FString> ExecRows;
		TArray<FString> Pending;   // このフレームに同期で頼まれたパッケージ
	};
	FXGearCCProbeSt GPr;

	void ProbeFlush(bool bForce)
	{
		const double N = FPlatformTime::Seconds();
		if (!bForce && (!GPr.bDirty || N - GPr.LastFlush < 2.0)) { return; }
		GPr.LastFlush = N;
		GPr.bDirty = false;
		TArray<FString> L;
		L.Add(FString::Printf(TEXT("P|xgear_probe|1|%s|t=%.1f|frame=%llu"),
#if UE_BUILD_SHIPPING
			TEXT("shipping"),
#elif WITH_EDITOR
			TEXT("editor"),
#else
			TEXT("development"),
#endif
			N - GPr.T0, GPr.Frame));
		for (const FString& R : GPr.ExecRows) { L.Add(R); }
		for (const TPair<FString, FString>& F : GPr.Facts) { L.Add(FString::Printf(TEXT("F|%s|%s"), *F.Key, *F.Value)); }
		for (const TPair<FString, int32>& H : GPr.Hits) { L.Add(FString::Printf(TEXT("H|%s|%d"), *H.Key, H.Value)); }
		for (const TPair<FString, TArray<FString>>& M : GPr.Misses) { for (const FString& W : M.Value) { L.Add(FString::Printf(TEXT("M|%s|%s"), *M.Key, *W)); } }
		FFileHelper::SaveStringArrayToFile(L, *(GPr.Dir / TEXT("probe.txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	void ProbeExec(UWorld* W)
	{
		TArray<FString> Cmds;
		GPr.Exec.ParseIntoArray(Cmds, TEXT(","), true);
		for (FString C : Cmds)
		{
			C = C.TrimStartAndEnd();
			if (C.IsEmpty()) { continue; }
			FString Name, Args;
			if (!C.Split(TEXT(" "), &Name, &Args)) { Name = C; Args.Reset(); }
			Args = Args.TrimStartAndEnd();
			FString Res;
			IConsoleObject* Obj = IConsoleManager::Get().FindConsoleObject(*Name);
			if (IConsoleVariable* V = Obj ? Obj->AsVariable() : nullptr)
			{
				if (Args.IsEmpty()) { Res = FString::Printf(TEXT("口・値なし = 読んだだけ = %s"), *V->GetString()); }
				else
				{
					V->Set(*Args, ECVF_SetByConsole);
					Res = FString::Printf(TEXT("口・置いた → %s%s"), *V->GetString(), V->TestFlags(ECVF_Cheat) ? TEXT("（Cheat の印）") : TEXT(""));
				}
			}
			else if (IConsoleCommand* K = Obj ? Obj->AsCommand() : nullptr)
			{
				TArray<FString> A;
				Args.ParseIntoArrayWS(A);
				FOutputDeviceNull Null;
				K->Execute(A, W, Null);
				Res = TEXT("命令・実行した");
			}
			else
			{
				FOutputDeviceNull Null;
				const bool bOk = GEngine && GEngine->Exec(W, *C, Null);
				Res = bOk ? TEXT("エンジンへ渡した・受けた") : TEXT("🔴 無い（口でも命令でもない・エンジンも受けない）");
			}
			GPr.ExecRows.Add(FString::Printf(TEXT("X|%s|%s"), *C, *Res));
		}
		GPr.bDirty = true;
	}

	void ProbeEndFrame()
	{
		++GPr.Frame;
		// 同期で頼まれたパッケージ = フレームの終わりに在るか（無い = 梱包に無いか、元にも無い名前）
		if (GPr.Pending.Num() > 0)
		{
			for (const FString& Pk : GPr.Pending)
			{
				if (FindPackage(nullptr, *Pk)) { XGearCCProbe::Hit(TEXT("package")); }
				else { XGearCCProbe::Miss(TEXT("package"), Pk); }
			}
			GPr.Pending.Reset();
		}
		if (!GPr.bExecDone && GEngine)
		{
			// 🔴 開発の版の -ExecCmds と同じ時（最初のフレームの後・ゲームモードの最初の Tick の前）に 1 回
			for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
			{
				if (Ctx.WorldType == EWorldType::Game && Ctx.World())
				{
					GPr.bExecDone = true;
					if (!GPr.Exec.IsEmpty()) { ProbeExec(Ctx.World()); }
					break;
				}
			}
		}
		ProbeFlush(false);
	}

	FDelayedAutoRegisterHelper GXGearCCProbeInit(EDelayedRegisterRunPhase::ObjectSystemReady, []()
	{
		FString P;
		if (!FParse::Value(FCommandLine::Get(), TEXT("-XGearProbe="), P) || P.IsEmpty()) { return; }
		GPr.bOn = true;
		GPr.Dir = P;
		GPr.T0 = GStartTime;
		GPr.LastFlush = FPlatformTime::Seconds();
		IFileManager::Get().MakeDirectory(*GPr.Dir, true);
		FParse::Value(FCommandLine::Get(), TEXT("-XGearExec="), GPr.Exec, /*bShouldStopOnSeparator=*/false);
		GPr.Facts.Add(TPair<FString, FString>(TEXT("exec"), GPr.Exec.IsEmpty() ? FString(TEXT("（無し）")) : GPr.Exec));
		GPr.bDirty = true;
		FCoreDelegates::OnSyncLoadPackage.AddLambda([](const FString& Pk) { if (Pk.StartsWith(TEXT("/Game/"))) { GPr.Pending.AddUnique(Pk); } });
		FCoreDelegates::OnEndFrame.AddStatic(&ProbeEndFrame);
		FCoreDelegates::OnEnginePreExit.AddLambda([]() { ProbeFlush(true); });
	});
}

bool XGearCCProbe::On() { return GPr.bOn; }

void XGearCCProbe::Fact(const TCHAR* Key, const FString& Val)
{
	if (!GPr.bOn) { return; }
	for (TPair<FString, FString>& F : GPr.Facts) { if (F.Key == Key) { if (F.Value != Val) { F.Value = Val; GPr.bDirty = true; } return; } }
	GPr.Facts.Add(TPair<FString, FString>(Key, Val));
	GPr.bDirty = true;
}

void XGearCCProbe::Miss(const TCHAR* Kind, const FString& What)
{
	if (!GPr.bOn) { return; }
	TArray<FString>& A = GPr.Misses.FindOrAdd(Kind);
	if (A.Num() < 400 && !A.Contains(What)) { A.Add(What); GPr.bDirty = true; }
}

void XGearCCProbe::Hit(const TCHAR* Kind)
{
	if (!GPr.bOn) { return; }
	++GPr.Hits.FindOrAdd(Kind);
	GPr.bDirty = true;
}
