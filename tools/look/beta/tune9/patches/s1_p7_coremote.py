# -*- coding: utf-8 -*-
# tune9 段 1 の追記（Ric 2026-12-13 09:35・docs/78 §5z-35）:「コアクリスタル内での煌めき演出の削除」
#   特定 = 場の効果「Fd_Mote」（場の息づかい = 拠点の近くで自分の前に漂う琥珀の粒・星形の絵 M_X1_BurstG_N・1.2 秒ごとに 2 か所 × 14 粒・寿命 2.5〜4 秒）。
#     資産 = /Game/XGear/VFX2/NS_X1_Fd_Mote_N（既定の効果の版 xgear.CCFxSet 3 で使う）・NS_X2_Fd_Mote_N（版 6 以上だけ = 今は使わない）。作る = XGearCCVfxBuild.cpp の Add(TEXT("Fd_Mote"), …)。
#     呼ぶ = XGearCCCombatView4.cpp の「6. 場の息づかい」だけ（場の効果の拠点 = 0 コア・1〜2 副拠点 から 110 m の内に居る時）。足した版 = 078c47ef（2026-12-04・P1 VFX 第 2 段 r4 + 第 3 段の土台）。
#   消す = コアの中で出さない: 拠点の一覧からコアを外す + 粒の出る点とカメラがコアの区画の近く（区画の半径 + 15 m）の時は出さない（盤面 A は副拠点がコアから 100 m = 外すだけでは残る）。
#     副拠点の近くの粒は触らない（Ric「ほかの場所で同じ資産が出ている時は、そこは触らずに一覧に書く」）。資産のファイルは残す。
#     口 = xgear.CCCoreMote（0 = 既定 = コアの近くで出さない / 1 = 前 = 出す）。数える口 = xgear.CCMoteLog 1（1 秒ごとに動いている粒の部品の数 [CC-MOTE]）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCCombatView4.cpp")
s = tp.ins_after(s, "#include \"GameFramework/PlayerController.h\"", [
    "#include \"NiagaraComponent.h\"   // 🔴 tune9 段 1（docs/78 §5z-35）: コアの粒の数え（[CC-MOTE]）",
    "#include \"NiagaraSystem.h\"",
])
s = tp.ins_after(s, "static FAutoConsoleVariableRef CVarXGearCCFxFieldTest(", [
    "// 🔴 tune9 段 1（Ric 2026-12-13 09:35・docs/78 §5z-35「コアクリスタル内での煌めき演出の削除」）: 場の息づかい（Fd_Mote = 漂う琥珀の粒）をコアの近くで出さない",
    "static int32 GXGearCCCoreMote = 0, GXGearCCMoteLog = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCCoreMote(TEXT(\"xgear.CCCoreMote\"), GXGearCCCoreMote, TEXT(\"CC tune9（docs/78 §5z-35）: コアの近くの漂う琥珀の粒（場の息づかい Fd_Mote）。0 = 出さない（既定 = Ric 2026-12-13）/ 1 = 前 = 出す。副拠点の近くの粒は前のまま\"));",
    "static FAutoConsoleVariableRef CVarXGearCCMoteLog(TEXT(\"xgear.CCMoteLog\"), GXGearCCMoteLog, TEXT(\"CC tune9 計器: 1 = 1 秒ごとに [CC-MOTE]（動いている漂う粒の部品の数・粒の数の上限 = 部品 × 14・カメラからコアまで）\"));",
])
s = tp.rep(s, T + T + "for (const FVector& S : FdFloor) { if (FVector::DistSquared2D(S, CamP) <= FMath::Square(11000.0)) { bNearSite = true; break; } }" + NL,
           T + T + "// 🔴 tune9 段 1（docs/78 §5z-35）: 拠点の一覧の 0 番 = コアを外す（xgear.CCCoreMote 1 = 前 = コアでも出す）。副拠点（1 番から）は前のまま" + NL
           + T + T + "for (int32 Si = (GXGearCCCoreMote != 0) ? 0 : 1; Si < FdFloor.Num(); ++Si) { if (FVector::DistSquared2D(FdFloor[Si], CamP) <= FMath::Square(11000.0)) { bNearSite = true; break; } }" + NL
           + T + T + "const UXGearCCBoard* BdM = UXGearCCBoard::Get(W);" + NL
           + T + T + "const double CoreKeepR = 100.0 * double((BdM ? BdM->ZoneRM : 20.f) + 15.f);   // コアの区画の半径 + 15 m の内 = 出さない（盤面 A は副拠点がコアから 100 m = 一覧から外すだけでは残る）" + NL
           + T + T + "const bool bCamInCore = GXGearCCCoreMote == 0 && FdSites.Num() > 0 && FVector::DistSquared2D(FdSites[0], CamP) <= CoreKeepR * CoreKeepR;" + NL
           + T + T + "if (bCamInCore) { bNearSite = false; }" + NL)
