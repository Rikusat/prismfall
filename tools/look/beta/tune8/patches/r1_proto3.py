# -*- coding: utf-8 -*-
# tune8 の続き = 操作の試作の 3 回目（Ric 2026-12-12 の実走の判定）。口 xgear.CCProto のまま・既定 = 切。
#   Ric:「加速が強すぎます。ただバウンス 999 は素晴らしいです。スペースを押さなくても跳ね返るようにし、999 を今後も適用してください。加速を弱めて、上記を全ロールに適用してください。
#         スペースキーは以前と変わらず一定加速、押し続けで定期的に加速周期あり。」
#   ① 跳ね返り: Space を押していなくても跳ね返る（壁・遮蔽物・敵の拠点の手前の見えない壁）。戻る速さの上限は無し。落とし口の自由落下は今のまま。
#   ② 土台 = 組 4（おとなしい）の浮きと滑り（= 強い組と同じ値）。
#   ③ Space = どの速さでも同じ強さの一定の押す力（役の加速 × BaseAccK）+ 周期ごとに短い加速（今の操作のブーストと同じ強さ = 役の加速 × BoostAccK を PulseSec 秒）。押した瞬間に 1 回目。離すと止まる。
#        一定の押す力が届くのは巡航の速さ（上限 × CruiseK）まで・周期の加速が上限まで持ち上げる・巡航より速い間はゆっくり落ちる = 上限に着いた後も周期が感じられる。
#        速いほど強くなる循環（組 3〜5 の形）はやめた。
#   ④ 最高速 = 組 4 の 100% / 90% / 80% = 組 6 / 7（既定）/ 8。周期 = xgear.CCProtoPeriod（2.4 既定 / 2.0）。
#   StepOnce に足すのは 1 行（見えない壁の所に bProto の枝 = 壁の所と同じ形）。ほかは試作の関数の中だけ。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL

# ---------------- Movement.h ----------------
s = tp.load("XGearCCMovement.h")
a = T * 2 + "float BounceMaxMps = -1.f; // tune8: 跳ね返りで戻る速さの上限 m/s（< 0 = 無し）"
b = (a + NL
     + T * 2 + "// 🔴 tune8 3 回目（Ric 2026-12-12「スペースキーは以前と変わらず一定加速、押し続けで定期的に加速周期あり」）= BoostMode 2" + NL
     + T * 2 + "float BaseAccK = 0.16f;    // Space の一定の押す力 = 役の加速 × これ（どの速さでも同じ・巡航の速さまで）" + NL
     + T * 2 + "float PulseSec = 0.25f;    // 周期の加速の長さ 秒（押した瞬間と、その後 PeriodSec ごと）" + NL
     + T * 2 + "float PeriodSec = 2.4f;    // 周期 秒" + NL
     + T * 2 + "float PulseK = 1.f;        // 周期の加速の強さ = 今の操作のブーストの加速（役の加速 × BoostAccK）× これ" + NL
     + T * 2 + "float CruiseK = 0.88f;     // 一定の押す力が届く速さ = 上限 × これ（周期の加速が上限まで持ち上げる）" + NL
     + T * 2 + "float OverDecK = 0.08f;    // 巡航より速い間に落ちる率 = 役の加速 × これ" + NL
     + T * 2 + "int32 BoostFxMode = 1;     // 今のブーストの見え（画角 +8° ほか）: 1 = Space の間ずっと / 2 = 周期の加速の間だけ" + NL
     + T * 2 + "bool bBounceAlways = false; // Space を押していなくても跳ね返る" + NL
     + T * 2 + "bool bZoneBounce = false;   // 敵の拠点の手前の見えない壁でも跳ね返る")
s = tp.rep(s, a, b)
a = T + "float ProtoLastPushMps2 = 0.f, ProtoCapMps = 0.f;   // 計器（tune8）: 最後の刻みの押す力・今の速さの上限"
b = (a + NL
     + T + "// 🔴 tune8 3 回目: 周期の時計（Space を押してからの秒・離すと 0）・今 周期の加速の中か・この刻みを試作の式で踏むか" + NL
     + T + "float ProtoPulseClk = 0.f;" + NL
     + T + "bool bProtoPulse = false, bProtoStepThis = false;" + NL
     + T + "int32 ProtoPulses = 0, ProtoZoneBounces = 0;        // 計器: 周期の加速の回数・見えない壁で跳ね返った回数" + NL
     + T + "// 計器: 最後の当たり（面へ 1 m/s より速い当たりだけ数える）= 通し番号・種類（0 壁 / 2 見えない壁）・当たる前の速さ・面へ向かう速さ・跳ね返ったか・Space を押していたか" + NL
     + T + "int32 ProtoHitSerial = 0, ProtoHitKind = 0;" + NL
     + T + "float ProtoHitInMps = 0.f, ProtoHitIntoMps = 0.f;" + NL
     + T + "bool bProtoHitBounced = false, bProtoHitSpace = false;")
