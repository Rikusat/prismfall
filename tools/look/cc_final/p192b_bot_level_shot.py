# -*- coding: utf-8 -*-
"""p192b — p192 の台本に枚を 1 つ足す: bot の強さのキーを押し終えた後（1.95 秒）に flow_1b_botlevel を撮る（選んだ札が画に出ているかを見る）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCGameMode.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "RigPress(EKeys::Z, TEXT(\"Z（味方の bot の強さ・2 回目）\")); }\n"
assert s.count(a) == 1
s = s.replace(a, a + "\t\t\t\telse if (FlowRigBotStep == 3 && FlowT >= 1.95f) { FlowRigBotStep = 4; FlowShot(TEXT(\"flow_1b_botlevel\")); }\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok")
