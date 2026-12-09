# -*- coding: utf-8 -*-
# tune5 段 2（docs/78 §5z-28・Ric 2026-12-10）:
#   ① コアの中の空気 A4-2 / A4-3 = コアに入るたびに交互（口 xgear.CCSfxAmbCoreAlt 1 = 既定 / 0 = 前 = 空に合わせる）・短く出ただけでは替えない（xgear.CCSfxAmbCoreAltGapSec 3）
#   ② 音の処理の重さ（tune4 の未測定）= 手元のゲームスレッドの音の全部を 1 フレームずつ測る（[CC-SOUND-COST]・csvprofile XGearSnd/GameMs）+ ドローンの向きの部品の数（XGearSnd/DroneFly・DroneBin）
#   ③ 敵のドームの膜の証人（入った時の [CC-ROLE-EV] 行・30 秒の行に「うち敵のドーム」）= xgear.CCDomeMuffle 1 は tune4 から既定（変えない）
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

T = tp.TAB

# ---------------- ① XGearCCSoundAmb.cpp ----------------
a = tp.load("XGearCCSoundAmb.cpp")
a = tp.ins_after(a, 'FAutoConsoleVariableRef CVarCoreOutGain(TEXT("xgear.CCSfxAmbCoreOutGain")', [
    '// 🔴 tune5（docs/78 §5z-28・Ric 2026-12-10「コアの中の空気 A4-2・A4-3 = コアに入るたびに交互」）',
    'int32 GCoreAlt = 1;',
    'FAutoConsoleVariableRef CVarCoreAlt(TEXT("xgear.CCSfxAmbCoreAlt"), GCoreAlt, TEXT("CC 環境音（docs/78 §5z-28）: コアの中の空気 A4-2・A4-3 の選び方。1 = コアに入るたびに交互（既定・世界の始めの 1 回目は A4-2）/ 0 = 前（空に合わせる = 朝・昼・夕焼け A4-2・夜 A4-3）"));',
    'float GCoreAltGapSec = 3.f;',
    'FAutoConsoleVariableRef CVarCoreAltGap(TEXT("xgear.CCSfxAmbCoreAltGapSec"), GCoreAltGapSec, TEXT("CC 環境音（docs/78 §5z-28）: 交互の時、コアの外にこの秒より長く居てから入った時だけ次の 1 本へ替える（既定 3 = 縁で出入りを繰り返しても空気が跳ばない・0 = 入るたびに替える）"));',
])
a = tp.ins_after(a, 'bool bInsideNow = false;', [
    'int32 GCoreSel = 0;          // 🔴 tune5: 交互の今の 1 本（0 = A4-2 / 1 = A4-3）',
    'float GCoreSelW = 0.f;       // A4-2 → A4-3 の重ね替えの重み（0〜1・コアの外で消え切っている時はすぐ合わせる）',
    'double GCoreOutT = -1.0;     // コアから出た時刻（壁の時計・-1 = この世界でまだ出ていない）',
    'int32 NEnterWorld = 0, NAltFlip = 0, NAltKeep = 0;   // この世界の入りの数（世界ごと）・替えた・短く出ただけで替えなかった（累計）',
])
a = tp.rep(a, 'GNight = 0.f; GCore = 0.f; bNightInit = false; bInsideNow = false;',
           'GNight = 0.f; GCore = 0.f; bNightInit = false; bInsideNow = false;' + tp.NL + T + 'GCoreSel = 0; GCoreSelW = 0.f; GCoreOutT = -1.0; NEnterWorld = 0;   // 🔴 tune5: 世界の始めの 1 回目は A4-2（世界ごとに数え直す）')
a = tp.rep(a, 'コアの中 昼 %.2f・夜 %.2f（夜の重み %.2f・コアの重み %.2f・コアの中 %d）｜ 場所の音',
           'コアの中 A4-2 %.2f・A4-3 %.2f（夜の重み %.2f・コアの重み %.2f・コアの中 %d・中の空気 %s・交互 %d〔替えた %d・替えなかった %d〕）｜ 場所の音')
