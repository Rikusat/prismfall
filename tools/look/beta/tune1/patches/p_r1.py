# -*- coding: utf-8 -*-
# 実走の判定の直し（docs/78 §5z-17・Ric 2026-12-08）= xgear.CCTune のビット 128（既定 127 → 255）+ サーバーだけの xgear.CCTuneB（1 衛星攻撃 v2 / 2 巡回する分身）
#   1) 加速パネル v2: × 2.0・コアの内部に置ける・運動の刻みの中で決める（手元の先読み）
#   2) 衛星攻撃 v2: 予告 2.0 秒・r 6 m・16 発（終盤 20）・0.15 秒おき・今の位置 / 先回り / 周りに散らす
#   3) 巡回する分身: 本体と別の向きへ自分で進む・見えている敵へ寄って撃つ / 生まれる場所を確かめる
#   4) 全員に届く旗 StatusBits: 16 = アーマーブレイクの構え（E の使用中）/ 32 = 加速パネルの加速中
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

# ---------------- XGearCCTuning.h ----------------
s = load("XGearCCTuning.h")
s = ins_after(s, "constexpr float FlyAutoGiveUpSec = 3.f;", [
    "// 🔴 docs/78 §5z-17（Ric 2026-12-08・ビット 128 = 実走の判定の直し）",
    "// 加速パネル v2: 速さの頭打ち × 2.0（上書き PanelK）・コアの内部にも置ける・運動の刻みの中で決める（手元の先読み）",
    "constexpr float PanelK2 = 2.0f;",
    "constexpr float PanelArmSec = 0.30f;                           // 置いてからこの秒の後に踏める（配られた区画が手元に届くまでの間 = 両側で同じ刻みから効く）",
    "constexpr float PanelOwnHoldSec = 0.50f;                       // 置いた本人だけ: この秒の間は「自分で置いた所」を仮のパネルとして踏む（上の待ちを埋める）",
    "// 衛星攻撃 v2（xgear.CCTuneB のビット 1）: 予告 2.0 秒・r 6 m・16 発（終盤 20）・0.15 秒おき。対象ごとに 今の位置 → 先回り → 周りに散らす × 2 の順",
    "constexpr int32 Barrage2N = 16, Barrage2EndN = 20;",
    "constexpr float Barrage2GapSec = 0.15f, Barrage2WindupSec = 2.0f, Barrage2RM = 6.f;",
    "constexpr float Barrage2LeadK = 0.9f, Barrage2LeadMaxM = 45.f;   // 先回り = 速度 × 予告の秒 × これ（この m まで）",
    "constexpr float Barrage2ScMinM = 7.f, Barrage2ScMaxM = 16.f;     // 散らす輪の中心 = 対象から この間（乱数は使わない = 発の番号の黄金角）",
    "constexpr float Barrage2MoveMps = 2.f;                          // これより遅い対象 = 止まっている（先回りの番も散らす）",
    "// 巡回する分身（xgear.CCTuneB のビット 2）: 本体と別の向きへ自分で進む・壁と崖の前で向きを変える・見えている敵へ寄って撃つ",
    "constexpr float PatrolOffDeg = 40.f, PatrolOffStepDeg = 16.f;  // 生まれた時の向き = 本体の向き ± (40° + 16° × (横の m − 3))",
    "constexpr float PatrolProbeM = 9.f, PatrolProbeSec = 0.2f, PatrolTurnDeg = 55.f, PatrolSteerFullDeg = 35.f;",
    "constexpr float PatrolNearK = 0.55f, PatrolOrbitDeg = 75.f;    // 的が射程 × これ より近い = 的の周りを回る",
])
save("XGearCCTuning.h", s)

# ---------------- XGearCCCfg ----------------
s = load("XGearCCCfg.cpp")
s = sub_line(s, "static int32 GXGearCCTune = 127;", "static int32 GXGearCCTune = 127;", "static int32 GXGearCCTune = 255;   /* 🔴 docs/78 §5z-17: 128 = 実走の判定の直し（加速パネル v2・衛星攻撃 v2・巡回する分身）。127 = 段 1 の形 */")
s = ins_before(s, "static FString GXGearCC5tP;", [
    "// 🔴 docs/78 §5z-17: 実走の判定の直しの中の切り分け（サーバーだけ・xgear.CCTune のビット 128 が入の時だけ効く）。1 = 衛星攻撃 v2 / 2 = 巡回する分身",
    "static int32 GXGearCCTuneB = 3;",
    "static FAutoConsoleVariableRef CVarXGearCCTuneB(TEXT(\"xgear.CCTuneB\"), GXGearCCTuneB,",
    "\tTEXT(\"CC docs/78 §5z-17: 実走の判定の直しの切り分け（サーバー・ビットの和・xgear.CCTune の 128 が入の時だけ）。1 = 衛星攻撃 v2（予告 2 秒・散らす）/ 2 = 巡回する分身。既定 3\"), ECVF_Cheat);",
])
s = ins_after(s, "int32 Tune() { return GXGearCCTune; }", ["int32 TuneB() { return GXGearCCTuneB; }"])
save("XGearCCCfg.cpp", s)
s = load("XGearCCCfg.h")
s = ins_after(s, "int32 Tune();", ["int32 TuneB();                      // 🔴 docs/78 §5z-17: xgear.CCTuneB（1 衛星攻撃 v2 / 2 巡回する分身・サーバーだけ）"])
save("XGearCCCfg.h", s)