s = tp.rep(s, T + T + T + T + "XGearCCFx2::Field(W, TEXT(\"Fd_Mote\"), FVector(Mp.X, Mp.Y, CamP.Z - 60.f + 120.f * FMath::Cos(Ph * 1.3f)), UpRot4, true, 11);" + NL,
           T + T + T + T + "if (GXGearCCCoreMote == 0 && FdSites.Num() > 0 && FVector::DistSquared2D(FdSites[0], Mp) <= CoreKeepR * CoreKeepR) { continue; }   // 🔴 tune9 段 1: 粒の出る点がコアの近く = 出さない" + NL
           + T + T + T + T + "XGearCCFx2::Field(W, TEXT(\"Fd_Mote\"), FVector(Mp.X, Mp.Y, CamP.Z - 60.f + 120.f * FMath::Cos(Ph * 1.3f)), UpRot4, true, 11);" + NL)
# 数え（1 秒ごと・口が 1 の時だけ）
s = tp.rep(s, T + "TRACE_CPUPROFILER_EVENT_MANUAL_END();" + NL + "}" + NL,
           T + "if (GXGearCCMoteLog != 0)" + NL + T + "{" + NL
           + T + T + "// 🔴 tune9 段 1 の計器（docs/78 §5z-35）: 動いている漂う粒の部品の数（Fd_Mote の資産の部品）= 粒の数の上限は部品 × 14（1 部品 = 14 粒を 1 回出して 2.5〜4 秒）" + NL
           + T + T + "static double MoteLogAt = -10.0;" + NL
           + T + T + "if (Now < MoteLogAt - 1.0) { MoteLogAt = -10.0; }   // 世界を開き直した（時計が 0 へ戻る）" + NL
           + T + T + "if (Now - MoteLogAt >= 1.0)" + NL + T + T + "{" + NL
           + T + T + T + "MoteLogAt = Now;" + NL
           + T + T + T + "int32 NMote = 0, NAll = 0;" + NL
           + T + T + T + "for (TObjectIterator<UNiagaraComponent> It; It; ++It)" + NL + T + T + T + "{" + NL
           + T + T + T + T + "if (It->GetWorld() != W || !It->IsActive()) { continue; }" + NL
           + T + T + T + T + "++NAll;" + NL
           + T + T + T + T + "if (const UNiagaraSystem* Sy = It->GetAsset()) { if (Sy->GetName().Contains(TEXT(\"Fd_Mote\"))) { ++NMote; } }" + NL
           + T + T + T + "}" + NL
           + T + T + T + "FVector CamL = FVector::ZeroVector; FRotator CamLR = FRotator::ZeroRotator;" + NL
           + T + T + T + "if (APlayerController* PCl = W->GetFirstPlayerController()) { PCl->GetPlayerViewPoint(CamL, CamLR); }" + NL
           + T + T + T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-MOTE] t=%.1f 漂う粒の部品 %d（粒 ≤ %d）・動いている Niagara の部品 %d ｜ カメラからコアまで %.1f m・コアの粒 %s\"), Now, NMote, NMote * 14, NAll," + NL
           + T + T + T + "       FdSites.Num() > 0 ? float(FVector::Dist2D(FdSites[0], CamL)) / 100.f : -1.f, GXGearCCCoreMote != 0 ? TEXT(\"出す（前）\") : TEXT(\"出さない（既定）\"));" + NL
           + T + T + "}" + NL + T + "}" + NL
           + T + "TRACE_CPUPROFILER_EVENT_MANUAL_END();" + NL + "}" + NL)
tp.save("XGearCCCombatView4.cpp", s)
tp.commit()
