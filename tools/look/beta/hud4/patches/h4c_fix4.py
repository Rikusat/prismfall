# -*- coding: utf-8 -*-
"""HUD4c の直し 4（build_c3 の枚を測ってから）: 題字 VICTORY の字間が描かれていなかった。
  字間の口（GTrack・1 字ずつ置く bTrackChar）は字の種類 0・1 だけに掛ける作り = 題字（字の種類 4・GFaceForce 4 = VICTORY だけ）は素通り
  （build_c3 = 置きは 18 px 左へ動いたが幅は 623 のまま = 字ごとの位置が全部同じだけ動いた）→ 測り（MeasurePx・LookTextW）と描き（ウィジェット）の 4 か所で字の種類 4 も入れる"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "T.Track = (T.Face < 2) ? GTrack : 0.f;   // 🔴 HUD4: 字間", "T.Track = (T.Face < 2 || T.Face == 4) ? GTrack : 0.f;   // 🔴 HUD4: 字間（🔴 HUD4c 直し 4: 題字 = 字の種類 4 も）")
s = rep(s, "return UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx), Fc, Fc < 2 ? GTrack : 0.f, GTrackChar).X; }",
        "return UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx), Fc, (Fc < 2 || Fc == 4) ? GTrack : 0.f, GTrackChar).X; }")
save(L, s)
W = "XGearCCHudWidget.cpp"
w = load(W)
w = rep(w, "if ((bPerChar || XGearCCCfg::HudTrackAll() != 0) && Face < 2 && FMath::Abs(Track) > 0.001f && S.Len() > 1",
        "if ((bPerChar || XGearCCCfg::HudTrackAll() != 0) && (Face < 2 || Face == 4) && FMath::Abs(Track) > 0.001f && S.Len() > 1")
w = rep(w, "Fi.LetterSpacing = (T.Face < 2) ? int32(T.Track * 1000.f) : 0;", "Fi.LetterSpacing = (T.Face < 2 || T.Face == 4) ? int32(T.Track * 1000.f) : 0;")
w = rep(w, "const bool bPerChar = (T.bTrackChar || XGearCCCfg::HudTrackAll() != 0) && T.Face < 2 && FMath::Abs(T.Track) > 0.001f && T.S.Len() > 1;",
        "const bool bPerChar = (T.bTrackChar || XGearCCCfg::HudTrackAll() != 0) && (T.Face < 2 || T.Face == 4) && FMath::Abs(T.Track) > 0.001f && T.S.Len() > 1;   // 🔴 HUD4c 直し 4: 題字（4）も")
save(W, w)
commit()
print("OK h4c fix4")
