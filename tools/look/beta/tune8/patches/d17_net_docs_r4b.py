# -*- coding: utf-8 -*-
# tune8 4 回目: 監査（Opus・net_audit_tune8_r4.md）の軽い 1〜3 = docs/86 の N-14 の例外の文の言い方を直す（文だけ）。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "docs", "86_CC_Network_Design.md")
s = io.open(P, encoding="utf-8", newline="").read()
a = ("4 回目（2026-12-12）は関数も枝も増やさず、組（ロールごとの既定・止まった所から上限までの秒 `RampSec`・周期の加速の入り切り `bPulseOn`）と"
     "見えの印 `bProtoRampDone`（上限に着いた印 = `bBoosting` の見えの出し方 2 だけに効く）を足した。")
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "4 回目（2026-12-12）は運動の関数も `StepOnce` の枝も増やさず、組（ロールごとの既定 = 機体の側に組を選ぶ関数 `CCProtoSetFor`・止まった所から上限までの秒 `RampSec`・周期の加速の入り切り `bPulseOn`）と、"
                 "上限に着いた印 `bProtoRampDone`（見えの出し方 2 の時だけ `bBoosting` に効く。`bBoosting` は見えのほか、分身の点火の写し・`BoostStarts`・`BoostUsedSec`・網の姿の Flags にも届く）を足した。")
a = "を状態の一覧・網の姿・台帳へ足し、分身と bot も同じ式にし、"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "を状態の一覧・網の姿・台帳へ足し、組をサーバーとクライアントで同じに作る道（4 回目から組はロール〔複製される〕と手元の口で決まる = サーバーが決めて配る、または表を固定して口を読まない）と、"
                 "見えの出し方 2 を `bBoosting` から分けて見えだけの欄にするかを決め、分身と bot も同じ式にし、")
a = "`net_audit_tune8_r3.md` 軽い 1・2・8）"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "`net_audit_tune8_r3.md` 軽い 1・2・8・`net_audit_tune8_r4.md` 軽い 1〜3）")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("d17 ok")
