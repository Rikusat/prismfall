# -*- coding: utf-8 -*-
# 段 3（音・docs/78 §5z-15・§5z-17）: 新しい音 8 つを鳴らす所。口 = xgear.CCSfxTune（既定 1 / 0 = 段 1 の仮の音 = 重砲の音・サテライトレイの前触れと着弾）。第 3 段（xgear.CCSfxSet 3）の間だけ
#   全部 手元の見えの側（描かないサーバーでは鳴らない）・読むのは届いている区画と旗と姿だけ = 網に足す物 0
#   + 段 2: スキャン・追尾の印の付いた敵の足元に、効果の間だけ回る輪（味方だけに届く印の一覧から）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCSound.cpp")
s = ins_after(s, "static int32 GXGearCCSfxSet = 3;", [
    "static int32 GXGearCCSfxTune = 1;   // 🔴 docs/78 §5z-15・§5z-17 段 3: 機体とスキルの調整の新しい音",
    "static FAutoConsoleVariableRef CVarXGearCCSfxTune(TEXT(\"xgear.CCSfxTune\"), GXGearCCSfxTune, TEXT(\"CC docs/78 §5z-15・§5z-17 段 3: 1 = 新しい音（重散弾・加速パネルを置く / 踏む・衛星攻撃の予告と着弾・巡回する分身・低空への切り替え）/ 0 = 段 1 の仮の音（重砲・サテライトレイの音）。第 3 段（xgear.CCSfxSet 3）の間だけ。既定 1\"), ECVF_Cheat);",
])
s = ins_after(s, "bool XGearCCSound::IsNew() { return GXGearCCSfxSet != 0; }", ["bool XGearCCSound::TuneSfx() { return GXGearCCSfxTune != 0 && GXGearCCSfxSet >= 3; }"])
save("XGearCCSound.cpp", s)
s = load("XGearCCSound.h")
s = ins_after(s, "bool IsStage3();", ["bool TuneSfx();                   // 🔴 docs/78 §5z-15・§5z-17 段 3: xgear.CCSfxTune（新しい音 8 つ・第 3 段の間だけ）"])
save("XGearCCSound.h", s)

s = load("XGearCCCombatView.cpp")
s = sub_line(s, "XGearCCSound::Play(XGearCCSound::EId(int32(XGearCCSound::EId::ShotAssault) + FMath::Clamp(int32(Shooter->RoleIdx), 0, 4)));",
             "XGearCCSound::Play(XGearCCSound::EId(int32(XGearCCSound::EId::ShotAssault) + FMath::Clamp(int32(Shooter->RoleIdx), 0, 4)));",
             "XGearCCSound::Play((Shooter->RoleIdx == 1 && (XGearCCCfg::TuneOf(GetWorld()) & 1) != 0 && XGearCCSound::TuneSfx()) ? XGearCCSound::EId::ShotShotgun : XGearCCSound::EId(int32(XGearCCSound::EId::ShotAssault) + FMath::Clamp(int32(Shooter->RoleIdx), 0, 4)));   // 🔴 段 3: 重散弾の音")
save("XGearCCCombatView.cpp", s)

s = load("XGearCCSoundWorld.cpp")
s = sub_line(s, "struct FRayPend { FVector Pos = FVector::ZeroVector; float EndTime = 0.f; };", "float EndTime = 0.f; };", "float EndTime = 0.f; bool bBar = false; };   // bBar = 衛星攻撃 v2（予告 2 秒）の輪 = 着弾の音が別")
s = sub_line(s, "if (bBarS) { if (SNow - GBarrWarnT > 1.2f || SNow < GBarrWarnT) { GBarrWarnT = SNow; Play(EId::RayWarn, 0.8f, &P, FOld::None(), Late); ++GNField; } }",
             "Play(EId::RayWarn, 0.8f, &P, FOld::None(), Late); ++GNField; } }",
             "Play(bBar2 ? EId::BarrageWarn : EId::RayWarn, bBar2 ? 1.f : 0.8f, &P, FOld::None(), Late); ++GNField; } }")
