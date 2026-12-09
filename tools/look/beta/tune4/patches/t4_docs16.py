# -*- coding: utf-8 -*-
# docs/97 §1 の口の表: xgear.CCRoleTest の説明が「32 本」のまま = 表の行は 44（2 つ目の追記 35 行〔同じ原本を 2 行で使う分身の弾・鍵の字の入れ替えの 2 行を含む〕+ 右クリック 9 行）。
# 数えた所 = XGearCCSoundRole.cpp の enum class ER（Count を除く 44）。1 回だけ当てる台本
import io

p = "docs/97_SFX_Record.md"
s = io.open(p, encoding="utf-8", newline="").read()
a = "1 = 32 本を表の順に 1.5 秒おきに 1 回ずつ（自機から・済むと 0 に戻る）"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "1 = 表の 44 行（2 つ目の追記 35 行〔分身の弾と主射撃で同じ原本・鍵の字の入れ替えの 2 行を含む〕+ 右クリック 9 行）を表の順に 1.5 秒おきに 1 回ずつ（自機から・ループは 1.4 秒で消す・済むと 0 に戻る）")
io.open(p, "w", encoding="utf-8", newline="").write(s)
c = io.open(p, encoding="utf-8").read()
ok = "1 = 表の 44 行" in c and "1 = 32 本を表の順に" not in c
print(("✅ " if ok else "🔴 ") + "docs/97 xgear.CCRoleTest の行の数")
assert ok
