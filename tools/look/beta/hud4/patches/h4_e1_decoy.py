# -*- coding: utf-8 -*-
"""HUD4 段 E の差し込み 1（Ric 2026-12-14）: ジャマーの分身も S で後退させる。
   今 = 巡回する分身（型 1・xgear.CCDecoyIntent ≥ 1）は本体の意図を「進む（W / Space）/ 止まる（牛歩）」だけ写し、S（後退）は「止まる」になっていた
   （写す分身 = 型 0 の写しの枝は前から S をそのまま写す）。→ 本体が S（意図 < −0.05）の間は分身も同じ強さで後退（舵 0 = まっすぐ下がる）。
   生まれた時（SpawnDecoy）と巡回の刻みの 2 か所。口 xgear.CCDecoyBack（1 = 既定 = 後退を写す / 0 = 前 = 止まる）。サーバーの規則の中 = 網の試合も同じ"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

S = "XGearCCSkills.cpp"
s = load(S)
s = rep(s, "static int32 GXGearCCDecoyIntent = 1, GXGearCCDecoyLog = 0;\n",
        "static int32 GXGearCCDecoyIntent = 1, GXGearCCDecoyLog = 0;\n"
        "static int32 GXGearCCDecoyBack = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCDecoyBack(TEXT(\"xgear.CCDecoyBack\"), GXGearCCDecoyBack, TEXT(\"CC HUD4 段 E（Ric 2026-12-14）: 巡回する分身（型 1）も本体の S で後退する（1 = 既定 / 0 = 前 = 止まる）。サーバーの規則\"));\n")
s = rep(s, "\t\tD->SetDrive(bGo0 ? 1.f : 0.f, Steer, bBrk0, (RTune & 16) != 0 && Of->Move->bBoosting);\n",
        "\t\tconst bool bBack0 = GXGearCCDecoyBack != 0 && Thr0 < -0.05f;   // 🔴 段 E: 本体が S = 分身も同じ強さで後退（舵 0）\n"
        "\t\tD->SetDrive(bBack0 ? Thr0 : (bGo0 ? 1.f : 0.f), bBack0 ? 0.f : Steer, bBrk0, (RTune & 16) != 0 && Of->Move->bBoosting);\n")
s = rep(s, "\t\t\tD->SetDrive(bGo ? ThrP : 0.f, FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), bBrkO, Of->Move->bBoosting);\n",
        "\t\t\tconst bool bBack = GXGearCCDecoyBack != 0 && ThrO < -0.05f;   // 🔴 段 E（Ric 2026-12-14）: 本体が S = 分身も同じ強さで後退（舵 0 = まっすぐ下がる）\n"
        "\t\t\tD->SetDrive(bBack ? ThrO : (bGo ? ThrP : 0.f), bBack ? 0.f : FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), bBrkO, Of->Move->bBoosting);\n")
save(S, s)
commit()
print("OK e1 decoy back")
