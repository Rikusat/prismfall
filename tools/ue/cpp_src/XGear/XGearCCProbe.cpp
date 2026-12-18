// XGearCCProbe — 🔴 PKG1（Ric 2026-12-18・docs/78 §5z-51・§5z-52・報告 tools/look/beta/pkg1/REPORT_pkg1.md）: 製品の版（shipping）でも動く計器。
//   起動の引数 -XGearProbe=<置き場> の時だけ働く（無ければ何も登録しない）。🔴 ビルドの旗 XGEAR_WITH_PROBE = 0（製品の版の既定 = 配る版）ではこのファイルは空 = 計器は入らない。
//   1 事実の記録 <置き場>/probe.txt（2 秒ごとと終わりに全部を書き直す）:
//       P|…                  頭（版・秒・フレーム）
//       A|<名前>|<所>|<何>   許可表（この exe が -XGearExec と撮る口 17 の項目で置ける名前の全部。所 = exec / shot / 両方）
//       X|<命令>|<結果>      -XGearExec の命令ごとの結果（置いた値・🔴 退けた）
//       S|<口>|<結果>        撮る口 17 の項目で退けた口（製品の版だけ確かめる）
//       F|<鍵>|<値>          1 行の事実（盤面の配置のファイル・機体の表・ステージの登録簿・書体・機体ごとのメッシュと材・入口・揺れの時計）
//       H|<種類>|<数>        読めた数（package = 同期の読み込みの後にパッケージが在った）
//       M|<種類>|<名前>      読めなかった物（package = 同期の読み込みを頼んだのに、フレームの終わりにパッケージが無い）
//     + <置き場>/packages.txt = 読んだ /Game のパッケージの累計の一覧（5 秒ごとに数え、増えた時に書き直す）
//     🔴 製品の版は UE_LOG を持たない（NO_LOGGING）= これが「何が読めなかったか」の唯一の証人。開発の版でも同じ引数で動く = 2 つの probe.txt を比べる。
//     🔴 M|package は「在れば使う」の試し（元にも無い名前）も数える = 開発の版にも出る。ゲートは「製品の版だけに出る名前」を数える（tools/net/xgear_pkg_probe.py）。
//   2 命令の口 -XGearExec="a 1,b 2"（開発の版の -ExecCmds と同じ形 = カンマ区切り。製品の版は -ExecCmds を持たない）: 最初のフレームの終わりに 1 回。
//       🔴 網の監査 破-1（tools/look/cc_final/net_audit_pkg1.md）の直し = **許可表（GAllow）の名前だけ**を置く。表の外は置かずに「退けた」と書く。
//         エンジンへ丸ごと渡す道（GEngine->Exec）と、口でない命令（FAutoConsoleCommand）を実行する道は外した = OS の命令・マップの読み替え・ほかの Cheat の印の口は届かない。
//         開発の版でも同じ表を通す（= 開発の版の空走りで「退けた 0 行」を見てから梱包する）。
//       置く時刻 = 最初のフレームの終わり（FCoreDelegates::OnEndFrame）。開発の版の -ExecCmds（同じフレームの TickDeferredCommands = LaunchEngineLoop.cpp）のすぐ後 = 同じフレーム。
//         🔴 どちらも最初の世界の Tick の後 = 世界の始め（BeginPlay・最初の Tick）に読む口には間に合わない（-ExecCmds と同じ制約）。
//   3 見本の口 XGearCCCfg::HudMock() = 製品の版では計器の時だけ通す（XGearCCCfg.cpp）。
//   🔴 網: 手元だけ（サーバー向けの口ではない・複製しない・試合の計算に触らない）。
//   🔴 配る時: 計器の入った exe（XGEAR_WITH_PROBE=1 の製品の版）は Ric の PC の外へ出さない（docs/78 §5z-52）。配る版 = 旗なしのビルド。
#include "XGearCCProbe.h"

#if XGEAR_WITH_PROBE

#include "HAL/IConsoleManager.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UObjectHash.h"
#include "Engine/Engine.h"
#include "Engine/World.h"

