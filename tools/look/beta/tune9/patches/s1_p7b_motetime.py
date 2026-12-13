# -*- coding: utf-8 -*-
# tune9 段 1（docs/78 §5z-35）: [CC-MOTE] の行に、その 1 秒のフレームの長さと GPU の時間の平均を足す（同じランの切 / 入 = xgear.CCCoreMote 1 / 0 で、粒の描画の重さを比べる）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCCombatView4.cpp")
s = tp.ins_after(s, "#include \"NiagaraSystem.h\"", ["#include \"RHI.h\"   // 🔴 tune9 段 1: [CC-MOTE] の GPU の時間（RHIGetGPUFrameCycles）"])
s = tp.rep(s, T + T + "static double MoteLogAt = -10.0;" + NL,
           T + T + "static double MoteLogAt = -10.0;" + NL
           + T + T + "static double MoteFrSum = 0.0, MoteGpuSum = 0.0, MoteFrMax = 0.0; static int32 MoteFrN = 0;" + NL
           + T + T + "MoteFrSum += double(Dt) * 1000.0; MoteGpuSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); MoteFrMax = FMath::Max(MoteFrMax, double(Dt) * 1000.0); ++MoteFrN;" + NL)
s = tp.rep(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-MOTE] t=%.1f 漂う粒の部品 %d（粒 ≤ %d）・動いている Niagara の部品 %d ｜ カメラからコアまで %.1f m・コアの粒 %s\"), Now, NMote, NMote * 14, NAll,",
           "UE_LOG(LogTemp, Warning, TEXT(\"[CC-MOTE] t=%.1f 漂う粒の部品 %d（粒 ≤ %d）・動いている Niagara の部品 %d ｜ カメラからコアまで %.1f m・コアの粒 %s ｜ この 1 秒: フレーム %d・平均 %.2f ms（最大 %.1f）・GPU %.2f ms\"), Now, NMote, NMote * 14, NAll,")
s = tp.rep(s, "FdSites.Num() > 0 ? float(FVector::Dist2D(FdSites[0], CamL)) / 100.f : -1.f, GXGearCCCoreMote != 0 ? TEXT(\"出す（前）\") : TEXT(\"出さない（既定）\"));",
           "FdSites.Num() > 0 ? float(FVector::Dist2D(FdSites[0], CamL)) / 100.f : -1.f, GXGearCCCoreMote != 0 ? TEXT(\"出す（前）\") : TEXT(\"出さない（既定）\")," + NL
           + T + T + T + "       MoteFrN, MoteFrN > 0 ? MoteFrSum / MoteFrN : 0.0, MoteFrMax, MoteFrN > 0 ? MoteGpuSum / MoteFrN : 0.0);" + NL
           + T + T + T + "MoteFrSum = 0.0; MoteGpuSum = 0.0; MoteFrMax = 0.0; MoteFrN = 0;")
tp.save("XGearCCCombatView4.cpp", s)
tp.commit()
