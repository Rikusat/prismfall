# -*- coding: utf-8 -*-
"""p234 — ① 撮るリグ: xy:<ally|foe>:<x>:<y>[:<z>] = 機体を盤面の座標 m へ置く（本物の規則でコア・サブ拠点の制圧と争奪を起こして、結晶の内側の光の枚を撮る。
        框のリグが動いている間は bot が動かない = bot の試合では撮れなかった = live2・live3）
       ② PV の証人: 「置いていないのに材が読まれている」の 🔴 は、このプロセスで一度も xgear.CCPv 1 にしていない時だけ（使った後は GC まで材が残る = b4 で 32 行の空の 🔴）
   py -3 -X utf8 tools/look/cc_final/p234_rig_xy_pv_witness.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:100]))
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit("XGearCCGameMode.cpp", [
    ("\telse if (What.StartsWith(TEXT(\"infront:\")))\n",
     "\telse if (What.StartsWith(TEXT(\"xy:\")))\n"
     "\t{\n"
     "\t\t// p234: xy:<ally|foe>:<x>:<y>[:<z>] = 盤面の座標 m へ置く（規則の道で起こす = place と同じ）。コアの内部は z −5.9\n"
     "\t\tTArray<FString> Fd;\n"
     "\t\tWhat.ParseIntoArray(Fd, TEXT(\":\"), true);\n"
     "\t\tAXGearCCPawn* Mv = (Fd.Num() >= 2 && Fd[1] == TEXT(\"ally\")) ? Ally : Foe;\n"
     "\t\tif (Mv && Fd.Num() >= 4)\n"
     "\t\t{\n"
     "\t\t\tif (Rules) { Rules->RigRevive(Mv); }\n"
     "\t\t\tMv->bRigDriven = true;\n"
     "\t\t\tMv->SetDrive(0.f, 0.f, true);\n"
     "\t\t\tif (Mv->Move) { Mv->Move->StopNow(); }\n"
     "\t\t\tMv->PlaceAtLevel(FVector2D(FCString::Atof(*Fd[2]), FCString::Atof(*Fd[3])), 0.f, Fd.Num() >= 5 ? FCString::Atof(*Fd[4]) : 0.07f);\n"
     "\t\t}\n"
     "\t}\n"
     "\telse if (What.StartsWith(TEXT(\"infront:\")))\n"),
])
edit("XGearCCBoardView.cpp", [
    ("\tif (GXGearCCPv == 0 || !BN || !Pp)\n\t{\n",
     "\tstatic bool bPvEverOn = false;   // p234: このプロセスで一度でも置いたか（置いた後は GC まで材がメモリに残る）\n"
     "\tif (GXGearCCPv != 0) { bPvEverOn = true; }\n"
     "\tif (GXGearCCPv == 0 || !BN || !Pp)\n\t{\n"),
    ("(NKill == 0 && (bW || bF)) ? TEXT(\" ｜ 🔴 置いていないのに材が読まれている\") : TEXT(\"\"));",
     "(!bPvEverOn && (bW || bF)) ? TEXT(\" ｜ 🔴 一度も置いていないのに材が読まれている\") : (bPvEverOn ? TEXT(\" ｜ この起動で PV 用を使った（材は GC まで残る）\") : TEXT(\" ｜ ✅ 試合では読み込まれていない\")));"),
])
print("p234 ok")
