# -*- coding: utf-8 -*-
"""p134 — 段 5 波 3 の直し（1 本目のラン w3_a の名指し）:
   ① 橋の葉の上で動けなくなる（(92, 60) 高さ 12 m に 2 機 × 6 回）= 葉は根元（高さ 0）から先（高さ 21 m）へ上る坂。「高さ 10 m 未満 = 地上」と読んで、
      上りかけの機体の道を取り直し → 根元へ引き返す道を持ったまま葉の上で向きを変えた。→ 目が「葉の上に居る」を写しに書く（足跡の内 + 葉の面の高さ）・葉の上では目的と道を変えない。
   ② 同じフレームに 2 機が同じ余ったロールへ乗り換え、片方がもう片方を押し出した（4 回の乗り換えが連なった）→ 回す役が「いま味方が使っていない」を確かめてから口へ渡す・チームごとに 45 秒 空ける。
   py -3 -X utf8 tools/look/cc_final/p134_bots_leaf_swap.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def patch(name, reps):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in reps:
        if s.count(a) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:70]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


def main():
    if "bOnLeaf" in io.open(os.path.join(X, "XGearCCBot.h"), encoding="utf-8").read():
        print("もう当たっている")
        return 0
    patch("XGearCCBot.h", [
        ("\t\tbool bInOwnBase = false, bInCore = false;\n",
         "\t\tbool bInOwnBase = false, bInCore = false;\n\t\tbool bOnLeaf = false;                   // 倒れた橋の葉の上に居る（足跡の内・葉の面の高さ）\n"),
        ("\tint32 RoleSwaps = 0, RoleSwapCarried = 0;\n", "\tint32 RoleSwaps = 0, RoleSwapCarried = 0, RoleSwapHeld = 0;\n\tfloat LastSwapT[2] = { -1000.f, -1000.f };\n"),
    ])
    patch("XGearCCBotEye.cpp", [
        ("\tif (C.Rules)\n\t{\n\t\tOut.bInCore = C.Rules->InCoreOf(Me);\n",
         "\t{\n"
         "\t\t// 橋の葉の上: 足跡の内で、葉の面（下面 + 厚み）の高さに居る\n"
         "\t\tint32 Bi = -1; float Along = 0.f;\n"
         "\t\tif (!Out.bFlying && XGearCCExt::InBridgeFall(FVector2D(L.X, L.Y), 0.f, &Bi, nullptr, &Along) && Bi >= 0)\n"
         "\t\t{\n"
         "\t\t\tconst float LeafZ = XGearCCExt::BridgeLeafZCm(Bi, Along, -1.f);\n"
         "\t\t\tOut.bOnLeaf = (float(L.Z) > LeafZ - 50.f) && (float(L.Z) < LeafZ + 500.f) && XGearCCExt::BridgeUpFrac(Bi) < 0.02f;\n"
         "\t\t}\n"
         "\t}\n"
         "\tif (C.Rules)\n\t{\n\t\tOut.bInCore = C.Rules->InCoreOf(Me);\n"),
    ])
    patch("XGearCCBotBrain.cpp", [
        ("\tM.DecideT -= Dt;\n\tif (M.DecideT <= 0.f)\n\t{\n",
         "\tM.DecideT -= Dt;\n\tif (M.DecideT <= 0.f && !(Me.bOnLeaf && M.Path.Num() > 0))   // 葉の上では目的を変えない（引き返せない一方通行）\n\t{\n"),
        ("\t\tif (Nav && (bGoalMoved || M.RepathT <= 0.f || bNeedBridge != M.bPathBridge) && Me.Z < 10.f)\n",
         "\t\tif (Nav && (bGoalMoved || M.RepathT <= 0.f || bNeedBridge != M.bPathBridge) && !Me.bOnLeaf && Me.Z < 12.f)\n"),
        ("\t\tif (bEnd) { To = Goal; }\n\t\tDriveTo(Me, To, Out, Err);\n",
         "\t\tif (bEnd && !Me.bOnLeaf) { To = Goal; }\n\t\tDriveTo(Me, To, Out, Err);\n"),
    ])
    patch("XGearCCBots.cpp", [
        ("\t\tif (B.Cmd.WantRole >= 0)\n\t\t{\n",
         "\t\tif (B.Cmd.WantRole >= 0)\n\t\t{\n"
         "\t\t\t// 🔴 口へ渡す前に: いま味方（分身でない）がそのロールを使っていない事・チームの前の乗り換えから 45 秒 空いている事（同じフレームの 2 機が押し出し合わない）\n"
         "\t\t\tbool bUsedNow = false;\n"
         "\t\t\tfor (const FBot& Ob : Bots) { const AXGearCCPawn* Op = Ob.P.Get(); if (Op && Op != P && Op->Team == P->Team && Op->RoleIdx == B.Cmd.WantRole) { bUsedNow = true; } }\n"
         "\t\t\tfor (int32 hi = 0; hi < Rules->NumHomes(); ++hi) { const AXGearCCPawn* Hp = Rules->HomePawn(hi); if (Hp && Hp != P && Hp->Team == P->Team && Hp->RoleIdx == B.Cmd.WantRole) { bUsedNow = true; } }\n"
         "\t\t\tconst int32 Tm = FMath::Clamp(P->Team, 0, 1);\n"
         "\t\t\tif (bUsedNow || C.Now - LastSwapT[Tm] < 45.f)\n"
         "\t\t\t{\n"
         "\t\t\t\t++RoleSwapHeld;\n"
         "\t\t\t\tB.Mem.bSwapped = false; B.Mem.DeathsAtSwap = B.View.Me.Deaths - B.Mem.SwapDeaths + 1;   // 次に倒されたときにもう一度\n"
         "\t\t\t\tB.Cmd.WantRole = -1;\n"
         "\t\t\t}\n"
         "\t\t}\n"
         "\t\tif (B.Cmd.WantRole >= 0)\n\t\t{\n"
         "\t\t\tLastSwapT[FMath::Clamp(P->Team, 0, 1)] = C.Now;\n"),
        ("bot の乗り換え %d 回・うち再使用が残っていて持ち越した %d 回・修理点で戻した HP %.0f\"), RoleSwaps, RoleSwapCarried, Rules->RepairHealed);",
         "bot の乗り換え %d 回・うち再使用が残っていて持ち越した %d 回・見送った %d 回（味方が使っている・チームの前の乗り換えから 45 秒 未満）・修理点で戻した HP %.0f\"), RoleSwaps, RoleSwapCarried, RoleSwapHeld, Rules->RepairHealed);"),
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
