# -*- coding: utf-8 -*-
# C-2P 段 1: xgear.CCSlopeFrom の定義・坂の周回の始めに降下の数を 0 へ
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCGameMode.cpp"
s = io.open(p, encoding="utf-8", newline="").read()
old = "static float GXGearCCSlopeSec = 180.f;\n"
assert s.count(old) == 1
s = s.replace(old, "static int32 GXGearCCSlopeFrom = 0;\n"
              "static FAutoConsoleVariableRef CVarXGearCCSlopeFrom(TEXT(\"xgear.CCSlopeFrom\"), GXGearCCSlopeFrom,\n"
              "\tTEXT(\"CC 坂の周回（段 10）: 載せ始める周回の番号（周回の道が機体の数より多い盤面で、残りの周回を別のランで走る・既定 0）\"));\n" + old)
# TickSlopeRig の始めの ResetSlopeStats（TickEdgeRig の後ろに在る方 = 2 つ目）に降下の数のリセットを足す
key = "\t\t\tP->ResetSlopeStats();\n\t\t\tP->FallZM = FallZM;\n\t\t\tP->bSlopeStatsOn = true;\n\t\t\tSlopeLoop.Add(Li);\n"
assert s.count(key) == 1
s = s.replace(key, "\t\t\tP->ResetSlopeStats();\n\t\t\tP->Move->DropCount = 0;\n\t\t\tP->FallZM = FallZM;\n\t\t\tP->bSlopeStatsOn = true;\n\t\t\tSlopeLoop.Add(Li);\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok small")
