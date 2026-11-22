# -*- coding: utf-8 -*-
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCGameMode.cpp"
raw = open(p, "rb").read(); crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "\telse if (What.StartsWith(TEXT(\"wall:\")))\n"
b = ("\telse if (What.StartsWith(TEXT(\"infront:\")))\n"
     "\t{\n"
     "\t\t// p231b: infront:foe:<m> = 敵を「自機 → 味方」の線の上・自機から <m> m の所へ（隠れた味方の手前に敵 = 影が敵を塗らないかの枚）。infront:ally:<m> は逆\n"
     "\t\tTArray<FString> Fd;\n"
     "\t\tWhat.ParseIntoArray(Fd, TEXT(\":\"), true);\n"
     "\t\tAXGearCCPawn* Mv = (Fd.Num() >= 2 && Fd[1] == TEXT(\"ally\")) ? Ally : Foe;\n"
     "\t\tAXGearCCPawn* Tg = (Mv == Ally) ? Foe : Ally;\n"
     "\t\tconst float Dm = (Fd.Num() >= 3) ? FCString::Atof(*Fd[2]) : 7.f;\n"
     "\t\tif (Mv && Tg)\n"
     "\t\t{\n"
     "\t\t\tconst FVector Dv = (Tg->GetActorLocation() - Me->GetActorLocation()).GetSafeNormal2D();\n"
     "\t\t\tPut(Mv, float(FVector::DotProduct(Dv, Fw)) * Dm, float(FVector::DotProduct(Dv, Rt)) * Dm);\n"
     "\t\t}\n"
     "\t}\n")
assert s.count(a) == 1
s = s.replace(a, b + a)
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p231b ok")
