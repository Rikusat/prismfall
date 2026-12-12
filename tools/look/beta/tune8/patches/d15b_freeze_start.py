# -*- coding: utf-8 -*-
# tune8 の続き（追記 5）: 撮る道具の起動の命令にも空の時刻 90（昼）を入れる = 最初の框の前から空を昼にしておく（状態 A は框ごとに打つ = 1 枚目の前に露出が落ち着かない恐れ）。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "tools", "xgear_cc_freeze.py")
s = io.open(P, encoding="utf-8", newline="").read()
a = '    extra = ("xgear.CCHud 0, xgear.CCFrameABSettle 2.5,'
assert s.count(a) == 1, s.count(a)
s = s.replace(a, '    extra = ("xgear.CCSkyT 90, xgear.CCHud 0, xgear.CCFrameABSettle 2.5,')   # 🔴 tune8 追記 5: 空の時刻 = 状態 A と同じ 90（起動から）
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("d15b ok")
