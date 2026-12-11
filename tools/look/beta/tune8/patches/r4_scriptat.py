# -*- coding: utf-8 -*-
# tune8 3 回目（監査の「判断できない 1」の証人）: 決まった入力の台本（xgear.CCScript = 入力を刻みの番号だけで決める）を、決めた点から始める口（出荷の版に無い）。
#   xgear.CCScriptAt "x:y:向き"（盤面の座標 m・向き °）= 台本を始める刻みに、その機体をそこへ置く。空 = 前のまま。
#   使い道 = 敵の拠点の区画の円へ決まった入力で突っ込ませ、[CC-SCRIPT] の行（位置 0.001 cm）を「区画の所の 1 行を外したビルド」と比べる。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL
s = tp.load("XGearCCPawn.cpp")
a = (T * 3 + "bNetScriptOn = true;" + NL + T * 3 + "Move->bScript = true;" + NL + T * 3 + "Move->ScriptStep0 = Move->SimSteps;")
assert s.count(a) == 1, s.count(a)
b = (T * 3 + "bNetScriptOn = true;" + NL
     + "#if !UE_BUILD_SHIPPING" + NL
     + T * 3 + "{" + NL
     + T * 4 + "// 🔴 tune8 3 回目の証人のリグ: 台本を決めた点から始める（xgear.CCScriptAt \"x:y:向き\"・空 = 前のまま）" + NL
     + T * 4 + "static const auto* CvAt = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCScriptAt\"));" + NL
     + T * 4 + "const FString At = CvAt ? CvAt->GetString() : FString();" + NL
     + T * 4 + "TArray<FString> Fa; At.ParseIntoArray(Fa, TEXT(\":\"), true);" + NL
     + T * 4 + "if (Fa.Num() >= 3)" + NL
     + T * 4 + "{" + NL
     + T * 5 + "PlaceAt(FVector2D(FCString::Atof(*Fa[0]), FCString::Atof(*Fa[1])), FCString::Atof(*Fa[2]));" + NL
     + T * 5 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-SCRIPT-AT] %s を台本の始めに (%s, %s) 向き %s° へ置いた\"), *GetName(), *Fa[0], *Fa[1], *Fa[2]);" + NL
     + T * 4 + "}" + NL
     + T * 3 + "}" + NL
     + "#endif" + NL
     + T * 3 + "Move->bScript = true;" + NL + T * 3 + "Move->ScriptStep0 = Move->SimSteps;")
s = s.replace(a, b)
a = "static int32 GXGearCCProtoMode = -1;"
assert s.count(a) == 1
s = s.replace(a, "#if !UE_BUILD_SHIPPING" + NL + "static TAutoConsoleVariable<FString> CVarXGearCCScriptAt(TEXT(\"xgear.CCScriptAt\"), TEXT(\"\"), TEXT(\"CC 証人のリグ（tune8 3 回目）: 決まった入力の台本（xgear.CCScript）を始める刻みに、その機体を置く点 = x:y:向き（盤面の m と °・空 = 置かない）\"));" + NL + "#endif" + NL + a)
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("r4 ok")
