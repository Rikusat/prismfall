# -*- coding: utf-8 -*-
# tune9 段 2: 台本 42 の 2 回目 = 場面の長さ・始まり・場面ごとの舵と W / Space を口で（スタンドアロンの 1 本目 = 葉の上へ置くと床を見つけられず空洞へ落ちた
#   → 外環の地面（橋の付け根の外）から葉を登って採取台へ = 長い場面が要る）。口 = xgear.CCScript42P「舵の始まり,舵の刻み,場面の長さ,始まり」・
#   xgear.CCScript42S「場面ごとの舵」・xgear.CCScript42M「場面ごとの 0 = W / 1 = Space」（場面の数 = S の数・最大 16）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCSimStat.cpp")
a = s.index("	if (Mode == 42)" + NL)
b = s.index("	if (Mode == 43)" + NL)
assert a < b
new42 = (T + "if (Mode == 42)" + NL
         + T + "{" + NL
         + T + T + "// 🔴 段 2 の 2 回目: 場面 k = 始まり + 長さ × k: +0〜119 ブレーキ（置き直しの窓）/ +120〜長さ−121 W か Space（場面ごと）・+120+P0 から P1 刻みだけ舵（場面ごと）/ 終わりの 120 刻み ブレーキ" + NL
         + T + T + "TArray<FString> Ps, Ss, Ms; GXGearCCScript42P.ParseIntoArray(Ps, TEXT(\",\"), true); GXGearCCScript42S.ParseIntoArray(Ss, TEXT(\",\"), true); GXGearCCScript42M.ParseIntoArray(Ms, TEXT(\",\"), true);" + NL
         + T + T + "const int64 P0 = Ps.IsValidIndex(0) ? FCString::Atoi64(*Ps[0]) : 1100, P1 = Ps.IsValidIndex(1) ? FCString::Atoi64(*Ps[1]) : 40;" + NL
         + T + T + "const int64 Len = FMath::Max<int64>(360, Ps.IsValidIndex(2) ? FCString::Atoi64(*Ps[2]) : 1800), Base = Ps.IsValidIndex(3) ? FCString::Atoi64(*Ps[3]) : 600;" + NL
         + T + T + "const int32 NSc = FMath::Min(Ss.Num(), 16);" + NL
         + T + T + "if (R < Base || R >= Base + Len * NSc) { return; }" + NL
         + T + T + "const int32 K = int32((R - Base) / Len); const int64 O = (R - Base) % Len;" + NL
         + T + T + "if (O < 120 || O >= Len - 120) { return; }" + NL
         + T + T + "bBrake = false;" + NL
         + T + T + "if (Ms.IsValidIndex(K) && FCString::Atoi(*Ms[K]) == 1) { bBoost = true; } else { Thr = 1.f; }" + NL
         + T + T + "if (O >= 120 + P0 && O < 120 + P0 + P1) { Steer = FCString::Atof(*Ss[K]); }" + NL
         + T + T + "return;" + NL
         + T + "}" + NL)
s = s[:a] + new42 + s[b:]
s = tp.rep(s, "static FString GXGearCCScript42P = TEXT(\"300,60,1.0\");" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCScript42P(TEXT(\"xgear.CCScript42P\"), GXGearCCScript42P, TEXT(\"CC tune9 段 2 の台本 42（落とし口の縁）: 真っ直ぐの刻み,舵の刻み,舵の強さ（既定 300,60,1.0）= 場面の頭から 120 + 1 つ目の刻みで、2 つ目の刻みの間だけ舵\"), ECVF_Cheat);",
           "static FString GXGearCCScript42P = TEXT(\"1100,40,1800,600\"), GXGearCCScript42S = TEXT(\"0,0,0,0,0,0,0,0\"), GXGearCCScript42M = TEXT(\"0,1,0,1,0,1,0,1\");" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCScript42P(TEXT(\"xgear.CCScript42P\"), GXGearCCScript42P, TEXT(\"CC tune9 段 2 の台本 42（落とし口の縁）: 舵の始まり（場面の頭 + 120 から）,舵の刻み,場面の長さ,始まりの刻み（既定 1100,40,1800,600）\"), ECVF_Cheat);" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCScript42S(TEXT(\"xgear.CCScript42S\"), GXGearCCScript42S, TEXT(\"CC tune9 段 2 の台本 42: 場面ごとの舵（, 区切り・場面の数 = この数・最大 16）\"), ECVF_Cheat);" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCScript42M(TEXT(\"xgear.CCScript42M\"), GXGearCCScript42M, TEXT(\"CC tune9 段 2 の台本 42: 場面ごとの 0 = W / 1 = Space\"), ECVF_Cheat);")
tp.save("XGearCCSimStat.cpp", s)
tp.commit()
