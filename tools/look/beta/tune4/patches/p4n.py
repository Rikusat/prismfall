# -*- coding: utf-8 -*-
# tune4 の 2 つ目の追記: 網の監査 g の N-13（形 A の証拠）のための試しの口 xgear.CCRigDroneHuman（出荷の版に無い = Cfg は 0 を返す）。1 回だけ当てる台本
#   試合の秒 N から 15 秒ごとに、人の機体の敵のオペレーターの bot が、人の機体へ追尾ドローンを出す（規則のドローンと同じ作り = 狙われた本人の SeenBits 4 → 張り付き 2）
#   Tick には足さない（RigKill2Tick と同じ所 = 同じ種の一致を守る）・既定 0 = 何もしない
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import load, save, commit, ins_after, ins_before  # noqa: E402

n = "XGearCCCfg.h"
s = load(n)
s = ins_after(s, "float RigKill2LagSec();", [
    "float RigDroneHumanSec();           // 試しの口（tune4 の 2 つ目の追記・網の監査 g の N-13）: 敵のオペレーターの bot が人の機体へドローンを出し始める試合の秒（出荷の版 = 0）",
])
save(n, s)

n = "XGearCCCfg.cpp"
s = load(n)
s = ins_after(s, "float RigKill2LagSec() { return GXGearCCRigKill2Lag; }", [
    "static float GXGearCCRigDroneHuman = 0.f;",
    "static FAutoConsoleVariableRef CVarXGearCCRigDroneHuman(TEXT(\"xgear.CCRigDroneHuman\"), GXGearCCRigDroneHuman, TEXT(\"CC test rig (tune4 role sfx, net audit g N-13): from match second N, every 15 s an enemy operator bot sends a homing drone at the human pawn (target's owner-only SeenBits 4 then 2). 0 = off (default)\"), ECVF_Cheat);",
    "float RigDroneHumanSec() { return GXGearCCRigDroneHuman; }",
])
s = ins_after(s, "float RigKill2LagSec() { return 0.f; }", ["float RigDroneHumanSec() { return 0.f; }"])
save(n, s)

n = "XGearCCRules.h"
s = load(n)
s = ins_after(s, "void RigKill2Tick();   // 試しの口 xgear.CCRigKill2", [
    "void RigDroneTick();   // 試しの口 xgear.CCRigDroneHuman（tune4 の 2 つ目の追記・網の監査 g の N-13）",
    "float RigDroneNextT = -1.f;",
])
save(n, s)

n = "XGearCCRules.cpp"
s = load(n)
s = ins_after(s, "RigKill2Tick();   // tune4: 試しの口 xgear.CCRigKill2", [
    "RigDroneTick();   // tune4 の 2 つ目の追記: 試しの口 xgear.CCRigDroneHuman（同じ所 = Tick に足さない）",
])
s = ins_before(s, "// 試しの口 xgear.CCRigKill2 <秒>:", [
    "// 試しの口 xgear.CCRigDroneHuman <秒>（tune4 の 2 つ目の追記・網の監査 g の N-13 = 形 A でドローンに狙われた本人の知らせが届く証拠）:",
    "//   試合の秒 N から 15 秒ごとに、人の機体の敵のオペレーターの bot が人の機体へ追尾ドローンを出す（スキルのドローンと同じ欄 = Team・Owner0・Target・HP）",
    "FORCENOINLINE void UXGearCCRules::RigDroneTick()",
    "{",
    "\tconst float Sec = XGearCCCfg::RigDroneHumanSec();",
    "\tif (Sec <= 0.f || !InPlay()) { return; }",
    "\tconst float T = MatchT();",
    "\tif (T < Sec || T < RigDroneNextT) { return; }",
    "\tRigDroneNextT = T + 15.f;",
    "\tUWorld* W = GetWorld();",
    "\tAXGearCCPawn* Hu = nullptr;",
    "\tfor (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (It->IsPlayerControlled() && !It->bDead && !It->bIsDecoy) { Hu = *It; break; } }",
    "\tAXGearCCPawn* Op = nullptr;",
    "\tif (Hu) { for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->IsPlayerControlled() && !It->bDead && !It->bIsDecoy && It->RoleIdx == 3 && It->Team != Hu->Team) { Op = *It; break; } } }",
    "\tif (!Hu || !Op) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-RIG] t=%.2f ドローンを人の機体へ: %s\"), T, !Hu ? TEXT(\"人の機体が居ない\") : TEXT(\"敵のオペレーターの bot が居ない\")); return; }",
    "\tFActorSpawnParameters SP;",
    "\tSP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;",
    "\tif (AXGearCCDrone* Dr = W->SpawnActor<AXGearCCDrone>(AXGearCCDrone::StaticClass(), Op->GetActorLocation() + FVector(0.f, 0.f, 200.f), FRotator::ZeroRotator, SP))",
    "\t{",
    "\t\tDr->Team = int8(Op->Team);",
    "\t\tDr->Owner0 = Op;",
    "\t\tDr->Target = Hu;",
    "\t\tDr->HP = XGearCC::Skill::DroneHP;",
    "\t\tDrones.Add(Dr);",
    "\t\t++DronesSent;",
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RIG] t=%.2f ドローンを人の機体へ（%s → %s・%.1f m）\"), T, *Op->GetName(), *Hu->GetName(), float(FVector::Dist(Op->GetActorLocation(), Hu->GetActorLocation())) / 100.f);",
    "\t}",
    "}",
    "",
], rel=0)
save(n, s)
commit()
