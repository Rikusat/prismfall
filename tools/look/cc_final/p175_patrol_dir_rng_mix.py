# -*- coding: utf-8 -*-
"""p175 — 赤（北）の有利の名指しと直し（段 7・Ric 2026-11-21）。
   読み（測った物 = REPORT_stage7.md §5）:
     ・出撃の側を入れ替えた束 = 点が鏡で文字まで同じ（10 / 10）= 有利はチームの番号（色）に付かない
     ・bot の並びの番号を 2 機ずつ入れ替えた束 = サブ拠点の取り返しの割合が南北で入れ替わった = 有利は「並びの番号の偶奇」に付く
     ・並びの番号は出撃点の並び（A・B・A・B…）= 偶数 = チーム A・奇数 = チーム B
   番号の偶奇で決めていた物 2 つ:
   A. 巡回の輪（コアの内部・サブ拠点）を回る向き = (Slot & 1) → チーム A は全機が同じ向き・チーム B は全機が逆向き（機体ごとに散らすつもりの決めが、チームごとの決めになっていた）。
      直し = チームの中の並び（0〜3）の偶奇 = どちらのチームも 2 機ずつ。切り替え xgear.CCBotPatrolDir（1 = 既定 / 0 = 前の作り / 2 = 前の作りの逆 = 試し）。
   B. 個性の乱数の種 = Seed·7919 + Slot·104729 + 17 を、そのまま線形合同法の種にしていた → 番号が 1 進むと 1 回目の乱数が −0.052 ずつ・2 回目が 0.499 ずつ…と等差で並ぶ
      （例: 2 回目の乱数は チーム A の 4 機が全部同じ値・チーム B は全部 + 0.5。コアの重みは 200 種のうち 161 種でチーム A の平均の方が高い）。
      直し = 種と番号を混ぜてから種にする（32 ビットの混ぜ）。切り替え xgear.CCBotRngMix（1 = 既定 / 0 = 前の作り）。
   🔴 どちらも bot の頭の入力だけ（規則・網・人の操作は変えない）。同じ種の結果は前のビルドと変わる = 段 5 の証拠は取り直す。
   py -3 -X utf8 tools/look/cc_final/p175_patrol_dir_rng_mix.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(name):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
    return s.replace(a, b)


def main():
    jobs = []
    p, crlf, s = load("XGearCCBot.h")
    if "PatrolSlot" in s:
        print("もう当たっている")
        return 0
    s = rep(s, "\t\tint32 OrbitIdx = 0, NoPathN = 0;\n",
            "\t\tint32 OrbitIdx = 0, NoPathN = 0;\n"
            "\t\tint32 PatrolSlot = 0;                   // 🔴 段 7: 巡回の輪を回る向きを決める番号（偶奇）。回す役が入れる = 既定はチームの中の並び（どちらのチームも 2 機ずつ）\n", "Bot.h")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCBotBrain.cpp")
    n = "Brain.cpp"
    s = rep(s, "Goal = PatrolGoal(Nav->SubRing[Si], M.OrbitIdx, Me.Slot, Me.Pos, 0, Me.Pos, bNew);",
            "Goal = PatrolGoal(Nav->SubRing[Si], M.OrbitIdx, M.PatrolSlot, Me.Pos, 0, Me.Pos, bNew);   // 🔴 段 7: 向き = チームの中の並びの偶奇（前 = 並びの番号 = チームごとに全機同じ向き）", n)
    s = rep(s, "Goal = PatrolGoal(bIn ? Nav->CoreRingIn : Nav->CoreRingOut, M.OrbitIdx, Me.Slot, Me.Pos, Prefer, PrefRef, bNew);",
            "Goal = PatrolGoal(bIn ? Nav->CoreRingIn : Nav->CoreRingOut, M.OrbitIdx, M.PatrolSlot, Me.Pos, Prefer, PrefRef, bNew);", n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCBots.cpp")
    n = "Bots.cpp"
    s = rep(s, "static int32 GXGearCCBotSlotFlip = 0;\n",
            "// 🔴 段 7（赤の有利の名指し）: 並びの番号（出撃点の並び = A・B・A・B…）の偶奇で決めていた 2 つを、チームに依らない形へ\n"
            "static int32 GXGearCCBotPatrolDir = 1;\n"
            "static FAutoConsoleVariableRef CVarXGearCCBotPatrolDir(TEXT(\"xgear.CCBotPatrolDir\"), GXGearCCBotPatrolDir,\n"
            "\tTEXT(\"CC bot: 巡回の輪を回る向きの決め方。1 = 既定 = チームの中の並びの偶奇（どちらのチームも 2 機ずつ）/ 0 = 前の作り = 並びの番号の偶奇（チーム A は全機同じ向き・B は逆）/ 2 = 前の作りの逆（試し）\"));\n"
            "static int32 GXGearCCBotRngMix = 1;\n"
            "static FAutoConsoleVariableRef CVarXGearCCBotRngMix(TEXT(\"xgear.CCBotRngMix\"), GXGearCCBotRngMix,\n"
            "\tTEXT(\"CC bot: 個性の乱数の種の作り。1 = 既定 = 種と並びの番号を混ぜてから種にする / 0 = 前の作り = 足し算のまま（番号ごとの乱数が等差で並ぶ = チームの間で個性が系統的にずれる）\"));\n"
            "static int32 GXGearCCBotSlotFlip = 0;\n", n)
    s = rep(s, "\t\tB.Mem.Rng.Initialize(int32((uint32(Seed) * 7919u + uint32(Slot) * 104729u + 17u) & 0x7FFFFFFFu));   // 符号なしで計算（大きい種で int32 を越えない）\n",
            "\t\tif (GXGearCCBotRngMix != 0)\n"
            "\t\t{\n"
            "\t\t\t// 🔴 段 7: 種と番号を混ぜる（32 ビットの混ぜ = murmur3 の仕上げ）。前の作りは番号の倍数を足すだけ = 線形合同法の出力が番号で等差に並んだ\n"
            "\t\t\tuint32 H = (uint32(Seed) * 0x9E3779B1u) ^ ((uint32(Slot) + 0x7F4A7C15u) * 0x85EBCA6Bu);\n"
            "\t\t\tH ^= H >> 16; H *= 0x85EBCA6Bu; H ^= H >> 13; H *= 0xC2B2AE35u; H ^= H >> 16;\n"
            "\t\t\tB.Mem.Rng.Initialize(int32(H & 0x7FFFFFFFu));\n"
            "\t\t}\n"
            "\t\telse\n"
            "\t\t{\n"
            "\t\t\tB.Mem.Rng.Initialize(int32((uint32(Seed) * 7919u + uint32(Slot) * 104729u + 17u) & 0x7FFFFFFFu));   // 前の作り（符号なしで計算 = 大きい種で int32 を越えない）\n"
            "\t\t}\n"
            "\t\t{\n"
            "\t\t\t// 🔴 段 7: 巡回の向きの番号。チームの中の並び = 先に付けた同じチームの bot の数\n"
            "\t\t\tint32 TeamIdx = 0;\n"
            "\t\t\tfor (int32 bi = 0; bi < Slot; ++bi) { const AXGearCCPawn* Bp = Bots[bi].P.Get(); if (Bp && Bp->Team == P->Team) { ++TeamIdx; } }\n"
            "\t\t\tFBot& Bn = Bots[Slot];\n"
            "\t\t\tBn.Mem.PatrolSlot = (GXGearCCBotPatrolDir == 1) ? TeamIdx : ((GXGearCCBotPatrolDir == 2) ? (Slot + 1) : Slot);\n"
            "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] 番号 %d（チーム %s・チームの中の並び %d）: 巡回の向きの番号 %d（%s）・xgear.CCBotPatrolDir %d・xgear.CCBotRngMix %d\"), Slot, P->Team == 0 ? TEXT(\"A\") : TEXT(\"B\"), TeamIdx,\n"
            "\t\t\t       Bn.Mem.PatrolSlot, (Bn.Mem.PatrolSlot & 1) ? TEXT(\"輪の番号の増える向き\") : TEXT(\"減る向き\"), GXGearCCBotPatrolDir, GXGearCCBotRngMix);\n"
            "\t\t}\n", n)
    jobs.append((p, crlf, s))
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
