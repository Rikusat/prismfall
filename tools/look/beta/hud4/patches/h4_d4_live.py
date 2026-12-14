# -*- coding: utf-8 -*-
"""HUD4 段 D の直し 2（導線のリグのラン shot_Dr1 で見つけた）: 会議の画面が会議の間に一度も描かれなかった（描かれたのは出撃の後の消える動きだけ）。
   原因 = 「HUD4 で描くフレーム」（Hud4Live）は試合の中だけ（導線の画面でない・役が決まって HP がある）= 会議の間はいつも偽 → 条件から外して口 xgear.CCHud4 を見る。
   盤面の枠が置かれない = 会議のリグも動かなかった（盤面がまだ描かれていない = 待つ）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

U = "XGearCCHUD.cpp"
u = load(U)
u = rep(u, "XGearCCCfg::Meet() != 0 && bGlassUI && XGearCCCfg::Hud4Live()", "XGearCCCfg::Meet() != 0 && bGlassUI && XGearCCCfg::Hud4() != 0")
save(U, u)
L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tif (!Me || !Canvas || !GL || !XGearCCCfg::Hud4Live()) { return; }\n\tconst bool bMock5",
        "\tif (!Me || !Canvas || !GL || XGearCCCfg::Hud4() == 0) { return; }   // 🔴 HUD4 で描くフレーム（Hud4Live）は試合の中だけ = 口を見る\n\tconst bool bMock5")
save(L, s)
commit()
print("OK d4 live")
