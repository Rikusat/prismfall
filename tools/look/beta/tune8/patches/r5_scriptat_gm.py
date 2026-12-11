# -*- coding: utf-8 -*-
# tune8 3 回目: 証人のリグ xgear.CCScriptAt を、サーバーの側で台本を始める所（GameMode）にも入れる（r4 は手元の自機の台本の始めだけだった = サーバーだけのランでは通らなかった）。出荷の版に無い。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL
s = tp.load("XGearCCGameMode.cpp")
a = T * 2 + "else if (SP && SP->Move && SP->Move->SimSteps >= 600) { LastScript = XGearCCSimStat::ScriptMode(); SP->Move->BeginScript(); }"
assert s.count(a) == 1, s.count(a)
b = (T * 2 + "else if (SP && SP->Move && SP->Move->SimSteps >= 600)" + NL
     + T * 2 + "{" + NL
     + T * 3 + "LastScript = XGearCCSimStat::ScriptMode();" + NL
     + "#if !UE_BUILD_SHIPPING" + NL
     + T * 3 + "{" + NL
     + T * 4 + "// 🔴 tune8 3 回目の証人のリグ: 台本を決めた点から始める（xgear.CCScriptAt \"x:y:向き\"・空 = 前のまま）" + NL
     + T * 4 + "const IConsoleVariable* CvAt = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCScriptAt\"));" + NL
     + T * 4 + "TArray<FString> Fa; (CvAt ? CvAt->GetString() : FString()).ParseIntoArray(Fa, TEXT(\":\"), true);" + NL
     + T * 4 + "if (Fa.Num() >= 3)" + NL
     + T * 4 + "{" + NL
     + T * 5 + "SP->PlaceAt(FVector2D(FCString::Atof(*Fa[0]), FCString::Atof(*Fa[1])), FCString::Atof(*Fa[2]));" + NL
     + T * 5 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-SCRIPT-AT] %s を台本の始めに (%s, %s) 向き %s° へ置いた（チーム %d）\"), *SP->GetName(), *Fa[0], *Fa[1], *Fa[2], int32(SP->Team));" + NL
     + T * 4 + "}" + NL
     + T * 3 + "}" + NL
     + "#endif" + NL
     + T * 3 + "SP->Move->BeginScript();" + NL
     + T * 2 + "}")
s = s.replace(a, b)
tp.save("XGearCCGameMode.cpp", s)
tp.commit()
print("r5 ok")
