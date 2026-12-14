# -*- coding: utf-8 -*-
"""HUD4 段 A の差し込み 4: 描きの本体の関数（h4_p4_funcs.cpp.txt）を XGearCCHUDLook.cpp の終わりへ足す（足してあれば止まる）"""
import io
import os
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit  # noqa: E402

C = "XGearCCHUDLook.cpp"
c = load(C)
add = io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "h4_p4_funcs.cpp.txt"), encoding="utf-8").read()
assert "void AXGearCCHUD::DrawH4Top(" not in c, "もう足してある"
for fn in ("DrawH4Top", "DrawH4Store", "DrawH4Allies", "DrawH4Feed", "DrawH4Panel", "H4PostSync"):
    assert add.count("AXGearCCHUD::%s(" % fn) == 1, fn
if not c.endswith("\n"):
    c += "\n"
c += add
save(C, c)
commit()
print("OK p4")
