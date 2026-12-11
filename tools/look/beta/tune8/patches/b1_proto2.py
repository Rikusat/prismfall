# -*- coding: utf-8 -*-
# tune8 段 B（Ric 2026-12-12 00:34）: 操作の試作の 2 回目。口 xgear.CCProto のまま・既定 = 切。
#   ① 浮く力と滑り = tune7 の強い組（組 2）の値のまま（浮き 18 cm・滑り 0.4 /s・跳ね返り 0.75・落ちる率 6・向き直り 1.3・牛歩 2.0）
#   ② 基本の速さと加速 = 今の操作と同じ（W の最高速 = 役の最高速 × 1.0・W の加速 = 役の加速 × 1.0）
#   ③ ブースト（Space を押している間ずっと = tune7 のまま・残量なし）の押す力が、その時の速さに応じて強くなる:
#        押す力 m/s² = 役の加速 × (FbBaseK + FbGain × 速さ ÷ 役の最高速)   … 速いほどもっと速く（押す力が速さに比例して増える = 指数で伸びる）
#        速さの上限 = 役の最高速 × CapK（上限の手前 15% で押す力をなめらかに 0 へ）。CapK ≤ 0 = 上限なし = 技術の天井 60 m/s
#   ④ 跳ね返りで戻る速さの上限（速くなった分 壁で強く跳ね返りすぎない）= BounceMaxMps
#   ⑤ 組: 0・1・2 = tune7 のまま（1 行で tune7 の既定へ = xgear.CCProtoSet 1）/ 3 = tune8 の既定（新しい既定）/ 4 = tune8 おとなしい / 5 = tune8 強い
#   StepOnce は触らない（試作の式の中だけ・新しい関数 ProtoBoostFb）。口が切 = bProto は偽 = 前の式のまま。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL

# ---- Movement.h ----
s = tp.load("XGearCCMovement.h")
a = T * 2 + "bool bBoostFx = true;      // Space の間 bBoosting を立てる = 今のブーストの見え（画角 +8°・アーム +0.4 m・ブラー）をそのまま出す"
b = (a + NL
     + T * 2 + "// 🔴 tune8（Ric 2026-12-12 00:34「加速ターボ力を機体がその時出しているスピードに応じて強くなるようにしてください。早ければもっと早くという循環です。」）" + NL
     + T * 2 + "int32 BoostMode = 0;       // 0 = tune7（一定の押す力 − 速さに比例の抗力）/ 1 = tune8（押す力が速さに応じて強くなる + 速さの上限）" + NL
     + T * 2 + "float FbBaseK = 1.f;       // tune8: 押す力 m/s² = 役の加速 × (FbBaseK + FbGain × 速さ ÷ 役の最高速)" + NL
     + T * 2 + "float FbGain = 0.5f;       // tune8: 速さに応じて強くなる分（0 = 一定の押す力）" + NL
     + T * 2 + "float CapK = 1.8f;         // tune8: 速さの上限 = 役の最高速 × これ（手前 15% で押す力をなめらかに 0 へ）。≤ 0 = 上限なし = 技術の天井 CeilMps" + NL
     + T * 2 + "float CeilMps = 60.f;      // tune8: 上限なしの時の技術の天井 m/s（盤面の差し渡し 467 m を 8 秒・当たりは連続の掃引 = 抜けないが、それより上は試していない）" + NL
     + T * 2 + "float BounceMaxMps = -1.f; // tune8: 跳ね返りで戻る速さの上限 m/s（< 0 = 無し）")
s = tp.rep(s, a, b)
s = tp.rep(s, T + "float ProtoLastBounceMps = 0.f, ProtoPeakSideMps = 0.f;", T + "float ProtoLastPushMps2 = 0.f, ProtoCapMps = 0.f;   // 計器（tune8）: 最後の刻みの押す力・今の速さの上限" + NL + T + "float ProtoLastBounceMps = 0.f, ProtoPeakSideMps = 0.f;")
a = T + "void ProtoGround(float Dt, float YawDeg, const FVector& Fwd, const FVector& Right, FRotator& NewRot);"
s = tp.rep(s, a, a + NL + T + "void ProtoBoostFb(float Dt, float T, bool bBounceWin, float& VF, float& VR);   // tune8: 押す力が速さに応じて強くなるブースト（BoostMode 1）")
tp.save("XGearCCMovement.h", s)

