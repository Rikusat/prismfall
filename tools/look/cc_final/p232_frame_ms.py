# -*- coding: utf-8 -*-
"""p232 — 框のリグに「状態ごとの重さ」の行を足す（軽さの方針 = 足した物は ms を一緒に測る・docs/93 §4）:
   框の A/B の各状態で、切り替えてから撮るまでの間（最初の 1 秒は除く）のフレームの平均を出す = 同じラン・同じカメラ・同じ場面の A-B-A。
     [CC-FRAMEMS] 框 <名>_<状態>: 平均 … ms（game・render・GPU）・最長 … ms・… フレーム / … 秒
   使い方: xgear.CCFrameABSettle を長く（例 20 秒）して、状態を 切 → 入 → 切 → 入 と並べる。🔴 性能を測るランでは枚の実寸（1600 × 900）と、ほかのジョブが走っていない事を確かめる。
   py -3 -X utf8 tools/look/cc_final/p232_frame_ms.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCGameMode.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit("anchor %d: %s" % (s.count(a), a[:100]))
    s = s.replace(a, b)


rep("static int32 GXGearCCFrameUi = 0;\n",
    "// p232: 框の状態ごとの重さ（待っている間の平均）\n"
    "static double GXGearCCFmAcc = 0.0, GXGearCCFmGame = 0.0, GXGearCCFmRender = 0.0, GXGearCCFmGpu = 0.0;\n"
    "static int32 GXGearCCFmN = 0;\n"
    "static float GXGearCCFmMax = 0.f;\n"
    "static int32 GXGearCCFrameUi = 0;\n")
rep("\t\t\t// 切り替えは Tick の頭（ApplyScenery）が配る = ここでは待つだけ\n",
    "\t\t\t// 切り替えは Tick の頭（ApplyScenery）が配る = ここでは待つだけ\n"
    "\t\t\tif (GXGearCCFmN > 0)\n"
    "\t\t\t{\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FRAMEMS] 框 %s%s: 平均 %.3f ms（game %.3f・render %.3f・GPU %.3f）・最長 %.1f ms・%d フレーム / %.1f 秒\"), *F.Name, bAB ? *AbSfx : TEXT(\"\"),\n"
    "\t\t\t\t       GXGearCCFmAcc / GXGearCCFmN * 1000.0, GXGearCCFmGame / GXGearCCFmN, GXGearCCFmRender / GXGearCCFmN, GXGearCCFmGpu / GXGearCCFmN, GXGearCCFmMax * 1000.f, GXGearCCFmN, GXGearCCFmAcc);\n"
    "\t\t\t}\n")
# 待っている間の積み上げ: RigT を進める所（状態の頭 = RigT < 1 秒は捨てる）
rep("\tRigT += Dt;\n",
    "\tRigT += Dt;\n"
    "\tif (RigT < 1.f) { GXGearCCFmAcc = GXGearCCFmGame = GXGearCCFmRender = GXGearCCFmGpu = 0.0; GXGearCCFmN = 0; GXGearCCFmMax = 0.f; }\n"
    "\telse\n"
    "\t{\n"
    "\t\tGXGearCCFmAcc += Dt; GXGearCCFmGame += FPlatformTime::ToMilliseconds(GGameThreadTime); GXGearCCFmRender += FPlatformTime::ToMilliseconds(GRenderThreadTime);\n"
    "\t\tGXGearCCFmGpu += FPlatformTime::ToMilliseconds(GGPUFrameTime); ++GXGearCCFmN; GXGearCCFmMax = FMath::Max(GXGearCCFmMax, Dt);\n"
    "\t}\n")
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p232 ok")
