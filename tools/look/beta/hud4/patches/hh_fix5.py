# -*- coding: utf-8 -*-
"""HUD4h 直し 5: 大きく合わせた（0.25 秒より大きい）直後の標本 16 個（約 2 秒）は、上向きをいつでもすぐ合わせる（追い付く間）。
  測り（build_hh6・net_v2）: 長いフレームの後 0.1 秒以内へ戻るまで 1.47 秒（net_v1 は 0.27 秒）。長いフレームの後もしばらく遅いフレームと古い束が続き、
  新しい標本が 0.04 秒より小さい幅で少しずつ上がる = 直し 4 の「小さい上向きは 10 % ずつ」が追い付く間にも効いた。追い付いた後（17 個目から）は直し 4 のまま = なめらか"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402
H = load("XGearCCGameState.h")
H = rep(H, "\tint32 ClkRingN = 0, ClkRingAt = 0, ClkSnapN = 0;\n", "\tint32 ClkRingN = 0, ClkRingAt = 0, ClkSnapN = 0, ClkFastN = 0;   // ClkFastN = 直し 5: 追い付く間の残りの標本の数\n")
save("XGearCCGameState.h", H)
C = load("XGearCCGameState.cpp")
C = rep(C, "\tif (FMath::Abs(Mx - ClkOwnDelta) > double(FMath::Max(0.02f, GXGearCCClockSnap)) || Mx - ClkOwnDelta > double(FMath::Max(0.f, GXGearCCClockSnapUp)))   // 🔴 直し 4: 上向きは 0.04 秒を越えた時だけすぐ\n"
           "\t{\n",
        "\tconst bool bBig = FMath::Abs(Mx - ClkOwnDelta) > double(FMath::Max(0.02f, GXGearCCClockSnap));\n"
        "\tif (ClkFastN > 0) { --ClkFastN; }\n"
        "\tif (bBig) { ClkFastN = 16; }   // 🔴 直し 5: 大きく合わせた後の約 2 秒 = 追い付く間（上向きはいつでもすぐ）\n"
        "\tif (bBig || Mx - ClkOwnDelta > double(ClkFastN > 0 ? 0.f : FMath::Max(0.f, GXGearCCClockSnapUp)))   // 🔴 直し 4: 追い付いた後の上向きは 0.04 秒を越えた時だけすぐ\n"
        "\t{\n")
C = rep(C, "\t\tif (XGearCCClockLogSec() > 0.f) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-CLOCK] 自前の差しをすぐ合わせた（%d 回目）:", "\t\tif (XGearCCClockLogSec() > 0.f && bBig) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-CLOCK] 自前の差しをすぐ合わせた（%d 回目）:")
save("XGearCCGameState.cpp", C)
commit()
print("OK hh fix5")