# ---- Movement.cpp ----
s = tp.load("XGearCCMovement.cpp")
old = (T * 2 + "const float Thr = FMath::Max(0.f, P.ThrustMps2);" + NL
       + T * 2 + "const float Drag = Thr / VBoost;                                  // 行き着く速さで釣り合う抗力 /s" + NL
       + T * 2 + "float Push = Thr * ((T < -0.5f) ? -0.5f : 1.f);                   // S = 後ろへ弱く押す" + NL
       + T * 2 + "if ((P.Assist & 1) != 0 && bBounceWin) { Push = 0.f; }            // 補助 1: 跳ね返った直後は押さない（壁へ押し戻さない = 向きを立て直す間）" + NL
       + T * 2 + "VF += (Push - Drag * VF) * Dt;" + NL
       + T * 2 + "float G = FMath::Max(0.f, P.SlideGrip) + Drag;" + NL
       + T * 2 + "if ((P.Assist & 2) != 0 && FMath::Abs(VR) > P.SlideCapK * VBoost) { G = 4.f * FMath::Max(0.f, P.SlideGrip) + Drag; }   // 補助 2: 滑りすぎの抑え" + NL
       + T * 2 + "VR *= FMath::Exp(-G * Dt);" + NL)
assert s.count(old) == 1, s.count(old)
new = (T * 2 + "if (P.BoostMode == 1) { ProtoBoostFb(Dt, T, bBounceWin, VF, VR); }   // 🔴 tune8: 押す力が速さに応じて強くなる（組 3〜5）。組 0〜2 = 下の tune7 の式のまま" + NL
       + T * 2 + "else" + NL
       + T * 2 + "{" + NL
       + "".join((T + l + NL) if l else NL for l in old.rstrip(NL).split(NL))
       + T * 2 + "}" + NL)
s = s.replace(old, new)
a = "FORCENOINLINE bool UXGearCCMovement::ProtoBounce(const FVector& N2, float Into)"
assert s.count(a) == 1
fb = ("// 🔴 tune8 段 B: ブーストの押す力が、その時の速さに応じて強くなる（Ric「早ければもっと早くという循環」）。" + NL
      + "//   押す力 = 役の加速 × (FbBaseK + FbGain × 速さ ÷ 役の最高速) = 速さに比例して増える → 速さは指数で伸びる（時定数 = 役の最高速 ÷ (役の加速 × FbGain) 秒）。" + NL
      + "//   抗力は置かない = 際限なく伸びる式 → 速さの上限（役の最高速 × CapK）の手前 15% で押す力をなめらかに 0 へ。上限なし（CapK ≤ 0）= 技術の天井 CeilMps。" + NL
      + "//   横すべりの収まりは tune7 と同じ決まり（SlideGrip + 組の押す力 ÷ 組の行き着く速さ）= 強い組の滑りの手触りをそのまま保つ。" + NL
      + "FORCENOINLINE void UXGearCCMovement::ProtoBoostFb(float Dt, float T, bool bBounceWin, float& VF, float& VR)" + NL
      + "{" + NL
      + T + "const FProtoCfg& P = Proto;" + NL
      + T + "const float VRef = FMath::Max(1.f, VMaxMps);" + NL
      + T + "const float VCap = (P.CapK > 0.01f) ? VRef * P.CapK : FMath::Max(VRef, P.CeilMps);" + NL
      + T + "const float Sp = FMath::Sqrt(VF * VF + VR * VR);" + NL
      + T + "float A = AccMps2 * (FMath::Max(0.f, P.FbBaseK) + FMath::Max(0.f, P.FbGain) * Sp / VRef);" + NL
      + T + "A *= FMath::Clamp((VCap - Sp) / FMath::Max(0.5f, 0.15f * VCap), 0.f, 1.f);              // 上限の手前 15% でなめらかに 0 へ" + NL
      + T + "float Push = A * ((T < -0.5f) ? -0.5f : 1.f);                                          // S = 後ろへ弱く押す（tune7 と同じ）" + NL
      + T + "if ((P.Assist & 1) != 0 && bBounceWin) { Push = 0.f; }                                 // 補助 1: 跳ね返った直後は押さない" + NL
      + T + "VF += Push * Dt;" + NL
      + T + "const float Sp2 = FMath::Sqrt(VF * VF + VR * VR);" + NL
      + T + "if (Sp2 > VCap && Sp2 > 0.01f) { const float K = FMath::Max(VCap, Sp2 - P.CoastMps2 * Dt) / Sp2; VF *= K; VR *= K; }   // 上限より速い（加速パネル・上限を下げた直後）= 落ちる率で上限へ" + NL
      + T + "const float Drag = FMath::Max(0.f, P.ThrustMps2) / FMath::Max(1.f, VRef * FMath::Clamp(P.BoostK, 0.2f, 3.f));" + NL
      + T + "float G = FMath::Max(0.f, P.SlideGrip) + Drag;" + NL
      + T + "if ((P.Assist & 2) != 0 && FMath::Abs(VR) > P.SlideCapK * VCap) { G = 4.f * FMath::Max(0.f, P.SlideGrip) + Drag; }   // 補助 2: 滑りすぎの抑え（上限の速さに対して）" + NL
      + T + "VR *= FMath::Exp(-G * Dt);" + NL
      + T + "ProtoLastPushMps2 = Push;" + NL
      + T + "ProtoCapMps = VCap;" + NL
      + "}" + NL + NL)