s = tp.rep(s, a, b)
a = T + "void ProtoBoostFb(float Dt, float T, bool bBounceWin, float& VF, float& VR);   // tune8: 押す力が速さに応じて強くなるブースト（BoostMode 1）"
b = (a + NL
     + T + "void ProtoBoostPulse(float Dt, float T, bool bBounceWin, float& VF, float& VR);   // tune8 3 回目: 一定の押す力 + 周期の加速（BoostMode 2）" + NL
     + T + "bool ProtoZoneBounce(float Nx, float Ny, float Vn);   // tune8 3 回目: 敵の拠点の手前の見えない壁で跳ね返す（true = 跳ね返した = 前の「内向きの速度を消す」を通らない）")
s = tp.rep(s, a, b)
tp.save("XGearCCMovement.h", s)

# ---------------- Movement.cpp ----------------
s = tp.load("XGearCCMovement.cpp")
# ProtoEnter: この刻みを試作で踏むかの旗・周期の時計の戻し
a = T + "if (!bOk) { bProtoBoost = false; }" + NL + T + "return bOk;"
assert s.count(a) == 1, s.count(a)
b = (T + "if (!bOk) { bProtoBoost = false; ProtoPulseClk = 0.f; bProtoPulse = false; }" + NL
     + T + "bProtoStepThis = bOk;   // 🔴 tune8 3 回目: Space なしの跳ね返りの門（宙・飛行・突進の刻みでは偽）" + NL
     + T + "return bOk;")
s = s.replace(a, b)
# ブーストの枝の振り分け
a = T * 2 + "if (P.BoostMode == 1) { ProtoBoostFb(Dt, T, bBounceWin, VF, VR); }"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, T * 2 + "if (P.BoostMode == 2) { ProtoBoostPulse(Dt, T, bBounceWin, VF, VR); }   // 🔴 tune8 3 回目: 一定の押す力 + 周期の加速（組 6〜8）" + NL + T * 2 + "else if (P.BoostMode == 1) { ProtoBoostFb(Dt, T, bBounceWin, VF, VR); }")
# 地上の枝: 周期の時計を戻す + 跳ね返った直後の窓
a = (T * 2 + "VF = FMath::FInterpConstantTo(VF, Target, Dt, Rate);" + NL + T * 2 + "VR *= FMath::Exp(-Grip() * Dt);")
assert s.count(a) == 1, s.count(a)
b = (T * 2 + "ProtoPulseClk = 0.f; bProtoPulse = false;   // 🔴 tune8 3 回目: Space を離した = 周期を止める（次に押した瞬間が 1 回目）" + NL
     + T * 2 + "if (P.bBounceAlways && bBounceWin && !bBrake)" + NL
     + T * 2 + "{" + NL
     + T * 3 + "// 🔴 tune8 3 回目: Space なしで跳ね返った直後の窓 = W も牛歩も掛けず、浮いている時と同じ収まりで流す（地上のグリップ 16 /s だと戻る速さが 0.06 秒で消える = 跳ね返って見えない）" + NL
     + T * 3 + "const float DragW = FMath::Max(0.f, P.ThrustMps2) / FMath::Max(1.f, VMaxMps * FMath::Clamp(P.BoostK, 0.2f, 3.f));" + NL
     + T * 3 + "const float KW = FMath::Exp(-(FMath::Max(0.f, P.SlideGrip) + DragW) * Dt);" + NL
     + T * 3 + "VF *= KW; VR *= KW;" + NL
     + T * 2 + "}" + NL
     + T * 2 + "else" + NL
     + T * 2 + "{" + NL
     + T * 3 + "VF = FMath::FInterpConstantTo(VF, Target, Dt, Rate);" + NL
     + T * 3 + "VR *= FMath::Exp(-Grip() * Dt);" + NL
     + T * 2 + "}")