a = tp.rep(a, 'GBedCur[0], GBedCur[1], GBedCur[2], GBedCur[3], GNight, GCore, bInsideNow ? 1 : 0, NPlay,',
           'GBedCur[0], GBedCur[1], GBedCur[2], GBedCur[3], GNight, GCore, bInsideNow ? 1 : 0, (GCoreAlt != 0) ? (GCoreSel == 0 ? TEXT("A4-2") : TEXT("A4-3")) : TEXT("空に合わせる"), GCoreAlt, NAltFlip, NAltKeep, NPlay,')
a = tp.rep(a, '	if (bInside != bInsideNow) { bInsideNow = bInside; if (bInside) { ++NEnterCore; } else { ++NExitCore; } LogState(bInside ? TEXT("コアに入った") : TEXT("コアから出た")); }', tp.NL.join([
    '	if (bInside != bInsideNow)',
    '	{',
    '		bInsideNow = bInside;',
    '		if (bInside)',
    '		{',
    '			++NEnterCore; ++NEnterWorld;',
    '			// 🔴 tune5（docs/78 §5z-28）: 交互 = 入るたびに次の 1 本へ。世界の始めの 1 回目 = A4-2・外に居たのが xgear.CCSfxAmbCoreAltGapSec 秒より短い = 同じ 1 本のまま（縁の出入りで跳ばない）',
    '			const double OutSec = (GCoreOutT >= 0.0) ? Now - GCoreOutT : -1.0;',
    '			const TCHAR* How = TEXT("前の作り（空に合わせる）");',
    '			if (GCoreAlt != 0)',
    '			{',
    '				if (NEnterWorld == 1) { GCoreSel = 0; How = TEXT("この世界の 1 回目 = A4-2"); }',
    '				else if (OutSec >= double(FMath::Max(0.f, GCoreAltGapSec))) { GCoreSel ^= 1; ++NAltFlip; How = TEXT("交互 = 替えた"); }',
    '				else { ++NAltKeep; How = TEXT("短く出ただけ = 替えない"); }',
    '			}',
    '			UE_LOG(LogTemp, Warning, TEXT("[CC-AMB] コアの中の空気 = %s ｜ %s（口 xgear.CCSfxAmbCoreAlt %d・この世界の入り %d 回目・外に居た %.1f 秒・替える境 %.1f 秒）"),',
    '			       (GCoreAlt != 0) ? (GCoreSel == 0 ? TEXT("A4-2") : TEXT("A4-3")) : (NightWant > 0.5f ? TEXT("A4-3（夜）") : TEXT("A4-2（朝・昼・夕焼け）")), How, GCoreAlt, NEnterWorld, OutSec, GCoreAltGapSec);',
    '		}',
    '		else { ++NExitCore; GCoreOutT = Now; }',
    '		LogState(bInside ? TEXT("コアに入った") : TEXT("コアから出た"));',
    '	}',
]))
a = tp.ins_after(a, 'GCore = FMath::FInterpConstantTo(GCore, bInside ? 1.f : 0.f, Dt, 1.f / FMath::Max(0.05f, GCoreSec));', [
    '// 🔴 tune5: 交互の重ね替え（コアの空気が消え切っている = すぐ合わせる / 中で替わった〔境 0 の時〕= コアの出入りと同じ秒で重ね替える）',
    'if (GCore < 0.01f) { GCoreSelW = float(GCoreSel); }',
    'else { GCoreSelW = FMath::FInterpConstantTo(GCoreSelW, float(GCoreSel), Dt, 1.f / FMath::Max(0.05f, GCoreSec)); }',
    'const float Sc = FMath::Cos(GCoreSelW * HALF_PI), Ss = FMath::Sin(GCoreSelW * HALF_PI);',
])
a = tp.rep(a, 'const float BedWant[NBed] = { Nc * Cc, Ns * Cc, Nc * Cs, Ns * Cs };',
           'const float BedWant[NBed] = { Nc * Cc, Ns * Cc, ((GCoreAlt != 0) ? Sc : Nc) * Cs, ((GCoreAlt != 0) ? Ss : Ns) * Cs };   // 🔴 tune5: コアの中 = 交互の 1 本（口 0 = 前 = 空に合わせる）')
