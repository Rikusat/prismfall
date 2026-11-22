# -*- coding: utf-8 -*-
"""p197 — P1 の撮るリグを規則の道へ（p196 の 1 回目 = 撃破の効果 0 回: 試合の外では MaxHP が 0 = 倒れても効果の門を通らない）。
   倒す = 規則の ApplyDamage（→ Kill → SetDead → OnRep_Dead → KillPawn）/ 起こす = 規則の RigRevive（復帰の予約を消して、その場で起こす）。
   リグは xgear.CCMatch 1 と一緒に回す。p196 の直し 2 つ（VfxDo の置き場・読み込み）もここに記録する。
   py -3 -X utf8 tools/look/cc_final/p197_vfx_rig_rules.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:90]))
    return s.replace(a, b)


def main():
    jobs = []

    def cpp(name, pairs):
        p = os.path.join(X, name)
        raw = open(p, "rb").read()
        crlf = b"\r\n" in raw
        s = raw.decode("utf-8").replace("\r\n", "\n")
        for a, b in pairs:
            s = rep(s, a, b, name)
        jobs.append((p, crlf, s))

    cpp("XGearCCRules.h", [
        ("\tfloat ApplyDamage(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From, const TCHAR* Kind);\n",
         "\tfloat ApplyDamage(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From, const TCHAR* Kind);\n"
         "\tvoid RigRevive(AXGearCCPawn* P);   // docs/93 P1 の撮るリグ: 復帰の予約を消して、その場で起こす（出撃点へ戻さない）\n"),
    ])
    cpp("XGearCCRules.cpp", [
        ("void UXGearCCRules::Kill(AXGearCCPawn* Target, AXGearCCPawn* From, const TCHAR* Kind)\n{\n",
         "void UXGearCCRules::RigRevive(AXGearCCPawn* P)\n"
         "{\n"
         "\tif (!P) { return; }\n"
         "\tfor (FHome& H : Homes) { if (H.P.Get() == P) { H.RespawnAt = -1.f; } }\n"
         "\tP->HP = P->MaxHP;\n"
         "\tif (P->bDead) { P->SetDead(false); }\n"
         "\tResetSkill(P, true);\n"
         "\tif (P->Move) { P->Move->bFrozen = false; }\n"
         "}\n\n"
         "void UXGearCCRules::Kill(AXGearCCPawn* Target, AXGearCCPawn* From, const TCHAR* Kind)\n{\n"),
    ])
    cpp("XGearCCGameMode.cpp", [
        ("\t\tif (D->bDead) { D->SetDead(false); }\n\t\tD->bRigDriven = true;\n",
         "\t\tif (Rules) { Rules->RigRevive(D); }   // 規則の道で起こす（復帰の予約も消す = 途中で出撃点へ戻らない）\n\t\tD->bRigDriven = true;\n"),
        ("\telse if (What == TEXT(\"killfoe\")) { if (Foe && !Foe->bDead) { Foe->SetDead(true); } }\n"
         "\telse if (What == TEXT(\"killally\")) { if (Ally && !Ally->bDead) { Ally->SetDead(true); } }\n",
         "\telse if (What == TEXT(\"killfoe\")) { if (Rules && Foe && !Foe->bDead) { Rules->ApplyDamage(Foe, 99999.f, Me, TEXT(\"リグ\")); } }\n"
         "\telse if (What == TEXT(\"killally\")) { if (Rules && Ally && !Ally->bDead) { Rules->ApplyDamage(Ally, 99999.f, Foe, TEXT(\"リグ\")); } }\n"),
        ("\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ xgear.CCVfxDo %s ｜ 敵 %s（倒れている %d）・味方 %s（倒れている %d）・xgear.CCFxP1 %d\"), *What,\n",
         "\tif (!Rules) { UE_LOG(LogTemp, Error, TEXT(\"[CC-VFX] 🔴 リグ xgear.CCVfxDo: 規則が無い（xgear.CCMatch 1 と一緒に回す）= 倒す・起こすは効かない\")); }\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ xgear.CCVfxDo %s ｜ 敵 %s（倒れている %d）・味方 %s（倒れている %d）・xgear.CCFxP1 %d\"), *What,\n"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