s = s.replace(a, b)
s = tp.rep(s, T + "bBoosting = bBoostNow && P.bBoostFx;", T + "bBoosting = bBoostNow && P.bBoostFx && (P.BoostFxMode != 2 || bProtoPulse);   // 🔴 tune8 3 回目: 見えの出し方 2 = 周期の加速の間だけ")
# 新しい関数 2 つ（ProtoBounce の前）
a = "FORCENOINLINE bool UXGearCCMovement::ProtoBounce(const FVector& N2, float Into)"
assert s.count(a) == 1
fn = ("// 🔴 tune8 3 回目: Space = どの速さでも同じ強さの一定の押す力 + 周期ごとの短い加速（Ric「以前と変わらず一定加速、押し続けで定期的に加速周期あり」）。" + NL
      + "//   周期の加速 = 押した瞬間と、その後 PeriodSec ごとに PulseSec 秒だけ、今の操作のブーストと同じ強さ（役の加速 × BoostAccK）。上限（役の最高速 × CapK）まで持ち上げる。" + NL
      + "//   一定の押す力 = 役の加速 × BaseAccK。届くのは巡航の速さ（上限 × CruiseK）まで。巡航より速い間は 役の加速 × OverDecK でゆっくり落ちる = 上限に着いた後も周期ごとに「持ち上がって戻る」が続く。" + NL
      + "//   W を押している間は、通常の最高速までは W の加速（今の操作と同じ）も効く = 止まった所から W + Space は W より遅くならない。" + NL
      + "//   横すべりの収まりは組 3〜5 と同じ決まり（強い組の滑りの手触り）。" + NL
      + "FORCENOINLINE void UXGearCCMovement::ProtoBoostPulse(float Dt, float T, bool bBounceWin, float& VF, float& VR)" + NL
      + "{" + NL
      + T + "const FProtoCfg& P = Proto;" + NL
      + T + "const float VRef = FMath::Max(1.f, VMaxMps);" + NL
      + T + "const float VCap = (P.CapK > 0.01f) ? VRef * P.CapK : FMath::Max(VRef, P.CeilMps);" + NL
      + T + "const float VCruise = VCap * FMath::Clamp(P.CruiseK, 0.1f, 1.f);" + NL
      + T + "const float Per = FMath::Max(0.2f, P.PeriodSec);" + NL
      + T + "const bool bPulse = FMath::Fmod(ProtoPulseClk, Per) < FMath::Clamp(P.PulseSec, 0.f, Per);" + NL
      + T + "if (bPulse && !bProtoPulse) { ++ProtoPulses; }" + NL
      + T + "bProtoPulse = bPulse;" + NL
      + T + "ProtoPulseClk += Dt;" + NL
      + T + "const float Sp = FMath::Sqrt(VF * VF + VR * VR);" + NL
      + T + "const float Lim = bPulse ? VCap : VCruise;" + NL
      + T + "float Push = (Sp < Lim) ? (bPulse ? AccMps2 * BoostAccK * FMath::Max(0.f, P.PulseK) : AccMps2 * FMath::Max(0.f, P.BaseAccK)) : 0.f;" + NL
      + T + "if (T > 0.01f && VF < VRef * FMath::Clamp(P.NormK, 0.1f, 2.f)) { Push = FMath::Max(Push, AccMps2 * FMath::Max(0.1f, P.AccK)); }   // W = 通常の最高速までは W の加速" + NL
      + T + "if (T < -0.5f) { Push *= -0.5f; }                                                     // S = 後ろへ弱く押す（tune7 と同じ）" + NL
      + T + "if ((P.Assist & 1) != 0 && bBounceWin) { Push = 0.f; }                                 // 補助 1: 跳ね返った直後は押さない" + NL
      + T + "VF += Push * Dt;" + NL
      + T + "const float Sp2 = FMath::Sqrt(VF * VF + VR * VR);" + NL
      + T + "if (Sp2 > 0.01f)" + NL
      + T + "{" + NL
      + T * 2 + "float Want = Sp2;" + NL
      + T * 2 + "if (Sp2 > VCap) { Want = (Sp <= VCap) ? VCap : FMath::Max(VCap, Sp2 - P.CoastMps2 * Dt); }                 // 上限は越えない（越えていた時は落ちる率で上限へ）" + NL
      + T * 2 + "else if (!bPulse && Sp2 > VCruise) { Want = FMath::Max(VCruise, Sp2 - AccMps2 * FMath::Max(0.f, P.OverDecK) * Dt); }   // 巡航より速い間はゆっくり落ちる" + NL
      + T * 2 + "if (Want != Sp2) { const float K = Want / Sp2; VF *= K; VR *= K; }" + NL
      + T + "}" + NL
      + T + "const float Drag = FMath::Max(0.f, P.ThrustMps2) / FMath::Max(1.f, VRef * FMath::Clamp(P.BoostK, 0.2f, 3.f));" + NL
      + T + "float G = FMath::Max(0.f, P.SlideGrip) + Drag;" + NL
      + T + "if ((P.Assist & 2) != 0 && FMath::Abs(VR) > P.SlideCapK * VCap) { G = 4.f * FMath::Max(0.f, P.SlideGrip) + Drag; }   // 補助 2: 滑りすぎの抑え" + NL
      + T + "VR *= FMath::Exp(-G * Dt);" + NL
      + T + "ProtoLastPushMps2 = Push;" + NL
      + T + "ProtoCapMps = VCap;" + NL
      + "}" + NL + NL
      + "// 🔴 tune8 3 回目: 敵の拠点の手前の見えない壁（区画の円の縁へ押し戻す所）でも跳ね返す。N = 区画の中心から外向き・Vn < 0 = 内向きの速さ（壁の Into と同じ向きの決まり）" + NL
      + "FORCENOINLINE bool UXGearCCMovement::ProtoZoneBounce(float Nx, float Ny, float Vn)" + NL
      + "{" + NL
      + T + "const bool bLive = (bProtoBoost || (Proto.bBounceAlways && bProtoStepThis)) && !bDropping && !bFlying;" + NL
      + T + "if (Vn < -1.f * M2Cm) { ++ProtoHitSerial; ProtoHitKind = 2; ProtoHitInMps = Velocity.Size2D() / M2Cm; ProtoHitIntoMps = -Vn / M2Cm; bProtoHitBounced = false; bProtoHitSpace = bProtoBoost; }" + NL
      + T + "const float MinMps = Proto.BounceMinMps * (((Proto.Assist & 8) != 0) ? (1.f + ProtoBounceHeat) : 1.f);" + NL
      + T + "if (!Proto.bZoneBounce || !bLive || Vn >= -MinMps * M2Cm) { return false; }" + NL
      + T + "float E = FMath::Clamp(Proto.Bounce, 0.f, 1.f);" + NL
      + T + "if (Proto.BounceMaxMps >= 0.f && -Vn * E > Proto.BounceMaxMps * M2Cm) { E = Proto.BounceMaxMps * M2Cm / -Vn; }" + NL
      + T + "Velocity.X -= Nx * Vn * (1.f + E);" + NL
      + T + "Velocity.Y -= Ny * Vn * (1.f + E);" + NL
      + T + "ProtoBounceT = FMath::Max(0.f, Proto.BounceCutS);" + NL
      + T + "ProtoBounceHeat += 1.f;" + NL
      + T + "ProtoLastBounceMps = -Vn * E / M2Cm;" + NL
      + T + "++ProtoBounces;" + NL
      + T + "++ProtoZoneBounces;" + NL
      + T + "bProtoHitBounced = true;" + NL
      + T + "return true;" + NL
      + "}" + NL + NL)
