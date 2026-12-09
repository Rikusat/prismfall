# -*- coding: utf-8 -*-
# tune4 監査 c の残り（リグと道具だけ・音の鳴り方の枝は変えない）:
#   判-5 コマをまたぐ順: 差の ms の計器は 0 しか読んだ事が無い → リグ xgear.CCRigKill2Lag <秒>（出荷の版に無い）=
#     リグの段 1（人の機体の 1 機）で、+N = 撃破の知らせを N 秒 後に送る（チームの知らせが先）/ −N = 撃破の知らせを先に送り、撃破（チームの知らせ）を N 秒 後に。
#   軽-c2: リグの段 4 は人の機体が復帰してから（「生きている自分」で、味方名義のまとまりに自分の撃破が入っている形）
#   軽-c3: 網の道具の常設の陰性対照に KillCall の書き込み 2 つ（裸の代入・前置きの ++）
import io
import tp

n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.rep(s, "float RigKill2Sec() { return GXGearCCRigKill2; }\n",
    "float RigKill2Sec() { return GXGearCCRigKill2; }\n"
    "static float GXGearCCRigKill2Lag = 0.f;\n"
    "static FAutoConsoleVariableRef CVarXGearCCRigKill2Lag(TEXT(\"xgear.CCRigKill2Lag\"), GXGearCCRigKill2Lag, TEXT(\"CC test rig (tune4, with xgear.CCRigKill2): in rig step 1, +N = send the kill notice N seconds AFTER the kill (team call arrives first) / -N = send the kill notice first and do the kill N seconds later. Not in shipping builds.\"), ECVF_Cheat);\n"
    "float RigKill2LagSec() { return GXGearCCRigKill2Lag; }\n")
s = tp.rep(s, "float RigKill2Sec() { return 0.f; }\n", "float RigKill2Sec() { return 0.f; }\nfloat RigKill2LagSec() { return 0.f; }\n")
tp.save(n, s)
n = "XGearCCCfg.h"
s = tp.load(n)
s = tp.ins_after(s, "float RigKill2Sec();", ["float RigKill2LagSec();             // 試しの口（tune4）: リグの段 1 の撃破の知らせをずらす秒（+ = 後に・− = 先に。出荷の版では 0）"])
tp.save(n, s)
n = "XGearCCRules.h"
s = tp.load(n)
s = tp.ins_after(s, "int32 RigKill2Step = 0;", ["float RigLateAt = -1.f; bool bRigLateIsKill = false; TWeakObjectPtr<AXGearCCPawn> RigLateTgt, RigLateBy;   // 試しの口 xgear.CCRigKill2Lag: 後から送る撃破の知らせ / 後からの撃破"])
tp.save(n, s)
n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "\tif (Sec <= 0.f || RigKill2Step >= 5) { return; }\n\tconst float T = MatchT();\n",
    "\tif (Sec <= 0.f) { return; }\n"
    "\tconst float T = MatchT();\n"
    "\tif (RigLateAt >= 0.f && T >= RigLateAt)\n"
    "\t{\n"
    "\t\t// xgear.CCRigKill2Lag: 後から送る撃破の知らせ / 後からの撃破\n"
    "\t\tRigLateAt = -1.f;\n"
    "\t\tAXGearCCPawn* Tg = RigLateTgt.Get(); AXGearCCPawn* Bh = RigLateBy.Get();\n"
    "\t\tif (Tg && Bh)\n"
    "\t\t{\n"
    "\t\t\tif (bRigLateIsKill) { if (!Tg->bDead) { Kill(Tg, Bh, TEXT(\"リグ\")); } }\n"
    "\t\t\telse { Bh->ClientHit(Tg, 1.f, true); }\n"
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RIG] t=%.2f xgear.CCRigKill2Lag: %s（%s → %s・倒れている %d）\"), T, bRigLateIsKill ? TEXT(\"後からの撃破\") : TEXT(\"後から送った撃破の知らせ\"), *Bh->GetName(), *Tg->GetName(), Tg->bDead ? 1 : 0);\n"
    "\t\t}\n"
    "\t}\n"
    "\tif (RigKill2Step >= 5) { return; }\n")
s = tp.rep(s, "\tif (Fo.Num() < Want || (RigKill2Step >= 3 && !Al)) { return; }", "\tif (Fo.Num() < Want || (RigKill2Step >= 3 && !Al) || (RigKill2Step == 4 && H->bDead)) { return; }")
s = tp.rep(s, "（敵が 2 機 復帰してから）に 人の機体 → 味方の bot の順で", "（敵が 2 機・人の機体が復帰してから）に 人の機体 → 味方の bot の順で")
s = tp.rep(s,
    "\t\tKill(Fo[i], By, TEXT(\"リグ\"));\n\t\tBy->ClientHit(Fo[i], 1.f, Fo[i]->bDead);\n\t\tif (Fo[i]->bDead) { ++Done; }\n",
    "\t\tconst float Lag = (Step == 1) ? XGearCCCfg::RigKill2LagSec() : 0.f;\n"
    "\t\tif (Lag > 0.f) { Kill(Fo[i], By, TEXT(\"リグ\")); RigLateAt = T + Lag; bRigLateIsKill = false; RigLateTgt = Fo[i]; RigLateBy = By; }            // 撃破の知らせを後に（チームの知らせが先に届く）\n"
    "\t\telse if (Lag < 0.f) { By->ClientHit(Fo[i], 1.f, true); RigLateAt = T - Lag; bRigLateIsKill = true; RigLateTgt = Fo[i]; RigLateBy = By; ++Done; continue; }   // 撃破の知らせを先に（撃破 = チームの知らせは後）\n"
    "\t\telse { Kill(Fo[i], By, TEXT(\"リグ\")); By->ClientHit(Fo[i], 1.f, Fo[i]->bDead); }\n"
    "\t\tif (Fo[i]->bDead) { ++Done; }\n")
tp.save(n, s)
tp.commit()

# ---- 網の道具: 常設の陰性対照に KillCall の書き込み 2 つ ----
p = "tools/net/xgear_net_audit.py"
t = io.open(p, encoding="utf-8", newline="").read()
a = "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"" + chr(92) + "nstatic void _T19(AXGearCCGameState* G) { G->KillFeed.Reset(); }" + chr(92) + "n\"),"
assert t.count(a) == 1, t.count(a)
nl = "\r\n" if "\r\n" in t else "\n"
add = ("            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"" + chr(92) + "nstatic void _T35(AXGearCCTeamState* K) { K->KillCall.N = 0; }" + chr(92) + "n\"),   # 🔴 tune4: チームの撃破の知らせを手元が書く" + nl +
       "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"" + chr(92) + "nstatic void _T36(AXGearCCTeamState* K) { ++K->KillCall.Seq; }" + chr(92) + "n\"),   # 🔴 tune4: 前置きの ++" + nl)
t = t.replace(a, add + a)
io.open(p, "w", encoding="utf-8", newline="").write(t)
print("p4e OK")
