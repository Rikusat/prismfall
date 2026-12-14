# -*- coding: utf-8 -*-
"""HUD4b 段 F2: [CC-LOOK] の字の最小の行に「小さい字（ストアの 0.75 倍の字）」の数を足す（h4b_f_stage.py で数えるようにした NSmall を書く）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "名札（p228 = 下限の外・数えない）%d 個・最小 1080p 換算 %.1f px\"",
        "名札（p228 = 下限の外・数えない）%d 個・最小 1080p 換算 %.1f px ｜ うち小さい字（HUD4b F2 = ストアの字・下限 × xgear.CCHud4StoreK）%d 個\"")
s = rep(s, "NName > 0 ? MinName * 1080.f / FMath::Max(1.f, Hh) : 0.f);", "NName > 0 ? MinName * 1080.f / FMath::Max(1.f, Hh) : 0.f, NSmall);")
save(L, s)
commit()
print("OK look log")
