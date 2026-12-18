# -*- coding: utf-8 -*-
"""HUD4i 差し込み 4（計器）: 撃破の印の測り用のリグの置き方を直す。
  build_i3 の測り k3: 敵を 1.5 秒前に 14 m 先へ置いたら、敵が 4 m まで寄り、前へ進む自機が 0.6 秒で通り過ぎた = 印の位置がカメラの後ろへ出て、印が 0.57 秒で消えた（印の作りどおり = 画面の外は描かない）。
  → 0.3 秒前に 30 m 先へ置く（自機は 1.8 秒で 12.6 m 進む = 印が消えるまで画面の内）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

P = load("XGearCCRules.cpp")
P = rep(P, "InPlay() && MatchT() >= GXGearCCKillTest - 1.5f)", "InPlay() && MatchT() >= GXGearCCKillTest - 0.3f)")
P = rep(P, "FVector(Fw.X, Fw.Y, 0.f) * 1400.f;", "FVector(Fw.X, Fw.Y, 0.f) * 3000.f;")
P = rep(P, "の前 14 m に置いた（向き %.0f°）", "の前 30 m に置いた（向き %.0f°）")
P = rep(P, "撃破の印（相手の位置の印）の測り = 台本の 1.5 秒前に、いちばん近い敵を人の機体の前 14 m に置く", "撃破の印（相手の位置の印）の測り = 台本の 0.3 秒前に、いちばん近い敵を人の機体の前 30 m に置く")
P = rep(P, "の 1.5 秒前に、いちばん近い敵を人の機体の前 14 m に置く（撃破の印が画面の内に出る）", "の 0.3 秒前に、いちばん近い敵を人の機体の前 30 m に置く（撃破の印が画面の内に出る）")
save("XGearCCRules.cpp", P)
commit()
print("OK i4")
