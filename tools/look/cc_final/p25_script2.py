# -*- coding: utf-8 -*-
"""段 2: 台本 2（xgear.CCScript 2）= 舵が刻みごとに変わる（三角波・周期 96 刻み = 0.8 秒）+ 前後も揺れる。
   台本 1 は入力が 240 刻みごとにしか変わらない = 欠けた入力を前の入力で埋めても当たる（遅れ 200 + 欠け 5% で戻し 0・抜けの埋め 23 = 計器が甘い）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCMovement.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "	In.bBrake = (RelStep >= 6000);\n	return In;\n"
b = ("	In.bBrake = (RelStep >= 6000);\n"
     "	if (XGearCCSimStat::ScriptMode() == 2)\n"
     "	{\n"
     "		// 台本 2: 舵は三角波（周期 96 刻み・±0.6）= 刻みごとに違う値・前後は 5 秒ごとに 0.5 秒ゆるめる = 欠けた入力を前の入力で埋めると外れる\n"
     "		const int64 T = RelStep % 96;\n"
     "		const float Tri = (T < 48) ? (float(T) / 24.f - 1.f) : (3.f - float(T) / 24.f);\n"
     "		In.Steer = 0.6f * Tri;\n"
     "		if (RelStep < 6000 && (RelStep % 600) >= 540) { In.Throttle = 0.3f; }\n"
     "	}\n"
     "	return In;\n")
assert s.count(a) == 1
s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p25")
