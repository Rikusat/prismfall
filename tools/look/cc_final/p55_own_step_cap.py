# -*- coding: utf-8 -*-
"""段 4: クライアントの自機の 1 フレームの刻みの上限（12）。
   名指し: 長いフレーム（読み込みの引っ掛かり = 0.14 秒より長い）で 1 フレームに 17 以上の刻みを踏むと、1 包みの上限 16 を越えた入力が送られない
     = サーバーは無い入力を当て推量で踏む → 出だしに 1 回 30〜77 cm の戻し（段 3 から残っていた物）。
   直し: 自機は 1 フレームに 12 刻みまで。越えた時間は捨てる（手元の機体がその分だけ遅れる = サーバーも同じ入力しか使わないので食い違わない）。
   サーバーと 1 台のとき（Local・ServerRemote）は前と同じ（60）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCMovement.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
for a, b in [
    ("		const int32 NStep = FMath::Min(60, FMath::FloorToInt(SimAccum / FixedDt + 1e-4f));\n",
     "		// 🔴 段 4: クライアントの自機は 1 フレームに 12 刻みまで（1 包みは入力 16 まで = 越えた分はサーバーに届かず、当て推量と食い違う）。越えた時間は捨てる\n"
     "		const int32 MaxStep = (NetMode == ECCNetMode::ClientOwn) ? 12 : 60;\n"
     "		const int32 WantStep = FMath::FloorToInt(SimAccum / FixedDt + 1e-4f);\n"
     "		const int32 NStep = FMath::Min(MaxStep, WantStep);\n"
     "		if (NetMode == ECCNetMode::ClientOwn && WantStep > MaxStep) { NetStepCapped += WantStep - MaxStep; SimAccum = float(NStep) * FixedDt; }\n"),
]:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
h = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCMovement.h")
raw = open(h, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "	int64 NetCorrSwitch = 0;"
assert s.count(a) == 1
s = s.replace(a, "	int64 NetStepCapped = 0;             // 自機: 1 フレームの上限（12）を越えて捨てた刻みの数\n	int64 NetCorrSwitch = 0;")
if crlf:
    s = s.replace("\n", "\r\n")
open(h, "wb").write(s.encode("utf-8"))
print("ok p55")