# ---------------- XGearCCNet.h（持ち主だけの照合の欄 + 3）----------------
s = load("XGearCCNet.h")
lines = s.split(NL)
hits = [i for i, l in enumerate(lines) if "UPROPERTY() float OwnStopT0 = -1.f;" in l]
assert len(hits) == 2, hits
for i in reversed(hits):
    ind = lines[i][:len(lines[i]) - len(lines[i].lstrip(TAB))]
    lines[i + 1:i + 1] = [ind + "UPROPERTY() float PanT = 0.f;     // 🔴 docs/78 §5z-17: 加速パネルの加速の残り（運動の状態・持ち主だけ）",
                          ind + "UPROPERTY() float PanCdT = 0.f;   // 加速パネルの再使用の残り",
                          ind + "UPROPERTY() float PanOwnT = 0.f;  // 自分で置いた所を仮のパネルとして踏む残り"]
s = NL.join(lines)
save("XGearCCNet.h", s)

# ---------------- XGearCCMovement.h ----------------
s = load("XGearCCMovement.h")
s = rep(s, "X(float, FlyAutoT) ", "X(float, FlyAutoT) X(float, PanT) X(float, PanCdT) X(float, PanOwnT) X(float, PanOwnX) X(float, PanOwnY) X(float, PanOwnYaw) ")
s = ins_after(s, "int64 RoadSteps = 0;", [
    "// 🔴 docs/78 §5z-17（ビット 128）: 加速パネル = 刻みの中で決める（手元の先読み）。設定と区画は機体が毎フレーム入れる（配られた値 = 両側で同じ）",
    "bool bPanTune = false, bPanRole = false;   // ビット 128 かつ 32 / 置ける役（サポート）",
    "int32 NPan = 0;",
    "FVector2D PanCm[4];            // パネルの真ん中（世界 cm）",
    "FVector2D PanDirW[4];",
    "float PanHalfLenCm[4] = { 0.f, 0.f, 0.f, 0.f };",
    "float PanHalfWCm[4] = { 0.f, 0.f, 0.f, 0.f };",
    "float PanZCm[4] = { 0.f, 0.f, 0.f, 0.f };",
    "float PanStartS[4] = { 0.f, 0.f, 0.f, 0.f };   // 置いた時刻（配られた値）+ PanArmS の後から踏める（刻みの時計で読む）",
    "float PanKIn = 2.f, PanSecIn = 3.f, PanKickCms = 1400.f, PanKickS = 0.35f, PanCdIn = 120.f, PanArmS = 0.3f, PanOwnHoldS = 0.5f, PanTopCm = 250.f, PanOwnHalfLenCm = 300.f, PanOwnHalfWCm = 300.f;",
    "float PanT = 0.f, PanCdT = 0.f, PanOwnT = 0.f, PanOwnX = 0.f, PanOwnY = 0.f, PanOwnYaw = 0.f;   // 状態の欄",
    "float PanKStep = 1.f;          // 最後の刻みのパネルの倍率（計器）",
    "int32 PanStarts = 0;           // 自分で置いた回数（サーバーの規則がこれを見て区画を置く・証人）",
    "int32 PanEnters = 0;           // 加速が始まった回数（証人）",
    "int64 PanSteps = 0;            // 加速していた刻み（証人）",
])
s = ins_after(s, "float RoadFactor();", ["float PanelFactor(float Dt);  // 🔴 docs/78 §5z-17: 加速パネル（自分で置く・踏む・蹴り・残り）を 1 刻み進めて倍率を返す"])
save("XGearCCMovement.h", s)

# ---------------- XGearCCMovement.cpp ----------------
s = load("XGearCCMovement.cpp")
s = ins_after(s, "B.OwnStopClk = S.OwnStopClk; B.OwnStopT0 = S.OwnStopT0;", ["B.PanT = S.PanT; B.PanCdT = S.PanCdT; B.PanOwnT = S.PanOwnT;   // 🔴 docs/78 §5z-17: 加速パネル = 正解の値（サーバーが退けた時に手元の予測を残さない）"])
s = rep(s, "&& (Mine.OwnStopClk == S.OwnStopClk) && (Mine.OwnStopT0 == S.OwnStopT0);",
        "&& (Mine.OwnStopClk == S.OwnStopClk) && (Mine.OwnStopT0 == S.OwnStopT0)\n\t\t&& (!bPanTune || (((Mine.PanT > 0.f) == (S.PanT > 0.f)) && FMath::Abs(Mine.PanT - S.PanT) < 0.06f && ((Mine.PanOwnT > 0.f) == (S.PanOwnT > 0.f)) && FMath::Abs(Mine.PanCdT - S.PanCdT) < 0.3f));   /* 🔴 docs/78 §5z-17: 加速パネルの予測が正解と違う = 踏み直す */")
s = rep(s, "| ((FMath::Abs(Mine.DashCdT - S.DashCdT) >= 0.06f || (Mine.DashT > 0.f) != (S.DashT > 0.f)) ? 64 : 0));",
        "| ((FMath::Abs(Mine.DashCdT - S.DashCdT) >= 0.06f || (Mine.DashT > 0.f) != (S.DashT > 0.f)) ? 64 : 0)\n\t\t| ((bPanTune && (((Mine.PanT > 0.f) != (S.PanT > 0.f)) || FMath::Abs(Mine.PanT - S.PanT) >= 0.06f || ((Mine.PanOwnT > 0.f) != (S.PanOwnT > 0.f)) || FMath::Abs(Mine.PanCdT - S.PanCdT) >= 0.3f)) ? 128 : 0));   /* 128 = 加速パネル */")
