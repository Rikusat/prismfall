# -*- coding: utf-8 -*-
# tune8 3 回目: 証人のリグ = 台本を載せた機体が「敵の拠点の区画の円へ押し戻された刻み」の数を、増えた時に 1 行で出す（[CC-SCRIPT-ZONE]・出荷の版に無い・読むだけ）。
#   サーバーだけ・bot なしの台本のランは 10 秒ごとの記録（bot の役が出す）が無い = 区画の所を踏んだ証人が取れなかった。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL
s = tp.load("XGearCCGameMode.cpp")
a = T + "if (XGearCCSimStat::ScriptMode() != LastScript)" + NL + T + "{"
assert s.count(a) == 1, s.count(a)
b = ("#if !UE_BUILD_SHIPPING" + NL
     + T + "if (XGearCCSimStat::ScriptMode() != 0)" + NL
     + T + "{" + NL
     + T * 2 + "// 🔴 tune8 3 回目の証人: 台本の機体が区画の円へ押し戻された数（1 秒に 1 行まで・増えた時だけ）" + NL
     + T * 2 + "static int32 ZoneSeen = 0; static double ZoneLogAt = -10.0;" + NL
     + T * 2 + "const AXGearCCPawn* Sz = (Dummies.Num() > 0 && Dummies[0]) ? Dummies[0].Get() : PlayerPawn();" + NL
     + T * 2 + "if (Sz && Sz->Move && Sz->Move->ZoneHits != ZoneSeen && GetWorld()->GetTimeSeconds() - ZoneLogAt >= 1.0)" + NL
     + T * 2 + "{" + NL
     + T * 3 + "ZoneSeen = Sz->Move->ZoneHits; ZoneLogAt = GetWorld()->GetTimeSeconds();" + NL
     + T * 3 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-SCRIPT-ZONE] %s ｜ 刻み %lld ｜ 敵の拠点の区画の円へ押し戻された刻み 累計 %d\"), *Sz->GetName(), Sz->Move->SimSteps, ZoneSeen);" + NL
     + T * 2 + "}" + NL
     + T + "}" + NL
     + "#endif" + NL
     + a)
s = s.replace(a, b)
tp.save("XGearCCGameMode.cpp", s)
tp.commit()
print("r6 ok")
