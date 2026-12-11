# -*- coding: utf-8 -*-
# tune7 段 A-4 の直し 2: a8（ブラシの絵の大きさを毎回 入れ直す）では直らなかった（枚で確かめた = 端は潰れたまま）。
#   端の幅は、ブラシが控えている描画の資源（ResourceHandle）の絵の大きさから決まる。控えは 1 度作ると作り直されない = 仮の 32 × 32 の時の物が残る。
#   直し = 絵の大きさが前に見た値から変わったら、ブラシごと作り直す（控えも取り直される）。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCHudWidget.cpp")
a = (T * 3 + "if (Br.GetResourceObject() != T) { Br = FSlateBrush(); Br.SetResourceObject(T); Br.ImageSize = FVector2D(T->GetSizeX(), T->GetSizeY()); }" + tp.NL
     + T * 3 + "Br.ImageSize = FVector2D(T->GetSizeX(), T->GetSizeY());   // 🔴 tune7: 毎回 入れ直す（起動の直後 = 絵が読み込みの途中の仮の 32 × 32 の時に作ったブラシの大きさが残り、3 つに割る描きの端が潰れた）")
assert s.count(a) == 1, s.count(a)
b = (T * 3 + "// 🔴 tune7: 絵の大きさが前に見た値から変わったら、ブラシごと作り直す。起動の直後は絵が読み込みの途中（仮の 32 × 32）の事が在り、その時に作ったブラシは" + tp.NL
     + T * 3 + "//    描画の資源の控え（絵の大きさ込み）を持ち続ける = 3 つに割る描き（種類 3）の「伸ばさない端」が 12 分の 1 に潰れた（撮影の台本のランで出た・計器 [CC-HUD-DIAG3] で名指し）" + tp.NL
     + T * 3 + "const FVector2D TexNow(T->GetSizeX(), T->GetSizeY());" + tp.NL
     + T * 3 + "if (Br.GetResourceObject() != T || Br.ImageSize != TexNow) { Br = FSlateBrush(); Br.SetResourceObject(T); Br.ImageSize = TexNow; }")
s = s.replace(a, b)
tp.save("XGearCCHudWidget.cpp", s)
tp.commit()
print("a8b ok")
