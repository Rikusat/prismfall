# -*- coding: utf-8 -*-
# docs/97 §8h の数の訂正: 「盾の当たり 30 回」は 3 つの区間（口 0・口 2・口 1）の合計だった = 口 1 の区間は 10 回（A3r の [CC-FX2] の守りの面 20 → 30）・
# 見送り = 同じバリアの間で 6・数で 0（[CC-ROLE] の 30 秒の行）。1 回だけ当てる台本
import io

p = "docs/97_SFX_Record.md"
s = io.open(p, encoding="utf-8", newline="").read()
a = "（撃たれる側 = 盾の当たり 30 回 → 間と数で絞って 4 回）"
assert s.count(a) == 1
s = s.replace(a, "（撃たれる側 = 口 1 の区間の盾の当たり 10 回 → 同じバリアの間 0.25 秒で 6 回を見送り 4 回・数の上限で見送った 0）")
io.open(p, "w", encoding="utf-8", newline="").write(s)
c = io.open(p, encoding="utf-8").read()
ok = "口 1 の区間の盾の当たり 10 回" in c and "盾の当たり 30 回" not in c
print(("✅ " if ok else "🔴 ") + "docs/97 §8h の盾の当たりの数")
assert ok
