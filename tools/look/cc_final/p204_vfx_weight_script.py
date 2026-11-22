# -*- coding: utf-8 -*-
"""p204 - docs/93 P1: weight measurement in one run (A-B-A).
   - xgear.CCVfxStage 2 (the existing heavy script) now also fires 10 visual shots per 0.15 s (tracers) and one wreck per 1.2 s (ghost + 7 chunks),
     through the product entry points (AXGearCCCombatView::AddShot / AddWreck).
   - xgear.CCVfxSeq "0:15:0:15:0" + xgear.CCVfxSeqSec 30 = switch xgear.CCFxP1 by elapsed real time (same clock style as the [PERFW2] 30 s windows).
   py -3 -X utf8 tools/look/cc_final/p204_vfx_weight_script.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCVfx.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit("anchor %d: %s" % (s.count(a), a[:80]))
    s = s.replace(a, b)


rep("\tint32 GMaxLive = 96;\n",
    "\tFString GSeq;\n"
    "\tFAutoConsoleVariableRef CVarSeq(TEXT(\"xgear.CCVfxSeq\"), GSeq, TEXT(\"CC docs/93 P1 (measure): switch xgear.CCFxP1 by elapsed real seconds, e.g. 0:15:0:15:0 (with xgear.CCVfxSeqSec). Empty = off\"), ECVF_Cheat);\n"
    "\tfloat GSeqSec = 30.f;\n"
    "\tFAutoConsoleVariableRef CVarSeqSec(TEXT(\"xgear.CCVfxSeqSec\"), GSeqSec, TEXT(\"CC docs/93 P1 (measure): seconds per step of xgear.CCVfxSeq (default 30 = one [PERFW2] window)\"), ECVF_Cheat);\n"
    "\tint32 GMaxLive = 96;\n")
rep("\tstatic float T = 0.f, Next = 1.5f;\n\tstatic int32 Cycle = 0, ShotMask = 0;\n",
    "\tstatic float T = 0.f, Next = 1.5f;\n\tstatic int32 Cycle = 0, ShotMask = 0;\n"
    "\t// docs/93 P1 (measure): xgear.CCFxP1 を実秒で切り替える（[PERFW2] の 30 秒窓と同じ刻み = 同じランの A-B-A）\n"
    "\tif (!GSeq.IsEmpty() && W)\n"
    "\t{\n"
    "\t\tstatic double SeqT0 = -1.0; static int32 SeqIdx = -1;\n"
    "\t\tif (SeqT0 < 0.0) { SeqT0 = FPlatformTime::Seconds(); }\n"
    "\t\tTArray<FString> Vals;\n"
    "\t\tGSeq.Replace(TEXT(\"\\\"\"), TEXT(\"\")).ParseIntoArray(Vals, TEXT(\":\"), true);\n"
    "\t\tconst int32 Idx = FMath::Min(int32((FPlatformTime::Seconds() - SeqT0) / FMath::Max(1.0, double(GSeqSec))), Vals.Num() - 1);\n"
    "\t\tif (Idx != SeqIdx && Vals.IsValidIndex(Idx))\n"
    "\t\t{\n"
    "\t\t\tSeqIdx = Idx;\n"
    "\t\t\tif (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCFxP1\"))) { Cv->Set(FCString::Atoi(*Vals[Idx]), ECVF_SetByConsole); }\n"
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 順（xgear.CCVfxSeq）: 実秒 %.1f → xgear.CCFxP1 %s（段 %d）\"), FPlatformTime::Seconds() - SeqT0, *Vals[Idx], Idx);\n"
    "\t\t}\n"
    "\t}\n")
rep("\t\tif (GStage == 2) { for (int32 k = 0; k < 5; ++k) { Hit(W, Base + Fw * 600.f + Rt * (float(k - 2) * 400.f), FVector::UpVector, (k + 1) % 2, Lt, k, true, 0.f); } }\n",
    "\t\tif (GStage == 2) { for (int32 k = 0; k < 5; ++k) { Hit(W, Base + Fw * 600.f + Rt * (float(k - 2) * 400.f), FVector::UpVector, (k + 1) % 2, Lt, k, true, 0.f); } }\n"
    "\t\t// docs/93 P1: 重さの台本に、見せ弾 10 発（弾の筋）と残骸（1.2 秒に 1 回）も足す = 製品の口（AddShot・AddWreck）\n"
    "\t\tif (GStage == 2)\n"
    "\t\t{\n"
    "\t\t\tif (AXGearCCCombatView* CV = AXGearCCCombatView::Get(W))\n"
    "\t\t\t{\n"
    "\t\t\t\tfor (int32 k = 0; k < 10; ++k) { CV->AddShot(nullptr, Base + Rt * (float(k - 5) * 220.f) + FVector(0.f, 0.f, 120.f + float(k % 3) * 60.f), (Fw + Rt * (float(k - 5) * 0.03f)).GetSafeNormal(), k % 5); }\n"
    "\t\t\t\tif (Cycle % 8 == 0) { if (const AXGearCCPawn* MeP = Cast<AXGearCCPawn>(PC->GetPawn())) { CV->AddWreck(MeP, (Cycle / 8) % 2 == 0 ? Lt : 1 - Lt); } }\n"
    "\t\t\t}\n"
    "\t\t}\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok")
