# -*- coding: utf-8 -*-
"""段 6 ④-e の続き: 導線の台本（xgear.CCFlowRig）で、試合の 4.0〜5.5 秒に左クリックを押し続け、6 秒に Q を押す（実キーの口）
   = 自機の弾の音・スキルの音が試合の中で鳴るかの陽性。bot の弾では鳴らない（陰性）は同じランで数える。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
p = os.path.join(X, "XGearCCGameMode.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "		if (GSf && GSf->Phase == EXGearCCPhase::Ended)\n		{\n			FlowT = 0.f;\n"
assert s.count(a) == 1, s.count(a)
s = s.replace(a,
    "		if (GXGearCCFlowRig != 0 && GSf && GSf->Phase == EXGearCCPhase::Playing)\n"
    "		{\n"
    "			const float E = GSf->Elapsed();\n"
    "			if (!bFlowRigFire && E >= 4.f) { bFlowRigFire = true; KeyInject(EKeys::LeftMouseButton, true); UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] 試合で左クリックを押した（自機の弾の音）\")); }\n"
    "			if (bFlowRigFire && !bFlowRigFireUp && E >= 5.5f) { bFlowRigFireUp = true; KeyInject(EKeys::LeftMouseButton, false); UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] 左クリックを離した\")); }\n"
    "			if (!bFlowRigQ && E >= 6.f) { bFlowRigQ = true; RigPress(EKeys::Q, TEXT(\"Q（スキル）\")); }\n"
    "		}\n" + a)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
p2 = os.path.join(X, "XGearCCGameMode.h")
raw = open(p2, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "	bool bFlowRigRoleDone = false, bFlowRigResultDone = false;\n"
assert s.count(a) == 1
s = s.replace(a, a + "	bool bFlowRigFire = false, bFlowRigFireUp = false, bFlowRigQ = false;   // 台本: 試合の中の左クリックと Q\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p2, "wb").write(s.encode("utf-8"))
print("ok p106")