namespace
{
	// ════ 許可表（-XGearExec と、撮る口 17 の項目が置ける名前の全部）════
	//   Where: 1 = -XGearExec だけ / 2 = 撮る口 17 の項目だけ / 3 = 両方。What = 何をするか（REPORT_pkg1.md §9 の表と同じ文・probe.txt の A 行に出る）
	//   🔴 入れる前に宣言と読む側を読む（網の監査 判-3）。監査 破-1 が名指しした 17 個（Cheat の印の付いた見通しの門・規則・配る物の口 = xgear.CCVfxFoeLos・CC5tP・CCTeamStateAll など）は入れない。
	//      表に在る規則の口（CCMatch・CCMatchSec・CCPreSec・CCEndgameSec・CCBots・CCBotPlayer・CCRole・CCTeamColor・SmokeSec）は Cheat の印の無い口 = 前から ini でも置ける・読むのは権限の側（1 人の世界か親）だけ（監査 pkg1b 破 A-2）。
	//      表の Cheat の印の口は 8 個（Shell・CCShotPair・CCShotList・CCShotBobT・CCShotBannerAge・CCShotJitter と CCShotJitterDF〔HUD4k〕・CCHudMock）= 計器が新しく開ける口はこれだけ。
	struct FXGearCCProbeAllow { const TCHAR* Name; int32 Where; const TCHAR* What; };
	const FXGearCCProbeAllow GAllow[] = {
		// --- 起こす・終わる・入口 ---
		{ TEXT("xgear.Shell"), 1, TEXT("入口の役（タイトルと画面の導線）を使うか。0 = タイトルを飛ばして盤面へ直に入る（OS の命令ではない・ゲームの中の整数の口）") },
		{ TEXT("xgear.CCMatch"), 1, TEXT("1 = 試合の規則を動かす（時計・HP・復帰・制圧・得点・勝敗）。0 = 規則なし（既定）") },
		{ TEXT("xgear.CCPreSec"), 1, TEXT("出撃の秒読みの長さ（秒）") },
		{ TEXT("xgear.CCMatchSec"), 1, TEXT("試合の長さ（秒）") },
		{ TEXT("xgear.CCEndgameSec"), 1, TEXT("終盤の始まり（秒）") },
		{ TEXT("xgear.CCBots"), 1, TEXT("bot を入れるか（-1 = 導線の試合だけ / 0 = 入れない / 1 = 入れる）") },
		{ TEXT("xgear.CCBotPlayer"), 1, TEXT("1 = 手元の自機も bot が操縦する（無人の撮り）") },
		{ TEXT("xgear.CCRole"), 1, TEXT("役割（0〜4）。権限の側（1 人の世界か親）で、人が操る機体の全部の役割をこの番号にする・入ってきた人の希望の役にも使う") },
		{ TEXT("xgear.AutoPilot"), 1, TEXT("無人のラン用の自動操縦の旗（PRISMFALL の口・CC の機体は読まない）") },
		{ TEXT("xgear.SmokeSec"), 1, TEXT("起こして N 秒（実時間）でゲームを自分で終える") },
		{ TEXT("xgear.ShotSec"), 1, TEXT("起こして N 秒（実時間）の枚を自分で撮る（; 区切り）") },
		{ TEXT("xgear.CCIdleFwd"), 1, TEXT("0 = 入力なしで前へ進まない（撮る間 自機を止める）") },
		{ TEXT("DisableAllScreenMessages"), 1, TEXT("画面の左上のエンジンの字を消す（計器が旗 GAreScreenMessagesEnabled を直に下ろす = エンジンの命令の口は通さない）") },
		// --- 撮るリグ ---
		{ TEXT("xgear.CCShotEvent"), 1, TEXT("出来事の枚を撮るか") },
		{ TEXT("xgear.CCShotEvery"), 1, TEXT("試合の時間で N 秒ごとに HUD 込みの枚を撮る") },
		{ TEXT("xgear.CCShotPair"), 1, TEXT("撮る口の番号。製品の版は 0 と 17 だけ受ける（17 = 時間を止めた同じ瞬間に、項目ごとに見本の口を置いて撮って戻す）。撮る口が始まるのは 1 人の世界だけ") },
		{ TEXT("xgear.CCShotList"), 1, TEXT("撮る口 17 の項目の一覧（名前@口=値）。項目の口は、製品の版ではこの表（所 = shot）の名前だけ置く。開発の版は置いて、表の外を S の行に記録する") },
		{ TEXT("xgear.CCShotBannerAge"), 3, TEXT("撮る口 17 用: 試合開始の合図（印 + 広がる輪）の歳を N 秒へそろえる（見た目だけ）。🔴 値が 0 以上の間ずっと効く = 合図が消えず、合図が出ている間は中央上の知らせと終盤までの時計も出ない（撮りのランだけで置く・既定 −1）") },
		{ TEXT("xgear.CCH4ArcClose"), 3, TEXT("細い全円の 12 時の切れ目を閉じる重ね（画面の画素・既定 1.5 / 0 = 前）= 前と後を同じ瞬間で比べる用") },
		{ TEXT("xgear.CCH4DeadOld"), 3, TEXT("倒された時の前の板を、リスポーンの画面の下に描くか（0 = 既定 = 描かない / 1 = 前）= 前と後を同じ瞬間で比べる用") },
		{ TEXT("xgear.CCShotJitter"), 3, TEXT("撮る口 17: 撮るコマの TSR のずらしの番号をそろえる（撮る時だけ・手元の見えだけ。0 = 番号を記録するだけ / 1〜10 = その番号のコマが来るまで待ってから撮る）") },
		{ TEXT("xgear.CCShotJitterDF"), 3, TEXT("撮る口 17: 撮るコマの距離場の陰（DFAO）のずらしの番号（0〜3）をそろえる（撮る時だけ・手元の見えだけ）") },
		{ TEXT("xgear.CCShotBobT"), 1, TEXT("撮る口 17: 時間を止めた瞬間に、機体の浮きの上下の揺れの時計を N 秒へそろえる（見た目だけ・撮る時だけ）") },
		{ TEXT("xgear.CCFlowRig"), 1, TEXT("導線の台本（ロール選択とリザルトでキーを自分で押す = 無人でタイトルから試合・リザルトまで通す）") },
		{ TEXT("xgear.CCFlowRigBot"), 1, TEXT("導線の台本: bot の強さの画面でキーを押す") },
		{ TEXT("xgear.CCFlowRigSet"), 1, TEXT("導線の台本: タイトルから設定の画面へ寄る") },
		{ TEXT("xgear.CCFlowRigPrac"), 1, TEXT("導線の台本: タイトルから確認部屋へ寄る") },
		{ TEXT("xgear.CCH4RadialWarm"), 1, TEXT("ストアの長押しの輪の先読み（0 = 前の作り = 既定 / 1 = 絵を読むだけ / 2 = 読む + 見えない色で描く）= 測る用") },
		{ TEXT("xgear.ProbeLoad"), 1, TEXT("計器の陽性対照: /Game/ のパッケージを 1 つ同期で読んでみる（読めた・読めなかったが H / M の行に出る）") },
		// --- 見えを固定する（撮る間）---
		{ TEXT("xgear.CCFxSet"), 1, TEXT("効果（VFX）の版。0 = 前の VFX の道の全部（場の粒・手触りなし）= 撮る間 世界を静かにする。権限の側の決着の間も読む") },
		{ TEXT("xgear.CCSkyT"), 1, TEXT("空の時刻を止める（秒・昼 90 / 夜 330）") },
		{ TEXT("xgear.CCTeamColor"), 3, TEXT("チームの色の決め方（1 = 自チーム青 / 2 = 赤）。権限の側（1 人の世界か親）が全員へ配る色を替える。離れたクライアントで置いても何も起きない") },
		// --- HUD の見本の場面（描くだけ = 固定の数と名前）---
		{ TEXT("xgear.CCHudMock"), 3, TEXT("HUD の見本の場面（1 試合の HUD / 2 R のストア / 3 リスポーン / 5 作戦会議）= 固定の数と名前で描く。5 は手元の作戦会議の状態（自分のロール 0）も書く") },
		{ TEXT("xgear.CCHudMockAllyHp"), 2, TEXT("見本の場面: 味方の行の HP の残り") },
		{ TEXT("xgear.CCHudMockAllyN"), 2, TEXT("見本の場面: 味方の数") },
		{ TEXT("xgear.CCH4MapMock"), 2, TEXT("見本の場面: M の地図を開いた事にする") },
		{ TEXT("xgear.CCH4KillMock"), 1, TEXT("見本の場面: 撃破の知らせ") },
		{ TEXT("xgear.CCH4KillAt"), 1, TEXT("見本の場面: 撃破の知らせの時刻を止める") },
		{ TEXT("xgear.CCH4KillNotice"), 2, TEXT("撃破の知らせを出すか（手元の HUD）") },
		{ TEXT("xgear.CCResp4MockRun"), 1, TEXT("見本の場面: リスポーンの秒読みを回す") },
		{ TEXT("xgear.CCResp4MockAt"), 3, TEXT("見本の場面: リスポーンの秒読みの時刻を止める") },
		{ TEXT("xgear.CCResp4BlinkAt"), 1, TEXT("見本の場面: リスポーンの点滅の位相を止める") },
	};

