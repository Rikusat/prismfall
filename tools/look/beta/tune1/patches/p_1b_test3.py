# -*- coding: utf-8 -*-
# 台本 30 の直し 2: 1 枚目の置き場を東の道（125, 0・東向き）へ（0, −150 の北 1.7 m に遮蔽が在り、サポートが進めなかった = 台本の置き場の誤り）
#   ⑥ = パネル 132, 0・出発 108, 0（踏んだ後の助走を長く = 40.8 m/s まで上げてから縁に当てる）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.cpp")
s = rep(s, "		const FVector2D P0(0.f, -150.f);" + NL, "		const FVector2D P0(125.f, 0.f);" + NL)
s = rep(s, "			S->PlaceAt(P0, 90.f); S->SetDrive(0.f, 0.f, true);" + NL, "			S->PlaceAt(P0, 0.f); S->SetDrive(0.f, 0.f, true);" + NL)
s = rep(s, "台本 30: 置いた（サポート %s 盤面 0, −150・", "台本 30: 置いた（サポート %s 盤面 125, 0 東向き・")
s = rep(s, "1 枚目（0, −150）が在る %d", "1 枚目（125, 0）が在る %d")
s = rep(s, "				Aq->PlaceAt(FVector2D(165.f, 0.f), 0.f);" + NL, "				Aq->PlaceAt(FVector2D(132.f, 0.f), 0.f);" + NL)
s = rep(s, "				Aq->PlaceAt(FVector2D(120.f, 0.f), 0.f); Aq->Sk.PanelUntil = 0.f;" + NL + "			}" + NL, "				Aq->PlaceAt(FVector2D(108.f, 0.f), 0.f); Aq->Sk.PanelUntil = 0.f;" + NL + "			}" + NL)
s = rep(s, "台本 30 ⑥ の用意: 盤面 165, 0 にパネル %d（チーム %d 枚）→ 役 %d の機体が 120, 0 から東へブースト\"), T, PanAt(FVector2D(165.f, 0.f)) ? 1 : 0,",
        "台本 30 ⑥ の用意: 盤面 132, 0 にパネル %d（チーム %d 枚）→ 役 %d の機体が 108, 0 から東へブースト\"), T, PanAt(FVector2D(132.f, 0.f)) ? 1 : 0,")
s = rep(s, "			Aq->PlaceAt(FVector2D(120.f, 0.f), 0.f); Aq->Sk.PanelUntil = 0.f;" + NL + "			VMax = 0.f;", "			Aq->PlaceAt(FVector2D(108.f, 0.f), 0.f); Aq->Sk.PanelUntil = 0.f;" + NL + "			VMax = 0.f;")
save("XGearCCRules.cpp", s)
commit()