s = s.replace(a, fn + a)
# ProtoBounce: Space なしでも・計器
a = T + "if (!bProtoBoost || Into >= -MinMps * M2Cm || bDropping || bFlying) { return false; }"
assert s.count(a) == 1, s.count(a)
b = (T + "// 🔴 tune8 3 回目: Space を押していなくても跳ね返る組（bBounceAlways）= この刻みを試作の式で踏んだ時（宙・飛行・突進の刻みは別）。組 0〜5 = 前のまま（Space の間だけ）" + NL
     + T + "const bool bLive = (bProtoBoost || (Proto.bBounceAlways && bProtoStepThis)) && !bDropping && !bFlying;" + NL
     + T + "if (Into < -1.f * M2Cm) { ++ProtoHitSerial; ProtoHitKind = 0; ProtoHitInMps = Velocity.Size2D() / M2Cm; ProtoHitIntoMps = -Into / M2Cm; bProtoHitBounced = false; bProtoHitSpace = bProtoBoost; }" + NL
     + T + "if (!bLive || Into >= -MinMps * M2Cm) { return false; }")
s = s.replace(a, b)
a = T + "++ProtoBounces;" + NL + T + "return true;" + NL + "}" + NL + NL + "void UXGearCCMovement::StepOnce(float Dt)"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, T + "++ProtoBounces;" + NL + T + "bProtoHitBounced = true;" + NL + T + "return true;" + NL + "}" + NL + NL + "void UXGearCCMovement::StepOnce(float Dt)")
# StepOnce: 見えない壁の所に枝 1 つ
a = T * 4 + "if (Vn < 0.f) { Velocity.X -= N.X * Vn; Velocity.Y -= N.Y * Vn; }"
assert s.count(a) == 1, s.count(a)
b = (T * 4 + "if (bProto && ProtoZoneBounce(N.X, N.Y, Vn)) { }   // 🔴 tune8 3 回目: 試作の跳ね返り（口が切 = bProto は偽 = 下の前の式そのまま）" + NL
     + T * 4 + "else if (Vn < 0.f) { Velocity.X -= N.X * Vn; Velocity.Y -= N.Y * Vn; }")
