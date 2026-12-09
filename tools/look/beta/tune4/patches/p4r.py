# -*- coding: utf-8 -*-
# tune4 監査 a 直-2・直-3 の再現のリグ（計器だけ・直しは別の差し込み）: xgear.CCRigKill2 <秒>（出荷の版に無い）=
#   試合の <秒> に、人の機体が同じ刻みに近い敵 2 機を倒す（本物の道 = ApplyDamage → Kill・ClientHit の知らせつき）→ 1.5 秒後にもう 1 機。
import tp

n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.rep(s, "bool RigPanelNoUndo() { return GXGearCCRigPanelNoUndo != 0; }\n",
    "bool RigPanelNoUndo() { return GXGearCCRigPanelNoUndo != 0; }\n"
    "static float GXGearCCRigKill2 = 0.f;\n"
    "static FAutoConsoleVariableRef CVarXGearCCRigKill2(TEXT(\"xgear.CCRigKill2\"), GXGearCCRigKill2, TEXT(\"CC test rig (tune4): at match second N the human pawn kills the 2 nearest enemies in the same tick (real damage path + hit notices), then 1 more 1.5 s later. Not in shipping builds.\"), ECVF_Cheat);\n"
    "float RigKill2Sec() { return GXGearCCRigKill2; }\n")
s = tp.rep(s, "bool RigPanelNoUndo() { return false; }\n", "bool RigPanelNoUndo() { return false; }\nfloat RigKill2Sec() { return 0.f; }\n")
tp.save(n, s)
n = "XGearCCCfg.h"
s = tp.load(n)
s = tp.ins_after(s, "bool RigPanelNoUndo();", ["float RigKill2Sec();                // 試しの口（tune4）: 人の機体が同じ刻みに 2 機を倒す試合の秒（出荷の版では 0）"])
tp.save(n, s)
n = "XGearCCRules.h"
s = tp.load(n)
s = tp.ins_after(s, "int32 TeamKillMaxN[2] = { 0, 0 };", ["int32 RigKill2Step = 0;", "void RigKill2Tick();   // 試しの口 xgear.CCRigKill2"])
tp.save(n, s)
n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "\tRigCapTick(Dt);   // p253r\n", "\tRigCapTick(Dt);   // p253r\n\tRigKill2Tick();    // tune4: 試しの口（出荷の版では何もしない）\n")
s = tp.rep(s, "// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破を数えて、味方だけに配る器へ知らせを書く（敵のチームには届かない）\n",
    "// 試しの口 xgear.CCRigKill2 <秒>: 人の機体が同じ刻みに近い敵 2 機を倒す（本物の道 = ApplyDamage → Kill・当たった知らせつき）→ 1.5 秒後にもう 1 機（監査 tune4_a 直-2・直-3 の再現）\n"
    "void UXGearCCRules::RigKill2Tick()\n"
    "{\n"
    "\tconst float Sec = XGearCCCfg::RigKill2Sec();\n"
    "\tif (Sec <= 0.f || RigKill2Step >= 2) { return; }\n"
    "\tconst float T = MatchT();\n"
    "\tif (T < Sec + (RigKill2Step == 1 ? 1.5f : 0.f)) { return; }\n"
    "\tAXGearCCPawn* H = nullptr;\n"
    "\tfor (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled()) { H = P; break; } } }\n"
    "\tconst int32 Want = (RigKill2Step == 0) ? 2 : 1;\n"
    "\t++RigKill2Step;\n"
    "\tif (!H) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-RIG] t=%.2f xgear.CCRigKill2: 人の機体が無い\"), T); return; }\n"
    "\tTArray<AXGearCCPawn*> Fo;\n"
    "\tfor (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->Team != H->Team && !P->bDead && P->MaxHP > 0.f) { Fo.Add(P); } } }\n"
    "\tconst FVector Hp = H->GetActorLocation();\n"
    "\tFo.Sort([&](const AXGearCCPawn& A, const AXGearCCPawn& B) { return FVector::DistSquared(A.GetActorLocation(), Hp) < FVector::DistSquared(B.GetActorLocation(), Hp); });\n"
    "\tint32 Done = 0;\n"
    "\tfor (int32 i = 0; i < Want && i < Fo.Num(); ++i)\n"
    "\t{\n"
    "\t\tconst float Dm = ApplyDamage(Fo[i], 100000.f, H, TEXT(\"リグ\"));\n"
    "\t\tH->ClientHit(Fo[i], Dm, Fo[i]->bDead);\n"
    "\t\tif (Fo[i]->bDead) { ++Done; }\n"
    "\t}\n"
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RIG] t=%.2f xgear.CCRigKill2: 人の機体 %s（チーム %d）が同じ刻みに倒した %d 機（狙った %d・生きていた敵 %d）\"), T, *H->GetName(), H->Team, Done, Want, Fo.Num());\n"
    "}\n\n"
    "// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破を数えて、味方だけに配る器へ知らせを書く（敵のチームには届かない）\n")
tp.save(n, s)
tp.commit()
print("p4r OK")