tp.save("XGearCCSoundAmb.cpp", a)

# ---------------- ② XGearCCSound.h / .cpp / XGearCCHUD.cpp ----------------
h = tp.load("XGearCCSound.h")
h = tp.ins_after(h, 'void LogRole(const TCHAR* Why);', [
    'void NoteFrameCost(double Ms);     // 🔴 tune5（docs/78 §5z-28）: 手元のゲームスレッドの音の全部（HUD の TickSounds）の 1 フレームの ms = [CC-SOUND-COST]・csvprofile XGearSnd/GameMs',
])
tp.save("XGearCCSound.h", h)

c = tp.load("XGearCCSound.cpp")
c = tp.ins_after(c, '#include "InputCoreTypes.h"', [
    '#include "ProfilingDebugging/CsvProfiler.h"   // 🔴 tune5: 音の重さの欄（csvprofile の XGearSnd = 手元のゲームスレッドの音の ms・ドローンの向きの部品の数）',
    '',
    'CSV_DEFINE_CATEGORY(XGearSnd, true);',
])
c = tp.ins_before(c, 'void XGearCCSound::SetSink(UXGearCCSfxSynth* S)', [
    '// 🔴 tune5（docs/78 §5z-28「音の処理の重さ（ms）を測る」= tune4 の未測定）: 手元のゲームスレッドの音の全部 = HUD の TickSounds（出来事の拾い）+ XGearCCSound::Tick（声・世界の出来事・ループ・ロール・環境音）。',
    '//    1 フレームずつ測り、30 秒ごと（壁の時計）に [CC-SOUND-COST] の行・世界の合計は LogCounts の行。csvprofile では XGearSnd/GameMs の欄（フレームごと）。測る口は常に入（時計の読み 12 回 / フレーム）',
    'namespace',
    '{',
    T + 'double GSndCostTick = 0.0;                                         // このフレームの XGearCCSound::Tick の ms',
    T + 'double GSndCostPart[5] = { 0.0, 0.0, 0.0, 0.0, 0.0 };              // このフレームの内訳 ms: 0 声 / 1 世界の出来事 / 2 ループ / 3 ロール / 4 環境音',
    T + 'struct FSndCostScope { double& Out; uint64 C0; explicit FSndCostScope(double& O) : Out(O), C0(FPlatformTime::Cycles64()) {} ~FSndCostScope() { Out += FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - C0); } };',
    T + 'TArray<float> GSndCostWin;                                         // 窓のフレームごとの ms（全部）',
    T + 'double GSndCostWinPart[7] = { 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0 };  // 窓の合計 ms: 0 出来事の拾い（HUD）/ 1 声 / 2 世界 / 3 ループ / 4 ロール / 5 環境音 / 6 Tick のほか',
    T + 'double GSndCostWinT0 = -1.0;',
    T + 'double GSndCostAllSum = 0.0, GSndCostAllMax = 0.0; int32 GSndCostAllN = 0, GSndCostAll05 = 0, GSndCostAll1 = 0;   // 世界ごと（SetSink で消す）',
    T + 'void SndCostLog(const TCHAR* Why, double Now)',
    T + '{',
    T + T + 'const int32 N = GSndCostWin.Num();',
    T + T + 'if (N <= 0) { return; }',
    T + T + 'TArray<float> Srt = GSndCostWin;',
    T + T + 'Srt.Sort();',
    T + T + 'double Sum = 0.0; int32 N05 = 0, N1 = 0;',
    T + T + 'for (const float V : Srt) { Sum += V; N05 += (V > 0.5f) ? 1 : 0; N1 += (V > 1.f) ? 1 : 0; }',
    T + T + 'auto Q = [&](float P) { return Srt[FMath::Clamp(int32(P * float(N)), 0, N - 1)]; };',
    T + T + 'UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-COST] %s: 手元のゲームスレッドの音の全部（窓 %.1f 秒・%d フレーム）= 平均 %.4f ms・中央 %.4f・99%% %.4f・最大 %.3f ms・0.5 ms を越えた %d・1 ms を越えた %d ｜ 内訳の平均 ms: 出来事の拾い（HUD）%.4f・声 %.4f・世界の出来事 %.4f・ループ %.4f・ロール %.4f・環境音 %.4f・そのほか %.4f"),',
    T + T + '       Why, (GSndCostWinT0 > 0.0) ? Now - GSndCostWinT0 : 0.0, N, Sum / N, Q(0.5f), Q(0.99f), Srt.Last(), N05, N1,',
    T + T + '       GSndCostWinPart[0] / N, GSndCostWinPart[1] / N, GSndCostWinPart[2] / N, GSndCostWinPart[3] / N, GSndCostWinPart[4] / N, GSndCostWinPart[5] / N, GSndCostWinPart[6] / N);',
    T + T + 'GSndCostWin.Reset();',
    T + T + 'for (double& X : GSndCostWinPart) { X = 0.0; }',
    T + T + 'GSndCostWinT0 = Now;',
    T + '}',
    '}',
    '',
    'void XGearCCSound::NoteFrameCost(double Ms)',
    '{',
    T + 'const double Now = FPlatformTime::Seconds();',
    T + 'if (GSndCostWinT0 < 0.0) { GSndCostWinT0 = Now; }',
    T + 'const double PartSum = GSndCostPart[0] + GSndCostPart[1] + GSndCostPart[2] + GSndCostPart[3] + GSndCostPart[4];',
    T + 'GSndCostWin.Add(float(Ms));',
    T + 'GSndCostWinPart[0] += FMath::Max(0.0, Ms - GSndCostTick);',
    T + 'for (int32 k = 0; k < 5; ++k) { GSndCostWinPart[k + 1] += GSndCostPart[k]; }',
    T + 'GSndCostWinPart[6] += FMath::Max(0.0, GSndCostTick - PartSum);',
    T + 'GSndCostAllSum += Ms; GSndCostAllMax = FMath::Max(GSndCostAllMax, Ms); ++GSndCostAllN; GSndCostAll05 += (Ms > 0.5) ? 1 : 0; GSndCostAll1 += (Ms > 1.0) ? 1 : 0;',
    T + 'CSV_CUSTOM_STAT(XGearSnd, GameMs, float(Ms), ECsvCustomStatOp::Set);',
    T + 'GSndCostTick = 0.0;',
    T + 'for (double& X : GSndCostPart) { X = 0.0; }',
    T + 'if (Now - GSndCostWinT0 >= 30.0) { SndCostLog(TEXT("30 秒"), Now); }',
    '}',
    '',
])
c = tp.rep(c, 'GSndShotLastT = -99.0; GSndBurstN = 0; GSndBurstRole = -1; GSndBurstPawn = nullptr; GSndSurfLastT = -99.0;',
           'GSndShotLastT = -99.0; GSndBurstN = 0; GSndBurstRole = -1; GSndBurstPawn = nullptr; GSndSurfLastT = -99.0;' + tp.NL + T + 'GSndCostAllSum = 0.0; GSndCostAllMax = 0.0; GSndCostAllN = 0; GSndCostAll05 = 0; GSndCostAll1 = 0;   // 🔴 tune5: 音の重さの世界の合計（世界ごと）')