s = s.replace(a, b)
tp.save("XGearCCMovement.cpp", s)

# ---------------- Pawn ----------------
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, "static int32 GXGearCCProtoSet = 3;   // 🔴 tune8: 既定 = 組 3（tune8 の形）。1 = tune7 の既定",
           "static int32 GXGearCCProtoSet = 7;   // 🔴 tune8 3 回目: 既定 = 組 7（最高速 = 組 4 の 90%）。3 = tune8 の 2 回目の既定・1 = tune7 の既定")
s = tp.rep(s, "CC 操作の試作の組: 3 = 既定 = tune8（強い組の浮きと滑り + 今の操作の速さと加速 + ブーストの押す力が速さに応じて強くなる）/ 4 = tune8 おとなしい / 5 = tune8 強い / 0・1・2 = tune7 のおとなしい・既定・強い（1 行で tune7 の既定へ = 1）。",
           "CC 操作の試作の組: 7 = 既定 = 3 回目（Space なしでも跳ね返る・戻る速さの上限なし・Space = 一定の押す力 + 周期の加速・最高速 = 組 4 の 90%）/ 6 = 同 100% / 8 = 同 80% / 3・4・5 = 2 回目（速いほど強く押す）の既定・おとなしい・強い / 0・1・2 = tune7 のおとなしい・既定・強い。")
