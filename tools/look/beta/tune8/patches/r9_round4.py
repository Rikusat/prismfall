# -*- coding: utf-8 -*-
# tune8 4 回目（Ric 2026-12-12 の実走の判定）: 操作の試作の 4 回目。
#   Ric:「アサルトとディフェンダー、オペレーターは xgear.CCProtoSet 8 / CCProtoPeriod 2.0 / CCProtoCruise 1.0。サポートは CCProtoSet 6 / CCProtoCruise 1.0。
#         ジャマーは CCProtoSet 7 / CCProtoCruise 1.0。【結論】CCProtoCruise 1.0 で走行の改善が見られた。ブースト後の段階的な加速は走行において不要。
#         ブーストによって最高速に入り、その後速度を維持した方が操作しやすかった。全てのロールはブースト後 2.0 秒で最高速度に至る設定を施してください。」
#   1. 組 9〜11 = 4 回目（組 6〜8 + 巡航 1.0 + 周期の加速なし + 止まった所〔牛歩〕から 2.0 秒で上限）。xgear.CCProtoSet の既定 = −1 = ロールごと
#      （アサルト・ディフェンダー・オペレーター = 組 11〔80%〕/ サポート = 組 9〔100%〕/ ジャマー = 組 10〔90%〕）。0〜11 = 全ロールにその組（手で替える口は残す）
#   2. 運動: ProtoBoostPulse の一定の押す力 = (上限 − 牛歩) ÷ RampSec（RampSec 0 = 3 回目のまま）。周期の加速は bPulseOn で切れる（4 回目の組 = 切）
#   3. 見えの出し方 2 = 加速している間だけ（周期あり = 周期の加速の間 / 周期なし = 上限に着くまで / 形 0・1 = 1 と同じ）
#   4. 入の記録の行: 形 1 の行は形 1 の時だけ（監査 Opus 軽い 6）・3 回目の行は 3 回目の形の時だけ・4 回目の行を足す・組が替わった時の行
#   🔴 StepOnce には触らない。新しい関数・新しい U の型も足さない（欄と口だけ）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ---- XGearCCMovement.h ----
s = tp.load("XGearCCMovement.h")
s = tp.ins_after(s, "bool bZoneBounce = false;", [
    "// 🔴 tune8 4 回目（Ric 2026-12-12「全てのロールはブースト後 2.0 秒で最高速度に至る」「ブースト後の段階的な加速は走行において不要」）",
    "float RampSec = 0.f;       // > 0 = Space の一定の押す力 = (上限 − 牛歩の速さ) ÷ これ = 止まった所（牛歩）から これ 秒で上限 / 0 = 3 回目（役の加速 × BaseAccK）",
    "bool bPulseOn = true;      // 周期の加速を入れるか（4 回目の組 = 切）",
])
s = tp.ins_after(s, T + "bool bProtoPulse = false;", [
    "bool bProtoRampDone = false;   // 🔴 tune8 4 回目: 上限に着いた印（見えの出し方 2 = 上限に着くまでだけ）。Space を離す / 上限の 90% を切ると外れる",
])
tp.save("XGearCCMovement.h", s)

# ---- XGearCCMovement.cpp ----
s = tp.load("XGearCCMovement.cpp")
s = tp.sub_line(s, "if (!bOk) { bProtoBoost = false; ProtoPulseClk = 0.f; bProtoPulse = false; }",
                "bProtoPulse = false; }", "bProtoPulse = false; bProtoRampDone = false; }")
s = tp.sub_line(s, "ProtoPulseClk = 0.f; bProtoPulse = false;   // 🔴 tune8 3 回目: Space を離した",
                "bProtoPulse = false;   //", "bProtoPulse = false; bProtoRampDone = false;   //")
