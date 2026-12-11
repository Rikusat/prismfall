# -*- coding: utf-8 -*-
# tune7 段 B の直し 1（1 回目の実キーのラン proto_b1）: Space を押したまま壁へ押し付けると、1 秒ごとに小さく跳ね返り続けた（2〜3 m/s・前後 0.4 m の往復）
#   = 跳ね返る当たりの速さの下限を 1.5 → 4.0 m/s に（止まった所から押した速さでは跳ね返らない = 前の壁の応答で沿って滑る）。口 xgear.CCProtoBounceMin
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCMovement.h")
s = tp.rep(s, "float BounceMinMps = 1.5f; // これより遅い当たりは跳ね返らない（前の壁の応答）", "float BounceMinMps = 4.f;   // これより遅い当たりは跳ね返らない（前の壁の応答 = 沿って滑る。1.5 では押し付けたまま小さく跳ね続けた）")
tp.save("XGearCCMovement.h", s)
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, "static int32 GXGearCCProtoAssist = -1, GXGearCCProtoBoostFx = 1, GXGearCCProtoLog = 1;",
           "static int32 GXGearCCProtoAssist = -1, GXGearCCProtoBoostFx = 1, GXGearCCProtoLog = 1;" + tp.NL
           + "static float GXGearCCProtoBounceMin = -1.f;" + tp.NL
           + 'static FAutoConsoleVariableRef CVarXGearCCProtoBounceMin(TEXT("xgear.CCProtoBounceMin"), GXGearCCProtoBounceMin, TEXT("CC 試作: 跳ね返る当たりの速さの下限 m/s（面へ向かう速さ・これより遅い = 前の壁の応答・−1 = 4.0）"));')
s = tp.rep(s, T + T + "C.bBoostFx = GXGearCCProtoBoostFx != 0;", T + T + "C.bBoostFx = GXGearCCProtoBoostFx != 0;" + tp.NL + T + T + "C.BounceMinMps = Pick(GXGearCCProtoBounceMin, 4.f);")
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("b2 ok")
