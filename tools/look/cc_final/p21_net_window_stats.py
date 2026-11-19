# -*- coding: utf-8 -*-
"""段 2: [CC-NET] の自機の行に「この窓（5 秒）の最大」を足す（累計の最大は出だしの 1 回に張り付く = T2 の表に使えない）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def fix(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (name, c, old[:80]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


fix("XGearCCMovement.h", [
    ("	float NetCorrMaxCm = 0.f, NetErrMaxCm = 0.f;\n", "	float NetCorrMaxCm = 0.f, NetErrMaxCm = 0.f;\n	float NetCorrWinMaxCm = 0.f, NetErrWinMaxCm = 0.f;   // この窓（機体が行を出すたびに 0 へ戻す）\n"),
])
fix("XGearCCMovement.cpp", [
    ("	NetErrMaxCm = FMath::Max(NetErrMaxCm, PosErr);\n", "	NetErrMaxCm = FMath::Max(NetErrMaxCm, PosErr);\n	NetErrWinMaxCm = FMath::Max(NetErrWinMaxCm, PosErr);\n"),
    ("	NetCorrMaxCm = FMath::Max(NetCorrMaxCm, OutShiftCm);\n", "	NetCorrMaxCm = FMath::Max(NetCorrMaxCm, OutShiftCm);\n	NetCorrWinMaxCm = FMath::Max(NetCorrWinMaxCm, OutShiftCm);\n"),
])
fix("XGearCCPawn.cpp", [
    ("｜ 照合の差の最大 %.3f cm ｜ 控え %d ｜", "｜ 照合の差の最大 %.3f cm ｜ この窓: 戻しの最大 %.2f cm・照合の差の最大 %.3f cm・戻しの合計 %.2f cm ｜ 控え %d ｜"),
    ("			       Move->NetErrMaxCm, Move->History.Num(), NProxy, ProxySteps, ProxySnaps);\n",
     "			       Move->NetErrMaxCm, Move->NetCorrWinMaxCm, Move->NetErrWinMaxCm, float(Move->NetCorrSumCm), Move->History.Num(), NProxy, ProxySteps, ProxySnaps);\n"
     "			Move->NetCorrWinMaxCm = 0.f;\n			Move->NetErrWinMaxCm = 0.f;\n"),
])
print("ok p21")
