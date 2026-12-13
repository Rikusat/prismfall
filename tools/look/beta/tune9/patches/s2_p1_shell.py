# -*- coding: utf-8 -*-
# tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36）:
#   ① もや = 機体の写し（材 M_X2_HullFx_N・Nanite を切った粗いメッシュを面から 5〜9 cm 外へ）を、状態（破甲・減速・麻痺・封印・免疫）の「面」と
#      アサルトの E の紫のオーラで描かない。口 xgear.CCFxStatusShell（0 = 描かない = 既定 / 1 = 前）。資産と、ほかの写し（突進の金・回復・分身 ほか）は前のまま
#   ② コアの脈（Fd_Breath）と漂う粒（Fd_Mote）を別々に戻す: xgear.CCCoreMote 0 = どちらも出さない（既定）/ 1 = 両方（前）/ 2 = 漂う粒だけ / 3 = 脈だけ
#   ③ 撮る口 14 = 時間を止めた同じ瞬間に、写し 有り / 無し / 有り / 無し（2 組 = 1 フレームのちらつきを数えない）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ① もやの口（CombatView6）
s = tp.load("XGearCCCombatView6.cpp")
s = tp.rep(s, "#include \"Materials/MaterialInterface.h\"" + NL + NL + "namespace" + NL,
           "#include \"Materials/MaterialInterface.h\"" + NL + NL
           + "// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36「アサルトの E スキル使用時や状態異常時に機体をかたどったもや」）:" + NL
           + "//    もや = 機体の写し（材 /Game/XGear/VFX2/M_X2_HullFx_N・Nanite を切った粗いメッシュを面から 5〜9 cm 外へ・半透明の柄と縁）= 演出（2026-12-06 技の抜けを埋める回の「面」の層・" + NL
           + "//    2026-12-08 tune1 段 2 の E の紫のオーラ）。0 = 状態（破甲・減速・麻痺・封印・免疫）とアサルトの E のオーラで写しを描かない（既定）/ 1 = 前（描く）。" + NL
           + "//    ほかの写し（アサルトの Q の金・回復の区画・巡回する分身・飛んでいる相手の縁・残像・当たった所の光）と資産は前のまま。形の層（板・霜・稲妻・輪と鎖・欠片）と HUD の状態の行は前のまま" + NL
           + "static int32 GXGearCCFxStatusShell = 0;" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCFxStatusShell(TEXT(\"xgear.CCFxStatusShell\"), GXGearCCFxStatusShell," + NL
           + T + "TEXT(\"CC tune9 段 2（docs/78 §5z-36）: 状態（破甲・減速・麻痺・封印・免疫）とアサルトの E の紫のオーラで、機体の写し（M_X2_HullFx_N = 機体の形のもや）を 0 = 描かない（既定）/ 1 = 前（描く）。見えだけ\"));" + NL + NL
           + "namespace" + NL)
for frag in ("X2DrawSM(GK(P, 1), Bm, TEXT(\"HullFx_N\")", "X2DrawSM(GK(P, 2), Bm, TEXT(\"HullFx_N\")", "X2DrawSM(GK(P, 4), Bm, TEXT(\"HullFx_N\")",
             "X2DrawSM(GK(P, 8), Bm, TEXT(\"HullFx_N\")", "X2DrawSM(GK(P, 9), Bm, TEXT(\"HullFx_N\")", "X2DrawSM(GK(P, 202), Bm7, TEXT(\"HullFx_N\")"):
    s = tp.rep(s, frag, "if (GXGearCCFxStatusShell != 0) " + frag)   # 🔴 tune9 段 2: もや（写し）は口が 1 の時だけ
tp.save("XGearCCCombatView6.cpp", s)

# ② コアの脈と漂う粒を別々に（CombatView4）
s = tp.load("XGearCCCombatView4.cpp")
s = tp.rep(s, "static FAutoConsoleVariableRef CVarXGearCCCoreMote(TEXT(\"xgear.CCCoreMote\"), GXGearCCCoreMote, TEXT(\"CC tune9（docs/78 §5z-35）: コアの近くの漂う琥珀の粒（場の息づかい Fd_Mote）。0 = 出さない（既定 = Ric 2026-12-13）/ 1 = 前 = 出す。副拠点の近くの粒は前のまま\"));",
           "static FAutoConsoleVariableRef CVarXGearCCCoreMote(TEXT(\"xgear.CCCoreMote\"), GXGearCCCoreMote, TEXT(\"CC tune9（docs/78 §5z-35・§5z-36）: コアの近くの場の息づかい。0 = 漂う粒（Fd_Mote）も拠点の脈（Fd_Breath = 琥珀の床の輪 + 昇る粒 14）も出さない（既定 = Ric 2026-12-13）/ 1 = 両方 出す（前）/ 2 = 漂う粒だけ 出す / 3 = 脈だけ 出す。副拠点の近くは前のまま\"));" + NL
           + "// 🔴 tune9 段 2（docs/78 §5z-36 の 2）: 値 → 漂う粒・脈（1 = 前の両方は値の意味を変えない = RUNBOOK の「xgear.CCCoreMote 1 = 前」のまま）" + NL
           + "static bool CoreMoteOn() { return GXGearCCCoreMote == 1 || GXGearCCCoreMote == 2; }" + NL
           + "static bool CoreBreathOn() { return GXGearCCCoreMote == 1 || GXGearCCCoreMote == 3; }")
s = tp.rep(s, "for (int32 Si = (GXGearCCCoreMote != 0) ? 0 : 1; Si < FdFloor.Num(); ++Si) { if (FVector::DistSquared2D(FdFloor[Si], CamP) <= FMath::Square(11000.0)) { bNearSite = true; break; } }",
           "for (int32 Si = CoreMoteOn() ? 0 : 1; Si < FdFloor.Num(); ++Si) { if (FVector::DistSquared2D(FdFloor[Si], CamP) <= FMath::Square(11000.0)) { bNearSite = true; break; } }   // 🔴 段 2: 漂う粒だけの口")
s = tp.rep(s, "const bool bCamInCore = GXGearCCCoreMote == 0 && FdSites.Num() > 0",
           "const bool bCamInCore = !CoreMoteOn() && FdSites.Num() > 0")
s = tp.rep(s, "if (GXGearCCCoreMote == 0 && FdSites.Num() > 0 && FVector::DistSquared2D(FdSites[0], Mp) <= CoreKeepR * CoreKeepR) { continue; }",
           "if (!CoreMoteOn() && FdSites.Num() > 0 && FVector::DistSquared2D(FdSites[0], Mp) <= CoreKeepR * CoreKeepR) { continue; }")
s = tp.rep(s, "for (int32 Si = (GXGearCCCoreMote != 0) ? 0 : 1; Si < FdFloor.Num(); ++Si) { const FVector& S = FdFloor[Si];",
           "for (int32 Si = CoreBreathOn() ? 0 : 1; Si < FdFloor.Num(); ++Si) { const FVector& S = FdFloor[Si];")
s = tp.rep(s, "GXGearCCCoreMote != 0 ? TEXT(\"出す（前）\") : TEXT(\"出さない（既定）\"),",
           "(GXGearCCCoreMote == 1) ? TEXT(\"漂う粒と脈を出す（前）\") : (GXGearCCCoreMote == 2) ? TEXT(\"漂う粒だけ出す\") : (GXGearCCCoreMote == 3) ? TEXT(\"脈だけ出す\") : TEXT(\"出さない（既定）\"),")
assert "GXGearCCCoreMote != 0" not in s and "GXGearCCCoreMote == 0" not in s, "コアの粒の口の読みの残り"
tp.save("XGearCCCombatView4.cpp", s)

# ③ 撮る口 14（GameMode）
s = tp.load("XGearCCGameMode.cpp")
s = tp.rep(s, "else if (ShotStep > 0 && (ShotMode >= 7 && ShotMode <= 13))   /* 🔴 tune9 段 1: 13 = 仮のブーストの計器 */",
           "else if (ShotStep > 0 && (ShotMode >= 7 && ShotMode <= 14))   /* 🔴 tune9 段 1: 13 = 仮のブーストの計器 / 段 2: 14 = 機体の写し（もや）*/")
s = tp.rep(s, "for (const FShotItem& It : T13) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }" + NL,
           "for (const FShotItem& It : T13) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }" + NL
           + T + T + T + "}" + NL
           + T + T + T + "// 🔴 tune9 段 2（docs/78 §5z-36）: 口 14 = 機体の写し（状態とアサルトの E のオーラのもや）の前と後 = 同じ瞬間の 有り・無し・有り・無し（2 組 = 1 フレームのちらつきを数えない）" + NL
           + T + T + T + "if (ShotMode == 14)" + NL
           + T + T + T + "{" + NL
           + T + T + T + T + "static const FShotItem T14[] = { { TEXT(\"hz_w0\"), TEXT(\"\") }, { TEXT(\"hz_w1\"), TEXT(\"\") }, { TEXT(\"hz_w2\"), TEXT(\"\") }," + NL
           + T + T + T + T + T + "{ TEXT(\"hz_on\"), TEXT(\"xgear.CCFxStatusShell=1\") }, { TEXT(\"hz_off\"), TEXT(\"xgear.CCFxStatusShell=0\") }, { TEXT(\"hz_on2\"), TEXT(\"xgear.CCFxStatusShell=1\") }, { TEXT(\"hz_off2\"), TEXT(\"xgear.CCFxStatusShell=0\") } };" + NL
           + T + T + T + T + "for (const FShotItem& It : T14) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }" + NL)
s = tp.rep(s, "/ 9 = 7 の後に 8。既定 0\"), ECVF_Cheat);   // 監査 β P2: 出荷の版で閉じる",
           "/ 9 = 7 の後に 8 / 13 = 仮のブーストの計器（gg_*）/ 14 = 機体の写し（もや）の 有り・無し（hz_*）。既定 0\"), ECVF_Cheat);   // 監査 β P2: 出荷の版で閉じる")
tp.save("XGearCCGameMode.cpp", s)

tp.commit()