	const FXGearCCProbeAllow* AllowFind(const FString& Name, int32 WhereBit)
	{
		for (const FXGearCCProbeAllow& A : GAllow) { if ((A.Where & WhereBit) != 0 && Name.Equals(A.Name, ESearchCase::IgnoreCase)) { return &A; } }
		return nullptr;
	}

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
		TArray<FString> ShotRows;
		TArray<FString> Pending;   // このフレームに同期で頼まれたパッケージ
		int32 ExecOk = 0, ExecRej = 0;
		double LastPk = 0.;
		int32 LastPkN = -1;
		TSet<FString> PkSeen;   // 読んだ /Game のパッケージの累計（GC で消えた物も残す = 監査 pkg1b 気づき 2）
	};
	FXGearCCProbeSt GPr;

	void ProbeFlush(bool bForce)
	{
		const double N = FPlatformTime::Seconds();
		if (!bForce && (!GPr.bDirty || N - GPr.LastFlush < 2.0)) { return; }
		GPr.LastFlush = N;
		GPr.bDirty = false;
		TArray<FString> L;
		L.Add(FString::Printf(TEXT("P|xgear_probe|2|%s|t=%.1f|frame=%llu|exec_ok=%d|exec_rejected=%d|shot_rejected=%d"),
#if UE_BUILD_SHIPPING
			TEXT("shipping"),
#elif WITH_EDITOR
			TEXT("editor"),
#else
			TEXT("development"),
#endif
			N - GPr.T0, GPr.Frame, GPr.ExecOk, GPr.ExecRej, GPr.ShotRows.Num()));
		for (const FXGearCCProbeAllow& A : GAllow) { L.Add(FString::Printf(TEXT("A|%s|%s|%s"), A.Name, A.Where == 1 ? TEXT("exec") : (A.Where == 2 ? TEXT("shot") : TEXT("exec+shot")), A.What)); }
		for (const FString& R : GPr.ExecRows) { L.Add(R); }
		for (const FString& R : GPr.ShotRows) { L.Add(R); }
		for (const TPair<FString, FString>& F : GPr.Facts) { L.Add(FString::Printf(TEXT("F|%s|%s"), *F.Key, *F.Value)); }
		for (const TPair<FString, int32>& H : GPr.Hits) { L.Add(FString::Printf(TEXT("H|%s|%d"), *H.Key, H.Value)); }
		for (const TPair<FString, TArray<FString>>& M : GPr.Misses) { for (const FString& W : M.Value) { L.Add(FString::Printf(TEXT("M|%s|%s"), *M.Key, *W)); } }
		FFileHelper::SaveStringArrayToFile(L, *(GPr.Dir / TEXT("probe.txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	// 読んだパッケージの一覧 <置き場>/packages.txt（/Game の下・5 秒ごとに数が変わっていれば書き直す）
	//   = 「開発の版が実際に読んだ物が全部 梱包に在るか」（tools/net/xgear_pkg_check.py の C2）と「製品の版だけ読めていない物」（tools/net/xgear_pkg_probe.py の 5）の元。
	//   🔴 M|package の行（同期の読み込みの受け口）は、元から無いパッケージを LoadObject で頼んだ時に出ない事が在る（色の LUT の欠けを見落とした = REPORT_pkg1.md §12b）= こちらで比べる
	void ProbePackages(bool bForce)
	{
		const double N = FPlatformTime::Seconds();
		if (!bForce && N - GPr.LastPk < 5.0) { return; }
		GPr.LastPk = N;
		ForEachObjectOfClass(UPackage::StaticClass(), [](UObject* O) { const FString Nm = O->GetName(); if (Nm.StartsWith(TEXT("/Game/"))) { GPr.PkSeen.Add(Nm); } }, false);
		if (GPr.PkSeen.Num() == GPr.LastPkN) { return; }   // 累計は減らない = 数が同じ = 中身も同じ
		GPr.LastPkN = GPr.PkSeen.Num();
		TArray<FString> L = GPr.PkSeen.Array();
		L.Sort();
		FFileHelper::SaveStringArrayToFile(L, *(GPr.Dir / TEXT("packages.txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	void ProbeExec()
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
			bool bOk = false;
			if (!AllowFind(Name, 1))
			{
				Res = TEXT("🔴 退けた（許可表の外 = 置いていない）");
			}
			else if (Name.Equals(TEXT("DisableAllScreenMessages"), ESearchCase::IgnoreCase))
			{
				GAreScreenMessagesEnabled = false;   // エンジンの命令の口（GEngine->Exec）は通さない
				Res = TEXT("画面のエンジンの字を消した（旗を直に下ろした）");
				bOk = true;
			}
			else if (Name.Equals(TEXT("xgear.ProbeLoad"), ESearchCase::IgnoreCase))
			{
				// 陽性対照: パッケージを 1 つ同期で読んでみる（/Game/ の下だけ）。結果は下の行と、フレームの終わりの H / M の行（OnSyncLoadPackage の道）に出る
				if (!Args.StartsWith(TEXT("/Game/")) || Args.Contains(TEXT("..")) || Args.Contains(TEXT(" "))) { Res = TEXT("🔴 退けた（/Game/ の下の名前だけ）"); }
				else
				{
					UPackage* Pk = LoadPackage(nullptr, *Args, LOAD_NoWarn | LOAD_Quiet);
					Res = Pk ? TEXT("読めた") : TEXT("読めなかった（梱包に無いか、元にも無い名前）");
					bOk = true;
				}
			}
			else
			{
				IConsoleObject* Obj = IConsoleManager::Get().FindConsoleObject(*Name);
				IConsoleVariable* V = Obj ? Obj->AsVariable() : nullptr;
				if (!V) { Res = TEXT("🔴 表に在るが、この exe に口が無い（置いていない）"); }
				else if (Args.IsEmpty()) { Res = FString::Printf(TEXT("口・値なし = 読んだだけ = %s"), *V->GetString()); bOk = true; }
#if UE_BUILD_SHIPPING
				else if (Name.Equals(TEXT("xgear.CCShotPair"), ESearchCase::IgnoreCase) && FCString::Atoi(*Args) != 0 && FCString::Atoi(*Args) != 17) { Res = TEXT("🔴 退けた（製品の版の撮る口は 0 と 17 だけ = 置いていない）"); }
#endif
				else
				{
					V->Set(*Args, ECVF_SetByConsole);
					Res = FString::Printf(TEXT("口・置いた → %s%s"), *V->GetString(), V->TestFlags(ECVF_Cheat) ? TEXT("（Cheat の印）") : TEXT(""));
					bOk = true;
				}
			}
			if (bOk) { ++GPr.ExecOk; } else { ++GPr.ExecRej; }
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
			// 最初のフレームの終わりに 1 回（開発の版の -ExecCmds と同じフレーム・そのすぐ後 = 上の注釈）
			for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
			{
				if (Ctx.WorldType == EWorldType::Game && Ctx.World())
				{
					GPr.bExecDone = true;
					if (!GPr.Exec.IsEmpty()) { ProbeExec(); }
					break;
				}
			}
		}
		ProbeFlush(false);
		ProbePackages(false);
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
		FCoreDelegates::OnEnginePreExit.AddLambda([]() { ProbeFlush(true); ProbePackages(true); });
	});
}

bool XGearCCProbe::On() { return GPr.bOn; }

void XGearCCProbe::Fact(const TCHAR* Key, const FString& Val)
{
	if (!GPr.bOn) { return; }
	for (TPair<FString, FString>& F : GPr.Facts) { if (F.Key == Key) { if (F.Value != Val) { F.Value = Val; GPr.bDirty = true; } return; } }
	if (GPr.Facts.Num() >= 400) { return; }   // 計器が自分のフレームを伸ばさない（網の監査 気づき e）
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

bool XGearCCProbe::ShotCvarAllowed(const FString& Name)
{
	if (AllowFind(Name, 2)) { return true; }
	if (GPr.bOn)
	{
#if UE_BUILD_SHIPPING
		const FString Row = FString::Printf(TEXT("S|%s|🔴 退けた（撮る口 17 の項目・許可表の外 = 置いていない）"), *Name);
#else
		const FString Row = FString::Printf(TEXT("S|%s|🔴 表の外（撮る口の項目。製品の版では退ける = 置かない・開発の版は置いた）"), *Name);
#endif
		if (GPr.ShotRows.Num() < 100 && !GPr.ShotRows.Contains(Row)) { GPr.ShotRows.Add(Row); GPr.bDirty = true; }
	}
	return false;
}

#endif   // XGEAR_WITH_PROBE
