# -*- coding: utf-8 -*-
"""HUD4h 計器 1b: 計器 1 の復帰の塊が if / else の鎖の間に入っていた（一覧の役の指摘・ビルドの前）= else の行の後ろへ動かす"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, NL  # noqa: E402
L = load("XGearCCHUDLook.cpp")
ls = L.split(NL)
i = [k for k, l in enumerate(ls) if "HUD4h（計器・製品では無い）: 復帰の残り秒" in l]
assert len(i) == 1
a = i[0] - 1                       # 塊の始まりの {
assert ls[a].strip() == "{" and "else if (Me->bDead) { Rem = FMath::Max(0.f, Me->NetSkill.RespawnAt - G->Now());" in ls[a - 1]
b = a
while ls[b] != "\t}":
    b += 1                         # 塊の終わりの }
assert ls[b + 1].strip() == "else { Rem = 0.f; Tot = RespTotKeep; }", ls[b + 1]
blk = ls[a:b + 1]
ls[a:b + 2] = [ls[b + 1]] + blk
save("XGearCCHUDLook.cpp", NL.join(ls))
commit()
print("OK hh inst1b")
