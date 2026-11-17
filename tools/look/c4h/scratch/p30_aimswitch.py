# -*- coding: utf-8 -*-
# C-4H 段 2 p30: 「固定が残らない」のエイムの組の切り替えは、今と違う組へ切り替える（組 1 のランで 1 → 1 = 何も起きず 🔴 だった）
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, "else if (AimSub == 3 && AimT >= 1.6f) { AimSub = 4; AimOn[1] = P->IsFreeLookLocked(); GXGearCCAim = 1; }",
        "else if (AimSub == 3 && AimT >= 1.6f) { AimSub = 4; AimOn[1] = P->IsFreeLookLocked(); GXGearCCAim = (AimIdx() == 1) ? 2 : 1; }   // 今と違う組へ", name="a")
wr(P, s, crlf)
print("ok")
