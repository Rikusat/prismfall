# -*- coding: utf-8 -*-
# tune8 段 A-2 の続き: 復帰待ちの輪の中に、近い敵の印が残った（ラン match_a_blue1 の m_045 = 数字「4」の右に敵の印と体力の棒）。
#   原因 = tune7 の判定は「機体の頭上の点」の写った位置で見ていた。近い機体の印は、その後で「機体を囲む枠の上の辺のすぐ上」へ置き直される（頭上の点は輪の外・印は輪の中）。
#   直し = 置き直した後の印の位置でも同じ判定をする（輪の半径 + 印の半分）。枠の四隅の線は機体に付く物 = そのまま。
#   + 撮るリグの命令 killme（自機を相手の機体が倒した事にする = 復帰の輪の印を決まった場面で撮る。出荷の版に無い）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL
s = tp.load("XGearCCHUD.cpp")
a = T * 5 + "const FLinearColor Tc = XGearCCCfg::TeamColor(Ot->Team, Me->Team) * (bDecoyAlly ? 0.45f : 1.f);" + NL + T * 5 + "const float R = bV2 ? H * FMath::Clamp(0.017f * 40.f / FMath::Max(DistM, 20.f), 0.008f, 0.017f)"
assert s.count(a) == 1, s.count(a)
b = (T * 5 + "if (Me->bDead && XGearCCCfg::Hud3Live() && XGearCCCfg::Hud3RingClear() != 0)" + NL
     + T * 5 + "{" + NL
     + T * 6 + "// 🔴 tune8: 印を置き直した後の位置でも見る（近い機体 = 頭上の点は輪の外でも、枠の上へ置き直した印が輪の中に入る = tune7 の判定をすり抜けた）" + NL
     + T * 6 + "const float Ur2 = H / 900.f, Dx2 = float(Sp.X) - W * 0.5f, Dy2 = float(Sp.Y) - 447.f * Ur2, Rr2 = 128.f * Ur2 + H * 0.060f;" + NL
     + T * 6 + "if (Dx2 * Dx2 + Dy2 * Dy2 < Rr2 * Rr2) { continue; }" + NL
     + T * 5 + "}" + NL
     + a)
s = s.replace(a, b)
tp.save("XGearCCHUD.cpp", s)

s = tp.load("XGearCCGameMode.cpp")
a = T + "else if (What == TEXT(\"killfoe\")) { if (Rules && Foe && !Foe->bDead) { Rules->ApplyDamage(Foe, 99999.f, Me, TEXT(\"リグ\")); } }"
assert s.count(a) == 1, s.count(a)
b = a + NL + "#if !UE_BUILD_SHIPPING" + NL + T + "else if (What == TEXT(\"killme\")) { if (Rules && Foe && Me && !Me->bDead) { Rules->ApplyDamage(Me, 99999.f, Foe, TEXT(\"リグ\")); } }   // tune8: 自機を相手の機体が倒した事にする（復帰の輪の印を決まった場面で撮る）" + NL + "#endif"
s = s.replace(a, b)
tp.save("XGearCCGameMode.cpp", s)
tp.commit()
print("a4 ok")
