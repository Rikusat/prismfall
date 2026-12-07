# -*- coding: utf-8 -*-
# 台本 32 の直し: 置き場を東の道（125, 0 と 146, 0 = 台本 30 で開けていると分かっている道）へ・計器を足す（見えている敵の数・分身の的・本体の射撃の状態）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.cpp")
s = rep(s, "			J->PlaceAt(FVector2D(95.f, 0.f), 0.f); E1->PlaceAt(FVector2D(116.f, 0.f), 180.f);" + NL, "			J->PlaceAt(FVector2D(125.f, 0.f), 0.f); E1->PlaceAt(FVector2D(146.f, 0.f), 180.f);" + NL)
s = rep(s, "			J->PlaceAt(FVector2D(95.f, 0.f), 0.f); J->SetDrive(0.f, 0.f, true);" + NL + "			J->Sk.Ult = 100.f; PressF = T + 0.3f;", "			J->PlaceAt(FVector2D(125.f, 0.f), 0.f); J->SetDrive(0.f, 0.f, true);" + NL + "			J->Sk.Ult = 100.f; PressF = T + 0.3f;")
s = rep(s, "台本 32: 置いた（ジャマー %s 盤面 95, 0・", "台本 32: 置いた（ジャマー %s 盤面 125, 0・")
s = rep(s, "本体が止まった後 %.1f m/s（−1 = 分身がもう居ない）%s\"), T, dA, Hp0 - E1->HP, VDecoyRun, VDecoyStop, Ok(b));",
        "本体が止まった後 %.1f m/s（−1 = 分身がもう居ない）%s ｜ 計器: 自チームに見えている敵 %d・分身が的を持った %d 回\"), T, dA, Hp0 - E1->HP, VDecoyRun, VDecoyStop, Ok(b), TeamSt[FMath::Clamp(J->Team, 0, 1)].IsValid() ? TeamSt[FMath::Clamp(J->Team, 0, 1)]->Spotted.Num() : -1, TuneCloneTargets);")
s = rep(s, "本体が撃った %d（1 = 撃てる）・透明 %d %s\"), T, (J->LastFireT > LastFire0) ? 1 : 0, int32(J->AltBits & 1), Ok(J->LastFireT > LastFire0 && (J->AltBits & 1) == 0));",
        "本体が撃った %d（1 = 撃てる）・透明 %d %s ｜ 計器: 射撃の入力 %d・麻痺 %d・動けない %d・撃つ間隔の溜まり %.2f・拠点の中 %d\"), T, (J->LastFireT > LastFire0) ? 1 : 0, int32(J->AltBits & 1), Ok(J->LastFireT > LastFire0 && (J->AltBits & 1) == 0), J->Move->bFire ? 1 : 0, J->Move->bStun ? 1 : 0, J->Move->bFrozen ? 1 : 0, J->FireCredit, J->InOwnBaseZone() ? 1 : 0);")
save("XGearCCRules.cpp", s)
commit()
