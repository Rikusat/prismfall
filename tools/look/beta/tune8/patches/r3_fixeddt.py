# -*- coding: utf-8 -*-
# tune8 3 回目: 監査の続きの軽い指摘 1 = 固定でない刻みの道（開発の口 xgear.CCSimHz 0）では刻みの番号が進まず、跳ね返りの門の「今の刻みと同じか」がずっと真になる
#   → 試作は固定の刻みの時だけ掛ける（ProtoEnter の条件に FixedDt > 0 を足す = 試作の関数の中だけ）。既定は固定の刻み = 変わらない。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

s = tp.load("XGearCCMovement.cpp")
a = "DashT <= 0.f && NetMode == ECCNetMode::Local && !bBotIn && !bScript;"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "DashT <= 0.f && NetMode == ECCNetMode::Local && !bBotIn && !bScript && FixedDt > 0.f;   // 🔴 tune8 3 回目: 固定の刻みの時だけ（刻みの番号で跳ね返りの門を見るため = 監査 軽い 1）")
tp.save("XGearCCMovement.cpp", s)
tp.commit()
print("r3 ok")
