# -*- coding: utf-8 -*-
# tune9 段 1: 網の監査 tools/look/cc_final/net_audit_tune9_s1.md の軽い直し L1〜L9（どれも型 0 には効かない）
#   L1 分身の生まれた時に型と組と窓を本体から写す / L2 型 1 の記録の行 = 効いている組（Move->Proto・表の組の番号）を書く + 口の試作の数が既定でない時「型 1 では効かない」を 1 回
#   L3 [CC-PARITY] = 組の全部の欄 / L5 CCProtoFillTable の守り（ensure）/ L6 診断の口 = チートの口 / L7 文の直し / L8 型が届かない時の 1 行 / L9 置き直しで型 1 の窓を 0 へ
#   （L4 = 台帳の行と道具の陰性対照 = s1_p8b_registry.py）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ---- L1 分身 ----
s = tp.load("XGearCCSkills.cpp")
s = tp.ins_after(s, "if (D->Move && Of->Move) { D->Move->BoostMeter = Of->Move->BoostMeter; D->Move->bBoosting = Of->Move->bBoosting;", [
    "if (D->Move && Of->Move && Of->Move->MoveKind == 1) { D->Move->MoveKind = 1; D->Move->bProto = true; D->Move->Proto = Of->Move->Proto; D->Move->ProtoBounceN = Of->Move->ProtoBounceN; D->Move->ProtoReturnN = Of->Move->ProtoReturnN; D->Move->bProtoPrevLock = Of->Move->bProtoPrevLock; }   // 🔴 tune9 段 1（監査 s1 L1・N-10・N-14）: 生まれたフレームから本体と同じ型・組・窓（機体の Tick より先に運動が刻んでも前の式で踏まない）",
])
tp.save("XGearCCSkills.cpp", s)

# ---- L9 置き直し / L7 運動の文 ----
s = tp.load("XGearCCMovement.cpp")
s = tp.rep(s, T + "Velocity = FVector::ZeroVector;" + NL + T + "++PlaceSerial;",
           T + "Velocity = FVector::ZeroVector;" + NL + T + "ProtoBounceN = 0; ProtoReturnN = 0; bProtoPrevLock = false;   // 🔴 tune9 段 1（監査 s1 L9）: 置き直し = 型 1 の窓と前の Shift も 0 へ（型 0 では元から 0）" + NL + T + "++PlaceSerial;")
tp.save("XGearCCMovement.cpp", s)
s = tp.load("XGearCCMovement.h")
s = tp.rep(s, "//    🔴 状態の一覧（XGEAR_CC_MOVE_FIELDS）には入れていない = 網の役 Local の時だけ動く（踏み直し・照合・複製が無い）。オンラインにする時は一覧と網の姿へ足す（報告の設計のメモ）",
           "//    🔴 tune9 段 1（監査 s1 L7）: 型 1（MoveKind）では刻む機体は全部この式。次の刻みへ持ち越す欄（ProtoBounceN・ProtoReturnN・bProtoPrevLock）は状態の一覧・NetOwn・CCApplyNet に在る。ほかの欄は刻みの中だけ / 型 1 の組が使わない（補助 8・周期・見えの出し方 2）")
tp.save("XGearCCMovement.h", s)

# ---- L7 口の文 ----
s = tp.load("XGearCCCfg.cpp")
s = tp.rep(s, "替えたら試合を始め直す（xgear.CCMatch 0 → 1 か、マップを開き直す）", "替えたらマップを開き直す（規則は世界に 1 つ = 試合の始めに 1 回だけ決める）")
tp.save("XGearCCCfg.cpp", s)

# ---- L6 診断の口 = チートの口 ----
s = tp.load("XGearCCPawn.cpp")
for nm in ("CVarXGearCCSpdLog", "CVarXGearCCHitLog", "CVarXGearCCProxyLog"):
    i = s.index("static FAutoConsoleVariableRef %s(" % nm)
    j = s.index(NL, i)
    line = s[i:j]
    assert line.endswith("\"));"), line[-40:]
    s = s[:i] + line[:-2] + ", ECVF_Cheat);   // 🔴 監査 s1 L6: 診断だけ = 出荷の版では入れられない" + s[j:]
# ---- L5 組の守り ----
s = tp.rep(s, T + T + "C.RampSec = S.RampSec; C.bPulseOn = (S.PulseOff == 0);" + NL + T + T + "GCCProtoLiftCm = S.LiftCm;   // 見た目の浮き（4 回目の組 = 18 cm・全部の組で同じ）" + NL,
           T + T + "C.RampSec = S.RampSec; C.bPulseOn = (S.PulseOff == 0);" + NL + T + T + "GCCProtoLiftCm = S.LiftCm;   // 見た目の浮き（4 回目の組 = 18 cm・全部の組で同じ）" + NL
           + T + T + "ensureMsgf((C.Assist & 8) == 0 && !C.bPulseOn && C.BoostFxMode != 2, TEXT(\"[CC-MOVEKIND] 型 1 の組が状態の一覧の外の欄（補助 8 の熱・周期の時計・着いた印）を使う = N-4\"));   // 🔴 監査 s1 L5" + NL)
