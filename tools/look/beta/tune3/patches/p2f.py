# -*- coding: utf-8 -*-
# tune3 段 2: 重さの確かめ = 時間を止めた同じ瞬間で、命令 A ↔ 命令 B を N フレームごとに切り替え、相ごとの 1 フレームの時間（実時間・GPU）を行に出す
#   xgear.CCFxABFrames N（> 0）・xgear.CCFxABAt 秒（試合の時計）・命令は xgear.CCFxABCmdA / B（前から在る口）・相の数 = 12（A B A B …・xgear.CCFxABFlip 1 で B から）
#   出荷の版には無い。試合の時間を止める（世界の時刻の進み 0.0001 倍）= 置いた物は動かない = 同じ絵で比べる
import tp

n = "XGearCCFx2.cpp"
s = tp.load(n)
s = tp.rep(s, "\tint32 GFxABFlip = 0;\n",
           "\tint32 GFxABFrames = 0; float GFxABAt = 8.f;\n"
           "\tFAutoConsoleVariableRef CVarFxABFrames(TEXT(\"xgear.CCFxABFrames\"), GFxABFrames, TEXT(\"CC 重さの確かめ（tune3）: N > 0 = xgear.CCFxABAt 秒に時間を止め、N フレームごとに命令 A ↔ B を 12 相 切り替えて、相ごとの 1 フレームの時間を行に出す\"));\n"
           "\tFAutoConsoleVariableRef CVarFxABAt(TEXT(\"xgear.CCFxABAt\"), GFxABAt, TEXT(\"CC 重さの確かめ（tune3）: 時間を止める試合の秒\"));\n"
           "\tint32 FxAFStep = -1, FxAFPh = 0, FxAFN = 0; double FxAFSum = 0.0, FxAFGpu = 0.0, FxAFMax = 0.0, FxAFLast = 0.0;\n"
           "\tint32 GFxABFlip = 0;\n")
s = tp.rep(s, "#if !UE_BUILD_SHIPPING\n\tif (GFxABSec > 0.f)\n",
           "#if !UE_BUILD_SHIPPING\n"
           "\tif (GFxABFrames > 0 && FxAFStep < 12)\n"
           "\t{\n"
           "\t\tconst AXGearCCGameState* GSaf = AXGearCCGameState::Get(W);\n"
           "\t\tconst double NowR = FPlatformTime::Seconds();\n"
           "\t\tauto Apply = [&](int32 Ph)\n"
           "\t\t{\n"
           "\t\t\tTArray<FString> Cmds;\n"
           "\t\t\t(((Ph + (GFxABFlip != 0 ? 1 : 0)) % 2 == 0) ? GFxABCmdA : GFxABCmdB).Replace(TEXT(\"_\"), TEXT(\" \")).ParseIntoArray(Cmds, TEXT(\"|\"), true);\n"
           "\t\t\tfor (const FString& C : Cmds) { if (GEngine) { GEngine->Exec(W, *C); } }\n"
           "\t\t};\n"
           "\t\tif (FxAFStep < 0)\n"
           "\t\t{\n"
           "\t\t\tif (GSaf && GSaf->Elapsed() >= GFxABAt) { UGameplayStatics::SetGlobalTimeDilation(W, 0.0001f); FxAFStep = 0; FxAFPh = 0; FxAFN = 0; FxAFSum = 0.0; FxAFGpu = 0.0; FxAFMax = 0.0; FxAFLast = NowR; Apply(0); UE_LOG(LogTemp, Warning, TEXT(\"[CC-FX-PERF] 止めた瞬間の重さ: 試合の時計 %.2f 秒で時間を止めた・%d フレーム × 12 相（A = %s ｜ B = %s・順 %d）\"), GSaf->Elapsed(), GFxABFrames, *GFxABCmdA, *GFxABCmdB, GFxABFlip); }\n"
           "\t\t}\n"
           "\t\telse\n"
           "\t\t{\n"
           "\t\t\tconst double Ms = (NowR - FxAFLast) * 1000.0; FxAFLast = NowR;\n"
           "\t\t\t++FxAFN;\n"
           "\t\t\tif (FxAFN > 20) { FxAFSum += Ms; FxAFGpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); FxAFMax = FMath::Max(FxAFMax, Ms); }   // 切り替えた直後の 20 フレームは数えない\n"
           "\t\t\tif (FxAFN >= GFxABFrames + 20)\n"
           "\t\t\t{\n"
           "\t\t\t\tconst int32 Nn = FMath::Max(FxAFN - 20, 1);\n"
           "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FX-PERF] 止めた瞬間の重さ 相 %d（%s）: %d フレーム・1 フレーム 平均 %.3f ms・最大 %.2f ms・GPU 平均 %.3f ms\"), FxAFStep, ((FxAFStep + (GFxABFlip != 0 ? 1 : 0)) % 2 == 0) ? TEXT(\"A\") : TEXT(\"B\"), Nn, FxAFSum / Nn, FxAFMax, FxAFGpu / Nn);\n"
           "\t\t\t\t++FxAFStep; FxAFN = 0; FxAFSum = 0.0; FxAFGpu = 0.0; FxAFMax = 0.0;\n"
           "\t\t\t\tif (FxAFStep < 12) { Apply(FxAFStep); } else { UGameplayStatics::SetGlobalTimeDilation(W, 1.f); UE_LOG(LogTemp, Warning, TEXT(\"[CC-FX-PERF] 止めた瞬間の重さ: 12 相 済んだ = 時間を戻した\")); }\n"
           "\t\t\t}\n"
           "\t\t}\n"
           "\t}\n"
           "\tif (GFxABSec > 0.f)\n")
if "Kismet/GameplayStatics.h" not in s:
    s = tp.ins_after(s, '#include "XGearCCFx2.h"', ['#include "Kismet/GameplayStatics.h"'])
if "RHI.h" not in s:
    s = tp.ins_after(s, '#include "XGearCCFx2.h"', ['#include "RHI.h"', '#include "RHIStats.h"'])
tp.save(n, s)
tp.commit()
print("p2f OK")
