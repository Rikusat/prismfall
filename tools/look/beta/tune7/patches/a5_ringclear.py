# -*- coding: utf-8 -*-
# tune7 段 A-8（目隠しの批評・2 人とも「復帰の円の中で、数字に敵の印が重なる」）: 復帰待ちの間、輪の中に写る機体の頭上の印・名札・体力の棒を描かない。
#   口 xgear.CCHud3RingClear（既定 1・0 = 前 = 描く）。倒れている間だけ・輪の円（半径 128 U + 余白）の中だけ。世界の中の機体そのものは隠さない（見えは変えない）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCCfg.cpp")
s = tp.ins_after(s, 'static FAutoConsoleVariableRef CVarXGearCCHud3Killer(', [
    'static int32 GXGearCCHud3RingClear = 1;',
    'static FAutoConsoleVariableRef CVarXGearCCHud3RingClear(TEXT("xgear.CCHud3RingClear"), GXGearCCHud3RingClear, TEXT("CC tune7（批評 = 復帰の円の中で数字に敵の印が重なる）: 1 = 既定 = 復帰待ちの間、輪の中に写る機体の頭上の印・名札・体力の棒を描かない / 0 = 前 = 描く"));',
])
s = tp.rep(s, 'int32 Hud3Killer() { return GXGearCCHud3Killer; }', 'int32 Hud3Killer() { return GXGearCCHud3Killer; }' + tp.NL + 'int32 Hud3RingClear() { return GXGearCCHud3RingClear; }')
tp.save("XGearCCCfg.cpp", s)
s = tp.load("XGearCCCfg.h")
s = tp.ins_after(s, 'int32 Hud3Killer();', ['int32 Hud3RingClear();              // xgear.CCHud3RingClear（1 = 復帰待ちの間、輪の中に写る機体の印・名札・棒を描かない）'])
tp.save("XGearCCCfg.h", s)
s = tp.load("XGearCCHUD.cpp")
a = (T * 5 + "const float DistM = float(FVector::Dist(CamP, Top)) / 100.f;" + tp.NL + T * 5 + "if (DistM > 260.f) { continue; }")
b = (a + tp.NL
     + T * 5 + "if (Me->bDead && XGearCCCfg::Hud3Live() && XGearCCCfg::Hud3RingClear() != 0)" + tp.NL
     + T * 5 + "{" + tp.NL
     + T * 6 + "// 🔴 tune7（批評）: 復帰待ちの輪（中心 = 画面の真ん中・高さ 447 / 900・半径 128 U）の中に写る機体の印・名札・棒は描かない = 残り秒の数字に重ならない" + tp.NL
     + T * 6 + "const FVector SpR = Project(Top);" + tp.NL
     + T * 6 + "const float Ur = H / 900.f, Dxr = float(SpR.X) - W * 0.5f, Dyr = float(SpR.Y) - 447.f * Ur, Rr = 128.f * Ur + H * 0.075f;" + tp.NL
     + T * 6 + "if (SpR.Z > 0.f && Dxr * Dxr + Dyr * Dyr < Rr * Rr) { continue; }" + tp.NL
     + T * 5 + "}")
s = tp.rep(s, a, b)
tp.save("XGearCCHUD.cpp", s)
tp.commit()
print("a5 ok")