# ---- L2 記録の行 = 効いている組 ----
s = tp.rep(s, T + "if (bOn != bProtoWas)" + NL + T + "{" + NL + T + T + "bProtoWas = bOn;" + NL,
           T + "const bool bK1Log = Move && Move->MoveKind == 1;   // 🔴 tune9 段 1（監査 s1 L2）: 型 1 = 組はコードの表（口の試作の数は効かない）= 記録の行は効いている組を書く" + NL
           + T + "const int32 SetLog = bK1Log ? CCProtoSetTable(RoleIdx) : CCProtoSetFor(RoleIdx);" + NL
           + T + "if (bK1Log)" + NL + T + "{" + NL
           + T + T + "const bool bKnob = GXGearCCProto != 0 || GXGearCCProtoSet >= 0 || GXGearCCProtoRampSec >= 0.f || GXGearCCProtoCruise >= 0.f || GXGearCCProtoBounce >= 0.f || GXGearCCProtoCap >= 0.f || GXGearCCProtoAssist >= 0 || GXGearCCProtoPulse >= 0" + NL
           + T + T + "\t|| GXGearCCProtoPeriod > 0.f || GXGearCCProtoIdle >= 0.f || GXGearCCProtoNormK >= 0.f || GXGearCCProtoAccK >= 0.f || GXGearCCProtoSlide >= 0.f || GXGearCCProtoBounceMin >= 0.f || GXGearCCProtoBounceMax >= 0.f || GXGearCCProtoLift >= 0.f || GXGearCCProtoMode >= 0 || GXGearCCProtoBoostFx != 1;" + NL
           + T + T + "static bool bKnobWarned = false;" + NL
           + T + T + "if (bKnob && !bKnobWarned) { bKnobWarned = true; UE_LOG(LogTemp, Error, TEXT(\"[CC-MOVEKIND] 🔴 型 1 では口の試作の数（xgear.CCProto*）は効かない = 組はコードの表（ロール %d → 組 %d）。数を試すなら xgear.CCMoveKind 0 + xgear.CCProto 1（スタンドアロンだけ）\"), RoleIdx, SetLog); }" + NL
           + T + T + "if (!bKnob) { bKnobWarned = false; }" + NL
           + T + "}" + NL
           + T + "if (bOn != bProtoWas)" + NL + T + "{" + NL + T + T + "bProtoWas = bOn;" + NL)
