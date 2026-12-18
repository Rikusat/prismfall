# -*- coding: utf-8 -*-
"""HUD4i 差し込み 3（計器）: 撃破の手柄の台本（xgear.CCKillTest）は規則の Kill を直に呼ぶ = 当たりの知らせ（ClientHit）が撃った人に届かない
  = 手元の撃破の印の時計（KillFlashT 2.5 秒）が始まらず、相手の位置の撃破の印が出ない（build_i2 の測り k2: 撃破の知らせは出た・印の行は 0）。
  xgear.CCKillTestNear 1 の時だけ、本物の撃破と同じに当たりの知らせも送る（開発の版だけ・ほかのリグと同じ形 = Kill → ClientHit）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

P = load("XGearCCRules.cpp")
P = rep(P, "\t\t\tKill(Ek, Hk, TEXT(\"台本 撃破の手柄\"));\n",
        "\t\t\tKill(Ek, Hk, TEXT(\"台本 撃破の手柄\"));\n"
        "\t\t\tif (GXGearCCKillTestNear != 0) { Hk->ClientHit(Ek, 1.f, Ek->bDead); }   // 🔴 HUD4i（計器）: 本物の撃破と同じに、当たりの知らせ（撃破）を撃った人へ送る = 手元の撃破の印の時計が始まる\n")
save("XGearCCRules.cpp", P)
commit()
print("OK i3")
