# -*- coding: utf-8 -*-
"""HUD4b 段 F の直し 5: 得点板の下の印を絵で描く（H4MO_mark_fill / glow / line / white / core = scripts/h4_motion_parts.py が描いた白い絵に色を付ける）。
  前（直し 4）= 1 本の閉じた折れ線 = 始まりと終わりの所で線の端の細り（滑らかにする端）が切れ目に見えた（build_f5 の夜の拡大）。絵なら角も切れ目も無い。
  絵の箱 = ひし形の先から先（200 / 256）= 一辺 2R × 256 / 200"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
a0 = s.index("\t\t\t\tauto Fill = [&](float Rf, const FLinearColor& Fc)   // ひし形の塗り = 1 画素の横の帯")
a1 = s.index("\t\t\t\tRr = R * 1.25f;\n", a0)
assert s.count("\t\t\t\tauto Fill = [&](float Rf, const FLinearColor& Fc)   // ひし形の塗り = 1 画素の横の帯") == 1
new = ("\t\t\t\t// 🔴 直し 5: 絵で描く（線の端の細りで角や始まりに切れ目が出ない）= 塗り → 外の光 → 色の線 → 白い芯 → 中の小さなひし形\n"
       "\t\t\t\tconst float Bx = R * 2.56f;   // 絵の箱 = ひし形の先から先（200 / 256）\n"
       "\t\t\t\tauto Lay = [&](const TCHAR* Id, const FLinearColor& Tc) { LTex(Xc - Bx * 0.5f, Yc - Bx * 0.5f, Bx, Bx, Id, Tc); };\n"
       "\t\t\t\tconst bool bBlueM = OwnS >= 0 && bB;\n"
       "\t\t\t\tconst FLinearColor Ll = Lift(Lc, 0.08f), Lw2 = Lift(Lc, bBlueM ? 0.25f : 0.85f);   // 線 = 色を濃く・中 = 青は鮮やかな水色 / 赤と中立は白（見本）\n"
       "\t\t\t\tLay(TEXT(\"H4MO_mark_fill\"), FLinearColor(0.039f, 0.055f, 0.086f, 0.28f));   // 中の暗い塗り = 薄く\n"
       "\t\t\t\tLay(TEXT(\"H4MO_mark_glow\"), FLinearColor(Lc.R, Lc.G, Lc.B, 0.70f));            // 外の淡い光\n"
       "\t\t\t\tLay(TEXT(\"H4MO_mark_line\"), FLinearColor(Ll.R, Ll.G, Ll.B, 1.f));              // 色の線\n"
       "\t\t\t\tLay(TEXT(\"H4MO_mark_white\"), FLinearColor(0.96f, 0.98f, 1.f, 0.90f));          // 白い芯\n"
       "\t\t\t\tLay(TEXT(\"H4MO_mark_core\"), FLinearColor(Lw2.R, Lw2.G, Lw2.B, 1.f));            // 中の小さなひし形\n")
s = s[:a0] + new + s[a1:]
save(L, s)
commit()
print("OK f fix5")
