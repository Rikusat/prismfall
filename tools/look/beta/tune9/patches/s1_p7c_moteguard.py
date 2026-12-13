# -*- coding: utf-8 -*-
# tune9 段 1（docs/78 §5z-35）: xgear.CCCoreMote / CCMoteLog の口を「#if !UE_BUILD_SHIPPING」の外へ（コアの粒を外す決めは出荷の版にも要る = 出荷のコンパイルで名前が無くなる）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL = tp.NL
s = tp.load("XGearCCCombatView4.cpp")
lines = s.split(NL)
i0 = next(i for i, l in enumerate(lines) if "Ric 2026-12-13 09:35・docs/78 §5z-35「コアクリスタル内での煌めき演出の削除」" in l)
blk = lines[i0:i0 + 4]
assert blk[1].startswith("static int32 GXGearCCCoreMote") and "CVarXGearCCMoteLog" in blk[3], blk
del lines[i0:i0 + 4]
j = next(i for i in range(i0, len(lines)) if lines[i].strip() == "#endif")
lines[j + 1:j + 1] = blk
tp.save("XGearCCCombatView4.cpp", NL.join(lines))
tp.commit()
print("moved after #endif at", j + 1)