s = tp.rep(s, "GXGearCCProto, CCProtoSetFor(RoleIdx), GCCProtoSets[CCProtoSetFor(RoleIdx)].Name, C.IdleMps,", "GXGearCCProto, SetLog, GCCProtoSets[SetLog].Name, C.IdleMps,")
s = tp.rep(s, "UXGearCCMovement::FProtoCfg C8; CCProtoFill(C8, RoleIdx);", "const UXGearCCMovement::FProtoCfg C8 = Move->Proto;   // 🔴 監査 s1 L2: 効いている組（型 1 = 表・型 0 の口の試作 = PollInput が書いた値）")
s = tp.rep(s, "UXGearCCMovement::FProtoCfg C9; CCProtoFill(C9, RoleIdx);", "const UXGearCCMovement::FProtoCfg C9 = Move->Proto;")
s = tp.rep(s, "RoleIdx, CCProtoSetFor(RoleIdx), GXGearCCProtoSet, C9.IdleMps, Cap9,", "RoleIdx, SetLog, GXGearCCProtoSet, C9.IdleMps, Cap9,")
s = tp.rep(s, T + T + T + "const int32 SetNow = CCProtoSetFor(RoleIdx);", T + T + T + "const int32 SetNow = SetLog;")
# ---- L3 [CC-PARITY] = 組の全部の欄 ----
a = s.index("const FString Kind = FString::Printf(TEXT(\"型 %d・組 Cap=")
b = s.index("UE_LOG(LogTemp, Warning, TEXT(\"[CC-PARITY] %s ｜ %s ｜ 役割 %d ｜ %s ｜ 数 VMax=")
s = s[:a] + ("const FString Kind = FString::Printf(TEXT(\"型 %d・組 Idle=%.4f;Norm=%.4f;AccK=%.4f;Thr=%.4f;BstK=%.4f;Slide=%.4f;BrkK=%.4f;Cst=%.4f;Bnc=%.4f;BMin=%.4f;BMax=%.4f;Cut=%.4f;Ret=%.4f;Turn=%.4f;SCap=%.4f;Ast=%d;Fx=%d;Mode=%d;FbB=%.4f;FbG=%.4f;Cap=%.4f;Ceil=%.4f;Base=%.4f;PlsS=%.4f;Per=%.4f;PlsK=%.4f;Crs=%.4f;Ovr=%.4f;FxM=%d;Alw=%d;Zon=%d;Ramp=%.4f;Pls=%d;Lift=%.1f\"), int32(Move->MoveKind),   // 🔴 tune9 段 1（監査 s1 L3）: 組の全部の欄（両側で同じはず・構造体の CRC は詰め物が不定 = 使わない）" + NL + T + T
           + "Pk.IdleMps, Pk.NormK, Pk.AccK, Pk.ThrustMps2, Pk.BoostK, Pk.SlideGrip, Pk.BrakeK, Pk.CoastMps2, Pk.Bounce, Pk.BounceMinMps, Pk.BounceMaxMps, Pk.BounceCutS, Pk.ReturnK, Pk.TurnK, Pk.SlideCapK, Pk.Assist, Pk.bBoostFx ? 1 : 0, Pk.BoostMode," + NL + T + T
           + "Pk.FbBaseK, Pk.FbGain, Pk.CapK, Pk.CeilMps, Pk.BaseAccK, Pk.PulseSec, Pk.PeriodSec, Pk.PulseK, Pk.CruiseK, Pk.OverDecK, Pk.BoostFxMode, Pk.bBounceAlways ? 1 : 0, Pk.bZoneBounce ? 1 : 0, Pk.RampSec, Pk.bPulseOn ? 1 : 0, Move->MoveKind == 1 ? GCCProtoLiftCm : 0.f);" + NL + T) + s[b:]
# ---- L8 型が届かない時の 1 行 ----
s = tp.rep(s, "const bool bNetGate0 = bViewReady && ConfigSerial > 0 && bNetStateSeen && GSg && GSg->MoveKind != 255;   // 🔴 tune9 段 1（監査 e-1）: 走行の型が届いてから（途中参加もこの門）",
           "const bool bNetGate0 = bViewReady && ConfigSerial > 0 && bNetStateSeen && GSg && GSg->MoveKind != 255;   // 🔴 tune9 段 1（監査 e-1）: 走行の型が届いてから（途中参加もこの門）" + NL
           + T + T + T + T + "if (bViewReady && ConfigSerial > 0 && bNetStateSeen && !bNetGate0) { T9KindWaitS += Dt; if (T9KindWaitS >= 5.f && !bT9KindWarned) { bT9KindWarned = true; UE_LOG(LogTemp, Error, TEXT(\"[CC-NET] 🔴 走行の型が届かない（5 秒・GameState %s・型 %d）= 自機の予測を始めない\"), GSg ? TEXT(\"在る\") : TEXT(\"無い\"), GSg ? int32(GSg->MoveKind) : -1); } }   // 🔴 監査 s1 L8")
tp.save("XGearCCPawn.cpp", s)
s = tp.load("XGearCCPawn.h")
s = tp.rep(s, "int32 T9SeenHit = 0, T9SeenBounce = 0;", "int32 T9SeenHit = 0, T9SeenBounce = 0;" + NL + T + "float T9KindWaitS = 0.f; bool bT9KindWarned = false;   // 🔴 tune9 段 1（監査 s1 L8）: 予測の門が走行の型を待った秒")
tp.save("XGearCCPawn.h", s)

# ---- L6 HUD / 場の口 ----
s = tp.load("XGearCCHUDLook.cpp")
s = tp.rep(s, "TEXT(\"CC tune9 仮のブーストの計器: 1 = 型 1 なら地上でも出す（置き場の画を撮る時だけ・既定 0）\"));",
           "TEXT(\"CC tune9 仮のブーストの計器: 1 = 型 1 なら地上でも出す（置き場の画を撮る時だけ・既定 0）\"), ECVF_Cheat);   // 🔴 監査 s1 L6")
tp.save("XGearCCHUDLook.cpp", s)
s = tp.load("XGearCCCombatView4.cpp")
s = tp.rep(s, "（動いている漂う粒の部品の数・粒の数の上限 = 部品 × 14・カメラからコアまで）\"));",
           "（動いている漂う粒の部品の数・粒の数の上限 = 部品 × 14・カメラからコアまで）\"), ECVF_Cheat);   // 診断だけ")
tp.save("XGearCCCombatView4.cpp", s)
tp.commit()
