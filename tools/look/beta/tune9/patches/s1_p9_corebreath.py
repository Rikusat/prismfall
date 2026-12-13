# -*- coding: utf-8 -*-
# tune9 段 1（docs/78 §5z-35）: t9_1d の前と後の画（shot_mote1）で、後（Fd_Mote = 0 部品）にも星形の粒が残っていた。
#   = 場の効果「Fd_Breath」（場の息づかいの脈 = 琥珀の輪 RingG + 同じ星形の粒 BurstG@N 14 個・大きさ 1.2〜2.8 m・寿命 2〜3.2 秒・1.8 秒ごと）が、
#     コアの拠点の床（コアの中・-5.9 m）に出ていた。→ コアの拠点（0 番）では出さない（xgear.CCCoreMote 1 = 前 = 出す）。副拠点は前のまま。
#   🔴 輪も同じ効果の部品 = 一緒に消える（輪だけ残すには効果の作り直し = content の工程が要る）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
s = tp.load("XGearCCCombatView4.cpp")
s = tp.rep(s, "for (const FVector& S : FdFloor) { if (FVector::DistSquared2D(S, CamP) <= FMath::Square(14000.0)) { XGearCCFx2::Field(W, TEXT(\"Fd_Breath\"), S + FVector(0.f, 0.f, 40.f), UpRot4, true, 11); } }",
           "for (int32 Si = (GXGearCCCoreMote != 0) ? 0 : 1; Si < FdFloor.Num(); ++Si) { const FVector& S = FdFloor[Si]; if (FVector::DistSquared2D(S, CamP) <= FMath::Square(14000.0)) { XGearCCFx2::Field(W, TEXT(\"Fd_Breath\"), S + FVector(0.f, 0.f, 40.f), UpRot4, true, 11); } }   // 🔴 tune9 段 1（docs/78 §5z-35）: コアの拠点（0 番）の脈 = 琥珀の輪 + 星形の粒（コアの中）を出さない。副拠点は前のまま")
# 数え: Fd_Breath の部品も数える
s = tp.rep(s, "if (const UNiagaraSystem* Sy = It->GetAsset()) { if (Sy->GetName().Contains(TEXT(\"Fd_Mote\"))) { ++NMote; } }",
           "if (const UNiagaraSystem* Sy = It->GetAsset()) { if (Sy->GetName().Contains(TEXT(\"Fd_Mote\"))) { ++NMote; } else if (Sy->GetName().Contains(TEXT(\"Fd_Breath\"))) { ++NBreath; } }")
s = tp.rep(s, "int32 NMote = 0, NAll = 0;", "int32 NMote = 0, NBreath = 0, NAll = 0;")
s = tp.rep(s, "TEXT(\"[CC-MOTE] t=%.1f 漂う粒の部品 %d（粒 ≤ %d）・動いている Niagara の部品 %d ｜",
           "TEXT(\"[CC-MOTE] t=%.1f 漂う粒の部品 %d（粒 ≤ %d）・脈の部品 %d（粒 ≤ %d）・動いている Niagara の部品 %d ｜")
s = tp.rep(s, "Now, NMote, NMote * 14, NAll,", "Now, NMote, NMote * 14, NBreath, NBreath * 14, NAll,")
tp.save("XGearCCCombatView4.cpp", s)
tp.commit()
