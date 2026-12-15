# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 9: 直し 8 の帯の板が背景を暗くせず明るくした（見本 = 真ん中 93.7 → 59.8 / UE = 42.9 → 52.7・左寄り 20 → 30）。
  原因 = Slate の絵の色（Tint）は線形の値。#0A0E16 のつもりの (0.039, 0.055, 0.086) は画面で sRGB (56, 66, 82) = 暗い背景より明るい灰紺。
  （すりガラスの材は画面の色の空間で重ねる = 同じ数で暗くなる = 混ぜて使っていた）
  → 線形の値 (0.003, 0.0045, 0.008)・不透明度 0.60（見本の真ん中の暗くなり方 36 % = 線形で約 6 割）/ 板の線も線形で灰（0.30 = 画面で約 150）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "Pd.Tint = FLinearColor(0.039f, 0.055f, 0.086f, 0.42f * Pk);",
        "Pd.Tint = FLinearColor(0.003f, 0.0045f, 0.008f, 0.60f * Pk);   /* 🔴 直し 9: 線形の #0A0E16（Slate の色は線形 = 0.039 は画面で 56 の灰紺だった）*/")
s = rep(s, "FLinearColor(0.72f, 0.75f, 0.80f, 0.70f * Pk), 110.f, 110.f, false, false);", "FLinearColor(0.30f, 0.32f, 0.36f, 0.85f * Pk), 110.f, 110.f, false, false);   /* 🔴 直し 9: 線形の灰（画面で約 150）*/")
save(L, s)
commit()
print("OK g fix9")
