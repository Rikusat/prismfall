# -*- coding: utf-8 -*-
import io, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
D = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/"
def rd(n):
    raw = io.open(D + n, encoding="utf-8", newline="").read(); nl = "\r\n" if "\r\n" in raw else "\n"
    return raw.replace("\r\n", "\n"), nl
def wr(n, t, nl): io.open(D + n, "w", encoding="utf-8", newline="").write(t.replace("\n", nl))
def sub(t, a, b):
    assert t.count(a) == 1, (t.count(a), a[:80]); return t.replace(a, b)
t, nl = rd("XGearCCTestWall.h")
t = sub(t, "	bool PushOffSolid();\n	int32 BreakTest();   // xgear.CCWallBreakTest（節のビット・既定 0）= 固まって 0.5 秒後にその節を割る（bot の頭が割れた所を通るかを、本当の試合で測る）   // xgear.CCWallPushOff 1",
        "	int32 BreakTest();   // xgear.CCWallBreakTest（節のビット・既定 0）= 固まって 0.5 秒後にその節を割る（bot の頭が割れた所を通るかを、本当の試合で測る）\n	bool PushOffSolid();   // xgear.CCWallPushOff 1")
wr("XGearCCTestWall.h", t, nl)
t, nl = rd("XGearCCTestWall.cpp")
t = sub(t, "bool XGearCCTestWall::PushOffSolid() { return false; }\n", "bool XGearCCTestWall::PushOffSolid() { return false; }\nint32 XGearCCTestWall::BreakTest() { return 0; }\n")
t = sub(t, "bool XGearCCTestWall::PushOffSolid() { return GXGearCCWallPushOff != 0; }\n",
        "bool XGearCCTestWall::PushOffSolid() { return GXGearCCWallPushOff != 0; }\n"
        "static int32 GXGearCCWallBreakTest = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCWallBreakTest(TEXT(\"xgear.CCWallBreakTest\"), GXGearCCWallBreakTest,\n"
        "	TEXT(\"CC RI1 段 1d の計器: 節のビット（例 4 = 真ん中・3 = 左の 2 枚）= 進む壁が固まって 0.5 秒後に、その節を弾で割れたのと同じ道で割る。既定 0 = 何もしない\"), ECVF_Cheat);\n"
        "int32 XGearCCTestWall::BreakTest() { return GXGearCCWallBreakTest & 31; }\n")
wr("XGearCCTestWall.cpp", t, nl)
print("ok")