lines = s.split(NL)
i = tp._idx(lines, "bBoosting = bBoostNow && P.bBoostFx && (P.BoostFxMode != 2 || bProtoPulse);")
ind = tp._ind(lines[i])
lines[i:i + 1] = [
    ind + "const bool bAccelNow = (P.BoostMode == 2 && P.bPulseOn) ? bProtoPulse : !bProtoRampDone;   // 🔴 tune8 4 回目: 見えの出し方 2 = 加速している間だけ（周期あり = 周期の加速の間 / 周期なし = 上限に着くまで / 形 0・1 = Space の間 = 1 と同じ）",
    ind + "bBoosting = bBoostNow && P.bBoostFx && (P.BoostFxMode != 2 || bAccelNow);",
]
s = NL.join(lines)
s = tp.sub_line(s, "const bool bPulse = FMath::Fmod(ProtoPulseClk, Per) < FMath::Clamp(P.PulseSec, 0.f, Per);",
                "const bool bPulse = FMath::Fmod", "const bool bPulse = P.bPulseOn && FMath::Fmod")
lines = s.split(NL)
i = tp._idx(lines, "float Push = (Sp < Lim) ? (bPulse ? AccMps2 * BoostAccK * FMath::Max(0.f, P.PulseK) : AccMps2 * FMath::Max(0.f, P.BaseAccK)) : 0.f;")
ind = tp._ind(lines[i])
lines[i:i + 1] = [
    ind + "// 🔴 tune8 4 回目: 一定の押す力 = 止まった所（牛歩）から RampSec 秒で上限（Ric「ブースト後 2.0 秒で最高速度」）/ RampSec 0 = 3 回目のまま（役の加速 × BaseAccK）",
    ind + "const float BaseA = (P.RampSec > 0.01f) ? FMath::Max(0.f, VCap - FMath::Clamp(P.IdleMps, 0.f, VCap)) / P.RampSec : AccMps2 * FMath::Max(0.f, P.BaseAccK);",
    ind + "float Push = (Sp < Lim) ? (bPulse ? AccMps2 * BoostAccK * FMath::Max(0.f, P.PulseK) : BaseA) : 0.f;",
]
# 上限に着いた印 = ProtoBoostPulse の横すべりの収まりの直後（関数の頭から最初の VR の収まりの行）
f0 = tp._idx(lines, "FORCENOINLINE void UXGearCCMovement::ProtoBoostPulse(")
j = next(k for k in range(f0, len(lines)) if lines[k].strip() == "VR *= FMath::Exp(-G * Dt);")
assert lines[j + 1].strip() == "ProtoLastPushMps2 = Push;", lines[j + 1]
ind = tp._ind(lines[j])
lines[j + 1:j + 1] = [
    ind + "const float SpEnd = FMath::Sqrt(VF * VF + VR * VR);",
    ind + "if (SpEnd >= VCap - 0.05f) { bProtoRampDone = true; }              // 🔴 tune8 4 回目: 上限に着いた（見えの出し方 2 の印）",
    ind + "else if (SpEnd < 0.9f * VCap) { bProtoRampDone = false; }          // 上限の 90% を切った = また加速している（壁の後など）",
]
s = NL.join(lines)
tp.save("XGearCCMovement.cpp", s)

# ---- XGearCCPawn.h ----
s = tp.load("XGearCCPawn.h")
s = tp.sub_line(s, "int32 ProtoHitSeen = 0, ProtoPulseSeen = 0;", "ProtoPulseSeen = 0;", "ProtoPulseSeen = 0, ProtoSetSeen = -1;   // tune8 4 回目: 組が替わった時の行")
tp.save("XGearCCPawn.h", s)

