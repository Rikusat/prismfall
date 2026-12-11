# -*- coding: utf-8 -*-
# tune7 段 A-4 の直し（撮影の台本のランで、左下のパネルと棒の受けの「伸ばさない端」が潰れて写った）:
#   原因（計器 [CC-HUD-DIAG3] で名指し）= 起動の直後、絵がまだ読み込みの途中（仮の 32 × 32）の時に最初の 1 回を描くと、ブラシの絵の大きさ（ImageSize）が 32 × 32 のまま残る
#   （同じ絵なら作り直さない作り）。3 つに割る描き（種類 3）は「端の幅 = 余白 × ImageSize」= 端が 12 分の 1 に潰れた。種類 2（伸ばすだけの絵）は ImageSize を使わないので前からは出ていなかった。
#   直し = 絵と 3 つに割る絵のブラシは、描くたびに絵の今の大きさを入れ直す。計器の行は外す。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCHudWidget.cpp")
i = s.index(T * 3 + "{ static double GDiagT = 0.0;")
j = s.index(tp.NL, i)
s = s[:i] + s[j + len(tp.NL):]
assert "CC-HUD-DIAG3" not in s
a = T * 3 + "if (Br.GetResourceObject() != T) { Br = FSlateBrush(); Br.SetResourceObject(T); Br.ImageSize = FVector2D(T->GetSizeX(), T->GetSizeY()); }"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, a + tp.NL + T * 3 + "Br.ImageSize = FVector2D(T->GetSizeX(), T->GetSizeY());   // 🔴 tune7: 毎回 入れ直す（起動の直後 = 絵が読み込みの途中の仮の 32 × 32 の時に作ったブラシの大きさが残り、3 つに割る描きの端が潰れた）")
tp.save("XGearCCHudWidget.cpp", s)
tp.commit()
print("a8 ok")
