# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 12（直し 11 の枚を刻みの時刻で見本と並べた）:
  妨害の粒: 塊の四角が砂嵐の箱として目立った（見本の粒は控えめ・体力の板はほとんど無い）→ 白 0.50 → 0.22・暗 0.55 → 0.28・体力の板は さらに半分
  危険の縁: 2 回の測りから内挿（0.66 + 0.31 = 定常 137.7・山 196 / 0.75 + 0.44 = 155・238 / 見本 146.2・215）→ 0.70 + 0.37"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "Nz.Tint = (nz == 0) ? FLinearColor(0.85f, 0.92f, 1.f, 0.50f * I * Kb) : FLinearColor(0.f, 0.f, 0.02f, 0.55f * I * Kb);",
        "Nz.Tint = (nz == 0) ? FLinearColor(0.85f, 0.92f, 1.f, 0.22f * I * Kb * (b == 4 ? 0.5f : 1.f)) : FLinearColor(0.f, 0.f, 0.02f, 0.28f * I * Kb * (b == 4 ? 0.5f : 1.f));   /* 🔴 直し 12: 見本の粒は控えめ */")
s = rep(s, "const float A0 = Sk * (0.75f + 0.44f * Pz);", "const float A0 = Sk * (0.70f + 0.37f * Pz);")
save(L, s)
commit()
print("OK g fix12")