s = sub_line(s, "const bool bBarS = Fd.StartTime > 0.f;   /* 🔴 docs/78 §5z-15: 衛星攻撃の 1 発 */", "const bool bBarS = Fd.StartTime > 0.f;", "const bool bBarS = Fd.StartTime > 0.f; const bool bBar2 = bBarS && (Fd.EndTime - Fd.StartTime) >= 1.8f && XGearCCSound::TuneSfx();   /* 🔴 段 3: 予告 2 秒の輪 = 新しい予告と着弾の音 */")
s = sub_line(s, "GRays.Add(Key, { P, Fd.EndTime });", "GRays.Add(Key, { P, Fd.EndTime });", "GRays.Add(Key, { P, Fd.EndTime, bBar2 });")
s = sub_line(s, "if (SNow - It.Value().EndTime < 0.6f) { Play(EId::RayLand, 1.f, &It.Value().Pos, FOld::None()); ++GNField; }", "Play(EId::RayLand, 1.f,", "Play(It.Value().bBar ? EId::BarrageLand : EId::RayLand, 1.f,")
s = ins_after(s, "case 3: Field(EId::Canopy); break;", ["case 7: if (XGearCCSound::TuneSfx()) { Play(EId::PanelPlace, 1.f, &P, FOld::None()); ++GNField; } break;   // 🔴 段 3: 加速パネルが置かれた（自分で置いた時も同じ音）"])
save("XGearCCSoundWorld.cpp", s)

s = load("XGearCCCombatView6.cpp")
s = ins_after(s, '#include "XGearCCTuning.h"', ['#include "XGearCCSound.h"   // 🔴 段 3: 機体とスキルの調整の新しい音（見えと同じ刻み）'], nth=0)
s = sub_line(s, "if (Up & 32) { Burst(Feet, FVector::UpVector, Rm7 * 0.5f, Rm7 * 2.2f, 0.28f, Tc7); }", "0.28f, Tc7); }", "0.28f, Tc7); if (XGearCCSound::TuneSfx()) { XGearCCSound::Play(XGearCCSound::EId::PanelBoost, 1.f, bOwn ? nullptr : &Pos, XGearCCSound::FOld::None()); } }")
s = sub_line(s, "if (G.TnHc == 2 && Hc == 1 && bHeld) {", "++NTn[3]; }", "++NTn[3]; if (XGearCCSound::TuneSfx()) { XGearCCSound::Play(XGearCCSound::EId::FlyShiftDown, 1.f, bOwn ? nullptr : &Pos, XGearCCSound::FOld::None()); } }")
s = sub_line(s, "else if (G.TnHc == 1 && Hc == 2 && bHeld) {", "++NTn[3]; }", "++NTn[3]; if (XGearCCSound::TuneSfx()) { XGearCCSound::Play(XGearCCSound::EId::FlyShiftUp, 1.f, bOwn ? nullptr : &Pos, XGearCCSound::FOld::None()); } }")
s = sub_line(s, "if (Every(G.TnNext[1], 0.9f)) { Burst(Feet, FVector::UpVector, Rm7 * 0.4f, Rm7 * 3.2f, 0.55f, A1(Tc7, 0.9f)); }", "0.55f, A1(Tc7, 0.9f)); }", "0.55f, A1(Tc7, 0.9f)); if (XGearCCSound::TuneSfx()) { XGearCCSound::Play(XGearCCSound::EId::DecoyScout, 1.f, &Pos, XGearCCSound::FOld::None()); } }")
s = ins_before(s, "// ---- 結晶の輪の見えない縁（自分だけ）", [
    "// ---- スキャン・追尾の印の付いた敵（味方だけに届く印の一覧）: 効果の間だけ、足元に味方の色の回る輪（いつもの照準の枠と別の印 = 批評 r2・敵役）----",
    "if (!bAlly && TsTn)",
    "{",
    "\tbool bMk7 = false;",
    "\tfor (const FXGearCCMark& Mk7 : TsTn->Marks) { if (Mk7.Target == P && NowS < Mk7.EndTime) { bMk7 = true; break; } }",
    "\tif (bMk7)",
    "\t{",
    "\t\tconst FLinearColor Cm7 = A1(XGearCCCfg::TeamColor(Lt, Lt), 1.f);",
    "\t\tX2Draw(GK(P, 242), TEXT(\"RingThin\"), TEXT(\"Glyph_N\"), FTransform(FRotator(0.f, -Tw * 70.f, 0.f), Feet, FVector(Rm7 * 1.35f)), Cm7, 3.f, 0.f, 0.95f, 0.f);",
    "\t\tX2Draw(GK(P, 243), TEXT(\"RingThin\"), TEXT(\"FloorRing_N\"), FTransform(FRotator::ZeroRotator, Feet, FVector(Rm7 * 1.10f)), A1(Cm7, 0.7f), 12.f, -1.2f, 0.8f, 0.6f);",
    "\t}",
    "}",
])
save("XGearCCCombatView6.cpp", s)
commit()
