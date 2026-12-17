# -*- coding: utf-8 -*-
"""HUD4g 直し 4: 外の輪の 12 時を閉じる重ねは画面の画素（解像度で掛けない）・既定 1.5。
  測り（build_hg3・時間を止めた同じ瞬間・外の輪の縦の和を隣の列と比べる）:
    1080p 残り 0.74: 重ね 0 = 切れ目 0.16 / 1 = 0.85〜1.05 / 1.5 = 0.99〜1.06 / 2 = 1.00〜1.28（明るい点）
    1440p 残り 0.74: 画面 1 px = 0.85〜1.06 / 1.5 px = 1.00〜1.10 / 2 px = 0.99〜1.27
  = 線の端のぼかしは解像度に依らず約 1 画素 → 画面で 1.5 画素がどちらでも揃う（広がる途中の 0.25 秒は薄い線の重なりで 1.22〜1.26 の点 = 動いている間）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = load("XGearCCHUDLook.cpp")
L = rep(L, "static float GXGearCCResp4OuterOv = 1.f;   // 🔴 HUD4g 直し 3\n",
        "static float GXGearCCResp4OuterOv = 1.5f;   // 🔴 HUD4g 直し 3・4（画面の画素・1080p と 1440p で 1.5 が揃う）\n")
L = rep(L, "（1080p の画素・既定 1・0 = 前の切れ目）。下げ 0（xgear.CCResp4RingDY 0）の時は使わない",
        "（画面の画素 = 解像度で掛けない・既定 1.5・0 = 前の切れ目）。下げ 0（xgear.CCResp4RingDY 0）の時は使わない")
L = rep(L, "(FMath::Abs(DyK) < 0.01f) ? 0.f : FMath::Max(0.f, GXGearCCResp4OuterOv) * K);   // 🔴 HUD4g 直し 3: 12 時の切れ目を閉じる",
        "(FMath::Abs(DyK) < 0.01f) ? 0.f : FMath::Max(0.f, GXGearCCResp4OuterOv));   // 🔴 HUD4g 直し 3・4: 12 時の切れ目を閉じる（画面の画素）")
save("XGearCCHUDLook.cpp", L)
commit()
print("OK hg fix4")
