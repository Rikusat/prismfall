# -*- coding: utf-8 -*-
"""段 2: 姿を配る回数 = 上限 40 にしても実測 24 /s（エンジンは次に配る時刻に 0〜1 回りぶんの乱数を足す）。
   直し: 配る形（NetPose・NetOwn）へ写すのを自分で 1/30 秒ごとに（変わったときだけ配られる = きっちり 30 /s）。エンジンの上限は 120（毎回り見る）。"""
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


fix("XGearCCPawn.h", [
    ("	float SendWait = 0.f, NetLogT = 0.f, NetAge = 0.f;\n", "	float SendWait = 0.f, NetLogT = 0.f, NetAge = 0.f, NetPoseWait = 1.f;\n"),
])
fix("XGearCCPawn.cpp", [
    ("	SetNetUpdateFrequency(40.f);", "	SetNetUpdateFrequency(120.f);   // 毎回り見る。配る回数は TickNet が 1/30 秒ごとに写す事で決める（下の注）\n	//"),
    ("		// 配る形へ写す: 全員 = 姿と見えの旗だけ / 持ち主だけ = 番号と照合の欄\n",
     "		// 配る形へ写す: 全員 = 姿と見えの旗だけ / 持ち主だけ = 番号と照合の欄。🔴 1/30 秒ごと（エンジンの上限に任せると乱数が足されて 20〜24 /s になった = 監査 D-1）\n"
     "		NetPoseWait += Dt;\n"
     "		if (NetPoseWait >= 1.f / 30.f - 1e-4f)\n"
     "		{\n"
     "		NetPoseWait = FMath::Min(NetPoseWait - 1.f / 30.f, 1.f / 30.f);\n"),
    ("		NetOwn.Flags = NetState.Flags;\n	}\n", "		NetOwn.Flags = NetState.Flags;\n		}\n	}\n"),
])
print("ok p31")
