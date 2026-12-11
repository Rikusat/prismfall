# -*- coding: utf-8 -*-
# tune8: 監査の続きの軽い指摘 1 = コメントの誤り（復帰の時刻は「全員に配られている値」ではなく「持ち主だけに届く計器」）+ ゲートの表の字（H キー → 落とし口の練習のキー）。動きは変わらない。
import io
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

s = tp.load("XGearCCHUDLook.cpp")
s = tp.rep(s, "別の倒れの見分け = 復帰の時刻（全員に配られている値）が変わった時。", "別の倒れの見分け = 自機の復帰の時刻（NetSkill.RespawnAt = 持ち主だけに届く計器・残り秒の計算が前から読んでいる欄）が変わった時。")
tp.save("XGearCCHUDLook.cpp", s)
tp.commit()
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
p = os.path.join(ROOT, "tools", "xgear_gate_table.py")
t = io.open(p, encoding="utf-8", newline="").read()
a = "・外向き・実キー〕+ H キー + 落ちてはいけない"
assert t.count(a) == 1, t.count(a)
io.open(p, "w", encoding="utf-8", newline="").write(t.replace(a, "・外向き・実キー〕+ 落とし口の練習のキー（G・仮）+ 落ちてはいけない"))
print("c2 ok")
