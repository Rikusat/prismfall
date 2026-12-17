# -*- coding: utf-8 -*-
"""HUD4h 直し 2: 自前の標本を「このフレームで世界の時計が進んだ後」の時刻で取る。
  測り（build_hh2・net_f1）: 長いフレームの後の合わせ（+8.105 秒）の約 1 秒後に −0.297 秒の合わせ直し = その間 時計が約 0.3 秒進んでいた。
  原因: エンジンの UWorld::Tick は「通信の受け取り（OnRep）→ 世界の時計を進める」の順（LevelTick.cpp 1545 → 1581）= 標本を取る瞬間の世界の時計は 1 フレーム古い
        = 標本がそのフレームの長さだけ大きく出る（0.3 秒のフレーム = +0.3 秒）。最大を取る作りはその大きい標本を約 1 秒抱える。
  直し: 標本 = 配られた世界の時刻 −（世界の時計 + このフレームで進む分）。進む分 = エンジンと同じ式（実のフレームの秒 × 時間の倍率 → AWorldSettings::FixupDeltaSeconds = 0.4 秒までに切る・止まっている間 0）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402
C = load("XGearCCGameState.cpp")
C = rep(C, "\tClkRing[ClkRingAt] = ReplicatedWorldTimeSecondsDouble - W->GetTimeSeconds();\n",
        "\t// 🔴 直し 2: OnRep は世界の時計を進める前に来る（UWorld::Tick = 受け取り → 時計）= このフレームで進む分を先に足す（エンジンと同じ式）\n"
        "\tdouble Adv = 0.;\n"
        "\tif (AWorldSettings* Ws = W->GetWorldSettings()) { if (!W->IsPaused()) { const float Rd = float(FApp::GetDeltaTime()); Adv = double(Ws->FixupDeltaSeconds(Rd * Ws->GetEffectiveTimeDilation(), Rd)); } }\n"
        "\tClkRing[ClkRingAt] = ReplicatedWorldTimeSecondsDouble - (W->GetTimeSeconds() + Adv);\n")
if '#include "GameFramework/WorldSettings.h"' not in C:
    C = rep(C, '#include "Engine/World.h"\n', '#include "Engine/World.h"\n#include "GameFramework/WorldSettings.h"   // HUD4h 直し 2\n#include "Misc/App.h"\n')
save("XGearCCGameState.cpp", C)
commit()
print("OK hh fix2")