s = ins_after(s, "RoadKStep = (NRoad > 0 && UpdatedComponent) ? RoadFactor() : 1.f;", ["PanKStep = (bPanTune && UpdatedComponent) ? PanelFactor(Dt) : 1.f;   // 🔴 docs/78 §5z-17: 加速パネル（ビット 128 の時だけ別の関数 = 切の時は前の式のまま）"])
s = ins_after(s, "if (RoadKStep != 1.f) { SpeedKStep *= RoadKStep; }", ["if (PanKStep != 1.f) { SpeedKStep *= PanKStep; }"])
s = ins_before(s, "FORCENOINLINE float UXGearCCMovement::RoadFactor()", [
    "// 🔴 docs/78 §5z-17（ビット 128）: 加速パネルを刻みの中で決める = 手元の先読み（前 = サーバーの規則がフレームで決めて配る = 往復のたびに約 2 m 戻された）",
    "//    自分で置く = サポートの Q の押した瞬間（再使用が明けている・地上・動ける・麻痺と封印でない）→ その場所を仮のパネルとして踏む（PanOwnHoldS の間）。",
    "//       サーバーの規則は同じ刻みの位置（PanOwnX / Y / Yaw）に区画を置く = 配られた区画が手元に届く頃（PanArmS の後）から両側が同じ区画を読む",
    "//    踏む = 味方のパネルの上（地上）に居る刻みは残りを満に戻す。入った刻みに蹴り（今ある「外からの押し」の器・押されている最中は上書きしない）",
    "FORCENOINLINE float UXGearCCMovement::PanelFactor(float Dt)",
    "{",
    "\tconst FVector L0 = UpdatedComponent->GetComponentLocation();",
    "\tconst double Tc = (ClkStep > 0 && FixedDt > 0.f) ? double(ClkStep) * double(FixedDt) : double(ClkNowS);",
    "\tPanCdT = FMath::Max(0.f, PanCdT - Dt);",
    "\tPanOwnT = FMath::Max(0.f, PanOwnT - Dt);",
    "\tconst bool bGround = !bFlying && !bDropping;",
    "\tif (bPanRole && bSkillQ && !bPrevSkQ && PanCdT <= 0.f && bGround && !bFrozen && !bStun && !bSilence)",
    "\t{",
    "\t\tPanOwnX = float(L0.X); PanOwnY = float(L0.Y); PanOwnYaw = float(UpdatedComponent->GetComponentRotation().Yaw);",
    "\t\tPanOwnT = PanOwnHoldS; PanCdT = PanCdIn;",
    "\t\t++PanStarts;",
    "\t}",
    "\tbool bOn = false;",
    "\tif (bGround)",
    "\t{",
    "\t\tif (PanOwnT > 0.f)",
    "\t\t{",
    "\t\t\tconst float Yr = FMath::DegreesToRadians(PanOwnYaw), Cy = FMath::Cos(Yr), Sy = FMath::Sin(Yr);",
    "\t\t\tconst float Dx = float(L0.X) - PanOwnX, Dy = float(L0.Y) - PanOwnY;",
    "\t\t\tbOn = FMath::Abs(Dx * Cy + Dy * Sy) <= PanOwnHalfLenCm && FMath::Abs(-Dx * Sy + Dy * Cy) <= PanOwnHalfWCm;",
    "\t\t}",
    "\t\tfor (int32 i = 0; i < NPan && !bOn; ++i)",
    "\t\t{",
    "\t\t\tif (Tc < double(PanStartS[i]) + double(PanArmS)) { continue; }",
    "\t\t\tif (FMath::Abs(float(L0.Z) - PanZCm[i]) > PanTopCm) { continue; }",
    "\t\t\tconst FVector2D Rel = FVector2D(L0.X, L0.Y) - PanCm[i];",
    "\t\t\tconst float A = float(FVector2D::DotProduct(Rel, PanDirW[i]));",
    "\t\t\tconst float Lt = float(FVector2D::DotProduct(Rel, FVector2D(-PanDirW[i].Y, PanDirW[i].X)));",
    "\t\t\tbOn = FMath::Abs(A) <= PanHalfLenCm[i] && FMath::Abs(Lt) <= PanHalfWCm[i];",
    "\t\t}",
    "\t}",
    "\tif (bOn)",
    "\t{",
    "\t\tif (PanT <= 0.f)",
    "\t\t{",
    "\t\t\t++PanEnters;",
    "\t\t\tif (ExtT <= 0.f)",
    "\t\t\t{",
    "\t\t\t\tconst FVector2D Fw = FVector2D(UpdatedComponent->GetForwardVector()).GetSafeNormal();",
    "\t\t\t\tExtVX = float(Fw.X) * PanKickCms; ExtVY = float(Fw.Y) * PanKickCms; ExtT = PanKickS; ExtT0 = PanKickS;",
    "\t\t\t}",
    "\t\t}",
    "\t\tPanT = PanSecIn;",
    "\t}",
    "\telse { PanT = FMath::Max(0.f, PanT - Dt); }",
    "\tif (PanT > 0.f) { ++PanSteps; return PanKIn; }",
    "\treturn 1.f;",
    "}",
    "",
])
save("XGearCCMovement.cpp", s)

# ---------------- XGearCCPawn.h / .cpp ----------------
s = load("XGearCCPawn.h")
s = ins_after(s, "float PanelUntil = 0.f;", ["int32 PanStartsSeen = 0;                  // 🔴 docs/78 §5z-17: 運動が受けた「自分で置いた」の回数のうち、規則が区画にした所まで"])
s = ins_after(s, "float DecoyBornAt = 0.f;", ["float DecoyHeading = 0.f, DecoyProbeT = 0.f, DecoySide = 1.f; int32 DecoyTurnN = 0;   // 🔴 docs/78 §5z-17: 巡回する分身（進みたい向き・前を確かめる間・曲がる側・続けて曲がった数）"])
save("XGearCCPawn.h", s)

