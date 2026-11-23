# -*- coding: utf-8 -*-
"""p252b — 撮るリグの skill: が効かなかった（C:/xgear_tools/vfx/s1 = 鍵を押した行 22・スキルが起きた枚 0）:
   框のリグは自機を bRigDriven にして止める = 入力を読む関数（TickFireInput）が走らない → そこに足した「リグが鍵を押す」が 1 度も通らなかった。
   → 入力の枝の後（機体の Tick の中・bRigDriven に依らない所）で鍵の欄を書き、押し終わりで戻す。狙う向き = 機体の向き・少し下（床を指す技のため）。
   py -3 -X utf8 tools/look/cc_final/p252b_rig_skill_press.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(X, "XGearCCPawn.cpp"), [
    ("#if !UE_BUILD_SHIPPING\n"
     "\tif (RigSkillUntil > GetWorld()->GetTimeSeconds())\n"
     "\t{\n"
     "\t\t// p252: 撮るリグがスキルの鍵を押す（製品の入力の道 = 入力の欄を書くだけ）\n"
     "\t\tif (RigSkillMask & 1) { Move->bSkillQ = true; }\n"
     "\t\tif (RigSkillMask & 2) { Move->bSkillE = true; }\n"
     "\t\tif (RigSkillMask & 4) { Move->bSkillF = true; }\n"
     "\t\tif (RigSkillMask & 8) { Move->bSkillAlt = true; }\n"
     "\t}\n"
     "#endif\n", ""),
    ("\tif (bMe)\n\t{\n\t\tTickMouseCapture();\n\t}\n",
     "#if !UE_BUILD_SHIPPING\n"
     "\tif (Move && RigSkillMask != 0)\n"
     "\t{\n"
     "\t\t// p252b: 撮るリグがスキルの鍵を押す（入力の欄を書くだけ）。框のリグは自機を止める = 入力を読む関数が走らないので、ここで書いて、押し終わりで戻す\n"
     "\t\tconst bool bRigOn = RigSkillUntil > GetWorld()->GetTimeSeconds();\n"
     "\t\tif (RigSkillMask & 1) { Move->bSkillQ = bRigOn; }\n"
     "\t\tif (RigSkillMask & 2) { Move->bSkillE = bRigOn; }\n"
     "\t\tif (RigSkillMask & 4) { Move->bSkillF = bRigOn; }\n"
     "\t\tif (RigSkillMask & 8) { Move->bSkillAlt = bRigOn; }\n"
     "\t\tif (bRigDriven) { Move->FireYawDeg = float(GetActorRotation().Yaw); Move->FirePitchDeg = -3.f; }   // 狙う向き = 機体の向き・少し下（床を指す技）\n"
     "\t\tif (!bRigOn) { RigSkillMask = 0; }\n"
     "\t}\n"
     "#endif\n"
     "\tif (bMe)\n\t{\n\t\tTickMouseCapture();\n\t}\n"),
])
print("p252b ok")
