# -*- coding: utf-8 -*-
"""§5k-3 の続き: 導線の台本（xgear.CCFlowRig 1・2）で、試合の 8 秒に Tab を押し、8.6 秒に枚（flow_5_tab）、9 秒に離す = 得点表が描けるか"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        c = s.count(a)
        if c != 1:
            raise SystemExit("PATCH FAIL %s %d :: %r" % (name, c, a[:80]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)
edit("XGearCCGameMode.cpp", [
    ("			if (!bFlowRigQ && E >= 6.f) { bFlowRigQ = true; RigPress(EKeys::Q, TEXT(\"Q（スキル）\")); }\n",
     "			if (!bFlowRigQ && E >= 6.f) { bFlowRigQ = true; RigPress(EKeys::Q, TEXT(\"Q（スキル）\")); }\n"
     "			if (!bFlowRigTab && E >= 8.f) { bFlowRigTab = true; KeyInject(EKeys::Tab, true); UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] 試合で Tab を押した（得点表）\")); }\n"
     "			if (bFlowRigTab && (FlowShotMask & 16) == 0 && E >= 8.6f) { FlowShotMask |= 16; FlowShot(TEXT(\"flow_5_tab\")); }\n"
     "			if (bFlowRigTab && !bFlowRigTabUp && E >= 9.f) { bFlowRigTabUp = true; KeyInject(EKeys::Tab, false); }\n"),
])
edit("XGearCCGameMode.h", [("	bool bFlowRigFire = false, bFlowRigFireUp = false, bFlowRigQ = false;   // 台本: 試合の中の左クリックと Q\n",
                            "	bool bFlowRigFire = false, bFlowRigFireUp = false, bFlowRigQ = false;   // 台本: 試合の中の左クリックと Q\n	bool bFlowRigTab = false, bFlowRigTabUp = false;   // 台本: 試合の中の Tab（得点表 = §5k-3）\n")])
p = os.path.join(REPO, "tools", "net", "xgear_flow_check.py")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "        need = [\"flow_1_role.png\", \"flow_2_count.png\", \"flow_3_match.png\", \"flow_4_result.png\"]\n"
assert s.count(a) == 1
s = s.replace(a, "        need = [\"flow_1_role.png\", \"flow_2_count.png\", \"flow_3_match.png\", \"flow_4_result.png\", \"flow_5_tab.png\"]   # 5 = Tab の得点表（§5k-3）\n")
s = s.replace("\"台本の枚（ロール選択・秒読み・試合・リザルト・HUD 込み）\"", "\"台本の枚（ロール選択・秒読み・試合・リザルト・Tab の得点表・HUD 込み）\"")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok flow_check")
print("ok p118")