# ---- XGearCCPawn.cpp ----
s = tp.load("XGearCCPawn.cpp")
lines = s.split(NL)
i = tp._idx(lines, "static int32 GXGearCCProtoSet = 7;")
lines[i] = "static int32 GXGearCCProtoSet = -1;   // 🔴 tune8 4 回目: 既定 = −1 = ロールごと（組 9〜11）。7 = 3 回目の既定・3 = 2 回目の既定・1 = tune7 の既定"
i = tp._idx(lines, "CVarXGearCCProtoSet(TEXT(\"xgear.CCProtoSet\")")
lines[i] = ("static FAutoConsoleVariableRef CVarXGearCCProtoSet(TEXT(\"xgear.CCProtoSet\"), GXGearCCProtoSet, TEXT(\"CC 操作の試作の組: "
            "−1 = 既定 = 4 回目のロールごと（アサルト・ディフェンダー・オペレーター = 組 11〔最高速 = 組 4 の 80%〕/ サポート = 組 9〔100%〕/ ジャマー = 組 10〔90%〕。"
            "Space = 止まった所から 2.0 秒で上限・着いたらその速さのまま・周期の加速なし・Space なしでも跳ね返る）/ "
            "9・10・11 = 4 回目の 100%・90%・80% を全ロールに / 6・7・8 = 3 回目（一定の押す力 + 周期の加速）の 100%・90%・80% / "
            "3・4・5 = 2 回目（速いほど強く押す）の既定・おとなしい・強い / 0・1・2 = tune7 のおとなしい・既定・強い。数の口（−1 でない物）が勝つ\"));")
s = NL.join(lines)
s = tp.ins_after(s, "CVarXGearCCProtoLogSec(TEXT(\"xgear.CCProtoLogSec\")", [
    "// 🔴 tune8 4 回目",
    "static float GXGearCCProtoRampSec = -1.f;",
    "static int32 GXGearCCProtoPulse = -1;",
    "static FAutoConsoleVariableRef CVarXGearCCProtoRampSec(TEXT(\"xgear.CCProtoRampSec\"), GXGearCCProtoRampSec, TEXT(\"CC 試作 4 回目: Space で止まった所（牛歩）から上限に着く秒（一定の押す力 = (上限 − 牛歩) ÷ これ・−1 = 組 = 4 回目の組 2.0・0 = 3 回目の一定の押す力 = 役の加速 × xgear.CCProtoBaseAcc）\"));",
    "static FAutoConsoleVariableRef CVarXGearCCProtoPulse(TEXT(\"xgear.CCProtoPulse\"), GXGearCCProtoPulse, TEXT(\"CC 試作 4 回目: 周期の加速 1 = 入 / 0 = 切 / −1 = 組（4 回目の組 = 切・3 回目の組 = 入）。周期 = xgear.CCProtoPeriod（4 回目の組の値 = 80% 2.0・90%・100% 2.4）\"));",
])
lines = s.split(NL)
i = tp._idx(lines, "CVarXGearCCProtoBoostFx(TEXT(\"xgear.CCProtoBoostFx\")")
lines[i] = ("static FAutoConsoleVariableRef CVarXGearCCProtoBoostFx(TEXT(\"xgear.CCProtoBoostFx\"), GXGearCCProtoBoostFx, TEXT(\"CC 試作: "
            "1 = Space の間 今のブーストの見え（画角 +8°・アーム +0.4 m・ブラー）を出す（既定）/ "
            "2 = 加速している間だけ出す（周期の加速あり = 周期の加速の間・周期なし〔4 回目の組〕= 上限に着くまで〔上限の 90% を切るとまた出る〕・形 0・1 の組 = 1 と同じ）/ 0 = 出さない\"));")
