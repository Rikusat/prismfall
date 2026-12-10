# -*- coding: utf-8 -*-
"""敵の印・体力の棒のはみ出し（U-1）を測る枚の台本（実験のビルド = xgear.CCHudMarkLog の在る版で回す）。

  py -3 -X utf8 tools/look/beta/tune5/scripts/gen_hudmark_script.py > tools/look/beta/tune5/scripts/t5_hudmark.txt

1 つの組 = 同じ場面で、印の大きさ 0.3 倍（xgear.CCHudMarkK 0.3 = A）と 1.0 倍（B）を 0.2 秒おきに撮る。A と B の差 = 印と棒と暗い下敷きの画素だけ
（小さい印は大きい印の箱の内に収まる = 箱の外の差 = はみ出し）。前の線の形は出てこない。枚の名前 = mk_<場面>_<a | b>。
場面 = 近い（棒なし）・近い（棒つき = 当てて 1.6 秒後 = 当たりの数は消えている）・遠い 45 m・画面の上の端（狙いを下へ向ける 2 段）・当てた直後（1.3 倍と数の置き場 = 画で見る用）。
"""
L = ["# 敵の印のはみ出しの測り（tools/look/beta/tune5/scripts/gen_hudmark_script.py の生成物）",
     "0.5 xgear.CCHudMarkLog 1",
     "0.8 xgear.CCVfxDo me:-57.36:-81.92:55",
     "1.0 xgear.CCVfxDo foe:14:-3",
     "1.1 xgear.CCVfxDo ally:11:9"]


def pair(t, name):
    return ["%.2f xgear.CCHudMarkK 0.3" % t, "%.2f xgear.CCVfxDo png:mk_%s_a" % (t + 0.2, name),
            "%.2f xgear.CCHudMarkK 1.0" % (t + 0.4), "%.2f xgear.CCVfxDo png:mk_%s_b" % (t + 0.6, name)]


L += pair(2.5, "near_nobar")
t = 4.0
L += ["%.2f xgear.CCVfxDo fire:0:foe:0.5" % t]
L += pair(t + 1.6, "near_bar")
t += 4.0
L += ["%.2f xgear.CCVfxDo me:-57.36:-81.92:55" % t, "%.2f xgear.CCVfxDo foe:45:-4" % (t + 0.05)]
L += pair(t + 1.5, "far45")
t += 3.5
for i, pd in enumerate((-12, -18, -24)):
    L += ["%.2f xgear.CCVfxDo me:-57.36:-81.92:55" % t, "%.2f xgear.CCVfxDo foe:14:-3" % (t + 0.05), "%.2f xgear.CCVfxDo aimpitch:%d" % (t + 0.1, pd)]
    L += pair(t + 1.8, "top%d" % (-pd))
    t += 3.5
L += ["%.2f xgear.CCVfxDo aimpitch:-3" % t, "%.2f xgear.CCVfxDo me:-57.36:-81.92:55" % (t + 0.05), "%.2f xgear.CCVfxDo foe:14:-3" % (t + 0.1),
      "%.2f xgear.CCVfxDo fire:0:foe:1.6" % (t + 1.5),
      "%.2f xgear.CCVfxDo png:mk_hit_1" % (t + 2.2), "%.2f xgear.CCVfxDo png:mk_hit_2" % (t + 2.5), "%.2f xgear.CCVfxDo png:mk_hit_3" % (t + 2.8),
      "%.2f xgear.CCHudMarkLog 0" % (t + 4.0)]
print("\n".join(L))
