# -*- coding: utf-8 -*-
"""LOAD1 計器 1: フレームの時間の計器（XGearCCFrameRec.cpp / .h = 新しいファイル・製品の版でも動く・-XGearFrameRec=<ファイル> の時だけ）の印を 3 つ置く。
  gs_beginplay_<client|server|alone>  GameState の BeginPlay（世界が始まった）
  hud_first_<…>                       CC の HUD の最初の描き（= 試合の画が出た）
  can_move_<…>                        自機が居て・倒れていなくて・止められていない最初のフレーム（= 自機を動かせる）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402
C = load("XGearCCGameState.cpp")
C = rep(C, '#include "XGearCCGameState.h"\n', '#include "XGearCCGameState.h"\n#include "XGearCCFrameRec.h"   // LOAD1（計器）\n')
C = rep(C, "\tSuper::BeginPlay();\n\tUWorld* W = GetWorld();\n\tif (!W) { return; }\n",
        "\tSuper::BeginPlay();\n\tUWorld* W = GetWorld();\n\tif (!W) { return; }\n"
        "\tif (XGearCCFrameRec::On()) { XGearCCFrameRec::Mark(W->GetNetMode() == NM_Client ? TEXT(\"gs_beginplay_client\") : (W->GetNetMode() == NM_Standalone ? TEXT(\"gs_beginplay_alone\") : TEXT(\"gs_beginplay_server\")), false); }   // 🔴 LOAD1（計器）\n")
save("XGearCCGameState.cpp", C)
U = load("XGearCCHUD.cpp")
U = rep(U, '#include "XGearCCGameState.h"   // 🔴 段 3: 試合の状態（配られた物）\n', '#include "XGearCCGameState.h"   // 🔴 段 3: 試合の状態（配られた物）\n#include "XGearCCFrameRec.h"    // LOAD1（計器）\n')
U = rep(U, "\tAXGearCCPawn* Me = Cast<AXGearCCPawn>(GetOwningPawn());\n",
        "\tAXGearCCPawn* Me = Cast<AXGearCCPawn>(GetOwningPawn());\n"
        "\tif (XGearCCFrameRec::On())\n"
        "\t{\n"
        "\t\t// 🔴 LOAD1（計器）: HUD の最初の描き・自機を動かせる最初のフレーム\n"
        "\t\tconst bool bCl = GetNetMode() == NM_Client;\n"
        "\t\tXGearCCFrameRec::Mark(bCl ? TEXT(\"hud_first_client\") : TEXT(\"hud_first_local\"));\n"
        "\t\tif (Me && !Me->bDead && Me->Move && !Me->Move->bFrozen) { XGearCCFrameRec::Mark(bCl ? TEXT(\"can_move_client\") : TEXT(\"can_move_local\")); }\n"
        "\t}\n", cnt=1)
save("XGearCCHUD.cpp", U)
commit()
print("OK l1 inst1")
