# -*- coding: utf-8 -*-
"""HUD4d の直し 2: 2 倍の版の判定 = 絵の読み込み前の仮の大きさ（32 × 32）の間は判定しない（build_d1 の記録 = 最初のフレームに ×8.95 = 仮の大きさで倍率を出した）。
  HUD4 の部品に 32 × 32 の絵は無い（いちばん小さい絵 = accent_segment 109 × 30）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

W = "XGearCCHudWidget.cpp"
w = load(W)
w = rep(w, "\t\tif (!T1 || T1->GetSizeY() <= 0) { return In; }\n",
        "\t\tif (!T1 || T1->GetSizeY() <= 0) { return In; }\n"
        "\t\tif (T1->GetSizeX() == 32 && T1->GetSizeY() == 32) { return In; }   // 🔴 直し 2: 読み込み前の仮の大きさ（HUD4 の部品に 32 × 32 の絵は無い）= 判定しない\n")
save(W, w)
commit()
print("OK h4d fix2")