s = load("XGearCCPawn.cpp")
s = ins_after(s, "NetState.OwnStopClk = NetOwn.OwnStopClk; NetState.OwnStopT0 = NetOwn.OwnStopT0;", ["NetState.PanT = NetOwn.PanT; NetState.PanCdT = NetOwn.PanCdT; NetState.PanOwnT = NetOwn.PanOwnT;   // 🔴 docs/78 §5z-17"])
s = ins_after(s, "NetState.OwnStopClk = Move->OwnStopClk; NetState.OwnStopT0 = Move->OwnStopT0;", ["NetState.PanT = Move->PanT; NetState.PanCdT = Move->PanCdT; NetState.PanOwnT = Move->PanOwnT;   // 🔴 docs/78 §5z-17: 加速パネル（持ち主だけ）"])
s = ins_after(s, "NetOwn.OwnStopClk = NetState.OwnStopClk; NetOwn.OwnStopT0 = NetState.OwnStopT0;", ["NetOwn.PanT = NetState.PanT; NetOwn.PanCdT = NetState.PanCdT; NetOwn.PanOwnT = NetState.PanOwnT;"])
s = ins_after(s, "Move->NWave = 0;", [
    "// 🔴 docs/78 §5z-17（ビット 128）: 加速パネル（区画の種類 7・味方の物）を運動へ入れる = 刻みの中で両側が同じ判定をする。数は機体が入れる（運動は cvar を読まない）",
    "{",
    "\tconst int32 TbP = XGearCCCfg::TuneOf(GetWorld());",
    "\tMove->bPanTune = (TbP & 128) != 0 && (TbP & 32) != 0;",
    "\tMove->bPanRole = (RoleIdx == 2) && (MaxHP > 0.f);",
    "\tMove->NPan = 0;",
    "\tif (Move->bPanTune)",
    "\t{",
    "\t\tMove->PanKIn = XGearCCCfg::AltP(TEXT(\"PanelK\"), Tune::PanelK2);",
    "\t\tMove->PanSecIn = XGearCCCfg::AltP(TEXT(\"PanelSec\"), Tune::PanelSec);",
    "\t\tMove->PanKickCms = XGearCCCfg::AltP(TEXT(\"PanelKickMps\"), Tune::PanelKickMps) * 100.f; Move->PanKickS = Tune::PanelKickSec;",
    "\t\tMove->PanCdIn = XGearCCCfg::AltP(TEXT(\"PanelCdSec\"), Tune::PanelCdSec);",
    "\t\tMove->PanArmS = Tune::PanelArmSec; Move->PanOwnHoldS = Tune::PanelOwnHoldSec; Move->PanTopCm = Tune::PanelTopM * 100.f;",
    "\t\tMove->PanOwnHalfLenCm = Tune::PanelLenM * 50.f; Move->PanOwnHalfWCm = Tune::PanelHalfWM * 100.f;",
    "\t}",
    "}",
])
s = ins_before(s, "// 🔴 監査 β §5t 判-3（CC の推し）: 自陣の拠点の区画の中の機体は進む壁に押されない", [
    "if (Move->bPanTune)",
    "{",
    "\tfor (const FXGearCCField& Fd : GSr->Fields)",
    "\t{",
    "\t\tif (Fd.Kind != 7 || int32(Fd.Team) != Team || Move->NPan >= 4) { continue; }",
    "\t\tconst float Yr = FMath::DegreesToRadians(Fd.Yaw);",
    "\t\tconst int32 i = Move->NPan++;",
    "\t\tMove->PanCm[i] = FVector2D(Fd.Pos.X, Fd.Pos.Y);",
    "\t\tMove->PanDirW[i] = FVector2D(FMath::Cos(Yr), FMath::Sin(Yr));",
    "\t\tMove->PanHalfLenCm[i] = Fd.Len * 50.f;",
    "\t\tMove->PanHalfWCm[i] = Fd.R * 100.f;",
    "\t\tMove->PanZCm[i] = float(Fd.Pos.Z);",
    "\t\tMove->PanStartS[i] = Fd.StartTime;",
    "\t\tif (i == 0) { Move->PanKIn = float(Fd.AllyPct) / 100.f; }   // 配られた倍率（サーバーの上書きが手元へ届く道）",
    "\t}",
    "}",
])
save("XGearCCPawn.cpp", s)

# ---------------- XGearCCRules.h ----------------
s = load("XGearCCRules.h")
s = ins_after(s, "void DecoyAct(AXGearCCPawn* D, AXGearCCPawn* Of, float Dt);", [
    "bool DecoyPathBlocked(const AXGearCCPawn* D, float YawDeg) const;   // 🔴 docs/78 §5z-17: 巡回する分身 = 前に壁・崖・落とし口",
    "bool DecoySpotOk(const AXGearCCPawn* Of, const FVector& Loc) const;  // 🔴 docs/78 §5z-17: 分身の生まれる場所（床が本体と同じ高さ・物に重ならない・本体との間に壁が無い）",
    "int32 TunePatrolTurns = 0, TuneDecoySpotMoves = 0, TuneDecoySpotFails = 0, TunePanelCancels = 0; double TunePatrolM = 0.0;   // 計器: 巡回で向きを変えた・生まれる場所を変えた・見つからなかった・パネルを退けて取り消した・巡回で進んだ m",
    "int32 TuneBarrageScatter = 0, TuneBarrageLead = 0;   // 計器: 衛星攻撃 v2 の散らした発・先回りの発",
])
save("XGearCCRules.h", s)

# ---------------- XGearCCSkills.cpp ----------------
s = load("XGearCCSkills.cpp")
# --- サポートの Q ---
s = ins_after(s, '#include "XGearCCExt.h"', ['#include "Engine/OverlapResult.h"   // 🔴 docs/78 §5z-17: 分身の生まれる場所の重なり'])
s = sub_line(s, "if (bT32 && (Edge & 1) != 0) { TryPlacePanel(P, bCan); }", "if (bT32 && (Edge & 1) != 0) { TryPlacePanel(P, bCan); }",
             "if (bT32 && (RTune & 128) != 0 && P->Move) { if (P->Move->PanStarts != K.PanStartsSeen) { K.PanStartsSeen = P->Move->PanStarts; TryPlacePanel(P, bCan); } K.PanelReadyAt = Now() + P->Move->PanCdT; }   /* 🔴 docs/78 §5z-17: 運動が刻みの中で受けた Q を区画にする・再使用の正 = 運動の状態 */\n\telse if (bT32 && (Edge & 1) != 0) { TryPlacePanel(P, bCan); }")
