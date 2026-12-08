# -*- coding: utf-8 -*-
# tune2 ビルド B: 直し 2 = クライアントの自機の予測を始めるのは、手元のフレームが落ち着いてから（続けて N フレーム 50 ms 以内・上限 5 秒）。
#   前 = 盤面の見えと設定と最初の姿が揃った最初のフレームから（= 入った直後の長いフレームの間に入力を作り始め、サーバーの列が空になって当て推量と食い違う）
import tp

n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.ins_after(s, "bool NetFirstHold() { return GXGearCCNetFirstHold != 0; }", [
    "// 🔴 tune2（docs/78 §5z-19）: クライアントの自機の予測を始める前に、続けてこの数のフレームが 50 ms 以内であること（既定 20・0 = 前 = 待たない・上限 5 秒）",
    "static int32 GXGearCCNetWarmFrames = 20;",
    "static FAutoConsoleVariableRef CVarXGearCCNetWarmFrames(TEXT(\"xgear.CCNetWarmFrames\"), GXGearCCNetWarmFrames,",
    "\tTEXT(\"CC net (tune2): the owning client starts predicting only after this many consecutive frames <= 50 ms (default 20 / 0 = previous = no wait; capped at 5 s)\"));",
    "int32 NetWarmFrames() { return GXGearCCNetWarmFrames; }",
])
tp.save(n, s)
n = "XGearCCCfg.h"
s = tp.load(n)
s = tp.ins_after(s, "bool NetFirstHold();", [
    "int32 NetWarmFrames();              // 🔴 tune2: 自機の予測を始める前の「落ち着いたフレーム」の数（xgear.CCNetWarmFrames・既定 20・手元だけが読む）",
])
tp.save(n, s)

n = "XGearCCPawn.h"
s = tp.load(n)
s = tp.ins_after(s, "bool bNetStateSeen = false, bViewReady = false, bNetScriptOn = false, bParityDone = false;", [
    "int32 NetWarmFrames = 0; float NetWarmWaitS = 0.f;   // 🔴 tune2: 予測を始める前の、続けて短かったフレームの数・待った秒（手元だけ）",
])
tp.save(n, s)

n = "XGearCCPawn.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\t\t\tif (bViewReady && ConfigSerial > 0 && bNetStateSeen)\n\t\t\t\t{\n",
           "\t\t\t\t// 🔴 tune2（docs/78 §5z-19）: 予測を始めるのは、手元のフレームが落ち着いてから（入った直後の長いフレームの間に入力を作り始めない）\n"
           "\t\t\t\tconst bool bNetGate0 = bViewReady && ConfigSerial > 0 && bNetStateSeen;\n"
           "\t\t\t\tif (bNetGate0) { NetWarmWaitS += Dt; NetWarmFrames = (Dt <= 0.05f) ? NetWarmFrames + 1 : 0; }\n"
           "\t\t\t\tconst int32 WarmNeed = XGearCCCfg::NetWarmFrames();\n"
           "\t\t\t\tif (bNetGate0 && (WarmNeed <= 0 || NetWarmFrames >= WarmNeed || NetWarmWaitS >= 5.f))\n\t\t\t\t{\n"
           "\t\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 自機の予測の前の待ち（xgear.CCNetWarmFrames %d）: 待った %.2f 秒・続けて短かったフレーム %d%s\"), WarmNeed, NetWarmWaitS, NetWarmFrames, (WarmNeed > 0 && NetWarmFrames < WarmNeed) ? TEXT(\" 🔴 上限の 5 秒で始めた\") : TEXT(\"\"));\n")
tp.save(n, s)
tp.commit()
print("p_b OK")