a = "static int32 GXGearCCProtoMode = -1;"
b = (a + NL
     + "static float GXGearCCProtoPeriod = -1.f, GXGearCCProtoPulseSec = -1.f, GXGearCCProtoBaseAcc = -1.f, GXGearCCProtoCruise = -1.f, GXGearCCProtoPulseK = -1.f, GXGearCCProtoOverDec = -1.f, GXGearCCProtoLogSec = 0.5f;" + NL
     + "static int32 GXGearCCProtoBounceAlways = -1, GXGearCCProtoZoneBounce = -1;" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoPeriod(TEXT(\"xgear.CCProtoPeriod\"), GXGearCCProtoPeriod, TEXT(\"CC 試作 3 回目: Space の周期の加速の周期 秒（−1 = 組 = 2.4・もう 1 つの候補 = 2.0）\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoPulseSec(TEXT(\"xgear.CCProtoPulseSec\"), GXGearCCProtoPulseSec, TEXT(\"CC 試作 3 回目: 周期の加速の長さ 秒（−1 = 組 = 0.25）\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoPulseK(TEXT(\"xgear.CCProtoPulseK\"), GXGearCCProtoPulseK, TEXT(\"CC 試作 3 回目: 周期の加速の強さ = 今の操作のブーストの加速 × これ（−1 = 組 = 1.0）\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoBaseAcc(TEXT(\"xgear.CCProtoBaseAcc\"), GXGearCCProtoBaseAcc, TEXT(\"CC 試作 3 回目: Space の一定の押す力 = 役の加速 × これ（−1 = 組 = 0.16）\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoCruise(TEXT(\"xgear.CCProtoCruise\"), GXGearCCProtoCruise, TEXT(\"CC 試作 3 回目: 一定の押す力が届く速さ = 上限 × これ（−1 = 組 = 0.88・1.0 = 上限まで一定の押す力だけで届く）\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoOverDec(TEXT(\"xgear.CCProtoOverDec\"), GXGearCCProtoOverDec, TEXT(\"CC 試作 3 回目: 巡航より速い間に落ちる率 = 役の加速 × これ（−1 = 組 = 0.08）\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoBounceAlways(TEXT(\"xgear.CCProtoBounceAlways\"), GXGearCCProtoBounceAlways, TEXT(\"CC 試作 3 回目: 1 = Space を押していなくても跳ね返る / 0 = Space の間だけ（tune7・2 回目）/ −1 = 組\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoZoneBounce(TEXT(\"xgear.CCProtoZoneBounce\"), GXGearCCProtoZoneBounce, TEXT(\"CC 試作 3 回目: 1 = 敵の拠点の手前の見えない壁でも跳ね返る / 0 = 止まる（前）/ −1 = 組\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoLogSec(TEXT(\"xgear.CCProtoLogSec\"), GXGearCCProtoLogSec, TEXT(\"CC 試作: 速さと状態の行 [CC-PROTO] の間隔 秒（既定 0.5・測りのランは 0.1）\"));")
s = tp.rep(s, a, b)
a = T + "struct FCCProtoSet { const TCHAR* Name; float Idle, NormK, AccK, Thrust, BoostK, Slide, BrakeK, Bounce, ReturnK, TurnK, LiftCm, Coast; int32 Assist; int32 Mode; float FbBase, FbGain, CapK, BounceMax; };"
b = T + "struct FCCProtoSet { const TCHAR* Name; float Idle, NormK, AccK, Thrust, BoostK, Slide, BrakeK, Bounce, ReturnK, TurnK, LiftCm, Coast; int32 Assist; int32 Mode; float FbBase, FbGain, CapK, BounceMax; float BaseAcc, PulseSec, Period, Cruise, OverDec; int32 BounceAlways, ZoneBounce; };"
s = tp.rep(s, a, b)
a = T + "const FCCProtoSet GCCProtoSets[6] = {"
s = tp.rep(s, a, T + "//   🔴 tune8 3 回目: 組 6〜8 = 組 4 の浮きと滑りのまま + ブーストの形 2（一定の押す力 + 周期の加速）+ Space なしでも跳ね返る + 見えない壁でも跳ね返る + 戻る速さの上限なし。最高速 = 組 4（× 1.5）の 100% / 90% / 80%" + NL
           + T + "//      組 0〜5 の行の末尾（一定の押す力〜見えない壁）は書いていない = 0 = 使わない / 前のまま" + NL
           + T + "const FCCProtoSet GCCProtoSets[9] = {")
a = T * 2 + "{ TEXT(\"tune8 強い\"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 1, 1.f, 1.00f, 2.2f, 16.f } };"
assert s.count(a) == 1, s.count(a)
b = (T * 2 + "{ TEXT(\"tune8 強い\"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 1, 1.f, 1.00f, 2.2f, 16.f }," + NL
     + T * 2 + "//                                                                                                                形 （元 伸び = 使わない）上限 戻る上限 ｜ 一定  脈の秒 周期  巡航   落ち   Space なし 見えない壁" + NL
     + T * 2 + "{ TEXT(\"3 回目 100%\"),      2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 2, 1.f, 0.f, 1.50f, -1.f,   0.16f, 0.25f, 2.4f, 0.88f, 0.08f, 1, 1 }," + NL
     + T * 2 + "{ TEXT(\"3 回目 90%（既定）\"), 2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 2, 1.f, 0.f, 1.35f, -1.f,   0.16f, 0.25f, 2.4f, 0.88f, 0.08f, 1, 1 }," + NL
     + T * 2 + "{ TEXT(\"3 回目 80%\"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 2, 1.f, 0.f, 1.20f, -1.f,   0.16f, 0.25f, 2.4f, 0.88f, 0.08f, 1, 1 } };")
s = s.replace(a, b)
assert s.count("FMath::Clamp(GXGearCCProtoSet, 0, 5)") == 2, s.count("FMath::Clamp(GXGearCCProtoSet, 0, 5)")
s = s.replace("FMath::Clamp(GXGearCCProtoSet, 0, 5)", "FMath::Clamp(GXGearCCProtoSet, 0, 8)")
a = T * 2 + "C.BounceMaxMps = GXGearCCProtoBounceMax >= 0.f ? ((GXGearCCProtoBounceMax >= 998.f) ? -1.f : GXGearCCProtoBounceMax) : S.BounceMax;"
b = (a + NL
     + T * 2 + "// 🔴 tune8 3 回目" + NL
     + T * 2 + "C.BaseAccK = Pick(GXGearCCProtoBaseAcc, S.BaseAcc); C.PulseSec = Pick(GXGearCCProtoPulseSec, S.PulseSec); C.PeriodSec = (GXGearCCProtoPeriod > 0.f) ? GXGearCCProtoPeriod : ((S.Period > 0.f) ? S.Period : 2.4f);" + NL
     + T * 2 + "C.PulseK = Pick(GXGearCCProtoPulseK, 1.f); C.CruiseK = Pick(GXGearCCProtoCruise, (S.Cruise > 0.f) ? S.Cruise : 0.88f); C.OverDecK = Pick(GXGearCCProtoOverDec, S.OverDec);" + NL
     + T * 2 + "C.bBounceAlways = (GXGearCCProtoBounceAlways >= 0) ? (GXGearCCProtoBounceAlways != 0) : (S.BounceAlways != 0);" + NL
     + T * 2 + "C.bZoneBounce = (GXGearCCProtoZoneBounce >= 0) ? (GXGearCCProtoZoneBounce != 0) : (S.ZoneBounce != 0);" + NL
     + T * 2 + "C.BoostFxMode = (GXGearCCProtoBoostFx == 2) ? 2 : 1;")
s = tp.rep(s, a, b)
s = tp.rep(s, "CC 試作: 1 = Space の間 今のブーストの見え（画角 +8°・アーム +0.4 m・ブラー）を出す（既定）/ 0 = 出さ", "CC 試作: 1 = Space の間 今のブーストの見え（画角 +8°・アーム +0.4 m・ブラー）を出す（既定）/ 2 = 周期の加速の間だけ出す（3 回目の組）/ 0 = 出さ")
# 入の続きの行（3 回目）
a = T * 2 + "else { UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 切（今の操作へ戻った）"
assert s.count(a) == 1, s.count(a)
b = (T * 2 + "if (bOn)" + NL
     + T * 2 + "{" + NL
     + T * 3 + "UXGearCCMovement::FProtoCfg C9; CCProtoFill(C9);" + NL
     + T * 3 + "const float Cap9 = (C9.CapK > 0.01f) ? Move->VMaxMps * C9.CapK : FMath::Max(Move->VMaxMps, C9.CeilMps);" + NL
     + T * 3 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 入の続き（3 回目）: ブーストの形 %d（2 = 一定の押す力 + 周期の加速）・一定の押す力 %.2f m/s²（役の加速 %.1f × %.2f・巡航 %.2f m/s = 上限 × %.2f まで）・周期 %.1f 秒ごとに %.2f 秒の加速 %.1f m/s²（今の操作のブーストの加速 = 役の加速 × %.2f・さらに × %.2f）・上限 %.2f m/s（役の最高速 × %.2f）・巡航より速い間に落ちる率 %.2f m/s² ｜ Space なしの跳ね返り %d・見えない壁の跳ね返り %d・戻る速さの上限 %.1f m/s（負 = 無し）・見えの出し方 %d\")," + NL
     + T * 3 + "       C9.BoostMode, Move->AccMps2 * C9.BaseAccK, Move->AccMps2, C9.BaseAccK, Cap9 * C9.CruiseK, C9.CruiseK, C9.PeriodSec, C9.PulseSec, Move->AccMps2 * Move->BoostAccK * C9.PulseK, Move->BoostAccK, C9.PulseK," + NL
     + T * 3 + "       Cap9, C9.CapK, Move->AccMps2 * C9.OverDecK, C9.bBounceAlways ? 1 : 0, C9.bZoneBounce ? 1 : 0, C9.BounceMaxMps, C9.BoostFxMode);" + NL
     + T * 2 + "}" + NL
     + a)
s = s.replace(a, b)
# 当たりと周期の加速の行（記録の行の前）
a = T + "if ((bOn && GXGearCCProtoLog != 0) || (GXGearCCProtoLog == 2 && Move && IsLocallyControlled() && IsPlayerControlled() && !Move->bBotIn))"
assert s.count(a) == 1, s.count(a)
b = (T + "if (bOn && Move && GXGearCCProtoLog != 0)" + NL
     + T + "{" + NL
     + T * 2 + "// 🔴 tune8 3 回目: 当たり 1 回ごとの行（面へ 1 m/s より速い当たり）と、周期の加速 1 回ごとの行" + NL
     + T * 2 + "if (Move->ProtoHitSerial != ProtoHitSeen)" + NL
     + T * 2 + "{" + NL
     + T * 3 + "ProtoHitSeen = Move->ProtoHitSerial;" + NL
     + T * 3 + "const FVector2D Mh = MapXY();" + NL
     + T * 3 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO-HIT] n=%d 種類 %s ｜ 当たる前 %.2f m/s（面へ %.2f）→ 後 %.2f m/s ｜ 跳ね返った %d・Space %d ｜ 位置 (%.1f, %.1f) 高さ %.2f m\")," + NL
     + T * 3 + "       Move->ProtoHitSerial, Move->ProtoHitKind == 2 ? TEXT(\"見えない壁\") : TEXT(\"壁\"), Move->ProtoHitInMps, Move->ProtoHitIntoMps, Move->Velocity.Size2D() / M2Cm," + NL
     + T * 3 + "       Move->bProtoHitBounced ? 1 : 0, Move->bProtoHitSpace ? 1 : 0, Mh.X, Mh.Y, GetActorLocation().Z / M2Cm);" + NL
     + T * 2 + "}" + NL
     + T * 2 + "if (Move->ProtoPulses != ProtoPulseSeen)" + NL
     + T * 2 + "{" + NL
     + T * 3 + "ProtoPulseSeen = Move->ProtoPulses;" + NL
     + T * 3 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO-PULSE] n=%d ｜ 速さ %.2f m/s・周期の時計 %.2f 秒\"), Move->ProtoPulses, Move->Velocity.Size2D() / M2Cm, Move->ProtoPulseClk);" + NL
     + T * 2 + "}" + NL
     + T + "}" + NL
     + a)