OLD = '''	if (!bCan || !P->Move || !GS) { return; }
	if (Now() < K.PanelReadyAt) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.PanelReadyAt - Now()); return; }
	const FVector L = P->GetActorLocation();
	const TCHAR* Why = nullptr;
	if (P->Move->bDropping || P->Move->bFlying) { Why = TEXT("落下中・飛行中"); }
	else if (P->MapXY().Size() <= Tune::PanelCoreRM) { Why = TEXT("コアの内部"); }
	else if (XGearCCExt::InBridgeFall(FVector2D(L.X, L.Y), 300.f)) { Why = TEXT("可動橋・橋の倒れる先"); }
'''
NEW = '''	if (!P->Move || !GS) { return; }
	const bool bV2 = (RTune & 128) != 0;   // 🔴 docs/78 §5z-17: 運動が刻みの中で受けた（再使用・地上・動ける は運動が見た）・コアの内部にも置ける・置く所 = 押した刻みの位置
	auto Cancel = [&]() { if (bV2) { P->Move->PanT = 0.f; P->Move->PanOwnT = 0.f; P->Move->PanCdT = 0.f; ++TunePanelCancels; } };   // 規則が退けた = 手元の予測を正解で取り消す
	if (!bCan) { Cancel(); return; }
	if (!bV2 && Now() < K.PanelReadyAt) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.PanelReadyAt - Now()); return; }
	const FVector L = bV2 ? FVector(P->Move->PanOwnX, P->Move->PanOwnY, P->GetActorLocation().Z) : P->GetActorLocation();
	const float PlYaw = bV2 ? P->Move->PanOwnYaw : float(P->GetActorRotation().Yaw);
	const TCHAR* Why = nullptr;
	if (!bV2 && (P->Move->bDropping || P->Move->bFlying)) { Why = TEXT("落下中・飛行中"); }
	else if (!bV2 && P->MapXY().Size() <= Tune::PanelCoreRM) { Why = TEXT("コアの内部"); }
	else if (bV2 && XGearCCExt::HatchAt(UXGearCCBoard::WorldToMap(L), 0.f) >= 0) { Why = TEXT("落とし口の上"); }
	else if (XGearCCExt::InBridgeFall(FVector2D(L.X, L.Y), 300.f)) { Why = TEXT("可動橋・橋の倒れる先"); }
'''
s = rep(s, OLD, NEW)
OLD = '''		++TunePanelRejects;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル %s → 置けない（%s）"), T, *P->GetName(), Why);
		return;
'''
NEW = '''		++TunePanelRejects;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル %s → 置けない（%s）"), T, *P->GetName(), Why);
		Cancel();
		return;
'''
s = rep(s, OLD, NEW)
OLD = '''	AddPanel(P->Team, L, float(P->GetActorRotation().Yaw), Tune::PanelLifeSec, P);
	K.PanelReadyAt = Now() + XGearCCCfg::AltP(TEXT("PanelCdSec"), Tune::PanelCdSec);
'''
NEW = '''	AddPanel(P->Team, L, PlYaw, Tune::PanelLifeSec, P);
	K.PanelReadyAt = Now() + (bV2 ? P->Move->PanCdT : XGearCCCfg::AltP(TEXT("PanelCdSec"), Tune::PanelCdSec));
'''
s = rep(s, OLD, NEW)
s = sub_line(s, "盤面 %.1f, %.1f・向き %.0f°・%.0f × %.0f m・チームの枚数 %d", "float(P->GetActorRotation().Yaw)", "PlYaw")
s = sub_line(s, "Fd.AllyPct = uint8(FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT(\"PanelK\"), Tune::PanelK) * 100.f), 1, 250));", "Tune::PanelK)", "((RTune & 128) != 0) ? Tune::PanelK2 : Tune::PanelK)")
s = sub_line(s, "if ((RTune & 32) == 0 || !GS) { return; }", "if ((RTune & 32) == 0 || !GS) { return; }", "if ((RTune & 32) == 0 || (RTune & 128) != 0 || !GS) { return; }   // 🔴 docs/78 §5z-17: ビット 128 = 運動が刻みの中で決める（ここは段 1 の形）")
s = sub_line(s, "if (Now() < K.PanelUntil) { P->Move->SpeedK =", "if (Now() < K.PanelUntil) {", "if ((RTune & 128) == 0 && Now() < K.PanelUntil) {")
s = sub_line(s, "P->StatusBits = (P->Move->bStun ? 1 : 0) | ((K.SlowKTick < 1.f || P->Move->bInSlowField) ? 2 : 0) | (K.SilenceT > 0.f ? 4 : 0) | ((Now() < K.ArmorBreakUntil) ? 8 : 0);",
             "((Now() < K.ArmorBreakUntil) ? 8 : 0);",
             "((Now() < K.ArmorBreakUntil) ? 8 : 0)\n\t\t\t| (((RTune & 128) != 0 && Now() < K.BreakBuffUntil && !P->bDead) ? 16 : 0) | (((RTune & 128) != 0 && P->Move->PanT > 0.f && !P->bDead) ? 32 : 0);   /* 🔴 docs/78 §5z-17: 16 = アーマーブレイクの構え（使った本人のオーラ）/ 32 = 加速パネルの加速中（見えだけ）*/")
s = sub_line(s, "if (P->Move) { P->Move->SkillEdge = 0; P->Move->bStun = false; P->Move->bNoBoost = false; P->Move->SpeedK = 1.f;", "P->Move->DashT = 0.f; }",
             "P->Move->DashT = 0.f; P->Move->PanT = 0.f; P->Move->PanOwnT = 0.f; P->Sk.PanStartsSeen = P->Move->PanStarts; }   /* 🔴 docs/78 §5z-17: 加速の残りは消す・再使用（運動の状態）は持ち越す */")
