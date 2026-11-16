# -*- coding: utf-8 -*-
# C-4H p16: 縁の落下止めで機首を寄せる速さ = max(xgear.CCEdgeAlign, 2 × グリップ)（組 1 以降）。
#   実走（組 2・外縁 30/45/60°の保った割合）: 寄せる速さ 4 = 61/42/24% ・10 = 70/51/33% ・20 = 76/58/37%（組 0 = 77/59/40%）。
#   グリップが大きいと、縁に沿って滑る速度（機首に対して横向き）が先に消える = 機首を先に縁へ向ける
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, '''					AlignYaw = Diff * (1.f - FMath::Exp(-GXGearCCEdgeAlign * Dt));''', '''					const float AlignRate = bLegacy ? GXGearCCEdgeAlign : FMath::Max(GXGearCCEdgeAlign, 2.f * Grip());   // 🔴 C-4H
					AlignYaw = Diff * (1.f - FMath::Exp(-AlignRate * Dt));''')
wr(P, s, crlf)
print("ok")
