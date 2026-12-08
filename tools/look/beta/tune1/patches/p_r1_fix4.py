# -*- coding: utf-8 -*-
# 網の監査 5（閉じ・通す）の軽い指摘 1・2・5
#   1: 退けられた Q が、押す前からの加速を満に戻したままになる → 押す前の PanT を状態の欄に控え（PanPrevT）、退けた時はその値へ戻す（旗 bPanOwnNew をやめる）
#   2: 持ち主へ配る PanCdT の切り上げ（0.25 秒）が踏み直しの土台に入り、明け際に手元が最大 0.25 秒 遅れる → 差が線の内なら手元の控えを残す
#   5: 旗 16 / 32 だけの時に前の HUD の枝・撮るリグの引き金が「状態あり」と読む → 下 4 ビット
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCMovement.h")
s = rep(s, "X(bool, bFlyGraced) X(bool, bPanOwnNew)", "X(bool, bFlyGraced)")
s = rep(s, "X(float, PanOwnYaw) ", "X(float, PanOwnYaw) X(float, PanPrevT) ")
s = sub_line(s, "bool bPanOwnNew = false;", "bool bPanOwnNew = false;      // 状態の欄: 最後の「自分で置く」が加速を始めた（押す前は加速していなかった）= 規則が退けた時に消すのはこの時だけ",
             "float PanPrevT = 0.f;         // 状態の欄: 最後の「自分で置く」の直前の加速の残り = 規則が退けた時にこの値へ戻す（0 = この押しが加速を始めた = 蹴りも消す）")
save("XGearCCMovement.h", s)

s = load("XGearCCMovement.cpp")
s = sub_line(s, "bPanOwnNew = (PanT <= 0.f);", "bPanOwnNew = (PanT <= 0.f);", "PanPrevT = PanT;")
s = sub_line(s, "B.PanT = S.PanT; B.PanCdT = S.PanCdT; B.PanOwnT = S.PanOwnT;", "B.PanCdT = S.PanCdT;", "if (FMath::Abs(B.PanCdT - S.PanCdT) >= 0.3f) { B.PanCdT = S.PanCdT; }   /* 監査 5 軽い 2: 配る値は 0.25 秒刻み = 線の内なら手元の控えを残す */")
save("XGearCCMovement.cpp", s)

s = load("XGearCCSkills.cpp")
s = sub_line(s, "auto Cancel = [&]() { if (bV2) {", "{ if (P->Move->bPanOwnNew) { P->Move->PanT = 0.f; if (P->Move->ExtT > 0.f && FMath::IsNearlyEqual(P->Move->ExtT0, Tune::PanelKickSec, 0.001f)) { P->Move->ExtT = 0.f; } }",
             "{ P->Move->PanT = P->Move->PanPrevT; if (P->Move->PanPrevT <= 0.f && P->Move->ExtT > 0.f && FMath::IsNearlyEqual(P->Move->ExtT0, Tune::PanelKickSec, 0.001f)) { P->Move->ExtT = 0.f; }   /* 監査 5 軽い 1: 押す前の残りへ戻す */")
save("XGearCCSkills.cpp", s)

s = load("XGearCCHUD.cpp")
lines = s.split(NL)
i = 362
assert "StatusBits != 0" in lines[i], lines[i][:120]
lines[i] = lines[i].replace("StatusBits != 0", "(StatusBits & 15) != 0", 1)
s = NL.join(lines)
save("XGearCCHUD.cpp", s)
s = load("XGearCCGameMode.cpp")
lines = s.split(NL)
i = 1029
assert "StatusBits != 0" in lines[i], lines[i][:160]
lines[i] = lines[i].replace("StatusBits != 0", "(StatusBits & 15) != 0", 1)
s = NL.join(lines)
save("XGearCCGameMode.cpp", s)
commit()