# --- 分身: 写し・生まれる場所・巡回の向き ---
s = ins_after(s, "D->Sk.PanelUntil = Of->Sk.PanelUntil;", [
    "if ((RTune & 128) != 0) { D->Sk.BreakBuffUntil = Of->Sk.BreakBuffUntil; if (D->Move && Of->Move) { D->Move->PanT = Of->Move->PanT; } }   // 🔴 docs/78 §5z-17: 構えのオーラ・パネルの加速の残り（運動の状態）も写す",
])
OLD = '''	const FVector Loc = Of->GetActorLocation() + Of->GetActorRightVector() * (SideM * 100.f);
'''
NEW = '''	FVector Loc = Of->GetActorLocation() + Of->GetActorRightVector() * (SideM * 100.f);
	if ((RTune & 128) != 0 && !DecoySpotOk(Of, Loc))
	{
		// 🔴 docs/78 §5z-17: 生まれる場所を確かめる（前 = 本体の横 3 m に確かめなしで置く = 結晶の輪の中に生まれて上に押し出された）
		const FVector Rt = Of->GetActorRightVector() * 100.f, Fw = Of->GetActorForwardVector() * 100.f, L0 = Of->GetActorLocation();
		const FVector Cand[5] = { L0 + Rt * (SideM * 0.6f), L0 + Rt * SideM - Fw * 3.f, L0 + Rt * (SideM * 0.6f) - Fw * 3.f, L0 - Fw * 4.f, L0 - Fw * 1.5f };
		bool bFound = false;
		for (int32 c = 0; c < 5 && !bFound; ++c) { if (DecoySpotOk(Of, Cand[c])) { Loc = Cand[c]; bFound = true; } }
		if (bFound) { ++TuneDecoySpotMoves; } else { Loc = L0; ++TuneDecoySpotFails; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 影分身の生まれる場所を変えた（本体 %s の横 %.1f m は 床が違う・物に重なる・壁の向こう → %s）"), MatchT(), *Of->GetName(), SideM, bFound ? TEXT("別の候補") : TEXT("本体の位置"));
	}
'''
s = rep(s, OLD, NEW)
s = ins_after(s, "D->DecoySteer = Steer; D->DecoyAimYaw = float(Of->GetActorRotation().Yaw);", [
    "D->DecoySide = (SideM >= 0.f) ? 1.f : -1.f;",
    "D->DecoyHeading = FRotator::NormalizeAxis(float(Of->GetActorRotation().Yaw) + D->DecoySide * (Tune::PatrolOffDeg + Tune::PatrolOffStepDeg * FMath::Max(FMath::Abs(SideM) - 3.f, 0.f)));   // 🔴 docs/78 §5z-17: 巡回の向き = 本体と別の向き（外へ開く）",
])
OLD = '''	const float Thr = (FMath::Abs(Of->Move->Throttle) > 0.05f) ? Of->Move->Throttle : ((Of->Move->FwdSpeedMps > 1.f) ? 0.4f : 0.f);
	D->SetDrive(Thr, FMath::Clamp(Of->Move->YawRateDeg / Tune::CloneYawRefDps + D->DecoySteer, -1.f, 1.f), Of->Move->bBrake, Of->Move->bBoosting);'''
NEW = '''	const bool bPatrol = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 2) != 0;
	if (bPatrol)
	{
		// 🔴 docs/78 §5z-17（Ric「分身も動く・本体とは別の方向へ進み、近くの敵に自動で攻撃 = 巡回発見型」）: 自分で進む。的（自チームに見えている敵だけ）が在れば寄り、近ければ周りを回る。
		//    的が無い時 = 進みたい向きへ進み、前に壁・崖・落とし口が在れば向きを変える。乱数は使わない
		const FVector Dl = D->GetActorLocation();
		float Want = D->DecoyHeading, ThrP = 1.f;
		AXGearCCPawn* Tp = D->DecoyTarget.Get();
		const bool bTg = Tp && !Tp->bDead && !Tp->IsActorBeingDestroyed();
		if (bTg)
		{
			const FVector To = Tp->GetActorLocation() - Dl;
			const float Br = FMath::RadiansToDegrees(FMath::Atan2(float(To.Y), float(To.X)));
			const FWeapon& Wp = XGearCCCfg::WeaponOf(FMath::Clamp(Of->RoleIdx, 0, RoleCount() - 1), RTune);
			if (float(To.Size2D()) > Wp.RangeM * 100.f * Tune::PatrolNearK) { Want = Br; }
			else { Want = FRotator::NormalizeAxis(Br + D->DecoySide * Tune::PatrolOrbitDeg); ThrP = 0.7f; }
			D->DecoyHeading = Want;   // 的を失ったら、その向きのまま巡回へ戻る
		}
		else
		{
			D->DecoyProbeT -= Dt;
			if (D->DecoyProbeT <= 0.f)
			{
				D->DecoyProbeT = Tune::PatrolProbeSec;
				if (DecoyPathBlocked(D, D->DecoyHeading))
				{
					D->DecoyHeading = FRotator::NormalizeAxis(D->DecoyHeading + D->DecoySide * Tune::PatrolTurnDeg);
					++D->DecoyTurnN; ++TunePatrolTurns;
					if ((D->DecoyTurnN % 4) == 3) { D->DecoySide = -D->DecoySide; }   // 同じ側へ 3 回 曲がっても塞がっている = 逆へ
				}
				else { D->DecoyTurnN = 0; }
				Want = D->DecoyHeading;
			}
		}
		const float Dy = FMath::FindDeltaAngleDegrees(float(D->GetActorRotation().Yaw), Want);
		if (FMath::Abs(Dy) > 70.f) { ThrP = FMath::Min(ThrP, 0.45f); }
		D->SetDrive(ThrP, FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), false, false);
		TunePatrolM += double(FMath::Abs(D->Move->FwdSpeedMps) * Dt);
	}
	else
	{
	const float Thr = (FMath::Abs(Of->Move->Throttle) > 0.05f) ? Of->Move->Throttle : ((Of->Move->FwdSpeedMps > 1.f) ? 0.4f : 0.f);
	D->SetDrive(Thr, FMath::Clamp(Of->Move->YawRateDeg / Tune::CloneYawRefDps + D->DecoySteer, -1.f, 1.f), Of->Move->bBrake, Of->Move->bBoosting);
	}'''