s = NL.join(lines)
s = tp.sub_line(s, "struct FCCProtoSet { const TCHAR* Name;", "int32 BounceAlways, ZoneBounce; };", "int32 BounceAlways, ZoneBounce; float RampSec; int32 PulseOff; };")
s = tp.sub_line(s, "const FCCProtoSet GCCProtoSets[9] = {", "GCCProtoSets[9]", "GCCProtoSets[12]")
lines = s.split(NL)
i = tp._idx(lines, "{ TEXT(\"3 回目 80%\"),")
assert lines[i].rstrip().endswith("1, 1 } };"), lines[i][-40:]
lines[i] = lines[i].rstrip()[:-len(" } };")] + " },"
ind = tp._ind(lines[i])
lines[i + 1:i + 1] = [
    ind + "//   🔴 tune8 4 回目（Ric 2026-12-12）: 組 9〜11 = 組 6〜8（3 回目）+ 巡航 1.0（上限まで押し切ってその速さのまま）+ 周期の加速なし + 止まった所（牛歩）から 2.0 秒で上限",
    ind + "//      （一定の押す力 = (上限 − 牛歩) ÷ 2.0）。周期の値は周期の加速を入れた時（xgear.CCProtoPulse 1）だけ使う = Ric が試した値（80% = 2.0・90% と 100% = 2.4）",
    ind + "//                                                                                                                                                              ｜ 上がる秒 周期なし",
    ind + "{ TEXT(\"4 回目 100%\"),      2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7, 2, 1.f, 0.f, 1.50f, -1.f,   0.16f, 0.25f, 2.4f, 1.00f, 0.08f, 1, 1,   2.0f, 1 },",
    ind + "{ TEXT(\"4 回目 90%\"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7, 2, 1.f, 0.f, 1.35f, -1.f,   0.16f, 0.25f, 2.4f, 1.00f, 0.08f, 1, 1,   2.0f, 1 },",
    ind + "{ TEXT(\"4 回目 80%\"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7, 2, 1.f, 0.f, 1.20f, -1.f,   0.16f, 0.25f, 2.0f, 1.00f, 0.08f, 1, 1,   2.0f, 1 } };",
]
s = NL.join(lines)
s = tp.ins_before(s, "void CCProtoFill(UXGearCCMovement::FProtoCfg& C)", [
    "// 🔴 tune8 4 回目（Ric 2026-12-12）: 組の番号。xgear.CCProtoSet −1（既定）= ロールごと = アサルト・ディフェンダー・オペレーター 組 11（80%）/ サポート 組 9（100%）/ ジャマー 組 10（90%）。0〜11 = 全ロールにその組",
    "int32 CCProtoSetFor(int32 Role)",
    "{",
    T + "if (GXGearCCProtoSet >= 0) { return FMath::Clamp(GXGearCCProtoSet, 0, int32(UE_ARRAY_COUNT(GCCProtoSets)) - 1); }",
    T + "return (Role == 2) ? 9 : ((Role == 4) ? 10 : 11);   // ロールの番号 = 0 アサルト・1 ディフェンダー・2 サポート・3 オペレーター・4 ジャマー（XGearCC::Roles）",
    "}",
])
s = tp.sub_line(s, "void CCProtoFill(UXGearCCMovement::FProtoCfg& C)", "FProtoCfg& C)", "FProtoCfg& C, int32 RoleIdx)")
s = tp.sub_line(s, "const FCCProtoSet& S = GCCProtoSets[FMath::Clamp(GXGearCCProtoSet, 0, 8)];", "GCCProtoSets[FMath::Clamp(GXGearCCProtoSet, 0, 8)]", "GCCProtoSets[CCProtoSetFor(RoleIdx)]")
s = tp.ins_after(s, "C.BoostFxMode = (GXGearCCProtoBoostFx == 2) ? 2 : 1;", [
    "// 🔴 tune8 4 回目",
    "C.RampSec = Pick(GXGearCCProtoRampSec, S.RampSec);",
    "C.bPulseOn = (GXGearCCProtoPulse >= 0) ? (GXGearCCProtoPulse != 0) : (S.PulseOff == 0);",
])
s = tp.sub_line(s, "GXGearCCProto, GXGearCCProtoSet, GCCProtoSets[FMath::Clamp(GXGearCCProtoSet, 0, 8)].Name,",
                "GXGearCCProto, GXGearCCProtoSet, GCCProtoSets[FMath::Clamp(GXGearCCProtoSet, 0, 8)].Name,",
                "GXGearCCProto, CCProtoSetFor(RoleIdx), GCCProtoSets[CCProtoSetFor(RoleIdx)].Name,")
s = tp.sub_line(s, "UXGearCCMovement::FProtoCfg C8; CCProtoFill(C8);", "CCProtoFill(C8);", "CCProtoFill(C8, RoleIdx);")
s = tp.sub_line(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 入の続き（tune8）", "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 入の続き（tune8）",
                "if (C8.BoostMode == 1) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 入の続き（tune8）")   # 🔴 監査 Opus 軽い 6: 形 1 の時だけ
