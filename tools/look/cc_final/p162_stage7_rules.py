# -*- coding: utf-8 -*-
"""p162 — 段 7（docs/90 K2・K3）の測る口と規則の小さな直し。
   ① 編成の口: xgear.CCBotComp ≥ 10 = 「ロールを 1 つ抜いた編成」どうし（10 + 抜く役 A × 5 + 抜く役 B・役 = 0 A / 1 D / 2 S / 3 O / 4 J）。
      既定（0）= A チーム J 抜き（A・D・S・O）/ B チーム O 抜き（A・D・S・J）= 34 と同じ並び。K3「ロールを 1 つ抜いた編成の勝率」を測る。
   ② 本物が倒れた瞬間に、その分身も同じ刻みで消す（前 = 次の影分身の回りで消す = 送る直前の比べに「本物は倒れた・分身は生きている」が 1 刻み写った = [CC-DECOY-REP] の違い 9 行）。
   ③ 候補の規則（既定 0 = 切 = 今の規則のまま）: xgear.CCContestMajorityK = 争奪の間、コアの持ち主の機体の方が内部に多ければ、得点を K 倍で入れる（K2 の「600 P の決着」が起きない件の候補・Ric の判定待ち）。
   py -3 -X utf8 tools/look/cc_final/p162_stage7_rules.py"""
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
    p, crlf, s = load("XGearCCGameMode.cpp")
    if "bOmitComp" in s:
        print("もう当たっている")
        return 0
    s = rep(s, "\t\tD->RoleIdx = (TeamN == 4) ? (bCompB ? Comp4B[i % UE_ARRAY_COUNT(Comp4B)] : Comp4[i % UE_ARRAY_COUNT(Comp4)]) : Comp5[i % UE_ARRAY_COUNT(Comp5)];\n",
            "\t\tD->RoleIdx = (TeamN == 4) ? (bCompB ? Comp4B[i % UE_ARRAY_COUNT(Comp4B)] : Comp4[i % UE_ARRAY_COUNT(Comp4)]) : Comp5[i % UE_ARRAY_COUNT(Comp5)];\n"
            "\t\tconst bool bOmitComp = (Cs >= 10 && Cs < 35 && TeamN == 4);\n"
            "\t\tif (bOmitComp)\n"
            "\t\t{\n"
            "\t\t\t// 🔴 段 7（docs/90 K3）: ロールを 1 つ抜いた編成 = 10 + 抜く役 A × 5 + 抜く役 B。抜いた役を飛ばして 4 つを順に\n"
            "\t\t\tconst int32 Om = (S.Team == 0) ? (Cs - 10) / 5 : (Cs - 10) % 5;\n"
            "\t\t\tint32 Slot = i % 4, Rk = 0;\n"
            "\t\t\tfor (int32 r = 0; r < 5; ++r) { if (r == Om) { continue; } if (Slot == 0) { Rk = r; break; } --Slot; }\n"
            "\t\t\tD->RoleIdx = uint8(Rk);\n"
            "\t\t}\n", "GameMode.cpp")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCRules.cpp")
    n = "Rules.cpp"
    s = rep(s, "static FAutoConsoleVariableRef CVarXGearCCOvertimeSec(",
            "static float GXGearCCContestMajorityK = 0.f;\n"
            "static FAutoConsoleVariableRef CVarXGearCCContestMajorityK(TEXT(\"xgear.CCContestMajorityK\"), GXGearCCContestMajorityK,\n"
            "\tTEXT(\"CC 候補の規則（既定 0 = 切 = 争奪の間は得点が止まる）: > 0 = 争奪の間でも、コアの持ち主の機体の方が内部に多ければ、得点を K 倍で入れる（docs/90 K2 の 600 P の決着の候補・Ric の判定待ち）\"));\n"
            "static FAutoConsoleVariableRef CVarXGearCCOvertimeSec(", n)
    s = rep(s, "\t\tif (Owner == 0) { GS->ScoreA += Rate * Dt; } else { GS->ScoreB += Rate * Dt; }\n\t}\n}\n",
            "\t\tif (Owner == 0) { GS->ScoreA += Rate * Dt; } else { GS->ScoreB += Rate * Dt; }\n\t}\n"
            "\telse if (GXGearCCContestMajorityK > 0.f && Owner >= 0 && N[Owner] > N[1 - Owner] && N[1 - Owner] > 0)\n"
            "\t{\n"
            "\t\t// 🔴 候補の規則（既定 切）: 争奪でも、持ち主の方が多ければ K 倍で入る\n"
            "\t\tconst float Rate = (1.f + ((GS->SubOwner0 == Owner) ? 1.f : 0.f) + ((GS->SubOwner1 == Owner) ? 1.f : 0.f)) * GXGearCCContestMajorityK;\n"
            "\t\tif (Owner == 0) { GS->ScoreA += Rate * Dt; } else { GS->ScoreB += Rate * Dt; }\n"
            "\t\tContestMajoritySec += Dt;\n"
            "\t}\n}\n", n)
    s = rep(s, "\tTarget->HP = 0.f;\n\tTarget->SetDead(true);\n",
            "\tTarget->HP = 0.f;\n\tTarget->SetDead(true);\n"
            "\t// 🔴 段 7: 本物が倒れた瞬間に、その分身も同じ刻みで消す（前 = 次の影分身の回り = 送る直前の比べに 1 刻み「本物は倒れた・分身は生きている」が写った）\n"
            "\tfor (int32 i = DecoyList.Num() - 1; i >= 0; --i)\n"
            "\t{\n"
            "\t\tAXGearCCPawn* Dc = DecoyList[i].Get();\n"
            "\t\tif (Dc && !Dc->IsActorBeingDestroyed() && Dc->DecoyOf.Get() == Target)\n"
            "\t\t{\n"
            "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 影分身が消えた（本体が倒れた・同じ刻み）\"), MatchT());\n"
            "\t\t\tDc->Destroy();\n"
            "\t\t\tDecoyList.RemoveAt(i);\n"
            "\t\t\t++DecoyGoneWithOwner;\n"
            "\t\t}\n"
            "\t}\n", n)
    s = rep(s, "\tEndWhy = Why;\n",
            "\tEndWhy = Why;\n"
            "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE7] 試合の終わり: 本物が倒れた刻みに消した分身 %d・争奪の間に持ち主へ入った秒 %.1f（xgear.CCContestMajorityK %.2f）\"), DecoyGoneWithOwner, ContestMajoritySec, GXGearCCContestMajorityK);\n", n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCRules.h")
    s = rep(s, "\tFString EndWhy;", "\tfloat ContestMajoritySec = 0.f;   // 段 7 の候補の規則: 争奪の間に持ち主へ入った秒（計器）\n\tint32 DecoyGoneWithOwner = 0;     // 段 7: 本物が倒れた刻みに消した分身の数（計器）\n\tFString EndWhy;", "Rules.h")
    jobs.append((p, crlf, s))


    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