c = tp.rep(c, 'void XGearCCSound::Tick(UWorld* W, AXGearCCPawn* Me, float Dt)' + tp.NL + '{' + tp.NL,
           'void XGearCCSound::Tick(UWorld* W, AXGearCCPawn* Me, float Dt)' + tp.NL + '{' + tp.NL + T + 'FSndCostScope CostAll(GSndCostTick);   // 🔴 tune5: 音の重さ（この関数の全部・途中の return を含む）' + tp.NL)
c = tp.rep(c, '	TickVoice(W, S);   // 🔴 docs/78 §5z-18: 声の順番待ち・山びこ',
           '	{ FSndCostScope Cp(GSndCostPart[0]); TickVoice(W, S); }   // 🔴 docs/78 §5z-18: 声の順番待ち・山びこ')
c = tp.rep(c, 'if (bWorld) { TickWorld(W, Me, float(Now)); }',
           'if (bWorld) { FSndCostScope Cp(GSndCostPart[1]); TickWorld(W, Me, float(Now)); }')
c = tp.rep(c, '	TickLoops(W, S, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended));',
           '	{ FSndCostScope Cp(GSndCostPart[2]); TickLoops(W, S, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended)); }')
c = tp.rep(c, '	TickRole(W, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended));   // 🔴 docs/78 §5z-26',
           '	{ FSndCostScope Cp(GSndCostPart[3]); TickRole(W, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended)); }   // 🔴 docs/78 §5z-26')
