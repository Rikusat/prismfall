# -*- coding: utf-8 -*-
"""p187 — Ric の追記（2026-11-22）③ 強さの段を均す + ①② の候補の口（測るだけ・既定は前のまま）。
   A. 強さの段の幅 xgear.CCBotLevelGapK（1.0 = 前の表のまま / 小さいほど「普通」へ寄る）。普通（段 1）は変えない = 同じ強さの証拠は動かない。
      反応の遅れ・狙いを回す速さ・狙いの揺れ・偏差の掛かり = 普通の値 +（前の表の値 − 普通の値）× K。
      名指し（z_lvl_*・e25f68f の後のビルド）: 1 段の差で強い側が 3 戦 3 勝・点差 153〜332 = 急すぎる（目安 = 7〜8 割・点差の中央値 100 前後）。
   B. 候補の口（どれも既定 = 前と同じ規則・Ric の判定 = 数の既定は変えない）:
      xgear.CCDecoyPopHits（既定 1 = 1 回当たると割れる / N = N 回当たるまで割れない）= ジャマーの件の「数」の候補
      xgear.CCTrailRespawnK（既定 1.0）・xgear.CCTrailGap（既定 30）= 点差が Gap 以上で負けている側の復帰の秒 × K = 接戦の件の候補
      xgear.CCEndgameScoreK（既定 1.0）= 終盤・延長の点の入り × K = 接戦の件の候補
      記録 = [CC-RULE8]（試合の終わり）
   py -3 -X utf8 tools/look/cc_final/p187_levels_and_candidates.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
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

    # ---- A. 強さの段の幅 ----
    cpp("XGearCCBot.h", [
        ("\tFParams MakeParams(int32 Level);\n",
         "\tFParams MakeParams(int32 Level, float GapK = 1.f);   // GapK = 段の幅（1 = 表のまま・小さいほど普通の段へ寄る・回す役が xgear.CCBotLevelGapK を渡す）\n"),
    ])
    cpp("XGearCCBotBrain.cpp", [
        ("FParams XGearCCBot::MakeParams(int32 Level)\n{\n\tFParams P;\n\tP.Level = FMath::Clamp(Level, 0, 2);\n"
         "\tP.ReactSec = Bot::ReactSec[P.Level];\n\tP.AimRateDps = Bot::AimRateDps[P.Level];\n\tP.AimNoiseDeg = Bot::AimNoiseDeg[P.Level];\n\tP.LeadK = Bot::LeadK[P.Level];\n",
         "FParams XGearCCBot::MakeParams(int32 Level, float GapK)\n{\n\tFParams P;\n\tP.Level = FMath::Clamp(Level, 0, 2);\n"
         "\t// 🔴 段 8（Ric 2026-11-22）: 段の幅 = 普通（段 1）の値 +（表の値 − 普通の値）× GapK。普通は GapK に依らない\n"
         "\tconst float K = FMath::Clamp(GapK, 0.f, 1.f);\n"
         "\tauto Mix = [&](const float* T) { return T[1] + (T[P.Level] - T[1]) * K; };\n"
         "\tP.ReactSec = Mix(Bot::ReactSec);\n\tP.AimRateDps = Mix(Bot::AimRateDps);\n\tP.AimNoiseDeg = Mix(Bot::AimNoiseDeg);\n\tP.LeadK = Mix(Bot::LeadK);\n"),
    ])
    cpp("XGearCCBots.cpp", [
        ("static int32 GXGearCCBotSlotFlip = 0;\n",
         "static float GXGearCCBotLevelGapK = 0.33f;\n"
         "static FAutoConsoleVariableRef CVarXGearCCBotLevelGapK(TEXT(\"xgear.CCBotLevelGapK\"), GXGearCCBotLevelGapK,\n"
         "\tTEXT(\"CC bot: 強さの段の幅（弱い・強いの数を、普通の数からどれだけ離すか）。1.0 = 前の表のまま（1 段の差で 3 戦 3 勝・点差 150〜330 = 急すぎた）/ 既定は段 8 で測って決めた値。普通（段 1）は変わらない\"));\n"
         "static int32 GXGearCCBotSlotFlip = 0;\n"),
        ("\t\tB.Par = MakeParams(Lv);\n", "\t\tB.Par = MakeParams(Lv, GXGearCCBotLevelGapK);\n"),
        ("\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] 付けた: 番号 %d = %s（チーム %s・%s・強さ %d）\"), Slot, *P->NameTag, P->Team == 0 ? TEXT(\"A\") : TEXT(\"B\"),\n",
         "\t\tif (Slot == 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] 強さの段の幅 xgear.CCBotLevelGapK %.2f（1.0 = 前の表）\"), GXGearCCBotLevelGapK); }\n"
         "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] 付けた: 番号 %d = %s（チーム %s・%s・強さ %d）\"), Slot, *P->NameTag, P->Team == 0 ? TEXT(\"A\") : TEXT(\"B\"),\n"),
    ])

    # ---- B. 候補の口 ----
    cpp("XGearCCRules.h", [
        ("\tint32 DyingSkippedRew = 0, DyingKeptRew = 0;",
         "\tTMap<TWeakObjectPtr<AXGearCCPawn>, int32> DecoyHitN;   // 段 8 の候補（xgear.CCDecoyPopHits > 1 のときだけ使う）: 分身が受けた当たりの数\n"
         "\tint32 TrailRespawnN = 0, DecoySoakN = 0;               // 段 8 の候補の計器: 負けている側の復帰を短くした回数・分身が割れずに受けた当たり\n"
         "\tint32 DyingSkippedRew = 0, DyingKeptRew = 0;"),
    ])
    cpp("XGearCCRules.cpp", [
        ("static float GXGearCCRespawnEndSec = 10.f;\n",
         "// 🔴 段 8（Ric 2026-11-22）: 候補の口。どれも既定 = 前と同じ規則（測るだけ・既定にしない = Ric の判定）\n"
         "static int32 GXGearCCDecoyPopHits = 1;\n"
         "static FAutoConsoleVariableRef CVarXGearCCDecoyPopHits(TEXT(\"xgear.CCDecoyPopHits\"), GXGearCCDecoyPopHits,\n"
         "\tTEXT(\"CC 候補（ジャマーの件）: 影分身が割れるまでの当たりの回数。1 = 既定 = 1 回で割れる / N = N 回目で割れる\"));\n"
         "static float GXGearCCTrailRespawnK = 1.f;\n"
         "static FAutoConsoleVariableRef CVarXGearCCTrailRespawnK(TEXT(\"xgear.CCTrailRespawnK\"), GXGearCCTrailRespawnK,\n"
         "\tTEXT(\"CC 候補（接戦の件）: 点差が xgear.CCTrailGap 以上で負けている側の、復帰までの秒 × この値。1.0 = 既定 = 同じ\"));\n"
         "static float GXGearCCTrailGap = 30.f;\n"
         "static FAutoConsoleVariableRef CVarXGearCCTrailGap(TEXT(\"xgear.CCTrailGap\"), GXGearCCTrailGap, TEXT(\"CC 候補（接戦の件）: 負けている側と数える点差（既定 30）\"));\n"
         "static float GXGearCCEndgameScoreK = 1.f;\n"
         "static FAutoConsoleVariableRef CVarXGearCCEndgameScoreK(TEXT(\"xgear.CCEndgameScoreK\"), GXGearCCEndgameScoreK,\n"
         "\tTEXT(\"CC 候補（接戦の件）: 終盤・延長の点の入り × この値。1.0 = 既定 = 同じ\"));\n"
         "static float GXGearCCRespawnEndSec = 10.f;\n"),
        ("\tif (Target->bIsDecoy) { PopDecoy(Target, From); return 0.f; }",
         "\tif (Target->bIsDecoy)\n\t{\n"
         "\t\t// 🔴 段 8 の候補: 既定（1）= 1 回当たると割れる。N > 1 = N 回目で割れる（それまでは当たりを吸うだけ）\n"
         "\t\tif (GXGearCCDecoyPopHits > 1 && ++DecoyHitN.FindOrAdd(Target) < GXGearCCDecoyPopHits) { ++DecoySoakN; return 0.f; }\n"
         "\t\tDecoyHitN.Remove(Target);\n"
         "\t\tPopDecoy(Target, From);\n\t\treturn 0.f;\n\t}"),
        ("\tconst float Wait = (GS->Phase == EXGearCCPhase::Playing) ? GXGearCCRespawnSec : GXGearCCRespawnEndSec;\n",
         "\tfloat Wait = (GS->Phase == EXGearCCPhase::Playing) ? GXGearCCRespawnSec : GXGearCCRespawnEndSec;\n"
         "\tif (GXGearCCTrailRespawnK != 1.f && GS->Score(Target->Team) + GXGearCCTrailGap <= GS->Score(1 - Target->Team)) { Wait *= FMath::Clamp(GXGearCCTrailRespawnK, 0.2f, 2.f); ++TrailRespawnN; }   // 段 8 の候補\n"),
        ("\t\tconst float Rate = 1.f + ((GS->SubOwner0 == Owner) ? 1.f : 0.f) + ((GS->SubOwner1 == Owner) ? 1.f : 0.f);\n\t\tif (Owner == 0) { GS->ScoreA += Rate * Dt; } else { GS->ScoreB += Rate * Dt; }\n\t}\n\telse if",
         "\t\tfloat Rate = 1.f + ((GS->SubOwner0 == Owner) ? 1.f : 0.f) + ((GS->SubOwner1 == Owner) ? 1.f : 0.f);\n"
         "\t\tif (GXGearCCEndgameScoreK != 1.f && (GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime)) { Rate *= FMath::Clamp(GXGearCCEndgameScoreK, 0.25f, 4.f); }   // 段 8 の候補\n"
         "\t\tif (Owner == 0) { GS->ScoreA += Rate * Dt; } else { GS->ScoreB += Rate * Dt; }\n\t}\n\telse if"),
        ("\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE7] 試合の終わり:",
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE8] 試合の終わり・候補の口: 分身が割れるまでの当たり xgear.CCDecoyPopHits %d（割れずに受けた当たり %d）・負けている側の復帰 xgear.CCTrailRespawnK %.2f（点差 %.0f 以上・短くした回数 %d）・終盤の点 xgear.CCEndgameScoreK %.2f\"),\n"
         "\t       GXGearCCDecoyPopHits, DecoySoakN, GXGearCCTrailRespawnK, GXGearCCTrailGap, TrailRespawnN, GXGearCCEndgameScoreK);\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE7] 試合の終わり:"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
