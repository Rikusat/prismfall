# -*- coding: utf-8 -*-
# docs/78 §5z-29 段 1 の実験（録ったら戻す = 閉じのゲートのビルド da59482f と同じコードへ）:
#   ロール別の音の試し（xgear.CCRoleTest）の間を口で広げる = xgear.CCRoleTestGap（既定 1.5 = 前のまま）。
#   前の録音（roletest1）は 1.5 秒おき = 前の音の尾と重なって、44 本のうち 7 本が「言えない」だった。
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

s = tp.load("XGearCCSoundRole.cpp")
s = tp.ins_before(s, "	int32 GXGearCCRoleTest = 0;", [
    "float GXGearCCRoleTestGap = 1.5f;",
    "FAutoConsoleVariableRef CVarRoleTestGap(TEXT(\"xgear.CCRoleTestGap\"), GXGearCCRoleTestGap, TEXT(\"CC 試し: xgear.CCRoleTest の 1 本ごとの間（秒・既定 1.5）\"));",
])
s = tp.rep(s, "		GTestNext = Now + 1.5;", "		GTestNext = Now + double(FMath::Max(0.5f, GXGearCCRoleTestGap));")
tp.save("XGearCCSoundRole.cpp", s)
tp.commit()
