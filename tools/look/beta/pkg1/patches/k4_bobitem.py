# -*- coding: utf-8 -*-
"""PKG1 計器 4: 撮る口 17 の揺れの時計を、項目ごとにそろえ直す（xgear.CCShotBobT ≥ 0 の時）。
  ① 項目で xgear.CCShotBobT を替えられる = 1 本のランで位相を振って、基準の枚の位相を探せる（開発の版）
  ② 止めている間（時間の倍率 0.0001）の小さなずれも項目ごとに消える
  見た目だけ・撮る口 17 の中だけ（前と同じ範囲）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, ins_after  # noqa: E402

P = load("XGearCCGameMode.cpp")
P = ins_after(P, "if (Kk < Nb) { ShotApply(Items[Kk].Value); }", [
    "// 🔴 PKG1: 項目ごとに揺れの時計をそろえ直す（項目が xgear.CCShotBobT を替えた時もその値で・見た目だけ）",
    "if (ShotMode == 17 && Kk < Nb && GXGearCCShotBobT >= 0.f) { for (TActorIterator<AXGearCCPawn> Ib2(GetWorld()); Ib2; ++Ib2) { Ib2->RigPinBobClock(GXGearCCShotBobT); } }"])
save("XGearCCGameMode.cpp", P)
commit()
print("OK k4 bob per item")
