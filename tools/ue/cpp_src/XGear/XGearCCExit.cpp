// XGearCCExit.cpp — 🔴 DIST1 3a（Ric 2026-12-19・docs/78 §5z-57・台帳 C-403）: 窓を閉じた後に製品の版のプロセスが残る件の直し。
//   名指し（DIST1 の計器 = 終わりの段の印 + 外からスレッドを 0.1 秒ごとに止めて読んだ積み重ね）:
//     閉じる合図 → エンジンの Exit（+1.0 秒）→ C++ の終わりの処理の入り口（+1.4 秒）→ 静的な物の後始末（+0.2 秒）→ OS の ExitProcess の
//     DLL の片付けの中で、NVIDIA のドライバー（nvwgf2umx.dll → NvMemMapStoragex.dll）がシェーダーのディスクの控え
//     （%LOCALAPPDATA%\NVIDIA\DXCache の 256 MB のメモリに写したファイル）を片付ける = 残る 8〜37 秒の全部。ゲームのコードは動いていない。
//   直し = 製品の版だけ: ゲームの片付け（エンジンの Exit = 世界と網のドライバーを閉じる・AppPreExit・AppExit = ini の書き出しとログの片付け）が済んだ所
//     （C の atexit・エンジンの初期化の後に登録）で、プロセスをその場で終える（TerminateProcess）。DLL の片付け（ドライバーの控えの片付け）を待たない。
//     メモリに写したファイルの書き戻しは OS が受け持つ（プロセスが落ちた時と同じ扱い）。
//     🔴 監査 net_audit_dist1 d の訂正: atexit は後から登録した物が先に走る = ここより前に作られた静的な物の後始末（グローバルのデストラクタ）は走らない
//        （前の終わり方で約 0.2 秒 = 計器の止めて読んだ印）。ゲームのコードの静的な物に、後始末で保存や送信をする物は無い（監査で確かめた・エンジンと外の DLL の物は読んでいない）。
//     終わりの番号は 0（前 = main の戻り値 = 頼まれた普通の終わりでは 0。重大な誤りの時はこの道を通らない = 前のまま）。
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

	// 🔴 DIST1 3a の 1 回目（静的な初期化の時に atexit を登録・StartOfEnginePreInit で引数を読む）は、製品の版の起動が早い段で止まった
	//    （スレッド 5 本・CPU 0・60 秒で自分で消えた・2 本とも）= 登録はエンジンの初期化の後（EndOfEngineInit）に 1 回だけ
	//    （計器の atexit = ObjectSystemReady より後に登録 = 列ではこちらが先に走る = 計器の crt_atexit の印は出ない）
	static FDelayedAutoRegisterHelper GRegister(EDelayedRegisterRunPhase::EndOfEngineInit, []()
	{
		GSlowExit = FParse::Param(FCommandLine::Get(), TEXT("XGearSlowExit"));
		atexit(&FastExitAtExit);
	});
}
#endif
