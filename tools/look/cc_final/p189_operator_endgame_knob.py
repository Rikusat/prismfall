# -*- coding: utf-8 -*-
"""p189 — 候補の口 xgear.CCOperatorEndgame（1 = 既定 = オペレーターの終盤の上乗せ〔主射撃 +40%・サテライトレイの 2 発目〕/ 0 = 候補 = 上乗せなし）。
   名指し（段 8・z_k4 と z_k3 の点差の時刻ごとの表）: オペレーターの居る側の先行は、300 秒（終盤）の後に開く
     z_k3（片方だけオペレーターの居る 16 試合）= 240 秒まで −5 → 470 秒で +86 / z_k4 = 300 秒で +48 → 470 秒で +144。
   既定は前と同じ規則（測るだけ・Ric の判定 = 数の既定は変えない）。
   py -3 -X utf8 tools/look/cc_final/p189_operator_endgame_knob.py"""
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

    def cpp(name, pairs, tail=""):
        p = os.path.join(X, name)
        raw = open(p, "rb").read()
        crlf = b"\r\n" in raw
        s = raw.decode("utf-8").replace("\r\n", "\n")
        for a, b in pairs:
            s = rep(s, a, b, name)
        if tail:
            s = s.rstrip("\n") + "\n" + tail
        jobs.append((p, crlf, s))

    cpp("XGearCCCfg.h", [("\tint32 Balance();", "\tint32 OperatorEndgame();            // 段 8 の候補: xgear.CCOperatorEndgame（1 = 既定 = 終盤の上乗せあり）\n\tint32 Balance();")])
    cpp("XGearCCCfg.cpp", [], tail=(
        "\n// 段 8（Ric 2026-11-22）の候補の口: オペレーターの終盤の上乗せ（主射撃 +40%・サテライトレイの 2 発目）。既定 1 = 前と同じ規則\n"
        "static int32 GXGearCCOperatorEndgame = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCOperatorEndgame(TEXT(\"xgear.CCOperatorEndgame\"), GXGearCCOperatorEndgame,\n"
        "\tTEXT(\"CC 候補（役の偏りの件）: 1 = 既定 = オペレーターの終盤の上乗せあり（主射撃 x1.4・サテライトレイの 2 発目）/ 0 = 上乗せなし（測るだけ）\"));\n"
        "namespace XGearCCCfg\n{\nint32 OperatorEndgame() { return GXGearCCOperatorEndgame; }\n}\n"))
    cpp("XGearCCCombat.cpp", [("(GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime)) ? Skill::OverloadK : 1.f;",
                               "(GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime) && XGearCCCfg::OperatorEndgame() != 0) ? Skill::OverloadK : 1.f;")])
    p = os.path.join(X, "XGearCCSkills.cpp")
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    s = rep(s, "else { K.Ult = 0.f; if (bEnd) { K.RayFreeUntil = Now() + Skill::RayEndgameFreeSec; } }",
            "else { K.Ult = 0.f; if (bEnd && XGearCCCfg::OperatorEndgame() != 0) { K.RayFreeUntil = Now() + Skill::RayEndgameFreeSec; } }", "Skills.cpp")
    if '#include "XGearCCCfg.h"' not in s:
        s = rep(s, '#include "XGearCCTuning.h"\n', '#include "XGearCCTuning.h"\n#include "XGearCCCfg.h"\n', "Skills.cpp")
    jobs.append((p, crlf, s))
    cpp("XGearCCRules.cpp", [
        ("・終盤の点 xgear.CCEndgameScoreK %.2f\"),\n\t       GXGearCCDecoyPopHits, DecoySoakN, GXGearCCTrailRespawnK, GXGearCCTrailGap, TrailRespawnN, GXGearCCEndgameScoreK);",
         "・終盤の点 xgear.CCEndgameScoreK %.2f・オペレーターの終盤の上乗せ xgear.CCOperatorEndgame %d\"),\n\t       GXGearCCDecoyPopHits, DecoySoakN, GXGearCCTrailRespawnK, GXGearCCTrailGap, TrailRespawnN, GXGearCCEndgameScoreK, XGearCCCfg::OperatorEndgame());"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