c = tp.rep(c, '	XGearCCSoundAmb::Tick(W, S, Me, Dt, bWorld && IsNew() && GXGearCCSfxAmb != 0 && GXGearCCSoundAB == 0 && (!GS || GS->Phase != EXGearCCPhase::Ended), SkyT(W), XGearCCCfg::Volume(0) * FMath::Max(0.f, GXGearCCSfxGain));',
           '	{ FSndCostScope Cp(GSndCostPart[4]); XGearCCSoundAmb::Tick(W, S, Me, Dt, bWorld && IsNew() && GXGearCCSfxAmb != 0 && GXGearCCSoundAB == 0 && (!GS || GS->Phase != EXGearCCPhase::Ended), SkyT(W), XGearCCCfg::Volume(0) * FMath::Max(0.f, GXGearCCSfxGain)); }')
c = tp.ins_after(c, 'TEXT("[CC-SOUND] %s: 大事な音で ほか全部を下げた %d 回', [
    'if (GSndCostAllN > 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-COST] %s: 手元のゲームスレッドの音の全部（この世界 %d フレーム）= 平均 %.4f ms・最大 %.3f ms・0.5 ms を越えた %d（%.2f%%）・1 ms を越えた %d"), Why, GSndCostAllN, GSndCostAllSum / GSndCostAllN, GSndCostAllMax, GSndCostAll05, 100.0 * double(GSndCostAll05) / double(GSndCostAllN), GSndCostAll1); }   // 🔴 tune5',
])
tp.save("XGearCCSound.cpp", c)

u = tp.load("XGearCCHUD.cpp")
u = tp.rep(u, '	TickSounds(Me);   // 🔴 段 6: 仮の音（docs/89 §9）',
           '	{ const uint64 SndC0 = FPlatformTime::Cycles64(); TickSounds(Me); XGearCCSound::NoteFrameCost(FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - SndC0)); }   // 🔴 段 6: 仮の音（docs/89 §9）/ 🔴 tune5: 音の処理の重さ（手元のゲームスレッド = [CC-SOUND-COST]）')
tp.save("XGearCCHUD.cpp", u)

