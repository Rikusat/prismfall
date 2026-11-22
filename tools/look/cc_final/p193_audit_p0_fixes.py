# -*- coding: utf-8 -*-
"""p193 — 監査役 β P0（net_audit_beta_p0.md）の「後で」の直し:
   L-1 導線の外の入り方で、画面の選び（static）を戻す / L-2 通らない枝 ReapplyLevels を外す /
   L-3 試しの口 xgear.CCBotLevelA / B が効いている間は、ロール選択の行に実際の強さと「試しの口」を出す（読み口 = XGearCCFlow）/
   L-7 台本 xgear.CCFlowRigBot は自動のランだけ（Ric の設定を書き換えない）。
   py -3 -X utf8 tools/look/cc_final/p193_audit_p0_fixes.py"""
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

    cpp("XGearCCFlow.h", [
        ("\tbool TakeRigClick(FVector2D& Out);\n",
         "\tbool TakeRigClick(FVector2D& Out);\n"
         "\t// docs/93 P0-3（監査 β P0 L-3）: 試しの口 xgear.CCBotLevelA / B が効いている間の実際の強さ（チームごと・−1 = 画面の選びが効く）。GameMode が書き、HUD が読む\n"
         "\tvoid SetBotLevelForced(int32 TeamA, int32 TeamB);\n"
         "\tint32 BotLevelForced(int32 Team);\n"),
    ])
    cpp("XGearCCFlow.cpp", [
        ("\tbool GRigClick = false;\n", "\tbool GRigClick = false;\n\tint32 GBotForced[2] = { -1, -1 };\n"),
        ("void XGearCCFlow::SetRigClick(const FVector2D& P) { GRigClick = true; GRigClickAt = P; }\n",
         "void XGearCCFlow::SetRigClick(const FVector2D& P) { GRigClick = true; GRigClickAt = P; }\n"
         "void XGearCCFlow::SetBotLevelForced(int32 TeamA, int32 TeamB) { GBotForced[0] = TeamA; GBotForced[1] = TeamB; }\n"
         "int32 XGearCCFlow::BotLevelForced(int32 Team) { return GBotForced[Team == 0 ? 0 : 1]; }\n"),
    ])
    cpp("XGearCCBot.h", [
        ("\tvoid ReapplyLevels(const TCHAR* Why);                    // もう付いている bot の強さを当て直す\n",
         "\tstatic int32 CvarLevel(int32 Team);                      // 試しの口 xgear.CCBotLevelA / B の値（−1 = 入っていない）\n"),
    ])
    cpp("XGearCCBots.cpp", [
        ("void UXGearCCBots::ReapplyLevels(const TCHAR* Why)\n"
         "{\n"
         "\tint32 N = 0;\n"
         "\tfor (FBot& B : Bots) { if (B.P.IsValid()) { B.Par = MakeParams(LevelFor(B.P->Team), GXGearCCBotLevelGapK); ++N; } }\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] 強さを当て直した（%s）: A %d / B %d・bot %d 機\"), Why, LevelFor(0), LevelFor(1), N);\n"
         "}\n\n", ""),
        ("void UXGearCCBots::SetFlowLevels(int32 LevelA, int32 LevelB)\n",
         "int32 UXGearCCBots::CvarLevel(int32 Team) { const int32 Cv = (Team == 0) ? GXGearCCBotLevelA : GXGearCCBotLevelB; return Cv >= 0 ? FMath::Clamp(Cv, 0, 2) : -1; }\n"
         "void UXGearCCBots::SetFlowLevels(int32 LevelA, int32 LevelB)\n"),
    ])
    cpp("XGearCCGameMode.cpp", [
        ("\t\tCCSetCvarInt(TEXT(\"xgear.CCMatch\"), 0);\n\t\tXGearCCFlow::SetFlowSetMatch(false);\n\t}\n\tif (!XGearShellCCMatchPending()) { XGearCCFlow::SetStage(XGearCCFlow::EStage::Off, TEXT(\"導線の外の入り方\")); }\n",
         "\t\tCCSetCvarInt(TEXT(\"xgear.CCMatch\"), 0);\n\t\tXGearCCFlow::SetFlowSetMatch(false);\n\t}\n"
         "\tif (!XGearShellCCMatchPending()) { UXGearCCBots::SetFlowLevels(-1, -1); XGearCCFlow::SetStage(XGearCCFlow::EStage::Off, TEXT(\"導線の外の入り方\")); }   // 監査 β P0 L-1: 画面の選びも戻す\n"),
        ("\t\t\tFXGearSettings& St = XGearSettings();\n\t\t\tint32 Ally = FMath::Clamp(St.BotLevelAlly, 0, 2), Foe = FMath::Clamp(St.BotLevelFoe, 0, 2);\n\t\t\tif (Click >= 21",
         "\t\t\tXGearCCFlow::SetBotLevelForced(UXGearCCBots::CvarLevel(0), UXGearCCBots::CvarLevel(1));   // 監査 β P0 L-3: 試しの口が効いている間は HUD がそれを出す\n"
         "\t\t\tFXGearSettings& St = XGearSettings();\n\t\t\tint32 Ally = FMath::Clamp(St.BotLevelAlly, 0, 2), Foe = FMath::Clamp(St.BotLevelFoe, 0, 2);\n\t\t\tif (Click >= 21"),
        ("\t\t\tif (GXGearCCFlowRigBot == 1 && GXGearCCFlowRig != 0 && !bFlowRigRoleDone && KeptRole() < 0)\n",
         "\t\t\tif (GXGearCCFlowRigBot == 1 && GXGearCCFlowRig != 0 && !bFlowRigRoleDone && KeptRole() < 0 && XGearSettingsAutoRun())   // 監査 β P0 L-7: 自動のランだけ（Ric の設定を書き換えない）\n"),
        ("\t\tif (Bots) { Bots->ReapplyLevels(TEXT(\"導線の試合の始め\")); }\n", ""),
    ])
    cpp("XGearCCHUD.cpp", [
        ("\t\t\t\tconst int32 Sel = FMath::Clamp(Row == 0 ? Bs.BotLevelAlly : Bs.BotLevelFoe, 0, 2);\n",
         "\t\t\t\tconst int32 Forced = BotLevelForced(Row == 0 ? Mine : 1 - Mine);   // 監査 β P0 L-3: 試しの口 xgear.CCBotLevelA / B が効いている = 実際の強さを出す（計器に嘘を出さない）\n"
         "\t\t\t\tconst int32 Sel = Forced >= 0 ? Forced : FMath::Clamp(Row == 0 ? Bs.BotLevelAlly : Bs.BotLevelFoe, 0, 2);\n"),
        ("\t\t\t\tText(Bx0 - W * 0.175f, By + H * 0.004f, Row == 0 ? TEXT(\"味方の bot の強さ（Z）\") : TEXT(\"相手の bot の強さ（X）\"), Wt, 1.f, false);\n",
         "\t\t\t\tText(Bx0 - W * 0.175f, By + H * 0.004f, Row == 0 ? TEXT(\"味方の bot の強さ（Z）\") : TEXT(\"相手の bot の強さ（X）\"), Wt, 1.f, false);\n"
         "\t\t\t\tif (Forced >= 0) { Text(Bx0 + 3.f * (Bw + Bg) + W * 0.004f, By + H * 0.004f, TEXT(\"試しの口が効いている（画面の選びは効かない）\"), Acc, 0.88f, false); }\n"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
