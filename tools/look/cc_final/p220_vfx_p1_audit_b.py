# -*- coding: utf-8 -*-
"""p220 — 監査 β P1b（tools/look/cc_final/net_audit_beta_p1b.md）の直し:
   E-6 当たった機体の白い光に、見通しの門の計器と陰性対照の口（xgear.CCVfxHitLos・撃破の門と同じ形）
   M-2 白い光の材が欠けたら行を立てる / M-6 XGearCCCfg.h の注 / M-7 include の二重
   py -3 -X utf8 tools/look/cc_final/p220_vfx_p1_audit_b.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:90]))
    return s.replace(a, b)


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def main():
    pv = os.path.join(X, "XGearCCVfx.cpp")
    cv, v = load(pv)
    v = rep(v, '#include "UnrealClient.h"\n#include "GameFramework/PlayerController.h"\n', '#include "UnrealClient.h"\n', "Vfx")
    v = rep(v, "\tint32 KillFoeSeenN = 0, KillFoeHiddenN = 0, KillFoeHiddenShownN = 0, KillFoeSkippedN = 0;\n",
            "\tint32 KillFoeSeenN = 0, KillFoeHiddenN = 0, KillFoeHiddenShownN = 0, KillFoeSkippedN = 0;\n"
            "\t// p220（監査 β P1b E-6）: 当たった機体の白い光にも、同じ門の計器と陰性対照の口\n"
            "\tint32 GHitLos = 1;\n"
            "\tFAutoConsoleVariableRef CVarHitLos(TEXT(\"xgear.CCVfxHitLos\"), GHitLos,\n"
            "\t\tTEXT(\"CC: 当たった敵の機体の白い光に、見通しの門を掛ける（1 = 既定 / 0 = 門なし = 陰性対照）\"), ECVF_Cheat);\n"
            "\tint32 HitFoeSeenN = 0, HitFoeHiddenN = 0, HitFoeHiddenShownN = 0, HitFoeSkippedN = 0, HitAllyN = 0;\n", "Vfx")
    v = rep(v, "void KillLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutCvar)\n{\n",
            "bool HitFlashGate(UWorld* W, const AXGearCCPawn* Victim, int32 LocalTeam)\n{\n"
            "\tif (!W || !Victim) { return false; }\n"
            "\tif (Victim->Team == LocalTeam) { ++HitAllyN; return true; }\n"
            "\tconst bool bSeen = FoeSeen(W, Victim, LocalTeam);\n"
            "\tif (bSeen) { ++HitFoeSeenN; } else { ++HitFoeHiddenN; }\n"
            "\tif (!bSeen && GHitLos != 0) { ++HitFoeSkippedN; return false; }\n"
            "\tif (!bSeen) { ++HitFoeHiddenShownN; }\n"
            "\treturn true;\n}\n\n"
            "void HitLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutAlly, int32& OutCvar)\n{\n"
            "\tOutSeen = HitFoeSeenN; OutHidden = HitFoeHiddenN; OutHiddenShown = HitFoeHiddenShownN; OutSkipped = HitFoeSkippedN; OutAlly = HitAllyN; OutCvar = GHitLos;\n}\n\n"
            "void KillLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutCvar)\n{\n", "Vfx")
    ph = os.path.join(X, "XGearCCVfx.h")
    ch, h = load(ph)
    h = rep(h, "\tvoid KillLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutCvar);\n",
            "\tvoid KillLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutCvar);\n"
            "\tbool HitFlashGate(class UWorld* W, const AXGearCCPawn* Victim, int32 LocalTeam);   // p220: 当たった機体の白い光を出してよいか（敵 = 見通しの門・数える）\n"
            "\tvoid HitLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutAlly, int32& OutCvar);\n", "Vfx.h")
    pc = os.path.join(X, "XGearCCCombatView.cpp")
    cc, c = load(pc)
    c = rep(c, "\tif (Victim->Team != Lt && !XGearCCVfx::FoeSeen(W, Victim, Lt)) { return; }\n",
            "\tif (!XGearCCVfx::HitFlashGate(W, Victim, Lt)) { return; }   // p220: 門 + 計器（機体ごとの 0.12 秒の間引きの後の数）\n", "View")
    c = rep(c, "\t\t\t       Kc, Ks, Kh, Khs, Kk);\n",
            "\t\t\t       Kc, Ks, Kh, Khs, Kk);\n"
            "\t\t\tint32 Hs = 0, Hh = 0, Hhs = 0, Hk = 0, Ha = 0, Hc = 1;\n"
            "\t\t\tXGearCCVfx::HitLosStat(Hs, Hh, Hhs, Hk, Ha, Hc);\n"
            "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX-LOS] 当たった機体の白い光（xgear.CCVfxHitLos %d）: 味方 %d ｜ 敵 = 見通しが在った %d・船体の点が全部塞がれていた %d ｜ 塞がれていたのに出した %d（0 であるべき）・見送った %d\"),\n"
            "\t\t\t       Hc, Ha, Hs, Hh, Hhs, Hk);\n", "View")
    c = rep(c, "\t\tif (!WreckMesh || !WreckMatA || !WreckMatF || !GhostMat || !GhostMatF)\n",
            "\t\tif (!WhiteMat) { UE_LOG(LogTemp, Error, TEXT(\"[CC-VFX] 🔴 当たりの白い光の材が無い（M_CC_VfxWhite）= 当たった機体は光らない・content の工程 22 を回す\")); }   // p220（監査 M-2）\n"
            "\t\tif (!WreckMesh || !WreckMatA || !WreckMatF || !GhostMat || !GhostMatF)\n", "View")
    pg = os.path.join(X, "XGearCCCfg.h")
    cg, g = load(pg)
    g = rep(g, "// docs/93 P1: 効果のビット（xgear.CCFxP1・1 倒れる絵 / 2 弾の筋 / 4 機体の色分け / 8 スキル）",
            "// docs/93 P1: 効果のビット（xgear.CCFxP1・既定 3・1 倒れる絵 / 2 弾の筋・当たり・砲口 / 4 機体の色分け / 8 スキル = 4 と 8 は予約）", "Cfg.h")
    for p, crlf, body in ((pv, cv, v), (ph, ch, h), (pc, cc, c), (pg, cg, g)):
        if crlf:
            body = body.replace("\n", "\r\n")
        open(p, "wb").write(body.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