# ---------------- ③ XGearCCSoundRole.cpp ----------------
r = tp.load("XGearCCSoundRole.cpp")
r = tp.ins_after(r, '#include "Engine/Engine.h"', [
    '#include "ProfilingDebugging/CsvProfiler.h"   // 🔴 tune5: ドローンの向きの部品の数（csvprofile XGearSnd/DroneFly・DroneBin = 音のスレッドの重さを部品の有り無しで分ける）',
    '',
    'CSV_DECLARE_CATEGORY_EXTERN(XGearSnd);',
], nth=0)
r = tp.rep(r, 'int32 GMembEnter = 0, GMembApplied = 0;',
           'int32 GMembEnter = 0, GMembApplied = 0;' + tp.NL + T + 'bool bGMembFoe = false; int32 GMembEnterFoe = 0, GMembAppliedFoe = 0;   // 🔴 tune5（docs/78 §5z-28）: 敵のドームの膜の証人（入った・膜を掛けた音）')
r = tp.rep(r, '	++GMembApplied;' + tp.NL + '	return FMath::Max(200.f, GXGearCCDomeHz * Wob);',
           '	++GMembApplied;' + tp.NL + '	if (bGMembFoe) { ++GMembAppliedFoe; }' + tp.NL + '	return FMath::Max(200.f, GXGearCCDomeHz * Wob);')
r = tp.rep(r, '	bool bInAnyDome = false;', '	bool bInAnyDome = false, bFoeDome = false;')
r = tp.rep(r, '			bInAnyDome = true;', '			bInAnyDome = true;' + tp.NL + '			bFoeDome = int32(Fd.Team) != int32(Me->Team);')
r = tp.rep(r, 'bGMembIn = true; GMembC = C; GMembR = Fd.R * 100.f; GMembKey = FieldKeyR(Fd);',
           'bGMembIn = true; bGMembFoe = bFoeDome; GMembC = C; GMembR = Fd.R * 100.f; GMembKey = FieldKeyR(Fd);')
r = tp.rep(r, 'PlayRole(W, S, Me, ER::DeEEnter, nullptr, MeRoot, 1.f, TEXT("ドームに入った")); ++GMembEnter; }',
           'PlayRole(W, S, Me, ER::DeEEnter, nullptr, MeRoot, 1.f, TEXT("ドームに入った")); ++GMembEnter; if (bFoeDome) { ++GMembEnterFoe; } UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-EV] t=%.3f ドームに入った = %s のドーム ｜ 膜 %s（口 xgear.CCDomeMuffle %d）"), Now, bFoeDome ? TEXT("敵") : TEXT("味方"), bGMembIn ? TEXT("掛ける") : TEXT("掛けない"), GXGearCCDomeMuffle); }')
r = tp.rep(r, 'ドームに入った %d（膜を掛けた %d）・見通しの外の敵のドローン', 'ドームに入った %d（膜を掛けた %d・うち敵のドーム 入った %d・膜 %d）・見通しの外の敵のドローン')
r = tp.rep(r, 'GMembEnter, GMembApplied, GFoeDroneBlocked,', 'GMembEnter, GMembApplied, GMembEnterFoe, GMembAppliedFoe, GFoeDroneBlocked,')
r = tp.ins_before(r, 'const double Ms = (FPlatformTime::Seconds() - T1) * 1000.0;   (void)T0;', [
    '{',
    T + '// 🔴 tune5（docs/78 §5z-28）: 音のスレッドの重さを、ドローンの向きの部品が鳴っているフレームと鳴っていないフレームで分ける（csvprofile の欄）',
    T + 'int32 NFly = 0, NBin = 0;',
    T + 'for (const FSlot& F : GSlots) { if (F.R == ER::OpEFly && F.AC.IsValid()) { ++NFly; NBin += F.bBin ? 1 : 0; } }',
    T + 'CSV_CUSTOM_STAT(XGearSnd, DroneFly, NFly, ECsvCustomStatOp::Set);',
    T + 'CSV_CUSTOM_STAT(XGearSnd, DroneBin, NBin, ECsvCustomStatOp::Set);',
    T + 'CSV_CUSTOM_STAT(XGearSnd, RoleLoops, GSlots.Num(), ECsvCustomStatOp::Set);',
    '}',
])
tp.save("XGearCCSoundRole.cpp", r)

tp.commit()
