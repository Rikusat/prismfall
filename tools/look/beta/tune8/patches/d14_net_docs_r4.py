# -*- coding: utf-8 -*-
# tune8 4 回目: docs/86 の N-14 の例外の文に 4 回目の変更を書き足す（関数・枝の数は変わらない = 足したのは組・口・見えの印の欄だけ）。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "docs", "86_CC_Network_Design.md")
s = io.open(P, encoding="utf-8", newline="").read()
a = "区画の円は、縁への押し戻しは前のまま先に走り、試作の機体だけ「内向きの速度を消す」の代わりに跳ね返す（tune8 3 回目 2026-12-12）。"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, a + "4 回目（2026-12-12）は関数も枝も増やさず、組（ロールごとの既定・止まった所から上限までの秒 `RampSec`・周期の加速の入り切り `bPulseOn`）と見えの印 `bProtoRampDone`（上限に着いた印 = `bBoosting` の見えの出し方 2 だけに効く）を足した。")
a = "`ProtoPulseClk`・`bProtoPulse`・`ProtoStepMark`）を状態の一覧"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "`ProtoPulseClk`・`bProtoPulse`・`ProtoStepMark`・`bProtoRampDone`）を状態の一覧")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("d14 ok")
