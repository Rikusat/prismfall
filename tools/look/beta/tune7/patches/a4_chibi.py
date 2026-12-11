# -*- coding: utf-8 -*-
# tune7 段 A-5 の追記（Ric 2026-12-11 18:55・デフォルメの機体の画が届いた）: 枠の線を絵のひし形の縁に合わせる（内側へ食い込ませない）。
#   受けの在る所（味方の列・自分のパネル）= 画の頂点を受けの線の内側の縁まで（線の芯の半径 − 線の太さの半分）。
#   枠を描く所（キルログ・名札）= 線の内側の縁 = 画の縁（線の芯の半径 = 画の半径 + 線の太さの半分）。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

s = tp.load("XGearCCHUDLook.cpp")
s = tp.rep(s, "if (ChbT) { H3ChibiAt(ChbT, X0 + Es * 0.5f, Cy, Es * 0.60f, Col.A); GlyphDiamond(X0 + Es * 0.5f, Cy, Es * 0.68f, Col, FMath::Max(1.5f, H * 0.0018f)); ++GH3ChibiN[3]; }",
           "if (ChbT) { const float ThT = FMath::Max(1.5f, H * 0.0018f); H3ChibiAt(ChbT, X0 + Es * 0.5f, Cy, Es * 0.66f, Col.A); GlyphDiamond(X0 + Es * 0.5f, Cy, Es * 0.66f + ThT * 0.5f, Col, ThT); ++GH3ChibiN[3]; }   // 枠の線の内側の縁 = 画の縁")
s = tp.rep(s, "if (ChbA) { H3ChibiAt(ChbA, Mx, My, Mr - 2.f * Sa, A->bDead ? 0.50f : 1.f, A->bDead ? 0.60f : 1.f); ++GH3ChibiN[0]; }",
           "if (ChbA) { H3ChibiAt(ChbA, Mx, My, Mr - 1.2f * Sa, A->bDead ? 0.50f : 1.f, A->bDead ? 0.60f : 1.f); ++GH3ChibiN[0]; }   // 受けの線の内側の縁まで（線は絵の縁の上）")
s = tp.rep(s, "if (ChbK) { const FLinearColor Ck = XGearCCCfg::TeamColor(Tm, Mine); H3ChibiAt(ChbK, Xc, Cy, 11.f * U, Al1); GlyphDiamond(Xc, Cy, 12.5f * U, FLinearColor(Ck.R, Ck.G, Ck.B, Al1), FMath::Max(1.5f, 1.6f * U)); ++GH3ChibiN[2]; return; }",
           "if (ChbK) { const FLinearColor Ck = XGearCCCfg::TeamColor(Tm, Mine); const float ThK = FMath::Max(1.5f, 1.6f * U); H3ChibiAt(ChbK, Xc, Cy, 12.f * U, Al1); GlyphDiamond(Xc, Cy, 12.f * U + ThK * 0.5f, FLinearColor(Ck.R, Ck.G, Ck.B, Al1), ThK); ++GH3ChibiN[2]; return; }   // 枠の線の内側の縁 = 画の縁")
s = tp.rep(s, "if (ChbS) { H3ChibiAt(ChbS, Mx, My, Mr - 2.5f * Sp, bDead ? 0.50f : 1.f, bDead ? 0.60f : 1.f); ++GH3ChibiN[1]; }",
           "if (ChbS) { H3ChibiAt(ChbS, Mx, My, Mr - 1.5f * Sp, bDead ? 0.50f : 1.f, bDead ? 0.60f : 1.f); ++GH3ChibiN[1]; }")
tp.save("XGearCCHUDLook.cpp", s)
tp.commit()
print("a4 ok")
