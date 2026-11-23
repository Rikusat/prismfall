# -*- coding: utf-8 -*-
"""p250b — 道具の監査（tools/net/xgear_net_audit.py）の N-3「運動の中で手元の時刻を読む所」= 2（線 ≤ 0）:
   p248 の「わざと止める口」（xgear.CCNetHitchMs）が、止める時刻を決めるのに運動（XGearCCMovement.cpp）の中で世界の時刻を読んでいた。
   → 口と止める所を機体（XGearCCPawn.cpp の Tick の頭）へ移す。運動に残すのは、渡された DeltaTime から数える長いフレームの計器だけ（時刻は読まない）。
   py -3 -X utf8 tools/look/cc_final/p250b_hitch_to_pawn.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


CVARS = (
    "// 🔴 p248（docs/59 C-352・試しの口）: クライアントの自機のフレームをわざと止める（ゲームスレッドを眠らせる）= 止まった後にサーバーの入力の列が戻るかを測る。出荷の版では閉じる\n"
    "static float GCCNetHitchMs = 0.f;\n"
    "static FAutoConsoleVariableRef CVarCCNetHitchMs(TEXT(\"xgear.CCNetHitchMs\"), GCCNetHitchMs, TEXT(\"CC test (C-352): stall the owning client's game thread for this many ms (0 = off). With xgear.CCNetHitchAt / CCNetHitchN / CCNetHitchEvery\"), ECVF_Cheat);\n"
    "static float GCCNetHitchAt = 30.f;\n"
    "static FAutoConsoleVariableRef CVarCCNetHitchAt(TEXT(\"xgear.CCNetHitchAt\"), GCCNetHitchAt, TEXT(\"CC test (C-352): client world seconds of the first stall (default 30)\"), ECVF_Cheat);\n"
    "static int32 GCCNetHitchN = 1;\n"
    "static FAutoConsoleVariableRef CVarCCNetHitchN(TEXT(\"xgear.CCNetHitchN\"), GCCNetHitchN, TEXT(\"CC test (C-352): number of stalls (default 1)\"), ECVF_Cheat);\n"
    "static float GCCNetHitchEvery = 10.f;\n"
    "static FAutoConsoleVariableRef CVarCCNetHitchEvery(TEXT(\"xgear.CCNetHitchEvery\"), GCCNetHitchEvery, TEXT(\"CC test (C-352): seconds between stalls (default 10)\"), ECVF_Cheat);\n")

edit(os.path.join(X, "XGearCCMovement.cpp"), [
    (CVARS, ""),
    ("\t\tif (FrMs > 50.f) { ++CliFrameOver50; }\n"
     "\t\tif (GCCNetHitchMs > 0.f && CliHitchDone < GCCNetHitchN && GetWorld() && GetWorld()->GetTimeSeconds() >= GCCNetHitchAt + float(CliHitchDone) * GCCNetHitchEvery)\n"
     "\t\t{\n"
     "\t\t\t++CliHitchDone;\n"
     "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NETQ] 自機 %s: わざと止める %.0f ms（%d / %d 回目・xgear.CCNetHitchMs = 試しの口）｜ t=%.2f・送った入力の番号 %u\"),\n"
     "\t\t\t       GetOwner() ? *GetOwner()->GetName() : TEXT(\"?\"), GCCNetHitchMs, CliHitchDone, GCCNetHitchN, GetWorld()->GetTimeSeconds(), InSeq);\n"
     "\t\t\tFPlatformProcess::Sleep(GCCNetHitchMs / 1000.f);\n"
     "\t\t}\n",
     "\t\tif (FrMs > 50.f) { ++CliFrameOver50; }\n"),
])
edit(os.path.join(X, "XGearCCPawn.cpp"), [
    ("static int32 GXGearCCNetCauseMax = 400;\n", CVARS + "static int32 GXGearCCNetCauseMax = 400;\n"),
    ("\tXGEAR_GT_SCOPE(\"CCPawn.Tick\");\n\tSuper::Tick(DeltaSeconds);\n",
     "\tif (GCCNetHitchMs > 0.f && Move && Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn && Move->CliHitchDone < GCCNetHitchN\n"
     "\t    && GetWorld()->GetTimeSeconds() >= GCCNetHitchAt + float(Move->CliHitchDone) * GCCNetHitchEvery)\n"
     "\t{\n"
     "\t\t// p250b: 試しの口（C-352）。時刻を読むのは機体の側（運動の中では読まない = N-3）\n"
     "\t\t++Move->CliHitchDone;\n"
     "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NETQ] 自機 %s: わざと止める %.0f ms（%d / %d 回目・xgear.CCNetHitchMs = 試しの口）｜ t=%.2f・送った入力の番号 %u\"),\n"
     "\t\t       *GetName(), GCCNetHitchMs, Move->CliHitchDone, GCCNetHitchN, GetWorld()->GetTimeSeconds(), Move->InSeq);\n"
     "\t\tFPlatformProcess::Sleep(GCCNetHitchMs / 1000.f);\n"
     "\t}\n"
     "\tXGEAR_GT_SCOPE(\"CCPawn.Tick\");\n\tSuper::Tick(DeltaSeconds);\n"),
])
print("p250b ok")