s = tp.sub_line(s, "Cap8, C8.CapK, C8.CeilMps, Move->VMaxMps / FMath::Max(0.01f, Move->AccMps2 * C8.FbGain), C8.BounceMaxMps);",
                "C8.BounceMaxMps);", "C8.BounceMaxMps); }")
s = tp.sub_line(s, "UXGearCCMovement::FProtoCfg C9; CCProtoFill(C9);", "CCProtoFill(C9);", "CCProtoFill(C9, RoleIdx);")
s = tp.sub_line(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 入の続き（3 回目）", "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 入の続き（3 回目）",
                "if (C9.BoostMode == 2 && C9.RampSec <= 0.01f) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 入の続き（3 回目）")
s = tp.sub_line(s, "Cap9, C9.CapK, Move->AccMps2 * C9.OverDecK, C9.bBounceAlways ? 1 : 0, C9.bZoneBounce ? 1 : 0, C9.BounceMaxMps, C9.BoostFxMode);",
                "C9.BoostFxMode);", "C9.BoostFxMode); }")
s = tp.ins_after(s, "Cap9, C9.CapK, Move->AccMps2 * C9.OverDecK, C9.bBounceAlways ? 1 : 0, C9.bZoneBounce ? 1 : 0, C9.BounceMaxMps, C9.BoostFxMode); }", [
    "if (C9.BoostMode == 2 && C9.RampSec > 0.01f)",
    "{",
    T + "const float A9 = FMath::Max(0.f, Cap9 - FMath::Clamp(C9.IdleMps, 0.f, Cap9)) / C9.RampSec;",
    T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 入の続き（4 回目）: ロール %d・組 %d（xgear.CCProtoSet %d・−1 = ロールごと）・Space = 止まった所（牛歩 %.1f m/s）から上限 %.2f m/s（役の最高速 × %.2f）まで %.2f 秒 = 一定の押す力 %.2f m/s²・着いた後はその速さのまま（巡航 × %.2f）・周期の加速 %d（1 = 入・周期 %.1f 秒）・W の加速 %.1f m/s² ｜ Space なしの跳ね返り %d・見えない壁の跳ね返り %d・戻る速さの上限 %.1f m/s（負 = 無し）・補助 %d・見えの出し方 %d\"),",
    T + "       RoleIdx, CCProtoSetFor(RoleIdx), GXGearCCProtoSet, C9.IdleMps, Cap9, C9.CapK, C9.RampSec, A9, C9.CruiseK, C9.bPulseOn ? 1 : 0, C9.PeriodSec, Move->AccMps2 * C9.AccK,",
    T + "       C9.bBounceAlways ? 1 : 0, C9.bZoneBounce ? 1 : 0, C9.BounceMaxMps, C9.Assist, C9.BoostFxMode);",
    "}",
])
s = tp.ins_after(s, "// 🔴 tune8 3 回目: 当たり 1 回ごとの行（面へ 1 m/s より速い当たり）と、周期の加速 1 回ごとの行", [
    "// 🔴 tune8 4 回目: 組が替わった時の行（ロールが替わった・xgear.CCProtoSet を替えた）",
    "{",
    T + "const int32 SetNow = CCProtoSetFor(RoleIdx);",
    T + "if (SetNow != ProtoSetSeen)",
    T + "{",
    T + T + "ProtoSetSeen = SetNow;",
    T + T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO-SET] ロール %d → 組 %d = %s（xgear.CCProtoSet %d・−1 = ロールごと）・上限 %.2f m/s・止まった所から上限まで %.2f 秒（0 = 3 回目の一定の押す力）・周期の加速 %d\"),",
    T + T + "       RoleIdx, SetNow, GCCProtoSets[SetNow].Name, GXGearCCProtoSet, Move->VMaxMps * Move->Proto.CapK, Move->Proto.RampSec, Move->Proto.bPulseOn ? 1 : 0);",
    T + "}",
    "}",
])
s = tp.sub_line(s, "if (Move) { Move->bProto = bProtoMe; if (bProtoMe) { CCProtoFill(Move->Proto); } }", "CCProtoFill(Move->Proto);", "CCProtoFill(Move->Proto, RoleIdx);")
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("r9 ok")