s = s.replace(a, b)
# 記録の行の間隔の口・測りの踏み車（出荷の版に無い）
s = tp.rep(s, T * 2 + "if (ProtoLogT >= 0.5f)", T * 2 + "if (ProtoLogT >= FMath::Max(0.05f, GXGearCCProtoLogSec))")
a = T + "FString GCCProtoKeysWant;"
b = (a + NL
     + T + "// 🔴 tune8 3 回目の測り: 直線の上の踏み車 = 盤面の y が y1 を越えたら y0 へ戻す（速度と向きはそのまま）= 25 秒 押し続けた時の速さの時間の流れを、平らな直線 80 m で測るため" + NL
     + T + "FString GCCProtoWrap;" + NL
     + T + "FAutoConsoleCommand CmdCCProtoWrap(TEXT(\"xgear.CCProtoWrap\"), TEXT(\"CC 試作の測りのリグ: <y0> <y1> = 自機の盤面の y が y1 を越えたら y0 へ戻す（速度はそのまま・引数なし = 切）\")," + NL
     + T * 2 + "FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& A) { GCCProtoWrap = (A.Num() >= 2) ? (A[0] + TEXT(\":\") + A[1]) : FString(); }));")
s = tp.rep(s, a, b)
a = T * 2 + "if (IsLocallyControlled() && GCCProtoTurnLeft > 0.f)"
assert s.count(a) == 1, s.count(a)
b = (T * 2 + "if (IsLocallyControlled() && !GCCProtoWrap.IsEmpty())" + NL
     + T * 2 + "{" + NL
     + T * 3 + "FString W0, W1;" + NL
     + T * 3 + "if (GCCProtoWrap.Split(TEXT(\":\"), &W0, &W1))" + NL
     + T * 3 + "{" + NL
     + T * 4 + "const float Y0 = FCString::Atof(*W0), Y1 = FCString::Atof(*W1);" + NL
     + T * 4 + "if (Y1 > Y0 && MapXY().Y > Y1) { SetActorLocation(GetActorLocation() + FVector(0.f, (Y1 - Y0) * 100.f, 0.f), false, nullptr, ETeleportType::TeleportPhysics); }   // 盤面の +y = 世界の −Y" + NL
     + T * 3 + "}" + NL
     + T * 2 + "}" + NL
     + a)
s = s.replace(a, b)
tp.save("XGearCCPawn.cpp", s)

s = tp.load("XGearCCPawn.h")
s = tp.rep(s, T + "bool bViewKeyPrev = false;", T + "int32 ProtoHitSeen = 0, ProtoPulseSeen = 0;   // tune8 3 回目: 当たりと周期の加速の行を出した番号" + NL + T + "bool bViewKeyPrev = false;")
tp.save("XGearCCPawn.h", s)
tp.commit()
print("r1 ok")