s = rep(s, OLD, NEW)
s = ins_before(s, "void UXGearCCRules::TickDecoys()", [
    "// 🔴 docs/78 §5z-17: 巡回する分身の前（PatrolProbeM）に、船体が当たる物・床の無い所・落とし口が在るか。船体そのものを掃く = 運動が止まる物と同じ物で止まる",
    "bool UXGearCCRules::DecoyPathBlocked(const AXGearCCPawn* D, float YawDeg) const",
    "{",
    "\tUWorld* W = GetWorld();",
    "\tif (!W || !D || !D->Hull) { return false; }",
    "\tconst FVector Dir = FRotator(0.f, YawDeg, 0.f).Vector();",
    "\tconst FVector A = D->GetActorLocation();",
    "\tFComponentQueryParams Cq(SCENE_QUERY_STAT(XGearCCPatrolSweep), D);",
    "\tTArray<FHitResult> Hits;",
    "\tif (W->ComponentSweepMulti(Hits, D->Hull, A + FVector(0.f, 0.f, 10.f), A + FVector(0.f, 0.f, 10.f) + Dir * (Tune::PatrolProbeM * 100.f), FRotator(0.f, YawDeg, 0.f).Quaternion(), Cq))",
    "\t{",
    "\t\tfor (const FHitResult& H : Hits) { if (H.bBlockingHit && FMath::Abs(H.ImpactNormal.Z) < 0.7f) { return true; } }",
    "\t}",
    "\tFCollisionObjectQueryParams Obj;",
    "\tObj.AddObjectTypesToQuery(ECC_WorldStatic);",
    "\tFCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCPatrolFloor), false, D);",
    "\tFHitResult Hf;",
    "\tconst FVector F = A + Dir * (Tune::PatrolProbeM * 60.f);",
    "\tif (!W->LineTraceSingleByObjectType(Hf, F + FVector(0.f, 0.f, 150.f), F - FVector(0.f, 0.f, 450.f), Obj, Q) || Hf.ImpactNormal.Z < 0.6f) { return true; }",
    "\tif (XGearCCExt::HatchAt(UXGearCCBoard::WorldToMap(F), 1.f) >= 0 || XGearCCExt::InBridgeFall(FVector2D(F.X, F.Y), 300.f)) { return true; }",
    "\treturn false;",
    "}",
    "",
    "// 🔴 docs/78 §5z-17: 分身の生まれる場所 = 床が本体の床と同じ高さ（± 1.5 m）で平ら・船体が盤面の物に重ならない（機体どうしは数えない）・本体との間に壁が無い・落とし口の上でない",
    "bool UXGearCCRules::DecoySpotOk(const AXGearCCPawn* Of, const FVector& Loc) const",
    "{",
    "\tUWorld* W = GetWorld();",
    "\tif (!W || !Of) { return true; }",
    "\tFCollisionObjectQueryParams Obj;",
    "\tObj.AddObjectTypesToQuery(ECC_WorldStatic);",
    "\tFCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCDecoySpot), false, Of);",
    "\tFHitResult H0, H1;",
    "\tconst FVector L0 = Of->GetActorLocation();",
    "\tif (!W->LineTraceSingleByObjectType(H0, L0 + FVector(0.f, 0.f, 50.f), L0 - FVector(0.f, 0.f, 600.f), Obj, Q)) { return true; }   // 本体の下に床が無い（落下中）= 確かめない",
    "\tif (!W->LineTraceSingleByObjectType(H1, Loc + FVector(0.f, 0.f, 50.f), Loc - FVector(0.f, 0.f, 600.f), Obj, Q) || H1.ImpactNormal.Z < 0.7f) { return false; }",
    "\tif (FMath::Abs(float(H1.ImpactPoint.Z - H0.ImpactPoint.Z)) > 150.f) { return false; }",
    "\tif (Of->Hull)",
    "\t{",
    "\t\tTArray<FOverlapResult> Ov;",
    "\t\tFComponentQueryParams Cq(SCENE_QUERY_STAT(XGearCCDecoySpotOv), Of);",
    "\t\tif (W->ComponentOverlapMulti(Ov, Of->Hull, Loc, Of->Hull->GetComponentQuat(), Cq))",
    "\t\t{",
    "\t\t\tfor (const FOverlapResult& O : Ov) { if (O.bBlockingHit && !Cast<AXGearCCPawn>(O.GetActor())) { return false; } }",
    "\t\t}",
    "\t}",
    "\tif (W->LineTraceSingleByObjectType(H1, L0, Loc, Obj, Q)) { return false; }",
    "\tif (XGearCCExt::HatchAt(UXGearCCBoard::WorldToMap(Loc), 1.f) >= 0) { return false; }",
    "\treturn true;",
    "}",
    "",
])
# --- 衛星攻撃 v2 ---
OLD = '''	B.Left = FMath::Clamp(FMath::RoundToInt(bEnd ? XGearCCCfg::AltP(TEXT("BarrageEndN"), float(Tune::BarrageEndN)) : XGearCCCfg::AltP(TEXT("BarrageN"), float(Tune::BarrageN))), 1, 24);'''
NEW = '''	const bool bV2 = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 1) != 0;   // 🔴 docs/78 §5z-17: 衛星攻撃 v2（予告 2 秒・散らす・数を多く）
	B.Left = FMath::Clamp(FMath::RoundToInt(bEnd ? XGearCCCfg::AltP(TEXT("BarrageEndN"), float(bV2 ? Tune::Barrage2EndN : Tune::BarrageEndN)) : XGearCCCfg::AltP(TEXT("BarrageN"), float(bV2 ? Tune::Barrage2N : Tune::BarrageN))), 1, 24);'''
