# -*- coding: utf-8 -*-
"""HUD4b 段 F の直し 6（批評役 3 回目 = critic/F_round3.md の残り 2 つ）:
  ① 青い印の中のひし形が少し暗く青寄り（見本 = 明るい水色）→ 見本から測った色 sRGB (178, 249, 246) = 線形 (0.445, 0.947, 0.922)。
     測り = 見本 hud4_store_icons_v5_mock_20261214 を 1672 × 941 にした中の 3 × 3 の平均（今 = (150, 206, 239)）。赤と中立は前のまま（白）。
  ② 明るい昼の空の上で、買えない品の値段（灰）が読みにくい（0.75 倍で小さくなった分）→
     灰を明るく（0.62, 0.66, 0.74 → 0.80, 0.84, 0.90）+ 字の下限より小さい字（bSmall = ストアの 0.75 倍の字）の縁取りを 1 → 2 画素（口 xgear.CCHud4SmallEdge・既定 1 / 0 = 前の 1 画素）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "Lw2 = Lift(Lc, bBlueM ? 0.25f : 0.85f);",
        "Lw2 = bBlueM ? FLinearColor(0.445f, 0.947f, 0.922f, 1.f) : Lift(Lc, 0.85f);   /* 🔴 直し 6: 青の中 = 見本から測った水色 sRGB (178, 249, 246) */")
s = rep(s, "FString::Printf(TEXT(\"[%d] %s\"), k + 1, *H4Num(Price[k])), (bCan && !bBought) ? FLinearColor::White : FLinearColor(0.62f, 0.66f, 0.74f, 1.f), 17.f",
        "FString::Printf(TEXT(\"[%d] %s\"), k + 1, *H4Num(Price[k])), (bCan && !bBought) ? FLinearColor::White : FLinearColor(0.80f, 0.84f, 0.90f, 1.f), 17.f")
save(L, s)

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static float GXGearCCHud4StoreInfoK = 1.f;\n",
        "static float GXGearCCHud4StoreInfoK = 1.f;\n"
        "static int32 GXGearCCHud4SmallEdge = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4SmallEdge(TEXT(\"xgear.CCHud4SmallEdge\"), GXGearCCHud4SmallEdge, TEXT(\"CC HUD4b 段 F 直し 6: 字の下限より小さい字（ストアの 0.75 倍の字）の縁取りを 2 画素に（1 = 既定 = 明るい空の上でも読める / 0 = 前の 1 画素）\"));\n")
c = rep(c, "float Hud4StoreInfoK() { return FMath::Clamp(GXGearCCHud4StoreInfoK, 0.4f, 1.5f); }\n",
        "float Hud4StoreInfoK() { return FMath::Clamp(GXGearCCHud4StoreInfoK, 0.4f, 1.5f); }\n"
        "int32 Hud4SmallEdge() { return GXGearCCHud4SmallEdge; }\n")
save(C, c)
Hh = "XGearCCCfg.h"
h = load(Hh)
h = rep(h, "\tfloat Hud4StoreInfoK();",
        "\tint32 Hud4SmallEdge();              // 🔴 HUD4b 段 F 直し 6: xgear.CCHud4SmallEdge（小さい字の縁取り 2 画素・既定 1）\n\tfloat Hud4StoreInfoK();")
save(Hh, h)

W = "XGearCCHudWidget.cpp"
w = load(W)
w = rep(w, "FSlateFontInfo Fi = FontOf(PxL, (T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1), T.Face);",
        "FSlateFontInfo Fi = FontOf(PxL, (T.bSmall && XGearCCCfg::Hud4SmallEdge() != 0) ? 2 : ((T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1)), T.Face);   // 🔴 HUD4b 段 F 直し 6: 小さい字 = 縁取り 2 画素")
save(W, w)
commit()
print("OK f fix6")