s = s.replace(a, fb + a)
a = (T + "const float E = FMath::Clamp(Proto.Bounce, 0.f, 1.f);" + NL + T + "Velocity -= N2 * (Into * (1.f + E));")
assert s.count(a) == 1, s.count(a)
b = (T + "float E = FMath::Clamp(Proto.Bounce, 0.f, 1.f);" + NL
     + T + "if (Proto.BounceMaxMps >= 0.f && -Into * E > Proto.BounceMaxMps * M2Cm) { E = Proto.BounceMaxMps * M2Cm / -Into; }   // 🔴 tune8: 戻る速さの上限（速い当たりで強く跳ね返りすぎない）" + NL
     + T + "Velocity -= N2 * (Into * (1.f + E));")
s = s.replace(a, b)
tp.save("XGearCCMovement.cpp", s)

# ---- Pawn.cpp ----
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, "static int32 GXGearCCProtoSet = 1;", "static int32 GXGearCCProtoSet = 3;   // 🔴 tune8: 既定 = 組 3（tune8 の形）。1 = tune7 の既定")
s = tp.rep(s, "CC 操作の試作の組: 0 = おとなしい / 1 = 既定 / 2 = 強い（滑り・押す力・行き着く速さ・跳ね返りが変わる）。",
           "CC 操作の試作の組: 3 = 既定 = tune8（強い組の浮きと滑り + 今の操作の速さと加速 + ブーストの押す力が速さに応じて強くなる）/ 4 = tune8 おとなしい / 5 = tune8 強い / 0・1・2 = tune7 のおとなしい・既定・強い（1 行で tune7 の既定へ = 1）。")