s = rep(s, OLD, NEW)
OLD = '''	       XGearCCCfg::AltP(TEXT("BarrageWindupSec"), Tune::BarrageWindupSec), XGearCCCfg::AltP(TEXT("BarrageGapSec"), Tune::BarrageGapSec), bEnd ? TEXT("・終盤") : TEXT(""));'''
NEW = '''	       XGearCCCfg::AltP(TEXT("BarrageWindupSec"), bV2 ? Tune::Barrage2WindupSec : Tune::BarrageWindupSec), XGearCCCfg::AltP(TEXT("BarrageGapSec"), bV2 ? Tune::Barrage2GapSec : Tune::BarrageGapSec), bEnd ? TEXT("・終盤") : TEXT(""));'''
s = rep(s, OLD, NEW)
OLD = '''	const float Gap = FMath::Max(XGearCCCfg::AltP(TEXT("BarrageGapSec"), Tune::BarrageGapSec), 0.05f), Wind = FMath::Max(XGearCCCfg::AltP(TEXT("BarrageWindupSec"), Tune::BarrageWindupSec), 0.2f);
	const float Rm = XGearCCCfg::AltP(TEXT("BarrageRM"), Tune::BarrageRM), Lead = XGearCCCfg::AltP(TEXT("BarrageLeadSec"), Tune::BarrageLeadSec);'''
NEW = '''	const bool bV2 = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 1) != 0;   // 🔴 docs/78 §5z-17
	const float Gap = FMath::Max(XGearCCCfg::AltP(TEXT("BarrageGapSec"), bV2 ? Tune::Barrage2GapSec : Tune::BarrageGapSec), 0.05f), Wind = FMath::Max(XGearCCCfg::AltP(TEXT("BarrageWindupSec"), bV2 ? Tune::Barrage2WindupSec : Tune::BarrageWindupSec), 0.2f);
	const float Rm = XGearCCCfg::AltP(TEXT("BarrageRM"), bV2 ? Tune::Barrage2RM : Tune::BarrageRM), Lead = XGearCCCfg::AltP(TEXT("BarrageLeadSec"), Tune::BarrageLeadSec);
	const float LeadK2 = XGearCCCfg::AltP(TEXT("BarrageLeadK"), Tune::Barrage2LeadK), ScMin = XGearCCCfg::AltP(TEXT("BarrageScMinM"), Tune::Barrage2ScMinM), ScMax = XGearCCCfg::AltP(TEXT("BarrageScMaxM"), Tune::Barrage2ScMaxM);'''
s = rep(s, OLD, NEW)
OLD = '''				if ((Cn % 2) == 1 && T->Move) { At += FVector(T->Move->Velocity.X, T->Move->Velocity.Y, 0.f) * Lead; How = TEXT("先回り"); }
'''
NEW = '''				if (bV2)
				{
					// 🔴 docs/78 §5z-17: 対象ごとに 今の位置 → 先回り（速度 × 予告の秒）→ 周りに散らす × 2 の順。止まっている対象 = 先回りの番も散らす。乱数は使わない（発の番号の黄金角）
					const FVector V2 = T->Move ? FVector(T->Move->Velocity.X, T->Move->Velocity.Y, 0.f) : FVector::ZeroVector;
					const bool bMoving = V2.SizeSquared() > FMath::Square(Tune::Barrage2MoveMps * 100.f);
					const int32 Ph = Cn % 4;
					FVector Ld = V2 * (Wind * LeadK2);
					if (Ld.SizeSquared() > FMath::Square(Tune::Barrage2LeadMaxM * 100.f)) { Ld = Ld.GetSafeNormal() * (Tune::Barrage2LeadMaxM * 100.f); }
					if (Ph == 1 && bMoving) { At += Ld; How = TEXT("先回り"); ++TuneBarrageLead; }
					else if (Ph >= 1)
					{
						const float An = FMath::DegreesToRadians(137.5f * float(B.Fired) + 53.f * float(T->GetUniqueID() % 7));
						const float Rr = (ScMin + (ScMax - ScMin) * FMath::Frac(0.618034f * float(B.Fired + 1))) * 100.f;
						At += (bMoving ? Ld * 0.5f : FVector::ZeroVector) + FVector(FMath::Cos(An) * Rr, FMath::Sin(An) * Rr, 0.f);
						How = TEXT("散らす"); ++TuneBarrageScatter;
					}
				}
				else if ((Cn % 2) == 1 && T->Move) { At += FVector(T->Move->Velocity.X, T->Move->Velocity.Y, 0.f) * Lead; How = TEXT("先回り"); }
'''
s = rep(s, OLD, NEW)
# --- 計器の行 ---
s = ins_after(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] %s: 分身 自律で撃った %lld 粒・的を持った %d 回", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] %s: 実走の判定の直し（ビット 128 = %d・切り分け %d）｜ 加速パネル v2 規則が退けて取り消した %d ｜ 衛星攻撃 v2 先回り %d・散らした %d ｜ 巡回する分身 進んだ %.0f m・向きを変えた %d 回 ｜ 分身の生まれる場所 変えた %d・見つからず本体の位置 %d\"),",
    "       Why, (RTune & 128) ? 1 : 0, XGearCCCfg::TuneB(), TunePanelCancels, TuneBarrageLead, TuneBarrageScatter, TunePatrolM, TunePatrolTurns, TuneDecoySpotMoves, TuneDecoySpotFails);",
], nth=None)
save("XGearCCSkills.cpp", s)
commit()
