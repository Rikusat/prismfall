// XGearCCExit.cpp — 🔴 DIST1 3a（Ric 2026-12-19・docs/78 §5z-57・台帳 C-403）: 窓を閉じた後に製品の版のプロセスが残る件の直し。
//   名指し（DIST1 の計器 = 終わりの段の印 + 外からスレッドを 0.1 秒ごとに止めて読んだ積み重ね）:
//     閉じる合図 → エンジンの Exit（+1.0 秒）→ C++ の終わりの処理の入り口（+1.4 秒）→ 静的な物の後始末（+0.2 秒）→ OS の ExitProcess の
//     DLL の片付けの中で、NVIDIA のドライバー（nvwgf2umx.dll → NvMemMapStoragex.dll）がシェーダーのディスクの控え
//     （%LOCALAPPDATA%\NVIDIA\DXCache の 256 MB のメモリに写したファイル）を片付ける = 残る 8〜37 秒の全部。ゲームのコードは動いていない。
//   直し = 製品の版だけ: ゲームの片付け（エンジンの Exit・AppExit = ini の書き出しとログの片付け・静的な物の後始末）が済んだ所
//     （C++ の終わりの処理の最後 = この atexit は静的な初期化で登録する = 走るのは列の遅い方）で、プロセスをその場で終える（TerminateProcess）。
//     DLL の片付け（ドライバーの控えの片付け）を待たない。メモリに写したファイルの書き戻しは OS が受け持つ（プロセスが落ちた時と同じ扱い）。
//   戻す = 起動の引数 -XGearSlowExit（前の終わり方）。開発の版（エディタ）・テストの版では何もしない。重大な誤り（GIsCriticalError）・
//     終わりを頼まれていない終わり方では何もしない（前と同じ道）。型（UCLASS など）は足さない。
#include "CoreMinimal.h"
#include "CoreGlobals.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/Parse.h"
#include <cstdlib>

#if PLATFORM_WINDOWS && UE_BUILD_SHIPPING && !WITH_EDITOR
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include "Windows/HideWindowsPlatformTypes.h"

namespace XGearCCExit
{
	static bool GSlowExit = false;

	static void FastExitAtExit()
	{
		if (GSlowExit || GIsCriticalError || !IsEngineExitRequested()) { return; }
		TerminateProcess(GetCurrentProcess(), 0);
	}

	struct FRegister
	{
		FRegister() { atexit(&FastExitAtExit); }   // 静的な初期化の時に登録 = atexit の列の早い方 = 走るのは遅い方（ほかの後始末の後）
	};
	static FRegister GRegister;

	static FDelayedAutoRegisterHelper GReadParam(EDelayedRegisterRunPhase::StartOfEnginePreInit, []()
	{
		GSlowExit = FParse::Param(FCommandLine::Get(), TEXT("XGearSlowExit"));
	});
}
#endif
