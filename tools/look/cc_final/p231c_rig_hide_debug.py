# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCGameMode.cpp"
raw = open(p, "rb").read(); crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)
rep("\t\tbool bFound = false;\n\t\tfloat BestF = 0.f, BestR = 0.f;\n", "\t\tbool bFound = false;\n\t\tfloat BestF = 0.f, BestR = 0.f;\n\t\tint32 NCand = 0, NFloorOk = 0, NAnyBlock = 0, MaxBlock = 0;\n\t\tFString AnyB;\n")
rep("\t\t\t\tFHitResult Hf;\n\t\t\t\tif (!GetWorld()->LineTraceSingleByObjectType(Hf, P0 + FVector(0.f, 0.f, 300.f), P0 - FVector(0.f, 0.f, 600.f), ObjH, Qh)) { continue; }\n",
    "\t\t\t\tFHitResult Hf;\n\t\t\t\t++NCand;\n\t\t\t\tif (!GetWorld()->LineTraceSingleByObjectType(Hf, P0 + FVector(0.f, 0.f, 300.f), P0 - FVector(0.f, 0.f, 600.f), ObjH, Qh)) { continue; }\n")
rep("\t\t\t\tint32 NBlock = 0;\n\t\t\t\tFString B1;\n", "\t\t\t\t++NFloorOk;\n\t\t\t\tint32 NBlock = 0;\n\t\t\t\tFString B1;\n")
rep("\t\t\t\tif (NBlock == 3) { bFound = true; BestF = Fm; BestR = Rm; Blocker = B1; break; }\n",
    "\t\t\t\tif (NBlock > 0) { ++NAnyBlock; AnyB = B1; }\n\t\t\t\tMaxBlock = FMath::Max(MaxBlock, NBlock);\n\t\t\t\tif (NBlock == 3) { bFound = true; BestF = Fm; BestR = Rm; Blocker = B1; break; }\n")
rep("\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ %s: %s（前 %.0f m・右 %.0f m・塞ぐ物 %s）\"), *What, bFound ? TEXT(\"置いた\") : TEXT(\"🔴 塞がれる所が見つからない\"), BestF, BestR, *Blocker);\n",
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ %s: %s（前 %.0f m・右 %.0f m・塞ぐ物 %s）｜ 候補 %d・床の在る %d・1 本でも塞がれた %d（%s）・塞がれた本数の最大 %d ｜ カメラ (%.0f, %.0f, %.0f)・自機 (%.0f, %.0f, %.0f)\"), *What, bFound ? TEXT(\"置いた\") : TEXT(\"🔴 塞がれる所が見つからない\"), BestF, BestR, *Blocker,\n"
    "\t\t       NCand, NFloorOk, NAnyBlock, *AnyB, MaxBlock, CamL.X, CamL.Y, CamL.Z, Me->GetActorLocation().X, Me->GetActorLocation().Y, Me->GetActorLocation().Z);\n")
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("ok")