a = "static float GXGearCCProtoBounceMin = -1.f;"
b = (a + NL
     + "static int32 GXGearCCProtoMode = -1;" + NL
     + "static float GXGearCCProtoFbBase = -1.f, GXGearCCProtoFbGain = -1.f, GXGearCCProtoCap = -1.f, GXGearCCProtoBounceMax = -1.f;" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoMode(TEXT(\"xgear.CCProtoMode\"), GXGearCCProtoMode, TEXT(\"CC 試作 tune8: ブーストの形（−1 = 組）: 1 = 押す力が速さに応じて強くなる + 速さの上限 / 0 = tune7（一定の押す力 − 抗力）\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoFbBase(TEXT(\"xgear.CCProtoFbBase\"), GXGearCCProtoFbBase, TEXT(\"CC 試作 tune8: ブーストの押す力の元 = 役の加速 × これ（止まっている時の押す力・−1 = 組）\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoFbGain(TEXT(\"xgear.CCProtoFbGain\"), GXGearCCProtoFbGain, TEXT(\"CC 試作 tune8: 速いほど強くなる分 = 役の加速 × これ × 速さ ÷ 役の最高速（0 = 一定の押す力・−1 = 組）\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoCap(TEXT(\"xgear.CCProtoCap\"), GXGearCCProtoCap, TEXT(\"CC 試作 tune8: 速さの上限 = 役の最高速 × これ（0 = 上限なし = 技術の天井 60 m/s・−1 = 組）\"));" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCProtoBounceMax(TEXT(\"xgear.CCProtoBounceMax\"), GXGearCCProtoBounceMax, TEXT(\"CC 試作 tune8: 跳ね返りで戻る速さの上限 m/s（999 = 無し・−1 = 組）\"));")
s = tp.rep(s, a, b)
a = T + "struct FCCProtoSet { const TCHAR* Name; float Idle, NormK, AccK, Thrust, BoostK, Slide, BrakeK, Bounce, ReturnK, TurnK, LiftCm, Coast; int32 Assist; };"
b = T + "struct FCCProtoSet { const TCHAR* Name; float Idle, NormK, AccK, Thrust, BoostK, Slide, BrakeK, Bounce, ReturnK, TurnK, LiftCm, Coast; int32 Assist; int32 Mode; float FbBase, FbGain, CapK, BounceMax; };"
s = tp.rep(s, a, b)
a = (T + "const FCCProtoSet GCCProtoSets[3] = {" + NL
     + T * 2 + "{ TEXT(\"おとなしい\"), 1.2f, 0.70f, 1.0f, 14.f, 1.05f, 3.0f, 1.0f, 0.35f, 1.0f, 1.0f, 8.f, 10.f, 15 }," + NL
     + T * 2 + "{ TEXT(\"既定\"),       1.5f, 0.70f, 1.0f, 16.f, 1.15f, 1.2f, 1.0f, 0.55f, 1.0f, 1.0f, 12.f, 8.f, 15 }," + NL
     + T * 2 + "{ TEXT(\"強い\"),       2.0f, 0.75f, 1.2f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15 } };")
assert s.count(a) == 1, s.count(a)
b = (T + "//   🔴 tune8: 組 3〜5 = 強い組（組 2）の浮き・滑り・跳ね返り・落ちる率・向き直り・牛歩のまま + 通常の速さと加速 = 今の操作（× 1.0）+ ブーストの形 1（押す力 = 役の加速 × (元 + 伸び × 速さ ÷ 役の最高速)・上限 = 役の最高速 × 上限）" + NL
     + T + "//                                                                                                                 形  元    伸び  上限  戻る速さの上限" + NL
     + T + "const FCCProtoSet GCCProtoSets[6] = {" + NL
     + T * 2 + "{ TEXT(\"tune7 おとなしい\"), 1.2f, 0.70f, 1.0f, 14.f, 1.05f, 3.0f, 1.0f, 0.35f, 1.0f, 1.0f, 8.f, 10.f, 15, 0, 1.f, 0.5f, 1.8f, -1.f }," + NL
     + T * 2 + "{ TEXT(\"tune7 既定\"),       1.5f, 0.70f, 1.0f, 16.f, 1.15f, 1.2f, 1.0f, 0.55f, 1.0f, 1.0f, 12.f, 8.f, 15, 0, 1.f, 0.5f, 1.8f, -1.f }," + NL
     + T * 2 + "{ TEXT(\"tune7 強い\"),       2.0f, 0.75f, 1.2f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 0, 1.f, 0.5f, 1.8f, -1.f }," + NL
     + T * 2 + "{ TEXT(\"tune8 既定\"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 1, 1.f, 0.50f, 1.8f, 16.f }," + NL
     + T * 2 + "{ TEXT(\"tune8 おとなしい\"), 2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 1, 1.f, 0.25f, 1.5f, 16.f }," + NL
     + T * 2 + "{ TEXT(\"tune8 強い\"),       2.0f, 1.00f, 1.0f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15, 1, 1.f, 1.00f, 2.2f, 16.f } };")
s = s.replace(a, b)
assert s.count("FMath::Clamp(GXGearCCProtoSet, 0, 2)") == 2, s.count("FMath::Clamp(GXGearCCProtoSet, 0, 2)")
s = s.replace("FMath::Clamp(GXGearCCProtoSet, 0, 2)", "FMath::Clamp(GXGearCCProtoSet, 0, 5)")
a = T * 2 + "C.BounceMinMps = Pick(GXGearCCProtoBounceMin, 4.f);"
b = (a + NL
     + T * 2 + "// 🔴 tune8" + NL
     + T * 2 + "C.BoostMode = GXGearCCProtoMode >= 0 ? GXGearCCProtoMode : S.Mode;" + NL
     + T * 2 + "C.FbBaseK = Pick(GXGearCCProtoFbBase, S.FbBase); C.FbGain = Pick(GXGearCCProtoFbGain, S.FbGain); C.CapK = Pick(GXGearCCProtoCap, S.CapK);" + NL
     + T * 2 + "C.BounceMaxMps = GXGearCCProtoBounceMax >= 0.f ? ((GXGearCCProtoBounceMax >= 998.f) ? -1.f : GXGearCCProtoBounceMax) : S.BounceMax;")
s = tp.rep(s, a, b)
# 入の行の後に tune8 の行
a = T * 2 + "else { UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 切（今の操作へ戻った）"
assert s.count(a) == 1, s.count(a)
b = (T * 2 + "if (bOn)" + NL
     + T * 2 + "{" + NL
     + T * 3 + "UXGearCCMovement::FProtoCfg C8; CCProtoFill(C8);" + NL
     + T * 3 + "const float Cap8 = (C8.CapK > 0.01f) ? Move->VMaxMps * C8.CapK : FMath::Max(Move->VMaxMps, C8.CeilMps);" + NL
     + T * 3 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 入の続き（tune8）: ブーストの形 %d（1 = 押す力が速さに応じて強くなる・0 = tune7）・押す力 = 役の加速 %.1f m/s² × (%.2f + %.2f × 速さ ÷ %.2f m/s) = 止まっている時 %.1f・役の最高速で %.1f・上限の 85%% で %.1f m/s² ｜ 速さの上限 %.2f m/s（役の最高速 × %.2f・0 = 上限なし = 天井 %.0f m/s）｜ 指数の時定数 %.2f 秒 ｜ 跳ね返りで戻る速さの上限 %.1f m/s（負 = 無し）\")," + NL
     + T * 3 + "       C8.BoostMode, Move->AccMps2, C8.FbBaseK, C8.FbGain, Move->VMaxMps, Move->AccMps2 * C8.FbBaseK, Move->AccMps2 * (C8.FbBaseK + C8.FbGain), Move->AccMps2 * (C8.FbBaseK + C8.FbGain * 0.85f * Cap8 / FMath::Max(1.f, Move->VMaxMps))," + NL
     + T * 3 + "       Cap8, C8.CapK, C8.CeilMps, Move->VMaxMps / FMath::Max(0.01f, Move->AccMps2 * C8.FbGain), C8.BounceMaxMps);" + NL
     + T * 2 + "}" + NL
     + a)
s = s.replace(a, b)
# 0.5 秒ごとの行に 計器・点火・押す力
a = "・壁 %d・縁 %d・降下 %d ｜ 位置 (%.1f, %.1f) 高さ %.2f m\"),"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "・壁 %d・縁 %d・降下 %d ｜ 位置 (%.1f, %.1f) 高さ %.2f m ｜ 計器 %.2f・点火 %d・押す力 %.1f m/s²・上限 %.1f m/s\"),")
a = "Move->WallHits, Move->EdgeHits, Move->DropCount, Mp.X, Mp.Y, GetActorLocation().Z / M2Cm);"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "Move->WallHits, Move->EdgeHits, Move->DropCount, Mp.X, Mp.Y, GetActorLocation().Z / M2Cm, Move->BoostMeter, Move->BoostStarts, Move->bProtoBoost ? Move->ProtoLastPushMps2 : 0.f, Move->ProtoCapMps);")
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("b1 ok")
